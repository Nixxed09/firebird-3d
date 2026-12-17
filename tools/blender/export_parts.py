# One FBX per moving part, each with its origin on its own hinge, for guns the game drives part by part
# (the sixgun: cylinder, hammer, gate, rod, trigger, round, case). Run after forge.ps1 -Export:
#   blender -b --factory-startup --python tools/blender/export_parts.py -- <asset folder> <asset>
# Reads <asset>.glb, writes parts/<asset>_<part>.fbx and parts/parts.json (where each hinge is, in cm,
# in Unreal's axes: x forward, y right, z up).
import os, sys, json
import bpy

folder, asset = sys.argv[sys.argv.index("--") + 1:][:2]
out = os.path.join(folder, "parts")
os.makedirs(out, exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=os.path.join(folder, asset + ".glb"))
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(asset)]
where = {}
for o in meshes:
    m = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = m
    p = m.translation.copy()
    part = o.name[len(asset) + 1:]
    where[part] = [round(p.x * 100, 4), round(-p.y * 100, 4), round(p.z * 100, 4)]
    o.location = (0, 0, 0)
bpy.context.view_layer.update()
for o in meshes:
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, o.name + ".fbx"), use_selection=True, apply_scale_options="FBX_SCALE_UNITS",
                             axis_forward="-Y", axis_up="Z", mesh_smooth_type="FACE", object_types={"MESH"})
json.dump(where, open(os.path.join(out, "parts.json"), "w"), indent=1)
print("FORGE_PARTS_OK", json.dumps(where))
