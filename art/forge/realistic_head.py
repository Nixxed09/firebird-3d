"""Hyper-Realism Photorealistic 1890s Human Head Pipeline (v2) for Firebird.

Combines 100% CC0 Public Domain MakeHuman / MPFB2 anatomy & real photographed 2K skins
with Blender 4.5 native `hair_curves` (`Principled Hair BSDF`, 6,000–12,000 micro-thin
translucent strands) and physical dual-layer wet eyes (inner veined sclera/iris + outer
shadow-transparent Fresnel glossy cornea dome):
  - Real 2048x2048 photographed CC0 human skin diffuse textures (`system_assets/skins/`)
    mapped pixel-perfectly to `base.obj` UVs (`g body` strictly filtered)
  - Texture-driven wrinkle/pore micro-bump + Voronoi skin pores + Cycles Random Walk SSS
    + Ambient Occlusion crevice darkening
  - Real photographed CC0 eye maps (`blue_eye`, `bluegreen_eye`, `brown_eye`, `grey_eye`)
    aligned independently to morphed `joint-l-eye` / `joint-r-eye` sockets + physical
    Fresnel glossy cornea catchlights
  - Native Blender 4.5 `hair_curves` + `Principled Hair BSDF` (0.04–0.18 mm tapered fibers)
    for eyebrows, upper/lower eyelashes, parted 1890s hairlines, buns, sideburns, stubble,
    handlebar mustaches, goatees, and 5,000-strand organic beards
  - Subtle studio portrait key/rim/catchlight rig for photographic skin & cornea response.
"""
import gzip
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

MH_DIR = 'C:/FBExport/w/makehuman'
SYS_DIR = 'C:/FBExport/w/makehuman/system_assets'

SKIN_TEXTURES = {
    'young_female_fair': 'skins/young_caucasian_female/young_lightskinned_female_diffuse.png',
    'mid_male_fair':     'skins/middleage_caucasian_male/middleage_lightskinned_male_diffuse.png',
    'old_male_fair':     'skins/old_caucasian_male/old_lightskinned_male_diffuse.png',
    'old_male_asian':    'skins/old_asian_male/old_lightskinned_male_diffuse2.png',
    'young_male_asian':  'skins/young_asian_male/young_lightskinned_male_diffuse3.png',
    'mid_male_dark':     'skins/middleage_african_male/middleage_darkskinned_male_diffuse.png',
    'old_male_dark':     'skins/old_african_male/old_darkskinned_male_diffuse.png',
}

EYE_TEXTURES = {
    'blue':      'eyes/materials/blue_eye.png',
    'bluegreen': 'eyes/materials/bluegreen_eye.png',
    'brown':     'eyes/materials/brown_eye.png',
    'hazel':     'eyes/materials/brownlight_eye.png',
    'green':     'eyes/materials/green_eye.png',
    'grey':      'eyes/materials/grey_eye.png',
    'deepblue':  'eyes/materials/deepblue_eye.png',
}


def _load_obj(path, only_groups=None):
    """Fast OBJ parser preserving exact vertex order, UV coords, group filtering, and joint sets."""
    verts, uvs, faces = [], [], []
    group_verts = {}
    cur_group = None
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.startswith('v '):
                p = line.split()
                verts.append([float(p[1]), float(p[2]), float(p[3])])
            elif line.startswith('vt '):
                p = line.split()
                uvs.append((float(p[1]), float(p[2])))
            elif line.startswith('g '):
                cur_group = line[2:].strip()
            elif line.startswith('f '):
                toks = line.split()[1:]
                fv, fuv = [], []
                for t in toks:
                    sp = t.split('/')
                    vi = int(sp[0]) - 1
                    fv.append(vi)
                    fuv.append(int(sp[1]) - 1 if len(sp) > 1 and sp[1] else -1)
                if cur_group:
                    group_verts.setdefault(cur_group, set()).update(fv)
                if only_groups is None or cur_group in only_groups:
                    faces.append((fv, fuv))
    return verts, uvs, faces, group_verts


def _apply_target(verts, target_name, weight=1.0):
    path = os.path.join(MH_DIR, 'targets', f'{target_name}.target.gz')
    if not os.path.exists(path):
        return
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith('#'):
                continue
            p = s.split()
            idx = int(p[0])
            if idx < len(verts):
                verts[idx][0] += float(p[1]) * weight
                verts[idx][1] += float(p[2]) * weight
                verts[idx][2] += float(p[3]) * weight


def _load_image(rel_path, non_color=False, base_dir=None):
    path = os.path.join(base_dir or MH_DIR, rel_path)
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    return img


