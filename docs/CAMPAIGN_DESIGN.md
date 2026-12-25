# FIREBIRD — Living Port Campaign & Contracts Design Bible

> **Phoenix's Direction (2026-12-17):** Ashgate isn't just a warzone you drop into — **you live here.** It's a bustling 1870–1906 global free-trade port *and* a tight-knit small town at the same time. You wake up in your neighborhood, grocery shop in the Grand Market, grab tea in the Canton Quarter, commute on the pneumatic subway, and hang out with friends. Because so much gold, silk, tea, and old-world brass flows through the port, looters and raiders are always testing the town. You work as a trusted local fixer/deputy on friendly terms with the Sheriff's staff, the Fire Brigade, Harbor Customs, and every guild merchant — and your friends join you for jobs (or are already hanging out with you when trouble breaks out).

This document sits alongside [STORYTELLING_ENHANCEMENT_BIBLE.md](STORYTELLING_ENHANCEMENT_BIBLE.md), [MASTER_NODE_ROADMAP.md](MASTER_NODE_ROADMAP.md), [PRIMITIVES_REFERENCE.md](PRIMITIVES_REFERENCE.md), [ASHGATE_BIOMES_AND_CULTURES.md](ASHGATE_BIOMES_AND_CULTURES.md), [ASHGATE_FACTIONS_AND_WORLD_SCALE.md](ASHGATE_FACTIONS_AND_WORLD_SCALE.md), [WORLD_PLAN.md](WORLD_PLAN.md), [MAP_LOGIC_BIBLE.md](MAP_LOGIC_BIBLE.md), [SETTING_BRIEF.md](SETTING_BRIEF.md), and [STORY_BIBLE.md](STORY_BIBLE.md).

---

## 1. Who You Are & How Co-op Fits Naturally

- **Living Normal in Ashgate:** The hero (Nix / Phoenix / your chosen character from `FBHeroes.cpp`) is a familiar face around town — not a distant chosen one hiding in a temple. People wave from balconies, shopkeepers know your morning order, and you know every alley, cellar hatch, and bridge shortcut before a single shot is fired.
- **Friends on the Clock & Off the Clock (1–4 Player LAN Co-op):**
  - Sometimes you and your friends pick up a paid **Port Contract** together off the Dispatch Board (bank escort, harbor watch, guild rescue).
  - Sometimes you're just hanging out — grabbing groceries in the Market or tea in the Canton Pavilion — when an alarm bell rings and trouble breaks out right in front of you.
- **Small-Town Alliances (Everyone Knows Everyone):**
  - **Sheriff / Marshal Staff (Ashgate Marshal Phoenix & Watch Deputies):** Calls you in when raids hit the Assay Bank, Market Gate, or neighborhood blocks.
  - **Steam Fire Brigade (Captain Vane):** Your friend at the canal pumper station; calls for backup when arsonists torch warehouses or sabotage water sluices.
  - **Harbor Customs & Sky-Mooring Crew:** Needs extra guns on the timber piers and Brass Mooring Spire when pirates hit incoming gold barges or moored airships (*The Skylark*).
  - **Canton Silk & Tea Guild / Market Merchants / Bellwright Odo / Ada Spark / Riley:** Neighbors, friends, and shopkeepers who tip you off, share radio intel, and give you a personal stake in every street.

---

## 2. The 3-Act Campaign Spine: Routine → Conspiracy → The Great Fire

Every campaign mission runs on **slices of the same continuous Ashgate city** (`L_Ashgate` / `ashgate-world.json`), reusing the exact Day/Night shifts and 3 vertical strata (`-1 / 0 / +1`) built for PvP and Siege.

### Act I — Peace & Payroll (*Everyday Port Life*)
- **Tone:** Bright golden mornings, sunlit stone, neighborly radio banter, grounded 1890s free-port action.
- **Play Pattern:** Each contract begins with a **brief calm routine beat** (5–15 seconds of peaceful Ashgate — walking past market stalls, meeting at the Jade Tea Pavilion, checking in at the fountain or customs quay) before the alarm bell rings and raiders strike.
- **The Slow Burn Clue:** The "looters" act strangely disciplined. They ignore loose silver to pry **copper resonance coils and astronomical brass** off the walls, someone already knew the Assay Bank's subway escape gate, and the Canal fire sluices were jammed *before* the first fire started.

