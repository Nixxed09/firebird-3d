# THE ASHGATE UNDERWAY — CENTRAL STATION (Quake-inspired 1870s Pneumatic Subway, Stratum -1).
#   L_TownSubwayDay   day:   parked 1870s brass pneumatic train spans mid tracks (walk-through vestibule + climbable roof),
#                            sunbeams pour through overhead street grates, south maintenance culvert sealed.
#   L_TownSubwayNight night: brass train pulled west into the tunnel -> long open sunken track firing trench,
#                            south under-platform culvert unbars, extra track-to-bridge pneumatic launch vents fire up,
#                            warm gold gas lanterns + live True-Earth vault stars shining down through street grates.
#
# Coordinates sit at Stratum -1 (Track Z=-1240, Platform Z=-1140, Mezzanine Z=-780, ceiling under the street slab at -60,
# Street Z=0): deep enough that the hall fits under the town and every tier has headroom for a 184 cm player.
# The grand north/south stairwells climb 780 cm to the street gates.
# Run: .\tools\ue-subway.ps1 [-Hours day,night]
import json
import math
import os
import traceback
import unreal as u

MAPS = "/Game/Firebird/Maps/"
MATS = "/Game/Firebird/Materials/Subway"
TAG = u.Name("SW")
FIRMAMENT_JSON = "D:/TE-Code/ProductOS/GamesOS/engine/lila-foundation/data/firmament.json"

E = u.EditorAssetLibrary
L = u.MaterialEditingLibrary
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
shape = {n: u.load_asset("/Engine/BasicShapes/" + n) for n in ("Cube", "Cylinder", "Sphere")}

HALF_X = 2100       # 42 m east-west concourse
HALF_Y = 1450       # 29 m north-south hall
TRACK_Z = -1240     # sunken rail track trench
PLAT_Z = -1140      # north & south passenger platforms
MEZZ_Z = -780       # wrapping upper mezzanine + central brass overpass bridge (360 above the platforms, as in L_TownVault)
STREET_Z = 0        # surface street level above the overhead iron grates
VAULT_Z = -60       # underside of the street slab: the station's ceiling
TUNNEL_X = 4300     # the tunnels end in solid rock here
GRAVITY = 980.0 * 1.6   # FirebirdCharacter Gravity 1.6 on the default 980

M = {}


def log(msg):
    u.log("FB_SUBWAY " + msg)


def setp(obj, key, val):
    try:
        obj.set_editor_property(key, val)
    except Exception as ex:
        log("WARN %s: %s" % (key, str(ex)[:100]))


TOWN_MATS = "/Game/Firebird/Materials/Town/"
WOOD_DIFFUSE = "/Game/Scene_Saloon/Assets/MS/Surfaces/Wall_Wood_Planks_Cracked_01/T_Wall_Wood_Planks_Cracked_01_D"
WOOD_NORMAL = "/Game/Scene_Saloon/Assets/MS/Surfaces/Wall_Wood_Planks_Cracked_01/T_Wall_Wood_Planks_Cracked_01_N"


def make_glow_mat(name, rgb, glow=8.0):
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


BRICK_DIFFUSE = "/Game/UndergroundTunnel/Textures/Brick/T_BrickWall01a_BaseColor"
BRICK_NORMAL = "/Game/UndergroundTunnel/Textures/Brick/T_BrickWall01a_Normal"


def ensure_world_masonry(name, span, tint, rough=0.76, desat=0.0, spec=0.5, force_rebuild=False):
    """Canonical world-aligned scanned running-bond brick / glazed ceramic subway tile (1863-1904 historic subway finish)."""
    path = TOWN_MATS + name
    if E.does_asset_exist(path) and not force_rebuild:
        return u.load_asset(path)
    diff = u.load_asset(BRICK_DIFFUSE)
    norm = u.load_asset(BRICK_NORMAL)
    if not diff or not norm:
        log("FB_STYLE_FALLBACK %s missing brick source textures" % name)
        return u.load_asset(TOWN_MATS + "M_TW_Brick")
    if E.does_asset_exist(path):
        m = u.load_asset(path)
        L.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(name, TOWN_MATS.rstrip("/"), u.Material, u.MaterialFactoryNew())
    m.set_editor_property("tangent_space_normal", False)
    fn = "/Engine/Functions/Engine_MaterialFunctions01/Texturing/"
    link = L.connect_material_expressions

    def ex(cls, x, y, **kw):
        e = L.create_material_expression(m, cls, x, y)
        for k, v in kw.items():
            e.set_editor_property(k, v)
        return e

    def world_sample(tex, s_span, y, normal=False):
        obj = ex(u.MaterialExpressionTextureObject, -900, y, texture=tex, sampler_type=_sampler_type(tex, normal))
        dim = ex(u.MaterialExpressionConstant3Vector, -900, y + 130, constant=u.LinearColor(s_span, s_span, s_span, 0))
        call = ex(u.MaterialExpressionMaterialFunctionCall, -600, y,
                  material_function=u.load_asset(fn + ("WorldAlignedNormal" if normal else "WorldAlignedTexture")))
        pins = [str(n) for n in L.get_material_expression_input_names(call)]
        for want, src in (("TextureObject", obj), ("TextureSize", dim)):
            pin = next(n for n in pins if n.replace(" ", "").startswith(want))
            link(src, "", call, pin)
        return call

    col = world_sample(diff, span, 0, normal=False)
    src_col, src_pin = col, "XYZ Texture"
    if desat > 0.0:
        ds = ex(u.MaterialExpressionDesaturation, -340, 0)
        if not link(col, "XYZ Texture", ds, ""):
            raise RuntimeError("FB_STYLE_FALLBACK failed to link Desaturation input for %s" % name)
        frac = ex(u.MaterialExpressionConstant, -500, 120, r=desat)
        link(frac, "", ds, "Fraction")
        # Subtle lift keeps ceramic tiles luminous while preserving crisp dark mortar grooves next to chandeliers
        lift = ex(u.MaterialExpressionAdd, -210, 0, const_b=0.05)
        if not link(ds, "", lift, "A"):
            raise RuntimeError("FB_STYLE_FALLBACK failed to link Add input for %s" % name)
        src_col, src_pin = lift, ""
    tint_n = ex(u.MaterialExpressionConstant3Vector, -210, 140, constant=u.LinearColor(*tint, 1.0))
    mul = ex(u.MaterialExpressionMultiply, -40, 0)
    if not link(src_col, src_pin, mul, "A"):
        raise RuntimeError("FB_STYLE_FALLBACK failed to link Multiply A for %s" % name)
    if not link(tint_n, "", mul, "B"):
        raise RuntimeError("FB_STYLE_FALLBACK failed to link Multiply B for %s" % name)
    L.connect_material_property(mul, "", u.MaterialProperty.MP_BASE_COLOR)
    r = ex(u.MaterialExpressionConstant, -40, 140, r=rough)
    L.connect_material_property(r, "", u.MaterialProperty.MP_ROUGHNESS)
    sp = ex(u.MaterialExpressionConstant, -40, 230, r=spec)
    L.connect_material_property(sp, "", u.MaterialProperty.MP_SPECULAR)
    nm = world_sample(norm, span, 340, normal=True)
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
    # Chiseled Luxury Marble & Editorial Monochromatic Cinema Palette
    # 2K Veined Carrara White Marble, Polished Nero Marquina Black Marble, Hairline Bronze Inlaid Floor & Antique Bronze
    M["stone"] = load_town_mat("M_TW_CarraraMarble")
    M["darkstone"] = load_town_mat("M_TW_NeroMarble")
    M["romanbrick"] = ensure_world_masonry("M_TW_RomanBrick", 210.0, (0.56, 0.49, 0.43), rough=0.84, desat=0.55, spec=0.38)
    M["tile"] = load_town_mat("M_TW_CarraraMarble")
    M["greentile"] = load_town_mat("M_TW_NeroMarble")
    M["floor"] = load_town_mat("M_TW_InlaidMarbleFloor")
    M["trim"] = load_town_mat("M_TW_CarraraMarble")
    M["step"] = load_town_mat("M_TW_CarraraMarble")
    M["blackwater"] = load_town_mat("M_TW_BlackWater")
    bronze_asset = u.load_asset("/Game/Firebird/ArtKitV01/Materials/M_FB_Bronze")
    M["brass"] = bronze_asset if bronze_asset else load_town_mat("M_TW_Brass")
    M["gild"] = M["brass"]
    M["copper"] = load_town_mat("M_TW_Iron")
    M["copper_coil"] = M["brass"]
    M["wood"] = ensure_world_wood()
    M["carpet"] = load_town_mat("M_TW_NeroMarble")
    M["iron"] = load_town_mat("M_TW_Iron")
    M["dark"] = load_town_mat("M_TW_Dark")
    M["skyline"] = load_town_mat("M_TW_Wall")
    # Restrained editorial film light emitters: champagne-ivory gaslight & frosted moon-quartz radium (zero yellow/green!)
    M["lantern"] = make_glow_mat("M_SW_Lantern", (1.0, 0.90, 0.78), glow=3.8)
    M["redlamp"] = make_glow_mat("M_SW_RedLamp", (0.78, 0.30, 0.24), glow=4.5)
    M["radium"] = make_glow_mat("M_SW_RadiumBulb", (0.84, 0.90, 0.94), glow=3.2)
    M["redmercury"] = make_glow_mat("M_SW_RedMercury", (0.64, 0.24, 0.20), glow=3.4)
    M["star"] = make_glow_mat("M_SW_Star", (0.96, 0.96, 0.95), glow=6.0)
    log("FB_STYLE_OK loaded chiseled luxury marble & monochrome cinema PBR palette")


def fluted_marble_col(x, y, z0, height, radius_scale=1.0, folder="Columns", solid=True):
    """Places our Blender-sculpted 16-flute concave Carrara & Nero Marquina marble column (natural H=380 cm)."""
    mesh = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_FlutedMarbleCol")
    if mesh:
        return put_mesh(mesh, x, y, z0, yaw=0.0, folder=folder,
                        scale=(radius_scale, radius_scale, max(0.25, height / 380.0)), solid=solid)
    return cyl(x, y, z0, z0 + height, 42.0 * radius_scale, "tile", folder, solid=solid)


