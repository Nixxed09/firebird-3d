# FIREBIRD — Model Builder's Primitives Reference

> **Purpose:** The single copy-paste engineering cookbook for any model or developer extending Ashgate. Every primitive below is **already implemented, tested, and guarded by automated gates**. Build *on top of* these primitives instead of inventing one-off systems.
>
> **Vision & Roadmap:** [MASTER_NODE_ROADMAP.md](MASTER_NODE_ROADMAP.md) · [WORLD_PLAN.md](WORLD_PLAN.md) · [CAMPAIGN_DESIGN.md](CAMPAIGN_DESIGN.md) · [MAP_LOGIC_BIBLE.md](MAP_LOGIC_BIBLE.md) · [ASHGATE_BIOMES_AND_CULTURES.md](ASHGATE_BIOMES_AND_CULTURES.md) · [ASHGATE_FACTIONS_AND_WORLD_SCALE.md](ASHGATE_FACTIONS_AND_WORLD_SCALE.md)

---

## 1. Canonical JSON Data Contracts (`engine/Content/Firebird/Data/Ashgate/`)

All three data files are engine-agnostic and validated together in `< 0.2 s` by `python tools/validate_ashgate_world.py`:

| File | Schema | Owns | C++ Consumer |
|---|---|---|---|
| `ashgate-world.json` | `gamesos/ashgate-world/v1` | 3D Strata (`-1, 0, +1`), Districts, Named Portal Gates (`AFBGate`), Hour Changes, Curated Slices | `AFBAshgateWorld::LoadGraph()` |
| `ashgate-factions.json` | `gamesos/ashgate-factions/v1` | 640 m 3-Ring Star-Fort scale, 8 Cultural Quarters × 3 Tiers (Street Gang / Syndicate / Noble House), Civic Allies, Subterranean `ant_kin`, Pairwise Grudges/Deals, Border Seams, Contract Links, **13 Bridge/Lane `convoy_routes[]`**, **5 Mid-Battle `syndicate_offers[]`** | `FBWorldDrama::EnsureLoaded()` + `AFBUnderworldDirector` |
| `ashgate-fire-states.json` | `gamesos/ashgate-fire-states/v1` | 4 Fire Causes, 6 Forensic Wall-Story types, 5-Phase Fire & Rebuilding Nodes (`intact → burning → charred → rebuilt_plain / restored_guild`), `Stratum -1` Buried Links | `AFBAshgateWorld::LoadFireStates()` |

---

## 2. C++ Runtime Primitives (`engine/Source/Firebird/`)

### 2.1 Zero-Reload World Slice, Hour & Fire-State Engine (`FBAshgateWorld.h/.cpp`)
Replicates cleanly over LAN (`ActiveSliceId`, `ActiveHour`, `BreachedGates`, `LitLanternNames`, `FireNodeStates`):

```cpp
if (AFBAshgateWorld* WorldCtrl = AFBAshgateWorld::Get(GetWorld()))
{
    // 1. Slice & Portal Seam Solver
    WorldCtrl->ApplySlice(TEXT("canton_row_day"), true);
    WorldCtrl->SetNamedGate(TEXT("gate_canton_mid_breach"), /*bShut=*/false);

    // 2. Live Hour Shift (zero reload: sun/moon + FBHour: actors + hour portals)
    WorldCtrl->SetHour(TEXT("night"), true);
    WorldCtrl->ToggleDayNight(true);

    // 3. Persistent Player Marks (remembered across hour shifts & rounds)
    WorldCtrl->RecordBreachedGate(TEXT("gate_canton_mid_breach"));
    WorldCtrl->RecordLitLantern(LanternActor->GetFName());

    // 4. Fire & Rebuilding Lifecycle (zero reload: toggles FBState:<node>:<phases>)
    // Valid phases: intact | burning | charred | rebuilt_plain | restored_guild
    WorldCtrl->SetFireState(TEXT("canton_silk_guildhouse"), TEXT("burning"), true);
    const FName CurrentPhase = WorldCtrl->GetFireState(TEXT("canton_silk_guildhouse"));
}
```

