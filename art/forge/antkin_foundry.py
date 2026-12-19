"""Subterranean Ant-Kin Tunnel-Keeper — Firebird Wave 6 Campaign Creature Foundry.

Builds an authentic, grounded, metaball-sculpted subterranean Ant-Kin Tunnel-Keeper
for Stratum -1 (Contract C5: Buried Galleries / Pneumatic Underway).

Design principles (matching Firebird's 1870-1906 craft law):
- Zero glossy toy spheres or wooden-doll joints! Uses organic Blender metaball
  anatomy (head capsule + brow ridges, humped pronotum thorax, narrow petiole waist,
  tapered ridged gaster/abdomen, muscular segmented limbs) overlaid with fitted
  layered chitin carapace plates.
- Matte volcanic-mahogany & dark soot-obsidian chitin with subtle mineral/bronze sheen
  and micro-textured hammered bump.
- Deep dark burnt-amber faceted compound eyes recessed under heavy chitin brow ridges.
- Practical 1890s subterranean miner's gear: riveted brass brow-lamp, fitted leather
  shoulder yoke & belted tunnel-apron, caged brass oil lantern & copper crystal vials,
  and a forged-iron & brass Tunnel-Warden Pick-Halberd.

Run:
  blender -b --python-exit-code 1 --python d:/Phoenix/nix-code/games/firebird-ue/art/forge/antkin_foundry.py -- all
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SHOT_MODE = argv[0] if argv else 'all'

# Start clean
bpy.ops.wm.read_factory_settings(use_empty=True)
C = bpy.context
S = C.scene
O = bpy.data.objects

# Configure Cycles OptiX GPU (CPU fallback if unavailable)
S.render.engine = 'CYCLES'
S.cycles.samples = 72
S.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    S.cycles.device = 'GPU'
except Exception:
    S.cycles.device = 'CPU'

S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.view_settings.exposure = 0.05


# ==============================================================================
# Procedural Craft Materials (Matte Chitin, Volcanic Obsidian, Aged Brass, Leather)
# ==============================================================================
def make_chitin(name, col_a, col_b, rough=0.42, metallic=0.14, bump=0.22, scale=18.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Coat Weight'].default_value = 0.18
    bsdf.inputs['Coat Roughness'].default_value = 0.36
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = scale
    n1.inputs['Detail'].default_value = 8.0
    n1.inputs['Roughness'].default_value = 0.62
    n2 = nt.nodes.new('ShaderNodeTexVoronoi')
    n2.inputs['Scale'].default_value = scale * 2.2
    mix_col = nt.nodes.new('ShaderNodeMix')
    mix_col.data_type = 'RGBA'
    mix_col.inputs['A'].default_value = (*col_a, 1.0)
    mix_col.inputs['B'].default_value = (*col_b, 1.0)
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.25
    mr.inputs['From Max'].default_value = 0.78
    mr.inputs['To Min'].default_value = max(0.24, rough - 0.10)
    mr.inputs['To Max'].default_value = min(0.75, rough + 0.14)
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = bump
    bmp.inputs['Distance'].default_value = 0.004
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    nt.links.new(n1.outputs['Fac'], mix_col.inputs['Factor'])
    nt.links.new(mix_col.outputs['Result'], bsdf.inputs['Base Color'])
    nt.links.new(n1.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    nt.links.new(n2.outputs['Distance'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m


def make_metal(name, col_a, col_b, rough=0.30, metallic=0.92, bump=0.12):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Metallic'].default_value = metallic
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 24.0
    n1.inputs['Detail'].default_value = 7.0
    mix_col = nt.nodes.new('ShaderNodeMix')
    mix_col.data_type = 'RGBA'
    mix_col.inputs['A'].default_value = (*col_a, 1.0)
    mix_col.inputs['B'].default_value = (*col_b, 1.0)
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = max(0.14, rough - 0.08)
    mr.inputs['To Max'].default_value = min(0.55, rough + 0.14)
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = bump
    bmp.inputs['Distance'].default_value = 0.0025
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    nt.links.new(n1.outputs['Fac'], mix_col.inputs['Factor'])
    nt.links.new(mix_col.outputs['Result'], bsdf.inputs['Base Color'])
    nt.links.new(n1.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    nt.links.new(n1.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m


def make_compound_eye(name):
    """Deep dark faceted amber-honey compound eye (grounded insectoid, never white ping-pong ball)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Metallic'].default_value = 0.25
    bsdf.inputs['Roughness'].default_value = 0.16
    bsdf.inputs['Coat Weight'].default_value = 0.85
    bsdf.inputs['Coat Roughness'].default_value = 0.08
    bsdf.inputs['Emission Color'].default_value = (0.85, 0.34, 0.04, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.65
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 140.0
    vor.inputs['Randomness'].default_value = 0.12
    mix_col = nt.nodes.new('ShaderNodeMix')
    mix_col.data_type = 'RGBA'
    mix_col.inputs['A'].default_value = (0.04, 0.012, 0.004, 1.0)
    mix_col.inputs['B'].default_value = (0.42, 0.16, 0.025, 1.0)
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.35
    bmp.inputs['Distance'].default_value = 0.0015
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    nt.links.new(vor.outputs['Distance'], mix_col.inputs['Factor'])
    nt.links.new(mix_col.outputs['Result'], bsdf.inputs['Base Color'])
    nt.links.new(vor.outputs['Distance'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m


def make_emissive(name, col, strength=3.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = (*col, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.18
    bsdf.inputs['Emission Color'].default_value = (*col, 1.0)
    bsdf.inputs['Emission Strength'].default_value = strength
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m


MATS = {
    'chitin_dark': make_chitin('ChitinDark', (0.045, 0.022, 0.014), (0.115, 0.048, 0.026), rough=0.44, metallic=0.14, bump=0.24, scale=18.0),
    'chitin_plate': make_chitin('ChitinPlate', (0.068, 0.028, 0.015), (0.165, 0.066, 0.032), rough=0.38, metallic=0.20, bump=0.22, scale=22.0),
    'chitin_joint': make_chitin('ChitinJoint', (0.022, 0.016, 0.014), (0.048, 0.034, 0.026), rough=0.58, metallic=0.06, bump=0.28, scale=28.0),
    'eye_amber': make_compound_eye('EyeAmber'),
    'brass': make_metal('AgedBrass', (0.58, 0.40, 0.14), (0.34, 0.22, 0.07), rough=0.28, metallic=0.92, bump=0.12),
    'copper': make_metal('HammeredCopper', (0.52, 0.24, 0.11), (0.28, 0.12, 0.06), rough=0.32, metallic=0.90, bump=0.16),
    'iron': make_metal('ForgedIron', (0.18, 0.18, 0.19), (0.08, 0.08, 0.09), rough=0.40, metallic=0.86, bump=0.20),
    'leather': make_chitin('TunnelLeather', (0.14, 0.08, 0.042), (0.075, 0.042, 0.022), rough=0.62, metallic=0.0, bump=0.32, scale=26.0),
    'canvas': make_chitin('CavernCanvas', (0.18, 0.14, 0.095), (0.10, 0.078, 0.052), rough=0.82, metallic=0.0, bump=0.42, scale=36.0),
    'oak': make_chitin('MineOak', (0.16, 0.09, 0.04), (0.08, 0.045, 0.02), rough=0.56, metallic=0.0, bump=0.28, scale=14.0),
    'amber_glow': make_emissive('AmberGlow', (1.0, 0.56, 0.12), strength=4.2),
    'crystal_glow': make_emissive('CrystalGlow', (0.98, 0.62, 0.16), strength=2.8),
}


# ==============================================================================
# Geometry Primitives
# ==============================================================================
def link_mesh(bm, name, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    C.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def tube_along(pts, radii, name, mat, seg=12, closed_loop=False, cap=True):
    if isinstance(radii, (int, float)):
        radii = [radii] * len(pts)
    bm = bmesh.new()
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        p = Vector(p)
        if i == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif i == n - 1:
            t = (p - Vector(pts[i - 1])).normalized()
        else:
            t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        r = radii[i]
        ring = []
        for s in range(seg):
            a = math.tau * s / seg
            ring.append(bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * r))
        rings.append(ring)
    cnt = n if closed_loop else n - 1
    for i in range(cnt):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        for s in range(seg):
            s2 = (s + 1) % seg
            bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))
    if cap and not closed_loop:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_mesh(bm, name, mat)


def lathe(profile, origin, name, mat, rot_mat=None, sq=(1.0, 1.0), seg=28):
    bm = bmesh.new()
    origin = Vector(origin)
    M = rot_mat if rot_mat is not None else Matrix.Identity(3)
    rings = []
    for r, z in profile:
        ring = []
        for s in range(seg):
            a = math.tau * s / seg
            pt = Vector((math.cos(a) * r * sq[0], math.sin(a) * r * sq[1], z))
            ring.append(bm.verts.new(origin + M @ pt))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for s in range(seg):
            s2 = (s + 1) % seg
            bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_mesh(bm, name, mat)


def rows_mesh(rows, name, mat, closed=False):
    bm = bmesh.new()
    verts = [[bm.verts.new(Vector(p)) for p in row] for row in rows]
    nr = len(verts)
    nc = len(verts[0])
    for r in range(nr - 1):
        for c in range(nc if closed else nc - 1):
            c2 = (c + 1) % nc
            bm.faces.new((verts[r][c], verts[r][c2], verts[r + 1][c2], verts[r + 1][c]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_mesh(bm, name, mat)


def add_solidify(ob, thickness=0.006, offset=1.0, subsurf=1):
    sol = ob.modifiers.new('Sol', 'SOLIDIFY')
    sol.thickness = thickness
    sol.offset = offset
    if subsurf > 0:
        sub = ob.modifiers.new('Sub', 'SUBSURF')
        sub.levels = subsurf
        sub.render_levels = subsurf


def box_mesh(name, dims, pos, mat, rot_euler=(0, 0, 0), bev=0.004):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=dims, verts=bm.verts)
    if bev > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, affect='EDGES', clamp_overlap=True)
    M = Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    M.translation = Vector(pos)
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return link_mesh(bm, name, mat)


def ball(pos, rad, mat, sc=(1, 1, 1), rot=(0, 0, 0), name='Ball'):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=rad)
    M = Euler(rot, 'XYZ').to_matrix().to_4x4()
    S_m = Matrix.Diagonal((sc[0], sc[1], sc[2], 1.0))
    T = Matrix.Translation(Vector(pos))
    bmesh.ops.transform(bm, matrix=T @ M @ S_m, verts=bm.verts)
    return link_mesh(bm, name, mat)


# ==============================================================================
# 1. ORGANIC METABALL-SCULPTED ANT-KIN ANATOMY (Zero Toy Spheres!)
# ==============================================================================
# Note: In Blender MetaBall ELLIPSOID, size_x/y/z are dimensionless multipliers on `radius`!
def build_antkin_body():
    mb = bpy.data.metaballs.new('AntKinBodyMB')
    mb.resolution = 0.012
    mb.render_resolution = 0.012
    mb.threshold = 0.60
    ob = bpy.data.objects.new('AntKinBody', mb)
    C.collection.objects.link(ob)

    def add_el(co, radius, sx=1.0, sy=1.0, sz=1.0, rot=(0, 0, 0), neg=False):
        el = mb.elements.new(type='ELLIPSOID')
        el.co = Vector(co)
        el.radius = radius
        el.size_x = sx
        el.size_y = sy
        el.size_z = sz
        el.rotation = Euler(rot, 'XYZ').to_quaternion()
        el.use_negative = neg
        return el

    # --- Head: predatory tapered heart-shaped ant cranium pitched forward slightly ---
    add_el((0.0, -0.045, 1.595), 0.140, 1.08, 1.15, 0.96, rot=(-0.20, 0, 0))
    add_el((0.0, -0.105, 1.540), 0.088, 0.92, 1.12, 0.85, rot=(-0.32, 0, 0))
    add_el((0.0, -0.015, 1.652), 0.112, 1.05, 1.08, 0.72, rot=(-0.15, 0, 0))
    for sx in (-1, 1):
        add_el((sx * 0.072, -0.088, 1.622), 0.056, 0.88, 1.15, 0.56, rot=(-0.16, sx * 0.22, sx * 0.22))
        add_el((sx * 0.088, -0.095, 1.586), 0.046, 0.95, 1.05, 0.92, neg=True)

    # --- Articulated muscular neck & broad humped subterranean pronotum/thorax ---
    add_el((0.0, -0.015, 1.465), 0.088, 0.96, 1.05, 1.25, rot=(-0.15, 0, 0))
    add_el((0.0, 0.025, 1.375), 0.215, 1.18, 1.04, 0.94, rot=(-0.16, 0, 0))
    add_el((0.0, 0.018, 1.235), 0.185, 1.08, 0.96, 1.12, rot=(-0.05, 0, 0))
    add_el((0.0, 0.012, 1.095), 0.145, 0.98, 0.92, 1.12)

    # --- Ant-Kin Petiole Waist & Broad Pelvis + Sweeping Rear Gaster/Abdomen ---
    add_el((0.0, 0.014, 0.975), 0.118, 1.06, 0.96, 1.02)
    add_el((0.0, 0.008, 0.880), 0.155, 1.18, 0.98, 0.92)
    g_pts = [
        ((0.0, 0.115, 0.905), 0.112, (0.98, 1.12, 0.92)),
        ((0.0, 0.235, 0.875), 0.168, (1.02, 1.22, 0.95)),
        ((0.0, 0.355, 0.815), 0.185, (1.00, 1.25, 0.94)),
        ((0.0, 0.460, 0.745), 0.152, (0.94, 1.20, 0.90)),
        ((0.0, 0.535, 0.688), 0.098, (0.85, 1.15, 0.82)),
    ]
    for co, r, sc in g_pts:
        add_el(co, r, sc[0], sc[1], sc[2], rot=(-0.38, 0, 0))

    # Convert metaball torso/head/gaster to smooth organic mesh
    C.view_layer.update()
    deps = C.evaluated_depsgraph_get()
    ob_eval = ob.evaluated_get(deps)
    me = bpy.data.meshes.new_from_object(ob_eval)
    for p in me.polygons:
        p.use_smooth = True
    mesh_ob = bpy.data.objects.new('AntKin_ChitinBody', me)
    C.collection.objects.link(mesh_ob)
    mesh_ob.data.materials.append(MATS['chitin_dark'])
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.metaballs.remove(mb)

    # --- Smoothly Sculpted Tapered Chitin Arms, Auxiliary Limbs & Digitigrade Legs ---
    for sx in (-1, 1):
        # Broad deltoid chitin cap + seamless tapered upper & lower arm
        ball((sx * 0.228, 0.010, 1.355), 0.088, MATS['chitin_plate'], sc=(1.12, 1.02, 0.96), name=f'ant_delt_{sx}')
        sh = Vector((sx * 0.240, 0.008, 1.335))
        el_p = Vector((sx * 0.330, -0.025, 1.095))
        wr = Vector((sx * 0.315, -0.165 if sx < 0 else -0.105, 0.915 if sx < 0 else 0.895))
        tube_along([sh, sh.lerp(el_p, 0.45), el_p], [0.068, 0.056, 0.048], f'ant_uarm_{sx}', MATS['chitin_dark'], seg=16)
        ball(el_p, 0.052, MATS['chitin_joint'], sc=(0.95, 1.08, 0.95), name=f'ant_el_{sx}')
        tube_along([el_p, el_p.lerp(wr, 0.5), wr], [0.054, 0.050, 0.036], f'ant_farm_{sx}', MATS['chitin_dark'], seg=16)
        # Clawed 3-fingered chitin hand
        hp = wr + Vector((0, -0.024, -0.024))
        ball(hp, 0.042, MATS['chitin_joint'], sc=(0.88, 1.12, 0.95), name=f'ant_hand_{sx}')
        for fi, dx in enumerate((-0.020, 0.0, 0.020)):
            f0 = hp + Vector((dx, -0.024, -0.010))
            f1 = hp + Vector((dx * 1.15, -0.056, -0.045))
            tube_along([f0, f1], [0.011, 0.004], f'ant_claw_{sx}_{fi}', MATS['chitin_joint'], seg=8)

        # Secondary sleek folded subterranean auxiliary limbs tucked cleanly at ribs
        a0 = Vector((sx * 0.160, -0.015, 1.165))
        a1 = Vector((sx * 0.255, -0.065, 1.055))
        a2 = Vector((sx * 0.185, -0.145, 0.985))
        tube_along([a0, a0.lerp(a1, 0.5), a1], [0.028, 0.023, 0.019], f'ant_aux1_{sx}', MATS['chitin_joint'], seg=12)
        ball(a1, 0.023, MATS['chitin_plate'], name=f'ant_auxj_{sx}')
        tube_along([a1, a1.lerp(a2, 0.55), a2], [0.021, 0.016, 0.006], f'ant_aux2_{sx}', MATS['chitin_joint'], seg=12)

        # Powerful digitigrade insectoid legs with chitin knee & shin armor plates
        hip = Vector((sx * 0.135, 0.005, 0.855))
        knee = Vector((sx * 0.172, -0.072, 0.515))
        ankle = Vector((sx * 0.158, 0.032, 0.205))
        foot = Vector((sx * 0.162, -0.040, 0.036))
        tube_along([hip, hip.lerp(knee, 0.45), knee], [0.082, 0.070, 0.056], f'ant_thigh_{sx}', MATS['chitin_dark'], seg=16)
        ball(knee, 0.060, MATS['chitin_plate'], sc=(0.95, 1.18, 1.05), name=f'ant_knee_{sx}')
        tube_along([knee, knee.lerp(ankle, 0.48), ankle], [0.058, 0.048, 0.036], f'ant_shin_{sx}', MATS['chitin_dark'], seg=16)
        ball(ankle, 0.040, MATS['chitin_joint'], sc=(0.95, 1.10, 0.95), name=f'ant_ankle_{sx}')
        tube_along([ankle, ankle.lerp(foot, 0.5), foot], [0.038, 0.036, 0.032], f'ant_tarsus_{sx}', MATS['chitin_joint'], seg=14)
        # Solid armored tripod foot & clawed toes planted flat on stone floor
        ball(foot, 0.046, MATS['chitin_plate'], sc=(0.95, 1.25, 0.68), name=f'ant_foot_{sx}')
        for ti, (dx, dy) in enumerate(((-0.034, -0.075), (0.0, -0.095), (0.034, -0.075))):
            tube_along([foot + Vector((dx * 0.45, -0.02, -0.005)), foot + Vector((dx, dy, -0.018))], [0.018, 0.006], f'ant_toe_{sx}_{ti}', MATS['chitin_joint'], seg=8)
        tube_along([foot + Vector((0, 0.02, -0.005)), foot + Vector((0, 0.072, -0.018))], [0.017, 0.007], f'ant_heel_{sx}', MATS['chitin_joint'], seg=8)

    return mesh_ob


# ==============================================================================
# 2. SCULPTED HEAD DETAILS: COMPOUND EYES, MANDIBLES, ANTENNAE & BRASS BROW-LAMP
# ==============================================================================
def add_head_features():
    # Recessed dark faceted amber compound eyes tucked cleanly under chitin brow ridges
    for sx in (-1, 1):
        ball((sx * 0.088, -0.098, 1.586), 0.038, MATS['eye_amber'], sc=(0.76, 1.12, 0.88), rot=(-0.18, sx * 0.16, sx * 0.34), name=f'ant_eye_{sx}')
        pts_rim = []
        for i in range(15):
            a = -0.3 + 3.4 * (i / 14.0)
            pts_rim.append((sx * (0.086 + 0.030 * math.cos(a)), -0.098 - 0.036 * math.sin(a), 1.592 + 0.030 * math.sin(a)))
        tube_along(pts_rim, 0.0085, f'ant_brow_{sx}', MATS['chitin_plate'], seg=8)

    # Curved serrated obsidian mandibles (interlocking pincer silhouette)
    for sx in (-1, 1):
        pts_m = [
            (sx * 0.052, -0.115, 1.525),
            (sx * 0.068, -0.162, 1.495),
            (sx * 0.044, -0.194, 1.472),
            (sx * 0.012, -0.198, 1.468),
        ]
        tube_along(pts_m, [0.022, 0.019, 0.013, 0.004], f'ant_mand_{sx}', MATS['chitin_joint'], seg=10)
        # Inner mandible tooth serration
        ball((sx * 0.034, -0.172, 1.484), 0.010, MATS['chitin_joint'], sc=(0.8, 1.2, 0.7), name=f'ant_tooth_{sx}')

    # Jointed elbowed Ant-Kin antennae (scape + slender tapering funiculus)
    for sx in (-1, 1):
        pts_a = [
            (sx * 0.030, -0.118, 1.630),
            (sx * 0.068, -0.165, 1.715),
            (sx * 0.145, -0.178, 1.815),
            (sx * 0.245, -0.148, 1.868),
            (sx * 0.315, -0.110, 1.855),
        ]
        tube_along(pts_a, [0.011, 0.0085, 0.0068, 0.0052, 0.0032], f'ant_ant_{sx}', MATS['chitin_plate'], seg=10)
        ball((sx * 0.145, -0.178, 1.815), 0.0095, MATS['chitin_joint'], name=f'ant_antjoint_{sx}')

    # 1890s Subterranean Tunnel-Keeper's Riveted Brass Brow-Lamp Diadem!
    pts_band = []
    for i in range(19):
        a = -math.pi * 0.72 + math.pi * 1.44 * (i / 18.0)
        pts_band.append((math.sin(a) * 0.116, -0.042 - math.cos(a) * 0.118, 1.650 + 0.010 * math.cos(a)))
    tube_along(pts_band, 0.011, 'ant_lampband', MATS['brass'], seg=10)
    # Recessed brass miner's headlamp bezel + warm amber lens
    MF = Euler((math.pi * 0.44, 0.0, 0.0), 'XYZ').to_matrix()
    lp = Vector((0.0, -0.158, 1.654))
    lathe([(.024, -.016), (.034, -.012), (.036, .016), (.028, .022), (.022, .014)], lp, 'ant_lampbezel', MATS['brass'], MF, seg=24)
    lathe([(.001, .006), (.024, .008), (.024, .014), (.001, .015)], lp, 'ant_lampglass', MATS['amber_glow'], MF, seg=24)
    # Protective vertical brass guard bar across lamp glass
    tube_along([lp + Vector((0, -0.018, -0.028)), lp + Vector((0, -0.025, 0.0)), lp + Vector((0, -0.018, 0.028))], 0.0035, 'ant_lampguard', MATS['iron'], seg=6)


# ==============================================================================
# 3. LAYERED CARAPACE ARMOR PLATES & OVERLAPPING GASTER BANDS
# ==============================================================================
def add_carapace_plates():
    # Layered dorsal pronotum shoulder-mantle carapace plates (sculpted curved shells!)
    for sx in (-1, 1):
        R = []
        for k in range(6):
            v = k / 5.0
            row = []
            for i in range(9):
                u = (i / 8.0) - 0.5
                x = sx * (0.145 + 0.135 * v + 0.012 * math.cos(u * math.pi))
                y = 0.018 + u * 0.215 * (0.85 + 0.30 * v)
                z = 1.468 - 0.115 * (v ** 1.35) - 0.042 * (u * u * 4.0)
                row.append((x, y, z))
            R.append(row)
        pl = rows_mesh(R, f'ant_shplate_{sx}', MATS['chitin_plate'])
        add_solidify(pl, thickness=0.012, offset=1.0, subsurf=1)

    # Layered dorsal ridge plates down spine & gaster (rich segmented insect silhouette!)
    gaster_rings = [
        ((0.0, 0.18, 0.90), 0.128, -0.20),
        ((0.0, 0.28, 0.85), 0.156, -0.35),
        ((0.0, 0.38, 0.79), 0.145, -0.45),
        ((0.0, 0.47, 0.72), 0.108, -0.55),
    ]
    for idx, (co, r, pitch) in enumerate(gaster_rings):
        M = Euler((pitch, 0, 0), 'XYZ').to_matrix()
        lathe([(r * 0.96, -0.024), (r * 1.04, 0.0), (r * 1.01, 0.024)], co, f'ant_gplate_{idx}', MATS['chitin_plate'], M, sq=(1.02, 0.94), seg=28)
        # Thin hammered brass guild-ring inlay on the first two gaster plates
        if idx < 2:
            lathe([(r * 1.045, -0.006), (r * 1.06, 0.0), (r * 1.045, 0.006)], co, f'ant_gtrim_{idx}', MATS['brass'], M, sq=(1.02, 0.94), seg=28)

    # Riveted brass & leather forearm bracers + spiked chitin shin guards
    for sx in (-1, 1):
        el_p = Vector((sx * 0.325, -0.025, 1.095))
        wr = Vector((sx * 0.315, -0.155 if sx < 0 else -0.105, 0.925 if sx < 0 else 0.895))
        mid = el_p.lerp(wr, 0.55)
        ax = (wr - el_p).normalized()
        rot = ax.to_track_quat('Z', 'Y').to_matrix()
        lathe([(.058, -.068), (.062, .0), (.054, .065)], mid, f'ant_bracer_{sx}', MATS['leather'], rot, seg=20)
        lathe([(.064, -.064), (.066, -.054), (.064, -.044)], mid, f'ant_brim_{sx}', MATS['brass'], rot, seg=20)
        lathe([(.056, .044), (.058, .054), (.056, .064)], mid, f'ant_brim2_{sx}', MATS['brass'], rot, seg=20)


# ==============================================================================
# 4. PRACTICAL 1890s SUBTERRANEAN TUNNEL-KEEPER GEAR (Yoke, Apron, Belt, Lantern)
# ==============================================================================
def add_tunnel_gear():
    # Fitted dark-leather & brass gorget collar around neck/upper chest
    lathe([(.095, -.020), (.138, -.042), (.165, -.048), (.132, -.025), (.088, .018)],
          Vector((0.0, 0.008, 1.465)), 'ant_gorget', MATS['leather'], Euler((-0.18, 0, 0)).to_matrix(), sq=(1.12, 1.05), seg=32)
    lathe([(.144, -.044), (.168, -.048), (.164, -.036)],
          Vector((0.0, 0.008, 1.465)), 'ant_gorget_trim', MATS['brass'], Euler((-0.18, 0, 0)).to_matrix(), sq=(1.12, 1.05), seg=32)

    # Fitted heavy weathered-canvas miner's chest-and-waist apron sculpted snugly over thorax!
    R = []
    for k in range(10):
        t = k / 9.0
        z = 1.385 - 0.64 * t
        rad_y = 0.195 - 0.038 * math.sin(t * math.pi * 0.9) + 0.022 * (t ** 2)
        half_w = 0.158 - 0.028 * math.sin(t * math.pi) + 0.042 * (t ** 2)
        row = []
        for i in range(13):
            u = (i / 12.0) - 0.5
            ang = u * math.pi * 0.92
            x = math.sin(ang) * half_w * 1.12
            y = 0.015 - math.cos(ang) * rad_y
            row.append((x, y, z))
        R.append(row)
    apron = rows_mesh(R, 'ant_apron', MATS['canvas'])
    add_solidify(apron, thickness=0.009, offset=1.0, subsurf=1)

    # Fitted leather harness straps hugging the apron shoulders + central brass badge clasp
    for sx in (-1, 1):
        pts_s = [
            (sx * 0.130, -0.115, 1.415),
            (sx * 0.148, -0.168, 1.315),
            (sx * 0.132, -0.172, 1.175),
            (sx * 0.118, -0.155, 1.015),
        ]
        tube_along(pts_s, 0.015, f'ant_strap_{sx}', MATS['leather'], seg=8)
        ball((sx * 0.140, -0.174, 1.345), 0.012, MATS['brass'], sc=(1, 0.5, 1), name=f'ant_sstud_{sx}')

    # Heavy riveted subterranean utility belt at hip + brass buckle
    lathe([(.155, -.036), (.168, -.032), (.170, .032), (.155, .036)], Vector((0.0, 0.005, 0.955)), 'ant_belt', MATS['leather'], sq=(1.08, 1.08), seg=36)
    box_mesh('ant_buckle', (0.088, 0.024, 0.078), (0.0, -0.184, 0.955), MATS['brass'], bev=0.004)
    box_mesh('ant_buckle_in', (0.052, 0.028, 0.044), (0.0, -0.185, 0.955), MATS['iron'], bev=0.002)

    # Caged 1890s brass tunnel oil-lantern hanging on left hip!
    lp = Vector((0.185, -0.085, 0.825))
    lathe([(.001, -.075), (.042, -.070), (.046, -.045), (.038, -.040)], lp, 'ant_lant_base', MATS['brass'], seg=20)
    lathe([(.032, -.042), (.034, .038), (.032, .042)], lp, 'ant_lant_glass', MATS['amber_glow'], seg=20)
    lathe([(.044, .040), (.048, .052), (.028, .082), (.001, .088)], lp, 'ant_lant_cap', MATS['brass'], seg=20)
    for k in range(4):
        a = math.tau * k / 4.0 + 0.4
        p1 = lp + Vector((math.cos(a) * 0.042, math.sin(a) * 0.042, -0.046))
        p2 = lp + Vector((math.cos(a) * 0.042, math.sin(a) * 0.042, 0.044))
        tube_along([p1, p2], 0.0038, f'ant_lant_bar_{k}', MATS['iron'], seg=6)

    # Leather ore-sample satchel + glowing amber cavern crystal vials on right hip
    box_mesh('ant_satchel', (0.068, 0.115, 0.135), (-0.188, -0.035, 0.855), MATS['leather'], rot_euler=(0, 0.12, -0.15), bev=0.008)
    box_mesh('ant_sat_clasp', (0.016, 0.032, 0.032), (-0.224, -0.042, 0.865), MATS['brass'], bev=0.003)
    for k, dy in enumerate((-0.098, -0.135)):
        vp = Vector((-0.145, dy, 0.905))
        lathe([(.001, -.048), (.016, -.044), (.016, .024), (.011, .038)], vp, f'ant_vial_{k}', MATS['crystal_glow'], seg=14)
        lathe([(.012, .026), (.015, .028), (.015, .044), (.001, .046)], vp, f'ant_vcap_{k}', MATS['copper'], seg=14)


# ==============================================================================
# 5. FORGED-IRON & BRASS TUNNEL-WARDEN PICK-HALBERD (Held in Right Hand)
# ==============================================================================
def add_warden_pick():
    grip = Vector((-0.315, -0.182, 0.900))
    tilt = Euler((0.14, 0.08, 0.0), 'XYZ').to_matrix()
    # Reinforced mine-oak haft with leather grip wrap & brass butt-cap
    lathe([(.001, -.78), (.019, -.76), (.020, .82), (.024, .88), (.001, .90)], grip, 'ant_pick_shaft', MATS['oak'], tilt, seg=14)
    lathe([(.023, -.14), (.024, .14)], grip, 'ant_pick_wrap', MATS['leather'], tilt, seg=14)
    lathe([(.001, -.80), (.021, -.78), (.021, -.71)], grip, 'ant_pick_butt', MATS['brass'], tilt, seg=14)

    hc = grip + tilt @ Vector((0.0, 0.0, 0.78))
    # Riveted brass collar socket
    box_mesh('ant_pick_sock', (0.056, 0.082, 0.115), hc, MATS['brass'], (0.14, 0.08, 0.0), bev=0.006)
    # Forward curved forged-iron tunneling pick spike (-Y)
    pts_f = [
        hc + tilt @ Vector((0, -0.025, 0.015)),
        hc + tilt @ Vector((0, -0.135, 0.012)),
        hc + tilt @ Vector((0, -0.245, -0.035)),
        hc + tilt @ Vector((0, -0.325, -0.105)),
    ]
    tube_along(pts_f, [0.028, 0.022, 0.014, 0.003], 'ant_pick_spike', MATS['iron'], seg=8)
    # Rear heavy square demolition-hammer adze (+Y)
    box_mesh('ant_pick_hammer', (0.048, 0.135, 0.072), hc + tilt @ Vector((0.0, 0.085, 0.005)), MATS['iron'], (0.14, 0.08, 0.0), bev=0.005)
    # Crowned warm-amber subterranean resonance crystal inset at top of halberd socket
    lathe([(.001, .0), (.026, .018), (.030, .062), (.014, .112), (.001, .128)],
          hc + tilt @ Vector((0.0, 0.0, 0.052)), 'ant_pick_crystal', MATS['amber_glow'], tilt, seg=6)


# ==============================================================================
# Build Scene & Studio Subterranean Gallery Lighting
# ==============================================================================
build_antkin_body()
add_head_features()
add_carapace_plates()
add_tunnel_gear()
add_warden_pick()

# Grounded subterranean stone floor (open 360 so front, head & back cameras all see cleanly)
bg_mat = make_chitin('GalleryStone', (0.095, 0.076, 0.058), (0.042, 0.036, 0.032), rough=0.86, metallic=0.0, bump=0.36, scale=4.5)
rows_mesh([[(-12.0, -12.0, 0.0), (12.0, -12.0, 0.0)], [(-12.0, 12.0, 0.0), (12.0, 12.0, 0.0)]], 'Plane_Gallery', bg_mat)

# Dark ambient world (moody cavern depth)
w = bpy.data.worlds.new('GalleryWorld')
S.world = w
w.use_nodes = True
wn = w.node_tree.nodes
wn['Background'].inputs['Color'].default_value = (0.032, 0.028, 0.025, 1.0)
wn['Background'].inputs['Strength'].default_value = 0.55


def add_area_light(name, loc, target, energy, color, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.color = color
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    C.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return lo


# Rich 3-point subterranean lighting: warm gas-lantern key, cool slate-shaft rim, subtle bounce fill
add_area_light('KeyWarm', (-2.4, -2.8, 2.5), (0.0, 0.0, 1.15), 260.0, (1.0, 0.80, 0.56), 1.8)
add_area_light('RimCool', (2.6, 2.2, 2.4), (0.0, 0.0, 1.20), 220.0, (0.62, 0.78, 1.0), 1.6)
add_area_light('FillSoft', (2.2, -2.5, 1.3), (0.0, 0.0, 1.05), 85.0, (0.95, 0.82, 0.68), 2.2)

# Save high-res blend
os.makedirs('C:/FBExport/w/ppl', exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath='C:/FBExport/w/ppl/high_antkin_warden.blend')


def shot(tag, cam_loc, target, lens, w_px, h_px):
    cd = bpy.data.cameras.new(f'Cam_{tag}')
    cd.lens = lens
    co = bpy.data.objects.new(f'Cam_{tag}', cd)
    C.collection.objects.link(co)
    co.location = Vector(cam_loc)
    co.rotation_euler = (Vector(target) - Vector(cam_loc)).to_track_quat('-Z', 'Y').to_euler()
    S.camera = co
    S.render.resolution_x = w_px
    S.render.resolution_y = h_px
    S.render.filepath = f'C:/FBExport/w/look-antkin_warden-{tag}.png'
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.cameras.remove(cd)


if SHOT_MODE in ('all', 'full'):
    shot('full', (-1.55, -4.15, 1.38), (0.0, 0.0, 0.96), 54, 720, 1040)
if SHOT_MODE in ('all', 'head'):
    shot('head', (-0.62, -1.65, 1.68), (0.0, -0.04, 1.50), 62, 680, 680)
if SHOT_MODE in ('all', 'back'):
    shot('back', (1.75, 3.65, 1.48), (0.0, 0.0, 1.02), 54, 640, 920)

print('FB_ANTKIN_DONE antkin_warden')
