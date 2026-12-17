"""The Skylark: an airship circling high over the golden town. Map L_Skylark.

Layout lesson: Call of Duty 4's "Wet Work" (a long ship deck, crate lanes down the middle, a bridge
tower at one end that looks down the deck, a hold below as the flank). Look: brass, canvas and
rigging, like the sky ships of BioShock Infinite, over the town of Ashgate.

  bow  (+X)  bridge house, two floors; its upper windows watch the whole deck
  mid        crates in three lanes: port rail, middle, starboard rail
  below      the cargo hold, the whole length, three hatches with stairs up
  stern (-X) a raised gun deck, the engine pods and the big propeller

The ship stands still; the town far below turns round it (AFBAirshipDrift, FBAirship.cpp).
Anyone who falls overboard is put back at their checkpoint (falling below Z -700, FirebirdCharacter.cpp).
Run: .\\tools\\ue-airship.ps1
"""
import math
import os
import random
import sys
import traceback
import unreal as u

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import town_kit as T


def _gilded_read_only(mesh):
    """town_kit.gilded, without saving: the town's warmed materials belong to build_town.py."""
    src = mesh.get_material(0)
    path = T.MATS + "/MI_TW_" + src.get_name().replace("MI_", "")
    return u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else src


T.gilded = _gilded_read_only

PATH = "/Game/Firebird/Maps/L_Skylark"
TOWN = "/Game/Firebird/Materials/Town/M_TW_"
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
cube, cyl, ball, cone = (T.shape[n] for n in ("Cube", "Cylinder", "Sphere", "Cone"))

DROP = 25000                  # the town's streets are 250 m below the deck
TOWN_AT = (0, 9000)           # the town's middle, off to the side: the ship circles it
HALF_X, HALF_Y = 3000, 700    # the deck: 60 m by 14 m
HOLD = -450                   # the hold floor
ENVELOPE_Z, ENVELOPE_R = 2900, 1300
WARM = (1.0, .70, .36)
HATCHES = (-2000, -200, 1100)  # each opening runs x0+250..x0+700 at y 170..430; its stairs climb +X from x0


def log(m):
    u.log("FB_AIRSHIP " + m)


def materials():
    for short, name in (("wall", "Wall"), ("smooth", "Smooth"), ("cut", "Cut"), ("brick", "Brick"), ("step", "Step"),
                        ("floor", "Floor"), ("street", "Street"), ("roof", "Roof"), ("canvas", "Canvas"), ("dark", "Dark"),
                        ("copper", "Copper"), ("hill", "Hill"), ("water", "Water"), ("cypress", "Cypress"), ("red", "RedCloth")):
        T.M[short] = u.load_asset(TOWN + name)
        if not T.M[short]:
            raise ValueError(TOWN + name)
    T.M["brass"] = u.load_asset("/Game/Firebird/ArtKitV01/Materials/M_FB_GoldEdge")
    T.M["bronze"] = u.load_asset("/Game/Firebird/ArtKitV01/Materials/M_FB_Bronze")
    T._plants["Conifer_Twig_01"] = u.load_asset("/Game/EnginePlants/Conifer_Twig_01")


def tag(a, word):
    a.set_editor_property("tags", list(a.get_editor_property("tags")) + [u.Name(word)])
    return a


def shape(mesh, x, y, z, scale, mat, yaw=0, pitch=0, roll=0, solid=False, folder="Ship"):
    return T.put(mesh, x, y, z, yaw, folder, scale, pitch=pitch, roll=roll, mat=T.M[mat], solid=solid)


# ------------------------------------------------------------------ the deck and hull
def planks(x0, x1, y0, y1, z, skip=()):
    """Deck boards along the ship, with holes left where `skip` says (x0, x1, y0, y1)."""
    p, w = T.plank(), 36
    for row in range(int((y1 - y0) / w)):
        y = y0 + (row + .5) * w
        x = x0 + (row % 2) * 150 - 150
        while x < x1:
            a, b = max(x, x0), min(x + 300, x1)
            mid = (a + b) / 2
            if b - a > 20 and not any(s[0] < mid < s[1] and s[2] < y < s[3] for s in skip):
                T.many(p, mid, y, z, 0, scale=((b - a) / 300 * 1.01, w / 22.5 * 1.04, 1.25))
            x += 300


