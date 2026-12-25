r"""FIREBIRD & GamesOS Reusable Old-World Distant Horizon, Skyline & Foliage Ring.

Tier-1 AAA Environment Upgrade:
No resurrected cathedral, palace, or arcade should float inside an empty sky void!
This helper surrounds any arena cleanly outside its playable footprint (`inner_radius_cm`) with:
  1. An extended Old-World stone/earth city apron (`NO_COLLISION`) preventing bottom-of-world gaps.
  2. A 360-degree European 1888 Old-World skyline ring: layered limestone palazzos, mansard
     rooftops, distant cathedral bell-towers, and weathered verdigris copper domes.
  3. Rolling outer Mediterranean / Alpine horizon hills catching True-Earth Dawn/Dusk atmosphere.
  4. Desaturated Mediterranean columnar cypress & umbrella pine clusters (`NO_COLLISION`) framing
     forecourt sightlines and distant boulevards (strictly True-Earth muted olive tones — zero neon green!).

All actors are strictly non-colliding (`FBNoCol`) so gameplay sightlines and swept walks stay 100% untouched.
"""
import math
import unreal as u


def _make_horizon_mat(mat_dir: str, name: str, rgb, rough: float = 0.84, metal: float = 0.0):
    asset_tools = u.AssetToolsHelpers.get_asset_tools()
    mel = u.MaterialEditingLibrary
    eal = u.EditorAssetLibrary
    full = f"{mat_dir}/{name}"
    existing = u.load_asset(full)
    if existing:
        return existing
    mat = asset_tools.create_asset(name, mat_dir, u.Material, u.MaterialFactoryNew())
    c = mel.create_material_expression(mat, u.MaterialExpressionConstant3Vector, -280, -120)
    c.constant = u.LinearColor(*rgb, 1.0)
    mel.connect_material_property(c, "", u.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(mat, u.MaterialExpressionConstant, -280, 60)
    r.r = float(rough)
    mel.connect_material_property(r, "", u.MaterialProperty.MP_ROUGHNESS)
    m = mel.create_material_expression(mat, u.MaterialExpressionConstant, -280, 180)
    m.r = float(metal)
    mel.connect_material_property(m, "", u.MaterialProperty.MP_METALLIC)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


def spawn_old_world_horizon(
    tag_name: str,
    center_xy=(0.0, 0.0),
    inner_radius_cm: float = 4400.0,
    stone_mat=None,
    roof_mat=None,
    copper_mat=None,
    city_seed: int = 1877,
    folder: str = "WorldHorizon",
    apron_z_cm: float = -65.0,
) -> int:
    """Spawn a 360-degree Old-World city skyline, rolling hills, and cypress foliage ring."""
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    cube = u.load_asset("/Engine/BasicShapes/Cube")
    cyl = u.load_asset("/Engine/BasicShapes/Cylinder")
    sph = u.load_asset("/Engine/BasicShapes/Sphere")
    cone = u.load_asset("/Engine/BasicShapes/Cone")

    mat_dir = "/Game/Firebird/Materials/Horizon"
    m_ground = _make_horizon_mat(mat_dir, "M_HOR_CityApron", (0.28, 0.25, 0.21), rough=0.92, metal=0.0)
    m_hill = _make_horizon_mat(mat_dir, "M_HOR_DistantHill", (0.20, 0.21, 0.17), rough=0.94, metal=0.0)
    m_palazzo = stone_mat or _make_horizon_mat(mat_dir, "M_HOR_OldWorldStone", (0.52, 0.45, 0.36), rough=0.80, metal=0.0)
    m_ochre = _make_horizon_mat(mat_dir, "M_HOR_MilanOchre", (0.54, 0.41, 0.29), rough=0.78, metal=0.0)
    m_roof = roof_mat or _make_horizon_mat(mat_dir, "M_HOR_SlateMansard", (0.16, 0.17, 0.19), rough=0.68, metal=0.12)
    m_copper = copper_mat or _make_horizon_mat(mat_dir, "M_HOR_PatinaDome", (0.26, 0.36, 0.31), rough=0.52, metal=0.38)
    # Strictly muted, realistic Mediterranean olive-cypress tones (zero garish green!)
    m_cypress = _make_horizon_mat(mat_dir, "M_HOR_CypressFoliage", (0.12, 0.16, 0.11), rough=0.88, metal=0.0)
    m_trunk = _make_horizon_mat(mat_dir, "M_HOR_CypressTrunk", (0.18, 0.14, 0.10), rough=0.90, metal=0.0)

    cx, cy = float(center_xy[0]), float(center_xy[1])
    tag = u.Name(tag_name)
    nocol_tag = u.Name("FBNoCol")
    count = 0

    def put_part(mesh, x, y, z, sx, sy, sz, mat, yaw=0.0):
        nonlocal count
        a = actors.spawn_actor_from_class(u.StaticMeshActor, u.Vector(x, y, z), u.Rotator(pitch=0.0, yaw=yaw, roll=0.0))
        a.set_folder_path(folder)
        a.set_editor_property("tags", [tag, nocol_tag])
        c = a.static_mesh_component
        c.set_static_mesh(mesh)
        c.set_material(0, mat)
        a.set_actor_scale3d(u.Vector(sx, sy, sz))
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        a.set_actor_enable_collision(False)
        count += 1
        return a

    def hrand(i: int) -> float:
        v = math.sin(i * 12.9898 + city_seed * 78.233) * 43758.5453
        return v - math.floor(v)

    # 1. Extended Ground Apron sitting cleanly below playable/subterranean floor so no void gap or stair slice appears
    put_part(cube, cx, cy, float(apron_z_cm), 420.0, 420.0, 0.30, m_ground, yaw=0.0)

    # 2. Inner Old-World City Blocks & Palazzos Ring (24 perimeter buildings around inner_radius + 800..2600 cm)
    n_bldg = 24
    for i in range(n_bldg):
        ang = (2.0 * math.pi * i) / float(n_bldg) + (hrand(i + 1) - 0.5) * 0.08
        r = inner_radius_cm + 950.0 + hrand(i + 17) * 1600.0
        bx = cx + r * math.cos(ang)
        by = cy + r * math.sin(ang)
        bw = 1100.0 + hrand(i + 31) * 900.0
        bd = 750.0 + hrand(i + 47) * 550.0
        bh = 1350.0 + hrand(i + 61) * 950.0
        yaw = math.degrees(ang) + 90.0
        bmat = m_palazzo if (i % 3 != 1) else m_ochre
        # Main palazzo mass
        put_part(cube, bx, by, bh * 0.5 - 40.0, bw / 100.0, bd / 100.0, bh / 100.0, bmat, yaw=yaw)
        # Classical cornice cap + slate mansard roof
        put_part(cube, bx, by, bh + 25.0, (bw + 90.0) / 100.0, (bd + 90.0) / 100.0, 0.85, m_palazzo, yaw=yaw)
        put_part(cube, bx, by, bh + 185.0, (bw - 120.0) / 100.0, (bd - 120.0) / 100.0, 2.50, m_roof, yaw=yaw)

        # Every 4th block gets a classic Old-World copper dome cupola OR cathedral campanile spire!
        if i % 4 == 0:
            put_part(cyl, bx, by, bh + 440.0, 4.6, 4.6, 3.6, m_palazzo, yaw=yaw)
            put_part(sph, bx, by, bh + 660.0, 4.9, 4.9, 4.4, m_copper, yaw=yaw)
            put_part(cyl, bx, by, bh + 920.0, 0.85, 0.85, 2.2, m_copper, yaw=yaw)
        elif i % 4 == 2:
            put_part(cube, bx, by, bh + 520.0, 3.4, 3.4, 7.6, m_palazzo, yaw=yaw)
            put_part(cone, bx, by, bh + 1140.0, 3.8, 3.8, 6.2, m_copper, yaw=yaw)

    # 3. Mediterranean Cypress & Boulevard Pine Clusters framing the mid-ring (32 graceful trees)
    n_trees = 32
    for i in range(n_trees):
        ang = (2.0 * math.pi * i) / float(n_trees) + (hrand(i + 101) - 0.5) * 0.06
        r = inner_radius_cm + 320.0 + hrand(i + 113) * 820.0
        tx = cx + r * math.cos(ang)
        ty = cy + r * math.sin(ang)
        th = 780.0 + hrand(i + 131) * 520.0
        # Trunk
        put_part(cyl, tx, ty, th * 0.16, 0.42, 0.42, (th * 0.34) / 100.0, m_trunk)
        # Tall tapered Mediterranean cypress silhouette (layered organic cones + crown)
        if i % 3 != 0:
            put_part(cone, tx, ty, th * 0.54, 1.95, 1.95, (th * 0.72) / 100.0, m_cypress)
            put_part(sph, tx, ty, th * 0.34, 1.75, 1.75, (th * 0.38) / 100.0, m_cypress)
        else:
            # Broad Roman Umbrella Pine crown
            put_part(sph, tx, ty, th * 0.74, 4.8, 4.6, 2.2, m_cypress)
            put_part(sph, tx + 95.0, ty - 70.0, th * 0.68, 3.4, 3.2, 1.8, m_cypress)

    # 4. Outer Rolling Alpine / Apennine Horizon Hills Ring (14 broad gentle hill swells at R = 14000..17500 cm)
    n_hills = 14
    for i in range(n_hills):
        ang = (2.0 * math.pi * i) / float(n_hills)
        r = inner_radius_cm + 10800.0 + hrand(i + 211) * 3200.0
        hx = cx + r * math.cos(ang)
        hy = cy + r * math.sin(ang)
        hsx = 68.0 + hrand(i + 223) * 42.0
        hsy = 54.0 + hrand(i + 229) * 36.0
        hsz = 18.0 + hrand(i + 239) * 18.0
        put_part(sph, hx, hy, hsz * 22.0 - 420.0, hsx, hsy, hsz, m_hill, yaw=math.degrees(ang))

    u.log(f"FB_HORIZON spawned {count} Old-World skyline/hill/foliage actors (R={inner_radius_cm:.0f} cm)")
    return count
