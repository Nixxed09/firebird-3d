#!/usr/bin/env python3
"""
FIREBIRD Automated Map Logic & Spatial Geometry Auditor (docs/MAP_LOGIC_BIBLE.md).

Executes the actual Python UE map builders (build_twin_yards.py, build_subway.py) against a
zero-dependency mock `unreal` runtime in <0.2s, capturing every exact 3D solid mesh, rotation,
hour tag, and PlayerStart. Then runs real 3D raycasts and spatial contract checks:

  1. Spawn Safety: 0 direct spawn-to-spawn LOS at eye height (Z + 160 cm).
  2. Window Sightline Discipline: proves opposing 2nd-story windows in Twin Yards cannot
     flat-snipe straight through mid (eye Z=561 blocked by raised Bell-Shrine cupola).
  3. Three-Exit Power Buildings: verifies South house doorways onto South Wagon Alley are open.
  4. Slide-Under Gate Geometry: proves 92 cm sliders pass cleanly under 120 cm beams while
     184 cm standing players are blocked.
  5. Cover-Height Band Purity (G5): checks waist cover against Firebird's 98-115 cm Golden
     Crouch-Cover band (flags unintended 122-155 cm headglitch / jump-cap walls).
  6. Weapon Range-Band Sightline Histogram (G4 / M2) + Day <-> Night Delta Proof.
  7. Ashgate 3D District Overlap Diagnostic (G1) on ashgate-world.json.

Usage:
  python tools/audit_map_logic.py
"""
import importlib.util
import json
import math
import os
import random
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITOR_DIR = os.path.join(ROOT, "tools", "editor")
ASHGATE_JSON = os.path.join(ROOT, "engine", "Content", "Firebird", "Data", "Ashgate", "ashgate-world.json")

EYE_STAND = 160.0   # Capsule 92 + CamZ 68 (FirebirdCharacter.cpp)
HEAD_STAND = 184.0
EYE_CROUCH = 70.0   # Crouched 46 + CamCrouch 24
HEAD_CROUCH = 92.0


# --------------------------------------------------------------------------- lightweight unreal mock
class _Vec:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)


class _Rot:
    def __init__(self, pitch=0.0, yaw=0.0, roll=0.0):
        self.pitch, self.yaw, self.roll = float(pitch), float(yaw), float(roll)


class _Comp:
    def __init__(self, actor):
        self.actor = actor
        self.mesh = None
        self.solid = True
        self.visible = True

    def set_static_mesh(self, m):
        self.mesh = m

    def set_material(self, idx, m):
        pass

    def set_collision_enabled(self, mode):
        self.solid = (mode != "NO_COLLISION")

    def set_cast_shadow(self, v):
        pass

    def set_mobility(self, v):
        pass

    def set_intensity(self, v):
        pass

    def set_light_color(self, v):
        pass

    def set_visibility(self, v):
        self.visible = bool(v)

    def set_editor_property(self, k, v):
        setattr(self, k, v)


class _Actor:
    def __init__(self, cls_name, loc, rot, mesh=None):
        self.cls_name = cls_name
        self.loc = loc
        self.rot = rot
        self.scale = _Vec(1, 1, 1)
        self.folder = ""
        self.tags = []
        self.props = {}
        self.hidden = False
        self.col_enabled = True
        self.static_mesh_component = _Comp(self)
        self.static_mesh_component.mesh = mesh
        self.point_light_component = _Comp(self)
        self.light_component = _Comp(self)
        self.component = _Comp(self)

    def set_folder_path(self, f):
        self.folder = f

    def set_editor_property(self, k, v):
        if k == "tags":
            self.tags = list(v)
        else:
            self.props[k] = v

    def get_editor_property(self, k):
        if k == "tags":
            return list(self.tags)
        if k == "settings":
            return _Comp(self)
        return self.props.get(k)

    def set_actor_scale3d(self, v):
        self.scale = v

    def set_actor_rotation(self, r, teleport=False):
        self.rot = r

    def set_actor_hidden_in_game(self, h):
        self.hidden = bool(h)

    def set_is_temporarily_hidden_in_editor(self, h):
        pass

    def set_actor_enable_collision(self, e):
        self.col_enabled = bool(e)

    def get_component_by_class(self, c):
        return _Comp(self)


