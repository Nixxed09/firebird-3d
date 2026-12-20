"""Review room. Reuse Applied AI Daily's main episode verification without invoking its publisher."""
from pathlib import Path
import argparse
from functools import partial
import html
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import agent
import rivet
import rivet_pack
engine = Path(os.environ.get("TE_CODE_ROOT", "D:/TE-Code")) / "video-engine"
# Load just the file checker. Do not import the newsroom's publishing pipeline
# or leave its adjacent select.py on the import path.
import importlib.util
spec = importlib.util.spec_from_file_location("rivet_media_verify", engine/"src/pipelines/applied_ai/media_verify.py")
qc = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = qc
spec.loader.exec_module(qc)


def aligned(expected, heard):
    # The desk says "three two", Whisper often writes "3-2".
    units = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
    tens = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()
    def speak_number(match):
        n = int(match[0])
        if n < 20:
            return units[n]
        if n >= 100:
            return match[0]
        return tens[n//10] + (" "+units[n%10] if n%10 else "")
    def normalize(text):
        return re.sub(r"\b\d+\b", speak_number, text.lower())
    a,b = normalize(expected),normalize(heard)
    def numbers(text):
        return [w for w in qc.words(text) if w in units+tens or w.isdigit()]
    if numbers(a)!=numbers(b):
        raise ValueError("Spoken numbers differ from the script")
    return qc.word_coverage(a,b)[0]


def vertical(dest, stem, expected, texts):
    path=dest/(stem+".mp4")
    data=qc.probe(path)
    v=next(s for s in data["streams"] if s["codec_type"]=="video")
    a=next(s for s in data["streams"] if s["codec_type"]=="audio")
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(path),"-f","null","-"],check=True)
    out=dest/"verify-short"
    out.mkdir(exist_ok=True)
    transcript,_,_=qc.transcribe(path,out,device="cpu")
    coverage=aligned(texts,transcript)
    loud=qc.loudness(path)
    passed=((v["codec_name"],v["width"],v["height"],a["codec_name"])==("h264",1080,1920,"aac")
            and abs(float(data["format"]["duration"])-expected)<.1
            and qc.LOUDNESS_RANGE[0]<=loud["lufs"]<=qc.LOUDNESS_RANGE[1]
            and coverage>=qc.MIN_WORD_COVERAGE)
    result=dict(passed=passed,sha256=qc.sha256(path),duration=expected,coverage=coverage,**loud)
    (out/"check.json").write_text(json.dumps(result,indent=2))
    print(result)
    return passed


def review(dest,stem):
    scenes=agent.read(dest/(stem+".json"))
    words=" ".join(s["line"] for s in scenes)
    duration=sum(s["length"] for s in scenes)/30
    if stem=="short-9x16":
        return vertical(dest,stem,duration,words)
    result=qc.verify(dest/"episode.mp4",words,dest/"verify",expected_duration=duration,
                     frame_times=[(s["start"]+.66*s["length"])/30 for s in scenes],
                     transcriber=partial(qc.transcribe,device="cpu"),narration_checker=aligned)
    for check in result.checks:
        print(check.name,check.passed,check.detail)
    return result.passed


