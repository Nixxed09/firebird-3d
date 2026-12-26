r"""
FIREBIRD — 1859-1888 BARCELONA PLAÇA REIAL FULL PLAYABLE GAME LEVEL
Map: /Game/Firebird/Maps/L_BarcelonaPlaca

Historically proportioned 1859 Plaça Reial (Francesc Daniel Molina) turned into a fast, crisp,
3-lane Firebird arena (Solo Siege, Co-op, 1v1 Duel, Free-For-All, Live 4-Hour Sky Clock):
  - Continuous 3.80 m bay rhythm of rusticated Pedra de Montjuic semicircular arches (36 walkable porxos arches)
  - 3.80 m-deep Catalan-vaulted covered portico flanking galleries lined with 1888 arched walnut storefronts
    and marble-top bistro cafe tables (zero clutter on the open sunlit limestone promenade!)
  - 4 Iconic Plaça Reial Tall Slender Royal Palms in chest-high octagonal Crema Marfil marble planters
    (dappled Mediterranean shadows + 4 crisp tactical cover islands around the central fountain)
  - Centerpiece: Font de les Tres Gracies (1876, Antoni Rovira i Trias) + Antoni Gaudi's 2 Iconic
    1879 6-Arm Cast-Iron Lampposts (Fanals de Gaudi) with 1900K warm gaslight globes
  - Live Day <-> Night Sky-Clock Transformation (H key / FBAshgateWorld):
      * Dawn/Day: 4 Catalan cream-and-terracotta striped linen market canopies frame East/West approaches
      * Dusk/Night: Canopies fold away; breachable timber Curfew Barricade (gate_bcn_mid_breach) seals
        south mid until shot open; Gaudi lampposts & portico cafe lanterns ignite in 1900K warm candlelight!
  - Single unified True-Earth Sky Clock (sky-lighting.v1.json) at Plaça Reial's real coordinates (41.380 N, 2.175 E).

Run: .\tools\ue-barcelona.ps1
"""
import math
import os
import sys
import traceback
import unreal as u

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)
import old_world_horizon as horizon  # noqa: E402

E = u.EditorAssetLibrary
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
shape = {n: u.load_asset("/Engine/BasicShapes/" + n) for n in ("Cube", "Cylinder", "Sphere")}

MAP_PATH = "/Game/Firebird/Maps/L_BarcelonaPlaca"
MAT_DIR = "/Game/Firebird/Materials/Barcelona/"
MESH_DIR = "/Game/Firebird/ArtKitV01/Barcelona/"
TAG = u.Name("BCN")

BAY = 380.0          # Exact 3.80 m Plaça Reial arch bay rhythm
NX = 11              # 11 bays East-West  -> 41.8 m clear plaza length
NY = 7               # 7 bays North-South -> 26.6 m clear plaza width
HALF_X = NX * BAY * 0.5   # 2090 cm
HALF_Y = NY * BAY * 0.5   # 1330 cm
PORTICO_D = 380.0    # 3.80 m deep Catalan-vaulted covered walkways behind every arcade!
ARCADE_H = 420.0     # Ground-floor arch bay height
UPPER_H = 620.0      # 2-story giant Corinthian pilaster facade height
CROWN_Z = ARCADE_H + UPPER_H  # 1040 cm cornice line

M = {}
SM = {}


def log(msg):
    u.log("FB_BCN " + msg)


def setp(obj, key, val):
    try:
        obj.set_editor_property(key, val)
    except Exception as ex:
        log("WARN %s: %s" % (key, str(ex)[:100]))


def load_kit():
    for k, name in (
        ("montjuic", "M_BCN_MontjuicAshlar"),
        ("crema",    "M_BCN_CremaMarfil"),
        ("stucco",   "M_BCN_IsabellineStucco"),
        ("floor",    "M_BCN_PlazaLimestone"),
        ("shutter",  "M_BCN_CatalanShutter"),
        ("walnut",   "M_BCN_CatalanWalnut"),
        ("awning",   "M_BCN_MarketAwning"),
        ("iron",     "M_BCN_WroughtIron"),
        ("bronze",   "M_BCN_AgedBronze"),
        ("candle",   "M_BCN_CandleGlass"),
        ("glass",    "M_BCN_GlassDark"),
    ):
        mat = u.load_asset(MAT_DIR + name)
        if not mat:
            raise RuntimeError("Missing Barcelona material: " + MAT_DIR + name)
        M[k] = mat

    for k, name in (
        ("arcade",    "SM_BCN_ArcadeBay"),
        ("upper",     "SM_BCN_UpperFacadeBay"),
        ("balustrade","SM_BCN_CorniceBalustrade"),
        ("lamp",      "SM_BCN_GaudiLamp"),
        ("fountain",  "SM_BCN_ThreeGracesFountain"),
        ("palm",      "SM_BCN_PalmPlanter"),
        ("door",      "SM_BCN_PorticoDoor"),
        ("cafe",      "SM_BCN_CafeSet"),
        ("canopy",    "SM_BCN_MarketCanopy"),
        ("bench",     "SM_BCN_StoneBench"),
    ):
        mesh = u.load_asset(MESH_DIR + name)
        if not mesh:
            raise RuntimeError("Missing Barcelona mesh: " + MESH_DIR + name)
        SM[k] = mesh
    log("loaded complete 1859-1888 Barcelona Plaça Reial kit (11 mats, 10 sculpted meshes)")


