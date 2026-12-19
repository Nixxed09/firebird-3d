"""Import sculpted Tartarian Forge terrain hero landmarks into /Game/Firebird/ArtKitV01/Meshes."""
import os
from pathlib import Path
import unreal

SRC = Path(os.environ['FB_PROPS'])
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


for mesh_name, prefix in (
    ('SM_FB_TartarianFountain', 'T_TF'),
    ('SM_FB_DynamoCoil',        'T_DC'),
    ('SM_FB_FirebirdMonument',  'T_FM'),
):
    for suffix, srgb, comp in (('Color', True, TC.TC_BC7), ('Normal', False, TC.TC_NORMALMAP), ('ORM', False, TC.TC_MASKS)):
        tname = f'{prefix}_{suffix}'
        import_one(SRC / f'{tname}.png', TEX_DEST)
        tex = eal.load_asset(f'{TEX_DEST}/{tname}')
        tex.set_editor_property('srgb', srgb)
        tex.set_editor_property('compression_settings', comp)
        if suffix == 'Normal':
            tex.set_editor_property('flip_green_channel', True)
        eal.save_loaded_asset(tex)

    mname = 'M_' + mesh_name
    mpath = f'{MAT_DEST}/{mname}'
    mat = eal.load_asset(mpath) if eal.does_asset_exist(mpath) else tools.create_asset(mname, MAT_DEST, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(mat)
    c = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, -250)
    c.set_editor_property('texture', eal.load_asset(f'{TEX_DEST}/{prefix}_Color'))
    c.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    mel.connect_material_property(c, 'RGB', MP.MP_BASE_COLOR)

    orm = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, 50)
    orm.set_editor_property('texture', eal.load_asset(f'{TEX_DEST}/{prefix}_ORM'))
    orm.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    mel.connect_material_property(orm, 'R', MP.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(orm, 'G', MP.MP_ROUGHNESS)
    mel.connect_material_property(orm, 'B', MP.MP_METALLIC)

    nm = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, 320)
    nm.set_editor_property('texture', eal.load_asset(f'{TEX_DEST}/{prefix}_Normal'))
    nm.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_property(nm, 'RGB', MP.MP_NORMAL)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)

    opt = unreal.FbxImportUI()
    opt.set_editor_property('import_mesh', True)
    opt.set_editor_property('import_materials', False)
    opt.set_editor_property('import_textures', False)
    opt.set_editor_property('import_as_skeletal', False)
    sm_data = opt.get_editor_property('static_mesh_import_data')
    sm_data.set_editor_property('combine_meshes', True)
    sm_data.set_editor_property('import_uniform_scale', 1.0)
    import_one(SRC / f'{mesh_name}.fbx', DEST, opt)

    mesh = eal.load_asset(f'{DEST}/{mesh_name}')
    if not mesh:
        raise RuntimeError('Failed to load ' + mesh_name)
    mesh.set_material(0, mat)
    eal.save_loaded_asset(mesh)
    unreal.log('FB_PROPS_ITEM ' + mesh_name)

unreal.log('FB_PROPS_IMPORT_OK')
