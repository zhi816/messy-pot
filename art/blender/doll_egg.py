"""Fried-egg boy, v4. A soft egg has slid onto his bed hair and hangs over one temple; clothes are a small diner's: tee, denim bib, toast pocket."""
import functools
from doll_body import *

K = 'egg'
PALETTE = dict(skin='#f3c7a2', blush='#ef7d68', white='#fffaf3', light='#ffffff', eyeShade='#cfa48f', pupil='#1c2036', iris='#4a68a0', lash='#6b3a24', lip='#94452f', brow='#5b3323',
               hair='#6f4230', hairTip='#a56a40', hat='#fffaf0', hatRim='#c98638', yolk='#ffb42e', yolkDeep='#f1861a', pepper='#4d3a33', chive='#7fa34a',
               outfit='#fbf1df', outfitDark='#e6d3b4', denim='#5f7690', denimDark='#47596f', turn='#a9bccb', button='#ffb42e', scarf='#e8a033', scarfDark='#c47a1c', toast='#f7dfb0', crust='#b8763a',
               sock='#fbf1df', shoe='#e8a033', sole='#fbf1df')
GLOSS = dict(hair=.42, iris=.9, pupil=.9, white=.55, hat=.45, hatRim=.45, yolk=1.0, yolkDeep=.9, shoe=.62, button=.85)

EYE = Eye([(.0640, .0085), (.0470, .0235), (.0150, .0315), (-.0200, .0300), (-.0460, .0170), (-.0600, -.0060), (-.0450, -.0270), (-.0120, -.0375), (.0230, -.0350), (.0490, -.0165)],
          iris=(.0425, .0395), gaze=(.0140, -.0030), pupil=.50, hl=((-.36, .36, .20), (.32, -.36, .12)), star=True, frame=.0060,
          lash=((0, .95), (.08, 1.25), (.22, 1.35), (.38, 1.10), (.5, .85), (.75, .68), (.95, .85), (1, .95)))


def face():
    p, f = head_part(EYE, K, shadow=.30)
    m = front_line('mouth_' + K, 'mouth', K, 'lip', f, [(-.0165, .4335), (-.006, .4350), (.006, .4342), (.0170, .4375)], [.0011, .0022, .0023, .0011])
    return [p, m] + eye_parts(EYE, K, f)


form = lambda P: hairform(P, .52, -.2)


def shell(P):
    d = form(P) - .022 - .012 * smoothstep(.80, .85, P[:, 2])
    hem = .492 + .070 * smoothstep(.10, -.10, P[:, 1])
    d = smax(d, hem - P[:, 2], .020)
    return smax(d, -window(P, .222, .668), .014)


# thick pointed tufts, each a different size, all pushed over to one side
A, B, H = [.012, .026, .030, .026], [.022, .038, .044, .038], [.020, .034, .040, .024]
LOCKS = [
    Lock([(180, .835), (176, .74), (174, .60), (190, .430)], [.03, .076, .084, .012], H, B, .020),
    Lock([(208, .835), (213, .74), (214, .61), (228, .452)], [.03, .068, .076, .012], H, A, .030),
    Lock([(150, .835), (138, .74), (133, .61), (150, .440)], [.03, .070, .078, .012], H, A, .022),
    Lock([(234, .835), (244, .75), (247, .63), (258, .478)], [.03, .064, .070, .011], H, B, .034),
    Lock([(116, .835), (106, .75), (102, .64), (112, .480)], [.03, .064, .070, .011], H, B, .030),
    Lock([(262, .835), (272, .75), (276, .66), (281, .522)], [.03, .058, .062, .011], H, A, .034),
    Lock([(90, .835), (82, .75), (79, .66), (74, .524)], [.03, .058, .060, .011], H, A, .036),
    Lock([(298, .835), (298, .76), (300, .68), (306, .552)], [.03, .050, .050, .011], H, B, .010),
    Lock([(58, .835), (62, .76), (62, .68), (55, .556)], [.03, .050, .050, .011], H, B, .010),
    # fringe: big, small, big
    Lock([(-40, .825), (-52, .760), (-48, .690), (-24, .586)], [.03, .054, .056, .011], H, [.012, .026, .030, .028], .002, lean=.35, tip=.046),
    Lock([(16, .825), (26, .760), (36, .690), (58, .590)], [.03, .052, .056, .011], H, [.014, .030, .034, .032], .002, lean=.35, tip=.048),
    Lock([(-14, .825), (-20, .765), (-8, .690), (20, .578)], [.03, .060, .064, .011], [.020, .036, .042, .026], [.018, .038, .046, .042], .002, lean=.35, tip=.056),
]


