# Step 0 of docs/WORLD_PLAN.md: TWIN YARDS (Day & Night gray-box Duel pocket).
#   L_TownTwinDay   day:   open mid courtyard around the monument, stalls clutter south lane, cellar shut
#   L_TownTwinNight night: wagons barricade mid courtyard, south lane cleared for long sightlines,
#                          buried cellar shortcut OPEN under mid, rooftop plank bridge connects upper windows,
#                          warm gold street lanterns + True-Earth vault stars overhead (zero neon).
#
# Built on town_kit.py scales (BAY=350 cm, TIER=401 cm) so it drops cleanly into Ashgate in Step 4.
# Run: .\tools\ue-twin-yards.ps1 [-Hours day,night]
import json
import math
import os
import sys
import traceback
import unreal as u

MAPS = "/Game/Firebird/Maps/"
MATS = "/Game/Firebird/Materials/TwinYards"
TAG = u.Name("TY")
FIRMAMENT_JSON = "D:/TE-Code/ProductOS/GamesOS/engine/lila-foundation/data/firmament.json"

E = u.EditorAssetLibrary
L = u.MaterialEditingLibrary
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
shape = {n: u.load_asset("/Engine/BasicShapes/" + n) for n in ("Cube", "Cylinder", "Sphere")}

BAY = 350
TIER = 401
HALF_X = 1650       # 33 m east-west (Sun Yard +X, Moon Yard -X)
HALF_Y = 1300       # 26 m north-south (North Arcade +Y, South Wagon Alley -Y)
CELLAR_Z = -340     # Stratum -1 fast shortcut under mid

M = {}


def log(msg):
    u.log("FB_TWIN " + msg)


def setp(obj, key, val):
    try:
        obj.set_editor_property(key, val)
    except Exception as ex:
        log("WARN %s: %s" % (key, str(ex)[:100]))


TOWN_MATS = "/Game/Firebird/Materials/Town/"
WOOD_DIFFUSE = "/Game/Scene_Saloon/Assets/MS/Surfaces/Wall_Wood_Planks_Cracked_01/T_Wall_Wood_Planks_Cracked_01_D"
WOOD_NORMAL = "/Game/Scene_Saloon/Assets/MS/Surfaces/Wall_Wood_Planks_Cracked_01/T_Wall_Wood_Planks_Cracked_01_N"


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


def _sampler_type(tex, normal=False):
    vt = tex.get_editor_property("virtual_texture_streaming")
    s = u.MaterialSamplerType
    if normal:
        return s.SAMPLERTYPE_VIRTUAL_NORMAL if vt else s.SAMPLERTYPE_NORMAL
    return s.SAMPLERTYPE_VIRTUAL_COLOR if vt else s.SAMPLERTYPE_COLOR


def ensure_world_wood():
    """Canonical world-aligned scanned Megascans plank material for Ashgate timber (zero UV stretch)."""
    path = TOWN_MATS + "M_TW_Wood"
    if E.does_asset_exist(path):
        return u.load_asset(path)
    diff = u.load_asset(WOOD_DIFFUSE)
    norm = u.load_asset(WOOD_NORMAL)
    if not diff or not norm:
        alt = u.load_asset("/Game/Firebird/Packs/PeriodArms/M_WalnutOiled")
        if alt:
            return alt
        log("FB_STYLE_FALLBACK M_TW_Wood missing source textures")
        return u.load_asset(TOWN_MATS + "M_TW_Brick")
    m = tools.create_asset("M_TW_Wood", TOWN_MATS.rstrip("/"), u.Material, u.MaterialFactoryNew())
    m.set_editor_property("tangent_space_normal", False)
    fn = "/Engine/Functions/Engine_MaterialFunctions01/Texturing/"
    link = L.connect_material_expressions

    def ex(cls, x, y, **kw):
        e = L.create_material_expression(m, cls, x, y)
        for k, v in kw.items():
            e.set_editor_property(k, v)
        return e

    def world_sample(tex, span, y, normal=False):
        obj = ex(u.MaterialExpressionTextureObject, -900, y, texture=tex, sampler_type=_sampler_type(tex, normal))
        dim = ex(u.MaterialExpressionConstant3Vector, -900, y + 130, constant=u.LinearColor(span, span, span, 0))
        call = ex(u.MaterialExpressionMaterialFunctionCall, -600, y,
                  material_function=u.load_asset(fn + ("WorldAlignedNormal" if normal else "WorldAlignedTexture")))
        pins = [str(n) for n in L.get_material_expression_input_names(call)]
        for want, src in (("TextureObject", obj), ("TextureSize", dim)):
            pin = next(n for n in pins if n.replace(" ", "").startswith(want))
            link(src, "", call, pin)
        return call

    col = world_sample(diff, 190.0, 0, normal=False)
    tint = ex(u.MaterialExpressionConstant3Vector, -300, 120, constant=u.LinearColor(0.58, 0.42, 0.28, 1.0))
    mul = ex(u.MaterialExpressionMultiply, -120, 0)
    link(col, "XYZ Texture", mul, "A")
    link(tint, "", mul, "B")
    L.connect_material_property(mul, "", u.MaterialProperty.MP_BASE_COLOR)
    r = ex(u.MaterialExpressionConstant, -120, 160, r=0.78)
    L.connect_material_property(r, "", u.MaterialProperty.MP_ROUGHNESS)
    nm = world_sample(norm, 190.0, 320, normal=True)
    L.connect_material_property(nm, "XYZ Texture", u.MaterialProperty.MP_NORMAL)
    L.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    L.set_material_usage(m, u.MaterialUsage.MATUSAGE_NANITE)
    L.recompile_material(m)
    E.save_loaded_asset(m, only_if_is_dirty=False)
    return m


def load_town_mat(name):
    path = TOWN_MATS + name
    mat = u.load_asset(path)
    if not mat:
        raise RuntimeError("FB_STYLE_FALLBACK missing canonical material: " + path)
    return mat


def init_materials():
    # Hanseatic / German Guild Quarter Cultural Biome (docs/ASHGATE_BIOMES_AND_CULTURES.md)
    # Rhenish red sandstone + cream lime plaster + dark-oak Fachwerk half-timbering + Rhineland slate roofs
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.modules.pop("biome_kit", None)
    import biome_kit
    M.update(biome_kit.load_biome("hanseatic"))
    bronze_asset = u.load_asset("/Game/Firebird/ArtKitV01/Materials/M_FB_Bronze")
    if bronze_asset:
        M["brass"] = bronze_asset
    # Unified Chiseled Luxury Marble Architectural Palette (Law A2: One committed material grammar — zero unfinished rubble!)
    # 2026-12-19: back to the golden town's own warm stone (Phoenix's look pick, picture C,
    # docs/evidence/look-target/golden-day.jpg). The white Carrara pass read as a grey museum.
    M["stone"] = load_town_mat("M_TW_Wall")
    M["floor"] = load_town_mat("M_TW_Floor")
    M["cut"] = load_town_mat("M_TW_Cut")
    M["trim"] = load_town_mat("M_TW_Cut")
    M["step"] = load_town_mat("M_TW_Step")
    M["plaster"] = load_town_mat("M_TW_Smooth")
    M["dado"] = load_town_mat("M_TW_RomanBrick")
    M["skyline"] = load_town_mat("M_TW_RomanBrick")
    M["cellar"] = load_town_mat("M_TW_NeroMarble")
    M["darkstone"] = load_town_mat("M_TW_NeroMarble")
    M["copper"] = load_town_mat("M_TW_Iron")
    M["copper_coil"] = M["brass"]
    M["lantern"] = make_glow_mat("M_TY_Lantern", (1.0, 0.44, 0.12), glow=2.4)
    M["fire"] = make_glow_mat("M_TY_Fire", (1.0, 0.48, 0.14), glow=5.0)
    # Restrained editorial film night emitters: frosted moon-quartz radium & smoked garnet Red Mercury
    M["radium"] = make_glow_mat("M_TY_RadiumBulb", (0.84, 0.90, 0.94), glow=3.0)
    M["redmercury"] = make_glow_mat("M_TY_RedMercury", (0.64, 0.24, 0.20), glow=3.2)
    M["star"] = make_glow_mat("M_TY_Star", (0.96, 0.96, 0.95), glow=6.0)
    log("FB_STYLE_OK loaded unified chiseled luxury marble & monochrome courtyard PBR palette")


def fluted_marble_col(x, y, z0, height, radius_scale=1.0, folder="Houses", solid=True):
    """Places our Blender-sculpted 16-flute concave Carrara & Nero Marquina marble column (natural H=380 cm)."""
    mesh = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_FlutedMarbleCol")
    if mesh:
        return put_mesh(mesh, x, y, z0, yaw=0.0, folder=folder,
                        scale=(radius_scale, radius_scale, max(0.25, height / 380.0)), solid=solid)
    return cyl(x, y, z0, z0 + height, 42.0 * radius_scale, "cut", folder, solid=solid)


