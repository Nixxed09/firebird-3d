"""Fun audit: bots play every Firebird map and mode, the fun check scores them, one board says what to fix.

    python -I tools/fun_audit.py run [--only twin,hall] [--quick] [--resume]   # play, then write the board
    python -I tools/fun_audit.py board [<audit name>]               # rewrite the board from saved runs

Each entry in MATRIX is one scripted match (tools/agent.py play). `run` holds off game rebuilds for
the whole audit (captures/agent/.build-hold), plays the matrix one match at a time, and writes
docs/FUN_BOARD.md: per map and mode, the signals against the bands in docs/SHOOTER_RESEARCH.md,
plain-word problems, who usually fixes them (map or game) and a frame to look at. --quick plays
one match per map and mode instead of two.

Run it after any change to a map, the rival or the rules, and before a family playtest. Bots
find what is broken or slow. They don't decide what is fun: the board ends with the questions
only Phoenix and the family can answer.
"""
import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import fun_signals  # noqa: E402
from agent import hold_alive  # noqa: E402

RUNS = ROOT / "captures" / "agent"
BOARD = ROOT / "docs" / "FUN_BOARD.md"
LEDGER = ROOT / "captures" / "audits"

# (mode, map, driver, skill, seconds). Two contrasting matches per place: an easy rival against
# the aiming bot and a hard rival against the rushing one.
MATRIX = [
    ("duel", "twin", "marksman", 1, 150), ("duel", "twin", "brawler", 4, 150),
    ("duel", "night", "marksman", 1, 150), ("duel", "night", "brawler", 4, 150),
    ("duel", "hall", "marksman", 1, 150), ("duel", "hall", "brawler", 4, 150),
    ("duel", "skylark", "marksman", 1, 150), ("duel", "skylark", "brawler", 4, 150),
    ("duel", "town", "marksman", 1, 150), ("duel", "town", "brawler", 4, 150),
    ("rush", "hall", "marksman", 2, 150), ("rush", "hall", "brawler", 2, 150),
    ("siege", "hall", "brawler", 2, 150), ("siege", "hall", "marksman", 2, 150),
]
NAMES = {"twin": "Twin Yards (day)", "night": "Twin Yards (night)", "hall": "Look Room hall",
         "skylark": "Skylark", "town": "Ashgate town"}


def run(only, quick, resume=False):
    LEDGER.mkdir(parents=True, exist_ok=True)
    previous = sorted(LEDGER.glob("audit*.json"), key=lambda p: p.stat().st_mtime)
    if resume and previous:                    # carry on an audit that was stopped part way
        name = previous[-1].stem
        done = json.loads(previous[-1].read_text(encoding="utf-8"))
    else:
        name = "audit" + datetime.datetime.now().strftime("%m%d%H%M")
        done = []
    # A match that never got Unreal (lock timeout) has no observations: play it again.
    done = [d for d in done if (RUNS / d["run"] / "state-0.json").is_file()]
    finished = {d["run"] for d in done}
    hold = RUNS / ".build-hold"
    RUNS.mkdir(parents=True, exist_ok=True)
    if hold_alive(hold):
        raise SystemExit(f"another panel or experiment holds {hold}; wait for it")
    hold.write_text(str(os.getpid()), encoding="utf-8")
    seen = set()
    try:
        for mode, where, driver, skill, secs in MATRIX:
            if only and where not in only:
                continue
            if quick and (mode, where) in seen:
                continue
            seen.add((mode, where))
            run_name = f"{name}-{mode}-{where}-{driver[0]}{skill}"
            if run_name in finished or any(r.startswith(run_name + "-retry") for r in finished):
                continue
            tries = 0
            while (RUNS / run_name).exists():        # an earlier try left a folder with no match in it
                tries += 1
                run_name = f"{name}-{mode}-{where}-{driver[0]}{skill}-retry{tries}"
            for attempt in range(4):           # a busy machine: other sessions' Unreal jobs can hold the lock >15 min
                print(f"AUDIT {run_name}", flush=True)
                subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "agent.py"), "play", run_name,
                                "--mode", mode, "--map", where, "--driver", driver, "--skill", str(skill),
                                "--seconds", str(secs)], cwd=ROOT, capture_output=True)
                log = RUNS / run_name / "worker.log"
                text = log.read_text(errors="ignore") if log.exists() else ""
                timed_out = "Timed out after" in text or "memory pressure" in text   # both pass when other jobs end
                if timed_out:
                    time.sleep(90)
                if (RUNS / run_name / "state-0.json").is_file() or not timed_out:
                    break
                tries += 1
                run_name = f"{name}-{mode}-{where}-{driver[0]}{skill}-retry{tries}"
            done.append({"run": run_name, "mode": mode, "map": where, "driver": driver, "skill": skill})
            (LEDGER / f"{name}.json").write_text(json.dumps(done, indent=1), encoding="utf-8")
    finally:
        hold.unlink(missing_ok=True)
    board(name)


