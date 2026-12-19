# ASHGATE — The Burning Free Port: Cultural Quarters, Biomes & Living Trade-Hub Bible

> **Phoenix's Direction (2026-12-17):** Ashgate is not one monotone stone block—it is a **historic 1870–1906 global free-trade crossroads** where **boat docks**, **dirigible sky-mooring spires**, and an **underground pneumatic railway** brought distinct world cultures together into neighboring quarters of **one continuous universal city**. When the **Rebuilders** torch the city in a single Great Fire, every district plays and looks like its own biome—distinct architecture, richer textures, cultural street obstacles, specialized Rebuilder stripping crews, and era-authentic storytelling—while connecting seamlessly on one shared map.

---

## 1. Historical Roots (1870–1906: Trade Ports & The Great Fires)

Ashgate synthesizes real historical crossroads cities of **1870–1906** that shared three defining features: dense multicultural trade quarters, pioneering transit engineering, and a catastrophic Great Fire that reshaped them overnight (matching [SETTING_BRIEF.md](SETTING_BRIEF.md)):

| Historical Anchor | Year | What Firebird Pulls From It |
|---|---:|---|
| **Constantinople (Pera / Galata Fire)** | 1870 | Cosmopolitan crossroads port where Ottoman/Levantine covered bazaars, European stone arcades, and timber merchant quarters sat side-by-side along the water. |
| **Alfred Ely Beach's Broadway Pneumatic Subway (NYC)** | 1870 | Vaulted underground brick-and-tile transit station with ornate brass-and-mahogany pneumatic rail cars, chandelier lanterns, and street-level iron grates. |
| **Great Chicago Fire & 1893 White City** | 1871 / 1893 | Riverfront timber wharves & German/immigrant guild blocks beside grand Beaux-Arts neoclassical domes, marble colonnades, and world-exhibition pavilions. |
| **Great Seattle Fire & Seattle Underground** | 1889 | Waterfront docks & pioneer brick blocks whose original ground floors became a **buried subterranean city** (`Stratum -1`) directly beneath the rebuilt street grid. |
| **Trieste & Venice (Adriatic Free Port)** | 1870–1900 | Free-trade harbor where Italian ochre-terracotta canal banks, stone footbridges, and cargo barges meet Central European Hanseatic/Austro-Hungarian guild warehouses. |
| **San Francisco Great Fire** | 1906 | **The single clearest template:** in one three-day fire, **Chinatown's** lantern alleys and carved balconies, **North Beach's** Italian streets, the **Barbary Coast** timber docks, **Market Street**, and the **Classical Civic Palace** burned together inside one walkable footprint. |
| **Early Dirigible & Airship Mooring Era** | 1884–1910 | Brass-and-iron mooring spires rising from the harbor seawall so trade airships (*The Skylark*) dock right above the maritime piers—connecting sea, street, underground rail, and sky. |

### Story & Respect Rule ([SETTING_BRIEF.md](SETTING_BRIEF.md) §2–3)
- **The cultures are the city you are *saving*, never the villains.** Each quarter showcases the real craftsmanship, architecture, music/bells, and trade goods of the people who built Ashgate together.
- **The villains are always the Rebuilders** (under the Overseers), who deploy **quarter-specific stripping crews** tailored to whatever technology, bells, metals, or archives they are trying to loot and burn in that biome.
- **Campaign & Port Contracts:** See [CAMPAIGN_DESIGN.md](CAMPAIGN_DESIGN.md) for how everyday port life, neighborhood friendships (Sheriff staff, Fire Brigade, Guilds, Harbor Customs), and co-op contracts play out across these seven quarters.

---

## 2. How One Universal City Connects Sea, Rail, Street & Sky

Every district sits on **one continuous 3D city grid** (`BAY = 350 cm`, `TIER = 401 cm`) linked by **S-bend Breathing Seams** ([MAP_LOGIC_BIBLE.md](MAP_LOGIC_BIBLE.md) §5):

