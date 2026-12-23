"""Melting ice-cream chef. A strawberry cone landed upside down on the head and is running down the hair; the wafer is the hat's tip.
Hair = mint soft-serve swirls, collar = melting glaze with drips, skirt = the wafer again."""
from chef_body import *
from chef_face import *

K = 'icecream'
PALETTE = dict(skin='#ffe2d2', blush='#ff8b9c', white='#fffdf9', light='#ffffff', eyeShade='#dcbcb8', pupil='#35212a', iris='#9a5560', lash='#8a4f3c', brow='#6fb39e', lip='#b2505a',
               hair='#aee0cd', hairTip='#78c4ae', hat='#ff9db0', hatRim='#ffc9d0', cone='#e2a862', coneDark='#bf7b3c', sprinkleA='#ffd45e', sprinkleB='#fffdf6', sprinkleC='#7ccfb8',
               outfit='#fff6ea', accent='#ff9db0', apron='#e2a862', apronDark='#bf7b3c', trim='#8ed3bd', button='#ffd45e', sock='#fff6ea', shoe='#7c4a3c', sole='#ffc9d0')

# droopy almond: outer corners melt downwards, a long lash line
EYE = Eye(x=.108, w=.059, up=.047, dn=.040, nu=2.1, nd=2.0, tilt=-.17, peak=-.22, lid=.0330, lid_tilt=-.20, lid_arch=4.0, iris=.0285, iris_h=1.17, gaze=(-.0165, .0015), lash_w=.0042, flick=.021, flick_up=-.50, hl=((-.36, .26, .17),))


def face():
    p, f = head_part(EYE, K)
    m = face_line('mouth_' + K, 'mouth', K, 'lip', f, [(-.0125, .4680), (-.0055, .4726), (.0045, .4728), (.0120, .4690)], [.0011, .0020, .0020, .0011])
    b = brow(K, f, [(.066, .6330), (.092, .6310), (.124, .6200)], [.0016, .0030, .0014], .0016)
    return [p, m, b] + eye_parts(EYE, K, f)


# ------------------------------------------------------------------ hair: mint ice cream running down, two soft-serve tails
def hair():
    D = dict
    L = []
    for s in (1, -1):
        P = lambda *q: [(s * p if p < 179 else p, z) for p, z in q]
        L += [D(path=P((177, .82), (160, .72), (131, .605), (101, .535)), w=.086, h=.021, lay=2.5 + s * .5, over=s * -.2, cut=(s * .25, .30)),          # back, swept up to the tails
              D(path=P((178, .690), (166, .595), (138, .500), (104, .492)), w=.074, h=.021, lay=.5 + s * .5, over=s * -.2),
              D(path=P((40, .835), (68, .770), (86, .650), (97, .505)), w=.080, h=.021, lay=4, over=s * .3, cut=(s * -.25, .30)),           # sides
              D(path=P((44, .80), (57, .74), (65, .63), (61, .492 if s > 0 else .515)), w=.038, h=.019, lay=4.8, shape='round'),              # a drip in front of the ear
              D(path=P((150, .843), (14, .795), (38, .705), (55, .592 if s > 0 else .606)), w=.060, h=.022, lay=6 if s > 0 else 5.4, over=s * -.35)]      # curtains
    L.append(D(path=[(-3, .842), (8, .785), (9, .712), (-1, .630)], w=.036, h=.021, lay=7, over=.2, lift=.006))                             # one drip has not decided yet
    coat = [(-66, .59), (-52, .65), (-44, .69), (0, .735), (44, .69), (52, .65), (66, .59), (84, .545), (106, .51), (134, .470), (180, .45), (226, .470), (254, .51), (276, .545)]
    out = [hair_coat('hair_%s_coat' % K, K, coat), locks('hair_' + K, K, L, tint=(.45, 1, .85))]
    sw, ties = [], []
    for s in (1, -1):
        v, f, n, t = soft_serve((s * .322, .052, .500), (s * .374, .062, .302), .029, .038, 2.3, s, 16, 7)
        sw.append(Part('x', 'head', 'hair', K, 'hair', v, f, n, 'hairTip', .1 + .8 * smoothstep(.25, 1, t)))
        ax = unit(V(s * .5, .05, -1))
        ties.append(Part('x', 'head', 'hair', K, 'accent', *ring((s * .309, .050, .522), basis(ax, (0, 1, 0)), .030, .0145, 13, 5)))
    out.append(merge('hair_%s_swirls' % K, sw))
    out.append(merge('hair_%s_ties' % K, ties))
    return out


