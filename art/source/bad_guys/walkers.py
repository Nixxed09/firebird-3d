"""The two-legged Hollows: the Husk (the common Hollow), the Risen (Horde mode), the
Bellkeeper and the Forge Titan. One skeleton layout, four very different silhouettes.

The look to hit is art/concepts/firebird-art-direction-v01.png: a hunched giant of cracked
stone plates over dark sinew, pointed mask with one burning slit, heart glowing in a split chest.
"""
import math
from mathutils import Vector
from kit import Body, V

SIDES = ((-1, 'L'), (1, 'R'))


def skeleton(j):
    b = [('root', (0, 0, 0), (0, 0, .2), None),
         ('pelvis', j['pelvis'], j['spine'], 'root'),
         ('spine', j['spine'], j['chest'], 'pelvis'),
         ('chest', j['chest'], j['neck'], 'spine'),
         ('neck', j['neck'], j['head'], 'chest'),
         ('head', j['head'], tuple(Vector(j['head']) + Vector((0, -.05, .25))), 'neck')]
    for s, t in SIDES:
        m = lambda p: (p[0] * s, p[1], p[2])
        tip = tuple(Vector(j['wrist']) + (Vector(j['wrist']) - Vector(j['elbow'])).normalized() * .2)
        b += [('upper_arm.' + t, m(j['shoulder']), m(j['elbow']), 'chest'),
              ('forearm.' + t, m(j['elbow']), m(j['wrist']), 'upper_arm.' + t),
              ('hand.' + t, m(j['wrist']), m(tip), 'forearm.' + t),
              ('thigh.' + t, m(j['hip']), m(j['knee']), 'pelvis'),
              ('shin.' + t, m(j['knee']), m(j['ankle']), 'thigh.' + t),
              ('foot.' + t, m(j['ankle']), m(j['toe']), 'shin.' + t)]
    return b


def sinew(b, j, k=1.0):
    """The dark body under the plates. k = how thick."""
    P = {n: Vector(p) for n, p in j.items()}
    b.tube([P['pelvis'] + V(0, 0, -.10), P['pelvis'] + V(0, 0, .03), P['spine'], P['chest'], P['neck'].lerp(P['chest'], .35), P['neck'], P['head']],
           [.10 * k, .15 * k, .125 * k, .165 * k, .18 * k, .085 * k, .07 * k],
           ['pelvis', 'pelvis', 'spine', 'chest', 'chest', 'neck', 'head'], sides=14, ribs=1, rib_depth=.05)
    for s, t in SIDES:
        m = lambda p: V(p[0] * s, p[1], p[2])
        sh, el, wr = m(j['shoulder']), m(j['elbow']), m(j['wrist'])
        hp, kn, an, to = m(j['hip']), m(j['knee']), m(j['ankle']), m(j['toe'])
        ua, fa, th, sn, ft = 'upper_arm.' + t, 'forearm.' + t, 'thigh.' + t, 'shin.' + t, 'foot.' + t
        b.tube([P['chest'].lerp(P['neck'], .55) + V(s * .08, 0, 0), sh, sh.lerp(el, .45), el, el.lerp(wr, .35), wr],
               [.12 * k, .105 * k, .078 * k, .058 * k, .076 * k, .045 * k], ['chest', ua, ua, fa, fa, 'hand.' + t], ribs=1, rib_depth=.06)
        b.tube([P['pelvis'] + V(s * .05, 0, -.02), hp, hp.lerp(kn, .45), kn, kn.lerp(an, .35), an, an.lerp(to, .55)],
               [.10 * k, .115 * k, .095 * k, .066 * k, .078 * k, .048 * k, .05 * k], ['pelvis', th, th, sn, sn, ft, ft], ribs=1, rib_depth=.06)
        # tendons from chest to hip: the gaps show rope, not a pipe
        b.tube([P['chest'] + V(s * .12, -.03, .02), P['spine'] + V(s * .10, -.05, 0), P['pelvis'] + V(s * .09, -.06, -.02)],
               [.035 * k, .026 * k, .034 * k], ['chest', 'spine', 'pelvis'], sides=8)