def hair():
    return hair_parts(K, functools.partial(strands, LOCKS, shell, form), mix=lambda P, n: smoothstep(.62, .45, P[:, 2]) * .7)


# ------------------------------------------------------------------ the egg: slid onto his head, one side hanging over the temple
C, AX = V(0, .008, .600), tilt(6, 10)
EDGE = loop([(0, 48), (25, 56), (48, 88), (66, 92), (86, 68), (112, 66), (138, 84), (165, 90), (190, 76), (212, 70), (238, 86), (262, 82), (284, 62), (305, 66), (326, 60), (345, 50)], 8)
YOLK_AT = (28.0, 24.0)                   # where the yolk sits: angle round the head, angle down from the top
BUBBLES = ((150, 74, .013), (163, 70, .009), (236, 72, .012), (75, 76, .011), (58, 80, .008), (300, 55, .009))


@functools.lru_cache(None)
def at(a, th, f=hat_seat):
    """point and normal on the seat in egg coordinates"""
    a, th = math.radians(a), math.radians(th)
    d = AX @ V(math.sin(a) * math.sin(th), -math.cos(a) * math.sin(th), math.cos(th))
    return on_surface(f, C + d * .8, -d)


def white(P):
    a, th = polar(P, C, AX)
    lat = (np.degrees(th) - EDGE(a)) * .00520
    q = hat_seat(P)
    yc, _ = at(*YOLK_AT)
    near = np.linalg.norm(P - yc, axis=1)
    t = .0165 + .0100 * np.exp(-((lat + .020) / .020) ** 2) + .024 * smoothstep(.200, .070, near)
    ra = np.radians(a)
    q = q - (.0025 + .0025 * np.cos(3 * ra + .8)) * smoothstep(-.040, 0, lat)            # the crisp edge curls off a little
    d = pad(q, lat, t, .0110)
    for b in BUBBLES:
        p, n = at(*b[:2])
        d = smin(d, sdf.sphere(P, p + n * (.020), b[2]), .010)
    return d * .92


