"""The Hollow Hound: four legs, a wedge of a head that splits into jaws, blades down the spine."""
import math
from mathutils import Matrix, Vector
from kit import Body, Poser, V, rot, smooth, step

J = dict(pelvis=(0, .46, .74), spine=(0, .22, .80), chest=(0, -.10, .80), neck=(0, -.40, .86), head=(0, -.60, .90),
         f1=(.175, -.28, .74), f2=(.225, -.16, .42), f3=(.215, -.27, .12), ft=(.22, -.40, .03),
         h1=(.150, .47, .70), h2=(.205, .30, .42), h3=(.195, .58, .20), ht=(.205, .42, .03))


def hound():
    P = {k: Vector(v) for k, v in J.items()}
    bones = [('root', (0, 0, 0), (0, 0, .2), None),
             ('pelvis', J['pelvis'], J['spine'], 'root'),
             ('spine', J['spine'], J['chest'], 'pelvis'),
             ('chest', J['chest'], J['neck'], 'spine'),
             ('neck', J['neck'], J['head'], 'chest'),
             ('head', J['head'], (0, -.86, .86), 'neck'),
             ('jaw', (0, -.62, .83), (0, -.84, .78), 'head'),
             ('tail', (0, .56, .74), (0, .80, .66), 'pelvis'),
             ('tail2', (0, .80, .66), (0, 1.05, .70), 'tail')]
    for s, t in ((-1, 'L'), (1, 'R')):
        m = lambda k: (J[k][0] * s, J[k][1], J[k][2])
        bones += [('fore_upper.' + t, m('f1'), m('f2'), 'chest'),
                  ('fore_lower.' + t, m('f2'), m('f3'), 'fore_upper.' + t),
                  ('fore_foot.' + t, m('f3'), m('ft'), 'fore_lower.' + t),
                  ('hind_upper.' + t, m('h1'), m('h2'), 'pelvis'),
                  ('hind_lower.' + t, m('h2'), m('h3'), 'hind_upper.' + t),
                  ('hind_foot.' + t, m('h3'), m('ht'), 'hind_lower.' + t)]
    b = Body('SK_FB_HoundV2', bones)
    # body under the plates: deep chest, narrow waist
    b.tube([P['pelvis'] + V(0, .10, -.02), P['pelvis'], P['spine'], P['chest'].lerp(P['spine'], .35), P['chest'] + V(0, -.12, -.02), P['neck'], P['head']],
           [.07, .135, .115, .165, .185, .125, .085],
           ['pelvis', 'pelvis', 'spine', 'chest', 'chest', 'neck', 'head'], sides=14, ribs=1, rib_depth=.05)
    b.tube([V(0, .54, .75), V(0, .80, .66), V(0, 1.05, .70)], [.055, .034, .014], ['tail', 'tail2', 'tail2'], sides=8, ribs=1)
    for i in range(5):
        q = V(0, .60 + i * .095, .755 - .05 * math.sin(i / 4 * math.pi) - i * .012)
        b.spike('tail' if i < 2 else 'tail2', q, q + V(0, .075, .085 - i * .008), .035, .05)
    # the heart shows through the ribs on both sides
    b.ball('chest', P['chest'] + V(0, -.04, -.02), .155, 'Glow', 2, (1.08, 1.5, .85))
    for s, t in ((-1, 'L'), (1, 'R')):
        for i in range(5):
            c = V(0, -.25 + i * .085, .80)
            b.shell('chest' if i < 4 else 'spine', c + V(s * .02, 0, .145), c + V(s * .03, .05, -.155), (s, 0, .05), 20,
                    [(0, .13), (.5, .205 - abs(i - 1.5) * .010), (1, .135)], thick=.022, ridge=0, cols=2, bevel=.005)
        # shoulder and haunch
        sh = V(s * .165, -.27, .84)
        for i in (1, 0):
            b.shell('fore_upper.' + t, sh + V(0, .02, .13 - i * .02), sh + V(s * .035, .07, -.19 - i * .08), (s, -.15, .25), 165,
                    [(0, .07), (.4, .128 - i * .012), (1, .085)], thick=.03, chev=(.03, .05), ridge=.16, cols=7, trim=.12 if i == 0 else 0)
        hh = V(s * .13, .46, .77)
        b.shell('hind_upper.' + t, hh + V(0, .04, .10), V(s * .195, .31, .47), (s, .25, .2), 180,
                [(0, .075), (.4, .135), (1, .075)], thick=.028, chev=(.03, .04), ridge=.16, cols=7)
        b.shell('pelvis', P['pelvis'] + V(s * .04, .10, .03), P['spine'] + V(s * .05, .03, .0), (s * .6, 0, 1), 105,
                [(0, .10), (.5, .135), (1, .12)], thick=.024, cols=5)
    # spine blades, tallest over the shoulders: the thing you see coming
    blades = ((-.36, .985, .17), (-.23, 1.00, .235), (-.09, .99, .215), (.05, .965, .175), (.19, .935, .145), (.33, .905, .115), (.46, .875, .085))
    for i, (y, z, h) in enumerate(blades):
        bone = 'neck' if i == 0 else 'chest' if i < 4 else 'spine' if i < 5 else 'pelvis'
        base = V(0, y, z - .07)
        b.spike(bone, base, base + V(0, .13, h), .045, .115, bend=(0, -.015, .015))
        b.shell(bone, base + V(0, -.07, -.015), base + V(0, .085, -.02), (0, 0, 1), 130, [(0, .085), (.5, .10), (1, .08)],
                thick=.022, chev=(.02, .03), ridge=.18, cols=5)
    for s in (-1, 1):
        b.shell('neck', P['neck'] + V(s * .03, .07, .02), P['head'] + V(s * .03, .05, .0), (s, -.1, .4), 125,
                [(0, .135), (.5, .125), (1, .085)], thick=.024, chev=(.0, .05), cols=5)
    # head: a splitting wedge
    H = lambda x, y, z: P['head'] + V(x, y, z)
    b.hull('head', [H(-.085, .03, .075), H(.085, .03, .075), H(0, .06, .115), H(-.095, .02, -.01), H(.095, .02, -.01),
                    H(-.072, -.14, .052), H(.072, -.14, .052), H(0, -.13, .075), H(-.036, -.315, -.022), H(.036, -.315, -.022),
                    H(0, -.33, .004), H(-.062, -.15, -.028), H(.062, -.15, -.028)], bevel=.007)
    b.hull('head', [H(0, -.155, .080), H(-.082, -.02, .084), H(.082, -.02, .084), H(0, -.04, .118), H(-.080, -.07, .062), H(.080, -.07, .062)], mat='Trim', bevel=.004)
    for s in (-1, 1):
        b.hull('head', [H(s * x, y, z) for x, y, z in ((.074, -.135, .050), (.093, -.045, .062), (.092, -.045, .040), (.073, -.140, .034), (.06, -.09, .045))], mat='Glow', bevel=0)
        b.spike('head', H(s * .07, .03, .08), H(s * .135, .21, .165), .05, .035, bend=(s * .02, 0, .0))
        b.spike('head', H(s * .085, .01, .02), H(s * .165, .15, .02), .045, .03)
        for i in range(4):
            r = H(s * (.056 - i * .006), -.16 - i * .042, -.026)
            b.spike('head', r, r + V(0, -.006, -.050 + i * .006), .018, mat='Trim', bevel=0)
            q = H(s * (.044 - i * .005), -.145 - i * .042, -.062)
            b.spike('jaw', q, q + V(0, -.004, .042), .015, mat='Trim', bevel=0)
    b.hull('jaw', [H(-.07, .0, -.045), H(.07, .0, -.045), H(-.062, .0, -.105), H(.062, .0, -.105), H(-.046, -.17, -.058),
                   H(.046, -.17, -.058), H(-.024, -.285, -.062), H(.024, -.285, -.062), H(0, -.275, -.092), H(0, -.10, -.125)], bevel=.006)
    b.ball('head', H(0, -.06, -.035), .05, 'Glow', 1, (.9, 1.6, .5))
    for s, t in ((-1, 'L'), (1, 'R')):
        m = lambda k: V(J[k][0] * s, J[k][1], J[k][2])
        for pre, a, c, d, e, r in (('fore', 'f1', 'f2', 'f3', 'ft', 1.0), ('hind', 'h1', 'h2', 'h3', 'ht', 1.05)):
            up, lo, ft = pre + '_upper.' + t, pre + '_lower.' + t, pre + '_foot.' + t
            b.tube([m(a), m(a).lerp(m(c), .5), m(c), m(c).lerp(m(d), .4), m(d), m(e)],
                   [.085 * r, .070 * r, .050 * r, .052 * r, .034, .034], [up, up, lo, lo, ft, ft], ribs=1, rib_depth=.06)
            b.shell(lo, m(c).lerp(m(d), .02), m(c).lerp(m(d), .95), V(s * .4, -1, .1), 210, [(0, .062 * r), (.35, .074 * r), (1, .048 * r)],
                    thick=.02, chev=(.04, .0), ridge=.18, cols=6, trim=.08)
            back = 1 if pre == 'fore' else -1
            b.spike(lo, m(c) + V(0, .03 * back, 0), m(c) + V(s * .01, .13 * back, .06), .05, .045)
            paw = m(e)
            b.shell(ft, m(d) + V(0, .02, -.02), paw + V(0, -.01, .03), (0, -.5, 1), 200, [(0, .045), (.5, .060), (1, .062)], thick=.025, cols=5)
            for k in range(3):
                x = (k - 1) * .042
                q = paw + V(x, -.01, .012)
                b.shell(ft, q + V(0, .03, .0), q + V(x * .2, -.045, .0), (0, 0, 1), 210, [(0, .028), (1, .020)], thick=.014, cols=4, bevel=.003, rough=.001)
                b.spike(ft, q + V(x * .2, -.045, .006), q + V(x * .35, -.115, -.022), .022, mat='Trim', bevel=0)
    return b, J


