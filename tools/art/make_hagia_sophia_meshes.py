#!/usr/bin/env python3
"""Blender 4.5 TIER-2 PHOTOREAL High-Poly Displaced Nanite Sculptor — Byzantine Hagia Sophia (537 AD / 1888).

Upgrades all architectural hero stonework with Blender 4.5 Subdivision + Photographic Height-Map `DISPLACE`
Modifiers (`T_HS_*_Height.png`) + organic edge wear, and adds 3 new Tier-2 storytelling/botanical meshes:
  - SM_HS_MarbleUrn    (carved Byzantine Proconnesian & Porphyry ablution urn on stepped plinth!)
  - SM_HS_IvyCluster   (organically arched staggered hanging Mediterranean vine cards!)
  - SM_HS_CypressTree  (tall slender Constantinople courtyard cypress with layered photographic leaf cards!)
"""
import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "engine", "Content", "Firebird", "RawArt", "HagiaSophia")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name=name)
    return m


def add_uvs(bm, scale=0.32):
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


def apply_photo_displacement(obj, height_png_name: str, strength: float = 0.032, mid_level: float = 0.5, subsurf_levels: int = 1, only_mats=None):
    """Apply real photographic height-map 3D displacement in Blender 4.5 for true Nanite stonework relief.
    When `only_mats` is given, creates a vertex group so ONLY rough masonry/stone displaces while
    polished bronze finials, medallions, and lathe-turned marble columns remain razor-smooth!
    """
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
        for p in obj.data.polygons:
            if p.material_index in allowed_idx:
                verts_in.update(p.vertices)
        # Exclude vertices shared with non-displaced materials so seams stay crisp & watertight!
        verts_out = set()
        for p in obj.data.polygons:
            if p.material_index not in allowed_idx:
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
    disp2.strength = float(strength) * 0.32
    disp2.mid_level = 0.5
    if vg_name:
        disp2.vertex_group = vg_name


def make_mesh_obj(name, parts, smooth_curved=True, keep_existing_uvs=False):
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
        if not keep_existing_uvs:
            add_uvs(bm_part, uv_scale)
        tmp = bpy.data.meshes.new("_tmp")
        bm_part.to_mesh(tmp)
        bm_part.free()
        for p in tmp.polygons:
            p.material_index = mi
            p.use_smooth = bool(is_smooth and smooth_curved)
        bm_all.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)

    bm_all.normal_update()
    bm_all.to_mesh(mesh)
    bm_all.free()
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
    """Curved botanical 3D alpha card with organic arched top contour & clean 0..1 UVs."""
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


def bm_arch_ring(cx, cy, cz, inner_r, outer_r, depth, segs=16, rot_z=0.0):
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


