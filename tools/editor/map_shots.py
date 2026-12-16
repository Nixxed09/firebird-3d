# Pictures of saved maps without opening the editor window. Run through tools/ue-town.ps1.
#   FB_MAPS   map names, comma separated      FB_SHOTS  x,y,z,yaw,pitch;...      FB_OUT  folder
import os
import unreal as u

levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
shots = [tuple(float(v) for v in s.split(",")) for s in os.environ["FB_SHOTS"].split(";")]
jobs = [(m, i, s) for m in os.environ["FB_MAPS"].split(",") for i, s in enumerate(shots)]
now = {"rest": 0, "map": None, "cam": None, "task": None, "ticks": 0, "warm": 0}


def tick(_):
    if now["task"] and not now["task"].is_task_done():
        return
    if now["task"]:
        now.update(task=None, rest=25)                          # the picture is written a little after it says so
    if now["rest"]:
        now["rest"] -= 1
        return
    if not jobs:
        u.unregister_slate_post_tick_callback(handle)
        u.log("FB_SHOTS DONE")
        u.SystemLibrary.quit_editor()
        return
    name, i, s = jobs[0]
    if now["map"] != name:
        levels.load_level("/Game/Firebird/Maps/" + name)
        levels.editor_set_viewport_realtime(True)
        levels.editor_set_game_view(True)
        for a in actors.get_all_level_actors():
            if isinstance(a, u.NiagaraActor):
                a.niagara_component.reset_system()
        now.update(map=name, cam=None, ticks=0, warm=260)       # fire, sky and textures need time to arrive
    if not now["cam"]:
        now["cam"] = actors.spawn_actor_from_class(u.CameraActor, u.Vector(), u.Rotator())
        now["cam"].camera_component.set_field_of_view(90)
    now["cam"].set_actor_location_and_rotation(u.Vector(*s[:3]), u.Rotator(yaw=s[3], pitch=s[4], roll=0), False, True)
    levels.pilot_level_actor(now["cam"])
    now["ticks"] += 1
    if now["ticks"] >= now["warm"]:
        now.update(ticks=0, warm=80)
        jobs.pop(0)
        now["task"] = u.AutomationLibrary.take_high_res_screenshot(1600, 900, "%s/%s_%d.png" % (os.environ["FB_OUT"], name, i), now["cam"])


handle = u.register_slate_post_tick_callback(tick)
