# FIREBIRD — Fire & Rebuilding Lifecycle + Master Node Roadmap

> **Purpose:** The single birds-eye blueprint showing **where Ashgate is going**, **how Fire & Rebuilding physically drive the story and map routes**, and **the exact dependency nodes we must nail in order** so every system—Sky Clock, Map Logic, Cultural Biomes, Factions/Gangs, Ant-Kin, Port Contracts, and Fire/Rebuilding—locks together into one 4.5-star game.
>
> **Unifies:** [WORLD_PLAN.md](WORLD_PLAN.md) · [MAP_LOGIC_BIBLE.md](MAP_LOGIC_BIBLE.md) · [ASHGATE_BIOMES_AND_CULTURES.md](ASHGATE_BIOMES_AND_CULTURES.md) · [ASHGATE_FACTIONS_AND_WORLD_SCALE.md](ASHGATE_FACTIONS_AND_WORLD_SCALE.md) · [CAMPAIGN_DESIGN.md](CAMPAIGN_DESIGN.md) · [PRIMITIVES_REFERENCE.md](PRIMITIVES_REFERENCE.md) · [QUALITY_TRACKS.md](QUALITY_TRACKS.md) · [REBOOT_PLAN.md](REBOOT_PLAN.md).

---

## 1. The Fourth Living Force: Fire, Wall Stories & Rebuilding

Ashgate is driven by **four interlocking world simulations** operating on the exact same city coordinates:
1. **Sky Clock (`RealmSky`)** — Dawn / Day / Dusk / Night / Outer Domes (light, stalls, barges, trains, lanterns).
2. **Faction & World Drama (`ashgate-factions.json`)** — 8 Cultural Quarters × Lower Street Gangs, Organized Syndicates, Noble Houses, Civic Allies & Subterranean Ant-Kin.
3. **Port Contracts (`FBContract`)** — Calm routine life turning into Hostage Rescues, Bank Heists, Fire Brigade Assists, Port Raids, and City Marches.
4. **Fire & Rebuilding Lifecycle (`ashgate-fire-states.json`)** — Fires happen **for real story reasons**, physically **reroute the map**, leave **forensic wall stories**, and trigger **two opposite forms of Rebuilding** depending on who won the block!

### 1.1 Fires Happen For Reasons (Never Random Wallpaper)
Every fire node in Ashgate has an explicit **story cause** tied to the Faction Matrix and Contracts:

| Fire Cause | Who Lit It & Why | Immediate Gameplay / Map Effect |
|---|---|---|
| **1. Rebuilder Cover-Arson** | Rebuilder Torchmen ignite a guildhouse or customs office to hide Strippers prying out resonance bells, brass astrolabes, or copper coils. | Roaring flame curtains seal ground front arches; players must flank via 2nd-story windows, cellars, or `120 cm` slide-under cuts. |
| **2. Syndicate Grudge Arson** | Rival mobs (or Rebuilders wearing stolen rival coats!) torch a competitor's cargo barge, silk warehouse, or brewery yard. | Triggers **3-way infighting** between Street Gangs, Syndicates, and the Watch; burning wagons split main lanes into angled CQB pockets. |
| **3. Water-Sluice Sabotage** | Rebuilder Sappers jam Captain Vane's canal water valves or fire-hydrant mains, turning a small shop blaze into a roof-to-roof conflagration. | Unjamming sluice valves (`3.0 s` hold) physically extinguishes flame walls and re-opens shortcut arches mid-fight! |
| **4. Chaos / Industrial Spark** | Overturned dock lantern, coal-yard flare, or blown mercury cask during a shootout. | Dynamic mid-fight hazard that collapses overhanging awnings or roof beams into new diagonal ramps. |

### 1.2 The Four-Phase Building & Street Lifecycle (`FBState:`)
Every major landmark building or street block in Ashgate is a **4-state spatial node** (`FBState:intact`, `FBState:burning`, `FBState:charred`, `FBState:rebuilt_plain`, `FBState:restored_guild`) extending our proven zero-reload `FBHour:` tag system:

