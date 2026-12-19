"""One lean body from the high clothes: low mesh, one 4K atlas (colour, normal, AO/rough/metal)."""
import sys,bpy
from mathutils import Matrix
WHO,SIZE=sys.argv[sys.argv.index('--')+1],int(sys.argv[sys.argv.index('--')+2])
bpy.ops.wm.open_mainfile(filepath=f'C:/FBExport/w/ppl/high_{WHO}.blend'); sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.render.threads_mode='AUTO'
pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices(); [setattr(d,'use',True) for d in pr.devices]; sc.cycles.device='GPU'
import pickle,numpy as np,os,time,builtins
T0=time.time()
def print(*a,**k): builtins.print(*a,'%.0fs'%(time.time()-T0))
up=bpy.context.view_layer.update
for o in list(bpy.data.objects):
    if o.type=='MESH' and o.hide_render: bpy.data.objects.remove(o)
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
def act(o):
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
high=[o for o in bpy.data.objects if o.type=='MESH' and not o.name.startswith('Plane')]
G={}
for o in high:
    if o.get('new'): G.setdefault('coal' if o.name.startswith('coal') else 'gear',[]).append(o)
for k,q in G.items():                                  # hundreds of small pieces are one job, not hundreds
    for x in bpy.context.selected_objects: x.select_set(False)
    for o in q: o.select_set(True)
    bpy.context.view_layer.objects.active=q[0]; bpy.ops.object.join(); q[0].name=k; q[0]['new']=1
high=[o for o in bpy.data.objects if o.type=='MESH' and not o.name.startswith('Plane')]
for o in high:
    for m in list(o.modifiers): o.modifiers.remove(m)
    for p in o.data.polygons: p.use_smooth=True
GOAL={'coat':9000,'gloves':5200,'trousers':4200,'boots':5200,'hood':4600,'head':1000,'wrap':5200,'cape':5800,'skirt':99999,'satchel':900,'flap':700,'rim':420,'glass':300,'cup':200,'buckle':260,'lee':9500,'pouch':350,'flask':900,'beltstitch':3000,'balstitch':4000,'beltrivet':40,'balrivet':40}
low=[]
for o in high:
    k=o.name.split('.')[0].split('_')[0]; l=o.copy(); l.data=o.data.copy(); l.name='low_'+o.name; sc.collection.objects.link(l); low.append((l,o,k)); act(l)
    tris=sum(len(p.vertices)-2 for p in l.data.polygons); t=99999 if o.get('new') else GOAL.get(k,99999)
    if tris>t: m=l.modifiers.new('d','DECIMATE'); m.ratio=t/tris; bpy.ops.object.modifier_apply(modifier='d')
    while l.data.uv_layers: l.data.uv_layers.remove(l.data.uv_layers[0])
    l.data.uv_layers.new(name='uv')
    if not o.get('new'): l.data.materials.clear()
print('FB_TRIS',{k:sum(sum(len(p.vertices)-2 for p in l.data.polygons) for l,_,q in low if q==k) for k in {q for _,_,q in low}})
sew=[x for x in low if 'stitch' in x[2]]; low=[x for x in low if 'stitch' not in x[2]]
for l,o,k in low:
    act(l); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.05,island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
