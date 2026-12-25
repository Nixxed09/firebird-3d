#!/usr/bin/env python3
"""Blender 4.5 Modular Sculptor for the Restored Old-World Pantheon & Crystal Rotunda Kit.

Generates 8 monumental classical Rotunda FBX meshes (origin=bottom-center, inward=+Y, 1u=1m):
  1. SM_ROT_OculusDome.fbx         (27.6 m dia x 11.4 m rise — coffered Pantheon dome + 7.4 m OPEN Sky Oculus!)
  2. SM_ROT_CorinthianBay.fbx      (4.95 m x 1.20 m x 8.40 m — porphyry & travertine colonnade bay, walkable)
  3. SM_ROT_PantheonPortico.fbx    (14.4 m x 5.20 m x 12.8 m — monumental octostyle pediment entrance portico)
  4. SM_ROT_TriumphalArch.fbx      (7.60 m x 1.80 m x 9.80 m — barrel-vaulted cruciform apse arch, walkable)
  5. SM_ROT_CelestialAstrolabe.fbx (4.40 m dia x 4.80 m — gilded-brass armillary centerpiece on marble basin)
  6. SM_ROT_BronzeBrazier.fbx      (1.05 m x 1.95 m — classical 3-legged cast-bronze sanctuary tripod brazier)
  7. SM_ROT_MarbleExedraBench.fbx  (3.40 m x 0.85 m x 0.95 m — sculpted travertine bench, waist-high cover)
  8. SM_ROT_GalleryBalustrade.fbx  (4.60 m x 0.36 m x 1.04 m — classical turned Whispering Gallery balustrade)

Run: blender -b --factory-startup --python tools/art/make_rotunda_meshes.py
"""
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Matrix, Vector

OUT_DIR = Path(__file__).resolve().parent.parent.parent / "engine" / "Content" / "Firebird" / "RawArt" / "Rotunda"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_mat(name: str):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
    return m


