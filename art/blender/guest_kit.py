"""Tools shared by the guest samples (guest_<name>.py). Guests are quiet extras: smaller and plainer than the player dolls, no headwear, no apron.

Same sculpting base as the dolls (sdf.py, chef_common.py) and the same limb groups, so the game can walk, blink and seat them the same way.
Every piece is built twice from the same formula: fine for close-ups, light for the game (LIGHT[0]); Q(fine, light) picks a number.
Z up, faces look at -Y, + X = the guest's left.
"""
import functools, math
import numpy as np
import sdf
import chef_common
from sdf import V, unit, smin, smax, smoothstep
from chef_common import Part, mirror, merge, sweep, ball
from chef_body import revolve, curve, rounded, basis, on_surface, grid, normals

LIGHT = [False]
chef_common.PIVOTS.setdefault('lids', chef_common.PIVOTS['eyes'])          # each guest sets its own joints; this only keeps the writer happy
Q = lambda fine, light: light if LIGHT[0] else fine


def part(k, name, group, slot, v, f, n, slot2='', mix=None):
    return Part(f'guest_{k}_{name}', group, 'guest', k, slot, np.asarray(v, float), np.asarray(f), unit(n), slot2, mix)


def sculpt(k, name, group, slot, f, lo, hi, tris, h=.0030, **o):
    """tris = (fine, light)"""
    return chef_common.sculpt(f'guest_{k}_{name}', group, 'guest', k, slot, f, lo, hi, Q(*tris), h * Q(1, 1.25), **o)


def pair(p, a='armL', b='armR'):
    """the same piece on the other side"""
    return [p, mirror(p, p.name.replace('L', 'R') if p.name.endswith('L') else p.name + 'R', b if p.group == a else p.group)]


def out(v, f, n):
    """turn every face the way its corners' normals point"""
    f = np.array(f)
    k = (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * n[f].sum(1)).sum(1) < 0
    f[k] = f[k][:, ::-1]
    return f


# ------------------------------------------------------------------ formulas
def egg(c, w, d, below, above, p=2.2):
    """rounded head or belly: half width, half depth, height below and above its widest place"""
    c = V(*c)

    def f(P):
        q = P - c
        h = np.where(q[:, 2] < 0, below, above)
        m = (np.abs(q[:, 0] / w) ** p + np.abs(q[:, 2] / h) ** p + 1e-12) ** (2 / p)
        k = np.sqrt(m + (q[:, 1] / d) ** 2)
        return (1 - 1 / np.maximum(k, .05)) * np.linalg.norm(q, axis=1)
    f.c = c
    return f


def turned(pts, sq=1.0, c=(0, 0)):
    """body of revolution, slightly flattened: pts = (height, radius)... from the bottom up. Open at both ends: cap it with smax"""
    b = sdf.bezier(np.asarray(pts, float), 300)
    z, r = b[:, 0], b[:, 1]
    g = np.gradient(r, z)

    def f(P):
        q = np.hypot(P[:, 0] - c[0], (P[:, 1] - c[1]) / sq)
        s = np.interp(P[:, 2], z, g)
        return (q - np.interp(P[:, 2], z, r)) / np.sqrt(1 + s * s) * (.5 + .5 * sq)
    return f


def worm(pts, r, n=20, k=0.0):
    """a tube of changing thickness along a smooth curve"""
    c, r = sdf.bezier(pts, n), sdf.sample_smooth(r, n)
    return lambda P: functools.reduce(lambda a, b: smin(a, b, k), [sdf.capsule(P, c[i], c[i + 1], r[i], r[i + 1]) for i in range(n - 1)])


def about(P):
    """angle round the body in degrees: 0 = front, + = guest's left"""
    return np.degrees(np.arctan2(P[:, 0], -P[:, 1]))


