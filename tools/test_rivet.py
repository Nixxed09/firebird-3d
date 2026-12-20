"""RIVET competition rules and film integrity checks."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import agent
import rivet


class RivetTests(unittest.TestCase):
    def setUp(self):
        self.state = dict(turn=6, dash=2, speed=100, seconds=6, dead=False, deaths=0,
                          visible=[], score=0, ammo=4, pitch=0, reload=0, tinder=0)
        self.table = dict(day="a",complete=True,rows=[dict(club=c,points=3, tags=3, against=2,
                          hero="NIX",build=["a","map"],policy="p",route="lane",
                          stats=dict(first_contact_s=None,engaged_share=.3,stuck_share=.2,
                                     hurt_unseen_share=None,lead_changes=1,flags=[]))
                          for c in rivet.CLUBS])

    def test_screen_view_contains_no_aim_or_stats(self):
        s = dict(self.state, image="f.png", winner=-1)
        self.assertEqual(agent.player_view(s,True),dict(turn=6,image="f.png",finished=False))

    def test_distinct_bounded_decisions(self):
        decisions = []
        for club in rivet.CLUBS:
            play = rivet.Player()
            for i in range(12):
                agent.validate(play(dict(self.state,turn=i),club))
            target = dict(metres=6, yaw=30, pitch=8)
            action = agent.validate(play(dict(self.state,visible=[target]),club))
            decisions.append(action)
        self.assertEqual(len(set(map(str,decisions))),6)
        self.assertTrue(decisions[0]["dash"])
        self.assertTrue(decisions[4]["throw"])
        self.assertFalse(decisions[5]["fire"])

    def test_ties_do_not_reward_launch_order(self):
        rows=self.table["rows"]
        rows[-1]["against"]=0
        self.assertEqual([r["rank"] for r in rivet.rank(rows)],[1,2,2,2,2,2])

    def test_changed_binary_and_duplicates_rejected(self):
        rows=self.table["rows"]
        with self.assertRaises(ValueError):
            rivet.rank([rows[0],rows[0]])
        rows[2]["build"][0]="z"
        with self.assertRaises(ValueError):
            rivet.rank(rows)

    def test_compare_tracks_only_one_variable_and_preserves_unknown(self):
        import copy
        b=copy.deepcopy(self.table)
        for row in b["rows"]:
            row.update(route="sweep")
            row["stats"]["first_contact_s"]=10
        self.assertIsNone(rivet.compare(self.table,b,"route")["rows"][0]["delta"]["first_contact_s"])
        for row in b["rows"]:
            row.update(hero="different")
        with self.assertRaises(ValueError):
            rivet.compare(self.table,b,"route")

    def test_film_must_have_every_frame(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            for n in range(2):
                agent.publish(folder/f"state-{n}.json",dict(film_frame=2*n,score=n,rival=0))
            with self.assertRaises(ValueError):
                rivet.frames(folder,1)
            with patch.object(agent,"picture_ready",return_value=True):
                frames,events=rivet.frames(folder,1)
            self.assertEqual([p.name for p in frames],["frame-0.png","film-1.png","frame-1.png"])
            self.assertEqual(events,[dict(turn=1,frame=2,score=[1,0],side=0)])


if __name__=="__main__":
    unittest.main()
