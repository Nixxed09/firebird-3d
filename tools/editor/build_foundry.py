"""Two walled yards of the golden town: the Furnace at sunset and the Cinder Yard in the afternoon.

Solid shapes (floor, walls, terraces, ramps, barricades, gate posts) are plain blocks and must not move:
the fights and tests are tuned to them. All the rest is dressing nobody can bump into.
Run: UnrealEditor-Cmd Firebird.uproject -ExecCmds="py <this file>" -unattended -RenderOffscreen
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

levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
assets = u.EditorAssetLibrary
kit = "/Game/Firebird/ArtKitV01/Meshes/SM_FB_"
town = "/Game/Firebird/Materials/Town/M_TW_"     # the town's stone, loaded and never rebuilt here
fire = "/Game/Vefects/Free_Fire/Shared/Particles/NS_Fire_"
cube = "/Engine/BasicShapes/Cube"
barrel = T.SAL + "His_Med_Storage_Barrel_Wood_Worn_02/SM_His_Med_Storage_Barrel_Wood_Worn_02"
flame = (1, .42, .12)
lantern = (1, .70, .36)
for short, name in (("wall", "Wall"), ("smooth", "Smooth"), ("cut", "Cut"), ("brick", "Brick"), ("step", "Step"), ("floor", "Floor"),
                    ("street", "Street"), ("roof", "Roof"), ("canvas", "Canvas"), ("dark", "Dark"), ("glow", "Burning"), ("cypress", "Cypress")):
    T.M[short] = u.load_asset(town + name)
    if not T.M[short]:
        raise ValueError(town + name)
T.M["brass"] = u.load_asset("/Game/Firebird/ArtKitV01/Materials/M_FB_GoldEdge")
T._plants["Conifer_Twig_01"] = u.load_asset("/Game/EnginePlants/Conifer_Twig_01")
dress = dict(Limestone="cut", Verdigris="cut", Aether="dark", Amber="brass")      # old kit pieces: town stone, and no glowing parts


def put(item, x, y, z, yaw=0, scale=(1, 1, 1), pitch=0, folder="Architecture"):
    loc, rot = u.Vector(x, y, z), u.Rotator(yaw=yaw, pitch=pitch, roll=0)
    if isinstance(item, str):
        asset = u.load_asset(item)
        if not asset:
            raise ValueError(item)
        a = actors.spawn_actor_from_object(asset, loc, rot)
    else:
        a = actors.spawn_actor_from_class(item, loc, rot)
    a.set_folder_path(folder)
    a.set_actor_scale3d(u.Vector(*scale))
    if isinstance(a, u.StaticMeshActor) and item != cube:
        c = a.static_mesh_component
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        for i, slot in enumerate(c.static_mesh.static_materials if item != kit + "Lantern" else ()):
            for word, mat in dress.items():
                if word in str(slot.material_slot_name):
                    c.set_material(i, T.M[mat])
    return a


def block(x, y, z, w, d, h, mat="wall", angle=0):
    a = put(cube, x, y, z, scale=(w/100, d/100, h/100), pitch=angle)
    a.static_mesh_component.set_material(0, T.M[mat])
    a.static_mesh_component.set_collision_profile_name("BlockAll")


def lamp(x, y, z, color, strength, radius=850):
    c = put(u.PointLight, x, y, z, folder="Lighting").light_component
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity_units", u.LightUnits.CANDELAS)
    c.set_intensity(strength)
    c.set_light_color(u.LinearColor(*color))
    c.set_attenuation_radius(radius)
    c.set_cast_shadows(False)


def build(name, sunset, barricades):
    path = "/Game/Firebird/Maps/L_" + name
    if assets.does_asset_exist(path):
        levels.load_level(path)
        for a in actors.get_all_level_actors():
            if str(a.get_folder_path()).split("/")[0] in ("Lighting", "Architecture", "Spawns", "Town"):
                actors.destroy_actor(a)
    elif not levels.new_level(path):
        raise RuntimeError(path)
    random.seed(7)
    # sun yaw, pitch, strength, colour; sky tint; sky fill; haze, its colour; exposure; colour strength.
    # The same numbers as "day" and "dusk" in build_town.py.
    (yaw, pitch), power, colour, tint, fill, haze, hcol, bias, sat = (
        ((24, -20), 8.5, (1.0, .60, .32), (.92, .86, 1.0), 4.8, .010, (.22, .16, .14), 1.5, 1.08) if sunset else
        ((-38, -38), 9.0, (1.0, .83, .62), (1.0, 1.0, 1.0), 4.6, .005, (.28, .25, .20), 1.1, 1.1))
    sun = put(u.DirectionalLight, 0, 0, 1800, yaw=yaw, pitch=pitch, folder="Lighting").light_component
    sun.set_mobility(u.ComponentMobility.MOVABLE)
    sun.set_editor_property("atmosphere_sun_light", True)
    sun.set_editor_property("volumetric_scattering_intensity", 1.5)
    sun.set_intensity(power)
    sun.set_light_color(u.LinearColor(*colour))
    sky = put(u.SkyAtmosphere, 0, 0, 0, folder="Lighting").get_component_by_class(u.SkyAtmosphereComponent)
    sky.set_editor_property("sky_luminance_factor", u.LinearColor(*tint))
    put(u.VolumetricCloud, 0, 0, 0, folder="Lighting")
    k = put(u.SkyLight, 0, 0, 1500, folder="Lighting").light_component
    k.set_mobility(u.ComponentMobility.MOVABLE)
    k.set_editor_property("real_time_capture", True)
    k.set_intensity(fill)
    fog = put(u.ExponentialHeightFog, 0, 0, 100, folder="Lighting").component
    fog.set_editor_property("fog_density", haze)
    fog.set_editor_property("fog_height_falloff", .08)
    fog.set_editor_property("fog_inscattering_luminance", u.LinearColor(*hcol))
    fog.set_editor_property("enable_volumetric_fog", True)
    pp = put(u.PostProcessVolume, 0, 0, 0, folder="Lighting")
    pp.set_editor_property("unbound", True)
    settings = pp.get_editor_property("settings")
    for key, val in [("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL),
                     ("auto_exposure_apply_physical_camera_exposure", False),
                     ("auto_exposure_bias", bias), ("bloom_intensity", .5), ("vignette_intensity", .35),
                     ("color_saturation", u.Vector4(sat, sat, sat, 1)), ("color_contrast", u.Vector4(1.06, 1.06, 1.06, 1)),
                     ("local_exposure_shadow_contrast_scale", .75), ("local_exposure_highlight_contrast_scale", .85)]:
        settings.set_editor_property("override_"+key, True)
        settings.set_editor_property(key, val)
    pp.set_editor_property("settings", settings)
    for x in range(-1800, 1900, 400):
        for y in range(-1200, 1300, 400):
            block(x, y, -45, 400, 400, 90, "street" if abs(y)==800 or abs(x)==1000 else "floor")
    for side in (-1, 1):
        for x in range(-1800, 1900, 400):
            y = side*1400
            block(x, y+side*50, 300, 400, 100, 600, "wall")
            put(kit+"Arch_4m", x, y, 0, 180 if side>0 else 0, (1,1,1.4))
            put(kit+"Cornice_4m", x, y, 570)
            if abs(x) in (600, 1400):
                put(kit+"StarPlaque", x, y-side*57, 405, 180 if side>0 else 0)
        for y in range(-1200, 1300, 400):
            x = side*2000
            block(x+side*50, y, 365, 100, 400, 730, "wall")
            put(kit+"Arch_4m", x, y, 0, side*90, (1,1,1.7))
            put(kit+"Cornice_4m", x, y, 692, side*90)
        put(kit+"Bell", side*1860, 0, 320, 90, (3,3,3))
        for sign in (-1,1):
            x, y = side*1910, sign*620
            put(kit+"Column_4m", x, y, 0, scale=(2.4,2.4,2.5))
            put(kit+"Lantern", x-side*55, y, 60)
            lamp(x-side*170, y, 230, lantern, 12)
        # Continuous sloped approaches let players run or slide off either end.
        y = side*1150
        for x in (-600,-200,200,600):
            block(x, y, 105, 400, 500, 210, "brick")
        for sign in (-1,1):
            angle = -sign*math.degrees(math.atan2(210,600))
            block(sign*1100, y, 86, math.hypot(600,210)+8, 500, 36, "step", angle)
        for x in (-720,720):
            put(kit+"Lantern", x, side*1325, 210)
            lamp(x, side*1200, 370, lantern, 14)
        if barricades:
            # A staggered pair of low barricades with a gap in each lane.
            for y in (-500,500):
                x = side*(890 if side*y>0 else 490)
                block(x,y,53,156,305,106)
                block(x,y,111,166,315,10,"step")
                for dx,dy,turn in ((-18,-70,20),(14,10,140)):
                    c = put(barrel,x+dx,y+dy,116,turn)
                    c.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        else:
            put(kit+"ResonanceRing",side*1000,0,4,scale=(2.4,2.4,1))
    if barricades:
        for y in (-190,190):
            block(0,y,167,132,135,334)
            put(kit+"Column_4m",0,y,0,scale=(2,2,1.05))
            put(fire+"Small",0,y,412)
            lamp(0,y,520,flame,14)
        put(kit+"Arch_4m",0,0,0,90)
    else:
        put(kit+"ResonanceRing",0,0,5,scale=(2.4,2.4,1))
    for x,y in [(1560,-370),(-1560,370),(1560,370),(-1560,-370)]:
        put(u.PlayerStart,x,y,110,math.degrees(math.atan2(-y,-x)),folder="Spawns")
    # The town over the walls: houses, cypress trees and the far hills. Nobody gets this far.
    for x, y, yaw, bays, floors in ((-1900, 2050, 0, 4, 3), (-300, 2250, 0, 3, 4), (1000, 2050, 0, 4, 3),
                                    (1900, -2050, 180, 4, 3), (350, -2250, 180, 3, 4), (-900, -2050, 180, 4, 3),
                                    (2750, 900, -90, 5, 4), (-2750, -900, 90, 5, 4)):
        T.house(x, y, yaw, bays, floors, door=False)
    for x, y in ((-450, 1850), (900, 1850), (500, -1850), (-750, -1850), (2350, 1150), (2350, -1250), (-2350, 1150), (-2350, -1150)):
        T.cypress(x, y, 1150)
    n = "Des_Wes_Rock_Sand_Weathered_25"
    rock = u.load_asset("/Game/Scene_OldMine/Assets/Megascans/3D_Assets/%s/SM_%s" % (n, n))
    for x, y, size, high in ((19000, 9500, 46, 95), (17000, -11000, 50, 70), (-21000, 3000, 60, 70), (2000, 17500, 52, 80), (-4000, -17500, 52, 70)) if rock else ():
        T.put(rock, x, y, -300, (x + y) % 360, "Hills", (size, size, high), mat=u.load_asset(town + "Hill"), solid=False)
    T.flush()
    if not levels.save_current_level():
        raise RuntimeError("Save failed " + path)
    u.log("FB_FORGE saved "+path)


try:
    build("Furnace", sunset=True, barricades=False)
    build("CinderYard", sunset=False, barricades=True)
    u.log("FB_FORGE DONE")
except Exception:
    u.log_error("FB_FORGE " + traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()
