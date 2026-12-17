# The clockwork hound

Brass over iron, leather bellows, a winding key in its back. Made only from `clockhound.py`, so it can be in this public repo.
It uses the old hound's bones, hit zones and eleven moves (`../bad_guys/hound.py`).

1. Model, bake one 4K atlas and export (about a minute, needs the graphics card):
   `blender -b --factory-startup --python art/source/clockhound/clockhound.py -- C:/FBExport/hound bake clips`
   Use `look` instead of `bake clips` for four pictures of the shape only.
2. Bring it into Unreal: `.\tools\ue-import-clockhound.ps1` (close the Firebird editor first).
3. Check: `.\tools\ue-capture.ps1 -Scenario brains` and `-Scenario kinds`.

Colours are the `MAT` table near the end of the script. The old dog's files are still there: to go back, put
`SK_FB_HoundV2` and `Hound` back in `FBHound.h` and `FBTactics.cpp`.
