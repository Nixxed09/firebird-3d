"""The Rebuilder torch man: period clothes cut on Epic's template body and draped by cloth simulation."""
import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
W='C:/FBExport/w/'
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='C:/FBExport/out/SKM_Manny_Simple.fbx')
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE'); src=next(o for o in bpy.data.objects if o.type=='MESH')
C=bpy.context
def act(o):
    for x in C.selected_objects: x.select_set(False)
    C.view_layer.objects.active=o; o.select_set(True)
# body in world space, rest pose
body=src.copy(); body.data=src.data.copy(); C.collection.objects.link(body); body.parent=None
for m in list(body.modifiers): body.modifiers.remove(m)
body.data.transform(src.matrix_world); body.matrix_world=Matrix()
src.hide_render=src.hide_viewport=True; body.name='body'
B={b.name:rig.matrix_world@b.head_local for b in rig.data.bones}
gname={g.index:g.name for g in body.vertex_groups}
def main(v):
    return gname[max(v.groups,key=lambda g:g.weight).group] if v.groups else ''
part=[main(v) for v in body.data.vertices]
def region(test,name):
    """Copy of the body faces whose vertices pass test(co, bone)."""
    bm=bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
    kill=[v for v in bm.verts if not test(v.co,part[v.index])]; bmesh.ops.delete(bm,geom=kill,context='VERTS')
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0004)
    return new(bm,name)
def new(bm,name):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(name,me); C.collection.objects.link(o); return o
def mod(o,kind,**k):
    m=o.modifiers.new(kind,kind)
    for a,b in k.items(): setattr(m,a,b)
    return m
def bake(o):
    act(o); dg=C.evaluated_depsgraph_get(); dg.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me; return o
def puff(o,d,vox,smooth=6):
    """Close the shell, push it out by d, and give it an even skin."""
    mod(o,'SOLIDIFY',thickness=d*2,offset=0,use_rim=True); mod(o,'REMESH',mode='VOXEL',voxel_size=vox); mod(o,'SMOOTH',factor=.5,iterations=smooth); return bake(o)
def keep_outer(o):
    bm=bmesh.new(); bm.from_mesh(o.data); seen=set(); best=[]
    for v in bm.verts:
        if v in seen: continue
        st=[v]; isl=[]; seen.add(v)
        while st:
            a=st.pop(); isl.append(a)
            for e in a.link_edges:
                b=e.other_vert(a)
                if b not in seen: seen.add(b); st.append(b)
        if len(isl)>len(best): best=isl
    s=set(best); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in s],context='VERTS'); bm.to_mesh(o.data); bm.free(); return o
def cut(o,co,no):
    """Throw away what lies on the +no side of the plane."""
    bm=bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=co,plane_no=no,clear_outer=True); bm.to_mesh(o.data); bm.free(); return o
