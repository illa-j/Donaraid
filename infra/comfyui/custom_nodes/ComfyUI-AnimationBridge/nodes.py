import os
import subprocess
import shutil
import json
import struct
import tempfile
from io import BytesIO
import folder_paths
from comfy_api.latest import Types

_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_ENV = "ANIMATION_BRIDGE_BLENDER"


def _find_blender():
    candidates = [
        os.environ.get(_BLENDER_ENV, ""),
        "/home/illia/tools/blender-4.5.18-linux-x64/blender",
    ]
    for root in ("/home/illia/tools", "/opt"):
        if os.path.isdir(root):
            for name in sorted(os.listdir(root), reverse=True):
                if name.startswith("blender") and os.path.isdir(os.path.join(root, name)):
                    candidates.append(os.path.join(root, name, "blender"))
    candidates.append(shutil.which("blender") or "")
    for c in candidates:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    raise RuntimeError("Blender not found. Set ANIMATION_BRIDGE_BLENDER to the Blender executable.")



_REQUIRED_HUMANOID_BONES = {
    "Hips", "Spine", "Neck", "Head",
    "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand",
    "RightShoulder", "RightArm", "RightForeArm", "RightHand",
    "LeftUpLeg", "LeftLeg", "LeftFoot",
    "RightUpLeg", "RightLeg", "RightFoot",
}


def _glb_node_names(path):
    data = open(path, "rb").read()
    if data[:4] != b"glTF":
        raise RuntimeError("Not a valid GLB file")
    off = 12
    doc = None
    while off + 8 <= len(data):
        ln, typ = struct.unpack_from("<II", data, off)
        chunk = data[off + 8: off + 8 + ln]
        off += 8 + ln
        if typ == 0x4E4F534A:
            doc = json.loads(chunk.decode("utf8").rstrip("\x00 "))
            break
    if doc is None:
        raise RuntimeError("GLB JSON chunk not found")
    return {n.get("name", "") for n in doc.get("nodes", [])}


def _validate_humanoid_rig(glb_path):
    names = _glb_node_names(glb_path)
    missing = sorted(_REQUIRED_HUMANOID_BONES - names)
    if missing:
        raise RuntimeError(
            "Auto-rig did not produce a complete humanoid (Mixamo) skeleton. Missing bones: "
            + ", ".join(missing)
            + ". The character is probably non-humanoid (ghost/blob, animal, object) or the auto-rig failed. "
            "HY-Motion + Mixamo retargeting only works on humanoid characters with a head, neck, torso, two arms, two hands and two legs in A/T-pose. "
            "For a humanoid: try another SkinTokens seed or skeleton_style. For a non-humanoid: manual rigging / Blender is required."
        )


def _run_blender(script, args):
    blender = _find_blender()
    cmd = [blender, "--background", "--factory-startup", "--python", os.path.join(_DIR, script), "--"] + list(args)
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if res.returncode != 0:
        tail = "\n".join((res.stdout or "").splitlines()[-25:] + (res.stderr or "").splitlines()[-15:])
        raise RuntimeError(f"Blender conversion failed ({script}):\n{tail}")
    return res


def _save_counter(prefix, ext, subdir=None):
    out_root = folder_paths.get_output_directory()
    full_folder, base, counter, subfolder, _ = folder_paths.get_save_image_path(prefix, out_root)
    os.makedirs(full_folder, exist_ok=True)
    name = f"{base}_{counter:05}_.{ext}"
    return os.path.join(full_folder, name), subfolder, name


