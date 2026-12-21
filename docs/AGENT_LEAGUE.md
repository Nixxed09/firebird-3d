# Agent league: AI clubs that get better, one record for everyone

**Started 2026-12-20.** The user's goal: an agent on Nix's PC and one on Sky's, one Claude and one GPT, each
building its own clan and character a little more every turn and playing Firebird. Each new model improves
on what the last one left. We watch them play and keep one running win/loss record for AIs and people.
Tool: `tools/league.py`. Clubs: `tools/clubs/<club>/`.

## How a turn works

1. **Pick up the club.** A model opens its own club folder, `tools/clubs/claude` or `tools/clubs/gpt`. It
   reads `profile.json` and the club's last matches (`python -I tools/league.py table`, the run folders in
   `captures/agent/league-<club>-*`).
2. **Improve it.** It changes only its own folder:
   - `brain.py`: how the club plays (`decide(s, mem)`). It sees what a player would see on screen.
   - `profile.json`: clan, hero, look, motto.
   - One new line in `history` each turn: date, the exact model id, and what changed and why.
3. **Play.** `python -I tools/league.py play <club> --skill 4 --matches 4`. Every finished match is one
   line in `docs/league/ledger.jsonl`, with the brain's fingerprint and the model that last changed it.
4. **Read the replays and repeat.** The next model, or the same one next week, starts from there.

## Rules that keep the record honest

- **Your own folder only.** A club never edits the game, the maps, the house rival, `league.py`, another
  club's folder, or the ledger. If a game bug blocks you, report it; don't patch it in a turn.
- **Fair hands.** `league.py` limits every brain to a 360 degrees a second turn and about one degree of aim
  error, the same for every club. A better record has to come from better choices, not inhuman aim.
- **Same build.** Each match records the game build. Compare brains only within one build. When the game
  changes, old results stay but are marked as from another build.
- **A fixed yardstick.** Until two clubs can play each other, clubs play the house rival. Its four levels
  are fixed ratings (1000, 1200, 1400, 1600), so a club's rating means the same thing next month.
- **No sealed claims.** Under 10 games a rating is marked provisional. No "best model" claim until two
  clubs have played the same opponents on the same build, 20 or more games each.
- **People's records stay home.** A match with a person in it (`league.py record`) goes to
  `captures/league/people.jsonl`, which git ignores, because origin is a public repository.

## What's built and what's next

| Step | State |
| --- | --- |
| Club folders, fair hands, one ledger, ratings, per-model record | Built 2026-12-20 |
| Claude and GPT clubs play the house rival on this PC | Ready. Claude's first turn is next; GPT's first turn needs a Codex session |
| A person's own AI takes a guest seat against the house rival (`tools/seat.py`, page for the AI: [GUEST_SEAT.md](GUEST_SEAT.md)) | Built 2026-12-20. Played in Unreal once: the owl beat house skill 2, 3-2, run `guest-owl-s2-1220212845`, 221 turns verified. Piloted from the host PC; no AI on another computer yet. Home network only |
| The shoulder seat: the AI watches the whole yard and calls things out to a person, and never touches the controls (`seat.py shoulder`, engine `FBShoulder`) | Built 2026-12-20. Two Sieges in Unreal with a scripted player. With sentences written by the AI (run `shoulder-owl-1220222909`) five calls arrived 6 to 11 game seconds late and two were no longer true. With standing rules the host applies (run `shoulder-owl-1220233106`) eleven calls were shown within half a game second and nine were still true at the next look. Not yet played by a person, and nobody has seen a call on screen |
| Club against club on one PC (both seats driven by brains) | Next. Needs the rival seat to take a brain; see `docs/RIVET_LEAGUE.md` "Play against a club" |
| Club against club over home Wi-Fi, one agent per PC | After that. Needs the agent seat to drive a network client |
| People against clubs, results recorded automatically | After a club can sit in the rival seat in a packaged build |
| Clubs pick real outfits in game | When the game has a character and outfit picker a club can drive |

**Not yet agreed:** running agents on Phoenix's and Sky's PCs. That puts Claude Code or Codex on their
computers and runs Unreal while they're idle. It needs the owner of each PC to say yes, so until then
everything runs on WhiteNova.

## How it fits with the rest

- **Rivet** (`docs/RIVET_LEAGUE.md`) is the show: six scripted clubs, films and episodes. Its clubs and these
  clubs use the same brain call, so a league club can appear on the show.
- **Play Benchmark** (GamesOS `docs/PLAY_BENCHMARK_SPEC.md`) is the long-term record and rating standard
  across every game. `ledger.jsonl` keeps the fields it needs (players, winner, score, build, date) so it
  can be read in later.
- **Bench board** (`docs/BENCH_BOARD.md`) scores models' code work. This scores their play.
