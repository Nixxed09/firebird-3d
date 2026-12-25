#!/usr/bin/env python3
"""Blender 4.5 Modular Sculptor for the Restored Old-World Grand Cathedral Kit.

Generates 10 historically proportioned Gothic Cathedral architectural & prop FBX meshes
(all following canonical Firebird/GamesOS conventions: origin=bottom-center, inward=+Y, 1u=1m):
  1. SM_CATH_GothicNaveBay.fbx      (4.60 m x 1.10 m x 8.20 m — clustered piers + walkable pointed Gothic arch)
  2. SM_CATH_ClerestoryBay.fbx      (4.60 m x 0.85 m x 7.20 m — triforium gallery + twin open lancet clerestory)
  3. SM_CATH_VaultRibArch.fbx       (12.40 m x 1.10 m x 5.80 m — soaring pointed ribbed stone nave vault + brass boss)
  4. SM_CATH_RoseFacade.fbx         (14.00 m x 1.40 m x 18.50 m — triple open Gothic portals + 7.2 m Rose Window)
  5. SM_CATH_BellTower.fbx          (5.20 m x 5.20 m x 31.00 m — buttressed Gothic belfry + bronze bell + copper spire)
  6. SM_CATH_FlyingButtress.fbx     (4.80 m x 0.85 m x 14.50 m — exterior flying arch + pinnacle pier)
  7. SM_CATH_PipeOrgan.fbx          (7.60 m x 1.80 m x 11.20 m — carved oak Gothic case + 31 gilded brass pipes)
  8. SM_CATH_RingChandelier.fbx     (3.40 m dia x 4.20 m drop — medieval iron wheel chandelier + 12 tallow candles)
  9. SM_CATH_Candelabra.fbx         (0.85 m x 2.15 m — wrought-iron & bronze 5-candle sanctuary floor candelabra)
 10. SM_CATH_OakPew.fbx             (3.20 m x 0.78 m x 1.05 m — Gothic trefoil carved oak pew, waist-high cover)

Run: blender -b --factory-startup --python tools/art/make_cathedral_meshes.py
"""
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Matrix, Vector

OUT_DIR = Path(__file__).resolve().parent.parent.parent / "engine" / "Content" / "Firebird" / "RawArt" / "Cathedral"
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


def add_pointed_arch_ring(bm, cx, cy, z_spring, half_span, rise, depth, thick, segs=12, mat_idx=1):
    """Builds a true Gothic two-centered pointed arch from stepped voussoir stone segments."""
    # Parametric pointed arch: left side from (-half_span, z_spring) to (0, z_spring + rise)
    for side in (-1.0, 1.0):
        pts = []
        for k in range(segs + 1):
            t = k / float(segs)
            # Smooth Gothic pointed profile: x tapers inward, z rises steeply then meets at pointed apex
            ang = t * (math.pi * 0.5)
            x = cx + side * half_span * math.cos(ang) ** 1.18
            z = z_spring + rise * math.sin(ang) ** 0.86
            pts.append((x, z))
        for k in range(segs):
            x0, z0 = pts[k]
            x1, z1 = pts[k + 1]
            mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            dx, dz = x1 - x0, z1 - z0
            seg_len = math.hypot(dx, dz) + 0.06
            angle = math.atan2(dz, dx)
            add_box(bm, mx, cy, mz, seg_len, depth, thick, mat_idx=mat_idx, rot_y=-angle)


def finish_and_export(name: str, bm: bmesh.types.BMesh, mat_names: list[str]):
    # Box-project clean world-scale UVs (1 UV unit = 2.0 m) so all stone blocks align seamlessly across meshes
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