def marble_plinth(x, y, z0, yaw=0.0, sx=1.0, sy=1.0, sz=1.0, folder="Bridge", solid=True, hours=None):
    """Places our Blender-sculpted 3-tier chiseled beveled Carrara & Nero Marquina marble cover plinth."""
    mesh = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_MarblePlinth")
    if mesh:
        return put_mesh(mesh, x, y, z0, yaw=yaw, folder=folder, scale=(sx, sy, sz), solid=solid, hours=hours)
    return box(x - 90 * sx, x + 90 * sx, y - 45 * sy, y + 45 * sy, z0, z0 + 116 * sz, "tile", folder, solid=solid, hours=hours)


_KIT_INDEX = {}
_GILDED_CACHE = {}
SAL_PROPS = "/Game/Scene_Saloon/Assets/MS/3D/"
TUNNEL_PROPS = "/Game/UndergroundTunnel/Meshes/Props/"


def kit_mesh(piece, nth=0):
    """Load a Megascans 3D stone architectural kit mesh (read-only)."""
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
    """Return existing warmed MI_TW_* material for a Megascans kit mesh (read-only)."""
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


def crate_prop(x, y, z=0.0, yaw=0.0, scale=(1.25, 1.25, 1.25), folder="Props", solid=True, hours=None, variant="01a"):
    path = TUNNEL_PROPS + "SM_WoodCrate" + variant
    if E.does_asset_exist(path):
        return put_mesh(u.load_asset(path), x, y, z, yaw=yaw, folder=folder, scale=scale, solid=solid, hours=hours)
    return box(x - 55, x + 55, y - 55, y + 55, z, z + 105, "wood", folder, solid=solid, hours=hours)


def spawn(cls, x, y, z, folder, yaw=0.0, pitch=0.0, tags=None):
    a = actors.spawn_actor_from_class(cls, u.Vector(x, y, z), u.Rotator(pitch=pitch, yaw=yaw, roll=0.0))
    a.set_folder_path(folder)
    a.set_editor_property("tags", [TAG] + (tags or []))
    return a


def box(x0, x1, y0, y1, z0, z1, mat="stone", folder="Station", solid=True, hours=None):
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


def cyl(x, y, z0, z1, r, mat="stone", folder="Station", solid=True, hours=None):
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


def angled_box(cx, cy, z0, z1, sx, sy, yaw, mat="stone", folder="Station", solid=True, hours=None):
    """Rotated solid cover/bank-wall box for 45-degree Brass Ricochet corner reflectors & asymmetric cover."""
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


def stairs(x0, x1, y0, y1, z0, z1, axis="x", steps=10, mat="stone", folder="Stairs", hours=None):
    dz = (z1 - z0) / float(steps)
    for i in range(steps):
        t0, t1 = i / float(steps), (i + 1) / float(steps)
        top = z0 + (i + 1) * dz
        bot = min(z0, top) - 24
        if axis == "x":
            box(x0 + (x1 - x0) * t0, x0 + (x1 - x0) * t1, y0, y1, bot, top, mat, folder, hours=hours)
        else:
            box(x0, x1, y0 + (y1 - y0) * t0, y0 + (y1 - y0) * t1, bot, top, mat, folder, hours=hours)


def lantern(x, y, z, intensity=62.0, radius=1450.0, mat="lantern", col=(1.0, 0.88, 0.74), folder="Lights", always_on=True, hours=None, stand_z=None, night_only_lit=False):
    # Physical 1870s wrought-iron & brass station lantern:
    # When night_only_lit=True, by Day the wrought-iron post stands unlit (dark glass, zero point light)
    # so natural overhead sunbeams own the room; at Night it ignites cleanly via FBHour:dusk,night!
    lmesh = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Lantern")
    if lmesh and mat == "lantern" and stand_z is not None:
        if night_only_lit:
            unlit = put_mesh(lmesh, x, y, stand_z, folder=folder, scale=(1.42, 1.42, 1.42), solid=False, hours="dawn,day")
            if unlit:
                for i, slot in enumerate(lmesh.static_materials):
                    if "Amber" in str(slot.material_slot_name) or "Glow" in str(slot.material_slot_name):
                        unlit.static_mesh_component.set_material(i, M["dark"])
            put_mesh(lmesh, x, y, stand_z, folder=folder, scale=(1.44, 1.44, 1.44), solid=False, hours="dusk,night")
            light_z = stand_z + 185.0
            hours = "dusk,night"
        else:
            put_mesh(lmesh, x, y, stand_z, folder=folder, scale=(1.42, 1.42, 1.42), solid=False, hours=hours)
            light_z = stand_z + 185.0
    else:
        cyl(x, y, z + 14.0, z + 58.0, 5.5, "brass", folder, solid=False, hours=hours)
        gtags = [u.Name("FBNoCol")] + ([u.Name("FBHour:" + hours)] if hours else [])
        a = spawn(u.StaticMeshActor, x, y, z, folder, tags=gtags)
        c = a.static_mesh_component
        c.set_static_mesh(shape["Sphere"])
        c.set_material(0, M[mat])
        a.set_actor_scale3d(u.Vector(0.24, 0.24, 0.30))
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        light_z = z - 20.0
    tags = ([] if always_on else [u.Name("FBLantern")]) + ([u.Name("FBHour:" + hours), u.Name("FBNoCol")] if hours else [])
    p = spawn(u.PointLight, x, y, light_z, folder, tags=tags)
    lc = p.point_light_component
    lc.set_intensity(intensity)
    lc.set_light_color(u.LinearColor(*col))
    setp(lc, "attenuation_radius", radius)
    return p


def brass_chandelier(x, y, z_ceil, drop=210.0, radius=82.0, intensity=56.0, folder="Lights"):
    """1904 NYC City Hall suspended 6-globe brass ring chandelier: unlit dark glass by Day (sun owns the hall),
    blazing warm golden pools across the Guastavino vault & platforms by Night (FBHour:dusk,night)!"""
    z_ring = z_ceil - drop
    # Permanent brass ceiling medallion, suspension stem, octagonal ring & finial
    cyl(x, y, z_ceil - 18.0, z_ceil + 4.0, 34.0, "brass", folder, solid=False)
    cyl(x, y, z_ring, z_ceil - 12.0, 4.5, "brass", folder, solid=False)
    segs = 8
    for i in range(segs):
        a0 = (2.0 * math.pi * i) / segs
        a1 = (2.0 * math.pi * (i + 1)) / segs
        mx = x + radius * math.cos(0.5 * (a0 + a1))
        my = y + radius * math.sin(0.5 * (a0 + a1))
        yaw_s = math.degrees(0.5 * (a0 + a1)) + 90.0
        seg_len = 2.0 * radius * math.sin(math.pi / segs)
        a = spawn(u.StaticMeshActor, mx, my, z_ring, folder, yaw=yaw_s, tags=[u.Name("FBNoCol")])
        a.static_mesh_component.set_static_mesh(shape["Cube"])
        a.static_mesh_component.set_material(0, M["brass"])
        a.set_actor_scale3d(u.Vector(seg_len / 100.0, 0.12, 0.14))
        a.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    cyl(x, y, z_ring - 32.0, z_ring + 14.0, 14.0, "brass", folder, solid=False)
    # 6 glass globes: dark unlit glass by Day, glowing warm amber gaslight by Night!
    for i in range(6):
        ang = (2.0 * math.pi * i) / 6.0
        gx, gy = x + (radius + 6.0) * math.cos(ang), y + (radius + 6.0) * math.sin(ang)
        cyl(gx, gy, z_ring + 4.0, z_ring + 18.0, 11.0, "brass", folder, solid=False)
        for mat_k, hrs in (("trim", "dawn,day"), ("lantern", "dusk,night")):
            gl = spawn(u.StaticMeshActor, gx, gy, z_ring + 28.0, folder, tags=[u.Name("FBHour:" + hrs), u.Name("FBNoCol")])
            gl.static_mesh_component.set_static_mesh(shape["Sphere"])
            gl.static_mesh_component.set_material(0, M[mat_k])
            gl.set_actor_scale3d(u.Vector(0.22, 0.22, 0.28))
            gl.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    # Night-only chandelier lighting: warm champagne-ivory vault wash + gentle downward pool
    for dz, mult, rad in ((48.0, 1.0, 1950.0), (-36.0, 0.78, 1450.0)):
        pl = spawn(u.PointLight, x, y, z_ring + dz, folder, tags=[u.Name("FBHour:dusk,night"), u.Name("FBNoCol")])
        lc = pl.point_light_component
        lc.set_intensity(intensity * mult)
        lc.set_light_color(u.LinearColor(1.0, 0.88, 0.74))
        setp(lc, "attenuation_radius", rad)


def radium_lamp(x, y, z_base, height=138.0, intensity=34.0, radius=920.0, folder="HourNight", hours="dusk,night"):
    """True-Earth 1900s Radium-Phosphor Glass Cage Inspection Stand (moved in by the Night crew!)."""
    # Iron tripod stand + brass protective bulb cage + pale seafoam-jade radioluminescent glass bulb
    cyl(x, y, z_base, z_base + 12.0, 26.0, "iron", folder, solid=False, hours=hours)
    cyl(x, y, z_base + 12.0, z_base + height - 24.0, 4.5, "iron", folder, solid=False, hours=hours)
    cyl(x, y, z_base + height - 28.0, z_base + height - 14.0, 15.0, "brass", folder, solid=False, hours=hours)
    cyl(x, y, z_base + height + 16.0, z_base + height + 24.0, 14.0, "brass", folder, solid=False, hours=hours)
    for k in range(4):
        ang = k * math.pi * 0.5
        cyl(x + 13.0 * math.cos(ang), y + 13.0 * math.sin(ang), z_base + height - 14.0, z_base + height + 16.0, 1.8, "brass", folder, solid=False, hours=hours)
    bulb = spawn(u.StaticMeshActor, x, y, z_base + height, folder, tags=[u.Name("FBHour:" + hours), u.Name("FBNoCol")])
    bulb.static_mesh_component.set_static_mesh(shape["Sphere"])
    bulb.static_mesh_component.set_material(0, M["radium"])
    bulb.set_actor_scale3d(u.Vector(0.20, 0.20, 0.28))
    bulb.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    pl = spawn(u.PointLight, x, y, z_base + height + 8.0, folder, tags=[u.Name("FBHour:" + hours), u.Name("FBNoCol")])
    lc = pl.point_light_component
    lc.set_intensity(intensity)
    lc.set_light_color(u.LinearColor(0.78, 0.86, 0.92))
    setp(lc, "attenuation_radius", radius)


