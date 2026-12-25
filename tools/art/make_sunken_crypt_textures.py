#!/usr/bin/env python3
"""Generate calibrated PBR texture sets for FIREBIRD — Sunken Cathedral Cloister & Catacomb Crypt (1786 / 1888).

Outputs to engine/Content/Firebird/RawArt/SunkenCrypt/:
  - T_SC_LutetianStone (weathered pale Parisian Lutetian ashlar limestone for the sunlit Gothic Cloister)
  - T_SC_CloisterSlate (damp Parisian courtyard flagstones with subtle weathered joint darkening)
  - T_SC_CryptBasalt   (dark wet catacomb slate-basalt masonry — deep atmospheric tone within True-Earth budget)
  - T_SC_OssuaryWall   (chiseled pale-ivory Parisian catacomb stacked stone & Gothic reliquary wall niches)
  - T_SC_FloodedMarble (reflective wet Nero Marquina black catacomb water-sheen floor)
  - T_SC_AgedTimber    (iron-banded aged dark oak cloister doors & crypt beams)
  - T_SC_PatinaRoof    (weathered Parisian slate-verdigris cloister & mansard roofing)
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "engine" / "Content" / "Firebird" / "RawArt" / "SunkenCrypt"
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 1024


def fbm_grid(h, w, octaves=(4, 8, 16, 32, 64), seed=1786):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    tot = 0.0
    yy = np.linspace(0, 1, h, endpoint=False, dtype=np.float32)
    xx = np.linspace(0, 1, w, endpoint=False, dtype=np.float32)
    for freq in octaves:
        grid = rng.random((freq, freq), dtype=np.float32)
        gy = yy * freq
        gx = xx * freq
        y0 = np.floor(gy).astype(np.int32) % freq
        x0 = np.floor(gx).astype(np.int32) % freq
        y1 = (y0 + 1) % freq
        x1 = (x0 + 1) % freq
        fy = gy - np.floor(gy)
        fx = gx - np.floor(gx)
        fy = fy * fy * (3.0 - 2.0 * fy)
        fx = fx * fx * (3.0 - 2.0 * fx)
        v00 = grid[y0[:, None], x0[None, :]]
        v10 = grid[y0[:, None], x1[None, :]]
        v01 = grid[y1[:, None], x0[None, :]]
        v11 = grid[y1[:, None], x1[None, :]]
        top = v00 * (1.0 - fx[None, :]) + v10 * fx[None, :]
        bot = v01 * (1.0 - fx[None, :]) + v11 * fx[None, :]
        acc += amp * (top * (1.0 - fy[:, None]) + bot * fy[:, None])
        tot += amp
        amp *= 0.5
    return acc / tot


def height_to_normal(height: np.ndarray, strength: float = 2.8) -> np.ndarray:
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    nx, ny, nz = -gx, -gy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([(nx * inv) * 0.5 + 0.5, (ny * inv) * 0.5 + 0.5, (nz * inv) * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_pbr(prefix: str, base_rgb: np.ndarray, height: np.ndarray, rough: np.ndarray, metal: np.ndarray, ao: np.ndarray, nrm_strength: float = 2.8):
    col = np.clip(base_rgb * 255.0, 0, 255).astype(np.uint8)
    nrm = height_to_normal(height, nrm_strength)
    orm = np.clip(np.stack([ao, rough, metal], axis=-1) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(col, "RGB").save(OUT / f"{prefix}_BaseColor.png", optimize=True)
    Image.fromarray(nrm, "RGB").save(OUT / f"{prefix}_Normal.png", optimize=True)
    Image.fromarray(orm, "RGB").save(OUT / f"{prefix}_ORM.png", optimize=True)
    lum = float(np.mean(0.2126 * base_rgb[..., 0] + 0.7152 * base_rgb[..., 1] + 0.0722 * base_rgb[..., 2]))
    print(f"  wrote {prefix} (mean_lum={lum:.3f})")


def make_lutetian_stone():
    """Weathered Parisian Lutetian ashlar limestone for the sunlit Gothic Cloister."""
    h, w = SIZE, SIZE
    n_m = fbm_grid(h, w, (4, 8, 16), seed=17861)
    n_f = fbm_grid(h, w, (32, 64, 128), seed=17862)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    rows, cols = 8, 4
    r_idx = np.floor(v * rows).astype(np.int32)
    u_s = (u + (r_idx % 2) * (0.5 / cols)) % 1.0
    c_idx = np.floor(u_s * cols).astype(np.int32)
    fv, fu = (v * rows) % 1.0, (u_s * cols) % 1.0
    mortar = (fv < 0.036) | (fv > 0.964) | (fu < 0.020) | (fu > 0.980)
    bevel = np.clip(np.minimum(np.minimum(fv, 1.0 - fv) * 14.0, np.minimum(fu, 1.0 - fu) * 22.0), 0.0, 1.0)

    bh = ((r_idx * 41 + c_idx * 19) % 11) / 11.0
    tone = 0.89 + 0.12 * (bh - 0.5) + 0.12 * (n_m - 0.5) + 0.06 * (n_f - 0.5)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.67 * tone
    base[..., 1] = 0.62 * tone
    base[..., 2] = 0.54 * tone
    base[mortar] *= 0.60

    height = np.where(mortar, 0.14, 0.45 + 0.34 * bevel + 0.21 * n_f)
    rough = np.where(mortar, 0.94, np.clip(0.62 + 0.20 * n_m, 0.46, 0.90))
    ao = np.where(mortar, 0.48, np.clip(0.84 + 0.16 * bevel, 0.64, 1.0))
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_SC_LutetianStone", base, height, rough, metal, ao, nrm_strength=3.0)


def make_cloister_slate():
    """Damp Parisian cloister courtyard limestone & slate paving slabs."""
    h, w = SIZE, SIZE
    n_m = fbm_grid(h, w, (4, 8, 16), seed=17863)
    n_f = fbm_grid(h, w, (32, 64, 128), seed=17864)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    rows, cols = 6, 6
    r_idx = np.floor(v * rows).astype(np.int32)
    u_s = (u + (r_idx % 2) * (0.5 / cols)) % 1.0
    c_idx = np.floor(u_s * cols).astype(np.int32)
    fv, fu = (v * rows) % 1.0, (u_s * cols) % 1.0
    joint = (fv < 0.04) | (fv > 0.96) | (fu < 0.04) | (fu > 0.96)

    bh = ((r_idx * 23 + c_idx * 37) % 9) / 9.0
    tone = 0.86 + 0.16 * (bh - 0.5) + 0.12 * (n_m - 0.5) + 0.06 * (n_f - 0.5)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.44 * tone
    base[..., 1] = 0.43 * tone
    base[..., 2] = 0.40 * tone
    base[joint] *= 0.52

    height = np.where(joint, 0.14, 0.62 + 0.22 * n_f)
    rough = np.where(joint, 0.94, np.clip(0.46 + 0.26 * n_m, 0.30, 0.84))
    ao = np.where(joint, 0.46, 0.90)
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_SC_CloisterSlate", base, height, rough, metal, ao, nrm_strength=3.1)


def make_crypt_basalt():
    """Dark wet subterranean catacomb basalt-limestone blocks (deep moody tone, readable in candlelight)."""
    h, w = SIZE, SIZE
    n_m = fbm_grid(h, w, (4, 8, 16), seed=17865)
    n_f = fbm_grid(h, w, (32, 64, 128), seed=17866)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    rows, cols = 10, 5
    r_idx = np.floor(v * rows).astype(np.int32)
    u_s = (u + (r_idx % 2) * (0.5 / cols)) % 1.0
    c_idx = np.floor(u_s * cols).astype(np.int32)
    fv, fu = (v * rows) % 1.0, (u_s * cols) % 1.0
    mortar = (fv < 0.045) | (fv > 0.955) | (fu < 0.028) | (fu > 0.972)

    bh = ((r_idx * 17 + c_idx * 31) % 9) / 9.0
    tone = 0.84 + 0.20 * (bh - 0.5) + 0.18 * (n_m - 0.5) + 0.08 * (n_f - 0.5)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.24 * tone
    base[..., 1] = 0.23 * tone
    base[..., 2] = 0.22 * tone
    base[mortar] *= 0.55

    # Damp seepage streaks catch warm candlelight specularity!
    wet = (n_m > 0.56).astype(np.float32)
    height = np.where(mortar, 0.12, 0.56 + 0.26 * n_f)
    rough = np.where(mortar, 0.92, np.clip(0.58 - 0.26 * wet + 0.12 * n_f, 0.22, 0.84))
    ao = np.where(mortar, 0.44, 0.88)
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_SC_CryptBasalt", base, height, rough, metal, ao, nrm_strength=3.4)


def make_ossuary_wall():
    """Chiseled Parisian catacomb stacked pale-ivory stone & recessed reliquary ashlar niches."""
    h, w = SIZE, SIZE
    n_m = fbm_grid(h, w, (4, 8, 16), seed=17867)
    n_f = fbm_grid(h, w, (32, 64, 128), seed=17868)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    # Dense stacked narrow horizontal ivory limestone courses with dark recessed crypt band dividers
    rows, cols = 18, 8
    r_idx = np.floor(v * rows).astype(np.int32)
    u_s = (u + (r_idx % 2) * (0.5 / cols)) % 1.0
    c_idx = np.floor(u_s * cols).astype(np.int32)
    fv, fu = (v * rows) % 1.0, (u_s * cols) % 1.0
    gap = (fv < 0.14) | (fv > 0.86) | (fu < 0.08) | (fu > 0.92)
    divider = ((v > 0.45) & (v < 0.55)) | (v < 0.06) | (v > 0.94)

    bh = ((r_idx * 31 + c_idx * 53) % 13) / 13.0
    tone = 0.82 + 0.26 * (bh - 0.5) + 0.14 * (n_m - 0.5)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.56 * tone
    base[..., 1] = 0.51 * tone
    base[..., 2] = 0.42 * tone
    base[gap] = np.array([0.14, 0.13, 0.12], dtype=np.float32)
    base[divider] = np.array([0.26, 0.24, 0.22], dtype=np.float32) * (0.9 + 0.18 * n_f[divider, None])

    height = np.where(gap, 0.10, np.where(divider, 0.86, 0.64 + 0.18 * n_f))
    rough = np.where(gap, 0.95, np.clip(0.58 + 0.20 * n_m, 0.42, 0.88))
    ao = np.where(gap, 0.36, 0.90)
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_SC_OssuaryWall", base, height, rough, metal, ao, nrm_strength=3.6)


def make_flooded_marble():
    """Flooded dark Nero Marquina catacomb floor (low roughness wet sheen reflecting 1900K candles!)."""
    h, w = SIZE, SIZE
    n_v = fbm_grid(h, w, (4, 8, 16, 32), seed=17869)
    n_r = fbm_grid(h, w, (8, 16, 64), seed=17870)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    tu = (u * 4.0) % 1.0
    tv = (v * 4.0) % 1.0
    seam = (tu < 0.025) | (tu > 0.975) | (tv < 0.025) | (tv > 0.975)
    vein = np.exp(-np.power(np.sin((u * 6.0 + v * 5.0 + n_v * 3.8) * math.pi), 2.0) * 20.0)

    t = 0.84 + 0.22 * (n_v - 0.5)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = np.clip(0.16 * t + 0.28 * vein, 0.08, 0.60)
    base[..., 1] = np.clip(0.16 * t + 0.26 * vein, 0.08, 0.58)
    base[..., 2] = np.clip(0.17 * t + 0.23 * vein, 0.09, 0.56)
    base[seam] *= 0.58

    # Shallow standing water puddles -> glossy wet reflections across the floor!
    puddle = (n_r > 0.42).astype(np.float32)
    height = np.where(seam, 0.22, np.where(puddle > 0.5, 0.72, 0.62 + 0.08 * n_v))
    rough = np.where(seam, 0.82, np.clip(0.38 - 0.24 * puddle + 0.06 * n_v, 0.10, 0.48))
    ao = np.where(seam, 0.55, 0.96)
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_SC_FloodedMarble", base, height, rough, metal, ao, nrm_strength=1.8)


def make_aged_timber():
    """Iron-banded dark medieval oak cloister doors & crypt beams."""
    h, w = SIZE, SIZE
    n_g = fbm_grid(h, w, (4, 16, 64), seed=17871)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    plank = ((u * 6.0) % 1.0) < 0.04
    grain = np.sin((u * 42.0 + n_g * 5.0) * math.pi) * 0.5 + 0.5
    t = 0.80 + 0.26 * grain
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.22 * t
    base[..., 1] = 0.16 * t
    base[..., 2] = 0.11 * t
    base[plank] *= 0.48

    height = np.where(plank, 0.16, 0.55 + 0.16 * grain)
    rough = np.where(plank, 0.92, np.clip(0.58 + 0.18 * n_g, 0.42, 0.84))
    ao = np.where(plank, 0.48, 0.88)
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_SC_AgedTimber", base, height, rough, metal, ao, nrm_strength=2.6)


def make_patina_roof():
    """Weathered slate-verdigris Parisian cloister & cathedral roof tiles."""
    h, w = SIZE, SIZE
    n_m = fbm_grid(h, w, (4, 8, 16, 32), seed=17872)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    rows, cols = 12, 8
    r_idx = np.floor(v * rows).astype(np.int32)
    u_s = (u + (r_idx % 2) * (0.5 / cols)) % 1.0
    fv, fu = (v * rows) % 1.0, (u_s * cols) % 1.0
    lap = (fv < 0.08) | (fu < 0.04)

    t = 0.86 + 0.20 * (n_m - 0.5)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.24 * t
    base[..., 1] = 0.28 * t
    base[..., 2] = 0.27 * t
    base[lap] *= 0.72

    height = np.where(lap, 0.24, 0.62 + 0.14 * n_m)
    rough = np.clip(0.52 + 0.20 * n_m, 0.36, 0.78)
    ao = np.where(lap, 0.58, 0.90)
    metal = np.full((h, w), 0.32, dtype=np.float32)
    save_pbr("T_SC_PatinaRoof", base, height, rough, metal, ao, nrm_strength=2.5)


if __name__ == "__main__":
    print(f"Generating Sunken Cathedral Cloister & Catacomb Crypt PBR textures in {OUT} ...")
    make_lutetian_stone()
    make_cloister_slate()
    make_crypt_basalt()
    make_ossuary_wall()
    make_flooded_marble()
    make_aged_timber()
    make_patina_roof()
    print("DONE")
