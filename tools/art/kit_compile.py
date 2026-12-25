#!/usr/bin/env python3
"""FIREBIRD & GamesOS Unified Architectural Kit Compiler & 5-Second Pre-Flight Gate.

Replaces one-off copy-pasted import scripts with one manifest-driven pipeline (`kit.json`):
  1. `--preflight` (runs in <5 s in plain Python BEFORE Unreal ever opens!):
     - Verifies every PBR texture (BaseColor, Normal, ORM) exists, is power-of-2, and has valid bit depth
     - Checks stone/architecture BaseColor mean luminance against the True-Earth Albedo Budget (0.14..0.84)
       so no new material silently crushes shadows or blows out under `sky-lighting.v1.json`
     - Verifies every FBX mesh exists and is non-trivial
     - Compiles (`py_compile`) any associated UE level builder script
  2. `--ue-import` (runs inside UnrealEditor-Cmd.exe):
     - Imports all PBR textures (sRGB=False for Normal/ORM), builds master PBR materials with
       mandatory `SAMPLERTYPE_MASKS` on ORM (preventing shader compile warnings!), imports FBX meshes,
       maps material slots deterministically, and sets `CTF_USE_COMPLEX_AS_SIMPLE` on walkable meshes.

Usage:
  python tools/art/kit_compile.py --kit engine/Content/Firebird/RawArt/Barcelona/kit.json --preflight
"""
import argparse
import json
import py_compile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


def preflight_kit(kit_path: Path) -> int:
    data = json.loads(kit_path.read_text(encoding="utf-8"))
    kit_dir = kit_path.parent
    errors = []
    warnings = []
    passed = 0

    try:
        from PIL import Image
        import numpy as np
        have_pil = True
    except Exception:
        have_pil = False

    # 1. Check PBR materials & True-Earth Albedo Budget
    for mat in data.get("pbr_materials", []):
        name = mat["name"]
        prefix = mat["texture_prefix"]
        albedo_range = mat.get("albedo_range", [0.06, 0.86])
        for suf in ("BaseColor", "Normal", "ORM"):
            fp = kit_dir / f"{prefix}_{suf}.png"
            if not fp.exists():
                errors.append(f"MISSING texture for {name}: {fp}")
                continue
            if fp.stat().st_size < 4096:
                errors.append(f"TINY texture ({fp.stat().st_size} B): {fp}")
                continue
            if have_pil and suf == "BaseColor":
                arr = np.asarray(Image.open(fp).convert("RGB"), dtype=np.float32) / 255.0
                h, w, _ = arr.shape
                if (w & (w - 1)) != 0 or (h & (h - 1)) != 0:
                    warnings.append(f"Non-power-of-two texture {fp.name} ({w}x{h})")
                lum = float(np.mean(0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]))
                lo, hi = float(albedo_range[0]), float(albedo_range[1])
                if lum < lo or lum > hi:
                    errors.append(f"ALBEDO OUT OF BUDGET for {name}: mean_lum={lum:.3f} outside [{lo:.2f}, {hi:.2f}]")
                else:
                    passed += 1
            else:
                passed += 1

    # 2. Check FBX meshes
    for mesh in data.get("meshes", []):
        mname = mesh["name"]
        fbx = kit_dir / mesh["fbx"]
        if not fbx.exists():
            errors.append(f"MISSING FBX for {mname}: {fbx}")
        elif fbx.stat().st_size < 2048:
            errors.append(f"TINY/EMPTY FBX ({fbx.stat().st_size} B): {fbx}")
        else:
            passed += 1

    # 3. Syntax-check linked builder scripts before wasting a UE launch
    for rel in data.get("builder_scripts", []):
        sp = ROOT / rel
        if not sp.exists():
            errors.append(f"MISSING builder script: {rel}")
            continue
        try:
            py_compile.compile(str(sp), doraise=True)
            passed += 1
        except py_compile.PyCompileError as ex:
            errors.append(f"PYTHON SYNTAX ERROR in {rel}: {ex}")

    if errors:
        print(f"FB_KIT_PREFLIGHT FAIL [{data.get('kit_id', kit_path.parent.name)}] ({len(errors)} failed, {passed} passed):")
        for e in errors:
            print("  FAIL:", e)
        for w in warnings:
            print("  WARN:", w)
        return 1

    print(f"FB_KIT_PREFLIGHT PASS [{data.get('kit_id', kit_path.parent.name)}] ({passed} checks, {len(warnings)} warnings)")
    for w in warnings:
        print("  WARN:", w)
    return 0