def build_gothic_nave_bay():
    """4.60 m wide x 1.10 m deep x 8.20 m tall pointed Gothic nave arcade bay with clustered compound piers."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_CATH_Limestone", "M_CATH_CarvedStone", "M_CATH_AgedBronze"]
    bay_w = 4.60
    pier_x = bay_w * 0.5  # 2.30 m
    z_spring = 4.30
    arch_rise = 2.45
    top_z = 8.20

    # Clustered compound piers on left & right edges (half-pier on each side so adjacent bays join cleanly)
    for sx in (-1.0, 1.0):
        px = sx * (pier_x - 0.34)
        # Octagonal molded plinth base
        add_box(bm, px, 0.0, 0.28, 0.72, 1.08, 0.56, mat_idx=1)
        add_box(bm, px, 0.0, 0.62, 0.64, 0.98, 0.14, mat_idx=1)
        # Core limestone pier shaft
        add_box(bm, px, 0.0, 2.46, 0.56, 0.88, 3.60, mat_idx=0)
        # 4 engaged Gothic colonnette shafts around the pier
        for cx_off, cy_off in ((-0.26, 0.0), (0.26, 0.0), (0.0, -0.44), (0.0, 0.44)):
            add_cyl(bm, px + cx_off, cy_off, 2.46, 0.11, 0.11, 3.60, segs=12, mat_idx=1)
        # Stepped foliate Gothic capital & abacus at arch springline
        add_box(bm, px, 0.0, 4.18, 0.74, 1.08, 0.24, mat_idx=1)
        add_box(bm, px, 0.0, 4.34, 0.82, 1.16, 0.12, mat_idx=1)

    # Double-stepped pointed Gothic archivolt rings (outer + recessed inner order!)
    add_pointed_arch_ring(bm, 0.0, 0.0, z_spring, half_span=1.96, rise=arch_rise, depth=0.98, thick=0.28, segs=12, mat_idx=1)
    add_pointed_arch_ring(bm, 0.0, 0.0, z_spring, half_span=1.78, rise=arch_rise - 0.16, depth=0.72, thick=0.22, segs=12, mat_idx=0)

    # Solid limestone spandrel masonry above the pointed arch up to stringcourse cornice (Z = 8.20)
    # Build clean horizontal lintel above apex + left/right spandrel cheeks that NEVER block the pointed opening!
    add_box(bm, 0.0, 0.0, 7.55, bay_w, 0.84, 1.30, mat_idx=0)
    for sx in (-1.0, 1.0):
        # Stepped spandrel filler strictly outside the arch curve
        add_box(bm, sx * 2.04, 0.0, 5.65, 0.52, 0.84, 2.60, mat_idx=0)
        add_box(bm, sx * 1.56, 0.0, 6.45, 0.64, 0.84, 1.40, mat_idx=0)
        add_box(bm, sx * 1.02, 0.0, 6.82, 0.62, 0.84, 0.80, mat_idx=0)
        # Continuous vertical vaulting shaft rising straight up the inner nave face!
        add_cyl(bm, sx * (pier_x - 0.08), 0.46, 4.10, 0.12, 0.12, top_z, segs=12, mat_idx=1)

    # Triforium stringcourse cornice moulding at Z = 8.05..8.20
    add_box(bm, 0.0, 0.0, 8.10, bay_w, 1.12, 0.22, mat_idx=1)
    # Subtle bronze rosette medallion in each spandrel
    for sx in (-1.0, 1.0):
        add_cyl(bm, sx * 1.45, 0.46, 6.50, 0.22, 0.22, 0.08, segs=16, mat_idx=2, rot_x=math.pi * 0.5)

    finish_and_export("SM_CATH_GothicNaveBay", bm, mats)


def build_clerestory_bay():
    """4.60 m wide x 0.85 m deep x 7.20 m tall: lower Triforium gallery + twin open sunlit lancet clerestory."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_CATH_Limestone", "M_CATH_CarvedStone", "M_CATH_StainedGlass"]
    bay_w = 4.60

    # Lower Triforium solid sill wall (Z = 0..1.10) + decorative blind lancet arches (Z = 1.10..2.25)
    add_box(bm, 0.0, 0.0, 0.55, bay_w, 0.84, 1.10, mat_idx=0)
    add_box(bm, 0.0, 0.0, 2.28, bay_w, 0.96, 0.20, mat_idx=1)
    for k in range(5):
        tx = -1.84 + k * 0.92
        add_cyl(bm, tx, 0.34, 1.66, 0.07, 0.07, 1.10, segs=10, mat_idx=1)
    add_box(bm, 0.0, -0.10, 1.66, bay_w, 0.58, 1.12, mat_idx=0)

    # Upper Clerestory (Z = 2.38..7.20): two tall OPEN pointed lancet openings with carved central mullion!
    # Left & right stone piers + central mullion leave TWO crisp daylight shafts (1.30 m x 3.40 m each!)
    add_box(bm, -2.02, 0.0, 4.78, 0.56, 0.84, 4.82, mat_idx=0)
    add_box(bm,  2.02, 0.0, 4.78, 0.56, 0.84, 4.82, mat_idx=0)
    add_box(bm,  0.00, 0.0, 4.10, 0.26, 0.62, 3.45, mat_idx=1)  # central Gothic mullion
    # Twin pointed lancet arches
    for lx in (-0.95, 0.95):
        add_pointed_arch_ring(bm, lx, 0.0, 4.95, half_span=0.80, rise=0.95, depth=0.72, thick=0.18, segs=8, mat_idx=1)
    # Rose oculus tracery ring in the tympanum above the twin lancets
    for k in range(12):
        a = k * (2.0 * math.pi / 12.0)
        ox = 0.44 * math.cos(a)
        oz = 6.22 + 0.44 * math.sin(a)
        add_box(bm, ox, 0.0, oz, 0.24, 0.56, 0.14, mat_idx=1, rot_y=-a)
    # Upper cornice beam & exterior parapet
    add_box(bm, 0.0, 0.0, 6.96, bay_w, 1.04, 0.48, mat_idx=1)
    # Thin stained-glass transom band ONLY in upper oculus (leaving main lancets open for real Sun/Moon beams!)
    add_cyl(bm, 0.0, 0.0, 6.22, 0.40, 0.40, 0.06, segs=16, mat_idx=2, rot_x=math.pi * 0.5)

    finish_and_export("SM_CATH_ClerestoryBay", bm, mats)


