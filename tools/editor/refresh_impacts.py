"""Rebuild just the NPC materials using already imported atlases. See PRIMITIVES_REFERENCE.md."""
import os
from pathlib import Path
import runpy
import unreal

tools = Path(__file__).resolve().parents[1]
os.environ['FB_MATERIAL_ONLY'] = '1'
os.environ['FB_WHO'] = 'Torchman,Warden,Officer,Risen,Titan'
for script in ('ue-import-torch-men.py', 'ue-import-clockhound.py'):
    runpy.run_path(str(tools / script))
unreal.log('FB_IMPACTS_OK')
