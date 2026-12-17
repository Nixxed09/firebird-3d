import bpy,math
from mathutils import Vector
for w,(frm,to,lens) in {'torch':((-1.5,-4.4,1.25),(-.10,-.3,1.30),46),'rifle':((-1.9,-3.5,1.35),(-.02,-.05,.93),50)}.items():
    bpy.ops.wm.open_mainfile(filepath=f'C:/FBExport/w/scene_{w}.blend'); sc=bpy.context.scene; sc.frame_set(70)
    for m in bpy.data.materials:
        if m.name.startswith('Ground'):
            m=m.copy(); r=next(n for n in m.node_tree.nodes if n.type=='VALTORGB').color_ramp.elements; r[0].color=(.055,.032,.018,1); r[1].color=(.12,.070,.038,1)
            wall=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Plane') and abs(o.rotation_euler.x)>1][0]; wall.data.materials[0]=m; wall.location.y=4; break
    c=sc.camera; c.location=frm; c.rotation_euler=(Vector(to)-Vector(frm)).to_track_quat('-Z','Y').to_euler(); c.data.lens=lens
    import os; sc.cycles.samples=48 if os.environ.get('FB_CPU') else 200; sc.render.resolution_x=900; sc.render.resolution_y=1200; sc.render.filepath=f'C:/FBExport/w/hero-{w}.png'; bpy.ops.render.render(write_still=True)