def floor_with_holes(x0, x1, y0, y1, z, holes):
    """Solid floor (top at z) in pieces around rectangular holes (x0, x1, y0, y1)."""
    cuts = sorted(holes)
    x = x0
    for h in cuts:
        if h[0] > x:
            T.solid((x + h[0]) / 2, (y0 + y1) / 2, z - 30, h[0] - x, y1 - y0, 30)
        if h[2] > y0:
            T.solid((h[0] + h[1]) / 2, (y0 + h[2]) / 2, z - 30, h[1] - h[0], h[2] - y0, 30)
        if y1 > h[3]:
            T.solid((h[0] + h[1]) / 2, (h[3] + y1) / 2, z - 30, h[1] - h[0], y1 - h[3], 30)
        x = h[1]
    if x1 > x:
        T.solid((x + x1) / 2, (y0 + y1) / 2, z - 30, x1 - x, y1 - y0, 30)


def hull():
    holes = [(x0 + 250, x0 + 700, 170, 430) for x0 in HATCHES]
    floor_with_holes(-HALF_X, HALF_X, -HALF_Y, HALF_Y, 0, holes)
    # Dark bronze/timber sub-deck sandwiched between top planks (-3) and hold ceiling (-34) so zero sky slits leak into the hold
    cuts = sorted(holes)
    sx = -HALF_X
    for h in cuts:
        if h[0] > sx:
            T.box(sx, h[0], -HALF_Y, HALF_Y, -24, -14, "bronze", "Ship", solid=False)
        if h[2] > -HALF_Y:
            T.box(h[0], h[1], -HALF_Y, h[2], -24, -14, "bronze", "Ship", solid=False)
        if HALF_Y > h[3]:
            T.box(h[0], h[1], h[3], HALF_Y, -24, -14, "bronze", "Ship", solid=False)
        sx = h[1]
    if HALF_X > sx:
        T.box(sx, HALF_X, -HALF_Y, HALF_Y, -24, -14, "bronze", "Ship", solid=False)
    planks(-HALF_X, HALF_X, -HALF_Y, HALF_Y, -3, holes)
    planks(-HALF_X + 300, HALF_X - 300, -HALF_Y, HALF_Y, -34, holes)          # the hold's ceiling: boards seen from below
    for h in holes:                                         # brass coamings round each hatch
        for y in (h[2] - 6, h[3] + 6):
            shape(cube, (h[0] + h[1]) / 2, y, 4, ((h[1] - h[0]) / 100, .12, .1), "brass")
    # the hold: floor, side walls, and the stern and bow bulkheads
    T.solid(0, 0, HOLD - 30, 2 * HALF_X - 600, 2 * HALF_Y, 30)
    T.box(-HALF_X + 300, HALF_X - 300, -HALF_Y + 30, HALF_Y - 30, HOLD - 18, HOLD - 8, "bronze", "Ship", solid=False)
    planks(-HALF_X + 300, HALF_X - 300, -HALF_Y + 30, HALF_Y - 30, HOLD - 3)
    p = T.plank()
    for side in (-1, 1):
        T.solid(0, side * (HALF_Y + 15), HOLD - 120, 2 * HALF_X + 40, 30, -HOLD + 120)
        for k in range(16):                                 # the planked outside of the hull, curving in below
            z = HOLD - 110 + k * 36
            inset = max(0, (5 - k) * 22)
            for i in range(20):
                T.many(p, -HALF_X + 150 + i * 300, side * (HALF_Y + 18 - inset), z, 0, roll=90, scale=(1.0, 1.6, 1.4))
        for k in range(13):                                 # boards inside the hold too, so no daylight shows between them
            for i in range(18):
                T.many(p, -HALF_X + 450 + i * 300, side * (HALF_Y - 8), HOLD + 18 + k * 36, 0, roll=90, scale=(1.0, 1.6, 1.4))
        for i in range(13):                                 # brass ribs outside every 5 m
            shape(cube, -HALF_X + i * 500, side * (HALF_Y + 26), HOLD / 2 - 40, (.18, .1, (-HOLD + 160) / 100), "brass")
    for x in (-HALF_X + 300, HALF_X - 300):
        T.solid(x, 0, HOLD, 30, 2 * HALF_Y, -HOLD)
        shape(cube, x, 0, HOLD / 2, (.3, 2 * HALF_Y / 100, -HOLD / 100), "wall")
    shape(cube, 0, 0, HOLD - 140, (2 * HALF_X / 100, (2 * HALF_Y - 120) / 100, 1.6), "bronze")      # the keel underneath
    # rails round the deck, a gap at each stern ladder
    for f, a0, a1 in ((T.Face(-HALF_X, -HALF_Y, 0), 0, 2 * HALF_X), (T.Face(HALF_X, HALF_Y, 180), 0, 2 * HALF_X)):
        T.rail(f, a0, a1, 0, 0)
    for f in (T.Face(HALF_X, -HALF_Y, 90), T.Face(-HALF_X, HALF_Y, -90)):
        T.rail(f, 0, 2 * HALF_Y, 0, 0)
    # stairs down at each hatch
    for x0 in HATCHES:
        T.steps(x0, 300, 0, 240, -HOLD, 600, base=HOLD)


