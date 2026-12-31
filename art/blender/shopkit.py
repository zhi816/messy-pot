"""Rooms for the shops: walls that follow a floor plan, windows, counters that can bend. Used by shops.py; nothing here knows a level.

A room is an outline (cells, clockwise seen from above, starting anywhere) whose corners may be cut or round. Every stretch of it is a `Line` or an `Arc` with
one method, at(u, d): the point u metres along the wall and d metres into the room. Things on a wall are drawn flat (x along, y up, z towards you) and
bent onto it with `hang`, so a window works the same on a straight wall and on a round one, and neighbours always share their edge.

World like the rest of art/blender: metres, z up, the camera looks from -y. Cells: x to the right, z towards the camera, (0, 0) = back left corner of the map.
"""
import math
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import dining
from dining import P_, LIGHT, Q, T, cap, disc, lathe, move, post, rect, rope, skin, slab, solid, turn
from doors import FACE, box
from sdf import V, unit, smoothstep

TH = .16                # how thick a wall is
TOP = .52               # counter height, where the game puts things down
UP = V(0, 0, 1)


# ------------------------------------------------------------------ stretches of wall
class Line:
    """from a to b, the room on the right hand side"""
    def __init__(s, a, b):
        s.a, s.b = np.asarray(a, float), np.asarray(b, float)
        s.L = float(np.linalg.norm(s.b - s.a))
        s.t = (s.b - s.a) / s.L
        s.n = np.array([s.t[1], -s.t[0]])
        s.e = [0., 0.]                                       # mitre at both ends
        s.t0 = s.t1 = s.t

    def dirs(s, u):
        k = np.ones(np.shape(u) + (1,))
        return k * np.r_[s.t, 0], k * np.r_[s.n, 0]

    def at(s, u, d=0.0):
        u, d = np.broadcast_arrays(np.asarray(u, float), np.asarray(d, float))
        w = u + np.where(np.abs(u) < 1e-6, s.e[0] * d, 0) + np.where(np.abs(u - s.L) < 1e-6, s.e[1] * d, 0)
        return s.a + s.t * w[..., None] + s.n * d[..., None]

    def steps(s, h):
        return np.linspace(0, s.L, max(int(math.ceil(s.L / h)), 1) + 1)


class Arc(Line):
    """round corner. side = 1: turns to the right, hollow seen from the room; -1: bulges into it"""
    def __init__(s, c, r, a0, turn_, side):
        s.c, s.r, s.a0, s.side, s.L = np.asarray(c, float), r, a0, side, abs(turn_) * r
        s.e = [0., 0.]
        s.t0, s.t1 = (s.dirs(np.array(u))[0][:2] for u in (0., s.L))

    def dirs(s, u):
        a = s.a0 - s.side * np.asarray(u, float) / s.r
        rad = np.stack([np.cos(a), np.sin(a), a * 0], -1)
        return np.stack([np.sin(a), -np.cos(a), a * 0], -1) * s.side, -rad * s.side

    def at(s, u, d=0.0):
        u, d = np.broadcast_arrays(np.asarray(u, float), np.asarray(d, float))
        t, n = s.dirs(u)
        w = np.where(np.abs(u) < 1e-6, s.e[0] * d, 0) + np.where(np.abs(u - s.L) < 1e-6, s.e[1] * d, 0)
        return s.c - n[..., :2] * s.side * s.r + n[..., :2] * d[..., None] + t[..., :2] * w[..., None]

    def steps(s, h):
        k = max(int(math.ceil(s.L / h)), int(math.ceil(s.L / s.r / math.radians(Q(7, getattr(s, 'deg', 15))))), 1)
        return np.linspace(0, s.L, k + 1)


def link(prims, closed=True):
    """cut both ends of every stretch so that offsets meet at the corners"""
    for i, p in enumerate(prims):
        q = prims[(i + 1) % len(prims)]
        if not closed and i == len(prims) - 1:
            break
        n1, n2 = (np.array([t[1], -t[0]]) for t in (p.t1, q.t0))
        m = (n1 + n2) / max(1 + n1 @ n2, .2)
        p.e[1], q.e[0] = float(m @ p.t1), float(m @ q.t0)
    return prims


