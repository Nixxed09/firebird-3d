"""Call real tags from one filmed head-to-head, retaining single-seat perspective."""
import argparse
import json
import math
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import rivet
import rivet_duel


def finishes(log, tags):
    """Map the recorded death positions to tag order, in horizontal metres."""
    hits = re.findall(r"FB_EVENT death P([12]) at \((-?\d+), (-?\d+)\) from \((-?\d+), (-?\d+)\)", log)
    if len(hits) != len(tags) or any(dead == tag for (dead,*_), tag in zip(hits,tags)):
        return []
    return [round(math.hypot(int(x)-int(a),int(y)-int(b))/100,1)
            for _,x,y,a,b in hits]


def cut(folder):
    result=json.loads((folder/"result.json").read_text())
    left,right=result["left"].lower(),result["right"].lower()
    if left not in rivet.CLUBS or right not in rivet.CLUBS or left==right:
        raise ValueError("Expected two different RIVET clubs")
    a,b=rivet_duel.check(result,left,right)
    log=(folder/"match.log").read_text(errors="replace")
    events=re.findall(r"RIVET_TAG frame=(\d+) tags=([12]+)",log)
    tags=result["tags"]
    if [t for _,t in events] != [tags[:i+1] for i in range(len(tags))]:
        raise ValueError("Score trace is incomplete")
    images=sorted((folder/"profile/Saved/Rivet/film").glob("*.png"))
    if not images:
        raise ValueError("Record with --film")
    first=int(images[0].stem)
    if any(int(p.stem)!=first+i for i,p in enumerate(images)):
        raise ValueError("Missing game frames")
    row=dict(run="duel",club=left,tags=a,against=b,hits=[],scores=[],frames=len(images))
    scenes=[]
    def add(kind, line, end=None):
        scenes.append(dict(kind=kind,club=left,rival=right,style=rivet.CLUBS[left],
            opposition=rivet.CLUBS[right].upper()+" AGENT",line=line,
            role="Kit" if kind=="card" else "Miles",source="duel" if end is not None else None,
            end=end,label=left.upper()+" VIEW    /    HALF SPEED",speed=.5,
            offset=8,minimum=105,hold=22))
        if end is not None:
            # "Match point" leads the play. Otherwise the name starts just
            # before the score changes.
            scenes[-1]["call_lead"]=26 if line.startswith("Match point.") else 5
    add("card",f"{left.title()} against {right.title()}. First to three. We're riding with {left.title()}.")
    for index,(frame,seq) in enumerate(events):
        at=int(frame)-first
        if at<0 or at>len(images) or (index and at<=row["scores"][-1]["frame"]):
            raise ValueError("Tag outside recording")
        # A last tag may arrive after the last captured input frame.
        at=min(at,len(images)-1)
        x,y=seq.count("1"),seq.count("2")
        row["scores"].append(dict(frame=at,score=[x,y]))
        scorer=(left if seq[-1]=="1" else right).title()
        if index==0:
            line=f"{scorer} opens the scoring!"
        elif index==len(tags)-1:
            line=f"Match point. {scorer} takes it!"
        elif x==y:
            line=f"{scorer} pulls level!"
        elif max(x,y)==2 and seq.count(seq[-1])==2:
            line=f"{scorer} moves within a tag of victory."
        else:
            line=f"{scorer} gets one back!"
        add("play",line,at)
    words=["nil","one","two","three"]
    add("score",f"{scorer} wins, three to {words[min(a,b)]}.")
    return row,scenes,images


if __name__=="__main__":
    import rivet_show as show
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("leg",type=Path)
    args=p.parse_args()
    row,scenes,images=cut(args.leg)
    show.plan(scenes,[row])
    show.render(args.leg,scenes,[row],{"duel":images},False)
