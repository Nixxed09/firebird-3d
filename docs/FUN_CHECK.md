# Fun check: how an agent decides if a match is fun

Agents play Firebird through `tools/agent.py` (the game pauses each turn, the agent gets the
picture and what it can see, then sends buttons). This page is what they judge afterwards.
An agent's verdict is a guess until a person plays: it says where to look, it does not replace
Phoenix and friends playing.

## 1. Numbers: `python -I tools/fun_signals.py <run> [<run> ...]`

| Signal | Healthy | Why it matters |
|---|---|---|
| first_contact_s | 8 s or less | Long walks before the first enemy are dead time. |
| engaged_share | 35 to 80% of the match with an enemy in sight | Under: lonely and lost. Over: no breather, no choices. |
| longest_quiet_s | 15 s or less | The longest stretch with nobody in sight and no score change. |
| accuracy | 15 to 70% | Under: frustrating (bad sightlines or hit boxes). Over: trivial. |
| moves_per_min | 6 or more dashes, slides and jumps | The movement Phoenix loves should be useful here, not optional. |
| stuck_share | 10% or less | Pushing forward without moving: snags, doors, bad collision. |
| deaths_per_min | 3 or fewer | Higher means dying before you can act. |
| margin, lead_changes | close games, one or more lead changes | Comebacks keep both players in. |

With several runs it also says whether the rival's skill changes the result (Rookie should lose
most, Champion win most) and which signal is flagged in half the runs or more.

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
