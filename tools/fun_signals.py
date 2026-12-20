"""Fun signals for Firebird agent runs. Reads captures/agent/<run>/ (from tools/agent.py); changes nothing.

    python -I tools/fun_signals.py <run> [<run> ...]      # one line per run, then a panel verdict
    python -I tools/fun_signals.py <run> --json

The numbers are proxies a person still has to confirm by playing. Targets and why: docs/FUN_CHECK.md.
"""
import json
import sys
from pathlib import Path

RUNS = Path(__file__).resolve().parents[1] / "captures" / "agent"

# (low, high) the healthy band; None = no bound on that side. See docs/FUN_CHECK.md.
# Sources and reasoning for each band: docs/SHOOTER_RESEARCH.md (2026-12-20).
TARGETS = {
    "first_contact_s": (5.0, 12.0),    # a breather, then contact; no hunt at kickoff
    "engaged_share": (0.30, 0.60),     # waves, not a flat line (scripted bots read low)
    "longest_quiet_s": (None, 20.0),   # a lull in a duel is a reset, not a rest
    "accuracy": (0.35, 0.60),          # scripted bots aim from exact angles and read ~1.0
    "moves_per_min": (6.0, None),
    "stuck_share": (None, 0.10),
    "deaths_per_min": (None, 3.0),
    "hurt_unseen_share": (None, 0.5),
    "regain_s": (6.0, 15.0),           # median, tag to next sighting: fair, but no long walk
    "quick_retags": (None, 0),         # a tag within 3 s of the last one
    "spawn_hurts": (None, 0),          # hurt within 3 s of coming back (Treyarch's bad spawn)
    "seconds": (120.0, 300.0),         # match length for first to 3
}
# Tags, respawns against a rival and first-to-3 length only mean something in Duel.
DUEL_ONLY = {"regain_s", "quick_retags", "seconds", "hurt_unseen_share"}

# Plain words for each flag, and who usually fixes it (the map or the game rules / rival).
PLAIN = {
    "first_contact_s": ("the first fight comes too late or too early", "map"),
    "engaged_share": ("too little time with the rival in sight", "map"),
    "longest_quiet_s": ("long stretches with nobody to fight", "map"),
    "accuracy": ("hit rate outside the fun band", "game"),
    "moves_per_min": ("hardly any dashes, slides or jumps", "map"),
    "stuck_share": ("players get stuck on things", "map"),
    "deaths_per_min": ("players go down too often", "game"),
    "hurt_unseen_share": ("most hits come from a rival you can't see", "map"),
    "regain_s": ("after a tag, finding each other again is too quick or too slow", "map"),
    "quick_retags": ("a tag lands seconds after the last one", "game"),
    "spawn_hurts": ("hurt within 3 s of coming back", "game"),
    "seconds": ("the match is too short or too long", "game"),
}


def load(run):
    folder = run if isinstance(run, Path) else Path(run) if Path(run).is_dir() else RUNS / run  # a name or a folder
    states = []
    n = 0
    while (folder / f"state-{n}.json").is_file():
        states.append(json.loads((folder / f"state-{n}.json").read_text(encoding="utf-8-sig")))
        n += 1
    actions = {}
    for p in folder.glob("action-*.json"):
        actions[int(p.stem[7:])] = json.loads(p.read_text(encoding="utf-8-sig"))
    return folder, states, actions


