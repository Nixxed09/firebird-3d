"""Blender 4.5 generator: Lived-in Tartarian Luxury Marble Courtyard Dressing Kit.

Exports FBX meshes into art/meshes/decor/:
  - SM_FB_MarbleUrn.fbx      (Classical fluted Carrara Medici pedestal urn with bronze handles & dark cypress topiary)
  - SM_FB_CoatOfArms.fbx     (Carved stone-and-bronze framed Tartarian Heraldic Coat-of-Arms medallion)
  - SM_FB_GuildSign.fbx      (Framed Beaux-Arts bronze & marble Guild Signboard with cornice brackets)
  - SM_FB_PlinthDressing.fbx (Lived-in tabletop vignette: draped dark linen runner, stacked guild ledgers, brass lamp & spyglass)
"""
import math
import os
import bpy
import bmesh

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "art", "meshes", "decor"))
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    return m


def add_box(bm, x0, x1, y0, y1, z0, z1, mat_idx=0, bevel_w=0.0):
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
    return faces


def box_uv(obj, scale=0.6):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                loop[uv].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv].uv = (co.x * scale, co.z * scale)
    bm.to_mesh(obj.data)
    bm.free()


def export_fbx(obj, filename):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    path = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.fbx(
        filepath=path,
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
    print("EXPORTED:", path)


def build_marble_urn():
    """Sleek classical fluted Carrara Medici tazza bowl (H = 0.42 m, low profile so it never blocks sightlines)
    Slot 0: Carrara Marble, Slot 1: Antique Bronze Rings/Finial, Slot 2: Dark Charcoal Interior Basin."""
    clear_scene()
    mesh = bpy.data.meshes.new("SM_FB_MarbleUrn")
    obj = bpy.data.objects.new("SM_FB_MarbleUrn", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(make_mat("M_Carrara"))
    obj.data.materials.append(make_mat("M_Bronze"))
    obj.data.materials.append(make_mat("M_Foliage"))

    bm = bmesh.new()
    # Stepped beveled square marble base
    add_box(bm, -0.18, 0.18, -0.18, 0.18, 0.0, 0.05, mat_idx=0, bevel_w=0.008)
    # Smooth classical Roman tazza pedestal bowl profile (zero boxy handles, zero giant egg!)
    n_seg = 48
    profile = [
        (0.145, 0.05, 0, False), (0.11, 0.09, 1, False), (0.075, 0.14, 0, False),
        (0.095, 0.18, 1, False), (0.19, 0.23, 0, True), (0.26, 0.30, 0, True),
        (0.285, 0.35, 0, False), (0.295, 0.375, 1, False), (0.265, 0.385, 0, False),
        (0.22, 0.34, 2, False), (0.14, 0.30, 2, False), (0.01, 0.29, 2, False),
    ]
    prev = None
    for r, z, mi, fluted in profile:
        ring = []
        for i in range(n_seg):
            ang = 2.0 * math.pi * i / n_seg
            rr = r - (0.010 * abs(math.sin(ang * 14.0)) if fluted else 0.0)
            ring.append(bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), z)))
        if prev:
            for i in range(n_seg):
                j = (i + 1) % n_seg
                f = bm.faces.new((prev[i], prev[j], ring[j], ring[i]))
                f.material_index = mi
                f.smooth = True
        prev = ring

    # Subtle bronze center decorative boss / incense pinecone finial nestled low inside the tazza basin
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.065)
    for v in ret["verts"]:
        v.co.z = v.co.z * 1.15 + 0.34
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = 1
            f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    box_uv(obj, scale=0.8)
    export_fbx(obj, "SM_FB_MarbleUrn.fbx")


def build_framed_plaque(name, w_m, h_m, depth_m, filename):
    """Beaux-Arts framed wall plaque/sign facing +Y (Slot 0: Front Relief Artwork UV 0..1, Slot 1: Carrara Frame, Slot 2: Antique Bronze Trim)."""
    clear_scene()
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(make_mat("M_Face"))
    obj.data.materials.append(make_mat("M_Frame"))
    obj.data.materials.append(make_mat("M_Bronze"))

    bm = bmesh.new()
    hw, hh = w_m * 0.5, h_m * 0.5
    # Backing stone body + beveled marble outer molding frame
    add_box(bm, -hw - 0.07, hw + 0.07, -depth_m, 0.0, -hh - 0.07, hh + 0.07, mat_idx=1, bevel_w=0.014)
    # Bronze inner fillet bezel & crowning cornice cap
    add_box(bm, -hw - 0.03, hw + 0.03, -0.02, 0.022, hh, hh + 0.04, mat_idx=2, bevel_w=0.006)
    add_box(bm, -hw - 0.03, hw + 0.03, -0.02, 0.022, -hh - 0.04, -hh, mat_idx=2, bevel_w=0.006)
    add_box(bm, -hw - 0.04, -hw, -0.02, 0.022, -hh - 0.04, hh + 0.04, mat_idx=2, bevel_w=0.006)
    add_box(bm, hw, hw + 0.04, -0.02, 0.022, -hh - 0.04, hh + 0.04, mat_idx=2, bevel_w=0.006)
    # Crowning overhanging marble cornice shelf on top
    add_box(bm, -hw - 0.12, hw + 0.12, -depth_m, 0.055, hh + 0.06, hh + 0.13, mat_idx=1, bevel_w=0.012)

    # Exact 0..1 UV-mapped relief panel quad facing +Y (outward)
    v0 = bm.verts.new((-hw, 0.008, -hh))
    v1 = bm.verts.new((hw, 0.008, -hh))
    v2 = bm.verts.new((hw, 0.008, hh))
    v3 = bm.verts.new((-hw, 0.008, hh))
    f_art = bm.faces.new((v0, v3, v2, v1))
    f_art.material_index = 0
    f_art.smooth = False

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    # Assign exact 0..1 UVs on Slot 0 face (and box UVs on frame)
    bm2 = bmesh.new()
    bm2.from_mesh(obj.data)
    uv = bm2.loops.layers.uv.verify()
    for f in bm2.faces:
        if f.material_index == 0:
            for loop in f.loops:
                co = loop.vert.co
                u_val = (co.x + hw) / max(w_m, 1e-4)
                v_val = (co.z + hh) / max(h_m, 1e-4)
                loop[uv].uv = (1.0 - u_val, v_val)
        else:
            for loop in f.loops:
                co = loop.vert.co
                loop[uv].uv = (co.x * 0.7, co.z * 0.7)
    bm2.to_mesh(obj.data)
    bm2.free()
    export_fbx(obj, filename)