```text
                       [SKY STRATUM +2: THE SKYLARK CIRCLING OVERHEAD]
                                            |
                               (Brass Dirigible Mooring Mast)
                                            |
    +-------------------+       +-----------+-----------+       +--------------------+
    | HARBOR WHARF &    |==[S]=>| VENETIAN CANAL        |==[S]=>| CANTON LANTERN     |
    | SKY-MOORING DOCKS |       | QUARTER (Bridges &    |       | QUARTER (Chinatown |
    | (Boat Piers/Crane)|       |  Cargo Barges)        |       |  Silk & Tea Alleys)|
    +--------+----------+       +-----------+-----------+       +---------+----------+
             |                              |                             |
          [S-Bend]                       [S-Bend]                      [S-Bend]
             v                              v                             v
    +-------------------+       +-----------+-----------+       +--------------------+
    | LEVANTINE GRAND   |==[S]=>| THE ACROPOLIS &       |==[S]=>| PALACE TERRACE &   |
    | BAZAAR (Market &  |       | CIVIC FORUM           |       | GREAT COPPER DOME  |
    |  Weavers' Row)    |       | (Roman / Beaux-Arts)  |       | (Classical Finale) |
    +--------+----------+       +-----+-----------+-----+       +--------------------+
             |                        | (Stairs)  |
          [S-Bend]                    v           |
             v               +--------------------+
    +-------------------+    | CENTRAL STATION    |             <-- STRATUM -1
    | HANSEATIC GUILD   |    | (1870s Victorian   |                 VICTORIAN
    | QUARTER (German   |===>|  Pneumatic Subway) |===[Tunnel]===>  PNEUMATIC UNDERWAY
    |  Twin Yards &     |    +--------------------+                 & BELL-DYNAMO VAULT
    |  Cooperage)       |   (Cellar Hatch / Switchyard)
    +-------------------+
```

**Why this works for gameplay:**
- **0.3-Second Spatial Orientation (Kevin Lynch S1):** Step through *any* S-bend gate and the ground texture, wall silhouette, roof color, lantern style, and audio acoustics immediately announce where you are—without reading a single HUD label.
- **Every Quarter = A Distinct Tactical Combat Style:** Slicing `Canton Quarter` plays like tight vertical *Inferno* CQB; `Hanseatic Twin Yards` plays like punchy timber-house *Nuketown* duels; `Venetian Canal` plays like split-height *Overpass* bridge battles; `Acropolis Square` plays like grand *Carentan/Crash* plaza firefights; `Harbor Docks` plays like exposed crane/crate *Wet Work/Shipment* chaos; `Central Station` plays like *Q3DM6* vertical Quake!

---

## 3. The Seven Cultural Quarters (Biomes) — Complete Design Matrix

### Biome 1: The Acropolis & Civic Forum *(Greco-Roman / Beaux-Arts)*
- **Map Districts:** `Town Square`, `Palace Terrace & Great Dome` (`build_town.py`)
- **Trade-Hub Role:** The sunlit classical heart where Ashgate's treaties, bells, and civic charters were kept under the Great Copper Dome.
- **Rich Material Palette (`M_TW_*` / `MI_BM_Roman_*`):**
  - Warm honey-gold travertine limestone (`M_TW_Cut`, `M_TW_Wall`), ivory carved marble plinths (`M_TW_Smooth`), weathered **oxidized verdigris copper domes** (`M_TW_Copper`), Roman terracotta tiles (`M_TW_Roof`), dark cypress foliage (`M_TW_Cypress`), crimson flowering vines (`M_TW_Flower`), wet reflective piazza flagstones (`M_TW_Street`).
- **Architectural & Obstacle Grammar:**
  - Wide colonnaded arcades, stepped marble podiums (`TERRACE = 234`), grand Corinthian arches, central tiered stone fountain, carved balustrade pockets (`106 cm`), horse-drawn steam fire-pumper wagons.
- **Sightlines & Combat Feel:** Open mid-long plaza diagonals (`24–45 m`) broken into 3 nested tactical pockets; Lever Repeater & Long Rifle shine across the square while arcades & back streets feed Coil Carbine/Coach Gun flanks.
- **Rebuilder Crew & Fire Story:** **Rebuilder Foremen & Rifle Wardens** holding the palace terrace while **Overseer Captains** torch the Great Dome's drum.

