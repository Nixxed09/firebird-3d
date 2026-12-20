# Experiment: twin-pace

**Question.** Should Twin Yards be a fast brawl (respawn 7 m from the middle) or leave time to hunt (11 m)?

**Why ask.** After the respawn spots, a screen-played duel lasted 14 s with 3 s comebacks at 12.8 m (screen-duel-4); before them, bots hunted 20-56 s. Phoenix has to choose the feel; this measures each side.

**Variants.** `near` FB_TWIN_PORCH_X=720 (baseline); `far` FB_TWIN_PORCH_X=1100

Finished matches per variant: near 8, far 7. Rounds alternate the order. Game builds: 1.

Left out: twin-pace-far1-marksman-1 (unfinished).

| Signal | Band | near median (range), in band | far median (range), in band | vs baseline |
|---|---|---|---|---|
| seconds | 120-300 | 32.1 (22.6-82), 0/8 | 26.2 (20.2-43), 0/7 | far -5.9, p≈0.36 |
| first_contact_s | 5-12 | 6.25 (6.1-6.4), 8/8 | 5.2 (5.2-5.2), 7/7 | far -1.05, p≈0.07 |
| regain_s | 6-15 | 12 (4.6-20.1), 2/8 | 4 (2.7-19.4), 2/7 | far -8, p≈0.06 |
| regain_metres | - | 5.7 (2.4-6.9), 8/8 | 6 (4.6-10.9), 7/7 | far +0.3, p≈0.76 |
| longest_quiet_s | ≤20 | 12.75 (5.8-37.8), 6/8 | 8.7 (4.6-13.2), 7/7 | far -4.05, p≈0.13 |
| quick_retags | ≤0 | 0 (0-0), 8/8 | 0 (0-0), 7/7 | far +0, p≈1.00 |
| spawn_hurts | ≤0 | 0 (0-0), 8/8 | 0 (0-1), 5/7 | far +0, p≈1.00 |
| engaged_share | 0.3-0.6 | 0.1 (0.04-0.19), 0/8 | 0.13 (0.1-0.23), 0/7 | far +0.03, p≈0.59 |
| lead_changes | - | 0 (0-2), 8/8 | 0 (0-1), 7/7 | far +0, p≈1.00 |
| stuck_share | ≤0.1 | 0.115 (0.05-0.13), 3/8 | 0.06 (0.05-0.12), 5/7 | far -0.055, p≈0.12 |

p is a permutation test on medians. With 4-8 matches a side, p under 0.1 is a lean worth a family test, not proof. Bands come from docs/SHOOTER_RESEARCH.md and docs/FUN_CHECK.md.

## What bots can't answer

Fast brawl or a short hunt between fights: which one makes Phoenix want a rematch?

## Family check (fill in by hand)

Play each variant at least twice, alternating, and don't say which is which. After each match, ask the post-match questions in docs/SHOOTER_RESEARCH.md (rematch? best moment? worst moment?).

| Who | Variant | Rematch? | Best moment | Worst moment |
|---|---|---|---|---|
|  |  |  |  |  |

**Decision:** _not yet_ (who decided, which variant, why).
