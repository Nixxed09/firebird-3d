# THE CANTON LANTERN QUARTER ("WEAVERS' ROW" — Chinatown Silk & Jade Guild Biome).
#   L_TownCantonDay   day:   sunlit silk-dyer stalls & tea carts pack the S-bend Silk Lane into tight CQB,
#                            Moon-Gate open, hanging crimson & saffron silk banners overhead.
#   L_TownCantonNight night: stalls cleared for dramatic lantern-lit S-bend firing lanes, breachable timber
#                            barricade seals the South Moon-Gate (3 sixgun shots smash it open), high timber
#                            catwalk links the North Tea House & South Silk Guild balconies beside the fiery
#                            Jade Pagoda, warm paper lanterns + True-Earth velvet starlit dome overhead.
#
# Built strictly to docs/MAP_LOGIC_BIBLE.md & docs/ASHGATE_BIOMES_AND_CULTURES.md:
#   - 180-degree point-symmetric S-bend dogleg (zero straight-through spawn snipes, 3.5-4.5s contact time)
#   - Golden Crouch-Cover Band (98-108 cm vaultable, zero accidental 122-155 cm headglitches)
#   - Three-Exit 2-story power buildings + backlit upper lantern windows
#   - 120 cm Silk-Dyer Slide-Under Cuts + 45-degree Brass-Clad Ricochet Bank Piers
#   - 100% scanned 4K world-aligned Megascans PBR materials via biome_kit.load_biome("canton") (zero neon)
#
# Run: .\tools\ue-canton.ps1 [-Hours day,night]
import json
import math
import os
import sys
import traceback
import unreal as u

MAPS = "/Game/Firebird/Maps/"
MATS = "/Game/Firebird/Materials/Canton"
TAG = u.Name("CN")
FIRMAMENT_JSON = "D:/TE-Code/ProductOS/GamesOS/engine/lila-foundation/data/firmament.json"

E = u.EditorAssetLibrary
L = u.MaterialEditingLibrary
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
shape = {n: u.load_asset("/Engine/BasicShapes/" + n) for n in ("Cube", "Cylinder", "Sphere")}

BAY = 350
TIER = 401
HALF_X = 2100       # 42 m east-west S-bend Silk Lane
HALF_Y = 1300       # 26 m north-south (Lantern Walk +Y, Apothecary Alley -Y)

M = {}
_KIT_INDEX = {}
_GILDED_CACHE = {}
TOWN_MATS = "/Game/Firebird/Materials/Town/"
SAL_PROPS = "/Game/Scene_Saloon/Assets/MS/3D/"
TUNNEL_PROPS = "/Game/UndergroundTunnel/Meshes/Props/"


def log(msg):
    u.log("FB_CANTON " + msg)


def setp(obj, key, val):
    try:
        obj.set_editor_property(key, val)
    except Exception as ex:
        log("WARN %s: %s" % (key, str(ex)[:100]))


def make_glow_mat(name, rgb, glow=7.2):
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
    # Canton Lantern Quarter / Chinatown Cultural Biome (docs/ASHGATE_BIOMES_AND_CULTURES.md)
    # Loads canonical /Game/Firebird/Materials/Town/M_TW_* masters + Canton scanned PBR biome instances
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.modules.pop("biome_kit", None)
    import biome_kit
    M.update(biome_kit.load_biome("canton"))
    M["lantern"] = make_glow_mat("M_CN_PaperLantern", (1.0, 0.56, 0.16), glow=6.8)   # warm candlelit red-amber paper lantern
    M["screen"] = make_glow_mat("M_CN_RiceScreen", (1.0, 0.78, 0.44), glow=2.4)      # soft backlit rice-paper window glow
    M["fire"] = make_glow_mat("M_CN_Fire", (1.0, 0.46, 0.12), glow=10.5)
    M["star"] = make_glow_mat("M_CN_Star", (0.96, 0.94, 0.88), glow=6.0)
    log("FB_STYLE_OK loaded Canton Lantern Quarter biome PBR palette (M_TW_* + MI_BM_Canton_*)")


def kit_mesh(piece, nth=0):
    if not _KIT_INDEX:
        for p in E.list_assets("/Game/Fab/Megascans/3D", recursive=True):
            if "StaticMeshes" in p:
                _KIT_INDEX.setdefault(p.split("/")[5], []).append(p)
    hits = [p for k in sorted(_KIT_INDEX) if piece in k for p in sorted(_KIT_INDEX[k])]
    if not hits or nth >= len(hits):
        return None
    return u.load_asset(hits[nth])


def spawn(cls, x, y, z, folder, yaw=0.0, pitch=0.0, roll=0.0, tags=None):
    a = actors.spawn_actor_from_class(cls, u.Vector(x, y, z), u.Rotator(pitch=pitch, yaw=yaw, roll=roll))
    a.set_folder_path(folder)
    a.set_editor_property("tags", [TAG] + (tags or []))
    return a


def put_mesh(mesh, x, y, z, yaw=0.0, folder="Detail", scale=(1.0, 1.0, 1.0), pitch=0.0, roll=0.0, mat=None, solid=False, hours=None):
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


def stone_piece(piece, x, y, z, yaw=0.0, folder="Detail", scale=(1.0, 1.0, 1.0), solid=False, hours=None, mat_key="cut"):
    m = kit_mesh(piece)
    return put_mesh(m, x, y, z, yaw=yaw, folder=folder, scale=scale, mat=M.get(mat_key), solid=solid, hours=hours)


