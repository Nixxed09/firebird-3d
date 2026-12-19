# Reusable Fire Lifecycle (FBState:) & Map-Logic Spatial Primitives for Ashgate.
#
# Built so any district script or future model (build_canton.py, build_twin_yards.py,
# build_harbor.py, build_town.py, future build_bowery.py) can drop in:
#   1. Canonical 5-phase Fire & Rebuilding props tagged FBState:<node_id>:<phases>
#      (matching C++ AFBAshgateWorld::SetFireState / fb.firestate), AND
#   2. Metric-locked Map-Logic combat primitives (golden 98-112 cm crouch cover,
#      120 cm slide-under cuts, 45-deg Brass Ricochet bank piers) from docs/MAP_LOGIC_BIBLE.md.
#
# Zero flat colors. Zero neon. All materials come from biome_kit.load_fire_materials()
# or caller-supplied scanned PBR materials.
import math
import biome_kit

# --------------------------------------------------------------------------- Locked Map-Logic Metrics (cm)
EYE_STANDING_Z = 160
EYE_CROUCH_Z = 70
CAPSULE_H_STANDING = 184
CAPSULE_H_CROUCH = 92
COVER_CROUCH_Z = 106          # Golden band: 98-112 cm (crouch-safe, vaultable, zero headglitch)
COVER_BAND_MIN = 96
COVER_BAND_MAX = 114
HEADGLITCH_FORBIDDEN = (122, 155)
SLIDE_CLEARANCE_Z = 120       # Blocks 184 cm stand; allows 92 cm slide (1300 cm/s)
DOOR_MIN_W = 180
DOOR_MIN_H = 250
VALID_FIRE_PHASES = ("intact", "burning", "charred", "rebuilt_plain", "restored_guild")


def _rot_xy(dx, dy, yaw_deg):
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    return dx * c - dy * s, dx * s + dy * c


def _fire_tag(node_id, phases):
    if isinstance(phases, (list, tuple, set)):
        p_list = [str(p).strip().lower() for p in phases]
    else:
        p_list = [p.strip().lower() for p in str(phases).split(",") if p.strip()]
    for p in p_list:
        if p not in VALID_FIRE_PHASES:
            raise ValueError("Invalid FBState phase '%s' (must be one of %s)" % (p, VALID_FIRE_PHASES))
    return "FBState:%s:%s" % (str(node_id).strip().lower(), ",".join(p_list))


def tag_fire_state(actors, node_id, phases):
    """Attach canonical FBState:<node_id>:<phase1,phase2> tag to one or more spawned actors."""
    tag = _fire_tag(node_id, phases)
    if not isinstance(actors, (list, tuple)):
        actors = [actors]
    for a in actors:
        if a is None:
            continue
        tags = list(a.tags)
        if tag not in tags:
            tags.append(tag)
            a.tags = tags
    return tag


def _spawn_local(box_fn, ox, oy, oz, yaw_deg, lx, ly, lz, sx, sy, sz, mat, local_yaw=0.0, col=True, tags=()):
    rx, ry = _rot_xy(lx, ly, yaw_deg)
    a = box_fn(ox + rx, oy + ry, oz + lz, sx, sy, sz, mat, yaw=yaw_deg + local_yaw, col=col)
    if a is not None and tags:
        cur = list(a.tags)
        for t in tags:
            if t not in cur:
                cur.append(t)
        a.tags = cur
    return a


# --------------------------------------------------------------------------- Family A: Fire & Rebuilding Primitives
def spawn_fire_curtain(box_fn, light_fn, node_id, x, y, z, width=220, height=220, yaw=0.0, fire_mats=None):
    """Phase 1 (burning): Flame curtain + charred cross-timbers sealing a doorway until extinguished.
    Always keep >= 2 alternate routes open per docs/MASTER_NODE_ROADMAP.md."""
    fm = fire_mats or biome_kit.load_fire_materials()
    tag = _fire_tag(node_id, "burning")
    out = []
    # Solid burning debris/ember barrier blocking ground passage
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 0, height * 0.45, width, 46, height * 0.90, fm["burning_ember"], col=True, tags=(tag,)))
    # Charred fallen door lintels framing the blaze
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, -28, 42, width * 0.92, 26, 84, fm["charred_wood"], local_yaw=6.0, col=True, tags=(tag,)))
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 28, 36, width * 0.85, 24, 72, fm["charred_wood"], local_yaw=-8.0, col=True, tags=(tag,)))
    if light_fn is not None:
        lx, ly = _rot_xy(0, -60, yaw)
        lt = light_fn(x + lx, y + ly, z + 150, intensity=12000.0, radius=950.0, color=(1.0, 0.42, 0.14))
        if lt is not None:
            tag_fire_state(lt, node_id, "burning")
            out.append(lt)
    return out


