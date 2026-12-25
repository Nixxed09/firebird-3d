r"""FIREBIRD & GamesOS Tier-1 AAA Material & Nanite Import Helper (UE 5.8).

Shared by every Old-World monument importer (`import_<slug>_kit.py` and `kit_compile.py`):
  1. `make_weathered_pbr_mat(...)`:
     Builds a PBR material with mandatory `SAMPLERTYPE_MASKS` on ORM PLUS a world-space
     macro-weathering shader graph (`WorldPosition -> Noise -> Lerp`) that subtly modulates
     albedo (0.87..1.05) and roughness (0.90..1.14) across meters of world space.
     Eliminates uniform CG tiling across repeating stone bays, domes, and marble floors!
  2. `enable_nanite(static_mesh)`:
     Enables UE 5.8 Nanite virtualized geometry on imported architectural static meshes so
     high-detail sculpted moldings, capitals, and Tier-2 100k-tri hero swaps stream cleanly
     at 60 FPS without LOD popping.
"""
import unreal as u


def enable_nanite(static_mesh, enable: bool = True) -> bool:
    """Enable UE 5.8 Nanite on a StaticMesh safely across UE 5.x Python APIs."""
    if not static_mesh or not enable:
        return False
    try:
        ns = static_mesh.get_editor_property("nanite_settings")
        if ns is not None:
            ns.enabled = True
            static_mesh.set_editor_property("nanite_settings", ns)
            return True
    except Exception:
        pass
    try:
        sub = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
        ns = sub.get_nanite_settings(static_mesh)
        ns.enabled = True
        sub.set_nanite_settings(static_mesh, ns, apply_changes=True)
        return True
    except Exception:
        return False


def make_weathered_pbr_mat(
    mat_dir: str,
    mat_name: str,
    t_col,
    t_nrm,
    t_orm,
    two_sided: bool = False,
    weather_strength: float = 0.11,
    noise_scale: float = 0.0024,
):
    """Create a UE 5.8 PBR material with world-space macro stone weathering breakup."""
    asset_tools = u.AssetToolsHelpers.get_asset_tools()
    mel = u.MaterialEditingLibrary
    eal = u.EditorAssetLibrary

    full = f"{mat_dir}/{mat_name}"
    if eal.does_asset_exist(full):
        eal.delete_asset(full)
    mat = asset_tools.create_asset(mat_name, mat_dir, u.Material, u.MaterialFactoryNew())
    if two_sided:
        mat.set_editor_property("two_sided", True)

    # BaseColor sample
    s_col = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -680, -280)
    s_col.texture = t_col

    # Normal sample
    s_nrm = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, 40)
    s_nrm.texture = t_nrm
    s_nrm.sampler_type = u.MaterialSamplerType.SAMPLERTYPE_NORMAL
    mel.connect_material_property(s_nrm, "RGB", u.MaterialProperty.MP_NORMAL)

    # ORM Masks sample (mandatory SAMPLERTYPE_MASKS!)
    s_orm = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -680, 280)
    s_orm.texture = t_orm
    s_orm.sampler_type = u.MaterialSamplerType.SAMPLERTYPE_MASKS
    mel.connect_material_property(s_orm, "R", u.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(s_orm, "B", u.MaterialProperty.MP_METALLIC)

    # World-space macro weathering modulation (breaks up repeating bay tiling cleanly!)
    if weather_strength > 0.001:
        def make_const(val: float, x: int, y: int):
            c = mel.create_material_expression(mat, u.MaterialExpressionConstant, x, y)
            c.r = float(val)
            return c

        wp = mel.create_material_expression(mat, u.MaterialExpressionWorldPosition, -980, -40)
        noise = mel.create_material_expression(mat, u.MaterialExpressionNoise, -760, -40)
        try:
            noise.set_editor_property("scale", float(noise_scale))
            noise.set_editor_property("levels", 3)
            noise.set_editor_property("output_min", 0.0)
            noise.set_editor_property("output_max", 1.0)
        except Exception:
            pass
        mel.connect_material_expressions(wp, "", noise, "Position")

        # Albedo macro tint multiplier: [1 - strength, 1 + 0.45 * strength]
        c_col_a = make_const(max(0.75, 1.0 - float(weather_strength)), -620, -200)
        c_col_b = make_const(min(1.08, 1.0 + 0.45 * float(weather_strength)), -620, -130)
        lerp_col = mel.create_material_expression(mat, u.MaterialExpressionLinearInterpolate, -440, -160)
        mel.connect_material_expressions(c_col_a, "", lerp_col, "A")
        mel.connect_material_expressions(c_col_b, "", lerp_col, "B")
        mel.connect_material_expressions(noise, "", lerp_col, "Alpha")

        mul_col = mel.create_material_expression(mat, u.MaterialExpressionMultiply, -240, -240)
        mel.connect_material_expressions(s_col, "RGB", mul_col, "A")
        mel.connect_material_expressions(lerp_col, "", mul_col, "B")
        mel.connect_material_property(mul_col, "", u.MaterialProperty.MP_BASE_COLOR)

        # Roughness macro variation: weathered patches slightly rougher, worn patches slightly smoother
        c_r_a = make_const(1.0 + float(weather_strength) * 1.1, -620, 170)
        c_r_b = make_const(max(0.84, 1.0 - float(weather_strength) * 0.7), -620, 230)
        lerp_r = mel.create_material_expression(mat, u.MaterialExpressionLinearInterpolate, -440, 210)
        mel.connect_material_expressions(c_r_a, "", lerp_r, "A")
        mel.connect_material_expressions(c_r_b, "", lerp_r, "B")
        mel.connect_material_expressions(noise, "", lerp_r, "Alpha")

        mul_r = mel.create_material_expression(mat, u.MaterialExpressionMultiply, -280, 260)
        mel.connect_material_expressions(s_orm, "G", mul_r, "A")
        mel.connect_material_expressions(lerp_r, "", mul_r, "B")

        c_min = make_const(0.12, -260, 360)
        c_max = make_const(0.96, -260, 420)
        clamp_r = mel.create_material_expression(mat, u.MaterialExpressionClamp, -120, 280)
        mel.connect_material_expressions(mul_r, "", clamp_r, "")
        mel.connect_material_expressions(c_min, "", clamp_r, "Min")
        mel.connect_material_expressions(c_max, "", clamp_r, "Max")
        mel.connect_material_property(clamp_r, "", u.MaterialProperty.MP_ROUGHNESS)
    else:
        mel.connect_material_property(s_col, "RGB", u.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(s_orm, "G", u.MaterialProperty.MP_ROUGHNESS)

    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat
