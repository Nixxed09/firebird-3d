"""Import the torch men and the other dressed people into /Game/FirebirdMen. Run through ue-import-torch-men.ps1."""
import os
from pathlib import Path
import unreal

MATERIAL_ONLY = os.environ.get('FB_MATERIAL_ONLY') == '1'
SRC = None if MATERIAL_ONLY else Path(os.environ['FB_MEN'])
HOUND = globals().get('CLOCKHOUND', False)
DEST = '/Game/Firebird/BadGuys' if HOUND else '/Game/FirebirdMen'
tools = unreal.AssetToolsHelpers.get_asset_tools()
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
MP, TC = unreal.MaterialProperty, unreal.TextureCompressionSettings


def task(file, dest, options=None):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=str(file), destination_path=dest, destination_name=file.stem, automated=True, replace_existing=True, save=True).items():
        t.set_editor_property(k, v)
    if options:
        t.set_editor_property('options', options)
    tools.import_asset_tasks([t])


# FB_WHO: which to bring in. The torch men share one set of pictures; everyone else has their own.
MEN = ['Torchman', 'Warden']
WHO = ['ClockHound'] if HOUND else [w for w in os.environ.get('FB_WHO', ','.join(MEN)).split(',') if w]


def atlas(who):
    return 'CH' if HOUND else 'TM' if who in MEN else who.lower()


SETS = sorted({atlas(w) for w in WHO})
for name, srgb, comp in [('T_%s_%s' % (t, k), q, c) for t in SETS for k, q, c in (('Color', True, TC.TC_BC7), ('Normal', False, TC.TC_NORMALMAP), ('ORM', False, TC.TC_MASKS))]:
    if MATERIAL_ONLY:
        if not eal.does_asset_exist(DEST + '/' + name):
            raise RuntimeError('Missing baked texture ' + name + '. Run the full character import first.')
        continue
    task(SRC / (name + '.png'), DEST)
    tex = eal.load_asset(DEST + '/' + name)
    tex.set_editor_property('srgb', srgb)
    tex.set_editor_property('compression_settings', comp)
    if not HOUND and not name.startswith('T_TM_'):
        tex.set_editor_property('max_texture_size', 1024 if name.endswith('ORM') else 2048)   # one of a kind in a fight: half the men's size is plenty
    if name.endswith('_Normal'):
        tex.set_editor_property('flip_green_channel', True)      # baked the OpenGL way up
    eal.save_loaded_asset(tex)


def material(name, build):
    path = DEST + '/' + name
    mat = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, DEST, unreal.Material, unreal.MaterialFactoryNew())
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

    def number(n, d): P[n] = node(unreal.MaterialExpressionScalarParameter, parameter_name=n, default_value=d)
    def colour(n, *c): P[n] = node(unreal.MaterialExpressionVectorParameter, parameter_name=n, default_value=unreal.LinearColor(*c, 1))
    def picture(n, tex, kind): P[n] = node(unreal.MaterialExpressionTextureSample, texture=eal.load_asset(tex), sampler_type=getattr(unreal.MaterialSamplerType, 'SAMPLERTYPE_' + kind))

    def code(text, floats, prop, *names):
        e = node(unreal.MaterialExpressionCustom, -400, code=text, output_type=getattr(unreal.CustomMaterialOutputType, 'CMOT_FLOAT%d' % floats), description=str(prop))
        ins = []
        for n in names:
            i = unreal.CustomInput()
            i.set_editor_property('input_name', n)
            ins.append(i)
        e.set_editor_property('inputs', ins)
        for n in names:
            if not mel.connect_material_expressions(P[n], 'RGB' if isinstance(P[n], unreal.MaterialExpressionTextureSample) else '', e, n):
                raise RuntimeError('cannot connect %s to %s' % (n, prop))
        if not mel.connect_material_property(e, '', prop):
            raise RuntimeError('cannot connect output %s' % prop)
    if build != glass and not name.endswith('_firebird'):
        # These are positions in the unposed mesh, in cm. Interpolate them
        # into the pixel shader, not the final distances (coarse LODs).
        P['Rest'] = node(unreal.MaterialExpressionPreSkinnedPosition)
        P['Skin'] = node(unreal.MaterialExpressionVertexInterpolator)
        if not mel.connect_material_expressions(P['Rest'], '', P['Skin'], ''):
            raise RuntimeError('missing reference pose position')
        for slot in ('ImpactA', 'ImpactB'):
            colour(slot, 10000, 10000, 10000)
        if HOUND:
            P['Outward'] = node(unreal.MaterialExpressionVertexNormalWS)
            colour('GearSeat', 10000, 10000, 10000)
            colour('GearY', 0, 0, 0)
            colour('GearZ', 0, 0, 0)
            number('GearRadius', 0)
            # clockhound.py builds each 22-tooth wheel 1.6 cm out from
            # the joint. Select the two rim and spoke face pairs in bind
            # space, leaving the drum, fasteners and hub on their axle.
            code("""float d = min(distance(Rest, ImpactA.rgb), distance(Rest, ImpactB.rgb));
float bowl = 1 - smoothstep(0, 12, d);
float lip = 1 - smoothstep(0, 2.5, abs(d - 8));
float3 p = Rest - GearSeat.rgb;
float r = length(p.yz);
float face = abs(p.x * sign(GearSeat.x) - 1.6);
bool wheel = r < GearRadius + .05 &&
    ((abs(face - .5) < .025 && r > .67 * GearRadius) ||
     (abs(face - .38) < .025 && r > .23 * GearRadius));
if (wheel) return GearY.rgb * p.y + GearZ.rgb * p.z;
return Outward * (.48 * lip - 2.3 * bowl * bowl);""", 3, MP.MP_WORLD_POSITION_OFFSET,
                 'Rest', 'ImpactA', 'ImpactB', 'Outward', 'GearSeat', 'GearY', 'GearZ', 'GearRadius')
    build(mat, number, colour, picture, code)
    mel.recompile_material(mat)
    if not eal.save_loaded_asset(mat, only_if_is_dirty=False):
        raise RuntimeError('cannot save ' + path)
    return mat