# ------------------------------------------------------------------ the bridge house at the bow
def bridge():
    x0, x1, z1, z2 = 1900, 2800, 401, 802
    # ground floor walls: a wide door facing aft, the stair inside on the port side
    def wall_x(x, z0, z1, gaps):
        """A wall across the ship at x with openings (y0, y1, zlow, zhigh)."""
        ys = [-HALF_Y + 100, HALF_Y - 100]
        cuts = sorted(gaps)
        y = ys[0]
        for g in cuts:
            if g[0] > y:
                T.box(x - 15, x + 15, y, g[0], z0, z1, "wall", "Bridge")
            if g[2] > z0:
                T.box(x - 15, x + 15, g[0], g[1], z0, g[2], "wall", "Bridge")
            if g[3] < z1:
                T.box(x - 15, x + 15, g[0], g[1], g[3], z1, "wall", "Bridge")
            y = g[1]
        if ys[1] > y:
            T.box(x - 15, x + 15, y, ys[1], z0, z1, "wall", "Bridge")
    wall_x(x0, 0, z1, [(-150, 150, 0, 300)])
    wall_x(x0, z1, z2, [(-480, -180, z1 + 100, z1 + 260), (-120, 120, z1 + 100, z1 + 260), (180, 480, z1 + 100, z1 + 260)])
    wall_x(x1, 0, z1, [(-450, 450, 120, 300)])
    wall_x(x1, z1, z2, [(-500, 500, z1 + 90, z1 + 300)])
    for side in (-1, 1):
        y = side * (HALF_Y - 85)
        # Open port and starboard bridge windows (lower + upper) instead of opaque black slabs!
        def wall_y(y_pos, z0, z1, gaps):
            xs = [x0, x1]
            cuts = sorted(gaps)
            cx = xs[0]
            for g in cuts:
                if g[0] > cx:
                    T.box(cx, g[0], y_pos - 15, y_pos + 15, z0, z1, "wall", "Bridge")
                if g[2] > z0:
                    T.box(g[0], g[1], y_pos - 15, y_pos + 15, z0, g[2], "wall", "Bridge")
                if g[3] < z1:
                    T.box(g[0], g[1], y_pos - 15, y_pos + 15, g[3], z1, "wall", "Bridge")
                cx = g[1]
            if xs[1] > cx:
                T.box(cx, xs[1], y_pos - 15, y_pos + 15, z0, z1, "wall", "Bridge")
        wall_y(y, 0, z1, [(x0 + 160, x0 + 420, 120, 290), (x0 + 520, x0 + 760, 120, 290)])
        wall_y(y, z1, z2, [(x0 + 160, x0 + 420, z1 + 100, z1 + 290), (x0 + 520, x0 + 760, z1 + 100, z1 + 290)])
    # the upper floor, with the stairwell open over the port stair
    floor_with_holes(x0, x1, -HALF_Y + 100, HALF_Y - 100, z1, [(2250, 2600, -560, -340)])
    planks(x0 + 15, x1 - 15, -HALF_Y + 100, HALF_Y - 100, z1 - 3, [(2250, 2600, -560, -340)])
    T.steps(1950, -450, 0, 200, z1, 650)
    T.box(x0 - 60, x1 + 60, -HALF_Y + 40, HALF_Y - 40, z2, z2 + 30, "bronze", "Bridge")      # flat brass roof with a rail
    # the helm: a wheel on a post looking out of the bow windows
    shape(cyl, 2650, 0, z1, (.25, .25, 1.1), "bronze", folder="Bridge")
    T.prop("His_Wil_Cart_Wheel_Wood_Old_01", 2640, 0, z1 + 150, 0, (1.1, 1.1, 1.1), folder="Bridge", roll=90, solid=False)
    for x, y, z in ((2050, 300, 260), (2600, -300, 260), (2050, 0, z1 + 300), (2600, 300, z1 + 300)):
        T.put(lantern, x, y, z, 0, "Lanterns", (1.2, 1.2, 1.2), solid=False)
        T.lamp(x, y, z - 30, WARM, 42, 950)
    # Billowing Ashgate crimson pennant atop the bridge roof
    shape(cyl, x0 + 450, 0, z2 + 230, (.12, .12, 4.2), "brass", folder="Bridge")
    shape(cube, x0 + 230, 0, z2 + 370, (4.2, .08, 1.3), "red", folder="Bridge")


