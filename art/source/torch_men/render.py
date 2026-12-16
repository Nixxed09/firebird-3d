import bpy,math,sys
from mathutils import Vector,Matrix
a=sys.argv[sys.argv.index('--')+1:]; src=a[0]; tag=a[1]
bpy.ops.wm.open_mainfile(filepath='C:/FBExport/w/'+src)
def mat(name,col,col2,rough,metal=0,scale=8,bump=.25,fine=260,weave=False,emit=None,edge=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; p=n['Principled BSDF']
    tc=n.new('ShaderNodeTexCoord'); 
    big=n.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value=scale; big.inputs['Detail'].default_value=9; big.inputs['Roughness'].default_value=.65; l.new(tc.outputs['Object'],big.inputs['Vector'])
    r=n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.33; r.color_ramp.elements[1].position=.68; r.color_ramp.elements[0].color=(*col,1); r.color_ramp.elements[1].color=(*col2,1); l.new(big.outputs['Fac'],r.inputs['Fac'])
    out=r.outputs['Color']
    if edge:
        g=n.new('ShaderNodeNewGeometry'); er=n.new('ShaderNodeValToRGB'); er.color_ramp.elements[0].position=.505; er.color_ramp.elements[1].position=.60; l.new(g.outputs['Pointiness'],er.inputs['Fac'])
        mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; l.new(er.outputs['Color'],mx.inputs['Factor']); l.new(out,mx.inputs[6]); mx.inputs[7].default_value=(*edge,1); out=mx.outputs[2]
    l.new(out,p.inputs['Base Color'])
    rr=n.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value=rough-.13; rr.inputs['To Max'].default_value=rough+.16; l.new(big.outputs['Fac'],rr.inputs['Value']); l.new(rr.outputs['Result'],p.inputs['Roughness'])
    p.inputs['Metallic'].default_value=metal
    f=n.new('ShaderNodeTexVoronoi' if not weave else 'ShaderNodeTexNoise'); f.inputs['Scale'].default_value=fine; l.new(tc.outputs['Object'],f.inputs['Vector'])
    b=n.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; b.inputs['Distance'].default_value=.0015; l.new(f.outputs[0],b.inputs['Height'])
    b2=n.new('ShaderNodeBump'); b2.inputs['Strength'].default_value=.35; b2.inputs['Distance'].default_value=.006; w=n.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value=scale*3.2; w.inputs['Detail'].default_value=6; l.new(tc.outputs['Object'],w.inputs['Vector']); l.new(w.outputs['Fac'],b2.inputs['Height']); l.new(b.outputs['Normal'],b2.inputs['Normal']); l.new(b2.outputs['Normal'],p.inputs['Normal'])
    return m
coat=mat('Coat',(.016,.0095,.007),(.044,.025,.016),.47,edge=(.17,.095,.052))
hoodm=mat('Hood',(.045,.022,.013),(.10,.050,.028),.62,edge=(.22,.12,.07))
strap=mat('Strap',(.034,.015,.007),(.085,.037,.015),.42,edge=(.22,.11,.050))
bagm=mat('Bag',(.060,.026,.012),(.14,.062,.026),.50,edge=(.34,.18,.08))
wrapm=mat('Wrap',(.050,.024,.018),(.11,.052,.036),.92,weave=True,fine=420,bump=.5)
trou=mat('Trousers',(.028,.022,.018),(.060,.046,.036),.93,weave=True,fine=420,bump=.5)
boot=mat('Boots',(.030,.016,.010),(.085,.043,.023),.46,edge=(.22,.12,.06))
glove=mat('Gloves',(.028,.014,.009),(.085,.040,.021),.48,edge=(.17,.09,.045))
brassm=mat('Brass',(.20,.105,.035),(.62,.37,.12),.34,1,bump=.05)
glassm=mat('Glass',(.010,.009,.008),(.02,.016,.012),.05,0,bump=0); glassm.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=1
dark=mat('Dark',(.004,.003,.003),(.007,.005,.004),.95,bump=0)
thread=mat('Thread',(.20,.12,.06),(.30,.19,.10),.8)
PICK={'coat':coat,'skirt':coat,'stitch':thread,'cape':coat,'hood':hoodm,'wrap':wrapm,'trousers':trou,'boots':boot,'gloves':glove,'cuff':strap,'belt':strap,'baldric':strap,'chest':strap,'satchel':bagm,'flap':bagm,'bagstrap':strap,'bootstrap':strap,'gstrap':strap,'buckle':brassm,'rim':brassm,'bridge':brassm,'cup':strap,'glass':glassm,'head':dark,'sole':dark}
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