def add_box(bm, cx, cy, cz, sx, sy, sz, mat_idx=0, rot_x=0.0, rot_y=0.0, rot_z=0.0):
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot_z, 4, 'Z') @ Matrix.Rotation(rot_y, 4, 'Y') @ Matrix.Rotation(rot_x, 4, 'X') @ Matrix.Diagonal((sx, sy, sz, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = set(res["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx


def add_cyl(bm, cx, cy, cz, r1, r2, depth, segs=16, mat_idx=0, rot_x=0.0, rot_y=0.0, rot_z=0.0):
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot_z, 4, 'Z') @ Matrix.Rotation(rot_y, 4, 'Y') @ Matrix.Rotation(rot_x, 4, 'X')
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth, matrix=mat)
    verts = set(res["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx


def add_round_arch(bm, cx, cy, z_spring, radius, depth, thick, segs=14, mat_idx=0):
    for k in range(segs):
        a0 = k * (math.pi / segs)
        a1 = (k + 1) * (math.pi / segs)
        am = 0.5 * (a0 + a1)
        seg_l = 2.0 * radius * math.sin(math.pi / (2.0 * segs)) + 0.06
        ax = cx - radius * math.cos(am)
        az = z_spring + radius * math.sin(am)
        add_box(bm, ax, cy, az, seg_l, depth, thick, mat_idx=mat_idx, rot_y=-(math.pi * 0.5 - am))


def finish_and_export(name: str, bm: bmesh.types.BMesh, mat_names: list[str]):
    uv_layer = bm.loops.layers.uv.verify()
    scale = 0.5
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for mn in mat_names:
        obj.data.materials.append(get_mat(mn))

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    fbx_path = OUT_DIR / f"{name}.fbx"
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z',
        axis_up='Y',
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
    )
    print(f"  exported {fbx_path.name} ({len(mesh.polygons)} polys)")


def build_oculus_dome():
    """27.6 m outer / 25.2 m inner Pantheon Coffered Dome with a genuine 7.4 m OPEN Sky Oculus at the crown!"""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_ROT_CofferedStone", "M_ROT_Travertine", "M_ROT_PatinaDome", "M_ROT_AgedBronze"]

    n_meridians = 16
    r_base = 12.8
    r_oculus = 3.70  # 7.40 m wide open Sky Oculus letting True-Earth Sun & Moon pour straight into the Rotunda!
    # Elevation angles from 8 deg (drum cornice) up to 73 deg (oculus lip -> R = 12.8 * cos(73) ~= 3.74 m)
    rings = [8.0, 22.0, 36.0, 50.0, 62.0, 73.0]

    # 1. Coffered inner dome panels + stepped exterior patina shell between the 16 meridians
    for ri in range(len(rings) - 1):
        a0 = math.radians(rings[ri])
        a1 = math.radians(rings[ri + 1])
        am = 0.5 * (a0 + a1)
        r_mid = r_base * math.cos(am)
        z_mid = r_base * math.sin(am) - r_base * math.sin(math.radians(rings[0]))
        arc_h = r_base * (a1 - a0) + 0.16
        for k in range(n_meridians):
            th = (k + 0.5) * (2.0 * math.pi / n_meridians)
            seg_w = 2.0 * r_mid * math.sin(math.pi / n_meridians) + 0.18
            # Inner coffered limestone dome panel (rot_y = -am tilts panels INWARD toward the central Sky Oculus!)
            add_box(bm, r_mid * math.cos(th), r_mid * math.sin(th), z_mid,
                    0.58, seg_w, arc_h * 1.08, mat_idx=0, rot_y=-am, rot_z=th)
            # Outer ribbed heritage lead-bronze dome shell
            r_ext = r_mid + 0.72
            add_box(bm, r_ext * math.cos(th), r_ext * math.sin(th), z_mid + 0.25,
                    0.44, seg_w * 1.08, arc_h * 1.10, mat_idx=2, rot_y=-am, rot_z=th)

    # 2. 16 Sculpted Interior Travertine Meridian Structural Ribs sweeping from drum up to Oculus compression ring
    for k in range(n_meridians):
        th = k * (2.0 * math.pi / n_meridians)
        for ri in range(len(rings) - 1):
            a0 = math.radians(rings[ri])
            a1 = math.radians(rings[ri + 1])
            am = 0.5 * (a0 + a1)
            r_rib = (r_base - 0.34) * math.cos(am)
            z_rib = r_base * math.sin(am) - r_base * math.sin(math.radians(rings[0]))
            arc_h = r_base * (a1 - a0) + 0.16
            add_box(bm, r_rib * math.cos(th), r_rib * math.sin(th), z_rib,
                    0.44, 0.42, arc_h * 1.06, mat_idx=1, rot_y=-am, rot_z=th)

    # 3. 5 Horizontal Coffer Compression Rings + Iconic Gilded-Bronze Sky Oculus Crown Ring!
    z_oculus = r_base * math.sin(math.radians(rings[-1])) - r_base * math.sin(math.radians(rings[0]))
    for k in range(24):
        th = (k + 0.5) * (2.0 * math.pi / 24.0)
        seg_w = 2.0 * r_oculus * math.sin(math.pi / 24.0) + 0.10
        add_box(bm, r_oculus * math.cos(th), r_oculus * math.sin(th), z_oculus,
                0.76, seg_w, 0.56, mat_idx=3, rot_z=th)
        # Base drum entablature cornice ring (Z = 0)
        seg_b = 2.0 * r_base * math.sin(math.pi / 24.0) + 0.24
        add_box(bm, r_base * math.cos(th), r_base * math.sin(th), 0.10,
                1.45, seg_b, 0.68, mat_idx=1, rot_z=th)

    finish_and_export("SM_ROT_OculusDome", bm, mats)


def build_corinthian_bay():
    """4.95 m wide x 1.20 m deep x 8.40 m tall classical Pantheon colonnade bay (Porphyry monolithic columns)."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_ROT_Travertine", "M_ROT_ImperialPorph", "M_ROT_AgedBronze"]

    # Twin monolithic Imperial Porphyry columns flanking a 3.45 m walkable opening!
    for sx in (-1.0, 1.0):
        px = sx * 2.15
        # Stepped Travertine plinth & Attic torus base
        add_box(bm, px, 0.0, 0.34, 0.92, 0.92, 0.68, mat_idx=0)
        add_cyl(bm, px, 0.0, 0.78, 0.42, 0.38, 0.20, segs=16, mat_idx=0)
        add_cyl(bm, px, 0.0, 0.92, 0.38, 0.35, 0.10, segs=16, mat_idx=2)
        # Monolithic Imperial Porphyry shaft (Z = 0.97..6.55 m)
        add_cyl(bm, px, 0.0, 3.76, 0.34, 0.30, 5.58, segs=18, mat_idx=1)
        # Gilded-bronze Corinthian astragal & carved travertine acanthus capital + abacus
        add_cyl(bm, px, 0.0, 6.60, 0.32, 0.36, 0.12, segs=16, mat_idx=2)
        add_cyl(bm, px, 0.0, 6.92, 0.33, 0.48, 0.56, segs=16, mat_idx=0)
        add_box(bm, px, 0.0, 7.28, 0.98, 0.98, 0.18, mat_idx=0)

    # Full Classical Entablature (Architrave + Frieze + Projecting Dentil Cornice, Z = 7.37..8.40 m)
    add_box(bm, 0.0, 0.0, 7.62, 4.98, 0.98, 0.50, mat_idx=0)
    add_box(bm, 0.0, 0.0, 7.98, 4.98, 0.88, 0.28, mat_idx=1)  # Porphyry frieze band!
    add_box(bm, 0.0, 0.0, 8.26, 5.04, 1.24, 0.30, mat_idx=0)
    # Carved bronze rosettes along the frieze
    for rx in (-1.35, 0.0, 1.35):
        add_cyl(bm, rx, 0.46, 7.98, 0.13, 0.13, 0.08, segs=12, mat_idx=2, rot_x=math.pi * 0.5)

    finish_and_export("SM_ROT_CorinthianBay", bm, mats)


def build_pantheon_portico():
    """14.4 m wide x 5.2 m deep x 12.8 m tall monumental Pantheon Octostyle Triangular Pediment Portico."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_ROT_Travertine", "M_ROT_ImperialPorph", "M_ROT_CofferedStone", "M_ROT_AgedBronze"]

    # 6 Colossal Monolithic Columns across the front (Y = -2.1 m) + 4 return columns (Y = +1.8 m)
    # Wide 4.2 m central processional opening straight into the Rotunda!
    front_xs = (-6.2, -3.9, -2.1, 2.1, 3.9, 6.2)
    for cx in front_xs:
        add_box(bm, cx, -2.0, 0.42, 1.15, 1.15, 0.84, mat_idx=0)
        add_cyl(bm, cx, -2.0, 4.35, 0.44, 0.39, 7.05, segs=18, mat_idx=1)
        add_cyl(bm, cx, -2.0, 8.15, 0.42, 0.62, 0.62, segs=16, mat_idx=0)
        add_box(bm, cx, -2.0, 8.54, 1.24, 1.24, 0.20, mat_idx=0)
    for cx in (-6.2, -2.1, 2.1, 6.2):
        add_box(bm, cx, 1.8, 0.42, 1.15, 1.15, 0.84, mat_idx=0)
        add_cyl(bm, cx, 1.8, 4.35, 0.44, 0.39, 7.05, segs=18, mat_idx=0)
        add_cyl(bm, cx, 1.8, 8.15, 0.42, 0.62, 0.62, segs=16, mat_idx=0)
        add_box(bm, cx, 1.8, 8.54, 1.24, 1.24, 0.20, mat_idx=0)

    # Coffered Portico Ceiling & Classical Entablature (Z = 8.64..9.95 m)
    add_box(bm, 0.0, -0.1, 9.25, 14.4, 5.20, 1.22, mat_idx=0)
    add_box(bm, 0.0, -0.1, 8.66, 13.6, 4.60, 0.16, mat_idx=2)  # Coffered underside!
    add_box(bm, 0.0, -2.72, 9.30, 13.8, 0.16, 0.64, mat_idx=3)  # Gilded frieze inscription tablet!
    add_box(bm, 0.0, -0.1, 9.96, 15.0, 5.60, 0.28, mat_idx=0)

    # Monumental Classical Triangular Pediment (Z = 10.10..12.80 m) stepped smoothly with raking cornices!
    for k in range(10):
        t = k / 10.0
        w = 14.4 * (1.0 - t)
        add_box(bm, 0.0, -0.1, 10.22 + k * 0.26, max(w, 0.8), 4.90, 0.28, mat_idx=0)
    # Raking side cornice bars framing the triangular tympanum
    slope = math.atan2(2.65, 7.45)
    for sx in (-1.0, 1.0):
        add_box(bm, sx * 3.75, -0.1, 11.48, 7.95, 5.45, 0.32, mat_idx=0, rot_y=sx * slope)
    # Gilded Bronze Pantheon Laurel Wreath & Sun Medallion on BOTH pediment faces!
    add_cyl(bm, 0.0, -2.62, 11.05, 0.88, 0.88, 0.18, segs=20, mat_idx=3, rot_x=math.pi * 0.5)
    add_cyl(bm, 0.0,  2.42, 11.05, 0.88, 0.88, 0.18, segs=20, mat_idx=3, rot_x=math.pi * 0.5)
    add_box(bm, 0.0,  2.54,  9.30, 13.8, 0.16, 0.64, mat_idx=3)

    finish_and_export("SM_ROT_PantheonPortico", bm, mats)


def build_triumphal_arch():
    """7.60 m wide x 1.80 m deep x 9.80 m tall barrel-vaulted cruciform Triumphal Apse Arch (walkable!)."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_ROT_Travertine", "M_ROT_CofferedStone", "M_ROT_ImperialPorph", "M_ROT_AgedBronze"]

    # Massive flanking Travertine triumphal piers leaving a generous 4.80 m wide x 7.20 m tall barrel arch!
    for sx in (-1.0, 1.0):
        px = sx * 3.10
        add_box(bm, px, 0.0, 3.60, 1.40, 1.80, 7.20, mat_idx=0)
        add_box(bm, px, 0.0, 0.45, 1.62, 2.02, 0.90, mat_idx=0)
        # Engaged porphyry columns on both faces of each pier
        for sy in (-0.96, 0.96):
            add_cyl(bm, px, sy, 3.60, 0.26, 0.24, 5.80, segs=14, mat_idx=2)
        add_box(bm, px, 0.0, 4.92, 1.62, 1.98, 0.22, mat_idx=0)

    # Coffered semicircular Triumphal Barrel Arch (radius 2.45 m, springline Z = 4.95 m -> apex 7.40 m)
    add_round_arch(bm, 0.0, 0.0, 4.95, radius=2.45, depth=1.78, thick=0.42, segs=14, mat_idx=1)
    # Spandrel masonry & Attic entablature crown (Z = 7.40..9.80 m)
    add_box(bm, 0.0, 0.0, 8.60, 7.60, 1.76, 2.36, mat_idx=0)
    add_box(bm, 0.0, 0.0, 9.76, 8.00, 2.10, 0.32, mat_idx=0)
    for sx in (-1.0, 1.0):
        add_box(bm, sx * 2.55, 0.0, 6.45, 1.45, 1.68, 2.20, mat_idx=0)
        add_box(bm, sx * 1.65, 0.0, 7.15, 1.10, 1.68, 0.95, mat_idx=0)
    # Gilded keystone emblem
    add_box(bm, 0.0, 0.0, 7.52, 0.56, 2.02, 0.72, mat_idx=3)

    finish_and_export("SM_ROT_TriumphalArch", bm, mats)


def build_celestial_astrolabe():
    """4.40 m dia x 4.80 m tall Old-World Gilded-Brass Celestial Armillary Sphere on a chest-high marble basin."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_ROT_Travertine", "M_ROT_ImperialPorph", "M_ROT_AgedBronze", "M_ROT_WroughtIron"]

    # Octagonal stepped Travertine & Imperial Porphyry chest-high cover pedestal (Z = 0..1.02 m)
    add_cyl(bm, 0.0, 0.0, 0.14, 2.25, 2.20, 0.28, segs=8, mat_idx=0)
    add_cyl(bm, 0.0, 0.0, 0.58, 1.65, 1.62, 0.66, segs=8, mat_idx=1)
    add_cyl(bm, 0.0, 0.0, 0.96, 1.82, 1.82, 0.14, segs=8, mat_idx=0)
    # Central bronze meridian cradle pillar
    add_cyl(bm, 0.0, 0.0, 1.55, 0.42, 0.24, 1.10, segs=16, mat_idx=2)

    # 3 Interlocking Gilded-Brass Celestial Armillary Rings (Ecliptic, Equatorial, Meridian) at Z = 3.15 m!
    cz = 3.15
    for ring_r, rx, ry, rz in (
        (1.48, 0.0, 0.0, 0.0),          # Equatorial horizontal ring
        (1.42, math.pi * 0.5, 0.0, 0.0), # North-South Meridian ring
        (1.36, math.radians(23.5), math.radians(66.5), 0.35),  # Tilted Ecliptic zodiac ring
        (1.26, math.pi * 0.5, 0.0, math.pi * 0.5),             # East-West Colure ring
    ):
        segs = 24
        for k in range(segs):
            a = k * (2.0 * math.pi / segs)
            p = Vector((ring_r * math.cos(a), ring_r * math.sin(a), 0.0))
            rot_m = Matrix.Rotation(rz, 3, 'Z') @ Matrix.Rotation(ry, 3, 'Y') @ Matrix.Rotation(rx, 3, 'X')
            pw = rot_m @ p + Vector((0.0, 0.0, cz))
            # Tangent vector for clean ring alignment
            p2 = rot_m @ Vector((ring_r * math.cos(a + 0.1), ring_r * math.sin(a + 0.1), 0.0)) + Vector((0.0, 0.0, cz))
            d = (p2 - pw).normalized()
            yaw = math.atan2(d.y, d.x)
            pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
            seg_l = 2.0 * ring_r * math.sin(math.pi / segs) + 0.04
            add_box(bm, pw.x, pw.y, pw.z, seg_l, 0.09, 0.14, mat_idx=2, rot_y=pitch, rot_z=yaw)

    # Central celestial polar axis & glowing gilded sun/earth core
    add_cyl(bm, 0.0, 0.0, cz, 0.045, 0.045, 3.15, segs=10, mat_idx=3, rot_y=math.radians(23.5))
    add_cyl(bm, 0.0, 0.0, cz, 0.32, 0.32, 0.32, segs=16, mat_idx=2)

    finish_and_export("SM_ROT_CelestialAstrolabe", bm, mats)


def build_bronze_brazier():
    """1.05 m x 1.95 m classical 3-legged Roman cast-bronze sanctuary tripod brazier with 1900K glowing bowl."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_ROT_WroughtIron", "M_ROT_AgedBronze", "M_ROT_CandleGlass"]

    # Heavy circular Travertine/Iron tripod ring base + 3 curved bronze legs
    add_cyl(bm, 0.0, 0.0, 0.08, 0.50, 0.46, 0.16, segs=12, mat_idx=0)
    for k in range(3):
        a = k * (2.0 * math.pi / 3.0)
        add_box(bm, 0.34 * math.cos(a), 0.34 * math.sin(a), 0.85, 0.09, 0.09, 1.56, mat_idx=1, rot_y=0.06, rot_z=a)
    add_cyl(bm, 0.0, 0.0, 0.92, 0.36, 0.36, 0.08, segs=16, mat_idx=0)
    # Sculpted shallow cast-bronze fire basin + glowing 1900K ember core
    add_cyl(bm, 0.0, 0.0, 1.66, 0.32, 0.54, 0.28, segs=18, mat_idx=1)
    add_cyl(bm, 0.0, 0.0, 1.82, 0.42, 0.28, 0.16, segs=14, mat_idx=2)

    finish_and_export("SM_ROT_BronzeBrazier", bm, mats)


def build_exedra_bench():
    """3.40 m x 0.85 m x 0.95 m sculpted Travertine & Imperial Porphyry classical museum bench (waist-high cover)."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_ROT_Travertine", "M_ROT_ImperialPorph", "M_ROT_AgedBronze"]

    add_box(bm, 0.0, 0.0, 0.46, 3.36, 0.72, 0.14, mat_idx=0)
    add_box(bm, 0.0, -0.32, 0.72, 3.36, 0.12, 0.46, mat_idx=1)  # Porphyry backrest panel!
    add_box(bm, 0.0, -0.32, 0.96, 3.44, 0.18, 0.08, mat_idx=0)  # Carved cap moulding
    for sx in (-1.35, 0.0, 1.35):
        add_box(bm, sx, 0.0, 0.22, 0.24, 0.66, 0.44, mat_idx=0)
        add_box(bm, sx, 0.35, 0.22, 0.20, 0.08, 0.38, mat_idx=2)

    finish_and_export("SM_ROT_MarbleExedraBench", bm, mats)


