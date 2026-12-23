"""Third design round: blind-box dolls. Body plan, eyes, sculpted hair, headwear envelope.

What changed from chefs.py and why: the face that shows is low and wide with big low eyes, hair is one thick carved mass,
and headwear is food that wraps the head instead of a hat put on top. Everything is a formula (sdf.py), so seams are rounded and
normals exact. The limb groups, pivots and extras are the same as chef.glb, so walking and dress-up code keep working.
"""
import math
from dataclasses import dataclass, field
import numpy as np
import sdf
import chef_common
from sdf import V, unit, smin, smax, smoothstep
from chef_common import Part, sculpt, mirror, merge, moved, sweep, ball, disc_patch, ray_poly

EYE_Z = 0.522
SHOULDER = (.104, .004, .326)                           # a doll's body: small, narrow, short limbs
HIP = (.060, .002, .118)
chef_common.PIVOTS.update({'eyes': (0, -.24, EYE_Z), 'lids': (0, -.24, EYE_Z), 'armL': SHOULDER, 'armR': (-SHOULDER[0], SHOULDER[1], SHOULDER[2]),
                           'legL': HIP, 'legR': (-HIP[0], HIP[1], HIP[2])})          # blinking squashes the eyes around EYE_Z


# ------------------------------------------------------------------ head mould, shared by all hair and headwear
def mould(P):
    """round crown, wide low cheeks: the widest place is below the eyes"""
    top = sdf.ellipsoid(P, (0, .010, .624), (.262, .250, .228))
    low = sdf.ellipsoid(P, (0, -.010, .508), (.272, .228, .140))
    return smin(top, low, .10)


def hatline(P):
    """headwear takes over above this plane: brow high, nape low"""
    return .672 - .27 * P[:, 1]


HAIR_T = .036              # hair is this thick under any headwear
SWELL = .036               # and may be this much fuller just below the hat line, where soft headwear hangs over it


def room(P):
    """how far from the head hair may reach when something is worn: flat above the hat line, as full as it likes a little below it"""
    return HAIR_T + SWELL * smoothstep(-.01, .085, hatline(P) - P[:, 2])


def under_hat(P):
    return mould(P) - room(P)


def hat_seat(P):
    """the surface soft headwear lies on: the pressed hair, swelling out over full hair where it hangs lower"""
    return mould(P) - room(P)


# ------------------------------------------------------------------ eyes
@dataclass
class Eye:
    """pts: outline control points on the chef's left eye, (outwards, up), counter-clockwise from the outer corner over the top"""
    pts: list
    x: float = .112
    dz: float = 0.0
    iris: tuple = (.040, .046)              # half width, half height
    gaze: tuple = (.010, -.002)             # both eyes look the same way, + = the viewer's right
    pupil: float = .46
    hl: tuple = ((-.34, .36, .15),)         # highlights: x, y in iris units, radius in iris widths
    star: bool = False                      # four-pointed highlights
    lash: tuple = ()                        # (place on the outline 0..1, half width)
    wing: tuple = None                      # tip beyond the outer corner (outwards, up)
    lower: tuple = ()                       # thin line below
    frame: float = 0.0                      # padded rim all round instead of a lash line
    turn: float = .60                       # how much the eye follows the cheek


LID_R = .0040


def outline(e, s, n=72, grow=0.0):
    """even closed outline in the eye plane, counter-clockwise seen from the front, starting at the outer corner"""
    p = np.array(e.pts, float)
    q = np.vstack([p[-2:], p, p[:3]])
    out = []
    for i in range(1, len(p) + 1):
        a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3] if i + 3 < len(q) else p[(i + 1) % len(p)]
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        # centripetal-like spline: no overshoot at the corners
        k = lambda u, v: max(np.linalg.norm(u - v) ** .5, 1e-6)
        d1, d2, d3 = k(a, b), k(b, c), k(c, d)
        m1 = (c - b) + d2 * ((b - a) / d1 - (c - a) / (d1 + d2))
        m2 = (c - b) + d2 * ((d - c) / d3 - (d - b) / (d2 + d3))
        out.append(b + t * m1 + t ** 2 * (3 * (c - b) - 2 * m1 - m2) + t ** 3 * (2 * (b - c) + m1 + m2))
    p = np.vstack(out)
    k0 = np.argmin(np.linalg.norm(p - np.array(e.pts[0]), axis=1))
    p = np.roll(p, -k0, 0) * [s, 1]
    q = np.vstack([p, p[:1]])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    u = np.arange(n) / n * L[-1]
    p = np.stack([np.interp(u, L, q[:, 0]), np.interp(u, L, q[:, 1])], 1)
    if grow:
        d = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)) * s
        p = p + np.stack([d[:, 1], -d[:, 0]], 1) * grow
    return p