def spawn_scorch_v_clue(box_fn, node_id, x, y, z, yaw=0.0, phases="charred", fire_mats=None):
    """Phase 2 (charred) forensic wall story: upward soot V-plume pointing directly to an arson oil-flask origin."""
    fm = fire_mats or biome_kit.load_fire_materials()
    tag = _fire_tag(node_id, phases)
    out = []
    # Layered non-blocking soot V-plume decals on the masonry face (local +Y faces outward)
    for i, (w, h, lz) in enumerate(((44, 65, 55), (86, 85, 115), (138, 105, 185), (195, 110, 260))):
        out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 10 + i * 0.5, lz, w, 6, h, fm["charred_stone"], col=False, tags=(tag, "FBNoCol")))
    # Charred arson oil-crate & iron flask base right at the V vertex
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 34, 22, 46, 42, 44, fm["charred_wood"], local_yaw=14.0, col=True, tags=(tag,)))
    out.append(_spawn_local(box_fn, x, y, z, yaw, 28, 42, 16, 18, 18, 32, fm["iron"], col=False, tags=(tag, "FBNoCol")))
    return out


def spawn_pried_bell_niche(box_fn, node_id, x, y, z, yaw=0.0, phases="charred,rebuilt_plain", fire_mats=None):
    """Forensic wall story: empty carved stone alcove with crowbar scars + white Rebuilder surveyor chalk plate."""
    fm = fire_mats or biome_kit.load_fire_materials()
    tag = _fire_tag(node_id, phases)
    out = []
    # Recessed charred stone surround & empty plinth where the old resonance bell / copper coil stood
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 8, 175, 112, 22, 138, fm["charred_stone"], col=False, tags=(tag, "FBNoCol")))
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 16, 110, 118, 28, 18, fm["scorch_plaster"], col=False, tags=(tag, "FBNoCol")))
    # Iron pry-bar scar / snapped mounting bracket
    out.append(_spawn_local(box_fn, x, y, z, yaw, -24, 18, 162, 12, 16, 42, fm["iron"], local_yaw=12.0, col=False, tags=(tag, "FBNoCol")))
    # Rebuilder crisp white surveyor chalk plate ("LOT CLEARED") beside the niche
    out.append(_spawn_local(box_fn, x, y, z, yaw, 88, 12, 136, 56, 6, 36, fm["chalk_mark"], col=False, tags=(tag, "FBNoCol")))
    return out


def spawn_collapsed_timber_ramp(box_fn, node_id, x0, y0, z0, x1, y1, z1, width=180, phases="charred", fire_mats=None):
    """Phase 2 (charred): Fallen charred roof beams + stepped treads forming a brand-new walkable 2nd-story route."""
    fm = fire_mats or biome_kit.load_fire_materials()
    tag = _fire_tag(node_id, phases)
    dx, dy, dz = float(x1 - x0), float(y1 - y0), float(z1 - z0)
    horiz = max(1.0, math.hypot(dx, dy))
    yaw = math.degrees(math.atan2(dy, dx))
    steps = max(4, int(math.ceil(abs(dz) / 28.0)))
    step_run = horiz / steps
    out = []
    # Grounded stepped timber carriage so player walks straight up smoothly with zero snagging
    for i in range(steps):
        t = (i + 0.5) / steps
        sx = x0 + dx * t
        sy = y0 + dy * t
        top_z = z0 + dz * ((i + 1.0) / steps)
        h = max(24.0, top_z - z0)
        a = box_fn(sx, sy, z0 + h * 0.5, step_run + 14.0, width, h, fm["charred_wood"], yaw=yaw, col=True)
        if a is not None:
            tag_fire_state(a, node_id, phases)
            out.append(a)
    # Two charred roof-beam side rails framing the fallen timber silhouette
    for side in (-width * 0.46, width * 0.46):
        out.append(_spawn_local(box_fn, x0, y0, z0, yaw, horiz * 0.5, side, dz * 0.5 + 22.0, horiz, 22, 26, fm["charred_stone"], col=False, tags=(tag, "FBNoCol")))
    return out


