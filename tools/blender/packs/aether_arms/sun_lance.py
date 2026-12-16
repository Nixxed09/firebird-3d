# Aether Arms pack, asset 2: the sun lance, a shoulder-fired launcher rebuilt from an old-world knight's
# lance: the lance's swelling fluted shaft and its vamplate (the cone that guards the hand), a sunburst
# muzzle, and behind it the rebuilder's work: a glass charge chamber, grips, a sight. No maker's marks.
# Run by forge.ps1. Muzzle down +X, up +Z, shooter's right -Y.
# Origin: the middle of the rear grip, just behind the trigger.
#
# M_AetherGlow (warm amber here) is ONLY the column in the chamber and the ring inside the muzzle.
# M_JarGlass is the chamber's wall: see-through in the game.
import os, sys, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import bpy, bmesh
from mathutils import Matrix, Vector
from fb_parts import *
from fb_parts import _interp, _obj

opt = args_after_dashes()
reset()

BRONZE = material("M_Bronze", (0.400, 0.215, 0.090), 1.0, 0.38, grain="metal")
BRASS = material("M_Brass", (0.60, 0.40, 0.150), 1.0, 0.33, grain="metal")
STEEL = material("M_DarkSteel", (0.050, 0.054, 0.064), 1.0, 0.38, grain="metal")
BRIGHT = material("M_SatinSteel", (0.30, 0.30, 0.31), 1.0, 0.36, grain="metal")
COPPER = material("M_Copper", (0.72, 0.27, 0.125), 1.0, 0.28, grain="metal")
WALNUT = material("M_WalnutOiled", (0.074, 0.028, 0.0125), 0.0, 0.50, grain="wood")
LEATHER = material("M_Leather", (0.034, 0.014, 0.008), 0.0, 0.62)
BLACK = material("M_Bore", (0.004, 0.004, 0.004), 0.0, 0.9)
GLASS = material("M_JarGlass", (0.85, 0.75, 0.55), 0.0, 0.06)
GLASS.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.16
GLASS.surface_render_method = "BLENDED"
GLASS["surface"] = "flat"
GLOW = material("M_AetherGlow", (1.0, 0.46, 0.08), 0.0, 0.4)
gb = GLOW.node_tree.nodes["Principled BSDF"]
gb.inputs["Emission Color"].default_value = (1.0, 0.36, 0.04, 1.0)
gb.inputs["Emission Strength"].default_value = 5.0
BRONZE["repaint"] = "bronze"
BRASS["repaint"] = "patina"
WALNUT["repaint"] = "figure"

BZ = 0.085                # the tube's line
SIGHT = 0.1620            # sight line: over the vamplate and the rays
X0, X1 = -0.420, 0.530


