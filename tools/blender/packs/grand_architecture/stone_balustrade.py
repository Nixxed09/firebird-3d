"""Grand Architecture Pack, Asset 4: Grand Carved Stone Balustrade & Finial Pedestal (3.50 m x 1.12 m).

Exact Ashgate bay width (3.50 m) and human chest-height gameplay cover (1.12 m):
  - Stepped granite base plinth & bevelled bottom rail (Z = 0.00 - 0.24 m)
  - 7 lathe-turned classical Baroque/Beaux-Arts vase balusters (Z = 0.24 - 0.94 m)
  - Moulded wide coping handrail (Z = 0.94 - 1.12 m)
  - Twin corner piers (X = +-1.51 m) with recessed bronze star medallions and gilded brass urn/orb finials

Run by tools/blender/forge.ps1:
  .\tools\blender\forge.ps1 -Pack grand_architecture -Asset stone_balustrade -Export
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
BRONZE = material("M_AgedBronze", (0.36, 0.21, 0.095), 1.0, 0.38, grain="metal")
BRASS = material("M_BurnishedBrass", (0.64, 0.45, 0.17), 1.0, 0.28, grain="metal")
BRONZE["repaint"] = "bronze"
BRASS["repaint"] = "patina"

# ---------------------------------------------------------------- 1. Plinth Base & Bottom Rail (0.00 - 0.24 m)
box("BasePlinth", -1.75, 1.75, -0.22, 0.22, 0.00, 0.14, GRANITE, bevel_w=0.010)
box("BottomRail", -1.30, 1.30, -0.17, 0.17, 0.14, 0.24, STONE, bevel_w=0.009)

# ---------------------------------------------------------------- 2. 7 Lathe-Turned Classical Vase Balusters (0.24 - 0.94 m)
baluster_profile = [
    (0.240, 0.088),
    (0.275, 0.088),
    (0.295, 0.068),
    (0.320, 0.056),
    (0.380, 0.072),
    (0.455, 0.098),   # lower classical vase belly
    (0.530, 0.092),
    (0.600, 0.062),
    (0.655, 0.048),   # slender neck
    (0.715, 0.058),
    (0.770, 0.074),   # upper shoulder swell
    (0.825, 0.060),
    (0.860, 0.054),
    (0.890, 0.078),
    (0.915, 0.088),
    (0.940, 0.088),
]
for i in range(7):
    bx = -1.08 + i * 0.36
    lathe(f"Baluster_{i:02d}", baluster_profile, STONE, x=bx, y=0.0, sides=24, axis="Z", sharp=46)
    # Square plinth & cap seat on each baluster
    box(f"BalFoot_{i:02d}", bx - 0.095, bx + 0.095, -0.095, 0.095, 0.235, 0.275, STONE, bevel_w=0.005)
    box(f"BalCap_{i:02d}", bx - 0.095, bx + 0.095, -0.095, 0.095, 0.905, 0.945, STONE, bevel_w=0.005)

# ---------------------------------------------------------------- 3. Moulded Coping Handrail (0.94 - 1.12 m)
box("CopingSub", -1.32, 1.32, -0.17, 0.17, 0.94, 1.00, STONE, bevel_w=0.008)
box("CopingTop", -1.34, 1.34, -0.21, 0.21, 1.00, 1.12, STONE, bevel_w=0.014)

# ---------------------------------------------------------------- 4. Twin Corner Pedestals & Brass Orb Finials
for side, tag in ((-1, "L"), (1, "R")):
    cx = side * 1.51
    box(f"PierBase_{tag}", cx - 0.24, cx + 0.24, -0.24, 0.24, 0.00, 0.22, GRANITE, bevel_w=0.010)
    box(f"PierShaft_{tag}", cx - 0.20, cx + 0.20, -0.20, 0.20, 0.22, 0.96, STONE, bevel_w=0.010)
    box(f"PierCapA_{tag}", cx - 0.23, cx + 0.23, -0.23, 0.23, 0.96, 1.04, STONE, bevel_w=0.008)
    box(f"PierCapB_{tag}", cx - 0.25, cx + 0.25, -0.25, 0.25, 1.04, 1.14, STONE, bevel_w=0.012)
    # Recessed bronze plaques on front & back of pedestal
    for fy, ftag in ((-1, "F"), (1, "B")):
        y0, y1 = sorted((fy * 0.19, fy * 0.215))
        box(f"PierPlaque_{tag}_{ftag}", cx - 0.11, cx + 0.11, y0, y1, 0.36, 0.82, BRONZE, bevel_w=0.006)
        tube(f"PierMedallion_{tag}_{ftag}", fy * 0.20, fy * 0.23, 0.59, 0.068, BRASS, y=cx, sides=16, axis="Y", bevel_w=0.004)
    # Classical bronze-collared brass orb finial on top of each corner pedestal
    lathe(f"Finial_{tag}", [
        (1.14, 0.14), (1.18, 0.13), (1.22, 0.085),
        (1.26, 0.065), (1.30, 0.125), (1.37, 0.155),
        (1.44, 0.145), (1.49, 0.105), (1.53, 0.045), (1.56, 0.0)
    ], BRASS, x=cx, y=0.0, sides=24, axis="Z", sharp=48)
    lathe(f"FinialCollar_{tag}", [
        (1.14, 0.155), (1.185, 0.155), (1.195, 0.135)
    ], BRONZE, x=cx, y=0.0, sides=24, axis="Z", sharp=48)

finish(opt["out"], {"pack": "grand_architecture", "grid_m": [3.50, 0.50, 1.56]})
