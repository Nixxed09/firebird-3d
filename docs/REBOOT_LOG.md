# FIREBIRD reboot log

Newest first. The plan is [REBOOT_PLAN.md](REBOOT_PLAN.md). The format is in its section 7.

## 2026-12-16, night: fresh places to come back, friends lift you, Zombies has comebacks

**Phoenix said.** "on mulitpleyer the respawn was the same place. cehck on the co=op mode, we cant p;layf or a few
days so lets make this as good as posisble and self test it". Later: "keep buildingh thjis out th ebe st ytou can".

**Did.**
- **Where you come back** (FBRespawn.cpp). Before, every hosted mode put you back at your first spawn, every
  time; the mission used one place per leg. Now the host picks a fresh place half a second after you fall and
  tells every computer. Against each other: far from every rival, out of their sight, never where you came back
  last time. Together: near a friend who is up, out of the enemies' sight. In the mission, never ahead of the team.
  A fall off the map in the mission now returns you to this leg, not the first gate.
- **Down, not out** (co-op only). With a friend still up you stay down where you fell, up to 10 s. A friend who
  stands beside you for 2.5 s lifts you: half health, and you keep your guns (you did not fully die). Nobody comes,
  or nobody is up: you come back at a fresh place with only the sixgun, as before. Phoenix approved the gun rule.
- **Zombies** no longer ends the moment everyone is down at once (alone, that was your first death). The team has
  2 + players comebacks for the run; a fall that is not lifted spends one; none left and the next fall is OVERRUN.
- Test bots go and lift a downed friend; the duel bot looks for a rival it cannot see. `ue-hall-test.ps1 -Extra
  '-FBDie=6'` knocks a player down every few seconds; new checks `lift_keeps_guns` beside `death_loses_guns`.
- **Maps from other games.** Commercial maps cannot be copied. LibreQuake (BSD licence, free to use with credit)
  has 13 multiplayer arenas with full sources; four fit 2 to 4 players: Solstice, Lucifer's Gambit, Javelin, The
  Wicked Night. `tools/maps/quake_map_to_obj.py` turns one into a plain gray mesh plus its starts;
  `tools/editor/build_open_arena.py` makes a gray-box level of it. Solstice is converted (art/source/maps/solstice)
  but the level is not built yet. The game hosts Free for All on it when `Session.Place` is L_Solstice.

**Proof (bot-played, two copies on one PC, guest without graphics in the later runs).** Free for All 12 deaths,
mission 16 and 24 deaths, Siege 9 and 10: nobody came back in the same place twice running, nobody was hit in the
2 s after, landing within 36 cm of the chosen place. Siege: 9 downs, all lifted in 2.5 to 7 s. Zombies: lifts and
comebacks counted down. The mission: all 8 legs with 8 lifts. Duel: finished, 3 comebacks at 3 places. Guns:
`death_loses_guns` and `lift_keeps_guns` both pass (a lift kept slot 2 at 50 health). The last runs were on exactly
this commit's code, on top of ef75f82. Several runs failed before the game started (the PC
out of memory, and a graphics crash in the first frames); those say nothing about this work.
Not tested: a person playing; two PCs; four players; Solstice in the game.

**Not done.** The HUD still says "Rising in a moment" while you wait for a lift, and Zombies still says "KEEP ONE
PLAYER UP"; neither shows the comebacks left. The HUD is another tool's (Antigravity) right now.

**Next.** Play a Siege and a Zombies round with two people: is 2.5 s to lift right, is 10 s down too long?
Build Solstice and try Free for All there.

## 2026-12-16, late: a real old revolver

**Did.** The block-built sixgun is gone, with its crest, feathers and enamel. In its place is our own model of an 1870s
single-action revolver (tools/blender/packs/period_arms/sixgun.py): blued barrel and cylinder, case-hardened frame,
walnut grip, no maker's name. Its parts work (FBSixgun.cpp): cocking turns the cylinder, and a reload opens the gate,
pushes out each fired case, loads cartridges one by one, shuts the gate and spins the cylinder home. A full reload now
takes 2.1 s instead of 1.05 s; topping up fewer rounds is quicker. Pickups and teammates carry the same gun. The hand
bell is dark bronze. After a respawn nothing can hurt you for two seconds, until you fire.
Version b1dc6ef (the whole town and the mission) went out to the family PCs; the revolver is not in it.

**Proof.** Bots, editor build, with another tool's unfinished HUD in the tree: gun and arms scenarios, solo day round,
two-player day round with a death on each side: all pass. The mission was finished too (154 s, 3 deaths); its only failed
check was a too-strict number comparison in the test, since fixed, and the mission was not run again. The reload was
looked at in 16 pictures. No person has played it. The first-person glove is still the old blocky one.

**Phoenix said.** "old weaster revolver not the bright colros, spins for real liek a real gun, empty the shells reload it."

**Next.** New hands on the gun; old modes into the town; a new package once the HUD and the Bell Engine level are done.

## 2026-12-16: a round see-through reticle, and a clockwork hound

The user: "much more modern retiale, more transparetncy on the thinsga round it. rounde it more so its not so in the
way", and "get the dogs onto that style, or maybe use robot dogs".

**Did.**
- Reticle: a thin broken circle with a pin point. It still opens with the shot cone. Hit ticks, damage numbers and the
  reload arc sit outside it, smaller and see-through. It has its own file, `FBReticle.cpp`.
- Hound: brass, iron and leather with a winding key, built from scratch. Recipe: `art/source/clockhound/README.md`.

**Proof.** Editor builds from a separate copy of the committed code. `arms` and a solo round ran with the reticle.
`brains` and `kinds` pass with the new hound, hit zones included. Pictures: `evidence/reticle/round-20261216.jpg`,
`evidence/look-target/clockhound-in-game.jpg`. Not tested: the packaged game, or frame rate with many hounds.

**Switched on.** The user saw the picture and said "this epic af?", taken as a yes. Not in a published build yet.

## 2026-12-16: one town from dawn to the morning after, and the first mission

The user: "make sure the old wierd glow and eveything is gone, and were syned with the style guide and lila plan",
"get more maps ip, all the maps could conenct to the saamer town in differen tpoarts of the day, diffgernt parts
walled off at differnt times", and "eveyrthing here is dpeoloyed so nix can play and sky can playw itrh him".

**Did.**
- The town is now whole: gate road, market street, canal with a bridge, inner gate, square, palace, dome.
- A mission, TAKE BACK THE TOWN: eight legs from the gate to the Titan under the dome. Lanterns come on as you win.
- Five Siege levels in the same town: dawn (market), day (square), dusk (canal), fire (palace), ash (square).
  Barricades close a different part each time. Details: [LEVELS.md](LEVELS.md).
