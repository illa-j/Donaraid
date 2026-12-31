#!/usr/bin/env python3
"""Generate Donaraid ComfyUI workflows (UI format + API format).

Usage:
    python build_workflows.py --object-info /path/to/object_info.json
    python build_workflows.py --host 127.0.0.1 --port 8188

Writes workflows/donaraid_*.json (importable in the ComfyUI UI) and
workflows/donaraid_*.api.json (POST directly to /prompt or use in RunPod workers).
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = HERE / "workflows"

PRIMITIVE_WIDGET_TYPES = {"INT", "FLOAT", "STRING", "BOOLEAN", "COMBO", "COLOR"}


def _spec_opts(spec):
    return spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}


def is_widget_input(spec):
    typ = spec[0]
    opts = _spec_opts(spec)
    if opts.get("forceInput"):
        return False
    if isinstance(typ, list):
        return True
    if typ == "COMFY_DYNAMICCOMBO_V3":
        return True
    return typ in PRIMITIVE_WIDGET_TYPES


def default_widget_value(spec, object_info):
    typ = spec[0]
    opts = _spec_opts(spec)
    if isinstance(typ, list):
        return typ[0] if typ else ""
    if typ == "COMBO":
        options = opts.get("options") or []
        if opts.get("default") is not None:
            return opts["default"]
        return options[0] if options else ""
    if "default" in opts:
        return opts["default"]
    if typ == "BOOLEAN":
        return False
    if typ == "INT":
        return 0
    if typ == "FLOAT":
        return 0.0
    if typ in ("STRING", "COLOR"):
        return ""
    return None


def build_widgets(node_type, object_info, values):
    schema = object_info[node_type]["input"]
    out = []
    for section in ("required", "optional"):
        for name, spec in schema.get(section, {}).items():
            if not is_widget_input(spec):
                continue
            typ = spec[0]
            opts = _spec_opts(spec)
            if typ == "COMFY_DYNAMICCOMBO_V3":
                raise ValueError(f"{node_type}.{name}: dynamic combo needs raw_widgets")
            val = values.get(name, default_widget_value(spec, object_info))
            # normalize combos whose widget value must be one of options
            if typ == "COMBO":
                options = opts.get("options") or []
                if options and val not in options:
                    raise ValueError(
                        f"{node_type}.{name}: {val!r} not in options {options[:8]}"
                    )
            elif isinstance(typ, list) and typ and val not in typ:
                raise ValueError(f"{node_type}.{name}: {val!r} not in {typ[:8]}")
            out.append(val)
            ctrl = opts.get("control_after_generate")
            if ctrl is True:
                out.append("fixed")
            elif isinstance(ctrl, str) and ctrl in ("fixed", "increment", "decrement", "randomize"):
                out.append(ctrl)
    return out


class Workflow:
    def __init__(self, name, object_info):
        self.name = name
        self.oi = object_info
        self.nodes = []
        self.links = []
        self._next_id = 1
        self._next_link = 1
        self._by_key = {}

    def add(self, key, node_type, title, pos, values=None, raw_widgets=None,
            width=320, height=160, extra_inputs=None, extra_outputs=None):
        if key in self._by_key:
            raise ValueError(f"duplicate key {key}")
        if node_type not in self.oi:
            raise KeyError(f"node type {node_type} is not installed")
        info = self.oi[node_type]
        schema = info["input"]
        inputs = []
        for section in ("required", "optional"):
            for name, spec in schema.get(section, {}).items():
                if is_widget_input(spec):
                    continue
                slot = {"name": name, "type": spec[0], "link": None}
                if section == "optional":
                    slot["shape"] = 7
                inputs.append(slot)
        for extra in extra_inputs or []:
            inputs.append(extra)
        outputs = []
        out_types = info.get("output") or []
        out_names = info.get("output_name") or []
        for i, typ in enumerate(out_types):
            o = {"name": out_names[i] if i < len(out_names) else str(i), "type": typ, "links": None}
            outputs.append(o)
        for extra in extra_outputs or []:
            outputs.append(extra)
        if raw_widgets is not None:
            widgets = raw_widgets
        elif values is not None:
            widgets = build_widgets(node_type, self.oi, values)
        else:
            widgets = build_widgets(node_type, self.oi, {})
        node_id = self._next_id
        self._next_id += 1
        node = {
            "id": node_id,
            "type": node_type,
            "title": title,
            "pos": list(pos),
            "size": [width, height],
            "flags": {},
            "order": len(self.nodes),
            "mode": 0,
            "inputs": inputs,
            "outputs": outputs,
            "properties": {"Node name for S&R": node_type},
            "widgets_values": widgets,
        }
        if not out_types:
            node["outputs"] = outputs
        self.nodes.append(node)
        self._by_key[key] = node
        return node

    def _slot(self, node, name, outputs=False):
        collection = node["outputs"] if outputs else node["inputs"]
        for idx, slot in enumerate(collection):
            if slot["name"] == name:
                return idx
        raise KeyError(f"{node['type']} ({node['title']}) has no {'output' if outputs else 'input'} {name!r}; have {[s['name'] for s in collection]}")

    def connect(self, src_key, src_out, dst_key, dst_in):
        src = self._by_key[src_key]
        dst = self._by_key[dst_key]
        src_slot = self._slot(src, src_out, outputs=True)
        dst_slot = self._slot(dst, dst_in, outputs=False)
        link_id = self._next_link
        self._next_link += 1
        typ = src["outputs"][src_slot]["type"]
        self.links.append([link_id, src["id"], src_slot, dst["id"], dst_slot, typ])
        if dst["inputs"][dst_slot]["link"] is not None:
            raise ValueError(f"input {dst_key}.{dst_in} already connected")
        dst["inputs"][dst_slot]["link"] = link_id
        if src["outputs"][src_slot]["links"] is None:
            src["outputs"][src_slot]["links"] = []
        src["outputs"][src_slot]["links"].append(link_id)

    def note(self, key, title, pos, text, width=520, height=260):
        node = {
            "id": self._next_id,
            "type": "MarkdownNote",
            "title": title,
            "pos": list(pos),
            "size": [width, height],
            "flags": {},
            "order": len(self.nodes),
            "mode": 0,
            "inputs": [],
            "outputs": [],
            "properties": {},
            "widgets_values": [text],
        }
        self._next_id += 1
        self.nodes.append(node)
        self._by_key[key] = node
        return node

    def to_ui(self):
        return {
            "id": str(uuid.uuid4()),
            "revision": 0,
            "last_node_id": self._next_id - 1,
            "last_link_id": self._next_link - 1,
            "nodes": self.nodes,
            "links": self.links,
            "groups": [],
            "config": {},
            "extra": {"ds": {"scale": 0.55, "offset": [0, 0]}},
            "version": 0.4,
        }


def build_character_generate_hunyuan(oi):
    w = Workflow("donaraid_character_generate", oi)
    note = """# Donaraid · Character Generate (Hunyuan3D 2.1 → textured GLB) — основний

