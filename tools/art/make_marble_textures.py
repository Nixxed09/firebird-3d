"""Generate seamless 2K chiseled luxury marble PBR texture sets for Ashgate / Central Station / Sunken Vault.

Outputs (art/textures/marble/):
  - T_Marble_Carrara_{BaseColor,Normal,Roughness}.png
  - T_Marble_Nero_{BaseColor,Normal,Roughness}.png
  - T_Marble_InlaidFloor_{BaseColor,Normal,Roughness,Metallic}.png
"""
import os
import numpy as np
from PIL import Image

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "art", "textures", "marble"))
SIZE = 2048


def tileable_fbm(size, octaves=(4, 8, 16, 32, 64), weights=(0.45, 0.26, 0.15, 0.09, 0.05), seed=42):
    """Fast seamlessly tileable 2D FBM using FFT-filtered white noise (100% periodic!)."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(size)[:, None] * size
    fx = np.fft.fftfreq(size)[None, :] * size
    r = np.sqrt(fx * fx + fy * fy)
    acc = np.zeros((size, size), dtype=np.float32)
    wsum = 0.0
    for freq, w in zip(octaves, weights):
        noise = rng.standard_normal((size, size)).astype(np.float32)
        F = np.fft.fft2(noise)
        # Band-pass Gaussian around target frequency for crisp multi-scale detail
        band = np.exp(-0.5 * ((r - freq) / max(1.5, freq * 0.48)) ** 2)
        band[0, 0] = 0.0
        layer = np.fft.ifft2(F * band).real.astype(np.float32)
        std = float(np.std(layer)) + 1e-6
        acc += (layer / std) * w
        wsum += w
    acc /= max(wsum, 1e-6)
    acc = (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)
    return acc


def domain_warp(field, dx, dy, strength):
    """Seamlessly warp a periodic 2D array by periodic displacement fields."""
    n = field.shape[0]
    yy, xx = np.mgrid[0:n, 0:n]
    sx = (xx + (dx - 0.5) * strength) % n
    sy = (yy + (dy - 0.5) * strength) % n
    x0 = np.floor(sx).astype(np.int32)
    y0 = np.floor(sy).astype(np.int32)
    x1 = (x0 + 1) % n
    y1 = (y0 + 1) % n
    fx = (sx - x0).astype(np.float32)
    fy = (sy - y0).astype(np.float32)
    v00 = field[y0, x0]
    v10 = field[y0, x1]
    v01 = field[y1, x0]
    v11 = field[y1, x1]
    return (v00 * (1 - fx) + v10 * fx) * (1 - fy) + (v01 * (1 - fx) + v11 * fx) * fy


def ashlar_bevel_height(size, rows=4, cols=2, stagger=True, groove_px=10.0, bevel_px=22.0):
    """Precision chiseled ashlar marble block heightmap (1.0 on flat slab, chamfered 45-deg bevel down to 0.0 in seam)."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    row_h = size / float(rows)
    col_w = size / float(cols)

    row_idx = np.floor(yy / row_h)
    y_local = yy - row_idx * row_h
    dy = np.minimum(y_local, row_h - y_local)

    x_shift = (row_idx % 2) * (col_w * 0.5) if stagger else 0.0
    x_wrapped = (xx + x_shift) % size
    col_idx = np.floor(x_wrapped / col_w)
    x_local = x_wrapped - col_idx * col_w
    dx = np.minimum(x_local, col_w - x_local)

    d = np.minimum(dx, dy)
    # 0 inside groove, smooth ramp across bevel to 1.0 on polished face
    h = np.clip((d - groove_px * 0.5) / max(1.0, bevel_px), 0.0, 1.0)
    # Crisp chiseled profile (linear chamfer with slight shoulder polish)
    h = np.power(h, 0.85)
    # Per-block subtle tonal variation ID
    block_hash = np.sin(row_idx * 12.9898 + col_idx * 78.233) * 43758.5453
    block_var = block_hash - np.floor(block_hash)
    return h.astype(np.float32), block_var.astype(np.float32), (d < (groove_px * 0.5 + bevel_px)).astype(np.float32)


