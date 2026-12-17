import bpy,pickle,numpy as np
S={}
for kind,f in(('torch',70),('rifle',70)):
    bpy.ops.wm.open_mainfile(filepath=f'C:/FBExport/w/scene_{kind}.blend'); bpy.context.scene.frame_set(f); rig=bpy.data.objects['TM']
    if kind=='torch': obs=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Cone')]
    else: obs=[o for o in bpy.data.objects if o.name.startswith('lee_enfield')and o.type=='MESH' and not o.hide_render]
    h=rig.matrix_world@rig.pose.bones['hand_r'].matrix; S[kind]=dict(objs=[o.name for o in obs],mats={o.name:np.array(o.matrix_world) for o in obs},hand=np.array(h))
    pts=np.array([o.matrix_world@v.co for o in obs for v in o.data.vertices]); c=pts.mean(0); far=np.linalg.norm(pts-np.array(h.to_translation()),axis=1); t=pts[far>far.max()-.03].mean(0); S[kind]['tip']=np.linalg.inv(np.array(h))@np.append(t,1)
    print('FB_GRIP',kind,len(obs),[o.name for o in obs][:3],t)
pickle.dump(S,open('C:/FBExport/w/grip.pkl','wb'))
