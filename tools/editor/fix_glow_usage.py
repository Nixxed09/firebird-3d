# Runs in the headless editor. Marks our plain materials for use on skeletal meshes, so painted armour and gun
# parts are not drawn in the plain default material. Safe to run again. Every other setting is kept.
import unreal
for PATH in ("/Game/Firebird/Materials/M_FB_Glow", "/Game/Firebird/Materials/M_FB_Surface"):
    mat = unreal.load_asset(PATH)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    unreal.MaterialEditingLibrary.recompile_material(mat)
    saved = unreal.EditorAssetLibrary.save_asset(PATH, only_if_is_dirty=False)
    unreal.log("FB_PY %s skeletal=%s saved=%s" % (PATH, mat.get_editor_property("used_with_skeletal_mesh"), saved))
