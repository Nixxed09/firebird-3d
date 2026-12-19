"""The clockwork hound: aged brass over blued iron, leather bellows at the waist and neck, a winding key in its back.

Built from nothing but this file (no pack, no Epic mesh). Joints and bone names are those of bad_guys/hound.py, so its clips,
the hit zones and the animation code all fit. Metres, Z up, faces -Y.
  blender -b --python clockhound.py -- <out dir> [look] [cpu] [bake] [clips]
"""
import math, sys, os
from pathlib import Path
import bpy, bmesh
from mathutils import Vector, Matrix
REPO = Path(os.environ.get('FB_REPO', 'D:/Phoenix/nix-code/games/firebird-ue'))
sys.path.insert(0, str(REPO / 'art/source/bad_guys'))
import hound as old
from kit import Body
A = sys.argv[sys.argv.index('--') + 1:]
OUT = Path(A[0]); OUT.mkdir(parents=True, exist_ok=True)
V = lambda *p: Vector(p)
J = old.J
SLOTS = ['Brass', 'Iron', 'Steel', 'Leather', 'Strap', 'Nose', 'Glass']


class Mesh:
    def __init__(s): s.v, s.w, s.f, s.m = [], [], [], []
    def add(s, pts, faces, mat, bone):
        """bone: a name, or a function of the point giving {bone: weight}"""
        b = len(s.v)
        for p in pts: s.v.append(Vector(p)); s.w.append({bone: 1.} if isinstance(bone, str) else bone(Vector(p)))
        for f in faces: s.f.append([b + i for i in f]); s.m.append(SLOTS.index(mat))
M = Mesh()


# ---------------------------------------------------------------- surfaces
class Loft:
    """A smooth skin through rings (centre, half width, half height[, squareness]). t runs 0..1 along it, a is degrees from the top."""
    def __init__(s, rings, side=(1, 0, 0)):
        s.r = [(Vector(r[0]), r[1], r[2], r[3] if len(r) > 3 else 2.) for r in rings]; s.side = Vector(side)
    def ring(s, t):
        n = len(s.r) - 1; x = max(0, min(n - 1e-6, t * n)); i = int(x); k = x - i
        q = [s.r[max(0, min(n, i + d))] for d in (-1, 0, 1, 2)]
        c = (2 * k**3 - 3 * k**2 + 1, k**3 - 2 * k**2 + k, -2 * k**3 + 3 * k**2, k**3 - k**2)
        def f(g):
            a, b, d, e = (g(z) for z in q); return b * c[0] + (d - a) * .5 * c[1] + d * c[2] + (e - b) * .5 * c[3]
        return f(lambda z: z[0]), f(lambda z: z[1]), f(lambda z: z[2]), f(lambda z: z[3])
    def at(s, t, a, off=0.):
        c, rx, rz, e = s.ring(t); d = (s.ring(min(1, t + .01))[0] - s.ring(max(0, t - .01))[0]).normalized()
        x = (s.side - d * s.side.dot(d)).normalized(); up = x.cross(d)
        if up.dot(Vector((0, 0, 1))) < 0 and abs(d.z) < .8: up = -up
        a = math.radians(a); sn, cs = math.sin(a), math.cos(a); p = 2 / e
        sx, sz = math.copysign(abs(sn) ** p, sn), math.copysign(abs(cs) ** p, cs)
        n = (x * (sx / max(rx, 1e-4)) + up * (sz / max(rz, 1e-4))).normalized()
        return c + x * rx * sx + up * rz * sz + n * off
    def t_of(s, y):
        return min((abs(s.ring(i / 400)[0].y - y), i / 400) for i in range(401))[1]


def skin(L, mat, bone, n=40, sides=36, t0=0., t1=1., fold=0., folds=0, off=0.):
    n, sides = max(2, round(n * .72)) if not folds else n, round(sides * .75); pts, f = [], []
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        o = off + (fold * (abs(math.sin(math.pi * folds * i / n)) ** .7 - .5) if folds else 0)
        pts += [L.at(t, 360 * j / sides, o) for j in range(sides)]
    for i in range(n):
        for j in range(sides): q = (j + 1) % sides; f.append((i * sides + j, i * sides + q, (i + 1) * sides + q, (i + 1) * sides + j))
    k = len(pts); pts += [L.ring(t0)[0], L.ring(t1)[0]]
    for j in range(sides): q = (j + 1) % sides; f += [(q, j, k), (n * sides + j, n * sides + q, k + 1)]
    M.add(pts, f, mat, bone)


