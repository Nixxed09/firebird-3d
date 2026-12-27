#!/usr/bin/env python3
"""Tier-2 Photoreal 2K PBR & Height Displacement Compiler for FIREBIRD — Milan Galleria (1877).

Compiles 6 real photographic Milanese architectural plates + scanned dark boutique walnut + botanical
Italian Bay Laurel foliage into UE 5.8 2K BaseColor, DirectX Normal, packed ORM, and `*_Height.png` maps.
"""
import shutil
from pathlib import Path
import tier2_pbr_lib as lib

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "engine" / "Content" / "Firebird" / "RawArt" / "Galleria"
PHOTO_DIR = OUT / "photos"
PHOTO_DIR.mkdir(parents=True, exist_ok=True)

ART_DIR = Path(r"C:\Users\pberg\.gemini\antigravity\brain\185c885b-f6f8-4178-a2a0-0a0f2b7a6419")
IVY_SRC = ROOT / "engine" / "Content" / "Firebird" / "RawArt" / "SunkenCrypt" / "photos" / "photo_cloister_ivy_1798328878923.jpg"

SOURCES = {
    "T_GAL_LombardyStone": ("photo_lombardy_stone_1798379561931.jpg", dict(r_min=0.46, r_max=0.88, n_str=3.2, ao_str=0.62, delight=0.50, target_lum=0.64, seamless=True)),
    "T_GAL_MilanOchre":    ("photo_milan_ochre_1798379562999.jpg",    dict(r_min=0.56, r_max=0.92, n_str=2.6, ao_str=0.52, delight=0.48, target_lum=0.54, seamless=True)),
    "T_GAL_MosaicOctagon": ("photo_mosaic_octagon_1798379565522.jpg", dict(r_min=0.14, r_max=0.48, n_str=2.4, ao_str=0.50, delight=0.46, target_lum=0.54, seamless=True)),
    "T_GAL_PiazzaPaving":  ("photo_piazza_paving_1798379561847.jpg",  dict(r_min=0.30, r_max=0.82, n_str=3.4, ao_str=0.64, delight=0.50, target_lum=0.44, seamless=True)),
    "T_GAL_CastIronRibs":  ("photo_cast_iron_ribs_1798379564669.jpg", dict(r_min=0.28, r_max=0.62, n_str=3.0, ao_str=0.60, delight=0.42, target_lum=0.18, metallic_peak=0.72, seamless=True)),
    "T_GAL_GlassSkylight": ("photo_glass_skylight_1798379562216.jpg", dict(r_min=0.12, r_max=0.42, n_str=2.8, ao_str=0.55, delight=0.44, target_lum=0.58, seamless=True)),
}

if __name__ == "__main__":
    print(f"Compiling Tier-2 Photoreal 2K PBR + Displacement suite for Milan Galleria in {OUT} ...")
    for prefix, (fname, cfg) in SOURCES.items():
        src = ART_DIR / fname
        dst = PHOTO_DIR / fname
        if src.exists():
            shutil.copy2(src, dst)
        if not dst.exists():
            raise FileNotFoundError(f"Missing photo plate: {dst}")
        lib.compile_photo_pbr(OUT, prefix, dst, cfg, size=2048)

    lib.import_shared_scan(OUT, "T_GAL_BoutiqueWalnut", "weathered_barn_wood", target_lum=0.14, size=2048)

    fol_dst = PHOTO_DIR / "photo_laurel_foliage.jpg"
    if IVY_SRC.exists():
        shutil.copy2(IVY_SRC, fol_dst)
    # Refined muted Northern Italian Bay Laurel olive-forest tone
    lib.compile_botanical_foliage(OUT, "T_GAL_LaurelFoliage", fol_dst, size=1024, tint=(0.98, 1.02, 0.92))
    print("DONE")