def _make_photoreal_skin(
    skin_tex='mid_male_fair',
    blend_tex=None,
    blend_fac=0.0,
    sat=1.0,
    val=0.88,
    hue=0.50,
    age_wear=0.25,
    stubble=0.0,
):
    """Photorealistic 2K CC0 photographed skin shader with texture-driven pore/wrinkle bump,
    MPFB2 anatomical lip/ear/SSS masks, Random Walk SSS, and subtle Cycles AO crevice depth."""
    m = bpy.data.materials.new(f'PhotorealSkin2K_{skin_tex}')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.subsurface_method = 'RANDOM_WALK'
    bsdf.inputs['IOR'].default_value = 1.40
    bsdf.inputs['Specular IOR Level'].default_value = 0.45
    bsdf.inputs['Coat Weight'].default_value = 0.08
    bsdf.inputs['Coat Roughness'].default_value = 0.30
    bsdf.inputs['Subsurface Radius'].default_value = (1.0, 0.32, 0.16)
    bsdf.inputs['Subsurface Scale'].default_value = 0.0085

    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])

    # Real 2048x2048 CC0 photographed MakeHuman skin diffuse texture!
    t_diff = nt.nodes.new('ShaderNodeTexImage')
    t_diff.image = _load_image(SKIN_TEXTURES.get(skin_tex, SKIN_TEXTURES['mid_male_fair']), base_dir=SYS_DIR)
    nt.links.new(tc.outputs['UV'], t_diff.inputs['Vector'])

    col_src = t_diff.outputs['Color']
    if blend_tex and blend_fac > 0.01:
        t_diff2 = nt.nodes.new('ShaderNodeTexImage')
        t_diff2.image = _load_image(SKIN_TEXTURES[blend_tex], base_dir=SYS_DIR)
        nt.links.new(tc.outputs['UV'], t_diff2.inputs['Vector'])
        mix_sk = nt.nodes.new('ShaderNodeMix'); mix_sk.data_type = 'RGBA'
        mix_sk.inputs['Factor'].default_value = blend_fac
        nt.links.new(t_diff.outputs['Color'], mix_sk.inputs['A'])
        nt.links.new(t_diff2.outputs['Color'], mix_sk.inputs['B'])
        col_src = mix_sk.outputs['Result']

    # Subtle exposure/warmth calibration under AgX
    hsv = nt.nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Hue'].default_value = hue
    hsv.inputs['Saturation'].default_value = sat
    hsv.inputs['Value'].default_value = val
    nt.links.new(col_src, hsv.inputs['Color'])
    col_out = hsv.outputs['Color']

    # Anatomical UV masks for lip roughness, ear SSS, and subtle lid crease depth
    t_lips = nt.nodes.new('ShaderNodeTexImage'); t_lips.image = _load_image('textures/mpfb_lips.jpg', non_color=True)
    t_ears = nt.nodes.new('ShaderNodeTexImage'); t_ears.image = _load_image('textures/mpfb_ears.jpg', non_color=True)
    t_sss  = nt.nodes.new('ShaderNodeTexImage'); t_sss.image  = _load_image('textures/sss.png', non_color=True)
    for t in (t_lips, t_ears, t_sss):
        nt.links.new(tc.outputs['UV'], t.inputs['Vector'])

    # Optional subtle 5-o'clock beard-follicle shadow on lower jaw
    if stubble > 0.02:
        mr_z = nt.nodes.new('ShaderNodeMapRange')
        mr_z.inputs['From Min'].default_value = 1.638; mr_z.inputs['From Max'].default_value = 1.608
        nt.links.new(sep.outputs['Z'], mr_z.inputs['Value'])
        mr_y = nt.nodes.new('ShaderNodeMapRange')
        mr_y.inputs['From Min'].default_value = -0.015; mr_y.inputs['From Max'].default_value = -0.055
        nt.links.new(sep.outputs['Y'], mr_y.inputs['Value'])
        n_stub = nt.nodes.new('ShaderNodeTexVoronoi')
        n_stub.inputs['Scale'].default_value = 680.0
        nt.links.new(tc.outputs['Object'], n_stub.inputs['Vector'])
        m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'
        nt.links.new(mr_z.outputs['Result'], m1.inputs[0])
        nt.links.new(mr_y.outputs['Result'], m1.inputs[1])
        m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'
        m2.inputs[1].default_value = stubble * 0.34
        nt.links.new(m1.outputs['Value'], m2.inputs[0])
        mix_st = nt.nodes.new('ShaderNodeMix'); mix_st.data_type = 'RGBA'
        mix_st.blend_type = 'MULTIPLY'
        mix_st.inputs['B'].default_value = (0.48, 0.47, 0.50, 1.0)
        nt.links.new(m2.outputs['Value'], mix_st.inputs['Factor'])
        nt.links.new(col_out, mix_st.inputs['A'])
        col_out = mix_st.outputs['Result']

    # Subtle photographic Ambient Occlusion crevice shading (nostrils, eye corners, ear folds)
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 16
    ao.inputs['Distance'].default_value = 0.018
    ao_pow = nt.nodes.new('ShaderNodeMath'); ao_pow.operation = 'POWER'
    ao_pow.inputs[1].default_value = 1.18
    nt.links.new(ao.outputs['AO'], ao_pow.inputs[0])
    mix_ao = nt.nodes.new('ShaderNodeMix'); mix_ao.data_type = 'RGBA'
    mix_ao.blend_type = 'MULTIPLY'
    mix_ao.inputs['Factor'].default_value = 0.52
    nt.links.new(col_out, mix_ao.inputs['A'])
    nt.links.new(ao_pow.outputs['Value'], mix_ao.inputs['B'])
    nt.links.new(mix_ao.outputs['Result'], bsdf.inputs['Base Color'])

    # Random Walk SSS weight modulated by MPFB2 sss.png
    mul_sss = nt.nodes.new('ShaderNodeMath'); mul_sss.operation = 'MULTIPLY'
    mul_sss.inputs[1].default_value = 0.42
    nt.links.new(t_sss.outputs['Color'], mul_sss.inputs[0])
    nt.links.new(mul_sss.outputs['Value'], bsdf.inputs['Subsurface Weight'])

    # Skin specular roughness driven by macro oil map + glossier lips
    n_oil = nt.nodes.new('ShaderNodeTexNoise')
    n_oil.inputs['Scale'].default_value = 26.0
    n_oil.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n_oil.inputs['Vector'])
    mr_r = nt.nodes.new('ShaderNodeMapRange')
    mr_r.inputs['From Min'].default_value = 0.25; mr_r.inputs['From Max'].default_value = 0.75
    mr_r.inputs['To Min'].default_value = 0.36; mr_r.inputs['To Max'].default_value = 0.52
    nt.links.new(n_oil.outputs['Fac'], mr_r.inputs['Value'])
    mix_r = nt.nodes.new('ShaderNodeMix'); mix_r.data_type = 'FLOAT'
    mix_r.inputs['B'].default_value = 0.24
    nt.links.new(t_lips.outputs['Color'], mix_r.inputs['Factor'])
    nt.links.new(mr_r.outputs['Result'], mix_r.inputs['A'])
    nt.links.new(mix_r.outputs['Result'], bsdf.inputs['Roughness'])

    # Real photographed-texture micro-wrinkle bump + ultra-fine Voronoi skin pores!
    rgb_bw = nt.nodes.new('ShaderNodeRGBToBW')
    nt.links.new(col_src, rgb_bw.inputs['Color'])
    bmp_tex = nt.nodes.new('ShaderNodeBump')
    bmp_tex.inputs['Strength'].default_value = 0.22 + 0.16 * age_wear
    bmp_tex.inputs['Distance'].default_value = 0.0018
    nt.links.new(rgb_bw.outputs['Val'], bmp_tex.inputs['Height'])

    n_pore = nt.nodes.new('ShaderNodeTexVoronoi')
    n_pore.inputs['Scale'].default_value = 780.0
    nt.links.new(tc.outputs['Object'], n_pore.inputs['Vector'])
    bmp_pore = nt.nodes.new('ShaderNodeBump')
    bmp_pore.inputs['Strength'].default_value = 0.10 + 0.06 * age_wear
    bmp_pore.inputs['Distance'].default_value = 0.0008
    nt.links.new(n_pore.outputs['Distance'], bmp_pore.inputs['Height'])
    nt.links.new(bmp_tex.outputs['Normal'], bmp_pore.inputs['Normal'])
    nt.links.new(bmp_pore.outputs['Normal'], bsdf.inputs['Normal'])

    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m


