#!/usr/bin/env python3
"""Tier-2 Photoreal PBR & Displacement Compiler for FIREBIRD — Sunken Cathedral Cloister & Catacomb Crypt.

Replaces procedural numpy textures with REAL photographic & scanned 2K PBR sets:
  - Uses GamesOS `toolkit/photoreal/photo_to_pbr.py` algorithms:
      * Photographic high-pass de-lighting
      * Seamless diamond-mask tile blending
      * Multi-scale periodic Scharr DirectX tangent-space Normal maps
      * Multi-radius micro-cavity AO + calibrated Roughness + packed ORM
      * True-Earth Albedo Budget clamping/calibration
      * Exported `*_Height.png` displacement maps for Blender 4.5 high-poly Nanite stone sculpting!
  - Imports real scanned CC0 `slate_roof` & `weathered_barn_wood` from `GamesOS/shared/pbr/materials/`.
  - Compiles photographic botanical `T_SC_CloisterIvy` with clean alpha mask from pure-black studio plate.
"""
import shutil
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "engine" / "Content" / "Firebird" / "RawArt" / "SunkenCrypt"
PHOTO_DIR = OUT / "photos"
PHOTO_DIR.mkdir(parents=True, exist_ok=True)

SHARED_PBR = Path(r"d:\TE-Code\ProductOS\GamesOS\shared\pbr\materials")
ART_DIR = Path(r"C:\Users\pberg\.gemini\antigravity\brain\185c885b-f6f8-4178-a2a0-0a0f2b7a6419")

sys.path.insert(0, r"d:\TE-Code\ProductOS\GamesOS\toolkit\photoreal")
import photo_to_pbr as p2p  # noqa: E402

SIZE = 2048  # Full 2K photographic PBR!

SOURCES = {
    "T_SC_LutetianStone": ("photo_lutetian_stone_1798328875118.jpg", dict(r_min=0.56, r_max=0.94, n_str=3.6, ao_str=0.68, delight=0.55, target_lum=0.56, seamless=True)),
    "T_SC_CloisterSlate": ("photo_cloister_slate_1798328877001.jpg", dict(r_min=0.34, r_max=0.86, n_str=3.5, ao_str=0.66, delight=0.52, target_lum=0.38, seamless=True)),
    "T_SC_CryptBasalt":   ("photo_crypt_basalt_1798328876647.jpg",   dict(r_min=0.36, r_max=0.88, n_str=4.2, ao_str=0.72, delight=0.45, target_lum=0.22, seamless=True)),
    "T_SC_OssuaryWall":   ("photo_ossuary_wall_1798328878581.jpg",   dict(r_min=0.52, r_max=0.94, n_str=4.0, ao_str=0.72, delight=0.50, target_lum=0.38, seamless=True)),
    "T_SC_FloodedMarble": ("photo_flooded_marble_1798328877579.jpg", dict(r_min=0.10, r_max=0.44, n_str=2.2, ao_str=0.48, delight=0.42, target_lum=0.18, seamless=True)),
}


def _edge_seamless(arr: np.ndarray, border: float = 0.04) -> np.ndarray:
    """Gentle 4% edge wrap blend that removes tile boundary seams without ghosting brick/tile courses."""
    h, w, _ = arr.shape
    out = arr.copy()
    bx = max(4, int(w * border))
    by = max(4, int(h * border))
    # Horizontal wrap across left/right edge
    tx = np.linspace(0.0, 1.0, bx, dtype=np.float32)[None, :, None]
    tx = tx * tx * (3.0 - 2.0 * tx)
    left = out[:, :bx, :].copy()
    right = out[:, -bx:, :].copy()
    seam_x = 0.5 * (left + right[:, ::-1, :])
    out[:, :bx, :] = seam_x * (1.0 - tx) + left * tx
    out[:, -bx:, :] = seam_x[:, ::-1, :] * tx + right * (1.0 - tx)
    # Vertical wrap across top/bottom edge
    ty = np.linspace(0.0, 1.0, by, dtype=np.float32)[:, None, None]
    ty = ty * ty * (3.0 - 2.0 * ty)
    top = out[:by, :, :].copy()
    bot = out[-by:, :, :].copy()
    seam_y = 0.5 * (top + bot[::-1, :, :])
    out[:by, :, :] = seam_y * (1.0 - ty) + top * ty
    out[-by:, :, :] = seam_y[::-1, :, :] * ty + bot * (1.0 - ty)
    return np.clip(out, 0.0, 1.0)


