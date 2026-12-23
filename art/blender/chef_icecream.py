"""Melting ice-cream chef. A strawberry cone landed upside down on the head and is running down the hair; the wafer is the hat's tip.
Hair = mint soft-serve swirls, collar = melting glaze with drips, skirt = the wafer again."""
from chef_body import *
from chef_face import *

K = 'icecream'
PALETTE = dict(skin='#ffe2d2', blush='#ff8b9c', white='#fffdf9', light='#ffffff', eyeShade='#dcbcb8', pupil='#35212a', iris='#9a5560', lash='#8a4f3c', lip='#b2505a',
               hair='#aee0cd', hairTip='#78c4ae', hat='#ff9db0', hatRim='#ffc9d0', cone='#e2a862', coneDark='#bf7b3c', sprinkleA='#ffd45e', sprinkleB='#fffdf6', sprinkleC='#7ccfb8',
               outfit='#fff6ea', accent='#ff9db0', apron='#e2a862', apronDark='#bf7b3c', trim='#8ed3bd', button='#ffd45e', sock='#fff6ea', shoe='#7c4a3c', sole='#ffc9d0')

EYE = Eye(tilt=-0.09, up=0.051, dn=0.048, iris=0.0400, gaze=(-0.017, -0.003), peak=-.10, flick_up=-.35, hl=((-0.34, 0.38, 0.29), (0.36, -0.40, 0.13)))


def face():
    p, f = head_part(EYE, K)
    m = face_line('mouth_' + K, 'mouth', K, 'lip', f, [(-.0125, .4680), (-.0055, .4726), (.0045, .4728), (.0120, .4690)], [.0011, .0020, .0020, .0011])
    return [p, m] + eye_parts(EYE, K, f)


# ------------------------------------------------------------------ hair
def hair():
    L = []
    # fringe: fat drops of different length, wider at the end like something about to drip
    for a, z, w in ((-46, .570, .045), (-23, .622, .046), (1, .610, .047), (25, .625, .045), (47, .565, .045)):
        L.append(([(a * .8, .80, .012), (a * .92, .73, .016), (a, .5 * (.70 + z), .021), (a, z + .03, .023), (a, z, .018)], [.044, .049, .046, .043, .042], [.012, .018, .022, .023, .021]))
    for s in (1, -1):
        L.append(([(s * 68, .80, .012), (s * 68, .70, .020), (s * 69, .58, .024), (s * 68, .50, .022), (s * 66, .462, .016)], [.046, .052, .050, .044, .036], [.012, .020, .024, .023, .018], dict(seg=9, spread=180)))
    # back: parted, brushed towards the two swirls
    for s in (1, -1):
        for a0, a1, z in ((172, 160, .455), (150, 134, .462), (128, 112, .475), (104, 98, .490)):
            L.append(([(s * a0, .80, .012), (s * a0, .72, .019), (s * (a0 * .6 + a1 * .4), .62, .024), (s * a1, z + .04, .022), (s * a1, z, .012)], [.050, .060, .060, .054, .040], [.012, .020, .024, .022, .016], dict(spread=140)))
    tint = lambda t, v: 0.8 * smoothstep(0.55, 1.0, t)
    out = [cap_part('hair_%s_cap' % K, K, 0.455), hair_locks('hair_' + K, K, L, rows=9, seg=8, tint=tint)]
    sw = [soft_swirl('x', K, 'hair', (s * .306, .050, .512), (s * .352, .062, .318), .036, .038, 3.2, 'hairTip', s, mix=lambda l, v: .25 + .7 * smoothstep(.2, 1, l)) for s in (1, -1)]
    out.append(merge('hair_%s_swirls' % K, sw))
    ties = []
    for s in (1, -1):
        ax = unit(V(s * .35, .05, -1))
        ties.append(Part('x', 'head', 'hair', K, 'accent', *ring((s * .292, .046, .528), basis(ax, (0, 1, 0)), .030, .015, 16, 6)))
    out.append(merge('hair_%s_ties' % K, ties))
    return out


