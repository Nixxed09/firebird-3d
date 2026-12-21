"""Firebird design experiments: one question, map variants, bot panels on one game build, a decision record.

    python -I tools/experiment.py run tools/experiments/twin-pace.json [--panels N]
    python -I tools/experiment.py report tools/experiments/twin-pace.json
    python -I tools/experiment.py fill tools/experiments/twin-pace.json    (replay matches that never started)

A spec names a question, the map, two or more variants (environment dials the map builder
reads, e.g. FB_TWIN_PORCH_X), which one is the baseline, the signals to watch and the taste
question bots cannot answer. `run` holds off game rebuilds for one round at a time
(captures/agent/.build-hold), so every variant in a round plays on the same game build; between
rounds it lets other sessions' queued builds through. Each round rebuilds the map per variant and
plays one four-match panel (tools/agent.py panel). The variant order flips each round (A B, B A, ...)
so slow drift on the machine doesn't favour one side. At the end it rebuilds the map with no
dials, so the working map is the committed one. `report` scores every run with
tools/fun_signals.py and writes docs/experiments/<name>.md. Why the bands are what they are:
docs/SHOOTER_RESEARCH.md. How to use the result: docs/FUN_CHECK.md.

Bots measure pace, stalls and fairness. They cannot say what is fun. Each record ends with
the family check: who plays, what they say, and the decision, filled in by hand.
"""
import json
import os
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import fun_signals  # noqa: E402
from agent import hold_alive  # noqa: E402

RUNS = ROOT / "captures" / "agent"
OUT = ROOT / "captures" / "experiments"
DOCS = ROOT / "docs" / "experiments"
BUILDERS = {"twin": ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                     str(ROOT / "tools" / "ue-twin-yards.ps1"), "-NoShots"]}
# Map dials rebuild the map; game dials are read by the game at start (passed to every match).
# Anything else is refused, so a typo can't silently do nothing.
DIALS = {"twin": {"FB_TWIN_NO_PORCHES", "FB_TWIN_PORCH_X"}}
GAME_DIALS = {"FB_DUEL_RESPAWN_MIN_CM",   # FBRespawn.cpp: closest a duel respawn may be to the rival
              "FB_DUEL_RULES", "FB_DUEL_TAGS",          # FBDuelRules.cpp: a preset from duel-rules.v1.json,
              "FB_DUEL_HEAL", "FB_DUEL_DAMAGE",         # or single values (tags to win, refill on tag, damage scale)
              "FB_RIVAL_HUMANAIM"}        # FBHall.cpp: 0 = the old snap aim and reaction (from the enemy AI session)
EXTRA = {"seconds": (None, None)}   # watched without a band unless the spec gives one


def load_spec(path):
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    for key in ("name", "question", "map", "variants", "baseline", "watch"):
        if key not in spec:
            raise SystemExit(f"spec is missing {key!r}")
    if spec["map"] not in BUILDERS:
        raise SystemExit(f"no map builder for {spec['map']!r}")
    if spec["baseline"] not in spec["variants"] or len(spec["variants"]) < 2:
        raise SystemExit("need two or more variants, one of them the baseline")
    if not 1 <= int(spec.get("seconds", 120)) <= 900:
        raise SystemExit("seconds must be 1 to 900")
    for name, env in spec["variants"].items():
        bad = set(env) - DIALS[spec["map"]] - GAME_DIALS
        if bad:
            raise SystemExit(f"variant {name}: unknown dials {sorted(bad)}")
        if len(f"{spec['name']}-{name}9") > 37:
            raise SystemExit("experiment and variant names too long for panel run names")
    return spec


def build_map(spec, env):
    full = {k: v for k, v in os.environ.items() if k not in DIALS[spec["map"]]}
    full.update({k: v for k, v in env.items() if k in DIALS[spec["map"]]})
    log = subprocess.run(BUILDERS[spec["map"]], env=full, capture_output=True, text=True, cwd=ROOT)
    if "DONE" not in log.stdout:
        raise SystemExit("map build failed:\n" + log.stdout[-2000:] + log.stderr[-2000:])


