"""Stratum -2 Sunken Vault Buried Stalker — Firebird Wave 8 Horror Creature Foundry.

Sculpts the bespoke apex horror creature for `AFBBuriedStalker` in Stratum -2 ("The Sunken Vault"):
- Towering, unnaturally gaunt ~2.65 m shrouded figure in drenched midnight oiled-linen robes
- Zero bright colors, zero cartoon horns, zero neon — pure A24 / Roger Deakins dread
- Deep overhanging burial cowl casting pitch shadow over a pale carved-bone hollow mask-visage
  with two dim cold moon-slate pinprick eyes (0.62, 0.72, 0.78)
- Unnaturally elongated gaunt arms ending in long pale-obsidian grasping fingers built for
  dragging trespassers across wet Nero Marquina black marble
- Corroded ancient bronze-and-iron vault shackles & broken drag-chains hanging from wrists & collar

Run:
  blender -b --python-exit-code 1 --python d:/Phoenix/nix-code/games/firebird-ue/art/forge/buried_stalker_foundry.py -- all
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SHOT_MODE = argv[0] if argv else 'all'

bpy.ops.wm.read_factory_settings(use_empty=True)
C = bpy.context
S = C.scene

S.render.engine = 'CYCLES'
S.cycles.samples = 72
S.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    S.cycles.device = 'GPU'
except Exception:
    S.cycles.device = 'CPU'

S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.view_settings.exposure = -0.05


# ==============================================================================
# Monochromatic Wet-Vault Materials (Nero Marquina, Drenched Oiled Linen, Corroded Iron)
# ==============================================================================
def make_mat(name, col_a, col_b, rough=0.55, metallic=0.0, bump=0.25, scale=18.0, coat=0.0, coat_rough=0.25):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Coat Weight'].default_value = coat
    bsdf.inputs['Coat Roughness'].default_value = coat_rough
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = scale
    n1.inputs['Detail'].default_value = 9.0
    n1.inputs['Roughness'].default_value = 0.65
    mix_col = nt.nodes.new('ShaderNodeMix')
    mix_col.data_type = 'RGBA'
    mix_col.inputs['A'].default_value = (*col_a, 1.0)
    mix_col.inputs['B'].default_value = (*col_b, 1.0)
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = max(0.08, rough - 0.14)
    mr.inputs['To Max'].default_value = min(0.92, rough + 0.14)
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = bump
    bmp.inputs['Distance'].default_value = 0.005
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    nt.links.new(n1.outputs['Fac'], mix_col.inputs['Factor'])
    nt.links.new(mix_col.outputs['Result'], bsdf.inputs['Base Color'])
    nt.links.new(n1.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    nt.links.new(n1.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m


def make_cold_eye(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = (0.72, 0.84, 0.92, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.12
    bsdf.inputs['Emission Color'].default_value = (0.62, 0.78, 0.90, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m


MATS = {
    'shroud': make_mat('DrenchedLinen', (0.022, 0.025, 0.030), (0.068, 0.072, 0.084), rough=0.58, bump=0.38, scale=28.0, coat=0.28, coat_rough=0.22),
    'shroud_inner': make_mat('ShroudInner', (0.008, 0.009, 0.011), (0.018, 0.020, 0.024), rough=0.88, bump=0.25, scale=22.0),
    'flesh_ash': make_mat('AshSkin', (0.12, 0.125, 0.132), (0.24, 0.245, 0.255), rough=0.46, bump=0.28, scale=24.0, coat=0.20, coat_rough=0.32),
    'bone_mask': make_mat('VaultBoneMask', (0.34, 0.33, 0.30), (0.52, 0.50, 0.46), rough=0.52, bump=0.22, scale=18.0),
    'iron_rust': make_mat('CorrodedIron', (0.065, 0.060, 0.056), (0.14, 0.12, 0.10), rough=0.48, metallic=0.84, bump=0.30, scale=22.0),
    'bronze_old': make_mat('SunkenBronze', (0.20, 0.17, 0.11), (0.09, 0.08, 0.06), rough=0.42, metallic=0.88, bump=0.22, scale=20.0),
    'eye_cold': make_cold_eye('ColdMoonEye'),
    'nero_marble': make_mat('NeroMarquinaWet', (0.012, 0.014, 0.018), (0.048, 0.052, 0.060), rough=0.14, bump=0.06, scale=4.5, coat=0.85, coat_rough=0.06),
}


# ==============================================================================
# Mesh Builders
# ==============================================================================
def link_mesh(bm, name, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    C.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def rows_mesh(rows, name, mat, closed=False):
    bm = bmesh.new()
    verts = [[bm.verts.new(Vector(p)) for p in row] for row in rows]
    nr = len(verts)
    nc = len(verts[0])
    for r in range(nr - 1):
        for c in range(nc if closed else nc - 1):
            c2 = (c + 1) % nc
            bm.faces.new((verts[r][c], verts[r][c2], verts[r + 1][c2], verts[r + 1][c]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_mesh(bm, name, mat)


def add_solidify(ob, thickness=0.008, offset=1.0, subsurf=1):
    sol = ob.modifiers.new('Sol', 'SOLIDIFY')
    sol.thickness = thickness
    sol.offset = offset
    if subsurf > 0:
        sub = ob.modifiers.new('Sub', 'SUBSURF')
        sub.levels = subsurf
        sub.render_levels = subsurf


def tube_along(pts, radii, name, mat, seg=12, closed_loop=False, cap=True):
    if isinstance(radii, (int, float)):
        radii = [radii] * len(pts)
    bm = bmesh.new()
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        p = Vector(p)
        if i == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif i == n - 1:
            t = (p - Vector(pts[i - 1])).normalized()
        else:
            t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        r = radii[i]
        ring = []
        for s in range(seg):
            a = math.tau * s / seg
            ring.append(bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * r))
        rings.append(ring)
    cnt = n if closed_loop else n - 1
    for i in range(cnt):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        for s in range(seg):
            s2 = (s + 1) % seg
            bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))
    if cap and not closed_loop:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_mesh(bm, name, mat)


def ball(pos, rad, mat, sc=(1, 1, 1), rot=(0, 0, 0), name='Ball'):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=rad)
    M = Euler(rot, 'XYZ').to_matrix().to_4x4()
    S_m = Matrix.Diagonal((sc[0], sc[1], sc[2], 1.0))
    T = Matrix.Translation(Vector(pos))
    bmesh.ops.transform(bm, matrix=T @ M @ S_m, verts=bm.verts)
    return link_mesh(bm, name, mat)


# ==============================================================================
# 1. TOWERING ~2.60 m DRENCHED MIDNIGHT SHROUD ROBE & TATTERED HEM FOLDS
# ==============================================================================
def build_shroud_and_cowl():
    # Sweeping draped column-like burial robe with deep sculpted vertical wet-cloth pleats
    seg = 56
    rows = []
    # Height from wet marble hem (z=0.02) up to hunched shoulders (z=2.16)
    z_steps = 22
    for k in range(z_steps):
        t = k / (z_steps - 1)
        z = 0.02 + 2.14 * t
        # Subtle forward dread-hunch at upper chest
        y_off = -0.10 * (t ** 2.4)
        # Flared trailing wet hem -> gaunt tall torso -> narrow hunched collar
        if t < 0.72:
            rx = 0.42 - 0.19 * (t / 0.72) ** 0.75
            ry = 0.38 - 0.18 * (t / 0.72) ** 0.75
        else:
            u = (t - 0.72) / 0.28
            rx = 0.23 + 0.08 * math.sin(u * math.pi) - 0.07 * u
            ry = 0.20 + 0.04 * math.sin(u * math.pi) - 0.05 * u
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            # Organic asymmetrical draped folds + jagged wet hem tatters near bottom
            fold = (0.024 * math.sin(a * 7.0 + t * 2.2) + 0.014 * math.cos(a * 11.0 - t * 3.0)) * (1.15 - 0.65 * t)
            hem_jag = 0.055 * abs(math.sin(a * 5.0 + 0.7)) * max(0.0, 1.0 - t * 6.0)
            x = math.cos(a) * (rx + fold)
            y = y_off + math.sin(a) * (ry + fold)
            row.append((x, y, z + hem_jag))
        rows.append(row)
    robe = rows_mesh(rows, 'Stalker_ShroudRobe', MATS['shroud'], closed=True)
    add_solidify(robe, thickness=0.014, offset=1.0, subsurf=1)

    # Second layered drenched shoulder mantle / funeral pall draping smoothly over both shoulders!
    R_p = []
    for k in range(14):
        t = k / 13.0
        z = 2.18 - 0.92 * t
        y_off = -0.10 + 0.02 * t
        rx = 0.16 + 0.30 * (t ** 0.52)
        ry = 0.15 + 0.21 * (t ** 0.58)
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            fold = 0.026 * math.sin(a * 6.0 + t * 2.5) + 0.012 * math.cos(a * 10.0)
            drop = (0.16 * max(0.0, math.sin(a)) + 0.07 * math.cos(a * 4.0)) * (t ** 1.35)
            x = math.cos(a) * (rx + fold)
            y = y_off + math.sin(a) * (ry + fold)
            row.append((x, y, z - drop))
        R_p.append(row)
    pall = rows_mesh(R_p, 'Stalker_Pall', MATS['shroud'], closed=True)
    add_solidify(pall, thickness=0.012, offset=1.0, subsurf=1)

    # Seamless overhanging monastic burial cowl hood (zero split at crown!)
    # Lofted front-to-back arched tunnel wrapping smoothly over the skull & overhanging the brow
    R_c = []
    arch_n = 28
    depth_n = 14
    for d in range(depth_n):
        u = d / (depth_n - 1)  # 0 = deep front brow overhang, 1 = back of skull closing cleanly
        y = -0.265 + 0.34 * u
        # Arch radius narrows smoothly toward the back of the head
        rx = (0.155 - 0.095 * (u ** 1.7)) * (1.0 + 0.10 * math.sin(u * math.pi))
        rz = (0.215 - 0.115 * (u ** 1.8)) * (1.0 + 0.08 * math.sin(u * math.pi))
        zc = 2.27 + 0.04 * math.sin(u * math.pi)
        row = []
        for i in range(arch_n):
            # Sweep from bottom-left (-0.15*pi) up over crown (0.5*pi) down to bottom-right (1.15*pi)
            a = -0.18 * math.pi + 1.36 * math.pi * (i / (arch_n - 1))
            ca, sa = math.cos(a), math.sin(a)
            # Subtle gothic peak at top crown (sa near 1) + natural cloth folds along sides
            peak = 0.055 * (max(0.0, sa) ** 3.0) * (1.0 - 0.4 * u)
            fold = 0.014 * math.sin(a * 5.0 + u * 3.0) * (1.0 - 0.5 * u)
            x = ca * (rx + fold)
            z = zc + sa * (rz + fold) + peak
            # Front top brow droops slightly forward/down to cast shadow over hollow eyes
            y_lip = y - 0.025 * max(0.0, sa) * (1.0 - u)
            row.append((x, y_lip, z))
        R_c.append(row)
    cowl = rows_mesh(R_c, 'Stalker_Cowl', MATS['shroud'], closed=False)
    add_solidify(cowl, thickness=0.012, offset=1.0, subsurf=1)
    # Recessed pitch-black shadow core strictly behind the pale visage (never swallowing face/eyes!)
    ball((0.0, -0.025, 2.29), 0.088, MATS['shroud_inner'], sc=(0.95, 0.90, 1.15), name='Stalker_ShadowVoid')


# ==============================================================================
# 2. HOLLOW MARBLE-BONE VISAGE & COLD MOON-SLATE GAZE DEEP INSIDE COWL
# ==============================================================================
def build_visage():
    # Elongated gaunt pale stone-bone visage recessed deep inside the shadowed hood
    rings = [
        (2.14, 0.044, 0.056, 0.042),
        (2.18, 0.052, 0.078, 0.055),  # narrow sunken jaw
        (2.22, 0.064, 0.088, 0.068),  # gaunt hollow cheeks
        (2.27, 0.076, 0.095, 0.078),  # sharp cheekbones
        (2.31, 0.078, 0.086, 0.084),  # deep sunken eye hollows
        (2.35, 0.082, 0.098, 0.088),  # heavy funerary brow ridge
        (2.40, 0.076, 0.088, 0.086),
        (2.44, 0.048, 0.054, 0.058),
    ]
    seg = 36
    R = []
    for z, rx, ryf, ryb in rings:
        row = []
        for i in range(seg):
            a = math.tau * i / seg
            ca, sa = math.cos(a), math.sin(a)
            ry = ryf if sa < 0 else ryb
            x = ca * rx
            y = -0.125 + sa * ry
            if sa < -0.25:
                ang = math.atan2(x, -y - 0.125)
                # Deep hollow dark sockets around z = 2.305
                if 2.285 < z < 2.335:
                    hollow = math.exp(-(((ang - 0.36) / 0.15) ** 2)) + math.exp(-(((ang + 0.36) / 0.15) ** 2))
                    y += 0.022 * hollow
                # Sharp skeletal nasal ridge
                if 2.24 < z < 2.34:
                    y -= 0.016 * math.exp(-((ang / 0.14) ** 2))
                # Hollowed sunken cheeks
                if 2.18 < z < 2.26:
                    ch = math.exp(-(((ang - 0.52) / 0.20) ** 2)) + math.exp(-(((ang + 0.52) / 0.20) ** 2))
                    y += 0.015 * ch
            row.append((x, y, z))
        R.append(row)
    vis = rows_mesh(R, 'Stalker_Visage', MATS['bone_mask'], closed=True)
    sub = vis.modifiers.new('Sub', 'SUBSURF')
    sub.levels = sub.render_levels = 2

    # Two haunting cold moon-slate pinprick eyes recessed inside the dark orbital hollows
    for sx in (-1, 1):
        ball((sx * 0.030, -0.194, 2.308), 0.011, MATS['shroud_inner'], sc=(1.35, 0.55, 1.05), name=f'Stalker_Socket_{sx}')
        ball((sx * 0.030, -0.199, 2.308), 0.0048, MATS['eye_cold'], sc=(1.0, 0.7, 0.9), name=f'Stalker_Eye_{sx}')


# ==============================================================================
# 3. UNNATURALLY ELONGATED GAUNT ARMS, DRAGGING CLAWED HANDS & BROKEN SHACKLES
# ==============================================================================
def build_arms_and_shackles():
    # Ancient corroded iron collar yoke & hanging broken vault-chain across chest
    pts_yoke = [(math.sin(a) * 0.165, -0.10 - math.cos(a) * 0.155, 2.09 - 0.04 * math.cos(a)) for a in [(-2.2 + 4.4 * i / 20.0) for i in range(21)]]
    tube_along(pts_yoke, 0.022, 'Stalker_IronCollar', MATS['iron_rust'], seg=12)

    # Hanging broken corroded chain links down the front of the midnight shroud
    for ci, (cx, cy, cz, rx) in enumerate([
        (-0.08, -0.255, 2.01, 0.0), (-0.08, -0.262, 1.93, 1.5), (-0.07, -0.268, 1.85, 0.0), (-0.06, -0.272, 1.77, 1.5),
        (0.09, -0.255, 2.01, 1.5), (0.09, -0.262, 1.93, 0.0), (0.08, -0.268, 1.85, 1.5),
    ]):
        M = Euler((0.0, 0.0, rx), 'XYZ').to_matrix()
        pts_l = [Vector((cx, cy, cz)) + M @ Vector((math.cos(math.tau * i / 16) * 0.026, 0.0, math.sin(math.tau * i / 16) * 0.044)) for i in range(16)]
        tube_along(pts_l, 0.0085, f'Stalker_Chain_{ci}', MATS['iron_rust'], seg=8, closed_loop=True)

    # Unnaturally long gaunt arms emerging smoothly from beneath the draped shoulder pall!
    for sx in (-1, 1):
        sh = Vector((sx * 0.210, -0.075, 1.98))
        el = Vector((sx * 0.345, -0.165, 1.50))
        wr = Vector((sx * 0.315, -0.345 if sx < 0 else -0.300, 1.03 if sx < 0 else 1.07))
        ball(sh, 0.092, MATS['shroud'], sc=(1.05, 1.0, 1.12), name=f'Stalker_ShCap_{sx}')
        tube_along([sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.32)], [0.088, 0.078, 0.072, 0.066], f'Stalker_Sleeve_{sx}', MATS['shroud'], seg=16)
        tube_along([el.lerp(wr, 0.25), el.lerp(wr, 0.65), wr], [0.042, 0.036, 0.028], f'Stalker_Forearm_{sx}', MATS['flesh_ash'], seg=14)
        # Corroded iron & sunken bronze wrist shackle manacle + dangling broken chain
        ax = (wr - el).normalized()
        RM = ax.to_track_quat('Z', 'Y').to_matrix()
        pts_sh = [wr + RM @ Vector((math.cos(math.tau * i / 18) * 0.044, math.sin(math.tau * i / 18) * 0.044, 0.025)) for i in range(18)]
        tube_along(pts_sh, 0.015, f'Stalker_Shackle_{sx}', MATS['bronze_old'], seg=10, closed_loop=True)
        for li in range(4):
            lc = wr + Vector((sx * 0.025, 0.015, -0.055 - li * 0.072))
            MR = Euler((0.0, 0.0, 1.57 * (li % 2)), 'XYZ').to_matrix()
            pts_c = [lc + MR @ Vector((math.cos(math.tau * i / 14) * 0.022, 0.0, math.sin(math.tau * i / 14) * 0.038)) for i in range(14)]
            tube_along(pts_c, 0.0075, f'Stalker_WChain_{sx}_{li}', MATS['iron_rust'], seg=8, closed_loop=True)

        # Gaunt pale palm + 5 unnaturally long clutching skeletal fingers!
        palm = wr + Vector((0.0, -0.042, -0.048))
        ball(palm, 0.040, MATS['flesh_ash'], sc=(0.75, 1.10, 1.15), name=f'Stalker_Palm_{sx}')
        for fi, (dx, dy, dz, flen) in enumerate([
            (-0.028, -0.025, -0.025, 0.145),
            (-0.012, -0.032, -0.028, 0.175),
            (0.006, -0.032, -0.028, 0.180),
            (0.024, -0.026, -0.025, 0.155),
            (-0.035 * sx, -0.005, -0.012, 0.110),
        ]):
            f0 = palm + Vector((dx, dy, dz))
            f1 = f0 + Vector((dx * 0.45, -0.045, -flen * 0.55))
            f2 = f1 + Vector((-sx * 0.022, 0.018, -flen * 0.48))
            tube_along([f0, f1, f2], [0.010, 0.0075, 0.0028], f'Stalker_Finger_{sx}_{fi}', MATS['flesh_ash'], seg=8)


# ==============================================================================
# Build Scene & A24 Sunken Vault Wet Black Marble Corridor Lighting
# ==============================================================================
build_shroud_and_cowl()
build_visage()
build_arms_and_shackles()

# Mirror-wet Nero Marquina black marble floor (open 360 so front/head/back all render cleanly)
rows_mesh([[(-12.0, -12.0, 0.0), (12.0, -12.0, 0.0)], [(-12.0, 12.0, 0.0), (12.0, 12.0, 0.0)]], 'Plane_SunkenMarble', MATS['nero_marble'])

# Subtle distant dark fluted marble vault pillars behind the figure (framing depth without blocking back camera!)
for px, py in ((-1.85, 1.85), (1.85, 1.85)):
    pts_col = [(px, py, 0.0), (px, py, 4.2)]
    tube_along(pts_col, 0.24, f'VaultPillar_{int(px*10)}', MATS['nero_marble'], seg=16)

# Pitch-dark subterranean Sunken Vault world (zero daytime brightness)
w = bpy.data.worlds.new('SunkenVaultWorld')
S.world = w
w.use_nodes = True
wn = w.node_tree.nodes
wn['Background'].inputs['Color'].default_value = (0.008, 0.010, 0.014, 1.0)
wn['Background'].inputs['Strength'].default_value = 0.42


def add_area_light(name, loc, target, energy, color, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.color = color
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    C.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return lo


# Cold silver-slate stairwell rim light from high behind + eerie low water-reflection key
add_area_light('StairRimCold', (2.2, 2.4, 3.6), (0.0, 0.0, 1.65), 340.0, (0.64, 0.78, 0.96), 1.5)
add_area_light('VaultKeySoft', (-2.4, -2.9, 2.8), (0.0, -0.05, 1.60), 175.0, (0.76, 0.82, 0.90), 2.0)
lb = add_area_light('MarbleBounce', (0.4, -2.2, 0.45), (0.0, -0.12, 2.25), 55.0, (0.62, 0.74, 0.88), 1.4)
lb.visible_camera = False
lb.visible_glossy = False

os.makedirs('C:/FBExport/w/ppl', exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath='C:/FBExport/w/ppl/high_buried_stalker.blend')


def shot(tag, cam_loc, target, lens, w_px, h_px):
    cd = bpy.data.cameras.new(f'Cam_{tag}')
    cd.lens = lens
    co = bpy.data.objects.new(f'Cam_{tag}', cd)
    C.collection.objects.link(co)
    co.location = Vector(cam_loc)
    co.rotation_euler = (Vector(target) - Vector(cam_loc)).to_track_quat('-Z', 'Y').to_euler()
    S.camera = co
    S.render.resolution_x = w_px
    S.render.resolution_y = h_px
    S.render.filepath = f'C:/FBExport/w/look-buried_stalker-{tag}.png'
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.cameras.remove(cd)


if SHOT_MODE in ('all', 'full'):
    shot('full', (-1.75, -5.25, 1.65), (0.0, -0.05, 1.32), 52, 720, 1040)
if SHOT_MODE in ('all', 'head'):
    shot('head', (-0.52, -1.78, 2.34), (0.0, -0.10, 2.24), 64, 680, 680)
if SHOT_MODE in ('all', 'back'):
    shot('back', (1.95, 4.65, 1.75), (0.0, 0.0, 1.35), 52, 640, 920)

print('FB_STALKER_DONE buried_stalker')
