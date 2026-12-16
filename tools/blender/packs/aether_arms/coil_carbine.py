# Aether Arms pack, asset 1: the coil carbine, an automatic carbine of our own realm, as an 1890s
# electrical workshop would build it: coil former, copper rings, Leyden jar, gauge. No maker's marks.
# Run by forge.ps1. Muzzle down +X, up +Z, shooter's right -Y. The player looks at it from above and
# from the left, so the gauge and the charging handle are on the left (+Y).
# Origin: the middle of the pistol grip, just behind the trigger.
#
# M_AetherGlow is ONLY the jar's inner column and the ring in the muzzle: its own slot in every export.
# M_JarGlass is the jar's wall: see-through in the game, or the column behind it cannot be seen.
import os, sys, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import bpy, bmesh
from mathutils import Matrix, Vector
from fb_parts import *
from fb_parts import _interp, _obj

opt = args_after_dashes()
reset()

BRASS = material("M_Brass", (0.56, 0.37, 0.135), 1.0, 0.36, grain="metal")
STEEL = material("M_DarkSteel", (0.050, 0.054, 0.064), 1.0, 0.38, grain="metal")
BRIGHT = material("M_SatinSteel", (0.30, 0.30, 0.31), 1.0, 0.36, grain="metal")
COPPER = material("M_Copper", (0.72, 0.27, 0.125), 1.0, 0.28, grain="metal")
WALNUT = material("M_WalnutOiled", (0.074, 0.028, 0.0125), 0.0, 0.50, grain="wood")
EBONITE = material("M_Ebonite", (0.012, 0.010, 0.010), 0.0, 0.38)
ENAMEL = material("M_DialFace", (0.72, 0.68, 0.56), 0.0, 0.45)
RED = material("M_Needle", (0.30, 0.012, 0.008), 0.0, 0.45)
BLACK = material("M_Bore", (0.004, 0.004, 0.004), 0.0, 0.9)
GLASS = material("M_JarGlass", (0.55, 0.80, 0.82), 0.0, 0.06)
GLASS.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.16
GLASS.surface_render_method = "BLENDED"
GLASS["surface"] = "flat"
GLOW = material("M_AetherGlow", (0.10, 0.85, 1.0), 0.0, 0.4)
gb = GLOW.node_tree.nodes["Principled BSDF"]
gb.inputs["Emission Color"].default_value = (0.05, 0.75, 1.0, 1.0)
gb.inputs["Emission Strength"].default_value = 6.0
BRASS["repaint"] = "patina"
WALNUT["repaint"] = "figure"

BZ = 0.072            # barrel and receiver-tube line
TR = 0.0185           # receiver tube radius
SIGHT = 0.1135        # sight line
COIL0, COIL1 = 0.240, 0.440
JX = 0.135            # the jar's centre line


