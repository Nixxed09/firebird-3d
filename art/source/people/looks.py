"""Four more people for the golden town, dressed from the torch man's wardrobe. Pictures only (rest pose)."""
import bpy,bmesh,math,sys,random,os
from mathutils import Vector,Matrix,noise
from mathutils.bvhtree import BVHTree
WHO=sys.argv[sys.argv.index('--')+1]
sys.argv=['x','--','torchman_rig.blend','look-'+WHO]
exec(open('C:/FBExport/w/render.py').read().split("if __name__")[0])
random.seed(7); C=bpy.context; O=bpy.data.objects
rig=next(o for o in O if o.type=='ARMATURE'); B={b.name:rig.matrix_world@b.head_local for b in rig.data.bones}
def kind(*ks): return [o for o in O if o.type=='MESH' and o.name.split('.')[0].split('_')[0] in ks]
def wear(m,*ks):
    for o in kind(*ks): o.data.materials.clear(); o.data.materials.append(m)
def hide(*ks):
    for o in kind(*ks): o.hide_render=True
def obj(bm,name,m,smooth=True):
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=O.new(name,me); sc.collection.objects.link(o); me.materials.append(m)
    for p in me.polygons: p.use_smooth=smooth
    return o
def rows(R,name,m,closed=True):
    bm=bmesh.new(); V=[[bm.verts.new(p) for p in r] for r in R]; n=len(R[0])
    for a,b in zip(V,V[1:]):
        for i in range(n if closed else n-1): bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
    return obj(bm,name,m)
def lathe(prof,at,name,m,M=None,sq=(1,1),seg=56):
    M=M or Matrix.Identity(3); return rows([[Vector(at)+M@Vector((math.cos(6.28319*i/seg)*r*sq[0],math.sin(6.28319*i/seg)*r*sq[1],z)) for i in range(seg)] for r,z in prof],name,m)
def ball(at,r,m,sc_=(1,1,1),name='stud'):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,segments=14,ring_count=8,location=at); o=C.object; o.name=name; o.scale=sc_; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def thick(o,t,lv=1,off=1,bev=0):
    m=o.modifiers.new('t','SOLIDIFY'); m.thickness=t; m.offset=off
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=2
    if lv: s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=lv
    return o
