"""Everything that stands in, hangs on or lies around a shop. Used by shops.py; every shop picks from here, so a new level is a plan and a list, not new models.

Two ways of drawing:  standing parts have their origin on the floor, front = -y, up = z.  `flat` parts are for a wall: x along it, y up, z off the wall (shopkit.hang bends them on).
stand_up() and lay() turn one into the other. Colours are slot names; the shop decides what they look like.
"""
import math
import numpy as np
import sdf
from sdf import V, unit, smoothstep
from chef_body import curve
from dining import LIGHT, P_, Q, cap, disc, lathe, move, post, rect, rope, skin, slab, solid, turn
from doors import FACE, box

stand_up = lambda parts, t=(0, 0, 0): move(parts, FACE, t)
lay = lambda parts, t=(0, 0, 0): move(parts, FACE.T, t)
dark = lambda z0, z1, k=.6: (lambda v: k * smoothstep(z1, z0, v[:, 2]))


def blob(slot, c, r, m=None, k=None, low=-.55, mix=None, lump=0.0, seed=0):
    """egg shape, open underneath from `low` (-1 = whole)"""
    r = np.broadcast_to(np.asarray(r, float), 3)
    m, k = m or Q(18, 7), k or Q(8, 3)
    t = np.linspace(0, math.acos(low), k + 1)
    a = np.arange(m) / m * math.tau + seed
    D = np.array([[(math.sin(b) * math.cos(q), math.sin(b) * math.sin(q), math.cos(b)) for q in a] for b in t])
    w = 1 + (lump * (np.sin(D[..., 0] * 5 + seed * 3) + np.sin(D[..., 1] * 6 + seed) + np.sin(D[..., 2] * 5 + seed * 2)) / 3 if lump else 0) * np.ones(D.shape[:2])
    G = D * r * w[..., None] + V(*c)
    zz = lambda v: (np.clip((c[2] + r[2] * .55 - v[:, 2]) / (r[2] * 1.5), 0, 1) if mix is None else mix(v) if callable(mix) else np.full(len(v), float(mix)))
    return skin(slot, G, D / r, zz)


def quad(slot, p, n=None, mix=None):
    p = np.asarray(p, float)
    c = np.cross(p[1] - p[0], p[2] - p[0])
    n = c if n is None else V(*n)
    f = np.array([(0, 1, 2), (0, 2, 3)])
    return P_(slot, p, f if c @ n > 0 else f[:, ::-1], np.repeat(unit(n[None]), 4, 0), mix)


def line(slot, pts, w, z, mix=None):
    """a painted stroke, drawn flat at height z off the wall"""
    p = np.asarray(pts, float)
    d = unit(np.gradient(p, axis=0)) * w / 2
    a, b = p + np.stack([-d[:, 1], d[:, 0]], 1), p - np.stack([-d[:, 1], d[:, 0]], 1)
    return skin(slot, [np.c_[a, np.full(len(p), z)], np.c_[b, np.full(len(p), z)]], np.tile(V(0, 0, 1), (2, len(p), 1)), mix, False)


def ring2(slot, c, r, w, z, a0=0., a1=math.tau, mix=None, n=None):
    t = np.linspace(a0, a1, (n or Q(28, 10)) + 1)
    return line(slot, np.stack([np.cos(t) * r + c[0], np.sin(t) * r + c[1]], 1), w, z, mix)


def dot(slot, c, r, z, n=None, mix=None):
    return cap(slot, np.c_[disc(r, n or Q(14, 6), c)(0)[0], np.full(n or Q(14, 6), z)], mix=mix)


