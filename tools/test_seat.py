"""Guest seat tests. Run with python -m unittest discover -s tools -p test_seat.py.

The game is a stand-in that feeds states to the controller the way agent.play does. The pilot side
is real HTTP. Set GAMESOS_ROOT to a GamesOS folder to also drive the seat with the Foundry's
gamesos_seat_next and gamesos_seat_answer, the tools a Living Quarry League pilot already has.
"""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr

import agent
import league
import seat


def state(n, **values):
    s = dict(turn=n, seconds=n / 5, countdown=0, dead=False, hp=100, ammo=6, reload=0, dash=2,
             speed=0, pitch=0, score=0, rival=0, wave=1, winner=-1,
             visible=[dict(kind="rival", yaw=40.0, pitch=2.0, metres=12.0)],
             secret_position=[1, 2, 3])
    s.update(values)
    return s


DRESS = dict(served="test-model", name="Minerva", banner="The Long Watch", emblem="an eye",
             colour="#f4f1e8", motto="It sees everything.", style="Wait for the clean shot.", look="A white owl.")


def fake_play(turns, played, outcome="won"):
    def play(folder, args, controller, metadata):
        folder.mkdir(parents=True)
        for n in range(turns):
            played.append(controller(state(n, score=n // 4), args.driver))
        agent.publish(folder / "report.json", dict(outcome=outcome, score=3, seconds=turns / 5))
        return 0
    return play


class SeatTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.seat_file = self.tmp / "seat.json"
        for target, value in ((agent, {"RUNS": self.tmp / "runs"}), (seat, {"GUESTS": self.tmp / "guests.jsonl",
                              "SEAT_FILE": self.seat_file, "AVATARS": self.tmp / "avatars",
                              "HOUSE_AVATARS": self.tmp / "house"}), (league, {"GUESTS": self.tmp / "guests.jsonl",
                              "LEDGER": self.tmp / "none.jsonl", "PEOPLE": self.tmp / "none2.jsonl"})):
            for name, v in value.items():
                p = patch.object(target, name, v)
                p.start()
                self.addCleanup(p.stop)

    def start(self, play, **kw):
        out = io.StringIO()
        def run():
            with redirect_stdout(out), redirect_stderr(io.StringIO()):
                seat.host("juniper", 2, 120, 0, "127.0.0.1", play=play, linger=3, **kw)
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        end = time.monotonic() + 5
        while "invitation" not in out.getvalue() and time.monotonic() < end:
            time.sleep(.02)
        line = out.getvalue().splitlines()[0]
        self.seat_file.write_text(line, encoding="utf-8")
        return thread, json.loads(line)

    def play_out(self, next_call, answer_call):
        asked = 0
        while True:
            job = next_call()
            if job["state"] == "finished":
                return job, asked
            if job["state"] == "your turn" and job["kind"] == "dress":
                answer_call(job["id"], dict(DRESS), "dress")
            elif job["state"] == "your turn":
                asked += 1
                self.assertEqual(job["kind"], "move")
                self.assertIn('"metres": 12.0', job["text"])
                self.assertNotIn("secret_position", job["text"])
                answer_call(job["id"], dict(served="test-model", thought="Turn and fire.", note="n",
                            actions=[dict(type="input", args=dict(frames=6, yaw=170, fire=True)),
                                     dict(type="input", args=dict(frames=12, forward=1))]), "move")

    def test_a_pilot_plays_a_whole_match_and_is_filed_apart(self):
        played = []
        thread, line = self.start(fake_play(6, played))
        self.assertRegex(line["invitation"], r"^http://127\.0\.0\.1:\d+/#[0-9a-f]{48}$")
        self.assertEqual(line["spec"], "agent:juniper")
        done, asked = self.play_out(lambda: seat.pilot_next(5),
                                    lambda i, a, k: self.assertTrue(seat.pilot_exchange(dict(id=i, answer=a))["accepted"]))
        thread.join(10)
        self.assertEqual(asked, 3)                      # two steps an answer, six turns
        self.assertFalse(done["interrupted"])
        self.assertEqual([a["frames"] for a in played], [6, 12] * 3)
        self.assertTrue(played[0]["fire"] and played[1]["forward"] == 1)
        self.assertLessEqual(abs(played[0]["yaw"]), 360 * (1 / 30) * 6 + 1e-6)   # fair hands held the turn
        row = json.loads((self.tmp / "guests.jsonl").read_text().strip())
        self.assertEqual((row["a"], row["b"], row["winner"], row["served"]),
                         ("guest:juniper", "house:2", "a", "test-model"))
        self.assertEqual(done["result"]["run"], row["run"])
        ratings, games, _ = league.ratings(league.rows())
        self.assertEqual(games["guest:juniper"], 1)
        self.assertGreater(ratings["guest:juniper"], league.START)
        self.assertEqual(len(agent.read(agent.RUNS / row["run"] / "thoughts.json")), 3)
        self.assertEqual((row["avatar"], row["style"]), ("Minerva", "Wait for the clean shot."))
        saved = json.loads((self.tmp / "avatars" / "juniper.json").read_text())
        self.assertEqual((saved["schema"], saved["colour"], saved["pilots"][0]["served"]),
                         ("avatar/v1", "#F4F1E8", "test-model"))

    def test_a_returning_pilot_keeps_the_name_sees_the_record_and_may_change_the_tactic(self):
        (self.tmp / "house").mkdir()
        (self.tmp / "house" / "juniper.json").write_text(json.dumps(dict(
            DRESS, colour="#F4F1E8", schema="avatar/v1", seat="juniper", founded="2026-12-01",
            pilots=[dict(date="2026-12-01", served="first-model")], built=[dict(date="2026-12-01", change="x")])))
        (self.tmp / "guests.jsonl").write_text(json.dumps(dict(
            date="2026-12-01", run="r", a="guest:juniper", b="house:2", winner="b", style="Rush in.")) + "\n")
        thread, _ = self.start(fake_play(1, []))
        job = seat.pilot_next(5)
        self.assertIn("0 won, 1 lost", job["text"])
        self.assertIn("tried: Rush in.", job["text"])
        self.assertIn("first-model", job["text"])
        seat.pilot_exchange(dict(id=job["id"], answer=dict(served="second-model", name="Usurper", style="Flank left.")))
        while (job := seat.pilot_next(2))["state"] != "finished":
            if job["state"] == "your turn":
                seat.pilot_exchange(dict(id=job["id"], answer=dict(served="second-model", thought="", note="",
                                                                   actions=[dict(type="input", args={})])))
        thread.join(10)
        saved = json.loads((self.tmp / "avatars" / "juniper.json").read_text())
        self.assertEqual((saved["name"], saved["style"], saved["founded"]), ("Minerva", "Flank left.", "2026-12-01"))
        self.assertEqual([p["served"] for p in saved["pilots"]], ["first-model", "second-model"])
        self.assertEqual(saved["built"][0]["change"], "x")

    def test_wrong_key_second_controller_and_bad_moves_are_refused(self):
        thread, line = self.start(fake_play(2, []))
        job = seat.pilot_next(5)
        self.assertEqual(job["kind"], "dress")
        for bad in (dict(DRESS, colour="white"), dict(DRESS, name=""), dict(DRESS, look="x" * 241),
                    dict(DRESS, power="sees through walls"), {k: v for k, v in DRESS.items() if k != "motto"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                seat.pilot_exchange(dict(id=job["id"], answer=bad))
        seat.pilot_exchange(dict(id=job["id"], answer=DRESS))
        job = seat.pilot_next(5)
        good = dict(served="m", thought="", note="", actions=[dict(type="input", args={})])
        for bad in (dict(good, actions=[]), dict(good, actions=[dict(type="teleport", args={})]),
                    dict(good, actions=[dict(type="input", args=dict(yaw=999))]),
                    dict(good, actions=[dict(type="input", args=dict(picture=True))]),
                    dict(good, served=""), dict(good, extra=1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                seat.pilot_exchange(dict(id=job["id"], answer=bad))
        with self.assertRaisesRegex(ValueError, "already answered"):
            seat.pilot_exchange(dict(id="0" * 16, answer=good))
        self.seat_file.write_text(json.dumps(dict(line, invitation=line["invitation"][:-48] + "0" * 48)))
        with self.assertRaisesRegex(ValueError, "not for this seat"):
            seat.pilot_next(0)
        self.seat_file.write_text(json.dumps(line))
        with patch.object(seat.socket, "gethostname", return_value="another-pc"), \
             self.assertRaisesRegex(ValueError, "Another controller"):
            seat.pilot_next(0)
        self.assertTrue(seat.pilot_exchange(dict(id=job["id"], answer=good))["accepted"])
        with self.assertRaisesRegex(ValueError, "already answered"):
            seat.pilot_exchange(dict(id=job["id"], answer=good))
        while seat.pilot_next(2)["state"] != "finished":
            job = seat.pilot_next(2)
            if job["state"] == "your turn":
                seat.pilot_exchange(dict(id=job["id"], answer=good))
            elif job["state"] == "finished":
                break
        thread.join(10)

    def test_a_silent_pilot_ends_the_match_with_no_result(self):
        with patch.object(seat, "ANSWER_SECONDS", .3):
            thread, _ = self.start(fake_play(2, []))
            self.assertEqual(seat.pilot_next(5)["kind"], "dress")
            time.sleep(.6)
            done = seat.pilot_next(5)
            thread.join(10)
        self.assertEqual((done["state"], done["interrupted"]), ("finished", True))
        self.assertFalse((self.tmp / "guests.jsonl").exists())

    def test_the_shoulder_seat_shows_the_whole_yard_and_puts_true_calls_on_the_screen(self):
        yard = dict(seconds=1.0, mode="siege", wave=1, countdown=0, winner=-1, hp=80, dead=False, ammo=6,
                    reloading=False, heard=0, yard=[dict(id=1, kind="enemy", bearing=170, clock=6, metres=7,
                                                         higher=0, player_sees=False)])
        shown = []

        def play(folder, args, controller, metadata):
            # The stand-in game: publishes the yard twice a second and shows whatever call arrives.
            folder.mkdir(parents=True)
            box = Path(os.environ["FIREBIRD_SHOULDER"])
            box.mkdir()
            end = time.monotonic() + 8
            while time.monotonic() < end and len(shown) < 2:
                yard["seconds"] += .5
                (box / "yard.json").write_text(json.dumps(yard), encoding="utf-8")
                if (box / "call.json").exists():
                    call = json.loads((box / "call.json").read_text(encoding="utf-8"))
                    if call["serial"] > len(shown):
                        shown.append(call)
                        yard["heard"] = call["serial"]
                time.sleep(.1)
            agent.publish(folder / "report.json", dict(outcome="won"))
            return 0

        out = io.StringIO()

        def run():
            with redirect_stdout(out), redirect_stderr(io.StringIO()):
                seat.shoulder("owl", None, "brawler", "siege", "hall", 150, 0, "127.0.0.1", play=play, linger=3)
        with patch.object(seat, "SHOULDER", self.tmp / "shoulder.jsonl"), patch.object(seat, "CALL_GAP", .1):
            thread = threading.Thread(target=run, daemon=True)
            thread.start()
            while "invitation" not in out.getvalue():
                time.sleep(.02)
            self.seat_file.write_text(out.getvalue().splitlines()[0], encoding="utf-8")
            job = seat.pilot_next(5)
            seat.pilot_exchange(dict(id=job["id"], answer=dict(DRESS)))
            job = seat.pilot_next(5)
            self.assertEqual(job["kind"], "call")
            self.assertIn('"player_sees": false', job["text"])
            rule = dict(within=10, side="behind", say="{n} behind you, {clock} o'clock", mark=True, every=3)
            for bad in (dict(served="m", say="x" * 61), dict(served="m", say="ok", mark=9),
                        dict(served="m", say="ok", actions=[]), dict(say="ok"),
                        dict(served="m", say="", watch=[dict(rule, within=99)]),
                        dict(served="m", say="", watch=[dict(rule, say="{secret}")]),
                        dict(served="m", say="", watch=[dict(rule, side="above")]),
                        dict(served="m", say="", watch=[dict(rule, fire=True)]),
                        dict(served="m", say="", watch=[rule] * 5)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    seat.pilot_exchange(dict(id=job["id"], answer=bad))
            # A rule that is not true stays silent; the one that is true speaks without the pilot.
            seat.pilot_exchange(dict(id=job["id"], answer=dict(served="test-model", say="", watch=[
                dict(rule, side="ahead", say="never"), rule])))
            done = seat.pilot_next(8)
            while done["state"] != "finished":
                if done["state"] == "your turn":
                    self.assertIn('"side": "behind"', done["text"])
                    seat.pilot_exchange(dict(id=done["id"], answer=dict(served="test-model", say="")))
                done = seat.pilot_next(8)
            thread.join(10)
            self.assertEqual([(c["serial"], c["say"], c["name"], c["colour"], c["mark"]) for c in shown[:2]],
                             [(n, "1 behind you, 6 o'clock", "Minerva", "#F4F1E8", 1) for n in (1, 2)])
            row = json.loads((self.tmp / "shoulder.jsonl").read_text().strip())
            self.assertEqual((row["player"], row["helped"], row["outcome"]), ("bot:brawler", None, "won"))
            self.assertGreaterEqual(row["calls"], 2)
            calls = [json.loads(x) for x in (self.tmp / "runs" / row["run"] / "shoulder" / "calls.jsonl").read_text().splitlines()]
            self.assertEqual(len(calls[0]["watch"]), 2)
            spoken = [c for c in calls if c.get("serial")]
            self.assertEqual((spoken[0]["rule"], spoken[0]["yard"]["yard"][0]["clock"]), (1, 6))
            self.assertGreaterEqual(spoken[1]["yard"]["seconds"] - spoken[0]["yard"]["seconds"], 3)
            checks = [c for c in calls if "shown" in c]
            self.assertTrue(checks and all(c["still_true"] and c["late"] <= 1.5 for c in checks), checks)
            self.assertFalse((self.tmp / "guests.jsonl").exists())
            seat.verdict(row["run"], "yes", "it warned me")
            self.assertTrue(json.loads((self.tmp / "shoulder.jsonl").read_text().splitlines()[-1])["helped"])
            with self.assertRaises(ValueError):
                seat.verdict("no-such-run", "no", "")

    @unittest.skipUnless(os.environ.get("GAMESOS_ROOT"), "set GAMESOS_ROOT to check the Foundry seat tools")
    def test_the_foundry_seat_tools_play_this_seat_unchanged(self):
        sys.path.insert(0, str(Path(os.environ["GAMESOS_ROOT"]) / "tools" / "factory"))
        import gamesos_game_night as foundry
        played = []
        with patch.dict(os.environ, {"GAMESOS_SEAT_FILE": str(self.seat_file),
                                     "GAMESOS_SEAT_INVITATION": "", "GAMESOS_SEAT_SPEC": ""}):
            thread, _ = self.start(fake_play(4, played, outcome="lost"))
            done, asked = self.play_out(
                lambda: foundry.seat_next({"wait_seconds": 5}),
                lambda i, a, k: self.assertTrue(foundry.seat_answer({"id": i, "kind": k, "answer": a})["accepted"]))
            thread.join(10)
        self.assertEqual((asked, done["interrupted"], len(played)), (2, False, 4))
        self.assertEqual(json.loads((self.tmp / "guests.jsonl").read_text().strip())["winner"], "b")


if __name__ == "__main__":
    unittest.main()
