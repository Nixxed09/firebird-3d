# The Drill Yard: Firebird's training course

Asked for on 2026-12-16: *"create a training course people can play to understand the movement and shooting and
weapons and things, model it off the other great trainers out right now for popular games like this one"*, and
*"get good at it and learn the tricks"* (spelling tidied).

**Status (2026-12-17): part 1 (the Run) is built (`L_TrainingYard`, `.\tools\ue-training.ps1`), its clock and straw men work, and the training bot has run it clean (13 of 13 men, 20.27 s). Not yet on the menu, not yet played by a person.** Parts 2 and 3 are design only. Movement numbers come from [MOVEMENT_REACH.md](MOVEMENT_REACH.md)
and are locked ([MOVEMENT_LOCK.md](MOVEMENT_LOCK.md)): the course fits the movement, never the reverse. Guns come
from [WEAPONS.md](WEAPONS.md). The jump practice line in the Hanging Garden ([JUMP_GARDEN.md](JUMP_GARDEN.md)) is
a different thing: a battle map you can practise in. The Drill Yard is where a new player learns, then comes back
to beat their time.

## What the best ones do (and what we take)

From memory of the games, not checked against their current versions; check before quoting any of this publicly.

| Course | What makes it work | What we take |
|---|---|---|
| Titanfall 2, the Gauntlet | One short line through every move, then a timed run with a board of best times and instant restart. Missed targets add seconds. Players replay it for hours. | **The Run**: a 45 to 70 s line, instant restart, +2 s per missed target, best time and a ghost of your best run |
| Halo Infinite, the Academy weapon drills | One weapon, one short challenge, bronze, silver and gold scores. | **Drills**: one gun or move each, 30 s, three medals |
| Apex Legends, the Firing Range | Every gun on racks, dummies at marked distances, damage numbers, dummies that strafe. No timer, no pressure. | **The Range**: free practice with all six guns, 10/25/50/100 m dummies, moving dummies |
| Valorant, the Range shooting test | A short test with easy, medium and hard, the same every time, so you can see yourself improve. | Drills have the same three levels, and the same targets every time |
| Overwatch, the Practice Range | Try every hero's tools on bots before a real match. | A stand for the Bell Blaster, Ember Fist and freeing a cracked Hollow |

Rule we keep from all of them: **each station teaches one thing, alone, before anything mixes it with another.**
The level design codex says the same (`D:\TE-Code\ProductOS\GamesOS\docs\LEVEL_DESIGN_CODEX.md`).

## Where it is

The Ashgate fire brigade's drill yard, behind the station house: stone yard, timber drill tower, hose racks,
brass bells, straw targets dressed as torch men. It fits the golden town
(`evidence/look-target/golden-day.jpg`), and can join Ashgate as a district later ([WORLD_PLAN.md](WORLD_PLAN.md)).
Gray box first: map `L_TrainingYard`, builder `tools/editor/build_training.py`, tag `TR`.

## Part 1: The Run (Gauntlet)

One line, start bell to finish bell. A clock on screen. Hit every straw man on the way; each one missed adds 2 s.
Fall into a pit and you're back at the last bell in a moment, with the clock still running. **Restart: one key,
under a second.** Sizes in cm.

| # | Station | Teaches | Built to |
|---|---|---|---|
| 1 | Lantern lane | run and look | lane 450 wide, 1400 long, three lanterns to run through |
| 2 | The wall | jump onto a ledge | ledge 105 high (jump reaches 131) |
| 3 | The ditch | running jump | gap 600 (flat running jump reaches 816) |
| 4 | Hose gate | slide | gate 110 high, slide run 900 under an awning |
| 5 | The dash gap | jump + air dash | gap 1000, gold edge; stairs out of the pit are the slow way. At 1100 only a late dash made it; at 1000 a jump alone still falls, so the dash is needed |
| 6 | Side-step alley | ground dash sideways | a swinging beam you dash past, lane 450 wide |
| 7 | Gallery on the move | shoot while running | 6 straw men pop up along a 1400 run, sixgun |
| 8 | Close quarters | Coach Gun | 3 straw men round a corner, pick the gun off the rack as you pass |
| 9 | Long shot | Long Rifle and scope | one far man on the tower at 4000, from a marked spot |
| 10 | The bell | Bell Blaster, then Ember Fist | a pack of 3 straw men cracks; punch the shell to free it |
| 11 | Finish | | bell rings; time, medal and best time |

