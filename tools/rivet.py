"""RIVET matchday. Local serial qualifiers, verified film, table and replay markers."""
import argparse
import inspect
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent
import fun_signals

OUT = agent.ROOT / "captures/league"
CLUBS = dict(foundry="Aggressive", spire="Sniper", atlas="Explorer",
             vector="Competitive", fuse="Creative", lantern="Beginner")


class Player:
    def __init__(self, route="lane"):
        self.route = route
        self.search = self.lock = 0
        self.lives = 0

    def __call__(self, s, club):
        # One decision per burst. No access to the rival outside screen contacts.
        if s["turn"] == 0:
            return dict(frames=90)
        if s["dead"]:
            return dict(frames=8)
        if self.lives != s["deaths"]:
            self.lives, self.search, self.lock = s["deaths"], 0, 0
        if not s["visible"]:
            self.lock = 0
            self.search += 1
            i = self.search
            if self.route == "lane" and not self.lives and not s["score"]:
                opening = [(17, 0), (13, -80), (11, -26), (9, -20)]
                if i <= len(opening):
                    length, yaw = opening[i-1]
                    return dict(frames=length, forward=.86, yaw=yaw,
                                jump=i == 3 and club not in ("lantern", "spire"))
            stuck = s["speed"] < 65
            direction = -1 if club in ("atlas", "fuse", "vector") else 1
            if club == "atlas" and (i // 9) % 2:
                direction *= -1
            return dict(frames=9, forward=.85, yaw=direction * (66 if stuck else 19),
                        pitch=-s["pitch"], jump=stuck and club != "lantern",
                        dash=club in ("foundry", "atlas") and i % 8 == 0 and not stuck,
                        reload=s["ammo"] < 4 and s["reload"] <= 0)
        self.lock += 1
        target = s["visible"][0]
        d = target["metres"]
        beginner, sniper = club == "lantern", club == "spire"
        forward = dict(foundry=1, spire=-.45 if d < 12 else 0, atlas=.7,
                       vector=.5 if d > 8 else -.25, fuse=.9, lantern=.2)[club]
        stride = dict(foundry=.22, spire=0, atlas=.75, vector=.65, fuse=.5, lantern=0)[club]
        return dict(frames=10 if beginner else 6 if sniper else 5,
                    yaw=target["yaw"] * (.6 if beginner else 1),
                    pitch=target["pitch"] * (.6 if beginner else 1),
                    right=stride * (1 if self.lock % 6 < 3 else -1), forward=forward,
                    aim=sniper or club == "vector", fire=not beginner or self.lock > 1,
                    dash=club == "foundry" and 5 < d < 9 and self.lock == 1,
                    throw=club == "fuse" and 3 < d < 14 and s["tinder"] <= 0,
                    jump=club == "fuse" and self.lock == 2,
                    fist=club in ("foundry", "fuse") and d < 1.8,
                    reload=s["ammo"] == 0 and s["reload"] <= 0)


def name(value):
    if not re.fullmatch("[a-zA-Z0-9_-]{1,30}", value):
        raise ValueError("Use a short name with letters, digits, dash or underscore")
    return value


def frames(folder, turns):
    """Both intermediate and decision frames belong to the same UE clock."""
    images, events, score = [], [], (0, 0)
    for i in range(turns + 1):
        s = agent.read(folder / f"state-{i}.json")
        n = s["film_frame"]
        if not (len(images) <= n <= len(images) + 89) or (i == 0 and n):
            raise ValueError(f"Broken film clock at {i}")
        images.extend(folder / f"film-{f}.png" for f in range(len(images), n))
        images.append(folder / f"frame-{i}.png")
        now = (s["score"], s["rival"])
        if now != score:
            if (now[0]-score[0], now[1]-score[1]) not in ((1, 0), (0, 1)):
                raise ValueError("Score jumped")
            events.append(dict(frame=n, turn=i, score=list(now), side=int(now[1] > score[1])))
            score = now
    for image in images:
        if not agent.picture_ready(image):
            raise ValueError(f"Gap in film at {image}")
    return images, events


def fixture(run):
    folder = agent.RUNS / name(run)
    agent.verify(folder)
    s = agent.report(folder)
    if (s["driver"] not in CLUBS or s["mode"] != "duel" or s["map"] != agent.MAPS["twin"]
            or s["skill"] != 4 or max(s["score"], s["rival"]) != 3
            or (s["outcome"] == "won") != (s["score"] > s["rival"])):
        raise ValueError(f"Wrong fixture or score for {run}")
    images, events = frames(folder, s["turn"])
    stats = fun_signals.signals(folder)
    return dict(run=run, club=s["driver"], hero=s["hero"], route=s["route"],
                build=[s["dll_sha256"], s["map_sha256"]], policy=s["policy"],
                points=3 if s["outcome"] == "won" else 0, tags=s["score"], against=s["rival"],
                frames=len(images), events=events,
                stats={k:stats[k] for k in ("first_contact_s", "engaged_share", "stuck_share",
                      "hurt_unseen_share", "lead_changes", "accuracy", "seconds", "flags")})


def rank(rows):
    if len({r["club"] for r in rows}) != len(rows):
        raise ValueError("Duplicate club")
    for key in ("hero", "route", "build", "policy"):
        if any(row[key] != rows[0][key] for row in rows):
            raise ValueError(f"Mismatched {key}, keep separate tables")
    def record(r):
        return r["points"], r["tags"] - r["against"], r["tags"]
    rows = sorted(rows, key=record, reverse=True)
    for i, r in enumerate(rows):
        r["rank"] = rows[i-1]["rank"] if i and record(r) == record(rows[i-1]) else i+1
    return rows


def play(run, club, route):
    args = argparse.Namespace(mode="duel", map="twin", skill=4, film=True, driver=club, seconds=120)
    import hashlib
    policy = hashlib.sha256(inspect.getsource(Player).replace("\r", "").encode()).hexdigest()
    result = agent.play(agent.RUNS / name(run), args, Player(route), dict(route=route, policy=policy))
    if result:
        raise ValueError(f"Unfinished {run}. Keep it out of the standings.")


def compare(before, after, change):
    """Within-club deltas only. A changed route and changed game would confound the read."""
    def index(table):
        if not table["complete"]:
            raise ValueError("Comparison needs complete matchdays")
        rows = rank([dict(r) for r in table["rows"]])
        if {r["club"] for r in rows} != set(CLUBS):
            raise ValueError("Missing club")
        return {r["club"]:r for r in rows}
    left, right = index(before), index(after)
    a, b = left["foundry"], right["foundry"]
    fields = {"hero", "build", "route", "policy"}
    changed = {k for k in fields if a[k] != b[k]}
    if changed != {change} and not (not changed and change == "repeat"):
        raise ValueError(f"Expected {change}, observed changes to {sorted(changed)}")
    rows = []
    for club in CLUBS:
        old, new = left[club]["stats"], right[club]["stats"]
        delta = {k:round(new[k]-old[k],3) if new[k] is not None and old[k] is not None else None
                 for k in ("first_contact_s","engaged_share","stuck_share","hurt_unseen_share","lead_changes")}
        rows.append(dict(club=club, delta=delta, now_flagged=new["flags"]))
    return dict(before=before["day"],after=after["day"],change=change,rows=rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="op", required=True)
    c = sub.add_parser("compare")
    c.add_argument("before",type=name)
    c.add_argument("after",type=name)
    c.add_argument("--change", choices=["build","route","repeat","policy"],required=True)
    for op in ("play", "season", "table"):
        c = sub.add_parser(op)
        c.add_argument("id", type=name)
        if op == "table":
            c.add_argument("runs", nargs="+")
        else:
            c.add_argument("--route", choices=("lane", "sweep"), default="lane")
            if op == "play":
                c.add_argument("club", choices=CLUBS)
    args = p.parse_args()
    if args.op == "compare":
        result = compare(agent.read(OUT/args.before/"table.json"),agent.read(OUT/args.after/"table.json"),
                         args.change)
        print(json.dumps(result,indent=2))
        return
    if args.op == "play":
        play(args.id, args.club, args.route)
        agent.show(fixture(args.id))
        return
    if args.op == "season":
        runs = []
        for club in CLUBS:
            run = name(args.id + "-" + club)
            retry = 0
            while (agent.RUNS / run / "closed.json").exists():
                prior = agent.RUNS / run
                if (prior / "state-0.json").is_file() and agent.report(prior)["outcome"] != "unfinished":
                    break
                retry += 1
                run = name(f"{args.id}-{club}-{retry}")
            if not (agent.RUNS / run).exists():
                play(run, club, args.route)
            row = fixture(run)
            if row["route"] != args.route or row["club"] != club:
                raise ValueError("Existing match is a different fixture")
            runs.append(run)
    else:
        runs = args.runs
    rows = rank([fixture(run) for run in runs])
    dest = OUT / args.id
    dest.mkdir(parents=True, exist_ok=True)
    table = dict(day=args.id, complete=len(rows) == len(CLUBS), fps=30, rows=rows)
    path = dest / "table.json"
    if path.exists():
        if agent.read(path) != table:
            raise ValueError("Choose a new matchday id, table is frozen")
    else:
        agent.publish(path, table)
    print(path)
    for row in rows:
        print(row["rank"], row["club"], row["tags"], "-", row["against"], row["points"], "points")


if __name__ == "__main__":
    main()
