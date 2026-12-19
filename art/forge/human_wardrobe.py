"""FIREBIRD — Modular Practical 1890s Human Wardrobe System (Blender 4.5 + OptiX).

Builds grounded, smart, practical 1870-1910 human characters (bad guys, giants,
and playable heroes) directly on top of the cloth-simulated leather human rig
(C:/FBExport/w/torchman_rig.blend) and procedural worn-leather/wool shaders
(C:/FBExport/w/render.py).

Usage:
  blender -b --python art/forge/human_wardrobe.py -- <recipe> [shots]
  blender -b --python art/forge/human_wardrobe.py -- foreman
  blender -b --python art/forge/human_wardrobe.py -- sapper
  blender -b --python art/forge/human_wardrobe.py -- surveyor
  blender -b --python art/forge/human_wardrobe.py -- heavy_giant

Outputs:
  - C:/FBExport/w/ppl/high_<recipe>.blend  (ready for mesh_ppl.py 4K bake & finish_ppl.py FBX export)
  - C:/FBExport/w/look-<recipe>-full.png
  - C:/FBExport/w/look-<recipe>-head.png
  - C:/FBExport/w/look-<recipe>-back.png
"""

import bpy
import bmesh
import math
import os
import pickle
import random
import sys
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from realistic_head import add_realistic_head

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['foreman']
WHO = argv[0]
SHOT_MODE = argv[1] if len(argv) > 1 else 'all'

# Load the cloth-simulated leather human rig + worn-leather/wool shader library from render.py
sys.argv = ['x', '--', 'torchman_rig.blend', 'look-' + WHO]
exec(open('C:/FBExport/w/render.py').read().split("if __name__")[0])

random.seed(1893)
C = bpy.context
O = bpy.data.objects
rig = next(o for o in O if o.type == 'ARMATURE')
B = {b.name: rig.matrix_world @ b.head_local for b in rig.data.bones}


# ==============================================================================
# Core Mesh & Projection Helpers
# ==============================================================================
def kind(*ks):
    return [o for o in O if o.type == 'MESH' and o.name.split('.')[0].split('_')[0] in ks]


def wear(m, *ks):
    for o in kind(*ks):
        o.data.materials.clear()
        o.data.materials.append(m)


def hide(*ks):
    for o in kind(*ks):
        o.hide_render = True


def make_obj(bm, name, m, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = O.new(name, me)
    sc.collection.objects.link(o)
    me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = smooth
    return o


def rows_mesh(R, name, m, closed=True, cap_ends=False):
    bm = bmesh.new()
    V = [[bm.verts.new(p) for p in r] for r in R]
    n = len(R[0])
    for a, b in zip(V, V[1:]):
        for i in range(n if closed else n - 1):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if cap_ends and closed and len(V) >= 2:
        try:
            bm.faces.new(V[0][::-1])
            bm.faces.new(V[-1])
        except ValueError:
            pass
    return make_obj(bm, name, m)


def lathe(prof, at, name, m, M=None, sq=(1.0, 1.0), seg=44):
    M = M or Matrix.Identity(3)
    R = [
        [
            Vector(at) + M @ Vector((
                math.cos(math.tau * i / seg) * r * sq[0],
                math.sin(math.tau * i / seg) * r * sq[1],
                z,
            ))
            for i in range(seg)
        ]
        for r, z in prof
    ]
    return rows_mesh(R, name, m, closed=True)


def tube_along(pts, radii, name, m, seg=14, closed_loop=False):
    """Sweeps a smooth circular tube along a 3D polyline."""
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
            u = (prev_u - t * prev_u.dot(t))
            if u.length < 1e-5:
                ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                u = t.cross(ref)
            u.normalize()
        v = t.cross(u).normalized()
        prev_u = u
        rad = radii[i]
        R.append([p + (u * math.cos(math.tau * j / seg) + v * math.sin(math.tau * j / seg)) * rad for j in range(seg)])
    if closed_loop:
        R.append(R[0])
    return rows_mesh(R, name, m, closed=True, cap_ends=not closed_loop)


def box_mesh(name, size, loc, m, rot=None, bev=0.004):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    o = C.object
    o.name = name
    o.data.transform(Matrix.Diagonal((*size, 1.0)))
    if bev > 0:
        b = o.modifiers.new('bev', 'BEVEL')
        b.width = bev
        b.segments = 3
        bpy.ops.object.modifier_apply(modifier='bev')
    o.matrix_world = Matrix.Translation(loc) @ (rot or Matrix.Identity(4))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.materials.clear()
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def ball(at, r, m, sc_=(1, 1, 1), name='stud', rot=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=16, ring_count=10, location=(0, 0, 0))
    o = C.object
    o.name = name
    o.data.transform(Matrix.Diagonal((*sc_, 1.0)))
    o.matrix_world = Matrix.Translation(at) @ (rot or Matrix.Identity(4))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.materials.clear()
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def thick(o, t, lv=1, off=1.0, bev=0.0):
    m = o.modifiers.new('t', 'SOLIDIFY')
    m.thickness = t
    m.offset = off
    if bev:
        b = o.modifiers.new('b', 'BEVEL')
        b.width = bev
        b.segments = 2
    if lv:
        s = o.modifiers.new('s', 'SUBSURF')
        s.levels = s.render_levels = lv
    return o


def bvh(*ks, max_abs_x=None):
    vs, fs = [], []
    deps = C.evaluated_depsgraph_get()
    for o in kind(*ks):
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        n = len(vs)
        wverts = [o.matrix_world @ v.co for v in me.vertices]
        vs += wverts
        if max_abs_x is None:
            fs += [[i + n for i in p.vertices] for p in me.polygons]
        else:
            for p in me.polygons:
                if all(abs(wverts[i].x) < max_abs_x or wverts[i].z > 1.42 for i in p.vertices):
                    fs.append([i + n for i in p.vertices])
        eo.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs)


def trunk_bvh(*ks):
    """BVH of the torso & skirt excluding arms/sleeves so aprons and sashes never spike onto wrists."""
    return bvh(*ks, max_abs_x=0.205)


def add_coat_collar(collar_mat, trim_mat=None):
    """Tailored 1890s leather shoulder mantle-yoke + standing collar closing the collarbone cleanly."""
    trim_mat = trim_mat or MATS['espresso']
    T = bvh('coat')
    # Smooth leather shoulder yoke sitting cleanly ABOVE coat trapezius (z=1.568 down to 1.42)
    RY = []
    seg = 56
    for k in range(11):
        t = k / 10.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            rx = 0.085 + 0.165 * (t ** 0.72)
            ry = 0.092 + 0.082 * (t ** 0.78)
            # Stay high over trapezius (t < 0.65) before sloping cleanly down over chest & deltoids
            z = 1.568 - 0.140 * (t ** 1.95) - 0.015 * max(0.0, -sa) * (t ** 1.4)
            p = Vector((ca * rx, 0.008 + sa * ry, z))
            if t > 0.65:
                d = Vector((ca, sa, -0.20)).normalized()
                hit = T.ray_cast(Vector((0, 0.008, z + 0.04)) + d * 0.45, -d)
                if hit[0] and abs(hit[0].x) < 0.25:
                    q = hit[0] + hit[1] * 0.010
                    w = (t - 0.65) / 0.35
                    p = p.lerp(q, w * 0.55)
            row.append(p)
        RY.append(row)
    yoke = rows_mesh(RY, 'coat_yoke', collar_mat, closed=True)
    thick(yoke, 0.007, lv=1, off=1.0)

    # Crisp standing leather collar framing the base of the woven scarf
    RC = []
    for k in range(8):
        t = k / 7.0
        z = 1.535 + 0.056 * t
        flare = 1.0 + 0.15 * (t ** 1.15)
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.sin(a), -math.cos(a)
            front_dip = max(0.0, -sa - 0.35) * 0.028 * t
            row.append(Vector((ca * 0.096 * flare, 0.006 + sa * 0.104 * flare, z - front_dip)))
        RC.append(row)
    col = rows_mesh(RC, 'coat_collar', trim_mat, closed=True)
    thick(col, 0.006, lv=1, off=1.0)


def mini_buckle(p, n, up, w, h, m, name='buckle_new'):
    n = n.normalized()
    x = up.cross(n).normalized()
    y = n.cross(x).normalized()
    M = Matrix((x, y, n)).transposed().to_4x4()
    r = max(0.0022, min(w, h) * 0.11)
    segs = [
        ((-w / 2, -h / 2), (w / 2, -h / 2)),
        ((w / 2, -h / 2), (w / 2, h / 2)),
        ((w / 2, h / 2), (-w / 2, h / 2)),
        ((-w / 2, h / 2), (-w / 2, -h / 2)),
        ((-w / 2, 0), (w / 2, 0)),
    ]
    obs = []
    for a, b in segs:
        va = Vector((*a, 0))
        vb = Vector((*b, 0))
        L = (vb - va).length + r * 1.4
        d = (vb - va).normalized()
        ang = math.atan2(d.y, d.x)
        obs.append(box_mesh(
            name, (L, r * 2, r * 2),
            Vector(p) + M.to_3x3() @ ((va + vb) * 0.5) + n * (r * 1.1),
            m, M @ Matrix.Rotation(ang, 4, 'Z'), bev=r * 0.35
        ))
    for x_ in C.selected_objects:
        x_.select_set(False)
    for o in obs:
        o.select_set(True)
    C.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    return C.object


