# FIREBIRD — Practical 1890s Human Wardrobe, Terrain & HUD Design System

A single, cohesive **1870–1910 Tartarian / Great Fires** design system shared across **practical cloth-simulated human characters** ([human_wardrobe.py](../art/forge/human_wardrobe.py)), **sculpted props & terrain landmarks** ([tartarian_forge.py](../art/forge/tartarian_forge.py)), **Unreal level/terrain construction** ([town_kit.py](../tools/editor/town_kit.py)), and **smoked-glass & brass HUD rendering** ([FBHudStyle.h](../engine/Source/Firebird/Public/FBHudStyle.h)).

Look targets: [golden-day.jpg](evidence/look-target/golden-day.jpg) · [night-fire.jpg](evidence/look-target/night-fire.jpg) · [morning-after.jpg](evidence/look-target/morning-after.jpg) · [old-power-inside.jpg](evidence/look-target/old-power-inside.jpg).

---

## 1. Core Artistic Law: Smart, Practical 1870–1910 Craft (No Bulky Robots)

> **Characters in Ashgate are intelligent, capable people of 1870–1910 — never bulky tin-can steampunk robots.**

- **YES:** Tailored oiled-leather coats, draped storm capelets, waxed-canvas work aprons, wide-brim felt field hats, peaked engineer caps, pinned cavalry hats, hooded leather cowls, woven wool scarves, brass dust goggles, monocular surveyor optics, crossed leather bandoliers, glass vials, cartridge loops, coiled hemp rope, brass-clasped field ledgers, stitched riding gauntlets, buckled leather boots, and grounded tools of each role's trade (hand-bells, rifles, oil torches, dynamo wrenches, foundry sledges).
- **NO:** Bulky boiler-barrel robot torsos, oversized iron shoulder domes, cartoon clockwork tin-cans, floating mechanical clutter, or neon/cyberpunk emissives. Even **Tartarian Giants** wear massive, practical layered leather-and-wool coats, stitched leather shoulder mantles, braided waist sashes, and rope-slung salvage bells — like real working giants of the era ([enemy_tartarian_giant.jpg](../art/concepts/enemy_tartarian_giant.jpg)).

---

## 2. The 5-Layer Practical 1890s Human Wardrobe Grammar

Every human bad guy, Tartarian giant, and playable hero is composed in five functional layers on top of the cloth-simulated leather human base (`art/source/torch_men/` + `art/forge/human_wardrobe.py`):

| Layer | Role | Practical 1890s Human Wardrobe (`human_wardrobe.py`) | Terrain & Architecture (`town_kit.py`) | HUD (`FirebirdHUD.cpp`) |
|---|---|---|---|---|
| **1. Silhouette & Headgear** | Reads unmistakably at 30 m | Wide-brim felt field hat, peaked engineer cap, pinned cavalry hat, hooded leather cowl, heavy collar | `BAY = 350 cm` / `TIER = 401 cm` colonnades, domes, towers, stepped plinths | Clean engraved silhouettes (`DrawHeroEmblem`, upright brass cartridges) |
| **2. Tailored Base Garment** | Real cloth weight & period cut | Cloth-simulated oiled-leather coat & split duster skirt (`coat`, `skirt`, `trousers`) with role palette | Ashlar plinths, timber beams, iron roof trusses, stone piers | Smoked beveled translucent optical glass pane (`0.72` alpha) |
| **3. Functional Over-Layer** | Weather or trade protection | Draped oiled-leather storm capelet, waxed-leather work apron, stitched layered-leather shoulder mantle, brass-buttoned lapel front | Molded cornices, arched voussoirs, balustrade rails, ribbed conservatory glass dome | Double burnished-brass borders + leaded inner hairline rule |
| **4. Load-Bearing Rig & Field Kit** | Explains what this person *does* | Crossed baldric with brass sample vials, cartridge bandolier, tool roll, coiled hemp rope, field ledger, satchel, copper condenser pack, rope-slung bell | Iron window mullions, brass conduit pipes, wrought-iron street lamps, bell/pump wagons, stone niche urns | Corner L-clasps, sight-glass pressure tubes, diamond end-caps |
| **5. Eye/Face Craft & Surface Wear** | Close-up realism | Brass dust goggles, hinged jeweler/arc loupe, monocular rangefinder, woven wool scarf, stitched gauntlet ribs, scuffed leather edges, hem road dust | Wet reflective stone puddles, soot grime, flowering bougainvillea vines, cypress trees, fire & smoke | Specular glass sweep, corner gilded rivets, Palatino & Georgia serif typography |

