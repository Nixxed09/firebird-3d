"""Offline producer for RIVET. All score overlays and calls read a verified table."""
import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageDraw, ImageOps
import soundfile as sf
import agent
import rivet
import rivet_pack
import rivet_art as art
import rivet_audio as sound


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf8")


def broadcast_record(row):
    folder = agent.RUNS / row["run"]
    if {k:v for k,v in row.items() if k != "rank"} != rivet.fixture(row["run"]):
        raise ValueError("Fixture no longer matches the frozen table")
    turn = agent.report(folder)["turn"]
    images, _ = rivet.frames(folder, turn)
    ids = {p.stem:i for i,p in enumerate(images)}
    scores, hits = [], []
    pending = []
    for line in (folder / "game.log").read_text(encoding="utf8",errors="replace").splitlines():
        event = re.search(r"FB_EVENT (death|hurt) P([12])",line)
        if event:
            pending.append(event.groups())
        if not pending:
            continue
        shot = re.search('Tracing Screenshot "(film-[0-9]+|frame-[0-9]+)"',line)
        if not shot:
            continue
        n = ids[shot[1]]
        for kind, seat in pending:
            if kind == "hurt":
                hits.append(n)
            else:
                goal = row["events"][len(scores)]
                if goal["side"] != 2-int(seat) or abs(goal["frame"]-n)>90:
                    raise ValueError("Death log disagrees with the scoreboard")
                scores.append(dict(goal, frame=n))
        pending.clear()
    if len(scores) != len(row["events"]):
        raise ValueError("Missing tag on film")
    last = agent.read(folder / f"state-{turn}.json")
    prev = agent.read(folder / f"state-{turn-1}.json")
    action = agent.read(folder / f"action-{turn-1}.json")
    punch = bool(action.get("fist") and last["hits"]>prev["hits"] and last["shots"]==prev["shots"]
                 and row["points"] and last["film_frame"] == prev["film_frame"]+1)
    return dict(row, style=rivet.CLUBS[row["club"]], scores=scores, hits=hits,
                hp=int(last["hp"]), punch=punch), images