def aether_condenser(x, y, z_base, folder="HourNight", hours="dusk,night"):
    """True-Earth Rebuilder Night Rig: Hammered Copper Induction Coil + Blown-Glass Deep-Ruby Red Mercury Core!"""
    # Heavy bolted cast-iron plinth + stacked copper coil drums + brass tie-rods + glowing Red Mercury ampoule
    box(x - 62, x + 62, y - 62, y + 62, z_base, z_base + 34, "iron", folder, solid=True, hours=hours)
    cyl(x, y, z_base + 34, z_base + 148, 44.0, "copper_coil", folder, solid=True, hours=hours)
    for rz in (z_base + 56, z_base + 92, z_base + 128):
        cyl(x, y, rz - 4, rz + 4, 48.0, "brass", folder, solid=False, hours=hours)
    for dx in (-46, 46):
        for dy in (-46, 46):
            cyl(x + dx, y + dy, z_base + 34, z_base + 184, 4.0, "brass", folder, solid=False, hours=hours)
    # Blown-glass deep-ruby Red Mercury core ampoule perched on the crown ring (harvesting night aether!)
    cyl(x, y, z_base + 148, z_base + 162, 34.0, "brass", folder, solid=False, hours=hours)
    cyl(x, y, z_base + 206, z_base + 220, 26.0, "brass", folder, solid=False, hours=hours)
    cyl(x, y, z_base + 220, z_base + 258, 5.0, "copper_coil", folder, solid=False, hours=hours)
    core = spawn(u.StaticMeshActor, x, y, z_base + 184, folder, tags=[u.Name("FBHour:" + hours), u.Name("FBNoCol")])
    core.static_mesh_component.set_static_mesh(shape["Sphere"])
    core.static_mesh_component.set_material(0, M["redmercury"])
    core.set_actor_scale3d(u.Vector(0.32, 0.32, 0.44))
    core.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    pl = spawn(u.PointLight, x, y, z_base + 186, folder, tags=[u.Name("FBHour:" + hours), u.Name("FBNoCol")])
    lc = pl.point_light_component
    lc.set_intensity(38.0)
    lc.set_light_color(u.LinearColor(1.0, 0.20, 0.12))
    setp(lc, "attenuation_radius", 880.0)


def runtime_gate(gate_id, from_d, to_d, stratum, vertical, style, x, y, z, yaw, width, height, shut=True, folder="Gates"):
    """Places a live runtime AFBGate actor (docs/WORLD_PLAN.md Step 2) controllable by AFBAshgateWorld."""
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
            return g
    except Exception as ex:
        log("WARN FBGate %s: %s" % (gate_id, str(ex)))
    return None


def launch_vent(x, y, z, vx, vy, vz, folder="Vents", hours=None):
    """Places a physical 1870s pneumatic brass air-draft vent (AFBLaunchVent) + decorative grate bars."""
    # Decorative recessed brass vent ring + grate bars (visual read without neon!)
    cyl(x, y, z - 6.0, z + 8.0, 92.0, "brass", folder, solid=False, hours=hours)
    cyl(x, y, z - 4.0, z + 5.0, 76.0, "iron", folder, solid=False, hours=hours)
    for d in (-45, -15, 15, 45):
        box(x - 68, x + 68, y + d - 4, y + d + 4, z + 4, z + 9, "brass", folder, solid=False, hours=hours)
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


def build_track_and_platforms(night):
    """Sunken rail bed (Z=-520), twin tracks, north/south platforms (Z=-420), and climb ramps."""
    # Full solid subterranean bedrock/slab underneath the entire station so no sky ever peeks beneath platforms
    box(-HALF_X - 120, HALF_X + 120, -HALF_Y - 120, HALF_Y + 120, TRACK_Z - 120, TRACK_Z - 40, "darkstone", "Tracks")
    # Solid retaining walls beneath North Mezzanine (full length) and South Mezzanine ends (outside the Culvert)
    box(-HALF_X, HALF_X, 950, HALF_Y, TRACK_Z - 40, MEZZ_Z - 26, "darkstone", "Platforms")
    box(-HALF_X, -1420, -HALF_Y, -950, TRACK_Z - 40, MEZZ_Z - 26, "darkstone", "Platforms")
    box(1420, HALF_X, -HALF_Y, -950, TRACK_Z - 40, MEZZ_Z - 26, "darkstone", "Platforms")

    # Sunken track bed running east-west through the station and into the dark tunnels
    box(-TUNNEL_X, TUNNEL_X, -400, 400, TRACK_Z - 60, TRACK_Z, "darkstone", "Tracks")
    # Timber rail ties + twin polished brass/iron rails
    for tx in range(-TUNNEL_X + 100, TUNNEL_X - 99, 140):
        box(tx - 18, tx + 18, -190, 190, TRACK_Z, TRACK_Z + 12, "wood", "Tracks", solid=False)
    for ry in (-135, 135):
        box(-TUNNEL_X, TUNNEL_X, ry - 8, ry + 8, TRACK_Z + 12, TRACK_Z + 26, "iron", "Tracks", solid=False)

    # North Platform (Y in [360..960], Z=-1140) with historic pale stone safety coping + recessed brick fascia
    box(-HALF_X, HALF_X, 360, 960, TRACK_Z - 60, PLAT_Z, "floor", "Platforms")
    box(-HALF_X, HALF_X, 354, 412, PLAT_Z - 14, PLAT_Z + 2, "step", "Platforms")      # pale European stone safety edge
    box(-HALF_X, HALF_X, 352, 366, PLAT_Z - 10, PLAT_Z + 4, "brass", "Platforms", solid=False)
    box(-HALF_X, HALF_X, 358, 372, TRACK_Z, PLAT_Z - 14, "romanbrick", "Platforms", solid=False)

    # South Platform (Y in [-960..-360], Z=-1140) with historic pale stone safety coping + recessed brick fascia
    box(-HALF_X, HALF_X, -960, -360, TRACK_Z - 60, PLAT_Z, "floor", "Platforms")
    box(-HALF_X, HALF_X, -412, -354, PLAT_Z - 14, PLAT_Z + 2, "step", "Platforms")
    box(-HALF_X, HALF_X, -366, -352, PLAT_Z - 10, PLAT_Z + 4, "brass", "Platforms", solid=False)
    box(-HALF_X, HALF_X, -372, -358, TRACK_Z, PLAT_Z - 14, "romanbrick", "Platforms", solid=False)

    # 4 Easy Stepped Ramps from Track Bed (-1240) up onto Platforms (-1140) so players never get stuck low
    for rx in (-1380, -680, 680, 1380):
        stairs(rx - 95, rx + 95, 240, 385, TRACK_Z, PLAT_Z, axis="y", steps=5, mat="step", folder="Stairs")
        stairs(rx - 95, rx + 95, -240, -385, TRACK_Z, PLAT_Z, axis="y", steps=5, mat="step", folder="Stairs")

    # End tunnel portals & shut iron tunnel gates at X = +/-2100 (1863 Baker Street Victorian Red Roman Brick vaults!)
    pipe_mesh = u.load_asset("/Game/UndergroundTunnel/Meshes/Structural/SM_Tunnel01a_Pipe02a")
    for sx in (-1, 1):
        # Outer brick barrel-vault tunnel beyond station ends (rich Victorian masonry depth!)
        xa, xb = (sx * 2100, sx * TUNNEL_X)
        tx0, tx1 = min(xa, xb), max(xa, xb)
        box(tx0, tx1, -460, -360, TRACK_Z, MEZZ_Z + 40, "romanbrick", "Tunnels")
        box(tx0, tx1, 360, 460, TRACK_Z, MEZZ_Z + 40, "romanbrick", "Tunnels")
        box(tx0, tx1, -460, 460, MEZZ_Z + 20, STREET_Z, "romanbrick", "Tunnels")
        box(sx * TUNNEL_X - 60, sx * TUNNEL_X + 60, -460, 460, TRACK_Z - 60, STREET_Z, "darkstone", "Tunnels")   # rock face
        # Cast-iron pneumatic conduit pipes along tunnel walls
        if pipe_mesh:
            for py_p in (-348, 348):
                for px_p in range(int(tx0) + 300, int(tx1) - 100, 600):
                    put_mesh(pipe_mesh, px_p, py_p, TRACK_Z + 170.0, yaw=0.0 if py_p > 0 else 180.0, folder="Tunnels", scale=(1.2, 1.2, 1.2), mat=M["iron"], solid=False)
        # Shut iron tunnel portcullis on the East end (runtime AFBGate -> Bell-Dynamo Vault)
        gx = sx * 2060
        if sx > 0:
            runtime_gate("gate_subway_vault", "central_station", "bell_vault", -1, False, "portcullis",
                         gx, 0, TRACK_Z, 0.0, 720.0, MEZZ_Z - TRACK_Z, shut=True, folder="Gates")
        else:
            for gy in range(-320, 321, 80):
                box(gx - 12, gx + 12, gy - 10, gy + 10, TRACK_Z, MEZZ_Z, "iron", "Tunnels", hours="dawn,day")
            box(gx - 16, gx + 16, -360, 360, TRACK_Z + 120, TRACK_Z + 150, "iron", "Tunnels", hours="dawn,day")

    # Under-platform South Maintenance Culvert (Y in [-1420..-960], Z = -1240..MEZZ_Z-24)
    # Sealed at West/East bypass ends by iron grates in Day (open at Night), while its center (X in [-240..+240])
    # opens ALWAYS (Day & Night) down into Stratum -2 ("The Sunken Vault") so players can choose to descend anytime!
    box(-1320, 1320, -1420, -960, TRACK_Z - 60, TRACK_Z, "floor", "Culvert")
    # Split South Culvert back wall leaving a wide 480 cm chiseled marble stairwell mouth at X in [-240..+240]!
    box(-1320, -240, -1450, -1400, TRACK_Z, MEZZ_Z, "darkstone", "Culvert")
    box(240, 1320, -1450, -1400, TRACK_Z, MEZZ_Z, "darkstone", "Culvert")
    # Always-open stepped descent from South Platform center (Y=-960, PLAT_Z) into the Sunken Vault vestibule (Y=-1420, TRACK_Z)
    stairs(-220, 220, -960, -1180, PLAT_Z, TRACK_Z, axis="y", steps=5, mat="step", folder="SunkenVault")
    # Day-only wrought-iron wing dividers separating the open Sunken Vault vestibule from the gated West/East culvert flanks
    for vx in (-235, 235):
        for gy in range(-1360, -980, 95):
            box(vx - 8, vx + 8, gy - 8, gy + 8, TRACK_Z, MEZZ_Z - 26, "iron", "Culvert", hours="dawn,day")
        box(vx - 10, vx + 10, -1400, -960, TRACK_Z + 140, TRACK_Z + 162, "iron", "Culvert", hours="dawn,day")
    # Stepped entries connecting South Platform (-1140) down into the Culvert (-1240) at X = +/-1260
    stairs(-1420, -1180, -1260, -960, PLAT_Z, TRACK_Z, axis="x", steps=5, mat="darkstone", folder="Culvert")
    stairs(1420, 1180, -1260, -960, PLAT_Z, TRACK_Z, axis="x", steps=5, mat="darkstone", folder="Culvert")
    # Runtime named AFBGate portals on both culvert ends (Shut by Day, Open by Night, live-toggleable via fb.slice/fb.gate!)
    runtime_gate("gate_subway_culvert_w", "central_station", "central_station", -1, False, "portcullis",
                 -1210, -1170, TRACK_Z, 0.0, 420.0, (MEZZ_Z - 24) - TRACK_Z, shut=(not night), folder="Gates")
    runtime_gate("gate_subway_culvert_e", "central_station", "central_station", -1, False, "portcullis",
                 1210, -1170, TRACK_Z, 0.0, 420.0, (MEZZ_Z - 24) - TRACK_Z, shut=(not night), folder="Gates")
    # NIGHT: culvert is OPEN and quietly illuminated by soft pale ice-opal Radium glass bulbs
    radium_lamp(-520, -1180, TRACK_Z, height=124.0, intensity=26.0, radius=920.0, folder="Culvert", hours="dusk,night")
    radium_lamp(0, -1180, TRACK_Z, height=124.0, intensity=26.0, radius=920.0, folder="Culvert", hours="dusk,night")
    radium_lamp(520, -1180, TRACK_Z, height=124.0, intensity=26.0, radius=920.0, folder="Culvert", hours="dusk,night")

    # DAY OCCUPANTS (Quiet Sunlit Grand Marble Terminal): refined chiseled marble luggage pedestals (FBHour:dawn,day)
    for idx_k, sx in enumerate((-1050, 1050)):
        marble_plinth(sx, 710, PLAT_Z, yaw=6.0 * (idx_k - 0.5), sx=0.82, sy=0.82, sz=0.78, folder="HourDay", solid=True, hours="dawn,day")
        marble_plinth(sx, -710, PLAT_Z, yaw=-6.0 * (idx_k - 0.5), sx=0.82, sy=0.82, sz=0.78, folder="HourDay", solid=True, hours="dawn,day")

    # NIGHT OCCUPANTS (Dignified Rebuilder Night Sanctuary & Subterranean Aether Tap — zero visual clutter!):
    # One singular ceremonial Copper & Red Mercury Resonance Altar in the South nave alcove + 2 subtle track vent radium markers
    aether_condenser(1050, -680, PLAT_Z, folder="HourNight", hours="dusk,night")
    radium_lamp(-440, -175, TRACK_Z, height=118.0, intensity=24.0, radius=820.0, folder="HourNight", hours="dusk,night")
    radium_lamp(440, 175, TRACK_Z, height=118.0, intensity=24.0, radius=820.0, folder="HourNight", hours="dusk,night")
    sal_prop("His_Wil_Cart_Wheel_Wood_Old_01", 940, -700, PLAT_Z + 56.0, yaw=28.0, roll=78.0, folder="HourNight", solid=False, hours="dusk,night")

    # 45-degree Brass-Clad Ricochet Bank Piers along the platform alcoves (clean 12 m Sixgun bank-shots!)
    for sx in (-1, 1):
        for sy in (-1, 1):
            byaw = 45.0 if (sx * sy > 0) else -45.0
            angled_box(sx * 465, sy * 830, PLAT_Z, PLAT_Z + 225, 96, 32, byaw, "stone", "Platforms")
            angled_box(sx * 465, sy * 830, PLAT_Z + 75, PLAT_Z + 185, 84, 38, byaw, "brass", "Platforms", solid=False)

    # NIGHT-ONLY Sunken Track Trench Crouch Cover (106 cm angled brass-bound crates: breaks bare 42 m rail snipe!)
    for tx_c, ty_c, tyaw in ((-880, 165, 16.0), (880, -165, -16.0)):
        angled_box(tx_c, ty_c, TRACK_Z, TRACK_Z + 96, 150, 74, tyaw, "wood", "HourNight", hours="dusk,night")
        angled_box(tx_c, ty_c, TRACK_Z + 94, TRACK_Z + 106, 158, 82, tyaw, "brass", "HourNight", solid=False, hours="dusk,night")


