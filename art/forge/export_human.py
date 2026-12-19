"""FIREBIRD — Rigged & Cloth-Simulated Game FBX Exporter for Practical 1890s Humans.

Takes a low_<who>.blend baked by C:/FBExport/w/mesh_ppl.py and exports a game-ready
SK_FB_<ExportName>.fbx with the exact FB_Man_Skeleton, cloth-simulated skirt bones,
and period-appropriate animated NLA clips (reusing C:/FBExport/w/poses.py & people.py).

Usage:
  blender -b --python art/forge/export_human.py -- <who> <ExportName> [clip_profile]
  blender -b --python art/forge/export_human.py -- foreman Foreman officer
  blender -b --python art/forge/export_human.py -- sapper Sapper officer
  blender -b --python art/forge/export_human.py -- surveyor Surveyor rifle
  blender -b --python art/forge/export_human.py -- heavy_giant HeavyGiant titan
"""

import builtins
import math
import os
import pickle
import sys
import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, 'C:/FBExport/w')
import poses
import people

argv = sys.argv[sys.argv.index('--') + 1:]
WHO = argv[0]
EXPORT_NAME = argv[1] if len(argv) > 1 else WHO.title().replace('_', '')
PROFILE = argv[2] if len(argv) > 2 else 'officer'


def say(*a):
    builtins.print('FB_HUMAN_EXPORT', *a, flush=True)


RN = {'spine_03': 'spine', 'spine_05': 'chest', 'neck_01': 'neck'}
for s in ('l', 'r'):
    S = s.upper()
    RN.update({
        f'clavicle_{s}': f'clavicle_{S}',
        f'upperarm_{s}': f'upper_arm_{S}',
        f'lowerarm_{s}': f'forearm_{S}',
        f'hand_{s}': f'hand_{S}',
        f'thigh_{s}': f'thigh_{S}',
        f'calf_{s}': f'shin_{S}',
        f'foot_{s}': f'foot_{S}',
    })

OKF = lambda b: (
    b.startswith(('pelvis', 'spine', 'neck', 'head', 'clavicle', 'hand_', 'thigh_', 'calf_', 'foot', 'ball'))
    or b[:-2] in ('upperarm', 'lowerarm', 'upperarm_twist_01', 'lowerarm_twist_01', 'lowerarm_twist_02')
    or any(k in b for k in ('thumb_0', 'index_0', 'middle_0', 'ring_0', 'pinky_0'))
)
BAD = ('_bck', '_fwd', '_in', '_out', 'corrective', 'tricep', 'bicep', 'pec', 'scap', 'knee', 'ankle', 'wrist', 'palm', 'butt', 'lat_', 'metacarpal')
KEEP = [b for b in poses.ORDER if OKF(b) and not any(k in b for k in BAD)]


def keeper(b):
    while b not in KEEP:
        b = poses.P[b]
    return b


KS, JC = 4, 11

low_path = f'C:/FBExport/w/ppl/low_{WHO}.blend'
bpy.ops.wm.open_mainfile(filepath=low_path)
sc = bpy.context.scene
sc.render.fps = 30

old = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
OW = np.array(old.matrix_world)
L0 = {b.name: b.length * np.linalg.norm(OW[:3, 0]) for b in old.data.bones}
parts = [o for o in bpy.data.objects if o.type == 'MESH' and 'part' in o.keys()]

for o in list(bpy.data.objects):
    if o not in parts:
        bpy.data.objects.remove(o)

cl = pickle.load(open('C:/FBExport/w/cloth_torch_0.pkl', 'rb'))
J0, F0 = cl['J0'], cl['F0']

if PROFILE == 'rifle':
    O, info = poses.clips('rifle')
    LOOPS = ('Idle', 'Fwd', 'Back', 'Left', 'Right', 'Cracked', 'Brace')
    CL = {}
    for q in (0, 1):
        CL.update(pickle.load(open(f'C:/FBExport/w/cloth_rifle_{q}.pkl', 'rb'))['clips'])
else:
    CL = people.coats(PROFILE)
    O, info = people.clips(PROFILE)
    LOOPS = people.LOOP[PROFILE]

H_ = poses.REST['hand_r']
TIP = np.linalg.inv(H_) @ np.append(H_[:3, 3] + poses.nz(poses.REST['middle_01_r'][:3, 3] - H_[:3, 3]) * 0.17, 1)

# Build clean game skeleton
arm = bpy.data.armatures.new('FB_Man_Skeleton')
rig = bpy.data.objects.new('FB_Man_Rig', arm)
sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')


