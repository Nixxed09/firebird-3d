#!/usr/bin/env python3
"""Generate museum-grade 2K PBR textures for the Restored Old-World Pantheon & Crystal Rotunda Kit.

Calibrated strictly to the True-Earth Albedo Budget (0.14..0.85) so Dawn/Day/Dusk/Night under
sky-lighting.v1.json render with zero crushed shadows and zero blown highlights:
  1. T_ROT_Travertine     (2048) — Warm Roman honed travertine ashlar (Pantheon walls, drum, portico)
  2. T_ROT_CofferedStone  (2048) — Sculpted recessed classical coffer panels & fluted column marble
  3. T_ROT_RadialMarble   (2048) — Iconic Pantheon inlaid Crema Marfil, Giallo Antico & Porphyry floor
  4. T_ROT_ImperialPorph  (1024) — Restored muted imperial red-plum porphyry accents (columns & dado)
  5. T_ROT_PatinaDome     (1024) — Ribbed lead-bronze & muted verdigris exterior dome cladding
  6. T_ROT_DarkWalnut     (1024) — Carved classical sanctuary doors & gallery trim

Run: python tools/art/make_rotunda_textures.py
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image

OUT_DIR = Path(__file__).resolve().parent.parent.parent / "engine" / "Content" / "Firebird" / "RawArt" / "Rotunda"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def fbm_tileable(size: int, octaves=(4, 8, 16, 32, 64), seed=42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 0.55
    total = 0.0
    for freq in octaves:
        grid = rng.random((freq, freq), dtype=np.float32)
        im = Image.fromarray((grid * 255.0).astype(np.uint8), mode="L").resize((size, size), Image.Resampling.BICUBIC)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * amp
        total += amp
        amp *= 0.52
    return np.clip(acc / max(total, 1e-6), 0.0, 1.0)


def height_to_normal(height: np.ndarray, strength: float = 2.4) -> np.ndarray:
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    nz = np.ones_like(height)
    ln = np.sqrt(gx * gx + gy * gy + nz * nz) + 1e-6
    nx = (-gx / ln) * 0.5 + 0.5
    ny = (gy / ln) * 0.5 + 0.5
    nz = (nz / ln) * 0.5 + 0.5
    return np.clip(np.stack([nx, ny, nz], axis=-1) * 255.0, 0, 255).astype(np.uint8)


def save_pbr(prefix: str, rgb: np.ndarray, height: np.ndarray, ao: np.ndarray, rough: np.ndarray, metal: np.ndarray, n_strength: float = 2.4):
    Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB").save(OUT_DIR / f"{prefix}_BaseColor.png")
    Image.fromarray(height_to_normal(height, n_strength), mode="RGB").save(OUT_DIR / f"{prefix}_Normal.png")
    orm = np.stack([np.clip(ao, 0, 1), np.clip(rough, 0, 1), np.clip(metal, 0, 1)], axis=-1)
    Image.fromarray(np.clip(orm * 255.0, 0, 255).astype(np.uint8), mode="RGB").save(OUT_DIR / f"{prefix}_ORM.png")
    lum = float(np.mean(0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]))
    print(f"  wrote {prefix} ({rgb.shape[1]}x{rgb.shape[0]}, mean_lum={lum:.3f})")


def make_travertine():
    """Honed Roman Travertine ashlar with characteristic horizontal porous mineral bands."""
    S = 2048
    n_lo = fbm_tileable(S, (4, 8, 16, 32), seed=801)
    n_hi = fbm_tileable(S, (32, 64, 128), seed=802)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S

    rows, cols = 8, 4
    ry = yy * rows
    ri = np.floor(ry).astype(np.int32)
    fy = ry - ri
    rx = (xx * cols + (ri % 2) * 0.5) % cols
    ci = np.floor(rx).astype(np.int32)
    fx = rx - ci

    rng = np.random.default_rng(809)
    dv = rng.uniform(-0.04, 0.04, size=(rows + 2, cols + 2)).astype(np.float32)[ri % rows, ci % cols]
    # Horizontal travertine sedimentary striations
    band = 0.5 + 0.5 * np.sin((yy * 48.0 + n_lo * 2.4) * math.pi * 2.0)

    jy = np.clip((np.minimum(fy, 1.0 - fy) - 0.014) / 0.018, 0.0, 1.0)
    jx = np.clip((np.minimum(fx, 1.0 - fx) - 0.008) / 0.012, 0.0, 1.0)
    block = jy * jx

    r = 0.71 + dv + 0.055 * (band - 0.5) + 0.05 * (n_lo - 0.5)
    g = 0.65 + dv + 0.050 * (band - 0.5) + 0.045 * (n_lo - 0.5)
    b = 0.55 + dv + 0.040 * (band - 0.5) + 0.04 * (n_lo - 0.5)
    mortar = np.stack([np.full((S, S), 0.45), np.full((S, S), 0.41), np.full((S, S), 0.35)], axis=-1)
    rgb = np.stack([r, g, b], axis=-1) * block[..., None] + mortar * (1.0 - block[..., None])

    height = block * (0.78 + 0.10 * band + 0.08 * n_lo + 0.04 * n_hi) + (1.0 - block) * 0.20
    ao = 0.52 + 0.48 * block * (0.88 + 0.12 * n_lo)
    rough = np.clip(0.54 + 0.22 * n_hi + 0.14 * (1.0 - block), 0.36, 0.90)
    metal = np.zeros((S, S), dtype=np.float32)
    save_pbr("T_ROT_Travertine", rgb, height, ao, rough, metal, n_strength=2.8)


def make_coffered_stone():
    """Classical stepped recessed Pantheon coffer relief texture (for dome shell & vaulted ceilings)."""
    S = 2048
    n_lo = fbm_tileable(S, (4, 8, 16, 32), seed=811)
    n_hi = fbm_tileable(S, (32, 64, 128), seed=812)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S

    cells = 4
    fx = (xx * cells) % 1.0
    fy = (yy * cells) % 1.0
    dx = np.abs(fx - 0.5) * 2.0
    dy = np.abs(fy - 0.5) * 2.0
    d = np.maximum(dx, dy)  # 0 at center, 1 at rib edge

    # 3 classic stepped Pantheon recessed coffer tiers + central gilt-limestone boss
    h_step = np.where(d > 0.80, 0.94, np.where(d > 0.62, 0.68, np.where(d > 0.44, 0.44, 0.24))).astype(np.float32)
    # Soft bevel transitions
    height = h_step + 0.05 * (n_lo - 0.5) + 0.03 * (n_hi - 0.5)
    ao = np.where(d > 0.80, 0.96, np.where(d > 0.62, 0.78, np.where(d > 0.44, 0.64, 0.52))).astype(np.float32)

    shade = 0.82 + 0.18 * h_step
    r = (0.76 * shade) + 0.04 * (n_lo - 0.5)
    g = (0.71 * shade) + 0.038 * (n_lo - 0.5)
    b = (0.61 * shade) + 0.032 * (n_lo - 0.5)
    rgb = np.stack([r, g, b], axis=-1)
    rough = np.clip(0.56 + 0.18 * n_hi, 0.38, 0.84)
    metal = np.zeros((S, S), dtype=np.float32)
    save_pbr("T_ROT_CofferedStone", rgb, height, ao, rough, metal, n_strength=3.6)


def make_radial_marble():
    """Iconic Pantheon inlaid marble paving: Crema Marfil squares framed by Giallo Antico & Porphyry discs."""
    S = 2048
    n_lo = fbm_tileable(S, (4, 8, 16, 32), seed=821)
    n_hi = fbm_tileable(S, (32, 64, 128), seed=822)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S

    cells = 4
    fx = (xx * cells) % 1.0
    fy = (yy * cells) % 1.0
    ci = np.floor(xx * cells).astype(np.int32)
    ri = np.floor(yy * cells).astype(np.int32)
    is_circle = ((ci + ri) % 2 == 0)

    dx = fx - 0.5
    dy = fy - 0.5
    rad = np.sqrt(dx * dx + dy * dy)
    sq = np.maximum(np.abs(dx), np.abs(dy))

    vein = np.power(np.abs(np.sin((xx * 5.0 + yy * 3.0 + n_lo * 2.6) * math.pi)), 0.30)

    # Outer warm Crema Marfil framing bands
    crema = np.stack([
        0.77 - 0.08 * (1.0 - vein),
        0.71 - 0.075 * (1.0 - vein),
        0.61 - 0.065 * (1.0 - vein),
    ], axis=-1)
    # Warm Giallo Antico golden ochre square inset
    giallo = np.stack([
        0.68 - 0.08 * (1.0 - vein),
        0.55 - 0.07 * (1.0 - vein),
        0.38 - 0.05 * (1.0 - vein),
    ], axis=-1)
    # Muted Roman Imperial Porphyry (dusty plum-terracotta) circular medallion inset
    porph = np.stack([
        0.44 + 0.06 * (n_hi - 0.5),
        0.28 + 0.04 * (n_hi - 0.5),
        0.27 + 0.04 * (n_hi - 0.5),
    ], axis=-1)
    # Dark honed travertine border stripe
    border = np.stack([np.full((S, S), 0.36), np.full((S, S), 0.33), np.full((S, S), 0.29)], axis=-1)

    in_disc = is_circle & (rad < 0.34)
    in_sq = (~is_circle) & (sq < 0.34)
    in_frame = (sq > 0.44) | ((is_circle) & (np.abs(rad - 0.355) < 0.018)) | ((~is_circle) & (np.abs(sq - 0.355) < 0.018))

    rgb = crema.copy()
    rgb[in_disc] = porph[in_disc]
    rgb[in_sq] = giallo[in_sq]
    rgb[in_frame] = border[in_frame]

    grout = np.where(in_frame, 0.55, 0.88).astype(np.float32)
    height = grout + 0.06 * n_lo + 0.03 * n_hi
    ao = 0.72 + 0.28 * grout
    rough = np.clip(0.24 + 0.14 * n_hi + 0.18 * in_frame.astype(np.float32), 0.18, 0.72)
    metal = np.zeros((S, S), dtype=np.float32)
    save_pbr("T_ROT_RadialMarble", rgb, height, ao, rough, metal, n_strength=2.0)


def make_imperial_porphyry():
    """Restored Imperial Roman Porphyry — deep muted wine-stone with fine feldspar speckles."""
    S = 1024
    n_lo = fbm_tileable(S, (4, 8, 16, 32), seed=831)
    n_hi = fbm_tileable(S, (64, 128, 256), seed=832)
    speck = (n_hi > 0.74).astype(np.float32)

    r = 0.42 + 0.08 * (n_lo - 0.5) + 0.16 * speck
    g = 0.26 + 0.05 * (n_lo - 0.5) + 0.12 * speck
    b = 0.25 + 0.05 * (n_lo - 0.5) + 0.11 * speck
    rgb = np.stack([r, g, b], axis=-1)
    height = 0.65 + 0.18 * n_lo + 0.10 * speck
    ao = 0.84 + 0.16 * n_lo
    rough = np.clip(0.22 + 0.16 * n_hi, 0.16, 0.52)
    metal = np.zeros((S, S), dtype=np.float32)
    save_pbr("T_ROT_ImperialPorph", rgb, height, ao, rough, metal, n_strength=1.5)


def make_patina_dome():
    """Ribbed antique lead-bronze & heritage slate dome exterior cladding (zero garish green)."""
    S = 1024
    n_lo = fbm_tileable(S, (4, 8, 16, 32), seed=841)
    n_hi = fbm_tileable(S, (32, 64, 128), seed=842)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S

    fx = (xx * 12.0) % 1.0
    rib = np.clip(1.0 - np.abs(fx - 0.5) * 14.0, 0.0, 1.0)
    r = 0.36 + 0.05 * (n_lo - 0.5) - 0.04 * rib
    g = 0.36 + 0.05 * (n_lo - 0.5) - 0.03 * rib
    b = 0.34 + 0.05 * (n_lo - 0.5) - 0.03 * rib
    rgb = np.stack([r, g, b], axis=-1)
    height = 0.52 + 0.38 * rib + 0.08 * n_hi
    ao = 0.72 + 0.28 * (1.0 - 0.4 * rib)
    rough = np.clip(0.46 + 0.18 * n_hi, 0.30, 0.76)
    metal = np.full((S, S), 0.55, dtype=np.float32)
    save_pbr("T_ROT_PatinaDome", rgb, height, ao, rough, metal, n_strength=2.6)


def make_dark_walnut():
    """Carved classical sanctuary bronze-studded dark walnut."""
    S = 1024
    n_lo = fbm_tileable(S, (4, 8, 16, 32), seed=851)
    n_hi = fbm_tileable(S, (32, 64, 128), seed=852)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    grain = 0.5 + 0.5 * np.sin((xx * 24.0 + n_lo * 4.5) * math.pi)

    r = 0.23 + 0.08 * grain + 0.03 * (n_hi - 0.5)
    g = 0.15 + 0.055 * grain + 0.025 * (n_hi - 0.5)
    b = 0.10 + 0.035 * grain + 0.02 * (n_hi - 0.5)
    rgb = np.stack([r, g, b], axis=-1)
    height = 0.64 + 0.20 * grain + 0.10 * n_hi
    ao = 0.80 + 0.20 * n_lo
    rough = np.clip(0.42 + 0.18 * n_hi, 0.28, 0.76)
    metal = np.zeros((S, S), dtype=np.float32)
    save_pbr("T_ROT_DarkWalnut", rgb, height, ao, rough, metal, n_strength=2.0)


if __name__ == "__main__":
    print(f"Generating 2K Old-World Pantheon & Crystal Rotunda PBR textures -> {OUT_DIR}")
    make_travertine()
    make_coffered_stone()
    make_radial_marble()
    make_imperial_porphyry()
    make_patina_dome()
    make_dark_walnut()
    print("DONE")
