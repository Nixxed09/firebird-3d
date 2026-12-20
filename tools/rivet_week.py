"""Produce the five weekly broadcasts from completed pairs and season traces."""
import argparse
import math
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from PIL import Image, ImageDraw
import agent
import rivet
import rivet_art as art
import rivet_review
import rivet_season as league
import rivet_show as show


def replay(root, game):
    """Decision positions only. End at the recorded tag, never animate across a respawn."""
    path=root/"matches"/game["id"]/game["attempt"]/"match.log"
    pose={}
    trails=[[],[]]
    for line in path.read_text(errors="replace").splitlines():
        m=re.search(r"RIVET_POSE seat=(\d) at=X=([-\d.]+) Y=([-\d.]+)",line)
        if m:
            pose[int(m[1])]=[float(m[2]),float(m[3])]
        m=re.search(r"RIVET_INPUT seat=(\d) t=([\d.]+)",line)
        if m:
            seat=int(m[1])
            trails[seat].append([float(m[2]),*pose.pop(seat)])
        m=re.search(r"FB_EVENT death P([12]) at \((-?\d+), (-?\d+)\) from \((-?\d+), (-?\d+)\)",line)
        if m:
            dead=int(m[1])-1
            end=[[int(m[2]),int(m[3])],[int(m[4]),int(m[5])]]
            if dead:
                end.reverse()
        m=re.search(r"RIVET_TAG frame=\d+ tags=([12]+)",line)
        if m:
            if m[1]==game["tags"]:
                if dead==int(m[1][-1])-1:
                    raise ValueError("Finishing positions disagree")
                break
            trails=[[],[]]
    else:
        raise ValueError("No deciding tag")
    stop=game["seconds"]
    for seat in (0,1):
        trails[seat]=[p for p in trails[seat] if stop-3.5<=p[0]<=stop]
        trails[seat].append([stop,*end[seat]])
    return dict(trails=trails,metres=round(math.dist(*end)/100,1))


def spoken_score(g):
    words=["nil","one","two","three"]
    return " to ".join(words[n] for n in sorted(g["score"],reverse=True))


def story(root,week):
    n=week["week"]
    pair=week["rivals"][0]
    games=[g for g in week["games"] if g["id"] in pair["ids"]]
    a,b=[c.title() for c in pair["clubs"]]
    club=games[0]["left"]
    scenes=[]
    def scene(kind,role,line,minimum=120,**params):
        scenes.append(dict(kind=kind,role=role,line=line,club=club,source=None,
                           minimum=minimum,offset=7,**params))
    hook=["Twin Yards opens the season.","Back in the yards.","Halfway through the season.",
          "The penultimate week.","The title is on the line."][n-1]
    opening_line=f"{hook} {a} against {b}."
    if n==5:
        before=league.report(root,4)["weeks"][-1]["table"]
        if before[0]["club"] in pair["clubs"] and before[0]["points"]-before[1]["points"]==3:
            opponent=next(c for c in pair["clubs"] if c!=before[0]["club"])
            opening_line=f"{before[0]['club'].title()} leads by three points. Can {opponent.title()} spoil it?"
    scene("ident","Miles",opening_line)
    scene("archive","Kit",f"From the archives. Watch {club.title()} against Crown.",135)
    for ix,g in enumerate(games):
        info=replay(root,g)
        tag=g["tags"][-1]
        winner=g["left"] if tag=="1" else g["right"]
        home=games[0]
        opening=home["left"] if home["tags"][-1]=="1" else home["right"]
        if not ix:
            intro="From behind at match point." if g["tags"].startswith(("11222","22111")) else "The opening leg."
        else:
            intro="The return leg."
        verb="takes it" if not ix else ("wins both" if winner==opening else "gets even")
        scene("attack","Miles",f"{intro} {winner.title()} {verb}, {spoken_score(g)}!",165,
              game=g,leg=ix+1,**info)
    if pair["deciders"]==2:
        call="Both legs went to the last tag. Neither side could afford a miss."
    elif pair["wins"]==[1,1]:
        call="They split the points. A win apiece after the swap."
    else:
        call=f"{pair['clubs'][pair['wins'].index(2)].title()} takes the double. Both starting positions, same winner."
    if n==5 and len([r for r in week["table"] if r["rank"]==1])==1:
        leader,second=week["table"][:2]
        if leader["points"]-second["points"]==3:
            call=f"{second['club'].title()} finishes one win behind {leader['club'].title()}."
    scene("results","Kit",call,150)
    leaders=[r["club"] for r in week["table"] if r["rank"]==1]
    lead=" and ".join(c.title() for c in leaders)
    if n==5:
        title=f"{lead} wins the league!" if len(leaders)==1 else f"{lead} share the title!"
    else:
        title=f"{lead} leads the league." if len(leaders)==1 else f"{lead} share the lead."
    scene("desk","Miles",title,142)
    scene("outro","Kit","Download Firebird and beat the champion." if n==5 else
          "Pick your club. Take them on in Firebird.",110)
    return scenes