def story(rows, feature, short=False, challenge=None):
    home = next(r for r in rows if r["club"] == feature)
    team = feature.title()
    last = home["scores"][-1]
    close = sum(last["score"]) == 5
    winner = team if home["points"] else "Crown"
    clutch = home["punch"] and close and 0 < home["hp"] <= 25
    pilot = home["run"] == "opening-foundry" and clutch and home["hp"] == 14
    hook = f'{home["hp"]} HP' if clutch else "LAST TAG"
    cuts = []
    def add(kind, role, line, row=home, end=None, label="", speed=1, hold=0, delay=6, minimum=0):
        cuts.append(dict(kind=kind, role=role, line=line, club=row["club"], style=row["style"],
                         source=row["run"] if end is not None else None, end=end, label=label,
                         speed=speed, hold=hold, offset=delay, minimum=minimum))
    line = "Two each. One tag decides it." if close else f"Can {team} get past the house champion?"
    add("hook","Miles",line,end=1183 if pilot else last["frame"]-15,
        label="MATCH POINT   /   0.25x",speed=.25,minimum=80)
    if not short:
        add("ident","Kit","This is the Rivet Agent League.", delay=20,minimum=94)
        add("card","Miles",f"{team} against Crown. Six agents face the same champion. First to three tags.")
    if short:
        add("replay","Kit",f"{team} runs straight at the champion. Watch the finish.",
            end=home["scores"][0]["frame"]+3, label="EARLIER   /   HALF SPEED",speed=.5)
    else:
        for j,e in enumerate(home["scores"][:-1]):
            a,b = e["score"]
            who = team if e["side"] == 0 else "Crown"
            calls = [f"Here we go in Twin Yards. {who} strikes first!",
                     f"{who} answers back! One apiece." if a==b else f"Two in a row for {who}!",
                     f"That puts {who} one tag away." if max(a,b)==2 else f"{who} is on the board.",
                     f"{who} brings it level. Two all!"]
            call = calls[j]
            if j==2 and min(a,b)==1 and home["scores"][1]["score"] != [1,1]:
                call = f"{who} pulls one back. We've got a game!"
            add("play","Miles",call,end=e["frame"]+12,label="TWIN YARDS",hold=8,minimum=100)
            if pilot and j==2:
                cuts[-1].update(speed=.25,label="TWIN YARDS   /   0.25x",end=632)
            if j==0:
                line = ("See that dash? Foundry closes the gap before Crown can get away."
                        if home["run"]=="opening-foundry" else
                        "Watch the corners here. You only need a sliver of daylight.")
                add("replay","Kit",line,end=e["frame"]+5,label="REPLAY   /   HALF SPEED",speed=.5,hold=8)
    if pilot:
        add("play","Miles","Crown lands a hit. Foundry's down to fourteen!",end=1295,
            label="MATCH POINT   /   0.25x",speed=.25,hold=29,minimum=105)
    else:
        add("play","Miles","Last exchange. Who gets there first?",end=last["frame"],
            label="MATCH POINT",minimum=106,hold=6)
    result = f"{winner} takes it! " + ("Three to two!" if close else "That's the match!")
    add("score","Miles",result,minimum=73,delay=1)
    if clutch:
        analysis = f"{home['hp']} health left. A shot, then the fist. That's a finish!"
    elif home["punch"]:
        analysis = "Look at the finish. Right up close, and it's the fist that settles it."
    else:
        analysis = "Watch the last angle again. At half speed, you can see how little time there is."
    if pilot:
        add("replay","Kit","Freeze it there. Forty damage from the six gun. The fist does the last thirty five!",
            end=1295,label="REPLAY   /   FREEZE",speed=.25,hold=15,minimum=150)
        cuts[-1]["freeze"]=1291
    else:
        add("replay","Kit",analysis,end=last["frame"],label="REPLAY   /   QUARTER SPEED",
            speed=.25,hold=22,minimum=120)
    if not short:
        add("spot","Kit","Six clubs. Six ways to play Firebird. Pick your colours.",minimum=135)
        for r in sorted(rows,key=lambda x:list(rivet.CLUBS).index(x["club"])):
            if r==home:
                continue
            club = r["club"].title()
            a,b = r["tags"],r["against"]
            if r["points"]:
                line = {0:f"{club} with the clean sweep. Three nil!",
                        1:f"{club} gives up just one. Three points in the bag.",
                        2:f"{club} goes the distance. Three two!"}[b]
            else:
                line = {0:f"Crown shuts out {club}.",
                        1:f"{club} gets one, but Crown takes the match.",
                        2:f"Heartbreak for {club}. Crown wins it at the last!"}[a]
            event = r["scores"][-1]
            if r["run"]=="opening-spire" and (a,b)==(1,3):
                # The final exchange is in shadow. Show the one reply instead.
                event = next(e for e in r["scores"] if e["side"] == 0)
                line = "Spire sneaks one back, but Crown wins three to one."
            if r["run"]=="cup-vector" and (a,b,r["hp"])==(3,1,6):
                line = "Vector holds on with six health! Three to one."
            if r["run"]=="cup-fuse" and (a,b)==(3,1):
                line = "Fuse jumps, shoots on the way up, and wins three to one!"
            if r["run"]=="cup-lantern" and (a,b)==(1,3):
                event = r["scores"][0]
                line = "Lantern runs dry in the opener. Crown takes it, three to one."
            if r["run"]=="cup-atlas" and (a,b)==(3,1):
                line = "Down the side lane, Atlas catches Crown at close range. Three to one!"
            add("play","Miles",line,row=r,end=event["frame"],label="ROUNDUP   /   0.25x",
                speed=.25,hold=29,minimum=125)
        top = [r["club"].title() for r in rows if r["rank"]==1]
        desk = (f"{top[0]} heads the table." if len(top)==1 else
                "It's a tie at the top. " + ", ".join(top[:-1])+" and "+top[-1]+" share first place.")
        add("desk","Kit",desk+" Three points for a win, then tag difference breaks the tie.",minimum=210)
    if challenge:
        line = ("Can you beat Crown? Play Firebird from the match page." if short else
                "Your turn. Download Firebird on the match page. Beat Crown, then face Foundry.")
        add("outro","Miles",line,label="BEAT CROWN    /    PLAY FIREBIRD",minimum=126,delay=13)
    else:
        add("outro","Miles","Which club should we follow next?",minimum=85,delay=13)
    return hook, cuts


def plan(cuts, rows):
    start = 0
    for s in cuts:
        wav = sound.speak(s["line"], s["role"])
        s["wav"] = str(wav)
        s["speech"] = math.ceil(sf.info(wav).duration*30)
        if "call_lead" in s:
            approach = min(84, round(s["end"]/s["speed"]))
            s["offset"] = max(0, approach-s["call_lead"])
            s["hold"] = max(26, s["speech"]+s["offset"]+10-approach)
            s["minimum"] = approach+1+s["hold"]
        length = max(s["minimum"], s["offset"]+s["speech"]+10)
        s.update(start=start,length=length)
        start += length
        if not s["source"]:
            continue
        r = next(r for r in rows if r["run"] == s["source"])
        end = min(s["end"],r["frames"]-1)
        first = max(0,end-int((length-s["hold"]-1)*s["speed"]))
        if "freeze" in s:
            first = s["freeze"]-10
            s["pause"] = length-s["hold"]-round((end-first)/s["speed"])-1
        s.update(first=first,end=end)
        def place(n):
            return round((n-first)/s["speed"])+(s.get("pause",0) if n>s.get("freeze",end) else 0)
        s["hits"] = [place(n) for n in r["hits"] if first<=n<=end]
        for e in r["scores"]:
            if first<=e["frame"]<=end:
                s["goal"] = place(e["frame"])
    return cuts


