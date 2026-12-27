#!/usr/bin/env python3
"""Tier-2 Photoreal 2K PBR & Height Displacement Compiler for FIREBIRD — Byzantine Hagia Sophia (537 AD).

Compiles 6 real photographic Byzantine architectural plates + scanned lead dome roof + botanical Mediterranean
olive/cypress/ivy foliage into UE 5.8 2K BaseColor, DirectX Normal, packed ORM, and `*_Height.png` maps.
"""
import shutil
from pathlib import Path
import tier2_pbr_lib as lib

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "engine" / "Content" / "Firebird" / "RawArt" / "HagiaSophia"
PHOTO_DIR = OUT / "photos"
PHOTO_DIR.mkdir(parents=True, exist_ok=True)

ART_DIR = Path(r"C:\Users\pberg\.gemini\antigravity\brain\185c885b-f6f8-4178-a2a0-0a0f2b7a6419")
IVY_SRC = ROOT / "engine" / "Content" / "Firebird" / "RawArt" / "SunkenCrypt" / "photos" / "photo_cloister_ivy_1798328878923.jpg"

SOURCES = {
    "T_HS_ByzantineBrick":     ("photo_byzantine_brick_1798345718440.jpg",     dict(r_min=0.58, r_max=0.94, n_str=3.8, ao_str=0.68, delight=0.52, target_lum=0.54, seamless=True)),
    "T_HS_ProconnesianMarble": ("photo_proconnesian_marble_1798345735508.jpg", dict(r_min=0.22, r_max=0.64, n_str=2.2, ao_str=0.45, delight=0.48, target_lum=0.66, seamless=True)),
    "T_HS_GoldMosaic":         ("photo_gold_mosaic_1798345743125.jpg",         dict(r_min=0.18, r_max=0.66, n_str=3.4, ao_str=0.62, delight=0.45, target_lum=0.54, metallic_peak=0.62, seamless=True)),
    "T_HS_VerdAntique":        ("photo_verd_antique_1798345719884.jpg",        dict(r_min=0.18, r_max=0.52, n_str=2.0, ao_str=0.42, delight=0.45, target_lum=0.28, seamless=True)),
    "T_HS_ImperialPorphyry":   ("photo_imperial_porphyry_1798345720102.jpg",   dict(r_min=0.16, r_max=0.48, n_str=2.2, ao_str=0.44, delight=0.45, target_lum=0.24, seamless=True)),
    "T_HS_OmphalionFloor":     ("photo_omphalion_floor_1798345720062.jpg",     dict(r_min=0.14, r_max=0.54, n_str=2.6, ao_str=0.55, delight=0.48, target_lum=0.52, seamless=True)),
}

if __name__ == "__main__":
    print(f"Compiling Tier-2 Photoreal 2K PBR + Displacement suite for Hagia Sophia in {OUT} ...")
    for prefix, (fname, cfg) in SOURCES.items():
        src = ART_DIR / fname
        dst = PHOTO_DIR / fname
        if src.exists():
            shutil.copy2(src, dst)
        if not dst.exists():
            raise FileNotFoundError(f"Missing photo plate: {dst}")
        lib.compile_photo_pbr(OUT, prefix, dst, cfg, size=2048)

    lib.import_shared_scan(OUT, "T_HS_LeadDomeRoof", "slate_roof", target_lum=0.28, size=2048)
    lib.import_shared_scan(OUT, "T_HS_CypressBark", "weathered_barn_wood", target_lum=0.20, size=2048)

    ivy_dst = PHOTO_DIR / "photo_mediterranean_foliage.jpg"
    if IVY_SRC.exists():
        shutil.copy2(IVY_SRC, ivy_dst)
    # Slightly warmer olive-emerald Mediterranean tint (still strictly muted True-Earth foliage!)
    lib.compile_botanical_foliage(OUT, "T_HS_MediterraneanFoliage", ivy_dst, size=1024, tint=(1.04, 1.00, 0.90))
    print("DONE")