def cloth(mat, number, colour, picture, code, tex='TM', dyed=False):
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property('two_sided', True)
    colour('Tint', 1, 1, 1)
    number('Damage', 0); number('Dissolve', 0); number('Bright', 1.)
    picture('C', DEST + '/T_%s_Color' % tex, 'COLOR')
    picture('M', DEST + '/T_%s_ORM' % tex, 'MASKS')
    picture('Nm', DEST + '/T_%s_Normal' % tex, 'NORMAL')
    picture('S', '/Game/Firebird/BadGuys/T_BG_Stone', 'MASKS')
    # hurt: the cloth scorches in patches that grow. dying: it chars away, with a thin ember edge and no light beyond that
    dye = ''
    if dyed:      # the red cloth and feathers take the player's colour; brass, leather and linen do not
        colour('Dye', 1, 1, 1); number('Dyed', 0)
        dye = 'float red = smoothstep(2.4, 4.2, C.r / (max(C.g, C.b) + .002)) * (1 - M.b) * Dyed; C = lerp(C, Dye.rgb * C.r * 1.9, red);\n'
    # Mark only the struck patch. Reuse the baked breakup mask for frayed
    # edges and bare brass. No change to opacity, attack cues or hit zones.
    wear = '' if dyed else """
float d = min(distance(Skin, ImpactA.rgb), distance(Skin, ImpactB.rgb));
float ragged = d + (S.r - .5) * 4;
float crater = 1 - smoothstep(2, 10, ragged);
float rim = saturate(1 - abs(ragged - 8) * .55);
finish *= 1 - crater * .86;
finish += rim * lerp(float3(.085,.034,.012), float3(.40,.21,.055), M.b) * (.35 + S.b);
"""
    code(dye + """float burn = saturate((Damage * 1.1 - S.b) * 4) * .8;
float edge = Dissolve > 0 ? saturate(1 - (S.b - Dissolve) * 5) : 0;
// The colour sample is already linear. Keep folds visible in dark coats and
// leave the brass close to its baked colour even on dyed crew uniforms.
float3 cloth = pow(max(C, 0), 1.21) * Tint.rgb;
float3 hardware = C * lerp(float3(1,1,1), Tint.rgb, .18);
float3 finish = lerp(cloth, hardware, M.b) * Bright * lerp(1, M.r, .55);
""" + wear + """
return saturate(finish) * lerp(1, .14, burn) * lerp(1, .03, edge);""", 3, MP.MP_BASE_COLOR, 'C', 'M', 'S', 'Tint', 'Bright', 'Damage', 'Dissolve', *(('Dye', 'Dyed') if dyed else ('Skin', 'ImpactA', 'ImpactB')))
    code("""float edge = Dissolve > 0 ? saturate(1 - (S.b - Dissolve) * 30) : 0;
return float3(1, .24, .03) * edge * edge * 2.2;""", 3, MP.MP_EMISSIVE_COLOR, 'S', 'Dissolve')
    code('return Dissolve <= 0 ? 1 : (S.b > Dissolve * 1.04 - .02 ? 1 : 0);', 1, MP.MP_OPACITY_MASK, 'S', 'Dissolve')
    # The leather on the atlas is .42-.50, wool is .92. Keep the baked wear between those values.
    code('return lerp(max(M.g + .055 * (1 - M.b), lerp(.48, .2, M.b)), .95, saturate((Damage * 1.1 - S.b) * 4) * .8);', 1, MP.MP_ROUGHNESS, 'M', 'S', 'Damage')
    code('return M.b;', 1, MP.MP_METALLIC, 'M')
    code('return lerp(.31, .5, M.b) * M.r;', 1, MP.MP_SPECULAR, 'M')
    code('return M.r;', 1, MP.MP_AMBIENT_OCCLUSION, 'M')
    code('return Nm;', 3, MP.MP_NORMAL, 'Nm')


