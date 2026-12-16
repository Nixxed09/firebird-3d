# Period Arms pack, asset 3: a short side-by-side hammer shotgun of the 1880s (our own model of the
# type; no maker's name or marks on it). Run by forge.ps1. Muzzle down +X, up +Z, shooter's right -Y.
# Origin: the middle of the wrist, where the right hand closes, just behind the rear trigger.
#
# Outline: traced with ref_trace.py from refs/01_CoachGun (a 20 inch coach gun) at 0.90 m overall;
# model x = traced x - 0.300, model z = traced z + 0.058 (barrel top line). The wrist is straight, as on
# guns of the 1880s; the photographed modern one has a pistol grip.
# Action: refs 05, 06 and 08 (an 1880s-1910s centrefire hammer gun): rounded fences, strikers set in
# them, S-shaped hammers outside the lock plates, a top lever between them, flat bar under the barrels.
import os, sys, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import bpy, bmesh
from mathutils import Matrix, Vector
from fb_parts import *
from fb_parts import _interp, _obj

opt = args_after_dashes()
reset()

BLUED = material("M_BluedSteel", (0.042, 0.052, 0.078), 1.0, 0.34, grain="metal")
CASE = material("M_CaseSteel", (0.175, 0.160, 0.148), 1.0, 0.42, grain="metal")
STEEL = material("M_GreySteel", (0.095, 0.092, 0.092), 1.0, 0.40, grain="metal")
BRIGHT = material("M_SatinSteel", (0.30, 0.30, 0.31), 1.0, 0.38, grain="metal")
BRASS = material("M_Brass", (0.66, 0.45, 0.17), 1.0, 0.34, grain="metal")
WALNUT = material("M_WalnutOiled", (0.074, 0.028, 0.0125), 0.0, 0.50, grain="wood")
BLACK = material("M_Bore", (0.004, 0.004, 0.004), 0.0, 0.9)
CASE["repaint"] = "case"            # tints added after the bake (repaint.py)
WALNUT["repaint"] = "figure"

TOP = 0.058                      # the barrels' top line: dead straight
BREECH, MUZZLE = 0.105, 0.605    # 0.50 m barrels
HINGE = (0.172, 0.0, 0.0135)
RB, RM = 0.0142, 0.0115          # outside radius at breech and muzzle
BORE = 0.0093


def solid(ob):
    bpy.context.view_layer.objects.active = ob
    for m in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