### Biome 2: The Hanseatic Guild Quarter *(German / Central European — Live in `Twin Yards`!)*
- **Map Districts:** `Twin Yards` (`build_twin_yards.py`), `The Cooperage`
- **Trade-Hub Role:** Timber-framed merchant guildhouses, barrel-makers (coopers), clockmakers, and vaulted stone trade cellars south of the Market.
- **Rich Material Palette (`MI_BM_Hanseatic_*`):**
  - **Rhenish rust-red cut sandstone** ground stories (`MI_BM_Hanseatic_Stone`),
  - **Warm cream lime-washed stucco plaster** 2nd stories (`MI_BM_Hanseatic_Plaster`),
  - **Dark oiled-oak *Fachwerk* half-timber beams, corner posts & diagonal X-braces** (`MI_BM_Hanseatic_DarkOak`),
  - **Deep blue-charcoal Rhineland slate** pitched roofs (`MI_BM_Hanseatic_Slate`),
  - Warm red-brown vaulted cellar brick (`MI_BM_Hanseatic_Cellar`), dark wet guild cobblestones, burnished brass guild signs, crimson & ochre woven awnings.
- **Architectural & Obstacle Grammar:**
  - Steeply pitched half-timbered gables, overhanging 2nd-story bay balconies, vaulted brewery cellars (`Stratum -1`), oak trade casks & banded barrels (`106 cm`), **slide-under timber cargo gantries (`120 cm`)**, `45°` brass-clad corner ricochet piers.
- **Sightlines & Combat Feel:** Punchy `10–25 m` mirrored-with-a-twist house duels, 3-exit ground rooms, fast cellar flanks at Night, and rooftop plank bridge crossings. Sixgun Brass Ricochets & Coach Gun/Coil Carbine dominate.
- **Rebuilder Crew & Fire Story:** **Rebuilder Strippers & Heavy Tartarian Giants** rolling iron-banded casks and looting copper brewery/resonance coils from the guild cellars.

### Biome 3: The Venetian Canal Quarter *(Italian / Adriatic Waterfront)*
- **Map Districts:** `The Canal & Bridges` (`build_town.py` Canal zone)
- **Trade-Hub Role:** The waterway arteries carrying flat-bottomed cargo barges from the Harbor Docks right into the center of Ashgate.
- **Rich Material Palette (`MI_BM_Venetian_*`):**
  - Sun-baked **terracotta-rose & Venetian ochre lime-plaster** facades (`MI_BM_Venetian_Plaster`, `MI_BM_Venetian_Ochre`),
  - Damp **moss-and-silt darkened waterline brick** along the low towpaths (`MI_BM_Venetian_MossBrick`),
  - Pale Istrian carved bridge stone (`MI_BM_Venetian_Istrian`), weathered terracotta barrel-tile roofs, dark emerald-teal reflective canal water, forged-iron quay railings.
- **Architectural & Obstacle Grammar:**
  - Humped arched stone bridge with an offset **stone toll-shrine pier** (`1/3` span cover), timber footbridge with overturned supply cart, **twin North & South stone towpath staircases**, moored wooden barges forming a Night crossing, arched water-gates & sluice slide-cuts.
- **Sightlines & Combat Feel:** Split-vertical bank-to-bank firefights (`Z = 0` vs. `Z = -400` towpaths); low barges & water channels reward high-low flanks and Sun Lance splash downward.
- **Rebuilder Crew & Fire Story:** **Rebuilder Sappers & Arsonists** sabotaging canal floodgates and torching moored cargo barges to sever Ashgate's fire-brigade water lines.