- The neon is off the players, guns, pick-ups and screen. Water and burning roofs use pack effects.
- Dying costs you every gun but the plain sixgun.

**Fixed on the way.**
- A guest whose map took over six seconds to load was dropped: the host had forgotten it. Both sides now wait 45.
- A second host on one computer announced the wrong port, so guests knocked on the other game.
- Unreal's film denoiser was being shipped (100 MB). It is left out; without that the ZIP was over GitHub's 2 GB limit.

**Proof (bot-played on the packaged build b1dc6ef, build id da0443a8d7304178).**
- Alone: the mission (138 s) and all five levels. Two copies on this PC: the mission, day and dusk.
- Death rule, host and guest: both lose their guns and come back with the plain sixgun.
- Menu check passes. The controller test has no packaged mode; it passes 9 of 9 in the editor build of the same code.
- With a bot fighting, 1920x1080: mission 88 fps (worst 1 percent 52), fire 72 (48), dusk 96 (68).
- A graphics crash in the first frames (Nanite culling) hit 4 of 284 editor runs. None in 30 plain launches of this
  package, nor in its other runs. The cause is not known.
- Not tested: two separate PCs. No person has played it.

**Stand-ins and gaps.** The market stalls, barricades and fountain are simple shapes in scanned stone, wood and cloth.
The hound, bell ringer, Titan and Risen still have their old bodies. The old hall, Furnace and Cinder Yard keep
their old look. No person has judged the look or feel of any of this.

**Next.** Nix and Sky play the mission together. Then new bodies for the hound, bell ringer and Titan.

## 2026-12-16: the torch men are in the game, and the neon is gone from the enemies

The user: "torch men look dope as hell", then "we need ot get them in the game and get the game to match that vibe,
no more neon lights."

**Did.** The Torchman (throws fire) replaces the stone Hollow. From wave 2 some are Wardens with rifles: a longer aim,
a faster shot. Both have eleven motion-captured moves with a simulated coat. Picture from the game:
`docs/evidence/look-target/torch-men-in-game.jpg`. The bodies are not in git: see `docs/ASSETS.md`.

- Gone: the red chest light, lit seams, red ball in the hand, white hit flash, red ward rings, the Titan's lit halo,
  the Risen's green seams, the cyan lines, ring and lamp in the old course. Fire lights them now.
- How you read them: the torch roars up before a throw; a Warden's goggles glint before a shot; a beaten man doubles
  over and smoulders. Men fall and lie there about two seconds, then burn away.

**Proof (bot-played, editor build).** `brains` 16 of 16. `solo` in the square passes, three Wardens among the enemies.

**Not right yet.**
- `solo -Town dusk` (the canal) times out in wave 1 with one enemy left that the bot never reaches. Cause not found.
- One graphics-card crash on the first frames of one town run (Nanite shadow culling, page fault). Six town runs after
  it were clean. Cause not known.
- Not measured: frame rate with a full wave, two computers, the packaged build. No person has played it.
- The Hound, Bellkeeper, Titan and Risen still have stone bodies.

## 2026-12-16: the golden town is playable, three levels

**Did.** Built one town after picture C and saved it as three levels: golden day, night of the fire, morning
after. They are under THE GOLDEN TOWN on the title menu, to play alone or host. Enemies, the Titan and weapon
pick-ups have their own places there. Details and what is missing: [LEVELS.md](LEVELS.md).

**Proof (bot-played, editor build).** A bot finishes Siege in all three. Two copies on one PC finish a hosted
round in the golden day. No start, enemy place or exit is blocked or open by mistake (`-Scenario town`). The
old hall's `solo` and the menu test pass. Frame rate at 1920x1080, standing at the start with no enemies:
day 112, fire 96, ash 120 fps.

**Windows version.** `builds/windows` is 5a103ef, build 411e15ca964928a9. On that version: solo Siege in all three,
a two-player Siege in the night map, and controller 9 of 9 pass. Night map 95 fps, worst 1 percent 70.

**Not checked.** No person has played it. Frame rate in a four-player fight is not measured.

**Phoenix said.** "make more levels on the level on mty grad C. the stone demons look like trash, i like the
torch men, lets keep gong toward that look with this game". So: the golden town is the look for new levels, and
the torch men replace the stone enemies.

**Next.** Phoenix plays the three levels. Then the list in LEVELS.md.

## 2026-12-16: the torch men, first look (not in the game yet)

The user: "the stone demons look like trash, i like the torch men, lets keep gong toward that look with this game".

- Made a torch man and a rifleman after `golden-day.jpg`: hood, goggles, face wrap, leather coat and cape with torn
  stitched hems, straps, satchel. Picture: `docs/evidence/look-target/torch-men-v1.jpg`, beside the goal.
- The method changed. The stone bodies were built and animated by script. These use Unreal's template human and its
  motion-captured moves, with clothes draped by cloth simulation. Recipe: `art/source/torch_men/README.md`.
- **Proof: pictures rendered in Blender only.** Not in Unreal, not animated in play, not seen by a person yet.
  The fire in the picture is a stand-in.
- Next, if the look is right: bake textures, bones for the coat tails, clips, then swap the Husk's body.

## 2026-12-16: iron sights, a clear middle of the screen, and the golden town

**Did.**
- Aiming now looks through real sights on every gun: rings on the repeater, carbine and lance, a
  notch on the sixgun, a rib and bead on the coach gun. The long rifle keeps its scope. The gun sits
  lower, so you see the target. The drawn crosshair goes away while you aim.
- Moved out of the middle: rescue prompt, pick-up card, relay label, blessing choice. Smaller: hit
  mark, damage numbers (now beside the target), reload ring, weapon slots (names show for 2.6 s).
- The carbine was meant to spread when held and never did; now it goes from 0.35 to about 1.1 degrees
  in a second.
- The look is decided: the golden town, at four moments. Order of work in [LEVELS.md](LEVELS.md).

**Proof (bot-played, editor build).** `arms` passes with a new check that both ends of each sight sit
on the aim point. `gun`, `feel`, `solo`, `rival` and `motion` pass.

**Windows version.** `builds/windows` is 6f9869c, build fceb62e80b92beb0. On that version: controller
9 of 9, `arms`, and a two-player Siege with every gun pass. The carry test checks the Titan's fan again.
The Studio asks one aiming question: is the Sun Lance too big on screen?

**Hip fire, worked out from the numbers, not measured in play.** Chance that a centred shot hits a
body 70 cm wide at 20 m, standing / running: sixgun 100 / 100, repeater 100 / 77, carbine 100 / 80,
long rifle 74 / 14 (it is meant to be aimed).

