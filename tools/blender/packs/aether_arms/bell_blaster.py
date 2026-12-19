"""Aether Arms Pack, Asset 3: The Resonance Bell-Blaster (1890s Tartarian acoustic carbine).

Signature Firebird Old-World weapon from docs/SETTING_BRIEF.md & STYLE_GUIDE.md:
  - Cast-bronze flared acoustic bell-mouth muzzle with 8 harmonic relief ribs & brass rim
  - Twin external brass clapper striker hammers (rigged & animated via motion()) that strike the bell collar
  - Three stepped brass harmonic tuning rings around a fluted bronze resonance barrel
  - Glass-sleeved warm amber resonance chamber & copper coil winding
  - Engraved brass & dark blued-steel breech receiver with left-side (+Y) analog manometer pressure gauge
  - Oiled walnut carbine stock & curved pistol grip with brass buttplate and trigger guard
  - Fold-up brass peep rear sight & tall brass front sight post

Conventions: muzzle down +X, up +Z, shooter's right -Y. Origin at middle of pistol grip behind trigger.
Run by tools/blender/forge.ps1:
  .\tools\blender\forge.ps1 -Pack aether_arms -Asset bell_blaster -FirstPerson -Export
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

BRONZE = material("M_CastBronze", (0.39, 0.22, 0.095), 1.0, 0.36, grain="metal")
BRASS = material("M_PolishedBrass", (0.64, 0.44, 0.16), 1.0, 0.28, grain="metal")
COPPER = material("M_CoilCopper", (0.72, 0.28, 0.13), 1.0, 0.26, grain="metal")
STEEL = material("M_BluedSteel", (0.055, 0.060, 0.072), 1.0, 0.36, grain="metal")
WALNUT = material("M_WalnutOiled", (0.078, 0.030, 0.013), 0.0, 0.48, grain="wood")
ENAMEL = material("M_DialFace", (0.76, 0.71, 0.58), 0.0, 0.42)
NEEDLE = material("M_Needle", (0.32, 0.015, 0.010), 0.0, 0.40)
BLACK = material("M_Bore", (0.005, 0.005, 0.005), 0.0, 0.90)
GLASS = material("M_ChamberGlass", (0.86, 0.78, 0.60), 0.0, 0.06)
GLASS.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.18
GLASS.surface_render_method = "BLENDED"
GLASS["surface"] = "flat"
# Warm amber/gold resonance filament inside glass chamber (respects golden-day.jpg warm lantern palette)
GLOW = material("M_BellResonance", (1.0, 0.64, 0.18), 0.0, 0.35)
gb = GLOW.node_tree.nodes["Principled BSDF"]
gb.inputs["Emission Color"].default_value = (1.0, 0.58, 0.12, 1.0)
gb.inputs["Emission Strength"].default_value = 5.5

BRONZE["repaint"] = "bronze"
BRASS["repaint"] = "patina"
WALNUT["repaint"] = "figure"

BZ = 0.078       # barrel centerline Z
ROUND = lambda a: Matrix.Translation((0, 0, BZ)) @ Matrix.Rotation(a, 4, "X")


def put(ob, m):
    ob.data.transform(m)
    return ob


def ride(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    return child


# ---------------------------------------------------------------- 1. Oiled Walnut Carbine Stock & Pistol Grip
# Rear buttstock (-0.340 .. -0.020)
stock = loft(
    "WalnutStock", -0.340, -0.018,
    top=[(-0.340, 0.034), (-0.210, 0.044), (-0.110, 0.052), (-0.055, 0.062), (-0.018, 0.064)],
    bottom=[(-0.340, -0.088), (-0.230, -0.058), (-0.130, -0.036), (-0.070, -0.034), (-0.018, 0.018)],
    width=[(-0.340, 0.038), (-0.220, 0.036), (-0.110, 0.030), (-0.055, 0.032), (-0.018, 0.036)],
    mat=WALNUT, steps=24, sides=24, power=2.2, subsurf=1, soften=3
)

# Curved pistol grip (centered at origin X=0, Z=-0.04)
grip = limb(
    "PistolGrip",
    [
        (-0.025, 0.0, 0.036, 0.016, 0.019),
        (-0.010, 0.0, 0.008, 0.0165, 0.019),
        (-0.002, 0.0, -0.034, 0.0175, 0.020),
        (-0.014, 0.0, -0.078, 0.019, 0.022),
    ],
    WALNUT, sides=16, per=4, power=2.3, round_ends=True
)

# Brass buttplate & grip pommel cap
buttplate = plate(
    "BrassButtplate",
    fillet([(-0.352, 0.038), (-0.336, 0.038), (-0.336, -0.092), (-0.352, -0.092)], 0.004, closed=True, n=4),
    0.040, BRASS, bevel_w=0.0014
)
grip_cap = lathe("GripPommel", [
    (-0.092, 0.006), (-0.086, 0.018), (-0.076, 0.020)
], BRASS, x=-0.015, y=0.0, sides=20, axis="Z", sharp=45)

# Walnut forend cradle under the chamber (0.145 .. 0.315)
forend = loft(
    "WalnutForend", 0.145, 0.315,
    top=[(0.145, 0.054), (0.230, 0.054), (0.315, 0.056)],
    bottom=[(0.145, 0.022), (0.230, 0.018), (0.315, 0.026)],
    width=[(0.145, 0.042), (0.230, 0.046), (0.315, 0.040)],
    mat=WALNUT, steps=16, sides=20, power=2.4, subsurf=1, soften=2
)
# Brass forend endcap & barrel band
box("ForendCap", 0.308, 0.324, -0.022, 0.022, 0.024, 0.064, BRASS, bevel_w=0.0018)

# ---------------------------------------------------------------- 2. Breech Receiver, Trigger Guard & Trigger
receiver = plate(
    "SteelReceiver",
    fillet([
        (-0.036, 0.098), (0.148, 0.098), (0.156, 0.086),
        (0.156, 0.032), (0.130, 0.024), (-0.018, 0.024),
        (-0.036, 0.042)
    ], 0.005, closed=True, n=4),
    0.038, STEEL, bevel_w=0.0018
)
# Engraved brass side bolsters on receiver
for s, tag in ((-1, "R"), (1, "L")):
    y0, y1 = sorted((s * 0.018, s * 0.0225))
    box(f"ReceiverBrassPlate_{tag}", -0.018, 0.136, y0, y1, 0.036, 0.088, BRASS, bevel_w=0.0015)

# Swept brass trigger guard
guard = sweep(
    "TriggerGuard",
    fillet([
        (-0.008, 0.024), (-0.004, -0.012), (0.024, -0.022),
        (0.068, -0.020), (0.084, 0.004), (0.088, 0.026)
    ], 0.009, closed=False, n=5),
    thickness=0.0045, width=0.013, mat=BRASS
)

# Curved brass trigger (rigged mover!)
trigger = limb(
    "Trigger",
    [
        (0.044, 0.0, 0.026, 0.0032, 0.0042),
        (0.042, 0.0, 0.010, 0.0030, 0.0036),
        (0.034, 0.0, -0.004, 0.0026, 0.0030),
        (0.040, 0.0, -0.012, 0.0022, 0.0025),
    ],
    BRASS, sides=10, per=3
)
pivot(trigger, 0.044, 0.0, 0.024)
motion(trigger, "trigger", [{"t": 0}, {"t": 0.2, "rot": [0, 22, 0]}, {"t": 0.55, "rot": [0, 0, 0]}, {"t": 1}])

# ---------------------------------------------------------------- 3. Glass Resonance Chamber & Copper Coils (0.148 .. 0.312)
# Front and rear brass chamber bulkheads
lathe("ChamberRearCap", [
    (0.148, 0.026), (0.156, 0.030), (0.168, 0.030), (0.172, 0.026)
], BRASS, z=BZ, sides=32, sharp=48)
lathe("ChamberFrontCap", [
    (0.296, 0.026), (0.300, 0.030), (0.314, 0.030), (0.320, 0.025)
], BRASS, z=BZ, sides=32, sharp=48)

# Outer translucent glass cylinder & inner glowing golden harmonic core
lathe("ChamberGlass", [(0.168, 0.0245), (0.298, 0.0245)], GLASS, z=BZ, sides=32, sharp=60)
lathe("ResonanceCore", [
    (0.172, 0.0085), (0.200, 0.0135), (0.235, 0.0145), (0.270, 0.0135), (0.294, 0.0085)
], GLOW, z=BZ, sides=24, sharp=60)

# 6 wound copper induction coils wrapping around the glass chamber
for i in range(6):
    cx = 0.180 + i * 0.021
    lathe(f"CopperCoil_{i:02d}", [
        (cx - 0.0045, 0.0248), (cx - 0.0028, 0.0282),
        (cx + 0.0028, 0.0282), (cx + 0.0045, 0.0248)
    ], COPPER, z=BZ, sides=32, sharp=50)

# 3 brass structural tension rods outside the glass chamber (120 deg apart)
for i in range(3):
    a = math.radians(30 + i * 120)
    ry = math.cos(a) * 0.0295
    rz = BZ + math.sin(a) * 0.0295
    tube(f"ChamberRod_{i}", 0.154, 0.312, rz, 0.0032, BRASS, y=ry, sides=12)

# ---------------------------------------------------------------- 4. Fluted Bronze Barrel & Harmonic Tuning Rings (0.318 .. 0.455)
lathe("ResonanceBarrel", [
    (0.318, 0.0235), (0.380, 0.0225), (0.452, 0.0245)
], BRONZE, z=BZ, sides=48, flutes=12, flute_depth=0.07, sharp=55)

# Three stepped brass tuning rings (the middle one recoils cleanly when firing!)
for idx, (rx, rr) in enumerate(((0.345, 0.031), (0.392, 0.035), (0.436, 0.038))):
    ring = lathe(f"TuningRing_{idx}", [
        (rx - 0.007, 0.022), (rx - 0.005, rr), (rx + 0.005, rr), (rx + 0.007, 0.022)
    ], BRASS, z=BZ, sides=36, sharp=48)
    if idx == 1:
        pivot(ring, rx, 0.0, BZ)
        motion(ring, "tuning_ring", [
            {"t": 0},
            {"t": 0.25, "move": [-0.016, 0, 0]},
            {"t": 0.65, "move": [0.005, 0, 0]},
            {"t": 1}
        ])

# ---------------------------------------------------------------- 5. Signature Cast-Bronze Acoustic Bell-Mouth Muzzle (0.450 .. 0.585)
bell_profile = [
    (0.450, 0.0245),
    (0.470, 0.0265),
    (0.492, 0.0320),
    (0.515, 0.0415),
    (0.538, 0.0550),
    (0.558, 0.0710),
    (0.574, 0.0850),
    (0.582, 0.0890),   # thick flared bell sound-bow
    (0.586, 0.0865),
    (0.583, 0.0805),   # inner bell lip
    (0.566, 0.0670),
    (0.542, 0.0505),
    (0.516, 0.0365),
    (0.488, 0.0255),
    (0.464, 0.0185),
    (0.458, 0.0),      # inner acoustic throat
]
lathe("AcousticBell", bell_profile, BRONZE, z=BZ, sides=48, sharp=48)

# Burnished brass acoustic rim ring around bell mouth + inner warm golden emitter ring
lathe("BellMouthRim", [
    (0.576, 0.0865), (0.582, 0.0915), (0.588, 0.0885), (0.584, 0.0825)
], BRASS, z=BZ, sides=48, sharp=50)
lathe("BellInnerGlow", [
    (0.474, 0.019), (0.488, 0.024), (0.488, 0.017), (0.474, 0.014)
], GLOW, z=BZ, sides=32, sharp=60)

# 8 raised cast-brass acoustic ribs flaring along the bell exterior
for i in range(8):
    a = 2.0 * math.pi * (i + 0.5) / 8.0
    rib = limb(
        f"BellRib_{i:02d}",
        [
            (0.464, 0.0, 0.0265, 0.0024, 0.0022),
            (0.502, 0.0, 0.0365, 0.0032, 0.0024),
            (0.540, 0.0, 0.0575, 0.0040, 0.0026),
            (0.574, 0.0, 0.0855, 0.0046, 0.0028),
        ],
        BRASS, sides=6, per=2, round_ends=False
    )
    put(rib, ROUND(a))

# ---------------------------------------------------------------- 6. Twin Rigged Brass Bell-Striker Hammers (Left & Right)
for s, tag in ((1, "L"), (-1, "R")):
    arm = limb(
        f"StrikerArm_{tag}",
        [
            (0.436, s * 0.036, BZ, 0.0040, 0.0045),
            (0.482, s * 0.058, BZ, 0.0038, 0.0040),
            (0.532, s * 0.072, BZ, 0.0045, 0.0045),
        ],
        BRASS, sides=10, per=3
    )
    head = lathe(
        f"StrikerHead_{tag}",
        [(s * 0.052, 0.009), (s * 0.062, 0.0115), (s * 0.076, 0.0115), (s * 0.080, 0.008)],
        BRONZE, x=0.534, z=BZ, sides=16, axis="Y", sharp=48
    )
    pivot(arm, 0.436, s * 0.036, BZ)
    ride(head, arm)
    swing = 20.0 * s
    motion(arm, f"striker_{tag.lower()}", [
        {"t": 0},
        {"t": 0.18, "rot": [0, 0, swing]},        # cock outward
        {"t": 0.34, "rot": [0, 0, -6.0 * s]},     # strike the bell!
        {"t": 0.65, "rot": [0, 0, 5.0 * s]},      # rebound
        {"t": 1}
    ])

# ---------------------------------------------------------------- 7. Left-Side Analog Pressure Manometer Gauge (+Y for FP View)
gauge_x, gauge_z = 0.095, 0.092
lathe("GaugeBezel", [
    (0.019, 0.020), (0.022, 0.022), (0.032, 0.022), (0.034, 0.0195), (0.032, 0.0175), (0.022, 0.0175)
], BRASS, x=gauge_x, z=gauge_z, sides=28, axis="Y", sharp=48)
tube("GaugeFace", 0.021, 0.030, gauge_z, 0.0175, ENAMEL, y=gauge_x, sides=24, axis="Y")
tube("GaugeGlass", 0.0305, 0.0325, gauge_z, 0.0178, GLASS, y=gauge_x, sides=24, axis="Y")
needle = box("GaugeNeedle", gauge_x - 0.0012, gauge_x + 0.0012, 0.030, 0.0315, gauge_z - 0.002, gauge_z + 0.014, NEEDLE, bevel_w=0.0002)
pivot(needle, gauge_x, 0.0305, gauge_z)
motion(needle, "gauge_needle", [
    {"t": 0},
    {"t": 0.30, "rot": [0, -75, 0]},
    {"t": 0.85, "rot": [0, -15, 0]},
    {"t": 1}
])

# ---------------------------------------------------------------- 8. Brass Peep Rear Sight & Front Post Sight
# Rear sight ring above receiver (Z = 0.128)
box("RearSightBase", 0.008, 0.032, -0.012, 0.012, 0.096, 0.114, BRASS, bevel_w=0.0012)
lathe("RearPeepRing", [
    (0.017, 0.012), (0.023, 0.012), (0.023, 0.0082), (0.017, 0.0082)
], BRASS, z=0.127, sides=24, closed=True, sharp=55)

# Front sight bridge mounted cleanly above the bell throat
box("FrontSightBlade", 0.456, 0.474, -0.004, 0.004, 0.102, 0.130, BRASS, bevel_w=0.0008)
tube("FrontSightBead", 0.458, 0.472, 0.131, 0.0032, GLOW, sides=12)

finish(opt["out"], {"pack": "aether_arms", "weapon": "bell_blaster"})