def plate(L, t0, t1, a0, a1, mat, bone, off=.004, th=.007, nt=10, na=14, edge=.007, rivets=0, waist=0., rr=.0048, lip=False):
    """A curved panel that follows the skin below it, with a rounded rim. waist pulls its long sides in (+) or out (-)."""
    la = (L.at(t1, (a0 + a1) / 2) - L.at(t0, (a0 + a1) / 2)).length; tm = (t0 + t1) / 2
    lb = sum((L.at(tm, a0 + (a1 - a0) * (i + 1) / 8) - L.at(tm, a0 + (a1 - a0) * i / 8)).length for i in range(8))
    nt, na = max(3, round(nt * .7)), max(3, round(na * .75))
    def axis(n, ln):
        e = min(.3, edge / ln); mid = [e + (1 - 2 * e) * i / n for i in range(n + 1)]
        return [0, 0, e * .3, *mid, 1 - e * .3, 1, 1], [0, .45, .8, *[1] * (n + 1), .8, .45, 0]
    U, pu = axis(nt, la); W, pw = axis(na, lb); pts, f = [], []; mid = (a0 + a1) / 2
    for u, hu in zip(U, pu):
        for w, hw in zip(W, pw):
            g = 1 - waist * math.sin(math.pi * u); h = min(hu, hw)
            rim = 1.35 if lip and (min(u, 1 - u) * la < edge * 2.4 or min(w, 1 - w) * lb < edge * 2.4) else 1
            pts.append(L.at(t0 + (t1 - t0) * u, mid + (a1 - a0) * (w - .5) * g, off - .012 if h == 0 else off + th * h * rim))
    n = len(W)
    for i in range(len(U) - 1):
        for j in range(n - 1): f.append((i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j))
    M.add(pts, f, mat, bone)
    if rivets:
        e = edge * 2.1; loop = []; nu = max(2, round(la / rivets)); nw = max(2, round(lb / rivets))
        for i in range(nu + 1):
            for w in (e / lb, 1 - e / lb): loop.append((e / la + (1 - 2 * e / la) * i / nu, w))
        for j in range(1, nw):
            for u in (e / la, 1 - e / la): loop.append((u, e / lb + (1 - 2 * e / lb) * j / nw))
        for u, w in loop:
            g = 1 - waist * math.sin(math.pi * u); a = mid + (a1 - a0) * (w - .5) * g; t = t0 + (t1 - t0) * u
            p = L.at(t, a, off + th); rivet(p, p - L.at(t, a, off), bone, rr, mat)


def rivet(p, n, bone, r=.005, mat='Brass', sides=6):
    n = Vector(n).normalized(); x = n.orthogonal().normalized(); y = n.cross(x); pts, f = [], []
    for k, h in ((1., -.2), (.86, .42), (.45, .72)): pts += [p + (x * math.cos(j * math.tau / sides) + y * math.sin(j * math.tau / sides)) * r * k + n * r * h for j in range(sides)]
    pts.append(p + n * r * .82)
    for i in range(2):
        for j in range(sides): q = (j + 1) % sides; f.append((i * sides + j, i * sides + q, (i + 1) * sides + q, (i + 1) * sides + j))
    f += [(2 * sides + j, 2 * sides + (j + 1) % sides, 3 * sides) for j in range(sides)]
    M.add(pts, f, mat, bone)


def lathe(a, axis, prof, mat, bone, sides=28):
    """prof: (radius, distance along the axis) from one end to the other."""
    a, d = Vector(a), Vector(axis).normalized(); x = d.orthogonal().normalized(); y = d.cross(x); pts, f = [], []
    for r, h in prof: pts += [a + (x * math.cos(j * math.tau / sides) + y * math.sin(j * math.tau / sides)) * max(r, 1e-5) + d * h for j in range(sides)]
    for i in range(len(prof) - 1):
        for j in range(sides): q = (j + 1) % sides; f.append((i * sides + j, i * sides + q, (i + 1) * sides + q, (i + 1) * sides + j))
    M.add(pts, f, mat, bone)


def rod(a, b, r, mat, bone, r2=None, sides=16, bev=.003):
    a, b = Vector(a), Vector(b); L = (b - a).length; r2 = r if r2 is None else r2; bev = min(bev, r * .5, r2 * .5)
    lathe(a, b - a, [(0, 0), (r - bev, 0), (r, bev), (r2, L - bev), (r2 - bev, L), (0, L)], mat, bone, sides)