def compile_photo_pbr(prefix: str, src_path: Path, cfg: dict):
    im = Image.open(src_path).convert("RGB")
    sq = p2p._center_square(im, SIZE)
    arr = np.asarray(sq, dtype=np.float32) / 255.0
    arr = p2p._delight_albedo(arr, cfg["delight"])
    if cfg.get("seamless", True):
        arr = _edge_seamless(arr, 0.035)

    # Calibrate mean luminance gently into the True-Earth Albedo Budget while preserving real contrast
    luma_now = float(np.mean(0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]))
    gain = np.clip(cfg["target_lum"] / max(luma_now, 0.04), 0.55, 1.55)
    arr = np.clip(arr * gain, 0.02, 0.94)

    # High-frequency photographic height map (saved for Blender 4.5 real 3D Nanite displacement!)
    luma = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    lo, hi = float(np.percentile(luma, 3)), float(np.percentile(luma, 97))
    height = np.clip((luma - lo) / max(hi - lo, 0.05), 0.0, 1.0)
    # Smooth macro + crisp micro height for clean 3D displacement without spiky noise
    height_disp = np.clip(0.55 * p2p._blur_gray(height, 3.0) + 0.45 * height, 0.0, 1.0)

    # Multi-scale Scharr DirectX tangent-space Normal map (DirectX +Y inverted for UE5!)
    gxf, gyf = p2p._scharr_xy(height)
    gxm, gym = p2p._scharr_xy(p2p._blur_gray(height, 2.5))
    gxb, gyb = p2p._scharr_xy(p2p._blur_gray(height, 7.5))
    n_str = cfg["n_str"]
    gx = (gxf * 0.55 + gxm * 0.80 + gxb * 0.35) * n_str
    gy = (gyf * 0.55 + gym * 0.80 + gyb * 0.35) * n_str
    nx = -gx
    ny = gy  # DirectX -Y green channel convention for UE 5.8!
    nz = np.ones_like(nx)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nrm_rgb = np.stack([(nx * inv_len) * 0.5 + 0.5, (ny * inv_len) * 0.5 + 0.5, (nz * inv_len) * 0.5 + 0.5], axis=-1)

    # Roughness: cracks/mortar rough, worn stone peaks smoother
    grad_mag = np.clip(np.sqrt(gxf * gxf + gyf * gyf) * 3.8, 0.0, 1.0)
    rough = np.clip(cfg["r_min"] + (cfg["r_max"] - cfg["r_min"]) * np.clip((1.0 - height) * 0.74 + grad_mag * 0.26, 0.0, 1.0), 0.06, 0.98)

    # Multi-radius micro-cavity AO
    med = p2p._blur_gray(height, 4.0)
    wide = p2p._blur_gray(height, 18.0)
    cavity = np.clip((med - height) * 1.45 + (wide - height) * 0.90, 0.0, 1.0)
    ao = np.clip(1.0 - cavity * cfg["ao_str"] * 2.2, 0.24, 1.0)
    metal = np.zeros_like(ao)

    orm = np.stack([ao, rough, metal], axis=-1)

    Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), "RGB").save(OUT / f"{prefix}_BaseColor.png", optimize=True)
    Image.fromarray(np.clip(nrm_rgb * 255.0, 0, 255).astype(np.uint8), "RGB").save(OUT / f"{prefix}_Normal.png", optimize=True)
    Image.fromarray(np.clip(orm * 255.0, 0, 255).astype(np.uint8), "RGB").save(OUT / f"{prefix}_ORM.png", optimize=True)
    Image.fromarray(np.clip(height_disp * 255.0, 0, 255).astype(np.uint8), "L").save(OUT / f"{prefix}_Height.png", optimize=True)

    final_lum = float(np.mean(0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]))
    print(f"  [PHOTO 2K] {prefix} (mean_lum={final_lum:.3f}, rough={float(rough.mean()):.2f}, +Height)")


