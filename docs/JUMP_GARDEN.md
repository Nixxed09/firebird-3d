# The Hanging Garden: a jump map

Asked for on 2026-12-16: *"a jump test area of the world, like a skate park kind of but a jump map [...] could have
a fence around it and be closed or open during some maps, could take the form of jungle or something too so it
looks native, but it's a jump map that could have battle and hiding in different areas depending on how well you
can jump, you get advantages"* (spelling tidied).

**What it is.** Ashgate's royal glasshouse gardens, overgrown into a jungle: a palm house, fallen palms, ferns and
iron railings. It fits the golden town (Victorian glasshouses are 1850-1900), so it can join Ashgate as a
district later ([WORLD_PLAN.md](WORLD_PLAN.md)). It is built for the locked movement
([MOVEMENT_LOCK.md](MOVEMENT_LOCK.md)), with sizes from [MOVEMENT_REACH.md](MOVEMENT_REACH.md).

**Status: gray box, built, not played yet.** 44 x 36 m inside the railings. Pictures: [overview](evidence/jump-garden/overview-day.png), [dash gap by day](evidence/jump-garden/dash-gap-day.png), [log bridge at night](evidence/jump-garden/dash-gap-night.png).
- Build: `.\tools\ue-jump-garden.ps1` (script `tools/editor/build_jump_garden.py`; everything it places is tagged `JG`).
- Play: `.\tools\ue-play.ps1 -Map /Game/Firebird/Maps/L_TownGardenDay` (or `L_TownGardenNight`). It is not in the menu yet.

## The better you jump, the higher you get

| Tier | Who gets there | How | What you get |
|---|---|---|---|
| 0, the floor | anyone | gravel lanes, ferns | ferns you can hide in (walk-through), fountain cover, slide under the fallen logs |
| 1, terraces | anyone who can jump | four 105 cm stone terraces north of the palm house; the planter walls | the way up to the roof without a dash |
| 2, roof and trees | jump + dash, or the long way | stairs up each tree platform (slow, in the open), then a **950 cm dash gap** to the palm-house roof | the roof looks down on every lane; a pickup on the roof lantern-house |
| 3, the canopy nest | good jumpers | three palm stumps spiral up from the roof (small tops, 105 cm rises) | the best view and the best pickup, but you can be shot at from both trees and the roof |

**The practice line** runs along the south edge, over a shallow water channel (fall in, hop out). The color of each
stone says who can make the gap: white 300 (anyone), gold 650 (running jump), green 950 (jump + dash), red 1350
(jump + two dashes). A pickup waits on the last stone.

**Fair rules.** Every high spot can be shot from another high spot, and has more than one way down. No spot gets
you a kill nobody can answer. Spawns are behind stone screens, so neither spawn sees the other.

## Open or shut

| | Day (`L_TownGardenDay`) | Night (`L_TownGardenNight`) |
|---|---|---|
| Gates | **Open**: the garden is a shortcut, with a ring path around the railings for flanks | **Shut**: the gardener locks them, and it is a fenced jump arena |
| Dash gaps | dash or take the long stairs | a palm fell in the storm: a narrow **log bridge** across each gap, so anyone can walk it |
| Sightlines | the roof sees the north lane | **vine curtains** hang from the north roof edge and cut that line |
| Light | sun | warm gold lanterns, no neon |

## Next, in order

1. **Phoenix plays it** (alone first, then a duel). Ask: which jumps felt great, which felt impossible, where did you
   hide, was the nest worth it? Write his words in [REBOOT_LOG.md](REBOOT_LOG.md).
2. Tune the gaps from what he says. **Change the level, never the movement.**
3. Add it to the menu (`FBTownPlaces.cpp`, `DefaultGame.ini`; other sessions were editing those on 2026-12-16), and put
   real pickups on the gold plinths (tagged `PickupSpot`, `Tier2` / `Tier3`).
4. Dress it to match `evidence/look-target/golden-day.jpg`: glass and iron palm house, real palms and ferns from the packs.
5. Join it to Ashgate as a district with a gate on each side (World Plan Step 7).
