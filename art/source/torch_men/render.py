import bpy,math,sys
from mathutils import Vector,Matrix
a=sys.argv[sys.argv.index('--')+1:]; src=a[0]; tag=a[1]
bpy.ops.wm.open_mainfile(filepath='C:/FBExport/w/'+src)
def mat(name,col,col2,rough,metal=0,scale=8,bump=.25,fine=260,weave=False,emit=None,edge=None,dust=0.,scratch=1.,soft=1.):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; p=n['Principled BSDF']; lk=l.new
    tc=n.new('ShaderNodeTexCoord').outputs['Object']
    def noise(s,d=6,r=.6,dist=0,vec=None):
        x=n.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=s; x.inputs['Detail'].default_value=d; x.inputs['Roughness'].default_value=r; x.inputs['Distortion'].default_value=dist; lk(vec or tc,x.inputs['Vector']); return x.outputs['Fac']
    def ramp(v,a,b,flip=False):
        x=n.new('ShaderNodeMapRange'); x.inputs['From Min'].default_value=a; x.inputs['From Max'].default_value=b; x.interpolation_type='SMOOTHSTEP'; lk(v,x.inputs['Value'])
        if flip: x.inputs['To Min'].default_value=1; x.inputs['To Max'].default_value=0
        return x.outputs['Result']
    def mul(a_,b_,op='MULTIPLY'):
        x=n.new('ShaderNodeMath'); x.operation=op; x.use_clamp=False
        for i,v in enumerate((a_,b_)):
            if hasattr(v,'links'): lk(v,x.inputs[i])
            else: x.inputs[i].default_value=v
        return x.outputs[0]
    def mix(f,a_,b_,mode='MIX'):
        x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type=mode
        for i,v in((0,f),(6,a_),(7,b_)):
            if hasattr(v,'links'): lk(v,x.inputs[i])
            else: x.inputs[i].default_value=v if i==0 else (*v,1)
        return x.outputs[2]
    big=noise(scale,9,.65); c=mix(ramp(big,.33,.68),col,col2); ro=mul(big,.29); ro=mul(ro,rough-.13,'ADD')
    c=mix(mul(ramp(noise(scale*4.5,8,.7),.45,.75),.55),c,tuple(x*1.75 for x in col2)) if not metal else c
    h=None
    if edge or metal:                                     # worn high spots, dark and greasy hollows
        g=n.new('ShaderNodeNewGeometry').outputs['Pointiness']; ng=noise(scale*7,8,.75)
        wear=mul(ramp(mul(g,mul(mul(ng,-.5,'ADD'),.085),'ADD'),.506,.545),.9*soft); deep=ramp(g,.455,.497,True)
        ao=n.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=.03; ao.samples=8; dirt=ramp(ao.outputs['AO'],.35,.95,True)
        e=edge or tuple(min(1,x*1.5) for x in col2); c=mix(wear,c,e); grime=mul(mul(deep,.75*soft),mul(dirt,.6),'MAXIMUM')
        c=mix(grime,c,tuple(x*.16 for x in col) if not metal else (.03,.018,.008)); ro=mul(ro,mul(grime,.22),'ADD')
        if not metal: ro=mul(ro,mul(wear,.10),'ADD')
        if edge and scratch:                              # scuffs: thin lines, every which way
            mp=n.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(.5,.7,.3); mp.inputs['Scale'].default_value=(1,1,.12); lk(tc,mp.inputs['Vector'])
            vo=n.new('ShaderNodeTexVoronoi'); vo.feature='DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value=38; lk(mp.outputs['Vector'],vo.inputs['Vector'])
            sc_=mul(ramp(vo.outputs['Distance'],.0,.012,True),ramp(noise(scale*1.7,4),.52,.66)); c=mix(mul(sc_,.55*scratch),c,edge); h=mul(sc_,-.6)
    if dust:                                              # road dust climbing from the hem
        sx=n.new('ShaderNodeSeparateXYZ'); lk(tc,sx.inputs[0]); du=mul(mul(ramp(mul(sx.outputs['Z'],mul(noise(9,6),.42),'ADD'),.30,.86,True),ramp(noise(26,8,.7),.30,.72)),dust); c=mix(du,c,(.22,.145,.085)); ro=mul(ro,mul(du,.30),'ADD')
    lk(c,p.inputs['Base Color']); cl=n.new('ShaderNodeClamp'); cl.inputs['Min'].default_value=.12; cl.inputs['Max'].default_value=1; lk(ro,cl.inputs['Value']); lk(cl.outputs[0],p.inputs['Roughness']); p.inputs['Metallic'].default_value=metal
    nrm=None
    def bmp(v,st,di):
        nonlocal nrm
        b=n.new('ShaderNodeBump'); b.inputs['Strength'].default_value=st; b.inputs['Distance'].default_value=di; lk(v,b.inputs['Height'])
        if nrm: lk(nrm,b.inputs['Normal'])
        nrm=b.outputs['Normal']
    if weave:
        for rot in(0,1):
            w=n.new('ShaderNodeTexWave'); w.bands_direction='Z' if rot else 'X'; w.inputs['Scale'].default_value=fine*.36; w.inputs['Distortion'].default_value=1.2; w.inputs['Detail'].default_value=2; lk(tc,w.inputs['Vector']); bmp(w.outputs['Fac'],bump,.0007)
    elif bump:
        v=n.new('ShaderNodeTexVoronoi'); v.feature='SMOOTH_F1'; v.inputs['Scale'].default_value=fine; lk(tc,v.inputs['Vector']); bmp(v.outputs['Distance'],bump,.0011)
        if edge:
            cr=n.new('ShaderNodeTexVoronoi'); cr.feature='DISTANCE_TO_EDGE'; cr.inputs['Scale'].default_value=62; wv=n.new('ShaderNodeVectorMath'); wv.operation='ADD'; nv=n.new('ShaderNodeTexNoise'); nv.inputs['Scale'].default_value=24; lk(tc,nv.inputs['Vector']); sv=n.new('ShaderNodeVectorMath'); sv.operation='SCALE'; sv.inputs['Scale'].default_value=.035; lk(nv.outputs['Color'],sv.inputs[0]); lk(tc,wv.inputs[0]); lk(sv.outputs[0],wv.inputs[1]); lk(wv.outputs[0],cr.inputs['Vector'])
            bmp(mul(ramp(cr.outputs['Distance'],0,.09),ramp(noise(13,5),.3,.6),'MAXIMUM'),.45,.0012)
    if h: bmp(h,.5,.0008)
    if not metal or bump: bmp(noise(scale*3.2,6),.35 if not metal else .12,.006)
    if nrm: lk(nrm,p.inputs['Normal'])
    return m
