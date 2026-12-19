"""Clips for the other bodies. Only what is above the hips differs from the torch man and the rifleman, so their simulated coats fit."""
import poses,math,pickle,numpy as np
from poses import V,copy,mix,sway,aim,sm,crouch,turn,R,move
MOVES=('Idle','Fwd','Back','Left','Right','Cracked','Brace')
LOOP={'officer':MOVES,'risen':MOVES,'titan':MOVES,'firebird':('Idle','Run','Back','StrafeL','StrafeR','Crouch','Jump','Fall')}
SIM={'titan':['Fwd','Back','Left','Right'],'firebird':['Run','Back','StrafeL','StrafeR','Jump','Fall','Crouch']}
# whose simulated coat each remaining clip wears
CLOTH={'officer':('torch',{}),'risen':('torch',{}),'titan':('torch',{'Slam':'Windup','Impact':'Throw'}),'firebird':('rifle',{'Down':'Fall','Punch':'Idle0','Fire':'Idle0'})}
def left(M,ua,fa,w=1.): aim(M,'upperarm_l','lowerarm_l',ua,w); aim(M,'lowerarm_l','hand_l',fa,w)
def clips(who):
    K={k:getattr(poses,k) for k in('CARRY','HIGH','THROWN','LOW','GAIT','DAMP','TURN','FISTF')}
    try:
        if who=='officer':
            poses.CARRY=((-.03,-.06,1),(-.52,-.12,-.84),(-.22,-.86,.30)); poses.HIGH=((.04,.16,1),(-.62,-.20,.70),(-.20,-.12,.97)); poses.THROWN=((.02,-.62,.78),(-.36,-.90,.05),(.02,-.96,.10)); poses.LOW=((-.16,-.40,.90),(-.40,-.45,-.78),(-.25,-.85,-.10)); return poses.clips('torch')
        if who=='risen':
            poses.TURN=False; poses.FISTF=poses.local(poses.D['MM_Idle'][0]); poses.CARRY=((0,0,1),(-.30,-.42,-.84),(-.10,-.86,-.28)); O,i=poses.clips('torch')
            for n,F in O.items():
                if n in('Fall','Release'): continue
                for f,m in enumerate(F):                # bent, head hanging to one side, the left hand groping ahead of it
                    a=math.tau*f/len(F) if n in MOVES else 0; sway(m,4*math.sin(a),19,5+3*math.sin(a+1)); turn(m,'head',R((1,0,0),-20)@R((0,1,0),11+4*math.sin(a)))
                    if n in('Idle','Fwd','Back','Left','Right'): left(m,(.34,-.60+.10*math.sin(a),-.72),(.02,-.96,-.05+.12*math.sin(a+.6)))
            return O,i
        if who=='titan':
            poses.TURN=False; poses.GAIT='Walk'; poses.DAMP=0.; poses.CARRY=((0,0,1),(-.66,-.05,-.75),(-.42,-.42,-.80)); poses.HIGH=((0,0,1),(-.80,.22,.56),(-.15,.10,.98)); O,i=poses.clips('torch')
            for n in('Idle','Fwd','Back','Left','Right','Brace','Windup','Throw'):
                for f,m in enumerate(O[n]): a=math.tau*f/len(O[n]) if n in MOVES else 0; left(m,(.66,-.05-.16*math.sin(a),-.75),(.42,-.42-.16*math.sin(a),-.80))
            S=[]
            for f,m in enumerate(O['Windup']): t=sm(f/20,.05,.7); m=copy(m); sway(m,14*t,-12*t); m=poses.torch(m,*poses.at(poses.CARRY,((0,0,1),(-.55,.05,.83),(.38,.10,.92)),t)); left(m,poses.swing((.66,-.05,-.75),(.55,.05,.83),t),poses.swing((.42,-.42,-.80),(-.38,.10,.92),t)); S.append(m)
            O['Slam']=S; Q=[]
            for f,m in enumerate(O['Throw']):
                t=sm(f/14,0,.34); m=copy(m); sway(m,-10*t,26*t); up=((-.55,.05,.83),(.38,.10,.92)); dn=((-.30,-.80,-.52),(.14,-.62,-.77)); m=poses.torch(m,(0,0,1),poses.swing(up[0],dn[0],t),poses.swing(up[1],dn[1],t)); mir=lambda v:(-v[0],v[1],v[2]); left(m,poses.swing(mir(up[0]),mir(dn[0]),t),poses.swing(mir(up[1]),mir(dn[1]),t)); Q.append(m)
            O['Impact']=Q; return O,i
        if who=='firebird':
            poses.DAMP=0.; A,i=poses.clips('rifle'); O={'Idle':A['Idle'],'Run':A['Fwd'],'Back':A['Back'],'StrafeL':A['Left'],'StrafeR':A['Right'],'Crouch':[(lambda m:(crouch(m,.36,.02),sway(m,0,10),m)[2])(copy(x)) for x in A['Brace']],'Down':A['Fall']}; i0=A['Idle'][0]
            legs=poses.SUB['thigh_l']+poses.SUB['thigh_r']; fl=poses.D['MM_Fall_Loop']
            for n,w in(('Jump',.95),('Fall',.60)):
                F=[]
                for f in range(40): a=math.tau*f/40; m=mix(i0,fl[10],w,legs); sway(m,0,(6 if n=='Jump' else -5)+1.5*math.sin(a)); turn(m,'thigh_l',R((1,0,0),3*math.sin(a))); turn(m,'thigh_r',R((1,0,0),-3*math.sin(a))); F.append(m)
                O[n]=F
            F=[]
            for f in range(13): t=f/12; k=sm(t,.08,.36)*(1-sm(t,.62,1)); m=copy(i0); sway(m,-30*k,6*k); left(m,(.12,-.98,.02),(-.10,-.99,.04),k); F.append(m)
            O['Punch']=F; F=[]
            for f in range(9): m=copy(i0); k=math.exp(-f/2.6)*min(1,(f+1)/2); sway(m,2*k,-6*k); turn(m,'upperarm_r',R((1,0,0),-9*k)); F.append(m)
            O['Fire']=F; return O,i
    finally:
        for k,v in K.items(): setattr(poses,k,v)
def coats(who):
    """clip -> list of (joints, frames) for its skirt."""
    base,m=CLOTH[who]; C={}
    for q in(0,1): C.update(pickle.load(open(f'C:/FBExport/w/cloth_{base}_{q}.pkl','rb'))['clips'])
    for k,v in m.items(): C[k]=[C['Idle'][0]]*60 if v=='Idle0' else C[v]
    for q in(0,1):
        if who in SIM: C.update(pickle.load(open(f'C:/FBExport/w/ppl/cloth_{who}_{q}.pkl','rb'))['clips'])
    return C
