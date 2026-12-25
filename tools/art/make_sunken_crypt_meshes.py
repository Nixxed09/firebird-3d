#!/usr/bin/env python3
"""Blender 4.5 Procedural Sculptor for FIREBIRD — Sunken Cathedral Cloister & Catacomb Crypt (1786 / 1888).

Generates 8 smooth-shaded, watertight, beveled Gothic Cloister & Catacomb FBXs to
engine/Content/Firebird/RawArt/SunkenCrypt/ (1 BU = 1 m, origin = bottom_center):
  1. SM_SC_CloisterBay   (4.8 m x 9.6 m SYMMETRIC open walk-through Gothic pointed-arch cloister bay + upper Triforium!)
  2. SM_SC_CloisterWell  (Carved octagonal Gothic courtyard wellhead fountain with wrought-iron arch & bronze bell!)
  3. SM_SC_CryptPortal   (7.2 m x 8.2 m sunken Gothic descent gatehouse with twin stone obelisks & carved lintel!)
  4. SM_SC_CryptVaultBay (4.8 m x 9.6 m x 5.4 m ribbed underground Gothic groin-vaulted catacomb arch bay!)
  5. SM_SC_Sarcophagus   (Carved limestone & bronze medieval tomb sarcophagus — eerie waist-high Crypt CQB cover!)
  6. SM_SC_TallowBrazier (Forged wrought-iron tripod candle stand with clustered beeswax 1900K tallow candles!)
  7. SM_SC_CloisterLamp  (1888 Parisian wrought-iron courtyard lantern post!)
  8. SM_SC_CryptAltar    (Carved black-marble & bronze Forbidden Relic Altar inside the deep Catacomb Crypt!)
"""
import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "engine", "Content", "Firebird", "RawArt", "SunkenCrypt")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name=name)
    return m


def add_uvs(bm, scale=0.34):
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                loop[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv_layer].uv = (co.x * scale, co.z * scale)


def make_mesh_obj(name, parts):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mat_index = {}
    bm_all = bmesh.new()

    for bm_part, mat_name, uv_scale, is_smooth in parts:
        if mat_name not in mat_index:
            mat_index[mat_name] = len(obj.data.materials)
            obj.data.materials.append(get_mat(mat_name))
        mi = mat_index[mat_name]
        add_uvs(bm_part, uv_scale)
        tmp = bpy.data.meshes.new("_tmp")
        bm_part.to_mesh(tmp)
        bm_part.free()
        for p in tmp.polygons:
            p.material_index = mi
            p.use_smooth = bool(is_smooth)
        bm_all.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)

    bm_all.normal_update()
    bm_all.to_mesh(mesh)
    bm_all.free()
    return obj


def bm_box(cx, cy, cz, sx, sy, sz, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    return bm


def bm_cyl(cx, cy, cz, radius, height, segs=22, r_top=None):
    bm = bmesh.new()
    rt = radius if r_top is None else r_top
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=rt, depth=height)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    return bm


