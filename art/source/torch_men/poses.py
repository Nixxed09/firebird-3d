"""The torch man's and the rifleman's eleven clips, made from captured motion. Pure numpy: a pose is {bone: 4x4 world matrix}."""
import pickle,numpy as np,math
D=pickle.load(open('C:/FBExport/w/moves.pkl','rb')); G=pickle.load(open('C:/FBExport/w/grip.pkl','rb')); P=D['parent']; REST=D['rest']; ORDER=list(REST)
GAIT,DAMP,TURN='Jog',.36,True                        # people.py changes these for the other bodies
KIDS={b:[k for k in ORDER if P[k]==b] for b in ORDER}
def sub(b):
    o=[b]
    for k in KIDS[b]: o+=sub(k)
    return o
SUB={b:sub(b) for b in ORDER}
V=lambda *a:np.array(a,float)
nz=lambda v:v/max(1e-9,np.linalg.norm(v))
def R(axis,deg):
    a=nz(np.array(axis,float)); t=math.radians(deg); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
def between(a,b,most=180):
    a,b=nz(a),nz(b); c=np.cross(a,b); ang=math.degrees(math.atan2(np.linalg.norm(c),a@b)); return np.eye(3) if ang<.01 else R(c if np.linalg.norm(c)>1e-6 else V(1,0,0),min(ang,most))
def turn(M,b,r):
    h=M[b][:3,3].copy(); T=np.eye(4); T[:3,:3]=r; T[:3,3]=h-r@h
    for k in SUB[b]:
        if k in M: M[k]=T@M[k]
def move(M,v,b='pelvis'):
    for k in SUB[b]: M[k]=M[k].copy(); M[k][:3,3]+=v
def copy(M): return {k:v.copy() for k,v in M.items()}
def aim(M,b,tip,d,w=1.):
    r=between(M[tip][:3,3]-M[b][:3,3],V(*d)); 
    if w<1: r=quat2m(slerp(V(1,0,0,0),m2quat(r),w))
    turn(M,b,r)
def m2quat(m):
    t=np.trace(m)
    if t>0: s=math.sqrt(t+1)*2; q=V(.25*s,(m[2,1]-m[1,2])/s,(m[0,2]-m[2,0])/s,(m[1,0]-m[0,1])/s)
    else:
        i=int(np.argmax(np.diag(m))); j,k=(i+1)%3,(i+2)%3; s=math.sqrt(max(1e-12,1+m[i,i]-m[j,j]-m[k,k]))*2; q=np.zeros(4); q[0]=(m[k,j]-m[j,k])/s; q[1+i]=.25*s; q[1+j]=(m[j,i]+m[i,j])/s; q[1+k]=(m[k,i]+m[i,k])/s
    return q/np.linalg.norm(q)
def quat2m(q):
    w,x,y,z=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def slerp(a,b,t):
    d=a@b
    if d<0: b=-b; d=-d
    if d>.9995: q=a+(b-a)*t; return q/np.linalg.norm(q)
    th=math.acos(min(1,d)); return (math.sin((1-t)*th)*a+math.sin(t*th)*b)/math.sin(th)
def rot(m): u,_,v=np.linalg.svd(m[:3,:3]); return u@v
def local(M): return {b:(np.linalg.inv(M[P[b]])@M[b] if P[b] and P[b] in M else M[b]) for b in ORDER if b in M}
def world(L):
    M={}
    for b in ORDER:
        if b in L: M[b]=M[P[b]]@L[b] if P[b] and P[b] in M else L[b].copy()
    return M
def mix(A,B,t,only=None):
    """A towards B, bone by bone; t may be a number or {bone: number}."""
    a,b=local(A),local(B); o={}
    for k in a:
        w=t if not only or k in only else 0.
        if w<=0 or k not in b: o[k]=a[k]; continue
        sa=np.linalg.norm(a[k][:3,0]); m=np.eye(4); m[:3,:3]=quat2m(slerp(m2quat(rot(a[k])),m2quat(rot(b[k])),w))*sa; m[:3,3]=a[k][:3,3]*(1-w)+b[k][:3,3]*w; o[k]=m
    return world(o)