**Input:** одна референс-фото персонажа (full-body, front view, бажано A/T-поза).
**Output:** `output/3d/character_XXXXX_.glb` (48 000 face budget, PBR base color + metallic/roughness 1024², ~3–4 МБ) + `output/previews/character_XXXXX_.png`.

Параметри (за title / стабільним id):
- `PARAM · INPUT PHOTO` — фото
- `PARAM · SEED shape` / `PARAM · SEED paint` — seed
- `PARAM · web face budget` — DecimateMesh target_face_count (48000)
- `PARAM · OUTPUT_L static character` — filename_prefix GLB
- `PARAM · OUTPUT_L preview` — filename_prefix прев'ю

Hunyuan3D 2.1 тримає білу підкладку 1024² (BiRefNet + crop pad 1.2), PBR-пейнт 6 view × 512,
15 steps, CFG 6.0. Далі — `donaraid_character_rig` → `donaraid_animation_generate`.

"""
    w.note("note", "ABOUT", (-1350, -760), note, width=620, height=360)

    w.add("load_image", "LoadImage", "PARAM · INPUT PHOTO", (-1350, -280),
          raw_widgets=["character.png", "image"])
    w.add("bg_model", "LoadBackgroundRemovalModel", "Load BiRefNet (matte)", (-1350, 60),
          values={"bg_removal_name": "birefnet.safetensors"})
    w.add("remove_bg", "RemoveBackground", "BiRefNet matte", (-1000, 60),
          values={"resolution": 1024})
    w.add("crop", "ImageCropToMask", "Square 1024² on white", (-720, 20),
          values={"width": 1024, "height": 1024, "pad_factor": 1.2,
                  "grow_mask": 0, "background": "#FFFFFF"})
    w.connect("bg_model", "bg_model", "remove_bg", "bg_removal_model")
    w.connect("load_image", "IMAGE", "remove_bg", "image")
    w.connect("load_image", "IMAGE", "crop", "images")
    w.connect("remove_bg", "mask", "crop", "masks")

    w.add("ckpt", "ImageOnlyCheckpointLoader", "Hunyuan3D 2.1 (hunyuan_3d_v2.1)", (-1350, 230),
          values={"ckpt_name": "hunyuan_3d_v2.1.safetensors"})
    w.add("clip_encode", "CLIPVisionEncode", "CLIP Vision encode", (-950, 240),
          values={"crop": "center"})
    w.add("cond", "Hunyuan3Dv2Conditioning", "Hunyuan 3D conditioning", (-650, 240))
    w.connect("ckpt", "CLIP_VISION", "clip_encode", "clip_vision")
    w.connect("crop", "images", "clip_encode", "image")
    w.connect("clip_encode", "CLIP_VISION_OUTPUT", "cond", "clip_vision_output")

    w.add("ms", "ModelSamplingAuraFlow", "Model sampling (AuraFlow)", (-950, 420),
          values={"shift": 1.0, "sampling": "flow"})
    w.connect("ckpt", "MODEL", "ms", "model")
    w.add("empty_lat", "EmptyLatentHunyuan3Dv2", "Hunyuan 3D latent", (-950, 560),
          values={"resolution": 4096, "batch_size": 1})
    w.add("k_shape", "KSampler", "PARAM · SEED shape", (-400, 380),
          values={"seed": 42, "steps": 30, "cfg": 5.0, "sampler_name": "euler",
                  "scheduler": "normal", "denoise": 1.0})
    w.connect("ms", "MODEL", "k_shape", "model")
    w.connect("cond", "positive", "k_shape", "positive")
    w.connect("cond", "negative", "k_shape", "negative")
    w.connect("empty_lat", "LATENT", "k_shape", "latent_image")

    w.add("decode", "VAEDecodeHunyuan3D", "Hunyuan VAE decode (octree 256)", (-80, 380),
          values={"num_chunks": 8000, "octree_resolution": 256})
    w.connect("k_shape", "LATENT", "decode", "samples")
    w.connect("ckpt", "VAE", "decode", "vae")

    w.add("voxel", "VoxelToMesh", "Voxel → mesh", (220, 380),
          raw_widgets=["surface net", 0.6])
    w.connect("decode", "VOXEL", "voxel", "voxel")
    w.add("weld", "WeldVertices", "Weld vertices", (470, 380),
          values={"epsilon_rel": 1e-5, "epsilon_abs": 0.0})
    w.connect("voxel", "MESH", "weld", "mesh")
    w.add("fill", "FillHoles", "Fill holes", (720, 380),
          values={"max_perimeter": 0.03, "weld_epsilon_rel": 1e-5,
                  "max_vertices": 16, "fill_chains": False})
    w.connect("weld", "mesh", "fill", "mesh")
    w.add("decimate", "DecimateMesh", "PARAM · web face budget", (970, 380),
          raw_widgets=[48000, "midpoint"])
    w.connect("fill", "mesh", "decimate", "mesh")
    w.add("unwrap", "UnwrapMesh", "UV unwrap 1024", (1220, 380),
          values={"segmenter": "pec", "resolution": 1024, "padding": 2,
                  "weld_distance": 0.0002})
    w.connect("decimate", "mesh", "unwrap", "mesh")

    # PBR paint branch
    w.add("paint_model", "Hunyuan3DPaintModelLoader", "Paint UNet (PaintPBR v2.1)", (970, 60),
          values={"model_name": "hunyuan3d-paintpbr-v2-1.bin"})
    w.add("paint_vae", "VAELoader", "Paint VAE (SD 2.1)", (970, 180),
          values={"vae_name": "hunyuan3d_paintpbr_v2_1_vae.bin"})
    w.add("paint_cond", "Hunyuan3DPaintConditioning", "Paint conditioning (6 views × 512)", (1470, 100),
          values={"num_views": 6, "resolution": 512})
    w.connect("paint_model", "model", "paint_cond", "model")
    w.connect("paint_vae", "VAE", "paint_cond", "vae")
    w.connect("unwrap", "mesh", "paint_cond", "mesh")
    w.connect("crop", "images", "paint_cond", "reference_image")

    w.add("k_paint", "KSampler", "PARAM · SEED paint", (1780, 100),
          values={"seed": 42, "steps": 15, "cfg": 6.0, "sampler_name": "euler",
                  "scheduler": "sgm_uniform", "denoise": 1.0})
    w.connect("paint_cond", "model", "k_paint", "model")
    w.connect("paint_cond", "positive", "k_paint", "positive")
    w.connect("paint_cond", "negative", "k_paint", "negative")
    w.connect("paint_cond", "latent", "k_paint", "latent_image")

    w.add("split", "Hunyuan3DPaintSplitLatent", "Split paint latent (albedo / mr)", (2050, 100))
    w.connect("paint_cond", "model", "split", "model")
    w.connect("k_paint", "LATENT", "split", "samples")
    w.add("decode_albedo", "VAEDecode", "Decode albedo views", (2310, 40))
    w.connect("split", "albedo", "decode_albedo", "samples")
    w.connect("paint_vae", "VAE", "decode_albedo", "vae")
    w.add("decode_mr", "VAEDecode", "Decode metallic/roughness views", (2310, 180))
    w.connect("split", "mr", "decode_mr", "samples")
    w.connect("paint_vae", "VAE", "decode_mr", "vae")

    w.add("bake", "Hunyuan3DBakeMultiView", "Bake PBR → albedo + MR 1024²", (2570, 100),
          values={"texture_size": 1024, "bake_exponent": 4.0, "fill_holes": True})
    w.connect("unwrap", "mesh", "bake", "mesh")
    w.connect("decode_albedo", "IMAGE", "bake", "albedo")
    w.connect("decode_mr", "IMAGE", "bake", "mr")
    w.connect("paint_cond", "cameras", "bake", "cameras")

    w.add("normals", "MeshSmoothNormals", "Smooth normals (final)", (2870, 100),
          values={"crease_angle": 180.0})
    w.connect("bake", "mesh", "normals", "mesh")
    w.add("save_glb", "SaveGLB", "PARAM · OUTPUT_L static character", (3130, 40),
          values={"filename_prefix": "3d/character"})
    w.connect("normals", "mesh", "save_glb", "mesh")
    w.add("preview", "RenderMesh", "Render preview (front)", (3130, 210),
          values={"mode": "texture", "width": 768, "height": 768, "background": "#111111"})
    w.connect("normals", "mesh", "preview", "mesh")
    w.add("save_preview", "SaveImage", "PARAM · OUTPUT_L preview", (3420, 210),
          values={"filename_prefix": "previews/character"})
    w.connect("preview", "image", "save_preview", "images")
    return w.to_ui()


def build_character_rig(oi):
    w = Workflow("donaraid_character_rig", oi)
    note = """# Donaraid · Character Rig (once per character)

