"""1890s Stitched Worn-Leather Riding Glove & Layered Coat Cuff Mk II — powered by Tartarian Forge.

5-layer first-person hand craft (matching golden-day.jpg & old-power-inside.jpg):
  - Layer 1: Sculpted anatomical leather palm, knuckle domes, 4 curled grip fingers & opposed thumb
  - Layer 2: Peeking ivory linen shirt cuff + engraved brass cufflink underneath the wool coat sleeve
  - Layer 3: Flared leather gauntlet cuff, rolled whip-stitched lip & tailored dyed-cloth coat sleeve
  - Layer 4: Cinched dark-leather wrist strap, burnished brass frame buckle, keeper loop & 3 brass coat buttons
  - Layer 5: 3 stitched dorsal glove ribs, knuckle accordion pleats, riveted cuff studs & 2K OptiX PBR grain

Run:
  "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup --python art/source/leather_hand/leather_hand.py -- C:/FBExport/leather_hand look bake
"""
import math, sys, os
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

REPO = Path(os.environ.get('FB_REPO', 'D:/Phoenix/nix-code/games/firebird-ue'))
sys.path.insert(0, str(REPO / 'art/forge'))
from tartarian_forge import ForgeBuilder, Loft, V, create_materials, setup_studio, bake_pbr_atlas

A = sys.argv[sys.argv.index('--') + 1:]
OUT = Path(A[0]); OUT.mkdir(parents=True, exist_ok=True)
F = ForgeBuilder()

# 1. Sculpted anatomical leather palm & metacarpal body
PALM = Loft([
    ((0.000, -0.055,  0.000), 0.036, 0.029, 2.1),
    ((0.002, -0.025,  0.003), 0.043, 0.027, 2.2),
    ((-0.002, 0.012,  0.005), 0.050, 0.024, 2.3),
    ((0.003,  0.048,  0.004), 0.052, 0.021, 2.4),
    ((0.004,  0.064, -0.004), 0.046, 0.017, 2.2),
], vertical_hint='Z')
F.skin(PALM, 'Leather', n=26, sides=34, fold=0.0012, folds=5)

# Three stitched dorsal leather tendon ribs ("points") with fine stitched top thread beads
for x in (-0.018, 0.003, 0.024):
    RIB = Loft([
        ((x * 0.72, -0.022, 0.030), 0.0032, 0.0022, 2.0),
        ((x * 0.90,  0.012, 0.030), 0.0035, 0.0024, 2.0),
        ((x * 1.00,  0.046, 0.026), 0.0028, 0.0020, 2.0),
    ], vertical_hint='Z')
    F.skin(RIB, 'Stitch', n=12, sides=10)
    # Fine recessed stitching dashes flanking each dorsal rib
    for k in range(7):
        sy = -0.018 + k * 0.0095
        sx = x * (0.74 + 0.26 * k / 6.0)
        F.sphere_pad((sx, sy, 0.0315 - 0.003 * (k / 6.0)), 0.0014, 0.0022, 0.0012, 'Stitch', u=8, v=6)

# Knuckle ridge domes + leather accordion flex pleats across the knuckle bar
for kx, ky, kz, kr in (
    (-0.031, 0.055, 0.011, 0.0135),
    (-0.008, 0.059, 0.013, 0.0142),
    ( 0.015, 0.056, 0.012, 0.0132),
    ( 0.035, 0.050, 0.009, 0.0118),
):
    F.sphere_pad((kx, ky, kz), kr * 0.95, kr * 0.95, kr * 0.76, 'Leather', u=14, v=10)
    # Two subtle flex pleat ridges behind each knuckle
    for dy in (-0.009, -0.015):
        F.sphere_pad((kx, ky + dy, kz + 0.006), kr * 0.65, 0.0024, 0.0024, 'Strap', u=10, v=6)

# Flush reinforced leather palm patch
PATCH = Loft([
    ((-0.004, -0.014, -0.017), 0.030, 0.0045, 2.2),
    ((-0.004,  0.014, -0.016), 0.034, 0.0045, 2.2),
    (( 0.002,  0.040, -0.014), 0.032, 0.0040, 2.2),
], vertical_hint='Z')
F.skin(PATCH, 'Strap', n=10, sides=18)

