"""Scoring and delivery contracts for a local RIVET edition."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import rivet_duel as duel
import rivet_pack as pack


class PlayEdition(unittest.TestCase):
    def test_result_is_first_to_three_and_seat_bound(self):
        row = dict(left="FOUNDRY", right="SPIRE", map="L_TownTwinDay",
                   policy="rivet-rt2", tags="12211", winner=1)
        self.assertEqual(duel.check(row,"foundry","spire"),(3,2))
        for patch in [dict(tags="11121"), dict(tags="1112"), dict(tags="11111"),
                      dict(tags="121"), dict(tags="2113"), dict(winner=2),
                      dict(left="YOU"),dict(policy="rivet-rt1"),dict(map="L_TownTwinNight")]:
            with self.assertRaises(ValueError):
                duel.check(row|patch,"foundry","spire")

    def test_local_pack_does_not_carry_saves_and_rejects_changed_bytes(self):
        with tempfile.TemporaryDirectory() as root:
            package = Path(root)/"source"
            dest = Path(root)/"edition"
            for path in (pack.BINARY, "Firebird/Content/Paks/Firebird-Windows.ucas",
                         "Firebird/Saved/Rivet/test.json","Engine/Saved/test.log","Firebird/debug.pdb"):
                out = package/path
                out.parent.mkdir(exist_ok=True, parents=True)
                out.write_bytes(b"data")
            self.assertIsNone(pack.offer(dest))
            with self.assertRaisesRegex(ValueError, "lacks"):
                pack.pack(package,dest)
            (package/pack.BINARY).write_bytes("rivet-rt2 FBRivetWatch=".encode("utf-16le"))
            record = pack.pack(package,dest)
            self.assertEqual(pack.offer(dest),record)
            archive=dest/pack.ARCHIVE
            with zipfile.ZipFile(archive) as z:
                self.assertFalse(any("Saved" in f or f.endswith(".pdb") for f in z.namelist()))
                self.assertIn(b"-FBRivet=crown",z.read("Beat Crown.cmd"))
                self.assertIn(b"-FBRivet=foundry",z.read("Face Foundry.cmd"))
                self.assertIn(b"-FBRivetWatch=foundry",z.read("Watch Foundry vs Spire.cmd"))
            manifest=dest/"challenge.json"
            manifest.write_text(json.dumps(record | dict(audience="retired")))
            self.assertIsNone(pack.offer(dest))
            manifest.write_text(json.dumps(record))
            with archive.open("r+b") as f:
                f.write(b"broken")
            self.assertIsNone(pack.offer(dest))


if __name__=="__main__":
    unittest.main()