def hand(b, t, s, wr, d, out, size=1.0, claws=False):
    """A big four-fingered stone hand at the wrist, pointing along d, knuckles facing out."""
    h = 'hand.' + t
    d, out = Vector(d).normalized(), Vector(out).normalized()
    side = d.cross(out).normalized()
    palm = Vector(wr) + d * .075 * size
    b.shell(h, palm - d * .07 * size, palm + d * .055 * size, out, 190, [(0, .052 * size), (.5, .066 * size), (1, .060 * size)],
            thick=.03 * size, flat=1.25, cols=4, bevel=.005)
    for k in range(4):
        root = palm + d * .05 * size + side * (k - 1.5) * .034 * size + out * .008
        mid = root + d * .062 * size + out * .006 * size
        tip = mid + d * .05 * size - out * .032 * size
        for p, q, r in ((root, mid, .019), (mid, tip, .016)):
            b.shell(h, p, q, out, 300, [(0, r * size), (1, r * size * .85)], thick=.012 * size, cols=4, bevel=.003, rough=.001)
        if claws:
            b.spike(h, tip, tip + d * .055 * size - out * .03 * size, .02 * size, mat='Trim', side=side, bevel=.002)
    root = palm - d * .02 * size - side * s * .07 * size
    b.shell(h, root, root + d * .07 * size - side * s * .03 * size - out * .02, out, 300, [(0, .023 * size), (1, .018 * size)],
            thick=.014 * size, cols=4, bevel=.003, rough=.001)


def foot(b, t, an, to, size=1.0, claws=3):
    f = 'foot.' + t
    an, to = Vector(an), Vector(to)
    heel = V(an.x, an.y + .05 * size, .05)
    ball = V(to.x, to.y + .07 * size, .05)
    b.shell(f, heel, ball, (0, 0, 1), 200, [(0, .060 * size), (.35, .088 * size), (.75, .080 * size), (1, .062 * size)], thick=.04, flat=1.05, ridge=.18)
    b.hull(f, [heel + V(x * .05 * size, y * .04 * size, z) for x in (-1, 1) for y in (-1, 1) for z in (-.045, .02)])
    for k in range(claws):
        x = (k - (claws - 1) / 2) * .062 * size
        root = ball + V(x, 0, .0)
        b.shell(f, root + V(0, .02, .0), root + V(x * .25, -.085 * size, -.008), (0, 0, 1), 210,
                [(0, .038 * size), (.6, .034 * size), (1, .020 * size)], thick=.02, cols=4, chev=(0, .02), bevel=.004)


def mask(b, at, w=1.0, horns=0, tall=1.0, chin=1.0):
    """The pointed helm: crown, brow and a long split face, with one slit burning behind."""
    c = Vector(at)
    P = lambda x, y, z: c + V(x * w, y * w, z * w * tall)
    b.ball('head', c + V(0, 0, .02), .088 * w, 'Sinew', 2, (1, 1.05, 1.3))
    # crown: swept back to a point, like a war helm
    b.hull('head', [P(0, -.145, .052), P(-.098, -.085, .050), P(.098, -.085, .050), P(0, -.135, .115), P(-.088, -.06, .135), P(.088, -.06, .135),
                    P(-.105, .04, .06), P(.105, .04, .06), P(0, .02, .245), P(0, .12, .20), P(-.07, .10, .10), P(.07, .10, .10), P(0, -.07, .205)], bevel=.007)
    b.hull('head', [P(0, -.172, .040), P(0, -.150, .078), P(-.112, -.080, .062), P(.112, -.080, .062), P(-.108, -.070, .036), P(.108, -.070, .036), P(0, -.11, .040)],
           mat='Trim', bevel=.004)
    # the face below the slit: a long wedge, split down the middle
    for s in (-1, 1):
        b.hull('head', [P(s * .004, -.160, .012), P(s * .004, -.135, -.10 * chin), P(s * .004, -.095, -.215 * chin), P(s * .100, -.072, .010),
                        P(s * .082, -.062, -.085 * chin), P(s * .030, -.070, -.20 * chin), P(s * .004, -.09, .010), P(s * .095, .035, .005), P(s * .070, .025, -.09 * chin)], bevel=.006)
        b.shell('head', P(s * .098, .075, .10), P(s * .062, -.035, -.14 * chin), (s, -.25, 0), 95, [(0, .030 * w), (.5, .052 * w), (1, .022 * w)],
                thick=.018, chev=(.02, .03), cols=4)
    b.hull('head', [P(x, y, z) for x, y in ((-.094, -.072), (0, -.146), (.094, -.072), (0, -.06)) for z in (.012, .038)], mat='Glow', bevel=0)
    for k in range(horns):
        for s in (-1, 1):
            a = k / max(1, horns - 1)
            base = P(s * (.085 + .01 * k), .0 + .07 * a, .13 - .02 * k)
            tip = base + V(s * (.13 + .05 * a), .05 + .10 * a, .20 - .09 * a) * w
            b.spike('head', base, tip, .05 * w, .045 * w, bend=(s * .025, 0, -.02))