**Phoenix said.** "on mkaingh it so the view of the retical isnt in the way, rn theres a lot of
distracting stuff on the screen". "C is dope, thats tartaria". Has not played this version.

**Next.** Phoenix plays it and says which gun still blocks the view. The sun lance is the biggest.
Then LEVELS.md step 1: find the town's buildings.

## 2026-12-16 A hit no longer whites out the bad guy; portraits for the Game Studio

- A hit used to brighten the whole body, which hid the target while aiming. Now only the spot that was hit brightens, with the stone chips. Proof: capture picture only, at one range; nobody has judged it in play.
- `tools/ue-capture.ps1 -Scenario brains -Portraits` takes clean pictures of every enemy waiting, attacking and cracked, plus one of the moment of a hit.
- Not in the playable build yet: `builds/windows` is still 2c688a9.

## 2026-12-16: a guest's Bell Blaster hits what they ring at

**Did.** The host worked out a guest's chime from where it thought the guest stood, which was up to
5 m off just after a hitch. The call now carries the guest's place, aim and who they saw it reach;
the host drops any Hollow that is gone, cracked or too far. Yesterday's aim-only fix was not enough.
The five enemy bodies and their clips now load when the world starts (0.5 s), not when first met,
which froze the match for about a fifth of a second.

**Proof (bot-played, one PC).** Guest rings that hit: 13 of 30 before, 19 of 21 after, over five
two-client Siege matches (host in the same five: 16 of 19). `brains` and `solo` pass.

**Packaged** at 2c688a9, build cf7bfa58b7449094, in `builds/windows`. On it the controller test,
`brains`, `solo`, two-client Siege (once plain, twice with `-Carry`) and Horde all pass. Guest
rings that hit in those four matches: 16 of 19. Not sent to the arcade.

**Not proven.** Two physical PCs. One earlier test run ended when the second copy's graphics
device crashed (`GPU Crashed or D3D Device Removed`) while starting up; not seen again in the six
matches since, cause unknown.

## 2026-12-15: new bad guys (bodies, hit zones, brains)

**Did.**
- Five sculpted bodies replace the plated mannequins: Hollow, Risen (the Horde), Hound,
  Bellkeeper, Forge Titan. Each has its own skeleton and 11 to 13 clips. They crack and glow as
  they are hurt, look at you, lean into turns, and burn away when they go. Source:
  `art/source/bad_guys`. The enamel bot armor is now worn only by the duel rival.
- Shots are tested against the moving head, body, arms and legs. A raised ember can be shot in
  the hand: it bursts and cancels the throw. `fb.ShowHitZones 1` draws the zones.
- They find their way round walls, share what they saw or heard, search for you, hide when hurt,
  flank, stand over a cracked friend, hop out of your aim, lead throws, and take turns. Skill
  rises by wave. See the tables in [REPLAY_DEPTH.md](REPLAY_DEPTH.md).

**Proof (bot-played, development build only).** `ue-capture.ps1 -Scenario brains` is new: 16
checks, all pass. `kinds`, `solo`, `rival`, `feel`, `nodash` and `gun` pass. Two-client Siege,
Horde and Furnace matches pass on one PC, both sides agreeing on the result.
Some Siege matches failed a check because the guest's Bell Blaster hit nobody. Real bug, fixed:
the host aimed a guest's bell with an old look direction, so the aim now travels with the call.
The five matches since all pass. The Titan has 720 health (plus 420 a player), and cannot fall
before its first fan and its first ring. A fourth rerun was cut off because the PC
ran low on memory. The `04-the-tell` picture is empty: the test clears the stage in the frame
it takes the photo. The Hollow was in plain view by the game's own sight check.

**Packaged** at dbae018, build f54acb9f50d308fc, in `builds/windows`. On that build the controller
test, `brains`, `kinds` and `arms` pass, as do two-client Siege and Horde. Two-client Siege with
`-Carry` failed one check: the guest's bot rang its bell three times and hit nobody (the host
missed once of three). The same run passed in the editor build. The bot often rings at cracked,
covered or far Hollows, which do not count, but this run's misses were not traced.

**Not proven.** No person has played against them. Not sent to the arcade, so its installed copy
does not have them. Two physical PCs not tried. The dark hall with four players has not been timed.

**Phoenix said.** Asked for better looking bad guys, real hitboxes and intelligence. Has not
seen these yet.

**Next.** Play one Siege and one Horde. Are they fair? Do the Hounds feel cheap when they circle?
Is wave 3 too clever? Skill is one line in `FBHall.cpp`; attack turns are in `FBTactics.cpp`.

## 2026-12-15: weapons, aiming and pickups

**Did.** Six guns from one table, three slots, five rarities, pickups that restock every
wave, recoil that climbs and settles, sights, a scope, controller aim assist, damage
numbers and weak spots. New models: Coach Gun, Coil Carbine and Sun Lance, next to the
two rifles made in November. The guide, the add-a-weapon recipe and the numbered roadmap
are in [WEAPONS.md](WEAPONS.md). Pad X now takes or reloads, pad Y changes weapon, LB punches.
A teammate's gun no longer trails behind the hand when they run.

**Proof.** Bot-played, from the editor build on one PC. `arms` passes for every gun.
`gun`, `motion`, `feel`, `nodash`, `frontend`, `solo`, `rival` and the 9 controller checks pass.
LAN with two copies: Siege, Rush and Duel finish with matching results, and
`ue-hall-test.ps1 -Carry` fights Siege with all six guns. `kinds` passes too. Now and then a
Siege or Carry run fails only on `bell`, when a bot rings it and no enemy is close enough.

**Not done.** No person has played it. Not packaged, so Family Arcade still has the old game.
Every gun uses stand-in sounds. Strong guns end the Titan too fast (WEAPONS.md, step 0).
When two hosts run on one PC, the second announces the wrong port and nobody can join it.

**Phoenix said.** "make the weapon systems and the look, and how they aim and everything as good as fortnite"

**Next.** WEAPONS.md, section 5: the Titan, then Phoenix plays all six guns.

## 2026-12-15: Furnace and Cinder Yard

WhiteNova installed fafd8c7 and Teneo Play 5f8341ac. Open Firebird's
Details page to host, or New Missions in the game for solo and private
options. The Furnace has three relay holds and a separate five-wave zombie
survival game. Cinder Yard is a free-for-all to eight tags.

Bot-played on one PC with two packaged clients. Both matched on the final
result in Furnace-20261215-220512, Horde-20261215-220618 and
Arena-20261215-220732 under captures/ue. Both solo modes cleared and
reset in the installed build. The frontend passed 21 checks. For a repeat
run use tools/ue-hall-test.ps1 -Packaged -Foundry Furnace, Horde or Arena
one at a time. The packaged launcher test-play-firebird.ps1 -Online -Pack
-Mode horde (also furnace and arena) confirmed the second seat through a
loopback relay with separate beacon ports. No public endpoint configured.
Physical PCs, cross-household play and human balance feedback remain open.