def caption(s, i):
    ratio = (i-s["offset"])/s["speech"]
    if not 0 <= ratio < 1:
        return ""
    words = s["line"].upper().split()
    k = int(ratio*len(words))//4*4
    return " ".join(words[k:k+4])


def frame(s, i, rows, footage, vertical=False):
    row = next(r for r in rows if r["club"]==s["club"])
    score = (row["tags"],row["against"])
    if s["source"]:
        elapsed=i
        if "freeze" in s:
            elapsed -= min(max(0,i-40),s["pause"])
        n = min(s["end"], s["first"]+int(elapsed*s["speed"]))
        with Image.open(footage[s["source"]][n]) as im:
            img = im.convert("RGB")
        score = [0,0]
        for e in row["scores"]:
            if n >= e["frame"]:
                score = e["score"]
        if not vertical:
            img = img.resize((1280,720),Image.Resampling.BILINEAR)
            d = ImageDraw.Draw(img)
            art.bug(d,s["club"],score,"REPLAY" if s["kind"]=="replay" else "FIREBIRD",rival=s.get("rival","crown"))
            w = 40+int(art.font(19,art.MONO).getlength(s["label"]))
            d.rectangle((1255-w,23,1255,62),fill=art.INK)
            d.rectangle((1247,23,1255,62),fill=art.ORANGE)
            art.text(d,(1233,43),s["label"],19,art.BONE,art.MONO,"rm")
            if "freeze" in s and 40 <= i < 40+s["pause"]:
                d.rectangle((35,226,340,439),fill=art.INK)
                art.text(d,(56,257),"FOUNDRY   /   14 HP",24,art.ICE,art.MONO)
                art.text(d,(56,323),"SIXGUN    -40",42)
                if i>40+s["pause"]*.48:
                    art.text(d,(56,390),"FIST         -35",42,art.ORANGE)
            if s["label"].startswith("ROUNDUP") and i>=s.get("goal",s["length"]-29):
                d.rectangle((20,14,256,166),fill=art.INK)
                art.bug(d,s["club"],(row["tags"],row["against"]),"FINAL")
                art.text(d,(138,148),row["style"].upper(),20,art.ICE,art.MONO,"mm")
            elif "goal" in s and i>=s["goal"]:
                d.rectangle((20,130,256,166),fill=art.ORANGE)
                art.text(d,(138,148),"TAG  +1",21,art.INK,art.DISPLAY,"mm")
    elif s["kind"]=="score":
        img=art.base(i/30)
        d=ImageDraw.Draw(img)
        art.lockup(d,53,83,70)
        art.text(d,(1217,113),"FULL TIME",36,art.ICE,art.MONO,"rm")
        for j,c in enumerate((s["club"],s.get("rival","crown"))):
            x=250+780*j
            art.badge(d,x-102,218,204,c)
            art.text(d,(x,502),c.upper(),70,art.COLORS[c],art.DISPLAY,"mm",375)
        art.text(d,(640,330),f"{score[0]}-{score[1]}",184,art.BONE,art.DISPLAY,"mm")
        art.text(d,(640,610),"TWIN YARDS     /     FIREBIRD",25,art.ICE,art.MONO,"mm")
    else:
        img = art.studio(s,i,rows)
        if s["kind"] == "card" and not vertical:
            d=ImageDraw.Draw(img)
            art.text(d,(63,621),"MILES   /   PLAY BY PLAY",20,art.ICE,art.MONO)
            art.text(d,(1217,621),"KIT   /   ANALYSIS",20,art.ICE,art.MONO,"rm")
    if vertical:
        img = art.portrait(img,s,score,i/30,caption(s,i))
    if s["kind"] in ("ident","replay","spot","desk","outro") and i<9:
        d=ImageDraw.Draw(img)
        x=int(img.width*(i/8)*1.4)
        for offset,color in [(0,art.ORANGE),(-85,art.BONE)]:
            a=x+offset
            art.poly(d,[(a,0),(a+68,0),(a-152,img.height),(a-220,img.height)],color)
    return img