def torso(b, j, w=1.0, heart=True, hunch=1.0, back=3, breast=True):
    P = {n: Vector(p) for n, p in j.items()}
    ch, nk = P['chest'], P['neck']
    mid = ch + (nk - ch) * .45
    fwd = V(0, -1, .18).normalized()
    if heart:
        c = mid + fwd * .205 * w + V(0, 0, -.03)
        b.hull('chest', [c + V(0, 0, .13 * w), c + V(0, 0, -.16 * w), c + V(.045 * w, 0, 0), c + V(-.045 * w, 0, 0), c + V(0, -.035, 0), c + V(0, .05, 0)], mat='Glow', bevel=.004)
    for s in (-1, 1):
        if breast:
            # breastplates: an upper and a lower slab each side, leaving a burning V between them
            b.shell('chest', mid + V(s * .085 * w, .03, -.015 * w), mid + V(s * .055 * w, .03, -.20 * w), (s * .50, -1, -.12), 92,
                    [(0, .200 * w), (.5, .192 * w), (1, .125 * w)], thick=.030, chev=(0, .06), ridge=.05, cols=5)
            b.shell('chest', mid + V(s * .135 * w, .03, .185 * w), mid + V(s * .085 * w, .03, -.055 * w), (s * .50, -1, .14), 100,
                    [(0, .165 * w), (.22, .212 * w), (1, .214 * w)], thick=.038, chev=(-.02, .085), ridge=.05, cols=5, trim=.12)
        for i in range(3):
            # ribs, each tucked under the one above
            z, f = ch.z - .02 - i * .075 * w, i / 3
            c = P['chest'].lerp(P['spine'], .25 + f * .9)
            b.shell('chest' if i < 1 else 'spine', V(s * .055 * w, c.y, z + .045 * w), V(s * .045 * w, c.y, z - .05 * w), (s * .75, -1, -.1), 112,
                    [(0, .150 * w - f * .02), (.6, .158 * w - f * .03), (1, .13 * w - f * .03)], thick=.022, chev=(0, .025), cols=5, ridge=.07)
        # the collar: tall plates that guard the neck
        b.shell('chest', nk + V(s * .10 * w, .02, -.06 * w), nk + V(s * .155 * w, -.02, .135 * w), (s, -.35, .1), 105,
                [(0, .075 * w), (.6, .085 * w), (1, .05 * w)], thick=.026, chev=(0, .05), cols=5, skew=-.06 * s)
        # over the shoulder muscle, so the pauldron never shows an empty socket
        sh = V(j['shoulder'][0] * s, j['shoulder'][1], j['shoulder'][2])
        b.shell('chest', nk + V(s * .05 * w, .05, -.07 * w), sh + V(-s * .02, .03, .0), (s * .25, -.15, 1), 170, [(0, .115 * w), (.5, .135 * w), (1, .115 * w)], thick=.03, cols=6, ridge=.12)
        b.shell('spine', P['spine'] + V(s * .03, .03, .10), P['spine'] + V(s * .03, .03, -.08), (s, .3, 0), 100, [(0, .145 * w), (1, .115 * w)], thick=.02, chev=(0, .04), cols=4)
    # the carapace: overlapping back plates, biggest at the hump
    for i in range(back):
        f = i / max(1, back - 1)
        top = nk.lerp(ch, f * .95) + V(0, .05, .09 * w * hunch * (1 - f))
        b.shell('chest' if i < back - 1 else 'spine', top, top + V(0, .035, -.21 * w), (0, 1, .35 - f * .4), 150 - f * 25,
                [(0, (.10 if i == 0 else .19) * w), (.5, .255 * w * (1 - f * .18)), (1, .21 * w * (1 - f * .2))], thick=.035, chev=(.015, .075), ridge=.16, cols=7, flat=1.08, trim=.10 if i == back - 2 else 0)