def build_mezzanine_and_bridge():
    """Q3DM6-style wrapping upper mezzanine, sculpted Tartarian arches/columns, central brass overpass, and grand surface stairs."""
    # North Mezzanine Balcony (Y in [920..1450]) — Bookmatched Inlaid Marble & Hairline Bronze Floor!
    box(-HALF_X, HALF_X, 920, HALF_Y, MEZZ_Z - 26, MEZZ_Z, "floor", "Mezzanine")
    # South Mezzanine Balcony (Y in [-1450..-920])
    box(-HALF_X, HALF_X, -HALF_Y, -920, MEZZ_Z - 26, MEZZ_Z, "floor", "Mezzanine")
    # East & West End Galleries (X in [+/-1620..+/-2100], Y in [-920..920])
    box(-HALF_X, -1620, -920, 920, MEZZ_Z - 26, MEZZ_Z, "floor", "Mezzanine")
    box(1620, HALF_X, -920, 920, MEZZ_Z - 26, MEZZ_Z, "floor", "Mezzanine")

    # Carved chiseled Nero Marquina & Carrara marble fascia cornice running along both mezzanine edges
    for sy in (-920, 920):
        box(-HALF_X, HALF_X, sy - 18, sy + 18, MEZZ_Z - 32, MEZZ_Z - 16, "greentile", "Mezzanine", solid=False)
        box(-HALF_X, HALF_X, sy - 22, sy + 22, MEZZ_Z - 16, MEZZ_Z - 2, "brass", "Mezzanine", solid=False)

    # Central Contested Luxury Marble Overpass Bridge (X in [-230..230], Y in [-920..920])
    box(-230, 230, -920, 920, MEZZ_Z - 26, MEZZ_Z, "floor", "Bridge")
    # Two staggered Chiseled 3-Tier Luxury Marble Stelae on the bridge (preserves exact Angle Isolation cover!)
    for px0, px1, py0, py1 in ((-195, -110, 390, 545), (110, 195, -545, -390)):
        cx_p, cy_p = 0.5 * (px0 + px1), 0.5 * (py0 + py1)
        marble_plinth(cx_p, cy_p, MEZZ_Z, yaw=90.0, sx=0.86, sy=0.98, sz=1.82, folder="Bridge", solid=True)
    rail_mesh = u.load_asset("/Game/Gothic_props_1/Static_meshes/SM_Handrails1")
    # Ornate stone-and-brass bridge rails with center jump-drop gaps!
    for sx in (-215, 215):
        if rail_mesh:
            for ry in (-770, -470, 470, 770):
                put_mesh(rail_mesh, sx, ry, MEZZ_Z, yaw=90.0, folder="Bridge", scale=(1.64, 1.20, 0.90), mat=M["step"], solid=True)
        else:
            box(sx - 16, sx + 16, -920, -320, MEZZ_Z, MEZZ_Z + 92, "brass", "Bridge")
            box(sx - 16, sx + 16, 320, 920, MEZZ_Z, MEZZ_Z + 92, "brass", "Bridge")
        box(sx - 18, sx + 18, -920, -320, MEZZ_Z + 90, MEZZ_Z + 104, "brass", "Bridge", solid=False)
        box(sx - 18, sx + 18, 320, 920, MEZZ_Z + 90, MEZZ_Z + 104, "brass", "Bridge", solid=False)
        # Low curb across center drop-down zone (Y in [-320..320]) so you can leap onto the train/tracks!
        box(sx - 14, sx + 14, -320, 320, MEZZ_Z, MEZZ_Z + 22, "brass", "Bridge")
    # Suspended Grand Station Master Bronze Bell hanging from a brass yoke high above the central bridge!
    bell = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Bell")
    if bell:
        cyl(0.0, 0.0, VAULT_Z - 260.0, VAULT_Z - 20.0, 12.0, "brass", "Bridge", solid=False)
        put_mesh(bell, 0.0, 0.0, VAULT_Z - 310.0, yaw=0.0, folder="Bridge", scale=(2.2, 2.2, 2.2), mat=M["brass"], solid=False)

    # Mezzanine gothic carved stone balustrades capped in burnished brass (wide drop/jump gaps preserved for vents!)
    for sy in (-935, 935):
        for xa, xb in ((-1620, -1040), (-500, -230), (230, 500), (1040, 1620)):
            if rail_mesh:
                seg_w = xb - xa
                n_r = max(1, round(seg_w / 182.0))
                k_r = seg_w / (n_r * 182.0)
                for ri in range(n_r):
                    put_mesh(rail_mesh, xa + (ri + 0.5) * 182.0 * k_r, sy, MEZZ_Z, yaw=0.0, folder="Mezzanine", scale=(k_r, 1.25, 0.90), mat=M["step"], solid=True)
            else:
                box(xa, xb, sy - 16, sy + 16, MEZZ_Z, MEZZ_Z + 96, "stone", "Mezzanine")
            box(xa, xb, sy - 20, sy + 20, MEZZ_Z + 92, MEZZ_Z + 106, "brass", "Mezzanine", solid=False)

    # True 16-Flute Chiseled Luxury Marble Columns (Carrara Veined Shaft + Nero Marquina Stepped Base & Astragal)
    col_xs = (-1620, -1050, -480, 480, 1050, 1620)
    for cy in (-935, 935):
        ayaw = 0.0 if cy > 0 else 180.0
        for cx in col_xs:
            # Lower platform 16-flute chiseled marble column (PLAT_Z -> MEZZ_Z)
            fluted_marble_col(cx, cy, PLAT_Z, MEZZ_Z - PLAT_Z, radius_scale=1.12, folder="Columns", solid=True)
            # Upper mezzanine 16-flute chiseled marble column (MEZZ_Z -> VAULT_Z - 64)
            cyl(cx, cy, MEZZ_Z - 26, MEZZ_Z + 4, 62.0, "brass", "Columns", solid=False)
            fluted_marble_col(cx, cy, MEZZ_Z, (VAULT_Z - 64) - MEZZ_Z, radius_scale=1.06, folder="Columns", solid=True)
            # Impost capital abacus & antique bronze necking band where vault ribs spring!
            box(cx - 66, cx + 66, cy - 66, cy + 66, VAULT_Z - 76, VAULT_Z - 52, "greentile", "Columns", solid=False)
            box(cx - 70, cx + 70, cy - 70, cy + 70, VAULT_Z - 56, VAULT_Z - 46, "brass", "Columns", solid=False)
        # Sweeping carved arches spanning between adjacent fluted marble columns (dressed in honed Carrara marble!)
        for ax0, ax1 in ((-1620, -1050), (-1050, -480), (480, 1050), (1050, 1620)):
            span_scale = (ax1 - ax0) / 350.0
            a_up = stone_piece("arch_stone_modular_03", ax0 if cy > 0 else ax1, cy, MEZZ_Z + 320.0, yaw=ayaw, folder="Columns", scale=(span_scale, 1.25, 1.55), solid=False)
            if a_up:
                a_up.static_mesh_component.set_material(0, M["tile"])
            box(ax0 + 40, ax1 - 40, cy - 36, cy + 36, VAULT_Z - 95, VAULT_Z - 58, "greentile", "Columns", solid=False)
            a_lo = stone_piece("arch_stone_modular_03", ax0 if cy > 0 else ax1, cy, PLAT_Z + 140.0, yaw=ayaw, folder="Columns", scale=(span_scale, 1.15, 0.92), solid=False)
            if a_lo:
                a_lo.static_mesh_component.set_material(0, M["tile"])
        # Grand wide arch flanking the central concourse bay (-480 .. +480) high under the skylights
        box(-480, 480, cy - 32, cy + 32, VAULT_Z - 96, VAULT_Z - 58, "greentile", "Columns", solid=False)
        box(-480, 480, cy - 36, cy + 36, VAULT_Z - 104, VAULT_Z - 94, "brass", "Columns", solid=False)

    # Mezzanine gallery chiseled marble cover plinths (luxury marble temple replacement for rustic crates/barrels!)
    for sx in (-1860, 1860):
        for sy in (-1180, 1180):
            marble_plinth(sx, sy, MEZZ_Z, yaw=22.0 if sx > 0 else -18.0, sx=0.92, sy=0.92, sz=0.96, folder="Mezzanine", solid=True)

    # 4 Wide Corner Staircases climbing from Platforms (-1140) up to Mezzanine (-780)
    for sx in (-1, 1):
        for sy in (-1, 1):
            stairs(sx * 1160, sx * 1630, sy * 710, sy * 915, PLAT_Z, MEZZ_Z, axis="x", steps=10, mat="step", folder="Stairs")

    # 4-REGISTER HISTORIC SUBWAY CONCOURSE WALLS (1896 Budapest Zsolnay + 1904 NYC City Hall + 1863 Baker Street):
    # Register 1: Victorian Red Roman Brick Dado (0..115 cm)
    # Register 2: Glossy Glazed Ivory Subway Tile Field (115..320 cm)
    # Register 3: Iconic Emerald-Green Ceramic Tile Frieze framed in Burnished Brass (320..375 cm)
    # Register 4: Upper Roman Brick & Sculpted Stone Wall Pilasters + Recessed Relieving Arches up to Vault!
    def dress_subway_wall_x(x_wall, y0, y1, face_sign):
        # Structural outer wall + 4 decorative interior registers facing inward (+face_sign along X)
        box(x_wall - 45, x_wall + 45, y0, y1, PLAT_Z, VAULT_Z, "romanbrick", "Walls")
        xi = x_wall + face_sign * 47.0
        xa, xb = (xi, xi + 8.0) if face_sign > 0 else (xi - 8.0, xi)
        # Mezzanine 4-register tilework
        box(xa, xb, y0, y1, MEZZ_Z, MEZZ_Z + 112, "romanbrick", "Walls", solid=False)
        box(xa, xb, y0, y1, MEZZ_Z + 112, MEZZ_Z + 124, "brass", "Walls", solid=False)
        box(xa, xb, y0, y1, MEZZ_Z + 124, MEZZ_Z + 335, "tile", "Walls", solid=False)
        box(xa, xb, y0, y1, MEZZ_Z + 335, MEZZ_Z + 347, "brass", "Walls", solid=False)
        box(xa, xb, y0, y1, MEZZ_Z + 347, MEZZ_Z + 402, "greentile", "Walls", solid=False)
        box(xa, xb, y0, y1, MEZZ_Z + 402, MEZZ_Z + 414, "brass", "Walls", solid=False)
        box(xa, xb, y0, y1, MEZZ_Z + 414, VAULT_Z, "tile", "Walls", solid=False)

    def dress_subway_wall_y(x0, x1, y_wall, face_sign):
        box(x0, x1, y_wall - 45, y_wall + 45, PLAT_Z, VAULT_Z, "romanbrick", "Walls")
        yi = y_wall + face_sign * 47.0
        ya, yb = (yi, yi + 8.0) if face_sign > 0 else (yi - 8.0, yi)
        # Lower platform-level glazed tile band (visible along the culvert & platform back walls!)
        box(x0, x1, ya, yb, PLAT_Z + 95, PLAT_Z + 270, "tile", "Walls", solid=False)
        box(x0, x1, ya, yb, PLAT_Z + 270, PLAT_Z + 305, "greentile", "Walls", solid=False)
        # Mezzanine 4-register Budapest/City-Hall glazed ceramic tilework!
        box(x0, x1, ya, yb, MEZZ_Z, MEZZ_Z + 112, "romanbrick", "Walls", solid=False)
        box(x0, x1, ya, yb, MEZZ_Z + 112, MEZZ_Z + 124, "brass", "Walls", solid=False)
        box(x0, x1, ya, yb, MEZZ_Z + 124, MEZZ_Z + 335, "tile", "Walls", solid=False)
        box(x0, x1, ya, yb, MEZZ_Z + 335, MEZZ_Z + 347, "brass", "Walls", solid=False)
        box(x0, x1, ya, yb, MEZZ_Z + 347, MEZZ_Z + 402, "greentile", "Walls", solid=False)
        box(x0, x1, ya, yb, MEZZ_Z + 402, MEZZ_Z + 414, "brass", "Walls", solid=False)
        box(x0, x1, ya, yb, MEZZ_Z + 414, VAULT_Z, "tile", "Walls", solid=False)
        # Sculpted Megascans pilasters dividing the gallery wall into classical Beaux-Arts bays
        pyaw = 0.0 if face_sign < 0 else 180.0
        for px in range(int(x0) + 180, int(x1) - 100, 540):
            stone_piece("pillar_stone_modular_01", px, y_wall + face_sign * 52.0, MEZZ_Z, yaw=pyaw, folder="Walls", scale=(0.95, 0.85, 1.72), solid=False)

    # Outer Station Walls (East, West, North, South)
    for sx in (-HALF_X, HALF_X):
        inward = -1.0 if sx > 0 else 1.0
        dress_subway_wall_x(sx, -HALF_Y, -360, inward)
        dress_subway_wall_x(sx, 360, HALF_Y, inward)
        box(sx - 45, sx + 45, -360, 360, MEZZ_Z + 40, VAULT_Z, "romanbrick", "Walls")
        # Grand carved tunnel portal arch over each rail mouth (Y in [-360..360]) + OldWorldKit Cathedral Rose Window crowning the upper spandrel!
        tyaw = 90.0 if sx > 0 else -90.0
        a_tun = stone_piece("arch_stone_modular_03", sx - (35 if sx > 0 else -35), -360.0 if sx > 0 else 360.0, MEZZ_Z - 160.0, yaw=tyaw, folder="Walls", scale=(2.05, 1.4, 1.35), solid=False)
        if a_tun:
            a_tun.static_mesh_component.set_material(0, M["tile"])
        old_world_piece("SM_cathedral_rose_window", sx - (58 if sx > 0 else -58), 0.0, MEZZ_Z + 185.0, target_height=340.0, yaw=tyaw, folder="OldWorldKit", mat=M["brass"], solid=False)
    # North & South walls leave wide Grand Street-Exit Stairwell portals at X in [-320..320]
    for sy in (-HALF_Y, HALF_Y):
        inward = -1.0 if sy > 0 else 1.0
        dress_subway_wall_y(-HALF_X, -320, sy, inward)
        dress_subway_wall_y(320, HALF_X, sy, inward)
        # Sculpted fluted marble portal columns & honed marble arch framing the sunlit ascent to Ashgate Square!
        pyaw = 0.0 if sy > 0 else 180.0
        for px in (-320, 320):
            fluted_marble_col(px, sy - (25 if sy > 0 else -25), MEZZ_Z, (VAULT_Z - 64) - MEZZ_Z, radius_scale=1.18, folder="SurfaceExits", solid=False)
        a_ex = stone_piece("arch_stone_modular_03", -320.0 if sy > 0 else 320.0, sy - (25 if sy > 0 else -25), MEZZ_Z + 330.0, yaw=pyaw, folder="SurfaceExits", scale=(1.83, 1.35, 1.65), solid=False)
        if a_ex:
            a_ex.static_mesh_component.set_material(0, M["tile"])

    # 2 Grand Surface-Exit Stairwells rising from Mezzanine (-780) up to Stratum 0 (Z=0) Shut Iron Street Gates!
    for sy in (-1, 1):
        y0, y1 = sy * HALF_Y, sy * (HALF_Y + 880)
        ya, yb = min(y0, y1), max(y0, y1) + 0
        stairs(-290, 290, y0, y1, MEZZ_Z, STREET_Z, axis="y", steps=24, mat="step", folder="SurfaceExits")
        box(-340, 340, min(y1, y1 + sy * 300), max(y1, y1 + sy * 300), STREET_Z - 60, STREET_Z, "floor", "SurfaceExits")
        # Stairwell side walls lined in bright glazed subway tile + emerald frieze
        box(-340, -290, ya, yb, MEZZ_Z - 24, STREET_Z + 280, "tile", "SurfaceExits")
        box(290, 340, ya, yb, MEZZ_Z - 24, STREET_Z + 280, "tile", "SurfaceExits")
        # Runtime Vertical AFBGate at top of grand surface stairs (Z=0..250) — opens into Ashgate Square!
        gy = sy * (HALF_Y + 960)
        gid = "gate_square_subway_n" if sy > 0 else "gate_square_subway_s"
        runtime_gate(gid, "square", "central_station", 0, True, "portcullis",
                     0, gy, STREET_Z, 90.0, 580.0, 250.0, shut=True, folder="Gates")


