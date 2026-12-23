"""Faces: head skin with real eye openings, inset eyeballs, one lash line, airbrushed blush, tiny mouth.

Eye recipe (the part players look at): the skin has a hole along an exact outline. A ring of clean strips rolls the lid edge
inwards and is stitched into the head mesh; a slightly bulging ball sits a few millimetres inside; white / pupil / highlights are
separate discs on that ball. Every edge is geometry, so it stays sharp at any zoom, and the lid shades the top of the white.
"""
import math
from dataclasses import dataclass
import numpy as np
import sdf
from sdf import V, unit, smin, smax, smoothstep
from chef_common import *


@dataclass
class Eye:
    x: float = 0.109           # centre, sideways
    w: float = 0.061           # half width
    up: float = 0.051          # upper height
    dn: float = 0.044          # lower height
    nu: float = 2.35           # roundness of the upper / lower curve (2 = ellipse, higher = fuller)
    nd: float = 2.15
    tilt: float = 0.05         # + = outer corner up
    peak: float = -0.05        # where the lid is highest, - = towards the nose
    lid: float = 9.0           # half-closed lid: height at the middle
    lid_tilt: float = 0.0      # slope of that lid, - = outer end droops
    lid_arch: float = 0.0      # how much it arches
    iris: float = 0.0300       # half width of the coloured part
    iris_h: float = 1.24       # its height / width: upright ovals, never plain circles
    gaze: tuple = (0.017, 0.0)  # both eyes look the same way: +x = the viewer's right
    hl: tuple = ((-0.36, 0.30, 0.17),)     # one small highlight: x, y in iris units, radius in iris widths
    ball: float = 0.135        # radius of the eyeball before it is fitted to the face
    bulge: float = 0.0012
    lash_w: float = 0.0034     # half width at the thickest place
    flick: float = 0.019       # length of the outer lash tip
    flick_up: float = -0.42    # its angle


def outline(e, s, n=72, grow=0.0):
    """closed eye outline in the eye plane, counter-clockwise, s = +1/-1 side. u is world right, so the gaze never mirrors"""
    t = np.arange(n) / n * math.tau
    c, k = np.cos(t), np.sin(t)
    m = np.where(k >= 0, e.nu, e.nd)
    x = np.sign(c) * np.abs(c) ** (2 / m)
    y = np.sign(k) * np.abs(k) ** (2 / m)
    y = np.where(k >= 0, y * e.up, y * e.dn)
    o = x * e.w + e.peak * e.w * np.maximum(y, 0) / e.up
    y = y + e.tilt * o
    if e.lid < 1:
        y = smin(y, e.lid + e.lid_tilt * o - e.lid_arch * o * o, 0.016)
    p = np.stack([o * s, y], 1)
    if s < 0:
        p = p[::-1]
    # even spacing: corners of the superellipse would otherwise bunch up
    q = np.vstack([p, p[:1]])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    u = np.arange(n) / n * L[-1]
    p = np.stack([np.interp(u, L, q[:, 0]), np.interp(u, L, q[:, 1])], 1)
    if grow:
        d = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0))
        p = p + np.stack([d[:, 1], -d[:, 0]], 1) * grow
    return p


