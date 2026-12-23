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


def sleeve(k, prof, slot='outfit', slot2='', cuff=None, cuff_slot='trim', seg=18, folds=(6, .0012), mix=None):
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
    """round-toed shoe on a thick sole with real tread notches"""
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
    # sole in rows and columns, so the edge stays round and every tread block is clean
    N = 36
    a = np.arange(N) / N * math.tau
    d = np.stack([np.sin(a), -np.cos(a), a * 0], 1)
    c = V(hx, -.012, 0)
    e = sdf.march(lambda P: foot(P), c + d * .2, -d, .2)
    o = unit(sdf.grad(lambda P: foot(P), e, .003) * [1, 1, 0])
    cog = np.where(np.arange(N) % 4 < 2, .0045, .0005)
    G = np.stack([e + o * np.broadcast_to(g, N)[:, None] + V(0, 0, z) for g, z in ((-.013, .0275), (.0010, .0250), (.0048, .0195), (.0048, .0130), (cog, .0110), (cog - .0008, .0))], 1)
    v, f, n = grid(G, True)
    v, n = np.vstack([v, c]), np.vstack([n, (0, 0, -1)])                                   # closed underneath: a lifted foot shows it
    f = np.vstack([f, [(i * 6 + 5, N * 6, (i + 1) % N * 6 + 5) for i in range(N)]])
    m = V(0, 0, .013) + c                                                                   # every face looks away from the middle of the sole
    flip = (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * (v[f].mean(1) - m)).sum(1) < 0
    f[flip] = f[flip][:, ::-1]
    n[(n * (v - m)).sum(1) < 0] *= -1
    s = Part(f'outfit_{k}_sole_legL', 'legL', 'outfit', k, sole, v, f, n)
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
