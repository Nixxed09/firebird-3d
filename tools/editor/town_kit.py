# The building blocks of the golden town: materials, placing, and pieces such as houses, arcades,
# steps, wagons and the fountain. build_town.py says where they go. Centimetres everywhere.
import math
import os
import random
import unreal as u

MATS = "/Game/Firebird/Materials/Town"
KIT = "/Game/Fab/Megascans"
SAL = "/Game/Scene_Saloon/Assets/MS/3D/"
FIRE = "/Game/Vefects/Free_Fire/Shared/Particles/"
PVE = "/ProceduralVegetationEditor/SampleAssets/StarterContent/"
TAG = u.Name("TW")
E, L = u.EditorAssetLibrary, u.MaterialEditingLibrary
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
shape = {n: u.load_asset("/Engine/BasicShapes/" + n) for n in ("Cube", "Cylinder", "Sphere", "Cone")}
GOLD = (1.0, .80, .60)
M = {}                         # our materials by short name
BAY, TIER = 350, 401           # the kit's arch is 350 wide; a column and an arch stand 401 high


def log(m):
    u.log("FB_TOWN " + m)


def setp(o, k, v):
    try:
        o.set_editor_property(k, v)
    except Exception as e:
        log("WARN %s: %s" % (k, str(e)[:100]))


# ------------------------------------------------------------------ materials
def textures(piece):
    for p in E.list_assets(KIT + "/Surfaces", recursive=True):
        if piece in p:
            o = u.load_asset(p)
            if isinstance(o, u.MaterialInstanceConstant):
                return {k: L.get_material_instance_texture_parameter_value(o, k)
                        for k in ("BaseColorTexture", "NormalTexture", "MetallicRoughnessTexture")}
    raise RuntimeError("surface not found: " + piece)


def sampler(tex, normal, linear):
    vt, s = tex.get_editor_property("virtual_texture_streaming"), u.MaterialSamplerType
    if normal:
        return s.SAMPLERTYPE_VIRTUAL_NORMAL if vt else s.SAMPLERTYPE_NORMAL
    if linear or not tex.get_editor_property("srgb"):
        if tex.get_editor_property("compression_settings") == u.TextureCompressionSettings.TC_MASKS:
            return s.SAMPLERTYPE_VIRTUAL_MASKS if vt else s.SAMPLERTYPE_MASKS
        return s.SAMPLERTYPE_VIRTUAL_LINEAR_COLOR if vt else s.SAMPLERTYPE_LINEAR_COLOR
    return s.SAMPLERTYPE_VIRTUAL_COLOR if vt else s.SAMPLERTYPE_COLOR


def new_material(name):
    path = MATS + "/" + name
    if E.does_asset_exist(path):
        m = u.load_asset(path)
        L.delete_all_material_expressions(m)
        return m
    return tools.create_asset(name, MATS, u.Material, u.MaterialFactoryNew())


def finish(m):
    L.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    L.set_material_usage(m, u.MaterialUsage.MATUSAGE_NANITE)     # or grouped pieces turn grey in the game
    L.recompile_material(m)
    E.save_loaded_asset(m, only_if_is_dirty=False)
    return m


def _reuse_mat(name):
    if os.environ.get("FB_REBUILD_MATS") == "1":
        return None
    path = MATS + "/" + name
    if E.does_asset_exist(path):
        return u.load_asset(path)
    return None


def world_stone(name, piece, size, tint, rough=1.0, grime=.45, wet=0.0):
    """A scanned surface laid over any shape by its place in the world, so joints run on from piece to piece.
    `grime` darkens and browns it in broad stains; `wet` leaves that share of it in shallow, shining puddles."""
    cached = _reuse_mat(name)
    if cached is not None:
        return cached
    m, tex = new_material(name), textures(piece)
    m.set_editor_property("tangent_space_normal", False)
    fn = "/Engine/Functions/Engine_MaterialFunctions01/Texturing/"
    link = L.connect_material_expressions

    def ex(c, x, y, **kw):
        e = L.create_material_expression(m, c, x, y)
        for k, v in kw.items():
            e.set_editor_property(k, v)
        return e

    def world(t, span, y, normal=False, linear=False):
        obj = ex(u.MaterialExpressionTextureObject, -900, y, texture=t, sampler_type=sampler(t, normal, linear))
        dim = ex(u.MaterialExpressionConstant3Vector, -900, y + 130, constant=u.LinearColor(span, span, span, 0))
        call = ex(u.MaterialExpressionMaterialFunctionCall, -600, y,
                  material_function=u.load_asset(fn + ("WorldAlignedNormal" if normal else "WorldAlignedTexture")))
        pins = [str(n) for n in L.get_material_expression_input_names(call)]
        for want, src in (("TextureObject", obj), ("TextureSize", dim)):
            pin = next(n for n in pins if n.replace(" ", "").startswith(want))
            if not link(src, "", call, pin):
                raise RuntimeError("pin %s of %s" % (pin, pins))
        return call

    out = "XYZ Texture"
    near, far = world(tex["BaseColorTexture"], size, 0), world(tex["BaseColorTexture"], size * 5.3, 300)
    grey = ex(u.MaterialExpressionDesaturation, -300, 300)          # the same scan, five times larger, hides the repeat
    link(far, out, grey, "")
    vary = ex(u.MaterialExpressionMultiply, -150, 300, const_b=2.2)
    link(grey, "", vary, "A")
    mix = ex(u.MaterialExpressionLinearInterpolate, 0, 300, const_a=1.0, const_alpha=.55)
    link(vary, "", mix, "B")
    a = ex(u.MaterialExpressionMultiply, 150, 0)
    link(near, out, a, "A")
    link(mix, "", a, "B")
    col = ex(u.MaterialExpressionVectorParameter, 0, 120, parameter_name="Tint", default_value=u.LinearColor(*tint, 1))
    b = ex(u.MaterialExpressionMultiply, 300, 0)
    link(a, "", b, "A")
    link(col, "", b, "B")

    def patches(scale, lo, hi, y, squash=1.0):
        """0 to 1 in soft patches across the world, `scale` centimetres wide."""
        where = ex(u.MaterialExpressionWorldPosition, -900, y)
        flat = ex(u.MaterialExpressionMultiply, -750, y)
        link(where, "", flat, "A")
        link(ex(u.MaterialExpressionConstant3Vector, -900, y + 120, constant=u.LinearColor(1, 1, squash, 0)), "", flat, "B")
        n = ex(u.MaterialExpressionNoise, -600, y, scale=1.0 / scale, levels=3, output_min=0.0, output_max=1.0)
        link(flat, "", n, "Position")
        step = ex(u.MaterialExpressionSmoothStep, -400, y, const_min=lo, const_max=hi)
        link(n, "", step, "Value")
        return step

    stain = patches(190, .42, .78, 1200, .35)                       # long streaks, as rain leaves them
    brown = ex(u.MaterialExpressionLinearInterpolate, 150, 1200)
    link(ex(u.MaterialExpressionConstant3Vector, 0, 1200, constant=u.LinearColor(1, 1, 1, 0)), "", brown, "A")
    link(ex(u.MaterialExpressionConstant3Vector, 0, 1300, constant=u.LinearColor(1 - grime, 1 - grime * 1.15, 1 - grime * 1.4, 0)), "", brown, "B")
    link(stain, "", brown, "Alpha")
    base = ex(u.MaterialExpressionMultiply, 450, 0)
    link(b, "", base, "A")
    link(brown, "", base, "B")
    normal = world(tex["NormalTexture"], size, 600, normal=True)
    if wet:
        # Let the scan break up the waterline. The worn faces stay proud of
        # the water and the hollows between blocks hold a darker film.
        rain = patches(285, .53 - .3 * wet, .94 - .3 * wet, 1500, 0.0)
        height = ex(u.MaterialExpressionDesaturation, -300, 1660)
        link(near, out, height, "")
        depth = ex(u.MaterialExpressionSubtract, -100, 1500)
        link(rain, "", depth, "A")
        link(height, "", depth, "B")
        pool = ex(u.MaterialExpressionSmoothStep, 100, 1500, const_min=.04, const_max=.72)
        link(depth, "", pool, "Value")
        dark = ex(u.MaterialExpressionLinearInterpolate, 450, 200, const_a=1.0, const_b=.62)
        link(pool, "", dark, "Alpha")
        soaked = ex(u.MaterialExpressionMultiply, 600, 0)
        link(base, "", soaked, "A")
        link(dark, "", soaked, "B")
        base = soaked
        still = ex(u.MaterialExpressionLinearInterpolate, 450, 600)
        link(normal, out, still, "A")
        link(ex(u.MaterialExpressionConstant3Vector, 300, 700, constant=u.LinearColor(0, 0, 1, 0)), "", still, "B")
        most = ex(u.MaterialExpressionMultiply, 300, 800, const_b=.48)
        link(pool, "", most, "A")
        link(most, "", still, "Alpha")
        L.connect_material_property(still, "", u.MaterialProperty.MP_NORMAL)
    else:
        L.connect_material_property(normal, out, u.MaterialProperty.MP_NORMAL)
    L.connect_material_property(base, "", u.MaterialProperty.MP_BASE_COLOR)
    g = ex(u.MaterialExpressionComponentMask, -300, 900, r=False, g=True, b=False, a=False)
    link(world(tex["MetallicRoughnessTexture"], size, 900, linear=True), out, g, "")
    r = ex(u.MaterialExpressionMultiply, 0, 900, const_b=rough)
    link(g, "", r, "A")
    if wet:
        shine = ex(u.MaterialExpressionLinearInterpolate, 450, 900, const_b=.16)
        link(r, "", shine, "A")
        link(pool, "", shine, "Alpha")
        r = shine
    L.connect_material_property(r, "", u.MaterialProperty.MP_ROUGHNESS)
    return finish(m)


