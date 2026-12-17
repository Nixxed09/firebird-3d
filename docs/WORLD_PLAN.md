# One world: every map is a piece of Ashgate

Phoenix's words, 2026-12-16: "model all call of dutys levels, and counter strike levels too, as far as the design maybe.
Then we could style the levels in our game style, and combine them all into one big arena thats all one place that locks
and unlocks sections depending on the gametype. and change the stuff in the map based on the time of day, at night time
things get moved in things get moved out, the level changes, while still staying the same framework [...] the boundaries
the players play within that world also determine what the scene is like, where the holes are" (spelling tidied).

Status: plan only. Nothing below "What exists" is built. Read [LEVELS.md](LEVELS.md) first.

## What exists

| Piece | Where | Today |
|---|---|---|
| One town, gate to dome | `tools/editor/build_town.py` | Same coordinates in all six maps |
| Hours | `MOMENT` and `LIGHT` in that file | road, dawn, day, dusk, fire, ash: light, fires and rubble change |
| Locks | `closed(moment)` in that file | Barricades, set when the map is made |
| Who plays where | `FBTownPlaces.cpp` | One row per map: play bounds, enemy spots, Titan spots, gun spots |

So the idea is already true for Siege. What is missing: more parts of town, locks that follow the **game type**,
things that move between hours, and player-against-player modes in the town.

## What we borrow, and what we don't

Borrow how a layout **works**: lanes, timing, height, sightlines, how many ways lead into a place.
Don't trace a real map's floor plan, and don't use its name, signs or art, in the game or in file names. Those maps
belong to other companies and this repo is public. Ours is drawn fresh on Ashgate's streets, so it also fits better.

| Lesson | Seen in | What makes it work | Where it goes in Ashgate |
|---|---|---|---|
| Two goals and a middle | Dust II | Holding the middle lets you reach either goal sooner | Market + canal + square (exists, needs a middle) |
| One tight contested lane | Inferno | A narrow street both teams want early | **Weavers' Row**: new, between market and canal |
| Goals stacked on two floors | Nuke | Sound and stairs matter more than long sight | **The Cistern**: new, under the square |
| Tiny, mirrored, two houses | Nuketown | You meet at once; nobody is ever lost | **Twin Yards**: new, off the back street |
| A box of crates | Shipment | Constant short fights | **The Cooperage**: new, barrel yard by the canal |
| A building everyone wants | Crash | High windows see a lot and can be reached three ways | The bell tower house on the square |
| One thing to climb | Rust | High place is strong, and everyone can see you on it | **The Scaffold**: new, round a half-built statue |

Check each against the shared codex before building: `D:\TE-Code\ProductOS\GamesOS\docs\LEVEL_DESIGN_CODEX.md`,
sections M7 (multiplayer) and 3.1 (shooter).

## How it works: five words

- **District.** One part of town, with its own bounds, 2 to 4 ways in, and places for players, guns and enemies.
- **Gate.** A way between two districts. Open or shut. Shut always looks like something real: a barricade, a burnt
  cart, a lowered portcullis, a flooded passage. Never an invisible wall.
- **Hour piece.** A thing with a list of hours it is there for. Same street, different cover.
- **Match.** One row: game type, hour, which districts are open. This is all a new "map" needs.
- **Edge.** What you see past a shut gate. The rest of town is really there, so the view is different every match:
  dome and square from one, masts and canal from another. Shut gates keep holes you can see through, not walk through.

### Same street, other hour

| | Day | Dusk | Night | Morning after |
|---|---|---|---|---|
| Market | Stalls up: short sight, lots of cover | Stalls half packed | Cleared: long open street | Burnt frames to crouch behind |
| Canal | Boats tied up, bridge whole | Bridge is the only way | A barge has drifted in: a second way over | Water low: the bed is a path |
| Square | Fountain runs, carts of barrels | Carts gone | Fire closes one arcade | Roof down: a ramp to the walkway |
| Lamps | Off | Lit by the side that holds the place | Out, until you win it | Off |

Rule: each hour must change **one route** and **one sightline** per district. New colours alone don't count.

### First matches

| Match | Players | Open | Hour |
|---|---|---|---|
| Duel | 2 | Twin Yards | any |
| Free for all | 2 to 4 | Cooperage, or Scaffold | any |
| Two goals | 2 teams | Market, Weavers' Row, canal | day, night |
| Siege | 1 to 4 | Any two districts next to each other | any |
| Zombies | 1 to 4 | Starts in one; gates open as you go | night |
| Mission | 1 to 4 | All, one gate at a time | road |

## Build order

One step at a time. Don't start a step until the one before meets its "done when". Every step ends with
`.\tools\ue-capture.ps1` pictures, an entry in `REBOOT_LOG.md`, and a commit of only your own files.

1. **Gates that the match decides.** Give each place in `closed()` a name. Put one gate actor there instead of a fixed
   barricade, with open and shut. `FFBPlace` gets a list of shut gates. The host decides; guests copy.
   *Done when* the six levels play as before, and one map can start twice with different gates shut, host and guest alike.
2. **Twin Yards in plain blocks,** as a duel. Smallest new district, so it proves the whole chain.
   *Done when* from either start you can reach the middle in 4 to 6 seconds, neither start sees the other, and Nix and
   a friend have played five rounds. **Nothing gets stone or brass until a person says the blocks are fun.**
3. **Hour pieces.** A `when("day", "dusk")` wrapper in `town_kit.py`. Do the market row of the table above.
   *Done when* pictures from the same three spots at four hours show a different route and a different sightline.
4. **Style Twin Yards** like `evidence/look-target/golden-day.jpg`. *Done when* Phoenix rates the picture Good or Love.
5. **Two goals** on market, Weavers' Row and canal: blocks first, then style. Needs a new game type (hold or light the
   beacon). *Done when* bots on both sides win 40 to 60 percent of 50 rounds.
6. **Cooperage, Scaffold, Cistern,** each through blocks, play, style.
7. **Night falls during a match.** Between rounds the hour moves on and gates change. Needs all hours of a district in
   one map, so check speed first. *Done when* four players hold 60 fps on this PC through a change.

## Traps

- The whole town at 1920x1080 ran at 88 fps, worst moments 52 (log, 2026-12-16). Districts you can't see into must cost nothing.
- `ue-town.ps1` replaces everything tagged `TW`. Hand-made changes need another tag.
- The download is close to GitHub's 2 GB limit. Reuse the kit's pieces; check the ZIP size at every step.
- More than one tool edits this folder. Say which files you are taking before you start.
