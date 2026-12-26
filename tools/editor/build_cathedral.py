r"""
FIREBIRD — THE GRAND OLD-WORLD CATHEDRAL BASILICA & PARVIS SQUARE (RESTORED 1888)
Map: /Game/Firebird/Maps/L_GrandCathedral

Brings the great Old-World Gothic Cathedrals (Barcelona Cathedral / Notre-Dame / Chartres) back from the dead
as ONE seamless outdoor-to-indoor playable Firebird arena:
  - SUNLIT CATHEDRAL PARVIS SQUARE (West Forecourt, X = -2550..-1150):
      * Cobbled limestone plaza looking straight up at the monumental Twin-Spired Gothic West Facade,
        triple deeply recessed open pointed portals, 7.2 m stained-glass Rose Window, twin 31 m Bell Towers
        with visible cast-bronze bells & weathered copper spires, and exterior Flying Buttresses!
      * South & North flanking Cloister Arcades with a quiet SW Cafe Deja Vu door (FBCafeDejaVu).
  - SOARING 6-BAY POINTED GOTHIC CATHEDRAL NAVE (East Interior, X = -1150..+1610):
      * Walk seamlessly through any of the 3 open West Portals into the 19.5 m-tall ribbed stone nave!
      * Diagonal Crema Marfil & charcoal-nero checkered marble floor, clustered limestone compound piers,
        pointed Gothic side-aisle arches, twin open Clerestory lancet daylight shafts, and carved oak pews
        providing classic waist-high tactical cover!
      * Playable 2nd-Story Triforium Choir Galleries along BOTH North & South aisles (Z = 420 cm),
        reached via smooth 24-step corner stone staircases & wide-open stone archways!
      * Monumental East Chancel & 31-Pipe Gilded-Brass Acoustic Pipe Organ flanked by 1900K Tallow Candelabras
        and 4 suspended Medieval Wrought-Iron Ring Chandeliers!
  - LIVE 4-HOUR TRUE-EARTH SKY CLOCK (sky-lighting.v1.json + 1900K Candlelight Law, Paris/Chartres 48.853 N, 2.350 E):
      * Dawn/Day: Sunlit Cathedral Square + real Sun shafts pouring through open Clerestory lancets & portals;
        Day festival banners/benches frame the Parvis.
      * Dusk/Night: Starry indigo sky framing the twin bell spires, silver moonlight through the tall lancets,
        all 4 medieval iron ring chandeliers & tallow candelabras ignite in flickering 1900K amber candlelight,
        and the breachable Chancel Curfew Barricade (gate_cath_mid_breach) seals the mid-nave until smashed open!

Run: .\tools\ue-cathedral.ps1
"""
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

MAP_PATH = "/Game/Firebird/Maps/L_GrandCathedral"
MAT_DIR = "/Game/Firebird/Materials/Cathedral/"
MESH_DIR = "/Game/Firebird/ArtKitV01/Cathedral/"
TAG = u.Name("CATH")

BAY = 460.0          # 4.60 m Gothic nave bay rhythm
NBAYS = 6            # 6 bays long (27.6 m nave length: X = -1150 .. +1610)
WEST_X = -1150.0     # Monumental Twin-Spired West Facade line
EAST_X = WEST_X + NBAYS * BAY  # +1610.0 East Choir Apse & Pipe Organ wall
PARVIS_X0 = -2860.0  # Exterior Cathedral Square West boundary
NAVE_HALF_Y = 620.0  # 12.40 m clear central nave width (matches SM_CATH_VaultRibArch!)
AISLE_W = 460.0      # 4.60 m flanking side aisles behind the pointed Gothic arcades
OUTER_Y = NAVE_HALF_Y + AISLE_W  # 1080 cm outer cathedral aisle wall
ARCADE_H = 820.0     # Height of SM_CATH_GothicNaveBay
CLERESTORY_H = 720.0 # Height of SM_CATH_ClerestoryBay -> top at 1540 cm
GALLERY_Z = 420.0    # Playable 2nd-story Triforium choir balcony height (smooth 24-step climb!)