# ------------------------------------------------------------------ green things
def tuft(n, r, h, slot='leaf', seed=0, wide=.42, at=(0, 0, 0), droop=.35):
    """a rosette of pointed leaves"""
    out = []
    for i in range(Q(n, max(n * 2 // 3, 4))):
        a = i * 2.399963 + seed
        k = (i + .5) / n
        d = V(math.cos(a), math.sin(a), 0)
        L, z = r * (.55 + .45 * k), h * (1 - .55 * k)
        p = V(*at) + d * r * .06
        q = [p, p + d * L * .55 + V(0, 0, z * .85), p + d * L + V(0, 0, z * (1 - droop) * .8)]
        c = curve(q, Q(6, 3)); t = np.linspace(0, 1, len(c))
        w = r * wide * np.sin(np.pi * np.clip(t * .86 + .10, 0, 1)) ** .8 * .5; w[-1] = 0
        s = np.cross(d, V(0, 0, 1))
        g = unit(np.gradient(c, axis=0)); nn = np.cross(s, g) * -1
        nn = np.where((nn[:, 2] < 0)[:, None], -nn, nn)
        fold = V(0, 0, 1) * .10
        G = [c + s * w[:, None] + fold * w[:, None], c, c - s * w[:, None] + fold * w[:, None]] if not LIGHT[0] else [c + s * w[:, None], c - s * w[:, None]]
        N = [nn - s * .35, nn, nn + s * .35] if not LIGHT[0] else [nn - s * .2, nn + s * .2]
        o = skin(slot, G, N, np.tile(.75 - .75 * t, len(G)), False)
        out.append(o)
        if not LIGHT[0]:
            out.append(P_(slot, o.v - o.n * .001, o.f[:, ::-1], -o.n, .8))
    return out


def bush(spots, slot='leaf', lump=.10):
    """clipped greenery out of round lumps: [(x, y, z, r)]"""
    return [blob(slot, (x, y, z), (r, r, r * .92), lump=lump, seed=i * 1.7, m=Q(13, 8), k=Q(5, 3), low=-.75) for i, (x, y, z, r) in enumerate(spots)]


def hedge(L, d=.30, h=.34, slot='leaf', step=.30, seed=0):
    """a clipped hedge: one soft block with an uneven skin"""
    n, m = max(int(round(L / Q(.09, .24))), 3), Q(11, 6)
    a = np.linspace(math.radians(-14), math.radians(194), m)
    x = np.linspace(-L / 2, L / 2, n + 1)
    k = np.sqrt(np.clip(1 - (np.abs(x) / (L / 2)) ** (Q(14, 9) * L), .22, 1))
    sq = lambda c: np.sign(c) * np.abs(c) ** .62
    G, N = [], []
    for i, q in enumerate(x):
        w = 1 + .045 * np.sin(q * 11 + a * 2.2 + seed) + .040 * np.sin(q * 19 - a * 3.1 + seed * 2)
        G.append(np.stack([np.full(m, q * (1 if 0 < i < n else .985)), sq(np.cos(a)) * d / 2 * k[i] * w, h * .5 + sq(np.sin(a)) * h * .5 * k[i] * w], 1))
        N.append(np.stack([np.full(m, 0. if 0 < i < n else np.sign(q) * 1.2), np.cos(a), np.sin(a) + .25], 1))
    G, N = np.array(G), np.array(N)
    out = [skin(slot, G, N, lambda v: .75 * np.clip(1 - v[:, 2] / h, 0, 1) + .12 * (np.sin(v[:, 0] * 23 + v[:, 1] * 17) > 0), False)]
    return out + [cap(slot, G[i], (s, 0, .2), .5) for i, s in ((0, -1), (-1, 1))]


def flowers(spots, slots=('petalA', 'petalB', 'petalC'), r=.030):
    """round blossoms with a heart: [(x, y, z)]"""
    out = []
    for i, (x, y, z) in enumerate(spots):
        q = r * (.85 + .3 * ((i * 7) % 5) / 5)
        out.append(blob(slots[i % len(slots)], (x, y, z), (q, q, q * .62), Q(8, 5), Q(3, 2), low=0.0, mix=lambda v, z=z, q=q: np.clip((z + q * .3 - v[:, 2]) / q, 0, 1)))
        if not LIGHT[0]:
            out.append(blob('gold', (x, y, z + q * .45), (q * .36, q * .36, q * .30), 6, 2, low=0.0, mix=0))
    return out


def tree(h=1.5, r=.46, seed=0, slot='leaf'):
    """street tree: a straight trunk, a round crown out of five lumps"""
    rng = np.random.default_rng(seed)
    out = [lathe('woodDark', Q([(.028, h * .7), (.034, h * .35), (.046, .06), (.062, .0)], [(.030, h * .7), (.055, 0)]), Q(12, 5), mix=dark(0, .3, .5))]
    c = [(0, 0, h - r * .55, r * .82)] + [(math.cos(a) * r * .52, math.sin(a) * r * .52, h - r * (1.0 + rng.uniform(-.08, .12)), r * .60) for a in np.arange(4) * math.tau / 4 + seed]
    return out + [blob(slot, (x, y, z), (q, q, q * .92), Q(20, 11), Q(9, 5), low=-.8, lump=.07, seed=i + seed, mix=lambda v: np.clip((h - .10 * r - v[:, 2]) / (1.5 * r), 0, 1)) for i, (x, y, z, q) in enumerate(c)]


def pot(r=.085, h=.12, slot='pot'):
    return [lathe(slot, Q([(0, h - .012), (r - .014, h - .012), (r - .010, h - .002), (r, h), (r + .004, h - .010), (r, h - .024), (r * .80, .012), (r * .76, 0)],
                          [(0, h - .012), (r - .010, h - .012), (r + .002, h), (r * .76, 0)]), Q(24, 8), mix=dark(0, h * .8, .7))] \
        + [cap('woodDark', np.c_[disc(r - .012, Q(24, 8))(0)[0], np.full(Q(24, 8), h - .010)], mix=.3)]


def pot_plant(kind='leafy', s=1.0, seed=0, slot='pot'):
    """leafy: broad leaves; spike: tall and narrow; ball: a little clipped tree; bloom: flowers; herb: a small cushion"""
    r, h = .085 * s, .125 * s
    out = pot(r, h, slot)
    if kind == 'leafy':
        out += tuft(14, .24 * s, .26 * s, seed=seed, wide=.50, at=(0, 0, h - .02))
    elif kind == 'spike':
        out += tuft(11, .10 * s, .40 * s, 'leafB', seed, .62, (0, 0, h - .02), .05)
    elif kind == 'ball':
        out += [post('woodDark', (0, 0, h - .02), (0, 0, h + .16 * s), .010 * s, .010 * s, Q(8, 4), k=2)] + bush([(0, 0, h + .24 * s, .115 * s)])
    elif kind == 'bloom':
        out += bush([(0, 0, h + .02 * s, .095 * s)])
        out += flowers([(math.cos(i * 2.4) * .062 * s * math.sqrt(i / 4), math.sin(i * 2.4) * .062 * s * math.sqrt(i / 4), h + .108 * s - .012 * i * s) for i in range(Q(8, 6))], r=.032 * s)
    else:
        out += bush([(-.03 * s, .0, h + .015 * s, .052 * s), (.034 * s, .014 * s, h + .020 * s, .050 * s), (.004, -.034 * s, h + .012 * s, .048 * s)], 'leafB')
    return out


def planter(w=.80, d=.24, h=.24, kind='mixed', slot='wood', seed=0):
    """a wooden trough, planted"""
    O = rect(w, d, .020, Q(4, 1))
    out = [solid(slot, O, [(.0, .020, 1, 0), (0, h - .012, 1, .1), (.010, h, .4, 1), (.024, h, -.2, 1), (.030, h - .030, -1, 0)], dark(.0, h * .5, .7)), cap('woodDark', np.c_[O(.028)[0], np.full(len(O(0)[0]), h - .028)], mix=.4)]
    for z in Q((h * .36, h * .68), ()):
        out.append(solid('woodDark', O, [(-.0012, z - .003, 1, 0), (-.0012, z + .003, 1, 0)], .2))
    rng = np.random.default_rng(seed)
    n = max(int(round(w / .15)), 2)
    xs = [(i + .5) / n * (w - .06) - (w - .06) / 2 for i in range(n)]
    out += bush([(x, rng.uniform(-.02, .02), h + .015, .092 + rng.uniform(-.01, .012)) for x in xs])
    if kind == 'mixed':
        out += flowers([(x + rng.uniform(-.05, .05), rng.uniform(-.06, .05), h + .100 + rng.uniform(-.012, .008)) for x in xs for _ in range(Q(3, 2))])
    elif kind == 'herb':
        out = out[:-n] + [q for i, x in enumerate(xs) for q in (tuft(9, .085, .15, 'leafB' if i % 2 else 'leaf', i, .6, (x, 0, h - .03)) if i % 2 else bush([(x, 0, h + .015, .075)]))]
    return out


# ------------------------------------------------------------------ lamps
def lamp_dome(z=1.24, r=.150, cable=1.0):
    """enamel dome on a cable; z = its lower rim"""
    h = r * .80
    p = Q([(r, z), (r + .004, z + .006), (r * .97, z + .018), (r * .86, z + h * .45), (r * .62, z + h * .74), (r * .30, z + h * .90), (r * .20, z + h * .94)], [(r, z), (r * .92, z + h * .34), (r * .58, z + h * .76), (r * .20, z + h * .94)])
    out = [lathe('lamp', p[::-1], Q(36, 12), mix=dark(z, z + h * .6, .55)), lathe('bulb', Q([(r - .004, z + .002), (r * .84, z + h * .42), (r * .55, z + h * .70), (0, z + h * .80)], [(r - .004, z + .002), (r * .6, z + h * .6), (0, z + h * .75)]), Q(24, 10), mix=.35)]
    out[-1].f, out[-1].n = out[-1].f[:, ::-1], -out[-1].n
    out += [lathe('metal', Q([(0, z + h * 1.24), (.012, z + h * 1.24), (.024, z + h * 1.16), (.026, z + h * .96), (.034, z + h * .90)], [(0, z + h * 1.24), (.022, z + h * 1.18), (.032, z + h * .90)]), Q(16, 6)),
            blob('bulb', (0, 0, z + h * .22), (.040, .040, .046), Q(14, 6), Q(8, 4), low=-1, mix=0), post('iron', (0, 0, z + h * 1.2), (0, 0, z + cable), .0055, .0055, Q(8, 3), k=2)]
    return out


def lamp_woven(z=1.16, r=.190, cable=1.0):
    """wide straw hat of a lamp, woven in rings"""
    h, n = r * .62, Q(9, 5)
    t = np.linspace(0, 1, n)
    p = [(r * math.cos(a * 1.30) ** .8 if a else r, z + h * math.sin(a * 1.30) / math.sin(1.30)) for a in t]
    m = Q(40, 14)
    a = np.arange(m) / m * math.tau
    G, N = [], []
    for i, (q, y) in enumerate(p):
        w = 1 + (.018 * np.cos(np.arange(m) * math.pi + i * math.pi) if not LIGHT[0] else 0)
        G.append(np.stack([np.cos(a) * q * w, np.sin(a) * q * w, np.full(m, y)], 1)); N.append(np.stack([np.cos(a) * math.cos(t[i] * 1.2), np.sin(a) * math.cos(t[i] * 1.2), np.full(m, .25 + math.sin(t[i] * 1.2))], 1))
    mix = np.array([[.15 + .55 * ((i + j) % 2) for j in range(m)] for i in range(n)]).ravel()
    out = [skin('lamp', G, N, mix)]
    c = np.stack([np.cos(a) * r, np.sin(a) * r, np.full(m, z)], 1)
    out.append(rope('rope', c, np.repeat(V(0, 0, 1)[None], m, 0), .010, Q(8, 4), mix=.2))
    out += [lathe('woodPale', Q([(0, z + h + .034), (.018, z + h + .034), (.030, z + h + .022), (p[-1][0] + .008, z + h - .004)], [(0, z + h + .034), (.024, z + h + .030), (p[-1][0] + .008, z + h - .004)]), Q(18, 7)),
            blob('bulb', (0, 0, z + h * .20), (.046, .046, .050), Q(14, 6), Q(8, 4), low=-1, mix=0), post('rope', (0, 0, z + h + .02), (0, 0, z + cable), .0075, .0075, Q(8, 3), k=2, mix=.4)]
    return out


# ------------------------------------------------------------------ posts
def pillar(h, w=.150, slot='wood', foot=True):
    """square timber with a stone foot and a small capital"""
    O = rect(w, w, .014, Q(4, 1))
    out = [solid(slot, O, [(0, .08 if foot else 0, 1, 0), (0, h - .06, 1, 0)], dark(.05, .4, .5))]
    out += slab('wallDeep', rect(w + .050, w + .050, .016, Q(4, 1)), 0, .095, .012, mix=dark(0, .08, .6)) if foot else []
    out += slab(slot, rect(w + .030, w + .030, .014, Q(4, 1)), h - .070, h - .036, .008, .006, mix=.5) + slab(slot, rect(w + .060, w + .060, .014, Q(4, 1)), h - .038, h, .010, .006, mix=.25)
    return out


def rope_post(h, r=.052, at=(.34, .92)):
    """white pier post with rope around it, a round cap"""
    out = [lathe('trim', Q([(0, h + .020), (r * .5, h + .016), (r * 1.10, h - .004), (r * 1.22, h - .022), (r * 1.10, h - .040), (r, h - .048), (r, .070), (r * 1.25, .060), (r * 1.30, 0)],
                         [(0, h + .018), (r * 1.18, h - .010), (r, h - .046), (r, .065), (r * 1.3, .0)]), Q(24, 8), mix=dark(0, .2, .6))]
    for z in at:
        n = Q(5, 1)
        for i in range(n):
            b = np.arange(Q(20, 7)) / Q(20, 7) * math.tau
            q = Q(.0095, .026)
            out.append(rope('rope', np.stack([np.cos(b) * (r + .003), np.sin(b) * (r + .003), b * 0 + z + (i - (n - 1) / 2) * .0175], 1), np.repeat(V(0, 0, 1)[None], len(b), 0), q, Q(8, 4), mix=.15 + .3 * (i % 2)))
    return out


# ------------------------------------------------------------------ small things for shelves (standing, origin on the board)
def jar(r=.038, h=.080, slot='glass', lid='wood', fill=None):
    out = [lathe(fill or slot, Q([(r * .80, h), (r, h - .012), (r, .010), (r * .92, 0)], [(r * .84, h), (r, h - .014), (r * .94, 0)]), Q(20, 7), mix=dark(0, h * .8, .45))]
    return out + [lathe(lid, Q([(0, h + .020), (r * .80, h + .020), (r * .88, h + .014), (r * .88, h - .002)], [(0, h + .020), (r * .86, h + .018), (r * .86, h - .002)]), Q(20, 7))]


def bottle(slot='leafDark', h=.17, r=.024):
    return [lathe(slot, Q([(0, h), (.008, h), (.010, h - .006), (.009, h * .74), (r * .8, h * .60), (r, h * .52), (r, .008), (r * .9, 0)], [(0, h), (.010, h - .004), (.010, h * .72), (r, h * .52), (r * .95, 0)]), Q(14, 6), mix=dark(0, h * .5, .4)),
            lathe('trim', [(r + .0012, h * .42), (r + .0012, h * .18)], Q(14, 6))]


def plates(n=6, r=.060, slot='trim'):
    h = .009 * n
    return [lathe(slot, Q([(0, h + .002), (r * .60, h + .002), (r * .96, h + .008), (r, h + .004)] + [(r * (1 if i % 2 else .94), h - .0045 * i) for i in range(1, 2 * n)], [(0, h), (r, h + .006), (r, h * .5), (r * .9, 0)]), Q(28, 9), mix=lambda v: .5 * (np.round(v[:, 2] / .0045) % 2))]


def bowls(n=3, r=.050, slot='wain'):
    out = []
    for i in range(n):
        z = i * .016
        out.append(lathe(slot, Q([(r * .92, z + .034), (r, z + .036), (r, z + .030), (r * .84, z + .012), (r * .5, z)], [(r, z + .036), (r * .5, z)]), Q(24, 8), mix=.15 * (i % 2)))
    z = (n - 1) * .016
    return out + [lathe('trim', Q([(0, z + .008), (r * .70, z + .014), (r * .92, z + .034)], [(0, z + .010), (r, z + .036)]), Q(24, 8), mix=.3)]


def lantern(s=1.0):
    """storm lantern: a frame, a flame behind glass"""
    w = .062 * s
    out = slab('iron', rect(2 * w, 2 * w, .012, Q(4, 1)), 0, .018 * s, .005) + slab('iron', rect(2 * w, 2 * w, .012, Q(4, 1)), .150 * s, .166 * s, .005)
    out += [post('iron', (x * w * .82, y * w * .82, .016 * s), (x * w * .82, y * w * .82, .152 * s), .006, .006, Q(6, 3), k=2) for x in (-1, 1) for y in (-1, 1)]
    out += [lathe('trim', [(0, .080 * s), (.022 * s, .080 * s), (.022 * s, .016 * s)], Q(14, 6)), blob('bulb', (0, 0, .100 * s), (.012 * s, .012 * s, .022 * s), Q(10, 5), Q(6, 3), low=-1, mix=0)]
    out += [lathe('iron', [(0, .200 * s), (.016 * s, .196 * s), (w * .90, .164 * s)], Q(16, 6))]
    b = np.linspace(0, math.pi, Q(14, 5))
    return out + [rope('metalDark', np.stack([np.cos(b) * .034 * s, b * 0, np.sin(b) * .040 * s + .190 * s], 1), np.repeat(V(0, 1, 0)[None], len(b), 0), .0045, Q(6, 3), False)]


def float_ball(r=.045, slot='water'):
    """glass fishing float in its net"""
    out = [blob(slot, (0, 0, r), (r, r, r), Q(18, 8), Q(12, 5), low=-.95, mix=lambda v: np.clip(1 - v[:, 2] / (2 * r), 0, 1))]
    for a in Q((0, math.pi / 2), ()):
        b = np.arange(20) / 20 * math.tau
        out.append(rope('rope', np.stack([np.cos(b) * math.cos(a), np.cos(b) * math.sin(a), np.sin(b)], 1) * (r + .0015) + V(0, 0, r), np.repeat(V(-math.sin(a), math.cos(a), 0)[None], 20, 0), .0035, 5))
    return out


def shell(r=.045, slot='petalB'):
    a = np.linspace(-1.15, 1.15, Q(15, 7))
    k = 1 + .05 * np.cos(np.arange(len(a)) * math.pi)
    rim = np.stack([np.sin(a) * r * k, np.cos(a) * r * k, np.full(len(a), .004)], 1)
    mid = np.stack([np.sin(a) * r * .55, np.cos(a) * r * .55, .020 * k], 1)
    return [skin(slot, [rim, mid, np.repeat(V(0, 0, .010)[None], len(a), 0)], [np.stack([np.sin(a), np.cos(a), a * 0 + .8], 1), np.stack([np.sin(a) * .3, np.cos(a) * .3, a * 0 + 1], 1), np.tile(V(0, -.6, 1), (len(a), 1))], np.r_[np.zeros(len(a)), .3 + .3 * (np.arange(len(a)) % 2), np.full(len(a), .8)], False)]


def shelf(w, things, d=.150, slot='wood', z=0.0):
    """flat: a board on two brackets with things on it: [(x, standing parts)]"""
    out = box(slot, w, .026, d, 0, z - .013, 0, .006, 1)
    for x in (-w / 2 + .08, w / 2 - .08):
        out += box('iron', .012, .090, .010, x, z - .070, 0, .002, 1) + [post('iron', (x, z - .105, .006), (x, z - .028, d * .72), .0055, .0055, Q(6, 3), k=2)]
    for x, p in things:
        out += lay(p, (x, z, d * .50))
    return out


# ------------------------------------------------------------------ on the wall (flat)
def framed(w, h, d=.022, f=.030, slot='wood', face='slate', mix=.0):
    """a board in a frame, middle at (0, 0)"""
    out = [solid(slot, rect(w, h, .012, Q(3, 1)), Q([(0, 0, 1, 0), (0, d - .005, 1, .1), (.005, d, .3, 1), (f - .004, d, -.2, 1), (f, d - .004, -1, .4), (f, d * .35, -1, 0)], [(0, 0, 1, 0), (.003, d, .4, 1), (f, d - .002, -.4, 1), (f, d * .35, -1, 0)]))]
    O = rect(w - 2 * f, h - 2 * f, .004, 1)
    return out + [cap(face, np.c_[O(0)[0], np.full(len(O(0)[0]), d * .35)], mix=mix)]


def chalk_pizza(r, z):
    """a pizza with one slice pulled out, in chalk"""
    out = [ring2('chalk', (0, 0), r, r * .075, z, .45, math.tau - .35 + .10), ring2('chalk', (0, 0), r * .82, r * .045, z, .50, math.tau - .35, mix=.5)]
    for a in (.45, 1.50, 2.55, 3.60, 4.65, 5.70 + .23):
        out.append(line('chalk', [(math.cos(a) * r * .06, math.sin(a) * r * .06), (math.cos(a) * r * .97, math.sin(a) * r * .97)], r * .050, z))
    for a, q in ((.98, .55), (2.02, .56), (3.05, .50), (4.10, .56), (5.25, .52)):
        out.append(dot('red' if q > .53 else 'gold', (math.cos(a) * r * q, math.sin(a) * r * q), r * .13, z + .0004))
    s = V(r * .34, r * .02, 0)
    tip = np.array([(0, 0), (math.cos(.36) * r * .92, math.sin(.36) * r * .92), (math.cos(-.26) * r * .92, math.sin(-.26) * r * .92)]) + s[:2]
    return out + [line('chalk', [tip[0], tip[1]], r * .05, z), line('chalk', [tip[0], tip[2]], r * .05, z), line('chalk', [tip[1], tip[1] * .5 + tip[2] * .5 + [r * .05, 0], tip[2]], r * .075, z), dot('red', tip.mean(0) + [r * .10, 0], r * .10, z + .0004)]


def menu_pizza(w=.74, h=.62):
    """chalkboard: a pizza, dotted price lines, no letters"""
    out = framed(w, h)
    z = .022 * .35 + .0016
    out += [P for P in move(chalk_pizza(.150, z), t=(-w * .20, h * .06, 0))]
    x0, x1 = w * .10, w * .40
    for i in range(4):
        y = h * .26 - i * h * .125
        out += [line('chalk', [(x0, y), (x0 + (x1 - x0) * (.62, .48, .66, .54)[i], y)], .013, z, .15), dot('gold', (x1 - .008, y), .011, z)]
    out += [line('chalk', [(-w * .38, -h * .33), (-w * .12, -h * .30), (w * .12, -h * .345), (w * .38, -h * .31)], .010, z, .3)]
    return out


def menu_fish(w=.56, h=.46):
    out = framed(w, h, slot='woodPale')
    z = .022 * .35 + .0016
    t = np.linspace(0, math.tau, Q(29, 12))
    out.append(line('chalk', np.stack([np.cos(t) * .105 - .03, np.sin(t) * .058 * (1 - .2 * np.cos(t)) + .055], 1), .011, z))
    out.append(line('chalk', [(.074, .055), (.128, .100), (.118, .055), (.128, .012), (.074, .055)], .010, z))
    out += [dot('chalk', (-.092, .068), .009, z), ring2('chalk', (-.062, .055), .040, .008, z, -.9, .9)]
    for i in range(3):
        out.append(line('chalk', [(-.17 + .075 * i * .3, -.060 - .034 * i), (.10 + .04 * (i % 2), -.060 - .034 * i)], .010, z, .2))
        out.append(dot('gold', (.170, -.060 - .034 * i), .010, z))
    return out


def rail(w, things, z=0.0):
    """flat: iron rod with kitchen tools on hooks"""
    out = [post('iron', (-w / 2, z, .040), (w / 2, z, .040), .0075, .0075, Q(8, 4), k=2)]
    for x in (-w / 2 + .02, w / 2 - .02):
        out.append(post('iron', (x, z, 0), (x, z, .040), .0075, .0075, Q(8, 4), k=2))
    for x, p in things:
        out += move(p, t=(x, z - .012, .040))
    return out


def tool(kind, L=.24):
    """flat, hanging down from (0, 0)"""
    out = [post('woodDark' if kind != 'whisk' else 'metal', (0, .008, 0), (0, -L * .62, 0), .0070, .0085, Q(8, 4), k=2)]
    if kind == 'ladle':
        out.append(move([blob('metal', (0, 0, 0), (.036, .036, .024), Q(16, 7), Q(6, 3), low=0.0, mix=.3)], sdf.rot((1, 0, 0), .25), (0, -L * .62 - .030, .0))[0])
    elif kind == 'turner':
        out += box('metal', .060, .080, .006, 0, -L * .62 - .038, -.003, .003, 1)
    elif kind == 'pan':
        out += move(slab('iron', disc(.062, Q(26, 9)), 0, .022, .006), t=(0, -L * .62 - .055, -.006)) + [dot('iron', (0, -L * .62 - .055), .050, .0172, Q(26, 9), .8)]
    else:
        out.append(blob('metal', (0, -L * .62 - .045, 0), (.026, .052, .026), Q(10, 5), Q(6, 3), low=-1, mix=.5))
    return out


def peel(L=.86, r=.125):
    """flat: a pizza peel leaning upside down, blade up; origin at the end of the handle"""
    t = np.linspace(-math.pi * .82, math.pi * .82, Q(25, 9))
    o = np.stack([np.sin(t) * r, L - r + np.cos(t) * r], 1)
    p = np.vstack([o, [(-.016, L - 2.25 * r), (.016, L - 2.25 * r)]])
    d = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)); n = np.stack([-d[:, 1], d[:, 0]], 1)
    O = lambda i=0.: (p - n * i, n)
    from shopkit import lid
    out = [solid('woodPale', O, [(0, 0, 1, 0), (0, .010, 1, .2), (.004, .014, .4, 1)], .25), lid('woodPale', O(.004)[0], .014, .05), post('woodPale', (0, 0, .008), (0, L - 1.95 * r, .010), .0125, .0125, Q(10, 4), k=2, mix=.2)]
    return out + [dot('woodDark', (0, L - .030), .010, .0146, Q(10, 5))]


def logs(hole, back=-.150, r=.046, seed=3):
    """flat: a stack of firewood filling the lower part of an arched niche"""
    rng, out = np.random.default_rng(seed), []
    y, row = hole.z0 + r, 0
    while y < hole.z1 - r * 1.2:
        w = min(hole.half(y - r * .7), hole.half(min(y + r * .8, hole.z1 - .001))) - .010
        n = int((2 * w + (0 if row % 2 else 0)) // (2 * r))
        for i in range(n - row % 2):
            x = (i - (n - row % 2 - 1) / 2) * 2 * r
            q, z = r * rng.uniform(.86, 1.0), -.045 + rng.uniform(-.018, .018)
            D = disc(q, Q(16, 7), (x, y), .04, 3)
            out += [solid('woodDark', D, [(0, back, 1, 0), (0, z, 1, .1)], .3), cap('woodPale', np.c_[D(0)[0], np.full(Q(16, 7), z)], mix=rng.uniform(.1, .7))]
            if not LIGHT[0]:
                out += [ring2('woodDark', (x, y), q * .55, .004, z + .001, n=12), dot('woodDark', (x, y), q * .16, z + .001, 8)]
        y += r * 1.76; row += 1
    return out


def niche(h, depth=.150, slot='mortar'):
    """flat: the inside of a wall recess"""
    O = h.O()
    p = O(0)[0]
    return [solid(slot, O, [(0, .004, -1, 0), (0, -depth, -1, 0)], .5), cap(slot, np.c_[p, np.full(len(p), -depth)], mix=.9)]


def arch_bricks(h, n=None, d=.030):
    """flat: a ring of upright bricks around the top of an opening, u = 0 is its middle"""
    n = n or Q(15, 11)
    out, a, sp = [], np.linspace(0, math.pi, n + 1), h.z1 - h.rise
    f = lambda t, i: (math.cos(t) * (h.w / 2 + i), sp + math.sin(t) * (h.rise + i))
    for i in range(n):
        g = .012 / max(h.w / 2, .1)
        q = np.array([f(a[i] + g, -.004), f(a[i + 1] - g, -.004), f(a[i + 1] - g * .7, .098), f(a[i] + g * .7, .098)])
        c = q.mean(0); m = unit(q - c)
        O = lambda k, q=q, m=m: (q - m * k * 1.4, m)
        out += [solid('brick', O, [(0, 0, 1, 0), (0, d - .006, 1, .3), (.005, d, .3, 1)], .15 + .5 * (i % 2)), cap('brick', np.c_[O(.005)[0], np.full(4, d)], mix=.5 * (i % 2))]
    return out


def pennants(a, b, n, sag=.10, size=.105, slots=('trim', 'wain', 'gold', 'red'), k=.115):
    """a string of flags between two points in the room"""
    a, b = V(*a), V(*b)
    f = lambda t: a + (b - a) * t - V(0, 0, sag * 4 * t * (1 - t))
    out = [rope('rope', np.array([f(t) for t in np.linspace(0, 1, Q(25, 7))]), np.repeat(V(0, 1, .2)[None], Q(25, 7), 0), Q(.004, .005), Q(5, 3), False)]
    L = np.linalg.norm(b - a); s = size / 2 / L
    for i in range(n):
        t = (i + .5) / n
        p, q, m = f(t - s), f(t + s), f(t) - V(0, .010, k)
        nn = unit(np.cross(q - p, m - p)[None])[0]; nn = nn if nn[1] < 0 else -nn
        tri = np.array([(0, 1, 2)]); tri = tri if np.cross(q - p, m - p) @ nn > 0 else tri[:, ::-1]
        out.append(P_(slots[i % len(slots)], [p, q, m], tri, np.repeat((nn + V(0, 0, .3))[None], 3, 0), [.1, .1, 0]))
        if not LIGHT[0]:
            o = out[-1]; out.append(P_(o.slot, o.v + V(0, .0015, 0), o.f[:, ::-1], -o.n, .6))
    return out


def life_ring(R=.130, r=.036):
    """flat: a plain life ring with a rope around it"""
    out, n, m = [], Q(12, 5), Q(12, 5)
    b = np.arange(m) / m * math.tau
    for q in range(4):
        for slot, a0, w in (('trim', 0, .72), ('red', .72, .28)):
            t = np.linspace((q + a0) * math.pi / 2, (q + a0 + w) * math.pi / 2, (n if w > .5 else Q(6, 2)) + 1) + math.pi / 4 - math.pi / 2 * .36
            c = np.stack([np.cos(t), np.sin(t), t * 0], 1)
            k = r + (.0016 if slot == 'red' else 0)
            G = np.array([[p * (R + k * math.cos(g)) + V(0, 0, r * .8 + k * .85 * math.sin(g)) for g in b] for p in c])
            out.append(skin(slot, G, np.array([[p * math.cos(g) + V(0, 0, math.sin(g)) for g in b] for p in c])))
    return out


def porthole(r=.150):
    """flat: a round window with a white ring. The opening is made by the wall (a Hole with rise = half its height)"""
    out = [solid('trim', disc(r, Q(40, 14)), Q([(-.034, 0, 1, 0), (-.032, .018, .8, .6), (-.020, .028, .2, 1), (-.006, .024, -.6, .8), (.004, .010, -1, .2), (.004, -.160, -1, 0)], [(-.034, 0, 1, .1), (-.022, .026, .2, 1), (.004, .012, -.8, .6), (.004, -.160, -1, 0)]))]
    e = r + .004                                                              # the opening is square below its middle: close the two corners the ring leaves open
    for q in (1, -1):
        a = np.linspace(-math.pi / 2, 0, Q(10, 4) + 1)
        out.append(cap('grout', np.vstack([[(q * e, -e, .0005)], np.stack([q * np.cos(a) * r, np.sin(a) * r, a * 0 + .0005], 1)])))
    for i in range(Q(8, 0)):
        a = i * math.tau / 8 + .2
        out.append(blob('metal', (math.cos(a) * (r + .020), math.sin(a) * (r + .020), .026), (.007, .007, .006), 8, 3, low=0.0, mix=0))
    return out


def cushion(prim, u0, u1, z, d0, d1, h=.055, slot='cloth', mix=0.0):
    """a long pad along a wall, straight or round"""
    from shopkit import run, end
    r = Q(.022, .018)
    us = np.array([u for u in prim.steps(.30) if u0 + .06 < u < u1 - .06])
    us = np.r_[u0, u0 + r, us, u1 - r, u1]
    prof = Q([(d0, z + h * .7, -1, .3), (d0 + .018, z + h, -.3, 1), ((d0 + d1) / 2, z + h + .008, 0, 1), (d1 - .020, z + h, .3, 1), (d1, z + h * .62, 1, .2), (d1 - .006, z, 1, -.4)], [(d0, z + h * .9, -.3, 1), (d1 - .016, z + h, .3, 1), (d1, z + h * .5, 1, .1), (d1 - .004, z, 1, -.2)])
    k = np.array([.55] + [1.] * (len(us) - 2) + [.55])
    out = []
    p = run(prim, us, prof, slot, 0, mix=lambda v: mix + .6 * smoothstep(z + h * .5, z, v[:, 2]))
    M = len(us)
    for i, c in enumerate(k):                                                  # both ends drop a little, like a stuffed pad
        ids = np.arange(len(prof)) * M + i
        p.v[ids, 2] = z + (p.v[ids, 2] - z) * c
    out.append(p)
    low = [(d, z + (hh - z) * .55) for d, hh, *_ in prof]
    return out + [end(prim, u0, [(d, h_) for d, h_ in low], slot, 0, -1, mix + .2), end(prim, u1, [(d, h_) for d, h_ in low], slot, 0, 1, mix + .2)]


def pillow(slot='trim', s=.16, mix=.1):
    """a scatter cushion leaning back"""
    n = Q(9, 4)
    g = np.linspace(-1, 1, n)
    out = []
    P = np.array([[(x * (1 - .10 * (1 - z * z)) * s / 2, z * (1 - .10 * (1 - x * x)) * s / 2, .042 * (1 - x ** 4) ** .5 * (1 - z ** 4) ** .5) for x in g] for z in g])
    N = np.array([[(x ** 3 * .7, z ** 3 * .7, 1) for x in g] for z in g])
    out.append(skin(slot, P, N, mix, False))
    return move(out, sdf.rot((1, 0, 0), math.radians(66)), (0, 0, s * .46))


# ------------------------------------------------------------------ on the floor inside
def flower_stand(h=.95, seed=0):
    """the flower stand a neighbour sends to an opening: three legs, a round bouquet, two ribbons"""
    rng = np.random.default_rng(seed)
    top = V(0, 0, h * .56)
    out = [post('woodPale', (math.cos(a) * .165, math.sin(a) * .165, 0), top + V(math.cos(a) * -.015, math.sin(a) * -.015, .05), .0105, .0095, Q(9, 4), k=2) for a in (-math.pi / 2 - .75, -math.pi / 2 + .75, math.pi / 2)]
    c = top + V(0, 0, h * .20)
    out += [lathe('trim', Q([(.030, 0), (.080, .030), (.100, .075), (.094, .080)], [(.030, 0), (.096, .078)]), Q(20, 7), O=top - V(0, 0, .015), mix=dark(top[2], top[2] + .08, .5))]
    out += bush([(c[0], c[1], c[2] - .02, .155)], 'leaf', .05)
    n, spots = Q(26, 15), []
    for i in range(n):
        z = 1 - (i + .5) / n * 1.15
        a = i * 2.399963 + seed
        r = math.sqrt(1 - z * z)
        spots.append((c[0] + math.cos(a) * r * .160, c[1] + math.sin(a) * r * .160 - .004, c[2] - .03 + z * .150))
    out += flowers(spots, ('petalA', 'petalB', 'petalC', 'petalB'), .040)
    for x, s in ((-.055, 'red'), (.055, 'red')):                               # ribbons: plain, no writing
        z0, z1 = top[2] + .02, .22
        g = np.linspace(0, 1, Q(9, 3))
        G = np.array([[(x * (.55 + .5 * t) + w, -.105 - .035 * math.sin(t * 3) - .02 * t, z0 + (z1 - z0) * t) for w in (-.018, .018)] for t in g])
        out.append(skin(s, G, np.tile(V(0, -1, .35), (len(g), 2, 1)), np.repeat(.25 + .5 * g, 2), False))
    return out


def sack(s=1.0, slot='rope', full='trim'):
    """an open flour sack with a rolled rim"""
    O = disc(.115 * s, Q(28, 9), wave=.035, waves=5)
    z = .235 * s
    out = [solid(slot, O, Q([(.016, 0, 1, -.2), (.0, .030 * s, 1, 0), (-.012, .10 * s, 1, 0), (.006, z - .05 * s, 1, .1), (.000, z - .030 * s, .9, -.4), (-.010, z - .014 * s, 1, .2), (.004, z, .2, 1), (.020, z - .010 * s, -1, .4), (.024, z - .040 * s, -1, 0)],
                            [(.014, 0, 1, 0), (-.012, .10 * s, 1, 0), (.006, z - .045 * s, 1, .1), (-.008, z - .014 * s, .8, .5), (.020, z - .006 * s, -.5, 1), (.024, z - .040 * s, -1, 0)]), dark(0, z * .7, .7))]
    p = O(.022)[0]
    return out + [cap(full, np.c_[p, np.full(len(p), z - .038 * s)], centre=(0, 0, z - .006 * s), mix=.1)]


def basket(w=.30, d=.20, h=.13, slot='lamp'):
    O = rect(w, d, .05, Q(5, 2))
    out = []
    n = Q(6, 1)
    for i in range(n):
        a, b = h * i / n, h * (i + 1) / n
        out.append(solid(slot, O, [(.018 * (1 - a / h), a, 1, -.3), (.018 * (1 - (a + b) / 2 / h) - Q(.005, 0), (a + b) / 2, 1, 0), (.018 * (1 - b / h), b, 1, .3)], .2 + .45 * (i % 2)))
    return out + [solid('rope', O, [(-.006, h - .008, 1, 0), (-.004, h + .008, .4, 1), (.014, h + .008, -.4, 1), (.016, h - .03, -1, 0)], .1), cap('woodDark', np.c_[O(.016)[0], np.full(len(O(0)[0]), h - .03)], mix=.5)]


def console(w=.70, d=.20, h=.42, slot='wood'):
    """narrow side table"""
    out = slab(slot, rect(w, d, .020, Q(4, 1)), h - .030, h, .008, .006)
    out += slab(slot, rect(w - .06, d - .05, .010, 1), .110, .130, .005, mix=.45)
    return out + [post(slot, (x * (w / 2 - .035), y * (d / 2 - .030), 0), (x * (w / 2 - .035), y * (d / 2 - .030), h - .028), .013, .015, Q(8, 4), k=2, mix=.35) for x in (-1, 1) for y in (-1, 1)]


# ------------------------------------------------------------------ cooking places the kitchen kit has no model for yet (stand-ins)
def hearth(T=.75, top=.52):
    """stand-in for the pizza oven, one tile: an open ring of bricks with embers at the back, mouth towards the cook (+y). The dough bakes in the middle, in sight"""
    O = rect(T - .010, T - .010, .050, Q(5, 2))
    out = [solid('kick', O, [(.075, 0, 1, 0), (.075, .062, 1, 0)], .5), solid('brick', O, [(.040, .056, 1, -.4), (.034, .064, 1, 0), (.034, top - .070, 1, 0)], lambda v: .6 * smoothstep(.3, .06, v[:, 2]))]
    out += slab('wallDeep', O, top - .072, top - .004, .014, .010, mix=dark(top - .07, top - .03, .5))
    a = np.radians(np.linspace(-222, 42, Q(34, 14) + 1))                        # open towards +y
    hgt = lambda t: top + .085 + .045 * np.clip(np.abs(np.cos(t)), 0, 1) ** 1.5
    rad = lambda t, r: np.stack([np.cos(t) * r, np.sin(t) * r], 1)
    ri, ro = .245, .335
    zz = hgt(a)
    n = np.c_[np.cos(a), np.sin(a), a * 0]
    u = np.repeat(V(0, 0, 1)[None], len(a), 0)
    G = [np.c_[rad(a, ro), np.full(len(a), top - .01)], np.c_[rad(a, ro), zz - .014], np.c_[rad(a, ro - .012), zz], np.c_[rad(a, ri + .010), zz], np.c_[rad(a, ri), zz - .012], np.c_[rad(a, ri), np.full(len(a), top - .01)]]
    N = [n, n + u * .3, n * .3 + u, n * -.3 + u, -n + u * .3, -n]
    out.append(skin('mortar', G, N, np.repeat([.6, .2, .1, .1, .4, .9], len(a)), False))
    for t, s in ((a[0], -1), (a[-1], 1)):
        d = V(-math.sin(t), math.cos(t), 0) * s
        zt = float(hgt(np.array([t]))[0])
        out.append(quad('mortar', [(*rad(np.array([t]), ri)[0], top - .01), (*rad(np.array([t]), ro)[0], top - .01), (*rad(np.array([t]), ro)[0], zt - .004), (*rad(np.array([t]), ri)[0], zt - .004)], d, .3))
    m = Q(17, 13)
    b = np.linspace(a[0], a[-1], m + 1)
    for i in range(m):                                                          # one brick per step, a little proud
        g = .022
        t = np.linspace(b[i] + g, b[i + 1] - g, Q(4, 2))
        z = hgt(t) + .007
        nn = np.c_[np.cos(t), np.sin(t), t * 0]; uu = np.repeat(V(0, 0, 1)[None], len(t), 0)
        G = [np.c_[rad(t, ro + .008), hgt(t) - .075], np.c_[rad(t, ro + .008), z - .012], np.c_[rad(t, ro - .006), z], np.c_[rad(t, ri + .006), z], np.c_[rad(t, ri - .005), z - .012], np.c_[rad(t, ri - .005), hgt(t) - .055]]
        out.append(skin('brick', G, [nn, nn + uu * .4, nn * .3 + uu, nn * -.3 + uu, -nn + uu * .4, -nn], .1 + .5 * ((i * 5) % 3) / 2, False))
        for e, s in ((0, -1), (-1, 1)):
            q = np.array([p[e] for p in G])
            out.append(cap('brick', q, V(-math.sin(t[e]), math.cos(t[e]), 0) * s, .5))
    q = disc(ri + .004, Q(36, 14))(0)[0]
    out.append(cap('ember', np.c_[q, np.full(len(q), top + .001)], mix=lambda v: np.clip(1 - (np.hypot(v[:, 0], v[:, 1] + .0) / ri) ** 2, 0, 1) * .0 + 1))
    out.append(cap('mortar', np.c_[q * .86 + [0, .022], np.full(len(q), top + .0025)], mix=.2))
    for i in range(Q(11, 7)):                                                   # embers along the back
        t = math.radians(-205 + 230 * (i + .5) / Q(11, 7))
        out.append(blob('ember', (math.cos(t) * ri * .87, math.sin(t) * ri * .87, top + .006), (.028, .024, .022), Q(8, 5), Q(4, 2), low=-.2, mix=.15 + .7 * ((i * 3) % 4) / 3))
    return out


def dredge(top=.52):
    """stand-in for the flouring bowl"""
    r, k = .215, Q(40, 14)
    out = [lathe('wain', Q([(r * .93, top + .100), (r, top + .106), (r + .012, top + .100), (r * .97, top + .060), (r * .76, top + .014), (r * .64, top)], [(r * .93, top + .100), (r + .008, top + .104), (r * .94, top + .050), (r * .64, top)]), k, mix=dark(top, top + .08, .6))]
    a = np.arange(k) / k * math.tau + math.pi / k
    c = np.stack([np.cos(a), np.sin(a), a * 0], 1)
    out.append(skin('trim', [c * r * .93 + V(0, 0, top + .100), c * r * .86 + V(0, 0, top + .056)], [V(0, 0, .5) - c, V(0, 0, .5) - c], np.repeat([.15, .7], k)))
    p = disc(r * .87, k)(0)[0]
    out.append(cap('trim', np.c_[p, np.full(k, top + .058)], centre=(.03, .02, top + .090), mix=lambda v: np.where(v[:, 2] > top + .08, 0, .55)))
    return out + [post('woodPale', (.04, -.03, top + .080), (.20, -.13, top + .165), .012, .010, Q(9, 4), k=2), blob('woodPale', (.03, -.022, top + .078), (.040, .028, .016), Q(12, 6), Q(5, 3), low=-1, mix=.3)]


def pan(w=.52, d=.36, deep=.050):
    """steel tray let into a counter; what is in it is not part of the shop"""
    O = rect(w, d, .055, Q(6, 2))
    out = [solid('metal', O, Q([(0, .0005, 1, .2), (.002, .010, .8, .6), (.008, .014, 0, 1), (.020, .014, 0, 1), (.027, .009, -.8, .6), (.029, .004, -1, .2)], [(0, .0005, 1, .4), (.006, .013, .2, 1), (.022, .013, -.2, 1), (.029, .004, -1, .3)]), .1),
           cap('metal', np.c_[O(.029)[0], np.full(len(O(0)[0]), .004)], mix=.75)]
    return out


# ------------------------------------------------------------------ outside
def street_lamp(h=1.75):
    out = [lathe('iron', Q([(.016, h * .84), (.018, h * .5), (.024, .24), (.040, .20), (.046, .10), (.060, .08), (.066, 0)], [(.018, h * .84), (.026, .22), (.064, 0)]), Q(16, 6))]
    out += [lathe('iron', Q([(0, h + .02), (.014, h + .01), (.030, h - .02), (.100, h - .07), (.106, h - .085)], [(0, h + .015), (.104, h - .08)]), Q(20, 8)), lathe('bulb', Q([(.082, h - .085), (.074, h - .16), (.050, h - .215)], [(.084, h - .085), (.052, h - .215)]), Q(20, 8), mix=.2),
            lathe('iron', Q([(.056, h - .212), (.056, h - .226), (.018, h - .26)], [(.056, h - .212), (.018, h - .26)]), Q(16, 6))]
    return out


def bench(w=.95):
    out = []
    for y in (-.11, 0, .11):
        out += slab('wood', rect(w, .095, .012, Q(3, 1), at=(0, y)), .222, .250, .008, .006)
    out += [p for x in (-w * .36, w * .36) for p in slab('iron', rect(.045, .30, .012, Q(3, 1), at=(x, 0)), 0, .222, .006)]
    return out


def bicycle(slot='wain'):
    """a town bike with a basket, side on (along x), leaning slightly"""
    r, out = .185, []
    F, B, up = V(.300, 0, r), V(-.300, 0, r), V(0, 1, 0)
    for c in (F, B):
        a = np.arange(Q(30, 12)) / Q(30, 12) * math.tau
        q = np.stack([np.cos(a), a * 0, np.sin(a)], 1)
        out += [rope('iron', c + q * r, q * 0 + up, .015, Q(8, 4)), rope('metal', c + q * (r - .014), q * 0 + up, .006, Q(6, 3))]
        for i in range(Q(8, 4)):
            t = i * math.pi / Q(8, 4)
            out.append(post('metal', c + V(math.cos(t), 0, math.sin(t)) * (r - .014), c - V(math.cos(t), 0, math.sin(t)) * (r - .014), .0022, .0022, Q(4, 3), k=2))
    s, h, k = V(-.105, 0, .420), V(.215, 0, .430), V(-.040, 0, .155)          # seat post top, head, pedals
    tube = lambda a, b, w=.011, sl=slot: post(sl, a, b, w, w, Q(10, 4), k=2)
    out += [tube(k, s), tube(k, h, .013), tube(s + V(.01, 0, -.03), h + V(0, 0, -.045)), tube(B, k, .008), tube(B, s + V(0, 0, -.04), .008), tube(h, F, .010), tube(h, h + V(-.018, 0, .075), .009, 'metal')]
    g = h + V(-.018, 0, .075)
    out += [tube(g + V(0, -.125, 0), g + V(0, .125, 0), .008, 'metal'), tube(g + V(0, -.125, 0), g + V(-.055, -.125, 0), .012, 'woodDark'), tube(g + V(0, .125, 0), g + V(-.055, .125, 0), .012, 'woodDark'), tube(s, s + V(-.008, 0, .055), .008, 'metal')]
    out.append(blob('woodDark', s + V(-.015, 0, .062), (.072, .040, .018), Q(14, 6), Q(6, 3), low=-.8, mix=.1))
    out += move(basket(.17, .20, .12), t=h + V(.115, 0, .0))
    out += move(bush([(0, 0, 0, .070)]) + flowers([(0, -.03, .070), (.04, .03, .062), (-.045, .02, .060)], r=.030), t=h + V(.115, 0, .115))
    return move(out, sdf.rot((1, 0, 0), math.radians(6)))


def parasol(h=1.28, r=.62, slots=('trim', 'wain')):
    out, n = [post('woodPale', (0, 0, 0), (0, 0, h), .016, .014, Q(10, 5), k=2)] + slab('wallDeep', disc(.150, Q(24, 9)), 0, .050, .014), 8
    c = Q(6, 1)
    for i in range(n):
        a = (i + np.arange(c + 1) / c) * math.tau / n + math.pi / n
        k = 1 - .035 * np.sin(np.arange(c + 1) / c * math.pi)
        rows = Q([(0, h), (.30, h - .055), (.70, h - .165), (1.0, h - .285), (1.0, h - .335)], [(0, h), (.55, h - .115), (1.0, h - .285), (1.0, h - .335)])
        G = np.array([[(math.cos(b) * r * q * w, math.sin(b) * r * q * w, z) for b, w in zip(a, k)] for q, z in rows])
        N = np.array([[(math.cos(b) * (.4 if j < len(rows) - 1 else 1), math.sin(b) * (.4 if j < len(rows) - 1 else 1), 1 if j < len(rows) - 1 else .1) for b in a] for j in range(len(rows))])
        out.append(skin(slots[i % 2], G, N, np.repeat(np.linspace(0, .45, len(rows)), c + 1), False))
    return out + [blob('woodPale', (0, 0, h + .012), (.022, .022, .028), Q(12, 6), Q(6, 3), low=-.6, mix=0)]


def cafe_table(r=.27, h=.40):
    return slab('trim', disc(r, Q(36, 12)), h - .026, h, .010, .006) + [lathe('iron', Q([(.030, h - .024), (.016, h - .06), (.016, .06), (.05, .03), (.15, .016), (.155, 0)], [(.018, h - .024), (.018, .05), (.15, .014)]), Q(18, 6))]


def stool(r=.125, h=.225, slot='cloth'):
    return slab(slot, disc(r, Q(24, 9)), h - .035, h, .014, .008, mix=.1) + [post('iron', (math.cos(a) * r * .5, math.sin(a) * r * .5, h - .03), (math.cos(a) * r * .95, math.sin(a) * r * .95, 0), .009, .009, Q(8, 3), k=2) for a in (.5, .5 + math.tau / 3, .5 + math.tau * 2 / 3)]


def easel(h=.62, w=.36):
    """a folding board in front of the shop"""
    a = math.radians(14)
    f = framed(w, h, .020, .028)
    z = .020 * .35 + .0016
    f += move(chalk_pizza(.095, z), t=(0, .06, 0)) + [line('chalk', [(-.09, -.12), (.09, -.12)], .012, z, .2), line('chalk', [(-.06, -.17), (.06, -.17)], .012, z, .4)]
    return move(stand_up(f), sdf.rot((1, 0, 0), -a), (0, -.075, h / 2)) + move(box('wood', w, h, .014, 0, 0, 0, .004, 1, .4), sdf.rot((1, 0, 0), a) @ sdf.rot((0, 0, 1), math.pi) @ FACE, (0, .075, h / 2 - .004)) \
        + move([quad('woodDark', [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], (0, 0, 1), .3)], sdf.rot((1, 0, 0), a) @ FACE, (0, .066, h / 2 - .004)) \
        + move(slab('wood', rect(w * .92, .060, .010, 2), -.016, .0, .005), t=(0, .0, h * .985))      # the inside of the back board, and the hinge that closes the top


def rock(r=.3, seed=0, slot='paveDeep'):
    return [blob(slot, (0, 0, 0), (r, r * .8, r * .62), Q(14, 7), Q(6, 3), low=-.2, lump=.22, seed=seed + 1, mix=lambda v: .5 * np.clip(1 - v[:, 2] / (r * .5), 0, 1))]


def lighthouse(h=1.7):
    """white and red tower with a gallery"""
    r0, r1 = .260, .165
    out, n = [], 5
    zz = np.linspace(0, h * .72, n + 1)
    rr = r0 + (r1 - r0) * zz / zz[-1]
    for i in range(n):
        out.append(lathe('trim' if i % 2 == 0 else 'red', [(rr[i + 1], zz[i + 1]), (rr[i], zz[i])], Q(32, 12), mix=.0))
    z = zz[-1]
    out += slab('trim', disc(r1 + .060, Q(32, 12)), z, z + .035, .010, .008)
    out += [lathe('bulb', [(r1 * .66, z + .24), (r1 * .66, z + .035)], Q(20, 8), mix=.1), lathe('red', Q([(0, z + .40), (.02, z + .39), (.03, z + .355), (r1 * .60, z + .29), (r1 * .92, z + .24), (r1 * .86, z + .232)], [(0, z + .39), (r1 * .60, z + .29), (r1 * .92, z + .238)]), Q(24, 9))]
    a = np.arange(Q(24, 10)) / Q(24, 10) * math.tau
    out.append(rope('iron', np.stack([np.cos(a) * (r1 + .050), np.sin(a) * (r1 + .050), a * 0 + z + .110], 1), np.repeat(V(0, 0, 1)[None], len(a), 0), .006, Q(6, 3)))
    out += [post('iron', (math.cos(b) * (r1 + .050), math.sin(b) * (r1 + .050), z + .03), (math.cos(b) * (r1 + .050), math.sin(b) * (r1 + .050), z + .11), .005, .005, Q(6, 3), k=2) for b in np.arange(Q(12, 6)) / Q(12, 6) * math.tau]
    return out + stand_up(box('woodDark', .10, .20, .012, 0, .10, 0, .004, 1), (0, -r0 * .985, .0))


def boat(L=1.05, slot='cloth', mast=False):
    """a little rowing boat, bow towards +x; mast: with a furled sail"""
    m = Q(18, 9)
    t = np.linspace(0, 1, m)
    w = .34 * L * np.sin(np.pi * np.clip(t * .80 + .16, 0, 1)) ** .75 * .5; w[-1] = .004
    x = (t - .5) * L
    sheer = .165 + .060 * (2 * t - 1) ** 2 + .035 * t ** 3
    ring = lambda k, i=0.: np.vstack([np.c_[x, w * k - i], np.c_[x, -w * k + i][::-1]])
    z = lambda f: np.r_[f, f[::-1]]
    d = np.vstack([np.c_[-np.gradient(w, x) * .5, np.ones(m)], np.c_[-np.gradient(w, x) * .5, -np.ones(m)][::-1]]); d = unit(d)
    n = lambda a, b: np.c_[d * a, np.full(2 * m, b)]
    rows = [(ring(.62), np.zeros(2 * m) + .0, 1, -.5, slot), (ring(.90), z(sheer * .55), 1, -.2, slot), (ring(1.0), z(sheer), 1, .1, slot)]
    out = [skin(slot, [np.c_[p, h] for p, h, *_ in rows], [n(a, b) for *_, a, b, _ in rows], np.repeat([.8, .3, .0], 2 * m)),
           skin('trim', [np.c_[ring(1.03), z(sheer)], np.c_[ring(1.03), z(sheer) + .018], np.c_[ring(.90), z(sheer) + .018]], [n(1, 0), n(.5, .8), n(-.3, 1)], .05),
           skin('woodPale', [np.c_[ring(.90), z(sheer) + .018], np.c_[ring(.70), np.full(2 * m, .055)]], [n(-1, .2), n(-.7, .7)], np.repeat([.3, .8], 2 * m))]
    from shopkit import lid
    out.append(lid('woodPale', ring(.70), .055, .7))
    for q in (-.18, .12):
        i = int(np.argmin(np.abs(x - q * L)))
        out += slab('woodPale', rect(.085 * L, 2 * w[i] * .92, .008, 1, at=(q * L, 0)), .130, .148, .004, mix=.15)
    if mast:
        out += [post('woodPale', (.10 * L, 0, .05), (.10 * L, 0, 1.0 * L), .013, .009, Q(8, 4), k=2), post('woodPale', (.10 * L, 0, .28 * L), (-.36 * L, 0, .30 * L), .009, .009, Q(8, 4), k=2)]
        s = np.linspace(0, 1, Q(9, 4))
        G = np.array([[(.085 * L - a * .42 * L * (1 - b), .055 * L * math.sin(math.pi * a) * (1 - b), .33 * L + b * .62 * L) for a in s] for b in s])
        g = skin('trim', G, np.tile(V(0, 1, .2), (len(s), len(s), 1)), np.array([[.35 * (int(b * 6) % 2) for a in s] for b in s]).ravel(), False)
        out += [g, P_('trim', g.v - V(0, .002, 0), g.f[:, ::-1], -g.n, g.mix)]
    else:
        out += [post('woodPale', (-.05 * L, -.30 * L, .10), (-.02 * L, .02, .19), .009, .009, Q(8, 4), k=2), post('woodPale', (.05 * L, .30 * L, .10), (.02 * L, -.02, .19), .009, .009, Q(8, 4), k=2)]
    return out


def buoy(slot='red', s=1.0):
    return [lathe(slot, Q([(0, .19), (.018, .19), (.022, .15), (.060, .085), (.082, .02), (.070, -.03)], [(0, .19), (.024, .15), (.080, .03), (.070, -.03)]) if s == 1 else [(q[0] * s, q[1] * s) for q in [(0, .19), (.024, .15), (.080, .03), (.070, -.03)]], Q(20, 8)),
            lathe('trim', [(.050 * s, .108 * s), (.071 * s, .064 * s)], Q(20, 8))]


def bollard(h=.17):
    return [lathe('iron', Q([(0, h), (.040, h - .004), (.052, h - .020), (.046, h - .040), (.032, h - .056), (.034, .02), (.052, .0)], [(0, h), (.050, h - .014), (.033, h - .055), (.050, 0)]), Q(18, 7))]


def crab_trap(w=.30):
    """rope and wood lobster pot"""
    out = slab('wood', rect(w, w * .66, .010, 1), 0, .022, .004)
    b = np.linspace(0, math.pi, Q(14, 6))
    for x in np.linspace(-w / 2 + .012, w / 2 - .012, 4):
        out.append(rope('woodDark', np.stack([b * 0 + x, np.cos(b) * w * .31, np.sin(b) * w * .40 + .02], 1), np.repeat(V(1, 0, 0)[None], len(b), 0), .007, Q(6, 3), False))
    for t in b[1:-1:Q(2, 1)]:
        out.append(post('rope', (-w / 2 + .01, math.cos(t) * w * .31, math.sin(t) * w * .40 + .02), (w / 2 - .01, math.cos(t) * w * .31, math.sin(t) * w * .40 + .02), .005, .005, Q(5, 3), k=2, mix=.2))
    return out


def gull():
    out = [blob('trim', (0, 0, .070), (.066, .036, .036), Q(14, 7), Q(8, 4), low=-1, mix=.0), blob('trim', (.058, 0, .112), (.024, .022, .024), Q(12, 6), Q(8, 4), low=-1, mix=0), blob('paveDeep', (-.022, 0, .082), (.060, .036, .026), Q(12, 6), Q(6, 3), low=-.2, mix=.1), blob('gold', (.086, 0, .108), (.016, .007, .007), Q(8, 4), Q(4, 2), low=-1, mix=.2)]
    return out + [post('gold', (.0, y, .042), (.004, y, 0), .004, .004, Q(6, 3), k=2) for y in (-.012, .012)]


# ------------------------------------------------------------------ for corners and high up on the walls: things that say "nothing goes here"
def firewood(rows=(4, 3, 2), r=.052, L=.30, seed=5):
    """split logs piled on the ground, ends towards the front"""
    rng, out = np.random.default_rng(seed), []
    for j, n in enumerate(rows):
        for i in range(n):
            q, e = r * rng.uniform(.88, 1.0), rng.uniform(-.02, .02)
            p = [lathe('woodDark', Q([(q, L + e), (q * 1.02, L * .5), (q, 0)], [(q, L + e), (q, 0)]), Q(16, 7), mix=.25), cap('woodPale', disc(q, Q(16, 7))(0)[0] @ np.eye(2, 3) + V(0, 0, L + e), mix=rng.uniform(.1, .6))]
            if not LIGHT[0]:
                p += move([ring2('woodDark', (0, 0), q * .55, .004, .001, n=12)], t=(0, 0, L + e))
            out += move(p, sdf.rot((1, 0, 0), math.pi / 2), ((i - (n - 1) / 2) * r * 2.02, L / 2, r + j * r * 1.74))
    return out


def broom(h=.92, lean=8):
    """leaning back against a wall"""
    out = [post('woodPale', (0, 0, .20), (0, 0, h), .011, .010, Q(10, 4), k=2), blob('woodPale', (0, 0, h), (.012, .012, .014), Q(8, 5), Q(4, 2), low=-.3, mix=0)]
    O = rect(.17, .045, .020, Q(5, 2))
    out += [skin('gold', [np.c_[O(0)[0] * k, np.full(len(O(0)[0]), z)] for k, z in ((1.12, .0), (1.0, .10), (.42, .20))], [np.c_[O(0)[1], np.full(len(O(0)[0]), .1)]] * 3, np.repeat([.75, .45, .3], len(O(0)[0]))),
            skin('red', [np.c_[O(0)[0] * k, np.full(len(O(0)[0]), z)] for k, z in ((.60, .168), (.50, .186))], [np.c_[O(0)[1], np.full(len(O(0)[0]), .2)]] * 2, .1)]
    return move(out, sdf.rot((1, 0, 0), -math.radians(lean)))


def umbrella_stand():
    out = [lathe('metal', Q([(.062, .235), (.072, .240), (.076, .232), (.070, .05), (.078, .012), (.074, 0)], [(.070, .24), (.076, 0)]), Q(20, 8), mix=dark(0, .1, .5)), lathe('iron', [(0, .19), (.066, .238)], Q(20, 8), mix=.5)]
    for i, (slot, x, y, a) in enumerate((('red', -.02, .01, 6), ('gold', .025, -.005, -8))):
        p = [lathe(slot, Q([(.007, .43), (.024, .37), (.030, .28), (.016, .10)], [(.007, .43), (.030, .30), (.016, .12)]), Q(10, 5), mix=dark(.15, .40, .5)), post('woodDark', (0, 0, .42), (0, 0, .50), .008, .008, Q(8, 4), k=2)]
        k = np.linspace(0, math.pi, Q(8, 4)); c = np.stack([.024 - .024 * np.cos(k), k * 0, .50 + .026 * np.sin(k)], 1)
        p.append(rope('woodDark', c, np.repeat(V(0, 1, 0)[None], len(k), 0), .008, Q(8, 4), False))
        out += move(p, sdf.rot((0, 1, 0), math.radians(a)), (x, y, .02))
    return out


def pizza_boxes(n=5, w=.235, seed=1):
    rng, out = np.random.default_rng(seed), []
    for i in range(n):
        out += move(slab(('woodPale', 'trim')[i % 2], rect(w, w, .008, 1), 0, .030, .003, mix=.12 + .2 * rng.random()), turn(rng.uniform(-.10, .10)), (rng.uniform(-.006, .006), 0, i * .0315))
    z = n * .0315 + .0006
    return out + ([ring2('red', (0, 0), .060, .007, z, n=20), dot('red', (0, 0), .022, z, 12)] if not LIGHT[0] else [dot('red', (0, 0), .055, z, 8)])


def clock(r=.135):
    """flat"""
    out = [solid('woodDark', disc(r, Q(36, 12)), Q([(0, 0, 1, 0), (0, .026, 1, .2), (.010, .034, .3, 1), (.020, .030, -.6, .8), (.022, .012, -1, .2)], [(0, 0, 1, 0), (.004, .032, .7, .7), (.022, .012, -.6, .8)])), dot('trim', (0, 0), r - .021, .013, Q(36, 12), 0)]
    for i in range(0, 12, Q(1, 3)):
        a = i * math.tau / 12; c, s = math.sin(a), math.cos(a)
        out.append(line('iron', [(c * r * .68, s * r * .68), (c * r * .78, s * r * .78)], .008, .0145))
    return out + [line('iron', [(0, 0), (-r * .34, r * .26)], .011, .015), line('iron', [(0, 0), (r * .20, r * .56)], .008, .0155), dot('red', (0, 0), .010, .016, 8)]


def coil(r=.15, n=4, t=.020):
    """a rope laid down in a ring"""
    out = []
    for i in range(n):
        q, m = r - (i % 2) * .012, Q(24, 9)
        a = np.arange(m) / m * math.tau
        out.append(rope('rope', np.stack([np.cos(a) * q, np.sin(a) * q, np.full(m, t + i * t * 1.7)], 1), np.repeat(V(0, 0, 1)[None], m, 0), t, Q(8, 4), True, mix=.12 * (i % 2)))
    return out


def oars(L=1.05):
    """flat: two oars, crossed"""
    out = []
    for q in (1, -1):
        p = [post('woodPale', (0, -L / 2, .014), (0, L * .30, .014), .012, .012, Q(8, 4), k=2)]
        o = np.array([(.012, L * .27), (.046, L * .36), (.050, L * .47), (.030, L / 2), (-.030, L / 2), (-.050, L * .47), (-.046, L * .36), (-.012, L * .27)])
        p += [cap('trim' if q > 0 else 'wain', np.c_[o[::-1] if q < 0 else o, np.full(8, .020)], mix=.0), solid('woodPale', lambda i, o=o: (o, unit(o - o.mean(0))), [(0, .004, 1, 0), (0, .020, 1, .2)], .3)]
        out += move(p, sdf.rot((0, 0, 1), math.radians(24) * q), (0, 0, .012 * (q > 0)))
    return out


def corner(pts, slot, h=.10, topslot=None):
    """a raised corner behind the low wall, outline in metres: a step up, so it is neither floor nor counter"""
    p = np.asarray(pts, float)
    if ((p[:, 0] * np.roll(p[:, 1], -1)) - (np.roll(p[:, 0], -1) * p[:, 1])).sum() < 0:
        p = p[::-1]
    e = unit(np.roll(p, -1, 0) - p); n = np.stack([e[:, 1], -e[:, 0]], 1)
    out = [quad(slot, [(*p[i], 0), (*p[(i + 1) % len(p)], 0), (*p[(i + 1) % len(p)], h), (*p[i], h)], (*n[i], 0), np.array([.6, .6, .1, .1])) for i in range(len(p))]
    return out + [cap(topslot or slot, np.c_[p, np.full(len(p), h)], mix=.12)]