## 2026-12-15: one-on-one duels

Choose Duel for an offline AI opponent or a two-player LAN match.
First to three tags wins. Only Duel enables direct player hits.
Packaged 1467318 passed the Veteran AI win and rematch test
(-FBScenario=rival -FBDuel), 21 frontend checks, and two-client
ue-hall-test.ps1 -Packaged -Duel with and without -Private on WhiteNova.
Both clients reported P2 winning 3-0. The private room rejected a wrong
code. Verified all 50 files and queued the build for next launch here.
Separate PCs have not been updated or tested.

## 2026-12-15: burning roof timbers

Six beams and two loose planks in the west hall now show charred grain,
pulsing embers and six small flames. This is visual only.
Windows f726df1 passed the timber scenario. See the hall and close-ups
in captures/ue/controls-timber-30-20261215-210910. Verified all 50 files
in the local playtest archive. Teneo Play queued the update on WhiteNova
for the next launch because Firebird was open.

## 2026-12-15: bot armor and masks

Added animated face plates, swept shoulders, chest and back panels to
Hollows, Hounds, Bellkeepers, the Forge Titan and the AI rival. The armor
uses the existing skeleton and light cues and has no collision.

- The first build passed the rival and solo Siege scenarios. Hound screenshots
  exposed a misplaced mask. Moving the pivot required preserving rig scale.
- Checked the final package `485e83f` in
  `captures/ue/controls-kinds-30-20261215-192621`. All eight checks passed.
  Inspected the Hound before and after its lunge. All 50 archived files
  matched. WhiteNova queued the update while the previous game was open.
- Next check is the new armor during a human-played round.

## 2026-12-15: co-op floors and missing stone materials

Course collision blocks now have matching network names on both peers.
The two project copies of the Megascans stone parents support Nanite.
On another source machine run the Unreal Python commandlet with
`-script=<absolute path to tools/ue-import-megascans.py> -FBMaterialsOnly`
before cooking an existing import. The local Fab assets are outside git.

- Bot-played private Rush on the previous build. A wrong code failed and
  the right code connected. Both players reported P2 won 10 to 6.
- Bot-played the course fix on WhiteNova in `captures/ue/coop-20261215-184327`.
  Both peers cleared the arena in 40 seconds with zero unsupported
  course surface warnings. The earlier host log had 166.
- Packaged `9dd372e` and played public Siege with two local bots in
  `captures/ue/siege-20261215-184603`. Both passed through wave three.
  The host capture shows textured stone and the Nanite fallback warnings
  for 21 material instances are gone. All 50 archived files match the build.
- Queued on WhiteNova while the prior build was open. Next check is a
  normal launch from Teneo Play after that session ends.

## 2026-12-15: mouse capture, movement timing and camera stability

WhiteNova local playtest `4913e68` (`eaf65c7af7e026bf`, LAN `fb-eaa3f5e8c4cb`).
Play recaptures the mouse after menus. Turn speed rose 25 percent, pitch
stops at 89 degrees and input reaches movement in the same frame. Running
starts and stops faster. Camera bob, shake and tilt are smaller. Dash and
slide trails have a per-second budget.

- Checked in the packaged game. The initial editor menu test picked the
  wrong row. Isolated runs with -NoGamepad and -RenderOffscreen passed
  all 21 checks at both 30 and 60 fps, including 800 degrees each way
  after resume, a vertical flick and a first-frame W step. See
  `captures/ue/controls-frontend-60-20261215-181610`. All nine controller
  checks and all six movement course checks passed.
- Bot-played through Teneo Play on one PC. Two players cleared the arena
  in 39 seconds. Both summaries passed. The host still logged warnings
  for unsupported static mesh components on the procedural course.
- The 1600x900 LookRoom menu benchmark averaged 105.6 fps before and
  106.3 after over the final 1000 of 3000 frames. No clear FPS gain.
- Next check is a human play session for turning, braking and camera comfort.
  Only WhiteNova has the local build. The household pin is unchanged.

## 2026-12-14: name a LAN game and choose public or private

Phoenix asked for a name and a visibility choice before hosting. Each host
mode now opens the same setup screen. Public names appear in Play LAN and
the Arcade. Private hosts skip advertising and show a fresh code in the
pause menu. The listen server checks admission even for direct connections.

- Checked on WhiteNova with packaged `f47a233` (`b2202ccde7cde2e9`). The
  first build dropped a private guest after five seconds when two network
  interfaces replied. The tested build keeps the first path. The guest saw
  no private listing. Both the incorrect code and a connection with no
  invite failed.
- Bot-played in `captures/ue/rush-private-20261214-223604`. The correct
  code connected and P2 won 10 to 3. The public **Dawn Squad** entry in
  Playing now opened Spark Rush and both clients reported P1 won. Public
  Siege reached the Titan rescue on both screens. The first host bot
  recorded zero bell hits, failing that separate gameplay check.
  Both clients passed all checks on the same build in
  `captures/ue/siege-20261214-223923`, including two host bell hits.
- Next check is to host a private game on one family PC and join it from
  another. No human play verdict on this build yet.

## 2026-12-14: one game per Arcade launch on WhiteNova

Phoenix asked to "make it less laggy and jumpy". Four copies of the same
Windows playtest were running, with 172 MiB of GPU memory free. Closing the
three idle menus left the original solo Siege match running. Its log advanced
68 frames in 24.906 seconds before and 263 in 2.614 seconds after. These
samples estimate 2.7 and 101 fps respectively, not a sustained benchmark.

- Checked on WhiteNova. ProductOS `09412eb7` handles repeated clicks during
  update, startup and play. Four simultaneous launches and a fifth click
  produced one headless game. The installed Arcade entry brought the original
  window back to the foreground with the same process ID. No graphics settings
  or Unreal game files changed. Launching the executable directly bypasses this.
- Bot-played. Packaged `26982d6` passed all nine solo Siege checks and replay
  in `captures/ue/launch-1214/solo`. This separate run was capped at 30 fps to
  leave room for the open game. The Arcade room test joined Spark Rush and
  both local clients agreed on the winner.
- Human play since the change is unconfirmed. Next check is how movement feels
  with just one game running on the player's PC.

## 2026-12-14: Bell Blaster, feather enamel and personal Siege upgrades

