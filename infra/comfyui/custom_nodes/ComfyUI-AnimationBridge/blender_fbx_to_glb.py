import sys, os, math, bpy
import numpy as np
from mathutils import Matrix

# ---------------------------------------------------------------------------
# Arm clearance: keep short/chibi arms from sinking into a wide torso.
# Runs on the imported FBX armature + skinned mesh before glTF export.
# ---------------------------------------------------------------------------
_TORSO_GROUPS = ("hips", "pelvis", "spine", "chest", "neck", "torso", "waist", "abdomen")


def _is_torso_group(name):
    n = name.lower()
    return n in ("hips", "pelvis", "neck", "chest") or n.startswith("spine") or "chest" in n or "torso" in n


def _build_torso_collider(arm, mesh_objs):
    arm_inv = arm.matrix_world.inverted()
    pts = []
    for mo in mesh_objs:
        names = {g.index: g.name for g in mo.vertex_groups}
        M = arm_inv @ mo.matrix_world
        for v in mo.data.vertices:
            if not v.groups:
                continue
            tw = sum(g.weight for g in v.groups if _is_torso_group(names.get(g.group, "")))
            if tw > 0.5:
                p = M @ v.co
                pts.append((p.x, p.y, p.z))
    if len(pts) < 20:
        return None
    P = np.array(pts)
    zmin, zmax = float(P[:, 2].min()), float(P[:, 2].max())
    nbins = 16
    edges = np.linspace(zmin, zmax, nbins + 1)
    zc, rx, ry, cy = [], [], [], []
    for i in range(nbins):
        q = P[(P[:, 2] >= edges[i]) & (P[:, 2] <= edges[i + 1] + 1e-9)]
        if len(q) < 8:
            continue
        zc.append(0.5 * (edges[i] + edges[i + 1]))
        rx.append(float(np.percentile(np.abs(q[:, 0]), 98)))
        ylo, yhi = float(np.percentile(q[:, 1], 2)), float(np.percentile(q[:, 1], 98))
        ry.append(0.5 * (yhi - ylo))
        cy.append(0.5 * (yhi + ylo))
    if len(zc) < 3:
        return None
    return {"z": np.array(zc), "rx": np.array(rx), "ry": np.array(ry), "cy": np.array(cy)}


def _point_hits_torso(p, radius, coll):
    z = p[2]
    if z < coll["z"][0] or z > coll["z"][-1]:
        return False
    rx = float(np.interp(z, coll["z"], coll["rx"])) + radius
    ry = float(np.interp(z, coll["z"], coll["ry"])) + radius
    cy = float(np.interp(z, coll["z"], coll["cy"]))
    if rx < 1e-6 or ry < 1e-6:
        return False
    return (p[0] * p[0]) / (rx * rx) + ((p[1] - cy) * (p[1] - cy)) / (ry * ry) < 1.0


def _limb_radii(arm, mesh_objs, bone_names):
    arm_inv = arm.matrix_world.inverted()
    out = {}
    for bn in bone_names:
        bone = arm.data.bones.get(bn)
        if bone is None:
            out[bn] = 0.05
            continue
        a = np.array(bone.head_local, dtype=float)
        b = np.array(bone.tail_local, dtype=float)
        ab = b - a
        denom = float(np.dot(ab, ab)) + 1e-12
        ds = []
        for mo in mesh_objs:
            names = {g.index: g.name for g in mo.vertex_groups}
            M = arm_inv @ mo.matrix_world
            for v in mo.data.vertices:
                if not v.groups:
                    continue
                best = max(v.groups, key=lambda g: g.weight)
                if names.get(best.group, "") != bn:
                    continue
                p = np.array(M @ v.co, dtype=float)
                t = np.clip(np.dot(p - a, ab) / denom, 0.0, 1.0)
                ds.append(float(np.linalg.norm(p - (a + t * ab))))
        out[bn] = float(np.percentile(ds, 50)) if len(ds) >= 5 else 0.05
    return out


def _rot_y(v, alpha):
    c, s = math.cos(alpha), math.sin(alpha)
    return np.array([c * v[0] + s * v[2], v[1], -s * v[0] + c * v[2]])


