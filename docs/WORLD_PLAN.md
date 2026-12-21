# One world: Fractal Ashgate under the True-Earth Dome

[Odo's Quay](LEVELS.md#odos-quay) is the south freight crossing between
the market and the inner gate. The customs ledger and stranded bronze
bells lead into Odo's warning about the carts. The whole trip takes
place on the campaign road without loading another map.

The [playable street index](LEVELS.md#build-the-next-street) distinguishes
the shared market at two hours from the separate Row map. Use the
[component table](PRIMITIVES_REFERENCE.md#street-and-weapon-components)
when promoting a route, encounter or weapon finish to another district.

Phoenix's words, 2026-12-16:
- *"model all call of dutys levels, and counter strike levels too, as far as the design maybe. Then we could style the levels in our game style, and combine them all into one big arena thats all one place that locks and unlocks sections depending on the gametype. and change the stuff in the map based on the time of day, at night time things get moved in things get moved out, the level changes, while still staying the same framework [...] the boundaries the players play within that world also determine what the scene is like, where the holes are"*
- *"for fire bird, look at the simulation in true-earth, we could make this into a kind of simulation that becomes a level. under the dome, with the projection sky. and the time of day changing the things around the levels so theres unlimited possibilities, and the levels built like a fractal, no matter where you play, what section you wall off or designate as the playing ground and out of bounds, you always hit a banger level with a cool balance to it in every area"*
- *"we can make layers, make an underground, make a second story or whatever [...] overlay all these maps together in the good balance with spaces between them to move and interact, all styled like this place Ashgate, usable by other games in the network, and those games can improve it, like its own simulation the other games can plug into"* (spelling tidied).

**Status:** Master blueprint & build spec. Step 0 (`Twin Yards`), Step 1 (`RealmSky` C++ + 440 golden vectors), the Stratum `-1` Central Station subway, Canton Lantern Quarter, Harbor Wharf + Dirigible Mooring Spire, `FBWorldDrama`, and the zero-reload `FBState:` Fire & Rebuilding engine are built; see [MASTER_NODE_ROADMAP.md](MASTER_NODE_ROADMAP.md) for the N0–N9 dependency graph, [PRIMITIVES_REFERENCE.md](PRIMITIVES_REFERENCE.md) for the reusable C++/Python/JSON builder kit, [REBOOT_LOG.md](REBOOT_LOG.md) for current proof, and [QUALITY_TRACKS.md](QUALITY_TRACKS.md) for the four 4.5-star upgrade tracks. Read [LEVELS.md](LEVELS.md), [STYLE_GUIDE.md](../STYLE_GUIDE.md), `D:\TE-Code\ProductOS\GamesOS\docs\TRUE_EARTH_WORLD_SYSTEMS.md`, and `D:\TE-Code\ProductOS\GamesOS\tools\world\README.md` first.

---

## 1. What It Will Look Like When We Hit It (The Target Experience)

If we hit every mark in this plan, a player launching Firebird experiences **one living Tartarian star-city inside a real sky simulation**, where any slice of the city at any hour plays like a hand-crafted classic FPS map:

1. **Look up — the Dome & Projection Sky are real, not painted.**
   Overhead sits the computed firmament vault driven live by True-Earth's `RealmSky` math (`realm-core.json`). The sun, moon, stars, pole star, and seven wanderers move across the vault on the Sky Clock, casting real directional light and long shadows across warm sunlit limestone, wet paving, aged brass, and green copper domes. Zero neon — all light comes from the sun, sky, fire, and warm gold lanterns ([STYLE_GUIDE.md](../STYLE_GUIDE.md)). Switching the match to an Outer Dome (*Ogygia*'s near-endless twilight, *Muspell*'s fixed burning overhead sun, *Niflheim*'s low pale sun, or *Cimmerian*'s sunless lantern night) transforms the entire look and feel from parameters alone.
2. **Stand at one corner across four hours — the street transforms around you.**
   - **Dawn:** Cool mist, low golden rays, supply wagons and market stalls rolled into the street — tight close-quarters lanes where shotguns and the Bell Blaster shine.
   - **Midday:** Wagons cleared to the curb, awnings open, bright sunlit stone — long sightlines across the square rewarding the sixgun, carbine, and long rifle.
   - **Dusk:** Timber barricades and carts pinch the canal bridges down while side courtyard shutters unbar — flank-heavy fights in warm sunset light.
   - **Night:** Heavy iron portcullises shut select daytime arches, warm street lanterns and bonfires carve pools of combat out of deep shadow, and night-only routes (burned timber ramps, cellar doors, upper planks) open up.
3. **Look at any boundary — it frames a living world, never an invisible wall.**
   Every shut gate is a real physical barrier (overturned wagon, timber barricade, dropped iron portcullis, rubble) with sight-holes **past** it into the rest of Ashgate. You still see the Great Dome, the bell tower, neighboring roofs, canal masts, and burning streets beyond the edge — so sliding the play boundary one block over gives you a totally different skyline, centerpiece ("weenie"), and emotional scene.
4. **Pick a 3D slice — horizontal AND vertical — and it plays fair. People pick the bangers.**
   Lead with **curated, named signature slices (80%)** built for legendary callouts and tight spawns (*First Torches*, *The Last Bridge*, *Twin Yards*, *Under the Dome*, *The Cistern*), backed by **live mid-match expansion & custom slices (20%)** (gates blowing open in Zombies/Siege/Mission, or the host drawing a contiguous slice). Districts are **organic Tartarian shapes** (curving canal, slanted bazaar, star-plaza) snapped together via standardized Portal Seams with breathing spaces between them — never a sterile square checkerboard. A checker can prove a slice is *fair*; only people playing it can say it is *fun*, so the slices players love become the named defaults.
5. **The city remembers what *you* did between rounds (the Firebird twist).**
   The Sky Clock isn't the only force changing Ashgate. Player actions leave real marks across rounds of a match: reclaim a street and its **warm gold lanterns stay lit** into Night rounds, pushing back the dark; crack a timber barricade or drop a burning roof beam and that shortcut stays open for the rest of the match. Classic CoD/CS gunplay + True-Earth Sky Clock + Lila *Resonance* and *Remembering* colliding in one living place.
6. **One shared Ashgate simulation that the whole Realm network plugs into — and improves together.**
   Ashgate is not locked inside Firebird. Its canonical layout, 3D strata, gates, hour-pieces, and `RealmSky` clock live as an engine-agnostic world simulation in `GamesOS` (`Lila Foundation`) alongside `realm-core.json`. Firebird (Unreal), Living Quarry / Buried City / First Node / Academy (Godot), and web simulators all plug into the same Ashgate — and every game's upgrades (Firebird's battle-tested streets, Buried City's underground strata, First Node's bell grid) make Ashgate better for every other game.
7. **One LAN packet keeps every player in the exact same reality.**
   Host broadcasts `{DomeId, UnixTime, TimeScale, ActiveCells, ActiveStrata, MatchMarks, Mode}` — every player sees the exact same sun angle, stars, shadows, moved wagons, open/shut gates, and relit lanterns, at ≥ 60 FPS on 1920×1080 household PCs.

---

## 2. What Exists Today

| Piece | Where | Today |
|---|---|---|
| One town, gate to dome | `tools/editor/build_town.py` + `town_kit.py` | Same coordinates across six maps (`BAY = 350 cm`, `TIER = 401 cm`) |
| Hours | `MOMENT` and `LIGHT` in `build_town.py` | `road, dawn, day, dusk, fire, ash`: static sun/fog, fires, and rubble baked per `.umap` |
| Locks | `closed(moment)` in `build_town.py` | Static barricades baked when each `.umap` is built |
| Who plays where | `engine/Source/Firebird/Private/FBTownPlaces.cpp` | One `FFBPlace` row per `.umap`: bounds, enemy spots, Titan spots, gun spots |
| True-Earth Sky Engine | `ProductOS/GamesOS/engine/lila-foundation/` | `realm_sky.gd` + `realm-core.json` (440 golden vectors) + `world_laws.json` + `firmament.json` (Godot only; not yet in Firebird C++) |

**What is missing to hit the vision:**
1. Porting True-Earth `RealmSky` + the projection firmament dome into Firebird C++ (driving lighting, sky, and time live).
2. Moving from 6 duplicated `.umap` copies to **runtime named Gates + Hour Pieces** in one master world (`L_Ashgate`).
3. Structuring Ashgate as a **Fractal Cell Lattice** with an **Automatic Seam Solver** and **Slice Balance Validator**.
4. Building the new classic-inspired districts and bringing PvP modes (Duel, FFA, Two Goals) + dynamic time progression into the town.

---

## 3. The True-Earth Simulation Under the Dome (`RealmSky` in UE 5.8)

The source of truth stays in `true-earth` and its exported snapshots in `D:\TE-Code\ProductOS\GamesOS\engine\lila-foundation\data\`:
- `realm-core.json` (`true-earth/realm-core/v1`) — flat-plane geometry (`M = 69.1 mi/deg`, `sunH = 6000`, `moonH = 5556`, `starH = 5400`, `dome = "vault"`, `light = "bend"`, `aim = "lean"`), precession, pole stars, and **440 golden verification vectors**.
- `world_laws.json` (`gamesos/world-laws/v1`) — the 7 Governor hours (`Saturn, Jupiter, Mars, Sun, Venus, Mercury, Moon`) and the Outer Domes (`realm, meropis, islanders, ogygia, jotunheim, muspell, niflheim, pushkara, land_of_gold, cimmerian, elysium, silver_lands`).
- `firmament.json` (`gamesos/firmament/v1`) — offline star catalogue and sampled wanderer tracks.

### What we port to Firebird C++
- **`FFBRealmSky` (`FBRealmSky.h/.cpp`)**: Pure deterministic math module matching `realm_sky.gd` 1:1 (`PlaneXY`, `PlaneSees`, `Elevation`, `AimTurn`, `SunGround`, `MoonGround`, `SunSeen`, `MoonSeen`, `PoleStar`, `Age`, `GovernorAt`, `UseDome`).
- **Golden Vector Contract Test**: Automated test running all 440 golden vectors from `realm-core.json` inside Firebird (sun within `0.006°`, moon within `0.64°`, exact pole stars and ages). Per `TRUE_EARTH_WORLD_SYSTEMS.md` §5, a port that passes the golden vectors *is* the same engine.
- **`AFBRealmSkyActor` (`FBRealmSkyActor.h/.cpp`)**: Level actor placed once in Ashgate that reads `FFBRealmSky` at the match's `{DomeId, ObsLat, ObsLon, UnixTime}` and drives:
  1. **The Projection Sky Dome** — a custom inverted-vault mesh + dynamic material above Ashgate projecting the computed sun, moon, pole star, starfield, and seven wanderers directly onto the firmament overhead (never a static painted skybox).
  2. **Physical World Lighting** — `DirectionalLight` (sun azimuth/altitude/color temperature, swapping cleanly to cool moonlight below horizon), `SkyAtmosphere`, `SkyLight` real-time capture, `ExponentialHeightFog` (dawn mist, midday clarity, dusk warmth, fire smoke), and exposure bias.
  3. **Street Lanterns & Fires** — automatically responds to sun elevation & Governor hour; winning a zone relights its warm gold street lanterns (Lila *Resonance* law).
  4. **Hour-Phase Signal** — broadcasts discrete hour buckets (`Dawn`, `Day`, `Dusk`, `Night`, `Ash`) plus continuous solar elevation (`0..1`) to every `AFBHourPiece` in the town so wagons, stalls, shutters, gates, and barges reconfigure cleanly between rounds or at match start.
- **Outer Domes & Governor Hours (Unlimited Match Flavors)**:
  - Any dome in `world_laws.json` works immediately as a match atmosphere/climate preset without authoring new skyboxes (e.g., *Ogygia* = 23-hour golden twilight; *Muspell* = fixed burning zenith sun; *Cimmerian* = no sun, pure fire & lantern combat).
  - Governor hours can apply subtle, fair arena resonances (e.g., Moon hour widens relit lantern light and Bell Blaster tone reach — obeying `world_laws.json`: *"No action requires waiting for it."*).
- **LAN Replication**: Host replicates `FFBWorldClockState { FName DomeId; double UnixTime; float TimeScale; uint32 ActiveCellMask; }` on `AFBHall`. Every client evaluates the exact same deterministic `FFBRealmSky` state locally with near-zero bandwidth.

---

## 4. The 3D Fractal City: Organic Topology, Focused Strata & Breathing Space

Cutting random boxes out of an ordinary city breaks FPS balance (dead ends, spawn traps, cramped clashes). At the same time, forcing every district into a rigid square checkerboard destroys the charm of real CoD/CS classics (*Dust2, Inferno, Carentan, Crash*), which thrive on **curves, crooked alleys, grand diagonal sightlines, and irregular landmarks**.

**The solution: Fractal *Topology*, Organic *Geometry*.**
Ashgate is built as a **topological graph of self-similar combat pockets** scaled to the Tartarian kit (`BAY = 350 cm`, `TIER = 401 cm`). Districts take natural, memorable shapes (a curving canal, a slanted market street, a star-fort square, a towering dome terrace) and snap together cleanly via standardized **Portal Seams** with deliberate **breathing spaces** between them.

### Three Disciplined Vertical Strata (Built for 2–4 Player LAN Intensity)
Firebird is played heavily by **2 to 4 players on household LAN**. Building three full-size mazes on top of each other would turn 2v2 into 40 seconds of hide-and-seek. Instead, verticality stays **focused toward the street** (like *Nuke* and *Crash*):

| Stratum | Elevation | Density Rule | What Lives Here | True-Earth / Gameplay Role |
|---|---|---|---|---|
| **Stratum +1: Upper City** | `Z = +401 to +900 cm` | **Selective exposed perches** (not full indoor mazes) | Second-story shuttered rooms, arcade roof walks, bell-tower windows, palace galleries looking *down* onto Street `0` | High ground that commands the street while staying exposed to counter-fire and reachable ≥ 2 ways |
| **Stratum 0: Street Level** | `Z = 0 cm` | **Primary full combat stage** | Main lanes, markets, canal bridges, courtyards, town squares, **connective plazas & alleys between blueprints** | Fast, constant contact; 3-lane gunfights, wagons/stalls/barricades, objective sites |
| **Stratum -1: Underground (The Ashgate Underway)** | `Z = -1240 to -60 cm` (track -1240, platforms -1140, mezzanine -780, ceiling under the street slab; shallow cellars like Twin Yards sit at -340) | **Quake-paced transit stations + fast flank shortcuts** (never an endless empty maze) | **1870s vaulted pneumatic subway** (Beach 1870 Broadway canon in `THE_OUTER_DOMES.md`), **Central Station** (*Q3DM6*-style cathedral concourse + brass overpass + pneumatic draft vents), **The Switchyard** (*Aerowalk*-style vertical hub), **Canal Undercrossing**, **Bell-Dynamo Vault** (`L_TownVault`), buried storefronts | Directly implements True-Earth **S5 (Buried Grades)** & **S8 (The Old Roads Below)**; fast Quake vertical movement + transit spine opening straight up into every surface fractal district |
| **Stratum -2: The Sunken Vault (Voluntary Horror Descent)** | `Z = -2100 to -1240 cm` (marble descent stairs -1240 → -1720, Buried Gallery -1720, Deep Taken Floor -2040) | **Optional high-dread risk/reward descent** — never forced, never locked behind you | Chiseled monochrome **Carrara & Nero Marquina marble** colonnades half-buried in mudflood silt & standing black water, sputtering frosted-quartz radium sconces, **The Buried Stalker** (`AFBBuriedStalker`), **Forbidden Red Mercury Relic Altar**, and the **Taken Alcove** | **Voluntary dread:** wide open marble stairs off Central Station's South Culvert let you descend by choice and back out anytime; the deeper you walk, the faster the Stalker hunts your footsteps/light, cuts off the stairs, and drags you into the dark (solo fatal drag dropping your relic & glowing lantern; co-op 20s rescue window in the Taken Alcove) |

Matches can lock or unlock strata independently (`VerticalGate` cellar hatches and upper stair barricades):
- *Street + Upper* (seal cellar hatches) = bright CoD town-square firefight.
- *Street + Underground* (barricade upper stairs) = gritty stealth/flank CQB with fast buried bypasses.
- *All 3 Strata* = full vertical mastery where sound, drops, and rotations decide everything.

### Connective Breathing Space Between Overlaid Blueprints
Classic map layouts should **never** be slammed wall-to-wall like Lego bricks. Between every blueprint district sit **connective spaces** (1–2 bays wide: colonnaded arcades, side plazas, canal quays, courtyard gardens, cellar corridors, roof-walk bridges) where players can:
- Switch pace from tight CQB to mid-range movement,
- Pause, regroup, revive, grab weapons, or read distant landmarks,
- Enter the next district from **multiple elevation options** (street arch, upper balcony, or underground cellar),
- Explore, interact with the town (lanterns, bells, buried clues), and feel like they are inside a real Tartarian city rather than stitched arenas.

```text
Scale 1: ORGANIC POCKET (~20-40m, fractal laws)     Scale 2: CLUSTER (2-4 Pockets + Breathing Seams)   Scale 3: THE DOME
   +---------[Portal Seam]------+                   [Market ]=={Plaza}==[Weavers]=={Quay}==[Canal ]    Radial star-city around
   |  [+1] Exposed Perches      |                       ||                   ||               ||       the Great Dome & Bell
  [P]  [0] Street + Center Anc [P]                  [TwinYrd]=={Alley}==[Square ]=={Steps}=[Palace]    Tower so every slice
   |  [-1] Fast Shortcut/Vault  |                                           ||                         has a unique horizon
   +---------[Portal Seam]------+                                    [Cistern / Vault]                 and distant "weenie"
```

### The 5 Fractal Topology Laws (Enforced on Every District / Pocket)
Every individual district obeys these five structural invariants regardless of its organic silhouette:
1. **Focused Verticality:** Ground (`Stratum 0`) plus accessible Upper perches (`Stratum +1`) and/or Underground shortcuts/vaults (`Stratum -1`) with **≥ 2 ways up/down**, always feeding sightlines and pressure back into the fight.
2. **Central Sightline Breaker:** Every pocket has a central structural anchor (fountain, market pavilion, monument, statue scaffold, barrel island, cistern shaft) that prevents straight edge-to-edge spawn snipes while creating micro-peek angles.
3. **Standardized Portal Seams + Internal Corner Loops:** Districts connect through standardized Portal Seams (street arches, bridges, alleys, cellar hatches, stairwells) AND maintain internal corner loops so sealing **any** combination of perimeter or vertical portals never traps a player in a dead-end box.
4. **Alternating Neighbor Rhythm + Breathing Seams:** Adjacent districts intentionally alternate combat spacing (*Tight Bazaar* ↔ *Open Square* ↔ *Split-Height Canal* ↔ *Elevated Terrace* ↔ *Stacked Vault*), separated by connective plazas/arcades/quays so any 2–4 connected districts automatically deliver 3-lane CoD/CS flow with room to move and interact.
5. **Timed Socket Slots + Player Marks:** Every district declares tagged Hour Piece sockets (`Cart`, `Stall`, `Barricade`, `Portcullis`, `Shutter`, `Barge`, `PlankRamp`, `CellarHatch`, `Lantern`, `Bonfire`) driven by the Sky Clock **plus** persistent match marks (relit lanterns, breached barricades, dropped beams) so both the world clock *and* the players reshape the arena. **Hard rule:** each hour must change **at least 1 route** and **at least 1 sightline** per district. New sky colors alone do not count.

### What We Borrow From Classic CoD & CS — And What We Don't
Borrow how a layout **works**: lane ratios, contact timings, vertical counters, sightline breaks, and rotation loops. **Never** trace a copyrighted floor plan or use its name, signs, or military art. Everything is authored fresh in Ashgate's Tartarian stone, timber, brass, and copper-dome style and checked against `D:\TE-Code\ProductOS\GamesOS\docs\LEVEL_DESIGN_CODEX.md` (sections M7 and 3.1).

| Classic Design Lesson | Seen In | Why It Plays Great | Ashgate District / Cell |
|---|---|---|---|
| Two goals and a contested middle | Dust II | Holding mid lets you rotate to either site first | **Market + Canal + Square** (exists; add mid connector) |
| One tight early-contest lane | Inferno | Narrow high-stakes street both sides fight for immediately | **Weavers' Row** (between Market and Canal) |
| Goals stacked on two floors | Nuke | Footsteps, vertical drops, and stairs beat raw long sight | **The Cistern** (vaulted waterworks under the Square) |
| Tiny mirrored two-house duel | Nuketown | Instant 4–6 s contact; nobody is ever lost | **Twin Yards** (off the south back street) |
| Tight crate-box chaos | Shipment | Constant short fights, quick flanks, zero downtime | **The Cooperage** (barrel & cask yard by the Canal) |
| One contested multi-entry building | Crash | High windows command the street, reachable three ways | **Bell Tower House** (corner of the Square) |
| One central climbable structure | Rust | High ground is king, but exposed from every angle | **The Scaffold** (around a half-built Tartarian statue) |
| Grand landmark + flanking wings | Pavlov / Dome | Iconic vertical centerpiece with twin side stair loops | **Palace Terrace & Great Dome** (exists; refine wings) |
| Vaulted 2-tier cathedral hall + central bridge + launch vents | Quake 3 (*Q3DM6*) | Circular vertical momentum, contested overpass, track-to-mezzanine pneumatic vents | **Central Station** (Stratum `-1` under Town Square; opens up via grand street stairs) |
| Tight stacked 3-level vertical hub | Quake (*Aerowalk / Blood Run*) | Sound-driven vertical drops and fast spiral rotations | **The Switchyard** (Stratum `-1` under Market & Twin Yards cellar) |
| Tight high-ledge pit vault | Quake (*DM4*) | Relentless close vertical duels | **Canal Undercrossing** (Stratum `-1` running under Canal banks) |

---

## 5. Ashgate as a Standalone Shared Network Simulation

Just as `true-earth` exports the sky and world-law simulation (`realm-core.json`, `world_laws.json`, `firmament.json`) into `D:\TE-Code\ProductOS\GamesOS\engine\lila-foundation\data\` so every game in the network can plug into it (`GamesOS/tools/world/README.md`), **Ashgate itself becomes a standalone, engine-agnostic world simulation** in `Lila Foundation`:

### Canonical Simulation Package (`GamesOS/engine/lila-foundation/data/ashgate/`)
- **`ashgate-world.json` (`gamesos/ashgate-world/v1`)**: The engine-agnostic master graph — every Cell `(gx, gy)`, Stratum `(-1, 0, +1)`, connective breathing seam, named Portal/Gate (horizontal + vertical), timed Hour Piece socket, Bell Grid node, buried-grade depth, and landmark coordinate.
- **`ashgate-slices.json`**: Curated match slices + custom slice grammar `{GameType, DomeId, StartHour, TimeScale, ActiveCells[], ActiveStrata[]}`.
- **`ashgate-sim` (deterministic validator & solver)**: Pure Python/JS/C++ rules (checked by golden vectors just like `RealmSky`) that solve perimeter/vertical gate sealing, hour-piece states, graph connectivity, loop count, and spawn safety for *any* engine.
- **Zero Engine Lock-In — Every Game Plugs In:**
  - **Firebird (Unreal 5.8):** Reads `ashgate-world.json` + `realm-core.json` to spawn Megascans Tartarian stone geometry, run fast FPS combat, and validate sightlines/timings.
  - **Buried City / Living Quarry / First Node / Academy (Godot):** Plug into the exact same Ashgate coordinates, buried grades, Bell Grid nodes, and `RealmSky` clock using Godot's kits.
  - **Browser Sim & Slice Bench (like `TERRARIUM.html`):** Standalone interactive viewer/simulator where you can drag play boundaries, toggle strata (`-1 / 0 / +1`), scrub the 24-hour clock, switch Domes, and test slice balance before even opening Unreal or Godot.

### Who Decides What (The Ownership Rule)
- **The shared file owns the place:** layout, cells, strata, portal positions, names, landmarks, and depths.
- **Each game owns its own play:** cover, spawns, weapon and enemy spots, timings, and which hour pieces it uses. These live in that game's own data, never in the shared file. The shared file only says where a socket is and what kind of piece fits it.
- **A change to the shared file must pass every plugged-in game's checks before it lands.** If a new Buried City tunnel breaks a Firebird slice, the tunnel moves or stays shut in Firebird; it does not land broken.
- **Firebird proves it first.** Until Step 7, Firebird is the only game that uses the file. Keep it as small as Firebird needs, and add fields for other games when they plug in.

### The Bidirectional Network Flywheel (Every Game Makes Ashgate Better)
Because all games read from and contribute back to the canonical Ashgate simulation:
- **Firebird improves combat flow:** Refining cover spacing, 2nd-story windows, flank timings, and night-route swaps upgrades Ashgate's street & rooftop architecture for every other game.
- **Buried City improves Stratum -1:** Adding documented buried storefronts, mud-flood layers, cisterns, and old transit tunnels deepens the underground arena layer that Firebird fights through.
- **First Node & Living Quarry improve world physics:** Expanding the Aether Bell Grid, resonators, lanterns, and Governor hour alignments feeds richer live events directly into Firebird's streets.
- **Cross-Game Continuity:** Following `GamesOS/tools/world/README.md` (`test_continuity.py`), relighting Ashgate's bell grid or reclaiming a district in Firebird can record a shared Realm discovery that other network games recognize.

---

## 6. How a Match Slices the World (80/20 Curated + Dynamic, Six Primitives)

**The 80/20 Mastery Rule:** Players fall in love with shooters through **shared callouts and mastery** (*"watch the barge!"*, *"he's in the Bell Tower window!"*). So 80% of play leads with **curated, named signature slices** carved from the connected city; 20% uses **live mid-match expansion** (gates opening in Zombies/Siege/Mission) and **Custom Slice ("Host Draws the Arena")** where player-loved cuts can graduate into curated defaults.

- **District / Pocket:** One organic fractal block of Ashgate with its graph ID, bounds, 2–4 named Portal Seams, timed Hour Pieces, and tagged anchors (spawns, guns, enemies, objectives).
- **Gate (`AFBGate`):** One runtime actor placed at every Portal Seam (horizontal or vertical). States: `Open` or `Shut`. When `Shut`, it deploys a believable physical barrier (timber barricade, parked supply wagon, lowered iron portcullis, cellar hatch, rubble) with **peek-through holes** so you see the living town beyond, plus clean blocking collision. Never a bare invisible wall.
- **Hour Piece (`AFBHourPiece`):** An actor or socket group tagged with the hours (and/or dome/burn state) it appears in, toggling visibility, collision, and nav-mesh cleanly.
- **Player Mark (`FFBMatchMarks`):** Persistent mid-match world changes caused by players — relit warm gold street lanterns (staying lit into Night rounds), breached barricades, dropped timber beams — replicated by the host so Ashgate visibly remembers how you fought.
- **Match / Slice (`FFBMatchSlice`):** One data row — `{SliceName, GameType, DomeId, StartHour, TimeScale, ActiveDistricts[], ActiveStrata[], ModeRules}`. That is all a new "map" needs.
- **Edge (The Scene Frame):** What you see past the shut perimeter Gates. Because the rest of Ashgate really stands there under the Dome, every slice gets a distinct backdrop and landmark orientation.

### Automatic Seam Solver
When a Match activates any contiguous subset of `ActiveCells`:
1. Every Gate connecting **In-Bounds ↔ Out-of-Bounds** automatically switches to **`Shut`**.
2. Every Gate connecting **In-Bounds ↔ In-Bounds** stays **`Open`** (unless scheduled `Shut` by the current Night/Dusk Hour Piece, in which case an alternate night route in that pair opens).
3. Only spawns, weapon stands, and enemy/objective anchors inside `ActiveCells` activate.
4. Distant districts outside the active slice rely on natural corner/arch occlusion culling (plus optional distance culling past 2 cells) so unseen districts cost near-zero FPS.

### Same Street, Other Hour (Minimum Dynamic Change Matrix)

| District | Dawn | Golden Day | Dusk | Night (Fire / Curfew) | Morning After (Ash) |
|---|---|---|---|---|---|
| **Market** | Wagons & stalls up: tight CQB lanes, low mist | Stalls open, main lane clear: clean mid sight | Stalls half-packed, side cart blocks main arch | Cleared open square + iron gate shuts south arch; cellar flank opens | Burnt timber frames to crouch behind |
| **Canal** | Barges tied along west bank; mist over water | Bridge whole, towpaths clear | Wagons pinch bridge center; stair alley unbars | Drifted barge forms a **second crossing**; lantern pools on banks | Water low: dry canal bed becomes a low flank lane |
| **Square** | Supply carts around fountain | Fountain runs, wide sunlit cross-fire | Carts pulled to arcades, tight perimeter cover | Fire closes south arcade; bonfire lights mid; upper walkway stays safe | Fallen roof forms a **new ramp** straight to north walkway |
| **Central Station (Underway)** | Parked brass train arrives; sunbeams slant through grates | **Parked 1870s brass pneumatic train** spans mid tracks (walk-through interior + climbable roof); side culvert shut | Lamps flicker on; street grates glow amber | **Train pulls into dark west tunnel** -> long open sunken track trench, **side culvert unbars**, extra track pneumatic vents fire up, night stars visible through street grates | Ash drifts through overhead grates; train stalled sideways as angled cover |
| **Lamps & Sky** | Low rising sun, warm gold haze, lamps fading off | High golden sun, clear stone, lamps off | Low amber sun, contested lamps flicker on | Computed moon/stars on Dome; dark alleys vs. bright lantern islands | Pale overcast ash sky, lamps dead until relit |

### Automated Slice Balance Validator (Contract Check)
This proves a slice is fair, not that it is fun. Fun is always signed off by people playing it.

Extending [LEVEL_DESIGN_CONTRACT.md](../../LEVEL_DESIGN_CONTRACT.md) and `tools/ue-capture.ps1`, an automated checker validates any `(ActiveCells, Hour, Mode)` slice before it can ship:
- **Zero Softlocks:** Flood-fill / nav graph confirms every spawn, gun stand, and objective inside `ActiveCells` is mutually reachable.
- **Loop Guarantee:** At least **2 independent paths** exist between opposing spawn zones (or between spawn and every objective).
- **Safe Spawns (Rules L1 / N4):** Zero direct spawn-to-spawn line of sight at match start; no enemy/foe line of sight within 12 cells / 14 m of player spawn.
- **Contact Timing:** Duel slices reach mid contact in **4–6 seconds**; 2–3 cell team slices reach mid in **8–12 seconds**.
- **Hour Delta Proof:** Automated sightline + path check confirms each Hour state actually changes ≥ 1 route and ≥ 1 sightline vs. Day.

---

## 7. First Match Matrix (Unlimited Slices, Curated Defaults)

| Mode | Players | Default Slice(s) | Sky / Hour |
|---|---|---|---|
| **Duel / Spar** | 2 (or vs AI) | `Twin Yards` (or *any* single fractal Cell) | Any hour / Any Dome |
| **Free For All** | 2–4 | `Cooperage`, `Scaffold`, or `Square` | Any hour / Any Dome |
| **Two Goals (Beacon / CTF)** | 2 teams | `Market + Weavers' Row + Canal` (or any 3-cell strip) | Day, Dusk, Night |
| **Siege** | 1–4 co-op | Any 1–2 adjacent districts (`Market`, `Canal`, `Square`, `Palace`, ...) | Dawn, Day, Dusk, Night, Ash |
| **Zombies / Survival** | 1–4 co-op | Starts in 1 Cell; Gates unlock as waves escalate | Night (or *Cimmerian* Dome) |
| **Take Back the Town (Mission)** | 1–4 co-op | All Cells; sequential Gate unlocks from Gate Road to Dome | Live Sky Clock (Dawn → Night) |
| **Custom Slice ("Draw Your Arena")** | 1–4 | Host picks any contiguous Cells + Hour + Dome | Live or fixed |

---

## 8. Single Master World Architecture (Retiring the 6× Map Copies)

Right now `build_town.py` builds 6 full separate copies (`L_Town`, `L_TownDawn`, `L_TownDusk`, `L_TownFire`, `L_TownAsh`, `L_TownRoad`). As Ashgate grows to 8–12+ cells, duplicating the entire city per hour bloats build times and threatens the **2 GB GitHub ZIP limit**.

**Target migration path:**
- One persistent master map: **`/Game/Firebird/Maps/L_Ashgate`** containing:
  - Permanent stone architecture (`Base` tagged `TW`),
  - `AFBRealmSkyActor` (driving the live Dome sky, directional sun/moon, atmosphere, fog, and lanterns),
  - Named `AFBGate` actors at every portal seam,
  - Tagged `AFBHourPiece` actors / groups per cell.
- Existing menu entries (*First Torches*, *Hold the Square*, *The Last Bridge*, *Under the Dome*, *The Morning After*, *Take Back the Town*) simply become **preset `FFBMatchSlice` rows** loading `L_Ashgate` with different `{ActiveCells, Hour, DomeId}` parameters.
- Keep `L_Town*` compatibility aliases working during migration until `L_Ashgate` passes every existing bot, LAN, controller, and FPS check.

---

## 9. Unified Build Order (One Gate at a Time)

Do not start a step until the previous step meets its **"Done when"** proof. Every step ends with `.\tools\ue-capture.ps1` screenshots, an entry in [REBOOT_LOG.md](REBOOT_LOG.md), and a commit of only the files you own.

### Step 0 — Is It Fun? `Twin Yards` in Gray Boxes, Day and Night
This comes first because the hour swap is the heart of the whole plan, and it can be tested without the sky, gates, or shared file.
- Greybox **`Twin Yards`** as its own small test map: one tight organic pocket (~25–30 m, built on `town_kit.py` `BAY`/`TIER` scales so it moves cleanly into the town in Step 4), with street combat, exposed second-story windows looking down on mid, and one fast cellar shortcut. Plain blocks only, no stone or brass art.
- Make two fixed versions, **Day** and **Night**. Night must change at least 1 route and at least 1 sightline (for example: one arch shut, stalls gone, cellar or plank route open). Simple fixed lighting is fine.
- **Done when:** each player reaches mid in 4–6 s, neither start sees the other, and **Nix + a friend play 5 Duel rounds on each version** and say whether (a) the layout is fun and (b) night feels like a different fight. Write their words in [REBOOT_LOG.md](REBOOT_LOG.md).
- **If night is not exciting:** change the swap and play again before starting Step 1. Better sky will not fix it.

### Step 1 — True-Earth `RealmSky` in Firebird C++ + Live Projection Dome
- Copy `realm-core.json`, `world_laws.json`, and `firmament.json` from `ProductOS/GamesOS/engine/lila-foundation/data/` into `engine/Content/Firebird/Data/Realm/` (read-only mirror; source of truth stays in `true-earth`).
- Implement `FFBRealmSky` (`FBRealmSky.h/.cpp`) + automated test running all **440 golden vectors**.
- Implement `AFBRealmSkyActor` (`FBRealmSkyActor.h/.cpp`) driving the projected firmament vault mesh/material, directional sun/moon light, sky atmosphere, fog, and lantern auto-switching, replicated via `FFBWorldClockState` on `AFBHall`.
- **Done when:** All 440 golden vectors pass in C++; `L_Town` renders Dawn, Day, Dusk, and Night (plus *Ogygia* and *Cimmerian* domes) live from `RealmSky` with zero neon and matching sun/moon angles across two LAN instances on this PC.

### Step 2 — Canonical `ashgate-world.json` Schema + Runtime Named Gates & 3D Seam Solver
- Define the engine-agnostic **`ashgate-world.json`** contract (mirroring `Lila Foundation`'s data-first pattern so Godot/Web/UE can all read it) describing Ashgate's current districts (`Gate Road`, `Market`, `Canal`, `Square`, `Palace`, `Bell-Dynamo Vault`), their `(gx, gy, stratum)` coords, breathing seams, and named horizontal + vertical Gates.
- Replace fixed `closed(moment)` barricades in `build_town.py` with runtime named `AFBGate` actors (visual see-through barricade/wagon/portcullis/cellar-hatch + blocking volume, toggled `Open`/`Shut` at runtime).
- Upgrade `FFBPlace` → `FFBMatchSlice` (`ActiveCells`, `ActiveStrata`, `ShutGates`, `DomeId`, `UnixTime`, `TimeScale`). Host sets slice; guests replicate it.
- **Done when:** All six existing town levels play identically via runtime Gates, AND one map starts twice with two different slices (e.g., *Market* vs. *Market + Canal*) on host and LAN guest alike, holding ≥ 60 FPS.

### Step 3 — Hour Pieces + Persistent Player Marks (**Town Vertical-Slice Playtest Gate**)
- Add a `when("dawn", "day", ...)` socket helper in `town_kit.py` driven by `ashgate-world.json` sockets, producing runtime `AFBHourPiece` actors (toggling visibility + collision + navmesh by Sky Clock phase).
- Build the full Market & Canal rows of the "Same street, other hour" table (stalls, wagons, drifted barge, cellar/alley gate) PLUS persistent match marks (`FFBMatchMarks`: relit warm gold street lanterns stay lit into Night rounds; breached shortcuts stay open for the match).
- **Done when:** `ue-capture.ps1` pictures from the same 3 cameras across Dawn / Day / Dusk / Night show ≥ 1 changed route and ≥ 1 changed sightline per district, bots clear Siege cleanly in every hour, and a **10-minute family playtest across Day vs. Night + two overlapping town slices** confirms the rematch pull before scaling to new districts.

### Step 4 — Engine-Agnostic Slice Validator + `Twin Yards` Joins the Town
- Implement the standalone **Slice Balance Validator** (runs against `ashgate-world.json` in Python/Node *and* inside Firebird's town automation check) verifying connectivity across strata, ≥ 2 loops, safe spawns, and contact timing.
- Move the proven **`Twin Yards`** greybox from Step 0 into the town off the south back street, joined by a breathing alley seam. Swap its fixed Day/Night versions for real Gates and Hour Pieces, and bring it up to all 5 Fractal Cell Laws.
- **Done when:** Validator passes 100%, contact time from either Duel start is 4–6 s, neither start sees the other, and **Nix + a friend play 5 more Duel rounds and confirm it is still as fun inside the town as it was in Step 0**. *(No stone/brass art until the blocks play great.)*

### Step 5 — Style `Twin Yards` + Consolidate to Master `L_Ashgate`
- Dress `Twin Yards` to match `docs/evidence/look-target/golden-day.jpg`.
- Route all 6 classic town presets + Duel + FFA through one master `L_Ashgate` level (driven by `AFBRealmSkyActor` + `AFBGate` + `AFBHourPiece`), retiring duplicate geometry to keep the packaged ZIP safely under 2 GB.
- **Done when:** Phoenix rates `Twin Yards` Good or Love in the Studio; packaged ZIP shrinks or stays well under 2 GB; 4-player combat holds ≥ 60 FPS at 1920×1080.

### Step 6 — Underground Stratum (`The Cistern` + Buried Storefronts) & `Weavers' Row` + Two Goals Mode
- Connect **`L_TownVault` / The Cistern** beneath the Square as Stratum `-1` with buried-grade connectors and vertical cellar gates, proving 3-strata vertical play (Nuke/Buried City synergy).
- Greybox → validate → human-test → style **`Weavers' Row`** + breathing plaza seams connecting Market and Canal into a true 3-lane contested-mid cluster, and add **Two Goals** (beacon) mode.
- **Done when:** Bots on both sides win 40–60% over 50 rounds at both Day and Night hours across both Street-only and Street+Underground slices, and a human LAN match confirms clean callouts and mid-control tension.

### Step 7 — Expand the Fractal Lattice (`Cooperage`, `Scaffold`, `Bell Tower House`) + Network Adapter Proof
- Add each remaining cell strictly through the loop: **5 Fractal Laws → Greybox → Validator → Human Playtest → Golden-Day Style**.
- Enable **Custom Slice / Random Slice** mode (pick any contiguous 1–4 cells + any Strata + any Hour + any Dome), and let players mark favorites. The favorites become the curated defaults.
- Publish `ashgate-world.json` into `GamesOS/engine/lila-foundation/data/ashgate/` and verify a second network consumer (browser slice simulator or Godot Realm project) loads the exact same Ashgate coordinates and golden checks.
- **Done when:** Any valid contiguous 1–4 cell slice across Ashgate passes the automated Slice Balance Validator across all 4 hours, and a second network tool reads and validates `ashgate-world.json`.

### Step 8 — Live Time Progression During a Match
- Allow the Sky Clock (`TimeScale > 0`) to advance smoothly during a match or step between rounds so dusk turns to fire-lit night and routes/gates shift mid-session.
- **Done when:** Four players hold ≥ 60 FPS through a live Day → Night transition on this PC with zero hitching or LAN desync.

---

## 10. Guardrails & Traps

- **60 FPS Budget:** The whole town at 1920×1080 currently runs ~88 fps (1% low 52, see [REBOOT_LOG.md](REBOOT_LOG.md)). Every portal seam must break straight-through sightlines so unseen districts cull cleanly and cost near-zero GPU/CPU.
- **2 GB GitHub Package Limit:** Reuse `town_kit.py` Megascans/pack meshes and consolidate into one master `L_Ashgate` map. Check packaged ZIP size after every major step.
- **Tag Hygiene:** `tools/ue-town.ps1` replaces everything tagged `TW`. Hand-placed overrides or custom actors must use a different tag.
- **True-Earth Record Integrity:** Never hand-edit `realm-core.json` parameters — refresh from `true-earth` and verify all 440 golden vectors. Keep real-world safety rules from `TRUE_EARTH_WORLD_SYSTEMS.md` §4 (in-world science works; no real-world hazardous procedures).
- **True-Earth Night Threshold (`Sun.Alt < 6.0°`):** On the flat-dome model at summer solstice (`2026-06-21`, lat `40.585°`), the receding sun sits at `alt = 5.0°` at 23:00 local solar time. `AFBRealmSkyActor::ApplySky()` must gate `bSunUp` and `AtmosphereSunLight` on `Sun.Alt >= 6.0` (matching `IsNight()`) so midnight renders a true velvet starlit vault instead of daytime horizon haze.
- **Deep Stratum `-1` / `-2` Pit-Fall Floor (`Z < -3000 cm`):** Stratum `-1` (`Central Station`) sits at `TRACK_Z = -1240` and Stratum `-2` (`The Sunken Vault`) descends to `VAULT_FLOOR_Z = -2040` beneath the surface street (`Z = 0`). Pit-fall reset logic (`FirebirdCharacter.cpp`) must allow `-3000 cm` on `Subway` and `Ashgate` maps so players never trigger surface pit-fall damage on underground tracks or the Sunken Vault floor.
- **Chiseled Luxury Marble & Editorial Monochromatic Film Standard:** Hero districts (`Central Station`, `The Sunken Vault`, `Twin Yards`) use a disciplined Villeneuve/Deakins monochromatic tonal palette (`color_saturation = 0.42`, `color_contrast = 1.12`, zero loud greens or yellows) paired with **2K veined Carrara white marble**, **polished Nero Marquina black marble**, **fluted classical marble columns**, **chiseled 3-tier beveled moldings**, and **soft low-contrast inlaid stone floors** (`≤ 20%` border value delta). Every space obeys the **5 Laws of Coherent 3D Spaces** in [GAMESOS_ARCHITECTURAL_LESSONS.md](GAMESOS_ARCHITECTURAL_LESSONS.md): design the real room first, commit to one material grammar per sightline, keep floors quiet, subtract line noise, and place props only where real people would put them.
- **Styling & Texture Regression Gate (`tools/check_style_regression.py` + `tools/ue-capture.ps1`):**
  1. **No flat `Constant3Vector` architecture in production district builders:** Every Ashgate playable district (`build_town.py`, `build_airship.py`, `build_twin_yards.py`, `build_subway.py`, plus `AFBGate`) must load canonical world-aligned Megascans PBR materials from `/Game/Firebird/Materials/Town/M_TW_*` (`M_TW_Wall`, `M_TW_Cut`, `M_TW_Smooth`, `M_TW_Brick`, `M_TW_Floor`, `M_TW_Street`, `M_TW_Copper`, `M_TW_Brass`, `M_TW_Iron`, `M_TW_RedCloth`, `M_TW_Wood`) and match `build_town.py`'s `PostProcessVolume` contrast/saturation calibration (`1.1` sat, `1.06` contrast, `0.75 / 0.85` local exposure). Only physical light bulbs (`lantern`, `fire`, `redlamp`, `star`) may use unlit glow materials.
  2. **Locked weapon, hand & enemy PBR completeness:** `python tools/check_style_regression.py` verifies all 6 weapon PBR sets (`PeriodArms` + `AetherArms`), the sculpted 2K stitched leather hand (`SM_FB_LeatherHand` + `T_LH_*`), and active enemy PBR maps (`SK_FB_Torchman`, `SK_FB_Warden`, `SK_FB_ClockHound`) exist on disk at non-trivial size.
  3. **Full-mip capture & automatic log audit:** `tools/ue-capture.ps1` always passes `r.Streaming.FullyLoadUsedTextures 1` (preventing frame-1 blurry mips) and runs `check_style_regression.py --log-only --log <game.log>` on every capture to fail immediately on `Failed to compile`, `DefaultMaterial` / `WorldGridMaterial` fallbacks, `FB_WEAPON_MODEL_MISSING`, `FB_ART missing`, or `FB_STYLE_FALLBACK`.
- **Multi-Tool Coordination:** More than one tool/session edits `firebird-ue`. Always run `git status` first, check for active WIP before editing shared files, and declare which files you are taking before starting.
- **True-Earth World Claim & Shared Ledger:** Firebird claims `realm` (+ Outer Dome match skies) · `great_fires` (1870–1910) · `street_10m` in [../WORLD_CLAIM.json](../WORLD_CLAIM.json) on the unified [../../WORLD_ATLAS.md](../../WORLD_ATLAS.md). UE5 scripts and tools can emit Ashgate lantern/district milestones and read shared Dome Clock + cross-dome Grudge state via [../../world_ledger_cli.py](../../world_ledger_cli.py) against `../../.world-ledger/` (`true-earth/world-event/v1`), verified with `python ../../check_world_drift.py`.