def build_pendentive_dome():
    """SM_HS_PendentiveDome: Hagia Sophia's iconic 22.4 m diameter shallow ribbed gold-mosaic dome
    riding on a ring of 24 sunlit arched clerestory windows + 4 soaring gilded pendentives!
    Origin Z=0 sits at top of nave arches (Z=11.6 m in level); apex reaches +13.0 m (24.6 m total!).
    """
    clear_scene()
    parts = []
    r_dome = 11.20
    win_h = 2.90
    dome_h = 8.40
    n_seg = 24
    n_rings = 6

    # 1. Base cornice drum ring + 24 Byzantine clerestory window piers (leaving REAL sunlit openings between!)
    for i in range(n_seg):
        a0 = (2.0 * math.pi * i) / n_seg
        am = (2.0 * math.pi * (i + 0.5)) / n_seg
        seg_w = 2.0 * r_dome * math.sin(math.pi / n_seg) + 0.25

        # Lower & upper gold-mosaic cornice rings framing the 24-window "ring of light"
        for rz, rh in ((0.45, 0.90), (win_h + 0.95, 0.85)):
            bm = bm_box(0.0, 0.0, 0.0, 1.05, seg_w, rh)
            bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(am, 3, 'Z'))
            bmesh.ops.translate(bm, vec=(r_dome * math.cos(am), r_dome * math.sin(am), rz), verts=bm.verts)
            parts.append((bm, "M_HS_GoldMosaic", 0.26, False))

        # Sculpted exterior-buttressed clerestory window pier at angle a0 (leaves 1.8 m clear sky-lit window between!)
        bm_p = bm_box(0.0, 0.0, 0.0, 1.35, 0.95, win_h)
        bmesh.ops.rotate(bm_p, verts=bm_p.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(a0, 3, 'Z'))
        bmesh.ops.translate(bm_p, vec=((r_dome + 0.15) * math.cos(a0), (r_dome + 0.15) * math.sin(a0), 0.90 + win_h * 0.5), verts=bm_p.verts)
        parts.append((bm_p, "M_HS_ByzantineBrick", 0.28, False))

    # 2. Watertight shallow gold-mosaic ribbed dome shell curving INWARD (rot_y = -tilt!) from R=11.2 to closed crown!
    z_spring = win_h + 1.30
    for r_idx in range(n_rings):
        el0 = (r_idx / float(n_rings)) * (math.pi * 0.48)
        el1 = ((r_idx + 1) / float(n_rings)) * (math.pi * 0.48)
        rad0 = r_dome * math.cos(el0)
        rad1 = max(0.35, r_dome * math.cos(el1))
        z0 = z_spring + dome_h * math.sin(el0)
        z1 = z_spring + dome_h * math.sin(el1)
        rad_m = 0.5 * (rad0 + rad1)
        z_m = 0.5 * (z0 + z1)
        panel_h = math.hypot(rad0 - rad1, z1 - z0) + 0.28
        tilt = math.atan2(rad0 - rad1, z1 - z0)

        for i in range(n_seg):
            a0 = (2.0 * math.pi * i) / n_seg
            am = (2.0 * math.pi * (i + 0.5)) / n_seg
            seg_w = 2.0 * rad_m * math.sin(math.pi / n_seg) + 0.42

            # Inner Gold Mosaic dome shell (watertight!)
            bm_in = bm_box(0.0, 0.0, 0.0, 0.36, seg_w, panel_h)
            bmesh.ops.rotate(bm_in, verts=bm_in.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-tilt, 3, 'Y'))
            bmesh.ops.rotate(bm_in, verts=bm_in.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(am, 3, 'Z'))
            bmesh.ops.translate(bm_in, vec=(rad_m * math.cos(am), rad_m * math.sin(am), z_m), verts=bm_in.verts)
            parts.append((bm_in, "M_HS_GoldMosaic", 0.22, False))

            # Exterior weathered lead dome roof sheathing
            bm_out = bm_box(0.0, 0.0, 0.0, 0.24, seg_w + 0.14, panel_h + 0.10)
            bmesh.ops.rotate(bm_out, verts=bm_out.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-tilt, 3, 'Y'))
            bmesh.ops.rotate(bm_out, verts=bm_out.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(am, 3, 'Z'))
            bmesh.ops.translate(bm_out, vec=((rad_m + 0.34) * math.cos(am), (rad_m + 0.34) * math.sin(am), z_m + 0.14), verts=bm_out.verts)
            parts.append((bm_out, "M_HS_LeadDomeRoof", 0.20, False))

            # Sculpted golden meridian dome ribs (24 classic Hagia Sophia ribs converging at apex!)
            bm_rib = bm_box(0.0, 0.0, 0.0, 0.42, 0.34, panel_h + 0.14)
            bmesh.ops.rotate(bm_rib, verts=bm_rib.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-tilt, 3, 'Y'))
            bmesh.ops.rotate(bm_rib, verts=bm_rib.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(a0, 3, 'Z'))
            bmesh.ops.translate(bm_rib, vec=((rad_m - 0.16) * math.cos(a0), (rad_m - 0.16) * math.sin(a0), z_m), verts=bm_rib.verts)
            parts.append((bm_rib, "M_HS_AgedBronze", 0.30, False))

    # 3. Crown medallion cap + Exterior Gilded Crescent/Finial Spire!
    apex_z = z_spring + dome_h
    parts.append((bm_cyl(0.0, 0.0, apex_z - 0.10, 2.20, 0.65, segs=24), "M_HS_GoldMosaic", 0.30, True))
    parts.append((bm_cyl(0.0, 0.0, apex_z + 0.35, 2.40, 0.55, segs=24, r_top=0.45), "M_HS_LeadDomeRoof", 0.28, True))
    parts.append((bm_cyl(0.0, 0.0, apex_z + 2.20, 0.14, 3.20, segs=12, r_top=0.04), "M_HS_AgedBronze", 0.40, True))
    parts.append((bm_sphere(0.0, 0.0, apex_z + 1.50, 0.42, 0.42, 0.42, segs=20, rings=14), "M_HS_AgedBronze", 0.40, True))

    # 4. Four soaring triangular Gold-Mosaic Pendentive Sails anchoring the round dome onto the 4 corner piers!
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        bm_pd = bm_box(0.0, 0.0, 0.0, 5.20, 4.80, 4.40)
        bmesh.ops.rotate(bm_pd, verts=bm_pd.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rad, 3, 'Z'))
        bmesh.ops.translate(bm_pd, vec=(10.2 * math.cos(rad), 10.2 * math.sin(rad), -1.60), verts=bm_pd.verts)
        parts.append((bm_pd, "M_HS_GoldMosaic", 0.24, False))

    obj = make_mesh_obj("SM_HS_PendentiveDome", parts)
    export_obj(obj, "SM_HS_PendentiveDome.fbx")