def challenge_panel(offer):
    return """<section class="challenge"><style>
.challenge{margin:1rem 0 2rem;border-left:5px solid #ff5727;background:#102539;padding:1.25rem}
.challenge h2{margin:.2rem 0 .6rem}.challenge p{margin:.65rem 0}
.challenge a{display:inline-block;background:#ff602d;color:#09131e;font-weight:800;text-decoration:none;padding:.8rem 1rem}
.challenge a:hover,.challenge a:focus{background:#7ae1fe}
.challenge small{color:#86ceed;display:block;margin-top:.6rem}
.challenge input{max-width:100%}.challenge output{display:block;color:#7ae1fe;margin:.8rem 0}
</style><h2>YOUR TURN. BEAT CROWN.</h2>
<p>Take Foundry's place in Twin Yards. First to three tags wins.</p>
<a href="Firebird-Rivet-Windows.zip" download>Download Firebird for Windows ↓</a>
<small>LOCAL PLAYTEST &nbsp; / &nbsp; __SIZE__ GB &nbsp; / &nbsp; BUILD __BUILD__</small>
<p>Extract the whole ZIP. Open <b>Beat Crown.cmd</b> to face Champion or
<b>Face Foundry.cmd</b> to fight the club. Press R or A to play again.</p>
<details><summary>Already extracted? Choose any club or watch a match</summary>
<p>Open <b>Play Firebird.cmd</b>. Select Play → Duel → Twin Yards (Day).
Highlight RIVET Duel. Choose a club with left or right, then press Enter or A.
For a new agent match, open <b>Watch Foundry vs Spire.cmd</b>.</p>
<p>This edition adapts the recorded strategies for real time and adds a courtyard patrol.
The episode used an earlier build.</p></details>
<details><summary>See your score here</summary>
<p>Choose a match file from Firebird → Saved → Rivet. Your result stays on this device and counts separately from league points.</p>
<input aria-label="Local match result" id="receipt" type="file" accept=".json"><output id="score" aria-live="polite"></output>
</details></section>
<script>document.querySelector('#receipt').onchange=async e=>{
 const out=document.querySelector('#score'),f=e.target.files[0];if(!f)return;
 try{
 if(f.size>4096)throw Error();
 const r=JSON.parse(await f.text()),t=r.tags;
 if(r.format!==1||r.policy!=='rivet-rt2'||r.map!=='L_TownTwinDay'||r.left!=='YOU'||
 !['CROWN','FOUNDRY','SPIRE','LANTERN','FUSE','ATLAS','VECTOR'].includes(r.right)||
 typeof t!=='string'||!/^[12]{3,5}$/.test(t)||Number(t.at(-1))!==r.winner)throw Error();
 const a=t.split('1').length-1,b=t.length-a;
 if(Math.max(a,b)!==3||(a>b?1:2)!==r.winner)throw Error();
 out.textContent='YOU  '+a+' – '+b+'  '+r.right+'    /    '+(a>b?'Victory':'Try again');
 }catch{out.textContent='Choose a completed player duel from this edition.'}
}</script>""".replace("__SIZE__",f"{offer['size']/1e9:.2f}").replace("__BUILD__",html.escape(offer['build']))


def attach_recap(dest, leg):
    import rivet_recap
    _, scenes, _ = rivet_recap.cut(leg)
    cuts = agent.read(leg/"episode.json")
    keys = ("club","rival","line","end")
    if [[s[k] for k in keys] for s in scenes] != [[s[k] for k in keys] for s in cuts]:
        raise ValueError("Recap does not match the recorded fixture")
    if not review(leg, "episode"):
        raise ValueError("Recap failed media review")
    for ext in ("mp4","srt"):
        shutil.copyfile(leg/("episode."+ext), dest/("derby."+ext))
    record=agent.read(leg/"result.json")
    record["metres"]=rivet_recap.finishes((leg/"match.log").read_text(errors="replace"),record["tags"])
    (dest/"derby.json").write_text(json.dumps(record,indent=2))


