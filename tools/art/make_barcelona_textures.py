#!/usr/bin/env python3
"""
FIREBIRD — 1859-1888 Barcelona Architectural 2K PBR Material Forge
Generates historically exact, serene, un-busy 2048x2048 PBR texture sets for
Barcelona's Plaça Reial (Francesc Daniel Molina, 1859) & 1888 Exposition architecture:
  1. MontjuicAshlar   — Pale warm cream-ochre Pedra de Montjuic rusticated ashlar sandstone
  2. CremaMarfil      — Honed Spanish Crema Marfil / Macael warm ivory marble (delicate veins)
  3. IsabellineStucco — Calm sun-washed 1859 Barcelona ochre-cream lime stucco
  4. PlazaLimestone   — Serene geometric Montjuic limestone & Crema flagstone paving
  5. CatalanShutter   — Muted olive-walnut louvered Mediterranean wood shutters

Outputs (BaseColor, Normal, ORM [R=AO, G=Roughness, B=Metallic]) ->
  engine/Content/Firebird/RawArt/Barcelona/
"""
import os
import math
import numpy as np
from PIL import Image

OUT_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", "engine", "Content", "Firebird", "RawArt", "Barcelona"
)
os.makedirs(OUT_DIR, exist_ok=True)
SIZE = 2048


def tileable_noise(size, freq, seed):
    rng = np.random.default_rng(seed)
    grid = rng.random((freq, freq), dtype=np.float32)
    t = np.linspace(0, freq, size, endpoint=False, dtype=np.float32)
    xi = np.floor(t).astype(np.int32)
    xf = t - xi
    u = xf * xf * (3.0 - 2.0 * xf)
    x0 = xi % freq
    x1 = (xi + 1) % freq
    g00 = grid[np.ix_(x0, x0)]
    g10 = grid[np.ix_(x0, x1)]
    g01 = grid[np.ix_(x1, x0)]
    g11 = grid[np.ix_(x1, x1)]
    ux = u[None, :]
    uy = u[:, None]
    a = g00 * (1.0 - ux) + g10 * ux
    b = g01 * (1.0 - ux) + g11 * ux
    return a * (1.0 - uy) + b * uy


def fbm(size, freqs, weights, seed):
    out = np.zeros((size, size), dtype=np.float32)
    wsum = 0.0
    for i, (f, w) in enumerate(zip(freqs, weights)):
        out += w * tileable_noise(size, f, seed + i * 31)
        wsum += w
    return out / max(wsum, 1e-6)