def build_semi_dome():
    """SM_HS_SemiDome: 16.8 m span cascading half-dome apse shell (flanks East & West of central dome!).
    Open flat face points along local -X; curved half-dome projects toward +X.
    """
    clear_scene()
    parts = []
    r_base = 8.80
    dome_h = 6.60
    n_arc = 12
    n_rings = 5

    for r_idx in range(n_rings):
        el0 = (r_idx / float(n_rings)) * (math.pi * 0.48)
        el1 = ((r_idx + 1) / float(n_rings)) * (math.pi * 0.48)
        rad0 = r_base * math.cos(el0)
        rad1 = max(0.30, r_base * math.cos(el1))
        z0 = dome_h * math.sin(el0)
        z1 = dome_h * math.sin(el1)
        rad_m = 0.5 * (rad0 + rad1)
        z_m = 0.5 * (z0 + z1)
        panel_h = math.hypot(rad0 - rad1, z1 - z0) + 0.26
        tilt = math.atan2(rad0 - rad1, z1 - z0)

        for i in range(n_arc):
            # Span angles from -pi/2 to +pi/2 (curved shell toward +X!)
            a0 = -math.pi * 0.5 + math.pi * i / n_arc
            a1 = -math.pi * 0.5 + math.pi * (i + 1) / n_arc
            am = 0.5 * (a0 + a1)
            seg_w = 2.0 * rad_m * math.sin(math.pi / (2.0 * n_arc)) + 0.36

            bm_in = bm_box(0.0, 0.0, 0.0, 0.36, seg_w, panel_h)
            bmesh.ops.rotate(bm_in, verts=bm_in.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-tilt, 3, 'Y'))
            bmesh.ops.rotate(bm_in, verts=bm_in.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(am, 3, 'Z'))
            bmesh.ops.translate(bm_in, vec=(rad_m * math.cos(am), rad_m * math.sin(am), z_m), verts=bm_in.verts)
            parts.append((bm_in, "M_HS_GoldMosaic", 0.22, False))

            bm_out = bm_box(0.0, 0.0, 0.0, 0.24, seg_w + 0.12, panel_h + 0.10)
            bmesh.ops.rotate(bm_out, verts=bm_out.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-tilt, 3, 'Y'))
            bmesh.ops.rotate(bm_out, verts=bm_out.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(am, 3, 'Z'))
            bmesh.ops.translate(bm_out, vec=((rad_m + 0.32) * math.cos(am), (rad_m + 0.32) * math.sin(am), z_m + 0.12), verts=bm_out.verts)
            parts.append((bm_out, "M_HS_LeadDomeRoof", 0.22, False))

    # Front golden triumphal arch rim at X = 0
    parts.append((bm_arch_ring(0.0, 0.0, 0.0, r_base - 0.55, r_base + 0.45, 0.90, segs=18, rot_z=math.pi * 0.5), "M_HS_GoldMosaic", 0.24, False))

    obj = make_mesh_obj("SM_HS_SemiDome", parts)
    export_obj(obj, "SM_HS_SemiDome.fbx")


