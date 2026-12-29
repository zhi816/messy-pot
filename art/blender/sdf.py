"""Signed-distance sculpting: build rounded vinyl-toy volumes as formulas, then turn them into clean meshes.

Why not metaballs: a formula can be carved, pressed and offset exactly, so a hat's inside is the hair's
outside plus a gap (nothing can poke through) and normals come from the formula, not from the triangles.
Everything takes an (N,3) float array and returns N distances (negative = inside). Z up, faces look at -Y.
"""
import numpy as np

F = np.float32


def V(*a):
    return np.array(a, dtype=np.float64)


def unit(v):
    v = np.asarray(v, dtype=np.float64)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ combine
def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * h * k / 6


def smax(a, b, k):
    return -smin(-a, -b, k)


def union(ds, k):
    out = ds[0]
    for d in ds[1:]:
        out = smin(out, d, k)
    return out


# ------------------------------------------------------------------ shapes
def rot(axis, ang):
    axis = unit(axis)
    x, y, z = axis
    c, s = np.cos(ang), np.sin(ang)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def to_local(P, c, R=None):
    """R columns = local axes in world"""
    q = P - np.asarray(c)
    return q if R is None else q @ np.asarray(R)


def ellipsoid(P, c, r, R=None):
    q = to_local(P, c, R)
    r = np.asarray(r, dtype=np.float64)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def sphere(P, c, r):
    return np.linalg.norm(P - np.asarray(c), axis=-1) - r


def capsule(P, a, b, ra, rb=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    rb = ra if rb is None else rb
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * ab, axis=-1) - (ra + (rb - ra) * t)


def rbox(P, c, half, r, R=None):
    q = np.abs(to_local(P, c, R)) - (np.asarray(half) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0) - r


def torus(P, c, Rr, r, R=None, squash=(1, 1)):
    q = to_local(P, c, R)
    d = np.hypot(q[:, 0] / squash[0], q[:, 1] / squash[1]) - Rr
    return np.hypot(d, q[:, 2]) - r


def bezier(pts, n=24):
    """smooth curve through the control points (Catmull-Rom, centripetal enough for short locks)"""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    segs = len(p) - 3
    t = np.linspace(0, segs, n)
    for s in t:
        i = min(int(s), segs - 1)
        u = s - i
        a, b, c, d = p[i:i + 4]
        out.append(0.5 * ((2 * b) + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3))
    return np.array(out)


def sample(vals, n):
    vals = np.asarray(vals, float)
    return np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(vals)), vals)


def sample_smooth(vals, n):
    v = np.asarray(vals, float)
    return bezier(np.stack([v, v * 0], 1), n)[:, 0]


def lock(P, pts, width, thick, normals, n=26, reach=0.06):
    """a chunky sculpted strand: a swept flattened oval. width/thick are half sizes along the curve,
    normals = outward direction of the head at each control point (keeps the strand lying flat)."""
    c = bezier(pts, n)
    w, h = sample_smooth(width, n), sample_smooth(thick, n)
    N = unit(bezier(normals, n))
    T = unit(np.gradient(c, axis=0))
    N = unit(N - (N * T).sum(1, keepdims=True) * T)
    B = np.cross(T, N)
    out = np.full(len(P), 9.0)
    lo, hi = c.min(0) - w.max() - reach, c.max(0) + w.max() + reach
    m = np.where(((P > lo) & (P < hi)).all(1))[0]
    if len(m) == 0:
        return out
    Q = P[m]
    best = np.full(len(Q), 9.0)
    # distance to each segment, measured with the oval cross-section of that place
    for i in range(n - 1):
        a, b = c[i], c[i + 1]
        ab = b - a
        L2 = ab @ ab
        t = np.clip(((Q - a) @ ab) / L2, 0, 1)
        q = Q - a - t[:, None] * ab
        wi, hi_ = w[i] + (w[i + 1] - w[i]) * t, h[i] + (h[i + 1] - h[i]) * t
        Ni, Bi, Ti = N[i], B[i], T[i]
        x, y, z = q @ Bi, q @ Ni, q @ Ti
        mr = np.minimum(wi, hi_)
        k0 = np.sqrt((x / wi) ** 2 + (y / hi_) ** 2 + (z / mr) ** 2)
        k1 = np.sqrt((x / wi ** 2) ** 2 + (y / hi_ ** 2) ** 2 + (z / mr ** 2) ** 2)
        best = np.minimum(best, k0 * (k0 - 1) / np.maximum(k1, 1e-6))
    out[m] = best
    return out


def poly2d(uv, poly):
    """signed distance to a closed 2D polygon"""
    a = poly
    b = np.roll(poly, -1, axis=0)
    d = np.full(len(uv), 1e9)
    inside = np.zeros(len(uv), bool)
    for p, q in zip(a, b):
        e, w = q - p, uv - p
        t = np.clip((w @ e) / max(e @ e, 1e-12), 0, 1)
        d = np.minimum(d, ((w - t[:, None] * e) ** 2).sum(1))
        c = (p[1] > uv[:, 1]) != (q[1] > uv[:, 1])
        with np.errstate(divide='ignore', invalid='ignore'):
            xi = (q[0] - p[0]) * (uv[:, 1] - p[1]) / (q[1] - p[1] if q[1] != p[1] else 1e-12) + p[0]
        inside ^= c & (uv[:, 0] < xi)
    return np.sqrt(d) * np.where(inside, -1, 1)