def build_vault_rib_arch():
    """12.40 m clear nave span x 1.10 m deep x 5.80 m rise soaring pointed Gothic vault rib + gilt boss."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_CATH_Limestone", "M_CATH_CarvedStone", "M_CATH_AgedBronze"]

    # Main transverse pointed Gothic vault rib spanning X = -6.20..+6.20, Z = 0..5.60
    add_pointed_arch_ring(bm, 0.0, 0.0, 0.0, half_span=6.20, rise=5.40, depth=0.62, thick=0.44, segs=16, mat_idx=1)
    # Diagonal cross-vault stone ribs sweeping slightly forward & back to meet adjacent bays
    for y_dir in (-1.0, 1.0):
        for side in (-1.0, 1.0):
            for k in range(8):
                t0, t1 = k / 8.0, (k + 1) / 8.0
                ang0, ang1 = t0 * math.pi * 0.5, t1 * math.pi * 0.5
                x0 = side * 6.20 * math.cos(ang0) ** 1.15
                z0 = 5.40 * math.sin(ang0) ** 0.86
                y0 = y_dir * 2.30 * t0
                x1 = side * 6.20 * math.cos(ang1) ** 1.15
                z1 = 5.40 * math.sin(ang1) ** 0.86
                y1 = y_dir * 2.30 * t1
                mx, my, mz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
                v = Vector((x1 - x0, y1 - y0, z1 - z0))
                ln = v.length + 0.08
                yaw = math.atan2(v.y, v.x)
                pitch = -math.atan2(v.z, math.hypot(v.x, v.y))
                add_box(bm, mx, my, mz, ln, 0.26, 0.28, mat_idx=1, rot_y=pitch, rot_z=yaw)
    # Sculpted gilded bronze ceiling keystone boss at the apex (0, 0, 5.42)
    add_cyl(bm, 0.0, 0.0, 5.36, 0.52, 0.44, 0.24, segs=16, mat_idx=2)
    # Stone ridge rib tying bays longitudinally along Y
    add_box(bm, 0.0, 0.0, 5.56, 0.42, 4.65, 0.34, mat_idx=1)

    finish_and_export("SM_CATH_VaultRibArch", bm, mats)


def build_rose_facade():
    """14.0 m wide x 1.40 m deep x 18.5 m tall Gothic Cathedral Portal & Great 7.2 m Rose Window Wall."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_CATH_Limestone", "M_CATH_CarvedStone", "M_CATH_StainedGlass", "M_CATH_AgedBronze"]

    # Ground tier (Z = 0..6.4 m): WIDE OPEN central Royal Portal (4.4 m wide x 5.6 m tall) + two open side portals!
    # Piers at X = -6.50, -2.75, +2.75, +6.50 leaving central opening (-2.2..+2.2) & side openings (-5.9..-3.3, +3.3..+5.9)
    for px, pw in ((-6.45, 1.10), (-2.75, 1.10), (2.75, 1.10), (6.45, 1.10)):
        add_box(bm, px, 0.0, 3.20, pw, 1.42, 6.40, mat_idx=0)
        add_box(bm, px, 0.0, 0.40, pw + 0.22, 1.62, 0.80, mat_idx=1)
        # Engaged portal colonnettes
        for off in (-pw * 0.46, pw * 0.46):
            add_cyl(bm, px + off, -0.68, 2.80, 0.14, 0.14, 4.80, segs=12, mat_idx=1)
            add_cyl(bm, px + off,  0.68, 2.80, 0.14, 0.14, 4.80, segs=12, mat_idx=1)

    # Deeply splayed pointed Gothic portal arches over all three open doors
    add_pointed_arch_ring(bm, 0.0, 0.0, 3.40, half_span=2.25, rise=2.35, depth=1.52, thick=0.42, segs=12, mat_idx=1)
    add_pointed_arch_ring(bm, -4.60, 0.0, 3.10, half_span=1.35, rise=1.65, depth=1.40, thick=0.32, segs=10, mat_idx=1)
    add_pointed_arch_ring(bm,  4.60, 0.0, 3.10, half_span=1.35, rise=1.65, depth=1.40, thick=0.32, segs=10, mat_idx=1)

    # Gallery of Kings horizontal entablature & niched colonnade (Z = 5.9..8.4 m)
    add_box(bm, 0.0, 0.0, 6.40, 14.0, 1.38, 1.10, mat_idx=0)
    add_box(bm, 0.0, 0.0, 7.02, 14.3, 1.64, 0.24, mat_idx=1)
    add_box(bm, 0.0, 0.0, 7.80, 14.0, 1.18, 1.38, mat_idx=0)
    for k in range(13):
        kx = -6.0 + k * 1.0
        add_cyl(bm, kx, -0.66, 7.75, 0.08, 0.08, 1.30, segs=8, mat_idx=1)
        add_cyl(bm, kx,  0.66, 7.75, 0.08, 0.08, 1.30, segs=8, mat_idx=1)
    add_box(bm, 0.0, 0.0, 8.58, 14.3, 1.64, 0.26, mat_idx=1)

    # Rose Window Tier (Z = 8.7..16.5 m): solid limestone wall flanking a 7.2 m circular opening at Z = 12.6 m!
    add_box(bm, -5.35, 0.0, 12.60, 3.30, 1.30, 7.80, mat_idx=0)
    add_box(bm,  5.35, 0.0, 12.60, 3.30, 1.30, 7.80, mat_idx=0)
    # Corner spandrels around the 3.6 m radius rose circle
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_box(bm, sx * 3.10, 0.0, 12.60 + sz * 3.10, 1.60, 1.28, 1.60, mat_idx=0)

    # Great 7.2 m Carved Stone Rose Window outer ring + 12 radial tracery spokes + gilded center boss + luminous stained glass!
    rose_z, rose_r = 12.60, 3.55
    for k in range(24):
        a = k * (2.0 * math.pi / 24.0)
        rx = rose_r * math.cos(a)
        rz = rose_z + rose_r * math.sin(a)
        add_box(bm, rx, 0.0, rz, 1.02, 1.48, 0.42, mat_idx=1, rot_y=-a + math.pi * 0.5)
    # Inner concentric stone wheel ring
    for k in range(16):
        a = k * (2.0 * math.pi / 16.0)
        rx = 1.95 * math.cos(a)
        rz = rose_z + 1.95 * math.sin(a)
        add_box(bm, rx, 0.0, rz, 0.84, 0.64, 0.20, mat_idx=1, rot_y=-a + math.pi * 0.5)
    # 12 radiating stone tracery spokes
    for k in range(12):
        a = k * (2.0 * math.pi / 12.0)
        sx = 1.75 * math.cos(a)
        sz = rose_z + 1.75 * math.sin(a)
        add_box(bm, sx, 0.0, sz, 3.35, 0.44, 0.14, mat_idx=1, rot_y=-a)
    # Central gilt bronze rose medallion
    add_cyl(bm, 0.0, 0.0, rose_z, 0.62, 0.62, 0.48, segs=16, mat_idx=3, rot_x=math.pi * 0.5)
    # Luminous stained-glass rose disc (thin recessed plane catching & glowing with jewel tones!)
    add_cyl(bm, 0.0, 0.0, rose_z, 3.42, 3.42, 0.08, segs=24, mat_idx=2, rot_x=math.pi * 0.5)

    # Crown Gothic gable & balustrade (Z = 16.5..18.5 m)
    add_box(bm, 0.0, 0.0, 16.75, 14.3, 1.56, 0.52, mat_idx=1)
    add_box(bm, 0.0, 0.0, 17.65, 8.6, 1.10, 1.30, mat_idx=0)
    add_box(bm, 0.0, 0.0, 18.65, 4.4, 1.00, 1.10, mat_idx=1)
    # Sculpted gilded roof finial cross
    add_box(bm, 0.0, 0.0, 19.95, 0.18, 0.18, 1.75, mat_idx=3)
    add_box(bm, 0.0, 0.0, 20.30, 0.96, 0.18, 0.18, mat_idx=3)

    finish_and_export("SM_CATH_RoseFacade", bm, mats)