def tree(*obs):
    vs=[];fs=[]
    for o in obs:
        n=len(vs); vs+=[o.matrix_world@v.co for v in o.data.vertices]; fs+=[[i+n for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(vs,fs)
def grid(rows,closed,name):
    bm=bmesh.new(); R=[[bm.verts.new(p) for p in r] for r in rows]; n=len(rows[0])
    for a,b in zip(R,R[1:]):
        for i in range(n if closed else n-1): bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); return new(bm,name)
def wrinkle(o,amp,scale,stretch=(1,1,1),seed=0,octaves=3):
    me=o.data; ns=[v.normal.copy() for v in me.vertices]
    for v,nn in zip(me.vertices,ns):
        p=Vector((v.co.x*stretch[0],v.co.y*stretch[1],v.co.z*stretch[2]))*scale+Vector((seed,seed*2.3,0))
        v.co+=nn*amp*(1-abs(noise.noise(p))*2.2+.35*noise.noise(p*2.6))
def collide(o,thick=.004):
    m=o.modifiers.new('c','COLLISION'); o.collision.thickness_outer=thick; o.collision.cloth_friction=12; return o
def cloth(o,pin,frames,bend=2.,stiff=25,shrink=0,mass=.35,self_=True,quality=8,grav=1.):
    g=o.vertex_groups.new(name='pin')
    for i,w in pin.items(): g.add([i],w,'REPLACE')
    m=o.modifiers.new('cl','CLOTH'); s=m.settings; s.vertex_group_mass='pin'; s.quality=quality; s.mass=mass
    s.tension_stiffness=s.compression_stiffness=stiff; s.shear_stiffness=stiff*.5; s.bending_stiffness=bend; s.shrink_min=shrink; s.air_damping=2; s.pin_stiffness=1; s.effector_weights.gravity=grav
    k=m.collision_settings; k.distance_min=.004; k.collision_quality=4; k.use_self_collision=self_; k.self_distance_min=.004
    m.point_cache.frame_end=frames; sc=C.scene; sc.frame_start=1; sc.frame_end=frames
    for f in range(1,frames+1): sc.frame_set(f)
    bake(o); sc.frame_set(1); return o

# ---- skin-tight layers under everything
ARM=lambda n:n.startswith(('upperarm','lowerarm'))
HAND=lambda n:n.startswith(('hand','thumb','index','middle','ring','pinky'))
LEG=lambda n:n.startswith(('thigh','calf'))
FOOT=lambda n:n.startswith(('foot','ball'))
head=keep_outer(puff(region(lambda c,n:n.startswith(('head','neck')) and c.z>1.50,'head'),.006,.006,10))
gloves=puff(region(lambda c,n:HAND(n) or (n.startswith('lowerarm') and abs(c.x)>.40),'gloves'),.0035,.0038,4)
legs=keep_outer(puff(region(lambda c,n:(LEG(n) or n.startswith('pelvis') or n.startswith('spine_01')) and c.z>.16,'trousers'),.026,.011,5))
boots=puff(region(lambda c,n:FOOT(n) or (n.startswith('calf') and c.z<.44),'boots'),.015,.0065,9)
# ---- the coat body: torso and sleeves from the body itself, the skirt as a flared ring
top=keep_outer(puff(region(lambda c,n:(ARM(n) or n.startswith(('spine','clavicle','pelvis','neck_01'))) and c.z>.98,'coat'),.025,.013,12))
for s in(1,-1):
    h=B['hand_l' if s>0 else 'hand_r']; e=B['lowerarm_l' if s>0 else 'lowerarm_r']; d=(h-e).normalized(); cut(top,h-d*.035,d)
cut(top,Vector((0,0,1.015)),Vector((0,0,-1))); cut(top,Vector((0,.02,1.535)),Vector((0,-.25,1)))
T=tree(body)
def hit(c,ang,default=.2):
    d=Vector((math.sin(ang),-math.cos(ang),0)); r=T.ray_cast(c+d*.6,-d); return (r[0]-c).length if r[0] else default
N=150; rows=[]; trunk0=tree(region(lambda c,n:n.startswith(('spine','pelvis','thigh')) and c.z>.9,'t0')); bpy.data.objects['t0'].hide_render=True
waist=[]
for i in range(N+1):
    a=-.30+(2*math.pi+.60)*i/N; d=Vector((math.sin(a),-math.cos(a),0)); q=trunk0.ray_cast(Vector((0,-.015,1.035))+d*.5,-d); waist.append(((q[0]-Vector((0,-.015,1.035))).length if q[0] else .16)+.024)
waist=[sum(waist[max(0,i-5):i+6])/len(waist[max(0,i-5):i+6]) for i in range(N+1)]
for k in range(40):
    t=k/39; row=[]
    for i in range(N+1):
        gap=-.30+.50*t**1.3; a=gap+(2*math.pi-2*gap)*i/N
        z=1.03-t*(.66+.060*noise.noise(Vector((math.sin(a)*4,math.cos(a)*4,1)))+.035*noise.noise(Vector((math.sin(a)*13,math.cos(a)*17,3))))
        base=waist[i]+.016*min(1,t*3); r=base+.285*t**.9+.014*(1-i/N)
        r+=(.004+.034*t)*math.sin(a*8+1.3*math.sin(a*2))      # extra cloth that the drape turns into folds
        row.append(Vector((math.sin(a)*r,-math.cos(a)*r-.015,z+.012*math.sin(a*3)*t)))
    rows.append(row)
skirt=grid(rows,False,'skirt')
for o in(body,): collide(o)
cloth(skirt,{i:1. for i in range(2*(N+1))},46,bend=1.2,stiff=18,mass=.5)
# sleeves and chest crumple a little
pins={v.index:1. for v in top.data.vertices if v.co.z>1.46 or abs(v.co.x)<.21 and v.co.z<1.06 or v.co.z>1.20 and .13<abs(v.co.x)<.30}
wrinkle(top,.005,7,(1,1,1.3),3,2)
cloth(top,pins,34,bend=4,stiff=30,shrink=-.05,mass=.35,self_=False,grav=0)
mod(top,'SMOOTH',factor=.5,iterations=3); bake(top)
nn=[v.normal.copy() for v in top.data.vertices]
for v,nv in zip(top.data.vertices,nn):
    c=v.co; k='l' if c.x>0 else 'r'; A,E,H_=B['upperarm_'+k],B['lowerarm_'+k],B['hand_'+k]
    if abs(c.x)>.215 and c.z<1.45:
        low=(c-E).dot(H_-E)>0; P0,P1=(E,H_) if low else (A,E); ax=(P1-P0).normalized(); al=(c-P0).dot(ax); L=(P1-P0).length
        s0=al+(L*0 if low else -L); u=ax.orthogonal().normalized(); w=ax.cross(u); an=math.atan2((c-P0).dot(w),(c-P0).dot(u))
        near=math.exp(-(s0/.10)**2)+.75*math.exp(-((s0-.215)/.075)**2)+.22
        q=s0*30+.55*math.sin(an+(1 if c.x>0 else 2.2))+.25*math.sin(2*an+s0*9); r=noise.noise(Vector((q,math.sin(an)*.55,math.cos(an)*.55+(7 if c.x>0 else 0))))
        v.co=c+nv*(.016*near*(max(0,1-abs(r)*3.4)-.38))
    else:
        an=math.atan2(c.x,-c.y); t=math.exp(-((c.z-1.06)/.10)**2)+.25
        r=noise.noise(Vector((an*5.2+.6*math.sin(c.z*11),c.z*4.5,5))); v.co=c+nv*(.013*t*(max(0,1-abs(r)*3.2)-.35))
mod(top,'SUBSURF',levels=1); mod(top,'SMOOTH',factor=.4,iterations=2); bake(top)
# ---- shoulder cape
rows=[]; N2=132; c0=Vector((0,.012,0)); NC=22
for k in range(NC):
    t=k/(NC-1); row=[]
    for i in range(N2):
        a=2*math.pi*i/N2; side=abs(math.sin(a))
        rag=1+.16*noise.noise(Vector((math.sin(a)*4,math.cos(a)*4,2)))+.10*noise.noise(Vector((math.sin(a)*15,math.cos(a)*15,2)))
        rx=.088+.262*min(1,t*1.2); ry=.088+.130*min(1,t*1.3); z=1.552-.050*t-.275*(.92+.08*side)*rag*max(0,t-.27)**1.1*1.4
        f=1+.045*t*math.sin(a*8+.6)
        row.append(c0+Vector((math.sin(a)*rx*f,-math.cos(a)*ry*f,z)))
    rows.append(row)
cape=grid(rows,True,'cape'); collide(top,.005)
cloth(cape,{i:1. for i in range(N2*2)},50,bend=1.5,stiff=20,mass=.5)
# ---- hood: a loose shell round the head, open at the face, with a soft peak
NH=64; NU=34; rows=[]
for k in range(NU):
    u=k/(NU-1); f=min(1,u/.42); w=max(0,(u-.42)/.58)*math.pi/2; row=[]
    for i in range(NH+1):
        v=2*i/NH-1; a=abs(v); sg=1 if v>0 else -1                     # -1 left hem .. 0 crown .. +1 right hem
        if a<.5: an=a/.5*math.pi/2; X=.128*max(0,math.sin(an))**.9; Z=1.708+.142*math.cos(an)
        else: q=(a-.5)/.5; X=.128-.040*math.sin(q*math.pi*.5)+.055*max(0,q-.62)/.38*(.4+.6*f); Z=1.708-.190*q
        up=max(0,(Z-1.708)/.142); Z2=1.708+(Z-1.708)*(max(0,math.cos(w))**.55 if Z>1.708 else 1)
        yf=-.150-.018*up+.040*(1-up)+(.030 if a>.85 else 0)            # the brow reaches past the goggles
        y=yf+(.015-yf)*f+.150*math.sin(w)*(1 if Z>1.6 else 1-.12*(1.6-Z)/.08)
        if a>.75 and w>0: y+=.03*(a-.75)/.25
        row.append(Vector((sg*X*max(math.cos(w),.0),y,Z2+.016*up*math.sin(min(1,u/.42)*math.pi))))
    rows.append(row)
hood=grid(rows,False,'hood'); collide(head,.008); collide(cape,.004)
bm=bmesh.new(); bm.from_mesh(hood.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0006); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(hood.data); bm.free()
wrinkle(hood,.004,8,(1,1,.8),8)
pin={}
for v in hood.data.vertices:
    if v.co.z<1.535: pin[v.index]=1.
    elif v.co.y<-.085: pin[v.index]=.85
    elif v.co.z>1.82: pin[v.index]=.5
cloth(hood,pin,26,bend=3,stiff=22,mass=.35,shrink=-.03)
# ---- face wrap
H=tree(head); rows=[]; NW=110
def hr(tr,c,d,default=.1):
    r=tr.ray_cast(c+d*.5,-d); return (r[0]-c).length if r[0] else default
NK=60; NW=150
for k in range(NK):
    t=k/(NK-1); z=1.700-t*.165; row=[]
    for i in range(NW):
        a=2*math.pi*i/NW; d=Vector((math.sin(a),-math.cos(a),0)); fr=max(0,math.cos(a)); c=Vector((0,-.004,z-.006*fr))
        r=hr(H,c,d)+.008+.010*t
        r+=.020*fr**14*math.exp(-((z-1.678)/.018)**2)
        # cloth wound round and round: overlapping turns that slope across the face
        q=(z+.022*math.cos(a+.7)+.010*math.sin(a*2)+.004*noise.noise(Vector((math.sin(a)*2,math.cos(a)*2,z*9))))/.031
        r+=.0075*(q%1)**1.5*(.6+.4*fr)*min(1,(1.700-z)/.02+.15)+.0035*noise.noise(Vector((math.sin(a)*5,math.cos(a)*5,z*45)))
        row.append(c+d*r)
    rows.append(row)
wrap=grid(rows,True,'wrap')
# ---- gauntlet cuffs
cuffs=[]
for s in('l','r'):
    h=B['hand_'+s]; e=B['lowerarm_'+s]; ax=(h-e).normalized(); u=ax.orthogonal().normalized(); v=ax.cross(u); TT=tree(top); rows=[]
    for k in range(12):
        t=k/11; c=h-ax*(-.012+.115*t); row=[]
        for i in range(48):
            a=2*math.pi*i/48; r=.036+.024*t**.8+.0022*math.sin(a*5+k*.7)+(.003 if k in(0,1,10,11) else 0); row.append(c+(u*math.cos(a)+v*math.sin(a))*r)
        rows.append(row)
    cuffs.append(grid(rows,True,'cuff_'+s))
# ---- belts follow the coat
def some(o,test):
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not test(v.co)],context='VERTS'); q=new(bm,'tmp'); q.hide_render=True; return q
trunk=some(top,lambda c:abs(c.x)<.205 or c.z>1.40)
OUT_=tree(trunk,skirt,cape); WAIST=tree(trunk,some(skirt,lambda c:c.z>.95))
def band(center,normal,width,lift,name,n=150,tr=None,thick=.004,squash=None):
    """A strap: where a plane cuts the clothes, pulled tight (convex) and given a width."""
    tr=tr or OUT_; nn=normal.normalized(); u=nn.orthogonal().normalized(); v=nn.cross(u); pts=[]
    for i in range(n):
        a=2*math.pi*i/n; d=u*math.cos(a)+v*math.sin(a); r=max(hr(tr,center+nn*o,d,.15) for o in(-width*.4,0,width*.4)); pts.append((d,r))
    for _ in range(3): pts=[(d,max(r,(pts[i-1][1]+pts[(i+1)%n][1])/2*.995)) for i,(d,r) in enumerate(pts)]
    rows=[[center+d*(r+lift+e)+nn*o for d,r in pts] for o,e in((-width/2,-.004),(-width/2,0),(-width*.42,thick),(width*.42,thick),(width/2,0),(width/2,-.004))]
    o=grid(rows,True,name); return o,pts,center,nn