class Frame:
    """eye plane on the head: origin on the skin, X = right, Y = up, N = out"""
    def __init__(self, e, s):
        self.o = sdf.march(skull, V(s * e.x, -1, EYE_Z), V(0, 1, 0))[0]
        n = unit(sdf.grad(skull, self.o[None]))[0]
        self.N = unit(n * 0.62 + V(0, -1, 0) * 0.38)
        self.X = unit(V(1, 0, 0) - self.N * self.N[0])
        self.Y = np.cross(self.N, self.X)
        if self.Y[2] < 0:
            self.Y = -self.Y
        self.e, self.s = e, s
        self.fit(None)

    def fit(self, f):
        """turn and size the eyeball so its edge lies the same few millimetres inside the skin all the way round;
        a ball that merely faces forward stands proud at the outer corner and leaves a slit there"""
        self.b, self.k, self.R = np.zeros(2), self.e.bulge, self.e.ball
        if f is None:
            return self
        ol = outline(self.e, self.s, 24)
        q, _ = self.on_skin(ol, f)
        h = (q - self.o) @ self.N - LID_R - 0.0016                  # wanted depth under the lid edge
        A = np.stack([ol[:, 0], ol[:, 1], np.ones(24), -(ol ** 2).sum(1)], 1)
        (a, b, c, d), *_ = np.linalg.lstsq(A, h, rcond=None)         # height = a u + b v + c - d r^2, a flat piece of a ball
        d = max(d, 1.5)
        self.R = 1 / (2 * d)
        self.b = np.array([a, b]) * self.R
        self.k = c + (self.b ** 2).sum() * d
        return self

    def uv(self, P):
        q = P - self.o
        return np.stack([q @ self.X, q @ self.Y], 1), q @ self.N

    def on_ball(self, uv, lift=0.0):
        q = uv - self.b
        w = np.sqrt(np.maximum(self.R ** 2 - (q ** 2).sum(1), 1e-6))
        d = (q[:, :1] * self.X + q[:, 1:] * self.Y + w[:, None] * self.N) / self.R
        c = self.o + self.b[0] * self.X + self.b[1] * self.Y + self.N * (self.k - self.R)
        return c + d * (self.R + lift), d

    def on_skin(self, uv, f):
        o = self.o + uv[:, :1] * self.X + uv[:, 1:] * self.Y + self.N * 0.05
        p = sdf.march(f, o, np.repeat(-self.N[None], len(uv), 0), 0.2)
        return p, unit(sdf.grad(f, p, 0.002))


LID_R = 0.0042             # roundness of the lid edge


