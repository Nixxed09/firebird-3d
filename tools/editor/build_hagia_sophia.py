r"""
FIREBIRD — BYZANTINE HAGIA SOPHIA PENDENTIVE BASILICA (537 AD / RESTORED 1888, TIER-2 PHOTOREAL AAA)
Map: /Game/Firebird/Maps/L_HagiaSophia

Resurrects Anthemius & Isidore's Great Church of Constantinople following the 7-Stage Old-World
Resurrection & AAA System (docs/OLD_WORLD_RESURRECTION_AAA_SYSTEM.md):
  - TRUE-EARTH ANCHOR: Istanbul / Constantinople (41.0086 N, 28.9802 E), single sky-lighting.v1.json + 1900K oil lamps.
  - WEST IMPERIAL FORECOURT (X = -3240..-1960):
      * Banded Byzantine brick-and-marble Triple-Portal Imperial Facade flanked by 4 towering 32 m Spire Towers!
      * Quiet SW Cloister Cafe Deja Vu door (FBCafeDejaVu).
  - GREAT PENDENTIVE BASILICA & GOLDEN DOME (Center at (0, 0)):
      * 22.4 m Gold-Mosaic Ribbed Pendentive Dome riding on a sunlit ring of 24 arched base clerestory windows,
        flanked East & West by cascading Gold-Mosaic Semi-Domes!
      * Open walk-through 2-story Verd Antique green-marble & Imperial Porphyry colonnades separating the Nave
        from the North & South Side Aisles!
      * Playable 2nd-story Imperial Marble Galleries (Z = 420 cm) reached smoothly by two 20-step Proconnesian
        staircases (21 cm rise x 31 cm wide treads = 34.1 deg slope, verified by real swept walk!).
      * Low-hanging circular gilded-bronze Polycandelon ring chandeliers (1900K warm candlelight breath)
        hovering above the inlaid Omphalion coronation floor circle!
  - TIER-1 AAA UPGRADES:
      * UE 5.8 Nanite enabled on all 9 sculpted Byzantine FBX meshes.
      * Weathered world-space macro patina PBR shaders (SAMPLERTYPE_MASKS, zero CG tiling).
      * Distant 1888 Constantinople / Golden Horn Old-World Skyline, Hills & Cypress Horizon Ring.

Run: .\tools\ue-hagia-sophia.ps1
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

MAP_PATH = "/Game/Firebird/Maps/L_HagiaSophia"
MAT_DIR = "/Game/Firebird/Materials/HagiaSophia/"
MESH_DIR = "/Game/Firebird/ArtKitV01/HagiaSophia/"
TAG = u.Name("HS")

COL_Y = 800.0        # Open 2-story Verd Antique & Porphyry nave colonnades (16.0 m clear central nave!)
OUTER_Y = 1440.0     # Outer Basilica marble-and-brick side walls (6.4 m wide walkable side aisles!)
GAL_Z = 420.0        # Playable 2nd-story Imperial Marble Gallery height
DOME_Z = 1140.0      # Pendentive Dome spring elevation

M = {}
SM = {}


def log(msg):
    u.log("FB_HS " + msg)


def setp(obj, key, val):
    try:
        obj.set_editor_property(key, val)
    except Exception as ex:
        log("WARN %s: %s" % (key, str(ex)[:100]))


def load_kit():
    for k, name in (
        ("brick",    "M_HS_ByzantineBrick"),
        ("marble",   "M_HS_ProconnesianMarble"),
        ("gold",     "M_HS_GoldMosaic"),
        ("verd",     "M_HS_VerdAntique"),
        ("porphyry", "M_HS_ImperialPorphyry"),
        ("floor",    "M_HS_OmphalionFloor"),
        ("lead",     "M_HS_LeadDomeRoof"),
        ("bronze",   "M_HS_AgedBronze"),
        ("candle",   "M_HS_CandleGlass"),
        ("bark",     "M_HS_CypressBark"),
        ("foliage",  "M_HS_MediterraneanFoliage"),
    ):
        mat = u.load_asset(MAT_DIR + name)
        if not mat:
            raise RuntimeError("Missing Hagia Sophia material: " + MAT_DIR + name)
        M[k] = mat

    for k, name in (
        ("dome",      "SM_HS_PendentiveDome"),
        ("semi",      "SM_HS_SemiDome"),
        ("bay",       "SM_HS_ByzantineBay"),
        ("facade",    "SM_HS_ImperialFacade"),
        ("spire",     "SM_HS_SpireTower"),
        ("poly",      "SM_HS_Polycandelon"),
        ("lamp",      "SM_HS_StandingLamp"),
        ("pulpit",    "SM_HS_ImperialPulpit"),
        ("parapet",   "SM_HS_MarbleParapet"),
        ("urn",       "SM_HS_MarbleUrn"),
        ("ivy",       "SM_HS_IvyCluster"),
        ("cypress",   "SM_HS_CypressTree"),
    ):
        mesh = u.load_asset(MESH_DIR + name)
        if not mesh:
            raise RuntimeError("Missing Hagia Sophia mesh: " + MESH_DIR + name)
        SM[k] = mesh
    log("loaded Hagia Sophia Tier-2 Photoreal AAA kit (11 mats, 12 Nanite/botanical meshes)")


def spawn(cls, x, y, z, folder, yaw=0.0, pitch=0.0, tags=None):
    a = actors.spawn_actor_from_class(cls, u.Vector(x, y, z), u.Rotator(pitch=pitch, yaw=yaw, roll=0.0))
    a.set_folder_path(folder)
    a.set_editor_property("tags", [TAG] + (tags or []))
    return a


def box(x0, x1, y0, y1, z0, z1, mat_key, folder, solid=True, hours=None, tags=None, yaw=0.0):
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(2.0, x1 - x0) / 100.0, max(2.0, y1 - y0) / 100.0, max(2.0, z1 - z0) / 100.0
    extra = list(tags or [])
    if hours:
        extra.append(u.Name("FBHour:" + hours))
    if not solid:
        extra.append(u.Name("FBNoCol"))
    a = spawn(u.StaticMeshActor, cx, cy, cz, folder, yaw=yaw, tags=extra)
    c = a.static_mesh_component
    c.set_static_mesh(shape["Cube"])
    c.set_material(0, M[mat_key])
    a.set_actor_scale3d(u.Vector(sx, sy, sz))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        a.set_actor_enable_collision(False)
    return a


def put_mesh(mesh, x, y, z, yaw=0.0, folder="Architecture", scale=(1.0, 1.0, 1.0), solid=True, hours=None, tags=None):
    extra = list(tags or [])
    if hours:
        extra.append(u.Name("FBHour:" + hours))
    if not solid:
        extra.append(u.Name("FBNoCol"))
    a = spawn(u.StaticMeshActor, x, y, z, folder, yaw=yaw, tags=extra)
    c = a.static_mesh_component
    c.set_static_mesh(mesh)
    a.set_actor_scale3d(u.Vector(*scale))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        a.set_actor_enable_collision(False)
    return a


def candle_light(x, y, z, intensity=16.5, radius=1360.0, folder="Lights", hours=None):
    """True-Earth 1900K warm amber Byzantine oil-lamp candlelight governed by AFBRealmSkyActor."""
    tags = [u.Name("FBLantern"), u.Name("FBNoCol")]
    if hours:
        tags.append(u.Name("FBHour:" + hours))
    p = spawn(u.PointLight, x, y, z, folder, tags=tags)
    lc = p.point_light_component
    lc.set_intensity(float(intensity))
    lc.set_light_color(u.LinearColor(1.0, 0.44, 0.14))
    setp(lc, "attenuation_radius", float(radius))
    setp(lc, "source_radius", 26.0)
    lc.set_visibility(False)
    return p


def sky_bounce(x, y, z, radius=2300.0, folder="Lights"):
    """True-Earth 24-window Dome Base Clerestory daylight bounce (scaled by AFBRealmSkyActor)."""
    p = spawn(u.PointLight, x, y, z, folder, tags=[u.Name("FBSkyBounce"), u.Name("FBNoCol")])
    lc = p.point_light_component
    lc.set_intensity(58.0)
    lc.set_light_color(u.LinearColor(1.0, 0.93, 0.82))
    setp(lc, "attenuation_radius", float(radius))
    setp(lc, "source_radius", 200.0)
    return p


def runtime_gate(gate_id, from_d, to_d, stratum, vertical, style, x, y, z, yaw, width, height, shut=False, breachable=False, folder="Gates"):
    cls = u.load_class(None, "/Script/Firebird.AFBGate") or u.load_class(None, "/Script/Firebird.FBGate")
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


def build_floors_and_omphalion():
    """Tiled 4.8 m Proconnesian & Porphyry Basilica floor + Central Imperial Omphalion Coronation Circle!"""
    for ix in range(-3120, 2160, 480):
        for iy in range(-1200, 1440, 480):
            mat_k = "floor" if ix >= -1920 else "marble"
            box(ix - 240.0, ix + 240.0, iy - 240.0, iy + 240.0, -40.0, 0.0, mat_k, "Floor", solid=True)

    # Iconic Central Omphalion ("Navel of the World") concentric imperial marble coronation rings at (0, 0)!
    for rad, h_z, mat_k in (
        (4.60, 1.4, "bronze"),
        (4.30, 1.8, "marble"),
        (3.40, 2.2, "porphyry"),
        (2.35, 2.6, "bronze"),
        (2.10, 3.0, "verd"),
        (1.15, 3.4, "porphyry"),
    ):
        a = spawn(u.StaticMeshActor, 0.0, 0.0, h_z, "Floor", tags=[u.Name("FBNoCol")])
        c = a.static_mesh_component
        c.set_static_mesh(shape["Cylinder"])
        c.set_material(0, M[mat_k])
        a.set_actor_scale3d(u.Vector(rad, rad, 0.03))
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        a.set_actor_enable_collision(False)


def build_basilica_structure():
    """Imperial Triple-Portal Facade + 4 Constantinople Spire Towers + 2-Story Colonnades + Pendentive Dome & Semi-Domes!"""
    # 1. WEST IMPERIAL TRIPLE-PORTAL ENTRANCE FACADE (X = -1920, Y = 0, yaw = -90)
    put_mesh(SM["facade"], -1920.0, 0.0, 0.0, yaw=-90.0, folder="ImperialFacade", solid=True)
    # Connect West Facade shoulders (Y = +-780..+-1440) to outer Basilica walls in crisp 1:1-scaled tiled brick!
    for sy in (-1.0, 1.0):
        y_a = 780.0 if sy > 0 else -1480.0
        y_m = 1130.0 if sy > 0 else -1130.0
        y_b = 1480.0 if sy > 0 else -780.0
        for ya, yb in ((y_a, y_m), (y_m, y_b)):
            box(-1975.0, -1865.0, ya, yb, 0.0, 420.0, "marble", "ImperialFacade", solid=True)
            box(-1975.0, -1865.0, ya, yb, 420.0, 800.0, "brick", "ImperialFacade", solid=True)
            box(-1975.0, -1865.0, ya, yb, 800.0, 1180.0, "brick", "ImperialFacade", solid=True)

    # 2. FOUR SOARING 32 M CONSTANTINOPLE SPIRE TOWERS framing all 4 exterior corners!
    for tx, ty in (
        (-2160.0, -1420.0),
        (-2160.0,  1420.0),
        ( 2140.0, -1420.0),
        ( 2140.0,  1420.0),
    ):
        put_mesh(SM["spire"], tx, ty, 0.0, yaw=0.0, folder="SpireTowers", solid=False)

    # Forecourt low perimeter stone walls (West X = -3260, North/South Y = +-1440, tiled per 4.8 m!)
    for fx in (-2980.0, -2500.0):
        for sy in (-1.0, 1.0):
            wy = sy * OUTER_Y
            box(fx - 240.0, fx + 240.0, wy - 40.0, wy + 40.0, 0.0, 440.0, "brick", "Forecourt", solid=True)
            box(fx - 240.0, fx + 240.0, wy - 52.0, wy + 52.0, 440.0, 485.0, "marble", "Forecourt", solid=False)
    for py in (-1080.0, -540.0, 0.0, 540.0, 1080.0):
        box(-3300.0, -3230.0, py - 265.0, py + 265.0, 0.0, 130.0, "marble", "Forecourt", solid=True)

    # 3. OPEN WALK-THROUGH 2-STORY BYZANTINE COLONNADES (5 x 4.8 m bays along North & South Nave flanks!)
    for bx in (-960.0, -480.0, 0.0, 480.0, 960.0):
        put_mesh(SM["bay"], bx, -COL_Y, 0.0, yaw=0.0, folder="NaveColonnades", solid=True)
        put_mesh(SM["bay"], bx,  COL_Y, 0.0, yaw=0.0, folder="NaveColonnades", solid=True)

    # Four colossal Byzantine main buttress piers carrying the 4 gold-mosaic Pendentives!
    for px, py in ((-1240.0, -860.0), (1240.0, -860.0), (1240.0, 860.0), (-1240.0, 860.0)):
        box(px - 110.0, px + 110.0, py - 110.0, py + 110.0, 0.0, 420.0, "marble", "Piers", solid=True)
        box(px - 105.0, px + 105.0, py - 105.0, py + 105.0, 420.0, 1180.0, "brick", "Piers", solid=True)

    # 4. OUTER BASILICA SIDE & EAST APSE WALLS (tiled cleanly per 4.8 m — Proconnesian marble lower + brick + gold mosaic frieze!)
    for ix in range(-1680, 1920, 480):
        for sy in (-1.0, 1.0):
            wy = sy * OUTER_Y
            box(ix - 240.0, ix + 240.0, wy - 45.0, wy + 45.0, 0.0, 420.0, "marble", "OuterWalls", solid=True)
            box(ix - 240.0, ix + 240.0, wy - 45.0, wy + 45.0, 420.0, 860.0, "brick", "OuterWalls", solid=True)
            box(ix - 240.0, ix + 240.0, wy - 45.0, wy + 45.0, 860.0, DOME_Z + 40.0, "gold", "OuterWalls", solid=False)
            # Side-aisle ceiling slab sealing cleanly between Colonnade (Y=+-800) and Outer Wall (Y=+-1440) at Z=1140 cm!
            cy0 = COL_Y - 40.0 if sy > 0 else -OUTER_Y - 40.0
            cy1 = OUTER_Y + 40.0 if sy > 0 else -COL_Y + 40.0
            box(ix - 240.0, ix + 240.0, cy0, cy1, DOME_Z, DOME_Z + 45.0, "gold", "RoofVaults", solid=False)
            box(ix - 240.0, ix + 240.0, cy0, cy1, DOME_Z + 45.0, DOME_Z + 80.0, "lead", "RoofVaults", solid=False)

    # East Sanctuary Apse Wall (X = +1920, tiled per 4.8 m) with golden Mihrab/Apse mosaic niche!
    for iy in (-1200.0, -720.0, -240.0, 240.0, 720.0, 1200.0):
        box(1880.0, 1960.0, iy - 240.0, iy + 240.0, 0.0, 420.0, "marble", "OuterWalls", solid=True)
        box(1880.0, 1960.0, iy - 240.0, iy + 240.0, 420.0, 860.0, "brick", "OuterWalls", solid=True)
        box(1880.0, 1960.0, iy - 240.0, iy + 240.0, 860.0, DOME_Z + 60.0, "gold", "OuterWalls", solid=False)
    # Gilded Sanctuary Apse triumphal framing pillars at East end
    for ay in (-340.0, 340.0):
        box(1820.0, 1890.0, ay - 45.0, ay + 45.0, 0.0, 720.0, "porphyry", "OuterWalls", solid=True)
        box(1812.0, 1898.0, ay - 52.0, ay + 52.0, 720.0, 770.0, "bronze", "OuterWalls", solid=False)

    # 5. SOARING 22.4 M GOLD-MOSAIC PENDENTIVE DOME + EAST & WEST CASCADING SEMI-DOMES!
    put_mesh(SM["dome"], 0.0, 0.0, DOME_Z - 20.0, yaw=0.0, folder="RoofVaults", scale=(1.04, 1.04, 1.04), solid=False)
    # East Semi-Dome (projects +X toward Sanctuary Apse) & West Semi-Dome (projects -X toward Imperial Portal!)
    put_mesh(SM["semi"],  980.0, 0.0, DOME_Z - 110.0, yaw=0.0,   folder="RoofVaults", scale=(1.06, 1.06, 1.04), solid=False)
    put_mesh(SM["semi"], -980.0, 0.0, DOME_Z - 110.0, yaw=180.0, folder="RoofVaults", scale=(1.06, 1.06, 1.04), solid=False)
    # Watertight cornice soffits bridging East/West apse ends cleanly under semi-domes
    for sx in (-1680.0, 1680.0):
        box(sx - 260.0, sx + 260.0, -860.0, 860.0, DOME_Z - 110.0, DOME_Z - 65.0, "gold", "RoofVaults", solid=False)
        box(sx - 260.0, sx + 260.0, -860.0, 860.0, DOME_Z - 65.0, DOME_Z - 30.0, "lead", "RoofVaults", solid=False)

    # Sunlit 24-Window Clerestory Dome Aperture Sky-Bounce Lights!
    sky_bounce(0.0, 0.0, 1020.0, radius=2600.0, folder="Lights")
    sky_bounce(-960.0, 0.0, 880.0, radius=1850.0, folder="Lights")
    sky_bounce(960.0, 0.0, 880.0, radius=1850.0, folder="Lights")


def build_imperial_galleries_and_stairs():
    """Playable 2nd-Story Imperial Marble Galleries (Z = 420 cm) + Two Smooth 20-Step Proconnesian Staircases!"""
    for sy_sign in (1.0, -1.0):
        y0 = 815.0 if sy_sign > 0 else -1405.0
        y1 = 1405.0 if sy_sign > 0 else -815.0
        # Generous elevated Proconnesian marble Imperial Gallery deck starting cleanly at Step 19 top (X = -1060..+1140)
        # so zero overhanging slab ever blocks the top steps!
        box(-1060.0, 1140.0, y0, y1, GAL_Z - 22.0, GAL_Z, "marble", "ImperialGallery", solid=True)

        # Carved Proconnesian & Porphyry Byzantine Parapet Screens overlooking the central Nave!
        par_y = sy_sign * 835.0
        for px in (-820.0, -340.0, 140.0, 620.0, 960.0):
            put_mesh(SM["parapet"], px, par_y, GAL_Z, yaw=0.0, folder="ImperialGallery", solid=False)
        box(-1060.0, 1140.0, par_y - 12.0, par_y + 12.0, GAL_Z, GAL_Z + 44.0, "marble", "ImperialGallery", solid=True)

        # Smooth 20-step Imperial Proconnesian marble staircase (21 cm rise x 31 cm wide treads = 34.1 deg!)
        # Flat clear vestibule X = -1820..-1680 along Y = +-1120..+-1300; climbs East to X = -1060 (exact deck edge!)
        steps = 20
        step_h = GAL_Z / float(steps)
        st_y0 = 1120.0 if sy_sign > 0 else -1300.0
        st_y1 = 1300.0 if sy_sign > 0 else -1120.0
        for s in range(steps):
            sx0 = -1680.0 + s * 31.0
            sx1 = sx0 + 36.0
            box(sx0, sx1, st_y0, st_y1, max(0.0, s * step_h - 18.0), (s + 1) * step_h, "marble", "ImperialGallery", solid=True)

        for lx in (-720.0, 0.0, 720.0):
            candle_light(lx, sy_sign * 1080.0, GAL_Z + 220.0, intensity=14.5, radius=1080.0, folder="Lights")


def build_chandeliers_furniture_and_hours():
    """Suspended Byzantine Polycandelon Ring Chandeliers (1900K), Imperial Pulpits, Day/Night Swaps & Breach Gate!"""
    # 1. EIGHT ICONIC LOW-HANGING BYZANTINE POLYCANDELON RING CHANDELIERS (Z = 355 cm — epic human-scale golden light!)
    for cx, cy in (
        (-520.0, -440.0), (520.0, -440.0), (520.0, 440.0), (-520.0, 440.0),
        (0.0, -560.0), (0.0, 560.0),
        (-1240.0, 0.0), (1240.0, 0.0),
    ):
        put_mesh(SM["poly"], cx, cy, 355.0, yaw=0.0, folder="Chandeliers", solid=False)
        candle_light(cx, cy, 385.0, intensity=17.5, radius=1420.0, folder="Lights")

    # Flanking bronze standing oil lamps welcoming players outside the Imperial West Portal!
    for ly in (-460.0, 460.0):
        put_mesh(SM["lamp"], -2240.0, ly, 0.0, yaw=0.0, folder="Lamps", solid=True)
        candle_light(-2240.0, ly, 275.0, intensity=16.5, radius=1220.0, folder="Lights")

    # 2. FOUR CARVED IMPERIAL PULPITS / AMBOS giving crisp waist-high tactical cover framing the Omphalion!
    for px, py in (
        (-660.0, -320.0), (-660.0, 320.0),
        ( 660.0, -320.0), ( 660.0, 320.0),
    ):
        put_mesh(SM["pulpit"], px, py, 0.0, yaw=0.0, folder="Cover", solid=True)

    # 3. LIVE DAY PIECES (FBHour:dawn,day): Sunlit Forecourt Imperial Pulpit/Reading Stands (off walk paths!)
    for dx, dy in ((-2540.0, -680.0), (-2540.0, 680.0)):
        put_mesh(SM["pulpit"], dx, dy, 0.0, yaw=0.0, folder="HourDay", solid=True, hours="dawn,day")

    # 4. LIVE NIGHT PIECES (FBHour:dusk,night): Breachable East Sanctuary Curfew Barricade (gate_hs_mid_breach)
    for by_p in (-165.0, 165.0):
        box(735.0, 785.0, by_p - 26.0, by_p + 26.0, 0.0, 128.0, "marble", "Mid", solid=True)
        box(731.0, 789.0, by_p - 30.0, by_p + 30.0, 124.0, 142.0, "bronze", "Mid", solid=False)
    runtime_gate("gate_hs_mid_breach", "hagia_sophia", "hagia_sophia", 0, False, "barricade",
                 760.0, 0.0, 0.0, 90.0, 280.0, 220.0, shut=False, breachable=True, folder="HourNight")
    for py in (-420.0, 420.0):
        put_mesh(SM["lamp"], -2640.0, py, 0.0, yaw=0.0, folder="HourNight", solid=True, hours="dusk,night")
        candle_light(-2640.0, py, 275.0, intensity=16.0, radius=1180.0, folder="HourNight", hours="dusk,night")


def build_tier2_constantinople_dressing():
    """TIER-2 PHOTOREAL LAYER: Constantinople courtyard cypresses, arched Mediterranean ivy & Pergamon marble urns!"""
    # 1. Monumental Proconnesian & Porphyry Byzantine Ablution Urns (real Hagia Sophia landmarks!)
    #    Flanking the Imperial West Portal & the 4 colossal Nave Buttress Piers (strictly off spawns & walk paths!)
    urn_placements = [
        (-2140.0,  -660.0, 0.0,   0.0, (1.05, 1.05, 1.05)),
        (-2140.0,   660.0, 0.0, 180.0, (1.05, 1.05, 1.05)),
        (-1100.0,  -690.0, 0.0,  35.0, (1.00, 1.00, 1.00)),
        (-1100.0,   690.0, 0.0, -35.0, (1.00, 1.00, 1.00)),
        ( 1100.0,  -690.0, 0.0, 145.0, (1.00, 1.00, 1.00)),
        ( 1100.0,   690.0, 0.0, -145.0, (1.00, 1.00, 1.00)),
    ]
    for ux, uy, uz, uyaw, usc in urn_placements:
        put_mesh(SM["urn"], ux, uy, uz, yaw=uyaw, folder="Tier2Dressing", scale=usc, solid=False)

    # 2. Tall Columnar Constantinople Courtyard Cypresses framing the Forecourt & Imperial Facade against the sky!
    cypress_placements = [
        (-2220.0, -1080.0, 0.0,  15.0, (1.12, 1.12, 1.20)),
        (-2220.0,  1080.0, 0.0, 130.0, (1.14, 1.14, 1.22)),
        (-2860.0, -1240.0, 0.0,  65.0, (1.18, 1.18, 1.24)),
        (-2860.0,  1240.0, 0.0, 210.0, (1.15, 1.15, 1.20)),
        # Tall garden cypresses rising behind the outer North & South Forecourt walls!
        (-1960.0, -1680.0, 0.0,  40.0, (1.38, 1.38, 1.48)),
        (-1960.0,  1680.0, 0.0, 195.0, (1.38, 1.38, 1.48)),
        (-2660.0, -1720.0, 0.0, 110.0, (1.30, 1.30, 1.38)),
        (-2660.0,  1720.0, 0.0, 275.0, (1.32, 1.32, 1.40)),
    ]
    for cx, cy, cz, cyaw, csc in cypress_placements:
        put_mesh(SM["cypress"], cx, cy, cz, yaw=cyaw, folder="Tier2Foliage", scale=csc, solid=False)

    # 3. Arched Trailing Mediterranean Vines draping cleanly OUTWARD from Forecourt Brick Walls & West Facade Shoulders!
    ivy_placements = [
        (-2920.0, -1385.0, 460.0, 180.0, (1.15, 1.0, 1.10)),
        (-2480.0, -1385.0, 465.0, 180.0, (1.10, 1.0, 1.12)),
        (-2920.0,  1385.0, 460.0,   0.0, (1.15, 1.0, 1.10)),
        (-2480.0,  1385.0, 465.0,   0.0, (1.12, 1.0, 1.08)),
        # Draped cleanly in front of West Facade shoulder walls (X=-2005, yaw=-90 bends OUTWARD toward West Forecourt!)
        (-2005.0,  -980.0, 540.0, -90.0, (1.18, 1.0, 1.15)),
        (-2005.0,   980.0, 540.0, -90.0, (1.18, 1.0, 1.15)),
    ]
    for ix, iy, iz, iyaw, isc in ivy_placements:
        put_mesh(SM["ivy"], ix, iy, iz, yaw=iyaw, folder="Tier2Foliage", scale=isc, solid=False)

    log("placed Tier-2 Constantinople layer (%d marble urns, %d cypresses, %d ivy drapes)" % (
        len(urn_placements), len(cypress_placements), len(ivy_placements)))


def build_cafe_sky_and_horizon():
    """SW Cloister Cafe Deja Vu Door + 4 Spawns + True-Earth Sky Clock (Istanbul) + Constantinople Horizon Ring!"""
    # 1. Quiet SW Forecourt Cloister Cafe Deja Vu Door (FBCafeDejaVu)
    box(-2650.0, -2510.0, -1405.0, -1365.0, 0.0, 275.0, "porphyry", "CafeDejaVu", solid=True, tags=[u.Name("FBCafeDejaVu")])
    box(-2665.0, -2495.0, -1410.0, -1358.0, 275.0, 310.0, "bronze", "CafeDejaVu", solid=False)
    candle_light(-2580.0, -1300.0, 290.0, intensity=15.0, radius=840.0, folder="CafeDejaVu")
    log("placed Cafe Deja Vu door at SW Forecourt (-2580, -1385)")

    # 2. Four clear PlayerStarts (2 on West Imperial Forecourt, 2 in East Sanctuary Nave)
    spawn(u.PlayerStart, -2820.0, -240.0, 110.0, "Starts", yaw=5.0)
    spawn(u.PlayerStart, -2820.0,  240.0, 110.0, "Starts", yaw=-5.0)
    spawn(u.PlayerStart,  1540.0, -260.0, 110.0, "Starts", yaw=172.0)
    spawn(u.PlayerStart,  1540.0,  260.0, 110.0, "Starts", yaw=-172.0)

    # 3. Single Solved True-Earth Sky-Clock Rig (sky-lighting.v1.json) at Istanbul (41.0086 N, 28.9802 E)
    s = spawn(u.DirectionalLight, 0, 0, 3200, "Lights", yaw=-38.0, pitch=-49.0)
    lc = s.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_intensity(8.6)
    lc.set_light_color(u.LinearColor(1.0, 0.94, 0.85))
    setp(lc, "atmosphere_sun_light", True)
    setp(lc, "volumetric_scattering_intensity", 1.45)
    setp(lc, "enable_light_shaft_occlusion", True)
    setp(lc, "enable_light_shaft_bloom", True)

    # Tier-2 Volumetric Golden Clerestory God-Ray Shafts pouring down from the 24-window Dome ring onto the Omphalion!
    for gx, gy, gz, gyaw, gpitch in (
        (-520.0, -520.0, 1280.0,  45.0, -52.0),
        ( 420.0, -560.0, 1280.0, 125.0, -52.0),
        (   0.0, -680.0, 1320.0,  90.0, -56.0),
    ):
        try:
            god = spawn(u.SpotLight, gx, gy, gz, "Lights", yaw=gyaw, pitch=gpitch,
                        tags=[u.Name("FBNoCol"), u.Name("FBHour:dawn,day,dusk")])
            glc = god.spot_light_component
            glc.set_mobility(u.ComponentMobility.MOVABLE)
            glc.set_intensity(42.0)
            glc.set_light_color(u.LinearColor(1.0, 0.88, 0.66))
            setp(glc, "attenuation_radius", 2400.0)
            setp(glc, "inner_cone_angle", 12.0)
            setp(glc, "outer_cone_angle", 26.0)
            setp(glc, "volumetric_scattering_intensity", 3.4)
            setp(glc, "cast_shadows", False)
        except Exception as ex:
            log("WARN DomeGodRay SpotLight: " + str(ex)[:100])

    sky = spawn(u.SkyAtmosphere, 0, 0, 0, "Lights").get_component_by_class(u.SkyAtmosphereComponent)
    setp(sky, "sky_luminance_factor", u.LinearColor(1.0, 1.0, 1.0))

    sl = spawn(u.SkyLight, 0, 0, 2400, "Lights").light_component
    sl.set_mobility(u.ComponentMobility.MOVABLE)
    setp(sl, "real_time_capture", True)
    sl.set_intensity(1.85)

    fog = spawn(u.ExponentialHeightFog, 0, 0, 120, "Lights").component
    setp(fog, "fog_density", 0.0042)
    setp(fog, "fog_height_falloff", 0.08)
    setp(fog, "fog_inscattering_luminance", u.LinearColor(0.32, 0.29, 0.24))
    setp(fog, "enable_volumetric_fog", True)
    setp(fog, "volumetric_fog_scattering_distribution", 0.58)
    setp(fog, "volumetric_fog_extinction_scale", 1.25)

    pp = spawn(u.PostProcessVolume, 0, 0, 0, "Lights")
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for k, v in (
        ("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL),
        ("auto_exposure_apply_physical_camera_exposure", False),
        ("auto_exposure_bias", 0.46),
        ("bloom_intensity", 0.42),
        ("vignette_intensity", 0.24),
        ("color_saturation", u.Vector4(1.08, 1.08, 1.08, 1.0)),
        ("color_contrast", u.Vector4(1.04, 1.04, 1.04, 1.0)),
        ("color_gain", u.Vector4(1.03, 1.00, 0.94, 1.0)),
        ("local_exposure_shadow_contrast_scale", 0.55),
        ("local_exposure_highlight_contrast_scale", 0.86),
    ):
        setp(st, "override_" + k, True)
        setp(st, k, v)
    pp.set_editor_property("settings", st)

    # Grand Pendentive Basilica Acoustic Reverb
    try:
        av = spawn(u.AudioVolume, 0.0, 0.0, 900.0, "Audio")
        av.set_actor_scale3d(u.Vector(42.0, 32.0, 24.0))
        rs = u.ReverbSettings()
        setp(rs, "apply_reverb", True)
        setp(rs, "volume", 0.62)
        setp(rs, "fade_time", 1.25)
        setp(av, "settings", rs)
    except Exception as ex:
        log("WARN AudioVolume: " + str(ex)[:100])

    sky_cls = u.load_class(None, "/Script/Firebird.FBRealmSkyActor")
    if sky_cls:
        ra = spawn(sky_cls, 0, 0, 0, "Lights")
        setp(ra, "dome_id", u.Name("realm"))
        setp(ra, "obs_lat", 41.0086)
        setp(ra, "obs_lon", 28.9802)
        setp(ra, "unix_time", 1790081478.0)
        log("placed live FBRealmSkyActor at Hagia Sophia Istanbul (41.0086 N, 28.9802 E)")

    world_cls = u.load_class(None, "/Script/Firebird.FBAshgateWorld")
    if world_cls:
        aw = spawn(world_cls, 0, 0, 0, "Gates")
        setp(aw, "active_hour", u.Name("day"))
        log("placed live FBAshgateWorld for 4-hour sky clock (H key)")

    # 4. TIER-1 AAA DISTANT 1888 CONSTANTINOPLE / GOLDEN HORN SKYLINE, HILLS & CYPRESS HORIZON RING!
    horizon.spawn_old_world_horizon(
        tag_name="HS",
        center_xy=(-280.0, 0.0),
        inner_radius_cm=3900.0,
        stone_mat=M["brick"],
        roof_mat=M["lead"],
        city_seed=537,
        folder="WorldHorizon",
    )


try:
    load_kit()
    if E.does_asset_exist(MAP_PATH):
        levels.load_level(MAP_PATH)
        for a in actors.get_all_level_actors():
            if TAG in a.get_editor_property("tags"):
                actors.destroy_actor(a)
    elif not levels.new_level(MAP_PATH):
        raise RuntimeError("new_level failed: " + MAP_PATH)

    build_floors_and_omphalion()
    build_basilica_structure()
    build_imperial_galleries_and_stairs()
    build_chandeliers_furniture_and_hours()
    build_tier2_constantinople_dressing()
    build_cafe_sky_and_horizon()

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
    u.log_error("FB_HS " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