def spawn_rebuilt_plain_scaffold(box_fn, node_id, x, y, z, length=420, height=380, yaw=0.0, fire_mats=None):
    """Phase 3A (rebuilt_plain): Stark utilitarian Rebuilder concrete over-wall + climbable Rust-style timber
    scaffolding & catwalk + peeking buried old-world stone lintel signaling new Stratum -1 access below."""
    fm = fire_mats or biome_kit.load_fire_materials()
    tag = _fire_tag(node_id, "rebuilt_plain")
    out = []
    # Stark plain utilitarian over-wall hiding the charred carved facade
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 0, height * 0.5, length, 52, height, fm["rebuilt_concrete"], col=True, tags=(tag,)))
    # Half-buried charred old-world arch lintel peeking right at street grade (True-Earth Stratum -1 clue!)
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 30, 32, 160, 26, 64, fm["charred_stone"], col=True, tags=(tag,)))
    # Rebuilder chalk grade stencil
    out.append(_spawn_local(box_fn, x, y, z, yaw, -length * 0.30, 30, 145, 64, 6, 38, fm["chalk_mark"], col=False, tags=(tag, "FBNoCol")))
    # Climbable exterior timber scaffolding deck (Z + 220) + 4 scaffold uprights + plank approach steps
    deck_z = 216.0
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 102, deck_z, length * 0.96, 130, 18, fm["scaffold_wood"], col=True, tags=(tag,)))
    for px in (-length * 0.44, -length * 0.14, length * 0.14, length * 0.44):
        out.append(_spawn_local(box_fn, x, y, z, yaw, px, 160, height * 0.48, 16, 16, height * 0.96, fm["scaffold_wood"], col=True, tags=(tag,)))
    # Golden 106 cm crouch parapet along scaffold outer edge
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 162, deck_z + 58, length * 0.88, 16, 102, fm["scaffold_wood"], col=True, tags=(tag,)))
    # Walkable stepped builder ramp from ground up to scaffold deck on local +X end
    for i in range(8):
        t = (i + 1) / 8.0
        sh = deck_z * t
        out.append(_spawn_local(box_fn, x, y, z, yaw, length * 0.5 + 24 + i * 32, 102, sh * 0.5, 36, 116, sh, fm["scaffold_wood"], col=True, tags=(tag,)))
    return out


def spawn_restored_guild_kit(box_fn, light_fn, node_id, x, y, z, width=280, height=340, yaw=0.0, fire_mats=None):
    """Phase 3B (restored_guild): Patched old-world stone quoins + gleaming brass tie-braces + relit guild
    lantern + golden 106 cm brass-banded fire-hydrant crouch cover."""
    fm = fire_mats or biome_kit.load_fire_materials()
    tag = _fire_tag(node_id, "restored_guild")
    out = []
    # Patched carved stone jambs & gleaming horizontal brass tie-braces framing the saved doorway
    for side in (-width * 0.48, width * 0.48):
        out.append(_spawn_local(box_fn, x, y, z, yaw, side, 16, height * 0.5, 42, 34, height, fm["restored_stone"], col=True, tags=(tag,)))
    for bz in (110, 235, height - 24):
        out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 24, bz, width + 36, 14, 18, fm["brass_brace"], col=False, tags=(tag, "FBNoCol")))
    # Golden 106 cm Fire Brigade hydrant & sand-barrel crouch cover outside the saved storefront
    out.append(_spawn_local(box_fn, x, y, z, yaw, width * 0.36, 128, 53, 136, 62, COVER_CROUCH_Z, fm["restored_stone"], col=True, tags=(tag,)))
    out.append(_spawn_local(box_fn, x, y, z, yaw, width * 0.36, 128, COVER_CROUCH_Z - 6, 142, 68, 12, fm["brass_brace"], col=False, tags=(tag, "FBNoCol")))
    if light_fn is not None:
        lx, ly = _rot_xy(0, 72, yaw)
        lt = light_fn(x + lx, y + ly, z + height - 30, intensity=9500.0, radius=900.0, color=(1.0, 0.80, 0.42))
        if lt is not None:
            tag_fire_state(lt, node_id, "restored_guild")
            out.append(lt)
    return out