def spawn(cls, x, y, z, folder, yaw=0.0, pitch=0.0, tags=None):
    a = actors.spawn_actor_from_class(cls, u.Vector(x, y, z), u.Rotator(pitch=pitch, yaw=yaw, roll=0.0))
    a.set_folder_path(folder)
    a.set_editor_property("tags", [TAG] + (tags or []))
    return a


def box(x0, x1, y0, y1, z0, z1, mat="montjuic", folder="Structure", solid=True, hours=None, yaw=0.0):
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    if sx < 1 or sy < 1 or sz < 1:
        return None
    tags = []
    if hours:
        tags.append(u.Name("FBHour:" + hours))
    if not solid:
        tags.append(u.Name("FBNoCol"))
    a = spawn(u.StaticMeshActor, 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1), folder, yaw=yaw, tags=tags)
    c = a.static_mesh_component
    c.set_static_mesh(shape["Cube"])
    c.set_material(0, M[mat])
    a.set_actor_scale3d(u.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a


def put_mesh(mesh, x, y, z, yaw=0.0, folder="Architecture", scale=(1.0, 1.0, 1.0), solid=True, hours=None, tags=None):
    t = list(tags or [])
    if hours:
        t.append(u.Name("FBHour:" + hours))
    if not solid:
        t.append(u.Name("FBNoCol"))
    a = spawn(u.StaticMeshActor, x, y, z, folder, yaw=yaw, tags=t)
    c = a.static_mesh_component
    c.set_static_mesh(mesh)
    a.set_actor_scale3d(u.Vector(*scale))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a


def candle_light(x, y, z, intensity=16.0, radius=1150.0, folder="Lights", hours=None):
    """True-Earth 1900K warm gaslight / tallow candle point light (governed by AFBRealmSkyActor)."""
    tags = [u.Name("FBLantern"), u.Name("FBNoCol")]
    if hours:
        tags.append(u.Name("FBHour:" + hours))
    p = spawn(u.PointLight, x, y, z, folder, tags=tags)
    lc = p.point_light_component
    lc.set_intensity(intensity)
    lc.set_light_color(u.LinearColor(1.0, 0.44, 0.14))
    setp(lc, "attenuation_radius", radius)
    setp(lc, "source_radius", 24.0)
    lc.set_visibility(False)
    return p


def runtime_gate(gate_id, from_d, to_d, stratum, vertical, style, x, y, z, yaw, width, height, shut=False, breachable=False, folder="Gates"):
    """Spawns a live replicated C++ AFBGate (breachable curfew barricade or portal gate)."""
    cls = u.load_class(None, "/Script/Firebird.AFBGate")
    if not cls:
        cls = u.load_class(None, "/Script/Firebird.FBGate")
    if not cls:
        log("WARN AFBGate class not found; skipping " + gate_id)
        return None
    g = spawn(cls, x, y, z, folder, yaw=yaw)
    setp(g, "gate_id", u.Name(gate_id))
    setp(g, "from_district", u.Name(from_d))
    setp(g, "to_district", u.Name(to_d))
    setp(g, "stratum", int(stratum))
    setp(g, "vertical", bool(vertical))
    setp(g, "style", u.Name(style))
    setp(g, "gate_width", float(width))
    setp(g, "gate_height", float(height))
    setp(g, "shut", bool(shut))
    setp(g, "breachable", bool(breachable))
    return g


def build_plaza_floor_and_porticoes():
    """Serene Montjuic limestone & Crema flagstone plaza + Catalan-vaulted ground porticoes."""
    pad = PORTICO_D + 120.0
    box(-HALF_X - pad, HALF_X + pad, -HALF_Y - pad, HALF_Y + pad, -40.0, 0.0, "floor", "Plaza")

    # Subtle Crema Marfil framing bands tracing the classical geometry of Plaça Reial
    for sy in (-HALF_Y, HALF_Y):
        box(-HALF_X - 45, HALF_X + 45, sy - 42, sy + 42, 0.0, 4.0, "crema", "Plaza", solid=False)
    for sx in (-HALF_X, HALF_X):
        box(sx - 42, sx + 42, -HALF_Y - 45, HALF_Y + 45, 0.0, 4.0, "crema", "Plaza", solid=False)

    # Portico ceilings (Z = 400..440)
    outer_x = HALF_X + PORTICO_D
    outer_y = HALF_Y + PORTICO_D
    # Leave generous stairhead cutouts in NW (X < -1440, Y > HALF_Y) and SE (X > 1440, Y < -HALF_Y) portico ceilings
    box(-1440.0, outer_x, HALF_Y - 10, outer_y + 40, ARCADE_H - 22, ARCADE_H + 18, "montjuic", "Portico")
    box(-outer_x, 1440.0, -outer_y - 40, -HALF_Y + 10, ARCADE_H - 22, ARCADE_H + 18, "montjuic", "Portico")
    # Upper blind backing walls behind the 2nd/3rd story (Z = ARCADE_H..CROWN_Z+120)
    box(-outer_x, outer_x, outer_y, outer_y + 50, ARCADE_H, CROWN_Z + 120, "montjuic", "Portico")
    box(-outer_x, outer_x, -outer_y - 50, -outer_y, ARCADE_H, CROWN_Z + 120, "montjuic", "Portico")

    box(HALF_X - 10, outer_x + 40, -HALF_Y, HALF_Y, ARCADE_H - 22, ARCADE_H + 18, "montjuic", "Portico")
    box(-outer_x - 40, -HALF_X + 10, -HALF_Y, HALF_Y, ARCADE_H - 22, ARCADE_H + 18, "montjuic", "Portico")
    box(outer_x, outer_x + 50, -outer_y, outer_y, ARCADE_H, CROWN_Z + 120, "montjuic", "Portico")
    box(-outer_x - 50, -outer_x, -outer_y, outer_y, ARCADE_H, CROWN_Z + 120, "montjuic", "Portico")

    # Crisp per-bay 3.80 m Montjuic ashlar portico back walls + Crema Marfil pilasters (zero UV stretching!)
    for i in range(-1, NX + 1):
        bx0 = -HALF_X + i * BAY
        bx1 = bx0 + BAY
        for wy0, wy1, pil_y0, pil_y1 in (
            (outer_y, outer_y + 48.0, outer_y - 14.0, outer_y + 4.0),
            (-outer_y - 48.0, -outer_y, -outer_y - 4.0, -outer_y + 14.0),
        ):
            box(bx0, bx1, wy0, wy1, 0.0, ARCADE_H, "montjuic", "Portico")
            box(bx0 - 16.0, bx0 + 16.0, pil_y0, pil_y1, 0.0, ARCADE_H - 18.0, "crema", "Portico", solid=False)
            box(bx0, bx1, pil_y0, pil_y1, 0.0, 42.0, "crema", "Portico", solid=False)
    for j in range(-1, NY + 1):
        by0 = -HALF_Y + j * BAY
        by1 = by0 + BAY
        for wx0, wx1, pil_x0, pil_x1 in (
            (outer_x, outer_x + 48.0, outer_x - 14.0, outer_x + 4.0),
            (-outer_x - 48.0, -outer_x, -outer_x - 4.0, -outer_x + 14.0),
        ):
            box(wx0, wx1, by0, by1, 0.0, ARCADE_H, "montjuic", "Portico")
            box(pil_x0, pil_x1, by0 - 16.0, by0 + 16.0, 0.0, ARCADE_H - 18.0, "crema", "Portico", solid=False)
            box(pil_x0, pil_x1, by0, by1, 0.0, 42.0, "crema", "Portico", solid=False)

    # Roof slabs behind balustrades
    box(-outer_x, outer_x, HALF_Y + 10, outer_y + 40, CROWN_Z - 20, CROWN_Z + 15, "montjuic", "Roof")
    box(-outer_x, outer_x, -outer_y - 40, -HALF_Y - 10, CROWN_Z - 20, CROWN_Z + 15, "montjuic", "Roof")
    box(HALF_X + 10, outer_x + 40, -HALF_Y - 10, HALF_Y + 10, CROWN_Z - 20, CROWN_Z + 15, "montjuic", "Roof")
    box(-outer_x - 40, -HALF_X - 10, -HALF_Y - 10, HALF_Y + 10, CROWN_Z - 20, CROWN_Z + 15, "montjuic", "Roof")


def build_barcelona_enclosure():
    """Assembles the exact unbroken 4-sided 1859 Plaça Reial facade + lived-in portico storefronts & cafes."""
    outer_x = HALF_X + PORTICO_D
    outer_y = HALF_Y + PORTICO_D

    # North Facade (Y = +HALF_Y, facing South -> yaw = 180) & South Facade (Y = -HALF_Y, facing North -> yaw = 0)
    for i in range(NX):
        bx = -HALF_X + (i + 0.5) * BAY
        for sy, fyaw, in_y, wall_y, door_yaw in (
            (HALF_Y,  180.0, HALF_Y + 190.0,  outer_y - 12.0,  180.0),
            (-HALF_Y,   0.0, -HALF_Y - 190.0, -outer_y + 12.0,   0.0),
        ):
            put_mesh(SM["arcade"],     bx, sy, 0.0,      yaw=fyaw, folder="Facades", solid=True)
            # On NW (sy>0, i==1) and SE (sy<0, i==9), replace the closed upper facade with a REAL OPEN
            # Piano Nobile loggia doorway (190 cm wide x 285 cm tall) so players walk smoothly from the
            # corner portico stairs straight out onto the 2nd-story balcony with zero visual or collision wall!
            is_balc_exit = (sy > 0 and i == 1) or (sy < 0 and i == 9)
            if is_balc_exit:
                w_y0, w_y1 = sy - 22.0, sy + 22.0
                # Flanking Montjuic ashlar pilasters framing a clean 190 cm open French balcony threshold
                box(bx - 190.0, bx - 95.0, w_y0, w_y1, ARCADE_H, CROWN_Z, "stucco", "Facades", solid=True)
                box(bx + 95.0,  bx + 190.0, w_y0, w_y1, ARCADE_H, CROWN_Z, "stucco", "Facades", solid=True)
                # Crema Marfil doorway jamb trim & entablature lintel above the 285 cm tall passage
                box(bx - 102.0, bx - 90.0, w_y0 - 6.0, w_y1 + 6.0, ARCADE_H, ARCADE_H + 290.0, "crema", "Facades", solid=False)
                box(bx + 90.0,  bx + 102.0, w_y0 - 6.0, w_y1 + 6.0, ARCADE_H, ARCADE_H + 290.0, "crema", "Facades", solid=False)
                box(bx - 190.0, bx + 190.0, w_y0 - 6.0, w_y1 + 6.0, ARCADE_H + 285.0, ARCADE_H + 315.0, "crema", "Facades", solid=True)
                # Solid 3rd-story stucco facade above the balcony portal (Z = 735..1040)
                box(bx - 190.0, bx + 190.0, w_y0, w_y1, ARCADE_H + 315.0, CROWN_Z, "stucco", "Facades", solid=True)
                # Warm recessed dark glass upper window framing the 3rd floor
                box(bx - 62.0, bx + 62.0, w_y0 - 8.0, w_y1 + 8.0, ARCADE_H + 365.0, ARCADE_H + 555.0, "shutter", "Facades", solid=False)
            else:
                put_mesh(SM["upper"],      bx, sy, ARCADE_H, yaw=fyaw, folder="Facades", solid=True)
            put_mesh(SM["balustrade"], bx, sy, CROWN_Z,  yaw=fyaw, folder="Facades", solid=False)
            # Arched 1888 Catalan walnut & glass storefronts recessed cleanly along inner portico back walls!
            if i in (1, 3, 5, 7, 9):
                put_mesh(SM["door"], bx, wall_y, 0.0, yaw=door_yaw, folder="PorticoLife", solid=False)
            # Tasteful marble-top cafe bistro tables tucked neatly inside alternating shaded portico bays
            if i in (2, 4, 6, 8):
                cafe_y = sy + (255.0 if sy > 0 else -255.0)
                put_mesh(SM["cafe"], bx, cafe_y, 0.0, yaw=door_yaw, folder="PorticoLife", solid=False)
            # Warm 1900K portico lantern every 2 bays
            if i % 2 == 1:
                candle_light(bx, in_y, 330.0, intensity=16.0, radius=1050.0, folder="Lights")

    # East Facade (X = +HALF_X, facing West -> yaw = 90) & West Facade (X = -HALF_X, facing East -> yaw = -90)
    for j in range(NY):
        by = -HALF_Y + (j + 0.5) * BAY
        for sx, fyaw, in_x, wall_x, door_yaw in (
            (HALF_X,   90.0, HALF_X + 190.0,  outer_x - 12.0,   90.0),
            (-HALF_X, -90.0, -HALF_X - 190.0, -outer_x + 12.0, -90.0),
        ):
            put_mesh(SM["arcade"],     sx, by, 0.0,      yaw=fyaw, folder="Facades", solid=True)
            put_mesh(SM["upper"],      sx, by, ARCADE_H, yaw=fyaw, folder="Facades", solid=True)
            put_mesh(SM["balustrade"], sx, by, CROWN_Z,  yaw=fyaw, folder="Facades", solid=False)
            if j in (1, 3, 5):
                put_mesh(SM["door"], wall_x, by, 0.0, yaw=door_yaw, folder="PorticoLife", solid=False)
            if j in (2, 4):
                cafe_x = sx + (255.0 if sx > 0 else -255.0)
                put_mesh(SM["cafe"], cafe_x, by, 0.0, yaw=door_yaw, folder="PorticoLife", solid=False)
            if j % 2 == 1:
                candle_light(in_x, by, 330.0, intensity=16.0, radius=1050.0, folder="Lights")

    # Hand-cut Montjuic stone corner piers joining the 4 arcades seamlessly
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * HALF_X, sy * HALF_Y
            box(cx - 48, cx + 48, cy - 48, cy + 48, 0.0, CROWN_Z + 128, "montjuic", "Facades")
            box(cx - 56, cx + 56, cy - 56, cy + 56, ARCADE_H - 18, ARCADE_H + 8, "crema", "Facades", solid=False)
            box(cx - 58, cx + 58, cy - 58, cy + 58, CROWN_Z - 18, CROWN_Z + 6, "crema", "Facades", solid=False)


def build_centerpiece_and_gameplay_props():
    """Exact 1876-1888 Plaça Reial centerpiece + 4 Palm Planter cover islands + Day/Night tactical layout!"""
    # 1. Centerpiece Monument: Font de les Tres Gracies (1876, Antoni Rovira i Trias)
    put_mesh(SM["fountain"], 0.0, 0.0, 0.0, yaw=0.0, folder="Centerpiece", solid=True)

    # 2. Antoni Gaudi's 1879 6-Arm Cast-Iron Lampposts (Fanals de Gaudi) flanking East & West!
    for lx in (-740.0, 740.0):
        put_mesh(SM["lamp"], lx, 0.0, 0.0, yaw=0.0, folder="Centerpiece", solid=True)
        candle_light(lx, 0.0, 445.0, intensity=25.0, radius=1750.0, folder="Lights")

    # 3. FOUR ICONIC PLAÇA REIAL TALL MEDITERRANEAN PALMS IN OCTAGONAL CREMA MARFIL PLANTERS!
    # Positioned symmetrically at (+-1080, +-680) -> frames the Three Graces Fountain cleanly from every
    # approach while providing 92 cm chest-high marble tactical cover islands and dappled Mediterranean shade!
    for idx, (px, py) in enumerate(((-1080.0, 680.0), (1080.0, 680.0), (-1080.0, -680.0), (1080.0, -680.0))):
        put_mesh(SM["palm"], px, py, 0.0, yaw=idx * 47.0 + 18.0, folder="Palms", solid=True)

    # 4. Four Sculpted 1859 Crema Marfil & Wrought-Iron Plaza Benches framing the outer promenade
    for bx, by, byaw in (
        (-1320.0,  940.0, 180.0),
        ( 1320.0,  940.0, 180.0),
        (-1320.0, -940.0,   0.0),
        ( 1320.0, -940.0,   0.0),
    ):
        put_mesh(SM["bench"], bx, by, 0.0, yaw=byaw, folder="Furniture", solid=True)

    # 5. LIVE DAY PIECES (FBHour:dawn,day): 4 Authentic 1888 Catalan Striped Linen Flower/Citrus Canopies!
    # Cleanly aligned along East & West plaza approaches -> waist-high marble counter CQB cover by Day!
    for cx, cy, cyaw in (
        (-1520.0,  390.0, -90.0),
        (-1520.0, -390.0, -90.0),
        ( 1520.0,  390.0,  90.0),
        ( 1520.0, -390.0,  90.0),
    ):
        put_mesh(SM["canopy"], cx, cy, 0.0, yaw=cyaw, folder="HourDay", solid=True, hours="dawn,day")

    # 6. LIVE NIGHT PIECES (FBHour:dusk,night): Curfew Barricade + Sculpted Iron-Capped Bollards!
    # Low sculpted Montjuic & wrought-iron bollards framing the south-mid breachable curfew barricade (X=0, Y=-640)
    # (No tall bright white pillars that blow out under night candlelight!)
    for by_p in (-780.0, -500.0):
        box(-24.0, 24.0, by_p - 24.0, by_p + 24.0, 0.0, 128.0, "montjuic", "Mid", solid=True)
        box(-28.0, 28.0, by_p - 28.0, by_p + 28.0, 124.0, 142.0, "iron", "Mid", solid=False)
        box(-18.0, 18.0, by_p - 18.0, by_p + 18.0, 142.0, 162.0, "bronze", "Mid", solid=False)
    # Breachable Night Curfew Barricade (AFBGate): OPEN by Day, SHUT at Night until shot open (persists across hours!)
    runtime_gate("gate_bcn_mid_breach", "barcelona", "barcelona", 0, False, "barricade",
                 0.0, -640.0, 0.0, 0.0, 240.0, 220.0, shut=False, breachable=True, folder="HourNight")

    # Subtle Night-only iron security bollards along North-Mid choke
    for nx_b in (-260.0, 260.0):
        box(nx_b - 55, nx_b + 55, 620, 665, 0.0, 96.0, "walnut", "HourNight", solid=True, hours="dusk,night")
        box(nx_b - 60, nx_b + 60, 616, 669, 92.0, 102.0, "iron", "HourNight", solid=False, hours="dusk,night")


def build_piano_nobile_balconies_and_cafe():
    """Playable 2nd-story Piano Nobile balconies (NW & SE) + portico stairs + Cafe Deja Vu door."""
    outer_x = HALF_X + PORTICO_D
    outer_y = HALF_Y + PORTICO_D
    balc_z = ARCADE_H  # 420 cm

    # Two opposing playable 2nd-story cantilevered Crema Marfil Piano Nobile balconies (NW & SE)
    # Gives authentic CoD/CS vertical sightlines over the fountain & palms with zero plaza clutter!
    for side_name, x0, x1, y_edge, inward_sign in (
        ("NW", -1720.0, -740.0,  HALF_Y, -1.0),
        ("SE",   740.0, 1720.0, -HALF_Y,  1.0),
    ):
        y_a = y_edge if inward_sign > 0 else y_edge - 235.0
        y_b = y_edge + 235.0 if inward_sign > 0 else y_edge
        # Solid Crema Marfil cantilevered balcony slab (235 cm deep -> clears upper facade Juliet balconies cleanly!)
        box(x0, x1, y_a, y_b, balc_z - 22.0, balc_z, "crema", "Balconies", solid=True)
        # Carved Montjuic underside corbel brackets every 190 cm
        cx = x0 + 60.0
        while cx <= x1 - 40.0:
            box(cx - 14.0, cx + 14.0, y_a + 12.0, y_b - 12.0, balc_z - 58.0, balc_z - 22.0, "montjuic", "Balconies", solid=False)
            cx += 190.0
        # Forged-iron waist-high railing (chest-high 96 cm top rail so players shoot cleanly over it!)
        rail_y = y_b - 10.0 if inward_sign > 0 else y_a + 10.0
        box(x0, x1, rail_y - 5.0, rail_y + 5.0, balc_z + 90.0, balc_z + 98.0, "iron", "Balconies", solid=False)
        box(x0, x1, rail_y - 4.0, rail_y + 4.0, balc_z + 6.0, balc_z + 12.0, "iron", "Balconies", solid=False)
        # Low solid stone curb (44 cm) keeps players from accidentally slipping off while shooting
        box(x0, x1, rail_y - 7.0, rail_y + 7.0, balc_z, balc_z + 44.0, "crema", "Balconies", solid=True)
        # Vertical iron balusters
        bx = x0 + 18.0
        while bx <= x1 - 12.0:
            box(bx - 3.0, bx + 3.0, rail_y - 3.0, rail_y + 3.0, balc_z + 12.0, balc_z + 90.0, "iron", "Balconies", solid=False)
            bx += 58.0
        # End-cap railing on the open mid-plaza end
        end_x = x1 if side_name == "NW" else x0
        box(end_x - 5.0, end_x + 5.0, y_a, y_b, balc_z + 90.0, balc_z + 98.0, "iron", "Balconies", solid=False)
        box(end_x - 6.0, end_x + 6.0, y_a, y_b, balc_z, balc_z + 44.0, "crema", "Balconies", solid=True)

        # Warm 1900K wall sconce illuminating each balcony entrance
        sconce_x = x0 + 110.0 if side_name == "NW" else x1 - 110.0
        sconce_y = y_edge + inward_sign * 30.0
        candle_light(sconce_x, sconce_y, balc_z + 235.0, intensity=13.0, radius=850.0, folder="Lights")

        # Smooth walkable Montjuic stone staircase inside the corner portico climbing Z=0 -> Z=420!
        # Low-rise 24-step classical flight (17.5 cm rise, 25 cm tread) so normal character walking climbs effortlessly!
        steps = 24
        step_h = balc_z / float(steps)
        if side_name == "NW":
            stair_y0, stair_y1 = HALF_Y + 95.0, HALF_Y + 295.0
            for s in range(steps):
                sx0 = -2240.0 + s * 24.0
                sx1 = sx0 + 30.0
                box(sx0, sx1, stair_y0, stair_y1, max(0.0, s * step_h - 16.0), (s + 1) * step_h, "montjuic", "Balconies", solid=True)
            # Generous upper landing bridge connecting stair top cleanly into balcony slab at X=-1680..-1440
            box(-1680.0, -1440.0, HALF_Y - 22.0, stair_y1, balc_z - 22.0, balc_z, "crema", "Balconies", solid=True)
            candle_light(-1960.0, HALF_Y + 195.0, 310.0, intensity=12.0, radius=720.0, folder="Lights")
        else:
            stair_y0, stair_y1 = -HALF_Y - 295.0, -HALF_Y - 95.0
            for s in range(steps):
                sx1 = 2240.0 - s * 24.0
                sx0 = sx1 - 30.0
                box(sx0, sx1, stair_y0, stair_y1, max(0.0, s * step_h - 16.0), (s + 1) * step_h, "montjuic", "Balconies", solid=True)
            box(1440.0, 1680.0, stair_y0, -HALF_Y + 22.0, balc_z - 22.0, balc_z, "crema", "Balconies", solid=True)
            candle_light(1960.0, -HALF_Y - 195.0, 310.0, intensity=12.0, radius=720.0, folder="Lights")

    # Cafe Deja Vu door (GamesOS World Charter R15/Cafe rule): tucked quietly into the SW corner portico,
    # near the SW PlayerStart and off the main combat lane, marked with an aged bronze frame & 1900K threshold lantern.
    cafe_x, cafe_y = -outer_x + 14.0, -HALF_Y - 190.0
    put_mesh(SM["door"], cafe_x, cafe_y, 0.0, yaw=-90.0, folder="CafeDejaVu", solid=False, tags=[u.Name("FBCafeDejaVu")])
    box(cafe_x - 4.0, cafe_x + 22.0, cafe_y - 98.0, cafe_y + 98.0, 290.0, 326.0, "bronze", "CafeDejaVu", solid=False)
    candle_light(cafe_x + 55.0, cafe_y, 320.0, intensity=14.0, radius=680.0, folder="CafeDejaVu")


def build_sky_clock_and_audio():
    """Single solved True-Earth Sky-Clock lighting rig at Barcelona's real coordinates (41.380 N, 2.175 E)."""
    s = spawn(u.DirectionalLight, 0, 0, 2600, "Lights", yaw=-38.0, pitch=-51.0)
    lc = s.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_intensity(9.6)
    lc.set_light_color(u.LinearColor(1.0, 0.94, 0.85))
    setp(lc, "atmosphere_sun_light", True)
    setp(lc, "volumetric_scattering_intensity", 0.75)

    sky = spawn(u.SkyAtmosphere, 0, 0, 0, "Lights").get_component_by_class(u.SkyAtmosphereComponent)
    setp(sky, "sky_luminance_factor", u.LinearColor(1.0, 1.0, 1.0))

    sl = spawn(u.SkyLight, 0, 0, 1800, "Lights").light_component
    sl.set_mobility(u.ComponentMobility.MOVABLE)
    setp(sl, "real_time_capture", True)
    sl.set_intensity(2.35)

    fog = spawn(u.ExponentialHeightFog, 0, 0, 120, "Lights").component
    setp(fog, "fog_density", 0.0032)
    setp(fog, "fog_height_falloff", 0.08)
    setp(fog, "fog_inscattering_luminance", u.LinearColor(0.30, 0.28, 0.24))
    setp(fog, "enable_volumetric_fog", True)

    pp = spawn(u.PostProcessVolume, 0, 0, 0, "Lights")
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for k, v in (
        ("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL),
        ("auto_exposure_apply_physical_camera_exposure", False),
        ("auto_exposure_bias", 0.68),
        ("bloom_intensity", 0.42),
        ("vignette_intensity", 0.24),
        ("color_saturation", u.Vector4(1.08, 1.08, 1.08, 1.0)),
        ("color_contrast", u.Vector4(1.04, 1.04, 1.04, 1.0)),
        ("color_gain", u.Vector4(1.04, 1.00, 0.93, 1.0)),
        ("local_exposure_shadow_contrast_scale", 0.55),
        ("local_exposure_highlight_contrast_scale", 0.86),
    ):
        setp(st, "override_" + k, True)
        setp(st, k, v)
    pp.set_editor_property("settings", st)

    # Open Mediterranean limestone plaza acoustic reverb (GAME_AUDIO_STANDARD GA-5)
    try:
        av = spawn(u.AudioVolume, 0.0, 0.0, 420.0, "Audio")
        av.set_actor_scale3d(u.Vector(24.0, 16.0, 6.0))
        rs = u.ReverbSettings()
        setp(rs, "apply_reverb", True)
        setp(rs, "volume", 0.32)
        setp(rs, "fade_time", 0.65)
        setp(av, "settings", rs)
    except Exception as ex:
        log("WARN AudioVolume: " + str(ex)[:100])

    # Live C++ AFBRealmSkyActor at Barcelona Plaça Reial's ACTUAL latitude & longitude!
    sky_cls = u.load_class(None, "/Script/Firebird.FBRealmSkyActor")
    if sky_cls:
        ra = spawn(sky_cls, 0, 0, 0, "Lights")
        setp(ra, "dome_id", u.Name("realm"))
        setp(ra, "obs_lat", 41.380)
        setp(ra, "obs_lon", 2.175)
        setp(ra, "unix_time", 1790081478.0)
        log("placed live FBRealmSkyActor at Barcelona (41.380 N, 2.175 E)")

    world_cls = u.load_class(None, "/Script/Firebird.FBAshgateWorld")
    if world_cls:
        aw = spawn(world_cls, 0, 0, 0, "Gates")
        setp(aw, "active_hour", u.Name("day"))
        log("placed live FBAshgateWorld for 4-hour sky clock (H key)")

    # Tier-1 AAA 1888 Barcelona Gothic Quarter Skyline, Hills & Mediterranean Cypress Horizon Ring
    horizon.spawn_old_world_horizon(
        tag_name="BCN",
        center_xy=(0.0, 0.0),
        inner_radius_cm=3600.0,
        stone_mat=M["montjuic"],
        city_seed=1888,
        folder="WorldHorizon",
    )


def build_starts():
    """4 balanced diagonal starts sheltered near the 4 corner portico openings (zero direct spawn-to-spawn LOS!)."""
    spawn(u.PlayerStart, -1820.0, -920.0, 110.0, "Starts", yaw=26.0)
    spawn(u.PlayerStart,  1820.0,  920.0, 110.0, "Starts", yaw=-154.0)
    spawn(u.PlayerStart, -1820.0,  920.0, 110.0, "Starts", yaw=-26.0)
    spawn(u.PlayerStart,  1820.0, -920.0, 110.0, "Starts", yaw=154.0)


try:
    load_kit()
    if E.does_asset_exist(MAP_PATH):
        levels.load_level(MAP_PATH)
        for a in actors.get_all_level_actors():
            if TAG in a.get_editor_property("tags"):
                actors.destroy_actor(a)
    elif not levels.new_level(MAP_PATH):
        raise RuntimeError("new_level failed: " + MAP_PATH)

    build_plaza_floor_and_porticoes()
    build_barcelona_enclosure()
    build_centerpiece_and_gameplay_props()
    build_piano_nobile_balconies_and_cafe()
    build_sky_clock_and_audio()
    build_starts()

    # Set initial editor visibility for FBHour: actors so Day editor renders match default Day cleanly
    for a in actors.get_all_level_actors():
        for tg in a.get_editor_property("tags"):
            ts = str(tg)
            if ts.startswith("FBHour:"):
                ok = "day" in [p.strip() for p in ts[7:].split(",")]
                a.set_actor_hidden_in_game(not ok)
                a.set_is_temporarily_hidden_in_editor(not ok)
                if isinstance(a, u.PointLight):
                    a.point_light_component.set_visibility(ok)
                if not ok:
                    a.set_actor_enable_collision(False)
                break

    if not levels.save_current_level():
        raise RuntimeError("save failed: " + MAP_PATH)
    log("saved %s (%d actors)" % (MAP_PATH, len(actors.get_all_level_actors())))
    log("DONE")
except Exception:
    u.log_error("FB_BCN " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