def polyline_dist(x, y, px, py, r):
    """distance in a half plane to a polyline whose points may differ per sample.
    px,py: (N,K) or (K,), r: (N,K) or (K,) half thickness along it. Round ends."""
    K = px.shape[-1]
    best = np.full(len(x), 1e9)
    g = lambda a, i: a[:, i] if a.ndim == 2 else a[i]
    for i in range(K - 1):
        ax, ay, bx, by = g(px, i), g(py, i), g(px, i + 1), g(py, i + 1)
        ex, ey = bx - ax, by - ay
        t = np.clip(((x - ax) * ex + (y - ay) * ey) / np.maximum(ex * ex + ey * ey, 1e-12), 0, 1)
        d = np.hypot(x - ax - t * ex, y - ay - t * ey) - (g(r, i) + (g(r, i + 1) - g(r, i)) * t)
        best = np.minimum(best, d)
    return best


# ------------------------------------------------------------------ evaluate, project, normals
def grad(f, P, e=6e-4):
    g = np.empty_like(P)
    for i in range(3):
        d = np.zeros(3)
        d[i] = e
        g[:, i] = f(P + d) - f(P - d)
    return g / (2 * e)


def project(f, P, it=4, limit=0.004):
    for _ in range(it):
        g = grad(f, P)
        L2 = np.maximum((g * g).sum(1), 1e-3)
        s = np.clip(f(P) / L2, -limit, limit)
        P = P - g * s[:, None]
    return P


def march(f, o, d, tmax=1.5, it=160):
    """first hit of rays o + t d with f (sphere tracing). Returns points."""
    o, d = np.atleast_2d(o).astype(float), unit(np.atleast_2d(d))
    t = np.zeros(len(o))
    for _ in range(it):
        t = np.minimum(t + f(o + t[:, None] * d) * 0.8, tmax)
    return o + t[:, None] * d


def mesh(f, lo, hi, h=0.0025, project_it=1):
    """naive surface nets on a sparse grid; vertices are then pulled exactly onto the surface.
    Returns (verts, quads)."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    B = 6                                         # fine cells per coarse block
    H = h * B
    nb = np.ceil((hi - lo) / H).astype(int) + 1
    n = nb * B + 1
    # coarse pass: block centres near the surface
    ax = [lo[i] + (np.arange(nb[i]) + 0.5) * H for i in range(3)]
    C = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
    d0 = f(C)
    near = np.abs(d0) < H * 1.25
    D = np.repeat(np.repeat(np.repeat(np.where(d0 < 0, -1, 1).reshape(nb).astype(F), B, 0), B, 1), B, 2)
    D = np.pad(D, ((0, 1),) * 3, mode='edge')
    ids = np.stack(np.unravel_index(np.where(near)[0], nb), -1)
    off = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing='ij'), -1).reshape(-1, 3)
    for s in range(0, len(ids), 2500):
        I = (ids[s:s + 2500, None, :] * B + off[None]).reshape(-1, 3)
        D[I[:, 0], I[:, 1], I[:, 2]] = f(lo + I * h)
    ins = D < 0
    # active cells
    cnt = np.zeros(tuple(np.array(D.shape) - 1), np.uint8)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                cnt += ins[i:D.shape[0] - 1 + i, j:D.shape[1] - 1 + j, k:D.shape[2] - 1 + k]
    act = (cnt > 0) & (cnt < 8)
    cells = np.stack(np.where(act), -1)
    vid = np.full(act.shape, -1, np.int32)
    vid[act] = np.arange(len(cells))
    # vertex = mean of the edge crossings
    acc, num = np.zeros((len(cells), 3)), np.zeros(len(cells))
    corner = lambda o: D[cells[:, 0] + o[0], cells[:, 1] + o[1], cells[:, 2] + o[2]].astype(float)
    for axis in range(3):
        for a in (0, 1):
            for b in (0, 1):
                o0 = [0, 0, 0]
                o0[(axis + 1) % 3], o0[(axis + 2) % 3] = a, b
                o1 = list(o0)
                o1[axis] = 1
                d0_, d1_ = corner(o0), corner(o1)
                m = (d0_ < 0) != (d1_ < 0)
                t = np.where(m, d0_ / np.where(m, d0_ - d1_, 1), 0)
                p = np.array(o0, float)[None] + t[:, None] * (np.array(o1) - np.array(o0))
                acc += np.where(m[:, None], p, 0)
                num += m
    verts = lo + (cells + acc / num[:, None]) * h
    quads = []
    for axis in range(3):
        u, w = (axis + 1) % 3, (axis + 2) % 3
        sl0, sl1 = [slice(None)] * 3, [slice(None)] * 3
        sl0[axis], sl1[axis] = slice(0, -1), slice(1, None)
        A, Bb = ins[tuple(sl0)], ins[tuple(sl1)]
        E = np.stack(np.where(A != Bb), -1)
        E = E[(E[:, u] > 0) & (E[:, w] > 0) & (E[:, u] < D.shape[u] - 1) & (E[:, w] < D.shape[w] - 1)]
        q = []
        for du, dw in ((1, 1), (0, 1), (0, 0), (1, 0)):
            c = E.copy()
            c[:, u] -= du
            c[:, w] -= dw
            q.append(vid[c[:, 0], c[:, 1], c[:, 2]])
        q = np.stack(q, -1)
        flip = ~A[E[:, 0], E[:, 1], E[:, 2]]
        q[flip] = q[flip][:, ::-1]
        quads.append(q)
    quads = np.concatenate(quads)
    quads = quads[(quads >= 0).all(1)]
    if project_it:
        verts = project(f, verts, project_it, h)
    return verts, quads