def outline(pts, closed=True):
    """[(x, y, r)] in metres, clockwise -> stretches. r = 0 keeps the corner. Returns (prims, for every prim the index of its corner, 'line' or 'arc').
    closed=False: a wall with two free ends, such as one that starts and stops at a doorway"""
    n, prims, who = len(pts), [], []
    P = [np.array(p[:2], float) for p in pts]
    cut = []
    for i in range(n):
        a, b = unit((P[i] - P[i - 1])[None])[0], unit((P[(i + 1) % n] - P[i])[None])[0]
        th = math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)                                # < 0 = to the right
        r = pts[i][2] if len(pts[i]) > 2 and (closed or 0 < i < n - 1) else 0
        cut.append((abs(math.tan(th / 2)) * r, th, r, a, b))
    for i in range(n):
        k, th, r, a, b = cut[i]
        if r:
            side = 1 if th < 0 else -1
            s = P[i] - a * k
            c = s + np.array([a[1], -a[0]]) * r * side
            prims.append(Arc(c, r, math.atan2(*(s - c)[::-1]), th, side)); who.append((i, 'arc'))
        if not closed and i == n - 1:
            break
        s, e = P[i] + b * k, P[(i + 1) % n] - b * cut[(i + 1) % n][0]
        if np.linalg.norm(e - s) > 1e-4:
            prims.append(Line(s, e)); who.append((i, 'line'))
    return link(prims, closed), who


def other_side(prims, d=TH):
    """the same wall seen from outside, d metres back"""
    out = []
    for p in prims[::-1]:
        if isinstance(p, Arc):
            q = Arc(p.c, p.r + p.side * d, p.a0 - p.side * p.L / p.r, p.L / p.r, -p.side)
        else:
            q = Line(p.at(p.L, -d), p.at(0., -d))
        out.append(q)
    return out


def hang(prim, parts, u=0.0, z=0.0, d=0.0):
    """flat drawing -> on the wall"""
    out = []
    for p in move(parts):
        t, n = prim.dirs(u + p.v[:, 0])
        q = prim.at(u + p.v[:, 0], d + p.v[:, 2])
        nn = t * p.n[:, :1] + n * p.n[:, 2:3] + UP * p.n[:, 1:2]
        p.v, p.n = np.c_[q, z + p.v[:, 1]], nn
        out.append(p)
    return out


def run(prim, us, prof, slot, z=0.0, mix=None, tilt=None):
    """a moulding: profile [(d, height, normal into the room, normal up)] carried along the wall. z: a number or one per step; tilt: slope of a stepped-down top"""
    us = np.asarray(us, float)
    z = np.broadcast_to(np.asarray(z, float), us.shape)
    t, n = prim.dirs(us)
    c, s = (np.ones(len(us)), np.zeros(len(us))) if tilt is None else (np.cos(tilt), np.sin(tilt))
    G, N = [], []
    for d, h, a, b in prof:
        q = prim.at(us, d)
        off = -h * s
        off[[0, -1]] = 0
        G.append(np.c_[q + t[:, :2] * off[:, None], z + h * c + (0 if tilt is None else np.where(np.arange(len(us)) % (len(us) - 1) == 0, h - h * c, 0))])
        N.append(n * a + (UP * c[:, None] - t * s[:, None]) * b)
    return skin(slot, G, N, mix, False)


def end(prim, u, prof, slot, z=0.0, side=1, mix=None):
    """closes a moulding that stops in the open; prof as in run()"""
    t, _ = prim.dirs(np.array(u))
    p = np.array([[*prim.at(np.array(u), d), z + h] for d, h, *_ in prof])
    return cap(slot, p, t * side, mix)


