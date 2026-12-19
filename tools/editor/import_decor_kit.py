"""Import bespoke Tartarian Courtyard Decor Kit (Guild Signboard, Coat of Arms, Marble Urn, Lived-In Plinth Dressing) into UE 5.8."""
import os
import unreal as u

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX_SRC = os.path.join(ROOT, "art", "textures", "decor")
MESH_SRC = os.path.join(ROOT, "art", "meshes", "decor")
TEX_DEST = "/Game/Firebird/Materials/Decor"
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


def build_uv_pbr(name, prefix, spec=0.60):
    path = MAT_DEST + "/" + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mat = tools.create_asset(name, MAT_DEST, u.Material, u.MaterialFactoryNew())
    t_col = import_tex(f"{prefix}_BaseColor.png")
    t_norm = import_tex(f"{prefix}_Normal.png", is_normal=True)
    t_rough = import_tex(f"{prefix}_Roughness.png", is_linear=True)
    t_metal = import_tex(f"{prefix}_Metallic.png", is_linear=True)

    def sample(tex, y_pos, stype=None):
        s = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, y_pos)
        s.set_editor_property("texture", tex)
        if stype is not None:
            s.set_editor_property("sampler_type", stype)
        return s

    mel.connect_material_property(sample(t_col, -260), "RGB", u.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(sample(t_metal, -80, u.MaterialSamplerType.SAMPLERTYPE_MASKS), "R", u.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(sample(t_rough, 100, u.MaterialSamplerType.SAMPLERTYPE_MASKS), "R", u.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(sample(t_norm, 280, u.MaterialSamplerType.SAMPLERTYPE_NORMAL), "RGB", u.MaterialProperty.MP_NORMAL)
    sp = mel.create_material_expression(mat, u.MaterialExpressionConstant, -220, 0)
    sp.set_editor_property("r", float(spec))
    mel.connect_material_property(sp, "", u.MaterialProperty.MP_SPECULAR)

    mel.recompile_material(mat)
    eal.save_asset(path, only_if_is_dirty=False)
    u.log("FB_DECOR_MAT_OK " + path)
    return mat


def import_mesh(fbx_name, mats):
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
    for i, m in enumerate(mats):
        if i < len(mesh.static_materials) and m:
            mesh.set_material(i, m)
    eal.save_asset(MESH_DEST + "/" + name, only_if_is_dirty=False)
    u.log("FB_DECOR_MESH_OK %s (%d tris, %d mats)" % (name, mesh.get_num_triangles(0), len(mesh.static_materials)))


def main():
    m_sign = build_uv_pbr("M_TW_GuildSign", "T_Tartaria_GuildSign", spec=0.65)
    m_arms = build_uv_pbr("M_TW_CoatOfArms", "T_Tartaria_CoatOfArms", spec=0.65)
    m_carrara = u.load_asset("/Game/Firebird/Materials/Town/M_TW_CarraraSlab")
    m_bronze = u.load_asset("/Game/Firebird/ArtKitV01/Materials/M_FB_Bronze")
    m_dark = u.load_asset("/Game/Firebird/Materials/Town/M_TW_NeroMarble")
    m_wood = u.load_asset("/Game/Firebird/Materials/Town/M_TW_Wood")
    m_linen = u.load_asset("/Game/Firebird/Materials/Town/M_TW_RomanBrick")

    import_mesh("SM_FB_MarbleUrn.fbx", [m_carrara, m_bronze, m_dark])
    import_mesh("SM_FB_CoatOfArms.fbx", [m_arms, m_carrara, m_bronze])
    import_mesh("SM_FB_GuildSign.fbx", [m_sign, m_carrara, m_bronze])
    import_mesh("SM_FB_PlinthDressing.fbx", [m_linen, m_bronze, m_wood])
    u.log("FB_DECOR_IMPORT_OK")


main()