def bvh(*ks):
    vs=[];fs=[]
    for o in kind(*ks):
        n=len(vs); vs+=[v.co.copy() for v in o.data.vertices]; fs+=[[i+n for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(vs,fs)
def feather(at,down,out,L,W,m,curl=.18,name='feather'):
    """A vane with a raised quill, split at the edge, curling off the body."""
    d=down.normalized(); n=(out-d*out.dot(d)).normalized(); x=d.cross(n); R=[]; NS=9
    split={random.randrange(3,7):random.uniform(.55,.8) for _ in range(2)}
    for k in range(NS):
        t=k/(NS-1); w=W*(math.sin(math.pi*min(1,.16+t*.84)**.72)**.75)*(1 if k<NS-1 else .05); c=Vector(at)+d*L*t+n*(L*curl*t*t+.004)
        R.append([c+x*w*u*(split.get(k,1) if abs(u)==1 else 1)-d*abs(u)*w*.55+n*(.16*w*(1-abs(u)) if abs(u)<.2 else -.10*w*abs(u)) for u in(-1,-.55,-.08,.08,.55,1)])
    return rows(R,name,m,False)

iron=mat('Iron',(.018,.018,.020),(.060,.058,.056),.46,1,scale=9,bump=.30,fine=170); rust=mat('RustIron',(.040,.020,.012),(.110,.056,.030),.62,1,scale=6,bump=.35,fine=150)
gold=mat('Gold',(.30,.15,.04),(.78,.46,.14),.30,1,bump=.05)
H=Vector((0,-.004,1.70))
for o in kind('trousers'):                            # slimmer under the skirt, so nothing shows through it
    for v in o.data.vertices:
        k='l' if v.co.x>0 else 'r'; A,E=B['thigh_'+k],B['calf_'+k]; t=max(0,min(1,(A.z-v.co.z)/(A.z-E.z))); c=A.lerp(E,t); w=max(0,min(1,(v.co.z-.40)/.12)); v.co.x+=(c.x-v.co.x)*.17*w; v.co.y+=(c.y-v.co.y)*.17*w
if WHO!='x':
    for o in kind('buckle'):                          # the satchel's buckles go with the satchel
        c=sum((v.co for v in o.data.vertices),Vector())/len(o.data.vertices)
        if (c.x<-.20 or (WHO=='risen' and abs(c.x)>.12)) and .8<c.z<1.02: o.hide_render=True

if WHO=='firebird':                                  # the hero: an oxblood flying coat and a mantle of copper-red feathers
    ox=mat('Ox',(.060,.007,.005),(.16,.022,.012),.44,edge=(.36,.11,.05),dust=.35); ox2=mat('Ox2',(.050,.006,.005),(.135,.018,.011),.46,edge=(.33,.10,.05),dust=.5,soft=.3)
    wear(ox,'coat'); wear(ox2,'skirt'); wear(mat('Scarf',(.16,.055,.012),(.36,.15,.035),.9,weave=True,fine=420,bump=.5),'wrap'); wear(ox,'hood'); hide('satchel','flap','bagstrap','cape')
    for o in kind('stitch'):
        if sum(v.co.z for v in o.data.vertices)/len(o.data.vertices)>1.1: o.hide_render=True
    F=[mat('F%d'%i,a,b,.50,bump=.2,fine=300,edge=e,scratch=0) for i,(a,b,e) in enumerate((((.085,.008,.004),(.21,.026,.010),(.42,.12,.04)),((.16,.026,.006),(.34,.075,.014),(.60,.24,.06)),((.030,.006,.005),(.085,.012,.008),(.22,.06,.03))))]
    T=bvh('coat','hood')
    for k in range(7):                                # longest underneath, so lay from the hem up
        t=k/6; z=1.385+.115*t; N=int(46-12*t)
        for i in range(N):
            a=6.28319*(i+.5*(k%2))/N+random.uniform(-.04,.04); d=Vector((math.sin(a),-math.cos(a),0)); side=abs(math.sin(a)); zz=z+.035*side*(1-t*.4)
            h=T.ray_cast(Vector((0,.01,zz))+d*.9,-d)
            if not h[0] or (abs(h[0].x)>.31): continue
            n=h[1]; dn=(Vector((0,0,-1))-n*(-n.z)); dn=(dn+Vector((random.uniform(-.12,.12),random.uniform(-.1,.1),0))).normalized()
            L=(.175-.085*t)*random.uniform(.9,1.1)*(1.9 if math.cos(a)<-.3 else 1+.35*side); feather(h[0]+n*(.008+.0035*k),dn,n,L,.019-.004*t,random.choice((F[0],F[0],F[1],F[2]) if k%3 else (F[1],F[0],F[2],gold)),.10+.10*random.random())
    lathe([(.098,-.020),(.112,-.014),(.114,.012),(.098,.018)],(0,.012,1.512),'collar',gold,sq=(1,.95))
    for s in range(-3,4):
        for q in range(2): L=.31-.035*abs(s)-.07*q; feather(Vector((s*.019,-.112+.014*abs(s)+q*.035,1.846-.0045*s*s)),Vector((s*.10,1,.34-.16*q-.05*abs(s))),Vector((0,-.35,1)),L,.0135,(gold if s%2 else F[0]) if not q else (F[1] if s%2 else F[2]),.30)
    HT=bvh('head','wrap'); R=[]                        # a brass hawk's mask from the brow to under the chin
    for k in range(30):
        t=k/29; z=1.752-.155*t; row=[]
        for i in range(49):
            u=i/24-1; a=u*1.28; d=Vector((math.sin(a),-math.cos(a),0)); c=Vector((0,-.004,z)); h=HT.ray_cast(c+d*.5,-d); q=((h[0]-c).length if h[0] else .09)+.012
            rise=math.sin(min(1,max(0,(t-.06)/.50))*math.pi/2)*(1 if t<.62 else max(0,1-((t-.62)/.38))**.7); q+=.004*rise
            p=c+d*q; row.append(p)
        R.append(row)
    hm=rows(R,'mask',gold,False); bm=bmesh.new(); bm.from_mesh(hm.data)     # openings for the eyes, and cheeks cut back to a point
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if (abs(abs(v.co.x)-.0395)/.034)**2+((v.co.z-1.7115)/.032)**2<1 or (v.co.z<1.67 and abs(v.co.x)>.085-(1.67-v.co.z)*.75)],context='VERTS'); bm.to_mesh(hm.data); bm.free(); thick(hm,.004,1)
    def beak(y0,z0,reach,drop,w0,h0,nm,flip=1):       # a hawk's bill: ridged on top, hooked at the point
        R=[]
        for k in range(22):
            t=k/21; y=y0-reach*math.sin(t*1.45)/math.sin(1.45); z=z0+.006*math.sin(t*3)-drop*t**2.6; a=math.atan2(drop*2.6*t**1.6,reach*1.2); w=w0*(1-t)**.80+.0012; h=h0*(1-t)**.72+.0016; n=Vector((0,-math.sin(a),math.cos(a)))*flip; c=Vector((0,y,z))
            R.append([c+Vector((x*w,0,0))+n*v*h for x,v in((-1,-.25),(-.86,.18),(-.50,.62),(-.14,.95),(0,1.06),(.14,.95),(.50,.62),(.86,.18),(1,-.25),(.5,-.34),(0,-.38),(-.5,-.34))])
        return rows(R,nm,gold)
    beak(-.100,1.684,.150,.068,.030,.032,'beak'); beak(-.096,1.652,.090,.030,.022,.016,'jaw',-1)
    for s in(-1,1):                                    # nostrils, and rivets round the mask
        ball((s*.0165,-.142,1.704),.0042,dark,(1,1.8,.8),'nostril')
        for q in range(6): h=bvh('mask').ray_cast(Vector((s*(.020+.012*q),-.6,1.742+.004*math.sin(q))),Vector((0,1,0))); h[0] and ball(h[0],.0034,brassm)
    for o in kind('wrap'):
        bm=bmesh.new(); bm.from_mesh(o.data)
        for v in bm.verts: v.co.x*=.97; v.co.y=v.co.y*.97
        bm.to_mesh(o.data); bm.free()
    for s in('l','r'):                                # ember gauntlets
        h=B['hand_'+s]; e=B['lowerarm_'+s]; ax=(h-e).normalized(); M=ax.to_track_quat('Z','Y').to_matrix(); lathe([(.060,-.175),(.084,-.180),(.086,-.170),(.070,-.08),(.056,-.010),(.050,-.004)],h,'gaunt',gold,M)
        for q in(-.12,-.075,-.03): lathe([(.058-.17*q-.004,q-.007),(.066-.17*q,q),(.058-.17*q-.004,q+.007)],h,'ring',F[1] if q==-.075 else brassm,M)