def bm_sphere(cx, cy, cz, rx, ry, rz, segs=22, rings=14):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    bmesh.ops.scale(bm, vec=(rx, ry, rz), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    return bm


def bm_pointed_arch(cx, cy, cz, half_span, rise, thick, depth, segs=12, rot_z=0.0):
    """Gothic pointed lancet arch extruded along Y (depth)."""
    bm = bmesh.new()
    hd = depth * 0.5
    for side in (-1.0, 1.0):
        for i in range(segs):
            t0 = i / float(segs)
            t1 = (i + 1) / float(segs)
            # Pointed Gothic curve: x goes from side*half_span -> 0, z rises smoothly to apex
            x0_in = side * half_span * math.cos(t0 * math.pi * 0.5)
            z0_in = rise * math.sin(t0 * math.pi * 0.5)
            x1_in = side * half_span * math.cos(t1 * math.pi * 0.5)
            z1_in = rise * math.sin(t1 * math.pi * 0.5)

            x0_out = side * (half_span + thick) * math.cos(t0 * math.pi * 0.5)
            z0_out = (rise + thick) * math.sin(t0 * math.pi * 0.5)
            x1_out = side * (half_span + thick) * math.cos(t1 * math.pi * 0.5)
            z1_out = (rise + thick) * math.sin(t1 * math.pi * 0.5)

            pts = [
                Vector((x0_in,  -hd, z0_in)),
                Vector((x0_out, -hd, z0_out)),
                Vector((x1_out, -hd, z1_out)),
                Vector((x1_in,  -hd, z1_in)),
                Vector((x0_in,   hd, z0_in)),
                Vector((x0_out,  hd, z0_out)),
                Vector((x1_out,  hd, z1_out)),
                Vector((x1_in,   hd, z1_in)),
            ]
            vs = [bm.verts.new(p) for p in pts]
            bm.faces.new((vs[0], vs[1], vs[2], vs[3]))
            bm.faces.new((vs[7], vs[6], vs[5], vs[4]))
            bm.faces.new((vs[0], vs[3], vs[7], vs[4]))
            bm.faces.new((vs[1], vs[5], vs[6], vs[2]))
            bm.faces.new((vs[0], vs[4], vs[5], vs[1]))
            bm.faces.new((vs[3], vs[2], vs[6], vs[7]))
    if abs(rot_z) > 1e-5:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_z, 3, 'Z'))
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def export_obj(obj, filename):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    out_path = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.fbx(
        filepath=out_path,
        use_selection=True,
        global_scale=1.0,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z',
        axis_up='Y',
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
        add_leaf_bones=False,
    )
    print(f"  exported {filename} ({os.path.getsize(out_path) // 1024} KB)")


def build_cloister_bay():
    """SM_SC_CloisterBay: 4.8 m x 9.6 m SYMMETRIC open walk-through Gothic pointed-arch cloister bay!
    Ground floor (Z=0..4.2 m): Open 3.4 m wide pointed Gothic cloister arch (walk straight through!).
    Upper gallery (Z=4.2..8.6 m): Open Gothic triforium arcade with slender colonnettes & carved cornice!
    """
    clear_scene()
    parts = []
    # Compound Gothic ground piers (X = +-2.10 m)
    for px in (-2.10, 2.10):
        parts.append((bm_box(px, 0.0, 0.30, 0.86, 0.86, 0.60, bevel=0.04), "M_SC_LutetianStone", 0.34, False))
        parts.append((bm_box(px, 0.0, 2.15, 0.68, 0.68, 3.15, bevel=0.03), "M_SC_LutetianStone", 0.32, False))
        for dy in (-0.36, 0.36):
            parts.append((bm_cyl(px, dy, 2.10, 0.14, 3.10, segs=16), "M_SC_LutetianStone", 0.38, True))
        parts.append((bm_box(px, 0.0, 3.90, 0.88, 0.88, 0.32, bevel=0.03), "M_SC_LutetianStone", 0.36, False))
    # Pointed Gothic arcade arch
    parts.append((bm_pointed_arch(0.0, 0.0, 2.55, 1.72, 1.55, 0.42, 0.72, segs=10), "M_SC_LutetianStone", 0.32, False))
    # Spandrel frieze + 2nd-story stringcourse cornice (Z = 4.20 m)
    parts.append((bm_box(0.0, 0.0, 4.30, 4.84, 0.96, 0.44, bevel=0.04), "M_SC_LutetianStone", 0.30, False))

    # --- 2ND STORY (Z = 4.2..8.6 m): Open Gothic Triforium Gallery with Pointed Lancet Arches ---
    for px in (-2.10, 0.0, 2.10):
        pw = 0.56 if px != 0.0 else 0.36
        parts.append((bm_box(px, 0.0, 6.20, pw, 0.60, 3.40, bevel=0.03), "M_SC_LutetianStone", 0.34, False))
    for ax in (-1.05, 1.05):
        parts.append((bm_pointed_arch(ax, 0.0, 6.80, 0.82, 0.95, 0.28, 0.56, segs=8), "M_SC_LutetianStone", 0.34, False))
    # Upper Gothic parapet & pitched patina-slate cloister roof eaves (Z = 8.4..9.6 m)
    parts.append((bm_box(0.0, 0.0, 8.35, 4.86, 1.08, 0.48, bevel=0.04), "M_SC_LutetianStone", 0.28, False))
    parts.append((bm_box(0.0, 0.0, 9.10, 4.84, 1.48, 1.05, bevel=0.04), "M_SC_PatinaRoof", 0.28, False))
    # Sculpted stone Gothic crocket finials along roofline
    for fx in (-2.10, 0.0, 2.10):
        parts.append((bm_cyl(fx, 0.0, 9.85, 0.18, 0.72, segs=8, r_top=0.04), "M_SC_LutetianStone", 0.40, False))

    obj = make_mesh_obj("SM_SC_CloisterBay", parts)
    export_obj(obj, "SM_SC_CloisterBay.fbx")


