r"""
FIREBIRD — SUNKEN CATHEDRAL CLOISTER & CATACOMB CRYPT (1786 / RESTORED 1888, TIER-2 PHOTOREAL AAA)
Map: /Game/Firebird/Maps/L_SunkenCrypt

Two-Stratum Old-World Gothic Cloister + Voluntary Scary Catacomb Descent following the
7-Stage Old-World Resurrection & AAA System (docs/OLD_WORLD_RESURRECTION_AAA_SYSTEM.md):
  - TRUE-EARTH ANCHOR: Paris Catacombs / Denfert-Rochereau Cloister (48.8340 N, 2.3324 E).
  - STRATUM 0 — SUNLIT PARISIAN GOTHIC CLOISTER (Z = 0, X = -2400..+2400, Y = -1440..+1440):
      * Open walk-through pointed-arch Lutetian limestone cloister arcades wrapping a sunlit wellhead courtyard.
      * Playable 2nd-story Cloister Triforium Gallery (Z = 420 cm, North flank) via smooth 20-step limestone stairs.
      * Quiet SW Cloister Cafe Deja Vu door (FBCafeDejaVu) + 1888 Paris Skyline & Cypress Horizon Ring!
  - STRATUM -2 — VOLUNTARY SCARY CATACOMB CRYPT DESCENT (Y = -1440..-4520, Z = 0 -> -714 cm):
      * Open carved Gothic Crypt Portal in the South Cloister wall (X = 0, Y = -1440) descending 34 wide basalt steps
        down into a flooded, bone-lined ribbed Catacomb Crypt lit only by flickering 1900K tallow braziers!
      * Live AFBBuriedStalker apex predator (VaultMaxY = -2050, VaultMaxZ = -220) guards the Forbidden Relic Altar.
      * 100% VOLUNTARY & EXTRACTABLE ANYTIME: never forces a fight upstairs; you choose whether to descend and can
        always sprint back up the 34 steps into the sunlit Cloister if you outrun the StairCutoff!

Run: .\tools\ue-sunken-crypt.ps1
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

MAP_PATH = "/Game/Firebird/Maps/L_SunkenCrypt"
MAT_DIR = "/Game/Firebird/Materials/SunkenCrypt/"
MESH_DIR = "/Game/Firebird/ArtKitV01/SunkenCrypt/"
TAG = u.Name("SC")

GAL_Z = 420.0
CRYPT_Z = -714.0     # 34 basalt steps x 21 cm drop = -714 cm deep flooded Catacomb Crypt!

M = {}
SM = {}


def log(msg):
    u.log("FB_SC " + msg)


def setp(obj, key, val):
    try:
        obj.set_editor_property(key, val)
    except Exception as ex:
        log("WARN %s: %s" % (key, str(ex)[:100]))


def load_kit():
    for k, name in (
        ("stone",   "M_SC_LutetianStone"),
        ("slate",   "M_SC_CloisterSlate"),
        ("basalt",  "M_SC_CryptBasalt"),
        ("ossuary", "M_SC_OssuaryWall"),
        ("flooded", "M_SC_FloodedMarble"),
        ("timber",  "M_SC_AgedTimber"),
        ("roof",    "M_SC_PatinaRoof"),
        ("iron",    "M_SC_WroughtIron"),
        ("bronze",  "M_SC_AgedBronze"),
        ("candle",  "M_SC_CandleGlass"),
        ("ivy",     "M_SC_CloisterIvy"),
    ):
        mat = u.load_asset(MAT_DIR + name)
        if not mat:
            raise RuntimeError("Missing SunkenCrypt material: " + MAT_DIR + name)
        M[k] = mat

    for k, name in (
        ("bay",     "SM_SC_CloisterBay"),
        ("well",    "SM_SC_CloisterWell"),
        ("portal",  "SM_SC_CryptPortal"),
        ("vault",   "SM_SC_CryptVaultBay"),
        ("tomb",    "SM_SC_Sarcophagus"),
        ("brazier", "SM_SC_TallowBrazier"),
        ("lamp",    "SM_SC_CloisterLamp"),
        ("altar",   "SM_SC_CryptAltar"),
        ("ivy",     "SM_SC_IvyCluster"),
        ("rubble",  "SM_SC_StoneRubble"),
        ("tree",    "SM_SC_GnarledTree"),
    ):
        mesh = u.load_asset(MESH_DIR + name)
        if not mesh:
            raise RuntimeError("Missing SunkenCrypt mesh: " + MESH_DIR + name)
        SM[k] = mesh
    log("loaded Sunken Cathedral Cloister & Crypt Tier-2 Photoreal AAA kit (11 mats, 11 Nanite/foliage meshes)")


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


def candle_light(x, y, z, intensity=16.0, radius=1280.0, folder="Lights", hours=None, always_on=False):
    """True-Earth 1900K warm amber tallow candlelight (always_on=True for subterranean Catacomb Crypt)."""
    tags = [u.Name("FBNoCol")]
    if not always_on:
        tags.append(u.Name("FBLantern"))
    if hours:
        tags.append(u.Name("FBHour:" + hours))
    p = spawn(u.PointLight, x, y, z, folder, tags=tags)
    lc = p.point_light_component
    lc.set_intensity(float(intensity))
    lc.set_light_color(u.LinearColor(1.0, 0.43, 0.13))
    setp(lc, "attenuation_radius", float(radius))
    setp(lc, "source_radius", 22.0)
    lc.set_visibility(bool(always_on))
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


def build_upper_cloister():
    """STRATUM 0: Sunlit 1888 Parisian Gothic Cloister Quadrangle + Playable 2nd-Story Triforium Gallery!"""
    # 1. Tiled 4.8 m Courtyard & Cloister Slate Floor (X = -2400..+2400, Y = -1440..+1440)
    #    Note: leaves the South Descent stairwell slot cleanly past Y = -1440!
    for ix in range(-2160, 2400, 480):
        for iy in range(-1200, 1440, 480):
            box(ix - 240.0, ix + 240.0, iy - 240.0, iy + 240.0, -40.0, 0.0, "slate", "CloisterFloor", solid=True)

    # 2. Iconic Central Gothic Cloister Wellhead Fountain at (0, 0, 0)!
    put_mesh(SM["well"], 0.0, 0.0, 0.0, yaw=0.0, folder="CloisterCourtyard", solid=True)

    # 3. Four-Sided Open Walk-Through Gothic Pointed-Arch Cloister Quadrangle (inner ring X=+-960, Y=+-960)
    #    North & South inner cloister arcades (4 bays each at X = -720, -240, +240, +720 — wait: let's keep center X=0 WIDE OPEN on South!)
    for bx in (-720.0, -240.0, 240.0, 720.0):
        put_mesh(SM["bay"], bx,  960.0, 0.0, yaw=0.0, folder="CloisterArcade", solid=True)
    # South inner cloister arcade leaves center X = -240..+240 wide open framing the Crypt Portal straight ahead!
    for bx in (-720.0, 720.0):
        put_mesh(SM["bay"], bx, -960.0, 0.0, yaw=0.0, folder="CloisterArcade", solid=True)
    # East & West inner cloister arcades (3 bays each at Y = -480, 0, +480)
    for by in (-480.0, 0.0, 480.0):
        put_mesh(SM["bay"], -1200.0, by, 0.0, yaw=90.0, folder="CloisterArcade", solid=True)
        put_mesh(SM["bay"],  1200.0, by, 0.0, yaw=90.0, folder="CloisterArcade", solid=True)

    # 4. Outer Cloister Enclosure Walls (tiled per 4.8 m in weathered Lutetian stone, capped by patina slate roof!)
    #    North outer wall (Y = +1440)
    for ix in range(-2160, 2400, 480):
        box(ix - 240.0, ix + 240.0, 1410.0, 1470.0, 0.0, 860.0, "stone", "CloisterOuter", solid=True)
        box(ix - 240.0, ix + 240.0, 1380.0, 1500.0, 860.0, 920.0, "roof", "CloisterOuter", solid=False)
    #    South outer wall (Y = -1440): leaves X = -240..+240 WIDE OPEN for the Crypt Descent Gatehouse!
    for ix in (-2160, -1680, -1200, -720, 720, 1200, 1680, 2160):
        box(ix - 240.0, ix + 240.0, -1470.0, -1410.0, 0.0, 860.0, "stone", "CloisterOuter", solid=True)
        box(ix - 240.0, ix + 240.0, -1500.0, -1380.0, 860.0, 920.0, "roof", "CloisterOuter", solid=False)
    #    Flanking shoulders right up to the Crypt Portal piers (X = +-260..+-480)
    for sx in (-1.0, 1.0):
        x0, x1 = (260.0, 480.0) if sx > 0 else (-480.0, -260.0)
        box(x0, x1, -1470.0, -1410.0, 0.0, 860.0, "stone", "CloisterOuter", solid=True)
    #    East & West outer cloister walls (X = +-2400)
    for iy in range(-1200, 1440, 480):
        for sx in (-1.0, 1.0):
            wx = sx * 2400.0
            box(wx - 35.0, wx + 35.0, iy - 240.0, iy + 240.0, 0.0, 860.0, "stone", "CloisterOuter", solid=True)
            box(wx - 60.0, wx + 60.0, iy - 240.0, iy + 240.0, 860.0, 920.0, "roof", "CloisterOuter", solid=False)

    # 5. PLAYABLE 2ND-STORY CLOISTER TRIFORIUM GALLERY (Z = 420 cm, North Flank: X = -1060..+1140, Y = 980..1410)
    #    Starts cleanly at X = -1060 (exact top of Step 19 — zero overhanging slab!)
    box(-1060.0, 1140.0, 980.0, 1410.0, GAL_Z - 22.0, GAL_Z, "stone", "CloisterGallery", solid=True)
    # Low solid Gothic limestone parapet (48 cm) along the courtyard overlook edge (Y = 988)
    box(-1060.0, 1140.0, 976.0, 1004.0, GAL_Z, GAL_Z + 48.0, "stone", "CloisterGallery", solid=True)
    # Smooth 20-step Lutetian limestone staircase (21 cm rise x 31 cm tread = 34.1 deg slope!)
    # Flat clear vestibule at X = -1820..-1680, Y = 1120..1300; climbs East to X = -1060!
    steps = 20
    step_h = GAL_Z / float(steps)
    for s in range(steps):
        sx0 = -1680.0 + s * 31.0
        sx1 = sx0 + 36.0
        box(sx0, sx1, 1120.0, 1300.0, max(0.0, s * step_h - 18.0), (s + 1) * step_h, "stone", "CloisterGallery", solid=True)
    for lx in (-720.0, 0.0, 720.0):
        candle_light(lx, 1180.0, GAL_Z + 220.0, intensity=14.0, radius=1050.0, folder="Lights")

    # 6. 1888 Parisian Cloister Courtyard Lamps (1900K warm gaslight!) + Cover Sarcophagi
    for lx, ly in (
        (-560.0, -560.0), (560.0, -560.0), (560.0, 560.0), (-560.0, 560.0),
        (-1680.0, 0.0), (1680.0, 0.0),
    ):
        put_mesh(SM["lamp"], lx, ly, 0.0, yaw=0.0, folder="CloisterLamps", solid=True)
        candle_light(lx, ly, 360.0, intensity=17.0, radius=1340.0, folder="Lights")

    # Day-only sunlit cloister limestone sarcophagus benches flanking the courtyard (FBHour:dawn,day)
    for bx, by in ((-560.0, 0.0), (560.0, 0.0)):
        put_mesh(SM["tomb"], bx, by, 0.0, yaw=90.0, folder="HourDay", solid=True, hours="dawn,day")

    # Night-only breachable Cloister Curfew Gate across North central arch (gate_sc_mid_breach at (0, 580, 0))
    for bx_p in (-165.0, 165.0):
        box(bx_p - 26.0, bx_p + 26.0, 555.0, 605.0, 0.0, 128.0, "stone", "Mid", solid=True)
        box(bx_p - 30.0, bx_p + 30.0, 551.0, 609.0, 124.0, 142.0, "iron", "Mid", solid=False)
    runtime_gate("gate_sc_mid_breach", "sunken_crypt", "sunken_crypt", 0, False, "barricade",
                 0.0, 580.0, 0.0, 0.0, 280.0, 220.0, shut=False, breachable=True, folder="HourNight")
    for lx in (-420.0, 420.0):
        put_mesh(SM["brazier"], lx, -1160.0, 0.0, yaw=0.0, folder="HourNight", solid=True, hours="dusk,night")
        candle_light(lx, -1160.0, 210.0, intensity=16.5, radius=1150.0, folder="HourNight", hours="dusk,night")


def build_voluntary_catacomb_descent_and_crypt():
    """STRATUM -2: Voluntary Scary Gothic Descent Stairwell -> Flooded Ossuary Catacomb Crypt + Buried Stalker!"""
    # 1. Iconic Sunken Gothic Crypt Descent Gatehouse centered on South Cloister Wall (0, -1440, 0)!
    put_mesh(SM["portal"], 0.0, -1440.0, 0.0, yaw=0.0, folder="CryptPortal", solid=True)
    # Flanking 1900K tallow braziers warning players at the threshold of the dark stairs!
    for sx in (-250.0, 250.0):
        put_mesh(SM["brazier"], sx, -1340.0, 0.0, yaw=0.0, folder="CryptPortal", solid=True)
        candle_light(sx, -1340.0, 215.0, intensity=16.5, radius=1050.0, folder="CryptLights", always_on=True)

    # 2. 34-STEP ENCLOSED BASALT DESCENT STAIRWAY (Y = -1520 -> -2608, Z = 0 -> -714 cm, width 380 cm!)
    #    Smooth 21 cm drop x 32 cm wide tread = 33.3 deg slope — effortless to descend OR sprint back UP to escape!
    n_steps = 34
    drop = 21.0
    tread = 32.0
    for s in range(n_steps):
        y_hi = -1520.0 - s * tread
        y_lo = y_hi - (tread + 6.0)
        z_top = -(s + 1) * drop
        box(-195.0, 195.0, y_lo, y_hi, z_top - 48.0, z_top, "basalt", "CryptStairs", solid=True)
        # Stepped basalt stairwell side walls & thick overlapping ceiling blocks (100% light-tight, square 1:1 stone UVs!)
        if s % 4 == 0:
            sy0 = y_hi - 4.0 * tread - 32.0
            sy1 = y_hi + 48.0
            # Lower + upper 240 cm tiers keep masonry courses crisp 1:1 with zero vertical stretching!
            box(-235.0, -195.0, sy0, sy1, z_top - 48.0, z_top + 200.0, "ossuary", "CryptStairs", solid=True)
            box( 195.0,  235.0, sy0, sy1, z_top - 48.0, z_top + 200.0, "ossuary", "CryptStairs", solid=True)
            box(-235.0, -195.0, sy0, sy1, z_top + 200.0, z_top + 448.0, "ossuary", "CryptStairs", solid=True)
            box( 195.0,  235.0, sy0, sy1, z_top + 200.0, z_top + 448.0, "ossuary", "CryptStairs", solid=True)
            # Thick overlapping roof blocks keep 350 cm headroom while sealing every sky gap cleanly!
            box(-250.0,  250.0, sy0, sy1, z_top + 350.0, z_top + 540.0, "basalt", "CryptStairs", solid=True)
        if s in (8, 18, 28):
            put_mesh(SM["brazier"], -155.0 if s == 18 else 155.0, y_hi - 10.0, z_top, yaw=0.0, folder="CryptStairs", solid=False)
            candle_light(-140.0 if s == 18 else 140.0, y_hi - 10.0, z_top + 205.0, intensity=13.5, radius=820.0, folder="CryptLights", always_on=True)

    # 3. FLOODED CATACOMB OSSUARY CRYPT HALL (Z = -714 cm, X = -1440..+1440, Y = -2608..-4528!)
    #    Tiled 4.8 m glossy wet Nero Marquina flooded floor reflecting warm 1900K tallow candles!
    for ix in (-1200, -720, -240, 240, 720, 1200):
        for iy in (-2848, -3328, -3808, -4288):
            box(ix - 240.0, ix + 240.0, iy - 240.0, iy + 240.0, CRYPT_Z - 42.0, CRYPT_Z, "flooded", "CryptFloor", solid=True)

    # Ribbed Gothic Catacomb Vault Bays spanning the central Crypt nave (Y = -2848..-4288)
    for vy in (-2848.0, -3328.0, -3808.0, -4288.0):
        put_mesh(SM["vault"], 0.0, vy, CRYPT_Z, yaw=90.0, folder="CryptVault", scale=(1.02, 1.04, 1.04), solid=False)

    # Side Ossuary Alcoves (East & West aisles X = +-480..+-1440) enclosed watertight with Ossuary stone walls & basalt roofs!
    for iy in (-2848.0, -3328.0, -3808.0, -4288.0):
        for sx in (-1.0, 1.0):
            wx = sx * 1440.0
            box(wx - 40.0, wx + 40.0, iy - 240.0, iy + 240.0, CRYPT_Z, CRYPT_Z + 560.0, "ossuary", "CryptWalls", solid=True)
            ax0, ax1 = (460.0, 1480.0) if sx > 0 else (-1480.0, -460.0)
            box(ax0, ax1, iy - 240.0, iy + 240.0, CRYPT_Z + 520.0, CRYPT_Z + 580.0, "basalt", "CryptWalls", solid=False)
            # Heavy basalt crypt arcade piers separating central nave from dark side ossuary alcoves (where Stalker lurks!)
            px = sx * 520.0
            box(px - 45.0, px + 45.0, iy - 45.0, iy + 45.0, CRYPT_Z, CRYPT_Z + 540.0, "basalt", "CryptWalls", solid=True)

    # North & South Crypt End Walls (North at Y = -2608 leaves X = -200..+200 OPEN for the escape stairs!)
    for ix in (-1200.0, -720.0, 720.0, 1200.0):
        box(ix - 240.0, ix + 240.0, -2648.0, -2568.0, CRYPT_Z, CRYPT_Z + 560.0, "ossuary", "CryptWalls", solid=True)
    for sx in (-1.0, 1.0):
        x0, x1 = (200.0, 480.0) if sx > 0 else (-480.0, -200.0)
        box(x0, x1, -2648.0, -2568.0, CRYPT_Z, CRYPT_Z + 560.0, "ossuary", "CryptWalls", solid=True)
    # South Crypt Sanctuary Back Wall (Y = -4528)
    for ix in (-1200.0, -720.0, -240.0, 240.0, 720.0, 1200.0):
        box(ix - 240.0, ix + 240.0, -4568.0, -4488.0, CRYPT_Z, CRYPT_Z + 560.0, "ossuary", "CryptWalls", solid=True)

    # 4. Eerie Crypt Sarcophagi (waist-high cover), Sparse Flickering 1900K Tallow Braziers & Forbidden Relic Altar!
    for tx, ty in (
        (-340.0, -3120.0), (340.0, -3120.0),
        (-340.0, -3660.0), (340.0, -3660.0),
        (-920.0, -3420.0), (920.0, -3420.0),
    ):
        put_mesh(SM["tomb"], tx, ty, CRYPT_Z, yaw=90.0, folder="CryptProps", solid=True)

    # Forbidden Relic Altar at South Sanctuary (0, -4180, CRYPT_Z) + live Epic Relic weapon pickup!
    put_mesh(SM["altar"], 0.0, -4180.0, CRYPT_Z, yaw=0.0, folder="CryptProps", solid=True)
    candle_light(0.0, -4120.0, CRYPT_Z + 225.0, intensity=19.0, radius=1380.0, folder="CryptLights", always_on=True)

    # Sparse flickering 1900K tallow braziers down the flooded nave (kept moody so darkness stays genuinely tense!)
    for bx, by in (
        (-280.0, -2840.0), (280.0, -2840.0),
        (-380.0, -3480.0), (380.0, -3480.0),
        (-320.0, -4100.0), (320.0, -4100.0),
    ):
        put_mesh(SM["brazier"], bx, by, CRYPT_Z, yaw=0.0, folder="CryptProps", solid=False)
        candle_light(bx, by, CRYPT_Z + 210.0, intensity=15.0, radius=1120.0, folder="CryptLights", always_on=True)

    pickup_cls = u.load_class(None, "/Script/Firebird.FBWeaponPickup")
    if pickup_cls:
        spawn(pickup_cls, 0.0, -4180.0, CRYPT_Z + 148.0, "CryptProps")
        log("placed Forbidden Relic AFBWeaponPickup on Catacomb Crypt Altar")

    # 5. LIVE AFBBuriedStalker APEX HORROR PREDATOR (strictly confined below VaultMaxY=-2050, VaultMaxZ=-220!)
    stalker_cls = u.load_class(None, "/Script/Firebird.FBBuriedStalker")
    if stalker_cls:
        st = spawn(stalker_cls, 560.0, -4020.0, CRYPT_Z + 108.0, "CryptHorror", yaw=150.0)
        setp(st, "vault_max_y", -2050.0)
        setp(st, "vault_max_z", -220.0)
        setp(st, "stair_cutoff", u.Vector(0.0, -2540.0, CRYPT_Z + 96.0))
        setp(st, "taken_alcove", u.Vector(-940.0, -4120.0, CRYPT_Z + 96.0))
        setp(st, "home_anchor", u.Vector(560.0, -4020.0, CRYPT_Z + 96.0))
        log("placed live AFBBuriedStalker in Catacomb Crypt (VaultMaxY=-2050, VaultMaxZ=-220)")


def build_tier2_organic_storytelling():
    """TIER-2 PHOTOREAL LAYER: Botanical hanging ivy, sculpted gnarled trees & displaced mossy rubble breaking 90-deg seams!"""
    # 1. Draping Botanical English Ivy (SM_SC_IvyCluster hangs downward from pivot Z)
    #    Cascading over Cloister inner arches, South Crypt Descent Portal, and damp outer stone walls!
    ivy_placements = [
        # Cloister North & South inner arcade spandrels (visible from main courtyard view!)
        (-720.0,   915.0, 525.0,   0.0, (1.10, 1.0, 1.05)),
        ( 240.0,   915.0, 535.0,   0.0, (1.05, 1.0, 1.12)),
        ( 720.0,   915.0, 510.0,   0.0, (0.95, 1.0, 0.95)),
        (-720.0,  -915.0, 525.0, 180.0, (1.12, 1.0, 1.08)),
        ( 720.0,  -915.0, 520.0, 180.0, (1.08, 1.0, 1.15)),
        # East & West inner cloister arcades
        (-1155.0, -480.0, 520.0,  90.0, (1.05, 1.0, 1.05)),
        (-1155.0,  480.0, 530.0,  90.0, (1.00, 1.0, 0.98)),
        ( 1155.0, -480.0, 525.0, -90.0, (1.10, 1.0, 1.10)),
        ( 1155.0,  480.0, 515.0, -90.0, (1.02, 1.0, 1.00)),
        # South Crypt Descent Portal — heavy ancient vines framing the dark threshold!
        (-255.0, -1355.0, 620.0, 180.0, (1.15, 1.0, 1.15)),
        ( 255.0, -1355.0, 620.0, 180.0, (1.15, 1.0, 1.18)),
        (   0.0, -1355.0, 740.0, 180.0, (1.35, 1.0, 0.85)),
        # Damp outer courtyard walls
        (-1820.0,  1385.0, 660.0,   0.0, (1.20, 1.0, 1.15)),
        ( 1820.0,  1385.0, 640.0,   0.0, (1.15, 1.0, 1.10)),
        (-2345.0,  -680.0, 600.0,  90.0, (1.18, 1.0, 1.12)),
        ( 2345.0,  -680.0, 610.0, -90.0, (1.18, 1.0, 1.12)),
    ]
    for ix, iy, iz, iyaw, isc in ivy_placements:
        put_mesh(SM["ivy"], ix, iy, iz, yaw=iyaw, folder="Tier2Foliage", scale=isc, solid=False)

    # 2. Sculpted Multi-Branching Gothic Courtyard & Churchyard Trees (layered photographic leaf cards!)
    #    Strictly tucked in outer corners & perimeter walls — zero overlap with spawns, enemy sites, or stairs!
    tree_placements = [
        # Four outer Cloister courtyard corner trees framing the quadrangle
        (-2020.0,  1020.0, 0.0,  18.0, (1.02, 1.02, 1.05)),
        ( 2020.0,  1020.0, 0.0, 142.0, (1.05, 1.05, 1.08)),
        (-2040.0, -1040.0, 0.0,  74.0, (0.98, 0.98, 1.02)),
        ( 2040.0, -1040.0, 0.0, 215.0, (1.04, 1.04, 1.06)),
        # Tall churchyard trees rising right behind the outer limestone cloister walls against the sky!
        ( -960.0,  1720.0, 0.0,  35.0, (1.42, 1.42, 1.48)),
        (  960.0,  1720.0, 0.0, 195.0, (1.38, 1.38, 1.44)),
        ( -920.0, -1680.0, 0.0, 110.0, (1.45, 1.45, 1.50)),
        (  520.0, -1680.0, 0.0, 210.0, (1.50, 1.50, 1.56)),
        ( 1420.0, -1620.0, 0.0, 275.0, (1.42, 1.42, 1.48)),
    ]
    for tx, ty, tz, tyaw, tsc in tree_placements:
        put_mesh(SM["tree"], tx, ty, tz, yaw=tyaw, folder="Tier2Foliage", scale=tsc, solid=False)

    # 3. Displaced Mossy Fallen Masonry Rubble Clusters (breaking sterile 90-deg floor/wall & pier seams!)
    rubble_placements = [
        # Cloister Wellhead base & South Crypt Portal shoulders
        ( -235.0,  -225.0, 0.0,  25.0, (0.85, 0.85, 0.78)),
        (  240.0,   215.0, 0.0, 140.0, (0.80, 0.80, 0.72)),
        ( -355.0, -1355.0, 0.0,  15.0, (1.10, 1.10, 1.05)),
        (  355.0, -1355.0, 0.0, 168.0, (1.10, 1.10, 1.05)),
        # Outer Cloister perimeter wall seams
        (-2290.0,   480.0, 0.0,  85.0, (1.15, 1.15, 1.05)),
        ( 2290.0,   480.0, 0.0, -92.0, (1.15, 1.15, 1.05)),
        (-2290.0,  -480.0, 0.0,  78.0, (1.05, 1.05, 0.95)),
        ( 2290.0,  -480.0, 0.0, -78.0, (1.05, 1.05, 0.95)),
        # Subterranean Flooded Catacomb Crypt pier bases (adds real ancient ruin weight down in the dark!)
        ( -565.0, -2865.0, CRYPT_Z,  32.0, (1.00, 1.00, 0.95)),
        (  565.0, -2865.0, CRYPT_Z, 148.0, (1.00, 1.00, 0.95)),
        ( -565.0, -3810.0, CRYPT_Z, -44.0, (1.08, 1.08, 1.00)),
        (  565.0, -3810.0, CRYPT_Z, 210.0, (1.08, 1.08, 1.00)),
    ]
    for rx, ry, rz, ryaw, rsc in rubble_placements:
        put_mesh(SM["rubble"], rx, ry, rz, yaw=ryaw, folder="Tier2Rubble", scale=rsc, solid=False)

    log("placed Tier-2 organic layer (%d ivy clusters, %d gnarled trees, %d displaced stone rubble clusters)" % (
        len(ivy_placements), len(tree_placements), len(rubble_placements)))


def build_cafe_sky_and_horizon():
    """SW Cloister Cafe Deja Vu + 4 Spawns + True-Earth Sky Clock (Paris 48.8340 N) + 1888 Paris Horizon Ring!"""
    # 1. Quiet SW Cloister Cafe Deja Vu Door (FBCafeDejaVu)
    box(-2050.0, -1910.0, -1410.0, -1370.0, 0.0, 275.0, "timber", "CafeDejaVu", solid=True, tags=[u.Name("FBCafeDejaVu")])
    box(-2065.0, -1895.0, -1415.0, -1362.0, 275.0, 310.0, "bronze", "CafeDejaVu", solid=False)
    candle_light(-1980.0, -1300.0, 290.0, intensity=15.0, radius=820.0, folder="CafeDejaVu")
    log("placed Cafe Deja Vu door at SW Cloister (-1980, -1390)")

    # 2. Four balanced PlayerStarts upstairs in the sunlit Gothic Cloister
    spawn(u.PlayerStart, -1620.0,  260.0, 110.0, "Starts", yaw=-15.0)
    spawn(u.PlayerStart, -1620.0, -260.0, 110.0, "Starts", yaw=15.0)
    spawn(u.PlayerStart,  1620.0,  260.0, 110.0, "Starts", yaw=-165.0)
    spawn(u.PlayerStart,  1620.0, -260.0, 110.0, "Starts", yaw=165.0)

    # 3. Single Solved True-Earth Sky-Clock Rig (sky-lighting.v1.json) at Paris Catacombs (48.8340 N, 2.3324 E)
    s = spawn(u.DirectionalLight, 0, 0, 3200, "Lights", yaw=-38.0, pitch=-49.0)
    lc = s.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_intensity(8.6)
    lc.set_light_color(u.LinearColor(1.0, 0.94, 0.85))
    setp(lc, "atmosphere_sun_light", True)
    setp(lc, "volumetric_scattering_intensity", 1.45)
    setp(lc, "enable_light_shaft_occlusion", True)
    setp(lc, "enable_light_shaft_bloom", True)

    # Tier-2 Volumetric God-Ray Shaft pouring diagonally down the open South Crypt Descent Portal stairs!
    try:
        god = spawn(u.SpotLight, 0.0, -1350.0, 470.0, "Lights", yaw=-90.0, pitch=-44.0,
                    tags=[u.Name("FBNoCol"), u.Name("FBHour:dawn,day,dusk")])
        glc = god.spot_light_component
        glc.set_mobility(u.ComponentMobility.MOVABLE)
        glc.set_intensity(48.0)
        glc.set_light_color(u.LinearColor(1.0, 0.84, 0.62))
        setp(glc, "attenuation_radius", 1550.0)
        setp(glc, "inner_cone_angle", 14.0)
        setp(glc, "outer_cone_angle", 30.0)
        setp(glc, "volumetric_scattering_intensity", 3.2)
        setp(glc, "cast_shadows", False)
    except Exception as ex:
        log("WARN CryptGodRay SpotLight: " + str(ex)[:100])

    sky = spawn(u.SkyAtmosphere, 0, 0, 0, "Lights").get_component_by_class(u.SkyAtmosphereComponent)
    setp(sky, "sky_luminance_factor", u.LinearColor(1.0, 1.0, 1.0))

    sl = spawn(u.SkyLight, 0, 0, 2400, "Lights").light_component
    sl.set_mobility(u.ComponentMobility.MOVABLE)
    setp(sl, "real_time_capture", True)
    sl.set_intensity(1.85)

    fog = spawn(u.ExponentialHeightFog, 0, 0, 120, "Lights").component
    setp(fog, "fog_density", 0.0040)
    setp(fog, "fog_height_falloff", 0.08)
    setp(fog, "fog_inscattering_luminance", u.LinearColor(0.28, 0.27, 0.25))
    setp(fog, "enable_volumetric_fog", True)
    setp(fog, "volumetric_fog_scattering_distribution", 0.55)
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
        ("color_saturation", u.Vector4(1.06, 1.06, 1.06, 1.0)),
        ("color_contrast", u.Vector4(1.04, 1.04, 1.04, 1.0)),
        ("color_gain", u.Vector4(1.02, 1.00, 0.95, 1.0)),
        ("local_exposure_shadow_contrast_scale", 0.55),
        ("local_exposure_highlight_contrast_scale", 0.86),
    ):
        setp(st, "override_" + k, True)
        setp(st, k, v)
    pp.set_editor_property("settings", st)

    # Subterranean Catacomb Crypt Deep Reverb Volume
    try:
        av = spawn(u.AudioVolume, 0.0, -3560.0, CRYPT_Z + 280.0, "Audio")
        av.set_actor_scale3d(u.Vector(30.0, 22.0, 8.0))
        rs = u.ReverbSettings()
        setp(rs, "apply_reverb", True)
        setp(rs, "volume", 0.72)
        setp(rs, "fade_time", 1.40)
        setp(av, "settings", rs)
    except Exception as ex:
        log("WARN AudioVolume: " + str(ex)[:100])

    sky_cls = u.load_class(None, "/Script/Firebird.FBRealmSkyActor")
    if sky_cls:
        ra = spawn(sky_cls, 0, 0, 0, "Lights")
        setp(ra, "dome_id", u.Name("realm"))
        setp(ra, "obs_lat", 48.8340)
        setp(ra, "obs_lon", 2.3324)
        setp(ra, "unix_time", 1790081478.0)
        log("placed live FBRealmSkyActor at Paris Catacombs Cloister (48.8340 N, 2.3324 E)")

    world_cls = u.load_class(None, "/Script/Firebird.FBAshgateWorld")
    if world_cls:
        aw = spawn(world_cls, 0, 0, 0, "Gates")
        setp(aw, "active_hour", u.Name("day"))
        log("placed live FBAshgateWorld for 4-hour sky clock (H key)")

    # 4. TIER-1 AAA DISTANT 1888 PARIS OLD-WORLD SKYLINE, MANSARDS & CYPRESS HORIZON RING!
    #    apron_z_cm = -920.0 sits strictly below the subterranean Crypt (-714 cm) so it never slices across the stairs!
    horizon.spawn_old_world_horizon(
        tag_name="SC",
        center_xy=(0.0, 0.0),
        inner_radius_cm=4900.0,
        stone_mat=M["stone"],
        roof_mat=M["roof"],
        city_seed=1786,
        folder="WorldHorizon",
        apron_z_cm=-920.0,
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

    build_upper_cloister()
    build_voluntary_catacomb_descent_and_crypt()
    build_tier2_organic_storytelling()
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
    u.log_error("FB_SC " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