elif WHO=='officer':                                 # rings the bell that steadies a crew: greatcoat, brass brigade helmet
    nv=mat('Navy',(.010,.011,.017),(.026,.028,.040),.66,edge=(.11,.10,.10),dust=.6,weave=False); wear(nv,'coat','cape'); n2=mat('Navy2',(.010,.011,.017),(.026,.028,.040),.70,edge=(.11,.10,.10),dust=.7,soft=.3); wear(n2,'skirt'); hide('hood','satchel','flap','bagstrap'); wear(mat('RedScarf',(.085,.010,.008),(.17,.024,.016),.9,weave=True,fine=420,bump=.5),'wrap')
    at=Vector((0,.006,1.765)); prof=[(.158,-.030),(.172,-.036),(.176,-.031),(.150,-.012),(.128,.000)]+[(.128*max(0,math.cos(a/12*1.5708))**.8+.001,.118*math.sin(a/12*1.5708)) for a in range(1,13)]
    lathe(prof,at,'helm',brassm,sq=(.86,1.12)); R=[]
    for k in range(26):                               # the comb
        a=-.35+k/25*2.95; c=at+Vector((0,-math.cos(a)*.145,math.sin(a)*.120)); n=Vector((0,-math.cos(a),math.sin(a))); hgt=.012+.040*math.sin(max(0,min(1,k/25))*math.pi); R.append([c+Vector((-.010,0,0)),c+n*hgt*.7+Vector((-.007,0,0)),c+n*hgt,c+n*hgt*.7+Vector((.007,0,0)),c+Vector((.010,0,0))])
    rows(R,'comb',gold,False); ball(at+Vector((0,-.150,.046)),.034,gold,(1,.28,1.25),'badge'); ball(at+Vector((0,-.158,.046)),.016,iron,(1,.4,1.2),'badge')
    for s in(-1,1):
        for k in range(22): a=k/21*math.pi; p=at+Vector((s*(.112-.02*k/21),-.02+.012*math.cos(a),-.02-.165*k/21)); ball(p,.0062,brassm)
    T=bvh('coat','belt','cape')
    for s in(-1,1):
        for z in(1.35,1.28,1.21,1.14):
            h=T.ray_cast(Vector((s*.062,-.8,z)),Vector((0,1,0)))
            if h[0]: ball(h[0],.0125,gold,(1,.55,1))
        c=Vector((s*.205,.012,1.487)); M=Vector((s*.45,0,1)).to_track_quat('Z','Y').to_matrix(); lathe([(.001,.018),(.050,.016),(.058,.008),(.058,.000),(.050,-.004)],c,'board',gold,M,(1.25,.95))
        for k in range(30): a=k/30*6.283; p=c+M@Vector((math.cos(a)*.066,math.sin(a)*.050,-.002)); lathe([(.0038,0),(.0046,-.045),(.001,-.050)],p,'fringe',brassm,None,seg=7)
    import pickle,numpy as np
    G_=pickle.load(open('C:/FBExport/w/grip.pkl','rb'))['torch']; RH=np.array(rig.matrix_world@rig.data.bones['hand_r'].matrix_local); ax=Vector((RH[:3,:3]@G_['axis']).tolist()).normalized(); tp=Vector((RH@G_['tip'])[:3].tolist()); fist=B['middle_01_r'].lerp(B['hand_r'],.3); h=tp+ax*((fist-tp).dot(ax)); M=ax.to_track_quat('Z','Y').to_matrix()
    lathe([(.001,-.80),(.020,-.795),(.021,-.74),(.0155,-.73),(.0155,1.02),(.001,1.03)],h,'staff',mat('Wood',(.030,.013,.006),(.085,.036,.015),.5,edge=(.2,.1,.05)),M,seg=20)
    for z in(-.30,.16,.50,.84): lathe([(.0158,z-.012),(.0195,z-.010),(.0195,z+.010),(.0158,z+.012)],h,'staffring',brassm,M,seg=20)
    bz=1.06; R=[]                                     # an iron arch on the staff's head, and the bell hung inside it
    for k in range(31): a=-.85+k/30*(math.pi+1.70); R.append([h+M@Vector((math.cos(a)*(.135+math.cos(q)*.009),math.sin(q)*.011,bz+.140+math.sin(a)*(.150+math.cos(q)*.009))) for q in[6.283*j/10 for j in range(10)]])
    rows(R,'yoke',iron); lathe([(.001,bz-.045),(.030,bz-.04),(.052,bz-.015),(.112,bz+.018),(.116,bz+.028),(.050,bz+.012),(.001,bz+.010)],h,'yokefoot',iron,M); lathe([(.001,bz+.270),(.022,bz+.272),(.020,bz+.300),(.001,bz+.302)],h,'hanger',iron,M,seg=16)
    bronze=mat('Bronze',(.11,.052,.018),(.36,.19,.065),.38,1,bump=.15); lathe([(r*1.02,bz+.195+z) for r,z in((.001,.080),(.030,.078),(.046,.062),(.053,.036),(.058,-.010),(.068,-.050),(.092,-.086),(.098,-.098),(.090,-.100),(.066,-.060),(.050,-.015),(.001,.060))],h,'bell',bronze,M); lathe([(.0605,bz+.170),(.064,bz+.172),(.064,bz+.178),(.0605,bz+.180)],h,'bellband',gold,M); ball(h+M@Vector((0,0,bz+.088)),.020,iron,name='clapper')