sm=lambda t,a=0,b=1:(lambda x:x*x*(3-2*x))(min(1,max(0,(t-a)/(b-a))))
def feet(M,goals):
    """Two-bone legs: put the ankles at the goals, keep the feet's own angle."""
    for s in('l','r'):
        g,face=goals[s]; th,ca,fo='thigh_'+s,'calf_'+s,'foot_'+s; h,k,a=(M[x][:3,3].copy() for x in(th,ca,fo)); l1,l2=np.linalg.norm(k-h),np.linalg.norm(a-k); d=g-h; D_=min(np.linalg.norm(d),(l1+l2)*.998); d=nz(d)
        pole=k-(h+a)/2; pole=nz(pole+V(.10 if s=='l' else -.10,-.25,0)); pole=nz(pole-d*(pole@d)); x=(l1*l1-l2*l2+D_*D_)/(2*D_); y=math.sqrt(max(0,l1*l1-x*x)); kn=h+d*x+pole*y
        aim(M,th,ca,kn-h); aim(M,ca,fo,h+d*D_-M[ca][:3,3]); cur=M[fo][:3,:3]; turn(M,fo,rot(face)@rot(M[fo]).T)
def crouch(M,down,fwd=0):
    g={s:(M['foot_'+s][:3,3].copy(),M['foot_'+s].copy()) for s in('l','r')}; move(M,V(0,fwd,-down)); feet(M,g)
def clip(n):
    F=[copy(m) for m in D[n]]; a,b=F[0]['pelvis'][:3,3].copy(),F[-1]['pelvis'][:3,3].copy(); d=(b-a); d[2]=0; return F,d