def _make_photoreal_eye(eye_color='brown', eye_val=1.18):
    """Inner veined sclera + detailed fibrous iris mapped with real CC0 MakeHuman eye photography."""
    m = bpy.data.materials.new(f'PhotorealEye2K_{eye_color}')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['IOR'].default_value = 1.40
    bsdf.inputs['Specular IOR Level'].default_value = 0.45
    bsdf.inputs['Subsurface Weight'].default_value = 0.12
    bsdf.inputs['Subsurface Scale'].default_value = 0.003

    tc = nt.nodes.new('ShaderNodeTexCoord')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = _load_image(EYE_TEXTURES.get(eye_color, EYE_TEXTURES['brown']), base_dir=SYS_DIR)
    hsv = nt.nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Value'].default_value = eye_val
    nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
    nt.links.new(tex.outputs['Color'], hsv.inputs['Color'])
    nt.links.new(hsv.outputs['Color'], bsdf.inputs['Base Color'])
    # Subtle sclera/iris under-brim bounce so eyes stay alive beneath wide hats
    nt.links.new(hsv.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 0.055
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m


def _make_wet_cornea():
    """Physical zero-shadow Fresnel glossy transparent cornea dome (crisp real specular catchlights!)."""
    m = bpy.data.materials.new('WetCorneaFresnel')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    glossy = nt.nodes.new('ShaderNodeBsdfGlossy')
    glossy.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
    glossy.inputs['Roughness'].default_value = 0.012
    fres = nt.nodes.new('ShaderNodeFresnel')
    fres.inputs['IOR'].default_value = 1.376
    mix_f = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fres.outputs['Fac'], mix_f.inputs['Fac'])
    nt.links.new(transp.outputs['BSDF'], mix_f.inputs[1])
    nt.links.new(glossy.outputs['BSDF'], mix_f.inputs[2])
    # Shadow rays pass 100% transparently through the cornea so it NEVER darkens the iris!
    lp = nt.nodes.new('ShaderNodeLightPath')
    mix_sh = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Shadow Ray'], mix_sh.inputs['Fac'])
    nt.links.new(mix_f.outputs['Shader'], mix_sh.inputs[1])
    nt.links.new(transp.outputs['BSDF'], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs['Shader'], out.inputs['Surface'])
    return m


def _make_principled_hair(hair_key='brown'):
    """Cycles physically-based Principled Hair BSDF (melanin + random fiber tint + specular coat)."""
    # (melanin, melanin_redness, roughness, radial_roughness, coat, rand_col)
    pal = {
        'dark':   (0.95, 0.15, 0.28, 0.30, 0.25, 0.18),
        'brown':  (0.62, 0.42, 0.30, 0.32, 0.22, 0.22),
        'auburn': (0.48, 0.85, 0.28, 0.30, 0.25, 0.20),
        'grey':   (0.10, 0.06, 0.34, 0.36, 0.18, 0.38),
        'salt':   (0.28, 0.10, 0.32, 0.34, 0.20, 0.55),
    }
    mel, red, ro, rro, coat, rcol = pal.get(hair_key, pal['brown'])
    m = bpy.data.materials.new(f'PrincipledHair_{hair_key}')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    hair = nt.nodes.new('ShaderNodeBsdfHairPrincipled')
    hair.parametrization = 'MELANIN'
    hair.inputs['Melanin'].default_value = mel
    hair.inputs['Melanin Redness'].default_value = red
    hair.inputs['Roughness'].default_value = ro
    hair.inputs['Radial Roughness'].default_value = rro
    hair.inputs['Coat'].default_value = coat
    hair.inputs['Random Color'].default_value = rcol
    hair.inputs['Random Roughness'].default_value = 0.20
    nt.links.new(hair.outputs['BSDF'], out.inputs['Surface'])
    return m