elif WHO=='titan':                                   # the stoker: a giant in boiler plate with a firebox on his chest
    lk=mat('Apron',(.026,.013,.008),(.062,.030,.017),.55,edge=(.22,.12,.06),dust=.7); wear(lk,'coat'); hide('head'); wear(mat('Apron2',(.022,.012,.008),(.055,.028,.016),.58,edge=(.2,.11,.06),dust=.9,soft=.3),'skirt'); hide('hood','cape','satchel','flap','bagstrap','baldric','balstitch','balrivet','chest','wrap','glass','rim','cup','bridge','gstrap')
    for o in kind('buckle','stitch'):
        if sum(v.co.z for v in o.data.vertices)/len(o.data.vertices)>1.1: o.hide_render=True
    for o in kind('coat'):
        bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if abs(v.co.x)<.165 and 1.10<v.co.z<1.43],context='VERTS'); bm.to_mesh(o.data); bm.free()
    lathe([(.070,1.45),(.095,1.50),(.088,1.56),(.080,1.60)],(0,.012,0),'gorget',rust,sq=(1,1.05)); R=[]                               # breast and back plate in one barrel
    for k in range(24):
        t=k/23; z=1.075+.400*t; r=[]
        for i in range(72):
            a=6.28319*i/72; e=2.6; ca,sa=math.sin(a),-math.cos(a); rx=(.205+.050*math.sin(t*2.6)-.055*max(0,t-.72)/.28); ry=(.165+.045*math.sin(t*2.7)-.045*max(0,t-.75)/.25); q=(abs(ca/rx)**e+abs(sa/ry)**e)**(-1/e); r.append(Vector((ca*q,.005+sa*q,z)))
        R.append(r)
    thick(rows(R,'barrel',iron),.010,1,1)
    def studs(z,n,rx,ry):
        for i in range(n): a=6.28319*i/n; ball((math.sin(a)*rx,.005-math.cos(a)*ry,z),.0085,rust,(1,1,1))
    for t in(.06,.50,.93):
        k=R[int(t*23)]; band=[[Vector((p.x*1.0+(p.x/abs(p.x+1e-9))*0,p.y,p.z))+Vector((p.x,p.y-.005,0)).normalized()*o+Vector((0,0,dz)) for p in k] for o,dz in((.008,-.020),(.018,-.018),(.018,.018),(.008,.020))]; rows(band,'hoop',rust)
        for i in range(0,72,4): p=k[i]; ball(p+Vector((p.x,p.y-.005,0)).normalized()*.018,.0075,iron)
    f=Vector((0,-.222,1.255)); F_=Matrix(((1,0,0),(0,0,-1),(0,1,0)))   # firebox door: an iron ring, bars, and coals behind them
    lathe([(.060,0),(.094,0),(.098,.010),(.094,.026),(.070,.030),(.064,.022)],f,'door',brassm,F_); coal=mat('Coal',(.30,.045,.006),(.9,.24,.03),.9,bump=0); p_=coal.node_tree.nodes['Principled BSDF']; p_.inputs['Emission Color'].default_value=(1,.22,.03,1); p_.inputs['Emission Strength'].default_value=1.6
    for k in range(60): a=random.random()*6.283; r=.060*random.random()**.5; ball(f+Vector((math.cos(a)*r,.004+random.random()*.01,math.sin(a)*r)),random.uniform(.008,.016),coal if random.random()<.55 else dark,name='coal')
    for x in(-.040,-.020,0,.020,.040):
        L=(.066**2-x*x)**.5; o=lathe([(.001,-L),(.0055,-L),(.0055,L),(.001,L)],f+Vector((x,-.020,0)),'bar',iron,seg=10)
    at=Vector((0,.000,1.625)); prof=[(.150,-.115),(.156,-.100),(.138,-.075),(.126,-.04),(.128,.04)]+[(.128*math.cos(a/10*1.5708)+.001,.04+.135*math.sin(a/10*1.5708)) for a in range(1,11)]
    lathe(prof,at,'helm',iron,sq=(.98,1.12)); lathe([(.130,.030),(.138,.032),(.138,.052),(.130,.054)],at,'helmband',rust,sq=(.98,1.12))
    for i in range(20): a=6.28319*i/20; ball(at+Vector((math.sin(a)*.136,-math.cos(a)*.155,.042)),.006,brassm)
    for z in(.0,.018,-.018): o=ball(at+Vector((0,-.1385,.004+z*1.4)),.052,dark,(1.45,.10,.12),'slit')
    for x in(-.06,-.03,0,.03,.06): lathe([(.005,-.040),(.005,.045)],at+Vector((x,-.152+.28*x*x*8,.004)),'bar',rust,seg=10)
    ball(at+Vector((0,0,.182)),.022,brassm,(1,1,.7),'knob')
    for s in(-1,1):
        A=B['upperarm_'+('l' if s>0 else 'r')]; E=B['lowerarm_'+('l' if s>0 else 'r')]; Hn=B['hand_'+('l' if s>0 else 'r')]; ax=(A-E).normalized(); M=(ax*.8+Vector((s*.5,0,.55))).normalized().to_track_quat('Z','Y').to_matrix()
        for q,(r,z) in enumerate(((.150,.030),(.138,-.030),(.122,-.085))): lathe([(r,z-.062),(r*1.02,z-.055)]+[(r*math.cos(a/8*1.45),z-.05+.085*math.sin(a/8*1.5)) for a in range(9)],A-ax*.035*q+Vector((s*.012,0,-.005)),'pauldron',iron if q!=1 else rust,(ax if q else (ax*.8+Vector((s*.5,0,.55)))).normalized().to_track_quat('Z','Y').to_matrix())
        for i in range(12): a=6.28319*i/12; ball(A+M@Vector((math.cos(a)*.149,math.sin(a)*.149,-.022)),.008,brassm)
        ax=(Hn-E).normalized(); M=ax.to_track_quat('Z','Y').to_matrix(); L=(Hn-E).length
        for q in range(4): lathe([(.070+.004*(3-q),L*(.18+.2*q)-.012),(.078+.004*(3-q),L*(.18+.2*q)-.008),(.074+.004*(3-q),L*(.18+.2*q)+.052),(.066+.004*(3-q),L*(.18+.2*q)+.056)],E,'vambrace',iron if q%2 else rust,M)
        K=B['calf_'+('l' if s>0 else 'r')]; Ft=B['foot_'+('l' if s>0 else 'r')]; ax=(K-Ft).normalized(); M=ax.to_track_quat('Z','Y').to_matrix(); lathe([(.080,.03),(.086,.034),(.098,.30),(.092,.33)],Ft,'greave',iron,M)
    for s in(-1,1): lathe([(.030,0),(.034,.004),(.032,.26),(.042,.262),(.042,.300),(.030,.302),(.026,.26)],(s*.085,.215,1.40),'stack',rust)    # two short chimneys
    lathe([(.001,-.20),(.095,-.19),(.110,-.17),(.110,.17),(.095,.19),(.001,.20)],(0,.205,1.265),'boiler',iron,sq=(1.25,.75))
