# Lays out THE WORLD BELL (docs/WORLD_BELL.md): one place, two levels.
#   L_TownBell       day:   the bell hangs high, the middle is open, its weights plug the Low Road
#   L_TownBellNight  night: the bell is down and is a room with four doors, its weights are up, the Low Road is open
# The great pieces come from art/source/world_bell (Blender), everything else from town_kit.py.
#   .\tools\ue-bell.ps1 [-Hours day,night] [-Import]
# Running it again REPLACES every piece tagged TW in these two maps and nothing else. It never saves the town's own assets.
# Sun House and its yard are +X, Moon House -X, the High Walk +Y, the Low Road -Y. Both halves mirror each other.
import json
import math
import os
import random
import sys
import traceback
import unreal as u

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.modules.pop("town_kit", None)
import town_kit as tk                                           # noqa: E402
from town_kit import *                                          # noqa: E402,F403

# Outside /Game/Firebird on purpose: that folder is packed into every version of the game (docs/WORLD_BELL.md, "Landing it").
MAPS, OURS, PACK = "/Game/FirebirdBell/", "/Game/FirebirdBell/Materials", "/Game/FirebirdBell/Pieces/"
SRC = os.path.join(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()), "WorldBell")
SKY = "D:/TE-Code/ProductOS/GamesOS/engine/lila-foundation/data/firmament.json"
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
NIGHT = False
LIVE = False                                                    # the day map: the bell comes down during the round (FBBellDrop.cpp)
HALF, SOUTH, NORTH = 5400, -3700, 3700                          # the floor: 108 by 74 metres
HIGH, LOW = 420, -460                                           # the High Walk and the Low Road
B = {}                                                          # the great pieces


# ------------------------------------------------------------------ materials of our own
def graph(name):
    was, tk.MATS = tk.MATS, OURS
    m = tk.new_material(name)
    tk.MATS = was

    def ex(c, x, y, **kw):
        e = L.create_material_expression(m, c, x, y)
        for k, v in kw.items():
            e.set_editor_property(k, v)
        return e
    return m, ex, L.connect_material_expressions


def colour3(ex, v, x, y):
    return ex(u.MaterialExpressionConstant3Vector, x, y, constant=u.LinearColor(v[0], v[1], v[2], 0))


def noise_at(ex, link, size, y, levels_=4, squash=(1, 1, 1)):
    n = ex(u.MaterialExpressionNoise, -600, y, scale=1.0 / size, levels=levels_, output_min=0.0, output_max=1.0)
    f = ex(u.MaterialExpressionMultiply, -780, y)
    link(ex(u.MaterialExpressionWorldPosition, -950, y), "", f, "A")
    link(colour3(ex, squash, -950, y + 100), "", f, "B")
    link(f, "", n, "Position")
    return n


def mix(ex, link, a, b, t, y, x=-200):
    m = ex(u.MaterialExpressionLinearInterpolate, x, y)
    link(colour3(ex, a, x - 200, y), "", m, "A")
    link(colour3(ex, b, x - 200, y + 90), "", m, "B")
    link(t, "", m, "Alpha")
    return m


def blend(name, dark, light, size, rough=(.3, .6), metal=0.0, glow=0.0, squash=(1, 1, 1), sharp=(.35, .65)):
    """Two colours in worn patches, `size` centimetres wide. Old gold, bronze and ice are all this."""
    m, ex, link = graph(name)
    step = ex(u.MaterialExpressionSmoothStep, -420, 0, const_min=sharp[0], const_max=sharp[1])
    link(noise_at(ex, link, size, 0, 5, squash), "", step, "Value")
    col = mix(ex, link, dark, light, step, 0)
    fine = noise_at(ex, link, size / 9, 500, 3, squash)
    worn = ex(u.MaterialExpressionLinearInterpolate, -200, 500, const_a=.78, const_b=1.18)
    link(fine, "", worn, "Alpha")
    out = ex(u.MaterialExpressionMultiply, 0, 0)
    link(col, "", out, "A")
    link(worn, "", out, "B")
    P = u.MaterialProperty
    L.connect_material_property(out, "", P.MP_BASE_COLOR)
    r = ex(u.MaterialExpressionLinearInterpolate, 0, 300, const_a=rough[0], const_b=rough[1])
    link(fine, "", r, "Alpha")
    L.connect_material_property(r, "", P.MP_ROUGHNESS)
    if metal:
        L.connect_material_property(ex(u.MaterialExpressionConstant, 0, 400, r=metal), "", P.MP_METALLIC)
    if glow:
        g = ex(u.MaterialExpressionMultiply, 150, 600, const_b=glow)
        link(out, "", g, "A")
        L.connect_material_property(g, "", P.MP_EMISSIVE_COLOR)
    return finish(m)


