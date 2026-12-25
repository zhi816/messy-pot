"""The corner pizza shop: dough, mozzarella, bacon, pizza before and after the oven, cola.  Same clay-toy finish as foods.py, which builds and exports them.

    item_dough_raw                         a rested ball of dough, floured
    item_mozzarella_raw / _cut             a tied ball / the same ball half sliced
    item_bacon_raw / _cut                  three rashers / a heap of short pieces
    item_pizza_base                        a pizza being put together: the pressed dough,
    + item_pizza_top_<topping>             and one layer per topping, all at the same origin.  They leave room for each other: any mix works, in any order
    dish_pizza_margherita / _mushroom / _bacon    out of the oven, without a plate: it goes on a plate or in a box
    dish_cola                              the cup is its own container

Names follow docs/art/FOOD_MODELS_NEEDED.md.

Bottom centre at the origin, front = -Y.  A pizza is .33 across, so it sits on the game's plate (ware_plate at 1.2) with the rim showing.
"""
from doll_body import *
from chef_body import normals
from dishes import banded, herb, loft
from foods import LIGHT, P_, decal, keep, mushroom_slice, oval, place, solid, tomato_slice

N = lambda fine, light: light if LIGHT[0] else fine
TAU = math.tau


def turn(a):
    return sdf.rot((0, 0, 1), a)


def at(a, r, z=0.0):
    """polar place on the table: 0 = front, + = to the right"""
    return V(math.sin(a) * r, -math.cos(a) * r, z)


def thick(parts):
    """white things with a body: they shade what lies beside them, unlike painted highlights in the same colour"""
    for p in parts:
        p.var = 'thick'
    return parts


def drop(parts, z=0.0):
    """lower a finished group until it touches the table"""
    lo = min(p.v[:, 2].min() for p in parts)
    return place(parts, np.eye(3), (0, 0, z - lo))


# ------------------------------------------------------------------ dough
def dough_raw():
    """soft enough to sag: widest low down, a fold tucked in where it was rolled up, flour on top"""
    spiral = lambda P: np.arctan2(P[:, 0], -P[:, 1])

    def f(P):
        a, r = spiral(P), np.hypot(P[:, 0], P[:, 1])
        k = 1 + .026 * np.cos(2 * a + .7) + .016 * np.cos(3 * a + 2.1)
        q = np.stack([P[:, 0] / k, P[:, 1] / k, P[:, 2]], 1)
        d = sdf.smin(sdf.ellipsoid(q, V(0, 0, .038), (.0900, .0880, .0400)), sdf.ellipsoid(q, V(-.004, .004, .056), (.0640, .0620, .0330)), .030)
        t = (a + .4) % TAU                                          # the seam: one turn, from the side of the ball into the middle
        s = r - (.056 - .0072 * t)
        cut = np.exp(-(s / .0042) ** 2) * smoothstep(.0, .5, t) * smoothstep(TAU, TAU - 1.1, t)
        return np.maximum(d + .0065 * cut * (P[:, 2] > .04), -P[:, 2])

    def flour(P, n):
        a, r = spiral(P), np.hypot(P[:, 0], P[:, 1])
        return np.clip(.82 * smoothstep(.45, .95, n[:, 2]) * smoothstep(.078, .040, r + .010 * np.cos(3 * a + 1)) - .5 * smoothstep(.70, .35, n[:, 2]), 0, 1)
    out = [sculpt('dough', 'body', 'food', 'food', 'dough', f, (-.11, -.11, -.006), (.11, .11, .10), N(2200, 1400), h=.0022, slot2='white', mix=flour, cut=lambda P: P[:, 2] < .0008)]
    return out


R0, RIM = .1650, .0330


def crust_radius(a, k=1.0):
    return R0 * (1 + k * (.009 * np.cos(3 * a + 1) + .009 * np.cos(5 * a + 2.4) + .005 * np.cos(9 * a)))


def crust(slot, puff=1.0, mix=None, seg=64):
    """the round of dough: a flat middle, a fat rim that is never the same height twice"""
    seg = N(seg, 26)
    prof = [(0, .0120), (.70, .0120), (.800, .0135), (.850, .0215), (.900, .0300), (.945, .0325), (.985, .0265), (1.0, .0165), (.985, .0065), (.940, .0008), (.0, .0)]
    if LIGHT[0]:
        prof = [(0, .0120), (.780, .0125), (.855, .0245), (.925, .0325), (.990, .0235), (1.0, .0100), (.955, .0)]

    def ring_(a):
        h = 1 + puff * (.12 * np.cos(7 * a + .5) + .10 * np.cos(4 * a + 2))
        return np.array([(r * crust_radius(a), z if z <= .0135 else .0125 + (z - .0125) * h) for r, z in prof])
    v, f, _, (a, row) = revolve(ring_, seg)
    return P_(slot, v, f, normals(v, f, weld=True), None if mix is None else mix(a, np.hypot(v[:, 0], v[:, 1]) / crust_radius(a), v))


