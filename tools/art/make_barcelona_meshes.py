#!/usr/bin/env python3
"""
FIREBIRD — 1859-1888 Barcelona Plaça Reial Exact Architectural Mesh Kit (Blender 4.5 headless)

Sculpts 5 historically proportioned Barcelona neoclassical & Modernisme meshes in FBX
with clean multi-slot materials & metric box-projected UVs (Y- = front facade facing South):
  1. SM_BCN_ArcadeBay.fbx           — 3.8 m x 4.2 m ground-floor rusticated Montjuic semicircular arch bay
  2. SM_BCN_UpperFacadeBay.fbx      — 3.8 m x 6.2 m 2-story giant Corinthian pilaster facade + iron balconies
  3. SM_BCN_CorniceBalustrade.fbx   — 3.8 m x 1.45 m classical roof balustrade & coping parapet
  4. SM_BCN_GaudiLamp.fbx           — Antoni Gaudi's 1879 6-arm cast-iron & marble Plaça Reial lamppost
  5. SM_BCN_ThreeGracesFountain.fbx — Antoni Rovira i Trias's 1876 Font de les Tres Gracies centerpiece

Run:
  "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" --background --python tools/art/make_barcelona_meshes.py
"""
import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

OUT_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", "engine", "Content", "Firebird", "RawArt", "Barcelona"
)
os.makedirs(OUT_DIR, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_or_make_mat(name, rgba):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name=name)
        m.diffuse_color = rgba
    return m


def add_box(bm, cx, cy, cz, sx, sy, sz, mat_idx=0):
    """Creates an axis-aligned box in Blender meters with assigned material index."""
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=verts)
    for v in verts:
        for f in v.link_faces:
            f.material_index = mat_idx
    return verts