class LoadGLBFile:
    @classmethod
    def INPUT_TYPES(cls):
        files = []
        in_root = folder_paths.get_input_directory()
        for base, prefix in ((os.path.join(in_root, "3d"), "3d/"), (in_root, "")):
            if not os.path.isdir(base):
                continue
            for root, _, names in os.walk(base):
                for n in names:
                    if n.lower().endswith((".glb", ".gltf")):
                        rel = os.path.relpath(os.path.join(root, n), in_root).replace("\\", "/")
                        files.append(rel)
        files = sorted(set(files))
        if not files:
            files = ["none"]
        return {"required": {"model_file": (files, {"tooltip": "GLB/GLTF file from ComfyUI/input (e.g. input/3d/character.glb)"})}}

    RETURN_TYPES = ("FILE_3D_GLB",)
    RETURN_NAMES = ("model_3d",)
    FUNCTION = "load"
    CATEGORY = "Animation Bridge"

    def load(self, model_file):
        if model_file == "none":
            raise FileNotFoundError("No GLB files found in ComfyUI/input or ComfyUI/input/3d")
        path = os.path.join(folder_paths.get_input_directory(), model_file)
        if not os.path.isfile(path):
            raise FileNotFoundError(path)
        ext = os.path.splitext(path)[1].lower().lstrip(".")
        with open(path, "rb") as f:
            return (Types.File3D(BytesIO(f.read()), file_format=ext),)


class RiggedGLBToFBX:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "glb": ("FILE_3D_GLB", {"tooltip": "Rigged GLB from SkinTokens Rig Generator"}),
                "filename_prefix": ("STRING", {"default": "3d/rigged_character"}),
            }
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("fbx_path", "rigged_glb_path")
    FUNCTION = "convert"
    CATEGORY = "Animation Bridge"
    OUTPUT_NODE = True

    def convert(self, glb, filename_prefix="3d/rigged_character"):
        glb_path, subfolder, glb_name = _save_counter(filename_prefix, "glb")
        glb.save_to(glb_path)
        _validate_humanoid_rig(glb_path)
        out_root = folder_paths.get_output_directory()
        fbx_dir = os.path.join(out_root, "hymotion_rigged")
        os.makedirs(fbx_dir, exist_ok=True)
        fbx_name = os.path.splitext(glb_name)[0] + ".fbx"
        fbx_path = os.path.join(fbx_dir, fbx_name)
        _run_blender("blender_glb_to_fbx.py", [glb_path, fbx_path])
        rel_glb = os.path.relpath(glb_path, out_root).replace("\\", "/")
        return {"ui": {"fbx_path": [fbx_path], "rigged_glb": [rel_glb]}, "result": (fbx_path, rel_glb)}


