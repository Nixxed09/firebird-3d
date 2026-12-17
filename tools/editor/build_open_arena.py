"""A gray-box arena from an open map (art/source/maps/<name>/): one plain mesh, plain light, its starts.

The shape comes from a freely licensed level (LibreQuake, BSD: see the LICENSE file beside it), converted by
tools/maps/quake_map_to_obj.py. It is a blockout to play and judge the layout, not finished art: the stone
comes later from the Megascans kit, placed by hand (docs/REBOOT_PLAN.md, 1D).
Run: UnrealEditor-Cmd Firebird.uproject -ExecCmds="py <this file> solstice Solstice" -unattended -RenderOffscreen
"""
import json
import math
import os
import sys
import unreal as u

name = sys.argv[1] if len(sys.argv) > 1 else "solstice"
level = sys.argv[2] if len(sys.argv) > 2 else name.title()
root = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
src = os.path.join(root, "art", "source", "maps", name)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
assets = u.EditorAssetLibrary
folder = "/Game/Firebird/Maps/Open/" + level
path = "/Game/Firebird/Maps/L_" + level


def put(cls, x, y, z, yaw=0, pitch=0, where="Lighting"):
    a = actors.spawn_actor_from_class(cls, u.Vector(x, y, z), u.Rotator(yaw=yaw, pitch=pitch, roll=0))
    a.set_folder_path(where)
    return a


# the mesh: one piece, plain gray, collision exactly its shape
task = u.AssetImportTask()
task.set_editor_property("filename", os.path.join(src, name + ".obj"))
task.set_editor_property("destination_path", folder)
task.set_editor_property("destination_name", "SM_" + level)
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
mesh = u.load_asset(folder + "/SM_" + level)
if not mesh:
    raise RuntimeError("import failed " + name)
body = mesh.get_editor_property("body_setup")
body.set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
mesh.set_material(0, u.load_asset("/Engine/BasicShapes/BasicShapeMaterial"))
assets.save_loaded_asset(mesh)

if assets.does_asset_exist(path):
    levels.load_level(path)
    for a in actors.get_all_level_actors():
        if str(a.get_folder_path()) in ("Lighting", "Architecture", "Spawns"):
            actors.destroy_actor(a)
elif not levels.new_level(path):
    raise RuntimeError(path)

shape = actors.spawn_actor_from_object(mesh, u.Vector(0, 0, 0), u.Rotator(0, 0, 0))
shape.set_folder_path("Architecture")
shape.static_mesh_component.set_collision_profile_name("BlockAll")

# plain, even light: enough to read the layout from anywhere
sun = put(u.DirectionalLight, 0, 0, 3000, yaw=35, pitch=-48).light_component
sun.set_mobility(u.ComponentMobility.MOVABLE)
sun.set_editor_property("atmosphere_sun_light", True)
sun.set_intensity(6.0)
sun.set_light_color(u.LinearColor(1, .78, .55))
put(u.SkyAtmosphere, 0, 0, 0)
fill = put(u.SkyLight, 0, 0, 2500).light_component
fill.set_mobility(u.ComponentMobility.MOVABLE)
fill.set_editor_property("real_time_capture", True)
fill.set_intensity(1.6)
pp = put(u.PostProcessVolume, 0, 0, 0)
pp.set_editor_property("unbound", True)
settings = pp.get_editor_property("settings")
for key, val in [("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL),
                 ("auto_exposure_apply_physical_camera_exposure", False), ("auto_exposure_bias", 1.0)]:
    settings.set_editor_property("override_" + key, True)
    settings.set_editor_property(key, val)
pp.set_editor_property("settings", settings)

# where players begin, and spare places to come back to (FBRespawn.cpp reads the FBBack tag)
with open(os.path.join(src, name + ".starts.json"), encoding="utf-8") as f:
    for s in json.load(f):
        x, y, z = s["at"]
        put(u.PlayerStart, x, y, z + 40, yaw=s["yaw"], where="Spawns")
places = os.path.join(src, name + ".places.json")
if os.path.exists(places):
    with open(places, encoding="utf-8") as f:
        for x, y, z in json.load(f):
            p = put(u.TargetPoint, x, y, z + 80, where="Spawns")
            p.tags = [u.Name("FBBack")]

if not levels.save_current_level():
    raise RuntimeError("Save failed " + path)
u.log("FB_OPEN saved " + path)
