"""Fast checks for the street catalog and layout math. Unreal owns gameplay proof."""
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from editor import street_kit


TOOLS = Path(__file__).parent
BOOK = json.loads((TOOLS / "streets.json").read_text(encoding="utf-8"))


class StreetKitTests(unittest.TestCase):
    def test_moments_do_not_share_save_destinations(self):
        levels = BOOK["levels"]
        self.assertEqual(len(levels), len({x["map"].lower() for x in levels.values()}))
        self.assertEqual([k for k, _ in street_kit.levels_for(["road", "dawn", "row"])],
                         ["road", "dawn", "row"])
        for keys in ([], ["road", "bogus"], ["road", "road"]):
            with self.assertRaises(ValueError):
                street_kit.levels_for(keys)

    def test_new_hour_cannot_overwrite_an_existing_map(self):
        bad = {"levels": {"day": {"map": "L_Town"}, "new": {"map": "l_town"}}}
        with patch.object(Path, "read_text", return_value=json.dumps(bad)):
            with self.assertRaisesRegex(ValueError, "overwrite"):
                street_kit.levels_for(["new"])

    def test_no_double_dressing(self):
        levels = BOOK["levels"]
        self.assertEqual(levels["dawn"]["dressing"], "breakfast")
        self.assertEqual(levels["road"]["dressing"], "bookseller")

    def test_rotated_table_supports(self):
        x, y = street_kit.local_xy(100, 200, 90, -42, -6)
        self.assertAlmostEqual(x, 106)
        self.assertAlmostEqual(y, 158)

    def test_comparison_uses_the_recorded_holder_shots(self):
        import re
        template = (TOOLS / "compare-finishes.html").read_text(encoding="utf-8")
        frames = BOOK["streets"]["finishes"]["tests"][0]["frames"]
        self.assertEqual(re.findall(r'<img [^>]*src="([^"]+)"', template),
                         [f"{name}.png" for name in frames])

    def test_level_load_failure_never_cleans_the_previous_world(self):
        levels, actors = Mock(), Mock()
        levels.load_level.return_value = False
        with self.assertRaises(RuntimeError):
            street_kit.open_level("A", lambda _: True, levels, actors, "TW")
        actors.get_all_level_actors.assert_not_called()
        actors.destroy_actor.assert_not_called()

    def test_only_generated_pieces_replace(self):
        levels, actors = Mock(), Mock()
        generated, hand_set = Mock(), Mock()
        generated.get_editor_property.return_value = ["TW", "FBNoCol"]
        hand_set.get_editor_property.return_value = ["Manual"]
        actors.get_all_level_actors.return_value = [generated, hand_set]
        street_kit.open_level("B", lambda _: True, levels, actors, "TW")
        actors.destroy_actor.assert_called_once_with(generated)

    def test_quay_uses_the_campaign_road_with_its_own_entry(self):
        gate, quay = (BOOK["streets"][key] for key in ("gate", "quay"))
        self.assertEqual(gate["level"], quay["level"])
        self.assertEqual(quay["play"], [*gate["play"], "-FBQuay"])
        self.assertIn("routes", quay["uses"])
        case, = quay["tests"]
        self.assertTrue(case["quayPass"])
        self.assertNotIn("marketPass", case)
        self.assertIn("quay_deck", case["checks"])
        self.assertIn("quay_exit", case["checks"])

    def test_routes_have_named_evidence(self):
        for name, street in BOOK["streets"].items():
            with self.subTest(street=name):
                if "level" in street:
                    level = BOOK["levels"][street["level"]]
                    self.assertIn(level["builder"], ("town", "vault", "street"))
                    self.assertRegex(level["map"], r"^L_[A-Za-z0-9_]+$")
                    if level["builder"] == "street":
                        self.assertEqual(len(level["start"]), 4)
                        self.assertTrue(level["layout"])
                self.assertTrue(street["uses"])
                self.assertTrue(street["tests"])
                for case in street["tests"]:
                    self.assertTrue(case["checks"])
                    self.assertEqual(len(case["checks"]), len(set(case["checks"])))


if __name__ == "__main__":
    unittest.main()
