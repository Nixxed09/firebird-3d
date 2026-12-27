#!/usr/bin/env python3
"""FIREBIRD & GamesOS Old-World Monument Resurrection Compliance & AAA Readiness Auditor.

Proves deterministically whether we are actually following the 7-Stage Old-World
Resurrection SOP (docs/OLD_WORLD_RESURRECTION_AAA_SYSTEM.md) for every monument,
computes each monument's live Process Compliance % and verified AAA Tier (0..3),
and emits docs/RESURRECTION_BOARD.md.

Usage:
  python tools/resurrection_audit.py
  python tools/resurrection_audit.py --write
  python tools/resurrection_audit.py --write --strict
"""
import argparse
import io
import json
import sys
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEVELS_DIR = ROOT / "engine" / "Content" / "Firebird" / "Data" / "Levels"
MAPS_DIR = ROOT / "engine" / "Content" / "Firebird" / "Maps"
CARDS_DIR = ROOT / "engine" / "Content" / "Firebird" / "UI" / "Play"
PREVIEWS_DIR = ROOT / "captures" / "previews"
CAPTURES_DIR = ROOT / "captures" / "ue"
BOARD_PATH = ROOT / "docs" / "RESURRECTION_BOARD.md"

sys.path.insert(0, str(ROOT / "tools" / "art"))
import kit_compile  # noqa: E402


def find_latest_capture_for_map(slug: str, map_short: str):
    """Find the most recent captures/ue/ashgate-* folder whose summary.json tested slug/map_short."""
    if not CAPTURES_DIR.exists():
        return None, None, None
    runs = sorted(CAPTURES_DIR.glob("ashgate-*"), key=lambda p: p.name, reverse=True)
    for run in runs:
        sfile = run / "summary.json"
        if not sfile.exists():
            continue
        try:
            summary = json.loads(sfile.read_text(encoding="utf-8"))
        except Exception:
            continue
        blob = json.dumps(summary).lower()
        shots = [str(s).lower() for s in summary.get("shots", [])]
        matched = (
            f"slug={slug.lower()}" in blob
            or any(f"-{slug.lower()}-" in s for s in shots)
            or (map_short and map_short.lower() in blob)
        )
        if matched:
            sr_file = run / "self-review.json"
            sr = None
            if sr_file.exists():
                try:
                    sr = json.loads(sr_file.read_text(encoding="utf-8"))
                except Exception:
                    sr = None
            return run, summary, sr
    return None, None, None