def pizza_base():
    """pressed out by hand, still raw"""
    return [crust('dough', .5, lambda a, r, v: np.clip(.55 * smoothstep(.55, .95, .5 + .5 * np.cos(5 * a + 9 * r)) + .25 * (r < .80), 0, 1) * (r < .97))]


FLOOR = .0120                                                       # top of the dough where the toppings lie


# ------------------------------------------------------------------ tomato layer
def sauce(z=FLOOR, r=.132, thick=.0045, seg=44):
    """spread with the back of a spoon: a wavy edge and a lighter swirl"""
    edge = lambda a: r * (1 + .020 * np.cos(4 * a + .6) + .016 * np.cos(7 * a + 2))
    rows = [(0, 1), (.18, 1), (.36, .84), (.54, 1), (.72, .84), (.88, 1), (.965, .80), (1.0, .0)]
    if LIGHT[0]:
        rows = [(0, 1), (.94, 1), (1.0, .0)]
    v, f, _, (a, row) = revolve(lambda a: np.array([(k * edge(a), z - .0006 + thick * h) for k, h in rows]), N(seg, 24))
    t = np.hypot(v[:, 0], v[:, 1]) / r
    return P_('soup', v, f, normals(v, f, weld=True), np.clip(.55 * (.5 + .5 * np.cos(t * 19 - a)) * (t > .1) * (t < .92), 0, 1) if not LIGHT[0] else np.full(len(v), .16))


SLICES = [(.50, .090), (2.30, .094), (4.35, .090), (3.30, .034)]        # rounds of tomato, half sunk into the sauce
CHEESE = [(1.40, .092), (3.30, .100), (5.45, .092), (.30, .022)]           # cheese goes in between
THIRD = [(1.03, .070), (2.10, .066), (3.14, .070), (4.18, .076), (5.22, .062), (6.24, .068)]      # mushrooms lie across both, just high enough
STRIPS = [(-.006, .000, 2.27), (.102, -.024, 1.57), (.066, .084, 2.62), (-.042, .096, .52), (-.102, -.036, 1.92), (.006, -.108, .18)]      # bacon (x, y, turn): one in the middle, five outside, clear of every mushroom


def on_tomato():
    out = [sauce()]
    for k, (a, r) in enumerate(SLICES):
        s = tomato_round(k * 1.3, .0345, .0085)
        out += place(s, turn(a) @ sdf.rot((1, 0, 0), .04 * (-1) ** k), at(a, r, FLOOR - .0014))
    return out


# ------------------------------------------------------------------ mozzarella
def cheese_round(r=.050, h=.022, seed=0, seg=30, body=0.0):
    """a slice of fresh mozzarella: one white all through, soft uneven edge.  body = this one is the end of the ball, so deep, face up"""
    seg = N(seg, 14)
    k = lambda a: 1 + .026 * np.cos(2 * a + seed) + .016 * np.cos(3 * a + seed * 2.1)
    prof = np.array([(0, h), (.50, h * 1.01), (.84, h), (.95, h * .94), (1.0, h * .60), (.985, h * .22), (.90, .0005), (0, 0)])
    if LIGHT[0]:
        prof = prof[[0, 2, 4, 6]]
    if body:
        t = np.radians([12, 30, 48, 66, 82, 90] if not LIGHT[0] else [24, 56, 90])
        prof = np.vstack([prof[:-3] if not LIGHT[0] else prof[:-1], np.stack([np.cos(t), h * .4 - np.sin(t) * body], 1)])
    v, f, _, (a, row) = revolve(lambda a: prof * [r * k(a), 1], seg)
    q = np.hypot(v[:, 0], v[:, 1]) / r
    return thick([P_('light', v, f, normals(v, f, weld=True), .06 + .15 * smoothstep(.74, 1.0, q) + .06 * (v[:, 2] < h * .5))])


def mozzarella_raw():
    """a ball tied off with twine: the neck and the string tell it from dough and egg"""
    prof = np.array([(0, .1580), (.0110, .1560), (.0190, .1490), (.0195, .1420), (.0130, .1340), (.0125, .1300), (.0210, .1240), (.0440, .1140), (.0640, .0930), (.0740, .0660), (.0700, .0340), (.0480, .0080), (.0220, .0005), (0, 0)])

    def warp(v):                                                    # the skin gathers towards the string
        a, r = np.arctan2(v[:, 0], -v[:, 1]), np.hypot(v[:, 0], v[:, 1])
        g = smoothstep(.070, .118, v[:, 2])
        k = 1 + .075 * np.cos(7 * a) * g * (v[:, 2] < .1295) + .10 * np.cos(5 * a + 1) * (v[:, 2] > .137) * smoothstep(.0, .012, r)
        lean = .010 * smoothstep(.09, .158, v[:, 2])
        return np.stack([v[:, 0] * k + lean, v[:, 1] * k, v[:, 2]], 1)
    out = thick([solid('light', curve(prof, np.r_[np.linspace(0, .34, 11), np.linspace(.40, 1, 9)]), 42, warp, mix=lambda v, r: .04 + .12 * smoothstep(.055, .0, v[:, 2]) + .14 * np.exp(-((v[:, 2] - .1310) / .007) ** 2))])
    for z, tilt in ((.1335, .10), (.1292, -.08)):                   # two turns of twine
        c, fa, n = ring(V(.0066, 0, z), sdf.rot((0, 1, 0), tilt), .0142, .0031, N(20, 10), N(8, 5))
        out.append(P_('caramel', c, fa, n))
    for s, L in ((1, .030), (-1, .024)):                            # and its two ends
        c = sdf.bezier([(.0066 + s * .003, -.0150, .1315), (.0066 + s * .012, -.0220, .1330), (.0066 + s * L * .8, -.0260, .1240), (.0066 + s * L, -.0290, .1130)], N(8, 5))
        v, fa, n = sweep(c, np.repeat(V(0, -1, .4)[None], len(c), 0), .0027, .0027, N(7, 4))
        out.append(P_('caramel', v, fa, n))
    return out


