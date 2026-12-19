"""Import the sculpted 1890s stitched leather glove & cuffed sleeve into /Game/Firebird/ArtKitV01/Meshes."""
import os
from pathlib import Path
import unreal

SRC = Path(os.environ['FB_LHAND'])
DEST = '/Game/Firebird/ArtKitV01/Meshes'
TEX_DEST = '/Game/Firebird/ArtKitV01/Textures'
MAT_DEST = '/Game/Firebird/ArtKitV01/Materials'
tools = unreal.AssetToolsHelpers.get_asset_tools()
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
MP, TC = unreal.MaterialProperty, unreal.TextureCompressionSettings


def import_one(file, dest, options=None):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=str(file), destination_path=dest, destination_name=file.stem,
                     automated=True, replace_existing=True, save=True).items():
        t.set_editor_property(k, v)
    if options:
        t.set_editor_property('options', options)
    tools.import_asset_tasks([t])


for name, srgb, comp in (('T_LH_Color', True, TC.TC_BC7), ('T_LH_Normal', False, TC.TC_NORMALMAP), ('T_LH_ORM', False, TC.TC_MASKS)):
    import_one(SRC / (name + '.png'), TEX_DEST)
    tex = eal.load_asset(TEX_DEST + '/' + name)
    tex.set_editor_property('srgb', srgb)
    tex.set_editor_property('compression_settings', comp)
    if name == 'T_LH_Normal':
        tex.set_editor_property('flip_green_channel', True)
    eal.save_loaded_asset(tex)


def make_hand_mat(name, tint_default):
    path = MAT_DEST + '/' + name
    mat = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MAT_DEST, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(mat)
    c = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -700, -250)
    c.set_editor_property('texture', eal.load_asset(TEX_DEST + '/T_LH_Color'))
    c.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    tint = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -700, -450)
    tint.set_editor_property('parameter_name', 'Tint')
    tint.set_editor_property('default_value', unreal.LinearColor(*tint_default, 1.0))
    mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -380, -320)
    mel.connect_material_expressions(c, 'RGB', mul, 'A')
    mel.connect_material_expressions(tint, '', mul, 'B')
    mel.connect_material_property(mul, '', MP.MP_BASE_COLOR)

    orm = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -700, 50)
    orm.set_editor_property('texture', eal.load_asset(TEX_DEST + '/T_LH_ORM'))
    orm.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    mel.connect_material_property(orm, 'R', MP.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(orm, 'G', MP.MP_ROUGHNESS)
    mel.connect_material_property(orm, 'B', MP.MP_METALLIC)

    nm = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -700, 320)
    nm.set_editor_property('texture', eal.load_asset(TEX_DEST + '/T_LH_Normal'))
    nm.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_property(nm, 'RGB', MP.MP_NORMAL)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


m_glove = make_hand_mat('M_FB_LeatherGlove', (1.0, 1.0, 1.0))
m_sleeve = make_hand_mat('M_FB_HeroSleeve', (1.0, 1.0, 1.0))

opt = unreal.FbxImportUI()
opt.set_editor_property('import_mesh', True)
opt.set_editor_property('import_materials', False)
opt.set_editor_property('import_textures', False)
opt.set_editor_property('import_as_skeletal', False)
sm_data = opt.get_editor_property('static_mesh_import_data')
sm_data.set_editor_property('combine_meshes', True)
sm_data.set_editor_property('import_uniform_scale', 1.0)
import_one(SRC / 'SM_FB_LeatherHand.fbx', DEST, opt)

mesh = eal.load_asset(DEST + '/SM_FB_LeatherHand')
if not mesh:
    raise RuntimeError('Failed to load SM_FB_LeatherHand')
mesh.set_material(0, m_glove)
if mesh.get_num_sections(0) > 1 or len(mesh.get_editor_property('static_materials')) > 1:
    mesh.set_material(1, m_sleeve)
eal.save_loaded_asset(mesh)
unreal.log('FB_LHAND_IMPORT_OK')