### Act II — Follow the Cargo (*Uncovering the Rebuilders*)
- **Tone:** Dusk turning to lantern-lit night; chases drop from sunny streets into Stratum `-1` (`Central Station` & `Bell-Dynamo Vault`).
- **The Reveal:** Following the bank robbers underground exposes the truth from [SETTING_BRIEF.md](SETTING_BRIEF.md): the raiders were hired muscle and distractions. Under the **Overseers** (the Reckoner), the **Rebuilders** have spent weeks mapping Ashgate, stripping its ancient power grid, and sabotaging its water lines so they can burn the entire port in a single night and build plain blocks over the ashes.

### Act III — One Day, One Night (*The Great Fire*)
- **Tone:** Full-city siege across the live True-Earth Sky Clock (`Dawn → Day → Dusk → Night → Morning After`).
- **The Payoff:** Every neighborhood you shopped in, patrolled, and defended in Acts I–II is now under fire at once. The town crews you befriended (Captain Vane's Fire Brigade, Marshal deputies, Odo's bell grid, Riley's scout channel, guild runners) rally with you to retake Ashgate from the West Gate to the **Great Copper Dome** — and climb the Harbor Mooring Spire to take back ***The Skylark*** circling 250 m overhead.

---

## 3. The Five Reusable Port Contract Archetypes

To fix the "every wave asks the same question" problem identified in [REPLAY_DEPTH.md](REPLAY_DEPTH.md), every campaign mission is built from **five replayable objective archetypes** that work both solo and in 1–4 player LAN co-op:

| Archetype | Core Player Verb | Map Design Payoff |
|---|---|---|
| **1. Hostage / Neighbor Rescue** | Breach a locked quarter, isolate angles, clear guards, and hold beside trapped townsfolk (`2.5 s`) to free them. | Rewards CQB angle-slicing, 2nd-story flanking, Brass Ricochet corner shots, and slide-under cuts. |
| **2. Bank / Gold Heist Intercept** | Stop looters & Strippers from hauling gold/coils from vaults to getaway wagons, barges, or subway trains; reclaim dropped/held caches. | Uses multi-lane plazas, arcades, and vertical Stratum `0 → -1` chases. |
| **3. Fire Brigade Assist** | Protect Captain Vane's steam fire-pumper, clear Torchmen/snipers, and unjam canal sluice valves (`3.0 s` holds) so water flows again. | Uses split-height canal bridges, low towpaths (`Z = -400`), and fire-lane rerouting. |
| **4. Raider / Port Convoy Bust** | Break up organized raiders swarming timber piers, market gates, or neighborhood yards; hold contested high ground & chokepoints. | Uses crate lanes, Dash gaps, mooring spires, and Day/Night cover flips. |
| **5. City March / Airship Push** | Push block-by-block through opening gates (`Take Back the Town` / `L_Skylark` deck assault) to a boss climax. | Connects multiple biomes in one continuous escalation. |

---

## 4. Full Campaign Roster (All 7 Districts)

| # | Contract Name | Archetype | Biome / Map | Hour | Story Beat & Routine Hook | Implementation Status |
|---|---|---|---|---|---|---|
| **C1** | **Silk & Smoke** *(Canton Hostage Rescue)* | Hostage Rescue | Canton Lantern Quarter (`L_TownCantonDay`) | Day | Picking up tea & groceries with friends at the Jade Tea Pavilion when raiders slam the Moon-Gate shut and seize 3 neighbors across the Tea House, Apothecary Alley, and Silk Guild Loft. | **Playable Now** (`contract_canton`) |
| **C2** | **The Assay Heist** *(Stop the Bank Robbery)* | Bank Heist Intercept | Ashgate Town Square (`L_Town`) | Day | Checking in by the Square Fountain when alarm bells ring at the Free-Port Assay Bank. Reclaim the North Arcade Vault, intercept looters crossing the Terrace, and stop the West Gate getaway wagon before they slip into the subway. | **Playable Now** (`contract_bank`) |
| **C3** | **Save the Water Line** *(Help the Firefighters)* | Fire Brigade Assist | Venetian Canal & Bridges (`L_TownDusk`) | Dusk | Meeting Captain Vane on the Canal Bridge as Rebuilder Torchmen torch the waterfront and jam 3 canal sluice valves. Fight across the bridges and low towpaths to restore water pressure and drop the Iron Colossus arson crew. | **Playable Now** (`contract_fire`) |
| **C4** | **Harbor Gold Raid** *(Stop the Port Raiders)* | Raider / Port Bust | Harbor Wharf & Mooring Spire (`L_TownHarborDay`) | Day | Helping Harbor Customs check a gold shipment beneath the Brass Mooring Spire when port raiders hit both boat piers. Secure West Pier, East Pier, and the elevated Spire Deck before the Raider Boss cuts the airship tether. | **Playable Now** (`contract_harbor`) |
| **C5** | **Buried Galleries** *(Underground Ant-Kin Breach)* | Subterranean Breach / 3-Way Clash | Central Station Underway (`L_TownSubwayNight`, Stratum `-1`) | Night | Dropping down to the night track trench with Odo as Rebuilder sappers drill into ancient Subterranean Ant-Kin galleries. Seal 3 breaches across the West Platform, South Culvert, and Central Brass Overpass during a live 3-way clash. | **Playable Now** (`contract_antkin`) |
| **C6** | **Neighborhood Watch** *(Home Block Ambush)* | Home Defense / Rescue | Hanseatic Twin Yards (`L_TownTwinNight`) | Dusk → Night | Trouble follows you home to Twin Yards — defend the Sun & Moon houses and flush looters out of the vaulted night cellar. | **Playable Now** (`contract_twin`) |
| **C7** | **One Day, One Night & The Skylark** *(Act III Finale)* | City March → Airship Finale | Whole Town (`L_TownRoad`) → Airship (`L_Skylark`) | Dawn → Night | The Great Fire erupts across every quarter; push from the West Gate to the Great Copper Dome, then board *The Skylark* overhead. | `L_TownRoad` playable (`Take Back the Town`); Skylark campaign link planned |

---

## 5. Pilot Contract Breakdown: *Silk & Smoke* (Canton Hostage Rescue)

Chosen as the #1 playable pilot because it showcases **Ashgate's newest 4K cultural biome** (`L_TownCantonDay`), **everyday small-town life turning instantly into tactical CQB**, and **every signature Firebird move** (angle isolation around the S-bend dogleg, `120 cm` silk-dyer slide-under cuts, `45°` Brass Ricochet corner banks, and 2-story vertical balcony flanks):

1. **Stage 0 — Calm Routine Beat (`MEET AT THE JADE TEA PAVILION`, 0 foes):**  
   You and any co-op friends start on sunlit Silk Lane with zero enemies and warm radio banter (*"PHOENIX: Grabbing tea and groceries before shift — meet me by the Jade Pavilion."*). Reaching the central Octagonal Jade Pavilion triggers the alarm!
2. **Stage 1 — Hostage #1 (`RESCUE HOSTAGE — NW TEA HOUSE BALCONY`):**  
   Raiders trap a neighbor on the 2nd-story balcony of the North-West Jade Tea House (`X = -860, Y = 490, Z = 401`). Fight up either staircase, clear the guards, and hold in the golden rescue ring for `2.5 s` to free them (+25 squad HP & warm lantern flare).
3. **Stage 2 — Hostage #2 (`RESCUE HOSTAGE — SOUTH MOON-GATE ALLEY`):**  
   Slide under the silk-dyer racks (`120 cm`) and flank around the Moon-Gate (`X = 0, Y = -880, Z = 0`) to clear Wardens & Hounds and free the apothecary keeper. Grants **Blessing Pick #1**.
4. **Stage 3 — Hostage #3 (`RESCUE HOSTAGE — SE SILK GUILD LOFT`):**  
   Push across Silk Lane into the South-East Silk Dyers' Guildhouse (`X = 860, Y = -490, Z = 401`), break the Bellkeeper's ward, and free Elder Lin. Grants **Blessing Pick #2** and reveals the Rebuilder clue (*"ELDER LIN: They didn't touch the gold — they took our brass astrolabe!"*).
5. **Stage 4 — Climax (`DEFEAT THE RAIDER CAPTAIN`):**  
   The Raider Foreman's heavy boss (**Forge Titan**) storms Silk Lane to trap your crew inside the quarter. Bring them down together to save the neighborhood!

---

## 6. Architecture & Adding More Contracts

Contracts are data-driven in C++ (`engine/Source/Firebird/Public/FBContract.h` and `Private/FBContract.cpp`), executed by `AFBHall::TickContract()` so every contract automatically gets:
- Full **Solo & 1–4 Player LAN Co-op** support (host-authoritative progression + replicated HUD state + teammate revives),
- **3D-projected engraved brass/gold objective markers** + live hold progress rings (`RESCUING...`, `OPENING VALVE...`, `SECURING VAULT...`, `HOLDING PIER...`),
- **Color-coded town radio dispatches** (`PHOENIX`, `CAPT. VANE`, `RILEY`, `ODO`, `ELDER LIN`, `HARBOR MASTER`),
- **Zero map duplication** — contracts run directly on Ashgate's existing district maps and automatically inherit Day/Night lighting and `RealmSky`.

---

## 7. Living Port Faction Simulation, Grudges, Underground Ant-Kin & Probability-Driven Slices

> **Phoenix's Expansion (2026-12-17):** Every cultural biome in Ashgate has its own layered social ecosystem — honest townsfolk/guilds, lower street crews, and organized syndicates — constantly making deals, sabotaging each other, and holding grudges both *within* their own quarter and *across* quarters. Beneath them live an ancient subterranean Ant-Kin race, and above them the Overseers/Rebuilders manipulate world power struggles. Rather than static scripts, a probability-driven world simulation turns these live tensions into open-world drama confined to balanced fractal slices of Ashgate as you live and work in town.

### 7.1 The Three Social Layers Inside Every Cultural Biome (Zero Stereotypes, Maximum Drama)
Respecting [ASHGATE_BIOMES_AND_CULTURES.md](ASHGATE_BIOMES_AND_CULTURES.md) §1, **no culture is ever "the villain"** — every quarter is a full living society with internal friction:

| Layer | Role in the Quarter | Typical Behavior & Tension |
|---|---|---|
| **1. Honest Guilds & Townsfolk** | Merchants, tea masters, coopers, ferrymen, firemen, harbor workers, bellwrights | Your neighbors and friends. Run the port, tip you off early, open safe doors/shutters, and depend on the Watch and Fire Brigade. |
| **2. Street Crews (Lower Gangs)** | Local runners, dock toughs, alley lookouts, opportunistic looters | Fast, territorial, impulsive. Skim cargo wagons, clash with rival street crews over alleys, resent both the Watch *and* their own syndicate bosses — and sometimes scatter or switch sides when fires threaten their own families. |
| **3. Syndicates (Organized Crime & Corrupt Brokers)** | Smuggling rings, protection rackets, black-market auctioneers, crooked customs bosses | Strategic, wealthy, long memories. Strike temporary cross-quarter truces (e.g., Harbor smugglers paying Canal barge crews), double-cross partners over gold shipments, bribe officials, and hold **persistent grudges** against anyone who costs them a score. |

### 7.2 Intra-Cultural & Cross-Cultural Dynamics (Personal Webs in a Small Port Town)
Because Ashgate is **both a global port and a small town**, faction politics are always personal:
- **Within a Quarter (Internal Friction):** Young street crews challenge old-guard syndicate bosses; honest guild elders refuse "protection" rackets; a beloved firefighter's or merchant's relative gets tangled up in a debt to a local crew.
- **Across Quarters (Deals, Sabotage & Turf Wars):**
  - *Deals:* Harbor dock syndicates cut deals with Venetian Canal barge bosses to move untaxed bullion at Dusk, or pay Hanseatic cooperage cellarmen to hide contraband inside barrels.
  - *Sabotage:* A rival syndicate tips off Marshal Phoenix about a competitor's shipment — or jams a rival pier's crane right before a gold barge docks — turning a normal security shift into a **3-way firefight** where rival crews shoot at *each other* as well as the Watch!
  - *Grudges:* If you bust a crew's bank heist in `Town Square` during the Day, their boss remembers — raising the probability of a retaliatory ambush near your home block (`Twin Yards`) or a hostage grab in `Canton Quarter` at Dusk/Night.

### 7.3 True-Earth Power Struggles & The Underground Ant-Kin (`Stratum -1` & Deeper)
- **Above — Struggles for World Power (Overseers & Rebuilders):**  
  In Firebird's 1870–1906 True-Earth fiction, global power brokers (**the Overseers**) and their street order (**the Rebuilders**) weaponize port-city chaos. They secretly arm rival syndicates, fund corrupt brokers, stoke cross-quarter grudges, and hire desperate street crews as cover — keeping the town divided until the Great Fire lets them strip Ashgate's old-world bell grid and dynamo vaults unopposed.
- **Below — The Subterranean Ant-Kin (Buried-World Keepers):**  
  Deep below `Central Station` and the `Bell-Dynamo Vault` (extending True-Earth's **Buried Grades / S5 & S8** and ancient Old-Earth legends of subterranean shelter-builders who saved humanity through past resets) live the **Ant-Kin** — an industrious, tunnel-carving underground people with amber-lit stone galleries and strict territorial laws.
  - **Surface-Underground Friction:** Surface syndicates dig cellar smugglers' tunnels into Ant-Kin vaults looking for old-world metals; Rebuilder sappers drill downward to hijack their geothermal/aether conduits.
  - **Dynamic Alliance / Hostility:** The Ant-Kin remember how the surface treats their tunnels. Stop Rebuilder sappers or smugglers from breaching their subterranean seals and they may **unbar hidden underground bypasses** for you when the surface burns; raid their chambers and they **seal grates and swarm Stratum `-1` culverts** against both raiders and Watch alike!

### 7.4 Probability-Driven Open-World Slices (Living Simulation → Balanced FPS Levels)
To make Ashgate feel like an **alive, unscripted open world** while preserving **60 FPS and crisp CS/CoD/Quake tactical balance**, the city runs a lightweight deterministic **World Drama Director** (living alongside `ashgate-world.json` so all GamesOS network games can share it):

```text
[WORLD STATE]
  • RealmSky Clock (Dawn / Day / Dusk / Night / Outer Dome)
  • District Heat, Gold/Cargo Traffic & Water/Lantern Integrity
  • Faction Pairwise Matrix: Trust / Deal / Sabotage / Grudge (-100..+100)
  • Ant-Kin Tunnel Seal State & Rebuilder Arson Readiness
  • Player Relationships & Past Contract Outcomes (FFBMatchMarks)
        |
        v  (Weighted Probability Roll per Shift / District Walk)
[EMERGENT INCIDENT]
  e.g. "Harbor Gold Barge Arrived + High Syndicate Greed + Dusk"
       -> Bank/Pier Heist OR 3-Way Turf Sabotage OR Fire Brigade Emergency
        |
        v  (Automatic Seam Solver — WORLD_PLAN.md §6)
[CONFINED FRACTAL PLAY SLICE]
  • Opens the 1-3 connected districts + strata (-1 / 0 / +1) needed for the drama
  • Physically seals outer seams with wagons, barricades & peek-through portcullises
  • Spawns the exact factions involved (and their rivalries!) + live town radio calls
        |
        v  (Outcome Writes Back to World State!)
[RIPPLE CONSEQUENCES]
  • Grudges shift, alliances strengthen, lanterns stay relit, water mains stay open,
    and tomorrow's routine walk carries the real aftermath of yesterday's fight.
```

### 7.5 Phased Implementation Roadmap for the Living Sim
1. **Phase A — Shipped (`FBContract.h/.cpp`):** Data-driven **Port Contracts** engine with **5 playable solo/co-op contracts** across Canton, Town Square, Venetian Canal, Harbor Wharf, and Central Station Underway (`Buried Galleries: Ant-Kin Breach`), verified live via `-Scenario contract` (`all_ok: true`).
2. **Phase B — V1 Shipped (`FBWorldDrama.h/.cpp` + `ashgate-factions.json`):** Loads all 10 `pairwise_relations` + `subterranean_faction.starting_mood`, rolls probability-driven **`HOT • 3-WAY TURF WAR`** dispatches & telegraph headlines on the Dispatch Board (with `ROLL NEXT SHIFT`), and ripples contract outcomes back into Trust, Grudge, Water Pressure, Fire Risk, and Ant-Kin Mood. *(Next: disk persistence + LAN replication + `FBState:` building-fire hooks.)*
3. **Phase C — V1 Shipped (`Hollow.h/.cpp` + `EmberProjectile.cpp`):** Replicated `EFBFaction` (`Rebuilder`, `StreetCrew`, `Syndicate`, `AntKin`) with distinct dyed period/Old-Earth coats and live 3-way rival combat (`NearestRival()` / `ThrowAtActor()` / `IsRivalOf()`). *(Next: 8-quarter faction expansion, shootable Treaty-Lantern truce breakers, and a sculpted Ant-Kin skeletal mesh in Blender.)*

