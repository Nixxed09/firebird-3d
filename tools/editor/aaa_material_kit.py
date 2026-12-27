r"""FIREBIRD & GamesOS Tier-1 & Tier-2 AAA Material & Nanite Import Helper (UE 5.8).

Shared by every Old-World monument importer (`import_<slug>_kit.py` and `kit_compile.py`):
  1. `make_weathered_pbr_mat(...)` (Tier 1):
     World-space macro stone patina & roughness modulation + mandatory `SAMPLERTYPE_MASKS`.
  2. `make_tier2_photoreal_mat(...)` (Tier 2):
     Full 2K/4K photographic PBR + world-space macro weathering + **Base-of-Wall Ground Dampness
     Height Gradient (`WorldPosition.Z`)** + optional **Reflective Rainwater Puddles** (`Roughness -> 0.06`
     with subtle damp stone darkening)! Eliminates sterile CG seams and flat floors completely.
  3. `make_foliage_masked_mat(...)` (Tier 2):
     Clean `BLEND_Masked` two-sided botanical alpha-cutout material for climbing ivy & branching trees.
  4. `enable_nanite(static_mesh)`:
     Enables UE 5.8 Nanite virtualized geometry on high-poly sculpted architectural meshes.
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
    """Tier-1 PBR material with world-space macro stone weathering breakup."""
    return make_tier2_photoreal_mat(
        mat_dir=mat_dir,
        mat_name=mat_name,
        t_col=t_col,
        t_nrm=t_nrm,
        t_orm=t_orm,
        two_sided=two_sided,
        weather_strength=weather_strength,
        noise_scale=noise_scale,
        ground_damp_z=None,
        puddle_strength=0.0,
    )


def make_tier2_photoreal_mat(
    mat_dir: str,
    mat_name: str,
    t_col,
    t_nrm,
    t_orm,
    two_sided: bool = False,
    weather_strength: float = 0.12,
    noise_scale: float = 0.0024,
    ground_damp_z=None,
    ground_damp_height: float = 115.0,
    ground_damp_darken: float = 0.64,
    puddle_strength: float = 0.0,
):
    """Tier-2 Photoreal Master PBR: 2K photo maps + world macro patina + base-of-wall dampness + rainwater puddles."""
    asset_tools = u.AssetToolsHelpers.get_asset_tools()
    mel = u.MaterialEditingLibrary
    eal = u.EditorAssetLibrary

    full = f"{mat_dir}/{mat_name}"
    if eal.does_asset_exist(full):
        eal.delete_asset(full)
    mat = asset_tools.create_asset(mat_name, mat_dir, u.Material, u.MaterialFactoryNew())
    if two_sided:
        mat.set_editor_property("two_sided", True)

    def make_const(val: float, x: int, y: int):
        c = mel.create_material_expression(mat, u.MaterialExpressionConstant, x, y)
        c.r = float(val)
        return c

    # 1. Core Photographic Texture Samples
    s_col = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -980, -360)
    s_col.texture = t_col

    s_nrm = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -680, 60)
    s_nrm.texture = t_nrm
    s_nrm.sampler_type = u.MaterialSamplerType.SAMPLERTYPE_NORMAL

    s_orm = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -980, 340)
    s_orm.texture = t_orm
    s_orm.sampler_type = u.MaterialSamplerType.SAMPLERTYPE_MASKS
    mel.connect_material_property(s_orm, "R", u.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(s_orm, "B", u.MaterialProperty.MP_METALLIC)

    wp = mel.create_material_expression(mat, u.MaterialExpressionWorldPosition, -1260, -40)

    col_out = (s_col, "RGB")
    rough_out = (s_orm, "G")
    nrm_out = (s_nrm, "RGB")

    # 2. World-space Macro Weathering Patina
    if weather_strength > 0.001:
        noise = mel.create_material_expression(mat, u.MaterialExpressionNoise, -1000, -80)
        try:
            noise.set_editor_property("scale", float(noise_scale))
            noise.set_editor_property("levels", 3)
            noise.set_editor_property("output_min", 0.0)
            noise.set_editor_property("output_max", 1.0)
        except Exception:
            pass
        mel.connect_material_expressions(wp, "", noise, "Position")

        c_a = make_const(max(0.76, 1.0 - float(weather_strength)), -860, -240)
        c_b = make_const(min(1.08, 1.0 + 0.45 * float(weather_strength)), -860, -180)
        lerp_c = mel.create_material_expression(mat, u.MaterialExpressionLinearInterpolate, -700, -210)
        mel.connect_material_expressions(c_a, "", lerp_c, "A")
        mel.connect_material_expressions(c_b, "", lerp_c, "B")
        mel.connect_material_expressions(noise, "", lerp_c, "Alpha")

        mul_c = mel.create_material_expression(mat, u.MaterialExpressionMultiply, -520, -300)
        mel.connect_material_expressions(col_out[0], col_out[1], mul_c, "A")
        mel.connect_material_expressions(lerp_c, "", mul_c, "B")
        col_out = (mul_c, "")

        c_ra = make_const(1.0 + float(weather_strength) * 1.05, -860, 220)
        c_rb = make_const(max(0.84, 1.0 - float(weather_strength) * 0.70), -860, 280)
        lerp_r = mel.create_material_expression(mat, u.MaterialExpressionLinearInterpolate, -700, 250)
        mel.connect_material_expressions(c_ra, "", lerp_r, "A")
        mel.connect_material_expressions(c_rb, "", lerp_r, "B")
        mel.connect_material_expressions(noise, "", lerp_r, "Alpha")

        mul_r = mel.create_material_expression(mat, u.MaterialExpressionMultiply, -520, 310)
        mel.connect_material_expressions(rough_out[0], rough_out[1], mul_r, "A")
        mel.connect_material_expressions(lerp_r, "", mul_r, "B")
        rough_out = (mul_r, "")

    # 3. Base-of-Wall Ground Dampness & Moss/Grime Height Gradient (roots walls physically into floors!)
    if ground_damp_z is not None:
        mask_z = mel.create_material_expression(mat, u.MaterialExpressionComponentMask, -1020, -560)
        mask_z.set_editor_property("r", False)
        mask_z.set_editor_property("g", False)
        mask_z.set_editor_property("b", True)
        mel.connect_material_expressions(wp, "", mask_z, "")

        c_gz = make_const(float(ground_damp_z), -1020, -480)
        sub_z = mel.create_material_expression(mat, u.MaterialExpressionSubtract, -860, -540)
        mel.connect_material_expressions(mask_z, "", sub_z, "A")
        mel.connect_material_expressions(c_gz, "", sub_z, "B")

        c_gh = make_const(max(10.0, float(ground_damp_height)), -860, -460)
        div_z = mel.create_material_expression(mat, u.MaterialExpressionDivide, -700, -520)
        mel.connect_material_expressions(sub_z, "", div_z, "A")
        mel.connect_material_expressions(c_gh, "", div_z, "B")

        # Clamp to [0..1]: 0 right at floor seam (damp & darkened), 1 above ground_damp_height (dry stone)
        c_0 = make_const(0.0, -700, -440)
        c_1 = make_const(1.0, -700, -390)
        cl_z = mel.create_material_expression(mat, u.MaterialExpressionClamp, -540, -500)
        mel.connect_material_expressions(div_z, "", cl_z, "")
        mel.connect_material_expressions(c_0, "", cl_z, "Min")
        mel.connect_material_expressions(c_1, "", cl_z, "Max")

        c_dk = make_const(float(ground_damp_darken), -540, -420)
        c_dry = make_const(1.0, -540, -360)
        lerp_dk = mel.create_material_expression(mat, u.MaterialExpressionLinearInterpolate, -380, -440)
        mel.connect_material_expressions(c_dk, "", lerp_dk, "A")
        mel.connect_material_expressions(c_dry, "", lerp_dk, "B")
        mel.connect_material_expressions(cl_z, "", lerp_dk, "Alpha")

        mul_dk = mel.create_material_expression(mat, u.MaterialExpressionMultiply, -240, -320)
        mel.connect_material_expressions(col_out[0], col_out[1], mul_dk, "A")
        mel.connect_material_expressions(lerp_dk, "", mul_dk, "B")
        col_out = (mul_dk, "")

    # 4. World-Space Reflective Rainwater Puddles (glossy wet patches catching real Lumen sky & candle reflections!)
    if puddle_strength > 0.01:
        p_noise = mel.create_material_expression(mat, u.MaterialExpressionNoise, -980, 560)
        try:
            p_noise.set_editor_property("scale", 0.0018)
            p_noise.set_editor_property("levels", 3)
            p_noise.set_editor_property("output_min", 0.0)
            p_noise.set_editor_property("output_max", 1.0)
        except Exception:
            pass
        mel.connect_material_expressions(wp, "", p_noise, "Position")

        # Contrast puddle mask: subtract threshold, multiply steepness, clamp [0..puddle_strength]
        c_thr = make_const(0.54, -840, 620)
        sub_p = mel.create_material_expression(mat, u.MaterialExpressionSubtract, -700, 560)
        mel.connect_material_expressions(p_noise, "", sub_p, "A")
        mel.connect_material_expressions(c_thr, "", sub_p, "B")

        c_stp = make_const(5.5, -700, 640)
        mul_p = mel.create_material_expression(mat, u.MaterialExpressionMultiply, -560, 560)
        mel.connect_material_expressions(sub_p, "", mul_p, "A")
        mel.connect_material_expressions(c_stp, "", mul_p, "B")

        c_p0 = make_const(0.0, -560, 640)
        c_p1 = make_const(min(1.0, float(puddle_strength)), -560, 700)
        p_mask = mel.create_material_expression(mat, u.MaterialExpressionClamp, -420, 580)
        mel.connect_material_expressions(mul_p, "", p_mask, "")
        mel.connect_material_expressions(c_p0, "", p_mask, "Min")
        mel.connect_material_expressions(c_p1, "", p_mask, "Max")

        # Darken wet stone slightly inside puddles (0.68x albedo)
        c_wet_d = make_const(0.68, -420, -180)
        mul_wc = mel.create_material_expression(mat, u.MaterialExpressionMultiply, -280, -180)
        mel.connect_material_expressions(col_out[0], col_out[1], mul_wc, "A")
        mel.connect_material_expressions(c_wet_d, "", mul_wc, "B")

        lerp_wc = mel.create_material_expression(mat, u.MaterialExpressionLinearInterpolate, -140, -240)
        mel.connect_material_expressions(col_out[0], col_out[1], lerp_wc, "A")
        mel.connect_material_expressions(mul_wc, "", lerp_wc, "B")
        mel.connect_material_expressions(p_mask, "", lerp_wc, "Alpha")
        col_out = (lerp_wc, "")

        # Drop puddle roughness to mirror-wet 0.06!
        c_wet_r = make_const(0.06, -340, 440)
        lerp_wr = mel.create_material_expression(mat, u.MaterialExpressionLinearInterpolate, -200, 340)
        mel.connect_material_expressions(rough_out[0], rough_out[1], lerp_wr, "A")
        mel.connect_material_expressions(c_wet_r, "", lerp_wr, "B")
        mel.connect_material_expressions(p_mask, "", lerp_wr, "Alpha")
        rough_out = (lerp_wr, "")

        # Flatten normal smoothly to flat standing water (0, 0, 1) inside puddles!
        flat_n = mel.create_material_expression(mat, u.MaterialExpressionConstant3Vector, -420, 140)
        flat_n.constant = u.LinearColor(0.0, 0.0, 1.0, 1.0)
        lerp_wn = mel.create_material_expression(mat, u.MaterialExpressionLinearInterpolate, -200, 80)
        mel.connect_material_expressions(nrm_out[0], nrm_out[1], lerp_wn, "A")
        mel.connect_material_expressions(flat_n, "", lerp_wn, "B")
        mel.connect_material_expressions(p_mask, "", lerp_wn, "Alpha")
        nrm_out = (lerp_wn, "")

    # Final roughness clamp + connect all channels
    c_rmin = make_const(0.05, -180, 440)
    c_rmax = make_const(0.96, -180, 500)
    clamp_r = mel.create_material_expression(mat, u.MaterialExpressionClamp, -60, 320)
    mel.connect_material_expressions(rough_out[0], rough_out[1], clamp_r, "")
    mel.connect_material_expressions(c_rmin, "", clamp_r, "Min")
    mel.connect_material_expressions(c_rmax, "", clamp_r, "Max")

    mel.connect_material_property(col_out[0], col_out[1], u.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(nrm_out[0], nrm_out[1], u.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(clamp_r, "", u.MaterialProperty.MP_ROUGHNESS)

    mel.set_material_usage(mat, u.MaterialUsage.MATUSAGE_NANITE)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


def make_foliage_masked_mat(mat_dir: str, mat_name: str, t_col_rgba, t_nrm, t_orm):
    """Tier-2 Two-Sided Alpha-Cutout Botanical Foliage Material (climbing ivy & tree leaf cards)."""
    asset_tools = u.AssetToolsHelpers.get_asset_tools()
    mel = u.MaterialEditingLibrary
    eal = u.EditorAssetLibrary

    full = f"{mat_dir}/{mat_name}"
    if eal.does_asset_exist(full):
        eal.delete_asset(full)
    mat = asset_tools.create_asset(mat_name, mat_dir, u.Material, u.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", u.BlendMode.BLEND_MASKED)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("opacity_mask_clip_value", 0.38)

    s_col = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, -240)
    s_col.texture = t_col_rgba
    mel.connect_material_property(s_col, "RGB", u.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(s_col, "A", u.MaterialProperty.MP_OPACITY_MASK)

    s_nrm = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, 40)
    s_nrm.texture = t_nrm
    s_nrm.sampler_type = u.MaterialSamplerType.SAMPLERTYPE_NORMAL
    mel.connect_material_property(s_nrm, "RGB", u.MaterialProperty.MP_NORMAL)

    s_orm = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -420, 300)
    s_orm.texture = t_orm
    s_orm.sampler_type = u.MaterialSamplerType.SAMPLERTYPE_MASKS
    mel.connect_material_property(s_orm, "R", u.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(s_orm, "G", u.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(s_orm, "B", u.MaterialProperty.MP_METALLIC)

    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat
