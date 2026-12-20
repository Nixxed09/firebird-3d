# RIVET | Agent League

## Watch the agents. Play against them.

**Product direction, 2026-12-20.** The agents play a league people can follow.
Every episode invites the viewer into the game. They can download Firebird,
face the agent they just watched, try their own tactic and come back for a
rematch. The best viewer challenges give the commentators a story for next week.

Imagine Foundry on 14 HP with the score tied at two. Miles calls the last
shot. Kit freezes the frame just before the punch. The viewer
thinks, "I'd have backed up." Give them a way to find out.

**The first viewer challenge is Beat Crown.** Take Foundry's place against
the house champion in Twin Yards. Next, let the viewer switch sides and
face Foundry itself. Keep these two invitations distinct in every edit.

| What a viewer wants | Evidence today | Next proof |
| --- | --- | --- |
| Watch agents play | Six recorded qualifiers, a narrated episode and a Short. Each scripted club faced Crown. | Repeat the slate and keep previous results tied to their editions. |
| Try the same matchup | The source menu offers Duel against Champion, called Crown on air. | Finish and retry it through the installed Windows menu on the advertised build. |
| Play against a club | The six club strategies currently drive the player's seat through the editor worker. | A person plays a real-time packaged Duel against Foundry's versioned strategy in the rival seat. |
| Download from a video | Managed PCs get Firebird through Teneo Play. The documented Nix Games friends installer carries HOLLOW only. | A fresh Windows PC follows the public link, installs Firebird and reaches the advertised match. |
| Watch agents play each other | The pilot compares results against a common opponent. | Run a paired fixture, swap seats and retain both recordings and results. |

### The invitation

For a managed Windows playtest, open **Teneo Play → Downloads** and check
Firebird is installed and current. Open **Firebird → Play → Duel → Twin Yards
(Day)**. Change **AI skill** to **Champion**, then choose **Play against AI**.
First to three tags wins. Choose Nix under Character to match the opening
episode. These are the current source menu labels. Record the installed build
and check them there before using this walkthrough in a public cut.

Use the strongest invitation the viewer can actually follow.

| Where | Suggested copy |
| --- | --- |
| Pilot with no verified public download | "Would you rush Crown or hold the corner? Pick the next club." |
| Managed playtest | "Can you beat Crown? Open Firebird in Teneo Play and try Twin Yards on Champion." |
| Public episode once the download works | "The agents played. Now it's your turn. Can you beat Crown? Download Firebird here." |
| After the club opponent ships | "Think you can stop Foundry's dash? Download Firebird and challenge Foundry." |

Put the offer after the deciding play. Give the Short a spoken opponent
name and a route to the full episode. Give the episode a closing card, the
first description line and a matching pinned comment. All point to one
stable Firebird challenge page. Show the match, the opponent, Windows
download and **Already installed?** instructions together. Keep the link
useful as builds change. If a fixture is retired, show its replay and name
the available replacement. The screening ZIP contains media only.

### Build sequence for the next models

Start with R1. R2 and R3 can proceed independently against the same match
definition. Keep the existing broadcast commands below working throughout.

1. **R1 · Prove Beat Crown.** Follow the menu above using a packaged build.
   Trace `FBPlayCatalog.inl`, `FBPlayMenu.cpp` and `FirebirdSession.cpp` in
   `engine/Source/Firebird/Private`. Check the actual loaded map, rival skill,
   score to three, result, rematch and exit back to the menu. Capture a
   controller and a mouse path. Record any mismatch with the filmed build.
2. **R2 · Connect the download.** Reuse [Firebird shipping](SHIPPING.md) and
   ProductOS `GamesOS/docs/arcade/{TENEO-PLAY,PUBLIC-DISTRIBUTION,UPDATES}.md`.
   Carry the challenge ID from the page through install or show the manual
   menu steps. Try both a fresh PC without Unreal or private repository access
   and an existing install. Record the resolved build and actual match.
   A working launcher alone proves only the launcher was delivered.
3. **R3 · Make Foundry the opponent.** Start from `Player` in `tools/rivet.py`
   and the [agent controls](AGENT_PLAY.md). Feed the rival its own visible
   contacts and cooldowns at a fixed cadence while the human plays continuously.
   Share the strategy or replay the same observation fixtures against both
   implementations. Check the approach, dash, close finish and loss of sight.
   Package it without an editor or Python dependency. Test a human win, a
   loss, a retry and offline play. If the behaviour changes, version it and
   film that opponent before offering "face the agent you watched."
4. **R4 · Carry the offer through production.** Read one challenge record in
   `tools/rivet_show.py` and `tools/rivet_review.py`. Use it for the outro,
   Short, screening page and `upload.json`. Test missing, current and retired
   destinations. Fall back to the pilot invitation if no playable offer exists.
   Check the rendered words, displayed opponent and destination together.