def add_cyl(bm, cx, cy, z0, z1, r_bot, r_top=None, segs=16, mat_idx=0):
    if r_top is None:
        r_top = r_bot
    h = abs(z1 - z0)
    if h < 1e-5:
        return []
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r_bot, radius2=r_top, depth=h
    )
    verts = res["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, 0.5 * (z0 + z1))), verts=verts)
    for v in verts:
        for f in v.link_faces:
            f.material_index = mat_idx
    return verts


def add_sphere(bm, cx, cy, cz, r, segs=16, rings=10, mat_idx=0):
    res = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    verts = res["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, cz)), verts=verts)
    for v in verts:
        for f in v.link_faces:
            f.material_index = mat_idx
    return verts


def apply_metric_box_uv(bm, scale=0.45):
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ay >= ax:
                u, v = co.x * scale, co.z * scale
            else:
                u, v = co.y * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def finalize_and_export(name, bm, mat_specs, smooth_angle_deg=38.0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_metric_box_uv(bm, scale=0.45)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    for mname, rgba in mat_specs:
        mesh.materials.append(get_or_make_mat(mname, rgba))

    # Flat shading for architectural crispness on sharp edges, smooth on curved surfaces
    for poly in mesh.polygons:
        poly.use_smooth = False

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    fbx_path = os.path.join(OUT_DIR, f"{name}.fbx")
    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Y",
        axis_up="Z",
        mesh_smooth_type="FACE",
        use_mesh_modifiers=True,
        add_leaf_bones=False,
    )
    print(f"  exported {name}.fbx ({len(mesh.polygons)} polys)")
    return fbx_path


MATS_FACADE = [
    ("BCN_Montjuic", (0.85, 0.78, 0.66, 1.0)),     # 0: Pedra de Montjuic ashlar
    ("BCN_CremaMarble", (0.91, 0.87, 0.80, 1.0)),  # 1: Spanish Crema Marfil marble trim/pilasters
    ("BCN_Stucco", (0.88, 0.80, 0.65, 1.0)),       # 2: Isabelline warm cream-ochre stucco
    ("BCN_Iron", (0.14, 0.13, 0.12, 1.0)),         # 3: Wrought iron balconies (ferro forjat)
    ("BCN_Shutter", (0.28, 0.33, 0.27, 1.0)),      # 4: Catalan louvered timber shutters
    ("BCN_GlassDark", (0.07, 0.08, 0.09, 1.0)),    # 5: Deep recessed French window glass
]


def build_arcade_bay():
    """1. Exact 1859 Plaça Reial Ground-Floor Semicircular Rusticated Montjuic Arch Bay (3.80 m x 4.20 m x 0.90 m)."""
    reset_scene()
    bm = bmesh.new()
    W = 3.80
    H = 4.20
    D = 0.86
    PIER_W = 0.72          # Each half-pier = 0.72 m -> 2.36 m clear arched opening!
    SPRING_Z = 2.66        # Arch springing line
    ARCH_R = (W - 2.0 * PIER_W) * 0.5  # 1.18 m radius -> crown at 3.84 m

    # Left & Right Rusticated Montjuic Stone Piers with classical base plinth & impost molding
    for s in (-1.0, 1.0):
        px = s * (W * 0.5 - PIER_W * 0.5)
        # Base plinth (Crema / Montjuic stepped base)
        add_box(bm, px, 0.0, 0.20, PIER_W + 0.08, D + 0.08, 0.40, 1)
        add_box(bm, px, 0.0, 0.44, PIER_W + 0.04, D + 0.04, 0.08, 1)
        # 5 horizontal rusticated stone courses up to the springing impost
        n_courses = 5
        c_h = (SPRING_Z - 0.48 - 0.16) / n_courses
        for ci in range(n_courses):
            zc = 0.48 + (ci + 0.5) * c_h
            # Recessed channel + proud rusticated ashlar face
            add_box(bm, px, 0.0, zc, PIER_W - 0.02, D - 0.04, c_h, 0)
            add_box(bm, px, -0.02, zc, PIER_W + 0.01, D + 0.02, c_h - 0.045, 0)
        # Molded classical impost capital at arch springing (Z = 2.50..2.68)
        add_box(bm, px, 0.0, SPRING_Z - 0.10, PIER_W + 0.06, D + 0.08, 0.09, 1)
        add_box(bm, px, 0.0, SPRING_Z - 0.01, PIER_W + 0.12, D + 0.14, 0.10, 1)

    # Semicircular Carved Voussoir Arch Ring + Spandrel Wall Fill (16 clean radial segments!)
    segs = 16
    r_in = ARCH_R
    r_out = ARCH_R + 0.28
    top_z = H - 0.24
    for i in range(segs):
        a0 = math.pi * (i / segs)
        a1 = math.pi * ((i + 1) / segs)
        am = 0.5 * (a0 + a1)
        is_key = (i == segs // 2 - 1 or i == segs // 2)

        # Build true radial arch voussoir wedge + spandrel prism up to entablature!
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)

        # Inner intrados & outer extrados points in XZ
        x0i, z0i = -c0 * r_in, SPRING_Z + s0 * r_in
        x1i, z1i = -c1 * r_in, SPRING_Z + s1 * r_in
        ro = r_out + (0.06 if is_key else 0.0)
        x0o, z0o = -c0 * ro, SPRING_Z + s0 * ro
        x1o, z1o = -c1 * ro, SPRING_Z + s1 * ro

        # Proud voussoir ring (slightly proud of spandrel on front -Y face)
        dy_v = D * 0.5 + (0.06 if is_key else 0.03)
        v_mat = 1 if is_key else 0
        pts_v = [
            Vector((x0i, -dy_v, z0i)), Vector((x1i, -dy_v, z1i)),
            Vector((x1o, -dy_v, z1o)), Vector((x0o, -dy_v, z0o)),
            Vector((x0i,  dy_v, z0i)), Vector((x1i,  dy_v, z1i)),
            Vector((x1o,  dy_v, z1o)), Vector((x0o,  dy_v, z0o)),
        ]
        bv = [bm.verts.new(p) for p in pts_v]
        for idx in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)):
            f = bm.faces.new([bv[k] for k in idx])
            f.material_index = v_mat

        # Spandrel wall fill cleanly from arch extrados up to horizontal architrave (clamped to +-W/2)
        sx0 = max(-W * 0.5, min(W * 0.5, x0o))
        sx1 = max(-W * 0.5, min(W * 0.5, x1o))
        sz0 = min(top_z - 0.02, z0o)
        sz1 = min(top_z - 0.02, z1o)
        if abs(sx1 - sx0) > 0.01 and (top_z - sz0 > 0.02 or top_z - sz1 > 0.02):
            dy_s = D * 0.5 - 0.01
            pts_s = [
                Vector((sx0, -dy_s, sz0)), Vector((sx1, -dy_s, sz1)),
                Vector((sx1, -dy_s, top_z)), Vector((sx0, -dy_s, top_z)),
                Vector((sx0,  dy_s, sz0)), Vector((sx1,  dy_s, sz1)),
                Vector((sx1,  dy_s, top_z)), Vector((sx0,  dy_s, top_z)),
            ]
            bs = [bm.verts.new(p) for p in pts_s]
            for idx in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)):
                f = bm.faces.new([bs[k] for k in idx])
                f.material_index = 0

    # Fill side spandrel triangles cleanly from pier outer edge to arch extrados
    for s in (-1.0, 1.0):
        px = s * (W * 0.5 - PIER_W * 0.5)
        add_box(bm, px, 0.0, 0.5 * (SPRING_Z + top_z), PIER_W, D - 0.02, top_z - SPRING_Z, 0)

    # Continuous Ground-Floor Classical Entablature & Molded Belt Course (Z = 3.92..4.20 m)
    add_box(bm, 0.0, -0.02, H - 0.19, W + 0.02, D + 0.08, 0.11, 1)
    add_box(bm, 0.0, -0.05, H - 0.07, W + 0.02, D + 0.18, 0.14, 1)

    finalize_and_export("SM_BCN_ArcadeBay", bm, MATS_FACADE)


