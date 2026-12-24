"""Head kit for the dolls: small bun-shaped face, printed eyes, one thick smooth shell of hair, headwear that lies on that shell.

Every hairdo shares the same dome (`dome`) above the ears; it only differs in hem, partings and flicked ends. So any headwear built on the
dome fits any hair, and nothing has to be squeezed. Eyes are flat prints on an unbroken face; group `lids` holds the shut eyes, shown for a blink.
"""
import functools, math
import numpy as np
import sdf
import chef_common
from sdf import V, unit, smin, smax, smoothstep
from chef_common import Part, sculpt, merge
from doll import pad, loop, polar, tilt, front_line
from chef_body import revolve, curve, basis, on_surface, normals, rounded, grid

EYE_Z = .492

# ------------------------------------------------------------------ face: a steamed bun
FC, FR = V(0, 0, .505), (.212, .200, .118, .240)            # centre; half width, depth, height below, height above


def bun(P):
    q = P - FC
    c = np.where(q[:, 2] < 0, FR[2], FR[3])
    m = (np.abs(q[:, 0] / FR[0]) ** 2.35 + np.abs(q[:, 2] / c) ** 2.35 + 1e-12) ** (2 / 2.35)
    k = np.sqrt(m + (q[:, 1] / FR[1]) ** 2)
    return (1 - 1 / np.maximum(k, .05)) * np.linalg.norm(q, axis=1)


def face_form(P):
    return smin(bun(P), sdf.ellipsoid(P, (0, -.1850, .4640), (.0160, .0085, .0120)), .022)                 # a hint of a nose


def face_part(var, blush=None, ear_at=(.207, .012, .486), ear_size=.90, high=()):
    """rows and columns instead of loose triangles, so the outline is a clean curve from every side.
    high = more rows (degrees from the chin) for a hairdo that opens far up the forehead"""
    from chef_face import ear
    spots = blush or [(.158, .4330, .046, .027, .88), (0, .4640, .030, .017, .50), (0, .5600, .100, .030, .26)]
    h = np.array([2.2, 4.6, 8, 13.5, 20, 27, 34, 41, 48, 55, 62, 70, 80])                                          # finer where the face shows
    front = np.radians(np.r_[-h[::-1], 0, h, np.arange(96, 270, 21)])
    th = np.radians([0, 13, 26, 38, 48, 56, 62, 67, 71, 74.5, 78, 81.5, 85, 90, 97, 105, 114, 126, *high])
    d = np.stack([np.stack([np.sin(front) * math.sin(t), -np.cos(front) * math.sin(t), front * 0 - math.cos(t)], 1) for t in th], 1)
    v, f, _ = grid(d, True)
    _, first, ids = np.unique(np.round(v, 6), axis=0, return_index=True, return_inverse=True)
    v, f = v[first], ids.ravel()[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    if (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * v[f[:, 0]]).sum() < 0:
        f = f[:, ::-1]
    p = sdf.project(face_form, sdf.march(bun, FC + v * .5, -v, .5), 4, .01)
    m = np.zeros(len(p))
    for x, z, rx, rz, a in spots:
        q = np.abs(p[:, 0]) - x if x > 0 else p[:, 0]
        m = np.maximum(m, a * np.exp(-((q / rx) ** 2 + ((p[:, 2] - z) / rz) ** 2)) * smoothstep(-.02, -.10, p[:, 1]))
    skin = Part('face_' + var, 'head', 'eyes', var, 'skin', p, f, chef_common.soft_under(unit(sdf.grad(face_form, p, .006)), .35), 'blush', m)
    ears = [ear(var, s, ear_at, ear_size) for s in (1, -1)]
    for e in ears:
        e.mix = e.mix * .62
    return merge(skin.name, [skin] + ears)


# ------------------------------------------------------------------ eyes: flat prints
EYE_PTS = [(-.0525, -.0190), (-.0475, .0040), (-.0320, .0300), (-.0060, .0445), (.0220, .0420), (.0440, .0240), (.0525, -.0030), (.0460, -.0270), (.0240, -.0430), (-.0060, -.0455), (-.0340, -.0350)]


class Print:
    """a sheet laid on the face in front of one eye; u runs outwards from the nose, v up"""

    def __init__(self, s, x, turn=17, z=EYE_Z):
        self.s, a = s, math.radians(turn)
        self.d = V(math.sin(a) * s, -math.cos(a), 0)
        self.X, self.Y = V(math.cos(a) * s, math.sin(a), 0), V(0, 0, 1)
        self.o = on_surface(face_form, V(x * s, -.5, z), V(0, 1, 0))[0]

    def lay(self, uv, lift):
        uv = np.asarray(uv, float)
        p = self.o + uv[:, :1] * self.X + uv[:, 1:] * self.Y + self.d * .1
        q = sdf.march(face_form, p, np.repeat(-self.d[None], len(p), 0), .3)
        n = unit(sdf.grad(bun, q, .004))
        return q + n * lift, n

    def patch(self, name, var, slot, poly, lift, c=None, rings=(.36, .70, 1), slot2='', mix=None):
        """filled shape: a fan and rings about its middle"""
        poly = np.asarray(poly, float)
        c = poly.mean(0) if c is None else np.asarray(c, float)
        uv = np.vstack([[c]] + [c + (poly - c) * r for r in rings])
        N = len(poly)
        f = [(0, 1 + i, 1 + (i + 1) % N) for i in range(N)]
        for k in range(len(rings) - 1):
            a, b = 1 + k * N, 1 + (k + 1) * N
            f += [t for i in range(N) for j in ((i + 1) % N,) for t in ((a + i, b + i, b + j), (a + i, b + j, a + j))]
        return self._part(name, var, slot, uv, f, lift, slot2, mix)

    def _part(self, name, var, slot, uv, f, lift, slot2='', mix=None):
        v, n = self.lay(uv, lift)
        f = np.array(f)
        if (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) @ self.d).sum() < 0:
            f = f[:, ::-1]
        return Part(name, 'eyes', 'eyes', var, slot, v, f, n, slot2, None if mix is None else np.clip(mix(uv), 0, 1))