belt,bp,bc,bn=band(Vector((0,-.012,1.045)),Vector((0,.06,1)),.066,.002,'belt',tr=WAIST)
bald,qp,qc,qn=band(Vector((.0,0,1.265)),Vector((.62,.05,.78)),.046,.006,'baldric')
bald2,cp,cc,cn=band(Vector((.0,0,1.20)),Vector((-.10,.05,1)),.030,.004,'chest',tr=tree(trunk))
A_=tree(belt,bald,bald2,trunk)
def box(name,size,loc,rot=None,bev=.004):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,0)); o=C.object; o.name=name; o.data.transform(Matrix.Diagonal((*size,1))); mod(o,'BEVEL',width=bev,segments=3); bake(o)
    o.matrix_world=Matrix.Translation(loc)@(rot or Matrix()); act(o); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); return o
def buckle(p,n,up,w,h,name):
    """A brass frame with a prong, lying on the surface."""
    n=n.normalized(); x=up.cross(n).normalized(); y=n.cross(x); M=Matrix((x,y,n)).transposed().to_4x4(); r=.0042; obs=[]
    for a,b in(((-w/2,-h/2),(w/2,-h/2)),((w/2,-h/2),(w/2,h/2)),((w/2,h/2),(-w/2,h/2)),((-w/2,h/2),(-w/2,-h/2)),((-w/2,0),(w/2,0))):
        a=Vector((*a,0)); b=Vector((*b,0)); L=(b-a).length+r*1.6; d=(b-a).normalized(); ang=math.atan2(d.y,d.x)
        obs.append(box(name,(L,r*2,r*2),Vector(p)+M.to_3x3()@((a+b)/2)+n*.006,M@Matrix.Rotation(ang,4,'Z'),.0016))
    act(obs[0]); [o.select_set(True) for o in obs]; bpy.ops.object.join(); return C.object