Takes the static GLB from `donaraid_character_generate` and produces:
- `output/3d/rigged_character_XXXXX_.glb` — character + Mixamo skeleton + skin weights (keep as the base character GLB for all animations)
- `output/hymotion_rigged/rigged_character_XXXXX_.fbx` — same skeleton for HY-Motion retargeting

Humanoid only: SkinTokens needs a humanoid in A/T-pose. If rigging fails, keep the static character and skip animations (or use procedural presets).
"""
    w.note("note", "ABOUT", (-900, -520), note, width=600, height=300)
    w.add("load", "LoadGLBFileFromPath", "PARAM · INPUT static character GLB", (-700, 0),
          values={"model_file": "3d/character_00001_.glb"})
    w.add("model", "SkinTokensModelLoader", "Load SkinTokens", (-700, -160),
          values={"model_name": "skintokens_bf16.safetensors"})
    w.add("rig", "SkinTokensGenerator", "PARAM · rig seed / skeleton", (-350, 0),
          values={"seed": 7, "num_beams": 10, "top_k": 5, "top_p": 0.95,
                  "temperature": 1.0, "repetition_penalty": 2.0,
                  "use_skeleton": False, "bone_names": "mixamo",
                  "postprocess": False, "skeleton_style": "articulation"})
    w.connect("model", "model", "rig", "model")
    w.connect("load", "model_3d", "rig", "model_3d")
    w.add("export", "RiggedGLBToFBX", "PARAM · OUTPUT_L rigged GLB + FBX", (0, 0),
          values={"filename_prefix": "3d/rigged_character"})
    w.connect("rig", "model_3d", "export", "glb")
    return w.to_ui()


def build_animation_generate(oi):
    w = Workflow("donaraid_animation_generate", oi)
    note = """# Donaraid · Animation Generate (HY-Motion 1.0 → named clip merged into character GLB)

