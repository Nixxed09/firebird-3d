"""Generate 4 seamless 1024x1024 Old World (1870-1910 Beaux-Arts Capitol & Cathedral) PBR surface sets.

Outputs BaseColor, Normal, and Roughness PNGs to:
  - d:/Phoenix/nix-code/games/firebird-ue/art/surfaces/
  - d:/Phoenix/nix-code/games/guildfront/assets/textures/era/ (if Guildfront exists)

Sets:
  1. CapitolTravertine  - warm golden-cream running-bond ashlar travertine blocks
  2. VerdigrisCopper    - standing-seam dome copper with weathered green patina & rivets
  3. CathedralMarble    - veined ivory civic marble tiles with inlaid brass 8-point stars
  4. CarvedGranite      - heavy rusticated Capitol plinth granite with drafted bevels
"""
import math
import os
from pathlib import Path
import numpy as np
from PIL import Image

N = 1024
ROOT = Path(__file__).resolve().parents[1]
OUT_DIRS = [ROOT / "art" / "surfaces"]
GF_TEX = ROOT.parent / "guildfront" / "engine" / "assets" / "textures" / "era"
if (ROOT.parent / "guildfront").exists():
    OUT_DIRS.append(GF_TEX)


def tile_noise(seed: int, freq: int, size: int = N) -> np.ndarray:
    """Periodic value noise seamlessly tileable on [0, size) x [0, size)."""
    rng = np.random.default_rng(seed)
    grid = rng.random((freq, freq), dtype=np.float32)
    ys = np.linspace(0, freq, size, endpoint=False, dtype=np.float32)
    xs = np.linspace(0, freq, size, endpoint=False, dtype=np.float32)
    yi = np.floor(ys).astype(np.int32)
    xi = np.floor(xs).astype(np.int32)
    yf = ys - yi
    xf = xs - xi
    # quintic smoothstep
    u = xf * xf * xf * (xf * (xf * 6 - 15) + 10)
    v = yf * yf * yf * (yf * (yf * 6 - 15) + 10)
    x0 = xi % freq
    x1 = (xi + 1) % freq
    y0 = yi % freq
    y1 = (yi + 1) % freq
    c00 = grid[np.ix_(y0, x0)]
    c10 = grid[np.ix_(y0, x1)]
    c01 = grid[np.ix_(y1, x0)]
    c11 = grid[np.ix_(y1, x1)]
    top = c00 * (1 - u[None, :]) + c10 * u[None, :]
    bot = c01 * (1 - u[None, :]) + c11 * u[None, :]
    return top * (1 - v[:, None]) + bot * v[:, None]


def fbm(seed: int, freqs=(4, 8, 16, 32, 64, 128), weights=(0.34, 0.25, 0.18, 0.11, 0.07, 0.05)) -> np.ndarray:
    acc = np.zeros((N, N), dtype=np.float32)
    total = sum(weights)
    for idx, (f, w) in enumerate(zip(freqs, weights)):
        acc += tile_noise(seed + idx * 137, f) * (w / total)
    return acc