def ccw(p, s):
    return p if s > 0 else np.roll(p[::-1], 1, 0)


class Frame:
    """eye plane on the head: origin on the skin, X = right, Y = up, N = out, and the eyeball that sits behind the opening"""
    def __init__(self, e, s, f=mould):
        self.o = sdf.march(f, V(s * e.x, -1, EYE_Z + e.dz), V(0, 1, 0))[0]
        n = unit(sdf.grad(mould, self.o[None], .01))[0]
        self.N = unit(n * e.turn + V(0, -1, 0) * (1 - e.turn))
        self.X = unit(V(1, 0, 0) - self.N * self.N[0])
        self.Y = np.cross(self.N, self.X)
        self.Y = self.Y if self.Y[2] > 0 else -self.Y
        self.e, self.s, self.f = e, s, f
        ol = outline(e, s, 24)
        h = (self.on_skin(ol)[0] - self.o) @ self.N - LID_R - .0016            # wanted depth under the lid edge
        A = np.stack([ol[:, 0], ol[:, 1], np.ones(24), -(ol ** 2).sum(1)], 1)
        (a, b, c, d), *_ = np.linalg.lstsq(A, h, rcond=None)
        d = max(d, 1.5)
        self.R = 1 / (2 * d)
        self.b = np.array([a, b]) * self.R
        self.k = c + (self.b ** 2).sum() * d

    def uv(self, P):
        q = P - self.o
        return np.stack([q @ self.X, q @ self.Y], 1), q @ self.N

    def on_ball(self, uv, lift=0.0):
        q = uv - self.b
        w = np.sqrt(np.maximum(self.R ** 2 - (q ** 2).sum(1), 1e-6))
        d = (q[:, :1] * self.X + q[:, 1:] * self.Y + w[:, None] * self.N) / self.R
        c = self.o + self.b[0] * self.X + self.b[1] * self.Y + self.N * (self.k - self.R)
        return c + d * (self.R + lift), d

    def on_skin(self, uv):
        o = self.o + uv[:, :1] * self.X + uv[:, 1:] * self.Y + self.N * .06
        p = sdf.march(self.f, o, np.repeat(-self.N[None], len(uv), 0), .2)
        return p, unit(sdf.grad(self.f, p, .002))


def _line(fr, pts, w, var, lift=.0008, seg=6, span=110, closed=False, t=.0016, n=None):
    """raised line on the skin along eye-plane points; w = half width at each point"""
    p, nn = fr.on_skin(pts)
    v, f, m = sweep(p + nn * (lift - .0008), nn, w, t + .22 * np.asarray(w), seg, closed=closed, span=span)
    return Part('l', 'eyes', 'eyes', var, 'lash', v, f, m)


