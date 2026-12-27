r"""Import the Milan Galleria Vittorio Emanuele II (1877) TIER-2 PHOTOREAL AAA Kit into UE 5.8.

Tier-2 Photoreal Upgrades:
  1. 2K Photographic Milanese PBRs (Lombardy stone, Milan ochre stucco, Savoy mosaic octagon floor,
     Piazza del Duomo paving, riveted cast iron ribs, frosted glass skylight) + scanned dark boutique walnut.
  2. `aaa_material_kit.make_tier2_photoreal_mat(...)` with rainwater puddles on Piazza del Duomo paving,
     honed reflective sheen on the Galleria mosaic floor, and base-of-wall dampness on stone & stucco!
  3. `aaa_material_kit.make_foliage_masked_mat(...)` for two-sided RGBA Italian Bay Laurel & balcony vines.
  4. UE 5.8 Nanite enabled on all 7 architectural/metal meshes (`nanite=False` on masked foliage meshes).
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
RAW_DIR = os.path.join(ROOT, "engine", "Content", "Firebird", "RawArt", "Galleria")
MAT_DIR = "/Game/Firebird/Materials/Galleria"
TEX_DIR = "/Game/Firebird/Materials/Galleria/Textures"
MESH_DIR = "/Game/Firebird/ArtKitV01/Galleria"

asset_tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary
eal = u.EditorAssetLibrary


def log(msg):
    u.log("FB_GAL_IMPORT " + msg)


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


def make_const_mat(mat_name, rgb, rough=0.28, metal=0.92, emissive=None):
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


def import_mesh(mesh_name, mats_by_name, complex_as_simple=False, nanite=True):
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
        opts.static_mesh_import_data.build_nanite = bool(nanite)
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

    nanite_ok = aaa.enable_nanite(sm, bool(nanite)) if nanite else False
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
    tier2_specs = (
        ("M_GAL_LombardyStone",  "T_GAL_LombardyStone",  dict(weather_strength=0.12, ground_damp_z=0.0, ground_damp_height=165.0, ground_damp_darken=0.72)),
        ("M_GAL_MilanOchre",     "T_GAL_MilanOchre",     dict(weather_strength=0.14, ground_damp_z=0.0, ground_damp_height=140.0, ground_damp_darken=0.76)),
        ("M_GAL_MosaicOctagon",  "T_GAL_MosaicOctagon",  dict(weather_strength=0.08, puddle_strength=0.38)),
        ("M_GAL_PiazzaPaving",   "T_GAL_PiazzaPaving",   dict(weather_strength=0.12, puddle_strength=0.68)),
        ("M_GAL_BoutiqueWalnut", "T_GAL_BoutiqueWalnut", dict(weather_strength=0.08)),
        ("M_GAL_CastIronRibs",   "T_GAL_CastIronRibs",   dict(weather_strength=0.08)),
        ("M_GAL_GlassSkylight",  "T_GAL_GlassSkylight",  dict(two_sided=True, weather_strength=0.05)),
    )
    for mname, prefix, kw in tier2_specs:
        t_col = import_tex(f"{prefix}_BaseColor.png", f"{prefix}_BaseColor", True, False)
        t_nrm = import_tex(f"{prefix}_Normal.png", f"{prefix}_Normal", False, True)
        t_orm = import_tex(f"{prefix}_ORM.png", f"{prefix}_ORM", False, False)
        mats[mname] = aaa.make_tier2_photoreal_mat(MAT_DIR, mname, t_col, t_nrm, t_orm, **kw)

    t_fc = import_tex("T_GAL_LaurelFoliage_BaseColor.png", "T_GAL_LaurelFoliage_BaseColor", True, False)
    t_fn = import_tex("T_GAL_LaurelFoliage_Normal.png", "T_GAL_LaurelFoliage_Normal", False, True)
    t_fo = import_tex("T_GAL_LaurelFoliage_ORM.png", "T_GAL_LaurelFoliage_ORM", False, False)
    mats["M_GAL_LaurelFoliage"] = aaa.make_foliage_masked_mat(MAT_DIR, "M_GAL_LaurelFoliage", t_fc, t_fn, t_fo)
    # Alias legacy CypressFoliage slot cleanly to our real botanical laurel material!
    mats["M_GAL_CypressFoliage"] = mats["M_GAL_LaurelFoliage"]

    mats["M_GAL_AgedBronze"]  = make_const_mat("M_GAL_AgedBronze",  (0.74, 0.56, 0.24), rough=0.25, metal=0.92)
    # Strictly 1900K warm amber gas/candlelight (zero cool LED white ever!)
    mats["M_GAL_CandleGlass"] = make_const_mat("M_GAL_CandleGlass", (0.95, 0.72, 0.36), rough=0.22, metal=0.0, emissive=(2.7, 1.15, 0.30))

    for mesh_name, cas, use_nanite in (
        ("SM_GAL_TriumphalArch",    True,  True),
        ("SM_GAL_ArcadeBay",        True,  True),
        ("SM_GAL_OctagonGlassDome", False, True),
        ("SM_GAL_GlassBarrelVault", False, True),
        ("SM_GAL_GalleriaLamp",     False, True),
        ("SM_GAL_BistroTable",      True,  True),
        ("SM_GAL_PlanterUrn",       False, False),
        ("SM_GAL_PromenadeRail",    False, True),
        ("SM_GAL_PottedLaurelTree", False, False),
        ("SM_GAL_BalconyIvy",       False, False),
    ):
        import_mesh(mesh_name, mats, complex_as_simple=cas, nanite=use_nanite)

    log("DONE")
except Exception:
    u.log_error("FB_GAL_IMPORT " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
