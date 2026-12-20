# FIREBIRD — Map Logic, Sightlines, Corners & Combat Geometry Bible

For a worked route with standing and crouching probes, see
[Market Gate](LEVELS.md#market-gate-in-take-back-the-town) and
[the street builder](LEVELS.md#build-the-next-street). The Row checks a
throw lane. First Torches isolates the leg shot at the same market counter.

> **Purpose:** The spatial grammar and tactical math behind every street, corner, doorway, window, seam, and vertical layer in **Ashgate**.
> Built specifically around Firebird's locked movement ([MOVEMENT_LOCK.md](MOVEMENT_LOCK.md), [MOVEMENT_REACH.md](MOVEMENT_REACH.md)), weapon falloff curves ([WEAPONS.md](WEAPONS.md), `FBWeapons.cpp`), zero-neon 1870–1910 Tartarian craft ([DESIGN_SYSTEM.md](DESIGN_SYSTEM.md)), and the 3D Fractal City blueprint ([WORLD_PLAN.md](WORLD_PLAN.md)).

---

## 1. What Makes Our Reference Games Actually Great (Deconstructed)

We never trace layouts from classic shooters—we extract **the spatial engines that create tension, fairness, and unforgettable moments**, then recalibrate them for Firebird's speed (`10 m/s` run + `13 m/s` slide + `23 m/s` Ember Dash) and arsenal (Sixgun ricochets, Bell Blaster lantern chains, Coach Gun, Repeater, Long Rifle, Sun Lance).

### 1.1 Counter-Strike (*Dust II, Inferno, Mirage, Nuke*) — Discipline of Angles
1. **Angle Isolation ("Slicing the Pie"):** Stepping around a doorway or street corner must expose you to **one threat angle at a time**, never a 3-way crossfire matrix. Great maps stagger walls, columns, and boxes so an attacker can clear Angle A → step forward → isolate Angle B → step forward → contest Angle C.
2. **The Contested Mid Tax:** Holding mid is high-risk, but owning it cuts rotation time between objectives in half (*Dust II* mid doors, *Mirage* window/connector, *Inferno* mid/boiler). Every multi-district Ashgate slice must have a **contested central hinge** that pays off in rotation speed and flank access.
3. **Geometric Angle Advantage (Far vs. Close):** Standing **far back** from a corner lets you see an opponent's shoulder *before* they see you if they hug the corner. Designing shallow alcoves (`120–180 cm` deep) vs. deep setbacks (`400–600 cm` deep) intentionally controls who holds the peek advantage at every street bend.
4. **Intentional Off-Angles:** Great corners offer 1–2 non-standard spots (standing slightly off a pillar, perched on a `105 cm` fountain step, peeking beside a wagon wheel) where a defender trades cover for surprise.
5. **Counter-Angle Ecosystems:** Every dominant sightline has a built-in answer—an opposing counter-window, a low flank, or a timing break. No power position is ever a one-way shooting gallery.
6. **Acoustic Verticality (*Nuke*):** Stacked floors work in 2–4 player LAN *only* when sound travels cleanly between them (grates, open shafts, timber floors) and dropping down is fast while climbing back up is loud and telegraphed.

### 1.2 Call of Duty (*Carentan, Crash, Crossfire, Strike, Nuketown*) — Living Streets & Power Buildings
1. **Never Build a Ruler-Straight Street:** Classic CoD European/urban maps (*Carentan*, *Dawnville*, *Strike*) jog building facades in and out by `150–350 cm` (half a bay to a full bay), bend streets with **L-turns and S-bends**, and jut balconies/porches into the lane. Ground sightlines naturally terminate every `25–45 m` at an angled wall or monument while the tall landmark (**Great Dome / Bell Tower**) stays visible above the roofs.
2. **Asymmetric Mirroring ("Mirrored With a Twist"):** Even tiny duel maps like *Nuketown* break exact symmetry: the central bus and truck are angled `18–25°` diagonally rather than grid-locked at `0°/90°`. One side gets a tight needle-peek gap; the other gets a wide slide-brawl lane.
3. **The Three-Exit Rule for Power Buildings:** Any 2nd-story building overlooking a street (*Crash* 3-story, *Carentan* cafe) must have **at least 2 ways up** and **at least 3 ground exits** so a defender can never lock down a single stairwell and camp forever.
4. **Window Sill Discipline:** A 2nd-story window is strong because of elevation and crouch-reset—not because it hides the shooter's body completely. Windows must silhouette the shooter against a contrasting interior wall or warm lantern glow so street players can spot and counter-snipe them in `0.2 s`.

### 1.3 Quake Arena (*Q3DM6 The Camping Grounds, Aerowalk, Blood Run*) — Vertical Momentum & Resource Gravity
1. **Resource Gravity (High Ground = Sightlines, Low Ground = Power):** The #1 reason *Q3DM6* and *Aerowalk* never stall into static balcony camping is **inverted risk-reward**: the upper ring owns the sightlines, while the exposed lower floor / central bridge / sunken track holds the power weapons (`Long Rifle`, `Sun Lance`, `Coach Gun`), healing rescues, and fast pneumatic shortcuts. You *must* drop into danger to win the economy.
2. **Fast Drop, Loud Climb:** Dropping off a bridge or mezzanine takes `0.4 s` and is quiet; taking a pneumatic launch vent (`AFBLaunchVent`) or stone stairwell back up is loud and follows a predictable arc. That asymmetry creates relentless predator-prey rotations.
3. **Splash Geometry:** High ground makes `Sun Lance` (`3.8 m` blast radius) dramatically stronger because shooting down at floors guarantees splash, while shooting *up* at a ledge requires direct hits—so every upper gallery needs a **back wall** within `250–350 cm` that low-ground players can splash with the Sun Lance or bounce Sixgun Brass Ricochets off!

### 1.4 Hunt: Showdown & Deep Rock Galactic — Period Atmosphere as Tactical Information
1. **Backlit Chokes (Figure-Ground Readability):** Firebird's Rebuilders wear dark oiled leather, oxblood, and charcoal ([DESIGN_SYSTEM.md](DESIGN_SYSTEM.md)). Never leave a dark enemy standing against a dark shadow. Place warm street lanterns **behind** archways, windows, and dogleg turns so enemies step across glowing amber stone as unmistakable crisp silhouettes—especially at Night and in *Cimmerian* Dome rounds.
2. **Peek-Through Barriers & Shootable Sightlines:** Shut perimeter gates, timber barricades, and wooden market shutters should have horizontal `14–18 cm` peek gaps (and breachable planks) so players can gather intel before committing—creating *suspense before contact* (Contract Rule P6).

---

## 2. Firebird's Exact Spatial Metrics (Derived From C++ Code)

Every millimeter of cover, doorway, lane width, and sightline length must match Firebird's locked C++ constants (`FirebirdCharacter.cpp`, `FBWeapons.cpp`, `MOVEMENT_LOCK.md`):

### 2.1 Player Capsule & Eye Heights
| Posture | Total Height | Eye (Camera) Z | Width | Movement Speed |
|---|---:|---:|---:|---:|
| **Standing** | `184 cm` | **`160 cm`** (`92 + 68`) | `68 cm` (`R=34`) | `1000 cm/s` (`10 m/s`) |
| **Crouching** | `92 cm` | **`70 cm`** (`46 + 24`) | `68 cm` | `360 cm/s` |
| **Sliding** | `92 cm` | **`70 cm`** | `68 cm` | `1300 cm/s` (`~11.5 m` run) |
| **Ember Dash** | `184 cm` | `160 cm` | `68 cm` | `2300 cm/s` (`368 cm` burst) |

### 2.2 The Five Cover-Height Bands (Never Guess a Crate Height Again)
| Height Band | Z Height | Gameplay Function | Fairness & Movement Verdict |
|---|---:|---|---|
| **1. Step / Curb** | `≤ 45 cm` | Walk-over plinths, fountain rims, stair risers | Auto-steps without jumping (`MaxStepHeight = 45`). Never blocks crouch fire. |
| **2. Golden Crouch Cover** | **`98 – 112 cm`** | **Default street cover** (planters, crates, balustrades, low stone walls, benches) | **100% hides crouched/sliding player (`92 cm` head).** Standing shooter (`160 cm` eye) exposes upper chest + shoulders + head (`48–62 cm`)—**zero unfair headglitch!** Also **single-jump vaultable** (`≤ 110 cm` climb rule). |
| **3. Slide-Under Gate** | **`115 – 125 cm` clear under** | Fallen arch beams, raised portcullises, propped cart frames, low stall headers | Standing players must crouch or detour; **`13 m/s` sliders burst straight under** to break sightlines and flank! |
| **4. Power-Position Headglitch** | `138 – 152 cm` | Intentional high-stakes window ledges / sandbagged parapets ONLY | Standing shooter shows only forehead (`32–46 cm`). **Strict rule:** Only allowed on named Power Positions that have ≥ 1 opposing counter-angle and ≥ 2 flank routes. Never use on random street props! |
| **5. Full Sightline Breaker** | **`210 – 280+ cm`** | Wagons, arched colonnade piers, monument plinths, spawn privacy screens | Completely hides standing players (`184 cm`) and breaks Long Rifle lanes cleanly. |

> **Warning on `118–135 cm` "No-Man's Land" walls:** A `130 cm` wall (like the current `build_twin_yards.py` mid flank walls) sits right at the `131 cm` jump ceiling—making vaulting feel inconsistent while creeping into semi-headglitch height. Standardize waist cover to **`104–110 cm`**, or raise it to **`210+ cm`** full cover!

### 2.3 Weapon Range Bands vs. Sightline Budgets
Every playable district slice must intentionally feed **at least 3 of these 4 distance bands** (Contract Rule M2):

| Band | Distance (UE cm) | Meters | In `BAY` (`350 cm`) | Dominant Weapons | Required Spatial Features |
|---|---:|---:|---:|---|---|
| **Point-Blank / CQB** | `0 – 950 cm` | `0 – 9.5 m` | `0 – 2.7 bays` | **Coach Gun** (`6.5 m` max), **Bell Blaster** (`9.5 m`), **Fan-the-Hammer Sixgun** | Tight shops, cellars, stall alleys, dogleg turns, slide-under cuts. |
| **Mid-Close Brawl** | `950 – 2400 cm` | `9.5 – 24 m` | `2.7 – 7 bays` | **Coil Carbine** (`22 m`), **Sixgun** (`26 m` + `12 m` Brass Ricochet), **Sun Lance** | Courtyards, arcades, canal banks, subway platforms, 2nd-story drops. |
| **Mid-Long Street** | `2400 – 4500 cm` | `24 – 45 m` | `7 – 13 bays` | **Lever Repeater** (`45 m`), **Sixgun ADS**, **Long Rifle** | Town square diagonals, main bridge crossings, cleared night alleys. |
| **Sniper / Overwatch** | `4500 – 7500 cm` | `45 – 75 m` | `13 – 21 bays` | **Long Rifle** (`80` body / `200` head, no falloff) | **Strictly rationed!** Max 1–2 long lanes per slice, always breakable by cover every `8–12 m` and flankable via a covered CQB route. |

### 2.4 Firebird's Three Signature Spatial Mechanics (Build Maps FOR Them!)
1. **Brass Ricochet Bank Walls (`12 m` bounce radius):**
   - Because Sixgun shots ricochet off stone and brass into nearby enemies (`1200 cm`), **every blind 90° L-turn and dogleg should have a clean, uncluttered stone or brass outer wall** (no noisy overlapping trim hitboxes) angled at `90°` or chamfered `45°`. That turns corner fights into expressive gunslinger bank-shots and naturally punishes passive corner campers!
2. **Ember Dash Clearance (`368 cm` lateral burst, `900–1050 cm` air-dash gap):**
   - Primary combat lanes should be **`≥ 450 cm` (`1.3 BAY`) wide** so side-dashing dodges shots instead of slamming into walls.
   - Outer corners of cover and street turns should use **chamfered/beveled stone piers or flush plinths** (zero protruding `15 cm` trim boxes at knee height `0–184 cm` with collision!) so `13 m/s` slides and `23 m/s` dashes glide cleanly past corners.
   - Place **1–2 optional `900–1050 cm` dash gaps per district** (balcony-to-balcony, bridge pier to barge, mezzanine-to-train-roof) that reward mastery while preserving a safe stair route.
3. **Lantern-Chain Combat Rhythm (`14 m` Echo Bell chain, Dawnheart heal pools):**
   - Space street and arcade lanterns **`1000 – 1350 cm` (`10–13.5 m`) apart** along contested lanes. That guarantees both visual pool-to-pool readability at night *and* live tactical chaining for Echo/Dawnheart builds!

---

## 3. Street, Corner & Intersection Grammar (How Spaces Come Together)

### 3.1 The Six Essential Street & Corner Patterns
Use these named spatial primitives whenever laying out a street, alley, or Breathing Seam between districts:

```text
1. THE DOGLEG (S-Bend Seam)           2. THE STAGGERED STREET             3. THE OFFSET CROSSROAD
   Breaks straight-line snipes           Kills bowling-alley corridors       Breaks 4-way crossfires
   & guarantees occlusion culling        & creates angle-isolation pockets   into 4 asymmetric duels

   +------+   [District B]               |   +--+       |                    |      |
   |      +------+                       |   |  |  [A]  |                    |  /\  |  <- Monument/Wagon
   |  45° /      |  <- Bank wall!        |   +--+       +--+                 +--/  \--+   offset 180 cm
   |     /  [X]  |  <- Choke anchor      |       [B]    |  |                 ---+  +---   off-center!
   +----+   +----+                       +--+           +--+                    |  |
   [District A]                          |  |    [C]    |                    +--+  +--+
```

1. **The Dogleg / S-Bend Seam (Mandatory at District Portals):**
   - Every connection between two districts must jog laterally by **at least `1.5–2.0 BAY` (`525–700 cm`)** or change elevation by `200–400 cm` across a `10–14 m` **Breathing Seam** (colonaded passage, crooked quay, cellar dogleg).
   - **Result:** Zero district-to-district spawn snipes, natural corner-peeking tension when entering a new district, AND guaranteed UE occlusion culling so 4-player LAN holds `≥ 60 FPS`.
2. **The Staggered Facade Street (Anti-Bowling-Alley Rule):**
   - Never run two straight parallel walls longer than `24 m` (`~7 BAY`). Step buildings in and out by `175–350 cm` (`0.5–1 BAY`), alternate covered arcade bays with recessed shopfronts, and angle street carts/stalls at **`15–25°`**.
   - **Result:** Every `8–12 m` of advance exposes a new isolated angle (`A → B → C`) and gives clear callouts ("red awning", "recessed arch", "pumper corner").
3. **The Offset Crossroad (Fixing 4-Way Intersections):**
   - Never leave a 4-way street intersection open, and never place its central anchor dead-center on a sterile grid. Offset the central fountain, monument, or overturned wagon **`120–220 cm` off-axis** and rotate it `15–22°`.
   - **Result:** Automatically generates **asymmetric left/right peek widths**—one tight precision crack (Repeater/Long Rifle), one wide rush lane (Coach Gun/Slide).
4. **The Split-Elevation T-Junction:**
   - When a lane terminates into a T-junction, give the crossing street a **low/high split** (e.g., street arcade on the left, raised `234 cm` terrace or sunken `-340 cm` cellar ramp on the right) plus a **warm lantern backlighting the far wall**.
   - **Result:** Instead of a frustrating 50/50 left-right coin-flip, sound cues and silhouettes tell the player which side is contested before they swing.
5. **The Stepped Threshold Porch (Doorway Safety):**
   - Never drop a staircase, pit, or steep hazard immediately outside a doorway (leave at least **`220–300 cm`** of flat landing outside every arch/door).
   - **Result:** Players can jiggle-peek, back-pedal, or dash out of a doorway without accidentally falling down cellar stairs.
6. **The Nested Sightline Triangle (Plaza Design):**
   - Large squares (`> 30 m` across) must be divided into **3 nested combat pockets** using L-shaped waist-high balustrades (`108 cm`), full-height corner wagons (`240 cm`), and a central sightline-breaking landmark—so you can fight a tight `15 m` duel in the west corner without getting cross-mapped from the east terrace unless you expose yourself to the mid lane.

### 3.2 Contact Timing Recalibration for Firebird's `10 m/s` Speed
Classic shooters run at `4.7–5.5 m/s`. Firebird runs at **`10 m/s`** (`13 m/s` slide, `23 m/s` dash)—nearly **2× faster**.

| Mode / Slice Scale | Target Time to First Contact | Required Path Length From Spawn to Mid | How to Hit It Without Making Maps Feel Empty |
|---|---:|---:|---|
| **Tight Duel Pocket** (*Twin Yards*, *Cooperage*) | **`3.0 – 4.5 s`** | `30 – 45 m` routed path (footprint `38–46 m`) | Route spawn exits through a `90°` yard/house turn + angled mid blockers so you stop to peek instead of straight-line sprinting. |
| **Medium Vertical Arena** (*Central Station*, *Bell Vault*) | **`3.5 – 5.0 s`** | `35 – 50 m` routed path | Spawn on **mid/low offset corners** with immediate vertical choice (stairs vs. pneumatic vent vs. track cut), not facing across an open gallery. |
| **Multi-District Team / Two-Goals** (*Market + Weavers + Canal*) | **`6.0 – 9.0 s`** | `60 – 90 m` routed path | Connect districts via S-bend Breathing Seams so teams reach the contested mid choke simultaneously and have 2 seconds to claim power angles. |

---

## 4. Deep Spatial Audit of Firebird's Current Maps (Exact Code Findings & Fixes)

Audited directly against `build_town.py`, `build_twin_yards.py`, `build_subway.py`, `FBTownPlaces.cpp`, and `ashgate-world.json`:

### 4.1 Main Town Spine (`build_town.py`: Gate Road → Market → Canal → Square → Palace)
| Finding in Current Code | Why It Hurts Map Logic / Sightlines | Concrete Architectural Fix |
|---|---|---|
| **1. Ruler-straight `Y = 0` bowling alley** across all 5 districts (`gate_road`, `market`, `canal` bridge, `west_side` arch, `square` fountain, `palace` gate all sit on `Y = 0`). | Unbroken cross-district sightlines encourage stagnant long-range corridor fire, weaken corner tension, and defeat occlusion culling at portal seams. | **Offset the axis at Portal Seams!** Keep the **Great Dome** towering on the horizon (`+X`), but shift `Market`'s east exit `+350 cm` North into an angled quay approach, offset the `west_side` inner gate by `-450 cm` South (or add a chamfered stone Gatehouse barbican with an S-bend entry), and angle wagons/fountain cover off-axis so no ground sightline crosses a seam unbroken. |
| **2. Square North High Walkway (`HIGH = 420`) runs `49 m` unbroken** with stairs ONLY at far West (`-3110`) and far East (`2960`), and South 2nd story is solid decoration. | Breaks **M4 (High ground has a price)**—someone holding North Walkway controls the whole square with zero mid-flank counterplay or opposing south counter-window. | Add a **mid-walkway breach/stair or pneumatic draft vent** near `X = -350` on the North arcade, AND open **2 walkable South Arcade 2nd-story merchant balconies** (above bays 3 and 9, reached from the South Back Street) as dedicated **counter-angles** against the North Walkway! |
| **3. Canal has NO South-side stairs to the low towpath (`Z = -400`).** Stairs exist only at `Y = +1180..+2000`. | Dropping to the low towpath on the south half forces a `35–45 m` dead run north just to climb back up—killing the lower vertical loop. | Add **twin stone towpath stairs** on the South banks (`Y = -2050..-1550`) AND a **slide-under stone sluice / pneumatic boost vent** under the center stone bridge arch! |
| **4. Both Canal Bridges (`Y = 0` & `Y = -1350`) are `30 m` bare shooting galleries.** | Violates **M6 (Rhythm of cover)**—crossing against a Repeater or Long Rifle has zero mid-bridge decision points. | Place an **offset stone bridge shrine/toll pier (`210 cm` tall, angled `18°`) at 1/3rd span** on the stone bridge and an **overturned supply cart (`108 cm` crouch cover + `120 cm` slide gap under the axle)** on the timber footbridge. |
| **5. Market North Back Lane (`Y = 1400..1850`) is flat with zero vertical interplay** into Main Market Street. | Plays like a separate hallway instead of an integrated *Inferno* Apartments flank. | Add an **overhanging 2nd-story timber balcony** over the North Red Shop (`X = -10000`) with a crouch-cover balustrade (`105 cm`) overlooking the market stalls, paired with an opposing **South Shop shuttered counter-window**! |
| **6. Square cover is isolated small crates floating in a `49 × 38 m` rectangle.** | Fails **Angle Isolation**—pushing across the square exposes you to 4–5 angles at once. | Group cover into **nested L-shaped stone terrace pockets** (`108 cm` carved balustrades + angled covered wagons + stepped fountain plinth) creating 3 readable sub-arenas inside the Square (West Gate Pocket, Fountain Mid, Palace Steps Approach). |

### 4.2 Twin Yards (`build_twin_yards.py`)
| Finding in Current Code | Why It Hurts Map Logic / Sightlines | Concrete Architectural Fix |
|---|---|---|
| **1. South wall of both houses is solid** (`box(xa, xb, -420, -375, 0, TIER*2)`) even though the code comment promises a side doorway onto South Wagon Alley! | Traps ground-floor house play into a straight East-West tunnel and breaks the **Three-Exit Power Building Rule**. | Cut a **`260 cm` wide arched side doorway** in the South wall of both houses (offset slightly differently on East vs. West house for asymmetric peek angles!) opening onto South Wagon Alley. |
| **2. Opposing 2nd-story windows stare straight at each other across `16.8 m`** (`eye Z = 561 cm` clears the `482 cm` central cupola completely!). | Turns upper play into a flat, symmetrical sniper trade right over the monument. | Raise the central Tartarian Bell-Shrine cupola/spire peak to **`585–600 cm`** (or add an angled hanging brass street-lantern banner / timber cross-gantry) so opposing windows can't straight-line headshot each other—instead, each window commands **mid courtyard + opposite street corner + opposite ground door**, while diagonal counter-sniping requires stepping to the balcony edge! |
| **3. Exact mirror symmetry + grid-aligned mid cover + `130 cm` mid walls.** | Grid-aligned boxes create 50/50 coin-flip peeks; `130 cm` walls sit right at the `131 cm` jump cap (awkward vaulting + semi-headglitch). | **Lower mid flank walls to `106 cm`** (clean crouch cover + crisp single-jump vault!). **Rotate the central Bell-Shrine plinth `15°`** and angle the Day crates / Night overturned wagon at **`18–22°`** so East and West approaches get distinct micro-peeks. Add a **Moon House side porch / Sun House arched loggia** twist so players instantly know which side they're on. |
| **4. Cellar stair openings (`X = ±460..±760`) sit `80 cm` outside the front house arches.** | Stepping out of a front arch during Night rounds drops you accidentally into the stair trench with no doorway fighting threshold. | Shift the cellar stair mouths **`260 cm` South** into recessed cellar side-bays (or widen `HALF_X` from `1650` to `2050` → `41 m` total!) so there is a full `280 cm` cobblestone porch outside every front arch **AND** contact time shifts from `1.5 s` up to the crisp **`3.0–3.5 s`** duel sweet spot! |
| **5. North Balcony (`Y = 660, Z = 401`) sits only `100 cm` from North Arcade roof (`Y = 760, Z = 417`).** | Players can trivially hop onto the unguarded North Arcade pitched roof, bypassing sightlines. | Either raise the North Arcade fascia/parapet to `TIER + 170` (`571 cm`, un-climbable) OR deliberately make a **single narrow `950 cm` Dash-Only roof-jump** with exposed sightlines as a marked risk-reward play—never an accidental leak! |

### 4.3 Central Station — Stratum `-1` (`build_subway.py`)
| Finding in Current Code | Why It Hurts Map Logic / Sightlines | Concrete Architectural Fix |
|---|---|---|
| **1. All 4 spawns sit on the high Mezzanine (`Z = -780`)** behind identical symmetrical screens, AND **4 of 5 weapon pickups (`FBTownPlaces.cpp`) sit on Mezzanine corners**. | Violates Quake's **Resource Gravity**: players spawn high, grab guns high, and peek mezzanine-to-mezzanine without needing the platforms, tracks, or culvert! | **Invert Resource Gravity!** Place high-tier / power weapon stands (`Long Rifle`, `Sun Lance`, `Coach Gun`) in the **exposed Track Trench (`Z = -1240`), Central Overpass (`X = 0`), and Night South Culvert**—forcing vertical drops and vent launches! Move 2 Duel/FFA spawns to **diagonal platform/track alcoves** (`Z = -1140`) with immediate pneumatic vents nearby. |
| **2. Central Brass Overpass Bridge (`X = -230..230`, `18.4 m` long) has zero East/West sightline divider.** | Crossing the overpass exposes you to East and West galleries simultaneously (violates **Angle Isolation**). | Add **two staggered brass signal-arch piers (`195 cm` wide, `240 cm` tall, offset at `Y = -420` and `Y = +420`)** down the bridge spine so players can slice East vs. West angles cleanly and bank Sixgun Brass Ricochets off the brass stanchions! |
| **3. Sharp `90°` platform column bases & stair walls.** | Fast `13 m/s` slides and `23 m/s` dashes around corner stairs can snag; misses chance for Brass Ricochet bank plays. | Chamfer the 4 corner staircase inner walls at **`45°`** clad in smooth brass/cut stone so players glide smoothly into stairs AND have reliable corner bank-shot walls into the platform approaches. |
| **4. Day vs. Night Train roof (`Z = -955`) is `175 cm` below Mezzanine (`-780`).** | Jump height is `131 cm`, so players on the train roof can't quite jump onto the Mezzanine/Overpass directly without a dash-jump or vent. | Place a **waist-high brass luggage trunk (`65 cm` tall)** at each end of the Day train roof (bringing feet to `-890`, just `110 cm` below Mezzanine `-780`!) so players get an exhilarating **train-roof → overpass vault** by Day that vanishes at Night when the train pulls out! |

---

## 5. Fixing the Macro Lattice: From 1D Strip to 2D+3D Cloverleaf Ashgate

Right now, `ashgate-world.json` lays out the surface city as a **1D straight line** (`gate_road → market → canal → square → palace`), while `twin_yards` (`[0,0,0]`) and `bell_vault` (`[0,0,-420]`) overlap `square`'s world coordinates.

A 1D line cannot deliver Phoenix's fractal vision (*"no matter what section you wall off, you always hit a banger level"*). To make **any contiguous 2–4 district slice** play like a true 3-lane / cloverleaf FPS map, Ashgate's master `L_Ashgate` coordinates must form a **non-overlapping 2D+3D Cloverleaf around Town Square & Central Station**, with **S-Bend Breathing Seams** between every district:

```text
                       NORTH STRIP (High Sightlines & Canal Quays)
            +------------------+         +------------------+         +------------------+
            |   GATE ROAD      |==[S]===>|  THE COOPERAGE   |==[S]===>|  NORTH CANAL     |
            |  (Approach/Open) |         | (Crate CQB Yard) |         |  & LOW BARGES    |
            +--------+---------+         +--------+---------+         +--------+---------+
                     |                            |                            |
                   [S-N]                        [S-N]                        [S-N]
                     v                            v                            v
            +------------------+         +------------------+         +------------------+
   WEST --> |   GRAND MARKET   |==[S]===>|   WEAVERS' ROW   |==[S]===>|   TOWN SQUARE    |==[S]===>+----------------+
            | (3-Lane Bazaar)  |         | (Tight Contested |         |  (3-Pocket Hub   |         | PALACE TERRACE |
            +--------+---------+         |   Mid / Banana)  |         |  + Bell Tower)   |         |  & GREAT DOME  |
                     |                   +--------+---------+         +---+----------+---+         +----------------+
                   [S-N]                          |                       | (V-Stairs)|
                     v                          [S-N]                     v           |
            +------------------+                  v              +------------------+ |
            |   TWIN YARDS     |==[S]===>+------------------+    | CENTRAL STATION  | |  <-- STRATUM -1
            | (Mirrored Houses |         |  SOUTH CANAL &   |    | (Q3DM6 Subway)   | |      (Z = -1240..-60)
            |  + Cellar Duel)  |         |   THE SCAFFOLD   |    +--------+---------+ |
            +--------+---------+         |  (Vertical Tower)|             |           |
                     | (Cellar Hatch)    +------------------+          [Tunnel]       |
                     v                                                    v           v
            +------------------+                                 +------------------+
            |  THE SWITCHYARD  |=============[Rail Tunnel]======>| BELL-DYNAMO VAULT|  <-- STRATUM -1
            | (Aerowalk 3-Tier)|                                 | (Conservatory    |      (East of Station,
            +------------------+                                 |  Under Palace)   |       non-overlapping!)
```

### Why This Cloverleaf Graph Makes Every Slice a Banger
1. **Zero Overlapping World Coordinates:**
   - `Twin Yards` moves to its real South-of-Market coordinates (`X = [-10800..-6800], Y = [-4400..-1800]`), connected North to `Market` via a dogleg alley seam, East to `South Canal / Scaffold` via a canal footbridge seam, and Down (`Stratum -1`) into `The Switchyard`.
   - `Central Station` sits directly under `Town Square` (`X = [-2100..2100], Y = [-1450..1450], Z = -1240..-60`) with real vertical stairwell shafts opening into the North and South arcades of the Square.
   - `Bell-Dynamo Vault` shifts East beneath `Palace Terrace` (`X = [2800..7200], Y = [-1700..1700], Z = -1140..-60`), connecting cleanly to `Central Station`'s East rail tunnel portcullis (`gate_subway_vault`) and up into the Palace Rotunda!
2. **Any 2–4 Contiguous Districts = Automatic 3-Lane + Contested Mid:**
   - Slice `Market + Weavers' Row + Canal` = Classic *Inferno/Dust2* Two-Goals map!
   - Slice `Market + Twin Yards + Cooperage` = Tight urban CQB cloverleaf!
   - Slice `Town Square + Central Station` = *Nuke*-style 2-floor stacked vertical Two-Goals map!
   - Slice `Central Station + Switchyard + Bell Vault` = Pure Quake 3 underground transit circuit!
3. **Every `[S]` Seam is a `10–14 m` S-Bend Breathing Space:**
   - Breaks straight-line snipes, forces corner-slicing on district entry, gives 1–2 seconds to reload/revive/read the skyline weenie, and guarantees hardware occlusion culling at `≥ 60 FPS`.

---

## 6. Automated Spatial & Sightline Validator Rules (Upgrading `validate_ashgate_world.py` + UE Checks)

Today `validate_ashgate_world.py` checks graph connectivity and gate sealing (structure), which is necessary but doesn't yet measure **sightlines, cover heights, corners, or contact timing**. Add these six automated checks to the build pipeline:

| Check ID | What It Measures Automatically | Pass Threshold |
|---|---|---|
| **G1. Non-Overlapping 3D Bounds** | AABB overlap check across all districts in `ashgate-world.json` (accounting for Z strata). | Zero unintended 3D district overlaps (catches `twin_yards` / `bell_vault` collisions immediately). |
| **G2. Seam Sightline Break (Dogleg Check)** | Raycast from `15 m` inside District A through every `AFBGate` portal into District B at eye height (`Z + 160 cm`). | **0% unbroken rays > `35 m`** across a district portal seam (proves occlusion & no bowling-alley snipes). |
| **G3. Spawn-to-Mid Contact Time** | NavMesh shortest-path distance from opposing `PlayerStart`s to mid anchor divided by `1000 cm/s` (and `1250 cm/s` dash-assisted). | **Duel:** `3.0–4.8 s` (`30–48 m`); **Team Slice:** `6.0–9.5 s` (`60–95 m`); **Zero** direct spawn-to-spawn LOS. |
| **G4. Weapon Range-Band Histogram** | Sample 200 random navigable eye-height (`+160 cm`) rays inside each active slice; bucket distances into CQB (`<9.5 m`), Mid (`9.5–24 m`), Long (`24–45 m`), Sniper (`>45 m`). | At least **3 bands ≥ 12% share**; Sniper band **≤ 20% share** (guarantees M2: a place for every weapon). |
| **G5. Cover-Height & Headglitch Audit** | Scan all waist-height blocking meshes (`60–170 cm` tall above local floor). Flag any non-Power-Position prop in the `120–155 cm` no-man's-land / accidental headglitch band. | Zero unmarked props between `120–155 cm`; standard cover sits cleanly in **`98–112 cm`** or **`≥ 210 cm`**. |
| **G6. Doorway Angle-Exposure Count** | At every major doorway/arch threshold (`+100 cm` past lintel), cast rays to all enemy/rival cover anchors within `35 m`. | **≤ 2 exposed threat angles** simultaneously from a single doorway step (enforces Valve **Angle Isolation**). |

---

## 7. The 10-Point "Pre-Art" Checklist for Every New Ashgate District

Before spending a single minute dressing a graybox district in Megascans stone, verify all 10:
1. **The 3-Second Silhouette Read:** Stand at spawn—can you immediately see the **Skyline Weenie** (Dome / Bell Tower / Grate Sky) AND **at least 2 distinct route openings** without turning the camera?
2. **No Ruler-Straight Lanes > `24 m`:** Every street jogs, bends, or breaks around an offset landmark (`15–22°` angle).
3. **One Angle at a Time:** Entering mid from any lane lets you clear threats sequentially (`A → B → C`), never getting shot from 3 directions on step 1.
4. **High Ground Pays a Tax:** Every 2nd-story window/walkway has ≥ 2 ways up, ≥ 1 opposing counter-angle, and a backlit interior wall so silhouettes pop.
5. **Resource Gravity Pulls Players Into Mid/Low:** Power weapons (`Long Rifle`, `Sun Lance`, `Coach Gun`) and fast shortcuts sit where players must take risks—never tucked safely behind spawn.
6. **Cover Band Purity:** Waist cover is `98–112 cm` (vaultable, zero cheap headglitch); full sightline breakers are `210–260 cm`; include at least **1–2 `115–125 cm` slide-under cuts** per district!
7. **Brass Ricochet & Dash Flow:** At least `450 cm` lane clearance for side-dashes, clean corner collision with zero knee-snags, and clean flat/45° stone/brass bank walls opposite key L-turns.
8. **Lantern Pool Rhythm:** Warm lanterns spaced every `10–13.5 m`, placed *behind* archways/chokes to backlight threats at Night and fuel Echo Bell chains.
9. **True Hour Inversion:** Flipping Day ↔ Night swaps **which weapon owns which lane** (at least 1 route opens, 1 closes, and 1 sightline length flips between CQB and Long).
10. **Human Callout & Rematch Test:** After 3 rounds, a player can name **3+ spots without looking at a map** (*"the toll pier"*, *"red shop balcony"*, *"the sunken culvert"*) and immediately asks for one more round.
