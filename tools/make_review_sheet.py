#!/usr/bin/env python3
"""FIREBIRD 15-Second 2x2 Visual Review Sheet Generator.

Stitches Dawn / Day / Dusk / Night screenshots from a capture folder (or preview set)
into ONE clean 1920x1140 contact sheet with luminance telemetry and exact
`.\\tools\\ue-moment.ps1` playtest jump commands stamped on the frame.

Usage:
  python tools/make_review_sheet.py --capture captures/ue/ashgate-... --slug barcelona --title "BARCELONA - PLACA REIAL 1888"
  python tools/make_review_sheet.py --previews barcelona
"""
import argparse
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PREVIEWS = ROOT / "captures" / "previews"


def load_font(size: int):
    for cand in (
        "C:/Windows/Fonts/georgia.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ):
        p = Path(cand)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                pass
    return ImageFont.load_default()


def find_hour_shots(capture_dir: Path) -> list[tuple[str, str, Path]]:
    """Find best matching (label, moment_suffix, path) for Dawn, Day, Dusk, Night."""
    pngs = sorted(capture_dir.glob("*.png"))
    slots = [
        ("DAWN  (05:12 SOLAR)", "dawn", ("dawn",)),
        ("DAY   (13:00 SOLAR)", "day", ("day",)),
        ("DUSK  (18:36 SOLAR)", "dusk", ("dusk",)),
        ("NIGHT (23:00 MOON)", "night", ("night", "breach")),
    ]
    found = []
    used = set()
    for label, suffix, keys in slots:
        pick = None
        for key in keys:
            for p in pngs:
                if p in used:
                    continue
                if key in p.name.lower() and "breach" not in p.name.lower():
                    pick = p
                    break
            if pick:
                break
        if not pick:
            for key in keys:
                for p in pngs:
                    if p not in used and key in p.name.lower():
                        pick = p
                        break
                if pick:
                    break
        if pick:
            used.add(pick)
            found.append((label, suffix, pick))
    # Fallback: fill remaining slots from any unused PNGs
    for p in pngs:
        if len(found) >= 4:
            break
        if p not in used:
            used.add(p)
            found.append((p.stem.upper(), "day", p))
    return found[:4]


def lum_stats(img: Image.Image) -> tuple[float, float]:
    arr = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    return float(np.mean(lum)), float(np.std(lum))


def build_sheet(shots: list[tuple[str, str, Path]], slug: str, title: str, out_path: Path, source_note: str):
    if not shots:
        raise RuntimeError("No PNG screenshots found to assemble review sheet.")

    tile_w, tile_h = 928, 522
    pad = 20
    header_h = 84
    footer_h = 44
    cols = 2
    rows = 2 if len(shots) > 2 else 1
    sheet_w = pad * (cols + 1) + tile_w * cols
    sheet_h = header_h + pad * (rows + 1) + tile_h * rows + footer_h

    canvas = Image.new("RGB", (sheet_w, sheet_h), (18, 17, 15))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(30)
    f_sub = load_font(17)
    f_tag = load_font(18)
    f_meta = load_font(15)

    # Header bar (warm museum charcoal + antique brass rule)
    draw.rectangle([0, 0, sheet_w, header_h], fill=(24, 22, 19))
    draw.rectangle([0, header_h - 3, sheet_w, header_h], fill=(188, 148, 86))
    draw.text((pad, 14), f"FIREBIRD REVIEW SHEET  •  {title}", fill=(242, 232, 212), font=f_title)
    jump_cmd = f"Play live: .\\tools\\ue-moment.ps1 {slug}_day   (press H in-game to cycle Dawn / Day / Dusk / Night)"
    draw.text((pad, 52), jump_cmd, fill=(214, 178, 118), font=f_sub)

    for idx, (label, suffix, path) in enumerate(shots):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tile_w + pad)
        y0 = header_h + pad + r * (tile_h + pad)
        im = Image.open(path).convert("RGB")
        mean_l, std_l = lum_stats(im)
        im_fit = im.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        canvas.paste(im_fit, (x0, y0))
        draw.rectangle([x0, y0, x0 + tile_w - 1, y0 + tile_h - 1], outline=(146, 118, 74), width=2)

        # Clean bottom pill ribbon inside tile
        bar_h = 34
        overlay = Image.new("RGBA", (tile_w, bar_h), (14, 13, 11, 210))
        canvas.paste(Image.alpha_composite(
            canvas.crop((x0, y0 + tile_h - bar_h, x0 + tile_w, y0 + tile_h)).convert("RGBA"),
            overlay
        ).convert("RGB"), (x0, y0 + tile_h - bar_h))
        draw.text((x0 + 12, y0 + tile_h - bar_h + 7), label, fill=(245, 222, 176), font=f_tag)
        meta = f"lum {mean_l:.2f} / std {std_l:.2f}   •   ue-moment.ps1 {slug}_{suffix}"
        tw = draw.textlength(meta, font=f_meta)
        draw.text((x0 + tile_w - tw - 12, y0 + tile_h - bar_h + 9), meta, fill=(208, 200, 184), font=f_meta)

    # Footer
    draw.text((pad, sheet_h - footer_h + 12), f"Source: {source_note}   •   Sky Clock: sky-lighting.v1.json (1900K Candlelight Law)", fill=(150, 142, 128), font=f_meta)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=95)
    print(f"FB_REVIEW_SHEET {out_path} ({len(shots)} tiles)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build a 2x2 Dawn/Day/Dusk/Night review contact sheet")
    ap.add_argument("--capture", type=str, default="", help="Capture folder containing PNGs")
    ap.add_argument("--previews", type=str, default="", help="Preview prefix (e.g. barcelona, twin)")
    ap.add_argument("--slug", type=str, default="barcelona", help="Moment prefix slug (e.g. barcelona, twin, subway)")
    ap.add_argument("--title", type=str, default="", help="Sheet header title")
    ap.add_argument("--out", type=str, default="", help="Output PNG path")
    args = ap.parse_args()

    if args.capture:
        cap = Path(args.capture)
        if not cap.is_absolute():
            cap = ROOT / cap
        shots = find_hour_shots(cap)
        src_note = str(cap.relative_to(ROOT)) if str(cap).startswith(str(ROOT)) else str(cap)
    elif args.previews:
        slug = args.previews.lower()
        args.slug = slug
        matches = sorted(p for p in PREVIEWS.glob("*.png") if slug in p.name.lower() and "review-sheet" not in p.name.lower())
        shots = find_hour_shots_from_list(matches)
        src_note = f"captures/previews/*{slug}*.png"
    else:
        print("Provide --capture <dir> or --previews <slug>", file=sys.stderr)
        return 2

    title = args.title or args.slug.replace("_", " ").upper()
    out_path = Path(args.out) if args.out else (PREVIEWS / f"{args.slug}-review-sheet.png")
    build_sheet(shots, args.slug, title, out_path, src_note)
    return 0


def find_hour_shots_from_list(pngs: list[Path]) -> list[tuple[str, str, Path]]:
    slots = [
        ("DAWN  (05:12 SOLAR)", "dawn", ("dawn",)),
        ("DAY   (13:00 SOLAR)", "day", ("day",)),
        ("DUSK  (18:36 SOLAR)", "dusk", ("dusk",)),
        ("NIGHT (23:00 MOON)", "night", ("night",)),
    ]
    found, used = [], set()
    for label, suffix, keys in slots:
        for p in pngs:
            if p not in used and any(k in p.name.lower() for k in keys):
                used.add(p)
                found.append((label, suffix, p))
                break
    return found


if __name__ == "__main__":
    sys.exit(main())