def front(x,z):
    r=A_.ray_cast(Vector((x,-.8,z)),Vector((0,1,0))); return r[0],r[1]
brass=[]
p,n=front(0,1.047); brass.append(buckle(p,n,Vector((0,0,1)),.078,.082,'buckle'))
up=qn
for z in(1.30,1.17):
    # on the baldric at the front
    best=min((front(x/200,z) for x in range(-36,37)),key=lambda q:abs((q[0]-qc).dot(qn)) if q[0] else 9); brass.append(buckle(best[0],best[1],qn,.046,.052,'buckle'))
p,n=front(-.05,1.205); brass.append(buckle(p,n,Vector((0,0,1)),.040,.042,'buckle'))
# ---- satchel on the right hip
S=tree(skirt,belt,top); d=Vector((-.94,-.34,0)).normalized(); r=S.ray_cast(Vector((0,0,.93))+d*.8,-d); q=r[0]+d*.048
rotz=Matrix((Vector((-d.y,d.x,0)),d,Vector((0,0,1)))).transposed().to_4x4()
if rotz.determinant()<0: rotz=Matrix((Vector((d.y,-d.x,0)),d,Vector((0,0,1)))).transposed().to_4x4()
bag=box('satchel',(.215,.078,.165),q,rotz,.018); flap=box('flap',(.224,.012,.115),q+d*.044+Vector((0,0,.030)),rotz,.005); lid=box('flap',(.224,.092,.012),q+Vector((0,0,.086)),rotz,.005)
for o in(bag,flap): mod(o,'SUBSURF',levels=2); bake(o); wrinkle(o,.0025,14,seed=2)
for k in(-1,1):
    x=Vector((-d.y,d.x,0))*.055*k; st=box('bagstrap',(.020,.006,.145),q+d*.052+x+Vector((0,0,.012)),rotz,.002); st['leather2']=1
    brass.append(buckle(q+d*.053+x+Vector((0,0,-.028)),d,Vector((0,0,1)),.030,.028,'buckle'))