# ------------------------------------------------------------------ openings
class Hole:
    """a window or doorway: u = middle, w wide, from z0 to z1; rise = how much of that is a rounded top (w / 2 = half circle)"""
    def __init__(s, u, w, z0, z1, rise=0.0, bars=(2, 2), style='trim', sill=True, glass=True, depth=TH):
        s.u, s.w, s.z0, s.z1, s.rise, s.bars, s.style, s.sill, s.glass, s.depth = u, w, z0, z1, rise, bars, style, sill, glass, depth

    def half(s, z, i=0.0):
        """half the width at a height"""
        w, h, sp = s.w / 2 - i, max(s.rise - i, 1e-6), s.z1 - s.rise
        if z <= sp or not s.rise:
            return w if s.z0 + i <= z <= s.z1 - i else 0
        return w * math.sqrt(max(1 - ((z - sp) / h) ** 2, 0)) if z < sp + h else 0

    def top(s, x):
        return s.z1 if not s.rise else s.z1 - s.rise + s.rise * np.sqrt(np.clip(1 - (np.asarray(x) / (s.w / 2)) ** 2, 0, 1))

    def cols(s, bend=False):
        """where the wall above it needs points"""
        if s.rise:
            return s.u + s.w / 2 * np.cos(np.linspace(math.pi, 0, Q(18, 8) + 1))
        return s.u + np.linspace(-s.w / 2, s.w / 2, (Q(5, 3) if bend else 1) + 1)

    def O(s, bend=False):
        """outline from the bottom right corner up and over, for solid()"""
        x = s.cols(bend)[::-1] - s.u

        def f(i=0.0):
            w, h, sp = s.w / 2 - i, max(s.rise - i, 0), s.z1 - s.rise
            q = [(w, s.z0 + i, 1, 0)]
            if s.rise:
                a = np.linspace(0, math.pi, len(x))
                q += [(w * math.cos(b), sp + h * math.sin(b), math.cos(b) * max(h, .001) / max(h, w), math.sin(b) * w / max(h, w)) for b in a]
            else:
                q += [(w, s.z1 - i, 1, 0)] + [(k * w / (s.w / 2), s.z1 - i, 0, 1) for k in x] + [(-w, s.z1 - i, -1, 0)]
            q += [(-w, s.z0 + i, -1, 0)] + [(k * w / (s.w / 2), s.z0 + i, 0, -1) for k in x[::-1]]
            q = np.array(q)
            return q[:, :2], unit(q[:, 2:])
        return f


FRAME = lambda: Q([(-.046, 0, 1, 0), (-.046, .020, 1, .3), (-.038, .030, .4, 1), (-.004, .030, -.3, 1), (.008, .020, -1, .4), (.008, -.050, -1, 0)], [(-.046, 0, 1, .1), (-.040, .028, .3, 1), (.008, .022, -.6, .8), (.008, -.050, -1, 0)])


def window(h, bend=False):
    """frame, reveal, bars and sill, drawn flat around the middle of the opening. Returns (solid parts, glass parts)"""
    O = h.O(bend)
    out = [solid(h.style, O, FRAME())]
    out.append(solid('reveal', O, [(.008, -.050, -1, 0), (.008, -h.depth, -1, 0)], .4))
    nx, nz = h.bars
    b, y, sp = Q(.024, .026), -.052, h.z1 - h.rise
    for i in range(1, nx):
        x = -h.w / 2 + h.w * i / nx
        zt = float(h.top(x))
        out += box(h.style, b, zt - h.z0, .030, x, (zt + h.z0) / 2, y, .006, 1)
    for i in range(1, nz):
        z = h.z0 + (sp - h.z0 + (h.rise * .15 if h.rise else 0)) * i / (nz - (1 if h.rise else 0)) if h.rise else h.z0 + (h.z1 - h.z0) * i / nz
        w = h.half(z)
        for a in range(nx):                                             # one piece per pane, so that it follows a round wall
            x0, x1 = -w + 2 * w * a / nx, -w + 2 * w * (a + 1) / nx
            out += box(h.style, x1 - x0, b, .026, (x0 + x1) / 2, z, y, .006, 1)
    if h.sill:
        out += box(h.style, h.w + .150, .040, .085, 0, h.z0 - .030, -.004, .010)
    glass = []
    if h.glass:
        p = O(.0)[0]
        glass.append(cap('glass', np.c_[p, np.full(len(p), -.045)], mix=lambda v: smoothstep(h.z1, h.z0, v[:, 1])))
        w, k = h.w, h.z1 - h.z0
        for x, e in ((-.20, .055), (-.055, .022)):                       # slanting shine
            q = [(w * x, h.z0 + k * .20), (w * x + e, h.z0 + k * .20), (w * x + e + k * .24, h.z0 + k * .62), (w * x + k * .24, h.z0 + k * .62)]
            glass.append(cap('shine', np.c_[np.clip([a for a, _ in q], -w / 2 + .02, w / 2 - .02), [c for _, c in q], np.full(4, -.040)]))
    return out, glass


