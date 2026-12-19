"""FIREBIRD — Practical 1890s Working Animal Forge (Foundry Mastiff v2 — Organic Metaball Sculpt).

Sculpts a lean, muscular 1890s English Mastiff using a unified Metaball -> Voxel-Remeshed ->
Smoothed organic canine anatomy (zero blocky tubes!), dressed with BVH-fitted stitched
saddle-leather foundry harness, riveted vented brass muzzle & brow guard, glowing amber
inspection collar-lamp, and laced leather leg wraps.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

bpy.ops.wm.read_factory_settings(use_empty=True)
C = bpy.context
sc = C.scene
O = bpy.data.objects

sc.render.engine = 'CYCLES'
sc.cycles.samples = 48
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


def make_pbr(name, col_a, col_b, rough=0.72, metal=0.0, bump=0.18, sc_noise=18.0, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough
    if emit > 0.0:
        bsdf.inputs['Emission Color'].default_value = (*col_a, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emit
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = sc_noise
    n1.inputs['Detail'].default_value = 9.0
    n1.inputs['Roughness'].default_value = 0.72
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (*col_a, 1.0)
    mix.inputs[7].default_value = (*col_b, 1.0)
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    nt.links.new(n1.outputs['Fac'], mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    if bump > 0.0:
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = bump
        bmp.inputs['Distance'].default_value = 0.006
        nt.links.new(n1.outputs['Fac'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m


MAT = {
    'coat': make_pbr('MastiffBrindle', (0.068, 0.044, 0.030), (0.018, 0.012, 0.009), rough=0.86, bump=0.38, sc_noise=42.0),
    'coat_dark': make_pbr('MastiffMask', (0.022, 0.016, 0.013), (0.008, 0.006, 0.005), rough=0.84, bump=0.32, sc_noise=36.0),
    'leather': make_pbr('HarnessLeather', (0.16, 0.068, 0.028), (0.085, 0.035, 0.014), rough=0.52, bump=0.24, sc_noise=18.0),
    'dark_leather': make_pbr('EspressoStrap', (0.045, 0.024, 0.014), (0.020, 0.011, 0.007), rough=0.48, bump=0.18, sc_noise=20.0),
    'brass': make_pbr('WeatheredBrass', (0.66, 0.44, 0.14), (0.34, 0.21, 0.065), rough=0.30, metal=0.94, bump=0.08, sc_noise=14.0),
    'iron': make_pbr('ForgedIron', (0.14, 0.135, 0.135), (0.055, 0.052, 0.052), rough=0.42, metal=0.88, bump=0.14, sc_noise=22.0),
    'lamp': make_pbr('AmberLamp', (1.0, 0.56, 0.12), (1.0, 0.38, 0.06), rough=0.08, metal=0.0, bump=0.0, emit=12.0),
    'eye': make_pbr('HoundEye', (0.012, 0.009, 0.007), (0.005, 0.004, 0.003), rough=0.04, metal=0.05, bump=0.0),
    'backdrop': make_pbr('StudioSand', (0.48, 0.36, 0.24), (0.35, 0.25, 0.16), rough=0.92, bump=0.10, sc_noise=3.5),
}


def make_obj(bm, name, mat):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    o = O.new(name, me)
    sc.collection.objects.link(o)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return o


def tube_along(pts, radii, name, mat, seg=18, closed_loop=False, squash=(1.0, 1.0)):
    if isinstance(radii, (int, float)):
        radii = [radii] * len(pts)
    R = []
    n_pts = len(pts)
    prev_u = None
    for i, p in enumerate(pts):
        if closed_loop:
            t = (pts[(i + 1) % n_pts] - pts[(i - 1) % n_pts]).normalized()
        elif i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        if prev_u is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            u = t.cross(ref).normalized()
        else:
            u = prev_u - t * prev_u.dot(t)
            if u.length < 1e-5:
                ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                u = t.cross(ref)
            u.normalize()
        v = t.cross(u).normalized()
        prev_u = u
        r = radii[i]
        R.append([p + (u * math.cos(math.tau * j / seg) * squash[0] + v * math.sin(math.tau * j / seg) * squash[1]) * r for j in range(seg)])
    if closed_loop:
        R.append(R[0])
    bm = bmesh.new()
    V = [[bm.verts.new(pt) for pt in row] for row in R]
    for a, b in zip(V, V[1:]):
        for j in range(seg):
            bm.faces.new((a[j], a[(j + 1) % seg], b[(j + 1) % seg], b[j]))
    if not closed_loop:
        bm.faces.new(V[0][::-1])
        bm.faces.new(V[-1])
    return make_obj(bm, name, mat)


def ball(at, r, mat, sc_=(1, 1, 1), name='ball', rot=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=22, ring_count=14, location=(0, 0, 0))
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


def box(name, size, loc, mat, rot=None, bev=0.005):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    o = C.object
    o.name = name
    o.data.transform(Matrix.Diagonal((*size, 1.0)))
    if bev > 0:
        b = o.modifiers.new('b', 'BEVEL')
        b.width = bev
        b.segments = 3
        bpy.ops.object.modifier_apply(modifier='b')
    o.matrix_world = Matrix.Translation(loc) @ (rot or Matrix.Identity(4))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.materials.clear()
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


# ==============================================================================
# 1. Unified Organic Canine Anatomy via High-Res Metaballs -> Remesh -> Smooth
# ==============================================================================
mb = bpy.data.metaballs.new('MastiffMeta')
mb.resolution = 0.022
mb.render_resolution = 0.022
mb.threshold = 0.55
mo = O.new('MastiffBody', mb)
sc.collection.objects.link(mo)


def add_meta(loc, rad, kind='BALL', sx=1.0, sy=1.0, sz=1.0, rot=None):
    el = mb.elements.new(type=kind)
    el.co = Vector(loc)
    el.radius = rad
    if kind == 'ELLIPSOID':
        # In Blender metaballs, size_x/y/z are dimensionless scale factors applied to radius (NOT metres)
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


# Deep muscular chest, tucked waist, strong pelvis & thick neck (facing -Y)
add_chain(
    [
        Vector((0.0, 0.50, 0.72)),   # rump
        Vector((0.0, 0.34, 0.75)),   # pelvis
        Vector((0.0, 0.14, 0.72)),   # tucked loin
        Vector((0.0, -0.10, 0.70)),  # deep ribcage
        Vector((0.0, -0.32, 0.76)),  # broad shoulders/withers
        Vector((0.0, -0.50, 0.84)),  # thick neck
        Vector((0.0, -0.66, 0.93)),  # upper neck
    ],
    [0.165, 0.195, 0.165, 0.235, 0.245, 0.185, 0.155],
)
# Deep lower brisket keel
add_meta((0.0, -0.22, 0.57), 0.195, 'ELLIPSOID', 0.85, 1.35, 0.92)
# Broad Mastiff skull, brow & square deep muzzle
add_meta((0.0, -0.75, 0.97), 0.165, 'ELLIPSOID', 0.96, 1.08, 0.94)
add_meta((0.0, -0.89, 0.945), 0.125, 'ELLIPSOID', 0.86, 1.05, 0.78)
add_meta((0.0, -0.96, 0.920), 0.095, 'ELLIPSOID', 0.92, 0.85, 0.74)  # deep square mastiff jowls

# Muscular working tail
add_chain(
    [Vector((0.0, 0.56, 0.75)), Vector((0.0, 0.72, 0.80)), Vector((0.0, 0.88, 0.85)), Vector((0.0, 0.98, 0.92))],
    [0.088, 0.068, 0.056, 0.048],
)

# Four athletic muscular legs flowing organically from shoulders & haunches!
for sx in (-1, 1):
    # Broad muscular shoulder & upper foreleg
    add_meta((sx * 0.145, -0.32, 0.72), 0.140, 'ELLIPSOID', 0.78, 0.95, 1.15)
    add_chain(
        [
            Vector((sx * 0.150, -0.32, 0.68)),
            Vector((sx * 0.158, -0.28, 0.46)),  # elbow
            Vector((sx * 0.152, -0.33, 0.24)),  # wrist
            Vector((sx * 0.152, -0.37, 0.075)), # ankle
        ],
        [0.115, 0.086, 0.072, 0.066],
    )
    add_meta((sx * 0.152, -0.41, 0.052), 0.088, 'ELLIPSOID', 0.86, 1.25, 0.62)  # broad front paw

    # Powerful muscular haunch & angled hind leg (stifle -> hock -> paw)
    add_meta((sx * 0.135, 0.38, 0.70), 0.155, 'ELLIPSOID', 0.82, 1.10, 1.15)
    add_chain(
        [
            Vector((sx * 0.145, 0.36, 0.64)),
            Vector((sx * 0.152, 0.28, 0.44)),  # stifle (knee forward)
            Vector((sx * 0.148, 0.47, 0.25)),  # hock (backward angle)
            Vector((sx * 0.148, 0.44, 0.075)), # ankle
        ],
        [0.125, 0.095, 0.072, 0.064],
    )
    add_meta((sx * 0.148, 0.40, 0.052), 0.084, 'ELLIPSOID', 0.85, 1.22, 0.62)  # broad hind paw

# Convert metaball to clean unified mesh + smooth!
for x in C.selected_objects:
    x.select_set(False)
mo.select_set(True)
C.view_layer.objects.active = mo
bpy.ops.object.convert(target='MESH')
hound = C.object
hound.name = 'hound_body'
hound.data.materials.clear()
hound.data.materials.append(MAT['coat'])
sm = hound.modifiers.new('smooth', 'SMOOTH')
sm.factor = 0.55
sm.iterations = 6
bpy.ops.object.modifier_apply(modifier='smooth')
for p in hound.data.polygons:
    p.use_smooth = True

# Build BVH of organic hound body so saddle armor hugs the muscle contour seamlessly!
deps = C.evaluated_depsgraph_get()
eo = hound.evaluated_get(deps)
me_eval = eo.to_mesh()
bvh_h = BVHTree.FromPolygons([hound.matrix_world @ v.co for v in me_eval.vertices], [[i for i in p.vertices] for p in me_eval.polygons])
eo.to_mesh_clear()

# Facial features (dark wet nose, folded dark mastiff ears, intense dark eyes under furrowed brows)
ball(Vector((0.0, -1.03, 0.945)), 0.030, MAT['eye'], sc_=(1.25, 0.85, 0.80), name='hound_nose')
for sx in (-1, 1):
    # Natural folded triangular mastiff ears hanging beside cheeks
    ball(Vector((sx * 0.135, -0.73, 0.955)), 0.062, MAT['coat_dark'], sc_=(0.30, 0.78, 1.32), name=f'hound_ear_{sx}',
         rot=Euler((0.18, sx * 0.24, sx * 0.12), 'XYZ').to_matrix().to_4x4())
    ball(Vector((sx * 0.068, -0.875, 1.002)), 0.019, MAT['eye'], name=f'hound_eye_{sx}')

# ==============================================================================
# 2. BVH-Fitted 1890s Stitched Saddle-Leather Harness, Brass Muzzle & Collar Lamp
# ==============================================================================
# Contoured leather saddle blanket raycast right onto the ribcage & back
R_sad = []
for k in range(14):
    y = 0.18 - 0.56 * (k / 13.0)
    row = []
    for i in range(28):
        a = -math.pi * 0.78 + math.pi * 1.56 * (i / 27.0)  # wraps over back and flanks, leaves belly clear
        d = Vector((math.sin(a), 0.0, math.cos(a)))
        hit = bvh_h.ray_cast(Vector((0.0, y, 0.74)) + d * 0.65, -d)
        if hit[0]:
            row.append(hit[0] + hit[1] * 0.012)
        else:
            row.append(Vector((math.sin(a) * 0.20, y, 0.74 + math.cos(a) * 0.20)))
    R_sad.append(row)
bm = bmesh.new()
V = [[bm.verts.new(p) for p in r] for r in R_sad]
for a, b in zip(V, V[1:]):
    for i in range(len(a) - 1):
        bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
saddle = make_obj(bm, 'hound_saddle', MAT['leather'])
sol = saddle.modifiers.new('sol', 'SOLIDIFY')
sol.thickness = 0.012
sol.offset = 1.0
bpy.ops.object.modifier_apply(modifier='sol')

# Twin buckled cinch girth straps wrapping tightly around the ribcage via BVH (behind shoulders so never snagging forelegs!)
for y_c in (-0.18, 0.04):
    pts_g = []
    for i in range(32):
        a = math.tau * i / 32.0
        d = Vector((math.cos(a), 0.0, math.sin(a)))
        hit = bvh_h.ray_cast(Vector((0.0, y_c, 0.72)) + d * 0.65, -d)
        pts_g.append((hit[0] + hit[1] * 0.018) if hit[0] else Vector((math.cos(a) * 0.22, y_c, 0.72 + math.sin(a) * 0.22)))
    tube_along(pts_g, 0.015, f'hound_girth_{y_c:.2f}', MAT['dark_leather'], seg=10, closed_loop=True)
    for sx in (-1, 1):
        hit = bvh_h.ray_cast(Vector((sx * 0.60, y_c, 0.74)), Vector((-sx, 0.0, 0.0)))
        if hit[0]:
            box(f'hound_buckle_{y_c:.2f}_{sx}', (0.018, 0.044, 0.048), hit[0] + hit[1] * 0.022, MAT['brass'], bev=0.004)

# Twin brass pressure/signal canisters strapped to flanks + handler grip rail on back
for sx in (-1, 1):
    hit = bvh_h.ray_cast(Vector((sx * 0.60, -0.14, 0.80)), Vector((-sx, 0.0, 0.0)))
    bx = (hit[0].x + sx * 0.042) if hit[0] else sx * 0.22
    tube_along([Vector((bx, -0.28, 0.80)), Vector((bx, 0.02, 0.79))], 0.036, f'hound_can_{sx}', MAT['brass'], seg=16)
    box(f'hound_handle_{sx}', (0.016, 0.22, 0.020), Vector((sx * 0.055, -0.24, 0.965)), MAT['iron'], bev=0.004)

# Riveted leather collar + glowing amber inspection lamp hanging cleanly below throat
pts_col = []
for i in range(28):
    a = math.tau * i / 28.0
    d = Vector((math.cos(a), -0.22 * math.sin(a), math.sin(a))).normalized()
    hit = bvh_h.ray_cast(Vector((0.0, -0.56, 0.88)) + d * 0.55, -d)
    pts_col.append((hit[0] + hit[1] * 0.016) if hit[0] else Vector((math.cos(a) * 0.16, -0.56, 0.88 + math.sin(a) * 0.16)))
tube_along(pts_col, 0.024, 'hound_collar', MAT['dark_leather'], seg=12, closed_loop=True)
for i in range(0, 28, 4):
    ball(pts_col[i] + (pts_col[i] - Vector((0.0, -0.56, 0.88))).normalized() * 0.022, 0.011, MAT['brass'], name=f'col_stud_{i}')

lamp_c = Vector((0.0, -0.60, 0.695))
ball(lamp_c, 0.036, MAT['lamp'], sc_=(1.0, 1.0, 1.15), name='collar_lamp_glass')
box('collar_lamp_cap', (0.076, 0.076, 0.020), lamp_c + Vector((0, 0, 0.042)), MAT['brass'], bev=0.004)
box('collar_lamp_base', (0.072, 0.072, 0.018), lamp_c + Vector((0, 0, -0.040)), MAT['brass'], bev=0.004)

# Riveted Vented Brass Foundry Muzzle & Leather Head-Cage
box('muzzle_brow', (0.125, 0.055, 0.032), Vector((0.0, -0.855, 1.052)), MAT['brass'],
    rot=Euler((0.28, 0.0, 0.0), 'XYZ').to_matrix().to_4x4(), bev=0.007)
for y_off, r_m in ((-0.875, 0.092), (-0.945, 0.084), (-1.005, 0.068)):
    pts_r = [Vector((math.cos(math.tau * i / 20) * r_m * 0.94, y_off, 0.938 + math.sin(math.tau * i / 20) * r_m * 0.86)) for i in range(20)]
    tube_along(pts_r, 0.0075, f'muzzle_ring_{y_off:.2f}', MAT['brass'], seg=8, closed_loop=True)
for k in range(6):
    a = math.tau * k / 6.0
    p1 = Vector((math.cos(a) * 0.090 * 0.94, -0.865, 0.938 + math.sin(a) * 0.090 * 0.86))
    p2 = Vector((math.cos(a) * 0.066 * 0.94, -1.015, 0.938 + math.sin(a) * 0.066 * 0.86))
    tube_along([p1, p2], 0.0055, f'muzzle_bar_{k}', MAT['iron'], seg=8)
for sx in (-1, 1):
    tube_along([Vector((sx * 0.088, -0.875, 0.945)), Vector((sx * 0.140, -0.74, 0.93)), Vector((sx * 0.155, -0.56, 0.86))],
               0.013, f'muzzle_strap_{sx}', MAT['dark_leather'], seg=10)

# Laced leather shin guards on lower legs (fitted cleanly around wrists/hocks)
for sx in (-1, 1):
    for z_a, z_b, y_a, y_b, r_w, tag in (
        (0.20, 0.36, -0.34, -0.30, 0.056, 'fg'),
        (0.14, 0.27, 0.45, 0.47, 0.052, 'hg'),
    ):
        tube_along([Vector((sx * 0.152, y_a, z_a)), Vector((sx * 0.154, y_b, z_b))], r_w, f'hound_{tag}_{sx}', MAT['leather'], seg=16)

# ==============================================================================
# 3. Studio Cyclorama & Framing (Full Mastiff cleanly inside frame!)
# ==============================================================================
bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0, 0, 0))
C.object.data.materials.append(MAT['backdrop'])
bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0, 4.2, 5.0), rotation=(math.pi * 0.5, 0, 0))
C.object.data.materials.append(MAT['backdrop'])


def add_light(name, kind, loc, energy, size, color, target=(0, -0.15, 0.65)):
    ld = bpy.data.lights.new(name, type=kind)
    ld.energy = energy
    ld.color = color
    if kind == 'AREA':
        ld.size = size
    lo = O.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


add_light('Key', 'AREA', (-3.2, -3.4, 3.2), 480.0, 2.4, (1.0, 0.92, 0.80))
add_light('Fill', 'AREA', (3.2, -2.6, 2.2), 180.0, 3.4, (0.85, 0.90, 1.0))
add_light('Rim', 'AREA', (1.4, 3.2, 2.8), 320.0, 2.0, (1.0, 0.84, 0.62))

world = bpy.data.worlds.new('StudioWorld')
sc.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.14, 0.12, 0.10, 1.0)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.65

cam_d = bpy.data.cameras.new('Cam')
cam = O.new('Cam', cam_d)
sc.collection.objects.link(cam)
sc.camera = cam

os.makedirs('C:/FBExport/w/ppl', exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath='C:/FBExport/w/ppl/high_foundry_mastiff.blend')


def shot(tag, loc, target, lens, w, h):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.filepath = f'C:/FBExport/w/look-foundry_mastiff-{tag}.png'
    bpy.ops.render.render(write_still=True)


# Pulled back cleanly so full nose-to-tail profile sits with generous studio breathing room!
shot('full', (-2.75, -2.55, 1.12), (0.0, -0.15, 0.56), 46, 720, 1040)
shot('head', (-0.95, -1.72, 1.10), (0.0, -0.82, 0.94), 56, 680, 680)
shot('back', (2.65, 2.45, 1.22), (0.0, 0.05, 0.58), 46, 640, 920)
print('FB_ANIMAL_DONE foundry_mastiff')
