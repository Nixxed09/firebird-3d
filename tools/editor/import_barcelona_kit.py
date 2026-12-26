#!/usr/bin/env python3
r"""
Imports the 1859-1888 Barcelona Plaça Reial 2K PBR Texture Suite & 5 Blender FBX Meshes into Unreal 5.8,
builds clean PBR materials, and binds every FBX material slot cleanly by name.
Run via: .\tools\ue-barcelona.ps1 -SkipBuild (or full build)
"""
import os
import sys
import traceback
import unreal as u

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)
import aaa_material_kit as aaa  # noqa: E402

E = u.EditorAssetLibrary
L = u.MaterialEditingLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()

RAW_DIR = os.path.abspath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", "engine", "Content", "Firebird", "RawArt", "Barcelona"
))
TEX_DEST = "/Game/Firebird/Materials/Barcelona/Textures"
MAT_DEST = "/Game/Firebird/Materials/Barcelona"
MESH_DEST = "/Game/Firebird/ArtKitV01/Barcelona"


def log(msg):
    u.log("FB_BCN_IMPORT " + msg)


def import_tex(filename, is_srgb=True, is_normal=False):
    src = os.path.join(RAW_DIR, filename)
    if not os.path.exists(src):
        raise RuntimeError("Missing texture: " + src)
    name = os.path.splitext(filename)[0]
    asset_path = TEX_DEST + "/" + name
    task = u.AssetImportTask()
    task.filename = src
    task.destination_path = TEX_DEST
    task.destination_name = name
    task.replace_existing = True
    task.automated = True
    task.save = True
    TOOLS.import_asset_tasks([task])
    tex = u.load_asset(asset_path)
    if not tex:
        raise RuntimeError("Failed to load imported texture: " + asset_path)
    tex.set_editor_property("srgb", is_srgb)
    if is_normal:
        tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_NORMALMAP)
    elif not is_srgb:
        tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_MASKS)
    E.save_asset(asset_path, only_if_is_dirty=False)
    return tex