def crate_prop(x, y, z=0.0, yaw=0.0, scale=(1.15, 1.15, 1.05), folder="Props", solid=True, hours=None, variant="01a"):
    path = TUNNEL_PROPS + "SM_WoodCrate" + variant
    if E.does_asset_exist(path):
        return put_mesh(u.load_asset(path), x, y, z, yaw=yaw, folder=folder, scale=scale, solid=solid, hours=hours)
    return box(x - 52, x + 52, y - 52, y + 52, z, z + 104, "lacquer", folder, solid=solid, hours=hours)


def sal_prop(name, x, y, z=0.0, yaw=0.0, folder="Props", scale=(1.0, 1.0, 1.0), solid=True, hours=None):
    path = SAL_PROPS + name + "/SM_" + name
    if E.does_asset_exist(path):
        return put_mesh(u.load_asset(path), x, y, z, yaw=yaw, folder=folder, scale=scale, solid=solid, hours=hours)
    return None


def box(x0, x1, y0, y1, z0, z1, mat="stone", folder="Canton", solid=True, hours=None):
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


def angled_box(cx, cy, z0, z1, sx, sy, yaw, mat="stone", folder="Canton", solid=True, hours=None):
    sz = abs(z1 - z0)
    if sx < 1 or sy < 1 or sz < 1:
        return None
    tags = []
    if hours:
        tags.append(u.Name("FBHour:" + hours))
    if not solid:
        tags.append(u.Name("FBNoCol"))
    a = spawn(u.StaticMeshActor, cx, cy, (z0 + z1) * 0.5, folder, yaw=yaw, tags=tags)
    c = a.static_mesh_component
    c.set_static_mesh(shape["Cube"])
    c.set_material(0, M[mat])
    a.set_actor_scale3d(u.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
    if not solid:
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a


def cyl(x, y, z0, z1, r, mat="lacquer", folder="Canton", solid=True, hours=None):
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


def stairs(x0, x1, y0, y1, z0, z1, axis="x", steps=12, mat="step", folder="Stairs"):
    dz = (z1 - z0) / float(steps)
    for i in range(steps):
        t0, t1 = i / float(steps), (i + 1) / float(steps)
        top = z0 + (i + 1) * dz
        bot = min(z0, top) - 22
        if axis == "x":
            box(x0 + (x1 - x0) * t0, x0 + (x1 - x0) * t1, y0, y1, bot, top, mat, folder)
        else:
            box(x0, x1, y0 + (y1 - y0) * t0, y0 + (y1 - y0) * t1, bot, top, mat, folder)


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


def paper_lantern(x, y, z, night, intensity=44.0, radius=1280.0, folder="Lanterns", always_lit=False, hours=None):
    """Hanging round crimson-amber Canton silk/paper lantern with lacquered top & bottom caps + warm flame light."""
    cyl(x, y, z + 26.0, z + 72.0, 3.0, "iron", folder, solid=False, hours=hours)
    cyl(x, y, z + 20.0, z + 28.0, 18.0, "lacquer", folder, solid=False, hours=hours)
    cyl(x, y, z - 28.0, z - 20.0, 16.0, "lacquer", folder, solid=False, hours=hours)
    cyl(x, y, z - 44.0, z - 28.0, 5.0, "brass", folder, solid=False, hours=hours)  # brass tassel drop
    # Daytime unlit crimson silk body vs Nighttime glowing warm amber lantern globe (swaps live with H!)
    if not always_lit and not hours:
        a_day = spawn(u.StaticMeshActor, x, y, z, folder, tags=[u.Name("FBHour:dawn,day"), u.Name("FBNoCol")])
        a_day.static_mesh_component.set_static_mesh(shape["Sphere"])
        a_day.static_mesh_component.set_material(0, M["crimson_silk"])
        a_day.set_actor_scale3d(u.Vector(0.46, 0.46, 0.54))
        a_day.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)

        a_ng = spawn(u.StaticMeshActor, x, y, z, folder, tags=[u.Name("FBHour:dusk,night"), u.Name("FBNoCol")])
        a_ng.static_mesh_component.set_static_mesh(shape["Sphere"])
        a_ng.static_mesh_component.set_material(0, M["lantern"])
        a_ng.set_actor_scale3d(u.Vector(0.48, 0.48, 0.56))
        a_ng.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    else:
        gtags = [u.Name("FBNoCol")] + ([u.Name("FBHour:" + hours)] if hours else [])
        a_g = spawn(u.StaticMeshActor, x, y, z, folder, tags=gtags)
        a_g.static_mesh_component.set_static_mesh(shape["Sphere"])
        a_g.static_mesh_component.set_material(0, M["lantern"])
        a_g.set_actor_scale3d(u.Vector(0.48, 0.48, 0.56))
        a_g.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)

    ltags = [u.Name("FBLantern")] if not always_lit else []
    if hours:
        ltags.append(u.Name("FBHour:" + hours))
    p = spawn(u.PointLight, x, y, z - 8.0, folder, tags=ltags)
    lc = p.point_light_component
    lc.set_intensity(intensity)
    lc.set_light_color(u.LinearColor(1.0, 0.56, 0.20))
    setp(lc, "attenuation_radius", radius)
    lc.set_visibility(night or always_lit)
    return p


