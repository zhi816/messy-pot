"""The bay buffet: potato, drumstick, shrimp, greens, tomato and meatballs from raw to cooked, ice cream, and the one burnt lump every food turns into.

    item_potato_raw / _cut / _cooked                two potatoes / pale raw sticks / golden chips in a heap
    item_drumstick_raw / _breaded / _cooked         pink / floury / golden and craggy, the bone always shows
    item_shrimp_raw / _cut / _breaded / _cooked     whole with its head / peeled, tail on / straight in crumbs / golden with red tails
    item_greens_raw / _cooked                       a fresh head / seared: dark, flat, browned stems
    item_tomato_grilled                             three rounds with marks from the griddle
    item_meatball_raw / _cut / _cooked              mince / three raw balls / three seared ones
    dish_ice_cream                                  a waffle bowl with three scoops
    item_burnt                                      charcoal, whatever it was before

Food only, no plate (the mince lies in its butcher's tray).  Bottom centre at the origin, front = -Y, about .12 around.  Names follow docs/art/FOOD_MODELS_NEEDED.md.
"""
from doll_body import *
from chef_body import normals
from dishes import banded, herb, leaf, loft
from foods import LIGHT, P_, decal, keep, oval, place, solid
from pizza import N, TAU, at, basil, drop, thick, tomato_round, turn


# ------------------------------------------------------------------ tools
def worley(P, s, seed=0):
    """scattered points about s apart: distance to the nearest, to the second nearest (both / s), a number that belongs to the nearest,
    and the height of a heap of pebbles of uneven size, one on every point (0..1, no steps anywhere)"""
    Q = P / s + seed * 7.31
    C = np.floor(Q)
    F1, F2, I, H = np.full(len(P), 9.0), np.full(len(P), 9.0), np.zeros(len(P)), np.zeros(len(P))
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1):
                c = C + V(i, j, k)
                h = np.stack([np.modf(np.abs(np.sin(c @ V(127.1, 311.7, 74.7) + a) * 43758.5453))[0] for a in (0, 1.7, 3.1, 5.3)], 1)
                d = np.linalg.norm(Q - c - .15 - .70 * h[:, :3], axis=1)
                near = d < F1
                F2 = np.where(near, F1, np.minimum(F2, d))
                I = np.where(near, h[:, 3], I)
                F1 = np.where(near, d, F1)
                H = np.maximum(H, (.35 + .65 * h[:, 3]) * np.clip(1 - d * d * 1.5, 0, 1))
    return F1, F2, I, H


def crumbs(f, s, amp, seed=0):
    """breadcrumbs on a shape: pebbles of uneven size"""
    def g(P):
        d = f(P)
        near = np.abs(d) < amp * 3 + .004
        if near.any():
            d = d.copy()
            d[near] -= amp * worley(P[near], s, seed)[3]
        return d * .8
    return g


def chips(part, n, size, slot, mix, seed=0):
    """the light version's crumbs: loose flat bits, two triangles each, lying on the very faces they decorate"""
    rng = np.random.default_rng(seed)
    T = part.v[part.f]
    c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    area, m = np.linalg.norm(c, axis=1), unit(c)
    w = area * (m[:, 2] > .30)
    out = []
    for i, k in enumerate(rng.choice(len(T), n, replace=False, p=w / w.sum())):
        a, b = sorted(rng.uniform(.25, .75, 2))
        p = T[k].T @ V(a, b - a, 1 - b)
        s = size * rng.uniform(.75, 1.25)
        v = p + m[k] * .0012 + np.array([(-s, 0), (0, -s * .62), (s * .9, .1 * s), (-.1 * s, s * .62)]) @ (basis(m[k]) @ turn(rng.uniform(0, 6)))[:, :2].T
        out.append(P_(slot, v, np.array([(0, 1, 2), (0, 2, 3)]), np.tile(m[k], (4, 1)), np.full(4, mix[i % len(mix)])))
    return keep(out)


def coated(slot, slot2, f, lo, hi, tris, light, s, amp, tone, seed=0, bits=0, chip=(.9,)):
    """a crumb coat; tone(P, n, crumb 0..1, hollow 0..1) -> blend"""
    s, amp = (s * 1.9, amp * 1.15) if LIGHT[0] else (s, amp)
    h = crumbs(f, s, amp, seed)
    g = lambda P: np.maximum(h(P), -P[:, 2])

    def mix(P, n):
        a, _, i, _ = worley(P, s, seed)
        return np.clip(tone(P, n, i, np.clip(a * a * 1.5, 0, 1)), 0, 1)
    out = [sculpt(slot, 'body', 'food', 'food', slot, g, lo, hi, N(tris, light), h=.0020, slot2=slot2, mix=mix, cut=lambda P: P[:, 2] < .0007)]
    if LIGHT[0] and bits:
        out = keep(out) + chips(out[0], bits, .0078, slot, chip, seed)
    return out


