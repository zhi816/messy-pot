"""Hair, hats and clothes tools shared by the chefs, plus the base hands."""
import math
import numpy as np
import sdf
from sdf import V, unit, smin, smax, smoothstep
from chef_common import *


def on_head(phi, z, off=0.0, hang=0.545):
    """point and outward normal on the head at angle phi (0 = front, + = the chef's left, degrees) and height z.
    Below `hang` the surface stops following the jaw and falls straight down, the way hair does."""
    phi, z = np.radians(np.atleast_1d(phi).astype(float)), np.atleast_1d(z).astype(float)
    zz = np.maximum(z, hang)
    d = np.stack([np.sin(phi), -np.cos(phi), phi * 0], 1)
    o = np.stack([phi * 0, phi * 0, zz], 1)
    p = sdf.march(skull, o + d * 0.5, -d)
    n = unit(sdf.grad(skull, p))
    m = z < hang
    n[m] = unit(n[m] * [1, 1, 0.2])
    p = p + n * np.atleast_1d(off)[:, None]
    p[:, 2] += z - zz
    return p, n


def strand(P, path, width, thick, n=22):
    """one hair lock. path = [(phi, z, offset)...] from under the hat to the tip"""
    a = np.array(path, float)
    p, nn = on_head(a[:, 0], a[:, 1], a[:, 2])
    return sdf.lock(P, p, width, thick, nn, n)


def hair_cap(P, t=0.026, nape=0.47, open_w=0.222, open_top=0.70):
    """thin solid cap under the strands, with the face left open"""
    d = skull(P) - t
    q = ((np.abs(P[:, 0]) / open_w) ** 2.6 + (np.abs(P[:, 2] - 0.51) / (open_top - 0.51)) ** 2.6) ** (1 / 2.6) - 1
    d = smax(d, -smax(q * 0.19, P[:, 1] + 0.045, 0.02), 0.014)
    return smax(d, nape - P[:, 2], 0.03)


def inside_head(P):
    return skull(P) < -0.006


HEAD_BOX = ((-0.46, -0.40, 0.20), (0.46, 0.44, 1.0))


def frame_tilt(back, side, turn=0.0):
    """hat axes: tilted back / to the chef's left (degrees). columns = local x, y, z in world"""
    return sdf.rot((0, 0, 1), math.radians(turn)) @ sdf.rot((0, 1, 0), math.radians(side)) @ sdf.rot((1, 0, 0), -math.radians(back))


def hat_inside(d, P):
    """carve the room for hair: every hat uses the same envelope that every hair is pressed into"""
    return smax(d, -(envelope(P) - HAT_GAP), 0.004)


def hat_hidden(P):
    """inner faces that sit against the hair, away from the rim"""
    return (envelope(P) < 0.004) & (P[:, 2] > hatline(P) + 0.03)


# ------------------------------------------------------------------ body
def torso(P, hem=0.10, flare=0.0, grow=0.0, top=0.392):
    """bell-shaped body. flare widens the hem (dresses, aprons)"""
    z = P[:, 2]
    t = np.clip((z - 0.08) / 0.30, 0, 1)
    rx = 0.146 - 0.044 * t ** 1.7 + flare * (1 - t) ** 1.6
    ry = 0.124 - 0.032 * t ** 1.7 + flare * 0.9 * (1 - t) ** 1.6
    q = np.hypot(P[:, 0] / rx, P[:, 1] / ry)
    d = (q - 1) * np.minimum(rx, ry) * 0.93 - grow
    d = smax(d, z - top - grow * .5, 0.05)
    return smax(d, hem - z, 0.030)


ARM_DIR = unit(V(0.50, -0.06, -0.86))
WRIST = V(*SHOULDER) + ARM_DIR * 0.118


def hand():
    """empty mitten hand with a thumb, relaxed"""
    c = WRIST + ARM_DIR * 0.040
    X = unit(V(0, -1, 0) - ARM_DIR * -ARM_DIR[1])            # thumb side = forward
    R = np.stack([np.cross(X, -ARM_DIR), X, -ARM_DIR], 1)

    def f(P):
        d = sdf.ellipsoid(P, c, (0.030, 0.036, 0.042), R)
        th = sdf.capsule(P, c + X * 0.018 - ARM_DIR * 0.010, c + X * 0.043 + ARM_DIR * 0.012, 0.0150, 0.0135)
        d = smin(d, th, 0.009)
        return smin(d, sdf.capsule(P, WRIST - ARM_DIR * 0.03, c, 0.024), 0.02)
    p = sculpt('hand_armL', 'armL', 'base', 'base', 'skin', f, c - 0.09, c + 0.09, 290, h=0.003, slot2='blush',
               mix=lambda P, n: 0.28 * smoothstep(0.02, 0.045, (P - c) @ ARM_DIR))
    p.n = soft_under(p.n)
    return [p, mirror(p, 'hand_armR', 'armR')]


def sleeve_frame():
    X = unit(V(0, -1, 0) + ARM_DIR * ARM_DIR[1])
    return np.stack([np.cross(X, ARM_DIR), X, ARM_DIR], 1)


def both(p, name, a='armL', b='armR'):
    return [p, mirror(p, p.name.replace(a, b), b)]


def around(P, c=(0, 0), squash=0.86):
    """angle (0 = front, + = the chef's left) and radius around the body axis"""
    x, y = P[:, 0] - c[0], (P[:, 1] - c[1]) / squash
    return np.arctan2(x, -y), np.hypot(x, y)


def wobble(a, *terms):
    """sum of (times around, amplitude, phase)"""
    return sum(A * np.cos(k * a + f) for k, A, f in terms)


def blob_line(name, group, cat, var, slot, f, pts, w, t, n=20, lift=0.0, seg=8, d=(0, 1, 0), start=0.6):
    """raised line (seam, strap edge) on any formula; pts are world points near the surface, seen along d"""
    c = sdf.bezier(pts, n)
    d = unit(V(*d))
    p = sdf.march(f, c - d * start, np.repeat(d[None], n, 0))
    nn = unit(sdf.grad(f, p, 0.003))
    v, fa, nr = sweep(p + nn * lift, nn, sdf.sample_smooth(w, n) if np.ndim(w) else w, t, seg)
    return Part(name, group, cat, var, slot, v, fa, nr)


def on_surface(f, start, d):
    """point + normal where a ray meets a formula"""
    p = sdf.march(f, V(*start), V(*d))
    return p[0], unit(sdf.grad(f, p, 0.002))[0]


def basis(n, up=(0, 0, 1)):
    x = unit(np.cross(V(*up), n))
    return np.stack([x, np.cross(n, x), n], 1)