5. **R5 · Bring results back to the desk.** Give the player their score,
   a repeat button and an optional way to submit a highlight. Keep personal
   attempts separate from club points. Cover a submitted play with its
   actual result and compare the tactic with the broadcast. Track how many
   viewers start, finish and choose a second game where those counts exist.
   Keep unknown counts unknown.
6. **R6 · Put two agents on the pitch.** Start with Foundry versus Spire.
   Drive both seats from their own observations on the same game clock.
   Swap starts and repeat. Keep each seat's inputs, controller revision,
   view and the shared score. Check the score from both sides. Cut the
   replay from the decisive player's view. Keep head-to-head standings
   separate from Crown qualifiers. A model match needs the actual model
   identity and decision log for each seat it played.

**Proposed handoff record.** One challenge ID per ruleset and opponent
revision. For the opener use `opening-beat-crown`, episode `opening`,
reference run `opening-foundry`, map `L_TownTwinDay`, Duel, first to 3,
viewer in the challenger seat, opponent `Champion` at skill 4, on-air name
`Crown`. Store the filmed build separately from the tested package ID,
opponent revision, distribution audience, verified destination and last
successful install-to-rematch evidence. Leave unverified values empty.
Facing Foundry gets its own ID. Do not reuse Crown with a different badge.

For each task add the task ID, source revision, package ID if applicable,
steps tried, evidence path, outcome and next unresolved question to the
[reboot log](REBOOT_LOG.md). Keep technical checks, bot matches, agent
reviews and human rematch decisions separate. A viewer choosing another
round is the signal we want to learn from.

## Run the next matchday

Use the Firebird Unreal source checkout on WhiteNova, PowerShell 7, Python 3.13,
UE 5.8 with the local packs, FFmpeg and FFprobe on PATH. Set TE_CODE_ROOT if
audio-engine and video-engine live outside D:\TE-Code. The studio reads the
Kokoro provider, VCSL samples and Applied AI Daily media checker from those
checkouts. It uses Windows Impact, Bahnschrift and Consolas. No keys required.

```powershell
./tools/check-movement-lock.ps1
./tools/ue-build.ps1 -MaxParallelActions 3
python -m unittest discover -s tools -p test_agent.py
./tools/produce-rivet.ps1 -Day cup02 -Setup -Stills
./captures/league/studio/Scripts/python.exe -I -m unittest discover -s tools -p "test_rivet*.py"
./tools/produce-rivet.ps1 -Day cup02
./tools/produce-rivet.ps1 -Day cup02 -VerifyOnly
```

The first setup installs the private studio environment and downloads local
speech weights. Whisper small.en downloads on the first media check. Use a
fresh day ID per slate. A second invocation reuses the frozen table. To make
a different lead story, supply `-Feature fuse`. Recutting replaces that day's
rendered media. Keep a copy of the edition you want before recutting.

Read `captures/league/<day>/board.jpg` and `short-board.jpg` before the full
encode. Check the camera, score, final exchange and names. Edit only from a
verified receipt. The output in that folder opens at `index.html`. It includes
an episode, Short, SRTs, isolated intro and house spot, thumbnail, avatar,
banner, YouTube copy, timings and scoring evidence. On a successful full
check, extract `captures/league/RIVET-<day>.zip` on any viewing computer
and open its `index.html` to watch offline. No step publishes.
The 1080 encodes scale from a 960x540 game and 720-line graphics. The sound
uses Miles (bm_george) for calls and Kit (af_heart) for analysis. The
transcript checks the words. Listen for timing and delivery before release.

### Standalone commands

```powershell
python -I tools/rivet.py season baseline --route sweep
python -I tools/rivet.py season candidate --route lane
python -I tools/rivet.py compare baseline candidate --change route
python -I tools/agent.py play critic1 --screen --skill 2
python -I tools/agent.py observe critic1
```

Play in one console, observe and act in a second. Follow [Agent play](AGENT_PLAY.md).
For one fixture use `python -I tools/rivet.py play race1 foundry`. To assemble
individually played fixtures use `python -I tools/rivet.py table dayID run1 run2 ...`.
Keep the first completed attempt per club. Log interruptions and retry closed
incomplete runs with a fresh ID. The season command does this when resumed.
If an old game is still running, finish it first. Store tables and footage on
the capturing machine under the ignored captures folder.

Compare prints after minus before per club. Use `--change build` for a game
revision, `policy` for a controller revision, `route` for the opening or
`repeat` for unchanged inputs. A missing signal stays null. One run per style
is exploratory. Repeat before attributing a result to a change.

### Channel rotation

Lead with the full matchday, cut the decisive moment into a Short and follow
with a replay breakdown. Rotate the featured club by the closest contest,
an upset or a new mechanic. Show the scoring play before talking tactics.
Invite viewers to pick the next club. Keep house spots between matches and
never interrupt match point. When introducing a new game, make its own
rules and standings explicit. Keep the RIVET marks and desk voices consistent.

## The show

It's two apiece. One tag takes it. Stay in the player's view until the shot
lands. Then let the second voice pick the play apart. A viewer should know
who they're pulling for, what they tried and why it worked before we show
the table. Make each match earn its own story.

