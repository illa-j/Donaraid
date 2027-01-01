from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Final


@dataclass(frozen=True)
class GenerationArtifactSpec:
    filename: str
    content_type: str
    kind: str


GENERATION_ARTIFACTS: Final[Mapping[str, GenerationArtifactSpec]] = MappingProxyType(
    {
        "static_glb": GenerationArtifactSpec("static.glb", "model/gltf-binary", "glb"),
        "preview_png": GenerationArtifactSpec("preview.png", "image/png", "image"),
        "rigged_glb": GenerationArtifactSpec("rigged.glb", "model/gltf-binary", "glb"),
        "rigged_fbx": GenerationArtifactSpec(
            "rigged.fbx", "application/octet-stream", "fbx"
        ),
        "model_glb": GenerationArtifactSpec("model.glb", "model/gltf-binary", "glb"),
        "clip_glb": GenerationArtifactSpec("clip.glb", "model/gltf-binary", "glb"),
        "metadata_json": GenerationArtifactSpec(
            "metadata.json", "application/json", "json"
        ),
    }
)
ARTIFACT_FIELDS: Final = tuple(GENERATION_ARTIFACTS)
CHARACTER_GENERATION_ARTIFACTS: Final[frozenset[str]] = frozenset(
    {
        "static_glb",
        "preview_png",
        "rigged_glb",
        "rigged_fbx",
        "model_glb",
        "metadata_json",
    }
)
ANIMATION_GENERATION_ARTIFACTS: Final[frozenset[str]] = frozenset(
    {"model_glb", "clip_glb", "metadata_json"}
)
