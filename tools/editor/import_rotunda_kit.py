r"""Import the Restored Old-World Pantheon & Crystal Rotunda 2K PBR & Blender FBX kit into UE 5.8.

Enforces SAMPLERTYPE_MASKS on all ORM textures (zero shader compile warnings!) and
CTF_USE_COMPLEX_AS_SIMPLE on walkable colonnades, Pantheon portico, triumphal arches, astrolabe, and benches.
"""
import os
import traceback
import unreal as u

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW_DIR = os.path.join(ROOT, "engine", "Content", "Firebird", "RawArt", "Rotunda")
MAT_DIR = "/Game/Firebird/Materials/Rotunda"
TEX_DIR = "/Game/Firebird/Materials/Rotunda/Textures"
MESH_DIR = "/Game/Firebird/ArtKitV01/Rotunda"

asset_tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary
eal = u.EditorAssetLibrary


def log(msg):
    u.log("FB_ROT_IMPORT " + msg)


def import_tex(filename, asset_name, srgb=True, is_normal=False):
    src = os.path.join(RAW_DIR, filename)
    if not os.path.isfile(src):
        raise RuntimeError("Missing texture: " + src)
    task = u.AssetImportTask()
    task.filename = src
    task.destination_path = TEX_DIR
    task.destination_name = asset_name
    task.replace_existing = True
    task.automated = True
    task.save = True
    asset_tools.import_asset_tasks([task])
    tex = u.load_asset(f"{TEX_DIR}/{asset_name}")
    if not tex:
        raise RuntimeError("Failed to load texture: " + asset_name)
    tex.set_editor_property("srgb", srgb)
    if is_normal:
        tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_NORMALMAP)
    elif not srgb:
        tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_MASKS)
    eal.save_loaded_asset(tex)
    return tex