def button(f, start, d, r, h, seg=12):
    """domed button: the half that shows, with a short skirt into the cloth"""
    p, n = on_surface(f, start, d)
    B = basis(n)
    return revolve(lambda a: [(0, h), (r * .58, h * .87), (r * .93, h * .40), (r, -.002)], seg, p, B)[:3]


# ------------------------------------------------------------------ clean parametric surfaces
# Large smooth shapes are laid out as grids that follow the form (rings around a hat, rows along a lock of hair).
# No decimation, so highlights and airbrushed gradients stay even, for fewer triangles.
def grid(G, wrap=True, flip=False):
    """(A, K, 3) points -> verts, faces, smooth normals"""
    A, K = G.shape[:2]
    v = G.reshape(-1, 3)
    f = []
    for i in range(A if wrap else A - 1):
        j = (i + 1) % A
        for k in range(K - 1):
            a, b, c, d = i * K + k, i * K + k + 1, j * K + k + 1, j * K + k
            f += [(a, b, c), (a, c, d)] if (i + k) % 2 else [(a, b, d), (b, c, d)]
    f = np.array(f)
    if flip:
        f = f[:, ::-1]
    n = normals(v, f, weld=True)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    return v, f[np.linalg.norm(fn, axis=1) > 1e-11], n


def normals(v, f, weld=False):
    """area weighted; points at the same place share one normal"""
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    ids = np.arange(len(v))
    if weld:
        _, ids = np.unique(np.round(v, 6), axis=0, return_inverse=True)
        ids = ids.ravel()
    acc = np.zeros((ids.max() + 1, 3))
    for k in range(3):
        np.add.at(acc, ids[f[:, k]], fn)
    return unit(acc)[ids]


