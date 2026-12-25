r"""Import the Byzantine Hagia Sophia Pendentive Basilica (537 AD / 1888) Tier-1 AAA Kit into UE 5.8.

Follows OLD_WORLD_RESURRECTION_AAA_SYSTEM.md Tier-1 upgrades:
  1. Uses `aaa_material_kit.make_weathered_pbr_mat(...)` for world-space macro stone/mosaic patina
     and mandatory `SAMPLERTYPE_MASKS` on ORM textures (zero shader compile warnings!).
  2. Enables UE 5.8 Nanite (`aaa_material_kit.enable_nanite(sm)`) on every sculpted FBX mesh.
  3. Enforces `CTF_USE_COMPLEX_AS_SIMPLE` on walkable Byzantine Colonnade Bays, Imperial Facade, and Pulpits.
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
RAW_DIR = os.path.join(ROOT, "engine", "Content", "Firebird", "RawArt", "HagiaSophia")
MAT_DIR = "/Game/Firebird/Materials/HagiaSophia"
TEX_DIR = "/Game/Firebird/Materials/HagiaSophia/Textures"
MESH_DIR = "/Game/Firebird/ArtKitV01/HagiaSophia"

asset_tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary
eal = u.EditorAssetLibrary


def log(msg):
    u.log("FB_HS_IMPORT " + msg)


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


def make_const_mat(mat_name, rgb, rough=0.30, metal=0.90, emissive=None):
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
    for mname, prefix, w_str in (
        ("M_HS_ByzantineBrick",     "T_HS_ByzantineBrick",     0.12),
        ("M_HS_ProconnesianMarble", "T_HS_ProconnesianMarble", 0.10),
        ("M_HS_GoldMosaic",         "T_HS_GoldMosaic",         0.09),
        ("M_HS_VerdAntique",        "T_HS_VerdAntique",        0.08),
        ("M_HS_ImperialPorphyry",   "T_HS_ImperialPorphyry",   0.08),
        ("M_HS_OmphalionFloor",     "T_HS_OmphalionFloor",     0.08),
        ("M_HS_LeadDomeRoof",       "T_HS_LeadDomeRoof",       0.11),
    ):
        t_col = import_tex(f"{prefix}_BaseColor.png", f"{prefix}_BaseColor", True, False)
        t_nrm = import_tex(f"{prefix}_Normal.png", f"{prefix}_Normal", False, True)
        t_orm = import_tex(f"{prefix}_ORM.png", f"{prefix}_ORM", False, False)
        mats[mname] = aaa.make_weathered_pbr_mat(MAT_DIR, mname, t_col, t_nrm, t_orm, two_sided=False, weather_strength=w_str)

    mats["M_HS_AgedBronze"]  = make_const_mat("M_HS_AgedBronze",  (0.74, 0.56, 0.24), rough=0.26, metal=0.92)
    # Strictly 1900K warm Byzantine oil-lamp & candle glow (zero cool LED white ever!)
    mats["M_HS_CandleGlass"] = make_const_mat("M_HS_CandleGlass", (0.96, 0.72, 0.34), rough=0.22, metal=0.0, emissive=(2.7, 1.15, 0.30))

    for mesh_name, cas in (
        ("SM_HS_PendentiveDome", False),
        ("SM_HS_SemiDome",       False),
        ("SM_HS_ByzantineBay",   True),
        ("SM_HS_ImperialFacade", True),
        ("SM_HS_SpireTower",     False),
        ("SM_HS_Polycandelon",   False),
        ("SM_HS_StandingLamp",   False),
        ("SM_HS_ImperialPulpit", True),
        ("SM_HS_MarbleParapet",  False),
    ):
        import_mesh(mesh_name, mats, complex_as_simple=cas)

    log("DONE")
except Exception:
    u.log_error("FB_HS_IMPORT " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