The character is already rigged by `donaraid_character_rig` — no re-rigging per animation.
**Inputs:** rigged character GLB + its FBX skeleton (from the rig step), motion prompt, duration, seed.
**Outputs:**
- `output/3d/character_animated_XXXXX_.glb` — character with the existing clips + new clip named `clip_name` (this is what the Three.js overlay loads)
- `output/3d/character_clip_XXXXX_.glb` — small animation-only GLB (same clip name, no mesh/textures)
- `output/3d/character_animated_XXXXX_.json` — metadata: `clip_name`, `duration_ms`, `fps`, `frames`, `loop`, `clips`

Prompt: English, < 60 words, body/limb motion only. For loops set `loop = true` (tail cross-fades into frame 0).
`in_place = true` removes root travel (good for overlay triggers); disable it for walk/run clips if you want root motion.
"""
    w.note("note", "ABOUT", (-1250, -760), note, width=720, height=340)

    w.add("text_enc", "HYMotionTextEncoderLoader", "PARAM · text encoders", (-1200, -300),
          values={"clip_name": "clip-vit-large-patch14.safetensors",
                  "llm_name": "Qwen3-8B-Q6_K.gguf", "device": "cuda"})
    w.add("text_encode", "HYMotionTextEncode", "PARAM · MOTION PROMPT", (-900, -300),
          values={"text": "A person waves their right hand in greeting while standing."})
    w.connect("text_enc", "text_encoder", "text_encode", "text_encoder")

    w.add("dit", "HYMotionDiTLoader", "Load HY-Motion 1.0 (Full)", (-1200, -80),
          values={"model_name": "HY-Motion-1.0", "device": "cuda"})
    w.add("sampler", "HYMotionSampler", "PARAM · duration / seed", (-650, -160),
          values={
              "duration": 4.0, "seed": 42, "cfg_scale": 5.0, "num_samples": 1,
              "validation_steps": 50, "use_special_game_feat": False,
              "special_game_prob": 1.0, "enable_ctxt_null_feat": True,
              "sampler_method": "euler", "atol": 0.0001, "rtol": 0.0001,
              "align_ground": True, "ground_offset": 0.0, "skip_smoothing": False,
              "body_chunk_size": 64, "denoise": 1.0, "transition_frames": 5,
              "smoothing_sigma": 1.0, "smoothing_window": 11,
              "force_origin": False, "momentum_guidance_scale": 0.7,
          })
    w.connect("dit", "dit_model", "sampler", "dit_model")
    w.connect("text_encode", "text_embeds", "sampler", "text_embeds")

    w.add("retarget", "HYMotionRetargetFBX", "PARAM · retarget to rigged character FBX", (-200, -160),
          values={
              "target_fbx": "output/hymotion_rigged/rigged_character_00001_.fbx",
              "output_dir": "hymotion_retarget", "filename_prefix": "character_anim",
              "mapping_file": "", "yaw_offset": 0.0, "neutral_fingers": True,
              "unique_names": True, "in_place": True, "in_place_x": False,
              "in_place_y": False, "in_place_z": False, "preserve_position": False,
              "fps": 30.0, "target_pose_type": "A-Pose",
          })
    w.connect("sampler", "motion_data", "retarget", "motion_data")

    w.add("export", "CharacterAnimationExport", "PARAM · clip name / loop / base GLB", (320, -160),
          values={
              "character_glb": "3d/rigged_character_00001_.glb",
              "clip_name": "wave",
              "filename_prefix": "3d/character_animated",
              "loop": False,
              "loop_blend_frames": 10,
              "keep_existing_clips": True,
              "export_animation_only": True,
              "filename_prefix_clip": "3d/character_clip",
              "fps": 30.0,
          }, width=360, height=300)
    w.connect("retarget", "fbx_path", "export", "fbx_path")
    return w.to_ui()


def convert_to_api(ui, oi):
    try:
        from comfy_cli_slim.workflow_to_api import convert_ui_to_api
    except Exception as exc:  # pragma: no cover
        print("WARN: comfy_cli_slim not importable, skipping API export:", exc, file=sys.stderr)
        return None
    return convert_ui_to_api(ui, oi)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--object-info")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8188)
    args = ap.parse_args()
    if args.object_info:
        oi = json.loads(Path(args.object_info).read_text())
    else:
        with urllib.request.urlopen(f"http://{args.host}:{args.port}/object_info", timeout=30) as r:
            oi = json.loads(r.read().decode("utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    builders = {
        "donaraid_character_generate": build_character_generate_hunyuan,
        "donaraid_character_rig": build_character_rig,
        "donaraid_animation_generate": build_animation_generate,
    }
    for name, fn in builders.items():
        ui = fn(oi)
        ui_path = OUT_DIR / f"{name}.json"
        ui_path.write_text(json.dumps(ui, indent=2, ensure_ascii=False) + "\n")
        api = convert_to_api(ui, oi)
        if api is not None:
            api_path = OUT_DIR / f"{name}.api.json"
            api_path.write_text(json.dumps(api, indent=2, ensure_ascii=False) + "\n")
            print(f"wrote {ui_path.name} ({len(ui['nodes'])} nodes) + {api_path.name}")
        else:
            print(f"wrote {ui_path.name} ({len(ui['nodes'])} nodes)")


if __name__ == "__main__":
    main()
