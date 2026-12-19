# Level Design Card: Stratum `-2` — The Sunken Vault

**Conforms to:** `GamesOS/docs/LEVEL_DESIGN_CODEX.md` (U1–U12, M0–M9), `DESIGN_BENCHMARK_SPEC.md`, and `GAME_AUDIO_STANDARD.md` (GA-1..GA-9).
**Parent District:** `Central Station` (`L_TownSubwayDay` / `L_TownSubwayNight`, `Z = -1240` → `-2040`).
**Live Playtest Warp:** `.\tools\ue-moment.ps1 sunken_stairs` (or `fb.moment sunken_stairs`).

---

## U1 — One Idea (≤ 5 Words)
**Voluntary descent; escape before taken.**

## U2 — Four Beats (Kishōtenketsu)
| Beat | Space | Elevation | Player Feel & Rule |
|---|---|---|---|
| **I — Introduce** | Grand Chiseled Marble Stairwell (off South Platform / South Culvert) | `Z = -1240 → -1720` | **Safe first appearance (U3):** No locked door behind you. Antique-bronze threshold strip + distant Red Mercury altar + Stalker silhouette visible far below. You can turn around anytime. |
| **D — Develop** | The Buried Marble Gallery | `Z = -1720` | Luxury Carrara columns half-submerged in mirror-black water with tilted broken column drums; lone frosted-quartz Radium sconces sputter as `Alertness` rises; behind-the-back flank footsteps and Stalker column-peek gaze freezes (`0.35 s`) warn before it hunts (**U5**). |
| **T — Twist** | Forbidden Red Mercury Relic Altar (Deep Vault Floor) | `Z = -2040` | Grabbing the Epic weapon from the altar immediately triggers `TriggerRelicTwist()`: `Alertness = 1.0`, every vault sconce plunges into dying blackout flicker, a sub-bass bronze warning tolls, and **The Buried Stalker** rushes to cut off the marble stairs. |
| **C — Conclude** | Sprint / Dash Escape Back Up to Central Station Light (or Co-op 20 s Taken Alcove Rescue) | `Z = -2040 → -1140` | Passing `Y > -1460` breaks the Stalker's boundary cleanly — it stops at the shadow line while you keep the Epic Relic upstairs (**U12 peak-end relief**). If caught in Solo: `1.65 s` camera-roll drag into blackout, dropping a glowing fallen lantern where you fell (**U6 cheap retry** at stair checkpoint). If caught in Co-op: dragged to the iron-barred **Taken Alcove** with a 20 s squad rescue ping (**M7**). |

## Visual & Character Lock (Game Studio Verdict)
- **Architecture:** 2K veined Carrara white marble (`M_TW_CarraraMarble`), polished Nero Marquina black marble (`M_TW_NeroMarble`), 16-flute sculpted columns (`SM_FB_FlutedMarbleCol`), mirror-black standing water (`M_TW_BlackWater`), antique bronze accents (`M_FB_Bronze`), zero neon.
- **Predator Look (Nix Studio Verdict 2026-12-18):** `sunken-vault-buried-stalker` egg-head Blender sculpt rated **`NO`** — permanently rejected. `AFBBuriedStalker::Body()` is locked to the dark drenched oiled-leather hooded silhouette (`SK_FB_Torchman`, matching Phoenix's `"money"` lock on `titan-1.png`), scaled gaunt & towering (`~2.75 m`) with zero torch flame.

## Audio Contract (`GAME_AUDIO_STANDARD.md` GA-5)
- **Concourse Upstairs (`AudioVolume_Cathedral`):** Lofty grand marble hall reverb (clear reflections).
- **Stratum `-2` Below (`AudioVolume_SunkenVault`):** Damp, dark flooded-cistern reverb amplifying wet footsteps, distant bronze hums, and Stalker scrapes.

## Evidence Honesty Table (Design Bench `PASS` vs `UNMEASURED`)
| Check | Evidence Class | Current Status |
|---|---|---|
| Vault floor solid, no pit-fall reset at `Z = -2040` | `[auto]` | **PASS** (`FirebirdCharacter.cpp` `-3000 cm` floor) |
| Stairwell + Deep Vault pixel variance & non-blank | `[auto]` | **PASS** (`check_style_regression.py --shots-dir`) |
| Stalker spawns, builds dread, triggers Relic Twist & Taken drag | `[bot]` | **PASS** (`FirebirdAutomationAshgate.cpp` Stage 4) |
| First-time player actually hesitates at the top of the stairs & feels scared | `[human]` | **UNMEASURED** (awaiting Phoenix / Nix human playtest via `.\tools\ue-moment.ps1 sunken_stairs`) |
| Co-op 20 s Taken Alcove squad rescue tension | `[human]` | **UNMEASURED** (awaiting 2-player LAN test) |
