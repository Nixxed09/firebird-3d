# Lays out the golden town (docs/LEVELS.md, "One town, four moments") from the scanned stone kit and
# the other packs in docs/ASSETS.md. One town, saved as three maps that differ only in light, fire and ruin:
#   L_Town (golden day)   L_TownFire (the night of the fire)   L_TownAsh (the morning after)
#
#   .\tools\ue-town.ps1 [-Moments day,fire,ash]
#
# The maps are normal saved levels: anyone can move, add or delete pieces by hand. Running this again
# REPLACES everything tagged "TW"; pieces without that tag stay. The palace is +X, the covered arcade
# and back street -Y, the high walkway +Y. Players start at -X.
import math
import os
import random
import sys
import traceback
import unreal as u

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.modules.pop("town_kit", None)
from town_kit import *                                          # noqa: E402,F403

MAPS = "/Game/Firebird/Maps/"
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
W, D = 2450, 1925              # half length and half width of the square: 49 by 38 metres
BAYS = int(2 * W / BAY)
TERRACE = 234                  # height of the palace terrace
HIGH = 420                     # height of the walkway over the north arcade
MOMENT = LIGHT = "day"          # what has happened to the town, and the hour of the light


def ground():
    box(-W - 900, 3000, -D - 1500, D + 1300, -60, 0, "floor", "Ground")
    box(-W - 900, 2300, -D - 1200, -D - 520, 0, 3, "street", "Ground")
    box(-60000, 80000, -70000, 70000, -700, -672, "hill", "Ground")
    for x0, x1, y0, y1 in ((-17000, -7400, -7000, 7000), (-4400, -W - 900, -7000, 7000), (-W - 900, 12000, -7000, -D - 1500), (-W - 900, 12000, D + 1300, 7000), (3000, 12000, -D - 1500, D + 1300)):
        box(x0, x1, y0, y1, -60, -1, "street", "Ground")


def south_side(burn):
    """The arcade, rooms above it, and the back street behind it."""
    f, w = Face(W, -D, 180), BAYS * BAY
    arcade(f, BAYS)
    back = Face(W, -D - 480, 180)
    for b in range(BAYS):
        if b in (2, 7, 11):                                     # ways through to the back street
            back.stone("arch_stone_modular_03", b * BAY, 0, 200, folder="Arcade")
            for k in (0, 1):
                back.stone("column_stone_02", (b + k) * BAY, 0, 0, folder="Arcade")
        else:
            back.box(b * BAY, (b + 1) * BAY, -35, 35, 0, TIER)
            if b % 2:
                back.stone("wall_stone_niche_01", b * BAY + 175, 38, 120, folder="Arcade", solid=False)
        window_bay(f, b * BAY, TIER + 24, random.random() < burn * .8)
        window_bay(Face(-W, -D - 510, 0), b * BAY, TIER + 24)
    f.box(0, w, -530, 45, TIER, TIER + 24, "smooth")
    f.box(0, w, -440, -62, TIER + 24, TIER * 2 + 24)
    course(f, 0, w, TIER + 4, out=52)
    course(f, 0, w, TIER * 2 + 12, out=46)
    if MOMENT == "ash":                                         # most of the roof has burned away
        for b in (1, 2, 5, 9, 12):
            roof(Face(*f.at(b * BAY), 180), 0, BAY, 70, -560, TIER * 2 + 36)
    else:
        roof(f, -30, w + 30, 70, -560, TIER * 2 + 36)
    x = -W
    for n, floors in ((4, 2), (3, 3), (4, 2), (3, 3)):          # the far side of the back street
        house(x + n * BAY, -D - 1190, 180, n, floors, burning=burn * .6)
        x += n * BAY + 40


def north_side(burn):
    """An arcade with the high walkway on top, and houses behind it."""
    f, w = Face(-W, D, 0), BAYS * BAY
    arcade(f, BAYS)
    f.box(0, w + 120, -560, 45, TIER - 1, HIGH, "smooth")
    course(f, 0, w, TIER + 4, out=52)
    for b in range(BAYS):
        if b % 4 != 3:                                          # gaps in the rail, to drop through
            f.stone("wall_stone_top_01", b * BAY + 10, 15, HIGH, scale=(1.1, .7, 2.1), folder="Arcade")
    b = 0
    for n, floors in ((3, 3), (4, 2), (3, 3), (4, 2)):
        house(-W + b * BAY, D + 560, 0, n, floors, burning=burn)
        b += n
    steps(-W - 660, D + 280, 0, 420, HIGH, 660)                 # up, at the west end
    box(-W - 700, -W, D + 500, D + 560, 0, 500)
    steps(2960, D + 280, 180, 420, HIGH - TERRACE, 390, TERRACE)    # down to the palace terrace