def eye_parts(e, var, f):
    """white, pupil, highlights, lash. f = head formula"""
    white, iris, hl, lash, lid = [], [], [], [], []
    for s in (1, -1):
        fr = Frame(e, s).fit(f)
        ol = outline(e, s, 72)
        top = ol[ol[:, 1] > e.tilt * ol[:, 0] * s + 0.004]

        def shade(uv, r):
            up = smoothstep(0.018, 0.001, np.linalg.norm(uv[:, None] - top[None], axis=2).min(1))
            return 0.80 * up + 0.30 * smoothstep(0.82, 1.0, r)
        v, fa, n, m = disc_patch((0, 0), lambda d: ray_poly(np.zeros(2), ol, d) + 0.0012, fr.on_ball, (0, .55, .84, 1), 36, 0, shade)
        white.append(Part('w', 'eyes', 'eyes', var, 'white', v, fa, n, 'eyeShade', m))
        # closed lid: skin behind the eyeball, seen while the eyes blink (the eye group is squashed in height). It lies as deep as
        # the squashed eyeball ever sinks, but keeps the ball's normals, so it is lit like a round eyelid and not like a hole
        deep = 0
        for q in (.1, .25, .4, .55, .7, .85):
            b = v * [1, 1, q] + V(0, 0, EYE_Z * (1 - q))
            deep = max(deep, -((b - fr.on_ball(fr.uv(b)[0])[0]) @ fr.N).min())
        u, fl, nl, ml = disc_patch((0, 0), lambda d: ray_poly(np.zeros(2), ol, d) + 0.0016, lambda uv, l: fr.on_ball(uv, -0.0017), (0, .5, .86, 1), 22, 0, lambda uv, r: r)
        lid.append(Part('d', 'head', 'eyes', var, 'skin', u - fr.N * ((deep + .0008) * smoothstep(1, .80, ml))[:, None], fl, nl, 'blush', .10 + .22 * smoothstep(0, .05, fr.uv(u)[0][:, 1])))
        g = np.array(e.gaze)

        def glow(uv, r):
            low = smoothstep(-0.05, -0.95, (uv[:, 1] - g[1]) / (e.iris * e.iris_h))
            return low * smoothstep(0.40, 0.72, r) * (1 - 0.75 * smoothstep(0.80, 1.0, r))
        v, fa, n, m = disc_patch(g, lambda d: np.minimum(1 / np.hypot(d[:, 0] / e.iris, d[:, 1] / (e.iris * e.iris_h)), ray_poly(g, ol, d) + 0.0012), fr.on_ball, (0, .45, .74, 1), 40, 0.0006, glow)
        iris.append(Part('i', 'eyes', 'eyes', var, 'pupil', v, fa, n, 'iris', m))
        for hx, hy, hr in e.hl:
            c = g + np.array([hx * e.iris, hy * e.iris * e.iris_h])
            v, fa, n, _ = disc_patch(c, lambda d: np.minimum(hr * e.iris / np.hypot(d[:, 0], d[:, 1] / 1.25), ray_poly(c, ol, d)), fr.on_ball, (0, 1), 18, 0.0012)
            hl.append(Part('h', 'eyes', 'eyes', var, 'light', v, fa, n))
        # lash line: sits on the rolled lid edge from the inner corner over the top to a small tip past the outer corner
        o = outline(e, s, 200, 0.0010)
        a = np.arctan2(o[:, 1] - e.tilt * o[:, 0] * s, o[:, 0] * s)      # 0 = outer corner, pi = inner
        k = (a > 0.80) & (a < 2.75)
        arc = o[k][np.argsort(a[k])]
        tip = arc[0] + np.array([s * math.cos(e.flick_up), math.sin(e.flick_up)]) * e.flick
        path = np.vstack([tip, arc[::5]])
        path = sdf.bezier(path, 60)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        u = np.linspace(0, L[-1], 16)
        path = np.stack([np.interp(u, L, path[:, 0]), np.interp(u, L, path[:, 1])], 1)
        p, n = fr.on_skin(path, f)
        t = u / L[-1]
        w = e.lash_w * np.clip(np.sin(np.pi * np.clip(t * 0.86 + 0.07, 0, 1)) ** 0.75, 0.24, 1)
        sink = 0.0010 * smoothstep(0.0, 0.2, t) * smoothstep(1.02, 0.9, t)      # follow the roll of the lid
        v, fa, n = sweep(p - fr.N * sink[:, None], n, w, 0.0008 + 0.0012 * w / e.lash_w, 5, span=112)
        lash.append(Part('l', 'eyes', 'eyes', var, 'lash', v, fa, n))
    return [merge(f'eyes_{var}_white', white), merge(f'eyes_{var}_pupil', iris), merge(f'eyes_{var}_light', hl), merge(f'eyes_{var}_lash', lash), merge(f'eyes_{var}_lid', lid)]


def head_sdf(e, more=None):
    frames = [Frame(e, s) for s in (1, -1)]
    outs = [outline(e, s, 48) for s in (1, -1)]

    def f(P):
        d = skull(P)
        A = P.copy()
        A[:, 0] = np.abs(A[:, 0])
        nose = sdf.ellipsoid(P, (0, -0.2445, 0.512), (0.0185, 0.0135, 0.0135))
        d = smin(d, nose, 0.024)
        d = smin(d, sdf.ellipsoid(A, (0.150, -0.148, 0.488), (0.066, 0.052, 0.054)), 0.085)
        if more:
            d = more(P, d)
        m = np.where((np.abs(d) < 0.012) & (P[:, 1] < -0.12) & (np.abs(P[:, 2] - EYE_Z) < 0.085))[0]
        for fr, ol in zip(frames, outs):       # soft swelling around the opening = eyelids
            if len(m) == 0:
                break
            uv, _ = fr.uv(P[m])
            o2 = sdf.poly2d(uv, ol)
            d[m] -= np.exp(-((o2 - 0.006) / 0.0085) ** 2) * 0.0018
        return d
    return f