def signals(run):
    folder, states, actions = load(run)
    if len(states) < 3:
        return {"run": folder.name, "error": f"only {len(states)} observations"}
    t0, t1 = states[0]["seconds"], states[-1]["seconds"]
    span = max(t1 - t0, 1e-6)
    engaged = quiet_run = longest_quiet = stuck = 0.0
    last_score = (states[0]["score"], states[0]["rival"])
    lead, lead_changes = 0, 0
    hurts = hurts_unseen = 0
    for a, b in zip(states, states[1:]):
        dt = b["seconds"] - a["seconds"]
        seen = bool(a["visible"]) and not a["dead"]
        scored = (b["score"], b["rival"]) != last_score
        last_score = (b["score"], b["rival"])
        if seen:
            engaged += dt
        quiet_run = 0.0 if (seen or scored or a["dead"]) else quiet_run + dt
        longest_quiet = max(longest_quiet, quiet_run)
        act = actions.get(a["turn"], {})
        if abs(act.get("forward", 0)) >= .5 and b["speed"] < 60 and not b["dead"]:
            stuck += dt
        if b["hp"] < a["hp"] and not a["dead"]:
            hurts += 1
            if not a["visible"] and not b["visible"]:
                hurts_unseen += 1  # hit by someone you could not see before or after
        d = b["score"] - b["rival"]
        now = (d > 0) - (d < 0)
        if now and lead and now != lead:
            lead_changes += 1
        lead = now or lead
    last, first = states[-1], states[0]
    minutes = span / 60
    moves = sum(last[k] - first[k] for k in ("dashes", "slides"))
    jumps = sum(1 for t, a in actions.items() if a.get("jump"))
    # ConfirmedHits includes fists, bell and blast damage. Older recordings
    # cannot establish shot accuracy. Count each immediate shot at most once.
    shots = last.get("instant_shots", 0) - first.get("instant_shots", 0)
    hits = last.get("instant_hits", 0) - first.get("instant_hits", 0)
    first_contact = next((s["seconds"] for s in states if s["visible"]), None)
    # After each tag: how long until the two find each other again, how far apart, and
    # whether the next tag came straight away (a respawn too near the rival).
    regain, regain_m, quick_retags = [], [], 0
    tag_times = [b["seconds"] for a, b in zip(states, states[1:])
                 if (b["score"], b["rival"]) != (a["score"], a["rival"]) and b["winner"] < 0]
    all_tags = [b["seconds"] for a, b in zip(states, states[1:])
                if (b["score"], b["rival"]) != (a["score"], a["rival"])]
    for t in tag_times:
        later = [s for s in states if s["seconds"] > t + 0.5 and s["visible"] and not s["dead"]]
        if later:
            regain.append(later[0]["seconds"] - t)
            regain_m.append(min(v["metres"] for v in later[0]["visible"]))
        if any(t < u <= t + 3.0 for u in all_tags):
            quick_retags += 1
    # Bad spawns: health lost within 3 s of coming back from being downed.
    spawn_hurts = 0
    backs = [b["seconds"] for a, b in zip(states, states[1:]) if a["dead"] and not b["dead"]]
    for t in backs:
        window = [s for s in states if t <= s["seconds"] <= t + 3.0 and not s["dead"]]
        if any(b["hp"] < a["hp"] for a, b in zip(window, window[1:])):
            spawn_hurts += 1
    out = {
        "run": folder.name, "map": last["map"], "mode": last["mode"], "skill": last["skill"],
        "seconds": round(t1, 1),
        "outcome": "unfinished" if last["winner"] < 0 else ("won" if last["winner"] in (0, last["seat"]) else "lost"),
        "score": f'{last["score"]}-{last["rival"]}',
        "margin": abs(last["score"] - last["rival"]),
        "lead_changes": lead_changes,
        "first_contact_s": None if first_contact is None else round(first_contact, 1),
        "engaged_share": round(engaged / span, 2),
        "longest_quiet_s": round(longest_quiet, 1),
        "accuracy": round(hits / shots, 2) if shots else None,
        "moves_per_min": round((moves + jumps) / minutes, 1),
        "stuck_share": round(stuck / span, 2),
        "deaths_per_min": round(last["deaths"] / minutes, 2),
        "hurts": hurts,
        "hurt_unseen_share": round(hurts_unseen / hurts, 2) if hurts else None,
        "regain_s": round(sorted(regain)[len(regain) // 2], 1) if regain else None,
        "regain_metres": round(sorted(regain_m)[len(regain_m) // 2], 1) if regain_m else None,
        "quick_retags": quick_retags,
        "spawn_hurts": spawn_hurts,
    }
    if (folder / "build.json").exists():
        build = json.loads((folder / "build.json").read_text(encoding="utf-8-sig"))
        out["build"] = (build["dll_sha256"], build["map_sha256"])
    flags = []
    for k, (lo, hi) in TARGETS.items():
        if k in DUEL_ONLY and out["mode"] != "duel":
            continue
        v = out.get(k)
        if v is None:
            flags.append(f"{k}: none" if k == "first_contact_s" else None)
            continue
        if lo is not None and v < lo:
            flags.append(f"{k} {v} < {lo}")
        if hi is not None and v > hi:
            flags.append(f"{k} {v} > {hi}")
    out["flags"] = [f for f in flags if f]
    return out


def panel(rows):
    """Across runs: does skill change the result, and is anything flagged in most runs?"""
    ok = [r for r in rows if "error" not in r and r["outcome"] != "unfinished"]
    notes = []
    if len(ok) != len(rows):
        notes.append(f"excluded {len(rows) - len(ok)} incomplete runs")
    if len({(r["map"], r["mode"]) for r in ok}) > 1:
        return notes + ["compare one mode and map at a time"]
    if len({tuple(r.get("build", ())) for r in ok}) > 1:
        return notes + ["different or missing game and map digests, compare like builds"]
    by_skill = {}
    for r in ok:
        by_skill.setdefault(r["skill"], []).append(r["outcome"] == "won")
    if len(by_skill) > 1:
        rates = {k: sum(v) / len(v) for k, v in sorted(by_skill.items())}
        notes.append("win rate by skill " + ", ".join(f"{k}:{v:.0%}" for k, v in rates.items()))
        if len(set(rates.values())) == 1:
            notes.append("same observed win rate across skills in this sample")
    counts = {}
    for r in ok:
        for f in r["flags"]:
            key = f.split(" ")[0].rstrip(":")
            counts[key] = counts.get(key, 0) + 1
    for k, c in sorted(counts.items(), key=lambda x: -x[1]):
        if c * 2 >= len(ok):
            notes.append(f"{k} flagged in {c} of {len(ok)} runs")
    return notes


def main(argv):
    as_json = "--json" in argv
    runs = [a for a in argv if a != "--json"]
    if not runs:
        print(__doc__)
        return 2
    rows = [signals(r) for r in runs]
    notes = panel(rows) if len(rows) > 1 else []
    if as_json:
        print(json.dumps({"runs": rows, "panel": notes}, indent=2))
    else:
        for r in rows:
            print(json.dumps(r))
        for n in notes:
            print("PANEL", n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
