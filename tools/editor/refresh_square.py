"""Rebuild the shared square and character finishes without touching maps, FBXs or clips.

Run with UnrealEditor-Cmd Firebird.uproject -ExecutePythonScript=<absolute path to this file>
-unattended -NullRHI. Requires the existing town scans and imported FirebirdMen atlases.
"""
import os
from pathlib import Path
import runpy
import sys

import unreal

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import town_kit

os.environ["FB_MATERIAL_ONLY"] = "1"
os.environ["FB_WHO"] = "Torchman,Warden,Firebird,Officer,Risen,Titan"
runpy.run_path(str(here.parent / "ue-import-torch-men.py"))
os.environ["FB_REBUILD_MATS"] = "1"
town_kit.make_square_materials()
unreal.log("FB_SQUARE_OK " + ", ".join(sorted(town_kit.M)))