def unit(M):
    m = np.eye(4)
    m[:3, :3] = poses.rot(M)
    m[:3, 3] = M[:3, 3]
    return m


def add_bone(n, M, par, ln):
    b = arm.edit_bones.new(n)
    b.head = (0, 0, 0)
    b.tail = (0, max(0.02, ln), 0)
    b.matrix = Matrix(M)
    b.length = max(0.02, ln)
    b.parent = arm.edit_bones[par] if par else None
    return b


NM = lambda b: RN.get(b, b)
for b in KEEP:
    add_bone(NM(b), unit(poses.REST[b]), NM(keeper(poses.P[b])) if poses.P[b] else None, min(0.3, L0[b]))

HR = unit(poses.REST['hand_r'])
tip = (poses.REST['hand_r'] @ TIP)[:3]
TM = HR.copy()
TM[:3, 3] = tip
add_bone('tip', TM, 'hand_R', 0.05)

SK = {}
for a in range(JC):
    for j in range(KS - 1):
        M = np.eye(4)
        M[:3, :3] = poses.rot(np.pad(F0[a, j], (0, 1)))
        M[:3, 3] = J0[a, j]
        n = f'skirt_{a:02d}_{j}'
        add_bone(n, M, f'skirt_{a:02d}_{j-1}' if j else 'pelvis', np.linalg.norm(J0[a, j + 1] - J0[a, j]))
        SK[n] = (a, j)

bpy.ops.object.mode_set(mode='OBJECT')
REST = {b.name: np.array(b.matrix_local) for b in arm.bones}
PAR = {b.name: b.parent.name if b.parent else None for b in arm.bones}

# Transfer cloth-skirt & skeletal weights
sk = next(o for o in parts if o['part'] == 'skirt')
NC = 151
NR = len(sk.data.vertices) // NC
REST_SK = np.array([v.co for v in sk.data.vertices])

for o in parts:
    o.modifiers.clear()
    W = []
    gn = {g.index: g.name for g in o.vertex_groups}
    for i, v in enumerate(o.data.vertices):
        w = {}
        if o is sk or (o['part'] == 'stitch' and v.co.z < 0.9):
            if o is sk:
                r, c = divmod(i, NC)
            else:
                d = ((REST_SK - np.array(v.co)) ** 2).sum(1)
                r, c = divmod(int(d.argmin()), NC)
            u = c / 15.0
            a = min(JC - 2, int(u))
            f = u - a
            q = np.interp(r, (2, 14, 26, NR - 2), (0, 1, 2, 3))
            top = min(1.0, max(0.0, (r - 1) / 5.0))
            j = min(KS - 2, int(q))
            fr = q - j
            for aa, fa in ((a, 1.0 - f), (a + 1, f)):
                s_ = poses.sm(fr, 0.65, 1.0) * 0.5 if j < KS - 2 else 0.0
                e_ = (1.0 - poses.sm(fr, 0.0, 0.35)) * 0.5 if j > 0 else 0.0
                for jj, wj in ((j, 1.0 - s_ - e_), (j + 1, s_), (j - 1, e_)):
                    if wj > 0:
                        w[f'skirt_{aa:02d}_{jj}'] = w.get(f'skirt_{aa:02d}_{jj}', 0.0) + fa * wj * top
            w['pelvis'] = w.get('pelvis', 0.0) + 1.0 - top
        else:
            for g in v.groups:
                if g.group in gn and gn[g.group] in poses.P:
                    b = NM(keeper(gn[g.group]))
                    w[b] = w.get(b, 0.0) + g.weight
        if not w:
            w['chest'] = 1.0
        z = sorted(w.items(), key=lambda x: -x[1])[:8]
        t = sum(x[1] for x in z) or 1.0
        W.append([(k, x / t) for k, x in z if x / t > 0.004])
    o.vertex_groups.clear()
    G = {}
    for i, w in enumerate(W):
        for k, x in w:
            if k not in G:
                G[k] = o.vertex_groups.new(name=k)
            G[k].add([i], x, 'REPLACE')

body_mat = bpy.data.materials.new('M_BG_Man')
lens_mat = bpy.data.materials.new('M_BG_Glow')
for o in parts:
    o.data.materials.clear()
    o.data.materials.append(lens_mat if o['part'] in ('glass',) else body_mat)
    for p in o.data.polygons:
        p.use_smooth = True

for x in bpy.context.selected_objects:
    x.select_set(False)