def _side_collides(arm, side, coll, side_radii, theta_deg):
    P = arm.pose.bones
    try:
        up, fore, hand = P[side + "Arm"], P[side + "ForeArm"], P[side + "Hand"]
    except KeyError:
        return False
    sh = np.array(up.head, dtype=float)
    el = np.array(fore.head, dtype=float)
    wr = np.array(hand.head, dtype=float)
    tip = np.array(hand.tail, dtype=float)
    alpha = math.radians(-theta_deg if side == "Left" else theta_deg)
    tests = [
        (el, side_radii["UpperArm"]),
        (el + 0.5 * (wr - el), side_radii["ForeArm"]),
        (wr, side_radii["ForeArm"]),
        (wr + 0.5 * (tip - wr), side_radii["Hand"]),
        (tip, side_radii["Hand"]),
    ]
    for p, rad in tests:
        q = sh + _rot_y(p - sh, alpha)
        if _point_hits_torso(q, rad, coll):
            return True
    return False


def _arm_is_lowered(arm, side, rest_reach):
    P = arm.pose.bones
    try:
        sh = np.array(P[side + "Arm"].head, dtype=float)
        wr = np.array(P[side + "Hand"].head, dtype=float)
    except KeyError:
        return False
    drop = sh[2] - wr[2]
    return drop > 0.40 * rest_reach


def _min_abduction(arm, side, coll, side_radii, max_deg=90.0, step=2.0):
    if not _side_collides(arm, side, coll, side_radii, 0.0):
        return 0.0
    deg = step
    while deg <= max_deg + 1e-6:
        if not _side_collides(arm, side, coll, side_radii, deg):
            return deg
        deg += step
    return 0.0


def _smooth_angles(raw, window=7):
    raw = np.array(raw, dtype=float)
    if len(raw) < 3 or raw.max() <= 0:
        return raw
    # median filter removes isolated single-frame collision spikes
    k = 5
    pad = k // 2
    padded = np.pad(raw, pad, mode="edge")
    med = np.array([np.median(padded[i:i + k]) for i in range(len(raw))])
    if med.max() <= 0:
        return med
    pad = window // 2
    padded = np.pad(med, pad, mode="edge")
    sm = np.convolve(padded, np.ones(window) / window, mode="same")[pad:pad + len(med)]
    return np.maximum(med, sm)


def fix_arm_body_collisions(arm, mesh_objs):
    if arm.animation_data is None or arm.animation_data.action is None:
        return
    coll = _build_torso_collider(arm, mesh_objs)
    if coll is None:
        return
    bn_list = ["LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand"]
    if any(bn not in arm.pose.bones for bn in ("LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand")):
        return
    radii_all = _limb_radii(arm, mesh_objs, bn_list)
    cap = max(0.02, 0.15 * float(np.max(coll["rx"])))
    radii_all = {k: min(v, cap) for k, v in radii_all.items()}
    side_radii = {
        "Left": {"UpperArm": radii_all["LeftArm"], "ForeArm": radii_all["LeftForeArm"], "Hand": radii_all["LeftHand"]},
        "Right": {"UpperArm": radii_all["RightArm"], "ForeArm": radii_all["RightForeArm"], "Hand": radii_all["RightHand"]},
    }
    action = arm.animation_data.action
    f0, f1 = int(round(action.frame_range[0])), int(round(action.frame_range[1]))
    scene = bpy.context.scene
    rest_reach = {}
    for side in ("Left", "Right"):
        ub = arm.data.bones.get(side + "Arm"); hb = arm.data.bones.get(side + "Hand")
        rest_reach[side] = float(np.linalg.norm(np.array(hb.head_local) - np.array(ub.head_local))) if (ub and hb) else 0.3
    raw = {"Left": [], "Right": []}
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        for side in ("Left", "Right"):
            if _arm_is_lowered(arm, side, rest_reach[side]):
                raw[side].append(_min_abduction(arm, side, coll, side_radii[side]))
            else:
                raw[side].append(0.0)
    smooth = {side: _smooth_angles(np.array(raw[side]), window=7) for side in ("Left", "Right")}
    if not any(max(raw[side]) > 0 for side in ("Left", "Right")):
        return
    for bn in ("LeftArm", "RightArm"):
        if arm.pose.bones[bn].rotation_mode != "QUATERNION":
            print("[AnimationBridge] Arm clearance skipped: non-quaternion rotation on", bn)
            return
    print("[AnimationBridge] Arm clearance:",
          "L max %d deg (%d frames), R max %d deg (%d frames)" % (
              max(smooth["Left"]), int((np.array(raw["Left"]) > 0).sum()),
              max(smooth["Right"]), int((np.array(raw["Right"]) > 0).sum())))
    prev_q = {}
    for fi, f in enumerate(range(f0, f1 + 1)):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        for side in ("Left", "Right"):
            theta = float(smooth[side][fi])
            pb = arm.pose.bones[side + "Arm"]
            if theta > 0.25:
                alpha = math.radians(-theta if side == "Left" else theta)
                sh = np.array(pb.head, dtype=float)
                c, s = math.cos(alpha), math.sin(alpha)
                Ry = np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], dtype=float)
                T = np.eye(4); T[:3, 3] = sh
                Tinv = np.eye(4); Tinv[:3, 3] = -sh
                pb.matrix = Matrix((T @ Ry @ Tinv @ np.array(pb.matrix, dtype=float)).tolist())
                bpy.context.view_layer.update()
            if smooth[side].max() > 0:
                q = pb.rotation_quaternion.copy()
                if side in prev_q and q.dot(prev_q[side]) < 0:
                    q.negate()
                    pb.rotation_quaternion = q
                prev_q[side] = q.copy()
                pb.keyframe_insert(data_path="rotation_quaternion", frame=f)
    scene.frame_set(f0)


