"""Taste check: does an agent judge pictures the way Phoenix does?

Phoenix's votes in the GamesOS studio are the answer key. An agent grades the same
pictures without seeing them, then this script scores it. Read docs/TASTE_CHECK.md.

  python -I tools/taste_check.py key                  # writes captures/taste/key.json and blind.json
  python -I tools/taste_check.py score <verdicts.json> # agreement, per half, and every disagreement
"""
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDIO = Path(os.environ.get("FB_STUDIO", "D:/TE-Code/ProductOS/GamesOS/projects/firebird-coop/studio"))
OUT = ROOT / "captures" / "taste"
GRADES = ["no", "low", "high", "heart"]


def half(card):
    # A fixed split: learn rules from "learn", report honestly on "test".
    return "learn" if hashlib.sha256(card.encode()).digest()[0] % 2 == 0 else "test"


def key():
    votes = {}
    for f in sorted((STUDIO / "raters" / "nix").glob("*/ratings.jsonl")):
        for line in f.read_text(encoding="utf8").splitlines():
            if line.strip():
                r = json.loads(line)
                votes[r["id"]] = r  # the latest vote on a card counts
    media = {p.name: p for p in (STUDIO / "media").iterdir()}
    rows = []
    for card, r in sorted(votes.items()):
        if r.get("vote") not in GRADES:
            continue
        name, h = card.split("#")
        pic = next((p for n, p in media.items() if n.startswith(name.replace("/", "--") + "." + h)), None)
        if pic:
            rows.append(dict(card=card, picture=str(pic), vote=r["vote"], note=r.get("note", "").strip(),
                             half=half(card)))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "key.json").write_text(json.dumps(rows, indent=1), encoding="utf8")
    blind = [dict(card=r["card"], picture=r["picture"]) for r in rows]
    (OUT / "blind.json").write_text(json.dumps(blind, indent=1), encoding="utf8")
    print(f"{len(rows)} voted pictures; blind list for the judge: {OUT / 'blind.json'}")


def score(path):
    rows = {r["card"]: r for r in json.loads((OUT / "key.json").read_text(encoding="utf8"))}
    got = {v["card"]: v for v in json.loads(Path(path).read_text(encoding="utf8"))}
    report = {}
    for h in ("learn", "test", "all"):
        cards = [c for c, r in rows.items() if c in got and (h == "all" or r["half"] == h)]
        if not cards:
            continue
        exact = sum(got[c]["grade"] == rows[c]["vote"] for c in cards)
        side = sum((GRADES.index(got[c]["grade"]) >= 2) == (GRADES.index(rows[c]["vote"]) >= 2) for c in cards)
        report[h] = dict(cards=len(cards), keep_or_cut=round(side / len(cards), 2), exact=round(exact / len(cards), 2))
    print(json.dumps(report, indent=1))
    print("\nDisagreements (keep/cut side differs):")
    for c, r in rows.items():
        g = got.get(c)
        if g and (GRADES.index(g["grade"]) >= 2) != (GRADES.index(r["vote"]) >= 2):
            print(f"- [{r['half']}] {c}: Phoenix {r['vote']}{' (' + r['note'][:60] + ')' if r['note'] else ''}"
                  f", judge {g['grade']}: {g.get('why', '')[:110]}")
    missing = [c for c in rows if c not in got]
    if missing:
        print(f"\n{len(missing)} pictures not graded")
    return report


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "key":
        key()
    elif len(sys.argv) == 3 and sys.argv[1] == "score":
        score(sys.argv[2])
    else:
        sys.exit(__doc__)
