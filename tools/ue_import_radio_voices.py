"""Import all Firebird voiced radio WAVs into /Game/Firebird/Audio/Radio/.

Run inside UnrealEditor-Cmd.exe:
  UnrealEditor-Cmd.exe engine/Firebird.uproject -ExecutePythonScript=tools/ue_import_radio_voices.py -unattended -nop4 -nosplash -NullRHI
"""
import glob
import os
import unreal

DEST = "/Game/Firebird/Audio/Radio"
SRC_DIR = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()),
    "Firebird", "Audio", "Radio", "Source",
)


def main():
    files = sorted(glob.glob(os.path.join(SRC_DIR, "radio_*.wav")))
    if not files:
        unreal.log_warning(f"FB_RADIO_IMPORT no WAVs found in {SRC_DIR}")
        return
    missing = [f for f in files if not unreal.EditorAssetLibrary.does_asset_exist(f"{DEST}/{os.path.splitext(os.path.basename(f))[0]}")]
    target = missing if missing else files
    tasks = []
    for f in target:
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", f)
        t.set_editor_property("destination_path", DEST)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("automated", True)
        t.set_editor_property("save", False)
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)

    count = 0
    for f in target:
        name = os.path.splitext(os.path.basename(f))[0]
        path = f"{DEST}/{name}"
        wave = unreal.EditorAssetLibrary.load_asset(path)
        if not wave:
            unreal.log_error(f"FB_RADIO_IMPORT missing after import: {path}")
            continue
        wave.set_editor_property("looping", False)
        unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)
        count += 1
    unreal.log(f"FB_RADIO_IMPORT imported {count} of {len(target)} (total_src={len(files)}) into {DEST}")


if __name__ == "__main__":
    main()
