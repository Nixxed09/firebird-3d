# Taste check: teach agents Phoenix's eye, and measure it

Agents judge Firebird's look while Phoenix is away. A judge's verdict only counts once it agrees with him
on pictures he has already rated. This is the look half; the fun half is [the fun check](FUN_CHECK.md).

## The answer key

Phoenix's votes in the GamesOS studio (`ProductOS/GamesOS/projects/firebird-coop/studio/raters/nix/*/ratings.jsonl`,
read only). `python -I tools/taste_check.py key` pairs each vote with its picture in `studio/media` and writes
`captures/taste/key.json` (answers) and `blind.json` (pictures only). Each card falls in a fixed half:
**learn** (rules may be fixed from these) or **test** (never used to fix rules, so its score is honest).

## One round

1. A fresh agent, which has not seen the votes, reads [the rules](TASTE_RULES.md) and the look target, opens every
   picture in `blind.json` and writes `captures/taste/judge-rN.json`: `[{card, grade, why}]`.
2. `python -I tools/taste_check.py score captures/taste/judge-rN.json` prints agreement on keep or cut
   (high and heart against low and no), the exact grade, and each disagreement.
3. Fix rules **only from the learn half's disagreements**, citing the cards. Never copy a single card's answer into a rule.
4. Next round with a new agent. Report the **test** half's number.

## When the judge counts

Keep-or-cut agreement on the test half of **80% or more** (GamesOS AGENT_PLAYBOOK "shadow before gate").
Below that, its verdicts are only suggestions of where to look. Above it, the judge can settle new pictures
and send Phoenix only the ones it is unsure about. When he rates something new, add it to the key and rescore.
A judge that passes on old pictures can still miss on a new kind of picture: his next votes are the real test.

## Log

| Round | Rules | Learn | Test | Note |
|---|---|---|---|---|
| 1 | first draft from his log words | 74% | **70%** | too harsh on blank faces; warm interiors graded high |
| 2 | grade costume over face; line-ups; animal kin; levels against picture C | 90% | **87%** | passes the bar on 23 test cards. Now a little soft on open "wooden doll" faces and busy line-ups, which he rated low |

**Status, 2026-12-19:** round 2 counts. It's a small key (54 pictures, nearly all bad guys plus a few hall views), so
it's trusted for character pictures, not yet for levels or weapons. The next fix to try from the learn half: open but
unrealistic faces (wooden or doll-like) are low, while hidden or masked faces stay high.
