"""Make a local illustrated briefing from finished matches. No server or upload."""
import argparse
from html import escape
import json
from pathlib import Path
import re

RUNS = Path(__file__).resolve().parents[1] / "captures/agent"
PLACES = {"L_TownTwinDay": "Twin Yards · Day", "L_TownTwinNight": "Twin Yards · Night",
          "L_LookRoom": "Old Hall", "L_Town": "Golden Town", "L_Skylark": "Skylark"}
RIVALS = {1: "Rookie", 2: "Runner", 3: "Veteran", 4: "Champion"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def events(folder, summary, pictures):
    """Link each score, death or wave change to the closest saved image."""
    previous = read(folder / "state-0.json")
    lines = []
    for turn in range(1, summary["turn"] + 1):
        state = read(folder / f"state-{turn}.json")
        changes = []
        if summary["skill"] and (state["score"], state["rival"]) != (previous["score"], previous["rival"]):
            changes.append(f'{state["score"]}–{state["rival"]}')
        if not summary["skill"] and state["wave"] > previous["wave"]:
            changes.append(f'Wave {state["wave"]}')
        if state["deaths"] > previous["deaths"]:
            changes.append("Down")
        if state["winner"] >= 0:
            changes.append("End")
        if changes:
            closest = min(pictures, key=lambda n: abs(n - turn))
            label = f'{state["seconds"]:.1f}s · {" · ".join(changes)}'
            lines.append(f'<a href="{folder.name}/frame-{closest}.png">{label} <small>Frame {closest}</small></a>')
        previous = state
    return '<div class="events">' + ''.join(lines) + '</div>'


def card(folder):
    s = read(folder / "report.json")
    verdict = folder / "review.json"
    review = read(verdict) if verdict.exists() else None
    mode = "Spark Rush" if s["mode"] == "rush" else s["mode"].title()
    title = f"{mode} · {PLACES.get(s['map'], s['map'])} · {s['driver'].title()}"
    if s["skill"]:
        title += f" vs {RIVALS[s['skill']]}"
    score = f"{s['score']}–{s['rival']}" if s["skill"] else f"{s['releases']} releases"
    outcome = f"{s['outcome'].title()} · {score}"
    lines = [f'<section><header><div><small>{escape(folder.name)}</small><h2>{escape(title)}</h2></div>',
             f'<strong>{escape(outcome)}</strong></header>',
             f'<p>{s["seconds"]:.1f} seconds · {s["turn"]} decisions · {s["deaths"]} {"death" if s["deaths"] == 1 else "deaths"} · '
             f'<a href="{folder.name}/report.json">Match data</a></p>']
    if review:
        lines.append(f'<h3>Rematch? {escape(review["rematch"].capitalize())}</h3>')
        for key in ("highlight", "friction", "next"):
            lines.append(f'<p><b>{key.capitalize()}</b> {escape(review[key])}</p>')
    else:
        lines.append('<p>No rematch decision recorded.</p>')
    pictures = sorted(int(f.stem[6:]) for f in folder.glob("frame-*.png"))
    lines.append(events(folder, s, pictures))
    focus = review["turn"] if review else s["turn"] * .75
    selected = {pictures[0], min(pictures, key=lambda n: abs(n - focus)), pictures[-1]}

    def frame(n):
        state = read(folder / f"state-{n}.json")
        src = f"{folder.name}/frame-{n}.png"
        label = f"Turn {n} · {state['seconds']:.1f}s · {state['hp']:.0f} HP"
        return (f'<figure><a href="{src}"><img loading="lazy" width="960" height="540" '
                f'src="{src}" alt="{label}"></a><figcaption>{label}</figcaption></figure>')

    lines.append('<div class="grid">' + ''.join(frame(n) for n in sorted(selected)) + '</div>')
    lines.append(f'<details><summary>All {len(pictures)} saved frames</summary><div class="grid">')
    lines.extend(frame(n) for n in pictures)
    return ''.join(lines) + '</div></details></section>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+")
    names = parser.parse_args().runs
    if any(not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", name) for name in names):
        parser.error("Use run names only")
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Firebird | Agent playtests</title>
<style>
body{background:#141414;color:#f5eadd;font:16px/1.5 system-ui;margin:4vw auto;padding:0 5%;max-width:1280px}
h1,h2,h3,p{margin:0 0 .6rem}h1{font:clamp(2rem,5vw,4rem) Georgia,serif}
small,b,strong,a,summary{color:#f3bb74}small{text-transform:uppercase;letter-spacing:.14em}
.events{display:flex;flex-wrap:wrap;gap:.75rem;margin-top:1.2rem}
.events a{padding:.4em .8em;background:#28211e;border-left:2px solid #bc7732;text-decoration:none}
.events small{display:block;font-size:.68em;color:#cdbca9}
b{margin-right:.6em}section{border-top:1px solid #60452d;margin-top:2.5rem;padding-top:1.5rem}
header{display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap}
strong{font-size:1.38rem}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:1rem}
img{width:100%;height:auto;display:block}figure{margin:1rem 0 0}figcaption{color:#cdbca9;font-size:.9rem}
summary{cursor:pointer;margin-top:1rem}a:focus,img:hover{outline:2px solid #f3bb74}
</style><main><small>Firebird / Unreal Engine 5.8</small><h1>Agent playtests</h1>
<p>Interactive rounds pause between decisions. The scripted brawler and marksman use the same controls.
All matches are silent and include target angles. Times use the game clock.
Select a score or event to see the closest saved frame.</p>"""
    out = RUNS / f"{names[0]}-recap.html"
    out.write_text(page + ''.join(card(RUNS / name) for name in names) + '</main></html>', encoding="utf8")
    print(out)


if __name__ == "__main__":
    main()