def pagoda_eave_roof(cx, cy, z_base, sx, sy, tiers=2, yaw=0.0, folder="Roofs"):
    """Curved upturned glazed jade-ceramic pagoda roof with vermilion fascia beams & brass ridge finial."""
    for t in range(tiers):
        scale_f = 1.0 - t * 0.28
        zt = z_base + t * 125.0
        wx, wy = sx * scale_f, sy * scale_f
        # Deep vermilion under-eave cornice frame
        angled_box(cx, cy, zt - 16, zt + 10, wx + 84, wy + 84, yaw, "lacquer", folder, solid=False)
        # Main stepped jade ceramic roof tiers (approximating curved upturned eaves cleanly with zero UV stretch)
        angled_box(cx, cy, zt + 8, zt + 44, wx + 96, wy + 96, yaw, "roof", folder, solid=False)
        angled_box(cx, cy, zt + 42, zt + 82, wx * 0.80, wy * 0.80, yaw, "roof", folder, solid=False)
        angled_box(cx, cy, zt + 80, zt + 114, wx * 0.56, wy * 0.56, yaw, "roof", folder, solid=False)
        # Upturned brass corner roof tips
        rad = math.radians(yaw)
        for dx in (-1, 1):
            for dy in (-1, 1):
                lx, ly = dx * (wx * 0.5 + 48.0), dy * (wy * 0.5 + 48.0)
                rx = cx + lx * math.cos(rad) - ly * math.sin(rad)
                ry = cy + lx * math.sin(rad) + ly * math.cos(rad)
                angled_box(rx, ry, zt + 26, zt + 62, 34, 34, yaw + 45.0, "brass", folder, solid=False)
    top_z = z_base + tiers * 125.0
    cyl(cx, cy, top_z - 10, top_z + 75, 16.0, "brass", folder, solid=False)
    cyl(cx, cy, top_z + 75, top_z + 135, 5.5, "brass", folder, solid=False)


def paifang_arch(x, y, yaw, width=540.0, folder="Arches"):
    """Tall vermilion-lacquered Canton Paifang street gateway with twin jade-tiled crossbeams."""
    rad = math.radians(yaw)
    nx, ny = -math.sin(rad), math.cos(rad)
    half_w = width * 0.5
    for s in (-1, 1):
        px, py = x + nx * s * half_w, y + ny * s * half_w
        # Carved granite drum plinth + tall vermilion lacquered pillar
        cyl(px, py, 0, 56, 36.0, "cut", folder, solid=True)
        cyl(px, py, 56, 460, 24.0, "lacquer", folder, solid=True)
        cyl(px, py, 54, 68, 28.0, "brass", folder, solid=False)
    # Crossbeams & glazed jade tiled cap overhead (high clearance: Z = 360..480)
    angled_box(x, y, 355, 395, 42, width + 90, yaw, "lacquer", folder, solid=False)
    angled_box(x, y, 395, 440, 34, width + 40, yaw, "jade_tile", folder, solid=False)
    angled_box(x, y, 438, 476, 86, width + 140, yaw, "roof", folder, solid=False)
    angled_box(x, y, 474, 490, 20, width + 150, yaw, "brass", folder, solid=False)
    # Hanging crimson & gold silk vertical banners flanking the arch
    for s in (-1, 1):
        bx, by = x + nx * s * (half_w - 58.0), y + ny * s * (half_w - 58.0)
        angled_box(bx, by, 235, 355, 8, 56, yaw, "crimson_silk", folder, solid=False)
        angled_box(bx, by, 230, 244, 12, 62, yaw, "brass", folder, solid=False)


def build_ground():
    """Wet blue-grey carved granite paving slab + distant city earth."""
    box(-18000, 18000, -18000, 18000, -480, -380, "skyline", "Skyline", solid=False)
    box(-HALF_X - 240, HALF_X + 240, -HALF_Y - 240, HALF_Y + 240, -60, 0, "floor", "Ground")
    # Raised granite curb borders along North Lantern Walk & South Apothecary Alley (step-over <= 24 cm)
    box(-HALF_X, HALF_X, 725, 760, 0, 22, "step", "Ground")
    box(-HALF_X, HALF_X, -760, -725, 0, 22, "step", "Ground")