```text
  [PHASE 0: INTACT]
   Rich cultural craft (Fachwerk / Canton Lacquer / Venetian Stucco / Harbor Brick)
   Open storefronts, clean street lanes, intact bells & lanterns
         |
         |  <-- Story Fire Trigger (Cover-Arson / Grudge / Sluice Sabotage)
         v
  [PHASE 1: BURNING]
   • Flame curtains SEAL ground doors & arcades (can't walk through without water!)
   • Collapsing roof timbers drop NEW diagonal ramps up to 2nd-story windows
   • Smoke cuts 45m sniper lanes into tense 12m CQB; firelight backlights silhouettes
         |
         |  <-- Fire Burns Out or Captain Vane's Fire Brigade Extinguishes It
         v
  [PHASE 2: CHARRED / MORNING AFTER — "THE WALLS TELL THE STORY"]
   • Scorch V-patterns on masonry point straight to the arson oil-flask origin
   • Empty pry-marked stone niches show where Rebuilder Strippers stole the bell/coil
   • Burned-through brick partition walls open NEW permanent sightline & flank holes
   • Reckoner chalk survey marks ("LOT 14 — CLEARED") & neighbor chalk rescue arrows
         |
         +---------------------------+---------------------------+
         | (Rebuilders Claimed Block)|  (You & Neighbors Saved It)|
         v                           v
  [PHASE 3A: REBUILT PLAIN]          [PHASE 3B: RESTORED GUILD]
   • Stark plain brick/concrete       • Patched carved cultural stone &
     built OVER charred old arches      gleaming fresh brass tie-braces
   • Climbable timber scaffolding     • Relit golden street lanterns +
     & plank catwalks (Rust feel!)      reinforced fire-hydrant cover
   • Old ground arches buried 1       • Old bells ring again; guild opens
     floor deep -> NEW Stratum -1       a secret friendly shortcut door!
     Buried-City tunnel access!
```

**Why Phase 3A (`Rebuilt_Plain`) is True-Earth Magic:**
When the Rebuilders win a block and build plain utilitarian walls *on top* of the burned old-world stone, the player **literally watches Seattle 1889's "Buried City" (`Stratum -1`) happen in real time**—turning the old burned street floor into a newly buried subterranean flank tunnel beneath the plain new street!

---

## 2. Master System Dependency Graph (The 10 Nodes We Must Get Right)

```mermaid
flowchart TD
    N0["N0: Core Feel, Weapons & PBR Style Gate (DONE)"]
    N1["N1: RealmSky Dome & 3D Seam Solver (DONE)"]
    N2["N2: Map Logic Grammar & 3D Raycast Auditor (DONE)"]
    N3["N3: Cultural Biome PBR Forge & 4 Live Biomes (DONE)"]
    N4["N4: Port Contracts Engine & Dispatch Board (DONE - 5 LIVE)"]
    N5["N5: World Drama, Rolling Convoys & Live Offers (V2 SHIPPED)"]
    N6["N6: Fire & Rebuilding Building-State Engine (PRIMITIVE READY)"]
    N7["N7: 3-Way Emergent AI Infighting, Ambushes & Ant-Kin (V2 SHIPPED)"]
    N8["N8: Full 640m 3-Ring Star-Fort Streamed L_Ashgate (PLANNED)"]
    N9["N9: Family LAN Packaging (<2GB, >=60FPS) & Playtest Signoff"]

    N0 --> N1
    N0 --> N2
    N1 --> N3
    N2 --> N3
    N3 --> N4
    N4 --> N5
    N1 --> N6
    N3 --> N6
    N5 --> N7
    N6 --> N7
    N3 --> N8
    N6 --> N8
    N7 --> N8
    N8 --> N9
```

---

## 3. Node-by-Node Engineering Spec, Failure Traps & "Done When" Gates

