#!/usr/bin/env python3
"""RunPod Serverless handler for Donaraid character and animation tasks.

Tasks:
  character_generate  Hunyuan 3D 2.1 -> auto-rig seed retry -> idle clip
  rig_character       standalone rig retry for a static GLB
  animation_generate  HY-Motion -> retarget -> merge named clip into character GLB

Weights are already baked into /opt/ComfyUI/models; temporary files live under
/tmp/donaraid/<job-id> and are always removed after the job.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any

import boto3
import httpx
from botocore.config import Config

COMFYUI_DIR = Path(os.environ.get("COMFYUI_DIR", "/opt/ComfyUI"))
COMFYUI_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
WORKFLOW_DIR = Path(os.environ.get("WORKFLOW_DIR", str(COMFYUI_DIR / "donaraid_workflows")))
TMP_ROOT = Path(os.environ.get("DONARAID_TMP", "/tmp/donaraid"))
IDLE_PROMPT = "A person stands idle, breathing gently, small relaxed movements."
RIG_SEEDS = (7, 123, 2024)
TASKS = ("character_generate", "rig_character", "animation_generate")
CLIP_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
URL_RE = re.compile(r"^https?://", re.I)

class WorkerError(RuntimeError):
    """Recoverable task failure with a safe message for the backend."""


_comfy_process: subprocess.Popen[bytes] | None = None
_s3_client: Any = None


def start_comfyui() -> None:
    global _comfy_process
    if _comfy_process is not None and _comfy_process.poll() is None:
        return
    _comfy_process = subprocess.Popen(
        [
            "python3",
            "main.py",
            "--listen",
            "127.0.0.1",
            "--port",
            "8188",
            "--input-directory",
            "/tmp/donaraid/comfy-input",
            "--output-directory",
            "/tmp/donaraid/comfy-output",
        ],
        cwd=COMFYUI_DIR,
    )
    deadline = time.time() + 180
    while time.time() < deadline:
        try:
            response = httpx.get(f"{COMFYUI_URL}/system_stats", timeout=2)
            if response.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(1)
    raise WorkerError("ComfyUI did not become ready within 180 seconds")


def s3():
    global _s3_client
    if _s3_client is None:
        _s3_client = boto3.client(
            "s3",
            endpoint_url=os.environ.get("S3_PUBLIC_ENDPOINT_URL")
            or os.environ.get("S3_ENDPOINT_URL"),
            region_name=os.environ.get("S3_REGION", "us-east-1"),
            aws_access_key_id=os.environ.get("S3_ACCESS_KEY_ID", ""),
            aws_secret_access_key=os.environ.get("S3_SECRET_ACCESS_KEY", ""),
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        )
    return _s3_client


def upload_file(path: Path, key: str) -> str:
    bucket = os.environ.get("S3_BUCKET", "donaraid")
    s3().upload_file(str(path), bucket, key)
    base = os.environ.get("S3_PUBLIC_BASE_URL", "").rstrip("/")
    if not base:
        endpoint = (
            os.environ.get("S3_PUBLIC_ENDPOINT_URL")
            or os.environ.get("S3_ENDPOINT_URL", "")
        ).rstrip("/")
        base = f"{endpoint}/{bucket}"
    return f"{base}/{key}"


def download_file(url: str, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, timeout=120, follow_redirects=True) as response:
        response.raise_for_status()
        with destination.open("wb") as output:
            for chunk in response.iter_bytes(1024 * 1024):
                output.write(chunk)
    return destination


def validate_input(job_input: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(job_input, dict):
        raise ValueError("input must be an object")
    task = job_input.get("task")
    if task not in TASKS:
        raise ValueError(f"unsupported task: {task!r}")
    prompt = job_input.get("prompt", "")
    if not isinstance(prompt, str) or len(prompt) > 1024:
        raise ValueError("prompt must be a string of at most 1024 characters")
    seed = job_input.get("seed", 0)
    if not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    generation_id = str(job_input.get("generation_id") or uuid.uuid4().hex)
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", generation_id):
        generation_id = uuid.uuid4().hex
    job_input["generation_id"] = generation_id
    for field in (
        "image_url",
        "static_glb_url",
        "preview_url",
        "character_glb_url",
        "character_fbx_url",
    ):
        value = job_input.get(field)
        if value is not None and (
            not isinstance(value, str) or not URL_RE.match(value)
        ):
            raise ValueError(f"{field} must be an http(s) URL")
    if task == "character_generate" and not job_input.get("image_url"):
        raise ValueError("character_generate requires image_url")
    if task == "rig_character" and not job_input.get("static_glb_url"):
        raise ValueError(f"{task} requires static_glb_url")
    if task == "animation_generate":
        if not job_input.get("character_glb_url") or not job_input.get(
            "character_fbx_url"
        ):
            raise ValueError("animation_generate requires character GLB and FBX URLs")
        duration = job_input.get("duration")
        if not isinstance(duration, (int, float)) or not 2 <= duration <= 10:
            raise ValueError("duration must be between 2 and 10 seconds")
        clip_name = job_input.get("clip_name")
        if not isinstance(clip_name, str) or not CLIP_RE.fullmatch(clip_name):
            raise ValueError("clip_name must be a lowercase slug")
    return job_input


def load_workflow(name: str) -> dict[str, Any]:
    path = WORKFLOW_DIR / f"{name}.api.json"
    return json.loads(path.read_text(encoding="utf-8"))


def patch_workflow(prompt: dict[str, Any], patches: dict[str, dict[str, Any]]) -> None:
    for node_id, values in patches.items():
        if node_id not in prompt:
            raise KeyError(f"workflow node {node_id} missing")
        prompt[node_id]["inputs"].update(values)


def run_workflow(
    workflow: dict[str, Any], output_node_ids: list[str], timeout: int = 600
) -> dict[str, str]:
    start_comfyui()
    response = httpx.post(
        f"{COMFYUI_URL}/prompt", json={"prompt": workflow}, timeout=30
    )
    response.raise_for_status()
    prompt_id = response.json()["prompt_id"]
    deadline = time.time() + timeout
    while time.time() < deadline:
        history = httpx.get(
            f"{COMFYUI_URL}/history/{prompt_id}", timeout=30
        ).json()
        entry = history.get(prompt_id)
        if entry:
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                raise WorkerError(f"ComfyUI workflow failed: {status}")
            outputs = entry.get("outputs", {})
            result: dict[str, str] = {}
            for node_id in output_node_ids:
                node_output = outputs.get(node_id, {})
                for field_name in ("glb", "images", "glb_paths", "fbx_path"):
                    values = node_output.get(field_name)
                    if values:
                        item = values[0]
                        if isinstance(item, dict):
                            item = item.get("filename") or item.get("text")
                        result[node_id] = str(item)
                        break
            if result:
                return result
        time.sleep(2)
    raise WorkerError(f"ComfyUI workflow timed out after {timeout}s")


def output_path(relative: str) -> Path:
    candidate = Path(relative)
    if candidate.is_absolute():
        return candidate
    return TMP_ROOT / "comfy-output" / relative


def find_output(prefix: str, suffix: str) -> Path:
    output_dir = TMP_ROOT / "comfy-output"
    matches = sorted(output_dir.glob(f"{prefix}*{suffix}"))
    if not matches:
        raise WorkerError(f"ComfyUI output not found for prefix {prefix}")
    return matches[0]


def rig_with_retries(
    static_glb: Path, generation_id: str, work_dir: Path
) -> tuple[dict[str, Any], Path | None, Path | None]:
    rig_info: dict[str, Any] = {"ok": False, "seed": None, "error": None}
    for seed in RIG_SEEDS:
        try:
            rigged_glb, rigged_fbx = run_rig(
                static_glb,
                seed,
                work_dir,
                f"generations/{generation_id}/rigged",
            )
            return {"ok": True, "seed": seed, "error": None}, rigged_glb, rigged_fbx
        except (WorkerError, httpx.HTTPError, OSError, subprocess.SubprocessError) as exc:
            rig_info = {"ok": False, "seed": seed, "error": str(exc)[:500]}
    return rig_info, None, None


def run_rig(
    static_glb: Path, seed: int, work_dir: Path, prefix: str
) -> tuple[Path, Path]:
    workflow = load_workflow("donaraid_character_rig")
    patch_workflow(
        workflow,
        {
            "2": {"model_file": str(static_glb)},
            "4": {"seed": seed},
            "5": {"filename_prefix": prefix},
        },
    )
    run_workflow(workflow, ["5"], timeout=300)
    glb_path = find_output(f"{prefix}", ".glb")
    fbx_path = find_output(f"hymotion_rigged/{glb_path.stem}", ".fbx")
    return glb_path, fbx_path


def run_animation(
    *,
    prompt: str,
    duration: float,
    seed: int,
    clip_name: str,
    loop: bool,
    character_glb: Path,
    character_fbx: Path,
    generation_id: str,
    work_dir: Path,
) -> dict[str, Any]:
    workflow = load_workflow("donaraid_animation_generate")
    prefix = f"generations/{generation_id}/model"
    clip_prefix = f"generations/{generation_id}/clip"
    patch_workflow(
        workflow,
        {
            "3": {"text": prompt},
            "5": {"duration": duration, "seed": seed},
            "6": {"target_fbx": str(character_fbx), "fps": 30.0},
            "7": {
                "character_glb": str(character_glb),
                "clip_name": clip_name,
                "loop": loop,
                "keep_existing_clips": True,
                "export_animation_only": True,
                "fps": 30.0,
                "filename_prefix": prefix,
                "filename_prefix_clip": clip_prefix,
            },
        },
    )
    run_workflow(workflow, ["7"], timeout=600)
    merged_path = find_output(prefix, ".glb")
    clip_matches = sorted(
        (TMP_ROOT / "comfy-output").glob(f"{clip_prefix}*.glb")
    )
    clip_path = clip_matches[0] if clip_matches else None
    metadata_path = merged_path.with_suffix(".json")
    merged_url = upload_file(merged_path, f"generations/{generation_id}/model.glb")
    clip_url = (
        upload_file(clip_path, f"generations/{generation_id}/clip.glb")
        if clip_path is not None
        else merged_url
    )
    metadata: dict[str, Any] = {}
    if metadata_path.is_file():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        upload_file(
            metadata_path, f"generations/{generation_id}/metadata.json"
        )
    return {
        "model_glb_url": merged_url,
        "clip_glb_url": clip_url,
        "duration_ms": metadata.get("duration_ms"),
        "clips": metadata.get("clips"),
        "metadata": metadata,
    }


def run_character_generate(job_input: dict[str, Any], work_dir: Path) -> dict[str, Any]:
    generation_id = job_input["generation_id"]
    image_path = download_file(
        job_input["image_url"], work_dir / "uploads" / f"gen_{generation_id}.png"
    )
    input_dir = TMP_ROOT / "comfy-input" / "uploads"
    input_dir.mkdir(parents=True, exist_ok=True)
    comfy_image = input_dir / f"gen_{generation_id}.png"
    shutil.copy2(image_path, comfy_image)
    workflow = load_workflow("donaraid_character_generate")
    prefix = f"generations/{generation_id}/static"
    patch_workflow(
        workflow,
        {
            "2": {"image": f"uploads/{comfy_image.name}"},
            "11": {"seed": job_input["seed"]},
            "21": {"seed": job_input["seed"]},
            "27": {"filename_prefix": prefix},
            "29": {"filename_prefix": f"generations/{generation_id}/preview"},
        },
    )
    outputs = run_workflow(workflow, ["27", "29"], timeout=600)
    static_path = output_path(outputs.get("27", ""))
    preview_rel = outputs.get("29", "")
    preview_path = output_path(preview_rel)
    if not static_path.is_file() or not preview_path.is_file():
        raise WorkerError("Character workflow produced no GLB or preview")
    static_url = upload_file(
        static_path, f"generations/{generation_id}/static.glb"
    )
    preview_url = upload_file(
        preview_path, f"generations/{generation_id}/preview.png"
    )
    return finish_character_from_static(
        static_path=static_path,
        static_url=static_url,
        preview_url=preview_url,
        generation_id=generation_id,
        work_dir=work_dir,
        idle=job_input.get("idle", {"enabled": True}),
    )


def finish_character_from_static(
    *,
    static_path: Path,
    static_url: str,
    preview_url: str | None,
    generation_id: str,
    work_dir: Path,
    idle: dict[str, Any] | None = None,
) -> dict[str, Any]:
    rig_info, rigged_glb, rigged_fbx = rig_with_retries(
        static_path, generation_id, work_dir
    )
    result: dict[str, Any] = {
        "static_glb_url": static_url,
        "preview_url": preview_url,
        "rigged_glb_url": None,
        "rigged_fbx_url": None,
        "model_glb_url": static_url,
        "clips": [],
        "rig": rig_info,
    }
    if rigged_glb is None or rigged_fbx is None:
        return result
    rigged_url = upload_file(
        rigged_glb, f"generations/{generation_id}/rigged.glb"
    )
    fbx_url = upload_file(
        rigged_fbx, f"generations/{generation_id}/rigged.fbx"
    )
    result.update(
        {
            "rigged_glb_url": rigged_url,
            "rigged_fbx_url": fbx_url,
            "model_glb_url": rigged_url,
        }
    )
    if idle is None or idle.get("enabled", True):
        idle_prompt = (
            idle.get("prompt", IDLE_PROMPT) if isinstance(idle, dict) else IDLE_PROMPT
        )
        idle_result = run_animation(
            prompt=str(idle_prompt),
            duration=3,
            seed=7,
            clip_name="idle",
            loop=True,
            character_glb=rigged_glb,
            character_fbx=rigged_fbx,
            generation_id=generation_id,
            work_dir=work_dir,
        )
        result["model_glb_url"] = idle_result["model_glb_url"]
        result["clips"] = idle_result.get("clips") or ["idle"]
        result["duration_ms"] = idle_result.get("duration_ms")
    return result


def run_rig_character(job_input: dict[str, Any], work_dir: Path) -> dict[str, Any]:
    generation_id = job_input["generation_id"]
    static_path = download_file(
        job_input["static_glb_url"], work_dir / "static.glb"
    )
    rig_info, rigged_glb, rigged_fbx = rig_with_retries(
        static_path, generation_id, work_dir
    )
    result: dict[str, Any] = {
        "static_glb_url": job_input["static_glb_url"],
        "rigged_glb_url": None,
        "rigged_fbx_url": None,
        "clips": [],
        "rig": rig_info,
    }
    if rigged_glb is not None and rigged_fbx is not None:
        result["rigged_glb_url"] = upload_file(
            rigged_glb, f"generations/{generation_id}/rigged.glb"
        )
        result["rigged_fbx_url"] = upload_file(
            rigged_fbx, f"generations/{generation_id}/rigged.fbx"
        )
    return result


def run_animation_generate(
    job_input: dict[str, Any], work_dir: Path
) -> dict[str, Any]:
    generation_id = job_input["generation_id"]
    character_glb = download_file(
        job_input["character_glb_url"], work_dir / "character.glb"
    )
    character_fbx = download_file(
        job_input["character_fbx_url"], work_dir / "character.fbx"
    )
    return run_animation(
        prompt=job_input["prompt"],
        duration=float(job_input["duration"]),
        seed=job_input["seed"],
        clip_name=job_input["clip_name"],
        loop=bool(job_input.get("loop", False)),
        character_glb=character_glb,
        character_fbx=character_fbx,
        generation_id=generation_id,
        work_dir=work_dir,
    )


def handler(job: dict[str, Any]) -> dict[str, Any]:
    payload = validate_input(job.get("input") or {})
    generation_id = payload["generation_id"]
    work_dir = TMP_ROOT / generation_id
    work_dir.mkdir(parents=True, exist_ok=True)
    try:
        task = payload["task"]
        if task == "character_generate":
            return run_character_generate(payload, work_dir)
        if task == "rig_character":
            return run_rig_character(payload, work_dir)
        return run_animation_generate(payload, work_dir)
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--test_input_file")
    args = parser.parse_args()
    if args.test_input_file:
        payload = json.loads(Path(args.test_input_file).read_text(encoding="utf-8"))
        result = handler({"input": payload})
        print(json.dumps(result, indent=2))
        return 0
    import runpod

    runpod.serverless.start({"handler": handler})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