def build_vault_ceiling_and_street_grates():
    """1904 Guastavino luminous ivory-tile coffered vault ceiling, emerald ribs, riveted iron trusses & skylights!"""
    # Ceiling soffit clad in GLOSSY WARM IVORY GUASTAVINO VAULT TILE (reflects chandelier & skylight warmth — zero pitch-black ceiling!)
    box(-HALF_X - 200, HALF_X + 200, 520, HALF_Y + 100, VAULT_Z - 35, VAULT_Z + 20, "tile", "Ceiling")
    box(-HALF_X - 200, HALF_X + 200, -HALF_Y - 100, -520, VAULT_Z - 35, VAULT_Z + 20, "tile", "Ceiling")
    for xa, xb in ((-HALF_X - 200, -1370), (-730, -320), (320, 730), (1370, HALF_X + 200)):
        box(xa, xb, -520, 520, VAULT_Z - 35, VAULT_Z + 20, "tile", "Ceiling")

    # Stepped Guastavino arched ceiling coves curving down from the ceiling toward the outer gallery walls!
    for sy in (-1, 1):
        box(-HALF_X, HALF_X, sy * 1240, sy * HALF_Y, VAULT_Z - 95, VAULT_Z - 35, "tile", "Ceiling", solid=False)
        box(-HALF_X, HALF_X, sy * 1230, sy * 1270, VAULT_Z - 105, VAULT_Z - 85, "greentile", "Ceiling", solid=False)
        box(-HALF_X, HALF_X, sy * 1226, sy * 1246, VAULT_Z - 110, VAULT_Z - 98, "brass", "Ceiling", solid=False)

    # Transverse coffered stone & emerald-tile vault ribs spanning directly between every column pair!
    for rx in (-1620, -1050, -480, 480, 1050, 1620):
        box(rx - 32, rx + 32, -HALF_Y, -520, VAULT_Z - 86, VAULT_Z - 34, "trim", "Ceiling", solid=False)
        box(rx - 32, rx + 32, 520, HALF_Y, VAULT_Z - 86, VAULT_Z - 34, "trim", "Ceiling", solid=False)
        box(rx - 22, rx + 22, -HALF_Y, -520, VAULT_Z - 94, VAULT_Z - 82, "greentile", "Ceiling", solid=False)
        box(rx - 22, rx + 22, 520, HALF_Y, VAULT_Z - 94, VAULT_Z - 82, "greentile", "Ceiling", solid=False)

    # Riveted cast-iron station roof trusses spanning the concourse vault between skylight wells
    beam = u.load_asset("/Game/AbandonedPowerPlant/Assets/Platforms/SM_SteelBeam_01")
    if beam:
        for bx in (-1520, -640, 640, 1520):
            put_mesh(beam, bx, 0.0, VAULT_Z - 62.0, yaw=90.0, folder="Ceiling", scale=(1.1, 5.4, 1.3), mat=M["iron"], solid=False)

    # Coffered emerald-tile & brass skylight frames + iron street grate bars across the 3 huge overhead light-wells
    for sx in (-1050, 0, 1050):
        for dx in (-320, 320):
            box(sx + dx - 34, sx + dx + 34, -520, 520, VAULT_Z - 76, VAULT_Z + 25, "greentile", "Ceiling")
            box(sx + dx - 38, sx + dx + 38, -520, 520, VAULT_Z - 84, VAULT_Z - 68, "brass", "Ceiling", solid=False)
        for dy in (-520, 520):
            box(sx - 354, sx + 354, dy - 30, dy + 30, VAULT_Z - 76, VAULT_Z + 25, "greentile", "Ceiling")
            box(sx - 358, sx + 358, dy - 34, dy + 34, VAULT_Z - 84, VAULT_Z - 68, "brass", "Ceiling", solid=False)
        # Iron street grate ribs (widely spaced so real sunbeams & night stars pour straight down!)
        for gx in range(sx - 240, sx + 241, 120):
            box(gx - 10, gx + 10, -520, 520, VAULT_Z - 12, VAULT_Z + 12, "iron", "Ceiling", solid=False)
        for gy in range(-360, 361, 180):
            box(sx - 320, sx + 320, gy - 10, gy + 10, VAULT_Z - 12, VAULT_Z + 12, "iron", "Ceiling", solid=False)

    # Distant Ashgate Surface City silhouettes visible ABOVE the street grates & exit stair gates!
    for bx0, bx1, by0, by1, h in (
        (-4500, -2400, 1200, 3200, 1500),
        (2400, 4500, 1200, 3200, 1650),
        (-4500, -2400, -3200, -1200, 1400),
        (2400, 4500, -3200, -1200, 1550),
        (4200, 5600, -900, 900, 2200),
    ):
        box(bx0, bx1, by0, by1, STREET_Z, h, "skyline", "Skyline", solid=False)
    # Great Dome silhouette to the East (consistent Ashgate orientation!)
    dome = spawn(u.StaticMeshActor, 4900, 0, 2200, "Skyline")
    dome.static_mesh_component.set_static_mesh(shape["Sphere"])
    dome.static_mesh_component.set_material(0, M["copper"])
    dome.set_actor_scale3d(u.Vector(16.0, 16.0, 14.0))
    dome.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)


