# Runs inside the editor: .\tools\ue-py.ps1 -Script tools\editor\import_glove.py
# The gloved hand piece by piece (tools/blender/export_parts.py), each a static mesh with its origin on its joint, into
# /Game/Firebird/Packs/PeriodArms/Glove, all wearing one material made from the baked textures. Hand code: FBSixgun.cpp.
import os, glob
os.environ["FB_FORGE_ONLY"] = "no_other_asset"
import unreal
here = os.path.dirname(os.path.abspath(__file__))
exec(compile(open(os.path.join(here, "import_forge_asset.py"), encoding="utf-8").read(), "import_forge_asset.py", "exec"))

src = os.path.join(root, "period_arms", "glove")
dest = "/Game/Firebird/Packs/PeriodArms/Glove"
tex = {k: import_texture(os.path.join(src, "textured", "glove_%s.png" % k), dest, "T_glove_" + k, k) for k in ("albedo", "normal", "orm")}
mat = build_material(dest, "glove", tex)
for fbx in sorted(glob.glob(os.path.join(src, "parts", "*.fbx"))):
    name = "SM_" + os.path.splitext(os.path.basename(fbx))[0]
    ui = unreal.FbxImportUI()
    ui.import_mesh, ui.import_as_skeletal, ui.import_materials, ui.import_textures, ui.import_animations = True, False, False, False, False
    ui.static_mesh_import_data.combine_meshes = True
    ui.static_mesh_import_data.auto_generate_collision = False
    ui.static_mesh_import_data.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name = fbx, dest, name
    t.automated, t.replace_existing, t.save, t.options = True, True, True, ui
    tools.import_asset_tasks([t])
    mesh = unreal.load_asset(dest + "/" + name)
    for i in range(len(mesh.static_materials)):
        mesh.set_material(i, mat)
    eal.save_asset(dest + "/" + name, only_if_is_dirty=False)
    b = mesh.get_bounding_box()
    unreal.log("FB_PY %s %d triangles, from %s to %s" % (name, mesh.get_num_triangles(0), [round(v, 2) for v in (b.min.x, b.min.y, b.min.z)], [round(v, 2) for v in (b.max.x, b.max.y, b.max.z)]))
unreal.log("FB_PY GLOVE DONE")