Phoenix asked for the details of combat, textures, weapons and upgrades to work
together. [The Siege guide](../README.md#siege-field-guide) has the bindings.
The seven-tone bell opens a pack and can restart an empty caster. A cracked
shell stays available to free. The caster drum, grip and bell use the new
enamel material. Choices light the crest, change the timing or shared heal
and reset on replay. The pilot now moves out from cover and closes for rescues
after the first solo test ran dry on wave three.

- Windows playtest `26982d6`, package `32dce523ce50e491`. The cook included the
  local art packs and the five existing local caster sound edits. The source
  commit covers the code and enamel asset. Use the cooked package for parity.
- WhiteNova recorded 79 passing checks across eight packaged scenarios in
  `captures/ue/bless-26982d6`. Host and guest kept distinct ranks and agreed
  on P1's Titan rescue. Each landed two bell hits. Solo replay reset both
  score and upgrades. The other scenarios covered caster handling, the roster,
  menus, AI, LAN Spark Rush (10 to 9) and co-op Training via the Arcade room.
- The private Family Arcade updater checked the download, booted it and
  preserved settings. The Playing now test joined a Spark Rush game.
  The Training log still has Unreal network warnings for range meshes.
  Physical PCs, gamepad feel, weaker hardware and family reactions remain open.

## 2026-12-14: the aim pose and the red Titan
Asked: pick the next step and do what is best (the two code-sized gaps from the look pass).
Did: aiming down the sights put the sixgun's drum and hammer over the target's chest. The aimed
gun now rides low and a little right, with its front blade just under the crosshair, and the
target stays in view while firing. The Titan's red body was not its ground glow: its three fan
embers spawn at its chest, each with a 24 cd crimson light. Ember lights now swell over their
first 0.3 s (for every thrower), and the Titan's core light sits on the floor ahead of it.
Commit 99cd163.
Proof: bot-played on HEAD 50dbd14 plus this change: solo, gun, kinds, feel and nodash all pass.
The shots were judged by the agent. Never human-played.
Phoenix said: has not seen it yet.
Next: hero art for the Firebird and the Hollow family (concept sheets first).

## 2026-12-14: look pass on the characters and the bad guys
Asked: make sure the characters, the look and the bad guys are good.
Did: shot every capture scenario (frontend, solo, motion, gun, art, kinds) and judged them.
The hall and the menus hold up. The bad guys did not: the shells were pale grey-beige, not the
style guide's dark ash, so in Ashgate's bright firelight a Hollow under fire turned into a
white blob (the hit flash was a 5x white glow, on almost constantly at the sidearm's fire rate)
and the Titan went fully white when it cracked. Each kind now tints its shell
(`AHollow::ShellTint`): ash for the Hollow, warm charcoal for the Hound, cool slate for the
Bellkeeper, near basalt for the Titan. The hit flash is now a faint glint (0.2), so the
crimson tell stays readable while you shoot.
Proof: bot-played in a scratch copy of the f684623 package with the new code: solo, kinds, art,
feel and nodash all pass. Before and after pictures were judged by the agent. Never human-played.
Not fixed (needs art, not code):
- The Firebird and the Hollows are faceted, blocky models from the script-made ArtKitV01. Next to
  the Fab-built hall they look like a blockout. This is now the largest gap in the look. The
  route is the plan's Step 3 hero art: concept sheets, then the local image-to-3D pipeline
  (GamesOS `toolkit/3d`) or a Fab character, judged inside the hall.
- Aiming down the sights, the sidearm's tan stock fills the lower middle of the screen and covers
  the target. (Fixed in the next entry.)
- The Titan's whole body takes on the red of its own ground glow before it cracks. (Fixed in the
  next entry: the cause was its own embers.)
Phoenix said: has not seen it yet.
Sessions since Phoenix last played: unknown.
Next: hero art for the Firebird and the Hollow family, then the aim pose.

## 2026-12-14: Forge Titan, AI rivals and the family playtest

The family asked for one Firebird tile, quick LAN play, computer opponents,
better bosses and an explicit plan for future levels and friends online.
See [the build order](REBOOT_PLAN.md#build-order-and-proof). The private
ProductOS playtest uses the cooked Windows build even on PCs with Unreal.
The next mission, direct duels, team bots and internet invites remain planned.

The Forge Titan closes Siege. Watch its marked player and fan of embers,
jump the red ring, then rescue it together when it turns gold. Spark Rush
vs AI is an offline race against a computer Firebird with four difficulties.
This build includes the Hound and Bellkeeper described below.

**Bot-played** on WhiteNova. Windows Development `8ac8898`, package
`0fccf2f7eb658cb5`, LAN version `fb-020e80285dad`. The build includes local
art packs and five pre-existing sound edits. In an earlier run the Titan
floated on the guest. All shells now restore their own capsule offset.
The finale replenishes low sparks and the test players move around cover.

Evidence is under `captures/ue/forge-8ac8898/ue`. In `siege-20261214-131838`
both players jumped the ring and credited P2 with the rescue. The guest image
shows the corrected pose. `kinds` passed eight checks, `solo` cleared and
replayed, `rival` let Veteran finish 10 to 3 and replayed, and `frontend`
passed 16 checks. P1 won LAN Spark Rush 10 to 9. Both copies cleared the
Training Course via the Arcade room. No human or separate-PC match yet.

Next, test Siege on two household PCs in both hosting directions. Ask who
noticed the ring, how they learned to break a ward and whether they want a rematch.
Sessions since Phoenix last played: unknown.

## 2026-12-14: two new kinds of Hollow, and a plan for coming back
Asked: is Firebird going to be fun? Write it up and build the best parts.
Did: wrote [REPLAY_DEPTH.md](REPLAY_DEPTH.md) (the honest answer, the order of work, the
enemy roster). Built the Hollow Hound (stalks, 0.6 s tell with the aim locked at 0.35 s, a
missed lunge skids it open for the Ember Fist) and the Bellkeeper (rings a bell, wards up to
3 Hollows so sparks do a quarter damage, one punch breaks a ward). `FBRoster` brings them into
Siege waves 2 and 3 and into Spark Rush. Added the `kinds` capture scenario. Worked alongside
the Titan session; it landed first, and my changes to shared files are small hooks.
Proof: bot-played, in a scratch copy of the f684623 package with the new game code: `kinds` 8 of 8
(six runs), and `solo`, `feel` and `nodash` pass. Pictures from the `kinds` run were judged by the agent:
the Hound reads as low and hunched with a glowing ridge, and the bell shows above the crowd. Stand-in looks.
Phoenix said: has not seen it yet.
Sessions since Phoenix last played: unknown.
Next: a family match in Siege; ask what the Hound and the Bellkeeper felt like.

## 2026-12-14: Firebird opens in Ashgate
Asked for easier LAN play, more modes, a shorter title, and a gameplay and graphics pass.
Firebird now opens in the ruined hall. Play LAN lists open rooms first. Siege has three waves
and shared healing. Spark Rush is a race to ten frees. The original course stays playable.
Updated the HUD, crest, sidearm finish, sway and effects, added render scale and reduced
per-frame effects work. The local Family Arcade title and cover now say Firebird. The internal
ID and published build pin stay unchanged pending a household match.

Proof status is **bot-played** in the local Windows Development package from f684623,
build 00d2488c2f222ca5. The package includes the installed art packs and five existing local
sound edits outside these commits. The extracted ZIP passed arcade-boot-check. Under
`captures/ue`, frontend-20261214-003114, solo-20261214-003157, gun, feel, motion and
controller passed. Two processes on one PC played through room discovery in
siege-20261214-003250 (team clear) and rush-20261214-003424 (P2 won 10 to 8).
arcade-coop-20261214-003607 passed through the arcade join path in 43 seconds.
`fps-hall.txt` measured 104.9 FPS average at 1080p on an RTX 4070 SUPER for the title view.
An editor startup GPU fault did not recur in the packaged checks. Human play and discovery
between separate PCs remain unverified.
Sessions since Phoenix last played: unknown.

## 2026-12-08: the figure holds the revolver
Asked: make it look like the character is holding a gun.
Did: the figure teammates see now holds the same period revolver as the first-person view, in the
right fist, aimed along the forearm (low at rest, level when the Fire clip raises the arm), put away
while down. The old Spark Caster is no longer baked into the figure (`build_player_rig.py`, mesh
re-imported). The gun ignores the rig's bone scale (without that it filled the room as an orange
wedge), sits mid-fist rather than at the wrist, is 1.6x and lighter steel so it reads at range.
Teammates' muzzle flashes leave its barrel.
Proof: checked. `ue-capture.ps1 -Scenario motion` all ok, with new proofs `body_gun_held` and
`body_gun_held_firing` (shown, scale 1.6, 8 cm from the hand bone) and a new side picture
`12-held-from-the-right` (captures `motion-20261208-172917`). Not bot-played on LAN, not human-played.
Sessions since Phoenix last played: unknown.

## 2026-11-12: a person graded the look-room pictures (Game Studio, rater "nix")
Read from GamesOS `projects/firebird-coop/studio/raters/nix`. Pictures only, not a walk; no notes left.
- Every picture of the old code-built course and arena he graded: **no** (11 of 11).
- Look room: west window **yes**, under the hole **yes**; from the east door, from the gallery and
  the waystone **almost**; stairs and south gallery not graded yet.
This replaces the agent's verdict for those five views: the direction is right (the first cards
of this game to get a yes), and the three widest views are not there yet. Those are the views that
show the flat side walls, the closed roof slabs and the repeated floor. Next look work: those.
Step 1E still needs him to walk the room.

