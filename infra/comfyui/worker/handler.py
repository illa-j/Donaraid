#!/usr/bin/env python3
"""RunPod Serverless handler for Donaraid character and animation tasks.

Tasks:
  character_generate  Hunyuan 3D 2.1 -> auto-rig seed retry -> idle clip
  animation_generate  HY-Motion -> retarget -> merge named clip into character GLB

Weights are already baked into /opt/ComfyUI/models. Inputs arrive directly in
the job payload as base64; results are uploaded to the backend with a
short-lived signed token. The worker never talks to MinIO/S3.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import json
import os
import re
import shutil
import subprocess
import time
import uuid
from contextlib import ExitStack
from pathlib import Path
from typing import Any

import httpx

COMFYUI_DIR = Path(os.environ.get("COMFYUI_DIR", "/opt/ComfyUI"))
COMFYUI_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
WORKFLOW_DIR = Path(os.environ.get("WORKFLOW_DIR", str(COMFYUI_DIR / "donaraid_workflows")))
TMP_ROOT = Path(os.environ.get("DONARAID_TMP", "/tmp/donaraid"))
IDLE_PROMPT = "A person stands idle, breathing gently, small relaxed movements."
RIG_SEEDS = (7, 123, 2024)
TASKS = ("character_generate", "animation_generate")
CLIP_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
MAX_IMAGE_BYTES = int(os.environ.get("MAX_INPUT_IMAGE_BYTES", str(10 * 1024 * 1024)))
MAX_ASSET_BYTES = int(os.environ.get("MAX_INPUT_ASSET_BYTES", str(25 * 1024 * 1024)))
RESULT_UPLOAD_TIMEOUT = float(os.environ.get("RESULT_UPLOAD_TIMEOUT_SECONDS", "120"))
RESULT_UPLOAD_ATTEMPTS = max(1, int(os.environ.get("RESULT_UPLOAD_ATTEMPTS", "3")))

ARTIFACT_FILENAMES = {
    "static_glb": "static.glb",
    "preview_png": "preview.png",
    "rigged_glb": "rigged.glb",
    "rigged_fbx": "rigged.fbx",
    "model_glb": "model.glb",
    "clip_glb": "clip.glb",
    "metadata_json": "metadata.json",
}
ARTIFACT_CONTENT_TYPES = {
    "static_glb": "model/gltf-binary",
    "preview_png": "image/png",
    "rigged_glb": "model/gltf-binary",
    "rigged_fbx": "application/octet-stream",
    "model_glb": "model/gltf-binary",
    "clip_glb": "model/gltf-binary",
    "metadata_json": "application/json",
}
IMAGE_EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}


class WorkerError(RuntimeError):
    """Recoverable task failure with a safe message for the backend."""


_comfy_process: subprocess.Popen[bytes] | None = None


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


def _decode_base64_field(
    job_input: dict[str, Any],
    field: str,
    *,
    max_bytes: int,
    required_magic: tuple[bytes, ...] = (),
) -> bytes:
    value = job_input.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required")
    if len(value) > (max_bytes * 4 // 3) + 16:
        raise ValueError(f"{field} is too large")
    try:
        raw = base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(f"{field} must be valid base64") from exc
    if not raw:
        raise ValueError(f"{field} is empty")
    if len(raw) > max_bytes:
        raise ValueError(f"{field} is too large")
    if required_magic and not raw.startswith(required_magic):
        raise ValueError(f"{field} has an unsupported file signature")
    return raw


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
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    generation_id = str(job_input.get("generation_id") or uuid.uuid4().hex)
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", generation_id):
        generation_id = uuid.uuid4().hex
    job_input["generation_id"] = generation_id
    upload_url = job_input.get("result_upload_url")
    if not isinstance(upload_url, str) or not re.match(
        r"^https?://", upload_url, re.I
    ):
        raise ValueError("result_upload_url must be an http(s) URL")
    token = job_input.get("result_upload_token")
    if not isinstance(token, str) or not token.strip():
        raise ValueError("result_upload_token is required")
    if task == "character_generate":
        mime = job_input.get("image_mime", "image/jpeg")
        if mime not in IMAGE_EXTENSIONS:
            raise ValueError("image_mime must be image/jpeg, image/png or image/webp")
        value = job_input.get("input_image_base64")
        if not isinstance(value, str) or not value.strip():
            raise ValueError("input_image_base64 is required")
        if len(value) > (MAX_IMAGE_BYTES * 4 // 3) + 16:
            raise ValueError("input_image_base64 is too large")
        job_input["image_mime"] = mime
    if task == "animation_generate":
        for field in ("character_glb_base64", "character_fbx_base64"):
            value = job_input.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
            if len(value) > (MAX_ASSET_BYTES * 4 // 3) + 16:
                raise ValueError(f"{field} is too large")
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
    del work_dir
    rig_info: dict[str, Any] = {"ok": False, "seed": None, "error": None}
    for seed in RIG_SEEDS:
        try:
            rigged_glb, rigged_fbx = run_rig(
                static_glb,
                seed,
                f"generations/{generation_id}/rigged",
            )
            return {"ok": True, "seed": seed, "error": None}, rigged_glb, rigged_fbx
        except (WorkerError, httpx.HTTPError, OSError, subprocess.SubprocessError) as exc:
            rig_info = {"ok": False, "seed": seed, "error": str(exc)[:500]}
    return rig_info, None, None


def run_rig(static_glb: Path, seed: int, prefix: str) -> tuple[Path, Path]:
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
    metadata: dict[str, Any] = {}
    if metadata_path.is_file():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    return {
        "model_path": merged_path,
        "clip_path": clip_path,
        "metadata_path": metadata_path if metadata_path.is_file() else None,
        "duration_ms": metadata.get("duration_ms"),
        "clips": metadata.get("clips"),
        "metadata": metadata,
    }


def finish_character_from_static(
    *,
    static_path: Path,
    preview_path: Path,
    generation_id: str,
    work_dir: Path,
    idle: dict[str, Any] | None = None,
) -> tuple[dict[str, Path], dict[str, Any]]:
    rig_info, rigged_glb, rigged_fbx = rig_with_retries(
        static_path, generation_id, work_dir
    )
    artifacts: dict[str, Path] = {
        "static_glb": static_path,
        "preview_png": preview_path,
    }
    meta: dict[str, Any] = {
        "rig": rig_info,
        "clips": [],
        "duration_ms": None,
        "metadata": {},
    }
    if rigged_glb is None or rigged_fbx is None:
        return artifacts, meta
    artifacts["rigged_glb"] = rigged_glb
    artifacts["rigged_fbx"] = rigged_fbx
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
        )
        artifacts["model_glb"] = idle_result["model_path"]
        if idle_result.get("metadata_path") is not None:
            artifacts["metadata_json"] = idle_result["metadata_path"]
        meta["clips"] = idle_result.get("clips") or ["idle"]
        meta["duration_ms"] = idle_result.get("duration_ms")
        meta["metadata"] = idle_result.get("metadata") or {}
    return artifacts, meta


def run_character_generate(
    job_input: dict[str, Any], work_dir: Path
) -> tuple[dict[str, Path], dict[str, Any]]:
    generation_id = job_input["generation_id"]
    mime = job_input["image_mime"]
    expected_magic = {
        "image/jpeg": b"\xff\xd8\xff",
        "image/png": b"\x89PNG\r\n\x1a\n",
        "image/webp": b"RIFF",
    }[mime]
    image_bytes = _decode_base64_field(
        job_input,
        "input_image_base64",
        max_bytes=MAX_IMAGE_BYTES,
        required_magic=(expected_magic,),
    )
    extension = IMAGE_EXTENSIONS[mime]
    input_dir = TMP_ROOT / "comfy-input" / "uploads"
    input_dir.mkdir(parents=True, exist_ok=True)
    comfy_image = input_dir / f"gen_{generation_id}.{extension}"
    comfy_image.write_bytes(image_bytes)
    image_path = work_dir / f"input.{extension}"
    image_path.write_bytes(image_bytes)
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
    preview_path = output_path(outputs.get("29", ""))
    if not static_path.is_file() or not preview_path.is_file():
        raise WorkerError("Character workflow produced no GLB or preview")
    return finish_character_from_static(
        static_path=static_path,
        preview_path=preview_path,
        generation_id=generation_id,
        work_dir=work_dir,
        idle=job_input.get("idle", {"enabled": True}),
    )


def run_animation_generate(
    job_input: dict[str, Any], work_dir: Path
) -> tuple[dict[str, Path], dict[str, Any]]:
    generation_id = job_input["generation_id"]
    glb_bytes = _decode_base64_field(
        job_input,
        "character_glb_base64",
        max_bytes=MAX_ASSET_BYTES,
        required_magic=(b"glTF",),
    )
    fbx_bytes = _decode_base64_field(
        job_input,
        "character_fbx_base64",
        max_bytes=MAX_ASSET_BYTES,
    )
    if not (
        fbx_bytes.startswith(b"Kaydara FBX Binary") or fbx_bytes.startswith(b"; FBX")
    ):
        raise ValueError("character_fbx_base64 has an unsupported file signature")
    character_glb = work_dir / "character.glb"
    character_fbx = work_dir / "character.fbx"
    character_glb.write_bytes(glb_bytes)
    character_fbx.write_bytes(fbx_bytes)
    animation = run_animation(
        prompt=job_input["prompt"],
        duration=float(job_input["duration"]),
        seed=job_input["seed"],
        clip_name=job_input["clip_name"],
        loop=bool(job_input.get("loop", False)),
        character_glb=character_glb,
        character_fbx=character_fbx,
        generation_id=generation_id,
    )
    artifacts: dict[str, Path] = {"model_glb": animation["model_path"]}
    if animation.get("clip_path") is not None:
        artifacts["clip_glb"] = animation["clip_path"]
    if animation.get("metadata_path") is not None:
        artifacts["metadata_json"] = animation["metadata_path"]
    meta = {
        "rig": None,
        "clips": animation.get("clips"),
        "duration_ms": animation.get("duration_ms"),
        "metadata": animation.get("metadata") or {},
    }
    return artifacts, meta


def upload_result(
    job_input: dict[str, Any],
    artifacts: dict[str, Path],
    meta: dict[str, Any],
) -> dict[str, Any]:
    if not artifacts:
        raise WorkerError("No generation artifacts were produced")
    url = str(job_input["result_upload_url"])
    token = str(job_input["result_upload_token"])
    payload_meta = json.dumps(meta, ensure_ascii=False)
    last_error = "result upload failed"
    for attempt in range(RESULT_UPLOAD_ATTEMPTS):
        try:
            with ExitStack() as stack:
                files: list[tuple[str, tuple[str, Any, str]]] = []
                for field, path in artifacts.items():
                    handle = stack.enter_context(path.open("rb"))
                    files.append(
                        (
                            field,
                            (
                                ARTIFACT_FILENAMES.get(field, path.name),
                                handle,
                                ARTIFACT_CONTENT_TYPES.get(
                                    field, "application/octet-stream"
                                ),
                            ),
                        )
                    )
                response = httpx.post(
                    url,
                    headers={"X-Result-Token": token},
                    data={"result": payload_meta},
                    files=files,
                    timeout=RESULT_UPLOAD_TIMEOUT,
                )
        except httpx.TransportError as exc:
            last_error = str(exc)[:200]
            if attempt < RESULT_UPLOAD_ATTEMPTS - 1:
                time.sleep(2**attempt)
                continue
            break
        if response.status_code < 300:
            return {
                "result_uploaded": True,
                "files": sorted(artifacts),
                "rig": meta.get("rig"),
                "clips": meta.get("clips"),
                "duration_ms": meta.get("duration_ms"),
            }
        if response.status_code in {429, 500, 502, 503, 504}:
            last_error = f"HTTP {response.status_code}"
            if attempt < RESULT_UPLOAD_ATTEMPTS - 1:
                time.sleep(2**attempt)
                continue
            break
        raise WorkerError(
            f"Backend rejected generation result with status {response.status_code}"
        )
    raise WorkerError(f"Could not upload generation result: {last_error}")


def _cleanup_generation(
    generation_id: str,
    work_dir: Path,
    artifacts: dict[str, Path] | None,
    comfy_image: Path | None,
) -> None:
    if artifacts:
        for path in artifacts.values():
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
    if comfy_image is not None:
        try:
            comfy_image.unlink(missing_ok=True)
        except OSError:
            pass
    shutil.rmtree(work_dir, ignore_errors=True)
    shutil.rmtree(
        TMP_ROOT / "comfy-output" / "generations" / generation_id,
        ignore_errors=True,
    )


def handler(job: dict[str, Any]) -> dict[str, Any]:
    payload = validate_input(job.get("input") or {})
    generation_id = payload["generation_id"]
    work_dir = TMP_ROOT / generation_id
    work_dir.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, Path] | None = None
    comfy_image: Path | None = None
    try:
        task = payload["task"]
        if task == "character_generate":
            extension = IMAGE_EXTENSIONS[payload["image_mime"]]
            comfy_image = (
                TMP_ROOT
                / "comfy-input"
                / "uploads"
                / f"gen_{generation_id}.{extension}"
            )
            artifacts, meta = run_character_generate(payload, work_dir)
        else:
            artifacts, meta = run_animation_generate(payload, work_dir)
        return upload_result(payload, artifacts, meta)
    finally:
        _cleanup_generation(generation_id, work_dir, artifacts, comfy_image)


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