def build_pneumatic_train(cx, night, hours=None):
    """1870s ornate brass-and-wood pneumatic passenger car centered at X = cx.
    By Day (cx=0): parked across mid with open walk-through vestibule + climbable copper roof.
    By Night: pulled wholly into the west tunnel with glowing red tail lamp."""
    half_len = 1020
    x0, x1 = cx - half_len, cx + half_len
    y0, y1 = -205, 205
    z_floor = TRACK_Z + 44        # one 44 cm step up from the track bed; 56 cm down from the platform
    z_roof = TRACK_Z + 285        # a middle tier between platform and mezzanine, reached by the day ramps
    folder = "TrainDay" if not night else "TrainNight"

    # Heavy undercarriage & floor + crimson carpet inside
    box(x0, x1, y0 + 25, y1 - 25, TRACK_Z + 22, z_floor, "iron", folder, hours=hours)
    box(x0 + 20, x1 - 20, y0 + 15, y1 - 15, z_floor, z_floor + 8, "carpet", folder, hours=hours)
    # Curved verdigris copper & brass roof (walkable high crossing in Day!)
    # Roof in two halves: the middle is open to the sky-well because the overpass passes only ~150 cm above it
    for ra, rb in ((x0, cx - 260), (cx + 260, x1)):
        box(ra - 15, rb + 15, y0 - 10, y1 + 10, z_roof - 22, z_roof, "copper", folder, hours=hours)
        box(ra - 20, rb + 20, y0 - 14, y1 + 14, z_roof - 26, z_roof - 16, "brass", folder, hours=hours)

    # Side walls with WIDE open walk-through doors at center (cx +/- 190) and ends (cx +/- 640)
    for sy in (y0, y1 - 24):
        for seg_a, seg_b in ((x0, cx - 760), (cx - 500, cx - 190), (cx + 190, cx + 500), (cx + 760, x1)):
            box(seg_a, seg_b, sy, sy + 24, z_floor, z_floor + 105, "wood", folder, hours=hours)
            box(seg_a, seg_b, sy, sy + 24, z_floor + 195, z_roof - 22, "brass", folder, hours=hours)
            # Window mullions
            box(seg_a, seg_a + 18, sy, sy + 24, z_floor + 105, z_floor + 195, "brass", folder, hours=hours)
            box(seg_b - 18, seg_b, sy, sy + 24, z_floor + 105, z_floor + 195, "brass", folder, hours=hours)

    # Rounded brass nose / tail ends + warm cabin lanterns
    for ex in (x0, x1):
        box(ex - 24, ex + 24, y0, y1, z_floor, z_roof - 22, "brass", folder, hours=hours)
    lantern(cx - 420, 0, z_roof - 42, intensity=38.0, radius=750.0, folder=folder, hours=hours)
    lantern(cx + 420, 0, z_roof - 42, intensity=38.0, radius=750.0, folder=folder, hours=hours)

    if not night:
        # DAY: sloped timber boarding ramps at both ends so players sprint straight onto the train roof!
        stairs(x0 - 340, x0, -140, 140, TRACK_Z, z_roof, axis="x", steps=10, mat="wood", folder=folder, hours=hours)
        stairs(x1 + 340, x1, -140, 140, TRACK_Z, z_roof, axis="x", steps=10, mat="wood", folder=folder, hours=hours)
        # DAY-ONLY Train-Roof -> Central Overpass Vault Trunks (+68 cm step puts feet 107 cm below Mezzanine: clean 1-jump vault!)
        for tx_v in (cx - 420, cx + 420):
            box(tx_v - 75, tx_v + 75, -115, 115, z_roof, z_roof + 62, "wood", folder, hours=hours)
            box(tx_v - 80, tx_v + 80, -120, 120, z_roof + 58, z_roof + 68, "brass", folder, hours=hours)
    else:
        # NIGHT: glowing red rear signal lamp shining out of the dark west tunnel
        lantern(x1 + 42, 0, z_floor + 115, intensity=55.0, radius=900.0, mat="redlamp", col=(1.0, 0.24, 0.10), folder=folder, hours=hours)