def shine(name, colour, power):
    """Light you can see from far off: a star, a lit window."""
    m, ex, link = graph(name)
    m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    L.connect_material_property(colour3(ex, [v * power for v in colour], -200, 0), "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    return finish(m)


def moon_face():
    m, ex, link = graph("M_WB_Moon")
    m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
    step = ex(u.MaterialExpressionSmoothStep, -420, 0, const_min=.36, const_max=.62)
    link(noise_at(ex, link, 9000, 0, 6), "", step, "Value")
    L.connect_material_property(mix(ex, link, (.40, .39, .40), (1.5, 1.42, 1.26), step, 0), "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    return finish(m)


def water_sheet(name, light):
    """Great falls of water seen from far off."""
    m, ex, link = graph(name)
    m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", u.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    f = ex(u.MaterialExpressionMultiply, -900, 0)
    link(ex(u.MaterialExpressionWorldPosition, -1100, 0), "", f, "A")
    link(colour3(ex, (1, 1, .03), -1100, 100), "", f, "B")
    mv = ex(u.MaterialExpressionMultiply, -900, 250)
    link(ex(u.MaterialExpressionTime, -1100, 250), "", mv, "A")
    link(colour3(ex, (0, 0, 46), -1100, 330), "", mv, "B")
    at = ex(u.MaterialExpressionAdd, -740, 0)
    link(f, "", at, "A")
    link(mv, "", at, "B")
    n = ex(u.MaterialExpressionNoise, -600, 0, scale=.011, levels=4, output_min=0.0, output_max=1.0)
    link(at, "", n, "Position")
    s = ex(u.MaterialExpressionSmoothStep, -420, 0, const_min=.34, const_max=.74)
    link(n, "", s, "Value")
    o = ex(u.MaterialExpressionMultiply, -200, 0, const_b=.8)
    link(s, "", o, "A")
    L.connect_material_property(o, "", u.MaterialProperty.MP_OPACITY)
    L.connect_material_property(colour3(ex, [c * light for c in (.86, .95, 1.0)], -200, 200), "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    return finish(m)


def our_stone(name, piece, size, tint, rough=1.0, grime=.45, wet=0.0):
    was, tk.MATS = tk.MATS, OURS
    m = tk.world_stone(name, piece, size, tint, rough, grime, wet)
    tk.MATS = was
    return m


def materials():
    names = {"wall": "Wall", "smooth": "Smooth", "cut": "Cut", "brick": "Brick", "red": "RedCloth", "blue": "BlueCloth", "step": "Step", "floor": "Floor",
             "street": "Street", "roof": "Roof", "copper": "Copper", "canvas": "Canvas", "dark": "Dark", "water": "Water", "leaf": "Leaf", "flower": "Flower",
             "cypress": "Cypress", "inside": "DomeInside"}
    for k, n in names.items():                                  # the town's own materials, as they are
        M[k] = u.load_asset("%s/M_TW_%s" % (tk.MATS, n))
        if not M[k]:
            raise RuntimeError("build the town first: no M_TW_" + n)
    M["gold"] = blend("M_WB_Gold", (.62, .37, .12), (.98, .66, .27), 340, (.2, .42), .95, sharp=(.2, .8))
    M["bronze"] = blend("M_WB_Bronze", (.27, .23, .13), (.62, .34, .14), 620, (.26, .5), .88, squash=(1, 1, .22), sharp=(.22, .72))
    M["iron"] = blend("M_WB_Iron", (.045, .04, .036), (.15, .11, .08), 90, (.4, .7), .8)
    M["ice"] = blend("M_WB_Ice", (.34, .50, .60), (.88, .95, 1.0), 9000, (.25, .6), squash=(1, 1, .22), glow=.05)
    M["far_stone"] = blend("M_WB_FarStone", (.46, .34, .22), (.82, .64, .45), 2600, (.8, .95))
    M["far_copper"] = blend("M_WB_FarCopper", (.07, .20, .15), (.15, .34, .25), 2200, (.45, .7), .3)
    M["bark"] = our_stone("M_WB_Bark", "wall_stone_rough_03", 5200, (2.3, 1.85, 1.4), grime=.45)
    M["giant"] = our_stone("M_WB_Giant", "wall_stone_rough_04", 1500, (3.6, 3.0, 2.35), grime=.35)
    L.set_material_usage(M["giant"], u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    E.save_loaded_asset(M["giant"], only_if_is_dirty=False)
    M["fort"] = our_stone("M_WB_Fort", "wall_stone_rough_04", 900, (3.7, 2.95, 2.15), grime=.3)
    M["cut"] = our_stone("M_WB_Cut", "wall_stone_rough_04", 420, (3.6, 2.85, 2.05), grime=.25)
    M["wall"] = our_stone("M_WB_Wall", "wall_stone_rough_02", 330, (3.1, 2.45, 1.78), grime=.25)
    M["smooth"] = our_stone("M_WB_Smooth", "texture_stone_smooth_01", 300, (4.1, 3.25, 2.4), grime=.25)
    M["court"] = our_stone("M_WB_Court", "floor_stone_03", 560, (3.3, 2.65, 2.0), .62, grime=.2, wet=.16)
    M["wood"] = M["roof"]
    M["star"], M["lit"] = shine("M_WB_Star", (1.0, .90, .72), 9), shine("M_WB_LitWindow", (1.0, .56, .20), 3.2)
    M["moon"] = moon_face()
    M["falls"], M["falls_night"] = water_sheet("M_WB_Falls", 1.5), water_sheet("M_WB_FallsNight", .10)


def own_gilded(mesh):
    """The town's warmed copy of a scanned material; if the town never made one, ours goes in our own folder."""
    src = mesh.get_material(0)
    name = "MI_TW_" + src.get_name().replace("MI_", "")
    if name not in tk._gilded:
        town, ours = tk.MATS + "/" + name, OURS + "/" + name
        mi = u.load_asset(town) if E.does_asset_exist(town) else None
        if not mi:
            mi = u.load_asset(ours) if E.does_asset_exist(ours) else tools.create_asset(name, OURS, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
            L.set_material_instance_parent(mi, src)
            L.set_material_instance_vector_parameter_value(mi, "BaseColor Tint", u.LinearColor(GOLD[0], GOLD[1], GOLD[2], 1))
            for k, v in (("Brightness", 2.0), ("Saturation", .85)):
                L.set_material_instance_scalar_parameter_value(mi, k, v)
            L.update_material_instance(mi)
            E.save_loaded_asset(mi, only_if_is_dirty=False)
        tk._gilded[name] = mi
    return tk._gilded[name]


tk.gilded = own_gilded

SLOTS = {"stone": "fort", "gold": "gold", "bronze": "bronze", "copper": "copper", "iron": "iron", "bark": "bark", "ice": "ice", "window": "dark",
         "canvas": "canvas", "red": "red", "wood": "wood"}


def slot_name(slot):
    return str(slot.material_slot_name).split(".")[0]


def pieces(fresh):
    nanite = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    for f in sorted(os.listdir(SRC)) if fresh or not E.does_directory_exist(PACK) else []:
        if not f.endswith(".fbx"):
            continue
        ui = u.FbxImportUI()
        ui.import_mesh, ui.import_as_skeletal, ui.import_materials, ui.import_textures, ui.import_animations = True, False, False, False, False
        d = ui.static_mesh_import_data
        d.combine_meshes, d.auto_generate_collision, d.normal_import_method = True, False, u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        t = u.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = os.path.join(SRC, f), PACK[:-1], f[:-4]
        t.automated, t.replace_existing, t.save, t.options = True, True, False, ui
        tools.import_asset_tasks([t])
        m = u.load_asset(PACK + f[:-4])
        s = nanite.get_nanite_settings(m)
        s.set_editor_property("enabled", f[:-4] != "SM_WB_Link")
        s.set_editor_property("fallback_percent_triangles", 1.0 if f[:-4] in ("SM_WB_Bell", "SM_WB_Pylon", "SM_WB_Star") else .2)
        nanite.set_nanite_settings(m, s, True)
        m.get_editor_property("body_setup").set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        for i, slot in enumerate(m.static_materials):
            m.set_material(i, M[SLOTS.get(slot_name(slot), "fort")])
        E.save_loaded_asset(m, only_if_is_dirty=False)
        b = m.get_bounds().box_extent
        log("piece %s %d x %d x %d cm, %s" % (f, b.x * 2, b.y * 2, b.z * 2, [slot_name(x) for x in m.static_materials]))
    for p in E.list_assets(PACK[:-1]):
        n = p.split(".")[-1]
        if n.startswith("SM_WB_"):
            B[n[6:]] = u.load_asset(p)


def big(name, x, y, z, yaw=0, scale=1.0, folder="Great", solid=False, dress=None, pitch=0, roll=0, shadow=True):
    """A great piece; `dress` swaps materials by slot name."""
    m = B[name]
    a = put(m, x, y, z, yaw, folder, scale if isinstance(scale, tuple) else (scale,) * 3, pitch=pitch, roll=roll, solid=solid)
    for i, slot in enumerate(m.static_materials):
        if dress and slot_name(slot) in dress:
            a.static_mesh_component.set_material(i, M[dress[slot_name(slot)]])
    a.static_mesh_component.set_cast_shadow(shadow)
    return a


# ------------------------------------------------------------------ helpers for a mirrored place
def both(fn):
    """Builds a thing for the Sun side (s = 1) and for the Moon side (s = -1)."""
    for s in (1, -1):
        fn(s)


def slab(x0, x1, y0, y1, z0, z1, mat, holes=(), folder="Floor"):
    """A floor with square holes in it."""
    xs = sorted({x0, x1, *[v for h in holes for v in h[:2] if x0 < v < x1]})
    for a, b in zip(xs, xs[1:]):
        at = y0
        for lo, hi in sorted((h[2], h[3]) for h in holes if h[0] <= a and h[1] >= b) + [(y1, y1)]:
            if lo > at:
                box(a, b, at, lo, z0, z1, mat, folder)
            at = max(at, hi)


def block(x, y, sx, sy, h, yaw=0, z=0, mat="cut"):
    """Cover: a carved stone block with a lip and a gold band."""
    f = Face(x, y, yaw)
    f.box(-sx / 2, sx / 2, -sy / 2, sy / 2, z, z + h - 12, mat)
    f.box(-sx / 2 - 8, sx / 2 + 8, -sy / 2 - 8, sy / 2 + 8, z + h - 12, z + h, "smooth")
    f.box(-sx / 2 - 3, sx / 2 + 3, -sy / 2 - 3, sy / 2 + 3, z + h * .3, z + h * .3 + 9, "gold", solid=False)


def lantern(x, y, z=0, post=True, ring_=0, strength=60, radius=1500):
    """A brass street lantern. Those with a ring number wait, dark, for a won wave (Relit1 to Relit3)."""
    if post:
        disc(x, y, z, 34, 26, "cut", "Lanterns")
        stone("column_stone_01", x, y, z + 20, 0, "Lanterns", (.72, .72, 1.3))
        z += 262
    m = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Lantern")
    lit = NIGHT and not ring_
    a = put(m, x, y, z, 0, "Lanterns", (1.6, 1.6, 1.6), solid=False)
    for i, s in enumerate(m.static_materials):
        if not lit and ("Amber" in slot_name(s) or "Glow" in slot_name(s)):
            a.static_mesh_component.set_material(i, M["dark"])
    if ring_:
        b = put(m, x, y, z - 1, 0, "Lanterns", (1.62, 1.62, 1.62), solid=False)
        for i in (b, lamp(x, y, z + 70, (1.0, .70, .36), strength if NIGHT else strength * 3, radius)):
            i.set_editor_property("tags", [TAG, "Relit%d" % ring_])
    elif lit:
        lamp(x, y, z + 70, (1.0, .68, .34), strength, radius)


def brazier(x, y, z=0, size=1.0, light=260, radius=2600):
    """A bronze bowl of fire on a stone foot."""
    disc(x, y, z, 62 * size, 60 * size, "cut", "Fire")
    for k in range(4):
        disc(x, y, z + (60 + k * 13) * size, (38 + 15 * k) * size, 14 * size, "bronze", "Fire")
    fire("Big_Simple" if NIGHT else "Medium", x, y, z + 108 * size, 1.5 * size, light if NIGHT else 0, radius)


def mark(a, *tags):
    """Adds level tags that FBBellDrop.cpp reads; anything that moves must be movable."""
    a.set_editor_property("tags", list(a.get_editor_property("tags")) + [u.Name(t) for t in tags])
    if any(t.startswith("Lift:") for t in tags):
        a.root_component.set_mobility(u.ComponentMobility.MOVABLE)
    return a


def tagged(tags, fn, *args, **kw):
    """Runs a builder and tags every actor it made."""
    before = {a.get_name() for a in actors.get_all_level_actors()}
    fn(*args, **kw)
    for a in actors.get_all_level_actors():
        if a.get_name() not in before:
            mark(a, *tags)


def own_batch(mesh, mat, spots, at, tags):
    """Like town_kit.flush, but one actor of its own, with its origin at `at`, so it can move or swing."""
    subs, lib = u.get_engine_subsystem(u.SubobjectDataSubsystem), u.SubobjectDataBlueprintFunctionLibrary
    a = spawn(u.Actor, at[0], at[1], at[2], "Moving")
    top = subs.k2_gather_subobject_data_for_instance(a)[0]
    handle, _ = subs.add_new_subobject(u.AddNewSubobjectParams(parent_handle=top, new_class=u.InstancedStaticMeshComponent))
    c = lib.get_object(subs.k2_find_subobject_data_from_handle(handle))
    c.set_static_mesh(mesh)
    for i in range(mesh.get_num_sections(0)):
        c.set_material(i, mat)
    c.set_collision_profile_name("NoCollision")
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.add_instances(spots, False, True)
    return mark(a, *tags)


def hang(x, y, top, length, size, tags=()):
    """A straight chain down from a point, links every 150 cm times `size`, counted from the top so two chains line up."""
    step, spots = 150 * size, []
    for i in range(int(length / step)):
        spots.append(u.Transform(u.Vector(x, y, top - (i + .5) * step), u.Rotator(yaw=90 * (i % 2), pitch=0, roll=0), u.Vector(size, size, size)))
    if tags:
        own_batch(B["Link"], M["iron"], spots, (x, y, top), tags)
    else:
        for t in spots:
            v, q = t.translation, t.rotation.rotator()
            many(B["Link"], v.x, v.y, v.z, q.yaw, scale=(size, size, size), mat=M["iron"])


def chain(a, b, size=1.0, tags=()):
    """Great links from one point to another, every second one turned. With tags it is its own actor, its origin at `b`."""
    a, b = u.Vector(*a), u.Vector(*b)
    d = b - a
    far = d.length()
    n = max(1, int(far / (150 * size)))
    side = u.Vector(0, 1, 0) if abs(d.y) < .9 * far else u.Vector(1, 0, 0)
    spots = []
    for i in range(n):
        p = a + d * ((i + .5) / n)
        r = u.MathLibrary.make_rot_from_zx(d, side if i % 2 else d.cross(side))
        sc = (size, size, size * far / n / (150 * size))
        if tags:
            spots.append(u.Transform(p, r, u.Vector(*sc)))
        else:
            many(B["Link"], p.x, p.y, p.z, r.yaw, r.pitch, r.roll, sc, mat=M["iron"])
    if tags:
        own_batch(B["Link"], M["iron"], spots, (b.x, b.y, b.z), tags)


CROWN = 5560


def weight(x, y, sx, sy, h, low, high):
    """One of the bell's weights, on a chain from the crown. When the bell is up they are down, and the other way round."""
    z = high if NIGHT else low
    lift = ("Lift:%d" % (high - low),) if LIVE else ()
    mark(box(x - sx / 2, x + sx / 2, y - sy / 2, y + sy / 2, z, z + h, "cut", "Weights"), *lift)
    for k in (.12, .5, .84) if h > 200 else (.35,):
        mark(box(x - sx / 2 - 7, x + sx / 2 + 7, y - sy / 2 - 7, y + sy / 2 + 7, z + h * k, z + h * k + (26 if h > 200 else 16), "gold", "Weights", solid=False), *lift)
    t = math.atan2(y, x)
    ux, uy = -math.sin(t), math.cos(t)
    for k in (-1, 1):                                           # two chains, from its outer ends up to the crown
        far = min(sx, sy) * .4
        end = (x + k * far * ux, y + k * far * uy, z + h - 10)
        chain(end, (900 * math.cos(t) + k * 190 * ux, 900 * math.sin(t) + k * 190 * uy, CROWN + 250), .8,
              ("Chain", "End:%d,%d,%d" % end) + lift if LIVE else ())


# ------------------------------------------------------------------ the arena
def well(s):
    return (min(s * 3500, s * 4500), max(s * 3500, s * 4500), -3300, -2700)


MID = (-300, 300, -2700, -1800)


def ground():
    slab(-HALF, HALF, SOUTH, NORTH, -60, 0, "court", [well(1), well(-1), MID])
    big("Star", 0, 0, 0, solid=True)
    box(-HALF, HALF, SOUTH, NORTH, -900, -820, "brick", "Floor")
    # inlaid gold: a great eight-pointed star under the bell, and the rings round it
    for r in (1240, 2420, 2470):
        for i in range(96):
            t = 2 * math.pi * i / 96
            x, y = r * math.cos(t), r * math.sin(t)
            if not (abs(x) < 350 and -2760 < y < -1780):
                many(shape["Cube"], x, y, 0, math.degrees(t) + 90, scale=(2 * math.pi * r / 96 / 98, .10 if r > 2000 else .2, .03), mat=M["gold"])
    for i in range(8):
        t = math.pi * i / 4
        for k in (-1, 1):
            a, b = (1240 * math.cos(t + k * math.pi / 8), 1240 * math.sin(t + k * math.pi / 8)), (2420 * math.cos(t), 2420 * math.sin(t))
            if i == 6:
                b = (k * 350, -1780)                            # the star's south point opens round the stair
            many(shape["Cube"], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])),
                 scale=(math.dist(a, b) / 100, .14, .035), mat=M["gold"])


def low_road():
    """One fast way under the south side: a stair at each end and one up into the middle. Never a maze."""
    y0, y1 = -3300, -2700
    box(-4560, 4560, y0 - 60, y0, LOW - 40, -60, "brick", "LowRoad")
    for a, b in ((-4560, MID[0]), (MID[1], 4560)):
        box(a, b, y1, y1 + 60, LOW - 40, -60, "brick", "LowRoad")
    for x in (MID[0] - 60, MID[1]):
        box(x, x + 60, y1, MID[3] + 20, LOW - 40, -60, "brick", "LowRoad")
    box(MID[0], MID[1], MID[3], MID[3] + 60, LOW - 40, -60, "brick", "LowRoad")
    box(-4560, 4560, y0, y1, LOW - 60, LOW, "street", "LowRoad")
    box(MID[0], MID[1], y1, MID[3], LOW - 60, LOW, "street", "LowRoad")

    def side(s):
        steps(s * 3580, -3000, 0 if s > 0 else 180, 600, -LOW, 920, LOW)
        for k in range(7):                                      # the ribs of the vault
            x = s * (560 + k * 430)
            for y in (y0 + 18, y1 - 18):
                box(x - 30, x + 30, y - 22, y + 22, LOW, -60, "cut", "LowRoad")
            box(x - 30, x + 30, y0, y1, -112, -60, "cut", "LowRoad")
        def lamps():
            for x in (900, 1900, 2900):
                lamp(s * x, -3000, -150, (1.0, .62, .28), 46, 1300)
                box(s * x - 24, s * x + 24, y0, y0 + 96, LOW + 130, LOW + 150, "cut", "LowRoad")
                lantern(s * x, y0 + 60, LOW + 150, False)
        if NIGHT:
            lamps()
        elif LIVE:
            was = globals()["NIGHT"]
            globals()["NIGHT"] = True                           # built lit, shown only once the bell is down
            tagged(("NightOnly",), lamps)
            globals()["NIGHT"] = was
        block(s * 1500, -3130, 150, 110, 105, 8 * s, LOW)
        block(s * 2500, -2880, 150, 110, 105, -8 * s, LOW)
        for y in (-3322, -2678):                                # a kerb to the stair, so nobody falls in sideways
            box(s * 3460, s * 4500, y - 20, y + 20, 0, 88, "smooth", "LowRoad")
        box(s * 3460, s * 3500, -3340, -2660, 0, 88, "smooth", "LowRoad")
    both(side)
    steps(0, -2720, 90, 600, -LOW, 920, LOW)
    for x in (-322, 322):
        box(x - 20, x + 20, -2740, -1800, 0, 88, "smooth", "LowRoad")
    box(-340, 340, -2740, -2700, 0, 88, "smooth", "LowRoad")
    # the weights that plug it by day: their tops stand chest high, so they are also cover
    both(lambda s: weight(s * 4000, -3000, 980, 584, 590, -455, 1250))
    weight(0, -2250, 584, 884, 590, -455, 1250)


ARC, ARC_Y = 5200, -2000                                        # the High Walk is part of a wide circle round the bell


def walk_at(t, off=0):
    """A point on the High Walk, `t` degrees round from its middle towards the Sun side."""
    return (ARC + off) * math.sin(math.radians(t)), ARC_Y + (ARC + off) * math.cos(math.radians(t))


def high_walk():
    """A curved gallery over the north side. Its middle is missing by day; the risen weight fills it at night."""
    GAP, END, n = 3.4, 46.0, 13
    one = (END - GAP) / n

    def side(s):
        for i in range(n):
            t = s * (GAP + (i + .5) * one)
            x, y = walk_at(t)
            long = math.radians(one) * (ARC + 330)
            put(shape["Cube"], x, y, HIGH - 14, -t, "HighWalk", (long / 100 + .06, 5.6, .28), mat=M["smooth"])
            put(shape["Cube"], x, y, HIGH - 44, -t, "HighWalk", (long / 100, 5.1, .34), mat=M["cut"])
            for off, gap in ((-262, i in (2, 6, 10, 11)), (262, False)):     # gaps to drop through, and one for the bridge
                if not gap:
                    rail(Face(*walk_at(t, off), -t), -long / 2, long / 2, 0, HIGH)
            if i % 2 == 0:
                for off in (-235, 235):
                    px, py = walk_at(s * (GAP + i * one + .4), off)
                    stone("column_stone_02", px, py, 0, -t, "HighWalk", (1.15, 1.15, 1.75))
                    put(shape["Cube"], px, py, 360, -t, "HighWalk", (1.0, 1.0, .3), mat=M["cut"])
        ex, ey = walk_at(s * END)
        yaw = -s * END + (180 if s > 0 else 0)                  # the way up: a stair from the yard, along the line of the walk
        c, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        steps(ex - c * 640, ey - q * 640, yaw, 480, HIGH, 660)
        for i in (1, 5, 8):                                     # it is a strong place, so it is a bare one
            block(*walk_at(s * (GAP + i * one + 1), 130 if i == 5 else -100), 130, 80, 100, -s * (GAP + i * one), HIGH)
        for i in (3, 7):
            lantern(*walk_at(s * (GAP + i * one), 215), HIGH, True, ring_=2, strength=50)
    both(side)
    half = ARC * math.sin(math.radians(GAP))
    # by day this weight lies on the court as cover; at night its top is level with the walk
    weight(0, ARC_Y + ARC, half * 2 + 10, 556, 140, 0, HIGH - 140)


def house(s):
    """A yard's own house: an arched hall below, a room with a wide view above, and its sign on top."""
    front, back, w, n = 2650, 3500, 1050, 6
    f, g = Face(s * front, s * w, -90 * s), Face(s * back, -s * w, 90 * s)      # the bell's side, and the yard's side
    for z in (0, HIGH):
        for F, inner in ((f, True), (g, False)):
            for i in range(n + 1):
                F.stone("column_stone_02", i * BAY, 0, z, scale=(1.15, 1.15, 1), folder="Houses")
            for i in range(n):
                F.stone("arch_stone_modular_03", i * BAY, 0, z + 200, folder="Houses")
                k = int((F.at(i * BAY + 175)[1] + w) // BAY)    # 0 to 5, from south to north on both sides
                shut = k in ((0, 2, 3, 5) if inner else (1, 2, 4)) if not z else (not inner and k in (0, 2, 3, 5))
                if shut:                                        # the straight line from yard to bell is always broken
                    F.box(i * BAY + 20, i * BAY + 330, -24, 14, z, z + 400, "wall")
                    F.stone("wall_stone_niche_01", i * BAY + 175, 16, z + 110, folder="Houses", solid=False)
                elif z and inner and k not in (2, 3):
                    F.stone("wall_stone_top_01", i * BAY + 20, 0, z, scale=(1.05, .7, 2.0), folder="Houses")    # a sill to shoot over
            course(F, 0, n * BAY, z + 400, out=40)
        for y in (-w, w):
            if z and y == w:                                    # the bridge to the High Walk leaves here
                box(s * front, s * 2880, y - 35, y + 35, z, z + 400, "wall", "Houses")
                box(s * 3270, s * back, y - 35, y + 35, z, z + 400, "wall", "Houses")
                box(s * 2880, s * 3270, y - 35, y + 35, z + 300, z + 400, "wall", "Houses")
            else:
                box(s * front, s * back, y - 35, y + 35, z, z + 400, "wall", "Houses")
    box(s * (front - 20), s * (back + 20), -w - 40, w + 40, 398, HIGH, "smooth", "Houses")
    box(s * (front - 300), s * (front - 20), -355, 355, 392, HIGH, "smooth", "Houses")          # the balcony
    rail(Face(s * (front - 286), s * 355, -90 * s), 0, 710, 0, HIGH)
    for k in (-1, 1):
        rail(Face(front - 286 if s > 0 else -front, k * 342, 0), 0, 286, 0, HIGH)
        stone("column_stone_02", s * (front - 240), k * 300, 0, 0, "Houses", (1.1, 1.1, 1.95))
    top = 2 * HIGH + 40
    box(s * (front - 60), s * (back + 60), -w - 80, w + 80, top - 60, top, "smooth", "Houses")
    cx = s * (front + back) / 2
    disc(cx, 0, top, 420, 190, "cut", "Houses")
    ring("column_stone_01", cx, 0, top + 5, 432, 16, scale=(.9, .9, .95), folder="Houses")
    disc(cx, 0, top + 190, 470, 34, "smooth", "Houses")
    dome(cx, 0, top + 222, 420, 1.0, 16, 10, "Houses")
    disc(cx, 0, top + 630, 60, 130, "gold", "Houses")
    big("Sun" if s > 0 else "Moon", cx, 0, top + 1080, 0, 1.15)
    for y in (-w + 120, w - 120):
        for x in (front + 60, back - 60):
            disc(s * x, y, top, 92, 150, "cut", "Houses")
            dome(s * x, y, top + 150, 92, 1.2, 8, 6, "Houses")
            put(shape["Cone"], s * x, y, top + 330, 0, "Houses", (.22, .22, 1.5), mat=M["gold"], solid=False)
    steps(s * 4180, -525, 180 if s > 0 else 0, 320, HIGH, 660)  # the stair up from the yard
    yy = ARC_Y + math.sqrt((ARC - 200) ** 2 - 3075 ** 2)        # the bridge from the upper room to the High Walk
    box(s * 2880, s * 3270, w, yy, 392, HIGH - 2, "smooth", "Houses")
    for x in (2895, 3255):
        rail(Face(s * x, w + 40, 90), 0, yy - w - 230, 0, HIGH)
    for x in (2910, 3240):
        stone("column_stone_02", s * x, (w + yy) / 2 - 40, 0, 0, "Houses", (1, 1, 1.95))
    block(cx, 330, 220, 120, 108, 20 * s)                       # inside: something to fight round, and lamps
    block(cx, -420, 170, 120, 108, -14 * s)
    block(cx + s * 120, -60, 190, 110, 104, 90, HIGH)
    for z in (300, HIGH + 300):
        lamp(cx, 0, z, (1.0, .72, .42), 75 if NIGHT else 130, 1500)
    vine(f, 60, 680, 460, 860, 3, .8)
    vine(f, 1420, 2040, 460, 860, 4, .8)


def yard(s):
    """Where a side begins: the gate behind you, the house in front, three ways out."""
    x = s * HALF
    # the gate to the great road, barred, with the road and what stands at its end in plain sight
    f = Face(x, s * 520, -90 * s)
    f.stone("arch_stone_modular_03", 0, 0, 420, scale=(1040 / 350, 2.6, 2.5), folder="Gate")
    for a in (0, 1040):
        f.stone("column_stone_02", a, 0, 0, scale=(2.4, 2.4, 2.1), folder="Gate")
    for a in range(60, 1000, 92):
        f.box(a - 6, a + 6, -8, 8, 0, 820, "iron", solid=False)
    for h in (130, 420, 700):
        f.box(20, 1020, -10, 10, h, h + 16, "iron", solid=False)
    for y0, y1 in ((520, 1500), (-1500, -520)):
        box(x - s * 60, x + s * 110, y0, y1, 0, 620, "fort", "Gate")
        box(x - s * 90, x + s * 140, y0, y1, 620, 668, "smooth", "Gate")
        for k in range(4):
            box(x - s * 60, x + s * 110, y0 + 40 + k * 250, y0 + 190 + k * 250, 668, 780, "fort", "Gate")
    for y in (-600, 600):
        brazier(x - s * 190, y, 0, 1.1)
    for y in (1100, -1100):                                     # banners: red for the Sun, blue for the Moon
        f2 = Face(x - s * 64, y, -90 * s)
        f2.box(-95, 95, 0, 5, 130, 590, "red" if s > 0 else "blue", solid=False)
        f2.box(-110, 110, -2, 10, 585, 602, "gold", solid=False)
        big("Sun" if s > 0 else "Moon", x - s * 74, y, 400, 180 if s > 0 else 0, .2)
    for bx, by, yaw in ((4560, 1300, 20), (4700, -1650, -12), (3900, 2350, 70)):
        block(s * bx, by, 210, 120, 112, yaw * s)
    for by in (-2150, 2300):
        cypress(s * 5150, by, 1080)
        disc(s * 5150, by, 0, 80, 60, "smooth", "Plants")
    lantern(s * 4900, 1900, ring_=1)
    lantern(s * 4780, -2400, ring_=1)


def middle():
    """The place the whole map turns on."""
    disc(0, 0, 0, 1230, 18, "smooth", "Bell")
    for i in range(4):
        big("Pylon", 0, 0, 0, 45 + 90 * i, solid=True, folder="Bell")
    big("Crown", 0, 0, CROWN, folder="Bell")
    z = 18 if NIGHT else 2050
    drop = ("Lift:%d" % (18 - z),) if LIVE else ()
    mark(big("Bell", 0, 0, z, solid=True, folder="Bell"), *drop)
    doors = [math.radians(a) for a in (30, 150, 210, 330)]

    def inside():                                               # a brass room nineteen metres high, lit by one fire
        fire("Big_Simple", 0, 0, 128, 1.3, 230, 2300)
        lamp(0, 0, 1100, (1.0, .62, .30), 160, 1500)
        for a in doors:                                         # firelight spilling out
            lamp(1230 * math.cos(a), 1230 * math.sin(a), 230, (1.0, .60, .26), 95, 1300)
    if NIGHT:
        inside()
    if NIGHT or LIVE:
        both(lambda s: block(s * 560, 0, 190, 110, 112, 90))
    if LIVE:
        tagged(("NightOnly",), inside)
    if not NIGHT:
        mark(big("Clapper", 0, 0, z - 190, folder="Bell"), *(drop + ("DayOnly",) if LIVE else ()))
        fire("Medium", 0, 0, 128, 1.1)
    disc(0, 0, 18, 215, 96, "cut", "Bell")                      # the anvil
    disc(0, 0, 104, 232, 14, "smooth", "Bell")
    disc(0, 0, 118, 120, 8, "bronze", "Bell")
    for k, (x, y) in enumerate([(380 * math.cos(math.pi / 2 * a + math.pi / 4), 380 * math.sin(math.pi / 2 * a + math.pi / 4)) for a in range(4)] + [(0, 0)]):
        size, top = (1.5, CROWN + 150) if k < 4 else (2.0, CROWN + 150)
        foot = z + (1800 if k < 4 else 2150)
        hang(x, y, top, top - foot, size, drop)                 # moves down with the bell
        if LIVE:
            hang(x, y, top, 2032, size)                           # and the length paid out above it, which the moving one covers by day
    for a, r, c in ((14, 1720, 0), (166, 1720, 0), (200, 1850, 24), (340, 1850, -24), (78, 1780, 8), (102, 1780, -8)):      # cover round the ring
        t = math.radians(a)
        block(r * math.cos(t), r * math.sin(t), 230, 120, 112, a + 90 + c)
    # the clock of the sky, turning round the crown: the paths of the sun, the moon and two wanderers
    hoops = {"sun": (2.6, 20, 23), "moon": (3.05, 75, -31), "far": (3.5, 140, 52), "flat": (2.25, 0, 0)}
    for k, yaw, roll in hoops.values():
        big("Armil", 0, 0, 5000, yaw, (k, k, k * 1.5), "SkyClock", roll=roll)
    for hoop, t, r, m in (("sun", 20 if NIGHT else 200, 210, "gold"), ("moon", 250, 130, "ice"), ("far", 30, 70, "bronze"), ("far", 200, 90, "copper")):
        k, yaw, roll = hoops[hoop]
        v = u.MathLibrary.greater_greater_vector_rotator(u.Vector(1000 * k * math.cos(math.radians(t)), 1000 * k * math.sin(math.radians(t)), 0), u.Rotator(roll=roll, pitch=0, yaw=yaw))
        put(shape["Sphere"], v.x, v.y, 5000 + v.z, 0, "SkyClock", (r / 50,) * 3, mat=M[m], solid=False)
    for x, y in ((1980, 1180), (1980, -1180), (720, 2560), (760, -1640)):
        for s in (1, -1):
            lantern(s * x, y, ring_=3, strength=70)


def south_side():
    """The broken colonnade: the long open lane."""
    def side(s):
        for i, h in enumerate((1.6, .5, 1.6, .9, 1.6)):
            x = s * (620 + i * 640)
            disc(x, -3520, 0, 92, 34, "smooth", "South")
            stone("column_stone_02", x, -3520, 30, 0, "South", (2.1, 2.1, h * 2.45))
            if i in (0, 2):
                box(x - 110, x + 110, -3630, -3410, 800, 850, "smooth", "South")
                brazier(x, -3520, 850, .9, 130, 2000)
        for x, y, yaw, long in ((1430, -2180, 24, 3.4), (2150, -1830, -38, 2.2)):       # drums of a fallen giant column
            put(shape["Cylinder"], s * x, y, 78, yaw * s, "South", (1.56, 1.56, long), pitch=90, mat=M["cut"])
        block(s * 3050, -1780, 230, 130, 112, 12 * s)
        block(s * 2300, 1650, 220, 120, 112, -30 * s)
        block(s * 1250, 2420, 220, 120, 112, 14 * s)
        for k, x in enumerate((1900, 3180)):
            cypress(s * x, -3570, 820 + 90 * k)
    both(side)


def edge():
    """Low walls you can see over. Past them the points of the star, then nothing but cloud."""
    for y, yaw in ((SOUTH, 0), (NORTH, 180)):
        f = Face(-HALF if yaw == 0 else HALF, y, yaw)
        rail(f, 0, 2 * HALF, 0, 0)
        for a in range(0, 2 * HALF + 1, 1080):
            x, yy = f.at(a, 0)
            disc(x, yy, 0, 48, 150, "cut", "Edge")
            put(shape["Sphere"], x, yy, 185, 0, "Edge", (.8, .8, .8), mat=M["gold"], solid=False)
    for s in (1, -1):
        for y0, y1 in ((1500, NORTH), (SOUTH, -1500)):
            rail(Face(s * HALF, y0, 90), 0, y1 - y0, 0, 0)
    t = 60
    for x0, x1, y0, y1 in ((-HALF - t, HALF + t, SOUTH - t, SOUTH - 10), (-HALF - t, HALF + t, NORTH + 10, NORTH + t), (-HALF - t, -HALF - 10, SOUTH, NORTH), (HALF + 10, HALF + t, SOUTH, NORTH)):
        solid((x0 + x1) / 2, (y0 + y1) / 2, -900, x1 - x0, y1 - y0, 6500)
    ballista = u.load_asset("/Game/Gothic_props_1/Static_meshes/SM_Ballista")
    for i in (1, 2, 3, 5, 6, 7):                                # the star's points: fire, and great bows aimed at the sky
        a = math.pi / 4 * i
        c, q = math.cos(a) * 1.08, math.sin(a)
        brazier(8900 * c, 8900 * q, 0, 2.2, 700, 5200)
        if ballista:
            put(ballista, 7900 * c, 7900 * q, 0, math.degrees(a) + 90, "Edge", (2.2, 2.2, 2.2), solid=False)


# ------------------------------------------------------------------ the world round it
def giant(x, y, z, yaw, tall, who="Torchman", clip="Idle", at=.5):
    """A colossus: one of the old Bell-Wrights, carved a hundred times life, up to the chest in cloud."""
    mesh = u.load_asset("/Game/FirebirdMen/SK_FB_" + who)
    if not mesh:
        log("WARN no men installed, so no giants")
        return
    a = actors.spawn_actor_from_class(u.SkeletalMeshActor, u.Vector(x, y, z), u.Rotator(yaw=yaw, pitch=0, roll=0))
    c = a.skeletal_mesh_component
    c.set_skinned_asset_and_update(mesh)
    for i in range(c.get_num_materials()):
        c.set_material(i, M["giant"])
    c.override_animation_data(u.load_asset("/Game/FirebirdMen/Clips/A_%s_%s" % (who, clip)), False, False, at, 0.0)
    setp(c, "disable_cloth_simulation", True)
    setp(c, "bounds_scale", 4.0)
    c.set_collision_profile_name("NoCollision")
    k = tall / 1.9
    done(a, "World", (k, k, k))


CITIES = ((30000, 52000, -11000, 1.0, "CityB", 10), (-34000, 60000, 2500, 1.15, "CityA", 70), (38000, -50000, -7000, 1.1, "CityA", 130),
          (-22000, -62000, -14000, 1.25, "CityB", 200), (4000, 96000, -3000, 1.7, "CityB", 300))


def world():
    far = {"stone": "far_stone", "copper": "far_copper", "window": "lit" if NIGHT else "dark"}
    big("Stump", 0, 0, 0, folder="World")
    big("Vault", 0, 0, -9000, folder="World", shadow=False)
    big("Ice", 0, 0, -9000, folder="World", shadow=False)
    big("Tree", -78000, -4000, -9000, 25, (.8, .8, .68), "World", shadow=False)     # behind the Moon gate: the World Tree
    big("Stump", 76000, 0, -3640, 40, (2.4, 2.4, 1.4), "World", shadow=False)       # behind the Sun gate: the capital
    big("CityA", 76000, 0, -7000, 22, 2.35, "World", dress=far, shadow=False)
    for x, y, z, k, c, yaw in CITIES:
        big("Stump", x, y, z + 2400 * k, yaw, k, "World", shadow=False)
        big(c, x, y, z, yaw, k, "World", dress=far, shadow=False)
    for s in (1, -1):                                           # the great road, out of both gates
        for i in range(12 if s > 0 else 16):
            big("Causeway", s * (5500 + i * 4000), 0, -40, 0 if s > 0 else 180, folder="World", shadow=i < 4)
    # four giants round the fortress, all looking at the bell
    for x, y in ((7600, 15500), (-7600, 15500), (13000, -16500), (-13000, -16500)):
        giant(x, y, -8200, math.degrees(math.atan2(-y, -x)) - 90, 175, "Torchman", "Brace" if y > 0 else "Idle")
    for x, y, z, yaw, k in ((15000, 23000, 7200, 200, 1.1), (-26000, -19000, 9800, 35, 1.3), (33000, -14000, 4200, 110, .9), (-12000, 34000, 12500, 160, 1.5)):
        big("Airship", x, y, z, yaw, k, "World", dress={"window": "lit" if NIGHT else "dark"})
    plane, fall = u.load_asset("/Engine/BasicShapes/Plane"), M["falls_night" if NIGHT else "falls"]
    for i in range(8):                                          # water off the notches of the star, and off the far cities
        t = math.pi / 4 * i + math.pi / 8
        many(plane, 7150 * math.cos(t) * 1.08, 7150 * math.sin(t), -11000, math.degrees(t) + 90, roll=90, scale=(13, 206, 1), mat=fall)
    for x, y, z, k in [c[:4] for c in CITIES[:3]] + [(76000, 0, -7000, 2.3)]:
        for a in (-.5, .1, .62):
            t = math.atan2(-y, -x) + a
            many(plane, x + 10300 * k * math.cos(t), y + 10300 * k * math.sin(t), z - 16000 * k, math.degrees(t) + 90, roll=90, scale=(22 * k, 330 * k, 1), mat=fall)


def heavens():
    """The real stars of a winter night over Ashgate, set into the firmament. Data: GamesOS lila-foundation, firmament.json."""
    with open(SKY, encoding="utf-8") as fh:
        stars = json.load(fh)["stars"]
    lat, lst, n = math.radians(40.6), 78.0, 0                   # sidereal time in degrees: Orion stands in the south, over the Low Road
    for ra, dec, mag in (s[:3] for s in stars):
        h, d = math.radians(lst - ra), math.radians(dec)
        e = math.asin(math.sin(lat) * math.sin(d) + math.cos(lat) * math.cos(d) * math.cos(h))
        az = math.atan2(-math.cos(d) * math.sin(h), math.sin(d) * math.cos(lat) - math.cos(d) * math.cos(h) * math.sin(lat))
        if e < math.radians(3):
            continue
        size = max(1.6, 8.6 - 1.45 * mag) * 1.15
        many(shape["Sphere"], 146000 * math.cos(e) * math.sin(az), 146000 * math.cos(e) * math.cos(az), -9000 + 109500 * math.sin(e), scale=(size, size, size), mat=M["star"])
        n += 1
    log("%d of %d stars are above the horizon" % (n, len(stars)))


SUN = {False: (38, -30), True: (-145, -34)}                     # which way the light travels: yaw and pitch


def air():
    yaw, pitch = SUN[NIGHT]
    sun = spawn(u.DirectionalLight, 0, 0, 3000, "Lights", yaw, pitch)
    if LIVE:
        mark(sun, "Sun")
    s = sun.light_component
    s.set_mobility(u.ComponentMobility.MOVABLE)
    s.set_intensity(.75 if NIGHT else 9.5)
    s.set_light_color(u.LinearColor(.50, .64, 1.0) if NIGHT else u.LinearColor(1.0, .80, .55))
    setp(s, "atmosphere_sun_light", True)
    setp(s, "volumetric_scattering_intensity", .6)
    sky = spawn(u.SkyAtmosphere, 0, 0, 0, "Lights").get_component_by_class(u.SkyAtmosphereComponent)
    setp(sky, "sky_luminance_factor", u.LinearColor(.035, .05, .10) if NIGHT else u.LinearColor(1.0, .96, .92))
    if not NIGHT:
        spawn(u.VolumetricCloud, 0, 0, 0, "Lights")
    k = spawn(u.SkyLight, 0, 0, 1500, "Lights").light_component
    k.set_mobility(u.ComponentMobility.MOVABLE)
    setp(k, "real_time_capture", True)
    k.set_intensity(1.7 if NIGHT else 4.4)
    f = spawn(u.ExponentialHeightFog, 0, 0, -11500, "Lights").component     # a sea of cloud, far below the walls
    setp(f, "fog_density", .0016 if NIGHT else .0011)
    setp(f, "fog_height_falloff", .02)
    second = f.get_editor_property("second_fog_data")
    for a, b in (("fog_density", .9), ("fog_height_falloff", .9), ("fog_height_offset", -1800.0)):
        setp(second, a, b)
    setp(f, "second_fog_data", second)
    setp(f, "fog_inscattering_luminance", u.LinearColor(.016, .022, .045) if NIGHT else u.LinearColor(.40, .35, .30))
    if NIGHT:
        y, p, d = math.radians(yaw), math.radians(-pitch), 138000
        put(shape["Sphere"], -d * math.cos(p) * math.cos(y), -d * math.cos(p) * math.sin(y), d * math.sin(p) * .78, 0, "World", (200, 200, 200),
            mat=M["moon"], solid=False).static_mesh_component.set_cast_shadow(False)
    pp = spawn(u.PostProcessVolume, 0, 0, 0, "Lights")
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for name, val in (("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL), ("auto_exposure_apply_physical_camera_exposure", False),
                      ("auto_exposure_bias", 1.9 if NIGHT else 1.0), ("bloom_intensity", .75 if NIGHT else .55), ("vignette_intensity", .35),
                      ("color_saturation", u.Vector4(1.14, 1.14, 1.14, 1)), ("color_contrast", u.Vector4(1.08, 1.08, 1.08, 1)),
                      ("local_exposure_shadow_contrast_scale", .75), ("local_exposure_highlight_contrast_scale", .85)):
        setp(st, "override_" + name, True)
        setp(st, name, val)
    pp.set_editor_property("settings", st)


def build(night, name):
    global NIGHT, LIVE
    NIGHT, LIVE = night, not night
    path = MAPS + name
    if E.does_asset_exist(path):
        levels.load_level(path)
        for a in actors.get_all_level_actors():
            if TAG in a.get_editor_property("tags"):
                actors.destroy_actor(a)
    elif not levels.new_level(path):
        raise RuntimeError(path)
    random.seed(29)
    for part in (ground, low_road, high_walk, lambda: both(house), lambda: both(yard), middle, south_side, edge, world, air):
        part()
    if night:
        heavens()
    else:
        spawn(u.FBBellDrop, 0, 0, 0, "Logic")
    for x, y in ((-4700, -260), (-4700, 60), (-4850, 380), (-4850, -560)):
        spawn(u.PlayerStart, x, y, 110, "Starts", 0)
    flush()
    if not levels.save_current_level():
        raise RuntimeError("could not save " + path)
    log("saved %s with %d pieces" % (path, len(actors.get_all_level_actors())))


try:
    want = os.environ.get("FB_BELL", "day,night")
    materials()
    make_plants()
    pieces("import" in want)
    for hour, name in (("day", "L_TownBell"), ("night", "L_TownBellNight")):
        if hour in want:
            build(hour == "night", name)
    log("DONE")
except Exception:
    u.log_error("FB_TOWN " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