def eyes(var, pts=EYE_PTS, x=.112, iris=(.0425, .0500), at=(0, .0010), look=.0080, glint=(-.36, .44, .0066), lash=None, flick=(.555, .0175, .0050, .0062), turn=17, n=44, glint2=None, shut=None):
    """white, one flat iris that the lids cut above and below, one small round glint, a painted red-brown lid line"""
    pts = np.asarray(pts, float)
    ol = sdf.bezier(np.vstack([pts[-1:], pts, pts[:2]]), 400) if len(pts) <= 11 else pts                                       # many points: the outline as it is, corners and all
    ol = ol[(np.arange(400) > 399 / 12) & (np.arange(400) < 399 * 11.99 / 12)] if len(pts) == 11 else ol
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([ol, ol[:1]]), axis=0), axis=1))]
    ol = np.stack([np.interp(np.arange(n) / n * L[-1], L, np.r_[ol[:, i], ol[:1, i]]) for i in (0, 1)], 1)                      # even steps from the inner corner over the top
    lap = n * 3 // 4 + int(np.linalg.norm(ol[n * 3 // 4:] - ol[0], axis=1).argmin())                                                # the line runs a little past its start; the white must close there, or it folds
    white = ol[:lap] if len(pts) <= 11 else ol
    out = {k: [] for k in ('white', 'iris', 'light', 'lash', 'shut')}
    for s in (1, -1):
        P = Print(s, x, turn)
        out['white'].append(P.patch('w', var, 'white', white, .0011, slot2='eyeShade', mix=lambda uv: .40 * smoothstep(.012, .046, uv[:, 1])))
        c = np.array([at[0] + look * s, at[1]])
        a = np.arange(56) / 56 * math.tau
        e = c + np.stack([np.cos(a) * iris[0], np.sin(a) * iris[1]], 1)
        inside = lambda q: sdf.poly2d(np.asarray(q), white) < -.0003
        r = np.ones(56)
        for _ in range(40):
            r = np.where(inside(c + (e - c) * r[:, None]), r, r * .985)
        e = c + (e - c) * r[:, None]
        out['iris'].append(P.patch('i', var, 'iris', e, .0019, c, slot2='irisDark', mix=lambda uv: .85 * smoothstep(-.010, .050, uv[:, 1])))
        for gl in (glint, glint2):
            if gl:
                g = c + np.array([gl[0] * iris[0] * s, gl[1] * iris[1]])
                a = np.arange(14) / 14 * math.tau
                out['light'].append(P.patch('l', var, 'light', g + gl[2] * np.stack([np.cos(a), np.sin(a) * 1.1], 1), .0034, g, (1,)))
        # lid line: starts as nothing at the nose, heaviest at the outer corner, gone under the eye
        t = np.arange(n) / n
        w = np.interp(t, *zip(*(lash or [(0, .0006), (.05, .0022), (.18, .0040), (.36, .0052), (.50, .0068), (.575, .0060), (.64, .0022), (.70, 0), (.96, 0), (1, .0006)])))
        tg = unit(np.roll(ol, -1, 0) - np.roll(ol, 1, 0)); nr = np.stack([-tg[:, 1], tg[:, 0]], 1)
        nr = nr if (nr * (ol - ol.mean(0))).sum() > 0 else -nr
        k = np.where(w > 0)[0]
        k = np.r_[k[k > n * .9], k[k <= n * .9]]
        uv = np.vstack([ol[k] - nr[k] * np.minimum(.0024, w[k] * .6)[:, None], ol[k] + nr[k] * w[k][:, None]])
        m = len(k)
        f = [q for i in range(m - 1) for q in ((i, m + i, m + i + 1), (i, m + i + 1, i + 1))]
        out['lash'].append(P._part('a', var, 'lash', uv, f, .0026))
        if flick:                                                                                                              # one little pointed lash, flat like the line
            t0, l, rise, h = flick
            i = int(round(t0 * n)); b, o, g_ = ol[i] + nr[i] * .001, nr[i], np.array([0, 1.])
            tip = b + o * l + g_ * rise
            q = [(1 - u) ** 2 * b + 2 * u * (1 - u) * (b + o * l * .62) + u * u * tip for u in (0, .33, .66, 1)]          # leaves the line square, then curls up
            sd = np.array([-o[1], o[0]])
            uv = np.array([a for u, r in zip(q[:3], (h, h * .55, h * .26)) for a in (u + sd * r, u - sd * r)] + [q[3]])
            out['lash'].append(P._part('a', var, 'lash', uv, [(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4), (4, 5, 6)], .0027))
        # shut: one soft downward curve with the same little lash
        u = np.linspace(-1, 1, 13)
        hw, sag, rise, tail = shut or (.046, .011, .004, True)
        c, t_ = np.stack([u * hw, -.013 - sag * (1 - u * u) + rise * u], 1), .0034 * np.sqrt(np.clip(1 - u ** 4, 0, 1)) + .0003
        uv = np.vstack([c - np.c_[u * 0, t_], c + np.c_[u * 0, t_], [[.87 * hw, -.0143 - .243 * sag + .87 * rise], [hw + .0002, -.0125 + rise], [hw + .014, -.017 + rise]]])
        out['shut'].append(P._part('a', var, 'lash', uv, [q for i in range(12) for q in ((i, 13 + i, 14 + i), (i, 14 + i, i + 1))] + [(26, 27, 28)] * tail, .0008))
    res = [merge(f'eyes_{var}_{k}', v) for k, v in out.items() if v]
    for p in res:
        p.pivot = (0, -.200, EYE_Z)
    res[-1].name, res[-1].group = f'eyes_{var}_shut_lash', 'lids'
    return res