def old_world_piece(name, x, y, z, target_height, yaw=0.0, folder="OldWorldKit", mat=None, solid=False, hours=None):
    """Places a canonical GamesOS OldWorldKit mesh auto-scaled cleanly by its real bounding box."""
    mesh = u.load_asset("/Game/Firebird/Packs/OldWorldKit/" + name)
    if not mesh:
        return None
    b = mesh.get_bounding_box()
    h = max(10.0, float(b.max.z - b.min.z))
    k = float(target_height) / h
    z_adj = z - float(b.min.z) * k
    return put_mesh(mesh, x, y, z_adj, yaw=yaw, folder=folder, scale=(k, k, k), mat=mat, solid=solid, hours=hours)


def decor_piece(name, x, y, z, yaw=0.0, scale=(1.0, 1.0, 1.0), folder="Decor", solid=False, hours=None):
    """Places one of our sculpted Tartarian Courtyard Decor meshes (SM_FB_MarbleUrn, SM_FB_CoatOfArms, SM_FB_GuildSign, SM_FB_PlinthDressing)."""
    mesh = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/" + name)
    if not mesh:
        return None
    return put_mesh(mesh, x, y, z, yaw=yaw, folder=folder, scale=scale, solid=solid, hours=hours)


def marble_plinth(x, y, z0, yaw=0.0, sx=1.0, sy=1.0, sz=1.0, folder="Mid", solid=True, hours=None):
    """Places our Blender-sculpted 3-tier chiseled beveled Carrara & Nero Marquina marble cover plinth."""
    mesh = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_MarblePlinth")
    if mesh:
        return put_mesh(mesh, x, y, z0, yaw=yaw, folder=folder, scale=(sx, sy, sz), solid=solid, hours=hours)
    return angled_box(x, y, z0, z0 + 116 * sz, 180 * sx, 86 * sy, yaw, "cut", folder, solid=solid, hours=hours)


_KIT_INDEX = {}
_GILDED_CACHE = {}
SAL_PROPS = "/Game/Scene_Saloon/Assets/MS/3D/"
TUNNEL_PROPS = "/Game/UndergroundTunnel/Meshes/Props/"


def kit_mesh(piece, nth=0):
    """Load a Megascans 3D stone architecture kit mesh (read-only)."""
    if not _KIT_INDEX:
        for p in E.list_assets("/Game/Fab/Megascans/3D", recursive=True):
            if "StaticMeshes" in p:
                _KIT_INDEX.setdefault(p.split("/")[5], []).append(p)
    hits = [p for k in sorted(_KIT_INDEX) if piece in k for p in sorted(_KIT_INDEX[k])]
    if not hits or nth >= len(hits):
        log("WARN kit_mesh missing: " + piece)
        return None
    return u.load_asset(hits[nth])


def gilded_mat(mesh):
    """Return the existing warmed MI_TW_* material for a Megascans kit mesh (read-only)."""
    if not mesh:
        return None
    src = mesh.get_material(0)
    if not src:
        return None
    name = "MI_TW_" + src.get_name().replace("MI_", "")
    if name not in _GILDED_CACHE:
        path = TOWN_MATS + name
        _GILDED_CACHE[name] = u.load_asset(path) if E.does_asset_exist(path) else src
    return _GILDED_CACHE[name]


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


def stone_piece(piece, x, y, z, yaw=0.0, folder="Detail", scale=(1.0, 1.0, 1.0), solid=False, hours=None):
    m = kit_mesh(piece)
    return put_mesh(m, x, y, z, yaw=yaw, folder=folder, scale=scale, mat=gilded_mat(m), solid=solid, hours=hours)


def sal_prop(name, x, y, z=0.0, yaw=0.0, folder="Props", scale=(1.0, 1.0, 1.0), pitch=0.0, roll=0.0, solid=True, hours=None):
    path = SAL_PROPS + name + "/SM_" + name
    if E.does_asset_exist(path):
        return put_mesh(u.load_asset(path), x, y, z, yaw=yaw, folder=folder, scale=scale, pitch=pitch, roll=roll, solid=solid, hours=hours)
    return None


def cap_height(a, floor_z, cap):
    """Squash a prop so its top sits at most `cap` cm above the floor.
    A jump lifts the feet about 130 cm (MOVEMENT_LOCK: speed 640, gravity 1.6), so a
    cap near 100 keeps cover jumpable. Agent duels stuck on head-high crates (2026-12-20)."""
    if a is None:
        return a
    origin, extent = a.get_actor_bounds(False)
    top = origin.z + extent.z
    if top - floor_z > cap:
        s = a.get_actor_scale3d()
        a.set_actor_scale3d(u.Vector(s.x, s.y, s.z * cap / (top - floor_z)))
        u.log("FB_TWIN capped %s %.0f -> %.0f cm" % (a.get_actor_label(), top - floor_z, cap))
    return a


def crate_prop(x, y, z=0.0, yaw=0.0, scale=(1.25, 1.25, 1.25), folder="Props", solid=True, hours=None, variant="01a"):
    path = TUNNEL_PROPS + "SM_WoodCrate" + variant
    if E.does_asset_exist(path):
        return put_mesh(u.load_asset(path), x, y, z, yaw=yaw, folder=folder, scale=scale, solid=solid, hours=hours)
    return box(x - 55, x + 55, y - 55, y + 55, z, z + 105, "wood", folder, solid=solid, hours=hours)


def ribbed_cupola(cx, cy, z0, radius, height, ribs=12, folder="Detail", solid=False):
    """Sculpted Tartarian verdigris copper dome with vertical brass ribs & turned spire finial."""
    # Stepped brass tambour base collar
    cyl(cx, cy, z0, z0 + height * 0.14, radius * 1.05, "brass", folder, solid=solid)
    # Multi-tier curved verdigris cupola shell (far richer than a raw cylinder or bare sphere)
    tiers = 6
    for i in range(tiers):
        t0, t1 = i / float(tiers), (i + 1) / float(tiers)
        r_mid = radius * math.cos(t0 * math.pi * 0.47)
        za = z0 + height * (0.14 + t0 * 0.72)
        zb = z0 + height * (0.14 + t1 * 0.72)
        cyl(cx, cy, za, zb, max(10.0, r_mid), "copper", folder, solid=solid)
    # Standing brass ribs curving up the cupola
    for k in range(ribs):
        ang = (2.0 * math.pi * k) / ribs
        for i in range(4):
            t = (i + 0.5) / 4.0
            r_at = radius * math.cos(t * math.pi * 0.46) + 3.5
            z_at = z0 + height * (0.14 + t * 0.72)
            a = spawn(u.StaticMeshActor, cx + r_at * math.cos(ang), cy + r_at * math.sin(ang), z_at, folder, yaw=math.degrees(ang), tags=[u.Name("FBNoCol")])
            a.static_mesh_component.set_static_mesh(shape["Cube"])
            a.static_mesh_component.set_material(0, M["brass"])
            a.set_actor_scale3d(u.Vector(0.06, 0.08, (height * 0.22) / 100.0))
            a.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    # Crowning brass lantern finial & spire needle
    top = z0 + height * 0.86
    cyl(cx, cy, top, top + height * 0.16, radius * 0.22, "brass", folder, solid=False)
    cyl(cx, cy, top + height * 0.16, top + height * 0.48, max(3.5, radius * 0.045), "brass", folder, solid=False)


def spawn(cls, x, y, z, folder, yaw=0.0, pitch=0.0, tags=None):
    a = actors.spawn_actor_from_class(cls, u.Vector(x, y, z), u.Rotator(pitch=pitch, yaw=yaw, roll=0.0))
    a.set_folder_path(folder)
    a.set_editor_property("tags", [TAG] + (tags or []))
    return a


def box(x0, x1, y0, y1, z0, z1, mat="stone", folder="Arena", solid=True, hours=None):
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


def cyl(x, y, z0, z1, r, mat="stone", folder="Arena", solid=True, hours=None):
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