# 2. Four articulated curved leather grip fingers + reinforced index trigger cap
FINGERS = [
    (-0.031, 0.056, 0.008, 0.0115, 0.038, 0.028, 0.022,  0.04),
    (-0.008, 0.060, 0.010, 0.0120, 0.042, 0.031, 0.023,  0.00),
    ( 0.015, 0.057, 0.009, 0.0112, 0.039, 0.028, 0.021, -0.02),
    ( 0.035, 0.050, 0.006, 0.0100, 0.031, 0.023, 0.018, -0.05),
]
for idx, (fx, fy, fz, rad, l1, l2, l3, splay) in enumerate(FINGERS):
    p0 = V(fx, fy, fz)
    p1 = p0 + V(splay * 0.06, l1 * 0.78, -l1 * 0.56)
    p2 = p1 + V(splay * 0.03, l2 * 0.14, -l2 * 0.96)
    p3 = p2 + V(-splay * 0.02, -l3 * 0.74, -l3 * 0.42)
    FL = Loft([
        (p0, rad * 1.05, rad * 1.02, 2.1),
        (p0.lerp(p1, 0.52), rad * 0.96, rad * 0.94, 2.1),
        (p1, rad * 1.02, rad * 0.96, 2.1),
        (p1.lerp(p2, 0.52), rad * 0.90, rad * 0.88, 2.1),
        (p2, rad * 0.92, rad * 0.86, 2.1),
        (p3, rad * 0.74, rad * 0.70, 2.0),
        (p3 + (p3 - p2).normalized() * 0.006, rad * 0.40, rad * 0.38, 2.0),
    ], vertical_hint='Z')
    F.skin(FL, 'Leather', n=20, sides=18, fold=0.0008, folds=6)
    for jt in (p1, p2):
        F.sphere_pad(jt, rad * 1.05, rad * 0.96, rad * 0.92, 'Strap', u=10, v=8)
    if idx == 0:
        # Reinforced worn strap-leather trigger-finger pad
        F.sphere_pad(p3, rad * 0.82, rad * 0.80, rad * 0.76, 'Strap', u=12, v=8)

# 3. Sculpted opposable leather thumb
t0, t1, t2, t3 = V(-0.036, -0.006, -0.006), V(-0.054, 0.024, 0.002), V(-0.050, 0.056, -0.006), V(-0.034, 0.072, -0.020)
TH = Loft([
    (t0, 0.0175, 0.0155, 2.1), (t1, 0.0150, 0.0138, 2.1),
    (t2, 0.0132, 0.0120, 2.1), (t3, 0.0108, 0.0098, 2.0),
    (t3 + V(0.008, 0.006, -0.006), 0.0055, 0.0050, 2.0),
], vertical_hint='Z')
F.skin(TH, 'Leather', n=18, sides=18, fold=0.0008, folds=4)
F.sphere_pad((-0.028, 0.004, -0.014), 0.024, 0.028, 0.016, 'Leather', u=14, v=10)

# 4. Flared 1890s leather gauntlet cuff, rolled whip-stitched lip, brass cuff studs & cinched buckle strap
CUFF = Loft([
    ((0.000, -0.132, -0.003), 0.050, 0.043, 2.2),
    ((0.000, -0.105, -0.002), 0.045, 0.038, 2.2),
    ((0.000, -0.074, -0.001), 0.038, 0.031, 2.1),
    ((0.000, -0.052,  0.000), 0.037, 0.029, 2.1),
], vertical_hint='Z')
F.skin(CUFF, 'Leather', n=18, sides=32, fold=0.0014, folds=4)

# Rolled leather binding lip + 24 whip-stitch threads around the gauntlet edge!
LIP = Loft([
    ((0.000, -0.136, -0.003), 0.0525, 0.0455, 2.2),
    ((0.000, -0.130, -0.003), 0.0532, 0.0462, 2.2),
    ((0.000, -0.125, -0.003), 0.0505, 0.0435, 2.2),
], vertical_hint='Z')
F.skin(LIP, 'Strap', n=6, sides=32)
for k in range(24):
    a = k * math.tau / 24
    F.sphere_pad((math.cos(a) * 0.0532, -0.131, -0.003 + math.sin(a) * 0.0462), 0.0016, 0.0030, 0.0016, 'Stitch', u=8, v=6)

# Riveted brass cuff reinforcement studs on outer cuff
for sy in (-0.104, -0.118):
    F.rivet(V(0.045, sy, 0.011), V(0.92, 0, 0.38), r=0.0036, mat='GoldBrass')

# Leather wrist cinch strap + keeper loop + burnished brass buckle
STRAP = Loft([((0, -0.082, -0.001), 0.0418, 0.0348, 2.1), ((0, -0.068, -0.001), 0.0408, 0.0338, 2.1)], vertical_hint='Z')
F.skin(STRAP, 'Strap', n=4, sides=32)
F.buckle(V(0.035, -0.075, 0.017), V(0, 1, 0), V(-0.42, 0, 0.90), w=0.019, h=0.019, bar_r=0.0023, mat='GoldBrass')
# Leather keeper loop beside buckle
KEEP = Loft([((0.023, -0.084, 0.027), 0.004, 0.003), ((0.023, -0.066, 0.027), 0.004, 0.003)], vertical_hint='Z')
F.skin(KEEP, 'Strap', n=4, sides=10)

