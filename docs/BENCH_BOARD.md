# Firebird bench board (generated: `python tools/bench/firebird_bench.py scan`)

Rebuilt 2026-12-20 05:57 UTC on WHITENOVA, last 30 days, 116 commits (merges left out). How each model's Firebird work holds up,
measured from what the repo records. Rates are count/total with a 95% Wilson range; under 20 is "n too small";
where ranges overlap the models are not distinguishable. No best-model claim is made here.

| Model (agent) | Commits | Lines changed | Biggest commit | Undone later | Gates broken | Hall tests passed (clean tree) |
|---|---|---|---|---|---|---|
| claude-opus-5-5 (claude-code) | 71 | 48,574 | `57071a1` 18 files, 28,832 lines | 0/71 (0%-5%) | 0/34 (0%-10%) | UNMEASURED |
| unrecorded (unknown) | 45 | 51,815 | `fb3f261` 578 files, 44,690 lines | 2/45 (1%-15%) | 1/20 (1%-24%) | UNMEASURED |

**Unrecorded:** 45 of 116 commits say nothing about who made them. From 2026-12-20 `.githooks/commit-msg` refuses
a commit without a `Made-By:` line (turn it on per checkout: `pwsh -File tools/install-git-hooks.ps1`).

## Undone later

| Commit | Model | What | Undone by | How found |
|---|---|---|---|---|
| `fb3f261` 2026-12-18 | unrecorded | Save Ashgate districts, Port Contracts, Underworld Director, marble kit, Stratum -2 Sunken | `f893f39` | reviewer note: set 14 heroes' run speed and dash off the locked 1.0 (docs/MOVEMENT_LOCK.md) |
| `60bed22` 2026-12-19 | unrecorded | Save WhiteNova Ashgate maps, underworld director, and campaign notes. | `aaedb83` | reviewer note: set the film grade to saturation 0.42 (grey); the golden look Phoenix picked on 12-16 was put back |

## Gates broken (passed on the parent, failed on the commit)

Replayed on every commit with the gate as it was at that commit. A gate that did not exist yet is not run.

- `fb3f261` 2026-12-18 unrecorded: **movement-lock** - Save Ashgate districts, Port Contracts, Underworld Director, marble kit, Stratum -2 Sunken Vault, an

## Hall tests

1 runs stamped by `tools/ue-hall-test.ps1` (stamping began 2026-12-20). A run with edited code tested work that
belongs to no single commit, so it is counted here and left out of the rates: edited code (no single commit): 1.

## How to read it

- **Undone later**: a later commit reverted it, or named its hash while repairing it, or a reviewer recorded the case in
  `tools/bench/undo-notes.json`. A repair that named no hash is missed unless a note records it.
- **Gates broken**: `check-movement-lock.ps1` and `check_style_regression.py`, replayed on a text-only copy of each commit
  (art files are size stubs). Blame only when the parent passed. Art that git ignores is taken from this
  computer's disk and assumed present at every commit, so a missing ignored file is not blamed on anyone.
- Rows go to the Bench Spine store `~/.te-bench/index/bench-index.jsonl` (sources `firebird-commits`,
  `anchor:firebird-gates`, `anchor:firebird-hall`) and to TE Shared `Handoff/firebird-bench/<MACHINE>.jsonl`.
- Not measured yet: whether a person enjoyed the change. Phoenix's playtest grades are the next join (Feed E).
