# Models the great pieces of the World Bell arena (docs/WORLD_BELL.md). Metres; one FBX per piece.
#   "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --python art/source/world_bell/build_world_bell.py -- [only=bell,star]
# Files land in engine/Saved/WorldBell. tools/editor/build_bell.py imports them and lays out the arena.
# Nothing here carries a texture: the game lays scanned stone and metal over every shape by its place in the world.
import math
import os
import random
import sys
import bmesh
import bpy
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "../../../engine/Saved/WorldBell"))
os.makedirs(OUT, exist_ok=True)
ONLY = [w for a in sys.argv if a.startswith("only=") for w in a[5:].split(",")]
TAU = math.tau


def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def mesh(name, verts, faces, slot="stone", smooth=False, slots=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for s in (slots or [slot]):
        me.materials.append(mat(s))
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    return o


def lathe(name, profile, n=96, slot="stone", closed=False, push=None, smooth=True):
    """Spins (radius, height) points round the Z axis. `push(angle, z, r)` gives a new radius."""
    verts, faces, k = [], [], len(profile)
    for i in range(n):
        t = TAU * i / n
        for r, z in profile:
            q = push(t, z, r) if push else r
            verts.append((q * math.cos(t), q * math.sin(t), z))
    for i in range(n):
        j = (i + 1) % n
        for p in range(k if closed else k - 1):
            q = (p + 1) % k
            faces.append((i * k + p, j * k + p, j * k + q, i * k + q))
    return mesh(name, verts, faces, slot, smooth)


def sweep(name, path, section, slot="stone", ring=False, up=None, scale=None, smooth=False):
    """Runs a flat outline [(side, out)] along points. `up(i)` is the direction that 'out' follows."""
    verts, faces, n, k = [], [], len(path), len(section)
    for i, p in enumerate(path):
        a = path[(i - 1) % n] if ring or i else path[0]
        b = path[(i + 1) % n] if ring or i < n - 1 else path[-1]
        d = (b - a).normalized()
        o = up(i).normalized()
        o = (o - d * o.dot(d)).normalized()
        s = d.cross(o)
        f = scale(i / max(1, n - 1)) if scale else 1
        for x, y in section:
            verts.append(tuple(p + s * x * f + o * y * f))
    for i in range(n if ring else n - 1):
        j = (i + 1) % n
        for q in range(k):
            r = (q + 1) % k
            faces.append((i * k + q, i * k + r, j * k + r, j * k + q))
    if not ring:
        faces += [tuple(range(k))[::-1], tuple((n - 1) * k + q for q in range(k))]
    return mesh(name, verts, faces, slot, smooth)


def cube(name, x0, x1, y0, y1, z0, z1, slot="stone", turn=0, about=(0, 0)):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    c, s = math.cos(turn), math.sin(turn)
    v = [(about[0] + x * c - y * s, about[1] + x * s + y * c, z) for x, y, z in v]
    return mesh(name, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], slot)


def cut(o, tool):
    m = o.modifiers.new("cut", "BOOLEAN")
    m.object, m.operation, m.solver = tool, "DIFFERENCE", "EXACT"
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(tool, do_unlink=True)


