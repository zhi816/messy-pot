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
    iris: float = 0.0385
    gaze: tuple = (0.017, 0.0)  # both eyes look the same way: +x = the viewer's right
    hl: tuple = ((-0.34, 0.38, 0.27), (0.36, -0.40, 0.115))   # highlights: x, y, radius in iris units
    ball: float = 0.135        # radius of the eyeball
    bulge: float = 0.0012      # how far its centre stands out of the skin
    lash_w: float = 0.0034     # half width at the thickest place
    flick: float = 0.011       # length of the outer lash tip
    flick_up: float = -0.12    # its angle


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
        self.c = self.o + self.N * (e.bulge - e.ball)

    def uv(self, P):
        q = P - self.o
        return np.stack([q @ self.X, q @ self.Y], 1), q @ self.N

    def on_ball(self, uv, lift=0.0):
        w = np.sqrt(np.maximum(self.e.ball ** 2 - (uv ** 2).sum(1), 1e-6))
        d = (uv[:, :1] * self.X + uv[:, 1:] * self.Y + w[:, None] * self.N) / self.e.ball
        return self.c + d * (self.e.ball + lift), d

    def on_skin(self, uv, f):
        o = self.o + uv[:, :1] * self.X + uv[:, 1:] * self.Y + self.N * 0.05
        p = sdf.march(f, o, np.repeat(-self.N[None], len(uv), 0), 0.2)
        return p, unit(sdf.grad(f, p, 0.002))


LID_R = 0.0042             # roundness of the lid edge


def eye_parts(e, var, f):
    """white, pupil, highlights, lash. f = head formula"""
    white, iris, hl, lash = [], [], [], []
    for s in (1, -1):
        fr = Frame(e, s)
        ol = outline(e, s, 72)
        top = ol[ol[:, 1] > e.tilt * ol[:, 0] * s + 0.004]

        def shade(uv, r):
            up = smoothstep(0.018, 0.001, np.linalg.norm(uv[:, None] - top[None], axis=2).min(1))
            return 0.80 * up + 0.30 * smoothstep(0.82, 1.0, r)
        v, fa, n, m = disc_patch((0, 0), lambda d: ray_poly(np.zeros(2), ol, d) + 0.0012, fr.on_ball, (0, .45, .74, .90, 1), 36, 0, shade)
        white.append(Part('w', 'eyes', 'eyes', var, 'white', v, fa, n, 'eyeShade', m))
        g = np.array(e.gaze)

        def glow(uv, r):
            low = smoothstep(-0.10, -0.95, (uv[:, 1] - g[1]) / e.iris)
            return low * smoothstep(0.40, 0.72, r) * (1 - 0.8 * smoothstep(0.88, 1.0, r))
        v, fa, n, m = disc_patch(g, lambda d: np.minimum(e.iris, ray_poly(g, ol, d) + 0.0012), fr.on_ball, (0, .45, .70, .88, 1), 44, 0.0006, glow)
        iris.append(Part('i', 'eyes', 'eyes', var, 'pupil', v, fa, n, 'iris', m))
        for hx, hy, hr in e.hl:
            c = g + np.array([hx, hy]) * e.iris
            v, fa, n, _ = disc_patch(c, lambda d: np.minimum(hr * e.iris, ray_poly(c, ol, d)), fr.on_ball, (0, 1), 28 if hr > .2 else 18, 0.0012)
            hl.append(Part('h', 'eyes', 'eyes', var, 'light', v, fa, n))
        # lash line: sits on the rolled lid edge from the inner corner over the top to a small tip past the outer corner
        o = outline(e, s, 200, 0.0010)
        a = np.arctan2(o[:, 1] - e.tilt * o[:, 0] * s, o[:, 0] * s)      # 0 = outer corner, pi = inner
        k = (a > 0.52) & (a < 2.75)
        arc = o[k][np.argsort(a[k])]
        tip = arc[0] + np.array([s * math.cos(e.flick_up), math.sin(e.flick_up)]) * e.flick
        path = np.vstack([tip, arc[::4]])
        path = sdf.bezier(path, 60)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        u = np.linspace(0, L[-1], 18)
        path = np.stack([np.interp(u, L, path[:, 0]), np.interp(u, L, path[:, 1])], 1)
        p, n = fr.on_skin(path, f)
        t = u / L[-1]
        w = e.lash_w * np.clip(np.sin(np.pi * np.clip(t * 0.86 + 0.07, 0, 1)) ** 0.75, 0.24, 1)
        sink = 0.0010 * smoothstep(0.0, 0.2, t) * smoothstep(1.02, 0.9, t)      # follow the roll of the lid
        v, fa, n = sweep(p - fr.N * sink[:, None], n, w, 0.0008 + 0.0012 * w / e.lash_w, 6)
        lash.append(Part('l', 'eyes', 'eyes', var, 'lash', v, fa, n))
    return [merge(f'eyes_{var}_white', white), merge(f'eyes_{var}_pupil', iris), merge(f'eyes_{var}_light', hl), merge(f'eyes_{var}_lash', lash)]


