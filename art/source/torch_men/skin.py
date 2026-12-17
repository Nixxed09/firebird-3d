"""Ties the clothes to the skeleton. Cloth that hangs gets its own bones later."""
import bpy,sys
from mathutils import Vector
from mathutils.kdtree import KDTree
bpy.ops.wm.open_mainfile(filepath='C:/FBExport/w/torchman_raw.blend')
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE'); body=bpy.data.objects['body']
names={g.index:g.name for g in body.vertex_groups}; bvs=body.data.vertices
def clean(n):
    n=n.split('_twist')[0]+('_'+n[-1] if '_twist' in n else '')
    for k in('_correctiveRoot','_bck','_fwd','_in','_out','_tricep','_bicep','_pec','_scap','_kneeBack','_knee','_ankle','_wrist','_palm'): pass
    return n
kd=KDTree(len(bvs)); [kd.insert(v.co,i) for i,v in enumerate(bvs)]; kd.balance()
deform={b.name for b in rig.data.bones}
def weights(co,n,allow=None):
    W={}
    for c,i,d in kd.find_n(co,n):
        k=1/(d+.004)
        for g in bvs[i].groups:
            nm=names[g.group]
            if nm in deform and (not allow or allow(nm)): W[nm]=W.get(nm,0)+g.weight*k
    W=dict(sorted(W.items(),key=lambda x:-x[1])[:6]); s=sum(W.values()) or 1; return {k:v/s for k,v in W.items() if v/s>.01}
TORSO=lambda n:n.startswith(('spine','pelvis','clavicle'))
def put(o,f):
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    G={}
    for v in o.data.vertices:
        for n,w in f(v.co).items():
            if n not in G: G[n]=o.vertex_groups.new(name=n)
            G[n].add([v.index],w,'REPLACE')
    o.parent=None; m=o.modifiers.new('rig','ARMATURE'); m.object=rig
def mix(a,b,t): 
    r={k:v*(1-t) for k,v in a.items()}
    for k,v in b.items(): r[k]=r.get(k,0)+v*t
    return r
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(max(0,min(1,(x-a)/(b-a))))
for o in [o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.name!='body']:
    k=o.name.split('.')[0].split('_')[0]
    for m in list(o.modifiers): o.modifiers.remove(m)
    ctr=sum((v.co for v in o.data.vertices),Vector())/len(o.data.vertices)
    if k in('head','rim','bridge','glass','cup','gstrap'): f=lambda c:{'head':1.}
    elif k in('wrap','hood'): f=lambda c:mix(weights(c,40,TORSO),{'head':1.},sm(1.53,1.63,c.z))
    elif k in('belt','satchel','flap','bagstrap','beltstitch','beltrivet','pouch','flask','flaskstrap'): f=lambda c:{'pelvis':1.}
    elif k=='skirt': f=lambda c:mix({'pelvis':1.},weights(c,60,lambda n:n.startswith(('pelvis','thigh','calf'))),sm(.98,.62,c.z) if False else sm(0,1,(.99-c.z)/.40))
    elif k in('buckle','sole','balrivet'):
        w0=({'pelvis':1.} if .85<ctr.z<1.08 else weights(ctr,60,TORSO if ctr.z>1.08 else None)); f=lambda c,w0=w0:w0
        if k=='sole': f=lambda c:weights(c,12)
    elif k in('baldric','chest','balstitch'): f=lambda c:weights(c,50,TORSO)
    elif k=='stitch' and ctr.z<.9: f=lambda c:{'pelvis':1.}
    elif k in('cape','stitch'): f=lambda c:weights(c,60,lambda n:n.startswith(('spine','clavicle','upperarm','neck')))
    elif k=='gloves': f=lambda c:weights(c,6)
    elif k=='coat': f=lambda c:weights(c,24)
    elif k=='cuff': f=lambda c:{('lowerarm_l' if ctr.x>0 else 'lowerarm_r'):.75,('hand_l' if ctr.x>0 else 'hand_r'):.25}
    else: f=lambda c:weights(c,16)
    put(o,f)
bpy.ops.wm.save_as_mainfile(filepath='C:/FBExport/w/torchman_rig.blend'); print('FB_RIG ok')