def arm(b, j, s, t, w=1.0, shoulder=1.0, gauntlet=1.0, layers=3, claws=False, bare=False, cuff=True):
    m = lambda p: V(p[0] * s, p[1], p[2])
    sh, el, wr = m(j['shoulder']), m(j['elbow']), m(j['wrist'])
    ua, fa = 'upper_arm.' + t, 'forearm.' + t
    d1, d2 = (el - sh).normalized(), (wr - el).normalized()
    if not bare:
        # pauldron: lames that slide under one broad cap
        for i in reversed(range(layers)):
            q = sh + d1 * (.02 + i * .062) * shoulder + V(s * .012, 0, .02)
            r = (.172 - i * .018) * shoulder * w
            a = q + V(-s * .075, 0, .115) * shoulder * (1 if i == 0 else .75)
            e = q + d1 * .12 * shoulder + V(s * .035, 0, 0)
            b.shell(ua, a, e, V(s * .8, -.12, .55), 188 - i * 12, [(0, r * .62), (.35, r * .98), (.75, r * 1.04), (1, r * .92)],
                    thick=.034, chev=(.02, .045), ridge=.13, cols=8, flat=1.02, trim=.16 if i == 0 else 0)
        b.shell(ua, sh.lerp(el, .38), sh.lerp(el, .95), V(s, -.12, .10), 215, [(0, .092 * w), (.5, .102 * w), (1, .072 * w)], thick=.024, chev=(.02, .03))
    b.spike(fa, el + V(0, .035, 0), el + V(s * .02, .165 * w, .055), .075 * w, .06 * w)
    g = gauntlet * w
    # the great gauntlet
    b.shell(fa, el.lerp(wr, .04), el.lerp(wr, .92), V(s, .25, .1), 225, [(0, .088 * g), (.25, .128 * g), (.6, .120 * g), (1, .072 * g)], thick=.03, chev=(.05, .02), ridge=.14, cols=7)
    b.shell(fa, el.lerp(wr, .16), el.lerp(wr, .86), V(-s * .6, -1, .1), 120, [(0, .075 * g), (.4, .100 * g), (1, .064 * g)], thick=.022, chev=(.02, .03), cols=5)
    if cuff:
        b.band('hand.' + t, wr - d2 * .012, wr + d2, .056 * g, .05, rivets=6)
    hand(b, t, s, wr, d2 + V(-s * .03, -.05, 0), V(s * .9, -.2, .2), 1.18 * w, claws)


def leg(b, j, s, t, w=1.0, skirt=True, claws=3, greave=1.0):
    m = lambda p: V(p[0] * s, p[1], p[2])
    hp, kn, an, to = m(j['hip']), m(j['knee']), m(j['ankle']), m(j['toe'])
    th, sn = 'thigh.' + t, 'shin.' + t
    b.shell(th, hp.lerp(kn, .02), hp.lerp(kn, .88), V(s * .35, -1, .35), 175, [(0, .120 * w), (.35, .142 * w), (.75, .118 * w), (1, .085 * w)], thick=.028, chev=(.03, .045), ridge=.14, cols=7)
    b.shell(th, hp.lerp(kn, .10), hp.lerp(kn, .80), V(s * .6, 1, 0), 130, [(0, .110 * w), (.5, .118 * w), (1, .085 * w)], thick=.022, chev=(.0, .04), cols=5)
    # knee: a wedge that points the way it is going
    b.hull(sn, [kn + V(x * .062 * w, y * w, z * w) for x, y, z in ((-1, -.045, .03), (1, -.045, .03), (0, -.145, .035), (0, -.085, .135), (-.7, -.03, -.085),
                                                                  (.7, -.03, -.085), (0, -.115, -.07), (-.9, .03, .0), (.9, .03, .0))], bevel=.007)
    g = greave * w
    b.shell(sn, kn.lerp(an, .13), kn.lerp(an, .97), V(s * .12, -1, -.15), 200, [(0, .080 * g), (.3, .102 * g), (.7, .080 * g), (1, .072 * g)], thick=.024, chev=(.03, -.02), ridge=.20, cols=7, trim=.07)
    b.shell(sn, kn.lerp(an, .12), kn.lerp(an, .75), V(0, 1, .1), 140, [(0, .078 * g), (.4, .105 * g), (1, .062 * g)], thick=.02, chev=(.0, .05), cols=5)
    foot(b, t, an, to, 1.05 * w, claws)
    if skirt:
        pv = Vector(j['pelvis'])
        b.shell('pelvis', V(s * .035, pv.y, pv.z + .06 * w), V(s * .085 * w, pv.y - .01, pv.z - .16 * w), V(s * .55, -1, .05), 92, [(0, .140 * w), (.5, .178 * w), (1, .155 * w)], thick=.024, chev=(0, .06), cols=5, trim=.14)
        b.shell('pelvis', V(s * .05, pv.y + .02, pv.z + .05 * w), V(s * .10 * w, pv.y + .02, pv.z - .14 * w), V(s, .35, .05), 88, [(0, .145 * w), (1, .165 * w)], thick=.024, chev=(0, .05), cols=5)
        b.shell('pelvis', V(s * .03, pv.y + .02, pv.z + .05 * w), V(s * .05, pv.y + .05, pv.z - .17 * w), V(s * .3, 1, 0), 84, [(0, .13 * w), (1, .16 * w)], thick=.022, chev=(0, .05), cols=4)