def glass(mat, number, colour, picture, code):
    colour('GlowColor', 1, .86, .62)
    number('Emissive', 0)
    # Smoked blue lenses catch the sky. Keep the attack cue on its own channel.
    code('return float3(.008, .022, .032);', 3, MP.MP_BASE_COLOR)
    code('return .66;', 1, MP.MP_SPECULAR)
    code('return GlowColor.rgb * Emissive;', 3, MP.MP_EMISSIVE_COLOR, 'GlowColor', 'Emissive')
    code('return .06;', 1, MP.MP_ROUGHNESS)


# FB_MATERIAL_ONLY=1 stops after the materials
if not MATERIAL_ONLY or not HOUND:
    GLASS = material('M_BG_ClockHoundGlass' if HOUND else 'M_FB_Goggles', glass)
COAT = {t: material('M_BG_ClockHound' if HOUND else 'M_FB_Man' if t == 'TM' else 'M_FB_Man_' + t,
                    lambda *a, t=t: cloth(*a, tex=t, dyed=t == 'firebird')) for t in SETS}
CLIPS = 'Idle Fwd Back Left Right Windup Throw Cracked Brace Release Fall'.split()
OWN = {'Titan': CLIPS + ['Slam', 'Impact'], 'Firebird': 'Idle Run Back StrafeL StrafeR Crouch Jump Fall Down Punch Fire'.split()}

unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
errors = []
for who in () if MATERIAL_ONLY else WHO:
    SLOTS = {'M_BG_Man': COAT[atlas(who)], 'M_BG_Glow': GLASS}
    f = SRC / ('SK_FB_%s.fbx' % who)
    o = unreal.FbxImportUI()
    for k, v in dict(automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=True, mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH,
                     import_materials=False, import_textures=False, import_animations=False, create_physics_asset=False).items():
        o.set_editor_property(k, v)
    d = o.skeletal_mesh_import_data
    d.set_editor_property('import_morph_targets', False)
    d.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task(f, DEST, o)
    mesh = eal.load_asset(DEST + '/SK_FB_' + who)
    if not isinstance(mesh, unreal.SkeletalMesh):
        errors.append('no mesh ' + who)
        continue
    slots = []
    for s in mesh.get_editor_property('materials'):
        n = str(s.get_editor_property('material_slot_name'))
        if n in SLOTS:
            s.set_editor_property('material_interface', SLOTS[n])
        else:
            errors.append(who + ' odd slot ' + n)
        slots.append(s)
    mesh.set_editor_property('materials', slots)
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    lods = 1
    if sub.regenerate_lod(mesh, 4, False, False):      # ninety thousand triangles up close, far fewer down the street
        lods = sub.get_lod_count(mesh)
    else:
        errors.append(who + ' has no LODs')
    skel = mesh.get_editor_property('skeleton')
    eal.save_loaded_asset(skel, only_if_is_dirty=False)
    eal.save_loaded_asset(mesh, only_if_is_dirty=False)
    a = unreal.FbxImportUI()
    for k, v in dict(automated_import_should_detect_type=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION, import_mesh=False, import_animations=True, skeleton=skel).items():
        a.set_editor_property(k, v)
    tag = '_A_%s_' % who
    here = lambda: [q.split('.')[0] for q in eal.list_assets(DEST + '/Clips', recursive=False) if tag in '_' + q.split('.')[0].rsplit('/', 1)[1]]
    for q in here():
        eal.delete_asset(q)
    task(f, DEST + '/Clips', a)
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
    unreal.log('FB_MEN %s lods=%d %s clips=%d half=(%.0f %.0f %.0f) | %s' % (who, lods, [sub.get_num_verts(mesh, i) for i in range(lods)], len(got), b.box_extent.x, b.box_extent.y, b.box_extent.z, ', '.join('%s %.2f' % g for g in sorted(got))))
    if {g[0] for g in got} != {'A_%s_%s' % (who, c) for c in OWN.get(who, CLIPS)}:
        errors.append('%s clips are %s' % (who, sorted(g[0] for g in got)))
if errors:
    unreal.log_error('FB_MEN_FAILED ' + '; '.join(errors))
    raise RuntimeError('import failed')
unreal.log('FB_MEN_OK ' + DEST)