# ------------------------------------------------------------------ the stern
def stern():
    x0, x1, h = -HALF_X, -2300, 200
    T.solid((x0 + x1) / 2, 0, 0, x1 - x0, 2 * HALF_Y, h)
    T.box(x1 - 4, x1 + 4, -HALF_Y + 160, HALF_Y - 160, 0, h, "cut", "Stern", solid=False)
    planks(x0, x1, -HALF_Y, HALF_Y, h - 3)
    for y in (-HALF_Y + 80, HALF_Y - 80):                     # steps up at both rails
        T.steps(-1900, y, 180, 150, h, 400)
    # the stern gun: a brass barrel on a wheeled carriage, aimed out over the town (dressing only)
    shape(cyl, -2750, 0, h + 120, (.55, .55, 3.2), "brass", pitch=90, folder="Stern")
    shape(cube, -2650, 0, h + 50, (1.6, 1.0, .9), "bronze", folder="Stern")
    for y in (-70, 70):
        T.prop("His_Wil_Cart_Wheel_Wood_Old_01", -2600, y, h + 72, 0, (.8, .8, .8), folder="Stern", roll=90, solid=False)
    T.solid(-2650, 0, h, 260, 200, 150)
    # engine pods on struts, each with a four-bladed propeller
    for side in (-1, 1):
        y = side * 1250
        shape(cyl, -2100, y, -120, (3.6, 3.6, 8.0), "copper", pitch=90, folder="Engines")
        shape(ball, -1700, y, -120, (3.6, 3.6, 3.6), "brass", folder="Engines")
        for z in (-60, -180):
            shape(cube, -2100, side * (HALF_Y + 260), z, (.5, 5.2, .25), "bronze", folder="Engines")
        propeller(-2540, y, -120, 260)
    propeller(-HALF_X - 120, 0, -250, 420)
    shape(cyl, -HALF_X - 40, 0, -250, (.5, .5, 1.6), "bronze", pitch=90, folder="Engines")
    for x in (-2200, -2700):
        shape(cyl, x, 600, h + 45, (.08, .08, .9), "brass", folder="Lanterns")
        T.put(lantern, x, 600, h + 95, 0, "Lanterns", (1.2, 1.2, 1.2), solid=False)
        T.lamp(x, 600, h + 110, WARM, 14, 650)


def propeller(x, y, z, r):
    hub = tag(shape(ball, x, y, z, (.7, .7, .7), "bronze", folder="Engines"), "Prop")
    for k in range(2):                                       # two crossed bars make four blades
        b = shape(cube, x - 10, y, z, (.12, .42, r / 50), "bronze", roll=k * 90 + 15, folder="Engines")
        b.static_mesh_component.set_mobility(u.ComponentMobility.MOVABLE)
        b.attach_to_actor(hub, "", u.AttachmentRule.KEEP_WORLD, u.AttachmentRule.KEEP_WORLD, u.AttachmentRule.KEEP_WORLD, False)


