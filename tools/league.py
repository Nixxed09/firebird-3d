"""Firebird agent league: AI clubs that each model keeps improving, one running record for everyone.

    python -I tools/league.py play claude [--skill 4] [--matches 2]   # a club plays the house rival
    python -I tools/league.py table                                   # standings, ratings, per model
    python -I tools/league.py record --winner phoenix --loser claude --score 3-1 --map twin
                                                                      # a match with a person in it

A club is a folder in tools/clubs/<club>: profile.json (clan, hero, look, a history of which model
changed what) and brain.py (decide(s, mem) -> action). Rules: docs/AGENT_LEAGUE.md.

Every finished AI match appends one line to docs/league/ledger.jsonl (committed, append-only). Matches
with a person in them go to captures/league/people.jsonl, which git ignores: the kids' records stay on
this PC and never reach the public copy.
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent

ROOT = agent.ROOT
CLUBS = ROOT / "tools" / "clubs"
LEDGER = ROOT / "docs" / "league" / "ledger.jsonl"
PEOPLE = ROOT / "captures" / "league" / "people.jsonl"
GUESTS = ROOT / "captures" / "league" / "guests.jsonl"   # a person's own AI in a guest seat (tools/seat.py)

# Fair hands: the same limits for every club, so a better record means a better brain, not a faster
# mouse. 360 degrees a second is a quick human flick; the aim lands within about a degree, not exactly.
TURN_DEG_PER_S = 360.0
AIM_JITTER_DEG = 1.0
# The house rival's levels are fixed anchors so club ratings mean the same thing from season to season.
HOUSE = {k: 800 + 200 * k for k in (1, 2, 3, 4)}
START, K = 1000.0, 32.0


def club_files(club):
    if not re.fullmatch(r"[a-z0-9-]{1,20}", club) or not (CLUBS / club / "profile.json").is_file():
        raise SystemExit(f"No club {club!r} in tools/clubs")
    profile = json.loads((CLUBS / club / "profile.json").read_text(encoding="utf-8"))
    brain = CLUBS / club / profile.get("brain", "brain.py")
    return profile, brain


def load_brain(club, path):
    spec = importlib.util.spec_from_file_location(f"club_{club}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.decide


class FairHands:
    """Wraps a brain: hides nothing it may see, limits how fast and how exactly it can turn."""

    def __init__(self, decide, seed):
        self.decide, self.mem, self.rng = decide, {}, random.Random(seed)
        self.last = None   # (seconds, frames) of the previous action

    def __call__(self, s, _driver):
        view = {k: v for k, v in s.items() if k != "image"}
        a = dict(self.decide(view, self.mem) or {})
        a["frames"] = max(1, min(90, int(a.get("frames", 6))))
        per_frame = 1 / 30
        if self.last and s["seconds"] > self.last[0]:
            per_frame = (s["seconds"] - self.last[0]) / self.last[1]
        cap = TURN_DEG_PER_S * per_frame * a["frames"]
        for axis in ("yaw", "pitch"):
            if axis in a:
                v = float(a[axis]) + self.rng.uniform(-AIM_JITTER_DEG, AIM_JITTER_DEG)
                a[axis] = max(-cap, min(cap, v))
        self.last = (s["seconds"], a["frames"])
        return a


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r", b"")).hexdigest()[:12]


def play(club, skill, matches, seconds):
    profile, brain = club_files(club)
    hold = agent.RUNS / ".build-hold"
    agent.RUNS.mkdir(parents=True, exist_ok=True)
    mine = not agent.hold_alive(hold)
    if mine:   # keep one build for the whole set, like tools/agent.py panel
        hold.write_text(str(os.getpid()), encoding="utf-8")
    status = 0
    try:
        for n in range(matches):
            stamp = datetime.datetime.now().strftime("%m%d%H%M%S")
            run = f"league-{club}-s{skill}-{stamp}"
            brain_sha = sha(brain)
            args = argparse.Namespace(mode="duel", map="twin", skill=skill, film=False,
                                      driver="club", seconds=seconds)
            meta = dict(club=club, brain_sha=brain_sha, model=profile["history"][-1]["model"])
            hands = FairHands(load_brain(club, brain), seed=int(brain_sha, 16) + n)
            code = agent.play(agent.RUNS / run, args, hands, meta)
            status = max(status, code)
            rep = json.loads((agent.RUNS / run / "report.json").read_text(encoding="utf-8"))
            if rep.get("outcome") not in ("won", "lost"):
                print(f"{run}: unfinished, left out of the record")
                continue
            build = json.loads((agent.RUNS / run / "build.json").read_text(encoding="utf-8"))
            row = dict(date=datetime.date.today().isoformat(), run=run, map="twin", mode="duel",
                       a=f"club:{club}", b=f"house:{skill}", winner="a" if rep["outcome"] == "won" else "b",
                       score=rep.get("score"), seconds=rep.get("seconds"), brain_sha=brain_sha,
                       model=meta["model"], dll=build["dll_sha256"][:8], map_sha=build["map_sha256"][:8])
            LEDGER.parent.mkdir(parents=True, exist_ok=True)
            with LEDGER.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
            print(json.dumps(row))
    finally:
        if mine:
            hold.unlink(missing_ok=True)
    return status


def rows():
    out = []
    for path in (LEDGER, PEOPLE, GUESTS):
        if path.is_file():
            out += [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return sorted(out, key=lambda r: (r["date"], r.get("run", "")))


def ratings(all_rows):
    r, n, wl = {}, {}, {}
    for row in all_rows:
        a, b = row["a"], row["b"]
        for p in (a, b):
            r.setdefault(p, float(HOUSE[int(p.split(":")[1])]) if p.startswith("house:") else START)
            n[p] = n.get(p, 0) + 1
            wl.setdefault(p, [0, 0])
        ea = 1 / (1 + 10 ** ((r[b] - r[a]) / 400))
        sa = 1.0 if row["winner"] == "a" else 0.0
        wl[a][0 if sa else 1] += 1
        wl[b][1 if sa else 0] += 1
        if not a.startswith("house:"):
            r[a] += K * (sa - ea)
        if not b.startswith("house:"):
            r[b] += K * ((1 - sa) - (1 - ea))
    return r, n, wl


def table():
    all_rows = rows()
    if not all_rows:
        print("No matches yet. Start one: python -I tools/league.py play claude")
        return 0
    r, n, wl = ratings(all_rows)
    print(f"{'Player':<22}{'Rating':>8}{'Games':>7}{'W-L':>9}  Note")
    for p in sorted(r, key=lambda p: -r[p]):
        note = "fixed anchor" if p.startswith("house:") else "provisional (under 10 games)" if n[p] < 10 else ""
        print(f"{p:<22}{r[p]:>8.0f}{n[p]:>7}{wl[p][0]:>5}-{wl[p][1]:<3}  {note}")
    by_model = {}
    for row in all_rows:
        if row["a"].startswith("club:") and row.get("model"):
            m = by_model.setdefault((row["a"], row["model"], row["brain_sha"]), [0, 0])
            m[0 if row["winner"] == "a" else 1] += 1
    if by_model:
        print("\nBy brain version (club, last model to edit it, brain):")
        for (club, model, b), (w, l) in by_model.items():
            print(f"  {club:<14} {model:<22} {b}  {w}-{l}")
    builds = {row.get("dll") for row in all_rows if row.get("dll")}
    if len(builds) > 1:
        print(f"\nNote: {len(builds)} game builds in this record. Compare brains within one build.")
    return 0


def record(args):
    for who in (args.winner, args.loser):
        if not re.fullmatch(r"[a-z0-9:-]{1,30}", who):
            raise SystemExit("Use short lowercase names, e.g. phoenix or club:claude")
    norm = lambda p: p if ":" in p else (f"club:{p}" if (CLUBS / p).is_dir() else f"person:{p}")
    row = dict(date=datetime.date.today().isoformat(), run=f"manual-{datetime.datetime.now():%m%d%H%M%S}",
               map=args.map, mode="duel", a=norm(args.winner), b=norm(args.loser), winner="a",
               score=args.score, source="entered by hand")
    PEOPLE.parent.mkdir(parents=True, exist_ok=True)
    with PEOPLE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row))
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    pl = sub.add_parser("play")
    pl.add_argument("club")
    pl.add_argument("--skill", type=int, choices=[1, 2, 3, 4], default=4)
    pl.add_argument("--matches", type=int, default=1)
    pl.add_argument("--seconds", type=int, default=240)
    sub.add_parser("table")
    rc = sub.add_parser("record")
    rc.add_argument("--winner", required=True)
    rc.add_argument("--loser", required=True)
    rc.add_argument("--score", required=True)
    rc.add_argument("--map", default="twin")
    args = p.parse_args()
    if args.cmd == "play":
        if not 1 <= args.matches <= 20:
            p.error("Play 1 to 20 matches at a time")
        return play(args.club, args.skill, args.matches, args.seconds)
    if args.cmd == "table":
        return table()
    return record(args)


if __name__ == "__main__":
    sys.exit(main())