coat=mat('Coat',(.016,.0095,.007),(.044,.025,.016),.47,edge=(.19,.105,.055),dust=.75)
coats=mat('CoatSkirt',(.016,.0095,.007),(.044,.025,.016),.47,edge=(.19,.105,.055),dust=.6,soft=.28)
hoodm=mat('Hood',(.045,.022,.013),(.10,.050,.028),.62,edge=(.25,.135,.075))
strap=mat('Strap',(.022,.0095,.0045),(.058,.024,.010),.42,edge=(.17,.080,.036))
bagm=mat('Bag',(.060,.026,.012),(.14,.062,.026),.50,edge=(.34,.18,.08))
wrapm=mat('Wrap',(.050,.024,.018),(.11,.052,.036),.92,weave=True,fine=420,bump=.5)
trou=mat('Trousers',(.028,.022,.018),(.060,.046,.036),.93,weave=True,fine=420,bump=.5,dust=.45)
boot=mat('Boots',(.030,.016,.010),(.085,.043,.023),.46,edge=(.25,.135,.07),dust=.38)
glove=mat('Gloves',(.028,.014,.009),(.085,.040,.021),.48,edge=(.17,.09,.045))
brassm=mat('Brass',(.20,.105,.035),(.62,.37,.12),.34,1,bump=.05)
glassm=mat('Glass',(.010,.009,.008),(.02,.016,.012),.05,0,bump=0); glassm.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=1
dark=mat('Dark',(.004,.003,.003),(.007,.005,.004),.95,bump=0)
flaskm=mat('Flask',(.10,.050,.018),(.36,.20,.065),.36,1,scale=14,bump=.05)
thread=mat('Thread',(.20,.12,.06),(.30,.19,.10),.8)
PICK={'coat':coat,'skirt':coats,'stitch':thread,'beltstitch':thread,'balstitch':thread,'beltrivet':brassm,'balrivet':brassm,'pouch':bagm,'flask':flaskm,'flaskstrap':strap,'cape':coats,'hood':hoodm,'wrap':wrapm,'trousers':trou,'boots':boot,'gloves':glove,'cuff':strap,'belt':strap,'baldric':strap,'chest':strap,'satchel':bagm,'flap':bagm,'bagstrap':strap,'bootstrap':strap,'gstrap':strap,'buckle':brassm,'rim':brassm,'bridge':brassm,'cup':strap,'glass':glassm,'head':dark,'sole':dark}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    k=o.name.split('.')[0].split('_')[0]
    if k in PICK:
        o.data.materials.clear(); o.data.materials.append(PICK[k])
        for p in o.data.polygons: p.use_smooth=True; p.material_index=0
        if k in('skirt','cape','hood') and not o.get('solid'):
            m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.005; m.offset=0; s=o.modifiers.new('ss','SUBSURF'); s.levels=s.render_levels=1
    else: o.hide_render=True
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=72; sc.cycles.use_denoising=True
import os
if os.environ.get('FB_CPU'): sc.render.threads_mode='FIXED'; sc.render.threads=10; sc.cycles.samples=40
else:
  try:
    pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices(); [setattr(d,'use',True) for d in pr.devices]; sc.cycles.device='GPU'
  except Exception as e: print(e)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.62,.78,1); w.node_tree.nodes['Background'].inputs[1].default_value=.75
def sun(d,e,c,an):
    L=bpy.data.lights.new('s','SUN'); L.energy=e; L.color=c; L.angle=an; o=bpy.data.objects.new('s',L); sc.collection.objects.link(o); o.rotation_euler=Vector(d).to_track_quat('-Z','Y').to_euler()
sun((.75,.75,-.75),5.2,(1,.80,.55),.02)
bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,-.012)); g=bpy.context.object; gm=mat('Ground',(.32,.21,.12),(.52,.36,.21),.7,scale=2); g.data.materials.append(gm)
bpy.ops.mesh.primitive_plane_add(size=30,location=(0,5,0),rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(gm)
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
def shot(n,frm,to,lens,x,y):
    co.location=frm; co.rotation_euler=(Vector(to)-Vector(frm)).to_track_quat('-Z','Y').to_euler(); cam.lens=lens; sc.render.resolution_x=x; sc.render.resolution_y=y; sc.render.filepath=f'C:/FBExport/w/{tag}-{n}.png'; bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    shot('full',(-1.5,-4.0,1.45),(0,0,.93),58,760,1000); shot('head',(-.45,-1.5,1.72),(0,0,1.60),70,760,760); shot('back',(2.0,3.4,1.6),(0,0,.93),58,600,800)