# ------------------------------------------------------------------ the four
HUSK = dict(pelvis=(0, .07, .93), spine=(0, .075, 1.07), chest=(0, .03, 1.24), neck=(0, -.13, 1.60), head=(0, -.245, 1.665),
            shoulder=(.335, -.035, 1.545), elbow=(.515, .075, 1.185), wrist=(.505, -.145, .88),
            hip=(.135, .065, .91), knee=(.215, -.135, .525), ankle=(.235, .115, .155), toe=(.265, -.14, .04))


def husk():
    j = HUSK
    b = Body('SK_FB_Husk', skeleton(j))
    sinew(b, j)
    mask(b, V(0, -.275, 1.735), 1.0)
    torso(b, j)
    for s, t in SIDES:
        arm(b, j, s, t, shoulder=1.12 if s < 0 else 1.0, gauntlet=1.05)
        leg(b, j, s, t)
    return b, j


def risen():
    """The Horde: a shell that cracked open and got up again. Thin, half its plates gone, one arm bare."""
    j = dict(HUSK, neck=(0, -.17, 1.50), head=(.02, -.30, 1.53), chest=(0, .04, 1.20), shoulder=(.265, -.06, 1.44), elbow=(.375, .02, 1.07), wrist=(.335, -.27, .83),
             hip=(.115, .065, .90), knee=(.155, -.12, .52), ankle=(.165, .11, .155), toe=(.185, -.13, .04))
    b = Body('SK_FB_Risen', skeleton(j))
    sinew(b, j, .86)
    mask(b, V(.02, -.325, 1.595), .88, chin=.72)
    P = {n: Vector(p) for n, p in j.items()}
    mid = P['chest'].lerp(P['neck'], .45)
    c = mid + V(0, -.155, 0)
    b.hull('chest', [c + V(0, 0, .12), c + V(0, 0, -.19), c + V(.055, 0, .02), c + V(-.065, 0, -.02), c + V(0, -.03, 0), c + V(0, .05, 0)], mat='Glow', bevel=.004)
    # an open rib cage round the light: no breastplates
    for s in (-1, 1):
        for i in range(5):
            z = .13 - i * .062
            b.tube([mid + V(s * .02, .12, z + .03), mid + V(s * (.185 - abs(i - 2) * .012), -.03, z), mid + V(s * (.045 + i * .012), -.175 + i * .008, z - .035)],
                   [.016, .022, .011], 'chest', mat='Stone', sides=6)
        b.shell('chest', P['neck'] + V(s * .07, .02, -.07), P['neck'] + V(s * .12, -.02, .07), (s, -.3, .1), 95, [(0, .065), (1, .04)], thick=.02, chev=(0, .04), cols=4)
    for i in range(6):
        p = P['neck'].lerp(P['spine'], i / 5.5) + V(0, .10 + .035 * math.sin(i / 5 * math.pi), .02)
        b.spike('chest' if i < 4 else 'spine', p, p + V(0, .10, .05 - .01 * i), .045, .055)
    b.shell('chest', P['neck'] + V(-.09, .06, .05), P['chest'] + V(-.10, .06, .06), (-.6, 1, .2), 110, [(0, .13), (.5, .17), (1, .11)], thick=.026, chev=(0, .05), cols=5)
    arm(b, j, -1, 'L', .84, gauntlet=.95, layers=2, claws=True)
    arm(b, j, 1, 'R', .80, gauntlet=.72, claws=True, bare=True, cuff=False)
    leg(b, j, -1, 'L', .84, skirt=False)
    leg(b, j, 1, 'R', .84, skirt=False, greave=.85)
    pv = P['pelvis']
    b.shell('pelvis', pv + V(-.05, 0, .05), pv + V(-.09, -.01, -.17), (-.5, -1, 0), 120, [(0, .13), (1, .16)], thick=.022, chev=(0, .07), cols=5)
    b.shell('pelvis', pv + V(.04, 0, .05), pv + V(.05, .02, -.10), (.4, 1, 0), 130, [(0, .12), (1, .14)], thick=.022, chev=(0, .05), cols=5)
    return b, j