def build_cloister_well():
    """SM_SC_CloisterWell: Octagonal Gothic limestone courtyard wellhead with wrought-iron canopy & bronze bell."""
    clear_scene()
    parts = []
    # Stepped octagonal basin + dark reflective well water surface
    parts.append((bm_cyl(0.0, 0.0, 0.14, 1.85, 0.28, segs=8), "M_SC_LutetianStone", 0.38, False))
    parts.append((bm_cyl(0.0, 0.0, 0.68, 1.42, 0.84, segs=8), "M_SC_LutetianStone", 0.38, False))
    parts.append((bm_cyl(0.0, 0.0, 1.12, 1.54, 0.16, segs=8), "M_SC_LutetianStone", 0.38, False))
    parts.append((bm_cyl(0.0, 0.0, 1.04, 1.15, 0.08, segs=16), "M_SC_FloodedMarble", 0.45, True))
    # Four slender forged iron canopy posts + peaked bronze finial spire
    for a in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        parts.append((bm_cyl(1.18 * math.cos(a), 1.18 * math.sin(a), 2.25, 0.06, 2.20, segs=10), "M_SC_WroughtIron", 0.50, True))
    parts.append((bm_cyl(0.0, 0.0, 3.65, 1.48, 0.95, segs=8, r_top=0.14), "M_SC_PatinaRoof", 0.36, False))
    parts.append((bm_cyl(0.0, 0.0, 2.88, 0.24, 0.38, segs=16, r_top=0.14), "M_SC_AgedBronze", 0.50, True))
    parts.append((bm_sphere(0.0, 0.0, 4.30, 0.18, 0.18, 0.22, segs=18, rings=12), "M_SC_AgedBronze", 0.50, True))

    obj = make_mesh_obj("SM_SC_CloisterWell", parts)
    export_obj(obj, "SM_SC_CloisterWell.fbx")


def build_crypt_portal():
    """SM_SC_CryptPortal: 7.2 m wide x 8.2 m tall sunken Gothic descent gatehouse leading into the Catacomb Crypt!
    Clear central stairway opening: 4.0 m wide (X = -2.0..+2.0 m) x 5.2 m tall!
    """
    clear_scene()
    parts = []
    # Heavy flanking dark-basalt & Lutetian stone obelisk piers
    for sx in (-2.75, 2.75):
        parts.append((bm_box(sx, 0.0, 3.40, 1.50, 1.70, 6.80, bevel=0.05), "M_SC_LutetianStone", 0.30, False))
        parts.append((bm_box(sx, 0.0, 0.65, 1.68, 1.88, 1.30, bevel=0.04), "M_SC_CryptBasalt", 0.32, False))
        parts.append((bm_cyl(sx, 0.0, 7.60, 0.56, 1.80, segs=8, r_top=0.08), "M_SC_LutetianStone", 0.36, False))
        parts.append((bm_sphere(sx, 0.0, 8.60, 0.18, 0.18, 0.22, segs=18, rings=12), "M_SC_AgedBronze", 0.45, True))
    # Pointed Gothic descent arch spanning X = -2.0..+2.0 m at spring Z = 3.4 m (apex Z = 5.4 m!)
    parts.append((bm_pointed_arch(0.0, 0.0, 3.40, 2.00, 2.00, 0.62, 1.62, segs=12), "M_SC_CryptBasalt", 0.30, False))
    # Carved stone warning entablature & gilded bronze ossuary plaque ("ARRÊTE! C'EST ICI L'EMPIRE DE LA MORT")
    parts.append((bm_box(0.0, 0.0, 6.45, 5.80, 1.54, 1.55, bevel=0.04), "M_SC_LutetianStone", 0.28, False))
    parts.append((bm_box(0.0,  0.82, 6.45, 3.40, 0.12, 0.72, bevel=0.02), "M_SC_AgedBronze", 0.40, False))
    parts.append((bm_box(0.0, -0.82, 6.45, 3.40, 0.12, 0.72, bevel=0.02), "M_SC_AgedBronze", 0.40, False))
    parts.append((bm_box(0.0, 0.0, 7.45, 6.40, 1.92, 0.46, bevel=0.05), "M_SC_PatinaRoof", 0.30, False))

    obj = make_mesh_obj("SM_SC_CryptPortal", parts)
    export_obj(obj, "SM_SC_CryptPortal.fbx")


