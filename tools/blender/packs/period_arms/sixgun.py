# Period Arms pack, asset 4: a single-action revolver of the 1870s (our own model of the type; no maker's
# name or marks on it). Run by forge.ps1. Muzzle down +X, up +Z, shooter's right -Y.
# Brief with sizes and sources: sixgun.brief.md. Outlines are read off refs/01 in pixels; P() turns a pixel
# into metres (scale from the barrel length), so a number here can be checked against the photograph.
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
BRASS = material("M_Brass", (0.50, 0.33, 0.13), 1.0, 0.40, grain="metal")
LEAD = material("M_SatinSteel", (0.15, 0.15, 0.155), 1.0, 0.55, grain="metal")
WALNUT = material("M_WalnutOiled", (0.074, 0.028, 0.0125), 0.0, 0.50, grain="wood")
BLACK = material("M_Bore", (0.004, 0.004, 0.004), 0.0, 0.9)
CASE["repaint"] = "case"
WALNUT["repaint"] = "figure"

S = 0.0001484
P = lambda px, py: ((px - 470) * S, (500 - py) * S)
X = lambda px: (px - 470) * S
BOREZ = (500 - 187) * S                      # 46.4 mm
RING = 0.0131                                # chamber circle
AXZ = BOREZ - RING                           # the cylinder's axis
CR, C0, C1 = 0.0209, X(684), X(936)          # cylinder radius, back face, front face
CX = (C0 + C1) / 2
LOAD = math.radians(72)                      # from the top towards the shooter's right: where a chamber is loaded
LY, LZ = -RING * math.sin(LOAD), AXZ + RING * math.cos(LOAD)


_fillet = fillet


def fillet(pts, r, closed=False, n=7):         # a corner of 0 means sharp
    r = [max(v, 0.00005) for v in r] if isinstance(r, (list, tuple)) else max(r, 0.00005)
    return _fillet(pts, r, closed=closed, n=n)


def solid(ob):
    bpy.context.view_layer.objects.active = ob
    for m in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


