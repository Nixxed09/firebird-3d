# Experiment: duel-rules

**Question.** Which duel rules make a match last long enough to be fun: today's (classic), first to 5 (longer), health refills on a tag (fresh), or 70% damage (slower)?

**Why ask.** Every bot and screen duel so far ran 20-60 s; comparable modes run 2-5 min (docs/SHOOTER_RESEARCH.md). Moving spawns didn't change that (twin-pace, duel-respawn), so the rules are the lever.

**Variants.** `classic` FB_DUEL_RULES=classic (baseline); `longer` FB_DUEL_RULES=longer; `fresh` FB_DUEL_RULES=fresh; `slower` FB_DUEL_RULES=slower

Finished matches per variant: classic 4, longer 4, fresh 1, slower 0. Rounds alternate the order. Game builds: 1.

Left out: duel-rules-fresh1-brawler-4 (only 0 observations), duel-rules-fresh1-marksman-1 (only 0 observations), duel-rules-fresh1-marksman-4 (only 0 observations), duel-rules-slower1-brawler-1 (only 0 observations), duel-rules-slower1-brawler-4 (only 0 observations), duel-rules-slower1-marksman-1 (only 0 observations), duel-rules-slower1-marksman-4 (only 0 observations).

| Signal | Band | classic median (range), in band | longer median (range), in band | fresh median (range), in band | slower median (range), in band | vs baseline |
|---|---|---|---|---|---|---|
| seconds | 120-300 | 44.45 (39.9-65.2), 0/4 | 63.15 (36.9-129.3), 1/4 | 24.6 (24.6-24.6), 0/1 | none | longer +18.7, p≈0.31; fresh -19.9 |
| lead_changes | - | 0 (0-0), 4/4 | 0 (0-0), 4/4 | 0 (0-0), 1/1 | none | longer +0, p≈1.00; fresh +0 |
| regain_s | 6-15 | 17.55 (4.3-45), 1/4 | 8.4 (2.4-11.4), 3/4 | 13.2 (13.2-13.2), 1/1 | none | longer -9.15, p≈0.36; fresh -4.35 |
| longest_quiet_s | ≤20 | 25.65 (7.5-45), 1/4 | 19.65 (13.2-49.2), 2/4 | 13.2 (13.2-13.2), 1/1 | none | longer -6, p≈0.72; fresh -12.4 |
| deaths_per_min | ≤3 | 0.62 (0-1.53), 4/4 | 0 (0-1), 4/4 | 0 (0-0), 1/1 | none | longer -0.62, p≈0.43; fresh -0.62 |
| quick_retags | ≤0 | 0 (0-0), 4/4 | 0 (0-0), 4/4 | 0 (0-0), 1/1 | none | longer +0, p≈1.00; fresh +0 |
| spawn_hurts | ≤0 | 0 (0-0), 4/4 | 0 (0-0), 4/4 | 0 (0-0), 1/1 | none | longer +0, p≈1.00; fresh +0 |
| engaged_share | 0.3-0.6 | 0.08 (0.05-0.1), 0/4 | 0.11 (0.06-0.19), 0/4 | 0.1 (0.1-0.1), 0/1 | none | longer +0.03, p≈0.33; fresh +0.02 |

p is a permutation test on medians. With 4-8 matches a side, p under 0.1 is a lean worth a family test, not proof. Bands come from docs/SHOOTER_RESEARCH.md and docs/FUN_CHECK.md.

## What bots can't answer

Family, blind: play a duel, press V on the end screen, play again. Which letter would you rather play next time, and was either one too long or too short?

## Family check (fill in by hand)

Play each variant at least twice, alternating, and don't say which is which. After each match, ask the post-match questions in docs/SHOOTER_RESEARCH.md (rematch? best moment? worst moment?).

| Who | Variant | Rematch? | Best moment | Worst moment |
|---|---|---|---|---|
|  |  |  |  |  |

**Decision:** _not yet_ (who decided, which variant, why).