# ------------------------------------------------------------------ hat
O = V(0.0, 0.016, 0.705)
R = frame_tilt(5, -4)
DRIPS = [(-40, .655), (-14, .672), (14, .655), (40, .640), (66, .545), (92, .610), (120, .505), (148, .585), (176, .500), (-154, .590), (-126, .520), (-96, .600), (-68, .560)]


def _runs():
    """drip paths over the hair, worked out once"""
    for phi, z in DRIPS:
        top = hatline(on_head(phi, .72)[0])[0]
        yield phi, on_head([phi] * 4, np.linspace(top + .01, z, 4), [.042, .043, .042, .036])[0]


RUNS = list(_runs())


def melt(P):
    q = sdf.to_local(P, O, R)
    a = np.arctan2(q[:, 0], -q[:, 1])
    k = 1 + wobble(a, (3, .012, .3), (5, .010, 1.4))
    s = q / np.stack([k, k, np.ones(len(q))], 1)
    d = sdf.ellipsoid(s, (0, 0, .020), (.322, .312, .268))
    d = smax(d, -.020 - q[:, 2] + .0 * a, .05)
    # the skirt of a scoop: a lumpy roll around the edge
    z0 = .004 + .008 * np.cos(4 * a + .7) + .006 * np.cos(7 * a)
    r = np.hypot(q[:, 0], q[:, 1] * 1.03)
    d = smin(d, np.hypot(r - .318 * k, (q[:, 2] - z0) * .85) - .031, .030)
    for phi, c in RUNS:
        near = np.where((np.abs(P - c.mean(0)) < np.ptp(c, 0) / 2 + .075).all(1))[0]
        if len(near) == 0:
            continue
        Q, e = P[near], d[near]
        w = .0215 if abs(phi) < 50 else .0245
        for i in range(3):
            e = smin(e, sdf.capsule(Q, c[i], c[i + 1], w * (1 - .08 * i), w * (1 - .08 * (i + 1))), .026 if i == 0 else .008)
        d[near] = smin(e, sdf.sphere(Q, c[3], w * 1.10), .010)
    return d


CONE_O = O + R @ V(.020, -.012, .262)
CONE_R = R @ frame_tilt(5, 15)
CONE_H, CONE_R0 = .285, .128


def hat():
    f = lambda P: hat_inside(melt(P), P)
    out = [sculpt('hat_' + K, 'head', 'hat', K, 'hat', f, (-.42, -.40, .45), (.42, .42, 1.03), 2100, h=.004, cut=lambda P: hat_hidden(P) | (skull(P) < .020) & (P[:, 2] > hatline(P) + .012),
                  slot2='hatRim', mix=lambda P, n: .85 * smoothstep(.70, .52, P[:, 2]))]

    def cone(u, t):
        a = u * math.tau
        r = CONE_R0 * (1 - t) + .012 * t + .010 * np.sin(np.pi * t)
        d = np.stack([np.sin(a), -np.cos(a), a * 0], 1)
        n = unit(d + V(0, 0, .42))
        p = d * r[:, None]
        p[:, 2] = t * CONE_H
        return p @ CONE_R.T + CONE_O, n @ CONE_R.T
    v, fa, n, H = waffle(cone, 8, 3, h=.0042)
    out.append(Part('hat_%s_cone' % K, 'head', 'hat', K, 'cone', v, fa, n, 'coneDark', H * .75))
    # wafer lip and tip
    v, fa, n, _ = revolve(lambda a: curve([(.112, .034), (CONE_R0 + .004, .034), (CONE_R0 + .0115, .024), (CONE_R0 + .013, .004), (CONE_R0 + .012, -.03)], 7), 32, CONE_O, CONE_R)
    out.append(Part('hat_%s_lip' % K, 'head', 'hat', K, 'cone', v, fa, n))
    out.append(Part('hat_%s_tip' % K, 'head', 'hat', K, 'cone', *ball(CONE_O + CONE_R @ V(0, 0, CONE_H + .002), (.0170, .0170, .0155), 12, 6, CONE_R)))
    # sprinkles in three colours
    rng = np.random.RandomState(4)
    sp = {'sprinkleA': [], 'sprinkleB': [], 'sprinkleC': []}
    spots = [(-52, 38), (-22, 24), (8, 40), (30, 22), (58, 36), (84, 20), (112, 42), (140, 24), (170, 38), (-160, 22), (-132, 40), (-104, 20), (-80, 38), (-36, 8), (46, 6)]
    for i, (a, el) in enumerate(spots):
        a, el = math.radians(a), math.radians(el)
        d = R @ V(math.sin(a) * math.cos(el), -math.cos(a) * math.cos(el), math.sin(el))
        c, nn = on_surface(melt, O + R @ V(0, 0, .02) + d * .5, -d)
        B = basis(nn) @ sdf.rot((0, 0, 1), rng.uniform(0, math.pi))
        k = list(sp)[i % 3]
        half = B[:, 0] * .012
        sp[k].append(Part('x', 'head', 'hat', K, k, *sweep([c - half + nn * .002, c + half + nn * .002], [nn, nn], .0060, .0060, 6)))
    return out + [merge(f'hat_{K}_{k}', p) for k, p in sp.items()]


