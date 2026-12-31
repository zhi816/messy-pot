"""Bodies, limbs and clothes for the v4 dolls. Everything sits on the small pear-shaped body and swings with the game's limb groups."""
from doll import *
from chef_body import revolve, curve, applique, rounded, button, basis, on_surface, grid, ring      # generic mesh helpers
SQ = .88                                                       # bodies are a little flatter front to back


def polar_body(P):
    return np.degrees(np.arctan2(P[:, 0], -P[:, 1] / SQ)) % 360, np.hypot(P[:, 0], P[:, 1] / SQ)


def pear(P, zs=(.080, .150, .230, .300, .360, .392), rs=(.112, .122, .110, .094, .080, .066), grow=0.0):
    a, r = polar_body(P)
    return (r - np.interp(P[:, 2], zs, rs) - grow) * .90


ARM = unit(V(.50, -.07, -.86))
ARM_LEN = .112


def arm_frame():
    X = unit(V(0, -1, 0) + ARM * ARM[1])
    return np.stack([np.cross(X, ARM), X, ARM], 1)


def pair(p, a='armL', b='armR'):
    return [p, mirror(p, p.name.replace(a, b), b)]


def hands():
    """small open mittens, relaxed, nothing in them"""
    w = V(*SHOULDER) + ARM * ARM_LEN
    c = w + ARM * .024
    X = unit(V(0, -1, 0) + ARM * ARM[1])
    R = np.stack([np.cross(X, -ARM), X, -ARM], 1)

    def f(P):
        d = sdf.ellipsoid(P, c, (.0265, .0330, .0350), R)
        d = smin(d, sdf.capsule(P, c + X * .017 - ARM * .008, c + X * .039 + ARM * .008, .0135, .0120), .009)
        return smin(d, sdf.capsule(P, w - ARM * .062, c, .0255, .0235), .016)
    p = sculpt('hand_armL', 'armL', 'base', 'base', 'skin', f, c - .120, c + .075, 280, h=.0028, slot2='blush', cut=lambda P: (P - w) @ ARM < -.058,
               mix=lambda P, n: .34 * smoothstep(.016, .038, (P - c) @ ARM))
    p.n = chef_common.soft_under(p.n)
    return pair(p)


def sleeve(k, prof, slot='outfit', slot2='', cuff=None, cuff_slot='trim', seg=16, folds=(6, .0012), mix=None):
    """prof = (radius, distance down the arm)...; cuff = (distance, radius, half width, half thickness)"""
    Rs, S = arm_frame(), V(*SHOULDER)

    def pr(a):
        c = curve(prof, 8)
        c[1:, 0] += folds[1] * np.cos(a * folds[0]) * smoothstep(.02, .08, c[1:, 1])
        return np.vstack([c, [(.012, c[-1, 1] + .002)]])
    v, f, n, (_, row) = revolve(pr, seg, S, Rs @ np.diag([1, -1, 1]))
    out = pair(Part(f'outfit_{k}_sleeve_armL', 'armL', 'outfit', k, slot, v, f, n, slot2, None if mix is None else mix((v - S) @ ARM)))
    if cuff:
        d, r, w, t = cuff
        v, f, n = ring(S + ARM * d, Rs, r, w, 14, 5, flat=t / w)
        out += pair(Part(f'outfit_{k}_cuff_armL', 'armL', 'outfit', k, cuff_slot, v, f, n))
    return out