def build_crypt_vault_bay():
    """SM_SC_CryptVaultBay: 4.8 m long x 9.6 m wide x 5.6 m tall underground ribbed Gothic catacomb vault bay!"""
    clear_scene()
    parts = []
    # Side ossuary walls (Y = +-4.75 m, Z = 0..3.6 m) with heavy basalt stone piers at X = +-2.25 m
    for sy in (-4.75, 4.75):
        parts.append((bm_box(0.0, sy, 1.75, 4.80, 0.48, 3.50), "M_SC_OssuaryWall", 0.34, False))
        for px in (-2.25, 2.25):
            parts.append((bm_box(px, sy * 0.94, 1.90, 0.68, 0.78, 3.80, bevel=0.03), "M_SC_CryptBasalt", 0.32, False))
    # Ribbed pointed Gothic stone tunnel vault arching overhead across Y = -4.8..+4.8 m (Z = 3.2..5.8 m!)
    for rx in (-2.25, 0.0, 2.25):
        parts.append((bm_pointed_arch(rx, 0.0, 3.10, 4.55, 2.55, 0.44, 0.46, segs=12, rot_z=math.pi * 0.5), "M_SC_CryptBasalt", 0.30, False))
    # Watertight basalt vault ceiling cap sealing Z = 5.4..5.9 m so ZERO sunlight leaks into the Catacomb Crypt!
    parts.append((bm_box(0.0, 0.0, 5.72, 4.92, 10.20, 0.46), "M_SC_CryptBasalt", 0.28, False))
    for sy in (-3.65, 3.65):
        parts.append((bm_box(0.0, sy, 4.45, 4.90, 2.75, 2.40), "M_SC_CryptBasalt", 0.28, False))

    obj = make_mesh_obj("SM_SC_CryptVaultBay", parts)
    export_obj(obj, "SM_SC_CryptVaultBay.fbx")


def build_sarcophagus():
    """SM_SC_Sarcophagus: Carved medieval limestone & bronze crypt tomb (2.3 m x 1.1 m x 1.18 m waist-high cover!)."""
    clear_scene()
    parts = []
    parts.append((bm_box(0.0, 0.0, 0.14, 2.34, 1.14, 0.28, bevel=0.03), "M_SC_CryptBasalt", 0.40, False))
    parts.append((bm_box(0.0, 0.0, 0.62, 2.08, 0.94, 0.72, bevel=0.03), "M_SC_LutetianStone", 0.40, False))
    # Sculpted gabled tomb lid + bronze effigy crest
    parts.append((bm_box(0.0, 0.0, 1.06, 2.24, 1.08, 0.22, bevel=0.04), "M_SC_LutetianStone", 0.40, False))
    parts.append((bm_box(0.0, 0.0, 1.21, 1.65, 0.48, 0.12, bevel=0.02), "M_SC_AgedBronze", 0.45, False))

    obj = make_mesh_obj("SM_SC_Sarcophagus", parts)
    export_obj(obj, "SM_SC_Sarcophagus.fbx")


