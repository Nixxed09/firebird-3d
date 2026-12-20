# Firebird: making it a game the family comes back to

**Written 2026-12-14**, after asking "is Firebird actually going to be fun?". This sits under
[REBOOT_PLAN.md](REBOOT_PLAN.md): it is how to carry out build order step 3 ("introduce a
fast Hollow Hound separately from a heavy that rewards flanking") and step 6 ("more reasons
to return") without waiting for a second map. Where the two disagree, the plan wins.

For the five-game review build, current integration assignments and the next family checks, see [Play Together in the reboot plan](REBOOT_PLAN.md#play-together--december-20-integration).

## December 14 baseline

Nobody knows yet. Every play in the log is a bot, or two copies of the game on one PC.
Before today Firebird had one arena (Ashgate hall), the training course, one enemy (the
Hollow), three modes (Siege, Spark Rush, the course) and, from today, one boss (the Forge
Titan). That is enough for a few rounds, not enough to come back to. With a single enemy
type, every fight asks for the same thing, and better lighting does not change that.

What brings a family back is not more maps. It is each fight asking a different question,
a reason to push in rather than hide, a finish worth reaching, and something that carries
over from one night to the next.

## The order

1. **Play it as a family.** It is in the Arcade now. Twenty minutes of Siege and Spark Rush
   on two or three PCs. Write down where people stopped smiling, and whether anyone asked for
   another round. Nothing below counts as "fun" until that has happened (rule R2).
2. **Push-forward combat.** Freeing a cracked Hollow with the Ember Fist already heals you.
   Make it the centre of every fight: hiding should be a worse plan than stepping in.
3. **Enemies with jobs, in the hall we already have** (the roster below; two of them are
   built). Each kind asks for a different answer, so mixing them makes the same arena play
   differently every wave. This is far cheaper than a new hand-built map.
4. **A finish:** the Forge Titan (built 2026-12-14 by the parallel session).
5. **Siege runs.** [The Bell Blaster and three blessings](../README.md#siege-field-guide)
   are playable. Try an Echo player who opens packs for a Dawnheart player to rescue.
   Next try small twists per night (fog, a double Bellkeeper wave, Hounds only). Consider
   a family records board showing
   best clear time, most frees, fewest hits taken, per person. The game already records where
   every death happens and what caused it; use that for a one-line "what got you" after a
   round. Then bring back Riley, the boss who learns how each of you plays (kept in
   `archive/browser/js/riley.js`), as the rematch.
6. **Then the Molten Forge,** once one arena with mixed enemies feels good.

## Check the details in a real match

| Personal choice | Start | Rank 1 | Rank 2 | Rank 3 |
|---|---|---|---|---|
| Quicksilver, seconds to reload | 1.05 | 0.85 | 0.65 | 0.45 |
| Echo, seconds between rings | 7.5 | 6 | 4.5 | 3 |
| Dawnheart, HP per rescue for self / each ally | 20 / 10 | 30 / 15 | 40 / 20 | 50 / 25 |

These are three picks total. A player taking Echo twice has one pick left.
The host accepts the first valid choice per player per wave. The break drops to
two seconds once everyone has chosen. A reload in progress keeps its timing.
The bell can soften several targets, leaves cracked shells for the Ember Fist
and costs no sparks. Spark Rush keeps its own rules so rivals race on equal terms.

Look for the feather pattern on the caster drum and the bell as they turn
through firelight. The material combines enamel and gold with the bronze kit's
wear, roughness and normal maps. Rebuild it with `tools/ue-engraved-enamel.py`.
The reticle must stay clear during aim. Each pick lights one more rune on
your caster's crest. Check whether a new player notices the three-spark recovery
without a verbal hint and whether two players find different roles by the Titan.

## The roster

Rule for every kind: a tell of at least half a second, one clear counter, and a first
meeting before it appears in a crowd. All of them are Hollows, so original art is allowed
(rule R5). Since 2026-12-15 each has its own sculpted body, skeleton and clips, built by
`art/source/bad_guys/build_bad_guys.py` and brought in by `tools/ue-import-bad-guys.ps1`.

| Kind | Job | Its tell | The answer | State |
|---|---|---|---|---|
| Hollow | Throws embers; takes cover, comes round the side, shields a cracked friend | An ember lights in its raised hand, 0.65 s | Strafe; crack it, punch it. Or shoot the ember: it bursts in its hand | Built |
| **Hollow Hound** | Runs you down, stalks at about 5 m, lunges | Drops low, seams flare, 0.6 s; the aim locks at 0.35 s | Sidestep or dash after the lock: it skids open, one Ember Fist frees it and heals you. Punching it during the tell stops the lunge. Stand still and it bites (14). | **Built 2026-12-14** |
| **Bellkeeper** | Hangs back and protects the others | Draws back its mallet and swings up at the bell, 0.8 s; a crimson pulse | It wards up to 3 Hollows for 7 s: sparks do a quarter damage to them, one Ember Fist breaks a ward. Free the Bellkeeper and all its wards fall. | **Built 2026-12-14** |
| Torchman | Sets fires that cut the floor into lanes | Torch raised, 0.7 s | Keep moving; fight around the fire, or put it out with a release | To build |
| Warden | Holds a high ledge with a long shot | A glint and a red sight line, 1 s | Break line of sight, then climb or flank | To build |

**Where a shot counts** (`FBHitZones.cpp`): shots are tested against the moving head, body, arms
and legs, not one big capsule. The head is the weak spot, a leg shot makes it limp, and a shot
between the legs misses. `fb.ShowHitZones 1` in the console draws the zones.

**How they think** (`FBTactics.cpp`, `Hollow.cpp`): the squad shares what it has seen and heard.
They only know where you were last seen or heard shooting. They find their way round walls on a
floor map made while the game runs. Only a few may attack at once, and none starts a throw unless
both its shoulders are in the open, so you can see the tell. The one exception is skill 2, which
lobs a slow ember at the spot where you ducked out of sight.

| Skill | Where | What they do | Attack turns (one player) |
|---|---|---|---|
| 0 | Wave 1, the course | Circle, search for you, throw where you stand | 1 |
| 1 | Wave 2, Spark Rush | Cover, flanks, shielding, short hops out of your aim, some lead on throws | 2 |
| 2 | Wave 3 onward | More lead, quicker to react, throws at your hiding place to pin you | 3 |

**Where they appear in Siege** (`FBRoster.cpp`): wave 1 is plain Hollows. Wave 2 opens with a
Hound and alternates with Hollows. Wave 3 opens with a Bellkeeper, then Hounds and Hollows for
it to ward (a second Bellkeeper with three or more players). Spark Rush mixes all three.

**Still owed:** a true first meeting, meaning the hall waits until the first Hound or
Bellkeeper is beaten before spawning the rest of the wave. Riley or the HUD should also name
each new kind the first time it appears.

## Proof so far

All **bot-played** in a scratch copy of the packaged build (game code from 2026-12-14, art
from build `f684623`), never human-played:

- `.\tools\ue-capture.ps1 -Scenario kinds` (new): the Hound's tell is seen, the bot sidesteps
  after the lock, the lunge misses, the shell opens, the Ember Fist frees it (health 60 to 80).
  The Bellkeeper wards 3 Hollows, one spark takes 3.4 of 40 through a ward, and one Ember Fist
  breaks it. 8 of 8 checks in each of six runs since the stalking fix. A bot that stood still was bitten for 14.
- `solo`, `feel` and `nodash` still pass. In solo Siege the new kinds spawn in waves 2 and 3.
  The bot aims perfectly and breaks most enemies in under half a second, so Siege runs prove
  the waves finish, not how hard they are.
- Found and fixed by the new scenario: the first Hound ran faster than its attack timer,
  hugged the player at 72 cm and never lunged. It now circles at lunge range.

**Not known:** whether a person can read the tells across a busy hall, whether the Hound feels
fair or cheap, and whether the Bellkeeper is fun to dive for or just annoying. The next family
match answers those.