def eye_parts(e, var, f):
    white, iris, hl, lash, lid = [], [], [], [], []
    for s in (1, -1):
        fr = Frame(e, s, f)
        ol = ccw(outline(e, s, 96), s)
        c0 = ol.mean(0)
        hi = ol[:, 1].max()

        def shade(uv, r):
            near = np.linalg.norm(uv[:, None] - ol[None], axis=2)
            up = ol[:, 1] > c0[1]
            return .85 * smoothstep(.017, .002, near[:, up].min(1)) + .28 * smoothstep(.80, 1, r)
        v, fa, n, m = disc_patch(c0, lambda d: ray_poly(c0, ol, d) + .0012, fr.on_ball, (0, .74, 1), 32, 0, shade)
        white.append(Part('w', 'eyes', 'eyes', var, 'white', v, fa, n, 'eyeShade', m))
        # closed lid: skin behind the eyeball, seen while the eye group is squashed for a blink
        deep = 0
        for q in (.1, .25, .4, .55, .7, .85):
            b = v * [1, 1, q] + V(0, 0, EYE_Z * (1 - q))
            deep = max(deep, -((b - fr.on_ball(fr.uv(b)[0])[0]) @ fr.N).min())
        u, fl, nl, ml = disc_patch(c0, lambda d: ray_poly(c0, ol, d) + .0016, lambda uv, l: fr.on_ball(uv, -.0017), (0, .66, 1), 20, 0, lambda uv, r: r)
        lid.append(Part('d', 'head', 'eyes', var, 'skin', u - fr.N * ((deep + .0008) * smoothstep(1, .80, ml))[:, None], fl, nl, 'blush', .25 + .30 * smoothstep(0, .05, fr.uv(u)[0][:, 1])))
        # iris: dark rim and pupil, colour between them, lighter towards the bottom like glass
        g, (iw, ih) = np.array(e.gaze, float), e.iris

        def tone(uv, r):
            q = np.hypot((uv[:, 0] - g[0]) / iw, (uv[:, 1] - g[1]) / ih)
            y = (uv[:, 1] - g[1]) / ih
            ring = smoothstep(e.pupil, e.pupil + .07, q) * (1 - .80 * smoothstep(.86, .97, q))
            return ring * (.38 + .62 * smoothstep(.55, -.75, y))
        d = np.stack([np.cos(np.arange(32) * math.tau / 32), np.sin(np.arange(32) * math.tau / 32)], 1)
        full, lim = 1 / np.hypot(d[:, 0] / iw, d[:, 1] / ih), ray_poly(g, ol, d) + .0012
        uv = np.vstack([g[None]] + [g + d * np.minimum(full * q, lim)[:, None] for q in (e.pupil, e.pupil + .08, .86, .99)])       # true rings, clipped by the lids
        v, n = fr.on_ball(uv, .0006)
        fa = np.array([(0, 1 + i, 1 + (i + 1) % 32) for i in range(32)] + [t for k in range(3) for i in range(32) for j in ((i + 1) % 32,)
                       for t in ((1 + k * 32 + i, 33 + k * 32 + i, 33 + k * 32 + j), (1 + k * 32 + i, 33 + k * 32 + j, 1 + k * 32 + j))])
        fa = fa if np.cross(v[2] - v[0], v[10] - v[0]) @ n[0] > 0 else fa[:, ::-1]
        m = tone(uv, 0)
        iris.append(Part('i', 'eyes', 'eyes', var, 'pupil', v, fa, n, 'iris', m))
        for hx, hy, hr in e.hl:
            c = g + np.array([hx * iw, hy * ih])

            def rad(d, hr=hr, c=c):
                a = np.arctan2(d[:, 1], d[:, 0])
                r = hr * iw * (1.12 * (np.abs(np.cos(a)) ** .72 + np.abs(np.sin(a)) ** .72) ** (-1 / .72) if e.star else 1.0)
                return np.minimum(r, ray_poly(c, ol, d))
            v, fa, n, _ = disc_patch(c, rad, fr.on_ball, (0, 1), 24 if e.star else 16, .0013)
            hl.append(Part('h', 'eyes', 'eyes', var, 'light', v, fa, n))
        big = outline(e, s, 240)
        dir_ = lambda p: unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)) * s
        out = dir_(big)
        out = np.stack([out[:, 1], -out[:, 0]], 1)

        def along(prof, n, wing=None):
            """points and widths along part of the outline; the line grows outwards from the lid edge"""
            u0, u1 = prof[0][0], prof[-1][0]
            u = np.linspace(u0, u1, n)
            w = np.interp(u, *zip(*prof))
            k = np.hanning(7)[1:-1]; k /= k.sum()
            w = np.convolve(np.pad(w, 2, mode='edge'), k, 'valid')
            i = (u % 1) * 240
            a, b, t = i.astype(int) % 240, (i.astype(int) + 1) % 240, (i % 1)[:, None]
            p = big[a] * (1 - t) + big[b] * t
            o = unit(out[a] * (1 - t) + out[b] * t)
            p = p + o * (w * .62)[:, None]
            if wing is not None:
                tip = np.array([wing[0] * s, wing[1]])
                q = sdf.bezier(np.vstack([tip, p[0] + unit(p[0] - p[2]) * np.linalg.norm(tip - p[0]) * .45, p[1]]), 7)[:-1]           # leaves along the lid, then flicks out
                ww = np.linspace(.0010, w[0], len(q)) ** .8 * w[0] ** .2
                p, w = np.vstack([q, p[2:]]), np.r_[ww, w[2:]]
            return p, w
        if e.frame:
            k = np.arange(34) / 34
            i = (k * 240).astype(int)
            w = e.frame * np.interp(k, *zip(*e.lash)) if e.lash else np.full(34, e.frame)
            lash.append(_line(fr, big[i] + out[i] * (w * .80)[:, None], w, var, .0010, 5, 116, True, .0022))
        elif e.lash:
            p, w = along(e.lash, 17, e.wing)
            lash.append(_line(fr, p, w, var))
        if e.lower:
            p, w = along(e.lower, 8)
            lash.append(_line(fr, p, w, var, .0006, 4, 104, t=.0008))
    return [merge(f'eyes_{var}_white', white), merge(f'eyes_{var}_pupil', iris), merge(f'eyes_{var}_light', hl), merge(f'eyes_{var}_lash', lash), merge(f'eyes_{var}_lid', lid)]


