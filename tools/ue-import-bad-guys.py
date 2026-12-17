"""Import the bad guys into /Game/Firebird/BadGuys. Run through ue-import-bad-guys.ps1."""
import json
import os
from pathlib import Path
import unreal

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'art' / 'exports' / 'BadGuys'
DEST = '/Game/Firebird/BadGuys'
book = json.loads((ROOT / 'art' / 'bad-guys.json').read_text())
tools = unreal.AssetToolsHelpers.get_asset_tools()
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty


def task(file, dest, options=None):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=str(file), destination_path=dest, destination_name=file.stem, automated=True, replace_existing=True, save=True).items():
        t.set_editor_property(k, v)
    if options:
        t.set_editor_property('options', options)
    tools.import_asset_tasks([t])
    return [str(p) for p in t.get_editor_property('imported_object_paths')]


# ------------------------------------------------------------ texture and material
for name in ('T_BG_Stone', 'T_BG_Stone_N'):
    task(SRC / (name + '.png'), DEST)
    tex = eal.load_asset(DEST + '/' + name)
    tex.set_editor_property('srgb', False)
    tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP if name.endswith('_N') else unreal.TextureCompressionSettings.TC_MASKS)
    eal.save_loaded_asset(tex)

path = DEST + '/M_BG_Body'
mat = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset('M_BG_Body', DEST, unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(mat)
mat.set_editor_property('used_with_skeletal_mesh', True)
mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
row = [0]


def node(cls, x=-1000, **props):
    row[0] += 130
    e = mel.create_material_expression(mat, cls, x, row[0] - 900)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def number(name, default):
    return node(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=default)


def colour(name, *rgb):
    return node(unreal.MaterialExpressionVectorParameter, parameter_name=name, default_value=unreal.LinearColor(*rgb, 1))


P = {
    'Tint': colour('Tint', .22, .19, .16), 'GlowColor': colour('GlowColor', 1, .03, .04),
    'Emissive': number('Emissive', 0), 'Damage': number('Damage', 0), 'HitFlash': number('HitFlash', 0), 'Dissolve': number('Dissolve', 0),
    'StoneMix': number('StoneMix', 1), 'Rough': number('Rough', .78), 'Metal': number('Metal', 0), 'Wear': number('Wear', 1),
    'HitAt': colour('HitAt', 0, 0, 0), 'HitWide': number('HitWide', 16),
    'Wp': node(unreal.MaterialExpressionWorldPosition),
    'Vc': node(unreal.MaterialExpressionVertexColor),
    'T': node(unreal.MaterialExpressionTextureSample, texture=eal.load_asset(DEST + '/T_BG_Stone'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS),
    'Nm': node(unreal.MaterialExpressionTextureSample, texture=eal.load_asset(DEST + '/T_BG_Stone_N'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL),
}
ONE, THREE = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3


def code(text, out, prop, *names):
    e = node(unreal.MaterialExpressionCustom, -400, code=text, output_type=out, description=str(prop))
    ins = []
    for n in names:
        i = unreal.CustomInput()
        i.set_editor_property('input_name', n)
        ins.append(i)
    e.set_editor_property('inputs', ins)
    for n in names:
        if not mel.connect_material_expressions(P[n], 'RGB' if n in ('T', 'Nm') else '', e, n):
            raise RuntimeError('cannot connect %s to %s' % (n, prop))
    mel.connect_material_property(e, '', prop)


code("""float rock = lerp(1, lerp(.45, 1.35, T.r), StoneMix);
float3 c = Tint.rgb * rock * lerp(.86, 1.14, Vc.b);
float worn = Vc.g * Wear * saturate(T.r * 2.2 - .35);
c = lerp(c, c * 1.9 + .012, worn);
c *= lerp(1, .22, T.g * StoneMix);
float spot = HitFlash * saturate(1.3 - length(Wp - HitAt.rgb) / HitWide);   // only where it was hit, so the rest stays readable
c = lerp(c, c * 2.0 + .08, spot);
float burn = saturate((Damage * 1.1 - T.b) * 4) * .75;   // hurt: it blackens in patches that grow
float edge = Dissolve > 0 ? saturate(1 - (T.b - Dissolve) * 5) : 0;
c *= lerp(1, .14, burn) * lerp(1, .04, edge);
return saturate(c) * lerp(.22, 1, Vc.r);""", THREE, MP.MP_BASE_COLOR, 'Tint', 'Vc', 'T', 'StoneMix', 'Wear', 'HitFlash', 'HitAt', 'HitWide', 'Wp', 'Damage', 'Dissolve')
# nothing in the body shines: only the eye slit (its own slot) and a thin ember line where it burns away
code("""float edge = Dissolve > 0 ? saturate(1 - (T.b - Dissolve) * 30) : 0;
return GlowColor.rgb * Emissive + float3(1, .24, .03) * edge * edge * 2.2;""", THREE, MP.MP_EMISSIVE_COLOR, 'GlowColor', 'Emissive', 'T', 'Dissolve')
code('return Dissolve <= 0 ? 1 : (T.b > Dissolve * 1.04 - .02 ? 1 : 0);', ONE, MP.MP_OPACITY_MASK, 'T', 'Dissolve')
code('return saturate(Rough + (T.r - .5) * -.25 * StoneMix - Vc.g * Wear * .12);', ONE, MP.MP_ROUGHNESS, 'T', 'Rough', 'StoneMix', 'Vc', 'Wear')
code('return Vc.r;', ONE, MP.MP_AMBIENT_OCCLUSION, 'Vc')
mel.connect_material_property(P['Metal'], '', MP.MP_METALLIC)
code('return normalize(float3(Nm.rg * lerp(.25, 1, StoneMix), max(Nm.b, .2)));', THREE, MP.MP_NORMAL, 'Nm', 'StoneMix')
mel.recompile_material(mat)
eal.save_loaded_asset(mat)

SLOTS = {}        # FB_MATERIAL_ONLY=1 stops after these, leaving the bodies and clips alone
for slot, tint, kv in (('Stone', (.22, .19, .16), {}),
                       ('Sinew', (.020, .016, .018), dict(StoneMix=.18, Rough=.40, Wear=.2)),
                       ('Trim', (.62, .34, .10), dict(StoneMix=.35, Rough=.34, Metal=1)),
                       ('Glow', (.02, .0, .0), dict(StoneMix=0, Emissive=0, Wear=0))):
    p = DEST + '/MI_BG_' + slot
    mi = eal.load_asset(p) if eal.does_asset_exist(p) else tools.create_asset('MI_BG_' + slot, DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, mat)
    mel.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(*tint, 1))
    for k, v in kv.items():
        mel.set_material_instance_scalar_parameter_value(mi, k, v)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    SLOTS['M_BG_' + slot] = mi

if os.environ.get('FB_MATERIAL_ONLY'):
    unreal.log('FB_BAD_GUYS_OK materials only')
    book = {}

# ------------------------------------------------------------ bodies and clips
unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
errors = []
for who, info in book.items():
    f = SRC / (info['mesh'] + '.fbx')
    o = unreal.FbxImportUI()
    for k, v in dict(automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=True, mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH,
                     import_materials=False, import_textures=False, import_animations=False, create_physics_asset=False).items():
        o.set_editor_property(k, v)
    d = o.skeletal_mesh_import_data
    d.set_editor_property('import_morph_targets', False)
    d.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    d.set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)
    task(f, DEST, o)
    mesh = eal.load_asset(DEST + '/' + info['mesh'])
    if not isinstance(mesh, unreal.SkeletalMesh):
        errors.append('no mesh ' + who)
        continue
    slots = []          # looping over the property gives copies, so build the list again
    for s in mesh.get_editor_property('materials'):
        n = str(s.get_editor_property('material_slot_name'))
        if n in SLOTS:
            s.set_editor_property('material_interface', SLOTS[n])
        else:
            errors.append(who + ' odd slot ' + n)
        slots.append(s)
    mesh.set_editor_property('materials', slots)
    if not all(s.get_editor_property('material_interface') for s in mesh.get_editor_property('materials')):
        errors.append(who + ' is missing a material')
    skel = mesh.get_editor_property('skeleton')
    eal.save_loaded_asset(skel, only_if_is_dirty=False)
    eal.save_loaded_asset(mesh, only_if_is_dirty=False)
    a = unreal.FbxImportUI()
    for k, v in dict(automated_import_should_detect_type=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION, import_mesh=False, import_animations=True, skeleton=skel).items():
        a.set_editor_property(k, v)
    got = []
    tag = '_A_%s_' % info['clips'][0].split('_')[1]
    for q in eal.list_assets(DEST + '/Clips', recursive=False):      # old clips would sit beside the new ones
        if tag in '_' + q.split('.')[0].rsplit('/', 1)[1]:
            eal.delete_asset(q.split('.')[0])
    task(f, DEST + '/Clips', a)          # reports only one of the clips it makes, so look in the folder
    for p in [q.split('.')[0] for q in eal.list_assets(DEST + '/Clips', recursive=False)]:
        if tag not in '_' + p.rsplit('/', 1)[1]:
            continue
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
            got.append('%s %.2f' % (clean, clip.get_play_length()))
    b = mesh.get_bounds()
    unreal.log('FB_BAD_GUY %s slots=%d clips=%d/%d half=(%.0f %.0f %.0f) | %s' % (who, len(slots), len(got), len(info['clips']), b.box_extent.x, b.box_extent.y, b.box_extent.z, ', '.join(sorted(got))))
    if len(got) != len(info['clips']):
        errors.append('%s has %d clips' % (who, len(got)))
if book:
    eal.save_directory(DEST, only_if_is_dirty=False, recursive=True)
if errors:
    unreal.log_error('FB_BAD_GUYS_FAILED ' + '; '.join(errors))
    raise RuntimeError('import failed')
unreal.log('FB_BAD_GUYS_OK ' + DEST)
