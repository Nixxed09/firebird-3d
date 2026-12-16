import sys,math
sys.argv=['x','--','torchman_rig.blend','s']; exec(open('C:/FBExport/w/render.py').read().split("if __name__")[0])
import numpy as np
from mathutils import Quaternion
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE'); rig.name='TM'
WHO=open('C:/FBExport/w/who.txt').read().strip()
CLIP,FR={'torch':('MM_Attack_01',12),'rifle':('MF_Rifle_Idle_ADS',10)}[WHO]
def load(clip):
    b=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f'C:/FBExport/out/{clip}.fbx'); r=next(o for o in set(bpy.data.objects)-b if o.type=='ARMATURE')
    for o in set(bpy.data.objects)-b: o.hide_render=True
    return r
END=70; sc.frame_start=1; sc.frame_end=END
for p in rig.pose.bones: p.rotation_mode='QUATERNION'; p.keyframe_insert('rotation_quaternion',frame=1); p.keyframe_insert('location',frame=1)
r=load(CLIP); sc.frame_set(FR); bpy.context.view_layer.update(); M={p.name:r.matrix_world@p.matrix for p in r.pose.bones}; sc.frame_set(28)
up=bpy.context.view_layer.update
for b in rig.data.bones:
    p=rig.pose.bones[b.name]
    if p.name in M: p.matrix=rig.matrix_world.inverted()@M[p.name]; up()
PB=rig.pose.bones; wp=lambda n:rig.matrix_world@PB[n].head
def aim(bone,tip,to,twist=0):
    """Turn a bone so that its child `tip` points along `to`."""
    cur=(wp(tip)-wp(bone)).normalized(); q=cur.rotation_difference(Vector(to).normalized()); 
    if twist: q=Quaternion(Vector(to).normalized(),twist)@q
    m=rig.matrix_world@PB[bone].matrix; h=m.to_translation(); PB[bone].matrix=rig.matrix_world.inverted()@(Matrix.Translation(h)@q.to_matrix().to_4x4()@Matrix.Translation(-h)@m); up()
if WHO=='torch':
    aim('clavicle_r','upperarm_r',(-.75,.05,.42)); aim('upperarm_r','lowerarm_r',(-.80,-.25,.42)); aim('lowerarm_r','hand_r',(-.10,-.30,.95))
    aim('upperarm_l','lowerarm_l',(.62,-.30,-.72)); aim('lowerarm_l','hand_l',(.18,-.80,-.42))
    for s,x in(('l',1),):
        for f in('index','middle','ring','pinky'):
            for k in('_01_','_02_','_03_'):
                if f+k+s in PB: PB[f+k+s].rotation_quaternion=Quaternion((1,0,0,0)).slerp(PB[f+k+s].rotation_quaternion,.45)
    up()
print('FB_PELVIS',wp('pelvis'),wp('hand_r'),wp('hand_l'),wp('foot_l'),wp('foot_r'))
for p in PB: p.keyframe_insert('rotation_quaternion',frame=28); p.keyframe_insert('location',frame=28)
# cloth
for n in('trousers','boots','coat'):
    o=bpy.data.objects[n]; o.modifiers.new('c','COLLISION'); o.collision.thickness_outer=.006; o.collision.cloth_friction=8
bag=bpy.data.objects['satchel']
def hang(o,pinf,bend):
    for m in list(o.modifiers):
        if m.type in('SOLIDIFY','SUBSURF'): o.modifiers.remove(m)
    g=o.vertex_groups.new(name='pin')
    for v in o.data.vertices: g.add([v.index],pinf(v.co),'REPLACE')
    m=o.modifiers.new('cl','CLOTH'); s=m.settings; s.vertex_group_mass='pin'; s.quality=10; s.mass=.45; s.tension_stiffness=s.compression_stiffness=20; s.shear_stiffness=10; s.bending_stiffness=bend; s.air_damping=1.5
    k=m.collision_settings; k.collision_quality=5; k.distance_min=.005; k.use_self_collision=True; k.self_distance_min=.004; m.point_cache.frame_end=END
    a=o.modifiers.new('s','SOLIDIFY'); a.thickness=.005; a.offset=0; b=o.modifiers.new('ss','SUBSURF'); b.levels=b.render_levels=1
