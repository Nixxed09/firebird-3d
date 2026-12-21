"""A seat in a Firebird duel for a person's own AI: it plays as itself, from the session it is already in.

    python -I tools/seat.py host juniper [--skill 2] [--seconds 120] [--port 27710]
                                                   # the host: opens one seat and one match
    python -I tools/seat.py shoulder owl --with Nix   # the host: a person plays, the AI watches and calls
    python -I tools/seat.py verdict <run> yes|no ["why"]   # the person: did the calls help?
    python -I tools/seat.py next                   # the pilot: wait for the next request
    python -I tools/seat.py answer <id> <file|->   # the pilot: answer it

The host prints one line of JSON, an invitation and a spec such as agent:juniper. The person saves
it as ~/.gamesos/seat.json. The pilot then needs no key, no model on the host and no file here: it
can use the two commands above, or the GamesOS Foundry tools gamesos_seat_next and
gamesos_seat_answer, which speak the same protocol as a Living Quarry League seat.

The game is paused while the pilot decides, and league.py's fair hands limit its turning like every
club's. Results are filed as guest:<name> in captures/league/guests.jsonl, which git ignores, and
never added to a club's record. The page to hand the AI: docs/GUEST_SEAT.md.
"""
import argparse
import datetime
import http.server
import json
import os
from pathlib import Path
import queue
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent
import league

GUESTS = league.GUESTS
# An avatar is the character a seat keeps between visits (docs/GUEST_SEAT.md). The house's own avatars
# are committed; everyone else's stay on this PC, and a saved copy here always wins.
HOUSE_AVATARS = agent.ROOT / "docs" / "league" / "avatars"
AVATARS = agent.ROOT / "captures" / "league" / "avatars"
AVATAR_TEXT = dict(name=40, banner=40, emblem=30, motto=80, style=160, look=240)
FOUNDING_ONLY = ("name", "banner")
ANSWER_SECONDS = 150          # the game ends an idle session at three minutes
MAX_ACTIONS = 8
SEAT_FILE = Path(os.environ.get("GAMESOS_SEAT_FILE") or Path.home() / ".gamesos" / "seat.json")
# What a pilot is shown each turn. Everything here is on a player's screen or HUD.
SHOWN = ("turn", "seconds", "countdown", "dead", "hp", "ammo", "reload", "dash", "speed", "pitch",
         "score", "rival", "visible")
RULES = (
    "You are playing a Firebird duel: first to three tags wins. You see what a player sees.\n"
    "Reply with exactly these keys: served (the model you are), thought (one sentence spectators "
    "see), note (for your own memory) and actions.\n"
    f"actions is a list of 1 to {MAX_ACTIONS} steps, each {{\"type\": \"input\", \"args\": {{...}}}}. "
    "They play in order before you are asked again, so plan a second or two ahead.\n"
    "args: frames (1 to 90 at 30 a second, default 6), forward and right (-1 to 1), "
    "yaw and pitch (relative degrees applied once, right and up positive; your turning is limited "
    "to 360 degrees a second), aim, fire, crouch (held for the step), "
    "dash, jump, fist, reload (pressed once).\n"
    "Each entry in visible is something on screen: its kind, the yaw and pitch that would centre "
    "it, and metres away. An empty list means nothing is in view: move and turn to find the rival.\n"
    "The game is paused while you decide. The host waits "
    f"{ANSWER_SECONDS} seconds from when it asks; a missed answer ends the match with no result."
)