def save(name, parts, keep=1.0):
    """`keep` below 1 thins the far pieces: nobody comes close enough to see the difference."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = "SM_WB_" + name
    if keep < 1:
        d = o.modifiers.new("thin", "DECIMATE")
        d.ratio = keep
        bpy.ops.object.modifier_apply(modifier=d.name)
    o.data.shade_auto_smooth(angle=math.radians(38)) if hasattr(o.data, "shade_auto_smooth") else None
    if not o.data.uv_layers:
        o.data.uv_layers.new(name="UVMap")
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, o.name + ".fbx"), use_selection=True, object_types={"MESH"},
                             mesh_smooth_type="FACE", apply_unit_scale=True, use_mesh_modifiers=True)
    d = o.dimensions
    print("WB %s: %d faces, %.1f x %.1f x %.1f m, %s" % (o.name, len(o.data.polygons), d.x, d.y, d.z, [m.name for m in o.data.materials]))
    bpy.data.objects.remove(o, do_unlink=True)


def star_plate(r, thick, x=None, slot="brass", points=8, inner=.52):
    """A flat eight-pointed star with a raised spine on every point, facing +X."""
    v = [(thick, 0, 0)]
    for i in range(points * 2):
        t, q = math.pi * i / points, r if i % 2 == 0 else r * inner
        v.append((0, q * math.cos(t), q * math.sin(t)))
    f = [(0, 1 + i, 1 + (i + 1) % (points * 2)) for i in range(points * 2)] + [tuple(range(points * 2, 0, -1))]
    o = mesh("star", v, f, slot)
    if x:
        o.data.transform(x)
    return o


# ------------------------------------------------------------------ the bell
BELL = [(11.0, 0), (11.12, .35), (11.0, .75), (10.55, 1.1), (10.45, 1.9), (10.62, 2.05), (10.62, 2.35), (10.35, 2.5), (9.95, 3.6),
        (9.4, 5.2), (8.95, 6.8), (8.98, 7.1), (8.98, 7.4), (8.75, 7.55), (8.3, 9.6), (7.95, 11.6), (7.7, 13.2), (7.82, 13.4), (7.82, 13.9),
        (7.62, 14.1), (7.5, 14.9), (7.6, 15.05), (7.6, 15.3), (7.2, 15.8), (6.3, 16.8), (4.9, 17.7), (3.2, 18.35), (1.6, 18.7), (.02, 18.8)]
DOORS = [math.radians(a) for a in (30, 150, 210, 330)]          # never in line with the two starts


def at(z):
    """The bell's outer radius at a height."""
    for (r0, z0), (r1, z1) in zip(BELL, BELL[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / max(1e-6, z1 - z0)
    return 0


def arch(w, h, n=14):
    """A pointed arch outline in (side, up), from the left foot to the right foot."""
    spring, pts = h * .52, [(-w / 2, -.5)]
    for i in range(n + 1):
        t = i / n * 2 - 1
        pts.append((w / 2 * t, spring + (h - spring) * (1 - abs(t) ** 1.9) ** .62))
    return pts + [(w / 2, -.5)]


def bell():
    inner = [(max(.02, r - .75 - .03 * z), max(0, z - (0 if z < 14 else .7))) for r, z in BELL]
    inner = [(q, z) for q, z in inner if z < 17.4] + [(.02, 17.5)]
    o = lathe("bell", BELL + inner[::-1], 160, "bronze", closed=True)
    for t in DOORS:
        line = arch(3.3, 4.6)
        k = len(line)
        v = [(x, y, z) for x in (6, 14) for y, z in line]
        f = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]
        tool = mesh("door", v, f)
        tool.data.transform(Matrix.Rotation(t, 4, "Z"))
        cut(o, tool)
    parts = [o]
    for t in DOORS:                                             # a heavy gold frame round each door, lying on the bell's skin
        pts = []
        for y, z in arch(3.7, 4.95, 24):
            r = at(max(.05, z)) + .02
            pts.append(Matrix.Rotation(t + y / r, 4, "Z") @ Vector((r, 0, max(.02, z))))
        parts.append(sweep("frame", pts, [(-.24, -.2), (-.24, .22), (-.1, .36), (.1, .36), (.24, .22), (.24, -.2)], "gold",
                           up=lambda i, p=pts: Vector((p[i].x, p[i].y, 0))))
    for i in range(48):                                         # flutes climbing the waist between the two bands
        t = TAU * (i + .5) / 48
        pts = [Matrix.Rotation(t, 4, "Z") @ Vector((at(z) - .03, 0, z)) for z in [7.7 + .45 * k for k in range(13)]]
        parts.append(sweep("flute", pts, [(-.12, 0), (-.07, .2), (.07, .2), (.12, 0)], "bronze", up=lambda i, p=pts: Vector((p[i].x, p[i].y, 0))))
    for i in range(16):                                         # a belt of eight-pointed stars, and rays between them
        t = TAU * (i + .5) / 16
        r = at(5.9)
        if min(abs((t - d + math.pi) % TAU - math.pi) for d in DOORS) < .2:
            continue
        parts.append(star_plate(.95, .28, Matrix.Rotation(t, 4, "Z") @ Matrix.Translation((r - .04, 0, 5.75)) @ Matrix.Rotation(-.27, 4, "Y"), "gold"))
    for i in range(40):                                         # a row of studs under the shoulder
        t = TAU * i / 40
        parts.append(star_plate(.34, .16, Matrix.Rotation(t, 4, "Z") @ Matrix.Translation((7.66, 0, 14.5)), "gold"))
    for i in range(6):                                          # the crown: six loops round a king post
        t = TAU * i / 6
        pts = [Matrix.Rotation(t, 4, "Z") @ Vector((1.0 + 1.25 * math.sin(a), 0, 18.4 + 1.5 * (1 - math.cos(a)))) for a in [math.pi * k / 14 for k in range(15)]]
        parts.append(sweep("loop", pts, [(-.3, -.25), (-.3, .25), (.3, .25), (.3, -.25)], "bronze", up=lambda i, p=pts, c=t: p[i] - Matrix.Rotation(c, 4, "Z") @ Vector((1.0, 0, 19.9)), smooth=False))
    parts.append(lathe("post", [(.02, 18.3), (1.0, 18.3), (.85, 20.2), (1.15, 21), (1.15, 21.7), (.6, 22), (.02, 22)], 24, "bronze"))
    save("Bell", parts)


def clapper():
    save("Clapper", [lathe("c", [(.02, 0), (.9, .15), (1.45, .8), (1.5, 1.4), (1.1, 2.2), (.5, 2.8), (.32, 4), (.3, 15), (.02, 15)], 32, "bronze")])


# ------------------------------------------------------------------ what carries it
def pylon():
    """One leg of the frame, standing on +X and leaning in to the crown. Four make the whole."""
    pts = []
    for i in range(33):
        t = i / 32
        pts.append(Vector((21.5 - 13.5 * t ** 2.3, 0, 56 * t)))
    out = lambda i: Vector((1, 0, .2))
    sec = [(-1.7, -1.9), (-1.7, .9), (-1.2, .9), (-1.2, 1.5), (-.55, 1.5), (-.55, 2.1), (.55, 2.1), (.55, 1.5), (1.2, 1.5), (1.2, .9), (1.7, .9), (1.7, -1.9),
           (1.2, -1.9), (1.2, -1.5), (-1.2, -1.5), (-1.2, -1.9)]
    parts = [sweep("leg", pts, sec, "stone", up=out, scale=lambda t: 1.12 - .5 * t)]
    for z in (0, 5.2, 13, 23, 34, 45):                          # collars of carved stone and one of gold
        t = z / 56
        x, w = 21.5 - 13.5 * t ** 2.3, 1.12 - .5 * t
        for k, (g, h, s) in enumerate(((2.35, .7 if z else 1.1, "stone"), (2.12, 1.1 if z else 1.7, "stone"), (2.2, 1.25 if z else 0, "gold"))):
            if h:
                parts.append(cube("collar", x - g * w * 1.1, x + g * w * 1.12, -g * w * .92, g * w * .92, z + (0 if k < 2 else 1.05), z + h, s))
    for z in (9, 18, 28.5, 39.5):                               # a star on the face of every stage
        t = z / 56
        x, w = 21.5 - 13.5 * t ** 2.3, 1.12 - .5 * t
        parts.append(star_plate(1.15 * w, .35, Matrix.Translation((x + 2.05 * w, 0, z + 1.5)), "gold"))
    save("Pylon", parts)


def crown():
    """The ring the four legs carry, the great wheel the chains run over, and a lantern on top."""
    parts = [lathe("ring", [(6.2, 0), (9.6, 0), (10.2, .7), (10.2, 1.5), (9.5, 2.0), (9.5, 3.4), (10.1, 3.8), (10.1, 4.5), (6.2, 4.5)], 64, "stone", closed=True)]
    for i in range(16):
        t = TAU * i / 16
        parts.append(lathe("col", [(.02, 4.5), (.62, 4.5), (.62, 4.9), (.4, 5.2), (.36, 9.2), (.6, 9.6), (.6, 10), (.02, 10)], 12, "stone"))
        parts[-1].data.transform(Matrix.Translation((8.2 * math.cos(t), 8.2 * math.sin(t), 0)))
    parts.append(lathe("top", [(6.4, 10), (9.4, 10), (9.9, 10.5), (9.9, 11.3), (6.4, 11.3)], 64, "stone", closed=True))
    prof = [(9.2 * math.cos(a) ** .8, 11.3 + 8.4 * math.sin(a)) for a in [math.pi / 2 * k / 16 for k in range(15)]]
    parts.append(lathe("dome", prof, 96, "copper", push=lambda t, z, r: r * (1 + .03 * abs(math.sin(8 * t)))))
    parts.append(lathe("tip", [(1.9, 19.4), (2.1, 20), (1.4, 20.6), (.8, 21.6), (1.2, 22.4), (.5, 23.4), (.12, 31), (.02, 31.2)], 24, "gold"))
    for s in (-1, 1):                                           # the two wheels
        for x in (-3.5, 3.5):
            w = lathe("wheel", [(1.6, -.35), (2.7, -.5), (2.7, -.25), (2.45, 0), (2.7, .25), (2.7, .5), (1.6, .35)], 48, "bronze", closed=True)
            w.data.transform(Matrix.Translation((x, s * 1.6, 1.8)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
            parts.append(w)
    parts += [cube("beam", -6.6, 6.6, -2.9, -2.2, 1.1, 2.5, "bronze"), cube("beam", -6.6, 6.6, 2.2, 2.9, 1.1, 2.5, "bronze"), cube("beam", -1, 1, -6.6, 6.6, .2, 1.0, "bronze")]
    save("Crown", parts)


def armil():
    """One ring of the sky-clock, ten metres across its radius: scaled and tilted in the level."""
    R, pts = 10, []
    for i in range(160):
        t = TAU * i / 160
        pts.append(Vector((R * math.cos(t), R * math.sin(t), 0)))
    parts = [sweep("r", pts, [(-.28, -.1), (-.28, .06), (-.2, .13), (.2, .13), (.28, .06), (.28, -.1)], "gold", ring=True, up=lambda i: pts[i])]
    for i in range(72):
        t, h = TAU * i / 72, .42 if i % 6 == 0 else .2
        parts.append(cube("tick", R + .08, R + .12 + h * .6, -.035 if i % 6 else -.07, .035 if i % 6 else .07, -.16, .16, "gold", t))
    save("Armil", parts)


def link():
    pts = []
    for i in range(24):
        t = TAU * i / 24
        pts.append(Vector((.42 * math.cos(t), 0, .42 * math.sin(t) + (.5 if math.sin(t) > 0 else -.5))))
    save("Link", [sweep("l", pts, [(.15 * math.cos(TAU * k / 8), .15 * math.sin(TAU * k / 8)) for k in range(8)], "iron", ring=True, up=lambda i: pts[i], smooth=True)])


def emblems():
    """What crowns the two houses: a sun with sixteen rays, and a moon."""
    parts = [lathe("core", [(.02, -.5), (1.3, -.42), (1.75, 0), (1.3, .42), (.02, .5)], 48, "gold")]
    for i in range(16):
        t, long = TAU * i / 16, 3.6 if i % 2 == 0 else 2.9
        v = [(1.6, -.34, 0), (1.6, .34, 0), (long, 0, 0), (1.9, 0, .26), (1.9, 0, -.26)]
        o = mesh("ray", v, [(0, 2, 3), (2, 1, 3), (2, 0, 4), (1, 2, 4), (0, 3, 1), (0, 1, 4)], "gold")
        o.data.transform(Matrix.Rotation(t, 4, "Z"))
        parts.append(o)
    for o in parts:
        o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
    save("Sun", parts)
    n, v = 40, []
    for k in (-.32, .32):
        for i in range(n + 1):
            a = math.radians(-128 + 256 * i / n)
            v.append((k, 3 * math.sin(a), -3 * math.cos(a)))
        for i in range(n + 1):
            a = math.radians(-128 + 256 * i / n)
            b = a * .93
            v.append((k * 1.5, 2.45 * math.sin(b), .62 - 2.45 * math.cos(b)))
    f, m = [], n + 1
    for i in range(n):
        f += [(i, i + 1, m + i + 1, m + i), (2 * m + i + 1, 2 * m + i, 3 * m + i, 3 * m + i + 1), (i + 1, i, 2 * m + i, 2 * m + i + 1), (m + i, m + i + 1, 3 * m + i + 1, 3 * m + i)]
    f += [(0, m, 3 * m, 2 * m), (n, 2 * m + n, 3 * m + n, m + n)]
    save("Moon", [mesh("moon", v, f, "gold")])


# ------------------------------------------------------------------ the ground it stands on
def star():
    """The eight-pointed fortress under the arena. The middle is open: the arena's own floor fills it."""
    def ring(extra, z):
        out = []
        for i in range(16):
            t, r = TAU * i / 16 + TAU / 16, (69 if i % 2 == 0 else 104) + extra
            out.append((r * math.cos(t) * 1.08, r * math.sin(t), z))
        return out
    lines = [ring(0, -.1), ring(.9, -.1), ring(.9, .95), ring(1.9, .95), ring(1.9, -1.6), ring(1.2, -1.9), ring(1.6, -5), ring(2.4, -5.2), ring(2.4, -6.4), ring(1.8, -6.6), ring(6.5, -26)]
    v = [p for line in lines for p in line]
    f = [(k * 16 + i, k * 16 + (i + 1) % 16, (k + 1) * 16 + (i + 1) % 16, (k + 1) * 16 + i) for k in range(len(lines) - 1) for i in range(16)]
    f += [tuple(range(16)), tuple((len(lines) - 1) * 16 + i for i in range(16))[::-1]]
    o = mesh("star", v, f, "stone")
    cut(o, cube("hole", -54, 54, -37, 37, -9, 5))
    parts = [o]
    for i in range(8):                                          # a turret on the tip of every point
        t = TAU * i / 8 + TAU / 8 * .75 + TAU / 16 - TAU / 32
        t = TAU * (2 * i + 1) / 16 + TAU / 16
        x, y = 103 * math.cos(t) * 1.08, 103 * math.sin(t)
        for prof, s in (([(3.6, -9), (2.9, -6), (2.9, 4.2), (3.5, 4.8), (3.5, 5.8), (2.9, 5.8)], "stone"),
                        ([(3.2, 5.8), (3.05, 7), (2.5, 8.4), (1.6, 9.4), (.5, 10.1), (.35, 11), (.06, 14), (.02, 14)], "copper")):
            q = lathe("t", prof, 24, s)
            q.data.transform(Matrix.Translation((x, y, 0)))
            parts.append(q)
    save("Star", parts)


def flutes(t, z, seed, deep):
    """How far a giant stump's bark stands out: tall six-sided columns, broken and worn."""
    k = 58
    c = (t / TAU * k + .22 * noise.noise(Vector((z * .012, seed, 0))) * 3) % 1
    i = int(t / TAU * k + .22 * noise.noise(Vector((z * .012, seed, 0))) * 3) % k
    step = noise.noise(Vector((i * 7.7, seed, math.floor(z / 46 + 3 * noise.noise(Vector((i * 3.1, seed, 1))))))) * deep * 1.5
    broad = noise.noise(Vector((math.cos(t) * 1.6, math.sin(t) * 1.6, z * .004 + seed))) * deep * 2.6
    return step + broad - deep * .85 * (abs(c - .5) * 2) ** 5 + .5 * noise.noise(Vector((math.cos(t) * 40, math.sin(t) * 40, z * .16)))


def stump():
    """What is left of a tree as wide as a town. The top is flat; it runs down out of sight."""
    prof, n = [], 120
    for k in range(n + 1):
        t = k / n
        prof.append((101 + 9 * t + 95 * max(0, t - .55) ** 2.0 * 4.2, -24 - 520 * t))
    o = lathe("stump", prof, 696, "bark", push=lambda a, z, r: r + flutes(a, z, 3.3, 3.2) * min(1, (-z - 22) / 14))
    top = lathe("top", [(.02, -24), (101, -24)], 64, "bark")
    save("Stump", [o, top], .5)


def tree():
    """The World Tree: turned to stone long ago, and still holding up the sky."""
    prof, n = [], 220
    for k in range(n + 1):
        t = k / n
        prof.append((92 * (1 - .52 * min(1, t * 1.5)) + 150 * max(0, .16 - t) ** 1.5 * 14 + 70 * max(0, t - .72) ** 1.7 * 6, -500 + 1500 * t))
    parts = [lathe("trunk", prof, 560, "bark", push=lambda a, z, r: r * (1 + .10 * math.sin(5 * a + z * .006) + .05 * math.sin(9 * a - z * .011)) + flutes(a, z, 9.1, 3.4))]
    r = random.Random(4)

    def branch(p, d, rad, long, depth):
        pts, q = [p.copy()], p.copy()
        steps = 22
        for i in range(steps):
            d = (d + Vector((r.uniform(-.16, .16), r.uniform(-.16, .16), r.uniform(-.14, .12) + (.05 if depth else .01)))).normalized()
            q = q + d * long / steps
            pts.append(q.copy())
            if depth < 3 and i > 4 and r.random() < (.34 if depth < 2 else .2):
                side = (d + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.25, .6))) * .85).normalized()
                branch(q, side, rad * (1 - i / steps * .75) * .58, long * r.uniform(.38, .6), depth + 1)
        sec = [(rad * math.cos(TAU * k / 10) * (1 + .14 * (k % 2)), rad * math.sin(TAU * k / 10) * (1 + .14 * (k % 2))) for k in range(10)]
        parts.append(sweep("b", pts, sec, "bark", up=lambda i: Vector((.3, .2, 1)), scale=lambda t: 1 - .86 * t, smooth=True))
    for i in range(17):
        a = TAU * i / 17 + r.uniform(-.1, .1)
        z = r.uniform(560, 930)
        branch(Vector((34 * math.cos(a), 34 * math.sin(a), z)), Vector((math.cos(a), math.sin(a), r.uniform(.2, .75))), r.uniform(15, 25), r.uniform(330, 560), 0)
    save("Tree", parts, .12)