def worst_frame(run):
    """The picture nearest the start of the longest quiet stretch, else the last one."""
    folder = RUNS / run
    _, states, _ = fun_signals.load(folder)
    best, start, quiet_from, longest = None, None, None, 0.0
    for s in states:
        if s["visible"] or s["dead"]:
            quiet_from = None
            continue
        quiet_from = quiet_from if quiet_from is not None else s
        if s["seconds"] - quiet_from["seconds"] > longest:
            longest, start = s["seconds"] - quiet_from["seconds"], quiet_from
    pics = sorted(folder.glob("frame-*.png"), key=lambda p: int(p.stem[6:]))
    if not pics:
        return None
    if start is not None:
        best = min(pics, key=lambda p: abs(int(p.stem[6:]) - start["turn"]))
    return (best or pics[-1]).relative_to(ROOT).as_posix()


def board(name=None):
    ledgers = sorted(LEDGER.glob("audit*.json"))
    if not ledgers:
        raise SystemExit("no audits yet: use run")
    path = LEDGER / f"{name}.json" if name else ledgers[-1]
    entries = json.loads(path.read_text(encoding="utf-8"))
    groups = {}
    for e in entries:
        groups.setdefault((e["mode"], e["map"]), []).append(e)
    lines = [f"# Fun board", "",
             f"Audit `{path.stem}`: bots played each map and mode, and `tools/fun_signals.py` scored the "
             "matches against the bands in [SHOOTER_RESEARCH.md](SHOOTER_RESEARCH.md). Rebuild with "
             "`python -I tools/fun_audit.py run`. A flag means a bot found something broken or slow; "
             "it doesn't mean the place isn't fun. Scripted bots aim from exact angles and sweep instead of tracking, so accuracy and time-in-sight are judged only in screen-played matches.",
             ""]
    summary = ["| Place | Mode | Matches | Result | Problems found | Fix in | Game build |", "|---|---|---:|---|---|---|---|"]
    detail = []
    builds = set()
    for (mode, where), es in groups.items():
        rows = [fun_signals.signals(e["run"]) for e in es]
        ok = [r for r in rows if "error" not in r]
        for r in ok:
            builds.add(tuple(r.get("build", ("?", "?")))[0])
        problems, owners = {}, set()
        for r in ok:
            if r["outcome"] == "unfinished":
                key = "stalled"
                problems.setdefault(key, []).append(r["run"])
                owners.add("map")
            for f in r["flags"]:
                k = f.split(" ")[0].rstrip(":")
                if k in ("accuracy", "engaged_share"):   # scripted aim and sweeping; judged in screen play
                    continue
                problems.setdefault(k, []).append(r["run"])
                owners.add(fun_signals.PLAIN.get(k, ("", "?"))[1])
        words = [("the match didn't finish in time (stalled, stuck or out of bounds)" if k == "stalled"
                  else fun_signals.PLAIN.get(k, (k, ""))[0]) + f" ({len(v)}/{len(ok)})"
                 for k, v in sorted(problems.items(), key=lambda kv: -len(kv[1]))]
        results = ", ".join(f'{r["score"]} {r["outcome"]}' for r in ok) or "no data"
        summary.append(f"| {NAMES.get(where, where)} | {mode} | {len(ok)}/{len(es)} | {results} | "
                       + ("; ".join(words) or "nothing flagged") + f" | {', '.join(sorted(owners)) or '-'} | "
                       + ", ".join(sorted({str(r.get("build", ("?",))[0])[:8] for r in ok})) + " |")
        detail += [f"## {NAMES.get(where, where)}: {mode}", ""]
        for e, r in zip(es, rows):
            if "error" in r:
                detail.append(f"- `{e['run']}`: no usable recording ({r['error']}).")
                continue
            keys = ["seconds", "first_contact_s", "longest_quiet_s", "engaged_share", "stuck_share",
                    "moves_per_min", "deaths_per_min", "spawn_hurts"]
            if mode == "duel":
                keys += ["regain_s", "quick_retags", "hurt_unseen_share"]
            vals = ", ".join(f"{k} {r.get(k)}" for k in keys if r.get(k) is not None)
            pic = worst_frame(e["run"])
            detail.append(f"- `{e['run']}` ({e['driver']} vs rival skill {e['skill']}): {r['score']} {r['outcome']}. "
                          f"{vals}." + (f" Look at [{Path(pic).name}](../{pic})." if pic else ""))
        detail.append("")
    if len(builds) > 1:
        lines += [f"**Mixed game builds ({len(builds)}):** other sessions changed the game while this audit ran, "
                  "so compare places with care. The last column says which build each place was played on; "
                  "`git log` of engine/Source around the audit time says what changed.", ""]
    lines += summary + ["", "## Questions only the family can answer", "",
                        "- Which place do you want to play again first?",
                        "- In Duel, should a match be a quick brawl or have time to hunt? (`tools/experiments/twin-pace.json`)",
                        "- Was the rival too easy, just right or too hard?", ""] + detail
    BOARD.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(BOARD)


def main(argv):
    if not argv or argv[0] not in ("run", "board"):
        print(__doc__)
        return 2
    if argv[0] == "run":
        only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
        run(only, "--quick" in argv, "--resume" in argv)
    else:
        board(argv[1] if len(argv) > 1 else None)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
