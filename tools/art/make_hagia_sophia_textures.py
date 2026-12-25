#!/usr/bin/env python3
"""Generate calibrated PBR texture sets for FIREBIRD — Byzantine Hagia Sophia Pendentive Basilica (537 AD / 1888).

Outputs to engine/Content/Firebird/RawArt/HagiaSophia/:
  - T_HS_ByzantineBrick     (warm banded Constantinople rose-ochre brick & cream mortar ashlar courses)
  - T_HS_ProconnesianMarble (book-matched translucent grey-veined warm Marmara Proconnesian marble)
  - T_HS_GoldMosaic         (weathered 6th-century Byzantine gold-leaf glass tesserae mosaic with subtle relief)
  - T_HS_VerdAntique        (deep Thessalian serpentine green-veined imperial column marble — muted, never neon!)
  - T_HS_ImperialPorphyry   (royal Egyptian deep wine-plum speckled imperial porphyry marble)
  - T_HS_OmphalionFloor     (book-matched Proconnesian floor slabs with inlaid porphyry & gold-ochre geometric borders)
  - T_HS_LeadDomeRoof       (weathered pewter-slate Byzantine ribbed lead dome sheeting)

Every BaseColor stays strictly within the True-Earth Albedo Budget (checked by kit_compile.py --preflight).
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "engine" / "Content" / "Firebird" / "RawArt" / "HagiaSophia"
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 1024


def fbm_grid(h, w, octaves=(4, 8, 16, 32, 64), seed=537):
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


def height_to_normal(height: np.ndarray, strength: float = 2.6) -> np.ndarray:
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    nx, ny, nz = -gx, -gy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([(nx * inv) * 0.5 + 0.5, (ny * inv) * 0.5 + 0.5, (nz * inv) * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_pbr(prefix: str, base_rgb: np.ndarray, height: np.ndarray, rough: np.ndarray, metal: np.ndarray, ao: np.ndarray, nrm_strength: float = 2.6):
    col = np.clip(base_rgb * 255.0, 0, 255).astype(np.uint8)
    nrm = height_to_normal(height, nrm_strength)
    orm = np.clip(np.stack([ao, rough, metal], axis=-1) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(col, "RGB").save(OUT / f"{prefix}_BaseColor.png", optimize=True)
    Image.fromarray(nrm, "RGB").save(OUT / f"{prefix}_Normal.png", optimize=True)
    Image.fromarray(orm, "RGB").save(OUT / f"{prefix}_ORM.png", optimize=True)
    lum = float(np.mean(0.2126 * base_rgb[..., 0] + 0.7152 * base_rgb[..., 1] + 0.0722 * base_rgb[..., 2]))
    print(f"  wrote {prefix} (mean_lum={lum:.3f})")


def make_byzantine_brick():
    """Iconic Constantinople alternating warm terracotta-rose brick & limestone ashlar banding."""
    h, w = SIZE, SIZE
    n_m = fbm_grid(h, w, (4, 8, 16), seed=5371)
    n_f = fbm_grid(h, w, (32, 64, 128), seed=5372)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    rows, cols = 12, 4
    r_idx = np.floor(v * rows).astype(np.int32)
    u_s = (u + (r_idx % 2) * (0.5 / cols)) % 1.0
    c_idx = np.floor(u_s * cols).astype(np.int32)
    fv = (v * rows) % 1.0
    fu = (u_s * cols) % 1.0
    mortar = (fv < 0.06) | (fv > 0.94) | (fu < 0.022) | (fu > 0.978)

    # Classic Byzantine opus mixtum: 2 courses of warm rose-terracotta plaster/brick alternating with 2 courses of cream ashlar
    is_stone_band = ((r_idx // 2) % 2) == 0
    bh = ((r_idx * 29 + c_idx * 13) % 9) / 9.0
    tone = 0.90 + 0.12 * (bh - 0.5) + 0.10 * (n_m - 0.5) + 0.06 * (n_f - 0.5)

    base = np.zeros((h, w, 3), dtype=np.float32)
    # Warm sun-baked terracotta-rose Byzantine facade stucco/brick
    base[..., 0] = 0.67 * tone
    base[..., 1] = 0.50 * tone
    base[..., 2] = 0.38 * tone
    # Warm cream Constantinople limestone bands
    base[is_stone_band, 0] = 0.72 * tone[is_stone_band]
    base[is_stone_band, 1] = 0.65 * tone[is_stone_band]
    base[is_stone_band, 2] = 0.54 * tone[is_stone_band]
    base[mortar] *= 0.72

    height = np.where(mortar, 0.18, 0.56 + 0.24 * n_f)
    rough = np.where(mortar, 0.92, np.clip(0.64 + 0.18 * n_m, 0.48, 0.88))
    ao = np.where(mortar, 0.56, 0.90)
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_HS_ByzantineBrick", base, height, rough, metal, ao, nrm_strength=2.9)


def make_proconnesian_marble():
    """Book-matched Proconnesian Marmara marble revetment panels with warm cream & soft silver-grey waves."""
    h, w = SIZE, SIZE
    n_v = fbm_grid(h, w, (4, 8, 16, 32), seed=5373)
    n_f = fbm_grid(h, w, (32, 64, 128), seed=5374)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    # Book-matched symmetry across panel centerlines!
    bu = np.abs(((u * 2.0) % 1.0) - 0.5) * 2.0
    bv = np.abs(((v * 2.0) % 1.0) - 0.5) * 2.0
    seam = (bu > 0.97) | (bv > 0.97)

    wave = np.sin((bv * 8.0 + bu * 3.5 + n_v * 3.2) * math.pi) * 0.5 + 0.5
    vein = np.power(wave, 2.4)

    base = np.zeros((h, w, 3), dtype=np.float32)
    t = 0.88 + 0.12 * (1.0 - vein * 0.55) + 0.05 * (n_f - 0.5)
    base[..., 0] = 0.73 * t - 0.11 * vein
    base[..., 1] = 0.68 * t - 0.09 * vein
    base[..., 2] = 0.61 * t - 0.06 * vein
    base[seam] *= 0.62

    height = np.where(seam, 0.20, 0.66 + 0.08 * n_f)
    rough = np.where(seam, 0.86, np.clip(0.28 + 0.16 * n_v, 0.22, 0.52))
    ao = np.where(seam, 0.60, 0.95)
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_HS_ProconnesianMarble", base, height, rough, metal, ao, nrm_strength=2.2)


def make_gold_mosaic():
    """6th-century Byzantine hand-set gold-leaf glass tesserae mosaic with subtle geometric border ribbons."""
    h, w = SIZE, SIZE
    n_m = fbm_grid(h, w, (4, 8, 16), seed=5375)
    n_t = fbm_grid(h, w, (32, 64, 128), seed=5376)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    # Fine hand-set tesserae tiles (64x64 grid)
    tx = np.floor(u * 64.0).astype(np.int32)
    ty = np.floor(v * 64.0).astype(np.int32)
    fu = (u * 64.0) % 1.0
    fv = (v * 64.0) % 1.0
    grout = (fu < 0.10) | (fv < 0.10)

    # Geometric Byzantine crimson-and-lapis border ribbons at top & bottom of every mosaic band
    border = ((v > 0.04) & (v < 0.11)) | ((v > 0.89) & (v < 0.96))
    diamond = border & (((tx + ty) % 3) == 0)

    tile_jitter = (((tx * 73 + ty * 137) % 17) / 17.0 - 0.5) * 0.18
    shimmer = np.clip(0.86 + tile_jitter + 0.14 * (n_m - 0.5), 0.62, 1.08)

    base = np.zeros((h, w, 3), dtype=np.float32)
    # Aged warm Byzantine gold tesserae
    base[..., 0] = 0.72 * shimmer
    base[..., 1] = 0.55 * shimmer
    base[..., 2] = 0.24 * shimmer

    # Deep imperial crimson & muted lapis border accents
    base[border, 0] = 0.34 * shimmer[border]
    base[border, 1] = 0.14 * shimmer[border]
    base[border, 2] = 0.13 * shimmer[border]
    base[diamond, 0] = 0.68 * shimmer[diamond]
    base[diamond, 1] = 0.54 * shimmer[diamond]
    base[diamond, 2] = 0.24 * shimmer[diamond]

    base[grout] *= 0.48

    height = np.where(grout, 0.20, 0.62 + 0.22 * (0.5 + tile_jitter))
    rough = np.where(grout, 0.90, np.clip(0.28 + 0.18 * np.abs(tile_jitter) + 0.12 * n_t, 0.22, 0.56))
    ao = np.where(grout, 0.52, 0.92)
    metal = np.where(grout | border, 0.08, 0.74).astype(np.float32)
    save_pbr("T_HS_GoldMosaic", base, height, rough, metal, ao, nrm_strength=2.8)


def make_verd_antique():
    """Thessalian Verd Antique monolithic column marble (deep muted bronze-forest-slate with white calcite veins)."""
    h, w = SIZE, SIZE
    n_v = fbm_grid(h, w, (4, 8, 16, 32), seed=5377)
    n_f = fbm_grid(h, w, (32, 64, 128), seed=5378)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    calcite = np.exp(-np.power(np.sin((u * 5.0 + v * 9.0 + n_v * 4.2) * math.pi), 2.0) * 18.0)
    t = 0.85 + 0.22 * (n_v - 0.5) + 0.10 * (n_f - 0.5)

    # Strictly desaturated antique olive-slate green (zero garish neon!)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = np.clip(0.19 * t + 0.36 * calcite, 0.08, 0.72)
    base[..., 1] = np.clip(0.25 * t + 0.35 * calcite, 0.10, 0.72)
    base[..., 2] = np.clip(0.21 * t + 0.32 * calcite, 0.09, 0.70)

    height = 0.55 + 0.15 * n_f + 0.10 * calcite
    rough = np.clip(0.24 + 0.16 * n_v, 0.18, 0.46)
    ao = np.full((h, w), 0.94, dtype=np.float32)
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_HS_VerdAntique", base, height, rough, metal, ao, nrm_strength=1.8)


def make_imperial_porphyry():
    """Royal Egyptian Imperial Porphyry (deep wine-plum-oxblood with warm quartz micro-speckles)."""
    h, w = SIZE, SIZE
    n_m = fbm_grid(h, w, (4, 8, 16), seed=5379)
    n_s = fbm_grid(h, w, (64, 128), seed=5380)
    speck = (n_s > 0.72).astype(np.float32)
    t = 0.88 + 0.18 * (n_m - 0.5)

    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = np.clip(0.32 * t + 0.20 * speck, 0.12, 0.65)
    base[..., 1] = np.clip(0.17 * t + 0.16 * speck, 0.07, 0.55)
    base[..., 2] = np.clip(0.19 * t + 0.14 * speck, 0.08, 0.52)

    height = 0.56 + 0.16 * n_s
    rough = np.clip(0.26 + 0.16 * n_m, 0.20, 0.48)
    ao = np.full((h, w), 0.94, dtype=np.float32)
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_HS_ImperialPorphyry", base, height, rough, metal, ao, nrm_strength=1.8)


def make_omphalion_floor():
    """Grand Proconnesian nave marble pavement inlaid with Porphyry & Verd Antique geometric runner bands."""
    h, w = SIZE, SIZE
    n_v = fbm_grid(h, w, (4, 8, 16, 32), seed=5381)
    n_f = fbm_grid(h, w, (32, 64, 128), seed=5382)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    tu = (u * 2.0) % 1.0 - 0.5
    tv = (v * 2.0) % 1.0 - 0.5
    au, av = np.abs(tu), np.abs(tv)
    grout = (au > 0.486) | (av > 0.486) | (np.abs(au - 0.38) < 0.01) | (np.abs(av - 0.38) < 0.01)
    border_band = ((au > 0.38) | (av > 0.38)) & (~grout)
    corner_sq = (au > 0.38) & (av > 0.38) & (~grout)

    vein = np.power(np.sin((u * 7.0 + v * 5.0 + n_v * 3.0) * math.pi) * 0.5 + 0.5, 2.2)
    t = 0.88 + 0.14 * (1.0 - vein * 0.4) + 0.05 * (n_f - 0.5)

    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.66 * t
    base[..., 1] = 0.61 * t
    base[..., 2] = 0.54 * t
    # Deep porphyry border runners
    base[border_band, 0] = 0.33 * (0.90 + 0.14 * n_v[border_band])
    base[border_band, 1] = 0.19 * (0.90 + 0.14 * n_v[border_band])
    base[border_band, 2] = 0.18 * (0.90 + 0.14 * n_v[border_band])
    # Warm gold-ochre corner inlays
    base[corner_sq, 0] = 0.65 * (0.92 + 0.12 * n_f[corner_sq])
    base[corner_sq, 1] = 0.51 * (0.92 + 0.12 * n_f[corner_sq])
    base[corner_sq, 2] = 0.28 * (0.92 + 0.12 * n_f[corner_sq])
    base[grout] = np.array([0.24, 0.22, 0.20], dtype=np.float32)

    height = np.where(grout, 0.22, 0.66 + 0.08 * n_f)
    rough = np.where(grout, 0.88, np.clip(0.30 + 0.14 * n_v, 0.22, 0.52))
    ao = np.where(grout, 0.60, 0.94)
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_HS_OmphalionFloor", base, height, rough, metal, ao, nrm_strength=2.0)


def make_lead_dome_roof():
    """Weathered Byzantine ribbed lead dome sheeting (warm pewter-charcoal-slate)."""
    h, w = SIZE, SIZE
    n_m = fbm_grid(h, w, (4, 8, 16, 32), seed=5383)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / w
    rib = ((u * 12.0) % 1.0) < 0.09
    t = 0.85 + 0.24 * (n_m - 0.5)

    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.30 * t
    base[..., 1] = 0.31 * t
    base[..., 2] = 0.32 * t
    base[rib] *= 1.14

    height = np.where(rib, 0.82, 0.45 + 0.14 * n_m)
    rough = np.where(rib, 0.46, np.clip(0.56 + 0.18 * n_m, 0.42, 0.78))
    ao = np.where(rib, 0.96, 0.84)
    metal = np.full((h, w), 0.62, dtype=np.float32)
    save_pbr("T_HS_LeadDomeRoof", base, height, rough, metal, ao, nrm_strength=2.6)


if __name__ == "__main__":
    print(f"Generating Byzantine Hagia Sophia Pendentive Basilica PBR textures in {OUT} ...")
    make_byzantine_brick()
    make_proconnesian_marble()
    make_gold_mosaic()
    make_verd_antique()
    make_imperial_porphyry()
    make_omphalion_floor()
    make_lead_dome_roof()
    print("DONE")
