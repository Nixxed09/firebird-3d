# Shipping Firebird to the family PCs

For the [RIVET viewer download](RIVET_LEAGUE.md#the-invitation), this command
updates the managed playtest. Public access is a separate delivery path.
See [R2](RIVET_LEAGUE.md#build-sequence-for-the-next-models) for the test
from the video link through installation to a playable challenge.

Any session can ship. There is one command, and it is safe to run while 30 other windows are working.

```powershell
pwsh -NoProfile -File tools\ship.ps1 -Note "what is new, one line for the players"
```

Run it in the background: it takes 1 to 2 hours. Its last line says what happened:

| Last line | Meaning |
| --- | --- |
| `SHIP_DONE firebird-<sha>` | Sent. Each PC installs it the next time someone clicks Firebird. |
| `SHIP_REFUSED another ship is running (...)` | Someone else is shipping. Wait, then ship again: theirs may already include your work. |
| `SHIP_REFUSED ... lacks work that is on the family PCs` | Your commit is missing game files the live version has. Merge the commit it names into your branch, then ship again. |
| `SHIP_FAILED ...` | A check or the build failed. Nothing was sent. The log path is on the next line. |

## What it does, in order

1. **Takes the ship lock.** One ship at a time on this PC. If the process dies, the lock frees itself.
2. **Picks the commit.** The default is the tip of `claude/firebird-ue`. Use `-Commit <sha or branch>` for another. Commit and merge your work first: uncommitted work is never shipped.
3. **Checks it keeps everything.** It merges the live version in on paper (`git merge-tree`). If that would change any file under `engine/` or `tools/`, it refuses. Differences only in `docs/` are fine.
4. **Builds in the ship copy (`C:\fb-ship`), never here.** It copies exactly that commit there, adds the art packs git ignores (Fab, Megascans, scenes) from this checkout, and removes files the commit no longer has. Then it packages, waiting its turn if another Unreal compile is running.
5. **Runs the packaged checks:** boot, a two-player LAN duel, and the golden-town LAN fight with every gun. Each gets one retry, because this PC is busy.
6. **Sends it:** GamesOS `Ship-Firebird.ps1` from a fresh ProductOS worktree. It refuses a build that lost a map or a body (`shipped-content.txt`). It splits a ZIP over 2 GB into parts, uploads the GitHub release and checks the bytes. Then the command updates the arcade's build id, commits and pushes the pin, rebasing if master moved. It also pushes the shipped commit to `private` as `ship/firebird-<sha>`.

Useful switches:
- `-PackOnly`: build, test and pack, but send nothing.
- `-ReuseBuild`: skip packaging if the ship copy already holds a build of that commit.
- `-SoftwareAdapter N` runs the boot check and six impact frames with the Microsoft Basic Render Driver. Get its index from the machine's D3D11 adapter list. Both LAN seats run headless. The test switches leave the player's renderer and saved settings alone.
- `-AllowRemoved '<wildcard>'`: drop a map or body on purpose.

The town test selects Nix for both seats with `-FBHero=0` because its blessing checks expect a six-second upgraded bell and baseline healing and reload stats. For example, Ada Spark's bonus shortens that same bell to five seconds. Test other heroes separately with their own expected values.

## Rules that stay true

- Never put a build on one family PC by hand. Every PC must run the same build, or they cannot play together.
- Full-quality textures. A big build goes up in parts; it is never shrunk to fit.
- Only a person judges how it looks. The checks prove it runs and plays over LAN, nothing more.
- The updater, the channel file and the parts format live in ProductOS: `GamesOS/docs/arcade/UPDATES.md`.
