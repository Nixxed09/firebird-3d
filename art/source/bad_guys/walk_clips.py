"""Animation for the two-legged Hollows. In place: the game owns where they are.

Feet are put down by target and solved with two-bone IK, so a planted foot stays planted.
The distance one full cycle covers is written to bad-guys.json; the game advances the cycle
by distance walked, not by time, which is what stops the sliding.
"""
import math
from mathutils import Matrix, Vector
from kit import Poser, V, rot, smooth, step

SIDES = ((-1, 'L'), (1, 'R'))
TRUNK = ('pelvis', 'spine', 'chest', 'neck', 'head', 'bell')


class Walker:
    def __init__(self, body, j, weight=1.0, sway=1.0):
        self.b, self.j, self.w, self.sway = body, {k: Vector(v) for k, v in j.items()}, weight, sway
        limbs = {}
        for s, t in SIDES:
            limbs['leg' + t] = ('thigh.' + t, 'shin.' + t, 'foot.' + t, (s * .25, -1, .15))
            limbs['arm' + t] = ('upper_arm.' + t, 'forearm.' + t, 'hand.' + t, (s * .55, .85, -.25))
        self.p = Poser(body, limbs)

    def at(self, name, s):
        p = self.j[name]
        return V(p.x * s, p.y, p.z)

    def stand(self, **k):
        """A pose: move, and turns for the trunk. Hands ride the chest, feet stay on the floor."""
        spec = {n: k.get(n, Matrix.Identity(3)) for n in TRUNK}
        spec['move'] = k.get('move', V(0, 0, 0))
        R, H = spec['pelvis'], self.j['pelvis'] + spec['move']
        for a, c in (('pelvis', 'spine'), ('spine', 'chest')):
            H = H + R @ (self.j[c] - self.j[a])
            R = R @ spec[c]
        for s, t in SIDES:
            f, pitch = k.get('foot' + t, (V(0, 0, 0), 0))
            spec['goal:leg' + t] = (self.at('ankle', s) + f, rot(pitch))
            wr = self.at('wrist', s) + k.get('hand' + t, V(0, 0, 0))
            spec['goal:arm' + t] = (H + R @ (wr - self.j['chest']), None)
            if 'elbow' + t in k:
                spec['pole:arm' + t] = R @ Vector(k['elbow' + t])
        return spec

    def go(self, d, stride, lift, lean=0.0, low=0.0, swing=1.0, limp=0.0):
        d, w = Vector(d), self.sway

        def f(t):
            a, k = math.tau * t, {}
            for tag, off in (('L', 0.0), ('R', .5)):
                lame = limp * (tag == 'R')
                along, up, pt = step(t + off, stride * (1 - lame * .45), lift * (1 - lame * .7), .5)
                k['foot' + tag] = (d * along + V(0, 0, up), pt * 26 * (-d.y if abs(d.y) > .3 else .2))
            bob, turn = math.cos(2 * a + .5), math.sin(a)
            k['move'] = V(-.022 * w * turn, 0, -.045 - low + .022 * bob * self.w)
            k['pelvis'] = rot(0, 3.0 * w * turn, 6 * turn * abs(d.y))
            k['spine'] = rot(lean * .45 + limp * 4 * max(0, turn), 0, -5 * turn)
            k['chest'] = rot(lean * .55 + 1.5 * bob, -3.0 * w * turn, -7 * turn * swing)
            k['neck'] = rot(-lean * .45, 0, 4 * turn)
            k['head'] = rot(-lean * .45 - 1.2 * bob, 2.0 * turn, 4 * turn)
            k['bell'] = rot(7 * math.sin(a * 2 + 1), 5 * turn, 0)
            reach = .17 * swing * abs(d.y) + .05
            for tag, sg in (('L', 1), ('R', -1)):
                k['hand' + tag] = V(0, -sg * reach * math.sin(a + .3), .03 * sg * math.cos(a) + .02)
            return self.stand(**k)
        return f

    def idle(self, t):
        a = math.tau * t
        br = math.sin(a)
        return self.stand(move=V(.008 * br, 0, -.012 + .006 * br), spine=rot(br), chest=rot(1.6 * br, 0, 1.5 * br), neck=rot(-br),
                          head=rot(-br, 2 * br, 6 * math.sin(a + .7)), bell=rot(2 * br, 2 * math.cos(a), 0), handL=V(0, 0, .010 * br), handR=V(0, 0, .010 * br))

    def clips(self, pre, stride=1.0, lift=.16, lean=9, limp=0.0, swing=1.0):
        c = self.p.clip
        c(pre + 'Idle', 72, self.idle)
        c(pre + 'Fwd', 24, self.go((0, -1, 0), stride, lift, lean, swing=swing, limp=limp))
        c(pre + 'Back', 24, self.go((0, 1, 0), stride * .8, lift * .7, -2, swing=swing * .6, limp=limp))
        c(pre + 'Left', 24, self.go((1, 0, 0), stride * .62, lift * .65, 3, .02, swing=.3))
        c(pre + 'Right', 24, self.go((-1, 0, 0), stride * .62, lift * .65, 3, .02, swing=.3))

        def cracked(t):   # barely up, swaying, the chest hanging open
            a = math.tau * t
            s1, s2 = math.sin(a), math.sin(2 * a)
            return self.stand(move=V(.03 * s1, .05, -.20 + .012 * s2), pelvis=rot(8, 0, 6), spine=rot(12, 3 * s1, 0), chest=rot(14 + 3 * s2, 4 * s1, 5),
                              neck=rot(8), head=rot(14 + 3 * s2, 8 * s1, 0), bell=rot(10 * s1, 6 * math.cos(a), 0),
                              footL=(V(0, -.16, 0), 0), footR=(V(0, .22, .05), 30), handL=V(-.06, -.06, -.16), handR=V(.02, -.18, .10))
        c(pre + 'Cracked', 48, cracked)

        def release(t):   # the light pulls it up off its feet
            k = smooth(t)
            return self.stand(move=V(0, 0, -.10 * (1 - k) + .28 * k), spine=rot(-10 * k), chest=rot(-18 * k), neck=rot(-14 * k), head=rot(-22 * k),
                              footL=(V(0, .06 * k, .24 * k), 30 * k), footR=(V(0, .12 * k, .17 * k), 38 * k), handL=V(-.26 * k, -.04 * k, .34 * k), handR=V(.26 * k, -.04 * k, .34 * k))
        c(pre + 'Release', 24, release)

        def fall(t):      # broken by shots: the knees go, then the trunk
            k, m = smooth(t, 0, .9), smooth(t, .4, 1)
            return self.stand(move=V(.05 * k, .10 * k, -.46 * k), pelvis=rot(-12 * k, 10 * k, 0), spine=rot(-10 * k + 26 * m), chest=rot(-16 * smooth(t, 0, .4) + 34 * m, 0, 14 * k),
                              neck=rot(20 * k), head=rot(26 * k, 12 * k, 0), footL=(V(-.05 * k, -.14 * k, 0), 0), footR=(V(.08 * k, .20 * k, .03 * k), 34 * k),
                              handL=V(-.10 * k, -.02, -.26 * k), handR=V(.12 * k, .10 * k, -.30 * k))
        c(pre + 'Fall', 16, fall)

        def brace(t):     # behind cover: low, one gauntlet up across the chest
            a = math.tau * t
            br = math.sin(a)
            return self.stand(move=V(0, .05, -.27 + .006 * br), pelvis=rot(6, 0, -18), spine=rot(10), chest=rot(10 + br, 0, 6), neck=rot(-8), head=rot(-14, 0, 12 + 8 * br),
                              footL=(V(.02, -.17, 0), 0), footR=(V(-.04, .16, .04), 24), handL=V(.26, -.24, .40), handR=V(-.02, .02, .10))
        c(pre + 'Brace', 60, brace)


