"""FIREBIRD TARTARIAN FORGE — Shared 1870–1910 Blender 4.5 Procedural Craft & PBR Bake Design System.

One reusable design system for sculpting multi-layered bad guys, hero equipment, weapons, and
architectural props in Firebird's 1870–1910 Tartarian / Great Fires aesthetic (zero neon).

5-Layer Craft Grammar:
  Layer 1 — Structural Silhouette (Loft hulls, cast-iron boilers, carved stone cores)
  Layer 2 — Articulated Sub-frame (ribbed leather bellows, linen under-cuffs, iron backing flanges)
  Layer 3 — Beveled Armored & Molded Shells (layered_plate with raised edge lips & seam reliefs)
  Layer 4 — Mechanical & Architectural Connectors (gears, hydraulic pistons, steam pipes, gauges,
            furnace fireboxes, cathedral bells, brass buckles, wound copper coils, optical glass)
  Layer 5 — Fine Surface & Narrative Wear (staggered dome rivets, stitched ribs, procedural PBR
            hammered-metal / leather-grain bump, edge wear, 4K/2K OptiX Cycles atlas bake)
"""
import math
import os
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

REPO = Path(os.environ.get('FB_REPO', 'D:/Phoenix/nix-code/games/firebird-ue'))
V = lambda *p: Vector(p)

# Canonical Tartarian Material Tokens (synced with docs/DESIGN_SYSTEM.md, town_kit.py, FBHudStyle.h)
DEFAULT_SLOTS = [
    'Iron', 'CastIron', 'Brass', 'GoldBrass', 'Copper', 'Patina', 'Steel',
    'Leather', 'Strap', 'Stitch', 'Cloth', 'Linen', 'Oak', 'Stone',
    'Glass', 'AmberGlass', 'Ivory', 'CoalGlow',
    'SiltCloth', 'DryClay', 'DustLinen',
]


class Loft:
    """Smooth Catmull-Rom superellipse loft through rings: (center, rx, rz[, squareness])."""
    def __init__(self, rings, side=(1, 0, 0), vertical_hint=None):
        self.r = [(Vector(r[0]), r[1], r[2], r[3] if len(r) > 3 else 2.0) for r in rings]
        self.side = Vector(side)
        self.vertical_hint = vertical_hint

    def ring(self, t):
        n = len(self.r) - 1
        x = max(0.0, min(n - 1e-6, t * n))
        i = int(x)
        k = x - i
        q = [self.r[max(0, min(n, i + d))] for d in (-1, 0, 1, 2)]
        c = (2 * k**3 - 3 * k**2 + 1, k**3 - 2 * k**2 + k, -2 * k**3 + 3 * k**2, k**3 - k**2)
        def interp(g):
            a, b, d, e = (g(z) for z in q)
            return b * c[0] + (d - a) * 0.5 * c[1] + d * c[2] + (e - b) * 0.5 * c[3]
        return interp(lambda z: z[0]), interp(lambda z: z[1]), interp(lambda z: z[2]), interp(lambda z: z[3])

    def at(self, t, a_deg, off=0.0):
        c, rx, rz, e = self.ring(t)
        d = (self.ring(min(1.0, t + 0.01))[0] - self.ring(max(0.0, t - 0.01))[0])
        if d.length < 1e-6:
            d = Vector((0, 0, 1))
        d.normalize()
        x = self.side - d * self.side.dot(d)
        if x.length < 1e-4:
            x = Vector((0, 1, 0))
        x.normalize()
        up = x.cross(d)
        if self.vertical_hint == 'Z':
            if up.dot(Vector((0, 0, 1))) < 0 and abs(d.z) < 0.85:
                up = -up
        else:
            if up.dot(Vector((0, -1, 0))) < 0 and abs(d.z) > 0.5:
                up = -up
            elif up.dot(Vector((0, 0, 1))) < 0 and abs(d.z) <= 0.5:
                up = -up
        a = math.radians(a_deg)
        sn, cs = math.sin(a), math.cos(a)
        p = 2.0 / max(0.5, e)
        sx = math.copysign(abs(sn) ** p, sn)
        sz = math.copysign(abs(cs) ** p, cs)
        n = (x * (sx / max(rx, 1e-4)) + up * (sz / max(rz, 1e-4))).normalized()
        return c + x * rx * sx + up * rz * sz + n * off


def zblend(stops):
    """Smooth vertical bone-weight blender: [(z0, bone0), (z1, bone1), ...]."""
    def fn(p):
        if p.z <= stops[0][0]:
            return {stops[0][1]: 1.0}
        for (a, ba), (b, bb) in zip(stops, stops[1:]):
            if p.z <= b:
                k = (p.z - a) / max(1e-5, b - a)
                return {ba: 1.0 - k, bb: k}
        return {stops[-1][1]: 1.0}
    return fn


