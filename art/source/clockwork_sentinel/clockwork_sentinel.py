"""The Clockwork Sentinel (SK_FB_Sentinel) — sculpted directly from art/concepts/enemy_clockwork_sentinel.jpg
using the Tartarian Forge Design System (matching Clockwork Hound):
  - Riveted antique-brass diving-bell helm with twin protruding optical glass goggles, respirator snout & ear vents
  - Open-chest riveted brass cuirass framing meshed internal clockwork gears + shoulder leather-buckle straps
  - Oversized brass trefoil clockwork winding key protruding diagonally from the upper back
  - Ribbed oiled-leather waist & elbow bellows, angled hip strap, riveted brass-over-iron limbs & articulated hands

Uses the exact walkers.HUSK skeleton + walk_clips.husk_clips.
Run:
  "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup --python art/source/clockwork_sentinel/clockwork_sentinel.py -- C:/FBExport/clockwork_sentinel look bake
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
ref, J = walkers.husk()
P = {k: Vector(v) for k, v in J.items()}
F = ForgeBuilder()

# 1. Ribbed Leather Waist Bellows, Riveted Brass Open-Gear Cuirass & Iconic Back Winding Key
TORSO = Loft([
    (P['pelvis'] + V(0, 0, -.12), .155, .135, 2.3),
    (P['pelvis'] + V(0, 0,  .02), .175, .148, 2.3),
    (P['spine']  + V(0, -.01, 0), .155, .132, 2.2),
    (P['chest']  + V(0, -.01, .02), .225, .175, 2.4),
    (P['chest'].lerp(P['neck'], .62), .245, .180, 2.4),
    (P['neck']   + V(0, .03, -.02), .140, .125, 2.2),
])
trunk_w = zblend([(P['pelvis'].z, 'pelvis'), (P['spine'].z, 'spine'), (P['chest'].z, 'chest')])
F.skin(TORSO, 'Leather',  trunk_w, n=26, sides=28, t0=0.14, t1=0.58, fold=.013, folds=8)
F.skin(TORSO, 'CastIron', trunk_w, n=24, sides=30, t0=0.48, t1=0.98)
F.skin(TORSO, 'Brass',    'pelvis', n=14, sides=24, t0=0.00, t1=0.26)
# Angled leather-and-brass hip belt framing the brass pelvis
F.plate(TORSO, .16, .27, -172, 172, 'Strap', 'pelvis', off=.010, th=.013, nt=4, na=20, rivets=.065, rmat='GoldBrass')
# Riveted brass back carapace & framing chest border around the open clockwork gear bay
F.layered_plate(TORSO, .50, .95, 118, 242, 'Brass', 'chest', trim_mat='GoldBrass', back_mat='CastIron', off=.008, th=.018, rivets=.065)
F.plate(TORSO, .50, .58, -68, 68, 'Brass', 'chest', off=.012, th=.020, nt=4, na=14, rivets=.055, lip=True, rmat='Steel')
F.plate(TORSO, .86, .95, -62, 62, 'Brass', 'chest', off=.012, th=.020, nt=4, na=14, rivets=.055, lip=True, rmat='Steel')
F.plate(TORSO, .52, .94, -10, 10, 'Brass', 'chest', off=.014, th=.022, nt=8, na=4, rivets=.055, lip=True, rmat='Steel')
for s in (-1, 1):
    F.plate(TORSO, .52, .92, s * 52, s * 118, 'Brass', 'chest', off=.010, th=.018, nt=8, na=8, rivets=.060, lip=True, rmat='Steel')
    # Shoulder leather-and-brass fastening straps (concept sheet collar straps!)
    F.buckle(P['chest'].lerp(P['neck'], .76) + V(s * .11, -.165, .04), V(0, 1, .35), V(1, 0, 0), w=.036, h=.034, bar_r=.005, mat='GoldBrass', bone='chest')
    sh_s = V(J['shoulder'][0] * s, J['shoulder'][1], J['shoulder'][2])
    F.rod(P['neck'] + V(s * .06, .01, -.04), sh_s, .072, 'CastIron', 'chest', .068, 16)

# Exposed Meshed Clockwork Gears gleaming right inside BOTH open chest windows (concept sheet centerpiece!)
cw_pt = P['chest'].lerp(P['neck'], .42)
cw_y = cw_pt.y - .188
cw_z = cw_pt.z
F.gear_assembly(V(-.085, cw_y - .015, cw_z + .035), V(-.22, -1, .08), .058, teeth=12, th=.020, mat='GoldBrass', bone='chest', hub=.36, spokes=5)
F.gear_assembly(V(-.060, cw_y - .008, cw_z - .036), V(-.18, -1, .08), .042, teeth=9,  th=.018, mat='Steel',     bone='chest', hub=.38, spokes=4)
F.gear_assembly(V( .085, cw_y - .015, cw_z + .032), V( .22, -1, .08), .060, teeth=12, th=.020, mat='GoldBrass', bone='chest', hub=.36, spokes=5)
F.gear_assembly(V( .058, cw_y - .008, cw_z - .038), V( .18, -1, .08), .044, teeth=10, th=.018, mat='Copper',    bone='chest', hub=.38, spokes=4)
F.gear_assembly(V( .118, cw_y + .004, cw_z - .018), V( .28, -1, .08), .036, teeth=8,  th=.016, mat='Steel',     bone='chest', hub=.38, spokes=4)

# Iconic Oversized Brass Trefoil Clockwork Winding Key protruding clearly above the left shoulder!
k_base = P['chest'].lerp(P['neck'], .58) + V(.10, .17, .06)
k_dir = V(.52, .45, .72).normalized()
k_tip = k_base + k_dir * .32
F.ring(k_base, k_dir, .048, .013, 'CastIron', 'chest', 18, 8)
F.rod(k_base, k_tip, .020, 'GoldBrass', 'chest', .018, 16)
F.ring(k_base.lerp(k_tip, .45), k_dir, .028, .009, 'Brass', 'chest', 16, 6)
ku = k_dir.orthogonal().normalized(); kv = k_dir.cross(ku)
for off_u, off_v, rad_k in ((0, .072, .058), (-.058, -.032, .046), (.058, -.032, .046)):
    F.ring(k_tip + k_dir * .045 + ku * off_u + kv * off_v, k_dir.cross(ku) if abs(off_u) < .01 else k_dir.cross(ku * off_u + kv * off_v),
           rad_k, .013, 'GoldBrass', 'chest', 22, 8)

# 2. Riveted Antique-Brass Diving-Bell Helm, Protruding Optical Goggles & Respirator Snout
NECK = Loft([
    (P['neck'] + V(0, .01, -.05), .105, .100, 2.0),
    (P['neck'].lerp(P['head'], .55), .088, .084, 2.0),
    (P['head'] + V(0, .01, -.04), .086, .082, 2.0),
])
F.skin(NECK, 'Leather', zblend([(P['neck'].z - .04, 'chest'), (P['neck'].z + .03, 'neck'), (P['head'].z, 'head')]),
       n=14, sides=20, fold=.010, folds=6)
F.ring(P['neck'] + V(0, 0, -.02), V(0, -.2, 1).normalized(), .122, .015, 'Brass', 'chest', 24, 8)

hc = P['head'] + V(0, -.03, .06)
HELM = Loft([
    (hc + V(0, .01, -.105), .092, .100, 2.1),
    (hc + V(0, -.01, -.01), .114, .122, 2.1),
    (hc + V(0, -.01,  .075), .106, .112, 2.1),
    (hc + V(0,  .01,  .145), .068, .074, 2.0),
    (hc + V(0,  .02,  .175), .024, .028, 2.0),
])
F.skin(HELM, 'Brass', 'head', n=20, sides=26)
# Riveted central seam strip over crown + twin protruding optical glass goggles + respirator snout + ear vents
F.filigree_crest([hc + V(0, -.08, .10), hc + V(0, -.01, .185), hc + V(0, .09, .145), hc + V(0, .12, .04)],
                 half_w=.010, bone='head', mat='GoldBrass', side_mat='CastIron')
for s in (-1, 1):
    ec = hc + V(s * .048, -.124, .014); en = V(s * .28, -1, .04).normalized()
    F.lathe(ec - en * .018, en, [(0, 0), (.036, 0), (.038, .026), (.032, .034), (0, .034)], 'Brass', 'head', 22)
    F.ring(ec + en * .016, en, .034, .009, 'GoldBrass', 'head', 22, 8)
    F.lathe(ec + en * .010, en, [(0, 0), (.029, 0), (.029, .012), (.018, .020), (0, .022)], 'Glass', 'head', 18)
    # Ribbed circular brass ear-vents
    ev = hc + V(s * .112, .005, .008)
    F.lathe(ev - V(s * .01, 0, 0), V(s, 0, 0), [(0, 0), (.038, 0), (.040, .018), (.030, .026), (0, .026)], 'GoldBrass', 'head', 18)
    F.bolt_ring(ev + V(s * .018, 0, 0), V(s, 0, 0), .024, 6, r=.0045, mat='CastIron', bone='head')
# Circular brass respirator snout filter on the lower jaw
sn_c = hc + V(0, -.125, -.058); sn_n = V(0, -1, -.18).normalized()
F.lathe(sn_c - sn_n * .014, sn_n, [(0, 0), (.042, 0), (.044, .024), (.036, .032), (0, .032)], 'Brass', 'head', 20)
F.ring(sn_c + sn_n * .020, sn_n, .035, .008, 'GoldBrass', 'head', 20, 8)
F.lathe(sn_c + sn_n * .016, sn_n, [(0, 0), (.028, 0), (.028, .010), (0, .010)], 'CastIron', 'head', 16)

# 3. Domed Brass Pauldrons, Leather-Bellows Arms, Riveted Vambraces & Mechanical Hands
for s, t in ((-1, 'L'), (1, 'R')):
    m = lambda p: V(p[0] * s, p[1], p[2])
    sh, el, wr = m(J['shoulder']), m(J['elbow']), m(J['wrist'])
    ua, fa, hd = 'upper_arm.' + t, 'forearm.' + t, 'hand.' + t
    d1, d2 = (el - sh).normalized(), (wr - el).normalized()
    F.gear_assembly(sh + V(s * .02, 0, .01), V(s, 0, .1), .088, teeth=10, th=.022, mat='CastIron', bone=ua, hub=.38, spokes=4)
    PAU = Loft([(sh + V(-s * .05, 0, .11), .095, .10, 2.3), (sh + V(s * .03, 0, .04), .142, .142, 2.4), (sh + d1 * .24, .105, .105, 2.2)])
    F.layered_plate(PAU, .04, .92, s * 18, s * 165, 'Brass', ua, trim_mat='GoldBrass', back_mat='CastIron', off=.008, th=.018, rivets=.058)
    UA = Loft([(sh, .078, .078), (sh.lerp(el, .5), .068, .068), (el, .062, .062)])
    F.skin(UA, 'Leather', ua, n=14, sides=18, fold=.009, folds=6)
    F.layered_plate(UA, .28, .82, s * 22, s * 158, 'Iron', ua, trim_mat='Brass', back_mat='CastIron', off=.008, th=.012, rivets=.055)
    F.gear_assembly(el + V(s * .072, 0, 0), V(s, 0, 0), .058, teeth=10, th=.018, mat='GoldBrass', bone=fa, hub=.38, spokes=4)
    FA = Loft([(el, .068, .068), (el.lerp(wr, .40), .086, .082), (wr, .058, .056)])
    F.skin(FA, 'Iron', fa, n=14, sides=18)
    F.layered_plate(FA, .10, .88, s * 18, s * 165, 'Brass', fa, trim_mat='GoldBrass', back_mat='CastIron', off=.007, th=.014, rivets=.052)
    # Two dark-leather cinch straps around the forearm vambrace
    for q in (.28, .66):
        F.ring(el.lerp(wr, q), d2, .084 - .016 * q, .009, 'Strap', fa, 20, 8)
    F.ring(wr - d2 * .012, d2, .064, .012, 'GoldBrass', hd, 18, 8)
    # Articulated mechanical brass & steel hand
    out = V(s * .9, -.25, .15).normalized(); side = d2.cross(out).normalized()
    palm = wr + d2 * .065
    PLM = Loft([(wr, .055, .040, 2.3), (palm, .060, .042, 2.4), (palm + d2 * .048, .056, .036, 2.3)])
    F.skin(PLM, 'CastIron', hd, n=8, sides=14)
    F.layered_plate(PLM, .15, .90, s * 20, s * 160, 'GoldBrass', hd, trim_mat='Steel', back_mat='CastIron', off=.005, th=.009, rivets=.038)
    for k in range(4):
        f0 = palm + d2 * .046 + side * (k - 1.5) * .026 + out * .008
        f1 = f0 + d2 * .050 + out * .004
        f2 = f1 + d2 * .040 - out * .030
        F.sphere_pad(f0, .014, .014, .014, 'GoldBrass', hd, 8, 6)
        F.rod(f0, f1, .013, 'Brass', hd, .011, 8)
        F.rod(f1, f2, .011, 'Steel', hd, .0085, 8)
    th0 = palm - d2 * .010 - side * s * .052
    F.rod(th0, th0 + d2 * .054 - side * s * .022 - out * .018, .015, 'Brass', hd, .011, 8)

# 4. Exposed Hip Gears, Riveted Brass-Over-Iron Legs, Domed Kneecaps & Strapped Boots
for s, t in ((-1, 'L'), (1, 'R')):
    m = lambda p: V(p[0] * s, p[1], p[2])
    hp, kn, an, to = m(J['hip']), m(J['knee']), m(J['ankle']), m(J['toe'])
    th_b, sn_b, ft_b = 'thigh.' + t, 'shin.' + t, 'foot.' + t
    F.gear_assembly(hp + V(s * .06, 0, .02), V(s, 0, 0), .078, teeth=10, th=.020, mat='Steel', bone=th_b, hub=.38, spokes=4)
    TH = Loft([(hp, .105, .100, 2.2), (hp.lerp(kn, .48), .098, .094, 2.2), (kn, .078, .078, 2.1)])
    F.skin(TH, 'Iron', th_b, n=14, sides=20)
    F.layered_plate(TH, .10, .88, -100, 100, 'Brass', th_b, trim_mat='GoldBrass', back_mat='CastIron', off=.008, th=.015, rivets=.060)
    # Knee gear-pivot & domed brass kneecap
    F.gear_assembly(kn + V(s * .085, 0, 0), V(s, 0, 0), .062, teeth=10, th=.018, mat='GoldBrass', bone=sn_b, hub=.38, spokes=4)
    F.sphere_pad(kn + V(0, -.092, .01), .064, .048, .072, 'GoldBrass', sn_b, 14, 10)
    SN = Loft([(kn, .084, .084, 2.2), (kn.lerp(an, .42), .092, .088, 2.3), (an, .072, .072, 2.2), (an + V(0, 0, -.06), .068, .068, 2.1)])
    F.skin(SN, 'Iron', sn_b, n=14, sides=20)
    F.layered_plate(SN, .10, .86, -98, 98, 'Brass', sn_b, trim_mat='GoldBrass', back_mat='CastIron', off=.007, th=.014, rivets=.058)
    F.hydraulic_piston(kn + V(0, .088, -.03), an + V(0, .078, .04), radius=.018, bone=sn_b, cyl_mat='Copper', rod_mat='Steel')
    # Riveted brass-and-iron strapped boot
    heel = V(an.x, an.y + .04, .052); ball = V(to.x, to.y + .02, .046)
    BOOT = Loft([
        (an + V(0, 0, .01), .068, .066, 2.2), (heel, .070, .050, 2.3),
        (ball, .076, .044, 2.3), (ball + V(0, -.072, -.008), .058, .032, 2.1),
    ])
    F.skin(BOOT, 'Brass', ft_b, n=14, sides=18)
    F.plate(BOOT, .32, .62, -105, 105, 'CastIron', ft_b, off=.005, th=.012, nt=4, na=10, rivets=.045, rmat='GoldBrass')

# ---------------------------------------------------------------- into Blender, Studio Renders & 4K PBR Bake
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
MAT, mat_fn = create_materials()
me = bpy.data.meshes.new('SK_FB_Sentinel'); me.from_pydata([tuple(v) for v in F.v], [], F.f)
for k in F.slots: me.materials.append(MAT[k])
me.polygons.foreach_set('material_index', F.m)
ob = bpy.data.objects.new('SK_FB_Sentinel', me); sc.collection.objects.link(ob)
for n in ref.rest: ob.vertex_groups.new(name=n)
for i, w in enumerate(F.w):
    for n, x in w.items():
        if x > .001 and n in ob.vertex_groups: ob.vertex_groups[n].add([i], x, 'REPLACE')
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(42))
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
print('FB_SENTINEL tris', sum(len(p.vertices) - 2 for p in me.polygons), 'height %.2f' % max(v.z for v in F.v), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'clockwork_sentinel_high.blend'))

if 'look' in A:
    shot = setup_studio(OUT, mat_fn, use_cpu=('cpu' in A))
    shot('three', (-2.1, -3.3, 1.45), (0, 0, .98), 56, 1000, 960)
    shot('head',  (-0.55, -1.48, 1.62), (0, -.22, 1.60), 70, 860, 760)
    shot('back',  ( 2.1,  3.1, 1.65), (0, 0, 1.05), 56, 920, 860)

if 'bake' in A:
    c_img, n_img, orm_img = bake_pbr_atlas(ob, me, OUT, 'T_CS', size=4096, ao_samples=32)
    glass_slots = {F.slots.index(s) for s in ('Glass', 'AmberGlass') if s in F.slots}
    idx = [1 if p.material_index in glass_slots else 0 for p in me.polygons]
    me.materials.clear()
    man = bpy.data.materials.new('M_BG_Man'); man.use_nodes = True; n, l = man.node_tree.nodes, man.node_tree.links; p = n['Principled BSDF']
    c = n.new('ShaderNodeTexImage'); c.image = c_img; o = n.new('ShaderNodeTexImage'); o.image = orm_img; sp = n.new('ShaderNodeSeparateColor')
    nm = n.new('ShaderNodeTexImage'); nm.image = n_img; nn = n.new('ShaderNodeNormalMap')
    l.new(c.outputs[0], p.inputs['Base Color']); l.new(o.outputs[0], sp.inputs[0]); l.new(sp.outputs[1], p.inputs['Roughness']); l.new(sp.outputs[2], p.inputs['Metallic'])
    l.new(nm.outputs[0], nn.inputs['Color']); l.new(nn.outputs[0], p.inputs['Normal'])
    gl = bpy.data.materials.new('M_BG_Glow'); gl.diffuse_color = (.04, .05, .07, 1); gl.use_nodes = True
    gl.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.02, .03, .04, 1)
    gl.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .05
    me.materials.append(man); me.materials.append(gl); me.polygons.foreach_set('material_index', idx); me.update()

    dummy, rig = ref.build([man]); bpy.data.objects.remove(dummy); ref.obj = ob; ob.parent = rig; ob.modifiers.new('Skin', 'ARMATURE').object = rig
    walk_clips.husk_clips(ref, J)
    for a in bpy.data.actions: a.name = a.name.replace('A_Husk_', 'A_Sentinel_')
    for t_nla in rig.animation_data.nla_tracks:
        t_nla.name = t_nla.name.replace('A_Husk_', 'A_Sentinel_'); t_nla.mute = False; t_nla.strips[0].name = t_nla.name
    for o2 in bpy.context.selected_objects: o2.select_set(False)
    ob.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig; sc.render.fps = 30
    bpy.ops.export_scene.fbx(filepath=str(OUT / 'SK_FB_Sentinel.fbx'), use_selection=True, object_types={'MESH', 'ARMATURE'},
                             axis_forward='-Y', axis_up='Z', apply_unit_scale=True, mesh_smooth_type='FACE', use_tspace=False,
                             add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=True, bake_anim_simplify_factor=0)
    for t_nla in rig.animation_data.nla_tracks: t_nla.mute = True
    print('FB_SENTINEL_FBX', len(bpy.data.actions), 'clips', flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'clockwork_sentinel_game.blend'))
    print('FB_SENTINEL_OK', flush=True)