def builds_waiting():
    """Other ue-build.ps1 runs on this machine, which wait while the build hold names us."""
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "@(Get-CimInstance Win32_Process -Filter \"Name='pwsh.exe' or Name='powershell.exe'\" | "
                          "? { $_.CommandLine -match 'ue-build[.]ps1' }).Count"],
                         capture_output=True, text=True)
    try:
        return int(out.stdout.strip() or 0)
    except ValueError:
        return 0


def let_builds_through(hold, limit_s=1800):
    """Between rounds: drop the hold until queued builds finish (up to 30 min), then take it back."""
    hold.unlink(missing_ok=True)
    clock = time.monotonic()
    while builds_waiting() and time.monotonic() - clock < limit_s:
        print(f"EXPERIMENT letting {builds_waiting()} queued build(s) through", flush=True)
        time.sleep(20)
    while hold_alive(hold):                      # another panel took it meanwhile
        time.sleep(20)
    hold.write_text(str(os.getpid()), encoding="utf-8")


def started(run):
    return (RUNS / run / "state-0.json").is_file()


def wait_for_memory(need_gb=26, limit_s=1500):
    """ue-agent refuses to start below about 24.4 GB of free commit: wait rather than burn a try."""
    clock = time.monotonic()
    while time.monotonic() - clock < limit_s:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "(Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory"],
                             capture_output=True, text=True).stdout.strip()
        if not out.isdigit() or int(out) >= need_gb * 1024 * 1024:
            return
        time.sleep(20)


def replay_missing(spec, entries, game_env, tries=4, pause_s=90, save=lambda: None):
    """Play again any match that never started: Unreal refused (low memory) or the lock timed out.
    Other sessions' Unreal jobs make both come and go. Updates each entry's run name in place."""
    for entry in entries:
        base = entry["run"].split("-retry")[0]
        driver, skill = base.rsplit("-", 2)[-2:]
        n = 0
        while not started(entry["run"]) and n < tries:
            n += 1
            while (RUNS / f"{base}-retry{n}").exists():
                n += 1
            time.sleep(pause_s)
            wait_for_memory()
            entry["run"] = f"{base}-retry{n}"
            print(f"EXPERIMENT replay {entry['run']} (the first try never started)", flush=True)
            subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "agent.py"), "play", entry["run"],
                            "--mode", "duel", "--map", spec["map"], "--driver", driver, "--skill", skill,
                            "--seconds", str(spec.get("seconds", 120))], cwd=ROOT, env=game_env, capture_output=True)
            save()


def no_map_dials(spec):
    return not any(set(env) & DIALS[spec["map"]] for env in spec["variants"].values())


def env_for(spec, variant):
    env = spec["variants"][variant]
    game_env = {k: v for k, v in os.environ.items() if k not in GAME_DIALS}
    game_env.update({k: v for k, v in env.items() if k in GAME_DIALS})
    return {k: v for k, v in env.items() if k in DIALS[spec["map"]]}, game_env


def fill(spec):
    """Replay the matches in the ledger that never started, then rewrite the report."""
    ledger = OUT / spec["name"] / "runs.json"
    runs = json.loads(ledger.read_text(encoding="utf-8")) if ledger.exists() else []
    missing = [r for r in runs if not started(r["run"])]
    if not missing:
        print("nothing to fill")
        return report(spec)
    hold = RUNS / ".build-hold"
    if hold_alive(hold):
        raise SystemExit(f"another panel or experiment holds {hold}; wait for it")
    hold.write_text(str(os.getpid()), encoding="utf-8")
    # Only game dials: every variant plays the committed map, so there is nothing to rebuild.
    built = {} if no_map_dials(spec) else None
    try:
        for variant in spec["variants"]:
            todo = [r for r in missing if r["variant"] == variant]
            if not todo:
                continue
            map_env, game_env = env_for(spec, variant)
            if map_env != built:
                build_map(spec, map_env)
                built = map_env
            replay_missing(spec, todo, game_env, pause_s=5,
                           save=lambda: ledger.write_text(json.dumps(runs, indent=1), encoding="utf-8"))
    finally:
        if built:
            build_map(spec, {})
        hold.unlink(missing_ok=True)
    return report(spec)


