# FIREBIRD — Model Builder's Primitives Reference

> Use this guide to extend Ashgate. For combat, movement, sound and environmental polish, start with [Game feel](#6-game-feel). That section distinguishes existing code, first implementations and future work. Check the latest [play evidence](REBOOT_LOG.md) before claiming a feature works.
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

## 6. Game feel

### Bellfounders' Row

Play with `Play-Firebird.cmd row` or **Quick Play → New Missions → Bellfounders' Row**.
Keep changes inside this solo encounter. Use the existing town, character and sixgun systems.

### Freight bridge

[Odo's Quay](LEVELS.md#odos-quay) is the working example of a moving route.
The [builder](../tools/editor/freight_bridge.py) takes both hinge positions,
the crossing centre and the height of the towpath in centimetres. It
authors the two halves flat. Each half has one solid deck. The individual
boards and straps follow that deck without catching a player's feet.

The [hall](../engine/Source/Firebird/Private/FBHallQuay.cpp) reads the
`QuayWestAxle` and `QuayEastAxle` actors as pivots. Each moving piece
has the corresponding leaf tag and a movable mesh. A hit on `QuayPin`
releases the pair. The host replicates the start time. Each machine
uses server time and the original transforms to lower the leaves, then
turns on `QuayReady`. No idle animation tick is needed. This version
supports one pair on the road. For a second crossing on the same map,
group parts and release times by crossing ID first.

Run `check quay` through the street tool. The [walk](../engine/Source/Firebird/Private/FirebirdAutomationQuay.cpp)
checks the obstruction before the shot, a single round spent, the time
to seat, actual floor contact and the exit height. Update its waypoints
if the banks move. A flat sweep alone can pass over a hole.

### Street and weapon components

Use [the street workflow](LEVELS.md#build-the-next-street) to assemble
and test a new fight. The [catalog](../tools/streets.json) answers which
other fights to rerun. Start with `./tools/ue-street.ps1 plan -Uses sixgun`.

| Change | Shared owner | Keep local | Run with `check -Uses` |
|---|---|---|---|
| A counter, interrupted meal or workshop | `tools/editor/street_kit.py` rotates offsets and seats loose stock by actual bounds. `set_down` returns the top height. `town_kit.py` owns solid furniture, shops and cover. | `market_breakfast.py` owns the Dawn arrangement. The road bookseller uses the same counter at a different hour. Never apply both. | `market` |
| A flanking route | `town_kit.shop`, `steps` and the capsule sweeps in `FirebirdAutomationTown.cpp` | The upper deck needs a continuous walk, a drop, headroom and a line back to the fight. Keep the eye-level lane clear on the Row. | `routes` |
| An attack the player can read | Charge commitment in `FBHound.cpp`, throw commitment in `FBBellRow.cpp`, paired `Relit` lamps in the town builder | Share the timing principle. A locked bite still tests cover. A thrown brand keeps its target. Each enemy owns its counter. | `hound` or `wickman` |
| A hit that persists | Skeletal hit resolution, `FBHollowAnim.cpp`, `FBFx.cpp`, `FBClockwork.h` | The Hound's gear mask belongs to its mesh. A Wickman exposes a flame. Never infer damage from particles. | `impact` |
| A weapon finish | `FBWeaponModel.cpp`, `FBSixgun.cpp` and `FBHeroes.cpp` | Vesper uses the Row's gold edge and amber sights. A hero's coat, trim and metal follow the holder. | `sixgun`, `skins` or `long-guns` |
| Weapon handling | `FBWeapons.cpp`, `FirebirdWeaponView.cpp` and `FirebirdWeapons.cpp` | Run both the three-shot and full reload, then pick up, aim, fire and reload each gun. | `handling` |
| Combat overlays | `FirebirdHUD.cpp` reserves the sight, objective and other marker bounds | Campaign radio and waypoint, Row prompt and release. Local test pings are an overlap fixture. | `hud` |

**[One working Sixgun](WEAPONS.md).** The period mesh keeps its wood, steel, loading
gate, extractor, six chamber states and wrist pivot. FBClockwork indexes
the cylinder and the Hound's escapement. Enamel covers the recoil shield
and its hinged gate at the named `M_CaseSteel` slot. The inlay on the drum rotates
with it. The broad barrel and drum bands also appear on the world model.
The hand view adds the six fine marks. Vesper keeps its extra paired
edges and warm aiming pins. Both versions use the same ammunition and ray.

**A new holder.** Use the hero's existing dyed coat, trim and metal in
`FBHeroes.cpp`. The replicated hero index refreshes two cached material
instances on the character, including holstered guns. Loose pickups keep
their authored finish. Each long gun uses the first matching fittings slot
among `M_Brass`, `M_PolishedBrass` and `M_SatinSteel`. Provide a named
fittings slot on a new rig. Leave wood grain, glass, the bore and energy
cores alone. The finish code never sets weapon stats or sight positions.
Hero traits such as reload speed remain in the existing trait system.

**Review.** `./tools/ue-street.ps1 check finishes` inspects real components
and material parameters. `capture finishes` compares Nix, Odo and Riley. Use the
existing `arms` scenario to check sights, reload and travel on each weapon.
Verify a remote teammate in a separate LAN run before claiming network proof.

### Bellfounders' Row

Play with `Play-Firebird.cmd row` or **Quick Play → New Missions → Bellfounders' Row**.
Keep the duel rules and Vesper accents in this encounter. Use the shared Sixgun for handling and holder finishes.

| Piece | Source and edit boundary | Check |
| --- | --- | --- |
| Street | Place the existing town kit in `tools/editor/build_town.py::bellfounders_row`. Save with `tools/ue-town.ps1 -Moments row -NoShots -NullRHI`. The start faces +X from (-990, 0, 110). Preserve the run down the middle and lateral cover. | The saved level has three pairs tagged Relit0 through Relit2. One light and one bright lantern mesh share each tag. Check the cold glass remains when the hot pair goes dark. |
| Throw | `FBBellRow.cpp::AFBWickman::Think` samples visible movement until 0.42 seconds before release. The first windup lasts 1.45 seconds, subsequent ones 1.12. | Stand still for the first hit. On a second run, change direction at the click. The brand must keep its old target. |
| Interrupt | Use the actual animated torch tip and the existing ember zone. The first clean ember hit opens 3.5 seconds for an Ember Fist release. A wound to the leg retains the shared limp. | Shoot the flame, advance and press F. Test waiting out the opening too. Never give release credit for a bullet kill. |
| Vesper | `FBSixgun.cpp` places bands on the body and index marks on the moving cylinder. `FirebirdWeaponView.cpp` fits the sights. Keep the standard shot ray, ammo and loading gate. | Sight from spawn, fire once, reload and watch the chamber index. Check against a standard sixgun outside the Row. |

Run `tools/ue-capture.ps1 -Scenario row` for the menu, approach, throw, aimed interrupt and release.
The bot must take an actual projectile hit and finish with one shot and one release.
Review the pictures and play at ordinary speed before judging timing, legibility or sound.

### First Torches

* `tools/editor/market_breakfast.py` places scanned objects in a local
  frame. Give each piece a footprint centre, a supporting height in cm
  and the longest dimension. Use its returned top for the next object.
  `dress()` replaces only tagged scenery. The Dawn map build calls it.
  Run the file in Unreal Python to refresh Dawn and the hound material
  together without rebuilding other towns or importing the crew.
* `FBClockwork::Index` samples slack, travel, stop and return over a
  normalized cycle. The Sixgun samples it between successive chamber
  angles. The hound uses `Skip` for a brief reversal and one tooth of
  travel. Keep cylinder presentation separate from ammunition and aim.
* `AFBHound::TakeShot` resolves the traced bone on the host. A body shot
  jars the nearest wheel. A leg shot selects its folding joint, which
  remains impaired through recovery. The pose proxy receives the bend
  and weight transfer. A foreleg costs 12% of launch speed and a rear
  leg costs 24%. The locked direction, bite and rescue rules stay intact.
* `M_BG_ClockHound` uses the unposed impact centres for the dent and
  raised rim. Wheel dimensions in `ue-import-torch-men.py` follow
  `art/source/clockhound/clockhound.py`. Recheck the shoulder geometry
  if that model changes. `AFBFx::Impact` gives brass a swept first bounce
  against world geometry and retires the spark on the second contact.
* `tools/ue-capture.ps1 -Scenario market` opens the same bookmark as
  `tools/ue-moment.ps1 market_hound`. It holds movement for the hit
  comparison, releases the enemy and records a live dodge. Inspect the
  saved frames alongside the measurements in `summary.json`.

**First playtest.** Walk up to a Torchman. Put a round into his coat. Read which shoulder took the blow, see fibres kick off that spot and find the worn patch again when he raises his arm. Hit his goggles and hear a short metal ping. Read the opening for the Ember Fist at combat distance. Repeat against a charging Clockhound. Its plate should catch the light around a dent and ring like brass. The two enemies should be easy to tell apart even with the HUD off. This is the target. The table below tracks individual pieces of it.

### Give one task to a builder

Copy this block and fill in the blanks. The lead chooses the task, reserves the files, reviews the before/after frames and integrates one change at a time. Two builders editing `Hollow.cpp` or regenerating the same material must work in sequence.

~~~text
Game = Firebird UE. Task = [one ID below]. Subject = [one enemy, weapon or location].
Read the repo playbook, docs/PRIMITIVES_REFERENCE.md section 6 and latest docs/REBOOT_LOG.md.
Start from [revision]. You own [paths]. Use [scenario] and capture the baseline before edits.
Trace the existing event from source to screen. State what the player should notice in one sentence.
Change only that response. Keep tuning, scores, collision, controls and attack times intact.
Add a positive proof and a counterexample to the same harness. Rebuild and replay the same view.
Return the handoff below. If the input or asset is absent, name it and give the exact failing probe.
~~~

### What is wired today

The [market gate](LEVELS.md#market-gate-in-take-back-the-town) exercises
these pieces together. Reuse them at their actual boundaries.

* Use `town_kit.resting_prop` for small objects on a counter. It positions the
  rotated mesh by its bounds and returns the top height for the next item.
  `shop(..., gallery=True)` opens the middle upper bay of a two-storey shop.
  Connect both ends to traversable surfaces at `TIER`.
* A confirmed projectile hit owns the animated joint. A Clockhound keeps
  the injured joint on the server. Its gait and charge share that choice.
  A brass spark traces static surfaces and loses speed on the bounce.
  A spark cannot hit a player or count as another shot.
* `FBClockwork::Index` samples the cylinder catch by elapsed time.
  `Skip` backs the wheel up before it advances one tooth. Visual recoil
  moves the grip, muzzle and sights together without moving the shot trace.
* The Story marker stays outside the central sight picture. Ping text uses
  its measured width at the edge. Check a ping on a joint with irons up
  and the radio playing when changing the HUD.

Paths below are relative to `engine/Source/Firebird/Private` unless a different root is shown. Unreal distances are cm. Times are seconds. The host decides damage. A cosmetic response never calls damage, spends ammo, starts a second timer for a gameplay state or changes collision.

| ID | Entry and input | Result and boundary |
| --- | --- | --- |
| I1 · surface | `FBHitZones.cpp` produces `Hit.BoneName` (part) and `Hit.Item` (anchor bone index). `FirebirdWeapons.cpp` groups pellets by victim. `Hollow.cpp` sends `Multi_Hit`. | `FBImpactResponse.cpp::Resolve` chooses one spray and sound profile by body, part and melee flag. Held ember takes precedence, then Clockhound brass, shell stone, human head brass, other coat cloth. A fist keeps its own sound. The shooter still draws tracers. Walls and PvP keep their own path. |
| I2 · lasting marks | `AHollow::TakeShot` sees an HP decrease on a surviving human or Hound. `FBImpact::Record` takes the point, normal, valid anchor and mesh. | Move 5 mesh cm inside the capsule, invert the current bone transform and apply its reference pose. Store up to two centres in `ImpactMarks`, newest first. Merge distances under 6 cm. Ignore ember and missing anchors. A third distinct hit evicts the oldest. Fresh actors start clean. Melee, fatal shots and general area damage add no marks. |
| I3 · material | `ApplyImpactMarks` updates existing material instances locally, on replication and when the shell is rebuilt. `tools/ue-import-torch-men.py` builds the shared graph. | `ImpactA/B.rgb` contain unposed XYZ, disabled at (10000,10000,10000). Sample interpolated pre-skinned position per pixel. Darken the centre and expose an irregular rim at roughly 8 cm. Hound vertices move inward at most 1.35 cm over an 11 cm radius. Glass, player dye, dissolve and hit boxes stay separate. |
| Existing reactions | `FBHollowAnim.cpp` drives `KickZone`. `Hollow.cpp` owns limp, windup, crack and fist release. `FBFx.cpp` owns the spray. | Preserve the existing timings. A **scar** means a local hit. **Cracked** means the replicated opportunity to release an enemy. A bright scar must never look like that prompt. |

Reference-space centres survive changes in pose and can be sent to a joining client. A world decal can float off a moving limb. A health-only material swap loses shot location. Single-bone projection still approximates skinning near joints. Coarse meshes may show the colour change more clearly than vertex displacement. Test both limitations in I4.

### Next tasks in build order

Every row below is **planned**. Values are starting points for a first pass. Each row extends an existing system. Use one observable change per commit. Finish I4 before expanding damage to the roster. G1 and G2 share a glass material and run in sequence. After I4 the weapon, world and audio rows can proceed independently in their own files.

| ID and first subject | Start here and implement | Pass and counterexample |
| --- | --- | --- |
| I4 · moving contact | Extend `FirebirdAutomationBrains.cpp`, scenario `impacts`. Trace each upper arm during windup, then a Hound flank before a lunge. Capture contact, maximum bend and return. Compare the projected anchor with the patch in each frame. | Patch follows the same sleeve or plate through motion. Check grazing rays, a miss between legs and three spaced shots. No mark on a miss, no floating patch and no transfer to the opposite limb. |
| G1 · Torchman goggles | Use the recipe below. Add one persistent chipped lens on a surviving headshot. | Inspect both sides with `impacts`. Torso, ember and fresh spawn keep both lenses clear. |
| G2 · crack and release | In `Hollow.cpp` drive a separate seam mask from existing Cracked state. Ramp the seam over 0.10 s, pulse slowly through the window, extinguish on exit. Preserve the silhouette. | `feel` at 3 m and 12 m with HUD off. Read the opening before pressing F. Timeout clears the seam. Release still credits exactly once. |
| H1 · plate reaction | In `FBHound.cpp` and `FBHollowAnim.cpp` bias the struck side through a short 0.12 s compression and 0.20 s recovery. Use the existing hit direction and pose layer. | `kinds`, shoot left and right during the locked lunge. Mirrored recoil, unchanged landing point and dodge window. No repeated stagger lock under automatic fire. |
| D1 · fall and settle | Follow `AHollow::Multi_Break` into the physics and animated fallback paths. On first substantial ground contact play one material thump and a low dust puff. Use a floor trace for an animated fall. Stop sampling once settled or hidden. | Record a stair, a crate edge and a flat floor. The sound comes from the landing. No repeated thuds as limbs settle, no dust in midair and no stale collision after dissolve. Keep the gold release distinct. |
| T1 · worn surfaces | In `tools/ue-import-torch-men.py` use the existing ORM channels for roughness and metal. Start with one buckle and adjacent coat panel. Wear the exposed rim, keep recessed dirt matte and preserve woven normals. | Use `brains -Portraits` and `town -Men -Views` at noon and dusk. Brass catches a moving glint. Wool stays diffuse. No white outline at distance or loss of the hit mark against dark cloth. |
| W1 · firing feel | In `FirebirdWeapons.cpp` and `FirebirdWeaponView.cpp` drive sidearm slide from the accepted fire event. Start within one rendered frame, travel back over 0.04 s, settle by the next legal shot. | `gun` hip and aimed. One cycle per round. Blocked input produces no cycle. Reticle and trace stay aligned. No duplicate on host confirmation. |
| W2 · handling | In `FBSixgun.cpp` and `FirebirdAutomationArms.cpp` tie cylinder index, empty chamber and latch click to existing reload milestones. Derive the pose from ammo on equip. | `arms`, interrupt before and after ammo credit and swap twice. Loaded count agrees with HUD. No free round, ghost click or stuck pose. |
| E1 · enemy intent | In `FBTactics.cpp` and `FBHollowAnim.cpp` turn head toward the existing known threat before a cover peek. Limit yaw to 30 degrees and blend back over 0.20 s. | `brains`, alternate peeks from each side. A target never seen or heard gets no tracking cue. Preserve aim, cover selection and attack timing. |
| L1 · level response | At one Ashgate timber doorway, route the wall result in `FirebirdWeapons.cpp` through `FBFx.cpp` using the hit component's surface. Orient splinters along the normal and pool eight short-lived nicks. | `town` plus a scripted shot at timber and adjacent stone from one camera. Grain chips only on wood. Ninth hit reuses oldest. No chips on sky or enemies. |
| L2 · world life | In `FBAshgateWorld.cpp` or `FBWorldDrama.cpp` pick one forge vent. Drive low steam, light and a short hiss from the same forge event. Fade decoration beyond 20 m. | Compare `town -Town day` and `town -Town dusk` from the same `-Views`. No steam through walls, no lingering light after reset and no hidden attack silhouette. |
| L3 · street texture | In `tools/editor/town_kit.py` start with a single doorway. Add a worn threshold aligned with foot traffic, grime at wall contact and subtle stone-scale variation. Reuse the existing material family. | Compare the same 2 m and 15 m views at day and dusk. Detail follows construction joints. No repeated dark stamp on adjoining walls, floating grime, texture stretching or new collision. |
| M1 · grounded movement | In `FirebirdCharacter.cpp` and `FBPlayerAnimInstance.cpp` use the grounded transition and incoming vertical speed to scale a landing bend and one surface footfall. Start at 250 cm/s and clamp by 800. | `motion`, walk a stair, jump, dash and land. Exactly one cue per qualifying landing. No double step, forced input delay or horizon roll. |
| S1 · hit sound | At `FBImpact::Resolve` and `FBAudio.cpp` replace borrowed mechanical sounds with short cloth, plate and lens samples. Start at contact. Limit repeated tails to two per victim and keep attack warnings audible. | Play with sound on, eyes closed. Identify cloth, plate and head across ten shuffled shots. Record the score. A miss has no body sound. Muted captures cannot prove this. |
| B1 · boss damage | In `ForgeTitan.cpp` use the existing phase change to expose one damaged plate and vent. Keep the floor warning visible through smoke. Drive sustained visuals from phase state. | `solo`, compare above and below the threshold, cross twice by replay, reconnect mid-phase. One burst per transition, correct persistent plate, unchanged slam window. |
| Q1 · comfort and cost | At `FBPlayMenu.cpp` and the local camera/effect callers, provide a reduced shake and flash path. Keep silhouette, reticle and directional sound. Compare the same crowded fight before/after. | Check two clients with different settings. Neither changes the other's cues. Capture frame times, allocations and actor counts after 100 hits. No unbounded growth. |

### Worked handoff for G1

1. **Prove the slot first.** In `AHollow::BuildShell` find `M_BG_Glow` and its `GlowCoat` instance. Inspect both Torchman lenses on the actual mesh. Confirm which reference-space axis runs between the eyes by temporarily colouring positive and negative halves differently. Check that other glass pieces remain untouched. Remove the debug colours before proceeding.
2. **Represent the result.** Add a replicated byte `LensChips` to `Public/Hollow.h`. Use bits 1 and 2 for anatomical left and right. Zero on spawn. In `TakeShot` set a bit only for a surviving Torchman with a confirmed head hit near that lens. Use head-local position and the verified eye centres. A shot into the back of the helmet must leave the glass clear. Repeated hits on one side keep one bit. Never infer a lens hit from low HP.
3. **Bind once per change.** Use a RepNotify and the same local apply function after `BuildShell`. Send the two bits as scalars to `GlowCoat`. Skip dedicated server rendering. The glass recipe is `glass()` in `tools/ue-import-torch-men.py`. Mask one short forked line and a small fleck near the contact using the measured lens coordinates. Raise roughness only along that line. Leave `GlowColor` and `Emissive` alone so a windup always reads.
4. **Catch the easy mistakes.** Extend `impacts` with fixed left, right, rear and torso traces. Verify the byte and both material scalars on the actual instance. Save clean, left-only, both and windup frames under the same light. Confirm a fresh spawn has neither chip. On a second client verify a late join sees both chips without replaying the hit. If that test has not run, record LAN as unverified.

### Replay and review

From the UE repo in PowerShell, with the editor closed, use the project's build and GPU scheduling instructions. Only refresh materials when the recipe changed or the local character materials are stale. A clean checkout needs the [local human art setup](../art/source/torch_men/README.md) first. The refresh uses the TM, Officer, Risen, Titan and CH atlases.

~~~powershell
./tools/ue-build.ps1 -MaxParallelActions 3
./tools/ue-refresh-impacts.ps1
./tools/ue-capture.ps1 -Scenario impacts
$run = Get-ChildItem captures/ue/impacts-* -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
python tools/compare_impacts.py $run.FullName
./tools/ue-capture.ps1 -Scenario brains
./tools/ue-capture.ps1 -Scenario feel
# For Hound or Bellkeeper changes
./tools/ue-capture.ps1 -Scenario kinds
# Each player must see at least one live enemy with a bound mark.
./tools/ue-coop-test.ps1 -Players 2 -ImpactMarks -Headless
~~~

- Read `captures/ue/<scenario>-<stamp>/summary.json`. Require `all_ok` and the expected named proofs. Check `game.log` for missing art, shader failures and fallback materials. A headless run can validate state with zero images. Only a rendered run can validate appearance.
- The comparison measures the share of strongly changed pixels near the aim point versus a surrounding ring after compensating for exposure. Flag a settled difference of one percentage point or less, or a contact-to-settled change of 0.3% or less in the centre. This check cannot tell a good-looking dent from a blotch. The co-op proof `impact_mark_bound` checks the replicated array and a live material parameter on each machine. Check the actor name and coordinates when comparing the two reports.
- In `impacts` compare `coat` and `hound` at `1-clean`, `2-contact` and `3-settled`. The subject holds still and whole-body wear is frozen. Inspect the same spot at full resolution. Look for a local change after the spray clears and unchanged surrounding detail. The capacity proof exercises the storage helper separately from the live shot. Follow with `brains` for hit zones and ember interruption and `feel` for crack and release.
- Capture the real fight at normal speed too. A readable still can hide a one-frame pop, sliding contact, duplicate sound or obscured windup. Standard captures are muted and fixed at 30 fps. Listen during live play. Use `tools/ue-fps.ps1` for performance. Compare the same map, camera, hardware and enemies. First-pass target is under 1 ms extra frame time at the 95th percentile with no permanent FX actors, per-hit textures or per-frame mark RPCs.
- In co-op compare the host, shooter and observer. A settled mark survives relevance changes. A late joiner sees current damage without an old sound or spray. An actor reset clears damage. A lost cosmetic event never changes health. Report which of these were actually exercised.

~~~text
ID / revision / paths changed
Player-visible change and what stayed constant
Commands run / named proofs / counterexample result
Before, contact and settled capture paths / normal-speed observation
Host, client, late join, sound and frame time = evidence or unverified for each
Remaining defect / next smallest task
~~~
