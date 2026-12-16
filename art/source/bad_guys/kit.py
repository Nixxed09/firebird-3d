"""Modelling and posing helpers for the Hollow family.

Metres, Z up, characters face -Y (the same convention as the rest of the art kit).
Everything goes into one mesh per character:
  - armour plates are rigid: each belongs to one bone;
  - sinew tubes are weighted smoothly between bones, so joints bend instead of splitting.
Vertex colour carries what the material needs: R = open air (ambient occlusion),
G = chipped edge, B = a random value per plate so no two plates are the same grey.
"""
import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector, Euler, Quaternion

SLOTS = ['Stone', 'Sinew', 'Trim', 'Glow']


def V(*p):
    return Vector(p)


class Body:
    def __init__(self, name, bones):
        """bones: list of (name, head, tail, parent)"""
        self.name = name
        self.bones = [(n, Vector(h), Vector(t), p) for n, h, t, p in bones]
        self.rest = {n: (Vector(h), Vector(t)) for n, h, t, p in bones}
        self.parent = {n: p for n, h, t, p in bones}
        self.verts, self.faces, self.weights = [], [], []
        self.rng = random.Random(name)

    # ------------------------------------------------------------ raw geometry
    def _add(self, bm, weight_of, mat, smooth, edge_faces=(), uv=1.0):
        base = len(self.verts)
        tone = self.rng.random()
        bm.verts.ensure_lookup_table()
        bm.verts.index_update()
        for v in bm.verts:
            self.verts.append(v.co.copy())
            self.weights.append(weight_of(v.co))
        edge_faces = set(edge_faces)
        for f in bm.faces:
            self.faces.append(([base + v.index for v in f.verts], SLOTS.index(mat), smooth,
                               1.0 if f in edge_faces else 0.0, tone, uv))
        bm.free()

    def solid(self, bone, points, faces, mat='Stone', bevel=.008, segs=1, smooth=False):
        """A closed polyhedron with worn, bevelled edges, fixed to one bone."""
        bm = bmesh.new()
        vs = [bm.verts.new(p) for p in points]
        for f in faces:
            try:
                bm.faces.new([vs[i] for i in f])
            except ValueError:
                pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.faces and bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        worn = []
        if bevel:
            sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(34 if mat == 'Stone' else 24)]
            worn = bmesh.ops.bevel(bm, geom=sharp, offset=bevel, offset_type='OFFSET', segments=segs,
                                   affect='EDGES', clamp_overlap=True, profile=.6)['faces']
        self._add(bm, lambda co: {bone: 1.0}, mat, smooth, worn)

    def hull(self, bone, points, mat='Stone', bevel=.008):
        """The convex shell round a handful of points: horns, claws, wedges, masks."""
        bm = bmesh.new()
        for p in points:
            bm.verts.new(p)
        r = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.delete(bm, geom=[g for g in r['geom_interior'] if isinstance(g, bmesh.types.BMVert)], context='VERTS')
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(2), verts=bm.verts[:], edges=bm.edges[:])
        bm.verts.index_update()
        pts = [v.co.copy() for v in bm.verts]
        fs = [[v.index for v in f.verts] for f in bm.faces]
        bm.free()
        self.solid(bone, pts, fs, mat, bevel)

    def shell(self, bone, a, b, out, span, radii, thick=.028, chev=(0, 0), flat=1.0, ridge=.10,
              cols=6, mat='Stone', bevel=.007, rough=.004, trim=0, skew=0.0):
        """A curved armour plate wrapped round the line a-b.

        out    the way the middle of the plate faces
        span   how far it wraps, in degrees
        radii  [(t, radius), ...] along the line
        chev   how far the middle of each end is pulled past the ends (a point, or a notch if negative)
        flat   < 1 squashes the wrap sideways
        ridge  a raised keel down the middle
        trim   adds a gold lip of this height at the b end
        """
        a, b, out = Vector(a), Vector(b), Vector(out)
        u = (b - a)
        length = u.length
        u.normalize()
        n = (out - u * out.dot(u)).normalized()
        v = u.cross(n)
        rows = len(radii)

        def grid(inner, extra=0.0):
            g = []
            for t, r in radii:
                row = []
                for c in range(cols + 1):
                    s = 2 * c / cols - 1
                    ang = math.radians(span / 2) * s
                    keel = 1 + ridge * (1 - abs(s)) ** 1.5
                    rr = (r * keel + extra) - (thick if inner else 0)
                    pull = chev[0] * (1 - abs(s)) * (1 - t) * -1 + chev[1] * (1 - abs(s)) * t
                    along = a + u * (length * t + pull + skew * s * length)
                    p = along + (n * math.cos(ang) + v * math.sin(ang) * flat) * rr
                    if rough and not inner:
                        p += Vector((self.rng.uniform(-1, 1), self.rng.uniform(-1, 1), self.rng.uniform(-1, 1))) * rough
                    row.append(p)
                g.append(row)
            return g

        outer, inner = grid(False), grid(True)
        worn = rough >= .003 and mat == 'Stone' and length > .09
        if worn:
            # knock the corners off: no two plates end the same way
            for r, r2 in ((0, 1), (-1, -2)):
                for c, c2 in ((0, 1), (-1, -2)):
                    k = self.rng.choice((.12, .25, .5, .62))
                    for g in (outer, inner):
                        g[r][c] = g[r][c].lerp(g[r2][c], k).lerp(g[r][c2], k * .35)
        if worn and cols >= 5 and span >= 84 and self.rng.random() < .62:
            # split by a crack that wanders across it, so the dark (or the light) shows through
            c0 = self.rng.randint(2, cols - 2)
            zig = [self.rng.uniform(-.42, .42) for _ in radii]
            zig = [z if abs(z) > .16 else .3 for z in zig]
            gap = .05
            def cut(g, sgn):
                return [row[c0].lerp(row[c0 + (1 if z + sgn * gap > 0 else -1)], abs(z + sgn * gap)) for row, z in zip(g, zig)]
            sides = []
            for sgn, take in ((-1, lambda row, e: row[:c0] + [e]), (1, lambda row, e: [e] + row[c0 + 1:])):
                go, gi = [take(r, e) for r, e in zip(outer, cut(outer, sgn))], [take(r, e) for r, e in zip(inner, cut(inner, sgn))]
                sink = n * self.rng.uniform(-.010, .002)
                sides.append(([[q + sink for q in r] for r in go], [[q + sink for q in r] for r in gi]))
            for go, gi in sides:
                self._plate(bone, go, gi, mat, bevel)
        else:
            self._plate(bone, outer, inner, mat, bevel)
        if trim:
            # a gold lip that follows the plate's lower edge
            lo, hi = outer[-1], outer[-2]
            io, ih = inner[-1], inner[-2]
            lip_o, lip_i = [], []
            for k, f in ((0, 1 - trim), (1, 1.0)):
                lip_o.append([hi[c].lerp(lo[c], f if k == 0 else 1.03) + (lo[c] - io[c]).normalized() * .006 for c in range(cols + 1)])
                lip_i.append([ih[c].lerp(io[c], f if k == 0 else 1.03) for c in range(cols + 1)])
            self._plate(bone, lip_o, lip_i, 'Trim', .003)

    def _plate(self, bone, outer, inner, mat, bevel):
        rows, cols = len(outer), len(outer[0])
        pts = [p for row in outer for p in row] + [p for row in inner for p in row]
        n = rows * cols
        o = lambda r, c: r * cols + c
        i = lambda r, c: n + r * cols + c
        f = []
        for r in range(rows - 1):
            for c in range(cols - 1):
                f.append((o(r, c), o(r, c + 1), o(r + 1, c + 1), o(r + 1, c)))
                f.append((i(r, c), i(r + 1, c), i(r + 1, c + 1), i(r, c + 1)))
        for c in range(cols - 1):
            f.append((o(0, c), i(0, c), i(0, c + 1), o(0, c + 1)))
            f.append((o(rows - 1, c), o(rows - 1, c + 1), i(rows - 1, c + 1), i(rows - 1, c)))
        for r in range(rows - 1):
            f.append((o(r, 0), o(r + 1, 0), i(r + 1, 0), i(r, 0)))
            f.append((o(r, cols - 1), i(r, cols - 1), i(r + 1, cols - 1), o(r + 1, cols - 1)))
        self.solid(bone, pts, f, mat, bevel)

    def tube(self, points, radii, bones, mat='Sinew', sides=10, ribs=0, rib_depth=.12, squash=1.0):
        """A tapered sinew along points. bones: one name, or a name per point (blended between)."""
        pts = [Vector(p) for p in points]
        if isinstance(bones, str):
            bones = [bones] * len(pts)
        steps = 5 if ribs else 3
        path = []
        for k in range(len(pts) - 1):
            for j in range(steps):
                t = j / steps
                path.append((pts[k].lerp(pts[k + 1], t), radii[k] * (1 - t) + radii[k + 1] * t, k, t))
        path.append((pts[-1], radii[-1], len(pts) - 2, 1.0))
        bm = bmesh.new()
        rings, info = [], {}
        ref = Vector((1, 0, 0))
        for idx, (p, r, k, t) in enumerate(path):
            d = (path[min(idx + 1, len(path) - 1)][0] - path[max(idx - 1, 0)][0]).normalized()
            side = (ref - d * ref.dot(d))
            side = side.normalized() if side.length > .05 else Vector((0, 1, 0))
            up = d.cross(side)
            rr = r * (1 + (rib_depth if ribs and idx % 2 else 0))
            ring = []
            for s in range(sides):
                a = s * math.tau / sides
                # strands: the tube is a bundle, not a pipe
                st = 1 + .07 * math.cos(a * (sides // 2))
                vert = bm.verts.new(p + (side * math.cos(a) + up * math.sin(a) * squash) * rr * st)
                ring.append(vert)
                w = t * t * (3 - 2 * t)
                wd = {bones[k]: 1 - w}
                wd[bones[k + 1]] = wd.get(bones[k + 1], 0) + w
                info[tuple(round(x, 5) for x in vert.co)] = wd
            rings.append(ring)
        for r0, r1 in zip(rings, rings[1:]):
            for s in range(sides):
                bm.faces.new((r0[s], r0[(s + 1) % sides], r1[(s + 1) % sides], r1[s]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        first = {bones[0]: 1.0}
        self._add(bm, lambda co: info.get(tuple(round(x, 5) for x in co), first), mat, True)

    def ball(self, bone, at, r, mat='Sinew', sub=2, scale=(1, 1, 1)):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
        for v in bm.verts:
            v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2])) + Vector(at)
        self._add(bm, lambda co: {bone: 1.0}, mat, True)

    def band(self, bone, a, b, radius, width, mat='Trim', sides=14, thick=.018, rivets=0):
        """A metal ring round the line a-b, centred on a."""
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        side = d.orthogonal().normalized()
        up = d.cross(side)
        pts, f = [], []
        prof = [(radius, -width / 2), (radius + thick, -width / 2), (radius + thick, width / 2), (radius, width / 2)]
        for s in range(sides):
            ang = s * math.tau / sides
            rad = side * math.cos(ang) + up * math.sin(ang)
            for r, z in prof:
                pts.append(a + rad * r + d * z)
        for s in range(sides):
            for j in range(4):
                p, q = 4 * s + j, 4 * s + (j + 1) % 4
                w = 4 * sides
                f.append((p, q, (q + 4) % w, (p + 4) % w))
        self.solid(bone, pts, f, mat, .003)
        for k in range(rivets):
            ang = k * math.tau / rivets
            rad = side * math.cos(ang) + up * math.sin(ang)
            self.ball(bone, a + rad * (radius + thick), .011, mat, 1)

    def spike(self, bone, base, tip, width, depth=None, side=(1, 0, 0), mat='Stone', bevel=.004, bend=(0, 0, 0)):
        """A horn, claw or blade: a four-sided taper, optionally bent in the middle."""
        base, tip, side = Vector(base), Vector(tip), Vector(side)
        d = (tip - base).normalized()
        side = (side - d * side.dot(d)).normalized()
        up = d.cross(side)
        depth = depth or width
        mid = base.lerp(tip, .5) + Vector(bend)
        pts = []
        for c, k in ((base, 1.0), (mid, .68)):
            for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                pts.append(c + side * x * width / 2 * k + up * y * depth / 2 * k)
        pts.append(tip)
        f = [(3, 2, 1, 0)]
        for s in range(4):
            q = (s + 1) % 4
            f += [(s, q, q + 4, s + 4), (s + 4, q + 4, 8)]
        self.solid(bone, pts, f, mat, bevel)

    def mirrored(self, fn):
        """Call fn(side, tag) for the left and the right."""
        for s, tag in ((-1, 'L'), (1, 'R')):
            fn(s, tag)

    # ------------------------------------------------------------ into Blender
    def build(self, materials):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(v) for v in self.verts], [], [f[0] for f in self.faces])
        for m in materials:
            me.materials.append(m)
        me.uv_layers.new(name='UVMap')
        me.color_attributes.new('Mask', 'FLOAT_COLOR', 'CORNER')
        # fetch both again: adding a layer moves the others, and writes to the old handle are lost
        uv, col = me.uv_layers['UVMap'], me.color_attributes['Mask']
        for p, (_, mat, smooth, edge, tone, scale) in zip(me.polygons, self.faces):
            p.material_index = mat
            p.use_smooth = smooth
            n = p.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                q = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
                uv.data[li].uv = ((q[0] + tone * 3.1) * 1.35, (q[1] + tone * 1.7) * 1.35)
                col.data[li].color = (1.0, edge, tone, 1.0)
        me.validate(clean_customdata=False)
        obj = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(obj)
        for n in self.rest:
            obj.vertex_groups.new(name=n)
        for i, w in enumerate(self.weights):
            tot = sum(w.values()) or 1
            for n, x in w.items():
                if x > .001:
                    obj.vertex_groups[n].add([i], x / tot, 'REPLACE')
        arm = bpy.data.armatures.new(self.name + '_Skeleton')
        rig = bpy.data.objects.new(self.name + '_Rig', arm)
        bpy.context.scene.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        rig.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        for n, h, t, p in self.bones:
            b = arm.edit_bones.new(n)
            b.head, b.tail = h, t
            if p:
                b.parent = arm.edit_bones[p]
        bpy.ops.object.mode_set(mode='OBJECT')
        mod = obj.modifiers.new('Skin', 'ARMATURE')
        mod.object = rig
        obj.parent = rig
        self.obj, self.rig = obj, rig
        return obj, rig

    def bake_open_air(self):
        """Bake ambient occlusion into the red channel, so gaps between plates go dark."""
        sc = bpy.context.scene
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = 48
        me = self.obj.data
        keep = [tuple(c.color) for c in me.color_attributes['Mask'].data]
        ao = me.color_attributes.new('AO', 'FLOAT_COLOR', 'CORNER')
        me.color_attributes.active_color = ao
        me.color_attributes.render_color_index = me.color_attributes.find('AO')
        bpy.ops.object.select_all(action='DESELECT')
        self.obj.select_set(True)
        bpy.context.view_layer.objects.active = self.obj
        if not sc.world:
            sc.world = bpy.data.worlds.new('AO')
        sc.world.light_settings.distance = .35
        bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
        vals = [c.color[0] for c in me.color_attributes['AO'].data]
        me.color_attributes.remove(me.color_attributes['AO'])
        mask = me.color_attributes['Mask']
        for c, k, a in zip(mask.data, keep, vals):
            c.color = (min(1, a), k[1], k[2], 1)
        me.color_attributes.active_color = mask
        me.color_attributes.render_color_index = 0