def lantern(x, y, z, night, intensity=14.0, radius=1150.0, folder="Lights"):
    # Sculpted 1890s wrought-iron candle lantern (1900K warm tallow candlelight — zero modern LED bright whites!)
    if 80.0 < z < 340.0:
        stone_piece("column_stone_01", x, y, 0.0, yaw=0.0, folder=folder, scale=(0.62, 0.62, max(0.5, (z - 45.0) / 190.0)), solid=False)
    elif z <= 80.0:
        cyl(x, y, z - 40.0, z - 12.0, 8.0, "iron", folder, solid=False)
    lmesh = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Lantern")
    if lmesh:
        out_a = put_mesh(lmesh, x, y, z - 44.0, folder=folder, scale=(1.35, 1.35, 1.35), solid=False, hours="day")
        if out_a:
            for i, slot in enumerate(lmesh.static_materials):
                if "Amber" in str(slot.material_slot_name) or "Glow" in str(slot.material_slot_name):
                    out_a.static_mesh_component.set_material(i, M["dark"])
        lit_a = put_mesh(lmesh, x, y, z - 44.0, folder=folder, scale=(1.38, 1.38, 1.38), solid=False, hours="dawn,dusk,night")
        if lit_a:
            for i, slot in enumerate(lmesh.static_materials):
                if "Amber" in str(slot.material_slot_name) or "Glow" in str(slot.material_slot_name):
                    lit_a.static_mesh_component.set_material(i, M["lantern"])
    else:
        for mat_key, hrs in (("trim", "day"), ("lantern", "dawn,dusk,night")):
            a = spawn(u.StaticMeshActor, x, y, z, folder, tags=[u.Name("FBHour:" + hrs), u.Name("FBNoCol")])
            c = a.static_mesh_component
            c.set_static_mesh(shape["Sphere"])
            c.set_material(0, M[mat_key])
            a.set_actor_scale3d(u.Vector(0.28, 0.28, 0.34))
            c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    p = spawn(u.PointLight, x, y, z + 6.0, folder, tags=[u.Name("FBLantern")])
    lc = p.point_light_component
    lc.set_intensity(intensity)
    lc.set_light_color(u.LinearColor(1.0, 0.42, 0.12))
    setp(lc, "attenuation_radius", radius)
    setp(lc, "source_radius", 24.0)
    lc.set_visibility(night)
    return p


def radium_lamp(x, y, z_base, height=132.0, intensity=34.0, radius=920.0, folder="HourNight", hours="dusk,night"):
    """True-Earth 1900s Radium-Phosphor Glass Cage Inspection Stand (Night Rebuilder crew tech)."""
    cyl(x, y, z_base, z_base + 12.0, 24.0, "iron", folder, solid=False, hours=hours)
    cyl(x, y, z_base + 12.0, z_base + height - 24.0, 4.2, "iron", folder, solid=False, hours=hours)
    cyl(x, y, z_base + height - 28.0, z_base + height - 14.0, 14.0, "brass", folder, solid=False, hours=hours)
    cyl(x, y, z_base + height + 16.0, z_base + height + 24.0, 13.0, "brass", folder, solid=False, hours=hours)
    for k in range(4):
        ang = k * math.pi * 0.5
        cyl(x + 12.0 * math.cos(ang), y + 12.0 * math.sin(ang), z_base + height - 14.0, z_base + height + 16.0, 1.6, "brass", folder, solid=False, hours=hours)
    bulb = spawn(u.StaticMeshActor, x, y, z_base + height, folder, tags=[u.Name("FBHour:" + hours), u.Name("FBNoCol")])
    bulb.static_mesh_component.set_static_mesh(shape["Sphere"])
    bulb.static_mesh_component.set_material(0, M["radium"])
    bulb.set_actor_scale3d(u.Vector(0.19, 0.19, 0.27))
    bulb.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    pl = spawn(u.PointLight, x, y, z_base + height + 8.0, folder, tags=[u.Name("FBHour:" + hours), u.Name("FBNoCol")])
    lc = pl.point_light_component
    lc.set_intensity(intensity)
    lc.set_light_color(u.LinearColor(0.78, 0.86, 0.92))
    setp(lc, "attenuation_radius", radius)


def aether_condenser(x, y, z_base, folder="HourNight", hours="dusk,night"):
    """True-Earth Rebuilder Night Rig: Hammered Copper Induction Coil + Blown-Glass Deep-Ruby Red Mercury Core."""
    box(x - 56, x + 56, y - 56, y + 56, z_base, z_base + 30, "iron", folder, solid=True, hours=hours)
    cyl(x, y, z_base + 30, z_base + 138, 40.0, "copper_coil", folder, solid=True, hours=hours)
    for rz in (z_base + 52, z_base + 86, z_base + 120):
        cyl(x, y, rz - 3.5, rz + 3.5, 44.0, "brass", folder, solid=False, hours=hours)
    for dx in (-42, 42):
        for dy in (-42, 42):
            cyl(x + dx, y + dy, z_base + 30, z_base + 174, 3.6, "brass", folder, solid=False, hours=hours)
    cyl(x, y, z_base + 138, z_base + 150, 30.0, "brass", folder, solid=False, hours=hours)
    cyl(x, y, z_base + 194, z_base + 206, 24.0, "brass", folder, solid=False, hours=hours)
    cyl(x, y, z_base + 206, z_base + 242, 4.5, "copper_coil", folder, solid=False, hours=hours)
    core = spawn(u.StaticMeshActor, x, y, z_base + 172, folder, tags=[u.Name("FBHour:" + hours), u.Name("FBNoCol")])
    core.static_mesh_component.set_static_mesh(shape["Sphere"])
    core.static_mesh_component.set_material(0, M["redmercury"])
    core.set_actor_scale3d(u.Vector(0.29, 0.29, 0.40))
    core.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    pl = spawn(u.PointLight, x, y, z_base + 174, folder, tags=[u.Name("FBHour:" + hours), u.Name("FBNoCol")])
    lc = pl.point_light_component
    lc.set_intensity(38.0)
    lc.set_light_color(u.LinearColor(1.0, 0.20, 0.12))
    setp(lc, "attenuation_radius", 860.0)


def build_ground_and_cellar(night):
    """Ground slab with two cellar stairwells at X = +/-660, Y = 0; sealed by hatches in Day, open at Night."""
    # Outer surrounding ground outside the pocket so distant skyline rests on earth
    box(-18000, 18000, -18000, 18000, -480, -380, "skyline", "Skyline", solid=False)

    # Main arena ground split cleanly around the two cellar openings (pulled inward 60 cm
    # to give a 140 cm flat fighting porch outside each house front arch):
    # Opening W: X in [-700, -400], Y in [-130, 130]
    # Opening E: X in [ 400,  700], Y in [-130, 130]
    box(-HALF_X - 200, HALF_X + 200, 130, HALF_Y + 200, -60, 0, "floor", "Ground")
    box(-HALF_X - 200, HALF_X + 200, -HALF_Y - 200, -130, -60, 0, "floor", "Ground")
    box(-HALF_X - 200, -700, -130, 130, -60, 0, "floor", "Ground")
    box(-400, 400, -130, 130, -60, 0, "floor", "Ground")
    box(700, HALF_X + 200, -130, 130, -60, 0, "floor", "Ground")

    # Stratum -1 Buried Cellar under Mid Courtyard (fast 3-second flank shortcut!)
    box(-820, 820, -240, 240, CELLAR_Z - 40, CELLAR_Z, "cellar", "Cellar")
    box(-820, 820, -280, -240, CELLAR_Z, 0, "cellar", "Cellar")
    box(-820, 820, 240, 280, CELLAR_Z, 0, "cellar", "Cellar")
    box(-860, -820, -280, 280, CELLAR_Z, 0, "cellar", "Cellar")
    box(820, 860, -280, 280, CELLAR_Z, 0, "cellar", "Cellar")
    # Cellar vaulted ribs + central pillar
    for cx in (-350, 0, 350):
        box(cx - 30, cx + 30, -240, 240, -90, -55, "trim", "Cellar")
    # Sloped stairs descending from +/-700 down to +/-400 (wide, crisp footing + 140 cm door threshold)
    stairs(-700, -400, -125, 125, 0, CELLAR_Z, axis="x", steps=10, mat="cellar", folder="Cellar")
    stairs(700, 400, -125, 125, 0, CELLAR_Z, axis="x", steps=10, mat="cellar", folder="Cellar")

    # BOTH Day and Night hour-pieces live in the map (tagged FBHour:day / FBHour:night)
    # so pressing H or running fb.hour transforms Twin Yards LIVE IN-PLACE with zero reload!
    # DAY: heavy iron-banded timber cellar hatches SEAL Stratum -1 flush with street
    for sx in (-550, 550):
        box(sx - 155, sx + 155, -135, 135, -24, 6, "wood", "HourDay", hours="dawn,day,dusk")
        box(sx - 155, sx + 155, -20, 20, 6, 14, "iron", "HourDay", hours="dawn,day,dusk")
    # NIGHT: hatches thrown open upright; serene pale-opal Radium glow & Copper Red-Mercury Altar tucked cleanly
    # inside the subterranean cellar (zero foreground courtyard clutter — soft glow rises naturally from the steps!)
    for s in (-1, 1):
        box(min(s * 400, s * 700), max(s * 400, s * 700), -170, -146, 0, 108, "wood", "HourNight", hours="night")
    radium_lamp(-260, 0, CELLAR_Z, height=124.0, intensity=30.0, radius=920.0, folder="Cellar", hours="dusk,night")
    radium_lamp(260, 0, CELLAR_Z, height=124.0, intensity=30.0, radius=920.0, folder="Cellar", hours="dusk,night")
    aether_condenser(0, 130, CELLAR_Z, folder="Cellar", hours="dusk,night")