def cheeks(var, spots, slot='blush', name='cheeks', lift=.0009, turn=30, n=20):
    """flat printed dots on both cheeks; spots = (x, z, radius)"""
    a = np.arange(n) / n * math.tau
    out = [Print(s, x, turn, z).patch('c', var, slot, r * np.stack([np.cos(a), np.sin(a)], 1), lift, (0, 0), (.6, 1) if n > 12 else (1,)) for s in (1, -1) for x, z, r in spots]
    p = merge(f'eyes_{var}_{name}', out)
    p.group = 'head'
    p.n = unit(p.n + V(0, -.3, .7))                       # they sit where the cheek turns under: lit as if they faced forward, or they go brown
    return p


# ------------------------------------------------------------------ hair: one thick shell
DC, DR = V(0, .034, .660), (.304, .264, .208, .440)          # centre; half width, depth, height above, height below


def dome(P):
    """outside of every hairdo, and the seat of every headwear"""
    q = P - DC
    r = np.stack([np.full(len(q), DR[0]), np.full(len(q), DR[1]), np.where(q[:, 2] > 0, DR[2], DR[3])], 1)
    a, b = np.linalg.norm(q / r, axis=1), np.linalg.norm(q / r ** 2, axis=1)
    return a * (a - 1) / np.maximum(b, 1e-6)


def rim(edge, R=.29):
    """signed distance to the wavy lower edge of something that lies on the dome; edge(angle) = degrees down from its middle.
    Divided by the steepness of the edge, so a rim is equally round along a drip and between two drips"""
    g = np.arange(361)
    e = np.array([edge(a) for a in g]).ravel()
    k = np.convolve(np.pad(np.gradient(e)[:-1], 6, mode='wrap'), np.ones(7) / 7, 'same')[6:-6]
    k = np.r_[k, k[0]]
    return lambda a, th: (np.degrees(th) - np.interp(a, g, e)) * math.radians(R) / np.sqrt(1 + (np.interp(a, g, k) / np.maximum(np.sin(th), .5)) ** 2)


def phi_of(P):
    """degrees round the head, 0 = front, + = chef's left"""
    return np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - .01)))


def on_dome(phi, z):
    phi, z = np.radians(np.atleast_1d(phi).astype(float)), np.atleast_1d(z).astype(float)
    d = np.stack([np.sin(phi), -np.cos(phi), phi * 0], 1)
    return sdf.march(dome, V(0, .01, 0) + d * .6 + z[:, None] * V(0, 0, 1), -d, .6)


