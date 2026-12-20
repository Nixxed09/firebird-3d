# What other shooters learned, and the targets we test against

Research done 2026-12-20 for Firebird duels (1v1 and 2v2, first to 3 tags, six-shot revolver,
about 5 body hits to down). It feeds the bands in `tools/fun_signals.py` and the experiment
reports in `docs/experiments/`. How to run a test: the end of this page.

Labels: **dev** = a number or statement from the studio, **study** = published research,
**rule** = community rule of thumb, **ours** = our own estimate. Many numbers we'd want
(seconds between fights, respawn distance in metres, bot curves for kids) are **not published
by anyone**. Those bands are ours, made to be tested, not industry fact.

## The lessons that matter for Firebird

1. **Fights come in waves, not a flat line.** Valve built Left 4 Dead's pacing on Counter-Strike's:
   build up, peak, fade, relax. "Constant, unchanging combat is fatiguing; long periods of
   inactivity are boring." Bungie called Halo "30 seconds of fun, over and over." (dev:
   [Booth, Valve 2009](https://cdn.fastly.steamstatic.com/apps/valve/2009/ai_systems_of_l4d_mike_booth.pdf);
   [Griesemer](https://www.engadget.com/2011-07-14-half-minute-halo-an-interview-with-jaime-griesemer.html))
2. **A bad spawn is one where you're hurt within 3 seconds.** Treyarch counts these and keeps them
   near zero: never "run miles", never "dropped into harm's way". Bad spawns got Call of Duty maps
   pulled. Quake 3 drops occupied spawns and picks at random from the furthest half. Halo pushes
   spawns away from fresh deaths and nearby enemies. (dev:
   [Treyarch](https://mp1st.com/news/treyarch-game-design-director-details-black-ops-2-spawn-system-and-the-3-second-rule),
   [Quake 3 source](https://github.com/id-Software/Quake-III-Arena/blob/master/code/game/g_client.c);
   rule: [Halo 3 spawns](https://halo.bungie.org/misc/fyrewulff_spawnsystem))
3. **Low cover beats tall cover.** Epic: tall walls limit fights to their ends; low cover keeps
   flanks visible. Naughty Dog's heights are low cover 1.0-1.25 m and tall cover 1.75 m or more.
   Cover whose top sits just under eye height (about 1.35-1.55 m here) shows only a head, which is
   why Modern Warfare lowered a crate on Crash. Our crates are now 1.0 m. (dev:
   [Level Design Book, cover](https://book.leveldesignbook.com/process/combat/cover))
4. **Players hate deaths they can't explain.** Riot built 128-tick servers and measured peeker's
   advantage (40-70 ms against about 250 ms human reaction) because "deaths that look wrong" drive
   players away. Blizzard reworked its kill cam for the same reason. (dev:
   [Riot](https://playvalorant.com/en-us/news/game-updates/04-on-peeker-s-advantage-ranked),
   [Riot netcode](https://www.riotgames.com/en/news/peeking-valorants-netcode))
5. **Slower time-to-kill gives movement room to matter.** Call of Duty kills in 0.1-0.3 s. MW3
   raised health to slow that, and Apex reverted an armor cut because players loved its long fights.
   Battlefield V's faster TTK for new players was reverted: "Clearly we didn't get it right." Phoenix's
   movement is the heart of Firebird, so fights should last long enough for a dash or slide to save
   you. (dev/press: [Charlie Intel](https://charlieintel.com/call-of-duty/modern-warfare-3-increases-health-for-slower-ttk-than-mw2-266568),
   [PC Gamer](https://www.pcgamer.com/apex-legends-armor-nerf-has-been-reverted),
   [GameSpot](https://www.gamespot.com/articles/battlefield-5-backtracks-on-controversial-time-to-/1100-6463966/))
6. **Fair bots react like people and miss their first shot.** In Laird's Quake bot study, the bot
   with a 0.1 s decision time read as human, while the perfect-aim bot read as *less* human. Bots
   gave themselves away by turning faster than people. Halo 3: "the most important thing about AI
   accuracy is how the firing parameters blend from inaccurate to accurate." BioShock, Assassin's
   Creed and Uncharted make the first shot miss as a warning. PUBG toned down bots players called
   terrifying. Fortnite and Halo Infinite start new players against weak bots and step up as they
   win. (study: [Laird 2001](https://www.qrg.northwestern.edu/Resources/aigames.org/2001/Laird.pdf);
   dev: [Halo 3 AI](https://learn.microsoft.com/en-us/halo-master-chief-collection/h3/ai/difficultylevels),
   [Halo Infinite bots](https://kotaku.com/why-halo-infinite-s-bots-act-so-much-like-people-1847511140))
7. **Feedback should be clear, not loud.** Too little "juice" and too much both make games feel
   worse. One clear hit sound, a hitmarker and a short stop on the downing shot work well.
   (study: [Kao et al., CHI 2024](https://spiral.imperial.ac.uk/entities/publication/253c32f5-d124-4a23-88b5-9aaaf114608d))
8. **Change one thing at a time, and let feel overrule numbers.** Bungie moved Halo 3's sniper rifle
   from 0.5 s to 0.7 s between shots because it *felt* too strong up close. Epic warns designers
   against misreading heatmaps and falling in love with a layout. Valorant changed one system at a
   time so players didn't have to relearn. Big untested global changes are the ones that get
   reverted. (dev: [Game Developer](https://gamedeveloper.com/design/video-0-2-seconds-to-balancing-i-halo-3-i-s-sniper-rifle),
   [Engadget, Gears 3](https://www.engadget.com/2014-08-11-gears-dev-hard-data-human-wisdom-both-vital-to-fine-tuning-gam.html))
9. **Kids rate everything high, so ask them to compare.** The Fun Toolkit's Smileyometer and
   "Again-Again" (would you do it again: yes, maybe, no) are made for children. Over 40% of younger
   children give everything the same top score, so asking which of two versions was more fun says
   more than any single score. About 5 testers find most problems: fix them, then test again.
   (study: [Fun Toolkit](https://experience.aalto.fi/fun-toolkit/),
   [Read & Horton 2025](https://clok.uclan.ac.uk/54967/1/54967%20Read%20%26%20Horton%20VOR.pdf);
   rule: [Bromley](https://gamesuserresearch.com/how-many-players-do-i-need-for-a-playtest/))
10. **Reset health between rounds in a duel.** Carrying damage over hands the next fight to whoever
    is already ahead. Overwatch added out-of-combat regen to cut frustration, then trimmed it when
    healing went too far. In Firebird today, health carries over between tags: Claude's first
    duel went into tag 3 on 50 of 110. (dev: [Overwatch 2 patch notes](https://overwatch.blizzard.com/en-us/news/patch-notes/live/2024/02); ours)

## Targets (`tools/fun_signals.py` checks these)

| Signal | Band | Basis |
|---|---|---|
| First sight of the rival | 5-12 s | ours, from "breather but no hunt" (dev, qualitative) and a ~6 s cross |
| Longest stretch with no contact | 20 s or less (alarm at 30) | ours, anchored on Valve's pacing |
| Back in sight after a tag (`regain_s`) | 6-15 s | ours, between Treyarch's 3 s and "running miles" |
| Hurt within 3 s of coming back (`spawn_hurts`) | 0 | dev (Treyarch's bad-spawn rule) |
| Tag within 3 s of the last (`quick_retags`) | 0 | ours, same idea from the killer's side |
| Share of time the rival is in sight | 0.30-0.60 | ours (thin). Scripted bots read low: they don't track |
| Hit accuracy | 0.35-0.60 | ours. Scripted bots aim from exact angles and read near 1.0 |
| Hits from a rival not in sight | under half | ours. Riot's aim is 80%+ of deaths explained; samples miss quick peeks |
| Stuck share | 10% or less | ours |
| Match length, first to 3 | 120-300 s | ours, from 1:30 Wingman rounds and 3-minute test sessions |

**Match length is the biggest gap.** Twin Yards duels run 14-100 s, well under the band. That
points at three dials: respawn distance (the `twin-pace` experiment), tags to win, and health
reset or TTK. Which one to turn is a taste question for Phoenix.

## Not measured yet

- Respawn distance from the killer. Quake and Halo suggest the furthest half and 15 m or more on a
  map our size. Firebird's duel picker keeps 9 m and scores up to 22 m.
- Revolver time-to-kill. Suggested 1.0-1.6 s with perfect aim (0.25-0.4 s between shots), with
  2-3.5 s typical in real fights.
- Rival reaction and aim. Suggested easy 0.5-0.7 s with the first shot missing; medium 0.3-0.4 s
  with aim tightening over about 1 s; hard 0.22-0.28 s and never under 0.2 s. Unlock hard after
  the player beats medium.

## Making a choice: the research and test loop

1. **Name the question and the dial.** One change at a time (lesson 8). Add the dial to the map
   builder as an environment setting, for example `FB_TWIN_PORCH_X`, and list it in `DIALS` in
   `tools/experiment.py`.
2. **Write a spec** in `tools/experiments/`: the question, the variants, the baseline, the signals
   to watch, and the taste question bots can't answer. See `twin-pace.json`.
3. **Run it:** `python -I tools/experiment.py run tools/experiments/<name>.json`. It holds off
   game rebuilds, builds each variant, and plays four-match bot panels with the order alternating
   each round. Then it puts the committed map back and writes `docs/experiments/<name>.md`.
4. **Read the bot half.** Bands, medians, ranges and a permutation p. With 4-8 matches a side,
   p under 0.1 is a lean worth a family test. Mixed game builds void the comparison, and the
   report says so.
5. **Have one agent play each variant from the screen** (`docs/AGENT_PLAY.md`), with a rematch
   vote and a best and worst moment.
6. **Family check.** Play each variant twice, alternating, without saying which is which. After
   each match ask:
   1. How fun was that? (five faces, from awful to brilliant)
   2. Play again right now? (yes, maybe, no)
   3. When you got tagged, did you see who did it? (always, sometimes, never)
   4. Was the rival too easy, just right, or too hard?
   5. A or B, which was more fun?

   Fill in the table at the end of the report and write the decision there: who decided,
   which variant, and why. Phoenix's taste decides. The bots only make sure nothing is broken
   and that the choice is clear.