def build_byzantine_bay():
    """SM_HS_ByzantineBay: 4.8 m wide x 11.8 m tall SYMMETRIC open walk-through 2-story Byzantine colonnade!
    Ground floor (Z=0..4.2 m): Open 3.6 m wide Verd Antique monolithic marble column arcade (walk straight through!).
    2nd Story (Z=4.2..8.6 m): Open Imperial Gallery arcade with paired Imperial Porphyry columns & golden impost capitals!
    3rd Story (Z=8.6..11.8 m): Gold-mosaic clerestory wall with twin arched windows & Proconnesian cornice!
    100% symmetric front/back in Y so it looks breathtaking from both the Nave AND Side Aisles!
    """
    clear_scene()
    parts = []
    # Ground-floor flanking monolithic Verd Antique green marble columns (X = +-2.05 m -> 3.4 m clear walk opening!)
    for px in (-2.05, 2.05):
        # Proconnesian marble Attic base plinth
        parts.append((bm_box(px, 0.0, 0.32, 0.92, 0.92, 0.64, bevel=0.04), "M_HS_ProconnesianMarble", 0.35, False))
        # Monolithic Verd Antique shaft + bronze collar rings
        parts.append((bm_cyl(px, 0.0, 2.05, 0.34, 2.86, segs=24, r_top=0.31), "M_HS_VerdAntique", 0.38, True))
        parts.append((bm_cyl(px, 0.0, 0.68, 0.38, 0.10, segs=24), "M_HS_AgedBronze", 0.40, True))
        parts.append((bm_cyl(px, 0.0, 3.42, 0.36, 0.10, segs=24), "M_HS_AgedBronze", 0.40, True))
        # Flared carved Byzantine basket capital + impost block
        parts.append((bm_cyl(px, 0.0, 3.74, 0.32, 0.56, segs=16, r_top=0.48), "M_HS_ProconnesianMarble", 0.40, False))
        parts.append((bm_box(px, 0.0, 4.10, 0.98, 0.98, 0.24, bevel=0.03), "M_HS_AgedBronze", 0.40, False))

    # Semicircular marble & gold-mosaic arcade arch spanning X = -2.05..+2.05 m at spring Z = 2.65 m
    parts.append((bm_arch_ring(0.0, 0.0, 2.65, 1.62, 2.08, 0.86, segs=16), "M_HS_ProconnesianMarble", 0.30, False))
    # Spandrel frieze carrying the 2nd-story Imperial Gallery floor (Z = 4.20 m!)
    parts.append((bm_box(0.0, 0.0, 4.35, 4.80, 1.06, 0.54, bevel=0.04), "M_HS_ProconnesianMarble", 0.28, False))

    # --- 2ND STORY (Z = 4.2..8.6 m): Imperial Gallery Open Arcade with Imperial Porphyry Columns ---
    for px in (-2.05, 0.0, 2.05):
        r_c = 0.26 if px != 0.0 else 0.22
        parts.append((bm_box(px, 0.0, 4.78, 0.68, 0.68, 0.36, bevel=0.03), "M_HS_ProconnesianMarble", 0.38, False))
        parts.append((bm_cyl(px, 0.0, 6.28, r_c, 2.68, segs=24, r_top=r_c * 0.92), "M_HS_ImperialPorphyry", 0.38, True))
        parts.append((bm_cyl(px, 0.0, 7.82, r_c, 0.44, segs=16, r_top=r_c * 1.45), "M_HS_AgedBronze", 0.42, False))
    # Twin gallery arches
    for ax in (-1.02, 1.02):
        parts.append((bm_arch_ring(ax, 0.0, 7.45, 0.72, 1.04, 0.74, segs=12), "M_HS_GoldMosaic", 0.32, False))

    # --- 3RD STORY (Z = 8.6..11.8 m): Gold-Mosaic Tympanum Wall & Grand Dome-Spring Cornice ---
    parts.append((bm_box(0.0, 0.0, 8.75, 4.84, 1.12, 0.46, bevel=0.04), "M_HS_ProconnesianMarble", 0.28, False))
    parts.append((bm_box(0.0, 0.0, 10.20, 4.80, 0.80, 2.55), "M_HS_GoldMosaic", 0.26, False))
    # Twin gilded clerestory medallions on both faces (rotated vertical flat against facade!)
    for mx in (-1.20, 1.20):
        for my in (-0.44, 0.44):
            bm_m = bm_cyl(0.0, 0.0, 0.0, 0.62, 0.14, segs=24)
            bmesh.ops.rotate(bm_m, verts=bm_m.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, 'X'))
            bmesh.ops.translate(bm_m, vec=(mx, my, 10.20), verts=bm_m.verts)
            parts.append((bm_m, "M_HS_AgedBronze", 0.40, True))
    parts.append((bm_box(0.0, 0.0, 11.65, 4.88, 1.28, 0.48, bevel=0.05), "M_HS_ProconnesianMarble", 0.26, False))

    obj = make_mesh_obj("SM_HS_ByzantineBay", parts)
    apply_photo_displacement(obj, "T_HS_ProconnesianMarble_Height.png", strength=0.018, subsurf_levels=1, only_mats=("M_HS_ProconnesianMarble",))
    export_obj(obj, "SM_HS_ByzantineBay.fbx")