# ------------------------------------------------------------------ laying things on a surface
def cast(f, p, c=None, reach=.35):
    """bring rough points onto the surface, straight towards the point c (or, without c, towards the upright axis). Returns points, normals"""
    p = np.atleast_2d(np.asarray(p, float))
    o = np.stack([p[:, 0] * 0, p[:, 1] * 0, p[:, 2]], 1) if c is None else np.repeat(V(*c)[None], len(p), 0)
    d = unit(p - o)
    q = sdf.march(f, o + d * reach, -d, reach * 1.5)
    return q, unit(sdf.grad(f, q, .004))


def ribbon(f, pts, w, lift=.0012, n=(16, 8), c=None, closed=False):
    """a painted line: flat, with exact edges. pts = rough 3D points, w = half width along it (tapered ends come from w)"""
    n = Q(*n)
    p = np.asarray(pts, float)
    p = sdf.bezier(np.vstack([p, p[:1]]), n + 1)[:-1] if closed else sdf.bezier(p, n)
    q, nn = cast(f, p, c)
    T = unit(np.roll(q, -1, 0) - np.roll(q, 1, 0)) if closed else unit(np.gradient(q, axis=0))
    B = unit(np.cross(nn, T))
    w = np.broadcast_to(w, n) if np.ndim(w) == 0 else sdf.sample_smooth(w, n)
    w = np.maximum(w, 1e-4)[:, None]
    v = np.vstack([q - B * w, q + B * w]) + np.vstack([nn, nn]) * lift
    m = n if closed else n - 1
    fa = np.array([t for i in range(m) for j in ((i + 1) % n,) for t in ((i, j, n + j), (i, n + j, n + i))])
    nr = np.vstack([nn, nn])
    return v, out(v, fa, nr), nr


def spot(f, at, poly, lift=.0012, c=None, up=(0, 0, 1), rings=(1,), dome=0.0, turn=0.0):
    """a painted patch: poly is drawn on the surface at `at`, x to the right as seen from outside. dome = raised middle"""
    p, n = cast(f, at, c)
    B = basis(n[0], up)
    a = math.radians(turn)
    poly = np.asarray(poly, float) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    m = poly.mean(0)
    uv = np.vstack([[m]] + [m + (poly - m) * r for r in rings])
    h = np.r_[1, np.repeat([math.sqrt(max(1 - r * r, 0)) for r in rings], len(poly))] * dome
    o = p[0] + uv @ B[:, :2].T + n[0] * .06
    q = sdf.march(f, o, np.repeat(-n[:1], len(o), 0), .16)
    nn = unit(sdf.grad(f, q, .004))
    N = len(poly)
    fa = [(0, 1 + i, 1 + (i + 1) % N) for i in range(N)]
    for r in range(len(rings) - 1):
        a, b = 1 + r * N, 1 + (r + 1) * N
        fa += [t for i in range(N) for j in ((i + 1) % N,) for t in ((a + i, b + i, b + j), (a + i, b + j, a + j))]
    v = q + nn * (lift + h)[:, None]
    fa = out(v, fa, nn)
    return v, fa, (normals(v, fa) if dome else nn)


def lump(meshes):
    """several small meshes as one"""
    b, V_, F_, N_ = 0, [], [], []
    for v, f, n in meshes:
        V_.append(v); F_.append(np.asarray(f) + b); N_.append(n); b += len(v)
    return np.vstack(V_), np.vstack(F_), np.vstack(N_)


def oval(a, b, n=(20, 10), turn=0.0, power=2.0):
    t = np.arange(Q(*n)) / Q(*n) * math.tau
    p = np.stack([np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / power) * a, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / power) * b], 1)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return p @ np.array([[c, s], [-s, c]])


