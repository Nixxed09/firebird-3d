# Movement reach: how big to build levels

The movement is locked ([MOVEMENT_LOCK.md](MOVEMENT_LOCK.md)), so **levels are sized to it**. These numbers
are worked out from the locked tuning (gravity 980 x 1.6, jump 640, run 1000, dash 2300 for 0.16 s, exit 1150).
They have not been measured in the game yet. The feel test's "jump + air dash over the gap" passing is the
proof that they are roughly right. All distances are in cm. `BAY` = 350, `TIER` = 401.

| Move | Reach | Build to |
|---|---|---|
| Body | standing 184 tall, 68 wide; crouched or sliding 92 tall | doors at least 220 tall; slide gates **110** |
| Step up without jumping | 45 | stairs at most 40 a step; anything taller is a jump |
| Jump height | 131 to the feet | ledges you can climb: at most **110**; walls you must not climb: at least **160** |
| Running jump, flat | 816 | everyday gaps at most **650** |
| Jump + one air dash | about 1250 | "dash gaps" 900–1050: show off the dash, with a safe way round |
| Jump + two air dashes | about 1600 | secret or expert gaps only, at most 1400 |
| Dash on the ground | 368 sideways | lanes at least **450** wide so a side-dash doesn't hit the wall (about 1.3 `BAY`) |
| Slide | about 1150 in 1.1 s | slide runs under cover 800–1100 long |
| Run speed | 10 m/s (about twice a CoD run) | see contact time below |

## Contact time: the big one

The plan wants duel contact in **4–6 s** (Nuketown pacing). Nuketown gets that at about 5.5 m/s. Firebird runs
**10 m/s and dashes**, so each spawn needs **40–60 m of path** to mid. Alternatively, mid can be reached sooner on
purpose and the 4–6 s target changed (that's a decision for Phoenix after he plays).

Twin Yards today is 33 x 26 m with spawns about 14–18 m from mid. That's roughly **1.5–2 s to contact**. Ways to
get more path without making the place bigger:
- routes through the houses (in the back door, up the stairs, out the balcony),
- the cellar as the long, safe way, not the shortcut,
- angles and cover around mid that make you stop and peek, not run straight through.

Ask Phoenix after the duels: "did the fights start too soon?" If he likes it fast, keep it fast, and change the
contact-time target in [WORLD_PLAN.md](WORLD_PLAN.md).
