# Runs in the headless editor. Marks M_FB_Glow for use on skeletal meshes, so the glowing parts of the
# aether guns are not drawn in the plain default material. Safe to run again. Every other setting is kept.
import unreal
PATH = "/Game/Firebird/Materials/M_FB_Glow"
mat = unreal.load_asset(PATH)
mat.set_editor_property("used_with_skeletal_mesh", True)
unreal.MaterialEditingLibrary.recompile_material(mat)
saved = unreal.EditorAssetLibrary.save_asset(PATH, only_if_is_dirty=False)
unreal.log("FB_PY glow usage skeletal=%s saved=%s" % (mat.get_editor_property("used_with_skeletal_mesh"), saved))