def husk_clips(b, j):
    w = Walker(b, j)
    w.clips('A_Husk_')

    def windup(t):    # the tell: the right arm comes up and back, the whole body coils away
        k, hold = smooth(t, 0, .62), math.sin(t * 60) * .004 * smooth(t, .6, 1)
        return w.stand(move=V(0, .07 * k, -.06 * k), pelvis=rot(-3 * k, 0, -14 * k), spine=rot(-6 * k, 0, -12 * k), chest=rot(-10 * k, 5 * k, -22 * k),
                       neck=rot(5 * k, 0, 20 * k), head=rot(6 * k, 0, 24 * k), footL=(V(.02 * k, -.22 * k, .0), 0), footR=(V(0, .10 * k, .0), 0),
                       handR=V(.02 * k, .16 * k + hold, 1.06 * k), elbowR=V(1.0, .5 - .3 * k, -.2 + .1 * k), handL=V(.10 * k, -.36 * k, .46 * k))
    w.p.clip('A_Husk_Windup', 20, windup)

    def hurl(t):
        k, back = smooth(t, 0, .28), smooth(t, .45, 1)
        z, s = k * (1 - back), 1 - k
        return w.stand(move=V(0, .07 * s - .12 * z, -.06 * s - .08 * z), pelvis=rot(6 * z, 0, -14 * s + 12 * z), spine=rot(-6 * s + 10 * z, 0, -12 * s + 10 * z),
                       chest=rot(-10 * s + 16 * z, 0, -22 * s + 24 * z), neck=rot(5 * s - 8 * z, 0, 20 * s - 14 * z), head=rot(6 * s - 8 * z, 0, 24 * s - 18 * z),
                       footL=(V(.02, -.22, 0) * (1 - back), 0), footR=(V(0, .10 * (1 - back), .05 * z), 20 * z),
                       handR=V(.02 * s - .22 * z, .16 * s - .56 * z, 1.06 * s + .30 * z), handL=V(.10 * s, -.36 * s + .14 * z, .46 * s + .05 * z))
    w.p.clip('A_Husk_Throw', 16, hurl)