**Actor Tag Grammar (Automatically Honored by `AFBAshgateWorld::ApplyDynamicWorldPieces()`):**
- `FBHour:day,dawn` — Visible & collidable only during listed hours.
- `FBState:<node_id>:<phase1,phase2>` — Visible & collidable only when `<node_id>` is in one of the listed phases (e.g., `FBState:canton_silk_guildhouse:charred,rebuilt_plain`).
- `FBNoCol` — Keeps an actor visual-only (`SetActorEnableCollision(false)`) even when visible (use on scorch decals, banners, trim, brass strike plates).
- **Composition Rule:** An actor tagged with *both* `FBHour:` and `FBState:` is active only when **both** conditions match.

**Console Commands (Live Testing & Automation):**
- `fb.slice <slice_id>` · `fb.gate <gate_id> <open|shut>` · `fb.gates`
- `fb.hour <dawn|day|dusk|night>` · `fb.marks` · `fb.clearmarks`
- `fb.firestate <node_id> <intact|burning|charred|rebuilt_plain|restored_guild>` · `fb.firestates`

### 2.2 True-Earth Projection Sky (`FBRealmSky.h` & `FBRealmSkyActor.h`)
- Pure deterministic dome math (`440/440` golden vectors).
- Drive atmosphere/time or switch Outer Domes (*Realm, Ogygia, Muspell, Niflheim, Cimmerian*):
  ```cpp
  if (AFBRealmSkyActor* Sky = AFBRealmSkyActor::Get(GetWorld()))
      Sky->SetDomeAndLocalHour(TEXT("ogygia"), 19.6);
  ```