def _loops(f):
    """boundary loops of a triangle mesh, each ordered"""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    have = set(map(tuple, e.tolist()))
    nxt = {a: b for a, b in have if (b, a) not in have}
    out = []
    while nxt:
        s = next(iter(nxt))
        loop = [s]
        while True:
            t = nxt.pop(loop[-1], None)
            if t is None or t == s:
                break
            loop.append(t)
        out.append(loop)
    return out


def _zip(uv, A, B):
    """triangles between two rings around the same centre, merged by angle (both counter-clockwise)"""
    ang = lambda L: np.unwrap(np.arctan2(uv[L][:, 1], uv[L][:, 0]))
    A = list(A)
    d = np.linalg.norm(uv[A] - uv[B[0]], axis=1)
    i0 = int(np.argmin(d))
    A = A[i0:] + A[:i0]
    ta, tb = ang(A + A[:1]), ang(list(B) + [B[0]])
    ta += round((tb[0] - ta[0]) / math.tau) * math.tau
    ta = np.maximum.accumulate(ta)
    a, b, f = 0, 0, []
    while a < len(A) or b < len(B):
        if b >= len(B) or (a < len(A) and ta[a + 1] + ta[a] < tb[b + 1] + tb[b]):
            f.append((A[a], A[(a + 1) % len(A)], B[b % len(B)])); a += 1
        else:
            f.append((A[a % len(A)], B[(b + 1) % len(B)], B[b])); b += 1
    return f


def stitch(p, uv_of, dist, margin, rows, rn, keep=None):
    """replace the zone dist(uv) < margin by clean rings. rows[0] is the outermost ring; rings run counter-clockwise in uv.
    Rows are welded to the decimated mesh, so there is no seam and no overlap."""
    v, n, t = p.v, p.n, p.f
    uv, near = uv_of(v)
    d = np.full(len(v), 1.0)
    d[near] = dist(uv[near])
    t2 = t[~(d[t] < margin).any(1)]
    used = np.unique(t2)
    remap = np.full(len(v), -1); remap[used] = np.arange(len(used))
    v, n, t = v[used], n[used], remap[t2]
    uv, near = uv_of(v)
    loops = [L for L in _loops(t) if near[L].all() and np.linalg.norm(uv[L].mean(0)) < 0.045]
    loop = max(loops, key=len)
    base, seg = len(v), len(rows[0])
    v, n = np.vstack([v] + rows), np.vstack([n] + rn)
    uv = uv_of(v)[0]
    q = np.roll(uv[loop], -1, 0)
    if (uv[loop][:, 0] * q[:, 1] - uv[loop][:, 1] * q[:, 0]).sum() < 0:
        loop = loop[::-1]
    fs = []
    for k in range(len(rows) - 1):
        a, c = base + k * seg, base + (k + 1) * seg
        for i in range(seg):
            j = (i + 1) % seg
            fs += [(a + i, a + j, c + j), (a + i, c + j, c + i)]
    fs = np.array(fs + _zip(uv, loop, list(range(base, base + seg))))
    fn = np.cross(v[fs[:, 1]] - v[fs[:, 0]], v[fs[:, 2]] - v[fs[:, 0]])
    fs = fs[np.linalg.norm(fn, axis=1) > 1e-12]
    fn = np.cross(v[fs[:, 1]] - v[fs[:, 0]], v[fs[:, 2]] - v[fs[:, 0]])
    bad = (fn * n[fs].sum(1)).sum(1) < 0
    fs[bad] = fs[bad][:, ::-1]
    return Part(p.name, p.group, p.cat, p.var, p.slot, v, np.vstack([t, fs]), n, p.slot2)