argv = sys.argv[sys.argv.index("--") + 1:]
in_fbx, out_glb = argv[0], argv[1]
source_glb = argv[2] if len(argv) > 2 and argv[2] else ""
os.makedirs(os.path.dirname(out_glb), exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=in_fbx, use_anim=True, ignore_leaf_bones=False, automatic_bone_orientation=False)
fbx_meshes = [o for o in bpy.data.objects if o.type == 'MESH']
# HY-Motion's retargeted FBX carries an unskinned helper "Icosphere"; drop unskinned meshes.
for o in list(fbx_meshes):
    skinned = any(m.type == 'ARMATURE' for m in o.modifiers) or (o.parent is not None and o.parent.type == 'ARMATURE')
    if not skinned:
        print("[AnimationBridge] Removing unskinned helper mesh:", o.name)
        fbx_meshes.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)
print("[AnimationBridge] FBX meshes:", [(o.name, len(o.data.materials), len(o.data.uv_layers)) for o in fbx_meshes])

# Keep arms/forearms/hands outside the torso silhouette where the character is chibi/short-armed.
try:
    for arm in [o for o in bpy.data.objects if o.type == 'ARMATURE']:
        skinned_meshes = [o for o in fbx_meshes if any(m.type == 'ARMATURE' and m.object == arm for m in o.modifiers)]
        if skinned_meshes:
            fix_arm_body_collisions(arm, skinned_meshes)
except Exception as e:
    print("[AnimationBridge] Arm clearance skipped:", repr(e))

if source_glb and os.path.isfile(source_glb):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=source_glb)
    new_objs = [o for o in bpy.data.objects if o not in before]
    src_meshes = [o for o in new_objs if o.type == 'MESH']
    print("[AnimationBridge] Source GLB meshes:", [(o.name, len(o.data.materials)) for o in src_meshes])
    used = set()
    for mo in fbx_meshes:
        if not mo.data.materials:
            continue
        # prefer same name, else first unused with same material slot count
        cand = next((s for s in src_meshes if s.name == mo.name or s.name.split('.')[0] == mo.name.split('.')[0]), None)
        if cand is None or len(cand.data.materials) != len(mo.data.materials):
            cand = next((s for s in src_meshes if s not in used and len(s.data.materials) == len(mo.data.materials)), None)
        if cand is None:
            cand = next((s for s in src_meshes if s not in used), None)
        if cand is not None:
            used.add(cand)
            mats = list(cand.data.materials)
            for i in range(len(mo.data.materials)):
                mo.data.materials[i] = mats[min(i, len(mats) - 1)]
            print("[AnimationBridge] Reassigned materials from", cand.name, "->", mo.name, [m.name for m in mo.data.materials if m])
    # remove helper source objects (keep materials/images)
    for o in new_objs:
        bpy.data.objects.remove(o, do_unlink=True)

bpy.ops.export_scene.gltf(
    filepath=out_glb,
    export_format='GLB',
    use_selection=False,
    export_animations=True,
    export_skins=True,
    export_morph=True,
    export_yup=True,
    export_apply=False,
    export_animation_mode='ACTIONS',
    export_materials='EXPORT',
    export_image_format='AUTO',
)
print("[AnimationBridge] FBX -> GLB OK:", out_glb)