def bead(f, at, r, h, c=None, seg=(18, 9), tall=1.0, sink=.0015):
    """a glossy domed dot: small eye, stud, button"""
    p, n = cast(f, at, c)
    B = basis(n[0]) @ np.diag([1, tall, 1])
    prof = Q([(0, h), (r * .38, h * .93), (r * .70, h * .68), (r * .92, h * .30), (r, -sink)], [(0, h), (r * .66, h * .70), (r, -sink)])
    v, fa, _, _ = revolve(lambda a: prof, Q(*seg), p[0], B)
    n_ = normals(v, fa)
    if (n_ @ n[0]).sum() < 0:
        fa, n_ = fa[:, ::-1], -n_
    return v, fa, n_


def globe(k, name, group, slot, f, c, rows, cols, slot2='', mix=None, up=(0, 0, 1), soft=.005, keep=None, tuck=None):
    """a closed smooth form as rings round one middle point, so its outline stays clean. rows = degrees away from `up`, cols = how many round (or a list of degrees)"""
    a = np.radians(np.arange(cols) / cols * 360 if np.ndim(cols) == 0 else cols)
    t = np.radians(np.asarray(rows, float))
    X = basis(unit(V(*up)), (0, -1, 0) if abs(up[2]) > .9 else (0, 0, 1))
    d = np.stack([np.stack([np.sin(a) * math.sin(q), -np.cos(a) * math.sin(q), a * 0 + math.cos(q)], 1) for q in t], 1)
    if not (abs(up[0]) < 1e-9 and abs(up[1]) < 1e-9):
        d = d @ X.T
    elif up[2] < 0:
        d = d * [1, 1, -1]
    A, R = d.shape[:2]
    fa = np.array([q for i in range(A) for j in ((i + 1) % A,) for r in range(R - 1) for q in ((i * R + r, i * R + r + 1, j * R + r + 1), (i * R + r, j * R + r + 1, j * R + r))])
    d = d.reshape(-1, 3)
    _, first, ids = np.unique(np.round(d, 7), axis=0, return_index=True, return_inverse=True)
    d, fa = d[first], ids.ravel()[fa]
    fa = fa[(fa[:, 0] != fa[:, 1]) & (fa[:, 1] != fa[:, 2]) & (fa[:, 0] != fa[:, 2])]
    v = sdf.project(f, sdf.march(f, V(*c) + d * .5, -d, .5), 3, .006)
    n = unit(sdf.grad(f, v, soft))
    if keep is not None:
        v, fa, n = _drop(v, fa, n, keep(v))
    p = part(k, name, group, slot, v, out(v, fa, n), n, slot2, None if mix is None else mix(v, n))
    if tuck is not None:                                     # where two pieces overlap, each slips under the other
        p.v = v - n * tuck(v)[:, None]
    return p


def _drop(v, f, n, keep):
    f = f[keep[f].any(1)]
    u = np.unique(f)
    m = np.zeros(len(v), int)
    m[u] = np.arange(len(u))
    return v[u], m[f], n[u]


# ------------------------------------------------------------------ knitwear: a flat tube with ribs along its length
def knit(pts, nrm, w, t, ribs=6, depth=.0022, n=(30, 14), closed=False, seg=(28, 8), ends=True, square=.62, flow=0.0, bands=()):
    """pts = middle line, nrm = which way its flat side faces at each point, w/t = half width and half thickness"""
    n, S = Q(*n), Q(*seg)
    p, m = np.asarray(pts, float), np.asarray(nrm, float)
    if closed:
        p, m = np.vstack([p, p[:1]]), np.vstack([m, m[:1]])
        k = len(p) - 1
        p = np.vstack([p[-3:-1], p, p[1:3]]); m = np.vstack([m[-3:-1], m, m[1:3]])
        N = n * 8
        c, N_ = sdf.bezier(p, (len(p) - 1) * 40 + 1), sdf.bezier(m, (len(m) - 1) * 40 + 1)
        c, N_ = c[80:80 + k * 40 + 1], N_[80:80 + k * 40 + 1]
    else:
        c, N_ = sdf.bezier(p, 240), sdf.bezier(m, 240)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    u = np.arange(n) / n if closed else np.linspace(0, 1, n)
    at = lambda a: np.stack([np.interp(u * L[-1], L, a[:, i]) for i in range(3)], 1)
    c, N_ = at(c), unit(at(N_))
    T = unit(np.roll(c, -1, 0) - np.roll(c, 1, 0)) if closed else unit(np.gradient(c, axis=0))
    N_ = unit(N_ - (N_ * T).sum(1, keepdims=True) * T)
    B = np.cross(T, N_)
    W = np.broadcast_to(w, n) if np.ndim(w) == 0 else np.interp(u, np.linspace(0, 1, len(w)), w)
    H = np.broadcast_to(t, n) if np.ndim(t) == 0 else np.interp(u, np.linspace(0, 1, len(t)), t)
    a = (np.arange(S) + .5) / S * math.tau
    sg = lambda x, e: np.sign(x) * np.abs(x) ** e
    x, y = sg(np.cos(a), square), sg(np.sin(a), square)
    ph = flow * (np.sin(u * math.tau * 2 + .7) + .6 * np.sin(u * math.tau * 3 + 2.1))[:, None]          # folds that wander along the cloth
    wave = np.cos(x[None] * math.pi * ribs + ph)
    rib = Q(depth, depth * .5) * wave * (np.abs(y) * (1 - np.abs(x) ** 6))[None]
    if not closed:                                           # the folds die out before the ends, so a cut end stays a clean edge
        rib = rib * (smoothstep(-.02, .16, u) * smoothstep(1.02, .84, u))[:, None]
    G = c[:, None] + B[:, None] * (W[:, None] * x)[..., None] + N_[:, None] * (H[:, None] * y + rib * np.sign(y))[..., None]
    if not closed and ends:                                  # rounded ends
        e = min(H[0], H[-1]) * .55
        G = np.concatenate([(c[0] - T[0] * e + (G[0] - c[0]) * .72)[None], G, (c[-1] + T[-1] * e + (G[-1] - c[-1]) * .72)[None]])
    M = len(G)
    v = G.reshape(-1, 3)
    f = [q for i in range(M if closed else M - 1) for j in range(S) for k in ((j + 1) % S,) for i2 in ((i + 1) % M,) for q in ((i * S + j, i * S + k, i2 * S + k), (i * S + j, i2 * S + k, i2 * S + j))]
    if not closed:
        v = np.vstack([v, G[0].mean(0), G[-1].mean(0)])
        f += [(len(v) - 2, (j + 1) % S, j) for j in range(S)] + [(len(v) - 1, (M - 1) * S + j, (M - 1) * S + (j + 1) % S) for j in range(S)]
    f = np.array(f)
    if closed or True:
        mid = np.vstack([np.repeat(G.mean(1), S, 0), v[M * S:]]) if not closed else np.repeat(G.mean(1), S, 0)
        fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        if (fn * (v[f].mean(1) - mid[f].mean(1))).sum() < 0:
            f = f[:, ::-1]
    if not closed and ends:
        wave, u = np.vstack([wave[:1], wave, wave[-1:]]), np.r_[0, u, 1]
    sh = (.5 - .5 * wave) * .55 * (np.abs(y) > .4)
    for a0, a1 in bands:                                     # woven stripes near an end
        sh = np.maximum(sh, ((u >= a0) & (u <= a1))[:, None] * 1.0)
    shade = np.r_[sh.ravel(), np.zeros(len(v) - M * S)]
    return v, f, normals(v, f), shade