def risen_clips(b, j):
    w = Walker(b, j, sway=2.0)
    w.clips('A_Risen_', stride=.80, lift=.10, lean=17, limp=.8, swing=.5)

    def reach(t):     # both arms up and over: the swipe's tell
        k = smooth(t, 0, .7)
        return w.stand(move=V(0, .05 * k, -.03 * k), spine=rot(-8 * k), chest=rot(-14 * k), neck=rot(6 * k), head=rot(8 * k, 14 * k, 0), footL=(V(0, -.14 * k, 0), 0),
                       handL=V(-.10 * k, -.02, .98 * k), handR=V(.10 * k, .02, 1.02 * k), elbowL=V(-1, .3, 0), elbowR=V(1, .3, 0))
    w.p.clip('A_Risen_Windup', 20, reach)

    def swipe(t):
        k, back = smooth(t, 0, .3), smooth(t, .5, 1)
        z, s = k * (1 - back), 1 - k
        return w.stand(move=V(0, .05 * s - .20 * z, -.03 * s - .14 * z), spine=rot(-8 * s + 18 * z), chest=rot(-14 * s + 26 * z), neck=rot(6 * s - 12 * z), head=rot(8 * s - 14 * z),
                       footL=(V(0, -.14 - .12 * z, 0) * (1 - back), 0), handL=V(-.10 * s + .12 * z, -.02 - .42 * z, .98 * s + .16 * z), handR=V(.10 * s - .12 * z, -.40 * z, 1.02 * s + .10 * z))
    w.p.clip('A_Risen_Throw', 14, swipe)