def hat():
    lat = lambda P: (np.degrees(polar(P, C, AX)[1]) - EDGE(polar(P, C, AX)[0])) * .00520

    def fry(P, n):
        a = np.radians(polar(P, C, AX)[0])
        k = np.clip(.60 + .42 * np.cos(4 * a + 1.0) * np.cos(7 * a + 2.0) + .22 * np.cos(11 * a), .12, 1)
        return smoothstep(-.016 - .034 * k, -.001, lat(P)) * (.62 + .38 * k)
    out = [sculpt('hat_' + K, 'head', 'hat', K, 'hat', white, (-.40, -.38, .44), (.40, .42, .96), 1700, h=.0034, cut=lambda P: (hat_seat(P) < .0045) & (lat(P) < -.030), slot2='hatRim', mix=fry)]
    c, n = at(*YOLK_AT)
    B = basis(n)
    c = c + n * .026
    yk = lambda P: smin(sdf.ellipsoid(P, c, (.112, .108, .080), B), sdf.ellipsoid(P, c - n * .004, (.120, .116, .034), B), .030)
    out.append(sculpt(f'hat_{K}_yolk', 'head', 'hat', K, 'yolk', yk, c - .15, c + .15, 460, h=.0036, cut=lambda P: white(P) < -.006, slot2='yolkDeep',
                      mix=lambda P, m: .9 * smoothstep(.050, .000, (P - c) @ n)))
    e = unit(n + V(-.42, -.30, .30))
    v, f, m, _ = applique(yk, c + e * .4, -e, rounded([(-.024, -.007), (.020, -.013), (.028, .000), (.012, .011), (-.018, .011)], .011, 3), .0022, (0, .6), 14, edge=.0022, sink=.001)
    out.append(Part(f'hat_{K}_shine_mark', 'head', 'hat', K, 'light', v, f, m))
    pep = []
    for a, th, s in ((340, 38, .0062), (330, 45, .0048), (352, 33, .0042), (95, 48, .0062), (104, 41, .0046), (200, 40, .0060), (215, 48, .0046), (268, 52, .0058), (258, 60, .0044), (150, 55, .0056)):
        p, m_ = at(a, th, white)
        pep.append(Part('x', 'head', 'hat', K, 'pepper', *revolve(lambda _: [(0, s * .6), (s, -.001)], 6, p, basis(m_), squash=.8)[:3]))
    out.append(merge(f'hat_{K}_pepper_mark', pep))
    ch = []
    for a, th, s, l in ((312, 30, .0125, .5), (70, 52, .0115, 1.6), (178, 46, .0125, .9)):                  # chopped scallion
        p, m_ = at(a, th, white)
        E = basis(unit(m_ + V(.2, -.1, 0) * l))
        v, f, nn = ring(p + m_ * .0045, E, s * .74, .0045, 10, 5, flat=1.2)
        ch.append(Part('x', 'head', 'hat', K, 'chive', v, f, nn))
    out.append(merge(f'hat_{K}_chive', ch))
    return out


# ------------------------------------------------------------------ diner clothes: tee, denim bib with a toast pocket, scarf, turned-up legs
ZS = (.080, .130, .180, .235, .290, .345, .392)
tee = lambda P: pear(P, ZS, (.090, .096, .104, .113, .102, .088, .068))
TOAST = np.array([(-.026, -.027), (.026, -.027), (.029, -.022), (.029, .004), (.035, .012), (.035, .022), (.026, .030), (.010, .029), (0, .026), (-.010, .029), (-.026, .030), (-.035, .022), (-.035, .012), (-.029, .004), (-.029, -.022)])