def gear(c, axis, r, teeth, th, mat, bone, hub=.35, spokes=5):
    """A real wheel: toothed rim, spokes with daylight between them, hub."""
    c, d = Vector(c), Vector(axis).normalized(); x = d.orthogonal().normalized(); y = d.cross(x); n = teeth * 4
    P = lambda a, q, h: c + (x * math.cos(a) + y * math.sin(a)) * q + d * h
    pts, f = [], []
    for i in range(n):
        a = i * math.tau / n; ro = r * (1. if i % 4 in (1, 2) else .86)
        pts += [P(a, ro, -th / 2), P(a, ro, th / 2), P(a, r * .68, th / 2), P(a, r * .68, -th / 2)]
    for i in range(n):
        for k in range(4): q = (k + 1) % 4; f.append((4 * i + q, 4 * ((i + 1) % n) + q, 4 * ((i + 1) % n) + k, 4 * i + k))
    M.add(pts, f, mat, bone)
    for i in range(spokes):
        a = i * math.tau / spokes + .2; s = (y * math.cos(a) - x * math.sin(a)) * r * .07
        q = [P(a, r * hub * .8, 0), P(a, r * .72, 0)]; pts = [p + s * u + d * h * th * .38 for p in q for u, h in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        M.add(pts, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, bone)
    lathe(c - d * th * .8, d, [(0, 0), (r * hub, 0), (r * hub, th * 1.5), (r * hub * .8, th * 1.7), (0, th * 1.7)], mat, bone, 20)


def ring(c, axis, R, r, mat, bone, sides=32, small=10, sq=(1, 1)):
    c, d = Vector(c), Vector(axis).normalized(); x = d.orthogonal().normalized(); y = d.cross(x); pts, f = [], []
    for i in range(sides):
        a = i * math.tau / sides; u = x * math.cos(a) * sq[0] + y * math.sin(a) * sq[1]
        for j in range(small): b = j * math.tau / small; pts.append(c + u * (R + r * math.cos(b)) + d * r * math.sin(b))
    for i in range(sides):
        for j in range(small): i2, j2 = (i + 1) % sides, (j + 1) % small; f.append((i * small + j, i2 * small + j, i2 * small + j2, i * small + j2))
    M.add(pts, f, mat, bone)


def buckle(L, t, a, bone, w=.030, off=.013):
    p = L.at(t, a, off); n = (p - L.at(t, a, 0)).normalized(); u = (L.at(t, a + 4, off) - L.at(t, a - 4, off)).normalized(); v = n.cross(u)
    c = [p + u * x + v * y for x, y in ((-w * .62, -w * .6), (w * .62, -w * .6), (w * .62, w * .6), (-w * .62, w * .6))]
    for i in range(4): rod(c[i], c[(i + 1) % 4], .0034, 'Brass', bone, sides=8, bev=.001)
    rod(p - u * w * .62, p + u * w * .66, .0026, 'Brass', bone, sides=8, bev=.001)


def blend(stops):
    """Weights by how far back a point is: [(y, bone), ...] from front to back."""
    def f(p):
        if p.y <= stops[0][0]: return {stops[0][1]: 1.}
        for (a, m), (b, n) in zip(stops, stops[1:]):
            if p.y <= b: k = (p.y - a) / (b - a); k = k * k * (3 - 2 * k); return {m: 1 - k, n: k} if m != n else {m: 1.}
        return {stops[-1][1]: 1.}
    return f


# ---------------------------------------------------------------- trunk: deep chest, tucked waist
T = Loft([(V(0, .625, .755), .035, .04), (V(0, .57, .748), .105, .105), (V(0, .46, .745), .142, .148), (V(0, .34, .770), .112, .112), (V(0, .22, .785), .112, .120),
          (V(0, .08, .770), .146, .176), (V(0, -.08, .752), .172, .212), (V(0, -.23, .758), .172, .210), (V(0, -.34, .800), .135, .158), (V(0, -.43, .842), .095, .108)])
Y = T.t_of
trunk = blend([(-.12, 'chest'), (.02, 'spine'), (.20, 'spine'), (.40, 'pelvis')])
skin(T, 'Iron', trunk, n=60, sides=40, t1=Y(-.40), off=-.006)
skin(T, 'Leather', trunk, n=66, sides=44, t0=Y(.415), t1=Y(.175), fold=.017, folds=8, off=.006)       # bellows
for y in (.42, .172): skin(T, 'Brass', 'pelvis' if y > .3 else 'spine', n=6, sides=44, t0=Y(y + .011), t1=Y(y - .011), off=.015)
# chest: a riveted back plate, one flank each side, a keel
plate(T, Y(-.015), Y(-.375), -44, 44, 'Brass', 'chest', rivets=.034, nt=16, na=16, off=.006, lip=True)
for s in (-1, 1):
    plate(T, Y(-.02), Y(-.36), *sorted((s * 48, s * 112)), 'Brass', 'chest', rivets=.040, nt=16, na=12, off=.002)
    plate(T, Y(-.03), Y(-.34), *sorted((s * 116, s * 158)), 'Iron', 'chest', rivets=.044, nt=14, na=8, off=.003)
plate(T, Y(-.03), Y(-.385), 161, 199, 'Brass', 'chest', nt=14, na=8, off=.007, lip=True, rivets=.05)
for i in range(4):                                                                                  # ribs, with the dark between them
    y = .138 - i * .043
    for s in (-1, 1):
        plate(T, Y(y + .0135), Y(y - .0135), *sorted((s * 9, s * 152)), 'Brass', 'spine', off=.006, th=.009, nt=3, na=26, edge=.008)
        rivet(T.at(Y(y), s * 14, .015), V(0, 0, 1), 'spine', .006, 'Iron')
plate(T, Y(.165), Y(-.02), -10, 10, 'Iron', 'spine', off=.010, th=.010, nt=14, na=5, edge=.006)
# rump
plate(T, Y(.585), Y(.425), -52, 52, 'Brass', 'pelvis', rivets=.034, nt=12, na=16, off=.006, lip=True)
for s in (-1, 1): plate(T, Y(.575), Y(.43), *sorted((s * 57, s * 150)), 'Iron', 'pelvis', rivets=.04, nt=10, na=12, off=.003)
# harness: girth strap, hip strap, breast strap
for y, b, w in ((-.085, 'chest', .019), (.500, 'pelvis', .015)):
    skin(T, 'Strap', b, n=6, sides=48, t0=Y(y + w), t1=Y(y - w), off=.018)
    for s in (-1, 1): buckle(T, Y(y), s * 74, b, w * 2.1, .021)
    for k in range(10): a = 36 * k + 18; rivet(T.at(Y(y), a, .019), T.at(Y(y), a, .05) - T.at(Y(y), a, 0), b, .0042)
# the winding key
K = T.at(Y(-.145), 0, .012)
lathe(K, (0, .12, 1), [(.052, 0), (.052, .006), (.046, .011), (.030, .013), (.026, .022), (.016, .025), (.0125, .028), (.0125, .085), (.019, .088), (.019, .098), (.012, .102), (.010, .128), (0, .130)], 'Steel', 'chest', 24)
gear(K + V(0, .002, .016), (0, .12, 1), .046, 18, .007, 'Brass', 'chest')
for s in (-1, 1): ring(K + V(s * .040, .016, .118), (0, 1, -.12), .030, .0095, 'Brass', 'chest', 28, 10, (1, 1.12))

# ---------------------------------------------------------------- neck
N = Loft([(V(0, -.345, .822), .118, .132), (V(0, -.42, .862), .092, .106), (V(0, -.50, .893), .076, .088), (V(0, -.585, .912), .070, .078)])
neck = blend([(-.60, 'head'), (-.54, 'neck'), (-.42, 'neck'), (-.34, 'chest')])
skin(N, 'Leather', neck, n=56, sides=36, fold=.013, folds=7)
for i, (a, b) in enumerate(((.13, .40), (.37, .64), (.61, .86))):
    plate(N, a, b, -62 + i * 5, 62 - i * 5, 'Brass', 'neck' if i else 'chest', off=.016 - i * .002, nt=6, na=14, rivets=.036, waist=-.05)
skin(N, 'Strap', 'neck', n=6, sides=40, t0=.50, t1=.64, off=.021)
for k in range(12): rivet(N.at(.57, 30 * k, .021), N.at(.57, 30 * k, .06) - N.at(.57, 30 * k, 0), 'neck', .0085)
ring(N.at(.57, 180, .030), (1, 0, 0), .014, .0030, 'Brass', 'neck', 18, 8)
lathe(N.at(.57, 180, .058) + V(-.002, 0, 0), (1, 0, 0), [(0, 0), (.019, 0), (.019, .004), (0, .004)], 'Brass', 'neck', 20)

# ---------------------------------------------------------------- head: a hound's, in sheet brass
H0 = V(*J['head']); H = lambda x, y, z: H0 + V(x, y, z)
S = Loft([(H(0, .050, .012), .048, .050), (H(0, .020, .018), .076, .080), (H(0, -.035, .024), .086, .084), (H(0, -.085, .018), .076, .072, 2.2), (H(0, -.130, .002), .054, .050, 2.5),
          (H(0, -.185, -.008), .044, .038, 2.6), (H(0, -.250, -.014), .039, .033, 2.6), (H(0, -.300, -.018), .034, .029, 2.5), (H(0, -.322, -.020), .022, .020)])
SY = lambda y: S.t_of(H0.y + y)
skin(S, 'Iron', 'head', n=54, sides=40, off=-.003)
plate(S, SY(.035), SY(-.098), -50, 50, 'Brass', 'head', nt=12, na=16, off=.002, th=.006, rivets=.030, rr=.0038, lip=True)
plate(S, SY(-.112), SY(-.300), -74, 74, 'Brass', 'head', nt=14, na=16, off=.001, th=.005, rivets=.030, rr=.0034)
for s in (-1, 1):
    plate(S, SY(.030), SY(-.120), *sorted((s * 84, s * 138)), 'Brass', 'head', nt=10, na=8, off=.001, th=.005, rivets=.032, rr=.0034)
    e = S.at(SY(-.100), s * 60, -.010); ax = V(s * .62, -.74, .22).normalized()                        # goggles
    lathe(e, ax, [(.031, -.012), (.033, .012), (.037, .014), (.037, .024), (.033, .029), (.0285, .029), (.0265, .022)], 'Brass', 'head', 32)
    lathe(e, ax, [(.028, .019), (.021, .0245), (.011, .0270), (0, .0280)], 'Glass', 'head', 28)
    x = ax.orthogonal().normalized(); y = ax.cross(x)
    for k in range(6): t = k * math.tau / 6 + .3; u = x * math.cos(t) + y * math.sin(t); rivet(e + ax * .019 + u * .037, u, 'head', .0035, 'Iron', 6)
    # ears: cut leather, wired upright, edged in brass
    b0, tip = H(s * .050, .012, .088), H(s * .082, .050, .232); rows, P2, F = 12, [], []
    for i in range(rows + 1):
        k = i / rows; w = .042 * (1 - k ** 1.7) + .002; c = b0.lerp(tip, k) + V(s * .010, -.008, 0) * math.sin(math.pi * k)
        for j in range(9): a = math.radians(-105 + 210 * j / 8); P2.append(c + V(math.sin(a) * w, math.cos(a) * w * .62, 0))
    for i in range(rows):
        for j in range(8): F.append((9 * i + j, 9 * i + j + 1, 9 * i + j + 10, 9 * i + j + 9))
    M.add(P2, F, 'Leather', 'head')
    for j in (0, 8):
        for i in range(rows - 1): rod(P2[9 * i + j], P2[9 * (i + 1) + j], .0036, 'Brass', 'head', sides=8, bev=.0005)
    ring(b0 + V(0, .004, .004), tip - b0, .036, .0065, 'Brass', 'head', 26, 8)
    h = H(s * .078, -.006, -.052); lathe(h - V(s * .012, 0, 0), (s, 0, 0), [(.030, 0), (.030, .010), (.026, .014), (0, .014)], 'Iron', 'jaw', 26)
    gear(h + V(s * .008, 0, 0), (s, 0, 0), .031, 14, .007, 'Brass', 'jaw')
    for i in range(5):                                                                                # teeth, steel
        y = -.165 - i * .031; big = 1.7 if i == 4 else 1; p = S.at(SY(y), s * 122, -.004)
        rod(p + V(0, 0, .006), p + V(0, -.003, -.020 * big), .0062 * (1 + .25 * (i == 4)), 'Steel', 'head', .0012, 8, .0005)
skin(S, 'Strap', 'head', n=5, sides=36, t0=SY(-.190), t1=SY(-.212), off=.010)
lathe(H(0, -.308, .002), (0, -1, .12), [(0, -.012), (.018, -.010), (.0225, .004), (.0205, .016), (.012, .023), (0, .025)], 'Nose', 'head', 20)
JW = Loft([(H(0, .012, -.070), .058, .018, 2.6), (H(0, -.060, -.079), .054, .019, 2.8), (H(0, -.140, -.080), .040, .016, 2.8), (H(0, -.220, -.076), .033, .0135, 2.8), (H(0, -.282, -.071), .027, .012, 2.4), (H(0, -.298, -.069), .012, .008)])
skin(JW, 'Iron', 'jaw', n=30, sides=28)
plate(JW, .10, .88, 100, 260, 'Brass', 'jaw', nt=14, na=12, off=.001, th=.005, rivets=.036, rr=.0032)
for s in (-1, 1):
    for i in range(5):
        q = JW.at(.36 + i * .112, s * 52, -.001); big = 1.6 if i == 4 else 1
        rod(q - V(0, 0, .005), q + V(0, -.002, .017 * big), .0056 * (1 + .25 * (i == 4)), 'Steel', 'jaw', .0012, 8, .0005)

# ---------------------------------------------------------------- tail: a steel whip through brass beads
tw = blend([(.60, 'tail'), (.74, 'tail'), (.86, 'tail2')]); TL = [V(0, .585, .760), V(0, .68, .715), V(0, .80, .672), V(0, .93, .672), V(0, 1.05, .715)]
W = Loft([(p, .020 - i * .0034, .020 - i * .0034) for i, p in enumerate(TL)]); skin(W, 'Steel', tw, n=40, sides=14)
for i in range(13):
    t = .04 + i * .073; c = W.ring(t)[0]; d = (W.ring(min(1, t + .01))[0] - W.ring(max(0, t - .01))[0]).normalized(); r = .034 - i * .0016
    lathe(c - d * .019, d, [(r * .55, 0), (r * .92, .005), (r, .014), (r * .86, .028), (r * .58, .036)], 'Brass' if i % 2 == 0 else 'Iron', 'tail' if c.y < .80 else 'tail2', 22)

# ---------------------------------------------------------------- legs
for s, tag in ((-1, 'L'), (1, 'R')):
    P = lambda k: V(J[k][0] * s, J[k][1], J[k][2]); X = V(s, 0, 0)
    for pre, a, b, c, e, R in (('fore', 'f1', 'f2', 'f3', 'ft', .078), ('hind', 'h1', 'h2', 'h3', 'ht', .094)):
        up, lo, ft = (f'{pre}_{n}.{tag}' for n in ('upper', 'lower', 'foot')); a, b, c, e = P(a), P(b), P(c), P(e)
        # shoulder or haunch: a drum with its wheel showing
        q = a - X * .030; lathe(q, X, [(R * .9, 0), (R, .006), (R, .034), (R * .95, .042), (R * .80, .044), (R * .78, .036), (0, .036)], 'Brass', up, 40)
        gear(q + X * .046, X, R * .76, 22, .010, 'Steel', up, .30, 6); lathe(q + X * .050, X, [(.018, 0), (.018, .012), (.012, .018), (0, .019)], 'Brass', up, 6)
        for k in range(14): t = k * math.tau / 14; rivet(q + X * .043 + V(0, math.cos(t), math.sin(t)) * R * .88, X, up, .0042, 'Iron', 6)
        # upper leg: a swelling casing with a seam, over an iron bone
        d = b - a; U = Loft([(a + d * .06, .038, R * .72), (a + d * .25, .042, R * .80), (a + d * .55, .035, R * .56), (a + d * .84, .025, .032), (a + d, .022, .027)])
        skin(U, 'Iron', up, n=26, sides=28)
        for x in (-1, 1): plate(U, .10, .80, x * 90 - 72, x * 90 + 72, 'Brass', up, nt=14, na=14, off=.002, th=.006, rivets=.034, rr=.0036)
        skin(U, 'Strap', up, n=5, sides=32, t0=.50, t1=.60, off=.012); buckle(U, .55, 90 * s, up, .030, .015)
        # elbow or knee
        lathe(b - X * .034, X, [(0, 0), (.034, 0), (.040, .006), (.040, .062), (.034, .068), (0, .068)], 'Iron', lo, 30)
        for o in (-.040, .034): lathe(b + X * o, X, [(0, 0), (.026, 0), (.029, .003), (.026, .007), (0, .008)], 'Brass', lo, 24)
        lathe(b + X * .040, X, [(.011, 0), (.011, .008), (.008, .011), (0, .011)], 'Steel', lo, 6)
        # lower leg: twin rails, a ram behind them, a brass greave in front
        d = c - b; n = d.normalized(); fr = V(0, -1, 0); fr = (fr - n * fr.dot(n)).normalized()
        for x in (-1, 1): rod(b + X * x * .021 + d * .06, c + X * x * .016 - d * .02, .0085, 'Steel', lo, .0068, 14)
        o = -fr * .026
        rod(b + d * .10 + o, b + d * .58 + o, .0155, 'Brass', lo, .0155, 22); rod(b + d * .55 + o, c - d * .02 + o * .35, .0075, 'Steel', lo, .0075, 14)
        for k in (.12, .34, .57): lathe(b + d * k + o - n * .005, n, [(.0155, 0), (.0195, .002), (.0195, .009), (.0155, .011)], 'Iron', lo, 22)
        G = Loft([(b + d * .08, .035, .033), (b + d * .30, .038, .036), (b + d * .70, .028, .027), (b + d * .97, .024, .024)])
        mid = 0 if (G.at(.5, 0) - G.ring(.5)[0]).dot(fr) > 0 else 180
        plate(G, .04, .96, mid - 82, mid + 82, 'Iron', lo, nt=16, na=14, off=.004, th=.006, rivets=.036, rr=.0036, waist=.16, lip=True)
        for t in (.22, .74): skin(G, 'Strap', lo, n=4, sides=28, t0=t - .04, t1=t + .04, off=.013)
        # ankle, pastern, four toes
        lathe(c - X * .027, X, [(0, 0), (.022, 0), (.026, .005), (.026, .049), (.022, .054), (0, .054)], 'Brass', ft, 26); lathe(c + X * .026, X, [(.009, 0), (.009, .006), (0, .008)], 'Steel', ft, 6)
        pw = e + V(0, .012, .014); F2 = Loft([(c, .020, .022), (c.lerp(pw, .45), .021, .021), (c.lerp(pw, .85), .034, .025), (pw + V(0, -.02, -.004), .040, .019)]); skin(F2, 'Iron', ft, n=18, sides=24)
        plate(F2, .15, .97, -66, 66, 'Brass', ft, nt=12, na=10, off=.001, th=.005, rivets=.03, rr=.0032)
        skin(Loft([(e + V(0, .030, -.012), .026, .012), (e + V(0, .0, -.014), .040, .014), (e + V(0, -.035, -.014), .036, .012)]), 'Nose', ft, n=10, sides=22)
        for k in range(4):
            x = (k - 1.5) * .0235; fw = -.018 if k in (1, 2) else 0; r0 = e + V(x * .9, -.012, .014); r1 = e + V(x * 1.15, -.052 + fw, .012); r2 = e + V(x * 1.22, -.076 + fw, -.004)
            TO = Loft([(r0, .0125, .015), (r1, .0135, .0155), (r2, .0115, .012), (r2 + V(0, -.008, -.006), .006, .006)]); skin(TO, 'Iron', ft, n=12, sides=14)
            plate(TO, .20, .62, -75, 75, 'Brass', ft, nt=5, na=8, off=.001, th=.0035, edge=.004)
            rod(r2 + V(0, .004, .001), r2 + V(x * .08, -.036, -.019), .0075, 'Steel', ft, .0012, 10, .0005)

# ---------------------------------------------------------------- into Blender
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
src = (REPO / 'art/source/torch_men/render.py').read_text(encoding='utf-8'); exec(src[src.index('def mat('):src.index('coat=mat(')])
MAT = {'Brass': mat('Brass', (.070, .038, .016), (.235, .138, .056), .46, 1, bump=.05),
       'Iron': mat('Iron', (.020, .019, .019), (.060, .053, .047), .44, 1, bump=.05, scale=11),
       'Steel': mat('Steel', (.10, .095, .088), (.26, .245, .225), .33, 1, bump=.03),
       'Leather': mat('Leather', (.017, .0095, .006), (.048, .025, .014), .52, edge=(.13, .068, .034)),
       'Strap': mat('Strap', (.022, .010, .005), (.060, .026, .012), .44, edge=(.16, .076, .034)),
       'Nose': mat('Nose', (.008, .006, .005), (.022, .016, .012), .48),
       'Glass': mat('Glass', (.010, .009, .008), (.02, .016, .012), .05, 0, bump=0)}
_var = next((x.split('=', 1)[1] for x in A if x.startswith('variant=')), 'brass')
if _var == 'canton_lacquer':
    MAT['Brass'] = mat('BrassLacq', (.018, .015, .016), (.062, .048, .044), .24, .82, bump=.03)
    MAT['Iron'] = mat('IronBronze', (.075, .042, .016), (.210, .120, .042), .38, 1, bump=.05, scale=11)
    MAT['Leather'] = mat('LeatherCrim', (.095, .014, .010), (.210, .032, .020), .48, edge=(.28, .055, .032))
    MAT['Strap'] = mat('StrapJade', (.012, .058, .042), (.035, .135, .092), .44, edge=(.06, .18, .12))
    MAT['Glass'].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (.16, .88, .52, 1)
    MAT['Glass'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 3.2
elif _var == 'harbor_iron':
    MAT['Brass'] = mat('BrassIron', (.032, .035, .040), (.092, .098, .112), .38, 1, bump=.06, scale=12)
    MAT['Iron'] = mat('IronCopper', (.115, .042, .018), (.285, .108, .046), .36, 1, bump=.05)
    MAT['Leather'] = mat('LeatherTar', (.010, .012, .016), (.028, .032, .040), .34, edge=(.055, .062, .078))
    MAT['Strap'] = mat('StrapRust', (.055, .022, .010), (.140, .054, .022), .46, edge=(.18, .08, .035))
    MAT['Glass'].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1.0, .44, .08, 1)
    MAT['Glass'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 3.6
elif _var == 'valerius_ivory':
    MAT['Brass'] = mat('BrassIvory', (.52, .49, .43), (.72, .68, .60), .28, .15, bump=.02)
    MAT['Iron'] = mat('IronGold', (.14, .092, .032), (.34, .235, .088), .32, 1, bump=.04)
    MAT['Leather'] = mat('LeatherNavy', (.014, .020, .038), (.038, .052, .095), .48, edge=(.075, .095, .16))
    MAT['Strap'] = mat('StrapGold', (.11, .072, .026), (.26, .175, .065), .36, 1)
    MAT['Glass'].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1.0, .86, .58, 1)
    MAT['Glass'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.8
else:
    MAT['Glass'].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1.0, .68, .22, 1)
    MAT['Glass'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.6
MAT['Glass'].node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 1
ref, _ = old.hound()                                      # the old skeleton exactly, with a new skin on it
me = bpy.data.meshes.new('SK_FB_ClockHound'); me.from_pydata([tuple(v) for v in M.v], [], M.f)
for k in SLOTS: me.materials.append(MAT[k])
me.polygons.foreach_set('material_index', M.m)
ob = bpy.data.objects.new('SK_FB_ClockHound', me); sc.collection.objects.link(ob)
for n in ref.rest: ob.vertex_groups.new(name=n)
for i, w in enumerate(M.w):
    for n, x in w.items():
        if x > .001: ob.vertex_groups[n].add([i], x, 'REPLACE')
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(42))
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
print('FB_HOUND tris', sum(len(p.vertices) - 2 for p in me.polygons), 'height %.2f' % max(v.z for v in M.v), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'hound_high.blend'))