class _Box:
    def __init__(self, mn, mx):
        self.min = mn
        self.max = mx


class _Asset(str):
    def __new__(cls, p):
        obj = super().__new__(cls, str(p))
        obj.static_materials = []
        return obj

    def get_bounding_box(self):
        return _Box(_Vec(-50.0, -50.0, 0.0), _Vec(50.0, 50.0, 100.0))

    def set_editor_property(self, k, v):
        pass

    def get_editor_property(self, k):
        return False

    def get_material(self, i):
        return None

    def get_name(self):
        return str(self).split("/")[-1]


def build_scene(script_name, env_var, hour):
    """Execute a UE map builder script in memory for a single hour and return spawned actors."""
    spawned = []

    class _LevelSub:
        def load_level(self, p):
            spawned.clear()
            return True

        def new_level(self, p):
            spawned.clear()
            return True

        def save_current_level(self):
            return True

    class _ActorSub:
        def get_all_level_actors(self):
            return list(spawned)

        def destroy_actor(self, a):
            if a in spawned:
                spawned.remove(a)

        def spawn_actor_from_class(self, cls, loc, rot):
            a = _Actor(cls if isinstance(cls, str) else getattr(cls, "__name__", str(cls)), loc, rot)
            spawned.append(a)
            return a

        def spawn_actor_from_object(self, obj, loc, rot):
            a = _Actor("StaticMeshActor", loc, rot, mesh=str(obj))
            spawned.append(a)
            return a

    class _AssetLib:
        @staticmethod
        def does_asset_exist(p):
            return True

        @staticmethod
        def save_asset(p):
            return True

        @staticmethod
        def save_loaded_asset(a, only_if_is_dirty=False):
            return True

        @staticmethod
        def list_assets(p, recursive=True):
            return []

    class _MatLib:
        @staticmethod
        def delete_all_material_expressions(m):
            pass

        @staticmethod
        def create_material_expression(m, cls, x, y):
            return _Comp(None)

        @staticmethod
        def connect_material_property(*a, **kw):
            return True

        @staticmethod
        def connect_material_expressions(*a, **kw):
            return True

        @staticmethod
        def recompile_material(m):
            pass

        @staticmethod
        def set_material_usage(*a, **kw):
            pass

        @staticmethod
        def get_material_expression_input_names(c):
            return ["TextureObject", "TextureSize"]

    class _MockUnreal(types.ModuleType):
        def __getattr__(self, name):
            if name.startswith("MaterialExpression"):
                return name
            raise AttributeError(name)

    u = _MockUnreal("unreal")
    u.Name = lambda s: str(s)
    u.Vector = _Vec
    u.Vector4 = lambda *a: a
    u.Rotator = _Rot
    u.LinearColor = lambda *a: a
    u.StaticMeshActor = "StaticMeshActor"
    u.PlayerStart = "PlayerStart"
    u.PointLight = _Actor
    u.DirectionalLight = "DirectionalLight"
    u.SkyAtmosphere = "SkyAtmosphere"
    u.SkyAtmosphereComponent = "SkyAtmosphereComponent"
    u.SkyLight = "SkyLight"
    u.ExponentialHeightFog = "ExponentialHeightFog"
    u.PostProcessVolume = "PostProcessVolume"
    u.Material = "Material"
    u.MaterialInstanceConstant = type("MaterialInstanceConstant", (), {})
    u.MaterialInstanceConstantFactoryNew = lambda: None
    u.MaterialFactoryNew = lambda: None
    u.MaterialShadingModel = types.SimpleNamespace(MSM_UNLIT="UNLIT")
    u.MaterialProperty = types.SimpleNamespace(
        MP_EMISSIVE_COLOR="E", MP_BASE_COLOR="B", MP_ROUGHNESS="R", MP_NORMAL="N", MP_SPECULAR="S", MP_METALLIC="M"
    )
    u.MaterialExpressionDesaturation = "DESAT"
    u.MaterialSamplerType = types.SimpleNamespace(
        SAMPLERTYPE_VIRTUAL_NORMAL=0, SAMPLERTYPE_NORMAL=1, SAMPLERTYPE_VIRTUAL_COLOR=2, SAMPLERTYPE_COLOR=3
    )
    u.MaterialUsage = types.SimpleNamespace(MATUSAGE_INSTANCED_STATIC_MESHES=0, MATUSAGE_NANITE=1)
    u.MaterialExpressionConstant3Vector = "C3"
    u.MaterialExpressionConstant = "C1"
    u.MaterialExpressionMultiply = "MUL"
    u.MaterialExpressionTextureObject = "TEX"
    u.MaterialExpressionMaterialFunctionCall = "FN"
    u.ComponentMobility = types.SimpleNamespace(MOVABLE="MOVABLE")
    u.AutoExposureMethod = types.SimpleNamespace(AEM_MANUAL="MANUAL")
    u.CollisionEnabled = types.SimpleNamespace(NO_COLLISION="NO_COLLISION")
    u.EditorAssetLibrary = _AssetLib
    u.MaterialEditingLibrary = _MatLib
    u.LevelEditorSubsystem = "LevelEditorSubsystem"
    u.EditorActorSubsystem = "EditorActorSubsystem"
    u.AssetToolsHelpers = types.SimpleNamespace(get_asset_tools=lambda: types.SimpleNamespace(create_asset=lambda *a: _Comp(None)))
    u.SystemLibrary = types.SimpleNamespace(quit_editor=lambda: None)
    u.FBRealmSkyActor = types.SimpleNamespace(run_golden_self_test=lambda: "mock")
    u.log = lambda msg: None
    u.log_error = lambda msg: sys.stderr.write(str(msg) + "\n")
    u.load_asset = lambda p: _Asset(p)
    u.load_class = lambda outer, path: path.split(".")[-1]
    sub_level = _LevelSub()
    sub_actor = _ActorSub()
    u.get_editor_subsystem = lambda k: sub_level if k == "LevelEditorSubsystem" else sub_actor

    prev_u = sys.modules.get("unreal")
    prev_env = os.environ.get(env_var)
    sys.modules["unreal"] = u
    os.environ[env_var] = hour
    try:
        path = os.path.join(EDITOR_DIR, script_name)
        spec = importlib.util.spec_from_file_location("fb_audit_" + script_name[:-3], path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        if prev_u is None:
            sys.modules.pop("unreal", None)
        else:
            sys.modules["unreal"] = prev_u
        if prev_env is None:
            os.environ.pop(env_var, None)
        else:
            os.environ[env_var] = prev_env
    return list(spawned)


# --------------------------------------------------------------------------- 3D geometry & raycasting
class SolidBox:
    """Oriented 3D box (yaw-rotated around Z) representing solid map geometry."""
    def __init__(self, cx, cy, cz, hx, hy, hz, yaw_deg, folder, mesh):
        self.cx, self.cy, self.cz = cx, cy, cz
        self.hx, self.hy, self.hz = hx, hy, hz
        self.yaw = math.radians(yaw_deg)
        self.c = math.cos(-self.yaw)
        self.s = math.sin(-self.yaw)
        self.folder = folder
        self.mesh = mesh

    def ray_hit(self, ox, oy, oz, dx, dy, dz, max_t):
        # Transform ray into box local frame (Z-yaw)
        rx, ry, rz = ox - self.cx, oy - self.cy, oz - self.cz
        lox = rx * self.c - ry * self.s
        loy = rx * self.s + ry * self.c
        ldx = dx * self.c - dy * self.s
        ldy = dx * self.s + dy * self.c

        tmin, tmax = 0.0, max_t
        for o, d, h in ((lox, ldx, self.hx), (loy, ldy, self.hy), (rz, dz, self.hz)):
            if abs(d) < 1e-8:
                if o < -h or o > h:
                    return None
            else:
                t1 = (-h - o) / d
                t2 = (h - o) / d
                if t1 > t2:
                    t1, t2 = t2, t1
                tmin = max(tmin, t1)
                tmax = min(tmax, t2)
                if tmin > tmax:
                    return None
        return tmin if 1e-3 < tmin <= max_t else None

    def contains_point(self, x, y, z, pad=0.0):
        rx, ry, rz = x - self.cx, y - self.cy, z - self.cz
        lx = rx * self.c - ry * self.s
        ly = rx * self.s + ry * self.c
        return (abs(lx) <= self.hx + pad) and (abs(ly) <= self.hy + pad) and (abs(rz) <= self.hz + pad)


def extract_solids(actors):
    solids = []
    starts = []
    gates = []
    for a in actors:
        if a.cls_name == "PlayerStart":
            starts.append((a.loc.x, a.loc.y, a.loc.z, a.rot.yaw))
            continue
        if a.cls_name == "FBGate":
            gates.append(a)
            if a.props.get("shut", False):
                w = float(a.props.get("gate_width", 240.0))
                h = float(a.props.get("gate_height", 240.0))
                solids.append(SolidBox(a.loc.x, a.loc.y, a.loc.z + h * 0.5, 22.0, w * 0.5, h * 0.5, a.rot.yaw, "FBGate", "Gate"))
            continue
        if a.hidden or not a.col_enabled:
            continue
        if "FBNoCol" in a.tags or not a.static_mesh_component.solid:
            continue
        m = str(a.static_mesh_component.mesh or "")
        if "Cube" in m or "Cylinder" in m:
            hx = max(1.0, abs(a.scale.x) * 50.0)
            hy = max(1.0, abs(a.scale.y) * 50.0)
            hz = max(1.0, abs(a.scale.z) * 50.0)
            solids.append(SolidBox(a.loc.x, a.loc.y, a.loc.z, hx, hy, hz, a.rot.yaw, a.folder, m))
        elif "Crate" in m or "Barrel" in m:
            hx = abs(a.scale.x) * 46.0
            hy = abs(a.scale.y) * 46.0
            hz = abs(a.scale.z) * 48.0
            solids.append(SolidBox(a.loc.x, a.loc.y, a.loc.z + hz, hx, hy, hz, a.rot.yaw, a.folder, m))
        elif "SM_FB_MarblePlinth" in m:
            # Blender-sculpted 3-tier marble cover plinth (180 x 86 x 116 cm, pivot at bottom center)
            hx = max(1.0, abs(a.scale.x) * 90.0)
            hy = max(1.0, abs(a.scale.y) * 43.0)
            hz = max(1.0, abs(a.scale.z) * 58.0)
            solids.append(SolidBox(a.loc.x, a.loc.y, a.loc.z + hz, hx, hy, hz, a.rot.yaw, a.folder, m))
        elif "SM_FB_FlutedMarbleCol" in m:
            # Blender-sculpted 16-flute concave marble column (84 x 84 x 380 cm, pivot at bottom center)
            hx = max(1.0, abs(a.scale.x) * 42.0)
            hy = max(1.0, abs(a.scale.y) * 42.0)
            hz = max(1.0, abs(a.scale.z) * 190.0)
            solids.append(SolidBox(a.loc.x, a.loc.y, a.loc.z + hz, hx, hy, hz, a.rot.yaw, a.folder, m))
    return solids, starts, gates


def raycast(solids, p0, p1):
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    if dist < 1e-3:
        return None
    ux, uy, uz = dx / dist, dy / dist, dz / dist
    best = None
    for b in solids:
        t = b.ray_hit(p0[0], p0[1], p0[2], ux, uy, uz, dist)
        if t is not None and (best is None or t < best):
            best = t
    return best


def sample_sightline_histogram(solids, sample_points, seed=42):
    rng = random.Random(seed)
    buckets = {"cqb": 0, "mid_close": 0, "mid_long": 0, "sniper": 0}
    total = 0
    for px, py, pz in sample_points:
        for k in range(24):
            ang = (2.0 * math.pi * k / 24.0) + rng.uniform(-0.04, 0.04)
            ux, uy = math.cos(ang), math.sin(ang)
            best = 8000.0
            for b in solids:
                t = b.ray_hit(px, py, pz + EYE_STAND, ux, uy, 0.0, 8000.0)
                if t is not None and t < best:
                    best = t
            total += 1
            if best < 950.0:
                buckets["cqb"] += 1
            elif best < 2400.0:
                buckets["mid_close"] += 1
            elif best < 4500.0:
                buckets["mid_long"] += 1
            else:
                buckets["sniper"] += 1
    return {k: round(100.0 * v / max(1, total), 1) for k, v in buckets.items()}


def audit_cover_heights(solids, floor_z_values, ignore_folders=("Stairs", "Cellar", "SurfaceExits", "TrainDay", "TrainNight", "FBGate", "Perimeter")):
    """Flag floor-standing waist-cover boxes in the accidental 122-155 cm headglitch / awkward-vault band."""
    bad = []
    for b in solids:
        if b.folder in ignore_folders:
            continue
        z0 = b.cz - b.hz
        z1 = b.cz + b.hz
        for fz in floor_z_values:
            if abs(z0 - fz) <= 8.0:
                h = z1 - fz
                if 122.0 <= h <= 155.0:
                    bad.append((b.folder, round(b.cx), round(b.cy), round(h, 1)))
    return bad


def main():
    checks = 0
    fails = []
    notes = []

    def check(ok, msg):
        nonlocal checks
        checks += 1
        if not ok:
            fails.append("FAIL " + msg)

    # ---------------- 1. TWIN YARDS (Day & Night) ----------------
    ty_hist = {}
    for hour in ("day", "night"):
        actors = build_scene("build_twin_yards.py", "FB_TWIN", hour)
        solids, starts, gates = extract_solids(actors)
        check(len(starts) == 4, f"twin_yards@{hour}: exactly 4 PlayerStarts (got {len(starts)})")

        # 1a. Zero direct spawn-to-spawn LOS between opposing yards (X > 0 vs X < 0)
        los_leaks = 0
        for i in range(len(starts)):
            for j in range(i + 1, len(starts)):
                if starts[i][0] * starts[j][0] < 0:
                    p0 = (starts[i][0], starts[i][1], starts[i][2] - 110.0 + EYE_STAND)
                    p1 = (starts[j][0], starts[j][1], starts[j][2] - 110.0 + EYE_STAND)
                    if raycast(solids, p0, p1) is None:
                        los_leaks += 1
        check(los_leaks == 0, f"twin_yards@{hour}: zero spawn-to-spawn LOS (leaks={los_leaks})")

        # 1b. Opposing 2nd-story windows CANNOT straight-line headshot across center (eye Z=561)
        win_hit = raycast(solids, (830.0, 0.0, 401.0 + EYE_STAND), (-830.0, 0.0, 401.0 + EYE_STAND))
        check(win_hit is not None, f"twin_yards@{hour}: central Bell-Shrine blocks flat window-to-window snipe (hit={win_hit})")

        # 1c. Three-Exit Power Building check: South house doorways open onto South Wagon Alley
        sun_door_blocked = any(b.contains_point(1090.0, -398.0, 120.0) for b in solids)
        moon_door_blocked = any(b.contains_point(-990.0, -398.0, 120.0) for b in solids)
        check((not sun_door_blocked) and (not moon_door_blocked),
              f"twin_yards@{hour}: asymmetric South house doorways clear (sun_blk={sun_door_blocked}, moon_blk={moon_door_blocked})")

        # 1d. Slide-Under Gate geometry check (-800, -555 and +460, +650): 92 cm slider clears, 160 cm standing blocked!
        for label, sx, sy in (("west_south", -800.0, -555.0), ("east_north", 460.0, 650.0)):
            low_hit = raycast(solids, (sx - 80.0, sy, HEAD_CROUCH - 4.0), (sx + 80.0, sy, HEAD_CROUCH - 4.0))
            hi_hit = raycast(solids, (sx - 80.0, sy, 145.0), (sx + 80.0, sy, 145.0))
            check(low_hit is None and hi_hit is not None,
                  f"twin_yards@{hour}: slide-under cut {label} passes 92cm slider & blocks standing (low={low_hit}, hi={hi_hit})")

        # 1e. Cover-height band purity (G5)
        bad_cov = audit_cover_heights(solids, (0.0, 401.0))
        check(len(bad_cov) == 0, f"twin_yards@{hour}: zero accidental 122-155cm headglitch cover (bad={bad_cov[:5]})")

        # 1f. Weapon range-band sightline histogram (M2)
        samples = [
            (-520, -560, 0), (520, 560, 0), (-520, 560, 0), (520, -560, 0),
            (0, -920, 0), (-920, -920, 0), (920, -920, 0),
            (0, 920, 0), (-680, 920, 0), (680, 920, 0),
        ]
        ty_hist[hour] = sample_sightline_histogram(solids, samples)
        check(ty_hist[hour]["sniper"] <= 20.0, f"twin_yards@{hour}: sniper sightline share <= 20% ({ty_hist[hour]})")
        notes.append(f"  twin_yards@{hour:5s} sightlines: CQB={ty_hist[hour]['cqb']}% MidClose={ty_hist[hour]['mid_close']}% MidLong={ty_hist[hour]['mid_long']}% Sniper={ty_hist[hour]['sniper']}%")

    check(ty_hist["day"] != ty_hist["night"], f"twin_yards: Day vs Night measurably shifts sightlines ({ty_hist})")

    # ---------------- 2. CENTRAL STATION SUBWAY (Day & Night) ----------------
    sw_hist = {}
    for hour in ("day", "night"):
        actors = build_scene("build_subway.py", "FB_SUBWAY", hour)
        solids, starts, gates = extract_solids(actors)
        check(len(starts) == 4, f"central_station@{hour}: exactly 4 PlayerStarts (got {len(starts)})")

        # 2a. Multi-stratum spawns (both Mezzanine -780 and Platform -1140 represented)
        mezz_spawns = sum(1 for s in starts if s[2] > -900)
        plat_spawns = sum(1 for s in starts if s[2] < -950)
        check(mezz_spawns == 2 and plat_spawns == 2,
              f"central_station@{hour}: multi-stratum spawns 2 mezz + 2 plat (got {mezz_spawns}/{plat_spawns})")

        # 2b. Zero spawn-to-spawn LOS between opposing East/West starts
        los_leaks = 0
        for i in range(len(starts)):
            for j in range(i + 1, len(starts)):
                if starts[i][0] * starts[j][0] < 0:
                    p0 = (starts[i][0], starts[i][1], starts[i][2] - 110.0 + EYE_STAND)
                    p1 = (starts[j][0], starts[j][1], starts[j][2] - 110.0 + EYE_STAND)
                    if raycast(solids, p0, p1) is None:
                        los_leaks += 1
        check(los_leaks == 0, f"central_station@{hour}: zero spawn-to-spawn LOS (leaks={los_leaks})")

        # 2c. Overpass Angle-Isolator Piers present while center (0, 0, -662) stays clear
        center_blocked = any(b.contains_point(0.0, 0.0, -662.0, pad=38.0) for b in solids)
        pier_hit = raycast(solids, (-400.0, 465.0, -780.0 + EYE_STAND), (400.0, 465.0, -780.0 + EYE_STAND))
        check((not center_blocked) and (pier_hit is not None),
              f"central_station@{hour}: overpass piers isolate angles while (0,0) stays clear (ctr_blk={center_blocked}, pier={pier_hit})")

        # 2d. Cover-height band purity (G5)
        bad_cov = audit_cover_heights(solids, (-1240.0, -1140.0, -780.0))
        check(len(bad_cov) == 0, f"central_station@{hour}: zero accidental 122-155cm headglitch cover (bad={bad_cov[:5]})")

        # 2e. Weapon range-band sightline histogram (M2)
        samples = [
            (-1280, 540, -1140), (1280, 540, -1140), (-1280, -540, -1140), (1280, -540, -1140),
            (0, 1180, -780), (0, -1180, -780), (0, 0, -780),
            (-680, 0, -1240), (680, 0, -1240), (0, -1180, -1240),
        ]
        sw_hist[hour] = sample_sightline_histogram(solids, samples)
        check(sw_hist[hour]["sniper"] <= 20.0, f"central_station@{hour}: sniper sightline share <= 20% ({sw_hist[hour]})")
        notes.append(f"  subway@{hour:5s}     sightlines: CQB={sw_hist[hour]['cqb']}% MidClose={sw_hist[hour]['mid_close']}% MidLong={sw_hist[hour]['mid_long']}% Sniper={sw_hist[hour]['sniper']}%")

    check(sw_hist["day"] != sw_hist["night"], f"central_station: Day vs Night measurably shifts sightlines ({sw_hist})")

    # ---------------- 2b. CANTON LANTERN QUARTER (Weavers' Row, Day & Night) ----------------
    cn_hist = {}
    for hour in ("day", "night"):
        actors = build_scene("build_canton.py", "FB_CANTON", hour)
        solids, starts, gates = extract_solids(actors)
        check(len(starts) == 4, f"canton_row@{hour}: exactly 4 PlayerStarts (got {len(starts)})")

        # Zero spawn-to-spawn LOS between opposing East/West courtyards
        los_leaks = 0
        for i in range(len(starts)):
            for j in range(i + 1, len(starts)):
                if starts[i][0] * starts[j][0] < 0:
                    p0 = (starts[i][0], starts[i][1], starts[i][2] - 110.0 + EYE_STAND)
                    p1 = (starts[j][0], starts[j][1], starts[j][2] - 110.0 + EYE_STAND)
                    if raycast(solids, p0, p1) is None:
                        los_leaks += 1
        check(los_leaks == 0, f"canton_row@{hour}: zero spawn-to-spawn LOS (leaks={los_leaks})")

        # Central Jade Pavilion blocks straight 2nd-story snipes between opposing guildhouses (eye Z=561)
        pav_hit = raycast(solids, (-460.0, 260.0, 401.0 + EYE_STAND), (460.0, -260.0, 401.0 + EYE_STAND))
        check(pav_hit is not None, f"canton_row@{hour}: central Jade Pavilion blocks flat balcony-to-balcony snipe (hit={pav_hit})")

        # Both 120 cm Silk-Dyer slide-under cuts pass 92 cm sliders & block standing
        for label, sx, sy in (("west_south", -460.0, -575.0), ("east_north", 460.0, 575.0)):
            low_hit = raycast(solids, (sx - 80.0, sy, HEAD_CROUCH - 4.0), (sx + 80.0, sy, HEAD_CROUCH - 4.0))
            hi_hit = raycast(solids, (sx - 80.0, sy, 145.0), (sx + 80.0, sy, 145.0))
            check(low_hit is None and hi_hit is not None,
                  f"canton_row@{hour}: slide-under silk rack {label} passes 92cm slider & blocks standing (low={low_hit}, hi={hi_hit})")

        # Cover-height band purity (G5)
        bad_cov = audit_cover_heights(solids, (0.0, 401.0))
        check(len(bad_cov) == 0, f"canton_row@{hour}: zero accidental 122-155cm headglitch cover (bad={bad_cov[:5]})")

        # Weapon range-band sightline histogram (M2)
        samples = [
            (-1180, -120, 0), (1180, 120, 0), (-540, -180, 0), (540, 180, 0),
            (0, 960, 0), (0, -960, 0), (-860, 490, 0), (860, -490, 0),
            (-1180, 960, 0), (1180, -960, 0),
        ]
        cn_hist[hour] = sample_sightline_histogram(solids, samples)
        check(cn_hist[hour]["sniper"] <= 20.0, f"canton_row@{hour}: sniper sightline share <= 20% ({cn_hist[hour]})")
        notes.append(f"  canton@{hour:5s}     sightlines: CQB={cn_hist[hour]['cqb']}% MidClose={cn_hist[hour]['mid_close']}% MidLong={cn_hist[hour]['mid_long']}% Sniper={cn_hist[hour]['sniper']}%")

    check(cn_hist["day"] != cn_hist["night"], f"canton_row: Day vs Night measurably shifts sightlines ({cn_hist})")

    # ---------------- 2c. HARBOR WHARF & DIRIGIBLE MOORING DOCKS (Day & Night) ----------------
    hb_hist = {}
    for hour in ("day", "night"):
        actors = build_scene("build_harbor.py", "FB_HARBOR", hour)
        solids, starts, gates = extract_solids(actors)
        check(len(starts) == 4, f"harbor_quay@{hour}: exactly 4 PlayerStarts (got {len(starts)})")

        # Zero spawn-to-spawn LOS between opposing East/West wharf yards
        los_leaks = 0
        for i in range(len(starts)):
            for j in range(i + 1, len(starts)):
                if starts[i][0] * starts[j][0] < 0:
                    p0 = (starts[i][0], starts[i][1], starts[i][2] - 110.0 + EYE_STAND)
                    p1 = (starts[j][0], starts[j][1], starts[j][2] - 110.0 + EYE_STAND)
                    if raycast(solids, p0, p1) is None:
                        los_leaks += 1
        check(los_leaks == 0, f"harbor_quay@{hour}: zero spawn-to-spawn LOS (leaks={los_leaks})")

        # Central Mooring Spire blocks flat cross-pier sightline through center (eye Z=160 & deck Z=520)
        spire_hit = raycast(solids, (-600.0, -240.0, 360.0 + EYE_STAND), (600.0, -240.0, 360.0 + EYE_STAND))
        check(spire_hit is not None, f"harbor_quay@{hour}: central Mooring Mast blocks flat deck-to-deck snipe (hit={spire_hit})")

        # Both 120 cm Suspended Cargo-Frame slide-under cuts pass 92 cm sliders & block standing
        for label, sx, sy in (("west_quay", -620.0, 310.0), ("east_quay", 620.0, 310.0)):
            low_hit = raycast(solids, (sx - 80.0, sy, HEAD_CROUCH - 4.0), (sx + 80.0, sy, HEAD_CROUCH - 4.0))
            hi_hit = raycast(solids, (sx - 80.0, sy, 145.0), (sx + 80.0, sy, 145.0))
            check(low_hit is None and hi_hit is not None,
                  f"harbor_quay@{hour}: slide-under cargo frame {label} passes 92cm slider & blocks standing (low={low_hit}, hi={hi_hit})")

        # Cover-height band purity (G5)
        bad_cov = audit_cover_heights(solids, (0.0, 360.0))
        check(len(bad_cov) == 0, f"harbor_quay@{hour}: zero accidental 122-155cm headglitch cover (bad={bad_cov[:5]})")

        # Weapon range-band sightline histogram (M2)
        samples = [
            (-1380, -620, 0), (1380, -620, 0), (0, -1160, 0), (-320, 200, 0), (320, 200, 0),
            (-980, 720, 0), (980, 720, 0), (-240, 1120, 0), (-175, -240, 360), (175, -240, 360),
        ]
        hb_hist[hour] = sample_sightline_histogram(solids, samples)
        check(hb_hist[hour]["sniper"] <= 20.0, f"harbor_quay@{hour}: sniper sightline share <= 20% ({hb_hist[hour]})")
        notes.append(f"  harbor@{hour:5s}     sightlines: CQB={hb_hist[hour]['cqb']}% MidClose={hb_hist[hour]['mid_close']}% MidLong={hb_hist[hour]['mid_long']}% Sniper={hb_hist[hour]['sniper']}%")

    check(hb_hist["day"] != hb_hist["night"], f"harbor_quay: Day vs Night measurably shifts sightlines ({hb_hist})")

    # ---------------- 3. ASHGATE 3D BOUNDS OVERLAP DIAGNOSTIC (G1) ----------------
    if os.path.exists(ASHGATE_JSON):
        with open(ASHGATE_JSON, "r", encoding="utf-8") as f:
            world = json.load(f)
        ds = world["districts"]
        overlaps = []
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                a, b = ds[i], ds[j]
                amin, amax = a["bounds"]["min"], a["bounds"]["max"]
                bmin, bmax = b["bounds"]["min"], b["bounds"]["max"]
                if all(amin[k] < bmax[k] and bmin[k] < amax[k] for k in range(3)):
                    overlaps.append(f"{a['id']} <-> {b['id']}")
        notes.append(f"  ashgate-world.json G1 3D overlaps (Step 4/5 migration tracker): {overlaps if overlaps else 'NONE'}")

    print("FIREBIRD MAP LOGIC & SPATIAL AUDIT (MAP_LOGIC_BIBLE.md)")
    for n in notes:
        print(n)
    for line in fails:
        print(line)
    print(f"MAP_LOGIC_AUDIT {'PASS' if not fails else 'FAIL'} {checks} checks, {len(fails)} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
