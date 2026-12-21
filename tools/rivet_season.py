"""RIVET double round robin. Each week has six legs and one preselected camera."""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rivet
import rivet_duel
import rivet_pack
import rivet_recap


def schedule():
    # First pair each week gets the camera for the first leg.
    weeks = [
        "foundry spire atlas lantern vector fuse",
        "atlas vector foundry lantern spire fuse",
        "fuse foundry spire atlas lantern vector",
        "lantern spire foundry vector fuse atlas",
        "vector spire foundry atlas lantern fuse",
    ]
    for week, line in enumerate(weeks, 1):
        clubs = line.split()
        for i in range(0, 6, 2):
            a, b = clubs[i:i+2]
            for leg, (left, right) in enumerate(((a,b),(b,a)),1):
                yield dict(id=f"w{week}-{i//2+1}-{leg}", week=week, left=left, right=right,
                           film=i==0 and leg==1)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def write(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2), encoding="utf8")
    temp.replace(path)


def package_id(package):
    exe = rivet_pack.digest(package/rivet_pack.BINARY)
    assets = rivet_pack.digest(package/"Firebird/Content/Paks/Firebird-Windows.ucas")
    import hashlib
    key = hashlib.sha256((exe+assets).encode()).hexdigest()[:16]
    if f"Build id: {key}" not in (package/"BUILD-INFO.txt").read_text():
        raise ValueError("Package does not match its build ID")
    return key


def verify(leg, fixture):
    result = read(leg/"result.json")
    a,b = rivet_duel.check(result,fixture["left"],fixture["right"])
    log = (leg/"match.log").read_text(errors="replace")
    saved = list((leg/"profile/Saved/Rivet").glob("*.json"))
    traces = re.findall(r"RIVET_RESULT (\{[^\r\n]+\})", log)
    if len(saved)!=1 or read(saved[0])!=result or len(traces)!=1 or json.loads(traces[0])!=result:
        raise ValueError(f"{leg}: receipts disagree")
    tags=result["tags"]
    if re.findall(r"RIVET_TAG frame=\d+ tags=([12]+)",log)!=[tags[:i+1] for i in range(len(tags))]:
        raise ValueError(f"{leg}: missing or mismatched tags")
    if any(f"RIVET_INPUT seat={seat} " not in log for seat in (0,1)) or re.search(r"RIVET_INPUT .*seen=0 .*fire=1",log):
        raise ValueError(f"{leg}: invalid input trace")
    if fixture["film"]:
        rivet_recap.cut(leg)
    return dict(**fixture, score=[a,b],tags=tags,seconds=result["seconds"],attempt=leg.name)


def completed(root,fixture):
    folder=root/"matches"/fixture["id"]
    for leg in sorted(folder.glob("try-*")):
        if (leg/"result.json").exists():
            return verify(leg,fixture)
        log=leg/"match.log"
        if log.exists() and "RIVET_RESULT " in log.read_text(errors="replace"):
            raise ValueError(f"Recover the completed match from {log} before resuming")
    return None


def standings(games):
    table={club:dict(club=club,wins=0,losses=0,points=0,scored=0,against=0,diff=0,form="")
           for club in rivet.CLUBS}
    for game in games:
        for seat,club in enumerate([game["left"],game["right"]]):
            row=table[club]
            a,b=game["score"][seat],game["score"][1-seat]
            row["scored"]+=a
            row["against"]+=b
            row["diff"]+=a-b
            row["wins" if a>b else "losses"]+=1
            row["points"]+=3 if a>b else 0
            row["form"]+="W" if a>b else "L"
    def order(row):
        return row["points"],row["diff"],row["scored"]
    rows=sorted(table.values(),key=order,reverse=True)
    for i,row in enumerate(rows):
        row["rank"]=rows[i-1]["rank"] if i and order(rows[i-1])==order(row) else i+1
    return rows