## 2026-11-12: play records now say where
Did: `FB_EVENT fell`, `hurt` and `death` now carry the place it happened and where it came from
(the checkpoint left, or the attacker). `play-record.py report` lists the 5 m squares with the
most deaths and falls, per map.
Proof: game target compiled with the editor open; bot-played in a scratch copy of the package
(`nodash`: `fell at (4066, 31) from (2410, -51)`, shown as a place in the report). Not human-played.
Not done: `Play-Firebird.cmd` runs the editor's copy of the game code, which cannot be rebuilt
while the editor is open. Until someone closes the editor and runs `tools\ue-build.ps1`, records
from it have times but no places (the report counts those as "no place recorded").

## 2026-11-12: play records, so we can see where a player gets stuck
Asked: is the newest Firebird ready for Nix, and are we tracking his play. Found: nothing recorded
who played or what happened to them; the game only wrote `FB_EVENT` lines to its log.
Did (no game code changed, so the open editor was not disturbed):
- `Play-Firebird.cmd` in the repo root starts the newest source build (`look` for the look room).
- `tools\ue-play.ps1` now waits for the game to close and writes a play record
  (`-NoRecord` keeps the old start-and-return). `-Player` says who; default is the arcade's
  player name, else guest.
- `tools\play-record.py record|report`: deaths, falls, hits taken, moves used, arena clear
  times, and the hard stretches (45 s or more between two steps forward, or any death or fall
  between them). Records stay on this computer in `%LOCALAPPDATA%\FamilyArcade\firebird-play`.
  A name is tied to a family member only through the family file and its consent value.
Proof: checked on a made-up log (2 deaths, 1 fall, 2 hard stretches found); bot-played once
through the whole chain (`-FBAuto`, feel scenario, record written). Not human-played.
Not done: the game does not log WHERE a death or fall happened, so "stuck" is a time and what
came before and after, not a place. That needs two lines of C++ and a rebuild with the editor
closed. The look room has nothing to fight, so it produces almost no events. Nothing is sent to
ProfileEngine (its host accepts Living Quarry only, and this computer has no family file).

## 2026-11-12: step 1E judged by the agent (told to: "you judge it and keep going"), three passes on the look room
Did: the gate says an agent may not pass it. In this session the person at the keyboard said
"you judge it and keep going", so the agent judged, and the verdicts below are labelled
agent-judged. They are not human-played and do not replace Phoenix walking the room.
- First verdict, on the 2026-11-11 pictures: **does not pass.** Real stone and fire, but the sky
  was a blank cream card, no shafts or haze showed, the roof and west wall were flat slabs, the
  waystone was a bare cylinder, the wall lamps threw black frames, and sunlit patches burnt out.
- Pass 1: dusk sky dimmed and tinted (the sky is never brighter than the fires), haze thick
  enough to show shafts, timber tie beams under the roof with burnt ones left over the hole and
  fallen below (Megascans saloon pack), barrels, chests and a cart wheel, a glowing orb on the
  waystone with a smaller cyan pool.
- Pass 2: stronger shafts, cloud for the low sun to catch, a skirt, string courses and buttresses
  on the west wall, fire bowls on the gallery, no shadow from the wall niches.
- Pass 3: weaker and redder sun so patches hold detail, niche flames moved onto the lip and
  dimmed, no shadow halo round the east door, three burnt building fronts outside the west wall
  (Gothic sample pack) seen through the window and over the broken roof.
- Verdict after pass 3: **passes, with reservations** (agent-judged). From the east door, the
  cross gallery and the waystone it would not look out of place in a mid-budget shooter. Still
  weak: the side walls and the closed roof are flat tiled faces, the floor is one repeated scan,
  the wall niches read as lit tablets, there are no drifting embers, and the sky has no smoke
  columns. Those are the list for step 1F and for anyone placing by hand.
- All of it is in `tools\editor\build_lookroom.py`; the five mood numbers (shafts, haze, sky) are
  named at its top. Running it again still replaces only what it placed.