def mozzarella_cut():
    """the ball half sliced: three rounds still leaning on the rest of it"""
    out, u = [], unit(V(.93, .36, 0))                               # the row runs to the right and a little away
    look = lambda lean: basis(unit(-u * math.sin(lean) + V(0, -.42, math.cos(lean))), (0, 0, 1))      # faces look left, up and to the player
    for i, (d, r) in enumerate(((-.086, .0520), (-.040, .0610), (.008, .0650))):
        out += place(drop(place(cheese_round(r, .0230, 1 + i * 1.9, 34), look(.98))), np.eye(3), u * d)
    return out + place(drop(place(cheese_round(.0640, .0100, 5, 38, body=.0560), look(.98))), np.eye(3), u * .064)


def on_mozzarella():
    out = []
    for k, (a, r) in enumerate(CHEESE):
        g = cheese_round(.0350 - .002 * (k % 2), .0085, k * 1.7, 24)
        out += place(g, turn(a) @ sdf.rot((1, 0, 0), .04 * (-1) ** k), at(a, r, FLOOR - .0010))
    return out


# ------------------------------------------------------------------ bacon
RAW = (('cut', .15), ('bacon', .30), ('cut', .15), ('bacon', .28), ('cut', .12))
RAW2 = (('cut', .22), ('bacon', .40), ('cut', .10), ('bacon', .16), ('cut', .12))
DONE = (('fat', .15), ('bacon', .32), ('fat', .13), ('bacon', .30), ('fat', .10))


def rasher(c, nrm, w, h, bands=RAW, seed=0.0, mix=0.0, short=False):
    """a strip of bacon along c: lean and fat run its whole length, their border wanders and stays sharp"""
    c = np.asarray(c, float)
    M = len(c)
    T = unit(np.gradient(c, axis=0))
    Nn = unit(np.asarray(nrm) - (np.asarray(nrm) * T).sum(1, keepdims=True) * T)
    B = np.cross(T, Nn)
    s = np.linspace(0, .30 if short else 1, M)
    u = np.r_[0, np.cumsum([q for _, q in bands])] * 2 - 1
    wav = lambda k: .10 * np.sin(s * 9 + seed + k * 2.1) + .06 * np.sin(s * 17 + seed * 2 + k)
    top = [np.full(M, u[0])] + [np.full(M, q) + wav(i) for i, q in enumerate(u[1:-1])] + [np.full(M, u[-1])]
    W = w * (1 + .05 * np.sin(s * 11 + seed))
    end = np.ones(M)
    end[[0, -1]] = .88
    # around: left edge, four borders, right edge, then back underneath
    G = [c + B * (W * end * top[k])[:, None] + Nn * h * (.30 if k in (0, len(top) - 1) else 1.0) for k in range(len(top))]
    G += [c + B * (W * end * q)[:, None] - Nn * h * .75 for q in ((.0,) if LIGHT[0] else (.80, -.80))]
    G = np.stack(G)                                                 # (around, along, 3)
    v, f, n = grid(G, True)
    K = len(G)
    q = v - v.mean(0)
    mid = v[f].mean(1)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    near = np.abs(((mid[:, None] - c[None]) ** 2).sum(2)).argmin(1)
    if np.einsum('ij,ij->', mid - c[near], fn) < 0:
        f, n = f[:, ::-1], -n
    if LIGHT[0]:                                                    # only the top is seen: its edges turn away softly instead of going dark
        for k, s_ in ((0, -1), (len(top) - 1, 1)):
            n[k * M:(k + 1) * M] = unit(B * s_ * .8 + Nn * .6)
    # ends: a fan each
    e0, e1 = np.arange(K) * M, np.arange(K) * M + M - 1
    b = len(v)
    v = np.vstack([v, v[e0], v[e1]])
    n = np.vstack([n, np.tile(-T[0], (K, 1)), np.tile(T[-1], (K, 1))])
    capf = []
    for o, d in ((b, -T[0]), (b + K, T[-1])):
        tri = np.array([(o, o + i, o + i + 1) for i in range(1, K - 1)])
        a_ = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]]).sum(0)
        capf.append(tri if a_ @ d > 0 else tri[:, ::-1])
    col = np.r_[np.repeat(np.arange(K), M), np.full(2 * K, 99)]
    J = len(top)
    fc = col[f]
    span = np.where((fc.max(1) - fc.min(1)) > 1, K - 1, fc.min(1))      # which strip of the section a face belongs to
    slots = [q for q, _ in bands] + ['bacon'] * (K - J + 1)
    out = []
    for name in dict.fromkeys(slots):
        sel = np.isin(span, [i for i, q_ in enumerate(slots) if q_ == name])
        F = np.vstack([f[sel]] + (capf if name == 'bacon' else []))
        ids, g = np.unique(F, return_inverse=True)
        out.append(P_(name, v[ids], g.reshape(-1, 3), n[ids], np.full(len(ids), mix)))
    return out