### 2.3 World Drama Director, Rolling Bridge Convoys & Live Syndicate Offers (`FBWorldDrama`, `FBConvoy`, `FBUnderworldDirector`)
- Loads `ashgate-factions.json` (`pairwise_relations`, `subterranean_faction.starting_mood`, `convoy_routes[]`, `syndicate_offers[]`) into persistent `FFBWorldDramaState` saved automatically to `world_drama.ini` (`ShiftNumber`, Civic Ally trust, `AntKinTrust`, `SyndicateGrudge`, `RebuilderReadiness`, `WaterPressure`, `GoldFlow`, `HotContractIndex`, `bTurfWarActive`, `Headline`, `LastOutcomeNote`, `Tensions[]`, `ConvoyRoutes[]`, `SyndicateOffers[]`, `RecentEvents[]`, `FireStates`).
- **Rolling Map Convoys (`AFBSmugglerConvoy` — `FBConvoy.h/.cpp`):** Replicated 1890s walnut/iron/brass Smuggler Caravans & armored Cartel Convoys that hug arched bridges via fore/aft `ECC_WorldStatic` ground traces, rotate spoked wheels, shine warm hanging coach lanterns (zero neon), carry armed faction escorts, and trigger 3-way **Rival Gang Bridge Ambushes** (`StreetCrew` vs `Syndicate`) during Turf Wars. Shooting/blasting a convoy open drops a high-rarity Contraband `AFBWeaponPickup` right on the bridge, refills Sparks/HP (2x under Marshal's Bounty), and spikes live Syndicate Grudge & pairwise tensions.
- **Timed Mid-Battle Syndicate Offers (`AFBUnderworldDirector` — `FBUnderworldDirector.h/.cpp`):** Automatically spawned on Ashgate town maps (`FirebirdGameMode.cpp`). Pops timed right-edge `SYNDICATE WIRE` deals mid-fight (`SafePassageBribe`, `MercenaryFlank` with `bMercenaryAlly` flankers, `BlackMarketDrop`, `AntKinTruce`, `GrudgeUltimatum`) answered live with **`[Y]` Accept / `[N]` Defy** (`D-Down` / `D-Left` on pad) — zero menu pause.
- **In-Match `[U]` Underworld Ledger (`FirebirdHUD.cpp`):** Toggleable smoked-glass brass side overlay (`[U]` / `View`) showing live Grudge/Watch/Gold meters, active bridge convoys, live `ashgate-factions.json` Grudge Web scores, and Street Wire feed without pausing combat.
- **Console Commands:** `fb.convoy [smuggler|cartel]` · `fb.offer [0..4]`
- **Live Dispatch Board (`EFirebirdScreen::Contracts`):** Displays `FBWorldDrama::StatusLine()`, highlights `HotContractIndex` as `HOT • 3-WAY TURF WAR`, and exposes `ROLL NEXT SHIFT` (`roll_shift`).
- `AFBHall::EndRound()` automatically calls `FBWorldDrama::RecordOutcome(Contract().Id, Result == 0)` on contract completion so wins/losses ripple into the next shift's probabilities and landmark `FireStates`.

### 2.4 Port Contracts (`FBContract.h/.cpp`) & District Places (`FBTownPlaces.cpp`)
- Every district registers its spawns, wave sites, boss site, and Quake-gravity gun placements in `FBTownPlaces.cpp`.
- `UFBArmory` (`FBWeaponPickup.cpp`) probes floors stratum-aware (works automatically at `Z = +401`, `Z = 0`, `Z = -340`, and `Z = -1240`).
- **Adding a New Playable Solo + 1–4 Player LAN Co-op Contract:** Append one `FFBContractDef` row to `FBContracts::Table()` in `Private/FBContract.cpp` (keep `Name <= 20` chars so it never overlaps the right badge):
  ```cpp
  {
      TEXT("my_id"), TEXT("SHORT TITLE"), TEXT("DISTRICT  •  ROLE"),
      TEXT("Dispatch Board summary line."),
      TEXT("/Game/Firebird/Maps/L_TownMap"),
      TEXT("VICTORY BANNER"),
      TEXT("SPEAKER: Boss arrival radio line!"),
      FVector(0.f, 0.f, 208.f), /*BossKind 0=Forge,1=Colossus,2=Bell*/ 0,
      /*PrimaryFaction*/ 2, /*RivalFaction*/ 1,
      {
          // Stage 0: calm routine beat (Foes = 0, HoldSec = 0)
          { TEXT("CALM ROUTINE GOAL"), TEXT("MARKER"), TEXT("CHECKING IN"), FVector(...), 420.f, 0.f, 0, 1, TEXT("PHOENIX: Calm intro line.") },
          // Stages 1..N: 3D hold/rescue/valve/seal + guard waves
          { TEXT("HOLD OBJECTIVE"), TEXT("OBJECTIVE 1"), TEXT("RESCUING"), FVector(...), 300.f, 2.5f, 5, 2, TEXT("CAPT. VANE: Action radio line!") }
      }
  }
  ```
  - Radio speaker auto-coloring in `FirebirdHUD.cpp`: `RILEY:` → Aether cyan, `CAPT. VANE:` → Ember orange, `PHOENIX:` / `ODO:` / `ELDER LIN:` / `HARBOR MASTER:` → Gold.
  - Dispatch Board menu (`contract_<id>` / `host_contract_<id>`), LAN replication, 3D objective markers, hold bars, blessings, and victory banners wire up automatically.

### 2.5 Faction Identity, 3-Way Rival AI Combat & Shootable Treaty Lanterns (`Hollow.h/.cpp`, `EmberProjectile.cpp`, `FBUnderworldDirector.h/.cpp`, `FirebirdWeapons.cpp`)
- `AHollow` carries replicated `EFBFaction` (`Rebuilder`, `StreetCrew`, `Syndicate`, `AntKin`).
- Call `H->SetFaction(EFBFaction::Syndicate)` after spawning to apply distinct 1890s dyed coats (`CoatTint`/`ShellTint`) replicated to all LAN clients.
- `AHollow::IsRivalOf(Other)`, `NearestRival()`, `ThrowAtActor()`, and `AEmberProjectile::Detonate()` automatically enable **real 3-way faction shootouts** (rival crews and Subterranean Ant-Kin target, shoot, and damage each other while still reacting to players).
- **Shootable Treaty Lantern Truce-Breakers (`FBTreatyLantern`):** Any hanging lantern tagged `FBTreatyLantern` (spawned via `fire_kit.spawn_treaty_lantern()`) breaks when shot (`FirebirdWeapons.cpp` → `AFBUnderworldDirector::BreakTruceAt()`). Shattering it extinguishes the lamp on all LAN clients (`Multi_ShatterTreatyLantern`), spikes live `SyndicateGrudge`, forces `bTurfWarActive = true`, broadcasts a brass banner, and erupts an immediate 3-way Syndicate vs. Street Crew firefight right at the arch.

---

## 3. Python Map-Builder Primitives (`tools/editor/`)

### 3.1 Cultural Biome & Fire PBR Forge (`tools/editor/biome_kit.py`)
**Hard Rule (Style Gate):** NEVER create flat `Constant3Vector` architectural walls or neon lights. Always load scanned 4K world-aligned Megascans PBR materials via `biome_kit`:

```python
import biome_kit

# Cultural quarter palettes: "hanseatic" | "underway" | "canton" | "venetian" | "levantine" | "harbor" | "acropolis"
bm = biome_kit.load_biome("canton")

# Fire, Forensic Wall-Story & Rebuilding PBR palette (shared across all quarters)
fm = biome_kit.load_fire_materials()
# Keys: charred_stone, scorch_plaster, rebuilt_concrete, restored_stone,
#       chalk_mark, charred_wood, scaffold_wood, brass_brace, iron, burning_ember
```

> **Shader Rule:** When calling `biome_kit.make_biome_instance(name, parent, tint_rgb)`, `parent` MUST be a `town_kit.world_stone()` master that exposes the `"Tint"` `VectorParameter` (`M_TW_Wall`, `M_TW_Cut`, `M_TW_Smooth`, `M_TW_Brick`, `M_TW_Roof`, `M_TW_Street`, `M_TW_Floor`, `M_TW_Step`, `M_TW_Canvas`) — never `M_TW_SubwayTile` or `M_TW_RomanBrick`.

### 3.2 Fire, Wall-Story & Map-Logic Spatial Kit (`tools/editor/fire_kit.py`)
Import `fire_kit` in any district builder (`build_*.py`) to guarantee locked Firebird combat metrics (`MAP_LOGIC_BIBLE.md`) and zero-reload `FBState:` tags:

```python
import biome_kit, fire_kit

fm = biome_kit.load_fire_materials()

# --- Locked Map-Logic Primitives (enforces zero 122-155 cm headglitch traps) ---
fire_kit.spawn_crouch_cover(box_fn, x, y, z, length=164, depth=66, height=106, yaw=0, body_mat=bm["stone"], trim_mat=bm["brass"])
fire_kit.spawn_slide_under_cut(box_fn, x, y, z, span_w=240, clearance=120, beam_h=86, yaw=0, post_mat=bm["wood"], beam_mat=bm["cut"], trim_mat=bm["brass"])
fire_kit.spawn_ricochet_pier(box_fn, x, y, z, width=124, height=270, yaw=45, stone_mat=bm["cut"], brass_mat=bm["brass"])

# --- 5-Phase Fire & Rebuilding Primitives (auto-tagged FBState:<node_id>:<phases>) ---
fire_kit.tag_fire_state(intact_door_actors, "canton_silk_guildhouse", "intact")
fire_kit.spawn_fire_curtain(box_fn, light_fn, "canton_silk_guildhouse", x, y, z, width=220, height=220, yaw=0, fire_mats=fm)
fire_kit.spawn_scorch_v_clue(box_fn, "canton_silk_guildhouse", x, y, z, yaw=0, phases="charred", fire_mats=fm)
fire_kit.spawn_pried_bell_niche(box_fn, "canton_silk_guildhouse", x, y, z, yaw=0, phases="charred,rebuilt_plain", fire_mats=fm)
fire_kit.spawn_collapsed_timber_ramp(box_fn, "canton_silk_guildhouse", x0, y0, z0, x1, y1, z1, width=180, phases="charred", fire_mats=fm)
fire_kit.spawn_rebuilt_plain_scaffold(box_fn, "canton_silk_guildhouse", x, y, z, length=420, height=380, yaw=0, fire_mats=fm)
fire_kit.spawn_restored_guild_kit(box_fn, light_fn, "canton_silk_guildhouse", x, y, z, width=280, height=340, yaw=0, fire_mats=fm)

# --- Shootable Treaty Lantern Truce-Breaker (auto-tagged FBTreatyLantern) ---
fire_kit.spawn_treaty_lantern(box_fn, light_fn, x, y, z, yaw=0, fire_mats=fm, name="TreatyLantern_Arch")
```

---

## 4. Non-Negotiable Spatial & Physics Constants (`MOVEMENT_LOCK.md` + `MAP_LOGIC_BIBLE.md`)

| Constant | Value | Design Rule |
|---|---|---|
| Standing Capsule / Eye | `H = 184 cm`, `R = 34 cm`, `Eye = 160 cm` | Doorways `>= 180 × 250 cm`; never clip spawn capsules. |
| Crouch / Slide Capsule / Eye | `H = 92 cm`, `Eye = 70 cm`, `1300 cm/s` | Slide-under cuts strictly **`120 cm`** clear height. |
| **Golden Crouch Cover Band** | **`98 – 112 cm`** (default `106 cm`) | Vaultable (`<= 110 cm`), shields `70 cm` crouch eye, lets `160 cm` standing aim clear. |
| **Forbidden Headglitch Band** | **`122 – 155 cm`** | **NEVER** place waist-to-neck cover here (blocks jump-vault AND creates toxic headglitches). |
| Ember Dash / Jump | `2300 cm/s` (`~368 cm` sideways) / `131 cm` jump | Place boat-slip/catwalk dash gaps at `340–460 cm` with safe low recovery landings. |
| Brass Ricochet Piers | `45°` yaw with brass strike face | Place at blind choke corners for skill bank-shots. |

---

## 5. Mandatory Verification Pipeline (Run After Every Change)

1. **Zero-Boot Data, Style & 3D Raycast Gates (< 1 second, no UE boot needed):**
   ```powershell
   python tools/validate_ashgate_world.py   # ashgate-world + ashgate-factions + ashgate-fire-states
   python tools/check_style_regression.py   # 4K PBR assets, zero flat Constant3Vector, zero fallbacks
   python tools/audit_map_logic.py          # 3D raycast spawn LOS, cover purity, 120cm slides, range curve
   ```
2. **C++ Build & Live Engine Capture (outside sandbox on Windows):**
   ```powershell
   powershell -File tools/ue-build.ps1
   powershell -File tools/ue-capture.ps1 -Scenario contract   # Dispatch Board + World Drama + Canton Hostage Rescue
   powershell -File tools/ue-capture.ps1 -Scenario underworld -Town dusk  # Rolling Bridge Convoys, Rival Ambush, Live Offers & [U] Ledger
   powershell -File tools/ue-canton.ps1   # or ue-harbor.ps1 / ue-twin-yards.ps1 / ue-subway.ps1 / ue-town.ps1
   ```
3. **Human Playtest Sign-Off (Contract Q3):** Automated gates prove a slice *works*; Phoenix & Nix asking for *"one more round!"* proves it is *great*.
