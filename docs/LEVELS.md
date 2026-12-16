# FIREBIRD 3D Levels

This game follows the shared [Level Design Contract](../../LEVEL_DESIGN_CONTRACT.md)
(`games/LEVEL_DESIGN_CONTRACT.md` in the Phoenix workspace).

Check the maps after every change:

```
node archive/browser/tests/levels.contract.test.js
```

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

## One town, four moments (decided 2026-12-16)

Phoenix's words, about the four concept pictures: "C is dope, thats tartaria, thats what i think we
should model this game after largely ... after the fire, at night, this is the whole game, it could be
played in this town in these different moments of the town."

| Moment | Picture | What it is for |
|---|---|---|
| Golden day | `evidence/look-target/golden-day.jpg` | The main look. Build this one first. |
| Night of the fire | `evidence/look-target/night-fire.jpg` | The same streets, burning. |
| Morning after | `evidence/look-target/morning-after.jpg` | The same streets in ash, some walls gone. |
| Inside the old machine | `evidence/look-target/old-power-inside.jpg` | One building of the town, from inside. |

The pictures were made by an image AI to choose a direction. **The first three moments are now built and
playable** (2026-12-16) as `L_Town`, `L_TownFire` and `L_TownAsh`: Siege, alone or hosted, from THE GOLDEN
TOWN on the title menu. Only bots have played them. Game pictures beside the target:
`evidence/town/first-look.jpg`. The old machine is not built.

**Why one town works.** Streets are built once and reused. Players learn the town, so seeing it burn
means something. Only the light, sky, fire, ash and a set of broken pieces change.

**How it is made.** `tools/ue-town.ps1` lays the town out from packs we already own and saves normal maps.
Pieces are in `tools/editor/town_kit.py`, the layout in `tools/editor/build_town.py`. You can edit the maps by
hand, but running the script again replaces every piece tagged `TW`. The three maps share one layout, so a
change to the streets reaches all three.

**The square.** 49 by 38 m. Palace and steps east, shut gate west (players start there), covered arcade and
back street south, high walkway north with stairs at both ends. Fountain, three wagons, crates and barrels
for cover. Unseen walls stop anyone leaving.

**Stand-ins.** Arches, columns, windows, doors and trim are scanned pieces. Plain walls, roofs, the domes, the
tower and the fountain bowls are simple shapes covered in scanned stone.

What is left, in order:

1. **A person plays it.** *Done when* Phoenix has played Siege in all three and says where it is boring,
   confusing or too far to run.
2. **Torch men in place of the stone enemies.** Look approved 2026-12-16: "torch men look dope as hell".
   *Done when* every Siege wave is made of them.
3. **Closer to the picture.** Missing today: thick black smoke over the palace, water falling in the fountain,
   statues in the niches, a wetter shine on the stone, finer carving on the palace.
   *Done when* Phoenix grades it Good or Love beside `golden-day.jpg`.
4. **Inside the old machine,** from `old-power-inside.jpg`, with the Modular Old Power Plant pack.
5. **More ways to play in the town:** zombies at night, free for all in the ash.
6. **The bigger town,** below. PROPOSED: Phoenix asked whether the levels are as big as Call of Duty 1's. They are not.

## The bigger town (proposed 2026-12-16, nothing built)

**Why.** The town today is about 68 by 56 m: one square, one back street, no insides. The aim is about three
times the ground, with buildings you fight through, and a mission with a start and an end.

**New places, joined to the square we have**

| Place | Where | What it is for |
|---|---|---|
| Gate road | West, behind the shut gate | The safe start. The burning dome shows over the roofs from the first step. |
| Market street | South-west, joins the back street | Close fighting between stalls; two shops you can walk through |
| Canal and bridge | Between market and square | One long view, for the long rifle; a low path under the bridge |
| Houses | North, behind the high walkway | Stairs, rooms and windows; a way over the roofs |
| Palace hall | East, through the great gate | The last fight, inside, under the burning dome |

**Level brief**

- LEVEL: The Golden Town / mission 1. ROLE IN ARC: first full mission.
- TEACHES: the torch man. TESTS: aiming, cover, changing guns.
- PLAYER GOAL: "Reach the burning palace".
- THE IDEA: take the town back street by street. FANTASY: "I'm the one running toward the fire."
- WEENIE: the green dome, seen from the start and reached at the end.
- BEATS: gate road (safe, pick up a gun) -> one torch man alone -> market -> bridge and riflemen ->
  houses or canal path, player's choice -> the square, full fight -> palace steps -> palace hall.
- INTENSITY: 1 2 4 6 3 8 5 9 2.
- OPEN LOOPS: the shut town gate, seen from both sides; the bell tower door.
- SHORTCUT: the town gate opens once the square is won, so a player who falls comes back close.
- THREE MOMENTS: the dome seen over the gate; the square catching fire; the great bell falling in the hall.
- PAR: 8 to 10 minutes. FIRST CONFUSION: which way at the bridge. Fix: light and smoke on the palace side.
- DIFFICULTY and secrets: decide after the blocks are played.

**Steps**

1. **Plain blocks for all five places** in a copy of the day map. *Done when* a bot walks from the gate to the
   palace hall by both routes, and no start, spawn or exit is blocked.
2. **Phoenix plays the blocks.** *Done when* Phoenix says the size and routes are right. No art before this.
3. **Build it properly,** one place at a time, in this order: market, bridge, palace hall, houses, gate road.
   *Done when* each place has a game picture beside `golden-day.jpg`.
4. **The mission:** goals, fights per place, places to come back to. *Done when* a bot and then a person finish it.
5. **Night and morning versions** from the same streets. *Done when* both finish the mission.
6. **Speed.** *Done when* a four-player fight holds 60 fps in the square and the market on this PC.

**Before step 1.** The D: drive had 16 GB free on 2026-12-16. Clear space first, and ask before deleting anything.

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