def wave(p0, p1, amp, k, z, M, phase=0.0, bend=0.0):
    """a rippled line from p0 to p1 and the direction its face looks"""
    t = np.linspace(0, 1, M)
    d = np.asarray(p1, float) - p0
    side = unit(np.cross(V(0, 0, 1), np.r_[d, 0][:3]))
    c = np.c_[np.asarray(p0) + d * t[:, None], np.zeros(M)][:, :3] + side * (bend * np.sin(t * math.pi))[:, None]
    c[:, 2] = z + amp * np.sin(t * k * TAU + phase)
    T = unit(np.gradient(c, axis=0))
    return c, unit(V(0, 0, 1) - T * T[:, 2:3])


def bacon_raw():
    """three rashers fanned out over each other"""
    out = []
    for i, (x, y, yaw, z) in enumerate(((.002, .050, .16, .0130), (-.002, .004, .02, .0230), (.002, -.044, -.12, .0330))):
        d = V(math.cos(yaw), math.sin(yaw))
        c, n = wave(V(x, y) - d * .108, V(x, y) + d * .108, .0058, 2.5, z, N(25, 13), i * 1.7)
        n = unit(n + V(0, -.22, 0))
        out += rasher(c, n, .0310, .0052, RAW2 if i == 1 else RAW, i * 2.2)
    return drop(out)


def bacon_cut():
    """squares, thrown on a heap"""
    out = []
    for i, (a, r, z, lean) in enumerate(((.30, .062, 0, .16), (1.50, .070, 0, .22), (2.70, .062, 0, .18), (3.85, .068, 0, .20), (5.05, .068, 0, .18), (.95, .028, .0225, .20), (3.05, .028, .0245, .22), (4.90, .012, .0430, .18))):
        yaw = i * 1.9 + .4
        d = V(math.cos(yaw), math.sin(yaw))
        c, n = wave(-d * .036, d * .036, .0040, .8, .0, N(10, 5), i)
        g = rasher(c, n, .0290, .0058, RAW if i % 2 else RAW2, i * 1.7, short=True)
        q = at(a, 1)
        R = sdf.rot(np.cross(V(0, 0, 1), q), lean)
        out += place(drop(place(g, R)), np.eye(3), at(a, r, z))
    return out


def on_bacon():
    out = []
    for i, (x, y, yaw) in enumerate(STRIPS):
        d = V(math.cos(yaw), math.sin(yaw))
        p = V(x, y)
        c, n = wave(p - d * .031, p + d * .031, .0022, 1.0, FLOOR + .0108, N(13, 6), i * 2.1)
        out += rasher(c, n, .0185, .0036, RAW if i % 2 else RAW2, i * 1.9, short=True)
    return out


# ------------------------------------------------------------------ mushroom layer
def mushroom_plan(t):
    """the light slice, lying flat: eleven corners, brown band on the cap"""
    h = np.array([(0, .0935), (.0430, .0815), (.0700, .0520), (.0640, .0290), (.0215, .0350), (.0200, -.0250)])
    skin = np.array([1, 1, 1, 1, 0, 0], bool)
    p, skin = np.vstack([h, h[:0:-1] * [-1, 1]]), np.r_[skin, skin[:0:-1]]
    c, K = np.array([0, .045]), len(p)
    e = [np.array([(p[i - 1] - p[i])[::-1] * [1, -1], (p[i] - p[(i + 1) % K])[::-1] * [1, -1]]) for i in range(K)]
    nx = unit(np.array([unit(q).sum(0) for q in e]))
    nx = nx if (nx * (p - c)).sum() > 0 else -nx
    inner = p - nx * (.0115 * skin + .0030)[:, None]
    lay = lambda q, z: np.c_[q, np.full(K, z)]
    v = np.vstack([[(*c, t)], lay(inner, t), lay(p, t * .86), lay(p, 0)])
    up = V(0, 0, 1)
    n = np.vstack([[up], np.tile(up, (K, 1)), unit(np.c_[nx, np.full(K, .9)]), unit(np.c_[nx, np.full(K, .1)])])
    f, on = [(0, 1 + i, 1 + (i + 1) % K) for i in range(K)], [False] * K
    for k in (0, 1):
        A, B = 1 + k * K, 1 + (k + 1) * K
        for i in range(K):
            j = (i + 1) % K
            f += [(A + i, B + i, B + j), (A + i, B + j, A + j)]
            on += [bool(skin[i] and skin[j])] * 2
    f, on = np.array(f), np.array(on)
    if np.cross(v[f[0, 1]] - v[0], v[f[0, 2]] - v[0])[2] < 0:
        f = f[:, ::-1]
    out = []
    for slot, sel in (('cut', ~on), ('cap', on)):
        ids, g = np.unique(f[sel], return_inverse=True)
        out.append(P_(slot, v[ids], g.reshape(-1, 3), n[ids]))
    return keep(out)