def west_side(burn):
    """The old inner gate, between two houses."""
    house(-W - 640, -1730, 90, 4, 3, burning=burn)
    house(-W - 640, 330, 90, 4, 2, burning=burn)
    f = Face(-W - 640, -330, 90)
    f.stone("arch_stone_modular_03", 0, 0, 380, scale=(1.886, 1.6, 1.9), folder="Gate")
    for a in (0, 660):
        f.stone("column_stone_02", a, 0, 0, scale=(1.7, 1.7, 1.9), folder="Gate")
    f.box(-40, 700, -700, 30, 762, 1200, "cut")                 # open: the road to the canal runs through
    for y0, n, floors in ((-330, 4, 3), (1730, 4, 2)):          # the same two houses, seen from the canal
        back = Face(-W - 1375, y0, -90)
        for k in range(floors):
            for b in range(n):
                window_bay(back, b * BAY, k * TIER, random.random() < burn)
            course(back, 0, n * BAY, (k + 1) * TIER - 12, out=34)
    course(f, -40, 700, 1190, out=44)


def palace(burn):
    """Steps, a terrace, two tiers of arches round a great gate, and the dome."""
    X, half = 3600, 2450
    steps(2300, 0, 0, 2600, TERRACE, 640)
    steps(2300, -2150, 0, 420, TERRACE, 640)                    # from the back street
    box(2935, X + 60, -2600, 2500, -10, TERRACE, "smooth", "Palace")
    for s in (1, -1):                                           # block ends to the steps, and a low terrace wall
        box(2300, 2940, s * 1300, s * 1420, 0, TERRACE + 60, "smooth", "Palace")
        stone("pillar_stone_modular_01", 2330, s * 1360, TERRACE + 60, 0, "Palace", (1.9, 1.9, 1.4))
        stone("wall_stone_top_01", 2965, s * 1440, TERRACE, 90 * s, "Palace", (1, .8, 2.2))
    f = Face(X, half, -90)                                      # runs north to south and faces the square
    g0, g1, k = half - 455, half + 455, 2.6
    f.stone("arch_stone_modular_03", g0, 0, TERRACE + 480, scale=(k, 2.6, k), folder="Palace")
    for a in (g0, g1):
        f.stone("column_stone_02", a, 30, TERRACE, scale=(2.5, 2.5, 2.4), folder="Palace")
        f.box(a - 40, a + 40, -200, -40, TERRACE, TERRACE + 1000, "cut")
    f.box(g0 - 50, g1 + 50, -100, 40, TERRACE + 1000, TERRACE + 1330, "cut")
    f.box(g0, g1, -200, -60, TERRACE + 1000, TERRACE + 1120, "cut")
    course(f, g0 - 60, g1 + 60, TERRACE + 1320, out=50)
    great_hall(X)
    for a0, a1 in ((0, g0 - 60), (g1 + 60, 2 * half)):
        n = int((a1 - a0) // 420)
        w = (a1 - a0) / n
        for tier in range(2):
            z = TERRACE + tier * 560
            for i in range(n + 1):
                f.stone("column_stone_02", a0 + i * w, 8, z, scale=(1.25, 1.25, 1.45), folder="Palace")
            for i in range(n):
                a = a0 + i * w
                f.stone("arch_stone_modular_03", a, 0, z + 290, scale=(w / 350, 1.2, 1.15), folder="Palace")
                hot = tier and random.random() < (.5 if MOMENT == "day" else burn)
                f.box(a + 30, a + w - 30, -150, -110, z, z + 500, "glow" if hot else "cut")
                if not tier:
                    f.stone("wall_stone_niche_01", a + w / 2, -106, z + 60, scale=(2.2, 1.6, 2.6), folder="Palace", solid=False)
                elif hot:
                    fire("Big_Simple", *f.at(a + w / 2, -20), z + 30, 3.0)
            f.box(a0 - 20, a1 + 20, -160, 30, z + 520, z + 560, "smooth")
            course(f, a0 - 20, a1 + 20, z + 530, out=44)
    f.box(0, half - 1450, -1500, -160, TERRACE, TERRACE + 1120, "cut")
    f.box(half + 1450, 2 * half, -1500, -160, TERRACE, TERRACE + 1120, "cut")
    f.box(0, 2 * half, -330, 20, TERRACE + 1120, TERRACE + 1200, "smooth")
    for a in range(60, 2 * half, 300):
        if not g0 - 120 < a < g1 + 120:
            f.stone("pillar_stone_modular_01", a, -20, TERRACE + 1195, scale=(1.2, 1.2, 1.7), folder="Palace")
    for a in (120, 2 * half - 120):                             # corner turrets
        x, y = f.at(a, -120)
        disc(x, y, TERRACE, 210, 1500, "cut", "Palace")
        ring("window_stone_modular_08", x, y, TERRACE + 1250, 208, 6, 90, folder="Palace")
        disc(x, y, TERRACE + 1500, 240, 40, "smooth", "Palace")
        dome(x, y, TERRACE + 1540, 205, 1.15, 8, 6)
        put(shape["Cone"], x, y, TERRACE + 1840, 0, "Palace", (.4, .4, 1.6), mat=M["copper"])

    cx, z, n = X + 1500, TERRACE + 1120, 20                     # the drum and the great dome
    for i in range(40):                                         # rings, not discs: from the hall you look up into the dome
        t = math.pi * 2 * i / 40
        c, s = math.cos(t), math.sin(t)
        put(shape["Cube"], cx + 1240 * c, 1240 * s, z + 80, math.degrees(t), "Palace", (1.8, 2.15, 1.6), mat=M["smooth"])
        put(shape["Cube"], cx + 1165 * c, 1165 * s, z + 470, math.degrees(t), "Palace", (.5, 1.95, 6.2), mat=M["cut"])
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s, q = math.cos(t), math.sin(t), t + math.pi / n
        hot = MOMENT != "ash" and i % 3
        many(shape["Cube"], cx + 1196 * c, 1196 * s, z + 440, math.degrees(t) + 90, scale=(2.1, .2, 3.6), mat=M["glow" if hot else "dark"])
        stone("arch_stone_modular_04", cx + 1215 * c, 1215 * s, z + 430, math.degrees(t) + 90, "Palace", (.95, 1.0, 1.1))
        stone("column_stone_01", cx + 1235 * math.cos(q), 1235 * math.sin(q), z + 160, math.degrees(q), "Palace", (1.3, 1.3, 2.75))
        if hot and c < .2:
            fire("Big_Smoke" if MOMENT == "fire" else "Big_Simple", cx + 1235 * c, 1235 * s, z + 330, 3.6)
    for i in range(40):
        t = math.pi * 2 * i / 40
        put(shape["Cube"], cx + 1215 * math.cos(t), 1215 * math.sin(t), z + 780, math.degrees(t), "Palace", (1.5, 2.15, 1.2), mat=M["smooth"])
    dome(cx, 0, z + 830, 1170, .92, 24, 12, hollow=True,
         hole=lambda t, e: abs(t - 142 + 6 * math.sin(e)) < (34 if MOMENT == "ash" else 24) and 22 < e < 76)      # burned through: the sun falls in
    top = z + 830 + 1170 * .92
    disc(cx, 0, top - 25, 260, 60, "smooth", "Palace")
    ring("column_stone_01", cx, 0, top + 30, 190, 8, scale=(1, 1, 1.5), folder="Palace")
    disc(cx, 0, top + 325, 240, 40, "smooth", "Palace")
    dome(cx, 0, top + 360, 215, 1.1, 8, 6)
    put(shape["Cone"], cx, 0, top + 680, 0, "Palace", (.4, .4, 2.4), mat=M["copper"])
    if MOMENT != "ash":                                         # the smoke you see from everywhere
        for x, y, zz, size in ((X + 700, -1500, TERRACE + 1150, 7), (X + 900, -2100, TERRACE + 1150, 8), (cx - 900, 900, z + 700, 6)):
            fire("Big_Smoke", x, y, zz, size, 900 if MOMENT == "fire" else 0, 6000)
            smoke(x + 150, y, zz + 100, size * .62, size > 7)


def smoke(x, y, z, scale, thick=True):
    """A column of black smoke with fire at its foot."""
    n = "1_6_Nsmoke2_vg2_pt"
    m = u.load_asset("/Game/M5VFXVOL2/Materials/Master/Smoke1_Mat")
    if "TownSoot" not in [str(p) for p in L.get_scalar_parameter_names(m)]:     # the pack's smoke turns white in full sun
        was = L.get_material_property_input_node(m, u.MaterialProperty.MP_BASE_COLOR)
        pin = L.get_material_property_input_node_output_name(m, u.MaterialProperty.MP_BASE_COLOR)
        soot = L.create_material_expression(m, u.MaterialExpressionScalarParameter, 200, -300)
        soot.set_editor_property("parameter_name", "TownSoot")
        soot.set_editor_property("default_value", .16)
        mul = L.create_material_expression(m, u.MaterialExpressionMultiply, 400, -300)
        L.connect_material_expressions(was, pin, mul, "A")
        L.connect_material_expressions(soot, "", mul, "B")
        L.connect_material_property(mul, "", u.MaterialProperty.MP_BASE_COLOR)
        L.recompile_material(m)
        E.save_loaded_asset(m, only_if_is_dirty=False)
    a = actors.spawn_actor_from_object(u.load_asset("/Game/M5VFXVOL2/Niagara/Reference/Smoke/" + n), u.Vector(x, y, z), u.Rotator())
    done(a, "Fire", (scale, scale, scale))


def great_hall(X):
    """Inside the palace: one round room open to the burning dome, ringed with columns. The last fight."""
    cx, r, top = X + 1500, 1450, TERRACE + 1120
    box(X + 60, cx + r + 200, -1700, 1700, -10, TERRACE, "floor", "Hall")
    box(X + 60, X + 120, -r, -455, TERRACE, top, "cut", "Hall")
    box(X + 60, X + 120, 455, r, TERRACE, top, "cut", "Hall")
    for s in (1, -1):
        box(X + 60, cx + r, s * r, s * (r + 60), TERRACE, top, "cut", "Hall")
    box(cx + r, cx + r + 60, -r - 60, r + 60, TERRACE, top, "cut", "Hall")
    n = 16
    for i in range(n):                                          # the ring that carries the dome
        t = 2 * math.pi * (i + .5) / n
        c, s = math.cos(t), math.sin(t)
        stone("column_stone_02", cx + 1130 * c, 1130 * s, TERRACE, math.degrees(t), "Hall", (2.2, 2.2, 3.35))
        q = 2 * math.pi * i / n
        put(shape["Cube"], cx + 1150 * math.cos(q), 1150 * math.sin(q), top - 170, math.degrees(q), "Hall", (1.7, 4.75, 3.3), mat=M["cut"])
        stone("trim_stone_rough_01", cx + 1060 * math.cos(q) - 225 * math.sin(q), 1060 * math.sin(q) + 225 * math.cos(q), top - 330, math.degrees(q) - 90, "Hall", (1.5, 1.4, 1.5), solid=False)
    for x in range(int(X + 60), int(cx + r), 145):              # the ceiling between the ring and the walls
        for y in range(-r, r, 145):
            if math.hypot(x + 72 - cx, y + 72) > 1150:
                box(x, x + 145, y, y + 145, top - 30, top, "cut", "Hall")
    for a in (-1, 1):                                           # tall windows, and what hides behind each side
        for k in range(5):
            f = Face(X + 420 + k * 480, a * (r - 4), 0 if a > 0 else 180)
            f.stone("window_stone_modular_05", -100 if a > 0 else -100, 0, TERRACE + 260, scale=(1.4, 1, 2.2), folder="Hall", solid=False)
            f.box(-100, 180, -6, 2, TERRACE + 260, TERRACE + 690, "glow" if MOMENT != "ash" and k % 2 else "dark", solid=False)
    for x, y, yaw in ((cx - 650, -480, 25), (cx - 620, 520, -20), (cx + 500, -560, 70), (cx + 520, 470, 100)):
        crate(x, y, TERRACE, 120, yaw, 1.5)
    stone("roof_stone_rough_01", cx + 850, -850, TERRACE - 10, 60, "Hall")
    put(u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Bell"), cx + 780, 700, TERRACE + 40, 30, "Hall", (3.4, 3.4, 3.4), roll=62)
    lamp(cx, 0, TERRACE + 2300, (1.0, .70, .42) if MOMENT != "ash" else (.85, .88, 1.0), {"fire": 16, "ash": 60}.get(MOMENT, 45), 2600)
    for i in range(4):                                          # light: fires on the floor, or daylight through the dome
        t = math.pi / 4 + i * math.pi / 2
        x, y = cx + 980 * math.cos(t), 980 * math.sin(t)
        if MOMENT != "ash":
            fire("Medium", x, y, TERRACE + 6, 1.8, 60 if MOMENT == "fire" else 150, 2200)
    lamp(cx, 0, TERRACE + 1500, (1.0, .74, .48) if MOMENT != "ash" else (.85, .88, 1.0), {"fire": 90, "ash": 420}.get(MOMENT, 600), 4200)


# ------------------------------------------------------------------ the way in: road, market, canal
LOW, WEST, EAST = -400, -7400, -4400                            # the canal path, and the canal's two banks
MARKET = -11500                                                 # the town wall and its gate


def canal(burn):
    """Two low stone paths beside the water, a bridge over the top and a barge to cross by."""
    box(WEST - 60, EAST + 60, -9000, 9000, -480, -440, "street", "Canal")
    box(WEST + 750, EAST - 750, -9000, 9000, -440, -412, "water", "Canal", solid=False)
    for x0, x1 in ((WEST, WEST + 750), (EAST - 750, EAST)):
        box(x0, x1, -4200, 4200, -440, LOW, "street", "Canal")
    for x0, x1 in ((WEST - 60, WEST), (EAST, EAST + 60)):
        box(x0, x1, -9000, 9000, -460, 0, "brick", "Canal")
    bridge = u.load_asset("/Game/Gothic_props_1/Static_meshes/SM_Bridge1")
    put(bridge, (WEST + EAST) / 2, 0, -700, 90, "Canal", mat=M["cut"])
    for x, yaw, o in ((WEST, 90, -14), (EAST, -90, -14)):      # rails, with gaps at the bridge and the stairs
        f = Face(x, 0, yaw)
        for a0, a1 in ((-3200, -540), (540, 1180), (1620, 3200)):
            rail(f, *((a0, a1) if yaw == 90 else (-a1, -a0)), o, 0)
    for x in (WEST + 210, EAST - 210):                          # stairs down to the water, both sides
        steps(x, 2000, -90, 400, -LOW, 820, LOW)                # they climb towards the bridge
        for i in range(1, 10):                                  # solid stone under them, so nobody walks beneath
            box(x - 200, x + 200, 1180, 2000 - i * 82, LOW + (i - 1) * 40 - 20, LOW + i * 40 - 32, "brick", "Canal")
    for x, yaw in ((-6350, 3), (-5450, -2)):                    # two moored barges make the low crossing
        for i in range(12):
            many(plank(), *Face(x, 2650, yaw).at(0, -165 + i * 30), LOW + 2, yaw, scale=(3.15, 1.3, 2.5))
        box(x - 470, x + 470, 2465, 2835, -440, LOW - 6, "canvas", "Canal")
        crate(x + 180, 2560, LOW + 6, 95, yaw + 10, 1.3)
    for x, y, size, yaw, long in ((WEST + 350, -900, 115, 8, 1.4), (EAST - 330, 900, 115, 95, 1.5), (EAST - 420, -1500, 110, 20, 1.3), (WEST + 420, 900, 110, 60, 1.2)):
        crate(x, y, LOW, size, yaw, long)
    for x, y, size, yaw, long in ((-7650, -700, 115, 5, 1.5), (-7650, 900, 110, 90, 1.4), (-4100, -900, 120, 85, 1.6), (-4150, 800, 115, 95, 1.5), (-4050, -2300, 115, 20, 1.4)):
        crate(x, y, 0, size, yaw, long)
    wagon(-3800 - 250, -2850, 12, True)
    house(-7900, -3200, 90, 4, 3, burning=burn)
    house(-7900, 1880, 90, 4, 2, burning=burn)
    box(-8000, -7900, -1800, -1400, 0, 700)
    house(-2470, -D - 1190, 180, 5, 3, burning=burn)
    house(-4400, D + 560, 0, 4, 3, burning=burn)


def market(burn):
    """A narrow street of stalls between the town gate and the canal. Two shops let you go round the fight."""
    x0, x1 = MARKET, -7900
    house(x0 + 20, 550, 0, 2, 3, burning=burn)                  # north side: house, shop, house, shop
    shop(x0 + 720 + 20, 550, 0, 2, 850, "red")
    house(x0 + 1790 + 20, 550, 0, 1, 3, deep=850, burning=burn, door=False)
    shop(x0 + 2140 + 20, 550, 0, 3, 850, "blue")
    house(x0 + 3210 + 20, 550, 0, 1, 2, deep=850, burning=burn, door=False)
    for n, at, floors in ((4, 0, 3), (3, 1400, 2), (3, 2450, 3)):   # the far side of the lane behind them
        house(x0 + at, 1850, 0, n, floors, burning=burn)
    house(x0 + 1400, -550, 180, 4, 2, burning=burn)             # south side
    shop(x0 + 2450, -550, 180, 2, 850, "blue")
    house(x0 + 3500, -550, 180, 3, 3, burning=burn)
    for x, y, yaw, cloth in ((-10900, 250, 4, "blue"), (-10250, -300, 176, "red"), (-9500, 290, -3, "canvas"), (-8900, -280, 183, "blue"), (-8350, 260, 2, "red")):
        stall(x, y, yaw, cloth)
    wagon(-9950, 60, 78, False)
    for x, y, size, yaw, long in ((-10600, 60, 110, 20, 1.2), (-9150, 20, 115, 70, 1.4), (-8200, -150, 110, 12, 1.5), (-9600, 1620, 110, 10, 1.3), (-8500, 1580, 115, 80, 1.3)):
        crate(x, y, 0, size, yaw, long)
    for i, (x, y, n) in enumerate(((-11200, -380, 3), (-9700, -420, 4), (-8050, 420, 3), (-10400, 1650, 3))):
        barrels(x, y, n, 20 + i)


def gate_road():
    """Where you start: a cypress road, safe, with the burning dome framed in the town gate."""
    x0 = -14900
    for s in (1, -1):
        box(x0, MARKET - 160, s * 700, s * 760, 0, 260, "brick", "Gate")
        for x in range(x0 + 250, MARKET - 300, 620):
            cypress(x, s * 900, 980 + (x * 7 % 160))
        box(MARKET - 160, MARKET, s * 420, s * 4200, 0, 820, "brick", "Gate")
        stone("column_stone_02", MARKET - 90, s * 400, 0, 0, "Gate", (2.2, 2.2, 1.9))
        for k in range(8):
            box(MARKET - 170, MARKET + 10, s * (470 + k * 260), s * (600 + k * 260), 820, 930, "cut", "Gate")
    f = Face(MARKET - 90, 400, -90)
    f.stone("arch_stone_modular_03", 0, 0, 380, scale=(2.286, 2.6, 1.9), folder="Gate")
    f.box(-60, 860, -80, 80, 760, 1060, "cut")
    course(f, -60, 860, 1050, out=90)
    wagon(-12600, -430, 14, True)
    crate(-13300, 420, 0, 115, 25, 1.4)
    barrels(-12300, 470, 3, 31)


def tower(x, y, h=1850):
    """The bell tower."""
    for k in range(4):
        w, z0, z1 = 330 - k * 8, k * h / 4, (k + 1) * h / 4
        box(x - w, x + w, y - w, y + w, z0, z1, "cut", "Tower")
        for yaw in (0, 90, 180, 270):
            f = Face(x, y, yaw)
            for s in (1, -1):
                f.stone("pillar_stone_fence_01", s * (w - 25), w, z0, scale=(1.3, 1.3, 2.06), folder="Tower")
            course(f, -w - 20, w + 20, z1 - 14, out=w + 24)
            if k:
                f.stone("window_stone_modular_08", 0, w + 6, z0 + 130, folder="Tower")
                f.box(-50, 50, w - 20, w + 3, z0 + 130, z0 + 300, "dark", solid=False)
    box(x - 350, x + 350, y - 350, y + 350, h, h + 40, "smooth", "Tower")
    for yaw in (0, 90, 180, 270):
        f = Face(x, y, yaw)
        f.stone("arch_stone_modular_01", -230, 290, h + 40, scale=(1.84, 1.1, 1.5), folder="Tower")
        f.stone("column_stone_01", 290, 290, h + 40, scale=(1.5, 1.5, 2.6), folder="Tower")
    put(u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Bell"), x, y, h + 170, 0, "Tower", (2.2, 2.2, 2.2))
    box(x - 360, x + 360, y - 360, y + 360, h + 560, h + 620, "smooth", "Tower")
    disc(x, y, h + 620, 270, 130, "wall", "Tower")
    dome(x, y, h + 750, 265, 1.15, 12, 8, "Tower")
    put(shape["Cone"], x, y, h + 1130, 0, "Tower", (.5, .5, 2.2), mat=M["copper"])


def cover():
    """Something to hide behind every 8 to 12 metres. Only the wagons are taller than a standing player."""
    fountain(150, 0, {"day": "fall_day", "fire": "fall_fire"}.get(MOMENT))
    for x, y, yaw, covered in ((-1150, -820, 22, True), (1250, 900, -158, True), (-900, 1050, 95, False)):
        wagon(x, y, yaw, covered)
    for x, y, size, yaw, long in ((-1500, -300, 115, 12, 1), (-1490, -175, 95, 40, 1), (-620, -1300, 120, 5, 1.5), (-350, 1250, 110, -20, 1.5),
                                  (900, -850, 120, 30, 1.6), (1040, -1000, 100, 12, 1), (1500, 60, 115, 90, 1.7), (-1900, 900, 115, 8, 1.4),
                                  (1650, -1400, 115, 0, 1.3), (350, -1500, 105, 60, 1.4), (500, 1450, 115, 15, 1.4), (1900, 1500, 120, 35, 1),
                                  (-1700, -2750, 115, 8, 1.5), (-200, -2900, 115, 80, 1.5), (1100, -2700, 115, 15, 1.5)):
        crate(x, y, 0, size, yaw, long)
    crate(900, -850, 120, 75, 55)
    for i, (x, y, n) in enumerate(((-1800, -1500, 4), (-2100, 320, 3), (1750, -700, 3), (760, 820, 2), (-480, -640, 2), (-900, -2880, 3), (1780, 1680, 4))):
        barrels(x, y, n, i)


def green():
    for x, y, h in ((2150, -1150, 1050), (2150, 1150, 1050), (2150, -1600, 900), (2150, 1600, 900), (3300, -1350, 1000), (3300, 1350, 1000)):
        cypress(x, y, h, TERRACE if x > 3000 else 0)
        disc(x, y, TERRACE if x > 3000 else 0, 75, 55, "smooth", "Plants")
    south, north = Face(W, -D, 180), Face(-W, D, 0)
    for i, (a0, a1, top) in enumerate(((60, 1200, 860), (1900, 2700, 640), (3600, 4850, 860))):
        vine(south, a0, a1, 330, top, i, .55)
    for i, (a0, a1) in enumerate(((300, 1100), (2500, 3300))):
        vine(north, a0, a1, 190, 470, 9 + i, .6)


def ruin(r):
    """What has fallen: a little by day, a lot on the morning after."""
    for _ in range({"day": 3, "fire": 10, "ash": 26}[MOMENT]):
        x, y = r.uniform(-2200, 2000), r.choice((-1, 1)) * r.uniform(1150, 1780)
        stone(r.choice(("wall_stone_top_02", "wall_stone_modular_01", "lip_stone_straight_02", "gable_stone_edge_02")), x, y, -4,
              r.uniform(0, 360), "Rubble", roll=r.choice((0, 0, 14, 90)), pitch=r.uniform(-8, 8))
        for _ in range(3):
            stone(r.choice(("floor_stone_slab_02", "floor_stone_slab_03", "floor_stone_slab_06")), x + r.uniform(-190, 190),
                  y + r.uniform(-140, 140), r.uniform(0, 8), r.uniform(0, 360), "Rubble", pitch=r.uniform(-14, 14), solid=False)
    if MOMENT == "fire":
        for x, y, s in ((-1150, -700, 1.8), (1650, -1400, 1.4), (-1800, -1500, 1.5), (500, 1450, 1.6), (1900, 1500, 1.5), (-900, -2700, 1.6), (1100, -2600, 1.3)):
            fire("Medium_Smoke", x, y, 90, s, 60, 1500)
        for x, y in ((-1500, 1500), (800, -1500), (-300, -1650), (1300, 1650)):
            fire("Floor_01", x, y, 4, 1.4, 25, 1000)
    if MOMENT == "ash":
        stone("roof_stone_rough_01", -300, -1500, -10, 25, "Rubble")
        stone("roof_stone_rough_01", -2000, 1350, -10, 200, "Rubble")
        for _ in range(12):
            prop("Ind_Sup_Beam_Wood_Old_04", r.uniform(-2000, 1800), r.choice((-1, 1)) * r.uniform(1200, 1700), r.uniform(14, 60),
                 r.uniform(0, 360), (1.2, 1.2, 1.4), "Rubble", pitch=r.uniform(-12, 12))
        for x, y in ((-1500, 1500), (800, -1500), (1300, 1500), (-900, -2700)):
            fire("Small_Smoke", x, y, 10, 1.2, 8, 700)


def skyline(r):
    """Roofs and hills beyond, never reached."""
    for x, y, yaw, n, floors in ((-1800, 3400, 0, 5, 4), (300, 3600, 0, 5, 3), (1900, 3500, 0, 3, 4), (1150, -4300, 180, 5, 4), (2900, -4200, 180, 4, 5),
                                 (4900, -3300, -90, 4, 4), (4900, 5300, -90, 4, 4)):
        house(x, y, yaw, n, floors, deep=900, burning=.5 if MOMENT == "fire" else 0, door=False)
    n = "Des_Wes_Rock_Sand_Weathered_25"
    rock = u.load_asset("/Game/Scene_OldMine/Assets/Megascans/3D_Assets/%s/SM_%s" % (n, n))
    if rock:
        for x, y, s, h in ((19000, 9500, 46, 95), (17000, -11000, 50, 70), (23000, 1500, 60, 60), (8000, 16500, 48, 80), (3000, -17500, 52, 70), (-30000, 5000, 60, 60)):
            put(rock, x, y, -300, r.uniform(0, 360), "Hills", (s, s, h), mat=M["hill"], solid=False)


def air():
    """Light, sky, haze and exposure: most of what makes one moment different from another."""
    (yaw, pitch), power, colour, tint, fill, haze, hcol, bias, sat = {
        # sun yaw, pitch; strength, colour; sky tint; sky fill; haze, haze colour; exposure; colour strength
        "day":  ((-38, -38), 9.0, (1.0, .83, .62), (1.0, 1.0, 1.0), 4.6, .005, (.28, .25, .20), 1.1, 1.1),
        "dawn": ((-168, -11), 7.0, (1.0, .70, .48), (1.0, .92, .92), 5.0, .018, (.30, .24, .21), 1.6, 1.05),
        "dusk": ((24, -12), 8.5, (1.0, .60, .32), (.92, .86, 1.0), 4.8, .010, (.22, .16, .14), 1.65, 1.08),
        "fire": ((150, -24), .55, (.45, .60, 1.0), (.02, .03, .06), 1.2, .022, (.085, .032, .012), 1.9, 1.1),
        "ash":  ((62, -11), 6.5, (1.0, .78, .62), (.85, .82, .85), 3.6, .030, (.30, .27, .26), 1.75, .7),
    }[LIGHT]
    s = spawn(u.DirectionalLight, 0, 0, 3000, "Lights", yaw, pitch).light_component
    s.set_mobility(u.ComponentMobility.MOVABLE)
    s.set_intensity(power)
    s.set_light_color(u.LinearColor(*colour))
    setp(s, "atmosphere_sun_light", True)
    setp(s, "volumetric_scattering_intensity", 1.5)
    sky = spawn(u.SkyAtmosphere, 0, 0, 0, "Lights").get_component_by_class(u.SkyAtmosphereComponent)
    setp(sky, "sky_luminance_factor", u.LinearColor(*tint))
    spawn(u.VolumetricCloud, 0, 0, 0, "Lights")
    k = spawn(u.SkyLight, 0, 0, 1500, "Lights").light_component
    k.set_mobility(u.ComponentMobility.MOVABLE)
    setp(k, "real_time_capture", True)
    k.set_intensity(fill)
    f = spawn(u.ExponentialHeightFog, 0, 0, 100, "Lights").component
    setp(f, "fog_density", haze)
    setp(f, "fog_height_falloff", .08)
    setp(f, "fog_inscattering_luminance", u.LinearColor(*hcol))
    setp(f, "enable_volumetric_fog", True)
    pp = spawn(u.PostProcessVolume, 0, 0, 0, "Lights")
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for name, val in (("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL), ("auto_exposure_apply_physical_camera_exposure", False),
                      ("auto_exposure_bias", bias), ("bloom_intensity", .5), ("vignette_intensity", .35),
                      ("color_saturation", u.Vector4(sat, sat, sat, 1)), ("color_contrast", u.Vector4(1.06, 1.06, 1.06, 1)),
                      ("local_exposure_shadow_contrast_scale", .75), ("local_exposure_highlight_contrast_scale", .85)):
        setp(st, "override_" + name, True)
        setp(st, name, val)
    pp.set_editor_property("settings", st)


def closed(moment):
    """Each hour opens a different part of the town. The mission (road) opens all of it."""
    def wall(x, y0=-3250, y1=3250):
        solid(x, (y0 + y1) / 2, -450, 20, y1 - y0, 4500)
    if moment == "dawn":                                        # the market
        barricade(-11560, -330, 330)
        wall(-7420)
        barricade(-7350, -270, 270)
        barricade(-7420, 1180, 1620)
    elif moment == "dusk":                                      # the canal
        wall(-7970)
        barricade(-7990, -530, 530)
        barricade(-7990, 1380, 1840)
        barricade(-3500, -320, 320)
        wall(-3420)
    elif moment in ("day", "ash"):                              # the square
        barricade(-3440, -320, 320)
        wall(-3500)
    elif moment == "fire":                                      # the palace
        wall(1640)
        barricade(1600, -1900, 1900)
        barricade(1600, -3100, -2440)


def build(moment, name):
    global MOMENT, LIGHT
    MOMENT, LIGHT = moment if moment in ("fire", "ash") else "day", "day" if moment == "road" else moment
    path = MAPS + name
    if E.does_asset_exist(path):
        levels.load_level(path)
        for a in actors.get_all_level_actors():
            if TAG in a.get_editor_property("tags"):
                actors.destroy_actor(a)
    elif not levels.new_level(path):
        raise RuntimeError(path)
    random.seed(11)                                             # the same town every time
    r = random.Random(5)
    burn = {"fire": .75, "ash": 0, "dawn": .03, "dusk": .3}.get(moment, .12)
    ground()
    south_side(burn)
    north_side(burn)
    west_side(burn)
    palace(burn)
    tower(3450, 3150, 2650)
    cover()
    canal(burn)
    market(burn)
    gate_road()
    if moment != "ash":
        green()
    ruin(r)
    skyline(r)
    air()
    for leg, x, y, z, post in ((0, -11750, 330, 0, 1), (0, -11750, -330, 0, 1), (1, -10620, -480, 0, 1), (1, -10620, 480, 0, 1),
                               (2, -7560, 640, 0, 1), (2, -7560, -640, 0, 1), (3, -4230, 640, 0, 1), (3, -4230, -640, 0, 1),
                               (4, -2780, 520, 0, 1), (4, -2780, -520, 0, 1), (5, 2330, 1360, TERRACE + 200, 0), (5, 2330, -1360, TERRACE + 200, 0),
                               (6, 3250, 640, TERRACE, 1), (6, 3250, -640, TERRACE, 1)):
        relit(leg, x, y, z, post)
    lamp(5100, 0, TERRACE + 1300, (1.0, .80, .52), 160 if moment == "fire" else 700, 3200).set_editor_property("tags", [TAG, "Relit7"])    # and the dome, last
    for x0, x1, y0, y1 in ((-4400, 4600, -3150, -3130), (-4400, 4600, 2500, 2520), (3690, 3710, -3150, -2440), (3690, 3710, 2440, 2520),
                           (-14920, -14900, -800, 800), (-14900, -11500, 780, 800), (-14900, -11500, -800, -780),
                           (-11500, -7900, 1860, 1880), (-11500, -7900, -1420, -1400), (-7920, -7900, 1860, 3220), (-7920, -7900, -3220, -1400),
                           (-7920, -4380, 3200, 3220), (-7920, -4380, -3220, -3200), (-4400, -4380, 2500, 3220), (-4400, -4380, -3220, -3130)):
        solid((x0 + x1) / 2, (y0 + y1) / 2, -450, x1 - x0, y1 - y0, 4500)               # unseen walls: nobody leaves the town
    closed(moment)
    starts = {"dawn": ((-11250, -200, 0), (-11250, 0, 0), (-11250, 200, 0), (-11050, -60, 0)), "dusk": ((-7720, -200, 0), (-7720, 0, 0), (-7720, 200, 0), (-7850, 330, 0)),
              "fire": ((1950, -420, 0), (1950, -150, 0), (1950, 150, 0), (2050, 620, 0))}
    for x, y, yaw in starts.get(moment, ((-2150, -250, 0), (-2150, 150, 0), (-2300, -650, 10), (-2300, 560, -10))):
        spawn(u.PlayerStart, x, y, 110, "Starts", yaw)
    if moment != "fire":                                        # daylight bounced off the square into the arcades
        for x in range(-2100, 2400, 600):
            for y in (-D - 250, D + 250):
                lamp(x, y, 250, (1.0, .80, .58), 9 if moment == "day" else 7, 900)
    flush()
    if not levels.save_current_level():
        raise RuntimeError("could not save " + path)
    log("saved %s with %d pieces" % (path, len(actors.get_all_level_actors())))


try:
    make_materials()
    make_plants()
    want = os.environ.get("FB_TOWN", "road,dawn,day,dusk,fire,ash").split(",")
    for moment, name in (("day", "L_Town"), ("road", "L_TownRoad"), ("dawn", "L_TownDawn"), ("dusk", "L_TownDusk"), ("fire", "L_TownFire"), ("ash", "L_TownAsh")):
        if moment in want:
            build(moment, name)
    log("DONE")
except Exception:
    u.log_error("FB_TOWN " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
