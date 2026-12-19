"""The Mudflood Undead (SK_FB_MudRisen) — sculpted directly from art/concepts/enemy_mudflood_undead.jpg
using the Tartarian Forge Design System. Kid-safe, zero gore, zero neon:
  - Silt-dusted 1890s wool overcoat with notched lapels, buttoned waistcoat & split coattails
  - Draped weathered hood, wrapped dusty linen neck scarf & layered forearm cloth bandages
  - Sculpted kiln-dried clay mask-skull face wearing delicate round brass wire spectacles
  - Worn leather waist belt with square brass buckle & laced 1890s ankle boots

Drop-in replacement for the old stone SK_FB_Risen (uses walkers.risen skeleton + walk_clips.risen_clips).
Run:
  "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup --python art/source/mudflood_undead/mudflood_undead.py -- C:/FBExport/mud_risen look bake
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
ref, J = walkers.risen()
P = {k: Vector(v) for k, v in J.items()}
F = ForgeBuilder()

# 1. Buttoned 1890s Waistcoat Core + Silt-Caked Tailored Wool Overcoat + Notched Lapels
TORSO = Loft([
    (P['pelvis'] + V(0, 0, -.12), .145, .120, 2.2),
    (P['pelvis'] + V(0, 0,  .02), .165, .135, 2.2),
    (P['spine']  + V(0, -.01, 0), .158, .130, 2.2),
    (P['chest']  + V(0, -.01, .02), .205, .155, 2.3),
    (P['chest'].lerp(P['neck'], .65), .215, .150, 2.3),
    (P['neck']   + V(0, .02, -.02), .125, .110, 2.1),
])
trunk_w = zblend([(P['pelvis'].z, 'pelvis'), (P['spine'].z, 'spine'), (P['chest'].z, 'chest')])
# Layer 1-2: buttoned clay-dusted waistcoat core + brass vest buttons
F.skin(TORSO, 'DustLinen', trunk_w, n=22, sides=26, t0=0.05, t1=0.95, fold=.006, folds=6)
for k in range(4):
    bz = P['spine'].z + .02 + k * .075
    F.rivet(V(0, -.148 - k * .003, bz), V(0, -1, 0), 'chest' if k >= 2 else 'spine', .0085, 'Brass')
# Layer 3: open tailored overcoat body (wraps back, flanks & chest, opening in a V over the waistcoat)
F.plate(TORSO, .12, .96, 30, 330, 'SiltCloth', trunk_w, off=.010, th=.020, nt=12, na=18, edge=.010)
# Classic 1890s notched overcoat lapels framing the waistcoat
for s in (-1, 1):
    LAP = Loft([
        (P['neck'] + V(s * .075, -.075, -.02), .036, .012, 2.2),
        (P['chest'].lerp(P['neck'], .55) + V(s * .115, -.155, 0), .055, .014, 2.3),
        (P['chest'] + V(s * .075, -.162, -.02), .038, .012, 2.2),
    ], side=(s, -.3, 0))
    F.skin(LAP, 'SiltCloth', 'chest', n=10, sides=12)
    # Shoulder coat pads bridging cleanly into the arm joints
    sh_s = V(J['shoulder'][0] * s, J['shoulder'][1], J['shoulder'][2])
    F.rod(P['neck'] + V(s * .06, .01, -.04), sh_s, .078, 'SiltCloth', 'chest', .074, 16)

# Worn leather belt & square antique brass buckle (matching concept sheet!)
F.plate(TORSO, .18, .29, -175, 175, 'Strap', 'pelvis', off=.022, th=.014, nt=4, na=20)
F.buckle(P['pelvis'] + V(0, -.162, .05), V(0, 0, 1), V(1, 0, 0), w=.062, h=.052, bar_r=.0065, mat='Brass', bone='pelvis')

# Draped split silt-caked overcoat tails hanging down past the thighs
pv = P['pelvis']
for k, (ang_deg, z_end, w_tail) in enumerate((
    (-52, -.42, .085), (52, -.42, .085), (-98, -.58, .095), (98, -.58, .095),
    (-142, -.64, .100), (142, -.64, .100), (180, -.68, .110),
)):
    a = math.radians(ang_deg)
    d = V(math.sin(a), -math.cos(a), 0)
    bone = 'thigh.' + ('R' if d.x > 0.08 else 'L') if abs(d.x) > .25 else 'pelvis'
    TAIL = Loft([
        (pv + V(0, 0, .02) + d * .165, w_tail * .78, .016, 2.3),
        (pv + V(0, 0, z_end * .5) + d * .215, w_tail * .95, .015, 2.3),
        (pv + V(0, 0, z_end) + d * .255, w_tail * 1.05, .012, 2.2),
    ], side=(-d.y, d.x, 0))
    F.skin(TAIL, 'SiltCloth', bone, n=10, sides=12, fold=.006, folds=4)

# 2. Wrapped Dusty-Linen Neck Scarf, Dry-Clay Mask Face, Brass Wire Spectacles & Draped Hood
NECK = Loft([
    (P['neck'] + V(0, .01, -.06), .110, .100, 2.0),
    (P['neck'].lerp(P['head'], .55), .092, .088, 2.0),
    (P['head'] + V(0, .01, -.04), .088, .084, 2.0),
])
F.skin(NECK, 'DustLinen', zblend([(P['neck'].z - .05, 'chest'), (P['neck'].z + .03, 'neck'), (P['head'].z, 'head')]),
       n=14, sides=20, fold=.012, folds=6)

hc = P['head'] + V(0, -.025, .065)
# Sculpted desiccated dry-clay skull/face silhouette (sunken cheeks, defined brow & jaw — kid-safe terracotta feel)
FACE = Loft([
    (hc + V(0, -.01, -.115), .055, .062, 2.1),   # narrow chin/jaw
    (hc + V(0, -.02, -.055), .068, .078, 2.2),   # sunken cheeks
    (hc + V(0, -.01,  .015), .084, .092, 2.2),   # cheekbones & brow
    (hc + V(0,  .01,  .095), .086, .095, 2.1),   # cranium
    (hc + V(0,  .02,  .145), .045, .052, 2.0),   # crown
])
F.skin(FACE, 'DryClay', 'head', n=18, sides=24, fold=.003, folds=4)
# Recessed dark eye hollows + delicate 1890s circular wire-rimmed brass spectacles!
for s in (-1, 1):
    ec = hc + V(s * .034, -.092, .014); en = V(s * .16, -1, .04).normalized()
    F.sphere_pad(ec + en * -.014, .022, .016, .018, 'CastIron', 'head', 10, 8)
    F.ring(ec + en * .012, en, .025, .0038, 'GoldBrass', 'head', 22, 8)
    F.lathe(ec + en * .006, en, [(0, 0), (.023, 0), (.023, .006), (0, .008)], 'Glass', 'head', 16)
    # Spectacle temple wire running back under the hood
    F.rod(ec + en * .010 + V(s * .025, 0, 0), hc + V(s * .082, -.01, .018), .0026, 'GoldBrass', 'head', sides=6)
F.rod(hc + V(-.012, -.102, .016), hc + V(.012, -.102, .016), .0028, 'GoldBrass', 'head', sides=6)

# Draped weathered wool hood: closed dome crown sitting back over the cranium + thick rolled hood cowl framing the face
HOOD_BACK = Loft([
    (hc + V(0, .045, -.11), .118, .105, 2.1),
    (hc + V(0, .040,  .02), .128, .118, 2.2),
    (hc + V(0, .030,  .12), .118, .112, 2.1),
    (hc + V(0, .055,  .18), .062, .068, 2.0),
])
F.skin(HOOD_BACK, 'SiltCloth', 'head', n=18, sides=24, fold=.005, folds=4)
# Continuous hooded arch rim wrapping cleanly over the brow and down both cheeks
F.ring(hc + V(0, -.045, .025), V(0, -1, .12).normalized(), .116, .026, 'SiltCloth', 'head', 26, 10)
# Carved mouth/cheekbone shadow hollows for dramatic dry-clay mask readability
F.sphere_pad(hc + V(0, -.072, -.068), .028, .016, .014, 'CastIron', 'head', 10, 8)

# 3. Torn Coat Sleeves, Layered Dusty-Linen Bandaged Forearms & Gaunt Reaching Hands
for s, t in ((-1, 'L'), (1, 'R')):
    m = lambda p: V(p[0] * s, p[1], p[2])
    sh, el, wr = m(J['shoulder']), m(J['elbow']), m(J['wrist'])
    ua, fa, hd = 'upper_arm.' + t, 'forearm.' + t, 'hand.' + t
    d1, d2 = (el - sh).normalized(), (wr - el).normalized()
    # Rounded wool shoulder cap + sleeve down past the elbow (no open joint seam)
    F.sphere_pad(sh, .082, .082, .082, 'SiltCloth', ua, 12, 10)
    UA = Loft([(sh, .078, .078), (sh.lerp(el, .5), .070, .068), (el, .068, .066), (el.lerp(wr, .22), .074, .070)])
    F.skin(UA, 'SiltCloth', ua, n=14, sides=18, fold=.006, folds=5)
    # Layered wrapped linen bandages from mid-forearm down over the wrist
    FA = Loft([(el.lerp(wr, .14), .058, .056), (el.lerp(wr, .55), .052, .050), (wr, .042, .040)])
    F.skin(FA, 'DustLinen', fa, n=18, sides=18, fold=.0075, folds=11)
    # Gaunt reaching dry-clay/bandaged fingers
    out = V(s * .85, -.35, .15).normalized(); side = d2.cross(out).normalized()
    palm = wr + d2 * .058
    F.skin(Loft([(wr, .042, .030, 2.2), (palm, .048, .032, 2.3), (palm + d2 * .042, .044, .026, 2.2)]), 'DustLinen', hd, n=8, sides=14)
    for k in range(4):
        f0 = palm + d2 * .040 + side * (k - 1.5) * .022 + out * .006
        f1 = f0 + d2 * .048 + out * .005
        f2 = f1 + d2 * .042 - out * .034
        F.rod(f0, f1, .0095, 'DryClay', hd, .008, 8)
        F.rod(f1, f2, .0080, 'DryClay', hd, .0055, 8)
    th0 = palm - d2 * .010 - side * s * .044
    F.rod(th0, th0 + d2 * .048 - side * s * .020 - out * .018, .011, 'DryClay', hd, .008, 8)

# 4. Silt-Caked Wool Trousers & Laced 1890s Leather Ankle Work Boots
for s, t in ((-1, 'L'), (1, 'R')):
    m = lambda p: V(p[0] * s, p[1], p[2])
    hp, kn, an, to = m(J['hip']), m(J['knee']), m(J['ankle']), m(J['toe'])
    th_b, sn_b, ft_b = 'thigh.' + t, 'shin.' + t, 'foot.' + t
    F.skin(Loft([(hp, .098, .094), (hp.lerp(kn, .5), .086, .084), (kn, .076, .074)]), 'SiltCloth', th_b, n=12, sides=18, fold=.006, folds=5)
    F.sphere_pad(kn, .075, .075, .075, 'SiltCloth', sn_b, 12, 10)
    F.skin(Loft([(kn, .074, .072), (kn.lerp(an, .5), .070, .068), (an + V(0, 0, .06), .060, .058)]), 'SiltCloth', sn_b, n=12, sides=18, fold=.006, folds=5)
    # Laced 1890s leather work boot rising above the ankle with brass lace eyelets
    heel = V(an.x, an.y + .04, .050); ball = V(to.x, to.y + .02, .042)
    BOOT = Loft([
        (an + V(0, 0, .085), .058, .058, 2.1),
        (an + V(0, -.01, .01), .060, .060, 2.2),
        (heel, .062, .048, 2.3),
        (ball, .068, .042, 2.3),
        (ball + V(0, -.068, -.010), .052, .030, 2.1),
    ])
    F.skin(BOOT, 'Leather', ft_b, n=16, sides=18, fold=.003, folds=4)
    for lz in (.015, .042, .068):
        for dx in (-.018, .018):
            F.rivet(an + V(dx, -.058, lz), V(dx * 2, -1, 0), ft_b, .0045, 'Brass')

# ---------------------------------------------------------------- into Blender, Studio Renders & 4K PBR Bake
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
MAT, mat_fn = create_materials()
me = bpy.data.meshes.new('SK_FB_MudRisen'); me.from_pydata([tuple(v) for v in F.v], [], F.f)
for k in F.slots: me.materials.append(MAT[k])
me.polygons.foreach_set('material_index', F.m)
ob = bpy.data.objects.new('SK_FB_MudRisen', me); sc.collection.objects.link(ob)
for n in ref.rest: ob.vertex_groups.new(name=n)
for i, w in enumerate(F.w):
    for n, x in w.items():
        if x > .001 and n in ob.vertex_groups: ob.vertex_groups[n].add([i], x, 'REPLACE')
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(46))
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
print('FB_MUDRISEN tris', sum(len(p.vertices) - 2 for p in me.polygons), 'height %.2f' % max(v.z for v in F.v), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'mud_risen_high.blend'))

if 'look' in A:
    shot = setup_studio(OUT, mat_fn, use_cpu=('cpu' in A))
    shot('three', (-2.1, -3.2, 1.38), (0, 0, .92), 56, 1000, 960)
    shot('head',  (-0.55, -1.45, 1.56), (0, -.28, 1.56), 72, 860, 760)
    shot('back',  ( 2.0,  2.9, 1.50), (0, 0, .95), 56, 920, 860)

if 'bake' in A:
    c_img, n_img, orm_img = bake_pbr_atlas(ob, me, OUT, 'T_MR', size=4096, ao_samples=32)
    glass_slots = {F.slots.index(s) for s in ('Glass', 'AmberGlass') if s in F.slots}
    idx = [1 if p.material_index in glass_slots else 0 for p in me.polygons]
    me.materials.clear()
    man = bpy.data.materials.new('M_BG_Man'); man.use_nodes = True; n, l = man.node_tree.nodes, man.node_tree.links; p = n['Principled BSDF']
    c = n.new('ShaderNodeTexImage'); c.image = c_img; o = n.new('ShaderNodeTexImage'); o.image = orm_img; sp = n.new('ShaderNodeSeparateColor')
    nm = n.new('ShaderNodeTexImage'); nm.image = n_img; nn = n.new('ShaderNodeNormalMap')
    l.new(c.outputs[0], p.inputs['Base Color']); l.new(o.outputs[0], sp.inputs[0]); l.new(sp.outputs[1], p.inputs['Roughness']); l.new(sp.outputs[2], p.inputs['Metallic'])
    l.new(nm.outputs[0], nn.inputs['Color']); l.new(nn.outputs[0], p.inputs['Normal'])
    gl = bpy.data.materials.new('M_BG_Glow'); gl.diffuse_color = (.04, .03, .02, 1); gl.use_nodes = True
    gl.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.02, .018, .015, 1)
    gl.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .06
    me.materials.append(man); me.materials.append(gl); me.polygons.foreach_set('material_index', idx); me.update()

    dummy, rig = ref.build([man]); bpy.data.objects.remove(dummy); ref.obj = ob; ob.parent = rig; ob.modifiers.new('Skin', 'ARMATURE').object = rig
    walk_clips.risen_clips(ref, J)
    for a in bpy.data.actions: a.name = a.name.replace('A_Risen_', 'A_MudRisen_')
    for t_nla in rig.animation_data.nla_tracks:
        t_nla.name = t_nla.name.replace('A_Risen_', 'A_MudRisen_'); t_nla.mute = False; t_nla.strips[0].name = t_nla.name
    for o2 in bpy.context.selected_objects: o2.select_set(False)
    ob.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig; sc.render.fps = 30
    bpy.ops.export_scene.fbx(filepath=str(OUT / 'SK_FB_MudRisen.fbx'), use_selection=True, object_types={'MESH', 'ARMATURE'},
                             axis_forward='-Y', axis_up='Z', apply_unit_scale=True, mesh_smooth_type='FACE', use_tspace=False,
                             add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=True, bake_anim_simplify_factor=0)
    for t_nla in rig.animation_data.nla_tracks: t_nla.mute = True
    print('FB_MUDRISEN_FBX', len(bpy.data.actions), 'clips', flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'mud_risen_game.blend'))
    print('FB_MUDRISEN_OK', flush=True)