def tomato_plan(turn_, r, h):
    """the light round of tomato: twelve corners, four chambers, a pair of seeds in each"""
    K = 12
    a = np.arange(K) / K * TAU
    ring_ = lambda q, z: np.stack([np.sin(a) * q, np.cos(a) * q, np.full(K, z)], 1)
    up = V(0, 0, 1)
    f = np.array([(0, 1 + (i + 1) % K, 1 + i) for i in range(K)])
    out = [P_('flesh', np.vstack([[(0, 0, h)], ring_(r * .90, h)]), f, np.tile(up, (K + 1, 1)), np.r_[1, np.full(K, .25)])]
    side = np.stack([np.sin(a), np.cos(a), a * 0], 1)
    v = np.vstack([ring_(r * .90, h), ring_(r, h * .55), ring_(r * .97, 0)])
    f = np.array([t for k in (0, 1) for i in range(K) for j in ((i + 1) % K,) for t in ((k * K + i, k * K + j, (k + 1) * K + j), (k * K + i, (k + 1) * K + j, (k + 1) * K + i))])
    if np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]]) @ (side[0] + up) < 0:
        f = f[:, ::-1]
    out.append(P_('tomato', v, f, unit(np.vstack([side * .5 + up, side + up * .3, side]))))
    for k in range(4):
        b = turn_ + k * TAU / 4
        spot = lambda da, q, z: V(math.sin(b + da) * r * q, math.cos(b + da) * r * q, z)
        v = np.array([spot(-.52, .74, h + .0006), spot(0, .80, h + .0006), spot(.52, .74, h + .0006), spot(.34, .38, h + .0006), spot(-.34, .38, h + .0006)])
        out.append(P_('gel', v, np.array([(0, 2, 1), (0, 3, 2), (0, 4, 3)]), np.tile(up, (5, 1))))
        for da, q in ((-.24, .62), (.24, .60)):
            o, s = spot(da, q, h + .0012), r * .085
            d, e = V(math.sin(b + da), math.cos(b + da), 0), V(math.cos(b + da), -math.sin(b + da), 0)
            v = np.array([o + d * s * 1.5, o + e * s, o - d * s * 1.5, o - e * s])
            out.append(P_('seed', v, np.array([(0, 2, 1), (0, 3, 2)]), np.tile(up, (4, 1))))
    for q in out:                                                   # everything here faces up
        if np.cross(q.v[q.f[0, 1]] - q.v[q.f[0, 0]], q.v[q.f[0, 2]] - q.v[q.f[0, 0]])[2] < -1e-12 and q.slot != 'tomato':
            q.f = q.f[:, ::-1]
    return keep(out)


def tomato_round(turn_, r, h):
    return tomato_plan(turn_, r, h) if LIGHT[0] else tomato_slice(turn_, r, h)


def flat_mushroom(a, r, yaw, z, s=.44):
    """one slice lying on its side"""
    R = turn(yaw) @ sdf.rot((1, 0, 0), -math.pi / 2)
    g = place(mushroom_plan(.026), turn(yaw), s=s) if LIGHT[0] else place(mushroom_slice(.026), R, s=s)
    c = np.vstack([p.v for p in g])
    return place(g, np.eye(3), at(a, r) - (c.max(0) + c.min(0)) / 2 * [1, 1, 0] + V(0, 0, z - c[:, 2].min()))


def on_mushroom():
    return [p for i, (a, r) in enumerate(THIRD) for p in flat_mushroom(a, r, a * 1.9 + .5, FLOOR + .0036 + .0008 * (i % 2), .46)]


# ------------------------------------------------------------------ out of the oven
def baked_crust():
    rng = np.random.default_rng(3)
    spots = [(rng.uniform(0, TAU), rng.uniform(.86, .97), rng.uniform(.05, .13), rng.uniform(.5, 1)) for _ in range(20)]

    def brown(a, r, v):
        m = .30 * smoothstep(.80, .93, r) + .18 * np.cos(5 * a + 1) * (r > .82) + .25 * smoothstep(.020, .006, v[:, 2]) * (r > .9)
        for a0, r0, s, k in spots:
            d = np.hypot((np.angle(np.exp(1j * (a - a0)))) * .92, (r - r0) * 1.1)
            m = np.maximum(m, k * np.exp(-(d / s) ** 2))
        return m
    return crust('crust', 1.0, brown, 72)


