"""Import Firebird 256x256 character radio HUD portraits into /Game/Firebird/UI/Portraits/.

Run inside UnrealEditor-Cmd.exe (when the Unreal slot is free):
  UnrealEditor-Cmd.exe engine/Firebird.uproject -run=pythonscript -script=tools/ue_import_portraits.py -unattended -nop4 -nosplash
"""
import os
import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PORTRAITS = [
    ("clara_marshal", os.path.join(ROOT, "art", "human-forge", "clara-marshal", "hero", "hud_portrait_256.png")),
    ("captain_vane",  os.path.join(ROOT, "art", "human-forge", "captain-vane",  "hero", "hud_portrait_256.png")),
    ("the_reckoner",  os.path.join(ROOT, "art", "human-forge", "the-reckoner",  "hero", "hud_portrait_256.png")),
    ("elder_lin",     os.path.join(ROOT, "art", "human-forge", "elder-lin",     "hero", "hud_portrait_256.png")),
    ("riley",         os.path.join(ROOT, "art", "human-forge", "riley",         "hero", "hud_portrait_256.png")),
    ("odo",           os.path.join(ROOT, "art", "human-forge", "bellwright-odo","hero", "hud_portrait_256.png")),
    ("harbor_master", os.path.join(ROOT, "art", "human-forge", "harbor-master", "hero", "hud_portrait_256.png")),
    ("phoenix",       os.path.join(ROOT, "art", "human-forge", "phoenix",       "hero", "hud_portrait_256.png")),
]
DEST_PATH = "/Game/Firebird/UI/Portraits"


def main():
    tasks = []
    for speaker_id, src in PORTRAITS:
        if not os.path.isfile(src):
            unreal.log_warning(f"[FB_PORTRAIT] Missing {src}")
            continue
        task = unreal.AssetImportTask()
        task.filename = src
        task.destination_path = DEST_PATH
        task.destination_name = f"T_Portrait_{speaker_id}"
        task.replace_existing = True
        task.automated = True
        task.save = True
        tasks.append(task)
    if not tasks:
        unreal.log_warning("[FB_PORTRAIT] No portrait PNGs found to import.")
        return
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for speaker_id, _ in PORTRAITS:
        asset_path = f"{DEST_PATH}/T_Portrait_{speaker_id}"
        tex = unreal.EditorAssetLibrary.load_asset(asset_path)
        if tex:
            tc_ui = getattr(unreal.TextureCompressionSettings, "TC_USER_INTERFACE_2D",
                            getattr(unreal.TextureCompressionSettings, "TC_EDITOR_ICON", unreal.TextureCompressionSettings.TC_DEFAULT))
            tex.set_editor_property("compression_settings", tc_ui)
            lg_ui = getattr(unreal.TextureGroup, "TEXTUREGROUP_UI", None)
            if lg_ui is not None:
                tex.set_editor_property("lod_group", lg_ui)
            tex.set_editor_property("srgb", True)
            unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
            unreal.log(f"[FB_PORTRAIT] Imported & saved {asset_path}")


if __name__ == "__main__":
    main()
