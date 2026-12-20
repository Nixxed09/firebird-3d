# Fun check: how an agent decides if a match is fun

Agents play Firebird through [the agent controls](AGENT_PLAY.md) (the game pauses each turn, the agent gets the
picture and what it can see, then sends buttons). This page is what they judge afterwards.
An agent's verdict is a guess until a person plays: it says where to look, it does not replace
Phoenix and friends playing.

## 1. Numbers: `python -I tools/fun_signals.py <run> [<run> ...]`

| Signal | Healthy | Why it matters |
|---|---|---|
| first_contact_s | 8 s or less | Long walks before the first enemy are dead time. |
| engaged_share | 35 to 80% of the match with an enemy in sight | Under: lonely and lost. Over: no breather, no choices. |
| longest_quiet_s | 15 s or less | The longest stretch with nobody in sight and no score change. |
| accuracy | 15 to 70% | Immediate gun shots with any confirmed hit, including ricochets. Direct aim from contact angles can also push this high. |
| moves_per_min | 6 or more dashes, slides and jumps | The movement Phoenix loves should be useful here, not optional. |
| stuck_share | 10% or less | Pushing forward without moving: snags, doors, bad collision. |
| deaths_per_min | 3 or fewer | Higher means dying before you can act. |
| hurt_unseen_share | half or less of the hits you take | Hit with no enemy in sight before or after: shot from nowhere. |
| margin, lead_changes | close games, one or more lead changes | Comebacks keep both players in. |

With several completed runs on the same map and mode it compares observed win rates by skill
and shows which signals are flagged in half the runs or more. Time in sight and time stuck
are estimates from the ends of input steps. Long steps can miss a brief encounter.
Run `python -I tools/agent.py panel yard-a --map twin` for the four scripted matches.

## 2. A panel, not one run

One match proves little. Run at least:

- the `brawler` and `marksman` scripted drivers at skills 1 and 4, and
- one model-driven run (`--driver interactive`, the agent picks every move from the picture).

## 3. The picture review (the model agent)

Look at the frames the run saved, then answer with `tools/agent.py review`:

- **Readable:** in the first frame with an enemy, can you tell where it is, and where to go?
- **Choice:** were there at least two ways into the fight (height, side lane, cellar)?
- **Highlight:** the best moment, cited by turn number.
- **Friction:** the worst moment, cited by turn number.
- **Rematch:** yes, no or unsure. A "no" needs the friction that caused it.
- **Look:** does it still match `docs/evidence/look-target/golden-day.jpg`?

## 4. What happens with it

A flag in most runs becomes one fix, named with the map, the signal and the run folder.
After the fix, rerun the same panel and compare. Before a map is called fun, a person plays it.

## First findings (2026-12-19, small sample)

An agent played champion and scout1 interactively with contact angles and
screenshots. The scripted marksman played rush3 and the brawler played siege1.

| Run | Map, mode | What stood out |
|---|---|---|
| champion | Twin Yards day, duel, Champion | Whole match 18.5 s (3-1). A rival contact registered 8% of the time. Two of six damage steps had no contact at either end. At turn 27 the rival label showed through a barricade. |
| scout1 | Twin Yards day, duel, skill 2 | First contact after 10.3 s; the only hit taken came from an unseen rival; pushing without moving 19% (start facing, since fixed in 9347fac). |
| rush3 | Look room, Spark Rush | Healthy: contact 4.9 s, in sight 69%, two lead changes, 10-8. Movement barely used (5.3 a minute). |
| siege1 | Look room, Siege | Pushing without moving 28% of the time. Cleared three waves with 12 releases and one death. |

What to look at first: Twin Yards' middle has so much head-high cover that duels are short peeks
and hits from nowhere. Try fewer, lower pieces in the middle so fights last and can be read,
then rerun the duel panel. Accuracy near 100% is the scripted aim, not the game.

## Twin Yards day, scripted duels

2026-12-19 on WhiteNova. The four completed games share the same DLL and map
digests. First sighting includes the countdown. The fraction in sight estimates
how long a contact registered at the start of each step.

| Run | Result | First sighting | In sight | Immediate shots that hit |
|---|---|---:|---:|---:|
| yardsE-brawler-1 | 3-2 | 25.1 s | 4% | 15/15 |
| yardsF-brawler-4 | 3-2 | 25.4 s | 3% | 13/13 |
| yardsF-marksman-1 | 3-1 | 19.7 s | 5% | 15/15 |
| yardsF-marksman-4 | 3-2 | 23.3 s | 5% | 10/12 |

Each game had a lead change. In 30 of 33 steps with health loss, neither
end of the step registered a rival. Quick peeks can fall between samples.
Both scripts sweep in the same direction while searching and use precise
angles when firing. Try a different search route on the same map before
changing the cover or difficulty. No scripted run supplied a rematch vote.

## A model-played duel (Claude, 2026-12-20)

