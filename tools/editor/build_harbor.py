# THE HARBOR WHARF & DIRIGIBLE MOORING DOCKS ("HARBOR QUAY" — Atlantic Maritime Port & Sky-Spire Biome).
#   L_TownHarborDay   day:   busy customs cargo crates pack the quay into crisp CQB lanes, moored steam
#                            cargo barge bridges the West boat slip, North Customs Arch OPEN, tethered
#                            brass-and-canvas trade airship moored high above the central Brass Spire!
#   L_TownHarborNight night: cargo barge pulls out into the dark harbor fog (opening Ember-Dash boat-slip
#                            jumps), cargo stacks clear for lantern-lit wharf sightlines, breachable customs
#                            barricade seals the North Customs Arch (3 sixgun shots smash it open), overhead
#                            iron crane catwalk links East & West Customs Warehouses to the Mooring Spire,
#                            Night Steam-Hoist Pneumatic Vents fire up, burning harbor barges & True-Earth stars!
#
# Built strictly to docs/MAP_LOGIC_BIBLE.md & docs/ASHGATE_BIOMES_AND_CULTURES.md:
#   - 100% scanned 4K world-aligned Megascans PBR materials via biome_kit.load_biome("harbor") (zero neon)
#   - Multi-tier verticality: Harbor Boat Slips (Z=-160) -> Timber Piers (Z=0) -> Spire/Warehouse Deck (Z=+360)
#   - Climbable central Brass Dirigible Mooring Spire reachable 3 ways + overhead moored dirigible airship
#   - Golden Crouch-Cover Band (100-108 cm bollards & crates, zero accidental 122-155 cm headglitches)
#   - Two 120 cm Suspended Crane-Cargo Slide-Under Cuts + four 45-degree Rusted-Iron Ricochet Bulkheads
#
# Run: .\tools\ue-harbor.ps1 [-Hours day,night]
import json
import math
import os
import sys
import traceback
import unreal as u

MAPS = "/Game/Firebird/Maps/"
MATS = "/Game/Firebird/Materials/Harbor"
TAG = u.Name("HB")
FIRMAMENT_JSON = "D:/TE-Code/ProductOS/GamesOS/engine/lila-foundation/data/firmament.json"

E = u.EditorAssetLibrary
L = u.MaterialEditingLibrary
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
shape = {n: u.load_asset("/Engine/BasicShapes/" + n) for n in ("Cube", "Cylinder", "Sphere", "Cone")}

HALF_X = 2200       # 44 m east-west maritime wharf & boat piers
HALF_Y = 1400       # 28 m north-south (North Customs Seawall +Y, South Timber Boat Piers -Y)
TIER = 360          # Warehouse loading galleries & central Mooring Spire deck
WATER_Z = -240      # Dark reflective harbor water level below piers
STAGE_Z = -165      # Low floating wooden boat-slip recovery landings (never instant cheap death!)

M = {}
SAL_PROPS = "/Game/Scene_Saloon/Assets/MS/3D/"
TUNNEL_PROPS = "/Game/UndergroundTunnel/Meshes/Props/"
PLANT_PROPS = "/Game/AbandonedPowerPlant/Assets/"


def log(msg):
    u.log("FB_HARBOR " + msg)


def setp(obj, key, val):
    try:
        obj.set_editor_property(key, val)
    except Exception as ex:
        log("WARN %s: %s" % (key, str(ex)[:100]))


