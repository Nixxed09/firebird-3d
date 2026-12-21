"""Street assembly helpers shared by Unreal Python and offline tests."""
import json
import math
from pathlib import Path


def levels_for(keys):
    levels = json.loads((Path(__file__).parents[1] / "streets.json").read_text(encoding="utf-8"))["levels"]
    destinations = set()
    for spec in levels.values():
        name = spec["map"].casefold()
        if name in destinations:
            raise ValueError(f"Two town moments would overwrite {spec['map']}")
        destinations.add(name)
    if len(set(keys)) != len(keys) or not keys or any(k not in levels for k in keys):
        raise ValueError(f"Choose distinct town keys from {', '.join(levels)}. Got {keys!r}")
    return [(key, levels[key]) for key in keys]


def open_level(path, exists, levels, actors, tag):
    """Never clean the previously open level after a failed load."""
    if exists(path):
        if not levels.load_level(path):
            raise RuntimeError("Could not load " + path)
        for actor in actors.get_all_level_actors():
            if tag in actor.get_editor_property("tags"):
                actors.destroy_actor(actor)
    elif not levels.new_level(path):
        raise RuntimeError("Could not create " + path)


def local_xy(x, y, yaw, dx, dy):
    a = math.radians(yaw)
    return x + math.cos(a) * dx - math.sin(a) * dy, y + math.sin(a) * dx + math.cos(a) * dy


def set_down(u, actors, path, x, y, floor, size, yaw, tags, folder, roll=0, pitch=0):
    """A loose, non-blocking prop. Centre its rotated bounds and return the supporting top in cm."""
    mesh = u.load_asset(path)
    if not mesh:
        raise RuntimeError("Missing street prop " + path)
    extent = mesh.get_bounds().box_extent
    span = 2 * max(extent.x, extent.y, extent.z)
    if size <= 0 or span <= 0:
        raise ValueError("Invalid dimensions for " + path)
    scale = size / span
    target = u.Vector(x, y, floor)
    actor = actors.spawn_actor_from_object(mesh, target, u.Rotator(yaw=yaw, roll=roll, pitch=pitch))
    actor.set_actor_scale3d(u.Vector(scale, scale, scale))
    actor.static_mesh_component.set_collision_profile_name("NoCollision")
    actor.set_editor_property("tags", [*tags, u.Name("FBNoCol")])
    actor.set_folder_path("Town/" + folder)
    centre, half = actor.get_actor_bounds(False)
    actor.set_actor_location(actor.get_actor_location() + target - centre + u.Vector(0, 0, half.z), False, False)
    return floor + 2 * half.z