def bar(f, p0, p1, w, thick_, slot='stain'):
    """a mark burnt on by the griddle, seen from above: straight, round ends"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L, a = np.linalg.norm(p1 - p0), math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    q = np.array([(-L / 2, -w), (L / 2, -w), (L / 2 + w * .8, 0), (L / 2, w), (-L / 2, w), (-L / 2 - w * .8, 0)]) if LIGHT[0] else rounded(np.array([(-L / 2 - w * .7, -w), (L / 2 + w * .7, -w), (L / 2 + w * .7, w), (-L / 2 - w * .7, w)]), w * .9, 4)
    q = q @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    m = (p0 + p1) / 2
    return decal(slot, f, (m[0], m[1], .3), (0, 0, -1), q, thick_, mids=(.6,) if not LIGHT[0] else (), up=(0, 1, 0))


def brand(p, d, marks, slot='stain', mix=.10, up=.25):
    """griddle bars over anything: triangles are cut along straight lines, what lies between a pair of lines changes colour.  d = across the bars"""
    d = unit(np.asarray(d, float))
    lines = sorted(q for m in marks for q in m)
    V_, F_ = [], [[], []]                                           # vertices as (xyz, normal, mix); faces outside / inside the bars
    cv = np.c_[p.v, p.n, p.mix]
    top = unit(np.cross(p.v[p.f[:, 1]] - p.v[p.f[:, 0]], p.v[p.f[:, 2]] - p.v[p.f[:, 0]]))[:, 2] > up
    for f, on in zip(p.f, top):
        polys = [cv[f]]
        if on:
            for q in lines:
                nxt = []
                for g in polys:
                    s = g[:, :3] @ d - q
                    if (s > 1e-7).any() and (s < -1e-7).any():
                        for sg in (1, -1):
                            o = []
                            for i in range(len(g)):
                                j = (i + 1) % len(g)
                                if s[i] * sg >= 0:
                                    o.append(g[i])
                                if s[i] * s[j] < 0:
                                    o.append(g[i] + (g[j] - g[i]) * (s[i] / (s[i] - s[j])))
                            if len(o) > 2:
                                nxt.append(np.array(o))
                    else:
                        nxt.append(g)
                polys = nxt
        for g in polys:
            c = g[:, :3].mean(0) @ d
            k = int(on and any(a < c < b for a, b in marks))
            b = sum(len(q) for q in V_)
            V_.append(g)
            F_[k] += [(b, b + i, b + i + 1) for i in range(1, len(g) - 1)]
    W = np.vstack(V_)
    out = []
    for k, (sl, fs) in enumerate(((p.slot, F_[0]), (slot, F_[1]))):
        if fs:
            u, g = np.unique(np.round(W[np.array(fs).ravel()], 6), axis=0, return_inverse=True)
            out.append(P_(sl, u[:, :3], g.reshape(-1, 3), unit(u[:, 3:6]), u[:, 6] if not k else np.full(len(u), mix)))
    return out


# ------------------------------------------------------------------ potato
def potato(c, r, R, seed, tris):
    """earth-brown, knobbly, eyes pressed into the skin"""
    rng = np.random.default_rng(seed)
    e = []
    for i in range(9):
        z = 1 - 1.5 * (i + .5) / 9
        a = i * 2.4 + rng.uniform(-.3, .3)
        e.append(unit(V(math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z)))
    E = np.array(e)
    r = np.asarray(r)
    loc = lambda P: (P - c) @ R

    def f(P):
        q = loc(P)
        u = unit(q)
        k = 1 + .040 * np.sin(u @ V(2.1, 1.3, -1.7) * 1.3 + seed) + .026 * np.sin(u @ V(-1.2, 2.6, 1.9) * 1.5 + seed * 2)
        d = sdf.ellipsoid(q / k[:, None], V(0, 0, 0), r)
        for x in E * r:
            t = np.linalg.norm(q - x, axis=1)
            d = d + .0034 * np.exp(-(t / .0075) ** 2)
        return np.maximum(d, -P[:, 2])

    def tone(P, n):
        q = loc(P)
        a, b, i, _ = worley(P, .016, seed)
        m = .12 + .30 * smoothstep(.2, -.9, n[:, 2]) + .12 * np.sin(q @ V(60, 40, 30) + seed)
        m = np.maximum(m, (.42 + .3 * i) * (i > .55) * smoothstep(.30, .16, a))          # specks
        for x in E * r:
            m = np.maximum(m, .95 * np.exp(-(np.linalg.norm(q - x, axis=1) / .0072) ** 2))
        return np.clip(m, 0, 1)
    b = max(r) * 1.15
    return sculpt('wood', 'body', 'food', 'food', 'wood', f, c - b, c + b, tris, h=.0020, slot2='woodDark', mix=tone, cut=lambda P: P[:, 2] < .0008)


def potato_raw():
    return [potato(V(-.026, .018, .0500), (.0850, .0580, .0520), turn(.38) @ sdf.rot((0, 1, 0), .10), 1, N(1700, 700)),
            potato(V(.058, -.048, .0350), (.0540, .0400, .0365), turn(-.55), 4, N(900, 400))]


def stick(L, w, h, slot, tone, bend=0.0, tip=.10):
    """a cut length of potato along x, soft edges"""
    t = np.array([-1, -.985, -.90, -.40, .10, .55, .90, .985, 1]) if not LIGHT[0] else np.array([-1, 0, 1])
    k = np.array([1e-5, .86, 1, 1, 1, 1, 1, .86, 1e-5]) if not LIGHT[0] else np.array([.94, 1, .94])
    sec = rounded(np.array([(-w, -h), (w, -h), (w, h), (-w, h)]) * .5, .0030, 2) if not LIGHT[0] else np.array([(-w, -h), (w, -h), (w, h), (-w, h)]) * .5
    if LIGHT[0]:
        t, k = np.r_[t[0], t, t[-1]], np.r_[1e-5, k, 1e-5]
    G = np.stack([np.stack([np.full(len(sec), x * L / 2), sec[:, 0] * q, sec[:, 1] * q + bend * (1 - x * x)], 1) for x, q in zip(t, k)])
    v, f, n, row = loft(G)
    x = np.abs(v[:, 0]) / (L / 2)
    edge = np.clip(np.abs(v[:, 1]) / (w / 2) + np.abs((v[:, 2] - bend * (1 - x * x))) / (h / 2) - 1, 0, 1)
    return thick([P_(slot, v, f, n, tone(x, edge, v))])


def potato_cut():
    """a tidy stack of raw sticks: pale, straight, wet"""
    out = []
    tone = lambda x, e, v: None
    w = .0200
    for lay, (n, yaw) in enumerate(((5, .30), (4, .42), (2, .22))):
        for i in range(n):
            L = .150 - .010 * ((i * 7 + lay * 3) % 4)
            g = stick(L, w, w * .92, 'seed', tone)
            off = (i - (n - 1) / 2) * (w * 1.16)
            out += place(g, turn(yaw + .05 * ((i * 5 + lay) % 3 - 1)), turn(yaw) @ V(.006 * ((i * 3 + lay) % 3 - 1), off, w * .47 + lay * w * .94))
    return out


def potato_cooked():
    """chips: golden, darker at the edges and tips, tossed on a heap, a little salt"""
    out, rng = [], np.random.default_rng(12)
    w = .0168
    ends = []
    for lay, (n, yaw, sp) in enumerate(((6, .25, 1.55), (6, 1.55, 1.45), (5, -.45, 1.40), (4, .85, 1.35), (2, 2.4, 1.6))):
        for i in range(n):
            L = rng.uniform(.105, .150) * (1 - .06 * lay)
            crisp = rng.uniform(0, .35)
            tone = lambda x, e, v, c=crisp: np.clip(.10 + c + .55 * smoothstep(.72, 1.0, x) + .40 * e, 0, 1)
            g = stick(L, w * rng.uniform(.92, 1.06), w * .92, 'radish', tone, rng.uniform(-.004, .004))
            off = (i - (n - 1) / 2) * w * sp
            a = yaw + rng.uniform(-.20, .20)
            tilt = rng.uniform(-.07, .07)
            out += place(g, turn(a) @ sdf.rot((0, 1, 0), tilt), turn(yaw) @ V(rng.uniform(-.014, .014), off, w * .50 + .0035 + lay * w * .90))
    return drop(out)


# ------------------------------------------------------------------ drumstick
AX = turn(-.42)                                                     # the bone points right and a little away from the player


def drum(P, grow=0.0):
    """fat end to the left, thinning towards the bone"""
    q = P @ AX
    d = sdf.smin(sdf.ellipsoid(q, V(-.040, 0, .0560), (.0640, .0580, .0555)), sdf.capsule(q, V(-.030, 0, .0560), V(.044, .002, .0500), .0440, .0190), .030)
    return d - grow


def bone():
    c = AX @ V(.040, .002, .050)
    f = lambda P: sdf.smin(sdf.capsule(P @ AX, V(.030, .002, .0505), V(.092, .002, .0470), .0100, .0088), sdf.smin(sdf.sphere(P @ AX, V(.0990, .0125, .0480), .0125), sdf.sphere(P @ AX, V(.0985, -.0095, .0465), .0135), .006), .008)
    e = AX @ V(.075, 0, .047)
    b = sculpt('cut', 'body', 'food', 'food', 'cut', f, e - .055, e + .055, N(420, 130), h=.0018, slot2='cutDark', mix=lambda P, n: np.clip(.62 + .38 * smoothstep(.070, .050, (P @ AX)[:, 0]) + .35 * smoothstep(.2, -.6, n[:, 2]), 0, 1), cut=lambda P: (P @ AX)[:, 0] < .044)
    return [b]


def drumstick_raw():
    """pale skin over pink meat, the skin ends before the bone"""
    edge = lambda q: .030 + .006 * np.sin(np.arctan2(q[:, 1], q[:, 2] - .05) * 3 + 1)

    def f(P):
        q = P @ AX
        return np.maximum(drum(P) + .0036 * smoothstep(-.002, .002, q[:, 0] - edge(q)), -P[:, 2])

    def tone(P, n):
        q = P @ AX
        a, _, i, _ = worley(P, .011, 3)
        m = .97 - .16 * smoothstep(.25, .10, a) - .22 * smoothstep(.1, -.9, n[:, 2]) - .10 * smoothstep(-.02, .03, q[:, 0])
        return np.clip(np.where(q[:, 0] > edge(q), .28 + .20 * np.sin(q[:, 1] * 420), m), 0, 1)
    c = AX @ V(-.02, 0, .05)
    return [sculpt('flesh', 'body', 'food', 'food', 'flesh', f, c - V(.10, .10, .056), c + V(.10, .10, .075), N(1900, 900), h=.0020, slot2='fleshCore', mix=tone, cut=lambda P: P[:, 2] < .0008)] + bone()


def drumstick_breaded():
    """rolled in crumbs: dull and pale"""
    c = AX @ V(-.02, 0, .05)
    return coated('dough', 'white', lambda P: drum(P, .0012), c - V(.10, .10, .058), c + V(.10, .10, .078), 2500, 385, .0125, .0030, lambda P, n, i, h: .15 + .70 * (i > .45) * (1 - h) + .25 * smoothstep(.2, .9, n[:, 2]) - .10 * h, 1, 22, (.95, .0, .80)) + bone()


def drumstick_cooked():
    """deep-fried: golden, craggy, brown on the high spots"""
    c = AX @ V(-.02, 0, .05)

    def tone(P, n, i, h):
        q = P @ AX
        if LIGHT[0]:
            h, i = 1 - h, i + .10                                 # few corners: broad patches carry the colour
        return .06 + .55 * (i > .62) * (1 - h) + .55 * h * h + .24 * smoothstep(.1, -.8, n[:, 2]) + .20 * smoothstep(.030, .056, q[:, 0]) - .10 * smoothstep(.5, 1, n[:, 2])
    return coated('crust', 'caramel', lambda P: drum(P, .0020), c - V(.10, .10, .058), c + V(.10, .10, .080), 2700, 350, .0175, .0062, tone, 2, 30, (.80, .0, .55)) + bone()


# ------------------------------------------------------------------ shrimp
def fan(p, d, side, up, L, slot='tomatoTop', mix=None, n=3):
    """the tail: flat blades spread from one point"""
    out = []
    for k in range(n):
        a = (k - (n - 1) / 2) * .62
        e = d * math.cos(a) + side * math.sin(a)
        t = np.linspace(0, 1, N(8, 4))
        c = p + e * (L * t)[:, None] + up * (.0025 + .0030 * np.sin(t * 2.6) - .0015 * abs(k - (n - 1) / 2))[:, None]
        w = L * (.26 if n == 3 else .34) * np.sin(np.clip(.10 + .84 * t, 0, 1) ** 1.35 * math.pi) ** .7
        v, f, nn = sweep(c, np.repeat(up[None], len(t), 0), w, np.interp(t, [0, 1], [.0034, .0016]), N(8, 4))
        out.append(P_(slot, v, f, nn, mix))
    return out


def curl(R, a0, a1, M, wide, tall, ribs, z):
    """a body bent in a C, thick at the front, in rings; returns centres, frame, sizes"""
    t = np.linspace(0, 1, M)
    a = a0 + (a1 - a0) * t
    r = R * (1 - .10 * t)
    c = np.stack([np.cos(a) * r, np.sin(a) * r, z(t)], 1)
    return t, c


def peeled(tone_seed=0):
    """a peeled shrimp lying on its side: pale pink rings, a dark back line, orange tail"""
    M = N(25, 10)
    t = np.linspace(0, 1, M)
    a = 2.75 - 3.95 * t                                             # from the thick end over the top to the tail
    R = .0365 - .003 * t
    size = np.interp(t, [0, .06, .25, .6, .88, 1], [.0090, .0165, .0205, .0175, .0105, .0085])
    groove = np.abs(np.sin(t * math.pi * 6.0)) if not LIGHT[0] else np.ones(M)
    size = size * (.90 + .10 * groove ** .5)
    c = np.stack([np.cos(a) * R, np.sin(a) * R, size * .96], 1)
    v, f, n = sweep(c, np.repeat(V(0, 0, 1)[None], M, 0), size, size * .95, N(12, 7), cap=.6)
    row = np.r_[np.repeat(np.arange(M), N(12, 7)), 0, M - 1]
    out = [P_('flesh', v, f, n, np.clip((.98 - .55 * (1 - groove[row]) ** 1.5) if not LIGHT[0] else np.where(row % 2 == 0, .98, .62), 0, 1))]
    T = unit(c[-1] - c[-2])
    s = unit(np.cross(V(0, 0, 1), T))
    out += fan(c[-1] - T * .002, T, s, V(0, 0, 1), .034)
    return out


def shrimp_cut():
    g = peeled()
    return drop(place(g, turn(.35), (-.052, .018, 0)) + place(g, turn(-.55), (.050, -.014, 0), 1.0))


def shrimp_raw():
    """the whole animal on its side: head with a beak, black eye, feelers, legs, plates down the back"""
    M = N(41, 13)
    t = np.linspace(0, 1, M)
    a = 2.65 - 3.75 * t
    R = np.interp(t, [0, .3, 1], [.066, .062, .052])
    size = np.interp(t, [0, .10, .26, .34, .60, .88, 1], [.0060, .0190, .0275, .0255, .0215, .0130, .0095])
    k = np.clip((t - .32) / .68, 0, 1) * 5.0                        # five plates, each slips under the one before
    saw = np.where(t > .32, 1 - np.mod(k, 1), .8)
    size = size * (.93 + .09 * saw) if not LIGHT[0] else size
    c = np.stack([np.cos(a) * R, np.sin(a) * R - .012, size * .92], 1)
    seg = N(14, 7)
    v, f, n = sweep(c, np.repeat(V(0, 0, 1)[None], M, 0), size, size * .92, seg, cap=.8)
    row = np.r_[np.repeat(np.arange(M), seg), 0, M - 1]
    tone = np.where(t < .32, .50 + .25 * np.sin(t * 9), .35 + .62 * np.mod(k, 1)) if not LIGHT[0] else np.where(t < .32, .55, np.where(np.arange(M) % 2, .95, .40))
    out = [P_('flesh', v, f, n, np.clip(tone[row], 0, 1))]
    T0, T1 = unit(c[0] - c[1]), unit(c[-1] - c[-2])
    out += fan(c[-1] - T1 * .003, T1, unit(np.cross(V(0, 0, 1), T1)), V(0, 0, 1), .046, 'tomatoTop')
    o = unit(np.r_[c[2, :2] + [0, .012], 0])                        # outwards, away from the curl
    b = np.stack([c[0] + T0 * u * .034 + o * (.006 + .010 * u) for u in np.linspace(-.5, 1, N(6, 3))])          # beak
    v, f, n = sweep(b, np.repeat(V(0, 0, 1)[None], len(b), 0), np.linspace(.0060, .0012, len(b)), np.linspace(.0060, .0012, len(b)), N(7, 4))
    out.append(P_('tomatoTop', v, f, n))
    e = c[int(M * .10)] + V(0, 0, size[int(M * .10)] * .80) - o * .003
    v, f, n = ball(e, .0068, N(12, 6), N(8, 4))
    out += thick([P_('pepper', v, f, n)])
    if not LIGHT[0]:
        v, f, n = ball(e + unit(V(-.4, -.5, 1)) * .0056, .0022, 8, 6)
        out.append(P_('light', v, f, n))
    for s, L, bend in ((1, .092, .024), (-1, .046, .010)):          # feelers sweep back over the body
        p = c[0] + T0 * .004 + V(0, 0, .010)
        q = sdf.bezier([p, p + T0 * .030 + o * .020 * s, p + T0 * .048 + o * (.030 + bend) * s + V(0, 0, .004), p + T0 * .040 + o * (.040 + bend + L * .35) * s - V(0, 0, .012)], N(14, 6))
        v, f, n = sweep(q, np.repeat(V(0, 0, 1)[None], len(q), 0), np.linspace(.0024, .0012, len(q)), np.linspace(.0024, .0012, len(q)), N(6, 3))
        out.append(P_('tomato', v, f, n))
    for i in range(N(6, 5)):                                        # legs, inside the curl
        j = int(M * (.24 + .52 * i / (N(6, 5) - 1)))
        inn = -unit(np.r_[c[j, :2] + [0, .012], 0])
        p = c[j] + inn * size[j] * .80
        back = unit(c[j + 1] - c[j])
        q = sdf.bezier([p - V(0, 0, size[j] * .3), p + inn * .010 - V(0, 0, size[j] * .45), p + inn * .017 + back * .007 - V(0, 0, size[j] * .72)], N(6, 3))
        w = np.linspace(.0036, .0016, len(q))
        v, f, n = sweep(q, np.repeat(V(0, 0, 1)[None], len(q), 0), w, w, N(6, 3))
        out.append(P_('tomatoTop', v, f, n))
    out = drop(out)
    lo, hi = np.vstack([p.v for p in out]).min(0), np.vstack([p.v for p in out]).max(0)
    return place(out, np.eye(3), -(lo + hi) / 2 * V(1, 1, 0))


def log_shrimp(slot, slot2, s, amp, tone, tail, seed, L=.118, r=.0205, tris=800, light=150, chip=(.9,)):
    """a straightened shrimp in its coat, head end at the origin side, tail along +x"""
    f = lambda P: sdf.smin(sdf.capsule(P, V(-L * .5 + r, 0, r), V(L * .30, .002, r * .92), r, r * .74), sdf.capsule(P, V(L * .28, .002, r * .92), V(L * .47, 0, r * .86), r * .74, r * .50), .010)
    b = coated(slot, slot2, f, V(-L * .5 - .008, -r - .010, -.003), V(L * .5 + .012, r + .010, r * 2 + .010), tris, light, s, amp, tone, seed, 9, chip)
    return b + fan(V(L * .47, 0, r * .86), V(1, 0, 0), V(0, 1, 0), V(0, 0, 1), .038, tail)


def shrimp_breaded():
    """three in a row on their way to the fryer"""
    out = []
    for i, (x, y, yaw) in enumerate(((-.010, .052, .10), (-.002, .000, .02), (-.012, -.052, -.08))):
        out += place(log_shrimp('dough', 'white', .0110, .0026, lambda P, n, i, h: .12 + .70 * (i > .45) * (1 - h) + .25 * smoothstep(.2, .9, n[:, 2]), 'tomatoTop', 5 + i, .132, .0215, chip=(.95, .0)), turn(yaw), (x, y, 0))
    return out


def shrimp_cooked():
    """golden, tails up and together, the way they are served"""
    tone = lambda P, n, i, h: .05 + .50 * (i > .62) * (1 - h) + .52 * h * h + .20 * smoothstep(.1, -.8, n[:, 2]) - .10 * smoothstep(.5, 1, n[:, 2])
    out = []
    for i, (x, y, z, yaw, lift) in enumerate(((-.052, -.010, 0, 1.02, .06), (.048, -.016, 0, 2.02, .06), (-.004, -.030, .030, 1.52, .20))):
        g = log_shrimp('crust', 'caramel', .0140, .0050, tone, 'tomato', 8 + i, .136, .0225, 900, chip=(.80, .0, .55))
        out += place(g, turn(yaw) @ sdf.rot((0, 1, 0), -lift), (x, y, z))
    return drop(out)


# ------------------------------------------------------------------ greens
def fresh(p, slot='herb'):
    """the same leaf in lighter colours: white stem, bright blade"""
    f = p.f
    pale = p.mix[f].min(1) > .80
    out = []
    for s, sel in (('greensPale', pale), (slot, ~pale)):
        if sel.any():
            ids, g = np.unique(f[sel], return_inverse=True)
            out.append(P_(s, p.v[ids], g.reshape(-1, 3), p.n[ids], None if s == 'greensPale' else np.clip(p.mix[ids], 0, 1)))
    return out


def light_leaf(pts, nrm, W, stem, split, u=(0, .24, .46, .54, .66, .79, .90, .97, 1)):
    """dishes.leaf with only its upper side: edge, rib, edge"""
    u = np.array(u)
    q = sdf.bezier(pts, 60)
    pick = lambda a: np.stack([np.interp(u, np.linspace(0, 1, 60), k) for k in a.T], 1)
    c, Nn, T = pick(q), unit(pick(sdf.bezier(nrm, 60))), unit(pick(np.gradient(q, axis=0)))
    Nn = unit(Nn - (Nn * T).sum(1, keepdims=True) * T)
    B = np.cross(T, Nn)
    w = np.interp(u, (0, split, .54, .66, .79, .90, .97, 1), (stem * 1.1, stem * .95, W * .62, W * .96, W * .98, W * .76, W * .42, W * .10))
    P = np.stack([c - B * w[:, None] + Nn * .0030, c + Nn * .0062, c + B * w[:, None] + Nn * .0030], 1)
    M = len(u)
    f = np.array([t for i in range(M - 1) for k in (0, 1) for a, b in ((i * 3 + k, i * 3 + 3 + k),) for t in (((a, a + 1, b + 1), (a, b + 1, b)) if k else ((a, a + 1, b), (a + 1, b + 1, b)))])
    v = P.reshape(-1, 3)
    if np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]]) @ Nn[0] < 0:
        f = f[:, ::-1]
    side = np.tile([-1, 0, 1], M)[:, None]
    row = np.repeat(np.arange(M), 3)
    n = unit(np.repeat(Nn, 3, 0) + side * np.repeat(B, 3, 0) * .55)
    m = np.where(u[row] <= split + 1e-6, 1.0, np.interp(u[row], (split, .54, .66, 1), (1, .22, .02, .0))) + (side[:, 0] == 0) * .16 * (u[row] > split)
    return P_('greens', v, f, n, np.clip(m, 0, 1))


def head(spec, base, W=1.0, stem=1.0, ruffle=1.0, rows=17):
    """pak choi lying down: leaves from one foot.  spec = (heading, length, lift at the foot and at the tip, roll, half width)"""
    out = []
    for i, (hd, L, z0, z1, roll, w) in enumerate(spec):
        d = V(math.sin(hd), math.cos(hd), 0)
        s = V(math.cos(hd), -math.sin(hd), 0)
        o = base + s * hd * .012
        pts = [o + d * L * u + V(0, 0, z0 + (z1 - z0) * u + .010 * math.sin(u * math.pi)) for u in np.linspace(0, 1, 5)]
        nr = [V(0, -.10, 1) + s * roll * k for k in (1.5, 1.2, 1, .9, .8)]
        out.append(light_leaf(pts, nr, w * W, .0165 * stem, .46) if LIGHT[0] else leaf(pts, nr, w * W, .0165 * stem, .46, ruffle, i * 1.7, rows, light=.10 * (i % 2)))
    return out


def foot(b, r, slot, cut_, y=.95):
    """the root end the leaves grow from, sliced off"""
    v, f, n = ball(b, r, N(20, 9), N(12, 6))
    out = [P_(slot[0], v, f, n, np.full(len(v), slot[1]))]
    v, f, n, _ = revolve(lambda _: [(0, .0032), (r[0] * .40, .0030), (r[0] * .50, .0018), (r[0] * .54, -.0030)], N(18, 8), V(*b) + V(0, -r[1] * y, 0), basis(V(0, -1, .22)))
    out.append(P_(cut_[0], v, f, n, np.full(len(v), cut_[1])))
    return out


def greens_raw():
    """one fresh head: fat white stems, bright round leaves"""
    b = V(0, -.082, 0)
    spec = ((-.56, .148, .010, .020, -.8, .034), (.56, .150, .010, .020, .8, .034), (-.28, .180, .012, .026, -.45, .040), (.30, .176, .012, .028, .45, .040), (.0, .190, .018, .040, 0, .042),
            (-.36, .138, .026, .050, -.45, .032), (.38, .134, .026, .052, .45, .032), (-.05, .148, .034, .064, .1, .034))
    return drop([q for p in head(spec, b, rows=13) for q in fresh(p)] + foot((0, -.078, .0200), (.0310, .0230, .0200), ('greensPale', 0), ('cutDark', 0)))


def greens_cooked():
    """seared: the leaves collapse and darken, straight burnt bars run over leaves and stems alike"""
    b = V(0, -.080, 0)
    spec = ((-.82, .136, .005, .006, -.15, .036), (.84, .138, .005, .006, .15, .036), (-.45, .160, .010, .013, -.10, .040), (.47, .158, .011, .014, .10, .040), (.02, .170, .017, .021, 0, .042),
            (-.25, .136, .023, .029, -.08, .034), (.29, .130, .028, .035, .08, .033))
    out = []
    for p in head(spec, b, 1.0, .92, .45, 11):
        p.mix = np.minimum(p.mix, .84)
        out += brand(p, (.34, 1, 0), [(k - .0052, k + .0052) for k in (-.050, -.018, .014, .046, .078)])
    return drop(out + foot((0, -.076, .0160), (.0290, .0200, .0160), ('greens', .84), ('stainPale', 0)))


# ------------------------------------------------------------------ tomato on the griddle
def tomato_grilled():
    """three rounds in a row, each leaning on the one behind it (side by side they make a heart), softer and darker, burnt lines across"""
    row = unit(V(.86, -.50, 0))
    out = []
    for k in range(3):
        g = place(tomato_round(k * 1.1 + .2, .0580, .0200))
        for p in g:
            p.name = 'x' if p.name != 'keep' else 'keep'
        g = [P_({'flesh': 'soup', 'tomato': 'chilli', 'gel': 'gel', 'seed': 'seed'}[p.slot], p.v, p.f, p.n, .75 * p.mix if p.slot == 'flesh' else None) for p in g]
        if LIGHT[0]:
            keep(g)
        top = lambda P: P[:, 2] - .0200 - (.0024 if not LIGHT[0] else .0008)
        for off, L in ((-.0260, .036), (.0, .047), (.0260, .036)):
            a = .62 + .12 * (k - 1)
            d, s = V(math.cos(a), math.sin(a)), V(-math.sin(a), math.cos(a))
            m = bar(top, s * off - d * L, s * off + d * L, .0046, .0010)
            g += keep([m]) if LIGHT[0] else [m]
        out += place(drop(place(g, sdf.rot((-row[1], row[0], 0), .35 if k else 0))), np.eye(3), row * (k - 1) * .068)
    return out


# ------------------------------------------------------------------ meatballs
def ridge(c, up, r):
    """the light strand: two slopes and a soft ridge, no underside; the ends thin out into the heap"""
    T = unit(np.gradient(c, axis=0))
    B = unit(np.cross(up, T))
    M, w, h = len(c), r[:, None], r[:, None] * up
    v = np.stack([c - B * w - h * .35, c + h * .75, c + B * w - h * .35], 1).reshape(-1, 3)
    n = unit(np.stack([up * .15 - B, up, up * .15 + B], 1).reshape(-1, 3))
    f = np.array([t for i in range(M - 1) for k in (0, 1) for a, b in ((i * 3 + k, i * 3 + 3 + k),) for t in ((a, a + 1, b + 1), (a, b + 1, b))])
    if np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]]) @ up[0] < 0:
        f = f[:, ::-1]
    return v, f, n


def meatball_raw():
    """mince in the butcher's shallow tray: a heap of short curls, dark red in between, bits of fat"""
    rng = np.random.default_rng(8)
    a = np.arange(N(32, 12)) / N(32, 12) * TAU
    pw = lambda q, e: np.sign(q) * np.abs(q) ** e
    box = lambda X, Y: np.stack([pw(np.cos(a), .50) * X, pw(np.sin(a), .54) * Y], 1)
    # the tray: a soft rectangle, sides leaning out, a rolled lip
    prof = ((.82, .0), (.86, .0010), (.970, .0225), (1.0, .0265), (.985, .0285), (.950, .0280), (.925, .0250), (.840, .0070), (1e-6, .0070)) if not LIGHT[0] else ((.84, .0), (1.0, .0260), (.945, .0285), (.850, .0070))
    v, f, n, _ = loft([np.c_[box(.1160 * k, .0890 * k), np.full(len(a), z)] for k, z in prof])
    out = [P_('sage', v, f, n)]
    k = len(a)
    b = np.c_[box(.1160 * prof[0][0], .0890 * prof[0][0]), np.zeros(k)]
    out.append(P_('sage', b, np.array([(0, i + 1, i) for i in range(1, k - 1)]), np.tile(V(0, 0, -1), (k, 1))))   # closed underneath
    # the heap: a dark core, wholly covered with curls
    X, Y, Z, H = .0965, .0720, .0070, .0370
    dome = lambda x, y: Z + H * np.clip(1 - (np.abs(x / X) ** 2.6 + np.abs(y / Y) ** 2.6), 0, 1) ** .62
    v, f, n, _ = loft([np.c_[box(X * k, Y * k), dome(*(box(X * k, Y * k) * .92).T) - .002 if k < .9 else np.full(len(a), Z)] for k in ((1e-6, .40, .68, .88, 1.0) if not LIGHT[0] else (1e-6, .60, 1.04))])
    core = P_('bacon', v, f, unit(n + V(0, 0, N(0, 2))))            # light: looks up, or its few corners flash white
    core.var = 'deep'                                               # in the shade of the curls
    out.append(core)
    n_, r, L = N(45, 31), N(.0090, .0124), N(.050, .060)
    lim = N(.93, .90)
    q = rng.uniform(-1, 1, (n_, 2)) * [X, Y]                        # thrown in at random, then they push each other apart until the heap is covered evenly
    inside = lambda p, m: p / np.maximum(1, ((np.abs(p) / [X, Y]) ** 3).sum(1) ** (1 / 3) / m)[:, None]
    for _ in range(300):
        d = q[:, None] - q[None]
        e = np.sqrt((d ** 2).sum(2)) + 1e-9
        q = inside(q + (d / e[..., None] * np.clip(N(.034, .042) - e, 0, 1)[..., None]).sum(1) * .12, lim * .97)
    q = q[np.argsort(((q / [X, Y]) ** 2).sum(1))[::-1]]             # from the rim to the top
    M = N(7, 4)
    t = np.linspace(-.5, .5, M) if not LIGHT[0] else np.array([-.5, -.20, .20, .5])
    for i, (x, y) in enumerate(q):
        th = i * 1.15 + rng.uniform(-.3, .3)
        bend = (N(1.5, 1.2) + rng.uniform(0, .9)) * (-1) ** (i // 2)
        w = r * rng.uniform(.88, 1.10)
        an = th + bend * t
        c = np.cumsum(np.stack([np.cos(an), np.sin(an)], 1) * np.gradient(t)[:, None], 0) * L * rng.uniform(.85, 1.1)
        c = c - c.mean(0) + (x, y)
        c = inside(c, lim)
        d = .003
        up = unit(np.stack([dome(c[:, 0] - d, c[:, 1]) - dome(c[:, 0] + d, c[:, 1]), dome(c[:, 0], c[:, 1] - d) - dome(c[:, 0], c[:, 1] + d), np.full(M, 2 * d)], 1) * [.7, .7, 1])
        c = np.c_[c, dome(c[:, 0], c[:, 1])] + up * w * (.15 + N(.50, .25) * (i % 3 == 0))
        c[[0, -1]] -= up[[0, -1]] * w * N(.3, .55)
        c[:, 2] = np.maximum(c[:, 2], Z + w * .55)
        ww = w * np.where(np.abs(t) == .5, N(.80, .62), 1)
        v, f, nn = ridge(c + up * w * .25, up, ww) if LIGHT[0] else sweep(c, up, ww, ww, 6, cap=.6)
        kind = 'bacon' if i % 9 == 5 else 'flesh'                   # lean, plain and fat
        out.append(P_(kind, v, f, nn, np.full(len(v), 0 if kind == 'bacon' else .98 if i % 6 == 2 else rng.uniform(.0, .45))))
    return keep(out) if LIGHT[0] else out


def meat(c, r, seed, slot, slot2, tone, amp, tris):
    """rolled by hand from mince: crumbly all over"""
    core = lambda P: sdf.sphere(P * V(1, 1, 1.05), V(*c) * V(1, 1, 1.05), r - amp * .5) - .0012 * np.sin(P @ V(70, 40, 60) + seed)
    f = crumbs(core, N(.0170, .0280), amp, seed)
    g = lambda P: np.maximum(f(P), -P[:, 2])

    def mix(P, n):
        a, _, i, h = worley(P, .0170, seed)
        return np.clip(tone(P, n, i, h), 0, 1)
    return sculpt(slot, 'body', 'food', 'food', slot, g, V(*c) - r * 1.2, V(*c) + r * 1.2, tris, h=.0020, slot2=slot2, mix=mix, cut=lambda P: P[:, 2] < .0008), g


BALLS = ((.010, .050, .0445, .0465), (-.049, -.022, .0430, .0450), (.046, -.036, .0405, .0425))


def specks(f, c, r, n, seed, slot, a, b, thick_=.0010):
    """little flat flecks on a ball, where the camera looks"""
    out, rng = [], np.random.default_rng(seed)
    for i in range(n):
        z, q = .97 - .95 * (i + .5) / n, i * 2.4 + rng.uniform(-.4, .4)
        d = unit(V(math.sin(q) * math.sqrt(1 - z * z), -math.cos(q) * math.sqrt(1 - z * z), z))
        out.append(decal(slot, f, V(*c) + d * r * 1.5, -d, oval(a * rng.uniform(.7, 1.2), b * rng.uniform(.8, 1.2), rng.uniform(0, 3), N(9, 4)), thick_))
    return out


def meatball_cut():
    """shaped by hand, still raw: pink, crumbly, here and there a bit of fat"""
    out = []
    for i, (x, y, z, r) in enumerate(BALLS):
        p, f = meat((x, y, z), r, i, 'flesh', 'fleshCore', lambda P, n, k, h: .12 + .55 * h + .55 * (k > .72) * h - .20 * smoothstep(.2, -.8, n[:, 2]), .0042, N(1050, 158))
        out.append(p)
        if LIGHT[0]:
            out += keep([p]) and chips(p, 8, .0085, 'flesh', (.98, .05, .98), i)
    return out


def meatball_cooked():
    """browned on the griddle: a dark crust on top, glossy, parsley"""
    out = []
    for i, (x, y, z, r) in enumerate(BALLS):
        r *= .95
        p, f = meat((x, y, z * .95), r, i + 3, 'stain', 'stainPale', lambda P, n, k, h: .72 - .74 * smoothstep(.45, .92, n[:, 2] + .16 * k) + .22 * (h - .4) - .35 * smoothstep(.0, -.8, n[:, 2]), .0046, N(1050, 340))
        out.append(p)
        out += specks(f, (x, y, z * .95), r, N(6, 4), i + 21, 'herb', .0058, .0034, .0016)
    return out


# ------------------------------------------------------------------ ice cream
def waffle(z0=.004, H=.062, r0=.040, r1=.0800):
    """a bowl baked from waffle: a raised lattice, a thick rolled edge"""
    seg = N(55, 22)
    rad = lambda z: r0 + (r1 - r0) * (np.clip((z - z0) / H, 0, 1) ** .72)
    zs = np.linspace(z0 + H * .97, z0 + .004, N(15, 5))
    prof = [(0, H * .55), (r1 - .014, H * .62), (r1 - .0085, H - .002), (r1 - .0040, H + .0065), (r1 + .0015, H + .0070), (r1 + .0045, H + .0030)] + [(rad(z), z) for z in zs] + [(r0 - .004, 0), (0, 0)]
    if LIGHT[0]:
        prof = [prof[i] for i in (0, 2, 4, 5)] + prof[6:]
    v, f, n, (a, row) = revolve(lambda _: np.array(prof), seg)
    lo, hi = (6, 6 + len(zs) - 1) if not LIGHT[0] else (4, 4 + len(zs) - 1)
    u = a / TAU * 22
    w = (H - v[:, 2]) / H * 4.4
    g = np.maximum(np.abs(np.cos((u + w) * math.pi / 2)), np.abs(np.cos((u - w) * math.pi / 2)))
    line = smoothstep(.86, .97, g) * (row >= lo) * (row <= hi)
    if not LIGHT[0]:
        v = v + np.c_[np.sin(a), -np.cos(a), a * 0] * (line * .0026)[:, None]
        n = normals(v, f, weld=True)
        m = .42 - .42 * line
    else:
        m = np.where((row >= lo) & (row <= hi), .10 + .45 * ((np.round(a / TAU * seg).astype(int) + row) % 2), .10)
    m = np.where(row < lo, .12, m)
    return P_('crust', v, f, n, m)


def scoop(c, r, slot, slot2, seed, tone=(.10, .55), tris=720):
    """a ball from the scoop: ridged where it was dragged, a ragged skirt"""
    c = V(*c)
    ax = unit(V(math.sin(seed * 2.1) * .25, -.10, 1))

    def f(P):
        q = P - c
        a = np.arctan2(q[:, 0], -q[:, 1])
        d = sdf.sphere(P, c, r) + .0011 * np.sin((q @ unit(V(.35, .2, 1))) * 520 + 1.5 * np.sin(a * 2 + seed))
        z = c[2] - r * .42
        rr = r * (1.035 + .050 * np.sin(a * 5 + seed) + .035 * np.sin(a * 9 + seed * 2))
        skirt = np.hypot(np.hypot(q[:, 0], q[:, 1]) - rr + .0075, (P[:, 2] - z - .003 * np.sin(a * 7 + seed)) * 1.0) - .0095
        return sdf.smin(d, skirt, .007)

    def mix(P, n):
        q = P - c
        return np.clip(tone[0] + (tone[1] - tone[0]) * (.5 + .5 * np.sin((q @ unit(V(.35, .2, 1))) * 260 + seed)) - .18 * smoothstep(0, -.8, n[:, 2]), 0, 1)
    p = sculpt(slot, 'body', 'food', 'food', slot, f, c - r * 1.25, c + r * 1.25, N(tris, 520), h=.0020, slot2=slot2, mix=mix, cut=lambda P: P[:, 2] < c[2] - r * .72)
    return p, f


def ice_cream():
    """three scoops in a waffle bowl, a rolled wafer and a leaf of mint"""
    out = [waffle()]
    p, _ = scoop((-.0325, -.0190, .0900), .0425, 'berry', 'white', 1, (.02, .45))
    q, _ = scoop((.0335, -.0150, .0895), .0415, 'glaze', 'glazeWarm', 2, (.05, .55))
    s, g = scoop((.0000, .0190, .1310), .0410, 'stain', 'stainPale', 3, (.0, .40))
    out += thick([p, q, s])
    c = sdf.bezier([(.032, .034, .085), (.047, .042, .150), (.061, .050, .206)], N(5, 3))                 # wafer
    v, f, n = sweep(c, np.repeat(V(0, -1, 0)[None], len(c), 0), .0105, .0105, N(16, 7), cap=.0)
    k = np.r_[np.tile(np.arange(N(16, 7)), len(c)), 0, 0]
    out.append(P_('crust', v, f, n, np.where((k + np.r_[np.repeat(np.arange(len(c)), N(16, 7)), 0, len(c) - 1] * 2) % N(4, 3) == 0, .75, .05)))
    T = unit(c[-1] - c[-2])
    v, f, n = ring(c[-1] + T * .0004, basis(T), .0056, .0016, N(14, 7), N(6, 3))
    out.append(P_('caramel', v, f, n))
    for yaw, L in ((.5, .034), (-.9, .030)):
        out += place(basil(0, 0, yaw, L, 0, .35), np.eye(3), (-.004 + .012 * math.sin(-yaw), .006, .1725))
    return out


# ------------------------------------------------------------------ burnt
def burnt():
    """charcoal: a rough black crust with a few splits, crumbs fallen off"""
    def lump(c, r, seed, tris, splits=()):
        c, r = V(*c), np.asarray(r)

        def base(P):
            q = P - c
            return sdf.ellipsoid(P, c, r) - .08 * r[0] * (np.sin(q @ V(4.6, 1.9, 3.0) / r[0] + seed) + np.sin(q @ V(-2.7, 4.4, 1.7) / r[0] + seed * 2))
        g = crumbs(base, N(.0200, .0320), N(.0066, .0080), seed) if splits else crumbs(base, .0120, .0022, seed)
        f = (lambda P: np.maximum(g(P) * .85, -P[:, 2])) if splits else (lambda P: g(P) * .85)
        ash = lambda P, n: np.clip(.34 * (worley(P, N(.0200, .0320), seed)[2] > .74) * smoothstep(.1, .8, n[:, 2]), 0, 1)
        out = [sculpt('pepper', 'body', 'food', 'food', 'pepper', f, c - r * 1.35, c + r * 1.35, tris, h=.0020, slot2='indigo', mix=ash, cut=(lambda P: P[:, 2] < .0008) if splits else None)]
        for path, w in splits:                                      # jagged, wide in the middle, still hot
            q = np.array(path)
            k = N(3, 2)
            t = np.linspace(0, 1, (len(q) - 1) * k + 1)
            xy = np.stack([np.interp(t, np.linspace(0, 1, len(q)), q[:, i]) for i in (0, 1)], 1)
            p = sdf.march(f, np.c_[xy, np.full(len(t), .3)], np.repeat(V(0, 0, -1)[None], len(t), 0), .5)
            n = unit(sdf.grad(base, p, .004))
            v, fa, nn = sweep(p + n * .0008, n, w * .62 * np.sin(np.clip(.06 + .88 * t, 0, 1) * math.pi) ** .8, np.full(len(t), .0016), N(6, 4))
            out.append(P_('yolkDeep', v, fa, nn))
        return out if splits else drop(out)
    a = (((-.056, .030), (-.030, .018), (-.022, .034), (.002, .016), (.012, .028)), .0052), (((.002, .016), (.004, -.010), (.022, -.018), (.020, -.040)), .0050), (((-.050, -.016), (-.032, -.024), (-.026, -.042)), .0040)
    return thick(lump((-.006, .008, .036), (.080, .068, .038), 2, N(2100, 1000), a) + lump((.078, -.062, .012), (.018, .015, .013), 5, N(220, 90)) + lump((-.076, -.062, .009), (.013, .012, .010), 7, N(160, 70)))


def fit(make, k, dx=0.0, dy=0.0):
    """the same food k times as big and moved to the middle: on the plate every food fills about the same space"""
    def go():
        ps = make()
        for p in ps:
            p.v = p.v * k + V(dx, dy, 0)
        return ps
    go.__doc__ = make.__doc__
    return go


FRIED = dict(item_potato_raw=potato_raw, item_potato_cut=fit(potato_cut, 1.28), item_potato_cooked=fit(potato_cooked, 1.30), item_drumstick_raw=fit(drumstick_raw, 1.15, 0, -.007), item_drumstick_breaded=fit(drumstick_breaded, 1.15, -.003, -.009), item_drumstick_cooked=fit(drumstick_cooked, 1.15, -.001, -.011),
             item_shrimp_raw=shrimp_raw, item_shrimp_cut=fit(shrimp_cut, 1.14), item_shrimp_breaded=fit(shrimp_breaded, 1.24, -.013, 0), item_shrimp_cooked=fit(shrimp_cooked, 1.18, .004, .012), item_greens_raw=greens_raw, item_greens_cooked=greens_cooked,
             item_tomato_grilled=tomato_grilled, item_meatball_raw=meatball_raw, item_meatball_cut=fit(meatball_cut, 1.16, .004, -.011), item_meatball_cooked=fit(meatball_cooked, 1.20, .003, -.010), dish_ice_cream=ice_cream, item_burnt=fit(burnt, 1.12))

# how the game names each state (docs/levels/data/catalog.json) -> the nodes that show it
BOOK = {'potato': ['item_potato_raw'], 'potato+': ['item_potato_cut'], 'fry(potato+)': ['item_potato_cooked'], 'drumstick': ['item_drumstick_raw'], 'drumstick^': ['item_drumstick_breaded'], 'fry(drumstick^)': ['item_drumstick_cooked'],
        'shrimp': ['item_shrimp_raw'], 'shrimp+': ['item_shrimp_cut'], 'shrimp+^': ['item_shrimp_breaded'], 'fry(shrimp+^)': ['item_shrimp_cooked'], 'greens': ['item_greens_raw'], 'grill(greens)': ['item_greens_cooked'],
        'grill(tomato+)': ['item_tomato_grilled'], 'meatball': ['item_meatball_raw'], 'meatball+': ['item_meatball_cut'], 'grill(meatball+)': ['item_meatball_cooked'], 'ice-cream': ['dish_ice_cream'], 'burnt': ['item_burnt']}