# ------------------------------------------------------------------ walls
def spans(us, holes):
    """[(columns, hole or None)]: the wall split at its openings"""
    out, a = [], us[0]
    for h in sorted(holes, key=lambda h: h.u):
        lo, hi = h.u - h.w / 2, h.u + h.w / 2
        out.append((np.unique(np.r_[a, us[(us > a + .03) & (us < lo - .03)], lo]), None))
        out.append((h.cols(), h)); a = hi
    out.append((np.unique(np.r_[a, us[us > a + .03]]), None))
    return [(c, h) for c, h in out if len(c) > 1 and c[-1] - c[0] > 1e-5]


def sheet(prim, us, z0, z1, slot, holes=(), rows=(), d=0.0, mix=None, bend=False):
    """a plain wall surface with openings. z1: number or function of u. rows: extra heights (same on the whole wall, so nothing splits)"""
    top = z1 if callable(z1) else (lambda u: np.full(np.shape(u), float(z1)))
    out = []
    for c, h in spans(us, holes):
        if h is not None:
            c = h.cols(bend)
        zones = [(lambda u: np.full(len(u), float(z0)), top)] if h is None else [(lambda u: np.full(len(u), float(z0)), lambda u: np.full(len(u), h.z0)), (lambda u: h.top(u - h.u), top)]
        for lo, hi in zones:
            b = hi(c); a = np.minimum(lo(c), b)
            if (b - a).max() < 1e-4:
                continue
            zs = [a] + [np.clip(np.full(len(c), r), a, b) for r in sorted(rows)] + [b]
            _, n = prim.dirs(c)
            q = prim.at(c, d)
            out.append(skin(slot, [np.c_[q, z] for z in zs], [n] * len(zs), mix, False))
    return out


def tiles(prim, z0, z1, kind, holes=(), top=None, seed=1, L=None, u0=0.0):
    """bricks, wall tiles or upright boards standing a little proud of the wall, cut around the openings"""
    rng, out = np.random.default_rng(seed), []
    w, h, gap, lift, slots, shift = {'brick': (.215, .088, .014, .012, ('brick', 'brick', 'brickB'), .5), 'tile': (.150, .150, .010, .007, ('tile', 'tileB'), 0), 'board': (.170, 9, .010, .016, ('wain', 'wainB'), 0),
                                     'subway': (.200, .100, .010, .008, ('tile', 'tile', 'tileB'), .5)}[kind]
    L = L or prim.L
    rows = 1 if h > 5 else max(int(round((z1 - z0) / h)), 1)
    h = (z1 - z0) / rows
    m = max(int(round((L - u0) / w)), 1)
    w = (L - u0) / m
    for r in range(rows):
        a, b = z0 + r * h + gap / 2, z0 + (r + 1) * h - (gap / 2 if rows > 1 else 0)
        for i in range(-1, m + 1):
            x0 = u0 + (i + (shift if r % 2 else 0)) * w + gap / 2
            x1 = x0 + w - gap
            x0, x1 = max(x0, u0 + gap / 2), min(x1, L - gap / 2)
            if x1 - x0 < .03:
                continue
            bits, tint = [(x0, x1)], rng.uniform(0, 1)
            for q in holes:
                k = max(q.half(z) for z in np.linspace(a, b, 5))
                if k:
                    k += .02
                    bits = [c for lo, hi in bits for c in ((lo, min(hi, q.u - k)), (max(lo, q.u + k), hi)) if c[1] - c[0] > .03]
            for lo, hi in bits:
                t0, t1 = (b, b) if top is None else (np.minimum(b, top(np.array([lo, hi])) - .004))
                if min(t0, t1) - a < .012:
                    continue
                s = slots[(i + r) % 2] if kind in ('tile', 'board') else slots[int(rng.integers(0, 3))]
                mix = tint * (.55 if kind == 'brick' else .25)
                if LIGHT[0]:
                    out += hang(prim, [cap(s, [(lo, a, lift), (hi, a, lift), (hi, t1, lift), (lo, t0, lift)], mix=mix)])
                else:
                    e = .006
                    O = lambda i, lo=lo, hi=hi, a=a, t0=t0, t1=t1: (np.array([(lo + i, a + i), (hi - i, a + i), (hi - i, t1 - i), (lo + i, t0 - i)]), unit(np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)))
                    out += hang(prim, [solid(s, O, [(0, 0, 1, .1), (0, lift - e * .6, .8, .5), (e, lift, .3, 1)], mix), cap(s, np.c_[O(e)[0], np.full(4, lift)], mix=mix)])
    return out