# ------------------------------------------------------------------ head skin
def head_form(e, more=None, cheeks=1.0):
    def base(P):
        d = mould(P)
        A = P * 1.0
        A[:, 0] = np.abs(A[:, 0])
        d = smin(d, sdf.ellipsoid(P, (0, -.2375, .4800), (.0165, .0130, .0120)), .022)                       # button nose
        d = smin(d, sdf.ellipsoid(A, (.146, -.142, .452), (.074 * cheeks, .056 * cheeks, .054 * cheeks)), .085)       # full low cheeks
        return more(P, d) if more else d
    fr = [Frame(e, s, base) for s in (1, -1)]
    ol = [ccw(outline(e, s, 48), s) for s in (1, -1)]

    def f(P):
        d = base(P)
        m = np.where((np.abs(d) < .014) & (P[:, 1] < -.10) & (np.abs(P[:, 2] - EYE_Z) < .095))[0]
        for q, o in zip(fr, ol):                                   # eyelids: a soft swelling round the opening, fuller above
            if len(m) == 0:
                break
            uv, _ = q.uv(P[m])
            r = sdf.poly2d(uv, o)
            d[m] -= np.exp(-((r - .007) / .0095) ** 2) * (.0020 + .0016 * smoothstep(-.01, .03, uv[:, 1]))
        return d
    f.base = base
    return f


def _loops(f):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    have = set(map(tuple, e.tolist()))
    nxt = {a: b for a, b in have if (b, a) not in have}
    out = []
    while nxt:
        s = next(iter(nxt)); loop = [s]
        while True:
            t = nxt.pop(loop[-1], None)
            if t is None or t == s:
                break
            loop.append(t)
        out.append(loop)
    return out


def open_eyes(p, e, f, seg=32):
    """cut the eye holes and weld in lids whose edge follows the outline exactly"""
    from chef_face import stitch
    for s in (1, -1):
        fr = Frame(e, s, f)
        c0 = outline(e, s, 72).mean(0)

        def uv_of(v, fr=fr):
            uv, w = fr.uv(v)
            return uv - c0, (np.abs(uv) < .135).all(1) & (w > -.07) & (v[:, 1] < 0)
        ring = lambda g: ccw(outline(e, s, seg, g), s)
        rows, rn = [], []
        for g in (.0085, LID_R):
            q, m = fr.on_skin(ring(g))
            rows.append(q); rn.append(m)
        edge = ring(0)
        t = unit(np.roll(edge, -1, 0) - np.roll(edge, 1, 0))
        O = t[:, 1:] * fr.X - t[:, :1] * fr.Y
        for a in (.45, .95, 1.45):                                          # roll the lid edge inwards
            q, m = fr.on_skin(ring(LID_R * (1 - math.sin(a))))
            rows.append(q - m * LID_R * (1 - math.cos(a)))
            rn.append(unit(m * math.cos(a) - O * math.sin(a)))
        b, bn = fr.on_ball(ring(.0001), -.0012)                              # and down behind the eyeball
        rows.append(b); rn.append(unit(-O + bn * .1))
        ol = ccw(outline(e, s, 72), s) - c0
        p = stitch(p, uv_of, lambda uv: sdf.poly2d(uv, ol), .0105, rows, rn)
    return p


