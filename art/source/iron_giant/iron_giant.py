"""The Tartarian Iron Giant Mk II — Multi-layered Boiler-Iron & Hammered-Brass Furnace Colossus.

Powered by art/forge/tartarian_forge.py (5-layer craft grammar):
  - 3-layer riveted boiler-iron & brass armor plates with cast-iron backing flanges & edge trim
  - Cast-iron hinged Furnace Firebox door with 16-bolt flange, ash sill, grate bars & brass valve
  - Twin circular brass steam Pressure Gauges (ivory enamel dials, needles, optical glass lenses)
  - Copper steam manifolds with brass coupling collars, 4 stepped furnace chimneys, back boiler & valves
  - Dual-stage hydraulic brass/steel pistons on arms & legs, exposed planetary gears, 3-toe foundry boots

Uses the exact skeleton & 13 clips of walkers.TITAN + walk_clips.titan_clips.
Run:
  "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup --python art/source/iron_giant/iron_giant.py -- C:/FBExport/iron_giant look bake
"""
import math, sys, os
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

REPO = Path(os.environ.get('FB_REPO', 'D:/Phoenix/nix-code/games/firebird-ue'))
sys.path.insert(0, str(REPO / 'art/forge'))
sys.path.insert(0, str(REPO / 'art/source/bad_guys'))
from tartarian_forge import ForgeBuilder, Loft, V, zblend, create_materials, setup_studio, bake_pbr_atlas
import walkers, walk_clips

A = sys.argv[sys.argv.index('--') + 1:]
OUT = Path(A[0]); OUT.mkdir(parents=True, exist_ok=True)
J = walkers.TITAN
P = {k: Vector(v) for k, v in J.items()}
F = ForgeBuilder()

# ---------------------------------------------------------------- 1. MULTI-LAYER BOILER TORSO & FIREBOX
TORSO = Loft([
    (P['pelvis'] + V(0, 0, -.12), .22, .18, 2.3),
    (P['pelvis'] + V(0, 0,  .03), .26, .21, 2.3),
    (P['spine']  + V(0, -.01, 0), .24, .20, 2.2),
    (P['chest']  + V(0, -.02, .02), .36, .27, 2.4),
    (P['chest'].lerp(P['neck'], .58) + V(0, .01, 0), .40, .29, 2.5),
    (P['neck']   + V(0, .06, -.02), .26, .22, 2.3),
])
trunk_w = zblend([(P['pelvis'].z, 'pelvis'), (P['spine'].z, 'spine'), (P['chest'].z, 'chest')])
# Layer 1 & 2: ribbed leather waist bellows & cast-iron boiler barrel
F.skin(TORSO, 'Leather', trunk_w, n=26, sides=30, t0=0.05, t1=0.52, fold=.013, folds=8)
F.skin(TORSO, 'CastIron', trunk_w, n=26, sides=32, t0=0.42, t1=0.98)

# Layer 3: 3-layer riveted boiler cuirass, dorsal carapace, copper flank ribs & heavy brass girdle
F.layered_plate(TORSO, .45, .91, -60,  60, 'Iron',   'chest',  trim_mat='Brass',  back_mat='CastIron', off=.010, th=.024, rivets=.090)
F.layered_plate(TORSO, .48, .95, 120, 240, 'Iron',   'chest',  trim_mat='Copper', back_mat='CastIron', off=.010, th=.026, rivets=.090)
F.layered_plate(TORSO, .16, .34, -168, 168, 'Brass', 'pelvis', trim_mat='Iron',   back_mat='CastIron', off=.012, th=.020, rivets=.105)
F.layered_plate(TORSO, .00, .20, -32,  32, 'GoldBrass', 'pelvis', trim_mat='Iron', back_mat='CastIron', off=.018, th=.022, rivets=.075)
for s in (-1, 1):
    F.layered_plate(TORSO, .43, .81, s * 58, s * 116, 'Copper', 'chest',  trim_mat='Brass', back_mat='CastIron', off=.008, th=.018, rivets=.088)
    F.layered_plate(TORSO, .02, .23, s * 34, s * 124, 'Iron',   'pelvis', trim_mat='Brass', back_mat='CastIron', off=.016, th=.022, rivets=.082)