def build_house(side, night):
    """Mirrored-with-a-twist 2-story Tartarian house at X = side * [840..1280], Y = [-420..420].
    Two ground exits + exposed 2nd-story front window & north balcony + 2 ways up."""
    s = side  # +1 Sun House (East), -1 Moon House (West)
    x_in = s * 840
    x_out = s * 1280
    xa, xb = min(x_in, x_out), max(x_in, x_out)

    # Front wall (facing mid courtyard): Rhenish red sandstone ground story + warm cream lime-plaster 2nd story
    # Wide central ground archway (Y in [-160, 160], Z in [0, 310]) & exposed 2nd-story window (Y in [-220, 220])
    fx0, fx1 = (x_in, x_in + 45) if s > 0 else (x_in - 45, x_in)
    box(fx0, fx1, -420, -160, 0, TIER, "stone", "Houses")
    box(fx0, fx1, 160, 420, 0, TIER, "stone", "Houses")
    box(fx0, fx1, -160, 160, 310, TIER, "stone", "Houses")
    # 2nd-story warm ivory lime-washed stucco plaster (Hanseatic Fachwerk upper tier!)
    box(fx0, fx1, -420, -220, TIER, TIER * 2, "plaster", "Houses")
    box(fx0, fx1, 220, 420, TIER, TIER * 2, "plaster", "Houses")
    box(fx0, fx1, -220, 220, TIER, TIER + 95, "plaster", "Houses")          # window sill
    box(fx0, fx1, -220, 220, TIER + 310, TIER * 2, "plaster", "Houses")     # upper header
    # Clean classical marble string-course moldings (Law A2 & A4: removed Tudor X-brace timber clash!)
    box(fx0 - 16, fx1 + 16, -432, 432, TIER - 10, TIER + 14, "trim", "Houses", solid=False)
    box(fx0 - 18, fx1 + 18, -434, 434, TIER - 14, TIER - 8, "brass", "Houses", solid=False)

    # Back wall (facing spawn yard): unified honed Carrara ashlar marble
    bx0, bx1 = (x_out - 45, x_out) if s > 0 else (x_out, x_out + 45)
    box(bx0, bx1, -420, -140, 0, TIER, "stone", "Houses")
    box(bx0, bx1, 140, 420, 0, TIER, "stone", "Houses")
    box(bx0, bx1, -140, 140, 300, TIER, "stone", "Houses")
    box(bx0, bx1, -420, 420, TIER, TIER * 2, "plaster", "Houses")

    # South wall: THREE-EXIT POWER BUILDING RULE (MAP_LOGIC_BIBLE 1.2 & 4.2)!
    # Asymmetric 220 cm side doorway onto South Wagon Alley (Sun House closer to yard, Moon House closer to mid)
    sd0, sd1 = (980, 1200) if s > 0 else (-1100, -880)
    box(xa, sd0, -420, -375, 0, TIER, "stone", "Houses")
    box(sd1, xb, -420, -375, 0, TIER, "stone", "Houses")
    box(sd0, sd1, -420, -375, 290, TIER, "stone", "Houses")
    box(xa, xb, -420, -375, TIER, TIER * 2, "plaster", "Houses")
    box(sd0 - 12, sd1 + 12, -426, -370, 286, 304, "trim", "Houses", solid=False)
    # North wall (openings on both ground and 2nd floor to North Balcony!)
    box(xa, xb, 375, 420, 300, TIER + 30, "stone", "Houses")
    box(xa, xb, 375, 420, TIER + 300, TIER * 2, "plaster", "Houses")

    # Refined classical marble eaves cornice & quiet lower ashlar dado plinth on house exterior (zero X-braces!)
    box(xa - 8, xb + 8, -426, -408, TIER - 12, TIER + 10, "trim", "Houses", solid=False)
    box(xa - 8, xb + 8, -426, -408, TIER * 2 - 20, TIER * 2 + 4, "trim", "Houses", solid=False)

    # 2nd-story floor slab & pitched terracotta Tartarian tiled roof (replacing flat green block!)
    box(xa, xb, -410, 410, TIER - 24, TIER, "floor", "Houses")
    box(xa - 28, xb + 28, -445, 445, TIER * 2 - 10, TIER * 2 + 18, "trim", "Houses")
    # Two pitched terracotta roof slopes + brass ridge beam + gable walls
    roof_z = TIER * 2 + 18
    rise = 155.0
    run = (xb - xa) * 0.5 + 48.0
    ang = math.degrees(math.atan2(rise, run))
    mid_x = (xa + xb) * 0.5
    for side_r in (-1, 1):
        ra = spawn(u.StaticMeshActor, mid_x + side_r * run * 0.5, 0.0, roof_z + rise * 0.5, "Houses", yaw=90.0, tags=[u.Name("FBNoCol")])
        ra.static_mesh_component.set_static_mesh(shape["Cube"])
        ra.static_mesh_component.set_material(0, M["roof"])
        ra.set_actor_scale3d(u.Vector(9.2, math.hypot(run, rise) / 100.0 + 0.14, 0.18))
        ra.set_actor_rotation(u.Rotator(pitch=0.0, yaw=90.0, roll=-side_r * ang), False)
        ra.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    box(mid_x - 10, mid_x + 10, -455, 455, roof_z + rise - 6, roof_z + rise + 18, "brass", "Houses", solid=False)

    # Sculpted classical marble corner pilasters on all 4 house corners (both stories, clean Carrara flutes!)
    front_x = x_in - s * 14.0
    fyaw = 90.0 if s > 0 else -90.0
    for cx_p in (xa, xb):
        for cy_p in (-420, 420):
            fluted_marble_col(cx_p, cy_p, 0.0, TIER * 2, radius_scale=0.68, folder="Houses", solid=False)
    # Framed ground archway (16-flute Carrara marble columns + honed Carrara arch over Y in [-160..160])
    for gy in (-175, 175):
        fluted_marble_col(front_x, gy, 0.0, 325.0, radius_scale=0.82, folder="Houses", solid=False)
    a_h = stone_piece("arch_stone_modular_03", front_x, -175.0 if s > 0 else 175.0, 195.0, yaw=fyaw, folder="Houses", scale=(1.0, 1.0, 1.0), solid=False)
    if a_h:
        a_h.static_mesh_component.set_material(0, M["cut"])
    # Carved window sill & flanking fluted marble colonnettes framing the 2nd-story exposed sniper window (Y in [-220..220])
    for wy in (-232, 232):
        fluted_marble_col(front_x, wy, TIER + 88.0, 224.0, radius_scale=0.52, folder="Houses", solid=False)
    box(front_x - 24, front_x + 24, -248, 248, TIER + 78, TIER + 98, "trim", "Houses", solid=False)
    box(front_x - 22, front_x + 22, -248, 248, TIER + 306, TIER + 328, "trim", "Houses", solid=False)

    # North Balcony (Z = TIER, Y in [420..640]) + sculpted gothic carved stone balustrade rail
    box(xa - 20, xb + 20, 420, 660, TIER - 24, TIER, "trim", "Houses")
    rail_mesh = u.load_asset("/Game/Gothic_props_1/Static_meshes/SM_Handrails1")
    if rail_mesh:
        for rx in (xa + 95, xb - 95):
            put_mesh(rail_mesh, rx, 646.0, TIER, yaw=0.0, folder="Houses", scale=(1.32, 1.30, 0.92), mat=M["step"], solid=True)
        # Keep waist-high cover collision clean
        box(xa - 20, xb + 20, 636, 658, TIER, TIER + 96, "trim", "Houses", solid=False)
    else:
        box(xa - 20, xb + 20, 630, 660, TIER, TIER + 100, "trim", "Houses")

    # Way up #1: Back-yard staircase from the spawn yard, ending at the balcony's outer edge (x = s*1300)
    stairs(s * 1600, s * 1300, 440, 620, 0, TIER, axis="x", steps=12, mat="step", folder="Stairs")
    # Way up #2: Front flank steps from mid, ending at the balcony's inner edge (x = s*820); kept south of
    # the night plank bridge (y 540..620) so the bridge is never a ceiling over them
    stairs(s * 500, s * 820, 425, 530, 0, TIER, axis="x", steps=12, mat="step", folder="Stairs")

    # Spawn privacy screen behind each house (dressed with carved stone trim & flanking pilasters)
    px = s * 1360
    box(px - 22, px + 22, -320, 260, 0, 220, "cut", "Houses")
    box(px - 28, px + 28, -328, 268, 212, 232, "trim", "Houses", solid=False)
    for sy_p in (-320, 260):
        stone_piece("pillar_stone_fence_01", px, sy_p, 0.0, folder="Houses", scale=(0.95, 0.95, 1.05), solid=False)
    lantern(s * 760, -370, 265, night, intensity=13.0, radius=1050.0, folder="Lights")
    lantern(s * 760, 370, 265, night, intensity=13.0, radius=1050.0, folder="Lights")
    # Warm 1900K candlelit 2nd-story interior glow (gentle amber, zero blown-out LED white!)
    lantern(s * 1140, 0, TIER + 245, night, intensity=11.0, radius=680.0, folder="Lights")
    # Daylight bounce inside the ground floor: an agent duel fought here read the rival
    # only by its name tag (screen-duel-2, turns 10-15). Soft, shadowless, every hour.
    fill = spawn(u.PointLight, s * 1060, 0, 240, "Lights", tags=[u.Name("FBInteriorFill")])
    fc = fill.point_light_component
    fc.set_intensity(18.0)
    fc.set_light_color(u.LinearColor(1.0, 0.78, 0.55))
    setp(fc, "attenuation_radius", 620.0)
    setp(fc, "source_radius", 160.0)
    fc.set_cast_shadows(False)
    # Same for the covered run under the back staircase and balcony, off the start alley
    # (screen-duel-3, turns 2-16: a fight there at 1.8 m was unreadable).
    under = spawn(u.PointLight, s * 1450, 530, 200, "Lights", tags=[u.Name("FBInteriorFill")])
    uc = under.point_light_component
    uc.set_intensity(14.0)
    uc.set_light_color(u.LinearColor(1.0, 0.78, 0.55))
    setp(uc, "attenuation_radius", 520.0)
    setp(uc, "source_radius", 140.0)
    uc.set_cast_shadows(False)


