"""Blender 4.5 generator: Sculpted Chiseled Luxury Marble Architectural Kit.

Exports FBX meshes into art/meshes/marble/:
  - SM_FB_FlutedMarbleCol.fbx  (3.8m tall 16-flute concave Doric/Ionic marble column with Attic base & abacus capital)
  - SM_FB_MarblePlinth.fbx     (Chiseled 3-tier beveled luxury marble cover plinth with recessed side coffers)
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "art", "meshes", "marble"))
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    return m


def add_box_uv(bm, x0, x1, y0, y1, z0, z1, mat_idx=0, bevel_w=0.0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    sx, sy, sz = (x1 - x0), (y1 - y0), (z1 - z0)
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    for v in verts:
        v.co.x = v.co.x * sx + cx
        v.co.y = v.co.y * sy + cy
        v.co.z = v.co.z * sz + cz
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
        f.smooth = False
    if bevel_w > 0.0:
        edges = list({e for f in faces for e in f.edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel_w, segments=2, affect='EDGES', clamp_overlap=True)
    return verts


def box_project_uvs(obj, scale=0.5):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()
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
    bm.to_mesh(obj.data)
    bm.free()


def export_fbx(obj, filename):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    out_path = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.fbx(
        filepath=out_path,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
        use_tspace=True,
        bake_space_transform=True,
    )
    print("EXPORTED:", out_path)


def build_fluted_column():
    """3.8m tall 16-flute concave chiseled marble column (Slot 0: Carrara Marble, Slot 1: Nero Base/Astragal)."""
    clear_scene()
    mesh = bpy.data.meshes.new("SM_FB_FlutedMarbleCol")
    obj = bpy.data.objects.new("SM_FB_FlutedMarbleCol", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(make_mat("M_Carrara"))
    obj.data.materials.append(make_mat("M_Nero"))

    bm = bmesh.new()
    # 1. Stepped square Nero Marquina plinth base (Z: 0.00 -> 0.24 m)
    add_box_uv(bm, -0.54, 0.54, -0.54, 0.54, 0.0, 0.16, mat_idx=1, bevel_w=0.015)
    add_box_uv(bm, -0.48, 0.48, -0.48, 0.48, 0.16, 0.25, mat_idx=0, bevel_w=0.014)

    # 2. Attic base torus + scotia + upper torus (lathe rings, Z: 0.25 -> 0.48 m)
    n_seg = 64
    base_profile = [
        (0.46, 0.25), (0.485, 0.29), (0.46, 0.33),
        (0.415, 0.37), (0.445, 0.42), (0.42, 0.46), (0.40, 0.48)
    ]
    prev_ring = None
    for r, z in base_profile:
        ring = [bm.verts.new((r * math.cos(2 * math.pi * i / n_seg), r * math.sin(2 * math.pi * i / n_seg), z)) for i in range(n_seg)]
        if prev_ring:
            for i in range(n_seg):
                j = (i + 1) % n_seg
                f = bm.faces.new((prev_ring[i], prev_ring[j], ring[j], ring[i]))
                f.material_index = 0
                f.smooth = True
        prev_ring = ring

    # 3. 16-Flute Concave Chiseled Column Shaft with subtle classical entasis (Z: 0.48 -> 3.36 m)
    n_flutes = 16
    pts_per_flute = 6   # crisp arris + 5 concave flute curve vertices
    ring_n = n_flutes * pts_per_flute
    z_rings = 14
    shaft_rings = []
    for iz in range(z_rings + 1):
        t = iz / float(z_rings)
        z = 0.48 + t * (3.36 - 0.48)
        # Classical slight entasis taper (0.39m at bottom -> 0.35m at top)
        r_outer = 0.39 - 0.04 * (t ** 1.25)
        # Smooth flute fade-in at bottom & top 6% of shaft (authentic Greek/Roman flute apophyge!)
        flute_env = min(1.0, t / 0.06) * min(1.0, (1.0 - t) / 0.06)
        flute_depth = 0.038 * flute_env
        ring = []
        for fi in range(n_flutes):
            for pi in range(pts_per_flute):
                ang = 2.0 * math.pi * (fi + pi / float(pts_per_flute)) / float(n_flutes)
                # pi==0 is sharp flat arris ridge; pi==1..5 is deep concave semicircle groove
                u_f = pi / float(pts_per_flute)
                if pi == 0:
                    r = r_outer
                else:
                    # Concave semicircle profile inside the flute
                    groove = math.sin(math.pi * (u_f - 0.08) / 0.84) if (0.08 < u_f < 0.92) else 0.0
                    r = r_outer - flute_depth * max(0.0, groove)
                ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        shaft_rings.append(ring)

    for iz in range(z_rings):
        r0, r1 = shaft_rings[iz], shaft_rings[iz + 1]
        for i in range(ring_n):
            j = (i + 1) % ring_n
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.material_index = 0
            # Keep concave grooves smooth and arris edges crisp!
            f.smooth = (i % pts_per_flute) not in (0, pts_per_flute - 1)

    # 4. Necking astragal (dark marble ring) + flared classical echinus capital (Z: 3.36 -> 3.64 m)
    cap_profile = [
        (0.355, 3.36, 1), (0.38, 3.39, 1), (0.355, 3.42, 1),
        (0.37, 3.46, 0), (0.43, 3.53, 0), (0.49, 3.60, 0), (0.50, 3.64, 0)
    ]
    prev_ring = None
    for r, z, mi in cap_profile:
        ring = [bm.verts.new((r * math.cos(2 * math.pi * i / n_seg), r * math.sin(2 * math.pi * i / n_seg), z)) for i in range(n_seg)]
        if prev_ring:
            for i in range(n_seg):
                j = (i + 1) % n_seg
                f = bm.faces.new((prev_ring[i], prev_ring[j], ring[j], ring[i]))
                f.material_index = mi
                f.smooth = True
        prev_ring = ring

    # 5. Beveled square Abacus Capital slab (Z: 3.64 -> 3.80 m)
    add_box_uv(bm, -0.55, 0.55, -0.55, 0.55, 3.64, 3.80, mat_idx=0, bevel_w=0.016)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    box_project_uvs(obj, scale=0.45)
    export_fbx(obj, "SM_FB_FlutedMarbleCol.fbx")


def build_marble_plinth():
    """Chiseled 3-tier luxury marble cover plinth/parapet (1.8m x 0.86m x 1.16m)."""
    clear_scene()
    mesh = bpy.data.meshes.new("SM_FB_MarblePlinth")
    obj = bpy.data.objects.new("SM_FB_MarblePlinth", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(make_mat("M_Carrara"))
    obj.data.materials.append(make_mat("M_Nero"))

    bm = bmesh.new()
    # Tier 1: Stepped polished Nero Marquina base plinth (0.00 -> 0.20 m)
    add_box_uv(bm, -0.92, 0.92, -0.45, 0.45, 0.00, 0.13, mat_idx=1, bevel_w=0.014)
    add_box_uv(bm, -0.86, 0.86, -0.40, 0.40, 0.13, 0.21, mat_idx=1, bevel_w=0.012)
    # Tier 2: Carrara chiseled dado core with projecting corner pilasters & recessed framed coffer panels (0.21 -> 0.98 m)
    add_box_uv(bm, -0.80, 0.80, -0.34, 0.34, 0.21, 0.98, mat_idx=0, bevel_w=0.012)
    # Framed corner pilasters & center stile creating deep shadow-catching chiseled coffers
    for px in (-0.75, 0.0, 0.75):
        add_box_uv(bm, px - 0.10, px + 0.10, -0.39, 0.39, 0.21, 0.98, mat_idx=0, bevel_w=0.010)
    # Horizontal top/bottom molding rails framing the recessed panels
    add_box_uv(bm, -0.84, 0.84, -0.38, 0.38, 0.21, 0.31, mat_idx=0, bevel_w=0.010)
    add_box_uv(bm, -0.84, 0.84, -0.38, 0.38, 0.88, 0.98, mat_idx=0, bevel_w=0.010)
    # Tier 3: Overhanging dark marble necking band + beveled Carrara cornice cap (0.98 -> 1.16 m)
    add_box_uv(bm, -0.88, 0.88, -0.42, 0.42, 0.98, 1.04, mat_idx=1, bevel_w=0.010)
    add_box_uv(bm, -0.94, 0.94, -0.47, 0.47, 1.04, 1.16, mat_idx=0, bevel_w=0.018)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    box_project_uvs(obj, scale=0.55)
    export_fbx(obj, "SM_FB_MarblePlinth.fbx")


if __name__ == "__main__":
    build_fluted_column()
    build_marble_plinth()
    print("FB_MARBLE_MESHES_OK:", OUT_DIR)