def height_to_normal(height, strength=4.2):
    """Convert periodic heightmap [0..1] to OpenGL/UE tangent-space normal RGB uint8."""
    # Central differences with wrap-around
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = -gy  # UE DirectX green-down convention matches -gy nicely for recessed bevels
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len
    rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_rgb(path, arr_01):
    img = Image.fromarray(np.clip(arr_01 * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    img.save(path, compress_level=3)


def save_gray(path, arr_01):
    img = Image.fromarray(np.clip(arr_01 * 255.0, 0, 255).astype(np.uint8), mode="L")
    img.save(path, compress_level=3)


def make_carrara():
    print("Generating 2K T_Marble_Carrara + T_Marble_CarraraSlab...")
    n = SIZE
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / float(n)
    w1 = tileable_fbm(n, octaves=(2, 5, 10, 20, 40), weights=(0.50, 0.24, 0.14, 0.08, 0.04), seed=101)
    w2 = tileable_fbm(n, octaves=(4, 9, 18, 36, 72), weights=(0.45, 0.25, 0.16, 0.09, 0.05), seed=202)
    micro = tileable_fbm(n, octaves=(24, 48, 96, 192), weights=(0.35, 0.30, 0.20, 0.15), seed=303)

    # Sweeping Calacatta/Carrara mineral strata + fine diagonal calcite veins
    phase = (xx * 2.0 + yy * 1.0) * 2.0 * np.pi + (w1 - 0.5) * 5.2 + (w2 - 0.5) * 2.0
    broad_band = np.exp(-np.abs(np.sin(phase)) * 3.8) * 0.45
    primary_vein = np.exp(-np.abs(np.sin(phase)) * 14.0) * 0.72
    soft_cloud = np.power(w1, 1.35) * 0.55 + np.power(w2, 1.5) * 0.45
    fine_phase = (xx * 3.0 - yy * 2.0) * 2.0 * np.pi + (w2 - 0.5) * 7.2
    hairline_vein = np.exp(-np.abs(np.sin(fine_phase)) * 28.0) * 0.50

    base_col = np.array([0.89, 0.865, 0.83], dtype=np.float32)[None, None, :]
    cloud_col = np.array([0.74, 0.715, 0.685], dtype=np.float32)[None, None, :]
    vein_col = np.array([0.45, 0.435, 0.42], dtype=np.float32)[None, None, :]
    seam_col = np.array([0.34, 0.325, 0.31], dtype=np.float32)[None, None, :]

    raw_col = base_col * (1.0 - 0.36 * soft_cloud[..., None]) + cloud_col * (0.36 * soft_cloud[..., None])
    raw_col = raw_col * (1.0 - broad_band[..., None] * 0.42) + cloud_col * (broad_band[..., None] * 0.42)
    vein_mix = np.clip(primary_vein + hairline_vein, 0.0, 0.85)[..., None]
    raw_col = raw_col * (1.0 - vein_mix) + vein_col * vein_mix
    raw_rough = 0.18 + 0.08 * micro + 0.08 * primary_vein
    raw_norm = height_to_normal(0.5 + micro * 0.05 - primary_vein * 0.03, strength=3.2)

    # Save seamless monolithic slab (for fluted marble columns & carved moldings!)
    save_rgb(os.path.join(OUT_DIR, "T_Marble_CarraraSlab_BaseColor.png"), raw_col)
    Image.fromarray(raw_norm, mode="RGB").save(os.path.join(OUT_DIR, "T_Marble_CarraraSlab_Normal.png"), compress_level=3)
    save_gray(os.path.join(OUT_DIR, "T_Marble_CarraraSlab_Roughness.png"), raw_rough)

    # Precision laser-chiseled ashlar blocks (crisp 10px chamfer — never puffy!)
    bevel_h, block_var, _ = ashlar_bevel_height(n, rows=4, cols=2, stagger=True, groove_px=5.0, bevel_px=10.0)
    col = raw_col * (0.96 + 0.08 * block_var[..., None])
    ao = 0.68 + 0.32 * bevel_h
    col = col * ao[..., None] * (0.88 + 0.12 * bevel_h[..., None]) + seam_col * (1.0 - bevel_h[..., None]) * 0.22
    rough = raw_rough * bevel_h + (0.58 + 0.05 * micro) * (1.0 - bevel_h)
    total_h = bevel_h * 0.88 + micro * 0.04 - primary_vein * 0.025
    normal = height_to_normal(total_h, strength=7.0)

    save_rgb(os.path.join(OUT_DIR, "T_Marble_Carrara_BaseColor.png"), col)
    Image.fromarray(normal, mode="RGB").save(os.path.join(OUT_DIR, "T_Marble_Carrara_Normal.png"), compress_level=3)
    save_gray(os.path.join(OUT_DIR, "T_Marble_Carrara_Roughness.png"), rough)
    return raw_col


def make_nero():
    print("Generating 2K T_Marble_Nero...")
    n = SIZE
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / float(n)
    w1 = tileable_fbm(n, octaves=(3, 7, 14, 28, 56), weights=(0.46, 0.25, 0.15, 0.09, 0.05), seed=404)
    w2 = tileable_fbm(n, octaves=(5, 11, 22, 44, 88), weights=(0.44, 0.26, 0.16, 0.09, 0.05), seed=505)
    micro = tileable_fbm(n, octaves=(24, 48, 96, 192), weights=(0.35, 0.30, 0.20, 0.15), seed=606)

    p1 = (xx * 2.0 - yy * 1.0) * 2.0 * np.pi + (w1 - 0.5) * 7.0 + (w2 - 0.5) * 2.6
    bolt = np.exp(-np.abs(np.sin(p1)) * 28.0)
    p2 = (xx * 1.0 + yy * 3.0) * 2.0 * np.pi + (w2 - 0.5) * 6.0
    fine_bolt = np.exp(-np.abs(np.sin(p2)) * 38.0) * 0.55

    base_col = np.array([0.068, 0.072, 0.078], dtype=np.float32)[None, None, :]
    cloud_col = np.array([0.115, 0.118, 0.124], dtype=np.float32)[None, None, :]
    vein_col = np.array([0.74, 0.72, 0.69], dtype=np.float32)[None, None, :]

    raw_col = base_col * (1.0 - 0.35 * w1[..., None]) + cloud_col * (0.35 * w1[..., None])
    vm = np.clip(bolt * 0.85 + fine_bolt * 0.55, 0.0, 0.90)[..., None]
    raw_col = raw_col * (1.0 - vm) + vein_col * vm

    bevel_h, block_var, _ = ashlar_bevel_height(n, rows=4, cols=2, stagger=True, groove_px=5.0, bevel_px=9.0)
    col = raw_col * (0.92 + 0.16 * block_var[..., None]) * (0.62 + 0.38 * bevel_h)[..., None]
    rough = 0.12 + 0.07 * micro + 0.10 * bolt
    rough = rough * bevel_h + (0.52 + 0.05 * micro) * (1.0 - bevel_h)
    total_h = bevel_h * 0.90 + micro * 0.03 - bolt * 0.015
    normal = height_to_normal(total_h, strength=6.5)

    save_rgb(os.path.join(OUT_DIR, "T_Marble_Nero_BaseColor.png"), col)
    Image.fromarray(normal, mode="RGB").save(os.path.join(OUT_DIR, "T_Marble_Nero_Normal.png"), compress_level=3)
    save_gray(os.path.join(OUT_DIR, "T_Marble_Nero_Roughness.png"), rough)
    return raw_col


def make_inlaid_floor(carrara_col, nero_col):
    print("Generating 2K T_Marble_InlaidFloor (Soft Blended Warm Alabaster + Honed Dove-Grey Border + Subtle Bronze Hairline)...")
    n = SIZE
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    tile = n // 2
    lx = np.minimum(xx % tile, tile - (xx % tile))
    ly = np.minimum(yy % tile, tile - (yy % tile))
    d = np.minimum(lx, ly)

    # Soft, quiet architectural slab border (no harsh high-contrast black checkerboard!)
    is_border = (d >= 4.0) & (d < 84.0)
    is_bronze = (d >= 84.0) & (d < 92.0)
    # Subtle soft-stone corner diamond accent (low contrast — blends effortlessly into floor!)
    cx = (xx % tile) - tile * 0.5
    cy = (yy % tile) - tile * 0.5
    md = np.abs(cx) + np.abs(cy)
    is_diamond_stone = md < 78.0

    bronze_mask = is_bronze.astype(np.float32)
    border_mask = (is_border | is_diamond_stone).astype(np.float32)
    micro = tileable_fbm(n, octaves=(32, 64, 128), weights=(0.45, 0.35, 0.20), seed=707)

    # Soft dove-grey honed stone border (~16% darker than Carrara instead of stark 80% jet-black!)
    dove_stone = carrara_col * np.array([0.81, 0.80, 0.785], dtype=np.float32)[None, None, :]
    # Whisper-quiet brushed champagne-bronze hairline (blends warmly with stone)
    bronze_col = np.array([0.62, 0.57, 0.50], dtype=np.float32)[None, None, :] * (0.94 + 0.12 * micro[..., None])

    col = carrara_col * (1.0 - border_mask[..., None]) + dove_stone * border_mask[..., None]
    col = col * (1.0 - bronze_mask[..., None]) + bronze_col * bronze_mask[..., None]

    # Delicate razor-fine architectural joint seams (subtle AO — never dark black lines!)
    grooves = np.minimum.reduce([
        d,
        np.abs(d - 84.0),
        np.abs(d - 92.0),
        np.abs(md - 78.0),
    ])
    bevel_h = np.clip((grooves - 1.5) / 5.5, 0.0, 1.0)
    col *= (0.88 + 0.12 * bevel_h)[..., None]

    # Calm satin-honed stone floor (0.24..0.32) with soft specular variation
    rough = (0.26 * (1.0 - border_mask) + 0.22 * border_mask) * (1.0 - bronze_mask) + 0.28 * bronze_mask + 0.06 * micro
    rough = rough * bevel_h + 0.48 * (1.0 - bevel_h)

    metallic = bronze_mask * bevel_h * 0.85
    total_h = bevel_h * 0.85 + bronze_mask * 0.02 + micro * 0.03
    normal = height_to_normal(total_h, strength=3.6)

    save_rgb(os.path.join(OUT_DIR, "T_Marble_InlaidFloor_BaseColor.png"), col)
    Image.fromarray(normal, mode="RGB").save(os.path.join(OUT_DIR, "T_Marble_InlaidFloor_Normal.png"), compress_level=3)
    save_gray(os.path.join(OUT_DIR, "T_Marble_InlaidFloor_Roughness.png"), rough)
    save_gray(os.path.join(OUT_DIR, "T_Marble_InlaidFloor_Metallic.png"), metallic)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    raw_c = make_carrara()
    raw_n = make_nero()
    make_inlaid_floor(raw_c, raw_n)
    print("FB_MARBLE_TEXTURES_OK:", OUT_DIR)