### Node 0 — Core Feel, 6 Weapons & PBR Style Regression Gate — `STATUS: SHIPPED`
- **Owned By:** `FirebirdCharacter.cpp`, `FBWeapons.cpp`, `FBWeaponPickup.cpp`, `MOVEMENT_LOCK.md`, `tools/check_style_regression.py` (`62/62 PASS`).
- **Critical Rule:** Movement (`10 m/s` run, `13 m/s` `92 cm` slide, `23 m/s` Ember Dash) is **locked**; levels and cover heights fit the movement.
- **Failure Trap:** Allowing flat `Constant3Vector` walls, blurry frame-1 mips, or hero movement multipliers to drift breaks both look and duel fairness.
- **Done When:** `check_style_regression.py` passes `100%`; `arms` and `feel` captures pass; human playtest confirms crisp gunfeel.

### Node 1 — True-Earth `RealmSky` Projection Dome & 3D Seam Solver — `STATUS: SHIPPED`
- **Owned By:** `FBRealmSky.cpp` (`440/440` golden vectors), `FBRealmSkyActor.cpp`, `FBAshgateWorld.cpp`, `FBGate.cpp`, `ashgate-world.json`, `tools/validate_ashgate_world.py` (`306/306 PASS`).
- **Critical Rule:** One LAN packet (`DomeId, UnixTime, ActiveSliceId, ActiveHour, MatchMarks`) keeps every player in the exact same sun/moon/star angle, gate state, and breach mark.
- **Failure Trap:** Letting `Sun.Alt < 6.0°` keep daytime horizon haze, or leaving perimeter seam gates open so players leak out-of-bounds.
- **Done When:** 440/440 golden vectors pass; live `H` Day↔Night toggle works in-place with zero reload and replicates over LAN.

### Node 2 — Map Logic Grammar & Zero-Boot 3D Raycast Auditor — `STATUS: SHIPPED`
- **Owned By:** `docs/MAP_LOGIC_BIBLE.md`, `tools/audit_map_logic.py` (`60/60 PASS`).
- **Critical Rule:** Golden Crouch Cover = **`98–112 cm`** (vaultable, zero accidental `122–155 cm` headglitch); **`120 cm`** slide-under cuts; **`45°`** brass ricochet bank walls; **0** spawn-to-spawn LOS; **Quake resource gravity** (power weapons in exposed mid/low spots).
- **Failure Trap:** Straight bowling-alley streets, 16 m flat window-to-window sniper trades, or spawning all weapons safely on high ground.
- **Done When:** Every new or edited district passes `audit_map_logic.py` before Unreal Editor even boots.

### Node 3 — Cultural Biome PBR Forge & 4+ Live Cultural Biomes — `STATUS: 4 OF 8 LIVE`
- **Owned By:** `docs/ASHGATE_BIOMES_AND_CULTURES.md`, `tools/editor/biome_kit.py`, `build_twin_yards.py` (Hanseatic), `build_subway.py` (Victorian Guastavino), `build_canton.py` (Canton Chinatown), `build_harbor.py` (Harbor Wharf + Mooring Spire), `build_town.py` (Levantine Bazaar + Venetian Canal + Roman Acropolis — upgraded in script, ready to bake).
- **Critical Rule:** Every biome uses `MaterialInstanceConstant` (`MI_BM_*`) of 4K scanned `M_TW_*` masters + signature 3D cultural silhouettes (*Fachwerk*, Moon-Gate, Mooring Spire, Guastavino tiles)—zero flat colors, `< 8 MB` per new district.
- **Failure Trap:** Inheriting a `MaterialInstanceConstant` from a material without a `"Tint"` `VectorParameter` (caught & fixed!), or making biomes look like recolored boxes instead of distinct architecture.
- **Done When:** Live `-Scenario ashgate` captures pass `8/8` on every biome and Phoenix/Nix rate them Good/Love in Studio.

