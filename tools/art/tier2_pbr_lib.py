#!/usr/bin/env python3
"""Shared Tier-2 Photoreal 2K PBR + Height Displacement Compiler Library for FIREBIRD & GamesOS.

Provides reusable, battle-tested photographic PBR compilation for every Old-World monument:
  - Gentle 3.5% edge-wrap seamlessness (keeps masonry/tile/mosaic courses razor-sharp with zero double-ghosting).
  - Photographic high-pass de-lighting + True-Earth Albedo Budget calibration.
  - Multi-scale periodic Scharr DirectX tangent-space Normal maps (-Y green convention for UE 5.8).
  - Multi-radius micro-cavity AO + calibrated Roughness + optional height-modulated Metallic channel
    (e.g., shimmering gold-leaf Byzantine mosaic tesserae vs. matte plaster mortar seams!).
  - Exported `*_Height.png` displacement maps for Blender 4.5 high-poly Nanite sculpting.
  - Shared scanned CC0 PBR import from `GamesOS/shared/pbr/materials/`.
  - Botanical RGBA alpha-cutout foliage compilation with color-dilated edges (zero dark mipmap halos).
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

SHARED_PBR = Path(r"d:\TE-Code\ProductOS\GamesOS\shared\pbr\materials")
sys.path.insert(0, r"d:\TE-Code\ProductOS\GamesOS\toolkit\photoreal")
import photo_to_pbr as p2p  # noqa: E402


def edge_seamless(arr: np.ndarray, border: float = 0.035) -> np.ndarray:
    """Gentle edge wrap blend that removes tile boundary seams without ghosting brick/tile courses."""
    h, w, _ = arr.shape
    out = arr.copy()
    bx = max(4, int(w * border))
    by = max(4, int(h * border))

    tx = np.linspace(0.0, 1.0, bx, dtype=np.float32)[None, :, None]
    tx = tx * tx * (3.0 - 2.0 * tx)
    left = out[:, :bx, :].copy()
    right = out[:, -bx:, :].copy()
    seam_x = 0.5 * (left + right[:, ::-1, :])
    out[:, :bx, :] = seam_x * (1.0 - tx) + left * tx
    out[:, -bx:, :] = seam_x[:, ::-1, :] * tx + right * (1.0 - tx)

    ty = np.linspace(0.0, 1.0, by, dtype=np.float32)[:, None, None]
    ty = ty * ty * (3.0 - 2.0 * ty)
    top = out[:by, :, :].copy()
    bot = out[-by:, :, :].copy()
    seam_y = 0.5 * (top + bot[::-1, :, :])
    out[:by, :, :] = seam_y * (1.0 - ty) + top * ty
    out[-by:, :, :] = seam_y[::-1, :, :] * ty + bot * (1.0 - ty)
    return np.clip(out, 0.0, 1.0)


def compile_photo_pbr(out_dir: Path, prefix: str, src_path: Path, cfg: dict, size: int = 2048):
    """Compile a 1:1 photographic plate into UE 5.8 2K BaseColor, DirectX Normal, packed ORM, and Height PNGs."""
    im = Image.open(src_path).convert("RGB")
    sq = p2p._center_square(im, size)
    arr = np.asarray(sq, dtype=np.float32) / 255.0
    arr = p2p._delight_albedo(arr, cfg.get("delight", 0.50))
    if cfg.get("seamless", True):
        arr = edge_seamless(arr, cfg.get("border", 0.035))

    # Calibrate mean luminance gently into True-Earth Albedo Budget while preserving real contrast
    luma_now = float(np.mean(0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]))
    gain = np.clip(cfg["target_lum"] / max(luma_now, 0.04), 0.52, 1.58)
    arr = np.clip(arr * gain, 0.02, 0.94)

    # Photographic height map (also saved for Blender 4.5 real 3D Nanite displacement!)
    luma = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    lo, hi = float(np.percentile(luma, 3)), float(np.percentile(luma, 97))
    height = np.clip((luma - lo) / max(hi - lo, 0.05), 0.0, 1.0)
    height_disp = np.clip(0.55 * p2p._blur_gray(height, 3.0) + 0.45 * height, 0.0, 1.0)

    # Multi-scale Scharr DirectX tangent-space Normal map (-Y green channel convention for UE 5.8!)
    gxf, gyf = p2p._scharr_xy(height)
    gxm, gym = p2p._scharr_xy(p2p._blur_gray(height, 2.5))
    gxb, gyb = p2p._scharr_xy(p2p._blur_gray(height, 7.5))
    n_str = cfg.get("n_str", 3.2)
    gx = (gxf * 0.55 + gxm * 0.80 + gxb * 0.35) * n_str
    gy = (gyf * 0.55 + gym * 0.80 + gyb * 0.35) * n_str
    nx = -gx
    ny = gy
    nz = np.ones_like(nx)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nrm_rgb = np.stack([(nx * inv_len) * 0.5 + 0.5, (ny * inv_len) * 0.5 + 0.5, (nz * inv_len) * 0.5 + 0.5], axis=-1)

    # Calibrated Roughness: mortar/cracks rough, worn/polished peaks smoother
    grad_mag = np.clip(np.sqrt(gxf * gxf + gyf * gyf) * 3.8, 0.0, 1.0)
    r_min = cfg.get("r_min", 0.35)
    r_max = cfg.get("r_max", 0.88)
    rough = np.clip(r_min + (r_max - r_min) * np.clip((1.0 - height) * 0.74 + grad_mag * 0.26, 0.0, 1.0), 0.06, 0.98)

    # Multi-radius micro-cavity AO
    med = p2p._blur_gray(height, 4.0)
    wide = p2p._blur_gray(height, 18.0)
    cavity = np.clip((med - height) * 1.45 + (wide - height) * 0.90, 0.0, 1.0)
    ao = np.clip(1.0 - cavity * cfg.get("ao_str", 0.65) * 2.2, 0.24, 1.0)

    # Optional metallic mask for gilded glass mosaics / patina metals (raised peaks metallic, recessed grout matte!)
    metal_peak = float(cfg.get("metallic_peak", 0.0))
    if metal_peak > 0.0:
        metal = np.clip((height - 0.32) / 0.45, 0.0, 1.0) * metal_peak
    else:
        metal = np.zeros_like(ao)

    orm = np.stack([ao, rough, metal], axis=-1)

    out_dir.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), "RGB").save(out_dir / f"{prefix}_BaseColor.png", optimize=True)
    Image.fromarray(np.clip(nrm_rgb * 255.0, 0, 255).astype(np.uint8), "RGB").save(out_dir / f"{prefix}_Normal.png", optimize=True)
    Image.fromarray(np.clip(orm * 255.0, 0, 255).astype(np.uint8), "RGB").save(out_dir / f"{prefix}_ORM.png", optimize=True)
    Image.fromarray(np.clip(height_disp * 255.0, 0, 255).astype(np.uint8), "L").save(out_dir / f"{prefix}_Height.png", optimize=True)

    final_lum = float(np.mean(0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]))
    print(f"  [PHOTO 2K] {prefix} (mean_lum={final_lum:.3f}, rough={float(rough.mean()):.2f}, metal={float(metal.mean()):.2f}, +Height)")


def import_shared_scan(out_dir: Path, prefix: str, shared_name: str, target_lum: float, size: int = 2048):
    src_dir = SHARED_PBR / shared_name
    col_im = Image.open(src_dir / "albedo.png").convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    nrm_im = Image.open(src_dir / "normal.png").convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    orm_im = Image.open(src_dir / "orm.png").convert("RGB").resize((size, size), Image.Resampling.LANCZOS)

    arr = np.asarray(col_im, dtype=np.float32) / 255.0
    luma = float(np.mean(0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]))
    gain = np.clip(target_lum / max(luma, 0.04), 0.60, 1.50)
    arr = np.clip(arr * gain, 0.03, 0.90)

    # Flip normal green channel OpenGL -> DirectX for UE 5.8
    narr = np.asarray(nrm_im, dtype=np.uint8).copy()
    narr[..., 1] = 255 - narr[..., 1]

    out_dir.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), "RGB").save(out_dir / f"{prefix}_BaseColor.png", optimize=True)
    Image.fromarray(narr, "RGB").save(out_dir / f"{prefix}_Normal.png", optimize=True)
    orm_im.save(out_dir / f"{prefix}_ORM.png", optimize=True)
    final_lum = float(np.mean(0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]))
    print(f"  [SCAN 2K]  {prefix} <- shared/pbr/{shared_name} (mean_lum={final_lum:.3f})")


def compile_botanical_foliage(out_dir: Path, prefix: str, src_path: Path, size: int = 1024, tint=(1.0, 1.0, 1.0)):
    im = Image.open(src_path).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    max_ch = np.max(arr, axis=-1)
    alpha = np.clip((max_ch - 0.045) / 0.085, 0.0, 1.0)
    luma = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    # True-Earth muted natural foliage palette (never neon green!)
    arr = np.clip(arr * 0.72 + luma[..., None] * 0.28, 0.0, 1.0) * 0.85
    arr[..., 0] *= float(tint[0])
    arr[..., 1] *= float(tint[1])
    arr[..., 2] *= float(tint[2])
    arr = np.clip(arr, 0.0, 1.0)

    fg_mask = alpha > 0.35
    avg_col = np.mean(arr[fg_mask], axis=0) if np.any(fg_mask) else np.array([0.12, 0.16, 0.10], dtype=np.float32)
    dilated = np.where(alpha[..., None] > 0.12, arr, avg_col[None, None, :])
    rgba = np.concatenate([dilated, alpha[..., None]], axis=-1)

    out_dir.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(rgba * 255.0, 0, 255).astype(np.uint8), "RGBA").save(out_dir / f"{prefix}_BaseColor.png", optimize=True)

    gxf, gyf = p2p._scharr_xy(luma)
    nx, ny, nz = -gxf * 2.2, gyf * 2.2, np.ones_like(luma)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nrm = np.stack([(nx * inv_l) * 0.5 + 0.5, (ny * inv_l) * 0.5 + 0.5, (nz * inv_l) * 0.5 + 0.5], axis=-1)
    orm = np.stack([np.full_like(luma, 0.90), np.clip(0.42 + 0.22 * (1.0 - luma), 0.32, 0.72), np.zeros_like(luma)], axis=-1)
    Image.fromarray(np.clip(nrm * 255.0, 0, 255).astype(np.uint8), "RGB").save(out_dir / f"{prefix}_Normal.png", optimize=True)
    Image.fromarray(np.clip(orm * 255.0, 0, 255).astype(np.uint8), "RGB").save(out_dir / f"{prefix}_ORM.png", optimize=True)
    print(f"  [BOTANICAL] {prefix} (RGBA alpha coverage={float(fg_mask.mean())*100:.1f}%)")