def make_pbr_mat(mat_name, prefix):
    t_col = import_tex(f"{prefix}_BaseColor.png", f"{prefix}_BaseColor", True, False)
    t_nrm = import_tex(f"{prefix}_Normal.png", f"{prefix}_Normal", False, True)
    t_orm = import_tex(f"{prefix}_ORM.png", f"{prefix}_ORM", False, False)

    full = f"{MAT_DIR}/{mat_name}"
    if eal.does_asset_exist(full):
        eal.delete_asset(full)
    mat = asset_tools.create_asset(mat_name, MAT_DIR, u.Material, u.MaterialFactoryNew())

    s_col = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, -240)
    s_col.texture = t_col
    mel.connect_material_property(s_col, "RGB", u.MaterialProperty.MP_BASE_COLOR)

    s_nrm = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, 40)
    s_nrm.texture = t_nrm
    s_nrm.sampler_type = u.MaterialSamplerType.SAMPLERTYPE_NORMAL
    mel.connect_material_property(s_nrm, "RGB", u.MaterialProperty.MP_NORMAL)

    s_orm = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, 300)
    s_orm.texture = t_orm
    s_orm.sampler_type = u.MaterialSamplerType.SAMPLERTYPE_MASKS
    mel.connect_material_property(s_orm, "R", u.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(s_orm, "G", u.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(s_orm, "B", u.MaterialProperty.MP_METALLIC)

    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


def make_const_mat(mat_name, rgb, rough=0.32, metal=0.88, emissive=None):
    full = f"{MAT_DIR}/{mat_name}"
    if eal.does_asset_exist(full):
        eal.delete_asset(full)
    mat = asset_tools.create_asset(mat_name, MAT_DIR, u.Material, u.MaterialFactoryNew())

    c = mel.create_material_expression(mat, u.MaterialExpressionConstant3Vector, -320, -180)
    c.constant = u.LinearColor(*rgb, 1.0)
    mel.connect_material_property(c, "", u.MaterialProperty.MP_BASE_COLOR)

    r = mel.create_material_expression(mat, u.MaterialExpressionConstant, -320, 40)
    r.r = float(rough)
    mel.connect_material_property(r, "", u.MaterialProperty.MP_ROUGHNESS)

    m = mel.create_material_expression(mat, u.MaterialExpressionConstant, -320, 160)
    m.r = float(metal)
    mel.connect_material_property(m, "", u.MaterialProperty.MP_METALLIC)

    if emissive:
        ec = mel.create_material_expression(mat, u.MaterialExpressionConstant3Vector, -320, 280)
        ec.constant = u.LinearColor(*emissive, 1.0)
        mel.connect_material_property(ec, "", u.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


def import_mesh(mesh_name, mats_by_name, complex_as_simple=False):
    src = os.path.join(RAW_DIR, f"{mesh_name}.fbx")
    if not os.path.isfile(src):
        raise RuntimeError("Missing FBX: " + src)
    opts = u.FbxImportUI()
    opts.import_mesh = True
    opts.import_textures = False
    opts.import_materials = False
    opts.automated_import_should_detect_type = False
    opts.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
    opts.static_mesh_import_data.combine_meshes = True
    opts.static_mesh_import_data.auto_generate_collision = not complex_as_simple
    opts.static_mesh_import_data.convert_scene = True

    task = u.AssetImportTask()
    task.filename = src
    task.destination_path = MESH_DIR
    task.destination_name = mesh_name
    task.replace_existing = True
    task.automated = True
    task.save = True
    task.options = opts
    asset_tools.import_asset_tasks([task])

    sm = u.load_asset(f"{MESH_DIR}/{mesh_name}")
    if not sm:
        raise RuntimeError("Failed to import mesh: " + mesh_name)
    if complex_as_simple:
        bs = sm.get_editor_property("body_setup")
        if bs:
            bs.set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)

    for idx, slot in enumerate(sm.static_materials):
        sname = str(slot.material_slot_name)
        mat = mats_by_name.get(sname)
        if not mat:
            for k, v in mats_by_name.items():
                if k in sname:
                    mat = v
                    break
        if mat:
            sm.set_material(idx, mat)
    eal.save_loaded_asset(sm)
    log(f"imported {mesh_name} ({len(sm.static_materials)} slots, complex={complex_as_simple})")


try:
    mats = {}
    for mname, prefix in (
        ("M_ROT_Travertine",    "T_ROT_Travertine"),
        ("M_ROT_CofferedStone", "T_ROT_CofferedStone"),
        ("M_ROT_RadialMarble",  "T_ROT_RadialMarble"),
        ("M_ROT_ImperialPorph", "T_ROT_ImperialPorph"),
        ("M_ROT_PatinaDome",    "T_ROT_PatinaDome"),
        ("M_ROT_DarkWalnut",    "T_ROT_DarkWalnut"),
    ):
        mats[mname] = make_pbr_mat(mname, prefix)

    mats["M_ROT_WroughtIron"] = make_const_mat("M_ROT_WroughtIron", (0.06, 0.06, 0.07), rough=0.46, metal=0.88)
    mats["M_ROT_AgedBronze"]  = make_const_mat("M_ROT_AgedBronze",  (0.70, 0.52, 0.23), rough=0.26, metal=0.92)
    # 1900K warm brazier embers (never cool LED white!)
    mats["M_ROT_CandleGlass"] = make_const_mat("M_ROT_CandleGlass", (0.96, 0.72, 0.36), rough=0.24, metal=0.0, emissive=(2.8, 1.16, 0.32))

    for mesh_name, cas in (
        ("SM_ROT_OculusDome",         False),
        ("SM_ROT_CorinthianBay",      True),
        ("SM_ROT_PantheonPortico",    True),
        ("SM_ROT_TriumphalArch",      True),
        ("SM_ROT_CelestialAstrolabe", True),
        ("SM_ROT_BronzeBrazier",      False),
        ("SM_ROT_MarbleExedraBench",  True),
        ("SM_ROT_GalleryBalustrade",  False),
    ):
        import_mesh(mesh_name, mats, complex_as_simple=cas)

    log("DONE")
except Exception:
    u.log_error("FB_ROT_IMPORT " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
