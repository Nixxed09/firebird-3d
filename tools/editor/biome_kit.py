# Shared Cultural Biome PBR Material Forge for Ashgate (docs/ASHGATE_BIOMES_AND_CULTURES.md).
#
# Every architectural material is either:
#   1. A MaterialInstanceConstant (MI_BM_*) inheriting a 4K world-aligned scanned Megascans
#      master from /Game/Firebird/Materials/Town/M_TW_* (instant compile, zero texture bloat,
#      preserves 5.3x anti-tile breakup, rain grime streaks & wet street puddles), OR
#   2. A world-aligned scanned Megascans Saloon surface (Wall_Wood_Planks_Cracked_01,
#      Floor_Wood_Worn_01, Sheet_Metal_Rusty_02) with real normal maps and zero UV stretch.
#
# Zero flat Constant3Vector walls. Zero neon.
import os
import unreal as u

TOWN_MATS = "/Game/Firebird/Materials/Town/"
BIOME_MATS = "/Game/Firebird/Materials/Biomes"

E = u.EditorAssetLibrary
L = u.MaterialEditingLibrary
tools = u.AssetToolsHelpers.get_asset_tools()

SALOON_SURFACES = "/Game/Scene_Saloon/Assets/MS/Surfaces/"

_CACHE = {}


def _log(msg):
    u.log("FB_BIOME " + msg)


def _sampler_type(tex, normal=False):
    vt = tex.get_editor_property("virtual_texture_streaming")
    s = u.MaterialSamplerType
    if normal:
        return s.SAMPLERTYPE_VIRTUAL_NORMAL if vt else s.SAMPLERTYPE_NORMAL
    return s.SAMPLERTYPE_VIRTUAL_COLOR if vt else s.SAMPLERTYPE_COLOR


def load_town_mat(name):
    path = TOWN_MATS + name
    mat = u.load_asset(path)
    if not mat:
        raise RuntimeError("FB_STYLE_FALLBACK missing canonical material: " + path)
    return mat


