#!/usr/bin/env python3
"""
FIREBIRD — 1888 Barcelona Plaça Reial Props & Life Mesh Kit (Blender 4.5 headless)

Sculpts 5 historically authentic, tasteful 1888 Barcelona plaza & portico props:
  1. SM_BCN_PalmPlanter.fbx   — Iconic Plaça Reial tall slender royal palm in octagonal Crema Marfil marble planter
  2. SM_BCN_PorticoDoor.fbx   — Arched 1888 Catalan cafe/guild walnut-and-glass storefront (lines the inner porxos!)
  3. SM_BCN_CafeSet.fbx       — Marble-top cafe bistro table + 2 slender wrought-iron/walnut chairs + candle lamp
  4. SM_BCN_MarketCanopy.fbx  — Catalan cream-and-terracotta striped linen flower/citrus stall (Day FBHour prop!)
  5. SM_BCN_StoneBench.fbx    — Sculpted 1859 Crema Marfil & wrought-iron plaza bench

Run:
  "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" --background --python tools/art/make_barcelona_props.py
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


def get_mat(name, rgba):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name=name)
        m.diffuse_color = rgba
    return m


def add_box(bm, cx, cy, cz, sx, sy, sz, mat_idx=0, rot_mat=None):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    m = Matrix.Translation((cx, cy, cz))
    if rot_mat is not None:
        m = m @ rot_mat
    m = m @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=verts)
    for v in verts:
        for f in v.link_faces:
            f.material_index = mat_idx
    return verts


def add_cyl(bm, cx, cy, z0, z1, r0, r1=None, segs=12, mat_idx=0):
    if r1 is None:
        r1 = r0
    h = abs(z1 - z0)
    if h < 1e-5:
        return []
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=h)
    verts = res["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, 0.5 * (z0 + z1))), verts=verts)
    for v in verts:
        for f in v.link_faces:
            f.material_index = mat_idx
    return verts


def box_uv(bm, scale=0.6):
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


def export_mesh(name, bm, mat_specs):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    box_uv(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for mname, rgba in mat_specs:
        mesh.materials.append(get_mat(mname, rgba))
    for p in mesh.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    out = os.path.join(OUT_DIR, f"{name}.fbx")
    bpy.ops.export_scene.fbx(
        filepath=out, use_selection=True, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Y", axis_up="Z", mesh_smooth_type="FACE",
        use_mesh_modifiers=True, add_leaf_bones=False
    )
    print(f"  exported {name}.fbx ({len(mesh.polygons)} polys)")


def build_palm_planter():
    """1. Plaça Reial Tall Slender Mediterranean Palm in Octagonal Crema Marfil Marble Planter (9.4 m tall)."""
    reset_scene()
    bm = bmesh.new()
    mats = [
        ("BCN_CremaMarble", (0.91, 0.87, 0.80, 1.0)),  # 0: Marble planter
        ("BCN_PalmBark",    (0.42, 0.35, 0.27, 1.0)),  # 1: Ringed palm trunk & soil
        ("BCN_PalmFrond",   (0.26, 0.36, 0.21, 1.0)),  # 2: Muted Mediterranean olive-palm fronds
    ]
    # Octagonal stepped Crema Marfil planter (diameter 2.0 m, height 0.92 m -> crisp chest-high tactical cover!)
    add_cyl(bm, 0, 0, 0.00, 0.16, 1.12, 1.08, segs=8, mat_idx=0)
    add_cyl(bm, 0, 0, 0.16, 0.78, 0.98, 0.96, segs=8, mat_idx=0)
    add_cyl(bm, 0, 0, 0.78, 0.92, 1.06, 1.08, segs=8, mat_idx=0)
    # Dark soil bed at top of planter
    add_cyl(bm, 0, 0, 0.82, 0.88, 0.86, 0.86, segs=8, mat_idx=1)

    # Graceful slightly curved ringed palm trunk rising Z = 0.86 -> 7.65 m (12 clean tapered drums!)
    segs_t = 12
    z_start, z_end = 0.85, 7.65
    for i in range(segs_t):
        t0 = i / segs_t
        t1 = (i + 1) / segs_t
        z0 = z_start + (z_end - z_start) * t0
        z1 = z_start + (z_end - z_start) * t1
        r0 = 0.27 * (1.0 - 0.36 * t0)
        r1 = 0.27 * (1.0 - 0.36 * t1)
        cx0 = 0.12 * math.sin(t0 * math.pi)
        cx1 = 0.12 * math.sin(t1 * math.pi)
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=r0, radius2=r1, depth=(z1 - z0) + 0.04)
        verts = res["verts"]
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0.5 * (cx0 + cx1), 0.0, 0.5 * (z0 + z1))), verts=verts)
        for v in verts:
            for f in v.link_faces:
                f.material_index = 1

    # Crownshaft bulb at top of trunk
    add_cyl(bm, 0.0, 0.0, 7.45, 7.92, 0.22, 0.16, segs=10, mat_idx=1)

    # 16 Arching Mediterranean Palm Fronds in 2 lush tiers (lower sweeping out + upper arching high!)
    tiers = [
        (8, 7.68, 0.0,   12.0, 2.35, 0.62),  # Lower wide-sweeping fronds
        (8, 7.82, 22.5,  38.0, 1.95, 0.54),  # Upper crown fronds
    ]
    for count, crown_z, az_off, start_pitch_deg, length, width in tiers:
        for k in range(count):
            az = math.radians(k * (360.0 / count) + az_off)
            ca, sa = math.cos(az), math.sin(az)
            # 6 arching blade segments per frond (smooth parabolic droop + pinnate diamond taper!)
            n_seg = 6
            for s in range(n_seg):
                u0 = s / n_seg
                u1 = (s + 1) / n_seg
                um = 0.5 * (u0 + u1)
                # Arch curve in radial-Z plane
                def frond_pt(u):
                    r = 0.12 + u * length
                    z = crown_z + math.sin(math.radians(start_pitch_deg)) * (u * length * 0.72) - (u * u) * (length * 0.52)
                    return r, z
                r0, z0 = frond_pt(u0)
                r1, z1 = frond_pt(u1)
                rm, zm = 0.5 * (r0 + r1), 0.5 * (z0 + z1)
                seg_l = math.hypot(r1 - r0, z1 - z0) + 0.04
                pitch = math.atan2(z1 - z0, r1 - r0)
                # Leaf blade tapers smoothly toward tip; split into V-folded left/right leaflet wings!
                w_seg = width * math.sin(max(0.12, min(0.95, um)) * math.pi)
                for side in (-1.0, 1.0):
                    rot = Matrix.Rotation(az, 4, "Z") @ Matrix.Rotation(-pitch, 4, "Y") @ Matrix.Rotation(side * 0.42, 4, "X")
                    off_local = rot @ Vector((0.0, side * w_seg * 0.28, 0.0))
                    add_box(bm, rm * ca + off_local.x, rm * sa + off_local.y, zm + off_local.z,
                            seg_l, w_seg * 0.58, 0.032, mat_idx=2, rot_mat=rot)

    export_mesh("SM_BCN_PalmPlanter", bm, mats)


def build_portico_door():
    """2. 1888 Barcelona Catalan Arched Walnut & Glass Storefront (2.90 m x 3.45 m — lines inner porxos walls!)."""
    reset_scene()
    bm = bmesh.new()
    mats = [
        ("BCN_Montjuic",     (0.85, 0.78, 0.66, 1.0)),  # 0: Carved stone arch frame
        ("BCN_CatalanWalnut",(0.24, 0.16, 0.10, 1.0)),  # 1: Dark varnished Catalan walnut doors
        ("BCN_GlassDark",    (0.04, 0.05, 0.06, 1.0)),  # 2: Recessed shopfront glass
        ("BCN_Bronze",       (0.32, 0.25, 0.17, 1.0)),  # 3: Brass kickplate, handles & transom bars
    ]
    W, H = 2.86, 3.45
    # Molded Montjuic stone surround jambs & header cornice
    for s in (-1.0, 1.0):
        add_box(bm, s * (W * 0.5 - 0.11), -0.06, H * 0.5, 0.22, 0.22, H, 0)
    add_box(bm, 0.0, -0.08, H - 0.10, W + 0.12, 0.28, 0.20, 0)
    # Recessed dark walnut double storefront doors (Z = 0..2.52 m)
    add_box(bm, 0.0, 0.03, 1.26, W - 0.44, 0.08, 2.52, 1)
    # Brass bottom kickplates + twin glazed upper door panels + center astragal & brass pulls
    add_box(bm, 0.0, -0.02, 0.16, W - 0.48, 0.04, 0.28, 3)
    add_box(bm, 0.0, -0.02, 1.26, 0.09, 0.06, 2.48, 1)
    for s in (-1.0, 1.0):
        add_box(bm, s * 0.56, -0.01, 1.72, 0.84, 0.04, 1.32, 2)
        add_box(bm, s * 0.56, -0.03, 1.72, 0.84, 0.03, 0.035, 3)
        add_box(bm, s * 0.10, -0.06, 1.12, 0.035, 0.06, 0.24, 3)
    # Classical glazed transom bar & brass fanlight muntins (Z = 2.52..3.32 m)
    add_box(bm, 0.0, -0.04, 2.56, W - 0.36, 0.14, 0.11, 1)
    add_box(bm, 0.0, 0.02, 2.96, W - 0.44, 0.06, 0.72, 2)
    for mx in (-0.75, -0.25, 0.25, 0.75):
        add_box(bm, mx, -0.02, 2.96, 0.032, 0.04, 0.70, 3)

    export_mesh("SM_BCN_PorticoDoor", bm, mats)


def build_cafe_set():
    """3. Authentic 1888 Barcelona Portico Marble-Top Cafe Table + 2 Bistro Chairs + Brass Candle."""
    reset_scene()
    bm = bmesh.new()
    mats = [
        ("BCN_CremaMarble",  (0.91, 0.87, 0.80, 1.0)),  # 0: Honed marble bistro tabletop
        ("BCN_Iron",         (0.11, 0.10, 0.10, 1.0)),  # 1: Cast-iron table & chair frames
        ("BCN_CatalanWalnut",(0.25, 0.17, 0.11, 1.0)),  # 2: Bentwood chair seats
        ("BCN_Bronze",       (0.38, 0.29, 0.18, 1.0)),  # 3: Tabletop brass rim & candle lantern
    ]
    # Bistro table (center, height 0.76 m, diameter 0.86 m)
    add_cyl(bm, 0, 0, 0.00, 0.05, 0.28, 0.22, segs=12, mat_idx=1)
    add_cyl(bm, 0, 0, 0.05, 0.72, 0.045, 0.035, segs=10, mat_idx=1)
    add_cyl(bm, 0, 0, 0.72, 0.76, 0.43, 0.43, segs=18, mat_idx=0)
    add_cyl(bm, 0, 0, 0.73, 0.765, 0.44, 0.44, segs=18, mat_idx=3)
    # Miniature brass tabletop candle holder
    add_cyl(bm, 0, 0, 0.765, 0.88, 0.045, 0.025, segs=10, mat_idx=3)
    add_cyl(bm, 0, 0, 0.88, 0.96, 0.038, 0.042, segs=10, mat_idx=0)

    # Two facing Catalan wrought-iron & bentwood bistro chairs at X = +-0.68 m
    for s in (-1.0, 1.0):
        cx = s * 0.68
        # Seat disc (Z = 0.45 m)
        add_cyl(bm, cx, 0, 0.43, 0.465, 0.21, 0.21, segs=12, mat_idx=2)
        # 4 slender iron legs
        for lx in (-0.15, 0.15):
            for ly in (-0.15, 0.15):
                add_cyl(bm, cx + lx, ly, 0.0, 0.44, 0.015, 0.015, segs=6, mat_idx=1)
        # Curved backrest frame on outer edge
        bx = cx + s * 0.18
        for ly in (-0.15, 0.0, 0.15):
            add_cyl(bm, bx, ly, 0.45, 0.86, 0.014, 0.014, segs=6, mat_idx=1)
        add_box(bm, bx, 0.0, 0.86, 0.032, 0.34, 0.05, 2)

    export_mesh("SM_BCN_CafeSet", bm, mats)


def build_market_canopy():
    """4. Authentic 1888 Catalan Striped Linen & Walnut Market Stall (2.60 m x 1.55 m x 2.75 m, Day prop!)."""
    reset_scene()
    bm = bmesh.new()
    mats = [
        ("BCN_CatalanWalnut",(0.24, 0.16, 0.10, 1.0)),  # 0: Walnut market counter & crates
        ("BCN_Iron",         (0.11, 0.10, 0.10, 1.0)),  # 1: Slender wrought-iron awning posts
        ("BCN_MarketAwning", (0.82, 0.56, 0.42, 1.0)),  # 2: Striped cream & terracotta linen awning
        ("BCN_CremaMarble",  (0.91, 0.87, 0.80, 1.0)),  # 3: Marble flower/produce counter slab
    ]
    W, D = 2.60, 1.50
    # Solid waist-high wooden stall counter (Z = 0..0.96 m -> crisp FPS CQB cover!)
    add_box(bm, 0.0, 0.0, 0.46, W - 0.12, D - 0.22, 0.92, 0)
    add_box(bm, 0.0, 0.0, 0.95, W + 0.02, D - 0.12, 0.07, 3)
    # 4 slender wrought-iron corner awning stanchions
    for sx in (-W * 0.47, W * 0.47):
        for sy, top_z in ((-D * 0.46, 2.48), (D * 0.46, 2.74)):
            add_cyl(bm, sx, sy, 0.0, top_z, 0.026, 0.024, segs=8, mat_idx=1)
    # Pitched striped Catalan linen canopy roof + scalloped front valance
    tilt = Matrix.Rotation(math.radians(-10.0), 4, "X")
    add_box(bm, 0.0, 0.0, 2.62, W + 0.26, D + 0.34, 0.05, 2, rot_mat=tilt)
    add_box(bm, 0.0, -D * 0.5 - 0.15, 2.38, W + 0.26, 0.035, 0.22, 2)
    add_box(bm, 0.0,  D * 0.5 + 0.15, 2.64, W + 0.26, 0.035, 0.22, 2)
    # Two neat wooden display trays on the counter
    for cx in (-0.68, 0.68):
        add_box(bm, cx, -0.08, 1.06, 0.78, 0.58, 0.14, 0)

    export_mesh("SM_BCN_MarketCanopy", bm, mats)


def build_stone_bench():
    """5. Sculpted 1859 Plaça Reial Crema Marfil & Wrought-Iron Plaza Bench (2.25 m wide)."""
    reset_scene()
    bm = bmesh.new()
    mats = [
        ("BCN_CremaMarble",  (0.91, 0.87, 0.80, 1.0)),  # 0: Carved Crema Marfil marble bench slab & legs
        ("BCN_Iron",         (0.11, 0.10, 0.10, 1.0)),  # 1: Forged-iron armrest & backrest scrollwork
        ("BCN_CatalanWalnut",(0.25, 0.17, 0.11, 1.0)),  # 2: Warm slatted timber seat rail
    ]
    W = 2.25
    # Sculpted marble scroll pedestal legs
    for sx in (-0.84, 0.84):
        add_box(bm, sx, 0.0, 0.05, 0.20, 0.56, 0.10, 0)
        add_box(bm, sx, 0.0, 0.24, 0.14, 0.46, 0.32, 0)
        add_box(bm, sx, 0.0, 0.42, 0.18, 0.52, 0.07, 0)
    # Molded marble seat slab + timber backrest slats & wrought-iron uprights
    add_box(bm, 0.0, 0.0, 0.48, W, 0.56, 0.08, 0)
    for sx in (-0.98, 0.0, 0.98):
        add_cyl(bm, sx, 0.24, 0.48, 0.90, 0.018, 0.018, segs=8, mat_idx=1)
    for rz in (0.64, 0.76, 0.87):
        add_box(bm, 0.0, 0.22, rz, W - 0.12, 0.032, 0.065, 2)
    # Subtle wrought-iron side armrests
    for sx in (-1.04, 1.04):
        add_box(bm, sx, 0.0, 0.66, 0.035, 0.48, 0.035, 1)
        add_cyl(bm, sx, -0.22, 0.48, 0.66, 0.016, 0.016, segs=8, mat_idx=1)

    export_mesh("SM_BCN_StoneBench", bm, mats)


if __name__ == "__main__":
    print("Sculpting 1888 Barcelona Plaça Reial Props & Life Mesh Kit...")
    build_palm_planter()
    build_portico_door()
    build_cafe_set()
    build_market_canopy()
    build_stone_bench()
    print("BARCELONA_PROPS_DONE")
