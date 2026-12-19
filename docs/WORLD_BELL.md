# The World Bell

The first arena built the mythic way (the user, 2026-12-16: "get much more in the spirit of this and stay out of the realistic
ness, lets build this as epic as we can"). It is one place played at two hours, the rule from [WORLD_PLAN.md](WORLD_PLAN.md):
**each hour must change at least one route and one sightline.** Here the change is the bell itself.

## The place

A star fort on the flat top of a stump as wide as a town, under the firmament. A gold net of ribs carries the sky. At the
edge of the world stands a wall of ice. Out past the walls: the World Tree, turned to stone; a capital at the end of the
great road; star cities on their own stumps, pouring water into the clouds; four colossal Bell-Wrights up to the chest in
cloud, all looking at the bell; airships. At night the stars are the real ones of a winter night over Ashgate, taken from
GamesOS `firmament.json` (125 of its 288 stars are above the horizon).

In the middle, a bronze bell 22 m across hangs from a frame of four stone legs, under a ring of sky-clock hoops.

## Two hours, one ground

| | Day (`L_TownBell`) | Night (`L_TownBellNight`) |
|---|---|---|
| The bell | Hangs high. The middle is open: long sightlines across the ring | Down on the anvil. It is a room with four doors that never line up with the starts |
| Its weights | Down: they plug the Low Road and stand as chest-high cover | Up on their chains: the **Low Road is open**, a fast lane under the south side |
| High Walk | A gap in its middle (about 6 m: a risky jump) | The north weight rises level with it and **closes the gap** |
| Light | Sun from the south-west | Moon, braziers, firelight out of the bell's doors |

## The bell comes down (day map, live)

In `L_TownBell` the round starts at noon. When the Titan arrives the sun sets over nine seconds, the bell drops onto the
anvil and becomes the four-door room, the weights rise out of the Low Road (opening it) and the north weight closes the High
Walk gap. The fight changes shape under you. `FBBellDrop.cpp` does it from the hall's replicated `bFinale`, so every
machine sees the same drop with no extra network traffic. A new round puts it back at noon. The night map stays as the
"already down" version for a whole round at night.

## How it plays

Mirrored: the **Sun House** (+X, red banners) and the **Moon House** (-X, blue). Each house has a hall below, a room above
with a balcony looking at the bell, and a bridge to the High Walk. The straight line from yard to bell is always broken
by a wall. Three strata, kept focused: the street is the main stage, the High Walk is an exposed perch with gaps to drop
through, and the Low Road is one short fast lane, never a maze.

**You leave a mark.** In Siege, every wave you win lights a ring of lanterns (yards, then the High Walk, then round the
bell), and they stay lit for the rest of the round (`FBHall.cpp`, `FBHallMarch.cpp` ShowStep, tags `Relit1` to `Relit3`).

Menu: THE GOLDEN TOWN, rows **THE WORLD BELL: DAY** and **THE WORLD BELL: NIGHT**. Enemy, Titan and gun places are in
`FBTownPlaces.cpp`.

## Making it

```
"C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --python art/source/world_bell/build_world_bell.py
.\tools\ue-bell.ps1 -Import            # first time, or after the Blender pieces change
.\tools\ue-bell.ps1 [-Hours day,night] # pictures from the running game land in captures\ue\bell-<time>
```

Blender models the great pieces (bell, legs, crown, sky-clock hoops, star fort, stump, World Tree, vault, ice wall, cities,
causeway, airship). `tools/editor/build_bell.py` lays out the rest with `town_kit.py`. Everything goes in
**`/Game/FirebirdBell`**, not `/Game/Firebird`, because `/Game/Firebird` is packed into every version of the game and the
ZIP has about 60 MB left under GitHub's 2 GB limit. The far pieces (tree, ice wall, stump) are thinned in Blender; all of `/Game/FirebirdBell` is 23 MB uncooked.

## Proof (bot-played, editor build, 2026-12-16)

- `ue-capture -Scenario town -Map /Game/FirebirdBell/L_TownBell` and `...Night`: all pass. 16 enemy places clear, 4 starts
  clear, every place reached (about 7,000 square metres to walk), no way out.
- `ue-capture -Scenario solo -Town bell` and `-Town bellnight`: the bot finishes Siege, three waves and the Titan, on both.
- Day map with the drop: the bot finishes Siege; the log shows `bell_drop moves=21 chains=8 night=31`, then `bell_down` as
  the Titan comes (`evidence/world-bell/bell-comes-down.jpg`).
- Two players on the LAN (`ue-hall-test -Town bell` and `-Town bellnight`, host and guest on this PC, 2026-12-17): both
  pass and win Siege; on the day map the guest's own log shows `bell_down`, and the guest's picture shows the fight from
  inside the fallen bell (`evidence/world-bell/lan-guest-inside-bell.png`).
- **Not tested:** frame rate (six other Unreal processes were running on this PC), two separate computers, the packaged
  game, and any person playing it.

## Landing it

Not in the packaged game yet. To ship it: add `/Game/FirebirdBell` to
`DirectoriesToAlwaysCook` and both maps to `MapsToCook` in `DefaultGame.ini`, and check that the ZIP stays under 2 GB.

**Next:** Nix plays five rounds on each hour and says whether night feels like a different fight.

Pictures from the running game: `evidence/world-bell/day.jpg`, `evidence/world-bell/night.jpg`.

## Where it stands (2026-12-19 closeout)

Branch `claude/world-bell`, rebased on `claude/firebird-ue` at `60bed22`, pushed to `origin`. **Not merged into
`claude/firebird-ue`**, for two reasons:

1. **The solo bot round now times out on both bell maps.** Before the rebase (base `57071a1`) it passed on both, and the
   two-player LAN test passed on both. After the rebase onto `fb3f261` and `60bed22` (heroes, new enemy cover and bot code
   from other sessions), the bot clears all three waves and reaches the Titan, then gets only 3 of about 6 finishers in
   280 game-seconds. It sits around (766, 1561) trading shots with an enemy in cover near (878, 1260). `L_Town` still
   passes on the same build. Start here: `.\tools\ue-capture.ps1 -Scenario solo -Town bellnight`, then look at
   where enemies take cover round the bell and its weights (`FBTactics`), and whether the cover pieces block the bot's aim.
   Later the same day: the Titan is now 1.95 times its old size (`AForgeTitan::ConfigureBoss`), so its arrival spots moved
   out of the lanes between the bell and the houses to open ground (`FBTownPlaces.cpp`). After that, **night passes** (bot
   frees the Titan 28 s after it arrives) and **day still fails**: the Titan reaches Phase II at half health and never
   cracks, in two runs, even with the time limit raised to 480 s (that change was tried and taken back out). So the lead is
   the live bell drop: something that moves or hides at the drop (`FBBellDrop`: lifted weights, hidden actors keep their
   collision) probably stops the bot's shots or the Titan's damage. Turning off collision on hidden pieces (`eeee689`) did
   not fix it. Next: log the Titan's health and the bot's hits each second on the day map, and try one run with
   `FBBellDrop` left out of the map, to prove whether the drop is the cause.
2. **The menu rows would point at maps the package does not have.** `/Game/FirebirdBell` is not cooked. Land the menu rows
   together with the `DefaultGame.ini` cook lines (see "Landing it") and a ZIP size check, at a time agreed with whoever is
   packaging.

`tools/check-movement-lock.ps1` fails on the trunk itself (hero SpeedMult and DashMult in `FBHeroes.cpp`, not World Bell code).

Still not tested: frame rate, two separate computers (Skybox has no remote access; someone must sit at it once), people.

