# True-Earth Sky-Clock Lighting Standard (`gamesos/sky-lighting/v1`)

> **Core Law (Phoenix Directive):**
> *Lighting is a single solved simulation law driven strictly by the True-Earth Sky Clock — identical across the entire world and consistent across all GamesOS games (Unreal 5.8, Godot 4.7, Three.js / Web).*
> **Zero per-map lighting overrides. Zero fake per-room ambient hacks.**

---

## 1. Why Lighting Is a Solved Platform Problem

Previously, every game — and every individual map — invented its own directional intensities, skylight fills, fog colors, and post-process exposure tweaks:
- One map looked crisp while the next looked blown out (`SkyLight = 4.8` flooding shadow cavities white under Lumen GI).
- Night looked almost as bright as Day because `AutoExposureBias` was pushed *higher* at Night (`1.50`), fighting the moonlit dark.
- Moving between Firebird (UE 5.8), Living Quarry / Guildfront (Godot 4.7), and Bellwake (Three.js) broke visual continuity even though all three already share `realm-core.json` and `world_laws.json`.

**The Fix:** Split world lighting into two clean layers:
1. **Layer 1 — Astronomy (Already Solved):** `realm-core.json` + `world_laws.json` + `firmament.json` compute `(sun.alt, sun.az, moon.alt, moon.az, stars, wanderers, hour, governor)` from `(lat, lon, unix, dome_id)`.
2. **Layer 2 — Sky-Clock Lighting Law (Now Solved):** [`sky-lighting.v1.json`](file:///d:/Phoenix/nix-code/games/firebird-ue/engine/Content/Firebird/Data/Realm/sky-lighting.v1.json) maps `(sun.alt, sun.az, moon.alt, moon.az, dome_id)` through ONE continuous Hermite-smoothed physical table into:
   - Primary Sky Body Directional Light (Sun when visible, Moon when Sun has receded, Firmament Starlight when both are absent)
   - Disciplined Sky Ambient (`SkyLight` `0.16..1.00`, NEVER `4.8`!)
   - Sky Zenith / Horizon & Atmosphere Luminance (Charter rule: *a lit ceiling, never black*)
   - Exponential & Volumetric Fog (Charter rule: *horizon at eye level, by haze*)
   - Locked Camera Exposure & Golden Town Film Grade (`saturation 1.08`, `contrast 1.05`, `bloom 0.45`, warm day gains; set 2026-12-19 back to Phoenix's 12-16 look pick, picture C `docs/evidence/look-target/golden-day.jpg`)
   - Practical Lamp Threshold (`sun_alt_deg < 11.5°` turns street lanterns, chandeliers, and backlit windows ON automatically)

---

## 2. How One Single Light Makes Every Scenario Make Sense Naturally

Because `SkyLight` is physically disciplined (`0.16` at Night up to `1.00` at High Day) and Lumen GI + Virtual Shadow Maps trace real occlusion, **architecture itself creates every scenario's mood automatically**:

| Scenario | Geometry | What the Single Sky Clock Produces Naturally |
| :--- | :--- | :--- |
| **Open Plaza (`Twin Yards`)** | Open to sky dome | **Dawn (05:12):** Long East marble shadows, volumetric mist, lamps still warm.<br>**Day (13:00):** Crisp veined Carrara slabs, deep shaded North Arcade, lamps OFF.<br>**Dusk (18:36):** Opposite West raking amber shadows, Moon rising East, lamps ignite.<br>**Night (23:00):** Silver-slate moonlight (`33.8°`) carving deep shadow pockets; warm brazier & lanterns anchor combat. |
| **Covered Arcade / Colonnade** | Solid roof, open side arches | Naturally 2–3 stops darker than the open plaza by real GI occlusion — becomes a dark tactical flank by Day and a warm lantern-lit shelter by Night. |
| **Underground Skylight Hall (`Central Station`, Stratum `-1`)** | Solid vault roof with 3 open overhead street grates (`6.4 m × 10.4 m`) | Real Sun/Moon shafts + volumetric haze + `FBSkyBounce` aperture bounce pour strictly through the 3 grates; mezzanine overhangs stay deep & moody by Day and hand over to grand bronze chandeliers + moonlight by Night. |
| **Sealed Subterranean Vault (`The Sunken Vault`, Stratum `-2`)** | Solid ceiling, zero sky apertures | **100% occluded from the sky at ALL hours.** Pitch-black flooded black marble carved only by flickering frosted-quartz Radium sconces and the crimson Red Mercury relic altar. |

---

## 3. Canonical Equinox Anchor & 4 Playable Sky-Clock Hours

On Summer Solstice (`2026-06-21`), True-Earth's `bend` horizon (`8,597 mi`) keeps the midnight sun at `+4.4°` above the northern rim at latitude `40.585°`. Using **Autumn Equinox (`2026-09-22T00:00:00Z`)** as the canonical simulation day gives every district true 24-hour contrast AND a high silver Moon (`+33.8°`) at Night:

| Hour Preset | Local Solar Time | True-Earth Sun Alt / Az | True-Earth Moon Alt | Lamps | Feel |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`dawn`** | `05:12` (`5.2h`) | `+7.9°` (East) | Below horizon | **ON** | Cool slate-blue sky, low raking champagne sun from East, misty alleys, departing night watch. |
| **`day`** | `13:00` (`13.0h`) | `+50.9°` (South-SW) | Below horizon | **OFF** | Crisp editorial monochrome luxury marble, sharp shadows, open skylight shafts. |
| **`dusk`** | `18:36` (`18.6h`) | `+7.5°` (West) | `+27.5°` (East) | **ON** | 180° opposite raking amber light from West, rising Moon, chandeliers & street lamps ignite. |
| **`night`** | `23:00` (`23.0h`) | Gone (`None`) | `+33.8°` (South-W) | **ON** | True velvety dark sky dome with stars & wanderers, crisp silver moonlight, warm sanctuary lamps. |

*Note: Continuous time progression (`fb.skyrate 600`) and ANY date/latitude/Outer Dome smoothly evaluate the exact same stop table — zero hard step pops!*

---

## 4. Cross-Engine Parity Contract (GamesOS Platform)

All GamesOS engines read the exact same [`sky-lighting.v1.json`](file:///d:/Phoenix/nix-code/games/firebird-ue/engine/Content/Firebird/Data/Realm/sky-lighting.v1.json) table and apply only their thin `engine_scales` unit bridge:

| Engine | Consumer | Unit Bridge (`engine_scales`) |
| :--- | :--- | :--- |
| **Unreal Engine 5.8 (Firebird)** | `AFBRealmSkyActor::ApplySky()` | `directional_max_lux: 8.8`, `sky_light_scale: 1.0`, `sky_bounce_max_intensity: 95.0` |
| **Godot 4.7 (Living Quarry / Guildfront)** | `RealmSky.lighting_at()` (`lila-foundation`) | `directional_max_energy: 1.65`, `sky_light_scale: 0.78`, `fog_density_scale: 0.85` |
| **Three.js / Web (Bellwake)** | `SkyDome.update()` (`sky/dome.ts`) | `directional_max_intensity: 2.6`, `hemi_light_scale: 0.85` |

### Fixture Tag Contract (Unreal / Ashgate)
- **Zero Modern LED Whites (Candlelight Law):** This world never has modern bright-white LED fixtures. Every `FBLantern` point light is enforced by `sky-lighting.v1.json -> candlelight` to **1900K warm tallow/oil candlelight (`RGB [1.0, 0.42, 0.12]`)**, soft flame `SourceRadius = 24 cm`, and capped intensity (`<= 18.0`) so white Carrara marble never blows out into harsh LED hotspots.
- **`FBLantern`**: Any practical street lamp, table lamp, wall sconce, or chandelier point light. Automatically switches ON when `Sun.Alt < 11.5°` (Dawn, Dusk, Night) and OFF in High Day — unless permanently ignited by a player match mark (`LitLanternNames`).
- **`FBSkyBounce`**: Optional skylight-aperture bounce light placed *only* directly inside physical sky openings (e.g., Central Station's 3 overhead street grates). Automatically scales its exact color & intensity from the sky clock's evaluated sun/moon/sky output (`0.0` in sealed rooms, bright crisp ivory in Day, warm amber at Dawn/Dusk, cool silver-slate under Moonlight).
- **`FBHour:<hours>`**: World-state geometry swaps (market stalls vs. night wagons, parked Day train vs. cleared Night track, night rooftop plank bridge) — never used to hack global sky exposure!

---

## 5. Verification Checklist
1. `FB_REALMSKY_TEST PASS 440/440` golden astronomical checks remain green.
2. `FB_SKY_LIGHTING` logs loaded stop count (`5`), active dome, evaluated `sun_alt`, `sky_intensity`, `exposure_bias`, and `lamps` state on every hour shift.
3. Live 4-hour capture (`dawn`, `day`, `dusk`, `night`) from the exact same camera on **both** outdoor `Twin Yards` and underground `Central Station` + sealed `Sunken Vault` proves:
   - Zero blown-out white marble in High Day.
   - True shadow contrast & directional flip between East Dawn and West Dusk.
   - True velvety dark Night carved by Moonlight & warm lamps (never washed out by over-exposed ambient).
   - Pitch-dark Sunken Vault regardless of outdoor hour.
