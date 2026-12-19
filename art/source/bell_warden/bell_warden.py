"""The Brass Bellkeeper (SK_FB_BellWarden) — forged in ~120 lines using the Tartarian Forge Design System.

Replaces the old stone Bellkeeper with a towering 1890s Tartarian monastic bell-carrier:
  - Riveted hammered-iron & dyed-cloth monastic coat-armor with pleated lower tassets & censer belt
  - Cast-iron cathedral miter helm with dual optical amber-glass goggles & filigree brass crest
  - Sweeping arched forged-iron & copper Belfry Yoke suspending a true turned Tartarian bronze cathedral bell
  - Heavy brass-bound oak Bell Mallet in hand.R

Uses the exact walkers.KEEPER skeleton (including the swinging 'bell' bone!) & walk_clips.keeper_clips.
Run:
  "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup --python art/source/bell_warden/bell_warden.py -- C:/FBExport/bell_warden look bake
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
J = walkers.KEEPER
P = {k: Vector(v) for k, v in J.items()}
F = ForgeBuilder()

# 1. Tall monastic dyed-cloth & riveted iron torso + brass tuning resonators + pleated robe tassets
TORSO = Loft([
    (P['pelvis'] + V(0, 0, -.12), .16, .14, 2.2),
    (P['pelvis'] + V(0, 0,  .04), .19, .16, 2.2),
    (P['spine']  + V(0, -.01, 0), .18, .15, 2.2),
    (P['chest']  + V(0, -.02, .02), .25, .20, 2.3),
    (P['chest'].lerp(P['neck'], .60), .27, .21, 2.4),
    (P['neck']   + V(0, .03, -.02), .17, .15, 2.2),
])
trunk_w = zblend([(P['pelvis'].z, 'pelvis'), (P['spine'].z, 'spine'), (P['chest'].z, 'chest')])
F.skin(TORSO, 'Cloth', trunk_w, n=24, sides=28, t0=0.0, t1=0.98, fold=.008, folds=6)
F.layered_plate(TORSO, .44, .92, -55,  55, 'Iron',  'chest',  trim_mat='GoldBrass', back_mat='CastIron', off=.008, th=.018, rivets=.072)
F.layered_plate(TORSO, .46, .94, 125, 235, 'Iron',  'chest',  trim_mat='Copper',    back_mat='CastIron', off=.008, th=.018, rivets=.072)
# Heavy leather & brass monastic belt + front censer buckle + proud chest pressure resonator gauge
F.plate(TORSO, .16, .28, -172, 172, 'Strap', 'pelvis', off=.010, th=.014, nt=4, na=18, rivets=.08, rmat='GoldBrass')
F.buckle(P['pelvis'] + V(0, -.185, .04), V(0, 0, 1), V(1, 0, 0), w=.072, h=.058, bar_r=.007, mat='GoldBrass', bone='pelvis')
F.pressure_gauge(P['chest'].lerp(P['neck'], .42) + V(0, -.262, .01), V(0, -1, .06), radius=.052, bone='chest')
# Ribbed leather neck bellows + broad riveted brass monastic gorget linking torso to miter helm & shoulders
NECK = Loft([
    (P['neck'] + V(0, .01, -.07), .145, .135, 2.0),
    (P['neck'].lerp(P['head'], .55), .108, .102, 2.0),
    (P['head'] + V(0, .00, -.04), .098, .095, 2.0),
])
F.skin(NECK, 'Leather', zblend([(P['neck'].z - .05, 'chest'), (P['neck'].z + .04, 'neck'), (P['head'].z, 'head')]), n=12, sides=20, fold=.010, folds=5)
F.ring(P['neck'] + V(0, -.01, -.03), V(0, -.18, 1).normalized(), .165, .022, 'Brass', 'chest', 26, 10)
F.bolt_ring(P['neck'] + V(0, -.01, -.005), V(0, -.18, 1).normalized(), .165, 10, r=.008, mat='Steel', bone='chest')
# Broad shoulder mantle bridging chest out to both shoulder joints
for s in (-1, 1):
    sh_s = V(J['shoulder'][0] * s, J['shoulder'][1], J['shoulder'][2])
    F.rod(P['neck'] + V(s * .06, .01, -.06), sh_s, .088, 'Cloth', 'chest', .082, 16)

# Articulated monastic armored robe panels (two overlapping tiers that part cleanly on strides)
pv = P['pelvis']
for tier, (z0, z1, r0, r1, n) in enumerate(((.08, -.32, .185, .255, 8), (-.22, -.78, .225, .335, 10))):
    for k in range(n):
        a = math.tau * (k + .5 * tier) / n
        d = V(math.sin(a), -math.cos(a), 0)
        if tier and d.y < -.92:
            continue
        bone = 'thigh.' + ('R' if d.x > 0 else 'L') if tier and abs(d.x) > .24 else 'pelvis'
        L_P = Loft([(pv + V(0, 0, z0) + d * r0, .062, .016, 2.3), (pv + V(0, 0, z1) + d * r1, .078, .018, 2.3)], side=(-d.y, d.x, 0))
        F.skin(L_P, 'Cloth' if k % 2 == 0 else 'Iron', bone, n=8, sides=12)
        F.rod(pv + V(0, 0, z1) + d * (r1 + .008) + V(-d.y, d.x, 0) * -.065,
              pv + V(0, 0, z1) + d * (r1 + .008) + V(-d.y, d.x, 0) * .065, .009, 'GoldBrass', bone, sides=8)

# 2. Cathedral Miter Helm with Brass Crown, Optical Amber Goggles & Iron Ventilator Mask
hc = P['head'] + V(0, -.03, .06)
HELM = Loft([
    (hc + V(0, .01, -.12), .098, .108, 2.1),
    (hc + V(0, -.01, -.02), .118, .128, 2.2),
    (hc + V(0, -.01,  .10), .112, .120, 2.2),
    (hc + V(0,  .01,  .22), .078, .088, 2.1),
    (hc + V(0,  .02,  .30), .028, .035, 2.0),
])
F.skin(HELM, 'Iron', 'head', n=20, sides=24)
F.ring(hc + V(0, -.01, .055), V(0, -.08, 1).normalized(), .122, .013, 'GoldBrass', 'head', 24, 8)
F.filigree_crest([hc + V(0, -.09, .14), hc + V(0, -.01, .34), hc + V(0, .08, .28), hc + V(0, .12, .12)],
                 half_w=.012, bone='head', mat='GoldBrass', side_mat='Copper')
for s in (-1, 1):
    ec = hc + V(s * .048, -.122, .015); en = V(s * .30, -1, .05).normalized()
    F.ring(ec, en, .030, .009, 'GoldBrass', 'head', 18, 8)
    F.lathe(ec - en * .005, en, [(0, 0), (.027, 0), (.027, .012), (.016, .018), (0, .020)], 'AmberGlass', 'head', 16)
F.ring(hc + V(0, -.125, -.058), V(0, -1, -.10).normalized(), .048, .009, 'Brass', 'head', 18, 8)
for vx in (-.032, -.016, 0., .016, .032):
    F.rod(hc + V(vx, -.134, -.024), hc + V(vx * .85, -.126, -.092), .0065, 'Brass', 'head', sides=8)

# 3. Sweeping Forged-Iron & Copper Belfry Yoke + True Turned Tartarian Cathedral Bell (on 'bell' bone!)
for s in (-1, 1):
    F.steam_pipe([
        V(s * .17, .14, 1.78),
        V(s * .35, .22, 2.14),
        V(s * .28, .19, 2.50),
        V(0, .115, 2.65),
    ], radius=.034, bone='chest', pipe_mat='Copper', collar_mat='GoldBrass', collars=2)
    F.gear_assembly(V(s * .35, .22, 2.14), V(s, .2, 0), .068, teeth=10, th=.020, mat='GoldBrass', bone='chest', hub=.38, spokes=4)
# Heavy cross-axle bearing + turned Tartarian bronze cathedral bell
F.lathe(V(-.11, .115, 2.635), V(1, 0, 0), [(0, 0), (.036, 0), (.042, .02), (.042, .20), (.036, .22), (0, .22)], 'CastIron', 'chest', 18)
F.cathedral_bell(V(0, .115, 2.60), radius=.195, height=.325, bone='bell', mat='Brass', clapper_mat='AmberGlass')

# 4. Articulated Armored Arms + Heavy Brass-Bound Oak Bell Mallet (hand.R)
for s, t in ((-1, 'L'), (1, 'R')):
    m = lambda p: V(p[0] * s, p[1], p[2])
    sh, el, wr = m(J['shoulder']), m(J['elbow']), m(J['wrist'])
    ua, fa, hd = 'upper_arm.' + t, 'forearm.' + t, 'hand.' + t
    d1, d2 = (el - sh).normalized(), (wr - el).normalized()
    PAU = Loft([(sh + V(-s * .05, 0, .12), .10, .11, 2.3), (sh + V(s * .03, 0, .05), .15, .15, 2.3), (sh + d1 * .24, .11, .11, 2.2)])
    F.layered_plate(PAU, .05, .88, s * 20, s * 165, 'Iron', ua, trim_mat='GoldBrass', back_mat='CastIron', off=.008, th=.018, rivets=.060)
    UA = Loft([(sh, .085, .085), (sh.lerp(el, .5), .075, .075), (el, .068, .068)])
    F.skin(UA, 'Cloth', ua, n=12, sides=16, fold=.008, folds=5)
    F.gear_assembly(el + V(s * .078, 0, 0), V(s, 0, 0), .055, teeth=8, th=.018, mat='Brass', bone=fa, hub=.38, spokes=4)
    FA = Loft([(el, .075, .075), (el.lerp(wr, .45), .092, .088), (wr, .068, .066)])
    F.skin(FA, 'Iron', fa, n=12, sides=18)
    F.layered_plate(FA, .12, .86, s * 20, s * 165, 'Brass', fa, trim_mat='Iron', back_mat='CastIron', off=.006, th=.013, rivets=.055)
    F.ring(wr - d2 * .015, d2, .074, .013, 'GoldBrass', hd, 18, 8)
    # Articulated leather & brass monastic gauntlet hand (palm + 4 fingers + opposable thumb)
    out = V(s * .88, -.28, .16).normalized(); side = d2.cross(out).normalized()
    palm = wr + d2 * .068
    PLM = Loft([(wr, .058, .042, 2.3), (palm, .064, .046, 2.4), (palm + d2 * .050, .058, .038, 2.3)])
    F.skin(PLM, 'Leather', hd, n=8, sides=14)
    F.layered_plate(PLM, .15, .90, s * 20, s * 160, 'GoldBrass', hd, trim_mat='Iron', back_mat='CastIron', off=.005, th=.010, rivets=.042)
    for k in range(4):
        f0 = palm + d2 * .048 + side * (k - 1.5) * .028 + out * .008
        f1 = f0 + d2 * .052 + out * .004
        f2 = f1 + d2 * .042 - out * .030
        F.rod(f0, f1, .014, 'Leather', hd, .012, 8)
        F.rod(f1, f2, .012, 'Brass', hd, .009, 8)
    th0 = palm - d2 * .010 - side * s * .056
    F.rod(th0, th0 + d2 * .056 - side * s * .024 - out * .020, .016, 'Leather', hd, .012, 8)

# Heavy brass-bound oak Bell Mallet in hand.R
g = V(*J['wrist']) + V(0, -.04, -.085)
F.rod(g + V(0, .22, -.03), g + V(0, -.37, .052), .019, 'Oak', 'hand.R', .020, 14)
F.ring(g + V(0, .20, -.028), V(0, -1, .14), .024, .008, 'GoldBrass', 'hand.R', 14, 6)
hd_m = g + V(0, -.38, .054)
F.lathe(hd_m - V(0, 0, .095), V(0, 0, 1), [(0, 0), (.056, .006), (.062, .02), (.062, .17), (.056, .184), (0, .19)], 'CastIron', 'hand.R', 20)
for dz in (-.065, 0.0, .065):
    F.ring(hd_m + V(0, 0, dz), V(0, 0, 1), .065, .010, 'GoldBrass', 'hand.R', 20, 8)

# 5. Connected Armored Greaves, Ankle Bearings & Bolted Foundry Boots
for s, t in ((-1, 'L'), (1, 'R')):
    m = lambda p: V(p[0] * s, p[1], p[2])
    hp, kn, an, to = m(J['hip']), m(J['knee']), m(J['ankle']), m(J['toe'])
    th_b, sn_b, ft_b = 'thigh.' + t, 'shin.' + t, 'foot.' + t
    F.skin(Loft([(hp, .102, .102), (kn, .085, .085)]), 'Leather', th_b, n=10, sides=16, fold=.008, folds=4)
    F.gear_assembly(kn + V(s * .088, 0, 0), V(s, 0, 0), .058, teeth=8, th=.018, mat='GoldBrass', bone=sn_b, hub=.38, spokes=4)
    SN = Loft([(kn, .088, .088), (kn.lerp(an, .45), .095, .092), (an, .076, .076), (an + V(0, 0, -.075), .072, .072)])
    F.skin(SN, 'Iron', sn_b, n=14, sides=18)
    F.layered_plate(SN, .08, .84, -95, 95, 'Brass', sn_b, trim_mat='Iron', back_mat='CastIron', off=.006, th=.014, rivets=.060)
    F.lathe(an - V(s * .072, 0, 0), V(s, 0, 0), [(0, 0), (.054, 0), (.062, .016), (.062, .128), (.054, .144), (0, .144)], 'GoldBrass', ft_b, 16)
    heel = V(an.x, an.y + .045, .055); mid_f = V(an.x, (an.y + to.y) * .5, .075); ball = V(to.x, to.y + .02, .048)
    BOOT = Loft([(V(an.x, an.y, an.z + .01), .074, .072, 2.2), (mid_f + V(0, .03, .03), .080, .074, 2.3), (heel, .076, .054, 2.4), (ball, .082, .046, 2.4), (ball + V(0, -.075, -.010), .062, .034, 2.2)])
    F.skin(BOOT, 'CastIron', ft_b, n=14, sides=18)
    F.layered_plate(BOOT, .35, .92, -80, 80, 'Brass', ft_b, trim_mat='Iron', back_mat='CastIron', off=.005, th=.011, rivets=.048)

# ---------------------------------------------------------------- into Blender, Studio Renders & 4K PBR Bake
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
MAT, mat_fn = create_materials()
ref, _ = walkers.keeper()
me = bpy.data.meshes.new('SK_FB_BellWarden'); me.from_pydata([tuple(v) for v in F.v], [], F.f)
for k in F.slots: me.materials.append(MAT[k])
me.polygons.foreach_set('material_index', F.m)
ob = bpy.data.objects.new('SK_FB_BellWarden', me); sc.collection.objects.link(ob)
for n in ref.rest: ob.vertex_groups.new(name=n)
for i, w in enumerate(F.w):
    for n, x in w.items():
        if x > .001 and n in ob.vertex_groups: ob.vertex_groups[n].add([i], x, 'REPLACE')
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(42))
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
print('FB_BWARDEN tris', sum(len(p.vertices) - 2 for p in me.polygons), 'height %.2f' % max(v.z for v in F.v), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'bell_warden_high.blend'))

if 'look' in A:
    shot = setup_studio(OUT, mat_fn, use_cpu=('cpu' in A))
    shot('three', (-2.4, -3.8, 1.75), (0, 0, 1.32), 55, 1080, 960)
    shot('head',  (-0.7, -1.9, 2.25), (0, -.05, 2.20), 65, 900, 800)
    shot('back',  ( 2.3,  3.5, 1.95), (0, 0, 1.35), 55, 960, 860)

if 'bake' in A:
    c_img, n_img, orm_img = bake_pbr_atlas(ob, me, OUT, 'T_BW', size=4096, ao_samples=32)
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
    walk_clips.keeper_clips(ref, J)
    for a in bpy.data.actions: a.name = a.name.replace('A_Keeper_', 'A_BellWarden_')
    for t_nla in rig.animation_data.nla_tracks:
        t_nla.name = t_nla.name.replace('A_Keeper_', 'A_BellWarden_'); t_nla.mute = False; t_nla.strips[0].name = t_nla.name
    for o2 in bpy.context.selected_objects: o2.select_set(False)
    ob.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig; sc.render.fps = 30
    bpy.ops.export_scene.fbx(filepath=str(OUT / 'SK_FB_BellWarden.fbx'), use_selection=True, object_types={'MESH', 'ARMATURE'},
                             axis_forward='-Y', axis_up='Z', apply_unit_scale=True, mesh_smooth_type='FACE', use_tspace=False,
                             add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=True, bake_anim_simplify_factor=0)
    for t_nla in rig.animation_data.nla_tracks: t_nla.mute = True
    print('FB_BWARDEN_FBX', len(bpy.data.actions), 'clips', flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'bell_warden_game.blend'))
    print('FB_BWARDEN_OK', flush=True)
