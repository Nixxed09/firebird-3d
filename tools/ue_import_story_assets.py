"""Import all Firebird storytelling assets (60 voiced radio WAVs + 3 photoreal HUD portraits) in one UE pass."""
import glob
import os
import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RADIO_DEST = "/Game/Firebird/Audio/Radio"
RADIO_SRC = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()),
    "Firebird", "Audio", "Radio", "Source",
)
PORTRAIT_DEST = "/Game/Firebird/UI/Portraits"
PORTRAITS = [
    ("clara_marshal", os.path.join(ROOT, "art", "human-forge", "clara-marshal", "hero", "hud_portrait_256.png")),
    ("captain_vane",  os.path.join(ROOT, "art", "human-forge", "captain-vane",  "hero", "hud_portrait_256.png")),
    ("the_reckoner",  os.path.join(ROOT, "art", "human-forge", "the-reckoner",  "hero", "hud_portrait_256.png")),
]


def import_radio():
    files = sorted(glob.glob(os.path.join(RADIO_SRC, "radio_*.wav")))
    if not files:
        unreal.log_warning(f"FB_STORY_IMPORT no WAVs in {RADIO_SRC}")
        return 0, 0
    tasks = []
    for f in files:
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", f)
        t.set_editor_property("destination_path", RADIO_DEST)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("automated", True)
        t.set_editor_property("save", False)
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    ok = 0
    for f in files:
        name = os.path.splitext(os.path.basename(f))[0]
        path = f"{RADIO_DEST}/{name}"
        wave = unreal.EditorAssetLibrary.load_asset(path)
        if wave:
            wave.set_editor_property("looping", False)
            unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)
            ok += 1
        else:
            unreal.log_error(f"FB_STORY_IMPORT missing radio asset: {path}")
    return ok, len(files)


def import_portraits():
    tasks = []
    expected = []
    for speaker_id, src in PORTRAITS:
        if not os.path.isfile(src):
            unreal.log_warning(f"FB_STORY_IMPORT missing portrait png: {src}")
            continue
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", src)
        t.set_editor_property("destination_path", PORTRAIT_DEST)
        t.set_editor_property("destination_name", f"T_Portrait_{speaker_id}")
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("automated", True)
        t.set_editor_property("save", False)
        tasks.append(t)
        expected.append(speaker_id)
    if tasks:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    ok = 0
    for speaker_id in expected:
        path = f"{PORTRAIT_DEST}/T_Portrait_{speaker_id}"
        tex = unreal.EditorAssetLibrary.load_asset(path)
        if tex:
            tc_ui = getattr(unreal.TextureCompressionSettings, "TC_USER_INTERFACE_2D",
                            getattr(unreal.TextureCompressionSettings, "TC_EDITOR_ICON", unreal.TextureCompressionSettings.TC_DEFAULT))
            tex.set_editor_property("compression_settings", tc_ui)
            lg_ui = getattr(unreal.TextureGroup, "TEXTUREGROUP_UI", None)
            if lg_ui is not None:
                tex.set_editor_property("lod_group", lg_ui)
            tex.set_editor_property("srgb", True)
            unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)
            ok += 1
        else:
            unreal.log_error(f"FB_STORY_IMPORT missing portrait asset: {path}")
    return ok, len(expected)


def main():
    r_ok, r_tot = import_radio()
    p_ok, p_tot = import_portraits()
    unreal.log(f"FB_STORY_IMPORT radio={r_ok}/{r_tot} portraits={p_ok}/{p_tot}")


if __name__ == "__main__":
    main()