# ------------------------------------------------------------------ the sky and its wall
def vault():
    """The ribs of the firmament: a net of crossing arches a kilometre up, standing on the ice."""
    R, H = 1500, 1120

    def p(t, e):
        return Vector((R * math.cos(e) * math.cos(t), R * math.cos(e) * math.sin(t), H * math.sin(e)))
    parts, top = [], math.radians(81)

    def rib(pts, w, deep, slot, ring=False):
        parts.append(sweep("rib", pts, [(-w, 0), (-w * .5, -deep), (w * .5, -deep), (w, 0), (w * .5, deep * .5), (-w * .5, deep * .5)], slot, ring=ring, up=lambda i: pts[i]))
    for i in range(16):
        rib([p(TAU * i / 16, top * k / 60) for k in range(61)], 8.5, 13, "gold")
    for s in (-1, 1):
        for i in range(32):
            rib([p(TAU * (i + .5) / 32 + s * TAU * 5 / 32 * (k / 60) ** 1.25, top * k / 60) for k in range(61)], 2.6, 5, "gold")
    for deg, w in ((14, 4), (30, 5), (46, 4), (61, 5), (72, 4), (81, 12)):
        rib([p(TAU * k / 192, math.radians(deg)) for k in range(192)], w, w * 1.5, "gold", True)
    for i in range(16):                                         # a boss where the great ribs meet the great rings
        for deg in (30, 61):
            q = p(TAU * i / 16, math.radians(deg))
            parts.append(star_plate(34 if deg == 30 else 26, 10, Matrix.Translation(q * .985) @ (-q).to_track_quat("X", "Z").to_matrix().to_4x4(), "gold"))
    save("Vault", parts)


