"""Merge a retargeted FBX clip onto a rigged character GLB.

Usage (from ComfyUI-AnimationBridge node):
    blender --background --factory-startup --python blender_animation_export.py -- <config.json>

Config keys:
    fbx                 path to retargeted FBX (animation source)
    character_glb       path to rigged / already-animated character GLB (kept as the scene)
    out_glb             destination GLB with the new clip merged (all kept clips exported)
    clip_name           semantic animation name written to glTF (e.g. "wave", "idle")
    loop                close the clip into a seamless loop by blending the tail into frame 0
    loop_blend_frames   number of frames blended at the tail (default 10)
    keep_existing_clips keep animations already present in character_glb (default True)
    clip_out_glb        optional path for an animation-only GLB (no mesh / textures)
    metadata_json       optional path for clip metadata JSON
"""
import json
import os
import struct
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blender_anim_common import fix_arm_body_collisions  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
with open(argv[0], "r", encoding="utf-8") as fh:
    cfg = json.load(fh)


def _find_armature(objs, preferred_bones=None):
    arms = [o for o in objs if o.type == "ARMATURE"]
    if not arms:
        raise RuntimeError("No armature found")
    if preferred_bones:
        return max(arms, key=lambda a: len(set(b.name for b in a.data.bones) & preferred_bones))
    return max(arms, key=lambda a: len(a.data.bones))


def _skinned_meshes(arm):
    return [
        o for o in bpy.data.objects
        if o.type == "MESH" and any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers)
    ]


def _action_fcurves(action):
    try:
        curves = list(action.fcurves)
        if curves:
            return curves
    except Exception:
        pass
    out = []
    try:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out.extend(bag.fcurves)
    except Exception:
        pass
    return out


