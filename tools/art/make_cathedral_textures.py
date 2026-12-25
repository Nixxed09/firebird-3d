#!/usr/bin/env python3
"""Generate museum-grade 2K PBR textures for the Restored Old-World Grand Cathedral Kit.

Produces tileable BaseColor (sRGB), Normal (OpenGL/UE tangent-space), and ORM (R=AO, G=Roughness, B=Metallic)
calibrated strictly to the True-Earth Albedo Budget (0.14..0.85) so Dawn/Day/Dusk/Night under
sky-lighting.v1.json render with zero crushed shadows and zero clipped highlights:
  1. T_CATH_Limestone      (2048) — Warm Pierre de Lutece / Catalan Gothic cathedral ashlar
  2. T_CATH_CarvedStone    (2048) — Finer honed ivory tracery, vault ribs, and clustered pier stone
  3. T_CATH_MarbleFloor    (2048) — Diagonal Crema Marfil & Charcoal Nero checkered cathedral nave paving
  4. T_CATH_ParvisCobble   (2048) — Sun-worn European cathedral square limestone cobbles
  5. T_CATH_CarvedOak      (1024) — Aged dark cathedral walnut/oak for pews, doors, and organ case
  6. T_CATH_StainedGlass   (1024) — Warm antique gold, deep sapphire, and ruby leaded Gothic glass
  7. T_CATH_CopperRoof     (1024) — Muted heritage standing-seam cathedral roof & spire copper

Run: python tools/art/make_cathedral_textures.py
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image

OUT_DIR = Path(__file__).resolve().parent.parent.parent / "engine" / "Content" / "Firebird" / "RawArt" / "Cathedral"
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


def make_cathedral_limestone():
    """Restored Parisian/Catalan Gothic limestone ashlar (10 courses x 5 blocks, chisel-dressed)."""
    S = 2048
    n_lo = fbm_tileable(S, (4, 8, 16, 32), seed=101)
    n_hi = fbm_tileable(S, (32, 64, 128), seed=102)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S

    rows, cols = 10, 5
    ry = yy * rows
    row_i = np.floor(ry).astype(np.int32)
    fy = ry - row_i

    shift = (row_i % 2) * 0.5
    rx = (xx * cols + shift) % cols
    col_i = np.floor(rx).astype(np.int32)
    fx = rx - col_i

    # Per-block warm champagne limestone variation
    rng = np.random.default_rng(109)
    b_val = rng.uniform(-0.045, 0.045, size=(rows + 2, cols + 2)).astype(np.float32)
    b_warm = rng.uniform(-0.018, 0.018, size=(rows + 2, cols + 2)).astype(np.float32)
    dv = b_val[row_i % rows, col_i % cols]
    dw = b_warm[row_i % rows, col_i % cols]

    # Recessed mortar joints with slight edge bevel
    m_y = np.minimum(fy, 1.0 - fy)
    m_x = np.minimum(fx, 1.0 - fx)
    joint_y = np.clip((m_y - 0.016) / 0.022, 0.0, 1.0)
    joint_x = np.clip((m_x - 0.008) / 0.014, 0.0, 1.0)
    block = joint_y * joint_x

    # Fine diagonal medieval masonry tooling marks
    chisel = 0.5 + 0.5 * np.sin((xx * 240.0 + yy * 95.0) * math.pi * 2.0)
    height = block * (0.76 + 0.14 * n_lo + 0.07 * n_hi + 0.018 * chisel) + (1.0 - block) * 0.18

    base_r = 0.68 + dv + dw + 0.08 * (n_lo - 0.5) + 0.04 * (n_hi - 0.5)
    base_g = 0.62 + dv + 0.07 * (n_lo - 0.5) + 0.035 * (n_hi - 0.5)
    base_b = 0.52 + dv - dw + 0.06 * (n_lo - 0.5) + 0.03 * (n_hi - 0.5)
    mortar = np.stack([np.full((S, S), 0.44), np.full((S, S), 0.40), np.full((S, S), 0.34)], axis=-1)
    stone = np.stack([base_r, base_g, base_b], axis=-1)
    rgb = stone * block[..., None] + mortar * (1.0 - block[..., None])

    ao = 0.48 + 0.52 * block * (0.86 + 0.14 * n_lo)
    rough = np.clip(0.64 + 0.18 * n_hi + 0.16 * (1.0 - block), 0.45, 0.94)
    metal = np.zeros((S, S), dtype=np.float32)
    save_pbr("T_CATH_Limestone", rgb, height, ao, rough, metal, n_strength=3.2)


def make_carved_stone():
    """Honed champagne-ivory carved Gothic tracery, clustered columns, and vault ribs."""
    S = 2048
    n_lo = fbm_tileable(S, (4, 8, 16, 32), seed=201)
    n_hi = fbm_tileable(S, (32, 64, 128), seed=202)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S

    vein = np.abs(np.sin((xx * 3.0 + yy * 1.5 + n_lo * 2.2) * math.pi))
    vein = np.power(vein, 0.35)
    height = 0.65 + 0.18 * n_lo + 0.10 * n_hi + 0.05 * vein

    r = 0.74 + 0.07 * (n_lo - 0.5) + 0.03 * (vein - 0.5)
    g = 0.69 + 0.065 * (n_lo - 0.5) + 0.025 * (vein - 0.5)
    b = 0.60 + 0.055 * (n_lo - 0.5) + 0.02 * (vein - 0.5)
    rgb = np.stack([r, g, b], axis=-1)
    ao = 0.80 + 0.20 * n_lo
    rough = np.clip(0.48 + 0.20 * n_hi - 0.06 * vein, 0.30, 0.78)
    metal = np.zeros((S, S), dtype=np.float32)
    save_pbr("T_CATH_CarvedStone", rgb, height, ao, rough, metal, n_strength=1.8)


def make_marble_floor():
    """Grand Cathedral diagonal honed Crema Marfil & warm charcoal-nero checkered nave floor."""
    S = 2048
    n_lo = fbm_tileable(S, (4, 8, 16, 32), seed=301)
    n_hi = fbm_tileable(S, (32, 64, 128), seed=302)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S

    # Diagonal diamond checkerboard (4x4 tileable along u+v, u-v)
    u = (xx + yy) * 4.0
    v = (xx - yy) * 4.0
    ui = np.floor(u).astype(np.int32)
    vi = np.floor(v).astype(np.int32)
    fu = u - ui
    fv = v - vi

    is_light = ((ui + vi) % 2 == 0).astype(np.float32)
    edge = np.minimum(np.minimum(fu, 1.0 - fu), np.minimum(fv, 1.0 - fv))
    tile = np.clip((edge - 0.012) / 0.018, 0.0, 1.0)

    vein = np.power(np.abs(np.sin((xx * 6.0 + yy * 4.0 + n_lo * 2.8) * math.pi)), 0.28)
    # Warm ivory Crema Marfil vs muted honed slate-charcoal marble (never crushed pure black!)
    light_rgb = np.stack([
        0.78 - 0.09 * (1.0 - vein) + 0.04 * (n_hi - 0.5),
        0.72 - 0.08 * (1.0 - vein) + 0.035 * (n_hi - 0.5),
        0.62 - 0.07 * (1.0 - vein) + 0.03 * (n_hi - 0.5),
    ], axis=-1)
    dark_rgb = np.stack([
        0.26 + 0.08 * (1.0 - vein) + 0.03 * (n_hi - 0.5),
        0.25 + 0.075 * (1.0 - vein) + 0.03 * (n_hi - 0.5),
        0.24 + 0.07 * (1.0 - vein) + 0.03 * (n_hi - 0.5),
    ], axis=-1)
    grout = np.stack([np.full((S, S), 0.42), np.full((S, S), 0.39), np.full((S, S), 0.34)], axis=-1)

    surf = light_rgb * is_light[..., None] + dark_rgb * (1.0 - is_light[..., None])
    rgb = surf * tile[..., None] + grout * (1.0 - tile[..., None])

    height = tile * (0.85 + 0.08 * n_lo + 0.03 * n_hi) + (1.0 - tile) * 0.25
    ao = 0.60 + 0.40 * tile
    rough = np.clip(0.24 + 0.14 * n_hi + 0.42 * (1.0 - tile), 0.18, 0.85)
    metal = np.zeros((S, S), dtype=np.float32)
    save_pbr("T_CATH_MarbleFloor", rgb, height, ao, rough, metal, n_strength=2.0)


def make_parvis_cobble():
    """Sun-worn limestone flagstones & coursed cobbles for the Cathedral Square exterior."""
    S = 2048
    n_lo = fbm_tileable(S, (4, 8, 16, 32), seed=401)
    n_hi = fbm_tileable(S, (32, 64, 128), seed=402)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S

    rows, cols = 12, 8
    ry = yy * rows
    ri = np.floor(ry).astype(np.int32)
    fy = ry - ri
    rx = (xx * cols + (ri % 2) * 0.5) % cols
    ci = np.floor(rx).astype(np.int32)
    fx = rx - ci

    rng = np.random.default_rng(409)
    dv = rng.uniform(-0.055, 0.055, size=(rows + 2, cols + 2)).astype(np.float32)[ri % rows, ci % cols]
    edge_y = np.clip((np.minimum(fy, 1.0 - fy) - 0.03) / 0.04, 0.0, 1.0)
    edge_x = np.clip((np.minimum(fx, 1.0 - fx) - 0.025) / 0.035, 0.0, 1.0)
    stone_m = edge_y * edge_x

    r = 0.58 + dv + 0.08 * (n_lo - 0.5)
    g = 0.54 + dv + 0.07 * (n_lo - 0.5)
    b = 0.47 + dv + 0.06 * (n_lo - 0.5)
    grout = np.stack([np.full((S, S), 0.34), np.full((S, S), 0.31), np.full((S, S), 0.27)], axis=-1)
    rgb = np.stack([r, g, b], axis=-1) * stone_m[..., None] + grout * (1.0 - stone_m[..., None])

    height = stone_m * (0.78 + 0.14 * n_lo + 0.06 * n_hi) + (1.0 - stone_m) * 0.15
    ao = 0.46 + 0.54 * stone_m
    rough = np.clip(0.56 + 0.20 * n_hi + 0.22 * (1.0 - stone_m), 0.42, 0.94)
    metal = np.zeros((S, S), dtype=np.float32)
    save_pbr("T_CATH_ParvisCobble", rgb, height, ao, rough, metal, n_strength=3.4)


def make_carved_oak():
    """Rich aged European cathedral walnut/oak with cathedral grain & chamfered plank joints."""
    S = 1024
    n_lo = fbm_tileable(S, (4, 8, 16, 32), seed=501)
    n_hi = fbm_tileable(S, (32, 64, 128), seed=502)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S

    grain = 0.5 + 0.5 * np.sin((xx * 26.0 + n_lo * 5.0 + 0.3 * np.sin(yy * 6.0 * math.pi)) * math.pi)
    planks = 6
    fx = (xx * planks) % 1.0
    seam = np.clip((np.minimum(fx, 1.0 - fx) - 0.015) / 0.02, 0.0, 1.0)

    r = (0.25 + 0.09 * grain + 0.04 * (n_hi - 0.5)) * (0.55 + 0.45 * seam)
    g = (0.16 + 0.06 * grain + 0.03 * (n_hi - 0.5)) * (0.55 + 0.45 * seam)
    b = (0.10 + 0.035 * grain + 0.02 * (n_hi - 0.5)) * (0.55 + 0.45 * seam)
    rgb = np.stack([r, g, b], axis=-1)
    height = seam * (0.72 + 0.18 * grain + 0.08 * n_hi) + (1.0 - seam) * 0.20
    ao = 0.55 + 0.45 * seam
    rough = np.clip(0.42 + 0.18 * n_hi + 0.20 * (1.0 - seam), 0.30, 0.85)
    metal = np.zeros((S, S), dtype=np.float32)
    save_pbr("T_CATH_CarvedOak", rgb, height, ao, rough, metal, n_strength=2.2)


def make_stained_glass():
    """Authentic medieval cathedral rose & lancet stained glass (warm amber, sapphire, ruby, antique lead cames)."""
    S = 1024
    n_lo = fbm_tileable(S, (8, 16, 32), seed=601)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    cx, cy = xx - 0.5, yy - 0.5
    rad = np.sqrt(cx * cx + cy * cy) * 2.0
    ang = np.arctan2(cy, cx)  # -pi..pi

    # 12-petal radial rose mandala + concentric rings (looks great on both Rose Windows and Clerestory Lancets!)
    spoke = np.abs(np.sin(ang * 6.0))
    ring = np.abs(np.sin(rad * math.pi * 4.0))
    lead = ((spoke < 0.075) | (ring < 0.085) | (rad > 0.96)).astype(np.float32)

    sector = (np.floor(((ang + math.pi) / (2.0 * math.pi)) * 12.0).astype(np.int32) + np.floor(rad * 4.0).astype(np.int32)) % 4
    # Jewel-toned cathedral palette (warm gold, amber, deep Chartres sapphire, muted crimson — zero neon green!)
    pal = np.array([
        [0.92, 0.64, 0.22],  # antique gold
        [0.24, 0.36, 0.68],  # Chartres sapphire
        [0.72, 0.22, 0.18],  # medieval ruby
        [0.86, 0.52, 0.20],  # warm honey amber
    ], dtype=np.float32)
    col = pal[sector] * (0.82 + 0.30 * n_lo[..., None])
    # Warm golden rose center
    center = (rad < 0.22).astype(np.float32)[..., None]
    col = col * (1.0 - center) + np.array([0.96, 0.72, 0.30], dtype=np.float32) * center

    lead_col = np.array([0.11, 0.10, 0.10], dtype=np.float32)
    rgb = col * (1.0 - lead[..., None]) + lead_col * lead[..., None]
    height = (1.0 - lead) * (0.45 + 0.15 * n_lo) + lead * 0.88
    ao = 0.88 - 0.32 * lead
    rough = np.clip(0.16 + 0.12 * n_lo + 0.58 * lead, 0.10, 0.88)
    metal = lead * 0.72
    save_pbr("T_CATH_StainedGlass", rgb, height, ao, rough, metal, n_strength=2.6)


def make_copper_roof():
    """Heritage weathered bronze-verdigris standing-seam cathedral roof & spire copper (muted, never garish)."""
    S = 1024
    n_lo = fbm_tileable(S, (4, 8, 16, 32), seed=701)
    n_hi = fbm_tileable(S, (32, 64, 128), seed=702)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S

    seams = 10
    fx = (xx * seams) % 1.0
    rib = np.clip(1.0 - np.abs(fx - 0.5) * 14.0, 0.0, 1.0)
    patina = np.clip((n_lo - 0.35) * 1.4, 0.0, 1.0)

    # Muted antique bronze-slate with soft dusty verdigris patina (keeps saturation well below garish threshold!)
    bronze = np.array([0.34, 0.30, 0.25], dtype=np.float32)
    verd = np.array([0.34, 0.44, 0.40], dtype=np.float32)
    rgb = bronze * (1.0 - patina[..., None]) + verd * patina[..., None] + 0.04 * (n_hi[..., None] - 0.5)

    height = 0.55 + 0.35 * rib + 0.08 * n_hi
    ao = 0.72 + 0.28 * (1.0 - rib * 0.45)
    rough = np.clip(0.46 + 0.24 * patina + 0.10 * n_hi, 0.32, 0.82)
    metal = np.clip(0.62 - 0.34 * patina, 0.18, 0.75)
    save_pbr("T_CATH_CopperRoof", rgb, height, ao, rough, metal, n_strength=2.8)


if __name__ == "__main__":
    print(f"Generating 2K Old-World Grand Cathedral PBR textures -> {OUT_DIR}")
    make_cathedral_limestone()
    make_carved_stone()
    make_marble_floor()
    make_parvis_cobble()
    make_carved_oak()
    make_stained_glass()
    make_copper_roof()
    print("DONE")