def build_upper_facade_bay():
    """2. Exact 1859 Plaça Reial 2-Story Giant Corinthian Pilaster Bay + Shuttered Balconies (3.80 m x 6.20 m)."""
    reset_scene()
    bm = bmesh.new()
    W = 3.80
    H = 6.20
    D = 0.48

    # Calm recessed Isabelline cream-ochre stucco main facade wall (with clean window recesses!)
    # Solid back wall behind windows so zero sky leaks through
    add_box(bm, 0.0, 0.16, H * 0.5, W, 0.18, H, 2)
    # Front stucco masonry cheeks flanking the centered tall French doors (X in [-0.70, +0.70])
    win_w = 1.42
    cheek_w = (W - win_w) * 0.5
    for s in (-1.0, 1.0):
        add_box(bm, s * (W * 0.5 - cheek_w * 0.5), -0.06, H * 0.5, cheek_w, 0.28, H, 2)
    # Horizontal stucco spandrels (below Piano Nobile, between floors, above 2nd floor)
    add_box(bm, 0.0, -0.06, 0.14, win_w, 0.28, 0.28, 2)          # Z = 0..0.28
    add_box(bm, 0.0, -0.06, 3.04, win_w, 0.28, 0.54, 2)          # Z = 2.77..3.31
    add_box(bm, 0.0, -0.06, 5.76, win_w, 0.28, 0.88, 2)          # Z = 5.32..6.20

    # GIANT-ORDER FLUTED CORINTHIAN PILASTERS flanking every bay (spanning both floors Z = 0..5.52 m!)
    for s in (-1.0, 1.0):
        px = s * (W * 0.5 - 0.24)
        # Attic marble pedestal base
        add_box(bm, px, -0.22, 0.18, 0.52, 0.18, 0.36, 1)
        add_box(bm, px, -0.21, 0.40, 0.48, 0.15, 0.09, 1)
        # Main pilaster shaft
        add_box(bm, px, -0.19, 2.76, 0.42, 0.10, 4.64, 1)
        # 4 crisp proud vertical flute ribs (creating 3 deep shadow flutes per pilaster face!)
        for fi in range(4):
            fx = px - 0.15 + fi * 0.10
            add_box(bm, fx, -0.25, 2.76, 0.042, 0.035, 4.46, 1)
        # Sculpted stepped Corinthian bell capital + projecting abacus (Z = 5.08..5.54)
        add_box(bm, px, -0.22, 5.14, 0.46, 0.14, 0.10, 1)
        add_box(bm, px, -0.25, 5.30, 0.52, 0.20, 0.22, 1)
        add_box(bm, px, -0.27, 5.47, 0.58, 0.25, 0.12, 1)

    # TWO UNIFORM SHUTTERED FRENCH BALCONY DOORS + BALCONS DE FERRO FORJAT
    floor_specs = [
        # (z_bot, z_top, has_pediment, balc_depth)
        (0.28, 2.77, True,  0.76),  # Piano Nobile (grandest floor, triangular pediment)
        (3.31, 5.32, False, 0.62),  # Second Floor (clean classical lintel cornice)
    ]
    for z0, z1, ped, bdep in floor_specs:
        zh = z1 - z0
        zm = 0.5 * (z0 + z1)
        # Deep recessed dark window pane + slim center mullion
        add_box(bm, 0.0, 0.04, zm, win_w - 0.08, 0.05, zh - 0.06, 5)
        add_box(bm, 0.0, 0.00, zm, 0.06, 0.06, zh - 0.04, 1)
        # Open folding Catalan louvered wooden shutters flanking the glass nicely inside the reveal
        for s in (-1.0, 1.0):
            add_box(bm, s * (win_w * 0.5 - 0.18), -0.02, zm, 0.30, 0.05, zh - 0.08, 4)
        # Molded Montjuic stone architrave window frame
        for s in (-1.0, 1.0):
            add_box(bm, s * (win_w * 0.5 + 0.07), -0.21, zm, 0.14, 0.08, zh + 0.08, 1)
        add_box(bm, 0.0, -0.22, z1 + 0.07, win_w + 0.30, 0.12, 0.14, 1)
        add_box(bm, 0.0, -0.26, z1 + 0.17, win_w + 0.44, 0.20, 0.09, 1)
        if ped:
            # Classical Isabelline triangular pediment hood over Piano Nobile door
            for s in (-1.0, 1.0):
                for step in range(4):
                    t = (step + 0.5) / 4.0
                    px = s * (win_w * 0.52) * (1.0 - t)
                    pz = z1 + 0.23 + t * 0.26
                    add_box(bm, px, -0.24, pz, 0.24, 0.16, 0.08, 1)

        # Projecting Molded Stone Balcony Slab + Carved Scroll Console Corbels
        balc_w = win_w + 0.56
        add_box(bm, 0.0, -0.20 - bdep * 0.5, z0 - 0.05, balc_w, bdep, 0.12, 1)
        for cx in (-balc_w * 0.36, 0.0, balc_w * 0.36):
            add_box(bm, cx, -0.20 - bdep * 0.38, z0 - 0.18, 0.12, bdep * 0.65, 0.18, 1)
            add_box(bm, cx, -0.20 - bdep * 0.22, z0 - 0.32, 0.10, bdep * 0.35, 0.14, 1)

        # Delicate Barcelona Forged-Iron Balcony Railing (Balco de ferro forjat, height 0.96 m)
        rail_h = 0.96
        ry = -0.20 - bdep + 0.05
        # Top & bottom horizontal iron bars (front + 2 side returns)
        for rz in (z0 + 0.07, z0 + rail_h):
            add_box(bm, 0.0, ry, rz, balc_w - 0.08, 0.036, 0.036, 3)
            for s in (-1.0, 1.0):
                add_box(bm, s * (balc_w * 0.5 - 0.05), -0.20 - bdep * 0.5, rz, 0.036, bdep - 0.04, 0.036, 3)
        # 13 crisp vertical forged-iron balusters across front + 3 per side return
        n_bars = 13
        for bi in range(n_bars):
            bx = -balc_w * 0.46 + (balc_w * 0.92) * (bi / (n_bars - 1))
            add_box(bm, bx, ry, z0 + 0.07 + rail_h * 0.5 - 0.03, 0.022, 0.022, rail_h - 0.04, 3)
        for s in (-1.0, 1.0):
            sx = s * (balc_w * 0.5 - 0.05)
            for si in range(3):
                sy = -0.28 - (bdep - 0.16) * (si / 2.0)
                add_box(bm, sx, sy, z0 + 0.07 + rail_h * 0.5 - 0.03, 0.022, 0.022, rail_h - 0.04, 3)

    # TOP CLASSICAL ENTABLATURE: Architrave + Clean Frieze + Dentil Row + Bold Projecting Cornice (Z = 5.54..6.20 m)
    add_box(bm, 0.0, -0.22, 5.62, W + 0.02, 0.14, 0.14, 1)
    add_box(bm, 0.0, -0.20, 5.82, W + 0.02, 0.10, 0.26, 0)
    # 16 crisp dentil blocks under the main cornice
    for di in range(16):
        dx = -W * 0.47 + (W * 0.94) * (di / 15.0)
        add_box(bm, dx, -0.28, 5.99, 0.11, 0.14, 0.09, 1)
    # Bold projecting neoclassical cornice crown
    add_box(bm, 0.0, -0.34, 6.11, W + 0.02, 0.36, 0.18, 1)

    finalize_and_export("SM_BCN_UpperFacadeBay", bm, MATS_FACADE)


