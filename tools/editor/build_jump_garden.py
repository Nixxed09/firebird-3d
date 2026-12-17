# THE HANGING GARDEN: Ashgate's overgrown royal glasshouse gardens, a jump map (docs/JUMP_GARDEN.md).
# A skate park for the locked movement (docs/MOVEMENT_LOCK.md, sizes from docs/MOVEMENT_REACH.md):
# the better you jump, the higher you get, and the higher spots hold the better views and pickups.
#   L_TownGardenDay    gates OPEN: the garden is a shortcut through town (outer ring path around the railings)
#   L_TownGardenNight  gates SHUT: a fenced jump arena; fallen palms bridge the dash gaps; vine curtains cut
#                      the north sightline; lanterns.
# Gray box only (plain blocks). Run: .\tools\ue-jump-garden.ps1 [-Hours day,night]
import os
import traceback
import unreal as u

MAPS = "/Game/Firebird/Maps/"
MATS = "/Game/Firebird/Materials/JumpGarden"
TAG = u.Name("JG")

E = u.EditorAssetLibrary
L = u.MaterialEditingLibrary
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
shape = {n: u.load_asset("/Engine/BasicShapes/" + n) for n in ("Cube", "Cylinder", "Sphere")}

HALF_X = 2200      # 44 m east-west inside the railings
HALF_Y = 1800      # 36 m north-south
RING = 650         # outer ring path outside the railings (open by day)
ROOF = 420         # tier 2 height: palm-house roof, tree platforms
GATE_W = 450       # gate opening in each railing side
M = {}


def log(msg):
    u.log("FB_GARDEN " + msg)


def setp(obj, key, val):
    try:
        obj.set_editor_property(key, val)
    except Exception as ex:
        log("WARN %s: %s" % (key, str(ex)[:100]))


def make_mat(name, rgb, rough=0.8, metal=0.0, glow=0.0):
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
    M["stone"] = make_mat("M_JG_Stone", (0.62, 0.56, 0.46), rough=0.82)
    M["path"] = make_mat("M_JG_Path", (0.55, 0.49, 0.40), rough=0.88)
    M["earth"] = make_mat("M_JG_Earth", (0.26, 0.20, 0.13), rough=0.95)
    M["leaf"] = make_mat("M_JG_Leaf", (0.13, 0.30, 0.10), rough=0.9)
    M["leafdark"] = make_mat("M_JG_LeafDark", (0.07, 0.18, 0.07), rough=0.9)
    M["bark"] = make_mat("M_JG_Bark", (0.30, 0.20, 0.11), rough=0.9)
    M["iron"] = make_mat("M_JG_Iron", (0.10, 0.11, 0.10), rough=0.5, metal=0.8)
    M["copper"] = make_mat("M_JG_Copper", (0.24, 0.42, 0.36), rough=0.45, metal=0.65)
    M["brass"] = make_mat("M_JG_Brass", (0.80, 0.60, 0.26), rough=0.35, metal=0.9)
    M["water"] = make_mat("M_JG_Water", (0.10, 0.18, 0.17), rough=0.1)
    M["skyline"] = make_mat("M_JG_Skyline", (0.44, 0.40, 0.34), rough=0.9)
    # jump-line markers by tier: white = anyone, gold = running jump, copper = jump+dash, red = two dashes
    M["t0"] = make_mat("M_JG_TierWalk", (0.85, 0.82, 0.74), rough=0.6)
    M["t1"] = make_mat("M_JG_TierJump", (0.85, 0.64, 0.20), rough=0.5)
    M["t2"] = make_mat("M_JG_TierDash", (0.25, 0.50, 0.42), rough=0.5)
    M["t3"] = make_mat("M_JG_TierExpert", (0.62, 0.14, 0.10), rough=0.5)
    M["lantern"] = make_mat("M_JG_Lantern", (1.0, 0.76, 0.36), glow=7.5)


def spawn(cls, x, y, z, folder, yaw=0.0, tags=None):
    a = actors.spawn_actor_from_class(cls, u.Vector(x, y, z), u.Rotator(pitch=0.0, yaw=yaw, roll=0.0))
    a.set_folder_path(folder)
    a.set_editor_property("tags", [TAG] + (tags or []))
    return a