def shiplap(prim, us, z0, z1, n, slot='wain', holes=(), mix=.0):
    """lying boards, each one lapping over the one below"""
    out, h = [], (z1 - z0) / n
    for i in range(n):
        a, b = z0 + i * h, z0 + (i + 1) * h
        prof = Q([(.004, 0, 0, -1), (.018, .002, .6, -1), (.021, .012, 1, 0), (.012, h, 1, .1)], [(.004, 0, 0, -1), (.021, .004, 1, 0), (.012, h, 1, .1)])
        out.append(run(prim, us, prof, slot, a, mix=lambda v, a=a, h=h: mix + .45 * smoothstep(a + h * .75, a + h, v[:, 2])))
    return out


COPING = lambda: Q([(.0, -.004, 1, 0), (.030, -.004, 1, -.3), (.030, .022, 1, .2), (.018, .038, .5, 1), (-TH - .018, .038, -.5, 1), (-TH - .030, .022, -1, .2), (-TH - .030, -.004, -1, -.3)],
                   [(.028, -.010, 1, -.1), (.026, .026, .8, .4), (.014, .038, .3, 1), (-TH - .016, .038, -.4, 1), (-TH - .028, -.010, -1, 0)])


def coping(prim, us, top, slot='cap'):
    """the cut top of the wall: a board all the way round, it shows how thick the wall is"""
    z = top(us)
    s = np.gradient(z, us) if len(us) > 1 else z * 0
    s[[0, -1]] = 0
    return run(prim, us, COPING(), slot, z, tilt=np.arctan(s))


def ribbon(pts, h):
    """outline of a counter that follows a curve, h to both sides, with round ends"""
    p = np.asarray(pts, float)
    t = unit(np.gradient(p, axis=0)); n = np.stack([t[:, 1], -t[:, 0]], 1)
    k = Q(14, 6)
    a = lambda d: np.arctan2(d[1], d[0])
    e1 = np.linspace(-math.pi / 2, math.pi / 2, k + 1)[1:-1] + a(t[-1])
    e0 = np.linspace(math.pi / 2, 3 * math.pi / 2, k + 1)[1:-1] + a(t[0])
    c = lambda e: np.stack([np.cos(e), np.sin(e)], 1)
    q = np.vstack([p + n * h, p[-1] + c(e1) * h, (p - n * h)[::-1], p[0] + c(e0) * h])
    m = np.vstack([n, c(e1), -n[::-1], c(e0)])
    return lambda i=0.0: (q - m * i, m)


def plan(pts, step=None):
    """outline of a counter from its corners [(x, y, r)], anticlockwise; corners may point inwards. Call it with an inset"""
    n = len(pts)
    P = [np.array(p[:2], float) for p in pts]
    C, E = [], []
    for i in range(n):
        a, b = unit((P[i] - P[i - 1])[None])[0], unit((P[(i + 1) % n] - P[i])[None])[0]
        th = math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)
        r = pts[i][2] if len(pts[i]) > 2 else 0
        g = max(int(round(abs(th) / math.radians(Q(12, 24)))), 1) if r else 1
        C.append((a, b, th, r, g))
        L = np.linalg.norm(P[(i + 1) % n] - P[i])
        E.append(np.arange(step, L - step * .6, step) / L if step else [])

    def O(i=0.0):
        rows, m = [], []
        for k, (a, b, th, r, g) in enumerate(C):
            na, nb, s = np.array([a[1], -a[0]]), np.array([b[1], -b[0]]), 1 if th > 0 else -1
            p = P[k] - (na + nb) / max(1 + na @ nb, .2) * i                     # the corner itself moves along its mitre
            q = max(r - s * i, 0) if r else 0                                   # and its radius shrinks, or grows where it points inwards
            c = p - a * abs(math.tan(th / 2)) * q - na * q * s
            for e in np.linspace(0, th, g + 1):
                d = na * math.cos(e) + np.array([-na[1], na[0]]) * math.sin(e)
                rows.append((k, c + d * q * s)); m.append(d)
        out, nn = [], []
        for j, (k, p) in enumerate(rows):
            out.append(p); nn.append(m[j])
            k2, p2 = rows[(j + 1) % len(rows)]
            if k2 != k:                                                         # points along the edge, for shading
                out += [p + (p2 - p) * t for t in E[k]]; nn += [np.array([C[k][1][1], -C[k][1][0]])] * len(E[k])
        return np.array(out), np.array(nn)
    return O