def knot(p, o, up, w=.0205, r=(.0400, .0330), t=.0070, back=.004, turn=0.0, n=(16, 7), seg=(14, 7)):
    """the loop of cloth that holds a tied scarf: a band laid over it from top to bottom. p = middle of the scarf there, o = outwards, r = (height, depth) it wraps round"""
    o, up = unit(V(*o)), unit(V(*up))
    s = np.cross(up, o)
    up, s = up * math.cos(turn) + s * math.sin(turn), s * math.cos(turn) - up * math.sin(turn)
    a = np.radians([112, 82, 50, 20, -10, -38, -60, -80])
    d = np.sin(a)[:, None] * up + np.cos(a)[:, None] * o
    pts = V(*p) + np.sin(a)[:, None] * up * r[0] + np.cos(a)[:, None] * o * r[1] - o * back
    return knit(pts, d, [w * .80, w * .96, w, w * .98, w * .84], t, ribs=2.2, depth=.0017, n=n, seg=seg, square=.70, flow=.35)


def fringe(c, along, across, w, length, r=.0052, count=(6, 5), seg=(6, 4), rnd=3):
    """short tassels at the end of a scarf"""
    g = np.random.default_rng(rnd)
    m = Q(*count)
    o = []
    for i in range(m):
        x = (i - (m - 1) / 2) / m * 2 * w
        a = V(*c) + V(*across) * x
        L = length * (1 + g.uniform(-.12, .12))
        p = np.array([a - V(*along) * .006, a + V(*along) * L * .5 + V(*across) * g.uniform(-.001, .001), a + V(*along) * L + V(*across) * g.uniform(-.002, .002)])
        nn = np.repeat(np.cross(V(*along), V(*across))[None], 3, 0)
        k = r * m and w / m * .92
        o.append(sweep(p, nn, np.array([k * .80, k, k * .78]), np.array([.0048, .0056, .0046]), Q(*seg), cap=.8))
    return lump(o)


# ------------------------------------------------------------------ feet
def sole(k, foot, c, group='legL', slot='sole', z=(0, .020), lip=.0045, n=(28, 14)):
    """an even flat sole under any shoe. foot(P) = distance to its footprint in plan; closed underneath"""
    N = Q(*n)
    a = np.arange(N) / N * math.tau
    d = np.stack([np.sin(a), -np.cos(a), a * 0], 1)
    c = V(*c)
    e = sdf.march(foot, c + d * .2, -d, .2)
    o = unit(sdf.grad(foot, e, .003) * [1, 1, 0])
    z0, z1 = z
    rows = ((-.020, z1 - .002, 1, 0), (.0015, z1, .9, .45), (lip, z1 - .0030, .15, 1), (lip, z0 + .004, -.15, 1), (lip - .0035, z0, -1, .5))
    G = np.stack([e + o * g + V(0, 0, h) for g, h, _, _ in rows], 1)
    R = len(rows)
    v = np.vstack([G.reshape(-1, 3), c * [1, 1, 0] + V(0, 0, z0)])
    n_ = np.vstack([unit(np.stack([o * h + V(0, 0, u) for _, _, u, h in rows], 1)).reshape(-1, 3), (0, 0, -1)])
    f = [t for i in range(N) for r in range(R - 1) for j in ((i + 1) % N,) for t in ((i * R + r, i * R + r + 1, j * R + r + 1), (i * R + r, j * R + r + 1, j * R + r))]
    f += [(i * R + R - 1, N * R, (i + 1) % N * R + R - 1) for i in range(N)]
    return part(k, 'sole_' + group, group, slot, v, out(v, f, n_), n_)