# ---- trimmings: stitched strap edges, rivets, a pouch and the oil flask
def trim(pts,center,nn,width,out,name,rivet=0,n=3):
    """Stitches down both edges of a strap, and brass rivets along it."""
    P=[center+d*(r+out) for d,r in pts]; m=len(P); bm=bmesh.new(); acc=0; run=0; spots=[]
    for i in range(m):
        a,b=P[i],P[(i+1)%m]; L=(b-a).length; x=(b-a)/L; d=pts[i][0]; pos=-acc
        while pos+.0125<=L+.0125 and pos<L:
            if pos>=0:
                for e in(-1,1):
                    c=a+x*pos+nn*(e*width*.37); t=.0034; w=.0011; h=d*.0014
                    top=[bm.verts.new(c+x*(u*t*.6)+nn*(v*w*.6)+h) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))]; bot=[bm.verts.new(c+x*(u*t)+nn*(v*w)-h) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))]
                    bm.faces.new(top)
                    for q in range(4): bm.faces.new((bot[q],bot[(q+1)%4],top[(q+1)%4],top[q]))
            pos+=.0125
        acc=L-(pos-.0125) if pos>L else 0; acc=.0125-(pos-L) if pos>L else 0
        run+=L
        if rivet and run>rivet: run=0; spots.append((a,d))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); new(bm,name+'stitch')
    for a,d in spots:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.0052,segments=12,ring_count=6); o=C.object; o.name=name+'rivet'; o.matrix_world=Matrix.Translation(a+d*.0005)@d.to_track_quat('Z','Y').to_matrix().to_4x4()@Matrix.Diagonal((1,1,.6,1)); act(o); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