def import_shared_scan(prefix: str, shared_name: str, target_lum: float):
    src_dir = SHARED_PBR / shared_name
    col_im = Image.open(src_dir / "albedo.png").convert("RGB").resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    nrm_im = Image.open(src_dir / "normal.png").convert("RGB").resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    orm_im = Image.open(src_dir / "orm.png").convert("RGB").resize((SIZE, SIZE), Image.Resampling.LANCZOS)

    arr = np.asarray(col_im, dtype=np.float32) / 255.0
    luma = float(np.mean(0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]))
    gain = np.clip(target_lum / max(luma, 0.04), 0.65, 1.45)
    arr = np.clip(arr * gain, 0.03, 0.90)

    # Flip normal green channel OpenGL -> DirectX for UE5 consistency
    narr = np.asarray(nrm_im, dtype=np.uint8).copy()
    narr[..., 1] = 255 - narr[..., 1]

    Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), "RGB").save(OUT / f"{prefix}_BaseColor.png", optimize=True)
    Image.fromarray(narr, "RGB").save(OUT / f"{prefix}_Normal.png", optimize=True)
    orm_im.save(OUT / f"{prefix}_ORM.png", optimize=True)
    final_lum = float(np.mean(0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]))
    print(f"  [SCAN 2K]  {prefix} <- shared/pbr/{shared_name} (mean_lum={final_lum:.3f})")


def compile_ivy_foliage(src_path: Path):
    im = Image.open(src_path).convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    # Clean botanical alpha mask separating dark ivy foliage from pure black (#000000) studio backdrop
    max_ch = np.max(arr, axis=-1)
    alpha = np.clip((max_ch - 0.045) / 0.085, 0.0, 1.0)
    # Desaturate slightly to True-Earth muted dark forest-olive ivy (never neon green!)
    luma = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    arr = np.clip(arr * 0.72 + luma[..., None] * 0.28, 0.0, 1.0) * 0.85
    # Fill black background with average foliage color so mipmaps never bleed black halos!
    fg_mask = alpha > 0.35
    avg_col = np.mean(arr[fg_mask], axis=0) if np.any(fg_mask) else np.array([0.12, 0.16, 0.10], dtype=np.float32)
    dilated = np.where(alpha[..., None] > 0.12, arr, avg_col[None, None, :])

    rgba = np.concatenate([dilated, alpha[..., None]], axis=-1)
    Image.fromarray(np.clip(rgba * 255.0, 0, 255).astype(np.uint8), "RGBA").save(OUT / "T_SC_CloisterIvy_BaseColor.png", optimize=True)

    # Normal & ORM for leaves
    gxf, gyf = p2p._scharr_xy(luma)
    nx, ny, nz = -gxf * 2.2, gyf * 2.2, np.ones_like(luma)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nrm = np.stack([(nx * inv_l) * 0.5 + 0.5, (ny * inv_l) * 0.5 + 0.5, (nz * inv_l) * 0.5 + 0.5], axis=-1)
    orm = np.stack([np.full_like(luma, 0.90), np.clip(0.42 + 0.22 * (1.0 - luma), 0.32, 0.72), np.zeros_like(luma)], axis=-1)
    Image.fromarray(np.clip(nrm * 255.0, 0, 255).astype(np.uint8), "RGB").save(OUT / "T_SC_CloisterIvy_Normal.png", optimize=True)
    Image.fromarray(np.clip(orm * 255.0, 0, 255).astype(np.uint8), "RGB").save(OUT / "T_SC_CloisterIvy_ORM.png", optimize=True)
    print(f"  [BOTANICAL] T_SC_CloisterIvy (RGBA alpha coverage={float(fg_mask.mean())*100:.1f}%)")


if __name__ == "__main__":
    print(f"Compiling Tier-2 Photoreal 2K PBR + Displacement suite in {OUT} ...")
    for prefix, (fname, cfg) in SOURCES.items():
        src = ART_DIR / fname
        dst_photo = PHOTO_DIR / fname
        if src.exists():
            shutil.copy2(src, dst_photo)
        if not dst_photo.exists():
            raise FileNotFoundError(f"Missing photo plate: {dst_photo}")
        compile_photo_pbr(prefix, dst_photo, cfg)

    import_shared_scan("T_SC_PatinaRoof", "slate_roof", target_lum=0.26)
    import_shared_scan("T_SC_AgedTimber", "weathered_barn_wood", target_lum=0.18)

    ivy_src = ART_DIR / "photo_cloister_ivy_1798328878923.jpg"
    ivy_dst = PHOTO_DIR / "photo_cloister_ivy_1798328878923.jpg"
    if ivy_src.exists():
        shutil.copy2(ivy_src, ivy_dst)
    compile_ivy_foliage(ivy_dst)
    print("DONE")
