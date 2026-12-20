"""Turn-by-turn Firebird play for local agents. Requires a FirebirdEditor build."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "captures" / "agent"
MAPS = dict(twin="L_TownTwinDay", night="L_TownTwinNight", hall="L_LookRoom",
            town="L_Town", skylark="L_Skylark")
BUTTONS = "aim fire dash jump crouch fist bell throw use reload picture".split()
LIMITS = dict(frames=(1, 90), right=(-1, 1), forward=(-1, 1), yaw=(-180, 180),
              pitch=(-90, 90), slot=(0, 3), blessing=(0, 3))


def hold_alive(hold):
    """True if the build hold names a process that is still running (Windows; no signals sent)."""
    try:
        pid = int(hold.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return False
    import ctypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = ctypes.c_ulong()
    k.GetExitCodeProcess(h, ctypes.byref(code))
    k.CloseHandle(h)
    return code.value == 259  # STILL_ACTIVE


def read(path):
    # Windows may expose the destination while Unreal still holds the rename handle.
    deadline = time.monotonic() + 2
    while True:
        try:
            return json.loads(path.read_text(encoding="utf-8-sig"))
        except PermissionError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(.025)


def publish(path, obj):
    # Publish once, atomically. A stale or concurrent decision cannot replace a turn.
    tmp = path.with_suffix("." + uuid.uuid4().hex)
    try:
        tmp.write_text(json.dumps(obj, allow_nan=False, indent=2), encoding="utf8")
        os.link(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def validate(action):
    if not isinstance(action, dict):
        raise ValueError("Expected a JSON object")
    for key, v in action.items():
        if key in BUTTONS and type(v) is bool:
            continue
        if key in LIMITS and type(v) in (int, float) and LIMITS[key][0] <= v <= LIMITS[key][1]:
            if key not in ("frames", "slot", "blessing") or type(v) is int:
                continue
        raise ValueError(f"Invalid input {key}={v!r}")
    return {"frames": 6, "picture": True, **action}


def picture_ready(png):
    # UE creates the file before releasing its exclusive Windows write handle.
    try:
        with png.open("rb") as stream:
            if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                return False
            stream.seek(-8, 2)
            return stream.read() == b"IEND\xaeB\x60\x82"
    except (FileNotFoundError, PermissionError):
        return False


def observe(folder, turn=None, worker=None):
    if turn is None:
        turn = max((int(p.stem[6:]) for p in folder.glob("state-*.json")), default=0)
    path = folder / f"state-{turn}.json"
    # A busy workstation can stall mid-turn on asset streaming. Keep polling
    # for exit or cancellation, with a ceiling below the game's idle timeout.
    end = time.monotonic() + (1020 if turn == 0 else 150)
    while time.monotonic() < end:
        if path.exists():
            state = read(path)
            if state["turn"] != turn:
                raise ValueError("Wrong observation sequence")
            if not state["picture"]:
                return state
            png = folder / f"frame-{turn}.png"
            if picture_ready(png):
                return {**state, "image": str(png)}
        if (worker and worker.poll() is not None) or (folder / "closed.json").exists():
            break
        if (folder / "stop").exists() and not path.exists():
            break
        time.sleep(.025)
    raise RuntimeError(f"No complete observation {turn}. See {folder}/game.log and worker.log")


def act(folder, turn, action, worker=None):
    if turn < 0 or not (folder / f"state-{turn}.json").is_file():
        raise ValueError("Observe the current turn before acting")
    if (folder / f"action-{turn}.json").exists():
        raise ValueError("Turn already played")
    if worker is None and read(folder / "match.json")["driver"] != "interactive":
        raise ValueError("This run has a scripted driver")
    state = observe(folder, turn, worker)
    if state["winner"] >= 0 or any((folder / name).exists() for name in ("stop", "closed.json")):
        raise ValueError("This match has ended")
    publish(folder / f"action-{turn}.json", validate(action))
    return observe(folder, turn + 1, worker)


def decide(s, style):
    # Scripted baselines consume precisely the observations exposed to a caller.
    t = s["turn"]
    bold = style == "brawler"
    if s["dead"] or s["countdown"] or not s["wave"]:
        return dict(frames=24, blessing=(3 if bold else 1) if s["pick"] else 0)
    if not s["visible"]:
        # Leave the start along its sightline, then sweep for the next fight.
        stuck = s["speed"] < 60 and s["seconds"] > 5
        return dict(frames=9, forward=.85, yaw=62 if stuck else 0 if s["seconds"] < 5 else 15,
                    jump=stuck, dash=bold and not stuck and s["dash"] >= 1 and t % 11 == 0,
                    pitch=-s["pitch"], reload=s["ammo"] < 3 and s["reload"] <= 0)
    target = min(s["visible"], key=lambda x: x["metres"])
    d = target["metres"]
    close = target["kind"] == "cracked" and (bold or d < 2)
    return dict(frames=5 if bold else 6, yaw=target["yaw"], pitch=target["pitch"],
                forward=1 if close or d > (4 if bold else 10) else -.2,
                right=0 if close else (.28 if t % 14 < 7 else -.28),
                fire=not close, aim=not bold, fist=d < 1.9,
                dash=(close or (bold and target["kind"] == "windup")) and 4 < d < 8 and s["dash"] >= 1,
                bell=bold and not close and d < 9 and s["bell"] <= 0 and s["mode"] != "duel",
                throw=bold and 3 < d < 9 and s["tinder"] <= 0)


def report(folder):
    states = [read(folder / f"state-{n}.json") for n in range(len(list(folder.glob("state-*.json"))))]
    if not states:
        raise ValueError("No observations yet")
    last = states[-1]
    if any(s["turn"] != n or s["mode"] != last["mode"] or s["map"] != last["map"]
           or (n and s["seconds"] <= states[n-1]["seconds"]) for n, s in enumerate(states)):
        raise ValueError("Broken observation history")
    def first(predicate):
        return next((round(s["seconds"], 2) for s in states if predicate(s)), None)
    build = read(folder / "build.json") if (folder / "build.json").exists() else {}
    return dict(run=folder.name, **read(folder / "match.json"), **build,
                instant_hits=last.get("instant_hits"), instant_shots=last.get("instant_shots"),
                outcome="unfinished" if last["winner"] < 0 else
                "won" if last["winner"] in (0, last["seat"]) else "lost",
                **{k: last[k] for k in ("map", "mode", "skill", "hero", "turn", "seconds", "wave",
                                       "score", "rival", "shots", "hits", "breaks", "deaths", "releases")},
                first_contact_s=first(lambda s: s["visible"]), first_hit_s=first(lambda s: s["hits"]),
                first_payoff_s=first(lambda s: s["score"] or s["releases"] or s["breaks"]),
                review=read(folder / "review.json") if (folder / "review.json").exists() else None)


def verify(folder):
    """Check a completed match against its input trail, screenshots and Unreal log."""
    summary = report(folder)
    if summary["outcome"] == "unfinished" or not summary["turn"]:
        raise ValueError("No completed round")
    if read(folder / "closed.json")["worker_exit"] != 0:
        raise ValueError("Worker failed")
    for n in range(summary["turn"] + 1):
        state = read(folder / f"state-{n}.json")
        if state["picture"] and not picture_ready(folder / f"frame-{n}.png"):
            raise ValueError(f"Missing or incomplete picture at turn {n}")
        if n < summary["turn"]:
            validate(read(folder / f"action-{n}.json"))
            if state["winner"] >= 0:
                raise ValueError(f"Unexpected action at turn {n}")
    log = (folder / "game.log").read_text(encoding="utf8", errors="replace")
    marker = f"FB_EVENT hall_finished winner={state['winner']} wave={state['wave']}"
    if marker not in log:
        raise ValueError("No matching round result in the engine log")
    if summary["instant_hits"] is not None and not 0 <= summary["instant_hits"] <= summary["instant_shots"]:
        raise ValueError("Inconsistent shot counters")
    return dict(run=folder.name, verified_turns=summary["turn"], engine_result=marker)


def show(obj):
    print(json.dumps(obj, default=str), flush=True)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def player_view(state, screen):
    if not screen:
        return state
    return dict(turn=state["turn"], image=state["image"], finished=state["winner"] >= 0)


def play(folder, args, controller=decide, metadata=None):
    level = MAPS[args.map or ("twin" if args.mode == "duel" else "hall")]
    folder.mkdir(parents=True)
    show({"run": folder.name, "folder": folder})
    screen = getattr(args, "screen", False)
    film = getattr(args, "film", False)
    if screen and args.driver != "interactive":
        raise ValueError("Screen play needs an interactive driver")
    publish(folder / "match.json", dict(driver=args.driver, screen=screen, film=film, **(metadata or {})))
    with (folder / "worker.log").open("w") as log:
        worker = subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", str(ROOT / "tools/ue-agent.ps1"), "-RunDir", str(folder), "-Mode", args.mode,
            "-Level", level, "-Skill", str(args.skill)] + (["-Film"] if film else []),
            stdout=log, stderr=subprocess.STDOUT)
        try:
            state = observe(folder, 0, worker)
            publish(folder / "build.json", dict(
                dll_sha256=digest(ROOT / "engine/Binaries/Win64/UnrealEditor-Firebird.dll"),
                map_sha256=digest(ROOT / f"engine/Content/Firebird/Maps/{level}.umap")))
            if (state["mode"], state["map"], state["skill"]) != (
                    args.mode, level, 0 if args.mode == "siege" else args.skill):
                raise RuntimeError(f"Wrong match: {state}")
            if film and state.get("film_frame") != 0:
                raise RuntimeError("Rebuild the editor for continuous frame capture")
            show(player_view(state, screen))
            if args.driver == "interactive":
                while worker.poll() is None and not (folder / "stop").exists():
                    if (folder / f"state-{state['turn']+1}.json").exists():
                        state = observe(folder, state["turn"] + 1, worker)
                        if state["winner"] >= 0:
                            break
                    time.sleep(.1)
            else:
                while state["winner"] < 0 and state["seconds"] < args.seconds:
                    action = controller(state, args.driver)
                    action["picture"] = film or state["turn"] % 25 == 0
                    state = act(folder, state["turn"], action, worker)
        finally:
            (folder / "stop").touch()
            code = worker.wait(timeout=930)
            publish(folder / "closed.json", {"worker_exit": code})
        if code:
            raise RuntimeError(f"Worker failed. See {folder}/worker.log")
    result = report(folder)
    publish(folder / "report.json", result)
    show(result)
    if result["outcome"] == "unfinished":
        return 2
    show(verify(folder))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    panel = commands.add_parser("panel", help="Play four Duel matches and compare pacing and difficulty")
    panel.add_argument("run")
    panel.add_argument("--map", choices=MAPS, default="twin")
    panel.add_argument("--seconds", type=int, default=120, help="time budget per match (longer rule sets need more)")
    p = commands.add_parser("play")
    p.add_argument("--screen", action="store_true", help="Interactive PNG-only observations")
    p.add_argument("--film", action="store_true", help="Save every rendered gameplay frame")
    p.add_argument("run")
    p.add_argument("--mode", choices=["duel", "rush", "siege"], default="duel")
    p.add_argument("--map", choices=MAPS)
    p.add_argument("--skill", type=int, choices=range(1, 5), default=2)
    p.add_argument("--driver", choices=["interactive", "brawler", "marksman"], default="interactive")
    p.add_argument("--seconds", type=int, default=120, help="simulated time budget for scripted play")
    for name in ("observe", "act", "stop", "report", "review", "verify"):
        p = commands.add_parser(name)
        p.add_argument("run")
        if name == "act":
            p.add_argument("turn", type=int)
            p.add_argument("action", help="JSON or - to read stdin")
        elif name == "review":
            p.add_argument("rematch", choices=["yes", "no", "unsure"])
            p.add_argument("--turn", type=int, required=True)
            for field in ("highlight", "friction", "next"):
                p.add_argument("--" + field, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", args.run):
        parser.error("Use a short run name with letters, digits, - or _")
    folder = RUNS / args.run
    if args.cmd == "panel":
        if not 1 <= args.seconds <= 900:
            parser.error("Use a scripted time budget of 1 to 900 seconds")
        runs = []
        status = 0
        # The UE lock is released between matches, so a game rebuild could slip in and split
        # the panel across two builds. tools/ue-build.ps1 waits while this hold names a live process.
        hold = RUNS / ".build-hold"
        RUNS.mkdir(parents=True, exist_ok=True)
        # An experiment (tools/experiment.py) may already hold it across several panels: leave that alone.
        mine = not hold_alive(hold)
        if mine:
            hold.write_text(str(os.getpid()), encoding="utf-8")
        try:
            for driver in ("brawler", "marksman"):
                for skill in (1, 4):
                    name = f"{args.run}-{driver}-{skill}"
                    if len(name) > 48:
                        parser.error("Panel names must leave room for the driver and skill")
                    runs.append(name)
                    match = argparse.Namespace(mode="duel", map=args.map, driver=driver, skill=skill, seconds=args.seconds)
                    status = max(status, play(RUNS / name, match))
        finally:
            if mine:
                hold.unlink(missing_ok=True)
        result = subprocess.run([sys.executable, "-I", str(ROOT / "tools/fun_signals.py"), *runs])
        return result.returncode or status
    if args.cmd == "play":
        if not 1 <= args.seconds <= 900:
            parser.error("Use a scripted time budget of 1 to 900 seconds")
        return play(folder, args)
    if not (folder / "match.json").is_file():
        parser.error("Unknown run")
    screen = read(folder / "match.json").get("screen", False)
    if args.cmd == "observe":
        show(player_view(observe(folder), screen))
    elif args.cmd == "act":
        action = validate(json.loads(sys.stdin.read() if args.action == "-" else args.action))
        if screen:
            action["picture"] = True
        show(player_view(act(folder, args.turn, action), screen))
    elif args.cmd == "stop":
        (folder / "stop").touch()
    elif args.cmd == "verify":
        show(verify(folder))
    else:
        if screen and not (folder / "closed.json").exists():
            raise ValueError("Screen-only match in progress")
        if args.cmd == "review":
            if args.turn < 1 or not (folder / f"state-{args.turn}.json").is_file():
                parser.error("Cite an observed turn after a move")
            publish(folder / "review.json", {k: v for k, v in vars(args).items() if k not in ("cmd", "run")})
            if (folder / "report.json").exists():
                tmp = folder / "report-reviewed.tmp"
                tmp.write_text(json.dumps(report(folder), indent=2), encoding="utf8")
                tmp.replace(folder / "report.json")
        show(report(folder))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"Firebird agent: {exc}", file=sys.stderr)
        sys.exit(1)