def head_part(e, var, tris=1450, more=None, cheeks=1.0, blush=None, ears=True, shadow=.40):
    """the skin of the head with real eye openings, airbrushed cheeks, nose and eyelids"""
    from chef_face import ear
    f = head_form(e, more, cheeks)
    spots = blush or [(.178, .455, .050, .034, .74), (0, .4800, .026, .018, .62)]

    def mix(P):
        m = np.zeros(len(P))
        front = smoothstep(-.02, -.10, P[:, 1])
        for x, z, rx, rz, a in spots:
            q = np.abs(P[:, 0]) - x if x > 0 else P[:, 0]
            m = np.maximum(m, a * np.exp(-((q / rx) ** 2 + ((P[:, 2] - z) / rz) ** 2) * 1.1) * front)
        lid = np.exp(-(((np.abs(P[:, 0]) - e.x - .006) / .058) ** 2 + ((P[:, 2] - EYE_Z - e.dz - .040) / .026) ** 2))
        return np.maximum(m, shadow * lid * front)

    def face(P):
        front = P[:, 1] < -.1
        r = np.hypot((np.abs(P[:, 0]) - e.x) / .067, (P[:, 2] - EYE_Z - e.dz) / .054)
        w = .16 + .24 * smoothstep(.45, .40, P[:, 2]) * smoothstep(.10, -.02, P[:, 1])
        w += .36 * np.exp(-((P[:, 0] / .04) ** 2 + ((P[:, 2] - .475) / .035) ** 2)) * front
        w += .24 * smoothstep(0, -.12, P[:, 1]) * smoothstep(.64, .58, P[:, 2]) * smoothstep(.38, .42, P[:, 2])
        w += .36 * np.exp(-((r - 1.35) / .22) ** 2) * front
        return np.where((r < .85) & front, .05, w)
    p = sculpt('face_' + var, 'head', 'eyes', var, 'skin', f, (-.34, -.31, .33), (.34, .29, .88), tris, h=.003, sym=True, weight=face,
               cut=lambda P: P[:, 2] > .715 - .105 * smoothstep(-.10, .06, P[:, 1]))             # skull that all hair covers
    p = open_eyes(p, e, f)
    p.slot2, p.mix = 'blush', np.clip(mix(p.v), 0, 1)
    p.n = chef_common.soft_under(p.n, .25)
    return (merge(p.name, [p] + [ear(var, s, (.277, .008, .512), .92) for s in (1, -1)]) if ears else p), f


def front_line(name, cat, var, slot, f, pts, w, t=.0014, n=15, lift=.0003, seg=6, span=104):
    """a small raised line on the face; pts = (x, z) seen from the front"""
    uv = sdf.bezier(pts, n)
    o = np.stack([uv[:, 0], uv[:, 0] * 0 - .5, uv[:, 1]], 1)
    p = sdf.march(f, o, np.repeat(V(0, 1, 0)[None], n, 0))
    nn = unit(sdf.grad(f, p, .004))
    v, fa, nr = sweep(p + nn * lift, nn, sdf.sample_smooth(w, n), t, seg, span=span)
    return Part(name, 'head', cat, var, slot, v, fa, nr)


# ------------------------------------------------------------------ sculpted hair
def hairform(P, hang=.50, tuck=0.0):
    """the surface hair follows: the mould, and below `hang` straight down (tuck > 0 curls in, < 0 swings out like a bell)"""
    e = .05                                                          # eased, so nothing creases where the head ends
    z = P[:, 2] - hang
    zz = np.where(z > e, z, np.where(z < -e, 0, (z + e) ** 2 / (4 * e)))
    low = zz - z
    k = np.clip(1 - tuck * low ** 1.6 / .09, .5, 1.7)
    return mould(np.stack([P[:, 0] / k, P[:, 1] / k, hang + zz], 1))


