"""Contact sheets of the finished game mesh with its baked textures."""
import bpy,math
from mathutils import Vector
import sys
sys.path.insert(0,'C:/FBExport/w')
for who in(sys.argv[sys.argv.index('--')+1],):
    bpy.ops.wm.open_mainfile(filepath=f'C:/FBExport/w/ppl/{who}.blend'); sc=bpy.context.scene; rig=bpy.data.objects['FB_Man_Rig']; man=bpy.data.objects['SK_FB_'+who]
    for tr in rig.animation_data.nla_tracks: tr.mute=True
    m=bpy.data.materials['M_BG_Man']; m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; p=n['Principled BSDF']; T={}
    for k in('Color','Normal','ORM'): t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f'C:/FBExport/game/T_{who.lower()}_{k}.png'); t.image.colorspace_settings.name='sRGB' if k=='Color' else 'Non-Color'; T[k]=t
    s=n.new('ShaderNodeSeparateColor'); l.new(T['ORM'].outputs[0],s.inputs[0]); mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=.8; l.new(T['Color'].outputs[0],mx.inputs[6]); l.new(s.outputs[0],mx.inputs[7]); l.new(mx.outputs[2],p.inputs['Base Color']); l.new(s.outputs[1],p.inputs['Roughness']); l.new(s.outputs[2],p.inputs['Metallic']); nm=n.new('ShaderNodeNormalMap'); l.new(T['Normal'].outputs[0],nm.inputs['Color']); l.new(nm.outputs[0],p.inputs['Normal'])
    g=bpy.data.materials['M_BG_Glow']; g.use_nodes=True; g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.01,.01,.01,1); g.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.05
    sc.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices(); [setattr(d,'use',True) for d in pr.devices]; sc.cycles.device='GPU'; sc.cycles.samples=24; sc.cycles.use_denoising=True; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.56,.68,1); w.node_tree.nodes['Background'].inputs[1].default_value=.7
    L=bpy.data.lights.new('s','SUN'); L.energy=5; L.color=(1,.8,.55); o=bpy.data.objects.new('s',L); sc.collection.objects.link(o); o.rotation_euler=Vector((.75,.75,-.75)).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=40); gm=bpy.data.materials.new('G'); gm.use_nodes=True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.35,.24,.14,1); bpy.context.object.data.materials.append(gm)
    cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.lens=50; co.location=(-2.9,-5.1,1.6); co.rotation_euler=(Vector((0,0,1.0))-co.location).to_track_quat('-Z','Y').to_euler(); sc.render.resolution_x=300; sc.render.resolution_y=370; i=0
    S={'Firebird':(('Idle',(0,)),('Run',(0,4,8,12)),('Back',(5,)),('StrafeL',(6,)),('StrafeR',(6,)),('Crouch',(5,)),('Jump',(5,)),('Fall',(5,)),('Punch',(6,)),('Fire',(1,)),('Down',(44,)))}.get(who,(('Idle',(0,)),('Fwd',(0,4,9,13)),('Right',(8,)),('Windup',(20,)),('Throw',(6,)),('Cracked',(12,)),('Brace',(10,)),('Release',(22,)),('Fall',(40,)))+((('Slam',(20,)),('Impact',(6,))) if who=='Titan' else ()))
    for c,fs in S:
        a=bpy.data.actions[f'A_{who}_{c}']; rig.animation_data.action=a; rig.animation_data.action_slot=a.slots[0]
        for f in fs: sc.frame_set(f); sc.render.filepath=f'C:/FBExport/w/ppl/{who}{i:02d}.png'; bpy.ops.render.render(write_still=True); i+=1
print('FB_MOVIE ok')