def head_sdf(e, more=None):
    frames = [Frame(e, s) for s in (1, -1)]
    outs = [outline(e, s, 48) for s in (1, -1)]

    def f(P):
        d = skull(P)
        A = P.copy()
        A[:, 0] = np.abs(A[:, 0])
        ear = sdf.ellipsoid(A, (0.272, 0.012, 0.548), (0.036, 0.046, 0.056), sdf.rot((0, 0, 1), -0.35))
        ear = smax(ear, -sdf.ellipsoid(A, (0.300, -0.022, 0.548), (0.022, 0.026, 0.034)), 0.012)
        d = smin(d, ear, 0.022)
        nose = sdf.ellipsoid(P, (0, -0.2445, 0.512), (0.0185, 0.0135, 0.0135))
        d = smin(d, nose, 0.024)
        d = smin(d, sdf.ellipsoid(A, (0.152, -0.150, 0.484), (0.064, 0.052, 0.050)), 0.06)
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


def open_eyes(p, e, f, seg=40):
    """cut the eye holes and stitch in lids whose edge follows the outline exactly"""
    for s in (1, -1):
        fr = Frame(e, s)

        def uv_of(v, fr=fr):
            uv, w = fr.uv(v)
            return uv, (np.abs(uv) < 0.11).all(1) & (w > -0.06) & (v[:, 1] < 0)
        rows, rn = [], []
        for g in (0.0085, 0.0058, LID_R):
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


def head_part(e, var, tris=2000, blush=None, more=None):
    f = head_sdf(e, more)
    spots = blush or [(0.172, 0.492, 0.052, 0.036, 0.62), (0.0, 0.5125, 0.027, 0.019, 0.5)]

    def mix(P, n):
        m = np.zeros(len(P))
        front = smoothstep(-0.02, -0.10, P[:, 1])
        for x, z, rx, rz, a in spots:
            q = np.abs(P[:, 0]) - x if x > 0 else P[:, 0]
            m = np.maximum(m, a * np.exp(-((q / rx) ** 2 + ((P[:, 2] - z) / rz) ** 2) * 1.1) * front)
        ear = np.exp(-(((np.abs(P[:, 0]) - 0.295) / 0.022) ** 2 + ((P[:, 1] + 0.02) / 0.03) ** 2 + ((P[:, 2] - 0.548) / 0.035) ** 2))
        return np.maximum(m, 0.5 * ear)

    face = lambda P: 0.45 + 0.3 * np.exp(-(((P[:, 0]) / .04) ** 2 + ((P[:, 2] - .505) / .035) ** 2)) * (P[:, 1] < -.1) + 0.25 * smoothstep(0.0, -0.12, P[:, 1]) * smoothstep(0.68, 0.62, P[:, 2]) * smoothstep(0.40, 0.45, P[:, 2])
    under_hair = lambda P: (P[:, 2] > 0.70 + 0.05 * (P[:, 1] < -0.1)) | ((P[:, 1] > 0.10) & (P[:, 2] > 0.50))
    p = sculpt('face_' + var, 'head', 'eyes', var, 'skin', f, (-0.33, -0.29, 0.35), (0.33, 0.28, 0.87), tris, h=0.003,
               cut=under_hair, sym=True, weight=face)
    p = open_eyes(p, e, f)
    p.slot2, p.mix = 'blush', np.clip(mix(p.v, p.n), 0, 1)
    p.n = soft_under(p.n)
    return p, f


def face_line(name, cat, var, slot, f, pts, w, t=0.0014, n=20, lift=0.0003):
    """a thin painted-and-raised line on the face (mouth, brows): pts are (x, z) seen from the front"""
    uv = sdf.bezier(pts, n)
    o = np.stack([uv[:, 0], uv[:, 0] * 0 - 0.5, uv[:, 1]], 1)
    p = sdf.march(f, o, np.repeat(V(0, 1, 0)[None], n, 0))
    nn = unit(sdf.grad(f, p, 0.004))
    v, fa, nr = sweep(p + nn * lift, nn, sdf.sample_smooth(w, n), t, 8)
    return Part(name, 'head', cat, var, slot, v, fa, nr)


def face_disc(name, cat, var, slot, f, center, radius_fn, rings=(0, .5, .85, 1), seg=32, lift=0.0006, slot2='', mix=None):
    """a flat painted shape on the face with an exact outline (open mouth, freckles)"""
    def place(uv, up):
        o = np.stack([uv[:, 0], uv[:, 0] * 0 - 0.5, uv[:, 1]], 1)
        p = sdf.march(f, o, np.repeat(V(0, 1, 0)[None], len(uv), 0))
        nn = unit(sdf.grad(f, p, 0.004))
        return p + nn * up, nn
    v, fa, n, m = disc_patch(center, radius_fn, place, rings, seg, lift, mix)
    return Part(name, 'head', cat, var, slot, v, fa, n, slot2, m)