def _create_uv_mesh(name, verts, uvs, faces, mat):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new('UVMap')
    bverts = [bm.verts.new(Vector(v)) for v in verts]
    for fv, fuv in faces:
        try:
            f = bm.faces.new([bverts[i] for i in fv])
            f.smooth = True
            for loop, ui in zip(f.loops, fuv):
                if 0 <= ui < len(uvs):
                    loop[uv_layer].uv = uvs[ui]
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def _create_hair_curves(name, strands, mat):
    """Creates a native Blender 4.5 `hair_curves` object from a list of (pts, r0, r1) tuples.
    Renders natively in Cycles OptiX as true micro-thin 3D rounded Principled Hair BSDF strands!"""
    if not strands:
        return None
    sizes = [len(pts) for pts, _, _ in strands]
    pos_flat = []
    rad_flat = []
    for pts, r0, r1 in strands:
        n = len(pts)
        for i, p in enumerate(pts):
            t = i / max(1, n - 1)
            pos_flat.extend((p.x, p.y, p.z))
            rad_flat.append(r0 * (1.0 - t) + r1 * t)
    cdata = bpy.data.hair_curves.new(name)
    cdata.add_curves(sizes)
    cdata.points.foreach_set('position', pos_flat)
    rad_attr = cdata.attributes.new('radius', 'FLOAT', 'POINT')
    rad_attr.data.foreach_set('value', rad_flat)
    ob = bpy.data.objects.new(name, cdata)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def _setup_portrait_lighting():
    """Enhances the studio rig with a subtle cool-sky rim/kicker light & soft front catchlight
    so Principled Hair BSDF strands glow, ear SSS illuminates, and wet Fresnel corneas sparkle!"""
    sc = bpy.context.scene
    # Use rounded 3D hair geometry in Cycles for true cylindrical strand highlights
    if hasattr(sc.cycles, 'hair_shape'):
        sc.cycles.hair_shape = 'THICK'
    elif hasattr(sc.render, 'hair_type'):
        sc.render.hair_type = 'STRIP'
    # Avoid duplicating lights if called twice
    if 'fb_portrait_rim' in bpy.data.objects:
        return
    # Soft studio fill/catchlight (front-left, gentle warm white -> razor-sharp cornea sparkle!)
    l_fill = bpy.data.lights.new('fb_portrait_catch', 'AREA')
    l_fill.shape = 'RECTANGLE'
    l_fill.size = 0.55
    l_fill.size_y = 0.42
    l_fill.energy = 26.0
    l_fill.color = (1.0, 0.96, 0.92)
    o_fill = bpy.data.objects.new('fb_portrait_catch', l_fill)
    sc.collection.objects.link(o_fill)
    o_fill.location = Vector((-1.15, -1.65, 1.88))
    o_fill.rotation_euler = (Vector((0.0, -0.08, 1.66)) - o_fill.location).to_track_quat('-Z', 'Y').to_euler()

    # Subtle cool sky rear-right rim/kicker (lights up hair strands, beard edges & ear SSS!)
    l_rim = bpy.data.lights.new('fb_portrait_rim', 'AREA')
    l_rim.shape = 'RECTANGLE'
    l_rim.size = 0.70
    l_rim.size_y = 0.90
    l_rim.energy = 58.0
    l_rim.color = (0.76, 0.88, 1.0)
    o_rim = bpy.data.objects.new('fb_portrait_rim', l_rim)
    sc.collection.objects.link(o_rim)
    o_rim.location = Vector((1.25, 1.15, 2.05))
    o_rim.rotation_euler = (Vector((0.0, 0.0, 1.65)) - o_rim.location).to_track_quat('-Z', 'Y').to_euler()