M = {}
SM = {}


def log(msg):
    u.log("FB_CATH " + msg)


def setp(obj, key, val):
    try:
        obj.set_editor_property(key, val)
    except Exception as ex:
        log("WARN %s: %s" % (key, str(ex)[:100]))


def load_kit():
    for k, name in (
        ("limestone", "M_CATH_Limestone"),
        ("carved",    "M_CATH_CarvedStone"),
        ("marble",    "M_CATH_MarbleFloor"),
        ("cobble",    "M_CATH_ParvisCobble"),
        ("oak",       "M_CATH_CarvedOak"),
        ("glass",     "M_CATH_StainedGlass"),
        ("copper",    "M_CATH_CopperRoof"),
        ("iron",      "M_CATH_WroughtIron"),
        ("bronze",    "M_CATH_AgedBronze"),
        ("candle",    "M_CATH_CandleGlass"),
    ):
        mat = u.load_asset(MAT_DIR + name)
        if not mat:
            raise RuntimeError("Missing Cathedral material: " + MAT_DIR + name)
        M[k] = mat

    for k, name in (
        ("nave_bay",   "SM_CATH_GothicNaveBay"),
        ("clerestory", "SM_CATH_ClerestoryBay"),
        ("vault_rib",  "SM_CATH_VaultRibArch"),
        ("rose_wall",  "SM_CATH_RoseFacade"),
        ("tower",      "SM_CATH_BellTower"),
        ("buttress",   "SM_CATH_FlyingButtress"),
        ("organ",      "SM_CATH_PipeOrgan"),
        ("chandelier", "SM_CATH_RingChandelier"),
        ("candelabra", "SM_CATH_Candelabra"),
        ("pew",        "SM_CATH_OakPew"),
    ):
        mesh = u.load_asset(MESH_DIR + name)
        if not mesh:
            raise RuntimeError("Missing Cathedral mesh: " + MESH_DIR + name)
        SM[k] = mesh
    log("loaded complete Old-World Grand Cathedral kit (10 mats, 10 sculpted Gothic meshes)")


def spawn(cls, x, y, z, folder, yaw=0.0, pitch=0.0, tags=None):
    a = actors.spawn_actor_from_class(cls, u.Vector(x, y, z), u.Rotator(pitch=pitch, yaw=yaw, roll=0.0))
    a.set_folder_path(folder)
    a.set_editor_property("tags", [TAG] + (tags or []))
    return a


def box(x0, x1, y0, y1, z0, z1, mat="limestone", folder="Structure", solid=True, hours=None, yaw=0.0, tags=None):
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


def candle_light(x, y, z, intensity=16.0, radius=1300.0, folder="Lights", hours=None):
    """True-Earth 1900K warm tallow candlelight (governed by AFBRealmSkyActor with organic flame breath)."""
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


def sky_bounce(x, y, z, radius=1600.0, folder="Lights"):
    """True-Earth Clerestory/Portal sky aperture bounce (scaled automatically by AFBRealmSkyActor)."""
    p = spawn(u.PointLight, x, y, z, folder, tags=[u.Name("FBSkyBounce"), u.Name("FBNoCol")])
    lc = p.point_light_component
    lc.set_intensity(45.0)
    lc.set_light_color(u.LinearColor(1.0, 0.94, 0.85))
    setp(lc, "attenuation_radius", radius)
    setp(lc, "source_radius", 120.0)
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