def build_imperial_facade():
    """SM_HS_ImperialFacade: 15.6 m wide x 16.4 m tall banded Byzantine triple-portal West entrance!
    Center Imperial Gate: 5.2 m wide x 7.4 m tall clear walkable opening!
    """
    clear_scene()
    parts = []
    # Four heavy banded brick-and-limestone buttress piers (subdivided for crisp brick/stone Nanite displacement!)
    for px, pw in ((-7.2, 1.4), (-3.4, 1.6), (3.4, 1.6), (7.2, 1.4)):
        parts.append((bm_box(px, 0.0, 0.55, pw + 0.26, 2.40, 1.10, bevel=0.05, subdiv=2), "M_HS_ProconnesianMarble", 0.30, True))
        parts.append((bm_box(px, 0.0, 7.60, pw, 2.15, 13.00, bevel=0.04, subdiv=3), "M_HS_ByzantineBrick", 0.25, True))
        # Engaged Imperial Porphyry front/back columns
        for sy in (-1.12, 1.12):
            parts.append((bm_cyl(px, sy, 5.40, 0.34, 8.60, segs=24, r_top=0.30), "M_HS_ImperialPorphyry", 0.36, True))
            parts.append((bm_box(px, sy, 9.95, 0.84, 0.84, 0.48, bevel=0.03), "M_HS_AgedBronze", 0.40, False))

    # Central Imperial Portal Arch (clear width 5.2 m, spring Z=5.8 m, apex Z=8.4 m!)
    parts.append((bm_arch_ring(0.0, 0.0, 5.80, 2.60, 3.55, 2.15, segs=18), "M_HS_ProconnesianMarble", 0.28, False))
    # Gold-mosaic lunette tympanum frieze above Imperial Gate + vertical bronze sunburst medallions!
    parts.append((bm_box(0.0, 0.0, 11.80, 6.40, 1.92, 4.80), "M_HS_GoldMosaic", 0.24, False))
    for my in (-1.00, 1.00):
        bm_sun = bm_cyl(0.0, 0.0, 0.0, 1.45, 0.18, segs=24)
        bmesh.ops.rotate(bm_sun, verts=bm_sun.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, 'X'))
        bmesh.ops.translate(bm_sun, vec=(0.0, my, 11.90), verts=bm_sun.verts)
        parts.append((bm_sun, "M_HS_AgedBronze", 0.36, True))

    # Flanking side portals (clear width 2.2 m, spring Z=3.4 m) + upper Byzantine arched clerestory
    for sx in (-5.30, 5.30):
        parts.append((bm_arch_ring(sx, 0.0, 3.40, 1.10, 1.68, 2.10, segs=14), "M_HS_ProconnesianMarble", 0.30, False))
        parts.append((bm_box(sx, 0.0, 9.60, 2.45, 1.96, 9.20), "M_HS_ByzantineBrick", 0.26, False))
        parts.append((bm_box(sx, -1.02, 8.60, 1.25, 0.16, 2.60), "M_HS_CandleGlass", 0.38, False))

    # Monumental Byzantine stepped cornice & lead-roofed pediment crest (Z = 14.2..16.4 m)
    parts.append((bm_box(0.0, 0.0, 14.45, 16.20, 2.65, 0.72, bevel=0.05), "M_HS_ProconnesianMarble", 0.24, False))
    parts.append((bm_box(0.0, 0.0, 15.55, 15.40, 2.10, 1.55), "M_HS_ByzantineBrick", 0.25, False))
    parts.append((bm_box(0.0, 0.0, 16.45, 15.80, 2.40, 0.44, bevel=0.04), "M_HS_LeadDomeRoof", 0.26, False))

    obj = make_mesh_obj("SM_HS_ImperialFacade", parts)
    apply_photo_displacement(obj, "T_HS_ByzantineBrick_Height.png", strength=0.032, subsurf_levels=1, only_mats=("M_HS_ByzantineBrick", "M_HS_ProconnesianMarble"))
    export_obj(obj, "SM_HS_ImperialFacade.fbx")


def build_spire_tower():
    """SM_HS_SpireTower: 32 m tall slender Constantinople octagonal limestone spire minaret/bell tower."""
    clear_scene()
    parts = []
    # Square stepped limestone plinth base (Z = 0..6.4 m)
    parts.append((bm_box(0.0, 0.0, 3.20, 3.80, 3.80, 6.40, bevel=0.06), "M_HS_ByzantineBrick", 0.26, False))
    parts.append((bm_box(0.0, 0.0, 6.55, 4.10, 4.10, 0.45, bevel=0.04), "M_HS_ProconnesianMarble", 0.30, False))
    # Tall fluted 12-sided Constantinople shaft (Z = 6.8..24.5 m) with two carved muqarnas/marble balconies!
    parts.append((bm_cyl(0.0, 0.0, 15.65, 1.48, 17.70, segs=16, r_top=1.24), "M_HS_ProconnesianMarble", 0.28, True))
    for bz, br in ((14.20, 2.02), (21.60, 1.84)):
        parts.append((bm_cyl(0.0, 0.0, bz, br * 0.72, 0.90, segs=16, r_top=br), "M_HS_ProconnesianMarble", 0.34, False))
        parts.append((bm_cyl(0.0, 0.0, bz + 0.85, br, 0.92, segs=16), "M_HS_AgedBronze", 0.36, False))
    # Conical pewter-lead spire & gilded finial (Z = 24.5..32.0 m)
    parts.append((bm_cyl(0.0, 0.0, 27.60, 1.32, 6.20, segs=16, r_top=0.10), "M_HS_LeadDomeRoof", 0.30, True))
    parts.append((bm_cyl(0.0, 0.0, 31.30, 0.09, 1.80, segs=12, r_top=0.03), "M_HS_AgedBronze", 0.40, True))
    parts.append((bm_sphere(0.0, 0.0, 31.00, 0.26, 0.26, 0.26, segs=18, rings=12), "M_HS_AgedBronze", 0.40, True))

    obj = make_mesh_obj("SM_HS_SpireTower", parts)
    apply_photo_displacement(obj, "T_HS_ByzantineBrick_Height.png", strength=0.024, subsurf_levels=1, only_mats=("M_HS_ByzantineBrick",))
    export_obj(obj, "SM_HS_SpireTower.fbx")