class AnimatedFBXToGLB:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "fbx_path": ("STRING", {"forceInput": True, "tooltip": "Retargeted FBX path(s) from HY-Motion Retarget to FBX"}),
                "filename_prefix": ("STRING", {"default": "3d/animated_character"}),
            },
            "optional": {
                "source_glb": ("STRING", {"default": "", "forceInput": True, "tooltip": "Rigged GLB (same character) to copy original PBR materials/textures from"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("glb_paths",)
    FUNCTION = "convert"
    CATEGORY = "Animation Bridge"
    OUTPUT_NODE = True

    def convert(self, fbx_path, filename_prefix="3d/animated_character", source_glb=""):
        out_root = folder_paths.get_output_directory()
        rels = []
        for raw in (fbx_path or "").splitlines():
            raw = raw.strip()
            if not raw:
                continue
            src = raw if os.path.isabs(raw) else os.path.join(out_root, raw)
            if not os.path.isfile(src):
                alt = os.path.join(folder_paths.get_input_directory(), raw)
                if os.path.isfile(alt):
                    src = alt
                else:
                    raise FileNotFoundError(f"FBX not found: {raw}")
            glb_path, subfolder, glb_name = _save_counter(filename_prefix, "glb")
            src_glb_abs = ""
            if source_glb:
                src_glb_abs = source_glb if os.path.isabs(source_glb) else os.path.join(out_root, source_glb.strip())
                if not os.path.isfile(src_glb_abs):
                    src_glb_abs = ""
            _run_blender("blender_fbx_to_glb.py", [src, glb_path, src_glb_abs])
            rels.append(os.path.relpath(glb_path, out_root).replace("\\", "/"))
        if not rels:
            raise ValueError("No FBX paths provided to AnimatedFBXToGLB")
        result = "\n".join(rels)
        return {"ui": {"glb_paths": [result]}, "result": (result,)}




class LoadGLBFileFromPath:
    """Load a GLB/GLTF by path (absolute, input/-relative or output/-relative) for API pipelines."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model_file": ("STRING", {"default": "3d/character_00001_.glb", "tooltip": "GLB/GLTF path: absolute, relative to input/ or output/."}),
            }
        }

    RETURN_TYPES = ("FILE_3D_GLB",)
    RETURN_NAMES = ("model_3d",)
    FUNCTION = "load"
    CATEGORY = "Animation Bridge"

    def load(self, model_file):
        path = _resolve_path(model_file)
        if not path:
            # Also allow bare file names living in input/3d or output/3d.
            for base in (folder_paths.get_input_directory(), folder_paths.get_output_directory()):
                for prefix in ("3d", ""):
                    cand = os.path.join(base, prefix, str(model_file).strip())
                    if os.path.isfile(cand):
                        path = cand
                        break
                if path:
                    break
        if not path:
            raise FileNotFoundError(f"GLB file not found: {model_file}")
        ext = os.path.splitext(path)[1].lower().lstrip(".") or "glb"
        with open(path, "rb") as f:
            return (Types.File3D(BytesIO(f.read()), file_format=ext),)


def _resolve_path(value, extra_dirs=()):
    """Resolve an absolute path, an input/output-relative path, or a bare relative path."""
    if not value:
        return ""
    value = str(value).strip()
    candidates = [value]
    if not os.path.isabs(value):
        in_root = folder_paths.get_input_directory()
        out_root = folder_paths.get_output_directory()
        if value.startswith("input/"):
            candidates.append(os.path.join(in_root, value[6:]))
        elif value.startswith("output/"):
            candidates.append(os.path.join(out_root, value[7:]))
        candidates.append(os.path.join(in_root, value))
        candidates.append(os.path.join(out_root, value))
        for d in extra_dirs:
            candidates.append(os.path.join(d, value))
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return ""


class CharacterAnimationExport:
    """Merge one retargeted FBX clip into a character GLB with semantic clip name + optional loop.

    Unlike AnimatedFBXToGLB (which writes a fresh single-clip GLB that duplicates the mesh and
    textures), this keeps the character GLB as the base, adds the clip as a named animation
    (e.g. "wave", "idle", "dance"), can close the clip into a loop, and can also emit a small
    animation-only GLB for alternate loaders.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "fbx_path": ("STRING", {"forceInput": True, "tooltip": "Retargeted FBX path(s) from HY-Motion Retarget to FBX"}),
                "character_glb": ("STRING", {"default": "3d/rigged_character_00001_.glb", "tooltip": "Rigged character GLB in input/, output/ or an absolute path. Existing clips are preserved."}),
                "clip_name": ("STRING", {"default": "animation", "tooltip": "Semantic clip name stored in the GLB (Three.js clip name)."}),
                "filename_prefix": ("STRING", {"default": "3d/character_animated", "tooltip": "Output prefix for the full character GLB with merged clips."}),
            },
            "optional": {
                "loop": ("BOOLEAN", {"default": False, "tooltip": "Close the clip into a loop by blending the tail into the first frame."}),
                "loop_blend_frames": ("INT", {"default": 10, "min": 0, "max": 120, "tooltip": "How many tail frames are cross-faded into the start pose for loop closure."}),
                "keep_existing_clips": ("BOOLEAN", {"default": True, "tooltip": "Keep animations already present in character_glb."}),
                "export_animation_only": ("BOOLEAN", {"default": True, "tooltip": "Also write a small armature-only GLB containing this clip."}),
                "filename_prefix_clip": ("STRING", {"default": "3d/character_clip", "tooltip": "Output prefix for the animation-only GLB."}),
                "fps": ("FLOAT", {"default": 30.0, "min": 1.0, "max": 120.0, "step": 0.1, "tooltip": "Frame rate used by the retargeted FBX and all clips in the GLB."}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("character_glb_path", "clip_glb_path", "metadata_json")
    FUNCTION = "convert"
    CATEGORY = "Animation Bridge"
    OUTPUT_NODE = True

    def convert(self, fbx_path, character_glb, clip_name, filename_prefix,
                loop=False, loop_blend_frames=10, keep_existing_clips=True,
                export_animation_only=True, filename_prefix_clip="3d/character_clip", fps=30.0):
        out_root = folder_paths.get_output_directory()
        fbx_candidates = []
        for raw in (fbx_path or "").splitlines():
            raw = raw.strip()
            if not raw:
                continue
            resolved = _resolve_path(raw)
            if resolved:
                fbx_candidates.append(resolved)
            else:
                raise FileNotFoundError(f"FBX not found: {raw}")
        if not fbx_candidates:
            raise ValueError("No FBX paths provided to CharacterAnimationExport")
        char_path = _resolve_path(character_glb)
        if not char_path:
            raise FileNotFoundError(f"Character GLB not found: {character_glb}")

        glb_path, subfolder, glb_name = _save_counter(filename_prefix, "glb")
        clip_path = _save_counter(filename_prefix_clip, "glb")[0] if export_animation_only else ""
        meta_path = os.path.splitext(glb_path)[0] + ".json"
        rel_glb = os.path.relpath(glb_path, out_root).replace("\\", "/")
        rel_clip = os.path.relpath(clip_path, out_root).replace("\\", "/") if clip_path else ""

        # Multiple FBX sources are exported sequentially; the first one carries the clip name.
        for idx, fbx_src in enumerate(fbx_candidates):
            cfg = {
                "fbx": fbx_src,
                "character_glb": char_path,
                "out_glb": glb_path if idx == 0 else _save_counter(filename_prefix, "glb")[0],
                "clip_name": clip_name if len(fbx_candidates) == 1 else f"{clip_name}_{idx + 1}",
                "loop": bool(loop),
                "loop_blend_frames": int(loop_blend_frames),
                "keep_existing_clips": bool(keep_existing_clips),
                "clip_out_glb": (clip_path if idx == 0 else _save_counter(filename_prefix_clip, "glb")[0]) if export_animation_only else "",
                "metadata_json": meta_path if idx == len(fbx_candidates) - 1 else "",
                "fps": float(fps),
            }
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
                json.dump(cfg, tmp)
                cfg_path = tmp.name
            try:
                _run_blender("blender_animation_export.py", [cfg_path])
                # Next source builds on the already merged GLB so every clip accumulates.
                char_path = cfg["out_glb"]
                if idx == 0:
                    glb_path = cfg["out_glb"]
                    rel_glb = os.path.relpath(glb_path, out_root).replace("\\", "/")
                    if export_animation_only:
                        clip_path = cfg["clip_out_glb"]
                        rel_clip = os.path.relpath(clip_path, out_root).replace("\\", "/")
            finally:
                try:
                    os.remove(cfg_path)
                except OSError:
                    pass

        rel_meta = os.path.relpath(meta_path, out_root).replace("\\", "/") if os.path.isfile(meta_path) else ""
        return {"ui": {"character_glb": [rel_glb], "clip_glb": [rel_clip], "metadata_json": [rel_meta]},
                "result": (rel_glb, rel_clip, rel_meta)}



NODE_CLASS_MAPPINGS = {
    "LoadGLBFile": LoadGLBFile,
    "LoadGLBFileFromPath": LoadGLBFileFromPath,
    "RiggedGLBToFBX": RiggedGLBToFBX,
    "AnimatedFBXToGLB": AnimatedFBXToGLB,
    "CharacterAnimationExport": CharacterAnimationExport,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "LoadGLBFile": "Load GLB File (from input/3d)",
    "LoadGLBFileFromPath": "Load GLB File (by path)",
    "RiggedGLBToFBX": "Rigged GLB to FBX (Blender)",
    "AnimatedFBXToGLB": "Animated FBX to GLB (Blender)",
    "CharacterAnimationExport": "Character Clip Export (named / loop / merge)",
}