elif WHO=='risen':                                   # the buried: linen and ash, no eyes
    ash=mat('AshCoat',(.060,.056,.050),(.16,.148,.130),.88,edge=(.30,.28,.25),dust=.4); ash2=mat('AshCoat2',(.052,.048,.043),(.135,.125,.110),.9,edge=(.27,.25,.22),dust=.6,soft=.35); wear(ash,'coat','hood'); wear(ash2,'skirt','cape'); lin=mat('Linen',(.085,.068,.046),(.27,.22,.155),.95,weave=True,fine=420,bump=.6); wear(lin,'wrap','head','gloves','cuff'); hide('glass','rim','cup','bridge','gstrap','satchel','flap','bagstrap','baldric','balstitch','balrivet','pouch','flask','flaskstrap'); wear(mat('OldBrass',(.05,.055,.035),(.14,.13,.07),.6,1),'buckle')
    for o in kind('buckle'):
        if sum(v.co.z for v in o.data.vertices)/len(o.data.vertices)>1.1: o.hide_render=True
    HT=bvh('head')                                    # wound linen to the crown, with two sunk hollows
    hide('head')                                      # the bare head goes: it would fill the sockets
    R=[]
    for k in range(70):
        t=k/69; z=1.672+.165*t; r=[]
        for i in range(120):
            a=6.28319*i/120; d=Vector((math.sin(a),-math.cos(a),0)); c=Vector((0,-.004,z)); h=HT.ray_cast(c+d*.5,-d); q=(h[0]-c).length if h[0] else .02; tr=(z+.020*math.cos(a+.4+3*t)+.008*math.sin(2*a))/.026; q+=.006+.006*(tr%1)**1.6
            for s in(-1,1): q-=.036*math.exp(-((math.atan2(d.x,-d.y)-s*.36)/.20)**2-((z-1.712)/.021)**2)
            r.append(c+d*max(q,.004))
        R.append(r)
    rows(R,'headwrap',lin)
    hw=bvh('headwrap')
    for s in(-1,1):
        p=hw.ray_cast(Vector((s*.036,-.6,1.711)),Vector((0,1,0)))[0]; ball(p+Vector((0,.004,0)),.031,dark,(1.12,.42,.86),'socket')
    p=hw.ray_cast(Vector((.004,-.6,1.645)),Vector((0,1,0)))[0] or bvh('wrap').ray_cast(Vector((.004,-.6,1.645)),Vector((0,1,0)))[0]; ball(p+Vector((0,.003,0)),.024,dark,(1.25,.30,.62),'mouth')
    for k in range(5): x=(k-2)*.011; a=p+Vector((x,-.006,.016)); b=p+Vector((x+.003,-.006,-.015)); lathe([(.0016,0),(.0016,(a-b).length)],b,'sew',lin,(a-b).to_track_quat('Z','Y').to_matrix(),seg=6)
    for i in range(26):                               # loose ends
        a=random.random()*6.283; o=bvh('coat').ray_cast(Vector((math.sin(a)*.9,-math.cos(a)*.9,random.uniform(1.08,1.45))),Vector((-math.sin(a),math.cos(a),0)))
        if o[0] and abs(o[0].x)<.3: feather(o[0]+o[1]*.006,Vector((random.uniform(-.2,.2),0,-1)),o[1],random.uniform(.10,.24),.012,lin,.12)