# 5. Layer 2 Detail: Peeking Ivory Linen Under-Shirt Cuff + Brass Cufflink!
LINEN = Loft([
    ((0.000, -0.150, -0.004), 0.0465, 0.0405, 2.1),
    ((0.000, -0.134, -0.003), 0.0472, 0.0412, 2.1),
    ((0.000, -0.124, -0.003), 0.0455, 0.0395, 2.1),
], vertical_hint='Z')
F.skin(LINEN, 'Linen', n=8, sides=28, fold=0.0008, folds=5)
F.lathe(V(0.0465, -0.141, 0.003), V(1, 0, 0.12), [(0, 0), (0.0044, 0.0005), (0.0046, 0.0022), (0.0028, 0.0034), (0, 0.0036)], 'GoldBrass', sides=14)

# 6. Tailored dyed-cloth coat sleeve cuff (slot 1 — hero-tinted in UE!) + stitched placket & 3 brass sleeve buttons
SLEEVE = Loft([
    ((0.000, -0.320, -0.010), 0.055, 0.050, 2.1),
    ((0.000, -0.220, -0.006), 0.051, 0.045, 2.1),
    ((0.000, -0.146, -0.004), 0.0485, 0.0425, 2.1),
], vertical_hint='Z')
F.skin(SLEEVE, 'Cloth', n=18, sides=30, fold=0.0018, folds=6)
# Stitched coat cuff placket strip
PLACK = Loft([((0.049, -0.215, 0.004), 0.0035, 0.009), ((0.047, -0.147, 0.004), 0.0035, 0.009)], vertical_hint='Z')
F.skin(PLACK, 'Cloth', n=6, sides=10)
for i in range(3):
    by = -0.158 - i * 0.018
    F.lathe(V(0.0495, by, 0.004), V(1, 0, 0.14), [(0, 0), (0.0054, 0.0005), (0.0056, 0.0026), (0.0038, 0.0038), (0, 0.0042)], 'GoldBrass', sides=16)

# ---------------------------------------------------------------- into Blender & 2K PBR Bake
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
MAT, mat_fn = create_materials()
me = bpy.data.meshes.new('SM_FB_LeatherHand'); me.from_pydata([tuple(v) for v in F.v], [], F.f)
for k in F.slots: me.materials.append(MAT[k])
me.polygons.foreach_set('material_index', F.m)
ob = bpy.data.objects.new('SM_FB_LeatherHand', me); sc.collection.objects.link(ob)
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(48))
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
print('FB_LHAND tris', sum(len(p.vertices) - 2 for p in me.polygons), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'leather_hand_high.blend'))

if 'look' in A:
    shot = setup_studio(OUT, mat_fn, use_cpu=('cpu' in A), ground=False)
    shot('three', (0.28, -0.34, 0.22), (0.0, -0.05, 0.0), 65, 960, 720)
    shot('top',   (0.06, -0.06, 0.42), (0.0, -0.05, 0.0), 65, 960, 720)
    shot('side',  (0.42, -0.07, 0.04), (0.0, -0.07, 0.0), 65, 960, 720)

if 'bake' in A:
    c_img, n_img, orm_img = bake_pbr_atlas(ob, me, OUT, 'T_LH', size=2048, ao_samples=32)
    cloth_idx = F.slots.index('Cloth')
    poly_slots = [1 if p.material_index == cloth_idx else 0 for p in me.polygons]
    me.materials.clear()
    for mname in ('M_FB_LeatherGlove', 'M_FB_HeroSleeve'):
        bm_mat = bpy.data.materials.new(mname); bm_mat.use_nodes = True
        nd, lk = bm_mat.node_tree.nodes, bm_mat.node_tree.links; pr_n = nd['Principled BSDF']
        c = nd.new('ShaderNodeTexImage'); c.image = c_img
        o = nd.new('ShaderNodeTexImage'); o.image = orm_img; sp = nd.new('ShaderNodeSeparateColor')
        nm = nd.new('ShaderNodeTexImage'); nm.image = n_img; nn = nd.new('ShaderNodeNormalMap')
        lk.new(c.outputs[0], pr_n.inputs['Base Color'])
        lk.new(o.outputs[0], sp.inputs[0]); lk.new(sp.outputs[1], pr_n.inputs['Roughness']); lk.new(sp.outputs[2], pr_n.inputs['Metallic'])
        lk.new(nm.outputs[0], nn.inputs['Color']); lk.new(nn.outputs[0], pr_n.inputs['Normal'])
        me.materials.append(bm_mat)
    me.polygons.foreach_set('material_index', poly_slots); me.update()
    bpy.ops.export_scene.fbx(filepath=str(OUT / 'SM_FB_LeatherHand.fbx'), use_selection=True, object_types={'MESH'},
                             axis_forward='-Y', axis_up='Z', apply_unit_scale=True, mesh_smooth_type='FACE', use_tspace=False)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'leather_hand_game.blend'))
    print('FB_LHAND_OK', flush=True)
