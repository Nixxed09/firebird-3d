import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import rivet
import rivet_pack
import rivet_season as s


class Season(unittest.TestCase):
    def test_swapped_calendar(self):
        games=list(s.schedule())
        self.assertEqual(len({g["id"] for g in games}),30)
        self.assertEqual({(g["left"],g["right"]) for g in games},
                         {(a,b) for a in rivet.CLUBS for b in rivet.CLUBS if a!=b})
        for w in range(1,6):
            slate=[g for g in games if g["week"]==w]
            self.assertEqual(sorted(g["left"] for g in slate),sorted(rivet.CLUBS))
            self.assertEqual(sum(g["film"] for g in slate),1)
            for a,b in zip(slate[::2],slate[1::2]):
                self.assertEqual((a["left"],a["right"]),(b["right"],b["left"]))

    def test_rivals_and_tie_break(self):
        g,h,i,j=list(s.schedule())[:4]
        games=[g|dict(tags="11221",score=[3,2]),h|dict(tags="22111",score=[3,2]),
               i|dict(tags="111",score=[3,0]),j|dict(tags="1211",score=[3,1])]
        ranks={r["club"]:r for r in s.standings(games)}
        self.assertEqual(ranks["atlas"]["rank"],1)
        self.assertEqual(ranks["spire"]["rank"],2)
        self.assertEqual(ranks["foundry"]["rank"],2)
        self.assertEqual(ranks["foundry"]["form"],"WL")
        self.assertEqual(ranks["lantern"]["rank"],4)
        self.assertEqual(s.rivalries(games)[0]["deciders"],2)
        self.assertEqual(sum(r["points"] for r in ranks.values()),12)

    def test_featured_pair_uses_standings_for_equal_finishes(self):
        games=[f|dict(score=[3,2],tags="11221") for f in list(s.schedule())[:4]]
        first,second=s.rivalries(games)
        table=[dict(club=second["clubs"][0],rank=1),dict(club=first["clubs"][0],rank=2)]
        self.assertEqual(s.rivalries(games,table),[second,first])

    def test_unfinished_season_and_joint_title(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            fixtures=list(s.schedule())
            s.write(root/"schedule.json",dict(build="test",format=1,fixtures=fixtures))
            with self.assertRaisesRegex(ValueError,"Incomplete match"):
                s.report(root)
            with patch.object(s,"completed",side_effect=lambda root,f:f|dict(score=[3,1],tags="1121")):
                self.assertEqual(s.report(root,4)["champions"],[])
                season=s.report(root)
                self.assertEqual(set(season["champions"]),set(rivet.CLUBS))
                self.assertEqual(season["seatWins"],[30,0])
                self.assertEqual(len(season["weeks"][0]["table"][0]["form"]),2)
                self.assertEqual(len(season["rivalries"]),15)
            s.write(root/"schedule.json",dict(build="test",format=1,fixtures=fixtures[:-1]))
            with self.assertRaisesRegex(ValueError,"calendar"):
                s.report(root)

    def test_first_completed_attempt_is_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            f=next(s.schedule())|dict(film=False)
            m=root/"matches"/f["id"]
            leg=m/"try-002"
            (m/"try-001").mkdir(parents=True)
            saved=leg/"profile/Saved/Rivet"
            saved.mkdir(parents=True)
            row=dict(left="FOUNDRY",right="SPIRE",tags="111",winner=1,map="L_TownTwinDay",
                     seconds=18,policy="rivet-rt2")
            log="RIVET_INPUT seat=0 seen=1 fire=1\nRIVET_INPUT seat=1 seen=0 fire=0\n"
            log+="".join(f"RIVET_TAG frame={i} tags={'1'*i}\n" for i in (1,2,3))
            (leg/"match.log").write_text(log+"RIVET_RESULT "+json.dumps(row))
            with self.assertRaisesRegex(ValueError,"Recover"):
                s.completed(root,f)
            s.write(leg/"result.json",row)
            s.write(saved/"game.json",row)
            self.assertEqual(s.completed(root,f)["attempt"],"try-002")
            s.write(saved/"game.json",row|dict(tags="222"))
            with self.assertRaisesRegex(ValueError,"disagree"):
                s.completed(root,f)

    def test_challenge_opponent(self):
        launch=rivet_pack.champion_launchers(["spire"])
        self.assertIn("-FBRivet=spire",launch["Beat the Champion.cmd"])
        self.assertEqual(len(rivet_pack.champion_launchers(["vector","fuse"])),2)
        for bad in ([],["crown"],["atlas","atlas"]):
            with self.assertRaises(ValueError):
                rivet_pack.champion_launchers(bad)