class ForgeBuilder:
    """Multi-layered Tartarian procedural geometry builder (works for both rigged & static meshes)."""
    def __init__(self, slots=None):
        self.slots = list(slots) if slots else list(DEFAULT_SLOTS)
        self.v, self.w, self.f, self.m = [], [], [], []

    def add(self, pts, faces, mat, bone=None):
        if mat not in self.slots:
            self.slots.append(mat)
        mi = self.slots.index(mat)
        b = len(self.v)
        for p in pts:
            pv = Vector(p)
            self.v.append(pv)
            if bone is None:
                self.w.append({})
            elif isinstance(bone, str):
                self.w.append({bone: 1.0})
            else:
                self.w.append(bone(pv))
        for fc in faces:
            self.f.append([b + i for i in fc])
            self.m.append(mi)

    # ---- Layer 1 & 2: Lofts, bellows, turned solids, spheres ----
    def skin(self, L, mat, bone=None, n=26, sides=26, t0=0.0, t1=1.0, fold=0.0, folds=0, off=0.0, cap0=True, cap1=True):
        pts, f = [], []
        for i in range(n + 1):
            t = t0 + (t1 - t0) * i / n
            o = off + (fold * (abs(math.sin(math.pi * folds * i / n)) ** 0.72 - 0.5) if folds else 0.0)
            pts += [L.at(t, 360.0 * j / sides, o) for j in range(sides)]
        for i in range(n):
            for j in range(sides):
                q = (j + 1) % sides
                f.append((i * sides + j, i * sides + q, (i + 1) * sides + q, (i + 1) * sides + j))
        if cap0:
            k = len(pts); pts.append(L.ring(t0)[0])
            for j in range(sides):
                q = (j + 1) % sides; f.append((q, j, k))
        if cap1:
            k = len(pts); pts.append(L.ring(t1)[0])
            for j in range(sides):
                q = (j + 1) % sides; f.append((n * sides + j, n * sides + q, k))
        self.add(pts, f, mat, bone)

    def lathe(self, a, axis, prof, mat, bone=None, sides=22):
        a, d = Vector(a), Vector(axis).normalized()
        x = d.orthogonal().normalized(); y = d.cross(x)
        pts, f = [], []
        for r, h in prof:
            pts += [a + (x * math.cos(j * math.tau / sides) + y * math.sin(j * math.tau / sides)) * max(r, 1e-5) + d * h for j in range(sides)]
        for i in range(len(prof) - 1):
            for j in range(sides):
                q = (j + 1) % sides
                f.append((i * sides + j, i * sides + q, (i + 1) * sides + q, (i + 1) * sides + j))
        self.add(pts, f, mat, bone)

    def rod(self, a, b, r, mat, bone=None, r2=None, sides=14, bev=0.003):
        a, b = Vector(a), Vector(b)
        ln = (b - a).length
        if ln < 1e-5:
            return
        r2 = r if r2 is None else r2
        bev = min(bev, r * 0.45, r2 * 0.45, ln * 0.25)
        self.lathe(a, b - a, [(0, 0), (r - bev, 0), (r, bev), (r2, ln - bev), (r2 - bev, ln), (0, ln)], mat, bone, sides)

    def ring(self, c, axis, R, r, mat, bone=None, sides=28, small=10):
        c, d = Vector(c), Vector(axis).normalized()
        x = d.orthogonal().normalized(); y = d.cross(x)
        pts, f = [], []
        for i in range(sides):
            a = i * math.tau / sides
            u = x * math.cos(a) + y * math.sin(a)
            for j in range(small):
                b = j * math.tau / small
                pts.append(c + u * (R + r * math.cos(b)) + d * r * math.sin(b))
        for i in range(sides):
            for j in range(small):
                i2, j2 = (i + 1) % sides, (j + 1) % small
                f.append((i * small + j, i2 * small + j, i2 * small + j2, i * small + j2))
        self.add(pts, f, mat, bone)

    def sphere_pad(self, c, rx, ry, rz, mat, bone=None, u=14, v=10):
        pts, f = [], []
        for i in range(v + 1):
            phi = -math.pi * 0.5 + math.pi * i / v
            cp, sp = math.cos(phi), math.sin(phi)
            for j in range(u):
                th = math.tau * j / u
                pts.append(V(c[0] + rx * cp * math.cos(th), c[1] + ry * cp * math.sin(th), c[2] + rz * sp))
        for i in range(v):
            for j in range(u):
                q = (j + 1) % u
                f.append((i * u + j, i * u + q, (i + 1) * u + q, (i + 1) * u + j))
        self.add(pts, f, mat, bone)

    # ---- Layer 3 & 5: Multi-layer beveled armor plates, rivets & trim ----
    def rivet(self, p, n, bone=None, r=0.008, mat='Brass', sides=6):
        n = Vector(n).normalized()
        x = n.orthogonal().normalized(); y = n.cross(x)
        pts, f = [], []
        for k, h in ((1.0, -0.2), (0.86, 0.42), (0.45, 0.72)):
            pts += [p + (x * math.cos(j * math.tau / sides) + y * math.sin(j * math.tau / sides)) * r * k + n * r * h for j in range(sides)]
        pts.append(p + n * r * 0.82)
        for i in range(2):
            for j in range(sides):
                q = (j + 1) % sides
                f.append((i * sides + j, i * sides + q, (i + 1) * sides + q, (i + 1) * sides + j))
        f += [(2 * sides + j, 2 * sides + (j + 1) % sides, 3 * sides) for j in range(sides)]
        self.add(pts, f, mat, bone)

    def plate(self, L, t0, t1, a0, a1, mat, bone=None, off=0.006, th=0.014, nt=10, na=12,
              edge=0.012, rivets=0.0, waist=0.0, rr=0.0085, lip=False, rmat='Brass'):
        """Ordered-angle curved beveled armor plate with optional raised rim & perimeter rivets."""
        if a0 > a1:
            a0, a1 = a1, a0
        la = max(1e-4, (L.at(t1, (a0 + a1) / 2) - L.at(t0, (a0 + a1) / 2)).length)
        tm = (t0 + t1) / 2
        lb = max(1e-4, sum((L.at(tm, a0 + (a1 - a0) * (i + 1) / 8) - L.at(tm, a0 + (a1 - a0) * i / 8)).length for i in range(8)))
        def axis(n, ln):
            e = min(0.28, edge / ln)
            mid = [e + (1 - 2 * e) * i / n for i in range(n + 1)]
            return [0, 0, e * 0.3, *mid, 1 - e * 0.3, 1, 1], [0, 0.45, 0.8, *[1] * (n + 1), 0.8, 0.45, 0]
        U, pu = axis(nt, la); W, pw = axis(na, lb)
        pts, f = [], []
        mid = (a0 + a1) / 2
        for u, hu in zip(U, pu):
            for w, hw in zip(W, pw):
                g = 1 - waist * math.sin(math.pi * u)
                h = min(hu, hw)
                rim = 1.34 if lip and (min(u, 1 - u) * la < edge * 2.4 or min(w, 1 - w) * lb < edge * 2.4) else 1.0
                pts.append(L.at(t0 + (t1 - t0) * u, mid + (a1 - a0) * (w - 0.5) * g, off - 0.014 if h == 0 else off + th * h * rim))
        n = len(W)
        for i in range(len(U) - 1):
            for j in range(n - 1):
                f.append((i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j))
        self.add(pts, f, mat, bone)
        if rivets:
            e = edge * 2.0
            loop = []
            nu = max(2, round(la / rivets)); nw = max(2, round(lb / rivets))
            for i in range(nu + 1):
                for w in (e / lb, 1 - e / lb):
                    loop.append((e / la + (1 - 2 * e / la) * i / nu, w))
            for j in range(1, nw):
                for u in (e / la, 1 - e / la):
                    loop.append((u, e / lb + (1 - 2 * e / lb) * j / nw))
            for u, w in loop:
                g = 1 - waist * math.sin(math.pi * u)
                a = mid + (a1 - a0) * (w - 0.5) * g
                t = t0 + (t1 - t0) * u
                p = L.at(t, a, off + th)
                self.rivet(p, p - L.at(t, a, off), bone, rr, rmat)

    def layered_plate(self, L, t0, t1, a0, a1, mat, bone=None, trim_mat='Brass', back_mat='CastIron',
                      off=0.008, th=0.020, nt=9, na=11, rivets=0.085, rr=0.0085):
        """3-layer Tartarian armor assembly: dark iron backing flange -> beveled main plate with raised rim -> rivets."""
        if a0 > a1:
            a0, a1 = a1, a0
        dt = max(0.012, (t1 - t0) * 0.06)
        da = max(2.5, (a1 - a0) * 0.05)
        # Layer A: recessed iron backing plate slightly wider than the main face
        self.plate(L, max(0.0, t0 - dt), min(1.0, t1 + dt), a0 - da, a1 + da, back_mat, bone,
                   off=off - 0.004, th=th * 0.48, nt=max(4, nt - 2), na=max(5, na - 2), edge=0.010, rivets=0)
        # Layer B: beveled main face with proud decorative lip + perimeter rivets
        self.plate(L, t0, t1, a0, a1, mat, bone, off=off + th * 0.35, th=th * 0.85,
                   nt=nt, na=na, edge=0.012, rivets=rivets, rr=rr, lip=True, rmat=trim_mat)
        # Layer C: thin brass border bead strips along top & bottom edges
        self.plate(L, t0, t0 + dt * 1.15, a0 + da * 0.3, a1 - da * 0.3, trim_mat, bone,
                   off=off + th * 1.12, th=th * 0.24, nt=3, na=na, edge=0.006, rivets=0)
        self.plate(L, t1 - dt * 1.15, t1, a0 + da * 0.3, a1 - da * 0.3, trim_mat, bone,
                   off=off + th * 1.12, th=th * 0.24, nt=3, na=na, edge=0.006, rivets=0)

    def bolt_ring(self, c, axis, radius, count, r=0.009, mat='Steel', bone=None):
        c, d = Vector(c), Vector(axis).normalized()
        x = d.orthogonal().normalized(); y = d.cross(x)
        for i in range(count):
            a = i * math.tau / count
            self.rivet(c + (x * math.cos(a) + y * math.sin(a)) * radius, d, bone, r, mat)

    def buckle(self, c, u_dir, v_dir, w=0.022, h=0.022, bar_r=0.0028, mat='Brass', bone=None):
        c = Vector(c)
        u = Vector(u_dir).normalized(); v = Vector(v_dir).normalized()
        corners = [c + u * du + v * dv for du, dv in ((-w * 0.5, -h * 0.5), (w * 0.5, -h * 0.5), (w * 0.5, h * 0.5), (-w * 0.5, h * 0.5))]
        for i in range(4):
            self.rod(corners[i], corners[(i + 1) % 4], bar_r, mat, bone, sides=8, bev=bar_r * 0.25)
        self.rod(c - u * (w * 0.5), c + u * (w * 0.52), bar_r * 0.72, mat, bone, sides=8, bev=bar_r * 0.2)

    # ---- Layer 4: Signature Tartarian Mechanical & Architectural Components ----
    def gear_assembly(self, c, axis, r, teeth=12, th=0.024, mat='Brass', bone=None, hub=0.38, spokes=5):
        """Toothed brass gear + recessed dark iron backing flange + machined steel hub axle + hub bolts."""
        c, d = Vector(c), Vector(axis).normalized()
        x = d.orthogonal().normalized(); y = d.cross(x)
        n = teeth * 4
        Q = lambda a, q, h: c + (x * math.cos(a) + y * math.sin(a)) * q + d * h
        pts, f = [], []
        for i in range(n):
            a = i * math.tau / n
            ro = r * (1.0 if i % 4 in (1, 2) else 0.85)
            pts += [Q(a, ro, -th * 0.5), Q(a, ro, th * 0.5), Q(a, r * 0.66, th * 0.5), Q(a, r * 0.66, -th * 0.5)]
        for i in range(n):
            for k in range(4):
                q = (k + 1) % 4
                f.append((4 * i + q, 4 * ((i + 1) % n) + q, 4 * ((i + 1) % n) + k, 4 * i + k))
        self.add(pts, f, mat, bone)
        # Recessed cast-iron inner backing disc
        self.lathe(c - d * th * 0.45, d, [(0, 0), (r * 0.72, 0), (r * 0.72, th * 0.35), (0, th * 0.35)], 'CastIron', bone, 20)
        for i in range(spokes):
            a = i * math.tau / spokes + 0.2
            s = (y * math.cos(a) - x * math.sin(a)) * r * 0.08
            q = [Q(a, r * hub * 0.8, 0), Q(a, r * 0.70, 0)]
            pts = [p + s * u + d * h * th * 0.40 for p in q for u, h in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            self.add(pts, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, bone)
        self.lathe(c - d * th * 0.8, d, [(0, 0), (r * hub, 0), (r * hub, th * 1.55), (r * hub * 0.78, th * 1.75), (0, th * 1.75)], 'Steel', bone, 18)
        self.bolt_ring(c + d * th * 0.52, d, r * 0.52, spokes, r=r * 0.065, mat='Steel', bone=bone)

    def hydraulic_piston(self, a, b, radius=0.024, bone=None, cyl_mat='Brass', rod_mat='Steel'):
        """Dual-stage hydraulic actuator: brass barrel + ribbed packing gland + chrome steel rod + end clevises."""
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        mid = a.lerp(b, 0.58)
        self.rod(a, mid, radius, cyl_mat, bone, radius, 14)
        self.ring(a + d * radius * 0.8, d, radius * 1.12, radius * 0.26, 'Iron', bone, 16, 8)
        self.ring(mid - d * radius * 0.4, d, radius * 1.20, radius * 0.32, 'CastIron', bone, 16, 8)
        self.ring(mid + d * radius * 0.2, d, radius * 0.92, radius * 0.22, 'Copper', bone, 16, 8)
        self.rod(mid, b, radius * 0.56, rod_mat, bone, radius * 0.56, 12)
        self.sphere_pad(a, radius * 1.1, radius * 1.1, radius * 1.1, 'CastIron', bone, 10, 8)
        self.sphere_pad(b, radius * 0.85, radius * 0.85, radius * 0.85, 'CastIron', bone, 10, 8)

    def steam_pipe(self, waypoints, radius=0.022, bone=None, pipe_mat='Copper', collar_mat='Brass', collars=2):
        """Lofted copper steam conduit with flanged mounting boots & ribbed brass union couplings."""
        pts = [Vector(p) for p in waypoints]
        L = Loft([(p, radius, radius, 2.0) for p in pts])
        self.skin(L, pipe_mat, bone, n=max(12, len(pts) * 6), sides=14)
        # Mounting flanges at start and end
        d0 = (pts[1] - pts[0]).normalized()
        d1 = (pts[-1] - pts[-2]).normalized()
        self.ring(pts[0] + d0 * radius * 0.5, d0, radius * 1.28, radius * 0.36, collar_mat, bone, 16, 8)
        self.ring(pts[-1] - d1 * radius * 0.5, d1, radius * 1.28, radius * 0.36, collar_mat, bone, 16, 8)
        for k in range(1, collars + 1):
            t = k / (collars + 1)
            c_pt = L.ring(t)[0]
            td = (L.ring(min(1.0, t + 0.02))[0] - L.ring(max(0.0, t - 0.02))[0]).normalized()
            self.ring(c_pt, td, radius * 1.18, radius * 0.28, collar_mat, bone, 16, 8)

    def pressure_gauge(self, c, normal, radius=0.052, bone=None):
        """Authentic 1890s circular brass pressure dial: flanged case, ivory face, steel needle, convex optical glass."""
        c, n = Vector(c), Vector(normal).normalized()
        u = n.orthogonal().normalized(); v = n.cross(u)
        # Cast-iron back housing + proud burnished brass bezel ring
        self.lathe(c - n * radius * 0.45, n, [(0, 0), (radius * 0.92, 0), (radius * 1.05, radius * 0.25), (radius * 1.05, radius * 0.52), (0, radius * 0.52)], 'CastIron', bone, 20)
        self.ring(c + n * radius * 0.14, n, radius * 1.00, radius * 0.20, 'GoldBrass', bone, 22, 8)
        # Ivory enamel dial face + dark steel pressure needle + brass center pin
        self.lathe(c + n * radius * 0.08, n, [(0, 0), (radius * 0.84, 0), (radius * 0.84, radius * 0.06), (0, radius * 0.06)], 'Ivory', bone, 20)
        self.rod(c + n * radius * 0.16 - u * radius * 0.15, c + n * radius * 0.16 + (u * 0.55 + v * 0.83) * radius * 0.72, radius * 0.065, 'CastIron', bone, radius * 0.02, 8)
        self.rivet(c + n * radius * 0.17, n, bone, radius * 0.14, 'Brass')
        # Convex optical glass lens cap catching highlights
        self.lathe(c + n * radius * 0.20, n, [(radius * 0.82, 0), (radius * 0.74, radius * 0.10), (radius * 0.42, radius * 0.16), (0, radius * 0.18)], 'Glass', bone, 20)

    def furnace_firebox(self, c, normal, radius=0.165, bone=None):
        """Multi-layered cast-iron hearth door: glowing coal bed, 16-bolt brass flange, hinges, ash sill, grate bars & valve."""
        c, n = Vector(c), Vector(normal).normalized()
        u = Vector((1, 0, 0))
        if abs(n.dot(u)) > 0.9:
            u = n.orthogonal().normalized()
        else:
            u = (u - n * u.dot(n)).normalized()
        v = n.cross(u)
        # Deep coal-ember bed + stepped iron throat + 16-bolt heavy brass ring
        self.lathe(c - n * 0.055, n, [(0, 0), (radius * 0.94, 0), (radius * 0.94, 0.045), (0, 0.045)], 'AmberGlass', bone, 24)
        self.ring(c + n * 0.004, n, radius * 1.18, 0.020, 'CastIron', bone, 28, 10)
        self.ring(c + n * 0.024, n, radius * 1.00, 0.030, 'Brass', bone, 28, 12)
        self.bolt_ring(c + n * 0.044, n, radius * 1.02, 16, r=0.0095, mat='Steel', bone=bone)
        # Vertical wrought-iron furnace grate bars
        for frac in (-0.62, -0.31, 0.0, 0.31, 0.62):
            x = radius * frac
            hh = math.sqrt(max(0.0005, (radius * 0.94) ** 2 - x * x))
            self.rod(c + n * 0.032 + u * x - v * hh, c + n * 0.032 + u * x + v * hh, 0.0115, 'Iron', bone, sides=10)
        # Cast-iron double hinge knuckles (left) & latch hasp (right) + bottom ash-pan lip
        for hz in (-0.42, 0.42):
            hp = c + n * 0.026 - u * (radius * 1.16) + v * (radius * hz)
            self.rod(hp - v * 0.022, hp + v * 0.022, 0.016, 'CastIron', bone, sides=10)
            self.rivet(hp + n * 0.014, n, bone, 0.010, 'GoldBrass')
        lp = c + n * 0.034 + u * (radius * 1.15)
        self.rod(lp - u * 0.025, lp + u * 0.025, 0.015, 'GoldBrass', bone, sides=10)
        # Cast-iron ash-sill ledge underneath the firebox
        self.rod(c + n * 0.030 - u * (radius * 0.85) - v * (radius * 1.12),
                 c + n * 0.030 + u * (radius * 0.85) - v * (radius * 1.12), 0.018, 'CastIron', bone, sides=10)
        # Horizontal copper lock bar + central brass valve wheel
        self.rod(c + n * 0.044 - u * (radius * 0.92), c + n * 0.044 + u * (radius * 0.92), 0.011, 'Copper', bone, sides=10)
        self.gear_assembly(c + n * 0.062, n, radius * 0.30, teeth=8, th=0.015, mat='GoldBrass', bone=bone, hub=0.38, spokes=4)

    def cathedral_bell(self, crown_pos, radius=0.20, height=0.34, bone=None, mat='Brass', clapper_mat='AmberGlass'):
        """True turned Tartarian bronze cathedral bell with crown cannon-loops, acoustic bands & clapper."""
        c = Vector(crown_pos)
        s_r = radius / 0.186
        s_h = height / 0.310
        prof = [
            (0.000, -0.002), (0.032, -0.006), (0.078, -0.036), (0.100, -0.082),
            (0.114, -0.162), (0.138, -0.238), (0.178, -0.288), (0.186, -0.308),
            (0.168, -0.308), (0.118, -0.242), (0.080, -0.092), (0.012, -0.052), (0.000, -0.052),
        ]
        self.lathe(c, V(0, 0, 1), [(r * s_r, z * s_h) for r, z in prof], mat, bone, 28)
        # Crown cannon mounting loops + twin cast acoustic waist rings
        for a_deg in (0, 90):
            a = math.radians(a_deg)
            self.ring(c + V(0, 0, 0.022 * s_h), V(math.cos(a), math.sin(a), 0), 0.032 * s_r, 0.010 * s_r, 'CastIron', bone, 16, 8)
        for zf, rf in ((-0.102, 0.104), (-0.248, 0.144), (-0.292, 0.182)):
            self.ring(c + V(0, 0, zf * s_h), V(0, 0, 1), rf * s_r, 0.010 * s_r, 'GoldBrass', bone, 28, 8)
        # Internal wrought-iron clapper rod + heavy spherical clapper
        self.rod(c + V(0, 0, -0.06 * s_h), c + V(0, 0, -0.32 * s_h), 0.011 * s_r, 'CastIron', bone, sides=8)
        self.sphere_pad(c + V(0, 0, -0.345 * s_h), 0.036 * s_r, 0.036 * s_r, 0.036 * s_r, clapper_mat, bone, 12, 10)

    def wound_coil(self, base_pos, radius=0.14, height=0.42, turns=14, bone=None):
        """Multi-turn stacked wound copper induction coil with iron tie-rods & brass terminal crowns."""
        c = Vector(base_pos)
        self.lathe(c, V(0, 0, 1), [(0, 0), (radius * 1.18, 0), (radius * 1.18, 0.03), (radius * 0.88, 0.03), (radius * 0.88, height - 0.03), (radius * 1.18, height - 0.03), (radius * 1.18, height), (0, height)], 'CastIron', bone, 22)
        step = (height - 0.06) / turns
        for i in range(turns):
            z = 0.03 + (i + 0.5) * step
            self.ring(c + V(0, 0, z), V(0, 0, 1), radius * 0.96, step * 0.44, 'Copper', bone, 22, 8)
        for j in range(4):
            a = j * math.pi * 0.5 + math.pi * 0.25
            off = V(math.cos(a) * radius * 1.12, math.sin(a) * radius * 1.12, 0)
            self.rod(c + off, c + off + V(0, 0, height), radius * 0.075, 'Brass', bone, sides=8)

    def filigree_crest(self, pts_center, half_w=0.014, bone=None, mat='Brass', side_mat='Iron'):
        """3-layer stepped heraldic helm / architectural fin crest."""
        L_main = Loft([(p, half_w, half_w * 1.4, 2.2) for p in pts_center])
        self.skin(L_main, mat, bone, n=12, sides=12)
        for s in (-1, 1):
            side_pts = [Vector(p) + V(s * half_w * 1.25, 0, -half_w * 0.6) for p in pts_center]
            L_side = Loft([(p, half_w * 0.55, half_w * 0.85, 2.0) for p in side_pts])
            self.skin(L_side, side_mat, bone, n=10, sides=10)


# ---------------------------------------------------------------- Shared PBR Material Factory & Baker
def create_materials():
    """Creates the canonical 1870–1910 Tartarian procedural Cycles PBR material palette."""
    src = (REPO / 'art/source/torch_men/render.py').read_text(encoding='utf-8')
    ns = {'bpy': bpy}
    exec(src[src.index('def mat('):src.index('coat=mat(')], ns)
    mat = ns['mat']

    M = {
        'Iron':       mat('Iron',       (.020, .019, .018), (.064, .057, .050), .42, 1, bump=.06, scale=10),
        'CastIron':   mat('CastIron',   (.012, .011, .011), (.038, .034, .031), .54, 1, bump=.08, scale=14),
        'Brass':      mat('Brass',      (.080, .044, .017), (.270, .162, .062), .38, 1, bump=.05, scale=12),
        'GoldBrass':  mat('GoldBrass',  (.125, .072, .024), (.385, .240, .085), .30, 1, bump=.03, scale=14),
        'Copper':     mat('Copper',     (.095, .035, .015), (.300, .118, .052), .36, 1, bump=.05, scale=12),
        'Patina':     mat('Patina',     (.042, .088, .072), (.135, .245, .205), .56, .6, bump=.06, scale=14),
        'Steel':      mat('Steel',      (.115, .110, .102), (.300, .285, .260), .28, 1, bump=.03, scale=18),
        'Leather':    mat('Leather',    (.042, .021, .010), (.114, .055, .024), .56, 0, bump=.08, scale=22, edge=(.22, .112, .050)),
        'Strap':      mat('Strap',      (.022, .011, .005), (.058, .026, .012), .45, 0, bump=.06, scale=18, edge=(.15, .072, .032)),
        'Stitch':     mat('Stitch',     (.155, .100, .052), (.275, .188, .098), .68, 0, bump=.04, scale=35),
        'Cloth':      mat('Cloth',      (.052, .022, .016), (.118, .044, .028), .86, 0, bump=.07, scale=30),
        'Linen':      mat('Linen',      (.420, .365, .285), (.620, .555, .445), .84, 0, bump=.05, scale=42),
        'Oak':        mat('Oak',        (.052, .026, .011), (.132, .068, .028), .62, 0, bump=.07, scale=16),
        'Stone':      mat('Stone',      (.145, .115, .082), (.295, .240, .178), .76, 0, bump=.08, scale=10),
        'Glass':      mat('Glass',      (.014, .016, .018), (.030, .036, .040), .05, 0, bump=.00),
        'AmberGlass': mat('AmberGlass', (.180, .052, .009), (.360, .120, .018), .07, 0, bump=.01),
        'Ivory':      mat('Ivory',      (.550, .485, .365), (.740, .665, .515), .32, 0, bump=.02, scale=24),
        'CoalGlow':   mat('CoalGlow',   (.240, .058, .008), (.480, .145, .018), .22, 0, bump=.04, scale=18),
        'SiltCloth':  mat('SiltCloth',  (.048, .038, .028), (.125, .102, .076), .90, 0, bump=.09, scale=24, edge=(.18, .15, .11)),
        'DryClay':    mat('DryClay',    (.135, .108, .078), (.275, .228, .168), .84, 0, bump=.10, scale=20),
        'DustLinen':  mat('DustLinen',  (.165, .138, .098), (.320, .270, .195), .88, 0, bump=.08, scale=32),
    }
    for g in ('Glass', 'AmberGlass'):
        M[g].node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 1.0
    return M, mat


def setup_studio(out_dir, mat_fn, use_cpu=False, ground=True):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 24 if use_cpu else 48
    sc.cycles.use_denoising = True
    if not use_cpu:
        pr = bpy.context.preferences.addons['cycles'].preferences
        pr.compute_device_type = 'OPTIX'
        pr.get_devices()
        for d in pr.devices:
            d.use = True
        sc.cycles.device = 'GPU'
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.52, .60, .76, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .72
    L = bpy.data.lights.new('sun', 'SUN')
    L.energy = 5.4
    L.color = (1.0, .82, .56)
    L.angle = .025
    o = bpy.data.objects.new('sun', L)
    sc.collection.objects.link(o)
    o.rotation_euler = V(.68, .66, -.74).to_track_quat('-Z', 'Y').to_euler()
    if ground:
        gm = mat_fn('Ground', (.30, .20, .12), (.48, .33, .20), .70, scale=2)
        for loc, r in (((0, 0, -.01), (0, 0, 0)), ((0, 6, 0), (math.pi / 2, 0, 0))):
            bpy.ops.mesh.primitive_plane_add(size=30, location=loc, rotation=r)
            bpy.context.object.data.materials.append(gm)
    cam = bpy.data.cameras.new('c')
    co = bpy.data.objects.new('c', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'

    def shot(name, frm, to, lens, x, y):
        co.location = frm
        co.rotation_euler = (Vector(to) - Vector(frm)).to_track_quat('-Z', 'Y').to_euler()
        cam.lens = lens
        sc.render.resolution_x = x
        sc.render.resolution_y = y
        sc.render.filepath = str(Path(out_dir) / f'{name}.png')
        bpy.ops.render.render(write_still=True)
    return shot


def bake_pbr_atlas(ob, me, out_dir, tex_prefix, size=4096, ao_samples=36):
    """Packs smart UVs and GPU-bakes Color, Normal, and ORM (AO/Rough/Metal) maps on OptiX."""
    import numpy as np
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o is not ob:
            bpy.data.objects.remove(o)
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'OPTIX'
    pr.get_devices()
    for d in pr.devices:
        d.use = True
    sc.cycles.device = 'GPU'
    sc.world = sc.world or bpy.data.worlds.new('w')
    sc.world.light_settings.distance = 0.28

    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    me.uv_layers.new(name='uv')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    margin = 0.0008 if size >= 4096 else 0.002
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=margin)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=margin, rotate=True, scale=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    print(f'FB_FORGE_UV {tex_prefix}', flush=True)

    img = {n: bpy.data.images.new(f'{tex_prefix}_{n}', size, size, is_data=n != 'Color') for n in ('Color', 'Normal', 'AO', 'Rough', 'Metal')}
    mats = [m for m in me.materials if m]
    T = {}
    for m in mats:
        T[m] = m.node_tree.nodes.new('ShaderNodeTexImage')
        m.node_tree.nodes.active = T[m]
    sc.render.bake.margin = 5 if size >= 4096 else 4
    sc.render.bake.use_selected_to_active = False

    def do_bake(name, kind, samples):
        for m in mats:
            T[m].image = img[name]
        sc.cycles.samples = samples
        bpy.ops.object.bake(type=kind)
        print(f'FB_FORGE_BAKED {tex_prefix}_{name}', flush=True)

    do_bake('Normal', 'NORMAL', 8)
    do_bake('AO', 'AO', ao_samples)
    for name, sock in (('Color', 'Base Color'), ('Rough', 'Roughness'), ('Metal', 'Metallic')):
        for m in mats:
            nt = m.node_tree
            p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
            e = nt.nodes.get('BK') or nt.nodes.new('ShaderNodeEmission')
            e.name = 'BK'
            inp = p.inputs[sock]
            for k in list(e.inputs[0].links):
                nt.links.remove(k)
            if inp.links:
                nt.links.new(inp.links[0].from_socket, e.inputs[0])
            else:
                val = inp.default_value
                e.inputs[0].default_value = tuple(val) if hasattr(val, '__len__') else (val, val, val, 1.0)
            nt.links.new(e.outputs[0], out.inputs[0])
        do_bake(name, 'EMIT', 8)

    px = {n: np.array(img[n].pixels[:], 'f').reshape(size, size, 4) for n in ('AO', 'Rough', 'Metal')}
    orm = np.ones((size, size, 4), 'f')
    for k, n in enumerate(('AO', 'Rough', 'Metal')):
        orm[..., k] = px[n][..., 0]
    orm_img = bpy.data.images.new(f'{tex_prefix}_ORM', size, size, is_data=True)
    orm_img.pixels.foreach_set(orm.ravel())
    out_path = Path(out_dir)
    for n, im in (('Color', img['Color']), ('Normal', img['Normal']), ('ORM', orm_img)):
        im.filepath_raw = str(out_path / f'{tex_prefix}_{n}.png')
        im.file_format = 'PNG'
        im.save()
    return img['Color'], img['Normal'], orm_img
