# The torch men (Rebuilders)

The Torchman (throws fire) and the Warden (rifle). In the game they are `/Game/FirebirdMen/SK_FB_Torchman` and
`SK_FB_Warden`, chosen in `AHollow::Body()`.

**Never commit the meshes, clips or textures.** They are made from Epic's template body and a Fab pack, and this
repository is public. They may ship inside the built game. Scripts and pictures are fine. A PC that has not made
them still runs: it shows the old stone body (`AHollow::MenMade()`).

The scripts use fixed paths in the work folder `C:\FBExport` (a throwaway Unreal project, with the scripts in `w\`).

## Make the picture

1. `export_from_unreal.py` exports Unreal's template body, its motion-captured moves and the Lee-Enfield rifle pack.
2. `all.sh` cuts and drapes the clothes (`torchman.py`), ties them to the skeleton (`skin.py`), poses both men with
   cloth simulation (`scene.py`) and makes the picture (`hero.py`, `compare.py`).

## Make the game version (after the picture steps)

Run the Blender ones with `run.sh`.

1. `grip.py`, `cache.py`: where the torch and rifle sit in the hand, and the captured moves as plain numbers.
2. `mesh.py`: the lighter body and its 4K textures, baked from the rich one. About 17 minutes.
3. `poses.py` is the eleven moves of each man. It is read by the steps below, not run.
4. `cloth.py -- torch 0`, `torch 1`, `rifle 0`, `rifle 1`: the coat skirt, simulated for each move. Then
   `cloth_walk.py` (same four) and `cloth_fall.py -- torch 0`, `rifle 0`, which replace the walks and the fall with
   better ones.
5. `finish.py`: joins everything, names the bones as the game expects and writes `C:\FBExport\game`.
6. `check_sheet.py` draws sixteen moments of each man. Look at them.
7. `tools\ue-import-torch-men.ps1` brings them into Unreal.

The clip and bone names are the same as the old Husk's, so brains and hit zones carry over. One extra bone, `tip`, is
the burning end of the torch or the rifle's muzzle: fire, shots and the "shoot the fire out of its hand" zone use it.
