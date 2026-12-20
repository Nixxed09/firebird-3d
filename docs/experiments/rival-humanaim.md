# Experiment: rival-humanaim

**Question.** Does a duel rival that reacts by skill (0.65/0.45/0.35/0.25 s), settles its aim over about a second and turns at human speed play fairer than the old instant snap?

**Why ask.** Screen duels called the rival a turret; bots read as bots mainly because they turn faster than people (docs/SHOOTER_RESEARCH.md lesson 2).

**Variants.** `old` FB_RIVAL_HUMANAIM=0 (baseline); `human` builder defaults

Finished matches per variant: old 8, human 8. Rounds alternate the order. Game builds: 2 (mixed: treat every difference below as void).

| Signal | Band | old median (range), in band | human median (range), in band | vs baseline |
|---|---|---|---|---|
| deaths_per_min | ≤3 | 0 (0-1.88), 8/8 | 1.765 (0-4.48), 6/8 | human +1.76, p≈0.10 |
| hurts | - | 3 (0-11), 8/8 | 5.5 (4-21), 8/8 | human +2.5, p≈0.28 |
| hurt_unseen_share | ≤0.5 | 0.33 (0-1), 6/7 | 0.62 (0.11-0.8), 3/8 | human +0.29, p≈0.19 |
| margin | - | 3 (1-3), 8/8 | 2 (1-3), 8/8 | human -1, p≈0.31 |
| lead_changes | - | 0 (0-0), 8/8 | 0 (0-2), 8/8 | human +0, p≈1.00 |
| seconds | 120-300 | 36.3 (20.8-103.2), 0/8 | 42.8 (27.4-87.7), 0/8 | human +6.5, p≈0.46 |
| first_contact_s | 5-12 | 6.1 (6.1-6.1), 8/8 | 6.25 (6.1-6.4), 8/8 | human +0.15, p≈0.08 |

p is a permutation test on medians. With 4-8 matches a side, p under 0.1 is a lean worth a family test, not proof. Bands come from docs/SHOOTER_RESEARCH.md and docs/FUN_CHECK.md.

## What bots can't answer

Does the rival feel like a person you can outplay, or like a turret?

## Family check (fill in by hand)

Play each variant at least twice, alternating, and don't say which is which. After each match, ask the post-match questions in docs/SHOOTER_RESEARCH.md (rematch? best moment? worst moment?).

| Who | Variant | Rematch? | Best moment | Worst moment |
|---|---|---|---|---|
|  |  |  |  |  |

**Decision:** _not yet_ (who decided, which variant, why).

## Reading (2026-12-20, "Firebird enemy AI and hitboxes")

The two builds split by round, not by variant (round 1 on 0a490b6e, round 2 on 97111ccc), so each round
compares like with like. Both rounds lean the same way: the human-aim rival is **harder, not fairer**. It
lands more hits (median 5.5 vs 3), the agents die more (1.8 vs 0 a minute), and it took the only lost match
(marksman vs skill 4, 1-3). Hurts from an unseen rival also rose (0.62 vs 0.33). The likely cause is that
the easy rivals now answer in 0.65 s where they used to wait about 1.3 s. So the switch is **off by
default** (`FB_RIVAL_HUMANAIM=1` turns it on), and the next try should keep the human aim settle and turn
rate but keep the slower easy reactions.