def make_pbr_mat(name, tex_prefix, tile=1.0, rough_scale=1.0, tint=(1.0, 1.0, 1.0), world_span=0.0):
    path = MAT_DEST + "/" + name
    if E.does_asset_exist(path):
        m = u.load_asset(path)
        L.delete_all_material_expressions(m)
    else:
        m = TOOLS.create_asset(name, MAT_DEST, u.Material, u.MaterialFactoryNew())

    bc = u.load_asset(f"{TEX_DEST}/T_BCN_{tex_prefix}_BaseColor")
    nm = u.load_asset(f"{TEX_DEST}/T_BCN_{tex_prefix}_Normal")
    orm = u.load_asset(f"{TEX_DEST}/T_BCN_{tex_prefix}_ORM")

    if world_span > 0.0:
        # World-aligned seamless paving for expansive plaza floor
        m.set_editor_property("tangent_space_normal", False)
        fn = "/Engine/Functions/Engine_MaterialFunctions01/Texturing/"

        def wsample(tex, y, is_norm=False):
            obj = L.create_material_expression(m, u.MaterialExpressionTextureObject, -900, y)
            obj.set_editor_property("texture", tex)
            if is_norm:
                obj.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            dim = L.create_material_expression(m, u.MaterialExpressionConstant3Vector, -900, y + 120)
            dim.set_editor_property("constant", u.LinearColor(world_span, world_span, world_span, 0.0))
            call = L.create_material_expression(m, u.MaterialExpressionMaterialFunctionCall, -600, y)
            call.set_editor_property("material_function", u.load_asset(fn + ("WorldAlignedNormal" if is_norm else "WorldAlignedTexture")))
            pins = [str(n) for n in L.get_material_expression_input_names(call)]
            for want, src in (("TextureObject", obj), ("TextureSize", dim)):
                pin = next(n for n in pins if n.replace(" ", "").startswith(want))
                L.connect_material_expressions(src, "", call, pin)
            return call

        c_node = wsample(bc, -120, False)
        if tint != (1.0, 1.0, 1.0):
            t_col = L.create_material_expression(m, u.MaterialExpressionConstant3Vector, -420, -280)
            t_col.set_editor_property("constant", u.LinearColor(tint[0], tint[1], tint[2], 1.0))
            mul_c = L.create_material_expression(m, u.MaterialExpressionMultiply, -220, -120)
            L.connect_material_expressions(c_node, "XYZ Texture", mul_c, "A")
            L.connect_material_expressions(t_col, "", mul_c, "B")
            L.connect_material_property(mul_c, "", u.MaterialProperty.MP_BASE_COLOR)
        else:
            L.connect_material_property(c_node, "XYZ Texture", u.MaterialProperty.MP_BASE_COLOR)
        r_c = L.create_material_expression(m, u.MaterialExpressionConstant, -260, 120)
        r_c.set_editor_property("r", 0.46 * rough_scale)
        L.connect_material_property(r_c, "", u.MaterialProperty.MP_ROUGHNESS)
        n_node = wsample(nm, 260, True)
        L.connect_material_property(n_node, "XYZ Texture", u.MaterialProperty.MP_NORMAL)
    else:
        tc = L.create_material_expression(m, u.MaterialExpressionTextureCoordinate, -760, 0)
        tc.set_editor_property("u_tiling", tile)
        tc.set_editor_property("v_tiling", tile)

        s_bc = L.create_material_expression(m, u.MaterialExpressionTextureSample, -680, -180)
        s_bc.set_editor_property("texture", bc)
        L.connect_material_expressions(tc, "", s_bc, "UVs")
        # Tier-1 AAA world-space macro stone/stucco weathering breakup (eliminates repeating bay tiling!)
        wp = L.create_material_expression(m, u.MaterialExpressionWorldPosition, -980, -340)
        noise = L.create_material_expression(m, u.MaterialExpressionNoise, -760, -340)
        try:
            noise.set_editor_property("scale", 0.0024)
            noise.set_editor_property("levels", 3)
            noise.set_editor_property("output_min", 0.0)
            noise.set_editor_property("output_max", 1.0)
        except Exception:
            pass
        L.connect_material_expressions(wp, "", noise, "Position")
        c_wa = L.create_material_expression(m, u.MaterialExpressionConstant, -620, -400)
        c_wa.r = 0.89
        c_wb = L.create_material_expression(m, u.MaterialExpressionConstant, -620, -330)
        c_wb.r = 1.05
        w_lerp = L.create_material_expression(m, u.MaterialExpressionLinearInterpolate, -460, -360)
        L.connect_material_expressions(c_wa, "", w_lerp, "A")
        L.connect_material_expressions(c_wb, "", w_lerp, "B")
        L.connect_material_expressions(noise, "", w_lerp, "Alpha")
        w_mul = L.create_material_expression(m, u.MaterialExpressionMultiply, -320, -240)
        L.connect_material_expressions(s_bc, "RGB", w_mul, "A")
        L.connect_material_expressions(w_lerp, "", w_mul, "B")

        if tint != (1.0, 1.0, 1.0):
            t_col = L.create_material_expression(m, u.MaterialExpressionConstant3Vector, -460, -120)
            t_col.set_editor_property("constant", u.LinearColor(tint[0], tint[1], tint[2], 1.0))
            mul_c = L.create_material_expression(m, u.MaterialExpressionMultiply, -180, -180)
            L.connect_material_expressions(w_mul, "", mul_c, "A")
            L.connect_material_expressions(t_col, "", mul_c, "B")
            L.connect_material_property(mul_c, "", u.MaterialProperty.MP_BASE_COLOR)
        else:
            L.connect_material_property(w_mul, "", u.MaterialProperty.MP_BASE_COLOR)

        s_orm = L.create_material_expression(m, u.MaterialExpressionTextureSample, -480, 60)
        s_orm.set_editor_property("texture", orm)
        s_orm.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_MASKS)
        L.connect_material_expressions(tc, "", s_orm, "UVs")
        L.connect_material_property(s_orm, "R", u.MaterialProperty.MP_AMBIENT_OCCLUSION)
        if abs(rough_scale - 1.0) > 0.01:
            rc = L.create_material_expression(m, u.MaterialExpressionConstant, -420, 220)
            rc.set_editor_property("r", rough_scale)
            rm = L.create_material_expression(m, u.MaterialExpressionMultiply, -200, 110)
            L.connect_material_expressions(s_orm, "G", rm, "A")
            L.connect_material_expressions(rc, "", rm, "B")
            L.connect_material_property(rm, "", u.MaterialProperty.MP_ROUGHNESS)
        else:
            L.connect_material_property(s_orm, "G", u.MaterialProperty.MP_ROUGHNESS)
        L.connect_material_property(s_orm, "B", u.MaterialProperty.MP_METALLIC)

        s_nm = L.create_material_expression(m, u.MaterialExpressionTextureSample, -480, 320)
        s_nm.set_editor_property("texture", nm)
        s_nm.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        L.connect_material_expressions(tc, "", s_nm, "UVs")
        L.connect_material_property(s_nm, "RGB", u.MaterialProperty.MP_NORMAL)

    L.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    L.set_material_usage(m, u.MaterialUsage.MATUSAGE_NANITE)
    L.recompile_material(m)
    E.save_asset(path, only_if_is_dirty=False)
    log("built material " + path)
    return m


