"""Sculpted 1890s Tartarian Terrain Hero Landmarks — forged with the Tartarian Forge Design System.

Exports 3 museum-grade sculpted static meshes with 2K Cycles OptiX PBR atlases for Ashgate Square & Bell Engine Vault:
  1. SM_FB_TartarianFountain.fbx  — 3-tier carved sandstone & brass fountain matching golden-day.jpg
  2. SM_FB_DynamoCoil.fbx         — 20-turn wound copper induction coil with iron tie-rods & brass pressure gauge (old-power-inside.jpg)
  3. SM_FB_FirebirdMonument.fbx   — Carved sandstone pedestal & gilded bronze triumphal urn monument (golden-day.jpg)

Run:
  "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup --python art/source/terrain_props/tartarian_props.py -- C:/FBExport/terrain_props look bake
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


def build_fountain():
    """3-tier carved sandstone & brass fountain (golden-day.jpg centerpiece, 4.4 m tall)."""
    F = ForgeBuilder()
    # Stepped circular sandstone plinth & waist-high fluted outer basin wall
    F.lathe(V(0, 0, 0), V(0, 0, 1), [
        (0, 0), (2.40, 0), (2.40, .14), (2.25, .18), (2.25, .28),
        (2.12, .30), (2.06, .76), (2.18, .82), (2.18, .92), (1.92, .92), (1.88, .32), (0, .32)
    ], 'Stone', sides=32)
    # 16 carved stone balusters + brass medallion rosettes around outer basin wall
    for i in range(16):
        a = i * math.tau / 16
        px, py = math.cos(a) * 2.09, math.sin(a) * 2.09
        F.rod(V(px, py, .28), V(px, py, .80), .075, 'Stone', r2=.065, sides=10)
        F.rivet(V(math.cos(a + math.pi / 16) * 2.08, math.sin(a + math.pi / 16) * 2.08, .56), V(math.cos(a + math.pi / 16), math.sin(a + math.pi / 16), 0), r=.075, mat='Brass')
    # Central fluted stone column & 3 tiered scalloped sandstone water bowls with brass overflow rings
    F.lathe(V(0, 0, .28), V(0, 0, 1), [
        (0, 0), (.68, 0), (.62, .25), (.44, .45), (.38, 1.35), (.54, 1.52), (.42, 1.62),
        (.32, 2.48), (.42, 2.62), (.28, 3.35), (.36, 3.48), (.18, 3.85), (0, 3.85)
    ], 'Stone', sides=28)
    for zb, rb in ((1.52, 1.32), (2.62, .88), (3.48, .50)):
        F.lathe(V(0, 0, zb), V(0, 0, 1), [
            (.22, -.06), (rb * .48, -.02), (rb * .85, .10), (rb, .24), (rb * 1.03, .30),
            (rb * .94, .32), (rb * .80, .18), (.24, .12)
        ], 'Stone', sides=32)
        F.ring(V(0, 0, zb + .29), V(0, 0, 1), rb * .99, .024, 'Brass', sides=32, small=8)
        for j in range(8):
            a = j * math.tau / 8
            F.rod(V(math.cos(a) * rb * .88, math.sin(a) * rb * .88, zb + .22),
                  V(math.cos(a) * rb * 1.08, math.sin(a) * rb * 1.08, zb + .18), .028, 'GoldBrass', r2=.018, sides=8)
    # Crowning gilded bronze pinecone / flame urn finial
    F.lathe(V(0, 0, 3.82), V(0, 0, 1), [
        (0, 0), (.18, 0), (.22, .12), (.14, .22), (.26, .42), (.22, .62), (.12, .76), (.04, .88), (0, .92)
    ], 'GoldBrass', sides=22)
    return F, 'SM_FB_TartarianFountain', 'T_TF', ((-5.2, -5.8, 3.2), (0, 0, 1.85), 48)


def build_dynamo_coil():
    """20-turn wound-copper Bell-Dynamo induction coil with iron yoke & optical pressure gauge (old-power-inside.jpg)."""
    F = ForgeBuilder()
    F.wound_coil(V(0, 0, .16), radius=.82, height=3.35, turns=20)
    # Heavy octagonal cast-iron plinth & brass leveling bolts
    F.lathe(V(0, 0, 0), V(0, 0, 1), [(0, 0), (1.12, 0), (1.12, .14), (.98, .20), (0, .20)], 'CastIron', sides=8)
    F.bolt_ring(V(0, 0, .15), V(0, 0, 1), 1.03, 8, r=.042, mat='GoldBrass')
    # 3 heavy brass binding bands + mounted circular optical pressure gauge + crowning copper sphere terminal
    for z in (1.02, 1.84, 2.66):
        F.ring(V(0, 0, z), V(0, 0, 1), .88, .052, 'GoldBrass', sides=28, small=10)
    F.pressure_gauge(V(0, -.94, 1.84), V(0, -1, 0), radius=.19)
    F.lathe(V(0, 0, 3.51), V(0, 0, 1), [(0, 0), (.62, 0), (.56, .18), (.36, .34), (.42, .48), (.22, .64), (0, .64)], 'Brass', sides=24)
    F.sphere_pad(V(0, 0, 4.35), .32, .32, .32, 'Copper', u=18, v=14)
    return F, 'SM_FB_DynamoCoil', 'T_DC', ((-4.6, -5.2, 2.8), (0, 0, 2.0), 50)


def build_monument():
    """Carved sandstone niche pedestal & gilded bronze winged triumphal urn monument (golden-day.jpg)."""
    F = ForgeBuilder()
    F.lathe(V(0, 0, 0), V(0, 0, 1), [
        (0, 0), (.64, 0), (.64, .18), (.52, .24), (.46, 1.24), (.58, 1.34), (.58, 1.48), (0, 1.48)
    ], 'Stone', sides=8)
    for k in range(4):
        a = k * math.pi * .5
        F.rivet(V(math.cos(a) * .47, math.sin(a) * .47, .76), V(math.cos(a), math.sin(a), 0), r=.12, mat='Brass')
    F.lathe(V(0, 0, 1.48), V(0, 0, 1), [
        (0, 0), (.28, 0), (.34, .12), (.20, .30), (.42, .68), (.46, .95), (.34, 1.18), (.40, 1.28), (.18, 1.42), (0, 1.56)
    ], 'GoldBrass', sides=24)
    for s in (-1, 1):
        F.steam_pipe([V(s * .38, 0, 2.05), V(s * .56, 0, 2.38), V(s * .48, 0, 2.70), V(s * .30, 0, 2.66)], radius=.036, pipe_mat='GoldBrass', collar_mat='Brass', collars=1)
    return F, 'SM_FB_FirebirdMonument', 'T_FM', ((-3.2, -3.6, 2.0), (0, 0, 1.55), 52)


for builder in (build_fountain, build_dynamo_coil, build_monument):
    F, mesh_name, tex_prefix, cam_spec = builder()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    MAT, mat_fn = create_materials()
    me = bpy.data.meshes.new(mesh_name); me.from_pydata([tuple(v) for v in F.v], [], F.f)
    for k in F.slots: me.materials.append(MAT[k])
    me.polygons.foreach_set('material_index', F.m)
    ob = bpy.data.objects.new(mesh_name, me); sc.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(44))
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    print(f'FB_PROP {mesh_name} tris', sum(len(p.vertices) - 2 for p in me.polygons), flush=True)

    if 'look' in A:
        shot = setup_studio(OUT, mat_fn, use_cpu=('cpu' in A))
        shot(mesh_name, cam_spec[0], cam_spec[1], cam_spec[2], 960, 860)

    if 'bake' in A:
        c_img, n_img, orm_img = bake_pbr_atlas(ob, me, OUT, tex_prefix, size=2048, ao_samples=28)
        me.materials.clear()
        bm_mat = bpy.data.materials.new('M_' + mesh_name); bm_mat.use_nodes = True
        nd, lk = bm_mat.node_tree.nodes, bm_mat.node_tree.links; pr_n = nd['Principled BSDF']
        c = nd.new('ShaderNodeTexImage'); c.image = c_img; o = nd.new('ShaderNodeTexImage'); o.image = orm_img; sp = nd.new('ShaderNodeSeparateColor')
        nm = nd.new('ShaderNodeTexImage'); nm.image = n_img; nn = nd.new('ShaderNodeNormalMap')
        lk.new(c.outputs[0], pr_n.inputs['Base Color']); lk.new(o.outputs[0], sp.inputs[0]); lk.new(sp.outputs[1], pr_n.inputs['Roughness']); lk.new(sp.outputs[2], pr_n.inputs['Metallic'])
        lk.new(nm.outputs[0], nn.inputs['Color']); lk.new(nn.outputs[0], pr_n.inputs['Normal'])
        me.materials.append(bm_mat)
        me.polygons.foreach_set('material_index', [0] * len(me.polygons)); me.update()
        bpy.ops.export_scene.fbx(filepath=str(OUT / f'{mesh_name}.fbx'), use_selection=True, object_types={'MESH'},
                                 axis_forward='-Y', axis_up='Z', apply_unit_scale=True, mesh_smooth_type='FACE', use_tspace=False)
print('FB_PROPS_OK', flush=True)