def tc(n):
    ms = int(n*1000/30)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def render(dest, scenes, rows, footage, vertical, draw=frame):
    stem = "short-9x16" if vertical else "episode"
    save(dest/(stem+".json"),scenes)
    subs = []
    for i,s in enumerate(scenes):
        start=s["start"]+s["offset"]
        subs.append(f"{i+1}\n{tc(start)} --> {tc(start+s['speech'])}\n{s['role']}: {s['line']}\n")
    (dest/(stem+".srt")).write_text("\n".join(subs),encoding="utf8")
    wav = dest/(stem+".wav")
    sound.mix(scenes, wav)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
         "-s","720x1280" if vertical else "1280x720","-r","30","-i","-","-i",str(wav),
         "-vf","scale=1080:1920:flags=lanczos" if vertical else "scale=1920:1080:flags=lanczos",
         "-af","loudnorm=I=-14:TP=-1.7:LRA=8","-ar","48000","-c:a","aac","-b:a","192k",
         "-c:v","libx264","-pix_fmt","yuv420p","-threads","4","-preset","veryfast","-crf","17",
         "-movflags","+faststart",str(dest/(stem+".mp4"))]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for s in scenes:
            print(stem,s["kind"],s["club"],s["line"],flush=True)
            for i in range(s["length"]):
                proc.stdin.write(draw(s,i,rows,footage,vertical).tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Encode failed")
    if not vertical:
        for s in scenes:
            if s["kind"] in ("ident","spot"):
                subprocess.run(["ffmpeg","-loglevel","error","-y","-ss",str(s["start"]/30),
                    "-i",str(dest/"episode.mp4"),"-t",str(s["length"]/30),"-pix_fmt","yuv420p",
                    "-c:v","libx264","-threads","3","-crf","16","-c:a","aac","-movflags","+faststart",
                    str(dest/(s["kind"]+".mp4"))],check=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("day",type=rivet.name)
    p.add_argument("--feature",choices=rivet.CLUBS,default="foundry")
    p.add_argument("--stills",action="store_true")
    p.add_argument("--format",choices=["both","full","short"],default="both")
    args=p.parse_args()
    dest=rivet.OUT/args.day
    table=agent.read(dest/"table.json")
    verified = rivet.rank([dict(r) for r in table["rows"]])
    if verified != table["rows"] or table["complete"] != (len(verified)==len(rivet.CLUBS)):
        raise ValueError("Invalid standings")
    if not args.stills and not table["complete"] and args.format != "short":
        p.error("Freeze a complete table before producing a matchday")
    footage={}
    rows=[]
    for r in table["rows"]:
        row,footage[r["run"]]=broadcast_record(r)
        rows.append(row)
    save(dest/"ground.json",rows)
    feature=next(r for r in rows if r["club"]==args.feature)
    challenge=rivet_pack.offer(dest)
    hook,cuts=story(rows,args.feature,challenge=challenge)
    src=footage[feature["run"]][1177 if feature["run"]=="opening-foundry"
                                else feature["scores"][0]["frame"]-3]
    with Image.open(src) as im:
        art.brand(dest,im.convert("RGB"),args.feature,hook)
    title=(f"{feature['hp']} HP and one punch left" if hook.endswith("HP") else
           f"Can {args.feature.title()} beat the Champion AI?")
    invitation="Download Firebird on the local match page. Beat Crown, then face Foundry." if challenge else "Which club should we follow next?"
    save(dest/"upload.json",dict(title=title+" | Firebird • Rivet Agent League",visibility="private",
        pinned_comment=invitation, challenge=challenge["id"] if challenge else None,
        description=invitation+"\n\nSix scripted AI clubs face Firebird's Champion bot in Twin Yards. First to three tags. "
        "Which club do you want to follow next?\n\nRecorded in Unreal Engine. AI voices call actual match footage. "
        "Broadcast music and effects added in post. Agents use target angles and pause between inputs.",
        tags=["Firebird","AI gaming","Rivet Agent League","Unreal Engine","agent tournament"]))
    for vertical in (False,True):
        if (args.format=="full" and vertical) or (args.format=="short" and not vertical):
            continue
        _,scenes=story(rows,args.feature,vertical,challenge)
        plan(scenes,rows)
        if args.stills:
            w,h=(180,320) if vertical else (384,216)
            cols=5 if vertical else 3
            board=Image.new("RGB",(w*cols,h*math.ceil(len(scenes)/cols)),art.INK)
            for k,s in enumerate(scenes):
                im=frame(s,int(s["length"]*.52),rows,footage,vertical)
                board.paste(im.resize((w,h)),(w*(k%cols),h*(k//cols)))
            board.save(dest/("short-board.jpg" if vertical else "board.jpg"),quality=92)
        else:
            render(dest,scenes,rows,footage,vertical)


if __name__=="__main__":
    main()