def build_polycandelon():
    """SM_HS_Polycandelon: Iconic Hagia Sophia suspended circular gilded-bronze chandelier (3.2 m dia) with 12 warm lamps!
    Origin Z=0 is at the chandelier ring; suspension iron chains rise +8.4 m up into the vault!
    """
    clear_scene()
    parts = []
    r_ring = 1.62
    n_lamps = 12
    # Main circular gilded-bronze crown hoop + inner decorative ring
    for i in range(24):
        am = (2.0 * math.pi * (i + 0.5)) / 24.0
        seg_w = 2.0 * r_ring * math.sin(math.pi / 24.0) + 0.04
        bm = bm_box(0.0, 0.0, 0.0, 0.14, seg_w, 0.24, bevel=0.01)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(am, 3, 'Z'))
        bmesh.ops.translate(bm, vec=(r_ring * math.cos(am), r_ring * math.sin(am), 0.12), verts=bm.verts)
        parts.append((bm, "M_HS_AgedBronze", 0.50, False))

    # 12 warm 1900K frosted glass oil lamps sitting around the ring
    for i in range(n_lamps):
        a = (2.0 * math.pi * i) / n_lamps
        lx, ly = (r_ring + 0.08) * math.cos(a), (r_ring + 0.08) * math.sin(a)
        parts.append((bm_cyl(lx, ly, 0.24, 0.12, 0.14, segs=14, r_top=0.14), "M_HS_AgedBronze", 0.50, True))
        parts.append((bm_sphere(lx, ly, 0.44, 0.13, 0.13, 0.18, segs=18, rings=12), "M_HS_CandleGlass", 0.50, True))

    # 4 radial cross-struts + central gilded boss + long forged iron suspension chains rising to Z = +8.4 m
    for a in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        bm_s = bm_box(0.0, 0.0, 0.0, r_ring, 0.06, 0.08)
        bmesh.ops.rotate(bm_s, verts=bm_s.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(a, 3, 'Z'))
        bmesh.ops.translate(bm_s, vec=(r_ring * 0.5 * math.cos(a), r_ring * 0.5 * math.sin(a), 0.14), verts=bm_s.verts)
        parts.append((bm_s, "M_HS_AgedBronze", 0.50, False))
        # Angled suspension chain rod rising to central gather ring at Z = 2.6 m
        parts.append((bm_cyl(r_ring * 0.5 * math.cos(a), r_ring * 0.5 * math.sin(a), 1.40, 0.025, 2.60, segs=8), "M_HS_LeadDomeRoof", 0.50, True))
    parts.append((bm_sphere(0.0, 0.0, 0.14, 0.26, 0.26, 0.22, segs=20, rings=14), "M_HS_AgedBronze", 0.50, True))
    parts.append((bm_cyl(0.0, 0.0, 4.80, 0.045, 8.80, segs=10), "M_HS_LeadDomeRoof", 0.50, True))

    obj = make_mesh_obj("SM_HS_Polycandelon", parts)
    export_obj(obj, "SM_HS_Polycandelon.fbx")


def build_standing_lamp():
    """SM_HS_StandingLamp: Ornate 2.8 m tall Byzantine cast-bronze tripod oil candelabra standard."""
    clear_scene()
    parts = []
    parts.append((bm_cyl(0.0, 0.0, 0.18, 0.44, 0.36, segs=12, r_top=0.30), "M_HS_ProconnesianMarble", 0.45, False))
    parts.append((bm_cyl(0.0, 0.0, 1.38, 0.11, 2.08, segs=18, r_top=0.075), "M_HS_AgedBronze", 0.48, True))
    for bz in (0.95, 1.75, 2.38):
        parts.append((bm_sphere(0.0, 0.0, bz, 0.16, 0.16, 0.12, segs=18, rings=12), "M_HS_AgedBronze", 0.50, True))
    # Flared bronze oil dish + warm 1900K glass flame globe
    parts.append((bm_cyl(0.0, 0.0, 2.48, 0.14, 0.18, segs=18, r_top=0.34), "M_HS_AgedBronze", 0.50, True))
    parts.append((bm_sphere(0.0, 0.0, 2.74, 0.22, 0.22, 0.28, segs=22, rings=14), "M_HS_CandleGlass", 0.50, True))

    obj = make_mesh_obj("SM_HS_StandingLamp", parts)
    export_obj(obj, "SM_HS_StandingLamp.fbx")