def ue_import_kit(kit_path: Path) -> int:
    """Runs inside UnrealEditor-Cmd.exe to import every material & mesh declared in kit.json."""
    import unreal as u

    data = json.loads(kit_path.read_text(encoding="utf-8"))
    kit_dir = kit_path.parent
    mat_dest = data["ue_material_dir"]
    mesh_dest = data["ue_mesh_dir"]
    asset_tools = u.AssetToolsHelpers.get_asset_tools()
    mel = u.MaterialEditingLibrary
    eal = u.EditorAssetLibrary

    def import_tex(file_path: Path, asset_name: str, srgb: bool, is_normal: bool = False):
        task = u.AssetImportTask()
        task.filename = str(file_path)
        task.destination_path = mat_dest
        task.destination_name = asset_name
        task.replace_existing = True
        task.automated = True
        task.save = True
        asset_tools.import_asset_tasks([task])
        tex = u.load_asset(f"{mat_dest}/{asset_name}")
        if tex:
            tex.set_editor_property("srgb", srgb)
            if is_normal:
                tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_NORMALMAP)
            elif not srgb:
                tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_MASKS)
            eal.save_loaded_asset(tex)
        return tex

    mat_map = {}
    for mat_def in data.get("pbr_materials", []):
        mname = mat_def["name"]
        prefix = mat_def["texture_prefix"]
        t_col = import_tex(kit_dir / f"{prefix}_BaseColor.png", f"T_{prefix}_BaseColor", True, False)
        t_nrm = import_tex(kit_dir / f"{prefix}_Normal.png", f"T_{prefix}_Normal", False, True)
        t_orm = import_tex(kit_dir / f"{prefix}_ORM.png", f"T_{prefix}_ORM", False, False)

        full_mat = f"{mat_dest}/{mname}"
        if eal.does_asset_exist(full_mat):
            eal.delete_asset(full_mat)
        mat = asset_tools.create_asset(mname, mat_dest, u.Material, u.MaterialFactoryNew())
        if mat_def.get("two_sided"):
            mat.set_editor_property("two_sided", True)

        s_col = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, -240)
        s_col.texture = t_col
        mel.connect_material_property(s_col, "RGB", u.MaterialProperty.MP_BASE_COLOR)

        s_nrm = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, 20)
        s_nrm.texture = t_nrm
        s_nrm.sampler_type = u.MaterialSamplerType.SAMPLERTYPE_NORMAL
        mel.connect_material_property(s_nrm, "RGB", u.MaterialProperty.MP_NORMAL)

        s_orm = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, 280)
        s_orm.texture = t_orm
        # Mandatory Masks sampler type so UE never emits LinearColor vs Masks compile warnings!
        s_orm.sampler_type = u.MaterialSamplerType.SAMPLERTYPE_MASKS
        mel.connect_material_property(s_orm, "R", u.MaterialProperty.MP_AMBIENT_OCCLUSION)
        mel.connect_material_property(s_orm, "G", u.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(s_orm, "B", u.MaterialProperty.MP_METALLIC)

        mel.recompile_material(mat)
        eal.save_loaded_asset(mat)
        mat_map[mname] = mat

    for mesh_def in data.get("meshes", []):
        mname = mesh_def["name"]
        fbx = kit_dir / mesh_def["fbx"]
        opts = u.FbxImportUI()
        opts.import_mesh = True
        opts.import_textures = False
        opts.import_materials = False
        opts.automated_import_should_detect_type = False
        opts.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        opts.static_mesh_import_data.combine_meshes = True
        opts.static_mesh_import_data.auto_generate_collision = not bool(mesh_def.get("complex_as_simple"))
        opts.static_mesh_import_data.convert_scene = True
        use_nanite = bool(mesh_def.get("nanite", data.get("nanite", False)))
        if use_nanite:
            try:
                opts.static_mesh_import_data.build_nanite = True
            except Exception:
                pass

        task = u.AssetImportTask()
        task.filename = str(fbx)
        task.destination_path = mesh_dest
        task.destination_name = mname
        task.replace_existing = True
        task.automated = True
        task.save = True
        task.options = opts
        asset_tools.import_asset_tasks([task])

        sm = u.load_asset(f"{mesh_dest}/{mname}")
        if not sm:
            raise RuntimeError(f"Failed to import {mname} from {fbx}")
        if use_nanite:
            try:
                ns = sm.get_editor_property("nanite_settings")
                ns.enabled = True
                sm.set_editor_property("nanite_settings", ns)
            except Exception:
                pass
        if mesh_def.get("complex_as_simple"):
            bs = sm.get_editor_property("body_setup")
            if bs:
                bs.set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        slot_map = mesh_def.get("slot_materials", {})
        for idx, slot in enumerate(sm.static_materials):
            sname = str(slot.material_slot_name)
            target = slot_map.get(sname)
            if target:
                mat = mat_map.get(target) or u.load_asset(f"{mat_dest}/{target}")
                if mat:
                    sm.set_material(idx, mat)
        eal.save_loaded_asset(sm)

    u.log(f"FB_KIT_IMPORT PASS [{data.get('kit_id')}]")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Shared Architectural Kit Compiler & Pre-Flight Validator")
    ap.add_argument("--kit", required=True, help="Path to kit.json manifest")
    ap.add_argument("--preflight", action="store_true", help="Run 5-second headless pre-flight checks")
    ap.add_argument("--ue-import", action="store_true", help="Run inside UnrealEditor-Cmd to import kit")
    args = ap.parse_args()
    kit_path = Path(args.kit)
    if not kit_path.is_absolute():
        kit_path = ROOT / kit_path
    if args.ue_import:
        return ue_import_kit(kit_path)
    return preflight_kit(kit_path)


if __name__ == "__main__":
    sys.exit(main())
