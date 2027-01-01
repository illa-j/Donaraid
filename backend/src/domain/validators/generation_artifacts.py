import json

from domain.enums import GenerationType
from domain.exceptions import ValidationError
from domain.policies.generation_artifacts import (
    ANIMATION_GENERATION_ARTIFACTS,
    CHARACTER_GENERATION_ARTIFACTS,
    GENERATION_ARTIFACTS,
)


def validate_artifact_bytes(name: str, data: bytes) -> None:
    spec = GENERATION_ARTIFACTS.get(name)
    if spec is None:
        raise ValidationError("files", f"Unsupported result artifact: {name}")
    if not data:
        raise ValidationError("files", f"Result artifact {name} is empty")
    if spec.kind == "glb" and not data.startswith(b"glTF"):
        raise ValidationError("files", f"Result artifact {name} is not a GLB file")
    if spec.kind == "fbx" and not (
        data.startswith(b"Kaydara FBX Binary") or data.startswith(b"; FBX")
    ):
        raise ValidationError("files", f"Result artifact {name} is not an FBX file")
    if spec.kind == "image" and not (
        data.startswith(b"\x89PNG\r\n\x1a\n")
        or data.startswith(b"\xff\xd8\xff")
        or (data.startswith(b"RIFF") and data[8:12] == b"WEBP")
    ):
        raise ValidationError(
            "files", f"Result artifact {name} is not a supported image"
        )
    if spec.kind == "json":
        try:
            parsed = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValidationError(
                "files", f"Result artifact {name} is not valid JSON"
            ) from exc
        if not isinstance(parsed, dict):
            raise ValidationError(
                "files", f"Result artifact {name} must be a JSON object"
            )


def validate_result_upload_files(
    generation_type: GenerationType,
    files: dict[str, bytes],
    *,
    max_file_bytes: int,
    max_total_bytes: int,
) -> dict[str, bytes]:
    allowed = (
        CHARACTER_GENERATION_ARTIFACTS
        if generation_type is GenerationType.CHARACTER
        else ANIMATION_GENERATION_ARTIFACTS
    )
    total = 0
    validated: dict[str, bytes] = {}
    for name, data in files.items():
        if name not in allowed:
            raise ValidationError(
                "files", f"Artifact {name} is not allowed for this generation"
            )
        if len(data) > max_file_bytes:
            raise ValidationError("files", f"Artifact {name} is too large")
        total += len(data)
        if total > max_total_bytes:
            raise ValidationError("files", "Generation result is too large")
        validate_artifact_bytes(name, data)
        validated[name] = data
    if generation_type is GenerationType.CHARACTER:
        if not any(
            name in validated for name in ("model_glb", "rigged_glb", "static_glb")
        ):
            raise ValidationError("files", "Character result has no GLB file")
    elif not any(name in validated for name in ("model_glb", "clip_glb")):
        raise ValidationError("files", "Animation result has no GLB file")
    return validated