# ------------------------------------------------------------------ hat: the scoop landed first, the cone still stands on it
O = V(0.0, 0.014, 0.730)
R = frame_tilt(4, -4)
SCOOP = lambda P: smin(skull(P) - .037, sdf.ellipsoid(P, O + V(0, 0, .010), (.292, .278, .215), R), .05)
# centre angle, half width, height of the tip
DRIPS = [(-41, 5.8, .598), (-14, 5.0, .652), (13, 5.2, .634), (42, 5.6, .580), (70, 6.2, .515), (103, 5.4, .565), (136, 6.4, .478), (170, 5.8, .530), (203, 6.6, .458), (240, 5.6, .535), (283, 6.2, .505)]


def edge_z(a):
    """height of the melting edge between drips: high over the brow, low at the nape"""
    a = np.radians(a)
    return .640 + .034 * np.cos(a) + .006 * np.cos(3 * a + 1.0)


def scoop_bump(phi, s, t):
    """the ruffled skirt every scoop has"""
    a = np.radians(phi)
    k = np.exp(-((s - edge_z(phi) - .030) / .030) ** 2)
    return k * (.013 + .004 * np.cos(5 * a + .7) + .0035 * np.cos(9 * a))


def hat():
    L = []
    for i, (c, w, z) in enumerate(DRIPS):
        c2, w2, _ = DRIPS[(i + 1) % len(DRIPS)]
        c2 += 360 * (c2 < c)
        L.append(Lobe(c - w, c + w, z, edge_z(c - w) - .012, edge_z(c + w) - .012, 2.5, b=.0, drop=.012, seg=6))
        a0, a1 = c + w, c2 - w2
        L.append(Lobe(a0, a1, 0, edge_z(a0) - .012, edge_z(a1) - .012, rise=.026, b=.0, seg=4))
    v, f, t, x, tip = mantle(mold(SCOOP, .95), L, .95, lambda s: .010 * smoothstep(.66, .60, s) + .010 * smoothstep(.57, .48, s), edge=.013, under=-.010, rows=5, root=.76, fade=(.67, .60), crown=(1, .74, .5, .26), inside=.035, bump=scoop_bump)
    n = normals(v, f, weld=True)
    out = [Part('hat_' + K, 'head', 'hat', K, 'hat', v, f, n, 'hatRim', .75 * smoothstep(.74, .60, v[:, 2]))]

    CO, CR, H0, R0 = O + R @ V(.026, .004, .196), R @ frame_tilt(5, 13), .232, .122

    def cone(u, t):
        a = u * math.tau
        r = R0 * (1 - t) + .018 * t + .008 * np.sin(np.pi * t)
        d = np.stack([np.sin(a), -np.cos(a), a * 0], 1)
        n = unit(d + V(0, 0, .45))
        p = d * r[:, None]
        p[:, 2] = t * H0
        return p @ CR.T + CO, n @ CR.T
    v, fa, n, H = waffle(cone, 7, 3, .20, h=.0045)
    out.append(Part('hat_%s_cone' % K, 'head', 'hat', K, 'cone', v, fa, n, 'coneDark', H * .75))
    # wafer lip and the rounded tip where the pattern ends
    v, fa, n, _ = revolve(lambda a: curve([(R0 - .012, .036), (R0 + .004, .036), (R0 + .0125, .026), (R0 + .014, .004), (R0 + .012, -.034)], 6), 28, CO, CR)
    out.append(Part('hat_%s_lip' % K, 'head', 'hat', K, 'cone', v, fa, n))
    v, fa, n, _ = revolve(lambda a: curve([(0, .026), (.011, .0235), (.0195, .014), (.0245, 0), (.0275, -.014), (.022, -.018)], 7), 14, CO + CR @ V(0, 0, H0 - .004), CR)
    out.append(Part('hat_%s_tip' % K, 'head', 'hat', K, 'cone', v, fa, n))
    # sprinkles in three colours
    rng = np.random.RandomState(4)
    sp = {'sprinkleA': [], 'sprinkleB': [], 'sprinkleC': []}
    spots = [(-58, 34), (-28, 20), (3, 30), (28, 14), (50, 34), (80, 16), (108, 36), (138, 18), (168, 34), (-160, 16), (-134, 36), (-104, 16), (-82, 38), (-46, 6), (12, 8)]
    for i, (a, el) in enumerate(spots):
        a, el = math.radians(a), math.radians(el)
        d = R @ V(math.sin(a) * math.cos(el), -math.cos(a) * math.cos(el), math.sin(el))
        c, nn = on_surface(SCOOP, O + R @ V(0, 0, .01) + d * .5, -d)
        B = basis(nn) @ sdf.rot((0, 0, 1), rng.uniform(0, math.pi))
        k = list(sp)[i % 3]
        half = B[:, 0] * .0135
        sp[k].append(Part('x', 'head', 'hat', K, k, *sweep([c - half + nn * .0025, c + half + nn * .0025], [nn, nn], .0072, .0072, 6, cap=.6)))
    return out + [merge(f'hat_{K}_{k}', p) for k, p in sp.items()]