def run(spec, panels):
    folder = OUT / spec["name"]
    folder.mkdir(parents=True, exist_ok=True)
    ledger = folder / "runs.json"
    runs = json.loads(ledger.read_text(encoding="utf-8")) if ledger.exists() else []
    hold = RUNS / ".build-hold"
    RUNS.mkdir(parents=True, exist_ok=True)
    if hold_alive(hold):
        raise SystemExit(f"another panel or experiment holds {hold}; wait for it")
    hold.write_text(str(os.getpid()), encoding="utf-8")
    names = list(spec["variants"])
    start = 1 + max((r["round"] for r in runs), default=0)
    built = {} if no_map_dials(spec) else None   # map dials of the map on disk; rebuild only when they change
    try:
        for rnd in range(start, start + panels):
            if rnd > start:
                let_builds_through(hold)
            order = names if rnd % 2 else names[::-1]
            for variant in order:
                env = spec["variants"][variant]
                map_env = {k: v for k, v in env.items() if k in DIALS[spec["map"]]}
                if map_env != built:
                    build_map(spec, map_env)
                    built = map_env
                game_env = {k: v for k, v in os.environ.items() if k not in GAME_DIALS}
                game_env.update({k: v for k, v in env.items() if k in GAME_DIALS})
                panel = f"{spec['name']}-{variant}{rnd}"
                print(f"EXPERIMENT round {rnd} {variant}: panel {panel}", flush=True)
                subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "agent.py"), "panel", panel,
                                "--map", spec["map"], "--seconds", str(spec.get("seconds", 120))], cwd=ROOT, env=game_env)
                fresh = [{"round": rnd, "variant": variant, "run": f"{panel}-{driver}-{skill}"}
                         for driver in ("brawler", "marksman") for skill in (1, 4)]
                replay_missing(spec, fresh, game_env)
                runs += fresh
                ledger.write_text(json.dumps(runs, indent=1), encoding="utf-8")
    finally:
        if built:
            build_map(spec, {})  # leave the committed map, not a variant, in the working copy
        hold.unlink(missing_ok=True)
    report(spec)


def perm_p(a, b, seed=7, n=4000):
    """Two-sided permutation test on the difference in medians. Small samples: read it as a hint."""
    if len(a) < 2 or len(b) < 2:
        return None
    obs = abs(statistics.median(a) - statistics.median(b))
    pool, rng, hits = a + b, random.Random(seed), 0
    for _ in range(n):
        rng.shuffle(pool)
        if abs(statistics.median(pool[:len(a)]) - statistics.median(pool[len(a):])) >= obs - 1e-9:
            hits += 1
    return hits / n


def in_band(metric, value, bands):
    lo, hi = bands.get(metric, (None, None))
    return (lo is None or value >= lo) and (hi is None or value <= hi)


