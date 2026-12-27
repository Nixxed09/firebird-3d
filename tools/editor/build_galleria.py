r"""
FIREBIRD — MILAN GALLERIA VITTORIO EMANUELE II (1877, TIER-2 PHOTOREAL AAA)
Map: /Game/Firebird/Maps/L_MilanGalleria

Resurrects Giuseppe Mengoni's 1877 Milanese glass-and-iron shopping cathedral following the
7-Stage Old-World Resurrection & AAA System (docs/OLD_WORLD_RESURRECTION_AAA_SYSTEM.md):
  - TRUE-EARTH ANCHOR: Milan, Italy (45.4658 N, 9.1900 E), single sky-lighting.v1.json clock + 1900K gas/candlelight.
  - SUNLIT PIAZZA DEL DUOMO FORECOURT (West, X = -3250..-2200):
      * Monumental 14.4 m x 16.8 m Mengoni Triple Triumphal Arch opening directly into the West Arcade!
      * Quiet SW Forecourt Caffe Camparino / Cafe Deja Vu door (FBCafeDejaVu).
  - CRUCIFORM GLASS-VAULTED ARCADE & 22-METER OCTAGONAL DOME CROSSING (Center at (0, 0)):
      * Walk seamlessly straight through the Triumphal Arch down the mosaic-floored nave into the Octagon!
      * 3-story Lombardy limestone & terracotta-ochre Renaissance facade bays tiled cleanly at 4.8 m pitch.
      * Semicircular cast-iron & frosted-glass barrel vaults + soaring 22 m octagonal glass dome & lantern cupola.
      * Playable 2nd-story wrought-iron Promenade Balconies (Z = 420 cm) reached smoothly by two 20-step
        travertine staircases (21 cm rise x 31 cm wide treads = 34.1 deg slope, verified by real swept walk!).
  - TIER-1 AAA UPGRADES:
      * UE 5.8 Nanite enabled on every sculpted architectural FBX mesh.
      * Weathered world-space macro patina PBR shaders (zero CG tiling, SAMPLERTYPE_MASKS).
      * Distant 1888 Milan Old-World Horizon Ring (palazzos, copper domes, cypress boulevards, Alpine hills).

Run: .\tools\ue-galleria.ps1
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

MAP_PATH = "/Game/Firebird/Maps/L_MilanGalleria"
MAT_DIR = "/Game/Firebird/Materials/Galleria/"
MESH_DIR = "/Game/Firebird/ArtKitV01/Galleria/"
TAG = u.Name("GAL")

WALL_Y = 780.0       # Arcade side walls (15.6 m span; inward-facing pilasters clear at +-724 cm!)
VAULT_Z = 1265.0     # Height where iron-and-glass barrel vaults & octagon dome spring cleanly
PROM_Z = 420.0       # Playable 2nd-story wrought-iron Promenade Balcony height

M = {}
SM = {}


def log(msg):
    u.log("FB_GAL " + msg)


def setp(obj, key, val):
    try:
        obj.set_editor_property(key, val)
    except Exception as ex:
        log("WARN %s: %s" % (key, str(ex)[:100]))


def load_kit():
    for k, name in (
        ("stone",   "M_GAL_LombardyStone"),
        ("ochre",   "M_GAL_MilanOchre"),
        ("mosaic",  "M_GAL_MosaicOctagon"),
        ("piazza",  "M_GAL_PiazzaPaving"),
        ("walnut",  "M_GAL_BoutiqueWalnut"),
        ("iron",    "M_GAL_CastIronRibs"),
        ("glass",   "M_GAL_GlassSkylight"),
        ("bronze",  "M_GAL_AgedBronze"),
        ("foliage", "M_GAL_LaurelFoliage"),
        ("candle",  "M_GAL_CandleGlass"),
    ):
        mat = u.load_asset(MAT_DIR + name)
        if not mat:
            raise RuntimeError("Missing Galleria material: " + MAT_DIR + name)
        M[k] = mat

    for k, name in (
        ("arch",    "SM_GAL_TriumphalArch"),
        ("bay",     "SM_GAL_ArcadeBay"),
        ("dome",    "SM_GAL_OctagonGlassDome"),
        ("vault",   "SM_GAL_GlassBarrelVault"),
        ("lamp",    "SM_GAL_GalleriaLamp"),
        ("bistro",  "SM_GAL_BistroTable"),
        ("urn",     "SM_GAL_PlanterUrn"),
        ("rail",    "SM_GAL_PromenadeRail"),
        ("laurel",  "SM_GAL_PottedLaurelTree"),
        ("ivy",     "SM_GAL_BalconyIvy"),
    ):
        mesh = u.load_asset(MESH_DIR + name)
        if not mesh:
            raise RuntimeError("Missing Galleria mesh: " + MESH_DIR + name)
        SM[k] = mesh
    log("loaded Milan Galleria 1877 Tier-2 Photoreal AAA kit (10 mats, 10 Nanite/botanical meshes)")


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


def candle_light(x, y, z, intensity=16.0, radius=1320.0, folder="Lights", hours=None):
    """True-Earth 1900K warm amber gas/candlelight governed by AFBRealmSkyActor (never LED white!)."""
    tags = [u.Name("FBLantern"), u.Name("FBNoCol")]
    if hours:
        tags.append(u.Name("FBHour:" + hours))
    p = spawn(u.PointLight, x, y, z, folder, tags=tags)
    lc = p.point_light_component
    lc.set_intensity(float(intensity))
    lc.set_light_color(u.LinearColor(1.0, 0.44, 0.14))
    setp(lc, "attenuation_radius", float(radius))
    setp(lc, "source_radius", 24.0)
    lc.set_visibility(False)
    return p


def sky_bounce(x, y, z, radius=2100.0, folder="Lights"):
    """True-Earth Glass-Dome skylight aperture bounce (scaled deterministically by AFBRealmSkyActor)."""
    p = spawn(u.PointLight, x, y, z, folder, tags=[u.Name("FBSkyBounce"), u.Name("FBNoCol")])
    lc = p.point_light_component
    lc.set_intensity(56.0)
    lc.set_light_color(u.LinearColor(1.0, 0.94, 0.85))
    setp(lc, "attenuation_radius", float(radius))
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


def build_floors():
    """Tiled crisp 4.8 m marble mosaic Galleria floors + Piazza del Duomo granite forecourt!"""
    for ix in range(-3120, -2160, 480):
        for iy in range(-1200, 1440, 480):
            box(ix - 240.0, ix + 240.0, iy - 240.0, iy + 240.0, -40.0, 0.0, "piazza", "Floor", solid=True)

    for ix in range(-1920, 2160, 480):
        for iy in (-480, 0, 480):
            y0 = max(-780.0, iy - 240.0)
            y1 = min(780.0, iy + 240.0)
            box(ix - 240.0, ix + 240.0, y0, y1, -40.0, 0.0, "mosaic", "Floor", solid=True)

    for ix in (-480, 0, 480):
        x0 = max(-780.0, ix - 240.0)
        x1 = min(780.0, ix + 240.0)
        for iy in (-1440, -960, 960, 1440):
            box(x0, x1, iy - 240.0, iy + 240.0, -40.0, 0.0, "mosaic", "Floor", solid=True)

    # Central Savoy Zodiac Bronze-Rimmed Floor Medallion at (0, 0)
    med = spawn(u.StaticMeshActor, 0.0, 0.0, 1.5, "Floor", tags=[u.Name("FBNoCol")])
    mc = med.static_mesh_component
    mc.set_static_mesh(shape["Cylinder"])
    mc.set_material(0, M["bronze"])
    med.set_actor_scale3d(u.Vector(3.40, 3.40, 0.03))
    mc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    med.set_actor_enable_collision(False)

    inner = spawn(u.StaticMeshActor, 0.0, 0.0, 2.2, "Floor", tags=[u.Name("FBNoCol")])
    ic = inner.static_mesh_component
    ic.set_static_mesh(shape["Cylinder"])
    ic.set_material(0, M["mosaic"])
    inner.set_actor_scale3d(u.Vector(2.90, 2.90, 0.03))
    ic.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    inner.set_actor_enable_collision(False)


def build_galleria_structure():
    """Triumphal Entrance Arch + Cruciform 3-Story Renaissance Facades + Octagon Glass Dome & Barrel Vaults!
    NOTE: Blender FBX export flips +Y -> UE -Y, so SM_GAL_ArcadeBay ornate storefront face is UE -Y:
      - South wall (Y = -WALL_Y): yaw = 180 -> ornate face points +Y INWARD!
      - North wall (Y = +WALL_Y): yaw = 0   -> ornate face points -Y INWARD!
      - West wall  (X = -WALL_Y): yaw = 90  -> ornate face points +X INWARD!
      - East wall  (X = +WALL_Y): yaw = -90 -> ornate face points -X INWARD!
    """
    # 1. WEST MENGONI TRIUMPHAL ARCH (X = -2160, Y = 0, yaw = -90)
    put_mesh(SM["arch"], -2160.0, 0.0, 0.0, yaw=-90.0, folder="TriumphalArch", solid=True)

    # Flanking Piazza Forecourt Wing Facades (ornate storefronts facing INWARD into the Piazza!)
    for fx in (-2880.0, -2400.0):
        put_mesh(SM["bay"], fx,  1320.0, 0.0, yaw=0.0,   folder="Forecourt", solid=True)
        put_mesh(SM["bay"], fx, -1320.0, 0.0, yaw=180.0, folder="Forecourt", solid=True)
    for sy in (-1.0, 1.0):
        put_mesh(SM["bay"], -2160.0, sy * 1020.0, 0.0, yaw=-90.0, folder="Forecourt", solid=True)
    for py in (-1020.0, -510.0, 0.0, 510.0, 1020.0):
        box(-3340.0, -3270.0, py - 245.0, py + 245.0, 0.0, 125.0, "stone", "Forecourt", solid=True)

    # 2. WEST & EAST ARCADE ARMS (3 x 4.8 m bays each side, ornate 3-story Renaissance facades facing INWARD!)
    for bx in (-1920.0, -1440.0, -960.0, 960.0, 1440.0, 1920.0):
        put_mesh(SM["bay"], bx, -WALL_Y, 0.0, yaw=180.0, folder="ArcadeWalls", solid=True)
        put_mesh(SM["bay"], bx,  WALL_Y, 0.0, yaw=0.0,   folder="ArcadeWalls", solid=True)
        # Overlap barrel vaults cleanly into the octagon crossing so zero sky leaks at the vault shoulders!
        v_sx = 1.24 if abs(bx) == 960.0 else 1.04
        put_mesh(SM["vault"], bx, 0.0, VAULT_Z, yaw=0.0, folder="GlassVaults", scale=(v_sx, 1.09, 1.02), solid=False)

    # 3. NORTH & SOUTH TRANSEPT ARMS (2 x 4.8 m bays each side, ornate facades facing INWARD!)
    for by in (-1440.0, -960.0, 960.0, 1440.0):
        put_mesh(SM["bay"], -WALL_Y, by, 0.0, yaw=90.0,  folder="ArcadeWalls", solid=True)
        put_mesh(SM["bay"],  WALL_Y, by, 0.0, yaw=-90.0, folder="ArcadeWalls", solid=True)
        v_sx = 1.24 if abs(by) == 960.0 else 1.04
        put_mesh(SM["vault"], 0.0, by, VAULT_Z, yaw=90.0, folder="GlassVaults", scale=(v_sx, 1.09, 1.02), solid=False)

    # 4. END-WALL FACADES closing East, North, and South transept termini cleanly (ornate faces INWARD!)
    put_mesh(SM["arch"], 2220.0, 0.0, 0.0, yaw=90.0, folder="ArcadeWalls", solid=True)
    for ey in (-480.0, 0.0, 480.0):
        put_mesh(SM["bay"], 2360.0, ey, 0.0, yaw=-90.0, folder="ArcadeWalls", solid=True)
    for ex in (-480.0, 0.0, 480.0):
        put_mesh(SM["bay"], ex,  1720.0, 0.0, yaw=0.0,   folder="ArcadeWalls", solid=True)
        put_mesh(SM["bay"], ex, -1720.0, 0.0, yaw=180.0, folder="ArcadeWalls", solid=True)

    # 5. CENTRAL OCTAGONAL CROSSING PIERS (ornate faces pointing INWARD toward (0,0)!) & SOARING 22 M GLASS DOME!
    for sx, sy, yaw in (
        (-875.0, -875.0,  135.0),
        ( 875.0, -875.0, -135.0),
        ( 875.0,  875.0,  -45.0),
        (-875.0,  875.0,   45.0),
    ):
        put_mesh(SM["bay"], sx, sy, 0.0, yaw=yaw, folder="OctagonCrossing", scale=(0.82, 1.0, 1.02), solid=True)
        # Diagonal pendentive iron-and-stone spandrel collar sealing the corner between barrel vaults & octagon dome
        box(sx - 260.0, sx + 260.0, sy - 260.0, sy + 260.0, VAULT_Z - 35.0, VAULT_Z + 120.0, "iron", "GlassVaults", solid=False, yaw=yaw)
    # Soaring 22 m Cast-Iron & Glass Octagonal Dome + Lantern Cupola seated watertight onto the crossing drum!
    put_mesh(SM["dome"], 0.0, 0.0, VAULT_Z - 55.0, yaw=0.0, folder="GlassVaults", scale=(1.08, 1.08, 1.06), solid=False)

    # Skylight aperture daylight bounce lights beneath the Glass Dome & Barrel Vaults
    sky_bounce(0.0, 0.0, 960.0, radius=2400.0, folder="Lights")
    sky_bounce(-1440.0, 0.0, 860.0, radius=1800.0, folder="Lights")
    sky_bounce(1440.0, 0.0, 860.0, radius=1800.0, folder="Lights")


def build_promenade_balconies_and_stairs():
    """Playable 2nd-Story Wrought-Iron Promenade Balconies (Z = 420 cm) + Two Smooth 20-Step Staircases!"""
    for sy_sign in (1.0, -1.0):
        y0 = 490.0 if sy_sign > 0 else -710.0
        y1 = 710.0 if sy_sign > 0 else -490.0
        box(-1260.0, 1260.0, y0, y1, PROM_Z - 22.0, PROM_Z, "stone", "Promenade", solid=True)

        rail_y = sy_sign * 498.0
        for rx in (-960.0, -480.0, 0.0, 480.0, 960.0):
            put_mesh(SM["rail"], rx, rail_y, PROM_Z, yaw=0.0, folder="Promenade", solid=False)
        box(-1260.0, 1260.0, rail_y - 10.0, rail_y + 10.0, PROM_Z, PROM_Z + 44.0, "stone", "Promenade", solid=True)

        # Smooth 20-step travertine staircase (21 cm rise x 31 cm wide treads = 34.1 deg slope!)
        steps = 20
        step_h = PROM_Z / float(steps)
        st_y0 = 510.0 if sy_sign > 0 else -685.0
        st_y1 = 685.0 if sy_sign > 0 else -510.0
        for s in range(steps):
            sx0 = -1860.0 + s * 31.0
            sx1 = sx0 + 36.0
            box(sx0, sx1, st_y0, st_y1, max(0.0, s * step_h - 18.0), (s + 1) * step_h, "stone", "Promenade", solid=True)

        for lx in (-960.0, 0.0, 960.0):
            candle_light(lx, sy_sign * 560.0, PROM_Z + 220.0, intensity=14.0, radius=1050.0, folder="Lights")


def build_furniture_lights_and_hours():
    """1900K Galleria Candelabras, Planter Urns, Bistro Cafe Tables, Day/Night Swaps & Breach Gate!"""
    # 1. EIGHT ICONIC 1877 MILANESE 3-GLOBE CANDELABRA LAMPS
    for lx, ly in (
        (-520.0, -520.0), (520.0, -520.0), (520.0, 520.0), (-520.0, 520.0),
        (-2420.0, -480.0), (-2420.0, 480.0),
        (1440.0, -480.0), (1440.0, 480.0),
    ):
        put_mesh(SM["lamp"], lx, ly, 0.0, yaw=0.0, folder="Lamps", solid=True)
        candle_light(lx, ly, 415.0, intensity=17.5, radius=1360.0, folder="Lights")

    candle_light(0.0, 0.0, 880.0, intensity=18.0, radius=1750.0, folder="Lights")
    candle_light(-1440.0, 0.0, 620.0, intensity=15.0, radius=1280.0, folder="Lights")
    candle_light(0.0, 1200.0, 560.0, intensity=14.5, radius=1180.0, folder="Lights")
    candle_light(0.0, -1200.0, 560.0, intensity=14.5, radius=1180.0, folder="Lights")

    # 2. SCULPTED NEOCLASSICAL STONE PLANTER URNS (waist-high CQB tactical cover framing Crossing & Arms!)
    for ux, uy in (
        (-1120.0, -320.0), (-1120.0, 320.0),
        (1120.0, -320.0),  (1120.0, 320.0),
        (-320.0, -1120.0), (320.0, -1120.0),
        (-320.0, 1120.0),  (320.0, 1120.0),
    ):
        put_mesh(SM["urn"], ux, uy, 0.0, yaw=0.0, folder="Cover", solid=True)

    # 3. LIVE DAY PIECES (FBHour:dawn,day): Milanese Bistro Cafe Tables (cleanly off spawns & walk paths!)
    for tx, ty in (
        (-2560.0, -820.0), (-2560.0, 820.0),
        (-1480.0, -340.0), (-1480.0, 340.0),
        (0.0, -1380.0), (0.0, 1380.0),
    ):
        put_mesh(SM["bistro"], tx, ty, 0.0, yaw=0.0, folder="HourDay", solid=True, hours="dawn,day")

    # 4. LIVE NIGHT PIECES (FBHour:dusk,night): Breachable East Nave Curfew Barricade (gate_gal_mid_breach)
    for by_p in (-165.0, 165.0):
        box(930.0, 980.0, by_p - 26.0, by_p + 26.0, 0.0, 128.0, "stone", "Mid", solid=True)
        box(926.0, 984.0, by_p - 30.0, by_p + 30.0, 124.0, 142.0, "iron", "Mid", solid=False)
    runtime_gate("gate_gal_mid_breach", "galleria", "galleria", 0, False, "barricade",
                 955.0, 0.0, 0.0, 90.0, 280.0, 220.0, shut=False, breachable=True, folder="HourNight")
    for py in (-420.0, 420.0):
        put_mesh(SM["lamp"], -2640.0, py, 0.0, yaw=0.0, folder="HourNight", solid=True, hours="dusk,night")
        candle_light(-2640.0, py, 415.0, intensity=15.5, radius=1150.0, folder="HourNight", hours="dusk,night")


def build_tier2_milanese_botanical_layer():
    """TIER-2 PHOTOREAL LAYER: Potted Milanese Bay Laurel courtyard trees & arched balcony ivy!"""
    # 1. Potted Italian Bay Laurel Trees flanking the Piazza del Duomo Forecourt & Triumphal Arch wings!
    #    Strictly clear of all PlayerStarts (-2840, +-240) & enemy sites (-2480, +-320)!
    laurel_placements = [
        (-2340.0,  -880.0, 0.0,  22.0, (1.02, 1.02, 1.05)),
        (-2340.0,   880.0, 0.0, 148.0, (1.02, 1.02, 1.05)),
        (-2920.0, -1040.0, 0.0,  70.0, (1.08, 1.08, 1.12)),
        (-2920.0,  1040.0, 0.0, 215.0, (1.08, 1.08, 1.12)),
        # Crossing octagon corner ornamental bay laurels tucked cleanly against the 4 diagonal octagon piers!
        ( -660.0,  -660.0, 0.0,  45.0, (0.86, 0.86, 0.88)),
        (  660.0,  -660.0, 0.0, 135.0, (0.86, 0.86, 0.88)),
        (  660.0,   660.0, 0.0, 225.0, (0.86, 0.86, 0.88)),
        ( -660.0,   660.0, 0.0, -45.0, (0.86, 0.86, 0.88)),
    ]
    for lx, ly, lz, lyaw, lsc in laurel_placements:
        put_mesh(SM["laurel"], lx, ly, lz, yaw=lyaw, folder="Tier2Foliage", scale=lsc, solid=False)

    # 2. Refined Arched Balcony Vines spilling softly over the Forecourt 2nd-story cornices & Triumphal Arch wings!
    ivy_placements = [
        (-2880.0,  1240.0, 445.0,   0.0, (1.08, 1.0, 0.95)),
        (-2400.0,  1240.0, 445.0,   0.0, (1.05, 1.0, 0.92)),
        (-2880.0, -1240.0, 445.0, 180.0, (1.08, 1.0, 0.95)),
        (-2400.0, -1240.0, 445.0, 180.0, (1.05, 1.0, 0.92)),
        # Flanking Triumphal Arch side cornices (X=-2265, yaw=-90 drapes OUTWARD toward West Piazza!)
        (-2265.0,  -980.0, 455.0, -90.0, (1.10, 1.0, 0.96)),
        (-2265.0,   980.0, 455.0, -90.0, (1.10, 1.0, 0.96)),
    ]
    for ix, iy, iz, iyaw, isc in ivy_placements:
        put_mesh(SM["ivy"], ix, iy, iz, yaw=iyaw, folder="Tier2Foliage", scale=isc, solid=False)

    log("placed Tier-2 Milanese botanical layer (%d potted bay laurels, %d balcony ivy drapes)" % (
        len(laurel_placements), len(ivy_placements)))


def build_cafe_sky_and_horizon():
    """SW Caffe Camparino / Cafe Deja Vu Door + Single True-Earth Sky Clock + Old-World Milan Horizon Ring!"""
    # 1. Quiet SW Forecourt Cafe Deja Vu Door (FBCafeDejaVu)
    box(-2690.0, -2550.0, -1285.0, -1245.0, 0.0, 275.0, "walnut", "CafeDejaVu", solid=True, tags=[u.Name("FBCafeDejaVu")])
    box(-2705.0, -2535.0, -1290.0, -1238.0, 275.0, 310.0, "bronze", "CafeDejaVu", solid=False)
    candle_light(-2620.0, -1180.0, 290.0, intensity=15.0, radius=820.0, folder="CafeDejaVu")
    log("placed Cafe Deja Vu door at SW Forecourt (-2620, -1265)")

    # 2. Four balanced PlayerStarts (2 on Piazza del Duomo Forecourt, 2 in East Arcade)
    spawn(u.PlayerStart, -2840.0, -240.0, 110.0, "Starts", yaw=5.0)
    spawn(u.PlayerStart, -2840.0,  240.0, 110.0, "Starts", yaw=-5.0)
    spawn(u.PlayerStart,  1660.0, -260.0, 110.0, "Starts", yaw=172.0)
    spawn(u.PlayerStart,  1660.0,  260.0, 110.0, "Starts", yaw=-172.0)

    # 3. Single Solved True-Earth Sky-Clock Rig (sky-lighting.v1.json) at Milan (45.4658 N, 9.1900 E)
    s = spawn(u.DirectionalLight, 0, 0, 3200, "Lights", yaw=-38.0, pitch=-49.0)
    lc = s.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_intensity(8.6)
    lc.set_light_color(u.LinearColor(1.0, 0.94, 0.85))
    setp(lc, "atmosphere_sun_light", True)
    setp(lc, "volumetric_scattering_intensity", 1.45)
    setp(lc, "enable_light_shaft_occlusion", True)
    setp(lc, "enable_light_shaft_bloom", True)

    # Tier-2 Volumetric Skylight Sun Shafts pouring diagonally down from the 22 m Octagon Glass Dome & West Barrel Vault!
    for gx, gy, gz, gyaw, gpitch in (
        ( -420.0, -480.0, 1420.0,  48.0, -56.0),
        (  380.0, -480.0, 1420.0, 132.0, -56.0),
        (-1380.0, -320.0, 1280.0,  62.0, -58.0),
    ):
        try:
            god = spawn(u.SpotLight, gx, gy, gz, "Lights", yaw=gyaw, pitch=gpitch,
                        tags=[u.Name("FBNoCol"), u.Name("FBHour:dawn,day,dusk")])
            glc = god.spot_light_component
            glc.set_mobility(u.ComponentMobility.MOVABLE)
            glc.set_intensity(44.0)
            glc.set_light_color(u.LinearColor(1.0, 0.90, 0.72))
            setp(glc, "attenuation_radius", 2400.0)
            setp(glc, "inner_cone_angle", 12.0)
            setp(glc, "outer_cone_angle", 26.0)
            setp(glc, "volumetric_scattering_intensity", 3.3)
            setp(glc, "cast_shadows", False)
        except Exception as ex:
            log("WARN GalleriaGodRay SpotLight: " + str(ex)[:100])

    sky = spawn(u.SkyAtmosphere, 0, 0, 0, "Lights").get_component_by_class(u.SkyAtmosphereComponent)
    setp(sky, "sky_luminance_factor", u.LinearColor(1.0, 1.0, 1.0))

    sl = spawn(u.SkyLight, 0, 0, 2400, "Lights").light_component
    sl.set_mobility(u.ComponentMobility.MOVABLE)
    setp(sl, "real_time_capture", True)
    sl.set_intensity(1.85)

    fog = spawn(u.ExponentialHeightFog, 0, 0, 120, "Lights").component
    setp(fog, "fog_density", 0.0040)
    setp(fog, "fog_height_falloff", 0.08)
    setp(fog, "fog_inscattering_luminance", u.LinearColor(0.32, 0.29, 0.24))
    setp(fog, "enable_volumetric_fog", True)
    setp(fog, "volumetric_fog_scattering_distribution", 0.56)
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

    # Glass-Vaulted Galleria Acoustic Reverb
    try:
        av = spawn(u.AudioVolume, 0.0, 0.0, 900.0, "Audio")
        av.set_actor_scale3d(u.Vector(44.0, 34.0, 22.0))
        rs = u.ReverbSettings()
        setp(rs, "apply_reverb", True)
        setp(rs, "volume", 0.54)
        setp(rs, "fade_time", 1.05)
        setp(av, "settings", rs)
    except Exception as ex:
        log("WARN AudioVolume: " + str(ex)[:100])

    sky_cls = u.load_class(None, "/Script/Firebird.FBRealmSkyActor")
    if sky_cls:
        ra = spawn(sky_cls, 0, 0, 0, "Lights")
        setp(ra, "dome_id", u.Name("realm"))
        setp(ra, "obs_lat", 45.4658)
        setp(ra, "obs_lon", 9.1900)
        setp(ra, "unix_time", 1790081478.0)
        log("placed live FBRealmSkyActor at Milan Galleria (45.4658 N, 9.1900 E)")

    world_cls = u.load_class(None, "/Script/Firebird.FBAshgateWorld")
    if world_cls:
        aw = spawn(world_cls, 0, 0, 0, "Gates")
        setp(aw, "active_hour", u.Name("day"))
        log("placed live FBAshgateWorld for 4-hour sky clock (H key)")

    # 4. TIER-1 AAA DISTANT 1888 MILAN OLD-WORLD SKYLINE, HILLS & CYPRESS HORIZON RING!
    horizon.spawn_old_world_horizon(
        tag_name="GAL",
        center_xy=(-360.0, 0.0),
        inner_radius_cm=3850.0,
        stone_mat=M["stone"],
        city_seed=1877,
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

    build_floors()
    build_galleria_structure()
    build_promenade_balconies_and_stairs()
    build_furniture_lights_and_hours()
    build_tier2_milanese_botanical_layer()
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
    u.log_error("FB_GAL " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
