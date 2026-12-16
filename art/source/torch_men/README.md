# The torch men (Rebuilders)

Not in the game yet: waiting for a person to say the look is right.

- Work folder: `C:\FBExport` (a throwaway Unreal project, plus `w\` for these scripts). The scripts use that path.
- `export_from_unreal.py` exports Unreal's template body, its motion-captured moves and the Lee-Enfield rifle pack.
- `all.sh` then does everything else: cuts and drapes the clothes (`torchman.py`), ties them to the skeleton
  (`skin.py`), poses both men with cloth simulation (`scene.py`) and makes the picture (`hero.py`, `compare.py`).
- **Never commit the meshes, clips or textures.** They are made from Epic's template body and a Fab pack, and this
  repository is public. Scripts and pictures are fine.
- Planned for the game: the same 11 clip names and bone names as the Husk, so the brains, hit zones and tells carry over.