# Heavy leather boiler harness straps with brass buckles across the lower waist
for s in (-1, 1):
    STRAP = Loft([
        (P['spine'] + V(s * .23, -.14, -.04), .028, .012, 2.2),
        (P['chest'] + V(s * .28, -.16, .08),  .028, .012, 2.2),
        (P['chest'].lerp(P['neck'], .72) + V(s * .22, -.20, .06), .028, .012, 2.2),
    ])
    F.skin(STRAP, 'Strap', 'chest', n=10, sides=10)
    F.buckle(P['chest'] + V(s * .26, -.22, .02), V(0, 0, 1), V(s, .3, 0), w=.048, h=.044, bar_r=.006, mat='GoldBrass', bone='chest')

# Layer 4: Hinged 16-bolt Furnace Firebox Door + Twin Circular Brass Steam Pressure Gauges!
fc = P['chest'].lerp(P['neck'], .25) + V(0, -.348, -.028)
F.furnace_firebox(fc, V(0, -1, .08), radius=.165, bone='chest')

for s in (-1, 1):
    # Real 1890s steam pressure gauges (ivory dial, dark needle, optical glass crystal) flanking the upper chest!
    gc = P['chest'].lerp(P['neck'], .68) + V(s * .215, -.285, .010)
    gn = V(s * .35, -1, .16).normalized()
    F.pressure_gauge(gc, gn, radius=.052, bone='chest')
    # Curved copper steam manifold with brass couplings linking chest gauge to back boiler
    bc_hook = P['chest'].lerp(P['neck'], .48) + V(s * .16, .26, .16)
    F.steam_pipe([
        bc_hook,
        P['neck'] + V(s * .23, .14, .20),
        P['neck'] + V(s * .26, -.06, .16),
        gc + V(s * .02, .02, .05),
    ], radius=.023, bone='chest', pipe_mat='Copper', collar_mat='GoldBrass', collars=2)

# Back riveted cylindrical copper pressure boiler + twin brass relief valves + 4 stepped exhaust chimneys
bc = P['chest'].lerp(P['neck'], .48) + V(0, .28, .02)
F.lathe(bc - V(.26, 0, 0), V(1, 0, 0),
        [(0, 0), (.15, .01), (.185, .04), (.19, .48), (.15, .51), (0, .52)], 'Copper', 'chest', 28)
for bx in (-.20, -.07, .07, .20):
    F.ring(bc + V(bx, 0, 0), V(1, 0, 0), .193, .014, 'Brass', 'chest', 26, 8)
# Twin brass steam pressure-relief valves + central waist pressure drum on the back
for s in (-1, 1):
    vc = bc + V(s * .11, .06, .185)
    F.lathe(vc, V(0, .25, 1), [(0, 0), (.036, 0), (.036, .04), (.024, .05), (.024, .09), (.042, .10), (.042, .12), (0, .12)], 'GoldBrass', 'chest', 16)
    F.gear_assembly(vc + V(0, .035, .135), V(0, .25, 1), .046, teeth=8, th=.012, mat='GoldBrass', bone='chest', hub=.35, spokes=4)
    # Tall inner furnace chimney + shorter outer vent stack
    for idx, (ox, oz, ht, rad) in enumerate(((.15, .06, .50, .056), (.31, -.01, .35, .046))):
        base = P['neck'] + V(s * ox, .23 + .02 * idx, oz - .08)
        top = base + V(s * .06, .11, ht)
        d = (top - base).normalized()
        F.rod(base, top, rad, 'Iron', 'chest', rad * .86, 18)
        for q in (.22, .56, .92):
            F.ring(base.lerp(top, q), d, rad * (1.03 - .10 * q), .012, 'Brass', 'chest', 18, 8)
        F.lathe(top - d * .01, d, [(rad * .90, 0), (rad * 1.18, .02), (rad * .74, .055), (0, .055)], 'Copper', 'chest', 18)
        F.bolt_ring(base.lerp(top, .92) + d * .008, d, rad * .95, 6, r=.007, mat='Steel', bone='chest')

