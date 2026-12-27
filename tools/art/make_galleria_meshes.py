#!/usr/bin/env python3
"""Blender 4.5 TIER-2 PHOTOREAL High-Poly Displaced Nanite Sculptor — Milan Galleria Vittorio Emanuele II (1877).

Upgrades architectural masonry with material-scoped Blender 4.5 Subdivision + Photographic Height-Map `DISPLACE`
(keeping gilded bronze plaques, finials, walnut frames & ironwork razor-smooth!), replaces sphere shrubs inside
planter urns with real layered photographic Bay Laurel cards, and adds 2 new Tier-2 botanical meshes:
  - SM_GAL_PottedLaurelTree (tall potted Italian Bay Laurel tree in classical Lombardy urn!)
  - SM_GAL_BalconyIvy       (organically arched hanging balcony vine drapes!)
"""
import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "engine", "Content", "Firebird", "RawArt", "Galleria")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name=name)
    return m


def add_uvs(bm, scale=0.35):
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


def subdivide_for_nanite(bm, cuts=2):
    if cuts <= 0:
        return
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=cuts, use_grid_fill=True)


def apply_photo_displacement(obj, height_png_name: str, strength: float = 0.026, mid_level: float = 0.5, subsurf_levels: int = 1, only_mats=None):
    """Material-scoped Blender 4.5 height-map displacement (rough masonry displaces; bronze/iron/glass stay smooth!)."""
    hpath = os.path.join(OUT_DIR, height_png_name)
    if not os.path.isfile(hpath):
        print(f"  WARN: missing height map {hpath}; skipping displacement")
        return

    vg_name = None
    if only_mats:
        allowed_idx = {i for i, m in enumerate(obj.data.materials) if m and m.name in only_mats}
        if not allowed_idx:
            return
        vg = obj.vertex_groups.new(name="DispStone")
        verts_in = set()
        verts_out = set()
        for p in obj.data.polygons:
            if p.material_index in allowed_idx:
                verts_in.update(p.vertices)
            else:
                verts_out.update(p.vertices)
        clean_verts = sorted(verts_in - verts_out)
        if not clean_verts:
            return
        vg.add(clean_verts, 1.0, 'REPLACE')
        vg_name = vg.name

    if subsurf_levels > 0:
        ss = obj.modifiers.new(name="NaniteSubdiv", type='SUBSURF')
        ss.subdivision_type = 'SIMPLE'
        ss.levels = subsurf_levels
        ss.render_levels = subsurf_levels

    tex = bpy.data.textures.new(name=f"Disp_{height_png_name}", type='IMAGE')
    tex.image = bpy.data.images.load(hpath, check_existing=True)
    tex.extension = 'REPEAT'

    disp = obj.modifiers.new(name="PhotoStoneDisplace", type='DISPLACE')
    disp.texture = tex
    disp.texture_coords = 'UV'
    disp.strength = float(strength)
    disp.mid_level = float(mid_level)
    if vg_name:
        disp.vertex_group = vg_name

    ntex = bpy.data.textures.new(name="WeatherNoise", type='CLOUDS')
    ntex.noise_scale = 0.45
    ntex.noise_depth = 2
    disp2 = obj.modifiers.new(name="OrganicEdgeWear", type='DISPLACE')
    disp2.texture = ntex
    disp2.texture_coords = 'LOCAL'
    disp2.strength = float(strength) * 0.30
    disp2.mid_level = 0.5
    if vg_name:
        disp2.vertex_group = vg_name


def make_mesh_obj(name, parts, keep_existing_uvs=False):
    """parts = list of (bm_part, mat_name, uv_scale)"""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    mat_index = {}
    bm_all = bmesh.new()

    for bm_part, mat_name, uv_scale in parts:
        if mat_name not in mat_index:
            mat_index[mat_name] = len(obj.data.materials)
            obj.data.materials.append(get_mat(mat_name))
        mi = mat_index[mat_name]
        if not keep_existing_uvs and mat_name != "M_GAL_LaurelFoliage":
            add_uvs(bm_part, uv_scale)
        tmp_mesh = bpy.data.meshes.new("_tmp")
        bm_part.to_mesh(tmp_mesh)
        bm_part.free()
        for p in tmp_mesh.polygons:
            p.material_index = mi
        bm_all.from_mesh(tmp_mesh)
        bpy.data.meshes.remove(tmp_mesh)

    bm_all.normal_update()
    bm_all.to_mesh(mesh)
    bm_all.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return obj


def bm_box(cx, cy, cz, sx, sy, sz, bevel=0.0, subdiv=0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
    if subdiv > 0:
        subdivide_for_nanite(bm, cuts=subdiv)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    return bm


def bm_cyl(cx, cy, cz, radius, height, segs=24, r_top=None, subdiv=0):
    bm = bmesh.new()
    rt = radius if r_top is None else r_top
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=rt, depth=height)
    if subdiv > 0:
        subdivide_for_nanite(bm, cuts=subdiv)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    return bm


