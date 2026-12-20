# Period Arms pack: a gloved right hand of the 1870s holding the sixgun (riding glove of oiled leather,
# flared gauntlet cuff, dark wool coat sleeve). Run by forge.ps1. Same axes and origin as sixgun.py:
# muzzle down +X, up +Z, shooter's right -Y, so the hand is modelled already closed round that grip.
# The game drives it part by part, like the gun: the trigger finger and the thumb are two pieces each,
# every piece with its origin on its own joint. The left hand is this one mirrored by the game.
# Sizes are in centimetres here (c() turns them into metres); a man's glove, 10 cm across the knuckles.
import os, sys, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import bpy
from fb_parts import *

opt = args_after_dashes()
reset()

LEATHER = material("M_GloveLeather", (0.034, 0.017, 0.009), 0.0, 0.62)
CUFF = material("M_CuffLeather", (0.046, 0.024, 0.012), 0.0, 0.58)
WELT = material("M_GloveWelt", (0.030, 0.015, 0.008), 0.0, 0.60)
WOOL = material("M_CoatWool", (0.022, 0.018, 0.016), 0.0, 0.92)
BRASS = material("M_Brass", (0.50, 0.33, 0.13), 1.0, 0.40, grain="metal")
for m in (LEATHER, CUFF, WELT):               # pebbled hide, creases, rubbed edges (GamesOS bake kind "leather")
    m["surface"] = "leather"
WOOL["surface"] = "cloth"                      # a twill coat sleeve, not a smooth grey tube


def c(*pts):                                   # (x, y, z, half across, half in plane) in cm
    return [(x * .01, y * .01, z * .01, a * .01, b * .01) for x, y, z, a, b in pts]