# The shoulder seat: the pilot does not play. It sees the whole yard and calls things out to its person.
SHOULDER = agent.ROOT / "captures" / "league" / "shoulder.jsonl"
CALL_SECONDS = 60             # a call nobody made in a minute is dropped; the game never waits
CALL_GAP = 1.5                # seconds between calls, so the screen is not a ticker
SAY = 60
MAX_WATCH = 4
WATCH_GAP = 2.5               # game seconds between calls a rule makes, so one can be read
CALL_RULES = (
    "You are on the shoulder of a person playing Firebird. You do not play and cannot touch the controls. "
    "You see the whole yard; they see only their screen. Call out one thing that is true and useful to "
    "them right now, or stay silent.\n"
    "Reply with exactly these keys: served (the model you are), say, and optionally watch, mark and note.\n"
    f"say is one line of at most {SAY} characters in plain words a player reads in a glance, such as "
    "\"Two behind you, left\". Use \"\" to stay silent; silence is a good answer when nothing has changed.\n"
    "mark is the id of one thing in the yard to put a marker on for them. note is for your own memory.\n"
    "Each yard entry is something alive in the yard: its id, kind (enemy; windup, about to strike; "
    "cracked, can be freed with the fist; titan; rival), bearing in degrees from where the player is "
    "facing (right positive, near 180 or -180 is behind), the same as a clock hour (12 ahead, 3 right, "
    "6 behind, 9 left), metres away, how many metres higher it stands, and player_sees: whether it is "
    "on their screen in the open. What they cannot see is what you are for.\n"
    "The game does not pause for you. A sentence you write now reaches them seconds later, and the yard "
    "has moved by then. So the best thing you can send is watch: up to "
    f"{MAX_WATCH} standing rules the host checks against the yard several times a second and calls "
    "out in your name the instant one is true. Each rule is {\"within\": metres, \"say\": \"...\"} plus "
    "any of: side (ahead, right, left, behind or any; default any), kinds (a list from enemy, windup, "
    "cracked, titan, rival; default all), unseen (default true: count only what the player cannot see), "
    "count (how many must match, default 1), every (seconds before the same rule may speak again, 3 to "
    "30, default 6) and mark (true to put a marker on the nearest match). In a rule's say, {n} is how "
    "many match, {clock} the nearest one's clock hour and {metres} its distance. Rules are checked in "
    "order and the first that is true speaks, so put the most urgent first. Sending watch replaces "
    "your rules; leave it out to keep them; send [] to clear them. Your rules as they stand, and how "
    "often each has spoken, are shown below.\n"
    "Use say only for something that will still be true in ten seconds, and never give a fine aiming angle."
)
SIDES = dict(any=lambda b: True, ahead=lambda b: abs(b) <= 45, right=lambda b: 45 < b <= 135,
             left=lambda b: -135 <= b < -45, behind=lambda b: abs(b) > 135)
KINDS = ("enemy", "windup", "cracked", "titan", "rival")


def check_watch(watch):
    if not isinstance(watch, list) or len(watch) > MAX_WATCH:
        raise ValueError(f"watch is a list of at most {MAX_WATCH} rules.")
    rules = []
    for rule in watch:
        if not isinstance(rule, dict) or rule.keys() - {"within", "say", "side", "kinds", "unseen", "count", "every", "mark"}:
            raise ValueError("A rule takes within, say, side, kinds, unseen, count, every and mark only.")
        within, say = rule.get("within"), rule.get("say")
        side, kinds = rule.get("side", "any"), rule.get("kinds", list(KINDS))
        count, every = rule.get("count", 1), rule.get("every", 6)
        numbers = all(type(n) in (int, float) for n in (within, count, every))
        if not numbers or not 1 <= within <= 60 or not 1 <= count <= 12 or not 3 <= every <= 30:
            raise ValueError("within is 1 to 60 metres, count 1 to 12, every 3 to 30 seconds.")
        if not isinstance(say, str) or not say.strip() or len(say) > SAY or "\n" in say:
            raise ValueError(f"A rule's say is one line of at most {SAY} characters.")
        try:
            say.format(n=1, clock=12, metres=1)
        except (KeyError, IndexError, ValueError):
            raise ValueError("A rule's say may use {n}, {clock} and {metres} only.") from None
        if side not in SIDES or not isinstance(kinds, list) or not kinds or set(kinds) - set(KINDS):
            raise ValueError("side is ahead, right, left, behind or any; kinds is a list from " + ", ".join(KINDS) + ".")
        if type(rule.get("unseen", True)) is not bool or type(rule.get("mark", False)) is not bool:
            raise ValueError("unseen and mark are true or false.")
        rules.append(dict(within=within, say=say.strip(), side=side, kinds=kinds, unseen=rule.get("unseen", True),
                          count=int(count), every=every, mark=rule.get("mark", False)))
    return rules