def height_to_normal(h: np.ndarray, strength: float = 5.0) -> np.ndarray:
    """Tileable Sobel normal map (OpenGL +Y up, Unreal flips green on import)."""
    dx = (
        np.roll(h, -1, axis=1) * 2 + np.roll(np.roll(h, -1, axis=1), -1, axis=0) + np.roll(np.roll(h, -1, axis=1), 1, axis=0)
        - np.roll(h, 1, axis=1) * 2 - np.roll(np.roll(h, 1, axis=1), -1, axis=0) - np.roll(np.roll(h, 1, axis=1), 1, axis=0)
    ) * (strength / 8.0)
    dy = (
        np.roll(h, -1, axis=0) * 2 + np.roll(np.roll(h, -1, axis=0), -1, axis=1) + np.roll(np.roll(h, -1, axis=0), 1, axis=1)
        - np.roll(h, 1, axis=0) * 2 - np.roll(np.roll(h, 1, axis=0), -1, axis=1) - np.roll(np.roll(h, 1, axis=0), 1, axis=1)
    ) * (strength / 8.0)
    nx = -dx
    ny = dy
    nz = np.ones_like(h)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([(nx * inv * 0.5 + 0.5), (ny * inv * 0.5 + 0.5), (nz * inv * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_set(name: str, base_rgb: np.ndarray, rough: np.ndarray, height: np.ndarray, normal_strength: float):
    base_u8 = np.clip(base_rgb * 255.0, 0, 255).astype(np.uint8)
    rough_u8 = np.clip(rough * 255.0, 0, 255).astype(np.uint8)
    norm_u8 = height_to_normal(height, normal_strength)
    for out_dir in OUT_DIRS:
        out_dir.mkdir(parents=True, exist_ok=True)
        Image.fromarray(base_u8, "RGB").save(out_dir / f"{name}_BaseColor.png", optimize=True)
        Image.fromarray(norm_u8, "RGB").save(out_dir / f"{name}_Normal.png", optimize=True)
        Image.fromarray(rough_u8, "L").save(out_dir / f"{name}_Roughness.png", optimize=True)
    print(f"ERA_SURFACE_OK {name} ({len(OUT_DIRS)} targets)")


def make_capitol_travertine():
    """Warm sunlit golden-cream cut travertine ashlar blocks with natural travertine pores."""
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / N
    rows, cols = 6, 3
    row_id = np.floor(yy * rows).astype(np.int32)
    row_v = (yy * rows) % 1.0
    x_shift = (xx * cols + (row_id % 2) * 0.5) % cols
    col_id = np.floor(x_shift).astype(np.int32)
    col_u = x_shift % 1.0

    # Per-block deterministic warm tone & height offset
    rng = np.random.default_rng(1893)
    b_tone = rng.uniform(-0.045, 0.045, (rows, cols)).astype(np.float32)
    b_warm = rng.uniform(-0.025, 0.025, (rows, cols)).astype(np.float32)
    b_h = rng.uniform(-0.04, 0.04, (rows, cols)).astype(np.float32)
    tone = b_tone[row_id % rows, col_id % cols]
    warm = b_warm[row_id % rows, col_id % cols]
    bh = b_h[row_id % rows, col_id % cols]

    # Chamfered mortar joints (tight precision Beaux-Arts cut stone)
    edge_v = np.minimum(row_v, 1.0 - row_v)
    edge_u = np.minimum(col_u, 1.0 - col_u) * (rows / cols)
    edge = np.minimum(edge_v, edge_u)
    mortar = np.clip((edge - 0.014) / 0.028, 0.0, 1.0)
    bevel = np.clip((edge - 0.014) / 0.065, 0.0, 1.0)

    # Travertine horizontal sedimentary bands + fine porous pitting
    broad = fbm(101, (4, 8, 16, 32), (0.4, 0.3, 0.2, 0.1))
    # Stretch horizontally for natural travertine bedding
    strata = tile_noise(202, 8) * 0.45 + tile_noise(203, 24) * 0.35 + tile_noise(204, 64) * 0.20
    strata = np.roll(strata, 0, axis=1)
    h_band = np.sin((yy * 42.0 + broad * 2.2) * math.pi * 2.0) * 0.5 + 0.5
    fine = fbm(303, (32, 64, 128, 256), (0.35, 0.30, 0.20, 0.15))
    pores = np.clip((fine - 0.66) * 5.0, 0.0, 1.0)

    # Warm cream-buff travertine palette matching golden-day.jpg
    r = 0.80 + tone + warm * 0.6 + (broad - 0.5) * 0.09 + (h_band - 0.5) * 0.03 - pores * 0.10
    g = 0.72 + tone + warm * 0.2 + (broad - 0.5) * 0.08 + (h_band - 0.5) * 0.03 - pores * 0.10
    b = 0.57 + tone - warm * 0.3 + (broad - 0.5) * 0.07 + (h_band - 0.5) * 0.02 - pores * 0.09
    # Slightly darker recessed mortar
    mr, mg, mb = 0.46, 0.41, 0.33
    base = np.stack([
        mr + (r - mr) * mortar,
        mg + (g - mg) * mortar,
        mb + (b - mb) * mortar,
    ], axis=-1)
    # Subtle rain-drip under horizontal joints
    drip = np.exp(-row_v * 9.0) * (0.45 + 0.55 * strata) * 0.09
    base *= (1.0 - drip[:, :, None])

    height = (0.18 + 0.72 * bevel + bh) * mortar + (fine - 0.5) * 0.08 - pores * 0.14
    rough = 0.62 + (1.0 - mortar) * 0.25 + (0.5 - broad) * 0.12 + pores * 0.18
    save_set("CapitolTravertine", base, np.clip(rough, 0.38, 0.94), height, normal_strength=6.5)


def make_verdigris_copper():
    """Standing-seam oxidized dome copper with verdigris green patina and brass rivets."""
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / N
    panels_x, panels_y = 8, 4
    px = (xx * panels_x) % 1.0
    py = (yy * panels_y) % 1.0

    # Vertical standing seam ridges + horizontal lock seams
    dist_v = np.minimum(px, 1.0 - px)
    seam_v = np.clip(1.0 - dist_v / 0.048, 0.0, 1.0)
    seam_v_sharp = np.power(seam_v, 1.6)
    dist_h = np.minimum(py, 1.0 - py)
    seam_h = np.clip(1.0 - dist_h / 0.035, 0.0, 1.0)

    # Rivet bumps near horizontal seams
    riv_u = ((xx * panels_x * 4.0) % 1.0) - 0.5
    riv_v = ((yy * panels_y) % 1.0) - 0.075
    riv_d = np.sqrt(riv_u * riv_u + (riv_v * 4.0) ** 2)
    rivets = np.clip(1.0 - riv_d / 0.14, 0.0, 1.0)

    # Vertical rainwater patina streaks (stretched vertically)
    n_broad = fbm(401, (4, 8, 16, 32), (0.38, 0.30, 0.20, 0.12))
    streak = tile_noise(402, 32) * 0.55 + tile_noise(403, 64) * 0.45
    # Stretch vertically by blurring along Y via simple roll averaging
    for shift in (1, 3, 7, 15, 29):
        streak = 0.65 * streak + 0.35 * np.roll(streak, shift, axis=0)
    fine = fbm(404, (32, 64, 128), (0.4, 0.35, 0.25))

    # Mix between oxidized verdigris green-teal and warm aged bronze-copper near ridges
    patina = np.clip(0.62 + (n_broad - 0.5) * 0.55 + (streak - 0.5) * 0.45 - seam_v_sharp * 0.38 - rivets * 0.35, 0.12, 0.96)
    # Dark soot/oxide right at horizontal overlap drip
    drip = np.exp(-py * 10.0) * 0.20

    # Verdigris turquoise-sage vs aged dark copper
    v_col = np.array([0.29, 0.56, 0.47], dtype=np.float32)
    c_col = np.array([0.46, 0.28, 0.16], dtype=np.float32)
    bright_v = np.array([0.44, 0.69, 0.59], dtype=np.float32)

    base = c_col[None, None, :] * (1.0 - patina[:, :, None]) + v_col[None, None, :] * patina[:, :, None]
    bloom = np.clip((streak - 0.55) * 2.2, 0.0, 1.0) * patina
    base = base * (1.0 - bloom[:, :, None] * 0.45) + bright_v[None, None, :] * (bloom[:, :, None] * 0.45)
    base *= (1.0 - drip[:, :, None]) * (0.92 + fine[:, :, None] * 0.16)

    height = 0.35 + seam_v_sharp * 0.45 + seam_h * 0.18 + rivets * 0.22 + (fine - 0.5) * 0.06
    # Exposed copper seams slightly smoother, chalky verdigris rougher
    rough = 0.36 + patina * 0.40 + (fine - 0.5) * 0.12 - seam_v_sharp * 0.14
    save_set("VerdigrisCopper", base, np.clip(rough, 0.24, 0.88), height, normal_strength=7.5)


def make_cathedral_marble():
    """Polished civic rotunda marble slabs with dark basalt border and inlaid brass 8-point stars."""
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / N
    tiles = 2
    u = (xx * tiles) % 1.0
    v = (yy * tiles) % 1.0
    cu = u - 0.5
    cv = v - 0.5
    rad = np.sqrt(cu * cu + cv * cv)
    ang = np.arctan2(cv, cu)

    # Diagonal marble veining using domain-warped sine
    warp = fbm(501, (4, 8, 16, 32, 64), (0.35, 0.25, 0.20, 0.12, 0.08))
    vein_val = np.abs(np.sin((xx * 3.0 + yy * 2.0 + warp * 2.6) * math.pi))
    vein = np.power(1.0 - vein_val, 5.5)
    vein2 = np.power(1.0 - np.abs(np.sin((xx * 5.0 - yy * 4.0 + warp * 3.4) * math.pi)), 7.0)
    fine = fbm(502, (32, 64, 128), (0.4, 0.35, 0.25))

    # Ivory marble base with warm ochre/grey veins
    r = 0.87 - vein * 0.20 - vein2 * 0.10 + (fine - 0.5) * 0.04
    g = 0.83 - vein * 0.21 - vein2 * 0.12 + (fine - 0.5) * 0.04
    b = 0.74 - vein * 0.22 - vein2 * 0.13 + (fine - 0.5) * 0.04

    # Dark basalt tile border frame + thin inlaid brass trim
    edge = np.minimum(np.minimum(u, 1.0 - u), np.minimum(v, 1.0 - v))
    basalt_mask = (edge < 0.065) & (edge > 0.012)
    brass_border = (np.abs(edge - 0.068) < 0.010) | (np.abs(rad - 0.285) < 0.010)

    # Crisp geometric 8-point Old Earth star-fort compass inlaid in brass at tile center
    # Sharp triangular rays alternating major (N/S/E/W) and minor (diagonal) points
    ang_mod = np.abs(((ang + math.pi) % (math.pi / 4.0)) - (math.pi / 8.0)) / (math.pi / 8.0)
    is_major = (np.floor(((ang + math.pi + math.pi / 8.0) % (2.0 * math.pi)) / (math.pi / 4.0)).astype(np.int32) % 2) == 0
    tip_r = np.where(is_major, 0.255, 0.205)
    star_r = 0.088 + (tip_r - 0.088) * (1.0 - ang_mod) ** 1.35
    star_mask = (rad <= star_r) & (rad >= 0.036)
    center_ring = (rad < 0.024) | ((rad >= 0.032) & (rad <= 0.042))
    brass_mask = brass_border | star_mask | center_ring
    grout = edge <= 0.010

    base = np.stack([r, g, b], axis=-1)
    # Apply dark slate-basalt border
    basalt_col = np.stack([
        0.19 + (fine - 0.5) * 0.05,
        0.18 + (fine - 0.5) * 0.05,
        0.17 + (fine - 0.5) * 0.05,
    ], axis=-1)
    base[basalt_mask] = basalt_col[basalt_mask]

    # Apply burnished brass inlay
    brass_col = np.stack([
        0.78 + (fine - 0.5) * 0.08,
        0.61 + (fine - 0.5) * 0.07,
        0.27 + (fine - 0.5) * 0.05,
    ], axis=-1)
    base[brass_mask] = brass_col[brass_mask]
    base[grout] = np.array([0.28, 0.26, 0.22], dtype=np.float32)

    height = np.full((N, N), 0.72, dtype=np.float32) + (fine - 0.5) * 0.02
    height[brass_mask] = 0.76 + (fine[brass_mask] - 0.5) * 0.015
    height[grout] = 0.20
    # Polished civic marble floor + smooth brass inlay + matte grout
    rough = np.full((N, N), 0.26, dtype=np.float32) + vein * 0.10 + (fine - 0.5) * 0.06
    rough[basalt_mask] = 0.34 + (fine[basalt_mask] - 0.5) * 0.06
    rough[brass_mask] = 0.24 + (fine[brass_mask] - 0.5) * 0.05
    rough[grout] = 0.85
    save_set("CathedralMarble", base, np.clip(rough, 0.18, 0.90), height, normal_strength=4.5)


def make_carved_granite():
    """Heavy rusticated Capitol plinth granite blocks with deeply drafted beveled margins."""
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / N
    rows, cols = 4, 2
    row_id = np.floor(yy * rows).astype(np.int32)
    row_v = (yy * rows) % 1.0
    x_shift = (xx * cols + (row_id % 2) * 0.5) % cols
    col_id = np.floor(x_shift).astype(np.int32)
    col_u = x_shift % 1.0

    rng = np.random.default_rng(1871)
    b_tone = rng.uniform(-0.05, 0.05, (rows, cols)).astype(np.float32)
    tone = b_tone[row_id % rows, col_id % cols]

    # Deep V-channel rusticated ashlar joint + flat drafted margin + raised rock-faced boss
    ev = np.minimum(row_v, 1.0 - row_v)
    eu = np.minimum(col_u, 1.0 - col_u) * (rows / cols)
    edge = np.minimum(ev, eu)

    groove = np.clip((edge - 0.022) / 0.055, 0.0, 1.0)
    boss = np.clip((edge - 0.095) / 0.075, 0.0, 1.0)

    broad = fbm(601, (4, 8, 16, 32), (0.35, 0.30, 0.22, 0.13))
    speckle = fbm(602, (32, 64, 128, 256), (0.25, 0.25, 0.25, 0.25))
    quartz = np.clip((speckle - 0.62) * 3.5, 0.0, 1.0)
    mica = np.clip((0.36 - speckle) * 3.2, 0.0, 1.0)

    # Warm buff-grey Capitol granite (matches Ashgate limestone without looking cold blue)
    val = 0.56 + tone + (broad - 0.5) * 0.12 + quartz * 0.12 - mica * 0.16
    r = val * 1.04
    g = val * 0.99
    b = val * 0.90
    # Darken deep V-grooves for architectural shadow punch
    shade = 0.52 + 0.48 * groove
    base = np.stack([r * shade, g * shade, b * shade], axis=-1)

    # Rock-faced bumpy relief inside the central boss, smooth chiseled drafted margin around it
    rock_bump = (broad - 0.5) * 0.24 + (speckle - 0.5) * 0.12
    height = 0.10 + 0.45 * groove + 0.28 * boss + rock_bump * boss + (speckle - 0.5) * 0.04
    rough = 0.72 + (1.0 - groove) * 0.20 + boss * 0.06 - quartz * 0.14
    save_set("CarvedGranite", base, np.clip(rough, 0.48, 0.95), height, normal_strength=9.5)


if __name__ == "__main__":
    make_capitol_travertine()
    make_verdigris_copper()
    make_cathedral_marble()
    make_carved_granite()
    print("ERA_SURFACES_ALL_DONE")
