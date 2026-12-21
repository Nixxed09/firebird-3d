# FIREBIRD

A first-person shooter in Unreal Engine 5.8 that Phoenix plays over the home network
with his brother and dad, co-op and versus. The Firebird fights through Ashgate and
cracks open the Overseers' Hollows to set the light inside free.

**Read first:** [docs/REBOOT_PLAN.md](docs/REBOOT_PLAN.md) (the plan, the rules, the next
step) and the newest entry in [docs/REBOOT_LOG.md](docs/REBOOT_LOG.md).

**[Build the next street](docs/LEVELS.md#build-the-next-street)** using
[shared props, routes and weapon finishes](docs/PRIMITIVES_REFERENCE.md#street-and-weapon-components).
Run `./tools/ue-street.ps1 list` in PowerShell 7. After a Sixgun change,
`./tools/ue-street.ps1 check -Uses sixgun` tests the registered encounters,
weapon drills and full roster with the current editor binary.

**[Odo's Quay](docs/LEVELS.md#odos-quay)** continues the road past Market
Gate. Run `Play-Odos-Quay.cmd` to try the freight bridge, or start with
`Play-Market-Gate.cmd` to reach it through the campaign.

**True-Earth World Claim:** [`WORLD_CLAIM.json`](WORLD_CLAIM.json) (*Ashgate — Harbor-Stone Quarter, Foundry & Rail Wards, Twin Yards, The Skylark; Realm Dome*, `street_10m` scale, `great_fires` era) — see [docs/WORLD_PLAN.md](docs/WORLD_PLAN.md), [`../WORLD_ATLAS.md`](../WORLD_ATLAS.md), [`../world_ledger_cli.py`](../world_ledger_cli.py), and `python ../check_world_drift.py`.

## RIVET Agent League

**Season 01** has five episodes and 30 duels. Open
`captures/league/seasons/s01/watch/index.html` on the production PC or extract
`RIVET-Season.zip` and open `index.html`. Extract the included game and run
**Beat the Champion.cmd** to face Vector in Twin Yards.

**Watch the agents. Play against them.** The show follows six clubs through
Firebird. In the Windows challenge edition, open **Beat Crown.cmd** or
**Face Foundry.cmd** after extracting the whole game. For all six clubs,
pick **Play → Duel → Twin Yards (Day) → RIVET Duel**. Change opponent with
left or right, then press Enter or A. [League runbook](docs/RIVET_LEAGUE.md).

## Agent playtests

Use the [agent controls and match review](docs/AGENT_PLAY.md) to play a local Unreal match
one decision at a time, or run the brawler and marksman against Rookie and Champion.

## Run it

Open **Teneo Play (formerly Family Arcade) → Firebird** on a managed Windows PC.
For multiplayer, use the same
home network and open **Play LAN**. Pick **Host Siege**, **Host Spark Rush**
or **Host Course**, type a game name (up to 16 characters), choose visibility
and select **Start Game**. On a controller, use left or right on the name row
to pick a suggested name.

- **Public** shows your game by name in **Play LAN** and **Playing now**.
- **Private** keeps it off both lists. Share the eight-character code in your
  pause menu. Friends use **Play LAN → Join by Code**. On a controller, use
  left or right to pick a character, A to add it and X to erase.

Keep the host in the game. A new private game gets a new code.
For a local development build, use `builds/windows/Start-Firebird.bat`.
The [roadmap](docs/REBOOT_PLAN.md) separates LAN play from planned internet
invites, team bots and campaign levels.

| Mode | How to play |
|---|---|
| Siege | Solo or co-op. Clear three waves, dodge the Forge Titan's embers, jump its red ring and free it when it turns gold. Use F or LB up close. Releasing a Hollow shares healing. |
| Spark Rush | A LAN race. Each Hollow you finish scores one point. First to ten wins. |
| Spark Rush vs AI | Offline race against one computer Firebird. Choose Rookie, Runner, Veteran or Champion. Both of you score by finishing Hollows. |
| Training Course | Solo or co-op. Learn the jumps, dash and slide, then take on the original arena. |

The two hall modes wait for a second player on LAN and start a new round
automatically after the result. Esc or Start opens the menu. Leaving as host
closes the room. For a slower PC try **Settings > Render Scale > 83%** or **67%**.

Step aside when a Hound commits to its lunge. If you see
a Bellkeeper protecting other Hollows, use the Ember Fist to break the ward.
See [the enemy guide](docs/REPLAY_DEPTH.md) and the build log for package status.

### Siege field guide

Ring the **Bell Blaster** with **Q / D-pad up** when a pack closes in. Its seven
tones spread out over 9.5 metres. Cover blocks them. If you have no sparks left,
land a bell hit on an intact Hollow to get three. When a shell cracks, let go of
the trigger and get close. **F / LB** frees the light, restores six sparks and
heals you for 20 HP and living teammates for 10 each, up to full health.

After each wave, including the last one before the Titan, everyone gets a pick.
Repeat a blessing to stack its effect or mix all three. If the nine seconds run
out, you get Quicksilver. Replay starts fresh.

| Key / D-pad | Blessing | Benefit for each pick |
|---|---|---|
| 1 / left | Quicksilver | Reload 0.2 seconds faster |
| 2 / down | Echo | Ring the bell 1.5 seconds sooner |
| 3 / right | Dawnheart | Your rescues heal you for 10 extra HP and each ally for 5 extra HP |

### Giant bosses

At half health the Forge Titan throws five embers instead of three. Dodge
past the edge of the fan. The Iron Colossus slams twice. Watch for the second
windup and jump again as the next ring reaches you. The Belfry Giant calls
reinforcements and sends a slower bouncing charge between its two flasks.
Keep moving after the flasks land. When a boss turns gold, close in and
use **F / LB** to free it.

### Weapons

You always have the sixgun. Five more guns stand around the hall and change every wave.
Walk over one to take it, or press **E / X** to swap. Switch with **1 2 3**, the wheel or **Y**.
**R / X** reloads. While a blessing is offered, 1 2 3 pick the blessing first. How they work
and what comes next: [the weapon guide](docs/WEAPONS.md).

### From source

[RIVET Agent League](docs/RIVET_LEAGUE.md) runs six recorded AI qualifiers
and turns the scores into a narrated Firebird match show and a vertical Short.
For an interactive first-person game see [Agent play](docs/AGENT_PLAY.md).

The hall depends on locally installed packs listed in [ASSETS.md](docs/ASSETS.md).
After changing C++ or switching revisions, rebuild before opening `Play-Firebird.cmd`.

**Fast local build** (Windows, Unreal 5.8, PowerShell 7). Close the editor and run
`.\Build-Firebird.cmd` from this folder. It compiles changed code, starts the menu
without graphics, then plays Bellfounders' Row. Look for `FB_CHECK row PASS`
and the path to `summary.json`. The five checks cover street entry, a locked throw,
damage, an interruption and the release. Play it yourself with `.\Play-Firebird.cmd row`.
Each compile keeps its own log under `captures/builds`. On failure look for the
first compiler error at the end of the output. `-Status` locates the latest log.

| Add to `.\Build-Firebird.cmd` | When to use it |
|---|---|
| `-Status` | See who has Unreal, the build time and the latest Row run folders. |
| `-CheckOnly` | Test the existing build between matches. Uncompiled edits won't be included. |
| `-Render` | Save 960×540 screenshots for the selected scenario. Combine with `-CheckOnly` to skip compilation. On WhiteNova, `-SoftwareAdapter 1` selects software rendering and implies `-Render`. |
| `-Check impacts -Video` | Compile, record the coat and Clockhound taking damage, and verify the 30 fps MP4. Use `-Check gun -Video` for the Sixgun. Requires Python 3, ffmpeg and ffprobe on PATH. |
| `-RebuildRow` | After changing the town generator, regenerate and save `L_TownRow` before the test. Ordinary builds reuse the saved map. |
| `-Check kinds` | Exercise another headless scenario. |
| `-WaitSeconds 0` | Return immediately if busy. The default queue limit is 90 minutes. |

The command manages its own Unreal lock. Call it directly so a waiting build
leaves the slot open for active playtests. Use `-Help` for options. For a quick
check of the queue itself run `pwsh -NoProfile -File tools/test-ue-queue.ps1`.

**Check a separate playable copy.** For example, from this checkout on WhiteNova,
`.\Build-Firebird.cmd -CheckOnly -ProjectRoot captures/FirstTorches -Check market -Map /Game/Firebird/Maps/L_TownDawn`
plays the saved First Torches build headlessly. Read the named checks in the
printed `summary.json` to see what happened. Use the matching checkout to record video.

**Review a hit.** Open the MP4 in the printed `FB_CAPTURE` folder. Named stills
stay beside the movie. Each occupies its original tick, including the instant of
contact. If encoding fails, run `python tools/encode_capture.py "<capture folder>"`
after fixing the error. This reuses the PNGs without playing the encounter again.
To keep every PNG even on success use `.\tools\ue-capture.ps1 -Scenario impacts -Video -KeepFrames`.

**Add a scenario.** Register its name in the `Scenario` list in `tools/ue-capture.ps1`.
In `UFirebirdAutomation::Tick`, dispatch it before the unknown-scenario check.
Use `Proof` for gameplay assertions, `Shot` for one uniquely named still per
tick and `Finish` to write the summary. The common recorder handles frame numbers
and level travel. Run `python -m pytest -q tools/test_encode_capture.py` to test
the encoding path without launching Unreal.

| Do | Command |
|---|---|
| Build (close the editor first) | `.\tools\ue-build.ps1` |
| Play | `.\tools\ue-play.ps1` (`-Map /Game/Firebird/Maps/<map>` for a hand-built map) |
| Open the editor | `.\tools\ue-edit.ps1` |
| Scripted checks | `.\tools\ue-capture.ps1 -Scenario feel`, `.\tools\ue-controller-test.ps1` |
| LAN menu and match tests | `.\tools\ue-hall-test.ps1 -Packaged` and again with `-Rush` |
| Package for other PCs | `.\tools\ue-package.ps1` (output in `builds/windows`) |

Code is in `engine/Source/Firebird`. Story, names, colours and kid-safety rules:
[STYLE_GUIDE.md](STYLE_GUIDE.md), [docs/STORY_BIBLE.md](docs/STORY_BIBLE.md).

## Grades from Nix

Nix grades pictures of the game in the GamesOS rating studio (`Rate A Game.cmd` in
`D:\TE-Code\ProductOS\GamesOS`, game "firebird-coop"). Before art, level or UI work,
read them: `node GamesOS/tools/studio/summary.mjs GamesOS/projects/firebird-coop`
(run from `D:\TE-Code\ProductOS`). New pictures go in that folder's `studio/cards/`.

## One folder

This is the only Firebird folder. The browser versions (the retro original and the
WebGL v2) are finished and archived in [archive/browser](archive/browser/README.md);
they still open in a browser. Do not build new features there.