def melt(pools, z=FLOOR + .0030, h=.0062, tris=1500, join=.018, seed=1, brown=.8):
    """cheese that ran together: soft-edged pools with toasted bubbles"""
    rng = np.random.default_rng(seed)
    C = [(at(a, r)[:2], q) for a, r, q in pools]

    def lat(P):
        a = np.arctan2(P[:, 1], P[:, 0])
        d = [np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) - q * (1 + .07 * np.cos(3 * np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]) + i * 1.7)) for i, (c, q) in enumerate(C)]
        return sdf.smax(sdf.union(d, join), np.hypot(P[:, 0], P[:, 1]) - .1330 * (1 + .012 * np.cos(6 * a)), .010)
    bub = [(C[i % len(C)][0] + rng.uniform(-.62, .62, 2) * C[i % len(C)][1], rng.uniform(.0065, .0125)) for i in range(max(len(C) * 3, 18))]

    def f(P):
        l = lat(P)
        t = h * (.70 + .30 * smoothstep(-.004, -.022, l))
        for c, s in bub:
            t = t + .0022 * np.exp(-((P[:, 0] - c[0]) ** 2 + (P[:, 1] - c[1]) ** 2) / s ** 2)
        return pad(P[:, 2] - z, l, t, .0030) * .9

    def toast(P, n):
        m = .22 * smoothstep(-.010, .0, lat(P))
        for c, s in bub[::2]:
            m = np.maximum(m, brown * np.exp(-((P[:, 0] - c[0]) ** 2 + (P[:, 1] - c[1]) ** 2) / (s * 1.15) ** 2))
        return m
    p = sculpt('cheese', 'body', 'food', 'food', 'cheese', f, (-.142, -.142, z - .003), (.142, .142, z + h + .007), N(tris, 900), h=.0021, slot2='garlicBrown', mix=toast, cut=lambda P: P[:, 2] < z + .0006)
    return p, f


def basil(a, r, yaw, L, z, tip=.12):
    """a fat glossy leaf, cupped along its rib"""
    t = np.linspace(0, 1, N(10, 6))
    w = L * .36 * np.sin(np.clip(t * .97 + .015, 0, 1) ** .80 * math.pi) ** .75 + .0004
    x = np.array([-1, -.55, -.10, 0, .10, .55, 1, 0]) if not LIGHT[0] else np.array([-1, 0, 1, 0])
    up = np.array([0, .0022, .0004, -.0010, .0004, .0022, 0, -.0026]) if not LIGHT[0] else np.array([0, .0004, 0, -.0026])
    c = np.stack([t * 0, (t - .5) * L, .0100 * np.sin(t * math.pi) * L / .05 - .003 * t], 1)
    G = c[:, None] + np.stack([w[:, None] * x, np.zeros((len(t), len(x))), (w[:, None] * np.abs(x)) * .30 + up[None] * np.sin(t * math.pi)[:, None]], 2)
    v, f, n, row = loft(G)
    col = np.repeat(np.arange(len(x)), len(t))
    rib = np.isin(col, (3,) if not LIGHT[0] else (1,))
    return place([P_('leaf', v, f, n, .15 + .55 * rib * (1 - t[row]) + .25 * (np.isin(col, (1, 5)) * (row % 2) if not LIGHT[0] else 0))], turn(yaw) @ sdf.rot((1, 0, 0), tip), at(a, r, z))


def margherita():
    """red with white pools and green leaves"""
    out = [baked_crust(), sauce()]
    m, f = melt([(.95, .092, .036), (2.25, .078, .032), (3.45, .092, .037), (4.70, .088, .034), (5.95, .080, .033), (.60, .010, .030)], tris=1800, join=.012, seed=4, brown=.80)
    out.append(m)
    for a, r, k in ((1.62, .096, 0), (3.98, .056, 1), (5.32, .104, 2), (2.86, .108, 3)):        # rounds of tomato, sunk into the sauce
        out += place(tomato_round(k * 1.3, .0265, .0085), turn(a) @ sdf.rot((1, 0, 0), .05), at(a, r, FLOOR + .0024))
    for a, r, yaw, L in ((.30, .062, .9, .058), (1.55, .046, 2.7, .050), (3.05, .054, 4.6, .056), (4.40, .112, 5.6, .046), (6.05, .108, 1.9, .046)):
        out += basil(a, r, yaw, L, FLOOR + .0110, .06)
    return out


def mushroom_pizza():
    """golden all over, the mushroom outline six times"""
    out = [baked_crust(), sauce()]
    m, f = melt([(.2, .088, .044), (1.15, .080, .050), (2.3, .090, .042), (3.3, .080, .050), (4.35, .090, .043), (5.4, .082, .048), (0, 0, .050)], tris=2100, join=.030, seed=9, brown=1.0)
    out.append(m)
    for i, (a, r, yaw) in enumerate(((.42, .084, .5), (1.60, .080, 1.9), (2.72, .092, 3.6), (3.95, .078, .2), (5.18, .092, -.9), (.9, .010, 2.7), (6.05, .040, 5.2))[:6]):
        out += flat_mushroom(a, r, yaw, FLOOR + .0066, .46 if i % 2 else .50)
    rng = np.random.default_rng(6)
    for i in range(N(16, 9)):                                       # chopped parsley
        a, r = i * 2.4 + .9, .118 * math.sqrt((i + .8) / N(17, 10))
        p, n = on_surface(f, at(a, r, .10), (0, 0, -1))
        out.append(decal('herb', f, p + V(0, 0, .05), (0, 0, -1), oval(.0042, .0026, i * 1.3, N(7, 4)), .0014, up=(0, 1, 0)))
    return out