def build_bell_tower():
    """5.2 m x 5.2 m x 31.0 m Twin Gothic Bell Tower with corner buttresses, open belfry, bronze bell & copper spire."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_CATH_Limestone", "M_CATH_CarvedStone", "M_CATH_CopperRoof", "M_CATH_AgedBronze"]

    # Lower solid buttressed stone tower shaft (Z = 0..16.5 m)
    add_box(bm, 0.0, 0.0, 8.25, 4.60, 4.60, 16.50, mat_idx=0)
    # 4 corner stepped Gothic buttresses rising to Z = 23.0 m
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_box(bm, sx * 2.25, sy * 2.25, 4.50, 0.88, 0.88, 9.00, mat_idx=1)
            add_box(bm, sx * 2.22, sy * 2.22, 12.50, 0.72, 0.72, 7.20, mat_idx=1)
            add_box(bm, sx * 2.18, sy * 2.18, 19.50, 0.62, 0.62, 7.00, mat_idx=1)
            # Corner rooftop pinnacle spires
            add_cyl(bm, sx * 2.18, sy * 2.18, 24.40, 0.36, 0.03, 2.80, segs=8, mat_idx=1)
    # Horizontal stringcourse bands
    for hz in (6.4, 11.4, 16.4, 22.8):
        add_box(bm, 0.0, 0.0, hz, 5.15, 5.15, 0.34, mat_idx=1)

    # Open Belfry Chamber (Z = 16.5..22.8 m) with 4 open pointed belfry arches & suspended GREAT BRONZE BELL!
    add_box(bm, 0.0, 0.0, 22.40, 4.80, 4.80, 0.80, mat_idx=0)
    # Visible suspended cast-bronze Great Cathedral Bell inside the open belfry!
    add_cyl(bm, 0.0, 0.0, 19.30, 1.05, 0.52, 1.55, segs=18, mat_idx=3)
    add_box(bm, 0.0, 0.0, 20.30, 2.80, 0.28, 0.28, mat_idx=3)

    # Soaring octagonal heritage weathered-copper Gothic Spire (Z = 23.0..30.2 m) + Gilded Cross
    add_cyl(bm, 0.0, 0.0, 26.60, 2.15, 0.14, 7.20, segs=8, mat_idx=2)
    add_box(bm, 0.0, 0.0, 31.10, 0.16, 0.16, 1.90, mat_idx=3)
    add_box(bm, 0.0, 0.0, 31.48, 1.05, 0.16, 0.16, mat_idx=3)

    finish_and_export("SM_CATH_BellTower", bm, mats)


def build_flying_buttress():
    """4.80 m span x 0.85 m thick x 14.5 m tall exterior Gothic flying buttress pier & double flyer arches."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_CATH_Limestone", "M_CATH_CarvedStone"]

    # Outer buttress pier at X = -2.0 m
    add_box(bm, -2.0, 0.0, 6.20, 1.15, 0.92, 12.40, mat_idx=0)
    add_box(bm, -2.0, 0.0, 12.55, 1.32, 1.08, 0.34, mat_idx=1)
    # Sculpted spire pinnacle capping the outer buttress
    add_cyl(bm, -2.0, 0.0, 14.20, 0.56, 0.04, 3.10, segs=8, mat_idx=1)

    # Double sweeping Gothic stone flyer arches climbing from outer pier (-1.5) to clerestory (+2.2)
    for z0, z1 in ((6.2, 8.8), (9.4, 12.1)):
        for k in range(6):
            t0, t1 = k / 6.0, (k + 1) / 6.0
            x0 = -1.55 + 3.85 * t0
            x1 = -1.55 + 3.85 * t1
            zz0 = z0 + (z1 - z0) * math.sin(t0 * math.pi * 0.5)
            zz1 = z0 + (z1 - z0) * math.sin(t1 * math.pi * 0.5)
            mx, mz = 0.5 * (x0 + x1), 0.5 * (zz0 + zz1)
            ln = math.hypot(x1 - x0, zz1 - zz0) + 0.08
            ang = math.atan2(zz1 - zz0, x1 - x0)
            add_box(bm, mx, 0.0, mz, ln, 0.58, 0.42, mat_idx=1, rot_y=-ang)

    finish_and_export("SM_CATH_FlyingButtress", bm, mats)