# ------------------------------------------------------------------ cargo and the envelope
def cargo():
    for x, y, size, long, top in ((-1000, -200, 220, 1.8, 160), (-1150, 380, 150, 1.0, 0), (-500, -60, 200, 2.2, 0),
                                  (-400, -500, 140, 1.0, 0), (250, -300, 220, 1.5, 180), (850, 60, 200, 2.0, 0),
                                  (900, -480, 150, 1.0, 0), (1500, -300, 180, 1.2, 0), (-1500, -420, 150, 1.0, 140)):
        T.crate(x, y, 0, size, 0, long)
        if top:
            T.crate(x + 20, y, size, top, 8, 1.0)
    for x, y in ((-1600, 500), (650, 520), (1650, 520)):
        T.barrels(x, y, 3, x)
    for x, y, size, long in ((-1300, -300, 200, 1.5), (300, -250, 160, 2.0), (1500, -350, 180, 1.0), (-700, 380, 150, 1.0)):
        T.crate(x, y, HOLD, size, 0, long)
    for x in (-1600, -600, 500, 1500):
        for side in (-1, 1):
            T.put(lantern, x, side * 590, HOLD + 260, 0, "Lanterns", (1.15, 1.15, 1.15), solid=False)
            T.lamp(x, side * 540, HOLD + 230, WARM, 52, 1350)
    # Warm glowing deck lanterns mounted on brass stanchions along port & starboard rails
    for x in (-1500, 0, 1400):
        for side in (-1, 1):
            shape(cyl, x, side * (HALF_Y - 24), 92, (.08, .08, 1.84), "brass", folder="Lanterns")
            T.put(lantern, x, side * (HALF_Y - 24), 186, 0, "Lanterns", (1.15, 1.15, 1.15), solid=False)
            T.lamp(x, side * (HALF_Y - 50), 175, WARM, 18, 750)
    # Stern Ashgate battle pennant mounted cleanly on the port stern rail (clear of the stern cannon)
    shape(cyl, -HALF_X + 40, -340, 420, (.10, .10, 4.4), "brass", folder="Stern")
    shape(cube, -HALF_X - 150, -340, 560, (3.8, .08, 1.1), "red", folder="Stern")
    shape(cube, -HALF_X - 150, -340, 618, (3.8, .10, .12), "brass", folder="Stern")


def envelope():
    L = 9000
    shape(cyl, 0, 0, ENVELOPE_Z, (ENVELOPE_R / 50, ENVELOPE_R / 50, L / 100), "canvas", pitch=90, folder="Envelope")
    for sx in (-1, 1):
        shape(ball, sx * L / 2, 0, ENVELOPE_Z, (34, ENVELOPE_R / 50, ENVELOPE_R / 50), "canvas", folder="Envelope")
    ring = 32
    for i in range(13):                                      # brass hoops round the canvas
        x = -L / 2 + i * L / 12
        for k in range(ring):
            a = 2 * math.pi * k / ring
            T.many(cube, x, math.cos(a) * (ENVELOPE_R + 6), ENVELOPE_Z + math.sin(a) * (ENVELOPE_R + 6),
                   roll=math.degrees(a) + 90, scale=(.35, 2 * math.pi * ENVELOPE_R / ring / 100 * 1.05, .1), mat=T.M["brass"])
    for k in range(8):                                       # long seams
        a = 2 * math.pi * k / 8
        T.many(cube, 0, math.cos(a) * (ENVELOPE_R + 5), ENVELOPE_Z + math.sin(a) * (ENVELOPE_R + 5), roll=math.degrees(a) + 90,
               scale=(L / 100, .25, .08), mat=T.M["brass"])
    for sign in (-1, 1):                                     # the tail fins, with a red stripe
        shape(cube, -L / 2 - 400, 0, ENVELOPE_Z + sign * 1500, (14, .3, 9), "canvas", folder="Envelope")
        shape(cube, -L / 2 - 400, sign * 1500, ENVELOPE_Z, (14, 9, .3), "canvas", folder="Envelope")
        shape(cube, -L / 2 - 400, 0, ENVELOPE_Z + sign * 1500, (14.1, .32, 1.2), "red", folder="Envelope")
    bottom = ENVELOPE_Z - math.sqrt(ENVELOPE_R ** 2 - (HALF_Y - 10) ** 2)
    for x in range(-2800, 2801, 400):                        # rigging rods from the rails up to the canvas
        for side in (-1, 1):
            T.many(cyl, x, side * (HALF_Y - 10), (100 + bottom) / 2, scale=(.06, .06, (bottom - 100) / 100), mat=T.M["bronze"])
    for x in (-1400, 0, 1400):                               # and three brass masts down the middle, out of the way of the crates
        shape(cyl, x, 0, (ENVELOPE_Z - ENVELOPE_R) / 2, (.3, .3, (ENVELOPE_Z - ENVELOPE_R) / 100), "brass", folder="Envelope", solid=True)


