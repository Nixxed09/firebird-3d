# FIREBIRD: The 4.5-Star Bar & Four Upgrade Tracks

Run [street checks](LEVELS.md#build-the-next-street) by affected component.
Review the resulting images and player observations using the
[component table](PRIMITIVES_REFERENCE.md#street-and-weapon-components).

For hands-on work on hits, dents, weapons, enemies, movement, sound or the level's response, take one task from the [game feel implementation guide](PRIMITIVES_REFERENCE.md#6-game-feel).

Captured 2026-12-16 from Phoenix's question: *"what games in our lane get over 4.5 stars with 10k+ people grading, and how do we get on their level?"*

This document tracks the **four concrete upgrade tracks** that bridge Firebird from a strong prototype to a **4.5+ star (93–98% positive)** household & multiplayer shooter. World/map architecture lives in [WORLD_PLAN.md](WORLD_PLAN.md); build & delivery rules live in [REBOOT_PLAN.md](REBOOT_PLAN.md).

---

## 1. Benchmarks in Firebird's Lane

| Benchmark | Steam Rating (Volume) | Why It Sits in Firebird's Lane | Core Secret Behind Its Rating |
|---|---|---|---|
| **Deep Rock Galactic** | **97%** (250k+) | 4-player co-op wave/objective FPS in dark spaces lit by players | Effortless co-op joy: lighting the dark together, 1-button pings, heroic rescues, and the *"Rock and Stone!"* salute that makes groups demand a rematch |
| **ULTRAKILL / DUSK** | **98% / 97%** (120k+ / 20k+) | Fast retro-modern movement FPS with revolvers & shotguns | Instant 30 ms shot-to-shot juice: layered hit/crit audio, micro hit-stop, expressive dash/slide momentum, clean silhouettes |
| **Left 4 Dead 2** | **97%** (650k+) | Co-op street push through a burning city | Unmistakable enemy audio tells 1–2 s before impact + breathing intensity curves (peaks and calm valleys) |
| **Risk of Rain 2** | **93%** (200k+) | Co-op wave shooter with in-run upgrades | Build-transforming blessings that mutate how guns and movement behave, never just tiny `+5%` stat bumps |
| **Titanfall 2** | **95%** (200k+) | Fast vertical movement + crisp PvP/co-op loops | Effortless momentum across tiers + 0.2-second combat clarity + physical weapon weight |
| **Hunt: Showdown** *(atmosphere)* | Cult benchmark (160k+) | 1890s single-action revolvers, lanterns, night firelight, sound-driven fights | Tactile period gun choreography + warm lantern pools cutting real darkness + vertical footsteps |

**Firebird's existing 4.5-star DNA:** Sunlit 1870s Tartarian Ashgate + real cycling revolver (`FBSixgun.cpp`) + True-Earth `RealmSky` Dome + Quake-paced 1870s pneumatic subway + zero-neon physical light + drop-in family LAN with zero account walls.

---

## 2. The Four Upgrade Tracks (Status & "Done When" Gates)

### Track 1 — Combat Juice, Enemy Audio Tells & Build-Changing Mechanics
*Goal: Every 30 milliseconds of shooting, moving, and upgrading feels addictive across every map and mode.*

- **Built (2026-12-16, compiled, pending human playtest):**
  - Layered headshot brass ping + gold spark burst + FOV punch; bronze kill crack-toll + `22 ms` solo micro-hitstop; tactile body-hit thud (`FirebirdWeapons.cpp`).
  - **Brass Ricochet:** Sixgun shots (and any single-shot gun with Quicksilver ≥ 1) bounce off stone/brass walls into the nearest visible enemy/rival within 12 m (`65%` base, `100%` with Quicksilver) with golden tracer & spark ring.
  - **Fan the Hammer:** Holding Left-Click on the sixgun without aiming down sights fans rounds at `0.58×` western cadence; aiming down sights preserves crisp precision.
  - **Pneumatic Shockwave Dash:** Ember Dash releases an 1870s air-pressure burst (`320 cm`, `+120 cm` per Echo rank) that destroys/deflects incoming enemy fireballs and shoves nearby Hollows out of windups (`FirebirdCharacter.cpp`).
  - **Signature enemy audio tells:** Distinct 3D windup audio per enemy (`Hollow.cpp`, `FBHound.cpp`, `FBBellkeeper.cpp`) — Warden bolt-action clack, Torchman oil-rag flare, Clockwork Hound brass spring wind-up, Bellkeeper deep bronze toll.
  - **Build-mutating Blessings (*Resonant Bell* & *Lantern Ward*):** Echo chains Bell Blaster (`Q`) shocks through lit street lanterns within 14 m (`FirebirdBlessings.cpp`); Dawnheart ignites nearby unlit streetlamps on kills and regenerates `+4.5 HP/s` inside warm lantern pools (`FirebirdCharacter.cpp`).
  - **Smooth vent momentum:** `AFBLaunchVent` preserves `55%` of incoming dash/slide horizontal speed + air-whoosh feedback (`FBLaunchVent.cpp`).
  - **AAA Dual-Contrast Sights on Bright/White Backgrounds (2026-12-17, compiled & visually verified):**
    - `FBReticle.cpp`: Replaced faint 18–28% shadow behind the white crosshair with a crisp **92%-opacity wrought-iron contrast outline (`+2.6 px`)** framing the luminous ivory/gold core + center pip, plus **live crimson target-acquisition color shift** (`FBUI::Blood`) when aiming at any live enemy or rival.
    - `FBWeaponHud.cpp` (`DrawScope`): Added a subtle warm brass etched halo behind the Long Rifle's black stadia hairlines + a **dark-rimmed burnished-gold center pip** so it reads sharply against both sunlit white stone and pitch-black midnight alleys.
    - `FirebirdWeaponView.cpp` (`BuildSights`): Upgraded 3D iron sights on all weapons (including an inlaid bead on the Sixgun's steel front blade) to **1890s Lyman-style matte blued-steel blades framing a burnished-gold front bead** (dark silhouette pops on bright limestone, gleaming brass pops in shadows).
- **Remaining:**
  - **Real period gloved first-person hands** on the sixgun and weapons (retiring the old blocky glove).
- **Done when:** A human playtester firing 10 shots and dashing in `Town`, `Twin Yards`, and `Central Station` can tell body vs. headshot vs. kill by sound alone, identify every incoming special enemy before being hit, and asks for another run to try a different blessing combo.

---

### Track 2 — Co-op Joy & Instant Rematch Loop
*Goal: Playing with family or friends creates shared moments and gets everyone back into the next round in under 3 seconds.*

- **Built (2026-12-16, compiled, pending human playtest):**
  - **One-Button World Ping (`G` / Middle-Mouse / Left-Stick Click):** Replicated 3D-projected engraved brass diamond with context label (`FOE SPOTTED`, `RIVAL HERE`, `WEAPON HERE`, `AIR VENT`, `PUSH HERE`) and distance in metres (`FirebirdCharacter.cpp`, `FirebirdHUD.cpp`).
  - **One-Button Bell Salute (`T` / `B`):** Rings the brass hand-bell with warm Ashgate cheers on teammates' HUDs; ringing back within 4 seconds triggers **BELL HARMONY** (`+12%` run speed for 5 s).
  - **Post-Match Honors Plaque ("Who Did What"):** Engraved brass awards strip on round-end (`SHARPEST SHOT`, `BRASS RICOCHET`, `LIGHT BEARER`, `BELL RINGER`, `SKY WALKER`, `DAMAGE DEALT`) (`FirebirdHUD.cpp`).
  - **1-Key Instant Rematch & Day ↔ Night Flip:** Pressing `R` (`A` on pad) restarts immediately; pressing `N` (`Y` on pad) flips Day ↔ Night on paired maps (`L_TownTwinDay ↔ Night`, `L_TownSubwayDay ↔ Night`, `L_Town ↔ Fire`) (`FirebirdCharacter.cpp`).
- **Remaining:**
  - **Optional short radio cues** (Riley / Odo) responding to pings and harmony salutes without cluttering combat.
- **Done when:** A 2–4 player family LAN session uses Ping and Bell Salute organically, laughs at the round-end awards, and hits Rematch back-to-back at least three times.

---

### Track 3 — Art Cohesion & Dressing Proven Arenas to `golden-day.jpg`
*Goal: Zero weak/placeholder assets on screen; every played arena matches the sunlit Tartarian stone, brass, and copper-dome look.*

- **Built (2026-12-17):**
  - Golden-day Town spine (`Market`, `Canal`, `Square`, `Palace`, `Bell Engine Vault`), all 6 PBR Period/Aether weapons (`arms` 74/74 checks PASS), and Clockwork Hound.
  - **100% Grounded Human Rebuilder Crews (retired all stone & metal-robot bodies):** Following `STYLE_GUIDE.md` ("Enemies are people, the Rebuilder crews, in leather, cloth and goggles. Not shells, demons or stone") and `docs/evidence/look-target/golden-day.jpg`, removed all procedural metal-robot meshes and wired **every humanoid enemy** onto the real draped-cloth human Rebuilder meshes (`/Game/FirebirdMen/SK_FB_Torchman` & `SK_FB_Warden`, full human mocap, zero floating sci-fi rings): **Torchmen**, **Wardens**, **Scorched Arsonists (Horde/Risen)** in ash-charred coats, **Rebuilder Foremen (Bellkeeper)** in tall deep oxblood-crimson greatcoats, **Heavy Rebuilder Enforcers (Giant)** in towering slate-blue Stripper greatcoats, and **Overseer Captains (ForgeTitan / IronColossus / BellGiant)** in colossal charred-walnut / slate / burgundy greatcoats. Verified via `brains -Portraits` screenshots (`captures/ue/brains-20261217-132816/`).
  - Playable gray-box Step 0 arenas (`L_TownTwinDay`/`Night`, `L_TownSubwayDay`/`Night`) built on `BAY = 350` / `TIER = 401` scales.
- **Remaining:**
  - **Build bespoke 3D meshes from the locked 4-Family Tartarian Enemy Direction** (`art/concepts/enemy_*.jpg`, approved 2026-12-17 with Phoenix's weapon/power revisions — *no bells, no hammers, no wind-up key on Sentinel*):
    1. **Tartarian Giant** (12-ft ancient human-giant in layered wool/leather + bronze brow circlet, armed with a colossal 1870s **Brass-Banded Heavy Wall-Gun / Siege Cannon-Rifle** & shell bandolier).
    2. **Mudflood Undead (`Risen`)** *(locked as-is)* — gaunt 1880s mud-caked Victorian burial coat, linen wraps & cracked spectacles (kid-safe, zero gore).
    3. **Rebuilder Foreman (`Bellkeeper`)** — oxblood waxed trenchcoat, double leather rain-cape, wide-brim hat, brass goggles, armed with an **Engraved Brass-Receiver Double-Barrel Coach Shotgun** & waist revolver.
    4. **Aether-Heart Automaton Sentinel** — intricate `Clockwork Hound`-family riveted brass & forged iron horology automaton with pleated leather bellows, optical glass eyes, **blown-glass deep-ruby Red Mercury chest heart** softly glowing as it harvests ambient aether (no wind-up key), carrying an **Aether Coil Carbine**.
  - **Dress the fun-verified arenas (`Twin Yards`, `Central Station`, and Town stand-ins):** Swap gray-box blocks and plain stalls/barricades/fountain for scanned Megascans stone, arched masonry, wrought-iron railings, brass signage, wood trim, dust motes in sunbeams, and drifting night embers — only *after* human playtest confirms the gray-box layout is fun.
  - **Close open Studio NO/almost grades:** Re-capture and re-grade levels in `GamesOS/projects/firebird-coop` until every shipped arena scores **Good** or **Love** beside `docs/evidence/look-target/golden-day.jpg`.
- **Done when:** Zero stone-placeholder enemies remain in play, and Phoenix/Nix rate the dressed arenas **Good** or **Love** in the Studio while 4-player combat holds ≥ 60 FPS at 1920×1080.

---

### Track 4 — Connected Fractal Ashgate & Live True-Earth World Simulation
*Goal: Deliver Firebird's unmistakable signature — one continuous multi-strata city under a real computed sky that the entire Realm network shares and improves.*

- **Built (2026-12-16):**
  - True-Earth **`FFBRealmSky`** + **`AFBRealmSkyActor`** in Firebird C++ passing **440/440 golden vectors** (`sun 0.0062°`, `moon 0.639°`), driving live sun/moon light, sky atmosphere, fog, lanterns, Outer Domes (`fb.sky`), and 288 vault stars + 5 wanderers.
  - Physical 1870s **`AFBLaunchVent`** pneumatic vents and Stratum `-1` **Central Station** (`L_TownSubwayDay`/`Night`) aligned to surface coordinates.
  - **Canonical `ashgate-world.json` (`gamesos/ashgate-world/v1`)** in `GamesOS/engine/lila-foundation/data/ashgate/` (mirrored to `Content/Firebird/Data/Ashgate/`) + standalone 3D Seam Solver validator (`tools/validate_ashgate_world.py`: **142/142 checks PASS** across 8 districts, 14 gates, 12 slices).
  - **Runtime Named `AFBGate` & `AFBAshgateWorld` C++ 3D Seam Solver** (`FBGate.h/.cpp`, `FBAshgateWorld.h/.cpp`, live `fb.slice` / `fb.gate` / `fb.gates` commands, LAN-replicated) placed live in `L_TownSubwayDay`/`Night` and `L_TownTwinDay`/`Night`.
  - **Step 3 — Runtime `FBHour:` Prop/Route Sockets, Breachable Gates & Persistent `FFBMatchMarks` (2026-12-17, compiled, bot-playtested 15/15 PASS, visually verified; pending human playtest):**
    - `AFBAshgateWorld` swaps tagged `FBHour:<hours>` props/cover/lights/trains/vents/lantern-globes live in-place (`H` hotkey Solo/Host or `fb.hour <dawn|day|dusk|night>`) alongside `AFBRealmSkyActor` with zero map reload in both **`Twin Yards`** and **`Central Station`**.
    - Shootable/breachable `AFBGate` barricades (`gate_twin_mid_breach` in `Twin Yards` Night) shatter after sustained Sixgun fire with wood splinters & crack audio and record persistent `BreachedGates` marks; Dawnheart lantern kills record persistent `LitLanternNames` marks that survive across hour shifts (`fb.marks` / `fb.clearmarks`).
    - Live automated playtest runner **`-Scenario ashgate`** (`FirebirdAutomationAshgate.cpp`, `ue-capture.ps1`) verified **8/8 checks PASS** on `L_TownTwinDay` and **7/7 checks PASS** on `L_TownSubwayDay` (clear spawns/sites, Ping & Salute, live Day ↔ Night velvet starlit dome + moving 1870s brass train + unbarring culvert gates, smashing & persisting `gate_twin_mid_breach`, and pneumatic vent launch to `Z = -620` over the `-780` mezzanine).
- **Remaining (full build sequence in [WORLD_PLAN.md](WORLD_PLAN.md) §9):**
  - **Wire `AFBGate` + `FBHour:` across main surface town (`build_town.py`)** and build physical stair shafts connecting Surface Square directly down into Central Station.
  - **Single Master `L_Ashgate` (Steps 4–5):** Retire duplicate `L_Town*` copies to stay well under GitHub's 2 GB package limit.
  - **Expand Organic Fractal Pockets & Second Realm Consumer (Steps 6–8):** `Weavers' Row` + Two Goals mode, `Switchyard`, `Cooperage`, `Scaffold`, live in-match Day → Night progression, and wiring a Godot/browser consumer to `ashgate-world.json`.
- **Done when:** One master `L_Ashgate` runs Day, Night, Outer Domes, surface + subway slices, and live Day → Night transitions across LAN at ≥ 60 FPS under 2 GB, and a second Realm network tool loads and validates `ashgate-world.json`.

---

## Permanent Styling & Texture Regression Gate (Applies to All Tracks)
- **Automated check:** `python tools/check_style_regression.py` (56 checks) + automatic log audit on every `tools/ue-capture.ps1` run (with `r.Streaming.FullyLoadUsedTextures 1`).
- **Rule:** Never ship flat `Constant3Vector` architectural materials on Ashgate districts (`build_twin_yards.py`, `build_subway.py`, `FBGate.cpp` all consume canonical scanned world-aligned `/Game/Firebird/Materials/Town/M_TW_*` PBR materials including `M_TW_Wood`); never let weapons/hands fall back to untextured `SM_FB_EmberGauntlet` or blow out metallic brass under `ViewFill` (`0.15 cd` hip, dimmed to `0.03x` on long-gun aim).