def lid(slot, p, z, mix=None, up=1):
    """a flat top of any outline"""
    v = np.c_[np.asarray(p, float), np.full(len(p), z)]
    f = np.array(tessellate_polygon([[Vector(q) for q in v]]))
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, 2]
    f = np.where((c * up < 0)[:, None], f[:, ::-1], f)[np.abs(c) > 1e-10]
    return P_(slot, v, f, np.repeat(V(0, 0, up)[None], len(v), 0), mix(v) if callable(mix) else mix)


def counter(O, doors=(), top='top', body='cab', front='cabDoor', legs=True):
    """counter with one continuous top. O = plan() or ribbon(); doors = [(x, y, which way it looks in degrees, width)]"""
    r = .022
    a = np.linspace(0, math.pi / 2, Q(4, 2))
    out = [solid('kick', O, [(.080, .0, 1, 0), (.080, .062, 1, 0)], .5),
           solid(body, O, [(.050, .056, .6, -1), (.042, .064, 1, 0), (.042, TOP - .060, 1, 0)], lambda v: .55 * smoothstep(.22, .06, v[:, 2])),
           solid(top, O, [(.034, TOP - .066, .2, -1), (.006, TOP - .066, .8, -.6), (0, TOP - .056, 1, 0)] + [(r * (1 - math.cos(x)), TOP - r + r * math.sin(x), math.cos(x), math.sin(x)) for x in a], lambda v: .6 * smoothstep(TOP - .03, TOP - .06, v[:, 2])),
           lid(top, O(r)[0], TOP)]
    for x, y, yaw, w in doors:
        g = box(front, w, .290, .014, 0, .262, 0, .012, Q(3, 1))
        g += [lathe('knob', Q([(.010, .012), (.010, .022), (.021, .030), (.021, .040), (.012, .047), (0, .049)], [(.018, .014), (.018, .042), (0, .046)])[::-1], Q(14, 5), (w / 2 - .075, .345, 0))]
        out += move(g, turn(math.radians(yaw)) @ FACE, (x, y, 0))
    return out


def slats(O, z0, z1, d, pitch=.12, slot='cab', gap=.008):
    """upright boards all the way round a counter, d inside its outline"""
    p, m = O(d)
    q = np.vstack([p, p[:1]]); mm = np.vstack([m, m[:1]])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    n = int(round(L[-1] / pitch))
    f = lambda u: (np.stack([np.interp(u, L, q[:, k]) for k in (0, 1)], 1), unit(np.stack([np.interp(u, L, mm[:, k]) for k in (0, 1)], 1)))
    out = [solid(slot + 'Deep', lambda i=0.: O(d + .006 + i), [(0, z0, 1, 0), (0, z1, 1, 0)], .3)]
    for i in range(n):
        u = np.linspace(L[-1] * i / n + gap / 2, L[-1] * (i + 1) / n - gap / 2, Q(3, 2))
        a, k = f(u)
        nn = np.c_[k, np.zeros(len(u))]
        out.append(skin(slot, [np.c_[a, np.full(len(u), z0)], np.c_[a, np.full(len(u), z1)]], [nn, nn], np.r_[np.full(len(u), .55), np.full(len(u), .05 + .22 * (i % 2))], False))
    return out


def shade(p, m, w=.16, z=.0022):
    """soft contact shadow on the floor along an edge: mix 0 = dark, 1 = gone. p = points, m = which way it fades"""
    p, m = np.asarray(p, float), np.asarray(m, float)
    k = [(0, 0), (.35, .55), (1, 1)] if not LIGHT[0] else [(0, .1), (1, 1)]
    return skin('shade', [np.c_[p + m * w * a, np.full(len(p), z)] for a, _ in k], np.tile(V(0, 0, 1), (len(k), len(p), 1)), np.repeat([b for _, b in k], len(p)), False)


def floor_pad(slot, prims, z, d=0.0):
    """one flat sheet under the floor tiles: the joints between them"""
    p = np.vstack([q.at(q.steps(9))[:-1] if isinstance(q, Arc) else q.at(np.array([0.]), d) for q in prims])
    return lid(slot, p, z)