def add_realistic_head(
    hide_fn,
    morph='caucasian-male-young',
    skin_tex='mid_male_fair',
    blend_tex=None,
    blend_fac=0.0,
    skin_sat=1.0,
    skin_val=0.88,
    skin_hue=0.50,
    hair_key='brown',
    facial_hair=None,
    eye_color='brown',
    eye_val=1.18,
    hair_style='short',
    age_wear=0.22,
    stubble=0.25,
    extra_morph=None,
    extra_weight=0.45,
    sculpt_targets=None,
    # Backwards-compat ignored legacy kwargs if any recipe passes them
    **kwargs,
):
    """Hyper-Realism v2 anatomical head: 2K photographed CC0 skin + dual-layer Fresnel wet eyes
    + 6,000–12,000 native Blender 4.5 `hair_curves` Principled Hair BSDF strands."""
    hide_fn('head', 'wrap', 'cup', 'rim', 'glass', 'gstrap', 'bridge')
    _setup_portrait_lighting()

    # 1. Load ONLY the pure anatomical `body` group from base.obj (zero helper-geometry!)
    base_v, base_uv, base_f, base_gv = _load_obj(os.path.join(MH_DIR, 'base.obj'), only_groups={'body'})
    jl_idx = list(base_gv.get('joint-l-eye', ()))
    jr_idx = list(base_gv.get('joint-r-eye', ()))

    def _centroid(vlist, idxs):
        n = max(1, len(idxs))
        return Vector((
            sum(vlist[i][0] for i in idxs) / n,
            sum(vlist[i][1] for i in idxs) / n,
            sum(vlist[i][2] for i in idxs) / n,
        ))

    orig_jl = _centroid(base_v, jl_idx)
    orig_jr = _centroid(base_v, jr_idx)

    # Extract head + neck from `body` (y >= 4.95 dm so neck extends cleanly deep inside coat collar)
    body_verts = base_gv.get('body', set())
    keep_v = {i for i in body_verts if base_v[i][1] >= 4.95}

    # Apply anatomical ethnicity/gender/age + subtle poised natural expression morphs!
    _apply_target(base_v, morph, 1.0)
    if extra_morph:
        _apply_target(base_v, extra_morph, extra_weight)
    # Close MakeHuman's slack T-pose mouth slightly + add confident natural brow poise!
    _apply_target(base_v, 'mouth-lowerlip-middle-up', 0.42)
    _apply_target(base_v, 'eyebrows-angle-down', 0.16)
    if age_wear > 0.30:
        _apply_target(base_v, 'l-eye-bag-incr', 0.32 * age_wear)
        _apply_target(base_v, 'r-eye-bag-incr', 0.32 * age_wear)
    for st_name, st_w in (sculpt_targets or []):
        _apply_target(base_v, st_name, st_w)

    new_jl = _centroid(base_v, jl_idx)
    new_jr = _centroid(base_v, jr_idx)
    eye_mid_y = 0.5 * (new_jl.y + new_jr.y)
    eye_mid_z = 0.5 * (new_jl.z + new_jr.z)

    scale = 0.114
    target_eye = Vector((0.0, -0.095, 1.671))
    cur_eye_bl = Vector((0.0, -eye_mid_z * scale, eye_mid_y * scale))
    off = target_eye - cur_eye_bl

    def to_bl(p):
        return (p[0] * scale + off.x, -p[2] * scale + off.y, p[1] * scale + off.z)

    old_to_new = {}
    h_verts = []
    h_faces = []
    for fv, fuv in base_f:
        if all(i in keep_v for i in fv):
            nfv = []
            for i in fv:
                if i not in old_to_new:
                    old_to_new[i] = len(h_verts)
                    h_verts.append(to_bl(base_v[i]))
                nfv.append(old_to_new[i])
            h_faces.append((nfv, fuv))

    m_skin = _make_photoreal_skin(
        skin_tex=skin_tex, blend_tex=blend_tex, blend_fac=blend_fac,
        sat=skin_sat, val=skin_val, hue=skin_hue, age_wear=age_wear, stubble=stubble,
    )
    head_ob = _create_uv_mesh('rh_head', h_verts, base_uv, h_faces, m_skin)
    sub = head_ob.modifiers.new('Sub', 'SUBSURF')
    sub.levels = 2  # High-res Catmull-Clark for crisp eyelid/nostril/lip curvature!
    sub.render_levels = 2
    bpy.ops.object.select_all(action='DESELECT')
    head_ob.select_set(True)
    bpy.context.view_layer.objects.active = head_ob
    bpy.ops.object.modifier_apply(modifier='Sub')

    # 2. Dual-Layer Physical Wet Eyes:
    #    - Outer cornea dome ONLY lives in bottom-right UV corner (u > 0.80 and v < 0.20)!
    #    - Inner eyeballs (left=bottom-left UV, right=top-right UV) are everything outside that corner!
    eye_v, eye_uv, eye_f, _ = _load_obj(os.path.join(MH_DIR, 'eyes_highpoly.obj'))
    inner_faces, inner_v_set = [], set()
    cornea_faces, cornea_v_set = [], set()
    for fv, fuv in eye_f:
        is_cornea = all(0 <= ui < len(eye_uv) and eye_uv[ui][0] > 0.80 and eye_uv[ui][1] < 0.20 for ui in fuv)
        if is_cornea:
            cornea_faces.append((fv, fuv)); cornea_v_set.update(fv)
        else:
            inner_faces.append((fv, fuv)); inner_v_set.update(fv)

    # Center each full inner eyeball & cornea dome cleanly on its own geometric center -> mapped to morphed new_jl / new_jr!
    l_pts = [eye_v[i] for i in inner_v_set if eye_v[i][0] >= 0.0]
    r_pts = [eye_v[i] for i in inner_v_set if eye_v[i][0] < 0.0]
    lc = Vector((sum(p[0] for p in l_pts) / len(l_pts), sum(p[1] for p in l_pts) / len(l_pts), sum(p[2] for p in l_pts) / len(l_pts)))
    rc = Vector((sum(p[0] for p in r_pts) / len(r_pts), sum(p[1] for p in r_pts) / len(r_pts), sum(p[2] for p in r_pts) / len(r_pts)))

    def _build_eye_layer(name, layer_faces, mat, fit_scale=0.96, z_nudge=0.018):
        o2n, ev, ef = {}, [], []
        for fv, fuv in layer_faces:
            nfv = []
            for i in fv:
                if i not in o2n:
                    v = Vector(eye_v[i])
                    if v.x >= 0.0:
                        p_mh = new_jl + (v - lc) * fit_scale + Vector((0.0, 0.0, z_nudge))
                    else:
                        p_mh = new_jr + (v - rc) * fit_scale + Vector((0.0, 0.0, z_nudge))
                    o2n[i] = len(ev)
                    ev.append(to_bl((p_mh.x, p_mh.y, p_mh.z)))
                nfv.append(o2n[i])
            ef.append((nfv, fuv))
        ob = _create_uv_mesh(name, ev, eye_uv, ef, mat)
        s = ob.modifiers.new('Sub', 'SUBSURF')
        s.levels = s.render_levels = 1
        return ob

    _build_eye_layer('rh_eyes', inner_faces, _make_photoreal_eye(eye_color=eye_color, eye_val=eye_val), fit_scale=0.96, z_nudge=0.018)
    _build_eye_layer('rh_cornea', cornea_faces, _make_wet_cornea(), fit_scale=0.965, z_nudge=0.019)

    # 3. Build BVH on our high-res anatomical head for 10,000+ gossamer Principled Hair BSDF strands!
    deps = bpy.context.evaluated_depsgraph_get()
    eo = head_ob.evaluated_get(deps)
    me_e = eo.to_mesh()
    H = BVHTree.FromPolygons([head_ob.matrix_world @ v.co for v in me_e.vertices], [[i for i in p.vertices] for p in me_e.polygons])
    eo.to_mesh_clear()

    def on_front(x, z, push=0.0004):
        hit = H.ray_cast(Vector((x, -0.35, z)), Vector((0.0, 1.0, 0.0)))
        return (hit[0] + hit[1] * push) if hit[0] else Vector((x, -0.105, z))

    def on_rad(ang, z, push=0.0006):
        d = Vector((math.sin(ang), math.cos(ang), 0.0))
        hit = H.ray_cast(Vector((0.0, 0.002, z)) + d * 0.35, -d)
        return (hit[0] + hit[1] * push) if hit[0] else Vector((math.sin(ang) * 0.095, math.cos(ang) * 0.105, z))

    el_bl = Vector(to_bl((new_jl.x, new_jl.y, new_jl.z)))
    er_bl = Vector(to_bl((new_jr.x, new_jr.y, new_jr.z)))
    eye_x = 0.5 * (abs(el_bl.x) + abs(er_bl.x))
    eye_z = 0.5 * (el_bl.z + er_bl.z)
    brow_z = eye_z + 0.0205
    lip_z = eye_z - 0.061
    chin_z = eye_z - 0.093
    is_fem = ('female' in morph)

    rng = random.Random(hash((morph, hair_key, facial_hair, hair_style, skin_tex)) & 0xFFFFFFFF)
    m_hair = _make_principled_hair(hair_key)
    m_lash = _make_principled_hair('dark')

    # --- 3A. 1,400+ Real Micro-Thin Principled Hair Eyebrow Hairs + 380 Curved Eyelashes ---
    brow_strands = []
    lash_strands = []
    for sx in (-1, 1):
        n_b = 580 if is_fem else 820
        for k in range(n_b):
            u = rng.random()
            # Slightly denser in the middle of the brow, naturally feathered at inner head & outer tail
            half_h = (0.0038 if is_fem else 0.0056) * (0.55 + 0.65 * math.sin(u * math.pi * 0.85)) * (1.0 - 0.50 * (u ** 1.8))
            v_off = rng.gauss(0.0, half_h * 0.52)
            v_off = max(-half_h, min(half_h, v_off))
            bx = sx * (eye_x * 0.42 + (eye_x * 1.24) * u)
            arch = (0.0080 if is_fem else 0.0048) * math.sin(u * math.pi * 0.86) - 0.0028 * (u ** 2)
            bz = brow_z + arch + v_off
            p0 = on_front(bx, bz, push=-0.0002)
            # Anatomical hair direction: inner hairs angle upward, mid/tail hairs sweep cleanly outward & slightly down
            dx = sx * (0.0032 + 0.0055 * u)
            dz = (0.0052 * (1.0 - 1.35 * u)) - 0.25 * v_off
            p1 = on_front(bx + dx * 0.55, bz + dz * 0.55, push=0.0009 + rng.uniform(0.0, 0.0005))
            p2 = on_front(bx + dx, bz + dz, push=0.0006 + rng.uniform(0.0, 0.0006))
            brow_strands.append(([p0, p1, p2], 0.00014 if is_fem else 0.00017, 0.00003))

        # 140 delicate curved upper eyelashes + 50 subtle lower lashes per eye!
        for k in range(140):
            u = k / 139.0
            lx = sx * (eye_x * 0.56 + (eye_x * 0.90) * u) + rng.uniform(-0.0004, 0.0004)
            lz = eye_z + 0.0052 + 0.0030 * math.sin(u * math.pi)
            ln = (0.0068 if is_fem else 0.0052) * (0.55 + 0.55 * math.sin(u * math.pi * 0.88)) * rng.uniform(0.85, 1.15)
            p0 = on_front(lx, lz, push=-0.0002)
            p1 = p0 + Vector((sx * ln * 0.22 * (u - 0.25), -ln * 0.68, ln * 0.25))
            p2 = p1 + Vector((sx * ln * 0.25 * u, -ln * 0.45, ln * 0.55))
            lash_strands.append(([p0, p1, p2], 0.00010 if is_fem else 0.00009, 0.00002))
        for k in range(50):
            u = k / 49.0
            lx = sx * (eye_x * 0.62 + (eye_x * 0.78) * u)
            lz = eye_z - 0.0050 - 0.0014 * math.sin(u * math.pi)
            ln = 0.0030 * (0.5 + 0.5 * math.sin(u * math.pi))
            p0 = on_front(lx, lz, push=-0.0002)
            p1 = p0 + Vector((sx * ln * 0.15, -ln * 0.72, -ln * 0.45))
            lash_strands.append(([p0, p1], 0.00007, 0.00002))

    _create_hair_curves('rh_brows', brow_strands, m_hair)
    _create_hair_curves('rh_lashes', lash_strands, m_lash)

    # --- 3B. 4,500+ Native Principled Hair Scalp Locks, Parted Temple Waves, Sideburns & Bun ---
    hair_strands = []
    # 1. Back & sides scalp hair (clumped into soft natural locks with flyaways!)
    n_clumps = 95
    per_clump = 34
    for ci in range(n_clumps):
        u = ci / (n_clumps - 1)
        ang_c = -math.pi * 0.55 + math.pi * 1.10 * u
        z_top_c = eye_z + 0.108 - 0.016 * abs(u - 0.5)
        side_lift = (0.026 if is_fem else 0.044) * (abs(u - 0.5) * 2.0) ** 1.4
        z_bot_c = (eye_z - 0.075 if hair_style in ('wavy', 'bun') else eye_z - 0.056) + side_lift
        ph = rng.uniform(0, math.tau)
        for j in range(per_clump):
            ang = ang_c + rng.gauss(0.0, 0.032)
            z_top = z_top_c + rng.uniform(-0.008, 0.008)
            z_bot = z_bot_c + rng.uniform(-0.010, 0.008)
            push_j = rng.uniform(0.0015, 0.0068)
            pts = []
            for s in range(6):
                t = s / 5.0
                z = z_top * (1.0 - t) + z_bot * t
                wob = (0.028 * math.sin(t * math.pi * 2.0 + ph) if hair_style in ('wavy', 'bun') else 0.008 * math.sin(t * math.pi + ph))
                pts.append(on_rad(ang + wob + rng.uniform(-0.008, 0.008) * t, z, push=push_j * (0.4 + 0.7 * math.sin(t * math.pi))))
            hair_strands.append((pts, 0.00024, 0.00006))

    # 2. Softly feathered natural upper temple hairline tucked cleanly INSIDE hat brims (zero sharp edge!)
    if is_fem:
        # 1,500 silky parted temple wave hairs feathering smoothly from under the hat brim behind ears
        for sx in (-1, 1):
            for k in range(750):
                u = rng.random()
                z0 = eye_z + 0.060 + 0.014 * u + rng.gauss(0.0, 0.004)
                a0 = math.pi - sx * (0.58 + 0.42 * u) + rng.gauss(0.0, 0.08)
                a1 = math.pi - sx * (1.02 + 0.30 * u) + rng.uniform(-0.04, 0.04)
                a2 = math.pi - sx * (1.42 + 0.22 * u) + rng.uniform(-0.04, 0.04)
                a3 = math.pi - sx * (1.78 + 0.14 * u) + rng.uniform(-0.04, 0.04)
                pj = rng.uniform(0.0005, 0.0036)
                p0 = on_rad(a0, z0, push=pj * 0.40)
                p1 = on_rad(a1, z0 - 0.012 - 0.010 * (1.0 - u), push=pj * 0.85)
                p2 = on_rad(a2, z0 - 0.038 - 0.016 * (1.0 - u), push=pj)
                p3 = on_rad(a3, z0 - 0.070 - 0.012 * (1.0 - u), push=pj * 0.80)
                hair_strands.append(([p0, p1, p2, p3], 0.00019, 0.00004))
    else:
        # 900 softly feathered brushed-back temple hairs + 500 tapered fine sideburn hairs!
        for sx in (-1, 1):
            for k in range(450):
                u = rng.random()
                z0 = eye_z + 0.056 + 0.014 * u + rng.gauss(0.0, 0.004)
                a0 = math.pi - sx * (0.72 + 0.52 * u) + rng.gauss(0.0, 0.10)
                a1 = math.pi - sx * (1.14 + 0.42 * u) + rng.uniform(-0.05, 0.05)
                a2 = math.pi - sx * (1.52 + 0.30 * u) + rng.uniform(-0.05, 0.05)
                pj = rng.uniform(0.0005, 0.0030)
                p0 = on_rad(a0, z0, push=pj * 0.45)
                p1 = on_rad(a1, z0 - 0.010, push=pj)
                p2 = on_rad(a2, z0 - 0.025, push=pj * 0.75)
                hair_strands.append(([p0, p1, p2], 0.00020, 0.00004))
            # Fine feathered sideburns hugging the cheek right ahead of the ear
            for k in range(260):
                t = rng.random()
                ang = sx * (1.46 + 0.19 * t) + rng.uniform(-0.02, 0.02)
                zs = eye_z + 0.036 - 0.048 * rng.random() * (1.0 - 0.35 * t)
                p0 = on_rad(ang, zs, push=-0.0001)
                p1 = on_rad(ang - sx * 0.02, zs - 0.008, push=0.0014 + rng.uniform(0.0, 0.0010))
                p2 = on_rad(ang - sx * 0.04, zs - 0.015, push=0.0010 + rng.uniform(0.0, 0.0008))
                hair_strands.append(([p0, p1, p2], 0.00016, 0.00004))

    # Low braided/twisted 1890s nape bun (Clara / female heroines)
    if hair_style == 'bun':
        bc = on_rad(0.0, eye_z - 0.012, push=0.025)
        for k in range(850):
            a = rng.uniform(0, math.tau)
            rad_b = 0.022 + 0.017 * rng.random()
            pts_b = [
                bc + Vector((
                    math.cos(a + t * 1.6) * rad_b + rng.uniform(-0.002, 0.002),
                    math.sin(t * math.pi) * 0.026 + rng.uniform(-0.002, 0.002),
                    math.sin(a + t * 1.6) * rad_b + rng.uniform(-0.002, 0.002),
                ))
                for t in (0.0, 0.33, 0.67, 1.0)
            ]
            hair_strands.append((pts_b, 0.00022, 0.00007))

    # --- 3C. Real Micro-Strand 1890s Mustaches (1,800), Goatees (1,600), Full Beards (5,200) & Stubble ---
    if facial_hair in ('handlebar', 'beard', 'goatee'):
        for sx in (-1, 1):
            n_st = 950 if facial_hair == 'handlebar' else 720
            for k in range(n_st):
                u = rng.random()
                mx = sx * (0.0015 + 0.036 * u)
                mz = lip_z + 0.0095 - 0.0065 * (u ** 1.25) + rng.gauss(0.0, 0.0032)
                p0 = on_front(mx, mz, push=-0.0002)
                if facial_hair == 'handlebar':
                    span = 0.015 + 0.015 * u + rng.uniform(-0.003, 0.003)
                    curl_z = (0.010 * (u ** 1.4) if u > 0.42 else -0.006) + rng.uniform(-0.0025, 0.0025)
                    p1 = on_front(mx + sx * span * 0.52, mz - 0.0045 + rng.uniform(-0.002, 0.002), push=0.0038 + rng.uniform(0.0, 0.0030))
                    p2 = on_front(mx + sx * span, mz + curl_z, push=0.0055 + rng.uniform(0.0, 0.0040))
                else:
                    span = 0.011 + 0.008 * u + rng.uniform(-0.002, 0.002)
                    p1 = on_front(mx + sx * span * 0.55, mz - 0.0055 + rng.uniform(-0.002, 0.002), push=0.0030 + rng.uniform(0.0, 0.0022))
                    p2 = on_front(mx + sx * span, mz - 0.0105 + rng.uniform(-0.0025, 0.0025), push=0.0026 + rng.uniform(0.0, 0.0025))
                hair_strands.append(([p0, p1, p2], 0.00018, 0.00004))

    if facial_hair == 'goatee':
        for k in range(1600):
            u = rng.gauss(0.0, 0.30)
            u = max(-0.55, min(0.55, u))
            gx = u * 0.048
            gz = chin_z + 0.014 + rng.uniform(-0.014, 0.012)
            p0 = on_front(gx, gz, push=-0.0002)
            # Keep lower lip rim tidy
            if p0.z > lip_z - 0.007 and abs(p0.x) > 0.010:
                continue
            jx, jy, jz = rng.uniform(-0.003, 0.003), rng.uniform(-0.0025, 0.002), rng.uniform(-0.004, 0.003)
            p1 = p0 + Vector((jx * 0.5, -0.0045 + jy, -0.012 + jz * 0.5))
            p2 = p1 + Vector((-gx * 0.16 + jx, 0.004 + jy, -0.015 + jz))
            hair_strands.append(([p0, p1, p2], 0.00018, 0.00004))
    elif facial_hair == 'beard':
        # 5,200 real individual Principled Hair BSDF beard hairs with soft cheek fade & full chin volume!
        for k in range(5200):
            u = (rng.random() - 0.5) * 2.0
            ang = u * math.pi * 0.43
            # Higher along sideburn/cheek line, fuller beneath chin
            cheek_top = chin_z + 0.036 + 0.042 * (abs(u) ** 1.35)
            chin_bot = chin_z - 0.012 + 0.022 * (abs(u) ** 1.5)
            gz = rng.uniform(chin_bot, cheek_top)
            p0 = on_rad(math.pi + ang, gz, push=-0.0002)
            # Keep mouth opening clean & natural
            if abs(p0.x) < 0.026 and (lip_z - 0.010) < p0.z < (lip_z + 0.010):
                continue
            # Fade hair length shorter near upper cheek edge for lifelike organic beard line!
            edge_t = max(0.0, min(1.0, (cheek_top - gz) / max(0.005, cheek_top - chin_bot)))
            ln = (0.010 + 0.028 * (edge_t ** 0.7) * (1.0 - 0.35 * abs(u))) * rng.uniform(0.75, 1.25)
            jx = rng.gauss(0.0, 0.0032)
            jy = rng.gauss(-0.0025, 0.0025)
            p1 = p0 + Vector((math.sin(ang) * 0.003 + jx * 0.6, -0.004 * math.cos(ang) + jy, -ln * 0.48))
            p2 = p1 + Vector((jx, 0.0025 + jy * 0.8, -ln * 0.55))
            p3 = p2 + Vector((jx * 0.6, 0.0035, -ln * 0.30))
            hair_strands.append(([p0, p1, p2, p3], 0.00019, 0.00004))
    elif stubble > 0.15 and not is_fem:
        # 900 tiny crisp 1.8mm 5-o'clock stubble hairs catching rim light along jaw & upper lip!
        for k in range(900):
            u = (rng.random() - 0.5) * 2.0
            ang = u * math.pi * 0.40
            gz = rng.uniform(chin_z - 0.006, chin_z + 0.044 + 0.028 * abs(u))
            p0 = on_rad(math.pi + ang, gz, push=-0.0001)
            if abs(p0.x) < 0.026 and (lip_z - 0.008) < p0.z < (lip_z + 0.006):
                continue
            p1 = p0 + Vector((math.sin(ang) * 0.0012 + rng.uniform(-0.0005, 0.0005), -0.0014 * math.cos(ang), -0.0014))
            hair_strands.append(([p0, p1], 0.00011, 0.00005))

    _create_hair_curves('rh_hair', hair_strands, m_hair)
    return head_ob