def open_eyes(p, e, f, seg=36):
    """cut the eye holes and stitch in lids whose edge follows the outline exactly"""
    for s in (1, -1):
        fr = Frame(e, s).fit(f)

        def uv_of(v, fr=fr):
            uv, w = fr.uv(v)
            return uv, (np.abs(uv) < 0.125).all(1) & (w > -0.07) & (v[:, 1] < 0)
        rows, rn = [], []
        for g in (0.0085, LID_R):
            q, m = fr.on_skin(outline(e, s, seg, g), f)
            rows.append(q); rn.append(m)
        edge = outline(e, s, seg, 0.0)
        t = unit(np.roll(edge, -1, 0) - np.roll(edge, 1, 0))
        O = t[:, 1:] * fr.X - t[:, :1] * fr.Y                              # outwards in the eye plane
        for a in (0.45, 0.95, 1.45):                                       # roll the edge inwards
            q, m = fr.on_skin(outline(e, s, seg, LID_R * (1 - math.sin(a))), f)
            rows.append(q - m * LID_R * (1 - math.cos(a)))
            rn.append(unit(m * math.cos(a) - O * math.sin(a)))
        b, bn = fr.on_ball(outline(e, s, seg, 0.0001), -0.0012)            # and down behind the eyeball
        rows.append(b); rn.append(unit(-O + bn * .1))
        ol = outline(e, s, 72)
        p = stitch(p, uv_of, lambda uv: sdf.poly2d(uv, ol), 0.0105, rows, rn)
    return p


def head_part(e, var, tris=1500, blush=None, more=None):
    f = head_sdf(e, more)
    spots = blush or [(0.172, 0.492, 0.052, 0.036, 0.62), (0.0, 0.5125, 0.027, 0.019, 0.5)]

    def mix(P, n):
        m = np.zeros(len(P))
        front = smoothstep(-0.02, -0.10, P[:, 1])
        for x, z, rx, rz, a in spots:
            q = np.abs(P[:, 0]) - x if x > 0 else P[:, 0]
            m = np.maximum(m, a * np.exp(-((q / rx) ** 2 + ((P[:, 2] - z) / rz) ** 2) * 1.1) * front)
        return m

    def face(P):
        """where the head keeps its triangles: chin and cheeks (silhouette), nose, a ring round each eye; little under the hair"""
        front = P[:, 1] < -.1
        r = np.hypot((np.abs(P[:, 0]) - e.x) / e.w, (P[:, 2] - EYE_Z) / .050)
        w = .22 + .16 * smoothstep(.47, .43, P[:, 2]) * smoothstep(.10, -.02, P[:, 1])
        w += .36 * np.exp(-((P[:, 0] / .04) ** 2 + ((P[:, 2] - .505) / .035) ** 2)) * front
        w += .20 * smoothstep(0, -.12, P[:, 1]) * smoothstep(.68, .62, P[:, 2]) * smoothstep(.40, .45, P[:, 2])
        w += .36 * np.exp(-((r - 1.35) / .22) ** 2) * front
        return np.where((r < .85) & front, .05, w)
    p = sculpt('face_' + var, 'head', 'eyes', var, 'skin', f, (-0.33, -0.29, 0.35), (0.33, 0.28, 0.87), tris, h=0.003,
               sym=True, weight=face)
    p = open_eyes(p, e, f)
    p.slot2, p.mix = 'blush', np.clip(mix(p.v, p.n), 0, 1)
    p.n = soft_under(p.n)
    return merge(p.name, [p] + [ear(var, s) for s in (1, -1)]), f


