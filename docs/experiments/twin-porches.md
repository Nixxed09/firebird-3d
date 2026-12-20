# Experiment: twin-porches

**Question.** Do respawn spots nearer the middle of Twin Yards cut the long walk back after a tag without dropping players on top of the rival?

**Why ask.** Agent duels went 20-56 s without contact after a tag (docs/FUN_CHECK.md, 2026-12-20).

**Variants.** `without` FB_TWIN_NO_PORCHES=1 (baseline); `with` builder defaults

Finished matches per variant: without 4, with 4. Rounds alternate the order. Game builds: 3 (mixed: treat every difference below as void).

| Signal | Band | without median (range), in band | with median (range), in band | vs baseline |
|---|---|---|---|---|
| longest_quiet_s | ≤20 | 17.25 (6.6-56.4), 2/4 | 12.15 (6.6-16.5), 4/4 | with -5.1, p≈0.57 |
| regain_s | 6-15 | 11.8 (6.6-14.1), 4/4 | 12.2 (6.6-15.4), 2/4 | with +0.4, p≈0.89 |
| regain_metres | - | 5.2 (3.1-9.3), 4/4 | 4.15 (2.5-9.4), 4/4 | with -1.05, p≈0.71 |
| quick_retags | ≤0 | 0 (0-0), 4/4 | 0 (0-0), 4/4 | with +0, p≈1.00 |
| engaged_share | 0.3-0.6 | 0.07 (0.04-0.17), 0/4 | 0.11 (0.05-0.22), 0/4 | with +0.04, p≈0.57 |
| stuck_share | ≤0.1 | 0.075 (0.05-0.13), 3/4 | 0.075 (0.06-0.08), 4/4 | with +0, p≈1.00 |
| seconds | 120-300 | 57.45 (19.6-101.3), 0/4 | 41.95 (20.8-60.1), 0/4 | with -15.5, p≈0.57 |

p is a permutation test on medians. With 4-8 matches a side, p under 0.1 is a lean worth a family test, not proof. Bands come from docs/SHOOTER_RESEARCH.md and docs/FUN_CHECK.md.

## What bots can't answer

Does coming back closer to the fight feel better, or does it take away the hunt?

## Family check (fill in by hand)

Play each variant at least twice, alternating, and don't say which is which. After each match, ask the post-match questions in docs/SHOOTER_RESEARCH.md (rematch? best moment? worst moment?).

| Who | Variant | Rematch? | Best moment | Worst moment |
|---|---|---|---|---|
|  |  |  |  |  |

**Decision:** _not yet_ (who decided, which variant, why).
