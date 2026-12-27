r"""Import the TIER-2 PHOTOREAL Sunken Cathedral Cloister & Catacomb Crypt Kit into UE 5.8.

Tier-2 AAA Upgrades:
  1. 2K photographic & scanned PBR textures (`compile_tier2_sunken_crypt_pbr.py`).
  2. `aaa_material_kit.make_tier2_photoreal_mat(...)`:
     - Base-of-wall ground dampness & moss/grime height gradient (`WorldPosition.Z`) on stone & basalt walls.
     - Reflective rainwater puddles (`puddle_strength`) on Cloister Courtyard slate and Flooded Crypt marble!
  3. `aaa_material_kit.make_foliage_masked_mat(...)`:
     - Real alpha-cutout two-sided botanical `M_SC_CloisterIvy` for climbing vines & gnarled courtyard trees.
  4. UE 5.8 Nanite (`enable_nanite`) on all high-poly displaced stone meshes (kept off masked foliage cards
     if alpha-clipping needs crisp standard rendering, or enabled cleanly on all stone).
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
RAW_DIR = os.path.join(ROOT, "engine", "Content", "Firebird", "RawArt", "SunkenCrypt")
MAT_DIR = "/Game/Firebird/Materials/SunkenCrypt"
TEX_DIR = "/Game/Firebird/Materials/SunkenCrypt/Textures"
MESH_DIR = "/Game/Firebird/ArtKitV01/SunkenCrypt"

asset_tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary
eal = u.EditorAssetLibrary


def log(msg):
    u.log("FB_SC_IMPORT " + msg)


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


def import_mesh(mesh_name, mats_by_name, complex_as_simple=False, use_nanite=True):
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
    if use_nanite:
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

    nanite_ok = aaa.enable_nanite(sm, use_nanite)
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
    # Tier-2 Photoreal 2K Master Materials with ground-dampness height gradients & rainwater puddles!
    for mname, prefix, w_str, damp_z, puddle in (
        ("M_SC_LutetianStone", "T_SC_LutetianStone", 0.13,    0.0, 0.00),
        ("M_SC_CloisterSlate", "T_SC_CloisterSlate", 0.11,   None, 0.72),
        ("M_SC_CryptBasalt",   "T_SC_CryptBasalt",   0.14, -714.0, 0.00),
        ("M_SC_OssuaryWall",   "T_SC_OssuaryWall",   0.12, -714.0, 0.00),
        ("M_SC_FloodedMarble", "T_SC_FloodedMarble", 0.08,   None, 0.88),
        ("M_SC_AgedTimber",    "T_SC_AgedTimber",    0.09,   None, 0.00),
        ("M_SC_PatinaRoof",    "T_SC_PatinaRoof",    0.12,   None, 0.00),
    ):
        t_col = import_tex(f"{prefix}_BaseColor.png", f"{prefix}_BaseColor", True, False)
        t_nrm = import_tex(f"{prefix}_Normal.png", f"{prefix}_Normal", False, True)
        t_orm = import_tex(f"{prefix}_ORM.png", f"{prefix}_ORM", False, False)
        mats[mname] = aaa.make_tier2_photoreal_mat(
            MAT_DIR, mname, t_col, t_nrm, t_orm,
            two_sided=False, weather_strength=w_str,
            ground_damp_z=damp_z, ground_damp_height=115.0, ground_damp_darken=0.62,
            puddle_strength=puddle,
        )

    # Tier-2 Masked Botanical Ivy & Tree Foliage Material (real photographic English Ivy!)
    t_ivy_col = import_tex("T_SC_CloisterIvy_BaseColor.png", "T_SC_CloisterIvy_BaseColor", True, False)
    t_ivy_nrm = import_tex("T_SC_CloisterIvy_Normal.png", "T_SC_CloisterIvy_Normal", False, True)
    t_ivy_orm = import_tex("T_SC_CloisterIvy_ORM.png", "T_SC_CloisterIvy_ORM", False, False)
    mats["M_SC_CloisterIvy"] = aaa.make_foliage_masked_mat(MAT_DIR, "M_SC_CloisterIvy", t_ivy_col, t_ivy_nrm, t_ivy_orm)

    mats["M_SC_WroughtIron"] = make_const_mat("M_SC_WroughtIron", (0.06, 0.06, 0.07), rough=0.42, metal=0.90)
    mats["M_SC_AgedBronze"]  = make_const_mat("M_SC_AgedBronze",  (0.66, 0.49, 0.22), rough=0.28, metal=0.92)
    # Strictly 1900K warm beeswax tallow candle flame
    mats["M_SC_CandleGlass"] = make_const_mat("M_SC_CandleGlass", (0.96, 0.70, 0.32), rough=0.22, metal=0.0, emissive=(2.7, 1.12, 0.28))

    for mesh_name, cas, nanite in (
        ("SM_SC_CloisterBay",   True,  True),
        ("SM_SC_CloisterWell",  True,  True),
        ("SM_SC_CryptPortal",   True,  True),
        ("SM_SC_CryptVaultBay", False, True),
        ("SM_SC_Sarcophagus",   True,  True),
        ("SM_SC_TallowBrazier", False, True),
        ("SM_SC_CloisterLamp",  False, True),
        ("SM_SC_CryptAltar",    True,  True),
        ("SM_SC_StoneRubble",   False, True),
        ("SM_SC_IvyCluster",    False, False),
        ("SM_SC_GnarledTree",   False, False),
    ):
        import_mesh(mesh_name, mats, complex_as_simple=cas, use_nanite=nanite)

    log("DONE")
except Exception:
    u.log_error("FB_SC_IMPORT " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