def build_plinth_dressing():
    """Lived-in 1890s Tartarian terrace plinth vignette (sits flush at Z=0):
    Slot 0: Dark Woven Linen Runner, Slot 1: Antique Bronze Hardware/Lamp/Spyglass, Slot 2: Weathered Leather Ledgers."""
    clear_scene()
    mesh = bpy.data.meshes.new("SM_FB_PlinthDressing")
    obj = bpy.data.objects.new("SM_FB_PlinthDressing", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(make_mat("M_Linen"))
    obj.data.materials.append(make_mat("M_Bronze"))
    obj.data.materials.append(make_mat("M_Leather"))

    bm = bmesh.new()
    # 1. Draped woven cloth runner lying cleanly across center of the marble plinth and hanging slightly down front/back
    add_box(bm, -0.34, 0.34, -0.36, 0.36, 0.002, 0.014, mat_idx=0, bevel_w=0.004)
    add_box(bm, -0.33, 0.33, 0.35, 0.37, -0.18, 0.012, mat_idx=0, bevel_w=0.004)
    add_box(bm, -0.33, 0.33, -0.37, -0.35, -0.18, 0.012, mat_idx=0, bevel_w=0.004)
    # 2. Stacked leather-bound Tartarian guild ledgers with bronze corner clasps (slightly angled naturally!)
    add_box(bm, -0.26, 0.02, -0.16, 0.14, 0.014, 0.064, mat_idx=2, bevel_w=0.006)
    add_box(bm, -0.22, 0.04, -0.12, 0.12, 0.064, 0.104, mat_idx=2, bevel_w=0.005)
    add_box(bm, -0.265, -0.245, -0.14, 0.12, 0.016, 0.062, mat_idx=1, bevel_w=0.002)  # spine clasp
    # 3. Brass table oil lamp / candlestick resting beside the ledgers
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.085, radius2=0.045, depth=0.05)
    for v in ret["verts"]:
        v.co.x += 0.22; v.co.y += 0.04; v.co.z += 0.04
    for v in ret["verts"]:
        for f in v.link_faces: f.material_index = 1; f.smooth = True
    ret2 = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.022, radius2=0.018, depth=0.22)
    for v in ret2["verts"]:
        v.co.x += 0.22; v.co.y += 0.04; v.co.z += 0.16
    for v in ret2["verts"]:
        for f in v.link_faces: f.material_index = 1; f.smooth = True
    ret3 = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.065, radius2=0.045, depth=0.10)
    for v in ret3["verts"]:
        v.co.x += 0.22; v.co.y += 0.04; v.co.z += 0.30
    for v in ret3["verts"]:
        for f in v.link_faces: f.material_index = 1; f.smooth = True
    # 4. Resting brass spyglass cylinder angled across front edge
    ret4 = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.024, radius2=0.032, depth=0.28)
    for v in ret4["verts"]:
        x0, y0, z0 = v.co.x, v.co.y, v.co.z
        v.co.x = z0 * 0.92 + x0 * 0.39 + 0.06
        v.co.y = z0 * 0.39 - x0 * 0.92 - 0.18
        v.co.z = y0 + 0.044
    for v in ret4["verts"]:
        for f in v.link_faces: f.material_index = 1; f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    box_uv(obj, scale=1.2)
    export_fbx(obj, "SM_FB_PlinthDressing.fbx")


if __name__ == "__main__":
    build_marble_urn()
    build_framed_plaque("SM_FB_CoatOfArms", 1.15, 1.15, 0.09, "SM_FB_CoatOfArms.fbx")
    build_framed_plaque("SM_FB_GuildSign", 3.40, 0.84, 0.10, "SM_FB_GuildSign.fbx")
    build_plinth_dressing()
    print("FB_DECOR_MESHES_OK:", OUT_DIR)
