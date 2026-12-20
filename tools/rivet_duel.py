"""Run two real-time RIVET seats in the Windows package. No editor, renderer or game patch."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rivet


def check(result, left, right):
    tags = result["tags"]
    if (result["map"] != "L_TownTwinDay" or result["policy"] != "rivet-rt2" or
            (result["left"], result["right"]) != (left.upper(), right.upper()) or
            not re.fullmatch("[12]{3,5}", tags) or int(tags[-1]) != result["winner"] or
            tags.count(tags[-1]) != 3 or tags.count(str(3-result["winner"])) >= 3):
        raise ValueError(f"Invalid fixture: {result}")
    return tags.count("1"), tags.count("2")


def run(package, left, right, dest, timeout, film=False):
    exe = package/"Firebird/Binaries/Win64/Firebird.exe"
    dest.mkdir(parents=True, exist_ok=False)
    log = dest/"match.log"
    argv = [str(exe), "/Game/Firebird/Maps/L_TownTwinDay", f"-FBRivet={right}",
            f"-FBRivetWatch={left}", "-FBRivetTrace", "-unattended", "-nosound",
            "-NoSplash", "-benchmark", "-fps=30", "-NoSteam", "-NoCrashDialog", "-LogCmds=LogConfig off",
            f"-abslog={log}", "-FORCELOGFLUSH", f"-UserDir={dest / 'profile'}"]
    if film:
        (dest/"profile/Saved/Rivet/film").mkdir(parents=True)
        argv.extend(["-FBRivetFilm","-RenderOffscreen","-windowed","-ResX=960","-ResY=540"])
    else:
        argv.append("-nullrhi")
    with subprocess.Popen(argv, cwd=exe.parent, env={k:v for k,v in os.environ.items()
                          if not k.startswith("ARCADE_")}, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS) as game:
        try:
            end = time.monotonic()+timeout
            while time.monotonic()<end:
                text = log.read_text(errors="replace") if log.exists() else ""
                match = re.search(r"RIVET_RESULT (\{[^\r\n]+\})", text)
                if match:
                    if film:
                        time.sleep(.6)  # finish the last queued screenshot
                    result = json.loads(match[1])
                    score = check(result, left, right)
                    for i, name in enumerate((left,right)):
                        if name == "crown":
                            continue
                        actions = [line for line in text.splitlines() if f"RIVET_INPUT seat={i} " in line]
                        if not actions or any("seen=0" in a and "fire=1" in a for a in actions):
                            raise RuntimeError(f"Missing or invalid decision trace for {name}")
                    saved = list((dest/"profile/Saved/Rivet").glob("*.json"))
                    if len(saved)!=1 or json.loads(saved[0].read_text())!=result:
                        raise ValueError("Saved match differs from game log")
                    (dest/"result.json").write_text(json.dumps(result, indent=2))
                    print(f"{left} {score[0]}-{score[1]} {right} in {result['seconds']}s",flush=True)
                    return result
                if re.search(r"RIVET_INPUT seat=\d t=([3-9]\d\d|\d{4,})\.", text):
                    raise TimeoutError(f"No result after five game minutes. See {log}")
                if game.poll() is not None:
                    raise RuntimeError(f"Game exited {game.returncode}. See {log}")
                time.sleep(.25)
            raise TimeoutError(f"Incomplete fixture. See {log}")
        finally:
            if game.poll() is None:
                game.terminate()


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("package",type=Path)
    p.add_argument("fixture",type=rivet.name)
    p.add_argument("left",choices=rivet.CLUBS)
    p.add_argument("right",choices=[*rivet.CLUBS,"crown"])
    p.add_argument("--swap",action="store_true")
    p.add_argument("--film",action="store_true",help="record the first seat's game view at 30 fps")
    p.add_argument("--timeout",type=int,default=180)
    a=p.parse_args()
    if a.left==a.right or (a.swap and a.right=="crown"):
        p.error("Use distinct clubs. Crown can only defend.")
    root=rivet.OUT/"duels"/a.fixture
    run(a.package.resolve(),a.left,a.right,root/"home",a.timeout,a.film)
    if a.swap:
        run(a.package.resolve(),a.right,a.left,root/"away",a.timeout,a.film)