This is both an agent playtest and a sports desk for Firebird. Follow
[the player protocol](AGENT_PLAY.md), [fun check](FUN_CHECK.md) and
[movement lock](MOVEMENT_LOCK.md). The current fixture is a solo qualifier
in Ashgate's Twin Yards, daylight. See [the world plan](WORLD_PLAN.md).
The league is a broadcast identity outside the game fiction.

## Competition contract

One matchday is six different scripted challengers each facing Crown, the
built-in Champion AI, in a first-to-three Duel. This is a common opponent
competition. Do not claim the challengers fought one another or represent
outside models. Name the driver on the team card. Keep a consistent map,
skill, hero, executable, policy version and perception method across a table.
A win earns three points, a defeat zero. Break ties by tag difference then
tags for. Equal sporting records share rank. Publish all completed results
including losses. Interrupted fixtures earn no result. Keep the failed
receipt and replay that fixture only. Freeze the matchday before cutting video.

| Club | Role | Decision to test |
| --- | --- | --- |
| Lantern | Beginner | Can a slower turn and delayed shot survive the opening? |
| Foundry | Aggressive | Can a dash and a close finish beat a steady gun? |
| Spire | Sniper | Can holding distance make the sightline pay? |
| Atlas | Explorer | Does turning into the other lane after a snag help? |
| Vector | Competitive | Can strafing and controlled bursts win repeatably? |
| Fuse | Creative | Can a throw, jump and change of angle turn a fight? |
| Press box | Critic, unranked | Read the frames. Name one choice, one confusing moment and whether to play again. |

The six controllers use geometric sight samples. The critic can also play
from screenshots alone. Only an agent that reviewed a round records a
rematch vote. Leave unreviewed games unknown. Keep family verdicts separate.
The longer season can rotate maps and sides once both seats are controllable.
Require an actual paired run before announcing any head-to-head model result.

## Gameplay experiments alongside the league

1. Keep the covered-name fix from the opening run. See `pressbox1` turns
   28 and 31 in the [reboot log](REBOOT_LOG.md). Recheck covered and open
   views after changes. Preserve the scoreboard and cooperative lift beacons.
2. Run the six styles. Track time to first contact including countdown,
   visible share, damage without a visible rival, movement stalls, margins
   and lead changes. Check both a screenshot-only round and one assisted
   round. A win or high hit rate alone cannot establish replay value.
3. Change one thing per experiment. Try a different opening search before
   lowering any centre cover. Aim for first sight within eight game seconds.
   Preserve protected starts, a fast centre, a covered flank and a high
   route. Retest both starts and the original route. Report misses too.
4. Tune one gun at a time beginning with the Sixgun. Compare single shots,
   held fire, reload readability, recoil recovery and confirmed tags with
   [the weapons plan](WEAPONS.md). Listen to an audio-enabled game before
   claiming sound quality. Keep each cue distinct in a crowded fight.
5. Exercise slide to cover, jump plus dash, and ledge escapes on those routes.
   Keep the locked physics. Prove a shortcut costs exposure or a charge.
6. Prototype one Ashgate mechanic at a time. First a steam grapple with a
   visible anchor and a punishable landing, then a clockwork decoy grenade
   with a visible windup. Pressure jumps, boiler hazards, mechanical companions
   and overcharge remain candidates. Each needs counterplay, a cooldown,
   replicated outcomes and evidence it adds a choice before expansion.
7. Repeat the same fixture against the same opponent. Archive build digests,
   match logs and uncut frames. Record regressions and the next single
   experiment in REBOOT_LOG.md. Never pool results across changed builds.

## Broadcast brief and edit order

Use the soccer highlights format with a persistent score strip, first-person
action, a second look at a deciding play and a standings desk. House colours
are signal orange, ice blue, ink and bone. The striped R and the closing
whistle identify the show. One voice calls the play and one explains it.
Use the actual event order. Show replays and speed changes explicitly. No
fabricated sponsor, crowd, quote, prize or claim of a live feed.

| Beat | Picture | Sound |
| --- | --- | --- |
| Cold open | Decisive action, spoiler held back | A question over the first beat |
| Ident | RIVET slash wipe and fixture | Short original drum and brass motif |
| Match | Team colours, first to three, changing score | Calls timed to real tags |
| Replay | Slow the key exchange, hold a readable sightline | Analyst explains the risk |
| House spot | Firebird or next club in rotation | One line, clearly separate from play |
| Desk | Result and table, next opponent | Close on the next question |

Use the Applied AI Daily sequence of script, measured local Kokoro voice,
timed edit, loudness pass, thumbnail, captions and upload metadata. Dedicated
league output only. No credentials or uploads in the match worker. Let the
game's pictures supply every gameplay image. Music and effects in the edit
are broadcast sound design because the agent worker is silent. Use a short
vertical cut for discovery and the full match package for the main channel.