def aged_metal(name, metal, oxide, span, rough, weathering):
    """Layer rain streaks over the metal. Roofs have much more oxide than polished fittings."""
    cached = _reuse_mat(name)
    if cached is not None:
        return cached
    m = new_material(name)

    def ex(c, x, y, **props):
        e = L.create_material_expression(m, c, x, y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    link = L.connect_material_expressions
    pos = ex(u.MaterialExpressionWorldPosition, -1150, 0)
    streaks = ex(u.MaterialExpressionMultiply, -940, 0)
    link(pos, "", streaks, "A")
    link(ex(u.MaterialExpressionConstant3Vector, -1150, 160, constant=u.LinearColor(1, 1, .4, 0)), "", streaks, "B")
    low, high = weathering
    patina = ex(u.MaterialExpressionNoise, -720, 0, scale=1.0 / span, levels=3, output_min=low, output_max=high)
    link(streaks, "", patina, "Position")
    tint = ex(u.MaterialExpressionVectorParameter, -550, -200, parameter_name="Tint", default_value=u.LinearColor(*metal, 1))
    stain = ex(u.MaterialExpressionConstant3Vector, -550, -80, constant=u.LinearColor(*oxide, 1))
    paint = ex(u.MaterialExpressionLinearInterpolate, -280, -120)
    link(tint, "", paint, "A")
    link(stain, "", paint, "B")
    link(patina, "", paint, "Alpha")
    L.connect_material_property(paint, "", u.MaterialProperty.MP_BASE_COLOR)
    for y, prop, clean, aged in ((120, u.MaterialProperty.MP_ROUGHNESS, rough, .76),
                                  (310, u.MaterialProperty.MP_METALLIC, .94, .12)):
        blend = ex(u.MaterialExpressionLinearInterpolate, -280, y, const_a=clean, const_b=aged)
        link(patina, "", blend, "Alpha")
        L.connect_material_property(blend, "", prop)
    return finish(m)


def plain(name, colour, rough, glow=0.0, two_sided=False, metal=0.0):
    cached = _reuse_mat(name)
    if cached is not None:
        return cached
    m = new_material(name)
    k = glow or 1.0
    c = L.create_material_expression(m, u.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property("constant", u.LinearColor(colour[0] * k, colour[1] * k, colour[2] * k, 1))
    if glow:
        m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
        L.connect_material_property(c, "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        L.connect_material_property(c, "", u.MaterialProperty.MP_BASE_COLOR)
        e = L.create_material_expression(m, u.MaterialExpressionConstant, -300, 150)
        e.set_editor_property("r", rough)
        L.connect_material_property(e, "", u.MaterialProperty.MP_ROUGHNESS)
        if metal > 0.0:
            mt = L.create_material_expression(m, u.MaterialExpressionConstant, -300, 260)
            mt.set_editor_property("r", metal)
            L.connect_material_property(mt, "", u.MaterialProperty.MP_METALLIC)
    m.set_editor_property("two_sided", two_sided)
    return finish(m)


def burning(name):
    """What you see through the window of a burning room: patches of deep orange, never one flat colour."""
    cached = _reuse_mat(name)
    if cached is not None:
        return cached
    m = new_material(name)
    m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)

    def ex(c, x, y, **kw):
        e = L.create_material_expression(m, c, x, y)
        for k, v in kw.items():
            e.set_editor_property(k, v)
        return e

    link = L.connect_material_expressions
    where, time = ex(u.MaterialExpressionWorldPosition, -1100, 0), ex(u.MaterialExpressionTime, -1100, 200)
    rise = ex(u.MaterialExpressionConstant3Vector, -1100, 300, constant=u.LinearColor(0, 0, -160, 0))
    move = ex(u.MaterialExpressionMultiply, -900, 200)
    link(time, "", move, "A")
    link(rise, "", move, "B")
    at = ex(u.MaterialExpressionAdd, -750, 0)
    link(where, "", at, "A")
    link(move, "", at, "B")
    noise = ex(u.MaterialExpressionNoise, -550, 0, scale=.011, levels=4, output_min=0.0, output_max=1.0)
    link(at, "", noise, "Position")
    sharp = ex(u.MaterialExpressionPower, -350, 0, const_exponent=1.7)
    link(noise, "", sharp, "Base")
    mix = ex(u.MaterialExpressionLinearInterpolate, -150, 0)
    link(ex(u.MaterialExpressionConstant3Vector, -350, 200, constant=u.LinearColor(.22, .022, .002, 0)), "", mix, "A")
    link(ex(u.MaterialExpressionConstant3Vector, -350, 350, constant=u.LinearColor(3.4, .62, .05, 0)), "", mix, "B")
    link(sharp, "", mix, "Alpha")
    L.connect_material_property(mix, "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    return finish(m)


def falling(name, light):
    """Thin streaks of falling water, for the sheets that hang between the fountain's bowls."""
    cached = _reuse_mat(name)
    if cached is not None:
        return cached
    m = new_material(name)
    m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", u.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)

    def ex(c, x, y, **kw):
        e = L.create_material_expression(m, c, x, y)
        for k, v in kw.items():
            e.set_editor_property(k, v)
        return e

    link = L.connect_material_expressions
    flat = ex(u.MaterialExpressionMultiply, -800, 0)
    link(ex(u.MaterialExpressionWorldPosition, -1000, 0), "", flat, "A")
    link(ex(u.MaterialExpressionConstant3Vector, -1000, 100, constant=u.LinearColor(1, 1, .022, 0)), "", flat, "B")
    move = ex(u.MaterialExpressionMultiply, -800, 250)
    link(ex(u.MaterialExpressionTime, -1000, 250), "", move, "A")
    link(ex(u.MaterialExpressionConstant3Vector, -1000, 350, constant=u.LinearColor(0, 0, 9, 0)), "", move, "B")
    at = ex(u.MaterialExpressionAdd, -650, 0)
    link(flat, "", at, "A")
    link(move, "", at, "B")
    n = ex(u.MaterialExpressionNoise, -500, 0, scale=.075, levels=2, output_min=0.0, output_max=1.0)
    if not link(at, "", n, ""):
        raise RuntimeError("the falling water lost its noise")
    streak = ex(u.MaterialExpressionSmoothStep, -300, 0, const_min=.54, const_max=.86)
    link(n, "", streak, "Value")
    thin = ex(u.MaterialExpressionMultiply, -150, 0, const_b=.37)
    link(streak, "", thin, "A")
    L.connect_material_property(thin, "", u.MaterialProperty.MP_OPACITY)
    L.connect_material_property(ex(u.MaterialExpressionConstant3Vector, -150, 200, constant=u.LinearColor(*[c * light for c in (.82, .95, 1.0)], 0)), "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    return finish(m)


def glass(name, colour, opacity=0.34, rough=0.06, spec=0.95):
    """Real translucent 1890s conservatory & leaded window glass with glossy reflections (zero neon)."""
    cached = _reuse_mat(name)
    if cached is not None:
        return cached
    m = new_material(name)
    m.set_editor_property("blend_mode", u.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("translucency_lighting_mode", u.TranslucencyLightingMode.TLM_SURFACE)
    m.set_editor_property("two_sided", True)
    c = L.create_material_expression(m, u.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property("constant", u.LinearColor(*colour, 1))
    L.connect_material_property(c, "", u.MaterialProperty.MP_BASE_COLOR)
    op = L.create_material_expression(m, u.MaterialExpressionConstant, -300, 140)
    op.set_editor_property("r", opacity)
    L.connect_material_property(op, "", u.MaterialProperty.MP_OPACITY)
    rg = L.create_material_expression(m, u.MaterialExpressionConstant, -300, 240)
    rg.set_editor_property("r", rough)
    L.connect_material_property(rg, "", u.MaterialProperty.MP_ROUGHNESS)
    sp = L.create_material_expression(m, u.MaterialExpressionConstant, -300, 340)
    sp.set_editor_property("r", spec)
    L.connect_material_property(sp, "", u.MaterialProperty.MP_SPECULAR)
    return finish(m)


def make_square_materials():
    M["fall_day"], M["fall_fire"] = falling("M_TW_Fall", .68), falling("M_TW_FallNight", .13)
    M["floor"] = world_stone("M_TW_Floor", "floor_stone_03", 166, (1.94, 1.55, 1.28), .79, grime=.22, wet=.42)
    M["street"] = world_stone("M_TW_Street", "floor_stone_03", 124, (1.75, 1.45, 1.19), .86, grime=.28, wet=.45)
    M["copper"] = aged_metal("M_TW_Copper", (.135, .074, .039), (.012, .049, .046), 108, .48, (.60, .98))
    M["brass"] = aged_metal("M_TW_Brass", (.57, .335, .115), (.17, .099, .04), 16, .34, (.08, .29))
    M["copper_coil"] = aged_metal("M_TW_CopperCoil", (.48, .206, .09), (.115, .057, .027), 14, .37, (.10, .32))
    M["iron"] = aged_metal("M_TW_Iron", (.105, .114, .133), (.066, .04, .027), 12, .46, (.06, .30))


def make_materials():
    make_square_materials()
    M["wall"] = world_stone("M_TW_Wall", "wall_stone_rough_02", 330, (1.95, 1.5, 1.05))
    M["smooth"] = world_stone("M_TW_Smooth", "texture_stone_smooth_01", 300, (2.7, 2.05, 1.5))
    M["cut"] = world_stone("M_TW_Cut", "wall_stone_rough_04", 420, (2.15, 1.6, 1.12), grime=.35)      # big cut blocks, for the palace
    M["brick"] = world_stone("M_TW_Brick", "wall_stone_rough_05", 300, (1.7, 1.25, .85))
    M["red"] = world_stone("M_TW_RedCloth", "texture_stone_smooth_01", 70, (1.5, .16, .10), grime=.3)
    M["blue"] = world_stone("M_TW_BlueCloth", "texture_stone_smooth_01", 70, (.28, .55, .75), grime=.3)
    M["inside"] = plain("M_TW_DomeInside", (.34, .22, .12), .85, two_sided=True)
    M["step"] = world_stone("M_TW_Step", "texture_stone_smooth_01", 160, (3.9, 3.1, 2.35))
    M["roof"] = world_stone("M_TW_Roof", "roof_tile_rough_01", 320, (2.3, 1.05, .66))
    M["hill"] = world_stone("M_TW_Hill", "wall_stone_rough_03", 2600, (.42, .56, .25))
    M["canvas"] = world_stone("M_TW_Canvas", "texture_stone_smooth_01", 90, (2.6, 2.2, 1.6))
    M["dark"] = plain("M_TW_Dark", (.012, .009, .007), .95)
    M["glow"] = burning("M_TW_Burning")
    M["water"] = plain("M_TW_Water", (.010, .020, .018), .04)
    M["leaf"] = plain("M_TW_Leaf", (.05, .13, .025), .75, two_sided=True)
    M["flower"] = plain("M_TW_Flower", (.62, .02, .13), .75, two_sided=True)
    M["cypress"] = plain("M_TW_Cypress", (.018, .055, .016), .8, two_sided=True)
    # Real translucent architectural glass (conservatory dome, dynamo cylinder, leaded shop/cathedral panes)
    M["glass_dome"] = glass("M_TW_GlassDome", (.48, .66, .72), opacity=.36, rough=.06)
    M["glass_lens"] = glass("M_TW_GlassLens", (.68, .78, .76), opacity=.30, rough=.04)
    M["glass_pane"] = glass("M_TW_GlassPane", (.78, .68, .54), opacity=.26, rough=.05)
    M["vault_glass"] = M["glass_dome"]


_kit, _gilded, _plants = {}, {}, {}


def kit(piece, nth=0):
    """A mesh of the stone kit by part of its folder name, walkable and shootable as it looks."""
    if not _kit:
        for p in E.list_assets(KIT + "/3D", recursive=True):
            if "StaticMeshes" in p:
                _kit.setdefault(p.split("/")[5], []).append(p)
    mesh = u.load_asset([p for k in sorted(_kit) if piece in k for p in sorted(_kit[k])][nth])
    body, flag = mesh.get_editor_property("body_setup"), u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    if body and body.get_editor_property("collision_trace_flag") != flag:
        body.set_editor_property("collision_trace_flag", flag)
        E.save_loaded_asset(mesh, only_if_is_dirty=False)
    return mesh


def gilded(mesh):
    """The piece's own scanned material, warmed to the town's gold."""
    src = mesh.get_material(0)
    name = "MI_TW_" + src.get_name().replace("MI_", "")
    if name not in _gilded:
        path = MATS + "/" + name
        if E.does_asset_exist(path) and os.environ.get("FB_REBUILD_MATS") != "1":
            _gilded[name] = u.load_asset(path)
            return _gilded[name]
        mi = u.load_asset(path) if E.does_asset_exist(path) else tools.create_asset(
            name, MATS, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        L.set_material_instance_parent(mi, src)
        L.set_material_instance_vector_parameter_value(mi, "BaseColor Tint", u.LinearColor(*GOLD, 1))
        L.set_material_instance_scalar_parameter_value(mi, "Brightness", 2.0)
        L.set_material_instance_scalar_parameter_value(mi, "Saturation", .85)
        L.update_material_instance(mi)
        E.save_loaded_asset(mi, only_if_is_dirty=False)
        _gilded[name] = mi
    return _gilded[name]


def make_plants():
    """Leaf pieces that ship with Unreal, copied into the game with plain leaf materials of our own."""
    for tree, names in (("ConiferTree_01", ["Conifer_Twig_01"]), ("DeciduousTree_01", ["Leaf_Twig_01", "Leaf_Twig_03", "Leaf_Twig_04"])):
        for n in names:
            dst = "/Game/EnginePlants/" + n
            if not E.does_asset_exist(dst):
                src = u.load_asset(PVE + tree + "/Instances/" + n)
                if not src:
                    log("WARN no plants: run through tools/ue-town.ps1, which turns on Unreal's plant samples")
                    return
                tools.duplicate_asset(n, "/Game/EnginePlants", src)
                mesh = u.load_asset(dst)
                for i in range(len(mesh.static_materials)):
                    mesh.set_material(i, M["leaf"])
                E.save_loaded_asset(mesh, only_if_is_dirty=False)
            _plants[n] = u.load_asset(dst)


# ------------------------------------------------------------------ placing
def done(a, folder, scale=None):
    if scale:
        a.set_actor_scale3d(u.Vector(*scale))
    a.set_folder_path("Town/" + folder)
    a.set_editor_property("tags", [TAG])
    return a


def spawn(cls, x, y, z, folder, yaw=0, pitch=0):
    return done(actors.spawn_actor_from_class(cls, u.Vector(x, y, z), u.Rotator(yaw=yaw, pitch=pitch, roll=0)), folder)


def put(mesh, x, y, z, yaw=0, folder="Stone", scale=None, pitch=0, roll=0, mat=None, solid=True):
    a = actors.spawn_actor_from_object(mesh, u.Vector(x, y, z), u.Rotator(roll=roll, pitch=pitch, yaw=yaw))
    c = a.static_mesh_component
    if mat:
        c.set_material(0, mat)
    c.set_collision_profile_name("BlockAll" if solid else "NoCollision")
    return done(a, folder, scale)


def stone(piece, x, y, z, yaw=0, folder="Stone", scale=None, nth=0, **kw):
    m = kit(piece, nth)
    return put(m, x, y, z, yaw, folder, scale, mat=gilded(m), **kw)


def box(x0, x1, y0, y1, z0, z1, mat="wall", folder="Walls", **kw):
    return put(shape["Cube"], (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, 0, folder,
               (abs(x1 - x0) / 100, abs(y1 - y0) / 100, abs(z1 - z0) / 100), mat=M[mat], **kw)


def disc(x, y, z, radius, height, mat, folder="Stone", **kw):
    return put(shape["Cylinder"], x, y, z + height / 2, 0, folder, (radius / 50, radius / 50, height / 100), mat=M[mat], **kw)


def prop(name, x, y, z=0, yaw=0, scale=None, folder="Props", **kw):
    path = SAL + name + "/SM_" + name
    if E.does_asset_exist(path):
        return put(u.load_asset(path), x, y, z, yaw, folder, scale, **kw)
    log("WARN missing " + name)


def resting_prop(name, x, y, surface, span, yaw, roll=0):
    """Set a scanned detail down by its rotated bounds. Return its top for stacking."""
    mesh = u.load_asset(SAL + name + "/SM_" + name)
    if not mesh:
        raise RuntimeError("Missing market prop " + name)
    half = mesh.get_bounds().box_extent
    scale = span / (2 * max(half.x, half.y, half.z))
    # The book scan stands on end with its thickness on X.
    pitch = 90 if name == "Res_Book_Hardback_Paper_Brown_01" else 0
    a = put(mesh, x, y, surface, yaw, "Workshop", (scale,) * 3, pitch=pitch, roll=roll, solid=False)
    centre, extent = a.get_actor_bounds(False)
    a.set_actor_location(a.get_actor_location() + u.Vector(x - centre.x, y - centre.y,
                         surface + extent.z - centre.z), False, False)
    return surface + 2 * extent.z


def wheelwright(f):
    """A job left on the bench. Reuse the shop counter and the stall's solid cover."""
    def lay(name, a, o, base, size, turn=0, roll=0):
        return resting_prop(name, *f.at(a, o), base, size, f.yaw + turn, roll)

    # Packing ledger, ink flask and a pair of fittings awaiting collection.
    book = "Res_Book_Hardback_Paper_Brown_01"
    shoe = "His_Wil_Equipment_Horseshoe_Metal_Rusted_01"
    h = lay(book, 215, -407, 107, 36, 6)
    lay(book, 217, -408, h, 28, -12)
    lay("Res_Sto_Flask_Ceramic_Worn_01", 254, -446, 107, 24, 14)
    lay(shoe, 332, -409, 107, 27, -17)
    lay(shoe, 362, -432, 107, 24, 29)
    lay("Res_Fur_Stool_Wood_Armless_01", 252, -548, 0, 62, 12)
    lay("Res_Rur_Storage_Bucket_Metal_Worn_03", 88, -515, 0, 43, 31, 90)
    # A matching wheel inside and outside ties the shop to the stranded wagon.
    wheel = "His_Wil_Cart_Wheel_Wood_Old_01"
    lay(wheel, 137, -251, 0, 132, 86, 81)
    lay(wheel, 122, 154, 0, 126, -7, 78)
    lamp(*f.at(246, -375), 235, (1., .58, .26), 30, 510, shadows=True)


def solid(x, y, z, sx, sy, sz, yaw=0):
    """An unseen block that stops people and shots, for things made of many small pieces."""
    a = put(shape["Cube"], x, y, z + sz / 2, yaw, "Solid", (sx / 100, sy / 100, sz / 100), mat=M["dark"])
    a.static_mesh_component.set_visibility(False)
    a.static_mesh_component.set_cast_shadow(False)


_batches = {}


def many(mesh, x, y, z, yaw=0, pitch=0, roll=0, scale=(1, 1, 1), mat=None):
    """Small repeated pieces (planks, leaves, ribs): drawn together, with no collision of their own."""
    _batches.setdefault((mesh, mat), []).append(
        u.Transform(u.Vector(x, y, z), u.Rotator(roll=roll, pitch=pitch, yaw=yaw), u.Vector(*scale)))


def flush():
    subs, lib = u.get_engine_subsystem(u.SubobjectDataSubsystem), u.SubobjectDataBlueprintFunctionLibrary
    for (mesh, mat), spots in _batches.items():
        a = spawn(u.Actor, 0, 0, 0, "Many")
        a.set_actor_label("Many_" + mesh.get_name())
        top = subs.k2_gather_subobject_data_for_instance(a)[0]
        handle, _ = subs.add_new_subobject(u.AddNewSubobjectParams(parent_handle=top, new_class=u.InstancedStaticMeshComponent))
        c = lib.get_object(subs.k2_find_subobject_data_from_handle(handle))
        c.set_static_mesh(mesh)
        for i in range(mesh.get_num_sections(0) if mat else 0):
            c.set_material(i, mat)
        c.set_collision_profile_name("NoCollision")
        c.add_instances(spots, False, True)
    _batches.clear()


def lamp(x, y, z, colour, strength, radius, shadows=False):
    a = spawn(u.PointLight, x, y, z, "Lights")
    c = a.light_component
    c.set_mobility(u.ComponentMobility.MOVABLE)
    setp(c, "intensity_units", u.LightUnits.CANDELAS)
    c.set_intensity(strength)
    c.set_light_color(u.LinearColor(*colour))
    c.set_attenuation_radius(radius)
    c.set_cast_shadows(shadows)
    return a


def relit(leg, x, y, z, post=True, strength=34, radius=1100):
    """A street lantern that is dark until you win this leg of the mission (FBHall.cpp, ShowStep)."""
    if post:
        stone("column_stone_01", x, y, z, 0, "Lanterns", (.8, .8, 1.25))
        z += 235
    m = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Lantern")
    out = put(m, x, y, z, 0, "Lanterns", (1.6, 1.6, 1.6), solid=False)
    for i, slot in enumerate(m.static_materials):               # the cold lantern has dark glass; the lit one sits over it
        if "Amber" in str(slot.material_slot_name) or "Glow" in str(slot.material_slot_name):
            out.static_mesh_component.set_material(i, M["dark"])
    lit = put(m, x, y, z - 1, 0, "Lanterns", (1.62, 1.62, 1.62), solid=False)
    for a in (lit, lamp(x, y, z + 70, (1.0, .70, .36), strength, radius)):
        a.set_editor_property("tags", [TAG, "Relit%d" % leg])


def barricade(x, y0, y1, z=0):
    """Carts of crates and barrels shut a street, with an unseen wall over them."""
    n = max(1, round((y1 - y0) / 170))
    w = (y1 - y0) / n
    for i in range(n):
        y = y0 + (i + .5) * w
        crate(x + random.uniform(-14, 14), y, z, 125, 90 + random.uniform(-5, 5), w / 135)
        if i % 3 != 1:
            crate(x + random.uniform(-12, 12), y + random.uniform(-20, 20), z + 125, 108, 90 + random.uniform(-9, 9), 1.2)
    solid(x, (y0 + y1) / 2, z, 110, y1 - y0 + 60, 2500)


def fire(name, x, y, z, scale=1.0, light=0, radius=1500):
    a = actors.spawn_actor_from_object(u.load_asset(FIRE + "NS_Fire_" + name), u.Vector(x, y, z), u.Rotator())
    done(a, "Fire", (scale, scale, scale))
    if light:
        lamp(x, y, z + 60 * scale, (1.0, .42, .12), light, radius)


# ------------------------------------------------------------------ walls and houses
class Face:
    """Builds along a wall: `a` runs along it and `o` sticks out of it. Yaw 0 runs +X and faces -Y."""
    def __init__(self, x, y, yaw):
        self.x, self.y, self.yaw = x, y, yaw
        self.c, self.s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def at(self, a, o=0):
        return self.x + a * self.c + o * self.s, self.y + a * self.s - o * self.c

    def stone(self, piece, a, o, z, turn=0, **kw):
        x, y = self.at(a, o)
        return stone(piece, x, y, z, self.yaw + turn, **kw)

    def box(self, a0, a1, o0, o1, z0, z1, mat="wall", **kw):
        x, y = self.at((a0 + a1) / 2, (o0 + o1) / 2)
        return put(shape["Cube"], x, y, (z0 + z1) / 2, self.yaw, "Walls",
                   (abs(a1 - a0) / 100, abs(o1 - o0) / 100, abs(z1 - z0) / 100), mat=M[mat], **kw)


def window_bay(f, a, z, burning=False, tall=TIER, see=False):
    """One bay of upper wall with a real stone window in it."""
    f.stone("window_stone_modular_05", a + 75, 0, z + 95, folder="Windows")
    f.box(a, a + 75, -30, 30, z, z + tall)
    f.box(a + 275, a + BAY, -30, 30, z, z + tall)
    f.box(a + 75, a + 275, -30, 30, z, z + 95)
    f.box(a + 75, a + 275, -30, 30, z + 295, z + tall)
    if not see:
        f.box(a + 60, a + 290, -60, -48, z + 80, z + 310, "glow" if burning else "dark", solid=False)
    if burning:
        x, y = f.at(a + 175, 25)
        fire("Medium" if random.random() < .5 else "Big_Simple", x, y, z + 110, 1.5)


def course(f, a0, a1, z, out=20):
    """A run of carved stone along a wall."""
    n = max(1, round((a1 - a0) / 300))
    k = (a1 - a0) / (n * 300)
    for i in range(n):
        f.stone("trim_stone_rough_01", a0 + i * 300 * k, out, z, scale=(k, 1.2, 1.0), folder="Trim")


def roof(f, a0, a1, front, back, z, rise=170):
    """Two tiled slopes."""
    mid, run = (front + back) / 2, (front - back) / 2
    ang = math.degrees(math.atan2(rise, run))
    for side in (1, -1):
        x, y = f.at((a0 + a1) / 2, mid + side * run / 2)
        put(shape["Cube"], x, y, z + rise / 2, f.yaw, "Roofs", ((a1 - a0) / 100, math.hypot(run, rise) / 100 + .1, .18),
            roll=-side * ang, mat=M["roof"])


def house(x, y, yaw, bays, floors, deep=700, burning=0.0, door=True):
    """A town house: a door, windows, carved courses between floors and a tiled roof."""
    f, w = Face(x, y, yaw), bays * BAY
    f.box(0, w, -deep, -62, 0, TIER * floors)
    for b in range(bays):
        if door and b == bays // 2:
            f.stone("door_stone_modular_01", b * BAY + 175, 0, 0, folder="Windows")
            f.box(b * BAY, b * BAY + 55, -62, 30, 0, TIER)
            f.box(b * BAY + 295, b * BAY + BAY, -62, 30, 0, TIER)
            f.box(b * BAY + 55, b * BAY + 295, -62, 25, 285, TIER)
        else:
            window_bay(f, b * BAY, 0, random.random() < burning)
        for k in range(1, floors):
            window_bay(f, b * BAY, k * TIER, random.random() < burning)
    for k in range(1, floors + 1):
        course(f, 0, w, k * TIER - 12, out=34 if k < floors else 46)
    for a in (0, w):
        for k in range(floors):
            f.stone("pillar_stone_fence_01", a, 26, k * TIER, scale=(1.1, 1.1, 1.77), folder="Trim")
    roof(f, -30, w + 30, 70, -deep - 30, TIER * floors + 10)


def rail(f, a0, a1, o, z):
    """A stone balustrade."""
    m = u.load_asset("/Game/Gothic_props_1/Static_meshes/SM_Handrails1")
    n = max(1, round((a1 - a0) / 182))
    k = (a1 - a0) / n / 182
    for i in range(n):
        x, y = f.at(a0 + (i + .5) * 182 * k, o)
        put(m, x, y, z, f.yaw, "Rails", (k, 1.3, .85), mat=M["step"])


def shop(x, y, yaw, floors=2, deep=850, awning="red", *, gallery=False):
    """A three-bay house you can walk through: an arch in front, a doorway behind, shelves and a lamp inside."""
    if gallery and floors != 2:
        raise ValueError("The upper passage is sized for a two-storey shop")
    f, w = Face(x, y, yaw), 3 * BAY
    window_bay(f, 0, 0, see=True)
    window_bay(f, 2 * BAY, 0, see=True)
    for a in (BAY, 2 * BAY):
        f.stone("column_stone_02", a, 0, 0, folder="Shops")
    f.stone("arch_stone_modular_03", BAY, 0, 200, folder="Shops")
    f.box(0, 40, -deep, -30, 0, TIER, "brick")
    f.box(w - 40, w, -deep, -30, 0, TIER, "brick")
    f.box(0, w * .55, -deep, -deep + 40, 0, TIER, "brick")      # the back wall, with a doorway
    f.box(w * .55 + 230, w, -deep, -deep + 40, 0, TIER, "brick")
    f.box(w * .55, w * .55 + 230, -deep, -deep + 40, 270, TIER, "brick")
    f.box(0, w, -deep, -30, TIER - 20, TIER, "canvas")
    if gallery:
        # Carry the middle bay through to the rear stair. Leave a real opening
        # between the upper windows, including the trim at the threshold.
        for a in (0, 2 * BAY):
            f.box(a, a + BAY, -deep, -62, TIER, 2 * TIER)
            course(f, a, a + BAY, TIER - 12, out=34)
        f.box(BAY, 2 * BAY, -deep, -30, 2 * TIER - 24, 2 * TIER, "smooth")
        lamp(*f.at(w / 2, -deep / 2), 2 * TIER - 80, (1., .67, .36), 65, 860)
    else:
        f.box(0, w, -deep, -62, TIER, TIER * floors)
    for k in range(1, floors):
        for b in range(3):
            if not (gallery and k == 1 and b == 1):
                window_bay(f, b * BAY, k * TIER)
    for k in range(1, floors + 1):
        if not (gallery and k == 1):
            course(f, 0, w, k * TIER - 12, out=34 if k < floors else 46)
    roof(f, -30, w + 30, 70, -deep - 30, TIER * floors + 10)
    crate(*f.at(w * .28, -deep * .5), 0, 105, yaw, 2.2)         # the counter
    for a, o in ((90, -250), (90, -420), (w - 100, -300)):
        crate(*f.at(a, o), 0, 80, yaw + 90)
    barrels(*f.at(w - 160, -deep + 180), 2, int(abs(x) + abs(y)))
    lamp(*f.at(w / 2, -deep / 2), 300, (1.0, .66, .36), 95, 1300)
    stall(*f.at(w * .14, 150), yaw, awning, table=False)
    if gallery:
        wheelwright(f)


def stall(x, y, yaw, cloth="red", table=True):
    """A market stall: posts, a striped cloth and a table to crouch behind."""
    f, p = Face(x, y, yaw), plank()
    for a in (-135, 135):
        for o, h in ((-75, 255), (75, 215)):
            many(p, *f.at(a, o), h / 2, yaw, pitch=90, scale=(h / 300, .35, 2.2))
    for i in range(6):
        put(shape["Cube"], *f.at(-137 + i * 55, 5), 238, yaw, "Stalls", (.55, 2.1, .03), roll=-15, mat=M[cloth if i % 2 else "canvas"], solid=False)
    if table:
        crate(*f.at(0, 10), 0, 92, yaw, 2.5)


def arcade(f, bays):
    for b in range(bays + 1):
        f.stone("column_stone_02", b * BAY, 0, 0, folder="Arcade")
    for b in range(bays):
        f.stone("arch_stone_modular_03", b * BAY, 0, 200, folder="Arcade")


def steps(x, y, yaw, width, rise, run, base=0):
    """Worn stone steps over a hidden ramp, climbing along `yaw` from x, y."""
    m = kit("stairs_stone_step_01")
    n, across, r = round(rise / 18), max(1, round(width / 122)), math.radians(yaw)
    c, s = math.cos(r), math.sin(r)
    for i in range(n):
        d = (i + .5) * run / n
        for k in range(across):
            q = (k - (across - 1) / 2) * width / across
            many(m, x + d * c - q * s, y + d * s + q * c, base + i * rise / n - 2, yaw + 90,
                 scale=(width / across / 122, max(1.0, run / n / 38), 1.05), mat=M["step"])
    ang = math.atan2(rise, run)
    d, z = run / 2 + 15 * math.sin(ang), rise / 2 - 15 * math.cos(ang) - 10      # its top face lies on the step fronts
    put(shape["Cube"], x + d * c, y + d * s, base + z, yaw, "Steps", (math.hypot(run, rise) / 100, width / 100, .3),
        pitch=math.degrees(ang), mat=M["dark"])


# ------------------------------------------------------------------ cover and clutter
def plank():
    n = "Ind_Con_Supplies_Plank_wood_Long_01"
    return u.load_asset(SAL + n + "/SM_" + n)


def crate(x, y, z=0, size=110, yaw=0, long=1.0):
    p, f = plank(), Face(x, y, yaw)
    hx, hy, w = size * long / 2, size / 2, size / 5
    for i in range(5):
        h = z + (i + .5) * w
        for side in (1, -1):
            many(p, *f.at(0, side * hy), h, yaw, roll=90, scale=(2 * hx / 300, w / 22.5, 1))
            many(p, *f.at(side * hx, 0), h, yaw + 90, roll=90, scale=(size / 300, w / 22.5, 1))
        many(p, *f.at(0, (i + .5) * w - hy), z + size, yaw, scale=(2 * hx / 300, w / 22.5, 1))
    for sa in (1, -1):
        for so in (1, -1):
            many(p, *f.at(sa * (hx - 4), so * (hy + 3)), z + size / 2, yaw, pitch=90, roll=90, scale=(size / 300, .6, 1.2))
    solid(x, y, z, 2 * hx + 4, size + 4, size + 2, yaw)


def wagon(x, y, yaw, covered=True):
    """A wagon from real cart wheels, beams and planks: tall enough to hide behind standing."""
    f, p = Face(x, y, yaw), plank()
    for i in range(7):
        many(p, *f.at(0, -75 + i * 25), 88, yaw, scale=(1.25, 1.15, 1.6))
    for h in (102, 127, 152):
        for side in (1, -1):
            many(p, *f.at(0, side * 90), h, yaw, roll=90, scale=(1.25, 1.1, 1))
            many(p, *f.at(side * 187, 0), h, yaw + 90, roll=90, scale=(.6, 1.1, 1))
    for a in (-125, 125):
        prop("Ind_Sup_Beam_Wood_Old_04", *f.at(a, 0), 72, yaw + 90, (.62, .4, .5), solid=False)
        for side in (1, -1):
            prop("His_Wil_Cart_Wheel_Wood_Old_01", *f.at(a, side * 104), 72, yaw, roll=90 * side, solid=False)
        solid(*f.at(a, 0), 0, 120, 240, 130, yaw)
    if covered:
        put(shape["Cylinder"], *f.at(0, 0), 168, yaw, "Props", (1.5, 1.86, 3.7), pitch=90, mat=M["canvas"], solid=False)
    else:
        for a, o in ((-120, 20), (-50, -30), (40, 25), (120, -15)):
            prop("His_Med_Storage_Barrel_Wood_Worn_02", *f.at(a, o), 92, a, solid=False)
    solid(x, y, 60, 378, 186, 180 if covered else 120, yaw)


def barrels(x, y, n=3, seed=0):
    r = random.Random(seed)
    for i, (dx, dy) in enumerate(((0, 0), (92, 14), (34, 84), (-62, 74))[:n]):
        prop("His_Med_Storage_Barrel_Wood_Worn_0%d" % (2 if i % 2 == 0 else 1), x + dx, y + dy, 0, r.randint(0, 359), (1.25,) * 3)


def street_lamp(x, y, z=0, lit=True, strength=44, radius=1150, post=True):
    """A period 1890s stone-and-iron street lantern with warm flame light (zero neon)."""
    if post:
        stone("column_stone_01", x, y, z, 0, "Lanterns", (.68, .68, 1.32))
        z += 248
    m = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Lantern")
    a = put(m, x, y, z, 0, "Lanterns", (1.45, 1.45, 1.45), solid=False)
    if not lit:
        for i, slot in enumerate(m.static_materials):
            if "Amber" in str(slot.material_slot_name) or "Glow" in str(slot.material_slot_name):
                a.static_mesh_component.set_material(i, M["dark"])
    else:
        lamp(x, y, z + 60, (1.0, .68, .32), strength, radius)


def bell_wagon(x, y, yaw):
    """A Rebuilder cart hauling a giant bronze Tartarian bell (morning-after.jpg & Odo's bells)."""
    f, p = Face(x, y, yaw), plank()
    for i in range(8):
        many(p, *f.at(0, -88 + i * 25), 88, yaw, scale=(1.32, 1.15, 1.6))
    for h in (102, 127):
        for side in (1, -1):
            many(p, *f.at(0, side * 98), h, yaw, roll=90, scale=(1.32, 1.1, 1))
            many(p, *f.at(side * 198, 0), h, yaw + 90, roll=90, scale=(.66, 1.1, 1))
    for a in (-130, 130):
        prop("Ind_Sup_Beam_Wood_Old_04", *f.at(a, 0), 72, yaw + 90, (.68, .4, .5), solid=False)
        for side in (1, -1):
            prop("His_Wil_Cart_Wheel_Wood_Old_01", *f.at(a, side * 112), 72, yaw, roll=90 * side, solid=False)
        solid(*f.at(a, 0), 0, 120, 250, 130, yaw)
    bell = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Bell")
    put(bell, *f.at(0, 0), 104, yaw + 15, "Props", (2.6, 2.6, 2.6), mat=M["brass"], solid=False)
    solid(x, y, 60, 400, 210, 220, yaw)


def pump_wagon(x, y, yaw):
    """An 1890s crimson-and-brass fire-brigade steam pumper wagon (night-fire.jpg)."""
    f, p = Face(x, y, yaw), plank()
    for i in range(7):
        many(p, *f.at(0, -75 + i * 25), 82, yaw, scale=(1.25, 1.1, 1.6))
    box_w = 340
    # Crimson carriage body
    put(shape["Cube"], *f.at(0, 0), 112, yaw, "Props", (box_w / 100, 1.65, .56), mat=M["red"], solid=False)
    for a in (-125, 125):
        prop("Ind_Sup_Beam_Wood_Old_04", *f.at(a, 0), 68, yaw + 90, (.62, .4, .5), solid=False)
        for side in (1, -1):
            prop("His_Wil_Cart_Wheel_Wood_Old_01", *f.at(a, side * 102), 68, yaw, roll=90 * side, solid=False)
        solid(*f.at(a, 0), 0, 120, 240, 125, yaw)
    # Upright polished brass steam boiler + copper dome + flue stack
    bx, by = f.at(75, 0)
    disc(bx, by, 136, 62, 135, "brass", "Props", solid=False)
    put(shape["Sphere"], bx, by, 272, yaw, "Props", (1.22, 1.22, .95), mat=M["copper_coil"], solid=False)
    disc(bx, by, 305, 18, 70, "iron", "Props", solid=False)
    # Brass pump lever beam & front hose reel
    hx, hy = f.at(-85, 0)
    disc(hx, hy, 138, 46, 52, "copper_coil", "Props", solid=False)
    put(shape["Cube"], *f.at(0, 0), 215, yaw, "Props", (2.6, .12, .12), pitch=-8, mat=M["iron"], solid=False)
    solid(x, y, 56, 370, 190, 200, yaw)


def niche_monument(f, a, o, z):
    """Carved stone pedestal & classical urn monument inside a palace niche (golden-day.jpg)."""
    x, y = f.at(a, o)
    sculpted = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_FirebirdMonument")
    if sculpted:
        put(sculpted, x, y, z, f.yaw, "Palace", (1.05, 1.05, 1.05), solid=False)
        return
    f.stone("pillar_stone_modular_01", a, o, z, scale=(.85, .85, 1.15), folder="Palace", solid=False)
    disc(x, y, z + 150, 32, 95, "smooth", "Palace", solid=False)
    put(shape["Sphere"], x, y, z + 265, 0, "Palace", (.62, .62, .85), mat=M["brass"], solid=False)


def footbridge(x0, x1, y, z=0, width=440):
    """A period timber-and-stone footbridge spanning the canal so Dusk has two clean lanes."""
    span = x1 - x0
    mid = (x0 + x1) / 2
    p = plank()
    # Two stone bridge piers rising out of the canal water
    for px in (x0 + span * .30, x0 + span * .70):
        box(px - 110, px + 110, y - width * .55, y + width * .55, -460, z - 12, "cut", "Canal")
    # Solid walkable deck + visible timber planks
    box(x0 - 40, x1 + 40, y - width / 2, y + width / 2, z - 24, z, "brick", "Canal")
    n_planks = max(8, int(span / 48))
    for i in range(n_planks):
        px = x0 + (i + .5) * span / n_planks
        many(p, px, y, z + 2, 90, scale=(width / 300, 1.9, 1.1))
    # Stone balustrades along both sides of the footbridge
    for side in (-1, 1):
        rail(Face(x0, y + side * (width / 2 - 18), 0), 20, span - 20, 0, z)
    # Waist-high cover crate near the center of the footbridge
    crate(mid - 160, y + 70, z, 105, 12, 1.3)
    crate(mid + 220, y - 80, z, 100, 82, 1.2)


def dynamo_coil(x, y, z=0, r=125, h=420, folder="Vault"):
    """Sculpted 1890s Tartarian wound-copper induction coil: uses 2K-baked SM_FB_DynamoCoil if imported,
    else stacks 18 wound-copper coil rings, forged-iron tie-rods, brass flanges & insulator crown."""
    sculpted = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_DynamoCoil")
    if sculpted:
        sxy, sz = r / 82.0, h / 435.0
        put(sculpted, x, y, z, math.degrees(math.atan2(-y, -x)), folder, (sxy, sxy, sz))
        return
    # Stepped cast-iron plinth + brass base flange
    disc(x, y, z, r * 1.24, 24, "iron", folder)
    disc(x, y, z + 24, r * 1.14, 20, "brass", folder)
    # 18 stacked wound-copper coil rings with deep shadowed grooves between windings (never a smooth can)
    z0, body_h = z + 44, h - 88
    turns = 18
    step = body_h / turns
    disc(x, y, z0, r * .86, body_h, "iron", folder)   # dark iron core cylinder inside the grooves
    for i in range(turns):
        tz = z0 + i * step + step * .5
        tr = r * (1.03 if i % 2 == 0 else .98)
        many(shape["Cylinder"], x, y, tz, 0, scale=(tr / 50, tr / 50, (step * .74) / 100), mat=M["copper_coil"])
    # Three heavy forged-iron & brass clamp bands + four vertical tie-rods with brass nuts
    for k in (1, 2, 3):
        bz = z0 + body_h * k / 4
        disc(x, y, bz - 7, r * 1.09, 14, "brass", folder, solid=False)
    for j in range(4):
        a = j * math.pi / 2 + math.pi / 4
        rx, ry = x + r * 1.07 * math.cos(a), y + r * 1.07 * math.sin(a)
        many(shape["Cylinder"], rx, ry, z0 + body_h * .5, 0, scale=(.16, .16, (body_h + 24) / 100), mat=M["iron"])
        many(shape["Sphere"], rx, ry, z + h - 20, 0, scale=(.22, .22, .22), mat=M["brass"])
    # Upper brass clamping flange + stepped iron insulator crown & brass terminal sphere
    disc(x, y, z + h - 44, r * 1.16, 22, "brass", folder)
    disc(x, y, z + h - 22, r * .72, 22, "iron", folder, solid=False)
    disc(x, y, z + h, r * .46, 36, "brass", folder, solid=False)
    put(shape["Sphere"], x, y, z + h + 46, 0, folder, (r * .0055, r * .0055, r * .0055), mat=M["copper_coil"], solid=False)


def skylight_beam(x, y, z, yaw, pitch, color=(.56, .76, 1.0), strength=420, radius=2600, outer=34):
    """Angled volumetric skylight god-ray pouring down through the glass conservatory dome."""
    sp = spawn(u.SpotLight, x, y, z, "Lights", yaw, pitch).light_component
    sp.set_mobility(u.ComponentMobility.MOVABLE)
    sp.set_intensity_units(u.LightUnits.CANDELAS)
    sp.set_intensity(strength)
    sp.set_light_color(u.LinearColor(*color))
    sp.set_attenuation_radius(radius)
    sp.set_outer_cone_angle(outer)
    sp.set_inner_cone_angle(outer * .45)
    setp(sp, "volumetric_scattering_intensity", 4.5)
    sp.set_cast_shadows(False)
    return sp


# ------------------------------------------------------------------ Tartarian Terrain Design System Kits (docs/DESIGN_SYSTEM.md)
def conservatory_dome(cx, cy, z_base, radius=960, tall=0.82, ribs=16, folder="Vault"):
    """5-layer Tartarian glass conservatory skylight dome: iron clerestory drum -> glazed glass panes ->
    ribbed translucent glass dome shell -> 3 horizontal iron purlin rings -> brass crown lantern cupola."""
    # Layer 1-2: clerestory glazed drum with iron mullions
    for i in range(24):
        t = 2 * math.pi * i / 24
        c, s = math.cos(t), math.sin(t)
        put(shape["Cube"], cx + (radius + 20) * c, cy + (radius + 20) * s, z_base + 140, math.degrees(t), folder, (.32, .45, 2.8), mat=M["iron"])
        put(shape["Cube"], cx + (radius + 25) * c, cy + (radius + 25) * s, z_base + 140, math.degrees(t), folder, (.08, 2.4, 2.4), mat=M["glass_dome"], solid=False)
    # Layer 3: translucent conservatory glass dome shell
    shell(cx, cy, z_base + 260, radius - 5, tall, "glass_dome", around=32, up=10, folder=folder)
    # Layer 4: wrought-iron structural ribs + 3 horizontal purlin rings
    for i in range(ribs):
        t = 2 * math.pi * i / ribs
        for k in range(10):
            e0, e1 = math.pi / 2 * k / 10, math.pi / 2 * (k + 1) / 10
            em, dr, dz = (e0 + e1) / 2, radius * (math.cos(e0) - math.cos(e1)), radius * tall * (math.sin(e1) - math.sin(e0))
            many(shape["Cube"], cx + radius * math.cos(em) * math.cos(t), cy + radius * math.cos(em) * math.sin(t),
                 z_base + 260 + radius * tall * math.sin(em), math.degrees(t), pitch=math.degrees(math.atan2(dz, -dr)),
                 scale=(math.hypot(dr, dz) / 96, .48, .55), mat=M["iron"])
    for el_deg in (22, 46, 68):
        el = math.radians(el_deg)
        rr = (radius - 2) * math.cos(el)
        rz = z_base + 260 + (radius - 2) * tall * math.sin(el)
        for i in range(32):
            t = 2 * math.pi * i / 32
            many(shape["Cube"], cx + rr * math.cos(t), cy + rr * math.sin(t), rz, math.degrees(t),
                 scale=(.28, 2 * math.pi * rr / 32 / 96, .28), mat=M["iron"])
    # Layer 5: brass oculus ring & decorative crown finial at apex
    apex = z_base + 260 + radius * tall
    disc(cx, cy, apex - 28, radius * .16, 36, "brass", folder, solid=False)
    put(shape["Sphere"], cx, cy, apex + 22, 0, folder, (1.1, 1.1, 1.5), mat=M["brass"], solid=False)


def tartarian_arch_bay(f, a, z=0, width=BAY, height=TIER, glazed=True, lantern=False, folder="Vault"):
    """Reusable multi-order Tartarian stone & leaded-glass architectural bay (docs/DESIGN_SYSTEM.md)."""
    f.stone("column_stone_02", a, 0, z, scale=(1.15, 1.15, height / 200.0), folder=folder)
    f.stone("arch_stone_modular_03", a, 0, z + height * .56, scale=(width / float(BAY), 1.15, 1.35), folder=folder)
    if glazed:
        f.box(a + 28, a + width - 28, -4, 4, z + 36, z + height - 30, "glass_pane", solid=False)
        for frac in (.28, .50, .72):
            f.box(a + width * frac - 5, a + width * frac + 5, -6, 6, z + 36, z + height - 30, "iron", solid=False)
        for rz in (.38, .66):
            f.box(a + 28, a + width - 28, -6, 6, z + height * rz - 5, z + height * rz + 5, "iron", solid=False)
    if lantern:
        lx, ly = f.at(a + width * .5, -45)
        street_lamp(lx, ly, z + height * .68, lit=True, strength=40, radius=1100, post=False)


def tartarian_pedestal(x, y, z=0, radius=110, height=160, crown="urn", folder="Props"):
    """Layered octagonal/stepped Tartarian stone plinth with brass frieze & finial ('urn', 'bell', or 'coil')."""
    disc(x, y, z, radius * 1.25, 22, "cut", folder)
    disc(x, y, z + 22, radius, height - 44, "smooth", folder)
    disc(x, y, z + height - 22, radius * 1.15, 22, "brass", folder)
    if crown == "bell":
        bell = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_Bell")
        if bell:
            put(bell, x, y, z + height + 55, 0, folder, (1.45, 1.45, 1.45), mat=M["brass"], solid=False)
    elif crown == "coil":
        dynamo_coil(x, y, z + height, radius * .68, 220, folder)
    else:
        disc(x, y, z + height, radius * .32, 48, "brass", folder, solid=False)
        put(shape["Sphere"], x, y, z + height + 72, 0, folder, (.68, .68, .92), mat=M["brass"], solid=False)


def terrain_vignette(kind, x, y, yaw=0, z=0):
    """One-call Tartarian storytelling terrain cluster: 'salvage', 'brigade', 'garden', or 'foundry'."""
    f = Face(x, y, yaw)
    if kind == "salvage":
        bell_wagon(x, y, yaw)
        cx, cy = f.at(240, 130)
        crate(cx, cy, z, 108, yaw + 14, 1.4)
        bx, by = f.at(-220, -140)
        barrels(bx, by, 3, int(abs(x + y)) % 17)
    elif kind == "brigade":
        pump_wagon(x, y, yaw)
        bx, by = f.at(210, -130)
        barrels(bx, by, 3, int(abs(x)) % 13)
        lx, ly = f.at(-230, 110)
        street_lamp(lx, ly, z, lit=True, strength=44, radius=1100, post=True)
    elif kind == "garden":
        tartarian_pedestal(x, y, z, 95, 135, crown="urn", folder="Plants")
        for s in (-1, 1):
            tx, ty = f.at(s * 185, 0)
            cypress(tx, ty, 820, z)
            disc(tx, ty, z, 65, 42, "smooth", "Plants")
    else:  # foundry
        dynamo_coil(x, y, z, 88, 310, "Props")
        cx, cy = f.at(190, 95)
        crate(cx, cy, z, 105, yaw - 18, 1.5)
        bx, by = f.at(-185, -100)
        barrels(bx, by, 2, int(abs(y)) % 19)


def ring(piece, x, y, z, radius, n, turn=0, scale=None, nth=0, folder="Stone"):
    for i in range(n):
        t = 2 * math.pi * i / n
        stone(piece, x + radius * math.cos(t), y + radius * math.sin(t), z, math.degrees(t) + turn, folder, scale, nth)


def curtain(x, y, radius, z0, z1, mat):
    """Water falling all the way round."""
    n = 18
    for i in range(n):
        t = 2 * math.pi * i / n
        many(u.load_asset("/Engine/BasicShapes/Plane"), x + radius * math.cos(t), y + radius * math.sin(t), (z0 + z1) / 2, math.degrees(t) + 90,
             roll=90, scale=(2 * math.pi * radius / n / 100, (z1 - z0) / 100, 1), mat=M[mat])


def fountain(x, y, wet=None):
    sculpted = u.load_asset("/Game/Firebird/ArtKitV01/Meshes/SM_FB_TartarianFountain")
    if sculpted:
        put(sculpted, x, y, 0, 0, "Fountain", (1.65, 1.65, 1.55))
        if wet:
            curtain(x, y, 212, 110, 275, wet)
            curtain(x, y, 142, 278, 435, wet)
            disc(x, y, 42, 330, 48, "water", "Fountain")
        return
    disc(x, y, 0, 470, 22, "smooth", "Fountain")
    n, rad = 16, 400
    w = 2 * math.pi * rad / n
    for i in range(n):                                        # the basin wall: waist high, good cover
        t = 2 * math.pi * (i + .5) / n
        px, py, yaw = x + rad * math.cos(t), y + rad * math.sin(t), math.degrees(t)
        put(shape["Cube"], px, py, 60, yaw, "Fountain", (.42, w / 100 + .08, .76), mat=M["smooth"])
        stone("lip_stone_straight_02", px, py, 94, yaw + 90, "Fountain", (w / 233 + .02, .9, .7))
    ring("pillar_stone_modular_01", x, y, 22, 408, 8, scale=(.8, .8, 1.55), folder="Fountain")
    disc(x, y, 22, 120, 120, "smooth", "Fountain")
    stone("column_stone_02", x, y, 140, 0, "Fountain", (1.5, 1.5, 1.0))
    for z, r in ((330, 215), (560, 120)):
        for k in range(4):                                    # a bowl, widening upwards
            disc(x, y, z + k * 12, r * (.55 + .15 * k), 14, "smooth", "Fountain")
        if wet:
            disc(x, y, z + 47, r * .93, 4, "water", "Fountain")
    if wet:
        curtain(x, y, 216, 78, 372, wet)
        curtain(x, y, 121, 376, 602, wet)
        disc(x, y, 30, 385, 46, "water", "Fountain")
    stone("pillar_stone_modular_01", x, y, 378, 0, "Fountain", (1.5, 1.5, 1.8), 1)
    put(shape["Sphere"], x, y, 640, 0, "Fountain", (.5, .5, .8), mat=M["smooth"])


def shell(x, y, z, r, tall, mat, around=40, up=12, folder="Palace", hole=None):
    """Half a hollow ball of plates, so you can stand under it and look up."""
    for k in range(up):
        e0, e1 = math.pi / 2 * k / up, math.pi / 2 * (k + 1) / up
        em, dr, dz = (e0 + e1) / 2, r * (math.cos(e0) - math.cos(e1)), r * tall * (math.sin(e1) - math.sin(e0))
        for i in range(around):
            t = 2 * math.pi * i / around
            if hole and hole(math.degrees(t), math.degrees(em)):
                continue
            many(shape["Cube"], x + r * math.cos(em) * math.cos(t), y + r * math.cos(em) * math.sin(t), z + r * tall * math.sin(em),
                 math.degrees(t), pitch=math.degrees(math.atan2(dz, -dr)),
                 scale=(math.hypot(dr, dz) / 97, 2 * math.pi * r * math.cos(e0) / around / 98, .12), mat=M[mat])


def dome(x, y, z, r, tall=1.0, ribs=16, n=10, folder="Palace", hollow=False, hole=None):
    """Weathered copper, with ribs running to the top."""
    if hollow:
        shell(x, y, z, r, tall, "copper", folder=folder, hole=hole)
        shell(x, y, z, r - 25, tall, "inside", folder=folder, hole=hole)
    else:
        put(shape["Sphere"], x, y, z, 0, folder, (r / 50, r / 50, r / 50 * tall), mat=M["copper"])
    for i in range(ribs):
        t = 2 * math.pi * i / ribs
        for k in range(n):
            e0, e1 = math.pi / 2 * k / n, math.pi / 2 * (k + 1) / n
            em, dr, dz = (e0 + e1) / 2, r * (math.cos(e0) - math.cos(e1)), r * tall * (math.sin(e1) - math.sin(e0))
            many(shape["Cube"], x + r * math.cos(em) * math.cos(t), y + r * math.cos(em) * math.sin(t), z + r * tall * math.sin(em),
                 math.degrees(t), pitch=math.degrees(math.atan2(dz, -dr)),
                 scale=(math.hypot(dr, dz) / 96, r / 1600, r / 1800), mat=M["copper"])


# ------------------------------------------------------------------ plants
def cypress(x, y, h=900, z=0):
    twig = _plants.get("Conifer_Twig_01")
    if not twig:
        return
    r = random.Random(int(x * 7 + y))
    disc(x, y, z, 9, h * .5, "dark", "Plants")
    rows = int(h / 26)
    for i in range(rows):
        t = i / rows
        rad = h * .078 * min(1, t * 5 + .35) * (1 - t) ** .55 + 6
        for _ in range(max(4, int(rad / 4))):
            a, s = r.uniform(0, 360), r.uniform(3.2, 4.6) * h / 900
            many(twig, x + rad * .55 * math.cos(math.radians(a)), y + rad * .55 * math.sin(math.radians(a)),
                 z + 40 + t * (h - 60), a, pitch=r.uniform(-32, -14), scale=(s, s, s), mat=M["cypress"])


def vine(f, a0, a1, z0, z1, seed, thick=1.0):
    """Flowering vine hanging over a wall, densest at the top."""
    leaves = [_plants.get("Leaf_Twig_0%d" % i) for i in (1, 3, 4)]
    if not all(leaves):
        return
    r = random.Random(seed)
    for _ in range(int((a1 - a0) * (z1 - z0) / 420 * thick)):
        a, s = r.uniform(a0, a1), r.uniform(.9, 1.7)
        drop = (z1 - z0) * (.45 + .55 * abs(math.sin(a * .011 + seed)))
        x, y = f.at(a, 34 + r.uniform(0, 26))
        many(r.choice(leaves), x, y, z1 - r.random() ** 1.7 * drop, f.yaw - 90 + r.uniform(-70, 70), pitch=r.uniform(-70, 10),
             roll=r.uniform(-40, 40), scale=(s, s, s), mat=M["flower"] if r.random() < .55 else M["leaf"])
