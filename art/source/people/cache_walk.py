"""Every motion clip as plain bone matrices (armature space, metres), in moves.pkl."""
import bpy,pickle,numpy as np
bpy.ops.wm.open_mainfile(filepath='C:/FBExport/w/torchman_rig.blend'); sc=bpy.context.scene; D=pickle.load(open('C:/FBExport/w/moves.pkl','rb'))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE'); W=np.array(rig.matrix_world)
D['rest']={b.name:W@np.array(b.matrix_local) for b in rig.data.bones}; D['parent']={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
for c in ['MF_Unarmed_Walk_'+d for d in('Fwd','Bwd','Left','Right')]:
    b=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f'C:/FBExport/out/{c}.fbx'); nw=set(bpy.data.objects)-b; r=next(o for o in nw if o.type=='ARMATURE')
    f0,f1=map(int,r.animation_data.action.frame_range); F=[]
    for f in range(f0,f1+1):
        sc.frame_set(f); w=r.matrix_world; F.append({p.name:np.array(w@p.matrix) for p in r.pose.bones if p.name in D['rest']})
    D[c]=F
    # ground speed of a planted foot: how far one cycle carries him
    L=[(np.array([x[k][:3,3] for x in F])) for k in('foot_l','foot_r')]; s=[]
    for p in L:
        v=np.diff(p,axis=0); lo=p[:-1,2]<p[:,2].min()+.035; s.append(np.linalg.norm(np.median(v[lo][:,:2],axis=0)))
    print('FB_CLIP',c,len(F),'cycle metres %.2f %.2f'%tuple(x*(len(F)-1) for x in s))
    for o in nw: bpy.data.objects.remove(o)
pickle.dump(D,open('C:/FBExport/w/moves.pkl','wb')); print('FB_ALL',list(D['rest'])[:200])
