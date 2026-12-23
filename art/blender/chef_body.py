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
        d = sdf.ellipsoid(P, c, (0.027, 0.034, 0.041), R)
        th = sdf.capsule(P, c + X * 0.016 - ARM_DIR * 0.012, c + X * 0.041 + ARM_DIR * 0.006, 0.0135, 0.0115)
        d = smin(d, th, 0.014)
        return smin(d, sdf.capsule(P, WRIST - ARM_DIR * 0.03, c, 0.024), 0.02)
    p = sculpt('hand_armL', 'armL', 'base', 'base', 'skin', f, c - 0.09, c + 0.09, 300, h=0.003, slot2='blush',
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


def button(f, start, d, r, h, seg=14, ring=6):
    p, n = on_surface(f, start, d)
    return ball(p + n * h * 0.15, (r, r, h), seg, ring, basis(n))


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
    a = np.arange(seg) / seg * math.tau + 0.01
    D = np.stack([np.cos(a), np.sin(a)], 1)
    rad = ray_poly(center, np.asarray(poly, float), D)
    rows, mix = [], []
    for r in rings:
        q, m = lay(center + D * (np.maximum(rad - edge, 0.0005) * r)[:, None])
        rows.append(q + m * (lift + thick)); mix.append(np.full(seg, r))
    O = D @ B[:, :2].T
    for t in (0.0, 0.45, 0.95, 1.4):
        q, m = lay(center + D * (np.maximum(rad - edge * (1 - math.sin(t)), 0.0005))[:, None])
        rows.append(q + m * (lift + thick - min(thick, edge) * (1 - math.cos(t)))); mix.append(np.full(seg, 1.0))
    q, m = lay(center + D * rad[:, None])
    rows.append(q + m * (lift - sink)); mix.append(np.full(seg, 1.0))
    v, f_, n = grid(np.stack(rows, 1), True, False)
    if n[seg // 2 * len(rows) + 1] @ n0 < 0:
        f_, n = f_[:, ::-1], -n
    return v, f_, n, np.stack(mix, 1).ravel()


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


def ring(c, Rf, rad, tube, seg=20, cseg=8, flat=1.0, squash=1.0):
    a = np.arange(seg) / seg * math.tau
    d = np.stack([np.cos(a), np.sin(a) * squash, a * 0], 1) @ np.asarray(Rf).T
    return sweep(np.asarray(c) + d * rad, d, tube, tube * flat, cseg, closed=True)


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
        return curve([(0, -.030), (.030 * puff, -.022), (.050 * puff, .006), (.060 * puff, .040), (.054 * puff + .001 * g, .072), (.042 + .002 * g, .094), (.034, length)], 8)
    v, f, n, _ = revolve(prof, seg, S, Rs @ np.diag([1, -1, 1]))
    out = both(Part(f'outfit_{k}_sleeve_armL', 'armL', 'outfit', k, slot, v, f, n), '')
    v, f, n = ring(S + ARM_DIR * (length + .002), Rs, .0325, .0105, 16, 6)
    return out + both(Part(f'outfit_{k}_cuff_armL', 'armL', 'outfit', k, cuff, v, f, n), '')


def feet(k, shoe='shoe', sole='sole', sock='sock', shape=None, tris=340, mix=None):
    """shoe, sock roll and leg on both legs"""
    b = sculpt(f'outfit_{k}_shoe_legL', 'legL', 'outfit', k, shoe, shape or boot(HIP), (-.02, -.13, -.02), (.16, .1, .16), tris, h=0.0035, slot2=sole,
               mix=mix or (lambda P, n: 0.8 * smoothstep(.020, .010, P[:, 2])))
    v, f, n = ring((HIP[0], .004, .088), np.eye(3), .036, .0125, 16, 6)
    c = Part(f'outfit_{k}_sock_legL', 'legL', 'outfit', k, sock, v, f, n)
    v, f, n = sweep([(HIP[0], 0, .080), (HIP[0], 0, .145)], [(0, -1, 0)] * 2, .034, .034, 10)
    l = Part(f'outfit_{k}_leg_legL', 'legL', 'outfit', k, sock, v, f, n)
    return sum([both(x, '', 'legL', 'legR') for x in (b, c, l)], [])


def skirt_mesh(name, var, slot, body, zs, seg=45, slot2='', mix=None, hem=.006):
    """garment around the body between given heights with a rolled hem and a short inside, open on top"""
    zs = np.asarray(zs, float)

    def prof(a):
        o = np.stack([zs * 0 + math.sin(a), zs * 0 - math.cos(a), zs], 1) * [.6, .6, 1]
        p = sdf.march(body, o, -o * [1, 1, 0], 0.6)
        r = np.hypot(p[:, 0], p[:, 1])
        return np.vstack([np.stack([r, zs], 1), [(r[-1] - hem * .35, zs[-1] - hem * .8), (r[-1] - hem * 1.3, zs[-1] - hem * .7), (r[-1] - hem * 2, zs[-1] + .03)]])
    v, f, n, (a, row) = revolve(prof, seg)
    return Part(name, 'body', 'outfit', var, slot, v, f, n, slot2, None if mix is None else mix(v, row))


def belt(name, var, slot, body, z, w=.011, t=.006, seg=30):
    a = np.arange(seg) / seg * math.tau
    o = np.stack([np.sin(a) * .6, -np.cos(a) * .6, a * 0 + z], 1)
    p = sdf.march(body, o, -o * [1, 1, 0], 0.6)
    g = unit(sdf.grad(body, p, .003))
    v, f, n = sweep(p + g * .001, g, w, t, 6, closed=True)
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
    Returns verts, faces, normals, recess (0 ridge, 1 hollow)."""
    fr = [0, ridge, 1 - ridge, 1]
    V_, F_, H = [], [], []
    for j in range(N):
        for k in range(-1, 2 * M + 1):
            b0 = len(V_)
            for x in fr:
                for y in fr:
                    a, b = j + k + x, j + y
                    t = (a - b) / (2 * M)
                    V_.append(((a + b) / (2 * N), min(max(t, 0), 1)))
                    H.append(0.0 if x in (0, 1) or y in (0, 1) else 1.0)
            for x in range(3):
                for y in range(3):
                    p, q, r, s_ = b0 + x * 4 + y, b0 + x * 4 + y + 1, b0 + x * 4 + y + 5, b0 + x * 4 + y + 4
                    F_ += [(p, q, r), (p, r, s_)] if x == y else [(p, q, s_), (q, r, s_)]
    uv, H, F_ = np.array(V_), np.array(H), np.array(F_)
    p, n = surf(uv[:, 0], uv[:, 1])
    v = p + n * (h * (1 - H))[:, None]
    _, first, ids = np.unique(np.round(v, 6), axis=0, return_index=True, return_inverse=True)
    f = ids.ravel()[F_]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    v, n0, H = v[first], n[first], H[first]
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    keep = np.linalg.norm(fn, axis=1) > 1e-9
    f, fn = f[keep], fn[keep]
    bad = (fn * n0[f].sum(1)).sum(1) < 0
    f[bad] = f[bad][:, ::-1]
    return v, f, unit(normals(v, f) * .8 + n0 * .2), H


def soft_swirl(name, var, slot, top, bottom, r0, tube, turns=3.1, slot2='', s=1, per=13, seg=5, mix=None):
    """a soft-serve swirl hanging from `top`: one fat ribbon winding down to a curled tip"""
    n = int(turns * per)
    t = np.linspace(0, 1, n + 1)
    top, bottom = np.asarray(top, float), np.asarray(bottom, float)
    ax = unit(bottom - top)
    B = basis(ax, (0, 1, 0))
    a = s * math.tau * turns * t + .5
    d = np.cos(a)[:, None] * B[:, 0] + np.sin(a)[:, None] * B[:, 1]
    e = t ** 1.0 * np.linalg.norm(bottom - top)
    rad = r0 * (1 - t) ** .75
    pts = top + ax * e[:, None] + d * rad[:, None]
    nrm = unit(d + ax * (.15 + .9 * t ** 3)[:, None])
    w = tube * (1 - .50 * t)
    v, f, nn, L = lock_mesh(pts, nrm, w, w * 1.0, rows=n + 5, seg=seg, spread=100)
    return Part(name, 'head', 'hair', var, slot, v, f, nn, slot2, None if mix is None else mix(L, v))