def on_form(phi, z, off=0.0, form=hairform, zc=.62):
    """points and outward normals on the hair surface at angle phi (0 = front, + = chef's left, degrees) and height z"""
    phi, z = np.radians(np.atleast_1d(phi).astype(float)), np.atleast_1d(z).astype(float)
    d = np.stack([np.sin(phi), -np.cos(phi), phi * 0], 1)
    top = z > .80                                                 # near the crown rays come from the middle of the head
    o = np.stack([phi * 0, phi * 0, z], 1)
    if top.any():
        h = np.clip((z[top] - .80) / .052, 0, 1)
        el = np.radians(47 + 43 * h)
        d[top] = np.stack([np.sin(phi[top]) * np.cos(el), -np.cos(phi[top]) * np.cos(el), np.sin(el)], 1)
        o[top] = (0, .008, .624)
    p = sdf.march(form, o + d * .6, -d, .6)
    n = unit(sdf.grad(form, p, .004))
    return p + n * np.atleast_1d(off)[:, None], n


@dataclass
class Lock:
    """one fat strand that lies on the head. path = (phi, z)... root to tip; along it: w = half width, h = how high it swells,
    o = height of its edges above the head (which layer it is on), lift = how far the free tip stands off"""
    path: list
    w: list
    h: list
    o: list
    lift: float = 0.0
    p: float = 2.6               # cross-section: 2 = round, 4 = flat with round shoulders
    lean: float = 0.0            # highest towards one side (-1..1)
    k: float = .007              # softness of the groove towards its neighbours
    tip: float = .024            # thickness left at the free end; the underside curls up to it


def strands(locks, shell, form=hairform, r=.011, hem=None, pressed=False):
    """hair as one carved mass: every strand is a pillow measured along the surface of the head (sideways) and above it (height),
    so it follows the skull however wide it is, and grooves are as deep as the strands are fat.
    pressed = worn under something: strands are squeezed lower where they are too full, so every lock keeps its shape and tip.
    hem(P) > 0 trims the ends in one clean, rounded line"""
    L = []
    for l in locks:
        a = np.array(l.path, float)
        c = sdf.bezier(on_form(a[:, 0], a[:, 1], 0, form)[0], 40)
        c = sdf.project(form, c, 4, .03)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); s /= s[-1]
        u = np.linspace(0, 1, 24)
        c = np.stack([np.interp(u, s, c[:, i]) for i in range(3)], 1)
        g = lambda v: sdf.sample_smooth(v, 24) if len(v) > 2 else sdf.sample(v, 24)
        n = unit(sdf.grad(form, c, .004)); T = unit(np.gradient(c, axis=0))
        L.append((c, np.maximum(g(l.w), .002), g(l.h), g(l.o), unit(np.cross(T, n)), l))

    def f(P):
        d = shell(P)
        q = form(P)
        m = np.where((q < .16) & (q > -.05))[0]
        if len(m) == 0:
            return d
        Q, qm = P[m], q[m]
        foot = Q - unit(sdf.grad(form, Q, .003)) * qm[:, None]
        dm = d[m]
        lim = room(Q) - .003 if pressed else None
        for c, w, h, o, B, l in L:
            pad = w.max() + .05
            k = np.where(((foot > c.min(0) - pad) & (foot < c.max(0) + pad)).all(1))[0]
            if len(k) == 0:
                continue
            X, qk = foot[k], qm[k]
            best, bw, bh, bo, bx, bt = np.full(len(k), 9.), *(np.zeros(len(k)) for _ in range(5))
            for i in range(23):
                ab = c[i + 1] - c[i]
                t = np.clip(((X - c[i]) @ ab) / (ab @ ab), 0, 1)
                e = X - c[i] - t[:, None] * ab
                di = np.linalg.norm(e, axis=1)
                wi = w[i] + (w[i + 1] - w[i]) * t
                b = di - wi < best
                best[b] = (di - wi)[b]; bw[b] = wi[b]; bh[b] = (h[i] + (h[i + 1] - h[i]) * t)[b]; bo[b] = (o[i] + (o[i + 1] - o[i]) * t)[b]
                bx[b] = (np.sign(e @ B[i]) * di / wi)[b]; bt[b] = (i + t[b]) / 23
            x = np.clip(bx, -1, 1)
            x = np.where(x > l.lean, (x - l.lean) / (1 - l.lean), (x - l.lean) / (1 + l.lean))
            up = l.lift * np.maximum(bt - .5, 0) ** 2 / .25
            top, high = bo + up + bh * (1 - np.abs(x) ** l.p), bo + up + bh
            if pressed:
                top, high = smin(top, lim[k], .016), smin(high, lim[k], .016)
            dl = smax((qk - top) * .9, best * .9, r)
            e_ = smoothstep(.62, 1.0, bt)
            dl = smax(dl, ((high - l.tip) * e_ - .06 * (1 - e_) - qk) * .85, .008)
            dm[k] = smin(dm[k], dl, l.k)
        d[m] = dm if hem is None else smax(dm, hem(Q), .034)
        return d
    return f