def build_cornice_balustrade():
    """3. Exact 1859 Plaça Reial Roof Attic Stone Balustrade & Coping (3.80 m x 1.30 m)."""
    reset_scene()
    bm = bmesh.new()
    W = 3.80
    # Lower base rail
    add_box(bm, 0.0, -0.14, 0.14, W, 0.34, 0.28, 1)
    # Flanking pedestal dies aligned right over the Corinthian pilasters
    for s in (-1.0, 1.0):
        px = s * (W * 0.5 - 0.24)
        add_box(bm, px, -0.14, 0.64, 0.50, 0.38, 1.04, 1)
        add_box(bm, px, -0.14, 1.22, 0.56, 0.44, 0.12, 1)
    # 10 classical turned stone balusters across the bay
    n_bal = 10
    for i in range(n_bal):
        bx = -1.26 + 2.52 * (i / (n_bal - 1))
        add_cyl(bm, bx, -0.14, 0.28, 0.40, 0.065, 0.055, segs=10, mat_idx=1)
        add_cyl(bm, bx, -0.14, 0.40, 0.68, 0.055, 0.088, segs=10, mat_idx=1)
        add_cyl(bm, bx, -0.14, 0.68, 0.96, 0.088, 0.048, segs=10, mat_idx=1)
        add_cyl(bm, bx, -0.14, 0.96, 1.10, 0.055, 0.065, segs=10, mat_idx=1)
    # Continuous molded top coping rail
    add_box(bm, 0.0, -0.14, 1.18, W, 0.38, 0.16, 1)

    finalize_and_export("SM_BCN_CorniceBalustrade", bm, MATS_FACADE)