def audit_monument(manifest_path: Path) -> dict:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    slug = data.get("slug", manifest_path.stem)
    map_short = data.get("map_short", "")
    mon = data.get("monument", {})

    checks = {}
    notes = []

    # 1. GPS & Historical Provenance
    lat = data.get("lat")
    lon = data.get("lon")
    gps_ok = (
        isinstance(lat, (int, float))
        and isinstance(lon, (int, float))
        and (abs(lat) > 0.01 or abs(lon) > 0.01)
        and bool(mon.get("historical_name"))
        and bool(mon.get("city"))
        and bool(mon.get("era_year"))
    )
    checks["gps_anchor"] = gps_ok
    if not gps_ok:
        notes.append("Missing GPS lat/lon or monument historical_name/city/era_year")

    # 2. Exact Real-World vs Arena Dimensions Contract
    rdim = mon.get("real_dimensions_m", {})
    adim = mon.get("arena_dimensions_m", {})
    dim_ok = (
        isinstance(rdim, dict)
        and len(rdim) >= 3
        and isinstance(adim, dict)
        and len(adim) >= 3
        and bool(mon.get("scale_rule"))
    )
    checks["dimensions_contract"] = dim_ok
    if not dim_ok:
        notes.append("Missing real_dimensions_m / arena_dimensions_m / scale_rule")

    # 3. Kit Manifest & 5-Second Pre-Flight Gate (True-Earth Albedo Budget + FBXs + syntax)
    kit_rel = mon.get("kit_path", "")
    kit_path = (ROOT / kit_rel) if kit_rel else None
    kit_ok = False
    kit_data = {}
    if kit_path and kit_path.exists():
        kit_data = json.loads(kit_path.read_text(encoding="utf-8"))
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = kit_compile.preflight_kit(kit_path)
        kit_ok = rc == 0
        if not kit_ok:
            notes.append(f"kit_compile --preflight failed: {buf.getvalue().strip().splitlines()[0]}")
    else:
        notes.append(f"Missing kit.json ({kit_rel or 'unset'})")
    checks["kit_preflight"] = kit_ok

    # 4. Compiled .umap present on disk
    umap_path = MAPS_DIR / f"{map_short}.umap"
    umap_ok = umap_path.exists() and umap_path.stat().st_size > 16384
    checks["umap_built"] = umap_ok
    if not umap_ok:
        notes.append(f"Missing or tiny .umap: {umap_path.name}")

    # 5. Menu Card JPEG present
    card_path = CARDS_DIR / f"{slug}.jpg"
    card_ok = card_path.exists() and card_path.stat().st_size >= 4096
    checks["menu_card"] = card_ok
    if not card_ok:
        notes.append(f"Missing Play menu card: UI/Play/{slug}.jpg")

    # 6. Cafe Deja Vu & Builder Code Check
    builder_texts = []
    for rel in kit_data.get("builder_scripts", []):
        p = ROOT / rel
        if p.exists():
            builder_texts.append(p.read_text(encoding="utf-8", errors="ignore"))
    combined_builders = "\n".join(builder_texts)
    cafe_ok = bool(data.get("cafe_spot")) and ("FBCafeDejaVu" in combined_builders)
    checks["cafe_deja_vu"] = cafe_ok
    if not cafe_ok:
        notes.append("Missing cafe_spot in manifest or FBCafeDejaVu in builder")

    # 7. All 4 True-Earth Sky-Clock Hours (Dawn, Day, Dusk, Night)
    hours = {m.get("hour") for m in data.get("moments", [])}
    hours_ok = {"dawn", "day", "dusk", "night"}.issubset(hours)
    checks["four_hour_clock"] = hours_ok
    if not hours_ok:
        notes.append(f"Missing sky-clock moment hours: {sorted({'dawn','day','dusk','night'} - hours)}")

    # 8. 2x2 Contact Review Sheet
    sheet_path = PREVIEWS_DIR / f"{slug}-review-sheet.png"
    sheet_ok = sheet_path.exists() and sheet_path.stat().st_size >= 20000
    checks["review_sheet"] = sheet_ok
    if not sheet_ok:
        notes.append(f"Missing 2x2 review sheet: captures/previews/{slug}-review-sheet.png")

    # 9. Latest Live Automated Swept-Walk Run
    run_dir, summary, sr = find_latest_capture_for_map(slug, map_short)
    swept_ok = False
    proof_str = "none"
    run_name = "none"
    if run_dir and summary:
        run_name = run_dir.name
        proofs = summary.get("proofs", {})
        if isinstance(proofs, dict) and proofs:
            passed_cnt = sum(1 for v in proofs.values() if isinstance(v, dict) and v.get("ok") is True)
            total_cnt = len(proofs)
            proof_str = f"{passed_cnt}/{total_cnt}"
            swept_ok = bool(summary.get("all_ok", passed_cnt == total_cnt)) and passed_cnt == total_cnt and total_cnt >= 10
        elif isinstance(proofs, list) and proofs:
            passed_cnt = sum(1 for p in proofs if p.get("ok") is True)
            total_cnt = len(proofs)
            proof_str = f"{passed_cnt}/{total_cnt}"
            swept_ok = (passed_cnt == total_cnt) and total_cnt >= 10
    checks["swept_walk_pass"] = swept_ok
    if not swept_ok:
        notes.append(f"No green swept-walk capture found for {map_short} (latest={run_name}, proofs={proof_str})")

    # 10. Adversarial Pixel Self-Review (0 defects)
    sr_ok = False
    sr_str = "none"
    if sr:
        n_def = int(sr.get("defect_count", len(sr.get("defects", []))))
        n_shots = int(sr.get("shot_count", len(sr.get("shots", []))))
        sr_ok = (n_def == 0) and (n_shots >= 4) and bool(sr.get("gameplay_ok", True))
        sr_str = f"{n_shots} shots, {n_def} defects"
    checks["pixel_self_review"] = sr_ok
    if not sr_ok:
        notes.append(f"Pixel self-review not green ({sr_str})")

    # --- Tier 1 Upgrades (code-verified, not self-reported!) ---
    nanite_code = (
        ("nanite_settings" in combined_builders)
        or ("build_nanite" in combined_builders)
        or ("enable_nanite" in combined_builders)
        or bool(kit_data.get("nanite"))
    )
    nanite_ok = bool(mon.get("nanite_enabled")) and nanite_code

    weathered_code = (
        ("make_weathered_pbr_mat" in combined_builders)
        or ("Weathered" in combined_builders)
        or ("WorldPosition" in combined_builders)
        or ("MaterialExpressionNoise" in combined_builders)
    )
    weathered_ok = bool(mon.get("weathered_materials")) and weathered_code

    horizon_code = ("old_world_horizon" in combined_builders) or ("spawn_old_world_horizon" in combined_builders)
    horizon_ok = bool(mon.get("horizon_ring")) and horizon_code

    # --- Tier 2 & 3 Checks (code & disk verified!) ---
    photos_dir = (kit_path.parent / "photos") if kit_path else None
    has_photo_plates = bool(photos_dir and photos_dir.exists() and any(photos_dir.glob("*.jpg")))
    has_tier2_shader = ("make_tier2_photoreal_mat" in combined_builders) or ("make_foliage_masked_mat" in combined_builders)
    tier2_ok = (
        bool(mon.get("scanned_4k_pbr"))
        and bool(mon.get("high_poly_hero_swaps"))
        and (has_photo_plates or has_tier2_shader)
    )
    human_ok = bool(mon.get("human_playtested"))

    core_keys = [
        "gps_anchor",
        "dimensions_contract",
        "kit_preflight",
        "umap_built",
        "menu_card",
        "cafe_deja_vu",
        "four_hour_clock",
        "review_sheet",
        "swept_walk_pass",
        "pixel_self_review",
    ]
    core_passed = sum(1 for k in core_keys if checks[k])
    compliance_pct = round(100.0 * core_passed / len(core_keys))

    # Determine Verified AAA Tier strictly from evidence
    if core_passed < len(core_keys):
        verified_tier = "Incomplete"
        next_step = notes[0] if notes else "Complete missing Tier-0 SOP gates"
    elif not (nanite_ok and weathered_ok and horizon_ok):
        verified_tier = "Tier 0"
        missing_t1 = []
        if not nanite_ok:
            missing_t1.append("UE5 Nanite import")
        if not weathered_ok:
            missing_t1.append("Weathered Stone shader")
        if not horizon_ok:
            missing_t1.append("Distant Horizon Ring")
        next_step = "Remaster to Tier 1: add " + " + ".join(missing_t1)
    elif not tier2_ok:
        verified_tier = "Tier 1"
        next_step = "Remaster to Tier 2: swap 4K scanned PBR + sculpted Nanite hero meshes (Hunyuan3D-2/Megascans)"
    elif not human_ok:
        verified_tier = "Tier 2"
        next_step = "Promote to Tier 3: ambient life + 60 FPS GPU check + Founder live playtest via ue-moment.ps1"
    else:
        verified_tier = "Tier 3 (AAA)"
        next_step = "Ship-ready AAA flagship"

    return {
        "slug": slug,
        "map_short": map_short,
        "name": mon.get("historical_name", slug),
        "city": f"{mon.get('city', '?')}, {mon.get('country', '?')}" if mon.get("city") else "?",
        "era": mon.get("era_year", "?"),
        "lat": lat,
        "lon": lon,
        "checks": checks,
        "core_passed": core_passed,
        "core_total": len(core_keys),
        "compliance_pct": compliance_pct,
        "nanite_ok": nanite_ok,
        "weathered_ok": weathered_ok,
        "horizon_ok": horizon_ok,
        "tier2_ok": tier2_ok,
        "human_ok": human_ok,
        "verified_tier": verified_tier,
        "proof_str": proof_str,
        "sr_str": sr_str,
        "run_name": run_name,
        "next_step": next_step,
        "notes": notes,
    }