def bm_foliage_card(width, height, bend=0.22, rot_x=0.0, rot_y=0.0, rot_z=0.0, offset=(0, 0, 0)):
    """Curved botanical 3D alpha card with arched organic top silhouette & clean 0..1 UVs."""
    bm = bmesh.new()
    nx, nz = 4, 6
    grid = []
    for iz in range(nz + 1):
        v = iz / float(nz)
        row = []
        for ix in range(nx + 1):
            u = ix / float(nx)
            edge = (u - 0.5) * 2.0
            x = (u - 0.5) * width
            top_arch = (v ** 2) * (edge ** 2) * (height * 0.24)
            z = (v - 1.0) * height - top_arch
            y = math.sin(v * math.pi) * bend + math.cos((u - 0.5) * math.pi) * (bend * 0.45)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    uv_layer = bm.loops.layers.uv.verify()
    for iz in range(nz):
        for ix in range(nx):
            v00, v10 = grid[iz][ix], grid[iz][ix + 1]
            v11, v01 = grid[iz + 1][ix + 1], grid[iz + 1][ix]
            f = bm.faces.new((v00, v10, v11, v01))
            uvs = [
                (ix / float(nx), iz / float(nz)),
                ((ix + 1) / float(nx), iz / float(nz)),
                ((ix + 1) / float(nx), (iz + 1) / float(nz)),
                (ix / float(nx), (iz + 1) / float(nz)),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
    if abs(rot_x) > 1e-5:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_x, 3, 'X'))
    if abs(rot_y) > 1e-5:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_y, 3, 'Y'))
    if abs(rot_z) > 1e-5:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_z, 3, 'Z'))
    bmesh.ops.translate(bm, vec=offset, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_sphere(cx, cy, cz, rx, ry, rz, segs=24, rings=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    bmesh.ops.scale(bm, vec=(rx, ry, rz), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    return bm


def bm_arch_ring(cx, cy, cz, inner_r, outer_r, depth, segs=14, rot_z=0.0):
    """Semicircular stone/iron arch ring lying in XZ plane, extruded along Y (depth)."""
    bm = bmesh.new()
    half_d = depth * 0.5
    for i in range(segs):
        a0 = math.pi * i / segs
        a1 = math.pi * (i + 1) / segs
        pts = [
            Vector((inner_r * math.cos(a0), -half_d, inner_r * math.sin(a0))),
            Vector((outer_r * math.cos(a0), -half_d, outer_r * math.sin(a0))),
            Vector((outer_r * math.cos(a1), -half_d, outer_r * math.sin(a1))),
            Vector((inner_r * math.cos(a1), -half_d, inner_r * math.sin(a1))),
            Vector((inner_r * math.cos(a0),  half_d, inner_r * math.sin(a0))),
            Vector((outer_r * math.cos(a0),  half_d, outer_r * math.sin(a0))),
            Vector((outer_r * math.cos(a1),  half_d, outer_r * math.sin(a1))),
            Vector((inner_r * math.cos(a1),  half_d, inner_r * math.sin(a1))),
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
    deps = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(deps)
    tri_count = sum(max(1, len(p.vertices) - 2) for p in eval_obj.data.polygons)
    print(f"  exported {filename} ({tri_count:,} tris, {os.path.getsize(out_path) // 1024} KB)")


def build_triumphal_arch():
    """SM_GAL_TriumphalArch: 14.4 m wide x 16.8 m tall Mengoni Piazza del Duomo entrance arch.
    Center portal: clear opening X = -2.8..+2.8 m (5.6 m wide!), Z = 0..8.2 m (walkable!).
    Side portals: clear openings X = +-4.2..+-6.2 m (2.0 m wide), Z = 0..4.4 m!
    Inward face = +Y, thickness = 2.2 m.
    """
    clear_scene()
    parts = []
    # Main stone piers (4 piers leaving wide center portal + 2 side arches!)
    pier_xs = [(-6.8, 1.2), (-3.5, 1.4), (3.5, 1.4), (6.8, 1.2)]
    for px, pw in pier_xs:
        # Rusticated plinth base
        parts.append((bm_box(px, 0.0, 0.55, pw + 0.24, 2.30, 1.10, bevel=0.05, subdiv=2), "M_GAL_LombardyStone", 0.30))
        # Pier shaft up to 12.6 m
        parts.append((bm_box(px, 0.0, 6.80, pw, 2.00, 11.40, bevel=0.04, subdiv=3), "M_GAL_LombardyStone", 0.28))
        # Paired engaged Corinthian columns on West (-Y) & East (+Y) faces
        for side_y in (-1.06, 1.06):
            for dx in (-0.28, 0.28):
                parts.append((bm_cyl(px + dx, side_y, 6.40, 0.24, 10.60, segs=14, r_top=0.21), "M_GAL_LombardyStone", 0.35))
                parts.append((bm_box(px + dx, side_y, 1.10, 0.56, 0.56, 0.32, bevel=0.03), "M_GAL_LombardyStone", 0.40))
                parts.append((bm_box(px + dx, side_y, 11.82, 0.60, 0.60, 0.36, bevel=0.03), "M_GAL_AgedBronze", 0.40))

    # Central grand semicircular arch spanning X = -2.8..+2.8 m at spring Z = 6.8 m (apex Z = 9.6 m!)
    parts.append((bm_arch_ring(0.0, 0.0, 6.80, 2.80, 3.65, 2.05, segs=18), "M_GAL_LombardyStone", 0.28))
    # Bronze keystone & relief medallion
    parts.append((bm_box(0.0, -1.08, 9.95, 0.72, 0.26, 0.96, bevel=0.04), "M_GAL_AgedBronze", 0.40))
    parts.append((bm_box(0.0,  1.08, 9.95, 0.72, 0.26, 0.96, bevel=0.04), "M_GAL_AgedBronze", 0.40))

    # Spandrel infill above central arch up to main entablature (Z = 12.6 m)
    parts.append((bm_box(0.0, 0.0, 11.35, 6.20, 1.88, 2.50, bevel=0.03), "M_GAL_MilanOchre", 0.25))

    # Two side arches (X = +-5.15 m, clear span 2.0 m, spring Z = 3.5 m) + upper Renaissance loggia windows
    for sx in (-5.15, 5.15):
        parts.append((bm_arch_ring(sx, 0.0, 3.50, 1.00, 1.55, 2.00, segs=12), "M_GAL_LombardyStone", 0.32))
        parts.append((bm_box(sx, 0.0, 8.65, 2.15, 1.86, 7.90, bevel=0.03), "M_GAL_MilanOchre", 0.25))
        # Framed decorative upper niche & pediment
        parts.append((bm_box(sx, -0.96, 8.10, 1.15, 0.16, 2.60, bevel=0.03), "M_GAL_BoutiqueWalnut", 0.35))
        parts.append((bm_box(sx, -1.04, 9.60, 1.48, 0.26, 0.28, bevel=0.03), "M_GAL_LombardyStone", 0.35))

    # Monumental Entablature, Dedicatory Attic ("A VITTORIO EMANUELE II"), & Crowning Balustrade (Z = 12.6..16.8 m)
    parts.append((bm_box(0.0, 0.0, 12.95, 15.20, 2.56, 0.72, bevel=0.05), "M_GAL_LombardyStone", 0.24))
    parts.append((bm_box(0.0, 0.0, 14.35, 14.40, 2.10, 2.10, bevel=0.04), "M_GAL_LombardyStone", 0.24))
    # Bronze dedicatory frieze plaque on West & East faces
    parts.append((bm_box(0.0, -1.10, 14.35, 6.80, 0.14, 1.10, bevel=0.03), "M_GAL_AgedBronze", 0.35))
    parts.append((bm_box(0.0,  1.10, 14.35, 6.80, 0.14, 1.10, bevel=0.03), "M_GAL_AgedBronze", 0.35))
    # Top cornice & sculptural acroteria pedestals
    parts.append((bm_box(0.0, 0.0, 15.65, 15.00, 2.48, 0.56, bevel=0.05), "M_GAL_LombardyStone", 0.24))
    for px in (-6.8, -3.5, 0.0, 3.5, 6.8):
        parts.append((bm_box(px, 0.0, 16.35, 0.92, 1.10, 0.86, bevel=0.04), "M_GAL_LombardyStone", 0.35))
        parts.append((bm_sphere(px, 0.0, 16.95, 0.32, 0.32, 0.40, segs=24, rings=16), "M_GAL_AgedBronze", 0.40))

    obj = make_mesh_obj("SM_GAL_TriumphalArch", parts)
    apply_photo_displacement(obj, "T_GAL_LombardyStone_Height.png", strength=0.024, subsurf_levels=1, only_mats=("M_GAL_LombardyStone", "M_GAL_MilanOchre"))
    export_obj(obj, "SM_GAL_TriumphalArch.fbx")


def build_arcade_bay():
    """SM_GAL_ArcadeBay: 4.8 m wide x 12.8 m tall 3-story Milan Galleria facade bay (+Y faces inward into arcade)."""
    clear_scene()
    parts = []
    # Back structural masonry wall (Y = -0.75..-0.25) so interior boutiques & bays are watertight
    parts.append((bm_box(0.0, -0.55, 6.40, 4.80, 0.50, 12.80), "M_GAL_LombardyStone", 0.25))

    # --- STORY 1 (Z = 0..4.2 m): Luxury Arched Boutique Vitrine ---
    for px in (-2.05, 2.05):
        parts.append((bm_box(px, 0.05, 2.10, 0.72, 0.86, 4.20, bevel=0.03), "M_GAL_LombardyStone", 0.32))
        parts.append((bm_cyl(px, 0.46, 2.05, 0.18, 3.55, segs=12), "M_GAL_LombardyStone", 0.38))
        parts.append((bm_box(px, 0.46, 3.92, 0.44, 0.44, 0.24, bevel=0.02), "M_GAL_AgedBronze", 0.40))
    # Semicircular storefront arch
    parts.append((bm_arch_ring(0.0, 0.05, 2.60, 1.55, 2.05, 0.82, segs=14), "M_GAL_LombardyStone", 0.32))
    # Dark walnut paneled boutique shopfront recessed at Y = -0.18 with warm candlelit transom glass
    parts.append((bm_box(0.0, -0.22, 1.35, 3.30, 0.18, 2.70, bevel=0.02), "M_GAL_BoutiqueWalnut", 0.38))
    parts.append((bm_box(0.0, -0.14, 3.15, 2.70, 0.12, 0.72), "M_GAL_CandleGlass", 0.40))
    # Gilded storefront brass fascia lintel
    parts.append((bm_box(0.0, 0.36, 4.22, 4.84, 0.78, 0.34, bevel=0.03), "M_GAL_LombardyStone", 0.30))
    parts.append((bm_box(0.0, 0.50, 4.22, 3.40, 0.08, 0.14), "M_GAL_AgedBronze", 0.40))

    # --- STORY 2 (Z = 4.2..8.6 m): Terracotta-Ochre Renaissance Gallery & Paired Arch Windows ---
    parts.append((bm_box(0.0, -0.20, 6.40, 4.80, 0.42, 4.30), "M_GAL_MilanOchre", 0.26))
    for px in (-2.12, 0.0, 2.12):
        pw = 0.56 if px != 0.0 else 0.42
        parts.append((bm_box(px, 0.14, 6.40, pw, 0.44, 4.10, bevel=0.03), "M_GAL_LombardyStone", 0.34))
    for wx in (-1.06, 1.06):
        parts.append((bm_box(wx, 0.04, 6.10, 1.18, 0.16, 2.45, bevel=0.02), "M_GAL_BoutiqueWalnut", 0.38))
        parts.append((bm_box(wx, 0.12, 6.45, 0.92, 0.08, 1.65), "M_GAL_CandleGlass", 0.40))
        parts.append((bm_arch_ring(wx, 0.12, 7.25, 0.52, 0.72, 0.28, segs=10), "M_GAL_LombardyStone", 0.38))
    # 2nd-story projecting cornice belt
    parts.append((bm_box(0.0, 0.30, 8.65, 4.86, 0.92, 0.42, bevel=0.04), "M_GAL_LombardyStone", 0.28))

    # --- STORY 3 (Z = 8.6..12.8 m): Clerestory Frieze, Ocular Medallions & Vault-Spring Cornice ---
    parts.append((bm_box(0.0, -0.18, 10.70, 4.80, 0.42, 3.85), "M_GAL_MilanOchre", 0.26))
    for px in (-2.12, 2.12):
        parts.append((bm_box(px, 0.18, 10.70, 0.58, 0.48, 3.70, bevel=0.03), "M_GAL_LombardyStone", 0.34))
    # Central arched clerestory lunette window + bronze rosette medallion
    parts.append((bm_box(0.0, 0.05, 10.45, 2.10, 0.16, 2.10, bevel=0.02), "M_GAL_BoutiqueWalnut", 0.38))
    parts.append((bm_arch_ring(0.0, 0.12, 11.20, 0.85, 1.18, 0.30, segs=12), "M_GAL_LombardyStone", 0.36))
    parts.append((bm_cyl(0.0, 0.16, 10.75, 0.62, 0.12, segs=16), "M_GAL_AgedBronze", 0.40))
    # Grand projecting attic cornice where the Iron & Glass Barrel Vault springs (Z = 12.8 m)!
    parts.append((bm_box(0.0, 0.42, 12.60, 4.90, 1.24, 0.54, bevel=0.05), "M_GAL_LombardyStone", 0.26))
    # Decorative wrought-iron attic cresting along cornice rim
    for bx in (-1.8, -0.9, 0.0, 0.9, 1.8):
        parts.append((bm_cyl(bx, 0.86, 13.05, 0.08, 0.52, segs=8), "M_GAL_CastIronRibs", 0.40))

    obj = make_mesh_obj("SM_GAL_ArcadeBay", parts)
    apply_photo_displacement(obj, "T_GAL_LombardyStone_Height.png", strength=0.020, subsurf_levels=1, only_mats=("M_GAL_LombardyStone", "M_GAL_MilanOchre"))
    export_obj(obj, "SM_GAL_ArcadeBay.fbx")


def build_octagon_glass_dome():
    """SM_GAL_OctagonGlassDome: 22.0 m diameter soaring octagonal cast-iron & glass crossing dome!
    Springs at Z = 0 (placed at Z = 12.8 m in level) and rises 12.8 m to a gilded lantern cupola (Z = 25.6 m!).
    Built with real arched wrought-iron structural ribs, tension rings, and glowing skylight glass facets!
    """
    clear_scene()
    parts = []
    r_base = 11.40
    dome_h = 10.40
    r_oculus = 2.40
    n_sides = 8
    n_rings = 6

    # 1. Base octagonal wrought-iron tension drum ring
    for i in range(n_sides):
        a0 = (2.0 * math.pi * i) / n_sides + math.pi / 8.0
        a1 = (2.0 * math.pi * (i + 1)) / n_sides + math.pi / 8.0
        am = 0.5 * (a0 + a1)
        seg_len = 2.0 * r_base * math.sin(math.pi / n_sides) + 0.30
        cx = r_base * math.cos(am) * math.cos(math.pi / n_sides)
        cy = r_base * math.sin(am) * math.cos(math.pi / n_sides)
        bm = bm_box(0.0, 0.0, 0.0, 0.65, seg_len, 1.10, bevel=0.04)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(am, 3, 'Z'))
        bmesh.ops.translate(bm, vec=(cx, cy, 0.55), verts=bm.verts)
        parts.append((bm, "M_GAL_CastIronRibs", 0.25))

    # 2. Curved octagonal ribs + glass skylight facets curving cleanly inward from R=11.4 m to R=2.4 m!
    for r_idx in range(n_rings):
        t0 = r_idx / float(n_rings)
        t1 = (r_idx + 1) / float(n_rings)
        el0 = t0 * (math.pi * 0.44)
        el1 = t1 * (math.pi * 0.44)
        el_m = 0.5 * (el0 + el1)

        rad0 = r_oculus + (r_base - r_oculus) * math.cos(el0)
        rad1 = r_oculus + (r_base - r_oculus) * math.cos(el1)
        z0 = 1.0 + dome_h * math.sin(el0)
        z1 = 1.0 + dome_h * math.sin(el1)

        rad_m = 0.5 * (rad0 + rad1)
        z_m = 0.5 * (z0 + z1)
        panel_h = math.hypot(rad0 - rad1, z1 - z0) + 0.24
        # Tilt inward toward center: negative rotation around local Y when panel sits at +X!
        tilt = math.atan2(rad0 - rad1, z1 - z0)

        for i in range(n_sides):
            a0 = (2.0 * math.pi * i) / n_sides + math.pi / 8.0
            a1 = (2.0 * math.pi * (i + 1)) / n_sides + math.pi / 8.0
            am = 0.5 * (a0 + a1)
            seg_w = 2.0 * rad_m * math.sin(math.pi / n_sides) + 0.35

            # Frosted Victorian skylight glass facet (tilted cleanly inward!)
            bm_g = bm_box(0.0, 0.0, 0.0, 0.14, seg_w, panel_h)
            bmesh.ops.rotate(bm_g, verts=bm_g.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-tilt, 3, 'Y'))
            bmesh.ops.rotate(bm_g, verts=bm_g.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(am, 3, 'Z'))
            bmesh.ops.translate(bm_g, vec=(rad_m * math.cos(am) * math.cos(math.pi / n_sides), rad_m * math.sin(am) * math.cos(math.pi / n_sides), z_m), verts=bm_g.verts)
            parts.append((bm_g, "M_GAL_GlassSkylight", 0.22))

            # Heavy cast-iron corner meridian rib at angle a0
            bm_rib = bm_box(0.0, 0.0, 0.0, 0.52, 0.42, panel_h + 0.18, bevel=0.03)
            bmesh.ops.rotate(bm_rib, verts=bm_rib.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-tilt, 3, 'Y'))
            bmesh.ops.rotate(bm_rib, verts=bm_rib.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(a0, 3, 'Z'))
            bmesh.ops.translate(bm_rib, vec=(rad_m * math.cos(a0), rad_m * math.sin(a0), z_m), verts=bm_rib.verts)
            parts.append((bm_rib, "M_GAL_CastIronRibs", 0.35))

            # Horizontal wrought-iron purlin bar across each facet seam
            bm_p = bm_box(0.0, 0.0, 0.0, 0.34, seg_w, 0.26, bevel=0.02)
            bmesh.ops.rotate(bm_p, verts=bm_p.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(am, 3, 'Z'))
            bmesh.ops.translate(bm_p, vec=(rad1 * math.cos(am) * math.cos(math.pi / n_sides), rad1 * math.sin(am) * math.cos(math.pi / n_sides), z1), verts=bm_p.verts)
            parts.append((bm_p, "M_GAL_CastIronRibs", 0.35))

    # 3. Crowning Cast-Iron & Gilded-Bronze Lantern Cupola + Finial Spire (Z = 11.2..14.8 m)
    top_z = 1.0 + dome_h * math.sin(math.pi * 0.44)
    for i in range(n_sides):
        a0 = (2.0 * math.pi * i) / n_sides + math.pi / 8.0
        parts.append((bm_cyl(r_oculus * math.cos(a0), r_oculus * math.sin(a0), top_z + 1.15, 0.18, 2.30, segs=8), "M_GAL_CastIronRibs", 0.40))
    parts.append((bm_cyl(0.0, 0.0, top_z + 0.20, r_oculus + 0.30, 0.42, segs=16), "M_GAL_AgedBronze", 0.35))
    parts.append((bm_cyl(0.0, 0.0, top_z + 2.45, r_oculus + 0.20, 0.45, segs=16, r_top=0.35), "M_GAL_CastIronRibs", 0.35))
    parts.append((bm_cyl(0.0, 0.0, top_z + 3.70, 0.12, 2.40, segs=10, r_top=0.03), "M_GAL_AgedBronze", 0.40))

    obj = make_mesh_obj("SM_GAL_OctagonGlassDome", parts)
    export_obj(obj, "SM_GAL_OctagonGlassDome.fbx")


def build_glass_barrel_vault():
    """SM_GAL_GlassBarrelVault: 4.8 m long (along X) x 14.4 m wide (along Y) semicircular iron-and-glass barrel vault!
    Springs at Z = 0, Y = +-7.2 m, arching up to Z = 7.2 m!
    """
    clear_scene()
    parts = []
    span_r = 7.25
    seg_len = 4.84
    n_arc = 12

    for i in range(n_arc):
        a0 = math.pi * i / float(n_arc)
        a1 = math.pi * (i + 1) / float(n_arc)
        am = 0.5 * (a0 + a1)
        chord = 2.0 * span_r * math.sin(math.pi / (2.0 * n_arc)) + 0.12
        cy = span_r * math.cos(am)
        cz = span_r * math.sin(am)

        # Glass skylight panel running along X (length 4.84 m)
        bm_g = bm_box(0.0, 0.0, 0.0, seg_len, chord, 0.12)
        bmesh.ops.rotate(bm_g, verts=bm_g.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(am - math.pi * 0.5, 3, 'X'))
        bmesh.ops.translate(bm_g, vec=(0.0, cy, cz), verts=bm_g.verts)
        parts.append((bm_g, "M_GAL_GlassSkylight", 0.25))

        # Horizontal cast-iron purlin bar running along X at joint
        bm_p = bm_box(0.0, 0.0, 0.0, seg_len, 0.18, 0.24)
        bmesh.ops.rotate(bm_p, verts=bm_p.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(am - math.pi * 0.5, 3, 'X'))
        bmesh.ops.translate(bm_p, vec=(0.0, (span_r - 0.10) * math.cos(a0), (span_r - 0.10) * math.sin(a0)), verts=bm_p.verts)
        parts.append((bm_p, "M_GAL_CastIronRibs", 0.35))

    # Heavy forged cast-iron arched structural ribs at X = -2.30 m and X = +2.30 m (and slender center rib X = 0)
    for rx, rw in ((-2.30, 0.32), (0.0, 0.18), (2.30, 0.32)):
        parts.append((bm_arch_ring(rx, 0.0, 0.0, span_r - 0.42, span_r + 0.08, rw, segs=18, rot_z=math.pi * 0.5), "M_GAL_CastIronRibs", 0.35))

    # Ridge iron tie-beam with bronze boss
    parts.append((bm_box(0.0, 0.0, span_r - 0.12, seg_len, 0.34, 0.38, bevel=0.03), "M_GAL_CastIronRibs", 0.35))
    parts.append((bm_sphere(0.0, 0.0, span_r - 0.34, 0.22, 0.22, 0.18), "M_GAL_AgedBronze", 0.40))

    obj = make_mesh_obj("SM_GAL_GlassBarrelVault", parts)
    export_obj(obj, "SM_GAL_GlassBarrelVault.fbx")


def build_galleria_lamp():
    """SM_GAL_GalleriaLamp: Ornate 1877 Milanese cast-iron & gilded-bronze 3-globe candelabra streetlamp (4.4 m tall)."""
    clear_scene()
    parts = []
    # Fluted octagonal stone & iron pedestal base
    parts.append((bm_cyl(0.0, 0.0, 0.30, 0.46, 0.60, segs=8, r_top=0.38), "M_GAL_LombardyStone", 0.45))
    parts.append((bm_cyl(0.0, 0.0, 0.90, 0.32, 0.65, segs=10, r_top=0.22), "M_GAL_CastIronRibs", 0.50))
    # Fluted iron column shaft
    parts.append((bm_cyl(0.0, 0.0, 2.35, 0.13, 2.35, segs=12, r_top=0.09), "M_GAL_CastIronRibs", 0.50))
    parts.append((bm_cyl(0.0, 0.0, 3.55, 0.18, 0.22, segs=12), "M_GAL_AgedBronze", 0.50))
    # Center crown 1900K warm frosted globe + bronze finial (smooth high-seg spheres!)
    parts.append((bm_sphere(0.0, 0.0, 4.02, 0.25, 0.25, 0.30, segs=24, rings=16), "M_GAL_CandleGlass", 0.50))
    parts.append((bm_cyl(0.0, 0.0, 4.38, 0.24, 0.18, segs=20, r_top=0.04), "M_GAL_AgedBronze", 0.50))
    # Two symmetrical curved wrought-iron side arms holding warm candlelit globes
    for s in (-1.0, 1.0):
        parts.append((bm_box(s * 0.36, 0.0, 3.52, 0.68, 0.07, 0.08, bevel=0.01), "M_GAL_CastIronRibs", 0.50))
        parts.append((bm_cyl(s * 0.68, 0.0, 3.68, 0.09, 0.26, segs=16), "M_GAL_AgedBronze", 0.50))
        parts.append((bm_sphere(s * 0.68, 0.0, 3.96, 0.21, 0.21, 0.25, segs=24, rings=16), "M_GAL_CandleGlass", 0.50))
        parts.append((bm_cyl(s * 0.68, 0.0, 4.24, 0.18, 0.14, segs=16, r_top=0.03), "M_GAL_AgedBronze", 0.50))

    obj = make_mesh_obj("SM_GAL_GalleriaLamp", parts)
    export_obj(obj, "SM_GAL_GalleriaLamp.fbx")


def build_bistro_table():
    """SM_GAL_BistroTable: Classic Milanese Galleria Caffe marble-top table with bronze rim & 2 wrought-iron chairs."""
    clear_scene()
    parts = []
    # Table pedestal + marble tabletop (Z = 0.78 m)
    parts.append((bm_cyl(0.0, 0.0, 0.05, 0.34, 0.10, segs=12, r_top=0.14), "M_GAL_CastIronRibs", 0.50))
    parts.append((bm_cyl(0.0, 0.0, 0.42, 0.06, 0.68, segs=10), "M_GAL_CastIronRibs", 0.50))
    parts.append((bm_cyl(0.0, 0.0, 0.78, 0.54, 0.06, segs=16), "M_GAL_LombardyStone", 0.55))
    parts.append((bm_cyl(0.0, 0.0, 0.78, 0.56, 0.04, segs=16), "M_GAL_AgedBronze", 0.55))
    # Two period walnut & iron bistro chairs tucked neatly at X = +-0.76 m
    for sx in (-0.76, 0.76):
        parts.append((bm_cyl(sx, 0.0, 0.46, 0.24, 0.05, segs=12), "M_GAL_BoutiqueWalnut", 0.55))
        for lx in (-0.16, 0.16):
            for ly in (-0.16, 0.16):
                parts.append((bm_cyl(sx + lx, ly, 0.23, 0.02, 0.46, segs=6), "M_GAL_CastIronRibs", 0.50))
        # Curved backrest
        parts.append((bm_box(sx + (0.20 if sx > 0 else -0.20), 0.0, 0.74, 0.05, 0.42, 0.52, bevel=0.01), "M_GAL_CastIronRibs", 0.50))

    obj = make_mesh_obj("SM_GAL_BistroTable", parts)
    export_obj(obj, "SM_GAL_BistroTable.fbx")


def build_planter_urn():
    """SM_GAL_PlanterUrn: Sculpted Lombardy limestone pedestal planter with bronze frieze & boxwood/laurel crown."""
    clear_scene()
    parts = []
    # Square stepped stone plinth + fluted classical urn (waist-high CQB cover: 1.25 m tall, 1.1 m wide!)
    parts.append((bm_box(0.0, 0.0, 0.16, 1.14, 1.14, 0.32, bevel=0.04), "M_GAL_LombardyStone", 0.40))
    parts.append((bm_box(0.0, 0.0, 0.64, 0.94, 0.94, 0.66, bevel=0.04), "M_GAL_LombardyStone", 0.40))
    parts.append((bm_box(0.0, 0.0, 0.64, 0.98, 0.98, 0.18, bevel=0.02), "M_GAL_AgedBronze", 0.45))
    parts.append((bm_box(0.0, 0.0, 1.04, 1.10, 1.10, 0.18, bevel=0.03), "M_GAL_LombardyStone", 0.40))
    # Classical urn basin + layered botanical photographic Italian Bay Laurel foliage cards (ZERO sphere blobs!)
    parts.append((bm_cyl(0.0, 0.0, 1.24, 0.36, 0.32, segs=20, r_top=0.48), "M_GAL_LombardyStone", 0.45))
    parts.append((bm_cyl(0.0, 0.0, 1.48, 0.08, 0.42, segs=10), "M_GAL_BoutiqueWalnut", 0.50))
    for k in range(10):
        ang = (2.0 * math.pi * k) / 10.0
        ox, oy = 0.28 * math.cos(ang), 0.28 * math.sin(ang)
        bm_c = bm_foliage_card(0.92, 1.05, bend=0.18, rot_x=0.32, rot_z=ang + math.pi * 0.5, offset=(ox, oy, 2.25 + (k % 2) * 0.14))
        parts.append((bm_c, "M_GAL_LaurelFoliage", 1.0))

    obj = make_mesh_obj("SM_GAL_PlanterUrn", parts)
    export_obj(obj, "SM_GAL_PlanterUrn.fbx")


def build_promenade_rail():
    """SM_GAL_PromenadeRail: 4.8 m wrought-iron & limestone balustrade for the playable 2nd-story Galleria balconies."""
    clear_scene()
    parts = []
    # Stone curb base + end stone piers
    parts.append((bm_box(0.0, 0.0, 0.12, 4.80, 0.28, 0.24, bevel=0.02), "M_GAL_LombardyStone", 0.40))
    for px in (-2.26, 2.26):
        parts.append((bm_box(px, 0.0, 0.56, 0.30, 0.32, 1.12, bevel=0.03), "M_GAL_LombardyStone", 0.40))
        parts.append((bm_sphere(px, 0.0, 1.22, 0.12, 0.12, 0.14, segs=24, rings=16), "M_GAL_AgedBronze", 0.45))
    # Wrought-iron top/bottom rails + delicate classical vertical balusters + gilded bronze scroll rings
    parts.append((bm_box(0.0, 0.0, 1.04, 4.40, 0.12, 0.09, bevel=0.02), "M_GAL_AgedBronze", 0.45))
    parts.append((bm_box(0.0, 0.0, 0.30, 4.40, 0.10, 0.06, bevel=0.01), "M_GAL_CastIronRibs", 0.45))
    for i in range(-9, 10):
        bx = i * 0.22
        parts.append((bm_cyl(bx, 0.0, 0.67, 0.022, 0.72, segs=10), "M_GAL_CastIronRibs", 0.50))
        if i % 3 == 0:
            parts.append((bm_sphere(bx, 0.0, 0.67, 0.055, 0.055, 0.075, segs=18, rings=12), "M_GAL_AgedBronze", 0.50))

    obj = make_mesh_obj("SM_GAL_PromenadeRail", parts)
    apply_photo_displacement(obj, "T_GAL_LombardyStone_Height.png", strength=0.014, subsurf_levels=1, only_mats=("M_GAL_LombardyStone",))
    export_obj(obj, "SM_GAL_PromenadeRail.fbx")


def build_potted_laurel_tree():
    """NEW Tier-2 Tall Milanese Potted Bay Laurel / Olive Tree in Classical Stone & Bronze Planter!"""
    clear_scene()
    parts = []
    parts.append((bm_box(0.0, 0.0, 0.20, 1.48, 1.48, 0.40, bevel=0.04), "M_GAL_LombardyStone", 0.40))
    parts.append((bm_cyl(0.0, 0.0, 0.85, 0.58, 0.92, segs=22, r_top=0.72), "M_GAL_LombardyStone", 0.40))
    parts.append((bm_cyl(0.0, 0.0, 1.34, 0.74, 0.10, segs=22), "M_GAL_AgedBronze", 0.45))
    # Multi-branching dark trunk rising out of planter
    parts.append((bm_cyl(0.0, 0.0, 2.55, 0.14, 2.60, segs=12, r_top=0.08), "M_GAL_BoutiqueWalnut", 0.50))
    for i in range(4):
        a = (2.0 * math.pi * i) / 4.0 + 0.4
        bm_b = bm_cyl(0.0, 0.0, 0.0, 0.08, 1.65, segs=8, r_top=0.04)
        bmesh.ops.rotate(bm_b, verts=bm_b.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(0.45, 3, 'Y'))
        bmesh.ops.rotate(bm_b, verts=bm_b.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(a, 3, 'Z'))
        bmesh.ops.translate(bm_b, vec=(0.45 * math.cos(a), 0.45 * math.sin(a), 3.25), verts=bm_b.verts)
        parts.append((bm_b, "M_GAL_BoutiqueWalnut", 0.50))
    # 24 lush layered photographic Bay Laurel leaf cards forming a refined Milanese courtyard crown!
    for tier_z, rad, n_cards, cw, ch in (
        (4.85, 1.10, 9, 1.65, 1.85),
        (5.75, 0.85, 9, 1.50, 1.70),
        (6.45, 0.45, 6, 1.25, 1.45),
    ):
        for k in range(n_cards):
            ang = (2.0 * math.pi * k) / float(n_cards) + tier_z * 0.65
            ox, oy = rad * math.cos(ang), rad * math.sin(ang)
            bm_c = bm_foliage_card(cw, ch, bend=0.26, rot_x=0.26, rot_z=ang + math.pi * 0.5, offset=(ox, oy, tier_z))
            parts.append((bm_c, "M_GAL_LaurelFoliage", 1.0))

    obj = make_mesh_obj("SM_GAL_PottedLaurelTree", parts)
    export_obj(obj, "SM_GAL_PottedLaurelTree.fbx")


def build_balcony_ivy():
    """NEW Tier-2 Organically Arched Hanging Balcony Vine Drapes for Milanese Forecourt & Promenades!"""
    clear_scene()
    parts = []
    for dx, dy, dz, w, h, ry, rz in (
        ( 0.00, 0.06,  0.12, 2.00, 2.35,  0.00,  0.00),
        (-0.64, 0.14, -0.20, 1.50, 1.95,  0.14,  0.28),
        ( 0.64, 0.14, -0.18, 1.45, 1.90, -0.14, -0.26),
        (-0.20, 0.20, -0.30, 1.55, 1.75,  0.08,  0.15),
        ( 0.26, 0.18, -0.26, 1.50, 2.05, -0.06, -0.16),
    ):
        parts.append((bm_foliage_card(w, h, bend=0.20, rot_y=ry, rot_z=rz, offset=(dx, dy, dz)), "M_GAL_LaurelFoliage", 1.0))
    obj = make_mesh_obj("SM_GAL_BalconyIvy", parts, keep_existing_uvs=True)
    export_obj(obj, "SM_GAL_BalconyIvy.fbx")


if __name__ == "__main__":
    print(f"Sculpting TIER-2 High-Poly Displaced Milan Galleria (1877) FBXs in {OUT_DIR} ...")
    build_triumphal_arch()
    build_arcade_bay()
    build_octagon_glass_dome()
    build_glass_barrel_vault()
    build_galleria_lamp()
    build_bistro_table()
    build_planter_urn()
    build_promenade_rail()
    build_potted_laurel_tree()
    build_balcony_ivy()
    print("DONE")
