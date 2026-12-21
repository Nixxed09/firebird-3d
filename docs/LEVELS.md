# FIREBIRD 3D Levels

This game follows the shared [Level Design Contract](../../LEVEL_DESIGN_CONTRACT.md)
(`games/LEVEL_DESIGN_CONTRACT.md` in the Phoenix workspace).

For the current Unreal maps, start with [Build the next street](#build-the-next-street).
The older browser contract in `archive/browser/tests` covers the legacy levels below.

## Build the next street

From the Firebird checkout in PowerShell 7, run `./tools/ue-street.ps1 list`.
The [street catalog](../tools/streets.json) connects each saved map to its
builder, playable entry, shared parts and named Unreal checks.

| Play | What to carry forward | What this encounter measures |
|---|---|---|
| `./tools/ue-street.ps1 play torches` | First Torches at dawn. An overturned chair and two places set tell you who left. The bookseller stands across the lane. | A controlled broadside shot isolates the plate, gear, brass bounce and injured stride. The harness briefly holds movement. The playable bookmark leaves the Hound live. |
| `./tools/ue-street.ps1 play gate` | Market Gate on the campaign road. Approach by the wagon, flank through the wheelwright, take the stairs, then drop back to the street. | A moving Hound takes a real shot and commits to a charge. Dodge, finish, see the objective change. Check the same corner with two pings and the radio visible. |
| `./tools/ue-street.ps1 play bookseller` | Start at the town gate. Ring the shop bell as the Hound winds up, then take the back stairs to the bookseller's desk. | A shot before the tell swings the bell. A shot during the tell interrupts the charge, clears two rear posts and lights the way upstairs. |
| `./tools/ue-street.ps1 play row` | Bellfounders' Row at blue hour. A delivery blocks one sightline. The circuit of lamps tells you where the next throw is going. | Quick Play opens the duel. Survive a live throw, break the next windup at the flame, finish with the fist and restore the lamps. |
| `./tools/ue-street.ps1 play quay` | Odo's Quay after the market. A ledger and unsent bells mark a freight bridge on the south towpath. | Fire one round into the red lock, watch both leaves settle, cross on foot and climb back into the fight. |

Market Gate and Odo's Quay are on the same continuous campaign road.
First Torches revisits the market at dawn. The Row is a separate saved
street. See [WORLD_PLAN](WORLD_PLAN.md) for the district layout.

### Odo's Quay

On the canal leg, face the palace and go left past the timber bridge.
Follow the south stairs down and turn back toward the water. The red
disc beside the raised deck is the release. Wait for the landing lamps,
cross the timber and walk around the foot of the far stairs. Climb to
the inner gate and finish clearing the guards. The two high bridges and
the northern barges remain alternatives. The lift stays down through
respawns and resets for the next round.

`Play-Odos-Quay.cmd` starts solo at the lower landing. The normal campaign
still begins on the gate road. Rebuild the shared road once with
`./tools/ue-street.ps1 build quay`, then run `./tools/ue-street.ps1 check -Uses routes`.
Use `capture quay` for six views. See the [bridge parts](PRIMITIVES_REFERENCE.md#freight-bridge).

### Start with the smallest change

1. Pick a job someone left, a landmark visible on entry, a protected
   crossing, a second way out and a visible consequence of the fight.
   Use the [sightline rules](MAP_LOGIC_BIBLE.md) and [asset list](ASSETS.md).
2. For another hour of the market, use the shared town and choose one
   counter arrangement. For a standalone fight, add a new keyed layout
   alongside `bellfounders_row` in [build_town.py](../tools/editor/build_town.py).
   Register the function in `STREET_LAYOUTS`. Copy the Row's `levels`
   entry with a unique key, map and layout. Pick a light preset, seed
   and player start in centimetres plus yaw. The builder loads or creates
   the level, removes only TW-tagged pieces, places light and start,
   flushes instances, and saves. Keep those operations out of the layout.
3. `./tools/ue-town.ps1 -Moments <key> -NullRHI -NoShots` builds just that
   geometry. Check the save line before connecting gameplay. A new map
   still needs a runtime entry, spawns and package inclusion. Pick a
   bookmark in `FBMoment.cpp`, a campaign stop in `FBHallMarch.cpp`, or a
   solo mission like `FBBellRow.cpp`. Reuse the [weapon and encounter
   parts](PRIMITIVES_REFERENCE.md#street-and-weapon-components).
4. Add a `streets` entry with the level key, launch flags, shared parts in
   `uses`, and tests with explicit proof names. New scenarios need their
   own dispatch in `FirebirdAutomation.cpp` and `ue-capture.ps1`. Prove
   both the intended route and its opposite, as with walking beside the
   carpet and failing to stand under it. Choose a shot that shows the
   outcome. A copied list of another encounter's successes proves nothing.
5. Add `-Compile` to rebuild C++ once for a whole selection. Run `plan` before
   starting Unreal. Use `check` for gameplay and `capture` for actual
   images. Record human observations separately in [REBOOT_LOG](REBOOT_LOG.md).

```powershell
./tools/ue-street.ps1 plan -Uses hound
./tools/ue-street.ps1 build gate
./tools/ue-street.ps1 check -Uses sixgun -Compile
./tools/ue-street.ps1 capture finishes
./tools/ue-street.ps1 check
```

`build` replaces generated pieces in **one** saved level. `check` runs
the existing local editor binary without drawing frames. `capture` runs
muted and checks the PNG files. Neither rates the work. For timing and
sound use `play`, then ask someone to find the alternate route unaided.

### Compare the same weapon

Use `./tools/ue-street.ps1 play row -Hero 0` for Nix and repeat with
`-Hero 3` for Odo or `-Hero 2` for Riley. Without the override the game uses the selected hero.
Look at the barrel collars, moving cylinder and front sight as the
hammer falls. The regular hero abilities still apply. For a controlled
comparison use `capture finishes`, which swaps holders on the same gun.
Open `compare.html` in the printed capture folder. Select a name to swap
views and toggle **Full frame** to check sight and overlay clearance.
The page includes all three PNGs so it can be viewed offline.
Use `check -Uses handling` for the weapon drills alone or
`check -Uses sixgun` to include them with the streets and finishes.

## Status

| Level | Checked | Bot-played | Human-played |
|-------|---------|------------|--------------|
| E1M1 Ash Gates | yes | pending (playtest harness in progress) | no |
| E1M2 The Furnace | yes | pending | no |
| E1M3 The Reset Engine | yes | pending | no |
| E1M4 Riley's Trial | yes | pending | no |

## Cue language (rule N2)

- **Pair of torches beside a door:** this door matters. Used for key doors, the
  critical path, key rooms and exits. Single torches are just room lighting.
- **Red / blue:** keycards, their doors, and their colour on the automap.
- **Green panel in a wall:** the exit switch. Press E.
- **A wall that looks different:** it might be a secret. Never required.
- **Mercury cask next to a Hollow:** an answer, not a hazard, if you shoot from far away.

## One town, five hours (2026-12-16)

### Market gate in Take Back the Town

Open **Play > Story > Take Back the Town**. Enter with the Sixgun. Look past
the scattered books to the cart. Fire low as the Clockhound plants its feet.
Wait for the spring to catch, step off its line and move in while it skids.
The first lamp pair comes back when the whole party's one Hound is down and
someone reaches the entrance. The next push is through to the canal.

The road combines three ideas in one Ashgate block. A string of short
cover crossings leads to the wagon. Two open shops connect the street to
a back lane for a flank. Take the rear stairs through the wheelwright's
upper floor to shoot down across the wagon, then drop from the open end.
At the blue arch, slide under the cloth or stay upright beside it.

The wheelwright left a ledger, fittings and a matching wheel at the red
shop. The cart blocks fire. Loose stock is scenery. Keep that distinction
when reusing the shop in another ward. The Rebuilders have cut power to
the lamps, and releasing light restores them by Resonance. The original
town, era and alignment still apply.

**The Bookseller's Bell** is a second way through this fight. Play from
the gate with `Play-Booksellers-Bell.cmd` or enter from the campaign.
Walk through the stone arch and look up to the right, just past the book
stall. Aim at the bronze bell under the balcony. Fire when a blue ring appears
as the Clockhound plants its feet. Close in and use the Ember Fist (F)
while the shell is open. Missing the timing leaves the street fight intact.

When the warning gets through, five enemies remain in solo play. The
two posts by the rear stair start empty. Enter the shop through the
arch between the bell and the wagon. Turn left out the back door,
round the foot of the stairs and climb
back toward the gallery. Cross the upper floor and turn left on the
balcony. At the desk the team gets twelve sparks each, up to capacity,
once per run. The open end drops back to the wagon.

The bell, target, desk and lamps live in `FBMarketBell.cpp` and use the
saved road's balcony. Recompile after changing their positions. If the
gallery moves, check both `./tools/ue-street.ps1 check bookseller` and
`./tools/ue-street.ps1 check gate` to exercise both ways through.
For a single build and run, use `Build-Firebird.cmd -Check bookseller`.
Add `-CheckOnly` to repeat on the same binary, or `-Video` to record
the attempt. Both read the play options from the street catalog.

**Repeat the checks** from the Unreal project with the installed town packs.

* `tools/ue-town.ps1 -Moments road -NoShots -NullRHI` rebuilds the saved level.
* `tools/ue-capture.ps1 -Scenario town -Town march` checks connected floors,
  clear spawns, overhead clearance and the two sides of the blue arch.
* `tools/ue-capture.ps1 -MarketPass` drives the story opening with player input.
  Two local marker calls test overlapping pings. The run ends at the
  next checkpoint. The full campaign run is
  `tools/ue-capture.ps1 -Scenario solo -Town march`.

Where this is going (True-Earth `RealmSky` projection dome, fractal Ashgate cells, runtime gates, and hour-driven routes): [WORLD_PLAN.md](WORLD_PLAN.md).
Living Port Campaign & playable Port Contracts (Hostage Rescue, Bank Heist, Fire Brigade Assist, Harbor Gold Raid): [CAMPAIGN_DESIGN.md](CAMPAIGN_DESIGN.md).
Unified Master Roadmap, Fire & Rebuilding Lifecycle (`FBState:`), Cultural Biomes, Factions & Reusable Model Primitives: [MASTER_NODE_ROADMAP.md](MASTER_NODE_ROADMAP.md) · [PRIMITIVES_REFERENCE.md](PRIMITIVES_REFERENCE.md) · [MAP_LOGIC_BIBLE.md](MAP_LOGIC_BIBLE.md) · [ASHGATE_BIOMES_AND_CULTURES.md](ASHGATE_BIOMES_AND_CULTURES.md) · [ASHGATE_FACTIONS_AND_WORLD_SCALE.md](ASHGATE_FACTIONS_AND_WORLD_SCALE.md).

Phoenix's words: "C is dope, thats tartaria, thats what i think we should model this game after largely" and
"all the maps could connect to the same town in different parts of the day, different parts walled off at
different times for different maps". Picture C is `evidence/look-target/golden-day.jpg`.

The town is **Ashgate**. The **Rebuilders** burn it in one day and one night ([SETTING_BRIEF](SETTING_BRIEF.md)).
Every level is the same streets at a different hour, with barricades shutting the rest.

| Hour | Menu name | Part that is open | Map | What has happened |
|---|---|---|---|---|
| Dawn | First Torches | Market street, two shops, back lane | `L_TownDawn` | The crews slip in with the mist |
| Day | Hold the Square | Square, arcades, back street, palace | `L_Town` | The palace has just caught fire |
| Day | Mission: Take Back the Town | All of it, gate to dome | `L_TownRoad` | You push in from the town gate |
| Dusk | The Last Bridge | Both canal banks, bridge, low paths | `L_TownDusk` | The crews hold the far bank |
| Night | Under the Dome | Palace steps, terrace, round hall | `L_TownFire` | Everything burns |
| Next morning | The Morning After | Square in ash | `L_TownAsh` | The last crews pick over the ruins |
| Inside | Inside: The Bell Engine | Vaulted copper-coil dynamo hall, two-story galleries, east fire windows | `L_TownVault` | Defend the old city's engine hall from Rebuilders & the Iron Colossus |
| Co-op / Solo | Giants' Gauntlet | Ashgate Square | `L_Town` | Face towering Giants and all three Giant Bosses (Forge Titan, Iron Colossus, Belfry Giant) back-to-back |

The six town levels are Siege: three waves (with Giant Bruisers from wave 2), then a map-specific Giant Boss (Forge Titan, Iron Colossus, or Belfry Giant). All can be played alone or hosted.

**First Torches, one-on-one.** Open `Play-First-Torches.cmd`
in a development build. Look left from the barrels. A bookseller left
two plates under a lamp. The other chair is down and the flask has rolled
into the street. Across from the table one book lies apart from the stock.
The Clockhound waits between the stalls. Approach or fire to wake it.
Put one Sixgun round into the near front leg. Watch which paw it protects
as it crouches. Dash sideways after it locks, then close in and press F.
Repeat the command to reset the bookmark. Normal Dawn Siege keeps its
wave order, with hounds arriving in wave two.

**The mission** (`FBHallMarch.cpp`). Eight legs: gate road (safe) -> one enemy alone -> market -> canal ->
inner gate -> square -> palace steps -> dome and Titan. If you fall you come back at the start of the leg, with
only the plain sixgun. A blessing after the market, the inner gate and the square.

**How it follows the Lila plan** ([LILA_ALIGNMENT](../LILA_ALIGNMENT.md))

| Law | In the town |
|---|---|
| Resonance | Win a place and its street lanterns light again. The dome lights last. |
| Remembering | The same streets return at every hour, so the player knows what was lost. |
| Teaching dial | One radio line per leg, before the fight: Riley coaches, Odo speaks for his bells, the Reckoner speaks once, before the Titan. |

**Making the maps.** `tools/ue-town.ps1 [-Moments road,dawn,day,dusk,fire,ash]`. Pieces: `tools/editor/town_kit.py`.
Layout, light and barricades: `tools/editor/build_town.py`. Enemy, Titan and gun places: `FBTownPlaces.cpp`. You can
edit maps by hand, but running the script again replaces every piece tagged `TW`.

**Stand-ins.** Arches, columns, windows, doors, trim, bridge, rails and cart wheels are real pack pieces. Plain
walls, roofs, domes, tower and fountain bowls are simple shapes covered in scanned stone.

**What is left, in order**

1. **A person plays each level and the mission.** *Done when* Phoenix says what is boring, confusing or too far to run.
2. **New bodies** for the hound, the bell ringer and the Titan. Phoenix sees a picture of each first.
3. **Closer to the picture:** statues, finer carving. No statue in the packs we own. *Done when* Phoenix grades it
   Good or Love beside `golden-day.jpg`.
4. **Move duel, free for all and zombies into the town,** then retire the old hall, Furnace and Cinder Yard.
5. **Speed.** *Done when* a four-player fight holds 60 fps in the square and the market on this PC.
6. **Inside the old machine,** from `old-power-inside.jpg`.

## The Hanging Garden (jump map, gray box, 2026-12-16)

A jungle-garden skate park for the locked movement: the better you jump, the higher you get. Day gates open,
night gates shut. Brief, tiers and how to play it: [JUMP_GARDEN.md](JUMP_GARDEN.md). Not played by a person yet.

## The Skylark (airship over the town, 2026-12-16)

An airship circling 250 m above Ashgate. Map `L_Skylark`, built by `tools/editor/build_airship.py`; the turning town is `AFBAirshipDrift` (`FBAirship.cpp`).

- **Layout lesson: Call of Duty 4's *Wet Work*.** A long deck (60 m by 14 m) with crates in three lanes (port rail, middle, starboard rail). At the bow, a two-floor bridge whose upper windows watch the whole deck. Under the deck, a hold the full length of the ship as the flank, with three hatches and stairs. At the stern, a raised gun deck. Starts are on the bridge's ground floor and on the gun deck.
- **Look: the sky ships of BioShock Infinite, in Ashgate's brass and canvas.** Canvas balloon with brass hoops, brass rigging rods to the rails, engine pods and propellers, the town's stone for the bridge.
- **The ship never moves.** The town below turns round it (one circle in 6 minutes, on the host's clock), so walking, shooting and online play stay steady. Overboard sends you back to your checkpoint (below Z -700).
- **In the menu** under the town places as THE SKYLARK: a duel against the rival (or a friend over LAN), packed with the game. Solo duel rival spawns at the bow bridge house facing the stern gun deck, with deck weapon pickups along the crate lanes and bridge house; open stone side windows on both bridge floors, watertight timber sub-deck & dual-side lanterns in the cargo hold, stanchion-mounted deck rail lanterns, crimson & brass pennants, and Ashgate bell towers/canal bridges turning below. **Not done yet:** a frame rate check. Pictures: `docs/evidence/skylark/`.

## Briefs

### E1M1: Ash Gates
- **Role:** intro. **Teaches:** move, shoot, open doors, one imp, the
  shotgun, barrels, keys and locks.
- **Player goal:** find the blue keycard → find the exit switch.
- **Beats:**
  1. Safe start room.
  2. Door directly ahead (the prompt teaches E).
  3. One Hollow, alone, in the shotgun room.
  4. Shotgun in plain sight.
  5. A second Hollow standing by mercury casks (teaches casks).
  6. A torch-flanked door to the hall.
  7. The hall: the torch-lit blue door is visible first (lock before key),
     then the key under torches at the far end.
  8. The exit room, its switch flanked by torches.
- **Optional:** the secret wall beside the start room (Phoenix Orb, shells).
- **First confusion:** where the key is. The fix: the blue door is lit and
  visible on entry, the key is lit, and the goal marker appears once the key
  has been seen.

### E1M2: The Furnace
- **Role:** ramp. **Teaches:** the red key in a side room; Hollow Hounds in number.
  **Tests:** doors, barrels.
- **Beats:**
  1. Start corridor (safe: no sightline to demons).
  2. Central hall.
  3. West room holding the torch-lit red key.
  4. East barrel room (optional).
  5. The torch-flanked red door.
  6. Exit room, with its Hollow Hounds pulled back from the door.

### E1M3: The Reset Engine
- **Role:** test. **Teaches:** the Reset Warden (the old Ember Knight).
  Theme: the engine burying Ashgate, guarded by a knight whose dragon pact was broken. **Tests:** everything in
  E1M1–2 at once.
- **Beats:**
  1. A long corridor.
  2. The engine hall with the Warden and his Hollow escorts.
  3. The torch-flanked key room to the east.
  4. The torch-flanked red door.
  5. Exit.

### E1M4: Riley's Trial
- **Role:** finale. **Teaches:** nothing new. Riley uses what the player
  already knows (A2). **Tests:** everything.
- **Beats:**
  1. Armoury start.
  2. Hall.
  3. Torch-flanked blue-key room.
  4. The torch-flanked arena door.
  5. Riley.

The game's words follow [THEME_ALIGNMENT.md](../THEME_ALIGNMENT.md) (dragon-age-earth). Level ids (E1M1-E1M4)
and maps did not change with the theme pass.