trim(bp,bc,bn,.066,.0065,'belt',.058); trim(qp,qc,qn,.046,.0105,'bal',.085); trim(cp,cc,cn,.030,.0085,'bal',0)
def hipspot(x,y,z,out):
    d=Vector((x,y,0)).normalized(); r=S.ray_cast(Vector((0,0,z))+d*.8,-d); u=Vector((-d.y,d.x,0)); return r[0]+d*out,d,u,Matrix((u,d,Vector((0,0,1)))).transposed().to_4x4()
q,d,u,R=hipspot(.80,-.60,.985,.030)
if R.determinant()<0: R=Matrix((-u,d,Vector((0,0,1)))).transposed().to_4x4()
p1=box('pouch',(.105,.052,.105),q,R,.012); p2=box('pouch',(.110,.058,.055),q+Vector((0,0,.030))+d*.002,R,.007)
for o in(p1,p2): mod(o,'SUBSURF',levels=2); bake(o); wrinkle(o,.002,20,seed=3)
brass.append(buckle(q+d*.034+Vector((0,0,-.004)),d,Vector((0,0,1)),.024,.026,'buckle'))
q,d,u,R=hipspot(.62,.78,.955,.050)
def lathe(prof,name,seg=36):
    rows=[[q+u*(math.cos(6.28318*i/seg)*r)+d*(math.sin(6.28318*i/seg)*r*.72)+Vector((0,0,z)) for i in range(seg)] for r,z in prof]; return grid(rows,True,name)
lathe([(.002,-.085),(.044,-.085),(.050,-.080),(.051,-.070),(.0485,-.066),(.0485,.040),(.051,.045),(.050,.054),(.036,.070),(.020,.078),(.016,.084),(.016,.100),(.021,.101),(.021,.118),(.017,.122),(.002,.122)],'flask')
for z in(-.040,.020): lathe([(.0492,z-.009),(.0515,z-.008),(.0515,z+.008),(.0492,z+.009)],'flaskstrap')
# ---- goggles
rims=[];glass=[];cups=[]
for s in(1,-1):
    c=Vector((.0395*s,0,1.7115)); r=H.ray_cast(Vector((c.x,-.6,c.z)),Vector((0,1,0))); y=r[0].y if r[0] else -.11
    nrm=Vector((.20*s,-1,.02)).normalized(); M=nrm.to_track_quat('Z','Y').to_matrix().to_4x4(); cc=Vector((c.x,y-.010,c.z))
    for R,rr,off,lst,nm in((.0325,.0056,.013,rims,'rim'),(.0345,.0044,.004,rims,'rim')):
        bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=rr,major_segments=40,minor_segments=12); o=C.object; o.name=nm; o.matrix_world=Matrix.Translation(cc+nrm*off)@M; lst.append(o)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.0315,segments=32,ring_count=16); o=C.object; o.name='glass'; o.matrix_world=Matrix.Translation(cc+nrm*.0055)@M@Matrix.Diagonal((1,1,.34,1)); glass.append(o)
    bpy.ops.mesh.primitive_cylinder_add(radius=.0365,depth=.032,vertices=36); o=C.object; o.name='cup'; o.matrix_world=Matrix.Translation(cc-nrm*.010)@M; mod(o,'BEVEL',width=.004,segments=2); cups.append(o)
