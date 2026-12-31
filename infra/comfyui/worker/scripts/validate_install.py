#!/usr/bin/env python3
"""Validate the baked ComfyUI worker image before publishing it."""
from __future__ import annotations

import json
import sys
from pathlib import Path

COMFYUI = Path("/opt/ComfyUI")
MANIFEST = Path("/opt/donaraid/manifest.json")
REQUIRED_NODES = (
    "ComfyUI-AnimationBridge",
    "ComfyUI-HyMotion",
    "ComfyUI-SkinTokens",
    "ComfyUI-Hunyuan3D-Paint",
    "ComfyUI-GGUF",
)
REQUIRED_WORKFLOWS = (
    "donaraid_character_generate.api.json",
    "donaraid_character_rig.api.json",
    "donaraid_animation_generate.api.json",
)


def main() -> int:
    errors: list[str] = []
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    base_dir = Path(manifest["base_dir"])
    for entry in manifest["models"]:
        path = base_dir / entry["path"]
        if not path.is_file():
            errors.append(f"missing model: {path}")
            continue
        expected_size = int(entry.get("size_bytes") or 0)
        if expected_size and path.stat().st_size != expected_size:
            errors.append(
                f"model size mismatch: {path} "
                f"({path.stat().st_size} != {expected_size})"
            )

    for name in REQUIRED_NODES:
        path = COMFYUI / "custom_nodes" / name
        if not (path / "__init__.py").is_file():
            errors.append(f"missing custom node: {path}")

    workflow_dir = COMFYUI / "donaraid_workflows"
    for name in REQUIRED_WORKFLOWS:
        if not (workflow_dir / name).is_file():
            errors.append(f"missing workflow: {workflow_dir / name}")

    if errors:
        for error in errors:
            print(f"[validate] ERROR: {error}", file=sys.stderr)
        return 1
    print(
        f"[validate] OK: {len(manifest['models'])} models, "
        f"{len(REQUIRED_NODES)} custom nodes, {len(REQUIRED_WORKFLOWS)} workflows"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