def window(P, half, top, low=.30, k=2.8, depth=-.03):
    """the opening the face looks out of: > 0 outside. half = half width, top = its height"""
    zc = (top + low) / 2
    q = ((np.abs(P[:, 0]) / half) ** k + (np.abs(P[:, 2] - zc) / (top - zc)) ** k) ** (1 / k) - 1
    return smax(q * half * .8, P[:, 1] - depth, .02)


def hair_parts(var, make, tris=(3000, 3600), lo=(-.44, -.42, .30), hi=(.44, .46, 1.0), h=.0034, mix=None):
    """two sculpts of one hairdo: pressed under headwear, and full for a bare head ('hairbare')"""
    inside = lambda P: mould(P) < -.012
    f, g = make(pressed=True), make(pressed=False)
    worn = sculpt('hair_' + var, 'head', 'hair', var, 'hair', lambda P: smax(f(P), under_hat(P), .010), lo, hi, tris[0], h, slot2='hairTip', mix=mix, soft=.005,
                  cut=lambda P: inside(P) | (polar(P, (0, .008, .60), tilt(6, 10))[1] < math.radians(34)),             # every headwear covers the crown
                  weight=lambda P: np.where(P[:, 2] > hatline(P) + .05, .06, .45))
    bare = sculpt('hairbare_' + var, 'head', 'hairbare', var, 'hair', g, lo, hi, tris[1], h, cut=inside, slot2='hairTip', mix=mix, soft=.005)
    return [worn, bare]


def pad(q, lat, th, r=None):
    """a soft slab lying on any surface: q = distance above that surface, lat = signed distance to its outline (negative = inside)"""
    r = np.minimum(th * .48, .014) if r is None else np.minimum(r, th * .49)
    u, w = lat + r, np.abs(q - th / 2) - th / 2 + r
    return np.hypot(np.maximum(u, 0), np.maximum(w, 0)) + np.minimum(np.maximum(u, w), 0) - r


def loop(pts, smooth=9):
    """closed smooth function of an angle in degrees through (angle, value) points"""
    a = np.array(sorted((p % 360, v) for p, v in pts), float)
    x = np.r_[a[-2:, 0] - 360, a[:, 0], a[:2, 0] + 360]
    y = np.r_[a[-2:, 1], a[:, 1], a[:2, 1]]
    g = np.arange(-30, 391)
    t = np.interp(g, x, y)
    k = np.hanning(2 * smooth + 3)[1:-1]
    t = np.convolve(np.pad(t, smooth, mode='edge'), k / k.sum(), 'valid')
    return lambda q: np.interp(np.asarray(q) % 360, g, t)


def polar(P, c, R):
    """angle around an axis (degrees, 0 = front, + = chef's left) and angle away from it (radians)"""
    q = (P - V(*c)) @ np.asarray(R)
    return np.degrees(np.arctan2(q[:, 0], -q[:, 1])) % 360, np.arctan2(np.hypot(q[:, 0], q[:, 1]), q[:, 2])


def tilt(back, side=0.0, turn=0.0):
    """headwear axes tilted back / to the chef's left (degrees); columns = local x, y, z"""
    return sdf.rot((0, 0, 1), math.radians(turn)) @ sdf.rot((0, 1, 0), math.radians(side)) @ sdf.rot((1, 0, 0), -math.radians(back))