for o in rims+glass+cups: act(o); bake(o); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
brg=box('bridge',(.020,.010,.009),Vector((0,glass[0].data.vertices[0].co.y if False else min(v.co.y for v in rims[0].data.vertices)+.012,1.7135)),None,.003); rims.append(brg)
gstrap,_,_,_=band(Vector((0,.0,1.715)),Vector((0,0,1)),.024,.002,'gstrap',tr=H)
# ---- boots: soles and straps
soles=[]
for s in(1,-1):
    from mathutils.geometry import convex_hull_2d
    bm=bmesh.new(); pts=[v.co.to_2d() for v in boots.data.vertices if v.co.x*s>0 and v.co.z<.035]; hull=[pts[i] for i in convex_hull_2d(pts)]; c=sum(hull,Vector((0,0)))/len(hull); n=64; ring=[]
    L=[(hull[i]-hull[i-1]).length for i in range(len(hull))]; per=sum(L)
    for q in range(n):
        d0=per*q/n; i=0
        while d0>L[i]: d0-=L[i]; i+=1
        p=hull[i-1].lerp(hull[i],d0/L[i]); p=c+(p-c)*1.03; ring.append(Vector((p.x,p.y,0)))
    ring=[(ring[i-1]+ring[i]*2+ring[(i+1)%n])/4 for i in range(n)]; a=[bm.verts.new((p.x,p.y,-.012)) for p in ring]; b=[bm.verts.new((p.x,p.y,.016)) for p in ring]; bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(n): bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); o=new(bm,'sole'); mod(o,'BEVEL',width=.004,segments=2); soles.append(bake(o))
    BT=tree(some(boots,lambda c:c.x*s>0)); k='l' if s>0 else 'r'
    for z in(.30,.17):
        c=B['calf_'+k].lerp(B['foot_'+k],(B['calf_'+k].z-z)/(B['calf_'+k].z-B['foot_'+k].z)); o,_,_,_=band(c,Vector((0,0,1)),.024,.002,'bootstrap',n=60,tr=BT)
        r=tree(o).ray_cast(c+Vector((s*.6,-.15,0)),Vector((-s*.6,.15,0)).normalized()); 
        if r[0]: brass.append(buckle(r[0],r[1],Vector((0,0,1)),.026,.030,'buckle'))
def stitch(o,nc,row,closed):
    P=[v.co.copy() for v in o.data.vertices]; NL=[v.normal.copy() for v in o.data.vertices]; bm=bmesh.new(); L=[row*nc+i for i in range(nc)]; acc=0
    for a,b in zip(L,L[1:]):
        if b>=len(P): break
        d=P[b]-P[a]; acc+=d.length
        if acc<.016 or d.length<1e-5: continue
        acc=0; m=(P[a]+P[b])/2; x=d.normalized(); n=NL[a]; y=n.cross(x)
        for side in(1,-1):
            q=[bm.verts.new(m+x*(u*.0042)+y*(w*.0013)+n*side*.0042) for u,w in((-1,-1),(1,-1),(1,1),(-1,1))]; bm.faces.new(q if side>0 else q[::-1])
    return new(bm,'stitch')
stitch(skirt,N+1,36,False); stitch(cape,N2,NC-2,True)
wrinkle(boots,.0035,17,(1,1,1.6),5); wrinkle(legs,.012,8,(1,1,1.7),6); wrinkle(gloves,.0009,60,seed=1)
bpy.ops.wm.save_as_mainfile(filepath=W+'torchman_raw.blend')
for o in bpy.data.objects:
    if o.type=='MESH' and o.name!='body' and not o.hide_render:
        k=sum(1 for v in o.data.vertices if .19<abs(v.co.x)<.26 and 1.02<v.co.z<1.2)
        if k: print('FB_NEAR',o.name,k)
print('FB_RAW',{o.name:len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH' and not o.hide_render})