def stadium(a, b, ra, rb):
    """footprint: a fat rounded capsule seen from above"""
    a, b = np.array(a, float), np.array(b, float)

    def f(P):
        q = P[:, :2]
        t = np.clip(((q - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        return np.linalg.norm(q - a - t[:, None] * (b - a), axis=1) - (ra + (rb - ra) * t)
    return f


# ------------------------------------------------------------------ faces: a few plain marks
def dots(k, f, x, z, r, tall=1.25, mid=0.0, glint=0.0, shut=1.5, slot='eye', bulge=0.0, brow=None, tilt=0.0, line=.0028, spark=(-.30, .42, 1)):
    """two small plain eyes (flat paint, or glossy beads when bulge > 0), and the shut eyes for a blink"""
    o = []
    at = lambda s, dx=0, dz=0: V(mid + (x + dx) * s, -.4, z + dz)
    ray = lambda p: _front(f, p)
    e, g, h = [], [], []
    for s in (1, -1):
        p = ray(at(s))
        if bulge:
            e.append(bead(f, p, r, bulge, c=_behind(f, p), seg=(26, 10), tall=tall))
        else:
            e.append(spot(f, p, oval(r, r * tall, (24, 12), turn=tilt * s), lift=.0012, c=_behind(f, p), rings=Q((.6, 1), (1,))))
        if glint:
            q = ray(at(s, spark[0] * r * (s if spark[2] else 1), r * tall * spark[1]))
            g.append(spot(f, q, oval(r * glint, r * glint * 1.1, (10, 6)), lift=(bulge * .92 if bulge else .0006) + .0014, c=_behind(f, q)))
        u = np.linspace(-1, 1, 7)
        pts = np.array([ray(at(s, a * r * shut, -r * .1 - r * .62 * (1 - a * a))) for a in u])
        h.append(_line(f, pts, line * np.sqrt(np.maximum(1 - u ** 4, .02)), .0016))
    o.append(part(k, 'eyes', 'eyes', slot, *lump(e)))
    if g:
        o.append(part(k, 'eyes_light', 'eyes', 'glint', *lump(g)))
    o.append(part(k, 'lids_mark', 'lids', slot, *lump(h)))
    if brow:                                             # (x, z, half length, half width, tilt)
        b = []
        for s in (1, -1):
            u = np.linspace(-1, 1, 5)
            pts = np.array([ray(V(mid + (brow[0] + a * brow[2]) * s, -.4, brow[1] - a * brow[4] - a * a * .003)) for a in u])
            b.append(_line(f, pts, brow[3] * np.array([.75, 1, 1, .85, .25]), .0013))
        o.append(part(k, 'brow_mark', 'head', 'brow', *lump(b)))
    return o


def _front(f, p):
    return sdf.march(f, V(*p), V(0, 1, 0))[0]


def _behind(f, p):
    """a point under the surface there, so cast() goes straight in"""
    p = np.asarray(p, float)
    return p - unit(sdf.grad(f, p[None], .004))[0] * .06


def _line(f, pts, w, lift=.0013, n=(15, 7)):
    """painted line through points that already lie on the surface"""
    n = Q(*n)
    q = sdf.project(f, sdf.bezier(pts, n), 4, .01)
    nn = unit(sdf.grad(f, q, .004))
    T = unit(np.gradient(q, axis=0))
    B = unit(np.cross(nn, T))
    w = np.maximum(np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(np.atleast_1d(w))), np.atleast_1d(w)) if np.ndim(w) else np.full(n, w), 1.5e-4)[:, None]
    v, nr = np.vstack([q - B * w, q + B * w]) + np.vstack([nn, nn]) * lift, np.vstack([nn, nn])
    fa = np.array([t for i in range(n - 1) for t in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i))])
    return v, out(v, fa, nr), nr


def mouth(k, f, pts, w=.0021, slot='lip', name='mouth_mark', n=(15, 7)):
    """pts = (x, z) seen from the front"""
    p = np.array([_front(f, V(x, -.4, z)) for x, z in pts])
    return part(k, name, 'head', slot, *_line(f, p, np.array([.35, .9, 1, .9, .35]) * w, n=n))


def blush(f, spots):
    """mix function: soft round cheeks. spots = (x, z, rx, rz, strength)"""
    def m(v, n=None):
        o = np.zeros(len(v))
        for x, z, rx, rz, a in spots:
            o = np.maximum(o, a * np.exp(-(((np.abs(v[:, 0]) - x) / rx) ** 2 + ((v[:, 2] - z) / rz) ** 2)) * smoothstep(.0, -.06, v[:, 1]))
        return o
    return m
