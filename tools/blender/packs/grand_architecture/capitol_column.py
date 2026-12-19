"""Grand Architecture Pack, Asset 1: Beaux-Arts Capitol Fluted Column (exact 4.01 m Ashgate tier).

Origin: center of base at Z = 0, total height Z = 4.01 m.
Follows the classical tripartite stack:
  - Rusticated carved granite plinth (0.00 - 0.42 m)
  - Attic torus-scotia-torus base + aged bronze collar (0.42 - 0.68 m)
  - 16-flute classical entasis limestone shaft + astragal necking (0.68 - 3.42 m)
  - Composite Corinthian/Ionic capital: flared bell, 8 acanthus leaves, 4 corner volutes, moulded abacus (3.42 - 4.01 m)

Run by tools/blender/forge.ps1:
  .\tools\blender\forge.ps1 -Pack grand_architecture -Asset capitol_column -Export
"""
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import bpy
import bmesh
from mathutils import Matrix, Vector
from fb_parts import *

opt = args_after_dashes()
reset()

# Period Old World / golden-day.jpg stone & metal materials
STONE = material("M_CapitolTravertine", (0.76, 0.67, 0.50), 0.0, 0.62)
GRANITE = material("M_CarvedGranite", (0.46, 0.43, 0.38), 0.0, 0.74)
BRONZE = material("M_AgedBronze", (0.36, 0.21, 0.095), 1.0, 0.38, grain="metal")
BRASS = material("M_BurnishedBrass", (0.62, 0.43, 0.16), 1.0, 0.30, grain="metal")
BRONZE["repaint"] = "bronze"
BRASS["repaint"] = "patina"


def put(ob, m):
    ob.data.transform(m)
    return ob


# ---------------------------------------------------------------- 1. Rusticated Plinth (0.00 - 0.42 m)
box("PlinthBase", -0.45, 0.45, -0.45, 0.45, 0.00, 0.10, GRANITE, bevel_w=0.012)
box("PlinthDie", -0.41, 0.41, -0.41, 0.41, 0.10, 0.35, GRANITE, bevel_w=0.010)
box("PlinthCap", -0.43, 0.43, -0.43, 0.43, 0.35, 0.42, STONE, bevel_w=0.009)

# Bronze corner tie-plates recessed onto the plinth die
for sx in (-1, 1):
    for sy in (-1, 1):
        box(f"PlinthClamp_{sx}_{sy}",
            sx * 0.34 - 0.075, sx * 0.34 + 0.075,
            sy * 0.34 - 0.075, sy * 0.34 + 0.075,
            0.14, 0.31, BRONZE, bevel_w=0.004)

# ---------------------------------------------------------------- 2. Classical Attic Base (0.42 - 0.68 m)
attic_profile = [
    (0.420, 0.385),
    (0.435, 0.395),
    (0.465, 0.405),   # lower torus swell
    (0.495, 0.395),
    (0.510, 0.365),
    (0.530, 0.340),   # concave scotia
    (0.560, 0.334),
    (0.585, 0.352),
    (0.605, 0.372),   # upper torus swell
    (0.630, 0.365),
    (0.648, 0.330),   # fillet
    (0.662, 0.320),
    (0.680, 0.305),
]
lathe("AtticBase", attic_profile, STONE, sides=40, axis="Z", sharp=42)

# Aged bronze collar band crowning the Attic base
lathe("BaseBronzeRing", [
    (0.660, 0.312), (0.666, 0.326), (0.682, 0.326), (0.688, 0.308)
], BRONZE, sides=40, axis="Z", sharp=50)

# ---------------------------------------------------------------- 3. 16-Flute Entasis Shaft (0.68 - 3.42 m)
# Classical entasis: slight convex swell peaking near 1/3 height, gentle taper to the necking
shaft_profile = []
z0, z1 = 0.680, 3.380
r_bot, r_top = 0.300, 0.258
steps = 18
for i in range(steps + 1):
    t = i / steps
    z = z0 + (z1 - z0) * t
    # Smooth classical entasis curve
    swell = math.sin(t * math.pi) * 0.014 * (1.0 - 0.35 * t)
    r = r_bot + (r_top - r_bot) * (t ** 1.15) + swell
    shaft_profile.append((z, r))