def make_solid_mat(name, rgb, rough=0.45, metal=0.0, emissive_rgb=None, glow=0.0):
    path = MAT_DEST + "/" + name
    if E.does_asset_exist(path):
        m = u.load_asset(path)
        L.delete_all_material_expressions(m)
    else:
        m = TOOLS.create_asset(name, MAT_DEST, u.Material, u.MaterialFactoryNew())
    if emissive_rgb is not None:
        m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
        g = L.create_material_expression(m, u.MaterialExpressionConstant3Vector, -280, 0)
        g.set_editor_property("constant", u.LinearColor(emissive_rgb[0] * glow, emissive_rgb[1] * glow, emissive_rgb[2] * glow, 1.0))
        L.connect_material_property(g, "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        c = L.create_material_expression(m, u.MaterialExpressionConstant3Vector, -280, -120)
        c.set_editor_property("constant", u.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
        L.connect_material_property(c, "", u.MaterialProperty.MP_BASE_COLOR)
        r = L.create_material_expression(m, u.MaterialExpressionConstant, -280, 40)
        r.set_editor_property("r", rough)
        L.connect_material_property(r, "", u.MaterialProperty.MP_ROUGHNESS)
        mt = L.create_material_expression(m, u.MaterialExpressionConstant, -280, 160)
        mt.set_editor_property("r", metal)
        L.connect_material_property(mt, "", u.MaterialProperty.MP_METALLIC)
    L.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    L.recompile_material(m)
    E.save_asset(path, only_if_is_dirty=False)
    log("built solid material " + path)
    return m


def import_mesh(name, slot_map):
    src = os.path.join(RAW_DIR, name + ".fbx")
    if not os.path.exists(src):
        raise RuntimeError("Missing FBX: " + src)
    asset_path = MESH_DEST + "/" + name
    opts = u.FbxImportUI()
    opts.import_mesh = True
    opts.import_textures = False
    opts.import_materials = False
    opts.import_as_skeletal = False
    opts.static_mesh_import_data.combine_meshes = True
    opts.static_mesh_import_data.auto_generate_collision = True
    opts.static_mesh_import_data.generate_lightmap_u_vs = True
    opts.static_mesh_import_data.convert_scene = True
    opts.static_mesh_import_data.force_front_x_axis = False
    try:
        opts.static_mesh_import_data.build_nanite = True
    except Exception:
        pass

    task = u.AssetImportTask()
    task.filename = src
    task.destination_path = MESH_DEST
    task.destination_name = name
    task.replace_existing = True
    task.automated = True
    task.save = True
    task.options = opts
    TOOLS.import_asset_tasks([task])

    mesh = u.load_asset(asset_path)
    if not mesh:
        raise RuntimeError("Failed to load imported mesh: " + asset_path)
    nanite_ok = aaa.enable_nanite(mesh, True)

    # Bind every material slot cleanly to our canonical 2K Barcelona PBR materials!
    for i, slot in enumerate(mesh.static_materials):
        sname = str(slot.material_slot_name)
        chosen = None
        for key, mat_obj in slot_map.items():
            if key in sname:
                chosen = mat_obj
                break
        if chosen:
            mesh.set_material(i, chosen)
    # Use complex-as-simple collision on the open arch bay so players walk smoothly right through every arch!
    if name == "SM_BCN_ArcadeBay":
        body = mesh.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    E.save_asset(asset_path, only_if_is_dirty=False)
    log(f"imported mesh {asset_path} ({len(mesh.static_materials)} slots, nanite={nanite_ok})")
    return mesh


try:
    for prefix in (
        "MontjuicAshlar", "CremaMarfil", "IsabellineStucco", "PlazaLimestone", "CatalanShutter",
        "PalmFrond", "PalmBark", "CatalanWalnut", "MarketAwning",
    ):
        import_tex(f"T_BCN_{prefix}_BaseColor.png", is_srgb=True, is_normal=False)
        import_tex(f"T_BCN_{prefix}_Normal.png", is_srgb=False, is_normal=True)
        import_tex(f"T_BCN_{prefix}_ORM.png", is_srgb=False, is_normal=False)

    mats = {
        "Montjuic":      make_pbr_mat("M_BCN_MontjuicAshlar",   "MontjuicAshlar",   tile=1.0, rough_scale=1.0),
        "CremaMarble":   make_pbr_mat("M_BCN_CremaMarfil",      "CremaMarfil",      tile=1.0, rough_scale=1.0),
        "Stucco":        make_pbr_mat("M_BCN_IsabellineStucco", "IsabellineStucco", tile=1.0, rough_scale=1.0),
        "PlazaFloor":    make_pbr_mat("M_BCN_PlazaLimestone",   "PlazaLimestone",   tile=1.0, tint=(0.74, 0.70, 0.64), world_span=380.0),
        "Shutter":       make_pbr_mat("M_BCN_CatalanShutter",   "CatalanShutter",   tile=1.0, rough_scale=1.0),
        "PalmFrond":     make_pbr_mat("M_BCN_PalmFrond",        "PalmFrond",        tile=1.0, rough_scale=1.0),
        "PalmBark":      make_pbr_mat("M_BCN_PalmBark",         "PalmBark",         tile=1.0, rough_scale=1.0),
        "CatalanWalnut": make_pbr_mat("M_BCN_CatalanWalnut",    "CatalanWalnut",    tile=1.0, rough_scale=1.0),
        "MarketAwning":  make_pbr_mat("M_BCN_MarketAwning",     "MarketAwning",     tile=1.0, rough_scale=1.0),
        "Iron":          make_solid_mat("M_BCN_WroughtIron", (0.09, 0.085, 0.08), rough=0.40, metal=0.86),
        "Bronze":        make_solid_mat("M_BCN_AgedBronze",  (0.28, 0.22, 0.15),  rough=0.34, metal=0.88),
        "GlassDark":     make_solid_mat("M_BCN_GlassDark",   (0.03, 0.04, 0.05),  rough=0.08, metal=0.05),
        "CandleGlass":   make_solid_mat("M_BCN_CandleGlass", (1.0, 0.46, 0.14),   emissive_rgb=(1.0, 0.46, 0.14), glow=2.6),
        "Water":         make_solid_mat("M_BCN_Water",       (0.04, 0.07, 0.08),  rough=0.04, metal=0.02),
    }

    for mesh_name in (
        "SM_BCN_ArcadeBay",
        "SM_BCN_UpperFacadeBay",
        "SM_BCN_CorniceBalustrade",
        "SM_BCN_GaudiLamp",
        "SM_BCN_ThreeGracesFountain",
        "SM_BCN_PalmPlanter",
        "SM_BCN_PorticoDoor",
        "SM_BCN_CafeSet",
        "SM_BCN_MarketCanopy",
        "SM_BCN_StoneBench",
    ):
        import_mesh(mesh_name, mats)

    log("DONE")
except Exception:
    u.log_error("FB_BCN_IMPORT " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