def build_vents_and_lights(night):
    """Pneumatic air-draft vents (Quake jump-pad feel) + warm physical gas lanterns."""
    # 2 Always-on Platform -> Mezzanine pneumatic vents (launch players cleanly onto upper balconies!)
    # 1150 up peaks ~420 cm: 60 cm over the 360 cm rise; 530 sideways lands ~1.1 m onto the mezzanine
    launch_vent(-780, 560, PLAT_Z, 0.0, 530.0, 1150.0)
    launch_vent(780, -560, PLAT_Z, 0.0, -530.0, 1150.0)

    # NIGHT BONUS: 2 Track-Bed -> Central Bridge pneumatic vents fire up once the train clears (live FBHour:night!)
    # 1300 up peaks ~540 cm: clears the 460 cm rise plus the bridge curb; 370 sideways lands near the bridge middle
    launch_vent(-520, 0, TRACK_Z, 370.0, 0.0, 1300.0, folder="HourNight", hours="night")
    launch_vent(520, 0, TRACK_Z, -370.0, 0.0, 1300.0, folder="HourNight", hours="night")

    # DAYLIGHT ONLY: Natural golden-blue skylight bounce pouring down from the 3 overhead street grates (FBHour:dawn,day)!
    # By Day, sunlight & sky from ABOVE own the station while lamps & chandeliers rest unlit!
    for sx_sun in (-1050, 0, 1050):
        dl = spawn(u.PointLight, sx_sun, 0, VAULT_Z - 165.0, "HourDay", tags=[u.Name("FBHour:dawn,day"), u.Name("FBNoCol")])
        dlc = dl.point_light_component
        dlc.set_intensity(145.0)
        dlc.set_light_color(u.LinearColor(0.95, 0.94, 0.88))
        setp(dlc, "attenuation_radius", 2400.0)
        for sy_b in (-880, 880):
            sb = spawn(u.PointLight, sx_sun, sy_b, MEZZ_Z + 310.0, "HourDay", tags=[u.Name("FBHour:dawn,day"), u.Name("FBNoCol")])
            sbc = sb.point_light_component
            sbc.set_intensity(48.0)
            sbc.set_light_color(u.LinearColor(0.84, 0.90, 1.0))
            setp(sbc, "attenuation_radius", 1750.0)

    # NIGHT ONLY: Crisp silvery-slate True-Earth Moonlight pouring down through the 3 overhead grates onto the dark wet tracks!
    for sx_m in (-1050, 0, 1050):
        ml = spawn(u.PointLight, sx_m, 0, VAULT_Z - 150.0, "HourNight", tags=[u.Name("FBHour:dusk,night"), u.Name("FBNoCol")])
        mlc = ml.point_light_component
        mlc.set_intensity(46.0)
        mlc.set_light_color(u.LinearColor(0.76, 0.84, 0.96))
        setp(mlc, "attenuation_radius", 2100.0)

    # RESTRAINED TEMPLE LIGHTING: only 4 dignified bridge-portal lamps (removing 14 cluttered walkway lamp trunks!)
    # Unlit dark glass by Day; soft warm sanctuary glow by Night.
    p_int = 32.0
    for bx in (-205, 205):
        for by in (-890, 890):
            lantern(bx, by, MEZZ_Z + 185, intensity=p_int, radius=1300.0, stand_z=MEZZ_Z, night_only_lit=True)
    # 6 Grand, Well-Spaced Antique-Bronze Nave Chandeliers (Grand Central / Pantheon rhythm — serene & uncluttered!)
    ch_int = 58.0
    for cx_c in (-1050, 1050):
        brass_chandelier(cx_c, 1140, VAULT_Z - 35, drop=215.0, radius=78.0, intensity=ch_int)
        brass_chandelier(cx_c, -1140, VAULT_Z - 35, drop=215.0, radius=78.0, intensity=ch_int)
    for cy_c in (-660, 660):
        brass_chandelier(0, cy_c, VAULT_Z - 35, drop=230.0, radius=92.0, intensity=ch_int * 1.15)


def build_sunken_vault(night):
    """Stratum -2 ('The Sunken Vault'): Voluntary horror descent off Central Station's South Culvert.
    NO locked doors behind you — you choose to descend, you can always sprint back up the marble stairs,
    but the deeper you walk into the half-buried flooded marble colonnade, the faster The Buried Stalker
    hunts your footsteps/light, cuts off the stairs, and drags you into the dark!"""
    GAL_Z = -1720
    DEEP_Z = -2040
    F = "SunkenVault"

    # ---- THRESHOLD 1: THE GRAND MARBLE DESCENT STAIRS (Y: -1420 -> -2200, Z: -1240 -> -1720) ----
    # Antique-bronze warning threshold inlaid flush across the top step of the descent
    box(-245, 245, -1434, -1412, TRACK_Z - 4, TRACK_Z + 4, "brass", F, solid=False)
    for sx in (-250, 250):
        fluted_marble_col(sx, -1420, TRACK_Z, 410, radius_scale=0.95, folder=F, solid=True)
    box(-290, 290, -1445, -1395, TRACK_Z + 390, TRACK_Z + 445, "greentile", F)
    box(-298, 298, -1452, -1388, TRACK_Z + 382, TRACK_Z + 394, "brass", F, solid=False)

    stairs(-240, 240, -1420, -2200, TRACK_Z, GAL_Z, axis="y", steps=16, mat="step", folder=F)
    for sx in (-1, 1):
        wx0, wx1 = (240, 310) if sx > 0 else (-310, -240)
        box(wx0, wx1, -2220, -1400, GAL_Z - 60, TRACK_Z + 440, "greentile", F)
        for iy, iz in ((-1620, -1360), (-1880, -1520), (-2120, -1680)):
            fluted_marble_col(sx * 228, iy, iz, 380, radius_scale=0.68, folder=F, solid=False)
    box(-320, 320, -2220, -1400, TRACK_Z + 380, TRACK_Z + 460, "greentile", F)
    # Seal upper bulkhead between stairwell ceiling (TRACK_Z+380) and gallery ceiling (GAL_Z+460) so zero void peeks above!
    box(-320, 320, -2220, -2180, GAL_Z + 460, TRACK_Z + 460, "greentile", F)
    # Single warm ivory chandelier spill at top of stairs — fades rapidly as you go down!
    lantern(0, -1520, TRACK_Z + 295, intensity=24.0, radius=760.0, folder=F)

    # ---- THRESHOLD 2: THE BURIED MARBLE GALLERY (Y: -2200 -> -3220, Z = -1720, X: -860..+860) ----
    box(-920, 920, -3260, -2180, GAL_Z - 80, GAL_Z, "floor", F)
    box(-860, 860, -3220, -2240, GAL_Z - 2, GAL_Z + 5, "blackwater", F, solid=False)
    box(-920, -860, -3260, -2180, GAL_Z, GAL_Z + 490, "tile", F)
    box(860, 920, -3260, -2180, GAL_Z, GAL_Z + 490, "tile", F)
    box(-920, -240, -2220, -2180, GAL_Z, GAL_Z + 490, "tile", F)
    box(240, 920, -2220, -2180, GAL_Z, GAL_Z + 490, "tile", F)
    box(-920, 920, -3260, -2180, GAL_Z + 460, GAL_Z + 540, "greentile", F)
    for gx in (-460, 460):
        for gy in (-2440, -2780, -3100):
            fluted_marble_col(gx, gy, GAL_Z - 55, 535, radius_scale=1.08, folder=F, solid=True)
        box(gx - 58, gx + 58, -3220, -2200, GAL_Z + 415, GAL_Z + 465, "tile", F, solid=False)
    radium_lamp(-790, -2520, GAL_Z, height=138.0, intensity=15.0, radius=760.0, folder=F)
    radium_lamp(790, -2960, GAL_Z, height=138.0, intensity=13.0, radius=740.0, folder=F)
    # Two half-submerged tilted broken marble column drums resting in the mudflood black water!
    for bx_d, by_d, byaw_d, broll_d in ((-260, -2640, 24.0, 74.0), (285, -2940, -32.0, -78.0)):
        drum = spawn(u.StaticMeshActor, bx_d, by_d, GAL_Z + 14.0, F, yaw=byaw_d, tags=[u.Name("FBNoCol")])
        drum.static_mesh_component.set_static_mesh(shape["Cylinder"])
        drum.static_mesh_component.set_material(0, M["tile"])
        drum.set_actor_scale3d(u.Vector(0.86, 0.86, 1.35))
        drum.set_actor_rotation(u.Rotator(pitch=0.0, yaw=byaw_d, roll=broll_d), False)
        drum.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)

    # ---- THRESHOLD 3: THE DEEP VAULT / THE TAKEN FLOOR (Y: -3220 -> -4880, Z = -2040, X: -1120..+1120) ----
    stairs(-320, 320, -3220, -3580, GAL_Z, DEEP_Z, axis="y", steps=12, mat="step", folder=F)
    box(-1140, -320, -3600, -3200, DEEP_Z, GAL_Z + 490, "greentile", F)
    box(320, 1140, -3600, -3200, DEEP_Z, GAL_Z + 490, "greentile", F)
    box(-1180, 1180, -4920, -3540, DEEP_Z - 80, DEEP_Z, "greentile", F)
    box(-1120, 1120, -4860, -3580, DEEP_Z - 2, DEEP_Z + 6, "blackwater", F, solid=False)
    box(-1180, -1120, -4920, -3540, DEEP_Z, DEEP_Z + 640, "greentile", F)
    box(1120, 1180, -4920, -3540, DEEP_Z, DEEP_Z + 640, "greentile", F)
    box(-1180, 1180, -4920, -4860, DEEP_Z, DEEP_Z + 640, "greentile", F)
    box(-1180, 1180, -4920, -3200, DEEP_Z + 580, GAL_Z + 540, "greentile", F)
    for dx in (-440, 440, -860, 860):
        for dy in (-3780, -4150, -4520):
            fluted_marble_col(dx, dy, DEEP_Z - 45, 640, radius_scale=1.18, folder=F, solid=True)
        box(dx - 64, dx + 64, -4860, -3580, DEEP_Z + 530, DEEP_Z + 585, "tile", F, solid=False)

    # THE TEMPTATION: Forbidden Red Mercury Relic Altar at the far back of the flooded marble hall (X=0, Y=-4560)
    box(-210, 210, -4740, -4380, DEEP_Z, DEEP_Z + 38, "greentile", F)
    box(-155, 155, -4685, -4435, DEEP_Z + 38, DEEP_Z + 72, "tile", F)
    marble_plinth(0, -4560, DEEP_Z + 72, yaw=0.0, sx=0.92, sy=0.92, sz=0.72, folder=F, solid=True)
    cyl(0, -4560, DEEP_Z + 156, DEEP_Z + 225, 16.0, "redmercury", F, solid=False)
    cyl(0, -4560, DEEP_Z + 148, DEEP_Z + 162, 26.0, "brass", F, solid=False)
    cyl(0, -4560, DEEP_Z + 220, DEEP_Z + 234, 26.0, "brass", F, solid=False)
    altar_l = spawn(u.PointLight, 0, -4560, DEEP_Z + 255, F, tags=[u.Name("FBNoCol")])
    altar_lc = altar_l.point_light_component
    altar_lc.set_intensity(42.0)
    altar_lc.set_light_color(u.LinearColor(0.72, 0.22, 0.18))
    setp(altar_lc, "attenuation_radius", 1650.0)
    # Two ultra-dim grazing pale moon-quartz sconces along outer Deep Vault columns so silhouettes & fluted marble pop out of pitch darkness!
    for sx_v in (-760, 760):
        radium_lamp(sx_v, -4020, DEEP_Z, height=136.0, intensity=12.0, radius=920.0, folder=F)
    try:
        pick_cls = u.load_class(None, "/Script/Firebird.FBWeaponPickup")
        if pick_cls:
            spawn(pick_cls, 0, -4420, DEEP_Z + 108, F)
    except Exception as ex:
        log("WARN Vault FBWeaponPickup: " + str(ex))

    # THE TAKEN ALCOVE (X=-860, Y=-4150, Z=DEEP_Z): iron-barred marble recess for co-op 20s rescue window!
    for by in (-4320, -3980):
        box(-1120, -680, by - 22, by + 22, DEEP_Z, DEEP_Z + 440, "greentile", F)
    for gy in (-4280, -4240, -4060, -4020):
        box(-692, -674, gy - 6, gy + 6, DEEP_Z, DEEP_Z + 440, "iron", F, solid=False)
    radium_lamp(-1010, -4150, DEEP_Z, height=130.0, intensity=11.0, radius=580.0, folder=F)

    # LIVE APEX PREDATOR: Spawn The Buried Stalker lurking in the deep fluted-column shadows!
    try:
        stalker_cls = u.load_class(None, "/Script/Firebird.FBBuriedStalker")
        if stalker_cls:
            spawn(stalker_cls, 220, -4220, DEEP_Z + 115, F, yaw=90.0)
            log("placed live AFBBuriedStalker in Stratum -2 Sunken Vault")
    except Exception as ex:
        log("WARN AFBBuriedStalker: " + str(ex))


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


