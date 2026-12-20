"""Protocol tests. Run with python -m unittest discover -s tools -p test_agent.py."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import agent
import fun_signals


class AgentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        agent.publish(self.folder / "match.json", {"driver": "interactive"})

    def state(self, n, **values):
        s = dict(turn=n, seconds=n / 5, map="test", mode="duel", skill=1, hero="test",
                 score=0, rival=0, seat=1, winner=-1, wave=1, shots=0, hits=0, breaks=0,
                 deaths=0, releases=0, visible=[], picture=False, speed=0, dead=False, hp=100,
                 dashes=0, slides=0, countdown=0, pick=False, pitch=0, ammo=6, reload=0,
                 dash=2, bell=0, tinder=0, instant_hits=0, instant_shots=0)
        s.update(values)
        agent.publish(self.folder / f"state-{n}.json", s)
        return s

    def test_only_bounded_buttons_and_axes(self):
        for bad in [None, [], {"teleport": True}, {"frames": 0}, {"frames": True},
                    {"frames": 1.2}, {"right": float("nan")}, {"yaw": 181}, {"aim": 1},
                    {"fire": "false"}, {"slot": 4}, {"pitch": -91}, {"forward": -2}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                agent.validate(bad)
        self.assertEqual(agent.validate({"dash": True})["frames"], 6)

    def test_one_action_per_turn(self):
        self.state(0)
        self.state(1, winner=1)
        self.assertEqual(agent.act(self.folder, 0, {"fire": True})["turn"], 1)
        with self.assertRaises(ValueError):
            agent.act(self.folder, 0, {"dash": True})
        with self.assertRaises(ValueError):
            agent.act(self.folder, 1, {})
        self.assertTrue(agent.read(self.folder / "action-0.json")["fire"])

    def test_publication_does_not_clobber_another_writer(self):
        path = self.folder / "action-0.json"
        agent.publish(path, {"fire": True})
        with self.assertRaises(FileExistsError):
            agent.publish(path, {"fire": False})
        self.assertEqual(agent.read(path), {"fire": True})

    def test_renamed_state_can_be_briefly_locked(self):
        with patch.object(Path, "read_text", side_effect=[PermissionError, '{"turn":15}']):
            self.assertEqual(agent.read(self.folder / "state-15.json"), {"turn": 15})
        with patch.object(Path, "read_text", side_effect=PermissionError), \
             patch.object(agent.time, "monotonic", side_effect=[0, 3]):
            with self.assertRaises(PermissionError):
                agent.read(self.folder / "state-15.json")

    def test_locked_or_incomplete_screenshot_is_not_ready(self):
        png = self.folder / "frame-1.png"
        with patch.object(Path, "open", side_effect=PermissionError):
            self.assertFalse(agent.picture_ready(png))
        png.write_bytes(b"\x89PNG\r\n\x1a\n")
        self.assertFalse(agent.picture_ready(png))
        png.write_bytes(png.read_bytes() + b"IEND\xaeB\x60\x82")
        self.assertTrue(agent.picture_ready(png))

    def test_bots_see_same_actions(self):
        idle = self.state(0, countdown=1)
        searching = self.state(1)
        cracked = self.state(2, visible=[dict(kind="cracked", metres=1.3, yaw=30, pitch=-5)])
        for style in ["marksman", "brawler"]:
            for s in (idle, searching, cracked):
                agent.validate(agent.decide(s, style))
            self.assertTrue(agent.decide(cracked, style)["fist"])
            self.assertFalse(agent.decide(cracked, style)["fire"])

    def test_incomplete_play_never_becomes_a_defeat(self):
        self.state(0)
        self.state(1)
        self.state(2)
        self.assertEqual(agent.report(self.folder)["outcome"], "unfinished")
        row = fun_signals.signals(self.folder)
        self.assertIsNone(row["first_contact_s"])
        self.assertIsNone(row["accuracy"])
        self.assertEqual(fun_signals.panel([row]), ["excluded 1 incomplete runs"])

    def test_damage_before_and_during_contact(self):
        self.state(0)
        self.state(1, hp=80)
        self.state(2, hp=60, visible=[dict(kind="rival")])
        self.state(3, hp=50)
        row = fun_signals.signals(self.folder)
        self.assertEqual(row["hurts"], 3)
        self.assertEqual(row["hurt_unseen_share"], .33)

    def test_punch_does_not_inflate_accuracy(self):
        self.state(0)
        self.state(1, hits=1)
        self.state(2, shots=2, hits=3, instant_shots=2, instant_hits=1, winner=1, score=3)
        self.assertEqual(fun_signals.signals(self.folder)["accuracy"], .5)
        result = agent.report(self.folder)
        self.assertEqual(result["outcome"], "won")
        self.assertIsNone(result["review"])

    def test_broken_clock(self):
        self.state(0)
        self.state(1, seconds=0)
        with self.assertRaises(ValueError):
            agent.report(self.folder)

    def test_no_difficulty_conclusion_across_different_builds(self):
        old = dict(outcome="won", mode="duel", map="town", skill=1, build=("v1", "map"))
        new = dict(old, skill=4, build=("v2", "map"))
        self.assertIn("digests", fun_signals.panel([old, new])[0])

    def test_verification_needs_matching_engine_result_and_inputs(self):
        self.state(0)
        self.state(1, winner=2, rival=3)
        agent.publish(self.folder / "closed.json", {"worker_exit": 0})
        log = self.folder / "game.log"
        log.write_text("FB_EVENT hall_finished winner=1 wave=1")
        agent.publish(self.folder / "action-0.json", {"fire": True})
        with self.assertRaises(ValueError):
            agent.verify(self.folder)
        log.write_text("FB_EVENT hall_finished winner=2 wave=1")
        self.assertEqual(agent.verify(self.folder)["verified_turns"], 1)
        (self.folder / "action-0.json").unlink()
        with self.assertRaises(FileNotFoundError):
            agent.verify(self.folder)


if __name__ == "__main__":
    unittest.main()
