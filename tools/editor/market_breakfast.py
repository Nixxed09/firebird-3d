"""Dawn's interrupted breakfast. Also runs standalone to redress the saved map."""
import math
import os
import runpy
import unreal as u

TAG = u.Name("FB_Breakfast")
SAL = "/Game/Scene_Saloon/Assets/MS/3D/"
KIT = {
    "table": "His_Wil_Furniture_Table_Wood_Worn_01",
    "chair": "Res_Fur_Chair_Wood_Old_03",
    "plate": "His_Med_Tableware_Plate_Metal_Old_01",
    "book": "Res_Book_Hardback_Paper_Brown_01",
    "flask": "Res_Sto_Flask_Ceramic_Worn_01",
    "glass": "/Game/Scene_Saloon/Assets/Custom/His_Sal_Glass_01/SM_His_Sal_Glass_01",
    "lamp": "/Game/Firebird/ArtKitV01/Meshes/SM_FB_Lantern",
}


def place_setting_at(x, y, yaw):
    """Local cm, +X along the table. Seat rotated props by their actual bounds."""
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def place(key, dx, dy, floor, size, turn=0, roll=0, pitch=0):
        name = KIT[key]
        path = name if name.startswith("/") else SAL + name + "/SM_" + name
        mesh = u.load_asset(path)
        if not mesh:
            raise RuntimeError(path)
        extent = mesh.get_bounds().box_extent
        scale = size / (2 * max(extent.x, extent.y, extent.z))
        rot = u.Rotator(yaw=yaw + turn, roll=roll, pitch=pitch)
        loc = u.Vector(x + ca * dx - sa * dy, y + sa * dx + ca * dy, floor)
        a = actors.spawn_actor_from_object(mesh, loc, rot)
        a.set_actor_scale3d(u.Vector(scale, scale, scale))
        a.static_mesh_component.set_collision_profile_name("NoCollision")
        a.set_editor_property("tags", [u.Name("TW"), TAG, u.Name("FBNoCol")])
        a.set_folder_path("Town/Breakfast")
        centre, half = a.get_actor_bounds(False)
        a.set_actor_location(loc + (loc - centre) + u.Vector(0, 0, half.z), False, False)
        u.log(f"FB_SETTING {key} size={extent * (2 * scale)} base={floor}")
        return floor + 2 * half.z

    return place


def place_setting(x, y, yaw):
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    place = place_setting_at(x, y, yaw)
    top = place("table", 0, 0, 0, 114)
    place("chair", 0, -72, 0, 94, 90)
    place("chair", -24, 119, 0, 94, -74, 90)
    place("plate", -7, -25, top, 26, 15)
    place("plate", 6, 25, top, 26, -6)
    place("glass", 19, -22, top, 12)
    place("glass", -21, 18, top, 12)
    place("lamp", -42, -6, top, 39, 12)
    place("book", 37, 6, top, 27, -12, pitch=90)
    place("flask", -97, 82, 0, 30, -34, 90)

    light = actors.spawn_actor_from_class(u.PointLight,
        u.Vector(x - 42 * ca + 6 * sa, y - 42 * sa - 6 * ca, top + 23), u.Rotator())
    light.set_editor_property("tags", [u.Name("TW"), TAG])
    light.set_folder_path("Town/Breakfast")
    bulb = light.light_component
    bulb.set_mobility(u.ComponentMobility.MOVABLE)
    bulb.set_editor_property("intensity_units", u.LightUnits.CANDELAS)
    bulb.set_intensity(2.4)
    bulb.set_light_color(u.LinearColor(1, .55, .2))
    bulb.set_attenuation_radius(235)
    bulb.set_cast_shadows(False)


def dress():
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    for a in actors.get_all_level_actors():
        if TAG in a.get_editor_property("tags"):
            actors.destroy_actor(a)
    place_setting(-10865, -410, 4)
    # The bookseller opposite was mid-sale. One volume at the customer's edge.
    counter = place_setting_at(-10900, 240, 4)
    for dx, dy, offsets in ((-77, 15, [0, 4, -5, 2]), (-39, 9, [9, 4]), (55, 23, [-4, 0, -7])):
        z = 94
        for turn in offsets:
            z = counter("book", dx, dy, z, 29, turn, pitch=90)
    counter("book", 14, -22, 94, 30, 19, pitch=90)
    counter("lamp", 88, 16, 94, 45, 35)
    counter("flask", -7, 23, 94, 24, 10)


if __name__ == "__main__":
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if not levels.load_level("/Game/Firebird/Maps/L_TownDawn"):
        raise RuntimeError("Dawn map missing")
    dress()
    if not levels.save_current_level():
        raise RuntimeError("Could not save Dawn")
    os.environ["FB_MATERIAL_ONLY"] = "1"
    runpy.run_path(os.path.join(os.path.dirname(__file__), "..", "ue-import-clockhound.py"))
    u.log("FB_MARKET_OK")