def build_guildhouse(side, night):
    """180-degree point-symmetric 2-story Canton Guildhouse (Three-Exit Power Building + Lantern Balcony!).
    side = -1: North-West Jade Tea House (X in [-1260..-460], Y in [260..720])
    side = +1: South-East Silk Dyers' Guildhouse (X in [460..1260], Y in [-720..-260])
    Creates a true 450 cm S-bend dogleg across Silk Lane!"""
    s = side  # -1 = NW Tea House, +1 = SE Silk Guildhouse
    x0, x1 = (460, 1260) if s > 0 else (-1260, -460)
    y_mid = -260 if s > 0 else 260      # face toward Silk Lane
    y_out = -720 if s > 0 else 720      # face toward outer Lantern Walk / Apothecary Alley
    ya, yb = min(y_mid, y_out), max(y_mid, y_out)
    mid_x = (x0 + x1) * 0.5

    # Ground floor carved blue-grey granite walls + THREE wide arched exits (West, East, and Mid-facing!)
    # 1) Mid-facing front wall (Y = y_mid): wide 260 cm central arch onto Silk Lane + 2nd-story exposed balcony opening
    my0, my1 = (y_mid - 42, y_mid) if s > 0 else (y_mid, y_mid + 42)
    box(x0, mid_x - 130, my0, my1, 0, TIER, "stone", "Guildhouses")
    box(mid_x + 130, x1, my0, my1, 0, TIER, "stone", "Guildhouses")
    box(mid_x - 130, mid_x + 130, my0, my1, 295, TIER, "stone", "Guildhouses")
    # 2nd story warm rice-paper plaster walls with wide open balcony/window facing Silk Lane
    box(x0, mid_x - 220, my0, my1, TIER, TIER * 2, "plaster", "Guildhouses")
    box(mid_x + 220, x1, my0, my1, TIER, TIER * 2, "plaster", "Guildhouses")
    box(mid_x - 220, mid_x + 220, my0, my1, TIER, TIER + 102, "lacquer", "Guildhouses")     # 102 cm crouch-cover rail!
    box(mid_x - 220, mid_x + 220, my0, my1, TIER + 310, TIER * 2, "plaster", "Guildhouses")

    # 2) Outer wall (Y = y_out) facing Lantern Walk / Apothecary Alley: wide rear doorway (exit #2!) + solid upper back
    oy0, oy1 = (y_out, y_out + 42) if s > 0 else (y_out - 42, y_out)
    box(x0, mid_x - 120, oy0, oy1, 0, TIER, "stone", "Guildhouses")
    box(mid_x + 120, x1, oy0, oy1, 0, TIER, "stone", "Guildhouses")
    box(mid_x - 120, mid_x + 120, oy0, oy1, 290, TIER, "stone", "Guildhouses")
    box(x0, x1, oy0, oy1, TIER, TIER * 2, "plaster", "Guildhouses")
    # Backlit warm rice-paper shoji screen panels inside the 2nd-story back wall (crisp silhouette backlighting!)
    sy_sc = oy1 + 6 if s > 0 else oy0 - 6
    for sx_p in (mid_x - 160, mid_x, mid_x + 160):
        box(sx_p - 55, sx_p + 55, sy_sc - 3, sy_sc + 3, TIER + 115, TIER + 285, "screen", "Guildhouses", solid=False)

    # 3) Inner end wall (closest to central Jade Pavilion): wide 240 cm side doorway (exit #3!) + upper balcony exit
    ix = x0 if s > 0 else x1
    ix0, ix1 = (ix, ix + 42) if s > 0 else (ix - 42, ix)
    yc = (ya + yb) * 0.5
    box(ix0, ix1, ya, yc - 120, 0, TIER, "stone", "Guildhouses")
    box(ix0, ix1, yc + 120, yb, 0, TIER, "stone", "Guildhouses")
    box(ix0, ix1, yc - 120, yc + 120, 290, TIER, "stone", "Guildhouses")
    box(ix0, ix1, ya, yc - 110, TIER, TIER * 2, "plaster", "Guildhouses")
    box(ix0, ix1, yc + 110, yb, TIER, TIER * 2, "plaster", "Guildhouses")
    box(ix0, ix1, yc - 110, yc + 110, TIER + 295, TIER * 2, "plaster", "Guildhouses")

    # 4) Outer end wall (closest to spawn yard): closed ground wall + upper stair landing doorway
    ox = x1 if s > 0 else x0
    ox0, ox1 = (ox - 42, ox) if s > 0 else (ox, ox + 42)
    box(ox0, ox1, ya, yb, 0, TIER, "stone", "Guildhouses")
    box(ox0, ox1, ya, yc - 110, TIER, TIER * 2, "plaster", "Guildhouses")
    box(ox0, ox1, yc + 110, yb, TIER, TIER * 2, "plaster", "Guildhouses")
    box(ox0, ox1, yc - 110, yc + 110, TIER + 295, TIER * 2, "plaster", "Guildhouses")

    # 2nd-story floor slab + vermilion lacquered fascia + upturned glazed jade pagoda roof!
    box(x0, x1, ya, yb, TIER - 24, TIER, "wood", "Guildhouses")
    box(x0 - 24, x1 + 24, ya - 24, yb + 24, TIER - 14, TIER + 14, "lacquer", "Guildhouses", solid=False)
    # Vermilion lacquered corner & facade pillars + jade ceramic frieze band
    for px in (x0, mid_x - 220, mid_x + 220, x1):
        cyl(px, y_mid, 0, TIER * 2, 18.0, "lacquer", "Guildhouses", solid=False)
    box(x0 - 14, x1 + 14, my0 - 6, my1 + 6, TIER + 318, TIER + 372, "jade_tile", "Guildhouses", solid=False)
    pagoda_eave_roof(mid_x, yc, TIER * 2, (x1 - x0) + 20, (yb - ya) + 20, tiers=2, yaw=0.0, folder="Guildhouses")

    # Cantilevered End Balcony (facing Mid Pavilion at X = ix) + Way Up #1 (Outer Yard Stairs) & Way Up #2 (Mid Flank Stairs)
    bx0, bx1 = (x0 - 180, x0) if s > 0 else (x1, x1 + 180)
    box(bx0, bx1, ya + 20, yb - 20, TIER - 22, TIER, "wood", "Guildhouses")
    # 104 cm vermilion crouch-cover balustrade on inner balcony edge
    rail_x = bx0 + 12 if s > 0 else bx1 - 12
    box(rail_x - 10, rail_x + 10, ya + 20, yb - 20, TIER, TIER + 104, "lacquer", "Guildhouses")
    # Outer staircase landing + Way Up #1 (from Spawn Yard side along X)
    lx0, lx1 = (x1, x1 + 170) if s > 0 else (x0 - 170, x0)
    box(lx0, lx1, ya + 40, yb - 40, TIER - 22, TIER, "wood", "Guildhouses")
    if s > 0:
        stairs(x1 + 170, x1 + 520, yc - 110, yc + 110, TIER, 0, axis="x", steps=12, mat="step", folder="Stairs")
    else:
        stairs(x0 - 170, x0 - 520, yc - 110, yc + 110, TIER, 0, axis="x", steps=12, mat="step", folder="Stairs")
    # Way Up #2 (Mid-lane flank staircase along outer alley -> climbs cleanly onto inner balcony, leaving Moon-Gate clear!)
    if s > 0:
        stairs(x0 - 150, x0 - 10, -1020, -700, 0, TIER, axis="y", steps=12, mat="step", folder="Stairs")
    else:
        stairs(x1 + 10, x1 + 150, 1020, 700, 0, TIER, axis="y", steps=12, mat="step", folder="Stairs")

    # Warm backlit interior 2nd-story paper lantern + Silk Lane overhanging eaves lanterns
    paper_lantern(mid_x, yc, TIER + 280, night, intensity=42.0, radius=820.0, folder="Lanterns", always_lit=True)
    paper_lantern(mid_x - 240, y_mid - s * 70, 315, night, intensity=46.0, radius=1280.0, folder="Lanterns")
    paper_lantern(mid_x + 240, y_mid - s * 70, 315, night, intensity=46.0, radius=1280.0, folder="Lanterns")