sk=bpy.data.objects['skirt']
for g in list(sk.vertex_groups): sk.vertex_groups.remove(g)
g=sk.vertex_groups.new(name='pelvis'); g.add(list(range(len(sk.data.vertices))),1,'REPLACE')
def ride(o,cloth):
    for m in list(o.modifiers): o.modifiers.remove(m)
    m=o.modifiers.new('sd','SURFACE_DEFORM'); m.target=cloth; bpy.context.view_layer.objects.active=o
    with bpy.context.temp_override(object=o,active_object=o): bpy.ops.object.surfacedeform_bind(modifier='sd')
    print('FB_BIND',o.name,m.is_bound)
sc.frame_set(1); up()
for o in [o for o in bpy.data.objects if o.name.startswith('stitch')]:
    if sum(v.co.z for v in o.data.vertices)/len(o.data.vertices)<.9: 
        for m in list(sk.modifiers): 
            if m.type!='ARMATURE': sk.modifiers.remove(m)
        ride(o,sk)
hang(sk,lambda c:1. if c.z>.985 else 0.,1.0)
for f in range(1,END+1): sc.frame_set(f)
# props
H=rig.matrix_world@PB['hand_r'].matrix
kn=(wp('index_01_r')-wp('pinky_01_r')).normalized(); palm=(wp('middle_01_r')+wp('middle_02_r')+wp('middle_03_r')+wp('thumb_02_r'))/4
def cyl(r1,r2,d,loc,axis,m,seg=20):
    bpy.ops.mesh.primitive_cone_add(radius1=r1,radius2=r2,depth=d,vertices=seg,location=loc,rotation=axis.to_track_quat('Z','Y').to_euler()); o=bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth_by_angle(angle=.6); return o
if WHO=='torch':
    ax=(kn*.55+Vector((.12,0,1))).normalized(); wood=mat('Wood',(.045,.020,.009),(.12,.060,.028),.75); rag=mat('Rag',(.010,.007,.005),(.06,.030,.015),.95,weave=True)
    cyl(.014,.019,.52,palm+ax*.10,ax,wood)
    for k in range(7): cyl(.034+.004*(k%2),.037-.003*(k%3),.030,palm+ax*(.285+.021*k)+Vector((.002*(k%3-1),0,0)),(ax+Vector((.08*(k%3-1),.05*(k%2),0))).normalized(),rag)
    for k in(.27,.43): cyl(.041,.041,.008,palm+ax*k,ax,brassm)
    # fire: a volume whose edge is eaten by rising noise
    top=palm+ax*.36; d=(Vector((.25,.22,1))).normalized()
    bpy.ops.mesh.primitive_cube_add(size=1,location=top+d*.27); f=bpy.context.object; f.scale=(.50,.50,.78); f.rotation_euler=d.to_track_quat('Z','Y').to_euler(); fm=bpy.data.materials.new('Fire'); fm.use_nodes=True; n=fm.node_tree.nodes; l=fm.node_tree.links; n.clear()
    tc=n.new('ShaderNodeTexCoord'); no=n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=5.5; no.inputs['Detail'].default_value=5; no.inputs['Distortion'].default_value=1.1
    mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,.42); l.new(tc.outputs['Object'],mp.inputs['Vector']); l.new(mp.outputs['Vector'],no.inputs['Vector'])
    import textwrap
    sx=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'],sx.inputs[0])
    def ma(op,a,b=None,c=None):
        x=n.new('ShaderNodeMath'); x.operation=op
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if hasattr(v,'links'): l.new(v,x.inputs[i])
            else: x.inputs[i].default_value=v
        return x.outputs[0]
    sep=n.new('ShaderNodeSeparateColor'); l.new(no.outputs['Color'],sep.inputs[0]); h=ma('ADD',sx.outputs['Z'],.5)
    wob=ma('MULTIPLY',ma('SUBTRACT',sep.outputs[0],.5),ma('MULTIPLY',h,1.9)); wob2=ma('MULTIPLY',ma('SUBTRACT',sep.outputs[1],.5),ma('MULTIPLY',h,1.9))
    X=ma('ADD',sx.outputs['X'],wob); Y=ma('ADD',sx.outputs['Y'],wob2); rad=ma('SQRT',ma('ADD',ma('MULTIPLY',X,X),ma('MULTIPLY',Y,Y)))
    wid=ma('MULTIPLY',ma('POWER',ma('MAXIMUM',ma('SUBTRACT',1,h),0),.8),ma('MULTIPLY',ma('POWER',h,.30),.52))
    core=ma('MAXIMUM',ma('SUBTRACT',ma('SUBTRACT',wid,rad),ma('MULTIPLY',ma('MAXIMUM',ma('SUBTRACT',no.outputs[0],.50),0),1.1)),0); dens=ma('MULTIPLY',core,9)
    rp=n.new('ShaderNodeValToRGB'); e=rp.color_ramp.elements; e[0].position=0; e[0].color=(1,.030,.0,1); e[1].position=.85; e[1].color=(1,.27,.012,1); x=e.new(.35); x.color=(1,.095,.0,1); l.new(dens,rp.inputs[0])
    em=n.new('ShaderNodeEmission'); l.new(rp.outputs[0],em.inputs[0]); l.new(ma('MULTIPLY',ma('MINIMUM',dens,1.2),8),em.inputs[1]); ou=n.new('ShaderNodeOutputMaterial'); l.new(em.outputs[0],ou.inputs['Volume']); f.data.materials.append(fm)
    L=bpy.data.lights.new('fire','POINT'); L.energy=70; L.color=(1,.42,.12); L.shadow_soft_size=.08; lo=bpy.data.objects.new('fire',L); lo.location=top+d*.16; sc.collection.objects.link(lo)
    import random; random.seed(2); sp=bpy.data.materials.new('Spark'); sp.use_nodes=True; sp.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,.16,.01,1); sp.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=5
    for k in range(26):
        t=random.random(); bpy.ops.mesh.primitive_ico_sphere_add(radius=.0022+.002*random.random(),location=top+d*(.15+t*.65)+Vector((random.gauss(0,.03+.12*t),random.gauss(0,.03+.1*t),0))); bpy.context.object.data.materials.append(sp)