def angled_box(cx, cy, z0, z1, sx, sy, yaw, mat="stone", folder="Mid", solid=True, hours=None):
    """Rotated solid cover/bank-wall box (MAP_LOGIC_BIBLE: 15-22 deg asymmetric peeks & 45 deg ricochet piers)."""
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


def build_mid_and_lanes(night):
    """Sculpted Tartarian Courtyard Monument, Arched North Arcade, South Wagon Alley, and Day/Night Hour Pieces."""
    # Central Courtyard Anchor: Symmetrical Chiseled Marble Bell-Pavilion (Law A1: square 0-deg architectural axis!)
    # Cupola raised to Z=430..615 (breaks flat 16.8 m window-to-window stare-down cleanly)
    box(-195, 195, -175, 175, 0, 28, "dado", "Mid")
    box(-155, 155, -140, 140, 28, 56, "trim", "Mid")
    box(-112, 112, -104, 104, 56, 256, "cut", "Mid")
    box(-128, 128, -118, 118, 252, 276, "dado", "Mid")
    # 4 sculpted 16-flute marble corner colonnettes aligned squarely with the pavilion
    for dx in (-104, 104):
        for dy in (-96, 96):
            fluted_marble_col(dx, dy, 56.0, 198.0, radius_scale=0.46, folder="Mid", solid=False)
    # Sculpted Tartarian Heraldic Coat-of-Arms Crests mounted proudly on the South & North faces of the Bell-Pavilion!
    decor_piece("SM_FB_CoatOfArms", 0.0, -114.0, 156.0, yaw=0.0, scale=(0.76, 0.76, 0.76), folder="Decor", solid=False)
    decor_piece("SM_FB_CoatOfArms", 0.0, 114.0, 156.0, yaw=180.0, scale=(0.76, 0.76, 0.76), folder="Decor", solid=False)
    # Sculpted bronze Tartarian Bell nestled on the pavilion plinth + raised ribbed cupola sightline breaker!
    bell = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Bell")
    if bell:
        put_mesh(bell, 0.0, 0.0, 276.0, yaw=0.0, folder="Mid", scale=(1.22, 1.22, 1.22), mat=M["brass"], solid=False)
    # Four slender brass canopy posts supporting a raised ribbed pewter cupola
    for dx in (-72, 72):
        for dy in (-72, 72):
            cyl(dx, dy, 276, 430, 6.0, "brass", "Mid", solid=False)
    cyl(0.0, 0.0, 428.0, 570.0, 82.0, "copper", "Mid", solid=True)
    ribbed_cupola(0.0, 0.0, 426.0, radius=104.0, height=165.0, ribs=12, folder="Mid", solid=False)

    # ARCHITECTURAL COURTYARD TERRACE SEATING & LIVED-IN DRESSING (Law A1 & A5: decorated as inhabitants would live in it!)
    for cx_w, cy_w in ((-380, 465), (380, 465), (-380, -465), (380, -465)):
        marble_plinth(cx_w, cy_w, 0.0, yaw=0.0, sx=1.08, sy=0.72, sz=0.90, folder="Mid", solid=True)
        # Fluted Medici marble urn with cypress topiary on outer plinth shoulder + lived-in cloth runner, ledgers, lamp & spyglass!
        sign_x = 1.0 if cx_w > 0 else -1.0
        decor_piece("SM_FB_MarbleUrn", cx_w + sign_x * 62.0, cy_w, 104.5, yaw=0.0, scale=(0.74, 0.74, 0.74), folder="Decor", solid=False)
        decor_piece("SM_FB_PlinthDressing", cx_w - sign_x * 16.0, cy_w, 104.5, yaw=0.0 if cy_w < 0 else 180.0, scale=(1.02, 0.92, 1.02), folder="Decor", solid=False)
        # Gentle 1900K warm tabletop candle glow at Dawn/Dusk/Night (zero modern LED white!)
        tl = spawn(u.PointLight, cx_w - sign_x * 16.0 + 22.0, cy_w, 146.0, "Decor", tags=[u.Name("FBLantern"), u.Name("FBHour:dawn,dusk,night"), u.Name("FBNoCol")])
        tl.point_light_component.set_intensity(5.5)
        tl.point_light_component.set_light_color(u.LinearColor(1.0, 0.42, 0.12))
        setp(tl.point_light_component, "attenuation_radius", 340.0)
        setp(tl.point_light_component, "source_radius", 16.0)

    # REAL MARBLE GARDEN GATEWAY ARCH framing South-Mid (X=0, Y=-455..-185) flush around the Night breachable barricade!
    for gy_p in (-455.0, -185.0):
        fluted_marble_col(0.0, gy_p, 0.0, 275.0, radius_scale=0.58, folder="Mid", solid=True)
    box(-26, 26, -475, -165, 265, 298, "cut", "Mid", solid=False)
    box(-30, 30, -482, -158, 294, 306, "brass", "Mid", solid=False)

    # 45-degree Brass-Clad Ricochet Bank Piers opposite the 4 rear-yard L-turns (12 m Sixgun bank-shot language!)
    for bx_r, by_r, byaw in ((-1340, -740, 45.0), (1340, -740, -45.0), (-1340, 755, -45.0), (1340, 755, 45.0)):
        angled_box(bx_r, by_r, 0, 235, 118, 36, byaw, "cut", "Mid")
        angled_box(bx_r, by_r, 85, 195, 104, 42, byaw, "brass", "Mid", solid=False)

    # Signature Firebird SLIDE-UNDER CUTS (120 cm bottom clearance: 92 cm sliders burst straight under at 13 m/s!)
    # West-South alley cut (-800, Y=-685..-420) & East-North arcade cut (+460, Y=550..760) — clear of all sites & cameras
    for gx_s, gy0_s, gy1_s in ((-800, -685, -425), (460, 550, 755)):
        box(gx_s - 20, gx_s + 20, gy0_s, gy0_s + 24, 0, 210, "wood", "Mid")
        box(gx_s - 20, gx_s + 20, gy1_s - 24, gy1_s, 0, 210, "wood", "Mid")
        box(gx_s - 24, gx_s + 24, gy0_s, gy1_s, 120, 172, "wood", "Mid")
        box(gx_s - 28, gx_s + 28, gy0_s, gy1_s, 120, 130, "brass", "Mid", solid=False)

    # North Covered Arcade (Y in [760..1240]): Sculpted Megascans Fluted Columns + Carved Stone Arches + Cornice!
    box(-HALF_X, HALF_X, 760, 1260, TIER - 24, TIER + 16, "cut", "NorthArcade")
    # Anti-cheese parapet along North Arcade south edge (Z=401..566: prevents accidental hops from North Balcony onto pitched roof!)
    box(-HALF_X, HALF_X, 760, 796, TIER + 16, TIER + 168, "cut", "NorthArcade")
    box(-HALF_X, HALF_X, 754, 802, TIER + 160, TIER + 178, "trim", "NorthArcade", solid=False)
    # Pitched terracotta roof along the North Arcade
    ra_n = spawn(u.StaticMeshActor, 0.0, 1010.0, TIER + 58.0, "NorthArcade", yaw=0.0, tags=[u.Name("FBNoCol")])
    ra_n.static_mesh_component.set_static_mesh(shape["Cube"])
    ra_n.static_mesh_component.set_material(0, M["roof"])
    ra_n.set_actor_scale3d(u.Vector((HALF_X * 2.0) / 100.0, 5.6, 0.16))
    ra_n.set_actor_rotation(u.Rotator(pitch=0.0, yaw=0.0, roll=12.0), False)
    ra_n.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    for cx in range(-1400, 1401, BAY):
        fluted_marble_col(cx, 790.0, 0.0, TIER - 16, radius_scale=0.98, folder="NorthArcade", solid=True)
        if cx < 1400:
            a_na = stone_piece("arch_stone_modular_03", cx, 790.0, 200.0, yaw=0.0, folder="NorthArcade", scale=(1.0, 1.0, 1.0), solid=False)
            if a_na:
                a_na.static_mesh_component.set_material(0, M["cut"])
            box(cx, cx + BAY, 748, 772, TIER - 26, TIER - 4, "darkstone", "NorthArcade", solid=False)
    # Chiseled luxury marble benches/planters inside North Arcade + OldWorldKit Classical Pediment + Tartarian Guild Signboards & Coat of Arms!
    old_world_piece("SM_capitol_portico_pediment", 0.0, 760.0, TIER + 16.0, target_height=185.0, yaw=0.0, folder="OldWorldKit", mat=M["cut"], solid=False)
    # Framed Engraved Bronze & Slate Guild Signboards ("ASHGATE • TWIN YARDS") facing south (-Y, yaw=0) flanking the central pediment!
    for sx_sign in (-485, 485):
        decor_piece("SM_FB_GuildSign", sx_sign, 744.0, TIER + 94.0, yaw=0.0, scale=(0.94, 0.94, 0.94), folder="Decor", solid=False)
        sl_s = spawn(u.PointLight, sx_sign, 675.0, TIER + 128.0, "Decor", tags=[u.Name("FBLantern"), u.Name("FBHour:dawn,dusk,night"), u.Name("FBNoCol")])
        sl_s.point_light_component.set_intensity(6.5)
        sl_s.point_light_component.set_light_color(u.LinearColor(1.0, 0.42, 0.12))
        setp(sl_s.point_light_component, "attenuation_radius", 440.0)
        setp(sl_s.point_light_component, "source_radius", 18.0)
    # Sculpted Tartarian Heraldic Coat-of-Arms Crests ("LUX • RESONANTIA") facing south (-Y, yaw=0) centered inside the North Arcade arches!
    for cx_arm in (-525, 0, 525):
        decor_piece("SM_FB_CoatOfArms", cx_arm, 1242.0, 232.0, yaw=0.0, scale=(1.04, 1.04, 1.04), folder="Decor", solid=False)
        al_c = spawn(u.PointLight, cx_arm, 1150.0, 255.0, "Decor", tags=[u.Name("FBLantern"), u.Name("FBHour:dawn,dusk,night"), u.Name("FBNoCol")])
        al_c.point_light_component.set_intensity(4.5)
        al_c.point_light_component.set_light_color(u.LinearColor(1.0, 0.42, 0.12))
        setp(al_c.point_light_component, "attenuation_radius", 360.0)
        setp(al_c.point_light_component, "source_radius", 18.0)
    for sx_g in (-700, 700):
        old_world_piece("SM_grand_gas_lamp", sx_g, 715.0, 0.0, target_height=315.0, yaw=0.0, folder="OldWorldKit", mat=M["brass"], solid=False)
    for cx in (-525, 0, 525):
        marble_plinth(cx, 1020.0, 0.0, yaw=0.0, sx=0.94, sy=0.95, sz=0.92, folder="NorthArcade", solid=True)
        decor_piece("SM_FB_MarbleUrn", cx + 52.0, 1020.0, 106.5, yaw=0.0, scale=(0.76, 0.76, 0.76), folder="Decor", solid=False)

    # South Wagon Alley (Y in [-1240..-680]): carved stone curb + period street lamps
    box(-HALF_X, HALF_X, -700, -650, 0, 28, "step", "SouthLane")
    lantern(0, -1120, 290, night, folder="Lights")
    lantern(-900, -1120, 290, night, folder="Lights")
    lantern(900, -1120, 290, night, folder="Lights")
    lantern(0, 820, 290, night, folder="Lights")

    # -------------------- LIVE HOUR PIECES (BOTH DAY & NIGHT TAGGED FBHour:) --------------------
    # DAY PIECES: Striped Canvas-and-Crimson Market Stalls + Real Wooden Crates & Barrels (CQB South Alley!)
    for idx_s, sx in enumerate((-620, -120, 380)):
        cap_height(crate_prop(sx - 55, -930, 0.0, yaw=4.0 * (idx_s - 1), scale=(1.25, 1.25, 1.18), folder="HourDay", solid=True, hours="dawn,day", variant="01a"), 0.0, 100.0)
        cap_height(crate_prop(sx + 58, -930, 0.0, yaw=-6.0 * (idx_s - 1), scale=(1.15, 1.15, 1.12), folder="HourDay", solid=True, hours="dawn,day", variant="02a"), 0.0, 100.0)
        cap_height(sal_prop("His_Med_Storage_Barrel_Wood_Worn_01", sx - 132, -920, 0.0, yaw=20.0 * idx_s, folder="HourDay", scale=(1.18, 1.18, 1.18), solid=True, hours="dawn,day"), 0.0, 100.0)
        for dx in (-112, 112):
            for dy in (-1030, -830):
                box(sx + dx - 8, sx + dx + 8, dy - 8, dy + 8, 0, 282, "wood", "HourDay", solid=False, hours="dawn,day")
        # Striped crimson & ochre Hanseatic guild stall awning
        for si in range(6):
            st_a = spawn(u.StaticMeshActor, sx - 115 + si * 46, -930, 292, "HourDay", tags=[u.Name("FBHour:dawn,day"), u.Name("FBNoCol")])
            st_a.static_mesh_component.set_static_mesh(shape["Cube"])
            st_a.static_mesh_component.set_material(0, M["cloth" if si % 2 == 0 else "ochre_cloth"])
            st_a.set_actor_scale3d(u.Vector(0.46, 2.35, 0.04))
            st_a.set_actor_rotation(u.Rotator(pitch=0.0, yaw=0.0, roll=-11.0), False)
            st_a.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    # DAY PIECES (Law A5: market stalls neatly aligned along South Carriage Alley; main marble plaza stays serene & open!)
    # (removed floating mid courtyard crates/plinths that cluttered the ceremonial promenade)

    # NIGHT PIECES (Law A5: supply carriage parked naturally parallel to South Carriage Alley, NOT jammed behind the Bell-Pavilion!)
    box(-640, -390, -985, -855, 0, 108, "wood", "HourNight", hours="dusk,night")
    box(-632, -398, -980, -860, 172, 238, "wood", "HourNight", hours="dusk,night")
    for wx_w in (-600, -430):
        for wy_s in (-1, 1):
            sal_prop("His_Wil_Cart_Wheel_Wood_Old_01", wx_w, -920.0 + wy_s * 74.0, 68.0, yaw=0.0, roll=90.0 * wy_s, folder="HourNight", solid=False, hours="dusk,night")
    # Breachable Night security barricade seated squarely INSIDE the South-Mid marble garden archway (X=0, Y=-320)!
    runtime_gate("gate_twin_mid_breach", "twin_yards", "twin_yards", 0, False, "barricade",
                 0, -320, 0, 0.0, 240.0, 250.0, shut=night, breachable=True, folder="HourNight")
    # Quiet pale-opal Radium lantern on the high rooftop sniper bridge (subtle guide under moonlight)
    radium_lamp(0, 560, TIER, height=112.0, intensity=22.0, radius=760.0, folder="HourNight", hours="night")
    # South Alley night flank barrel clusters (stalls vanished -> long open sightline!)
    sal_prop("His_Med_Storage_Barrel_Wood_Worn_02", -1050, -940, 0.0, yaw=18.0, folder="HourNight", scale=(1.25, 1.25, 1.25), solid=True, hours="dusk,night")
    sal_prop("His_Med_Storage_Barrel_Wood_Worn_01", -975, -905, 0.0, yaw=95.0, folder="HourNight", scale=(1.18, 1.18, 1.18), solid=True, hours="dusk,night")
    sal_prop("His_Med_Storage_Barrel_Wood_Worn_02", 1050, -940, 0.0, yaw=142.0, folder="HourNight", scale=(1.25, 1.25, 1.25), solid=True, hours="dusk,night")
    sal_prop("His_Med_Storage_Barrel_Wood_Worn_01", 975, -905, 0.0, yaw=35.0, folder="HourNight", scale=(1.18, 1.18, 1.18), solid=True, hours="dusk,night")
    # Night-only High Rooftop Plank Bridge (Z = TIER, y 540..620 clear of flank stairs!)
    box(-860, 860, 540, 620, TIER - 16, TIER, "wood", "HourNight", hours="night")
    for bx in (-360, 360):
        box(bx - 110, bx + 110, 540, 556, TIER, TIER + 88, "wood", "HourNight", hours="night")
    # Night brazier firelight inside the central monument cupola (real Niagara fire if available + warm point light)
    fire_ns = u.load_asset("/Game/Vefects/Free_Fire/Shared/Particles/NS_Fire_Medium")
    if fire_ns:
        fa = actors.spawn_actor_from_object(fire_ns, u.Vector(0.0, 0.0, 286.0), u.Rotator())
        fa.set_folder_path("HourNight")
        fa.set_editor_property("tags", [TAG, u.Name("FBHour:dusk,night"), u.Name("FBNoCol")])
        fa.set_actor_scale3d(u.Vector(1.15, 1.15, 1.15))
    else:
        fbox = spawn(u.StaticMeshActor, 0, 0, 330, "HourNight", tags=[u.Name("FBHour:dusk,night"), u.Name("FBNoCol")])
        fbox.static_mesh_component.set_static_mesh(shape["Sphere"])
        fbox.static_mesh_component.set_material(0, M["fire"])
        fbox.set_actor_scale3d(u.Vector(0.45, 0.45, 0.58))
        fbox.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    fl = spawn(u.PointLight, 0, 0, 375, "HourNight", tags=[u.Name("FBHour:dusk,night"), u.Name("FBNoCol")])
    fl.point_light_component.set_intensity(95.0)
    fl.point_light_component.set_light_color(u.LinearColor(1.0, 0.52, 0.16))
    setp(fl.point_light_component, "attenuation_radius", 1900.0)
    # Set initial editor visibility so offline map_shots.py matches the map's default hour cleanly
    want_h = "night" if night else "day"
    for a in actors.get_all_level_actors():
        for tg in a.get_editor_property("tags"):
            ts = str(tg)
            if ts.startswith("FBHour:"):
                ok = want_h in [p.strip() for p in ts[7:].split(",")]
                a.set_actor_hidden_in_game(not ok)
                a.set_is_temporarily_hidden_in_editor(not ok)
                if isinstance(a, u.PointLight):
                    a.point_light_component.set_visibility(ok)
                if not ok:
                    a.set_actor_enable_collision(False)
                break