# ---------------------------------------------------------------- 2. CAST-IRON DIVING-FURNACE WAR HELM
NECK = Loft([
    (P['neck'] + V(0, .02, -.05), .145, .135, 2.0),
    (P['neck'].lerp(P['head'], .55), .125, .118, 2.0),
    (P['head'] + V(0, .01, -.04), .118, .112, 2.0),
])
F.skin(NECK, 'Leather', zblend([(P['neck'].z - .04, 'chest'), (P['neck'].z + .04, 'neck'), (P['head'].z, 'head')]),
       n=14, sides=22, fold=.012, folds=5)
F.ring(P['neck'] + V(0, .01, -.02), V(0, -.25, 1).normalized(), .170, .024, 'Brass', 'chest', 28, 10)
F.bolt_ring(P['neck'] + V(0, -.01, .005), V(0, -.25, 1).normalized(), .170, 10, r=.009, mat='Steel', bone='chest')

hc = P['head'] + V(0, -.04, .06)
HELM = Loft([
    (hc + V(0, .01, -.13), .125, .132, 2.2),
    (hc + V(0, -.01, -.04), .145, .155, 2.3),
    (hc + V(0, -.01,  .06), .142, .150, 2.2),
    (hc + V(0,  .01,  .15), .105, .115, 2.1),
    (hc + V(0,  .02,  .21), .045, .052, 2.0),
])
F.skin(HELM, 'Iron', 'head', n=20, sides=26)
F.ring(hc + V(0, -.01, .055), V(0, -.08, 1).normalized(), .150, .016, 'GoldBrass', 'head', 26, 10)
F.bolt_ring(hc + V(0, -.01, .058), V(0, -.08, 1).normalized(), .152, 12, r=.0075, mat='Steel', bone='head')
for s in (-1, 1):
    # Recessed brass-bezeled optical amber-glass eye lenses + riveted side ear-vents
    ec = hc + V(s * .058, -.148, .016)
    en = V(s * .32, -1, .05).normalized()
    F.ring(ec, en, .037, .012, 'GoldBrass', 'head', 22, 8)
    F.lathe(ec - en * .006, en, [(0, 0), (.033, 0), (.033, .014), (.020, .021), (0, .023)], 'AmberGlass', 'head', 18)
    F.ring(hc + V(s * .142, 0, -.01), V(s, 0, 0), .040, .011, 'Brass', 'head', 16, 8)
    F.rivet(hc + V(s * .152, 0, -.01), V(s, 0, 0), 'head', .014, 'Steel')
# Riveted brass ventilator jaw grille proudly mounted on the lower helm
F.ring(hc + V(0, -.150, -.068), V(0, -1, -.10).normalized(), .063, .011, 'GoldBrass', 'head', 22, 8)
for vx in (-.044, -.022, 0., .022, .044):
    F.rod(hc + V(vx, -.163, -.026), hc + V(vx * .86, -.153, -.112), .0085, 'Brass', 'head', sides=8)
# 3-layer stepped Tartarian filigree helm crest
F.filigree_crest([
    hc + V(0, -.11, .11),
    hc + V(0, -.02, .25),
    hc + V(0,  .09, .29),
    hc + V(0,  .17, .14),
], half_w=.017, bone='head', mat='GoldBrass', side_mat='CastIron')