KEEPER = dict(pelvis=(0, .06, 1.16), spine=(0, .065, 1.32), chest=(0, .03, 1.52), neck=(0, -.09, 1.93), head=(0, -.175, 2.02),
              shoulder=(.295, -.01, 1.875), elbow=(.42, .10, 1.46), wrist=(.40, -.16, 1.12),
              hip=(.125, .055, 1.14), knee=(.16, -.09, .66), ankle=(.17, .10, .165), toe=(.185, -.14, .04))


def keeper():
    """A bell-tower on legs: robe of hanging plates, cowl, and the stolen bell slung from a yoke over its head."""
    j = KEEPER
    b = Body('SK_FB_Keeper', skeleton(j) + [('bell', (0, .115, 2.60), (0, .115, 2.30), 'chest')])
    P = {n: Vector(p) for n, p in j.items()}
    sinew(b, j, .92)
    mask(b, V(0, -.205, 2.085), .92, tall=1.12, chin=1.25)
    torso(b, j, .94, hunch=.4)
    for s in (-1, 1):   # the cowl behind the mask
        b.shell('head', V(s * .02, -.06, 2.33), V(s * .05, -.04, 1.93), (s, .25, .1), 130, [(0, .07), (.4, .165), (1, .19)], thick=.022, chev=(.04, .06), trim=.08)
    for s, t in SIDES:
        arm(b, j, s, t, .88, shoulder=.92, gauntlet=.95, layers=4)
        leg(b, j, s, t, .86, skirt=False, claws=2)
    # the robe: two rings of long stone lames; the lower ones ride the thighs so a stride opens them
    pv = P['pelvis']
    for ring, (z0, z1, r0, r1, n) in enumerate(((.12, -.34, .155, .235, 10), (-.22, -.80, .205, .325, 11))):
        for k in range(n):
            a = math.tau * (k + .5 * ring) / n
            d = V(math.sin(a), -math.cos(a), 0)
            if ring and d.y < -.93:
                continue            # open at the front
            bone = 'thigh.' + ('R' if d.x > 0 else 'L') if ring and abs(d.x) > .25 else 'pelvis'
            b.shell(bone, pv + V(0, 0, z0), pv + V(0, .015, z1) + d * (r1 - r0) * .55, d, 360 / n + 9, [(0, r0), (.5, (r0 + r1) / 2), (1, r1 * .8)],
                    thick=.018, chev=(0, .075), ridge=.06, cols=4, trim=.07)
    b.band('pelvis', pv + V(0, 0, .12), pv + V(0, 0, 1), .168, .06, rivets=10)
    for s in (-1, 1):   # yoke: two bronze horns from the back, meeting over the head
        pts = [V(s * .17, .14, 1.80), V(s * .33, .22, 2.12), V(s * .27, .19, 2.48), V(0, .115, 2.645)]
        b.tube(pts, [.042, .036, .030, .028], 'chest', mat='Trim', sides=8)
        b.band('chest', pts[1], pts[2], .034, .05)
    b.band('chest', V(0, .115, 2.63), V(1, .115, 2.63), .022, .06)
    # the bell itself: a turned profile with two raised rings
    c = V(0, .115, 2.60)
    prof = [(-.005, .028), (-.035, .075), (-.08, .098), (-.16, .112), (-.235, .135), (-.285, .176), (-.305, .186), (-.305, .168), (-.24, .118), (-.09, .080), (-.05, .01)]
    n = 24
    pts = [c + V(r * math.cos(i * math.tau / n), r * math.sin(i * math.tau / n), z) for z, r in prof for i in range(n)]
    f = [(q * n + i, q * n + (i + 1) % n, (q + 1) * n + (i + 1) % n, (q + 1) * n + i) for q in range(len(prof) - 1) for i in range(n)]
    f += [tuple(range(n))[::-1], tuple((len(prof) - 1) * n + i for i in range(n))]
    b.solid('bell', pts, f, 'Trim', 0, smooth=True)
    for z, r in ((-.10, .101), (-.245, .140)):
        b.band('bell', c + V(0, 0, z), c + V(0, 0, 5), r, .014, sides=24, thick=.008)
    b.tube([c + V(0, 0, -.06), c + V(0, 0, -.31)], [.012, .014], 'bell', mat='Sinew', sides=6)
    b.ball('bell', c + V(0, 0, -.335), .034, 'Glow', 2)
    # the mallet it rings with
    g = V(*j['wrist']) + V(0, -.04, -.085)
    b.tube([g + V(0, .20, -.03), g, g + V(0, -.36, .05)], [.016, .017, .018], 'hand.R', mat='Trim', sides=8)
    hd = g + V(0, -.38, .053)
    b.hull('hand.R', [hd + V(x * .05, y * .05, z * .085) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], bevel=.012)
    for z in (-.06, .06):
        b.band('hand.R', hd + V(0, 0, z), hd + V(0, 0, 5), .056, .02, sides=8)
    return b, j