def build_imperial_pulpit():
    """SM_HS_ImperialPulpit: Carved Proconnesian & Porphyry Byzantine Ambo / Urn plinth (1.28 m tall waist-high cover!)."""
    clear_scene()
    parts = []
    parts.append((bm_box(0.0, 0.0, 0.16, 1.70, 1.30, 0.32, bevel=0.04), "M_HS_ProconnesianMarble", 0.40, False))
    parts.append((bm_box(0.0, 0.0, 0.74, 1.48, 1.08, 0.86, bevel=0.04), "M_HS_ProconnesianMarble", 0.40, False))
    parts.append((bm_box(0.0, 0.0, 0.74, 1.54, 0.74, 0.56, bevel=0.02), "M_HS_ImperialPorphyry", 0.45, False))
    parts.append((bm_box(0.0, 0.0, 0.74, 1.10, 1.14, 0.56, bevel=0.02), "M_HS_ImperialPorphyry", 0.45, False))
    parts.append((bm_box(0.0, 0.0, 1.24, 1.66, 1.26, 0.16, bevel=0.03), "M_HS_AgedBronze", 0.45, False))

    obj = make_mesh_obj("SM_HS_ImperialPulpit", parts)
    apply_photo_displacement(obj, "T_HS_ProconnesianMarble_Height.png", strength=0.016, subsurf_levels=1, only_mats=("M_HS_ProconnesianMarble",))
    export_obj(obj, "SM_HS_ImperialPulpit.fbx")


def build_marble_parapet():
    """SM_HS_MarbleParapet: 4.8 m carved Proconnesian marble Byzantine Imperial Gallery parapet screen!"""
    clear_scene()
    parts = []
    # Base plinth + carved relief slab + gilded-bronze top rail
    parts.append((bm_box(0.0, 0.0, 0.12, 4.80, 0.28, 0.24, bevel=0.02), "M_HS_ProconnesianMarble", 0.38, False))
    parts.append((bm_box(0.0, 0.0, 0.62, 4.52, 0.16, 0.78, bevel=0.02), "M_HS_ProconnesianMarble", 0.38, False))
    # Two inlaid Imperial Porphyry lozenge panels + bronze rosette bosses on both faces
    for lx in (-1.15, 1.15):
        parts.append((bm_box(lx, 0.0, 0.62, 1.65, 0.20, 0.54, bevel=0.02), "M_HS_ImperialPorphyry", 0.45, False))
        parts.append((bm_sphere(lx,  0.12, 0.62, 0.15, 0.07, 0.15, segs=18, rings=12), "M_HS_AgedBronze", 0.50, True))
        parts.append((bm_sphere(lx, -0.12, 0.62, 0.15, 0.07, 0.15, segs=18, rings=12), "M_HS_AgedBronze", 0.50, True))
    # End marble posts with smooth gilded bronze orb finials
    for px in (-2.26, 0.0, 2.26):
        parts.append((bm_box(px, 0.0, 0.58, 0.30, 0.32, 1.16, bevel=0.03), "M_HS_ProconnesianMarble", 0.40, False))
        parts.append((bm_sphere(px, 0.0, 1.24, 0.12, 0.12, 0.14, segs=24, rings=16), "M_HS_AgedBronze", 0.48, True))
    parts.append((bm_box(0.0, 0.0, 1.06, 4.60, 0.24, 0.11, bevel=0.02), "M_HS_AgedBronze", 0.45, False))

    obj = make_mesh_obj("SM_HS_MarbleParapet", parts)
    apply_photo_displacement(obj, "T_HS_ProconnesianMarble_Height.png", strength=0.014, subsurf_levels=1, only_mats=("M_HS_ProconnesianMarble",))
    export_obj(obj, "SM_HS_MarbleParapet.fbx")