---

## 3. Practical Human Bad Guy Roster

Each archetype has a distinct **hat/head silhouette**, **leather/cloth color family**, **working rig**, and **period tool**, so players read threats instantly in smoke and golden light:

| Archetype | Role | Palette | Headgear & Optics | Practical Rig & Tool | Status |
|---|---|---|---|---|---|
| **Rebuilder Torchman** | Arsonist / Fire-thrower | Charred espresso oiled leather | Leather hood + round brass dust goggles + brown wool wrap | Crossed baldric, hip satchel, oil flask, oak torch | Shipped (`SK_FB_Torchman`) |
| **Rebuilder Warden** | Rifleman / Patrol | Weathered dark brown leather | Leather hood + round brass dust goggles + wool wrap | Buckled harness, ammo pouch, Lee-Enfield rifle | Shipped (`SK_FB_Warden`) |
| **Rebuilder Foreman** | Bell-Rigger / Squad Lead | Burgundy-oxblood leather coat + dark espresso capelet | Wide-brim felt field hat + brass dust goggles + charcoal scarf | Vial bandolier (3 brass-capped vials), coiled hemp rope, brass-clasped ledger book, bronze hand-bell & belt mallet | Forged (`human_wardrobe.py -- foreman`) |
| **Rebuilder Sapper** | Dynamo Engineer / Breacher | Slate-charcoal oiled leather + warm ochre work apron | Peaked leather engineer cap + dual arc/loupe goggles | Riveted leather work apron, chest tool roll (calipers/spanner/fuses), belt pressure gauge, compact copper condenser pack, insulated dynamo wrench-pike | Forged (`human_wardrobe.py -- sapper`) |
| **Ashgate Surveyor** | Marksman / Recon | Weathered olive-moss riding duster + saddle-tan capelet | Pinned-brim cavalry/surveyor hat + brass cockade + monocular lens | Cross-chest brass cartridge bandolier, leather-cased brass spyglass, dispatch pouch, stitched riding gauntlets | Forged (`human_wardrobe.py -- surveyor`) |
| **Tartarian Heavy Giant** | Towering Bell-Rigger / Boss | Heavy soot wool-leather coat + chestnut stitched leather mantle + crimson sash | Broad stitched leather collar & foundry cap + smoked foundry goggles + thick wool scarf | Overlapping stitched leather shoulder pads (zero tin-can bulk), triple-buckled weight belt, rope-slung verdigris cathedral bell on back, timber-and-bronze foundry sledge | Forged (`human_wardrobe.py -- heavy_giant`) |
| **Mudflood Risen** | Silt-buried revenant | Ash-gray dust-caked coat + woven linen wrap | Hooded silt-caked cowl + wound linen face wrap | Weathered leather belt & boots | Shipped (`SK_FB_Risen`) |

---

## 4. Synchronized Period Material Tokens (Zero Neon)
All light comes from **sun, sky, real fire, and warm street lanterns** (no cyan/magenta emissive strips).

| Token | Role | Blender (`human_wardrobe.py` / `tartarian_forge.py`) | UE Levels (`town_kit.py`) | HUD (`FBHudStyle.h`) |
|---|---|---|---|---|
| `OiledLeather` | Coats, capelets, work aprons, boots, gauntlets | Rich espresso / oxblood / slate / olive-moss with worn-edge scuffs, crease grime & hem dust (`Rough 0.44–0.58`) | — | Walnut shadow tones |
| `StrapLeather` | Belts, baldrics, satchels, tool rolls, holsters | Saddle brown & russet tan with raised tan stitching (`Rough 0.42–0.50`) | — | Smoked border shadow |
| `WovenWool` | Face scarves, trousers, heavy waist sashes, felt hats | Fine cross-weave wool & felt (`Rough 0.86–0.94`) | `M["red"]`, `M["blue"]`, `M["canvas"]` | `Cream` / `Parchment` / `Blood` |
| `Brass` / `GoldBrass` | Buckles, goggles, vials, hand-bells, buttons, spyglass | Aged / burnished gold-bronze (`Rough 0.30–0.38, Metal 1.0`) | `M["brass"]` | `Brass` / `BrassBright` / `Gold` |
| `Copper` / `Patina` | Condenser packs, induction coils, weathered salvage bells | Hammered copper / oxidized verdigris (`Rough 0.36–0.56`) | `M["copper_coil"]` / `M["copper"]` | `Copper` / `Aether` / `PatinaDark` |
| `ForgedIron` | Wrenches, hammer heads, window mullions, clasps | Dark charcoal forged iron (`Rough 0.44–0.54, Metal 1.0`) | `M["iron"]` | `IronTop` / `IronDeep` / `Soot` |
| `Glass` / `AmberGlass` | Goggle lenses, sample vials, conservatory domes, gauge faces | Glossy coated dark/amber glass (`Rough 0.05–0.07, Coat 1.0`) | `M["glass_dome"]`, `M["glass_lens"]`, `M["glass_pane"]` | Smoked beveled optical glass (`Plaque`) |
| `Stone` / `Oak` | Arches, pedestals, tool hafts, rope-blocks | Warm sunlit sandstone & weathered oak (`Rough 0.62–0.76`) | `M["cut"]`, `M["smooth"]`, `M["floor"]` | — |

