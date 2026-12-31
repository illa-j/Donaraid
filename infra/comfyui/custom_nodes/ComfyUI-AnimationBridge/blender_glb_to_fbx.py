import sys, os, bpy
argv = sys.argv[sys.argv.index("--") + 1:]
in_glb, out_fbx = argv[0], argv[1]
os.makedirs(os.path.dirname(out_fbx), exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=in_glb)
bpy.ops.export_scene.fbx(
    filepath=out_fbx,
    use_selection=False,
    object_types={'ARMATURE', 'MESH', 'EMPTY'},
    add_leaf_bones=False,
    bake_anim=False,
    path_mode='COPY',
    embed_textures=True,
    axis_forward='-Z',
    axis_up='Y',
    apply_scale_options='FBX_SCALE_ALL',
    use_space_transform=True,
    use_mesh_modifiers=True,
    mesh_smooth_type='FACE',
)
print("[AnimationBridge] GLB -> FBX OK:", out_fbx)