TITAN = dict(pelvis=(0, .07, .86), spine=(0, .08, 1.00), chest=(0, .04, 1.17), neck=(0, -.12, 1.52), head=(0, -.265, 1.545),
             shoulder=(.43, -.02, 1.50), elbow=(.66, .09, 1.10), wrist=(.645, -.15, .74),
             hip=(.175, .065, .84), knee=(.275, -.13, .49), ankle=(.30, .10, .16), toe=(.335, -.16, .04))


def titan():
    """A walking furnace. Small crowned head sunk between huge shoulders, grate in the belly, stacks on the back."""
    j = TITAN
    b = Body('SK_FB_Titan', skeleton(j))
    P = {n: Vector(p) for n, p in j.items()}
    sinew(b, j, 1.30)
    mask(b, V(0, -.315, 1.60), .86, horns=3, chin=.85)
    torso(b, j, 1.30, heart=False, hunch=1.25, breast=False)
    # the furnace door: a round grate with the fire behind it
    c = P['chest'].lerp(P['neck'], .28) + V(0, -.245, -.02)
    n = V(0, -1, .12).normalized()
    u = V(1, 0, 0)
    v = n.cross(u)
    k = 20
    disc = lambda r, d: [c + n * d + (u * math.cos(i * math.tau / k) + v * math.sin(i * math.tau / k)) * r for i in range(k)]
    b.hull('chest', disc(.150, .0) + disc(.120, -.06), 'Glow', 0)
    b.band('chest', c + n * .01, c + n, .150, .075, sides=20, thick=.045, rivets=12)
    for x in (-.085, -.028, .028, .085):
        h = math.sqrt(.15 ** 2 - x * x)
        b.tube([c + n * .035 + u * x + v * h, c + n * .055 + u * x, c + n * .035 + u * x - v * h], [.013, .015, .013], 'chest', mat='Trim', sides=6)
    for s, t in SIDES:
        b.shell('chest', P['neck'] + V(s * .17, .02, .03), P['chest'] + V(s * .20, .02, -.03), (s * .75, -1, .1), 92, [(0, .16), (.35, .235), (1, .165)], thick=.045, chev=(.0, .06), ridge=.12, trim=.10)
        for i, (x, h) in enumerate(((.15, .42), (.29, .30))):   # stacks
            base = P['neck'] + V(s * x, .20 + .02 * i, -.05)
            top = base + V(s * .05, .10, h)
            b.tube([base, top], [.055, .046], 'chest', sides=10)
            for q in (.35, .96):
                b.band('chest', base.lerp(top, q), top + (top - base), .056 - .006 * q, .045, sides=12, rivets=6 if q > .5 else 0)
            b.ball('chest', top + V(0, 0, -.004), .038, 'Glow', 1, (1, 1, .5))
        for i in range(3):
            q = V(j['shoulder'][0] * s, j['shoulder'][1], j['shoulder'][2])
            base = q + V(s * (.06 + i * .055), .03 + .02 * i, .20 - i * .035)
            b.spike('upper_arm.' + t, base, base + V(s * (.05 + i * .045), .05, .17 - i * .03), .075, .06)
        arm(b, j, s, t, 1.28, shoulder=1.18, gauntlet=1.18)
        leg(b, j, s, t, 1.34, greave=1.1)
    return b, j
