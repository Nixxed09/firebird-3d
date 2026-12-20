# Fun board

Audit `audit12201242`: bots played each map and mode, and `tools/fun_signals.py` scored the matches against the bands in [SHOOTER_RESEARCH.md](SHOOTER_RESEARCH.md). Rebuild with `python -I tools/fun_audit.py run`. A flag means a bot found something broken or slow; it doesn't mean the place isn't fun. Scripted bots aim from exact angles and sweep instead of tracking, so accuracy and time-in-sight are judged only in screen-played matches.

**Mixed game builds (3):** other sessions changed the game while this audit ran, so compare places with care. The last column says which build each place was played on; `git log` of engine/Source around the audit time says what changed.

| Place | Mode | Matches | Result | Problems found | Fix in | Game build |
|---|---|---:|---|---|---|---|
| Twin Yards (day) | duel | 2/2 | 3-0 won, 3-0 won | after a tag, finding each other again is too quick or too slow (2/2); the match is too short or too long (2/2); most hits come from a rival you can't see (1/2) | game, map | 05f53c43, 838ada2e |
| Look Room hall | rush | 2/2 | 10-5 won, 10-9 won | the first fight comes too late or too early (2/2); hardly any dashes, slides or jumps (1/2); players get stuck on things (1/2) | map | 97d65cf9 |
| Look Room hall | siege | 2/2 | 16-0 won, 15-0 unfinished | players get stuck on things (1/2); the match didn't finish in time (stalled, stuck or out of bounds) (1/2) | map | 97d65cf9 |
| Skylark | duel | 2/2 | 2-3 lost, 3-0 won | most hits come from a rival you can't see (2/2); the match is too short or too long (2/2); long stretches with nobody to fight (1/2); after a tag, finding each other again is too quick or too slow (1/2); a tag lands seconds after the last one (1/2); hurt within 3 s of coming back (1/2); the first fight comes too late or too early (1/2); players get stuck on things (1/2) | game, map | 05f53c43 |
| Ashgate town | duel | 2/2 | 2-3 lost, 0-3 lost | the first fight comes too late or too early (2/2); players go down too often (2/2); most hits come from a rival you can't see (2/2); the match is too short or too long (2/2) | game, map | 05f53c43 |
| Twin Yards (night) | duel | 2/2 | 3-1 won, 3-1 won | the first fight comes too late or too early (2/2); players get stuck on things (2/2); most hits come from a rival you can't see (2/2); after a tag, finding each other again is too quick or too slow (2/2); the match is too short or too long (1/2); long stretches with nobody to fight (1/2); hurt within 3 s of coming back (1/2) | game, map | 05f53c43 |
| Look Room hall | duel | 2/2 | 3-1 won, 3-2 won | the first fight comes too late or too early (2/2); the match is too short or too long (2/2); after a tag, finding each other again is too quick or too slow (1/2); a tag lands seconds after the last one (1/2); players go down too often (1/2); hurt within 3 s of coming back (1/2) | game, map | 05f53c43 |

## Questions only the family can answer

- Which place do you want to play again first?
- In Duel, should a match be a quick brawl or have time to hunt? (`tools/experiments/twin-pace.json`)
- Was the rival too easy, just right or too hard?

## Twin Yards (day): duel

- `audit12201242-duel-twin-b4` (brawler vs rival skill 4): 3-0 won. seconds 37.9, first_contact_s 6.1, longest_quiet_s 18.0, engaged_share 0.07, stuck_share 0.09, moves_per_min 30.6, deaths_per_min 0.0, spawn_hurts 0, regain_s 18.0, quick_retags 0, hurt_unseen_share 0.0. Look at [frame-26.png](../captures/agent/audit12201242-duel-twin-b4/frame-26.png).
- `audit12201242-duel-twin-m1-retry2` (marksman vs rival skill 1): 3-0 won. seconds 31.5, first_contact_s 6.1, longest_quiet_s 16.5, engaged_share 0.2, stuck_share 0.1, moves_per_min 19.4, deaths_per_min 0.0, spawn_hurts 0, regain_s 16.5, quick_retags 0, hurt_unseen_share 0.75. Look at [frame-26.png](../captures/agent/audit12201242-duel-twin-m1-retry2/frame-26.png).

## Look Room hall: rush

- `audit12201242-rush-hall-m2` (marksman vs rival skill 2): 10-5 won. seconds 23.5, first_contact_s 4.9, longest_quiet_s 4.3, engaged_share 0.56, stuck_share 0.04, moves_per_min 5.2, deaths_per_min 0.0, spawn_hurts 0. Look at [frame-0.png](../captures/agent/audit12201242-rush-hall-m2/frame-0.png).
- `audit12201242-rush-hall-b2` (brawler vs rival skill 2): 10-9 won. seconds 77.3, first_contact_s 4.9, longest_quiet_s 4.3, engaged_share 0.68, stuck_share 0.7, moves_per_min 31.3, deaths_per_min 0.0, spawn_hurts 0. Look at [frame-0.png](../captures/agent/audit12201242-rush-hall-b2/frame-0.png).