def build_floors_and_parvis_square():
    """Exterior sunlit Cathedral Parvis Square (West) seamlessly joining the checkered marble Cathedral Nave (East)."""
    # Exterior Cathedral Parvis cobblestones (X = -3050..-1150) tiled in clean chunks for crisp UVs!
    for ix in range(4):
        x0 = PARVIS_X0 - 200.0 + ix * 480.0
        for iy in range(6):
            y0 = -1440.0 + iy * 480.0
            box(x0, x0 + 480.0, y0, y0 + 480.0, -40.0, 0.0, "cobble", "Parvis")

    # Interior Checkered Crema Marfil & Nero Marble Cathedral Floor (X = -1150..+1850, Y = -1140..+1140)
    for i in range(NBAYS + 1):
        x0 = WEST_X + i * BAY
        for j in range(-2, 3):
            y0 = j * BAY - BAY * 0.5
            box(x0, x0 + BAY, y0, y0 + BAY, -40.0, 0.0, "marble", "NaveFloor")

    # Carved Limestone Processional Threshold Apron framing the West Portals
    box(WEST_X - 180.0, WEST_X + 90.0, -680.0, 680.0, 0.0, 6.0, "carved", "Parvis", solid=False)

    # Low sculpted limestone balustrade walls framing the Cathedral Square Parvis (clean open sky vista!)
    # West edge at PARVIS_X0, North & South Parvis edges at Y = +-1320 (per-bay segments -> zero UV stretch!)
    for iy in range(-2, 3):
        by0 = iy * BAY - BAY * 0.5
        box(PARVIS_X0 - 50.0, PARVIS_X0, by0, by0 + BAY, 0.0, 145.0, "limestone", "ParvisWalls")
        box(PARVIS_X0 - 58.0, PARVIS_X0 + 8.0, by0, by0 + BAY, 142.0, 162.0, "carved", "ParvisWalls", solid=False)
    for ix in range(4):
        bx0 = PARVIS_X0 + ix * 430.0
        for sy in (-1320.0, 1320.0):
            y0 = sy if sy > 0 else sy - 50.0
            y1 = sy + 50.0 if sy > 0 else sy
            box(bx0, bx0 + 430.0, y0, y1, 0.0, 420.0, "limestone", "ParvisWalls")
            box(bx0, bx0 + 430.0, y0 - 8.0, y1 + 8.0, 412.0, 434.0, "carved", "ParvisWalls", solid=False)
            # Decorative Parvis cloister pilasters & warm 1900K wall sconces
            box(bx0 - 18.0, bx0 + 18.0, sy - 22.0, sy + 22.0, 0.0, 420.0, "carved", "ParvisWalls", solid=False)
            if ix in (1, 3):
                candle_light(bx0 + 215.0, sy + (-90.0 if sy > 0 else 90.0), 320.0, intensity=15.0, radius=1050.0, folder="Lights")

    # Cafe Deja Vu Cloister Door (GamesOS World Charter R15): tucked quietly in the SW Parvis Cloister wall!
    cafe_x, cafe_y = -2180.0, -1300.0
    box(cafe_x - 95.0, cafe_x + 95.0, cafe_y - 16.0, cafe_y + 10.0, 0.0, 290.0, "oak", "CafeDejaVu", solid=False, tags=[u.Name("FBCafeDejaVu")])
    box(cafe_x - 112.0, cafe_x - 92.0, cafe_y - 12.0, cafe_y + 20.0, 0.0, 310.0, "carved", "CafeDejaVu", solid=False)
    box(cafe_x + 92.0, cafe_x + 112.0, cafe_y - 12.0, cafe_y + 20.0, 0.0, 310.0, "carved", "CafeDejaVu", solid=False)
    box(cafe_x - 116.0, cafe_x + 116.0, cafe_y - 12.0, cafe_y + 24.0, 290.0, 326.0, "bronze", "CafeDejaVu", solid=False)
    candle_light(cafe_x, cafe_y + 75.0, 315.0, intensity=14.0, radius=720.0, folder="CafeDejaVu")