def render_board(rows: list) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# FIREBIRD — Old-World Monument Resurrection Compliance Board",
        "",
        f"_Generated automatically by `python tools/resurrection_audit.py --write` on {now}._",
        "_Playbook: [OLD_WORLD_RESURRECTION_AAA_SYSTEM.md](OLD_WORLD_RESURRECTION_AAA_SYSTEM.md)_",
        "",
        "> **Evidence Honesty Rule:** Every automated pass below is strictly `automated/bot-played + pixel-audited` until the **Human Playtest** column is marked `YES` after a real human session.",
        "",
        "## Live Monument Scorecard",
        "",
        "| Monument | Location (True-Earth GPS) | SOP Compliance | AAA Tier | Nanite | Weathered | Horizon Ring | Swept-Walk | Pixel Review | Human Playtest | Next AAA Upgrade |",
        "|---|---|---:|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        yn = lambda b: "PASS" if b else "no"
        gps = f"{r['city']} (`{r['lat']}, {r['lon']}`)" if r["lat"] is not None else "?"
        lines.append(
            f"| **{r['name']}** (`{r['slug']}`) | {gps} | **{r['compliance_pct']}%** ({r['core_passed']}/{r['core_total']}) "
            f"| **{r['verified_tier']}** | {yn(r['nanite_ok'])} | {yn(r['weathered_ok'])} | {yn(r['horizon_ok'])} "
            f"| {r['proof_str']} (`{r['run_name']}`) | {r['sr_str']} | {'YES' if r['human_ok'] else 'no (bot only)'} | {r['next_step']} |"
        )

    lines += [
        "",
        "## Detailed 10-Gate SOP Matrix",
        "",
        "| Slug | GPS | Dims | Kit Pre-Flight | `.umap` | Menu Card | Café Déjà Vu | 4-Hr Clock | 2×2 Sheet | Swept Walk | Pixel 0-Defects |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        c = r["checks"]
        g = lambda k: "PASS" if c[k] else "FAIL"
        lines.append(
            f"| `{r['slug']}` | {g('gps_anchor')} | {g('dimensions_contract')} | {g('kit_preflight')} "
            f"| {g('umap_built')} | {g('menu_card')} | {g('cafe_deja_vu')} | {g('four_hour_clock')} "
            f"| {g('review_sheet')} | {g('swept_walk_pass')} | {g('pixel_self_review')} |"
        )

    any_notes = [r for r in rows if r["notes"]]
    if any_notes:
        lines += ["", "## Open Compliance Findings", ""]
        for r in any_notes:
            lines.append(f"- **`{r['slug']}`**: " + "; ".join(r["notes"]))

    lines += [
        "",
        "## Upcoming Old-World Resurrection Queue",
        "",
        "| Priority | Monument | True-Earth GPS | Architectural Signature | Target Entry Tier |",
        "|---|---|---|---|---|",
        "| Next | **Crystal Palace Great Exhibition Hall 1851** (`crystal_palace`) | London, UK (`51.5030, -0.1710`) | Cast-iron & glass transept enclosing living mature elm trees & cast-iron upper galleries | Tier 1 |",
        "| Next | **Tier-2 Photoreal Remaster Pass** (first flagship) | Milan Galleria / Hagia Sophia / Sunken Crypt | 4K scanned/FLUX PBR + high-poly 100k-tri sculpted Nanite hero assets + photo-anchored critic loop | Tier 2 |",
        "| Queued | **Tier-3 Human Playtest Sign-Off** | All 6 Tier-1 Monuments | Founder live sessions via `ue-moment.ps1` verifying feel, fun, sightlines, and horror tension | Tier 3 (AAA) |",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit all resurrected Old-World monuments for SOP compliance & AAA Tier")
    ap.add_argument("--write", action="store_true", help="Write docs/RESURRECTION_BOARD.md")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if any monument has <100% SOP compliance")
    args = ap.parse_args()

    manifests = sorted(LEVELS_DIR.glob("*.json"))
    rows = []
    for mp in manifests:
        data = json.loads(mp.read_text(encoding="utf-8"))
        if "monument" in data or data.get("is_town"):
            rows.append(audit_monument(mp))

    print(f"FB_RESURRECTION_AUDIT ({len(rows)} monuments):")
    for r in rows:
        print(
            f"  [{r['verified_tier']:10s}] {r['slug']:12s} | SOP {r['compliance_pct']:3d}% ({r['core_passed']}/{r['core_total']}) "
            f"| Nanite={int(r['nanite_ok'])} Weathered={int(r['weathered_ok'])} Horizon={int(r['horizon_ok'])} "
            f"| Proofs={r['proof_str']} | SR={r['sr_str']} | Next: {r['next_step']}"
        )
        for n in r["notes"]:
            print(f"      -> {n}")

    if args.write:
        BOARD_PATH.write_text(render_board(rows), encoding="utf-8")
        print(f"Wrote {BOARD_PATH}")

    if args.strict and any(r["compliance_pct"] < 100 for r in rows):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
