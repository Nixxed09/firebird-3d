# The Drill Yard, part 1: THE RUN (docs/TRAINING_COURSE.md). A Gauntlet-style line through every move and gun.
# Gray box. Sizes from docs/MOVEMENT_REACH.md; the movement is locked, the course fits it.
# Run: .\tools\ue-training.ps1
import json
import math
import os
import sys
import traceback
import unreal as u

MAPS = "/Game/Firebird/Maps/"
MATS = "/Game/Firebird/Materials/TwinYards"   # shares the Twin Yards gray-box materials
TAG = u.Name("TR")
FIRMAMENT_JSON = "D:/TE-Code/ProductOS/GamesOS/engine/lila-foundation/data/firmament.json"

E = u.EditorAssetLibrary
L = u.MaterialEditingLibrary
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
shape = {n: u.load_asset("/Engine/BasicShapes/" + n) for n in ("Cube", "Cylinder", "Sphere")}

BAY = 350
TIER = 401
LANE = 225          # half of a 450 lane: room to side-dash (MOVEMENT_REACH.md)
WALL = 320          # lane walls: well over 160, so nobody climbs out
UP = 105            # ledge height: a jump reaches 131
PIT = -300          # pits: fall in, climb the stairs out (the slow way round)

M = {}


def log(msg):
    u.log("FB_TRAIN " + msg)


def setp(obj, key, val):
    try:
        obj.set_editor_property(key, val)
    except Exception as ex:
        log("WARN %s: %s" % (key, str(ex)[:100]))


