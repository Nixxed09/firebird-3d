#!/usr/bin/env python3
"""FIREBIRD Styling & Texture Regression Gate.

Prevents silent regressions to untextured graybox blocks, missing weapon/enemy PBR textures,
unimported sculpted first-person hands, or runtime material/shader fallbacks.

Usage:
  python tools/check_style_regression.py
  python tools/check_style_regression.py --log captures/ue/ashgate-.../game.log
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "engine" / "Content"

CANONICAL_TOWN_MATS = [
    "M_TW_Wall",
    "M_TW_Cut",
    "M_TW_Smooth",
    "M_TW_Brick",
    "M_TW_Step",
    "M_TW_Floor",
    "M_TW_Street",
    "M_TW_Roof",
    "M_TW_Copper",
    "M_TW_Brass",
    "M_TW_Iron",
    "M_TW_RedCloth",
    "M_TW_Canvas",
    "M_TW_Wood",
    "M_TW_RomanBrick",
    "M_TW_SubwayTile",
    "M_TW_EmeraldTile",
    "M_TW_CarraraMarble",
    "M_TW_CarraraSlab",
    "M_TW_NeroMarble",
    "M_TW_InlaidMarbleFloor",
    "M_TW_BlackWater",
]

MARBLE_KIT_ASSETS = [
    ("Firebird/ArtKitV01/Meshes/SM_FB_FlutedMarbleCol.uasset", 4096),
    ("Firebird/ArtKitV01/Meshes/SM_FB_MarblePlinth.uasset", 4096),
    ("Firebird/Materials/Marble/T_Marble_Carrara_BaseColor.uasset", 4096),
    ("Firebird/Materials/Marble/T_Marble_Nero_BaseColor.uasset", 4096),
    ("Firebird/Materials/Marble/T_Marble_InlaidFloor_BaseColor.uasset", 4096),
]

BARCELONA_KIT_ASSETS = [
    ("Firebird/ArtKitV01/Barcelona/SM_BCN_ArcadeBay.uasset", 4096),
    ("Firebird/ArtKitV01/Barcelona/SM_BCN_UpperFacadeBay.uasset", 4096),
    ("Firebird/ArtKitV01/Barcelona/SM_BCN_GaudiLamp.uasset", 4096),
    ("Firebird/ArtKitV01/Barcelona/SM_BCN_ThreeGracesFountain.uasset", 4096),
    ("Firebird/ArtKitV01/Barcelona/SM_BCN_PalmPlanter.uasset", 4096),
    ("Firebird/Materials/Barcelona/M_BCN_MontjuicAshlar.uasset", 1024),
    ("Firebird/Materials/Barcelona/M_BCN_CremaMarfil.uasset", 1024),
    ("Firebird/Materials/Barcelona/M_BCN_PlazaLimestone.uasset", 1024),
    ("Firebird/Data/Realm/sky-lighting.v1.json", 512),
]

CATHEDRAL_KIT_ASSETS = [
    ("Firebird/ArtKitV01/Cathedral/SM_CATH_GothicNaveBay.uasset", 4096),
    ("Firebird/ArtKitV01/Cathedral/SM_CATH_ClerestoryBay.uasset", 4096),
    ("Firebird/ArtKitV01/Cathedral/SM_CATH_VaultRibArch.uasset", 4096),
    ("Firebird/ArtKitV01/Cathedral/SM_CATH_RoseFacade.uasset", 4096),
    ("Firebird/ArtKitV01/Cathedral/SM_CATH_BellTower.uasset", 4096),
    ("Firebird/ArtKitV01/Cathedral/SM_CATH_PipeOrgan.uasset", 4096),
    ("Firebird/ArtKitV01/Cathedral/SM_CATH_RingChandelier.uasset", 4096),
    ("Firebird/Materials/Cathedral/M_CATH_Limestone.uasset", 1024),
    ("Firebird/Materials/Cathedral/M_CATH_MarbleFloor.uasset", 1024),
    ("Firebird/Materials/Cathedral/M_CATH_StainedGlass.uasset", 1024),
    ("Firebird/Data/Levels/cathedral.json", 512),
]

ROTUNDA_KIT_ASSETS = [
    ("Firebird/ArtKitV01/Rotunda/SM_ROT_OculusDome.uasset", 4096),
    ("Firebird/ArtKitV01/Rotunda/SM_ROT_CorinthianBay.uasset", 4096),
    ("Firebird/ArtKitV01/Rotunda/SM_ROT_PantheonPortico.uasset", 4096),
    ("Firebird/ArtKitV01/Rotunda/SM_ROT_TriumphalArch.uasset", 4096),
    ("Firebird/ArtKitV01/Rotunda/SM_ROT_CelestialAstrolabe.uasset", 4096),
    ("Firebird/Materials/Rotunda/M_ROT_Travertine.uasset", 1024),
    ("Firebird/Materials/Rotunda/M_ROT_CofferedStone.uasset", 1024),
    ("Firebird/Materials/Rotunda/M_ROT_RadialMarble.uasset", 1024),
    ("Firebird/Data/Levels/rotunda.json", 512),
]

WEAPON_PBR_SETS = [
    ("Packs/PeriodArms/Sixgun", "sixgun"),
    ("Packs/PeriodArms", "lever_rifle"),
    ("Packs/PeriodArms", "coach_gun"),
    ("Packs/PeriodArms", "bolt_rifle"),
    ("Packs/AetherArms", "coil_carbine"),
    ("Packs/AetherArms", "sun_lance"),
]

HAND_ASSETS = [
    ("Firebird/ArtKitV01/Meshes/SM_FB_LeatherHand.uasset", 1024),
    ("Firebird/ArtKitV01/Materials/M_FB_LeatherGlove.uasset", 1024),
    ("Firebird/ArtKitV01/Materials/M_FB_HeroSleeve.uasset", 1024),
    ("Firebird/ArtKitV01/Textures/T_LH_Color.uasset", 4096),
    ("Firebird/ArtKitV01/Textures/T_LH_Normal.uasset", 4096),
    ("Firebird/ArtKitV01/Textures/T_LH_ORM.uasset", 4096),
]

ENEMY_ASSETS = [
    ("FirebirdMen/SK_FB_Torchman.uasset", 4096),
    ("FirebirdMen/SK_FB_Warden.uasset", 4096),
    ("FirebirdMen/M_FB_Man.uasset", 1024),
    ("FirebirdMen/T_TM_Color.uasset", 4096),
    ("FirebirdMen/T_TM_Normal.uasset", 4096),
    ("FirebirdMen/T_TM_ORM.uasset", 4096),
    ("Firebird/BadGuys/SK_FB_ClockHound.uasset", 4096),
    ("Firebird/BadGuys/M_BG_ClockHound.uasset", 1024),
    ("Firebird/BadGuys/T_CH_Color.uasset", 4096),
    ("Firebird/BadGuys/T_CH_Normal.uasset", 4096),
    ("Firebird/BadGuys/T_CH_ORM.uasset", 4096),
]

# Production Ashgate district builders that must load canonical /Game/Firebird/Materials/Town/M_TW_*
# rather than creating flat Constant3Vector architectural materials.
ASHGATE_DISTRICT_BUILDERS = [
    "tools/editor/build_twin_yards.py",
    "tools/editor/build_subway.py",
    "tools/editor/build_canton.py",
    "tools/editor/build_harbor.py",
]

FORBIDDEN_FLAT_MAT_KEYS = {
    "stone", "darkstone", "floor", "street", "trim", "cellar",
    "skyline", "wood", "cloth", "carpet", "copper", "brass", "iron",
}

LOG_ERROR_PATTERNS = [
    ("shader_compile_fail", re.compile(r"Failed to compile(?:\s+Material|\s+default material)", re.IGNORECASE)),
    ("default_material_fallback", re.compile(r"(?:falling back to|using)\s+(?:DefaultMaterial|WorldGridMaterial)", re.IGNORECASE)),
    ("ember_default_material", re.compile(r"Ember(Beam|Plank).*([Ff]ailed to compile|default material)")),
    ("weapon_model_missing", re.compile(r"FB_WEAPON_MODEL_MISSING")),
    ("art_missing", re.compile(r"FB_ART missing")),
    ("style_fallback", re.compile(r"FB_STYLE_FALLBACK")),
    ("sky_lighting_fallback", re.compile(r"FB_SKY_LIGHTING fallback defaults used")),
]


def check_file(rel_path: str, min_bytes: int, errors: list, passed: list):
    p = CONTENT / rel_path
    if not p.exists():
        errors.append(f"MISSING asset: engine/Content/{rel_path}")
        return
    sz = p.stat().st_size
    if sz < min_bytes:
        errors.append(f"TINY/CORRUPT asset ({sz} B < {min_bytes} B): engine/Content/{rel_path}")
        return
    passed.append(rel_path)


def check_district_builders(errors: list, passed: list):
    # Matches M["stone"] = make_mat(...) where key is an architectural surface
    flat_re = re.compile(r'M\[\s*["\']([a-z_]+)["\']\s*\]\s*=\s*make_mat\(')
    for rel in ASHGATE_DISTRICT_BUILDERS:
        p = ROOT / rel
        if not p.exists():
            errors.append(f"MISSING district builder: {rel}")
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        if "/Game/Firebird/Materials/Town" not in text or "M_TW_" not in text:
            errors.append(f"STYLE REGRESSION in {rel}: does not load canonical /Game/Firebird/Materials/Town/M_TW_* materials")
        bad_keys = sorted({m.group(1) for m in flat_re.finditer(text) if m.group(1) in FORBIDDEN_FLAT_MAT_KEYS})
        if bad_keys:
            errors.append(
                f"STYLE REGRESSION in {rel}: flat Constant3Vector make_mat() used for architectural surface(s): {', '.join(bad_keys)}"
            )
        else:
            passed.append(f"builder:{rel}")


def check_capture_log(log_path: Path, errors: list, passed: list):
    if not log_path.exists():
        errors.append(f"Log file not found: {log_path}")
        return
    text = log_path.read_text(encoding="utf-8", errors="replace")
    hits = 0
    for tag, pat in LOG_ERROR_PATTERNS:
        matches = [line.strip() for line in text.splitlines() if pat.search(line)]
        if matches:
            hits += len(matches)
            sample = matches[0][:180]
            errors.append(f"LOG REGRESSION [{tag}] ({len(matches)}x) in {log_path.name}: {sample}")
    if hits == 0:
        passed.append(f"log:{log_path.name}")


def check_sky_lighting_law(errors: list, passed: list):
    """Enforce the True-Earth Single Sky-Clock & 1900K Candlelight Law (never modern LED white)."""
    p = CONTENT / "Firebird" / "Data" / "Realm" / "sky-lighting.v1.json"
    if not p.exists():
        errors.append("MISSING sky-lighting contract: engine/Content/Firebird/Data/Realm/sky-lighting.v1.json")
        return
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as ex:
        errors.append(f"INVALID JSON in sky-lighting.v1.json: {ex}")
        return
    if data.get("schema") != "gamesos/sky-lighting/v1":
        errors.append(f"BAD sky-lighting schema: {data.get('schema')}")
        return
    candle = data.get("candlelight", {})
    col = candle.get("color", [])
    if not (isinstance(col, list) and len(col) == 3):
        errors.append("MISSING candlelight.color [R,G,B] in sky-lighting.v1.json")
        return
    r, g, b = float(col[0]), float(col[1]), float(col[2])
    # 1900K Candlelight Law: warm amber-orange (R >= 0.85, G <= 0.60, B <= 0.25, never blue-white LED)
    if r < 0.85 or g > 0.60 or b > 0.25 or (r - b) < 0.65:
        errors.append(f"CANDLELIGHT LAW VIOLATION in sky-lighting.v1.json: color={col} (must be warm ~1900K amber, never LED white)")
    else:
        passed.append(f"sky_lighting:candlelight_1900K({r:.2f},{g:.2f},{b:.2f})")
    stops = data.get("stops", [])
    if len(stops) < 3:
        errors.append(f"sky-lighting.v1.json needs >= 3 stops (found {len(stops)})")
    else:
        passed.append(f"sky_lighting:stops({len(stops)})")


def check_shots_dir(shots_dir: Path, errors: list, passed: list):
    """Bellwake / Capture-Game-Previews pixel-variance & hour-aware luminance guard."""
    if not shots_dir.exists():
        errors.append(f"Shots directory not found: {shots_dir}")
        return
    pngs = sorted(shots_dir.glob("*.png"))
    if not pngs:
        errors.append(f"No PNG screenshots found in {shots_dir}")
        return
    try:
        from PIL import Image
        import numpy as np
    except Exception as ex:
        errors.append(f"PIL/numpy unavailable for pixel variance gate: {ex}")
        return
    for png in pngs:
        try:
            arr = np.asarray(Image.open(png).convert("RGB"), dtype=np.float32) / 255.0
            if arr.shape[0] < 128 or arr.shape[1] < 128:
                errors.append(f"SHOT TINY ({arr.shape[1]}x{arr.shape[0]}): {png.name}")
                continue
            lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
            mean_l = float(np.mean(lum))
            std_l = float(np.std(lum))
            low_name = png.name.lower()
            # Hour-aware luminance floors so a stone/albedo change can never silently crush Day/Dawn/Dusk to black.
            min_mean = 0.015
            if "day" in low_name and "night" not in low_name and "vault" not in low_name and "subway" not in low_name:
                min_mean = 0.14
            elif ("dawn" in low_name or "dusk" in low_name) and "vault" not in low_name and "subway" not in low_name:
                min_mean = 0.055
            elif "night" in low_name and "vault" not in low_name:
                min_mean = 0.025
            if std_l < 0.038:
                errors.append(f"SHOT FLAT/BLOCKED (std_lum={std_l:.3f} < 0.038, mean={mean_l:.3f}): {png.name}")
            elif mean_l < min_mean:
                errors.append(f"SHOT TOO DARK (mean_lum={mean_l:.3f} < {min_mean:.3f}): {png.name}")
            elif mean_l > 0.94:
                errors.append(f"SHOT CLIPPED WHITE (mean_lum={mean_l:.3f} > 0.94): {png.name}")
            else:
                passed.append(f"shot:{png.name}(mean={mean_l:.2f},std={std_l:.2f})")
        except Exception as ex:
            errors.append(f"SHOT UNREADABLE ({png.name}): {ex}")


def main() -> int:
    ap = argparse.ArgumentParser(description="FIREBIRD Styling & Texture Regression Gate")
    ap.add_argument("--log", type=str, default="", help="Optional UE capture game.log to audit for material/texture fallbacks")
    ap.add_argument("--shots-dir", type=str, default="", help="Optional UE capture directory to audit PNG luminance & variance")
    ap.add_argument("--log-only", action="store_true", help="Only audit --log / --shots-dir (skip static asset checks)")
    args = ap.parse_args()

    errors = []
    passed = []

    if not args.log_only:
        for mat in CANONICAL_TOWN_MATS:
            check_file(f"Firebird/Materials/Town/{mat}.uasset", 1024, errors, passed)

        for folder, name in WEAPON_PBR_SETS:
            check_file(f"Firebird/{folder}/M_{name}.uasset", 1024, errors, passed)
            for suf in ("albedo", "normal", "orm"):
                check_file(f"Firebird/{folder}/T_{name}_{suf}.uasset", 4096, errors, passed)

        for rel, min_b in HAND_ASSETS:
            check_file(rel, min_b, errors, passed)

        for rel, min_b in ENEMY_ASSETS:
            check_file(rel, min_b, errors, passed)

        for rel, min_b in MARBLE_KIT_ASSETS:
            check_file(rel, min_b, errors, passed)

        for rel, min_b in BARCELONA_KIT_ASSETS:
            check_file(rel, min_b, errors, passed)

        for rel, min_b in CATHEDRAL_KIT_ASSETS:
            check_file(rel, min_b, errors, passed)

        for rel, min_b in ROTUNDA_KIT_ASSETS:
            check_file(rel, min_b, errors, passed)

        check_district_builders(errors, passed)

    check_sky_lighting_law(errors, passed)

    if args.log:
        check_capture_log(Path(args.log), errors, passed)

    if args.shots_dir:
        check_shots_dir(Path(args.shots_dir), errors, passed)

    if errors:
        print(f"FB_STYLE_GATE FAIL ({len(errors)} failed, {len(passed)} passed):")
        for e in errors:
            print("  FAIL:", e)
        return 1

    print(f"FB_STYLE_GATE PASS ({len(passed)} checks, 0 failed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