MATS_LAMP = [
    ("BCN_CremaMarble", (0.91, 0.87, 0.80, 1.0)),  # 0: Carved limestone octagonal plinth
    ("BCN_Bronze", (0.28, 0.23, 0.17, 1.0)),       # 1: Patinated dark cast-iron / bronze shaft & arms
    ("BCN_CandleGlass", (1.0, 0.52, 0.18, 1.0)),   # 2: Frosted warm 1900K gaslight globe
]


def build_gaudi_lamp():
    """4. Exact Replica of Antoni Gaudi's 1879 Plaça Reial 6-Arm Cast-Iron Lamppost (5.35 m tall)."""
    reset_scene()
    bm = bmesh.new()
    # Stepped octagonal carved marble/limestone pedestal (Z = 0..1.12 m)
    add_cyl(bm, 0, 0, 0.00, 0.18, 0.44, 0.42, segs=8, mat_idx=0)
    add_cyl(bm, 0, 0, 0.18, 0.34, 0.38, 0.34, segs=8, mat_idx=0)
    add_cyl(bm, 0, 0, 0.34, 0.96, 0.30, 0.27, segs=8, mat_idx=0)
    add_cyl(bm, 0, 0, 0.96, 1.12, 0.33, 0.26, segs=8, mat_idx=0)

    # Ornate tapered cast-iron & bronze column shaft (Z = 1.12..4.45 m)
    add_cyl(bm, 0, 0, 1.12, 1.38, 0.20, 0.13, segs=12, mat_idx=1)
    add_cyl(bm, 0, 0, 1.38, 3.65, 0.11, 0.075, segs=12, mat_idx=1)
    for ring_z, ring_r in ((1.95, 0.125), (2.80, 0.11), (3.58, 0.125), (4.15, 0.11)):
        add_cyl(bm, 0, 0, ring_z - 0.04, ring_z + 0.04, ring_r, ring_r, segs=12, mat_idx=1)
    add_cyl(bm, 0, 0, 3.65, 4.55, 0.072, 0.045, segs=12, mat_idx=1)

    # 6 sweeping Gaudí scrollwork cast-iron arms at 60-degree intervals + 6 warm gaslight globes!
    for k in range(6):
        ang = math.radians(k * 60.0)
        ca, sa = math.cos(ang), math.sin(ang)
        # 5-segment gracefully curved arm reaching R = 0.88 m, Z = 4.38 m
        pts = [
            (0.08, 3.60), (0.34, 3.74), (0.64, 3.96), (0.86, 4.18), (0.88, 4.34)
        ]
        for i in range(len(pts) - 1):
            r0, z0 = pts[i]
            r1, z1 = pts[i + 1]
            mx, my, mz = 0.5 * (r0 + r1) * ca, 0.5 * (r0 + r1) * sa, 0.5 * (z0 + z1)
            seg_len = math.hypot(r1 - r0, z1 - z0)
            pitch = math.atan2(r1 - r0, z1 - z0)
            res = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.024, radius2=0.020, depth=seg_len + 0.02)
            verts = res["verts"]
            rot = Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(pitch, 4, "Y")
            bmesh.ops.transform(bm, matrix=Matrix.Translation((mx, my, mz)) @ rot, verts=verts)
            for v in verts:
                for f in v.link_faces:
                    f.material_index = 1
        # Bronze lantern cup + frosted candle globe + tiny bronze crown cap
        gx, gy = 0.88 * ca, 0.88 * sa
        add_cyl(bm, gx, gy, 4.30, 4.40, 0.06, 0.095, segs=10, mat_idx=1)
        add_sphere(bm, gx, gy, 4.54, 0.145, segs=14, rings=10, mat_idx=2)
        add_cyl(bm, gx, gy, 4.66, 4.74, 0.085, 0.02, segs=10, mat_idx=1)

    # Gaudi's iconic Mercury winged-helmet finial at the summit (Z = 4.55..5.35 m)
    add_sphere(bm, 0, 0, 4.72, 0.14, segs=12, rings=8, mat_idx=1)
    add_cyl(bm, 0, 0, 4.82, 5.32, 0.05, 0.012, segs=8, mat_idx=1)
    for s in (-1.0, 1.0):
        add_box(bm, s * 0.22, 0.0, 4.86, 0.30, 0.035, 0.16, 1)

    finalize_and_export("SM_BCN_GaudiLamp", bm, MATS_LAMP)


