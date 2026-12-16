"""Builds the five bad guys: meshes, rigs, animations, FBX for Unreal and pictures to judge.

  "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --python art/source/bad_guys/build_bad_guys.py -- [only=husk,hound] [noexport] [norender] [clips]

Output: art/exports/BadGuys/*.fbx and art/renders/bad_guys/*.png. Then tools/ue-import-bad-guys.ps1.
"""
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit, walkers, walk_clips, hound          # noqa: E402
ART = HERE.parents[1]
OUT, PICS = ART / 'exports' / 'BadGuys', ART / 'renders' / 'bad_guys'
OUT.mkdir(parents=True, exist_ok=True)
PICS.mkdir(parents=True, exist_ok=True)
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
only = next((a.split('=')[1].split(',') for a in args if a.startswith('only=')), None)
LOOPS = ('Idle', 'Fwd', 'Back', 'Left', 'Right', 'Cracked', 'Brace')

WHO = {  # build, clips, stone tint and glow (for the pictures; the game sets its own)
    'husk': (walkers.husk, walk_clips.husk_clips, (.25, .215, .18), (1, .04, .05)),
    'risen': (walkers.risen, walk_clips.risen_clips, (.15, .175, .13), (.2, 1, .17)),
    'hound': (hound.hound, hound.hound_clips, (.17, .10, .07), (1, .16, .03)),
    'keeper': (walkers.keeper, walk_clips.keeper_clips, (.15, .175, .23), (1, .04, .05)),
    'titan': (walkers.titan, walk_clips.titan_clips, (.085, .068, .06), (1, .22, .03)),
}


def material(name, kind, stone, glow):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    bs = n['Principled BSDF']
    if kind == 'Glow':
        bs.inputs['Base Color'].default_value = (*glow, 1)
        bs.inputs['Emission Color'].default_value = (*glow, 1)
        bs.inputs['Emission Strength'].default_value = 6
        return m
    base = {'Stone': stone, 'Sinew': (.030, .026, .028), 'Trim': (.50, .27, .085)}[kind]
    vc = n.new('ShaderNodeVertexColor')
    vc.layer_name = 'Mask'
    sep = n.new('ShaderNodeSeparateColor')
    l.new(vc.outputs['Color'], sep.inputs['Color'])
    edge = n.new('ShaderNodeMixRGB')
    edge.inputs[1].default_value = (*base, 1)
    edge.inputs[2].default_value = (*[min(1, c * 1.9 + .03) for c in base], 1)
    l.new(sep.outputs['Green'], edge.inputs[0])
    ao = n.new('ShaderNodeMapRange')
    ao.inputs['To Min'].default_value = .18
    l.new(sep.outputs['Red'], ao.inputs['Value'])
    mul = n.new('ShaderNodeMixRGB')
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1
    l.new(edge.outputs[0], mul.inputs[1])
    l.new(ao.outputs['Result'], mul.inputs[2])
    l.new(mul.outputs[0], bs.inputs['Base Color'])
    if kind == 'Stone':      # stand-in for the game's cracked-stone texture
        tc = n.new('ShaderNodeTexCoord')
        noise = n.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value, noise.inputs['Detail'].default_value = 14, 10
        vor = n.new('ShaderNodeTexVoronoi')
        vor.feature = 'DISTANCE_TO_EDGE'
        vor.inputs['Scale'].default_value = 7
        warp = n.new('ShaderNodeMixRGB')
        warp.inputs[0].default_value = .22
        l.new(tc.outputs['Object'], warp.inputs[1])
        l.new(tc.outputs['Object'], noise.inputs['Vector'])
        l.new(noise.outputs['Color'], warp.inputs[2])
        l.new(warp.outputs[0], vor.inputs['Vector'])
        crack = n.new('ShaderNodeMapRange')
        crack.inputs['From Max'].default_value = .018
        l.new(vor.outputs['Distance'], crack.inputs['Value'])
        h = n.new('ShaderNodeMath')
        h.operation = 'MULTIPLY_ADD'
        h.inputs[1].default_value = 1.3
        l.new(noise.outputs['Fac'], h.inputs[0])
        l.new(crack.outputs['Result'], h.inputs[2])
        bump = n.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = .8, .012
        l.new(h.outputs[0], bump.inputs['Height'])
        l.new(bump.outputs['Normal'], bs.inputs['Normal'])
        dirt = n.new('ShaderNodeMixRGB')
        dirt.blend_type = 'MULTIPLY'
        dirt.inputs[0].default_value = 1
        ramp = n.new('ShaderNodeMapRange')
        ramp.inputs['From Min'].default_value, ramp.inputs['From Max'].default_value, ramp.inputs['To Min'].default_value = .3, .65, .45
        l.new(noise.outputs['Fac'], ramp.inputs['Value'])
        both = n.new('ShaderNodeMath')
        both.operation = 'MULTIPLY'
        dark = n.new('ShaderNodeMapRange')
        dark.inputs['To Min'].default_value = .25
        l.new(crack.outputs['Result'], dark.inputs['Value'])
        l.new(ramp.outputs['Result'], both.inputs[0])
        l.new(dark.outputs['Result'], both.inputs[1])
        l.new(mul.outputs[0], dirt.inputs[1])
        l.new(both.outputs[0], dirt.inputs[2])
        l.new(dirt.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = {'Stone': .78, 'Sinew': .42, 'Trim': .34}[kind]
    bs.inputs['Metallic'].default_value = 1.0 if kind == 'Trim' else 0
    return m


def studio(height):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 40
    sc.cycles.use_denoising = True
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        p.compute_device_type = 'OPTIX'
        p.get_devices()
        for d in p.devices:
            d.use = d.type == 'OPTIX'
        sc.cycles.device = 'GPU'
    except Exception as e:
        print('CPU render', e)
    sc.world = sc.world or bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.05, .055, .07, 1)
    sc.view_settings.view_transform = 'AgX'
    for loc, power, col, size in (((-3, -4, 4.5), 300, (1, .78, .52), 2.5), ((3.2, 2.2, 3.6), 620, (1, .45, .2), 2), ((3, -4, 1.5), 90, (.6, .75, 1), 3)):
        d = bpy.data.lights.new('L', 'AREA')
        d.energy, d.color, d.size = power, col, size
        o = bpy.data.objects.new('L', d)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, height * .5)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=90)
    m = bpy.data.materials.new('floor')
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.05, .045, .04, 1)
    bpy.context.object.data.materials.append(m)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'ORTHO'
    return cam