def ride(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    return child


def solid(ob):
    bpy.context.view_layer.objects.active = ob
    for m in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


def put(ob, m):
    ob.data.transform(m)
    return ob


def yscrew(name, x, z, face, side, r=0.0030, turn=20.0, mat=STEEL):
    lo, hi = sorted((face - side * 0.002, face + side * 0.0007))
    s = tube(name, lo, hi, z, r, mat, y=x, sides=14, axis="Y", bevel_w=0.0002)
    slot = box("c_slot", -0.006, 0.006, -0.0006, 0.0006, -0.0004, 0.0004, None, 0)
    put(slot, Matrix.Translation((x, face + side * 0.0007, z)) @ Matrix.Rotation(math.radians(turn), 4, "Y"))
    return cut(s, slot)


def rounded(x0, x1, z0, z1, r, n=5):
    return fillet([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], r, closed=True, n=n)


# ---------------------------------------------------------------- receiver: steel tube over a brass frame
rtube = lathe("ReceiverTube", [(-0.034, TR), (0.205, TR)], STEEL, z=BZ, sides=32)
cut(rtube, put(box("c_slot", 0.074, 0.150, -0.0042, 0.0042, 0.010, 0.030, None, 0),          # the charging handle's slot, left side
               Matrix.Translation((0, 0, BZ)) @ Matrix.Rotation(math.radians(-72), 4, "X")))
lathe("SlotDark", [(0.070, 0.0150), (0.154, 0.0150)], BLACK, z=BZ, sides=20)
lathe("RearCap", [(-0.0505, 0.0), (-0.0500, 0.0060), (-0.0470, 0.0075), (-0.0455, 0.0130), (-0.0415, 0.0178), (-0.0350, 0.0200), (-0.0300, 0.0200), (-0.0290, 0.0186)],
      BRASS, z=BZ, sides=32)
for i, x in enumerate((0.0035, 0.1660)):
    lathe("TubeBand%d" % i, [(x, TR), (x + 0.0008, TR + 0.0013), (x + 0.0052, TR + 0.0013), (x + 0.0060, TR)], BRASS, z=BZ, sides=32)
frame = plate("Frame", fillet([(-0.040, 0.072), (-0.040, 0.046), (-0.028, 0.0345), (0.100, 0.0345), (0.106, 0.0300), (0.166, 0.0300), (0.178, 0.0400), (0.198, 0.0500), (0.198, 0.072)],
                              [0, 0.008, 0.010, 0.004, 0.004, 0.008, 0.010, 0.006, 0], closed=False, n=5), 0.0335, BRASS, bevel_w=0.0022)
for s, side in ((-1, "R"), (1, "L")):
    f = s * 0.01675
    p = prism("SidePlate" + side, fillet([(-0.026, 0.0520), (-0.020, 0.0410), (0.092, 0.0410), (0.102, 0.0365), (0.160, 0.0365), (0.172, 0.0455), (0.184, 0.0520)],
                                         [0.003, 0.005, 0.006, 0.006, 0.006, 0.006, 0.003], closed=True, n=4), 0.0022, STEEL, y=f, bevel_w=0.0005)
    for i, (x, z) in enumerate(((-0.016, 0.0468), (0.095, 0.0455), (0.166, 0.0470))):
        yscrew("PlateScrew%s%d" % (side, i), x, z, f + s * 0.0011, s, turn=15 + 55 * i, mat=BRASS)
yscrew("TriggerPin", 0.048, 0.0378, -0.0167, -1, r=0.0020, turn=80)
yscrew("TriggerPinL", 0.048, 0.0378, 0.0167, 1, r=0.0020, turn=80)

# heat sink on the right: fins across the tube
for i in range(8):
    x = 0.026 + i * 0.0062
    fin = prism("Fin%d" % i, fillet([(-0.0335, 0.0580), (-0.0335, 0.0880), (-0.0120, 0.0900), (-0.0120, 0.0580)], [0.005, 0.007, 0.001, 0.001], closed=True, n=3), 0.0022, STEEL, bevel_w=0.0003)
    put(fin, Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z"))
box("FinRoot", 0.0235, 0.0718, -0.0215, -0.0120, 0.0600, 0.0865, BRASS, 0.0010)

# gauge on the left, tilted up at the shooter
DA = math.radians(48)
DIAL = Matrix.Translation((0.044, 0, BZ)) @ Matrix.Rotation(-(math.pi / 2 - DA), 4, "X")
put(lathe("GaugeCase", [(0.010, 0.0110), (0.0200, 0.0110), (0.0212, 0.0150), (0.0275, 0.0155), (0.0285, 0.0150), (0.0288, 0.0136), (0.0268, 0.0130), (0.0268, 0.0)],
          BRASS, axis="Z", sides=32), DIAL)
put(lathe("GaugeFace", [(0.0262, 0.0131), (0.0270, 0.0131), (0.0270, 0.0)], ENAMEL, axis="Z", sides=32), DIAL)
for i in range(9):
    a = math.radians(-120 + 30 * i)
    long = i % 2 == 0
    t = box("Tick%d" % i, 0.0088 if long else 0.0098, 0.0117, -0.00045, 0.00045, 0.02695, 0.02715, BLACK, 0)
    put(t, DIAL @ Matrix.Rotation(a, 4, "Z"))
put(prism("Needle", [(-0.0030, 0.0274), (0.0100, 0.0274), (0.0100, 0.0278), (-0.0030, 0.0278)], 0.0011, RED, bevel_w=0), DIAL @ Matrix.Rotation(math.radians(38), 4, "Z"))
put(lathe("NeedleHub", [(0.0268, 0.0021), (0.0284, 0.0019), (0.0288, 0.0)], BRASS, axis="Z", sides=14), DIAL)

# ---------------------------------------------------------------- charging handle, left side (moves)
CA = Matrix.Translation((0.142, 0, BZ)) @ Matrix.Rotation(math.radians(-72), 4, "X")
charger = put(lathe("Charger", [(0.0120, 0.0036), (0.0245, 0.0034), (0.0255, 0.0056), (0.0275, 0.0070), (0.0330, 0.0072), (0.0375, 0.0062), (0.0395, 0.0036), (0.0400, 0.0)],
                    BRIGHT, axis="Z", sides=20), CA)
pivot(charger, 0.142, 0.0, BZ)
ride(put(box("ChargerShoe", -0.0075, 0.0075, -0.0036, 0.0036, 0.0150, 0.0205, BRIGHT, 0.0008), CA), charger)
motion(charger, "charger", [{"t": 0}, {"t": 0.82}, {"t": 0.90, "move": [-0.040, 0, 0]}, {"t": 0.97}, {"t": 1}])

# ---------------------------------------------------------------- barrel: ebonite former, copper rings, two rails
lathe("BarrelRoot", [(0.2035, 0.0186), (0.2045, 0.0212), (0.2100, 0.0212), (0.2108, 0.0165), (0.2138, 0.0165), (0.2144, 0.0212), (0.2164, 0.0212), (0.2170, 0.0165),
                     (0.2200, 0.0165), (0.2206, 0.0212), (0.2226, 0.0212), (0.2232, 0.0165), (0.2262, 0.0165), (0.2268, 0.0232), (0.2340, 0.0232), (0.2350, 0.0222)],
      BRASS, z=BZ, sides=32)
lathe("Former", [(0.234, 0.0138), (0.447, 0.0138)], EBONITE, z=BZ, sides=24)
N = 23
for i in range(N):
    x = COIL0 + (COIL1 - COIL0) * i / (N - 1)
    prof = [(x + 0.0030 * math.cos(t), 0.0166 + 0.0030 * math.sin(t)) for t in [2 * math.pi * k / 5 + 0.3 for k in range(5)]]
    lathe("Coil%02d" % i, prof, COPPER, z=BZ, sides=20, closed=True, sharp=80)
lathe("FrontCollar", [(0.4450, 0.0150), (0.4455, 0.0222), (0.4465, 0.0232), (0.4555, 0.0232), (0.4565, 0.0222), (0.4575, 0.0130)], BRASS, z=BZ, sides=32)
for nm, z in (("Top", BZ + 0.0236), ("Bottom", BZ - 0.0236)):
    box("Rail" + nm, 0.2200, 0.4600, -0.0032, 0.0032, z - 0.0020, z + 0.0020, STEEL, 0.0007)
    for i, x in enumerate((0.2304, 0.4510)):
        s = 1 if nm == "Top" else -1
        lathe("RailScrew%s%d" % (nm, i), [(z + s * 0.0015, 0.0025), (z + s * 0.0030, 0.0023), (z + s * 0.0033, 0.0)], BRASS, axis="Z", x=x, sides=12)
# muzzle: a small trumpet with stacked insulator discs behind it
lathe("MuzzleCore", [(0.456, 0.0105), (0.480, 0.0105)], EBONITE, z=BZ, sides=24)
for i in range(3):
    x = 0.4605 + i * 0.0055
    lathe("Insulator%d" % i, [(x, 0.0105), (x + 0.0004, 0.0150 - i * 0.0008), (x + 0.0016, 0.0158 - i * 0.0008), (x + 0.0028, 0.0150 - i * 0.0008), (x + 0.0032, 0.0105)], ENAMEL, z=BZ, sides=24, sharp=75)
lathe("Trumpet", [(0.4765, 0.0108), (0.4775, 0.0128), (0.4810, 0.0128), (0.4860, 0.0136), (0.4920, 0.0158), (0.4970, 0.0188), (0.4990, 0.0196), (0.5000, 0.0190),
                  (0.4985, 0.0168), (0.4930, 0.0138), (0.4860, 0.0112), (0.4800, 0.0100), (0.4800, 0.0)], BRASS, z=BZ, sides=32)
lathe("MuzzleDark", [(0.4803, 0.0098), (0.4806, 0.0)], BLACK, z=BZ, sides=24)
lathe("MuzzleGlow", [(0.4915 + 0.0013 * math.cos(t), 0.0125 + 0.0013 * math.sin(t)) for t in [2 * math.pi * k / 6 for k in range(6)]], GLOW, z=BZ, sides=28, closed=True, sharp=75)
lathe("Emitter", [(0.4800, 0.0030), (0.4890, 0.0030), (0.4910, 0.0044), (0.4935, 0.0048), (0.4965, 0.0036), (0.4975, 0.0)], COPPER, z=BZ, sides=16, sharp=60)
# cloth-covered lead from the receiver to the coil's far end is hidden in the rail; the near one shows
limb("Lead", [(0.180, 0.0150, 0.0830, 0.0019, 0.0019), (0.192, 0.0200, 0.0875, 0.0019, 0.0019), (0.208, 0.0236, 0.0860, 0.0019, 0.0019), (0.226, 0.0240, 0.0820, 0.0019, 0.0019),
              (0.240, 0.0190, 0.0790, 0.0019, 0.0019)], COPPER, sides=8, per=4)
for nm, p in (("A", (0.180, 0.0150, 0.0830)), ("B", (0.240, 0.0180, 0.0790))):
    n = Vector((0, p[1], p[2] - BZ)).normalized()
    put(lathe("Terminal" + nm, [(0.0150, 0.0040), (0.0215, 0.0040), (0.0222, 0.0030), (0.0245, 0.0030), (0.0250, 0.0)], BRASS, axis="Z", sides=6, sharp=20),
        Matrix.Translation((p[0], 0, BZ)) @ Vector((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4())

# ---------------------------------------------------------------- wood: forend, grip, shoulder stock
fore = loft("Forend", 0.2080, 0.3500, [(0.208, 0.0560), (0.350, 0.0560)], [(0.208, 0.0300), (0.225, 0.0260), (0.300, 0.0270), (0.335, 0.0330), (0.350, 0.0420)],
            [(0.208, 0.0360), (0.230, 0.0400), (0.310, 0.0385), (0.335, 0.0340), (0.350, 0.0270)], WALNUT, steps=10, sides=20, power=2.5, soften=1)
solid(fore)
cut(fore, tube("c_coil", 0.10, 0.45, BZ, 0.0205, None, sides=28))
bevel(fore, 0.0006)
grip = limb("Grip", [(0.0110, 0, 0.0380, 0.0135, 0.0200), (0.0070, 0, 0.0200, 0.0142, 0.0185), (0.0000, 0, 0.0000, 0.0158, 0.0192), (-0.0090, 0, -0.0220, 0.0166, 0.0205),
                     (-0.0180, 0, -0.0440, 0.0160, 0.0205), (-0.0245, 0, -0.0600, 0.0160, 0.0215)], WALNUT, sides=24, per=4, power=2.4, round_ends=False)
along = Matrix.Rotation(math.radians(90 + 20), 4, "Y")      # the wood's grain runs down the grip: turn its own X that way
grip.data.transform(along.inverted())
grip.matrix_world = along
gm = Matrix.Translation((-0.0245, 0, -0.0600)) @ Matrix.Rotation(math.radians(22), 4, "Y")
cap = lathe("GripCap", [(-0.0062, 0.0), (-0.0060, 0.0120), (-0.0045, 0.0172), (-0.0010, 0.0186), (0.0022, 0.0180)], BRASS, axis="Z", sides=28)
put(cap, gm @ Matrix.Diagonal((1.24, 0.95, 1, 1)))
for s, side in ((-1, "R"), (1, "L")):        # a brass medallion in the grip
    lo, hi = sorted((s * 0.0120, s * 0.0166))
    tube("GripMedal" + side, lo, hi, -0.0050, 0.0052, BRASS, y=-0.0020, sides=20, axis="Y", bevel_w=0.0006)

st_top = [(-0.252, 0.0700), (-0.150, 0.0760), (-0.080, 0.0800), (-0.046, 0.0820)]
st_bot = [(-0.252, -0.0400), (-0.170, -0.0020), (-0.100, 0.0260), (-0.060, 0.0430), (-0.046, 0.0480)]
st_w = [(-0.252, 0.0380), (-0.120, 0.0340), (-0.070, 0.0290), (-0.046, 0.0270)]
stock = loft("Stock", -0.2460, -0.0380, st_top, st_bot, st_w, WALNUT, steps=13, sides=20, power=2.5, soften=1)
butt = loft("ButtPlate", -0.2520, -0.2450, [(0, 0.0712)], [(0, -0.0395)], [(0, 0.0395)], BRASS, steps=2, sides=24, power=2.5, subsurf=0, soften=0)
bevel(butt, 0.0012)
ferr = loft("StockFerrule", -0.0640, -0.0380, [(0, 0.0830)], [(-0.064, 0.0395), (-0.038, 0.0460)], [(0, 0.0305)], STEEL, steps=3, sides=24, power=2.6, subsurf=0, soften=0)
bevel(ferr, 0.0008)
yscrew("FerruleScrewR", -0.051, 0.062, -0.0153, -1, mat=BRASS)
yscrew("FerruleScrewL", -0.051, 0.062, 0.0153, 1, mat=BRASS)

# ---------------------------------------------------------------- trigger and guard
GX, GZ = 0.0535, 0.0180
bow = [(GX + 0.0335 * math.cos(t), GZ - 0.0200 * math.sin(t)) for t in [math.radians(a) for a in range(0, 181, 12)]]
sweep("Guard", [(0.0910, 0.0350), (0.0878, 0.0270)] + bow + [(0.0195, 0.0230)], 0.0030, 0.0120, BRASS)
limb("Trigger", [(0.0490, 0, 0.0380, 0.0032, 0.0046), (0.0500, 0, 0.0270, 0.0033, 0.0036), (0.0480, 0, 0.0170, 0.0036, 0.0025), (0.0510, 0, 0.0075, 0.0034, 0.0017)], BRIGHT, sides=12, per=5, power=2.4)

# ---------------------------------------------------------------- the jar (moves): hangs in a brass socket
lathe("JarSocket", [(0.0340, 0.0150), (0.0340, 0.0262), (0.0300, 0.0262), (0.0285, 0.0285), (0.0225, 0.0285), (0.0215, 0.0275), (0.0215, 0.0238), (0.0320, 0.0238)], BRASS, axis="Z", x=JX, sides=36, closed=True)
lathe("SocketDark", [(0.0296, 0.0), (0.0296, 0.0240)], BLACK, axis="Z", x=JX, sides=24)
jar = lathe("Jar", [(0.0285, 0.0), (0.0285, 0.0225), (0.0265, 0.0232), (0.0175, 0.0232), (0.0170, 0.0250), (0.0125, 0.0250), (0.0115, 0.0236), (0.0115, 0.0100)], BRASS, axis="Z", x=JX, sides=36)
pivot(jar, JX, 0.0, 0.0285)
on = lambda ob: ride(ob, jar)
on(lathe("JarGlass", [(0.0122, 0.0205), (0.0090, 0.0224), (0.0040, 0.0232), (-0.0600, 0.0232), (-0.0650, 0.0222), (-0.0670, 0.0200)], GLASS, axis="Z", x=JX, sides=32, sharp=60))
col = [(0.0115 - 0.0775 * k / 24, 0.0084 + 0.0013 * math.cos(k / 24 * 10 * math.pi)) for k in range(25)]      # a column of standing light
on(lathe("JarGlow", [(0.0125, 0.0)] + col + [(-0.0665, 0.0)], GLOW, axis="Z", x=JX, sides=14, sharp=85))
hx = []                                        # a copper wire wound round the glowing column
for k in range(71):
    t = k / 70
    hx.append((JX + 0.0142 * math.cos(t * 10 * math.pi), 0.0142 * math.sin(t * 10 * math.pi), 0.0115 - t * 0.0750, 0.00085, 0.00085))
on(limb("JarWire", hx, COPPER, sides=4, per=1))
on(lathe("JarBase", [(-0.0590, 0.0236), (-0.0590, 0.0250), (-0.0640, 0.0254), (-0.0655, 0.0243), (-0.0710, 0.0243), (-0.0725, 0.0250), (-0.0750, 0.0240), (-0.0775, 0.0170),
                     (-0.0785, 0.0085), (-0.0830, 0.0075), (-0.0865, 0.0086), (-0.0895, 0.0066), (-0.0905, 0.0)], BRASS, axis="Z", x=JX, sides=36))
for i in range(4):                             # cage rods
    a = math.radians(45 + 90 * i)
    on(lathe("JarRod%d" % i, [(0.0130, 0.0015), (-0.0600, 0.0015)], BRASS, axis="Z", x=JX + 0.0248 * math.cos(a), y=0.0248 * math.sin(a), sides=8))
on(lathe("JarTerminal", [(0.0280, 0.0030), (0.0330, 0.0030), (0.0345, 0.0052), (0.0375, 0.0060), (0.0405, 0.0048), (0.0415, 0.0)], COPPER, axis="Z", x=JX, sides=16, sharp=60))
motion(jar, "jar", [{"t": 0}, {"t": 0.10}, {"t": 0.35, "move": [0, 0, -0.16]}, {"t": 0.55, "move": [0, 0, -0.16]}, {"t": 0.80}, {"t": 1}])

# ---------------------------------------------------------------- sights: open notch and post
base = prism("RearSightBase", [(0.0110, 0.0880), (0.0420, 0.0880), (0.0410, 0.0930), (0.0220, 0.0990), (0.0130, 0.1010)], 0.0100, STEEL, bevel_w=0.0006)
leaf = prism("RearSightLeaf", [(0.0145, 0.0945), (0.0185, 0.0945), (0.0180, SIGHT), (0.0155, SIGHT)], 0.0130, STEEL, bevel_w=0)
cut(leaf, box("c_n", 0.0, 0.04, -0.0016, 0.0016, SIGHT - 0.0042, 0.2, None, 0))
bevel(leaf, 0.0005)
prism("FrontSightBase", [(0.4390, 0.0960), (0.4590, 0.0960), (0.4560, 0.1010), (0.4450, 0.1010)], 0.0090, STEEL, bevel_w=0.0006)
prism("FrontSightPost", [(0.4470, 0.1000), (0.4535, 0.1000), (0.4520, SIGHT), (0.4495, SIGHT)], 0.0022, BRASS, bevel_w=0.0002)

finish(opt["out"], {"asset": "coil_carbine", "pack": "aether_arms",
                    "moving_parts": {"jar": [JX, 0, 0.0285], "charger": [0.142, 0, BZ]},
                    "interface_cm": {"muzzle": [50.0, 0, BZ * 100], "rear_sight_top": [1.675, 0, SIGHT * 100],
                                     "front_sight_top": [45.08, 0, SIGHT * 100], "left_hand": [28.0, 0, 3.4]}})