# ---------------------------------------------------------------- 3. ARTICULATED HYDRAULIC ARMS & 3-LAYER PAULDRONS
for s, t in ((-1, 'L'), (1, 'R')):
    m = lambda p: V(p[0] * s, p[1], p[2])
    sh, el, wr = m(J['shoulder']), m(J['elbow']), m(J['wrist'])
    ua, fa, hd = 'upper_arm.' + t, 'forearm.' + t, 'hand.' + t
    d1, d2 = (el - sh).normalized(), (wr - el).normalized()

    F.gear_assembly(sh + V(s * .05, 0, .02), V(s, 0, .15), .148, teeth=12, th=.034, mat='Brass', bone=ua, hub=.40, spokes=5)
    PAU = Loft([
        (sh + V(-s * .08, 0, .18), .14, .15, 2.3),
        (sh + V(s * .04, 0, .08),  .22, .22, 2.4),
        (sh + d1 * .18 + V(s * .05, 0, 0), .20, .20, 2.3),
        (sh + d1 * .30 + V(s * .03, 0, 0), .15, .15, 2.2),
    ])
    F.layered_plate(PAU, .02, .50, s * 20, s * 165, 'Iron',  ua, trim_mat='GoldBrass', back_mat='CastIron', off=.014, th=.026, rivets=.075)
    F.layered_plate(PAU, .42, .78, s * 25, s * 160, 'Brass', ua, trim_mat='Iron',      back_mat='CastIron', off=.010, th=.022, rivets=.075)
    F.layered_plate(PAU, .72, .98, s * 30, s * 155, 'Iron',  ua, trim_mat='GoldBrass', back_mat='CastIron', off=.006, th=.018, rivets=.075)

    # Upper arm leather bellows + dual-stage hydraulic piston actuator + iron armguard
    UA = Loft([(sh, .12, .12), (sh.lerp(el, .5), .105, .105), (el, .095, .095)])
    F.skin(UA, 'Leather', ua, n=14, sides=18, fold=.010, folds=5)
    F.hydraulic_piston(sh + V(s * .10, -.075, -.05), el + V(s * .085, -.065, .02), radius=.025, bone=ua, cyl_mat='Brass', rod_mat='Steel')
    F.layered_plate(UA, .26, .88, s * 20, s * 160, 'Iron', ua, trim_mat='Brass', back_mat='CastIron', off=.012, th=.018, rivets=.070)

    # Elbow heavy iron hinge drum + planetary brass gear
    F.lathe(el - V(s * .11, 0, 0), V(s, 0, 0), [(0, 0), (.085, 0), (.098, .02), (.098, .20), (.085, .22), (0, .22)], 'CastIron', fa, 20)
    F.gear_assembly(el + V(s * .118, 0, 0), V(s, 0, 0), .082, teeth=10, th=.024, mat='GoldBrass', bone=fa, hub=.38, spokes=4)

    # Flared riveted boiler-iron vambrace + outer hydraulic forearm piston + copper bands + heavy brass cuff
    FA = Loft([(el, .105, .105, 2.2), (el.lerp(wr, .38), .142, .132, 2.4), (el.lerp(wr, .78), .128, .120, 2.3), (wr, .096, .092, 2.2)])
    F.skin(FA, 'Iron', fa, n=16, sides=22)
    F.layered_plate(FA, .10, .86, s * 15, s * 170, 'Brass', fa, trim_mat='Iron', back_mat='CastIron', off=.010, th=.018, rivets=.070)
    F.hydraulic_piston(el + V(s * .07, .09, -.03), wr + V(s * .06, .07, .05), radius=.020, bone=fa, cyl_mat='Copper', rod_mat='Steel')
    F.ring(el.lerp(wr, .22), d2, .144, .014, 'Copper', fa, 20, 8)
    F.ring(wr - d2 * .02, d2, .110, .019, 'GoldBrass', hd, 20, 10)

    # Articulated 4-fingered + opposable-thumb forged-iron siege gauntlet with brass knuckle caps
    out = V(s * .9, -.25, .15).normalized(); side = d2.cross(out).normalized()
    palm = wr + d2 * .09
    PLM = Loft([(wr, .085, .062, 2.4), (palm, .096, .068, 2.5), (palm + d2 * .075, .090, .056, 2.4)])
    F.skin(PLM, 'CastIron', hd, n=8, sides=16)
    F.layered_plate(PLM, .15, .90, s * 20, s * 160, 'GoldBrass', hd, trim_mat='Iron', back_mat='CastIron', off=.008, th=.014, rivets=.050)
    for k in range(4):
        f0 = palm + d2 * .070 + side * (k - 1.5) * .044 + out * .012
        f1 = f0 + d2 * .078 + out * .006
        f2 = f1 + d2 * .062 - out * .042
        F.sphere_pad(f0, .024, .024, .024, 'GoldBrass', hd, 10, 8)
        F.rod(f0, f1, .022, 'Iron', hd, .019, 10)
        F.sphere_pad(f1, .021, .021, .021, 'Brass', hd, 10, 8)
        F.rod(f1, f2, .018, 'GoldBrass', hd, .014, 10)
    th0 = palm - d2 * .015 - side * s * .085
    th1 = th0 + d2 * .082 - side * s * .038 - out * .028
    F.rod(th0, th1, .025, 'GoldBrass', hd, .018, 10)