def hound_clips(b, j):
    P = {k: Vector(v) for k, v in j.items()}
    limbs = {}
    for s, t in ((-1, 'L'), (1, 'R')):
        limbs['fore' + t] = ('fore_upper.' + t, 'fore_lower.' + t, 'fore_foot.' + t, (s * .15, 1, .1))
        limbs['hind' + t] = ('hind_upper.' + t, 'hind_lower.' + t, 'hind_foot.' + t, (s * .15, -1, .1))
    po = Poser(b, limbs)
    TRUNK = ('pelvis', 'spine', 'chest', 'neck', 'head', 'jaw', 'tail', 'tail2')

    def pose(move=V(0, 0, 0), feet=None, **k):
        spec = {n: k.get(n, Matrix.Identity(3)) for n in TRUNK}
        spec['move'] = move
        for s, t in ((-1, 'L'), (1, 'R')):
            for pre, d in (('fore', 'f3'), ('hind', 'h3')):
                off, pitch = (feet or {}).get(pre + t, (V(0, 0, 0), 0))
                spec['goal:' + pre + t] = (V(P[d].x * s, P[d].y, P[d].z) + off, rot(pitch))
        return spec
    A = 'A_Hound_'

    def gait(d, stride, lift, phases, stance, heave, flex, low):
        d = Vector(d)

        def f(t):
            a = math.tau * t
            feet = {}
            for n, off in phases.items():
                along, up, pt = step(t + off, stride, lift, stance)
                feet[n] = (d * along + V(0, 0, up), pt * 30 * (-d.y))
            w, c = math.sin(a), math.cos(a)
            return pose(V(0, 0, -low + heave * math.sin(a + .6)), feet, pelvis=rot(flex * w), spine=rot(-flex * .9 * w), chest=rot(-flex * .5 * w),
                        neck=rot(6 + flex * .6 * w), head=rot(-6 + flex * .35 * w), jaw=rot(-6 - 4 * c), tail=rot(flex * .9 * c, 0, 10 * w),
                        tail2=rot(flex * c, 0, 16 * math.sin(a - .8)))
        return f
    trot = {'foreL': 0, 'hindR': .04, 'foreR': .5, 'hindL': .54}
    gallop = {'hindL': 0, 'hindR': .10, 'foreL': .48, 'foreR': .60}

    def idle(t):
        a = math.tau * t
        return pose(V(0, 0, -.05 + .006 * math.sin(a)), chest=rot(1.5 * math.sin(a)), neck=rot(14), head=rot(-10 + 2 * math.sin(a), 0, 9 * math.sin(a)),
                    jaw=rot(-3 - 3 * math.sin(2 * a)), tail=rot(0, 0, 12 * math.sin(a)), tail2=rot(0, 0, 18 * math.sin(a - .7)))
    po.clip(A + 'Idle', 60, idle)
    po.clip(A + 'Fwd', 20, gait((0, -1, 0), .86, .17, gallop, .36, .045, 11, .06))
    po.clip(A + 'Back', 24, gait((0, 1, 0), .42, .09, trot, .5, .012, 2, .09))
    po.clip(A + 'Left', 24, gait((1, 0, 0), .34, .09, trot, .5, .012, 2, .09))
    po.clip(A + 'Right', 24, gait((-1, 0, 0), .34, .09, trot, .5, .012, 2, .09))

    def crouch(t):    # the tell: belly down, haunches up, jaws opening
        k, q = smooth(t, 0, .6), math.sin(t * 70) * .006 * smooth(t, .4, 1)
        fore, hind = (V(0, -.14 * k, 0), 0), (V(0, .05 * k, 0), 0)
        return pose(V(q, .13 * k, -.20 * k), {'foreL': fore, 'foreR': fore, 'hindL': hind, 'hindR': hind},
                    pelvis=rot(10 * k), spine=rot(-2 * k), chest=rot(4 * k), neck=rot(-4 * k), head=rot(-12 * k), jaw=rot(34 * k),
                    tail=rot(-26 * k), tail2=rot(-18 * k, 0, 14 * math.sin(t * 24)))
    po.clip(A + 'Windup', 18, crouch)

    def lunge(t):
        k = smooth(t, 0, .25)
        return pose(V(0, -.08 * k, .02), {'foreL': (V(0, -.34 * k, .30 * k), -40 * k), 'foreR': (V(0, -.30 * k, .33 * k), -40 * k),
                                          'hindL': (V(0, .34 * k, .12 * k), 50 * k), 'hindR': (V(0, .30 * k, .15 * k), 50 * k)},
                    pelvis=rot(-7 * k), chest=rot(-4 * k), neck=rot(-6 * k), head=rot(-8 * k), jaw=rot(34 - 30 * smooth(t, .6, .85)), tail=rot(12 * k), tail2=rot(10 * k))
    po.clip(A + 'Throw', 14, lunge)

    def cracked(t):   # skidded onto its chest, ribs heaving
        a = math.tau * t
        return pose(V(.03, 0, -.30 + .014 * math.sin(2 * a)), {'foreL': (V(-.12, -.22, 0), 0), 'foreR': (V(.16, -.10, 0), 0), 'hindL': (V(-.10, -.04, 0), 0), 'hindR': (V(.10, .16, 0), 0)},
                    pelvis=rot(6, 10, 0), chest=rot(4 + 2 * math.sin(2 * a), 4, 8), neck=rot(16, 0, 10), head=rot(10 + 5 * math.sin(a), 10, 0),
                    jaw=rot(20 + 8 * math.sin(2 * a)), tail=rot(20), tail2=rot(14))
    po.clip(A + 'Cracked', 40, cracked)

    def release(t):
        k = smooth(t)
        f = {n: (V(0, (-.1 if n[0] == 'f' else .1) * k, .26 * k), 30 * k) for n in ('foreL', 'foreR', 'hindL', 'hindR')}
        return pose(V(0, 0, -.22 * (1 - k) + .30 * k), f, pelvis=rot(-6 * k), chest=rot(-12 * k), neck=rot(-20 * k), head=rot(-24 * k), jaw=rot(20 * k), tail=rot(-20 * k), tail2=rot(-20 * k))
    po.clip(A + 'Release', 24, release)

    def fall(t):
        k = smooth(t, 0, .8)
        return pose(V(.10 * k, 0, -.46 * k), {'foreL': (V(-.2 * k, -.1 * k, 0), 0), 'foreR': (V(.1 * k, .1 * k, 0), 0), 'hindL': (V(-.2 * k, 0, 0), 0), 'hindR': (V(.1 * k, .1 * k, 0), 0)},
                    pelvis=rot(0, 34 * k, 0), chest=rot(6 * k, 14 * k, 0), neck=rot(24 * k, 0, 14 * k), head=rot(16 * k, 20 * k, 0), jaw=rot(18 * k), tail=rot(24 * k), tail2=rot(10 * k))
    po.clip(A + 'Fall', 16, fall)
    po.clip(A + 'Brace', 60, idle)