def build_pipe_organ():
    """7.60 m wide x 1.80 m deep x 11.2 m tall Old-World Grand Cathedral Acoustic Pipe Organ."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_CATH_CarvedOak", "M_CATH_AgedBronze", "M_CATH_CarvedStone"]

    # Carved limestone & oak organ loft plinth (Z = 0..2.4 m)
    add_box(bm, 0.0, 0.0, 1.20, 7.60, 1.80, 2.40, mat_idx=2)
    add_box(bm, 0.0, 0.0, 2.48, 7.90, 2.00, 0.20, mat_idx=2)

    # Dark carved oak Gothic triptych organ casework (Z = 2.5..10.2 m)
    add_box(bm, 0.0, -0.35, 5.80, 7.20, 1.00, 6.60, mat_idx=0)
    for tx, th in ((-3.25, 8.2), (-1.45, 7.2), (1.45, 7.2), (3.25, 8.2)):
        add_box(bm, tx, 0.15, 2.50 + th * 0.5, 0.58, 0.92, th, mat_idx=0)
        add_cyl(bm, tx, 0.15, 2.50 + th + 0.95, 0.34, 0.03, 1.90, segs=8, mat_idx=0)
    # Central tall organ tower crown
    add_box(bm, 0.0, 0.25, 9.85, 2.60, 1.05, 0.55, mat_idx=0)
    add_cyl(bm, 0.0, 0.25, 11.10, 0.72, 0.04, 2.00, segs=8, mat_idx=0)

    # 31 Sculpted Burnished Gilded-Brass Organ Pipes in classic cathedral V-ranks!
    for idx in range(31):
        u = (idx - 15) / 15.0  # -1..1
        px = u * 3.05
        # Dramatic cathedral pipe silhouette: tall outer bass towers + tall central trumpet rank!
        h_pipe = 3.2 + 3.4 * (1.0 - abs(abs(u) - 0.5) * 1.4)
        if abs(u) < 0.22:
            h_pipe = 6.6 - abs(u) * 5.0
        elif abs(u) > 0.78:
            h_pipe = 6.2 - (1.0 - abs(u)) * 4.0
        rad = 0.055 + 0.04 * (h_pipe / 6.6)
        add_cyl(bm, px, 0.42, 2.85 + h_pipe * 0.5, rad, rad, h_pipe, segs=10, mat_idx=1)
        # Conical pipe foot
        add_cyl(bm, px, 0.42, 2.68, rad * 0.3, rad, 0.36, segs=10, mat_idx=1)

    # Organist console bench & manuals in front
    add_box(bm, 0.0, 1.08, 0.65, 2.10, 0.72, 1.30, mat_idx=0)

    finish_and_export("SM_CATH_PipeOrgan", bm, mats)


def build_ring_chandelier():
    """3.40 m diameter medieval wrought-iron & aged-bronze wheel chandelier with 12 warm 1900K tallow candles."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_CATH_WroughtIron", "M_CATH_AgedBronze", "M_CATH_CandleGlass"]
    ring_r = 1.68

    # Octadecagonal wrought-iron & gilded brass wheel ring at Z = 0.0 (origin = bottom of chandelier ring)
    segs = 24
    for k in range(segs):
        a0 = k * (2.0 * math.pi / segs)
        a1 = (k + 1) * (2.0 * math.pi / segs)
        am = 0.5 * (a0 + a1)
        seg_l = 2.0 * ring_r * math.sin(math.pi / segs) + 0.03
        add_box(bm, ring_r * math.cos(am), ring_r * math.sin(am), 0.14, seg_l, 0.08, 0.22, mat_idx=0, rot_z=am + math.pi * 0.5)
        add_box(bm, ring_r * math.cos(am), ring_r * math.sin(am), 0.26, seg_l, 0.10, 0.05, mat_idx=1, rot_z=am + math.pi * 0.5)

    # 12 warm tallow candles with brass drip cups spaced evenly around the wheel!
    for k in range(12):
        a = k * (2.0 * math.pi / 12.0)
        cx, cy = (ring_r + 0.04) * math.cos(a), (ring_r + 0.04) * math.sin(a)
        add_cyl(bm, cx, cy, 0.28, 0.09, 0.05, 0.06, segs=10, mat_idx=1)
        add_cyl(bm, cx, cy, 0.44, 0.035, 0.032, 0.26, segs=8, mat_idx=2)  # glowing warm candle

    # 4 diagonal suspension chains meeting a central iron canopy rod rising 4.2 m to the vault!
    for k in range(4):
        a = k * (math.pi * 0.5)
        x0, y0, z0 = ring_r * math.cos(a), ring_r * math.sin(a), 0.24
        x1, y1, z1 = 0.0, 0.0, 2.25
        v = Vector((x1 - x0, y1 - y0, z1 - z0))
        ln = v.length
        yaw = math.atan2(v.y, v.x)
        pitch = -math.atan2(v.z, math.hypot(v.x, v.y))
        add_box(bm, 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1), ln, 0.04, 0.04, mat_idx=0, rot_y=pitch, rot_z=yaw)
    add_cyl(bm, 0.0, 0.0, 3.25, 0.045, 0.045, 2.20, segs=8, mat_idx=0)
    add_cyl(bm, 0.0, 0.0, 2.25, 0.22, 0.16, 0.18, segs=12, mat_idx=1)

    finish_and_export("SM_CATH_RingChandelier", bm, mats)


