"""Draws the tiling cracked-stone texture every bad guy wears (no photos, no packs: all ours).

T_BG_Stone.png    R = light and dark in the rock, G = cracks, B = noise used to burn the body away
T_BG_Stone_N.png  normals (Unreal's green-down convention)
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

N = 1024
rng = np.random.default_rng(7)
out = Path(__file__).resolve().parents[2] / 'exports' / 'BadGuys'
fx = np.fft.fftfreq(N)[:, None] * N
fy = np.fft.fftfreq(N)[None, :] * N
k = np.hypot(fx, fy)


def cloud(power, lo=1, hi=N):
    """Tiling noise with a chosen roughness, as even ranks 0..1."""
    spec = np.fft.fft2(rng.standard_normal((N, N))) * np.where((k >= lo) & (k <= hi), 1 / np.maximum(k, 1) ** power, 0)
    v = np.real(np.fft.ifft2(spec))
    r = np.empty(N * N)
    r[np.argsort(v.ravel())] = np.linspace(0, 1, N * N)
    return r.reshape(N, N)


def cracks(count, width, warp):
    """Distance to the border between scattered cells, wandering, tiling."""
    p = rng.random((count, 2))
    tiled = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    y, x = np.mgrid[0:N, 0:N] / N
    q = np.stack([y + (cloud(1.7, 2) - .5) * warp, x + (cloud(1.7, 2) - .5) * warp], -1).reshape(-1, 2)
    d, _ = cKDTree(tiled).query(q, k=2)
    gap = (d[:, 1] - d[:, 0]).reshape(N, N)
    return np.clip(1 - gap / width, 0, 1), gap


big, gap = cracks(16, .010, .065)
small, _ = cracks(70, .0055, .045)
fade = np.clip((cloud(1.8, 1, 12) - .38) * 5, 0, 1)      # cracks come and go: stone, not tiles
big *= np.clip((cloud(1.8, 1, 10) - .18) * 6, 0, 1)
small *= fade
crack = np.maximum(big, small * .7)
rock, grit, pits = cloud(1.35, 2), cloud(.55, 24), cloud(1.0, 30, 220)
pit = np.clip((pits - .86) * 7, 0, 1) ** 1.5
height = rock * .55 + grit * .10 + cloud(1.2, 10, 90) * .20 - pit * .28 - gaussian_filter(crack, 1.2, mode='wrap') * .75
gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 11
gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 11
n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True)
light = np.clip(.22 + rock * .46 + grit * .16 + cloud(1.6, 1, 8) * .22 - pit * .30, 0, 1)
lines = np.clip(gaussian_filter(crack, .7, mode='wrap') * 1.5, 0, 1)
burn = np.clip(cloud(1.5, 3) * .85 + .15 * np.clip(gap * 12, 0, 1), 0, 1)
out.mkdir(parents=True, exist_ok=True)
u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
Image.fromarray(np.stack([u8(light), u8(lines), u8(burn)], -1)).save(out / 'T_BG_Stone.png')
Image.fromarray(u8(n * .5 + .5)).save(out / 'T_BG_Stone_N.png')
print('ok', light.mean(), lines.mean())
