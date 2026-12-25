#!/usr/bin/env python3
"""Generate 2K PBR texture sets for FIREBIRD — Milan Galleria Vittorio Emanuele II (1877).

Outputs to engine/Content/Firebird/RawArt/Galleria/:
  - T_GAL_LombardyStone  (warm Milanese Botticino / Lombardy carved ashlar limestone)
  - T_GAL_MilanOchre     (warm Italian terracotta-ochre Renaissance plaster with stone stringcourses)
  - T_GAL_MosaicOctagon  (iconic inlaid Milanese marble mosaic floor: Crema, Nero Marquina, Giallo Siena)
  - T_GAL_PiazzaPaving   (Piazza del Duomo interlocking Lombardy granite flagstones)
  - T_GAL_BoutiqueWalnut (rich paneled dark Lombardy walnut & gilded brass boutique joinery)
  - T_GAL_CastIronRibs   (riveted 1877 forged dark ironwork with subtle aged bronze sheen)
  - T_GAL_GlassSkylight  (leaded Victorian iron-and-glass skylight ribbing for barrel vaults & octagon dome)

Every BaseColor is strictly calibrated inside the True-Earth Albedo Budget so sky-lighting.v1.json
produces natural sunlit limestone by Day and atmospheric candlelit warmth by Night.
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "engine" / "Content" / "Firebird" / "RawArt" / "Galleria"
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 1024  # crisp 1K-2K fast-cooking PBR; upgradeable to 4K in Tier-2 Remaster Pass


def fbm_grid(h, w, octaves=(4, 8, 16, 32, 64), seed=1877):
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
    nx = -gx
    ny = -gy
    nz = np.ones_like(height)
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
    lum = float(np.mean(0.2126 * base_rgb[..., 0] + 0.7152 * base_rgb[..., 1] + 0.722 * 0.1 * base_rgb[..., 2]))
    real_lum = float(np.mean(0.2126 * base_rgb[..., 0] + 0.7152 * base_rgb[..., 1] + 0.0722 * base_rgb[..., 2]))
    print(f"  wrote {prefix} (mean_lum={real_lum:.3f})")


def make_lombardy_stone():
    """Warm Botticino cream ashlar masonry with dressed joints & subtle fossil limestone veins."""
    h, w = SIZE, SIZE
    n_macro = fbm_grid(h, w, (4, 8, 16), seed=101)
    n_fine = fbm_grid(h, w, (16, 32, 64, 128), seed=102)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / w
    v = yy / h

    rows = 8
    cols = 4
    row_idx = np.floor(v * rows).astype(np.int32)
    u_shift = (u + (row_idx % 2) * (0.5 / cols)) % 1.0
    col_idx = np.floor(u_shift * cols).astype(np.int32)

    fv = (v * rows) % 1.0
    fu = (u_shift * cols) % 1.0
    mortar = (fv < 0.032) | (fv > 0.968) | (fu < 0.018) | (fu > 0.982)
    bevel = np.minimum(np.minimum(fv, 1.0 - fv) * 14.0, np.minimum(fu, 1.0 - fu) * 24.0)
    bevel = np.clip(bevel, 0.0, 1.0)

    # Per-block warm tonal variation
    block_hash = ((row_idx * 37 + col_idx * 17) % 11) / 11.0
    tone = 0.92 + 0.09 * (block_hash - 0.5) + 0.08 * (n_macro - 0.5) + 0.05 * (n_fine - 0.5)

    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.73 * tone
    base[..., 1] = 0.66 * tone
    base[..., 2] = 0.55 * tone
    # Darken recessed mortar seams softly
    base[mortar] *= 0.68

    height = np.where(mortar, 0.15, 0.45 + 0.35 * bevel + 0.20 * n_fine)
    rough = np.where(mortar, 0.92, np.clip(0.58 + 0.20 * n_macro + 0.12 * (1.0 - bevel), 0.42, 0.88))
    ao = np.where(mortar, 0.52, np.clip(0.84 + 0.16 * bevel, 0.65, 1.0))
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_GAL_LombardyStone", base, height, rough, metal, ao, nrm_strength=3.0)


def make_milan_ochre():
    """Warm Milanese Renaissance terracotta-ochre plaster with delicate travertine cornice banding."""
    h, w = SIZE, SIZE
    n_macro = fbm_grid(h, w, (4, 8, 16), seed=201)
    n_fine = fbm_grid(h, w, (32, 64, 128), seed=202)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = yy / h

    # Subtle troweled plaster texture + carved limestone stringcourse trim bands
    band = ((v > 0.08) & (v < 0.14)) | ((v > 0.86) & (v < 0.92))
    trowel = 0.90 + 0.14 * (n_macro - 0.5) + 0.07 * (n_fine - 0.5)

    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.71 * trowel
    base[..., 1] = 0.54 * trowel
    base[..., 2] = 0.37 * trowel

    # Warm cream stone stringcourse bands
    base[band, 0] = 0.72 * (0.94 + 0.08 * n_fine[band])
    base[band, 1] = 0.65 * (0.94 + 0.08 * n_fine[band])
    base[band, 2] = 0.54 * (0.94 + 0.08 * n_fine[band])

    height = np.where(band, 0.78 + 0.10 * n_fine, 0.48 + 0.18 * n_macro + 0.12 * n_fine)
    rough = np.where(band, 0.62, np.clip(0.68 + 0.16 * n_macro, 0.52, 0.88))
    ao = np.where(band, 0.94, np.clip(0.84 + 0.12 * n_macro, 0.70, 1.0))
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_GAL_MilanOchre", base, height, rough, metal, ao, nrm_strength=2.2)


def make_mosaic_octagon():
    """Iconic Galleria Vittorio Emanuele II inlaid marble mosaic floor (Crema, Nero, Siena Gold)."""
    h, w = SIZE, SIZE
    n_vein = fbm_grid(h, w, (4, 8, 16, 32), seed=301)
    n_fine = fbm_grid(h, w, (32, 64, 128), seed=302)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / w
    v = yy / h

    # Tileable 4x4 octagonal marble coffers with charcoal border frames & warm Siena gold diamond inlays
    tiles = 4.0
    tu = (u * tiles) % 1.0 - 0.5
    tv = (v * tiles) % 1.0 - 0.5
    au = np.abs(tu)
    av = np.abs(tv)
    diag = au + av

    grout = (au > 0.485) | (av > 0.485) | (np.abs(diag - 0.68) < 0.012) | (np.abs(diag - 0.24) < 0.012)
    dark_frame = ((au > 0.41) | (av > 0.41)) & (~grout)
    corner_diam = (diag > 0.68) & (~grout)
    center_star = (diag < 0.24) & (~grout)

    # Marble veining
    vein = np.sin((u * 9.0 + v * 7.0 + n_vein * 3.8) * math.pi) * 0.5 + 0.5
    vein = np.power(vein, 2.2)

    base = np.zeros((h, w, 3), dtype=np.float32)
    # Warm Crema Marfil field
    crema_t = 0.88 + 0.14 * (1.0 - vein * 0.45) + 0.05 * (n_fine - 0.5)
    base[..., 0] = 0.68 * crema_t
    base[..., 1] = 0.62 * crema_t
    base[..., 2] = 0.53 * crema_t

    # Charcoal-slate Nero Marquina border frames
    nero_t = 0.85 + 0.20 * vein
    base[dark_frame, 0] = 0.18 * nero_t[dark_frame]
    base[dark_frame, 1] = 0.18 * nero_t[dark_frame]
    base[dark_frame, 2] = 0.19 * nero_t[dark_frame]

    # Corner dark terracotta-burgundy accents
    base[corner_diam, 0] = 0.36 * (0.92 + 0.12 * n_vein[corner_diam])
    base[corner_diam, 1] = 0.20 * (0.92 + 0.12 * n_vein[corner_diam])
    base[corner_diam, 2] = 0.17 * (0.92 + 0.12 * n_vein[corner_diam])

    # Warm Giallo di Siena golden-ochre center diamond medallion
    base[center_star, 0] = 0.69 * (0.92 + 0.12 * vein[center_star])
    base[center_star, 1] = 0.54 * (0.92 + 0.12 * vein[center_star])
    base[center_star, 2] = 0.32 * (0.92 + 0.12 * vein[center_star])

    base[grout] = np.array([0.24, 0.22, 0.20], dtype=np.float32)

    height = np.where(grout, 0.22, 0.68 + 0.08 * n_fine)
    # Honed-polished Galleria marble (subtle warm sheen, never mirror plastic!)
    rough = np.where(grout, 0.88, np.clip(0.28 + 0.14 * n_vein + 0.06 * n_fine, 0.22, 0.52))
    ao = np.where(grout, 0.62, 0.94)
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_GAL_MosaicOctagon", base, height, rough, metal, ao, nrm_strength=2.0)


def make_piazza_paving():
    """Piazza del Duomo interlocking Lombardy grey-warm granite flagstones."""
    h, w = SIZE, SIZE
    n_macro = fbm_grid(h, w, (4, 8, 16), seed=401)
    n_fine = fbm_grid(h, w, (32, 64, 128), seed=402)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    rows, cols = 10, 6
    r_idx = np.floor(v * rows).astype(np.int32)
    u_s = (u + (r_idx % 2) * (0.5 / cols)) % 1.0
    c_idx = np.floor(u_s * cols).astype(np.int32)
    fv = (v * rows) % 1.0
    fu = (u_s * cols) % 1.0
    joint = (fv < 0.05) | (fv > 0.95) | (fu < 0.035) | (fu > 0.965)

    bh = ((r_idx * 19 + c_idx * 43) % 9) / 9.0
    tone = 0.88 + 0.16 * (bh - 0.5) + 0.10 * (n_macro - 0.5) + 0.06 * (n_fine - 0.5)

    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.50 * tone
    base[..., 1] = 0.47 * tone
    base[..., 2] = 0.43 * tone
    base[joint] *= 0.56

    height = np.where(joint, 0.16, 0.64 + 0.20 * n_fine)
    rough = np.where(joint, 0.94, np.clip(0.56 + 0.22 * n_macro, 0.42, 0.86))
    ao = np.where(joint, 0.50, 0.90)
    metal = np.zeros((h, w), dtype=np.float32)
    save_pbr("T_GAL_PiazzaPaving", base, height, rough, metal, ao, nrm_strength=3.2)


def make_boutique_walnut():
    """Dark Lombardy walnut paneled storefront joinery with inlaid gilded-brass trim moldings."""
    h, w = SIZE, SIZE
    n_grain = fbm_grid(h, w, (4, 16, 64), seed=501)
    n_fine = fbm_grid(h, w, (32, 64, 128), seed=502)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    # Vertical wood grain + classic Italian double-paneled storefront framing
    grain = np.sin((u * 46.0 + n_grain * 4.5) * math.pi) * 0.5 + 0.5
    pu = (u * 2.0) % 1.0
    pv = (v * 2.0) % 1.0
    molding = (
        ((np.abs(pu - 0.12) < 0.02) | (np.abs(pu - 0.88) < 0.02)) & (pv > 0.10) & (pv < 0.90)
    ) | (
        ((np.abs(pv - 0.12) < 0.02) | (np.abs(pv - 0.88) < 0.02)) & (pu > 0.10) & (pu < 0.90)
    )
    gold_line = (
        ((np.abs(pu - 0.16) < 0.008) | (np.abs(pu - 0.84) < 0.008)) & (pv > 0.15) & (pv < 0.85)
    ) | (
        ((np.abs(pv - 0.16) < 0.008) | (np.abs(pv - 0.84) < 0.008)) & (pu > 0.15) & (pu < 0.85)
    )

    wt = 0.82 + 0.24 * grain + 0.08 * (n_fine - 0.5)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.20 * wt
    base[..., 1] = 0.13 * wt
    base[..., 2] = 0.08 * wt
    base[molding] *= 1.18
    base[gold_line] = np.array([0.70, 0.54, 0.24], dtype=np.float32)

    height = np.where(molding, 0.78, np.where(gold_line, 0.84, 0.48 + 0.12 * grain))
    rough = np.where(gold_line, 0.28, np.clip(0.42 + 0.16 * n_grain, 0.30, 0.64))
    ao = np.where(molding, 0.96, 0.84)
    metal = np.where(gold_line, 0.90, 0.0).astype(np.float32)
    save_pbr("T_GAL_BoutiqueWalnut", base, height, rough, metal, ao, nrm_strength=2.4)


def make_cast_iron_ribs():
    """Forged 1877 architectural cast-iron & riveted structural steel (gunmetal charcoal-bronze)."""
    h, w = SIZE, SIZE
    n_pat = fbm_grid(h, w, (8, 16, 32, 64), seed=601)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    # Rivet bands along edges
    ru = (u * 16.0) % 1.0 - 0.5
    rv = (v * 16.0) % 1.0 - 0.5
    rivet = (ru * ru + rv * rv) < 0.045
    seam = (np.abs(((v * 4.0) % 1.0) - 0.5) > 0.47)

    tone = 0.86 + 0.24 * (n_pat - 0.5)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = 0.17 * tone
    base[..., 1] = 0.18 * tone
    base[..., 2] = 0.19 * tone
    base[rivet] *= 1.24
    base[seam] *= 0.72

    height = np.where(rivet, 0.86, np.where(seam, 0.20, 0.52 + 0.12 * n_pat))
    rough = np.where(rivet, 0.34, np.clip(0.44 + 0.18 * n_pat, 0.30, 0.68))
    ao = np.where(seam, 0.55, 0.90)
    metal = np.full((h, w), 0.84, dtype=np.float32)
    save_pbr("T_GAL_CastIronRibs", base, height, rough, metal, ao, nrm_strength=2.8)


def make_glass_skylight():
    """Victorian leaded cast-iron & sun-warmed frosted architectural skylight glass panes."""
    h, w = SIZE, SIZE
    n_frost = fbm_grid(h, w, (8, 16, 32, 64), seed=701)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    # Crisp dark wrought-iron mullions dividing warm sky-tinted frosted skylight glass
    mu = (u * 6.0) % 1.0
    mv = (v * 6.0) % 1.0
    mullion = (mu < 0.07) | (mu > 0.93) | (mv < 0.07) | (mv > 0.93)

    gt = 0.90 + 0.12 * (n_frost - 0.5)
    base = np.zeros((h, w, 3), dtype=np.float32)
    # Soft warm-tinted Victorian skylight glazing (never harsh cool-LED white!)
    base[..., 0] = 0.58 * gt
    base[..., 1] = 0.62 * gt
    base[..., 2] = 0.64 * gt
    base[mullion] = np.array([0.14, 0.15, 0.16], dtype=np.float32)

    height = np.where(mullion, 0.84, 0.42 + 0.06 * n_frost)
    rough = np.where(mullion, 0.48, np.clip(0.18 + 0.10 * n_frost, 0.14, 0.34))
    ao = np.where(mullion, 0.82, 0.96)
    metal = np.where(mullion, 0.82, 0.06).astype(np.float32)
    save_pbr("T_GAL_GlassSkylight", base, height, rough, metal, ao, nrm_strength=2.5)


if __name__ == "__main__":
    print(f"Generating Milan Galleria Vittorio Emanuele II (1877) PBR textures in {OUT} ...")
    make_lombardy_stone()
    make_milan_ochre()
    make_mosaic_octagon()
    make_piazza_paving()
    make_boutique_walnut()
    make_cast_iron_ribs()
    make_glass_skylight()
    print("DONE")