def light():
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
    if 'cpu' in A: sc.render.threads_mode = 'FIXED'; sc.render.threads = 8; sc.cycles.samples = 28
    else:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices(); [setattr(d, 'use', True) for d in pr.devices]; sc.cycles.device = 'GPU'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .62, .78, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75
    L = bpy.data.lights.new('s', 'SUN'); L.energy = 5; L.color = (1, .80, .55); L.angle = .02; o = bpy.data.objects.new('s', L); sc.collection.objects.link(o); o.rotation_euler = V(.75, .75, -.75).to_track_quat('-Z', 'Y').to_euler()
    gm = mat('Ground', (.32, .21, .12), (.52, .36, .21), .7, scale=2)
    for loc, r in (((0, 0, -.026), (0, 0, 0)), ((0, 5, 0), (math.pi / 2, 0, 0))): bpy.ops.mesh.primitive_plane_add(size=30, location=loc, rotation=r); bpy.context.object.data.materials.append(gm)
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    def shot(n, frm, to, lens, x, y):
        co.location = frm; co.rotation_euler = (Vector(to) - Vector(frm)).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
        sc.render.resolution_x = x; sc.render.resolution_y = y; sc.render.filepath = str(OUT / f'{n}.png'); bpy.ops.render.render(write_still=True)
    return shot