def report(spec):
    ledger = OUT / spec["name"] / "runs.json"
    if not ledger.exists():
        raise SystemExit("no runs yet: use run first")
    runs = json.loads(ledger.read_text(encoding="utf-8"))
    bands = {**EXTRA, **fun_signals.TARGETS, **{k: tuple(v) for k, v in spec.get("bands", {}).items()}}
    rows, skipped = {}, []
    games, by_round = set(), {}
    for r in runs:
        s = fun_signals.signals(r["run"])
        if "error" in s or s["outcome"] == "unfinished":
            skipped.append(f'{r["run"]} ({s.get("error") or "unfinished"})')
            continue
        games.add(s.get("build", ("?",))[0])
        by_round.setdefault(r["round"], set()).add(s.get("build", ("?",))[0])
        rows.setdefault(r["variant"], []).append(s)
    names = list(spec["variants"])
    base = spec["baseline"]
    lines = [f"# Experiment: {spec['name']}", "", f"**Question.** {spec['question']}", ""]
    if spec.get("why"):
        lines += [f"**Why ask.** {spec['why']}", ""]
    lines += ["**Variants.** " + "; ".join(
        f"`{n}` " + (", ".join(f"{k}={v}" for k, v in spec["variants"][n].items()) or "builder defaults")
        + (" (baseline)" if n == base else "") for n in names), ""]
    lines += [f"Finished matches per variant: " + ", ".join(f"{n} {len(rows.get(n, []))}" for n in names)
              + f". Rounds alternate the order. Game builds: {len(games)}"
              + ("" if len(games) < 2 else
                 " (changed between rounds, but each round played every variant on one build, so the comparison holds;"
                 " a game change may still shift both sides)" if all(len(b) == 1 for b in by_round.values()) else
                 " (mixed inside a round: treat every difference below as void)") + ".", ""]
    if skipped:
        lines += ["Left out: " + ", ".join(skipped) + ".", ""]
    head = "| Signal | Band | " + " | ".join(f"{n} median (range), in band" for n in names) + " | vs baseline |"
    lines += [head, "|" + "---|" * (len(names) + 3)]
    for m in spec["watch"]:
        lo, hi = bands.get(m, (None, None))
        band = ("-" if lo is None and hi is None else f"≤{hi:g}" if lo is None else f"≥{lo:g}" if hi is None
                else f"{lo:g}-{hi:g}")
        cells, vals = [], {}
        for n in names:
            v = [r[m] for r in rows.get(n, []) if r.get(m) is not None]
            vals[n] = v
            if not v:
                cells.append("none")
                continue
            ok = sum(in_band(m, x, bands) for x in v)
            cells.append(f"{statistics.median(v):g} ({min(v):g}-{max(v):g}), {ok}/{len(v)}")
        notes = []
        for n in names:
            if n == base or not vals[n] or not vals[base]:
                continue
            p = perm_p(vals[base], vals[n])
            d = round(statistics.median(vals[n]) - statistics.median(vals[base]), 4)
            notes.append(f"{n} {d:+.3g}" + ("" if p is None else f", p≈{p:.2f}"))
        lines.append(f"| {m} | {band} | " + " | ".join(cells) + " | " + "; ".join(notes) + " |")
    lines += ["", "p is a permutation test on medians. With 4-8 matches a side, p under 0.1 is a lean worth "
              "a family test, not proof. Bands come from docs/SHOOTER_RESEARCH.md and docs/FUN_CHECK.md.", ""]
    lines += ["## What bots can't answer", "", spec.get("taste", "Which one is more fun to play?"), ""]
    lines += ["## Family check (fill in by hand)", "",
              "Play each variant at least twice, alternating, and don't say which is which. After each match, "
              "ask the post-match questions in docs/SHOOTER_RESEARCH.md (rematch? best moment? worst moment?).", "",
              "| Who | Variant | Rematch? | Best moment | Worst moment |", "|---|---|---|---|---|", "|  |  |  |  |  |", "",
              "**Decision:** _not yet_ (who decided, which variant, why).", ""]
    DOCS.mkdir(parents=True, exist_ok=True)
    out = DOCS / f"{spec['name']}.md"
    old = out.read_text(encoding="utf-8") if out.exists() else ""
    keep = old.split("## Family check (fill in by hand)", 1)
    if len(keep) == 2 and "_not yet_" not in keep[1]:
        # A family check has been filled in: keep it, refresh only the bot half.
        lines = lines[:lines.index("## Family check (fill in by hand)")] + ["## Family check (fill in by hand)" + keep[1]]
    out.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(out)
    return out


def main(argv):
    if len(argv) < 2 or argv[0] not in ("run", "report", "fill"):
        print(__doc__)
        return 2
    spec = load_spec(argv[1])
    if argv[0] == "run":
        panels = int(argv[argv.index("--panels") + 1]) if "--panels" in argv else spec.get("panels", 2)
        run(spec, panels)
    elif argv[0] == "fill":
        fill(spec)
    else:
        report(spec)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