def build_mid_pavilion_and_lanes(night):
    """Central Octagonal Jade Tea Pavilion, Carved Stone Moon-Gate, Lantern Colonnades, Slide Cuts & Day/Night Swaps."""
    # 1) CENTRAL CONTESTED ANCHOR: 15-degree rotated Octagonal Jade Tea Pavilion (Z = 0..640 breaks ground & 2nd-story LOS!)
    angled_box(0.0, 0.0, 0, 34, 410, 410, 15.0, "step", "MidPavilion")
    angled_box(0.0, 0.0, 34, 240, 248, 248, 15.0, "cut", "MidPavilion")
    angled_box(0.0, 0.0, 185, 232, 260, 260, 15.0, "jade_tile", "MidPavilion", solid=False)
    angled_box(0.0, 0.0, 236, 258, 286, 286, 15.0, "lacquer", "MidPavilion")
    # 4 vermilion lacquered pavilion columns carrying a solid high jade roof (Z=385..615 blocks straight 2nd-floor snipes!)
    rad = math.radians(15.0)
    for dx in (-112, 112):
        for dy in (-112, 112):
            rx = dx * math.cos(rad) - dy * math.sin(rad)
            ry = dx * math.sin(rad) + dy * math.cos(rad)
            cyl(rx, ry, 258, 415, 14.0, "lacquer", "MidPavilion", solid=False)
    # Solid emerald-jade inner cupola block at Z=405..575 so opposing balconies must step out for angled duels
    cyl(0.0, 0.0, 405.0, 575.0, 118.0, "roof", "MidPavilion", solid=True)
    pagoda_eave_roof(0.0, 0.0, 395.0, 270.0, 270.0, tiers=2, yaw=15.0, folder="MidPavilion")
    # Suspended bronze guild bell & warm lantern inside the central Jade Pavilion
    bell = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Bell")
    if bell:
        put_mesh(bell, 0.0, 0.0, 266.0, yaw=15.0, folder="MidPavilion", scale=(1.15, 1.15, 1.15), mat=M["brass"], solid=False)
    paper_lantern(0.0, 0.0, 350.0, night, intensity=65.0, radius=1550.0, folder="Lanterns", always_lit=True)

    # 2) CARVED STONE MOON-GATE PORTAL framing the South-Mid Choke (X = 0, Y = -460..-740)
    # Iconic Chinatown silhouette: two granite piers + curved circular upper arch with 260 cm wide walk-through!
    box(-38, 38, -740, -610, 0, 385, "cut", "MoonGate")
    box(-38, 38, -470, -340, 0, 385, "cut", "MoonGate")
    box(-44, 44, -750, -330, 310, 395, "cut", "MoonGate")
    box(-52, 52, -760, -320, 392, 428, "roof", "MoonGate", solid=False)
    # Curved circular trim blocks approximating the iconic round Moon-Gate opening (non-colliding ornamental stone)
    for dy_c, z_c, r_ang in ((-110, 270, 35.0), (110, 270, -35.0), (-132, 185, 72.0), (132, 185, -72.0)):
        c_b = spawn(u.StaticMeshActor, 0.0, -540.0 + dy_c, z_c, "MoonGate", yaw=0.0, roll=r_ang, tags=[u.Name("FBNoCol")])
        c_b.static_mesh_component.set_static_mesh(shape["Cube"])
        c_b.static_mesh_component.set_material(0, M["trim"])
        c_b.set_actor_scale3d(u.Vector(0.88, 0.96, 0.34))
        c_b.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    # Breachable Night Timber Fire-Barricade inside the South Moon-Gate (OPEN Day, SHUT & smashable Night!)
    runtime_gate("gate_canton_mid_breach", "canton_row", "canton_row", 0, False, "barricade",
                 0.0, -540.0, 0.0, 0.0, 260.0, 280.0, shut=night, breachable=True, folder="Gates")

    # 3) TWO CEREMONIAL PAIFANG STREET ARCHES framing the West & East entrances into Silk Lane
    paifang_arch(-1350.0, -80.0, 0.0, width=540.0, folder="Arches")
    paifang_arch(1350.0, 80.0, 0.0, width=540.0, folder="Arches")

    # 4) OVERHEAD HANGING CRIMSON & SAFFRON SILK GUILD BANNERS spanning Silk Lane (instant Chinatown readability!)
    for bx, by, byaw in ((-920, -140, 8.0), (-420, -20, -12.0), (420, 20, -12.0), (920, 140, 8.0)):
        angled_box(bx, by, 378, 392, 12, 540, byaw, "lacquer", "Banners", solid=False)
        for bi, off in enumerate((-180, -60, 60, 180)):
            rad_b = math.radians(byaw)
            px = bx - math.sin(rad_b) * off
            py = by + math.cos(rad_b) * off
            mat_k = "crimson_silk" if bi % 2 == 0 else "gold_silk"
            angled_box(px, py, 275, 378, 6, 72, byaw, mat_k, "Banners", solid=False)

    # 5) GOLDEN CROUCH-COVER BAND (104 cm vaultable carved granite planters & lacquered tea chests, angled +/-15 deg)
    for cx_w, cy_w, yaw_w in ((-330, 320, 18.0), (330, -320, 18.0), (-860, -340, -14.0), (860, 340, -14.0)):
        angled_box(cx_w, cy_w, 0, 96, 175, 52, yaw_w, "cut", "Cover")
        angled_box(cx_w, cy_w, 94, 106, 186, 60, yaw_w, "lacquer", "Cover", solid=False)
    # Outer Lantern Walk & Apothecary Alley cover planters (104 cm)
    for cx_a, cy_a in ((-840, 1010), (0, 1020), (840, 1010), (-840, -1010), (0, -1020), (840, -1010)):
        box(cx_a - 82, cx_a + 82, cy_a - 36, cy_a + 36, 0, 96, "cut", "Cover")
        box(cx_a - 88, cx_a + 88, cy_a - 42, cy_a + 42, 94, 105, "jade_tile", "Cover", solid=False)

    # 6) 45-DEGREE BRASS-CLAD GRANITE RICOCHET BANK PIERS at all 4 outer alley L-turns (12 m Sixgun bank shots!)
    for bx_r, by_r, byaw in ((-1440, -760, 45.0), (1440, -760, -45.0), (-1440, 760, -45.0), (1440, 760, 45.0)):
        angled_box(bx_r, by_r, 0, 235, 118, 36, byaw, "cut", "Ricochet")
        angled_box(bx_r, by_r, 85, 195, 104, 42, byaw, "brass", "Ricochet", solid=False)

    # 7) SIGNATURE FIREBIRD SLIDE-UNDER SILK-DYER RACKS (120 cm clearance: 92 cm sliders burst under at 13 m/s!)
    # Point-symmetric across the S-bend pinch points: (-460, Y=-680..-460) and (+460, Y=460..680)
    for gx_s, gy0_s, gy1_s in ((-460, -695, -455), (460, 455, 695)):
        box(gx_s - 18, gx_s + 18, gy0_s, gy0_s + 24, 0, 225, "lacquer", "SlideCuts")
        box(gx_s - 18, gx_s + 18, gy1_s - 24, gy1_s, 0, 225, "lacquer", "SlideCuts")
        box(gx_s - 22, gx_s + 22, gy0_s, gy1_s, 120, 178, "lacquer", "SlideCuts")
        # Draped crimson & gold silk bolts hanging down to Z=122 cm (clear visual cue for slide-under!)
        box(gx_s - 26, gx_s + 26, gy0_s + 24, gy1_s - 24, 122, 168, "gold_silk", "SlideCuts", solid=False)

    # 8) NORTH & SOUTH VERMILION LANTERN COLONNADES (framing both outer flanking alleys with 10-12m lantern rhythm!)
    for sy in (-1, 1):
        col_y = sy * 760
        for cx in range(-1400, 1401, BAY):
            cyl(cx, col_y, 0, 355, 18.0, "lacquer", "Colonnades", solid=True)
            cyl(cx, col_y, 0, 34, 26.0, "cut", "Colonnades", solid=False)
        # Jade-tiled eave canopy overhanging outer walk (Z=355..410, angled lip)
        ya_c, yb_c = (760, 1270) if sy > 0 else (-1270, -760)
        box(-HALF_X, HALF_X, ya_c, yb_c, 355, 392, "lacquer", "Colonnades", solid=False)
        box(-HALF_X, HALF_X, ya_c, yb_c, 392, 422, "roof", "Colonnades", solid=False)
        # Hanging warm paper lanterns every 1050 cm (10.5 m — ideal for Night pools & Echo Bell lantern chains!)
        for lx in (-1050, 0, 1050):
            paper_lantern(lx, sy * 980, 295, night, intensity=46.0, radius=1320.0, folder="Lanterns")

    # -------------------- LIVE HOUR PIECES (DAY vs NIGHT GAMEPLAY INVERSION) --------------------
    # DAY: Market Tea Stalls & Silk Carts pack the West & East bends of Silk Lane into tight 0-12m CQB lanes!
    for sx, sy, yaw_st in ((-820, -45, 10.0), (820, 45, 190.0), (-260, -245, -14.0), (260, 245, 166.0)):
        crate_prop(sx - 44, sy, 0.0, yaw=yaw_st, scale=(1.12, 1.12, 1.04), folder="HourDay", solid=True, hours="dawn,day", variant="01a")
        sal_prop("His_Med_Storage_Barrel_Wood_Worn_01", sx + 62, sy + 8, 0.0, yaw=yaw_st + 25.0, folder="HourDay", scale=(1.08, 1.08, 1.08), solid=True, hours="dawn,day")
        for dx_p in (-92, 92):
            for dy_p in (-76, 76):
                cyl(sx + dx_p, sy + dy_p, 0, 268, 7.0, "lacquer", "HourDay", solid=False, hours="dawn,day")
        angled_box(sx, sy, 265, 282, 220, 180, yaw_st, "crimson_silk", "HourDay", solid=False, hours="dawn,day")
        angled_box(sx, sy, 280, 290, 232, 192, yaw_st, "gold_silk", "HourDay", solid=False, hours="dawn,day")

    # NIGHT: Stalls vanish (opening Silk Lane for long lantern-lit S-bend peeks!), PLUS:
    # 1) High-wire timber plank catwalk (Z=TIER) bridging NW Tea House Balcony (-460,+260) <-> SE Silk Guild (+460,-260) around Mid!
    box(-460, 460, 280, 385, TIER - 18, TIER, "wood", "HourNight", hours="night")
    box(340, 460, -280, 385, TIER - 18, TIER, "wood", "HourNight", hours="night")
    # Low crouch-cover guard planks along the night catwalk
    box(-260, 120, 280, 296, TIER, TIER + 96, "lacquer", "HourNight", hours="night")
    # 2) Extra glowing fire braziers & Niagara flames framing the burning Jade Pavilion & Moon-Gate at Night!
    fire_ns = u.load_asset("/Game/Vefects/Free_Fire/Shared/Particles/NS_Fire_Medium")
    for fx, fy, fz in ((0.0, 0.0, 262.0), (-640.0, -450.0, 12.0), (640.0, 450.0, 12.0)):
        if fire_ns:
            fa = actors.spawn_actor_from_object(fire_ns, u.Vector(fx, fy, fz), u.Rotator())
            fa.set_folder_path("HourNight")
            fa.set_editor_property("tags", [TAG, u.Name("FBHour:dusk,night"), u.Name("FBNoCol")])
            fa.set_actor_scale3d(u.Vector(1.15, 1.15, 1.15))
        fl = spawn(u.PointLight, fx, fy, fz + 85.0, "HourNight", tags=[u.Name("FBHour:dusk,night"), u.Name("FBNoCol")])
        fl.point_light_component.set_intensity(75.0)
        fl.point_light_component.set_light_color(u.LinearColor(1.0, 0.48, 0.14))
        setp(fl.point_light_component, "attenuation_radius", 1650.0)