# ------------------------------------------------------------------ feet
def shoes(k, slot='shoe', sole='sole', strap='', tris=280, toe=1.0):
    """round-toed shoe on a thick even sole"""
    hx = HIP[0] + .002

    def foot(P, grow=0.0):
        """footprint: distance to a fat stadium in plan"""
        q = np.stack([P[:, 0] - hx, P[:, 1]], 1)
        a, b = np.array([.0, -.052]), np.array([-.002, .030])
        t = np.clip(((q - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        return np.linalg.norm(q - a - t[:, None] * (b - a), axis=1) - (.0535 * toe + (.0465 - .0535 * toe) * t) - grow

    def upper(P):
        z = P[:, 2]
        d = sdf.ellipsoid(P, (hx, -.046, .030), (.0540 * toe, .0610, .0470))
        d = smin(d, sdf.capsule(P, (hx, .022, .040), (hx, .012, .086), .0460, .0400), .030)
        return smax(d, .012 - z, .004)

    lo, hi = (hx - .075, -.125, -.005), (hx + .075, .095, .135)
    u = sculpt(f'outfit_{k}_shoe_legL', 'legL', 'outfit', k, slot, upper, lo, hi, tris, h=.0030, cut=lambda P: P[:, 2] < .013)
    # sole in rows and columns: one even wall all the way round, soft at the ground, a flat lip where the shoe sits in it
    N = 32
    a = np.arange(N) / N * math.tau
    d = np.stack([np.sin(a), -np.cos(a), a * 0], 1)
    c = V(hx, -.012, 0)
    e = sdf.march(foot, c + d * .2, -d, .2)
    o = unit(sdf.grad(foot, e, .003) * [1, 1, 0])
    rows = ((-.013, .0262, 1, 0), (.0030, .0258, .8, .6), (.0052, .0225, .1, 1), (.0052, .0050, -.1, 1), (.0022, .0, -1, .6))         # out, up, normal up, normal out
    G = np.stack([e + o * g + V(0, 0, z) for g, z, _, _ in rows], 1)
    v, f, _ = grid(G, True)
    R = len(rows)
    n = np.vstack([unit(np.stack([o * h + V(0, 0, u) for _, _, u, h in rows], 1)).reshape(-1, 3), (0, 0, -1)])
    v = np.vstack([v, c])                                                                   # closed underneath: a lifted foot shows it
    f = np.vstack([f, [(i * R + R - 1, N * R, (i + 1) % N * R + R - 1) for i in range(N)]])
    s = Part(f'outfit_{k}_sole_legL', 'legL', 'outfit', k, sole, v, dungarees._out(v, f, n), n)
    out = pair(u, 'legL', 'legR') + pair(s, 'legL', 'legR')
    if strap:                                                       # mary-jane bar over the instep
        c = np.array([(hx + x, -.030 - .002 * (1 - (x / .05) ** 2), .5) for x in np.linspace(-.050, .050, 9)])
        q = sdf.march(upper, c, np.repeat(V(0, 0, -1)[None], 9, 0), .6)
        n = unit(sdf.grad(upper, q, .003))
        v, f, m = sweep(q, n, .0095, .0048, 6, span=100)
        out += pair(Part(f'outfit_{k}_strap_legL', 'legL', 'outfit', k, slot, v, f, m), 'legL', 'legR')
        c, n = on_surface(upper, (hx + .036, -.031, .4), (0, 0, -1))
        v, f, m = button(upper, (hx + .037, -.031, .4), (0, 0, -1), .0075, .0085, 10)
        out += pair(Part(f'outfit_{k}_stud_legL', 'legL', 'outfit', k, strap, v, f, m), 'legL', 'legR')
    return out


def height_curve(x, xs, ys):
    """smooth curve through a few heights"""
    c = sdf.bezier(np.stack([xs, ys], 1), 60)
    return np.interp(x, c[:, 0], c[:, 1])


class dungarees:
    """bib, seat and trouser legs from one formula, so they read as one piece of cloth.
    The legs part from the body at hip height. Above that each leg is a drum turning about the hip, hidden in the seat, so nothing opens when he walks"""

    def __init__(self, k, tee, top, hem=.078, cuff='', slot='denim', slot2='denimDark', thick=.0105, hip=(.129, .099), leg=(.0655, .087), flare=.006, n=46):
        self.tee, self.thick, self.hip, self.legr, self.flare, self.hem = tee, thick, hip, leg, flare, hem
        hz = HIP[2]
        # ---- body: columns run from the upper edge down to the hip line
        p = np.asarray(top, float)
        half = sdf.bezier(p, 400)
        e = np.vstack([half, (half * [-1, 1] + [360, 0])[-2:0:-1]])                         # all the way round
        flat = np.stack([np.radians(e[:, 0]) * .115, e[:, 1]], 1)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([flat, flat[:1]]), axis=0), axis=1))]
        u = np.arange(n) / n
        a = np.interp(u * L[-1], L, np.r_[e[:, 0], 360]); z = np.interp(u * L[-1], L, np.r_[e[:, 1], e[0, 1]])
        q = np.stack([np.radians(a) * .115, z], 1)
        wrap = V(math.tau * .115, 0, 0)[:2]
        t = np.vstack([q[1:], q[:1] + wrap]) - np.vstack([q[-1:] - wrap, q[:-1]])
        nrm = unit(np.stack([t[:, 1], -t[:, 0]], 1))                                          # into the cloth
        low = .5 * (u * 360 + a)
        foot = hz + .024 * np.exp(-(np.sin(np.radians(low)) * .10 / .020) ** 2) + .006                 # rises to a small arch between the legs
        G, N, M = [], [], []

        def row(ang, h, lift, f, m):
            d = np.stack([np.sin(np.radians(ang)), -np.cos(np.radians(ang)), ang * 0], 1)
            v = sdf.march(f, V(0, .002, 0) + d * .3 + h[:, None] * V(0, 0, 1), -d, .3)
            g = unit(sdf.grad(f, v, .003))
            G.append(v + g * np.broadcast_to(lift, len(v))[:, None]); N.append(g); M.append(np.full(len(v), m))
        up = np.stack([np.zeros(n), nrm[:, 0] / .115 * 180 / math.pi, nrm[:, 1]], 1)
        for w, h, m in ((0, -thick - .002, 1), (0, -.0034, 1), (.0012, -.0010, .9), (.0042, 0, .45), (.0085, 0, 0)):
            row(a + up[:, 1] * w, z + up[:, 2] * w, h, self.cloth, m)
        a1, z1 = a + up[:, 1] * .0085, z + up[:, 2] * .0085
        for s in (.22, .45, .66, .84, 1):
            row(a1 + (low - a1) * s, z1 + (foot - z1) * s, .0018 if s == 1 else 0, self.cloth, 0)                    # the edge stands a hair proud of the legs, so they slide under it cleanly
        row(low, foot - .006, -.004, self.cloth, 0)
        v, f, m = grid(np.stack(G, 1), True)
        R = len(G)
        for i in range(n):                                                                      # split every four-corner patch along its shorter diagonal, or the outline gets teeth
            for r_ in range(R - 1):
                A, B, C, D = i * R + r_, (i + 1) % n * R + r_, (i + 1) % n * R + r_ + 1, i * R + r_ + 1
                t_ = 2 * (i * (R - 1) + r_)
                f[t_:t_ + 2] = [(A, B, C), (A, C, D)] if np.linalg.norm(v[A] - v[C]) < np.linalg.norm(v[B] - v[D]) else [(A, B, D), (B, C, D)]
        nn = np.stack(N, 1)
        side = nrm[:, :1] * np.stack([np.cos(np.radians(a)), np.sin(np.radians(a)), a * 0], 1) + nrm[:, 1:] * V(0, 0, 1)
        nn[:, 1] = unit(nn[:, 1] * .25 - side); nn[:, 2] = unit(nn[:, 2] - side * .7); nn[:, 0] = nn[:, 1]
        v = np.vstack([v, (0, .002, hz + .008)]); f = np.vstack([f, [(i * R + R - 1, n * R, (i + 1) % n * R + R - 1) for i in range(n)]])
        ids = np.arange(len(v)); ids[np.arange(n) * R + R - 1] = np.arange(n) * R + R - 2
        body = Part(f'outfit_{k}_overalls', 'body', 'outfit', k, slot, v, self._out(v, f, np.vstack([nn.reshape(-1, 3), (0, 0, -1)])), np.vstack([nn.reshape(-1, 3), (0, 0, -1)]), slot2,
                    np.r_[np.stack(M, 1).ravel() * .55, 1])
        body.ao_from = ids
        # ---- one leg: rows from the hem up over the drum
        c = V(HIP[0] + .003, HIP[1], 0)
        S = 24
        ang = np.radians(np.interp(np.arange(S) / S, [0, .25, .5, .75, 1], [0, 90, 180, 270, 360]))
        d = np.stack([np.sin(ang), -np.cos(ang), ang * 0], 1)
        ry = leg[1] - .0005

        def ringrow(f, h, lift):
            v = sdf.march(f, c + d * .2 + V(0, 0, h), -d, .2)
            g = unit(sdf.grad(f, v, .003))
            return v + g * lift, g

        def drum(P):                                                                            # front and back are part of a circle about the hip: turning the leg changes nothing at the seam
            return smax(self.trouser(P), np.hypot(P[:, 1] - HIP[1], P[:, 2] - hz) - ry, .002)
        rows = [ringrow(self.trouser, hem + .006, -.050), ringrow(self.trouser, hem, -.004), ringrow(self.trouser, hem + .003, 0), ringrow(drum, hem + .026, -.0016), ringrow(drum, hz, -.0016)]
        rows += [ringrow(drum, hz + h, -i) for h, i in ((.012, .0030), (.030, .0070), (.052, .0120), (.068, .0200))]
        G, N = np.stack([r[0] for r in rows], 1), np.stack([r[1] for r in rows], 1)
        v, f, _ = grid(G, True)
        R = len(rows)
        v = np.vstack([v, c + V(0, 0, hz + ry - .004)]); f = np.vstack([f, [(i * R + R - 1, S * R, (i + 1) % S * R + R - 1) for i in range(S)]])
        N[:, 0] = (0, 0, -1); N[:, 1] = unit(N[:, 1] * .5 - V(0, 0, 1))                          # closed underneath
        nr = np.vstack([N.reshape(-1, 3), (0, 0, 1)])
        lg = Part(f'outfit_{k}_trouser_legL', 'legL', 'outfit', k, slot, v, self._out(v, f, nr), nr, slot2, np.r_[np.tile([1, 1, .0, 0, 0, 0, 0, 0, 0], S), 0] * .5)
        ids = np.arange(len(v)); g = np.arange(S * R).reshape(S, R); ids[g[:, 5:]] = g[:, 4:5]; ids[g[:, 2:4]] = g[:, 4:5]
        lg.ao_from = ids
        self.parts = [body] + pair(lg, 'legL', 'legR')
        if cuff:                                                                               # turned up once: a flat band with soft edges
            w = .0255
            rows = [ringrow(self.trouser, hem - .0030 + h, o) for h, o in ((.006, -.006), (.0005, .0010), (.0030, .0062), (w - .0040, .0066), (w - .0004, .0040), (w - .0015, -.0010))]
            G = np.stack([r[0] for r in rows], 1)
            v, f, _ = grid(G, True)
            tilt_ = np.array([-1., -.9, -.25, .25, .9, 1.])[None, :, None] * V(0, 0, 1)
            nr = unit(np.stack([r[1] for r in rows], 1) + tilt_ * 1.1).reshape(-1, 3)
            self.parts += pair(Part(f'outfit_{k}_turnup_legL', 'legL', 'outfit', k, cuff, v, self._out(v, f, nr), nr), 'legL', 'legR')

    @staticmethod
    def _out(v, f, n):
        """every face looks the way its corners' normals point"""
        f = np.array(f)
        k = (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * n[f].sum(1)).sum(1) < 0
        f[k] = f[k][:, ::-1]
        return f

    def _seat(self, P):
        rx = height_curve(P[:, 2], (.110, .135, .160, .190, .225, .260, .30), np.array([.800, .885, .965, 1, .965, .885, .82]) * self.hip[0])
        ry = rx * self.hip[1] / self.hip[0]
        k = np.sqrt((np.abs(P[:, 0]) / rx) ** 2 + ((P[:, 1] - .002) / ry) ** 2 + 1e-9)
        return smax((k - 1) * ry * 1.05, .116 - P[:, 2], .016)

    def _column(self, P):
        """his left leg: a short round column, a little wider at the hem, ending under the seat"""
        g = self.flare * smoothstep(HIP[2] - .006, self.hem, P[:, 2])
        x, y = (P[:, 0] - HIP[0] - .003) / (self.legr[0] + g), (P[:, 1] - HIP[1]) / (self.legr[1] + g)
        return smax((np.sqrt(x * x + y * y + 1e-9) - 1) * self.legr[0], P[:, 2] - .190, .060)

    def trouser(self, P):
        return smax(smin(self._column(P), self._seat(P), .024), .0022 - P[:, 0], .010)              # flat towards the other leg

    def cloth(self, P):
        d = smin(self._column(np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1)), self._seat(P), .024)
        return smin(d, self.tee(P) - self.thick, .022)


