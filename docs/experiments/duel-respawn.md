# Experiment: duel-respawn

**Question.** Should a duel respawn keep at least 15 m from the rival (Quake/Halo's furthest half) instead of 9 m?

**Why ask.** Treyarch counts a respawn as bad if you're hurt within 3 s; ab2-with-brawler-4 had two. Research: docs/SHOOTER_RESEARCH.md lesson 2.

**Variants.** `m9` FB_DUEL_RESPAWN_MIN_CM=900 (baseline); `m15` FB_DUEL_RESPAWN_MIN_CM=1500

Finished matches per variant: m9 8, m15 8. Rounds alternate the order. Game builds: 1.

| Signal | Band | m9 median (range), in band | m15 median (range), in band | vs baseline |
|---|---|---|---|---|
| spawn_hurts | ≤0 | 0 (0-2), 7/8 | 0 (0-2), 7/8 | m15 +0, p≈1.00 |
| quick_retags | ≤0 | 0 (0-1), 7/8 | 0 (0-0), 8/8 | m15 +0, p≈1.00 |
| regain_s | 6-15 | 6.9 (4.3-14.7), 6/8 | 8.75 (5.4-18.7), 5/8 | m15 +1.85, p≈0.51 |
| regain_metres | - | 7.45 (2.4-10), 8/8 | 4.35 (2-7.2), 8/8 | m15 -3.1, p≈0.14 |
| longest_quiet_s | ≤20 | 10.95 (6.9-27), 6/8 | 11.7 (6.9-19.5), 8/8 | m15 +0.75, p≈0.91 |
| seconds | 120-300 | 36.35 (22.6-59.8), 0/8 | 42.15 (24.9-61.9), 0/8 | m15 +5.8, p≈0.66 |
| stuck_share | ≤0.1 | 0.1 (0.05-0.16), 4/8 | 0.095 (0.06-0.12), 5/8 | m15 -0.005, p≈1.00 |

p is a permutation test on medians. With 4-8 matches a side, p under 0.1 is a lean worth a family test, not proof. Bands come from docs/SHOOTER_RESEARCH.md and docs/FUN_CHECK.md.

## What bots can't answer

Does coming back further away feel fairer, or just like more walking?

## Family check (fill in by hand)

Play each variant at least twice, alternating, and don't say which is which. After each match, ask the post-match questions in docs/SHOOTER_RESEARCH.md (rematch? best moment? worst moment?).

| Who | Variant | Rematch? | Best moment | Worst moment |
|---|---|---|---|---|
|  |  |  |  |  |

**Decision:** _not yet_ (who decided, which variant, why).