def rivalries(games,table=()):
    pairs={}
    for g in games:
        clubs=tuple(sorted([g["left"],g["right"]]))
        pair=pairs.setdefault(clubs,dict(clubs=list(clubs),wins=[0,0],tags=[0,0],deciders=0,ids=[]))
        pair["ids"].append(g["id"])
        for i,c in enumerate(clubs):
            n=g["score"][int(g["right"]==c)]
            pair["wins"][i]+=int(n==3)
            pair["tags"][i]+=n
        pair["deciders"]+=int(len(g["tags"])==5)
    rank={row["club"]:row["rank"] for row in table}
    return sorted(pairs.values(),key=lambda r:(r["wins"]!=[1,1],-r["deciders"],
                  abs(r["tags"][0]-r["tags"][1]),
                  min(rank.get(c,7) for c in r["clubs"]),r["clubs"]))


def report(root,through=5):
    manifest=read(root/"schedule.json")
    fixtures=manifest["fixtures"]
    expected=list(schedule())
    if not any(f["film"] for f in fixtures):
        for f in expected:
            f["film"]=False
    if fixtures!=expected or manifest["format"]!=1 or not 1<=through<=5:
        raise ValueError("Unexpected calendar")
    games=[]
    weeks=[]
    for week in range(1,through+1):
        slate=[]
        for fixture in fixtures:
            if fixture["week"]!=week:
                continue
            leg=completed(root,fixture)
            if leg is None:
                raise ValueError("Incomplete match "+fixture["id"])
            slate.append(leg)
        games.extend(slate)
        table=standings(games)
        weeks.append(dict(week=week,games=slate,table=table,rivals=rivalries(slate,table)))
    first=sum(g["score"][0]==3 for g in games)
    champs=[r["club"] for r in weeks[-1]["table"] if r["rank"]==1] if through==5 else []
    return dict(season=root.name,build=manifest["build"],weeks=weeks,champions=champs,
                rivalries=rivalries(games,table),seatWins=[first,len(games)-first],
                deciders=sum(len(g["tags"])==5 for g in games))


def run(root,package,lane,tactical=False):
    root.mkdir(parents=True,exist_ok=True)
    fixtures=list(schedule())
    if tactical:
        for fixture in fixtures:
            fixture["film"]=False
    manifest=dict(format=1,build=package_id(package),fixtures=fixtures)
    path=root/"schedule.json"
    if not path.exists():
        write(path,manifest)
    if read(path)!=manifest:
        raise ValueError("Schedule or build changed. Use a new season folder.")
    for fixture in manifest["fixtures"]:
        if lane!="all" and (lane=="tv")!=fixture["film"]:
            continue
        if completed(root,fixture):
            continue
        folder=root/"matches"/fixture["id"]
        leg=folder/f"try-{len(list(folder.glob('try-*')))+1:03}"
        print(fixture["id"], leg.name, flush=True)
        try:
            rivet_duel.run(package,fixture["left"],fixture["right"],leg,
                           900 if fixture["film"] else 150,fixture["film"])
        except TimeoutError as exc:
            print(exc,flush=True)
            continue
        verify(leg,fixture)
    if any(not completed(root,f) for f in manifest["fixtures"]
           if lane=="all" or (lane=="tv")==f["film"]):
        raise SystemExit("Incomplete fixtures. Resume with the same command.")
    if lane=="all":
        write(root/"season.json",report(root))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("package",type=Path)
    p.add_argument("--lane",choices=["tv","field","all"],default="all")
    p.add_argument("--tactical",action="store_true",help="Record both positions with no GPU camera")
    p.add_argument("--report-only",action="store_true")
    args=p.parse_args()
    if args.report_only:
        if package_id(args.package)!=read(args.root/"schedule.json")["build"]:
            p.error("Build changed")
        write(args.root/"season.json",report(args.root))
    else:
        run(args.root.resolve(),args.package.resolve(),args.lane,args.tactical)