def leg(k, prof, slot, slot2='', name='leg', seg=18, mix=None, squash=1.0):
    """anything round the leg: profile (radius, height)... from the top down"""
    v, f, n, (_, row) = revolve(lambda a: np.asarray(prof, float), seg, (HIP[0], HIP[1], 0), squash=squash)
    return pair(Part(f'outfit_{k}_{name}_legL', 'legL', 'outfit', k, slot, v, f, n, slot2, None if mix is None else mix(v)), 'legL', 'legR')


def bow_back(k, slot, f, z, size=1.0, tris=230):
    bc, bn = on_surface(f, (0, 1, z), (0, -1, 0))
    B, s = basis(bn), size
    g = lambda P: sdf.union([sdf.ellipsoid(P, bc + bn * .010 * s, (.013 * s, .014 * s, .012 * s), B)]
        + [sdf.ellipsoid(P, bc + B @ V(q * .032, .005, .010) * s, (.028 * s, .020 * s, .013 * s), B @ sdf.rot((0, 0, 1), q * .25)) for q in (1, -1)]
        + [sdf.capsule(P, bc + B @ V(q * .008, -.010, .006) * s, bc + B @ V(q * .026, -.054, .010) * s, .008 * s, .012 * s) for q in (1, -1)], .008)
    return sculpt(f'outfit_{k}_bow', 'body', 'outfit', k, slot, g, bc - .085 * s, bc + .085 * s, tris, h=.0028, cut=lambda P: f(P) < -.005, sym=True)


def band(k, slot, f, z, w=.011, t=.0075, seg=26, name='band'):
    """belt lying flat on any body, whatever its folds"""
    a = np.arange(seg) / seg * math.tau
    d = np.stack([np.sin(a), -np.cos(a), a * 0], 1)
    p = sdf.march(f, d * .6 + V(0, 0, z), -d, .6)
    n = unit(sdf.grad(f, p, .004) * [1, 1, .2])
    v, fa, m = sweep(p, n, w, t, 3, closed=True, span=104)
    return Part(f'outfit_{k}_{name}', 'body', 'outfit', k, slot, v, fa, m)