---

## 5. Scale & Proportion Standards
- **World architecture grid:** `BAY = 350 cm`, `TIER = 401 cm`, doorway clear width ≥ `240 cm`, stair tread max step height `≤ 45 cm` (player capsule `R = 34 cm`, `H = 184 cm`).
- **Human & Giant scale ladder:**
  - Standard human bad guys (`Torchman`, `Warden`, `Foreman`, `Sapper`, `Surveyor`, `Risen`): `1.0×` (~1.85 m)
  - Giant Bruiser (`AFBGiant`): `1.42×` (~2.65–3.0 m towering human silhouette)
  - Giant Bosses (`AForgeTitan`): `2.0×–2.45×` towering Tartarian Heavy Bell-Rigger proportions

---

## 6. Recipe: Design & Forge a New Practical Human Character in < 5 Minutes

1. Add a 15-line recipe dict to `RECIPES` in [human_wardrobe.py](../art/forge/human_wardrobe.py):
   ```python
   "chemist": dict(
       coat="olive_moss", cape="espresso", scarf="ochre",
       headgear="wide_brim_hat", goggles="round_brass",
       overlayer="work_apron",
       rig=["vial_bandolier", "ledger_book", "tool_roll"],
       hand_prop="hand_bell",
   )
   ```
2. Preview & save rigged high-res blend on GPU OptiX (~15 s):
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --python art/forge/human_wardrobe.py -- chemist
   ```
3. Visually inspect `full`, `head`, `back` renders in `C:/FBExport/w/look-<name>-*.png` (and lineup sheet). Fix any strap/hat fit issues before baking.
4. Bake 4K PBR atlas (`T_<name>_Color/Normal/ORM.png`) + export rigged cloth-simulated FBX (`SK_FB_<Name>.fbx`) via the `--bake` flag (reusing `C:/FBExport/w/mesh_ppl.py` and the proven cloth-simulated mocap skeleton).
5. Import into `/Game/Firebird/BadGuys` using [ue-import-humans.ps1](../tools/ue-import-humans.ps1).

---

## 7. Recipe: Compose New Terrain & Architecture (`tools/editor/town_kit.py`)
Use the modular Tartarian terrain kits in `town_kit.py` so every new district shares Ashgate's proportions and zero-neon craft:
- `tartarian_arch_bay(f, a, z, glazed=True, lantern=True)` — multi-order stone arch bay with carved column, molded cornice, leaded glass lancet mullions, and optional hanging brass lantern.
- `conservatory_dome(cx, cy, z_base, radius, tall=0.82)` — clerestory glass drum + translucent glass dome shell + 16 iron structural ribs + 3 horizontal iron purlin rings + crown lantern finial.
- `dynamo_coil(x, y, z, r, h)` — 18-turn stacked wound copper induction coil (auto-uses sculpted `SM_FB_DynamoCoil`).
- `fountain(...)` / `niche_monument(...)` — auto-uses sculpted `SM_FB_TartarianFountain` and `SM_FB_FirebirdMonument`.
- `skylight_beam(x, y, z, yaw, pitch, ...)` — cool storm-blue volumetric skylight god-rays.
- `terrain_vignette(kind, x, y, yaw, z=0)` — one-call storytelling terrain cluster (`"salvage"`, `"brigade"`, `"garden"`, `"foundry"`).