def ice():
    """The wall at the rim of the world."""
    prof = [(1440, -560), (1452, -300), (1462, -60), (1466, 60), (1470, 118), (1486, 132), (1560, 138)]
    prof = [(a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8) for a, b in zip(prof, prof[1:]) for k in range(8)] + [prof[-1]]

    def push(t, z, r):
        q = Vector((math.cos(t) * 26, math.sin(t) * 26, z * .004))
        block = noise.cell(Vector((t / TAU * 260, 0, 0))) * 16 + noise.cell(Vector((t / TAU * 90, 5, 0))) * 24
        return r + (noise.noise(q) * 30 + block + noise.noise(q * 5) * 7) * (1 if z < 120 else .3)
    o = lathe("ice", prof, 2400, "ice", push=push, smooth=False)
    for v in o.data.vertices:
        if v.co.z > 110:
            t = math.atan2(v.co.y, v.co.x)
            v.co.z += 46 * noise.noise(Vector((math.cos(t) * 9, math.sin(t) * 9, 2))) + 20 * noise.noise(Vector((math.cos(t) * 50, math.sin(t) * 50, 2)))
    save("Ice", [o], .45)


# ------------------------------------------------------------------ the far cities
def city(seed, name):
    """A star-city on its stump: one great dome, ringed with towers and lesser domes. 100 m radius."""
    r = random.Random(seed)
    parts = []

    def tower(x, y, w, h, kind, base=0):
        n = 8 if kind != "keep" else 4
        prof = [(w, base), (w, base + h * .62), (w * 1.12, base + h * .63), (w * 1.12, base + h * .66), (w * .86, base + h * .67), (w * .86, base + h * .97), (w * 1.05, base + h)]
        o = lathe("t", [(.02, base)] + prof + [(.02, base + h)], n, "stone", smooth=False)
        parts.append(o)
        tops = {"dome": [(w * .95 * math.cos(a), base + h + w * 1.25 * math.sin(a)) for a in [math.pi / 2 * k / 7 for k in range(8)]],
                "spire": [(w * 1.0, base + h), (w * .5, base + h + w * 1.6), (w * .12, base + h + w * 4.4), (.02, base + h + w * 5.2)],
                "onion": [(w * .8, base + h), (w * 1.15, base + h + w * .6), (w * .95, base + h + w * 1.3), (w * .3, base + h + w * 2.1), (w * .08, base + h + w * 3.2), (.02, base + h + w * 3.6)],
                "keep": [(w * 1.2, base + h), (w * 1.2, base + h + w * .3), (.02, base + h + w * 1.1)]}[kind]
        o2 = lathe("c", tops, 20 if kind != "keep" else 4, "copper")
        parts.extend([o2])
        if kind == "dome":
            o3 = lathe("f", [(w * .12, base + h + w * 1.2), (w * .16, base + h + w * 1.5), (.02, base + h + w * 2.3)], 8, "gold")
            parts.append(o3)
        for q in parts[-(3 if kind == "dome" else 2):]:
            q.data.transform(Matrix.Translation((x, y, 0)))
        for k in range(n):                                      # tall windows
            t = TAU * (k + .5) / n
            rad = w * math.cos(math.pi / n)
            for z0, z1 in ((.12, .30), (.36, .55), (.72, .92)):
                rr = rad * (.86 if z0 > .6 else 1) + .05
                ww = w * .17
                parts.append(mesh("w", [(x + rr * math.cos(t) - s * ww * math.sin(t), y + rr * math.sin(t) + s * ww * math.cos(t), base + h * z) for s in (-1, 1) for z in (z0, z1)],
                                  [(0, 2, 3, 1)], "window"))
    parts.append(lathe("plate", [(.02, 0), (98, 0), (99, 1.5), (99, 4), (96, 4), (96, 1), (.02, 1)], 8, "stone", smooth=False))
    parts.append(lathe("tier", [(60, 0), (58, 14), (59, 15), (55, 15), (.02, 15)], 16, "stone", smooth=False))
    parts.append(lathe("drum", [(34, 15), (33, 44), (35, 45), (35, 48), (31, 48), (30, 62), (32, 63), (32, 65)], 48, "stone", smooth=False))
    for i in range(24):
        t = TAU * i / 24
        q = lathe("c", [(1.5, 15), (1.1, 17), (1.0, 41), (1.6, 44)], 8, "stone")
        q.data.transform(Matrix.Translation((36.5 * math.cos(t), 36.5 * math.sin(t), 0)))
        parts.append(q)
        u = TAU * (i + .5) / 24
        parts.append(mesh("w", [(33.9 * math.cos(u) - s * 2.3 * math.sin(u), 33.9 * math.sin(u) + s * 2.3 * math.cos(u), z) for s in (-1, 1) for z in (20, 38)], [(0, 2, 3, 1)], "window"))
    parts.append(lathe("dome", [(31 * math.cos(a), 65 + 33 * math.sin(a)) for a in [math.pi / 2 * k / 20 for k in range(20)]], 96, "copper", push=lambda t, z, q: q * (1 + .022 * abs(math.sin(12 * t)))))
    parts.append(lathe("lantern", [(5, 96), (5, 106), (6, 107), (4, 111), (1.2, 115), (.4, 134), (.02, 135)], 16, "gold"))
    for i in range(8):
        t = TAU * i / 8 + TAU / 16
        tower(52 * math.cos(t), 52 * math.sin(t), 5.5, 44 + 12 * (i % 2), "onion" if i % 2 else "spire", 10)
    spots = []
    for _ in range(900):
        a, q = r.uniform(0, TAU), 98 * math.sqrt(r.uniform(.4, .86))
        x, y, w = q * math.cos(a), q * math.sin(a), r.uniform(2.6, 5.2)
        if all(math.hypot(x - X, y - Y) > w + W + 1.2 for X, Y, W in spots):
            spots.append((x, y, w))
            tower(x, y, w, r.uniform(9, 26) * (1.5 if r.random() < .16 else 1), r.choice(("dome", "keep", "keep", "spire", "dome", "onion")), .5)
    save(name, parts)