def bacon_pizza():
    """long red-brown rashers across the cheese"""
    out = [baked_crust(), sauce()]
    m, f = melt([(.1, .088, .043), (1.2, .082, .046), (2.2, .090, .040), (3.25, .082, .047), (4.4, .088, .042), (5.35, .080, .046), (0, 0, .046)], tris=1900, join=.026, seed=21, brown=.90)
    out.append(m)
    for i, (x, y, yaw, L, z) in enumerate(((-.026, .080, -.24, .130, 0), (-.050, .026, -.46, .118, 0), (.074, .020, -.66, .100, 0), (.030, -.044, -.34, .146, 0), (-.058, -.058, -.56, .090, 0), (.044, -.102, .06, .084, 0))):
        d = V(math.cos(yaw), math.sin(yaw))
        p = V(x, y)
        c, n = wave(p - d * L / 2, p + d * L / 2, .0042, L / .045, FLOOR + .0150 + z, N(int(L / .0058), int(L / .016)), i * 1.3)
        out += rasher(c, n, .0165, .0036, DONE, i * 1.9, .22)
    return out


# ------------------------------------------------------------------ cola
def dot(slot, f, o, d, r, h, n):
    """a round painted spot; the light one is a flat fan that keeps its corners"""
    if not LIGHT[0]:
        return [decal(slot, lambda P: f(P) - (h - .0010), o, d, oval(r, r, 0, n), .0009, mids=(.5,))]
    p, m = on_surface(f, o, d)
    q = oval(r * 1.04, r * 1.04, 0, n) @ basis(m)[:, :2].T + p
    v = np.vstack([p, sdf.project(f, q, 3)]) + m * h
    fa = np.array([(0, 1 + i, 1 + (i + 1) % n) for i in range(n)])
    if np.cross(v[1] - v[0], v[2] - v[0]) @ m < 0:
        fa = fa[:, ::-1]
    return keep([P_(slot, v, fa, np.tile(m, (len(v), 1)))])


def cup_radius(z):
    return .0440 + (.0625 - .0440) * z / .168


