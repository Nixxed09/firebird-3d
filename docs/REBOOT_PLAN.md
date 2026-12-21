# FIREBIRD reboot plan

Start the next map section with [the playable streets](LEVELS.md#build-the-next-street)
and [the component table](PRIMITIVES_REFERENCE.md#street-and-weapon-components).
For a connected route, follow [Market Gate to Odo's Quay](LEVELS.md#odos-quay).
The [reboot log](REBOOT_LOG.md) separates engine checks from player verdicts.

**Owner** Phoenix. **Direction updated December 14, 2026.** The family asked for GitHub delivery
through Family Arcade, then asked to document and build the expanded game. The sequence below
supersedes the November step order and its look and distribution holds for this work.
See [the latest build and test results](REBOOT_LOG.md) before deciding what is playable.

## Family roadmap

Use the [Firebird family roadmap](https://github.com/Traviseric/ProductOS/blob/master/GamesOS/projects/firebird-coop/FAMILY_ROADMAP.md) for the work below. It owns the future round catalog, UI behavior, dependencies, examples and evidence for each assignment. The Play Together spec below owns the existing review rules. Check the package and actual game before marking any future task playable.

| Family milestone | Tasks | What a child can do |
| --- | --- | --- |
| Verify the five integrated modes | PT-01 to PT-06 | Play a full match on two household PCs and ask to play again |
| Find family | F01 to F04 | See real moving gameplay, choose a recognizable hero and join the intended room |
| Stay together | F05 to F10 | Vote, change maps together, rotate roles and replace a bot between rounds |
| Playlists | F11 to F13 and G01 to G13 | Keep Quick Three. Playtest all 16 rounds, the Cup, custom sets and Grand Tour |
| Face the giants | F14 to F16 | Learn each phase, open a route through cover and finish the rescue together |
| Return tomorrow | F17 to F22 | Keep outfits, heroes, co-op abilities and family trophies. Find a secret or try an optional daily challenge |

From ProductOS run `python GamesOS/projects/firebird-coop/tools/family_tasks.py PT-03` for the paired playtest brief. Claim one ID. Check dependencies and shared paths, prove the happy path and failure recovery, then log both source tips and hand back the files. The family track can advance alongside the [world nodes](MASTER_NODE_ROADMAP.md) and RIVET. Keep party scores separate from campaign state and agent league records.

## Play Together · December 20 integration

Read the [current family roadmap](https://github.com/Traviseric/ProductOS/blob/master/GamesOS/projects/firebird-coop/FAMILY_ROADMAP.md#integrated-work) and [launch spec](https://github.com/Traviseric/ProductOS/blob/master/GamesOS/projects/firebird-coop/PLAY_TOGETHER_SPEC.md) before taking a family game, menu, boss or networking task. Review the latest reboot log, Arcade pin and both repo tips. Read the actual installed BUILD-INFO on each PC before pairing.

**PT-01 source integrated.** Start at `e19a232` or newer to include the complete body work. Earlier intermediate commits compile only with additional local files. Firebird `e885135` brought the five games onto this branch with Bellfounders' Row and the new duel presets. `ad7e8e6` revised party inputs and scoring. `eab2974` adds solo Flags practice and the Forge counter. Keep the GamesOS adapter in sync with the generated menu. The historical five-game build `4847fd3` is a comparison point. For current work use this branch, `FBParty.h/.cpp`, `FBTogether.h/.cpp`, `FBPlayMenu.cpp` and `FirebirdAutomationFriends.cpp`. The 13 new rounds use marks in Twin Yards or button challenges. Their full arena designs remain on the roadmap.

**In parallel** PT-02 can prepare real gameplay pictures and first moves, PT-03 can run paired PC checks and PT-04 can observe fairness and boss difficulty. Give shared HUD, automation and generated files one writer at a time. PT-05 takes result and role feedback after integration. PT-06 verifies the package through the managed Arcade. The family goal is an unprompted choice, a successful join, a result everyone can explain and a request to play again.

## The game we want to come back to

Dad opens Firebird and hosts Siege. A second player presses his room in Playing now.
One rings the Bell Blaster to crack a pack. The other frees the light and heals
both players. Between waves the first takes Echo to ring sooner and the second
takes Dawnheart for bigger heals. When the Titan marks one of them, the other
calls out the jump. Either can free it.
The hall fills with light and someone asks for another round. That last request is
the measure of success. Ask each player what got confusing after the match, without
first telling them how they were meant to play.

The reference is the original game's punchy feedback and readable silhouettes in
a grounded, turn-of-the-century Ashgate. Keep the ruined roof and arched window
that Nix liked. Give each place a landmark, a route worth learning and a change
the players cause together. Keep silhouettes readable against bright fire. Check
controller and mouse, a slower PC, actual combat frame times and two views of
the same fight. A frame rate over the title menu cannot answer those questions.

**The look, decided by Phoenix on December 16, 2026.** The golden town in `evidence/look-target/golden-day.jpg`
is the whole game, seen at different moments. The torch men in that picture are the enemies; they replace
the stone ones. Do not design new stone enemies. **Warm gold stone and full colour, not white marble or a grey film grade**:
on 2026-12-18 a monochrome grade (saturation 0.42) and white Carrara Twin Yards slipped in and measured 41 colour
strength against the picture's 131; on 2026-12-19 both were put back (grade in `sky-lighting.v1.json`, stone in
`build_twin_yards.py`). Compare any new map with the picture before committing it. Levels: [LEVELS.md](LEVELS.md). Connected Ashgate world & subway blueprint: [WORLD_PLAN.md](WORLD_PLAN.md). Master Node Roadmap (`N0`–`N9`), Fire & Rebuilding Lifecycle, Cultural Biomes, Factions & Reusable Model Primitives: [MASTER_NODE_ROADMAP.md](MASTER_NODE_ROADMAP.md) · [PRIMITIVES_REFERENCE.md](PRIMITIVES_REFERENCE.md). The four 4.5-star quality tracks: [QUALITY_TRACKS.md](QUALITY_TRACKS.md).

### RIVET and the playable broadcast

An agent match gives viewers a challenge they can try in Firebird. Watch a
club, download the game, play that matchup, then come back with a better
tactic. Start with Champion in Twin Yards and make Foundry the first playable
club opponent. Follow the [RIVET build sequence](RIVET_LEAGUE.md#build-sequence-for-the-next-models)
for the packaged game, download, agent strategies and show. This work shares
Firebird's combat and Teneo Play distribution. Keep solo and LAN play available
independently of the show.

### Build order and proof

Weapons, aiming and loot have their own numbered roadmap: [WEAPONS.md](WEAPONS.md).

1. **One family library.** The installed game comes from a matching cooked Windows
   package even on PCs that have Unreal. The editor is for making levels. Pull the
   launcher integration once, then let the tile check for updated packages. Keep a
   working build when offline and keep LAN independent of online services. Test a
   first install, a second launch and a real household join in both directions.
   Check three PCs with Phoenix, his brother and dad. Record who hosted, both build
   numbers, discovery, shared result, what failed and whether anyone wanted a rematch.
2. **Give Siege an ending.** The Forge Titan is a Hollow in the existing hall.
   Three escalating waves lead into a rotating marked target, a fan of embers,
   then an expanding red ring. Dodge sideways, jump the ring and approach the gold
   shell. One Ember Fist frees it for everyone. Scale to the players present.
   Require a solo clear, a LAN clear with matching release credit and a fresh round.
   Keep the Training Course and Spark Rush working. The latter is a race to ten
   releases or breaks, with friendly fire off. Siege now has [three personal
   choices per run](REPLAY_DEPTH.md#check-the-details-in-a-real-match). Check
   that both players can read their own ranks, play different roles and start
   the next run with no bonus carried over.
3. **One memorable new level.** Build the Molten Forge as the Furnace mission in
   [the story](STORY_BIBLE.md). Start with the [Hound and Bellkeeper](REPLAY_DEPTH.md)
   from the hall. Teach the lunge and the bell's protective ward separately
   before mixing them. Give the
   team a high route and a low rescue route. Have the forge cool and relight on
   victory. Use authored geometry, animation, changing sound and light and a short
   skippable boss entrance. Test whether a first-time player can find the objective.
4. **Real rivals.** The first playable step is **Spark Rush vs AI**. Choose Rookie,
   Runner, Veteran or Champion offline. The rival moves, aims at visible Hollows
   and races you to ten. You cannot hurt each other. Try a rematch on the next
   difficulty and ask whether the winner felt fair. Preserve existing duels and
   the review build's Capture the Flag. Capture the Flame remains a separate idea. Add
   computer Firebirds to fill empty seats. Four difficulties change reaction time,
   positioning and teamwork. No knowledge through walls. Teammates should rescue,
   defend and regroup. A human joining can take a bot's place between rounds.
   The automation pilots in the current tests do not count as playable bots.
5. **Private internet play.** Follow the shared Family Arcade design in
   `ProductOS/GamesOS/docs/arcade/ONLINE-PLAY.md`. Keep the LAN protocol local.
   Build separate
   friend invitations and short-lived join codes, authenticated party membership,
   version checks, a relay for remote guests and a game-only install path for friends
   without repository access. Test joining from a second household, revocation,
   a dropped connection, rejoining, and a host leaving. Evaluate dedicated servers
   only if matches should persist after the host leaves. No public matchmaking planned.
6. **More reasons to return.** Add Survival and Boss Rush after the first two
   encounters play differently. Grow the cooperative campaign with family-tested
   missions, then persistent profiles, achievements, cosmetic armor and skins,
   and unlockable abilities with clear roles. Preserve progress across updates.

### Campaign ideas to test

These are design candidates. The story bible still controls episode order, Riley's
motives and how freeing a Hollow changes the city.

| Place | What players do together |
|---|---|
| Burning Citadel | Choose between the roof and the street as fire cuts off the return route. |
| Molten Forge | Cross moving machinery and free the Forge Titan. |
| Frozen Cathedral | Follow the sound of a bell through broken glass and blue fire. |
| Sky Fortress | Cross floating platforms while the Ash Dragon changes the safe landing spots. |
| Hollow Depths | Free trapped allies while the Hollow Queen changes the arena around them. |
| Overseer's Palace | Break the Reckoner's predictions, then face Riley adapting to familiar habits. |

Use weather, breakable scenery, character animation, sound and cinematic lighting
to signal what is changing. Give each new fantasy ability a distinct silhouette,
impact and sound. A second arena earns its place by making the team choose differently.

This is the plan for making FIREBIRD look and play like a modern shooter that
Phoenix plays over the home network with his brother and dad. It replaces the
roadmap in `FUN_AUDIT.md` section 7. Where another document disagrees with this
one, this one wins.

Read sections 1 to 4, the current build log and the December build order above.
Section 5 retains the original implementation notes for each milestone.

---

## 1. Start of every session

Do these in order, every time.

1. Work only in `D:\Phoenix\nix-code\games\firebird-ue`, on branch `claude/firebird-ue`.
2. Run `git status`. If there are changes you did not make, stop and ask Phoenix
   before touching them.
3. This is the only Firebird folder (since 2026-11-11). Do not create worktrees or
   copies beside it. The browser games are in `archive/browser` and are not edited.
4. Read the last entry in `docs/REBOOT_LOG.md` (create the file if it is
   missing). It says what was done last and what is next. Then read Nix's grades:
   from `D:\TE-Code\ProductOS`, run
   `node GamesOS/tools/studio/summary.mjs GamesOS/projects/firebird-coop`.
5. Use the current build order and record outstanding household checks explicitly.
6. At the end of the session, add an entry to `docs/REBOOT_LOG.md` (format in
   section 7) and commit.

---

## 2. Decisions already made (do not reopen)

| Decision | Choice | Why |
|---|---|---|
| Engine | **Unreal Engine 5.8** at `D:\Games\UE_5.8` | Modern lighting and free pro assets. This PC (RTX 4070 Super) runs it. Movement, co-op, the join menu, controller support and packaging already work in it. |
| What looked best so far | The **original retro game** (Phoenix, 2026-11-10) | It had one consistent style: bold colours, readable enemies, punchy hits. Copy those qualities, not the pixels. |
| Modes | **Co-op and versus**, both on LAN | Phoenix wants both. Versus is built first because it needs no enemy AI. |
| Players' PCs | All three are gaming PCs | Exact graphics cards are still unknown. Find out in Step 2. |
| World art | **Professional packs from Fab** | Script-made art is why it looks flat. |
| Hero art | Original: the Firebird, Hollows, weapons | These are the game's identity. |
| Levels | **Built by hand in the Unreal editor**, saved as map files | Hand placement and lighting is where the modern look comes from. |
| Story, names, colours, kid-safety | Unchanged: `STYLE_GUIDE.md`, `docs/STORY_BIBLE.md` | Engine-independent and already good. |
| The look, and the main place | **The golden town** (2026-12-16, picture C): daylight, gold stone, domes and arches, bold colour. The whole game can happen in **one town at different moments**: golden day, the night of the fire, the morning after, and inside the old machines. Plan: [LEVELS.md](LEVELS.md), "One town, four moments" | "C is dope, thats tartaria, thats what i think we should model this game after largely" |
| Engine, re-checked | **Stay on Unreal** (dad asked, 2026-11-11) | Godot (the GamesOS default) would mean rewriting movement, weapons, LAN and controller for a weaker realistic look. Computers without Unreal get a packaged build. |
| Setting | **The Great Fires, about 1870 to 1910**: `docs/SETTING_BRIEF.md` (Phoenix and Travis, 2026-11-11) | Fits the realm's world docs. Bad guys: the Rebuilders, under the Overseers. A grounded shooting feel is the target, after the look gate. |
| Browser versions | **Archived** in `archive/browser` (dad, 2026-11-11) | One game, one folder. They still open in a browser for reference. |
| Movement | **Locked as it is** (Phoenix likes it, 2026-12-16): [MOVEMENT_LOCK.md](MOVEMENT_LOCK.md). Run `.\tools\check-movement-lock.ps1` before committing. Heroes do not change speed or dash. | Feel in the hands is the one thing that already plays great; levels, weapons and heroes are built around it. |
| Look grades | **GamesOS rating studio**, game `firebird-coop` | Nix grades pictures of the game; the grades are the work list for art, level and UI work. They count as Phoenix looking (R2), not as playing. |

---

## 3. Rules

These exist because the last attempt broke each one.

**R1. Check the look in play.** Review new encounters from player height in motion.

**R2. A person decides.** Whether it looks good or plays well is decided by
Phoenix looking at it or playing it. Never by a test, a bot or an AI reading a
screenshot. Tests prove it works. They do not prove it is good.

**R3. Two-session limit.** If two sessions pass without Phoenix playing the
build, the next session does nothing except get the build into his hands.

**R4. No walls from code.** C++ never creates level geometry, lights or
decoration. Those live in map files made in the editor. C++ is for rules:
movement, weapons, enemies, scoring, networking.

**R5. No script-made world art.** Do not generate walls, floors, props, textures
or sounds with Python, Blender scripts or an AI model. Use Fab packs. Original
art is allowed only for the Firebird, the Hollows and the weapons.

**R6. Say which kind of proof you have.** Every claim in the log is labelled
**checked** (a test passed), **bot-played** (a scripted player finished it) or
**human-played** (Phoenix or family played it). Only human-played counts for
"looks good", "feels good" and "is fun".

**R7. It fits the realm, and the family plays it.** (Rewritten by Travis,
2026-11-11. Before that it banned blood, real guns and demons.) Allowed: real
guns of the period, blood, and etheric, demon-like enemies that are released
into the light. Still out: real people as villains, any real group as the
villains (the Rebuilders are made up), and using people who died in the real
fires as decoration. How far blood and gore go is an open question in
`docs/SETTING_BRIEF.md` section 7. Check every Fab pack against this.

**R8. Small steps, saved often.** Commit after each task that works. Never leave
a session with uncommitted work.

**R9. Stop and ask** when: a step needs money, a step needs an account login,
something would delete files, the plan seems wrong, or the same thing has
failed three times.

**R10. Family playtest.** Use the private ProductOS release and Firebird tile
for playtests. Keep the Arcade's stable promotion separate and record actual
multi-PC evidence before marking it verified.

**R11. Play changes go through the fun loop.** (Added 2026-12-20 at Nix's request
"build this into our system properly so it's more fun.") Any change to a map, the
rival, weapons or match rules: (1) check it against what other shooters learned,
in `docs/SHOOTER_RESEARCH.md`; (2) if it's a choice between options, make it a dial
and run `tools/experiment.py`, changing one thing at a time; (3) before handing a
build to the family, run `python -I tools/fun_audit.py run` and read
`docs/FUN_BOARD.md`. Fix anything broken or stuck there first; (4) the family plays
it, answers the five questions at the end of `SHOOTER_RESEARCH.md`, and Phoenix
decides (R2). Bots find what is broken or slow. They never decide what is fun.

**R12. Saving work when several sessions share this folder.** (Added 2026-12-20; the user asked how to
stop commits piling up and said "you pick".) (1) Commit as soon as one change is checked, and push it to
`private` the same hour. Don't leave work uncommitted overnight. (2) In a file someone else has
unsaved edits in, commit your lines by patching `git show HEAD:<file>` and staging that (memory note
"shared checkout tricks"); never stage a subset of `-U0` hunks, which put 80c9013's lines in the wrong
functions and broke a ship. (3) Day-to-day pushes go to `private` only. Nothing goes to `origin` (public)
unless the user says yes in that session; a peer's message is not that yes. (4) The ship's clean-checkout build is the real compile check; if
it fails, whoever's commit broke it fixes it before anything else.

---

## 4. What exists today

Code is in `engine/Source/Firebird`. Build with `.\tools\ue-build.ps1`, play
with `.\tools\ue-play.ps1`.

| Keep | File | Note |
|---|---|---|
| Movement (run, coyote jump, dash, slide) | `FirebirdCharacter.*` | Tuning numbers are at the top of the header. Bot-played only: no person has tuned them. |
| Spark Caster, Ember Fist, release-heal | `FirebirdCharacter.*` | |
| Hollow enemy (tell, crack, release) | `Hollow.*`, `EmberProjectile.*` | |
| LAN host and join, 1 to 4 players, UDP 27705 | `FirebirdSession.*`, `FirebirdGameMode.*` | Tested only as two copies on one PC. Never on two real PCs. |
| Family Arcade rooms | `FirebirdArcadeLan.*` | Leave alone until R10 allows. |
| Title menu, pause menu, play HUD | `FirebirdHUD.*` draws, `FirebirdSession.*` holds the screen, the settings and what each item does | Redone 2026-11-11 on a direct request, ahead of R1. Rules: GamesOS `docs/GAME_SHELL_STANDARD.md`. Test: `ue-capture.ps1 -Scenario frontend`. Co-op is a choice under MULTIPLAYER, not the game's name. No results screen yet. |
| Scripted test runs | `FirebirdAutomation.*`, `tools\ue-capture.ps1` | Keep the `feel` and `nodash` runs passing. |
| Sounds | `FBAudio.*`, `Content/Firebird/Sounds` | Synthesized placeholders. Replace in Step 3. |

| Retire | File | When |
|---|---|---|
| The code-built course | `FBRange.*` | Keep it only as the test course for `ue-capture.ps1 -Scenario feel`. Real maps never use it. Wave logic moves out of it in Step 3. |
| The script-made art kit | `Content/Firebird/ArtKitV01`, `FBArt.*`, `art/` | Stop using it in new maps from Step 1. Delete after Step 2. The Hollow, Firebird and Spark Caster designs are the brief for the new hero art in Step 3. |

**Archived:** the browser games (the retro original and the WebGL v2) are in
`archive/browser`. Not part of this plan. Riley's logic (`archive/browser/js/riley.js`)
and the level contract test are still read from there.

---

## 5. The steps

### Step 0: one folder, one branch

- [x] Unsaved October art work committed (`26b5279`).
- [x] Old merged copies `firebird-ue-lan` and `firebird-ue-sound` removed.
- [x] Controller branch merged (`3deaddc`, 2026-11-11), `firebird-controller-fix` removed.
  The game target compiles (checked). Still to run once the editor is closed:
  `.\tools\ue-build.ps1` and `.\tools\ue-capture.ps1 -Scenario feel`.
- [x] Browser games moved to `archive/browser`; the old `firebird-3d` folder is no
  longer a checkout (2026-11-11).

**Done when:** `git worktree list` shows only this folder, and
`.\tools\ue-build.ps1` prints `FB_BUILD ok`.
This does not block Step 1.

---

### Step 1: one beautiful room (the look gate)

**Goal:** one arena that Phoenix looks at and says "that's a modern shooter".
No new gameplay.

**The look in one sentence:** a real stone city lit by fire. Scanned stone and
brick that looks real, warm amber firelight, deep shadows, drifting embers and
haze, with cyan for restored power and crimson for danger.

#### 1A. Agent: get the project ready for hand-built maps

Tasks 1 to 4, 6 and 7 were done on 2026-11-10. Task 5 and the two checks at the
end are still open.

1. [x] `engine/Firebird.uproject` enables the plugin `ModelContextProtocol`
   (editor only). It ships with 5.8 under
   `Engine/Plugins/Experimental/ModelContextProtocol`.
2. [x] `FirebirdGameMode.cpp` has `FBMapIsHandBuilt`: true when the map's path
   starts with `/Game/` **and** it has an `APlayerStart`. Hand-built maps do not
   get `AFBRange`, and players spawn at the map's PlayerStarts. The engine's
   empty map still gets the test course. (Checking PlayerStarts alone is wrong:
   the engine's empty map has one.)
3. [x] `tools\ue-edit.ps1` opens the project in the full editor.
4. [x] `tools\ue-play.ps1 -Map /Game/Firebird/Maps/L_LookRoom` plays a map.
5. [ ] In `engine/Config/DefaultGame.ini`, add the new map to `MapsToCook` once
   it exists.
6. [x] `.gitignore` skips the folders Fab downloads into, and `docs/ASSETS.md`
   lists the packs so they can be downloaded again on another PC.
7. [x] Build ok, and `.\tools\ue-capture.ps1 -Scenario feel` passes (checked).

**Still to check, the first time a map exists:**

- [x] `.\tools\ue-edit.ps1` opens the editor with no plugin error (checked 2026-11-10).
- [ ] `.\tools\ue-play.ps1 -Map ...` starts the player at a PlayerStart with no
  test course around it. This path has never run, because no map exists yet.

**Done when:** all boxes above are ticked.

#### 1B. Phoenix and agent: connect the agent to the editor

**Done 2026-11-11 (checked).** The editor starts its MCP server by itself
(`engine/Config/DefaultEditorPerProjectUserSettings.ini`, this PC only, port 8000) and
the project file turns on the editor, UI, Niagara and config toolsets.

How an agent uses it:

- A new Claude Code session started in this folder gets the tools from `.mcp.json`.
- Any session can call it from PowerShell: `.\tools\ue-mcp.ps1 -Tool list_toolsets`,
  then `-Tool describe_toolset -ArgsJson '{"toolset_name":"..."}'`, then
  `-Tool call_tool -ArgsFile args.json`.
- What it can do: place and move actors, load levels, make materials and material
  instances, edit Niagara, take viewport and editor screenshots, click editor menus and
  type in the editor's Cmd box (so `py "script.py"` runs editor Python).
- What it cannot do: click inside the Fab window (it is a web page), or sign in.

If the server does not answer: is the editor open? Type
`ModelContextProtocol.StartServer` in the editor's Cmd box.

#### 1C. Phoenix: get the assets (needs the Epic account)

**Done 2026-11-11 for the stone kit (checked):** the Megascans "Historic Medieval
Church Ruin" kit is imported under `/Game/Fab/Megascans`. It is one matching stone:
arches, doors, windows, walls, columns, floors, stairs, trims, debris. Build the look
room with this kit first. Fire effects and props are still to get.

**To add more packs, follow `docs/ASSETS.md`, "How to add Megascans packs".** That
route is proven and an agent can run it; Phoenix only signs in and accepts prompts.

What to look for. All were free when this was written. **Check the price on each page before clicking.
Ask dad before anything that costs money (R9).**

| Need | Look for on Fab | Notes |
|---|---|---|
| Stone, brick, rubble, floors | **Quixel Megascans**: search "limestone", "castle wall", "roman", "brick", "rubble", "paving" | The whole Megascans library went free in November 2026. Choose "High" quality, not "Raw". |
| Big ruined architecture | Megascans 3D assets and collections: arches, columns, steps, broken walls | Pick one stone type and stay with it. |
| Fire, embers, sparks, magic | Epic's free **Infinity Blade: Effects**, and Niagara fire and ember packs filtered by Price: Free | |
| Props | Epic's free **Paragon** and **Infinity Blade** environment packs: braziers, banners, crates, metalwork | Skip anything with skulls or gore (R7). |
| First-person arms and animation | Already installed: `D:\Games\UE_5.8\Templates\TP_FirstPerson`, the `Variant_Shooter` content | Use as placeholder until the hero art in Step 3. |

Aim for about 30 to 40 different assets. Fewer assets used well beats many.
Write every pack into `docs/ASSETS.md`.

#### 1D. Phoenix builds the room; the agent helps

Create the map `/Game/Firebird/Maps/L_LookRoom`. Build one arena:

1. **Size:** about 30 m by 30 m, ceiling 8 to 10 m, with one raised walkway or
   balcony so there are two heights.
2. **Block it out first** with plain cubes. Walk it with `ue-play.ps1 -Map`.
   Fix the shape before adding any art.
3. **Replace cubes with Megascans pieces.** One stone type for walls, one for
   the floor, bronze or brass for trim.
4. **Light it. This matters more than the assets.**
   - One strong warm light source the room is built around: a furnace glow, a
     big brazier, or a shaft of sunset light through a broken roof.
   - Three to five small warm lights (braziers, lanterns). Leave real darkness
     between them.
   - One cyan light on one object (a waystone) as the only cool colour.
   - No light that brightens everything evenly. Flat even light is what made
     the last version look old.
5. **Air:** add Exponential Height Fog with Volumetric Fog on, tinted warm
   brown. Add a Niagara ember effect drifting up.
6. **Camera look:** add a Post Process Volume set to Infinite Extent. Lock
   exposure (min and max the same), a little bloom, a slight vignette.
7. **Add 4 `PlayerStart` actors**, spread out.
8. Lumen is already on in `DefaultEngine.ini`. Leave it on.

#### 1E. The gate

1. Take 6 screenshots from fixed spots at 1920x1080 and save them in
   `docs/evidence/look-gate/`.
2. Phoenix picks 2 screenshots from a modern game he likes and puts them in the
   same folder.
3. Phoenix looks at them side by side and answers one question:
   **"Would this room look out of place in that game?"**
4. Check the frame rate on this PC with `stat fps` in the room. It must hold
   60 or more.

**Done when:** Phoenix says the room does not look out of place, and the log
records it as human-played with the date. An agent may not pass this gate.

**If it fails three times:** stop. Write what Phoenix disliked each time, and
ask him whether to try a bold stylized look instead of a realistic one.

#### 1F. After the gate passes: start the asset studio (Phoenix asked for this 2026-11-11)

Not before the gate. The room shows which pieces are missing; build only those.

1. Make `/Game/Firebird/Kit/`. Save each reusable chunk built for the room there as its
   own asset (a doorway with steps, a broken wall corner, a brazier alcove). Use Packed
   Level Actors or merged meshes made from the Megascans pieces.
2. Make material variants as material instances in `/Game/Firebird/Kit/Materials/`:
   scorched, mossy, ember-lit. Do not edit the imported Megascans materials themselves.
3. New original props (braziers, altars, statues) are modelled by hand and textured with
   the kit's stone so they match. Kid-safety rules apply (R7).
4. Keep a catalogue: `docs/KIT.md`, one row per chunk with a screenshot and where it is used.
5. When a second game needs the kit, move it to a shared folder then. Not earlier.

Licence limits are in `docs/ASSETS.md`. The studio is for our own games only.

---

### Step 2: versus on the LAN

**Goal:** Phoenix, his brother and his dad play a real match on three PCs.

The mode is called **Spar**: Riley's training ring. A tagged player bursts into
light and comes back 3 seconds later.

**Rules for version one. Do not add more.**

- Free-for-all, 2 to 4 players. First to 15 tags wins, or most tags after 8 minutes.
- Everyone has the same kit: Spark Caster, Ember Fist, dash, slide.
- One Bell Blaster pickup in the middle of the map, back every 30 seconds.
- Health pickups in the side areas. No health from tagging players.
- Spawn at the `PlayerStart` furthest from other players. 2 seconds of
  protection after spawning.
- Scoreboard on Tab. Winner screen, then the same map restarts.

**Tasks, in order:**

1. Agent: add `AFirebirdSparMode` (a game mode) with the rules above. The host
   decides all hits and scores, as it already does in co-op.
2. Agent: players can damage each other in Spar only. Co-op keeps friendly fire off.
3. Agent: add the Bell Blaster (a 7-pellet spread, numbers from `STYLE_GUIDE.md`
   and v2).
4. Agent: add "SPAR" to the start menu's host choice. Joining stays the same.
5. Phoenix: turn `L_LookRoom` into the Spar map by adding cover so no spot sees
   the whole room, and making sure every area has two ways in. The map rules
   are section M of `..\LEVEL_DESIGN_CONTRACT.md`.
6. Agent: `.\tools\ue-package.ps1`, then copy `builds\windows` to the other two
   PCs on a USB stick or shared folder.
7. Everyone: on each PC, note the graphics card (Task Manager > Performance >
   GPU). Write them in the log. If one PC cannot hold 60 fps, lower the quality
   setting on that PC first, and only change the map if that is not enough.
8. Play three matches.

**Known trap:** the first time the game hosts, Windows asks about the firewall.
Click **Allow**. If it was dismissed, Windows silently blocks joining. Check with
`Get-NetFirewallRule -DisplayName "Firebird*"` and remove any Block rule.

**Done when:** three real PCs finish a match together, and Phoenix writes down
one thing that was fun and one thing that was annoying. Log it as human-played.

---

### Step 3: co-op arena

**Goal:** the three of them clear a wave fight together and want to go again.

1. Move the wave logic out of `FBRange` into a new `AFirebirdArenaDirector`
   actor that Phoenix places in a map. It spawns Hollows at spawn-point actors
   he also places.
2. Build a second map, `L_Forge`, the same way as Step 1D.
3. Add two enemies, each met alone before it appears in a group: the **Hollow
   Hound** (fast, bites, runs when hurt) and one heavy that must be flanked.
   Every attack keeps a wind-up of at least half a second.
4. Hero art: make or buy a proper Hollow, Hound, Firebird arms and Spark Caster.
   This is the one place original art is allowed. Judge it inside the room from
   Step 1, never in Blender.
5. Replace the placeholder sounds with real ones from Fab or a sound library.
6. Restyle the HUD to match the look. Keep the information it shows.

**Done when:** all three finish the arena on three PCs and at least one asks to
play again without being prompted. Log it as human-played.

---

### Step 4: co-op campaign

**Goal:** Episode One, one level at a time, starting with **The Furnace**.

For every level, in this order:

1. Write the level brief (the template is in `..\LEVEL_DESIGN_CONTRACT.md`
   section 2) in `docs/LEVELS.md`.
2. Block it out with cubes and play it.
3. Replace the cubes with art and light it.
4. Family plays it. Fix what confused or bored them.
5. Only then start the next level.

Riley as the final boss, the story beats and the level order are in
`docs/STORY_BIBLE.md`. Her logic is in `archive/browser/js/riley.js` and gets ported to C++
when her level comes up, not before.

**Done when:** each level is logged as human-played before the next one starts.

---

## 6. Things that will go wrong

| Problem | What to do |
|---|---|
| Build fails with "Close the Firebird editor" | Close the Unreal editor and the game, then build again. |
| Fab packs are missing after a fresh checkout | They are not in git. Download each one listed in `docs/ASSETS.md` again. |
| Losing the maps and assets | After every session that changes maps, copy `engine\Content` to `C:\FirebirdBackup\<date>`. |
| The room looks flat | It is the lighting, not the assets. Remove lights until there are real shadows, then add back one at a time. |
| Everything glows white | Exposure is not locked. Set min and max exposure the same in the Post Process Volume. |
| An agent wants to generate art or build the level in code | That is rule R4 or R5. Don't. |
| An agent says a step is done because tests pass | That is rule R2. Ask who looked at it or played it. |
| The Family Arcade copy stops building | The arcade builds from source and will not have the Fab packs. From Step 1 on, the arcade can only take packaged builds. See R10. |

---

## 7. Log format

Add to the top of `docs/REBOOT_LOG.md`:

```
## YYYY-MM-DD: step N, short title
Did: what changed, in plain words.
Proof: checked / bot-played / human-played, and what exactly.
Phoenix said: his words, or "has not seen it yet".
Sessions since Phoenix last played: N
Next: the single next task.
```

---

## Appendix: suggested changes to GamesOS

Not applied. `D:\TE-Code\ProductOS` is dad's repo, so these are for him to
decide. They are the general form of rules R1, R3 and R5.

1. **Look gate first.** A new 3D game builds one room and a person approves it
   from a screenshot beside a real game in the same genre, before any other work.
2. **Human-play stop.** No game gets more than two build sessions without a
   person playing it. Bot evidence cannot unlock the next stage.
3. **Asset rule.** World art for 3D games comes from pro packs by default.
   Generated or original art is for hero characters and weapons only. The docs
   currently never mention Fab or Megascans.
4. **One short page.** Put those three rules at the top of the GamesOS
   `CLAUDE.md`, because rules spread over 85 documents do not get followed.