### Biome 4: The Canton Lantern Quarter *(Chinatown / Silk & Jade Guild)*
- **Map Districts:** `Weavers' Row` (connecting Market ↔ Canal ↔ Square; Step 6)
- **Trade-Hub Role:** The bustling Pacific/Silk-Road merchant enclave of tea importers, silk dyers, apothecaries, and astronomical brass-instrument makers (inspired by 1906 pre-fire San Francisco Chinatown).
- **Rich Material Palette (`MI_BM_Canton_*`):**
  - **Deep vermilion-crimson lacquered timber** columns, balcony rails & lintels (`MI_BM_Canton_Lacquer`),
  - **Glazed jade-emerald & dark charcoal curved ceramic roof tiles** (`MI_BM_Canton_JadeTile`, `MI_BM_Canton_Slate`),
  - Warm **grey-blue carved granite paving & moon-gate stone** (`MI_BM_Canton_Granite`),
  - Hanging **crimson & saffron silk guild banners** (`MI_BM_Canton_GoldSilk`, `M_TW_RedCloth`), warm amber paper-screen lanterns (zero neon—soft candlelit paper warmth).
- **Architectural & Obstacle Grammar:**
  - Tiered overhanging timber galleries narrowing the sky above tight **dogleg alleys (`Inferno` Banana DNA)**, circular **stone Moon-Gate portals** that naturally frame sightlines and block corner-to-corner snipes, stacked lacquered tea-chests (`104 cm` vaultable cover), hanging silk-dyer crossbars (`120 cm` **slide-under cuts**!).
- **Sightlines & Combat Feel:** Tightest CQB & vertical balcony brawl (`0–18 m`) in the city; Coach Gun, Bell Blaster lantern chains, and Sixgun corner ricochets rule every bend.
- **Rebuilder Crew & Fire Story:** **Rebuilder Torchmen & Clockwork Hounds** rushing the narrow timber alleys to spark roof-to-roof conflagrations while stripping astronomical brass spheres from the guild rooftops.

### Biome 5: The Levantine Grand Bazaar *(Ottoman / Silk-Road Souk)*
- **Map Districts:** `The Grand Market` (`build_town.py` Market zone)
- **Trade-Hub Role:** The shaded caravan & spice exchange right inside Ashgate's West Town Gate—a riot of textiles, hammered copperware, coffee houses, and vaulted stone alleys.
- **Rich Material Palette (`MI_BM_Levantine_*`):**
  - Warm **ochre-saffron dressed limestone** (`MI_BM_Levantine_Sandstone`),
  - **Cobalt-blue & turquoise-emerald glazed ceramic tile friezes** (`MI_BM_Levantine_CobaltTile`, `M_TW_EmeraldTile`),
  - **Striped saffron, indigo & madder-red woven wool canopies** (`M_TW_RedCloth`, `M_TW_BlueCloth`, `MI_BM_Levantine_Saffron`),
  - Hammered reddish copper awnings & spice vessels (`M_TW_CopperCoil`), dusty sun-shafted flagstones.
- **Architectural & Obstacle Grammar:**
  - Repeating pointed/rounded souk archways, **overhead draped cloth awnings** that filter harsh midday sun into slatted golden shadow bars, stacked spice sacks & carpet-draped low carts (`104 cm`), walk-through bazaar shops with rear shuttered bypass lanes and overhanging 2nd-story merchant balconies.
- **Sightlines & Combat Feel:** Classic 3-lane mid-close bazaar (`Dust II` / `Mirage` market DNA): Day stalls create CQB weave lanes; Night clears the street into a long lantern-lit firing lane while cellar/shop shutters open.
- **Rebuilder Crew & Fire Story:** **Ashgate Surveyors (marksmen on arched roofs) & Wardens** locking down the gate road while Strippers load looted copper vessels onto caravan wagons.

### Biome 6: The Maritime Wharf & Dirigible Mooring Docks *(Atlantic Industrial Port)*
- **Map Districts:** `Harbor Quay` (West/South waterfront extension) + vertical link to `L_Skylark` (*The Skylark* airship)
- **Trade-Hub Role:** Where ocean steamships unload cargo onto timber piers **directly beneath the colossal Brass Dirigible Mooring Spire** where trade airships tie off—the true multimodal heart of Ashgate!
- **Rich Material Palette (`MI_BM_Harbor_*`):**
  - **Tarred dark-brown weathered wharf timber pilings & deck planks** (`MI_BM_Harbor_TarWood`, using scanned `Floor_Wood_Worn_01` / `Wall_Wood_Planks_Cracked_01`),
  - **Salt-weathered dark red customs brick** (`MI_BM_Harbor_Brick`),
  - **Riveted rusted dock iron & cast-iron mooring bollards** (`MI_BM_Harbor_RustIron`, using scanned `Sheet_Metal_Rusty_02`),
  - Heavy hemp canvas cargo tarps, weathered verdigris brass steam-crane housings & mooring rings, wet dark slate-slick piers.