from mathutils.kdtree import KDTree
body=O['body']; names={g.index:g.name for g in body.vertex_groups}; bvs=body.data.vertices; kd=KDTree(len(bvs)); [kd.insert(v.co,i) for i,v in enumerate(bvs)]; kd.balance(); deform={b.name for b in rig.data.bones}
def weights(co,n,allow):
    W={}
    for c,i,d in kd.find_n(co,n):
        for g in bvs[i].groups:
            nm=names[g.group]
            if nm in deform and allow(nm): W[nm]=W.get(nm,0)+g.weight/(d+.004)
    W=dict(sorted(W.items(),key=lambda x:-x[1])[:4]); t=sum(W.values()) or 1; return {k:v/t for k,v in W.items()}
TORSO=lambda n:n.startswith(('spine','pelvis','clavicle')); UP=lambda n:n.startswith(('spine','clavicle','upperarm','neck')) and 'twist' not in n
SIDE={'board':'clavicle','fringe':'clavicle','pauldron':'upperarm','vambrace':'lowerarm','gaunt':'lowerarm','ring':'lowerarm','greave':'calf'}
for o in list(O):
    if o.type!='MESH' or o.hide_render or o.vertex_groups or o.name.startswith('Plane'): continue
    k=o.name.split('.')[0]
    for x in C.selected_objects: x.select_set(False)
    for m in list(o.modifiers):
        if m.type!='SUBSURF': o.modifiers.remove(m)
    o.select_set(True); C.view_layer.objects.active=o; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    c=sum((v.co for v in o.data.vertices),Vector())/len(o.data.vertices); sd='_l' if c.x>0 else '_r'; o['new']=1
    if k.startswith(('staff','yoke','bell','hanger','clapper')): w={'hand_r':1.}
    elif k in SIDE: w={SIDE[k]+sd:1.}
    elif k in('collar','gorget'): w={'neck_01':.5,'spine_05':.5}
    elif c.z>1.555 and abs(c.x)<.19 and k not in('stack','feather') or (k=='feather' and c.z>1.70): w={'head':1.}
    elif WHO=='titan': w={'spine_03':1.} if abs(c.x)<.23 else {'upperarm'+sd:1.}
    else:
        root=o.data.vertices[2].co if k=='feather' else c; w=weights(root,40,UP if k=='feather' else TORSO)
    for n,x in w.items(): o.vertex_groups.new(name=n).add(list(range(len(o.data.vertices))),x,'REPLACE')
for o in list(O):
    if o.type=='MESH' and o.hide_render and o.name!='body': O.remove(o)
P=[o for o in O if o.type=='MESH' and o.name!='body' and not o.name.startswith('Plane')]; print('FB_PEOPLE',WHO,len(P),'new tris',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in P if o.get('new')))
for m in bpy.data.materials: m.use_fake_user=False
bpy.ops.wm.save_as_mainfile(filepath=f'C:/FBExport/w/ppl/high_{WHO}.blend')
shot('full',(-1.5,-4.4,1.35),(0,0,1.0),52,620,1000)
shot('head',(-.75,-1.7,1.70),(0,0,1.48),58,620,620)
print('FB_LOOKS',WHO)