# ------------------------------------------------------------------ the town below
def far_house(x, y, yaw, w, d, floors, r):
    h = floors * 400
    shape(cube, x, y, -DROP + h / 2, (w / 100, d / 100, h / 100), "wall", yaw, folder="Below")
    f = T.Face(x - math.cos(math.radians(yaw)) * w / 2, y - math.sin(math.radians(yaw)) * w / 2, yaw)
    T.roof(f, -30, w + 30, d / 2 + 40, -d / 2 - 40, -DROP + h, rise=d * .3)
    for k in range(floors):
        for i in range(int(w / 350)):
            for o in (-d / 2 - 2, d / 2 + 2):
                wx, wy = f.at(175 + i * 350, o)
                T.many(cube, wx, wy, -DROP + 200 + k * 400, yaw, scale=(1.4, .05, 1.9), mat=T.M["dark"])


def town():
    cx, cy = TOWN_AT
    r = random.Random(11)
    z0 = -DROP
    shape(cube, cx, cy, z0 - 50, (12000, 12000, 1), "hill", folder="Below")       # 120 km: no edge to see
    shape(cube, cx, cy, z0 + 2, (36, 36, .04), "street", folder="Below")              # the square
    shape(cube, cx, cy - 2600, z0 + 3, (120, 4, .04), "water", folder="Below")         # the canal
    for gx in range(-5, 6):                                  # the streets
        shape(cube, cx + gx * 1900, cy, z0 + 1, (2.6, 220, .02), "street", folder="Below")
    for gy in range(-5, 6):
        shape(cube, cx, cy + gy * 1700, z0 + 1, (220, 2.6, .02), "street", folder="Below")
    for gx in range(-5, 5):
        for gy in range(-5, 5):
            bx, by = cx + gx * 1900 + 950, cy + gy * 1700 + 850
            if abs(bx - cx) < 2200 and abs(by - cy) < 2000:
                continue
            if abs(by - (cy - 2600)) < 500:
                continue
            for k in range(2):
                far_house(bx + (k - .5) * 760, by, 90 if (gx + gy) % 3 == 0 else 0, r.choice((700, 1050, 1400)), 650,
                          r.choice((2, 3, 3, 4)), r)
    # the great dome, arched canal bridge, and twin bell towers at the heart of town
    shape(cyl, cx, cy, z0 + 500, (24, 24, 10), "cut", folder="Below")
    shape(ball, cx, cy, z0 + 1000, (22, 22, 18), "copper", folder="Below")
    shape(cube, cx + 1600, cy + 1400, z0 + 1800, (6, 6, 36), "wall", folder="Below")
    shape(cone, cx + 1600, cy + 1400, z0 + 3800, (8, 8, 6), "roof", folder="Below")
    shape(cube, cx - 1700, cy + 1300, z0 + 1500, (5.5, 5.5, 30), "wall", folder="Below")
    shape(cone, cx - 1700, cy + 1300, z0 + 3200, (7.5, 7.5, 5.5), "copper", folder="Below")
    # Arched stone bridge crossing the canal south of the Great Dome
    shape(cube, cx, cy - 2600, z0 + 140, (8.5, 9.5, 2.2), "cut", folder="Below")
    shape(cube, cx + 3800, cy - 2600, z0 + 140, (7.0, 9.5, 2.2), "cut", folder="Below")
    for i in range(24):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(2300, 9000)
        T.cypress(cx + math.cos(a) * d, cy + math.sin(a) * d, r.uniform(900, 1400), z0)
    n = "Des_Wes_Rock_Sand_Weathered_25"
    rock = u.load_asset("/Game/Scene_OldMine/Assets/Megascans/3D_Assets/%s/SM_%s" % (n, n))
    for i in range(18 if rock else 0):                       # a ring of hills round the valley
        a, d = i * 20 + r.uniform(-6, 6), r.uniform(22000, 42000)
        s = r.uniform(60, 110)
        T.put(rock, cx + d * math.cos(math.radians(a)), cy + d * math.sin(math.radians(a)), z0 - 400, r.uniform(0, 360), "Below",
              (s, s, s * r.uniform(.6, 1.1)), mat=T.M["hill"], solid=False)