def ride(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    return child


def put(ob, m):
    ob.data.transform(m)
    return ob


def yscrew(name, x, z, face, side, r=0.0030, turn=20.0, mat=STEEL):
    lo, hi = sorted((face - side * 0.002, face + side * 0.0007))
    s = tube(name, lo, hi, z, r, mat, y=x, sides=14, axis="Y", bevel_w=0.0002)
    slot = box("c_slot", -0.006, 0.006, -0.0006, 0.0006, -0.0004, 0.0004, None, 0)
    put(slot, Matrix.Translation((x, face + side * 0.0007, z)) @ Matrix.Rotation(math.radians(turn), 4, "Y"))
    return cut(s, slot)


def band(name, x, w, r, mat=BRASS, sides=36):
    """A turned band round the tube with a bead in the middle."""
    return lathe(name, [(x - w / 2, r - 0.0065), (x - w / 2, r + 0.0006), (x - w / 2 + 0.0010, r + 0.0014), (x - w * 0.22, r + 0.0014), (x - w * 0.17, r + 0.0030), (x + w * 0.17, r + 0.0030),
                        (x + w * 0.22, r + 0.0014), (x + w / 2 - 0.0010, r + 0.0014), (x + w / 2, r + 0.0006), (x + w / 2, r - 0.0065)], mat, z=BZ, sides=sides)


ROUND = lambda a: Matrix.Translation((0, 0, BZ)) @ Matrix.Rotation(a, 4, "X")       # local +Z becomes "outwards" at angle a round the tube

# ---------------------------------------------------------------- the lance: fluted shaft and bell
SHAFT = [(0.120, 0.0345), (0.150, 0.0350), (0.200, 0.0342), (0.260, 0.0325), (0.330, 0.0300), (0.415, 0.0272)]
lathe("Shaft", SHAFT, BRONZE, z=BZ, sides=60, flutes=12, flute_depth=0.12, sharp=60)
for i, (x, w) in enumerate(((0.2050, 0.016), (0.3150, 0.014))):
    band("ShaftBand%d" % i, x, w, _interp(SHAFT, x))
band("BellBand", 0.4130, 0.020, 0.0285)
lathe("Bell", [(0.4180, 0.0270), (0.4300, 0.0280), (0.4450, 0.0310), (0.4600, 0.0365), (0.4730, 0.0440), (0.4840, 0.0530), (0.4900, 0.0590), (0.4930, 0.0606), (0.4965, 0.0606),
               (0.4980, 0.0590), (0.4960, 0.0560), (0.4860, 0.0480), (0.4740, 0.0395), (0.4600, 0.0320), (0.4440, 0.0262), (0.4300, 0.0235), (0.4300, 0.0)], BRONZE, z=BZ, sides=44, sharp=50)
lathe("BellRim", [(0.4885 + 0.0032 * math.cos(t), 0.0592 + 0.0032 * math.sin(t)) for t in [2 * math.pi * k / 7 for k in range(7)]], BRASS, z=BZ, sides=44, closed=True, sharp=75)
for i in range(12):                        # raised rays up the outside of the bell
    a = 2 * math.pi * (i + 0.5) / 12
    put(limb("BellRay%02d" % i, [(0.4260, 0, 0.0280, 0.0012, 0.0012), (0.4450, 0, 0.0312, 0.0022, 0.0013), (0.4600, 0, 0.0367, 0.0032, 0.0014), (0.4730, 0, 0.0442, 0.0042, 0.0014), (0.4850, 0, 0.0540, 0.0052, 0.0014)],
             BRASS, sides=6, per=2, round_ends=False), ROUND(a))
for i in range(16):                        # the sunburst: long and short points, none straight up where the sight looks
    a = 2 * math.pi * (i + 0.5) / 16
    n, w = (0.0350, 0.0072) if i % 2 else (0.0220, 0.0056)
    pts = [(0.0, -w), (0.0, w), (n * 0.55, w * 0.50), (n, 0.0004), (n, -0.0004), (n * 0.55, -w * 0.50)]
    bm = bmesh.new()                       # a blade with a ridge down its middle
    ring = [bm.verts.new((x, y, 0.0)) for x, y in pts]
    up, dn = [[bm.verts.new((x, 0, s * t)) for x, t in ((0.0, 0.0026), (n * 0.55, 0.0020))] for s in (1, -1)]
    for q, flip in ((up, False), (dn, True)):
        for f in ((ring[1], ring[2], q[1], q[0]), (ring[2], ring[3], q[1]), (ring[3], ring[4], q[1]), (ring[4], ring[5], q[1]), (ring[5], ring[0], q[0], q[1])):
            bm.faces.new(tuple(reversed(f)) if flip else f)
    bm.faces.new((ring[0], ring[1], up[0]))
    bm.faces.new((ring[1], ring[0], dn[0]))
    put(_obj("SunRay%02d" % i, bm, BRASS, smooth=False), ROUND(a) @ Matrix.Translation((0.4955, 0, 0.0588)) @ Matrix.Rotation(math.radians(-13), 4, "Y"))
lathe("BoreDark", [(0.4304, 0.0232), (0.4306, 0.0)], BLACK, z=BZ, sides=32)
lathe("MuzzleGlow", [(0.4560 + 0.0020 * math.cos(t), 0.0285 + 0.0020 * math.sin(t)) for t in [2 * math.pi * k / 7 for k in range(7)]], GLOW, z=BZ, sides=36, closed=True, sharp=80)
lathe("Emitter", [(0.4300, 0.0060), (0.4420, 0.0055), (0.4440, 0.0078), (0.4470, 0.0078), (0.4490, 0.0048), (0.4620, 0.0040), (0.4660, 0.0064), (0.4710, 0.0072), (0.4760, 0.0060), (0.4800, 0.0)],
      COPPER, z=BZ, sides=18, sharp=50)
for i in range(3):                         # spokes that hold the emitter and the ring
    put(limb("Spoke%d" % i, [(0.4450, 0, 0.0060, 0.0011, 0.0011), (0.4560, 0, 0.0290, 0.0011, 0.0011)], BRASS, sides=6, per=1, round_ends=False), ROUND(2 * math.pi * i / 3 + math.pi))

# vamplate: the lance's hand guard, its wide mouth towards the shooter
VAMP = [(0.0800, 0.0570), (0.0830, 0.0580), (0.0850, 0.0565), (0.0960, 0.0490), (0.1080, 0.0425), (0.1200, 0.0385), (0.1300, 0.0368), (0.1300, 0.0340), (0.1180, 0.0355), (0.1060, 0.0395), (0.0940, 0.0460), (0.0820, 0.0545)]
lathe("Vamplate", VAMP, BRONZE, z=BZ, sides=44, closed=True, sharp=50)
lathe("VampRim", [(0.0820 + 0.0024 * math.cos(t), 0.0572 + 0.0024 * math.sin(t)) for t in [2 * math.pi * k / 6 for k in range(6)]], BRASS, z=BZ, sides=44, closed=True, sharp=80)
for i in range(12):                        # rivets round it
    a = 2 * math.pi * i / 12
    put(lathe("VampRivet%02d" % i, [(-0.001, 0.0019), (0.0005, 0.0018), (0.0013, 0.0)], BRASS, axis="Z", sides=8, sharp=80),
        ROUND(a) @ Matrix.Translation((0.0985, 0, 0.0478)) @ Matrix.Rotation(math.radians(30), 4, "Y"))
band("VampBand", 0.1330, 0.012, 0.0358)

# ---------------------------------------------------------------- the rebuilder's half: body tube, housing, pipes
lathe("BodyTube", [(-0.1980, 0.0300), (0.1250, 0.0300)], STEEL, z=BZ, sides=36)
for i, (x, w) in enumerate(((-0.0700, 0.013), (0.0230, 0.017))):
    band("BodyBand%d" % i, x, w, 0.0300)
housing = plate("Housing", fillet([(-0.0420, 0.0700), (-0.0420, 0.0480), (-0.0300, 0.0345), (0.0980, 0.0345), (0.1120, 0.0480), (0.1120, 0.0700)], [0, 0.012, 0.012, 0.008, 0.010, 0], n=5), 0.0320, BRONZE, bevel_w=0.0020)
for s, side in ((-1, "R"), (1, "L")):
    f = s * 0.0160
    prism("HousingPlate" + side, fillet([(-0.0300, 0.0555), (-0.0240, 0.0400), (0.0920, 0.0400), (0.1000, 0.0555)], [0.003, 0.006, 0.006, 0.003], closed=True, n=4), 0.0020, STEEL, y=f, bevel_w=0.0005)
    for i, (x, z) in enumerate(((-0.0180, 0.0468), (0.0880, 0.0468))):
        yscrew("HousingScrew%s%d" % (side, i), x, z, f + s * 0.0010, s, turn=15 + 55 * i, mat=BRASS)
    shield = fillet([(0.0250, 0.0545), (0.0450, 0.0545), (0.0450, 0.0470), (0.0350, 0.0405), (0.0250, 0.0470)], [0.001, 0.001, 0.005, 0.001, 0.005], closed=True, n=4)
    prism("Shield" + side, shield, 0.0030, BRASS, y=f, bevel_w=0.0005)          # a blank shield: the knight's arms, worn away
    # charge pipes from the chamber to the vamplate
    limb("Pipe" + side, [(-0.2065, s * 0.0290, 0.1080, 0.0030, 0.0030), (-0.1850, s * 0.0320, 0.1080, 0.0030, 0.0030), (-0.1000, s * 0.0320, 0.1080, 0.0030, 0.0030), (0.0300, s * 0.0320, 0.1080, 0.0030, 0.0030),
                         (0.0800, s * 0.0320, 0.1080, 0.0030, 0.0030), (0.1050, s * 0.0290, 0.1050, 0.0030, 0.0030)], COPPER, sides=10, per=2)
    for i, x in enumerate((-0.1720, -0.1080, 0.0600)):
        put(lathe("PipeNut%s%d" % (side, i), [(x - 0.0045, 0.0030), (x - 0.0045, 0.0052), (x + 0.0045, 0.0052), (x + 0.0045, 0.0030)], BRASS, y=s * 0.0320, z=0.1080, sides=6, sharp=20), Matrix.Identity(4))

# shoulder saddle
saddle = loft("Saddle", -0.1880, -0.0820, [(0, 0.0700)], [(-0.188, 0.0500), (-0.170, 0.0440), (-0.135, 0.0470), (-0.100, 0.0430), (-0.082, 0.0490)], [(-0.188, 0.0420), (-0.135, 0.0500), (-0.082, 0.0420)], LEATHER,
              steps=10, sides=18, power=2.8, soften=1)
for i, x in enumerate((-0.1780, -0.0920)):
    lathe("SaddleStrap%d" % i, [(x - 0.0055, 0.0300), (x - 0.0055, 0.0318), (x + 0.0055, 0.0318), (x + 0.0055, 0.0300)], LEATHER, z=BZ, sides=32)

# ---------------------------------------------------------------- charge chamber
C0, C1 = -0.3500, -0.2100
lathe("ChamberFront", [(-0.1900, 0.0295), (-0.1920, 0.0340), (-0.1960, 0.0360), (-0.2020, 0.0420), (-0.2040, 0.0436), (-0.2120, 0.0436), (-0.2140, 0.0424), (-0.2140, 0.0)], BRASS, z=BZ, sides=40)
lathe("ChamberRear", [(-0.3460, 0.0), (-0.3460, 0.0424), (-0.3480, 0.0436), (-0.3560, 0.0436), (-0.3580, 0.0420), (-0.3700, 0.0420), (-0.3712, 0.0408), (-0.3712, 0.0300), (-0.3610, 0.0290), (-0.3610, 0.0)], BRASS, z=BZ, sides=40)
lathe("BreechDark", [(-0.3614, 0.0288), (-0.3616, 0.0)], BLACK, z=BZ, sides=28)
lathe("BreechContact", [(-0.3612, 0.0110), (-0.3640, 0.0105), (-0.3650, 0.0070), (-0.3650, 0.0)], COPPER, z=BZ, sides=20)
lathe("ChamberGlass", [(-0.3470, 0.0355), (-0.3420, 0.0365), (-0.2180, 0.0365), (-0.2130, 0.0355)], GLASS, z=BZ, sides=36, sharp=60)
for i in range(6):
    put(limb("CageRib%d" % i, [(-0.3480, 0, 0.0388, 0.0024, 0.0016), (-0.2800, 0, 0.0398, 0.0024, 0.0016), (-0.2120, 0, 0.0388, 0.0024, 0.0016)], BRASS, sides=8, per=2, round_ends=False), ROUND(2 * math.pi * (i + 0.5) / 6))
lathe("CageHoop", [(-0.2845, 0.0378), (-0.2845, 0.0398), (-0.2755, 0.0398), (-0.2755, 0.0378)], BRASS, z=BZ, sides=40, closed=True)
for nm, x, d in (("Rear", -0.3460, 1), ("Front", -0.2140, -1)):      # electrodes
    lathe("Electrode" + nm, [(x, 0.0180), (x + d * 0.0040, 0.0170), (x + d * 0.0060, 0.0110), (x + d * 0.0130, 0.0100), (x + d * 0.0150, 0.0)], COPPER, z=BZ, sides=20, sharp=45)
N = 36
col = [(-0.3340 + 0.1080 * k / N, 0.0130 + 0.0012 * math.cos(k / N * 8 * math.pi)) for k in range(N + 1)]
lathe("ChamberGlow", [(-0.3360, 0.0)] + col + [(-0.2240, 0.0)], GLOW, z=BZ, sides=16, sharp=85)
wire = [(-0.3340 + 0.1080 * k / 72, 0.0225 * math.cos(k / 72 * 12 * math.pi), BZ + 0.0225 * math.sin(k / 72 * 12 * math.pi), 0.0011, 0.0011) for k in range(73)]
limb("ChamberWire", wire, COPPER, sides=4, per=1)

# ---------------------------------------------------------------- breech cap (moves): hinged on the right, opens sideways
HY = -0.0440
for nm, z0, z1 in (("Lo", BZ - 0.0150, BZ - 0.0055), ("Hi", BZ + 0.0055, BZ + 0.0150)):
    lathe("HingeLug" + nm, [(z0, 0.0052), (z1, 0.0052)], BRASS, axis="Z", x=-0.3700, y=HY - 0.0010, sides=14)
box("HingeRoot", -0.3720, -0.3560, HY - 0.0010, -0.0350, BZ - 0.0150, BZ + 0.0150, BRASS, 0.0010)
cap = lathe("Breech", [(-0.3660, 0.0), (-0.3660, 0.0090), (-0.3690, 0.0100), (-0.3690, 0.0240), (-0.3716, 0.0260), (-0.3716, 0.0408), (-0.3728, 0.0420), (-0.3800, 0.0420), (-0.3815, 0.0405), (-0.3830, 0.0380), (-0.3950, 0.0345),
                       (-0.4030, 0.0270), (-0.4070, 0.0160), (-0.4080, 0.0)], BRONZE, z=BZ, sides=40)
pivot(cap, -0.3700, HY - 0.0010, BZ)
on = lambda ob: ride(ob, cap)
on(lathe("BreechLug", [(BZ - 0.0050, 0.0052), (BZ + 0.0050, 0.0052)], BRONZE, axis="Z", x=-0.3700, y=HY - 0.0010, sides=14))
on(box("BreechArm", -0.3800, -0.3722, HY - 0.0010, -0.0380, BZ - 0.0048, BZ + 0.0048, BRONZE, 0.0008))
on(lathe("BreechPin", [(BZ - 0.0165, 0.0026), (BZ + 0.0165, 0.0026), (BZ + 0.0180, 0.0)], BRIGHT, axis="Z", x=-0.3700, y=HY - 0.0010, sides=10))
on(lathe("BreechStud", [(-0.3630, 0.0), (-0.3635, 0.0060), (-0.3662, 0.0064)], COPPER, z=BZ, sides=16))
on(lathe("BreechRing", [(-0.3765 + 0.0016 * math.cos(t), 0.0420 + 0.0016 * math.sin(t)) for t in [2 * math.pi * k / 6 for k in range(6)]], BRASS, z=BZ, sides=36, closed=True, sharp=80))
for i in range(10):                        # a small sunburst on the cap's back
    on(put(limb("CapRay%d" % i, [(-0.3870, 0, 0.0368, 0.0034, 0.0011), (-0.3960, 0, 0.0338, 0.0027, 0.0011), (-0.4035, 0, 0.0262, 0.0018, 0.0011), (-0.4075, 0, 0.0150, 0.0009, 0.0010)], BRASS, sides=6, per=2, round_ends=False),
           ROUND(2 * math.pi * i / 10)))
on(lathe("CapBoss", [(-0.4070, 0.0095), (-0.4110, 0.0090), (-0.4130, 0.0060), (-0.4180, 0.0056), (-0.4200, 0.0)], BRASS, z=BZ, sides=20))
on(limb("CapLatch", [(-0.3770, 0.0400, BZ, 0.0034, 0.0030), (-0.3770, 0.0470, BZ, 0.0036, 0.0030), (-0.3720, 0.0515, BZ, 0.0034, 0.0030), (-0.3560, 0.0510, BZ, 0.0030, 0.0036), (-0.3500, 0.0530, BZ, 0.0030, 0.0044)], BRIGHT, sides=10, per=3))
motion(cap, "breech", [{"t": 0}, {"t": 0.05}, {"t": 0.20, "rot": [0, 0, 80]}, {"t": 0.70, "rot": [0, 0, 80]}, {"t": 0.88}, {"t": 1}])

# ---------------------------------------------------------------- grips, trigger, guard


def turned_grain(ob, deg):
    """Run the wood's grain down a grip: turn the object's own X that way."""
    m = Matrix.Rotation(math.radians(deg), 4, "Y")
    ob.data.transform(m.inverted())
    ob.matrix_world = m
    return ob


turned_grain(limb("Grip", [(0.0110, 0, 0.0380, 0.0135, 0.0200), (0.0070, 0, 0.0200, 0.0142, 0.0185), (0.0000, 0, 0.0000, 0.0158, 0.0192), (-0.0090, 0, -0.0220, 0.0166, 0.0205),
                           (-0.0180, 0, -0.0440, 0.0160, 0.0205), (-0.0245, 0, -0.0600, 0.0160, 0.0215)], WALNUT, sides=24, per=4, power=2.4, round_ends=False), 110)
put(lathe("GripCap", [(-0.0062, 0.0), (-0.0060, 0.0120), (-0.0045, 0.0172), (-0.0010, 0.0186), (0.0022, 0.0180)], BRASS, axis="Z", sides=28),
    Matrix.Translation((-0.0245, 0, -0.0600)) @ Matrix.Rotation(math.radians(22), 4, "Y") @ Matrix.Diagonal((1.24, 0.95, 1, 1)))
FX = 0.2450                                # front grip: turned, like a tool handle
lathe("FrontGripCollar", [(0.0560, 0.0150), (0.0500, 0.0190), (0.0440, 0.0190), (0.0420, 0.0168), (0.0380, 0.0168), (0.0370, 0.0120)], BRASS, axis="Z", x=FX, sides=28)
band("FrontGripBand", FX, 0.030, _interp(SHAFT, FX) - 0.0010, STEEL)
turned_grain(lathe("FrontGrip", [(0.0385, 0.0150), (0.0340, 0.0152), (0.0200, 0.0168), (0.0040, 0.0180), (-0.0140, 0.0174), (-0.0300, 0.0160), (-0.0400, 0.0164), (-0.0460, 0.0178)], WALNUT, axis="Z", x=FX, sides=24, sharp=60), 90)
lathe("FrontGripCap", [(-0.0450, 0.0184), (-0.0490, 0.0186), (-0.0520, 0.0170), (-0.0545, 0.0100), (-0.0580, 0.0070), (-0.0600, 0.0)], BRASS, axis="Z", x=FX, sides=28)
GX, GZ = 0.0535, 0.0180
bow = [(GX + 0.0335 * math.cos(t), GZ - 0.0200 * math.sin(t)) for t in [math.radians(a) for a in range(0, 181, 12)]]
sweep("Guard", [(0.0910, 0.0350), (0.0878, 0.0270)] + bow + [(0.0195, 0.0230)], 0.0030, 0.0120, BRASS)
limb("Trigger", [(0.0490, 0, 0.0380, 0.0032, 0.0046), (0.0500, 0, 0.0270, 0.0033, 0.0036), (0.0480, 0, 0.0170, 0.0036, 0.0025), (0.0510, 0, 0.0075, 0.0034, 0.0017)], BRIGHT, sides=12, per=5, power=2.4)

# ---------------------------------------------------------------- sights: a flip-up ring and a bead on a stalk
SX = 0.0230
box("SightBase", SX - 0.0085, SX + 0.0085, -0.0080, 0.0080, BZ + 0.0315, BZ + 0.0375, STEEL, 0.0008)
for s in (-1, 1):
    prism("SightEar%d" % s, fillet([(SX - 0.0050, BZ + 0.0365), (SX + 0.0050, BZ + 0.0365), (SX + 0.0050, BZ + 0.0460), (SX - 0.0050, BZ + 0.0460)], [0, 0, 0.0045, 0.0045], closed=False, n=4) if 0 else
          [(SX - 0.0050, BZ + 0.0365), (SX + 0.0050, BZ + 0.0365), (SX + 0.0050, BZ + 0.0430), (SX + 0.0025, BZ + 0.0458), (SX - 0.0025, BZ + 0.0458), (SX - 0.0050, BZ + 0.0430)], 0.0022, STEEL, y=s * 0.0052, bevel_w=0.0004)
tube("SightPin", -0.0082, 0.0082, BZ + 0.0415, 0.0017, BRASS, y=SX, sides=12, axis="Y", bevel_w=0.0003)
RR = 0.0130
box("SightStem", SX - 0.0014, SX + 0.0014, -0.0026, 0.0026, BZ + 0.0390, SIGHT - RR, BRASS, 0.0005)
lathe("SightRing", [(SX - 0.0015, RR - 0.0011), (SX + 0.0015, RR - 0.0011), (SX + 0.0015, RR + 0.0013), (SX - 0.0015, RR + 0.0013)], BRASS, z=SIGHT, sides=32, closed=True)
box("SightWireV", SX - 0.0003, SX + 0.0003, -0.0003, 0.0003, SIGHT - RR, SIGHT - 0.0030, STEEL, 0)
for s in (-1, 1):
    box("SightWireH%d" % s, SX - 0.0003, SX + 0.0003, *sorted((s * 0.0030, s * RR)), SIGHT - 0.0003, SIGHT + 0.0003, STEEL, 0)
limb("FrontStalk", [(0.4130, 0, BZ + 0.0300, 0.0032, 0.0040), (0.4130, 0, BZ + 0.0420, 0.0020, 0.0026), (0.4130, 0, BZ + 0.0600, 0.0013, 0.0016), (0.4130, 0, SIGHT - 0.0030, 0.0010, 0.0012)], BRASS, sides=8, per=3, round_ends=False)
lathe("FrontBead", [(SIGHT - 0.0044, 0.0), (SIGHT - 0.0036, 0.0016), (SIGHT - 0.0022, 0.0022), (SIGHT - 0.0008, 0.0016), (SIGHT, 0.0)], BRASS, axis="Z", x=0.4130, sides=12, sharp=80)

finish(opt["out"], {"asset": "sun_lance", "pack": "aether_arms",
                    "moving_parts": {"breech": [-0.370, HY - 0.0010, BZ]},
                    "interface_cm": {"muzzle": [49.8, 0, BZ * 100], "rear_sight_ring_centre": [SX * 100, 0, SIGHT * 100], "rear_sight_top": [SX * 100, 0, (SIGHT + RR + 0.0013) * 100],
                                     "front_sight_top": [41.3, 0, SIGHT * 100], "left_hand": [FX * 100, 0, 0.0]}})