def jog(n):
    """In place, feet under him, and cut to one cycle."""
    F,d=clip(n); N=len(F)-1
    for i,m in enumerate(F): move(m,-d*i/N)
    c=np.mean([m['pelvis'][:3,3] for m in F],0); [move(m,V(-c[0],-c[1],0)) for m in F]
    z=np.array([m['foot_l'][:3,3]-m['foot_r'][:3,3] for m in F[:-1]]); z=z-z.mean(0); ac=[float((z*np.roll(z,-k,0)).sum()) for k in range(N)]; per=N
    for k in range(10,N//2+1):
        if ac[k]>.80*ac[0] and ac[k]==max(ac[max(1,k-4):k+5]): per=k; break
    n_=max(1,round(N/per)); return F[:-1],np.linalg.norm(d),n_
FISTF=local(D['MM_Attack_01'][12]); FING=[b for b in ORDER if b.endswith('_r') and any(k in b for k in('thumb','index','middle','ring','pinky'))]
TIP=G['torch']['tip'][:3]; HOLD=np.mean([np.linalg.inv(G['torch']['hand'])@np.append(D['MM_Attack_01'][12][b][:3,3],1) for b in('hand_r',)],0)[:3]
def torch(M,up,ua,fa,w=1.,most=75):
    """The torch arm: upper arm and forearm by direction, fist closed, flame up."""
    L=local(M)
    for b in FING:
        if b in L and b in FISTF: L[b]=FISTF[b].copy()
    M=world(L); aim(M,'upperarm_r','lowerarm_r',ua,w); aim(M,'lowerarm_r','hand_r',fa,w)
    ax=M['hand_r'][:3,:3]@nz(G['torch']['axis']); TURN and turn(M,'hand_r',between(ax,V(*up),most)); return M
def swing(a,b,t): return nz(np.array(a,float)*(1-t)+np.array(b,float)*t)
CARRY=((-.10,-.12,1),(-.50,-.05,-.86),(-.30,-.72,.62)); HIGH=((.02,.42,.90),(-.62,.22,.75),(-.12,.18,.98)); THROWN=((.05,-.98,-.15),(-.20,-.96,-.15),(.10,-.93,-.36)); LOW=((-.45,-.55,.35),(-.34,-.02,-.94),(-.22,-.42,-.88))
def at(a,b,t): return tuple(swing(x,y,t) for x,y in zip(a,b))
UPPER=SUB['spine_02']
def sway(M,yaw=0,pitch=0,roll=0):
    for b,k in(('spine_02',.35),('spine_04',.35),('neck_01',.3)): turn(M,b,R((0,0,1),yaw*k)@R((1,0,0),pitch*k)@R((0,1,0),roll*k))
def clips(kind):
    O={}; T=kind=='torch'; info={}
    idle=[copy(m) for m in D['MM_Idle'][0:228:3]]; ready=D['MF_Rifle_Jog_Fwd'][0]; ads=[copy(m) for m in D['MF_Rifle_Idle_ADS']]
    stance=copy(D['MM_ChargedAttack'][0])
    def base(i,n):
        a=idle[int(i/n*len(idle))%len(idle)]
        if T:
            m=mix(a,stance,.35); crouch(m,.02); return torch(m,*CARRY)
        m=mix(ads[int(i/n*240)],ready,.8,UPPER); sway(m,0,4); return m
    O['Idle']=[base(i,76) for i in range(76)]
    for d,s in(('Fwd','Fwd'),('Back','Bwd'),('Left','Left'),('Right','Right')):
        F,dist,n=jog('MF_%s_%s_%s'%('Unarmed' if T else 'Rifle',GAIT,s)); N=len(F); info[d]=(dist/n,n)
        if n>1:                                         # three uneven strides become one that meets its own start
            k=round(N/n); F=[mix(F[(k+i)%N],F[i],sm(i/k,.3,1)) for i in range(k)]; N=k
        z=[m['foot_l'][2,3] for m in F]; z=[z[i-1]+z[i]*2+z[(i+1)%N] for i in range(N)]; r=int(np.argmin(z)); F=F[r:]+F[:r]   # every direction starts on the left foot
        # they go 3.6 m/s, not the 6 of the captured run: shorter steps at a natural beat
        ax=0 if d in('Left','Right') else 1; reach=lambda Q:np.ptp([m['foot_l'][ax,3]-m['foot_r'][ax,3] for m in Q]); r0=reach(F); Lq=[local(m) for m in F]; mean={}
        for b in Lq[0]:
            q=sum((lambda x,y:x if x@y>0 else -x)(m2quat(rot(l[b])),m2quat(rot(Lq[0][b]))) for l in Lq); m=np.eye(4); m[:3,:3]=quat2m(q/np.linalg.norm(q))*np.linalg.norm(Lq[0][b][:3,0]); m[:3,3]=np.mean([l[b][:3,3] for l in Lq],0); mean[b]=m
        mean=world(mean); legs=SUB['thigh_l']+SUB['thigh_r']; F=[mix(m,mean,DAMP,legs) for m in F]; info[d]=(info[d][0]*reach(F)/r0,n)
        lo=min(min(m['foot_'+s_][2,3] for s_ in('l','r')) for m in F)-.075; [move(m,V(0,0,-lo)) for m in F]
        if T:
            for i in range(N):
                a=math.tau*i/N; b=at(CARRY,(CARRY[0],(-.80,.05,-.10),(-.45,-.45,.80)),.55 if d=='Fwd' else .25); k=(b[0],b[1]+V(0,.10*math.sin(a),.05*math.sin(2*a)),b[2]+V(0,.08*math.sin(a+.5),.06*math.sin(2*a+.4))); F[i]=torch(F[i],*k)
        O[d]=F
    i0=O['Idle'][0]
    C=[copy(m) for m in D['MM_ChargedAttack']]; p0=C[0]['pelvis'][:3,3].copy()
    for m in C: move(m,V(-m['pelvis'][0,3],-m['pelvis'][1,3],0))
    if T:
        W=[]
        for i in range(21):
            t=i/20; m=mix(i0,C[min(16,int(t*16))],sm(t,0,.45)); sway(m,-16*sm(t,.1,.7),-9*sm(t,.1,.75)); crouch(m,.05*sm(t,.2,.8),.06*sm(t,.1,.7)); k=at(CARRY,HIGH,sm(t,.05,.62)); W.append(torch(m,*(x+V(0,.012*math.sin(i*2.1)*sm(t,.7,1),0) for x in k),most=110))
        O['Windup']=W; Q=[]
        for i in range(15):
            t=i/14; m=mix(W[-1],C[30+min(8,int(t*9))],sm(t,0,.3)); sway(m,14*sm(t,0,.35),13*sm(t,.05,.4)); k=at(HIGH,THROWN,sm(t,0,.36)) if t<.6 else at(THROWN,LOW,sm(t,.6,1)*.5); Q.append(torch(m,*k,most=130))
        O['Throw']=Q
    else:
        W=[]
        for i in range(21): t=i/20; m=mix(i0,ads[i],sm(t,0,.5)); crouch(m,.035*sm(t,.1,.6)); W.append(m)
        O['Windup']=W; Q=[]
        for i in range(17):
            m=mix(W[-1],D['MM_Rifle_Fire'][i],.6,UPPER); k=math.exp(-i/3.2)*min(1,(i+1)/2); sway(m,3*k,-9*k); Q.append(m)
        O['Throw']=Q
    H=copy(D['MM_Death_Front_01'][5]); move(H,V(-H['pelvis'][0,3],-H['pelvis'][1,3],0)); K=[]
    for i in range(54):
        a=math.tau*i/54; m=copy(H); sway(m,7*math.sin(a),6+4*math.sin(2*a),7*math.sin(a+.8)); crouch(m,.10+.015*math.sin(2*a),0); move(m,V(0,0,0)); K.append(torch(m,*at(LOW,LOW,0)) if T else m)
    O['Cracked']=K; B=[]
    for i in range(60):
        a=math.tau*i/60; m=mix(C[8],idle[0],.15) if T else mix(ads[i],ready,.45,UPPER); crouch(m,.27+.006*math.sin(a),.03); sway(m,5*math.sin(a),13+1.2*math.sin(a)); turn(m,'head',R((1,0,0),-12)); B.append(torch(m,(-.35,-.35,.9),(-.45,.10,-.88),(-.30,-.82,.35)) if T else m)
    O['Brace']=B; L=[]; fl=copy(D['MM_Fall_Loop'][10]); move(fl,V(-fl['pelvis'][0,3],-fl['pelvis'][1,3],0))
    for i in range(25):
        t=i/24; m=mix(i0,fl,sm(t,0,.7)*.75); sway(m,0,-24*sm(t)); turn(m,'head',R((1,0,0),-16*sm(t))); z=min(m['foot_l'][2,3],m['foot_r'][2,3]); move(m,V(0,0,.30*sm(t)+.09-z if t>0 else 0))
        aim(m,'upperarm_l','lowerarm_l',(.80,-.05,.20),.8*sm(t)); aim(m,'upperarm_r','lowerarm_r',(-.80,-.05,.20),.8*sm(t)); L.append(m)
    O['Release']=L; F=[]; X=D['MM_Death_Front_01']; x0=X[0]['pelvis'][:3,3].copy(); n1=27
    for i in range(45):                                  # to his knees, then over on his face
        m=copy(X[min(34,int(i*1.26))]); move(m,V(-x0[0],-x0[1],0)); m=mix(i0,m,sm(i/5))
        if T: m=torch(m,*at(CARRY,LOW,sm(i/8)),w=1-.6*sm(i/14))
        t=max(0,min(1,(i-9)/20))
        if t>0:
            m=mix(m,i0,.75*sm(t)); sway(m,6*t,-6*t,8*t); ft=(m['foot_l'][:3,3]+m['foot_r'][:3,3])/2; r=R((1,0,0),86*t**1.9+3*math.exp(-max(0,i-29)/3.)*math.sin(max(0,i-29)*1.2)); Tm=np.eye(4); Tm[:3,:3]=r; Tm[:3,3]=ft-r@ft
            for b in m: m[b]=Tm@m[b]
            for s_,d_ in(('l',(.62,-.72,-.02)),('r',(-.75,-.45,-.02))): aim(m,'upperarm_'+s_,'lowerarm_'+s_,d_,t**2); aim(m,'lowerarm_'+s_,'hand_'+s_,(-.2 if s_=='l' else .05,-.97,-.04),t**2)
            lo=min(m[b][2,3] for b in('head','hand_l','hand_r','spine_05','pelvis','foot_l','foot_r')); move(m,V(0,0,max(0,.11-lo)),'pelvis')
        F.append(m)
    O['Fall']=F; return O,info
LOOP=('Idle','Fwd','Back','Left','Right','Cracked','Brace')
if __name__=='__main__':
    for k in('torch','rifle'): O,i=clips(k); print(k,{a:len(b) for a,b in O.items()},{a:(round(float(b[0]),2),b[1]) for a,b in i.items()})