def page(dest):
    upload=agent.read(dest/"upload.json")
    offer=rivet_pack.offer(dest)
    if upload.get("challenge") and (not offer or upload["challenge"]!=offer["id"]):
        raise ValueError("Challenge edition lacks its verified game. Restore the ZIP or recut the pilot.")
    play=""
    if offer:
        play=challenge_panel(offer)
    derby=""
    if (dest/"derby.json").exists():
        import rivet_duel
        record=agent.read(dest/"derby.json")
        left,right=record["left"].lower(),record["right"].lower()
        rivet_duel.check(record,left,right)
        if left not in rivet.CLUBS or right not in rivet.CLUBS or left==right:
            raise ValueError("Invalid club names")
        derby=f"""<h2>{left.upper()} vs {right.upper()}</h2>
<p>Head-to-head in Twin Yards. All the tags from {left.title()}'s point of view, at half speed.</p>
<video controls playsinline preload="metadata" src="derby.mp4"></video>
<nav><a href="derby.mp4">Match highlights</a><a href="derby.srt">Captions</a>
<a href="derby.json">Match result</a></nav>"""
        if record.get("metres") and len(record["metres"])==len(record["tags"]):
            plays=[]
            for n,(tag, distance) in enumerate(zip(record["tags"],record["metres"]),1):
                seq=record["tags"][:n]
                scorer=left if tag=="1" else right
                plays.append(f'<tr><td>{n}</td><th>{scorer.title()}</th><td>{float(distance):.1f} m</td>'
                             f'<td>{seq.count("1")} – {seq.count("2")}</td></tr>')
            derby+=('<details><summary>How far away was each finish?</summary>'
                    '<p>Ground distance between the two players at the tag. Scores follow the order on screen.</p>'
                    '<table><thead><tr><th>#</th><th>Scorer</th><th>Range</th><th>Score</th></tr></thead>'
                    '<tbody>'+"".join(plays)+'</tbody></table></details>')
    rows=agent.read(dest/"ground.json")
    cuts=agent.read(dest/"episode.json")
    tr=[]
    for r in rows:
        tr.append(f'<tr><td>{r["rank"]}</td><th>{r["club"].title()}</th><td>{r["style"]}</td>'
                  f'<td>{r["tags"]} – {r["against"]}</td><td>{r["points"]}</td></tr>')
    chapters=[]
    for s in cuts:
        if s["kind"] not in ("card","spot","desk","replay","outro") and not s["label"].startswith("ROUNDUP"):
            continue
        sec=s["start"]//30
        what = {"card":"The matchup","spot":"Club spot","desk":"Standings","replay":"Final tag" if "freeze" in s else "Replay","outro":"Outro"}.get(
            s["kind"],s["club"].title())
        chapters.append(f'<button data-t="{s["start"]/30}">{sec//60}:{sec%60:02} &nbsp;{what}</button>')
    script=html.escape((dest/"episode.srt").read_text(encoding="utf8"))
    title=html.escape(upload["title"])
    layout="""<!DOCTYPE html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rivet Agent League | Firebird</title>
<style>
*{box-sizing:border-box}body{background:#09131e;color:#fff5dc;font:17px/1.45 Bahnschrift,system-ui;margin:0 auto;max-width:1480px;padding:3vw}
header,.flex,.links,nav{display:flex;align-items:center;gap:1rem;flex-wrap:wrap}
header{border-bottom:1px solid #436071;padding-bottom:.9rem;margin-bottom:2rem;font:700 16px Consolas,monospace;letter-spacing:.12em;color:#7ae1fe}
header img{width:55px}header span{margin-left:auto}h1,h2{font:normal clamp(2rem,4vw,3.8rem)/1 Impact,sans-serif;letter-spacing:.01em;margin:.3em 0 .4em}
h2{font-size:2rem;margin-top:1em}main{display:grid;grid-template-columns:minmax(0,3.25fr) minmax(0,1fr);align-items:start;gap:2rem}
video{display:block;background:black;width:100%;aspect-ratio:16/9}aside video{aspect-ratio:9/16}
aside{border-top:4px solid #ff5727}aside h2{margin:.55em 0}article,aside{min-width:0}
a{color:#7ae1fe}nav{gap:.45rem;margin:1rem 0}
button{background:#182e40;color:#fff5dc;border:1px solid #325065;font:14px Bahnschrift,system-ui;padding:.6rem .8rem;cursor:pointer}
button:hover,button:focus{background:#ff5727;color:#09131e}
table{width:100%;border-collapse:collapse;text-align:left}td,th{padding:.52rem .3rem;border-bottom:1px solid #2c4251}td:last-child{color:#7ae1fe}
details{margin-top:1.4rem}summary{cursor:pointer;color:#ff8359}pre{white-space:pre-wrap;font-size:14px}
p{color:#bfd1dc}footer{border-top:1px solid #436071;margin-top:2.5rem;padding:2rem 0}
@media(max-width:740px){main{grid-template-columns:1fr}aside{width:min(100%,370px)}body{padding:5vw;font-size:15px}header span{margin-left:0}header{font-size:13px}}
</style>
<header><img src="avatar.png" alt="">RIVET &nbsp; / &nbsp; AGENT LEAGUE<span>FIREBIRD &nbsp; / &nbsp; TWIN YARDS</span></header>
<main><article><video id="match" controls playsinline preload="metadata" poster="thumbnail.jpg" src="episode.mp4"></video>
__PLAY__<h1>__TITLE__</h1><nav>__CHAPTERS__</nav>
<p>Miles calls the match. Kit breaks down the replay. Six scripted agents each take on Crown, Firebird's Champion AI. The first to three tags wins.</p>
<div class="links"><a href="episode.mp4">Episode</a><a href="episode.srt">Captions</a><a href="ident.mp4">Intro</a><a href="spot.mp4">House spot</a><a href="upload.json">YouTube copy</a></div>
<details><summary>Reveal the results</summary>
<table><thead><tr><th>Rank</th><th>Club</th><th>Style</th><th>Tags</th><th>Pts</th></tr></thead>__ROWS__</table>
<p>Three points for a win. Ties go to tag difference, then tags scored. Equal records share the same rank.</p>
<a href="ground.json">Match events and playtest findings</a></details>
<details><summary>Commentary and timing</summary><pre>__SCRIPT__</pre></details>
__DERBY__
</article><aside><h2>THE SHORT</h2><video controls playsinline preload="metadata" src="short-9x16.mp4"></video>
<nav><a href="short-9x16.mp4">Vertical cut</a><a href="short-9x16.srt">Captions</a></nav></aside></main>
<footer><div class="links"><a href="avatar.png">Channel icon</a><a href="banner.png">Channel banner</a><a href="thumbnail.jpg">Thumbnail</a></div>
<p>Local screening copy. Captured in Unreal at 30 simulation frames per second with pauses between decisions omitted. The agents use contact angles. Voices are synthetic. Music and effects were added in the edit.</p></footer>
<script>const vid=document.getElementById('match');for(const b of document.querySelectorAll('button'))b.onclick=()=>{vid.currentTime=Number(b.dataset.t);vid.play()};
for(const v of document.querySelectorAll('video'))v.onplay=()=>{for(const other of document.querySelectorAll('video'))if(other!==v)other.pause()}</script></html>"""
    (dest/"index.html").write_text(layout.replace("__PLAY__",play).replace("__DERBY__",derby).replace("__TITLE__",title).replace("__ROWS__","".join(tr))
                                 .replace("__CHAPTERS__","".join(chapters)).replace("__SCRIPT__",script),encoding="utf8")