def keeper_clips(b, j):
    w = Walker(b, j, weight=.8, sway=.8)
    w.clips('A_Keeper_', stride=.72, lift=.09, lean=3, swing=.5)
    top = V(.08, .24, 1.22)

    def toll(t):      # draws the mallet back, then swings it up into the bell: contact at the very end
        a, c = smooth(t, 0, .5), smooth(t, .66, .98)
        return w.stand(move=V(0, .03 * a, -.10 * a + .12 * c), spine=rot(6 * a - 12 * c, 0, -10 * a + 8 * c), chest=rot(8 * a - 18 * c, 0, -20 * a + 12 * c),
                       neck=rot(-4 * a - 8 * c), head=rot(-6 * a - 14 * c, 0, 10 * a), handR=V(.10, .12, .30) * a * (1 - c) + top * c, elbowR=V(1, .2, 0),
                       handL=V(-.16 * a, -.12 * a, .34 * a), bell=rot(-6 * a))
    w.p.clip('A_Keeper_Windup', 24, toll)

    def ring(t):
        s, q = 1 - smooth(t), math.exp(-2.2 * t) * math.sin(t * 22)
        return w.stand(move=V(0, .03 * s, .02 * s), spine=rot(-6 * s), chest=rot(-10 * s, 0, -8 * s), neck=rot(-12 * s), head=rot(-20 * s), handR=top * s, elbowR=V(1, .2, 0),
                       handL=V(-.16 * s, -.12 * s, .34 * s), bell=rot(38 * q, 8 * q, 0))
    w.p.clip('A_Keeper_Throw', 36, ring)


def titan_clips(b, j):
    w = Walker(b, j, weight=1.6, sway=1.5)
    w.clips('A_Titan_', stride=.66, lift=.11, lean=6, swing=.7)

    def sweep(t):     # the fan: one huge arm drawn right across the body
        k = smooth(t, 0, .75)
        return w.stand(move=V(0, .06 * k, -.08 * k), pelvis=rot(0, 0, -10 * k), spine=rot(-3 * k, 0, -14 * k), chest=rot(-6 * k, 6 * k, -30 * k), neck=rot(2 * k, 0, 22 * k), head=rot(4 * k, 0, 28 * k),
                       footL=(V(0, -.18 * k, 0), 0), handR=V(.16 * k, .22 * k, .74 * k), elbowR=V(1, .6, 0), handL=V(.06 * k, -.30 * k, .28 * k))
    w.p.clip('A_Titan_Windup', 30, sweep)

    def fling(t):
        k, back = smooth(t, 0, .3), smooth(t, .5, 1)
        z, s = k * (1 - back), 1 - k
        return w.stand(move=V(0, .06 * s - .10 * z, -.08 * s - .08 * z), pelvis=rot(0, 0, -10 * s + 10 * z), spine=rot(6 * z, 0, -14 * s + 12 * z), chest=rot(-6 * s + 10 * z, 0, -30 * s + 30 * z),
                       neck=rot(0, 0, 22 * s - 18 * z), head=rot(0, 0, 28 * s - 22 * z), footL=(V(0, -.18 * (1 - back), 0), 0),
                       handR=V(.16 * s - .42 * z, .22 * s - .42 * z, .74 * s + .26 * z), handL=V(.06 * s, -.30 * s + .10 * z, .28 * s))
    w.p.clip('A_Titan_Throw', 20, fling)

    def slam(t):      # the ring: both fists over the head
        k = smooth(t, 0, .7)
        return w.stand(move=V(0, .05 * k, .02 * k), spine=rot(-8 * k), chest=rot(-18 * k), neck=rot(8 * k), head=rot(10 * k), footL=(V(-.05 * k, -.06 * k, 0), 0), footR=(V(.05 * k, .04 * k, 0), 0),
                       handL=V(.34 * k, -.02 * k, 1.30 * k), handR=V(-.34 * k, -.02 * k, 1.30 * k), elbowL=V(-1, .15, .1), elbowR=V(1, .15, .1))
    w.p.clip('A_Titan_Slam', 30, slam)

    def impact(t):
        k, back = smooth(t, 0, .16), smooth(t, .45, 1)
        z, s = k * (1 - back), 1 - k
        return w.stand(move=V(0, .05 * s - .06 * z, .02 * s - .34 * z), pelvis=rot(10 * z), spine=rot(-8 * s + 18 * z), chest=rot(-18 * s + 28 * z), neck=rot(8 * s - 16 * z), head=rot(10 * s - 22 * z),
                       footL=(V(-.05, -.06, 0) * (1 - back), 0), footR=(V(.05, .04, 0) * (1 - back), 0),
                       handL=V(.34 * s + .30 * z, -.46 * z, 1.30 * s - .12 * z), handR=V(-.34 * s - .30 * z, -.46 * z, 1.30 * s - .12 * z))
    w.p.clip('A_Titan_Impact', 26, impact)