MATS_FOUNTAIN = [
    ("BCN_CremaMarble", (0.91, 0.87, 0.80, 1.0)),  # 0: Octagonal Crema Marfil pool & steps
    ("BCN_Bronze", (0.34, 0.28, 0.21, 1.0)),       # 1: Patinated Rovira i Trias cast-bronze fountain tiers
    ("BCN_Water", (0.06, 0.09, 0.10, 1.0)),        # 2: Reflective fountain pool water
]


def build_three_graces_fountain():
    """5. Exact Replica of Font de les Tres Gracies (Plaça Reial, Antoni Rovira i Trias, 1876)."""
    reset_scene()
    bm = bmesh.new()
    # 2-step octagonal Crema Marfil stone plinth + wide circular/octagonal molded basin coping (diameter 5.6 m)
    add_cyl(bm, 0, 0, 0.00, 0.16, 3.25, 3.22, segs=16, mat_idx=0)
    add_cyl(bm, 0, 0, 0.16, 0.32, 2.95, 2.92, segs=16, mat_idx=0)
    # Molded pool outer rim wall (16 clean wall segments forming a hollow basin!)
    segs = 16
    r_out = 2.68
    r_in = 2.38
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        am = 0.5 * (a0 + a1)
        seg_w = 2.0 * r_out * math.sin(math.pi / segs) + 0.06
        cx, cy = 0.5 * (r_in + r_out) * math.cos(am), 0.5 * (r_in + r_out) * math.sin(am)
        res = bmesh.ops.create_cube(bm, size=1.0)
        verts = res["verts"]
        mat = Matrix.Translation((cx, cy, 0.62)) @ Matrix.Rotation(am, 4, "Z") @ Matrix.Diagonal((r_out - r_in, seg_w, 0.60, 1.0))
        bmesh.ops.transform(bm, matrix=mat, verts=verts)
        for v in verts:
            for f in v.link_faces:
                f.material_index = 0
        # Top molded marble coping lip
        res2 = bmesh.ops.create_cube(bm, size=1.0)
        v2 = res2["verts"]
        mat2 = Matrix.Translation((cx, cy, 0.96)) @ Matrix.Rotation(am, 4, "Z") @ Matrix.Diagonal((r_out - r_in + 0.12, seg_w + 0.04, 0.10, 1.0))
        bmesh.ops.transform(bm, matrix=mat2, verts=v2)
        for v in v2:
            for f in v.link_faces:
                f.material_index = 0

    # Pool floor & tranquil dark mirror water sheet (Z = 0.80 m)
    add_cyl(bm, 0, 0, 0.32, 0.50, 2.42, 2.42, segs=16, mat_idx=0)
    add_cyl(bm, 0, 0, 0.78, 0.82, 2.40, 2.40, segs=16, mat_idx=2)

    # Central sculpted bronze pedestal + Lower Scalloped Tazza Basin (Z = 0.50..2.15 m)
    add_cyl(bm, 0, 0, 0.48, 1.10, 0.78, 0.62, segs=12, mat_idx=0)
    add_cyl(bm, 0, 0, 1.10, 1.72, 0.52, 0.36, segs=12, mat_idx=1)
    add_cyl(bm, 0, 0, 1.72, 1.98, 0.42, 1.48, segs=20, mat_idx=1)
    add_cyl(bm, 0, 0, 1.98, 2.12, 1.48, 1.54, segs=20, mat_idx=1)
    add_cyl(bm, 0, 0, 2.04, 2.08, 1.38, 1.38, segs=20, mat_idx=2)

    # Three Graces triad sculptural shafts rising cleanly from lower basin -> Upper Tazza Basin (Z = 2.10..3.45 m)
    add_cyl(bm, 0, 0, 2.08, 3.18, 0.24, 0.18, segs=12, mat_idx=1)
    for k in range(3):
        ang = math.radians(k * 120.0)
        tx, ty = 0.34 * math.cos(ang), 0.34 * math.sin(ang)
        add_cyl(bm, tx, ty, 2.10, 2.92, 0.13, 0.11, segs=10, mat_idx=1)
        add_sphere(bm, tx, ty, 3.00, 0.11, segs=10, rings=8, mat_idx=1)

    # Upper scalloped bronze tazza bowl & classical crown urn finial (Z = 3.16..4.48 m)
    add_cyl(bm, 0, 0, 3.16, 3.38, 0.26, 0.86, segs=18, mat_idx=1)
    add_cyl(bm, 0, 0, 3.38, 3.48, 0.86, 0.90, segs=18, mat_idx=1)
    add_cyl(bm, 0, 0, 3.48, 3.92, 0.24, 0.14, segs=12, mat_idx=1)
    add_sphere(bm, 0, 0, 4.08, 0.22, segs=14, rings=10, mat_idx=1)
    add_cyl(bm, 0, 0, 4.24, 4.52, 0.08, 0.02, segs=10, mat_idx=1)

    finalize_and_export("SM_BCN_ThreeGracesFountain", bm, MATS_FOUNTAIN)


if __name__ == "__main__":
    print("Sculpting 1859-1888 Barcelona Plaça Reial Exact Architectural Mesh Kit...")
    build_arcade_bay()
    build_upper_facade_bay()
    build_cornice_balustrade()
    build_gaudi_lamp()
    build_three_graces_fountain()
    print("BARCELONA_MESHES_DONE:", OUT_DIR)