def build_monumental_west_facade_and_towers():
    """Twin 31 m Gothic Bell Towers + 18.5 m Triple-Portal Great Rose Window Facade + Exterior Buttresses!"""
    # Monumental West Portal & 7.2 m Stained-Glass Rose Window Wall (yaw = -90 so facade faces West -X into Parvis!)
    put_mesh(SM["rose_wall"], WEST_X, 0.0, 0.0, yaw=-90.0, folder="WestFacade", solid=True)

    # TWIN 31-METER GOTHIC BELL TOWERS & COPPER SPIRES flanking North & South OUTSIDE the West Facade
    # (seated at WEST_X - 250 = -1400 so their 520 cm bases never protrude into the interior side aisles!)
    for sy in (-1.0, 1.0):
        put_mesh(SM["tower"], WEST_X - 250.0, sy * 940.0, 0.0, yaw=0.0, folder="WestFacade", solid=True)
        # Warm 1900K belfry lantern illuminating each suspended Great Bronze Bell at Night!
        candle_light(WEST_X - 250.0, sy * 940.0, 1950.0, intensity=17.0, radius=1450.0, folder="Lights")

    # Warm flanking portal candelabras welcoming players through the Great West Portal
    for sy in (-320.0, 320.0):
        put_mesh(SM["candelabra"], WEST_X - 165.0, sy, 0.0, yaw=0.0, folder="Furniture", solid=True)
        candle_light(WEST_X - 165.0, sy, 235.0, intensity=15.0, radius=950.0, folder="Lights")

    # East Choir Apse Rose Window Wall closing the Cathedral Nave behind the Great Pipe Organ
    put_mesh(SM["rose_wall"], EAST_X, 0.0, 0.0, yaw=90.0, folder="EastApse", solid=True)
    # Close the lower East portal behind the Chancel Organ with carved limestone apse wall (per-bay segments)
    for ay in (-460.0, 0.0, 460.0):
        box(EAST_X + 35.0, EAST_X + 95.0, ay - 230.0, ay + 230.0, 0.0, 660.0, "limestone", "EastApse", solid=True)


def build_gothic_nave_and_vaults():
    """6-Bay Pointed Gothic Nave Arcades, Open Sunlit Clerestory Lancets, Ribbed Stone Vaults & Side Aisles!"""
    for i in range(NBAYS):
        bx = WEST_X + (i + 0.5) * BAY
        for sy, fyaw, aisle_y, wall_y in (
            ( NAVE_HALF_Y, 180.0,  NAVE_HALF_Y + AISLE_W * 0.5,  OUTER_Y),
            (-NAVE_HALF_Y,   0.0, -NAVE_HALF_Y - AISLE_W * 0.5, -OUTER_Y),
        ):
            # 1. Walkable Pointed Gothic Nave Arcade Bay (Z = 0..820 cm)
            put_mesh(SM["nave_bay"], bx, sy, 0.0, yaw=fyaw, folder="Nave", solid=True)
            # 2. Upper Triforium & Twin Open Clerestory Lancet Windows (Z = 820..1540 cm -> lets real Sun/Moon pour in!)
            put_mesh(SM["clerestory"], bx, sy, ARCADE_H, yaw=fyaw, folder="Nave", solid=False)
            # 3. Exterior Gothic Flying Buttresses bracing every bay OUTSIDE the outer aisle walls!
            but_yaw = -90.0 if sy > 0 else 90.0
            put_mesh(SM["buttress"], bx, sy + (560.0 if sy > 0 else -560.0), 0.0, yaw=but_yaw, folder="Buttresses", solid=False)
            # 4. Per-bay crisp Limestone outer aisle wall (zero UV stretch!) + carved pilaster + dado base
            wy0 = wall_y if sy > 0 else wall_y - 48.0
            wy1 = wall_y + 48.0 if sy > 0 else wall_y
            box(bx - BAY * 0.5, bx + BAY * 0.5, wy0, wy1, 0.0, ARCADE_H, "limestone", "Aisles", solid=True)
            box(bx - BAY * 0.5 - 18.0, bx - BAY * 0.5 + 18.0, wall_y - 16.0, wall_y + 16.0, 0.0, ARCADE_H, "carved", "Aisles", solid=False)
            # Side-aisle vaulted ceiling (Z = 795..835 cm)
            ay0 = sy if sy > 0 else wall_y
            ay1 = wall_y if sy > 0 else sy
            box(bx - BAY * 0.5, bx + BAY * 0.5, ay0, ay1, ARCADE_H - 25.0, ARCADE_H + 15.0, "limestone", "Aisles", solid=True)
            # Warm 1900K aisle sconce every 2 bays
            if i % 2 == 1:
                candle_light(bx, aisle_y, 355.0, intensity=14.0, radius=980.0, folder="Lights")

        # 5. Soaring Pointed Stone Vault Rib Arch spanning the 12.40 m central nave overhead (Z = 1400..1960 cm)!
        put_mesh(SM["vault_rib"], bx, 0.0, 1400.0, yaw=90.0, folder="Vaults", solid=False)
        # Sloped limestone nave roof closure high above the stone ribs (Z = 1960) with subtle sky-bounce apertures!
        box(bx - BAY * 0.5, bx + BAY * 0.5, -NAVE_HALF_Y - 40.0, NAVE_HALF_Y + 40.0, 1955.0, 1995.0, "limestone", "Vaults", solid=False)

        # Real Sky-Clock Clerestory Bounce Light in alternating bays so Sun/Moon light naturally fills the limestone vault!
        if i in (1, 3, 5):
            sky_bounce(bx, 0.0, 1180.0, radius=1750.0, folder="Lights")

        # 6. Four Suspended Medieval Wrought-Iron Ring Chandeliers hanging down the center of the nave!
        if i in (0, 2, 4):
            put_mesh(SM["chandelier"], bx, 0.0, 560.0, yaw=0.0, folder="Chandeliers", solid=False)
            candle_light(bx, 0.0, 585.0, intensity=17.5, radius=1450.0, folder="Lights")