def make_biome_instance(name, parent_town_mat, tint_rgb):
    """Create or update a MaterialInstanceConstant tinted from a canonical world-aligned M_TW_* master."""
    if name in _CACHE:
        return _CACHE[name]
    path = BIOME_MATS + "/" + name
    parent = load_town_mat(parent_town_mat)
    if E.does_asset_exist(path):
        mi = u.load_asset(path)
        if os.environ.get("FB_REBUILD_MATS") != "1" or not isinstance(mi, u.MaterialInstanceConstant):
            _CACHE[name] = mi
            return mi
    else:
        mi = tools.create_asset(name, BIOME_MATS, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    if hasattr(L, "set_material_instance_parent"):
        L.set_material_instance_parent(mi, parent)
        L.set_material_instance_vector_parameter_value(
            mi, "Tint", u.LinearColor(float(tint_rgb[0]), float(tint_rgb[1]), float(tint_rgb[2]), 1.0)
        )
        L.update_material_instance(mi)
        E.save_loaded_asset(mi, only_if_is_dirty=False)
    _CACHE[name] = mi
    return mi


def make_world_scanned(name, surface_folder, tex_prefix, tint_rgb, span=190.0, rough=0.76, metal=0.0):
    """Build or reuse a world-aligned scanned Megascans Saloon surface (wood planks, floorboards, rusted dock iron)."""
    if name in _CACHE:
        return _CACHE[name]
    path = BIOME_MATS + "/" + name
    if E.does_asset_exist(path):
        existing = u.load_asset(path)
        if existing:
            _CACHE[name] = existing
            return existing
    diff = u.load_asset(SALOON_SURFACES + surface_folder + "/T_" + tex_prefix + "_D")
    norm = u.load_asset(SALOON_SURFACES + surface_folder + "/T_" + tex_prefix + "_N")
    if not diff or not norm:
        _log("WARN missing scanned surface %s; falling back to M_TW_Wood" % surface_folder)
        mat = load_town_mat("M_TW_Wood") if E.does_asset_exist(TOWN_MATS + "M_TW_Wood") else load_town_mat("M_TW_Brick")
        _CACHE[name] = mat
        return mat

    m = tools.create_asset(name, BIOME_MATS, u.Material, u.MaterialFactoryNew())
    m.set_editor_property("tangent_space_normal", False)
    fn = "/Engine/Functions/Engine_MaterialFunctions01/Texturing/"
    link = L.connect_material_expressions

    def ex(cls, x, y, **kw):
        e = L.create_material_expression(m, cls, x, y)
        for k, v in kw.items():
            e.set_editor_property(k, v)
        return e

    def world_sample(tex, sz, y, normal=False):
        obj = ex(u.MaterialExpressionTextureObject, -900, y, texture=tex, sampler_type=_sampler_type(tex, normal))
        dim = ex(u.MaterialExpressionConstant3Vector, -900, y + 130, constant=u.LinearColor(sz, sz, sz, 0))
        call = ex(
            u.MaterialExpressionMaterialFunctionCall, -600, y,
            material_function=u.load_asset(fn + ("WorldAlignedNormal" if normal else "WorldAlignedTexture")),
        )
        pins = [str(n) for n in L.get_material_expression_input_names(call)]
        for want, src in (("TextureObject", obj), ("TextureSize", dim)):
            pin = next(n for n in pins if n.replace(" ", "").startswith(want))
            link(src, "", call, pin)
        return call

    col = world_sample(diff, span, 0, normal=False)
    tint = ex(u.MaterialExpressionConstant3Vector, -300, 120, constant=u.LinearColor(*tint_rgb, 1.0))
    mul = ex(u.MaterialExpressionMultiply, -120, 0)
    link(col, "XYZ Texture", mul, "A")
    link(tint, "", mul, "B")
    L.connect_material_property(mul, "", u.MaterialProperty.MP_BASE_COLOR)
    r_node = ex(u.MaterialExpressionConstant, -120, 160, r=rough)
    L.connect_material_property(r_node, "", u.MaterialProperty.MP_ROUGHNESS)
    if metal > 0.0:
        mt_node = ex(u.MaterialExpressionConstant, -120, 240, r=metal)
        L.connect_material_property(mt_node, "", u.MaterialProperty.MP_METALLIC)
    nm = world_sample(norm, span, 320, normal=True)
    L.connect_material_property(nm, "XYZ Texture", u.MaterialProperty.MP_NORMAL)
    L.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    L.set_material_usage(m, u.MaterialUsage.MATUSAGE_NANITE)
    L.recompile_material(m)
    E.save_loaded_asset(m, only_if_is_dirty=False)
    _CACHE[name] = m
    return m


# --------------------------------------------------------------------------- 7 Cultural Biome Palettes
def load_biome(biome_id):
    """Return a rich PBR material dictionary for one of Ashgate's 7 Cultural Quarters."""
    b = biome_id.lower().strip()

    # Shared period metals & base accents
    base = {
        "brass": load_town_mat("M_TW_Brass"),
        "copper": load_town_mat("M_TW_Copper"),
        "iron": load_town_mat("M_TW_Iron"),
        "dark": load_town_mat("M_TW_Dark"),
        "cloth": load_town_mat("M_TW_RedCloth"),
        "blue_cloth": load_town_mat("M_TW_BlueCloth"),
        "canvas": load_town_mat("M_TW_Canvas"),
    }

    if b == "hanseatic":
        # German / Central European Guild Quarter (Twin Yards & Cooperage):
        # Rhenish red sandstone plinths + warm ivory lime-plaster upper stories + dark-oak Fachwerk timbering
        # + deep charcoal-blue Rhineland slate roofs + red-brown vaulted brick cellars + wet cobbles.
        base.update({
            "stone": make_biome_instance("MI_BM_Hanseatic_RedStone", "M_TW_Wall", (1.28, 0.72, 0.56)),
            "cut": make_biome_instance("MI_BM_Hanseatic_RedCut", "M_TW_Cut", (1.18, 0.68, 0.52)),
            "plaster": make_biome_instance("MI_BM_Hanseatic_Plaster", "M_TW_Smooth", (2.15, 2.00, 1.72)),
            "trim": make_biome_instance("MI_BM_Hanseatic_Trim", "M_TW_Smooth", (1.10, 0.94, 0.78)),
            "step": make_biome_instance("MI_BM_Hanseatic_Step", "M_TW_Step", (0.92, 0.86, 0.82)),
            "floor": make_biome_instance("MI_BM_Hanseatic_Cobble", "M_TW_Street", (0.78, 0.76, 0.74)),
            "roof": make_biome_instance("MI_BM_Hanseatic_Slate", "M_TW_Roof", (0.36, 0.44, 0.56)),
            "cellar": make_biome_instance("MI_BM_Hanseatic_Cellar", "M_TW_Brick", (1.05, 0.56, 0.42)),
            "skyline": make_biome_instance("MI_BM_Hanseatic_Skyline", "M_TW_Cut", (0.86, 0.68, 0.58)),
            "dark_oak": make_world_scanned("M_BM_DarkOak", "Wall_Wood_Planks_Cracked_01", "Wall_Wood_Planks_Cracked_01", (0.16, 0.09, 0.05), span=175.0, rough=0.72),
            "wood": make_world_scanned("M_BM_GuildOak", "Floor_Wood_Worn_01", "Floor_Wood_Worn_01", (0.58, 0.36, 0.20), span=185.0, rough=0.68),
            "ochre_cloth": make_biome_instance("MI_BM_Hanseatic_OchreCloth", "M_TW_Canvas", (1.42, 0.96, 0.32)),
        })
    elif b == "underway":
        # 1870s Victorian Beaux-Arts Pneumatic Subway (Central Station, Switchyard & Vault):
        # Glazed cream Victorian subway tile + emerald glazed frieze bands + soot-darkened red tunnel brick
        # + varnished dark mahogany pneumatic coaches + wet dark granite concourse floors.
        base.update({
            "tile_cream": load_town_mat("M_TW_SubwayTile"),
            "tile_emerald": load_town_mat("M_TW_EmeraldTile"),
            "stone": make_biome_instance("MI_BM_Underway_Ashlar", "M_TW_Cut", (0.88, 0.84, 0.76)),
            "darkstone": make_biome_instance("MI_BM_Underway_SootBrick", "M_TW_RomanBrick", (0.68, 0.38, 0.30)),
            "floor": make_biome_instance("MI_BM_Underway_Granite", "M_TW_Floor", (0.76, 0.78, 0.76)),
            "trim": make_biome_instance("MI_BM_Underway_Limestone", "M_TW_Smooth", (1.16, 1.08, 0.94)),
            "step": make_biome_instance("MI_BM_Underway_Step", "M_TW_Step", (0.86, 0.84, 0.80)),
            "skyline": load_town_mat("M_TW_Wall"),
            "carpet": load_town_mat("M_TW_RedCloth"),
            "wood": make_world_scanned("M_BM_Mahogany", "Floor_Wood_Worn_01", "Floor_Wood_Worn_01", (0.42, 0.14, 0.09), span=160.0, rough=0.38),
            "tie_wood": make_world_scanned("M_BM_TarTimber", "Wall_Wood_Planks_Cracked_01", "Wall_Wood_Planks_Cracked_01", (0.20, 0.14, 0.10), span=180.0, rough=0.86),
        })
    elif b == "canton":
        # Canton Lantern Quarter / Chinatown (Weavers' Row & Silk Alley):
        # Vermilion lacquered timber + carved blue-grey granite + warm rice-paper plaster + glazed jade roof tiles
        # + wet charcoal-blue flagstone alleys + crimson & saffron-gold hanging silk guild banners.
        base.update({
            "stone": make_biome_instance("MI_BM_Canton_Granite", "M_TW_Wall", (0.74, 0.78, 0.84)),
            "cut": make_biome_instance("MI_BM_Canton_CutGranite", "M_TW_Cut", (0.86, 0.88, 0.92)),
            "plaster": make_biome_instance("MI_BM_Canton_Plaster", "M_TW_Smooth", (1.88, 1.78, 1.54)),
            "trim": make_biome_instance("MI_BM_Canton_CarvedTrim", "M_TW_Smooth", (0.94, 0.92, 0.88)),
            "step": make_biome_instance("MI_BM_Canton_Step", "M_TW_Step", (0.78, 0.82, 0.86)),
            "floor": make_biome_instance("MI_BM_Canton_SlatePave", "M_TW_Street", (0.62, 0.68, 0.76)),
            "roof": make_biome_instance("MI_BM_Canton_JadeRoof", "M_TW_Roof", (0.24, 0.74, 0.56)),
            "jade_tile": load_town_mat("M_TW_EmeraldTile"),
            "skyline": make_biome_instance("MI_BM_Canton_Skyline", "M_TW_Cut", (0.68, 0.72, 0.78)),
            "lacquer": make_world_scanned("M_BM_VermilionLacquer", "Floor_Wood_Worn_01", "Floor_Wood_Worn_01", (0.68, 0.10, 0.07), span=160.0, rough=0.30),
            "wood": make_world_scanned("M_BM_DarkOak", "Wall_Wood_Planks_Cracked_01", "Wall_Wood_Planks_Cracked_01", (0.16, 0.09, 0.05), span=175.0, rough=0.72),
            "gold_silk": make_biome_instance("MI_BM_Canton_GoldSilk", "M_TW_Canvas", (1.72, 1.18, 0.22)),
            "crimson_silk": load_town_mat("M_TW_RedCloth"),
        })
    elif b == "venetian":
        # Venetian / Italian Adriatic Canal Quarter:
        # Warm terracotta-rose & golden ochre stucco + damp moss-darkened canal brick + pale Istrian stone.
        base.update({
            "stone": make_biome_instance("MI_BM_Venetian_Terracotta", "M_TW_Smooth", (1.42, 0.76, 0.56)),
            "ochre": make_biome_instance("MI_BM_Venetian_Ochre", "M_TW_Smooth", (1.52, 1.12, 0.58)),
            "cut": make_biome_instance("MI_BM_Venetian_Istrian", "M_TW_Cut", (1.35, 1.30, 1.18)),
            "brick": make_biome_instance("MI_BM_Venetian_MossBrick", "M_TW_Brick", (0.72, 0.62, 0.46)),
            "roof": load_town_mat("M_TW_Roof"),
            "floor": load_town_mat("M_TW_Street"),
        })
    elif b == "levantine":
        # Levantine / Ottoman Grand Spice Bazaar:
        # Sun-warmed saffron sandstone + cobalt/emerald glazed tile friezes + rich dyed spice awnings.
        base.update({
            "stone": make_biome_instance("MI_BM_Levantine_Sandstone", "M_TW_Wall", (1.46, 1.16, 0.76)),
            "cut": make_biome_instance("MI_BM_Levantine_Carved", "M_TW_Cut", (1.38, 1.10, 0.74)),
            "cobalt_tile": make_biome_instance("MI_BM_Levantine_CobaltTile", "M_TW_Smooth", (0.20, 0.52, 1.38)),
            "emerald_tile": load_town_mat("M_TW_EmeraldTile"),
            "saffron_cloth": make_biome_instance("MI_BM_Levantine_Saffron", "M_TW_Canvas", (1.58, 1.02, 0.22)),
            "floor": load_town_mat("M_TW_Street"),
        })
    elif b == "harbor":
        # Maritime Wharf & Dirigible Sky-Mooring Docks (Atlantic Industrial Port + Airship Spire):
        # Tarred dark dock pilings + weathered wharf planking + salt-weathered red customs brick
        # + riveted rusted dock iron + dark wet granite seawall + slate customs roofs + harbor water.
        base.update({
            "wood": make_world_scanned("M_BM_TarTimber", "Wall_Wood_Planks_Cracked_01", "Wall_Wood_Planks_Cracked_01", (0.20, 0.14, 0.10), span=180.0, rough=0.84),
            "deck": make_world_scanned("M_BM_WharfPlanks", "Floor_Wood_Worn_01", "Floor_Wood_Worn_01", (0.38, 0.28, 0.20), span=195.0, rough=0.76),
            "brick": make_biome_instance("MI_BM_Harbor_CustomsBrick", "M_TW_Brick", (1.12, 0.48, 0.34)),
            "stone": make_biome_instance("MI_BM_Harbor_Seawall", "M_TW_Wall", (0.64, 0.68, 0.72)),
            "cut": make_biome_instance("MI_BM_Harbor_CutStone", "M_TW_Cut", (0.74, 0.76, 0.80)),
            "trim": make_biome_instance("MI_BM_Harbor_Trim", "M_TW_Smooth", (0.86, 0.84, 0.78)),
            "step": make_biome_instance("MI_BM_Harbor_Step", "M_TW_Step", (0.70, 0.72, 0.76)),
            "roof": make_biome_instance("MI_BM_Harbor_Slate", "M_TW_Roof", (0.28, 0.34, 0.42)),
            "rust_iron": make_world_scanned("M_BM_RustIron", "Sheet_Metal_Rusty_02", "Sheet_Metal_Rusty_02", (0.56, 0.34, 0.22), span=160.0, rough=0.60, metal=0.72),
            "floor": make_biome_instance("MI_BM_Harbor_WetSlate", "M_TW_Street", (0.56, 0.60, 0.66)),
            "skyline": make_biome_instance("MI_BM_Harbor_Skyline", "M_TW_Cut", (0.60, 0.64, 0.68)),
            "water": load_town_mat("M_TW_Water"),
        })
    else:
        # Default: Acropolis / Greco-Roman Beaux-Arts Civic Forum
        base.update({
            "stone": load_town_mat("M_TW_Wall"),
            "cut": load_town_mat("M_TW_Cut"),
            "trim": load_town_mat("M_TW_Smooth"),
            "step": load_town_mat("M_TW_Step"),
            "floor": load_town_mat("M_TW_Street"),
            "roof": load_town_mat("M_TW_Roof"),
        })

    _log("FB_STYLE_OK loaded '%s' biome PBR palette (%d materials)" % (b, len(base)))
    return base


def load_fire_materials():
    """Return zero-bloat 4K scanned PBR materials for all 4 Fire & Rebuilding phases (FBState:).
    Reusable across every cultural quarter so charred masonry, arson scorch plumes, stark
    Rebuilder plain over-walls, builder scaffolding, and brass-braced Guild Restorations stay
    100% scanned PBR (zero flat colors, zero neon)."""
    mats = {
        "charred_stone": make_biome_instance("MI_BM_Fire_CharredStone", "M_TW_Wall", (0.20, 0.19, 0.18)),
        "scorch_plaster": make_biome_instance("MI_BM_Fire_ScorchPlaster", "M_TW_Smooth", (0.30, 0.25, 0.20)),
        "rebuilt_concrete": make_biome_instance("MI_BM_Fire_RebuiltPlain", "M_TW_Cut", (0.76, 0.78, 0.80)),
        "restored_stone": make_biome_instance("MI_BM_Fire_RestoredStone", "M_TW_Cut", (1.24, 1.12, 0.94)),
        "chalk_mark": make_biome_instance("MI_BM_Fire_Chalk", "M_TW_Smooth", (2.25, 2.22, 2.12)),
        "charred_wood": make_world_scanned("M_BM_CharredTimber", "Wall_Wood_Planks_Cracked_01", "Wall_Wood_Planks_Cracked_01", (0.09, 0.07, 0.06), span=170.0, rough=0.90),
        "scaffold_wood": make_world_scanned("M_BM_ScaffoldWood", "Floor_Wood_Worn_01", "Floor_Wood_Worn_01", (0.78, 0.60, 0.36), span=185.0, rough=0.78),
        "brass_brace": load_town_mat("M_TW_Brass"),
        "iron": load_town_mat("M_TW_Iron"),
        "burning_ember": load_town_mat("M_TW_Burning"),
    }
    _log("FB_STYLE_OK loaded fire & rebuilding PBR palette (%d materials)" % len(mats))
    return mats
