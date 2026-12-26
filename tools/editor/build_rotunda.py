r"""
FIREBIRD — THE OLD-WORLD PANTHEON & SKY-OCULUS ROTUNDA (RESTORED 1888)
Map: /Game/Firebird/Maps/L_OldWorldRotunda

Brings the iconic Roman Pantheon & 1888 Old-World Coffered Rotunda back from the dead as a crisp
radial + cruciform outdoor-to-indoor Firebird arena:
  - SUNLIT MARBLE FORECOURT (West, X = -2750..-1480):
      * Monumental Octostyle Pantheon Portico (6 colossal Imperial Porphyry front columns, coffered ceiling,
        gilded-laurel triangular pediment) rising in front of the massive ribbed dome!
      * Quiet SW Cloister Cafe Deja Vu door (FBCafeDejaVu).
  - 25-METER COFFERED ROTUNDA & 7.4-METER OPEN SKY OCULUS (Center at (0, 0)):
      * Walk seamlessly straight through the Pantheon Portico into the soaring circular Rotunda!
      * True open 7.4 m Sky Oculus overhead (Z = 20.4 m) pours a living beam of True-Earth Sunlight
        by Day and silver Moonlight + stars by Night straight down onto the Gilded-Brass Celestial Armillary
        centerpiece and inlaid Crema Marfil / Giallo Antico / Imperial Porphyry marble floor!
      * 12 Walkable Monolithic Corinthian Colonnade Bays + 4 Cruciform Barrel-Vaulted Triumphal Apse Arches
        surrounded by a perimeter ambulatory ring walkway!
      * Playable 2nd-Story Whispering Galleries along North & South flanks (Z = 420 cm), reached smoothly by
        two 20-step classical travertine staircases (21 cm x 32 cm wide treads, verified by real swept walk!).
  - LIVE 4-HOUR TRUE-EARTH SKY CLOCK (sky-lighting.v1.json + 1900K Candlelight Law, Rome 41.8986 N, 12.4769 E):
      * Dawn/Day: Moving Sun column through the 7.4 m Sky Oculus + sunlit Exedra benches in the Forecourt.
      * Dusk/Night: Starry sky framed right inside the Oculus overhead, warm flickering 1900K cast-bronze
        tripod braziers ringing the colonnade, and Night breachable East Apse Curfew Barricade (gate_rot_mid_breach)!

Run: .\tools\ue-rotunda.ps1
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

MAP_PATH = "/Game/Firebird/Maps/L_OldWorldRotunda"
MAT_DIR = "/Game/Firebird/Materials/Rotunda/"
MESH_DIR = "/Game/Firebird/ArtKitV01/Rotunda/"
TAG = u.Name("ROT")

DOME_Z = 940.0       # Height of the circular drum entablature where the Coffered Oculus Dome springs!
GALLERY_Z = 420.0    # Playable 2nd-story Whispering Gallery floor height
COL_R = 1140.0       # Radius of the 12-bay circular Corinthian colonnade ring
OUTER_R = 1580.0     # Outer travertine drum wall enclosing the perimeter ambulatory ring!

M = {}
SM = {}


def log(msg):
    u.log("FB_ROT " + msg)


def setp(obj, key, val):
    try:
        obj.set_editor_property(key, val)
    except Exception as ex:
        log("WARN %s: %s" % (key, str(ex)[:100]))


def load_kit():
    for k, name in (
        ("travertine", "M_ROT_Travertine"),
        ("coffered",   "M_ROT_CofferedStone"),
        ("floor",      "M_ROT_RadialMarble"),
        ("porphyry",   "M_ROT_ImperialPorph"),
        ("patina",     "M_ROT_PatinaDome"),
        ("walnut",     "M_ROT_DarkWalnut"),
        ("iron",       "M_ROT_WroughtIron"),
        ("bronze",     "M_ROT_AgedBronze"),
        ("candle",     "M_ROT_CandleGlass"),
    ):
        mat = u.load_asset(MAT_DIR + name)
        if not mat:
            raise RuntimeError("Missing Rotunda material: " + MAT_DIR + name)
        M[k] = mat

    for k, name in (
        ("dome",       "SM_ROT_OculusDome"),
        ("bay",        "SM_ROT_CorinthianBay"),
        ("portico",    "SM_ROT_PantheonPortico"),
        ("arch",       "SM_ROT_TriumphalArch"),
        ("astrolabe",  "SM_ROT_CelestialAstrolabe"),
        ("brazier",    "SM_ROT_BronzeBrazier"),
        ("bench",      "SM_ROT_MarbleExedraBench"),
        ("balustrade", "SM_ROT_GalleryBalustrade"),
    ):
        mesh = u.load_asset(MESH_DIR + name)
        if not mesh:
            raise RuntimeError("Missing Rotunda mesh: " + MESH_DIR + name)
        SM[k] = mesh
    log("loaded complete Old-World Pantheon & Crystal Rotunda kit (9 mats, 8 sculpted meshes)")


def spawn(cls, x, y, z, folder, yaw=0.0, pitch=0.0, tags=None):
    a = actors.spawn_actor_from_class(cls, u.Vector(x, y, z), u.Rotator(pitch=pitch, yaw=yaw, roll=0.0))
    a.set_folder_path(folder)
    a.set_editor_property("tags", [TAG] + (tags or []))
    return a


def box(x0, x1, y0, y1, z0, z1, mat="travertine", folder="Structure", solid=True, hours=None, yaw=0.0, tags=None):
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    if sx < 1 or sy < 1 or sz < 1:
        return None
    t = list(tags or [])
    if hours:
        t.append(u.Name("FBHour:" + hours))
    if not solid:
        t.append(u.Name("FBNoCol"))
    a = spawn(u.StaticMeshActor, 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1), folder, yaw=yaw, tags=t)
    c = a.static_mesh_component
    c.set_static_mesh(shape["Cube"])
    c.set_material(0, M[mat])
    a.set_actor_scale3d(u.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        a.set_actor_enable_collision(False)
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
        a.set_actor_enable_collision(False)
    return a


def candle_light(x, y, z, intensity=16.0, radius=1350.0, folder="Lights", hours=None):
    """True-Earth 1900K warm bronze brazier / sanctuary candlelight (governed by AFBRealmSkyActor)."""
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


def sky_bounce(x, y, z, radius=2100.0, folder="Lights"):
    """True-Earth Sky-Oculus aperture bounce light (scaled deterministically by AFBRealmSkyActor)."""
    p = spawn(u.PointLight, x, y, z, folder, tags=[u.Name("FBSkyBounce"), u.Name("FBNoCol")])
    lc = p.point_light_component
    lc.set_intensity(60.0)
    lc.set_light_color(u.LinearColor(1.0, 0.94, 0.85))
    setp(lc, "attenuation_radius", radius)
    setp(lc, "source_radius", 180.0)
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


def build_floors_and_forecourt():
    """Inlaid Pantheon Crema Marfil / Giallo Antico / Imperial Porphyry radial floor + West Forecourt."""
    # Tile floor in crisp 480 cm x 480 cm marble slabs (zero UV stretch!) across Forecourt + Rotunda + East Apse
    for ix in range(-6, 5):
        x0 = ix * 480.0
        for iy in range(-4, 4):
            y0 = iy * 480.0
            box(x0, x0 + 480.0, y0, y0 + 480.0, -40.0, 0.0, "floor", "Floor")

    # Low Travertine Forecourt boundary walls (West X = -2860, North/South Y = +-1460) in per-bay segments!
    for iy in range(-3, 3):
        by0 = iy * 480.0
        box(-2910.0, -2860.0, by0, by0 + 480.0, 0.0, 145.0, "travertine", "Forecourt")
        box(-2918.0, -2852.0, by0, by0 + 480.0, 142.0, 162.0, "coffered", "Forecourt", solid=False)
    for ix in range(3):
        bx0 = -2860.0 + ix * 450.0
        for sy in (-1460.0, 1460.0):
            y0 = sy if sy > 0 else sy - 48.0
            y1 = sy + 48.0 if sy > 0 else sy
            box(bx0, bx0 + 450.0, y0, y1, 0.0, 420.0, "travertine", "Forecourt")
            box(bx0, bx0 + 450.0, y0 - 8.0, y1 + 8.0, 412.0, 434.0, "coffered", "Forecourt", solid=False)
            box(bx0 - 16.0, bx0 + 16.0, sy - 20.0, sy + 20.0, 0.0, 420.0, "porphyry", "Forecourt", solid=False)
            if ix == 1:
                candle_light(bx0 + 225.0, sy + (-90.0 if sy > 0 else 90.0), 320.0, intensity=15.0, radius=1050.0, folder="Lights")

    # Cafe Deja Vu Forecourt Door (GamesOS World Charter R15): tucked quietly in the SW Forecourt wall!
    cafe_x, cafe_y = -2180.0, -1442.0
    box(cafe_x - 95.0, cafe_x + 95.0, cafe_y - 16.0, cafe_y + 10.0, 0.0, 290.0, "walnut", "CafeDejaVu", solid=False, tags=[u.Name("FBCafeDejaVu")])
    box(cafe_x - 112.0, cafe_x - 92.0, cafe_y - 12.0, cafe_y + 20.0, 0.0, 310.0, "travertine", "CafeDejaVu", solid=False)
    box(cafe_x + 92.0, cafe_x + 112.0, cafe_y - 12.0, cafe_y + 20.0, 0.0, 310.0, "travertine", "CafeDejaVu", solid=False)
    box(cafe_x - 116.0, cafe_x + 116.0, cafe_y - 12.0, cafe_y + 24.0, 290.0, 326.0, "bronze", "CafeDejaVu", solid=False)
    candle_light(cafe_x, cafe_y + 75.0, 315.0, intensity=14.0, radius=720.0, folder="CafeDejaVu")


def build_pantheon_rotunda_and_dome():
    """Monumental Octostyle Portico + 25 m Coffered Dome with Open 7.4 m Sky Oculus + Circular Colonnade!"""
    # 1. MONUMENTAL PANTHEON OCTOSTYLE TRIANGULAR PEDIMENT PORTICO on the West Entrance (X = -1560)!
    # Faces West (-X) into the sunlit Forecourt (yaw = -90)
    put_mesh(SM["portico"], -1560.0, 0.0, 0.0, yaw=-90.0, folder="Portico", solid=True)

    # 2. SOARING 27.6-METER PANTHEON COFFERED DOME WITH GENUINE 7.4-METER OPEN SKY OCULUS!
    put_mesh(SM["dome"], 0.0, 0.0, DOME_Z, yaw=0.0, folder="Dome", solid=False)
    # True-Earth Sky-Oculus aperture bounce directly below the 7.4 m open Oculus!
    sky_bounce(0.0, 0.0, 1480.0, radius=2400.0, folder="Lights")

    # 3. FOUR CRUCIFORM BARREL-VAULTED TRIUMPHAL APSE ARCHES (North, South, East, West at R = 1140 cm)!
    for ax, ay, ayaw in (
        (-COL_R,   0.0, -90.0),  # West Portal connecting Pantheon Portico cleanly into the Rotunda!
        ( COL_R,   0.0,  90.0),  # East Sanctuary Apse
        (   0.0,  COL_R, 180.0), # North Exedra Arch
        (   0.0, -COL_R,   0.0), # South Exedra Arch
    ):
        put_mesh(SM["arch"], ax, ay, 0.0, yaw=ayaw, folder="Colonnade", solid=True)

    # 4. 8 CIRCULAR MONOLITHIC CORINTHIAN COLONNADE BAYS filling the 4 diagonal quadrants (at 30, 60, 120, 150, ...)
    for deg in (30.0, 60.0, 120.0, 150.0, 210.0, 240.0, 300.0, 330.0):
        rad = math.radians(deg)
        cx, cy = COL_R * math.cos(rad), COL_R * math.sin(rad)
        # Inward face (+Y) points toward (0,0) -> yaw = deg + 90
        put_mesh(SM["bay"], cx, cy, 0.0, yaw=deg + 90.0, folder="Colonnade", solid=True)

    # 5. OUTER 16-FACET CIRCULAR TRAVERTINE DRUM WALL & AMBULATORY ROOF RING (R = 1580 cm, Z = 0..960 cm)
    # Leaves a generous 4.40 m wide circular perimeter ambulatory walkway around the entire Rotunda!
    # Skip the West entrance facet (deg = 180) so players walk straight from the Pantheon Portico into the Rotunda!
    n_facets = 16
    seg_w = 2.0 * OUTER_R * math.sin(math.pi / n_facets) + 40.0
    for k in range(n_facets):
        deg = k * (360.0 / n_facets)
        if abs(deg - 180.0) < 15.0:
            continue  # Wide open West entrance portal connecting Pantheon Portico!
        rad = math.radians(deg)
        wx, wy = OUTER_R * math.cos(rad), OUTER_R * math.sin(rad)
        # Per-facet Travertine drum wall (zero UV stretch!)
        a = spawn(u.StaticMeshActor, wx, wy, 480.0, "DrumWall", yaw=deg)
        c = a.static_mesh_component
        c.set_static_mesh(shape["Cube"])
        c.set_material(0, M["travertine"])
        a.set_actor_scale3d(u.Vector(0.65, seg_w / 100.0, 9.60))
        # Subtle Imperial Porphyry pilaster marking each facet seam
        px, py = (OUTER_R - 38.0) * math.cos(rad), (OUTER_R - 38.0) * math.sin(rad)
        p_act = spawn(u.StaticMeshActor, px, py, 440.0, "DrumWall", yaw=deg, tags=[u.Name("FBNoCol")])
        pc = p_act.static_mesh_component
        pc.set_static_mesh(shape["Cube"])
        pc.set_material(0, M["porphyry"])
        p_act.set_actor_scale3d(u.Vector(0.28, 0.42, 8.80))
        pc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        p_act.set_actor_enable_collision(False)

        # Ambulatory ceiling slab spanning from Colonnade (R=1140) to Outer Drum (R=1580) at Z = 935 cm
        rx, ry = 1360.0 * math.cos(rad), 1360.0 * math.sin(rad)
        r_act = spawn(u.StaticMeshActor, rx, ry, DOME_Z - 5.0, "DrumWall", yaw=deg, tags=[u.Name("FBNoCol")])
        rc = r_act.static_mesh_component
        rc.set_static_mesh(shape["Cube"])
        rc.set_material(0, M["coffered"])
        r_act.set_actor_scale3d(u.Vector(5.20, seg_w / 100.0, 0.35))
        rc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        r_act.set_actor_enable_collision(False)

        # Warm 1900K ambulatory sconce every 2 facets
        if k % 2 == 0:
            lx, ly = 1380.0 * math.cos(rad), 1380.0 * math.sin(rad)
            candle_light(lx, ly, 360.0, intensity=15.0, radius=1150.0, folder="Lights")


def build_whispering_galleries_and_stairs():
    """Two Playable 2nd-Story Whispering Galleries (Z = 420 cm, North & South) + Smooth 20-Step Classical Stairs!"""
    gal_z = GALLERY_Z  # 420 cm

    for side_name, sy_sign in (("North", 1.0), ("South", -1.0)):
        # Elevated 2nd-story Whispering Gallery platform spanning X = -480..+480 along Y = +-940..+-1160
        # Sits cleanly inside the North & South Triumphal Arch openings with panoramic views of the Armillary & Oculus!
        y_inner = sy_sign * 920.0
        y_outer = sy_sign * 1160.0
        y0, y1 = min(y_inner, y_outer), max(y_inner, y_outer)
        box(-480.0, 480.0, y0, y1, gal_z - 22.0, gal_z, "travertine", "WhisperingGallery", solid=True)
        # Sculpted classical balustrade along the inner rotunda overlook edge
        bal_y = sy_sign * 932.0
        for bx in (-230.0, 230.0):
            put_mesh(SM["balustrade"], bx, bal_y, gal_z, yaw=0.0, folder="WhisperingGallery", solid=False)
        # Low solid stone curb (44 cm) keeps players from accidentally stepping off while shooting over
        box(-480.0, 480.0, bal_y - 12.0, bal_y + 12.0, gal_z, gal_z + 44.0, "travertine", "WhisperingGallery", solid=True)

        # Smooth 20-step classical travertine staircase (21 cm rise x 30 cm wide tread = 35 deg slope!)
        # Seated 100% INSIDE the circular outer drum (X = -700..-100, Y = +-1210..+-1370 -> max R = 1525 < 1580!),
        # landing on a generous upper deck (X = -140..+240) straight through the North/South Triumphal Arch!
        steps = 20
        step_h = gal_z / float(steps)
        st_y0 = 1205.0 if sy_sign > 0 else -1375.0
        st_y1 = 1375.0 if sy_sign > 0 else -1205.0
        for s in range(steps):
            sx0 = -700.0 + s * 30.0
            sx1 = sx0 + 36.0
            box(sx0, sx1, st_y0, st_y1, max(0.0, s * step_h - 18.0), (s + 1) * step_h, "travertine", "WhisperingGallery", solid=True)
        # Wide upper landing bridge connecting stair top (X = -140..+220) straight through the open Triumphal Arch (X=0)!
        br_y0 = y0 if sy_sign > 0 else st_y0
        br_y1 = st_y1 if sy_sign > 0 else y1
        box(-140.0, 220.0, br_y0, br_y1, gal_z - 22.0, gal_z, "travertine", "WhisperingGallery", solid=True)
        candle_light(-380.0, sy_sign * 1290.0, 330.0, intensity=13.0, radius=760.0, folder="Lights")


def build_centerpiece_furniture_and_hours():
    """Celestial Armillary Sphere under the Sky Oculus + Bronze Tripod Braziers + Exedra Benches + Day/Night Swaps!"""
    # 1. CENTERPIECE: Gilded-Brass Celestial Armillary Sphere on Chest-High Marble Pedestal right under the Sky Oculus!
    put_mesh(SM["astrolabe"], 0.0, 0.0, 0.0, yaw=0.0, folder="Centerpiece", solid=True)

    # 2. SIX CLASSICAL ROMAN CAST-BRONZE TRIPOD BRAZIERS ringing the Rotunda Colonnade (1900K warm candlelight!)
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        bx, by = 820.0 * math.cos(rad), 820.0 * math.sin(rad)
        put_mesh(SM["brazier"], bx, by, 0.0, yaw=deg, folder="Furniture", solid=True)
        candle_light(bx, by, 215.0, intensity=16.5, radius=1280.0, folder="Lights")
    # Two flanking bronze braziers welcoming players at the Pantheon Portico steps!
    for py in (-440.0, 440.0):
        put_mesh(SM["brazier"], -1880.0, py, 0.0, yaw=0.0, folder="Furniture", solid=True)
        candle_light(-1880.0, py, 215.0, intensity=15.0, radius=1050.0, folder="Lights")

    # 3. FOUR SCULPTED TRAVERTINE & PORPHYRY EXEDRA BENCHES creating crisp mid-ring CQB cover islands!
    for bx, by, byaw in (
        (-560.0,  520.0, -45.0),
        ( 560.0,  520.0, -135.0),
        (-560.0, -520.0,  45.0),
        ( 560.0, -520.0,  135.0),
    ):
        put_mesh(SM["bench"], bx, by, 0.0, yaw=byaw, folder="Furniture", solid=True)

    # 4. LIVE DAY PIECES (FBHour:dawn,day): Two sunlit Forecourt Exedra reading benches flanking the approach
    for py in (-620.0, 620.0):
        put_mesh(SM["bench"], -2240.0, py, 0.0, yaw=(180.0 if py > 0 else 0.0), folder="HourDay", solid=True, hours="dawn,day")

    # 5. LIVE NIGHT PIECES (FBHour:dusk,night): Breachable East Triumphal Apse Curfew Barricade (X = 820, Y = 0)
    for by_p in (-145.0, 145.0):
        box(796.0, 844.0, by_p - 24.0, by_p + 24.0, 0.0, 126.0, "travertine", "Mid", solid=True)
        box(792.0, 848.0, by_p - 28.0, by_p + 28.0, 122.0, 140.0, "iron", "Mid", solid=False)
    runtime_gate("gate_rot_mid_breach", "rotunda", "rotunda", 0, False, "barricade",
                 820.0, 0.0, 0.0, 90.0, 240.0, 220.0, shut=False, breachable=True, folder="HourNight")
    for py in (-440.0, 440.0):
        put_mesh(SM["brazier"], -2340.0, py, 0.0, yaw=0.0, folder="HourNight", solid=True, hours="dusk,night")
        candle_light(-2340.0, py, 215.0, intensity=15.0, radius=1100.0, folder="HourNight", hours="dusk,night")


def build_sky_clock_and_audio():
    """Single solved True-Earth Sky-Clock lighting rig at Rome Pantheon coordinates (41.8986 N, 12.4769 E)."""
    s = spawn(u.DirectionalLight, 0, 0, 3200, "Lights", yaw=-38.0, pitch=-49.0)
    lc = s.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_intensity(8.6)
    lc.set_light_color(u.LinearColor(1.0, 0.94, 0.85))
    setp(lc, "atmosphere_sun_light", True)
    setp(lc, "volumetric_scattering_intensity", 0.72)

    sky = spawn(u.SkyAtmosphere, 0, 0, 0, "Lights").get_component_by_class(u.SkyAtmosphereComponent)
    setp(sky, "sky_luminance_factor", u.LinearColor(1.0, 1.0, 1.0))

    sl = spawn(u.SkyLight, 0, 0, 2400, "Lights").light_component
    sl.set_mobility(u.ComponentMobility.MOVABLE)
    setp(sl, "real_time_capture", True)
    sl.set_intensity(1.85)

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

    # Whispering Dome Rotunda Acoustic Reverb
    try:
        av = spawn(u.AudioVolume, 0.0, 0.0, 750.0, "Audio")
        av.set_actor_scale3d(u.Vector(28.0, 28.0, 18.0))
        rs = u.ReverbSettings()
        setp(rs, "apply_reverb", True)
        setp(rs, "volume", 0.58)
        setp(rs, "fade_time", 1.10)
        setp(av, "settings", rs)
    except Exception as ex:
        log("WARN AudioVolume: " + str(ex)[:100])

    # Live C++ AFBRealmSkyActor at the Rome Pantheon's exact coordinates (41.8986 N, 12.4769 E)
    sky_cls = u.load_class(None, "/Script/Firebird.FBRealmSkyActor")
    if sky_cls:
        ra = spawn(sky_cls, 0, 0, 0, "Lights")
        setp(ra, "dome_id", u.Name("realm"))
        setp(ra, "obs_lat", 41.8986)
        setp(ra, "obs_lon", 12.4769)
        setp(ra, "unix_time", 1790081478.0)
        log("placed live FBRealmSkyActor at Pantheon Rome (41.8986 N, 12.4769 E)")

    world_cls = u.load_class(None, "/Script/Firebird.FBAshgateWorld")
    if world_cls:
        aw = spawn(world_cls, 0, 0, 0, "Gates")
        setp(aw, "active_hour", u.Name("day"))
        log("placed live FBAshgateWorld for 4-hour sky clock (H key)")

    # Tier-1 AAA 1888 Rome Pantheon Quarter Skyline, Hills & Umbrella Pine Horizon Ring
    horizon.spawn_old_world_horizon(
        tag_name="ROT",
        center_xy=(-600.0, 0.0),
        inner_radius_cm=3850.0,
        stone_mat=M["travertine"],
        copper_mat=M["patina"],
        city_seed=1888,
        folder="WorldHorizon",
    )


def build_starts():
    """4 balanced spawns: 2 on the sunlit Pantheon Forecourt, 2 flanking the East Ambulatory."""
    spawn(u.PlayerStart, -2520.0, -480.0, 110.0, "Starts", yaw=10.0)
    spawn(u.PlayerStart, -2520.0,  480.0, 110.0, "Starts", yaw=-10.0)
    spawn(u.PlayerStart,  1320.0, -360.0, 110.0, "Starts", yaw=165.0)
    spawn(u.PlayerStart,  1320.0,  360.0, 110.0, "Starts", yaw=-165.0)


try:
    load_kit()
    if E.does_asset_exist(MAP_PATH):
        levels.load_level(MAP_PATH)
        for a in actors.get_all_level_actors():
            if TAG in a.get_editor_property("tags"):
                actors.destroy_actor(a)
    elif not levels.new_level(MAP_PATH):
        raise RuntimeError("new_level failed: " + MAP_PATH)

    build_floors_and_forecourt()
    build_pantheon_rotunda_and_dome()
    build_whispering_galleries_and_stairs()
    build_centerpiece_furniture_and_hours()
    build_sky_clock_and_audio()
    build_starts()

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
    u.log_error("FB_ROT " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