# ==============================================================================
# Period 1870-1910 Material Library (Zero Neon — Real Leather, Wool, Brass)
# ==============================================================================
MATS = {
    # Coats & Over-layers (oiled weathered leather & heavy wool)
    'oxblood': mat('OxbloodLeather', (.055, .009, .008), (.135, .022, .016), .46, edge=(.30, .09, .055), dust=.68),
    'oxblood_sk': mat('OxbloodSkirt', (.050, .008, .007), (.120, .020, .015), .48, edge=(.28, .085, .050), dust=.72, soft=.30),
    'espresso': mat('EspressoLeather', (.018, .010, .007), (.046, .025, .016), .45, edge=(.18, .10, .052), dust=.50),
    'espresso_sk': mat('EspressoSkirt', (.016, .009, .006), (.042, .023, .015), .48, edge=(.17, .095, .05), dust=.65, soft=.30),
    'slate': mat('SlateLeather', (.017, .020, .025), (.045, .052, .062), .52, edge=(.13, .135, .145), dust=.62),
    'slate_sk': mat('SlateSkirt', (.015, .018, .022), (.040, .046, .056), .55, edge=(.12, .125, .135), dust=.72, soft=.30),
    'ochre_apron': mat('OchreApron', (.088, .046, .016), (.195, .108, .040), .50, edge=(.36, .22, .10), dust=.42),
    'olive': mat('OliveDuster', (.026, .030, .018), (.068, .074, .044), .52, edge=(.19, .19, .11), dust=.68),
    'olive_sk': mat('OliveSkirt', (.024, .028, .016), (.062, .068, .040), .55, edge=(.17, .17, .10), dust=.76, soft=.30),
    'saddle': mat('SaddleLeather', (.052, .024, .011), (.125, .058, .026), .46, edge=(.28, .15, .07), dust=.35),
    'chestnut': mat('ChestnutHeavy', (.036, .016, .009), (.092, .042, .021), .44, edge=(.24, .12, .058), dust=.38),
    'soot_wool': mat('SootWool', (.015, .014, .015), (.038, .036, .037), .78, edge=(.11, .10, .09), dust=.65),
    'soot_wool_sk': mat('SootWoolSkirt', (.014, .013, .014), (.034, .032, .033), .80, edge=(.10, .09, .08), dust=.78, soft=.30),
    'navy_wool': mat('NavyWool', (.010, .014, .024), (.028, .036, .056), .70, edge=(.10, .11, .13), dust=.58),
    'navy_wool_sk': mat('NavyWoolSkirt', (.009, .012, .021), (.024, .032, .050), .74, edge=(.09, .10, .12), dust=.70, soft=.30),
    'plum_trench': mat('PlumTrench', (.024, .013, .020), (.062, .032, .050), .52, edge=(.16, .10, .13), dust=.62),
    'plum_trench_sk': mat('PlumTrenchSkirt', (.021, .011, .018), (.054, .028, .044), .55, edge=(.14, .09, .11), dust=.72, soft=.30),
    'forest_lab': mat('ForestLab', (.012, .026, .022), (.032, .064, .054), .50, edge=(.11, .17, .14), dust=.58),
    'forest_lab_sk': mat('ForestLabSkirt', (.010, .022, .019), (.028, .056, .048), .54, edge=(.10, .15, .13), dust=.68, soft=.30),
    'russet_apron': mat('RussetApron', (.068, .022, .010), (.155, .055, .024), .48, edge=(.30, .14, .06), dust=.42),
    'firebird_crimson': mat('FirebirdCrimson', (.088, .010, .006), (.205, .028, .014), .44, edge=(.42, .13, .05), dust=.45),
    'firebird_crimson_sk': mat('FirebirdCrimsonSkirt', (.076, .009, .006), (.175, .024, .012), .48, edge=(.36, .11, .045), dust=.58, soft=.30),
    'ivory_silk': mat('IvorySilk', (.30, .24, .15), (.48, .40, .27), .78, weave=True, fine=440, bump=.35),
    'lantern_glow': mat('LanternGlow', (.75, .36, .06), (1.0, .62, .16), .12, 0, bump=0),

    # Woven Fabrics & Felt
    'scarf_charcoal': mat('ScarfCharcoal', (.020, .018, .020), (.052, .046, .048), .92, weave=True, fine=420, bump=.5),
    'scarf_crimson': mat('ScarfCrimson', (.090, .011, .009), (.195, .026, .018), .90, weave=True, fine=420, bump=.5),
    'scarf_cream': mat('ScarfCream', (.140, .115, .082), (.285, .235, .170), .92, weave=True, fine=420, bump=.5),
    'scarf_ochre': mat('ScarfOchre', (.110, .062, .018), (.225, .135, .042), .90, weave=True, fine=420, bump=.5),
    'felt_dark': mat('FeltDark', (.014, .011, .010), (.035, .028, .024), .82, edge=(.09, .075, .065), bump=.30, fine=340),
    'felt_olive': mat('FeltOlive', (.024, .026, .016), (.058, .062, .038), .82, edge=(.13, .13, .08), bump=.30, fine=340),
    'felt_slate': mat('FeltSlate', (.016, .019, .024), (.042, .048, .058), .80, edge=(.10, .11, .12), bump=.30, fine=340),
    'hemp_rope': mat('HempRope', (.14, .105, .062), (.27, .205, .120), .90, weave=True, fine=320, bump=.65),
    'parchment': mat('Parchment', (.34, .28, .19), (.48, .40, .28), .84, bump=.18, fine=220),
    'ledger_leather': mat('LedgerLeather', (.042, .014, .008), (.095, .032, .018), .44, edge=(.22, .10, .05)),
    'visor_gloss': mat('VisorGloss', (.008, .007, .007), (.020, .018, .018), .22, edge=(.08, .07, .06)),

    # Metals, Wood & Glass
    'brass': mat('BrassBright', (.24, .13, .04), (.68, .42, .14), .30, 1, bump=.06),
    'bronze': mat('AgedBronze', (.11, .055, .020), (.36, .19, .068), .38, 1, bump=.14),
    'verdigris': mat('VerdigrisBell', (.052, .092, .072), (.18, .22, .16), .56, .62, scale=7, bump=.28, fine=190, edge=(.38, .25, .10)),
    'copper': mat('HammeredCopper', (.24, .085, .038), (.62, .25, .11), .34, 1, scale=11, bump=.16, fine=180),
    'iron': mat('ForgedIron', (.020, .020, .022), (.068, .066, .064), .46, 1, scale=9, bump=.26, fine=170),
    'oak': mat('WeatheredOak', (.036, .017, .008), (.098, .048, .021), .58, edge=(.20, .11, .055), scale=12),
    'amber_vial': mat('AmberVial', (.18, .065, .010), (.42, .16, .022), .08, 0, bump=0),
    'vis_smoked': mat('VisorSmoked', (.010, .012, .014), (.022, .026, .030), .05, 0, bump=0),
    'head_shadow': mat('HeadShadow', (.018, .014, .012), (.038, .030, .025), .88, weave=True, fine=380, bump=.35),
    'gauge_face': mat('GaugeFace', (.45, .38, .25), (.62, .54, .38), .35, 0, bump=.04),
    'green_lens': mat('GreenLens', (.012, .032, .020), (.028, .068, .042), .05, 0, bump=0),
}
MATS['amber_vial'].node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 1.0
MATS['green_lens'].node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 1.0
MATS['vis_smoked'].node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 1.0
MATS['lantern_glow'].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1.0, 0.56, 0.14, 1.0)
MATS['lantern_glow'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.4

# Trim trousers slightly inside skirt so they never poke through (same polish as looks.py)
for o in kind('trousers'):
    for v in o.data.vertices:
        k = 'l' if v.co.x > 0 else 'r'
        A, E = B['thigh_' + k], B['calf_' + k]
        t = max(0.0, min(1.0, (A.z - v.co.z) / (A.z - E.z)))
        c = A.lerp(E, t)
        w = max(0.0, min(1.0, (v.co.z - 0.40) / 0.12))
        v.co.x += (c.x - v.co.x) * 0.17 * w
        v.co.y += (c.y - v.co.y) * 0.17 * w


# ==============================================================================
# Modular Headgear Pieces
# ==============================================================================
def add_wide_brim_hat(felt_mat, band_mat=None, tilt_x=0.055, brim_w=0.118):
    """Authentic 1890s pinched-crown wide-brim felt field hat with leather band & buckle."""
    hide('hood')
    band_mat = band_mat or MATS['saddle']
    at = Vector((0.0, 0.004, 1.772))
    tilt = Euler((tilt_x, 0.0, 0.0), 'XYZ').to_matrix()
    seg = 64

    # Sculpted curved brim: dips slightly front (-Y) and back (+Y), lifts gently on sides
    R = []
    for k in range(11):
        t = k / 10.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            # Ellipse fits head closely (narrower X, longer Y)
            rx0, ry0 = 0.098, 0.115
            r_add = brim_w * t
            x = ca * (rx0 + r_add)
            y = sa * (ry0 + r_add * 1.05)
            # Classic front/back dip, side curl up
            dip = -0.022 * (t ** 1.35) * (sa ** 2) + 0.016 * (t ** 1.6) * (ca ** 2) - 0.008 * t
            # Slight rolled brim lip at outer edge
            if k == 10:
                dip += 0.005
            row.append(at + tilt @ Vector((x, y, dip)))
        R.append(row)
    brim = rows_mesh(R, 'hat_brim', felt_mat, closed=True)
    thick(brim, 0.0045, lv=1, off=0.0)

    # Pinched crown rising cleanly from brim base
    RC = []
    for k in range(18):
        t = k / 17.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            # Gentle taper up to crown
            taper = 1.0 - 0.14 * t - 0.05 * (t ** 3)
            # Classic front pinch near top front (sa < 0)
            front_w = max(0.0, -sa) ** 1.8
            pinch = 1.0 - 0.16 * front_w * math.sin(t * math.pi) * (abs(ca) ** 0.7)
            rx = 0.099 * taper * pinch
            ry = 0.116 * taper
            z = -0.008 + 0.118 * t
            if k == 17:
                # Subtle center crease running front-to-back across top
                rx *= 0.04
                ry *= 0.04
                z -= 0.018
            elif k >= 14:
                # Center dent across crown top
                u = (k - 13) / 4.0
                z -= 0.018 * u * (1.0 - abs(ca) ** 1.5)
            row.append(at + tilt @ Vector((ca * rx, sa * ry, z)))
        RC.append(row)
    crown = rows_mesh(RC, 'hat_crown', felt_mat, closed=True)
    thick(crown, 0.004, lv=1, off=-1.0)

    # Leather hatband + side brass buckle
    RB = []
    for k in range(5):
        t = k / 4.0
        z = 0.004 + 0.025 * t
        s = 1.032 - 0.025 * t
        row = [at + tilt @ Vector((math.cos(math.tau * i / seg) * 0.100 * s,
                                   math.sin(math.tau * i / seg) * 0.117 * s, z)) for i in range(seg)]
        RB.append(row)
    band = rows_mesh(RB, 'hat_band', band_mat, closed=True)
    thick(band, 0.0028, lv=0, off=1.0)
    bp = at + tilt @ Vector((0.103, -0.028, 0.016))
    bn = (tilt @ Vector((0.95, -0.30, 0.0))).normalized()
    mini_buckle(bp, bn, tilt @ Vector((0, 0, 1)), 0.024, 0.026, MATS['brass'], 'hat_buckle')


def add_cavalry_hat(felt_mat, band_mat=None):
    """1890s Ashgate Surveyor / Cavalry hat with left brim pinned up + brass cockade."""
    hide('hood')
    band_mat = band_mat or MATS['espresso']
    at = Vector((0.0, 0.004, 1.770))
    tilt = Euler((0.04, -0.045, 0.0), 'XYZ').to_matrix()
    seg = 64

    R = []
    for k in range(12):
        t = k / 11.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            rx0, ry0 = 0.098, 0.115
            # Left side (+X, ca > 0) folds cleanly UP against the crown!
            pin_zone = max(0.0, ca) ** 2.2
            out_r = 0.118 * t
            lift = 0.095 * (t ** 1.15) * pin_zone
            pull_in = 0.058 * (t ** 1.2) * pin_zone
            x = ca * (rx0 + out_r - pull_in)
            y = sa * (ry0 + out_r * 1.02)
            dip = -0.020 * (t ** 1.3) * (sa ** 2) * (1.0 - pin_zone * 0.8) + lift - 0.006 * t
            row.append(at + tilt @ Vector((x, y, dip)))
        R.append(row)
    brim = rows_mesh(R, 'hat_brim', felt_mat, closed=True)
    thick(brim, 0.0045, lv=1, off=0.0)

    # Tall campaign crown with central crease
    RC = []
    for k in range(18):
        t = k / 17.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            taper = 1.0 - 0.17 * t
            rx = 0.099 * taper
            ry = 0.116 * taper
            z = -0.008 + 0.125 * t
            if k == 17:
                rx *= 0.04; ry *= 0.04; z -= 0.015
            elif k >= 14:
                z -= 0.015 * ((k - 13) / 4.0) * (1.0 - abs(ca) ** 1.4)
            row.append(at + tilt @ Vector((ca * rx, sa * ry, z)))
        RC.append(row)
    crown = rows_mesh(RC, 'hat_crown', felt_mat, closed=True)
    thick(crown, 0.004, lv=1, off=-1.0)

    # Braided hat cord
    cord_pts = [
        at + tilt @ Vector((math.cos(math.tau * i / 48) * 0.104,
                            math.sin(math.tau * i / 48) * 0.121,
                            0.010 + 0.002 * math.sin(i * 1.5)))
        for i in range(48)
    ]
    tube_along(cord_pts, 0.0045, 'hat_cord', MATS['brass'], seg=8, closed_loop=True)

    # Brass cockade pin on the upturned left brim!
    cp = at + tilt @ Vector((0.146, -0.010, 0.056))
    cn = (tilt @ Vector((0.92, -0.06, -0.35))).normalized()
    M_c = cn.to_track_quat('Z', 'Y').to_matrix()
    lathe([(.001, 0), (.024, 0), (.026, .005), (.018, .009), (.011, .012), (.001, .013)], cp, 'hat_cockade', MATS['brass'], M_c, seg=24)
    ball(cp + cn * 0.011, 0.007, MATS['copper'], (1, 1, 0.6), 'hat_cockade_gem')


def add_engineer_cap(cap_mat, visor_mat=None):
    """Authentic 1890s peaked machinist / engineer kepi cap with stitched visor & chin strap."""
    hide('hood')
    visor_mat = visor_mat or MATS['visor_gloss']
    at = Vector((0.0, 0.004, 1.758))
    tilt = Euler((0.03, 0.0, 0.0), 'XYZ').to_matrix()
    seg = 56

    RC = []
    for k in range(18):
        t = k / 17.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            bulge = 1.0 + 0.15 * math.sin(t * math.pi * 0.85) if t < 0.88 else 1.0 + 0.10 * (1 - t)
            fwd = -0.020 * (t ** 1.15)
            back_drop = 0.032 * max(0.0, sa) * ((1.0 - t) ** 1.5)
            rx = 0.100 * bulge
            ry = 0.118 * bulge
            z = -0.010 - back_drop + 0.104 * t
            if k == 17:
                rx *= 0.04; ry *= 0.04; z -= 0.004
            elif k >= 15:
                u = (k - 14) / 3.0
                rx *= (1.0 - 0.38 * u)
                ry *= (1.0 - 0.38 * u)
            row.append(at + tilt @ Vector((ca * rx, sa * ry + fwd, z)))
        RC.append(row)
    cap = rows_mesh(RC, 'cap_crown', cap_mat, closed=True)
    thick(cap, 0.004, lv=1, off=-1.0)

    RB = []
    for k in range(4):
        t = k / 3.0
        z = -0.008 + 0.028 * t
        RB.append([at + tilt @ Vector((math.cos(math.tau * i / seg) * 0.104,
                                       math.sin(math.tau * i / seg) * 0.122, z)) for i in range(seg)])
    band = rows_mesh(RB, 'cap_band', MATS['espresso'], closed=True)
    thick(band, 0.003, lv=0, off=1.0)

    # Bold curved stiffened front leather visor seated cleanly ABOVE the brass goggle rims
    RV = []
    nv = 30
    for k in range(8):
        t = k / 7.0
        row = []
        for i in range(nv):
            u = (i / (nv - 1)) * 2.0 - 1.0
            a = -math.pi * 0.5 + u * 1.16
            ca, sa = math.cos(a), math.sin(a)
            reach = 0.086 * t * (math.cos(u * 1.22) ** 0.72)
            x = ca * (0.102 + reach * 0.65)
            y = sa * (0.120 + reach)
            z = 0.002 - 0.014 * (t ** 1.15) - 0.006 * (u ** 2) * t
            row.append(at + tilt @ Vector((x, y, z)))
        RV.append(row)
    visor = rows_mesh(RV, 'cap_visor', visor_mat, closed=False)
    thick(visor, 0.0045, lv=1, off=-1.0)

    strap_pts = [
        at + tilt @ Vector((math.cos(-math.pi * 0.5 + u * 1.32) * 0.107,
                            math.sin(-math.pi * 0.5 + u * 1.32) * 0.126,
                            0.008 + 0.006 * (1.0 - u * u)))
        for u in np.linspace(-1.0, 1.0, 22)
    ]
    tube_along(strap_pts, 0.0055, 'cap_strap', MATS['saddle'], seg=8)
    for s in (-1, 1):
        ball(at + tilt @ Vector((s * 0.105, -0.028, 0.010)), 0.0078, MATS['brass'], (0.5, 1, 1), 'cap_button')
    ball(at + tilt @ Vector((0.0, -0.132, 0.048)), 0.018, MATS['brass'], (1.0, 0.28, 1.15), 'cap_badge')
    ball(at + tilt @ Vector((0.0, -0.136, 0.048)), 0.009, MATS['copper'], (1.0, 0.35, 1.0), 'cap_badge_core')


def add_foundry_cap(cap_mat, trim_mat=None):
    """Practical heavy 1890s stitched leather ear-flap winter/foundry cap."""
    hide('hood')
    trim_mat = trim_mat or MATS['chestnut']
    at = Vector((0.0, 0.004, 1.738))
    seg = 56
    RC = []
    for k in range(18):
        t = k / 17.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            ear = max(0.0, abs(ca) - 0.32) * 0.062 + max(0.0, sa) * 0.032
            phi = t * math.pi * 0.50
            r_x = 0.104 * math.cos(phi) + 0.003
            r_y = 0.120 * math.cos(phi) + 0.003
            z = (-0.014 - ear * ((1.0 - t) ** 1.4)) + 0.116 * math.sin(phi)
            row.append(at + Vector((ca * r_x, sa * r_y, z)))
        RC.append(row)
    cap = rows_mesh(RC, 'fcap_dome', cap_mat, closed=True)
    thick(cap, 0.0055, lv=1, off=1.0)

    # Flush stitched center leather seam rib hugging the crown tightly (zero floating gap)
    seam_pts = [
        at + Vector((0.0, -math.cos(phi) * 0.120, -0.004 + math.sin(phi) * 0.118))
        for phi in np.linspace(0.14, math.pi - 0.14, 24)
    ]
    tube_along(seam_pts, 0.0065, 'fcap_seam', trim_mat, seg=8)

    # Rolled stitched brow cuff across forehead above goggles
    cuff_pts = [
        at + Vector((math.cos(-math.pi * 0.5 + u * 1.18) * 0.109,
                     math.sin(-math.pi * 0.5 + u * 1.18) * 0.127,
                     0.014 + 0.008 * (1 - u * u)))
        for u in np.linspace(-1.0, 1.0, 22)
    ]
    tube_along(cuff_pts, 0.013, 'fcap_brow', trim_mat, seg=10)


def add_brigade_helmet():
    """Authentic 1890s polished-brass Fire Brigade combed helmet with rear leather ember neck-curtain."""
    hide('hood')
    at = Vector((0.0, 0.004, 1.766))
    prof = [
        (.148, -.026), (.164, -.032), (.166, -.026), (.142, -.010), (.120, .002)
    ] + [(.120 * max(0.0, math.cos(a / 12 * 1.5708)) ** 0.82 + 0.001, 0.114 * math.sin(a / 12 * 1.5708)) for a in range(1, 13)]
    lathe(prof, at, 'bhelm_shell', MATS['brass'], sq=(0.88, 1.10), seg=56)
    # Sculpted raised brass comb running front-to-back along crown
    R = []
    for k in range(26):
        a = -0.32 + k / 25.0 * 2.88
        c = at + Vector((0.0, -math.cos(a) * 0.136, math.sin(a) * 0.114))
        n = Vector((0.0, -math.cos(a), math.sin(a)))
        hgt = 0.010 + 0.036 * math.sin(max(0.0, min(1.0, k / 25.0)) * math.pi)
        R.append([c + Vector((-0.009, 0, 0)), c + n * hgt * 0.72 + Vector((-0.006, 0, 0)), c + n * hgt,
                  c + n * hgt * 0.72 + Vector((0.006, 0, 0)), c + Vector((0.009, 0, 0))])
    rows_mesh(R, 'bhelm_comb', MATS['bronze'], closed=False)
    # Front Maltese/Firebird shield emblem + leather rear neck-curtain flap
    ball(at + Vector((0.0, -0.142, 0.044)), 0.030, MATS['bronze'], (1.0, 0.28, 1.25), 'bhelm_badge')
    ball(at + Vector((0.0, -0.149, 0.044)), 0.014, MATS['copper'], (1.0, 0.38, 1.15), 'bhelm_core')
    RF = []
    for k in range(8):
        t = k / 7.0
        row = []
        for i in range(26):
            u = (i / 25.0) * 2.0 - 1.0
            a = math.pi * 0.5 + u * 1.35  # wraps cleanly around rear (+Y) from ear to ear
            r = 0.125 + 0.025 * t
            z = -0.024 - 0.105 * t
            row.append(at + Vector((math.cos(a) * r * 0.92, math.sin(a) * r * 1.05, z)))
        RF.append(row)
    flap = rows_mesh(RF, 'bhelm_flap', MATS['espresso'], closed=False)
    thick(flap, 0.0045, lv=1, off=1.0)


def add_top_hat(hat_mat, band_mat=None):
    """Authentic 1890s coachman / lamplighter tall stovepipe top hat with leather band & brass match-case."""
    hide('hood')
    band_mat = band_mat or MATS['saddle']
    at = Vector((0.0, 0.004, 1.766))
    tilt = Euler((0.035, 0.0, 0.0), 'XYZ').to_matrix()
    seg = 56
    # Curled narrow coachman brim (curls up neatly on sides)
    RB = []
    for k in range(10):
        t = k / 9.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            x = ca * (0.098 + 0.068 * t)
            y = sa * (0.114 + 0.072 * t)
            curl = 0.022 * (t ** 1.8) * (ca ** 2) - 0.010 * (t ** 1.3) * (sa ** 2)
            row.append(at + tilt @ Vector((x, y, curl)))
        RB.append(row)
    brim = rows_mesh(RB, 'that_brim', hat_mat, closed=True)
    thick(brim, 0.0042, lv=1, off=0.0)
    # Tall slightly bell-flared stovepipe crown (16.5 cm tall)
    RC = []
    for k in range(18):
        t = k / 17.0
        s = 1.0 - 0.04 * math.sin(t * math.pi) + 0.09 * (t ** 1.7)
        rx, ry = 0.098 * s, 0.114 * s
        z = -0.006 + 0.165 * t
        if k == 17:
            rx *= 0.04; ry *= 0.04
        RC.append([at + tilt @ Vector((math.cos(math.tau * i / seg) * rx, math.sin(math.tau * i / seg) * ry, z)) for i in range(seg)])
    crown = rows_mesh(RC, 'that_crown', hat_mat, closed=True)
    thick(crown, 0.004, lv=1, off=-1.0)
    # Stitched leather hatband + brass buckle + tucked brass match-tube on left side
    RBD = [[at + tilt @ Vector((math.cos(math.tau * i / seg) * 0.102, math.sin(math.tau * i / seg) * 0.118, 0.006 + 0.028 * (k / 3.0))) for i in range(seg)] for k in range(4)]
    thick(rows_mesh(RBD, 'that_band', band_mat, closed=True), 0.0028, lv=0, off=1.0)
    bp = at + tilt @ Vector((0.0, -0.120, 0.020))
    mini_buckle(bp, tilt @ Vector((0, -1, 0)), tilt @ Vector((0, 0, 1)), 0.032, 0.030, MATS['brass'], 'that_buckle')
    lathe([(.001, -.026), (.008, -.025), (.008, .026), (.010, .028), (.010, .038), (.001, .038)],
          at + tilt @ Vector((0.106, -0.018, 0.034)), 'that_match', MATS['brass'], tilt @ Euler((0.28, 0.12, 0), 'XYZ').to_matrix(), seg=16)


def add_bowler_hat(hat_mat, band_mat=None):
    """Authentic 1890s rounded derby / apothecary bowler hat with copper-buckled hatband."""
    hide('hood')
    band_mat = band_mat or MATS['copper']
    at = Vector((0.0, 0.004, 1.762))
    tilt = Euler((0.04, 0.0, 0.0), 'XYZ').to_matrix()
    seg = 56
    RB = []
    for k in range(10):
        t = k / 9.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            x = ca * (0.098 + 0.056 * t)
            y = sa * (0.114 + 0.060 * t)
            curl = 0.024 * (t ** 1.9) * (0.4 + 0.6 * ca * ca) - 0.006 * t
            row.append(at + tilt @ Vector((x, y, curl)))
        RB.append(row)
    thick(rows_mesh(RB, 'bhat_brim', hat_mat, closed=True), 0.0045, lv=1, off=0.0)
    RC = []
    for k in range(18):
        phi = (k / 17.0) * math.pi * 0.5
        rx = 0.100 * math.cos(phi) + 0.002
        ry = 0.116 * math.cos(phi) + 0.002
        z = -0.006 + 0.118 * math.sin(phi)
        RC.append([at + tilt @ Vector((math.cos(math.tau * i / seg) * rx, math.sin(math.tau * i / seg) * ry, z)) for i in range(seg)])
    thick(rows_mesh(RC, 'bhat_crown', hat_mat, closed=True), 0.004, lv=1, off=-1.0)
    RBD = [[at + tilt @ Vector((math.cos(math.tau * i / seg) * 0.103, math.sin(math.tau * i / seg) * 0.119, 0.004 + 0.022 * (k / 3.0))) for i in range(seg)] for k in range(4)]
    thick(rows_mesh(RBD, 'bhat_band', band_mat, closed=True), 0.0025, lv=0, off=1.0)


def add_aviator_cap(cap_mat, trim_mat=None):
    """Nix Hero #1: Sleek 1890s stitched-leather aviator cap with ear-flaps & swept gold Firebird wing crest."""
    hide('hood')
    trim_mat = trim_mat or MATS['saddle']
    at = Vector((0.0, 0.004, 1.742))
    seg = 56
    RC = []
    for k in range(18):
        t = k / 17.0
        phi = t * math.pi * 0.50
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            ear = max(0.0, abs(ca) - 0.30) * 0.072 + max(0.0, sa) * 0.036
            rx = 0.103 * math.cos(phi) + 0.003
            ry = 0.119 * math.cos(phi) + 0.003
            z = (-0.014 - ear * ((1.0 - t) ** 1.35)) + 0.115 * math.sin(phi)
            row.append(at + Vector((ca * rx, sa * ry, z)))
        RC.append(row)
    thick(rows_mesh(RC, 'acap_dome', cap_mat, closed=True), 0.005, lv=1, off=1.0)
    # Swept gold-brass Firebird wing pin centered on the brow
    for s in (-1, 1):
        for w_i in range(3):
            p0 = at + Vector((s * 0.012, -0.125, 0.034 - w_i * 0.007))
            p1 = at + Vector((s * (0.048 - w_i * 0.007), -0.118 + w_i * 0.004, 0.048 - w_i * 0.009))
            p2 = at + Vector((s * (0.082 - w_i * 0.014), -0.095 + w_i * 0.006, 0.064 - w_i * 0.011))
            tube_along([p0, p1, p2], [0.0055, 0.0045, 0.0018], f'acap_wing_{s}_{w_i}', MATS['brass'], seg=8)
    ball(at + Vector((0.0, -0.127, 0.032)), 0.011, MATS['copper'], (0.9, 0.45, 1.25), 'acap_gem')


# ==============================================================================
# Distinct 1890s Face Coverings & Eyewear (Not Always Towel + Round Goggles!)
# ==============================================================================
def _clear_default_face_gear():
    """Hides the default wound-towel wrap and bulky round brass goggle assembly."""
    hide('wrap', 'rim', 'glass', 'cup', 'bridge', 'gstrap')
    wear(MATS['head_shadow'], 'head')


def add_bandana_and_spectacles(bandana_mat):
    """Foreman: Crisp V-draped folded 1890s outlaw bandana + thin brass wire-rim smoked spectacles."""
    _clear_default_face_gear()
    HT = bvh('head')
    # Sculpted triangular folded bandana draping from nose bridge down to a crisp V-point over collarbone
    R = []
    nz, nx = 22, 42
    for k in range(nz):
        t = k / (nz - 1)
        row = []
        for i in range(nx):
            u = (i / (nx - 1)) * 2.0 - 1.0  # -1 (right ear/back) .. 0 (nose/front) .. +1 (left ear/back)
            a = u * 2.35  # wraps cleanly around face and ties behind neck
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            fr = max(0.0, math.cos(a))
            # Top edge curves gently up over nose bridge; bottom edge drops into a dramatic V-point in front!
            z_top = 1.682 + 0.016 * (fr ** 2.2) - 0.025 * (1.0 - fr)
            z_bot = 1.568 - 0.088 * (fr ** 1.65)
            z = z_top * (1.0 - t) + z_bot * t
            c = Vector((0.0, -0.004, z))
            hit = HT.ray_cast(c + d * 0.55, -d)
            r_base = (hit[0] - c).length if hit[0] else 0.092
            # Natural loose triangular drape outward at the lower front point + crisp cloth fold creases
            drape = 0.014 + 0.032 * (t ** 1.25) * (fr ** 1.3)
            crease = 0.0038 * math.sin(t * 14.0 + fr * 2.4) * (0.4 + 0.6 * fr)
            row.append(c + d * (r_base + drape + crease))
        R.append(row)
    band = rows_mesh(R, 'face_bandana', bandana_mat, closed=False)
    thick(band, 0.0038, lv=1, off=1.0)

    # Neck gaiter liner behind bandana so neck never shows bare gap from back
    RN = []
    for k in range(10):
        t = k / 9.0
        z = 1.525 + 0.125 * t
        RN.append([Vector((math.sin(math.tau * i / 36) * (0.084 - 0.008 * t),
                           0.005 - math.cos(math.tau * i / 36) * (0.090 - 0.006 * t), z)) for i in range(36)])
    liner = rows_mesh(RN, 'face_liner', MATS['head_shadow'], closed=True)
    thick(liner, 0.003, lv=0, off=1.0)

    # Delicate thin brass wire-rim 1890s smoked spectacles seated cleanly in front of brow & nose
    for s in (-1, 1):
        c = Vector((s * 0.036, -0.142, 1.714))
        nrm = Vector((s * 0.14, -1.0, 0.02)).normalized()
        M = nrm.to_track_quat('Z', 'Y').to_matrix()
        ring_pts = [c + M @ Vector((math.cos(math.tau * i / 32) * 0.025, math.sin(math.tau * i / 32) * 0.022, 0.0)) for i in range(32)]
        tube_along(ring_pts, 0.0028, f'spec_rim_{s}', MATS['brass'], seg=8, closed_loop=True)
        ball(c - nrm * 0.001, 0.023, MATS['vis_smoked'], (1.0, 0.88, 0.14), f'spec_lens_{s}', M.to_4x4())
        arm = [
            c + M @ Vector((s * 0.025, 0.002, 0.0)),
            Vector((s * 0.078, -0.118, 1.716)),
            Vector((s * 0.098, -0.045, 1.718)),
            Vector((s * 0.096, 0.020, 1.706)),
        ]
        tube_along(arm, 0.0024, f'spec_arm_{s}', MATS['brass'], seg=6)
    br = [Vector((u * 0.013, -0.145 - 0.004 * (1 - u * u), 1.719 + 0.006 * (1 - u * u))) for u in np.linspace(-1, 1, 9)]
    tube_along(br, 0.0026, 'spec_bridge', MATS['brass'], seg=6)


def add_leather_respirator_and_arc_shield(leather_mat):
    """Sapper: Practical 1890s stitched-leather smoke respirator mask + curved rectangular brass arc-shield."""
    _clear_default_face_gear()
    HT = bvh('head')
    # Clean dark wool neck gaiter under the respirator
    RN = []
    for k in range(12):
        t = k / 11.0
        z = 1.525 + 0.155 * t
        RN.append([Vector((math.sin(math.tau * i / 40) * (0.088 - 0.008 * t),
                           0.004 - math.cos(math.tau * i / 40) * (0.095 - 0.006 * t), z)) for i in range(40)])
    liner = rows_mesh(RN, 'face_gaiter', MATS['scarf_charcoal'], closed=True)
    thick(liner, 0.0035, lv=1, off=1.0)

    # Contoured stitched-leather half-face smoke respirator cup covering nose bridge cleanly under chin
    RM = []
    for k in range(16):
        t = k / 15.0
        z = 1.696 - 0.124 * t
        row = []
        for i in range(28):
            u = (i / 27.0) * 2.0 - 1.0
            a = u * 1.18
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            fr = max(0.0, math.cos(a))
            c = Vector((0.0, -0.004, z))
            hit = HT.ray_cast(c + d * 0.5, -d)
            r = (hit[0] - c).length if hit[0] else 0.095
            cup = 0.040 * (fr ** 2.0) * math.sin(t * math.pi)
            row.append(c + d * (r + 0.012 + cup))
        RM.append(row)
    mask = rows_mesh(RM, 'resp_cup', leather_mat, closed=False)
    thick(mask, 0.0045, lv=1, off=1.0)

    # Spun-brass circular filter canister mounted PROUD on front of leather respirator + twin cheek valves
    fp = Vector((0.0, -0.172, 1.640))
    fn = Vector((0.0, -1.0, -0.20)).normalized()
    MF = fn.to_track_quat('Z', 'Y').to_matrix()
    lathe([
        (.001, -.018), (.028, -.015), (.033, -.005), (.033, .018),
        (.036, .021), (.036, .028), (.026, .029), (.026, .022), (.001, .022)
    ], fp, 'resp_filter', MATS['brass'], MF, seg=32)
    lathe([(.001, .023), (.025, .023), (.025, .026), (.001, .026)], fp, 'resp_mesh', MATS['iron'], MF, seg=24)
    # Concentric brass grille rings inside filter intake
    for gr in (0.010, 0.018):
        gpts = [fp + MF @ Vector((math.cos(math.tau * i / 24) * gr, math.sin(math.tau * i / 24) * gr, 0.027)) for i in range(24)]
        tube_along(gpts, 0.0018, f'resp_gr_{gr}', MATS['brass'], seg=6, closed_loop=True)
    for sx in (-1, 1):
        ball(fp + Vector((sx * 0.048, 0.024, 0.008)), 0.010, MATS['copper'], (0.85, 0.55, 0.85), f'resp_valve_{sx}')
        st = [
            fp + Vector((sx * 0.046, 0.022, 0.012)),
            Vector((sx * 0.092, -0.075, 1.660)),
            Vector((sx * 0.100, 0.010, 1.668)),
            Vector((sx * 0.068, 0.092, 1.665)),
            Vector((0.0, 0.114, 1.665)),
        ]
        tube_along(st, 0.0068, f'resp_strap_{sx}', MATS['espresso'], seg=8)

    # Wide curved rectangular brass-framed welder's / arc eye-shield seated cleanly in front of brow
    RV = []
    nv = 32
    for k in range(7):
        t = k / 6.0
        z = 1.734 - 0.040 * t
        row = []
        for i in range(nv):
            u = (i / (nv - 1)) * 2.0 - 1.0
            a = u * 0.84
            x = math.sin(a) * 0.122
            y = -0.040 - math.cos(a) * 0.116
            row.append(Vector((x, y, z)))
        RV.append(row)
    lens = rows_mesh(RV, 'arc_lens', MATS['green_lens'], closed=False)
    thick(lens, 0.0038, lv=1, off=1.0)
    top_bar = [Vector((math.sin(u * 0.86) * 0.124, -0.040 - math.cos(u * 0.86) * 0.118, 1.736)) for u in np.linspace(-1, 1, 24)]
    bot_bar = [Vector((math.sin(u * 0.86) * 0.124, -0.040 - math.cos(u * 0.86) * 0.118, 1.692)) for u in np.linspace(-1, 1, 24)]
    tube_along(top_bar, 0.0050, 'arc_frame_top', MATS['brass'], seg=8)
    tube_along(bot_bar, 0.0050, 'arc_frame_bot', MATS['brass'], seg=8)
    for sx in (-1, 1):
        ax = sx * 0.86
        p_t = Vector((math.sin(ax) * 0.124, -0.040 - math.cos(ax) * 0.118, 1.736))
        p_b = Vector((math.sin(ax) * 0.124, -0.040 - math.cos(ax) * 0.118, 1.692))
        tube_along([p_t, p_b], 0.0054, f'arc_side_{sx}', MATS['brass'], seg=8)
        s_pts = [
            Vector((math.sin(ax) * 0.122, -0.040 - math.cos(ax) * 0.114, 1.714)),
            Vector((sx * 0.106, -0.010, 1.714)),
            Vector((sx * 0.072, 0.095, 1.714)),
            Vector((0.0, 0.118, 1.714)),
        ]
        tube_along(s_pts, 0.0075, f'arc_strap_{sx}', MATS['saddle'], seg=8)


def add_storm_collar_and_monocular(collar_mat, scarf_mat):
    """Surveyor: Tailored upturned cavalry storm-collar with split front lapels, cream wool muffler, and asymmetric brass monocular."""
    _clear_default_face_gear()
    HT = bvh('head')
    # Fitted cream woven wool neck-and-chin muffler wrapping naturally around jaw & neck
    RM = []
    for k in range(16):
        t = k / 15.0
        z = 1.545 + 0.140 * t
        row = []
        for i in range(48):
            a = math.tau * i / 48
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            c = Vector((0.0, -0.004, z))
            hit = HT.ray_cast(c + d * 0.5, -d)
            r = (hit[0] - c).length if hit[0] else 0.092
            # Natural woven scarf folds
            pleat = 0.0045 * math.sin(t * 16.0 + a * 1.5)
            row.append(c + d * (r + 0.011 + pleat))
        RM.append(row)
    muff = rows_mesh(RM, 'surv_muffler', scarf_mat, closed=True)
    thick(muff, 0.0042, lv=1, off=1.0)

    # Tailored split-front upturned olive leather storm-collar framing the cream muffler (NOT a stiff bucket!)
    RC = []
    nu = 44
    for k in range(14):
        t = k / 13.0
        row = []
        for i in range(nu):
            # Open split at front center (a from 0.28 rad around back to 2*pi - 0.28 rad)
            u = i / (nu - 1)
            a = 0.28 + u * (math.tau - 0.56)
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            # Collar slopes gracefully lower toward the open V-notch at front chin, taller at ears & nape
            edge_w = min(u, 1.0 - u)
            front_taper = min(1.0, edge_w / 0.16)
            z = 1.535 + (0.095 + 0.048 * front_taper) * t
            c = Vector((0.0, -0.004, z))
            hit = HT.ray_cast(c + d * 0.5, -d)
            r = (hit[0] - c).length if hit[0] else 0.095
            # Gentle tailored flare at top rim of collar
            flare = 0.016 + 0.014 * (t ** 1.4) + 0.010 * (1.0 - front_taper) * t
            row.append(c + d * (r + flare))
        RC.append(row)
    col = rows_mesh(RC, 'surv_collar', collar_mat, closed=False)
    thick(col, 0.0055, lv=1, off=1.0)

    # Angled stitched leather throat-latch strap & brass button bridging the split lapels cleanly
    latch = [Vector((math.sin(u * 0.36) * 0.125, -0.004 - math.cos(u * 0.36) * 0.132, 1.595 + u * 0.010)) for u in np.linspace(-1, 1, 12)]
    tube_along(latch, 0.0082, 'surv_latch', MATS['saddle'], seg=8)
    for sx, dz in ((-1, -0.008), (1, 0.008)):
        ball(Vector((sx * 0.044, -0.132, 1.595 + dz)), 0.0068, MATS['brass'], (1, 0.5, 1), f'surv_cbtn_{sx}')

    # Asymmetric marksman eyewear: slim stitched leather brow-strap + brass telescoping monocular on right eye (-X)
    strap_pts = [Vector((math.sin(math.tau * i / 48) * 0.105, -0.006 - math.cos(math.tau * i / 48) * 0.124, 1.716)) for i in range(48)]
    tube_along(strap_pts, 0.0085, 'surv_eyestrap', MATS['espresso'], seg=8, closed_loop=True)
    c = Vector((-0.039, -0.128, 1.714))
    nrm = Vector((-0.14, -1.0, 0.01)).normalized()
    M = nrm.to_track_quat('Z', 'Y').to_matrix()
    lathe([
        (.026, -.004), (.030, .000), (.030, .016), (.025, .018), (.025, .038),
        (.021, .040), (.021, .062), (.024, .065), (.024, .072), (.018, .072), (.017, .060)
    ], c, 'optic_mono', MATS['brass'], M, seg=32)
    lathe([(.027, .022), (.029, .024), (.029, .033), (.027, .035)], c, 'optic_ring', MATS['copper'], M, seg=32)
    ball(c + nrm * 0.068, 0.017, MATS['green_lens'], (1, 1, 0.28), 'optic_mono_lens', M.to_4x4())
    cl = Vector((0.039, -0.130, 1.714))
    nl = Vector((0.18, -1.0, 0.01)).normalized()
    ML = nl.to_track_quat('Z', 'Y').to_matrix()
    lathe([(.001, -.002), (.024, -.002), (.025, .004), (.021, .007), (.001, .007)], cl, 'optic_patch', MATS['saddle'], ML, seg=24)
    ball(cl + nl * 0.008, 0.0055, MATS['brass'], (1, 1, 0.5), 'optic_patch_riv')


def add_foundry_jawguard_and_brow_visor(leather_mat, trim_mat):
    """Heavy Giant: Riveted V-shaped stitched-leather foundry jaw-guard + dark iron/leather brow slit-visor."""
    _clear_default_face_gear()
    HT = bvh('head')
    # Dark wool neck-warmer behind the leather jaw-guard
    RN = []
    for k in range(10):
        t = k / 9.0
        z = 1.525 + 0.135 * t
        RN.append([Vector((math.sin(math.tau * i / 36) * (0.092 - 0.006 * t),
                           0.004 - math.cos(math.tau * i / 36) * (0.098 - 0.005 * t), z)) for i in range(36)])
    liner = rows_mesh(RN, 'giant_liner', MATS['scarf_crimson'], closed=True)
    thick(liner, 0.004, lv=1, off=1.0)

    # Heavy V-shaped stitched oiled-leather foundry jaw-mask strapped cleanly around lower face
    RJ = []
    for k in range(16):
        t = k / 15.0
        row = []
        for i in range(34):
            u = (i / 33.0) * 2.0 - 1.0
            a = u * 1.48
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            fr = max(0.0, math.cos(a))
            # Sharp proud nose ridge at top center, deep V-shield point over chin/throat
            z_top = 1.688 + 0.016 * (fr ** 2.6) - 0.018 * (1.0 - fr)
            z_bot = 1.595 - 0.055 * (fr ** 1.8)
            z = z_top * (1.0 - t) + z_bot * t
            c = Vector((0.0, -0.004, z))
            hit = HT.ray_cast(c + d * 0.5, -d)
            r = (hit[0] - c).length if hit[0] else 0.098
            # Crisp central leather keel down nose & chin
            keel = 0.022 * (fr ** 3.0) * (0.4 + 0.6 * math.sin(t * math.pi))
            row.append(c + d * (r + 0.014 + keel))
        RJ.append(row)
    jaw = rows_mesh(RJ, 'giant_jawguard', leather_mat, closed=False)
    thick(jaw, 0.006, lv=1, off=1.0)

    # Vertical brass breather grille slots & brass rivets proud on front of leather jaw-guard
    for sx in (-0.017, 0.0, 0.017):
        box_mesh('giant_vent', (0.0065, 0.018, 0.038), Vector((sx, -0.160 + abs(sx) * 0.45, 1.634)), MATS['brass'], bev=0.0018)
    for u in (-0.75, -0.35, 0.35, 0.75):
        a = u * 1.35
        ball(Vector((math.sin(a) * 0.122, -0.008 - math.cos(a) * 0.140, 1.678)), 0.0056, MATS['brass'], (1, 1, 1), 'giant_jriv')

    # Slim forged-iron & leather foundry brow-visor with dark smoked eye-slit (distinct from round goggles!)
    RV = []
    for k in range(8):
        t = k / 7.0
        z = 1.740 - 0.044 * t
        row = []
        for i in range(30):
            u = (i / 29.0) * 2.0 - 1.0
            a = u * 1.05
            # Slight downward brow peak over nose
            peak = -0.008 * (max(0.0, math.cos(a)) ** 2.2) * (1.0 - t)
            x = math.sin(a) * (0.118 + 0.008 * (1.0 - t))
            y = -0.012 - math.cos(a) * (0.122 + 0.010 * (1.0 - t))
            row.append(Vector((x, y, z + peak)))
        RV.append(row)
    visor = rows_mesh(RV, 'giant_visor', MATS['iron'], closed=False)
    thick(visor, 0.005, lv=1, off=1.0)
    # Dark smoked optical slit strip set cleanly behind the brow visor
    RS = []
    for k in range(4):
        z = 1.724 - 0.018 * (k / 3.0)
        RS.append([Vector((math.sin(u * 0.90) * 0.123, -0.012 - math.cos(u * 0.90) * 0.128, z)) for u in np.linspace(-1, 1, 24)])
    slit = rows_mesh(RS, 'giant_slit', MATS['vis_smoked'], closed=False)
    thick(slit, 0.0025, lv=0, off=1.0)
    # Brass brow trim rivets
    for u in (-0.8, -0.4, 0.0, 0.4, 0.8):
        a = u * 0.95
        ball(Vector((math.sin(a) * 0.126, -0.012 - math.cos(a) * 0.132, 1.734)), 0.0055, MATS['brass'], (1, 1, 1), 'giant_vriv')


def add_brigade_curtain_and_amber_goggles():
    """Brigade Captain: Stitched dark-leather fire chin-curtain + amber-tinted brass brigade smoke goggles."""
    _clear_default_face_gear()
    HT = bvh('head')
    # Dark stitched leather chin-and-neck ember curtain buckled neatly around lower jaw
    RC = []
    for k in range(16):
        t = k / 15.0
        row = []
        for i in range(44):
            u = i / 43.0
            a = -2.2 + u * 4.4
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            fr = max(0.0, math.cos(a))
            z = 1.678 - 0.135 * t - 0.012 * fr * t
            c = Vector((0.0, -0.004, z))
            hit = HT.ray_cast(c + d * 0.5, -d)
            r = (hit[0] - c).length if hit[0] else 0.095
            row.append(c + d * (r + 0.016 + 0.012 * (t ** 1.3)))
        RC.append(row)
    thick(rows_mesh(RC, 'bface_curtain', MATS['espresso'], closed=False), 0.0048, lv=1, off=1.0)
    # Amber-lensed brass brigade smoke goggles with oval leather brow cushion
    for s in (-1, 1):
        c = Vector((s * 0.039, -0.140, 1.714))
        nrm = Vector((s * 0.18, -1.0, 0.02)).normalized()
        M = nrm.to_track_quat('Z', 'Y').to_matrix()
        lathe([(.026, -.016), (.030, -.012), (.031, .008), (.034, .010), (.034, .016), (.027, .017), (.026, .008)],
              c, f'bgog_rim_{s}', MATS['brass'], M, sq=(1.15, 0.92), seg=28)
        ball(c + nrm * 0.008, 0.026, MATS['amber_vial'], (1.12, 0.90, 0.25), f'bgog_lens_{s}', M.to_4x4())
    tube_along([Vector((-0.014, -0.144, 1.716)), Vector((0.0, -0.147, 1.719)), Vector((0.014, -0.144, 1.716))], 0.004, 'bgog_br', MATS['brass'], seg=8)


def add_coachman_bib_and_pincenez(bib_mat):
    """Lamplighter: High buttoned coachman's wool storm-bib + delicate brass pince-nez spectacles (no ear arms!)."""
    _clear_default_face_gear()
    HT = bvh('head')
    # Structured high-buttoned wool storm-bib rising cleanly to lower nose
    RB = []
    for k in range(16):
        t = k / 15.0
        z = 1.676 - 0.150 * t
        row = []
        for i in range(48):
            a = math.tau * i / 48
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            c = Vector((0.0, -0.004, z))
            hit = HT.ray_cast(c + d * 0.5, -d)
            r = (hit[0] - c).length if hit[0] else 0.095
            row.append(c + d * (r + 0.015 + 0.016 * (t ** 1.4)))
        RB.append(row)
    thick(rows_mesh(RB, 'lface_bib', bib_mat, closed=True), 0.005, lv=1, off=1.0)
    # 3 tiny brass side-buttons running down the right cheek seam of the storm-bib
    for zb in (1.650, 1.612, 1.574):
        ball(Vector((-0.072, -0.118, zb)), 0.0062, MATS['brass'], (0.7, 0.6, 1.0), 'lface_btn')
    # Classic 1890s brass pince-nez spectacles perched on the nose (no ear arms — plus tiny brass drop-chain on right side!)
    for s in (-1, 1):
        c = Vector((s * 0.032, -0.144, 1.713))
        nrm = Vector((s * 0.12, -1.0, 0.02)).normalized()
        M = nrm.to_track_quat('Z', 'Y').to_matrix()
        pts = [c + M @ Vector((math.cos(math.tau * i / 32) * 0.023, math.sin(math.tau * i / 32) * 0.018, 0.0)) for i in range(32)]
        tube_along(pts, 0.0024, f'pnez_rim_{s}', MATS['brass'], seg=8, closed_loop=True)
        ball(c - nrm * 0.001, 0.021, MATS['vis_smoked'], (1.0, 0.78, 0.14), f'pnez_lens_{s}', M.to_4x4())
    # High spring-arch bridge + delicate brass chain looping down into the collar
    br = [Vector((u * 0.010, -0.146 - 0.004 * (1 - u * u), 1.716 + 0.010 * (1 - u * u))) for u in np.linspace(-1, 1, 9)]
    tube_along(br, 0.0022, 'pnez_arch', MATS['brass'], seg=6)
    chain = [Vector((-0.056 - 0.018 * math.sin(t * math.pi), -0.136 + 0.012 * t, 1.712 - 0.135 * t)) for t in np.linspace(0, 1, 16)]
    tube_along(chain, 0.0018, 'pnez_chain', MATS['brass'], seg=6)


def add_twin_filter_gas_mask(leather_mat):
    """Aether Chemist: Twin-canister 1890s stitched-leather apothecary gas-mask + angled hexagonal amber lenses."""
    _clear_default_face_gear()
    HT = bvh('head')
    # Dark neck gaiter
    RN = [[Vector((math.sin(math.tau * i / 36) * 0.088, 0.002 - math.cos(math.tau * i / 36) * 0.094, 1.525 + 0.155 * (k / 11.0))) for i in range(36)] for k in range(12)]
    thick(rows_mesh(RN, 'cface_gaiter', MATS['scarf_charcoal'], closed=True), 0.0035, lv=1, off=1.0)
    # Contoured leather face-mask covering nose, cheeks & chin
    RM = []
    for k in range(16):
        t = k / 15.0
        z = 1.702 - 0.128 * t
        row = []
        for i in range(30):
            u = (i / 29.0) * 2.0 - 1.0
            a = u * 1.25
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            fr = max(0.0, math.cos(a))
            c = Vector((0.0, -0.004, z))
            hit = HT.ray_cast(c + d * 0.5, -d)
            r = (hit[0] - c).length if hit[0] else 0.095
            row.append(c + d * (r + 0.014 + 0.022 * (fr ** 1.8) * math.sin(t * math.pi)))
        RM.append(row)
    thick(rows_mesh(RM, 'cmask_cup', leather_mat, closed=False), 0.0045, lv=1, off=1.0)
    # Twin angled brass-and-copper side filter drums on left & right cheeks (completely distinct from Sapper!)
    for s in (-1, 1):
        p = Vector((s * 0.068, -0.145, 1.634))
        n = Vector((s * 0.65, -0.74, -0.18)).normalized()
        M = n.to_track_quat('Z', 'Y').to_matrix()
        lathe([(.001, -.016), (.024, -.014), (.027, -.004), (.027, .022), (.030, .024), (.030, .030), (.022, .031), (.001, .026)],
              p, f'cmask_can_{s}', MATS['copper'], M, seg=24)
        lathe([(.026, .004), (.029, .006), (.029, .016), (.026, .018)], p, f'cmask_ring_{s}', MATS['brass'], M, seg=24)
        # Angled hexagonal brass viewing goggles with amber lenses
        ce = Vector((s * 0.039, -0.144, 1.716))
        ne = Vector((s * 0.16, -1.0, 0.02)).normalized()
        ME = ne.to_track_quat('Z', 'Y').to_matrix()
        lathe([(.024, -.010), (.028, -.006), (.028, .012), (.031, .014), (.031, .018), (.023, .018), (.022, .010)],
              ce, f'cmask_eye_{s}', MATS['brass'], ME, seg=6)
        ball(ce + ne * 0.008, 0.022, MATS['amber_vial'], (1.0, 1.0, 0.22), f'cmask_lens_{s}', ME.to_4x4())


def add_aviator_scarf_and_teardrops(scarf_mat):
    """Nix Hero #1: Loose draped ivory-gold aviator silk neck-scarf + gold-framed teardrop smoked aviator goggles."""
    _clear_default_face_gear()
    HT = bvh('head')
    # Flowing draped aviator silk scarf coiled comfortably around neck with trailing end over left collarbone
    RS = []
    for k in range(14):
        t = k / 13.0
        z = 1.662 - 0.132 * t
        row = []
        for i in range(44):
            a = math.tau * i / 44
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            c = Vector((0.0, -0.004, z))
            hit = HT.ray_cast(c + d * 0.5, -d)
            r = (hit[0] - c).length if hit[0] else 0.092
            wave = 0.008 * math.sin(a * 2.0 + t * 8.0) + 0.012 * (t ** 1.4)
            row.append(c + d * (r + 0.015 + wave))
        RS.append(row)
    thick(rows_mesh(RS, 'av_scarf', scarf_mat, closed=True), 0.0045, lv=1, off=1.0)
    # Flowing scarf tail tucked cleanly over left shoulder/chest
    tail_R = []
    for k in range(12):
        t = k / 11.0
        c = Vector((0.055 + 0.025 * math.sin(t * 2.2), -0.145 - 0.022 * t, 1.545 - 0.215 * t))
        w = 0.042 * (1.0 - 0.18 * t)
        tail_R.append([c + Vector((-w, 0.004, 0)), c + Vector((0, -0.006, 0)), c + Vector((w, 0.004, 0))])
    thick(rows_mesh(tail_R, 'av_tail', scarf_mat, closed=False), 0.004, lv=1, off=1.0)
    # Sleek gold-framed teardrop aviator goggles (distinct heroic angled silhouette!)
    for s in (-1, 1):
        c = Vector((s * 0.038, -0.142, 1.714))
        nrm = Vector((s * 0.18, -1.0, 0.02)).normalized()
        M = nrm.to_track_quat('Z', 'Y').to_matrix()
        pts = []
        for i in range(36):
            a = math.tau * i / 36
            # Teardrop shape: slightly fuller on outer lower cheek, tapered near nose bridge
            x = math.cos(a) * 0.028
            y = math.sin(a) * (0.022 + 0.007 * max(0.0, -math.sin(a))) - 0.005 * s * math.cos(a) * max(0.0, -math.sin(a))
            pts.append(c + M @ Vector((x, y, 0.0)))
        tube_along(pts, 0.0038, f'av_rim_{s}', MATS['brass'], seg=8, closed_loop=True)
        ball(c - nrm * 0.002, 0.024, MATS['vis_smoked'], (1.12, 0.90, 0.18), f'av_lens_{s}', M.to_4x4())
    tube_along([Vector((-0.012, -0.145, 1.718)), Vector((0.0, -0.148, 1.720)), Vector((0.012, -0.145, 1.718))], 0.0032, 'av_br', MATS['brass'], seg=6)


# ==============================================================================
# Optic Upgrades (for classic goggle variants)
# ==============================================================================
def add_arc_loupe():
    """Adds a hinged brass magnifying loupe & leather side-blinders to the existing goggles."""
    # Right eye is at x = -0.0395, z = 1.7115
    c = Vector((-0.0395, -0.126, 1.7115))
    nrm = Vector((-0.20, -1.0, 0.02)).normalized()
    M = nrm.to_track_quat('Z', 'Y').to_matrix()
    # Second hinged brass flip-lens barrel protruding neatly on right eye
    lathe([
        (.026, .000), (.029, .003), (.029, .018), (.024, .022), (.024, .034),
        (.027, .036), (.027, .042), (.021, .043), (.020, .036)
    ], c, 'optic_loupe', MATS['brass'], M, seg=32)
    ball(c + nrm * 0.038, 0.020, MATS['green_lens'], (1, 1, 0.25), 'optic_loupe_lens', M.to_4x4())
    # Tiny flip hinge on outer edge
    ball(c + Vector((-0.036, 0.004, 0.008)), 0.0055, MATS['copper'], (1, 1, 1.4), 'optic_hinge')


def add_monocular_optic():
    """Stepped brass surveyor monocular rangefinder mounted over right goggle eye."""
    c = Vector((-0.0395, -0.122, 1.7115))
    nrm = Vector((-0.16, -1.0, 0.01)).normalized()
    M = nrm.to_track_quat('Z', 'Y').to_matrix()
    lathe([
        (.032, -.005), (.034, .000), (.034, .016), (.029, .018), (.029, .038),
        (.024, .040), (.024, .062), (.026, .065), (.026, .072), (.021, .072), (.020, .060)
    ], c, 'optic_mono', MATS['brass'], M, seg=36)
    # Knurled focus ring in copper
    lathe([(.031, .022), (.0325, .024), (.0325, .033), (.031, .035)], c, 'optic_ring', MATS['copper'], M, seg=36)
    ball(c + nrm * 0.068, 0.020, MATS['green_lens'], (1, 1, 0.28), 'optic_mono_lens', M.to_4x4())


# ==============================================================================
# Functional Over-Layers (Work Apron, Layered Leather Shoulder Mantle, Lapel Buttons)
# ==============================================================================
def add_work_apron(apron_mat, strap_mat=None, coat_mat=None):
    """Shaped heavy oiled-leather & canvas craftsman's work apron raycast cleanly over trunk & skirt."""
    hide('cape')
    add_coat_collar(coat_mat or MATS['slate'], MATS['espresso'])
    strap_mat = strap_mat or MATS['espresso']
    T = trunk_bvh('coat', 'skirt', 'belt')

    # Contoured front apron from chest bib (z=1.39) down to below knees (z=0.52)
    nz, nx = 28, 26
    R = []
    for k in range(nz):
        t = k / (nz - 1)
        z = 1.395 - 0.875 * t
        if t < 0.36:
            u_b = t / 0.36
            ang_span = 0.62 + 0.44 * (u_b ** 1.3)
        else:
            ang_span = 1.06 + 0.12 * ((t - 0.36) / 0.64)
        row = []
        for i in range(nx):
            u = (i / (nx - 1)) * 2.0 - 1.0
            a = u * ang_span
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            c = Vector((0.0, 0.015, z))
            hit = T.ray_cast(c + d * 0.65, -d)
            r = min((hit[0] - c).length, 0.235 + 0.035 * t) if hit[0] else (0.175 + 0.045 * t)
            # Smooth out deep skirt folds so lower apron hangs cleanly in front of skirt pleats
            lift = 0.018 + 0.018 * (t ** 1.3)
            fold = 0.003 * math.sin(u * 8.0 + t * 2.0) * max(0.0, t - 0.35)
            row.append(c + d * (r + lift + fold))
        R.append(row)
    apron = rows_mesh(R, 'work_apron', apron_mat, closed=False)
    thick(apron, 0.0055, lv=1, off=1.0)

    # Chest bib stitched pocket + 4 brass corner rivets
    P = []
    for k in range(8):
        z = 1.345 - 0.095 * (k / 7.0)
        row = []
        for i in range(12):
            u = (i / 11.0) * 2.0 - 1.0
            a = u * 0.42
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            c = Vector((0.0, 0.015, z))
            hit = T.ray_cast(c + d * 0.65, -d)
            r = min((hit[0] - c).length, 0.22) if hit[0] else 0.175
            bulge = 0.008 * math.sin((i / 11.0) * math.pi) * math.sin((k / 7.0) * math.pi)
            row.append(c + d * (r + 0.028 + bulge))
        P.append(row)
    pock = rows_mesh(P, 'apron_pocket', MATS['saddle'], closed=False)
    thick(pock, 0.004, lv=1, off=1.0)

    for sx in (-1, 1):
        for zz, xx in ((1.382, sx * 0.105), (1.335, sx * 0.072), (1.255, sx * 0.072)):
            h = T.ray_cast(Vector((xx, -0.7, zz)), Vector((0, 1, 0)))
            if h[0]:
                ball(h[0] + Vector((0, -0.032, 0)), 0.0058, MATS['brass'], (1, 0.55, 1), 'apron_rivet')

    # Over-the-shoulder leather apron suspender straps
    T_coat = bvh('coat', 'coat_yoke')
    for sx in (-1, 1):
        pts = []
        for k in range(22):
            t = k / 21.0
            phi = -0.35 + t * 3.45
            x = sx * (0.102 + 0.032 * math.sin(t * math.pi))
            c = Vector((x, 0.015, 1.38))
            d = Vector((0.0, -math.cos(phi), math.sin(phi)))
            hit = T_coat.ray_cast(c + d * 0.5, -d)
            p = hit[0] + hit[1] * 0.011 if hit[0] else c + d * 0.16
            pts.append(p)
        tube_along(pts, 0.011, f'apron_strap_{sx}', strap_mat, seg=8)


def add_layered_leather_mantle(pad_mat, trim_mat=None):
    """Layered stitched saddle-leather shoulder mantle, chest harness & storm-collar (practical Giant gear)."""
    hide('cape')
    trim_mat = trim_mat or MATS['espresso']
    add_coat_collar(MATS['soot_wool'], trim_mat)
    T = trunk_bvh('coat', 'coat_yoke')

    # Crossed FLAT stitched leather chest harness belts sweeping cleanly over shoulders + brass center ring
    for sx in (-1, 1):
        RS = []
        for k in range(22):
            t = k / 21.0
            x = sx * (0.145 - 0.275 * t)
            z = 1.515 - 0.465 * t
            h = T.ray_cast(Vector((x, -0.7, z)), Vector((0, 1, 0)))
            if not h[0]:
                continue
            p = h[0] + h[1] * 0.011
            # Strap tangent direction in XZ plane
            tang = Vector((-sx * 0.275, 0.0, -0.465)).normalized()
            side_w = tang.cross(h[1]).normalized() * 0.022
            RS.append([p - side_w, p + side_w])
        if len(RS) >= 4:
            st = rows_mesh(RS, f'giant_strap_{sx}', trim_mat, closed=False)
            thick(st, 0.007, lv=1, off=1.0)
    # Heavy brass harness ring centered on chest where the two flat leather straps cross
    hc = T.ray_cast(Vector((0.0, -0.7, 1.275)), Vector((0, 1, 0)))
    if hc[0]:
        rp = hc[0] + hc[1] * 0.020
        M_r = hc[1].to_track_quat('Z', 'Y').to_matrix()
        lathe([(.028, -.005), (.038, -.005), (.040, .000), (.038, .007), (.028, .007), (.026, .000)], rp, 'giant_ring', MATS['brass'], M_r, seg=28)

    # 3 overlapping supple stitched-leather shoulder lames per arm (follows deltoid curve closely)
    for s in (-1, 1):
        side = 'l' if s > 0 else 'r'
        sh = B['upperarm_' + side]
        el = B['lowerarm_' + side]
        arm_dn = (el - sh).normalized()
        out_v = Vector((s * 0.85, 0.0, 0.42)).normalized()
        fwd_v = Vector((0.0, -1.0, 0.0))

        for tier in range(3):
            RL = []
            for k in range(9):
                tk = k / 8.0
                row = []
                for i in range(18):
                    u = (i / 17.0) * 2.0 - 1.0
                    ang = u * (1.28 - 0.08 * tier)
                    base = sh + arm_dn * (0.010 + tier * 0.052 + tk * 0.076) + Vector((s * 0.010, 0.005, 0.036 - tier * 0.018))
                    dir_r = (out_v * math.cos(ang) + fwd_v * math.sin(ang)).normalized()
                    rad = (0.094 + 0.014 * tk - 0.005 * tier) * (1.0 - 0.10 * (u ** 2))
                    flare = 0.009 * (tk ** 2)
                    row.append(base + dir_r * (rad + flare))
                RL.append(row)
            lame = rows_mesh(RL, f'mantle_lame_{side}_{tier}', pad_mat if tier != 1 else trim_mat, closed=False)
            thick(lame, 0.007, lv=1, off=1.0)
            for u_riv in (-0.65, 0.0, 0.65):
                ang = u_riv * 1.1
                base = sh + arm_dn * (0.020 + tier * 0.052) + Vector((s * 0.010, 0.005, 0.034 - tier * 0.018))
                dir_r = (out_v * math.cos(ang) + fwd_v * math.sin(ang)).normalized()
                ball(base + dir_r * (0.102 - 0.005 * tier), 0.0068, MATS['brass'], (1, 1, 1), f'mantle_riv_{side}_{tier}')


def add_double_breasted_buttons():
    """Two clean tailored vertical rows of burnished brass coat buttons across the chest."""
    T = bvh('coat', 'cape')
    for s in (-1, 1):
        for z in (1.36, 1.29, 1.22, 1.15):
            h = T.ray_cast(Vector((s * 0.068, -0.8, z)), Vector((0, 1, 0)))
            if h[0]:
                ball(h[0] + h[1] * 0.005, 0.0105, MATS['brass'], (1.0, 0.45, 1.0), 'coat_btn')


# ==============================================================================
# Load-Bearing Rig & Practical Field Kit Modules
# ==============================================================================
def _baldric_front_point(x_target):
    """Finds the exact front centerline point on the existing baldric mesh at a given X coordinate."""
    TB = bvh('baldric')
    # Scan Z from 1.10 to 1.48 to hit the actual baldric strip
    hits = []
    for k in range(39):
        z = 1.10 + k * 0.01
        h = TB.ray_cast(Vector((x_target, -0.8, z)), Vector((0, 1, 0)))
        if h[0] and h[1].y < -0.2:
            hits.append((h[0], h[1]))
    if not hits:
        return None, None
    mid = hits[len(hits) // 2]
    return mid[0], mid[1]


def add_vial_bandolier():
    """3 brass-capped amber glass sample vials seated flush right along the chest baldric."""
    # Baldric runs from right shoulder (-X, high Z) across chest toward left hip (+X, lower Z)
    for idx, x in enumerate((-0.140, -0.092, -0.044)):
        p0, n0 = _baldric_front_point(x)
        if p0 is None:
            continue
        p = p0 + n0 * 0.015
        # Stand vials perpendicular to the baldric strip so they sit neatly like bandolier loops
        M = Euler((0.06, -0.68, 0.0), 'XYZ').to_matrix()
        lathe([
            (.001, -.033), (.011, -.032), (.012, -.027), (.012, .022),
            (.008, .028), (.008, .033), (.001, .033)
        ], p, f'vial_glass_{idx}', MATS['amber_vial'], M, seg=20)
        lathe([(.013, -.035), (.0135, -.032), (.0135, -.018), (.0125, -.016)], p, f'vial_cup_{idx}', MATS['brass'], M, seg=20)
        lathe([(.009, .026), (.0115, .028), (.0115, .039), (.0085, .041), (.001, .041)], p, f'vial_cap_{idx}', MATS['brass'], M, seg=20)
        lathe([(.0125, -.008), (.015, -.007), (.015, .007), (.0125, .008)], p, f'vial_loop_{idx}', MATS['saddle'], M, seg=20)


def add_cartridge_bandolier():
    """8 individual brass rifle cartridges seated flush in leather loops along the chest baldric."""
    xs = [-0.155, -0.130, -0.105, -0.080, -0.055, -0.030, 0.055, 0.080]
    for i, x in enumerate(xs):
        p0, n0 = _baldric_front_point(x)
        if p0 is None:
            continue
        p = p0 + n0 * 0.010
        M = Euler((0.05, -0.68, 0.0), 'XYZ').to_matrix()
        lathe([
            (.001, -.026), (.0065, -.026), (.0065, -.023), (.0056, -.022),
            (.0056, .012), (.0044, .017), (.0044, .021), (.001, .021)
        ], p, f'cart_brass_{i}', MATS['brass'], M, seg=14)
        lathe([(.0044, .018), (.0041, .025), (.0025, .032), (.0008, .035)], p, f'cart_tip_{i}', MATS['copper'], M, seg=14)
        lathe([(.0060, -.009), (.0080, -.008), (.0080, .006), (.0060, .007)], p, f'cart_loop_{i}', MATS['espresso'], M, seg=14)


def add_rope_coil():
    """Coiled braided hemp rope hung cleanly from a leather tie-loop on the left hip."""
    T = bvh('skirt', 'belt', 'coat')
    d = Vector((0.92, -0.32, 0.0)).normalized()
    h = T.ray_cast(Vector((0, 0, 0.96)) + d * 0.8, -d)
    anchor = (h[0] + d * 0.032) if h[0] else Vector((0.23, -0.08, 0.96))
    # Build 4 overlapping elliptical rope turns hanging down from anchor
    u = Vector((-d.y, d.x, 0.0)).normalized()
    down = Vector((0, 0, -1))
    for turn in range(4):
        pts = []
        off_n = (turn - 1.5) * 0.0085
        rx = 0.044 + (turn % 2) * 0.006
        rz = 0.088 + (turn % 2) * 0.005
        for i in range(36):
            a = math.tau * i / 36
            p = anchor + d * (off_n + 0.005 * math.sin(a * 2 + turn)) + u * (math.cos(a) * rx) + down * ((1.0 - math.sin(a)) * rz)
            pts.append(p)
        tube_along(pts, 0.0078, f'rope_turn_{turn}', MATS['hemp_rope'], seg=10, closed_loop=True)
    # Leather hang-strap binding the top of the coil to the belt
    bind = [anchor + d * (math.cos(math.tau * i / 16) * 0.024) + u * (math.sin(math.tau * i / 16) * 0.018) + Vector((0, 0, 0.015)) for i in range(16)]
    tube_along(bind, 0.006, 'rope_strap', MATS['saddle'], seg=8, closed_loop=True)


def add_ledger_book():
    """Leather-bound 1890s field ledger with parchment pages & brass corner clasps on right hip."""
    hide('satchel', 'flap', 'bagstrap')
    # Hide satchel buckles
    for o in kind('buckle'):
        c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
        if c.x < -0.18 and 0.80 < c.z < 1.02:
            o.hide_render = True
    T = bvh('skirt', 'belt', 'coat')
    d = Vector((-0.94, -0.34, 0.0)).normalized()
    h = T.ray_cast(Vector((0, 0, 0.92)) + d * 0.8, -d)
    q = (h[0] + d * 0.036) if h[0] else Vector((-0.23, -0.08, 0.92))
    u = Vector((-d.y, d.x, 0.0)).normalized()
    R = Matrix((u, d, Vector((0, 0, 1)))).transposed().to_4x4()
    if R.determinant() < 0:
        R = Matrix((-u, d, Vector((0, 0, 1)))).transposed().to_4x4()
    tilt = R @ Matrix.Rotation(0.10, 4, 'X')
    # Leather cover + recessed parchment page block + brass clasps & spine ribs
    box_mesh('ledger_cover', (0.145, 0.040, 0.195), q, MATS['ledger_leather'], tilt, bev=0.006)
    box_mesh('ledger_pages', (0.134, 0.032, 0.182), q + u * 0.006, MATS['parchment'], tilt, bev=0.002)
    # Brass clasp strap across front edge
    box_mesh('ledger_clasp', (0.024, 0.046, 0.034), q + u * 0.068, MATS['brass'], tilt, bev=0.003)
    # Brass corner guards
    for sx in (-1, 1):
        for sz in (-1, 1):
            box_mesh('ledger_corner', (0.022, 0.044, 0.022), q + u * (sx * 0.064) + Vector((0, 0, sz * 0.088)), MATS['brass'], tilt, bev=0.002)
    # Leather carrier straps looping cleanly onto the utility belt
    for sx in (-0.045, 0.045):
        box_mesh('ledger_strap', (0.018, 0.046, 0.075), q + u * sx + Vector((0, 0, 0.088)), MATS['saddle'], tilt, bev=0.002)


def add_tool_roll():
    """Compact engineer's stitched leather tool roll with brass calipers & wrench tucked on right hip."""
    hide('satchel', 'flap', 'bagstrap')
    for o in kind('buckle'):
        c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
        if c.x < -0.18 and 0.80 < c.z < 1.02:
            o.hide_render = True
    T = bvh('skirt', 'belt', 'coat')
    d = Vector((-0.90, -0.44, 0.0)).normalized()
    h = T.ray_cast(Vector((0, 0, 0.96)) + d * 0.8, -d)
    q = (h[0] + d * 0.040) if h[0] else Vector((-0.22, -0.10, 0.96))
    u = Vector((-d.y, d.x, 0.0)).normalized()
    R = Matrix((u, d, Vector((0, 0, 1)))).transposed().to_4x4()
    if R.determinant() < 0:
        R = Matrix((-u, d, Vector((0, 0, 1)))).transposed().to_4x4()
    # Rolled leather pouch cylinder hung horizontally across hip
    M_cyl = R.to_3x3() @ Euler((0, math.pi * 0.5, 0), 'XYZ').to_matrix()
    lathe([
        (.001, -.095), (.036, -.092), (.042, -.080), (.040, .000),
        (.042, .080), (.036, .092), (.001, .095)
    ], q, 'tool_roll', MATS['saddle'], M_cyl, seg=28)
    # Two cinched dark-leather straps + brass buckles
    for sx in (-0.052, 0.052):
        lathe([(.042, sx - 0.010), (.046, sx - 0.008), (.046, sx + 0.008), (.042, sx + 0.010)], q, 'tool_strap', MATS['espresso'], M_cyl, seg=24)
        mini_buckle(q + u * sx + d * 0.044, d, Vector((0, 0, 1)), 0.022, 0.020, MATS['brass'], 'tool_buckle')
    # Brass wrench handle & copper fuse peeking cleanly from one end
    lathe([(.001, .085), (.009, .088), (.009, .132), (.018, .138), (.018, .148), (.001, .148)], q + Vector((0, 0, 0.012)), 'tool_wrench', MATS['iron'], M_cyl, seg=14)
    lathe([(.001, .085), (.008, .088), (.008, .128), (.001, .130)], q + Vector((0, 0, -0.012)), 'tool_fuse', MATS['copper'], M_cyl, seg=14)


def add_belt_gauge():
    """Round brass pressure dial gauge clipped to front-left utility belt."""
    T = bvh('belt', 'coat', 'skirt')
    h = T.ray_cast(Vector((0.125, -0.75, 1.042)), Vector((0, 1, 0)))
    if not h[0]:
        return
    p = h[0] + h[1] * 0.018
    M = h[1].to_track_quat('Z', 'Y').to_matrix()
    lathe([(.001, -.014), (.032, -.014), (.034, -.010), (.034, .010), (.036, .012), (.036, .016), (.029, .016), (.029, .010), (.001, .010)], p, 'belt_gauge_case', MATS['brass'], M, seg=28)
    lathe([(.001, .009), (.028, .009), (.028, .012), (.001, .012)], p, 'belt_gauge_face', MATS['gauge_face'], M, seg=24)
    ball(p + h[1] * 0.013, 0.027, MATS['amber_vial'], (1, 1, 0.18), 'belt_gauge_glass', M.to_4x4())
    # Tiny needle
    box_mesh('belt_gauge_needle', (0.020, 0.003, 0.002), p + h[1] * 0.0135, MATS['iron'], M.to_4x4() @ Matrix.Rotation(0.65, 4, 'Z'), bev=0.0)


def add_spyglass():
    """Tapered 3-draw brass surveyor spyglass in a stitched leather holster on the left hip."""
    hide('pouch', 'flask', 'flaskstrap')
    T = bvh('skirt', 'belt', 'coat')
    d = Vector((0.86, -0.50, 0.0)).normalized()
    h = T.ray_cast(Vector((0, 0, 0.95)) + d * 0.8, -d)
    q = (h[0] + d * 0.036) if h[0] else Vector((0.21, -0.12, 0.95))
    M = Euler((0.22, -0.18, 0.0), 'XYZ').to_matrix()
    # Leather case body + exposed stepped brass draw-tubes & objective cap
    lathe([(.001, -.115), (.026, -.112), (.029, -.100), (.030, .035), (.032, .040), (.025, .042)], q, 'spy_case', MATS['saddle'], M, seg=24)
    lathe([(.024, .036), (.026, .040), (.026, .082), (.022, .086), (.022, .112), (.025, .114), (.025, .122), (.019, .122), (.001, .116)], q, 'spy_brass', MATS['brass'], M, seg=24)
    ball(q + M @ Vector((0, 0, 0.119)), 0.019, MATS['green_lens'], (1, 1, 0.25), 'spy_lens', M.to_4x4())


def add_waist_sash(sash_mat):
    """Broad folded woven crimson wool waist sash worn cleanly beneath the leather utility belt."""
    T = trunk_bvh('coat', 'skirt')
    R = []
    seg = 64
    for k in range(14):
        t = k / 13.0
        z = 0.970 + 0.150 * t
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            c = Vector((0.0, 0.005, z))
            hit = T.ray_cast(c + d * 0.60, -d)
            r = min((hit[0] - c).length, 0.215) if hit[0] else 0.175
            pleat = 0.005 * math.sin(t * math.pi * 6.0 + a * 0.5)
            # Cinch slightly inward at belt height (z~1.045) so the leather belt sits proud outside it
            cinch = -0.005 * math.exp(-((z - 1.045) / 0.042) ** 2)
            row.append(c + d * (r + 0.009 + pleat + cinch))
        R.append(row)
    sash = rows_mesh(R, 'waist_sash', sash_mat, closed=True)
    thick(sash, 0.0045, lv=1, off=1.0)


def add_leather_bracers(bracer_mat):
    """Laced & buckled stitched saddle-leather forearm bracers wrapping cleanly over thick coat sleeves."""
    for s in ('l', 'r'):
        hn = B['hand_' + s]
        el = B['lowerarm_' + s]
        ax = (hn - el).normalized()
        L = (hn - el).length
        M = ax.to_track_quat('Z', 'Y').to_matrix()
        lathe([
            (.082, L * 0.16), (.088, L * 0.18), (.084, L * 0.48),
            (.075, L * 0.74), (.070, L * 0.84), (.065, L * 0.86)
        ], el, 'bracer_' + s, bracer_mat, M, seg=28)
        for f in (0.28, 0.50, 0.72):
            r = 0.086 - 0.017 * f
            lathe([(r, L * f - 0.009), (r + 0.005, L * f - 0.008), (r + 0.005, L * f + 0.008), (r, L * f + 0.009)], el, 'bracer_strap_' + s, MATS['espresso'], M, seg=24)


def add_copper_pack():
    """Compact, practical leather-framed twin hammered-copper dynamo cylinders on upper back."""
    T = bvh('coat')
    h = T.ray_cast(Vector((0.0, 0.85, 1.30)), Vector((0, -1, 0)))
    back_y = (h[0].y + 0.018) if h[0] else 0.155
    base = Vector((0.0, back_y, 1.29))
    # Slim stitched leather back-board frame
    box_mesh('pack_frame', (0.24, 0.022, 0.28), base + Vector((0, 0.012, 0)), MATS['espresso'], bev=0.006)
    # Twin compact copper condenser canisters + brass valve caps
    for sx in (-0.068, 0.068):
        p = base + Vector((sx, 0.064, 0.0))
        lathe([
            (.001, -.135), (.044, -.132), (.050, -.120), (.050, .115),
            (.044, .128), (.020, .135), (.020, .155), (.026, .158),
            (.026, .168), (.001, .168)
        ], p, f'pack_cyl_{sx}', MATS['copper'], seg=28)
        # Brass clamping bands & pressure cap
        for zb in (-0.075, 0.075):
            lathe([(.050, zb - 0.012), (.055, zb - 0.010), (.055, zb + 0.010), (.050, zb + 0.012)], p, 'pack_band', MATS['brass'], seg=28)
        lathe([(.022, .148), (.030, .152), (.030, .164), (.022, .168)], p, 'pack_valve', MATS['brass'], seg=20)
    # Arched copper jumper pipe connecting the two cylinders at the top
    arc = [base + Vector((math.cos(a) * 0.068, 0.064, 0.160 + math.sin(a) * 0.042)) for a in np.linspace(0, math.pi, 16)]
    tube_along(arc, 0.009, 'pack_jumper', MATS['brass'], seg=10)


def add_back_bell():
    """Weathered verdigris-patina cast bronze cathedral salvage bell slung on back by braided hemp rope."""
    T = bvh('coat')
    h = T.ray_cast(Vector((0.0, 0.90, 1.28)), Vector((0, -1, 0)))
    back_y = (h[0].y + 0.145) if h[0] else 0.28
    # Slung comfortably across upper back with slight practical tilt
    bc = Vector((0.02, back_y, 1.32))
    M = Euler((0.28, -0.22, 0.0), 'XYZ').to_matrix()
    # Graceful classical Tartarian bronze cathedral bell profile
    prof = [
        (.001, .165), (.042, .162), (.068, .140), (.082, .095),
        (.094, .015), (.112, -.068), (.152, -.126), (.164, -.145),
        (.150, -.150), (.112, -.092), (.082, -.015), (.064, .110), (.001, .135)
    ]
    lathe(prof, bc, 'back_bell', MATS['verdigris'], M, seg=44)
    # Raised cast inscription rings & brass crown yoke
    for r, z in ((0.092, 0.045), (0.132, -0.095)):
        lathe([(r, z - 0.007), (r + 0.008, z - 0.005), (r + 0.008, z + 0.005), (r, z + 0.007)], bc, 'back_bell_ring', MATS['bronze'], M, seg=44)
    # Bell hanging cannon (top loop) + iron clapper peeking below
    lathe([(.001, .160), (.038, .164), (.036, .208), (.020, .220), (.001, .222)], bc, 'back_bell_yoke', MATS['iron'], M, seg=20)
    ball(bc + M @ Vector((0, 0, -0.142)), 0.032, MATS['iron'], (1, 1, 1.15), 'back_bell_clapper')

    # Thick braided hemp rope lashing around the bell crown & waist, tying to shoulder harness
    for rz, rr in ((0.178, 0.048), (0.045, 0.104)):
        rpts = [bc + M @ Vector((math.cos(math.tau * i / 32) * rr, math.sin(math.tau * i / 32) * rr, rz)) for i in range(32)]
        tube_along(rpts, 0.012, 'back_bell_rope', MATS['hemp_rope'], seg=10, closed_loop=True)
    # Diagonal hemp carry ropes from bell crown over shoulders
    for sx in (-1, 1):
        p0 = bc + M @ Vector((sx * 0.04, -0.03, 0.175))
        p1 = Vector((sx * 0.14, 0.08, 1.50))
        p2 = Vector((sx * 0.15, -0.08, 1.44))
        p3 = Vector((sx * 0.08, -0.14, 1.24))
        tube_along([p0, p1, p2, p3], 0.011, f'back_bell_sling_{sx}', MATS['hemp_rope'], seg=8)


# ==============================================================================
# Practical Hand & Belt Tools of the Trade
# ==============================================================================
def _hand_grip():
    G_ = pickle.load(open('C:/FBExport/w/grip.pkl', 'rb'))['torch']
    RH = np.array(rig.matrix_world @ rig.data.bones['hand_r'].matrix_local)
    ax = Vector((RH[:3, :3] @ G_['axis']).tolist()).normalized()
    tp = Vector((RH @ G_['tip'])[:3].tolist())
    fist = B['middle_01_r'].lerp(B['hand_r'], 0.30)
    h = tp + ax * ((fist - tp).dot(ax))
    M = ax.to_track_quat('Z', 'Y').to_matrix()
    return h, ax, M


def add_hand_bell_and_mallet():
    """Cast bronze hand-bell held in right hand + oak/brass striking mallet tucked in belt."""
    h, ax, M = _hand_grip()
    # Turned oak grip handle inside fist + bronze collar + flaring cast bronze hand-bell
    lathe([
        (.001, -.085), (.014, -.080), (.018, -.055), (.014, -.010),
        (.016, .045), (.020, .062), (.014, .072), (.001, .075)
    ], h, 'hbell_handle', MATS['oak'], M, seg=24)
    # Brass ferrule + cast bronze bell body extending forward from hand
    lathe([
        (.018, .068), (.028, .076), (.034, .092), (.042, .125),
        (.052, .165), (.072, .195), (.078, .206), (.071, .209),
        (.050, .172), (.034, .115), (.001, .085)
    ], h, 'hbell_body', MATS['bronze'], M, seg=36)
    lathe([(.044, .135), (.048, .137), (.048, .145), (.044, .147)], h, 'hbell_band', MATS['brass'], M, seg=36)
    ball(h + M @ Vector((0, 0, 0.192)), 0.015, MATS['iron'], (1, 1, 1.2), 'hbell_clapper')

    # Striking mallet tucked cleanly at front-left belt
    T = bvh('belt', 'coat')
    hit = T.ray_cast(Vector((0.115, -0.75, 1.04)), Vector((0, 1, 0)))
    if hit[0]:
        mp = hit[0] + hit[1] * 0.024
        MM = Euler((0.12, -0.35, 0.0), 'XYZ').to_matrix()
        lathe([(.001, -.15), (.012, -.145), (.013, .08), (.015, .09), (.001, .095)], mp, 'mallet_haft', MATS['oak'], MM, seg=16)
        MH = MM @ Euler((0, math.pi * 0.5, 0), 'XYZ').to_matrix()
        lathe([(.001, -.045), (.022, -.044), (.026, -.036), (.026, .036), (.022, .044), (.001, .045)], mp + MM @ Vector((0, 0, 0.075)), 'mallet_head', MATS['brass'], MH, seg=20)


def add_dynamo_pike():
    """Practical 1890s oak & iron insulated lineman's dynamo wrench-pike held in right hand."""
    h, ax, M = _hand_grip()
    # Ash-oak insulated pole with leather grip wrapping & brass ferrules
    lathe([
        (.001, -.74), (.018, -.735), (.019, -.68), (.015, -.67),
        (.015, .86), (.020, .87), (.020, .92), (.001, .925)
    ], h, 'pike_shaft', MATS['oak'], M, seg=20)
    for z in (-0.32, 0.18, 0.56, 0.84):
        lathe([(.0155, z - 0.014), (.0205, z - 0.012), (.0205, z + 0.012), (.0155, z + 0.014)], h, 'pike_ring', MATS['brass'], M, seg=20)
    # Ceramic/copper ribbed insulator collar below tool head
    for k in range(3):
        z = 0.72 + k * 0.036
        lathe([(.018, z - 0.010), (.030, z - 0.004), (.030, z + 0.004), (.018, z + 0.010)], h, 'pike_insul', MATS['copper'], M, seg=24)
    # Forged iron crescent lineman wrench / grounding fork at tip
    fork_pts = [
        h + M @ Vector((math.cos(a) * 0.075, 0.0, 0.995 + math.sin(a) * 0.088))
        for a in np.linspace(-math.pi * 0.85, math.pi * 0.85, 22)
    ]
    # Rotate crescent so opening faces up (+Z)
    fork_pts = [
        h + M @ Vector((math.sin(a) * 0.078, 0.0, 1.005 - math.cos(a) * 0.086))
        for a in np.linspace(-2.25, 2.25, 24)
    ]
    tube_along(fork_pts, 0.013, 'pike_fork', MATS['iron'], seg=12)
    # Brass terminal spheres at fork tips + central grounding spike
    for s in (-1, 1):
        ball(h + M @ Vector((s * 0.062, 0, 1.060)), 0.017, MATS['brass'], (1, 1, 1), 'pike_tip')
    lathe([(.001, .92), (.014, .925), (.010, 1.01), (.002, 1.055)], h, 'pike_spike', MATS['copper'], M, seg=14)


def add_foundry_sledge():
    """Heavy oak-hafted iron-and-bronze Tartarian foundry sledgehammer in right hand."""
    h, ax, M = _hand_grip()
    # Thick iron-shod oak haft
    lathe([
        (.001, -.58), (.024, -.575), (.026, -.52), (.020, -.50),
        (.020, .86), (.025, .88), (.025, .94), (.001, .945)
    ], h, 'sledge_haft', MATS['oak'], M, seg=20)
    for z in (-0.25, 0.25, 0.72):
        lathe([(.0205, z - 0.014), (.0255, z - 0.012), (.0255, z + 0.012), (.0205, z + 0.014)], h, 'sledge_band', MATS['iron'], M, seg=20)
    # Massive octagonal forged-iron & bronze-capped foundry sledge head
    hc = h + M @ Vector((0, 0, 0.865))
    MH = M @ Euler((0, math.pi * 0.5, 0), 'XYZ').to_matrix()
    lathe([
        (.001, -.155), (.054, -.152), (.068, -.135), (.068, -.080),
        (.074, -.068), (.074, .068), (.068, .080), (.068, .135),
        (.054, .152), (.001, .155)
    ], hc, 'sledge_head', MATS['iron'], MH, seg=8)
    # Bronze striking-face bands
    for sx in (-0.118, 0.118):
        lathe([(.068, sx - 0.016), (.073, sx - 0.014), (.073, sx + 0.014), (.068, sx + 0.016)], hc, 'sledge_collar', MATS['bronze'], MH, seg=8)


def add_fire_nozzle_lance():
    """Brigade Captain: Brass-bound oak & bronze fire-brigade pressure nozzle lance + hip speaking-trumpet."""
    h, ax, M = _hand_grip()
    lathe([
        (.001, -.52), (.022, -.515), (.025, -.46), (.018, -.44), (.018, .42),
        (.028, .44), (.028, .50), (.020, .54), (.014, .82), (.017, .84), (.017, .88), (.008, .89), (.001, .89)
    ], h, 'flance_body', MATS['brass'], M, seg=28)
    for z in (-0.20, 0.18, 0.46):
        lathe([(.020, z - 0.016), (.026, z - 0.014), (.026, z + 0.014), (.020, z + 0.016)], h, 'flance_band', MATS['copper'], M, seg=24)
    # Brass speaking-trumpet slung at left hip
    T = bvh('skirt', 'belt', 'coat')
    d = Vector((0.88, -0.46, 0.0)).normalized()
    hit = T.ray_cast(Vector((0, 0, 0.94)) + d * 0.8, -d)
    q = (hit[0] + d * 0.042) if hit[0] else Vector((0.22, -0.11, 0.94))
    MT = Euler((0.25, -0.18, 0.0), 'XYZ').to_matrix()
    lathe([(.012, .11), (.018, .08), (.024, -.02), (.046, -.12), (.054, -.14), (.048, -.145), (.020, -.02)], q, 'brig_trumpet', MATS['brass'], MT, seg=28)


def add_lantern_staff():
    """Lamplighter: Tall oak lamplighter's hook-staff holding a warm-glowing brass & glass storm lantern."""
    h, ax, M = _hand_grip()
    lathe([(.001, -.76), (.018, -.755), (.019, -.70), (.015, -.68), (.015, 1.02), (.001, 1.03)], h, 'lstaff_pole', MATS['oak'], M, seg=20)
    for z in (-0.28, 0.24, 0.72, 0.98):
        lathe([(.0155, z - 0.012), (.0195, z - 0.010), (.0195, z + 0.010), (.0155, z + 0.012)], h, 'lstaff_ring', MATS['brass'], M, seg=20)
    # Graceful swan-neck iron hook at top of staff + hanging brass storm lantern
    hook = [h + M @ Vector((0.0, -0.055 * (1.0 - math.cos(a)), 1.02 + 0.095 * math.sin(a))) for a in np.linspace(0, math.pi * 1.15, 18)]
    tube_along(hook, 0.008, 'lstaff_hook', MATS['iron'], seg=10)
    lc = h + M @ Vector((0.0, -0.115, 0.90))
    # Brass lantern cap, warm glowing glass globe, brass base, and 4 guard cages
    lathe([(.001, .095), (.016, .092), (.048, .062), (.056, .052), (.048, .048), (.001, .050)], lc, 'lstaff_cap', MATS['brass'], M, seg=24)
    lathe([(.001, -.088), (.048, -.084), (.052, -.072), (.044, -.062), (.001, -.062)], lc, 'lstaff_base', MATS['brass'], M, seg=24)
    lathe([(.034, -.062), (.044, -.025), (.044, .025), (.034, .050)], lc, 'lstaff_globe', MATS['lantern_glow'], M, seg=24)
    for i in range(4):
        a = math.tau * i / 4.0
        p0 = lc + M @ Vector((math.cos(a) * 0.048, math.sin(a) * 0.048, -0.070))
        p1 = lc + M @ Vector((math.cos(a) * 0.048, math.sin(a) * 0.048, 0.052))
        tube_along([p0, p1], 0.0035, f'lstaff_bar_{i}', MATS['brass'], seg=6)


def add_alchemist_kit():
    """Aether Chemist: Twin glass-and-brass back alembic canisters + handheld brass atomizer sprayer."""
    T = bvh('coat')
    hit = T.ray_cast(Vector((0.0, 0.85, 1.30)), Vector((0, -1, 0)))
    back_y = (hit[0].y + 0.018) if hit[0] else 0.155
    base = Vector((0.0, back_y, 1.29))
    box_mesh('alch_frame', (0.24, 0.022, 0.28), base + Vector((0, 0.012, 0)), MATS['espresso'], bev=0.006)
    for sx in (-0.068, 0.068):
        p = base + Vector((sx, 0.066, 0.0))
        # Amber glass alembic tank inside brass end-caps & cages
        lathe([(.001, -.13), (.046, -.125), (.048, -.095), (.042, -.092), (.001, -.092)], p, 'alch_bot', MATS['brass'], seg=24)
        lathe([(.001, .145), (.020, .142), (.022, .120), (.048, .105), (.046, .085), (.001, .085)], p, 'alch_top', MATS['brass'], seg=24)
        lathe([(.042, -.092), (.044, .0), (.042, .088)], p, 'alch_glass', MATS['amber_vial'], seg=24)
    # Handheld brass atomizer/sprayer in right hand
    h, ax, M = _hand_grip()
    lathe([(.001, -.08), (.015, -.075), (.015, .08), (.038, .10), (.044, .18), (.036, .26), (.016, .29), (.012, .44), (.019, .46), (.008, .48), (.001, .48)],
          h, 'alch_sprayer', MATS['copper'], M, seg=24)
    lathe([(.044, .16), (.048, .162), (.048, .195), (.044, .198)], h, 'alch_sband', MATS['brass'], M, seg=24)


def add_feather_shoulder_mantle(feather_mat, accent_mat):
    """Nix Hero #1: Practical tailored cut-leather & bronze feather-tipped shoulder mantle (sleek, NOT bulky)."""
    hide('cape')
    for o in kind('stitch'):
        if sum(v.co.z for v in o.data.vertices) / max(1, len(o.data.vertices)) > 1.05:
            o.hide_render = True
    add_coat_collar(MATS['firebird_crimson'], MATS['espresso'])
    T = trunk_bvh('coat', 'coat_yoke')
    # 5 tight overlapping rings of tapered cut-leather & bronze feathers draping cleanly from collar over shoulders
    for k in range(5):
        t = k / 4.0
        z = 1.405 + 0.115 * t
        n_f = int(34 - 8 * t)
        for i in range(n_f):
            a = math.tau * (i + 0.5 * (k % 2)) / n_f
            d = Vector((math.sin(a), -math.cos(a), 0.0))
            hit = T.ray_cast(Vector((0.0, 0.01, z)) + d * 0.70, -d)
            if not hit[0] or abs(hit[0].x) > 0.205:
                continue
            n = hit[1]
            dn = (Vector((0, 0, -1)) - n * (-n.z)).normalized()
            side = dn.cross(n).normalized()
            L = 0.120 - 0.042 * t
            W = 0.022 - 0.003 * t
            R = []
            for s_i in range(6):
                u = s_i / 5.0
                w = W * math.sin(max(0.08, u) * math.pi * 0.92) * (1.0 if s_i < 5 else 0.06)
                c_pt = hit[0] + n * (0.008 + 0.003 * k + 0.007 * (u ** 2)) + dn * (L * u)
                R.append([c_pt - side * w, c_pt + n * 0.003, c_pt + side * w])
            m_use = accent_mat if (i % 4 == 0 and k <= 1) else feather_mat
            rows_mesh(R, f'nix_f_{k}_{i}', m_use, closed=False)


def add_period_sixgun():
    """Nix Hero #1: Blued-iron & walnut 1870s single-action revolver gripped cleanly in right hand."""
    h, ax, M = _hand_grip()
    # Walnut grip inside fist + iron frame + fluted cylinder + octagonal blued barrel extending along grip
    lathe([(.001, -.065), (.016, -.060), (.018, .035), (.014, .055), (.001, .058)], h, 'gun_grip', MATS['oak'], M, sq=(0.75, 1.15), seg=16)
    # Forward barrel axis tilted ~72 deg from grip axis
    MF = M @ Euler((1.18, 0.0, 0.0), 'XYZ').to_matrix()
    base = h + M @ Vector((0, -0.02, 0.065))
    box_mesh('gun_frame', (0.026, 0.036, 0.075), base + MF @ Vector((0, 0, 0.025)), MATS['iron'], MF.to_4x4(), bev=0.004)
    lathe([(.001, -.018), (.021, -.017), (.022, .024), (.001, .025)], base + MF @ Vector((0, 0.014, 0.032)), 'gun_cyl', MATS['bronze'], MF, seg=18)
    lathe([(.001, .055), (.011, .058), (.010, .235), (.009, .240), (.001, .240)], base + MF @ Vector((0, 0.022, 0.0)), 'gun_barrel', MATS['iron'], MF, seg=8)
    lathe([(.001, .055), (.0065, .058), (.0065, .195), (.001, .198)], base + MF @ Vector((0, 0.006, 0.0)), 'gun_ejector', MATS['iron'], MF, seg=10)


# ==============================================================================
# Wave 3 — Co-op Boss Giants (Dockyard, Boiler-Suit) & Playable Heroes (Barnaby, Clara)
# ==============================================================================
def add_souwester_hat(hat_mat, band_mat):
    """Dockyard Giant: 1890s waxed-oilskin harbor sou'wester storm hat with sweeping rear rain-skirt."""
    hide('hood')
    at = Vector((0.0, 0.010, 1.725))
    # Rounded oilskin crown tilted gently back
    M = Euler((-0.14, 0.0, 0.0), 'XYZ').to_matrix()
    prof = [(.102, -.020), (.112, .012), (.110, .055), (.095, .095), (.062, .122), (.001, .130)]
    lathe(prof, at, 'sw_crown', hat_mat, M, sq=(1.02, 1.12), seg=36)
    # Asymmetric sweeping brim: upturned short visor in front, long rain-drape down the back of the neck
    R = []
    seg = 48
    for k in range(8):
        t = k / 7.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            # sa < 0 is front (-Y), sa > 0 is back (+Y)
            back_ext = 0.095 * max(0.0, sa) ** 1.3
            front_ext = 0.050 * max(0.0, -sa)
            side_ext = 0.055 * (abs(ca) ** 1.2)
            ext = (back_ext + front_ext + side_ext) * t
            r_x = 0.105 + ext
            r_y = 0.116 + ext * (1.25 if sa > 0 else 0.85)
            z = -0.012 + 0.036 * max(0.0, -sa) * (t ** 1.2) - 0.115 * max(0.0, sa) * (t ** 1.35) - 0.025 * abs(ca) * t
            row.append(at + M @ Vector((ca * r_x, sa * r_y, z)))
        R.append(row)
    brim = rows_mesh(R, 'sw_brim', hat_mat, closed=True)
    thick(brim, 0.006, lv=1, off=1.0)
    # Oilskin seam cord & chin-strap
    lathe([(.114, -.002), (.118, .004), (.118, .022), (.113, .026)], at, 'sw_band', band_mat, M, sq=(1.02, 1.12), seg=36)


def add_harbor_grille_goggles(cloth_mat):
    """Dockyard Giant: high tarred storm-neck + riveted brass storm goggles with horizontal protective grille bars."""
    hide('wrap', 'cup', 'rim', 'glass')
    # Dark waxed-cloth lower face & chin storm-wrap
    R = []
    seg = 40
    for k in range(10):
        t = k / 9.0
        z = 1.505 + 0.145 * t
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            rx = 0.094 - 0.012 * t + 0.004 * math.sin(t * math.pi * 3.0)
            ry = 0.105 - 0.006 * t + (0.016 if sa < 0 else 0.0) * math.sin(t * math.pi)
            row.append(Vector((ca * rx, 0.002 + sa * ry, z)))
        R.append(row)
    sw = rows_mesh(R, 'sw_face', cloth_mat, closed=True)
    thick(sw, 0.005, lv=1, off=1.0)
    # Heavy riveted brass goggles with horizontal guard bars
    M = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for side in (-1, 1):
        cx = side * 0.044
        cz = 1.678
        cy = -0.132
        lathe([(.024, -.018), (.034, -.016), (.035, .016), (.027, .018), (.024, .012)],
              Vector((cx, cy, cz)), f'sw_gog_{side}', MATS['brass'], M, seg=24)
        lathe([(.001, .009), (.024, .010), (.024, .014), (.001, .015)],
              Vector((cx, cy, cz)), f'sw_lens_{side}', MATS['amber_vial'], M, seg=24)
        # 2 horizontal brass protective guard bars across each lens
        for dz in (-0.009, 0.009):
            box_mesh(f'sw_bar_{side}_{dz:.3f}', (0.056, 0.005, 0.004), Vector((cx, cy - 0.017, cz + dz)), MATS['bronze'], bev=0.001)
    box_mesh('sw_bridge', (0.032, 0.012, 0.010), Vector((0.0, -0.138, 1.682)), MATS['brass'], bev=0.002)


def add_anchor_chain_flail():
    """Dockyard Giant: forged-iron Harbor Anchor & Chain weapon held in right hand."""
    h, ax, M = _hand_grip()
    # Heavy iron-wrapped timber shank extending downward/forward from grip
    lathe([(.001, -.22), (.024, -.21), (.022, .48), (.028, .54), (.001, .56)], h, 'anc_shank', MATS['iron'], M, seg=14)
    # Crossbar stock near grip
    MS = M @ Euler((0.0, math.pi * 0.5, 0.0), 'XYZ').to_matrix()
    lathe([(.001, -.18), (.014, -.17), (.016, .0), (.014, .17), (.001, .18)], h + M @ Vector((0, 0, 0.14)), 'anc_stock', MATS['brass'], MS, seg=12)
    # Curved twin anchor flukes at tip
    for side in (-1, 1):
        pts = [h + M @ Vector((side * (0.02 + 0.19 * (t ** 1.15)), 0.0, 0.53 - 0.18 * math.sin(t * math.pi * 0.68))) for t in [i / 8.0 for i in range(9)]]
        rads = [0.024 - 0.014 * (i / 8.0) for i in range(9)]
        tube_along(pts, rads, f'anc_fluke_{side}', MATS['iron'], seg=10)
        # Spaded fluke palm
        tip_p = pts[-2]
        box_mesh(f'anc_palm_{side}', (0.055, 0.016, 0.075), tip_p, MATS['iron'], (M @ Euler((0, side * 0.55, 0), 'XYZ').to_matrix()).to_4x4(), bev=0.003)
    # Heavy iron shackle ring + 4 chain links hanging off pommel
    for k in range(4):
        p = h + M @ Vector((0, 0, -0.25 - k * 0.065))
        ML = M @ Euler((0.0, 0.0, (math.pi * 0.5) if (k % 2) else 0.0), 'XYZ').to_matrix()
        pts_l = [p + ML @ Vector((math.cos(math.tau * i / 14) * 0.024, 0.0, math.sin(math.tau * i / 14) * 0.038)) for i in range(14)]
        tube_along(pts_l, 0.0085, f'anc_link_{k}', MATS['bronze'], seg=8, closed_loop=True)


def add_diving_helmet():
    """Boiler-Suit Giant: 1890s Mark-V spun-copper & brass diving/boiler-press helmet with barred glass dome."""
    hide('hood', 'wrap', 'cup', 'rim', 'glass', 'head', 'cape')
    for o in kind('stitch'):
        if sum(v.co.z for v in o.data.vertices) / max(1, len(o.data.vertices)) > 1.05:
            o.hide_render = True
    # Heavy riveted brass breastplate corselet spanning shoulders & collarbone
    corselet = lathe([(.118, .035), (.165, .012), (.225, -.055), (.232, -.072), (.215, -.080), (.140, -.018)],
                     Vector((0.0, 0.006, 1.540)), 'div_corselet', MATS['brass'], sq=(1.08, 0.90), seg=40)
    thick(corselet, 0.007, lv=1, off=1.0)
    for i in range(12):
        a = math.tau * i / 12.0
        ball(Vector((math.cos(a) * 0.210, 0.006 + math.sin(a) * 0.175, 1.482)), 0.009, MATS['copper'], name=f'div_cr_{i}')
    # Neck locking ring
    lathe([(.118, -.014), (.134, -.010), (.136, .018), (.118, .022)], Vector((0.0, 0.005, 1.568)), 'div_neckring', MATS['bronze'], seg=36)
    # Spun-copper ovoid helmet shell enclosing entire head cleanly
    at = Vector((0.0, 0.005, 1.695))
    prof = [(.116, -.120), (.136, -.075), (.148, -.015), (.146, .050), (.128, .108), (.085, .148), (.001, .162)]
    lathe(prof, at, 'div_dome', MATS['copper'], sq=(1.0, 1.05), seg=40)
    # Front main viewport bezel + glowing deep-teal glass + crossed brass guard bars
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    vp = Vector((0.0, -0.146, 1.690))
    lathe([(.050, -.014), (.066, -.012), (.068, .020), (.054, .022), (.048, .012)], vp, 'div_fport', MATS['brass'], MF, seg=32)
    lathe([(.001, .010), (.049, .011), (.049, .018), (.001, .022)], vp, 'div_fglass', MATS['green_lens'], MF, seg=32)
    box_mesh('div_fbar_h', (0.118, 0.008, 0.008), vp + Vector((0, -0.022, 0)), MATS['brass'], bev=0.002)
    box_mesh('div_fbar_v', (0.008, 0.008, 0.118), vp + Vector((0, -0.022, 0)), MATS['brass'], bev=0.002)
    # Twin side ports (left & right)
    for side in (-1, 1):
        MS = Euler((0.0, side * math.pi * 0.5, 0.0), 'XYZ').to_matrix()
        sp = Vector((side * 0.144, 0.005, 1.690))
        lathe([(.030, -.010), (.044, -.008), (.044, .016), (.032, .018)], sp, f'div_sport_{side}', MATS['brass'], MS, seg=24)
        lathe([(.001, .010), (.030, .011), (.030, .015), (.001, .016)], sp, f'div_sglass_{side}', MATS['amber_vial'], MS, seg=24)
        box_mesh(f'div_sbar_{side}', (0.006, 0.074, 0.007), sp + Vector((side * 0.018, 0, 0)), MATS['brass'], bev=0.001)
    # Top exhaust valve & brass brow-light housing
    lathe([(.001, .0), (.024, .002), (.026, .024), (.014, .034), (.001, .036)], Vector((0.0, 0.005, 1.852)), 'div_valve', MATS['brass'], seg=20)
    # Weighted chest-plate harness straps
    for side in (-1, 1):
        box_mesh(f'div_weight_{side}', (0.085, 0.036, 0.105), Vector((side * 0.105, -0.148, 1.33)), MATS['iron'], bev=0.006)
        box_mesh(f'div_wstrap_{side}', (0.032, 0.014, 0.155), Vector((side * 0.105, -0.140, 1.43)), MATS['espresso'], bev=0.002)


def add_piston_hammer():
    """Boiler-Suit Giant: brass-and-iron Steam Piston Hammer held in right hand."""
    h, ax, M = _hand_grip()
    lathe([(.001, -.36), (.020, -.35), (.022, .62), (.026, .66), (.001, .68)], h, 'ph_shaft', MATS['iron'], M, seg=14)
    # Crosswise steam-piston cylinder head
    MH = M @ Euler((0.0, math.pi * 0.5, 0.0), 'XYZ').to_matrix()
    hc = h + M @ Vector((0, 0, 0.58))
    lathe([(.001, -.19), (.072, -.185), (.078, -.14), (.068, -.12), (.068, .12), (.078, .14), (.072, .185), (.001, .19)],
          hc, 'ph_head', MATS['copper'], MH, seg=24)
    # Twin brass pressure collars + forged iron strike caps
    for s in (-1, 1):
        lathe([(.074, s * .142), (.082, s * .144), (.082, s * .174), (.074, s * .176)], hc, f'ph_ring_{s}', MATS['brass'], MH, seg=24)
        lathe([(.001, s * .185), (.064, s * .186), (.060, s * .218), (.001, .220 * s)], hc, f'ph_face_{s}', MATS['iron'], MH, seg=20)
    # Brass steam feed pipe running along handle
    pts = [h + M @ Vector((0.032, 0.0, z)) for z in (-0.18, 0.15, 0.45, 0.54)]
    tube_along(pts, 0.009, 'ph_pipe', MATS['brass'], seg=10)


def add_badger_head_and_loupe():
    """Barnaby Hero #2: Sculpted 1890s Badger Tinker head with bold black/cream stripes & brass jeweler's loupe."""
    hide('hood', 'wrap', 'cup', 'rim', 'glass', 'head')
    # Fur materials (warm cream-ivory fur, dark charcoal badger mask, warm grey-brown crown)
    fur_cream = mat('BadgerCream', (.36, .31, .24), (.58, .50, .39), .88, weave=True, fine=380, bump=.45)
    fur_dark = mat('BadgerDark', (.014, .012, .012), (.032, .028, .026), .86, weave=True, fine=380, bump=.45)
    fur_grey = mat('BadgerGrey', (.09, .08, .072), (.19, .17, .15), .88, weave=True, fine=360, bump=.45)
    eye_gloss = mat('BadgerEye', (.006, .005, .005), (.014, .012, .010), .05, 0, bump=0)
    eye_gloss.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 1.0

    # Neck ruff & main badger cranium
    lathe([(.095, -.055), (.105, -.010), (.096, .045), (.082, .072)], Vector((0.0, 0.008, 1.565)), 'bdg_neck', fur_cream, sq=(1.05, 1.05), seg=28)
    ball(Vector((0.0, 0.008, 1.685)), 0.118, fur_cream, sc_=(1.02, 1.12, 1.00), name='bdg_skull')
    # Grey-brown fur cap over crown/occiput
    ball(Vector((0.0, 0.036, 1.718)), 0.106, fur_grey, sc_=(0.98, 1.06, 0.88), name='bdg_crown')
    # Tapered badger snout extending cleanly forward (-Y)
    M_sn = Euler((math.pi * 0.5 + 0.16, 0.0, 0.0), 'XYZ').to_matrix()
    lathe([(.001, .0), (.068, .012), (.054, .068), (.038, .122), (.024, .148), (.001, .154)],
          Vector((0.0, -0.072, 1.652)), 'bdg_snout', fur_cream, M_sn, sq=(1.12, 0.86), seg=28)
    # Lower jaw & chin
    ball(Vector((0.0, -0.140, 1.618)), 0.036, fur_dark, sc_=(1.05, 1.35, 0.65), name='bdg_jaw')
    # Wet black nose pad
    ball(Vector((0.0, -0.222, 1.644)), 0.020, eye_gloss, sc_=(1.22, 0.90, 0.88), name='bdg_nose')

    # Iconic bold black badger eye-stripes sweeping from snout over eyes back to ears
    for side in (-1, 1):
        pts = [
            Vector((side * 0.028, -0.170, 1.662)),
            Vector((side * 0.052, -0.128, 1.684)),
            Vector((side * 0.076, -0.072, 1.706)),
            Vector((side * 0.092, -0.005, 1.724)),
            Vector((side * 0.088, 0.058, 1.712)),
        ]
        tube_along(pts, [0.015, 0.026, 0.030, 0.028, 0.022], f'bdg_stripe_{side}', fur_dark, seg=14)
        # Cheek fluff
        ball(Vector((side * 0.088, -0.048, 1.640)), 0.048, fur_cream, sc_=(0.95, 1.15, 0.85), name=f'bdg_cheek_{side}')
        # Glossy dark badger eyes
        ball(Vector((side * 0.052, -0.132, 1.686)), 0.015, eye_gloss, name=f'bdg_eye_{side}')
        # Rounded badger ears with crisp cream tips!
        ear_p = Vector((side * 0.092, 0.008, 1.768))
        ball(ear_p, 0.030, fur_dark, sc_=(0.75, 0.55, 1.05), name=f'bdg_ear_{side}')
        ball(ear_p + Vector((side * 0.004, -0.004, 0.020)), 0.019, fur_cream, sc_=(0.82, 0.50, 0.62), name=f'bdg_eartip_{side}')

    # Stitched leather jeweler's headband + hinged brass magnifying loupe over left eye!
    lathe([(.118, -.010), (.123, -.008), (.123, .012), (.118, .014)], Vector((0.0, 0.008, 1.720)), 'bdg_hband', MATS['saddle'], sq=(1.02, 1.12), seg=36)
    ML = Euler((math.pi * 0.5, 0.0, -0.18), 'XYZ').to_matrix()
    lp = Vector((0.056, -0.156, 1.688))
    lathe([(.018, -.026), (.024, -.024), (.026, .014), (.018, .016)], lp, 'bdg_loupe', MATS['brass'], ML, seg=24)
    lathe([(.001, .010), (.018, .011), (.018, .015), (.001, .016)], lp, 'bdg_llens', MATS['amber_vial'], ML, seg=24)
    # Flip-up brass secondary lens next to it
    lathe([(.012, -.006), (.017, -.005), (.017, .006), (.012, .007)], lp + Vector((0.022, -0.008, 0.024)), 'bdg_loupe2', MATS['copper'], ML, seg=20)
    # Brass tinker bow-tie / collar buckle
    box_mesh('bdg_bowtie', (0.068, 0.016, 0.024), Vector((0.0, -0.118, 1.545)), MATS['scarf_crimson'], bev=0.004)
    ball(Vector((0.0, -0.126, 1.545)), 0.009, MATS['brass'], name='bdg_btpin')


def add_pocket_blunderbuss():
    """Barnaby Hero #2: Short walnut-and-flared-brass 1890s Pocket Blunderbuss held in right hand."""
    h, ax, M = _hand_grip()
    lathe([(.001, -.075), (.017, -.070), (.020, .035), (.016, .055), (.001, .058)], h, 'blund_grip', MATS['oak'], M, sq=(0.80, 1.18), seg=16)
    MF = M @ Euler((1.15, 0.0, 0.0), 'XYZ').to_matrix()
    base = h + M @ Vector((0, -0.02, 0.065))
    box_mesh('blund_stock', (0.032, 0.040, 0.14), base + MF @ Vector((0, 0, 0.055)), MATS['oak'], MF.to_4x4(), bev=0.005)
    # Iconic flared brass bell-mouth barrel!
    lathe([(.001, .02), (.019, .025), (.018, .18), (.022, .25), (.038, .31), (.044, .325), (.036, .330), (.014, .28), (.001, .28)],
          base + MF @ Vector((0, 0.020, 0.0)), 'blund_barrel', MATS['brass'], MF, seg=24)
    box_mesh('blund_lock', (0.038, 0.022, 0.058), base + MF @ Vector((0, 0.005, 0.055)), MATS['iron'], MF.to_4x4(), bev=0.003)


def add_marshal_hat(felt_mat, band_mat):
    """Clara Hero #3: Swept-brim 1890s Frontier Telegraph Marshal felt hat with brass star crest."""
    hide('hood')
    at = Vector((0.0, 0.012, 1.745))
    M = Euler((-0.08, 0.0, 0.0), 'XYZ').to_matrix()
    # Pinched frontier crown
    prof = [(.098, -.018), (.106, .008), (.100, .062), (.084, .112), (.055, .122), (.001, .116)]
    lathe(prof, at, 'mhat_crown', felt_mat, M, sq=(0.98, 1.12), seg=36)
    # Swept frontier brim curled up smartly on both sides
    R = []
    seg = 48
    for k in range(7):
        t = k / 6.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            rx = 0.102 + 0.095 * t
            ry = 0.114 + 0.100 * t
            curl = 0.042 * (abs(ca) ** 1.7) * (t ** 1.4) - 0.016 * max(0.0, -sa) * t
            row.append(at + M @ Vector((ca * rx, sa * ry, -0.010 + curl)))
        R.append(row)
    brim = rows_mesh(R, 'mhat_brim', felt_mat, closed=True)
    thick(brim, 0.0045, lv=1, off=1.0)
    lathe([(.106, -.002), (.110, .004), (.110, .022), (.105, .026)], at, 'mhat_band', band_mat, M, sq=(0.98, 1.12), seg=36)
    # Gleaming brass star pin on front of hatband
    ball(at + M @ Vector((0.0, -0.125, 0.014)), 0.014, MATS['brass'], sc_=(1.2, 0.35, 1.2), name='mhat_star')


def add_marshal_cravat_and_badge(cravat_mat):
    """Clara Hero #3: Tailored silk cravat + brass wire spectacles + gleaming 6-point Marshal Star on chest."""
    hide('wrap', 'cup', 'rim', 'glass', 'gstrap', 'bridge')
    # Refined ivory silk folded cravat around throat + crisp front ascot drape over collar
    lathe([(.086, -.045), (.082, .0), (.078, .052), (.080, .066)], Vector((0.0, 0.006, 1.556)), 'mface_cravat', cravat_mat, sq=(1.02, 1.06), seg=32)
    # Front silk ascot knot + draped fold tucked over front of capelet
    ball(Vector((0.0, -0.106, 1.568)), 0.028, cravat_mat, sc_=(1.25, 0.72, 1.15), name='mface_knot')
    ball(Vector((0.0, -0.118, 1.522)), 0.036, cravat_mat, sc_=(1.10, 0.45, 1.45), name='mface_drape')
    ball(Vector((0.0, -0.128, 1.568)), 0.009, MATS['brass'], name='mface_pin')
    # Slender gold wire-rim smoked riding spectacles
    M = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for side in (-1, 1):
        cx = side * 0.038
        cz = 1.678
        cy = -0.142
        lathe([(.020, -.004), (.024, -.003), (.024, .005), (.020, .006)], Vector((cx, cy, cz)), f'mspec_r_{side}', MATS['brass'], M, sq=(1.08, 0.88), seg=24)
        lathe([(.001, .001), (.020, .002), (.020, .004), (.001, .005)], Vector((cx, cy, cz)), f'mspec_g_{side}', MATS['vis_smoked'], M, sq=(1.08, 0.88), seg=24)
        pts_arm = [Vector((side * 0.060, cy + 0.004, cz + 0.002)), Vector((side * 0.082, -0.055, cz + 0.004)), Vector((side * 0.084, 0.015, cz - 0.005))]
        tube_along(pts_arm, 0.0022, f'mspec_a_{side}', MATS['brass'], seg=8)
    tube_along([Vector((-0.016, -0.143, 1.682)), Vector((0.0, -0.146, 1.685)), Vector((0.016, -0.143, 1.682))], 0.0022, 'mspec_br', MATS['brass'], seg=8)
    # Gleaming 6-point Brass Marshal Star Badge pinned on left chest!
    T = trunk_bvh('coat', 'cape')
    hit = T.ray_cast(Vector((0.092, -0.55, 1.38)), Vector((0.0, 1.0, 0.0)))
    if hit[0]:
        bp = hit[0] + hit[1] * 0.012
        MF = hit[1].to_track_quat('Z', 'Y').to_matrix()
        # Ring + 6 star rays
        lathe([(.020, -.003), (.026, -.002), (.026, .004), (.020, .005)], bp, 'mbadge_ring', MATS['brass'], MF, seg=24)
        for i in range(6):
            a = math.tau * i / 6.0
            p1 = bp + MF @ Vector((math.cos(a) * 0.006, math.sin(a) * 0.006, 0.003))
            p2 = bp + MF @ Vector((math.cos(a) * 0.032, math.sin(a) * 0.032, 0.002))
            tube_along([p1, p2], [0.006, 0.002], f'mbadge_ray_{i}', MATS['brass'], seg=6)
            ball(p2, 0.0045, MATS['brass'], name=f'mbadge_tip_{i}')
        ball(bp + MF @ Vector((0, 0, 0.004)), 0.010, MATS['copper'], sc_=(1, 1, 0.45), name='mbadge_center')


# ==============================================================================
# Wave 4 — Ashgate 7-Biome Cultural Quarter Heroes & Harbor/Dirigible Specialists
# ==============================================================================
def add_rigger_flight_hood():
    """Airship Rigger (Harbor Dirigible Mooring Crew): oiled-leather flight helmet, ear-cups, wide wind-goggles & shearling collar."""
    hide('hood', 'wrap', 'cup', 'rim', 'glass', 'gstrap', 'bridge')
    # Shearling fleece warm wool neck-collar around throat
    shearling = mat('ShearlingFleece', (.34, .28, .20), (.52, .44, .32), .94, weave=True, fine=340, bump=.55)
    lathe([(.105, -.055), (.115, -.010), (.112, .042), (.092, .062)], Vector((0.0, 0.006, 1.545)), 'rig_shearling', shearling, sq=(1.08, 1.04), seg=32)
    # Close-fitting stitched leather aviator/rigger helmet with twin brass ear-cups
    at = Vector((0.0, 0.008, 1.692))
    lathe([(.095, -.075), (.106, -.020), (.110, .035), (.098, .085), (.065, .118), (.001, .128)], at, 'rig_helm', MATS['espresso'], sq=(0.98, 1.10), seg=36)
    for sx in (-1, 1):
        ME = Euler((0.0, sx * math.pi * 0.5, 0.0), 'XYZ').to_matrix()
        lathe([(.001, -.005), (.030, -.004), (.032, .016), (.020, .024), (.001, .026)],
              Vector((sx * 0.102, 0.004, 1.665)), f'rig_ear_{sx}', MATS['brass'], ME, seg=20)
    # Wide twin panoramic brass wind-goggles across eyes
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = Vector((sx * 0.042, -0.136, 1.682))
        lathe([(.024, -.016), (.032, -.014), (.033, .016), (.025, .018)], p, f'rig_gog_{sx}', MATS['brass'], MF, sq=(1.18, 0.90), seg=24)
        lathe([(.001, .009), (.024, .010), (.024, .014), (.001, .015)], p, f'rig_lens_{sx}', MATS['vis_smoked'], MF, sq=(1.18, 0.90), seg=24)
    box_mesh('rig_bridge', (0.028, 0.010, 0.012), Vector((0.0, -0.142, 1.684)), MATS['brass'], bev=0.002)
    # Twin brass sky-hook carabiners clipped onto chest baldric!
    T = trunk_bvh('coat', 'cape')
    for sx, zc in ((-0.095, 1.35), (0.095, 1.32)):
        hit = T.ray_cast(Vector((sx, -0.55, zc)), Vector((0.0, 1.0, 0.0)))
        if hit[0]:
            cp = hit[0] + hit[1] * 0.018
            pts_c = [cp + Vector((math.cos(math.tau * i / 16) * 0.018, 0.0, math.sin(math.tau * i / 16) * 0.032)) for i in range(16)]
            tube_along(pts_c, 0.0055, f'rig_carab_{sx:.2f}', MATS['brass'], seg=8, closed_loop=True)


def add_harpoon_launcher():
    """Airship Rigger: Brass Grappling-Harpoon Line-Thrower held in right hand."""
    h, ax, M = _hand_grip()
    lathe([(.001, -.075), (.017, -.070), (.019, .035), (.015, .055), (.001, .058)], h, 'hrp_grip', MATS['oak'], M, sq=(0.78, 1.15), seg=16)
    MF = M @ Euler((1.16, 0.0, 0.0), 'XYZ').to_matrix()
    base = h + M @ Vector((0, -0.02, 0.065))
    box_mesh('hrp_body', (0.034, 0.044, 0.16), base + MF @ Vector((0, 0, 0.065)), MATS['iron'], MF.to_4x4(), bev=0.005)
    lathe([(.001, .04), (.020, .045), (.018, .28), (.024, .29), (.016, .30), (.001, .30)], base + MF @ Vector((0, 0.018, 0.0)), 'hrp_barrel', MATS['brass'], MF, seg=20)
    # 3-prong forged iron grappling anchor head protruding from barrel muzzle!
    tip = base + MF @ Vector((0, 0.018, 0.34))
    lathe([(.001, -.05), (.009, -.04), (.012, .05), (.001, .09)], tip, 'hrp_shaft', MATS['iron'], MF, seg=12)
    for k in range(3):
        a = math.tau * k / 3.0
        p1 = tip + MF @ Vector((0, 0, 0.045))
        p2 = tip + MF @ Vector((math.cos(a) * 0.062, math.sin(a) * 0.062, -0.025))
        tube_along([p1, p2], [0.008, 0.004], f'hrp_fluke_{k}', MATS['iron'], seg=8)


def add_canton_hat_and_spectacles():
    """Canton Apothecary (Chinatown Hero #4): wide lacquered woven bamboo conical rain-hat + round gold scholar spectacles + crimson mandarin collar."""
    hide('hood', 'wrap', 'cup', 'rim', 'glass', 'gstrap', 'bridge')
    # Wide authentic woven bamboo/lacquer conical hat resting smartly on crown
    at = Vector((0.0, 0.010, 1.755))
    M = Euler((-0.10, 0.0, 0.0), 'XYZ').to_matrix()
    prof = [(.285, -.055), (.235, -.018), (.165, .028), (.095, .072), (.035, .105), (.001, .118)]
    hat = lathe(prof, at, 'chat_cone', MATS['hemp_rope'], M, seg=48)
    thick(hat, 0.006, lv=1, off=1.0)
    # Vermilion-lacquer brim edging & brass lotus crown finial
    lathe([(.282, -.060), (.292, -.056), (.288, -.046), (.278, -.050)], at, 'chat_rim', MATS['scarf_crimson'], M, seg=48)
    lathe([(.001, .112), (.024, .114), (.018, .135), (.008, .155), (.001, .162)], at, 'chat_finial', MATS['brass'], M, seg=20)
    # Round gold scholar spectacles
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = Vector((sx * 0.038, -0.140, 1.676))
        lathe([(.020, -.004), (.024, -.003), (.024, .005), (.020, .006)], p, f'cspec_r_{sx}', MATS['brass'], MF, seg=24)
        lathe([(.001, .001), (.020, .002), (.020, .004), (.001, .005)], p, f'cspec_g_{sx}', MATS['amber_vial'], MF, seg=24)
    tube_along([Vector((-0.016, -0.141, 1.678)), Vector((0.0, -0.144, 1.681)), Vector((0.016, -0.141, 1.678))], 0.0024, 'cspec_br', MATS['brass'], seg=8)
    # High crimson mandarin standing collar with gold frog clasp
    lathe([(.084, -.040), (.082, .0), (.078, .048), (.078, .058)], Vector((0.0, 0.006, 1.555)), 'cface_collar', MATS['scarf_crimson'], sq=(1.02, 1.06), seg=32)
    box_mesh('cface_frog', (0.044, 0.008, 0.010), Vector((0.0, -0.088, 1.565)), MATS['brass'], bev=0.002)


def add_canton_lantern_pike():
    """Canton Apothecary: Bamboo-and-brass herbalist staff with a warm glowing crimson-gold paper lantern & back apothecary vial frame."""
    h, ax, M = _hand_grip()
    lathe([(.001, -.58), (.014, -.57), (.015, .86), (.014, .88), (.001, .89)], h, 'cpike_shaft', MATS['oak'], M, seg=14)
    # Curved brass lantern hook extending forward from top of staff
    top = h + M @ Vector((0, 0, 0.85))
    hook_pts = [top, top + M @ Vector((0, -0.05, 0.09)), top + M @ Vector((0, -0.14, 0.10)), top + M @ Vector((0, -0.18, 0.03))]
    tube_along(hook_pts, 0.007, 'cpike_hook', MATS['brass'], seg=10)
    # Hanging ribbed glowing crimson-amber paper lantern!
    lc = hook_pts[-1] + M @ Vector((0, 0, -0.11))
    lathe([(.001, -.09), (.045, -.08), (.078, -.035), (.085, .0), (.078, .035), (.045, .08), (.001, .09)], lc, 'cpike_lantern', MATS['lantern_glow'], M, seg=20)
    lathe([(.001, .082), (.048, .084), (.048, .096), (.001, .098)], lc, 'cpike_lcap', MATS['scarf_crimson'], M, seg=20)
    lathe([(.001, -.096), (.046, -.094), (.046, -.082), (.001, -.080)], lc, 'cpike_lbot', MATS['scarf_crimson'], M, seg=20)
    # Back apothecary frame holding 3 amber herb jars
    box_mesh('cpack_frame', (0.24, 0.075, 0.30), Vector((0.0, 0.195, 1.24)), MATS['oak'], bev=0.006)
    for dx in (-0.075, 0.0, 0.075):
        lathe([(.001, -.07), (.028, -.068), (.030, .05), (.016, .072), (.001, .075)],
              Vector((dx, 0.245, 1.24)), f'cpack_jar_{dx:.2f}', MATS['amber_vial'], seg=16)


def add_venetian_boater_hat():
    """Venetian Canal Ferryman (Italian Hero #5): authentic 1890s flat-crowned woven straw boater hat with crimson ribbon + river spectacles + ivory cravat."""
    hide('hood', 'wrap', 'cup', 'rim', 'glass', 'gstrap', 'bridge')
    at = Vector((0.0, 0.010, 1.752))
    M = Euler((-0.11, 0.06, 0.0), 'XYZ').to_matrix()
    # Flat-topped crisp cylindrical boater crown + flat wide brim
    lathe([(.102, -.010), (.106, .002), (.104, .072), (.098, .078), (.001, .080)], at, 'vhat_crown', MATS['hemp_rope'], M, sq=(0.98, 1.08), seg=40)
    lathe([(.102, -.004), (.192, -.006), (.195, .002), (.192, .008), (.102, .006)], at, 'vhat_brim', MATS['hemp_rope'], M, sq=(0.98, 1.08), seg=40)
    # Bold crimson silk ribbon band + twin trailing ribbon tails over right ear
    lathe([(.106, .004), (.110, .006), (.110, .034), (.106, .036)], at, 'vhat_band', MATS['scarf_crimson'], M, sq=(0.98, 1.08), seg=40)
    for k, dy in enumerate((0.018, 0.042)):
        pts = [at + M @ Vector((-0.108, dy, 0.012)), at + M @ Vector((-0.145, dy + 0.02, -0.055)), at + M @ Vector((-0.160, dy + 0.03, -0.145))]
        tube_along(pts, 0.008, f'vhat_tail_{k}', MATS['scarf_crimson'], seg=8)
    # Smoked oval river spectacles + draped cream canal neckerchief
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = Vector((sx * 0.039, -0.141, 1.678))
        lathe([(.020, -.004), (.024, -.003), (.024, .005), (.020, .006)], p, f'vspec_r_{sx}', MATS['brass'], MF, sq=(1.10, 0.86), seg=24)
        lathe([(.001, .001), (.020, .002), (.020, .004), (.001, .005)], p, f'vspec_g_{sx}', MATS['vis_smoked'], MF, sq=(1.10, 0.86), seg=24)
    tube_along([Vector((-0.016, -0.142, 1.680)), Vector((0.0, -0.145, 1.683)), Vector((0.016, -0.142, 1.680))], 0.0022, 'vspec_br', MATS['brass'], seg=8)
    lathe([(.086, -.045), (.082, .0), (.078, .052), (.080, .064)], Vector((0.0, 0.006, 1.555)), 'vface_scarf', MATS['ivory_silk'], sq=(1.02, 1.06), seg=32)


def add_boathook_pike():
    """Venetian Canal Ferryman: Forged-Brass Gondola Boat-Hook Pike held in right hand."""
    h, ax, M = _hand_grip()
    lathe([(.001, -.62), (.015, -.61), (.016, .82), (.018, .85), (.001, .86)], h, 'bhook_shaft', MATS['oak'], M, seg=14)
    tip = h + M @ Vector((0, 0, 0.85))
    lathe([(.001, -.02), (.020, -.01), (.016, .16), (.006, .24), (.001, .26)], tip, 'bhook_spear', MATS['brass'], M, seg=14)
    # Curved boat-hook spur branching off brass socket
    pts = [tip + M @ Vector((0, 0, 0.06)), tip + M @ Vector((0.055, 0, 0.11)), tip + M @ Vector((0.092, 0, 0.06)), tip + M @ Vector((0.085, 0, -0.01))]
    tube_along(pts, [0.011, 0.010, 0.008, 0.005], 'bhook_claw', MATS['brass'], seg=10)


def add_fez_and_brow_visor():
    """Levantine Bazaar Coppersmith (Ottoman/Silk-Road Hero #6): authentic 1890s crimson velvet Fez with braided gold tassel + jeweler's brow spectacles."""
    hide('hood', 'wrap', 'cup', 'rim', 'glass', 'gstrap', 'bridge')
    at = Vector((0.0, 0.008, 1.735))
    M = Euler((-0.10, 0.0, 0.0), 'XYZ').to_matrix()
    # Classic tapered truncated-cone Fez in deep crimson wool
    lathe([(.102, -.015), (.105, .005), (.092, .085), (.082, .135), (.072, .142), (.001, .145)], at, 'fez_body', MATS['scarf_crimson'], M, sq=(0.98, 1.08), seg=36)
    # Braided gold crown button & hanging silk tassel over right temple
    ball(at + M @ Vector((0.0, 0.0, 0.148)), 0.012, MATS['brass'], name='fez_btn')
    pts_t = [
        at + M @ Vector((0.0, 0.0, 0.148)),
        at + M @ Vector((-0.055, 0.010, 0.142)),
        at + M @ Vector((-0.095, 0.012, 0.105)),
        at + M @ Vector((-0.108, 0.010, 0.020)),
        at + M @ Vector((-0.112, 0.008, -0.035)),
    ]
    tube_along(pts_t, [0.005, 0.006, 0.007, 0.011, 0.016], 'fez_tassel', MATS['brass'], seg=10)
    # Copper-rimmed scholar/artisan spectacles + saffron woven neck wrap
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = Vector((sx * 0.039, -0.141, 1.678))
        lathe([(.021, -.006), (.026, -.005), (.026, .008), (.021, .009)], p, f'fspec_r_{sx}', MATS['copper'], MF, seg=24)
        lathe([(.001, .002), (.021, .003), (.021, .006), (.001, .007)], p, f'fspec_g_{sx}', MATS['amber_vial'], MF, seg=24)
    tube_along([Vector((-0.016, -0.142, 1.680)), Vector((0.0, -0.145, 1.683)), Vector((0.016, -0.142, 1.680))], 0.0025, 'fspec_br', MATS['copper'], seg=8)
    lathe([(.088, -.045), (.084, .0), (.080, .052), (.082, .064)], Vector((0.0, 0.006, 1.555)), 'fface_scarf', MATS['scarf_ochre'], sq=(1.02, 1.06), seg=32)


# ==============================================================================
# Wave 5 — Natural Sculpted Human Faces + Heritage Hats Across All Map Cultures
# ==============================================================================
def add_natural_face(skin_key='warm', hair_key='dark', facial_hair=None, eye_col=(.12, .08, .05), hair_style='short'):
    """Builds a clean, seamless lofted 1890s human head & neck (zero lumpy spheres, zero uncanny eyeballs):
    warm subsurface human skin, smooth sculpted nose ridge, brow shadow, natural hair & period facial hair."""
    hide('head', 'wrap', 'cup', 'rim', 'glass', 'gstrap', 'bridge')
    skin_pal = {
        'fair':   ((.52, .35, .25), (.64, .46, .34)),
        'warm':   ((.43, .28, .19), (.55, .37, .26)),
        'olive':  ((.34, .22, .14), (.45, .30, .20)),
        'east':   ((.47, .34, .24), (.59, .44, .31)),
        'bronze': ((.21, .12, .07), (.30, .19, .12)),
    }
    hair_pal = {
        'dark':   ((.014, .011, .010), (.035, .028, .024)),
        'brown':  ((.055, .030, .015), (.120, .068, .035)),
        'grey':   ((.15, .14, .13), (.28, .26, .24)),
        'auburn': ((.12, .040, .016), (.23, .080, .034)),
    }
    ca, cb = skin_pal.get(skin_key, skin_pal['warm'])
    ha, hb = hair_pal.get(hair_key, hair_pal['dark'])
    m_skin = mat(f'Skin_{skin_key}', ca, cb, .58, edge=cb, bump=.03, fine=400)
    m_skin.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0.25
    m_skin.node_tree.nodes['Principled BSDF'].inputs['Subsurface Scale'].default_value = 0.012
    m_hair = mat(f'Hair_{hair_key}', ha, hb, .82, weave=True, fine=440, bump=.36)
    m_eye = mat(f'EyeDark_{skin_key}', (.018, .014, .012), (.040, .030, .024), .10, 0, bump=0)
    m_lip = mat(f'Lip_{skin_key}', (ca[0] * .78, ca[1] * .58, ca[2] * .54), (cb[0] * .84, cb[1] * .62, cb[2] * .58), .52, bump=.02)

    # 1. Clean single-mesh lofted anatomical head + jaw + neck with subtle integrated nose bridge & eye hollows!
    # Vertical rings from base of neck (z=1.50) to crown (z=1.815)
    # Each ring: (z, rx, ry_front, ry_back, nose_bump, eye_indent, y_shift)
    rings = [
        (1.500, 0.068, 0.068, 0.068, 0.000, 0.000, 0.010),
        (1.545, 0.064, 0.066, 0.066, 0.000, 0.000, 0.010),
        (1.572, 0.056, 0.088, 0.064, 0.000, 0.000, 0.002),  # underside of chin
        (1.592, 0.068, 0.104, 0.072, 0.000, 0.000, 0.000),  # chin & jaw
        (1.615, 0.078, 0.108, 0.082, 0.002, 0.000, 0.000),  # mouth/jawline
        (1.640, 0.085, 0.110, 0.092, 0.025, 0.000, 0.002),  # sculpted nose tip + cheekbones
        (1.662, 0.089, 0.108, 0.100, 0.017, 0.005, 0.004),  # mid-nose + lower orbit
        (1.680, 0.091, 0.106, 0.106, 0.009, 0.011, 0.006),  # eye sockets
        (1.700, 0.094, 0.114, 0.110, 0.005, 0.000, 0.008),  # brow ridge
        (1.726, 0.095, 0.108, 0.114, 0.000, 0.000, 0.010),  # forehead
        (1.758, 0.089, 0.098, 0.108, 0.000, 0.000, 0.012),  # upper skull
        (1.786, 0.068, 0.074, 0.084, 0.000, 0.000, 0.012),  # crown
        (1.806, 0.004, 0.004, 0.004, 0.000, 0.000, 0.012),  # apex
    ]
    seg = 48
    R = []
    for z, rx, ry_f, ry_b, nose_b, eye_in, y_sh in rings:
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            # a=0 is +X, a=-pi/2 (3pi/2) is FRONT (-Y), a=pi/2 is BACK (+Y)
            ca_, sa_ = math.cos(a), math.sin(a)
            ry = ry_f if sa_ < 0 else ry_b
            x = ca_ * rx
            y = y_sh + sa_ * ry
            if sa_ < -0.2:
                # Angle from front centerline (-Y)
                ang = math.atan2(x, -y)
                # Subtle smooth nose ridge centered at ang=0
                if nose_b > 0:
                    y -= nose_b * math.exp(-((ang / 0.16) ** 2))
                # Gentle natural orbital hollows at ang = +-0.34 rad
                if eye_in > 0:
                    y += eye_in * (math.exp(-(((ang - 0.34) / 0.14) ** 2)) + math.exp(-(((ang + 0.34) / 0.14) ** 2)))
            row.append(Vector((x, y, z)))
        R.append(row)
    head_obj = rows_mesh(R, 'nf_head', m_skin, closed=True, cap_ends=True)
    sub = head_obj.modifiers.new('sub', 'SUBSURF')
    sub.levels = sub.render_levels = 2
    bpy.ops.object.select_all(action='DESELECT')
    head_obj.select_set(True)
    C.view_layer.objects.active = head_obj
    bpy.ops.object.modifier_apply(modifier='sub')

    # Clean natural ears flush against the sides of the head
    for sx in (-1, 1):
        ball(Vector((sx * 0.088, 0.014, 1.662)), 0.022, m_skin, sc_=(0.35, 0.68, 1.25), name=f'nf_ear_{sx}')

    # Build BVH of our clean sculpted head so brows, eyes, hair & beards sit flush with ZERO floating gaps!
    deps = C.evaluated_depsgraph_get()
    eo = head_obj.evaluated_get(deps)
    me_e = eo.to_mesh()
    H = BVHTree.FromPolygons([head_obj.matrix_world @ v.co for v in me_e.vertices], [[i for i in p.vertices] for p in me_e.polygons])
    eo.to_mesh_clear()

    def on_h(x, y_from, z, push=0.002):
        d = Vector((0.0, 1.0, 0.0)) if y_from < 0 else Vector((0.0, -1.0, 0.0))
        hit = H.ray_cast(Vector((x, y_from, z)), d)
        return (hit[0] + hit[1] * push) if hit[0] else Vector((x, -0.100 if y_from < 0 else 0.095, z))

    # Refined, natural almond eyes + sculpted eyebrows (calm, grounded, zero bug-eyes!)
    for sx in (-1, 1):
        ec = on_h(sx * 0.032, -0.35, 1.676, 0.001)
        ball(ec, 0.0085, m_eye, sc_=(1.25, 0.45, 0.68), name=f'nf_eye_{sx}')
        pts_b = [on_h(sx * 0.015, -0.35, 1.693, 0.002), on_h(sx * 0.033, -0.35, 1.697, 0.002), on_h(sx * 0.052, -0.35, 1.692, 0.002)]
        tube_along(pts_b, [0.0032, 0.0040, 0.0022], f'nf_brow_{sx}', m_hair, seg=8)

    # Subtle natural mouth line
    pts_m0 = [on_h(-0.020, -0.35, 1.612, 0.001), on_h(0.0, -0.35, 1.613, 0.002), on_h(0.020, -0.35, 1.612, 0.001)]
    tube_along(pts_m0, [0.0022, 0.0038, 0.0022], 'nf_mouth', m_lip, seg=8)

    # Smooth contoured 1890s hair cap hugging back & sides of skull beneath hat
    R_h = []
    seg_h = 36
    for k in range(10):
        t = k / 9.0
        z = 1.628 + 0.175 * t
        row = []
        for i in range(seg_h):
            a = -math.pi * 0.56 + math.pi * 1.12 * (i / (seg_h - 1))
            d = Vector((math.sin(a), math.cos(a), 0.0))
            hit = H.ray_cast(Vector((0.0, 0.008, z)) + d * 0.35, -d)
            row.append((hit[0] + hit[1] * 0.005) if hit[0] else Vector((math.sin(a) * 0.095, math.cos(a) * 0.095, z)))
        R_h.append(row)
    hair_shell = rows_mesh(R_h, 'nf_hair', m_hair, closed=False)
    thick(hair_shell, 0.006, lv=1, off=1.0)
    if hair_style == 'bun':
        ball(on_h(0.0, 0.35, 1.662, 0.018), 0.034, m_hair, sc_=(1.05, 0.80, 1.05), name='nf_bun')
    elif hair_style == 'wavy':
        for sx in (-1, 1):
            ball(on_h(sx * 0.078, 0.35, 1.628, 0.014), 0.024, m_hair, sc_=(0.70, 1.05, 1.30), name=f'nf_wave_{sx}')

    # Authentic 1890s Facial Hair fitted smoothly onto the lofted jaw & upper lip
    if facial_hair in ('handlebar', 'beard', 'goatee'):
        for sx in (-1, 1):
            pts_m = [
                on_h(0.0, -0.35, 1.622, 0.004),
                on_h(sx * 0.017, -0.35, 1.620, 0.004),
                on_h(sx * 0.035, -0.35, 1.613 if facial_hair != 'handlebar' else 1.616, 0.005),
            ]
            if facial_hair == 'handlebar':
                pts_m.append(pts_m[-1] + Vector((sx * 0.015, 0.004, 0.007)))
            r_m = [0.0062, 0.0072, 0.0050] + ([0.0028] if facial_hair == 'handlebar' else [])
            tube_along(pts_m, r_m, f'nf_stache_{sx}', m_hair, seg=10)
    if facial_hair == 'goatee':
        ball(on_h(0.0, -0.35, 1.590, 0.004), 0.022, m_hair, sc_=(1.05, 0.65, 1.12), name='nf_goatee')
    elif facial_hair == 'beard':
        R_b = []
        for k in range(7):
            t = k / 6.0
            z = 1.572 + 0.068 * t
            row = []
            for i in range(22):
                a = -math.pi * 0.54 + math.pi * 1.08 * (i / 21.0)
                d = Vector((math.sin(a), -math.cos(a), 0.0))
                hit = H.ray_cast(Vector((0.0, -0.01, z)) + d * 0.35, -d)
                p = (hit[0] + hit[1] * (0.011 - 0.005 * t)) if hit[0] else Vector((math.sin(a) * 0.08, -0.09, z))
                row.append(p)
            R_b.append(row)
        beard = rows_mesh(R_b, 'nf_beard', m_hair, closed=False)
        thick(beard, 0.007, lv=1, off=1.0)


def add_tyrolean_hat(felt_mat, band_mat):
    """Hanseatic Cooper (German Quarter): natural 1890s pinched Tyrolean wool hat with braided cord & brass guild badge."""
    hide('hood')
    at = Vector((0.0, -0.004, 1.734))
    M = Euler((-0.10, 0.0, 0.0), 'XYZ').to_matrix()
    lathe([(.106, -.016), (.114, .008), (.104, .062), (.078, .112), (.046, .122), (.001, .112)], at, 'tyr_crown', felt_mat, M, sq=(1.04, 1.28), seg=36)
    # Tapered Tyrolean brim: dips down cleanly over brow, turns sharply up in back!
    R = []
    seg = 48
    for k in range(7):
        t = k / 6.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            rx = 0.110 + 0.058 * t
            ry = 0.138 + 0.068 * t
            z = -0.008 - 0.024 * max(0.0, -sa) * t + 0.038 * max(0.0, sa) * (t ** 1.3)
            row.append(at + M @ Vector((ca * rx, sa * ry, z)))
        R.append(row)
    brim = rows_mesh(R, 'tyr_brim', felt_mat, closed=True)
    thick(brim, 0.0045, lv=1, off=1.0)
    # Braided crimson-and-brass hat cord + side guild feather pin!
    lathe([(.112, -.002), (.118, .004), (.118, .020), (.112, .024)], at, 'tyr_cord', band_mat, M, sq=(1.04, 1.28), seg=36)
    pts_f = [at + M @ Vector((0.108, -0.02, 0.015)), at + M @ Vector((0.124, -0.01, 0.085)), at + M @ Vector((0.130, 0.01, 0.155))]
    tube_along(pts_f, [0.006, 0.011, 0.003], 'tyr_feather', MATS['ivory_silk'], seg=8)
    ball(at + M @ Vector((0.114, -0.025, 0.016)), 0.012, MATS['brass'], sc_=(0.4, 1.1, 1.1), name='tyr_pin')


def add_canton_silk_cap():
    """Canton Lantern Keeper (Chinatown Quarter): authentic 1890s round black-and-vermilion silk scholar cap with jade button."""
    hide('hood')
    at = Vector((0.0, -0.008, 1.724))
    M = Euler((-0.08, 0.0, 0.0), 'XYZ').to_matrix()
    lathe([(.110, -.018), (.115, .012), (.108, .056), (.082, .088), (.038, .102), (.001, .106)], at, 'csc_dome', MATS['felt_dark'], M, sq=(1.04, 1.28), seg=36)
    lathe([(.113, -.018), (.120, -.012), (.120, .018), (.113, .022)], at, 'csc_band', MATS['scarf_crimson'], M, sq=(1.04, 1.28), seg=36)
    ball(at + M @ Vector((0.0, 0.0, 0.110)), 0.015, MATS['green_lens'], name='csc_jadebtn')
    lathe([(.082, -.035), (.078, .0), (.075, .042), (.075, .052)], Vector((0.0, 0.008, 1.548)), 'csc_collar', MATS['scarf_crimson'], sq=(1.02, 1.06), seg=32)


def add_open_boater_hat():
    """Venetian Boatman (Italian Canal Quarter): natural straw boater with crimson ribbon — NO goggles, open face!"""
    hide('hood')
    at = Vector((0.0, 0.010, 1.738))
    M = Euler((-0.11, 0.05, 0.0), 'XYZ').to_matrix()
    lathe([(.100, -.010), (.105, .002), (.103, .070), (.096, .076), (.001, .078)], at, 'vhat_crown', MATS['hemp_rope'], M, sq=(0.98, 1.08), seg=40)
    lathe([(.100, -.004), (.190, -.006), (.193, .002), (.190, .008), (.100, .006)], at, 'vhat_brim', MATS['hemp_rope'], M, sq=(0.98, 1.08), seg=40)
    lathe([(.105, .004), (.109, .006), (.109, .032), (.105, .034)], at, 'vhat_band', MATS['scarf_crimson'], M, sq=(0.98, 1.08), seg=40)
    for k, dy in enumerate((0.018, 0.042)):
        pts = [at + M @ Vector((-0.106, dy, 0.012)), at + M @ Vector((-0.142, dy + 0.02, -0.055)), at + M @ Vector((-0.156, dy + 0.03, -0.140))]
        tube_along(pts, 0.008, f'vhat_tail_{k}', MATS['scarf_crimson'], seg=8)
    lathe([(.084, -.040), (.080, .0), (.076, .044), (.078, .054)], Vector((0.0, 0.008, 1.545)), 'vface_scarf', MATS['ivory_silk'], sq=(1.02, 1.06), seg=32)


def add_open_fez_hat():
    """Levantine Spice Merchant (Ottoman Bazaar Quarter): authentic crimson velvet Fez with gold tassel!"""
    hide('hood')
    at = Vector((0.0, -0.008, 1.720))
    M = Euler((-0.08, 0.0, 0.0), 'XYZ').to_matrix()
    lathe([(.110, -.015), (.114, .005), (.100, .082), (.088, .134), (.076, .140), (.001, .144)], at, 'fez_body', MATS['scarf_crimson'], M, sq=(1.04, 1.28), seg=36)
    ball(at + M @ Vector((0.0, 0.0, 0.147)), 0.012, MATS['brass'], name='fez_btn')
    pts_t = [
        at + M @ Vector((0.0, 0.0, 0.147)),
        at + M @ Vector((-0.062, 0.010, 0.142)),
        at + M @ Vector((-0.106, 0.012, 0.102)),
        at + M @ Vector((-0.120, 0.010, 0.020)),
        at + M @ Vector((-0.124, 0.008, -0.032)),
    ]
    tube_along(pts_t, [0.005, 0.006, 0.007, 0.011, 0.015], 'fez_tassel', MATS['brass'], seg=10)
    lathe([(.084, -.040), (.080, .0), (.076, .042), (.078, .052)], Vector((0.0, 0.008, 1.545)), 'fface_scarf', MATS['scarf_ochre'], sq=(1.02, 1.06), seg=32)


def add_open_marshal_badge(cravat_mat):
    """Acropolis / Frontier Marshal: natural open face + ivory silk cravat + 6-point brass Marshal Star on chest (NO mask/goggles!)."""
    lathe([(.084, -.040), (.080, .0), (.076, .044), (.078, .054)], Vector((0.0, 0.008, 1.545)), 'mface_cravat', cravat_mat, sq=(1.02, 1.06), seg=32)
    ball(Vector((0.0, -0.106, 1.560)), 0.026, cravat_mat, sc_=(1.22, 0.70, 1.12), name='mface_knot')
    ball(Vector((0.0, -0.116, 1.518)), 0.034, cravat_mat, sc_=(1.08, 0.44, 1.40), name='mface_drape')
    ball(Vector((0.0, -0.126, 1.560)), 0.008, MATS['brass'], name='mface_pin')
    T = trunk_bvh('coat', 'cape')
    hit = T.ray_cast(Vector((0.092, -0.55, 1.38)), Vector((0.0, 1.0, 0.0)))
    if hit[0]:
        bp = hit[0] + hit[1] * 0.012
        MF = hit[1].to_track_quat('Z', 'Y').to_matrix()
        lathe([(.020, -.003), (.026, -.002), (.026, .004), (.020, .005)], bp, 'mbadge_ring', MATS['brass'], MF, seg=24)
        for i in range(6):
            a = math.tau * i / 6.0
            p1 = bp + MF @ Vector((math.cos(a) * 0.006, math.sin(a) * 0.006, 0.003))
            p2 = bp + MF @ Vector((math.cos(a) * 0.032, math.sin(a) * 0.032, 0.002))
            tube_along([p1, p2], [0.006, 0.002], f'mbadge_ray_{i}', MATS['brass'], seg=6)
            ball(p2, 0.0045, MATS['brass'], name=f'mbadge_tip_{i}')
        ball(bp + MF @ Vector((0, 0, 0.004)), 0.010, MATS['copper'], sc_=(1, 1, 0.45), name='mbadge_center')


# ==============================================================================
# Wave 6 — CAMPAIGN_DESIGN.md Named Allies, Main Villain & Street Crew Cast
# ==============================================================================
def add_open_fire_chief_helmet():
    """Captain Vane (Ally, Contract C3): 1890s polished-brass Fire Chief helmet resting cleanly above an open natural face + hip speaking-trumpet."""
    hide('hood')
    at = Vector((0.0, 0.012, 1.732))
    M = Euler((-0.10, 0.0, 0.0), 'XYZ').to_matrix()
    # Polished brass domed crown + sculpted high dorsal comb
    lathe([(.100, -.010), (.106, .016), (.104, .062), (.084, .106), (.046, .128), (.001, .136)], at, 'vane_dome', MATS['brass'], M, sq=(0.98, 1.12), seg=40)
    # High brass crest comb along centerline
    pts_c = [at + M @ Vector((0.0, -0.095 + 0.195 * (i / 10.0), 0.068 + 0.096 * math.sin(math.pi * (i / 10.0)))) for i in range(11)]
    tube_along(pts_c, [0.008 + 0.012 * math.sin(math.pi * (i / 10.0)) for i in range(11)], 'vane_comb', MATS['brass'], seg=10)
    # Sweeping brass brim (short upturned brow visor + long rear neck-guard)
    R = []
    seg = 48
    for k in range(7):
        t = k / 6.0
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            ext = (0.048 * max(0.0, -sa) + 0.088 * max(0.0, sa) ** 1.2 + 0.040 * abs(ca)) * t
            z = -0.006 + 0.018 * max(0.0, -sa) * t - 0.072 * max(0.0, sa) * (t ** 1.3)
            row.append(at + M @ Vector((ca * (0.102 + ext), sa * (0.114 + ext), z)))
        R.append(row)
    brim = rows_mesh(R, 'vane_brim', MATS['brass'], closed=True)
    thick(brim, 0.004, lv=1, off=1.0)
    # Front crimson-enamel Chief badge shield
    ball(at + M @ Vector((0.0, -0.116, 0.048)), 0.024, MATS['scarf_crimson'], sc_=(0.95, 0.30, 1.18), name='vane_shield')
    # Brass fire-chief speaking-trumpet slung visibly at left hip!
    MT = Euler((0.28, 0.16, 0.0), 'XYZ').to_matrix()
    lathe([(.001, -.14), (.014, -.13), (.020, .02), (.046, .14), (.054, .16), (.048, .165), (.016, .02)],
          Vector((0.235, -0.075, 0.89)), 'vane_trumpet', MATS['brass'], MT, seg=24)


def add_fire_axe():
    """Captain Vane: 1890s hickory-and-forged-iron Fireman's Axe & Valve-Wrench held in right hand."""
    h, ax, M = _hand_grip()
    lathe([(.001, -.28), (.018, -.27), (.017, .58), (.019, .62), (.001, .64)], h, 'faxe_haft', MATS['oak'], M, sq=(0.82, 1.20), seg=14)
    hc = h + M @ Vector((0.0, 0.0, 0.56))
    # Forged iron axe blade forward (-Y) + brass valve-pick spike rear (+Y)
    box_mesh('faxe_sock', (0.036, 0.068, 0.078), hc, MATS['iron'], M.to_4x4(), bev=0.004)
    box_mesh('faxe_blade', (0.012, 0.125, 0.115), hc + M @ Vector((0.0, -0.088, 0.0)), MATS['iron'], M.to_4x4(), bev=0.003)
    pts_pk = [hc + M @ Vector((0.0, 0.030, 0.010)), hc + M @ Vector((0.0, 0.125, -0.018))]
    tube_along(pts_pk, [0.016, 0.004], 'faxe_pick', MATS['brass'], seg=8)


def add_odo_engineer_cap_and_specs():
    """Bellwright Odo (Ally, Contract C5): worn leather peaked cap + delicate brass reading spectacles over natural warm face."""
    hide('hood')
    at = Vector((0.0, 0.012, 1.734))
    M = Euler((-0.08, 0.0, 0.0), 'XYZ').to_matrix()
    # Soft rounded 1890s master-engineer's peaked flat cap
    lathe([(.100, -.012), (.112, .016), (.116, .048), (.098, .076), (.052, .092), (.001, .096)], at, 'odo_cap', MATS['felt_slate'], M, sq=(1.04, 1.15), seg=36)
    # Glossy leather front peak visor
    R = []
    seg = 22
    for k in range(5):
        t = k / 4.0
        row = []
        for i in range(seg):
            a = -math.pi * 0.88 + math.pi * 0.76 * (i / (seg - 1))
            ca, sa = math.cos(a), math.sin(a)
            ext = 0.068 * t * (0.4 + 0.6 * max(0.0, -sa))
            row.append(at + M @ Vector((ca * (0.102 + ext * 0.45), sa * (0.114 + ext), -0.006 - 0.018 * t)))
        R.append(row)
    vis = rows_mesh(R, 'odo_visor', MATS['visor_gloss'], closed=False)
    thick(vis, 0.004, lv=1, off=1.0)
    # Delicate round clear-glass brass spectacles resting cleanly over Odo's eyes!
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = Vector((sx * 0.034, -0.118, 1.676))
        lathe([(.017, -.003), (.020, -.002), (.020, .004), (.017, .005)], p, f'odo_spec_{sx}', MATS['brass'], MF, seg=24)
        pts_arm = [Vector((sx * 0.054, -0.115, 1.678)), Vector((sx * 0.088, -0.045, 1.678)), Vector((sx * 0.088, 0.015, 1.668))]
        tube_along(pts_arm, 0.002, f'odo_sarm_{sx}', MATS['brass'], seg=6)
    tube_along([Vector((-0.015, -0.120, 1.679)), Vector((0.0, -0.123, 1.682)), Vector((0.015, -0.120, 1.679))], 0.002, 'odo_sbr', MATS['brass'], seg=6)


def add_elder_lin_astrolabe():
    """Elder Lin (Ally, Contract C1 Silk & Smoke): carved brass Celestial Astrolabe Sphere held in right hand + scholar scroll tube."""
    h, ax, M = _hand_grip()
    # Carved hardwood handle + nested brass armillary/astrolabe rings!
    lathe([(.001, -.10), (.015, -.095), (.015, .14), (.022, .16), (.001, .17)], h, 'elin_haft', MATS['oak'], M, seg=14)
    c = h + M @ Vector((0.0, 0.0, 0.27))
    for k, rot in enumerate((Euler((0, 0, 0)), Euler((0, math.pi * 0.5, 0)), Euler((math.pi * 0.35, 0.4, 0.2)))):
        MR = M @ rot.to_matrix()
        pts = [c + MR @ Vector((math.cos(math.tau * i / 28) * (0.098 - 0.012 * k), math.sin(math.tau * i / 28) * (0.098 - 0.012 * k), 0.0)) for i in range(28)]
        tube_along(pts, 0.0065, f'elin_ring_{k}', MATS['brass'] if k < 2 else MATS['copper'], seg=8, closed_loop=True)
    ball(c, 0.022, MATS['lantern_glow'], name='elin_core')


def add_reckoner_hat_and_collar():
    """The Reckoner (Main Villain — Overseer Mastermind): tall Victorian black silk top hat, upturned crimson-lined storm collar & gold pince-nez."""
    hide('hood')
    at = Vector((0.0, 0.010, 1.734))
    M = Euler((-0.08, 0.0, 0.0), 'XYZ').to_matrix()
    # Sleek tall Victorian stovepipe top hat with oxblood silk band
    lathe([(.100, -.012), (.102, .012), (.098, .095), (.106, .175), (.104, .184), (.001, .186)], at, 'reck_crown', MATS['felt_dark'], M, sq=(0.98, 1.10), seg=40)
    lathe([(.100, -.006), (.158, -.002), (.166, .010), (.160, .016), (.100, .006)], at, 'reck_brim', MATS['felt_dark'], M, sq=(0.98, 1.10), seg=40)
    lathe([(.102, .004), (.106, .006), (.106, .034), (.101, .036)], at, 'reck_band', MATS['scarf_crimson'], M, sq=(0.98, 1.10), seg=40)
    # High ominous upturned black storm collar framing the jaw cleanly below the mouth
    lathe([(.108, -.055), (.106, -.010), (.114, .032), (.124, .062)], Vector((0.0, 0.012, 1.525)), 'reck_collar', MATS['felt_dark'], sq=(1.04, 1.12), seg=36)
    # Sharp gold-rimmed smoked pince-nez spectacles with brass monocle chain!
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = Vector((sx * 0.037, -0.128, 1.672))
        lathe([(.017, -.004), (.021, -.003), (.021, .005), (.017, .006)], p, f'reck_spec_{sx}', MATS['brass'], MF, seg=24)
        lathe([(.001, .001), (.017, .002), (.017, .004), (.001, .005)], p, f'reck_lens_{sx}', MATS['vis_smoked'], MF, seg=24)
    tube_along([Vector((-0.017, -0.130, 1.675)), Vector((0.0, -0.134, 1.680)), Vector((0.017, -0.130, 1.675))], 0.0022, 'reck_br', MATS['brass'], seg=8)
    pts_ch = [Vector((-0.058, -0.124, 1.670)), Vector((-0.074, -0.104, 1.615)), Vector((-0.070, -0.094, 1.545))]
    tube_along(pts_ch, 0.0018, 'reck_chain', MATS['brass'], seg=6)


def add_reckoner_sword_cane():
    """The Reckoner: ebony-and-burnished-brass Victorian Sword-Cane held in right hand."""
    h, ax, M = _hand_grip()
    lathe([(.001, -.74), (.010, -.73), (.014, .18), (.016, .20), (.001, .21)], h, 'rcane_shaft', MATS['felt_dark'], M, seg=14)
    lathe([(.001, -.76), (.011, -.75), (.011, -.69), (.001, -.68)], h, 'rcane_tip', MATS['brass'], M, seg=14)
    # Ornate sculpted brass raven/orb pommel knob
    ball(h + M @ Vector((0.0, 0.0, 0.225)), 0.028, MATS['brass'], sc_=(1.0, 1.35, 0.92), name='rcane_knob')


def add_bowery_flat_cap():
    """Iron Bowery Plug-Ugly (Street Gang): classic 1890s Five Points tweed flat newsboy cap tilted slightly low + crimson street rag."""
    hide('hood')
    at = Vector((0.0, 0.014, 1.734))
    M = Euler((-0.14, 0.07, 0.0), 'XYZ').to_matrix()
    # Baggy 8-panel tweed newsboy cap overhanging slightly forward
    lathe([(.100, -.010), (.118, .018), (.124, .048), (.106, .072), (.052, .084), (.001, .086)], at + M @ Vector((0.0, -0.010, 0.0)), 'bcap_crown', MATS['soot_wool'], M, sq=(1.06, 1.18), seg=36)
    ball(at + M @ Vector((0.0, -0.010, 0.088)), 0.010, MATS['brass'], sc_=(1.0, 1.0, 0.45), name='bcap_btn')
    R = []
    seg = 22
    for k in range(5):
        t = k / 4.0
        row = []
        for i in range(seg):
            a = -math.pi * 0.88 + math.pi * 0.76 * (i / (seg - 1))
            ca, sa = math.cos(a), math.sin(a)
            ext = 0.058 * t * (0.4 + 0.6 * max(0.0, -sa))
            row.append(at + M @ Vector((ca * (0.100 + ext * 0.45), sa * (0.112 + ext), -0.008 - 0.016 * t)))
        R.append(row)
    vis = rows_mesh(R, 'bcap_visor', MATS['soot_wool'], closed=False)
    thick(vis, 0.004, lv=1, off=1.0)
    # Knotted crimson street-crew neckerchief around throat
    lathe([(.084, -.035), (.080, .0), (.076, .038), (.078, .048)], Vector((0.0, 0.008, 1.545)), 'bcap_rag', MATS['scarf_crimson'], sq=(1.02, 1.06), seg=32)


# ==============================================================================
# Wave 7 — Remaining CAMPAIGN_DESIGN.md Named Allies + Rival Syndicate Bosses
# ==============================================================================
def add_ada_hair_and_goggles():
    """Ada Spark (Ally — Guild Aether-Artificer): bareheaded sculpted auburn hair crown + braided bun + brass inventor goggles resting UP on forehead."""
    hide('hood')
    m_aub = mat('AdaHairAuburn', (.12, .040, .016), (.24, .084, .036), .80, weave=True, fine=440, bump=.36)
    at = Vector((0.0, 0.012, 1.725))
    M = Euler((-0.08, 0.0, 0.0), 'XYZ').to_matrix()
    # Soft sculpted auburn hair crown parting gently at brow + low braided bun at nape
    lathe([(.098, -.016), (.106, .014), (.102, .052), (.078, .082), (.038, .094), (.001, .096)], at, 'ada_haircrown', m_aub, M, sq=(1.00, 1.12), seg=36)
    for sx in (-1, 1):
        ball(Vector((sx * 0.086, -0.025, 1.712)), 0.036, m_aub, sc_=(0.62, 1.15, 1.05), name=f'ada_bang_{sx}')
    ball(Vector((0.0, 0.118, 1.662)), 0.044, m_aub, sc_=(1.08, 0.85, 1.02), name='ada_bun')
    # Leather strap + twin brass inventor goggles pushed UP onto forehead (open face!)
    lathe([(.104, -.010), (.110, -.008), (.110, .014), (.104, .016)], Vector((0.0, 0.010, 1.744)), 'ada_gstrap', MATS['saddle'], M, sq=(1.02, 1.12), seg=36)
    MF = Euler((math.pi * 0.44, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = Vector((sx * 0.036, -0.108, 1.748))
        lathe([(.018, -.010), (.024, -.008), (.024, .012), (.018, .014)], p, f'ada_gcup_{sx}', MATS['brass'], MF, seg=24)
        lathe([(.001, .006), (.018, .008), (.018, .011), (.001, .012)], p, f'ada_glens_{sx}', MATS['amber_vial'], MF, seg=24)
    tube_along([Vector((-0.014, -0.114, 1.750)), Vector((0.0, -0.118, 1.753)), Vector((0.014, -0.114, 1.750))], 0.004, 'ada_gbr', MATS['brass'], seg=8)


def add_arc_wrench():
    """Ada Spark: heavy 1890s brass-and-forged-iron Aether Arc-Wrench with warm glowing coil core in right hand."""
    h, ax, M = _hand_grip()
    lathe([(.001, -.22), (.017, -.21), (.017, .42), (.021, .45), (.001, .47)], h, 'awrn_haft', MATS['oak'], M, seg=14)
    hc = h + M @ Vector((0.0, 0.0, 0.48))
    box_mesh('awrn_head', (0.044, 0.125, 0.088), hc, MATS['brass'], M.to_4x4(), bev=0.005)
    for dy in (-0.042, 0.042):
        box_mesh(f'awrn_jaw_{int(dy * 100)}', (0.034, 0.026, 0.095), hc + M @ Vector((0.0, dy, 0.072)), MATS['iron'], M.to_4x4(), bev=0.004)
    # Warm glowing amber resonance core nested between the jaws
    ball(hc + M @ Vector((0.0, 0.0, 0.068)), 0.024, MATS['lantern_glow'], name='awrn_core')


def add_riley_radio_cap():
    """Riley (Ally — Radio Scout): tilted olive courier cap + single-ear brass radio receiver & thin whip aerial."""
    hide('hood')
    at = Vector((0.0, 0.014, 1.734))
    M = Euler((-0.12, -0.06, 0.0), 'XYZ').to_matrix()
    lathe([(.100, -.010), (.112, .016), (.115, .048), (.096, .072), (.046, .086), (.001, .088)], at, 'ril_cap', MATS['felt_olive'], M, sq=(1.03, 1.15), seg=36)
    R = []
    seg = 22
    for k in range(5):
        t = k / 4.0
        row = []
        for i in range(seg):
            a = -math.pi * 0.88 + math.pi * 0.76 * (i / (seg - 1))
            ca, sa = math.cos(a), math.sin(a)
            ext = 0.064 * t * (0.4 + 0.6 * max(0.0, -sa))
            row.append(at + M @ Vector((ca * (0.100 + ext * 0.45), sa * (0.112 + ext), -0.006 - 0.016 * t)))
        R.append(row)
    vis = rows_mesh(R, 'ril_visor', MATS['saddle'], closed=False)
    thick(vis, 0.004, lv=1, off=1.0)
    # Brass radio ear-cup over left ear + curved brass headband + slender vertical whip aerial!
    ME = Euler((0.0, math.pi * 0.5, 0.0), 'XYZ').to_matrix()
    ep = Vector((0.102, 0.014, 1.664))
    lathe([(.024, -.010), (.028, -.006), (.028, .014), (.022, .018), (.001, .019)], ep, 'ril_earcup', MATS['brass'], ME, seg=20)
    pts_ant = [ep + Vector((0.016, 0.0, 0.010)), ep + Vector((0.022, 0.008, 0.245)), ep + Vector((0.024, 0.012, 0.340))]
    tube_along(pts_ant, [0.0045, 0.0028, 0.0018], 'ril_aerial', MATS['brass'], seg=8)
    ball(ep + Vector((0.024, 0.012, 0.345)), 0.006, MATS['copper'], name='ril_tip')
    # Scout ochre neckerchief tucked at throat
    lathe([(.084, -.035), (.080, .0), (.076, .038), (.078, .048)], Vector((0.0, 0.008, 1.545)), 'ril_scarf', MATS['scarf_ochre'], sq=(1.02, 1.06), seg=32)


def add_harbor_master_cap():
    """Harbor Master (Ally — Harbor Customs & Mooring Spire, Contract C4): 1890s Merchant-Marine Peaked Captain's Cap with gold braid & anchor crest."""
    hide('hood')
    at = Vector((0.0, 0.012, 1.734))
    M = Euler((-0.09, 0.0, 0.0), 'XYZ').to_matrix()
    # Classic flared 1890s navy captain's cap crown + black band + gold braid cord
    lathe([(.100, -.010), (.103, .022), (.124, .058), (.126, .078), (.085, .092), (.001, .095)], at, 'hmc_crown', MATS['navy_wool'], M, sq=(1.02, 1.14), seg=40)
    lathe([(.102, -.004), (.106, .0), (.106, .026), (.102, .028)], at, 'hmc_band', MATS['felt_dark'], M, sq=(1.02, 1.14), seg=40)
    # Glossy navy-black front visor peak
    R = []
    seg = 24
    for k in range(5):
        t = k / 4.0
        row = []
        for i in range(seg):
            a = -math.pi * 0.90 + math.pi * 0.80 * (i / (seg - 1))
            ca, sa = math.cos(a), math.sin(a)
            ext = 0.072 * t * (0.35 + 0.65 * max(0.0, -sa))
            row.append(at + M @ Vector((ca * (0.102 + ext * 0.45), sa * (0.114 + ext), -0.006 - 0.020 * t)))
        R.append(row)
    vis = rows_mesh(R, 'hmc_visor', MATS['visor_gloss'], closed=False)
    thick(vis, 0.004, lv=1, off=1.0)
    # Braided gold chin-cord across visor brow + brass anchor medallion!
    pts_cord = [at + M @ Vector((math.sin(a) * 0.106, -math.cos(a) * 0.118, 0.008)) for a in [(-1.05 + 2.10 * i / 12.0) for i in range(13)]]
    tube_along(pts_cord, 0.0055, 'hmc_cord', MATS['brass'], seg=8)
    ball(at + M @ Vector((0.0, -0.122, 0.044)), 0.019, MATS['brass'], sc_=(1.05, 0.35, 1.15), name='hmc_crest')


def add_harbor_spyglass_cane():
    """Harbor Master: gleaming extended brass nautical spyglass held in right hand."""
    h, ax, M = _hand_grip()
    lathe([(.001, -.12), (.020, -.11), (.022, .12), (.028, .13), (.030, .32), (.035, .33), (.036, .48), (.032, .49), (.001, .48)], h, 'hspy_tube', MATS['brass'], M, seg=24)
    lathe([(.024, -.06), (.025, .10)], h, 'hspy_wrap', MATS['saddle'], M, seg=24)
    lathe([(.001, .47), (.031, .48), (.031, .49), (.001, .495)], h, 'hspy_lens', MATS['amber_vial'], M, seg=24)


def add_tong_lacquer_hat():
    """Jade Lantern Tong Enforcer (Canton Syndicate): wide-brim dark lacquer bamboo hat pitched slightly back so natural eyes & mustache read clearly."""
    hide('hood')
    at = Vector((0.0, 0.016, 1.742))
    M = Euler((-0.14, 0.0, 0.0), 'XYZ').to_matrix()
    # Sleek dark charcoal-lacquer conical wide brim + crimson inner rim + jade crown knot
    lathe([(.245, -.026), (.235, -.018), (.165, .022), (.095, .068), (.035, .105), (.001, .114)], at, 'tong_hat', MATS['felt_dark'], M, sq=(1.02, 1.06), seg=44)
    lathe([(.104, -.006), (.112, .002), (.106, .022)], at, 'tong_band', MATS['scarf_crimson'], M, sq=(1.02, 1.06), seg=36)
    ball(at + M @ Vector((0.0, 0.0, 0.118)), 0.015, MATS['forest_lab'], sc_=(1.0, 1.0, 0.85), name='tong_jade')


def add_venetian_fedora():
    """La Mano d'Ambra Syndicate Boss (Venetian Canal): rakish dark velvet Borsalino fedora with saffron-amber band + brass monocular & chain."""
    hide('hood')
    at = Vector((0.0, 0.012, 1.734))
    M = Euler((-0.11, 0.10, 0.0), 'XYZ').to_matrix()
    # Sculpted pinched fedora crown + sweeping snap brim + saffron-amber silk band
    lathe([(.100, -.012), (.104, .022), (.095, .078), (.078, .114), (.042, .110), (.001, .106)], at, 'vfed_crown', MATS['felt_dark'], M, sq=(0.96, 1.12), seg=40)
    lathe([(.100, -.008), (.172, -.018), (.178, -.010), (.168, -.002), (.100, .004)], at, 'vfed_brim', MATS['felt_dark'], M, sq=(0.98, 1.12), seg=40)
    lathe([(.102, .002), (.107, .004), (.107, .030), (.101, .032)], at, 'vfed_band', MATS['scarf_ochre'], M, sq=(0.96, 1.12), seg=40)
    # Single gleaming amber-rimmed brass monocle at right eye (-X) + hanging gold chain!
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    mp = Vector((-0.034, -0.116, 1.676))
    lathe([(.017, -.004), (.021, -.003), (.021, .005), (.017, .006)], mp, 'vfed_mono', MATS['brass'], MF, seg=24)
    lathe([(.001, .001), (.017, .002), (.017, .004), (.001, .005)], mp, 'vfed_mlens', MATS['amber_vial'], MF, seg=24)
    pts_ch = [Vector((-0.055, -0.112, 1.674)), Vector((-0.072, -0.095, 1.612)), Vector((-0.068, -0.088, 1.540))]
    tube_along(pts_ch, 0.002, 'vfed_mchain', MATS['brass'], seg=6)


def add_dock_boss_bowler():
    """Black-Tar Stevedore Mob Boss (Harbor Quay): tough low-set charcoal bowler hat tilted sharp over one eye with brass band."""
    hide('hood')
    at = Vector((0.0, 0.012, 1.732))
    M = Euler((-0.10, -0.10, 0.0), 'XYZ').to_matrix()
    lathe([(.100, -.012), (.106, .016), (.104, .062), (.082, .098), (.042, .114), (.001, .118)], at, 'dbow_crown', MATS['felt_slate'], M, sq=(1.00, 1.12), seg=40)
    lathe([(.100, -.008), (.142, -.004), (.148, .012), (.142, .018), (.100, .004)], at, 'dbow_brim', MATS['felt_slate'], M, sq=(1.00, 1.12), seg=40)
    lathe([(.104, .002), (.108, .004), (.108, .024), (.103, .026)], at, 'dbow_band', MATS['brass'], M, sq=(1.00, 1.12), seg=40)


def add_dock_hook_cudgel():
    """Black-Tar Mob Boss: forged-iron stevedore bale-hook & heavy ash boarding cudgel held in right hand."""
    h, ax, M = _hand_grip()
    lathe([(.001, -.18), (.018, -.17), (.022, .40), (.028, .44), (.001, .46)], h, 'dhk_haft', MATS['oak'], M, seg=14)
    lathe([(.024, .34), (.030, .35), (.030, .43), (.024, .44)], h, 'dhk_collar', MATS['brass'], M, seg=14)
    # Wicked curved forged-iron cargo hook curving forward from cudgel head
    pts_h = [
        h + M @ Vector((0.0, 0.0, 0.44)),
        h + M @ Vector((0.0, -0.055, 0.54)),
        h + M @ Vector((0.0, -0.135, 0.56)),
        h + M @ Vector((0.0, -0.175, 0.49)),
        h + M @ Vector((0.0, -0.145, 0.42)),
    ]
    tube_along(pts_h, [0.018, 0.016, 0.014, 0.010, 0.003], 'dhk_hook', MATS['iron'], seg=10)


# ==============================================================================
# Wave 8 — Remaining 8-Quarter Syndicates & Noble House Patrician Cast
# ==============================================================================
def add_homburg_hat():
    """Rhenish Cellar Cartel Boss (Hanseatic Syndicate): crisp 1890s dark Homburg hat with curled silk-bound brim & gold band."""
    hide('hood')
    at = Vector((0.0, 0.012, 1.734))
    M = Euler((-0.09, -0.05, 0.0), 'XYZ').to_matrix()
    # Classic creased Homburg crown + sharply upturned pencil-curl brim + brass/ochre band
    lathe([(.100, -.012), (.104, .022), (.098, .082), (.082, .118), (.045, .114), (.001, .110)], at, 'hmb_crown', MATS['felt_olive'], M, sq=(0.96, 1.12), seg=40)
    lathe([(.100, -.008), (.154, -.010), (.164, .012), (.158, .020), (.100, .004)], at, 'hmb_brim', MATS['felt_olive'], M, sq=(0.98, 1.12), seg=40)
    lathe([(.102, .002), (.107, .004), (.107, .028), (.101, .030)], at, 'hmb_band', MATS['brass'], M, sq=(0.96, 1.12), seg=40)


def add_saffron_turban():
    """Saffron Ledger Consortium Broker (Levantine Syndicate): layered 1890s saffron-and-crimson silk turban wrap with brass medallion."""
    hide('hood')
    at = Vector((0.0, 0.014, 1.736))
    M = Euler((-0.07, 0.0, 0.0), 'XYZ').to_matrix()
    # Sculpted overlapping layered silk turban folds + crimson inner cap + front gold brooch
    lathe([(.100, -.010), (.124, .014), (.134, .052), (.124, .088), (.082, .112), (.001, .118)], at, 'sft_wrap', MATS['scarf_ochre'], M, sq=(1.04, 1.12), seg=40)
    lathe([(.102, -.004), (.128, .018), (.130, .038), (.110, .048)], at + M @ Vector((0.0, 0.0, 0.022)), 'sft_fold', MATS['oxblood'], M @ Euler((0.18, 0.14, 0.0)).to_matrix(), sq=(1.05, 1.10), seg=36)
    ball(at + M @ Vector((0.0, -0.148, 0.052)), 0.021, MATS['brass'], sc_=(0.95, 0.38, 1.18), name='sft_brooch')
    ball(at + M @ Vector((0.0, -0.155, 0.052)), 0.010, MATS['scarf_crimson'], sc_=(0.9, 0.32, 1.1), name='sft_gem')


def add_magistrate_hat_and_specs():
    """White Marble Ring Magistrate (Acropolis Syndicate): crisp 1890s Civic Bowler/Homburg + ivory judicial jabot cravat & half-moon gold spectacles."""
    hide('hood')
    at = Vector((0.0, 0.012, 1.734))
    M = Euler((-0.08, 0.0, 0.0), 'XYZ').to_matrix()
    lathe([(.100, -.012), (.106, .018), (.102, .072), (.084, .106), (.042, .120), (.001, .124)], at, 'mag_crown', MATS['felt_dark'], M, sq=(0.98, 1.12), seg=40)
    lathe([(.100, -.008), (.150, -.006), (.156, .012), (.148, .018), (.100, .004)], at, 'mag_brim', MATS['felt_dark'], M, sq=(0.98, 1.12), seg=40)
    lathe([(.104, .002), (.108, .004), (.108, .026), (.103, .028)], at, 'mag_band', MATS['ivory_silk'], M, sq=(0.98, 1.12), seg=40)
    # Crisp ivory judicial throat jabot cravat
    lathe([(.084, -.035), (.080, .0), (.076, .038), (.078, .048)], Vector((0.0, 0.008, 1.545)), 'mag_jabot', MATS['ivory_silk'], sq=(1.02, 1.06), seg=32)
    # Half-moon gold reading spectacles resting slightly low on nose
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = Vector((sx * 0.033, -0.118, 1.670))
        lathe([(.016, -.003), (.019, -.002), (.019, .004), (.016, .005)], p, f'mag_spec_{sx}', MATS['brass'], MF, seg=24)
    tube_along([Vector((-0.015, -0.120, 1.673)), Vector((0.0, -0.123, 1.676)), Vector((0.015, -0.120, 1.673))], 0.002, 'mag_sbr', MATS['brass'], seg=6)


def add_patrician_shako():
    """House Valerius Patrician Guard (Acropolis Noble House): 1890s polished dark-leather Civic Guard Shako Helmet with antique bronze laurel band & dome finial."""
    hide('hood')
    at = Vector((0.0, 0.012, 1.734))
    M = Euler((-0.08, 0.0, 0.0), 'XYZ').to_matrix()
    # Structured 1890s Civic Palace Guard tall shako-helm with bronze brow plate & low finial spike
    lathe([(.100, -.012), (.105, .018), (.102, .085), (.092, .128), (.045, .140), (.001, .144)], at, 'val_shako', MATS['felt_dark'], M, sq=(0.98, 1.10), seg=40)
    lathe([(.104, .002), (.110, .004), (.110, .030), (.103, .032)], at, 'val_band', MATS['brass'], M, sq=(0.98, 1.10), seg=40)
    # Glossy leather front visor peak
    R = []
    seg = 22
    for k in range(5):
        t = k / 4.0
        row = []
        for i in range(seg):
            a = -math.pi * 0.88 + math.pi * 0.76 * (i / (seg - 1))
            ca, sa = math.cos(a), math.sin(a)
            ext = 0.062 * t * (0.4 + 0.6 * max(0.0, -sa))
            row.append(at + M @ Vector((ca * (0.102 + ext * 0.45), sa * (0.112 + ext), -0.008 - 0.018 * t)))
        R.append(row)
    vis = rows_mesh(R, 'val_visor', MATS['visor_gloss'], closed=False)
    thick(vis, 0.004, lv=1, off=1.0)
    # Bronze Civic Crest medallion + tasteful 1890s helmet finial
    ball(at + M @ Vector((0.0, -0.114, 0.068)), 0.024, MATS['brass'], sc_=(1.0, 0.30, 1.25), name='val_crest')
    lathe([(.024, .138), (.014, .165), (.008, .208), (.001, .220)], at, 'val_finial', MATS['brass'], M, seg=18)


def add_brass_key_cap_and_ring():
    """Brass-Key Exchange Fixer (Underway Syndicate): dark subterranean railway-keeper cap + single brass appraiser loupe + hip ring of oversized brass vault keys!"""
    hide('hood')
    at = Vector((0.0, 0.012, 1.734))
    M = Euler((-0.10, 0.06, 0.0), 'XYZ').to_matrix()
    lathe([(.100, -.010), (.106, .022), (.118, .054), (.114, .076), (.072, .088), (.001, .090)], at, 'bkf_cap', MATS['soot_wool'], M, sq=(1.02, 1.14), seg=36)
    lathe([(.104, -.002), (.109, .0), (.109, .024), (.104, .026)], at, 'bkf_band', MATS['copper'], M, sq=(1.02, 1.14), seg=36)
    R = []
    seg = 22
    for k in range(5):
        t = k / 4.0
        row = []
        for i in range(seg):
            a = -math.pi * 0.88 + math.pi * 0.76 * (i / (seg - 1))
            ca, sa = math.cos(a), math.sin(a)
            ext = 0.066 * t * (0.4 + 0.6 * max(0.0, -sa))
            row.append(at + M @ Vector((ca * (0.102 + ext * 0.45), sa * (0.114 + ext), -0.006 - 0.018 * t)))
        R.append(row)
    vis = rows_mesh(R, 'bkf_visor', MATS['visor_gloss'], closed=False)
    thick(vis, 0.004, lv=1, off=1.0)
    # Single brass vault-appraiser magnifying loupe over left eye (+X)
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    lp = Vector((0.034, -0.118, 1.676))
    lathe([(.014, -.006), (.020, -.004), (.020, .016), (.014, .018)], lp, 'bkf_loupe', MATS['brass'], MF, seg=24)
    lathe([(.001, .010), (.014, .011), (.014, .014), (.001, .015)], lp, 'bkf_llens', MATS['amber_vial'], MF, seg=24)
    # Oversized antique Brass Vault Key-Ring hanging visibly at left hip!
    kp = Vector((0.228, -0.078, 0.905))
    pts_kr = [kp + Vector((math.cos(math.tau * i / 20) * 0.034, 0.0, math.sin(math.tau * i / 20) * 0.034)) for i in range(20)]
    tube_along(pts_kr, 0.0055, 'bkf_keyring', MATS['brass'], seg=8, closed_loop=True)
    for ki, ang in enumerate((-0.25, 0.05, 0.35)):
        kd = Vector((math.sin(ang) * 0.04, -0.012 * ki, -0.115))
        p0 = kp + Vector((0.0, 0.0, -0.030))
        p1 = p0 + kd
        tube_along([p0, p1], 0.0055, f'bkf_keyshaft_{ki}', MATS['brass'] if ki != 1 else MATS['copper'], seg=8)
        box_mesh(f'bkf_keybit_{ki}', (0.022, 0.008, 0.020), p1 + Vector((0.012, 0.0, 0.014)), MATS['brass'] if ki != 1 else MATS['copper'], bev=0.0015)


# ==============================================================================
# Wave 9 — AAA Sculpted Cultural Half-Masks & 4K-Cloth Sunken Vault Buried Stalker
# (Directly answers Phoenix's 'change face' & 'need better mask/face' bench notes:
#  zero smooth clay dolls, zero blank black voids — 100% 4K leather, carved stone,
#  Venetian ivory-gold filigree, hammered copper & stitched silk craftsmanship!)
# ==============================================================================
def _head_bvh():
    """Returns a BVHTree & ray-projection helper for the base rig head mesh so every mask & scarf hugs cleanly with ZERO clipping."""
    ho = O['head']
    deps = C.evaluated_depsgraph_get()
    eo = ho.evaluated_get(deps)
    me = eo.to_mesh()
    H = BVHTree.FromPolygons([ho.matrix_world @ v.co for v in me.vertices], [[i for i in p.vertices] for p in me.polygons])
    eo.to_mesh_clear()

    def proj(ang, z, push=0.009):
        # ang=0 is straight front (-Y), +-pi/2 are temples (+-X)
        d = Vector((math.sin(ang), -math.cos(ang), 0.0))
        ori = Vector((0.0, 0.005, z)) + d * 0.40
        hit = H.ray_cast(ori, -d)
        if hit[0]:
            return hit[0] + hit[1] * push
        return Vector((math.sin(ang) * 0.11, -math.cos(ang) * 0.145, z))

    return proj


def _sculpt_upper_domino_mask(prefix, mat_body, mat_trim, brow_flare=0.012):
    """Builds a BVH-fitted anatomical upper-face Venetian/Guild half-mask hugging cheekbones,
    nose bridge & brow ridge cleanly with zero base-head clipping."""
    proj = _head_bvh()
    R = []
    seg = 27
    for k in range(9):
        v = k / 8.0
        row = []
        for i in range(seg):
            u = (i / (seg - 1)) - 0.5
            ang = u * math.pi * 0.94
            nose_dip = -0.024 * math.exp(-((u / 0.10) ** 2)) * (1.0 - v)
            brow_arch = brow_flare * math.exp(-(((abs(u) - 0.24) / 0.14) ** 2)) * v
            wing_lift = 0.015 * (abs(u) ** 1.6) * v
            z = 1.630 + 0.082 * v + nose_dip + brow_arch + wing_lift
            ridge = 0.006 * math.exp(-((u / 0.08) ** 2)) * (1.0 - 0.3 * v)
            row.append(proj(ang, z, push=0.010 + ridge))
        R.append(row)
    msk = rows_mesh(R, f'{prefix}_mask', mat_body, closed=False)
    thick(msk, 0.005, lv=1, off=1.0)
    # Sculpted metallic brow filigree trim & central nasal crest ridge
    pts_brow = [R[-1][i] + Vector((0.0, -0.005, 0.002)) for i in range(2, seg - 2, 2)]
    tube_along(pts_brow, 0.0042, f'{prefix}_btrim', mat_trim, seg=8)
    pts_low = [R[0][i] + Vector((0.0, -0.004, -0.001)) for i in range(2, seg - 2, 2)]
    tube_along(pts_low, 0.0032, f'{prefix}_ltrim', mat_trim, seg=8)
    pts_nose = [proj(0.0, z, push=0.018) for z in (1.618, 1.648, 1.682, 1.714)]
    tube_along(pts_nose, [0.0042, 0.0058, 0.0048, 0.0032], f'{prefix}_nridge', mat_trim, seg=8)
    # Mask-tie leather straps sweeping cleanly around temples
    for sx in (-1, 1):
        pts_st = [proj(sx * a, 1.674, push=0.008) for a in (1.35, 1.75, 2.25, 2.75)]
        tube_along(pts_st, 0.0055, f'{prefix}_mstrap_{sx}', MATS['espresso'], seg=6)
    return proj


def _sculpt_lower_face_wrap(prefix, mat_main, mat_accent):
    """BVH-fitted pleated lower-face silk/leather scarf covering chin, mouth & jaw cleanly over the base head."""
    proj = _head_bvh()
    R = []
    seg = 36
    for k in range(10):
        v = k / 9.0
        z = 1.522 + 0.124 * v
        row = []
        for i in range(seg):
            ang = -math.pi + math.tau * (i / seg)
            # Subtle V-drape dip in front + woven cloth pleat ripples
            pleat = 0.0035 * math.sin(v * math.pi * 6.0)
            front_peak = 0.016 * max(0.0, math.cos(ang)) * v
            row.append(proj(ang, z + front_peak, push=0.013 + pleat))
        R.append(row)
    wrap = rows_mesh(R, f'{prefix}_lwrap', mat_main, closed=True)
    thick(wrap, 0.005, lv=1, off=1.0)
    # Accent folded silk/leather rim stripe along upper cheek-bridge
    pts_rim = [proj(-math.pi * 0.65 + math.pi * 1.30 * (i / 22.0), 1.632 + 0.014 * max(0.0, math.cos(-math.pi * 0.65 + math.pi * 1.30 * (i / 22.0))), push=0.019) for i in range(23)]
    tube_along(pts_rim, 0.0065, f'{prefix}_lband', mat_accent, seg=8)


def add_venetian_domino_mask():
    """Venetian Ferryman v2: authentic 1890s Venetian matte-ivory & antique-gold domino half-mask + oxblood silk chin-wrap + amber river spectacles."""
    hide('cup', 'rim', 'glass', 'gstrap', 'bridge', 'wrap')
    m_porc = mat('VenetianIvoryMask', (.58, .53, .44), (.76, .70, .59), .34, edge=(.84, .78, .66), bump=.06, fine=340)
    proj = _sculpt_upper_domino_mask('vmk', m_porc, MATS['brass'], brow_flare=0.016)
    _sculpt_lower_face_wrap('vmk', MATS['oxblood'], MATS['ivory_silk'])
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = proj(sx * 0.28, 1.674, push=0.018)
        lathe([(.018, -.005), (.023, -.004), (.023, .009), (.018, .010)], p, f'vmk_eye_{sx}', MATS['brass'], MF, seg=24)
        lathe([(.001, .003), (.018, .004), (.018, .008), (.001, .009)], p, f'vmk_lens_{sx}', MATS['amber_vial'], MF, seg=24)


def add_levantine_copper_mask():
    """Levantine Coppersmith v2: hammered copper nasal-brow guard + layered saffron silk merchant face-wrap + smoked copper spectacles."""
    hide('cup', 'rim', 'glass', 'gstrap', 'bridge', 'wrap')
    proj = _sculpt_upper_domino_mask('lmk', MATS['copper'], MATS['brass'], brow_flare=0.010)
    _sculpt_lower_face_wrap('lmk', MATS['scarf_ochre'], MATS['scarf_crimson'])
    ball(proj(0.0, 1.702, push=0.019), 0.015, MATS['brass'], sc_=(1.0, 0.35, 1.25), name='lmk_crest')
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = proj(sx * 0.28, 1.674, push=0.018)
        lathe([(.018, -.005), (.023, -.004), (.023, .009), (.018, .010)], p, f'lmk_eye_{sx}', MATS['copper'], MF, seg=24)
        lathe([(.001, .003), (.018, .004), (.018, .008), (.001, .009)], p, f'lmk_lens_{sx}', MATS['vis_smoked'], MF, seg=24)


def add_canton_jade_mask():
    """Canton Lantern Keeper v2: carved matte-jade & antique-brass half-mask + crimson silk chin-veil + gold scholar spectacles."""
    hide('cup', 'rim', 'glass', 'gstrap', 'bridge', 'wrap')
    m_jade = mat('CarvedJadeMask', (.08, .22, .16), (.16, .36, .26), .28, edge=(.24, .46, .34), bump=.08, fine=360)
    proj = _sculpt_upper_domino_mask('cmk', m_jade, MATS['brass'], brow_flare=0.015)
    _sculpt_lower_face_wrap('cmk', MATS['scarf_crimson'], MATS['brass'])
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = proj(sx * 0.28, 1.674, push=0.018)
        lathe([(.017, -.005), (.022, -.004), (.022, .009), (.017, .010)], p, f'cmk_eye_{sx}', MATS['brass'], MF, seg=24)
        lathe([(.001, .003), (.017, .004), (.017, .008), (.001, .009)], p, f'cmk_lens_{sx}', MATS['amber_vial'], MF, seg=24)


def add_acropolis_bronze_mask():
    """Acropolis Fire Marshal v2: chiseled antique-bronze & dark-leather half-mask + smoked brass spectacles + ivory silk cravat."""
    hide('cup', 'rim', 'glass', 'gstrap', 'bridge', 'wrap')
    m_brz = mat('ChiseledBronzeMask', (.16, .11, .06), (.34, .24, .12), .36, 0.88, bump=.14, fine=380)
    proj = _sculpt_upper_domino_mask('amk', m_brz, MATS['brass'], brow_flare=0.014)
    _sculpt_lower_face_wrap('amk', MATS['ivory_silk'], MATS['espresso'])
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = proj(sx * 0.28, 1.674, push=0.018)
        lathe([(.018, -.005), (.023, -.004), (.023, .009), (.018, .010)], p, f'amk_eye_{sx}', MATS['brass'], MF, seg=24)
        lathe([(.001, .003), (.018, .004), (.018, .008), (.001, .009)], p, f'amk_lens_{sx}', MATS['vis_smoked'], MF, seg=24)
    add_open_marshal_badge(MATS['ivory_silk'])


def add_hanseatic_leather_mask():
    """Hanseatic Master Cooper v2: stitched chestnut-leather cellar half-mask with twin brass breather rivets + hinged round brass guild spectacles."""
    hide('cup', 'rim', 'glass', 'gstrap', 'bridge', 'wrap')
    proj = _sculpt_upper_domino_mask('hmk', MATS['chestnut'], MATS['brass'], brow_flare=0.008)
    _sculpt_lower_face_wrap('hmk', MATS['chestnut'], MATS['scarf_crimson'])
    MF = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ').to_matrix()
    for sx in (-1, 1):
        p = proj(sx * 0.28, 1.674, push=0.018)
        lathe([(.018, -.005), (.023, -.004), (.023, .010), (.018, .011)], p, f'hmk_eye_{sx}', MATS['brass'], MF, seg=24)
        lathe([(.001, .003), (.018, .004), (.018, .008), (.001, .009)], p, f'hmk_lens_{sx}', MATS['amber_vial'], MF, seg=24)
        bp = proj(sx * 0.34, 1.608, push=0.020)
        lathe([(.012, -.004), (.016, -.002), (.016, .011), (.011, .013)], bp, f'hmk_vent_{sx}', MATS['brass'], MF, seg=18)


def add_sunken_vault_stalker_kit():
    """Sunken Vault Buried Stalker v2 (built on 4K cloth-simulated torchman_rig!):
    keeps the real deep-folded hooded cowl in drenched midnight oiled linen + BVH-fitted chiseled
    Carrara-marble classical funerary death-mask with deep dark sockets & cold moon-slate pinprick eyes
    + corroded iron shackle collar & heavy broken iron drag-chains."""
    hide('cup', 'rim', 'glass', 'gstrap', 'bridge', 'wrap')
    m_wet = mat('StalkerWetLinen', (.014, .016, .022), (.042, .048, .062), .36, edge=(.08, .09, .12), bump=.34, fine=420)
    m_wet.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.35
    m_wet.node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value = 0.18
    for nm in ('hood', 'coat', 'skirt', 'cape', 'belt', 'gloves', 'boots', 'trousers', 'cuff'):
        wear(m_wet, nm)
    wear(MATS['iron'], 'buckle', 'beltrivet')
    m_marble = mat('CrackedMarbleMask', (.46, .45, .42), (.66, .64, .60), .44, edge=(.74, .72, .68), bump=.22, fine=360)
    m_void = mat('VaultMaskVoid', (.004, .005, .007), (.010, .012, .016), .90, bump=0)
    m_cold = bpy.data.materials.new('StalkerColdEye')
    m_cold.use_nodes = True
    bsdf = m_cold.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (.72, .86, .96, 1)
    bsdf.inputs['Emission Color'].default_value = (.62, .78, .92, 1)
    bsdf.inputs['Emission Strength'].default_value = 3.8
    # BVH-fitted classical oval-tapered Carrara-marble funerary death-mask hugging the head inside the real 4K cloth hood!
    proj = _head_bvh()
    R = []
    seg = 29
    for k in range(13):
        v = k / 12.0
        # Oval vertical arch + tapered classical chin span
        span_u = 0.42 + 0.58 * math.sin(v * math.pi * 0.88 + 0.16)
        row = []
        for i in range(seg):
            u = (i / (seg - 1)) - 0.5
            ang = u * math.pi * 0.84 * span_u
            # Round upper forehead arch & taper chin gently down
            arch_z = 0.018 * math.cos(u * math.pi) * (v ** 1.5) - 0.016 * math.cos(u * math.pi) * ((1.0 - v) ** 1.5)
            z = 1.576 + 0.164 * v + arch_z
            nose = 0.016 * math.exp(-((u / 0.09) ** 2)) * math.exp(-(((v - 0.50) / 0.24) ** 2))
            eye_in = 0.008 * (math.exp(-(((abs(u) - 0.22) / 0.10) ** 2))) * math.exp(-(((v - 0.60) / 0.12) ** 2))
            cheek_in = 0.006 * (math.exp(-(((abs(u) - 0.30) / 0.14) ** 2))) * math.exp(-(((v - 0.28) / 0.18) ** 2))
            row.append(proj(ang, z, push=0.012 + nose - eye_in - cheek_in))
        R.append(row)
    mask = rows_mesh(R, 'svs_mask', m_marble, closed=False)
    thick(mask, 0.006, lv=1, off=1.0)
    # Subtle dark hairline marble fracture crack running down left brow
    pts_cr = [proj(-0.14, 1.742, 0.019), proj(-0.18, 1.714, 0.019), proj(-0.15, 1.688, 0.019), proj(-0.22, 1.656, 0.019)]
    tube_along(pts_cr, [0.0028, 0.0024, 0.0020, 0.0012], 'svs_crack', m_void, seg=6)
    for sx in (-1, 1):
        ep = proj(sx * 0.26, 1.676, push=0.016)
        ball(ep, 0.015, m_void, sc_=(1.35, 0.45, 0.88), name=f'svs_sock_{sx}')
        ball(ep + Vector((0.0, -0.006, 0.0)), 0.0052, m_cold, sc_=(1.0, 0.7, 0.9), name=f'svs_eye_{sx}')
    # Corroded iron shackle collar & hanging broken vault drag-chains over chest!
    pts_col = [Vector((math.sin(a) * 0.132, 0.004 - math.cos(a) * 0.138, 1.545)) for a in [(-2.4 + 4.8 * i / 20.0) for i in range(21)]]
    tube_along(pts_col, 0.015, 'svs_collar', MATS['iron'], seg=10)
    for ci, (cx, cy, cz, rz) in enumerate([
        (-0.07, -0.165, 1.48, 0.0), (-0.07, -0.175, 1.41, 1.5), (-0.06, -0.180, 1.34, 0.0), (-0.05, -0.182, 1.27, 1.5),
        (0.08, -0.165, 1.48, 1.5), (0.08, -0.175, 1.41, 0.0), (0.07, -0.180, 1.34, 1.5),
    ]):
        M_l = Euler((0.0, 0.0, rz), 'XYZ').to_matrix()
        pts_l = [Vector((cx, cy, cz)) + M_l @ Vector((math.cos(math.tau * i / 14) * 0.020, 0.0, math.sin(math.tau * i / 14) * 0.036)) for i in range(14)]
        tube_along(pts_l, 0.0068, f'svs_chain_{ci}', MATS['iron'], seg=8, closed_loop=True)


# ==============================================================================
# Declarative Practical 1890s Human Recipes
# ==============================================================================
RECIPES = {
    'foreman': dict(
        coat='oxblood', skirt='oxblood_sk', cape='espresso', scarf='scarf_charcoal',
        headgear=('wide_brim_hat', 'felt_dark', 'saddle'),
        face_cover=('bandana_spectacles', 'scarf_charcoal'),
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['vial_bandolier', 'rope_coil', 'ledger_book'],
        hand_prop='hand_bell_and_mallet',
    ),
    'sapper': dict(
        coat='slate', skirt='slate_sk', cape='slate', scarf='scarf_ochre',
        headgear=('engineer_cap', 'felt_slate', 'visor_gloss'),
        face_cover=('leather_respirator', 'saddle'),
        optics=None,
        overlayer=['work_apron'],
        apron_mat='ochre_apron',
        rig=['tool_roll', 'belt_gauge', 'copper_pack'],
        hand_prop='dynamo_pike',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap'],
    ),
    'surveyor': dict(
        coat='olive', skirt='olive_sk', cape='saddle', scarf='scarf_cream',
        headgear=('cavalry_hat', 'felt_olive', 'espresso'),
        face_cover=('storm_collar_monocular', 'olive', 'scarf_cream'),
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['cartridge_bandolier', 'spyglass'],
        hand_prop=None,
    ),
    'heavy_giant': dict(
        coat='soot_wool', skirt='soot_wool_sk', cape='chestnut', scarf='scarf_crimson',
        headgear=('foundry_cap', 'chestnut', 'espresso'),
        face_cover=('foundry_jawguard', 'chestnut', 'espresso'),
        optics=None,
        overlayer=['leather_mantle'],
        mantle_mat='chestnut',
        rig=['waist_sash', 'leather_bracers', 'back_bell'],
        sash_mat='scarf_crimson',
        hand_prop='foundry_sledge',
        hide_extra=['satchel', 'flap', 'bagstrap', 'flask', 'flaskstrap', 'baldric', 'balstitch', 'balrivet', 'chest'],
    ),
    'brigade_captain': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='espresso', scarf='scarf_crimson',
        headgear=('brigade_helmet',),
        face_cover=('brigade_curtain',),
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['rope_coil'],
        hand_prop='fire_nozzle_lance',
        hide_extra=['satchel', 'flap', 'bagstrap'],
    ),
    'lamplighter': dict(
        coat='plum_trench', skirt='plum_trench_sk', cape='slate', scarf='scarf_charcoal',
        headgear=('top_hat', 'felt_dark', 'saddle'),
        face_cover=('coachman_bib', 'scarf_charcoal'),
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['ledger_book'],
        hand_prop='lantern_staff',
    ),
    'alchemist': dict(
        coat='forest_lab', skirt='forest_lab_sk', cape='forest_lab', scarf='scarf_charcoal',
        headgear=('bowler_hat', 'felt_dark', 'copper'),
        face_cover=('twin_filter_mask', 'saddle'),
        optics=None,
        overlayer=['work_apron'],
        apron_mat='russet_apron',
        rig=['tool_roll', 'belt_gauge'],
        hand_prop='alchemist_kit',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap'],
    ),
    'nix_firebird': dict(
        coat='firebird_crimson', skirt='firebird_crimson_sk', cape='chestnut', scarf='ivory_silk',
        headgear=('aviator_cap', 'chestnut', 'saddle'),
        face_cover=('aviator_scarf', 'ivory_silk'),
        optics=None,
        overlayer=['feather_mantle'],
        rig=['cartridge_bandolier', 'leather_bracers'],
        hand_prop='period_sixgun',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'dockyard_giant': dict(
        coat='slate', skirt='slate_sk', cape='espresso', scarf='scarf_charcoal',
        headgear=('souwester_hat', 'espresso', 'brass'),
        face_cover=('harbor_grille_goggles', 'scarf_charcoal'),
        optics=None,
        overlayer=['leather_mantle'],
        mantle_mat='espresso',
        rig=['rope_coil', 'leather_bracers', 'back_bell'],
        hand_prop='anchor_chain_flail',
        hide_extra=['satchel', 'flap', 'bagstrap', 'flask', 'flaskstrap', 'baldric', 'balstitch', 'balrivet', 'chest'],
    ),
    'boiler_giant': dict(
        coat='saddle', skirt='saddle', cape='saddle', scarf='scarf_ochre',
        headgear=('diving_helmet',),
        face_cover=None,
        optics=None,
        overlayer=['work_apron'],
        apron_mat='russet_apron',
        rig=['belt_gauge', 'leather_bracers', 'copper_pack'],
        hand_prop='piston_hammer',
        hide_extra=['satchel', 'flap', 'bagstrap', 'flask', 'flaskstrap', 'baldric', 'balstitch', 'balrivet', 'chest'],
    ),
    'barnaby_badger': dict(
        coat='olive', skirt='olive_sk', cape='olive', scarf='scarf_crimson',
        headgear=('badger_head_loupe',),
        face_cover=None,
        optics=None,
        overlayer=['work_apron'],
        apron_mat='ochre_apron',
        rig=['tool_roll', 'belt_gauge', 'ledger_book'],
        hand_prop='pocket_blunderbuss',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap'],
    ),
    'clara_marshal': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='espresso', scarf='ivory_silk',
        headgear=('marshal_hat', 'felt_dark', 'brass'),
        face_cover=('marshal_cravat', 'ivory_silk'),
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['cartridge_bandolier', 'leather_bracers'],
        hand_prop='period_sixgun',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'airship_rigger': dict(
        coat='saddle', skirt='slate_sk', cape='espresso', scarf='scarf_cream',
        headgear=('rigger_hood',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['rope_coil', 'belt_gauge', 'leather_bracers'],
        hand_prop='harpoon_launcher',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'canton_apothecary': dict(
        coat='forest_lab', skirt='forest_lab_sk', cape='scarf_crimson', scarf='scarf_crimson',
        headgear=('canton_hat',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['vial_bandolier', 'ledger_book'],
        hand_prop='canton_lantern_pike',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'canal_ferryman': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='oxblood', scarf='ivory_silk',
        headgear=('boater_hat',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['waist_sash', 'rope_coil'],
        sash_mat='ivory_silk',
        hand_prop='boathook_pike',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'bazaar_coppersmith': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='navy_wool', scarf='scarf_ochre',
        headgear=('fez_hat',),
        face_cover=None,
        optics=None,
        overlayer=['work_apron'],
        apron_mat='chestnut',
        rig=['waist_sash', 'tool_roll', 'belt_gauge'],
        sash_mat='scarf_ochre',
        hand_prop='pocket_blunderbuss',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap'],
    ),
    # Wave 5 — Natural Sculpted Human Faces (One per Cultural Quarter on the Map!)
    'hanseatic_cooper': dict(
        coat='olive', skirt='olive_sk', cape='olive', scarf='scarf_crimson',
        natural_face=('fair', 'brown', 'handlebar', (.10, .18, .24), 'short'),
        headgear=('tyrolean_hat', 'felt_olive', 'scarf_crimson'),
        face_cover=None,
        optics=None,
        overlayer=['work_apron'],
        apron_mat='chestnut',
        rig=['tool_roll', 'belt_gauge'],
        hand_prop='hand_bell_and_mallet',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap'],
    ),
    'canton_keeper': dict(
        coat='forest_lab', skirt='forest_lab_sk', cape='scarf_crimson', scarf='scarf_crimson',
        natural_face=('east', 'dark', None, (.06, .04, .03), 'bun'),
        headgear=('canton_silk_cap',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['vial_bandolier', 'ledger_book'],
        hand_prop='canton_lantern_pike',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'venetian_boatman': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='oxblood', scarf='ivory_silk',
        natural_face=('warm', 'dark', 'goatee', (.10, .06, .04), 'wavy'),
        headgear=('open_boater_hat',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['waist_sash', 'rope_coil'],
        sash_mat='ivory_silk',
        hand_prop='boathook_pike',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'levantine_merchant': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='navy_wool', scarf='scarf_ochre',
        natural_face=('olive', 'dark', 'beard', (.08, .05, .03), 'short'),
        headgear=('open_fez_hat',),
        face_cover=None,
        optics=None,
        overlayer=['work_apron'],
        apron_mat='chestnut',
        rig=['waist_sash', 'tool_roll', 'belt_gauge'],
        sash_mat='scarf_ochre',
        hand_prop='pocket_blunderbuss',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap'],
    ),
    'acropolis_marshal': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='espresso', scarf='ivory_silk',
        natural_face=('warm', 'grey', 'beard', (.12, .16, .20), 'short'),
        headgear=('marshal_hat', 'felt_dark', 'brass'),
        face_cover=('open_marshal_badge', 'ivory_silk'),
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['cartridge_bandolier', 'leather_bracers'],
        hand_prop='period_sixgun',
        hide_extra=['flask', 'flaskstrap'],
    ),
    # Wave 6 — CAMPAIGN_DESIGN.md Named Allies, Main Antagonist & Bowery Street Crew
    'captain_vane': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='espresso', scarf='scarf_crimson',
        natural_face=('fair', 'brown', 'handlebar', (.12, .18, .22), 'short'),
        headgear=('open_fire_chief_helmet',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['rope_coil', 'leather_bracers'],
        hand_prop='fire_axe',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'bellwright_odo': dict(
        coat='soot_wool', skirt='soot_wool_sk', cape='soot_wool', scarf='scarf_ochre',
        natural_face=('warm', 'grey', 'beard', (.14, .16, .18), 'short'),
        headgear=('odo_engineer_cap',),
        face_cover=None,
        optics=None,
        overlayer=['work_apron'],
        apron_mat='chestnut',
        rig=['tool_roll', 'belt_gauge', 'ledger_book'],
        hand_prop='hand_bell_and_mallet',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap'],
    ),
    'elder_lin': dict(
        coat='forest_lab', skirt='forest_lab_sk', cape='scarf_crimson', scarf='scarf_crimson',
        natural_face=('east', 'grey', 'goatee', (.06, .04, .03), 'short'),
        headgear=('canton_silk_cap',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['ledger_book', 'waist_sash'],
        sash_mat='scarf_ochre',
        hand_prop='elder_lin_astrolabe',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'the_reckoner': dict(
        coat='soot_wool', skirt='soot_wool_sk', cape='oxblood', scarf='scarf_crimson',
        natural_face=('fair', 'dark', None, (.10, .12, .14), 'short'),
        headgear=('reckoner_hat',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['ledger_book'],
        hand_prop='reckoner_sword_cane',
        hide_extra=['flask', 'flaskstrap', 'satchel', 'flap', 'bagstrap'],
    ),
    'plug_ugly_brawler': dict(
        coat='slate', skirt='slate_sk', cape='soot_wool', scarf='scarf_crimson',
        natural_face=('warm', 'auburn', 'goatee', (.12, .16, .12), 'short'),
        headgear=('bowery_flat_cap',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['waist_sash', 'leather_bracers'],
        sash_mat='scarf_crimson',
        hand_prop='period_sixgun',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap', 'satchel', 'flap', 'bagstrap'],
    ),
    # Wave 7 — Remaining Named Campaign Allies + Rival Cultural Syndicate Bosses
    'ada_spark': dict(
        coat='plum_trench', skirt='plum_trench_sk', cape='plum_trench', scarf='ivory_silk',
        natural_face=('fair', 'auburn', None, (.18, .12, .05), 'bun'),
        headgear=('ada_hair_goggles',),
        face_cover=None,
        optics=None,
        overlayer=['work_apron'],
        apron_mat='russet_apron',
        rig=['tool_roll', 'belt_gauge', 'copper_pack'],
        hand_prop='arc_wrench',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap'],
    ),
    'riley_scout': dict(
        coat='olive', skirt='olive_sk', cape='saddle', scarf='scarf_ochre',
        natural_face=('warm', 'brown', None, (.10, .14, .10), 'short'),
        headgear=('riley_radio_cap',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['cartridge_bandolier', 'spyglass', 'ledger_book'],
        hand_prop='period_sixgun',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'harbor_master': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='espresso', scarf='ivory_silk',
        natural_face=('fair', 'grey', 'beard', (.10, .16, .22), 'short'),
        headgear=('harbor_master_cap',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['rope_coil', 'ledger_book'],
        hand_prop='harbor_spyglass_cane',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'jade_tong_enforcer': dict(
        coat='oxblood', skirt='oxblood_sk', cape='soot_wool', scarf='scarf_crimson',
        natural_face=('east', 'dark', 'handlebar', (.06, .04, .03), 'short'),
        headgear=('tong_lacquer_hat',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['waist_sash', 'cartridge_bandolier'],
        sash_mat='forest_lab',
        hand_prop='pocket_blunderbuss',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'amber_hand_boss': dict(
        coat='oxblood', skirt='oxblood_sk', cape='oxblood', scarf='scarf_ochre',
        natural_face=('olive', 'dark', 'handlebar', (.08, .06, .04), 'wavy'),
        headgear=('venetian_fedora',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['waist_sash', 'ledger_book'],
        sash_mat='scarf_ochre',
        hand_prop='reckoner_sword_cane',
        hide_extra=['flask', 'flaskstrap', 'satchel', 'flap', 'bagstrap'],
    ),
    'black_tar_boss': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='espresso', scarf='scarf_charcoal',
        natural_face=('warm', 'dark', 'handlebar', (.10, .12, .14), 'short'),
        headgear=('dock_boss_bowler',),
        face_cover=None,
        optics=None,
        overlayer=['leather_mantle'],
        mantle_mat='espresso',
        rig=['rope_coil', 'leather_bracers'],
        hand_prop='dock_hook_cudgel',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap', 'satchel', 'flap', 'bagstrap'],
    ),
    # Wave 8 — Remaining 8-Quarter Syndicate Bosses & Noble House Patrician Guard
    'rhenish_cartel_boss': dict(
        coat='forest_lab', skirt='forest_lab_sk', cape='chestnut', scarf='scarf_ochre',
        natural_face=('fair', 'brown', 'beard', (.12, .16, .18), 'short'),
        headgear=('homburg_hat',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['vial_bandolier', 'belt_gauge', 'ledger_book'],
        hand_prop='foundry_sledge',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'saffron_broker': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='oxblood', scarf='scarf_ochre',
        natural_face=('olive', 'dark', 'beard', (.08, .05, .03), 'short'),
        headgear=('saffron_turban',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['waist_sash', 'ledger_book'],
        sash_mat='scarf_ochre',
        hand_prop='period_sixgun',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'marble_magistrate': dict(
        coat='slate', skirt='slate_sk', cape='ivory_silk', scarf='ivory_silk',
        natural_face=('fair', 'grey', 'handlebar', (.10, .14, .18), 'short'),
        headgear=('magistrate_hat_specs',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['ledger_book'],
        hand_prop='reckoner_sword_cane',
        hide_extra=['flask', 'flaskstrap', 'satchel', 'flap', 'bagstrap'],
    ),
    'valerius_guard': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='ivory_silk', scarf='ivory_silk',
        natural_face=('warm', 'dark', 'handlebar', (.10, .12, .16), 'short'),
        headgear=('patrician_shako',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['cartridge_bandolier', 'leather_bracers'],
        hand_prop='dynamo_pike',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'brass_key_fixer': dict(
        coat='soot_wool', skirt='soot_wool_sk', cape='espresso', scarf='scarf_charcoal',
        natural_face=('warm', 'dark', 'goatee', (.10, .09, .08), 'short'),
        headgear=('brass_key_cap',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['ledger_book', 'belt_gauge'],
        hand_prop='pocket_blunderbuss',
        hide_extra=['flask', 'flaskstrap'],
    ),
    # Wave 9 — AAA Sculpted Cultural Half-Masks & 4K-Cloth Sunken Vault Buried Stalker
    'venetian_ferryman_v2': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='oxblood', scarf='ivory_silk',
        headgear=('open_boater_hat',),
        face_cover=('venetian_domino_mask',),
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['waist_sash', 'rope_coil'],
        sash_mat='ivory_silk',
        hand_prop='boathook_pike',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'levantine_coppersmith_v2': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='navy_wool', scarf='scarf_ochre',
        headgear=('open_fez_hat',),
        face_cover=('levantine_copper_mask',),
        optics=None,
        overlayer=['work_apron'],
        apron_mat='chestnut',
        rig=['waist_sash', 'tool_roll', 'belt_gauge'],
        sash_mat='scarf_ochre',
        hand_prop='pocket_blunderbuss',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap'],
    ),
    'canton_keeper_v2': dict(
        coat='forest_lab', skirt='forest_lab_sk', cape='scarf_crimson', scarf='scarf_crimson',
        headgear=('canton_silk_cap',),
        face_cover=('canton_jade_mask',),
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['vial_bandolier', 'ledger_book'],
        hand_prop='canton_lantern_pike',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'acropolis_marshal_v2': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='espresso', scarf='ivory_silk',
        headgear=('marshal_hat', 'felt_dark', 'brass'),
        face_cover=('acropolis_bronze_mask',),
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['cartridge_bandolier', 'leather_bracers'],
        hand_prop='period_sixgun',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'hanseatic_cooper_v2': dict(
        coat='olive', skirt='olive_sk', cape='olive', scarf='scarf_crimson',
        headgear=('tyrolean_hat', 'felt_olive', 'scarf_crimson'),
        face_cover=('hanseatic_leather_mask',),
        optics=None,
        overlayer=['work_apron'],
        apron_mat='chestnut',
        rig=['tool_roll', 'belt_gauge'],
        hand_prop='hand_bell_and_mallet',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap'],
    ),
    'buried_stalker_v2': dict(
        coat='soot_wool', skirt='soot_wool_sk', cape='soot_wool', scarf='scarf_charcoal',
        headgear=None,
        face_cover=('sunken_vault_stalker',),
        optics=None,
        overlayer=[],
        rig=[],
        hand_prop=None,
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap', 'satchel', 'flap', 'bagstrap', 'pouch'],
    ),
    # Wave 10 — Hyper-Realism v2 Photorealistic Human Faces (2K CC0 Photographed Skins + Fresnel Wet Eyes + 10K Principled Hair Strands)
    'clara_marshal_real': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='espresso', scarf='ivory_silk',
        realistic_face=dict(
            morph='caucasian-female-young', skin_tex='young_female_fair',
            skin_sat=1.16, skin_val=0.68, skin_hue=0.495, hair_key='brown',
            facial_hair=None, eye_color='bluegreen', eye_val=0.96,
            hair_style='bun', age_wear=0.08, stubble=0.0,
            sculpt_targets=[('head-fat-decr', 0.32), ('head-oval', 0.25)],
        ),
        headgear=('marshal_hat', 'felt_dark', 'brass'),
        face_cover=('open_marshal_badge', 'ivory_silk'),
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['cartridge_bandolier', 'leather_bracers'],
        hand_prop='period_sixgun',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'captain_vane_real': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='espresso', scarf='scarf_crimson',
        realistic_face=dict(
            morph='caucasian-male-old', skin_tex='old_male_fair',
            skin_sat=1.02, skin_val=0.84, hair_key='salt',
            facial_hair='handlebar', eye_color='blue', eye_val=1.22,
            hair_style='short', age_wear=0.45, stubble=0.38,
            sculpt_targets=[('head-fat-decr', 0.42), ('head-rectangular', 0.40), ('head-age-incr', 0.28)],
        ),
        headgear=('open_fire_chief_helmet',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['rope_coil', 'leather_bracers'],
        hand_prop='fire_axe',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'venetian_ferryman_real': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='oxblood', scarf='ivory_silk',
        realistic_face=dict(
            morph='caucasian-male-young', extra_morph='african-male-young', extra_weight=0.10,
            skin_tex='mid_male_fair', blend_tex='mid_male_dark', blend_fac=0.14,
            skin_sat=1.04, skin_val=0.84, hair_key='dark', facial_hair='goatee',
            eye_color='brown', eye_val=1.18,
            hair_style='wavy', age_wear=0.26, stubble=0.42,
            sculpt_targets=[('head-fat-decr', 0.44), ('head-oval', 0.22)],
        ),
        headgear=('open_boater_hat',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['waist_sash', 'rope_coil'],
        sash_mat='ivory_silk',
        hand_prop='boathook_pike',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'canton_elder_real': dict(
        coat='forest_lab', skirt='forest_lab_sk', cape='scarf_crimson', scarf='scarf_crimson',
        realistic_face=dict(
            morph='asian-male-old', skin_tex='old_male_asian',
            skin_sat=0.98, skin_val=0.84, hair_key='grey',
            facial_hair='goatee', eye_color='brown', eye_val=1.12,
            hair_style='short', age_wear=0.52, stubble=0.08,
            sculpt_targets=[('head-fat-decr', 0.38), ('head-age-incr', 0.34)],
        ),
        headgear=('canton_silk_cap',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['ledger_book', 'waist_sash'],
        sash_mat='scarf_ochre',
        hand_prop='elder_lin_astrolabe',
        hide_extra=['flask', 'flaskstrap'],
    ),
    'levantine_merchant_real': dict(
        coat='navy_wool', skirt='navy_wool_sk', cape='navy_wool', scarf='scarf_ochre',
        realistic_face=dict(
            morph='caucasian-male-young', extra_morph='african-male-young', extra_weight=0.20,
            skin_tex='mid_male_fair', blend_tex='mid_male_dark', blend_fac=0.32,
            skin_sat=1.06, skin_val=0.82, hair_key='dark', facial_hair='beard',
            eye_color='brown', eye_val=1.18,
            hair_style='short', age_wear=0.30, stubble=0.45,
            sculpt_targets=[('head-fat-decr', 0.35), ('head-rectangular', 0.30)],
        ),
        headgear=('open_fez_hat',),
        face_cover=None,
        optics=None,
        overlayer=['work_apron'],
        apron_mat='chestnut',
        rig=['waist_sash', 'tool_roll', 'belt_gauge'],
        sash_mat='scarf_ochre',
        hand_prop='pocket_blunderbuss',
        hide_extra=['baldric', 'balstitch', 'balrivet', 'chest', 'flask', 'flaskstrap'],
    ),
    'the_reckoner_real': dict(
        coat='soot_wool', skirt='soot_wool_sk', cape='oxblood', scarf='scarf_crimson',
        realistic_face=dict(
            morph='caucasian-male-old', skin_tex='old_male_fair',
            skin_sat=0.84, skin_val=0.82, hair_key='dark',
            facial_hair=None, eye_color='grey', eye_val=1.22,
            hair_style='short', age_wear=0.48, stubble=0.22,
            sculpt_targets=[('head-fat-decr', 0.62), ('head-rectangular', 0.40), ('head-age-incr', 0.25)],
        ),
        headgear=('reckoner_hat',),
        face_cover=None,
        optics=None,
        overlayer=['capelet', 'double_breasted'],
        rig=['ledger_book'],
        hand_prop='reckoner_sword_cane',
        hide_extra=['flask', 'flaskstrap', 'satchel', 'flap', 'bagstrap'],
    ),
}

if WHO not in RECIPES:
    raise SystemExit(f"Unknown recipe '{WHO}'. Choose from: {', '.join(RECIPES)}")

cfg = RECIPES[WHO]

# 1. Apply palette to base cloth-simulated garments
wear(MATS[cfg['coat']], 'coat')
wear(MATS[cfg['skirt']], 'skirt')
wear(MATS[cfg['cape']], 'cape')
wear(MATS[cfg['scarf']], 'wrap')
if cfg.get('hide_extra'):
    hide(*cfg['hide_extra'])
    # Clean floating chest/satchel buckles if straps/satchel hidden
    for o in kind('buckle', 'stitch'):
        c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
        if 'baldric' in cfg['hide_extra'] and c.z > 1.10:
            o.hide_render = True
        if 'satchel' in cfg['hide_extra'] and c.x < -0.18 and 0.80 < c.z < 1.02:
            o.hide_render = True

# 1.8 Natural Sculpted Face (replaces pitch-black mannequin head when specified)
nf = cfg.get('natural_face')
if nf:
    add_natural_face(*nf)

# 1.9 Maximal-Realism Photorealistic Anatomical Head (CC0 MakeHuman/MPFB2)
rf = cfg.get('realistic_face')
if rf:
    add_realistic_head(hide, **rf)

# 2. Headgear
hg = cfg.get('headgear')
if hg:
    hg_kind = hg[0]
    if hg_kind == 'wide_brim_hat':
        add_wide_brim_hat(MATS[hg[1]], MATS[hg[2]])
    elif hg_kind == 'cavalry_hat':
        add_cavalry_hat(MATS[hg[1]], MATS[hg[2]])
    elif hg_kind == 'engineer_cap':
        add_engineer_cap(MATS[hg[1]], MATS[hg[2]])
    elif hg_kind == 'foundry_cap':
        add_foundry_cap(MATS[hg[1]], MATS[hg[2]])
    elif hg_kind == 'brigade_helmet':
        add_brigade_helmet()
    elif hg_kind == 'top_hat':
        add_top_hat(MATS[hg[1]], MATS[hg[2]])
    elif hg_kind == 'bowler_hat':
        add_bowler_hat(MATS[hg[1]], MATS[hg[2]])
    elif hg_kind == 'aviator_cap':
        add_aviator_cap(MATS[hg[1]], MATS[hg[2]])
    elif hg_kind == 'souwester_hat':
        add_souwester_hat(MATS[hg[1]], MATS[hg[2]])
    elif hg_kind == 'diving_helmet':
        add_diving_helmet()
    elif hg_kind == 'badger_head_loupe':
        add_badger_head_and_loupe()
    elif hg_kind == 'marshal_hat':
        add_marshal_hat(MATS[hg[1]], MATS[hg[2]])
    elif hg_kind == 'rigger_hood':
        add_rigger_flight_hood()
    elif hg_kind == 'canton_hat':
        add_canton_hat_and_spectacles()
    elif hg_kind == 'boater_hat':
        add_venetian_boater_hat()
    elif hg_kind == 'fez_hat':
        add_fez_and_brow_visor()
    elif hg_kind == 'tyrolean_hat':
        add_tyrolean_hat(MATS[hg[1]], MATS[hg[2]])
    elif hg_kind == 'canton_silk_cap':
        add_canton_silk_cap()
    elif hg_kind == 'open_boater_hat':
        add_open_boater_hat()
    elif hg_kind == 'open_fez_hat':
        add_open_fez_hat()
    elif hg_kind == 'open_fire_chief_helmet':
        add_open_fire_chief_helmet()
    elif hg_kind == 'odo_engineer_cap':
        add_odo_engineer_cap_and_specs()
    elif hg_kind == 'reckoner_hat':
        add_reckoner_hat_and_collar()
    elif hg_kind == 'bowery_flat_cap':
        add_bowery_flat_cap()
    elif hg_kind == 'ada_hair_goggles':
        add_ada_hair_and_goggles()
    elif hg_kind == 'riley_radio_cap':
        add_riley_radio_cap()
    elif hg_kind == 'harbor_master_cap':
        add_harbor_master_cap()
    elif hg_kind == 'tong_lacquer_hat':
        add_tong_lacquer_hat()
    elif hg_kind == 'venetian_fedora':
        add_venetian_fedora()
    elif hg_kind == 'dock_boss_bowler':
        add_dock_boss_bowler()
    elif hg_kind == 'homburg_hat':
        add_homburg_hat()
    elif hg_kind == 'saffron_turban':
        add_saffron_turban()
    elif hg_kind == 'magistrate_hat_specs':
        add_magistrate_hat_and_specs()
    elif hg_kind == 'patrician_shako':
        add_patrician_shako()
    elif hg_kind == 'brass_key_cap':
        add_brass_key_cap_and_ring()

# 2.5 Distinct Face Coverings & Eyewear
fc = cfg.get('face_cover')
if fc:
    fc_kind = fc[0]
    if fc_kind == 'bandana_spectacles':
        add_bandana_and_spectacles(MATS[fc[1]])
    elif fc_kind == 'leather_respirator':
        add_leather_respirator_and_arc_shield(MATS[fc[1]])
    elif fc_kind == 'storm_collar_monocular':
        add_storm_collar_and_monocular(MATS[fc[1]], MATS[fc[2]])
    elif fc_kind == 'foundry_jawguard':
        add_foundry_jawguard_and_brow_visor(MATS[fc[1]], MATS[fc[2]])
    elif fc_kind == 'brigade_curtain':
        add_brigade_curtain_and_amber_goggles()
    elif fc_kind == 'coachman_bib':
        add_coachman_bib_and_pincenez(MATS[fc[1]])
    elif fc_kind == 'twin_filter_mask':
        add_twin_filter_gas_mask(MATS[fc[1]])
    elif fc_kind == 'aviator_scarf':
        add_aviator_scarf_and_teardrops(MATS[fc[1]])
    elif fc_kind == 'harbor_grille_goggles':
        add_harbor_grille_goggles(MATS[fc[1]])
    elif fc_kind == 'marshal_cravat':
        add_marshal_cravat_and_badge(MATS[fc[1]])
    elif fc_kind == 'open_marshal_badge':
        add_open_marshal_badge(MATS[fc[1]])
    elif fc_kind == 'venetian_domino_mask':
        add_venetian_domino_mask()
    elif fc_kind == 'levantine_copper_mask':
        add_levantine_copper_mask()
    elif fc_kind == 'canton_jade_mask':
        add_canton_jade_mask()
    elif fc_kind == 'acropolis_bronze_mask':
        add_acropolis_bronze_mask()
    elif fc_kind == 'hanseatic_leather_mask':
        add_hanseatic_leather_mask()
    elif fc_kind == 'sunken_vault_stalker':
        add_sunken_vault_stalker_kit()

# 3. Optics (when keeping default round goggles)
opt = cfg.get('optics')
if opt == 'arc_loupe':
    add_arc_loupe()
elif opt == 'monocular':
    add_monocular_optic()

# 4. Functional Over-Layers
for ov in cfg.get('overlayer', []):
    if ov == 'work_apron':
        add_work_apron(MATS[cfg.get('apron_mat', 'ochre_apron')], coat_mat=MATS[cfg['coat']])
    elif ov == 'leather_mantle':
        add_layered_leather_mantle(MATS[cfg.get('mantle_mat', 'chestnut')])
    elif ov == 'feather_mantle':
        add_feather_shoulder_mantle(MATS['chestnut'], MATS['brass'])
    elif ov == 'double_breasted':
        add_double_breasted_buttons()

# 5. Load-Bearing Rig & Field Kit
for item in cfg.get('rig', []):
    if item == 'vial_bandolier':
        add_vial_bandolier()
    elif item == 'cartridge_bandolier':
        add_cartridge_bandolier()
    elif item == 'rope_coil':
        add_rope_coil()
    elif item == 'ledger_book':
        add_ledger_book()
    elif item == 'tool_roll':
        add_tool_roll()
    elif item == 'belt_gauge':
        add_belt_gauge()
    elif item == 'spyglass':
        add_spyglass()
    elif item == 'waist_sash':
        add_waist_sash(MATS[cfg.get('sash_mat', 'scarf_crimson')])
    elif item == 'leather_bracers':
        add_leather_bracers(MATS['chestnut'])
    elif item == 'copper_pack':
        add_copper_pack()
    elif item == 'back_bell':
        add_back_bell()

# 6. Hand / Belt Tool of Trade
hp = cfg.get('hand_prop')
if hp == 'hand_bell_and_mallet':
    add_hand_bell_and_mallet()
elif hp == 'dynamo_pike':
    add_dynamo_pike()
elif hp == 'foundry_sledge':
    add_foundry_sledge()
elif hp == 'fire_nozzle_lance':
    add_fire_nozzle_lance()
elif hp == 'lantern_staff':
    add_lantern_staff()
elif hp == 'alchemist_kit':
    add_alchemist_kit()
elif hp == 'period_sixgun':
    add_period_sixgun()
elif hp == 'anchor_chain_flail':
    add_anchor_chain_flail()
elif hp == 'piston_hammer':
    add_piston_hammer()
elif hp == 'pocket_blunderbuss':
    add_pocket_blunderbuss()
elif hp == 'harpoon_launcher':
    add_harpoon_launcher()
elif hp == 'canton_lantern_pike':
    add_canton_lantern_pike()
elif hp == 'boathook_pike':
    add_boathook_pike()
elif hp == 'fire_axe':
    add_fire_axe()
elif hp == 'elder_lin_astrolabe':
    add_elder_lin_astrolabe()
elif hp == 'reckoner_sword_cane':
    add_reckoner_sword_cane()
elif hp == 'arc_wrench':
    add_arc_wrench()
elif hp == 'harbor_spyglass_cane':
    add_harbor_spyglass_cane()
elif hp == 'dock_hook_cudgel':
    add_dock_hook_cudgel()


# ==============================================================================
# Automatic KDTree / Bone Weight Skinning (compatible with mesh_ppl.py + finish_ppl.py)
# ==============================================================================
body = O['body']
names = {g.index: g.name for g in body.vertex_groups}
bvs = body.data.vertices
kd = KDTree(len(bvs))
for i, v in enumerate(bvs):
    kd.insert(v.co, i)
kd.balance()
deform = {b.name for b in rig.data.bones}


def nearest_weights(co, n, allow):
    W = {}
    for _, i, d in kd.find_n(co, n):
        for g in bvs[i].groups:
            nm = names[g.group]
            if nm in deform and allow(nm):
                W[nm] = W.get(nm, 0.0) + g.weight / (d + 0.004)
    W = dict(sorted(W.items(), key=lambda x: -x[1])[:4])
    tot = sum(W.values()) or 1.0
    return {k: v / tot for k, v in W.items()}


TORSO = lambda n: n.startswith(('spine', 'pelvis', 'clavicle'))
LOWER_BODY = lambda n: n.startswith(('pelvis', 'spine_01', 'spine_02', 'thigh'))

HAND_PREFIXES = ('hbell_', 'pike_', 'sledge_', 'flance_', 'lstaff_', 'alch_sprayer', 'alch_sband', 'gun_', 'anc_', 'ph_', 'blund_', 'hrp_', 'cpike_', 'bhook_', 'faxe_', 'elin_', 'rcane_', 'awrn_', 'hspy_', 'dhk_')
HEAD_PREFIXES = ('hat_', 'cap_', 'fcap_', 'bhelm_', 'that_', 'bhat_', 'acap_', 'optic_', 'face_', 'spec_', 'resp_', 'arc_', 'surv_', 'bface_', 'bgog_', 'lface_', 'pnez_', 'cface_', 'cmask_', 'av_', 'giant_liner', 'giant_jawguard', 'giant_vent', 'giant_jriv', 'giant_visor', 'giant_slit', 'giant_vriv', 'sw_crown', 'sw_brim', 'sw_band', 'sw_face', 'sw_gog', 'sw_lens', 'sw_bar', 'sw_bridge', 'div_dome', 'div_fport', 'div_fglass', 'div_fbar', 'div_sport', 'div_sglass', 'div_sbar', 'div_valve', 'bdg_', 'mhat_', 'mface_', 'mspec_', 'rig_helm', 'rig_ear', 'rig_gog', 'rig_lens', 'rig_bridge', 'rig_shearling', 'chat_', 'cspec_', 'vhat_', 'vspec_', 'vface_', 'fez_', 'fspec_', 'fface_', 'nf_', 'rh_', 'tyr_', 'csc_', 'vane_dome', 'vane_comb', 'vane_brim', 'vane_shield', 'odo_', 'reck_crown', 'reck_brim', 'reck_band', 'reck_spec', 'reck_lens', 'reck_br', 'reck_chain', 'bcap_crown', 'bcap_btn', 'bcap_visor', 'ada_', 'ril_cap', 'ril_visor', 'ril_earcup', 'ril_aerial', 'ril_tip', 'hmc_', 'tong_', 'vfed_', 'dbow_', 'hmb_', 'sft_', 'mag_crown', 'mag_brim', 'mag_band', 'mag_spec', 'mag_sbr', 'val_', 'bkf_cap', 'bkf_band', 'bkf_visor', 'bkf_loupe', 'bkf_llens', 'vmk_', 'lmk_', 'cmk_', 'amk_', 'hmk_', 'svs_mask', 'svs_sock', 'svs_eye')
RIGID_BACK = ('pack_', 'back_bell', 'alch_frame', 'alch_bot', 'alch_top', 'alch_glass', 'cpack_')

for o in list(O):
    if o.type != 'MESH' or o.hide_render or o.vertex_groups or o.name.startswith('Plane'):
        continue
    k = o.name.split('.')[0]
    for x in C.selected_objects:
        x.select_set(False)
    o.select_set(True)
    C.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    c = sum((v.co for v in o.data.vertices), Vector()) / max(1, len(o.data.vertices))
    sd = '_l' if c.x > 0 else '_r'
    o['new'] = 1

    if k.startswith(HAND_PREFIXES):
        w = {'hand_r': 1.0}
    elif k.startswith(HEAD_PREFIXES) or (c.z > 1.58 and abs(c.x) < 0.22 and not k.startswith(RIGID_BACK)):
        w = {'head': 1.0}
    elif k.startswith('bracer_'):
        w = {'lowerarm' + sd: 1.0}
    elif k.startswith('mantle_lame_') or k.startswith('mantle_riv_'):
        w = {'upperarm' + sd: 0.72, 'clavicle' + sd: 0.28}
    elif k in ('mantle_collar', 'coat_collar', 'reck_collar', 'bcap_rag', 'ril_scarf', 'mag_jabot', 'svs_collar'):
        w = {'neck_01': 0.45, 'spine_05': 0.55}
    elif k == 'coat_yoke':
        w = {'spine_05': 0.70, 'clavicle_l': 0.15, 'clavicle_r': 0.15}
    elif k.startswith(RIGID_BACK):
        w = {'spine_04': 0.55, 'spine_05': 0.45}
    elif k == 'work_apron':
        # Per-vertex smooth skinning so the lower apron follows thighs/pelvis cleanly
        G = {}
        for vi, v in enumerate(o.data.vertices):
            allow = TORSO if v.co.z > 1.05 else LOWER_BODY
            vw = nearest_weights(v.co, 24, allow)
            for bn, bw in vw.items():
                if bn not in G:
                    G[bn] = o.vertex_groups.new(name=bn)
                G[bn].add([vi], bw, 'REPLACE')
        continue
    else:
        w = nearest_weights(c, 36, TORSO)
    for bn, bw in w.items():
        o.vertex_groups.new(name=bn).add(list(range(len(o.data.vertices))), bw, 'REPLACE')

# Clean removed pieces & save high_<WHO>.blend for 4K bake + FBX export
os.makedirs('C:/FBExport/w/ppl', exist_ok=True)
for o in list(O):
    if o.type == 'MESH' and o.hide_render and o.name != 'body':
        O.remove(o)

P = [o for o in O if o.type == 'MESH' and o.name != 'body' and not o.name.startswith('Plane')]
new_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in P if o.get('new'))
print('FB_WARDROBE', WHO, 'parts:', len(P), 'new_tris:', new_tris)

for m in bpy.data.materials:
    m.use_fake_user = False

bpy.ops.wm.save_as_mainfile(filepath=f'C:/FBExport/w/ppl/high_{WHO}.blend')

# Studio OptiX Preview Renders
if cfg.get('realistic_face'):
    sc.cycles.samples = 96
if SHOT_MODE in ('all', 'full'):
    shot('full', (-1.45, -4.25, 1.38), (0.0, 0.0, 0.96), 54, 720, 1040)
if SHOT_MODE in ('all', 'head'):
    if cfg.get('realistic_face'):
        shot('head', (-0.42, -1.32, 1.71), (0.0, 0.0, 1.60), 76, 840, 840)
    else:
        shot('head', (-0.55, -1.65, 1.72), (0.0, 0.0, 1.54), 64, 680, 680)
if SHOT_MODE in ('all', 'back'):
    shot('back', (1.75, 3.65, 1.48), (0.0, 0.0, 1.02), 54, 640, 920)

print('FB_WARDROBE_DONE', WHO)