def shoot(cam, path, yaw, height, scale, res=(640, 760)):
    sc = bpy.context.scene
    a = math.radians(yaw)
    t = Vector((0, 0, height * .5))
    cam.location = t + Vector((math.sin(a) * 6, -math.cos(a) * 6, 1.0))
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = scale
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


report = {}
for who, (make, clips, stone, glow) in WHO.items():
    if only and who not in only:
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    b, j = make()
    obj, rig = b.build([material('M_BG_' + k, k, stone, glow) for k in kit.SLOTS])
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    b.bake_open_air()
    clips(b, j)
    names = [a.name for a in bpy.data.actions]
    report[who] = {'mesh': b.name, 'triangles': tris, 'clips': names, 'height': round(max(v.z for v in b.verts), 3)}
    print('FB_BAD_GUY', who, report[who], flush=True)
    tracks = rig.animation_data.nla_tracks
    if 'noexport' not in args:
        for tr in tracks:
            tr.mute = False
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        rig.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.context.scene.render.fps = 30
        bpy.ops.export_scene.fbx(filepath=str(OUT / (b.name + '.fbx')), use_selection=True, object_types={'MESH', 'ARMATURE'},
                                 axis_forward='-Y', axis_up='Z', apply_unit_scale=True, mesh_smooth_type='FACE', add_leaf_bones=False,
                                 colors_type='LINEAR', bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=True, bake_anim_simplify_factor=0)
        for tr in tracks:
            tr.mute = True
    if 'norender' not in args:
        h = report[who]['height']
        cam = studio(h)
        wide = 2.9 if who == 'keeper' else 2.3
        for n, yaw in (('front', 12), ('three', 42), ('side', 90), ('back', 200)):
            shoot(cam, PICS / f'{who}_{n}.png', yaw, h, wide)
        if 'clips' in args:
            bpy.context.scene.cycles.samples = 12
            for name in names:
                act = bpy.data.actions[name]
                rig.animation_data.action = act
                if act.slots:
                    rig.animation_data.action_slot = act.slots[0]
                a, z = act.frame_range
                for i in range(4):
                    bpy.context.scene.frame_set(int(a + (z - a) * i / (4 if name.split('_')[-1] in LOOPS else 3)))
                    shoot(cam, PICS / f'clip_{name}_{i}.png', 62, h, wide * 1.15, (300, 330))
book = ART / 'bad-guys.json'
old = json.loads(book.read_text()) if book.exists() else {}
old.update(report)
book.write_text(json.dumps(old, indent=2))
print('FB_BAD_GUYS_DONE', flush=True)