def outfit():
    out = [sculpt(f'outfit_{K}_tee', 'body', 'outfit', K, 'outfit', lambda P: smax(smax(tee(P), P[:, 2] - .388, .02), .185 - P[:, 2], .006), (-.16, -.15, .17), (.16, .15, .41), 380, h=.0036,
                  cut=lambda P: (P[:, 2] < .19) | ((P[:, 2] > .375) & (polar_body(P)[1] < .05)), slot2='outfitDark', mix=lambda P, n: .5 * smoothstep(.27, .22, P[:, 2]))]

    def seat(P):                                                     # round plush bottom; the legs come out from under it
        d = sdf.ellipsoid(P, (0, .002, .196), (.1335, .1100, .0840))
        d = smin(d, sdf.ellipsoid(P, (0, .002, .240), (.1190, .1010, .0600)), .030)
        return smax(d, P[:, 2] - .250, .008)
    out.append(sculpt(f'outfit_{K}_seat', 'body', 'outfit', K, 'denim', seat, (-.17, -.16, .08), (.17, .16, .27), 520, h=.0032, cut=lambda P: tee(P) < -.004, sym=True, slot2='denimDark',
                      mix=lambda P, n: .7 * smoothstep(.170, .118, P[:, 2])))
    bibt = lambda P: smin(tee(P), seat(P), .004)

    def bib(P):
        a, r = polar_body(P)
        x = ((a + 180) % 360 - 180) * .00185
        w = .066 - .012 * smoothstep(.25, .33, P[:, 2])
        lat = smax(np.abs(x) - w, smax(P[:, 2] - .326, .225 - P[:, 2], .004), .020)
        return pad(tee(P), lat, .0125, .0055)
    out.append(sculpt(f'outfit_{K}_bib', 'body', 'outfit', K, 'denim', bib, (-.10, -.16, .21), (.10, .0, .34), 260, h=.0026, cut=lambda P: (tee(P) < .0015) | (seat(P) < -.003), sym=True))
    top = lambda P: smin(tee(P), smin(seat(P), bib(P), .001), .001)
    st = []
    for s in (1, -1):
        c = sdf.bezier([V(s * .044, -.120, .312), V(s * .058, -.085, .356), V(s * .064, .000, .392), V(s * .050, .070, .352), V(s * .020, .105, .290), V(-s * .012, .116, .238)], 16)
        q = sdf.project(tee, c, 6, .03)
        g_ = unit(sdf.grad(tee, q, .003))
        t_ = np.interp(np.linspace(0, 1, 16), [0, .12, .25, 1], [.0145, .0120, .0045, .0045])
        v, fa, n = sweep(q + g_ * t_[:, None], g_, .0130, .0050, 6, span=112)
        st.append(Part('s', 'body', 'outfit', K, 'denim', v, fa, n))
    out.append(merge(f'outfit_{K}_straps', st))
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(lambda P: tee(P) - .0165, (s * .045, -1, .312), (0, 1, 0), .0115, .0095, 14)) for s in (1, -1)]
    out.append(merge(f'outfit_{K}_buttons', bt))
    v, f, n, m = applique(lambda P: tee(P) - .0125, (0, -1, .266), (0, 1, 0), rounded(TOAST * 1.02, .012, 2), .0075, (0, .80, .90), 26, sink=.003)
    out.append(Part(f'outfit_{K}_toast', 'body', 'outfit', K, 'toast', v, f, n, 'crust', smoothstep(.80, .92, m)))
    out.append(band(K, 'denimDark', seat, .226, .0085, .0060))
    # scarf rolled round the neck, knotted on his left
    def sc(P):
        a, r = polar_body(P)
        ra = np.radians(a)
        z0 = .372 - .010 * np.cos(ra)
        rr = np.interp(P[:, 2], (.34, .392), (.106, .094)) + .0035 * np.cos(ra * 5 + .6)
        return np.hypot((r - rr + .012) / 1.05, (P[:, 2] - z0) / 1.0) - .0225
    k_ = V(.062, -.090, .356)
    knot = lambda P: sdf.union([sc(P), sdf.ellipsoid(P, k_ + V(0, -.008, 0), (.020, .017, .018)),
                                sdf.ellipsoid(P, k_ + V(.022, -.014, -.030), (.015, .0095, .033), sdf.rot((0, 1, 0), -.55)),
                                sdf.ellipsoid(P, k_ + V(-.008, -.019, -.036), (.015, .0095, .034), sdf.rot((0, 1, 0), .20))], .007)
    out.append(sculpt(f'outfit_{K}_scarf', 'body', 'outfit', K, 'scarf', knot, (-.15, -.16, .28), (.15, .14, .42), 560, h=.0028, cut=lambda P: tee(P) < -.003, slot2='scarfDark',
                      mix=lambda P, n: .7 * smoothstep(.366, .345, P[:, 2])))
    out += sleeve(K, [(0, -.028), (.028, -.022), (.045, .000), (.0495, .032), (.0480, .060), (.0465, .072)], 'outfit', 'outfitDark', (.072, .0410, .0110, .0080), 'outfitDark', folds=(4, .0008))
    out += shoes(K, toe=1.06)
    out += leg(K, [(0, .176), (.040, .172), (.0605, .152), (.0672, .124), (.0675, .092), (.0610, .074), (.036, .080)], 'denim', 'denimDark', 'trouser', 20, lambda v: .5 * smoothstep(.150, .110, v[:, 2]) * smoothstep(HIP[0], .01, v[:, 0]), 1.08)
    v, f, n = ring(V(HIP[0], HIP[1], .0790), np.eye(3), .0625, .0125, 18, 6, flat=1.05, squash=1.08)
    out += pair(Part(f'outfit_{K}_turnup_legL', 'legL', 'outfit', K, 'turn', v, f, n), 'legL', 'legR')
    return out


PIECES = [face, hair, hat, outfit]
for _p in PIECES:
    _p.whole_module = True
