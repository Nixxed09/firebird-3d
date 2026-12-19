"""Grand Architecture Pack, Asset 2: Beaux-Arts & Cathedral Archway Bay (3.50 m x 4.01 m).

Exact Ashgate modular grid:
  - Width along X:  -1.75 m .. +1.75 m  (BAY = 3.50 m)
  - Depth along Y:  -0.39 m .. +0.39 m  (cornice overhangs to +-0.54 m)
  - Height along Z:  0.00 m ..  4.01 m  (TIER = 4.01 m)
  - Clear walkable arch opening: 2.16 m wide, springing at Z = 2.02 m, crown at Z = 3.10 m.

Architectural features:
  - Rusticated granite pier bases with bevelled water tables
  - Engaged fluted travertine pilasters with stone capitals
  - 13 individual radial chamfered stone voussoirs + projecting carved keystone
  - Twin recessed bronze 8-point rosettes in the arch spandrels
  - Classical entablature: stepped architrave, frieze, 15 dentil blocks, projecting crown cornice

Run by tools/blender/forge.ps1:
  .\tools\blender\forge.ps1 -Pack grand_architecture -Asset cathedral_arch_bay -Export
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
BRASS = material("M_BurnishedBrass", (0.62, 0.43, 0.16), 1.0, 0.30, grain="metal")
BRONZE["repaint"] = "bronze"
BRASS["repaint"] = "patina"

HALF_W = 1.75
OPEN_R = 1.08          # clear opening = 2.16 m wide
SPRING_Z = 2.02        # arch center height (crown at 3.10 m)
WALL_D = 0.34          # main wall half-depth (68 cm thick masonry)


def put(ob, m):
    ob.data.transform(m)
    return ob


# ---------------------------------------------------------------- 1. Twin Rusticated Pier Bases (0.00 - 0.56 m)
for side, tag in ((-1, "L"), (1, "R")):
    x_in = side * OPEN_R
    x_out = side * HALF_W
    xa, xb = sorted((x_in, x_out))
    # Heavy granite plinth + stepped bevel cap
    box(f"PierPlinth_{tag}", xa - 0.02, xb + 0.02, -WALL_D - 0.06, WALL_D + 0.06, 0.00, 0.44, GRANITE, bevel_w=0.012)
    box(f"PierWaterTable_{tag}", xa - 0.01, xb + 0.01, -WALL_D - 0.04, WALL_D + 0.04, 0.44, 0.56, STONE, bevel_w=0.010)

    # Main pier shaft (0.56 - 2.02 m) with 4 rusticated horizontal stone courses
    for c in range(4):
        z0 = 0.56 + c * 0.365
        z1 = z0 + 0.355
        box(f"PierCourse_{tag}_{c}", xa, xb, -WALL_D, WALL_D, z0, z1, STONE, bevel_w=0.012)

    # Engaged projecting classical pilaster on both front & back faces of each pier
    px_c = side * (OPEN_R + 0.35)
    for fy, ftag in ((-1, "F"), (1, "B")):
        y0, y1 = sorted((fy * WALL_D, fy * (WALL_D + 0.11)))
        box(f"PilasterBase_{tag}_{ftag}", px_c - 0.20, px_c + 0.20, y0, y1 + fy * 0.02, 0.56, 0.72, GRANITE, bevel_w=0.008)
        box(f"PilasterShaft_{tag}_{ftag}", px_c - 0.16, px_c + 0.16, y0, y1, 0.72, 3.30, STONE, bevel_w=0.008)
        # Carved pilaster grooves (fluting strips)
        for gx in (-0.09, 0.0, 0.09):
            box(f"PilasterRib_{tag}_{ftag}_{gx:.2f}", px_c + gx - 0.018, px_c + gx + 0.018,
                y0, y1 + fy * 0.014, 0.78, 3.24, STONE, bevel_w=0.003)
        # Pilaster capital
        box(f"PilasterCapA_{tag}_{ftag}", px_c - 0.20, px_c + 0.20, y0, y1 + fy * 0.04, 3.30, 3.44, STONE, bevel_w=0.008)
        box(f"PilasterCapB_{tag}_{ftag}", px_c - 0.23, px_c + 0.23, y0, y1 + fy * 0.06, 3.44, 3.55, STONE, bevel_w=0.008)

    # Impost moulding shelf where the arch springs (Z = 1.94 - 2.06 m)
    box(f"Impost_{tag}", xa - 0.05, xb + 0.03, -WALL_D - 0.05, WALL_D + 0.05, 1.94, 2.06, STONE, bevel_w=0.010)
    box(f"ImpostBrass_{tag}", xa - 0.055, xb + 0.035, -WALL_D - 0.055, WALL_D + 0.055, 1.92, 1.945, BRONZE, bevel_w=0.003)

# ---------------------------------------------------------------- 2. Spandrel Masonry Wall (2.02 - 3.55 m)
# Build solid left/right spandrel cheeks using prism() with curved inner edge matching arch extrados
for side, tag in ((-1, "L"), (1, "R")):
    pts = [(side * HALF_W, SPRING_Z), (side * HALF_W, 3.55), (0.0, 3.55)]
    # Follow outer arch radius from crown (pi/2) down to springing (0 or pi)
    r_sp = OPEN_R + 0.22
    n_arc = 14
    for k in range(n_arc + 1):
        t = k / n_arc
        ang = (math.pi / 2.0) * (1.0 - t) if side > 0 else (math.pi / 2.0) + (math.pi / 2.0) * t
        px = math.cos(ang) * r_sp
        pz = SPRING_Z + math.sin(ang) * r_sp
        pts.append((px, pz))
    if side < 0:
        pts.reverse()
    prism(f"Spandrel_{tag}", pts, WALL_D * 2.0, STONE, bevel_w=0.008)

    # Recessed bronze 8-point rosette medallion on both faces of each spandrel
    rx = side * 1.18
    rz = 3.14
    for fy, ftag in ((-1, "F"), (1, "B")):
        tube(f"RosetteRing_{tag}_{ftag}", fy * (WALL_D - 0.02), fy * (WALL_D + 0.045), rz, 0.165, BRONZE, y=rx, sides=24, axis="Y", bevel_w=0.005)
        tube(f"RosetteCore_{tag}_{ftag}", fy * (WALL_D - 0.01), fy * (WALL_D + 0.060), rz, 0.075, BRASS, y=rx, sides=16, axis="Y", bevel_w=0.004)

# ---------------------------------------------------------------- 3. 13 Carved Radial Voussoirs & Protruding Keystone
n_voussoirs = 13
r_in = OPEN_R
r_out = OPEN_R + 0.27
for i in range(n_voussoirs):
    a0 = math.pi * i / n_voussoirs
    a1 = math.pi * (i + 1) / n_voussoirs
    is_key = (i == n_voussoirs // 2)
    ri = r_in - (0.03 if is_key else 0.0)
    ro = r_out + (0.14 if is_key else 0.0)
    depth = (WALL_D + (0.10 if is_key else 0.055)) * 2.0
    # Slightly inset angular gap so individual masonry joints catch sunlight
    pad = 0.006
    aa, ab = a0 + pad, a1 - pad
    vpts = [
        (math.cos(aa) * ri, SPRING_Z + math.sin(aa) * ri),
        (math.cos(aa) * ro, SPRING_Z + math.sin(aa) * ro),
        (math.cos(ab) * ro, SPRING_Z + math.sin(ab) * ro),
        (math.cos(ab) * ri, SPRING_Z + math.sin(ab) * ri),
    ]
    mat = GRANITE if (i % 2 == 1 and not is_key) else STONE
    prism(f"Keystone" if is_key else f"Voussoir_{i:02d}", vpts, depth, mat, bevel_w=0.010)

# Brass keystone crest bar on front & back faces
for fy, ftag in ((-1, "F"), (1, "B")):
    y0, y1 = sorted((fy * (WALL_D + 0.09), fy * (WALL_D + 0.125)))
    box(f"KeystoneCrest_{ftag}", -0.065, 0.065, y0, y1, 3.16, 3.44, BRASS, bevel_w=0.006)

# ---------------------------------------------------------------- 4. Classical Entablature & Dentil Cornice (3.55 - 4.01 m)
box("Architrave", -HALF_W, HALF_W, -WALL_D - 0.05, WALL_D + 0.05, 3.55, 3.66, STONE, bevel_w=0.009)
box("Frieze", -HALF_W, HALF_W, -WALL_D - 0.02, WALL_D + 0.02, 3.66, 3.79, GRANITE, bevel_w=0.006)
# Bronze frieze trim moulding
box("FriezeBrassBand", -HALF_W, HALF_W, -WALL_D - 0.045, WALL_D + 0.045, 3.65, 3.675, BRONZE, bevel_w=0.003)

# 15 projecting stone dentil blocks on both front and back faces (signature Capitol shadow rhythm!)
for k in range(15):
    dx = -1.54 + k * 0.22
    for fy, ftag in ((-1, "F"), (1, "B")):
        y0, y1 = sorted((fy * WALL_D, fy * (WALL_D + 0.13)))
        box(f"Dentil_{ftag}_{k:02d}", dx - 0.055, dx + 0.055, y0, y1, 3.79, 3.88, STONE, bevel_w=0.006)

# Deep overhanging crown cornice (3.88 - 4.01 m)
box("CorniceLower", -HALF_W, HALF_W, -WALL_D - 0.16, WALL_D + 0.16, 3.88, 3.94, STONE, bevel_w=0.008)
box("CorniceCrown", -HALF_W, HALF_W, -WALL_D - 0.22, WALL_D + 0.22, 3.94, 4.01, STONE, bevel_w=0.010)

finish(opt["out"], {"pack": "grand_architecture", "grid_m": [3.50, 1.12, 4.01]})