def revolve(profile, seg=48, O=(0, 0, 0), R=None, squash=1.0, angles=None):
    """profile(a) -> (K, 2) radius/height at angle a (0 = front). Rows run from the top centre outwards and under.
    Returns verts, faces, normals, (angle, row) per vertex."""
    A = np.arange(seg) / seg * math.tau if angles is None else np.asarray(angles)
    P = np.stack([profile(a) for a in A])
    G = np.stack([np.sin(A)[:, None] * P[..., 0], -np.cos(A)[:, None] * P[..., 0] * squash, P[..., 1]], -1)
    G = G.reshape(-1, 3) @ (np.eye(3) if R is None else np.asarray(R)).T + np.asarray(O)
    G = G.reshape(len(A), -1, 3)
    v, f, n = grid(G, True, False)
    q = v - v.mean(0)
    if np.einsum('ij,ij->', q[f[:, 0]], np.cross(q[f[:, 1]], q[f[:, 2]])) < 0:      # signed volume: always wind outwards
        f, n = f[:, ::-1], -n
    K = G.shape[1]
    ang, row = np.repeat(A, K), np.tile(np.arange(K), len(A))
    _, first, ids = np.unique(np.round(v, 6), axis=0, return_index=True, return_inverse=True)      # one vertex at the pole
    f = ids.ravel()[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return v[first], f, n[first], (ang[first], row[first])


def curve(pts, k):
    """smooth profile through control points, k samples evenly spaced"""
    c = sdf.bezier(pts, 160)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    u = np.linspace(0, L[-1], k) if np.ndim(k) == 0 else np.asarray(k) * L[-1]
    return np.stack([np.interp(u, L, c[:, i]) for i in range(c.shape[1])], 1)


def lock_mesh(pts, nrm, width, thick, rows=9, seg=8, spread=118, tip=1.0):
    """one sculpted lock: a flattened oval swept along the curve with a truly round tip (rows bunch up there).
    Its back side (against the head) is open."""
    length = np.linalg.norm(np.diff(curve(pts, 40), axis=0), axis=1).sum()
    tl = min(tip * width[-1] / length, 0.8)
    x = np.sin(np.radians([0, 32, 56, 76, 90]))
    L = np.concatenate([np.linspace(0, 1 - tl, rows - 4)[:-1], 1 - tl + tl * x])
    k = np.concatenate([np.ones(rows - 5), np.sqrt(np.maximum(1 - x * x, 0))])
    c = curve(pts, L)
    m = len(nrm)
    N = unit(np.stack([np.interp(L, np.linspace(0, 1, m), np.asarray(nrm)[:, i]) for i in range(3)], 1))
    T = unit(np.gradient(c, axis=0))
    N = unit(N - (N * T).sum(1, keepdims=True) * T)
    B = np.cross(T, N)
    w = np.interp(L, np.linspace(0, 1, len(width)), width)
    h = np.interp(L, np.linspace(0, 1, len(thick)), thick)
    a = np.radians(np.linspace(-spread, spread, seg + 1))
    G = c[:, None] + B[:, None] * (np.sin(a) * (w * k)[:, None])[..., None] + N[:, None] * (np.cos(a) * (h * k)[:, None])[..., None]
    v, f, n = grid(G.transpose(1, 0, 2), False, False)
    mid = seg // 2 * rows + rows // 3
    if n[mid] @ N[rows // 3] < 0:
        f, n = f[:, ::-1], -n
    # the tip point faces along the lock
    e = np.arange(seg + 1) * rows + rows - 1
    n[e] = unit(T[-1] + N[-1] * .4)
    return v, f, n, np.tile(L, seg + 1)


def hair_locks(name, var, locks, rows=9, seg=8, slot='hair', slot2='hairTip', tint=None, press=True):
    """locks = [(path [(phi, z, off)...], width, thick, opts)]"""
    out = []
    for path, w, t, *o in locks:
        a = np.array(path, float)
        p, nn = on_head(a[:, 0], a[:, 1], a[:, 2])
        v, f, n, L = lock_mesh(p, nn, w, t, **{**dict(rows=rows, seg=seg), **(o[0] if o else {})})
        if press:
            v, n = press_points(v, n)
        out.append(Part(name, 'head', 'hair', var, slot, v, f, n, slot2, np.clip(L * 0 if tint is None else tint(L, v), 0, 1)))
    return merge(name, out)


def press_points(v, n):
    """push hair vertices into the hat envelope"""
    room = np.maximum(hatline(v) - v[:, 2], 0) * 1.6
    over = envelope(v) - room + 0.0015
    m = over > 0
    if m.any():
        g = unit(sdf.grad(skull, v[m]))
        v, n = v.copy(), n.copy()
        v[m] -= g * over[m][:, None]
        k = smoothstep(0, 0.006, over[m])[:, None]
        n[m] = unit(n[m] * (1 - k) + g * k)
    return v, n


# ------------------------------------------------------------------ one-piece mantles: hair and melting glaze
class Lobe:
    """one lock of hair or one drip. a0, a1 = where it starts and ends around the head (degrees, 0 = front, + = chef's left),
    z = height of its tip, n0/n1 = height of the notch on either side, p = tip shape (1.7 pointed, 2.4 round, 5 square),
    skew = tip pushed sideways (-1..1), sweep = degrees the roots are turned, b = how far it swells, flick = tip lifts off,
    over = the lock is highest on one side and tucks under its neighbour on the other (-1..1), drop = extra bead at the tip, rise = the hem arches up between two drips instead"""
    def __init__(self, a0, a1, z, n0, n1, p=2.4, skew=0.0, sweep=0.0, b=.012, flick=0.0, drop=0.0, rise=0.0, seg=7, over=0.0):
        self.__dict__.update(locals())


def mold(f, top, zc=0.60, hang=0.50, tuck=1.6, axis=(0, 0.004)):
    """place(phi degrees, s, off) -> points, normals on formula f. Above zc, s climbs over the crown to the pole (s = top);
    below `hang` the surface leaves the jaw and falls straight down with a slight inward curl, the way a bob does."""
    C = V(axis[0], axis[1], zc)

    def place(phi, s, off):
        phi, s, off = np.broadcast_arrays(np.radians(np.asarray(phi, float)), np.asarray(s, float), np.asarray(off, float))
        sh = phi.shape
        phi, s, off = phi.ravel(), s.ravel(), off.ravel()
        el = np.clip((s - zc) / (top - zc), 0, 1) * math.pi / 2
        d = np.stack([np.sin(phi) * np.cos(el), -np.cos(phi) * np.cos(el), np.sin(el)], 1)
        o = np.repeat(C[None], len(s), 0)
        o[:, 2] = np.where(s < zc, np.maximum(s, hang), zc)
        p = sdf.march(f, o + d * .6, -d, .6)
        n = unit(sdf.grad(f, p, .004))
        low = np.maximum(hang - s, 0)
        n = np.where(low[:, None] > 0, unit(n * [1, 1, .15]), n)
        p = p + n * off[:, None]
        p[:, 2] -= low
        p[:, :2] -= (n[:, :2] / np.maximum(np.linalg.norm(n[:, :2], axis=1), 1e-6)[:, None]) * (tuck * low ** 2)[:, None]
        return p.reshape(sh + (3,)), n.reshape(sh + (3,))
    return place


def mantle(place, lobes, top, base, edge=.015, under=.006, rows=5, root=.72, crown=(1, .80, .55, .28), fade=(.70, .60), inside=.03, bump=None, R0=.265, closed=True):
    """a single skin poured over the head: smooth crown, grooves that deepen towards the hem, a hem cut into lobes and rolled in.
    base(s) = distance from the mould along the height. One surface, so nothing can gape, poke out or float.
    Returns verts, faces, t (0 at the crown, 1 at the hem), x (-1..1 across the lobe), tip (0..1 along the lobe)"""
    PH, ZH, NR, XX, RT, LB, SH = [], [], [], [], [], [], []
    for L in lobes:
        th = np.linspace(-1, 1, L.seg + 1) * math.pi / 2
        x = np.sin(th) * .75 + np.linspace(-1, 1, L.seg + 1) * .25
        y = np.where(x > L.skew, (x - L.skew) / (1 - L.skew), (x - L.skew) / (1 + L.skew))
        nz = L.n0 + (L.n1 - L.n0) * (x + 1) / 2
        if L.rise:
            z = nz + L.rise * np.sqrt(np.maximum(1 - x * x, 0))
        else:
            z = nz + (L.z - nz) * np.maximum(1 - np.abs(y) ** L.p, 0) ** (1 / L.p)
        a = L.a0 + (L.a1 - L.a0) * (x + 1) / 2
        w = np.radians(L.a1 - L.a0) * R0 / 2
        h = np.stack([x * w, z], 1)
        T = np.gradient(h, axis=0)
        nm = unit(np.stack([-T[:, 1], T[:, 0]], 1))                       # points up, into the lobe
        nm = np.where(nm[:, 1:] < 0, -nm, nm)
        nm[0] = nm[-1] = (0, 1)
        sl = slice(0, len(x) - 1) if (closed or L is not lobes[-1]) else slice(0, len(x))
        PH.append(a[sl]); ZH.append(z[sl]); NR.append(nm[sl]); XX.append(x[sl]); RT.append((a + L.sweep)[sl])
        LB += [L] * len(a[sl])
    ph, zh, nr, xx, rt = np.concatenate(PH), np.concatenate(ZH), np.vstack(NR), np.concatenate(XX), np.concatenate(RT)
    g = lambda k: np.array([getattr(L, k) for L in LB], float)
    b, fl, dr, rs = g('b'), g('flick'), g('drop'), g('rise')
    M = len(ph)
    ov = g('over')
    yy = np.where(xx > ov, (xx - ov) / (1 - ov), (xx - ov) / (1 + ov))
    swell = b * (1 - np.abs(yy) ** 2.4)
    inset = zh + nr[:, 1] * edge                                            # hem pulled in by the rolled edge
    ia = ph + np.degrees(nr[:, 0] * edge / R0)

    def off_at(s, t):
        """distance from the mould for each column"""
        o = base(s) + swell * smoothstep(fade[0], fade[1], s)
        o = o + fl * smoothstep(.55, 1.0, t) * (1 - np.abs(xx) ** 3) + dr * smoothstep(.45, .95, t) * (1 - xx ** 2)
        o = o if bump is None else o + bump(ph, s, t)
        if not closed:                                                      # a strip thins out to nothing at both ends
            o = np.r_[under + .0004, o[1:-1], under + .0004]
        return o
    A, S, O, Tt = [], [], [], []
    for i in range(rows):
        t = i / (rows - 1)
        t = t ** .85
        e = t * t * (3 - 2 * t)
        s = root + (inset - root) * t
        A.append(rt + (ia - rt) * e); S.append(s); O.append(off_at(s, t)); Tt.append(np.full(M, t * .92))
    h = O[-1]
    thick = np.maximum(h - under, .004)
    for q in (.50, 1.05, 1.57):                                        # round the edge under
        k = math.sin(q)
        A.append(ia + (ph - ia) * k); S.append(inset + (zh - inset) * k)
        O.append(h - np.minimum(edge * 1.1, thick) * (1 - math.cos(q)))
        Tt.append(np.full(M, .92 + .08 * k))
    A.append(ia); S.append(zh + (inset - zh) * .6 + .004); O.append(np.full(M, under)); Tt.append(np.ones(M))
    A.append(ia); S.append(np.minimum(inset + inside, root)); O.append(np.full(M, under * .5)); Tt.append(np.ones(M) * .6)
    A, S, O, Tt = map(np.array, (A, S, O, Tt))
    P, N = place(A, S, O)
    K = len(A)
    v = P.reshape(-1, 3)
    f = []
    for k in range(K - 1):
        for i in range(M if closed else M - 1):
            j = (i + 1) % M
            a_, b_, c_, d_ = k * M + i, k * M + j, (k + 1) * M + j, (k + 1) * M + i
            f += [(a_, d_, c_), (a_, c_, b_)] if xx[i] < 0 else [(a_, d_, b_), (b_, d_, c_)]
    t_, x_, tip = Tt.ravel(), np.tile(xx, K), np.clip((root - S) / np.maximum(root - zh, 1e-3), 0, 1).ravel()
    if crown is not None:                                                   # coarser rings up to the pole
        prev, ring0 = np.arange(M), A[0] % 360
        cols = M
        for c in crown[1:]:
            m = max(12, int(M * (.12 + .5 * c)))
            ang = np.arange(m) * 360 / m + ring0.min() % 360
            s = root + (top - root) * (1 - c)
            p, _ = place(ang, np.full(m, s), base(np.full(m, s)) + (0 if bump is None else bump(ang, np.full(m, s), np.zeros(m))))
            o = len(v)
            v = np.vstack([v, p]); t_ = np.r_[t_, np.zeros(m)]; x_ = np.r_[x_, np.zeros(m)]; tip = np.r_[tip, np.zeros(m)]
            new = np.arange(o, o + m)
            f += zip_rings(prev, ring0, new, ang % 360)
            prev, ring0 = new, ang % 360
        p, _ = place(np.zeros(1), np.full(1, top), base(np.full(1, top)))
        v = np.vstack([v, p]); t_ = np.r_[t_, 0]; x_ = np.r_[x_, 0]; tip = np.r_[tip, 0]
        o = len(v) - 1
        idx = np.argsort(ring0)
        f += [(o, prev[idx[i]], prev[idx[(i + 1) % len(idx)]]) for i in range(len(idx))]
    f = np.array(f)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    f = f[np.linalg.norm(fn, axis=1) > 1e-11]
    return v, f, t_, x_, tip


def zip_rings(lo, alo, hi, ahi):
    """triangles between two rings given their angles (degrees); lo is further from the pole"""
    lo, hi = np.asarray(lo)[np.argsort(alo)], np.asarray(hi)[np.argsort(ahi)]
    a, b = np.sort(alo), np.sort(ahi)
    a, b = np.r_[a, a[0] + 360], np.r_[b, b[0] + 360]
    i = j = 0
    f = []
    while i < len(lo) or j < len(hi):
        if j >= len(hi) or (i < len(lo) and a[i] + a[i + 1] < b[j] + b[j + 1]):
            f.append((lo[i], lo[(i + 1) % len(lo)], hi[j % len(hi)])); i += 1
        else:
            f.append((lo[i % len(lo)], hi[(j + 1) % len(hi)], hi[j])); j += 1
    return f


HAIR_MOLD = mold(skull, 0.848)


def hairform(P, hang=.52, tuck=1.7):
    """the surface hair lies on: the skull down to `hang`, below that it falls straight and curls in a little"""
    low = np.maximum(hang - P[:, 2], 0)
    k = np.maximum(1 - tuck * low ** 2 / .27, .5)
    return skull(np.stack([P[:, 0] / k, P[:, 1] / k, np.maximum(P[:, 2], hang)], 1))


LAYER = .0023          # every lock lies on a numbered layer, so two locks never fight for the same height
LAYERS = 7
SHAPES = dict(leaf=[.34, .74, .96, 1.0, .84, .46], round=[.34, .78, 1.0, 1.0, .95, .80], spike=[.50, .88, 1.0, .74, .44, .12])


def lock(path, w, h=.020, lay=2, shape='leaf', lift=0.0, over=0.0, cut=None, rows=11, o=.010):
    """one thick sculpted lock that wraps round the head, broad enough to cover its neighbours and free only near the tip.
    path = [(phi, s)...] root to tip, w = greatest half width, h = how far it swells, lay = which layer it lies on,
    lift = how far the tip stands off, over = side where it is highest (-1..1), cut = (where, how deep) a carved groove.
    Returns verts, faces, normals, t (0 root, 1 tip), layer"""
    a = np.array(path, float)
    q, _ = HAIR_MOLD(a[:, 0], a[:, 1], np.zeros(len(a)))
    # the free end is a true half circle (spikes: a small blunt point)
    r = np.clip(w * SHAPES[shape][-1] / np.linalg.norm(np.diff(curve(q, np.linspace(0, 1, 12)), axis=0), axis=1).sum(), .01, .3)
    turn = np.radians([0, 32, 58, 78]) if shape != 'spike' else np.radians([0, 50])
    t = np.r_[np.linspace(0, 1 - r, rows - len(turn) + 1)[:-1], 1 - r + r * np.sin(turn)]
    c = sdf.project(hairform, curve(q, t), 5, .05)
    N = unit(sdf.grad(hairform, c, .006))
    T = unit(np.gradient(c, t, axis=0))
    B = unit(np.cross(T, N))
    kn = np.array([0, .25, .5, .75, .9, 1])
    g = np.linspace(0, 1, 101)
    smooth = lambda k: np.interp(t, g, np.convolve(np.pad(np.interp(g, kn, k), 8, mode='edge'), np.hanning(19)[1:-1] / np.hanning(19).sum(), 'valid'))
    W = w * smooth(SHAPES[shape])
    H = h * smooth([.45, .85, 1, 1, .86, .60])
    W[-len(turn):] *= np.cos(turn)
    if shape == 'spike':
        H *= np.interp(t, [.6, 1], [1, .5])
    else:
        H[-3:] *= [1, .90, .66]
    O_ = o + lay * LAYER + lift * t ** 2.6
    x = np.array([-1, -.86, -.45, 0, .45, .86, 1.])
    if cut:
        x = np.sort(np.r_[-1, -.86, .86, 1, cut[0] - .17, cut[0], cut[0] + .17, -.45 if cut[0] > 0 else .45])
    y = np.where(x > over, (x - over) / (1 - over), (x - over) / (1 + over))
    prof = np.maximum(1 - np.abs(y) ** 2.4, 0)
    if cut:
        prof = prof - cut[1] * np.exp(-((x - cut[0]) / .10) ** 2)
    G = c[:, None] + B[:, None] * (x[None] * W[:, None])[..., None]
    v = sdf.project(hairform, G.reshape(-1, 3), 4, .05)
    n = unit(sdf.grad(hairform, v, .006))
    top = v + n * (O_[:, None] + H[:, None] * prof[None] - .003 * (np.abs(x) == 1)).ravel()[:, None]
    under = c + N * np.minimum(O_ * (.05 + (.90 if shape == 'spike' else .75) * t ** 3), O_ - .0065)[:, None]             # solid down to the head
    K, rows = len(x), len(t)
    tip = top.reshape(rows, K, 3)[-1].mean(0) + T[-1] * W[-1] * .3
    V_ = np.vstack([top, under, tip[None]])
    fs = []
    for r in range(rows - 1):
        for k in range(K - 1):
            A, B_, C, D = r * K + k, r * K + k + 1, (r + 1) * K + k + 1, (r + 1) * K + k
            fs += [(A, B_, C), (A, C, D)] if k < K // 2 else [(A, B_, D), (B_, C, D)]
        u, u2 = rows * K + r, rows * K + r + 1
        fs += [(r * K + K - 1, u, u2), (r * K + K - 1, u2, (r + 1) * K + K - 1), (u, r * K, (r + 1) * K), (u, (r + 1) * K, u2)]
    fs += [(k + 1, k, rows * K) for k in range(K - 1)]                # root end
    z, e = (rows - 1) * K, len(V_) - 1
    ring = [z + k for k in range(K)] + [rows * K + rows - 1]
    fs += [(ring[k], ring[(k + 1) % len(ring)], e) for k in range(len(ring))]
    fs = np.array(fs)
    k = 2 * (K // 2)
    fn = np.cross(V_[fs[k][1]] - V_[fs[k][0]], V_[fs[k][2]] - V_[fs[k][0]])
    if fn @ N[0] < 0:
        fs = fs[:, ::-1]
    return V_, fs, normals(V_, fs), np.r_[np.repeat(t, K), t, 1.0], lay, np.r_[np.tile(2 * (np.abs(x) == 1), rows), np.ones(rows), 0]


def press_layer(v, f, lay, inner=0):
    # inner: 0 = face of the lock, 1 = its underside, 2 = its rolled edges
    """under a hat all locks are pressed flat, but each keeps its own layer"""
    room = np.maximum(hatline(v) - .042 - .073 * smoothstep(-.06, .14, v[:, 1]) - v[:, 2], 0) * 1.0        # free below the brow and at the nape
    over = envelope(v) - room + .0015 + (LAYERS - lay) * LAYER + .0035 * (np.asarray(inner) == 2)
    m = over > 0
    if not m.any():
        return v, normals(v, f)
    v = v.copy()
    v[m] -= unit(sdf.grad(skull, v[m])) * over[m][:, None]
    if np.ndim(inner):                                      # the underside stays below the lowest edge of its row
        rows = int((inner == 1).sum())
        K = (len(v) - 1 - rows) // rows
        y, b = hairform(v), np.where(inner == 1)[0]
        low = np.maximum(y[b] - np.maximum(y[:rows * K].reshape(rows, K).min(1) - .004, .001), 0)
        v[b] -= unit(sdf.grad(hairform, v[b], .004)) * low[:, None]
    return v, normals(v, f)


def locks(name, var, items, cat='hair', tint=(.50, 1, .9), press=True):
    """items = dicts for lock() -> one part. cat 'hairtop' is worn only without a hat"""
    out = []
    for it in items:
        v, f, n, t, lay, inner = lock(**it)
        if press:
            v, n = press_layer(v, f, lay, inner)
        out.append(Part(name, 'head', cat, var, 'hair', v, f, n, 'hairTip', np.clip(tint[2] * smoothstep(tint[0], tint[1], t), 0, 1)))
    return merge(name, out)


def hem_curve(pts):
    """smooth closed height curve through (degrees, height) points"""
    a = np.array(sorted((p % 360, z) for p, z in pts), float)
    x = np.r_[a[-2:, 0] - 360, a[:, 0], a[:2, 0] + 360]
    y = np.r_[a[-2:, 1], a[:, 1], a[:2, 1]]
    z = np.interp(np.arange(361), x, y)
    k = np.hanning(15)
    z = np.convolve(np.r_[z[-8:-1], z[:-1], z[:7]], k / k.sum(), 'valid')[:360]
    return lambda phi: np.interp(np.asarray(phi) % 360, np.arange(361), np.r_[z, z[0]])


def hair_coat(name, var, hem, off=.012, seg=34, mix=.0, whorl=.848):
    """the smooth mass under the locks: one closed skin with a soft rolled edge. hem = [(degrees, height)...]"""
    ph = np.arange(seg) * 360 / seg
    z = hem_curve(hem)(ph)
    rows = []
    for t, o, dz in ((.12, .010, 0), (.27, .0065, 0), (.42, .0065, 0), (.57, .007, 0), (.72, .009, 0), (.87, off, 0), (1, off, .012), (1, off * .82, .003), (1, .002, .0)):
        rows.append(HAIR_MOLD(ph, whorl + (z - whorl) * t + dz, np.full(seg, o))[0])
    v, f, n = grid(np.stack(rows, 1), True, False)
    K = len(rows)
    v = np.vstack([v, HAIR_MOLD(np.zeros(1), np.full(1, whorl), np.full(1, off))[0]])
    f = orient(v, np.vstack([f, [(len(v) - 1, i * K, ((i + 1) % seg) * K) for i in range(seg)]]))
    v, n = press_layer(v, f, -2)
    return Part(name, 'head', 'hair', var, 'hair', v, f, n, 'hairTip', np.full(len(v), mix))


def orient(v, f):
    """wind outwards (signed volume)"""
    q = v - v.mean(0)
    return f if np.einsum('ij,ij->', q[f[:, 0]], np.cross(q[f[:, 1]], q[f[:, 2]])) > 0 else f[:, ::-1]


def hair_mantle(name, var, lobes, base=lambda s: .015 + .008 * smoothstep(.80, .72, s) + .010 * smoothstep(.72, .55, s), tint=None, **o):
    """a whole hairdo as one solid sculpt, grooves running up to the whorl, pressed under every hat"""
    if o.get('closed', True):
        o = {**dict(root=.795, fade=(.79, .68), rows=6, crown=(1, .45)), **o}
    v, f, t, x, tip = mantle(HAIR_MOLD, lobes, .848, base, **o)
    f = orient(v, f)
    v, _ = press_points(v, v * 0)
    n = normals(v, f, weld=True)
    m = np.zeros(len(v)) if tint is None else tint(t, x, tip, v)
    return Part(name, 'head', 'hair', var, 'hair', v, f, n, 'hairTip', np.clip(m, 0, 1))


def cap_part(name, var, nape=0.47, tris=620, open_top=0.70, slot2='hairTip', t=0.018):
    """smooth layer under the locks"""
    f = lambda P: press_hair(hair_cap(P, t, nape, 0.222, open_top), P)
    return sculpt(name, 'head', 'hair', var, 'hair', f, *HEAD_BOX, tris, h=0.005, cut=inside_head, sym=True, slot2=slot2)


def applique(f, origin, d, poly, thick, rings=(0, .5, .8), seg=32, lift=0.0, edge=0.0, sink=0.003, center=(0, 0), up=(0, 0, 1), wrap=0.0):
    """a padded cloth piece (bib, pocket, flap, egg white) with an exact outline, laid on any formula.
    poly is drawn in the plane facing `d`; edges are rolled down into the surface.
    wrap = radius: poly is wrapped around the body like a label instead (u = arc length, v = height)."""
    p0, n0 = on_surface(f, origin, d)
    B = basis(n0, up)
    center = np.asarray(center, float)
    edge = edge or thick * 0.8

    def lay(uv):
        if wrap:
            t = uv[:, 0] / wrap
            o = np.stack([np.sin(t) * .5, -np.cos(t) * .5, origin[2] + uv[:, 1]], 1)
            q = sdf.march(f, o, -o * [1, 1, 0], 0.5)
        else:
            o = p0 + uv @ B[:, :2].T + n0 * 0.10
            q = sdf.march(f, o, np.repeat(-n0[None], len(uv), 0), 0.25)
        return q, unit(sdf.grad(f, q, 0.004))
    # rays through the outline's own corners, so round corners stay round; long edges are split
    q = np.asarray(poly, float)
    L = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1)
    step = L.sum() / seg
    q = np.vstack([q[i] + (np.roll(q, -1, 0)[i] - q[i]) * t for i in range(len(q)) for t in np.arange(max(1, round(L[i] / step))) / max(1, round(L[i] / step))]) - center
    a = np.sort(np.arctan2(q[:, 1], q[:, 0]) % math.tau)
    a = a[np.r_[True, np.diff(a) > 1e-3]]
    seg = len(a)
    D = np.stack([np.cos(a), np.sin(a)], 1)
    rad = ray_poly(center, np.asarray(poly, float), D)
    rows, mix, soft = [], [], []
    for r in rings:
        q, m = lay(center + D * (np.maximum(rad - edge, 0.0005) * r)[:, None])
        rows.append(q + m * (lift + thick)); mix.append(np.full(seg, r)); soft.append(m)
    O = D @ B[:, :2].T
    flat = len(rings)
    for t in (0.0, 0.6, 1.3):
        q, m = lay(center + D * (np.maximum(rad - edge * (1 - math.sin(t)), 0.0005))[:, None])
        rows.append(q + m * (lift + thick - min(thick, edge) * (1 - math.cos(t)))); mix.append(np.full(seg, 1.0))
    q, m = lay(center + D * rad[:, None])
    rows.append(q + m * (lift - sink)); mix.append(np.full(seg, 1.0))
    v, f_, n = grid(np.stack(rows, 1), True, False)
    if n[1] @ n0 < 0:
        f_, n = f_[:, ::-1], -n
    n = n.reshape(seg, len(rows), 3)
    n[:, :flat] = np.stack(soft, 1)                                          # the padded face follows the body exactly
    return v, f_, n.reshape(-1, 3), np.stack(mix, 1).ravel()


def rounded(poly, r, n=6):
    """polygon with round corners"""
    poly = np.asarray(poly, float)
    out = []
    for i in range(len(poly)):
        a, b, c = poly[i - 1], poly[i], poly[(i + 1) % len(poly)]
        u, w = unit(a - b), unit(c - b)
        rr = min(r, np.linalg.norm(a - b) * .49, np.linalg.norm(c - b) * .49)
        p, q = b + u * rr, b + w * rr
        for t in np.linspace(0, 1, n):
            out.append((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q)
    return np.array(out)


def shirt_mesh(name, var, slot, f, z0, z1, seg=36, rows=9, slot2='', mix=None, squash=0.86):
    """body-shaped garment as an even grid between two heights"""
    A = np.arange(seg) / seg * math.tau
    Z = z1 + (z0 - z1) * np.linspace(0, 1, rows)
    o = np.stack([np.tile(np.sin(A)[:, None], rows) * 0.6, np.tile(-np.cos(A)[:, None], rows) * 0.6, np.tile(Z, (seg, 1))], -1).reshape(-1, 3)
    d = o * [-1, -1, 0]
    p = sdf.march(f, o, d, 0.6)
    n = unit(sdf.grad(f, p, 0.003))
    v, fa, m = grid(p.reshape(seg, rows, 3), True, False)
    if (m * n).sum() < 0:
        fa = fa[:, ::-1]
    pt = Part(name, 'body', 'outfit', var, slot, v, fa, n, slot2, None if mix is None else mix(v, n))
    return pt


def boot(hip):
    c = V(hip[0], -0.018, 0.044)

    def f(P):
        d = sdf.ellipsoid(P, c, (0.054, 0.076, 0.046))
        d = smin(d, sdf.capsule(P, (hip[0], .008, .05), (hip[0], .004, .086), .045, .043), .03)
        return smax(d, 0.004 - P[:, 2], 0.012)
    return f


def ring(c, Rf, rad, tube, seg=20, cseg=8, flat=1.0, squash=1.0, span=0):
    a = np.arange(seg) / seg * math.tau
    d = np.stack([np.cos(a), np.sin(a) * squash, a * 0], 1) @ np.asarray(Rf).T
    return sweep(np.asarray(c) + d * rad, d, tube, tube * flat, cseg, closed=True, span=span)


def bow(name, var, slot, f, z, size=1.0, tris=420, slot2='', tails=0.062):
    """tied bow on the back"""
    bc, bn = on_surface(f, (0, 1, z), (0, -1, 0))
    B, s_ = basis(bn), size
    g = lambda P: sdf.union(
        [sdf.ellipsoid(P, bc + bn * .012 * s_, (.014 * s_, .015 * s_, .013 * s_), B)]
        + [sdf.ellipsoid(P, bc + B @ V(s * .036, .006, .012) * s_, (.032 * s_, .022 * s_, .014 * s_), B @ sdf.rot((0, 0, 1), s * .25)) for s in (1, -1)]
        + [sdf.capsule(P, bc + B @ V(s * .010, -.010, .008) * s_, bc + B @ V(s * .030, -tails, .012) * s_, .008 * s_, .0125 * s_) for s in (1, -1)], .009)
    return sculpt(name, 'body', 'outfit', var, slot, g, bc - .10 * s_, bc + .10 * s_, tris, h=0.003, cut=lambda P: f(P) < -.005, sym=True, slot2=slot2)


def tee(k, slot='outfit', cuff='apron', puff=1.0, length=0.104, seg=18):
    """round puff sleeve + cuff ring on both arms"""
    Rs, S = sleeve_frame(), V(*SHOULDER)

    def prof(a):
        g = math.cos(a * 6)
        return curve([(0, -.030), (.030 * puff, -.022), (.050 * puff, .006), (.060 * puff, .040), (.054 * puff + .001 * g, .072), (.042 + .002 * g, .094), (.034, length)], 7)
    v, f, n, _ = revolve(lambda a: np.vstack([prof(a), [(.016, length + .003)]]), seg, S, Rs @ np.diag([1, -1, 1]))      # closed around the wrist
    out = both(Part(f'outfit_{k}_sleeve_armL', 'armL', 'outfit', k, slot, v, f, n), '')
    v, f, n = ring(S + ARM_DIR * (length + .002), Rs, .0325, .0105, 14, 5, span=152)
    return out + both(Part(f'outfit_{k}_cuff_armL', 'armL', 'outfit', k, cuff, v, f, n), '')


def sneaker(hip):
    """shoe for trouser wearers: lower and longer, so a round toe shows in front of the cuff"""
    def f(P):
        d = sdf.ellipsoid(P, (hip[0], -.030, .034), (.0545, .084, .042))
        d = smin(d, sdf.capsule(P, (hip[0], .010, .05), (hip[0], .006, .086), .043, .040), .03)
        return smax(d, .004 - P[:, 2], .012)
    return f


def shoe_mesh(f, axis=(HIP[0], -.004), seg=18, sole=.0155):
    """round shoe on a flat sole. The colour change is a real edge at the welt, not a fade"""
    a = np.arange(seg) / seg * math.tau
    D = np.stack([np.sin(a), -np.cos(a)], 1)
    A = np.array([axis[0], axis[1], 0])

    def rad(z):
        o = np.concatenate([D * .16, np.full((seg, 1), z)], 1) + [A[0], A[1], 0]
        p = sdf.march(f, o, -np.concatenate([D, np.zeros((seg, 1))], 1), .158)
        return np.linalg.norm((p - A)[:, :2], axis=1)
    foot = rad(.026)
    rows = [(foot - .010, 0, 1), (foot - .001, .0035, 1), (foot + .0015, .010, 1), (foot + .0005, sole, 1), (foot - .0020, sole + .0006, 1), (foot - .0024, sole + .0008, 0)]
    rows += [(rad(z), z, 0) for z in (.034, .056, .074, .090)]
    G = np.stack([np.concatenate([D * np.asarray(r)[:, None], np.full((seg, 1), z)], 1) + A for r, z, _ in rows], 1)
    v, fa, n = grid(G, True, False)
    q = v - v.mean(0)
    if np.einsum('ij,ij->', q[fa[:, 0]], np.cross(q[fa[:, 1]], q[fa[:, 2]])) < 0:
        fa, n = fa[:, ::-1], -n
    fan = np.array([(0, ((i + 1) % seg) * len(rows), i * len(rows)) for i in range(1, seg - 1)])            # close the sole, facing down
    e = v[fan[0]]
    fa = np.vstack([fa, fan if np.cross(e[1] - e[0], e[2] - e[0])[2] < 0 else fan[:, ::-1]])
    return v, fa, unit(n), np.tile([r[2] for r in rows], seg).astype(float)


def feet(k, shoe='shoe', sole='sole', sock='sock', shape=None):
    """shoe, sock roll and leg on both legs"""
    v, f, n, m = shoe_mesh(shape or boot(HIP))
    b = Part(f'outfit_{k}_shoe_legL', 'legL', 'outfit', k, shoe, v, f, n, sole, m)
    # the sock roll grows out of the shoe's own mouth, so its lower lip is one clean line all the way round
    rows = len(v) // 18
    top, A = v[rows - 1::rows], V(HIP[0], -.004, 0)
    r = np.linalg.norm((top - A)[:, :2], axis=1)
    u = np.concatenate([(top - A)[:, :2] / r[:, None], np.zeros((18, 1))], 1)
    v, f, n = grid(np.stack([A + u * (r + dr)[:, None] + V(0, 0, z) for dr, z in ((-.005, .0875), (.0035, .0890), (.0058, .0945), (.0030, .1005), (-.0040, .1025))] + [V(HIP[0], 0, .1000) + u * .0310], 1), True, False)
    q = v - v.mean(0)
    if (n * (q * [1, 1, 0])).sum() < 0:
        f, n = f[:, ::-1], -n
    c = Part(f'outfit_{k}_sock_legL', 'legL', 'outfit', k, sock, v, f, n)
    v, f, n = sweep([(HIP[0], 0, .080), (HIP[0], 0, .145)], [(0, -1, 0)] * 2, .034, .034, 10)
    l = Part(f'outfit_{k}_leg_legL', 'legL', 'outfit', k, sock, v, f, n)
    return sum([both(x, '', 'legL', 'legR') for x in (b, c, l)], [])


def skirt_mesh(name, var, slot, body, zs, seg=45, slot2='', mix=None, hem=.006):
    """garment around the body between given heights, rolled hem, closed underneath by a petticoat the legs come through"""
    zs = np.asarray(zs, float)

    def prof(a):
        o = np.stack([zs * 0 + math.sin(a), zs * 0 - math.cos(a), zs], 1) * [.6, .6, 1]
        p = sdf.march(body, o, -o * [1, 1, 0], 0.6)
        r = np.hypot(p[:, 0], p[:, 1])
        return np.vstack([np.stack([r, zs], 1), [(r[-1] - hem * .35, zs[-1] - hem * .8), (r[-1] - hem * 1.3, zs[-1] - hem * .7), (r[-1] - hem * 2, zs[-1] + .022), (0, zs[-1] + .030)]])
    v, f, n, (a, row) = revolve(prof, seg)
    return Part(name, 'body', 'outfit', var, slot, v, f, n, slot2, None if mix is None else mix(v, row))


def trousers(k, body, waist, slot='pants', cuff='pantsDark', shoe='shoe', sole='sole', end=.066, seg=16, low=.112):
    """baggy trousers: a round seat on the body whose clean hem overlaps the legs, one barrel per leg that swings with the leg,
    rolled cuffs resting on the shoes"""
    zs = np.array([waist + .01, .190, .168, .148, .130, .118])

    def seat(a):
        d = V(math.sin(a), -math.cos(a), 0)
        p = sdf.march(body, np.stack([zs * 0 + d[0] * .6, zs * 0 + d[1] * .6, zs], 1), np.repeat(-d[None], len(zs), 0), .6)
        r = np.hypot(p[:, 0], p[:, 1]) - .002
        rb = (abs(d[0] / .1345) ** 2.6 + abs(d[1] / .0980) ** 2.6) ** (-1 / 2.6)              # just outside both legs
        r = r + (np.minimum(rb, r[-1]) - r) * smoothstep(.178, .116, zs)
        e = r[-1]
        return np.vstack([np.stack([r, zs], 1), [(e - .004, low), (e - .013, low - .001), (e - .022, low + .010), (0, low + .014)]])
    v, f, n, _ = revolve(seat, 28)
    out = [Part(f'outfit_{k}_seat', 'body', 'outfit', k, slot, v, f, n)]
    H = V(HIP[0], .002, 0)
    v, f, n, _ = revolve(lambda a: curve([(0, .160), (.030, .155), (.048, .138), (.0560, .116), (.0600, .094), (.0565, end + .004)], 7), seg, H, squash=1.34)
    b = Part(f'outfit_{k}_trouser_legL', 'legL', 'outfit', k, slot, v, f, n)
    v, f, n = ring(H + V(0, 0, end + .005), np.eye(3), .0550, .0125, seg, 6, flat=1.05, squash=1.30)
    c = Part(f'outfit_{k}_turnup_legL', 'legL', 'outfit', k, cuff, v, f, n)
    v, f, n, m = shoe_mesh(sneaker(HIP), (HIP[0], -.014))
    s = Part(f'outfit_{k}_shoe_legL', 'legL', 'outfit', k, shoe, v, f, n, sole, m)
    return out + sum([both(x, '', 'legL', 'legR') for x in (b, c, s)], [])


def belt(name, var, slot, body, z, w=.011, t=.006, seg=30, full=False):
    a = np.arange(seg) / seg * math.tau
    o = np.stack([np.sin(a) * .6, -np.cos(a) * .6, a * 0 + z], 1)
    p = sdf.march(body, o, -o * [1, 1, 0], 0.6)
    g = unit(sdf.grad(body, p, .003))
    v, f, n = sweep(p - g * .001, g, w, t * 1.3, 5 if full else 4, closed=True, span=0 if full else 96)
    return Part(name, 'body', 'outfit', var, slot, v, f, n)


def revolved(profile, O, R, close=(0, -.02), k=48):
    """formula of a surface of revolution, for seating small things on it"""
    c = curve(profile, k)
    poly = np.vstack([c, [close]])

    def f(P):
        q = sdf.to_local(P, O, R)
        return sdf.poly2d(np.stack([np.hypot(q[:, 0], q[:, 1]), q[:, 2]], 1), poly)
    return f


def waffle(surf, N, M, ridge=.19, h=.0035):
    """wafer pattern: raised diamond ridges laid out along the pattern itself. surf(u, t) -> points, normals; u wraps.
    Each diamond is a sunken panel with four slopes. Returns verts, faces, normals, recess (0 ridge, 1 hollow)."""
    r = ridge
    cell = [(0, 0), (0, 1), (1, 1), (1, 0), (r, r), (r, 1 - r), (1 - r, 1 - r), (1 - r, r)]
    tri = [(4, 5, 6), (4, 6, 7)] + [t for i in range(4) for t in ((i, (i + 1) % 4, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, 4 + i))]
    V_, F_, H = [], [], []
    for j in range(N):
        for k in range(-1, 2 * M + 1):
            b0 = len(V_)
            for x, y in cell:
                a, b = j + k + x, j + y
                V_.append(((a + b) / (2 * N), min(max((a - b) / (2 * M), 0), 1)))
                H.append(0.0 if x in (0, 1) else 1.0)
            F_ += [(b0 + p, b0 + q, b0 + s_) for p, q, s_ in tri]
    uv, H, F_ = np.array(V_), np.array(H), np.array(F_)
    t = uv[F_, 1]
    F_ = F_[~((t == 0).all(1) | (t == 1).all(1))]                             # nothing left of these after trimming
    p, n = surf(uv[:, 0], uv[:, 1])
    v = p + n * (h * (1 - H))[:, None]
    _, first, ids = np.unique(np.round(v, 6), axis=0, return_index=True, return_inverse=True)
    f = ids.ravel()[F_]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    v, n0, H = v[first], n[first], H[first]
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    keep = np.linalg.norm(fn, axis=1) > 1e-8
    f, fn = f[keep], fn[keep]
    bad = (fn * n0[f].sum(1)).sum(1) < 0
    f[bad] = f[bad][:, ::-1]
    return v, f, unit(normals(v, f) * .8 + n0 * .2), H


def soft_serve(top, bottom, r0, tube, turns=3.0, s=1, per=11, seg=7):
    """a soft-serve swirl hanging from `top`: one fat rope winding down to a curled tip, solid all round. Returns v, f, n, t"""
    n = int(turns * per) + 1
    t = np.linspace(0, 1, n)
    top, bottom = np.asarray(top, float), np.asarray(bottom, float)
    ax = unit(bottom - top)
    B = basis(ax, (0, 1, 0))
    a = s * math.tau * turns * t + .5
    d = np.cos(a)[:, None] * B[:, 0] + np.sin(a)[:, None] * B[:, 1]
    env = np.sin(np.pi * np.clip(.30 + .70 * t, 0, 1)) ** .8                        # plump at the top, a point at the end
    pts = top + ax * (t * np.linalg.norm(bottom - top))[:, None] + d * (r0 * env)[:, None]
    w = np.maximum(tube * (.35 + .65 * env), .004)
    v, f, nn = sweep(pts, unit(d + ax * .1), w, w, seg)
    return v, f, nn, np.r_[np.repeat(t, seg), 0, 1]


def petticoat(name, var, slot, body, z, seg=22, up=.026):
    """closes a skirt from below"""
    a = np.arange(seg) / seg * math.tau
    o = np.stack([np.sin(a) * .6, -np.cos(a) * .6, a * 0 + z], 1)
    p = sdf.march(body, o, -o * [1, 1, 0], .6)
    v = np.vstack([p - unit(p * [1, 1, 0]) * .002, [(0, 0, z + up)]])
    f = np.array([(seg, i, (i + 1) % seg) for i in range(seg)])
    if np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])[2] > 0:
        f = f[:, ::-1]
    return Part(name, 'body', 'outfit', var, slot, v, f, normals(v, f))
