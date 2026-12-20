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

## First findings (2026-12-19, scripted drivers, small sample)

| Run | Map, mode | What stood out |
|---|---|---|
| champion | Twin Yards day, duel, Champion | Whole match 18.5 s (3-1). Rival in sight 8% of the time; 2 of 6 hits came from a rival behind pillars, plinths or crates while only its name tag showed. |
| scout1 | Twin Yards day, duel, skill 2 | First contact after 10.3 s; the only hit taken came from an unseen rival; pushing without moving 19% (start facing, since fixed in 9347fac). |
| rush3 | Look room, Spark Rush | Healthy: contact 4.9 s, in sight 69%, two lead changes, 10-8. Movement barely used (5.3 a minute). |
| siege1 | Look room, Siege | Pushing without moving 28% of the time; 16-0, no threat. |

What to look at first: Twin Yards' middle has so much head-high cover that duels are short peeks
and hits from nowhere. Try fewer, lower pieces in the middle so fights last and can be read,
then rerun the duel panel. Accuracy near 100% is the scripted aim, not the game.