def _close_loop(action, blend_frames):
    """Blend the tail of the action into its first frame (best-effort seamless loop)."""
    curves = _action_fcurves(action)
    if not curves:
        return 0
    f0 = int(round(action.frame_range[0]))
    f1 = int(round(action.frame_range[1]))
    total = f1 - f0
    if total < 2:
        return 0
    blend = max(1, min(int(blend_frames), max(1, total // 2)))
    blend_start = f1 - blend
    start_vals = {}
    for fc in curves:
        start_vals[fc.data_path, fc.array_index] = fc.evaluate(f0)
    quat_paths = set()
    for fc in curves:
        if fc.data_path.endswith("rotation_quaternion"):
            quat_paths.add(fc.data_path)
        s = start_vals[fc.data_path, fc.array_index]
        for f in range(blend_start + 1, f1 + 1):
            t = (f - blend_start) / float(blend)
            t = t * t * (3.0 - 2.0 * t)
            cur = fc.evaluate(f)
            val = cur * (1.0 - t) + s * t
            fc.keyframe_points.insert(f, val, options={"FAST", "REPLACE"})
        fc.update()
    # Re-normalize quaternion channels after component-wise blending.
    by_path = {}
    for fc in curves:
        if fc.data_path in quat_paths:
            by_path.setdefault(fc.data_path, {})[fc.array_index] = fc
    for _path, comps in by_path.items():
        if not all(i in comps for i in range(4)):
            continue
        for f in range(blend_start + 1, f1 + 1):
            v = [comps[i].evaluate(f) for i in range(4)]
            n = sum(x * x for x in v) ** 0.5
            if n > 1e-8:
                v = [x / n for x in v]
            for i in range(4):
                comps[i].keyframe_points.insert(f, v[i], options={"FAST", "REPLACE"})
        for i in range(4):
            comps[i].update()
    # Ensure the final frame is exactly the first frame.
    for fc in curves:
        fc.keyframe_points.insert(f1, start_vals[fc.data_path, fc.array_index], options={"FAST", "REPLACE"})
        fc.update()
    action.frame_end = f1
    return blend



def _rewrite_glb_animation_names(path, names):
    """Rewrite animation names inside a GLB without touching binary buffers."""
    with open(path, "rb") as fh:
        magic, version, _total = struct.unpack("<4sII", fh.read(12))
        chunks = []
        while True:
            head = fh.read(8)
            if len(head) < 8:
                break
            clen, ctype = struct.unpack("<I4s", head)
            chunks.append([ctype, fh.read(clen)])
    json_chunk = next(c for c in chunks if c[0] == b"JSON")
    doc = json.loads(json_chunk[1].decode("utf8").rstrip("\x00 "))
    anims = doc.get("animations", [])
    for i in range(min(len(anims), len(names))):
        anims[i]["name"] = names[i]
    payload = json.dumps(doc, separators=(",", ":")).encode("utf8")
    payload += b" " * ((4 - len(payload) % 4) % 4)
    json_chunk[1] = payload
    body = bytearray()
    for ctype, data in chunks:
        body += struct.pack("<I4s", len(data), ctype) + data
    with open(path, "wb") as out:
        out.write(struct.pack("<4sII", magic, version, 12 + len(body)))
        out.write(body)


def _glb_animation_names(path):
    with open(path, "rb") as fh:
        data = fh.read(20)
        fh.seek(12)
        clen, ctype = struct.unpack("<I4s", fh.read(8))
        doc = json.loads(fh.read(clen).decode("utf8").rstrip("\x00 "))
    return [a.get("name", "") for a in doc.get("animations", [])]


out_glb = cfg["out_glb"]
os.makedirs(os.path.dirname(out_glb), exist_ok=True)

target_fps = float(cfg.get("fps") or 30.0)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = int(round(target_fps)) or 30
bpy.context.scene.render.fps_base = 1.0
bpy.ops.import_scene.gltf(filepath=cfg["character_glb"])
base_arm = _find_armature(list(bpy.data.objects))
base_meshes = _skinned_meshes(base_arm)
base_bones = {b.name for b in base_arm.data.bones}
baseline_actions = list(bpy.data.actions)

before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(
    filepath=cfg["fbx"], use_anim=True, ignore_leaf_bones=False, automatic_bone_orientation=False
)
# FBX import may switch the scene fps; keep it at target so existing glTF clips keep their timing.
bpy.context.scene.render.fps = int(round(target_fps)) or 30
bpy.context.scene.render.fps_base = 1.0
fbx_objs = [o for o in bpy.data.objects if o not in before]
fbx_arm = _find_armature(fbx_objs, preferred_bones=base_bones)
fbx_action = None
if fbx_arm.animation_data and fbx_arm.animation_data.action:
    fbx_action = fbx_arm.animation_data.action
else:
    new_actions = [a for a in bpy.data.actions if a not in baseline_actions]
    if new_actions:
        fbx_action = new_actions[0]
if fbx_action is None:
    raise RuntimeError("Retargeted FBX has no animation action")

missing = sorted(b for b in base_bones if b not in fbx_arm.data.bones)
if missing:
    raise RuntimeError("FBX skeleton does not match character GLB; missing bones: " + ", ".join(missing[:12]))

# Copy pose bone rotation modes so the action fcurves evaluate identically on the base rig.
for pb in base_arm.pose.bones:
    src = fbx_arm.pose.bones.get(pb.name)
    if src is not None:
        pb.rotation_mode = src.rotation_mode
if base_arm.animation_data is None:
    base_arm.animation_data_create()
base_arm.animation_data.action = fbx_action
try:
    if getattr(fbx_action, "slots", None) and len(fbx_action.slots):
        base_arm.animation_data.action_slot = fbx_action.slots[0]
except Exception:
    pass

# Drop duplicated FBX objects: the base character mesh/materials are kept.
for o in fbx_objs:
    bpy.data.objects.remove(o, do_unlink=True)

# Keep the same chibi arm/torso clearance fix as the old FBX->GLB exporter.
try:
    fix_arm_body_collisions(base_arm, base_meshes)
except Exception as exc:  # pragma: no cover - defensive, export should still continue
    print("[AnimationBridge] Arm clearance skipped:", repr(exc))

clip_name = (cfg.get("clip_name") or "animation").strip() or "animation"
# Replace an existing clip with the same semantic name.
for act in list(bpy.data.actions):
    if act is not fbx_action and act.name == clip_name:
        bpy.data.actions.remove(act)

if not cfg.get("keep_existing_clips", True):
    for act in list(bpy.data.actions):
        if act is not fbx_action:
            bpy.data.actions.remove(act)

fbx_action.name = clip_name
fbx_action.use_fake_user = True

blended = 0
if cfg.get("loop"):
    blended = _close_loop(fbx_action, int(cfg.get("loop_blend_frames", 10)))

scene = bpy.context.scene
scene.frame_start = int(round(fbx_action.frame_range[0]))
scene.frame_end = int(round(fbx_action.frame_range[1]))
scene.frame_set(scene.frame_start)
bpy.context.view_layer.update()

# Make sure the newly created action is reachable by the exporter.
if base_arm.animation_data is None:
    base_arm.animation_data_create()
base_arm.animation_data.action = fbx_action
try:
    if getattr(fbx_action, "slots", None) and len(fbx_action.slots):
        base_arm.animation_data.action_slot = fbx_action.slots[0]
except Exception:
    pass

common_export = dict(
    export_format="GLB",
    use_selection=False,
    export_animations=True,
    export_skins=True,
    export_morph=True,
    export_yup=True,
    export_apply=False,
    export_materials="EXPORT",
    export_image_format="AUTO",
    export_animation_mode="ACTIONS",
    export_anim_slide_to_zero=True,
    export_optimize_animation_size=False,
)
bpy.ops.export_scene.gltf(filepath=out_glb, **common_export)
full_clips = _glb_animation_names(out_glb)
print("[AnimationBridge] Merged GLB clips:", full_clips)

clip_out = cfg.get("clip_out_glb") or ""
if clip_out:
    os.makedirs(os.path.dirname(clip_out), exist_ok=True)
    # Animation-only export: drop meshes, export the active action only.
    for o in list(bpy.data.objects):
        if o.type != "ARMATURE":
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.export_scene.gltf(
        filepath=clip_out,
        export_format="GLB",
        use_selection=False,
        export_animations=True,
        export_skins=True,
        export_morph=False,
        export_yup=True,
        export_apply=False,
        export_materials="EXPORT",
        export_animation_mode="ACTIVE_ACTIONS",
        export_anim_slide_to_zero=True,
        export_optimize_animation_size=False,
    )
    _rewrite_glb_animation_names(clip_out, [clip_name] * max(1, len(_glb_animation_names(clip_out))))
    print("[AnimationBridge] Animation-only clips:", _glb_animation_names(clip_out))

fps = target_fps
frames = int(round(fbx_action.frame_range[1] - fbx_action.frame_range[0])) + 1
meta = {
    "clip_name": clip_name,
    "frames": frames,
    "fps": fps,
    "duration_ms": int(round(frames / fps * 1000.0)),
    "loop": bool(cfg.get("loop")),
    "loop_blend_frames": blended,
    "clips": full_clips,
    "character_glb": out_glb,
    "clip_glb": clip_out or None,
}
meta_path = cfg.get("metadata_json") or ""
if meta_path:
    os.makedirs(os.path.dirname(meta_path), exist_ok=True)
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
print("[AnimationBridge] Animation export OK:", json.dumps(meta))