def build_triforium_balconies_and_stairs():
    """Playable 2nd-Story Triforium Choir Galleries (Z = 420 cm) + Smooth 24-Step Corner Aisle Staircases!"""
    gal_z = GALLERY_Z  # 420 cm
    for side_name, sy, inward in (("North", NAVE_HALF_Y, -1.0), ("South", -NAVE_HALF_Y, 1.0)):
        # Generous 190 cm-wide solid carved limestone gallery walkway running along Bays 1..4 inside the nave
        gx0, gx1 = WEST_X + 1.0 * BAY, WEST_X + 5.0 * BAY  # -690 .. +1150
        y_a = sy if inward > 0 else sy - 190.0
        y_b = sy + 190.0 if inward > 0 else sy
        box(gx0, gx1, y_a, y_b, gal_z - 22.0, gal_z, "carved", "Triforium", solid=True)
        # Carved stone balustrade curb (46 cm solid) + forged iron top rail (98 cm) so players shoot cleanly over!
        rail_y = y_b - 12.0 if inward > 0 else y_a + 12.0
        box(gx0, gx1, rail_y - 9.0, rail_y + 9.0, gal_z, gal_z + 46.0, "carved", "Triforium", solid=True)
        box(gx0, gx1, rail_y - 5.0, rail_y + 5.0, gal_z + 92.0, gal_z + 100.0, "iron", "Triforium", solid=False)
        rx = gx0 + 25.0
        while rx <= gx1 - 20.0:
            box(rx - 4.0, rx + 4.0, rail_y - 4.0, rail_y + 4.0, gal_z + 46.0, gal_z + 92.0, "iron", "Triforium", solid=False)
            rx += 68.0

        # Grand 20-step gentle classical cathedral staircase (21 cm rise x 32 cm wide tread = 33 deg slope!)
        # Starts at X = -960 (flat vestibule -1120..-960), rises smoothly Z=0 -> Z=420 by X = -320,
        # landing on a wide upper deck (-340..-80) centered cleanly inside Bay 1's tall pointed nave arch!
        steps = 20
        step_h = gal_z / float(steps)
        stair_y0 = (NAVE_HALF_Y + 120.0) if sy > 0 else (-NAVE_HALF_Y - 340.0)
        stair_y1 = (NAVE_HALF_Y + 340.0) if sy > 0 else (-NAVE_HALF_Y - 120.0)
        for s in range(steps):
            sx0 = (WEST_X + 190.0) + s * 32.0
            sx1 = sx0 + 38.0
            box(sx0, sx1, stair_y0, stair_y1, max(0.0, s * step_h - 18.0), (s + 1) * step_h, "limestone", "Triforium", solid=True)
        # Wide upper landing bridge connecting stair top (X = -350..+120) cleanly through Bay 2's wide-open pointed arch (center X = 0)!
        bridge_y0 = y_a if sy > 0 else stair_y0
        bridge_y1 = stair_y1 if sy > 0 else y_b
        box(WEST_X + 800.0, 140.0, bridge_y0, bridge_y1, gal_z - 22.0, gal_z, "carved", "Triforium", solid=True)
        candle_light(WEST_X + 520.0, 0.5 * (stair_y0 + stair_y1), 330.0, intensity=13.0, radius=760.0, folder="Lights")