def build_perimeter_and_skyline():
    """Calm, unified chiseled marble perimeter walls & simple wide architectural portals (Law A2 & A4: zero zebra bars or rough rubble!)."""
    for sy in (-HALF_Y, HALF_Y):
        # Unified honed Carrara ashlar wall with quiet smoked-ash dado base & beveled cap
        box(-HALF_X, -380, sy - 40, sy + 40, 0, 105, "dado", "Perimeter")
        box(-HALF_X, -380, sy - 40, sy + 40, 105, 460, "stone", "Perimeter")
        box(380, HALF_X, sy - 40, sy + 40, 0, 105, "dado", "Perimeter")
        box(380, HALF_X, sy - 40, sy + 40, 105, 460, "stone", "Perimeter")
        # Calm, simple central portal opening (NO busy vertical zebra stripes! Clean low parapet + bronze double-door frame)
        box(-380, 380, sy - 30, sy + 30, 0, 125, "dado", "Perimeter")
        box(-380, 380, sy - 24, sy + 24, 385, 460, "stone", "Perimeter")
        box(-380, 380, sy - 28, sy + 28, 378, 390, "brass", "Perimeter", solid=False)
        for gx in (-370, 0, 370):
            box(gx - 12, gx + 12, sy - 16, sy + 16, 125, 380, "brass", "Perimeter")
        # The parapet is 125 cm and a jump clears ~130, so players hopped out of the arena
        # and duels stalled for 110 s (agent panel ab-*, 2026-12-20). Invisible wall above it.
        seal = box(-380, 380, sy - 30, sy + 30, 125, 900, "dado", "Perimeter")
        if seal:
            seal.set_actor_hidden_in_game(True)
            seal.static_mesh_component.set_cast_shadow(False)
    # East & West perimeter walls behind the spawn yards (unified Carrara marble + quiet dado base)
    for sx in (-HALF_X, HALF_X):
        box(sx - 40, sx + 40, -HALF_Y, HALF_Y, 0, 105, "dado", "Perimeter")
        box(sx - 40, sx + 40, -HALF_Y, HALF_Y, 105, 480, "stone", "Perimeter")

    # Distant Ashgate skyline towers dressed with chiseled Carrara marble cornice bands & fluted architectural ribs (never plain flat boxes!)
    box(4600, 6200, -1800, 1800, -400, 1500, "skyline", "Skyline", solid=False)
    for cz_s in (600, 1050, 1480):
        box(4570, 6230, -1830, 1830, cz_s - 22, cz_s + 22, "trim", "Skyline", solid=False)
    cyl(5400, 0, 1500, 2240, 900, "skyline", "Skyline", solid=False)
    cyl(5400, 0, 1850, 1900, 930, "trim", "Skyline", solid=False)
    cyl(5400, 0, 2190, 2245, 940, "trim", "Skyline", solid=False)
    ribbed_cupola(5400.0, 0.0, 2220.0, radius=910.0, height=1180.0, ribs=16, folder="Skyline", solid=False)
    # Bell tower silhouette + chiseled horizontal marble cornice courses + ribbed belfry cap to the North-East
    box(3800, 4450, 2500, 3150, -400, 2760, "skyline", "Skyline", solid=False)
    for cz_t in (900, 1500, 2100, 2720):
        box(3770, 4480, 2470, 3180, cz_t - 22, cz_t + 22, "trim", "Skyline", solid=False)
    ribbed_cupola(4125.0, 2825.0, 2760.0, radius=310.0, height=580.0, ribs=8, folder="Skyline", solid=False)
    # Neighboring textured ashlar city blocks to North, South, West with marble cornice trim bands
    for bx0, bx1, by0, by1, h in (
        (-5200, -3400, -2400, 2400, 1200),
        (-2800, 2800, 2600, 3900, 1100),
        (-2800, 2800, -3900, -2600, 1050),
    ):
        box(bx0, bx1, by0, by1, -400, h, "skyline", "Skyline", solid=False)
        for cz_b in (520, h - 24):
            box(bx0 - 25, bx1 + 25, by0 - 25, by1 + 25, cz_b - 18, cz_b + 18, "trim", "Skyline", solid=False)