def archive(root,club):
    row=next(r for r in league.read(root.parent.parent/"play/ground.json") if r["club"]==club)
    last=row["events"][-1]["turn"]
    frames,events=rivet.frames(agent.RUNS/row["run"],last)
    if events!=row["events"]:
        raise ValueError("Qualifier no longer matches the archive")
    return frames, next(e["frame"] for e in events if e["side"]==0)


def draw(s,i,week,film,vertical):
    ink,bone,ice,orange=art.INK,art.BONE,art.ICE,art.ORANGE
    img=art.base(i/30)
    d=ImageDraw.Draw(img)
    def title(x,y,value,size,color=bone,limit=None,anchor="lm"):
        art.text(d,(x,y),value,size,color,art.DISPLAY,anchor,limit)
    def small(x,y,value,size=23,color=ice,anchor="lm"):
        art.text(d,(x,y),value,size,color,art.MONO,anchor)
    def crest(club,x,y,w):
        art.badge(d,x,y,w,club)
    n=week["week"]
    kind=s["kind"]
    art.lockup(d,58,72,53)
    small(1218,93,f"FIREBIRD    /    WEEK 0{n}    /    TWIN YARDS",24,ice,"rm")
    if kind=="archive":
        frames,end=film
        at=max(0,end-int((s["length"]-i-1)*.6))
        with Image.open(frames[at]) as frame:
            img.paste(frame.convert("RGB").resize((1280,720)),(0,0))
        d.rectangle((0,0,1280,75),fill=ink)
        art.mark(d,38,18,45)
        small(110,38,"ARCHIVE    /    CROWN QUALIFIER    /    0.6x SPEED",23)
        title(1225,38,s["club"].upper(),38,art.COLORS[s["club"]],anchor="rm")
    elif kind=="ident":
        small(640,185,"RIVALRY OF THE WEEK",28,orange,"mm")
        for j,c in enumerate(week["rivals"][0]["clubs"]):
            x=330+j*620
            w=int(168+25*min(1,i/15))
            crest(c,x-w//2,353-w//2,w)
            title(x,531,c.upper(),83,art.COLORS[c],485,"mm")
            small(x,607,rivet.CLUBS[c].upper(),24,bone,"mm")
        title(640,363,"VS",64,anchor="mm")
    elif kind=="attack":
        g=s["game"]
        teams=[g["left"],g["right"]]
        stop=g["seconds"]
        done=i>=s["goal"]
        seq=g["tags"] if done else g["tags"][:-1]
        small(64,189,"TACTICAL REPLAY",25,orange)
        title(63,260,"FIRST LEG" if s["leg"]==1 else "RETURN LEG",60)
        for j,c in enumerate(teams):
            y=366+100*j
            crest(c,65,y-28,55)
            title(142,y,c.upper(),51,art.COLORS[c],242)
            title(443,y,str(seq.count(str(j+1))),72,anchor="rm")
        small(64,558,"FINISH  /  %.1f M"%s["metres"] if done else "FIRST TO THREE",25)
        small(64,612,"TRACKED POSITIONS",20,art.PALE)
        d.rectangle((514,158,1212,632),fill=ink,outline="#487487",width=3)
        for x in range(563,1212,60):
            d.line((x,160,x,630),fill="#1A3544")
        for y in range(215,630,60):
            d.line((516,y,1210,y),fill="#1A3544")
        points=[point for track in s["trails"] for point in track]
        start=min(p[0] for p in points)
        t=start+(stop-start)*min(1,i/s["goal"])
        def axis(k):
            values=[p[k] for p in points]
            return (max(values)+min(values))/2,max(values)-min(values)
        cx,w=axis(1)
        cy,h=axis(2)
        scale=min(575/max(1,w),342/max(1,h),.65)
        for j,track in enumerate(s["trails"]):
            pts=[(863+(x-cx)*scale,395-(y-cy)*scale) for tick,x,y in track if tick<=t or done]
            c=art.COLORS[teams[j]]
            if not pts:
                continue
            if len(pts)>1:
                d.line(pts,fill=c,width=5)
            x,y=pts[-1]
            if done and int(seq[-1])==j+1:
                r=29+int(8*math.sin(i*.25))
                d.ellipse((x-r,y-r,x+r,y+r),outline=bone,width=3)
            d.ellipse((x-15,y-15,x+15,y+15),fill=c,outline=ink,width=3)
        small(544,186,"TAG" if done else f"{t-stop:+.1f} S",20)
        small(1185,604,"REPLAY  /  SCHEMATIC",17,art.PALE,"rm")
    elif kind=="results":
        title(62,191,"THE SIX RESULTS",52)
        for j,g in enumerate(week["games"]):
            y=273+j*62
            small(64,y,"LEG 0"+str(1+j%2),21)
            for k,c in enumerate([g["left"],g["right"]]):
                crest(c,238+613*k,y-18,36)
                title(300+k*612,y,c.upper(),40,art.COLORS[c])
            title(675,y,"%d    -    %d"%tuple(g["score"]),43,bone,anchor="mm")
    elif kind=="desk":
        title(64,192,"FINAL TABLE" if n==5 else "LEAGUE TABLE",48)
        small(662,189," W      L      +/-     PTS")
        for j,row in enumerate(week["table"]):
            y=269+j*65
            if row["rank"]==1:
                d.rectangle((58,y-29,1216,y+29),fill="#254154")
            c=row["club"]
            small(90,y,str(row["rank"]),28)
            crest(c,164,y-22,44)
            title(245,y,c.upper(),44,art.COLORS[c])
            for k,key in enumerate(["wins","losses","diff","points"]):
                title([686,785,898,1005][k],y,str(row[key]),37,ice if k==3 else bone,anchor="mm")
    else:
        top=[r["club"] for r in week["table"] if r["rank"]==1]
        small(640,210,"YOUR TURN    /    WINDOWS",28,ice,"mm")
        title(640,326,"BEAT THE CHAMPION" if n==5 else "TAKE ON THE CLUBS",101,orange,1120,"mm")
        title(640,453," + ".join(c.upper() for c in top) if n==5 else "SIX STYLES   /   ONE COURT",62,bone,1100,"mm")
        small(640,582,"DOWNLOAD FIREBIRD ON THE SEASON PAGE",26,ice,"mm")
    return img


def episode(root,n):
    week=league.report(root,n)["weeks"][-1]
    dest=root/"watch"/f"week-{n}"
    dest.mkdir(parents=True,exist_ok=True)
    scenes=story(root,week)
    film=archive(root,scenes[0]["club"])
    show.plan(scenes,[])
    for scene in scenes:
        if scene["kind"]=="attack":
            scene["goal"]=min(scene["length"]-36,scene["offset"]+int(scene["speech"]*.52))
    draw(scenes[0],45,week,film,False).save(dest/"thumbnail.jpg",quality=92)
    show.render(dest,scenes,week,film,False,draw=draw)
    title=" vs ".join(c.title() for c in week["rivals"][0]["clubs"])
    league.write(dest/"upload.json",dict(title=f"{title} | Firebird • RIVET Week {n}",visibility="private",
        description="Beat the champion on the Firebird season page. Six scripted clubs play in Twin Yards. "
                    "Replays follow recorded movement samples. First-person clips come from the Crown qualifiers. "
                    "Synthetic commentators and studio audio.",pinned_comment="Which club would you challenge?"))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("weeks",type=int,nargs="+")
    p.add_argument("--verify-only",action="store_true")
    args=p.parse_args()
    root=args.root.resolve()
    rivet.OUT=root.parent.parent
    show.sound.OUT=rivet.OUT
    agent.RUNS=rivet.OUT.parent/"agent"
    failed=[]
    for n in args.weeks:
        if not args.verify_only:
            episode(root,n)
        if not rivet_review.review(root/"watch"/f"week-{n}","episode"):
            failed.append(n)
    if failed:
        raise SystemExit(f"Media checks failed for weeks {failed}")