- Tools: `tools\ue-fps.ps1` measures frame rate in the real game (engine CSV profiler);
  `tools\editor\mesh_inventory.py` lists every pack mesh and effect with sizes;
  `tools\ue-py.ps1` now clicks the Cmd box before typing (typing failed from a background window).
Proof: checked. Build script: 415 actors, no warnings. Pictures: docs/evidence/look-gate
(01 to 07, retaken; the views are close to the old ones, not identical). Play session through the
MCP server: character at a PlayerStart at z 94.15, no test course, no new errors. Frame rate with
`ue-fps.ps1` at 1920x1080 from the first PlayerStart behind the title menu: 104 and 110 fps
average, worst 1% about 80, GPU about 7 ms, on two runs; one earlier run read 53 fps while other
GPU work was running on this PC (the GPU sat near 60% busy before the game started, so these
numbers are a floor, not a clean reading). Not run: a walk of the stairs and gallery, a person
looking at it, the room in a packaged build, `ue-play.ps1 -Map` by hand.
Also in the level, not from this session: one rifle preview actor the pack-forge session placed.
Phoenix said: has not seen it yet.
Sessions since Phoenix last played: unknown (no play session on record). R3 still applies.
Next: Phoenix walks it (`.\tools\ue-play.ps1 -Map /Game/Firebird/Maps/L_LookRoom`) and says what
he thinks; his word replaces the agent's verdict. Then step 1F from the weak list above.

## 2026-11-12: outside the steps (asked for directly), GamesOS trial T9: the look room checked through the editor's MCP server
Did: GamesOS workflow trial T9 asks whether an agent can do a Firebird task through Unreal's own
MCP server with no hand in the editor. Asked for directly, so it went ahead of R1 and R3. It was
run on 5.8 (the engine decision stands; 5.9 is a preview and is not installed). The task was the
open check from step 1A and 1D: does the hand-built map start the player at a PlayerStart, on the
floor, with no test course. Nothing in the project was changed and nothing was saved: the editor
showed "19 Unsaved" from an earlier session before and after, and the five changed sound files
in git are not from this session and were left alone.
Proof: checked, through `tools\ue-mcp.ps1` only. L_LookRoom was the open level. The four
PlayerStarts are at z 110 and a straight-down trace finds the floor 110 below each. A play
session started in the editor (StartPIE): the game mode, HUD and FirebirdCharacter exist, no
FBRange actor exists, the character is at PlayerStart_2 (-200, 700) standing at z 94.15, the
title menu draws over the room, LogFirebird shows `FB_SESSION start` and `player_joined seat=P1`,
no new errors. The session was stopped again. Picture: docs/evidence/mcp-trial/lookroom-play-20261112.png.
Not run: the same check through `ue-play.ps1 -Map` (the 1A box stays open, it names that path),
a walk of the stairs, and the frame rate. The frame rate cannot be read this way: an editor in
the background ticks 3 times a second. Measure it with the game in front (step 1E.4).
What was learned about the server is in the GamesOS skill `ue5-gamesos-mcp`,
`references/native-mcp-5-8-and-5-9.md` (call shape, eight traps, what 5.9 changes).
Phoenix said: has not seen it yet. Nothing visible changed.
Sessions since Phoenix last played: unknown (no play session on record). R3 applies to the next session.
Next: unchanged. Step 1E: Phoenix walks the look room and judges it.