def build_tallow_brazier():
    """SM_SC_TallowBrazier: Forged wrought-iron Gothic tripod candelabrum with clustered 1900K tallow candles."""
    clear_scene()
    parts = []
    parts.append((bm_cyl(0.0, 0.0, 0.08, 0.38, 0.16, segs=12, r_top=0.14), "M_SC_WroughtIron", 0.50, True))
    parts.append((bm_cyl(0.0, 0.0, 0.88, 0.06, 1.48, segs=12, r_top=0.045), "M_SC_WroughtIron", 0.50, True))
    parts.append((bm_cyl(0.0, 0.0, 1.64, 0.16, 0.12, segs=16, r_top=0.34), "M_SC_AgedBronze", 0.50, True))
    # 5 clustered beeswax candles + glowing 1900K candle flame tips!
    for cx, cy, ch in ((0.0, 0.0, 0.42), (-0.14, 0.09, 0.32), (0.14, 0.09, 0.34), (-0.12, -0.12, 0.28), (0.12, -0.12, 0.30)):
        parts.append((bm_cyl(cx, cy, 1.68 + ch * 0.5, 0.042, ch, segs=12), "M_SC_LutetianStone", 0.60, True))
        parts.append((bm_sphere(cx, cy, 1.72 + ch, 0.055, 0.055, 0.09, segs=16, rings=10), "M_SC_CandleGlass", 0.60, True))

    obj = make_mesh_obj("SM_SC_TallowBrazier", parts)
    export_obj(obj, "SM_SC_TallowBrazier.fbx")


def build_cloister_lamp():
    """SM_SC_CloisterLamp: 1888 Parisian wrought-iron cloister courtyard lantern (3.8 m tall, 1900K warm globe)."""
    clear_scene()
    parts = []
    parts.append((bm_cyl(0.0, 0.0, 0.35, 0.32, 0.70, segs=10, r_top=0.22), "M_SC_WroughtIron", 0.50, False))
    parts.append((bm_cyl(0.0, 0.0, 1.95, 0.11, 2.55, segs=16, r_top=0.075), "M_SC_WroughtIron", 0.50, True))
    parts.append((bm_cyl(0.0, 0.0, 3.24, 0.24, 0.16, segs=14), "M_SC_AgedBronze", 0.50, True))
    parts.append((bm_sphere(0.0, 0.0, 3.56, 0.22, 0.22, 0.28, segs=22, rings=14), "M_SC_CandleGlass", 0.50, True))
    parts.append((bm_cyl(0.0, 0.0, 3.92, 0.26, 0.22, segs=12, r_top=0.04), "M_SC_WroughtIron", 0.50, True))

    obj = make_mesh_obj("SM_SC_CloisterLamp", parts)
    export_obj(obj, "SM_SC_CloisterLamp.fbx")


def build_crypt_altar():
    """SM_SC_CryptAltar: Carved black-marble & gilded-bronze Forbidden Relic Altar inside the Catacomb Crypt."""
    clear_scene()
    parts = []
    parts.append((bm_box(0.0, 0.0, 0.18, 2.80, 1.60, 0.36, bevel=0.04), "M_SC_CryptBasalt", 0.36, False))
    parts.append((bm_box(0.0, 0.0, 0.76, 2.20, 1.10, 0.84, bevel=0.03), "M_SC_FloodedMarble", 0.38, False))
    parts.append((bm_box(0.0, 0.0, 1.24, 2.48, 1.32, 0.16, bevel=0.03), "M_SC_AgedBronze", 0.42, False))
    for sx in (-0.98, 0.98):
        parts.append((bm_cyl(sx, 0.0, 1.50, 0.09, 0.36, segs=14), "M_SC_AgedBronze", 0.50, True))
        parts.append((bm_sphere(sx, 0.0, 1.76, 0.09, 0.09, 0.13, segs=16, rings=10), "M_SC_CandleGlass", 0.50, True))

    obj = make_mesh_obj("SM_SC_CryptAltar", parts)
    export_obj(obj, "SM_SC_CryptAltar.fbx")


if __name__ == "__main__":
    print(f"Sculpting Sunken Cathedral Cloister & Catacomb Crypt FBXs in {OUT_DIR} ...")
    build_cloister_bay()
    build_cloister_well()
    build_crypt_portal()
    build_crypt_vault_bay()
    build_sarcophagus()
    build_tallow_brazier()
    build_cloister_lamp()
    build_crypt_altar()
    print("DONE")