def causeway():
    """Forty metres of the great road: two tall arches on piers that run down into the cloud."""
    o = cube("road", 0, 40, -7, 7, -34, 0)
    for x in (10, 30):
        k = [(x + 8 * math.cos(math.pi * i / 20), -14 + 11 * math.sin(math.pi * i / 20)) for i in range(21)]
        line = [(x + 8, -40)] + k + [(x - 8, -40)]
        n = len(line)
        v = [(a, y, z) for y in (-9, 9) for a, z in line]
        cut(o, mesh("hole", v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]))
    parts = [o]
    for x in (0, 20):
        parts += [cube("pier", x - 2.4, x + 2.4, -8.2, 8.2, -420, -15), cube("cap", x - 3, x + 3, -8.8, 8.8, -16.5, -14.5)]
    for s in (-1, 1):
        parts += [cube("wall", 0, 40, s * 6.2, s * 7.4, 0, 1.2), cube("band", 0, 40, s * 6.9, s * 7.7, -1.6, -.8)]
        for x in (0, 20):
            parts.append(cube("post", x - .9, x + .9, s * 6, s * 7.8, 0, 3.2))
            q = lathe("ball", [(.02, 0), (.5, .1), (.8, .8), (.5, 1.5), (.02, 1.7)], 12, "gold")
            q.data.transform(Matrix.Translation((x, s * 6.9, 3.2)))
            parts.append(q)
    save("Causeway", parts)


