# The Firebird, the Titan, the bell officer and the buried

Four more bodies cut from the torch man's wardrobe (`art/source/torch_men/`), so the whole cast belongs to the golden town.
Everything runs in `C:\FBExport\w` next to the torch men's own scripts and files. **The bodies themselves are never committed:** they are fitted on Epic's template body, and one of this game's repos is public. Scripts and pictures are fine.

| Step | Script | What it does |
|---|---|---|
| 1 | `cache_walk.py` (once) | adds Epic's walking clips to `moves.pkl`, for the Titan |
| 2 | `cloth_ppl.py -- titan\|firebird 0\|1` | simulates the coat for the clips whose legs differ from the torch men's; the rest reuse theirs |
| 3 | `looks.py -- <who>` | dresses the body, ties every piece to the skeleton, saves `ppl/high_<who>.blend`, renders two pictures |
| 4 | `ppl.sh <who> ...` | `mesh_ppl.py` (low mesh and one atlas), `finish_ppl.py` (skeleton, clips, FBX), `movie_ppl.py` (check sheet) |
| 5 | `tools\ue-import-torch-men.ps1 -Who Firebird,Titan,Officer,Risen` | brings them into `/Game/FirebirdMen` |

`<who>` is `firebird`, `titan`, `officer` or `risen`. `people.py` holds their clips: only what is above the hips differs from the torch man or the rifleman, because the simulated coat follows the hips and legs. Change the legs and step 2 must run again.

Two things that cost time: hundreds of small loose pieces must be joined before the UV step, or it takes twenty minutes; and pieces that keep their full shape are baked onto themselves, because feathers a few millimetres apart pick up each other's colour otherwise.

In the game they appear only when all four are present (`AHollow::PeopleMade`); otherwise the old bodies are used.
