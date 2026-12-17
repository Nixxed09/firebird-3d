"""Simulates the coat's skirt through every clip and reads it back as bones: skirt_<chain>_<joint>."""
import bpy,math,sys,pickle,numpy as np,builtins
sys.path.insert(0,'C:/FBExport/w'); import poses
from mathutils import Matrix
kind,part=open('C:/FBExport/w/cloth_job.txt').read().split() if '--' not in sys.argv else sys.argv[sys.argv.index('--')+1:][:2]
def say(*a): builtins.print('FB_',*a,flush=True)
bpy.ops.wm.open_mainfile(filepath='C:/FBExport/w/torchman_rig.blend'); sc=bpy.context.scene; up=bpy.context.view_layer.update
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE'); Wi=np.linalg.inv(np.array(rig.matrix_world)); RB={b.name:np.array(b.matrix_local) for b in rig.data.bones}
keep=('skirt','trousers','boots')
for o in list(bpy.data.objects):
    if o.type=='MESH' and o.name not in keep: bpy.data.objects.remove(o)
sk=bpy.data.objects['skirt']; NC=151; NR=len(sk.data.vertices)//NC; KS=(2,14,26,NR-2); JS=list(range(0,NC,15)); rest=np.array([v.co for v in sk.data.vertices]).reshape(NR,NC,3)
for n,ratio in(('trousers',.22),('boots',.12)):
    o=bpy.data.objects[n]; m=o.modifiers.new('d','DECIMATE'); m.ratio=ratio; bpy.context.view_layer.objects.active=o; o.modifiers.move(len(o.modifiers)-1,0); bpy.ops.object.modifier_apply(modifier='d')
    c=o.modifiers.new('c','COLLISION'); o.collision.thickness_outer=.012; o.collision.cloth_friction=8
for g in list(sk.vertex_groups): sk.vertex_groups.remove(g)
g=sk.vertex_groups.new(name='pelvis'); g.add(list(range(NR*NC)),1,'REPLACE'); p=sk.vertex_groups.new(name='pin'); p.add(list(range(NC*3)),1,'REPLACE')
bpy.ops.mesh.primitive_plane_add(size=12,location=(0,0,.0)); fl=bpy.context.object; fl.modifiers.new('c','COLLISION'); fl.collision.thickness_outer=.015
bpy.ops.object.effector_add(type='WIND'); wind=bpy.context.object; wind.field.noise=1.5
m=sk.modifiers.new('cl','CLOTH'); s=m.settings; s.vertex_group_mass='pin'; s.quality=8; s.mass=.8; s.tension_stiffness=s.compression_stiffness=20; s.shear_stiffness=10; s.bending_stiffness=1.2; s.air_damping=3
k=m.collision_settings; k.collision_quality=3; k.distance_min=.006; k.use_self_collision=False
def basis(M,b):
    pr=poses.P[b]; x=Wi@M[b]
    return np.linalg.inv(np.linalg.inv(RB[pr])@RB[b])@np.linalg.inv(Wi@M[pr])@x if pr else np.linalg.inv(RB[b])@x
NAMES=[b for b in poses.ORDER if b in RB and b.startswith(('pelvis','spine_01','thigh','calf','foot','ball'))]
def joints(X):
    """chain, joint -> position; plus a frame that follows the cloth there."""
    J=np.zeros((len(JS),len(KS),3)); F=np.zeros((len(JS),len(KS),3,3))
    for a,j in enumerate(JS):
        lo,hi=max(0,j-4),min(NC,j+5)
        for b,q in enumerate(KS): J[a,b]=X[q-1:q+2,lo:hi].mean((0,1))
        for b in range(len(KS)):
            y=poses.nz(J[a,min(b+1,len(KS)-1)]-J[a,min(b,len(KS)-2)]); q=KS[b]; x=X[q-1:q+2,hi-1].mean(0)-X[q-1:q+2,lo].mean(0); x=poses.nz(x-y*(x@y)); F[a,b]=np.stack([x,y,np.cross(x,y)],1)
    return J,F
J0,F0=joints(rest)
O,info=poses.clips(kind); out={'J0':J0,'F0':F0,'clips':{}}; names=['Fall']
for n in names:
    if n not in O: continue
    F=O[n]; loop=n in poses.LOOP; N=len(F); PRE=22
    reps=max(2,math.ceil(75/N)) if loop else 1
    start=N*0; seq=[('r',i/PRE) for i in range(PRE)]+([('h',0)]*18 if not loop else [])+[('c',i%N) for i in range(N*reps+(0 if not loop else 1))]
    if rig.animation_data: rig.animation_data_clear()
    for pb in rig.pose.bones: pb.rotation_mode='QUATERNION'; pb.matrix_basis=Matrix()
    B0={b:basis(F[0],b) for b in NAMES}
    for f,(t,v) in enumerate(seq,1):
        for b in NAMES:
            pb=rig.pose.bones[b]; x=basis(F[v],b) if t=='c' else B0[b]; mm=Matrix(x); l,q,_=mm.decompose()
            if t=='r': e=v*v*(3-2*v); l=l*e; q=Matrix().to_quaternion().slerp(q,e)
            pb.rotation_quaternion=q; pb.location=l; pb.keyframe_insert('rotation_quaternion',frame=f); pb.keyframe_insert('location',frame=f)
    d={'Fwd':(0,1,0),'Back':(0,-1,0),'Left':(-1,0,0),'Right':(1,0,0)}.get(n); wind.field.strength=(1.6 if n=='Fwd' else .9) if d else .3
    from mathutils import Vector
    dv=Vector(d or (1,.3,0)); wind.location=-dv*4+Vector((0,0,.6)); wind.rotation_euler=dv.to_track_quat('Z','Y').to_euler()
    sc.frame_start=1; sc.frame_end=len(seq); m.point_cache.frame_end=len(seq); sc.frame_set(1); bpy.ops.ptcache.free_bake_all(); R=[]
    for f in range(1,len(seq)+1):
        sc.frame_set(f); e=sk.evaluated_get(bpy.context.evaluated_depsgraph_get()); a=np.zeros(NR*NC*3,'f'); e.data.vertices.foreach_get('co',a); R.append(joints(a.reshape(NR,NC,3).astype(float)))
    body=R[len(seq)-N*reps-(1 if loop else 0):]
    if loop:
        A,Z=body[-N-1:],body[-2*N-1:-N]; L=[]            # last turn, easing into the one before so that the end meets the start
        for i in range(N):
            w_=poses.sm(i/N,.45,1); Fr=A[i][1]*(1-w_)+Z[i][1]*w_ if False else None
            j=A[i][0]*(1-w_)+Z[i][0]*w_; fr=np.array([[poses.rot(np.pad(A[i][1][a,b]*(1-w_)+Z[i][1][a,b]*w_,(0,1))) for b in range(len(KS))] for a in range(len(JS))]); L.append((j,fr))
        body=L
    else: body=body[-N:]
    out['clips'][n]=body; J=np.array([b[0] for b in body]); say(kind,n,N,'hem z %.2f..%.2f'%(J[:,:,-1,2].min(),J[:,:,-1,2].max()),'widest %.2f'%np.abs(J[...,0]).max())

for q in(0,1):
    fn=f'C:/FBExport/w/cloth_{kind}_{q}.pkl'; o=pickle.load(open(fn,'rb')); hit=[k for k in out['clips'] if k in o['clips']]
    for k in hit: o['clips'][k]=out['clips'][k]
    if hit: pickle.dump(o,open(fn,'wb')); say('CLOTH ok',kind,part)