def height_to_normal(h, strength=3.0):
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(h)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    r = np.clip((nx * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    g = np.clip((ny * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    b = np.clip((nz * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return np.stack([r, g, b], axis=-1)


def save_pbr(name, rgb, height, ao, rough, metal=None, norm_strength=2.8):
    if metal is None:
        metal = np.zeros_like(rough)
    rgb8 = np.clip(rgb * 255.0, 0, 255).astype(np.uint8)
    norm8 = height_to_normal(height, strength=norm_strength)
    orm8 = np.stack([
        np.clip(ao * 255.0, 0, 255).astype(np.uint8),
        np.clip(rough * 255.0, 0, 255).astype(np.uint8),
        np.clip(metal * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    Image.fromarray(rgb8, "RGB").save(os.path.join(OUT_DIR, f"T_BCN_{name}_BaseColor.png"))
    Image.fromarray(norm8, "RGB").save(os.path.join(OUT_DIR, f"T_BCN_{name}_Normal.png"))
    Image.fromarray(orm8, "RGB").save(os.path.join(OUT_DIR, f"T_BCN_{name}_ORM.png"))
    print(f"  saved T_BCN_{name}_* (2048x2048)")


def make_montjuic_ashlar():
    """Pedra de Montjuic: pale warm cream-buff Miocene quartzose sandstone ashlar (calm, refined)."""
    n_macro = fbm(SIZE, [4, 8, 16, 32], [0.45, 0.30, 0.17, 0.08], seed=101)
    n_grain = fbm(SIZE, [64, 128, 256], [0.5, 0.32, 0.18], seed=147)
    # 6 horizontal ashlar courses x 3 staggered blocks per tile (classic Barcelona silleria proportion ~2.2:1)
    rows, cols = 6, 3
    bh = SIZE // rows
    bw = SIZE // cols
    y_idx = np.arange(SIZE)[:, None]
    x_idx = np.arange(SIZE)[None, :]
    row_id = y_idx // bh
    x_shift = (x_idx + (row_id % 2) * (bw // 2)) % SIZE
    col_id = x_shift // bw
    ly = y_idx % bh
    lx = x_shift % bw

    # Subtle per-block warmth variation (calm, cohesive — never noisy checkerboard!)
    rng = np.random.default_rng(202)
    blk_var = rng.uniform(-0.028, 0.028, (rows + 1, cols + 1)).astype(np.float32)
    b_delta = blk_var[row_id % rows, col_id % cols]

    # Crisp chiseled ashlar mortar channels (soft 6px chamfer + 3px recessed joint)
    dy = np.minimum(ly, bh - 1 - ly).astype(np.float32)
    dx = np.minimum(lx, bw - 1 - lx).astype(np.float32)
    edge = np.minimum(dy, dx)
    joint = np.clip((edge - 2.0) / 7.0, 0.0, 1.0)
    joint_smooth = joint * joint * (3.0 - 2.0 * joint)

    # Pale warm cream-sand Montjuic palette (#E2D3B5 .. #D3BE9B)
    base_r = 0.855 + (n_macro - 0.5) * 0.075 + (n_grain - 0.5) * 0.032 + b_delta
    base_g = 0.785 + (n_macro - 0.5) * 0.070 + (n_grain - 0.5) * 0.028 + b_delta * 0.92
    base_b = 0.665 + (n_macro - 0.5) * 0.062 + (n_grain - 0.5) * 0.024 + b_delta * 0.80
    rgb = np.stack([base_r, base_g, base_b], axis=-1)
    mortar_col = np.array([0.62, 0.56, 0.47], dtype=np.float32)
    rgb = rgb * joint_smooth[..., None] + mortar_col[None, None, :] * (1.0 - joint_smooth[..., None])

    height = joint_smooth * 0.78 + n_grain * 0.14 + n_macro * 0.08
    ao = 0.74 + 0.26 * joint_smooth - (1.0 - n_grain) * 0.04
    rough = 0.56 + (1.0 - joint_smooth) * 0.24 + (n_grain - 0.5) * 0.08
    save_pbr("MontjuicAshlar", rgb, height, ao, rough, norm_strength=3.4)


def make_crema_marfil():
    """Honed Spanish Crema Marfil / Macael warm ivory marble with whisper-soft golden-beige veins."""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    w1 = fbm(SIZE, [3, 6, 12, 24], [0.50, 0.28, 0.14, 0.08], seed=303)
    w2 = fbm(SIZE, [5, 10, 20, 40], [0.45, 0.30, 0.16, 0.09], seed=337)
    fine = fbm(SIZE, [32, 64, 128], [0.5, 0.3, 0.2], seed=379)

    # Diagonal organic calcite veins (delicate, serene — NOT harsh black cracks!)
    phase = (xx * 2.0 + yy * 1.0) * 2.0 * math.pi + (w1 - 0.5) * 7.5 + (w2 - 0.5) * 2.8
    vein_primary = np.power(1.0 - np.abs(np.sin(phase)), 14.0)
    phase2 = (xx * 1.0 - yy * 2.0) * 2.0 * math.pi + (w2 - 0.5) * 6.0
    vein_hair = np.power(1.0 - np.abs(np.sin(phase2)), 24.0) * 0.45
    vein = np.clip(vein_primary * 0.55 + vein_hair, 0.0, 1.0)

    # Warm honed Crema Marfil ivory (#EFE6D6) with warm champagne-taupe veins (#C4AE8E)
    cloud = (w1 - 0.5) * 0.045 + (fine - 0.5) * 0.018
    r = 0.915 + cloud - vein * 0.145
    g = 0.878 + cloud * 0.94 - vein * 0.175
    b = 0.805 + cloud * 0.85 - vein * 0.215
    rgb = np.stack([r, g, b], axis=-1)

    height = 0.5 + (fine - 0.5) * 0.06 - vein * 0.08
    ao = 0.94 - vein * 0.06
    rough = 0.26 + vein * 0.10 + (fine - 0.5) * 0.05
    save_pbr("CremaMarfil", rgb, height, ao, rough, norm_strength=1.4)


def make_isabelline_stucco():
    """Calm 1859 Plaça Reial warm ochre-cream lime stucco (sunlit Mediterranean elegance)."""
    n_broad = fbm(SIZE, [4, 8, 16], [0.55, 0.30, 0.15], seed=501)
    n_trowel = fbm(SIZE, [24, 48, 96, 192], [0.40, 0.30, 0.20, 0.10], seed=541)

    r = 0.885 + (n_broad - 0.5) * 0.048 + (n_trowel - 0.5) * 0.022
    g = 0.802 + (n_broad - 0.5) * 0.045 + (n_trowel - 0.5) * 0.020
    b = 0.652 + (n_broad - 0.5) * 0.042 + (n_trowel - 0.5) * 0.018
    rgb = np.stack([r, g, b], axis=-1)

    height = 0.5 + (n_trowel - 0.5) * 0.30 + (n_broad - 0.5) * 0.12
    ao = 0.94 + (n_broad - 0.5) * 0.06
    rough = 0.74 + (n_trowel - 0.5) * 0.10
    save_pbr("IsabellineStucco", rgb, height, ao, rough, norm_strength=1.8)


def make_plaza_limestone():
    """Calm geometric Barcelona plaza flagstone paving (pale honed Montjuic limestone + soft border)."""
    n_macro = fbm(SIZE, [4, 8, 16, 32], [0.45, 0.28, 0.18, 0.09], seed=701)
    n_grain = fbm(SIZE, [48, 96, 192], [0.5, 0.3, 0.2], seed=733)

    # 4x4 clean architectural limestone slabs with subtle pale taupe border band (ZERO loud stripes!)
    grid = 4
    cell = SIZE // grid
    y_idx = np.arange(SIZE)[:, None]
    x_idx = np.arange(SIZE)[None, :]
    ry = y_idx // cell
    rx = x_idx // cell
    ly = y_idx % cell
    lx = x_idx % cell

    rng = np.random.default_rng(777)
    slab_var = rng.uniform(-0.022, 0.022, (grid, grid)).astype(np.float32)
    s_del = slab_var[ry, rx]

    edge = np.minimum(np.minimum(ly, cell - 1 - ly), np.minimum(lx, cell - 1 - lx)).astype(np.float32)
    seam = np.clip((edge - 2.0) / 5.0, 0.0, 1.0)
    seam_s = seam * seam * (3.0 - 2.0 * seam)

    # Subtle outer border frame inside the 2048 tile (like Plaça Reial stone banding)
    tile_edge = np.minimum(np.minimum(y_idx, SIZE - 1 - y_idx), np.minimum(x_idx, SIZE - 1 - x_idx)).astype(np.float32)
    border_band = ((tile_edge > 14.0) & (tile_edge < 44.0)).astype(np.float32)

    r = 0.835 + (n_macro - 0.5) * 0.055 + (n_grain - 0.5) * 0.024 + s_del - border_band * 0.075
    g = 0.790 + (n_macro - 0.5) * 0.052 + (n_grain - 0.5) * 0.022 + s_del * 0.94 - border_band * 0.078
    b = 0.715 + (n_macro - 0.5) * 0.048 + (n_grain - 0.5) * 0.020 + s_del * 0.86 - border_band * 0.082
    rgb = np.stack([r, g, b], axis=-1)
    grout = np.array([0.58, 0.54, 0.48], dtype=np.float32)
    rgb = rgb * seam_s[..., None] + grout[None, None, :] * (1.0 - seam_s[..., None])

    height = seam_s * 0.80 + n_grain * 0.12 + n_macro * 0.08
    ao = 0.78 + 0.22 * seam_s
    rough = 0.44 + (1.0 - seam_s) * 0.28 + (n_macro - 0.5) * 0.10
    save_pbr("PlazaLimestone", rgb, height, ao, rough, norm_strength=2.6)


def make_catalan_shutter():
    """Classic 1859 Barcelona muted olive-bronze louvered Mediterranean timber shutters."""
    n_wood = fbm(SIZE, [8, 32, 128], [0.45, 0.35, 0.20], seed=907)
    y_idx = np.arange(SIZE)[:, None].astype(np.float32)
    x_idx = np.arange(SIZE)[None, :].astype(np.float32)
    # Crisp horizontal louver slats + vertical stile frame
    slat_h = 36.0
    slat_phase = (y_idx % slat_h) / slat_h
    louver = np.sin(slat_phase * math.pi)
    in_frame = ((x_idx < 140) | (x_idx > SIZE - 140) | (y_idx < 140) | (y_idx > SIZE - 140) | (np.abs(x_idx - SIZE * 0.5) < 55)).astype(np.float32)
    h = np.where(in_frame > 0.5, 0.82 + n_wood * 0.08, 0.35 + louver * 0.45 + n_wood * 0.05)

    # Classic Barcelona muted heritage olive-slate green (#464F42) — subtle & historically authentic
    shade = 0.82 + 0.18 * h
    r = (0.28 + (n_wood - 0.5) * 0.04) * shade
    g = (0.33 + (n_wood - 0.5) * 0.04) * shade
    b = (0.27 + (n_wood - 0.5) * 0.03) * shade
    rgb = np.stack([r, g, b], axis=-1)
    ao = 0.62 + 0.38 * h
    rough = 0.68 + (n_wood - 0.5) * 0.12
    save_pbr("CatalanShutter", rgb, h, ao, rough, norm_strength=4.2)


if __name__ == "__main__":
    print("Forging 2K 1859-1888 Barcelona PBR Texture Suite...")
    make_montjuic_ashlar()
    make_crema_marfil()
    make_isabelline_stucco()
    make_plaza_limestone()
    make_catalan_shutter()
    print("DONE:", OUT_DIR)