def bundle(dest):
    # Only the portable screening files. Keep working audio, local paths
    # in edit decisions, raw frames and model files out of the handoff.
    target = dest.parent / f"RIVET-{dest.name}.zip"
    files = ("index.html", "episode.mp4", "episode.srt", "short-9x16.mp4",
             "short-9x16.srt", "ident.mp4", "spot.mp4", "avatar.png",
             "banner.png", "thumbnail.jpg", "upload.json", "ground.json", "table.json")
    if rivet_pack.offer(dest):
        files += ("challenge.json",rivet_pack.ARCHIVE)
    if (dest/"derby.json").exists():
        files += ("derby.json","derby.mp4","derby.srt")
    temp = target.with_suffix(".zip.part")
    with zipfile.ZipFile(temp, "w") as archive:
        for name in files:
            archive.write(dest/name, name)
    with zipfile.ZipFile(temp) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"Broken archive entry {bad}")
    temp.replace(target)
    print(target)


if __name__=="__main__":
    args=argparse.ArgumentParser()
    args.add_argument("day",type=rivet.name)
    args.add_argument("--only",choices=["episode","short-9x16","page"])
    args.add_argument("--recap",type=Path,help="Verify and add a filmed duel to the screening")
    opt=args.parse_args()
    dest=rivet.OUT/opt.day
    if opt.recap:
        if opt.only not in (None,"page"):
            args.error("--recap needs a page build")
        attach_recap(dest,opt.recap.resolve())
    if opt.only!="short-9x16":
        page(dest)
    if opt.only!="page":
        ok=[review(dest,s) for s in ([opt.only] if opt.only else ["episode","short-9x16"])]
        if not opt.only and all(ok):
            bundle(dest)
        sys.exit(0 if all(ok) else 1)
