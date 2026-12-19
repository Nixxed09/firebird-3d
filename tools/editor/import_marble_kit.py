"""Import 2K Chiseled Luxury Marble PBR sets & Blender-sculpted fluted marble meshes into UE 5.8.

Creates:
  Textures:  /Game/Firebird/Materials/Marble/T_Marble_*
  Materials: /Game/Firebird/Materials/Town/M_TW_CarraraMarble     (world-aligned ashlar Carrara marble)
             /Game/Firebird/Materials/Town/M_TW_CarraraSlab       (UV-mapped monolithic veined Carrara for fluted columns/plinths)
             /Game/Firebird/Materials/Town/M_TW_NeroMarble        (world-aligned honed Nero Marquina black marble)
             /Game/Firebird/Materials/Town/M_TW_InlaidMarbleFloor (world-aligned bookmatched marble + hairline bronze inlay floor)
             /Game/Firebird/Materials/Town/M_TW_BlackWater        (mirror-dark standing water for Sunken Vault floor)
  Meshes:    /Game/Firebird/ArtKitV01/Meshes/SM_FB_FlutedMarbleCol
             /Game/Firebird/ArtKitV01/Meshes/SM_FB_MarblePlinth
"""
import os
import unreal as u

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX_SRC = os.path.join(ROOT, "art", "textures", "marble")
MESH_SRC = os.path.join(ROOT, "art", "meshes", "marble")
TEX_DEST = "/Game/Firebird/Materials/Marble"
MAT_DEST = "/Game/Firebird/Materials/Town"
MESH_DEST = "/Game/Firebird/ArtKitV01/Meshes"

tools = u.AssetToolsHelpers.get_asset_tools()
eal = u.EditorAssetLibrary
mel = u.MaterialEditingLibrary


def import_tex(filename, is_normal=False, is_linear=False):
    name = os.path.splitext(filename)[0]
    src = os.path.join(TEX_SRC, filename)
    t = u.AssetImportTask()
    t.filename = src
    t.destination_path = TEX_DEST
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = True
    tools.import_asset_tasks([t])
    asset = u.load_asset(TEX_DEST + "/" + name)
    if not asset:
        raise RuntimeError("Failed to import texture: " + src)
    if is_normal:
        asset.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_NORMALMAP)
        asset.set_editor_property("srgb", False)
    elif is_linear:
        asset.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_MASKS)
        asset.set_editor_property("srgb", False)
    else:
        asset.set_editor_property("srgb", True)
    eal.save_asset(TEX_DEST + "/" + name, only_if_is_dirty=False)
    return asset


def fresh_material(name):
    path = MAT_DEST + "/" + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mat = tools.create_asset(name, MAT_DEST, u.Material, u.MaterialFactoryNew())
    return mat, path


def build_world_marble(name, t_col, t_norm, t_rough, tile_cm=220.0, spec=0.60, t_metal=None):
    """World-aligned triplanar luxury marble material (never stretches on walls/floors/steps!)."""
    mat, path = fresh_material(name)
    mf_tex = u.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedTexture")
    mf_norm = u.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedNormal")

    scale_c = mel.create_material_expression(mat, u.MaterialExpressionConstant, -760, 0)
    scale_c.set_editor_property("r", float(tile_cm))

    def wire_wat(tex_asset, y_pos, is_norm=False):
        tobj = mel.create_material_expression(mat, u.MaterialExpressionTextureObject, -760, y_pos)
        tobj.set_editor_property("texture", tex_asset)
        call = mel.create_material_expression(mat, u.MaterialExpressionMaterialFunctionCall, -420, y_pos)
        call.set_material_function(mf_norm if is_norm else mf_tex)
        mel.connect_material_expressions(tobj, "", call, "TextureObject")
        mel.connect_material_expressions(scale_c, "", call, "TextureSize")
        return call

    c_call = wire_wat(t_col, -260, is_norm=False)
    mel.connect_material_property(c_call, "XYZ Texture", u.MaterialProperty.MP_BASE_COLOR)

    r_call = wire_wat(t_rough, 0, is_norm=False)
    mel.connect_material_property(r_call, "XYZ Texture", u.MaterialProperty.MP_ROUGHNESS)

    n_call = wire_wat(t_norm, 260, is_norm=True)
    mel.connect_material_property(n_call, "XYZ Texture", u.MaterialProperty.MP_NORMAL)

    if t_metal is not None:
        m_call = wire_wat(t_metal, -500, is_norm=False)
        mel.connect_material_property(m_call, "XYZ Texture", u.MaterialProperty.MP_METALLIC)

    sp = mel.create_material_expression(mat, u.MaterialExpressionConstant, -220, -100)
    sp.set_editor_property("r", float(spec))
    mel.connect_material_property(sp, "", u.MaterialProperty.MP_SPECULAR)

    mel.recompile_material(mat)
    eal.save_asset(path, only_if_is_dirty=False)
    u.log("FB_MARBLE_MAT_OK " + path)
    return mat