def build_audio_reverb():
    """GAME_AUDIO_STANDARD.md GA-5: Engine-driven room reverb volumes (Lofty Marble Concourse vs. Damp Flooded Sunken Vault)."""
    def place_reverb(cx, cy, cz, sx, sy, sz, vol, prio, label):
        try:
            av = spawn(u.AudioVolume, cx, cy, cz, "Audio")
            av.set_actor_scale3d(u.Vector(sx / 200.0, sy / 200.0, sz / 200.0))
            setp(av, "priority", float(prio))
            rs = u.ReverbSettings()
            setp(rs, "apply_reverb", True)
            setp(rs, "volume", float(vol))
            setp(rs, "fade_time", 0.75)
            setp(av, "settings", rs)
            log("placed AudioVolume reverb (%s, vol=%.2f)" % (label, vol))
        except Exception as ex:
            log("WARN AudioVolume %s: %s" % (label, str(ex)[:100]))
    place_reverb(0.0, 0.0, -720.0, 4400.0, 3200.0, 1400.0, 0.55, 1.0, "CathedralConcourse")
    place_reverb(0.0, -3200.0, -1720.0, 2600.0, 3700.0, 1200.0, 0.90, 2.0, "SunkenVaultCistern")


def build_sky_and_realm_actor(night):
    """Calibrated physical lighting + live True-Earth AFBRealmSkyActor visible through the street grates."""
    s = spawn(u.DirectionalLight, 0, 0, 2400, "Lights", yaw=-34.0 if not night else 150.0, pitch=-54.0 if not night else -28.0)
    lc = s.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_intensity(9.2 if not night else 0.55)
    lc.set_light_color(u.LinearColor(1.0, 0.84, 0.64) if not night else u.LinearColor(0.45, 0.60, 1.0))
    setp(lc, "atmosphere_sun_light", True)

    sky = spawn(u.SkyAtmosphere, 0, 0, 0, "Lights").get_component_by_class(u.SkyAtmosphereComponent)
    setp(sky, "sky_luminance_factor", u.LinearColor(1.0, 1.0, 1.0) if not night else u.LinearColor(0.02, 0.03, 0.06))

    sl = spawn(u.SkyLight, 0, 0, 1600, "Lights").light_component
    sl.set_mobility(u.ComponentMobility.MOVABLE)
    setp(sl, "real_time_capture", True)
    sl.set_intensity(3.8 if not night else 1.0)

    fog = spawn(u.ExponentialHeightFog, 0, 0, PLAT_Z + 300, "Lights").component
    setp(fog, "fog_density", 0.008 if not night else 0.016)
    setp(fog, "fog_height_falloff", 0.08)
    setp(fog, "fog_inscattering_luminance", u.LinearColor(0.28, 0.24, 0.18) if not night else u.LinearColor(0.06, 0.04, 0.03))

    pp = spawn(u.PostProcessVolume, 0, 0, 0, "Lights")
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for k, v in (
        ("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL),
        ("auto_exposure_apply_physical_camera_exposure", False),
        ("auto_exposure_bias", 1.00 if not night else 1.08),
        ("bloom_intensity", 0.30),
        ("vignette_intensity", 0.38),
        # Editorial monochromatic film grade (Villeneuve / Deakins tonal discipline — zero strong greens/yellows!)
        ("color_saturation", u.Vector4(0.42, 0.42, 0.42, 1.0)),
        ("color_contrast", u.Vector4(1.12, 1.12, 1.12, 1.0)),
        ("color_gain", u.Vector4(1.02, 1.00, 0.96, 1.0) if not night else u.Vector4(0.96, 0.98, 1.03, 1.0)),
        ("local_exposure_shadow_contrast_scale", 0.72),
        ("local_exposure_highlight_contrast_scale", 0.86),
    ):
        setp(st, "override_" + k, True)
        setp(st, k, v)
    pp.set_editor_property("settings", st)

    # Preview vault stars overhead at Night so offline editor shots show the firmament through street grates
    if night and os.path.exists(FIRMAMENT_JSON):
        try:
            firm = json.load(open(FIRMAMENT_JSON, "r", encoding="utf-8"))
            r = 26000.0
            for ra, dec, mag in firm.get("stars", [])[:90]:
                if dec < 20.0 or mag > 2.6:
                    continue
                alt = math.radians(max(22.0, min(86.0, dec)))
                az = math.radians(ra)
                st_a = spawn(u.StaticMeshActor, r * math.cos(alt) * math.sin(az), r * math.cos(alt) * math.cos(az), r * math.sin(alt), "VaultPreview", tags=[u.Name("FBHour:night"), u.Name("FBNoCol")])
                sc = st_a.static_mesh_component
                sc.set_static_mesh(shape["Sphere"])
                sc.set_material(0, M["star"])
                s_sz = max(0.9, 2.6 - mag * 0.45)
                st_a.set_actor_scale3d(u.Vector(s_sz, s_sz, s_sz))
                sc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
                sc.set_cast_shadow(False)
        except Exception as ex:
            log("WARN star preview: " + str(ex))

    # Place live C++ AFBRealmSkyActor + AFBAshgateWorld 3D Seam Solver!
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
            setp(aw, "active_slice_id", u.Name("central_station_night" if night else "central_station_day"))
            setp(aw, "active_hour", u.Name("night" if night else "day"))
            log("placed live FBAshgateWorld (%s)" % ("night" if night else "day"))
    except Exception as ex:
        log("WARN FBAshgateWorld: " + str(ex))


def build_starts():
    # A tall ticket-hall screen in front of each end gallery's spawns: no spawn sees the other end at the start.
    # Players leave around it at either side (200 cm gaps by the north and south mezzanines).
    for sx in (-1, 1):
        box(sx * 1640, sx * 1690, -720, 720, MEZZ_Z, MEZZ_Z + 300, "stone", "Starts")
        box(sx * 1630, sx * 1700, -730, 730, MEZZ_Z + 300, MEZZ_Z + 322, "brass", "Starts")
        for py in (-720, 0, 720):
            stone_piece("column_stone_01", sx * 1665, py, MEZZ_Z, folder="Starts", scale=(0.95, 0.95, 1.55), solid=False)
    # Multi-stratum diagonal starts (Seats 0/1 high end galleries, Seats 2/3 diagonal platform alcoves near vents)
    # Brass-framed platform departure-board screens block cross-track Night spawn-to-spawn LOS (MAP_LOGIC_BIBLE 4.3)!
    for sx, y0, y1 in ((1, -685, -390), (-1, 390, 685)):
        box(sx * 1590, sx * 1625, y0, y1, PLAT_Z, PLAT_Z + 245, "stone", "Starts")
        box(sx * 1584, sx * 1631, y0 - 6, y1 + 6, PLAT_Z + 238, PLAT_Z + 258, "brass", "Starts", solid=False)
    spawn(u.PlayerStart, 1840, 560, MEZZ_Z + 110, "Starts", yaw=180.0)
    spawn(u.PlayerStart, -1840, -560, MEZZ_Z + 110, "Starts", yaw=0.0)
    spawn(u.PlayerStart, 1780, -540, PLAT_Z + 110, "Starts", yaw=180.0)
    spawn(u.PlayerStart, -1780, 540, PLAT_Z + 110, "Starts", yaw=0.0)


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

    build_track_and_platforms(night)
    build_mezzanine_and_bridge()
    build_vault_ceiling_and_street_grates()
    # BOTH Day (parked mid) and Night (pulled into West tunnel) brass trains live in-map (tagged FBHour:)!
    build_pneumatic_train(0, night=False, hours="dawn,day")
    build_pneumatic_train(-(TUNNEL_X - 1100), night=True, hours="dusk,night")
    build_vents_and_lights(night)
    build_sunken_vault(night)
    build_audio_reverb()
    build_sky_and_realm_actor(night)
    build_starts()
    # Set initial editor visibility for FBHour: actors so offline shots match the map's default hour cleanly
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

    if not levels.save_current_level():
        raise RuntimeError("save failed: " + path)
    log("saved %s (%d actors)" % (path, len(actors.get_all_level_actors())))


try:
    init_materials()
    want = [h.strip() for h in os.environ.get("FB_SUBWAY", "day,night").split(",") if h.strip()]
    for hour, name in (("day", "L_TownSubwayDay"), ("night", "L_TownSubwayNight")):
        if hour in want:
            build_one(hour, name)
    log("DONE")
except Exception:
    u.log_error("FB_SUBWAY " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