def make_glow_mat(name, rgb, glow=7.5):
    path = MATS + "/" + name
    if E.does_asset_exist(path):
        m = u.load_asset(path)
        L.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(name, MATS, u.Material, u.MaterialFactoryNew())
    m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
    g = L.create_material_expression(m, u.MaterialExpressionConstant3Vector, -300, 120)
    g.set_editor_property("constant", u.LinearColor(rgb[0] * glow, rgb[1] * glow, rgb[2] * glow, 1.0))
    L.connect_material_property(g, "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    L.recompile_material(m)
    E.save_asset(path)
    return m


def init_materials():
    # Maritime Wharf & Dirigible Mooring Docks Cultural Biome (docs/ASHGATE_BIOMES_AND_CULTURES.md)
    # Loads canonical /Game/Firebird/Materials/Town/M_TW_* masters + Harbor 4K scanned PBR biome materials
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.modules.pop("biome_kit", None)
    import biome_kit
    M.update(biome_kit.load_biome("harbor"))
    M["lantern"] = make_glow_mat("M_HB_ShipLantern", (1.0, 0.70, 0.30), glow=7.5)
    M["beacon"] = make_glow_mat("M_HB_SpireBeacon", (1.0, 0.42, 0.12), glow=11.0)
    M["window_glow"] = make_glow_mat("M_HB_CustomsGlow", (1.0, 0.76, 0.42), glow=2.6)
    M["star"] = make_glow_mat("M_HB_Star", (0.96, 0.94, 0.88), glow=6.0)
    log("FB_STYLE_OK loaded Harbor Wharf & Mooring Spire biome PBR palette (M_TW_* + MI_BM_Harbor_*)")


def spawn(cls, x, y, z, folder, yaw=0.0, pitch=0.0, roll=0.0, tags=None):
    a = actors.spawn_actor_from_class(cls, u.Vector(x, y, z), u.Rotator(pitch=pitch, yaw=yaw, roll=roll))
    a.set_folder_path(folder)
    a.set_editor_property("tags", [TAG] + (tags or []))
    return a


def put_mesh(mesh, x, y, z, yaw=0.0, folder="Props", scale=(1.0, 1.0, 1.0), pitch=0.0, roll=0.0, mat=None, solid=False, hours=None):
    if not mesh:
        return None
    tags = []
    if hours:
        tags.append(u.Name("FBHour:" + hours))
    if not solid:
        tags.append(u.Name("FBNoCol"))
    a = actors.spawn_actor_from_object(mesh, u.Vector(x, y, z), u.Rotator(pitch=pitch, yaw=yaw, roll=roll))
    a.set_folder_path(folder)
    a.set_editor_property("tags", [TAG] + tags)
    a.set_actor_scale3d(u.Vector(*scale))
    c = a.static_mesh_component
    if mat:
        c.set_material(0, mat)
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a


def crate_prop(x, y, z=0.0, yaw=0.0, scale=(1.15, 1.15, 1.05), folder="Props", solid=True, hours=None, variant="01a"):
    path = TUNNEL_PROPS + "SM_WoodCrate" + variant
    if E.does_asset_exist(path):
        return put_mesh(u.load_asset(path), x, y, z, yaw=yaw, folder=folder, scale=scale, solid=solid, hours=hours)
    return box(x - 52, x + 52, y - 52, y + 52, z, z + 104, "deck", folder, solid=solid, hours=hours)


def sal_prop(name, x, y, z=0.0, yaw=0.0, folder="Props", scale=(1.0, 1.0, 1.0), solid=True, hours=None):
    path = SAL_PROPS + name + "/SM_" + name
    if E.does_asset_exist(path):
        return put_mesh(u.load_asset(path), x, y, z, yaw=yaw, folder=folder, scale=scale, solid=solid, hours=hours)
    return None


def box(x0, x1, y0, y1, z0, z1, mat="stone", folder="Harbor", solid=True, hours=None):
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    if sx < 1 or sy < 1 or sz < 1:
        return None
    tags = []
    if hours:
        tags.append(u.Name("FBHour:" + hours))
    if not solid:
        tags.append(u.Name("FBNoCol"))
    a = spawn(u.StaticMeshActor, (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5, folder, tags=tags)
    c = a.static_mesh_component
    c.set_static_mesh(shape["Cube"])
    c.set_material(0, M[mat])
    a.set_actor_scale3d(u.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a


def angled_box(cx, cy, z0, z1, sx, sy, yaw, mat="stone", folder="Harbor", solid=True, hours=None, pitch=0.0, roll=0.0):
    sz = abs(z1 - z0)
    if sx < 1 or sy < 1 or sz < 1:
        return None
    tags = []
    if hours:
        tags.append(u.Name("FBHour:" + hours))
    if not solid:
        tags.append(u.Name("FBNoCol"))
    a = spawn(u.StaticMeshActor, cx, cy, (z0 + z1) * 0.5, folder, yaw=yaw, pitch=pitch, roll=roll, tags=tags)
    c = a.static_mesh_component
    c.set_static_mesh(shape["Cube"])
    c.set_material(0, M[mat])
    a.set_actor_scale3d(u.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a


def cyl(x, y, z0, z1, r, mat="wood", folder="Harbor", solid=True, hours=None):
    tags = []
    if hours:
        tags.append(u.Name("FBHour:" + hours))
    if not solid:
        tags.append(u.Name("FBNoCol"))
    a = spawn(u.StaticMeshActor, x, y, (z0 + z1) * 0.5, folder, tags=tags)
    c = a.static_mesh_component
    c.set_static_mesh(shape["Cylinder"])
    c.set_material(0, M[mat])
    a.set_actor_scale3d(u.Vector((r * 2.0) / 100.0, (r * 2.0) / 100.0, abs(z1 - z0) / 100.0))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a


def stairs(x0, x1, y0, y1, z0, z1, axis="x", steps=10, mat="deck", folder="Stairs", hours=None):
    """Grounded maritime timber/iron staircase with solid stepped carriage underneath (zero floating steps!)."""
    dz = (z1 - z0) / float(steps)
    floor_bot = min(z0, z1) - 18.0
    for i in range(steps):
        t0, t1 = i / float(steps), (i + 1) / float(steps)
        top = z0 + (i + 1) * dz
        bot = max(floor_bot, top - 92.0)
        if axis == "x":
            box(x0 + (x1 - x0) * t0, x0 + (x1 - x0) * t1, y0, y1, bot, top, mat, folder, hours=hours)
        else:
            box(x0, x1, y0 + (y1 - y0) * t0, y0 + (y1 - y0) * t1, bot, top, mat, folder, hours=hours)
    # Grounded iron support struts under the tall end of elevated stairs
    hi_z = max(z0, z1)
    if hi_z - min(z0, z1) > 150.0:
        if axis == "x":
            hx = x0 if z0 > z1 else x1
            cyl(hx, y0 + 14, min(z0, z1), hi_z - 12, 10.0, "iron", folder, solid=False, hours=hours)
            cyl(hx, y1 - 14, min(z0, z1), hi_z - 12, 10.0, "iron", folder, solid=False, hours=hours)
        else:
            hy = y0 if z0 > z1 else y1
            cyl(x0 + 14, hy, min(z0, z1), hi_z - 12, 10.0, "iron", folder, solid=False, hours=hours)
            cyl(x1 - 14, hy, min(z0, z1), hi_z - 12, 10.0, "iron", folder, solid=False, hours=hours)


def runtime_gate(gate_id, from_d, to_d, stratum, vertical, style, x, y, z, yaw, width, height, shut=True, breachable=False, folder="Gates"):
    try:
        gate_cls = u.load_class(None, "/Script/Firebird.FBGate")
        if gate_cls:
            g = spawn(gate_cls, x, y, z, folder, yaw=yaw)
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
    except Exception as ex:
        log("WARN FBGate %s: %s" % (gate_id, str(ex)))
    return None


def launch_vent(x, y, z, vx, vy, vz, folder="Vents", hours=None):
    """Physical 1890s Steam-Hoist Pneumatic Launch Vent (AFBLaunchVent) launching up onto the Mooring Spire."""
    cyl(x, y, z - 4.0, z + 10.0, 88.0, "brass", folder, solid=False, hours=hours)
    cyl(x, y, z - 2.0, z + 6.0, 72.0, "iron", folder, solid=False, hours=hours)
    for d in (-42, -14, 14, 42):
        box(x - 64, x + 64, y + d - 4, y + d + 4, z + 5, z + 10, "brass", folder, solid=False, hours=hours)
    try:
        vent_cls = u.load_class(None, "/Script/Firebird.FBLaunchVent")
        if vent_cls:
            vtags = [u.Name("FBHour:" + hours)] if hours else []
            v = spawn(vent_cls, x, y, z + 26.0, folder, tags=vtags)
            setp(v, "launch_velocity", u.Vector(vx, vy, vz))
            return v
    except Exception as ex:
        log("WARN FBLaunchVent: " + str(ex))
    return None


def dock_lantern(x, y, z, night, intensity=48.0, radius=1380.0, folder="Lanterns", stand_z=0.0, always_lit=False):
    """1890s cast-iron harbor dock bollard lamppost + brass ship lantern (swaps Day/Night cleanly with H)."""
    if stand_z is not None and z > stand_z + 60.0:
        cyl(x, y, stand_z, z - 36.0, 10.0, "iron", folder, solid=False)
        cyl(x, y, stand_z, stand_z + 34.0, 22.0, "rust_iron", folder, solid=False)
    lmesh = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Lantern")
    if lmesh:
        if not always_lit:
            out_a = put_mesh(lmesh, x, y, z - 42.0, folder=folder, scale=(1.38, 1.38, 1.38), solid=False, hours="dawn,day")
            if out_a:
                for i, slot in enumerate(lmesh.static_materials):
                    if "Amber" in str(slot.material_slot_name) or "Glow" in str(slot.material_slot_name):
                        out_a.static_mesh_component.set_material(i, M["dark"])
            put_mesh(lmesh, x, y, z - 42.0, folder=folder, scale=(1.42, 1.42, 1.42), solid=False, hours="dusk,night")
        else:
            put_mesh(lmesh, x, y, z - 42.0, folder=folder, scale=(1.42, 1.42, 1.42), solid=False)
    else:
        for mk, hrs in (("trim", "dawn,day"), ("lantern", "dusk,night")):
            a = spawn(u.StaticMeshActor, x, y, z, folder, tags=[u.Name("FBHour:" + hrs), u.Name("FBNoCol")])
            a.static_mesh_component.set_static_mesh(shape["Sphere"])
            a.static_mesh_component.set_material(0, M[mk])
            a.set_actor_scale3d(u.Vector(0.32, 0.32, 0.38))
            a.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    p = spawn(u.PointLight, x, y, z + 6.0, folder, tags=[] if always_lit else [u.Name("FBLantern")])
    lc = p.point_light_component
    lc.set_intensity(intensity)
    lc.set_light_color(u.LinearColor(1.0, 0.68, 0.28))
    setp(lc, "attenuation_radius", radius)
    lc.set_visibility(night or always_lit)
    return p


def bollard(x, y, z=0.0, folder="Cover"):
    """Cast-iron maritime mooring bollard (104 cm Golden Crouch-Cover Band + brass cap ring!)."""
    cyl(x, y, z, z + 20, 38.0, "iron", folder, solid=True)
    cyl(x, y, z + 20, z + 96, 28.0, "rust_iron", folder, solid=True)
    cyl(x, y, z + 92, z + 106, 36.0, "brass", folder, solid=False)


def build_harbor_and_piers(night):
    """Dark reflective harbor water, North granite seawall quay, three timber boat piers & boat-slip recovery docks."""
    # Vast dark harbor sea floor & reflective water plane (Z = -240)
    box(-24000, 24000, -24000, 24000, WATER_Z - 140, WATER_Z - 80, "skyline", "Sea", solid=False)
    box(-24000, 24000, -24000, 24000, WATER_Z - 10, WATER_Z, "water", "Sea", solid=False)

    # North Granite Seawall Customs Quay (Y in [160..HALF_Y+240], X in [-HALF_X-240..HALF_X+240], Z = 0)
    box(-HALF_X - 240, HALF_X + 240, 160, HALF_Y + 240, WATER_Z - 80, 0, "floor", "Seawall")
    box(-HALF_X - 240, HALF_X + 240, 130, 185, WATER_Z - 40, 10, "cut", "Seawall")      # seawall granite coping lip

    # THREE HEAVY TARRED-TIMBER BOAT PIERS jutting South over open harbor water (Y in [-1360..+160], Z = 0):
    #   West Boat Pier:   X in [-2200..-940]
    #   Central Sky Pier: X in [-480..+480]  (carries the Brass Dirigible Mooring Spire!)
    #   East Boat Pier:   X in [+940..+2200]
    # Between them lie two 460 cm Boat Slips (clean jump / Dash water gaps with low wooden landing stages below!).
    for px0, px1 in ((-HALF_X - 100, -940), (-480, 480), (940, HALF_X + 100)):
        box(px0, px1, -HALF_Y, 165, -36, 0, "deck", "Piers")
        # Heavy creosote timber deck edge stringers & iron cleats
        box(px0, px0 + 28, -HALF_Y, 165, -48, 8, "wood", "Piers", solid=False)
        box(px1 - 28, px1, -HALF_Y, 165, -48, 8, "wood", "Piers", solid=False)
        # Tarred wooden dock pilings driven into harbor water beneath every pier corner & bay
        for py in range(-1300, 120, 380):
            cyl(px0 + 36, py, WATER_Z - 80, 56, 22.0, "wood", "Piers", solid=False)
            cyl(px1 - 36, py, WATER_Z - 80, 56, 22.0, "wood", "Piers", solid=False)

    # Low Floating Timber Boat-Slip Recovery Stages (Z = STAGE_Z = -165) + climb stairs back onto piers
    # Guarantees falling into a harbor slip is a thrilling low-flank detour, NEVER a frustrating trap!
    for sx_mid in (-710, 710):
        box(sx_mid - 225, sx_mid + 225, -1320, 150, STAGE_Z - 32, STAGE_Z, "wood", "BoatSlips")
        stairs(sx_mid - 110, sx_mid + 110, -240, 145, STAGE_Z, 0, axis="y", steps=7, mat="deck", folder="Stairs")
        stairs(sx_mid - 110, sx_mid + 110, -1040, -1340, STAGE_Z, 0, axis="y", steps=7, mat="deck", folder="Stairs")
    # South connecting crosswalk rim along Y = -1340..-1160 on outer slips? Leave slips OPEN at Night for Dash Jumps!
    # DAY-ONLY: Moored 1890s Steam Cargo Barge bridges West Slip (-940..-480) + Timber Gangway bridges East Slip (+480..+940)!
    # West Steam Cargo Barge (Day only — sails out at Night!)
    box(-950, -470, -960, -540, STAGE_Z, -18, "rust_iron", "HourDay", hours="dawn,day")
    box(-940, -480, -940, -560, -20, 4, "deck", "HourDay", hours="dawn,day")
    box(-790, -630, -860, -640, 4, 106, "wood", "HourDay", hours="dawn,day")            # 106 cm cargo hatch crouch cover!
    cyl(-710, -910, 4, 240, 26.0, "iron", "HourDay", solid=False, hours="dawn,day")     # steam funnel stack
    # East Timber Loading Gangway (Day only — retracts at Night!)
    box(470, 950, -860, -580, -24, 4, "deck", "HourDay", hours="dawn,day")
    box(470, 950, -868, -850, 4, 98, "wood", "HourDay", hours="dawn,day")
    # Permanent North Pier Timber Bridges spanning the two slips along Y = -160..+160 so all 3 piers always connect!
    for sx_b in (-710, 710):
        box(sx_b - 240, sx_b + 240, -150, 165, -34, 0, "deck", "Piers")

    # Cast-iron mooring bollards (106 cm Golden Crouch-Cover!) lining the boat piers
    for bx, by in ((-1160, -1020), (-1160, -340), (1160, -1020), (1160, -340), (-380, -1080), (380, -1080)):
        bollard(bx, by, 0.0, folder="Cover")


def build_customs_warehouses(night):
    """Two flanking 1890s Salt-Weathered Red-Brick Customs Warehouses (3-Exit Power Buildings + Loading Galleries).
    West Warehouse: X in [-1320..-620], Y in [460..980]
    East Warehouse: X in [+620..+1320], Y in [460..980]"""
    for side in (-1, 1):
        x0, x1 = (620, 1320) if side > 0 else (-1320, -620)
        mid_x = (x0 + x1) * 0.5
        y0, y1 = 460, 980
        yc = (y0 + y1) * 0.5

        # South wharf-facing wall (Y=460): wide 260 cm cargo bay door + upper 2nd-story crane loading opening
        box(x0, mid_x - 130, y0, y0 + 44, 0, TIER, "brick", "Warehouses")
        box(mid_x + 130, x1, y0, y0 + 44, 0, TIER, "brick", "Warehouses")
        box(mid_x - 130, mid_x + 130, y0, y0 + 44, 275, TIER, "brick", "Warehouses")
        box(x0, mid_x - 190, y0, y0 + 44, TIER, TIER * 2, "brick", "Warehouses")
        box(mid_x + 190, x1, y0, y0 + 44, TIER, TIER * 2, "brick", "Warehouses")
        box(mid_x - 190, mid_x + 190, y0, y0 + 44, TIER, TIER + 102, "rust_iron", "Warehouses")   # 102 cm crouch rail!
        box(mid_x - 190, mid_x + 190, y0, y0 + 44, TIER + 280, TIER * 2, "brick", "Warehouses")

        # North street-facing wall (Y=980): rear exit #2 (offset asymmetrically!) + backlit cargo windows
        rd0, rd1 = (mid_x - 180, mid_x + 40) if side > 0 else (mid_x - 40, mid_x + 180)
        box(x0, rd0, y1 - 44, y1, 0, TIER, "brick", "Warehouses")
        box(rd1, x1, y1 - 44, y1, 0, TIER, "brick", "Warehouses")
        box(rd0, rd1, y1 - 44, y1, 270, TIER, "brick", "Warehouses")
        box(x0, x1, y1 - 44, y1, TIER, TIER * 2, "brick", "Warehouses")
        for wx in (mid_x - 160, mid_x, mid_x + 160):
            box(wx - 48, wx + 48, y1 - 48, y1 - 42, TIER + 105, TIER + 245, "window_glow", "Warehouses", solid=False)

        # Inner wall (facing central Customs Arch at X = +/-620): exit #3 + upper doorway onto Spire Catwalk!
        ix = x0 if side > 0 else x1
        ix0, ix1 = (ix, ix + 44) if side > 0 else (ix - 44, ix)
        box(ix0, ix1, y0, yc - 120, 0, TIER * 2, "brick", "Warehouses")
        box(ix0, ix1, yc + 120, y1, 0, TIER * 2, "brick", "Warehouses")
        box(ix0, ix1, yc - 120, yc + 120, 270, TIER + 10, "brick", "Warehouses")
        box(ix0, ix1, yc - 120, yc + 120, TIER + 275, TIER * 2, "brick", "Warehouses")

        # Outer wall (facing Spawn Pier at X = +/-1320): solid ground + upper stair landing door
        ox = x1 if side > 0 else x0
        ox0, ox1 = (ox - 44, ox) if side > 0 else (ox, ox + 44)
        box(ox0, ox1, y0, y1, 0, TIER, "brick", "Warehouses")
        box(ox0, ox1, y0, yc - 110, TIER, TIER * 2, "brick", "Warehouses")
        box(ox0, ox1, yc + 110, y1, TIER, TIER * 2, "brick", "Warehouses")
        box(ox0, ox1, yc - 110, yc + 110, TIER + 270, TIER * 2, "brick", "Warehouses")

        # 2nd-story timber warehouse floor + dark slate pitched roof + riveted iron corner pilasters
        box(x0, x1, y0, y1, TIER - 24, TIER, "deck", "Warehouses")
        for rx_p in (x0, x1):
            for ry_p in (y0, y1):
                box(rx_p - 18, rx_p + 18, ry_p - 18, ry_p + 18, 0, TIER * 2 + 16, "rust_iron", "Warehouses", solid=False)
        box(x0 - 28, x1 + 28, y0 - 28, y1 + 28, TIER * 2, TIER * 2 + 28, "rust_iron", "Warehouses", solid=False)
        # Pitched slate roof
        roof_z = TIER * 2 + 28
        for s_r in (-1, 1):
            angled_box(mid_x, yc + s_r * 145.0, roof_z + 30, roof_z + 52, (x1 - x0) + 70, 340, 0.0, "roof", "Warehouses", solid=False, roll=s_r * 24.0)
        box(x0 - 34, x1 + 34, yc - 12, yc + 12, roof_z + 100, roof_z + 126, "brass", "Warehouses", solid=False)

        # Outer iron stair landing + stairs down to Spawn Quay (Way Up #1)
        lx0, lx1 = (x1, x1 + 170) if side > 0 else (x0 - 170, x0)
        box(lx0, lx1, yc - 140, yc + 140, TIER - 22, TIER, "rust_iron", "Warehouses")
        if side > 0:
            stairs(x1 + 170, x1 + 490, yc - 110, yc + 110, TIER, 0, axis="x", steps=10, mat="deck", folder="Stairs")
        else:
            stairs(x0 - 170, x0 - 490, yc - 110, yc + 110, TIER, 0, axis="x", steps=10, mat="deck", folder="Stairs")

        # South Wharf-Facing External Loading Balcony + Stairs down to Quay (Way Up #2!)
        box(x0 + 40, x1 - 40, y0 - 165, y0, TIER - 20, TIER, "deck", "Warehouses")
        box(x0 + 40, x1 - 40, y0 - 165, y0 - 148, TIER, TIER + 102, "rust_iron", "Warehouses")
        if side > 0:
            stairs(x1 - 40, x1 + 260, y0 - 160, y0 - 20, TIER, 0, axis="x", steps=10, mat="deck", folder="Stairs")
        else:
            stairs(x0 + 40, x0 - 260, y0 - 160, y0 - 20, TIER, 0, axis="x", steps=10, mat="deck", folder="Stairs")

        # Backlit interior warehouse lantern + exterior wharf brass dock lamps
        dock_lantern(mid_x, yc, TIER + 245, night, intensity=42.0, radius=820.0, folder="Lanterns", stand_z=None, always_lit=True)
        dock_lantern(mid_x, y0 - 190, 260, night, intensity=50.0, radius=1360.0, folder="Lanterns", stand_z=0.0)


def build_mooring_spire_and_airship(night):
    """THE CENTERPIECE: Climbable Brass & Riveted-Iron Dirigible Mooring Spire + Overhead Tethered Trade Airship!"""
    cx, cy = 0.0, -240.0

    # 1) Ground Winch Pier Base (15-degree rotated riveted-iron winch block: breaks straight East<->West pier snipes!)
    angled_box(cx, cy, 0, 32, 340, 340, 15.0, "cut", "MooringSpire")
    angled_box(cx, cy, 32, 260, 236, 236, 15.0, "rust_iron", "MooringSpire")
    angled_box(cx, cy, 220, 264, 256, 256, 15.0, "brass", "MooringSpire", solid=False)
    # 4 corner steel-truss legs carrying the climbable Mooring Deck (Z = TIER = 360)
    for dx in (-240, 240):
        for dy in (-240, 240):
            cyl(cx + dx, cy + dy, 0, TIER, 20.0, "iron", "MooringSpire", solid=True)
            cyl(cx + dx, cy + dy, TIER - 26, TIER + 12, 28.0, "brass", "MooringSpire", solid=False)

    # 2) CLIMBABLE MOORING DECK (Z = TIER = 360, X in [-270..+270], Y in [-510..+30])
    box(cx - 270, cx + 270, cy - 270, cy + 270, TIER - 24, TIER, "rust_iron", "MooringSpire")
    # 104 cm Brass-and-Iron Crouch Balustrades on East & West edges (North & South open for stairs!)
    for sx in (-260, 260):
        box(sx - 12, sx + 12, cy - 260, cy + 260, TIER, TIER + 94, "rust_iron", "MooringSpire")
        box(sx - 16, sx + 16, cy - 264, cy + 264, TIER + 92, TIER + 106, "brass", "MooringSpire", solid=False)
    # Central Brass Mooring Mast Shaft rising through the deck (blocks straight 2nd-story snipes between warehouses!)
    cyl(cx, cy, TIER, TIER + 280, 96.0, "rust_iron", "MooringSpire", solid=True)
    cyl(cx, cy, TIER + 260, 1260, 62.0, "iron", "MooringSpire", solid=False)
    for rz in (TIER + 270, 780, 1020, 1240):
        cyl(cx, cy, rz - 18, rz + 18, 104.0, "brass", "MooringSpire", solid=False)
    # Crowning Brass Dirigible Docking Cone & Glowing Amber Harbor Beacon at Z = 1260..1460!
    cyl(cx, cy, 1260, 1410, 118.0, "brass", "MooringSpire", solid=False)
    bc = spawn(u.StaticMeshActor, cx, cy, 1455.0, "MooringSpire", tags=[u.Name("FBNoCol")])
    bc.static_mesh_component.set_static_mesh(shape["Sphere"])
    bc.static_mesh_component.set_material(0, M["beacon"])
    bc.set_actor_scale3d(u.Vector(1.25, 1.25, 1.25))
    bc.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    cyl(cx, cy, 1480, 1680, 16.0, "brass", "MooringSpire", solid=False)

    # 3) TWO PERMANENT STAIRCASES climbing onto the Mooring Deck (North & South -> never campable!)
    stairs(cx - 115, cx + 115, cy + 270, cy + 590, TIER, 0, axis="y", steps=10, mat="deck", folder="Stairs")
    stairs(cx - 115, cx + 115, cy - 270, cy - 590, TIER, 0, axis="y", steps=10, mat="deck", folder="Stairs")

    # 4) OVERHEAD TETHERED 1890s TRADE AIRSHIP moored right to the Brass Spire (framed cleanly in harbor skyline!)
    ax, ay, az = 680.0, -180.0, 1440.0
    hull = spawn(u.StaticMeshActor, ax, ay, az, "SkyAirship", yaw=0.0, tags=[u.Name("FBNoCol")])
    hull.static_mesh_component.set_static_mesh(shape["Sphere"])
    hull.static_mesh_component.set_material(0, M["canvas"])
    hull.set_actor_scale3d(u.Vector(18.5, 6.8, 6.4))
    hull.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    # Brass hull hoops & docking nose cap tethered straight into the Mooring Spire crown!
    for hx_off, hr in ((-720, 220), (-360, 320), (0, 345), (360, 315), (700, 210)):
        hp = spawn(u.StaticMeshActor, ax + hx_off, ay, az, "SkyAirship", pitch=90.0, yaw=0.0, tags=[u.Name("FBNoCol")])
        hp.static_mesh_component.set_static_mesh(shape["Cylinder"])
        hp.static_mesh_component.set_material(0, M["brass"])
        hp.set_actor_scale3d(u.Vector(hr * 2.0 / 100.0, hr * 2.0 / 100.0, 0.24))
        hp.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    # Suspended wooden-and-brass gondola with warm lit cabin portholes slung underneath the hull!
    box(ax - 280, ax + 280, ay - 95, ay + 95, az - 410, az - 300, "rust_iron", "SkyAirship", solid=False)
    box(ax - 290, ax + 290, ay - 102, ay + 102, az - 318, az - 296, "brass", "SkyAirship", solid=False)
    for gx_w in (-180, -60, 60, 180):
        box(ax + gx_w - 28, ax + gx_w + 28, ay - 104, ay + 104, az - 385, az - 332, "window_glow", "SkyAirship", solid=False)
    # Mooring tether beam linking Spire docking cone (0, -240, 1410) directly to Airship Nose (-180, -180, 1435)!
    angled_box(-110.0, -210.0, 1405, 1438, 280, 22, 12.0, "iron", "SkyAirship", solid=False)

    # 5) NORTH CUSTOMS ARCH (X=0, Y=720) + BREACHABLE NIGHT BARRICADE (gate_harbor_mid_breach)
    # Spans between West Warehouse (-620) and East Warehouse (+620) with a central 280 cm customs gate!
    box(-620, -140, 690, 750, 0, 340, "brick", "CustomsArch")
    box(140, 620, 690, 750, 0, 340, "brick", "CustomsArch")
    box(-620, 620, 685, 755, 290, 360, "rust_iron", "CustomsArch")
    runtime_gate("gate_harbor_mid_breach", "harbor_quay", "harbor_quay", 0, False, "barricade",
                 0.0, 720.0, 0.0, 90.0, 280.0, 285.0, shut=night, breachable=True, folder="Gates")


def build_cover_cuts_and_hours(night):
    """Customs cargo cover, 120 cm Slide-Under Cargo Frames, 45-deg Ricochet Bulkheads & Day/Night swaps."""
    # 1) TWO 120 cm SUSPENDED CARGO-CRATE SLIDE-UNDER CUTS between Customs Warehouses & Wharf Edge!
    for sx in (-620, 620):
        box(sx - 20, sx + 20, 165, 190, 0, 235, "rust_iron", "SlideCuts")
        box(sx - 20, sx + 20, 430, 455, 0, 235, "rust_iron", "SlideCuts")
        box(sx - 26, sx + 26, 165, 455, 120, 182, "wood", "SlideCuts")
        box(sx - 30, sx + 30, 165, 455, 120, 132, "brass", "SlideCuts", solid=False)

    # 2) FOUR 45-DEGREE RUSTED-IRON & BRASS RICOCHET BANK BULKHEADS at the wide East/West wharf corners!
    for bx_r, by_r, byaw in ((-1520, 420, -45.0), (1520, 420, 45.0), (-1520, -480, 45.0), (1520, -480, -45.0)):
        angled_box(bx_r, by_r, 0, 235, 122, 36, byaw, "rust_iron", "Ricochet")
        angled_box(bx_r, by_r, 85, 195, 108, 42, byaw, "brass", "Ricochet", solid=False)

    # 3) PERMANENT WHARF CROUCH COVER (104 cm angled cargo crate & cask clusters)
    for cx_c, cy_c, yaw_c in ((-1280, -180, 16.0), (1280, -180, -16.0), (-360, 420, -14.0), (360, 420, 14.0)):
        angled_box(cx_c, cy_c, 0, 96, 168, 56, yaw_c, "wood", "Cover")
        angled_box(cx_c, cy_c, 94, 106, 178, 64, yaw_c, "brass", "Cover", solid=False)

    # 4) WARM HARBOR DOCK LANTERNS every 11-12 m across piers & seawall (glowing reflections on harbor water!)
    for lx, ly in ((-1450, 120), (-420, 120), (420, 120), (1450, 120),
                   (-1180, -720), (0, -980), (1180, -720), (0, 1080)):
        dock_lantern(lx, ly, 260, night, intensity=50.0, radius=1380.0, folder="Lanterns", stand_z=0.0)

    # -------------------- LIVE HOUR PIECES (DAY vs NIGHT GAMEPLAY INVERSION) --------------------
    # DAY: Bustling Customs Cargo Stacks pack the central quay & outer piers into tight CQB lanes!
    for sx, sy, yaw_s in ((-1060, 180, 12.0), (1060, 180, -12.0), (-260, -820, 18.0), (260, -820, -18.0), (-1560, -880, 8.0), (1560, -880, -8.0)):
        crate_prop(sx - 46, sy, 0.0, yaw=yaw_s, scale=(1.15, 1.15, 1.04), folder="HourDay", solid=True, hours="dawn,day", variant="01a")
        sal_prop("His_Med_Storage_Barrel_Wood_Worn_01", sx + 64, sy + 12, 0.0, yaw=yaw_s + 35.0, folder="HourDay", scale=(1.12, 1.12, 1.12), solid=True, hours="dawn,day")

    # NIGHT:
    # 1) Overhead Riveted-Iron Crane Catwalks (Z = TIER = 360) swing out to connect BOTH Customs Warehouses directly to the Mooring Spire!
    box(-620, -270, -120, 40, TIER - 18, TIER, "rust_iron", "HourNight", hours="night")
    box(270, 620, -120, 40, TIER - 18, TIER, "rust_iron", "HourNight", hours="night")
    box(-620, -500, 40, 460, TIER - 18, TIER, "rust_iron", "HourNight", hours="night")
    box(500, 620, 40, 460, TIER - 18, TIER, "rust_iron", "HourNight", hours="night")
    # 2) Two Night Steam-Hoist Pneumatic Launch Vents (AFBLaunchVent) firing from outer pier lips straight onto the Mooring Spire deck!
    launch_vent(-710, -20, 0.0, 440.0, -180.0, 1140.0, folder="HourNight", hours="night")
    launch_vent(710, -20, 0.0, -440.0, -180.0, 1140.0, folder="HourNight", hours="night")
    # 3) Burning Harbor Fire Braziers & Niagara Flames reflecting on the dark water & wet pier planks!
    fire_ns = u.load_asset("/Game/Vefects/Free_Fire/Shared/Particles/NS_Fire_Medium")
    for fx, fy, fz in ((0.0, -240.0, TIER + 6.0), (-1180.0, -960.0, 8.0), (1180.0, -960.0, 8.0)):
        if fire_ns:
            fa = actors.spawn_actor_from_object(fire_ns, u.Vector(fx, fy, fz), u.Rotator())
            fa.set_folder_path("HourNight")
            fa.set_editor_property("tags", [TAG, u.Name("FBHour:dusk,night"), u.Name("FBNoCol")])
            fa.set_actor_scale3d(u.Vector(1.25, 1.25, 1.25))
        fl = spawn(u.PointLight, fx, fy, fz + 88.0, "HourNight", tags=[u.Name("FBHour:dusk,night"), u.Name("FBNoCol")])
        fl.point_light_component.set_intensity(82.0)
        fl.point_light_component.set_light_color(u.LinearColor(1.0, 0.48, 0.14))
        setp(fl.point_light_component, "attenuation_radius", 1750.0)


def build_perimeter_and_skyline():
    """North Customs Seawall Gate + distant Ashgate Great Dome & Harbor Lighthouse / Cargo Ships on the horizon."""
    # North perimeter customs wall with central see-through iron portcullis gate into the city!
    box(-HALF_X, -420, HALF_Y - 44, HALF_Y + 44, 0, 480, "brick", "Perimeter")
    box(420, HALF_X, HALF_Y - 44, HALF_Y + 44, 0, 480, "brick", "Perimeter")
    box(-420, 420, HALF_Y - 28, HALF_Y + 28, 0, 110, "rust_iron", "Perimeter")
    box(-420, 420, HALF_Y - 22, HALF_Y + 22, 380, 480, "brick", "Perimeter")
    for gx in range(-360, 361, 90):
        box(gx - 10, gx + 10, HALF_Y - 16, HALF_Y + 16, 110, 380, "iron", "Perimeter")
    # East & West brick wharf boundary walls
    for sx in (-HALF_X, HALF_X):
        box(sx - 44, sx + 44, -HALF_Y, HALF_Y, 0, 480, "brick", "Perimeter")
    # Low harbor timber safety edge bumper along South open water edge (Y = -HALF_Y)
    box(-HALF_X, HALF_X, -HALF_Y - 36, -HALF_Y, WATER_Z, 260, "wood", "Perimeter", solid=True)

    # Distant Universal City Skyline behind the North Customs Gate:
    # Ashgate's Great Copper Dome & Bell Tower rising over the harbor warehouses!
    box(3400, 5200, 3200, 5200, -400, 1550, "skyline", "Skyline", solid=False)
    cyl(4300, 4200, 1550, 2320, 920, "skyline", "Skyline", solid=False)
    cyl(4300, 4200, 2320, 3160, 880, "copper", "Skyline", solid=False)
    # Harbor Stone Lighthouse out on the South-West breakwater
    cyl(-5400, -4200, WATER_Z - 60, 1450, 220.0, "stone", "Skyline", solid=False)
    cyl(-5400, -4200, 1450, 1680, 175.0, "beacon", "Skyline", solid=False)
    cyl(-5400, -4200, 1680, 1980, 210.0, "copper", "Skyline", solid=False)


def build_sky_and_realm_actor(night):
    """Calibrated physical lighting + live True-Earth AFBRealmSkyActor & AFBAshgateWorld."""
    s = spawn(u.DirectionalLight, 0, 0, 2400, "Lights", yaw=-34.0 if not night else 150.0, pitch=-36.0 if not night else -24.0)
    lc = s.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_intensity(9.0 if not night else 0.55)
    lc.set_light_color(u.LinearColor(1.0, 0.84, 0.64) if not night else u.LinearColor(0.45, 0.60, 1.0))
    setp(lc, "atmosphere_sun_light", True)

    sky = spawn(u.SkyAtmosphere, 0, 0, 0, "Lights").get_component_by_class(u.SkyAtmosphereComponent)
    setp(sky, "sky_luminance_factor", u.LinearColor(1.0, 1.0, 1.0) if not night else u.LinearColor(0.02, 0.03, 0.06))

    sl = spawn(u.SkyLight, 0, 0, 1600, "Lights").light_component
    sl.set_mobility(u.ComponentMobility.MOVABLE)
    setp(sl, "real_time_capture", True)
    sl.set_intensity(4.6 if not night else 1.15)

    fog = spawn(u.ExponentialHeightFog, 0, 0, 100, "Lights").component
    setp(fog, "fog_density", 0.006 if not night else 0.019)
    setp(fog, "fog_height_falloff", 0.08)
    setp(fog, "fog_inscattering_luminance", u.LinearColor(0.26, 0.28, 0.30) if not night else u.LinearColor(0.05, 0.04, 0.05))

    pp = spawn(u.PostProcessVolume, 0, 0, 0, "Lights")
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for k, v in (
        ("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL),
        ("auto_exposure_apply_physical_camera_exposure", False),
        ("auto_exposure_bias", 1.1 if not night else 1.85),
        ("bloom_intensity", 0.5),
        ("vignette_intensity", 0.35),
        ("color_saturation", u.Vector4(1.1, 1.1, 1.1, 1.0)),
        ("color_contrast", u.Vector4(1.06, 1.06, 1.06, 1.0)),
        ("local_exposure_shadow_contrast_scale", 0.75),
        ("local_exposure_highlight_contrast_scale", 0.85),
    ):
        setp(st, "override_" + k, True)
        setp(st, k, v)
    pp.set_editor_property("settings", st)

    if night and os.path.exists(FIRMAMENT_JSON):
        try:
            firm = json.load(open(FIRMAMENT_JSON, "r", encoding="utf-8"))
            r = 26000.0
            for ra, dec, mag in firm.get("stars", [])[:90]:
                if dec < 8.0 or mag > 2.6:
                    continue
                alt = math.radians(max(10.0, min(84.0, dec)))
                az = math.radians(ra)
                st_a = spawn(u.StaticMeshActor, r * math.cos(alt) * math.sin(az), r * math.cos(alt) * math.cos(az), r * math.sin(alt), "VaultPreview", tags=[u.Name("FBHour:night"), u.Name("FBNoCol")])
                sc = st_a.static_mesh_component
                sc.set_static_mesh(shape["Sphere"])
                sc.set_material(0, M["star"])
                s_sz = max(0.8, 2.5 - mag * 0.45)
                st_a.set_actor_scale3d(u.Vector(s_sz, s_sz, s_sz))
                sc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
                sc.set_cast_shadow(False)
        except Exception as ex:
            log("WARN star preview: " + str(ex))

    try:
        sky_cls = u.load_class(None, "/Script/Firebird.FBRealmSkyActor")
        if sky_cls:
            ra = spawn(sky_cls, 0, 0, 0, "Lights")
            setp(ra, "dome_id", u.Name("realm"))
            setp(ra, "unix_time", 1782108000.0 if night else 1782072000.0)
            log("placed live FBRealmSkyActor (%s)" % ("night" if night else "day"))
    except Exception as ex:
        log("WARN FBRealmSkyActor: " + str(ex))
    try:
        world_cls = u.load_class(None, "/Script/Firebird.FBAshgateWorld")
        if world_cls:
            aw = spawn(world_cls, 0, 0, 0, "Gates")
            setp(aw, "active_slice_id", u.Name("harbor_quay_night" if night else "harbor_quay_day"))
            setp(aw, "active_hour", u.Name("night" if night else "day"))
            log("placed live FBAshgateWorld (%s)" % ("night" if night else "day"))
    except Exception as ex:
        log("WARN FBAshgateWorld: " + str(ex))


def build_starts():
    """Riveted-iron & brick customs cargo privacy screens + 4 opposing wharf starts (zero spawn-to-spawn LOS)."""
    for s in (-1, 1):
        px = s * 1720
        box(px - 24, px + 24, -460, 460, 0, 240, "brick", "Starts")
        box(px - 30, px + 30, -470, 470, 232, 254, "rust_iron", "Starts", solid=False)
    spawn(u.PlayerStart, 1960, -220, 110, "Starts", yaw=180.0)
    spawn(u.PlayerStart, -1960, 220, 110, "Starts", yaw=0.0)
    spawn(u.PlayerStart, 1960, 220, 110, "Starts", yaw=180.0)
    spawn(u.PlayerStart, -1960, -220, 110, "Starts", yaw=0.0)


def build_fire_pilot_and_treaty():
    """Node 6 Fire & Rebuilding Pilot (FBState:harbor_west_customs) + Node 7 Shootable Treaty Lantern.
    Seals West Customs South bay during burning while keeping North street door, East inner door & 2 stairs open."""
    import biome_kit
    import fire_kit
    fm = biome_kit.load_fire_materials()
    node = "harbor_west_customs"

    def fk_box(cx, cy, cz, sx, sy, sz, mat_obj, yaw=0.0, col=True):
        if sx < 1 or sy < 1 or sz < 1:
            return None
        tags = [] if col else [u.Name("FBNoCol")]
        a = spawn(u.StaticMeshActor, cx, cy, cz, "FirePilot", yaw=yaw, tags=tags)
        c = a.static_mesh_component
        c.set_static_mesh(shape["Cube"])
        if mat_obj is not None:
            c.set_material(0, mat_obj)
        a.set_actor_scale3d(u.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
        if not col:
            c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        return a

    def fk_light(x, y, z, intensity=10000.0, radius=900.0, color=(1.0, 0.55, 0.2)):
        lt = spawn(u.PointLight, x, y, z, "FirePilot")
        if lt is not None:
            lc = lt.point_light_component
            lc.set_intensity(float(intensity) / 180.0)
            setp(lc, "attenuation_radius", float(radius))
            lc.set_light_color(u.LinearColor(color[0], color[1], color[2]))
            setp(lc, "cast_shadows", False)
        return lt

    # West Customs Warehouse South Cargo Bay (X=-970, Y=460, yaw=180 faces South onto wharf!)
    fire_kit.spawn_fire_curtain(fk_box, fk_light, node, -970.0, 460.0, 0.0, width=250.0, height=260.0, yaw=180.0, fire_mats=fm)
    fire_kit.spawn_scorch_v_clue(fk_box, node, -1180.0, 456.0, 0.0, yaw=180.0, phases="charred", fire_mats=fm)
    fire_kit.spawn_pried_bell_niche(fk_box, node, -760.0, 456.0, 0.0, yaw=180.0, phases="charred,rebuilt_plain", fire_mats=fm)
    fire_kit.spawn_collapsed_timber_ramp(fk_box, node, -970.0, 60.0, 0.0, -970.0, 290.0, TIER - 12.0, width=160.0, phases="charred", fire_mats=fm)
    fire_kit.spawn_rebuilt_plain_scaffold(fk_box, node, -970.0, 444.0, 0.0, length=420.0, height=340.0, yaw=180.0, fire_mats=fm)
    fire_kit.spawn_restored_guild_kit(fk_box, fk_light, node, -970.0, 452.0, 0.0, width=265.0, height=300.0, yaw=180.0, fire_mats=fm)
    # Shootable Treaty Lantern hanging right beneath the central Customs Arch!
    fire_kit.spawn_treaty_lantern(fk_box, fk_light, 0.0, 680.0, 275.0, fire_mats=fm)
    log("placed 5-phase FBState:%s pilot + FBTreatyLantern" % node)


def build_one(hour, map_name):
    night = (hour == "night")
    path = MAPS + map_name
    if E.does_asset_exist(path):
        levels.load_level(path)
        for a in actors.get_all_level_actors():
            if TAG in a.get_editor_property("tags"):
                actors.destroy_actor(a)
    elif not levels.new_level(path):
        raise RuntimeError("new_level failed: " + path)

    build_harbor_and_piers(night)
    build_customs_warehouses(night)
    build_fire_pilot_and_treaty()
    build_mooring_spire_and_airship(night)
    build_cover_cuts_and_hours(night)
    build_perimeter_and_skyline()
    build_sky_and_realm_actor(night)
    build_starts()

    want_h = "night" if night else "day"
    for a in actors.get_all_level_actors():
        ok = True
        has_dyn = False
        for tg in a.get_editor_property("tags"):
            ts = str(tg)
            if ts.startswith("FBHour:"):
                has_dyn = True
                if want_h not in [p.strip() for p in ts[7:].split(",")]:
                    ok = False
            elif ts.startswith("FBState:"):
                has_dyn = True
                parts = ts.split(":", 2)
                if len(parts) == 3 and "intact" not in [p.strip().lower() for p in parts[2].split(",")]:
                    ok = False
        if has_dyn:
            a.set_actor_hidden_in_game(not ok)
            a.set_is_temporarily_hidden_in_editor(not ok)
            if isinstance(a, u.PointLight):
                a.point_light_component.set_visibility(ok)
            if not ok:
                a.set_actor_enable_collision(False)

    if not levels.save_current_level():
        raise RuntimeError("save failed: " + path)
    log("saved %s (%d actors)" % (path, len(actors.get_all_level_actors())))


try:
    init_materials()
    want = [h.strip() for h in os.environ.get("FB_HARBOR", "day,night").split(",") if h.strip()]
    for hour, name in (("day", "L_TownHarborDay"), ("night", "L_TownHarborNight")):
        if hour in want:
            build_one(hour, name)
    log("DONE")
except Exception:
    u.log_error("FB_HARBOR " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