def build_uv_marble(name, t_col, t_norm, t_rough, spec=0.62):
    """UV-mapped monolithic veined Carrara marble for sculpted fluted columns & beveled plinths."""
    mat, path = fresh_material(name)

    def sample(tex_asset, y_pos, stype=None):
        s = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, y_pos)
        s.set_editor_property("texture", tex_asset)
        if stype is not None:
            s.set_editor_property("sampler_type", stype)
        return s

    sc = sample(t_col, -240)
    mel.connect_material_property(sc, "RGB", u.MaterialProperty.MP_BASE_COLOR)

    sr = sample(t_rough, 0, u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    mel.connect_material_property(sr, "R", u.MaterialProperty.MP_ROUGHNESS)

    sn = sample(t_norm, 240, u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_property(sn, "RGB", u.MaterialProperty.MP_NORMAL)

    sp = mel.create_material_expression(mat, u.MaterialExpressionConstant, -220, -100)
    sp.set_editor_property("r", float(spec))
    mel.connect_material_property(sp, "", u.MaterialProperty.MP_SPECULAR)

    mel.recompile_material(mat)
    eal.save_asset(path, only_if_is_dirty=False)
    u.log("FB_MARBLE_MAT_OK " + path)
    return mat


def build_black_water(name, t_norm):
    """Mirror-black shallow standing water for The Sunken Vault floor (catches eerie chandelier & radium reflections!)."""
    mat, path = fresh_material(name)
    col = mel.create_material_expression(mat, u.MaterialExpressionConstant3Vector, -360, -200)
    col.set_editor_property("constant", u.LinearColor(0.014, 0.016, 0.019, 1.0))
    mel.connect_material_property(col, "", u.MaterialProperty.MP_BASE_COLOR)

    rough = mel.create_material_expression(mat, u.MaterialExpressionConstant, -360, -40)
    rough.set_editor_property("r", 0.04)
    mel.connect_material_property(rough, "", u.MaterialProperty.MP_ROUGHNESS)

    spec = mel.create_material_expression(mat, u.MaterialExpressionConstant, -360, 80)
    spec.set_editor_property("r", 0.82)
    mel.connect_material_property(spec, "", u.MaterialProperty.MP_SPECULAR)

    mf_norm = u.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedNormal")
    tobj = mel.create_material_expression(mat, u.MaterialExpressionTextureObject, -760, 240)
    tobj.set_editor_property("texture", t_norm)
    sc = mel.create_material_expression(mat, u.MaterialExpressionConstant, -760, 360)
    sc.set_editor_property("r", 380.0)
    call = mel.create_material_expression(mat, u.MaterialExpressionMaterialFunctionCall, -420, 240)
    call.set_material_function(mf_norm)
    mel.connect_material_expressions(tobj, "", call, "TextureObject")
    mel.connect_material_expressions(sc, "", call, "TextureSize")
    # Subtle calm water ripples: lerp(flat normal, texture normal, 0.14)
    flat = mel.create_material_expression(mat, u.MaterialExpressionConstant3Vector, -420, 420)
    flat.set_editor_property("constant", u.LinearColor(0.0, 0.0, 1.0, 1.0))
    lrp = mel.create_material_expression(mat, u.MaterialExpressionLinearInterpolate, -180, 280)
    lrp.set_editor_property("const_alpha", 0.14)
    mel.connect_material_expressions(flat, "", lrp, "A")
    mel.connect_material_expressions(call, "XYZ Texture", lrp, "B")
    mel.connect_material_property(lrp, "", u.MaterialProperty.MP_NORMAL)

    mel.recompile_material(mat)
    eal.save_asset(path, only_if_is_dirty=False)
    u.log("FB_MARBLE_MAT_OK " + path)
    return mat


def import_mesh(fbx_name, mat0, mat1):
    name = os.path.splitext(fbx_name)[0]
    src = os.path.join(MESH_SRC, fbx_name)
    ui = u.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = False
    ui.import_materials = False
    ui.import_textures = False
    ui.import_animations = False
    ui.static_mesh_import_data.combine_meshes = True
    ui.static_mesh_import_data.auto_generate_collision = True
    ui.static_mesh_import_data.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    t = u.AssetImportTask()
    t.filename = src
    t.destination_path = MESH_DEST
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = True
    t.options = ui
    tools.import_asset_tasks([t])
    mesh = u.load_asset(MESH_DEST + "/" + name)
    if not mesh:
        raise RuntimeError("Failed to import mesh: " + src)
    n_mats = len(mesh.static_materials)
    if n_mats >= 1:
        mesh.set_material(0, mat0)
    if n_mats >= 2:
        mesh.set_material(1, mat1)
    eal.save_asset(MESH_DEST + "/" + name, only_if_is_dirty=False)
    b = mesh.get_bounding_box()
    u.log("FB_MARBLE_MESH_OK %s (%d tris, %d mats, Z %.1f..%.1f)" % (
        name, mesh.get_num_triangles(0), n_mats, b.min.z, b.max.z))


def main():
    t_c_col = import_tex("T_Marble_Carrara_BaseColor.png")
    t_c_norm = import_tex("T_Marble_Carrara_Normal.png", is_normal=True)
    t_c_rough = import_tex("T_Marble_Carrara_Roughness.png", is_linear=True)

    t_cs_col = import_tex("T_Marble_CarraraSlab_BaseColor.png")
    t_cs_norm = import_tex("T_Marble_CarraraSlab_Normal.png", is_normal=True)
    t_cs_rough = import_tex("T_Marble_CarraraSlab_Roughness.png", is_linear=True)

    t_n_col = import_tex("T_Marble_Nero_BaseColor.png")
    t_n_norm = import_tex("T_Marble_Nero_Normal.png", is_normal=True)
    t_n_rough = import_tex("T_Marble_Nero_Roughness.png", is_linear=True)

    t_f_col = import_tex("T_Marble_InlaidFloor_BaseColor.png")
    t_f_norm = import_tex("T_Marble_InlaidFloor_Normal.png", is_normal=True)
    t_f_rough = import_tex("T_Marble_InlaidFloor_Roughness.png", is_linear=True)
    t_f_metal = import_tex("T_Marble_InlaidFloor_Metallic.png", is_linear=True)

    m_carrara = build_world_marble("M_TW_CarraraMarble", t_c_col, t_c_norm, t_c_rough, tile_cm=220.0, spec=0.60)
    m_slab = build_uv_marble("M_TW_CarraraSlab", t_cs_col, t_cs_norm, t_cs_rough, spec=0.62)
    m_nero = build_world_marble("M_TW_NeroMarble", t_n_col, t_n_norm, t_n_rough, tile_cm=210.0, spec=0.68)
    build_world_marble("M_TW_InlaidMarbleFloor", t_f_col, t_f_norm, t_f_rough, tile_cm=340.0, spec=0.66, t_metal=t_f_metal)
    build_black_water("M_TW_BlackWater", t_cs_norm)

    import_mesh("SM_FB_FlutedMarbleCol.fbx", m_slab, m_nero)
    import_mesh("SM_FB_MarblePlinth.fbx", m_slab, m_nero)
    u.log("FB_MARBLE_IMPORT_OK")


main()