def build_gallery_balustrade():
    """4.60 m x 0.36 m x 1.04 m classical turned Travertine & Bronze Whispering Gallery balustrade."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_ROT_Travertine", "M_ROT_AgedBronze"]

    add_box(bm, 0.0, 0.0, 0.12, 4.60, 0.34, 0.24, mat_idx=0)  # solid lower plinth curb
    add_box(bm, 0.0, 0.0, 0.98, 4.64, 0.36, 0.12, mat_idx=0)  # coping handrail
    add_box(bm, 0.0, 0.0, 1.05, 4.62, 0.10, 0.05, mat_idx=1)  # bronze rail strip
    for k in range(11):
        bx = -2.0 + k * 0.40
        add_cyl(bm, bx, 0.0, 0.58, 0.065, 0.055, 0.68, segs=10, mat_idx=0)
    for sx in (-2.26, 2.26):
        add_box(bm, sx, 0.0, 0.56, 0.24, 0.38, 0.96, mat_idx=0)

    finish_and_export("SM_ROT_GalleryBalustrade", bm, mats)


if __name__ == "__main__":
    print(f"Sculpting Old-World Pantheon & Crystal Rotunda FBX kit -> {OUT_DIR}")
    build_oculus_dome()
    build_corinthian_bay()
    build_pantheon_portico()
    build_triumphal_arch()
    build_celestial_astrolabe()
    build_bronze_brazier()
    build_exedra_bench()
    build_gallery_balustrade()
    print("DONE")