if 'look' in A:
    shot = light()
    shot('three', (-2.6, -3.0, 1.35), (0, 0, .60), 62, 1100, 800); shot('side', (-4.2, -.2, .95), (0, .06, .58), 62, 1100, 800)
    shot('head', (-.75, -1.75, 1.15), (0, -.55, .88), 70, 800, 700); shot('back', (2.4, 2.6, 1.7), (0, 0, .62), 60, 900, 700)


def finish():
    """One 4K atlas, the old skeleton and its eleven clips, one FBX."""
    import numpy as np
    SIZE = 4096
    for o in list(bpy.data.objects):
        if o is not ob: bpy.data.objects.remove(o)
    sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices(); [setattr(d, 'use', True) for d in pr.devices]; sc.cycles.device = 'GPU'
    sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.light_settings.distance = .25
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob; me.uv_layers.new(name='uv')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0008); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.0008, rotate=True, scale=True); bpy.ops.object.mode_set(mode='OBJECT')
    print('FB_UV', flush=True)
    img = {n: bpy.data.images.new('T_CH_' + n, SIZE, SIZE, is_data=n != 'Color') for n in ('Color', 'Normal', 'AO', 'Rough', 'Metal')}
    mats = [m for m in me.materials if m]; T = {}
    for m in mats: T[m] = m.node_tree.nodes.new('ShaderNodeTexImage'); m.node_tree.nodes.active = T[m]
    sc.render.bake.margin = 5; sc.render.bake.use_selected_to_active = False
    def bake(name, kind, samples):
        for m in mats: T[m].image = img[name]
        sc.cycles.samples = samples; bpy.ops.object.bake(type=kind); print('FB_BAKED', name, flush=True)
    bake('Normal', 'NORMAL', 8); bake('AO', 'AO', 48)
    for name, sock in (('Color', 'Base Color'), ('Rough', 'Roughness'), ('Metal', 'Metallic')):
        for m in mats:
            nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); e = nt.nodes.get('BK') or nt.nodes.new('ShaderNodeEmission'); e.name = 'BK'; i = p.inputs[sock]
            for k in list(e.inputs[0].links): nt.links.remove(k)
            if i.links: nt.links.new(i.links[0].from_socket, e.inputs[0])
            else: v = i.default_value; e.inputs[0].default_value = tuple(v) if hasattr(v, '__len__') else (v, v, v, 1)
            nt.links.new(e.outputs[0], out.inputs[0])
        bake(name, 'EMIT', 8)
    px = {n: np.array(img[n].pixels[:], 'f').reshape(SIZE, SIZE, 4) for n in ('AO', 'Rough', 'Metal')}; orm = np.ones((SIZE, SIZE, 4), 'f')
    for k, n in enumerate(('AO', 'Rough', 'Metal')): orm[..., k] = px[n][..., 0]
    I = bpy.data.images.new('T_CH_ORM', SIZE, SIZE, is_data=True); I.pixels.foreach_set(orm.ravel())
    for n, i in (('Color', img['Color']), ('Normal', img['Normal']), ('ORM', I)): i.filepath_raw = str(OUT / f'T_CH_{n}.png'); i.file_format = 'PNG'; i.save()
    # two slots, by the names the game already drives: the body, and the goggles
    glass = SLOTS.index('Glass'); idx = [1 if p.material_index == glass else 0 for p in me.polygons]; me.materials.clear()
    man = bpy.data.materials.new('M_BG_Man'); man.use_nodes = True; n, l = man.node_tree.nodes, man.node_tree.links; p = n['Principled BSDF']
    c = n.new('ShaderNodeTexImage'); c.image = img['Color']; o = n.new('ShaderNodeTexImage'); o.image = I; sp = n.new('ShaderNodeSeparateColor'); nm = n.new('ShaderNodeTexImage'); nm.image = img['Normal']; nn = n.new('ShaderNodeNormalMap')
    l.new(c.outputs[0], p.inputs['Base Color']); l.new(o.outputs[0], sp.inputs[0]); l.new(sp.outputs[1], p.inputs['Roughness']); l.new(sp.outputs[2], p.inputs['Metallic']); l.new(nm.outputs[0], nn.inputs['Color']); l.new(nn.outputs[0], p.inputs['Normal'])
    gl = bpy.data.materials.new('M_BG_Glow'); gl.diffuse_color = (.02, .015, .01, 1); gl.use_nodes = True; gl.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.012, .01, .008, 1); gl.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .06
    me.materials.append(man); me.materials.append(gl); me.polygons.foreach_set('material_index', idx); me.update()
    dummy, rig = ref.build([man]); bpy.data.objects.remove(dummy); ref.obj = ob; ob.parent = rig; ob.modifiers.new('Skin', 'ARMATURE').object = rig
    old.hound_clips(ref, J); names = [a.name for a in bpy.data.actions]
    for a in bpy.data.actions: a.name = a.name.replace('A_Hound_', 'A_ClockHound_')
    for t in rig.animation_data.nla_tracks: t.name = t.name.replace('A_Hound_', 'A_ClockHound_'); t.mute = False; t.strips[0].name = t.name
    for o2 in bpy.context.selected_objects: o2.select_set(False)
    ob.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig; sc.render.fps = 30
    bpy.ops.export_scene.fbx(filepath=str(OUT / 'SK_FB_ClockHound.fbx'), use_selection=True, object_types={'MESH', 'ARMATURE'}, axis_forward='-Y', axis_up='Z', apply_unit_scale=True, mesh_smooth_type='FACE', use_tspace=False,
                             add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=True, bake_anim_simplify_factor=0)
    for t in rig.animation_data.nla_tracks: t.mute = True
    print('FB_FBX', len(names), 'clips', flush=True)
    if 'clips' in A:
        shot = light(); sc.cycles.samples = 12
        for a in list(bpy.data.actions):
            rig.animation_data.action = a
            if a.slots: rig.animation_data.action_slot = a.slots[0]
            q, z = a.frame_range
            for i in range(3): sc.frame_set(int(q + (z - q) * (i + (0 if z - q > 19 else 1) * .5) / 3 + .5)); shot(f'clip_{a.name.split("_")[-1]}_{i}', (-3.1, -2.7, 1.25), (0, 0, .55), 48, 360, 280)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'hound_game.blend'))


if 'bake' in A: finish()
print('FB_HOUND_OK', flush=True)