class Groove:
    """a wide shallow valley from the hem up over the head; pts = (phi, z)"""

    def __init__(self, pts, depth=.014, width=.024):
        p = np.asarray(pts, float)
        self.c, self.depth, self.width = sdf.bezier(on_dome(p[:, 0], p[:, 1]), 22), depth, width

    def __call__(self, P):
        best, bt = np.full(len(P), 9.), np.zeros(len(P))
        for i in range(21):
            ab = self.c[i + 1] - self.c[i]
            t = np.clip((P - self.c[i]) @ ab / (ab @ ab), 0, 1)
            d = np.linalg.norm(P - self.c[i] - t[:, None] * ab, axis=1)
            k = d < best
            best[k], bt[k] = d[k], (i + t[k]) / 21
        return self.depth * np.exp(-(best / self.width) ** 2 * 1.4) * (1 - smoothstep(.55, 1, bt))


class Overlap:
    """one thick sweep lying over the next: a soft step along a line, high on the side `up` (+1 = towards the chef's left).
    pts = (phi, z) from the hem upwards; measured as an angle at a height, so the step has no kinks"""

    def __init__(self, pts, up=1, h=.018, w=.085, e=.013, R=.28):
        c = sdf.bezier(np.asarray(pts, float), 40)
        self.z, self.a, self.up, self.h, self.w, self.e, self.R = c[:, 1], c[:, 0], up, h, w, e, R
        self.k = np.gradient(np.radians(c[:, 0]) * R, c[:, 1])

    def __call__(self, P):
        z = P[:, 2]
        d = (phi_of(P) - np.interp(z, self.z, self.a) + 180) % 360 - 180
        s = np.radians(d) * self.R / np.sqrt(1 + np.interp(z, self.z, self.k) ** 2) * self.up
        up = smoothstep(-self.e, self.e, s)
        lift = .42 * up * np.exp(-np.maximum(s, 0) / self.w) - .58 * (1 - up) * np.exp(-np.maximum(-s, 0) / (self.w * .6))          # never far above the dome: headwear sits there
        z0, z1 = self.z[0], self.z[-1]
        return -self.h * lift * (1 - smoothstep(z0 + .45 * (z1 - z0), z1, z))


def flip(pts, r, k=.035):
    """a thick flicked end: points and radii from inside the hair to the tip"""
    c, r = sdf.bezier(pts, 14), sdf.sample_smooth(r, 14)

    def f(P):
        return functools.reduce(lambda a, b: np.minimum(a, b), [sdf.capsule(P, c[i], c[i + 1], r[i], r[i + 1]) for i in range(13)])
    f.k, f.tip = k, c[-1]
    return f


def hair_form(hem, grooves=(), flips=(), edge=.036, extra=None):
    """hem(phi) = height of the lower edge"""
    def f(P):
        d = dome(P)
        near = np.where(np.abs(d) < .09)[0]
        for g in grooves:
            d[near] += g(P[near])
        d = smax(d, hem(phi_of(P)) - P[:, 2], edge)
        for q in flips:
            d = smin(d, q(P), q.k)
        return extra(P, d) if extra else d
    return f


def hair_parts(var, f, tris=3300, mix=None, bare=None, focus=None, extra=700, top=.12):
    """worn = the crown that every headwear covers is left out; bare = whole, with its own formula if the hairdo has something on top.
    focus = points that keep many triangles (sharp ends); extra, top = more triangles for the bare crown"""
    crown = lambda P: (np.arctan2(np.hypot(P[:, 0], P[:, 1] - DC[1]), P[:, 2] - DC[2]) < math.radians(50))
    return [hair_part(var, f, tris, mix, hidden=crown, focus=focus), hair_part(var, bare or f, tris + extra, mix, name='hairbare', focus=focus, top=top)]


def hair_part(var, f, tris, mix=None, h=.0036, hidden=None, soft=.006, name='hair', focus=None, top=.12):
    keen = (lambda P: .55 * np.exp(-(np.min([np.linalg.norm(P - c, axis=1) for c in focus], 0) / .030) ** 2)) if focus is not None else (lambda P: 0)
    return sculpt(name + '_' + var, 'head', name, var, 'hair', f, (-.46, -.40, .20), (.46, .46, 1.04), tris, h, slot2='hairTip', mix=mix, soft=soft,
                  cut=lambda P: (bun(P) < -.010) | (hidden(P) if hidden else False),
                  weight=lambda P: np.minimum(1, keen(P) + top + (.28 - top) * smoothstep(.82, .76, P[:, 2]) + (.26 + .22 * smoothstep(-.10, -.18, P[:, 1])) * smoothstep(.68, .60, P[:, 2])))