lathe("FlutedShaft", shaft_profile, STONE, sides=64, axis="Z", flutes=16, flute_depth=0.058, sharp=48)

# Astragal necking bead & burnished brass harmonic ring at top of shaft
lathe("ShaftNecking", [
    (3.375, 0.258), (3.388, 0.278), (3.405, 0.285), (3.422, 0.278), (3.432, 0.264)
], STONE, sides=40, axis="Z", sharp=45)
lathe("NeckBrassRing", [
    (3.350, 0.260), (3.356, 0.274), (3.372, 0.274), (3.378, 0.260)
], BRASS, sides=40, axis="Z", sharp=50)

# ---------------------------------------------------------------- 4. Composite Capitol Capital (3.42 - 4.01 m)
# Flared Corinthian kalathos bell
bell_profile = [
    (3.430, 0.262),
    (3.500, 0.274),
    (3.600, 0.298),
    (3.700, 0.332),
    (3.780, 0.368),
    (3.825, 0.388),
    (3.845, 0.380),
]
lathe("CapitalBell", bell_profile, STONE, sides=36, axis="Z", sharp=45)

# 8 radial stylized acanthus leaves curving upward and outward around the bell (two staggered tiers)
for tier, (n_leaves, z_base, z_tip, r_base, r_out, ang_off, w_leaf) in enumerate([
    (8, 3.43, 3.69, 0.268, 0.355, 0.0, 0.072),
    (8, 3.52, 3.81, 0.288, 0.405, math.pi / 8.0, 0.068),
]):
    for i in range(n_leaves):
        a = ang_off + 2.0 * math.pi * i / n_leaves
        pts = [
            (r_base, 0.0, z_base, w_leaf * 0.72, 0.022),
            (r_base + (r_out - r_base) * 0.38, 0.0, z_base + (z_tip - z_base) * 0.45, w_leaf, 0.026),
            (r_base + (r_out - r_base) * 0.85, 0.0, z_base + (z_tip - z_base) * 0.84, w_leaf * 0.82, 0.022),
            (r_out, 0.0, z_tip - 0.015, w_leaf * 0.42, 0.016),
        ]
        leaf = limb(f"AcanthusT{tier}_{i:02d}", pts, STONE, sides=8, per=3, power=2.4)
        put(leaf, Matrix.Rotation(a, 4, "Z"))

# 4 bold diagonal corner volutes (Composite Ionic scrolls)
for i in range(4):
    a = math.pi / 4.0 + i * math.pi / 2.0
    vpts = [
        (0.28, 0.0, 3.68, 0.055, 0.042),
        (0.39, 0.0, 3.78, 0.064, 0.048),
        (0.49, 0.0, 3.82, 0.070, 0.056),
        (0.51, 0.0, 3.76, 0.058, 0.052),
        (0.46, 0.0, 3.72, 0.042, 0.040),
    ]
    vol = limb(f"Volute_{i}", vpts, STONE, sides=10, per=4, power=2.2)
    put(vol, Matrix.Rotation(a, 4, "Z"))
    # Brass scroll eye boss at each corner volute
    eye = tube(f"VoluteEye_{i}", -0.058, 0.058, 3.755, 0.026, BRASS, y=0.475, sides=16, axis="Y", bevel_w=0.003)
    put(eye, Matrix.Rotation(a, 4, "Z"))

# Moulded square Abacus & architrave seat (3.83 - 4.01 m)
box("AbacusLower", -0.40, 0.40, -0.40, 0.40, 3.83, 3.90, STONE, bevel_w=0.010)
box("AbacusCrown", -0.44, 0.44, -0.44, 0.44, 3.90, 3.98, STONE, bevel_w=0.012)
box("ArchitraveSeat", -0.42, 0.42, -0.42, 0.42, 3.98, 4.01, GRANITE, bevel_w=0.005)

# Decorative brass collar stars centered on the 4 abacus faces
for i in range(4):
    a = i * math.pi / 2.0
    med = box(f"AbacusMedallion_{i}", 0.415, 0.455, -0.065, 0.065, 3.89, 3.97, BRASS, bevel_w=0.006)
    put(med, Matrix.Rotation(a, 4, "Z"))

finish(opt["out"], {"pack": "grand_architecture", "grid_m": [0.90, 0.90, 4.01]})