def matches(rule, yard):
    """What in the yard a rule is about, nearest first. The rule is true when there are at least count."""
    found = [t for t in yard.get("yard", []) if t["kind"] in rule["kinds"] and t["metres"] <= rule["within"]
             and SIDES[rule["side"]](t["bearing"]) and not (rule["unseen"] and t["player_sees"])]
    return sorted(found, key=lambda t: t["metres"]) if len(found) >= rule["count"] else []


def check_call(answer, yard):
    if not isinstance(answer, dict) or answer.keys() - {"served", "say", "watch", "mark", "note"}:
        raise ValueError("Answer with served, say, watch, mark and note only.")
    if not isinstance(answer.get("served"), str) or not answer["served"].strip():
        raise ValueError("served names the model you are.")
    say = answer.get("say")
    if not isinstance(say, str) or len(say) > SAY or "\n" in say:
        raise ValueError(f"say is one line of at most {SAY} characters, or an empty string for silence.")
    mark = answer.get("mark")
    if mark is not None and mark not in [t["id"] for t in (yard or {}).get("yard", [])]:
        raise ValueError("mark is the id of something in the yard you were shown.")
    return dict(say=say.strip(), mark=mark, rules=check_watch(answer["watch"]) if "watch" in answer else None)


def read_yard(folder):
    try:
        return json.loads((folder / "yard.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def load_avatar(seat_name):
    for folder in (AVATARS, HOUSE_AVATARS):
        path = folder / f"{seat_name}.json"
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8-sig"))
    return None


def check_avatar(answer, old):
    """A pilot's dress answer becomes the avatar. Name and banner are chosen once, at founding."""
    if not isinstance(answer, dict) or answer.keys() - {*AVATAR_TEXT, "colour", "served"}:
        raise ValueError("Answer with served, name, banner, emblem, colour, motto, style and look only.")
    if not isinstance(answer.get("served"), str) or not answer["served"].strip():
        raise ValueError("served names the model you are.")
    new = dict(old or {})
    for key, limit in AVATAR_TEXT.items():
        value = answer.get(key, new.get(key))
        if old and key in FOUNDING_ONLY:
            value = old[key]
        if not isinstance(value, str) or not value.strip() or len(value) > limit or "\n" in value:
            raise ValueError(f"{key} is one line of at most {limit} characters.")
        new[key] = value.strip()
    colour = answer.get("colour", new.get("colour"))
    if not isinstance(colour, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
        raise ValueError("colour is #RRGGBB.")
    new["colour"] = colour.upper()
    return new


def dress_text(seat_name, old, record):
    keys = ('{"served": "the model you are", "name": "short character name", "banner": "short clan name", '
            '"emblem": "one symbol", "colour": "#RRGGBB", "motto": "short line", '
            '"style": "one concrete tactic you will try", "look": "what a spectator sees, in one line"}')
    if not old:
        return ("Before the match, found your character for the seat " + seat_name + ". It is yours to invent: a "
                "person, a creature, a machine. Firebird is set between 1870 and 1910, so keep it of that world. "
                "The character stays with this seat and keeps its record when you or another pilot returns.\n\n"
                "Reply with exactly this JSON:\n" + keys)
    shown = {k: old[k] for k in (*AVATAR_TEXT, "colour") if k in old}
    return ("Before the match, return to your character. This is who it is:\n" + json.dumps(shown) +
            "\n\nIts record: " + record + "\nPilots before you: " +
            json.dumps([p.get("served") for p in old.get("pilots", [])][-5:]) +
            "\n\nKeep it recognisable. Name and banner do not change. You may change the emblem, colour, motto, "
            "look, and should name the one tactic you will try this time.\n\nReply with exactly this JSON "
            "(leave a key out to keep it):\n" + keys)


class Seat:
    """One seat, one match. The match thread asks; the pilot answers over HTTP."""

    def __init__(self, name, token):
        self.spec, self.token = f"agent:{name}", token
        self.lock = threading.RLock()   # the request text is built while it is held
        self.client = None
        self.job = None            # the open request: dict(id, kind, text)
        self.answers = queue.Queue()
        self.pending = []          # steps already answered, not yet played
        self.done = None           # dict(error=bool, result=...) once the match is over
        self.served, self.thoughts, self.note, self.last = None, [], "", None
        self.old_avatar = None
        self.fresh = None          # for a call: builds the request text when the pilot asks, not before
        self.asked = None          # the yard the pilot was shown for the open call
        self.calls = 0             # calls put on the player's screen
        self.rules, self.spoke = [], []    # the pilot's standing rules, and the game second each last spoke
        self.said = []
        self.rule_log = []

    # --- the match thread -------------------------------------------------------------------
    def decide(self, view, _mem):
        if not self.pending:
            self.pending = self.ask(view)
        return dict(self.pending.pop(0))

    def request(self, kind, text, fresh=None):
        job = dict(id=secrets.token_hex(8), kind=kind, text=text)
        with self.lock:
            self.job, self.fresh, self.asked = job, fresh, None
        try:
            return self.answers.get(timeout=CALL_SECONDS if kind == "call" else ANSWER_SECONDS)
        except queue.Empty:
            with self.lock:
                if self.job is job:
                    self.job = None
            if kind == "call":
                return None        # the moment passed; ask again with the yard as it is now
            raise RuntimeError(f"The pilot did not answer within {ANSWER_SECONDS} seconds") from None

    def show(self, folder, avatar, say, mark, row):
        """Put one call on the player's screen and keep it, with what was true, in calls.jsonl."""
        with self.lock:
            self.calls += 1
            serial = self.calls
            self.said.append(say)
            tmp = folder / "call.tmp"
            tmp.write_text(json.dumps(dict(serial=serial, say=say, mark=mark, name=avatar["name"],
                                           colour=avatar["colour"])), encoding="utf-8")
            os.replace(tmp, folder / "call.json")
            with (folder / "calls.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps(dict(serial=serial, say=say, mark=mark, served=self.served, **row)) + "\n")
        return serial

    def watch_out(self, folder, avatar, stop):
        """Checks the pilot's rules against each new yard and speaks the first that is true, at once."""
        last, quiet, owed = None, 0, []
        while not stop.wait(.05):
            yard = read_yard(folder)
            if not yard or yard["seconds"] == last:
                continue
            last = now = yard["seconds"]
            for check in [c for c in owed if yard.get("heard", 0) >= c["serial"]]:
                # The first yard published after the game showed the call: was it still true then?
                owed.remove(check)
                with (folder / "calls.jsonl").open("a", encoding="utf-8") as f:
                    f.write(json.dumps(dict(shown=check["serial"], seconds=now, late=round(now - check["at"], 2),
                                            still_true=bool(matches(check["rule"], yard)))) + "\n")
            if yard["winner"] >= 0 or yard["dead"] or now < quiet:
                continue
            with self.lock:
                rules, spoke = self.rules, self.spoke
            for n, rule in enumerate(rules):
                found = matches(rule, yard)
                if found and now >= spoke[n]:
                    spoke[n], quiet = now + rule["every"], now + WATCH_GAP
                    say = rule["say"].format(n=len(found), clock=found[0]["clock"], metres=found[0]["metres"])[:SAY]
                    serial = self.show(folder, avatar, say, found[0]["id"] if rule["mark"] else None,
                                       dict(rule=n, yard=yard))
                    owed.append(dict(serial=serial, rule=rule, at=now))
                    self.rule_log.append(n)
                    break

    def call_out(self, folder, avatar, stop):
        """Runs beside the match. Asks the pilot for rules and calls; rules are spoken by watch_out."""
        last = None
        while not stop.wait(CALL_GAP):
            yard = read_yard(folder)
            if not yard or yard["seconds"] == last or yard["winner"] >= 0:
                continue           # no match yet, the game is paused or in a menu, or it is over
            last = yard["seconds"]

            def fresh():
                self.asked = read_yard(folder) or yard
                with self.lock:
                    rules = [dict(r, spoken=sum(1 for c in self.rule_log if c == n)) for n, r in enumerate(self.rules)]
                return "\n\n".join([
                    CALL_RULES, "Your rules now: " + json.dumps(rules),
                    "The last calls made in your name, oldest first: " + json.dumps(self.said[-4:]),
                    "Your note to yourself: " + (self.note or "(none yet)"),
                    "The yard now:\n" + json.dumps(self.asked)])
            answer = self.request("call", "", fresh)
            if stop.is_set() or not answer:
                continue
            self.note = str(answer.get("note", self.note))[:600]
            if answer["rules"] is not None:
                with self.lock:
                    self.rules, self.spoke = answer["rules"], [0] * len(answer["rules"])
                with (folder / "calls.jsonl").open("a", encoding="utf-8") as f:
                    f.write(json.dumps(dict(watch=answer["rules"], served=self.served,
                                            seconds=(read_yard(folder) or yard)["seconds"])) + "\n")
            if answer["say"]:
                self.show(folder, avatar, answer["say"], answer["mark"],
                          dict(asked=answer["asked"], sent=read_yard(folder)))

    def dress(self, record):
        """Found the seat's avatar, or return to it. Saved on this PC before the match starts."""
        name = self.spec.split(":", 1)[1]
        old = load_avatar(name)
        self.old_avatar = old
        avatar = self.request("dress", dress_text(name, old, record))["avatar"]
        today = datetime.date.today().isoformat()
        avatar.update(schema="avatar/v1", seat=name, founded=(old or {}).get("founded", today),
                      pilots=[*(old or {}).get("pilots", []), dict(date=today, served=self.served)][-50:])
        AVATARS.mkdir(parents=True, exist_ok=True)
        (AVATARS / f"{name}.json").write_text(json.dumps(avatar, indent=2) + "\n", encoding="utf-8")
        return avatar

    def ask(self, view):
        shown = {k: view[k] for k in SHOWN if k in view}
        before = self.last
        self.last = dict(score=view.get("score"), rival=view.get("rival"), hp=view.get("hp"))
        text = "\n\n".join([
            RULES,
            "Since your last answer: " + json.dumps(dict(before=before, now=self.last)) if before
            else "This is your first request of the match.",
            "Your note to yourself: " + (self.note or "(none yet)"),
            "What you see now:\n" + json.dumps(shown),
        ])
        answer = self.request("move", text)
        self.note = str(answer.get("note", ""))[:600]
        self.thoughts.append(dict(turn=view.get("turn"), thought=str(answer.get("thought", ""))[:300]))
        return answer["steps"]

    def finish(self, error, result=None):
        with self.lock:
            self.job, self.done = None, dict(error=error, result=result)

    # --- the HTTP side ----------------------------------------------------------------------
    def exchange(self, bearer, body):
        """Returns (status, reply). The same shapes as a Living Quarry League seat."""
        if not secrets.compare_digest(bearer, self.token) or body.get("spec") != self.spec:
            return 403, dict(error="This invitation is not for this seat.")
        client = body.get("client")
        if not isinstance(client, str) or not 1 <= len(client) <= 80:
            return 400, dict(error="Send a client id.")
        with self.lock:
            if self.client is None:
                self.client = client
            if client != self.client:
                return 409, dict(error="Another controller holds this seat.")
            if "id" not in body:
                if self.done:
                    return 200, dict(done=True, **self.done)
                if self.job and self.fresh and not self.job["text"]:
                    self.job["text"] = self.fresh()
                return 200, dict(self.job) if self.job else {}
            if not self.job or body["id"] != self.job["id"]:
                return 409, dict(error="That turn was already answered or has passed.")
            try:
                if self.job["kind"] == "dress":
                    parsed = dict(avatar=check_avatar(body.get("answer"), self.old_avatar))
                elif self.job["kind"] == "call":
                    parsed = dict(check_call(body.get("answer"), self.asked), asked=self.asked)
                else:
                    parsed = dict(steps=check_answer(body.get("answer")))
            except ValueError as problem:
                return 400, dict(error=str(problem))
            self.served = body["answer"]["served"].strip()[:80]
            self.job = None
        self.answers.put(dict(body["answer"], **parsed))
        return 200, dict(accepted=True)


def check_answer(answer):
    if not isinstance(answer, dict) or answer.keys() - {"served", "thought", "note", "actions"}:
        raise ValueError("Answer with served, thought, note and actions only.")
    if not isinstance(answer.get("served"), str) or not answer["served"].strip():
        raise ValueError("served names the model you are.")
    actions = answer.get("actions")
    if not isinstance(actions, list) or not 1 <= len(actions) <= MAX_ACTIONS:
        raise ValueError(f"actions is a list of 1 to {MAX_ACTIONS} steps.")
    steps = []
    for step in actions:
        if not isinstance(step, dict) or step.get("type") != "input" or step.keys() - {"type", "args"}:
            raise ValueError('Each step is {"type": "input", "args": {...}}.')
        args = step.get("args", {})
        if isinstance(args, dict) and args.keys() & {"picture", "slot", "blessing", "bell", "throw", "use"}:
            raise ValueError("A duel seat takes movement, turning, aim, fire, crouch, dash, jump, fist and reload.")
        steps.append({k: v for k, v in agent.validate(args).items() if k != "picture"})
    return steps


def serve(seat, host, port):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            status, reply = 400, dict(error="Send JSON to /seat.")
            try:
                size = int(self.headers.get("content-length", "0"))
                if self.path == "/seat" and 0 < size <= 20000:
                    body = json.loads(self.rfile.read(size))
                    bearer = self.headers.get("authorization", "").removeprefix("Bearer ")
                    if isinstance(body, dict):
                        status, reply = seat.exchange(bearer, body)
            except (ValueError, UnicodeDecodeError):
                pass
            data = json.dumps(reply).encode()
            self.send_response(status)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    class Server(http.server.ThreadingHTTPServer):
        allow_reuse_address = False    # on Windows a reused address lets two hosts answer on one port

    server = Server((host, port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def home_address():
    """This PC's address on the home network. No packet is sent."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("10.255.255.255", 1))
        return probe.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        probe.close()


def host(name, skill, seconds, port, address=None, play=agent.play, linger=20):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,19}", name):
        raise SystemExit("Use a short lowercase seat name, e.g. juniper")
    address = address or home_address()
    seat = Seat(name, secrets.token_hex(24))
    server = serve(seat, address, port)
    port = server.server_address[1]
    agent.show(dict(invitation=f"http://{address}:{port}/#{seat.token}", spec=seat.spec))
    print("Save that line as .gamesos/seat.json in the home folder of whoever's AI is playing. "
          "The match starts when Unreal is ready.", file=sys.stderr, flush=True)
    stamp = datetime.datetime.now().strftime("%m%d%H%M%S")
    run = agent.RUNS / f"guest-{name}-s{skill}-{stamp}"
    args = argparse.Namespace(mode="duel", map="twin", skill=skill, film=False, driver="guest", seconds=seconds)
    hands = league.FairHands(seat.decide, seed=int.from_bytes(os.urandom(4), "big"))
    status, row = 1, None
    try:
        avatar = seat.dress(record_line(f"guest:{name}"))
        print(f"{avatar['name']} of {avatar['banner']} takes the seat: {avatar['motto']}", file=sys.stderr, flush=True)
        status = play(run, args, hands, dict(guest=name, avatar=avatar["name"], banner=avatar["banner"]))
        rep = agent.read(run / "report.json")
        if rep.get("outcome") in ("won", "lost"):
            build = agent.read(run / "build.json") if (run / "build.json").exists() else {}
            row = dict(date=datetime.date.today().isoformat(), run=run.name, map="twin", mode="duel",
                       a=f"guest:{name}", avatar=avatar["name"], style=avatar["style"], b=f"house:{skill}", winner="a" if rep["outcome"] == "won" else "b",
                       score=rep.get("score"), seconds=rep.get("seconds"), served=seat.served,
                       served_note="the pilot's own statement, not checked",
                       dll=build.get("dll_sha256", "")[:8], map_sha=build.get("map_sha256", "")[:8])
            GUESTS.parent.mkdir(parents=True, exist_ok=True)
            with GUESTS.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
            agent.show(row)
        else:
            print(f"{run.name}: unfinished, left out of the record", file=sys.stderr)
        seat.finish(error=row is None, result=row)
    except (RuntimeError, ValueError, OSError) as problem:
        seat.finish(error=True)
        print(f"Guest seat: {problem}", file=sys.stderr)
    finally:
        if run.is_dir():
            agent.publish(run / "thoughts.json", seat.thoughts) if not (run / "thoughts.json").exists() else None
        # Leave the door open briefly so the pilot's next ask hears that the match is over.
        end = time.monotonic() + linger
        while seat.client and time.monotonic() < end:
            time.sleep(.2)
        server.shutdown()
        server.server_close()
    return status


def shoulder(name, person, bot, mode, level, seconds, port, address=None, play=agent.play, linger=20):
    """A person plays (or, with bot, a scripted style does) and the seat's AI calls out what it sees."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,19}", name):
        raise SystemExit("Use a short lowercase seat name, e.g. juniper")
    address = address or home_address()
    seat = Seat(name, secrets.token_hex(24))
    server = serve(seat, address, port)
    agent.show(dict(invitation=f"http://{address}:{server.server_address[1]}/#{seat.token}", spec=seat.spec))
    print("Save that line as .gamesos/seat.json in the home folder of whoever's AI is watching.",
          file=sys.stderr, flush=True)
    run = agent.RUNS / f"shoulder-{name}-{datetime.datetime.now().strftime('%m%d%H%M%S')}"
    folder = run / "shoulder"
    stop, row, status = threading.Event(), None, 1
    try:
        avatar = seat.dress(record_line(f"guest:{name}"))
        print(f"{avatar['name']} of {avatar['banner']} is on the shoulder of {person or bot}.", file=sys.stderr, flush=True)
        caller = threading.Thread(target=seat.call_out, args=(folder, avatar, stop), daemon=True)
        os.environ["FIREBIRD_SHOULDER"] = str(folder)
        caller.start()
        watcher = threading.Thread(target=seat.watch_out, args=(folder, avatar, stop), daemon=True)
        watcher.start()
        outcome = None
        if bot:
            args = argparse.Namespace(mode=mode, map=level, skill=2, film=False, driver=bot, seconds=seconds)
            status = play(run, args, agent.decide, dict(shoulder=name, avatar=avatar["name"]))
            outcome = agent.read(run / "report.json").get("outcome")
        else:
            run.mkdir(parents=True)
            status = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                                     str(agent.ROOT / "tools/ue-play.ps1"), "-Player", person]).returncode
        stop.set()
        seat.answers.put(None)     # wake the caller if it is waiting on a call nobody will make
        caller.join(5)
        watcher.join(5)
        row = dict(date=datetime.date.today().isoformat(), run=run.name, seat=f"guest:{name}", avatar=avatar["name"],
                   player=person or f"bot:{bot}", mode=mode if bot else "the player's choice", outcome=outcome,
                   calls=seat.calls, served=seat.served, served_note="the pilot's own statement, not checked",
                   helped=None)
        SHOULDER.parent.mkdir(parents=True, exist_ok=True)
        with SHOULDER.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        agent.show(row)
        seat.finish(error=False, result=row)
    except (RuntimeError, ValueError, OSError) as problem:
        seat.finish(error=True)
        print(f"Shoulder seat: {problem}", file=sys.stderr)
    finally:
        stop.set()
        os.environ.pop("FIREBIRD_SHOULDER", None)
        end = time.monotonic() + linger
        while seat.client and time.monotonic() < end:
            time.sleep(.2)
        server.shutdown()
        server.server_close()
    return status


def verdict(run, helped, why):
    """The person's own answer after a shoulder match. Appended; the match row is never rewritten."""
    rows = [json.loads(line) for line in SHOULDER.read_text(encoding="utf-8").splitlines()] if SHOULDER.exists() else []
    if not any(r.get("run") == run and "calls" in r for r in rows):
        raise ValueError(f"No shoulder match called {run} on this computer.")
    with SHOULDER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(dict(date=datetime.date.today().isoformat(), run=run, helped=helped == "yes", why=why)) + "\n")
    return 0


def record_line(player):
    played = [r for r in league.rows() if player in (r["a"], r["b"])]
    if not played:
        return "no matches yet."
    rating, games, wl = league.ratings(league.rows())
    last = played[-1]
    return (f"{wl[player][0]} won, {wl[player][1]} lost, rating {rating[player]:.0f}. Last match: "
            f"{'won' if (last['winner'] == 'a') == (last['a'] == player) else 'lost'} against "
            f"{last['b'] if last['a'] == player else last['a']}, tried: {last.get('style', 'not recorded')}")


def pilot_exchange(reply=None):
    try:
        saved = json.loads(SEAT_FILE.read_text(encoding="utf-8-sig"))
        base, token = saved["invitation"].split("/#")
        spec = saved["spec"]
    except (OSError, ValueError, KeyError, AttributeError):
        raise ValueError(f"No seat saved. Put the host's printed line in {SEAT_FILE}") from None
    body = json.dumps(dict(spec=spec, client="seat-" + token[:12] + socket.gethostname(), **(reply or {}))).encode()
    request = urllib.request.Request(base + "/seat", body,
                                     {"authorization": "Bearer " + token, "content-type": "application/json"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=10) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as refused:
        try:
            why = json.loads(refused.read()).get("error")
        except ValueError:
            why = None
        raise ValueError(why or f"The host refused the request ({refused.code}).") from None
    except OSError:
        raise ValueError("No host answers at the invitation's address. The match may be over.") from None


def pilot_next(wait):
    end = time.monotonic() + wait
    while True:
        job = pilot_exchange()
        if job.get("done"):
            return dict(state="finished", interrupted=bool(job.get("error")), result=job.get("result"))
        if job.get("id"):
            return dict(state="your turn", **job)
        if time.monotonic() >= end:
            return dict(state="waiting", note="Normal while Unreal loads or plays your steps. Ask again now.")
        time.sleep(.5)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("host")
    h.add_argument("name")
    h.add_argument("--skill", type=int, choices=[1, 2, 3, 4], default=2)
    h.add_argument("--seconds", type=int, default=120)
    h.add_argument("--port", type=int, default=27710)
    h.add_argument("--address", help="this PC's home-network address, if the guess is wrong")
    w = sub.add_parser("shoulder")
    w.add_argument("name")
    who = w.add_mutually_exclusive_group(required=True)
    who.add_argument("--with", dest="person", help="who is playing; opens the game for them")
    who.add_argument("--bot", choices=["marksman", "brawler"], help="a scripted style plays instead, for a check")
    w.add_argument("--mode", choices=["duel", "rush", "siege"], default="siege")
    w.add_argument("--map", choices=sorted(agent.MAPS), default="hall")
    w.add_argument("--seconds", type=int, default=150)
    w.add_argument("--port", type=int, default=27710)
    w.add_argument("--address")
    v = sub.add_parser("verdict")
    v.add_argument("run")
    v.add_argument("helped", choices=["yes", "no"])
    v.add_argument("why", nargs="?", default="")
    n = sub.add_parser("next")
    n.add_argument("--wait", type=int, default=20)
    a = sub.add_parser("answer")
    a.add_argument("id")
    a.add_argument("answer", help="a file holding the answer as JSON, or - for stdin")
    args = p.parse_args()
    if args.cmd == "host":
        if not 30 <= args.seconds <= 900:
            p.error("Use a time budget of 30 to 900 game seconds")
        return host(args.name, args.skill, args.seconds, args.port, args.address)
    if args.cmd == "shoulder":
        return shoulder(args.name, args.person, args.bot, args.mode, args.map, args.seconds, args.port, args.address)
    if args.cmd == "verdict":
        return verdict(args.run, args.helped, args.why)
    if args.cmd == "next":
        agent.show(pilot_next(max(0, min(50, args.wait))))
    else:
        text = sys.stdin.read() if args.answer == "-" else Path(args.answer).read_text(encoding="utf-8-sig")
        agent.show(pilot_exchange(dict(id=args.id, answer=json.loads(text))))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ValueError as problem:
        print(f"Firebird seat: {problem}", file=sys.stderr)
        sys.exit(1)