else:
    import bmesh
    b=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath='C:/FBExport/out/lee_enfield_mkiii.fbx'); g=next(o for o in set(bpy.data.objects)-b if o.type=='MESH' and not o.name.startswith('UCX')); up()
    mw=g.matrix_world.copy(); g.parent=None; g.data.transform(mw); g.matrix_world=Matrix()
    bm=bmesh.new(); bm.from_mesh(g.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in(0,1)],context='FACES'); bm.to_mesh(g.data); bm.free()
    TX={'Ammo':0,'Bayonet':3,'Magazine':6,'Mechanic':9,'Metal':12,'Strap':15,'Wood':18}
    for k,m0 in enumerate(list(g.data.materials)):
        nm=m0.name.split('.')[0]; gm=bpy.data.materials.new('Gun'+nm); gm.use_nodes=True; n=gm.node_tree.nodes; l=gm.node_tree.links; p=n['Principled BSDF']
        ims=[]
        for q in range(3):
            t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f'C:/FBExport/out/lee_enfield_mkiii_texture_{TX[nm]+q}.png'); t.image.colorspace_settings.name='sRGB' if q==0 else 'Non-Color'; ims.append(t)
        l.new(ims[0].outputs[0],p.inputs['Base Color']); sc_=n.new('ShaderNodeSeparateColor'); l.new(ims[1].outputs[0],sc_.inputs[0]); l.new(sc_.outputs[1],p.inputs['Roughness']); l.new(sc_.outputs[2],p.inputs['Metallic'])
        nn_=n.new('ShaderNodeNormalMap'); l.new(ims[2].outputs[0],nn_.inputs['Color']); l.new(nn_.outputs[0],p.inputs['Normal']); g.data.materials[k]=gm
    pr=palm; pl=(wp('middle_01_l')+wp('middle_02_l')+wp('middle_03_l'))/3; fw=(pl-pr).normalized(); sd=fw.cross(Vector((0,0,1))).normalized(); uu=sd.cross(fw); R1=Matrix((fw,sd,uu)).transposed()
    R0=Matrix((Vector((0,-1,0)),Vector((0,-1,0)).cross(Vector((0,0,1))),Vector((0,0,1)))).transposed(); R=R1@R0.transposed(); k=1.13/15.03
    g.matrix_world=Matrix.Translation(pr)@R.to_4x4()@Matrix.Scale(k,4)@Matrix.Translation(-Vector((0,4.55,-.15)))
bpy.ops.wm.save_as_mainfile(filepath=f'C:/FBExport/w/scene_{WHO}.blend')
c=wp('pelvis'); c.z=0
shot(WHO+'-full',c+Vector((-1.35,-3.3,1.35)),c+Vector((-.10,0,1.08)),46,800,1000); shot(WHO+'-near',c+Vector((-.75,-1.9,1.75)),c+Vector((-.14,-.1,1.50)),50,900,900)