def build_perimeter_and_skyline():
    """Physical perimeter walls with see-through portal gates + Ashgate Great Dome (East) & Harbor Mooring Spire (NW)!"""
    # North & South outer granite walls with central see-through iron portal gates
    for sy in (-HALF_Y, HALF_Y):
        box(-HALF_X, -420, sy - 42, sy + 42, 0, 460, "stone", "Perimeter")
        box(420, HALF_X, sy - 42, sy + 42, 0, 460, "stone", "Perimeter")
        box(-420, 420, sy - 28, sy + 28, 0, 110, "lacquer", "Perimeter")
        box(-420, 420, sy - 22, sy + 22, 380, 460, "stone", "Perimeter")
        for gx in range(-360, 361, 90):
            box(gx - 10, gx + 10, sy - 16, sy + 16, 110, 380, "iron", "Perimeter")
    # East & West perimeter walls behind spawn yards
    for sx in (-HALF_X, HALF_X):
        box(sx - 42, sx + 42, -HALF_Y, HALF_Y, 0, 480, "stone", "Perimeter")

    # Distant Universal City Skyline:
    # 1) Ashgate's Great Copper Dome & Bell Tower to the East (shared Ashgate orientation!)
    box(5200, 6800, -1800, 1800, -400, 1500, "skyline", "Skyline", solid=False)
    cyl(6000, 0, 1500, 2240, 900, "skyline", "Skyline", solid=False)
    cyl(6000, 0, 2240, 3050, 860, "copper", "Skyline", solid=False)
    # 2) Harbor Brass Dirigible Mooring Spire to the North-West (teases the Boat Docks & The Skylark!)
    box(-5200, -4400, 2600, 3400, -400, 1450, "skyline", "Skyline", solid=False)
    cyl(-4800, 3000, 1450, 3350, 115.0, "iron", "Skyline", solid=False)
    cyl(-4800, 3000, 3250, 3580, 165.0, "brass", "Skyline", solid=False)
    cyl(-4800, 3000, 3580, 4120, 28.0, "brass", "Skyline", solid=False)
    # 3) Neighboring stepped pagoda rooftops beyond North & South walls
    for bx, by, bw, bd, bh in ((-1800, 2400, 1800, 900, 980), (1400, 2500, 1600, 900, 1120),
                               (-1600, -2500, 1800, 900, 1020), (1600, -2400, 1700, 900, 940)):
        box(bx - bw * 0.5, bx + bw * 0.5, by - bd * 0.5, by + bd * 0.5, -400, bh, "skyline", "Skyline", solid=False)
        pagoda_eave_roof(bx, by, bh, bw * 0.9, bd * 0.9, tiers=1, yaw=0.0, folder="Skyline")