## Look Room hall: siege

- `audit12201242-siege-hall-b2` (brawler vs rival skill 2): 16-0 won. seconds 111.1, first_contact_s 5.2, longest_quiet_s 11.7, engaged_share 0.49, stuck_share 0.28, moves_per_min 34.8, deaths_per_min 0.54, spawn_hurts 0. Look at [frame-101.png](../captures/agent/audit12201242-siege-hall-b2/frame-101.png).
- `audit12201242-siege-hall-m2` (marksman vs rival skill 2): 15-0 unfinished. seconds 150.1, first_contact_s 5.2, longest_quiet_s 9.6, engaged_share 0.46, stuck_share 0.06, moves_per_min 12.4, deaths_per_min 1.2, spawn_hurts 0. Look at [frame-251.png](../captures/agent/audit12201242-siege-hall-m2/frame-251.png).

## Skylark: duel

- `audit12201242-duel-skylark-m1` (marksman vs rival skill 1): 2-3 lost. seconds 71.5, first_contact_s 11.8, longest_quiet_s 34.8, engaged_share 0.08, stuck_share 0.03, moves_per_min 6.8, deaths_per_min 2.54, spawn_hurts 1, regain_s 1.6, quick_retags 1, hurt_unseen_share 0.85. Look at [frame-126.png](../captures/agent/audit12201242-duel-skylark-m1/frame-126.png).
- `audit12201242-duel-skylark-b4` (brawler vs rival skill 4): 3-0 won. seconds 54.7, first_contact_s 16.6, longest_quiet_s 16.0, engaged_share 0.09, stuck_share 0.11, moves_per_min 33.2, deaths_per_min 0.0, spawn_hurts 0, regain_s 11.4, quick_retags 0, hurt_unseen_share 1.0. Look at [frame-0.png](../captures/agent/audit12201242-duel-skylark-b4/frame-0.png).

## Ashgate town: duel

- `audit12201242-duel-town-m1` (marksman vs rival skill 1): 2-3 lost. seconds 52.3, first_contact_s 37.8, longest_quiet_s 17.4, engaged_share 0.05, stuck_share 0.03, moves_per_min 8.1, deaths_per_min 3.48, spawn_hurts 0, regain_s 6.7, quick_retags 0, hurt_unseen_share 0.93. Look at [frame-26.png](../captures/agent/audit12201242-duel-town-m1/frame-26.png).
- `audit12201242-duel-town-b4` (brawler vs rival skill 4): 0-3 lost. seconds 20.5, longest_quiet_s 6.6, engaged_share 0.0, stuck_share 0.0, moves_per_min 15.1, deaths_per_min 9.06, spawn_hurts 0, quick_retags 0, hurt_unseen_share 1.0. Look at [frame-26.png](../captures/agent/audit12201242-duel-town-b4/frame-26.png).

## Twin Yards (night): duel

- `audit12201242-duel-night-m1-retry1` (marksman vs rival skill 1): 3-1 won. seconds 40.6, first_contact_s 17.6, longest_quiet_s 11.2, engaged_share 0.08, stuck_share 0.12, moves_per_min 25.5, deaths_per_min 1.5, spawn_hurts 0, regain_s 5.5, quick_retags 0, hurt_unseen_share 1.0. Look at [frame-0.png](../captures/agent/audit12201242-duel-night-m1-retry1/frame-0.png).
- `audit12201242-duel-night-b4-retry1` (brawler vs rival skill 4): 3-1 won. seconds 131.9, first_contact_s 62.3, longest_quiet_s 52.2, engaged_share 0.05, stuck_share 0.12, moves_per_min 39.3, deaths_per_min 0.46, spawn_hurts 1, regain_s 49.8, quick_retags 0, hurt_unseen_share 1.0. Look at [frame-26.png](../captures/agent/audit12201242-duel-night-b4-retry1/frame-26.png).

## Look Room hall: duel

- `audit12201242-duel-hall-m1-retry1` (marksman vs rival skill 1): 3-1 won. seconds 23.4, first_contact_s 0.6, longest_quiet_s 5.7, engaged_share 0.38, stuck_share 0.07, moves_per_min 15.8, deaths_per_min 2.64, spawn_hurts 0, regain_s 1.6, quick_retags 1, hurt_unseen_share 0.36. Look at [frame-26.png](../captures/agent/audit12201242-duel-hall-m1-retry1/frame-26.png).
- `audit12201242-duel-hall-b4-retry1` (brawler vs rival skill 4): 3-2 won. seconds 38.3, first_contact_s 0.6, longest_quiet_s 17.1, engaged_share 0.2, stuck_share 0.07, moves_per_min 28.6, deaths_per_min 3.18, spawn_hurts 1, regain_s 7.6, quick_retags 0, hurt_unseen_share 0.47. Look at [frame-51.png](../captures/agent/audit12201242-duel-hall-b4-retry1/frame-51.png).