def ride(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    return child


def yscrew(name, x, z, face, side, r=0.0034, turn=20.0, proud=0.0006, mat=STEEL):
    lo, hi = sorted((face - side * 0.002, face + side * proud))
    s = tube(name, lo, hi, z, r, mat, y=x, sides=16, axis="Y", bevel_w=0.0002)
    slot = box("c_slot", -0.006, 0.006, -0.0006, 0.0006, -0.00045, 0.00045, None, 0)
    slot.data.transform(Matrix.Rotation(math.radians(turn), 4, "Y"))
    slot.data.transform(Matrix.Translation((x, face + side * proud, z)))
    return cut(s, slot)


def zscrew(name, x, z, r=0.0036, turn=70.0, slope=0.0, up=1, mat=STEEL):
    s = lathe(name, [(-0.002, r), (0.0004, r), (0.0007, r * 0.85)], mat, axis="Z", sides=16)
    slot = box("c_slot", -0.006, 0.006, -0.00045, 0.00045, 0.0002, 0.002, None, 0)
    slot.data.transform(Matrix.Rotation(math.radians(turn), 4, "Z"))
    cut(s, slot)
    s.data.transform(Matrix.Rotation(-slope if up > 0 else math.pi - slope, 4, "Y"))
    s.data.transform(Matrix.Translation((x, 0, z)))
    return s


# ---------------------------------------------------------------- wood: butt stock
stock_top = [(-0.300, -0.0150), (-0.210, -0.0040), (-0.142, 0.0060), (-0.097, 0.0125), (-0.074, 0.0145), (-0.056, 0.0085),
             (-0.030, 0.0110), (0.000, 0.0190), (0.030, 0.0320), (0.055, 0.0400), (0.090, 0.0440)]
stock_bot = [(-0.300, -0.1460), (-0.210, -0.1100), (-0.142, -0.0810), (-0.075, -0.0530), (-0.030, -0.0325), (0.000, -0.0215),
             (0.030, -0.0125), (0.060, -0.0050), (0.090, -0.0010)]
stock_w = [(-0.300, 0.0450), (-0.140, 0.0430), (-0.080, 0.0380), (-0.030, 0.0340), (0.000, 0.0355), (0.030, 0.0400), (0.090, 0.0425)]
stock = loft("Stock", -0.296, 0.0885, stock_top, stock_bot, stock_w, WALNUT, steps=26, sides=20, power=2.35, soften=1)
for v in stock.data.vertices:                # the head of the stock has flat sides for the lock plates
    k = max(0.0, min(1.0, (v.co.x + 0.02) / 0.06))
    if k and abs(v.co.y) > 1e-6:
        w = _interp(stock_w, v.co.x) / 2
        v.co.y = math.copysign(min(w, abs(v.co.y) * (1 + 0.16 * k)), v.co.y)
BC, BH = -0.080, 0.066


def butt_curve(z):
    return 0.007 * (1 - ((z - BC) / BH) ** 2) - 0.002


for v in stock.data.vertices:
    if v.co.x < -0.278:
        v.co.x += butt_curve(v.co.z) * (-0.278 - v.co.x) / 0.018
solid(stock)
butt = loft("ButtPlate", -0.3035, -0.2955, [(0, -0.0138)], [(0, -0.1462)], [(0, 0.0462)], STEEL, steps=2, sides=24,
            power=2.35, subsurf=0, soften=0)
bevel(butt, 0.0012)
for v in butt.data.vertices:
    v.co.x += butt_curve(v.co.z)
for i, z in enumerate((-0.045, -0.118)):
    x = -0.3040 + butt_curve(z)
    s = tube("ButtScrew%d" % i, x, x + 0.002, z, 0.0040, BLUED, sides=14, bevel_w=0.0003)

# ---------------------------------------------------------------- action: bar, standing breech, fences
bar = prism("ActionBar", fillet([(0.080, -0.0005), (0.158, 0.0010), (0.182, 0.0030), (0.1825, 0.0250), (0.172, 0.0298), (0.080, 0.0298)],
                                [0.0005, 0.02, 0.011, 0.010, 0.004, 0.0005], closed=True, n=5), 0.0425, CASE, bevel_w=0)
cut(bar, box("c_lump", 0.112, 0.166, -0.0065, 0.0065, 0.006, 0.05, None, 0))     # the slot the barrel lump drops into
bevel(bar, 0.0016, segments=3)
breech = loft("StandingBreech", 0.046, BREECH, [(0.046, 0.0385), (0.066, 0.0500), (0.084, 0.0570), (0.095, 0.0586), (BREECH, 0.0586)],
              [(0.046, 0.0100), (0.085, 0.0020), (BREECH, 0.0020)],
              [(0.046, 0.0200), (0.066, 0.0235), (0.078, 0.0360), (0.088, 0.0520), (0.096, 0.0572), (BREECH, 0.0576)],
              CASE, steps=10, sides=24, power=3.0, subsurf=1, soften=0)
solid(breech)
cut(breech, box("c_under", 0.02, 0.2, -0.05, 0.05, -0.05, 0.0285, None, 0))      # below the barrels only the bar carries on
cut(breech, box("c_ext", 0.0925, 0.12, -0.0046, 0.0046, 0.0505, 0.07, None, 0))  # seat of the rib extension
bevel(breech, 0.0008)
for s, side in ((-1, "R"), (1, "L")):
    ball = loft("Fence" + side, 0.0740, 0.0985, [(0.074, 0.0500), (0.080, 0.0548), (0.088, 0.0566), (0.0985, 0.0570)],
                [(0.074, 0.0400), (0.080, 0.0345), (0.088, 0.0310), (0.0985, 0.0300)],
                [(0.074, 0.0100), (0.080, 0.0190), (0.088, 0.0236), (0.0985, 0.0250)], CASE, steps=6, sides=16, power=2.0,
                y=s * 0.0157, subsurf=1, soften=0)
    st = lathe("Striker" + side, [(-0.0125, 0.0), (-0.0125, 0.0026), (-0.0118, 0.0033), (-0.0065, 0.0033), (-0.0060, 0.0025), (-0.0042, 0.0025),
                                  (-0.0040, 0.0052), (0.0005, 0.0052), (0.004, 0.0060)], BRIGHT, sides=16)
    st.data.transform(Matrix.Translation((0.0790, s * 0.0172, 0.0470)))
    tube("FiringPin" + side, BREECH - 0.001, BREECH + 0.0004, 0.0438, 0.0016, BRIGHT, y=s * 0.0142, sides=10)
for y, n in ((-1, "R"), (1, "L")):
    yscrew("HingePin" + n, HINGE[0], HINGE[2], y * 0.02125, y, r=0.0056, turn=35, proud=0.0005, mat=CASE)


def strap(name, table, x0, x1, width, side, mat, thick, sink, n=14, taper=0.0):
    xs = [x0 + (x1 - x0) * k / n for k in range(n + 1)]
    inner = [(x, _interp(table, x) - side * sink) for x in xs]
    outer = [(x, _interp(table, x) + side * (thick - sink)) for x in reversed(xs)]
    ob = prism(name, inner + outer if side > 0 else list(reversed(inner + outer)), width, mat, bevel_w=0)
    for v in ob.data.vertices:
        if v.co.x < x0 + 0.03:
            v.co.y *= 1 - taper * (1 - (v.co.x - x0) / 0.03) ** 2
    return bevel(ob, 0.0004)


tang = strap("TopTang", stock_top, -0.046, 0.066, 0.0118, +1, CASE, 0.0048, 0.0041, taper=0.55)
zscrew("TangScrewRear", -0.026, _interp(stock_top, -0.026) + 0.0004, slope=0.26, turn=15)

# ---------------------------------------------------------------- lock plates, let into the wood
PLATE = fillet([(0.150, 0.0045), (0.154, 0.0150), (0.148, 0.0262), (0.098, 0.0272), (0.070, 0.0310), (0.040, 0.0270), (0.008, 0.0145),
                (-0.022, -0.0040), (-0.006, -0.0098), (0.030, -0.0058), (0.080, 0.0020)],
               [0.006, 0.008, 0.006, 0.02, 0.03, 0.05, 0.05, 0.005, 0.03, 0.05, 0.05], closed=True, n=5)
PC = (0.070, 0.0115)
INNER = [(PC[0] + (x - PC[0]) * 0.958, PC[1] + (z - PC[1]) * 0.80) for x, z in PLATE]


def plate_y(x):                  # the plates close in towards the wrist
    return 0.0184 + (x + 0.022) * 0.0225


for s, side in ((-1, "R"), (1, "L")):
    for nm, pts, t, off in (("LockPlate", PLATE, 0.0046, 0.0), ("LockPanel", INNER, 0.0030, 0.0010)):
        p = prism(nm + side, pts, t, CASE, bevel_w=0)
        for v in p.data.vertices:
            v.co.y += s * (plate_y(v.co.x) + off)
        if nm == "LockPlate":
            bevel(p, 0.0007)
            solid(p)
            inlet(stock, p, gap=0.0004)
        else:
            bevel(p, 0.0003, segments=1)
    face = lambda x: plate_y(x) + 0.0025
    yscrew("LockScrewA" + side, 0.020, 0.0030, s * face(0.020), s, turn=25)
    yscrew("LockScrewB" + side, 0.134, 0.0150, s * face(0.134), s, r=0.0030, turn=110)
    yscrew("LockScrewC" + side, 0.006, 0.0005, s * face(0.006), s, r=0.0022, turn=70)
bevel(stock, 0.0005)

# ---------------------------------------------------------------- hammers: S-shaped, outside the plates
HP = (0.044, 0.0112)
for s, side in ((-1, "r"), (1, "l")):
    Y = lambda y: s * y
    h = lathe("Hammer_" + side, [(0.0205, 0.0096), (0.0276, 0.0096), (0.0286, 0.0088), (0.0290, 0.0060)], STEEL, axis="Y", sides=24,
              x=HP[0], z=HP[1])
    if s < 0:
        for v in h.data.vertices:
            v.co.y = -v.co.y
        h.data.flip_normals()
    pivot(h, HP[0], s * 0.024, HP[1])
    ride(limb("HamNeck" + side, [(0.046, Y(0.0250), 0.0130, 0.0036, 0.0085), (0.0535, Y(0.0258), 0.0230, 0.0036, 0.0068),
                                 (0.0560, Y(0.0250), 0.0320, 0.0037, 0.0052), (0.0520, Y(0.0220), 0.0405, 0.0040, 0.0048),
                                 (0.0470, Y(0.0192), 0.0470, 0.0044, 0.0052)], STEEL, sides=12, per=3, power=2.3), h)
    ride(limb("HamHead" + side, [(0.0430, Y(0.0188), 0.0472, 0.0040, 0.0044), (0.0520, Y(0.0183), 0.0474, 0.0046, 0.0050),
                                 (0.0600, Y(0.0177), 0.0472, 0.0048, 0.0052), (0.0635, Y(0.0174), 0.0471, 0.0056, 0.0060),
                                 (0.0658, Y(0.0172), 0.0470, 0.0056, 0.0060)], STEEL, sides=16, per=3, round_ends=False), h)
    ride(limb("HamSpur" + side, [(0.0470, Y(0.0190), 0.0470, 0.0040, 0.0044), (0.0415, Y(0.0196), 0.0525, 0.0036, 0.0036),
                                 (0.0360, Y(0.0202), 0.0572, 0.0038, 0.0029), (0.0290, Y(0.0208), 0.0597, 0.0048, 0.0025),
                                 (0.0215, Y(0.0210), 0.0590, 0.0050, 0.0024)], STEEL, sides=12, per=3, power=2.4), h)
    for i in range(5):           # thumb lines
        x = 0.0212 + i * 0.0021
        zt = _interp([(0.0212, 0.0611), (0.0250, 0.0620), (0.0300, 0.0619)], x)
        ride(box("HamRidge%s%d" % (side, i), x, x + 0.0010, *sorted((Y(0.0180), Y(0.0238))), zt - 0.0012, zt + 0.0003, STEEL, 0), h)
    ride(yscrew("HamScrew" + side, HP[0], HP[1], Y(0.0290), s, r=0.0048, turn=40, proud=0.0010, mat=BRIGHT), h)
    motion(h, "hammer_" + side, [{"t": 0}, {"t": 0.85}, {"t": 0.95, "rot": [0, -42, 0]}, {"t": 1}])

# ---------------------------------------------------------------- top lever
LP = (0.070, 0.0, 0.0500)
lever = lathe("TopLever", [(0.0480, 0.0072), (0.0548, 0.0072), (0.0556, 0.0064)], CASE, axis="Z", x=LP[0], sides=24)
pivot(lever, *LP)
ride(limb("LeverArm", [(0.0680, 0, 0.0525, 0.0060, 0.0024), (0.0550, 0, 0.0490, 0.0042, 0.0026), (0.0400, 0, 0.0432, 0.0034, 0.0025),
                       (0.0270, 0, 0.0378, 0.0042, 0.0024), (0.0170, 0, 0.0350, 0.0064, 0.0025), (0.0095, 0, 0.0350, 0.0062, 0.0026)],
          CASE, sides=12, per=4, power=2.5), lever)
for i in range(5):
    x = 0.0100 + i * 0.0024
    ride(box("LeverRidge%d" % i, x, x + 0.0011, -0.0038, 0.0038, 0.0366, 0.0377, CASE, 0), lever)
ls = zscrew("LeverScrew", LP[0], 0.0554, r=0.0044, turn=65, mat=BRIGHT)
ride(ls, lever)
motion(lever, "lever", [{"t": 0}, {"t": 0.10, "rot": [0, 0, 27]}, {"t": 0.72, "rot": [0, 0, 27]}, {"t": 0.85}, {"t": 1}])

# ---------------------------------------------------------------- barrels and everything that swings with them


def barrel(side, s):
    prof = [(BREECH + 0.0003, RB - 0.0006), (BREECH + 0.0012, RB), (0.175, RB - 0.0002), (0.300, 0.0124), (0.450, 0.0117), (MUZZLE - 0.0010, RM),
            (MUZZLE, RM - 0.0008), (MUZZLE, BORE), (MUZZLE - 0.070, BORE), (MUZZLE - 0.070, 0.0)]
    b = lathe("Barrel" + side, [(BREECH + 0.0003, 0.0)] + prof, BLUED, sides=36)
    for v in b.data.vertices:    # top line straight, and the pair closes in towards the muzzle
        r = _interp([(BREECH, RB), (0.175, RB - 0.0002), (0.300, 0.0124), (0.450, 0.0117), (MUZZLE, RM)], v.co.x)
        v.co.z += TOP - r
        v.co.y += s * (r - 0.0001)
    return b


barrels = barrel("R", -1)
pivot(barrels, *HINGE)
on = lambda ob: ride(ob, barrels)
on(barrel("L", 1))
for s, side in ((-1, "R"), (1, "L")):
    on(tube("BoreDark" + side, MUZZLE - 0.0698, MUZZLE - 0.0690, TOP - RM, BORE * 1.0, BLACK, y=s * RM, sides=24))
    on(lathe("Shell" + side, [(BREECH - 0.0002, 0.0), (BREECH - 0.0002, 0.0030), (BREECH + 0.0001, 0.0030), (BREECH + 0.0001, 0.0034), (BREECH - 0.0004, 0.0037),
                              (BREECH - 0.0004, 0.0100), (BREECH + 0.0002, 0.0110), (BREECH + 0.0010, 0.0110)], BRASS,
             y=s * RB, z=TOP - RB, sides=28))
    on(lathe("Primer" + side, [(BREECH - 0.00035, 0.0), (BREECH - 0.00035, 0.0024), (BREECH + 0.0003, 0.0028)], BRIGHT, y=s * RB, z=TOP - RB, sides=14))
    on(lathe("ChamberEdge" + side, [(BREECH - 0.00005, 0.0112), (BREECH - 0.00005, 0.0118), (BREECH + 0.001, 0.0118), (BREECH + 0.001, 0.0112)], BLACK,
             y=s * RB, z=TOP - RB, sides=28, closed=True))
# top rib: raised, a shallow groove down it, running back into the standing breech
rib = box("Rib", 0.0940, MUZZLE - 0.0010, -0.0042, 0.0042, 0.0510, TOP + 0.0016, BLUED, 0)
for v in rib.data.vertices:
    if v.co.x > 0.3:
        v.co.y *= 0.78
cut(rib, prism("c_groove", [(0.080, TOP + 0.0009), (0.620, TOP + 0.0009), (0.620, 0.08), (0.080, 0.08)], 0.0030, None, bevel_w=0))
bevel(rib, 0.0003)
on(rib)
on(box("LowerRib", 0.180, MUZZLE - 0.0010, -0.0040, 0.0040, 0.0375, 0.0420, BLUED, 0.0003))
bead = lathe("Bead", [(0.0, 0.0016), (0.0012, 0.0011), (0.0020, 0.0013), (0.0030, 0.0018), (0.0040, 0.0017), (0.0049, 0.0010), (0.0052, 0.0)],
             BRASS, axis="Z", x=0.5935, sides=16, sharp=50)
bead.data.transform(Matrix.Translation((0, 0, TOP + 0.0007)))
on(bead)
lump = prism("Lump", fillet([(0.1065, 0.0335), (0.1065, 0.0290), (0.114, 0.0250), (0.114, 0.0100), (0.140, 0.0085), (0.160, 0.0120), (0.160, 0.0335)], [0, 0.002, 0.003, 0.003, 0.004, 0.006, 0], n=4),
             0.0125, CASE, bevel_w=0)
cut(lump, box("c_bite", 0.10, 0.122, -0.02, 0.02, 0.0165, 0.0225, None, 0))      # the notch the bolt locks into
bevel(lump, 0.0005)
on(lump)
ext = prism("Extractor", [(BREECH - 0.0003, 0.0285), (BREECH + 0.0036, 0.0285), (BREECH + 0.0036, 0.0500), (BREECH - 0.0003, 0.0500)], 0.0210, STEEL, bevel_w=0)
for sy in (-1, 1):
    cut(ext, tube("c_ext", BREECH - 0.01, BREECH + 0.01, TOP - RB, 0.0120, None, y=sy * RB, sides=28))   # waisted between the two chambers
on(ext)

# forend: wood up the sides of the barrels, a steel iron at the back that rolls on the knuckle
forend = loft("Forend", 0.1930, 0.3960,
              [(0.190, 0.0440), (0.370, 0.0450), (0.385, 0.0440), (0.396, 0.0420)],
              [(0.190, 0.0020), (0.250, 0.0030), (0.340, 0.0085), (0.372, 0.0115), (0.388, 0.0160), (0.396, 0.0240)],
              [(0.190, 0.0490), (0.260, 0.0505), (0.340, 0.0475), (0.372, 0.0440), (0.388, 0.0390), (0.396, 0.0320)],
              WALNUT, steps=13, sides=20, power=2.5, soften=1)
on(forend)
iron = loft("ForendIron", 0.1770, 0.1935, [(0.17, 0.0400)], [(0.17, 0.0016)], [(0.17, 0.0494)], CASE, steps=3, sides=24, power=2.6, subsurf=0, soften=0)
cut(iron, tube("c_knuckle", -0.0215, 0.0215, HINGE[2], 0.0118, None, y=HINGE[0], sides=32, axis="Y"))
cut(iron, box("c_bar", 0.16, 0.1832, -0.0215, 0.0215, HINGE[2], 0.0300, None, 0))
bevel(iron, 0.0007)
on(iron)
on(loft("ForendPlate", 0.268, 0.302, [(0.26, 0.0100)], [(0.268, 0.0034), (0.302, 0.0050)], [(0.268, 0.004), (0.277, 0.0135), (0.293, 0.0135), (0.302, 0.004)],
        CASE, steps=8, sides=16, power=2.6, subsurf=0, soften=0))
on(zscrew("ForendScrew", 0.285, 0.0040, up=-1, slope=0.0, turn=50, mat=STEEL))
motion(barrels, "barrels", [{"t": 0}, {"t": 0.10}, {"t": 0.25, "rot": [0, 38, 0]}, {"t": 0.70, "rot": [0, 38, 0]}, {"t": 0.85}, {"t": 1}])

# ---------------------------------------------------------------- guard and two triggers
BOW = [(0.0990 + 0.0, -0.0010)] + [(0.0655 + 0.0335 * math.cos(t), -0.0165 - 0.0250 * math.sin(t)) if math.cos(t) > 0 else
                                (0.0655 + 0.0330 * math.cos(t), -0.0165 - 0.0250 * math.sin(t)) for t in [math.radians(a) for a in range(10, 166, 13)]]
guard = sweep("Guard", [(0.1075, 0.0014), (0.1020, -0.0002)] + BOW + [(0.0270, -0.0162), (0.0150, -0.0182), (0.0000, -0.0226), (-0.0300, -0.0336), (-0.0560, -0.0450)],
              0.0030, 0.0125, BLUED)
for v in guard.data.vertices:    # the tang narrows along the wrist
    if v.co.x < 0.0:
        v.co.y *= 1 - 0.45 * min(1.0, -v.co.x / 0.056)
zscrew("GuardScrew", -0.040, -0.0389, r=0.0030, up=-1, slope=0.40, turn=10)
plate("TriggerPlate", [(0.028, -0.0135), (0.036, -0.0125), (0.104, -0.0015), (0.104, 0.0040), (0.028, -0.0070)], 0.0150, CASE, bevel_w=0.0005)
for nm, x, y in (("Front", 0.0790, -0.0026), ("Rear", 0.0530, 0.0026)):
    z = _interp(stock_bot, x)
    limb("Trigger" + nm, [(x + 0.001, y, z + 0.004, 0.0026, 0.0040), (x + 0.0010, y, z - 0.006, 0.0027, 0.0030), (x - 0.0005, y, z - 0.014, 0.0030, 0.0021),
                          (x - 0.0045, y, z - 0.021, 0.0030, 0.0017), (x - 0.0090, y, z - 0.0252, 0.0026, 0.0014)], BRIGHT, sides=8, per=3, power=2.4)

finish(opt["out"], {"asset": "coach_gun", "pack": "period_arms",
                    "moving_parts": {"barrels": list(HINGE), "hammer_r": [HP[0], -0.024, HP[1]], "hammer_l": [HP[0], 0.024, HP[1]], "lever": list(LP)},
                    "interface_cm": {"muzzle": [MUZZLE * 100, 0, (TOP - RM) * 100], "rear_sight_top": [9.4, 0, (TOP + 0.0009) * 100],
                                     "front_sight_top": [59.35, 0, (TOP + 0.0059) * 100], "left_hand": [28.5, 0, 0.5]}})