def build_sky_and_realm_actor(night):
    """Calibrated physical lighting + live True-Earth AFBRealmSkyActor & AFBAshgateWorld."""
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
    sl.set_intensity(4.6 if not night else 1.15)

    fog = spawn(u.ExponentialHeightFog, 0, 0, 100, "Lights").component
    setp(fog, "fog_density", 0.005 if not night else 0.019)
    setp(fog, "fog_height_falloff", 0.08)
    setp(fog, "fog_inscattering_luminance", u.LinearColor(0.28, 0.25, 0.20) if not night else u.LinearColor(0.07, 0.035, 0.025))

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
            setp(aw, "active_slice_id", u.Name("canton_row_night" if night else "canton_row_day"))
            setp(aw, "active_hour", u.Name("night" if night else "day"))
            log("placed live FBAshgateWorld (%s)" % ("night" if night else "day"))
    except Exception as ex:
        log("WARN FBAshgateWorld: " + str(ex))


def build_fire_pilot():
    """Node 6 Fire & Rebuilding Lifecycle Pilot (docs/MASTER_NODE_ROADMAP.md, ashgate-fire-states.json):
    Drops the canonical 5-phase FBState:canton_silk_guildhouse cluster (intact -> burning -> charred ->
    rebuilt_plain / restored_guild) onto the SE Silk Dyers' Guildhouse (X=860, Y=-260). Keeps rear &
    inner doorways open in every phase (min_open_routes_during_fire >= 2)."""
    import biome_kit
    import fire_kit
    fm = biome_kit.load_fire_materials()
    node = "canton_silk_guildhouse"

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

    # Phase 1 (burning): Flame curtain + charred cross-timbers sealing the Silk Lane front doorway
    fire_kit.spawn_fire_curtain(fk_box, fk_light, node, 860.0, -260.0, 0.0, width=250.0, height=260.0, yaw=0.0, fire_mats=fm)
    # Phase 2 (charred): Forensic arson scorch-V + pried star-sphere niche + walkable collapsed timber ramp up to 2nd floor!
    fire_kit.spawn_scorch_v_clue(fk_box, node, 640.0, -258.0, 0.0, yaw=0.0, phases="charred", fire_mats=fm)
    fire_kit.spawn_pried_bell_niche(fk_box, node, 1080.0, -258.0, 0.0, yaw=0.0, phases="charred,rebuilt_plain", fire_mats=fm)
    fire_kit.spawn_collapsed_timber_ramp(fk_box, node, 670.0, -10.0, 0.0, 670.0, -242.0, TIER - 12.0, width=155.0, phases="charred", fire_mats=fm)
    # Phase 3A (rebuilt_plain): Stark utilitarian concrete over-wall + climbable builder scaffolding + buried arch lintel
    fire_kit.spawn_rebuilt_plain_scaffold(fk_box, node, 860.0, -240.0, 0.0, length=420.0, height=340.0, yaw=0.0, fire_mats=fm)
    # Phase 3B (restored_guild): Patched stone jambs + brass tie-braces + golden 106 cm hydrant crouch cover + relit lantern
    fire_kit.spawn_restored_guild_kit(fk_box, fk_light, node, 860.0, -250.0, 0.0, width=265.0, height=300.0, yaw=0.0, fire_mats=fm)
    # Node 7: Shootable Treaty Lantern hanging right beside the South Moon-Gate (shooting erupts 3-way shootout!)
    fire_kit.spawn_treaty_lantern(fk_box, fk_light, 0.0, -480.0, 265.0, fire_mats=fm)
    log("placed 5-phase FBState:%s fire & rebuilding pilot cluster + FBTreatyLantern" % node)


