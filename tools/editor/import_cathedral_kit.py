r"""Import the Restored Old-World Grand Cathedral 2K PBR & Blender FBX kit into Unreal Engine 5.8.

Creates:
  - /Game/Firebird/Materials/Cathedral/M_CATH_* (10 materials: 7 2K PBR + WroughtIron, AgedBronze, CandleGlass)
  - /Game/Firebird/ArtKitV01/Cathedral/SM_CATH_* (10 sculpted Gothic architectural & prop meshes)
  - Enforces SAMPLERTYPE_MASKS on ORM textures (zero shader compile warnings!) and
    CTF_USE_COMPLEX_AS_SIMPLE on walkable pointed arches, triple Gothic portal facade, and carved oak pews.
"""
import os
import sys
import traceback
import unreal as u

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)
import aaa_material_kit as aaa  # noqa: E402

ROOT = os.path.abspath(os.path.join(THIS_DIR, "..", ".."))
RAW_DIR = os.path.join(ROOT, "engine", "Content", "Firebird", "RawArt", "Cathedral")
MAT_DIR = "/Game/Firebird/Materials/Cathedral"
TEX_DIR = "/Game/Firebird/Materials/Cathedral/Textures"
MESH_DIR = "/Game/Firebird/ArtKitV01/Cathedral"

asset_tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary
eal = u.EditorAssetLibrary


def log(msg):
    u.log("FB_CATH_IMPORT " + msg)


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
        raise RuntimeError("Failed to load imported texture: " + asset_name)
    tex.set_editor_property("srgb", srgb)
    if is_normal:
        tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_NORMALMAP)
    elif not srgb:
        tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_MASKS)
    eal.save_loaded_asset(tex)
    return tex


def make_pbr_mat(mat_name, prefix, emissive_boost=0.0):
    t_col = import_tex(f"{prefix}_BaseColor.png", f"{prefix}_BaseColor", True, False)
    t_nrm = import_tex(f"{prefix}_Normal.png", f"{prefix}_Normal", False, True)
    t_orm = import_tex(f"{prefix}_ORM.png", f"{prefix}_ORM", False, False)

    if emissive_boost <= 0.0:
        return aaa.make_weathered_pbr_mat(MAT_DIR, mat_name, t_col, t_nrm, t_orm, two_sided=False, weather_strength=0.11)

    full = f"{MAT_DIR}/{mat_name}"
    if eal.does_asset_exist(full):
        eal.delete_asset(full)
    mat = asset_tools.create_asset(mat_name, MAT_DIR, u.Material, u.MaterialFactoryNew())

    s_col = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, -240)
    s_col.texture = t_col
    mel.connect_material_property(s_col, "RGB", u.MaterialProperty.MP_BASE_COLOR)

    mul = mel.create_material_expression(mat, u.MaterialExpressionMultiply, -140, -100)
    mul.set_editor_property("const_b", float(emissive_boost))
    mel.connect_material_expressions(s_col, "RGB", mul, "A")
    mel.connect_material_property(mul, "", u.MaterialProperty.MP_EMISSIVE_COLOR)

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


def make_const_mat(mat_name, rgb, rough=0.35, metal=0.85, emissive=None):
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
    try:
        opts.static_mesh_import_data.build_nanite = True
    except Exception:
        pass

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
    nanite_ok = aaa.enable_nanite(sm, True)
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
    log(f"imported {mesh_name} ({len(sm.static_materials)} slots, complex={complex_as_simple}, nanite={nanite_ok})")


try:
    mats = {}
    for mname, prefix, em in (
        ("M_CATH_Limestone",    "T_CATH_Limestone",    0.0),
        ("M_CATH_CarvedStone",  "T_CATH_CarvedStone",  0.0),
        ("M_CATH_MarbleFloor",  "T_CATH_MarbleFloor",  0.0),
        ("M_CATH_ParvisCobble", "T_CATH_ParvisCobble", 0.0),
        ("M_CATH_CarvedOak",    "T_CATH_CarvedOak",    0.0),
        # Soft luminous stained-glass glow so rose windows & clerestory oculi radiate jewel-toned warmth day & night
        ("M_CATH_StainedGlass", "T_CATH_StainedGlass", 0.72),
        ("M_CATH_CopperRoof",   "T_CATH_CopperRoof",   0.0),
    ):
        mats[mname] = make_pbr_mat(mname, prefix, emissive_boost=em)

    mats["M_CATH_WroughtIron"] = make_const_mat("M_CATH_WroughtIron", (0.06, 0.06, 0.07), rough=0.46, metal=0.88)
    mats["M_CATH_AgedBronze"]  = make_const_mat("M_CATH_AgedBronze",  (0.68, 0.50, 0.22), rough=0.28, metal=0.92)
    # Strict 1900K warm amber tallow candle flame glow (zero bright LED white!)
    mats["M_CATH_CandleGlass"] = make_const_mat("M_CATH_CandleGlass", (0.95, 0.78, 0.48), rough=0.22, metal=0.0, emissive=(2.8, 1.18, 0.34))

    for mesh_name, cas in (
        ("SM_CATH_GothicNaveBay",  True),
        ("SM_CATH_ClerestoryBay",  False),
        ("SM_CATH_VaultRibArch",   False),
        ("SM_CATH_RoseFacade",     True),
        ("SM_CATH_BellTower",      False),
        ("SM_CATH_FlyingButtress", False),
        ("SM_CATH_PipeOrgan",      False),
        ("SM_CATH_RingChandelier", False),
        ("SM_CATH_Candelabra",     False),
        ("SM_CATH_OakPew",         True),
    ):
        import_mesh(mesh_name, mats, complex_as_simple=cas)

    log("DONE")
except Exception:
    u.log_error("FB_CATH_IMPORT " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