## 2026-11-11: outside the steps (asked for directly), controls, the sidearm and its sound
Did: asked for directly ("the mouse doesn't move it well, the shooting is off, better gun
animations and sounds, old Colt-era guns"), so this went ahead of rule R1. Code is in 38a513a
(the joint commit with the menus session) plus this commit.
- Mouse: it read the engine's mouse value, which is scaled by a 0.07 axis setting and by the
  field of view, so the look was about 5x slow and changed speed on every dash and zoom. It now
  reads raw counts at 0.044 degrees per count x the sensitivity setting (1.0 = a common shooter
  default). Down the sights the look slows by the same amount as the zoom. Invert look (a setting
  nothing read) now works.
- Controller: the engine's per-axis 0.25 dead zone was stacked under ours, so aim snapped to the
  axes. Sticks are read raw with one round dead zone (0.12 right, 0.18 left); a held full turn
  speeds up over a third of a second.
- Binds: RIGHT MOUSE aims (was the fist), F / E / V / a side mouse button punch, R or Y reloads,
  F5 restarts alone (was R). The controls card and the release prompt say so.
- Shooting: the hit check was a thin line against the Hollow's narrow capsule, so shots on the
  body's edge missed; it is now a 10 cm sweep up to the first wall. Spread is honest and shown by
  the crosshair: none standing still or down the sights, wider running, in the air and fanning.
  A click fires at once (0.14 s apart at most); holding fires every 0.30 s. Damage 13-18 a shot.
- The sidearm: a period single-action revolver (SETTING_BRIEF section 5; R7 now allows period
  guns), built from parts as a stand-in until a modelled revolver replaces it. Six rounds that go
  dark as they fire, the cylinder turns a place a shot, the hammer falls and cocks, spring kick and
  sway, a draw, an aim pose with the sights lined up on the crosshair, and a reload that tips the
  gun and spins the cylinder while the rounds click in. Powder flash and smoke, sparks and stone
  chips on hits.
- Sound: new black-powder shot (crack, boom, rolling low end, slapback off stone), and new
  caster_open / caster_chamber / caster_close / caster_dry for the reload and an empty trigger.
  Still synthesized (tools/ue-make-sounds.py), against R5: replace with a Fab pack in Step 3.
  Other sounds were left as they were (the generator shares one seed, so regenerating shifts them
  slightly; only the gun sounds were re-imported).
- New test: `ue-capture.ps1 -Scenario gun` (hip, aim, firing, reload, punch pictures).
Proof: checked. Editor and game targets build. `gun` 3 of 3 (aim zooms, cylinder counts down,
reload refills), `feel` 6 of 6, `nodash` passes, `ue-controller-test.ps1` 9 of 9 (on a scratch copy
of the October package with the new program; the aim check now reads the zoom setting).
Pictures: captures\ue\gun-20261111-191610 (not in git). Not run: a mouse or controller in a
person's hands, sound with -nosound off, LAN co-op with the new firing.
Phoenix said: has not seen it yet. Dash and slide are untouched pending his answer (brief section 7).
Sessions since Phoenix last played: unknown (no play session on record).
Next: Phoenix plays a round with mouse and controller and says whether the look speed (adjust with
[ and ]), the aim and the revolver feel right.

## 2026-11-11: outside the steps (asked for directly), new menus and play HUD
Did: the menus and the HUD were asked for directly in a session today, so this went ahead of rule R1.
The title screen says FIREBIRD (the CO-OP badge is gone) with PLAY, MULTIPLAYER, SETTINGS,
CONTROLS, QUIT. Multiplayer is its own screen: host a game, or join one found on the
network. Settings: look sensitivity, invert look, volume, window or full screen, saved in
%LOCALAPPDATA%\FirebirdCoop\settings.ini. Esc on the title asks before quitting. Esc or
START in play opens a pause menu (resume, settings, controls, leave) instead of dropping
to the title; alone the world stops, in a network game it keeps running. The play HUD has
no boxes now: health with a "just lost" trail and the dash pips bottom left, sparks and the
drum beside the weapon bottom right, the wave top right, LIGHT RELEASED near the top.
Text sizes are measured once and cached. New test: `ue-capture.ps1 -Scenario frontend`.
The rules it was built to are GamesOS `docs/GAME_SHELL_STANDARD.md`.
Proof: checked. The game target compiled; on a scratch copy of the October package with
the new program, `frontend` passed 15 of 15 three times in a row and `feel` passed 6 of 6.
Later the same evening the editor target was built (`FB_BUILD ok`, by the parallel session)
and `ue-capture.ps1 -Scenario frontend` passed 15 of 15 on it at d2cd563.
Ten pictures are in docs/evidence/menus and in the Game Studio under Menus. Not run: the
two-copy join test with the new
multiplayer screen, a controller in a person's hands, the mouse on the menus, the volume
setting with sound on, and the full-screen switch. No package was made.
Phoenix said: has not seen it yet.
Sessions since Phoenix last played: unknown (no play session on record).
Next: Phoenix opens the game, tries every menu with keyboard, mouse and controller, and
grades the Menus pictures in the Game Studio. Then back to step 1E.

## 2026-11-11: step 1D, first version of the look room
Did: built /Game/Firebird/Maps/L_LookRoom from the church ruin kit with
tools\editor\build_lookroom.py (338 actors): 32 m by 20 m hall, arcades with a
gallery above, stairs, broken roof with a sunset shaft through the west window,
niche lights, one cyan waystone, fog, locked exposure, four PlayerStarts. Added
tools\ue-py.ps1 (run editor Python) and tools\ue-shot.ps1 (viewport picture).
Proof: checked. Six editor screenshots in docs/evidence/look-gate/. The game
started in the room with `ue-play.ps1 -Map` and loaded it without errors. Not
confirmed: that the player stands on the floor, the stairs are walkable, or the
frame rate. No Niagara embers yet (no fire pack). The layout was placed by a
script, then is a normal editable map; the look gate is Phoenix's call.
Phoenix said: "build the room". Has not judged it yet.
Sessions since Phoenix last played: unknown (no play session on record).
Next: Phoenix walks the room and answers the look-gate question (1E).
## 2026-11-11: step 0, one folder
Did: merged Codex's controller branch (inverted look fix, hold LB to aim, crouch on R3,
victory card keeps "Press Esc"), after saving its uncommitted work. Removed the
firebird-controller-fix folder and four leftover worktrees. Moved the browser games into
archive/browser and wrote a new README for the Unreal game. Dad re-checked the engine:
Unreal stays. Nix's look grades now live in the GamesOS rating studio (game firebird-coop).
Proof: checked. The game target compiles with the merge; the archived level contract test
passes. Not run: ue-build.ps1 and the feel test, because the Unreal editor was open.
Phoenix said: has not seen it yet.
Sessions since Phoenix last played: unknown.
Next: close the editor, run ue-build.ps1 and the feel test; then Step 1C (Fab assets).

## 2026-11-11: steps 1B and 1C, the editor is driveable and the stone kit is in
Did: the editor's MCP server auto-starts and tools\ue-mcp.ps1 talks to it. Added
the Megascans "Historic Medieval Church Ruin" kit to the Fab library, downloaded
66 "_ue_high" zips from fab.com and imported them with
tools\ue-import-megascans.ps1 (55 meshes, 11 surfaces, 4.8 GB under
engine/Content/Fab, not in git). Parent materials copied into the project.
Wrote the how-to into docs/ASSETS.md and step 1F (asset studio) into the plan.
Proof: checked. Import result says 66 ok of 66. One mesh (arch 01) was looked at
as a thumbnail. No piece has been placed in a level and nothing was played.
Phoenix said: asked for an asset studio built from these packs; signed in to
Epic and accepted the Fab licence himself.
Sessions since Phoenix last played: unknown (no play session on record).
Next: Step 1D, build L_LookRoom from the kit, then the look gate (1E).

## 2026-11-10: step 1A, the project accepts hand-built maps
Did: the game mode now leaves hand-built maps alone (no code-built course, players
start at the map's PlayerStarts). Added tools\ue-edit.ps1, a -Map option on
tools\ue-play.ps1, docs/ASSETS.md, git ignores for Fab packs, and the Unreal MCP
plugin in the project file.
Proof: checked. Build ok; `ue-capture.ps1 -Scenario feel` passes 6 of 6 on the
test course. The hand-built-map path has not run: no map exists yet. The editor
has not been opened with the new plugin.
Phoenix said: has not seen it yet. Nothing visible changed.
Sessions since Phoenix last played: unknown (no play session on record).
Next: Phoenix opens the editor (`.\tools\ue-edit.ps1`), then Step 1B and 1C.

## 2026-11-10: step 0, plan written and folders cleaned up
Did: wrote REBOOT_PLAN.md. Committed the unsaved 2026-10-25 art pass (26b5279).
Removed the old merged copies firebird-ue-lan and firebird-ue-sound. Left
firebird-controller-fix alone because a Codex session was working in it today.
Proof: checked (git only). Nothing was built or run this session.
Phoenix said: the original retro game looked best; wants co-op and versus on
LAN with his brother and dad; all three PCs are gaming PCs.
Sessions since Phoenix last played: unknown. No play session is on record for the Unreal build.
Next: Step 1A (get the project ready for hand-built maps).

## 2026-11-12: pack forge, first proof (outside the numbered steps)

Asked by Phoenix: can we make our own packs in Blender, with a prompt, as a system.
Built `tools/blender` (build, render, export from one command) and one asset with it,
a lever-action rifle, in three rounds with one critic agent. Details, the prompt and
the Fab selling facts: `docs/PACK_FORGE.md`.

- Checked: the forge command builds, renders and exports; round 3 renders looked at.
- Not checked: the rifle in Unreal (import script written, editor was busy); no
  textures are baked; no person has judged it.
- Also since the last entry (2026-11-11, later the same day): the look room's haze was
  cut and real fires added from the Vefects pack; 12 packs are in the project and git
  ignores them; the setting brief and rule R7 were rewritten (`docs/SETTING_BRIEF.md`).