Expert shortcut: a **1350 double-dash gap** from 5 to 7 that saves about 4 s. It's never required.

Times (set from bot runs, then checked against people): **par** = the bot's slowest clean run, **gold** = the bot's
best run plus 10%. A person who beats gold is better than our bot, which we want to happen.

### What the bot learned (2026-12-17, `-FBScenario=train`, 12 tries)

The bot ran the course 12 times: jump 140, 80 or 30 cm before each edge, and dash after 0, 0.12, 0.25 or 0.40 s in the air.

| Dash after the jump | Result at the 10 m gap |
|---|---|
| no dash | falls every time |
| 0.12 s | falls every time: dashing early spends the dash while still rising |
| 0.25 s | makes it from 80 or 30 cm before the edge |
| 0.40 s | makes it from 80 or 30 cm; from 140 cm it falls |

**The tricks:**
1. Jump late, close to the edge. Its best run jumped 30 cm before it: **20.27 s**, every man down.
2. Dash a quarter second after the jump, near the top of the jump, not straight away.
3. Slow to a walk while a man is close. Running past costs 2 s per man left standing; walking a second costs less. Before it learned this, it hit only 3 or 4 men and took 30 to 35 s.
4. Stop dead for the long rifle shot. Aiming while moving misses.

**Times:** gold **22 s** (the bot's best plus 10%), par **30 s** (its slowest clean run). Each man still standing at the finish adds 2 s.

## Part 2: The Range (free practice)

All six guns on racks. Straw men at 10, 25, 50 and 100 m with brass distance plaques. A lever turns on moving men
(walk, strafe, strafe and jump). Damage numbers and weak-spot hits already show in the HUD (`FBWeaponHud.cpp`). No
timer.

## Part 3: Drills (medals)

30 s each, easy, medium or hard. Same targets every time. Bronze, silver and gold.

| Drill | What you do |
|---|---|
| Six for six | sixgun: six weak-spot hits, fastest wins |
| Reload dance | empty the sixgun, reload, and get back on target (teaches the 2.1 s reload) |
| Coach Gun doors | clear three rooms, two shells each |
| Long Rifle tower | five far men, scoped |
| Dash and shoot | dash between two pillars and hit a man after each dash |
| Sun Lance lift | burst up to a ledge you cannot jump to |
| Free the Hollow | crack with the bell, punch the shell, before it recovers |

## How a bot "gets good" at it

1. **Every station is doable.** The garden trials driver (`FBGardenTrials`, built by the Hanging Garden session)
   presses real keys and pad buttons over a grid of timings. Run it on every Run station: each must succeed on
   keys **and** on pad, with a window wide enough for a person (at least 3 of the timings).
2. **Find the tricks.** The same grid shows which timings are fastest: jump early off the ditch, dash at the top
   of the jump, slide straight out of the dash. Write each trick into this file so a person can learn it too.
3. **Set the times.** A bot plays the whole Run 20 times, using the fastest timings. Par and gold come from those
   runs (above).
4. **People check it.** Phoenix, his brother and dad each do 5 runs. Ask: what did you not understand, which
   station was annoying, did you want to try again? Their words go in [REBOOT_LOG.md](REBOOT_LOG.md).

## Lessons from the garden bot (2026-12-16)

- Landings at least 3 to 4 m deep: a running jump flies about 8 m, so a small stone after it is near impossible.
- A dash gap must be over about 1050, or a jump right at the edge clears it without a dash.
- The two-dash rhythm (first dash about 0.25 s after the jump) is learnable: teach it at station 5 and the expert gap.
- Small round tops (75 cm) need short forward taps: keep them out of the Run.

## Build order

1. Gray box `L_TrainingYard` for the Run. Check every station walks or jumps with the walk checker before
   opening Unreal.
2. Course logic in C++: start and finish bells, clock, straw men that pop and count hits, +2 s per miss, instant
   restart, best time saved to the player's profile. A ghost of the best run comes later.
3. Bot runs (above). Fix any station a bot can't do on pad.
4. Menu: **TRAINING** in the main menu, above Play, for a first-time player. The old code-built course stays for
   the feel test only (`REBOOT_PLAN.md`).
5. The Range, then the Drills.
6. Dress it to the golden-town look.