# ------------------------------------------------------------------ clothes
WAIST = 0.250
shirt = lambda P: torso(P, 0.0)
skirt = lambda P: torso(P, 0.0, 0.0, 0.005 + 0.050 * smoothstep(WAIST, .10, P[:, 2]) ** .85)
RUN = [.058, .032, .048, .030, .062, .034, .050, .030]           # length of each collar drip


def outfit():
    out = [shirt_mesh('outfit_%s_shirt' % K, K, 'outfit', shirt, WAIST - .03, 0.392, 24, 4)]
    # melting glaze collar
    u = np.sin(np.linspace(-1, 1, 7)[:-1] * math.pi / 2) * .8 + np.linspace(-1, 1, 7)[:-1] * .2
    ang = np.concatenate([(i + u / 2) * math.tau / len(RUN) for i in range(len(RUN))])
    drop = np.concatenate([.010 + (L - .010) * np.maximum(1 - np.abs(u) ** 2.5, 0) ** (1 / 2.5) for L in RUN])

    def cprof(a):
        z = .352 - drop[np.argmin(np.abs(ang - a))]
        o = V(math.sin(a), -math.cos(a), 0) * .5
        zs = np.linspace(.372, z, 4)
        p = sdf.march(shirt, np.stack([zs * 0 + o[0], zs * 0 + o[1], zs], 1), np.repeat(-o[None], 4, 0), .5)
        r = np.hypot(p[:, 0], p[:, 1])
        return np.vstack([[(.078, .399), (.100, .395)], np.stack([r + [.012, .012, .0125, .0125], zs], 1), [(r[-1] + .008, z - .006), (r[-1] - .002, z - .007)]])
    v, f, n, (_, row) = revolve(cprof, angles=ang)
    out.append(Part('outfit_%s_glaze' % K, 'body', 'outfit', K, 'accent', v, f, n))
    # wafer skirt
    Z = (WAIST - .004, .104)

    def surf(u, t):
        a, z = u * math.tau, Z[0] + (Z[1] - Z[0]) * t
        o = np.stack([np.sin(a) * .6, -np.cos(a) * .6, z], 1)
        p = sdf.march(skirt, o, -o * [1, 1, 0], .6)
        return p, unit(sdf.grad(skirt, p, .003))
    v, f, n, H = waffle(surf, 13, 2, .19, .0042)
    out.append(Part('outfit_%s_skirt' % K, 'body', 'outfit', K, 'apron', v, f, n, 'apronDark', H * .6))
    out.append(belt('outfit_%s_hem' % K, K, 'apron', skirt, .102, .0085, .0062, 28, True))
    out.append(petticoat('outfit_%s_petticoat' % K, K, 'outfit', skirt, .100))
    out.append(belt('outfit_%s_belt' % K, K, 'trim', lambda P: shirt(P) - .001, WAIST, .0125, .0125, 30))
    out.append(bow('outfit_%s_bow' % K, K, 'trim', skirt, WAIST, 1.25, 340))
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(shirt, (0, -1, .272), (0, 1, 0), .0115, .009))]
    out.append(merge('outfit_%s_button' % K, bt))
    return out + tee(K, 'outfit', 'trim', 1.0) + feet(K)


PIECES = [face, hair, hat, outfit]
for _p in PIECES:
    _p.whole_module = True