for x in bpy.context.selected_objects: x.select_set(False)
for l,_,_ in low: l.select_set(True)
bpy.context.view_layer.objects.active=low[0][0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
BIG={'hood':1.25,'wrap':1.5,'rim':1.5,'glass':1.2,'buckle':1.3,'boots':.8,'trousers':.6,'head':.25,'sole':.3,'gloves':1.1,'stitch':.5,'beltstitch':.4,'balstitch':.4,'lee':1.}
for l,_,k in low:
    uv=l.data.uv_layers[0].data; a=np.zeros(len(uv)*2,'f'); uv.foreach_get('uv',a); a*=BIG.get(k,1); uv.foreach_set('uv',a)
for l,_,_ in low: l.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(margin=.0012,rotate=True,scale=True); bpy.ops.object.mode_set(mode='OBJECT')
for l,_,_ in low:
    uv=l.data.uv_layers[0].data; a=np.zeros(len(uv)*2,'f'); uv.foreach_get('uv',a); uv.foreach_set('uv',a*.99)
for l,_,_ in sew: uv=l.data.uv_layers[0].data; uv.foreach_set('uv',np.full(len(uv)*2,.9965,'f'))
us=np.concatenate([np.array([d.uv[:] for d in l.data.uv_layers[0].data]) for l,_,_ in low]); print('FB_UV',us.min(0),us.max(0)); own=[x for x in low if x[1].get('new')]; low=[x for x in low if not x[1].get('new')]; print('FB_OWN',len(own),len(low))
# bakes
for o in bpy.data.objects:
    if o.name.startswith('Plane'): o.hide_render=True
img={n:bpy.data.images.new('T_PP_'+n,SIZE,SIZE,float_buffer=False,is_data=(n!='Color')) for n in('Color','Normal','AO','Rough','Metal')}
lm=bpy.data.materials.new('Low'); lm.use_nodes=True; ti=lm.node_tree.nodes.new('ShaderNodeTexImage'); lm.node_tree.nodes.active=ti; lm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.6
for l,_,_ in low: l.data.materials.append(lm)
OT=[]
for m in {m for _,h,_ in own for m in h.data.materials}: t_=m.node_tree.nodes.new('ShaderNodeTexImage'); t_.name='OT'; m.node_tree.nodes.active=t_; t_.select=True; OT.append(t_)
sc.render.bake.use_selected_to_active=True; sc.render.bake.cage_extrusion=.007; sc.render.bake.max_ray_distance=.02; sc.render.bake.margin=6; sc.render.bake.use_clear=False
mats={m for _,h,_ in low+own for m in h.data.materials if m}
def route(sock):
    for m in mats:
        nt=m.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
        if sock is None: nt.links.new(p.outputs[0],out.inputs[0]); continue
        e=nt.nodes.get('BK') or nt.nodes.new('ShaderNodeEmission'); e.name='BK'; i=p.inputs[sock]
        for k in list(e.inputs[0].links): nt.links.remove(k)
        if i.links: nt.links.new(i.links[0].from_socket,e.inputs[0])
        else: v=i.default_value; e.inputs[0].default_value=tuple(v) if hasattr(v,'__len__') else (v,v,v,1)
        nt.links.new(e.outputs[0],out.inputs[0])
LAYER={'coat':0,'gloves':0,'boots':0,'head':0,'satchel':0,'glass':0,'Cone':0,'cape':1,'trousers':1,'cuff':1,'wrap':1,'flask':1,'pouch':1,'lee':1,'hood':2,'skirt':2,'belt':2,'baldric':2,'chest':2,'flap':2,'flaskstrap':2,'sole':2,'cup':2,'bagstrap':3,'bootstrap':3,'gstrap':3,'stitch':3,'beltstitch':3,'balstitch':3,'rim':3}
GR=[q for q in[[x for x in low if LAYER.get(x[2],4)==g] for g in range(5)] if q]
def solo(x): act(x)
J=[]
for g in GR:                                            # one joined stand-in for each layer, so a 4K bake runs 5 times and not 150
    pair=[]
    for side in(0,1):
        c=[]
        for x in g: o=x[side].copy(); o.data=x[side].data.copy(); sc.collection.objects.link(o); c.append(o)
        for x in bpy.context.selected_objects: x.select_set(False)
        for o in c: o.select_set(True)
        bpy.context.view_layer.objects.active=c[0]; bpy.ops.object.join(); pair.append(bpy.context.object)
    J.append(pair)
c=[]                                                   # pieces that keep their full shape are baked straight onto themselves
for x in own: o=x[0].copy(); o.data=x[0].data.copy(); sc.collection.objects.link(o); c.append(o)
for x in bpy.context.selected_objects: x.select_set(False)
for o in c: o.select_set(True)
bpy.context.view_layer.objects.active=c[0]; bpy.ops.object.join(); SELF=bpy.context.object; SELF.hide_render=True
for l,h,k in own: l.hide_render=h.hide_render=True
for l,h,k in low: l.hide_render=h.hide_render=True
def bake(name,kind,samples):
    ti.image=img[name]; sc.cycles.samples=samples
    for l,h in J:
        for q,w in J: q.hide_render=w.hide_render=True
        l.hide_render=h.hide_render=False
        for x in bpy.context.selected_objects: x.select_set(False)
        h.select_set(True); l.select_set(True); bpy.context.view_layer.objects.active=l; bpy.ops.object.bake(type=kind)
    for q,w in J: q.hide_render=w.hide_render=True
    for t_ in OT: t_.image=img[name]
    SELF.hide_render=False; act(SELF); sc.render.bake.use_selected_to_active=False; bpy.ops.object.bake(type=kind); sc.render.bake.use_selected_to_active=True; SELF.hide_render=True
for n,s in(('Color','Base Color'),('Rough','Roughness'),('Metal','Metallic')): route(s); bake(n,'EMIT',6); print('FB_BAKED',n)
route(None); bake('Normal','NORMAL',8); print('FB_BAKED Normal')
sc.render.bake.use_selected_to_active=False; ti.image=img['AO']; sc.cycles.samples=40; sc.world.light_settings.distance=.25
for l,h in J: h.hide_render=True; l.hide_render=False
SELF.hide_render=False
for t_ in OT: t_.image=img['AO']
for l,h in J: act(l); bpy.ops.object.bake(type='AO')
act(SELF); bpy.ops.object.bake(type='AO'); bpy.data.objects.remove(SELF)
for l,h in J: bpy.data.objects.remove(l); bpy.data.objects.remove(h)
low+=own
for l,h,k in low: l.hide_render=False
print('FB_BAKED AO')
px={n:np.array(i.pixels[:],'f').reshape(SIZE,SIZE,4) for n,i in img.items()}
q=int(SIZE*.9935)
coal=[l for l,h,k in low if k=='coal']
px['Color'][q:,q:]=(.52,.42,.31,1); px['Normal'][q:,q:]=(.5,.5,1,1); px['AO'][q:,q:]=1; px['Rough'][q:,q:]=.8; px['Metal'][q:,q:]=0
for n in('Color','Normal'): img[n].pixels.foreach_set(px[n].ravel())
low+=sew
orm=np.ones((SIZE,SIZE,4),'f'); orm[...,0]=px['AO'][...,0]; orm[...,1]=px['Rough'][...,0]; orm[...,2]=px['Metal'][...,0]
I=bpy.data.images.new('T_PP_ORM',SIZE,SIZE,is_data=True); I.pixels.foreach_set(orm.ravel())
for n,i in(('Color',img['Color']),('Normal',img['Normal']),('ORM',I)): i.filepath_raw=f'C:/FBExport/game/T_{WHO}_{n}.png'; i.file_format='PNG'; i.save()
for _,h,_ in low: bpy.data.objects.remove(h)
for l,_,k in low: l['part']=k
bpy.ops.wm.save_as_mainfile(filepath='C:/FBExport/w/ppl/low_'+WHO+'.blend'); print('FB_LOW ok')
