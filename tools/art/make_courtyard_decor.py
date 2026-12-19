"""Generate 2K engraved bronze-on-charcoal-marble textures for Tartarian Guild Signboard & Heraldic Coat of Arms.

Outputs (art/textures/decor/):
  - T_Tartaria_GuildSign_{BaseColor,Normal,Roughness,Metallic}.png  (2048x512)
  - T_Tartaria_CoatOfArms_{BaseColor,Normal,Roughness,Metallic}.png (1024x1024)
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "art", "textures", "decor"))
os.makedirs(OUT_DIR, exist_ok=True)


def load_serif_font(size):
    candidates = [
        r"C:\Windows\Fonts\georgia.ttf",
        r"C:\Windows\Fonts\timesbd.ttf",
        r"C:\Windows\Fonts\times.ttf",
        r"C:\Windows\Fonts\palab.ttf",
        r"C:\Windows\Fonts\garabd.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def height_to_normal(height, strength=6.0):
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -gx, -gy, np.ones_like(height, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_pbr(prefix, mask_img, stone_rgb=(0.11, 0.112, 0.118), bronze_rgb=(0.58, 0.50, 0.39), seed=17):
    """Turn a grayscale relief mask [0..255] into full BaseColor, Normal, Roughness, Metallic maps."""
    h_raw = np.asarray(mask_img.filter(ImageFilter.GaussianBlur(radius=1.2)), dtype=np.float32) / 255.0
    h_sharp = np.asarray(mask_img, dtype=np.float32) / 255.0
    H, W = h_raw.shape
    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, 0.035, (H, W)).astype(np.float32)
    # Subtle stone mottling
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vein = 0.5 + 0.5 * np.sin(xx * 0.018 + yy * 0.011 + np.sin(yy * 0.025) * 2.2)
    stone_var = np.clip(0.88 + 0.24 * vein + grain, 0.72, 1.15)

    st = np.array(stone_rgb, dtype=np.float32)[None, None, :] * stone_var[..., None]
    br = np.array(bronze_rgb, dtype=np.float32)[None, None, :] * np.clip(0.92 + 0.16 * (1.0 - vein) + grain * 0.8, 0.80, 1.12)[..., None]

    # Slight dark AO halo right around raised bronze relief edges
    halo = np.clip(np.asarray(mask_img.filter(ImageFilter.GaussianBlur(radius=6.0)), dtype=np.float32) / 255.0 - h_sharp, 0.0, 1.0)
    st *= (1.0 - 0.45 * halo)[..., None]

    m = np.clip(h_sharp, 0.0, 1.0)
    col = st * (1.0 - m[..., None]) + br * m[..., None]
    rough = (0.34 + 0.08 * vein + grain * 0.5) * (1.0 - m) + (0.24 + 0.06 * grain) * m
    metal = np.clip(m * 0.94, 0.0, 1.0)
    norm = height_to_normal(h_raw * 0.92 + vein * 0.04 + grain * 0.03, strength=8.0)

    Image.fromarray(np.clip(col * 255.0, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT_DIR, f"{prefix}_BaseColor.png"), compress_level=3)
    Image.fromarray(norm, "RGB").save(os.path.join(OUT_DIR, f"{prefix}_Normal.png"), compress_level=3)
    Image.fromarray(np.clip(rough * 255.0, 0, 255).astype(np.uint8), "L").save(os.path.join(OUT_DIR, f"{prefix}_Roughness.png"), compress_level=3)
    Image.fromarray(np.clip(metal * 255.0, 0, 255).astype(np.uint8), "L").save(os.path.join(OUT_DIR, f"{prefix}_Metallic.png"), compress_level=3)


def make_guild_sign():
    print("Generating 2K T_Tartaria_GuildSign...")
    W, H = 2048, 512
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)

    # Outer double-beveled Beaux-Arts bronze border frame + corner rosettes
    d.rectangle([28, 28, W - 28, H - 28], outline=245, width=16)
    d.rectangle([58, 58, W - 58, H - 58], outline=210, width=6)
    for cx in (88, W - 88):
        for cy in (88, H - 88):
            d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=235)
            d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=90)

    # Classical serif title & subtitle centered cleanly
    f_big = load_serif_font(126)
    f_sub = load_serif_font(48)
    title = "ASHGATE  •  TWIN YARDS"
    sub = "CIVIC BELL EXCHANGE  •  EST. MDCCCLXXIV"

    tb = d.textbbox((0, 0), title, font=f_big)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    d.text(((W - tw) * 0.5, 118), title, fill=250, font=f_big)

    # Ornamental filigree divider line with center diamond
    d.line([360, 294, W - 360, 294], fill=215, width=6)
    cx = W * 0.5
    d.polygon([(cx, 276), (cx + 22, 294), (cx, 312), (cx - 22, 294)], fill=245)

    sb = d.textbbox((0, 0), sub, font=f_sub)
    sw = sb[2] - sb[0]
    d.text(((W - sw) * 0.5, 336), sub, fill=220, font=f_sub)

    save_pbr("T_Tartaria_GuildSign", img, stone_rgb=(0.095, 0.098, 0.105), bronze_rgb=(0.64, 0.56, 0.44), seed=19)


def make_coat_of_arms():
    print("Generating 1K T_Tartaria_CoatOfArms...")
    N = 1024
    img = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(img)
    cx, cy = N * 0.5, N * 0.5

    # Outer laurel ring + 8-point Tartarian star medallion backing
    d.ellipse([54, 54, N - 54, N - 54], outline=220, width=18)
    d.ellipse([88, 88, N - 88, N - 88], outline=185, width=6)

    # Laurel leaves around lower 220 degrees
    for side in (-1, 1):
        for i in range(11):
            ang = math.radians(15 + i * 14.5)
            lx = cx + side * 386 * math.sin(ang)
            ly = cy + 375 * math.cos(ang)
            d.ellipse([lx - 24, ly - 14, lx + 24, ly + 14], fill=215)

    # 8-point Pole Star crown at top of crest
    star_pts = []
    for i in range(16):
        r = 92 if i % 2 == 0 else 36
        a = math.radians(i * 22.5 - 90)
        star_pts.append((cx + r * math.cos(a), 192 + r * math.sin(a)))
    d.polygon(star_pts, fill=250)

    # Heraldic Escutcheon Shield centered in medallion
    shield = [
        (cx - 210, 295), (cx + 210, 295),
        (cx + 205, 560), (cx + 145, 705),
        (cx, 825),
        (cx - 145, 705), (cx - 205, 560),
    ]
    d.polygon(shield, fill=85, outline=248)
    d.line(shield + [shield[0]], fill=250, width=16)

    # Stylized Firebird Wings flanking the shield
    for side in (-1, 1):
        for fi in range(5):
            y0 = 340 + fi * 48
            x_in = cx + side * 212
            x_out = cx + side * (365 - fi * 22)
            d.polygon([
                (x_in, y0), (x_out, y0 - 24),
                (x_out - side * 16, y0 + 18), (x_in, y0 + 32)
            ], fill=232)

    # Central Sculpted Sanctuary Bell inside the shield
    bell_pts = [
        (cx - 26, 375), (cx + 26, 375),
        (cx + 76, 445), (cx + 96, 565),
        (cx + 128, 635), (cx - 128, 635),
        (cx - 96, 565), (cx - 76, 445),
    ]
    d.polygon(bell_pts, fill=250)
    d.ellipse([cx - 26, 622, cx + 26, 672], fill=240)
    # Recessed horizontal tone rings across the bell
    d.line([cx - 88, 565, cx + 88, 565], fill=110, width=8)
    d.line([cx - 115, 615, cx + 115, 615], fill=110, width=10)

    # Lower motto ribbon scroll
    d.rounded_rectangle([cx - 230, 845, cx + 230, 912], radius=16, fill=225, outline=250, width=6)
    f_motto = load_serif_font(34)
    motto = "LUX  •  RESONANTIA"
    mb = d.textbbox((0, 0), motto, font=f_motto)
    d.text((cx - (mb[2] - mb[0]) * 0.5, 860), motto, fill=45, font=f_motto)

    save_pbr("T_Tartaria_CoatOfArms", img, stone_rgb=(0.11, 0.114, 0.12), bronze_rgb=(0.64, 0.55, 0.43), seed=29)


if __name__ == "__main__":
    make_guild_sign()
    make_coat_of_arms()
    print("FB_DECOR_TEXTURES_OK:", OUT_DIR)
