"""Assemble an offline RIVET season and verify the champion challenge."""
import argparse
import json
from pathlib import Path
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from PIL import Image,ImageDraw
import rivet
import rivet_art as art
import rivet_pack as pack
import rivet_season as league


def game(dest,report,package,reuse):
    build=report["build"]
    champions=report["champions"]
    if reuse:
        challenge=league.read(dest/"challenge.json")
        if pack.digest(dest/pack.ARCHIVE)!=challenge["sha256"]:
            raise ValueError("Game archive changed")
    else:
        if league.package_id(package)!=build:
            raise ValueError("Season and game build differ")
        challenge=pack.pack(package,dest,champions)
    if challenge["opponent"]!=champions or challenge["build"]!=build or challenge["audience"]!="local":
        raise ValueError("Incorrect champion challenge")
    with zipfile.ZipFile(dest/pack.ARCHIVE) as z:
        for name,cmd in pack.champion_launchers(champions).items():
            if z.read(name)!=cmd.encode():
                raise ValueError("Challenge shortcut disagrees with the season")
    return challenge


def page(dest,report,challenge):
    import rivet_week
    for w in report["weeks"]:
        week=dest/f"week-{w['week']}"
        verdict=league.read(week/"verify/media_verdict.json")
        if not verdict["passed"] or pack.digest(week/"episode.mp4")!=verdict["sha256"]:
            raise ValueError(f"Unverified episode {week}")
        actual=league.read(week/"episode.json")
        expected=rivet_week.story(dest.parent,w)
        if len(actual)!=len(expected) or any(any(a[k]!=b[k] for k in b) for a,b in zip(actual,expected)):
            raise ValueError(f"Episode disagrees with the week's records {week}")
        for asset in ["episode.srt","thumbnail.jpg","upload.json"]:
            if not (week/asset).stat().st_size:
                raise ValueError(f"Missing {asset}")
    for name in [*rivet.CLUBS,"mark"]:
        image=Image.new("RGBA",(140,140))
        draw=ImageDraw.Draw(image)
        if name=="mark":
            art.mark(draw,4,8,132)
        else:
            art.badge(draw,4,4,132,name)
        image.save(dest/f"{name}.png")
    html=Path(__file__).with_name("rivet_season.html").read_text(encoding="utf8")
    launch=" or ".join(pack.champion_launchers(report["champions"]))
    html=(html.replace("__DATA__",json.dumps(report).replace("<","\\u003c"))
          .replace("__COLORS__",json.dumps(art.COLORS)).replace("__BUILD__",report["build"])
          .replace("__SIZE__",f"{challenge['size']/1e9:.2f}").replace("__COMMAND__",launch))
    league.write(dest/"season.json",report)
    (dest/"index.html").write_text(html,encoding="utf8")
    print(dest/"index.html")


def bundle(dest):
    target=dest.parent/"RIVET-Season.zip"
    temp=target.with_suffix(".zip.part")
    files=["index.html","mark.png","challenge.json","season.json",pack.ARCHIVE]
    files.extend(c+".png" for c in rivet.CLUBS)
    files.extend(f"week-{n}/{asset}" for n in range(1,6)
                 for asset in ("thumbnail.jpg","episode.mp4","episode.srt","upload.json"))
    with zipfile.ZipFile(temp,"w",allowZip64=True) as z:
        for name in files:
            z.write(dest/name,name)
    with zipfile.ZipFile(temp) as z:
        if z.testzip():
            raise ValueError("Season archive failed verification")
    temp.replace(target)
    print(target)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("package",type=Path)
    p.add_argument("--game-only",action="store_true")
    p.add_argument("--reuse-game",action="store_true")
    p.add_argument("--bundle",action="store_true")
    args=p.parse_args()
    root=args.root.resolve()
    report=league.report(root)
    league.write(root/"season.json",report)
    dest=root/"watch"
    challenge=game(dest,report,args.package.resolve(),args.reuse_game)
    print(challenge,flush=True)
    if not args.game_only:
        page(dest,report,challenge)
        if args.bundle:
            bundle(dest)