# ---------------------------------------------------------------- posing
def rot(x=0, y=0, z=0):
    """Degrees. x: nod forward (+) for a character facing -Y. y: lean to its left. z: turn to its left."""
    return Euler((math.radians(x), math.radians(y), math.radians(z)), 'XYZ').to_matrix()


def two_bone(root, target, l1, l2, pole):
    """Where the middle joint goes so the end reaches the target (or as near as it can)."""
    d = target - root
    dist = max(.02, min(d.length, (l1 + l2) * .999))
    d = d.normalized() if d.length > 1e-6 else Vector((0, 0, -1))
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(0, l1 * l1 - a * a))
    p = (pole - d * pole.dot(d))
    p = p.normalized() if p.length > 1e-6 else Vector((0, -1, 0))
    return root + d * a + p * h, root + d * dist


class Poser:
    """Turns a description of a pose into bone transforms, with feet and hands placed by target."""

    def __init__(self, body, limbs):
        """limbs: {tag: (upper, lower, end, pole)}"""
        self.b, self.limbs = body, limbs
        self.restm = {}
        for n, h, t, p in body.bones:
            self.restm[n] = body.rig.data.bones[n].matrix_local.copy()
        self.in_limb = {n for l in limbs.values() for n in l[:3]}

    def apply(self, spec):
        """spec: 'move': Vector for the pelvis; '<bone>': 3x3 turn relative to its parent;
        'goal:<tag>': (position, 3x3 turn of the end); 'pole:<tag>': Vector."""
        b = self.b
        R, H = {}, {}
        for n, h, t, p in b.bones:
            if n in self.in_limb:
                continue
            r = spec.get(n, Matrix.Identity(3))
            if p:
                R[n] = R[p] @ r
                H[n] = H[p] + R[p] @ (h - b.rest[p][0])
            else:
                R[n], H[n] = r, h.copy()
            if n == 'pelvis':
                H[n] = H[n] + spec.get('move', Vector())
        for tag, (up, lo, end, pole) in self.limbs.items():
            par = b.parent[up]
            h0, h1, h2 = b.rest[up][0], b.rest[lo][0], b.rest[end][0]
            root = H[par] + R[par] @ (h0 - b.rest[par][0])
            goal, turn = spec[('goal:' + tag)]
            pv = spec.get('pole:' + tag, R[par] @ Vector(pole))
            mid, tip = two_bone(root, goal, (h1 - h0).length, (h2 - h1).length, pv)

            def swing(old, new, hint_old, hint_new):
                # a full turn, not just the shortest swing: the plate on the limb keeps facing the pole side
                def frame(d, k):
                    d = d.normalized()
                    s = d.cross(k)
                    s = s.normalized() if s.length > 1e-4 else d.orthogonal().normalized()
                    return Matrix((d, s, d.cross(s))).transposed()
                return frame(new, hint_new) @ frame(old, hint_old).transposed()
            rest_pole = Vector(pole)
            R[up] = swing(h1 - h0, mid - root, rest_pole, pv)
            R[lo] = swing(h2 - h1, tip - mid, rest_pole, pv)
            H[up], H[lo], H[end] = root, mid, tip
            R[end] = turn if turn is not None else R[lo]
        pose = {}
        for n, h, t, p in b.bones:
            m = R[n].to_4x4()
            pose[n] = Matrix.Translation(H[n]) @ m @ Matrix.Translation(-h) @ self.restm[n]
        for n, h, t, p in b.bones:
            pb = b.rig.pose.bones[n]
            if p:
                local = self.restm[p].inverted() @ self.restm[n]
                basis = (pose[p] @ local).inverted() @ pose[n]
            else:
                basis = self.restm[n].inverted() @ pose[n]
            pb.rotation_mode = 'QUATERNION'
            loc, q, _ = basis.decompose()
            last = getattr(self, '_q', {}).get(n)
            if last and last.dot(q) < 0:
                q.negate()
            self.__dict__.setdefault('_q', {})[n] = q.copy()
            pb.location, pb.rotation_quaternion = loc, q

    def clip(self, name, frames, fn):
        rig = self.b.rig
        rig.animation_data_create()
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        rig.animation_data.action = act
        self._q = {}
        for f in range(frames + 1):
            self.apply(fn(f / frames))
            for pb in rig.pose.bones:
                pb.keyframe_insert('rotation_quaternion', frame=f, group=pb.name)
                pb.keyframe_insert('location', frame=f, group=pb.name)
        track = rig.animation_data.nla_tracks.new()
        track.name = name
        track.strips.new(name, 0, act)
        track.mute = True
        rig.animation_data.action = None
        return act


def smooth(t, a=0.0, b=1.0):
    t = max(0, min(1, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def keys(t, pts):
    """Eased value through [(time, value), ...]; values are numbers or Vectors."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            k = smooth((t - t0) / (t1 - t0))
            return v0 * (1 - k) + v1 * k
    return pts[-1][1]


def step(phase, stride, lift, stance=.5):
    """A foot over one cycle: (how far along the stride, how high, how much it pitches)."""
    p = phase % 1.0
    if p < stance:
        k = p / stance
        return stride * (.5 - k), 0.0, 0.0
    k = (p - stance) / (1 - stance)
    e = k * k * (3 - 2 * k)
    return stride * (e - .5), lift * math.sin(math.pi * k) ** .85, math.sin(math.pi * 2 * k)