# ---------------------------------------------------------------- 4. PISTON-DRIVEN LEGS & FOUNDRY SABATONS
for s, t in ((-1, 'L'), (1, 'R')):
    m = lambda p: V(p[0] * s, p[1], p[2])
    hp, kn, an, to = m(J['hip']), m(J['knee']), m(J['ankle']), m(J['toe'])
    th_b, sn_b, ft_b = 'thigh.' + t, 'shin.' + t, 'foot.' + t

    TH = Loft([(hp, .155, .145, 2.2), (hp.lerp(kn, .45), .142, .135, 2.2), (kn, .112, .112, 2.1)])
    F.skin(TH, 'Leather', th_b, n=14, sides=20, fold=.012, folds=5)
    F.layered_plate(TH, .08, .88, -110, 110, 'Iron', th_b, trim_mat='Brass', back_mat='CastIron', off=.014, th=.022, rivets=.080)

    F.lathe(kn - V(s * .12, 0, 0), V(s, 0, 0), [(0, 0), (.092, 0), (.106, .02), (.106, .22), (.092, .24), (0, .24)], 'CastIron', sn_b, 20)
    F.gear_assembly(kn + V(s * .128, 0, 0), V(s, 0, 0), .088, teeth=10, th=.024, mat='GoldBrass', bone=sn_b, hub=.38, spokes=4)
    KCAP = Loft([
        (kn + V(0, -.145, .105), .072, .042, 2.4),
        (kn + V(0, -.168, .010), .100, .054, 2.5),
        (kn + V(0, -.135, -.095), .070, .038, 2.3),
    ])
    F.skin(KCAP, 'GoldBrass', sn_b, n=10, sides=16)
    F.rivet(kn + V(0, -.215, .010), V(0, -1, 0), sn_b, .016, 'Steel')

    SN = Loft([(kn, .122, .120, 2.3), (kn.lerp(an, .38), .136, .130, 2.4), (kn.lerp(an, .78), .114, .112, 2.3), (an, .102, .102, 2.2)])
    F.skin(SN, 'Iron', sn_b, n=16, sides=22)
    F.layered_plate(SN, .10, .90, -100, 100, 'Brass', sn_b, trim_mat='Iron', back_mat='CastIron', off=.010, th=.020, rivets=.075)
    F.hydraulic_piston(kn + V(0, .12, -.04), an + V(0, .10, .06), radius=.028, bone=sn_b, cyl_mat='Copper', rod_mat='Steel')

    F.lathe(an - V(s * .10, 0, 0), V(s, 0, 0), [(0, 0), (.072, 0), (.082, .02), (.082, .18), (.072, .20), (0, .20)], 'Brass', ft_b, 18)
    heel = V(an.x, an.y + .06, .065); ball = V(to.x, to.y + .08, .065)
    FT = Loft([(heel, .098, .068, 2.5), (heel.lerp(ball, .5), .122, .078, 2.5), (ball, .115, .062, 2.4)])
    F.skin(FT, 'CastIron', ft_b, n=12, sides=20)
    F.layered_plate(FT, .10, .92, -85, 85, 'Brass', ft_b, trim_mat='Iron', back_mat='CastIron', off=.008, th=.016, rivets=.060)
    for k in (-1, 0, 1):
        tr = ball + V(k * .078, -.01, -.010)
        F.rod(tr, tr + V(k * .022, -.118, -.022), .038, 'Iron', ft_b, .026, 12)
        F.ring(tr + V(k * .010, -.055, -.010), V(k * .2, -1, -.2).normalized(), .037, .009, 'GoldBrass', ft_b, 12, 6)