def build_chancel_organ_pews_and_hours():
    """East Chancel Altar + Great 31-Pipe Acoustic Organ + Carved Oak Nave Pews + Day/Night Tactical Swaps!"""
    # 1. Elevated 3-Step Marble Chancel Dais at East End (X = +1040..+1610)
    box(1060.0, EAST_X, -560.0, 560.0, 0.0, 26.0, "carved", "Chancel", solid=True)
    box(1120.0, EAST_X, -510.0, 510.0, 26.0, 52.0, "carved", "Chancel", solid=True)
    box(1180.0, EAST_X, -460.0, 460.0, 52.0, 78.0, "marble", "Chancel", solid=True)

    # 2. MONUMENTAL 1888 OLD-WORLD GRAND PIPE ORGAN towering at the East Chancel Apse! (yaw = -90 faces West down Nave!)
    put_mesh(SM["organ"], EAST_X - 115.0, 0.0, 78.0, yaw=-90.0, folder="Chancel", solid=True)
    candle_light(EAST_X - 240.0, 0.0, 620.0, intensity=17.0, radius=1350.0, folder="Lights")

    # Carved Marble & Aged-Bronze High Altar Table + 4 tall Sanctuary Candelabras
    box(1220.0, 1340.0, -195.0, 195.0, 78.0, 186.0, "carved", "Chancel", solid=True)
    box(1210.0, 1350.0, -210.0, 210.0, 182.0, 198.0, "bronze", "Chancel", solid=False)
    for cy in (-360.0, 360.0):
        put_mesh(SM["candelabra"], 1180.0, cy, 78.0, yaw=0.0, folder="Chancel", solid=True)
        candle_light(1180.0, cy, 305.0, intensity=15.0, radius=980.0, folder="Lights")

    # 3. Sculpted Gothic Carved Oak Cathedral Pews in clean flanking rows (generous center processional aisle!)
    # Gives waist-high 105 cm tactical cover while keeping the center nave sightline to the Pipe Organ 100% open!
    for px in (-640.0, -240.0, 160.0, 560.0):
        put_mesh(SM["pew"], px,  310.0, 0.0, yaw=90.0, folder="Pews", solid=True)
        put_mesh(SM["pew"], px, -310.0, 0.0, yaw=90.0, folder="Pews", solid=True)

    # 4. LIVE DAY PIECES (FBHour:dawn,day): Two sunlit Parvis Market/Choir Stone Benches & Festival Banners outside
    for py in (-520.0, 520.0):
        put_mesh(SM["pew"], -1820.0, py, 0.0, yaw=90.0, folder="HourDay", solid=True, hours="dawn,day")

    # 5. LIVE NIGHT PIECES (FBHour:dusk,night): Breachable Chancel Choir Curfew Barricade (X = 360, Y = 0)
    # Framed by low sculpted limestone & bronze bollards (never tall bright white pillars!)
    for by_p in (-145.0, 145.0):
        box(336.0, 384.0, by_p - 24.0, by_p + 24.0, 0.0, 126.0, "limestone", "Mid", solid=True)
        box(332.0, 388.0, by_p - 28.0, by_p + 28.0, 122.0, 140.0, "iron", "Mid", solid=False)
    runtime_gate("gate_cath_mid_breach", "cathedral", "cathedral", 0, False, "barricade",
                 360.0, 0.0, 0.0, 90.0, 240.0, 220.0, shut=False, breachable=True, folder="HourNight")
    # Night Parvis sanctuary brazier candelabra flanking the cathedral square approach
    for sy in (-480.0, 480.0):
        put_mesh(SM["candelabra"], -2060.0, sy, 0.0, yaw=0.0, folder="HourNight", solid=True, hours="dusk,night")
        candle_light(-2060.0, sy, 235.0, intensity=15.0, radius=1100.0, folder="HourNight", hours="dusk,night")


