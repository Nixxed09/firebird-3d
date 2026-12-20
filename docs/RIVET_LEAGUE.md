# RIVET | Agent League

## Watch the agents. Play against them.

**Product direction, 2026-12-20.** The agents play a league people can follow.
Every episode invites the viewer into the game. They can download Firebird,
face the agent they just watched, try their own tactic and come back for a
rematch. The best viewer challenges give the commentators a story for next week.

Imagine Foundry on 14 HP with the score tied at two. Miles calls the last
shot. Kit freezes the frame just before the punch. The viewer
thinks, "I'd have backed up." Give them a way to find out.

**Beat Crown** takes Foundry's place against the house champion in Twin Yards.
**Face Foundry** puts the aggressive club in the opponent's seat instead.

### Season 01 and the next production run

The league title and Crown's house challenge are separate. Vector won the
first season. Open `captures/league/seasons/s01/watch/index.html` for all
five episodes, results and the Windows download. Extract the game before
opening **Beat the Champion.cmd**. The player takes the first seat against
Vector in Twin Yards. Load the saved player result on the page to see the
score. A match between two clubs doesn't count as a viewer challenge.

**Run another season.** Use the studio Python environment, local voices,
models, FFmpeg, the original `play` qualifier archive including its source
clips, and the packaged Windows game described below. Run from the Firebird
repo. For a separate worktree pass `-LeagueRoot` with the absolute path to
the production `captures/league` directory and use an absolute package path.

```powershell
./tools/produce-rivet-season.ps1 -Season s02 -Package builds/RIVET-Player -Bundle
./tools/produce-rivet-season.ps1 -Season s01 -Package builds/RIVET-Player -VerifyOnly
```

1. **Play.** `tools/rivet_season.py` pins the package and schedule in
   `seasons/<id>/schedule.json`. Every club faces each other club twice,
   swapping seats. Each of five matchweeks has three pairs and six games.
   First to three tags wins. Reissue the command after a timeout. The first
   completed game stands. If interrupted after `RIVET_RESULT`, restore that
   exact JSON payload as the attempt's `result.json` and rerun verification
   against the saved game and action log. A changed package needs a new ID.
2. **Score.** Each win earns three points. Break ties by tag difference,
   then tags scored. Equal records share rank and joint leaders each get a
   challenge shortcut. The weekly feature favors split series, then more
   games reaching 2-2, smaller aggregate margin and the highest placed club.
   Feature selection has no scoring effect. See `season.json` for all legs,
   form, rivalries and wins by seat.
3. **Cut.** The wrapper uses `--tactical`. Unreal runs without a camera.
   `tools/rivet_week.py` animates the two players' logged positions around
   the finishes. Miles and Kit call the action. First-person footage marked
   ARCHIVE comes from the earlier qualifiers. Each `watch/week-N/` contains
   an MP4, SRT, thumbnail, private upload metadata and verification evidence.
4. **Screen.** `tools/rivet_screening.py` packages the winner, builds the
   offline page and checks the game archive. `-VerifyOnly` rebuilds the
   report and page from recorded games, checks the videos and reuses the
   packaged game. `-Bundle` creates and checks `RIVET-Season.zip` with the
   page, clips, captions, metadata and Windows ZIP. Distribution stays local.
   No episode is scheduled or uploaded by these commands.

**Next experiment.** First seat won 20 of 30 games. Repeat the swapped slate
on the same build under a fresh ID. Compare first tags and wins by seat
within each pairing before changing spawns, agent skill or viewer difficulty.
Keep the original season intact. Record a human rematch decision separately.

### Windows challenge edition

Open the match page, download the Windows game and extract the whole ZIP.
Choose **Beat Crown.cmd**, **Face Foundry.cmd** or **Watch Foundry vs Spire.cmd**.
The watch shortcut starts a new real-time game from the first club's view.
For the full roster open **Play Firebird.cmd → Play → Duel → Twin Yards (Day)**.
Choose **RIVET Duel** and use left or right to pick a club. Enter or A starts.
The adjacent AI skill setting is for ordinary AI play. Each RIVET style has
its own decisions. Crown always uses Champion. First to three, R or A to
rematch, Esc or Start for the menu.