def ear(var, s, c=(.266, .006, .543), size=1.0):
    """a small round ear: one soft rolled rim round a shallow warm bowl, turned a little to the front"""
    n = unit(V(.86, -.50, .06))
    up = unit(V(0, .10, 1) - n * (n @ V(0, .10, 1)))
    R = np.stack([np.cross(-up, n), -up, n], 1)
    prof = np.array([(0, .0075), (.012, .0080), (.0205, .0125), (.0265, .0185), (.0325, .0170), (.0345, .0080), (.0310, -.008), (.0240, -.030)]) * size
    a = np.arange(14) / 14 * math.tau
    lobe = 1 + .10 * np.cos(a)                                                      # fuller at the top
    v = np.stack([np.stack([np.sin(a) * r * .86 * lobe, -np.cos(a) * r * 1.10 * lobe, a * 0 + h], 1) for r, h in prof], 1)
    m = np.tile([.75, .70, .42, .12, .10, .05, 0, 0], 14)
    K = len(prof)
    f = [(i * K + k, i * K + k + 1, (i + 1) % 14 * K + k + 1) for i in range(14) for k in range(K - 1)] + [(i * K + k, (i + 1) % 14 * K + k + 1, (i + 1) % 14 * K + k) for i in range(14) for k in range(1, K - 1)]
    v, f = (v.reshape(-1, 3) @ R.T + V(*c)) * [s, 1, 1], np.array(f)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if (fn * (v[f].mean(1) - V(c[0] * s, c[1], c[2]) + n * [s, 1, 1] * .02)).sum() < 0:
        f, fn = f[:, ::-1], -fn
    nr = np.zeros_like(v)
    for k in range(3):
        np.add.at(nr, f[:, k], fn)
    for i in range(0, len(v), K):
        nr[i] = n * [s, 1, 1]
    return Part('ear', 'head', 'eyes', var, 'skin', v, f, unit(nr), 'blush', m)


def on_mesh(p, v, lift):
    """seat small painted marks on the finished head mesh itself, so none of them dips under a flat triangle"""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(p.v.tolist(), p.f.tolist())
    out = v.copy()
    for i, q in enumerate(v):
        h = tree.ray_cast((q[0], q[1] - .05, q[2]), (0, 1, 0), .2)[0]
        if h is not None:
            out[i] = (q[0], h[1] - lift, q[2])
    return out


def face_line(name, cat, var, slot, f, pts, w, t=0.0014, n=13, lift=0.0003):
    """a thin painted-and-raised line on the face (mouth, brows): pts are (x, z) seen from the front"""
    uv = sdf.bezier(pts, n)
    o = np.stack([uv[:, 0], uv[:, 0] * 0 - 0.5, uv[:, 1]], 1)
    p = sdf.march(f, o, np.repeat(V(0, 1, 0)[None], n, 0))
    nn = unit(sdf.grad(f, p, 0.004))
    v, fa, nr = sweep(p + nn * lift, nn, sdf.sample_smooth(w, n), t, 5, span=100)
    return Part(name, 'head', cat, var, slot, v, fa, nr)


def brow(var, f, pts, w, t=.0030, slot='brow', sides=(1, -1), n=11):
    """padded eyebrows. pts = (x, z) from the inner end outwards on the chef's left; w = half widths along it"""
    out = []
    for s in sides:
        out.append(face_line('x', 'eyes', var, slot, f, [(s * x, z) for x, z in pts], w, t, n, .0004))
    return merge('brow_' + var, out)


def face_disc(name, cat, var, slot, f, center, radius_fn, rings=(0, .5, .85, 1), seg=32, lift=0.0006, slot2='', mix=None):
    """a flat painted shape on the face with an exact outline (open mouth, freckles)"""
    def place(uv, up):
        o = np.stack([uv[:, 0], uv[:, 0] * 0 - 0.5, uv[:, 1]], 1)
        p = sdf.march(f, o, np.repeat(V(0, 1, 0)[None], len(uv), 0))
        nn = unit(sdf.grad(f, p, 0.004))
        return p + nn * up, nn
    v, fa, n, m = disc_patch(center, radius_fn, place, rings, seg, lift, mix)
    return Part(name, 'head', cat, var, slot, v, fa, n, slot2, m)