### Node 4 — Port Contracts Engine & Dispatch Board — `STATUS: SHIPPED (5 PLAYABLE CONTRACTS LIVE)`
- **Owned By:** `docs/CAMPAIGN_DESIGN.md`, `FBContract.h/.cpp`, `FirebirdHUD.cpp`, `FirebirdSession.cpp`, `FBTownPlaces.cpp`, `FirebirdAutomationContract.cpp`.
- **Shipped Contracts (Solo + 1–4 Player LAN Co-op):**
  1. `SILK & SMOKE` (`contract_canton`, `L_TownCantonDay`) — Canton Hostage Rescue (calm Jade Pavilion beat → 3 vertical rescues → Forge Titan)
  2. `THE ASSAY HEIST` (`contract_bank`, `L_Town`) — Stop the Square Bank Robbery & getaway wagon
  3. `SAVE THE WATER LINE` (`contract_fire`, `L_TownDusk`) — Team up with Captain Vane's Fire Brigade on the Venetian Canal
  4. `HARBOR GOLD RAID` (`contract_harbor`, `L_TownHarborDay`) — Defend bullion piers & Brass Mooring Spire
  5. `BURIED GALLERIES` (`contract_antkin`, `L_TownSubwayNight`) — Subterranean Ant-Kin Breach in Stratum `-1` Central Station (3-way Rebuilder vs. Ant-Kin tunnel clash)
- **Critical Rule:** Every contract opens with a calm small-town routine beat (`Foes = 0, HoldSec = 0`), runs on the exact same city slices as PvP/Siege, and works solo or 1–4 player LAN co-op.
- **Next Expansion:** Add **C6 (*Neighborhood Watch* — Hanseatic Twin Yards Night)** and wire `L_Skylark` airship climax chaining.
- **Done When:** Verified live via `.\tools\ue-capture.ps1 -Scenario contract` (`all_ok: true`, `captures/ue/contract-20261217-190744/`); next gate is human family LAN playtest across all 5 contracts.

