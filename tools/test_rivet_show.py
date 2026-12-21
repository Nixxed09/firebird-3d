"""Run from the dedicated Studio environment. No voice generation or renderer required."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path
import agent
import rivet
import rivet_show as show
import rivet_review as review


class ShowTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(run="match-a",club="foundry",style="Aggressive",rank=1,
                        hp=30,punch=False,points=3,tags=3,against=1,hits=[100,225],
                        scores=[dict(frame=i*120,score=list(v),side=side) for i,(v,side) in
                                enumerate([((1,0),0),((1,1),1),((2,1),0),((3,1),0)],1)],frames=481)

    def test_score_call_comes_from_match(self):
        _,scenes=show.story([self.row],"foundry")
        result=next(s["line"] for s in scenes if s["kind"]=="score")
        self.assertIn("Foundry takes it",result)
        self.assertNotIn("Three to two",result)
        self.assertFalse(any("fourteen" in s["line"] for s in scenes))

    def test_club_loss_stays_a_loss_in_short(self):
        self.row.update(points=0,tags=1,against=3)
        self.row["scores"][-1].update(score=[1,3],side=1)
        _,scenes=show.story([self.row],"foundry",True)
        self.assertTrue(any("Crown takes it" in s["line"] for s in scenes))

    def test_story_only_draws_available_frames(self):
        with patch.object(show.sound,"speak",return_value=Path("voice.wav")), \
             patch.object(show.sf,"info",return_value=SimpleNamespace(duration=4)):
            _,scenes=show.story([self.row],"foundry")
            show.plan(scenes,[self.row])
        elapsed=0
        for s in scenes:
            self.assertEqual(s["start"],elapsed)
            self.assertLessEqual(s["speech"]+s["offset"],s["length"])
            if s["source"]:
                self.assertGreaterEqual(s["first"],0)
                self.assertLess(s["end"],self.row["frames"])
            elapsed+=s["length"]

    def test_derby_calls_land_on_the_tag(self):
        for lead in (5, 26):
            scene = dict(source="match-a", end=240, line="Foundry pulls level!",
                         role="Miles", speed=.5, call_lead=lead)
            with patch.object(show.sound,"speak",return_value=Path("voice.wav")), \
                 patch.object(show.sf,"info",return_value=SimpleNamespace(duration=2)):
                show.plan([scene],[self.row])
            self.assertEqual(scene["goal"]-scene["offset"],lead)
            self.assertGreaterEqual(scene["length"]-scene["offset"]-scene["speech"],10)

    def test_both_edits_offer_the_challenge_only_with_a_game(self):
        for short in [True, False]:
            _, pilot = show.story([self.row], "foundry", short)
            _, play = show.story([self.row], "foundry", short, {"id":"opening-beat-crown"})
            self.assertIn("follow next",pilot[-1]["line"])
            self.assertIn("match page",play[-1]["line"])
            self.assertIn("BEAT CROWN",play[-1]["label"])
            self.assertEqual(pilot[:-1],play[:-1])

    def test_number_check_accepts_notation_and_rejects_changed_result(self):
        self.assertEqual(review.aligned("Three two. Fourteen health.","3-2. 14 health."),1)
        with self.assertRaises(ValueError):
            review.aligned("Three two.","Three one.")

    def test_no_hand_edited_table_in_broadcast(self):
        with patch.object(rivet,"fixture",return_value=dict(self.row,points=0)):
            with self.assertRaisesRegex(ValueError,"frozen"):
                show.broadcast_record(self.row)


if __name__=="__main__":
    unittest.main()