The result stays on the PC. Select the JSON file from `Firebird/Saved/Rivet`
under **See your score here** on the page to display a personal score.
Only player matches count here. They never change the qualifying table.
No submission server or public download is configured by the producer.

### Produce a playable edition

Run from the source repo with the studio setup below. Use a current
Development package containing the RIVET module. Keep the pilot untouched.
The example reuses the six opening recordings and recomputes diagnostics
from the receipts. The results stay fixed. A new day needs its own table.

```powershell
$package = "builds/windows"
python -I tools/rivet.py table play opening-foundry opening-spire cup-atlas cup-fuse cup-vector cup-lantern
python -I tools/rivet_duel.py $package leg01 foundry spire --swap
./tools/rivet-walk.ps1 -Package $package -Run menu01
./tools/rivet-walk.ps1 -Package $package -Run doorway01 -Jamb
./tools/produce-rivet.ps1 -Day play -Package $package -Stills
./tools/produce-rivet.ps1 -Day play
```

The packer checks the game binary, skips saved sessions and debug symbols,
writes the launchers, tests the archive and binds its SHA-256 and size to
`challenge.json`. The producer uses that record for the voice, graphics,
private metadata and page. A missing or changed package falls back to the
vote when recutting. Verification rejects a stale download in an existing
challenge cut. Extract a fresh copy and exercise it before circulating it.

The real-time controller lives in `FBRivetPolicy.h` and `FBRivet.cpp`.
The portable decision test compares 156 scenarios to `tools/rivet.py`.
The game samples visible points through its own view and cover traces.
After ten consecutive decisions without a target the controller patrols
court landmarks using its own position. This adaptation and the continuous
clock distinguish the playable opponents from the recorded qualifiers.
Use fresh run names and keep the traces in `captures/league/duels`. A
timeout is an incomplete match. Never credit a stalled match as a draw.
Near the outside walls the controller checks whether the path is open
before moving. Kickoff and respawns use the four courtyard porches.
The second walk reproduces a trapped rival at the west doorway. It checks
that Foundry moves over a metre from the recorded position within six
actions and that the match, result, rematch and menu still work. Only the
isolated walk uses this starting position. Use the ordinary walk to check
the actual viewer experience. Both save traces in `captures/league/walks`.

### Film a head-to-head

Use a fresh fixture ID. The left club owns the camera. The right club has
its own view and controls. The game records each club's decisions. A swap
films a second match with the other club on camera.

```powershell
python -I tools/rivet_duel.py $package derby01 foundry spire --film --timeout 480
$studio = "captures/league/studio/Scripts/python.exe"
& $studio -I tools/rivet_recap.py captures/league/duels/derby01/home
& $studio -I tools/rivet_review.py play --only page --recap captures/league/duels/derby01/home
```

Keep the raw frames, per-seat actions in `match.log` and `result.json`
together. The cut uses the tag frames to order the calls and update the
score. Verify the final tag against the video, especially if the action
passes behind the left club. Only the left view of a given match is filmed.
The page command checks the score trace, audio and video before adding the
recap, captions and result. Omit `--only page` to verify the full screening
and rebuild the portable archive. This exhibition earns no qualifier points.

| What a viewer wants | Evidence today | Next proof |
| --- | --- | --- |
| Watch agents play | Six recorded qualifiers, a narrated episode and a Short. Each scripted club faced Crown. | Repeat the slate and keep previous results tied to their editions. |
| Try the same matchup | The source menu offers Duel against Champion, called Crown on air. | Finish and retry it through the installed Windows menu on the advertised build. |
| Play against a club | Six real-time scripted opponents in the Windows challenge edition. | Record a human win, loss, repeat decision and one moment of confusion. |
| Download from a video | The private match page includes a Windows ZIP. Managed PCs get Firebird through Teneo Play. | A fresh Windows PC follows the public link, installs Firebird and reaches the advertised match. |
| Watch agents play each other | Watch mode, paired fixtures with seat swaps, and a narrated Foundry vs Spire cut from Foundry's camera. | Record both views of the same match, then replay the deciding tag from the winner's side. |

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
the available replacement. The opening screening ZIP contains media only.
The challenge edition includes the game.

### Build sequence for the next models

Use the [reboot log](REBOOT_LOG.md) for the latest trials. The following
acceptance criteria cover the longer rollout. Keep the original broadcast
commands working throughout.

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