### Node 5 — World Drama Director, Rolling Convoys & Live Syndicate Offers (`FFBWorldDrama` + `AFBUnderworldDirector`) — `STATUS: V2 SHIPPED`
- **Owned By:** `docs/ASHGATE_FACTIONS_AND_WORLD_SCALE.md`, `engine/Content/Firebird/Data/Ashgate/ashgate-factions.json` (validated in `validate_ashgate_world.py` — 592/592 PASS including 13 `convoy_routes[]` and 5 `syndicate_offers[]`!), `FBWorldDrama.h/.cpp`, `FBConvoy.h/.cpp`, `FBUnderworldDirector.h/.cpp`, `FirebirdHUD.cpp`, `FirebirdAutomationUnderworld.cpp`.
- **What Is Live Now (V2):**
  1. Parses `pairwise_relations`, `subterranean_faction.starting_mood`, 13 map-wide `convoy_routes[]`, and 5 `syndicate_offers[]` from `ashgate-factions.json` and persists live state (`world_drama.ini`, including grudges, trust, deals cut, convoys smashed, and landmark `FireStates`).
  2. **On-Map Rolling Bridge Convoys (`AFBSmugglerConvoy`):** Period 1890s Smuggler Caravans & armored Cartel Convoys roll across Ashgate's bridges/lanes with rotating spoked wheels, warm coach lanterns, 3D world hull plates, off-screen edge wires, armed escorts, rival gang bridge ambushes, and contraband weapon drops when intercepted.
  3. **Timed Mid-Battle Syndicate Offers (`SYNDICATE WIRE`):** 5 live offers pop on the right HUD (`[Y]` Accept / `[N]` Defy) with real gameplay consequences (Safe-Passage Truce vs. 2x Marshal's Bounty, hired `bMercenaryAlly` flankers, Epic contraband drops, Bell Blaster overcharge, or Blood-Grudge Enforcer ambushes).
  4. **In-Match `[U]` Underworld Ledger + Dispatch Board:** Glanceable smoked-glass brass overlay (`[U]` / `View`) without pausing combat, plus weighted probability Dispatch Board (`HOT • 3-WAY TURF WAR`).
- **Done When (V2):** Verified live via `python tools/validate_ashgate_world.py` (`592/592 PASS`) and `.\tools\ue-capture.ps1 -Scenario underworld -Town dusk` (`all_ok: true`, visually confirmed rolling bridge convoy, rival ambush, timed offer, contraband drop, and `[U]` ledger).

### Node 6 — Fire & Rebuilding Building-State Engine (`FBState:`) — `STATUS: PRIMITIVE SHIPPED (PILOT NEXT)`
- **Owned By:** `engine/Content/Firebird/Data/Ashgate/ashgate-fire-states.json` (validated in `validate_ashgate_world.py` — 443/443 PASS!), `AFBAshgateWorld` (`FBAshgateWorld.h/.cpp` — **live replicated `FBState:` runtime + `fb.firestate` / `fb.firestates` console commands!**), `tools/editor/biome_kit.py` (`load_fire_materials()`), `tools/editor/fire_kit.py` (reusable Python primitives), and [PRIMITIVES_REFERENCE.md](PRIMITIVES_REFERENCE.md).
- **What Is Built:**
  1. **Replicated Zero-Reload `FBState:` Runtime in `AFBAshgateWorld`:** Loads `ashgate-fire-states.json`, replicates `FireNodeStates` over LAN, composes seamlessly with `FBHour:` & `FBNoCol` tags, and exposes `SetFireState()`, `GetFireState()`, `fb.firestate`, and `fb.firestates`.
  2. **Reusable Fire, Forensic Wall-Story & Map-Logic Python Kit (`tools/editor/fire_kit.py` + `biome_kit.load_fire_materials()`):** One-call builders for `spawn_fire_curtain`, `spawn_scorch_v_clue`, `spawn_pried_bell_niche`, `spawn_collapsed_timber_ramp`, `spawn_rebuilt_plain_scaffold`, `spawn_restored_guild_kit`, plus metric-locked `spawn_crouch_cover`, `spawn_slide_under_cut`, and `spawn_ricochet_pier`.
- **What To Build Next (Pilot Proof):**
  1. Drop the `fire_kit.py` 5-phase cluster onto **Canton Silk Guildhouse** (`build_canton.py`) and **Hanseatic Sun House** (`build_twin_yards.py`), proving `intact → burning → charred → rebuilt_plain` vs `restored_guild` live in-place with zero map reload!
  2. Hook Captain Vane's sluice valves (`FBContract`) to transition `burning → charred` mid-match.
- **Failure Trap:** Letting `burning` fire curtains softlock a district (always validate ≥ 2 open paths in `audit_map_logic.py` for every fire phase!) or making `rebuilt_plain` look ugly instead of stark, deliberate utilitarian contrast against old-world stone.
- **Done When:** One pilot building transitions live across all 4 phases + both rebuilding branches (`fb.firestate`), measurably changes ≥ 1 route & ≥ 1 sightline per phase, passes `audit_map_logic.py`, and is verified via automated screenshots.

### Node 7 — 3-Way Emergent AI Infighting & Subterranean Ant-Kin (`EFBFaction`) — `STATUS: V1 SHIPPED (EXPANDING TO 8 QUARTERS)`
- **Owned By:** `Hollow.h/.cpp`, `EmberProjectile.cpp`, `FBTactics.cpp`, `FBHall.cpp`.
- **What Is Live Now (V1):**
  1. Replicated `EFBFaction` (`Rebuilder`, `StreetCrew`, `Syndicate`, `AntKin`) on `AHollow` with instant dyed 1890s/Old-Earth coats (`SetFaction()`).
  2. Real 3-way rival combat (`NearestRival()`, `ThrowAtActor()`, `IsRivalOf()`, and rival-faction projectile hits in `AEmberProjectile::Detonate()`).
  3. `AFBHall::SpawnHollow()` spawns mixed `PrimaryFaction` + `RivalFaction` crews during active Turf War contracts (including Rebuilders vs. Subterranean Ant-Kin in `BURIED GALLERIES`).
- **What To Build Next (V2):**
  1. Expand `EFBFaction` to all 8 quarters reading `coat_tint` and `pairwise_relations` hostility edges from `ashgate-factions.json`.
  2. Add **Truce-Break Props** (hanging Treaty Lanterns / Contraband Wagons in Border Seams): shooting one flips `bTruceBroken = true` and ignites an instant 3-way shootout!
  3. Sculpt a dedicated **Subterranean Ant-Kin** skeletal mesh in Blender (`art/forge/`) and wire friendly Ant-Kin tunnel bypass gates when `AntKinTrust >= 20`.
- **Failure Trap:** Enemies ignoring the player completely during infighting, or friendly/neutral crews looking indistinguishable from Rebuilders (solve via distinct `coat_tint` + hat silhouette + HUD ping label).
- **Done When (V2):** A scripted Turf-War capture proves two rival crews visibly fight each other when a Treaty Lantern is shot, and an Ant-Kin tunnel gate opens when their seal is defended.

### Node 8 — Full 640 m 3-Ring Star-Fort Streamed Master World (`L_Ashgate`) — `STATUS: PLANNED`
- **Owned By:** `ashgate-world.json` (migrated to non-overlapping 3-Ring coordinates), `L_Ashgate.umap` persistent master + District Sub-Levels, **Quarter #8 (`Iron Bowery` — `build_bowery.py`)**, and **Treaty Border Seam Connectors** (*Opium & Tea Slip*, *Cooper's Lock*, *Spice Gate*, *Brass Grate*).
- **Critical Rule:** Retire duplicated `L_Town*` copies once `L_Ashgate` streams ≤ 4 active districts cleanly; eliminate every G1 3D coordinate overlap in `audit_map_logic.py`.
- **Done When:** `audit_map_logic.py` reports **0 G1 3D overlaps**, walking seamlessly from Harbor → Canton → Acropolis → Canal → Hanseatic → Central Station holds **≥ 60 FPS** at 1080p, and packaged ZIP stays safely **< 2 GB**.

### Node 9 — Family LAN Polish, Co-op Packaging & The Nix Test — `STATUS: CONTINUOUS GATE`
- **Owned By:** `tools/ue-package.ps1`, `tools/ue-hall-test.ps1`, Studio grades (`GamesOS/projects/firebird-coop`), human playtest logs in `REBOOT_LOG.md`.
- **Critical Rule (Contract Q3):** Automated checks prove a map *works*; only Phoenix, Nix, and family asking for *"one more round!"* proves it is *great*.

---

## 4. Recommended Immediate Build Sequence (Zero Wasted Effort)

| Order | Milestone | Effort | Immediate Player Payoff |
|---|---|---:|---|
| **Next 1** | Bake upgraded `build_town.py` (`Levantine Market`, `Venetian Canal + South Stairs + Bridge Cover`, `Roman Square South Balconies`) once active `UnrealEditor-Cmd` finishes. | ~10 min | Completes **6 of 8** cultural biomes live in-engine! |
| **Next 2** | **Node 6 Pilot (`FBState:` Fire & Rebuilding Engine):** Wire `FBState:` tag toggling + `fb.firestate` into `AFBAshgateWorld`, and add all 4 phases + `rebuilt_plain` / `restored_guild` scaffolding & forensic wall stories to **Canton Silk Guildhouse** (`build_canton.py`) + **Hanseatic Sun House** (`build_twin_yards.py`). | 1 session | Players literally see a building burn, block a lane, collapse a roof ramp, show arson scorch clues, and rebuild either **Plain/Buried** or **Restored Guild**! |
| **Next 3** | **Node 5 (`FFBWorldDrama`):** Load `ashgate-factions.json` + `ashgate-fire-states.json` in C++ to drive live **Daily Dispatch Board** probabilities, district fire persistence, and **C5/C6 Contracts**. | 1 session | Ashgate remembers every mission—yesterday's fire and gang grudges shape today's city! |
| **Next 4** | **Node 7 (`EFBFaction` 3-Way Infighting + Ant-Kin)** + **Quarter #8 (`Iron Bowery`)**. | 1–2 sessions | Live 3-way gang/mob/Rebuilder shootouts, Treaty-Lantern sabotage, and subterranean Ant-Kin tunnels! |
| **Next 5** | **Node 8 (`L_Ashgate` 3-Ring Star-Fort Consolidation & Sub-Level Streaming)** + **Node 9 Packaged Family LAN Ship**. | 2 sessions | One continuous, streamable 640 m World-in-One-City under 2 GB at ≥ 60 FPS! |
