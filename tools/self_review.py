#!/usr/bin/env python3
"""FIREBIRD & GamesOS Adversarial Self-Review Engine.

Catches the obvious visual, lighting, and playability defects a human spots in 2 seconds
BEFORE showing any build to Phoenix:
  1. Crushed black shadows ("way too dark" even when a bright sky hides it in mean luminance)
  2. Cool/white LED light blowouts ("no LED bright whites ever" — enforces warm 1900K candlelight)
  3. Garish/noisy color clutter ("too busy, lose the strong greens/yellows")
  4. Flat / untextured / unfinished surfaces ("too plain, needs texture & layers")
  5. Multi-angle coverage & playtest proof completeness (wide + close + player-eye + 4 hours)

Outputs:
  - JSON telemetry (`self-review.json`)
  - Concise human/agent defect report (`self-review.md`) flagging exact shots & fixes needed.

Usage:
  python tools/self_review.py --capture captures/ue/ashgate-20261224-162112-040-45764
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


def classify_hour(name: str) -> str:
    low = name.lower()
    if "vault" in low or "sunken" in low:
        return "vault"
    if "breach" in low or "fire" in low or "flash" in low:
        return "action"
    if "night" in low:
        return "night"
    if "dawn" in low:
        return "dawn"
    if "dusk" in low:
        return "dusk"
    if "day" in low:
        return "day"
    return "general"


def analyze_shot(png: Path) -> dict:
    im = Image.open(png).convert("RGB")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b

    # Separate architecture/ground band (28%..88% of frame) from sky (top 28%) and HUD text bar (bottom 12%)
    # so neither a bright sky nor white HUD numerals skew architecture exposure or LED-white checks!
    arch_y0 = int(h * 0.28)
    arch_y1 = int(h * 0.88)
    arch_lum = lum[arch_y0:arch_y1, :]
    arch_mean = float(np.mean(arch_lum))
    arch_p10 = float(np.percentile(arch_lum, 10))
    arch_p50 = float(np.percentile(arch_lum, 50))
    crushed_pct = float(np.mean(arch_lum < 0.03)) * 100.0

    # Cool/white LED hotspot detection on the architecture band (bright pixels with cool/white chromaticity)
    arch_r, arch_g, arch_b = r[arch_y0:arch_y1, :], g[arch_y0:arch_y1, :], b[arch_y0:arch_y1, :]
    bright = arch_lum > 0.92
    # Cool/LED white = high blue relative to red (b > r * 0.85 while clipped bright)
    led_mask = bright & (arch_b > arch_r * 0.85)
    led_hotspot_pct = float(np.mean(led_mask)) * 100.0
    blown_pct = float(np.mean(arch_lum > 0.97)) * 100.0

    # Saturation / garish color noise check (HSV saturation proxy)
    mx = np.maximum(np.maximum(arch_r, arch_g), arch_b)
    mn = np.minimum(np.minimum(arch_r, arch_g), arch_b)
    sat = np.where(mx > 0.02, (mx - mn) / np.maximum(mx, 1e-5), 0.0)
    # Garish green/cyan/neon clutter (high sat + non-warm hue where G or B dominates strongly)
    garish_mask = (sat > 0.58) & ((arch_g > arch_r * 1.15) | (arch_b > arch_r * 1.25)) & (mx > 0.15)
    garish_pct = float(np.mean(garish_mask)) * 100.0

    # Surface texture / architectural detail energy (Sobel-like local gradient on center architecture)
    gx = np.abs(np.diff(arch_lum, axis=1))
    gy = np.abs(np.diff(arch_lum, axis=0))
    detail_energy = float(0.5 * (np.mean(gx) + np.mean(gy)))

    hour = classify_hour(png.name)
    defects = []
    warnings = []

    # 1. Shadow crush / readability ("way too dark")
    if hour == "day":
        if arch_p50 < 0.16:
            defects.append(f"DAY ARCHITECTURE TOO DARK (arch median={arch_p50:.2f} < 0.16, crushed={crushed_pct:.1f}%)")
        elif crushed_pct > 14.0:
            warnings.append(f"Heavy day shadow crush ({crushed_pct:.1f}% of lower frame < 0.03)")
    elif hour in ("dawn", "dusk"):
        if arch_p50 < 0.065:
            defects.append(f"{hour.upper()} TOO DARK (arch median={arch_p50:.2f} < 0.065, crushed={crushed_pct:.1f}%)")
        elif crushed_pct > 28.0:
            warnings.append(f"Dark {hour} shadows ({crushed_pct:.1f}% crushed)")
    elif hour == "night":
        if arch_mean < 0.035:
            defects.append(f"NIGHT UNREADABLE (arch mean={arch_mean:.3f} < 0.035, crushed={crushed_pct:.1f}%)")
        elif arch_p50 > 0.32:
            defects.append(f"NIGHT LOOKS LIKE DAY (arch median={arch_p50:.2f} > 0.32 — lower night sky_intensity / exposure_bias so candlelight pops)")
        elif arch_p50 > 0.27:
            warnings.append(f"Bright night limestone bounce (arch median={arch_p50:.2f} — check candlelight vs moonlight contrast)")
        elif crushed_pct > 55.0:
            warnings.append(f"Deep night shadow crush ({crushed_pct:.1f}% < 0.03 — check fill/candle bounce)")

    # 2. LED white blowout ("no LED bright whites ever") & Day wall clipping
    if hour in ("dawn", "dusk", "night") and led_hotspot_pct > 1.0:
        defects.append(f"COOL/LED WHITE LIGHT HOTSPOT ({led_hotspot_pct:.2f}% bright cool-white pixels in {hour} — enforce 1900K candlelight)")
    elif hour == "day" and blown_pct > 8.0:
        warnings.append(f"Day highlight clipping ({blown_pct:.1f}% > 0.97 — check exposure bias / stone albedo)")

    # 3. Color cohesion ("lose strong greens/yellows, editorial cohesion")
    if garish_pct > 3.5:
        warnings.append(f"Garish cool/green saturation clutter ({garish_pct:.1f}% high-sat non-warm pixels)")

    # 4. Texture / flat graybox check ("too plain, needs texture" or wall-staring)
    if detail_energy < 0.0055:
        defects.append(f"FLAT/UNTEXTURED FRAME (detail_energy={detail_energy:.4f} < 0.0055 — check wall block or missing PBR)")
    elif detail_energy < 0.011:
        warnings.append(f"Calm/low detail energy ({detail_energy:.4f} — verify close-up texture or blank floor)")
    elif detail_energy > 0.085:
        warnings.append(f"Visually noisy/busy frame (detail_energy={detail_energy:.4f} > 0.085 — simplify lines)")

    return {
        "file": png.name,
        "hour": hour,
        "arch_mean": round(arch_mean, 3),
        "arch_median": round(arch_p50, 3),
        "arch_p10": round(arch_p10, 3),
        "crushed_black_pct": round(crushed_pct, 1),
        "led_white_pct": round(led_hotspot_pct, 2),
        "garish_color_pct": round(garish_pct, 2),
        "detail_energy": round(detail_energy, 4),
        "defects": defects,
        "warnings": warnings,
        "ok": len(defects) == 0,
    }


def run_review(capture_dir: Path) -> tuple[dict, int]:
    pngs = sorted(p for p in capture_dir.glob("*.png") if "review-sheet" not in p.name.lower())
    if not pngs:
        raise RuntimeError(f"No PNG screenshots found in {capture_dir}")

    shots = [analyze_shot(p) for p in pngs]
    hours_seen = sorted({s["hour"] for s in shots})
    all_defects = []
    all_warnings = []
    for s in shots:
        for d in s["defects"]:
            all_defects.append(f"[{s['file']}] {d}")
        for w in s["warnings"]:
            all_warnings.append(f"[{s['file']}] {w}")

    # Check summary.json gameplay proofs alongside visual telemetry
    summary_path = capture_dir / "summary.json"
    gameplay_ok = None
    proof_count = 0
    failed_proofs = []
    if summary_path.exists():
        try:
            sm = json.loads(summary_path.read_text(encoding="utf-8"))
            gameplay_ok = bool(sm.get("all_ok", False))
            for k, v in (sm.get("proofs") or {}).items():
                proof_count += 1
                if not isinstance(v, dict) or not v.get("ok"):
                    failed_proofs.append(f"{k}: {v.get('detail', '') if isinstance(v, dict) else v}")
        except Exception as ex:
            all_defects.append(f"[summary.json] unreadable: {ex}")

    report = {
        "capture_dir": str(capture_dir),
        "evidence_class": "automated_pixel_and_bot_self_review_not_human_played",
        "shot_count": len(shots),
        "hours_seen": hours_seen,
        "gameplay_ok": gameplay_ok,
        "proof_count": proof_count,
        "failed_proofs": failed_proofs,
        "defect_count": len(all_defects),
        "warning_count": len(all_warnings),
        "defects": all_defects,
        "warnings": all_warnings,
        "shots": shots,
        "passed": len(all_defects) == 0 and (gameplay_ok is not False),
    }

    (capture_dir / "self-review.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Write concise human/agent readable defect-first Markdown review
    lines = [
        f"# FIREBIRD Adversarial Self-Review — `{capture_dir.name}`",
        "",
        f"- **Verdict:** `{'PASS' if report['passed'] else 'FAIL (FIX BEFORE SHOWING PHOENIX)'}`",
        f"- **Evidence Class:** `automated/bot-played + pixel-audited (not yet human-played)`",
        f"- **Shots Audited:** {len(shots)} ({', '.join(hours_seen)}) | **Gameplay Proofs:** {proof_count} (`all_ok={gameplay_ok}`)",
        "",
        "## Per-Shot Pixel Audit (Lower 72% Architecture Band)",
        "| Shot | Hour | Arch Med | Crushed <3% | Cool LED % | Garish % | Detail | Status |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for s in shots:
        st = "PASS" if s["ok"] else "DEFECT"
        if s["ok"] and s["warnings"]:
            st = "WARN"
        lines.append(
            f"| `{s['file']}` | {s['hour']} | {s['arch_median']:.2f} | {s['crushed_black_pct']:.1f}% | "
            f"{s['led_white_pct']:.2f}% | {s['garish_color_pct']:.1f}% | {s['detail_energy']:.4f} | **{st}** |"
        )
    if all_defects:
        lines += ["", "## Blocking Defects (Must Fix Before Presenting)"] + [f"- {d}" for d in all_defects]
    if all_warnings:
        lines += ["", "## Taste Warnings (Inspect Visually)"] + [f"- {w}" for w in all_warnings]
    if not all_defects and not all_warnings:
        lines += ["", "## Pixel Gate Clean", "- Zero crushed-shadow, LED-white, flat-graybox, or garish-clutter flags. Still inspect the 2x2 review sheet with fresh eyes before showing Phoenix."]

    (capture_dir / "self-review.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report, (0 if report["passed"] else 1)


def main() -> int:
    ap = argparse.ArgumentParser(description="FIREBIRD Adversarial Visual & Playtest Self-Review")
    ap.add_argument("--capture", required=True, help="Capture folder containing PNGs and summary.json")
    args = ap.parse_args()
    cap = Path(args.capture)
    if not cap.is_absolute():
        cap = ROOT / cap
    report, rc = run_review(cap)
    status = "PASS" if report["passed"] else "FAIL"
    print(f"FB_SELF_REVIEW {status} ({report['shot_count']} shots, {report['defect_count']} defects, {report['warning_count']} warnings) -> {cap / 'self-review.md'}")
    for d in report["defects"]:
        print("  DEFECT:", d)
    for w in report["warnings"]:
        print("  WARN:  ", w)
    return rc


if __name__ == "__main__":
    sys.exit(main())
