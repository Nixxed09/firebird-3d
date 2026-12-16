"""Author the Furnace terraces and the moonlit Cinder Yard in Unreal."""
import math
import unreal as u

levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
assets = u.EditorAssetLibrary
kit = "/Game/Firebird/ArtKitV01/Meshes/SM_FB_"
stone = "/Game/Firebird/Materials/LookRoom/MI_LR_"
fire = "/Game/Vefects/Free_Fire/Shared/Particles/NS_Fire_"
cube = "/Engine/BasicShapes/Cube"
orange = (1, .23, .045)
blue = (.07, .65, 1)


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
        a.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a


def block(x, y, z, w, d, h, mat="WallDark", angle=0):
    a = put(cube, x, y, z, scale=(w/100, d/100, h/100), pitch=angle)
    a.static_mesh_component.set_material(0, u.load_asset(stone + mat))
    a.static_mesh_component.set_collision_profile_name("BlockAll")


def lamp(x, y, z, color, strength, radius=850):
    c = put(u.PointLight, x, y, z, folder="Lighting").light_component
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity_units", u.LightUnits.CANDELAS)
    c.set_intensity(strength)
    c.set_light_color(u.LinearColor(*color))
    c.set_attenuation_radius(radius)
    c.set_cast_shadows(False)


def build(name, night):
    path = "/Game/Firebird/Maps/L_" + name
    if assets.does_asset_exist(path):
        levels.load_level(path)
        for a in actors.get_all_level_actors():
            if str(a.get_folder_path()) in ("Lighting", "Architecture", "Spawns"):
                actors.destroy_actor(a)
    elif not levels.new_level(path):
        raise RuntimeError(path)
    sun = put(u.DirectionalLight, 0, 0, 1800, yaw=22, pitch=-29, folder="Lighting").light_component
    sun.set_mobility(u.ComponentMobility.MOVABLE)
    sun.set_editor_property("atmosphere_sun_light", True)
    sun.set_intensity(2.4 if night else 5.5)
    sun.set_light_color(u.LinearColor(*((.26, .49, .95) if night else (1, .51, .25))))
    sky = put(u.SkyAtmosphere, 0, 0, 0, folder="Lighting").get_component_by_class(u.SkyAtmosphereComponent)
    sky.set_editor_property("sky_luminance_factor", u.LinearColor(*((.035,.09,.21) if night else (.26,.15,.09))))
    fill = put(u.SkyLight, 0, 0, 1500, folder="Lighting").light_component
    fill.set_mobility(u.ComponentMobility.MOVABLE)
    fill.set_editor_property("real_time_capture", True)
    fog = put(u.ExponentialHeightFog, 0, 0, 100, folder="Lighting").component
    fog.set_editor_property("fog_density", .021)
    fog.set_editor_property("fog_inscattering_luminance", u.LinearColor(*((.04,.09,.19) if night else (.31,.13,.055))))
    fog.set_editor_property("enable_volumetric_fog", True)
    pp = put(u.PostProcessVolume, 0, 0, 0, folder="Lighting")
    pp.set_editor_property("unbound", True)
    settings = pp.get_editor_property("settings")
    for key, val in [("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL),
                     ("auto_exposure_apply_physical_camera_exposure", False),
                     ("auto_exposure_bias", 1.25), ("bloom_intensity", .44)]:
        settings.set_editor_property("override_"+key, True)
        settings.set_editor_property(key, val)
    pp.set_editor_property("settings", settings)
    for x in range(-1800, 1900, 400):
        for y in range(-1200, 1300, 400):
            block(x, y, -45, 400, 400, 90, "GalleryFloor" if abs(y)==800 or abs(x)==1000 else "Floor")
    for side in (-1, 1):
        for x in range(-1800, 1900, 400):
            y = side*1400
            block(x, y+side*50, 300, 400, 100, 600, "Wall")
            put(kit+"Arch_4m", x, y, 0, 180 if side>0 else 0, (1,1,1.4))
            put(kit+"Cornice_4m", x, y, 570)
            if abs(x) in (600, 1400):
                put(kit+"StarPlaque", x, y-side*57, 405, 180 if side>0 else 0)
                lamp(x, y-side*145, 365, blue if night else orange, 62)
        for y in range(-1200, 1300, 400):
            x = side*2000
            block(x+side*50, y, 365, 100, 400, 730, "WallDark")
            put(kit+"Arch_4m", x, y, 0, side*90, (1,1,1.7))
            put(kit+"Cornice_4m", x, y, 692, side*90)
        put(kit+"Bell", side*1860, 0, 320, 90, (3,3,3))
        lamp(side*1700, 0, 320, blue, 140)
        for sign in (-1,1):
            x, y = side*1910, sign*620
            put(kit+"Column_4m", x, y, 0, scale=(2.4,2.4,2.5))
            put(fire+"Big_Smoke", x, y, 970, scale=(1.8,1.8,1.8))
            put(kit+"Lantern", x-side*55, y, 60)
            lamp(x-side*130, y, 205, orange, 105)
            # Kiln stacks rise beyond the playable parapets.
            for i in range(3):
                h = 1200 + ((i*783+side*324+sign*107) % 1300)
                xx, yy = side*(670+670*i), sign*(1900+i*170)
                block(xx, yy, h/2, 285, 285, h)
                for z in (h-400, h-120, h):
                    block(xx, yy, z, 340, 340, 60, "Smooth")
                if i==1:
                    put(fire+"Big_Smoke", xx, yy, h+30, scale=(2,2,2))
        # Continuous sloped approaches let players run or slide off either end.
        y = side*1150
        for x in (-600,-200,200,600):
            block(x, y, 105, 400, 500, 210, "GalleryFloor")
        for sign in (-1,1):
            angle = -sign*math.degrees(math.atan2(210,600))
            block(sign*1100, y, 86, math.hypot(600,210)+8, 500, 36, "Smooth", angle)
        for x in (-720,720):
            put(kit+"Lantern", x, side*1325, 210)
            lamp(x, side*1230, 370, orange, 45)
        if night:
            # A staggered pair of low barricades with a gap in each lane.
            for y in (-500,500):
                x = side*(890 if side*y>0 else 490)
                block(x,y,53,156,305,106)
                block(x,y,111,166,315,10,"Smooth")
                put(kit+"MercuryCask",x,y,116,scale=(.62,.62,.62))
        else:
            x = side*1000
            put(kit+"ResonanceRing",x,0,4,scale=(2.4,2.4,1))
            lamp(x,0,140,blue,65,500)
    if night:
        for y in (-190,190):
            block(0,y,167,132,135,334)
            put(kit+"Column_4m",0,y,0,scale=(2,2,1.05))
            put(fire+"Small",0,y,412)
            lamp(0,y,460,orange,82)
        put(kit+"Arch_4m",0,0,0,90)
    else:
        put(kit+"ResonanceRing",0,0,5,scale=(2.4,2.4,1))
    for x,y in [(1560,-370),(-1560,370),(1560,370),(-1560,-370)]:
        put(u.PlayerStart,x,y,110,math.degrees(math.atan2(-y,-x)),folder="Spawns")
    if not levels.save_current_level():
        raise RuntimeError("Save failed " + path)
    u.log("FB_FORGE saved "+path)


build("Furnace", False)
build("CinderYard", True)