- **Architectural & Obstacle Grammar:**
  - Multi-pier wooden boat docks over dark harbor water (`900–1050 cm` **Ember Dash pier-to-pier gaps**!), cast-iron mooring bollards (`105 cm` crouch cover), stacked shipping crates & suspended crane loads (**slide-under `120 cm` cargo frames**), riveted iron gangways, and the **vertical Brass Mooring Spire** rising above the quay with winches and airship tethers overhead!
- **Sightlines & Combat Feel:** High-mobility *Wet Work* / *Shipment* / *Rust* hybrid: crisp crate lanes on the docks + dizzying vertical spire climb (`The Scaffold` DNA) with open water edges and fast dash crossings.
- **Rebuilder Crew & Fire Story:** **Rebuilder Deck Crews, Clockwork Hounds & Aether-Heart Sentinels** cutting airship mooring cables and torching the customs warehouses to trap the port's trade fleet.

### Biome 7: The 1870s Pneumatic Underway *(Victorian Beaux-Arts Transit — Live in `Central Station`!)*
- **Map Districts:** `Central Station` (`build_subway.py`), `The Switchyard`, `Bell-Dynamo Vault` (`L_TownVault`)
- **Trade-Hub Role:** The subterranean **1870 Broadway-style pneumatic railway** and **buried-city dynamo network** threading beneath every surface quarter—connecting Harbor Docks, Hanseatic Cellars, Town Square, and Palace Vaults in seconds.
- **Rich Material Palette (`MI_BM_Underway_*`):**
  - **Glazed cream Victorian subway tile** (`M_TW_SubwayTile`) & **deep glazed emerald-green frieze bands** (`M_TW_EmeraldTile`) along platform wainscoting and ticket halls,
  - **Soot-darkened Victorian red-brown tunnel brick** (`MI_BM_Underway_Brick`) on vaults & stealth maintenance culverts,
  - **Varnished dark mahogany** (`MI_BM_Underway_Mahogany`) & **burnished brass** (`M_TW_Brass`) on the 1870s pneumatic passenger coach,
  - **Riveted dark cast-iron** (`M_TW_Iron`) overhead street grates & ceiling trusses, plush crimson vestibule carpet (`M_TW_RedCloth`), wet dark marble concourse floors.
- **Architectural & Obstacle Grammar:**
  - Cathedral-scale 3-tier concourse (`Track -1240`, `Platform -1140`, `Mezzanine/Bridge -780`), **1870s pneumatic brass train** (parked mid by Day with roof-to-overpass vault trunks; departed into west tunnel at Night), staggered brass signal piers on the overpass, **pneumatic air-draft launch vents (`AFBLaunchVent`)**, `45°` brass corner ricochet piers, overhead iron street grates letting real `RealmSky` sunbeams and night stars pour down from the city above!
- **Sightlines & Combat Feel:** Pure vertical Quake (`Q3DM6` / `Aerowalk`)—resource gravity pulls players down onto the tracks and stealth culvert, while pneumatic vents rocket them back onto the upper ring.
- **Rebuilder Crew & Fire Story:** **Rebuilder Sappers, Mudflood Risen & Aether-Heart Sentinels** tapping the subterranean Bell-Dynamo conduits and sealing the subway grates during the Great Fire.

---

## 4. Technical Implementation: Rich Zero-Bloat Biome PBR System (`tools/editor/biome_kit.py`)

To make every quarter look dramatically richer **without** bloating the packaged ZIP past GitHub's 2 GB limit or breaking `check_style_regression.py`:

1. **Zero Flat Colors:** Every architectural surface in every biome is a **`MaterialInstanceConstant` (`MI_BM_*`)** inheriting from Firebird's 4K world-aligned scanned Megascans masters (`M_TW_Wall`, `M_TW_Cut`, `M_TW_Smooth`, `M_TW_Brick`, `M_TW_Roof`, `M_TW_Street`, `M_TW_Floor`, `M_TW_SubwayTile`, `M_TW_EmeraldTile`, `M_TW_RomanBrick`) OR a dedicated world-aligned scanned material built from installed Megascans Saloon/OldMine surfaces (`Wall_Wood_Planks_Cracked_01`, `Floor_Wood_Worn_01`, `Sheet_Metal_Rusty_02`, `Fabric_Antique_Plain_01`).
2. **Real Physical Depth & Weathering:** Because all `MI_BM_*` instances inherit `world_stone()`'s 5.3× macro anti-tiling breakup, rain grime streaks, normal relief, and wet reflective street puddles, shifting a district from **Roman Travertine** to **Hanseatic Rhenish Red Sandstone + Cream Plaster + Dark Oak *Fachwerk* + Charcoal Slate** or **Canton Vermilion Lacquer + Glazed Jade Tile** keeps 100% scanned 4K PBR crispness with **zero shader recompile bloat**!
3. **Cultural Structural Silhouettes (Not Just Recolors!):** Color swaps alone never make a biome. Each biome adds **signature 3D architectural geometry** on top of the modular `BAY = 350` / `TIER = 401` frame:
   - **Hanseatic (`Twin Yards`):** Protruding 3D dark-oak *Fachwerk* vertical posts, horizontal tie-beams, window mullions, and diagonal X-braces across cream plaster upper stories + steep slate roofs!
   - **Victorian Underway (`Central Station`):** Glazed cream-and-emerald tiled platform wainscoting with horizontal brass dado rails, soot-brick barrel vaults, and varnished mahogany-and-brass pneumatic railcars!
   - **Canton Quarter (`Weavers' Row`):** Upturned eaves, circular Moon-Gate arches, tiered hanging silk banners, and glowing amber paper lanterns!
   - **Harbor Wharf:** Timber dock pilings over dark water, riveted iron crane gantries, cast-iron mooring bollards, and the towering Brass Dirigible Mooring Mast!

---

## 5. Rollout Sequence (Proving Visual Richness Immediately)

| Phase | Biome(s) Upgraded | Proof |
|---|---|---|
| **Phase 1 (Now)** | Build `tools/editor/biome_kit.py` (all 7 biome palettes ready to call) + **upgrade `Twin Yards` → Hanseatic / German Guild Quarter** (*Fachwerk* half-timbering, Rhenish red stone, charcoal slate) + **upgrade `Central Station` → Victorian Glazed-Tile Pneumatic Underway** (cream & emerald glazed tile wainscoting, mahogany-and-brass train, soot-brick vaults). | Rebuild both maps, pass `audit_map_logic.py` (30/30) + `check_style_regression.py` (56/56) + live `-Scenario ashgate` captures (15/15) and visually compare screenshots side-by-side! |
| **Phase 2** | **Upgrade `build_town.py` Districts** so `Market` reads unmistakably as **Levantine Spice Bazaar** (cobalt/emerald friezes, striped saffron/indigo canopies), `Canal` reads as **Venetian Adriatic Waterfront** (terracotta-ochre plaster, moss brick, toll pier + South stairs), and `Square/Palace` shines as **Roman / Beaux-Arts Acropolis**. | Capture matching shots across Market → Canal → Square → Palace showing 3 distinct cultural biomes in one continuous walk! |
| **Phase 3** | **Build `Weavers' Row` (Canton Lantern Quarter / Chinatown)** connecting Market ↔ Canal ↔ Square + **Build `Harbor Quay & Dirigible Mooring Spire`** connecting Canal/Market to boat docks and *The Skylark* mooring mast overhead. | Full 7-biome universal city playable across Siege, Duel, Two Goals, and Mission! |