def build_starts():
    """Carved granite spawn privacy screens + 4 opposing courtyard starts (3.5-4.5s contact time, zero spawn LOS)."""
    for s in (-1, 1):
        px = s * 1580
        box(px - 24, px + 24, -360, 360, 0, 235, "cut", "Starts")
        box(px - 30, px + 30, -370, 370, 228, 250, "lacquer", "Starts", solid=False)
        box(px - 28, px + 28, -320, 320, 145, 205, "jade_tile", "Starts", solid=False)
    spawn(u.PlayerStart, 1840, -180, 110, "Starts", yaw=180.0)
    spawn(u.PlayerStart, -1840, 180, 110, "Starts", yaw=0.0)
    spawn(u.PlayerStart, 1840, 220, 110, "Starts", yaw=180.0)
    spawn(u.PlayerStart, -1840, -220, 110, "Starts", yaw=0.0)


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

    build_ground()
    build_guildhouse(-1, night)   # North-West Jade Tea House
    build_guildhouse(1, night)    # South-East Silk Dyers' Guildhouse
    build_fire_pilot()            # Node 6: 5-phase FBState:canton_silk_guildhouse pilot cluster
    build_mid_pavilion_and_lanes(night)
    build_perimeter_and_skyline()
    build_sky_and_realm_actor(night)
    build_starts()

    # Set initial editor visibility for ALL FBHour: and FBState: actors so offline shots & initial load match default (intact) state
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
    want = [h.strip() for h in os.environ.get("FB_CANTON", "day,night").split(",") if h.strip()]
    for hour, name in (("day", "L_TownCantonDay"), ("night", "L_TownCantonNight")):
        if hour in want:
            build_one(hour, name)
    log("DONE")
except Exception:
    u.log_error("FB_CANTON " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