# ---------------------------------------------------------------- into Blender, Studio Renders & 4K PBR Bake
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
MAT, mat_fn = create_materials()
ref, _ = walkers.titan()
me = bpy.data.meshes.new('SK_FB_IronGiant'); me.from_pydata([tuple(v) for v in F.v], [], F.f)
for k in F.slots: me.materials.append(MAT[k])
me.polygons.foreach_set('material_index', F.m)
ob = bpy.data.objects.new('SK_FB_IronGiant', me); sc.collection.objects.link(ob)
for n in ref.rest: ob.vertex_groups.new(name=n)
for i, w in enumerate(F.w):
    for n, x in w.items():
        if x > .001 and n in ob.vertex_groups: ob.vertex_groups[n].add([i], x, 'REPLACE')
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(42))
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
print('FB_GIANT tris', sum(len(p.vertices) - 2 for p in me.polygons), 'height %.2f' % max(v.z for v in F.v), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'iron_giant_high.blend'))

if 'look' in A:
    shot = setup_studio(OUT, mat_fn, use_cpu=('cpu' in A))
    shot('three', (-2.4, -3.5, 1.55), (0, 0, 1.02), 55, 1080, 960)
    shot('side',  (-4.2, -0.2, 1.15), (0, 0, 1.00), 58, 1000, 900)
    shot('head',  (-0.65, -1.78, 1.56), (0, -.25, 1.44), 68, 900, 800)
    shot('back',  ( 2.3,  3.2, 1.75), (0, 0, 1.05), 55, 960, 860)

if 'bake' in A:
    c_img, n_img, orm_img = bake_pbr_atlas(ob, me, OUT, 'T_IG', size=4096, ao_samples=36)
    glass_slots = {F.slots.index(s) for s in ('Glass', 'AmberGlass') if s in F.slots}
    idx = [1 if p.material_index in glass_slots else 0 for p in me.polygons]
    me.materials.clear()
    man = bpy.data.materials.new('M_BG_Man'); man.use_nodes = True; n, l = man.node_tree.nodes, man.node_tree.links; p = n['Principled BSDF']
    c = n.new('ShaderNodeTexImage'); c.image = c_img; o = n.new('ShaderNodeTexImage'); o.image = orm_img; sp = n.new('ShaderNodeSeparateColor')
    nm = n.new('ShaderNodeTexImage'); nm.image = n_img; nn = n.new('ShaderNodeNormalMap')
    l.new(c.outputs[0], p.inputs['Base Color']); l.new(o.outputs[0], sp.inputs[0]); l.new(sp.outputs[1], p.inputs['Roughness']); l.new(sp.outputs[2], p.inputs['Metallic'])
    l.new(nm.outputs[0], nn.inputs['Color']); l.new(nn.outputs[0], p.inputs['Normal'])
    gl = bpy.data.materials.new('M_BG_Glow'); gl.diffuse_color = (.18, .05, .01, 1); gl.use_nodes = True
    gl.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.16, .048, .008, 1)
    gl.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .07
    me.materials.append(man); me.materials.append(gl); me.polygons.foreach_set('material_index', idx); me.update()

    dummy, rig = ref.build([man]); bpy.data.objects.remove(dummy); ref.obj = ob; ob.parent = rig; ob.modifiers.new('Skin', 'ARMATURE').object = rig
    walk_clips.titan_clips(ref, J)
    for a in bpy.data.actions: a.name = a.name.replace('A_Titan_', 'A_IronGiant_')
    for t_nla in rig.animation_data.nla_tracks:
        t_nla.name = t_nla.name.replace('A_Titan_', 'A_IronGiant_'); t_nla.mute = False; t_nla.strips[0].name = t_nla.name
    for o2 in bpy.context.selected_objects: o2.select_set(False)
    ob.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig; sc.render.fps = 30
    bpy.ops.export_scene.fbx(filepath=str(OUT / 'SK_FB_IronGiant.fbx'), use_selection=True, object_types={'MESH', 'ARMATURE'},
                             axis_forward='-Y', axis_up='Z', apply_unit_scale=True, mesh_smooth_type='FACE', use_tspace=False,
                             add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=True, bake_anim_simplify_factor=0)
    for t_nla in rig.animation_data.nla_tracks: t_nla.mute = True
    print('FB_GIANT_FBX', len(bpy.data.actions), 'clips', flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'iron_giant_game.blend'))
    print('FB_GIANT_OK', flush=True)
