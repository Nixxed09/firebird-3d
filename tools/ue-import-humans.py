"""Import the Practical 1890s Human Roster (Foreman, Sapper, Surveyor, HeavyGiant)
into /Game/FirebirdMen with per-character 2K PBR atlases, scorch/dissolve leather shaders,
4 LODs, and cloth-simulated animation clips. Run through ue-import-humans.ps1."""
import os
from pathlib import Path
import unreal

SRC = Path(os.environ.get('FB_MEN', 'C:/FBExport/game'))
DEST = '/Game/FirebirdMen'
tools = unreal.AssetToolsHelpers.get_asset_tools()
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
MP, TC = unreal.MaterialProperty, unreal.TextureCompressionSettings

# (ExportName, texture_stem_key)
ROSTER = [
    ('Foreman', 'foreman'),
    ('Sapper', 'sapper'),
    ('Surveyor', 'surveyor'),
    ('HeavyGiant', 'heavy_giant'),
    ('BrigadeCaptain', 'brigade_captain'),
    ('Lamplighter', 'lamplighter'),
    ('Alchemist', 'alchemist'),
    ('NixFirebird', 'nix_firebird'),
]


def task(file, dest, options=None):
    t = unreal.AssetImportTask()
    for k, v in dict(
        filename=str(file),
        destination_path=dest,
        destination_name=file.stem,
        automated=True,
        replace_existing=True,
        save=True,
    ).items():
        t.set_editor_property(k, v)
    if options:
        t.set_editor_property('options', options)
    tools.import_asset_tasks([t])


def make_material(name, build):
    path = DEST + '/' + name
    mat = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(
        name, DEST, unreal.Material, unreal.MaterialFactoryNew()
    )
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property('used_with_skeletal_mesh', True)
    row = [0]

    def node(cls, x=-1000, **props):
        row[0] += 130
        e = mel.create_material_expression(mat, cls, x, row[0] - 900)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    P = {}

    def number(n, d):
        P[n] = node(unreal.MaterialExpressionScalarParameter, parameter_name=n, default_value=d)

    def colour(n, *c):
        P[n] = node(unreal.MaterialExpressionVectorParameter, parameter_name=n, default_value=unreal.LinearColor(*c, 1))

    def picture(n, tex, kind):
        P[n] = node(
            unreal.MaterialExpressionTextureSample,
            texture=eal.load_asset(tex),
            sampler_type=getattr(unreal.MaterialSamplerType, 'SAMPLERTYPE_' + kind),
        )

    def code(text, floats, prop, *names):
        e = node(
            unreal.MaterialExpressionCustom,
            -400,
            code=text,
            output_type=getattr(unreal.CustomMaterialOutputType, 'CMOT_FLOAT%d' % floats),
            description=str(prop),
        )
        ins = []
        for n in names:
            i = unreal.CustomInput()
            i.set_editor_property('input_name', n)
            ins.append(i)
        e.set_editor_property('inputs', ins)
        for n in names:
            if not mel.connect_material_expressions(
                P[n], 'RGB' if isinstance(P[n], unreal.MaterialExpressionTextureSample) else '', e, n
            ):
                raise RuntimeError('cannot connect %s to %s' % (n, prop))
        mel.connect_material_property(e, '', prop)

    build(mat, number, colour, picture, code)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


def make_goggles_mat():
    path = DEST + '/M_FB_Goggles'
    if eal.does_asset_exist(path):
        return eal.load_asset(path)

    def glass(mat, number, colour, picture, code):
        colour('GlowColor', 1, .86, .62)
        number('Emissive', 0)
        code('return float3(.012, .010, .008);', 3, MP.MP_BASE_COLOR)
        code('return GlowColor.rgb * Emissive;', 3, MP.MP_EMISSIVE_COLOR, 'GlowColor', 'Emissive')
        code('return .06;', 1, MP.MP_ROUGHNESS)

    return make_material('M_FB_Goggles', glass)


def make_human_cloth_mat(export_name, tex_key):
    t_col = f'{DEST}/T_{tex_key}_Color'
    t_orm = f'{DEST}/T_{tex_key}_ORM'
    t_nrm = f'{DEST}/T_{tex_key}_Normal'

    def cloth(mat, number, colour, picture, code):
        mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
        mat.set_editor_property('two_sided', True)
        colour('Tint', 1, 1, 1)
        number('Damage', 0)
        number('Dissolve', 0)
        number('Bright', 1.0)
        picture('C', t_col, 'COLOR')
        picture('M', t_orm, 'MASKS')
        picture('Nm', t_nrm, 'NORMAL')
        picture('S', '/Game/Firebird/BadGuys/T_BG_Stone', 'MASKS')
        code(
            """float burn = saturate((Damage * 1.1 - S.b) * 4) * .8;
float edge = Dissolve > 0 ? saturate(1 - (S.b - Dissolve) * 5) : 0;
return pow(C, 1.4) * Tint.rgb * Bright * lerp(1, M.r, .8) * lerp(1, .14, burn) * lerp(1, .03, edge);""",
            3, MP.MP_BASE_COLOR, 'C', 'M', 'S', 'Tint', 'Bright', 'Damage', 'Dissolve',
        )
        code(
            """float edge = Dissolve > 0 ? saturate(1 - (S.b - Dissolve) * 30) : 0;
return float3(1, .24, .03) * edge * edge * 2.2;""",
            3, MP.MP_EMISSIVE_COLOR, 'S', 'Dissolve',
        )
        code('return Dissolve <= 0 ? 1 : (S.b > Dissolve * 1.04 - .02 ? 1 : 0);', 1, MP.MP_OPACITY_MASK, 'S', 'Dissolve')
        code('return lerp(max(M.g, lerp(.62, .2, M.b)), .95, saturate((Damage * 1.1 - S.b) * 4) * .8);', 1, MP.MP_ROUGHNESS, 'M', 'S', 'Damage')
        code('return M.b;', 1, MP.MP_METALLIC, 'M')
        code('return lerp(.28, .5, M.b) * M.r;', 1, MP.MP_SPECULAR, 'M')
        code('return M.r;', 1, MP.MP_AMBIENT_OCCLUSION, 'M')
        code('return Nm;', 3, MP.MP_NORMAL, 'Nm')

    return make_material(f'M_FB_{export_name}', cloth)


unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
goggles_mat = make_goggles_mat()
errors = []

for export_name, tex_key in ROSTER:
    fbx_file = SRC / f'SK_FB_{export_name}.fbx'
    if not fbx_file.exists():
        unreal.log_warning(f'FB_HUMANS skipping {export_name}: missing {fbx_file}')
        continue

    for suffix, srgb, comp in (('Color', True, TC.TC_BC7), ('Normal', False, TC.TC_NORMALMAP), ('ORM', False, TC.TC_MASKS)):
        t_name = f'T_{tex_key}_{suffix}'
        t_file = SRC / (t_name + '.png')
        if not t_file.exists():
            errors.append(f'missing texture {t_file}')
            continue
        task(t_file, DEST)
        tex = eal.load_asset(f'{DEST}/{t_name}')
        tex.set_editor_property('srgb', srgb)
        tex.set_editor_property('compression_settings', comp)
        if suffix == 'Normal':
            tex.set_editor_property('flip_green_channel', True)
        eal.save_loaded_asset(tex)

    cloth_mat = make_human_cloth_mat(export_name, tex_key)
    slots_map = {'M_BG_Man': cloth_mat, 'M_BG_Glow': goggles_mat}

    o = unreal.FbxImportUI()
    for k, v in dict(
        automated_import_should_detect_type=False,
        import_mesh=True,
        import_as_skeletal=True,
        mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH,
        import_materials=False,
        import_textures=False,
        import_animations=False,
        create_physics_asset=True,
    ).items():
        o.set_editor_property(k, v)
    d = o.skeletal_mesh_import_data
    d.set_editor_property('import_morph_targets', False)
    d.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task(fbx_file, DEST, o)

    mesh = eal.load_asset(f'{DEST}/SK_FB_{export_name}')
    if not isinstance(mesh, unreal.SkeletalMesh):
        errors.append('no mesh ' + export_name)
        continue

    slots = []
    for s in mesh.get_editor_property('materials'):
        n = str(s.get_editor_property('material_slot_name'))
        if n in slots_map:
            s.set_editor_property('material_interface', slots_map[n])
        slots.append(s)
    mesh.set_editor_property('materials', slots)

    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    lods = sub.get_lod_count(mesh) if sub.regenerate_lod(mesh, 4, False, False) else 1
    skel = mesh.get_editor_property('skeleton')
    eal.save_loaded_asset(skel, only_if_is_dirty=False)
    eal.save_loaded_asset(mesh, only_if_is_dirty=False)

    # Import cloth-simulated clips
    a = unreal.FbxImportUI()
    for k, v in dict(
        automated_import_should_detect_type=False,
        mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION,
        import_mesh=False,
        import_animations=True,
        skeleton=skel,
    ).items():
        a.set_editor_property(k, v)

    tag = f'_A_{export_name}_'
    here = lambda: [
        q.split('.')[0]
        for q in eal.list_assets(DEST + '/Clips', recursive=False)
        if tag in '_' + q.split('.')[0].rsplit('/', 1)[1]
    ]
    for q in here():
        eal.delete_asset(q)
    task(fbx_file, DEST + '/Clips', a)

    got = []
    for p in here():
        base = p.rsplit('/', 1)[1]
        clean = 'A_' + base.split('_A_')[-1] if '_A_' in base else base
        to = DEST + '/Clips/' + clean
        if to != p:
            if eal.does_asset_exist(to):
                eal.delete_asset(to)
            eal.rename_asset(p, to)
        clip = eal.load_asset(to)
        if isinstance(clip, unreal.AnimSequence):
            eal.save_loaded_asset(clip, only_if_is_dirty=False)
            got.append((clean, clip.get_play_length()))

    b = mesh.get_bounds()
    unreal.log(
        f'FB_HUMANS {export_name} lods={lods} clips={len(got)} '
        f'half=({b.box_extent.x:.0f} {b.box_extent.y:.0f} {b.box_extent.z:.0f})'
    )

if errors:
    unreal.log_error('FB_HUMANS_FAILED ' + '; '.join(errors))
    raise RuntimeError('import failed')
unreal.log('FB_HUMANS_OK ' + DEST)