def build_candelabra():
    """2.15 m tall wrought-iron & aged-bronze 5-branch Gothic floor candelabra."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_CATH_WroughtIron", "M_CATH_AgedBronze", "M_CATH_CandleGlass"]

    # Tripod iron feet + fluted bronze column
    for k in range(3):
        a = k * (2.0 * math.pi / 3.0)
        add_box(bm, 0.22 * math.cos(a), 0.22 * math.sin(a), 0.09, 0.46, 0.08, 0.12, mat_idx=0, rot_y=0.22, rot_z=a)
    add_cyl(bm, 0.0, 0.0, 0.92, 0.07, 0.045, 1.65, segs=12, mat_idx=0)
    add_cyl(bm, 0.0, 0.0, 0.95, 0.11, 0.11, 0.14, segs=12, mat_idx=1)

    # Central candle + 4 curved arms
    add_cyl(bm, 0.0, 0.0, 1.78, 0.10, 0.05, 0.08, segs=10, mat_idx=1)
    add_cyl(bm, 0.0, 0.0, 1.98, 0.036, 0.032, 0.32, segs=8, mat_idx=2)
    for k in range(4):
        a = k * (math.pi * 0.5)
        ax, ay = 0.34 * math.cos(a), 0.34 * math.sin(a)
        add_box(bm, 0.17 * math.cos(a), 0.17 * math.sin(a), 1.62, 0.36, 0.035, 0.035, mat_idx=0, rot_z=a)
        add_cyl(bm, ax, ay, 1.68, 0.085, 0.04, 0.06, segs=10, mat_idx=1)
        add_cyl(bm, ax, ay, 1.85, 0.032, 0.028, 0.28, segs=8, mat_idx=2)

    finish_and_export("SM_CATH_Candelabra", bm, mats)


def build_oak_pew():
    """3.20 m wide x 0.78 m deep x 1.05 m tall carved Gothic oak cathedral pew (clean waist-high tactical cover!)."""
    reset_scene()
    bm = bmesh.new()
    mats = ["M_CATH_CarvedOak", "M_CATH_AgedBronze"]

    # Seat bench + kneeler + angled carved oak backrest
    add_box(bm, 0.0, 0.05, 0.46, 3.12, 0.46, 0.06, mat_idx=0)
    add_box(bm, 0.0, -0.22, 0.74, 3.12, 0.07, 0.62, mat_idx=0, rot_x=-0.10)
    add_box(bm, 0.0, -0.26, 1.03, 3.16, 0.11, 0.07, mat_idx=0)  # top rail
    add_box(bm, 0.0, 0.32, 0.16, 3.04, 0.18, 0.04, mat_idx=0)  # kneeler bar
    # Sculpted Gothic poppyhead bench ends on left & right + center support
    for sx in (-1.56, 1.56):
        add_box(bm, sx, -0.02, 0.52, 0.10, 0.72, 1.04, mat_idx=0)
        add_cyl(bm, sx, -0.22, 1.12, 0.08, 0.02, 0.20, segs=8, mat_idx=0)  # carved poppyhead finial
    add_box(bm, 0.0, 0.05, 0.23, 0.08, 0.44, 0.46, mat_idx=0)

    finish_and_export("SM_CATH_OakPew", bm, mats)


if __name__ == "__main__":
    print(f"Sculpting Old-World Grand Cathedral Gothic FBX kit -> {OUT_DIR}")
    build_gothic_nave_bay()
    build_clerestory_bay()
    build_vault_rib_arch()
    build_rose_facade()
    build_bell_tower()
    build_flying_buttress()
    build_pipe_organ()
    build_ring_chandelier()
    build_candelabra()
    build_oak_pew()
    print("DONE")