`claude-duel-1`: Claude played Twin Yards day, skill 2, from the screenshots
alone, 35 turns. Won 3-0 in 22 s with no deaths. The rematch vote is **yes**.

- Best moment (turn 18): turning back to find Bramble 4 m away between the
  market stalls. Once in view the rival is lit, named and easy to read, and
  the sixgun hits land hard.
- Friction: hit three times in 0.4 s from behind at the start (turns 4-6).
  The thin red damage arc took two wrong turns to follow. At 4 m the skill-2
  rival stood still and didn't fire for 1.3 s (turns 18-22). A head-high crate
  stopped me and jump didn't clear it (turn 28).
- Try next: a bigger, clearer damage-direction arrow, and a rival that fights
  back up close. Keep the Twin Yards cover for now.

**A measuring fault, fixed.** At turn 34 the rival's head and shoulders were
plainly on screen over a basin, but `visible` was empty. The sight test cast
rays only at the body's centre and chest. It now also tries the head (+70 cm,
`FBAgent.cpp`), so "hurt from unseen" counted too high on earlier builds.
Compare it only within one build digest. One scripted check on the new build
(`headprobe-marksman-2`, 3-0) had 1 hurt and none unseen. That same bot
searched for 46 s without seeing the rival, so finding the rival is still the
slow part for scripted play.

## Crates lowered to jump height (2026-12-20)

One market crate type in Twin Yards was 175 cm tall, so a jump (which lifts
the feet about 130 cm) couldn't clear it. `build_twin_yards.py` now caps the
market crates and barrels at 100 cm. Six crates were cut down; the barrels
were already low enough. Panel `crates100-*` on the new map:

| Run | Result | First sighting | Longest quiet | Stuck |
|---|---|---:|---:|---:|
| crates100-brawler-1 | 3-0 | 20.5 s | 34.8 s | 11% |
| crates100-brawler-4 | 0-3 | 23.1 s | 8.8 s | 12% |
| crates100-marksman-1 | 3-0 | 17.5 s | 16.9 s | 10% |
| crates100-marksman-4 | 3-1 | 16.7 s | 32.7 s | 11% |

Against the yardsE/F panel (stuck 11-14%, first sighting 19.7-25.4 s), these
are small changes inside the noise. A teammate's rival change also rebuilt the
game halfway through the panel, so the brawler and marksman runs are on
different game builds. Lower crates fix a real snag for players, but they
weren't what made the scripted bots slow. Finding the rival still takes 17 to
23 s, against a target of 8. Even with the head ray, most hits come between two
samples where neither shows the rival. Next: shorter routes from spawn to the
middle, then rerun on one build.

## Twin Yards: players could jump out; respawn spots nearer the middle (2026-12-20)

**Escape, fixed.** The north and south doorways had a 125 cm parapet with open
gaps above it, and a jump clears about 130 cm. In 3 of 8 matches (`ab-*`) the
player bot hopped out onto the sand, and the duel stalled at the 2-minute cap
with the players apart for 97-113 s. An invisible wall now fills the doorway
above the parapet, so it looks the same. In the rerun (`ab2-*`), all 8 matches
finished.

**Dark house, lit.** The first fight in the enemy AI session's screen-played
duel was on a house ground floor where the rival showed only as a name tag.
Each house now has a soft, warm, shadowless fill light at every hour.

**Respawn spots.** Four `FBBack` spots at (±720, ±640) let `FBRespawn` bring a
player back nearer the middle. `FB_TWIN_NO_PORCHES=1` builds without them.

| Panel | Lengths | Longest quiet | Back in sight after a tag (median) | Quick retags |
|---|---|---|---|---:|
| ab2-without | 20-101 s | 6.6, 10.2, 24.3, 56.4 s | 6.6-14.1 s | 0 |
| ab2-with | 21-60 s | 6.6, 16.5, 9.0, 15.3 s | 6.6-15.4 s | 0 |

With the spots, the longest quiet stretch fell from up to 56 s to at most 16.5 s,
and no respawn landed on top of the rival. The time to find each other again
after a tag barely changed. Two other sessions rebuilt the game during the
"with" panel, so it spans three game builds. This is a lean, not proof. The
spots stay.

**Panels now keep one build.** `agent.py panel` writes
`captures/agent/.build-hold` while its four matches run, and `ue-build.ps1`
waits (up to 60 minutes) while that names a live process. Before this, the UE
lock was free between matches and rebuilds slipped in. Three panels today were
split that way.

## Research-based targets and design experiments (2026-12-20)

The bands above were first guesses. They now come from what other shooters learned, in
[SHOOTER_RESEARCH.md](SHOOTER_RESEARCH.md). For a design choice, such as how far respawns
sit from the middle, run an experiment instead of a single panel:
`python -I tools/experiment.py run tools/experiments/twin-pace.json`. The report goes to
`docs/experiments/`, and the family check at its end is filled in by hand. `twin-porches`
re-reads today's before/after: over three game builds, the respawn-spot "lean" had p≈0.57,
so on its own it proved nothing.