def build_sky_and_realm_actor(night):
    """Spawns single unified True-Earth Sky-Clock lighting rig (matches sky-lighting.v1.json 1:1 — zero per-map hacks)."""
    s = spawn(u.DirectionalLight, 0, 0, 2200, "Lights", yaw=-38.0 if not night else 150.0, pitch=-51.0 if not night else -34.0)
    lc = s.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_intensity(8.8 if not night else 0.92)
    lc.set_light_color(u.LinearColor(1.0, 0.94, 0.86) if not night else u.LinearColor(0.76, 0.84, 0.96))
    setp(lc, "atmosphere_sun_light", not night)
    setp(lc, "volumetric_scattering_intensity", 0.75 if not night else 2.1)

    sky = spawn(u.SkyAtmosphere, 0, 0, 0, "Lights").get_component_by_class(u.SkyAtmosphereComponent)
    setp(sky, "sky_luminance_factor", u.LinearColor(1.0, 1.0, 1.0) if not night else u.LinearColor(0.016, 0.024, 0.056))

    sl = spawn(u.SkyLight, 0, 0, 1600, "Lights").light_component
    sl.set_mobility(u.ComponentMobility.MOVABLE)
    setp(sl, "real_time_capture", True)
    sl.set_intensity(1.00 if not night else 0.16)

    fog = spawn(u.ExponentialHeightFog, 0, 0, 100, "Lights").component
    setp(fog, "fog_density", 0.0035 if not night else 0.0085)
    setp(fog, "fog_height_falloff", 0.08)
    setp(fog, "fog_inscattering_luminance", u.LinearColor(0.28, 0.26, 0.23) if not night else u.LinearColor(0.022, 0.028, 0.048))
    setp(fog, "enable_volumetric_fog", True)

    pp = spawn(u.PostProcessVolume, 0, 0, 0, "Lights")
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for k, v in (
        ("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL),
        ("auto_exposure_apply_physical_camera_exposure", False),
        ("auto_exposure_bias", 0.26 if not night else 0.62),
        ("bloom_intensity", 0.28),
        ("vignette_intensity", 0.36),
        # Locked single-simulation editorial monochrome film grade (sky-lighting.v1.json)
        ("color_saturation", u.Vector4(0.42, 0.42, 0.42, 1.0)),
        ("color_contrast", u.Vector4(1.12, 1.12, 1.12, 1.0)),
        ("color_gain", u.Vector4(1.01, 1.00, 0.97, 1.0) if not night else u.Vector4(0.96, 0.98, 1.03, 1.0)),
        ("local_exposure_shadow_contrast_scale", 0.72),
        ("local_exposure_highlight_contrast_scale", 0.86),
    ):
        setp(st, "override_" + k, True)
        setp(st, k, v)
    pp.set_editor_property("settings", st)

    # Engine-driven courtyard stone reverb (GAME_AUDIO_STANDARD.md GA-5)
    try:
        av = spawn(u.AudioVolume, 0.0, 0.0, 260.0, "Audio")
        av.set_actor_scale3d(u.Vector(18.0, 14.0, 5.0))
        rs = u.ReverbSettings()
        setp(rs, "apply_reverb", True)
        setp(rs, "volume", 0.30)
        setp(rs, "fade_time", 0.6)
        setp(av, "settings", rs)
    except Exception as ex:
        log("WARN AudioVolume: " + str(ex)[:100])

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
                st_a = spawn(u.StaticMeshActor, x, y, z, "VaultPreview", tags=[u.Name("FBHour:night"), u.Name("FBNoCol")])
                sc = st_a.static_mesh_component
                sc.set_static_mesh(shape["Sphere"])
                sc.set_material(0, M["star"])
                s_sz = max(0.8, 2.5 - mag * 0.45)
                st_a.set_actor_scale3d(u.Vector(s_sz, s_sz, s_sz))
                sc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
                sc.set_cast_shadow(False)
        except Exception as ex:
            log("WARN star preview: " + str(ex))

    # Spawn live C++ AFBRealmSkyActor + AFBAshgateWorld (live hour-piece & persistent mark controller!)
    try:
        sky_cls = u.load_class(None, "/Script/Firebird.FBRealmSkyActor")
        if sky_cls:
            ra = spawn(sky_cls, 0, 0, 0, "Lights")
            setp(ra, "dome_id", u.Name("realm"))
            setp(ra, "unix_time", 1790143220.0 if night else 1790107220.0)
            log("placed live FBRealmSkyActor (%s)" % ("night" if night else "day"))
    except Exception as ex:
        log("WARN FBRealmSkyActor not placed: " + str(ex))
    try:
        world_cls = u.load_class(None, "/Script/Firebird.FBAshgateWorld")
        if world_cls:
            aw = spawn(world_cls, 0, 0, 0, "Gates")
            setp(aw, "active_slice_id", u.Name("twin_yards_night" if night else "twin_yards_day"))
            setp(aw, "active_hour", u.Name("night" if night else "day"))
            log("placed live FBAshgateWorld (%s)" % ("night" if night else "day"))
    except Exception as ex:
        log("WARN FBAshgateWorld not placed: " + str(ex))


def build_starts():
    # Seat 0: Sun Yard (+X) facing West; Seat 1 / Rival: Moon Yard (-X) facing East
    spawn(u.PlayerStart, 1460, -180, 110, "Starts", yaw=180.0)
    spawn(u.PlayerStart, -1460, 180, 110, "Starts", yaw=0.0)
    spawn(u.PlayerStart, 1460, 220, 110, "Starts", yaw=180.0)
    spawn(u.PlayerStart, -1460, -220, 110, "Starts", yaw=0.0)
    # Respawn porches nearer mid (FBRespawn reads FBBack). Agent duels spent 20-35 s
    # walking back from the far starts after each tag (docs/FUN_CHECK.md, 2026-12-20).
    # The duel picker still keeps 9 m clear of the rival and out of its sight.
    # FB_TWIN_NO_PORCHES=1 builds without them, for a before/after panel on one game build.
    # Experiment dials (tools/experiment.py): FB_TWIN_PORCH_X moves them toward (<720) or away
    # from (>720) the middle. Keep it within 560-1250 cm: open floor beside the house; past 840
    # the north spots sit under the balcony and the south ones in the wagon alley.
    porch_x = float(os.environ.get("FB_TWIN_PORCH_X", "720"))
    for bx in (() if os.environ.get("FB_TWIN_NO_PORCHES") else (-porch_x, porch_x)):
        # y ±590 keeps a 42 cm capsule clear of the south-lane step (y -650) and the
        # flank stairs (y 530); at ±640 a kickoff there failed to spawn the player.
        for by in (-590, 590):
            spawn(u.TargetPoint, bx, by, 110, "Starts", tags=[u.Name("FBBack")])
            # Soft fill so the first step off the porch never meets a black wall
            # (screen-duel-4, turn 5: the shaded side of the flank stairs read as solid black).
            pf = spawn(u.PointLight, bx, by * 0.92, 230, "Lights", tags=[u.Name("FBInteriorFill")])
            pc = pf.point_light_component
            pc.set_intensity(12.0)
            pc.set_light_color(u.LinearColor(1.0, 0.8, 0.6))
            setp(pc, "attenuation_radius", 480.0)
            setp(pc, "source_radius", 120.0)
            pc.set_cast_shadows(False)


def build_fire_pilot_and_treaty():
    """Node 6 Fire & Rebuilding Pilot (FBState:hanseatic_sun_house) + Node 7 Shootable Treaty Lantern.
    Seals Sun House West archway during burning while keeping back yard, south alley & north balcony open."""
    import biome_kit
    import fire_kit
    fm = biome_kit.load_fire_materials()
    node = "hanseatic_sun_house"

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

    def fk_light(x, y, z, intensity=10000.0, radius=900.0, color=(1.0, 0.42, 0.12)):
        lt = spawn(u.PointLight, x, y, z, "FirePilot")
        if lt is not None:
            lc = lt.point_light_component
            lc.set_intensity(min(14.0, float(intensity) / 500.0))
            setp(lc, "attenuation_radius", float(radius))
            setp(lc, "source_radius", 20.0)
            lc.set_light_color(u.LinearColor(color[0], min(color[1], 0.46), min(color[2], 0.14)))
            setp(lc, "cast_shadows", False)
        return lt

    # Sun House West Courtyard Archway (X=840, Y=0, yaw=90 faces West into courtyard!)
    fire_kit.spawn_fire_curtain(fk_box, fk_light, node, 840.0, 0.0, 0.0, width=300.0, height=275.0, yaw=90.0, fire_mats=fm)
    fire_kit.spawn_scorch_v_clue(fk_box, node, 836.0, -260.0, 0.0, yaw=90.0, phases="charred", fire_mats=fm)
    fire_kit.spawn_pried_bell_niche(fk_box, node, 836.0, 260.0, 0.0, yaw=90.0, phases="charred,rebuilt_plain", fire_mats=fm)
    fire_kit.spawn_collapsed_timber_ramp(fk_box, node, 1090.0, -720.0, 0.0, 1090.0, -432.0, TIER - 12.0, width=150.0, phases="charred", fire_mats=fm)
    fire_kit.spawn_rebuilt_plain_scaffold(fk_box, node, 830.0, 0.0, 0.0, length=420.0, height=340.0, yaw=90.0, fire_mats=fm)
    fire_kit.spawn_restored_guild_kit(fk_box, fk_light, node, 836.0, 0.0, 0.0, width=300.0, height=310.0, yaw=90.0, fire_mats=fm)
    # Shootable Border Seam Treaty Lantern hanging cleanly in South Wagon Alley (clear of marble archway column!)
    fire_kit.spawn_treaty_lantern(fk_box, fk_light, 0.0, -760.0, 245.0, fire_mats=fm)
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

    build_ground_and_cellar(night)
    build_house(1, night)
    build_house(-1, night)
    build_fire_pilot_and_treaty()
    build_mid_and_lanes(night)
    build_perimeter_and_skyline()
    build_sky_and_realm_actor(night)
    build_starts()
    # Set initial editor visibility for ALL FBHour: and FBState: actors so offline shots match default (intact) state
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
    want = [h.strip() for h in os.environ.get("FB_TWIN", "day,night").split(",") if h.strip()]
    for hour, name in (("day", "L_TownTwinDay"), ("night", "L_TownTwinNight")):
        if hour in want:
            build_one(hour, name)
    try:
        res = u.FBRealmSkyActor.run_golden_self_test()
        log("REALMSKY_GOLDEN " + str(res))
    except Exception as ex:
        log("WARN REALMSKY_GOLDEN: " + str(ex))
    log("DONE")
except Exception:
    u.log_error("FB_TWIN " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
