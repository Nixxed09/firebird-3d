#!/usr/bin/env python3
"""
FIREBIRD — 1888 Barcelona Plaça Reial Props 2K PBR Textures
Generates serene, period-authentic 2K PBR textures for the Barcelona life & props kit:
  1. PalmFrond      — Muted Mediterranean Canary-palm pinnate leaf fronds (zero neon green!)
  2. PalmBark       — Ringed fibrous Washingtonia/Canary palm trunk bark
  3. CatalanWalnut  — Dark oiled 1880s Catalan storefront & cafe walnut timber
  4. MarketAwning   — Warm cream & muted Catalan terracotta woven linen canopy stripes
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
SIZE = 1024  # crisp 1K for prop surfaces (fast build + ultra-clean detail)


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
    return (g00 * (1.0 - ux) + g10 * ux) * (1.0 - uy) + (g01 * (1.0 - ux) + g11 * ux) * uy


def fbm(size, freqs, weights, seed):
    out = np.zeros((size, size), dtype=np.float32)
    wsum = 0.0
    for i, (f, w) in enumerate(zip(freqs, weights)):
        out += w * tileable_noise(size, f, seed + i * 29)
        wsum += w
    return out / max(wsum, 1e-6)


def height_to_normal(h, strength=3.0):
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(h)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack([
        np.clip((nx * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8),
        np.clip((ny * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8),
        np.clip((nz * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)


def save_pbr(name, rgb, height, ao, rough, metal=None, norm_strength=2.8):
    if metal is None:
        metal = np.zeros_like(rough)
    Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, f"T_BCN_{name}_BaseColor.png"))
    Image.fromarray(height_to_normal(height, strength=norm_strength), "RGB").save(
        os.path.join(OUT_DIR, f"T_BCN_{name}_Normal.png"))
    orm = np.stack([
        np.clip(ao * 255.0, 0, 255).astype(np.uint8),
        np.clip(rough * 255.0, 0, 255).astype(np.uint8),
        np.clip(metal * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    Image.fromarray(orm, "RGB").save(os.path.join(OUT_DIR, f"T_BCN_{name}_ORM.png"))
    print(f"  saved T_BCN_{name}_* ({SIZE}x{SIZE})")


def make_palm_frond():
    n = fbm(SIZE, [8, 24, 64], [0.5, 0.3, 0.2], seed=1101)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    # Subtle ribbed palm leaflet striations (muted sun-baked Mediterranean olive-sage green!)
    ribs = 0.5 + 0.5 * np.sin((xx * 42.0 + yy * 14.0) * math.pi * 2.0)
    h = ribs * 0.55 + n * 0.45
    r = 0.24 + ribs * 0.05 + (n - 0.5) * 0.06
    g = 0.34 + ribs * 0.07 + (n - 0.5) * 0.07
    b = 0.19 + ribs * 0.03 + (n - 0.5) * 0.04
    rgb = np.stack([r, g, b], axis=-1)
    save_pbr("PalmFrond", rgb, h, 0.78 + 0.22 * ribs, 0.54 + (n - 0.5) * 0.12, norm_strength=2.4)


def make_palm_bark():
    n = fbm(SIZE, [8, 24, 64, 128], [0.4, 0.3, 0.2, 0.1], seed=1201)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    # Horizontal ringed leaf-scar diamond scales classic to Plaça Reial palms
    ring = 0.5 + 0.5 * np.sin((yy * 28.0 + 0.12 * np.sin(xx * 24.0 * math.pi)) * math.pi * 2.0)
    h = ring * 0.62 + n * 0.38
    r = 0.41 + ring * 0.08 + (n - 0.5) * 0.07
    g = 0.34 + ring * 0.06 + (n - 0.5) * 0.06
    b = 0.26 + ring * 0.05 + (n - 0.5) * 0.05
    rgb = np.stack([r, g, b], axis=-1)
    save_pbr("PalmBark", rgb, h, 0.66 + 0.34 * ring, 0.84 + (n - 0.5) * 0.08, norm_strength=4.0)


def make_catalan_walnut():
    n = fbm(SIZE, [4, 16, 48, 96], [0.45, 0.30, 0.15, 0.10], seed=1301)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    grain = 0.5 + 0.5 * np.sin((xx * 34.0 + n * 4.5) * math.pi * 2.0)
    h = grain * 0.45 + n * 0.55
    r = 0.24 + grain * 0.05 + (n - 0.5) * 0.04
    g = 0.16 + grain * 0.04 + (n - 0.5) * 0.03
    b = 0.10 + grain * 0.02 + (n - 0.5) * 0.02
    rgb = np.stack([r, g, b], axis=-1)
    save_pbr("CatalanWalnut", rgb, h, 0.82 + 0.18 * grain, 0.52 + (n - 0.5) * 0.12, norm_strength=2.2)


def make_market_awning():
    n = fbm(SIZE, [16, 48, 128], [0.45, 0.35, 0.20], seed=1401)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    # Subtle woven linen crosshatch + calm 4-stripe warm ivory & muted Catalan terracotta
    weave = 0.5 + 0.25 * np.sin(xx * 240.0 * math.pi) + 0.25 * np.sin(yy * 240.0 * math.pi)
    stripe = ((np.floor(xx * 8.0) % 2) == 0).astype(np.float32)
    ivory = np.array([0.88, 0.83, 0.72], dtype=np.float32)
    terra = np.array([0.62, 0.31, 0.21], dtype=np.float32)
    rgb = ivory * stripe[..., None] + terra * (1.0 - stripe[..., None])
    rgb = rgb * (0.92 + 0.08 * weave[..., None] + (n[..., None] - 0.5) * 0.06)
    h = weave * 0.5 + n * 0.5
    save_pbr("MarketAwning", rgb, h, 0.88 + 0.12 * weave, 0.86 + (n - 0.5) * 0.06, norm_strength=1.6)


if __name__ == "__main__":
    print("Forging 1888 Barcelona Props PBR Textures...")
    make_palm_frond()
    make_palm_bark()
    make_catalan_walnut()
    make_market_awning()
    print("PROPS_TEX_DONE")