# ------------------------------------------------------------------ clothes
WAIST = 0.250
shirt = lambda P: torso(P, 0.0)
skirt = lambda P: torso(P, 0.0, 0.0, 0.005 + 0.050 * smoothstep(WAIST, .10, P[:, 2]) ** .85)
RUN = [.060, .034, .052, .030, .064, .036, .050, .030]           # length of each collar drip


def outfit():
    out = [shirt_mesh('outfit_%s_shirt' % K, K, 'outfit', shirt, WAIST - .03, 0.392, 30, 6)]
    # melting glaze collar
    def cprof(a):
        t = (a / math.tau * 8 + .5) % 8
        x = (t % 1 - .5) * 2
        drop = RUN[int(t)] * max(0, 1 - abs(x) ** 2.6) ** .6
        z = .352 - drop
        o = V(math.sin(a), -math.cos(a), 0) * .5
        zs = np.linspace(.372, z, 5)
        p = sdf.march(shirt, np.stack([zs * 0 + o[0], zs * 0 + o[1], zs], 1), np.repeat(-o[None], 5, 0), .5)
        r = np.hypot(p[:, 0], p[:, 1])
        b = np.array([.012, .012, .0115, .0125, .0135])
        return np.vstack([[(.075, .398), (.098, .394)], np.stack([r + b, zs], 1), [(r[-1] + .010, z - .008), (r[-1] - .002, z - .010)]])
    v, f, n, (_, row) = revolve(cprof, 56)
    out.append(Part('outfit_%s_glaze' % K, 'body', 'outfit', K, 'accent', v, f, n))
    # wafer skirt
    Z = (WAIST - .004, .104)

    def surf(u, t):
        a, z = u * math.tau, Z[0] + (Z[1] - Z[0]) * t
        o = np.stack([np.sin(a) * .6, -np.cos(a) * .6, z], 1)
        p = sdf.march(skirt, o, -o * [1, 1, 0], .6)
        return p, unit(sdf.grad(skirt, p, .003))
    v, f, n, H = waffle(surf, 13, 2, .17, .0042)
    out.append(Part('outfit_%s_skirt' % K, 'body', 'outfit', K, 'apron', v, f, n, 'apronDark', H * .6))
    out.append(belt('outfit_%s_hem' % K, K, 'apron', skirt, .102, .0085, .0080, 36))
    out.append(belt('outfit_%s_belt' % K, K, 'trim', skirt, WAIST, .0125, .0075, 30))
    out.append(bow('outfit_%s_bow' % K, K, 'trim', skirt, WAIST, 1.25, 400))
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(shirt, (0, -1, .272), (0, 1, 0), .0115, .009, 12, 5))]
    out.append(merge('outfit_%s_button' % K, bt))
    return out + tee(K, 'outfit', 'trim', 1.0) + feet(K, mix=lambda P, n: smoothstep(.019, .013, P[:, 2]))


PIECES = [face, hair, hat, outfit]
for _p in PIECES:
    _p.whole_module = True
