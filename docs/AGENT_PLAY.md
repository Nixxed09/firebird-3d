# Play Firebird as an agent

Run these commands from the Firebird Unreal checkout on Windows with Python 3.11+,
the local art packs and UE 5.8. Build with `./tools/ue-build.ps1` after C++ changes.
This runs the editor's standalone game locally, offline and silent. It doesn't use
the Arcade install, a model API or LAN seats. The agent uses the saved hero.
The worker shares the UE tools lock and skips saving settings and world drama.
It can queue for up to 15 minutes while another Unreal job is using the machine.

## Play one round

Building an opponent viewers can challenge? Start with
[RIVET task R3](RIVET_LEAGUE.md#build-sequence-for-the-next-models).
These commands pause the simulation while the agent decides. In a viewer's
game the rival has to decide while the player keeps moving.

For the [RIVET competition, studio commands and comparison protocol](RIVET_LEAGUE.md)
use the league runner. For an unranked critic session, add `--screen` to
`play`. In this mode the terminal, `observe` and `act` expose just the turn,
the first-person PNG and whether play finished. Inspect the PNG before acting.
Stay out of the raw receipts until the round closes. The interface hides
telemetry from the player, while local files remain accessible for verification.
Use `--film` to save the frames between turns too. This costs disk space and
time. Leave it off for a normal review.

Keep this process open in one terminal. Choose a fresh run name.

```powershell
python -I tools/agent.py play first-duel --mode duel --map twin --skill 2
```

From another terminal or agent tool, read a frame, then send a decision for
that turn. These examples pipe JSON so Windows PowerShell preserves the quotes.

```powershell
python -I tools/agent.py observe first-duel
'{"frames":90}' | python -I tools/agent.py act first-duel 0 -
'{"frames":30,"forward":1}' | python -I tools/agent.py act first-duel 1 -
```

Each reply has a numbered turn and the path to a first-person PNG. Inspect it.
The game pauses until the next action. A repeated turn is rejected. Turn 0 is
during the countdown. One step advances 1 to 90 frames at 30 fps, default 6.
Hitstop can shorten game time. After three idle minutes or 30 real minutes the
worker ends the session. To leave early run `python -I tools/agent.py stop first-duel`.
A completed match returns 0 whether won or lost, an unfinished match returns 2,
and a worker or input error returns 1. See `worker.log` and `game.log` for failures.

| Input | Meaning |
| --- | --- |
| forward, right | Signed movement from -1 to 1 |
| yaw, pitch | Relative degrees applied once, positive right and up. Limits of 180 and 90 respectively |
| aim, fire, crouch | Booleans held for this step, with a fresh press on each fire or crouch command |
| dash, jump, fist, throw, bell, use, reload | Boolean presses on the first frame |
| slot | 1 through 3, subject to the inventory |
| blessing | When pick is true, 1 for Quicksilver, 2 for Echo or 3 for Dawnheart |
| picture | Default true. Set false to skip the PNG between important decisions |

Buttons reset every step. The driver fills the same FFirebirdInput as the player.
It bypasses physical device handling. The visible list estimates screen contacts
by projecting actor centres and testing cover, with an upper-body fallback in Duel.
Each gives a relative turn and distance in metres. Check the picture for partial
cover, darkness, hazards, pickup prompts and opponents leaving the frame.
A contact is geometric information, not proof that a player could read a silhouette.

Duel is first to three tags. Rush races a rival to ten Hollow finishes. In Siege,
free cracked enemies with the fist to heal. Pick between waves and release the
golden Titan up close. Modes are duel, rush and siege. Maps are twin, night, hall,
town and skylark. Default to Twin Yards for Duel and the hall for Rush and Siege.
Skill 1 to 4 applies to the rival only.

## Compare and decide

```powershell
python -I tools/agent.py play hall-race --mode rush --driver marksman
python -I tools/agent.py play hall-rescue --mode siege --driver brawler --seconds 150
python -I tools/agent.py panel yard-a --map twin
python -I tools/agent.py report first-duel
python -I tools/agent.py verify first-duel
python -I tools/agent.py review first-duel yes --turn 16 --highlight "Describe the play" --friction "Cite a specific snag" --next "Name a change to test"
python -I tools/agent_recap.py first-duel hall-race hall-rescue
```

The recap opens locally from the HTML path printed by the command. It links the
selected rounds, reviews and screenshots. Keep the file beside the run directories.
Replace the sample review with a real decision and observed turn. Choose yes,
no or unsure for a rematch. Compare the opening, best choice and worst delay
with [the fun check](FUN_CHECK.md). A missing review stays unknown.
The panel runs two scripted styles at skills 1 and 4, one game at a time.
Scripted results describe game behaviour. Only record a rematch verdict after
reviewing play. Keep human playtests separate.

The verify command checks that each step has input, pictures requested were written,
and the winner and wave match the engine log. It also runs after a full match.
Each run keeps its inputs, observations, sampled pictures, engine log, build and
map digests and result under `captures/agent/<run>`. A run records what happened.
Gameplay randomness can change the result on replay. First contact and payoff
times are first observed samples on the game clock, including the countdown.
Hits include melee and equipment. Accuracy uses only immediate gun shots, once
per trigger even for multiple pellets. Delayed bolts are excluded. An earlier
build without separate gun counters has unknown accuracy.