def cola():
    """our own red cup: loose white bubbles rising up the side, ice and a striped straw.  No lettering, no ribbon, nobody else's mark"""
    H, seg = .168, N(44, 20)
    R = cup_radius
    prof = [(0, .1490), (R(.149) - .0040, .1490), (R(.160) - .0036, .1600), (R(H) - .0032, .1690), (R(H) - .0010, .1722), (R(H) + .0024, .1716), (R(H) + .0036, .1686), (R(H) + .0024, .1652), (R(.164), .1640), (R(.030), .0300), (R(.022), .0220), (R(.002), .0030), (R(0) - .003, .0), (0, .0)]
    s = ['sauce', 'light', 'light', 'light', 'light', 'light', 'light', 'light', 'chilli', 'light', 'chilli', 'chilli', 'chilli']
    if LIGHT[0]:
        keep_ = [0, 1, 3, 4, 6, 8, 9, 10, 11]
        prof, s = [prof[i] for i in keep_], ['sauce', 'light', 'light', 'light', 'light', 'chilli', 'light', 'chilli']
    v, f, n, (a, row) = revolve(lambda _: np.array(prof), seg)
    # crisp steps in colour and in shape: every strip gets its own normals
    out = []
    k = row[f].min(1)
    for i, q in enumerate(s):
        sel = k == i
        ids, g = np.unique(f[sel], return_inverse=True)
        flat = q == 'sauce' or (prof[i + 1][0] == 0 and i > 0)
        out.append(P_(q, v[ids], g.reshape(-1, 3), np.tile(V(0, 0, 1 if q == 'sauce' else -1), (len(ids), 1)) if flat else n[ids], .55 * smoothstep(.030, .060, np.hypot(v[ids, 0], v[ids, 1])) if q == 'sauce' else None))
    body = lambda P: (np.hypot(P[:, 0], P[:, 1]) - cup_radius(P[:, 2])) * .98
    for j in range(3):                                              # fizz: bubbles climbing the cup, three times round
        for x, z, r, hollow in ((-.30, .052, .0125, 1), (.10, .070, .0085, 0), (-.18, .091, .0070, 0), (.26, .099, .0135, 1), (-.32, .117, .0085, 0), (.02, .126, .0068, 0), (.50, .131, .0050, 0), (.48, .053, .0055, 0)):
            d = at(j * TAU / 3 + x, 1)
            o = d * .3 + V(0, 0, z)
            out += dot('light', body, o, -d, r, .0010, N(20, 8))
            if hollow:
                out += dot('chilli', body, o, -d, r * .62, .0018, N(16, 7))
    rng = np.random.default_rng(8)
    for x, y, yaw, tx, ty in ((-.024, -.014, .4, .16, .12), (.011, -.029, 1.2, -.16, .14), (-.012, .025, .9, .12, -.18)):        # ice
        w = .0260
        if LIGHT[0]:
            q = np.array([(-w, -w), (w, -w), (w, w), (-w, w)]) * .5
            v, f, n, row = loft([np.c_[q * 1e-6, np.full(4, w * .5)], np.c_[q, np.full(4, w * .5)], np.c_[q, np.full(4, -w * .5)]])
        else:
            q = rounded(np.array([(-w, -w), (w, -w), (w, w), (-w, w)]) * .5, .0034, 3)
            v, f, n, row = loft([np.c_[q * k, np.full(len(q), z)] for k, z in ((1e-6, w * .44), (.55, w * .45), (.88, w * .49), (1, w * .36), (1, -w * .4))])
        out += place(thick([P_('light', v, f, n, np.where(v[:, 2] > w * .40, .20, .62))]), turn(yaw) @ sdf.rot((1, 0, 0), tx) @ sdf.rot((0, 1, 0), ty), (x, y, .1480))
    for i in range(N(14, 0)):                                       # fizz along the wall
        a, r = i * 2.4, R(.149) - rng.uniform(.006, .011)
        q = rng.uniform(.0018, .0034) * N(1, 1.4)
        out.append(decal('cream', lambda P: P[:, 2] - .1490, at(a, r, .2), (0, 0, -1), oval(q, q, 0, N(9, 5)), .0012, up=(0, 1, 0)))
    c = np.vstack([sdf.bezier([(.012, .010, .1420), (.019, .012, .1900), (.024, .014, .2220)], N(9, 5)), sdf.bezier([(.0255, .0145, .2300), (.030, .015, .2400), (.042, .0150, .2475), (.060, .0140, .2520)], N(7, 4))])
    v, f, n = sweep(c, np.repeat(V(0, -1, 0)[None], len(c), 0), .0068, .0068, N(12, 6), cap=.1)
    seg_ = N(12, 6)
    row = np.r_[np.repeat(np.arange(len(c)), seg_), 0, len(c) - 1]
    for name, odd in (('light', 0), ('chilli', 1)):
        sel = row[f].min(1) % 2 == odd
        ids, g = np.unique(f[sel], return_inverse=True)
        out.append(P_(name, v[ids], g.reshape(-1, 3), n[ids]))
    q = c[-1] + unit(c[-1] - c[-2]) * .0010                         # the straw is hollow
    B = basis(unit(c[-1] - c[-2]))
    t = np.linspace(0, TAU, N(12, 6), endpoint=False)
    v = np.vstack([q, q + (np.stack([np.cos(t), np.sin(t)], 1) * .0046) @ B[:, :2].T])
    out.append(P_('stainPale', v, np.array([(0, 1 + i, 1 + (i + 1) % len(t)) for i in range(len(t))]), np.tile(B[:, 2], (len(v), 1))))
    return out


PIZZA = dict(item_dough_raw=dough_raw, item_mozzarella_raw=mozzarella_raw, item_mozzarella_cut=mozzarella_cut, item_bacon_raw=bacon_raw, item_bacon_cut=bacon_cut,
             item_pizza_base=pizza_base, item_pizza_top_tomato=on_tomato, item_pizza_top_mozzarella=on_mozzarella, item_pizza_top_mushroom=on_mushroom, item_pizza_top_bacon=on_bacon,
             dish_pizza_margherita=margherita, dish_pizza_mushroom=mushroom_pizza, dish_pizza_bacon=bacon_pizza, dish_cola=cola)


def book():
    """how the game names a food (docs/levels/data/catalog.json) -> the nodes that show it, all placed at the same origin"""
    from itertools import combinations
    on = {'tomato+': 'item_pizza_top_tomato', 'mozzarella+': 'item_pizza_top_mozzarella', 'mushroom+': 'item_pizza_top_mushroom', 'bacon+': 'item_pizza_top_bacon'}
    out = {'dough': ['item_dough_raw'], 'mozzarella': ['item_mozzarella_raw'], 'mozzarella+': ['item_mozzarella_cut'], 'bacon': ['item_bacon_raw'], 'bacon+': ['item_bacon_cut'], 'cola': ['dish_cola']}
    for k in range(1, len(on) + 1):                                 # whatever a player puts on, in any order, also what no recipe asks for
        for mix in combinations(on, k):
            out['&'.join(['dough', *sorted(mix)])] = ['item_pizza_base'] + [on[q] for q in mix]
    for third, done in ((None, 'dish_pizza_margherita'), ('mushroom+', 'dish_pizza_mushroom'), ('bacon+', 'dish_pizza_bacon')):
        out['bake(' + '&'.join(['dough', *sorted(['tomato+', 'mozzarella+'] + ([third] if third else []))]) + ')'] = [done]
    return out


LIFT = {k: .0225 for k in ('dish_pizza_margherita', 'dish_pizza_mushroom', 'dish_pizza_bacon')}      # height on the game's plate (ware_plate at 1.2)