# --------------------------------------------------------------------------- Family B: Map-Logic Spatial Primitives
def spawn_crouch_cover(box_fn, x, y, z, length=164, depth=66, height=COVER_CROUCH_Z, yaw=0.0,
                       body_mat=None, trim_mat=None, tags=()):
    """Spawn metric-locked crouch-safe, vaultable cover (96-114 cm; forbids 122-155 cm headglitch band)."""
    if HEADGLITCH_FORBIDDEN[0] <= height <= HEADGLITCH_FORBIDDEN[1]:
        raise ValueError("Cover height %s cm enters forbidden headglitch band %s!" % (height, HEADGLITCH_FORBIDDEN))
    out = []
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 0, height * 0.5, length, depth, height, body_mat, col=True, tags=tags))
    if trim_mat is not None:
        out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 0, height - 6, length + 8, depth + 8, 12, trim_mat, col=False, tags=tuple(tags) + ("FBNoCol",)))
    return out


def spawn_slide_under_cut(box_fn, x, y, z, span_w=240, clearance=SLIDE_CLEARANCE_Z, beam_h=86, yaw=0.0,
                          post_mat=None, beam_mat=None, trim_mat=None, tags=()):
    """Spawn a signature Firebird 120 cm slide-under cut (blocks standing 184 cm; lets 92 cm 13 m/s slide fly through)."""
    if not (104 <= clearance <= 145):
        raise ValueError("Slide-under clearance %s cm outside playable slide band (104-145 cm)" % clearance)
    out = []
    total_h = clearance + beam_h
    for side in (-span_w * 0.5 - 16, span_w * 0.5 + 16):
        out.append(_spawn_local(box_fn, x, y, z, yaw, side, 0, total_h * 0.5, 32, 42, total_h, post_mat, col=True, tags=tags))
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 0, clearance + beam_h * 0.5, span_w + 64, 48, beam_h, beam_mat, col=True, tags=tags))
    if trim_mat is not None:
        out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 0, clearance + 6, span_w + 20, 54, 12, trim_mat, col=False, tags=tuple(tags) + ("FBNoCol",)))
    return out


def spawn_ricochet_pier(box_fn, x, y, z, width=124, height=270, yaw=45.0,
                        stone_mat=None, brass_mat=None, tags=()):
    """Spawn a 45-degree Bell Blaster Brass Ricochet bank pier for around-the-corner skill shots."""
    out = []
    out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 0, height * 0.5, width, 44, height, stone_mat, col=True, tags=tags))
    if brass_mat is not None:
        out.append(_spawn_local(box_fn, x, y, z, yaw, 0, 24, 150, width - 16, 8, 128, brass_mat, col=False, tags=tuple(tags) + ("FBNoCol",)))
        out.append(_spawn_local(box_fn, x, y, z, yaw, 0, -24, 150, width - 16, 8, 128, brass_mat, col=False, tags=tuple(tags) + ("FBNoCol",)))
    return out


# --------------------------------------------------------------------------- Family C: Faction Truce-Break Primitives
def spawn_treaty_lantern(box_fn, light_fn, x, y, z, fire_mats=None):
    """Node 7 Primitive: Hanging brass-and-amber Border Seam Treaty Lantern (tagged FBTreatyLantern).
    Shooting the solid globe shatters it in C++ (AFBUnderworldDirector::BreakTruceAt) and ignites an
    instant 3-way rival turf war right in the street! Keep z >= 245 cm so players walk cleanly under it."""
    fm = fire_mats or biome_kit.load_fire_materials()
    out = []
    # Solid shootable glowing amber Treaty Lantern core (tagged FBTreatyLantern!)
    out.append(box_fn(x, y, z, 46, 46, 56, fm["burning_ember"], yaw=0.0, col=True))
    if out[-1] is not None:
        cur = list(out[-1].tags)
        if "FBTreatyLantern" not in cur:
            cur.append("FBTreatyLantern")
            out[-1].tags = cur
    # Non-blocking wrought-iron hanger rod & burnished brass crown/base framing the globe
    for lz, sx, sy, sz, mk in (
        (z + 52, 8, 8, 56, "iron"),
        (z + 30, 54, 54, 10, "brass_brace"),
        (z - 30, 48, 48, 10, "brass_brace"),
    ):
        a = box_fn(x, y, lz, sx, sy, sz, fm[mk], yaw=0.0, col=False)
        if a is not None:
            cur = list(a.tags)
            if "FBNoCol" not in cur:
                cur.append("FBNoCol")
                a.tags = cur
            out.append(a)
    if light_fn is not None:
        lt = light_fn(x, y, z - 6, intensity=6200.0, radius=720.0, color=(1.0, 0.56, 0.18))
        if lt is not None:
            out.append(lt)
    return out
