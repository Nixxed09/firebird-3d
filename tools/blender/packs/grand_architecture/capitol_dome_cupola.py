"""Grand Architecture Pack, Asset 3: Ribbed Verdigris Copper Capitol Dome & Lantern Cupola.

Monumental Beaux-Arts / Old World crown (6.2 m drum diameter, 7.25 m total height, Z = 0..7.25 m):
  - Colonnaded circular travertine drum with 12 fluted columns & recessed arched clerestory bays
  - Circular projecting cornice + carved drum parapet ring
  - 16-rib aged verdigris copper dome with standing bronze ribs & brass oculus collar
  - 8-column upper lantern cupola with warm amber beacon core
  - Mini verdigris cupola cap, burnished brass orb, and 3-ring harmonic lightning spire

Run by tools/blender/forge.ps1:
  .\tools\blender\forge.ps1 -Pack grand_architecture -Asset capitol_dome_cupola -Export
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

STONE = material("M_CapitolTravertine", (0.76, 0.67, 0.50), 0.0, 0.62)
GRANITE = material("M_CarvedGranite", (0.46, 0.43, 0.38), 0.0, 0.74)
COPPER = material("M_VerdigrisCopper", (0.30, 0.57, 0.47), 0.68, 0.48, grain="metal")
BRONZE = material("M_AgedBronze", (0.36, 0.21, 0.095), 1.0, 0.38, grain="metal")
BRASS = material("M_BurnishedBrass", (0.64, 0.45, 0.17), 1.0, 0.26, grain="metal")
GLASS_DARK = material("M_ClerestoryGlass", (0.08, 0.11, 0.14), 0.1, 0.18)
LANTERN_GLOW = material("M_LanternCore", (1.0, 0.74, 0.34), 0.0, 0.35)
lg = LANTERN_GLOW.node_tree.nodes["Principled BSDF"]
lg.inputs["Emission Color"].default_value = (1.0, 0.68, 0.26, 1.0)
lg.inputs["Emission Strength"].default_value = 3.5
BRONZE["repaint"] = "bronze"
BRASS["repaint"] = "patina"


def put(ob, m):
    ob.data.transform(m)
    return ob


# ---------------------------------------------------------------- 1. Stepped Granite Drum Plinth & Core (0.00 - 2.30 m)
lathe("DrumPlinth", [
    (0.00, 3.05), (0.28, 3.05), (0.34, 2.92), (0.46, 2.92), (0.50, 2.75)
], GRANITE, sides=48, axis="Z", sharp=45)

# Inner masonry drum wall with dark recessed clerestory windows
lathe("DrumCoreWall", [
    (0.46, 2.48), (2.15, 2.48), (2.15, 2.38), (0.46, 2.38)
], STONE, sides=48, axis="Z", sharp=45)

# 12 radially arrayed engaged colonnade columns + recessed dark arched windows between them
N_COLS = 12
for i in range(N_COLS):
    a = 2.0 * math.pi * i / N_COLS
    cx, cy = math.cos(a) * 2.72, math.sin(a) * 2.72
    lathe(f"DrumCol_{i:02d}", [
        (0.46, 0.21), (0.54, 0.21), (0.58, 0.165),
        (1.94, 0.148), (1.98, 0.195), (2.10, 0.225), (2.14, 0.225)
    ], STONE, x=cx, y=cy, sides=20, axis="Z", flutes=10, flute_depth=0.05, sharp=48)
    # Recessed arched clerestory window midway between columns
    wa = a + math.pi / N_COLS
    win = box(f"ClerestoryWin_{i:02d}", 2.42, 2.52, -0.34, 0.34, 0.72, 1.82, GLASS_DARK, bevel_w=0.006)
    put(win, Matrix.Rotation(wa, 4, "Z"))
    # Stone window sill & arch hood
    sill = box(f"WinSill_{i:02d}", 2.44, 2.60, -0.40, 0.40, 0.64, 0.73, STONE, bevel_w=0.008)
    put(sill, Matrix.Rotation(wa, 4, "Z"))
    hood = box(f"WinHood_{i:02d}", 2.44, 2.62, -0.42, 0.42, 1.82, 1.94, STONE, bevel_w=0.010)
    put(hood, Matrix.Rotation(wa, 4, "Z"))

# Projecting circular entablature, dentil ring & drum balustrade parapet (2.12 - 2.62 m)
lathe("DrumCornice", [
    (2.12, 2.62), (2.18, 2.90), (2.28, 3.06), (2.38, 3.10),
    (2.44, 3.04), (2.46, 2.78), (2.64, 2.78), (2.68, 2.84), (2.74, 2.84), (2.76, 2.55)
], STONE, sides=48, axis="Z", sharp=42)

# 24 small brass finial balls ringing the drum parapet
for i in range(24):
    a = 2.0 * math.pi * i / 24
    bx, by = math.cos(a) * 2.74, math.sin(a) * 2.74
    lathe(f"ParapetFinial_{i:02d}", [
        (2.74, 0.045), (2.78, 0.055), (2.82, 0.032), (2.87, 0.070), (2.93, 0.070), (2.97, 0.030), (2.99, 0.0)
    ], BRASS, x=bx, y=by, sides=12, axis="Z", sharp=50)

# ---------------------------------------------------------------- 2. 16-Rib Verdigris Copper Dome (2.55 - 4.70 m)
dome_profile = []
z_start, z_end = 2.55, 4.72
r_base_d, r_top_d = 2.52, 0.72
for k in range(21):
    t = k / 20.0
    ang = t * (math.pi * 0.48)
    # Graceful tall Beaux-Arts / St. Paul's dome curve
    z = z_start + (z_end - z_start) * math.sin(ang) ** 0.92
    r = r_top_d + (r_base_d - r_top_d) * math.cos(ang) ** 0.88
    dome_profile.append((z, r))

lathe("CopperDomeShell", dome_profile, COPPER, sides=48, axis="Z", sharp=45)

# 16 raised standing bronze dome ribs climbing from drum to oculus
for i in range(16):
    a = 2.0 * math.pi * i / 16
    rpts = []
    for k in range(0, len(dome_profile), 2):
        zz, rr = dome_profile[k]
        rpts.append((rr + 0.028, 0.0, zz, 0.042, 0.048))
    rib = limb(f"DomeRib_{i:02d}", rpts, BRONZE, sides=8, per=2, power=2.6, round_ends=False)
    put(rib, Matrix.Rotation(a, 4, "Z"))

# Burnished brass oculus crown ring at top of dome
lathe("OculusRing", [
    (4.62, 0.86), (4.68, 0.92), (4.78, 0.92), (4.84, 0.82)
], BRASS, sides=36, axis="Z", sharp=45)

# ---------------------------------------------------------------- 3. Upper 8-Column Cupola Lantern (4.80 - 6.05 m)
lathe("CupolaBase", [
    (4.80, 0.82), (4.92, 0.82), (4.96, 0.74)
], STONE, sides=32, axis="Z", sharp=45)

# Warm glowing lantern core inside the cupola colonnade
lathe("CupolaBeacon", [
    (4.96, 0.42), (5.72, 0.42), (5.72, 0.0)
], LANTERN_GLOW, sides=24, axis="Z", sharp=60)

for i in range(8):
    a = 2.0 * math.pi * i / 8
    lx, ly = math.cos(a) * 0.66, math.sin(a) * 0.66
    lathe(f"CupolaCol_{i:02d}", [
        (4.94, 0.088), (5.00, 0.072), (5.68, 0.064), (5.74, 0.088)
    ], STONE, x=lx, y=ly, sides=14, axis="Z", sharp=48)

lathe("CupolaCornice", [
    (5.72, 0.72), (5.78, 0.84), (5.86, 0.86), (5.92, 0.76)
], STONE, sides=32, axis="Z", sharp=45)

# Mini verdigris copper cupola cap (5.90 - 6.32 m)
lathe("CupolaCap", [
    (5.90, 0.74), (6.02, 0.66), (6.16, 0.50), (6.26, 0.28), (6.34, 0.10)
], COPPER, sides=32, axis="Z", sharp=45)

# ---------------------------------------------------------------- 4. Brass Orb & Old-World Harmonic Finial Spire (6.30 - 7.35 m)
lathe("BrassSpire", [
    (6.30, 0.14), (6.36, 0.12), (6.42, 0.06),
    (6.48, 0.17), (6.56, 0.20), (6.64, 0.17), (6.70, 0.06),   # gilded orb
    (6.74, 0.045),
    (6.88, 0.036), (6.90, 0.155), (6.92, 0.155), (6.94, 0.034),   # harmonic ring 1
    (7.04, 0.028), (7.06, 0.115), (7.08, 0.115), (7.10, 0.026),   # harmonic ring 2
    (7.18, 0.020), (7.20, 0.075), (7.22, 0.075), (7.24, 0.018),   # harmonic ring 3
    (7.38, 0.0),
], BRASS, sides=24, axis="Z", sharp=50)

finish(opt["out"], {"pack": "grand_architecture", "grid_m": [6.20, 6.20, 7.38]})
