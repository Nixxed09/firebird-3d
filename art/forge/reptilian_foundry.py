"""FIREBIRD — Dark Subterranean Reptilian Predator (Underway Shadow Stalker).

Sculpts a crouched, nocturnal subterranean reptilian lurking in the flooded brick culverts
and dark dynamo vaults beneath Central Station (Stratum -1):
  - Unified organic Metaball -> Smoothed reptilian anatomy (muscular crouched predator,
    angular horned/ridged reptilian skull, sweeping whip tail, clawed hands & feet)
  - Dark wet obsidian-slate & weathered bronze-black overlapping scales (bump Voronoi + Noise)
  - Subtle dim amber-gold nocturnal eyes glinting out of chiaroscuro vault darkness
  - Zero goofy neon green; grounded, atmospheric, eerie subterranean cryptid.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

bpy.ops.wm.read_factory_settings(use_empty=True)
C = bpy.context
sc = C.scene
O = bpy.data.objects

sc.render.engine = 'CYCLES'
sc.cycles.samples = 64
sc.cycles.use_denoising = True
try:
    pr = C.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'OPTIX'
    pr.get_devices()
    for d in pr.devices:
        d.use = True
    sc.cycles.device = 'GPU'
except Exception:
    pass


def make_scales(name, col_a, col_b, rough=0.38, scale_sz=58.0, bump=0.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Coat Weight'].default_value = 0.45  # damp subterranean sheen
    bsdf.inputs['Coat Roughness'].default_value = 0.25
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = scale_sz
    vor.feature = 'F1'
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 9.0
    n1.inputs['Detail'].default_value = 6.0
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (*col_a, 1.0)
    mix.inputs[7].default_value = (*col_b, 1.0)
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = bump
    bmp.inputs['Distance'].default_value = 0.008
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    nt.links.new(n1.outputs['Fac'], mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    nt.links.new(vor.outputs['Distance'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m


def make_simple(name, col, rough=0.4, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*col, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if emit > 0.0:
        bsdf.inputs['Emission Color'].default_value = (*col, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emit
    return m


MAT = {
    'scales': make_scales('ObsidianScales', (0.024, 0.030, 0.026), (0.062, 0.068, 0.048), rough=0.36, scale_sz=64.0, bump=0.52),
    'ridge': make_scales('HornRidge', (0.045, 0.040, 0.032), (0.018, 0.016, 0.014), rough=0.48, scale_sz=30.0, bump=0.35),
    'claw': make_simple('ClawBone', (0.12, 0.10, 0.08), rough=0.32),
    'eye': make_simple('NocturnalAmber', (0.95, 0.62, 0.14), rough=0.06, emit=6.5),
    'pupil': make_simple('SlitPupil', (0.005, 0.005, 0.005), rough=0.04),
    'stone': make_scales('WetVaultStone', (0.042, 0.040, 0.038), (0.018, 0.017, 0.016), rough=0.58, scale_sz=7.0, bump=0.30),
}


def ball(at, r, mat, sc_=(1, 1, 1), name='part', rot=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=18, ring_count=12, location=(0, 0, 0))
    o = C.object
    o.name = name
    o.data.transform(Matrix.Diagonal((*sc_, 1.0)))
    o.matrix_world = Matrix.Translation(at) @ (rot or Matrix.Identity(4))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.materials.clear()
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def cone_spike(at, r, h, mat, rot, name='spike'):
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=r, radius2=0.002, depth=h, location=(0, 0, 0))
    o = C.object
    o.name = name
    o.matrix_world = Matrix.Translation(at) @ rot.to_4x4()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.materials.clear()
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


# ==============================================================================
# 1. Crouched Subterranean Reptilian Anatomy via Metaballs (facing -Y)
# ==============================================================================
mb = bpy.data.metaballs.new('ReptileMeta')
mb.resolution = 0.022
mb.render_resolution = 0.022
mb.threshold = 0.55
mo = O.new('ReptileBody', mb)
sc.collection.objects.link(mo)


def add_meta(loc, rad, kind='BALL', sx=1.0, sy=1.0, sz=1.0, rot=None):
    el = mb.elements.new(type=kind)
    el.co = Vector(loc)
    el.radius = rad
    if kind == 'ELLIPSOID':
        el.size_x = sx
        el.size_y = sy
        el.size_z = sz
    if rot:
        el.rotation = Euler(rot, 'XYZ').to_quaternion()


def add_chain(pts, rads):
    for (p0, r0), (p1, r1) in zip(zip(pts, rads), zip(pts[1:], rads[1:])):
        steps = max(4, int((p1 - p0).length / 0.032))
        for k in range(steps + 1):
            t = k / steps
            add_meta(p0.lerp(p1, t), r0 + (r1 - r0) * t)


# Hunched predatory spine + muscular ribcage + lean waist + long curved whip tail!
spine_pts = [
    Vector((0.0, 0.25, 0.72)),   # hips (crouched low)
    Vector((0.0, 0.08, 0.88)),   # lower back
    Vector((0.0, -0.10, 1.06)),  # hunched mid-chest
    Vector((0.0, -0.26, 1.18)),  # broad hunched shoulders
    Vector((0.0, -0.44, 1.24)),  # muscular curved neck
    Vector((0.0, -0.58, 1.22)),  # head base (thrust forward like a predator)
]
spine_r = [0.165, 0.145, 0.195, 0.220, 0.145, 0.130]
add_chain(spine_pts, spine_r)

# Angular heavy-jawed crocodilian/predator reptilian skull (deep brow ridge over recessed sockets!)
add_meta((0.0, -0.64, 1.24), 0.162, 'ELLIPSOID', 1.04, 1.15, 0.82)
add_meta((0.0, -0.82, 1.19), 0.122, 'ELLIPSOID', 0.84, 1.32, 0.72)
add_meta((0.0, -0.93, 1.17), 0.082, 'ELLIPSOID', 0.78, 1.08, 0.62)
# Heavy overhanging supraorbital brow ridges so the eyes glint menacingly out of shadow
for sx in (-1, 1):
    add_meta((sx * 0.068, -0.73, 1.275), 0.058, 'ELLIPSOID', 0.75, 1.25, 0.55)

# Long sweeping muscular tail curling behind & to the right
tail_pts = [
    Vector((0.0, 0.30, 0.68)),
    Vector((0.06, 0.55, 0.50)),
    Vector((0.20, 0.82, 0.32)),
    Vector((0.40, 1.04, 0.18)),
    Vector((0.62, 1.18, 0.10)),
    Vector((0.82, 1.12, 0.08)),
]
add_chain(tail_pts, [0.135, 0.112, 0.090, 0.072, 0.058, 0.046])

# Muscular crouched digitigrade hind legs & beefier angled predator arms!
for sx in (-1, 1):
    # Broad muscular shoulders & flexed predator forearms (no noodle arms!)
    add_meta((sx * 0.22, -0.24, 1.16), 0.155, 'ELLIPSOID', 0.92, 1.05, 1.10)
    add_chain(
        [
            Vector((sx * 0.26, -0.24, 1.12)),
            Vector((sx * 0.36, -0.22, 0.88)),   # elbow pulled back ready to strike
            Vector((sx * 0.30, -0.48, 0.76)),   # flexed muscular forearm angled forward
            Vector((sx * 0.24, -0.58, 0.70)),   # clawed wrist
        ],
        [0.125, 0.102, 0.086, 0.074],
    )
    # Powerful digitigrade hind legs
    add_meta((sx * 0.17, 0.24, 0.70), 0.145, 'ELLIPSOID', 0.85, 1.15, 1.10)
    add_chain(
        [
            Vector((sx * 0.20, 0.22, 0.64)),
            Vector((sx * 0.24, 0.02, 0.44)),    # knee forward
            Vector((sx * 0.22, 0.26, 0.24)),    # hock back
            Vector((sx * 0.22, 0.12, 0.065)),   # ankle
        ],
        [0.118, 0.092, 0.072, 0.066],
    )
    add_meta((sx * 0.22, 0.02, 0.048), 0.088, 'ELLIPSOID', 0.85, 1.32, 0.52)

for x in C.selected_objects:
    x.select_set(False)
mo.select_set(True)
C.view_layer.objects.active = mo
bpy.ops.object.convert(target='MESH')
rep = C.object
rep.name = 'reptilian_body'
rep.data.materials.clear()
rep.data.materials.append(MAT['scales'])
sm = rep.modifiers.new('smooth', 'SMOOTH')
sm.factor = 0.55
sm.iterations = 5
bpy.ops.object.modifier_apply(modifier='smooth')
for p in rep.data.polygons:
    p.use_smooth = True

# ==============================================================================
# 2. Dorsal Spine Crest, Brow Ridges, Claws & Subtle Nocturnal Amber Eyes
# ==============================================================================
# Swept-back keratin dorsal crest along head, neck, spine & tail
crest_pts = [
    (Vector((0.0, -0.64, 1.32)), 0.024, 0.075, -0.55),
    (Vector((0.0, -0.52, 1.34)), 0.026, 0.090, -0.60),
    (Vector((0.0, -0.38, 1.35)), 0.028, 0.105, -0.65),
    (Vector((0.0, -0.24, 1.33)), 0.030, 0.115, -0.70),
    (Vector((0.0, -0.10, 1.23)), 0.028, 0.100, -0.75),
    (Vector((0.0, 0.06, 1.06)), 0.024, 0.088, -0.80),
    (Vector((0.0, 0.22, 0.88)), 0.020, 0.075, -0.85),
    (Vector((0.05, 0.44, 0.66)), 0.018, 0.062, -0.95),
    (Vector((0.16, 0.68, 0.46)), 0.015, 0.050, -1.00),
]
for i, (pt, r, h, tilt) in enumerate(crest_pts):
    cone_spike(pt, r, h, MAT['ridge'], Euler((tilt, 0.0, 0.0), 'XYZ').to_matrix(), name=f'rep_crest_{i}')

# Swept temporal horns, dim glowing nocturnal amber eyes & vertical slit pupils
for sx in (-1, 1):
    # Swept brow horns
    cone_spike(Vector((sx * 0.085, -0.60, 1.29)), 0.022, 0.105, MAT['ridge'],
               Euler((-0.78, sx * 0.45, 0.0), 'XYZ').to_matrix(), name=f'rep_horn_{sx}')
    # Recessed menacing nocturnal eye tucked deep under heavy brow ridge (no bulging frog eyes!)
    ec = Vector((sx * 0.066, -0.742, 1.224))
    ball(ec, 0.013, MAT['eye'], sc_=(0.75, 1.15, 0.62), name=f'rep_eye_{sx}')
    ball(ec + Vector((sx * 0.005, -0.010, 0.0)), 0.006, MAT['pupil'], sc_=(0.25, 0.65, 1.15), name=f'rep_pupil_{sx}')
    # 3 curved bone claws on each hand & foot
    for k, off in enumerate((-0.032, 0.0, 0.032)):
        cone_spike(Vector((sx * 0.24 + off, -0.635, 0.665)), 0.012, 0.078, MAT['claw'],
                   Euler((2.15, 0.0, 0.0), 'XYZ').to_matrix(), name=f'rep_hclaw_{sx}_{k}')
        cone_spike(Vector((sx * 0.22 + off, -0.055, 0.032)), 0.012, 0.068, MAT['claw'],
                   Euler((1.48, 0.0, 0.0), 'XYZ').to_matrix(), name=f'rep_fclaw_{sx}_{k}')

# ==============================================================================
# 3. Moody Subterranean Vault Darkness Lighting (Chiaroscuro!)
# ==============================================================================
bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0, 0, 0))
C.object.data.materials.append(MAT['stone'])
bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0, 3.8, 5.0), rotation=(math.pi * 0.5, 0, 0))
C.object.data.materials.append(MAT['stone'])


def add_light(name, loc, energy, size, color, target=(0, -0.35, 0.90)):
    ld = bpy.data.lights.new(name, type='AREA')
    ld.energy = energy
    ld.color = color
    ld.size = size
    lo = O.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


# Dramatic dark subterranean vault lighting: dim cool-slate grate light above + faint warm distant oil-lantern rim!
add_light('VaultGrateTop', (-0.4, -0.8, 3.6), 115.0, 1.1, (0.55, 0.68, 0.85), target=(0, -0.35, 0.85))
add_light('DistantLanternRim', (2.6, 1.8, 1.9), 145.0, 1.4, (1.0, 0.64, 0.28), target=(0, -0.20, 0.80))
add_light('LowWaterBounce', (-2.0, -2.2, 0.6), 28.0, 2.2, (0.35, 0.48, 0.55), target=(0, -0.45, 0.85))

world = bpy.data.worlds.new('DarkVaultWorld')
sc.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.008, 0.010, 0.012, 1.0)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.25

cam_d = bpy.data.cameras.new('Cam')
cam = O.new('Cam', cam_d)
sc.collection.objects.link(cam)
sc.camera = cam

os.makedirs('C:/FBExport/w/ppl', exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath='C:/FBExport/w/ppl/high_underway_reptilian.blend')


def shot(tag, loc, target, lens, w, h):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.filepath = f'C:/FBExport/w/look-underway_reptilian-{tag}.png'
    bpy.ops.render.render(write_still=True)


shot('full', (-2.10, -2.55, 1.18), (0.05, -0.10, 0.72), 48, 720, 1040)
shot('head', (-0.75, -1.65, 1.30), (0.0, -0.72, 1.20), 62, 680, 680)
shot('back', (2.25, 2.35, 1.25), (0.05, 0.15, 0.70), 48, 640, 920)
print('FB_REPTILE_DONE underway_reptilian')