def box(x0, x1, y0, y1, z0, z1, mat="stone", folder="Garden", solid=True, tags=None):
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    if sx < 1 or sy < 1 or sz < 1:
        return None
    a = spawn(u.StaticMeshActor, (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5, folder, tags=tags)
    c = a.static_mesh_component
    c.set_static_mesh(shape["Cube"])
    c.set_material(0, M[mat])
    a.set_actor_scale3d(u.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a


def cyl(x, y, z0, z1, r, mat="bark", folder="Garden", solid=True, tags=None):
    a = spawn(u.StaticMeshActor, x, y, (z0 + z1) * 0.5, folder, tags=tags)
    c = a.static_mesh_component
    c.set_static_mesh(shape["Cylinder"])
    c.set_material(0, M[mat])
    a.set_actor_scale3d(u.Vector(r / 50.0, r / 50.0, abs(z1 - z0) / 100.0))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a


def fern(x, y, r=160, h=190, mat="leaf"):
    """Walk-through foliage: you can hide in it, it does not stop you or bullets."""
    cyl(x, y, 0, h, r, mat, "Ferns", solid=False, tags=[u.Name("HideFoliage")])


def stairs(x0, x1, y0, y1, z0, z1, axis, steps=12, mat="stone", folder="Stairs"):
    dz = (z1 - z0) / float(steps)
    for i in range(steps):
        t0, t1 = i / float(steps), (i + 1) / float(steps)
        top = z0 + (i + 1) * dz
        if axis == "x":
            box(x0 + (x1 - x0) * t0, x0 + (x1 - x0) * t1, y0, y1, z0 - 20, top, mat, folder)
        else:
            box(x0, x1, y0 + (y1 - y0) * t0, y0 + (y1 - y0) * t1, z0 - 20, top, mat, folder)


def lantern(x, y, z, night):
    cyl(x, y, z - 260, z - 16, 9, "iron", "Lights", solid=False)
    s = spawn(u.StaticMeshActor, x, y, z, "Lights")
    c = s.static_mesh_component
    c.set_static_mesh(shape["Sphere"])
    c.set_material(0, M["lantern" if night else "brass"])
    s.set_actor_scale3d(u.Vector(0.28, 0.28, 0.34))
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    p = spawn(u.PointLight, x, y, z - 18, "Lights", tags=[u.Name("FBLantern")])
    lc = p.point_light_component
    lc.set_intensity(45.0)
    lc.set_light_color(u.LinearColor(1.0, 0.72, 0.34))
    setp(lc, "attenuation_radius", 1400.0)
    lc.set_visibility(night)


def pickup_spot(x, y, z, tier):
    """A gold plinth where the game should put its best pickups (wire into FBTownPlaces later)."""
    box(x - 40, x + 40, y - 40, y + 40, z, z + 30, "brass", "Pickups", tags=[u.Name("PickupSpot"), u.Name("Tier%d" % tier)])


# ---------------------------------------------------------------------------------------------
def build_ground():
    box(-18000, 18000, -18000, 18000, -480, -380, "skyline", "Skyline", solid=False)
    # garden floor, with the jump-line channel cut along the south edge (y -1750..-1450, 100 deep)
    box(-HALF_X, HALF_X, -1450, HALF_Y, -60, 0, "earth", "Ground")
    box(-HALF_X, HALF_X, -HALF_Y, -1750, -60, 0, "earth", "Ground")
    box(-HALF_X, HALF_X, -1750, -1450, -160, -100, "water", "JumpLine")
    # gravel paths: the X lane and the Y lane through the middle
    box(-HALF_X, HALF_X, -220, 220, 0, 3, "path", "Ground")
    box(-220, 220, -1450, HALF_Y, 0, 3, "path", "Ground")
    # outer ring path outside the railings, and the town walls that close it
    box(-HALF_X - RING, HALF_X + RING, -HALF_Y - RING, HALF_Y + RING, -80, -60, "path", "Ring")
    box(-HALF_X - RING, HALF_X + RING, -HALF_Y - RING, -HALF_Y, -60, 0, "path", "Ring")
    box(-HALF_X - RING, HALF_X + RING, HALF_Y, HALF_Y + RING, -60, 0, "path", "Ring")
    box(-HALF_X - RING, -HALF_X, -HALF_Y, HALF_Y, -60, 0, "path", "Ring")
    box(HALF_X, HALF_X + RING, -HALF_Y, HALF_Y, -60, 0, "path", "Ring")
    o = 40
    for sx in (-1, 1):
        box(sx * (HALF_X + RING) - o, sx * (HALF_X + RING) + o, -HALF_Y - RING, HALF_Y + RING, 0, 900, "stone", "TownWalls")
    for sy in (-1, 1):
        box(-HALF_X - RING, HALF_X + RING, sy * (HALF_Y + RING) - o, sy * (HALF_Y + RING) + o, 0, 900, "stone", "TownWalls")


def railing_run(x0, y0, x1, y1, folder="Railings"):
    """Wrought-iron railing, 260 tall: too tall to jump (131), see-through between the bars."""
    horiz = abs(x1 - x0) > abs(y1 - y0)
    n = int(max(abs(x1 - x0), abs(y1 - y0)) // 150) + 1
    for i in range(n + 1):
        t = i / float(n)
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cyl(x, y, 0, 260, 5, "iron", folder, solid=False)
    for z in (20, 240):
        if horiz:
            box(min(x0, x1), max(x0, x1), y0 - 4, y0 + 4, z, z + 12, "iron", folder, solid=False)
        else:
            box(x0 - 4, x0 + 4, min(y0, y1), max(y0, y1), z, z + 12, "iron", folder, solid=False)
    # one blocking volume along the run (the bars are see-through, the fence is not passable)
    if horiz:
        box(min(x0, x1), max(x0, x1), y0 - 6, y0 + 6, 0, 260, "iron", folder).set_actor_hidden_in_game(True)
    else:
        box(x0 - 6, x0 + 6, min(y0, y1), max(y0, y1), 0, 260, "iron", folder).set_actor_hidden_in_game(True)


def build_railings_and_gates(night):
    g = GATE_W / 2
    for sy in (-HALF_Y, HALF_Y):
        railing_run(-HALF_X, sy, -g, sy)
        railing_run(g, sy, HALF_X, sy)
    for sx in (-HALF_X, HALF_X):
        railing_run(sx, -HALF_Y, sx, -g)
        railing_run(sx, g, sx, HALF_Y)
    # gate piers with copper caps (the landmark that says "gate")
    for (x, y) in ((-g - 30, -HALF_Y), (g + 30, -HALF_Y), (-g - 30, HALF_Y), (g + 30, HALF_Y),
                   (-HALF_X, -g - 30), (-HALF_X, g + 30), (HALF_X, -g - 30), (HALF_X, g + 30)):
        box(x - 40, x + 40, y - 40, y + 40, 0, 320, "stone", "Gates")
        box(x - 46, x + 46, y - 46, y + 46, 320, 350, "copper", "Gates")
    if night:
        # the gardener locks the gates: iron gates shut across every opening
        for sy in (-HALF_Y, HALF_Y):
            railing_run(-g, sy, g, sy, "GatesShut")
        for sx in (-HALF_X, HALF_X):
            railing_run(sx, -g, sx, g, "GatesShut")


def build_palm_house(night):
    """Center: open iron pavilion (tier 0 under, tier 2 on the roof) around a fountain anchor."""
    x0, x1, y0, y1 = -700, 700, -500, 500
    for (x, y) in ((x0, y0), (x0, y1), (x1, y0), (x1, y1), (0, y0), (0, y1)):
        box(x - 50, x + 50, y - 50, y + 50, 0, ROOF, "iron", "PalmHouse")
    box(x0, x1, y0, y1, ROOF - 30, ROOF, "iron", "PalmHouse")                 # roof deck (tier 2)
    box(x0, x1, y0 - 6, y0 + 6, ROOF, ROOF + 100, "iron", "PalmHouse", solid=False)  # roof rail look
    box(-260, 260, -200, 200, ROOF, ROOF + 260, "copper", "PalmHouse")          # roof lantern-house (cover up top)
    # half-wall planters on N and S faces: 105 tall, a tier-1 hop, cover from the ground lanes
    for sy in (-1, 1):
        box(x0 + 120, -320, sy * 500 - 60, sy * 500 + 60, 0, 105, "stone", "PalmHouse")
        box(320, x1 - 120, sy * 500 - 60, sy * 500 + 60, 0, 105, "stone", "PalmHouse")
    # fountain: the central sightline breaker
    cyl(0, 0, 0, 90, 260, "stone", "PalmHouse")
    cyl(0, 0, 90, 100, 230, "water", "PalmHouse", solid=False)
    cyl(0, 0, 90, 290, 60, "stone", "PalmHouse")
    for (x, y) in ((-480, -300), (480, 300), (-480, 300), (480, -300)):
        fern(x, y, 120, 160, "leafdark")


def build_terrace_climb():
    """North of the palm house: four 105-cm terraces up to the roof. Anyone who can jump gets up (tier 1)."""
    for i in range(4):
        z = (i + 1) * 105
        y_far = 500 + (4 - i) * 160
        box(-300, 300, 500, y_far, 0, z, "stone", "Terraces")
    # the top step meets the roof edge (420): the last hop is 105


def build_trees_and_dash_gaps(night):
    """East and west tree platforms (tier 2), reached by exposed stairs from the spawn side.
    Between each tree platform and the palm-house roof: a 1100 gap. At 950 the garden test cleared it without a
    dash by jumping at the edge; 1100 needs the dash (jump + dash reaches ~1250)."""
    for s in (-1, 1):
        px0, px1 = s * 1800, s * 2150
        box(min(px0, px1), max(px0, px1), -250, 250, ROOF - 30, ROOF, "bark", "Trees")
        for (x, y) in ((s * 1850, -200), (s * 2100, 200), (s * 1850, 200), (s * 2100, -200)):
            cyl(x, y, 0, ROOF - 30, 35, "bark", "Trees")
        box(min(px0, px1), max(px0, px1), -250, 250, ROOF, ROOF + 40, "leafdark", "Trees", solid=False)
        # canopy screen on the outer half: hide up here, but you are seen from the nest
        cyl(s * 2050, 0, ROOF, ROOF + 220, 140, "leaf", "Trees", solid=False, tags=[u.Name("HideFoliage")])
        # the slow way up: stairs on the north side, out in the open
        stairs(min(px0, px1) + 40, max(px0, px1) - 40, 1050, 260, 0, ROOF, axis="y", steps=12, folder="Trees")
        if night:
            # a palm came down in the storm: a narrow log bridge across the dash gap (anyone can walk it)
            box(min(s * 700, s * 1800), max(s * 700, s * 1800), -60, 60, ROOF - 40, ROOF, "bark", "HourNight")


def build_canopy_nest():
    """Tier 3: palm-trunk stumps spiral up from the roof to the nest. 110-radius tops (75 was too small in the
    garden test), 105 rises."""
    steps = ((430, 0, ROOF + 105), (560, 380, ROOF + 210), (260, 640, ROOF + 315))
    for (x, y, z) in steps:
        cyl(x, y, 0, z, 110, "bark", "Nest")
    nx, ny, nz = -120, 820, ROOF + 420
    cyl(nx, ny, 0, nz, 60, "bark", "Nest")
    box(nx - 190, nx + 190, ny - 190, ny + 190, nz - 25, nz, "bark", "Nest")
    box(nx - 190, nx + 190, ny + 180, ny + 190, nz, nz + 90, "bark", "Nest")   # low back lip, no full cover
    pickup_spot(nx, ny, nz, 3)
    pickup_spot(0, 0, ROOF + 260, 2)   # on top of the roof lantern-house: a short hop from the second stump
    # The nest is open to fire from both tree platforms and the roof: high ground, never safe.


def build_root_tunnels():
    """Fallen trunks across the east-west lane at x = +/-1150: a 110 gap under them (slide, or crouch-walk).
    Cover from the roof and trees while you cross."""
    for s in (-1, 1):
        x = s * 1150
        box(x - 70, x + 70, -900, 900, 110, 230, "bark", "Roots")
        box(x - 70, x + 70, -900, -700, 0, 110, "bark", "Roots")
        box(x - 70, x + 70, 700, 900, 0, 110, "bark", "Roots")
        for y in (-500, 500):
            box(x - 60, x + 60, y - 60, y + 60, 0, 110, "bark", "Roots")


def build_jump_line():
    """The practice line in the south channel (water 100 down: fall in, hop out).
    Landing stones are 4 m deep: a running jump goes ~8 m, so short stones are overshot (garden test, 2026-12-16).
    Marker colour = which tier can make it: gold = running jump, green = jump + dash, red = two dashes."""
    gaps = (("t1", 650, 400), ("t2", 950, 400), ("t3", 1350, 300))
    x = -2150
    box(x, x + 250, -1750, -1450, -100, 0, "t0", "JumpLine")
    x += 250
    for mat, gap, land in gaps:
        x += gap
        box(x, x + land, -1720, -1480, -100, 0, mat, "JumpLine")
        box(x + 20, x + 60, -1745, -1705, 0, 160, mat, "JumpLine", solid=False)   # tier marker post
        x += land
    pickup_spot(x - 150, -1600, 0, 3)
    log("jump line ends at x=%d (garden edge %d)" % (x, HALF_X))
    # ways out of the channel: 100 deep is a hop; a step at the east end too
    box(HALF_X - 40, HALF_X - 5, -1750, -1450, -100, -50, "stone", "JumpLine")


def build_hedges_and_screens(night):
    """Spawn privacy walls (no spawn-to-spawn sight) and fern beds to hide in."""
    for s in (-1, 1):
        box(s * 1760 - 40, s * 1760 + 40, -1350, -550, 0, 320, "stone", "SpawnScreens")
    for (x, y) in ((-1450, 1250), (1450, 1250), (-900, -1100), (900, -1100), (-500, 1400), (500, 1400),
                   (-1500, -1150), (1500, -1150), (0, -1150)):
        fern(x, y)
    if night:
        # vine curtains hang from the roof edge on the north: the roof-to-north-lane sightline is cut
        box(-700, 700, 495, 515, 130, ROOF - 30, "leafdark", "HourNight", solid=False)
    for (x, y) in ((-HALF_X + 150, 0), (HALF_X - 150, 0), (0, HALF_Y - 150), (0, -1400), (-900, 300), (900, -300)):
        lantern(x, y, 300, night)


def build_sky(night):
    s = spawn(u.DirectionalLight, 0, 0, 2200, "Lights")
    s.set_actor_rotation(u.Rotator(pitch=-38.0 if not night else -24.0, yaw=-38.0 if not night else 150.0, roll=0.0), False)
    lc = s.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_intensity(9.0 if not night else 0.55)
    lc.set_light_color(u.LinearColor(1.0, 0.83, 0.62) if not night else u.LinearColor(0.45, 0.60, 1.0))
    setp(lc, "atmosphere_sun_light", True)
    spawn(u.SkyAtmosphere, 0, 0, 0, "Lights")
    sl = spawn(u.SkyLight, 0, 0, 1600, "Lights").light_component
    sl.set_mobility(u.ComponentMobility.MOVABLE)
    setp(sl, "real_time_capture", True)
    sl.set_intensity(4.6 if not night else 1.2)
    fog = spawn(u.ExponentialHeightFog, 0, 0, 100, "Lights").component
    setp(fog, "fog_density", 0.006 if not night else 0.02)
    pp = spawn(u.PostProcessVolume, 0, 0, 0, "Lights")
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for k, v in (("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL),
                 ("auto_exposure_apply_physical_camera_exposure", False),
                 ("auto_exposure_bias", 1.1 if not night else 1.85)):
        setp(st, "override_" + k, True)
        setp(st, k, v)
    pp.set_editor_property("settings", st)
    try:
        sky_cls = u.load_class(None, "/Script/Firebird.FBRealmSkyActor")
        if sky_cls:
            ra = spawn(sky_cls, 0, 0, 0, "Lights")
            setp(ra, "dome_id", u.Name("realm"))
            setp(ra, "unix_time", 1782108000.0 if night else 1782072000.0)
    except Exception as ex:
        log("WARN no FBRealmSkyActor: " + str(ex)[:100])


def build_starts():
    # Duel seats behind the spawn screens, facing in. Seats 2-3 for 2v2.
    spawn(u.PlayerStart, 2000, -950, 110, "Starts", yaw=180.0)
    spawn(u.PlayerStart, -2000, -950, 110, "Starts", yaw=0.0)
    spawn(u.PlayerStart, 2000, -700, 110, "Starts", yaw=180.0)
    spawn(u.PlayerStart, -2000, -700, 110, "Starts", yaw=0.0)


def build_one(hour, map_name):
    night = hour == "night"
    path = MAPS + map_name
    if E.does_asset_exist(path):
        levels.load_level(path)
        for a in actors.get_all_level_actors():
            if TAG in a.get_editor_property("tags"):
                actors.destroy_actor(a)
    elif not levels.new_level(path):
        raise RuntimeError("new_level failed: " + path)
    build_ground()
    build_railings_and_gates(night)
    build_palm_house(night)
    build_terrace_climb()
    build_trees_and_dash_gaps(night)
    build_canopy_nest()
    build_root_tunnels()
    build_jump_line()
    build_hedges_and_screens(night)
    build_sky(night)
    build_starts()
    if not levels.save_current_level():
        raise RuntimeError("save failed: " + path)
    log("saved %s (%d actors)" % (path, len(actors.get_all_level_actors())))


try:
    init_materials()
    want = [h.strip() for h in os.environ.get("FB_GARDEN", "day,night").split(",") if h.strip()]
    for hour, name in (("day", "L_TownGardenDay"), ("night", "L_TownGardenNight")):
        if hour in want:
            build_one(hour, name)
    log("DONE")
except Exception:
    u.log_error("FB_GARDEN " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