def make_mat(name, rgb, rough=0.78, metal=0.0, glow=0.0):
    path = MATS + "/" + name
    if E.does_asset_exist(path):
        m = u.load_asset(path)
        L.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(name, MATS, u.Material, u.MaterialFactoryNew())
    col = L.create_material_expression(m, u.MaterialExpressionConstant3Vector, -300, 0)
    col.set_editor_property("constant", u.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    if glow > 0.0:
        m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
        g = L.create_material_expression(m, u.MaterialExpressionConstant3Vector, -300, 120)
        g.set_editor_property("constant", u.LinearColor(rgb[0] * glow, rgb[1] * glow, rgb[2] * glow, 1.0))
        L.connect_material_property(g, "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        L.connect_material_property(col, "", u.MaterialProperty.MP_BASE_COLOR)
        r = L.create_material_expression(m, u.MaterialExpressionConstant, -300, 140)
        r.set_editor_property("r", rough)
        L.connect_material_property(r, "", u.MaterialProperty.MP_ROUGHNESS)
        if metal > 0.0:
            me = L.create_material_expression(m, u.MaterialExpressionConstant, -300, 240)
            me.set_editor_property("r", metal)
            L.connect_material_property(me, "", u.MaterialProperty.MP_METALLIC)
    L.recompile_material(m)
    E.save_asset(path)
    return m


def init_materials():
    M["stone"] = make_mat("M_TY_Stone", (0.62, 0.56, 0.46), rough=0.82)
    M["floor"] = make_mat("M_TY_Floor", (0.48, 0.44, 0.37), rough=0.88)
    M["trim"] = make_mat("M_TY_Trim", (0.72, 0.65, 0.52), rough=0.72)
    M["wood"] = make_mat("M_TY_Wood", (0.34, 0.22, 0.12), rough=0.85)
    M["cloth"] = make_mat("M_TY_Cloth", (0.64, 0.34, 0.16), rough=0.92)
    M["copper"] = make_mat("M_TY_Copper", (0.24, 0.42, 0.36), rough=0.45, metal=0.65)
    M["iron"] = make_mat("M_TY_Iron", (0.14, 0.14, 0.15), rough=0.55, metal=0.80)
    M["cellar"] = make_mat("M_TY_Cellar", (0.30, 0.28, 0.25), rough=0.90)
    M["skyline"] = make_mat("M_TY_Skyline", (0.44, 0.40, 0.34), rough=0.90)
    M["lantern"] = make_mat("M_TY_Lantern", (1.0, 0.76, 0.36), glow=7.5)
    M["fire"] = make_mat("M_TY_Fire", (1.0, 0.48, 0.12), glow=11.0)
    M["star"] = make_mat("M_TY_Star", (0.96, 0.94, 0.88), glow=6.0)


def spawn(cls, x, y, z, folder, yaw=0.0, pitch=0.0, tags=None):
    a = actors.spawn_actor_from_class(cls, u.Vector(x, y, z), u.Rotator(pitch=pitch, yaw=yaw, roll=0.0))
    a.set_folder_path(folder)
    a.set_editor_property("tags", [TAG] + (tags or []))
    return a


def box(x0, x1, y0, y1, z0, z1, mat="stone", folder="Arena", solid=True):
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    if sx < 1 or sy < 1 or sz < 1:
        return None
    a = spawn(u.StaticMeshActor, (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5, folder)
    c = a.static_mesh_component
    c.set_static_mesh(shape["Cube"])
    c.set_material(0, M[mat])
    a.set_actor_scale3d(u.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a


def cyl(x, y, z0, z1, r, mat="stone", folder="Arena", solid=True):
    a = spawn(u.StaticMeshActor, x, y, (z0 + z1) * 0.5, folder)
    c = a.static_mesh_component
    c.set_static_mesh(shape["Cylinder"])
    c.set_material(0, M[mat])
    a.set_actor_scale3d(u.Vector((r * 2.0) / 100.0, (r * 2.0) / 100.0, abs(z1 - z0) / 100.0))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a


def stairs(x0, x1, y0, y1, z0, z1, axis="x", steps=10, mat="stone", folder="Stairs"):
    """Walkable staircase from z0 to z1 along axis ('x' or 'y')."""
    dz = (z1 - z0) / float(steps)
    for i in range(steps):
        t0, t1 = i / float(steps), (i + 1) / float(steps)
        top = z0 + (i + 1) * dz
        bot = min(z0, top) - 20
        if axis == "x":
            xa = x0 + (x1 - x0) * t0
            xb = x0 + (x1 - x0) * t1
            box(xa, xb, y0, y1, bot, top, mat, folder)
        else:
            ya = y0 + (y1 - y0) * t0
            yb = y0 + (y1 - y0) * t1
            box(x0, x1, ya, yb, bot, top, mat, folder)


def lantern(x, y, z, night, intensity=45.0, radius=1350.0, folder="Lights"):
    # Warm gold post & glass globe (physical lantern, zero neon)
    cyl(x, y, max(0.0, z - 280.0) if z > 0 else z - 40.0, z - 16.0, 10.0, "iron", folder, solid=False)
    a = spawn(u.StaticMeshActor, x, y, z, folder)
    c = a.static_mesh_component
    c.set_static_mesh(shape["Sphere"])
    c.set_material(0, M["lantern" if night else "trim"])
    a.set_actor_scale3d(u.Vector(0.28, 0.28, 0.34))
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    p = spawn(u.PointLight, x, y, z - 18.0, folder, tags=[u.Name("FBLantern")])
    lc = p.point_light_component
    lc.set_intensity(intensity)
    lc.set_light_color(u.LinearColor(1.0, 0.72, 0.34))
    setp(lc, "attenuation_radius", radius)
    lc.set_visibility(night)
    return p





def lane(x0, x1, z, half=LANE, folder="Run"):
    """Floor from x0 to x1 at height z, with walls both sides."""
    box(x0, x1, -half, half, z - 60, z, "floor", folder)
    for s in (-1, 1):
        box(x0, x1, s * half, s * (half + 40), PIT - 60, max(z, 0) + WALL, "stone", folder)


def pit(x0, x1, z_from, z_to, folder="Pits"):
    """A gap from x0 to x1. Its floor is at PIT; stairs on the far side climb back to z_to (the slow way)."""
    box(x0, x1, -LANE, LANE, PIT - 60, PIT, "cellar", folder)
    for s in (-1, 1):
        box(x0, x1, s * LANE, s * (LANE + 40), PIT - 60, max(z_from, z_to) + WALL, "stone", folder)
    steps = int(math.ceil((z_to - PIT) / 35.0))
    stairs(x1 - steps * 36, x1, LANE - 120, LANE, PIT, z_to, axis="x", steps=steps, mat="wood", folder=folder)


def target(x, y, z, name, folder="Targets"):
    """A straw man dressed as a torch man (gray box: a post and a head). Tagged for the course logic."""
    a = cyl(x, y, z, z + 150, 26, "cloth", folder)
    h = cyl(x, y, z + 150, z + 185, 16, "wood", folder)
    for t in (a, h):
        t.set_editor_property("tags", [TAG, u.Name("TR_Target"), u.Name(name)])


def bell(x, y, z, name, folder="Bells"):
    cyl(x, y, z, z + 260, 12, "iron", folder, solid=False)
    b = cyl(x, y, z + 200, z + 270, 45, "copper", folder, solid=False)
    b.set_editor_property("tags", [TAG, u.Name("TR_Bell"), u.Name(name)])


def sign(x, y, z, folder="Signs"):
    """A gold edge on a take-off, so a new player knows where to jump."""
    box(x - 12, x, -LANE, LANE, z - 2, z + 4, "trim", folder, solid=False)


def build_run():
    """Part 1 of docs/TRAINING_COURSE.md: The Run, east along +X. Station numbers match the doc."""
    # 1 Lantern lane
    lane(-200, 1400, 0)
    box(-240, -200, -LANE - 40, LANE + 40, PIT - 60, WALL, "stone", "Run")      # back wall
    bell(80, -LANE + 40, 0, "Start")
    for lx in (450, 850, 1250):
        lantern(lx, -LANE + 30, 260, False, folder="Run")
        lantern(lx, LANE - 30, 260, False, folder="Run")
    # 2 The wall: a 105 ledge
    lane(1400, 2200, UP)
    box(1400, 1440, -LANE, LANE, 0, UP, "trim", "Run")
    # 3 The ditch: 600, a running jump (reaches 816)
    sign(2200, 0, UP)
    pit(2200, 2800, UP, UP)
    lane(2800, 3800, UP)
    # 4 Hose gate: 110 clear, a 900 slide under the awning
    lane(3800, 4900, UP)
    box(3900, 4800, -LANE, LANE, UP + 110, UP + 300, "wood", "Run")
    # 5 The dash gap: 1000, jump + air dash. At 1100 the training bot made it only by dashing late (0.4 s);
    #   its no-dash tries say whether 1000 still needs the dash (docs/TRAINING_COURSE.md).
    sign(4900, 0, UP)
    pit(4900, 5900, UP, UP)
    box(4890, 4900, -LANE, LANE, UP - 2, UP + 6, "copper", "Run", solid=False)
    lane(5900, 6700, UP)
    # 6 Side-step alley: 900 wide, blocks alternate sides so you dash round them
    box(6700, 8100, -450, 450, UP - 60, UP, "floor", "Run")
    for s in (-1, 1):
        box(6700, 8100, s * 450, s * 490, PIT - 60, UP + WALL, "stone", "Run")
    for i, bx in enumerate(range(6950, 8000, 350)):
        s = 1 if i % 2 == 0 else -1
        box(bx, bx + 120, 0 if s > 0 else -450, 450 if s > 0 else 0, UP, UP + 260, "stone", "Run")
    # the lane narrows back to 450
    for s in (-1, 1):
        box(6660, 6700, s * LANE, s * 490, UP, UP + WALL, "stone", "Run")
        box(8100, 8140, s * LANE, s * 490, UP, UP + WALL, "stone", "Run")
    # 7 Gallery on the move: six straw men beyond waist-high rails, sixgun
    box(8100, 9500, -LANE, LANE, UP - 60, UP, "floor", "Run")
    for s in (-1, 1):
        box(8100, 9500, s * LANE, s * (LANE + 30), UP, UP + 100, "trim", "Run")     # waist rail you shoot over
        box(8100, 9500, s * 900, s * 940, PIT - 60, UP + WALL, "stone", "Run")      # back wall of the gallery
        box(8100, 9500, s * (LANE + 30), s * 900, UP - 60, UP, "floor", "Run")
    for i, gx in enumerate((8300, 8550, 8800, 9050, 9250, 9450)):
        target(gx, (650 if i % 2 == 0 else -650), UP, "Gallery%d" % (i + 1))
    for s in (-1, 1):
        box(8060, 8100, s * (LANE + 30), s * 940, UP, UP + WALL, "stone", "Run")
        box(9500, 9540, s * (LANE + 30), s * 940, UP, UP + WALL, "stone", "Run")
    # 8 Close quarters: the Coach Gun rack, then an L-shaped room with three men round the corner
    lane(9500, 10300, UP)
    rack = box(9560, 9640, LANE - 60, LANE, UP, UP + 140, "wood", "Run")
    rack.set_editor_property("tags", [TAG, u.Name("TR_Rack"), u.Name("CoachGun")])
    box(9800, 9840, -LANE, 60, UP, UP + WALL, "stone", "Run")                      # the corner
    for i, (tx, ty) in enumerate(((9900, -150), (10050, 120), (10200, -60))):
        target(tx, ty, UP, "Close%d" % (i + 1))
    # 9 Long shot: a marked spot, the Long Rifle rack, and one man on a tower 40 m away
    lane(10300, 10700, UP)
    rack = box(10360, 10440, LANE - 60, LANE, UP, UP + 140, "wood", "Run")
    rack.set_editor_property("tags", [TAG, u.Name("TR_Rack"), u.Name("LongRifle")])
    box(10500, 10600, -60, 60, UP, UP + 4, "copper", "Run", solid=False)               # stand here
    box(14400, 14700, 200, 500, 0, 800, "stone", "Tower", solid=True)
    target(14550, 350, 800, "Tower")
    box(10700, 10740, -LANE, LANE, UP + 230, UP + WALL, "stone", "Run")              # a lintel; the view east stays open
    # 10 The bell yard: crack the pack with the Bell Blaster, punch the shell to free it
    box(10700, 11700, -700, 700, UP - 60, UP, "floor", "Yard")
    for s in (-1, 1):
        box(10700, 11700, s * 700, s * 740, PIT - 60, UP + WALL, "stone", "Yard")
    for i, (tx, ty) in enumerate(((11150, -220), (11250, 0), (11150, 220))):
        target(tx, ty, UP, "Pack%d" % (i + 1))
    # 11 Finish
    bell(11600, 0, UP, "Finish")
    box(11700, 11740, -740, 740, PIT - 60, UP + WALL, "stone", "Yard")
    # the field below the tower and beyond the lane, so the long shot has ground under it
    box(10700, 16000, -3000, 3000, -60, 0, "skyline", "Field", solid=False)



def build_sky_and_realm_actor(night):
    """Spawns directional light, sky atmosphere, skylight, fog, post-process, and live FBRealmSkyActor."""
    s = spawn(u.DirectionalLight, 0, 0, 2200, "Lights", yaw=-38.0 if not night else 150.0, pitch=-38.0 if not night else -24.0)
    lc = s.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_intensity(9.0 if not night else 0.55)
    lc.set_light_color(u.LinearColor(1.0, 0.83, 0.62) if not night else u.LinearColor(0.45, 0.60, 1.0))
    setp(lc, "atmosphere_sun_light", True)

    sky = spawn(u.SkyAtmosphere, 0, 0, 0, "Lights").get_component_by_class(u.SkyAtmosphereComponent)
    setp(sky, "sky_luminance_factor", u.LinearColor(1.0, 1.0, 1.0) if not night else u.LinearColor(0.02, 0.03, 0.06))

    sl = spawn(u.SkyLight, 0, 0, 1600, "Lights").light_component
    sl.set_mobility(u.ComponentMobility.MOVABLE)
    setp(sl, "real_time_capture", True)
    sl.set_intensity(4.6 if not night else 1.2)

    fog = spawn(u.ExponentialHeightFog, 0, 0, 100, "Lights").component
    setp(fog, "fog_density", 0.005 if not night else 0.020)
    setp(fog, "fog_height_falloff", 0.08)
    setp(fog, "fog_inscattering_luminance", u.LinearColor(0.28, 0.25, 0.20) if not night else u.LinearColor(0.06, 0.04, 0.04))

    pp = spawn(u.PostProcessVolume, 0, 0, 0, "Lights")
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for k, v in (
        ("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL),
        ("auto_exposure_apply_physical_camera_exposure", False),
        ("auto_exposure_bias", 1.1 if not night else 1.85),
        ("bloom_intensity", 0.5),
        ("vignette_intensity", 0.32),
    ):
        setp(st, "override_" + k, True)
        setp(st, k, v)
    pp.set_editor_property("settings", st)

    # Static preview stars on the night dome so offline editor shots show the firmament vault too
    if night and os.path.exists(FIRMAMENT_JSON):
        try:
            firm = json.load(open(FIRMAMENT_JSON, "r", encoding="utf-8"))
            r = 26000.0
            for ra, dec, mag in firm.get("stars", [])[:90]:
                if dec < 8.0 or mag > 2.6:
                    continue
                alt = math.radians(max(10.0, min(84.0, dec)))
                az = math.radians(ra)
                x = r * math.cos(alt) * math.sin(az)
                y = r * math.cos(alt) * math.cos(az)
                z = r * math.sin(alt)
                st_a = spawn(u.StaticMeshActor, x, y, z, "VaultPreview")
                sc = st_a.static_mesh_component
                sc.set_static_mesh(shape["Sphere"])
                sc.set_material(0, M["star"])
                s_sz = max(0.8, 2.5 - mag * 0.45)
                st_a.set_actor_scale3d(u.Vector(s_sz, s_sz, s_sz))
                sc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
                sc.set_cast_shadow(False)
        except Exception as ex:
            log("WARN star preview: " + str(ex))

    # Spawn live C++ AFBRealmSkyActor so runtime play drives the sky from True-Earth math!
    try:
        sky_cls = u.load_class(None, "/Script/Firebird.FBRealmSkyActor")
        if sky_cls:
            ra = spawn(sky_cls, 0, 0, 0, "Lights")
            setp(ra, "dome_id", u.Name("realm"))
            # 2026-06-21 13:00 local (20:00Z = 1782072000) vs 23:00 local (06:00Z+1 = 1782108000)
            setp(ra, "unix_time", 1782108000.0 if night else 1782072000.0)
            log("placed live FBRealmSkyActor (%s)" % ("night" if night else "day"))
    except Exception as ex:
        log("WARN FBRealmSkyActor not placed: " + str(ex))



def build_starts():
    spawn(u.PlayerStart, 150, 0, 110, "Starts", yaw=0.0)


def build_one(map_name):
    path = MAPS + map_name
    if E.does_asset_exist(path):
        levels.load_level(path)
        for a in actors.get_all_level_actors():
            if TAG in a.get_editor_property("tags"):
                actors.destroy_actor(a)
    elif not levels.new_level(path):
        raise RuntimeError("new_level failed: " + path)
    build_run()
    build_sky_and_realm_actor(False)
    build_starts()
    if not levels.save_current_level():
        raise RuntimeError("save failed: " + path)
    log("saved %s (%d actors)" % (path, len(actors.get_all_level_actors())))


try:
    init_materials()
    build_one("L_TrainingYard")
    log("DONE")
except Exception:
    u.log_error("FB_TRAIN " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