def airship():
    L = 46
    body = lathe("hull", [(max(.02, 10.5 * (math.sin(math.pi * k / 40) ** .62)), -L + 2 * L * k / 40) for k in range(41)], 48, "canvas", push=lambda t, z, r: r * (1 + .02 * abs(math.sin(8 * t))))
    parts = [body]
    for k in (.12, .28, .5, .72, .88):
        z, r = -L + 2 * L * k, 10.5 * math.sin(math.pi * k) ** .62
        parts.append(lathe("hoop", [(r - .1, z - .5), (r + .35, z - .4), (r + .35, z + .4), (r - .1, z + .5)], 48, "gold"))
    parts.append(lathe("nose", [(.02, L + 4), (.4, L + 1), (2.2, L - .8), (3.4, L - 2)], 24, "gold"))
    for i in range(4):
        t = TAU * i / 4 + TAU / 8
        v = [(7 * c, d, z) for c, z in ((.6, -L + 18), (2.4, -L + 4), (2.5, -L - 7), (.5, -L + 2)) for d in (-.2, .2)]
        q = mesh("fin", v, [(0, 2, 4, 6), (1, 7, 5, 3), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6), (6, 7, 1, 0)], "red")
        q.data.transform(Matrix.Rotation(t, 4, "Z"))
        parts.append(q)
    for o in parts:
        o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
    parts += [cube("car", -13, 13, -2.4, 2.4, -17, -13, "wood"), cube("deck", -14.5, 14.5, -3, 3, -13.2, -12.7, "gold"), cube("keel", -11, 11, -1.4, 1.4, -18, -17, "gold")]
    for x in range(-11, 12, 4):
        for s in (-1, 1):
            parts += [cube("win", x - .9, x + .9, s * 2.4, s * 2.46, -15.8, -14, "window"), cube("stay", x - .08, x + .08, s * 2.6, s * 2.8, -13, -8, "iron")]
    save("Airship", parts)




PIECES = {"bell": bell, "clapper": clapper, "pylon": pylon, "crown": crown, "armil": armil, "link": link, "emblems": emblems, "star": star, "stump": stump,
          "tree": tree, "vault": vault, "ice": ice, "citya": lambda: city(7, "CityA"), "cityb": lambda: city(23, "CityB"), "causeway": causeway, "airship": airship}
bpy.ops.wm.read_factory_settings(use_empty=True)
for key, make in PIECES.items():
    if not ONLY or key in ONLY:
        make()
print("WB DONE")