def ride(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    return child


def part(ob, role, at):
    pivot(ob, at[0] * .01, at[1] * .01, at[2] * .01)
    motion(ob, role, [{"t": 0}, {"t": 1}])
    return ob


# ---------------------------------------------------------------- the hand itself (one piece with the cuff and sleeve)
# back of the hand: a slab on the right of the grip, from the knuckle row back to the wrist
back = limb("HandBack", c((0.5, -2.50, -3.25, 1.15, 3.6), (-2.2, -2.65, -3.4, 1.28, 3.6), (-5.4, -2.5, -3.8, 1.45, 3.3), (-8.6, -2.3, -4.3, 1.8, 2.8)), LEATHER, sides=20, per=6, power=2.6)
# the ball of the thumb and the heel, closing the hand behind the backstrap
ride(limb("HandHeel", c((-2.8, 0.1, 0.05, 1.6, 0.95), (-3.9, -0.3, -1.5, 2.3, 1.55), (-5.6, -0.8, -3.6, 2.7, 2.0), (-7.6, -1.5, -5.0, 2.5, 2.2)), LEATHER, sides=18, per=6), back)
# three fingers shut round the front strap: knuckle, round the front, back along the left side
for i, (z, r, reach) in enumerate(((-2.35, 0.98, 0.0), (-3.95, 0.95, -0.15), (-5.45, 0.84, -0.45))):
    ride(limb("Finger%d" % i, c((0.3, -2.3, z + 0.25, r * 1.08, r * 1.05), (1.75 + reach, -1.7, z, r, r), (2.3 + reach, -0.1, z - 0.1, r * 1.02, r),
                                (1.5 + reach, 1.6, z - 0.15, r * 0.95, r * 0.95), (-0.4 + reach, 1.95, z - 0.2, r * 0.9, r * 0.9), (-1.7 + reach, 1.5, z - 0.3, r * 0.8, r * 0.82)),
              LEATHER, sides=14, per=6), back)
# knuckles standing a little proud of the back of the hand
for z in (-1.1, -2.6, -4.1, -5.5):
    ride(limb("Knuckle%.0f" % (-z * 10), c((0.75, -3.25, z + 0.3, 0.5, 0.75), (0.2, -3.42, z + 0.2, 0.55, 0.82), (-0.6, -3.48, z + 0.1, 0.45, 0.7)), LEATHER, sides=10, per=3), back)
# the three raised "points" stitched down the back of a riding glove
for z0, z1 in ((-1.6, -2.6), (-3.2, -3.6), (-4.8, -4.6)):
    ride(limb("Point%.0f" % (-z0 * 10), c((-0.8, -3.80, z0, 0.10, 0.13), (-3.0, -3.94, (z0 + z1) / 2, 0.11, 0.14), (-5.6, -3.92, z1, 0.09, 0.11)), WELT, sides=6, per=4), back)
# wrist, then the flared gauntlet cuff with a rolled welt edge and a brass stud on its strap
AX = ((-8.6, -2.3, -4.3), (-11.2, -2.7, -5.2), (-16.5, -3.6, -7.1), (-46.0, -8.6, -17.5))        # down the forearm


def along(k, n=3):
    a, b = AX[n - 1], AX[n]
    return tuple(a[j] + (b[j] - a[j]) * k for j in range(3))


ride(limb("Wrist", c((*AX[0], 2.3, 2.9), (*AX[1], 2.5, 2.9)), LEATHER, sides=18, per=3, round_ends=False), back)
ride(limb("Cuff", c((*AX[1], 2.6, 3.0), (*along(0.45, 2), 3.5, 3.9), (*AX[2], 4.4, 4.7)), CUFF, sides=22, per=5, round_ends=False), back)
ride(limb("CuffWelt", c((*along(0.90, 2), 4.60, 4.90), (*along(0.97, 2), 4.78, 5.08), (*along(1.04, 2), 4.60, 4.90)), WELT, sides=22, per=3, round_ends=False), back)
ride(limb("CuffStrap", c((*along(0.25, 2), 3.25, 3.55), (*along(0.36, 2), 3.45, 3.80)), WELT, sides=22, per=2, round_ends=False), back)
sx, sy, sz = along(0.30, 2)
ride(limb("CuffStud", c((sx, sy - 3.25, sz + 1.2, 0.20, 0.34), (sx, sy - 3.50, sz + 1.25, 0.16, 0.30)), BRASS, sides=10, per=2), back)
ride(limb("Sleeve", c((*along(-0.12), 3.6, 3.9), (*along(0.10), 4.1, 4.4), (*AX[3], 5.4, 5.6)), WOOL, sides=20, per=5, round_ends=False), back)

# ---------------------------------------------------------------- trigger finger: two pieces
I0, I1, I2 = (0.6, -2.30, -0.95), (3.05, -1.75, -1.15), (3.30, 0.55, -1.70)        # knuckle, middle joint, tip (lying on the trigger)
index1 = limb("Index1", c((*I0, 0.92, 0.95), ((I0[0] + I1[0]) / 2, -2.12, -1.05, 0.86, 0.87), (*I1, 0.84, 0.84)), LEATHER, sides=14, per=5)
part(index1, "index1", I0)
index2 = limb("Index2", c((*I1, 0.82, 0.82), (3.35, -0.75, -1.40, 0.77, 0.77), (*I2, 0.66, 0.68)), LEATHER, sides=14, per=5)
part(index2, "index2", I1)

# ---------------------------------------------------------------- thumb: two pieces, lying along the left of the frame
T0, T1, T2 = (-2.2, 1.35, -0.5), (0.1, 2.0, 0.25), (2.6, 1.75, 0.5)               # base, joint, tip
thumb1 = limb("Thumb1", c((*T0, 1.08, 1.12), (-1.0, 1.82, -0.05, 0.98, 1.0), (*T1, 0.9, 0.9)), LEATHER, sides=14, per=5)
part(thumb1, "thumb1", T0)
thumb2 = limb("Thumb2", c((*T1, 0.88, 0.88), (1.5, 1.92, 0.42, 0.84, 0.82), (*T2, 0.72, 0.64)), LEATHER, sides=14, per=5)
part(thumb2, "thumb2", T1)

finish(opt["out"], {"asset": "glove", "pack": "period_arms",
                    "joints_cm": {"index1": list(I0), "index2": list(I1), "index_tip": list(I2), "thumb1": list(T0), "thumb2": list(T1), "thumb_tip": list(T2)},
                    "forearm_cm": [list(p) for p in AX]})