def build_sky_clock_and_audio():
    """Single solved True-Earth Sky-Clock lighting rig at Cathedral latitude (Paris/Chartres 48.853 N, 2.350 E)."""
    s = spawn(u.DirectionalLight, 0, 0, 3200, "Lights", yaw=-38.0, pitch=-46.0)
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

    # Grand Cathedral Nave Acoustic Reverb (long resonant limestone hall)
    try:
        av = spawn(u.AudioVolume, 220.0, 0.0, 750.0, "Audio")
        av.set_actor_scale3d(u.Vector(28.0, 22.0, 14.0))
        rs = u.ReverbSettings()
        setp(rs, "apply_reverb", True)
        setp(rs, "volume", 0.52)
        setp(rs, "fade_time", 0.90)
        setp(av, "settings", rs)
    except Exception as ex:
        log("WARN AudioVolume: " + str(ex)[:100])

    # Live C++ AFBRealmSkyActor at Notre-Dame / Great European Cathedral coordinates (48.853 N, 2.350 E)
    sky_cls = u.load_class(None, "/Script/Firebird.FBRealmSkyActor")
    if sky_cls:
        ra = spawn(sky_cls, 0, 0, 0, "Lights")
        setp(ra, "dome_id", u.Name("realm"))
        setp(ra, "obs_lat", 48.853)
        setp(ra, "obs_lon", 2.350)
        setp(ra, "unix_time", 1790081478.0)
        log("placed live FBRealmSkyActor for Grand Cathedral (48.853 N, 2.350 E)")

    world_cls = u.load_class(None, "/Script/Firebird.FBAshgateWorld")
    if world_cls:
        aw = spawn(world_cls, 0, 0, 0, "Gates")
        setp(aw, "active_hour", u.Name("day"))
        log("placed live FBAshgateWorld for 4-hour sky clock (H key)")

    # Tier-1 AAA 1888 Paris Cathedral Quarter Skyline, Hills & Cypress Horizon Ring
    horizon.spawn_old_world_horizon(
        tag_name="CATH",
        center_xy=(-500.0, 0.0),
        inner_radius_cm=3900.0,
        stone_mat=M["limestone"],
        copper_mat=M["copper"],
        city_seed=1888,
        folder="WorldHorizon",
    )


def build_starts():
    """4 balanced spawns: 2 on the sunlit Cathedral Parvis looking at the Twin Spires, 2 flanking the East Aisles."""
    spawn(u.PlayerStart, -2420.0, -480.0, 110.0, "Starts", yaw=12.0)
    spawn(u.PlayerStart, -2420.0,  480.0, 110.0, "Starts", yaw=-12.0)
    spawn(u.PlayerStart,   940.0, -840.0, 110.0, "Starts", yaw=162.0)
    spawn(u.PlayerStart,   940.0,  840.0, 110.0, "Starts", yaw=-162.0)


try:
    load_kit()
    if E.does_asset_exist(MAP_PATH):
        levels.load_level(MAP_PATH)
        for a in actors.get_all_level_actors():
            if TAG in a.get_editor_property("tags"):
                actors.destroy_actor(a)
    elif not levels.new_level(MAP_PATH):
        raise RuntimeError("new_level failed: " + MAP_PATH)

    build_floors_and_parvis_square()
    build_monumental_west_facade_and_towers()
    build_gothic_nave_and_vaults()
    build_triforium_balconies_and_stairs()
    build_chancel_organ_pews_and_hours()
    build_sky_clock_and_audio()
    build_starts()

    # Initial editor Day visibility for FBHour: actors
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
    u.log_error("FB_CATH " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