for o in parts:
    o.select_set(True)
sk0 = next(o for o in parts if o['part'] == 'coat')
bpy.context.view_layer.objects.active = sk0
bpy.ops.object.join()
man = bpy.context.object
man.name = 'SK_FB_' + EXPORT_NAME
man.data.name = man.name
man.parent = rig
man.matrix_parent_inverse = Matrix()
m = man.modifiers.new('rig', 'ARMATURE')
m.object = rig

tris = sum(len(p.vertices) - 2 for p in man.data.polygons)
say(EXPORT_NAME, 'tris:', tris, 'bones:', len(arm.bones))

# Bake NLA clips with cloth-simulated skirt motion
rig.animation_data_create()
for n, F in O.items():
    if n not in CL:
        continue
    act = bpy.data.actions.new(f'A_{EXPORT_NAME}_{n}')
    rig.animation_data.action = act
    Z = list(range(len(F))) + ([0] if n in LOOPS else [])
    for f, i in enumerate(Z):
        M = F[i]
        Wd = {NM(b): unit(M[b]) for b in KEEP}
        t = np.eye(4)
        t[:3, :3] = Wd['hand_R'][:3, :3]
        t[:3, 3] = (M['hand_r'] @ TIP)[:3]
        Wd['tip'] = t
        J, Fr = CL[n][i]
        J, Fr = J.copy(), Fr.copy()
        lim = (40, 52, 62) if n != 'Fall' else (400, 400, 400)
        for a in range(JC):
            for j in range(KS - 1):
                d = poses.nz(CL[n][i][0][a, j + 1] - CL[n][i][0][a, j])
                ang = math.degrees(math.acos(max(-1, min(1, -d[2]))))
                want = d
                if ang > lim[j] * 0.7:
                    k_ = lim[j] * (0.7 + 0.3 * (1 - math.exp(-(ang - lim[j] * 0.7) / (lim[j] * 0.3))))
                    h_ = poses.nz(np.array([d[0], d[1], 1e-6]))
                    t_ = math.radians(k_)
                    want = h_ * math.sin(t_) + np.array([0, 0, -math.cos(t_)])
                r_ = poses.between(d, want)
                Fr[a, j] = r_ @ Fr[a, j]
                J[a, j + 1] = J[a, j] + want * np.linalg.norm(J0[a, j + 1] - J0[a, j])
        J[..., 2] = np.maximum(J[..., 2], 0.03)
        for s_name, (a, j) in SK.items():
            x = np.eye(4)
            x[:3, :3] = poses.rot(np.pad(Fr[a, j], (0, 1)))
            x[:3, 3] = J[a, j]
            Wd[s_name] = x
        for b in arm.bones:
            p = PAR[b.name]
            x = (
                np.linalg.inv(np.linalg.inv(REST[p]) @ REST[b.name]) @ np.linalg.inv(Wd[p]) @ Wd[b.name]
                if p else np.linalg.inv(REST[b.name]) @ Wd[b.name]
            )
            pb = rig.pose.bones[b.name]
            pb.rotation_mode = 'QUATERNION'
            loc, quat, _ = Matrix(x).decompose()
            if f and pb.rotation_quaternion.dot(quat) < 0:
                quat.negate()
            pb.location = loc
            pb.rotation_quaternion = quat
            pb.keyframe_insert('location', frame=f)
            pb.keyframe_insert('rotation_quaternion', frame=f)
    rig.animation_data.action = None
    tr = rig.animation_data.nla_tracks.new()
    tr.name = act.name
    st = tr.strips.new(act.name, 0, act)
    st.name = act.name

for pb in rig.pose.bones:
    pb.matrix_basis = Matrix()

os.makedirs('C:/FBExport/game', exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=f'C:/FBExport/w/ppl/{EXPORT_NAME}.blend')
for x in bpy.context.selected_objects:
    x.select_set(False)
man.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
out_fbx = f'C:/FBExport/game/SK_FB_{EXPORT_NAME}.fbx'
bpy.ops.export_scene.fbx(
    filepath=out_fbx,
    use_selection=True,
    object_types={'MESH', 'ARMATURE'},
    axis_forward='-Y',
    axis_up='Z',
    apply_unit_scale=True,
    mesh_smooth_type='FACE',
    add_leaf_bones=False,
    colors_type='LINEAR',
    bake_anim=True,
    bake_anim_use_all_actions=False,
    bake_anim_use_nla_strips=True,
    bake_anim_simplify_factor=0,
)
say('EXPORTED', out_fbx)