def build_marble_urn():
    """NEW Tier-2 Monumental Pergamon/Byzantine Proconnesian Marble Ablution Urn (real Hagia Sophia icon!)."""
    clear_scene()
    parts = []
    # Stepped octagonal base plinth + pedestal
    parts.append((bm_box(0.0, 0.0, 0.14, 1.38, 1.38, 0.28, bevel=0.04, subdiv=2), "M_HS_ImperialPorphyry", 0.42, True))
    parts.append((bm_cyl(0.0, 0.0, 0.46, 0.56, 0.36, segs=24, r_top=0.38), "M_HS_ProconnesianMarble", 0.45, True))
    parts.append((bm_cyl(0.0, 0.0, 0.72, 0.38, 0.20, segs=24, r_top=0.44), "M_HS_AgedBronze", 0.50, True))
    # Classical fluted monolithic marble urn belly + flared bronze-rimmed neck!
    parts.append((bm_sphere(0.0, 0.0, 1.28, 0.72, 0.72, 0.64, segs=28, rings=18), "M_HS_ProconnesianMarble", 0.40, True))
    parts.append((bm_cyl(0.0, 0.0, 1.88, 0.46, 0.24, segs=24, r_top=0.58), "M_HS_ProconnesianMarble", 0.45, True))
    parts.append((bm_cyl(0.0, 0.0, 2.02, 0.60, 0.08, segs=24, r_top=0.60), "M_HS_AgedBronze", 0.50, True))
    # Twin carved bronze side ring handles
    for sx in (-0.72, 0.72):
        parts.append((bm_box(sx, 0.0, 1.48, 0.18, 0.14, 0.44, bevel=0.03), "M_HS_AgedBronze", 0.50, True))
    obj = make_mesh_obj("SM_HS_MarbleUrn", parts)
    apply_photo_displacement(obj, "T_HS_ProconnesianMarble_Height.png", strength=0.012, subsurf_levels=1, only_mats=("M_HS_ProconnesianMarble",))
    export_obj(obj, "SM_HS_MarbleUrn.fbx")


def build_ivy_cluster():
    """NEW Tier-2 Organically Arched Mediterranean Climbing Vine Cluster (zero straight top edges!)."""
    clear_scene()
    parts = []
    for dx, dy, dz, w, h, ry, rz in (
        ( 0.00, 0.06,  0.14, 2.15, 2.65,  0.00,  0.00),
        (-0.72, 0.14, -0.22, 1.60, 2.15,  0.14,  0.30),
        ( 0.72, 0.14, -0.18, 1.55, 2.10, -0.14, -0.28),
        (-0.24, 0.22, -0.34, 1.68, 1.90,  0.08,  0.16),
        ( 0.30, 0.20, -0.28, 1.62, 2.30, -0.06, -0.18),
    ):
        parts.append((bm_foliage_card(w, h, bend=0.22, rot_y=ry, rot_z=rz, offset=(dx, dy, dz)), "M_HS_MediterraneanFoliage", 1.0, True))
    obj = make_mesh_obj("SM_HS_IvyCluster", parts, keep_existing_uvs=True)
    export_obj(obj, "SM_HS_IvyCluster.fbx")


def build_cypress_tree():
    """NEW Tier-2 Constantinople Columnar Courtyard Cypress & Olive Tree (36 layered photographic leaf cards!)."""
    clear_scene()
    parts = []
    # Tall textured cypress trunk rising through core
    parts.append((bm_cyl(0.0, 0.0, 4.00, 0.26, 8.00, segs=12, r_top=0.08, subdiv=2), "M_HS_CypressBark", 0.45, True))
    # 5 tapering tiers of feathery photographic leaf cards creating a classic Mediterranean cypress silhouette!
    for tier_z, rad, n_cards, card_w, card_h in (
        (3.80, 0.95, 8, 1.65, 2.10),
        (5.40, 0.86, 8, 1.55, 2.05),
        (7.00, 0.70, 8, 1.40, 1.95),
        (8.50, 0.48, 6, 1.20, 1.75),
        (9.80, 0.24, 6, 0.92, 1.45),
    ):
        for k in range(n_cards):
            ang = (2.0 * math.pi * k) / float(n_cards) + tier_z * 0.55
            ox = rad * math.cos(ang)
            oy = rad * math.sin(ang)
            bm_c = bm_foliage_card(card_w, card_h, bend=0.26, rot_x=0.22, rot_z=ang + math.pi * 0.5, offset=(ox, oy, tier_z))
            parts.append((bm_c, "M_HS_MediterraneanFoliage", 1.0, True))

    mesh = bpy.data.meshes.new("SM_HS_CypressTree")
    obj = bpy.data.objects.new("SM_HS_CypressTree", mesh)
    bpy.context.collection.objects.link(obj)
    mat_index = {}
    bm_all = bmesh.new()
    for bm_part, mat_name, uv_scale, is_smooth in parts:
        if mat_name not in mat_index:
            mat_index[mat_name] = len(obj.data.materials)
            obj.data.materials.append(get_mat(mat_name))
        mi = mat_index[mat_name]
        if mat_name != "M_HS_MediterraneanFoliage":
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
    export_obj(obj, "SM_HS_CypressTree.fbx")


if __name__ == "__main__":
    print(f"Sculpting TIER-2 High-Poly Displaced Byzantine Hagia Sophia FBXs in {OUT_DIR} ...")
    build_pendentive_dome()
    build_semi_dome()
    build_byzantine_bay()
    build_imperial_facade()
    build_spire_tower()
    build_polycandelon()
    build_standing_lamp()
    build_imperial_pulpit()
    build_marble_parapet()
    build_marble_urn()
    build_ivy_cluster()
    build_cypress_tree()
    print("DONE")