# ------------------------------------------------------------------ light and air
def air():
    s = T.spawn(u.DirectionalLight, 0, 0, 3000, "Lights", -38, -32).light_component
    s.set_mobility(u.ComponentMobility.MOVABLE)
    s.set_intensity(9.0)
    s.set_light_color(u.LinearColor(1.0, .80, .58))
    T.setp(s, "atmosphere_sun_light", True)
    T.setp(s, "volumetric_scattering_intensity", 1.5)
    sky = T.spawn(u.SkyAtmosphere, 0, 0, -DROP, "Lights").get_component_by_class(u.SkyAtmosphereComponent)
    T.setp(sky, "transform_mode", u.SkyAtmosphereTransformMode.PLANET_TOP_AT_COMPONENT_TRANSFORM)   # the ground is the town, not the deck
    T.spawn(u.VolumetricCloud, 0, 0, -DROP, "Lights")
    k = T.spawn(u.SkyLight, 0, 0, 1500, "Lights").light_component
    k.set_mobility(u.ComponentMobility.MOVABLE)
    T.setp(k, "real_time_capture", True)
    k.set_intensity(4.6)
    f = T.spawn(u.ExponentialHeightFog, 0, 0, -DROP, "Lights").component
    T.setp(f, "fog_density", .035)
    T.setp(f, "fog_height_falloff", .2)
    T.setp(f, "fog_inscattering_luminance", u.LinearColor(.30, .26, .21))
    T.setp(f, "enable_volumetric_fog", True)
    pp = T.spawn(u.PostProcessVolume, 0, 0, 0, "Lights")
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for name, val in (("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL), ("auto_exposure_apply_physical_camera_exposure", False),
                      ("auto_exposure_bias", 1.1), ("bloom_intensity", .5), ("vignette_intensity", .35),
                      ("color_saturation", u.Vector4(1.1, 1.1, 1.1, 1)), ("color_contrast", u.Vector4(1.06, 1.06, 1.06, 1)),
                      ("local_exposure_shadow_contrast_scale", .75), ("local_exposure_highlight_contrast_scale", .85)):
        T.setp(st, "override_" + name, True)
        T.setp(st, name, val)
    pp.set_editor_property("settings", st)


def build():
    if u.EditorAssetLibrary.does_asset_exist(PATH):
        levels.load_level(PATH)
        for a in actors.get_all_level_actors():
            if T.TAG in a.get_editor_property("tags"):
                actors.destroy_actor(a)
    elif not levels.new_level(PATH):
        raise RuntimeError(PATH)
    random.seed(5)
    air()
    hull()
    bridge()
    stern()
    cargo()
    envelope()
    T.flush()
    ship = set(a.get_name() for a in actors.get_all_level_actors())
    town()
    T.flush()
    below = 0
    for a in actors.get_all_level_actors():                  # everything new is the town: it turns, and nobody can touch it
        if a.get_name() not in ship and T.TAG in a.get_editor_property("tags"):
            tag(a, "Below")
            for c in a.get_components_by_class(u.PrimitiveComponent):
                c.set_collision_profile_name("NoCollision")
                c.set_mobility(u.ComponentMobility.MOVABLE)
            below += 1
    for a in actors.get_all_level_actors():
        if "Prop" in [str(t) for t in a.get_editor_property("tags")]:
            for c in a.get_components_by_class(u.SceneComponent):
                c.set_mobility(u.ComponentMobility.MOVABLE)
    T.done(T.spawn(u.FBAirshipDrift, 0, 0, -DROP, "Logic"), "Logic")
    for x, y, z in ((-1500, 600, 110), (500, -600, 110), (1400, 600, 110), (-1000, 0, HOLD + 110), (800, 0, HOLD + 110), (2300, 300, 520)):
        tag(T.spawn(u.TargetPoint, x, y, z, "Starts"), "FBBack")      # places to come back after a knock-down (FBRespawn.cpp)
    for x, y, z, yaw in ((-2650, -300, 320, 0), (-2650, 300, 320, 0), (2300, -250, 110, 180), (2300, 250, 110, 180)):
        T.spawn(u.PlayerStart, x, y, z, "Starts", yaw)
    if not levels.save_current_level():
        raise RuntimeError("could not save " + PATH)
    log("saved %s with %d pieces, %d turning below" % (PATH, len(actors.get_all_level_actors()), below))


lantern = None
try:
    materials()
    lantern = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Lantern")
    build()
    log("DONE")
except Exception:
    u.log_error("FB_AIRSHIP " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