def ride(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    return child


def common(ob, other):                       # keep only what both share
    m = ob.modifiers.new("common", "BOOLEAN")
    m.operation, m.object, m.solver = "INTERSECT", other, "EXACT"
    solid(ob)
    bpy.data.objects.remove(other)
    return ob


def yscrew(name, px, py, side, half, r=0.0030, turn=20.0, proud=0.0004, mat=BLUED):
    x, z = P(px, py)
    face = side * half
    lo, hi = sorted((face - side * 0.002, face + side * proud))
    s = tube(name, lo, hi, z, r, mat, y=x, sides=18, axis="Y", bevel_w=0.0002)
    slot = box("c_slot", -0.006, 0.006, -0.0006, 0.0006, -0.0004, 0.0004, None, 0)
    slot.data.transform(Matrix.Rotation(math.radians(turn), 4, "Y"))
    slot.data.transform(Matrix.Translation((x, face + side * proud, z)))
    return cut(s, slot)


# ---------------------------------------------------------------- frame: one forging with the cylinder window in it
HALF = 0.0079
outline = fillet([P(612, 150), P(640, 113), P(985, 109), P(1052, 124), P(1052, 330), P(1018, 378), P(1004, 462), P(962, 482),
                  P(560, 592), P(503, 590), P(503, 360), P(560, 330)],
                 [0.002, 0.005, 0.008, 0.001, 0.003, 0.006, 0.004, 0.002, 0.003, 0.0005, 0.002, 0.001], closed=True, n=5)
frame = plate("Frame", outline, HALF * 2, CASE, holes=[[P(680, 149), P(940, 145), P(945, 433), P(680, 433)]], bevel_w=0.0009)
solid(frame)
for v in frame.data.vertices:                # the lower frame narrows a little towards the guard
    if v.co.z < P(0, 440)[1]:
        v.co.y *= 0.95
nose = lathe("FrameNose", [(X(942), 0.0), (X(942), 0.0106), (X(952), 0.0113), (X(1038), 0.0113), (X(1052), 0.0103), (X(1052), 0.0)], CASE, z=BOREZ, sides=40)
pinboss = lathe("PinBoss", [(X(942), 0.0), (X(942), 0.0092), (X(1030), 0.0086), (X(1046), 0.0070), (X(1046), 0.0)], CASE, z=AXZ - 0.001, sides=28)

# the recoil shield: as round and as wide as the cylinder, domed behind
SHIELD = [(X(538), 0.0), (X(538), 0.0070), (X(548), 0.0120), (X(570), 0.0163), (X(602), 0.0192), (X(640), 0.0208), (X(668), 0.0212), (X(679), 0.0210), (X(679), 0.0)]
shield = lathe("RecoilShield", SHIELD, CASE, z=AXZ, sides=56)
solid(shield)
cut(shield, box("c_hammer", X(500), X(650), -0.0046, 0.0046, AXZ + 0.002, AXZ + 0.04, None, 0))       # the hammer falls through here
solid(shield)
GATE = (X(560), X(700), -0.04, -0.0062, AXZ - 0.0090, AXZ + 0.0125)
cut(shield, box("c_gate", *GATE, None, 0))
solid(shield)
cut(frame, box("c_gate2", GATE[0], GATE[1], GATE[2], GATE[3], GATE[4], GATE[5], None, 0))
solid(frame)
trough = tube("c_trough", X(520), X(690), LZ, 0.0071, None, y=LY, sides=28)                             # the cartridge slides along this
cut(shield, trough)
solid(shield)
cut(frame, box("c_hammer2", X(480), X(668), -0.0046, 0.0046, AXZ + 0.002, P(0, 100)[1], None, 0))
tube("PinHole", X(676), X(679.6), BOREZ, 0.0016, BLACK, sides=12)
cut(frame, box("c_rear", X(540), X(650), -0.0015, 0.0015, P(0, 122)[1], P(0, 90)[1], None, 0))           # rear sight: a groove along the top strap
cut(frame, box("c_rear2", X(640), X(1000), -0.0013, 0.0013, P(0, 116)[1], P(0, 90)[1], None, 0))

# ---------------------------------------------------------------- loading gate: the missing piece of that dome, on a pin
gate = lathe("Gate", [(x, r + (0.0004 if r else 0)) for x, r in SHIELD], CASE, z=AXZ, sides=56)
solid(gate)
gate = common(gate, box("k_gate", GATE[0] + 0.0002, X(678.5), -0.04, GATE[3] - 0.0002, GATE[4] + 0.0002, GATE[5] - 0.0002, None, 0))
cut(gate, box("c_hollow", X(590), X(700), -0.0162, 0.0, AXZ - 0.0062, AXZ + 0.0098, None, 0))
bevel(gate, 0.0005)
HG = (X(620), -0.0128, AXZ - 0.0090)
pivot(gate, *HG)
ride(limb("GateThumb", [(X(615), -0.0196, AXZ + 0.0040, 0.0012, 0.0026), (X(605), -0.0216, AXZ + 0.0052, 0.0014, 0.0030), (X(594), -0.0222, AXZ + 0.0062, 0.0012, 0.0024)],
          CASE, sides=10, per=3), gate)
motion(gate, "gate", [{"t": 0}, {"t": 0.12, "rot": [-80, 0, 0]}, {"t": 0.85, "rot": [-80, 0, 0]}, {"t": 0.95}, {"t": 1}])

# ---------------------------------------------------------------- barrel, front sight
MUZZLE = X(1748)
BR = 0.0091
barrel = lathe("Barrel", [(X(1040), 0.0), (X(1040), BR + 0.0003), (X(1300), BR + 0.0001), (MUZZLE - 0.0012, BR - 0.0002), (MUZZLE - 0.0003, BR - 0.0009), (MUZZLE, BR - 0.0020),
                          (MUZZLE - 0.0006, 0.0060), (MUZZLE - 0.0016, 0.0057), (MUZZLE - 0.05, 0.0057), (MUZZLE - 0.05, 0.0)], BLUED, z=BOREZ, sides=44)
tube("BoreDark", MUZZLE - 0.0497, MUZZLE - 0.0492, BOREZ, 0.0056, BLACK, sides=24)
tube("BarrelBack", X(937), X(944), BOREZ, 0.0080, BLUED, sides=28)
blade = prism("FrontSight", fillet([P(1606, 132), P(1615, 96), P(1640, 74), P(1672, 80), P(1700, 108), P(1708, 132)], [0, 0.003, 0.004, 0.004, 0.003, 0], n=4), 0.0022, BLUED, bevel_w=0.0003)

# ---------------------------------------------------------------- ejector: a tube low on the right, the rod inside it
housing = tube("RodHousing", X(1058), X(1690), LZ, 0.0046, BLUED, y=LY, sides=28, bevel_w=0.0006)
solid(housing)
slot = box("c_slot", X(1120), X(1660), LY - 0.0016, LY + 0.0016, LZ - 0.02, LZ, None, 0)
cut(housing, slot)
web = limb("RodWeb", [(X(1075), LY * 0.62, (LZ + BOREZ) / 2 + 0.0008, 0.0030, 0.0036), (X(1380), LY * 0.62, (LZ + BOREZ) / 2 + 0.0008, 0.0026, 0.0034), (X(1675), LY * 0.62, (LZ + BOREZ) / 2 + 0.0008, 0.0024, 0.0032)],
           BLUED, sides=12, per=3)
s = tube("HousingScrew", LY - 0.0050, LY - 0.0030, LZ, 0.0022, STEEL, y=X(1640), sides=14, axis="Y", bevel_w=0.0002)
rod = tube("Rod", X(1062), X(1650), LZ, 0.0019, STEEL, y=LY, sides=14, bevel_w=0.0003)
pivot(rod, X(1062), LY, LZ)
ride(limb("RodNeck", [(X(1625), LY, LZ - 0.0005, 0.0012, 0.0016), (X(1625), LY - 0.0008, LZ - 0.0062, 0.0012, 0.0016)], STEEL, sides=10, per=3), rod)
ride(limb("RodButton", [(X(1625), LY + 0.0030, LZ - 0.0076, 0.0022, 0.0016), (X(1625), LY - 0.0010, LZ - 0.0086, 0.0024, 0.0019), (X(1625), LY - 0.0052, LZ - 0.0074, 0.0022, 0.0016)],
          STEEL, sides=12, per=4), rod)
motion(rod, "rod", [{"t": 0}, {"t": 0.2}, {"t": 0.3, "move": [-0.060, 0, 0]}, {"t": 0.4}, {"t": 1}])

# base pin: the axle, its grooved head showing in front of the frame
pin = lathe("BasePin", [(X(934), 0.0), (X(934), 0.0029), (X(1072), 0.0029), (X(1074), 0.0022), (X(1080), 0.0022), (X(1082), 0.0035), (X(1096), 0.0035), (X(1098), 0.0029), (X(1101), 0.0029),
                        (X(1103), 0.0035), (X(1112), 0.0035), (X(1114), 0.0029), (X(1117), 0.0029), (X(1119), 0.0034), (X(1128), 0.0026), (X(1132), 0.0)], STEEL, z=AXZ, sides=20)
yscrew("PinLatchR", 1000, 322, -1, HALF, r=0.0027, turn=10)
yscrew("PinLatchL", 1000, 322, 1, HALF, r=0.0027, turn=70)

# ---------------------------------------------------------------- cylinder: six bored chambers, six flutes, six notches
cyl = lathe("Cylinder", [(C0, 0.0), (C0, CR - 0.0012), (C0 + 0.0008, CR - 0.0002), (C0 + 0.0016, CR), (C1 - 0.0022, CR), (C1 - 0.0008, CR - 0.0007), (C1, CR - 0.0019), (C1, 0.0)], BLUED, z=AXZ, sides=72)
solid(cyl)
at = lambda deg, r: (r * -math.sin(math.radians(deg)), AXZ + r * math.cos(math.radians(deg)))
for i in range(6):
    y, z = at(60 * i, RING)
    cut(cyl, tube("c_ch", C0 - 0.002, C1 + 0.002, z, 0.0061, None, y=y, sides=28)); solid(cyl)
    y, z = at(60 * i + 30, CR + 0.0032)
    f0 = C0 + 0.0115
    fl = lathe("c_fl", [(f0, 0.0), (f0 + 0.0008, 0.0024), (f0 + 0.0026, 0.0044), (f0 + 0.0056, 0.0056), (f0 + 0.0086, 0.0060), (C1 + 0.004, 0.0060), (C1 + 0.004, 0.0)], None, y=y, z=z, sides=24)
    cut(cyl, fl); solid(cyl)
    n = box("c_notch", C0 + 0.0062, C0 + 0.0112, -0.0017, 0.0017, CR - 0.0012, CR + 0.002, None, 0)
    n.data.transform(Matrix.Rotation(math.radians(60 * i + 8), 4, "X"))
    n.data.transform(Matrix.Translation((0, 0, AXZ)))
    cut(cyl, n); solid(cyl)
bevel(cyl, 0.00025, segments=1, angle=40)
pivot(cyl, CX, 0, AXZ)
ride(lathe("Bushing", [(C1 - 0.001, 0.0), (C1 - 0.001, 0.0046), (C1 + 0.0005, 0.0046), (C1 + 0.0005, 0.0)], STEEL, z=AXZ, sides=24), cyl)
ride(lathe("Ratchet", [(C0 - 0.0007, 0.0), (C0 - 0.0007, 0.0052), (C0 + 0.001, 0.0056), (C0 + 0.001, 0.0)], STEEL, z=AXZ, sides=6), cyl)
motion(cyl, "cylinder", [{"t": 0}, {"t": 0.5, "rot": [180, 0, 0]}, {"t": 1, "rot": [360, 0, 0]}])

# ---------------------------------------------------------------- hammer (drawn as in the photograph, then let down 20 degrees)
hp = P(541, 436)
ham = plate("Hammer", fillet([P(528, 452), P(505, 415), P(496, 360), P(468, 318), P(448, 272), P(432, 246), P(440, 205), P(462, 165), P(482, 128), P(499, 112), P(514, 116), P(525, 150),
                              P(528, 195), P(524, 250), P(530, 305), P(548, 350), P(562, 415), P(552, 450)],
                             [0.002, 0.003, 0.006, 0.006, 0.004, 0.002, 0.003, 0.006, 0.002, 0.001, 0.001, 0.003, 0.003, 0.004, 0.004, 0.004, 0.003, 0.002], closed=True, n=4), 0.0082, CASE, bevel_w=0.0007)
solid(ham)
spur = limb("HamSpur", [(*P(470, 212), 0.0)[0:1] + (0.0,) + (P(470, 212)[1], 0.0040, 0.0060), (P(430, 235)[0], 0.0, P(430, 235)[1], 0.0038, 0.0042), (P(385, 232)[0], 0.0, P(385, 232)[1], 0.0042, 0.0030),
                        (P(345, 213)[0], 0.0, P(345, 213)[1], 0.0052, 0.0020), (P(312, 200)[0], 0.0, P(312, 200)[1], 0.0050, 0.0014)], CASE, sides=14, per=4, power=2.6)
solid(spur)
ridges = []
for i in range(6):
    px = 318 + i * 13
    zt = _interp([(318, 193), (345, 199), (395, 213)], px)
    ridges.append(box("HamRidge%d" % i, X(px), X(px) + 0.0009, -0.0040, 0.0040, P(0, zt)[1] - 0.0016, P(0, zt)[1] + 0.0004, CASE, 0))
fp = lathe("FiringPin", [(X(522), 0.0), (X(522), 0.0024), (X(545), 0.0020), (X(556), 0.0011), (X(568), 0.0008), (X(569), 0.0)], STEEL, z=P(0, 184)[1], sides=12)
solid(fp)
R = Matrix.Translation((hp[0], 0, hp[1])) @ Matrix.Rotation(math.radians(20), 4, "Y") @ Matrix.Translation((-hp[0], 0, -hp[1]))
for o in [ham, spur, fp] + ridges:
    o.data.transform(R)
pivot(ham, hp[0], 0, hp[1])
for o in [spur, fp] + ridges:
    ride(o, ham)
motion(ham, "hammer", [{"t": 0}, {"t": 0.5, "rot": [0, -42, 0]}, {"t": 0.9, "rot": [0, -42, 0]}, {"t": 1}])
yscrew("HammerScrewR", 541, 436, -1, HALF, r=0.0031, turn=35)
yscrew("HammerScrewL", 541, 436, 1, HALF, r=0.0031, turn=80)
for n, (px, py) in enumerate(((641, 488), (686, 465))):
    yscrew("FrameScrewR%d" % n, px, py, -1, HALF * 0.95, r=0.0021, turn=50 * n + 15)
    yscrew("FrameScrewL%d" % n, px, py, 1, HALF * 0.95, r=0.0021, turn=40 * n + 60)

# ---------------------------------------------------------------- trigger and guard
tp = P(652, 530)
trg = limb("Trigger", [(P(652, 528)[0], 0, P(652, 528)[1], 0.0024, 0.0020), (P(656, 575)[0], 0, P(656, 575)[1], 0.0026, 0.0019), (P(672, 622)[0], 0, P(672, 622)[1], 0.0027, 0.0016),
                       (P(704, 664)[0], 0, P(704, 664)[1], 0.0024, 0.0012)], STEEL, sides=12, per=5, power=2.6)
pivot(trg, tp[0], 0, tp[1])
motion(trg, "trigger", [{"t": 0}, {"t": 0.86}, {"t": 0.93, "rot": [0, 14, 0]}, {"t": 1}])
guard = sweep("Guard", fillet([P(940, 490), P(845, 516), P(818, 560), P(822, 625), P(785, 688), P(690, 702), P(618, 672), P(588, 600), P(545, 594)],
                              [0, 0.004, 0.006, 0.012, 0.014, 0.014, 0.010, 0.006, 0], n=7), 0.0030, 0.0086, BLUED)
plate("GuardPlate", [P(560, 586), P(590, 583), P(950, 484), P(950, 492), P(600, 598), P(562, 600)], 0.0118, BLUED, bevel_w=0.0005)

# ---------------------------------------------------------------- grip: one piece of walnut between a steel backstrap and front strap


def st(back, front, half):
    b, f = Vector(P(*back)), Vector(P(*front))
    c = (b + f) / 2
    return (c.x, 0.0, c.y, half, (b - f).length / 2)


grip = limb("Grip", [st((505, 428), (505, 588), 0.0110), st((425, 428), (462, 598), 0.0118), st((330, 456), (425, 632), 0.0130), st((253, 512), (398, 682), 0.0140), st((196, 598), (382, 745), 0.0146),
                     st((146, 700), (377, 812), 0.0150), st((106, 795), (380, 868), 0.0156), st((72, 888), (389, 916), 0.0166), st((54, 930), (393, 934), 0.0170), st((51, 947), (395, 947), 0.0170)],
            WALNUT, sides=28, per=5, power=2.35, round_ends=False)
solid(grip)
butt = P(0, 949)[1]                          # cut square across the butt, the strap closes it
for v in grip.data.vertices:
    v.co.z = max(v.co.z, butt)
    if v.co.z < P(0, 925)[1]:                # fill the heel out to the backstrap
        k = (P(0, 925)[1] - v.co.z) / (P(0, 925)[1] - butt)
        mid = X(222)
        want = X(51) if v.co.x < mid else X(395)
        reach = abs(v.co.x - mid) / 0.0255
        v.co.x += (want - v.co.x) * k * min(1.0, reach) ** 3
turn = Matrix.Rotation(math.radians(62), 4, "Y")     # the grain runs down the grip, not across it
grip.data.transform(turn.inverted())
grip.matrix_world = turn
sweep("Backstrap", fillet([P(506, 418), P(425, 424), P(328, 452), P(249, 508), P(191, 595), P(141, 697), P(101, 792), P(64, 888), P(47, 940), P(60, 950), P(220, 951), P(385, 951)],
                          [0, 0.01, 0.02, 0.02, 0.03, 0.03, 0.03, 0.02, 0.003, 0.003, 0.02, 0], n=5), 0.0026, 0.0150, BLUED)
sweep("FrontStrap", fillet([P(560, 596), P(500, 594), P(463, 602), P(428, 636), P(401, 685), P(385, 747), P(380, 813), P(383, 868), P(392, 922), P(397, 946)],
                           [0, 0.006, 0.01, 0.01, 0.02, 0.02, 0.03, 0.03, 0.02, 0], n=5), 0.0026, 0.0115, BLUED)
prism("HammerSeat", fillet([P(506, 352), P(506, 440), P(462, 424), P(466, 392), P(484, 366)], [0, 0, 0.002, 0.004, 0.003], closed=True, n=4), 0.0150, BLUED, bevel_w=0.0006)

# ---------------------------------------------------------------- cartridges: the game puts one of these in each chamber
ty, tz = at(0, RING)
RIM = [(C0 - 0.0013, 0.0), (C0 - 0.0013, 0.0060), (C0 - 0.0010, 0.0064), (C0 - 0.0001, 0.0064), (C0, 0.0060)]
rnd = lathe("Round", RIM + [(C0 + 0.0005, 0.00595), (C0 + 0.0310, 0.00590), (C0 + 0.0316, 0.0056), (C0 + 0.0316, 0.0)], BRASS, z=tz, sides=24)
pivot(rnd, C0, 0, tz)
ride(lathe("Bullet", [(C0 + 0.0310, 0.0), (C0 + 0.0310, 0.0055), (C0 + 0.0335, 0.0054), (C0 + 0.0358, 0.0044), (C0 + 0.0371, 0.0028), (C0 + 0.0374, 0.0)], LEAD, z=tz, sides=20), rnd)
ride(lathe("PrimerA", [(C0 - 0.00145, 0.0), (C0 - 0.00145, 0.0021), (C0 - 0.0012, 0.0024)], LEAD, z=tz, sides=14), rnd)
motion(rnd, "round", [{"t": 0}, {"t": 1}])
EX, EY = 0.030, 0.060                        # the empty case lies beside the gun in this file
case = lathe("Case", [(x - C0 + EX, r) for x, r in RIM] + [(EX + 0.0005, 0.00595), (EX + 0.0312, 0.00590), (EX + 0.0312, 0.0053), (EX + 0.0030, 0.0053), (EX + 0.0030, 0.0)], BRASS, y=EY, z=0.0, sides=24)
pivot(case, EX, EY, 0.0)
ride(lathe("CaseSoot", [(EX + 0.0032, 0.0), (EX + 0.0032, 0.0052)], BLACK, y=EY, sides=20), case)
ride(lathe("PrimerB", [(EX - 0.00135, 0.0), (EX - 0.00135, 0.0010), (EX - 0.00145, 0.0012), (EX - 0.00145, 0.0021), (EX - 0.0012, 0.0024)], LEAD, y=EY, sides=14), case)
motion(case, "case", [{"t": 0}, {"t": 1}])

finish(opt["out"], {"asset": "sixgun", "pack": "period_arms",
                    "moving_parts": {"cylinder": [CX, 0, AXZ], "hammer": [hp[0], 0, hp[1]], "trigger": [tp[0], 0, tp[1]], "gate": list(HG), "rod": [X(1062), LY, LZ], "round": [C0, 0, tz]},
                    "load_at": [C0, LY, LZ], "load_degrees": 72, "ring": RING,
                    "interface_cm": {"muzzle": [MUZZLE * 100, 0, BOREZ * 100], "front_sight_top": [X(1650) * 100, 0, P(0, 74)[1] * 100], "rear_sight": [X(640) * 100, 0, P(0, 112)[1] * 100]}})
