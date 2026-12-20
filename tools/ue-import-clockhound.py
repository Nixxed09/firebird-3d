"""Import the clockwork hound into /Game/Firebird/BadGuys. Run through ue-import-clockhound.ps1.

It wears the torch men's material and comes in the same way, so this is their script with other names."""
from pathlib import Path
import runpy
import unreal

runpy.run_path(str(Path(__file__).with_name('ue-import-torch-men.py')), init_globals={'CLOCKHOUND': True})
unreal.log('FB_HOUND_OK /Game/Firebird/BadGuys')
