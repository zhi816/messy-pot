"""Fried-egg boy, v4. A soft egg has slid onto his bed hair and hangs over one temple; clothes are a small diner's: tee, denim bib, toast pocket."""
import functools
from doll_body import *

K = 'egg'
PALETTE = dict(skin='#f3c7a2', blush='#ef7d68', white='#fffaf3', light='#ffffff', eyeShade='#cfa48f', pupil='#1c2036', iris='#4a68a0', lash='#6b3a24', lip='#94452f', brow='#5b3323',
               hair='#6f4230', hairTip='#a56a40', hat='#fffaf0', hatRim='#c98638', yolk='#ffb42e', yolkDeep='#f1861a', pepper='#4d3a33', chive='#7fa34a',
               outfit='#fbf1df', outfitDark='#e6d3b4', denim='#5f7690', denimDark='#47596f', turn='#a9bccb', button='#ffb42e', scarf='#e8a033', scarfDark='#c47a1c', toast='#f7dfb0', crust='#b8763a',
               sock='#fbf1df', shoe='#e8a033', sole='#fbf1df')
GLOSS = dict(hair=.42, iris=.9, pupil=.9, white=.55, hat=.45, hatRim=.45, yolk=1.0, yolkDeep=.9, shoe=.62, button=.85)

EYE = Eye([(.0690, .0085), (.0520, .0265), (.0170, .0355), (-.0220, .0340), (-.0510, .0195), (-.0660, -.0060), (-.0500, -.0310), (-.0130, -.0430), (.0250, -.0405), (.0540, -.0190)], x=.114,
          iris=(.0505, .0470), gaze=(.0130, -.0030), pupil=.50, hl=((-.36, .38, .24), (.32, -.38, .13)), star=True, frame=.0060,
          lash=((0, .95), (.08, 1.25), (.22, 1.35), (.38, 1.10), (.5, .85), (.75, .68), (.95, .85), (1, .95)))


def face():
    p, f = head_part(EYE, K, shadow=.30)
    m = front_line('mouth_' + K, 'mouth', K, 'lip', f, [(-.0165, .4335), (-.006, .4350), (.006, .4342), (.0170, .4375)], [.0011, .0022, .0023, .0011], n=9)
    return [p, m] + eye_parts(EYE, K, f)


form = lambda P: hairform(P, .52, -.2)


def shell(P):
    d = form(P) - .022 - .012 * smoothstep(.80, .85, P[:, 2])
    d = smax(d, .530 + .036 * smoothstep(.10, -.10, P[:, 1]) - P[:, 2], .024)
    return smax(d, -window(P, .222, .668), .014)


# thick pointed tufts, each a different size, all pushed over to one side
A, B, H, T = [.012, .024, .025, .012], [.020, .034, .036, .018], [.020, .036, .042, .014], dict(tip=.10)
LOCKS = [
    Lock([(180, .835), (174, .74), (170, .61), (192, .420)], [.03, .082, .092, .001], H, B, .004, lean=.3, **T),
    Lock([(208, .835), (215, .74), (216, .61), (238, .440)], [.03, .074, .084, .001], H, A, .010, lean=.3, **T),
    Lock([(150, .835), (136, .74), (128, .61), (146, .432)], [.03, .076, .086, .001], H, A, .006, lean=.3, **T),
    Lock([(234, .835), (247, .75), (252, .63), (268, .478)], [.03, .068, .076, .001], H, B, .012, lean=.3, **T),
    Lock([(116, .835), (102, .75), (94, .64), (106, .476)], [.03, .068, .076, .001], H, B, .010, lean=.3, **T),
    Lock([(262, .835), (275, .75), (281, .66), (290, .522)], [.03, .060, .066, .001], H, A, .010, lean=.3, **T),
    Lock([(90, .835), (79, .75), (72, .66), (72, .522)], [.03, .060, .066, .001], H, A, .010, **T),
    # fringe: big, small, big
    Lock([(-40, .825), (-54, .760), (-52, .690), (-30, .596)], [.03, .054, .058, .013], H, [.012, .026, .030, .028], .002, lean=.35, tip=.056),
    Lock([(16, .825), (28, .760), (39, .690), (62, .590)], [.03, .054, .060, .013], H, [.014, .030, .034, .032], .002, lean=.35, tip=.056),
    Lock([(-14, .825), (-20, .765), (-8, .690), (18, .590)], [.03, .060, .064, .013], [.020, .036, .042, .026], [.018, .038, .046, .042], .002, lean=.35, tip=.066),
]


def hair():
    return hair_parts(K, functools.partial(strands, LOCKS, shell, form), mix=lambda P, n: smoothstep(.62, .45, P[:, 2]) * .7)


# ------------------------------------------------------------------ the egg: slid onto his head, one side hanging over the temple
C, AX = V(0, .008, .600), tilt(6, 10)
EDGE = loop([(0, 47), (22, 54), (44, 84), (62, 91), (82, 72), (104, 60), (128, 70), (152, 78), (176, 66), (200, 58), (224, 70), (246, 73), (268, 58), (290, 56), (312, 62), (334, 54)], 7)
CRISP = lambda a: 1.4 * np.sin(np.radians(a) * 9 + .4) + 1.0 * np.sin(np.radians(a) * 13 + 2.0)            # little crinkles of a fried rim
lat_of = lambda a, th: (np.degrees(th) - EDGE(a) - CRISP(a)) * .00520
YOLK_AT = (28.0, 24.0)                   # where the yolk sits: angle round the head, angle down from the top
BUBBLES = ((146, 62, .020, .008), (164, 66, .015, .006), (238, 60, .019, .008), (70, 74, .018, .007), (52, 74, .014, .005), (305, 47, .016, .007))


@functools.lru_cache(None)
def at(a, th, f=hat_seat):
    """point and normal on the seat in egg coordinates"""
    a, th = math.radians(a), math.radians(th)
    d = AX @ V(math.sin(a) * math.sin(th), -math.cos(a) * math.sin(th), math.cos(th))
    return on_surface(f, C + d * .8, -d)


def white(P):
    a, th = polar(P, C, AX)
    lat = lat_of(a, th)
    q = hat_seat(P)
    yc, _ = at(*YOLK_AT)
    near = np.linalg.norm(P - yc, axis=1)
    t = .0165 + .0100 * np.exp(-((lat + .020) / .020) ** 2) + .024 * smoothstep(.200, .070, near)
    ra = np.radians(a)
    q = q - (.0025 + .0025 * np.cos(3 * ra + .8)) * smoothstep(-.040, 0, lat)            # the crisp edge curls off a little
    for b in BUBBLES:                                                                    # blisters: soft swellings, not balls
        t = t + b[3] * np.exp(-(np.linalg.norm(P - at(*b[:2])[0], axis=1) / b[2]) ** 2 * 1.3)
    return pad(q, lat, t, .0110) * .92


def hat():
    lat = lambda P: lat_of(*polar(P, C, AX))

    def fry(P, n):
        a = np.radians(polar(P, C, AX)[0])
        k = np.clip(.60 + .42 * np.cos(4 * a + 1.0) * np.cos(7 * a + 2.0) + .22 * np.cos(11 * a), .12, 1)
        return smoothstep(-.012 - .036 * k, -.006, lat(P)) * (.60 + .40 * k)
    out = [sculpt('hat_' + K, 'head', 'hat', K, 'hat', white, (-.40, -.38, .44), (.40, .42, .96), 1600, h=.0034, cut=lambda P: (hat_seat(P) < .0045) & (lat(P) < -.030), slot2='hatRim', mix=fry)]
    c, n = at(*YOLK_AT)
    B = basis(n)
    c = c + n * .026
    yk = lambda P: smin(sdf.ellipsoid(P, c, (.112, .108, .080), B), sdf.ellipsoid(P, c - n * .004, (.120, .116, .034), B), .030)
    v, f, _, _ = revolve(lambda a: curve(np.array([(0, .080), (.040, .075), (.080, .056), (.106, .026), (.119, .004), (.120, -.014), (.112, -.026)]), 8), 26, c, B)
    v = sdf.project(yk, v, 4, .01)
    out.append(Part(f'hat_{K}_yolk', 'head', 'hat', K, 'yolk', v, f, unit(sdf.grad(yk, v, .004)), 'yolkDeep', .9 * smoothstep(.050, .000, (v - c) @ n)))
    e = unit(n + V(-.42, -.30, .30))                                                        # one painted glint, so the yolk reads as wet even far away
    p, m_ = on_surface(yk, c + e * .4, -e)
    out.append(Part(f'hat_{K}_shine_mark', 'head', 'hat', K, 'light', *revolve(lambda _: [(0, .0022), (.016, .0018), (.021, -.0012)], 12, p, basis(m_) @ sdf.rot((0, 0, 1), .15), squash=.42)[:3]))
    pep = []
    for a, th, s in ((340, 38, .0062), (330, 45, .0048), (352, 33, .0042), (95, 48, .0062), (104, 41, .0046), (200, 40, .0060), (215, 48, .0046), (268, 52, .0058), (258, 60, .0044), (150, 55, .0056)):
        p, m_ = at(a, th, white)
        pep.append(Part('x', 'head', 'hat', K, 'pepper', *revolve(lambda _: [(0, s * .6), (s, -.001)], 6, p, basis(m_), squash=.8)[:3]))
    out.append(merge(f'hat_{K}_pepper_mark', pep))
    ch = []
    for a, th, s, l in ((312, 30, .0125, .5), (70, 52, .0115, 1.6), (178, 46, .0125, .9)):                  # chopped scallion
        p, m_ = at(a, th, white)
        E = basis(unit(m_ + V(.2, -.1, 0) * l))
        v, f, nn = ring(p + m_ * .0045, E, s * .74, .0045, 9, 4, flat=1.2)
        ch.append(Part('x', 'head', 'hat', K, 'chive', v, f, nn))
    out.append(merge(f'hat_{K}_chive', ch))
    return out


# ------------------------------------------------------------------ diner clothes: tee, denim bib with a toast pocket, scarf, turned-up legs
ZS = (.080, .130, .180, .235, .290, .345, .392)
tee = lambda P: pear(P, ZS, (.085, .090, .095, .1035, .100, .088, .068))
TOAST = np.array([(-.026, -.027), (.026, -.027), (.029, -.022), (.029, .004), (.035, .012), (.035, .022), (.026, .030), (.010, .029), (0, .026), (-.010, .029), (-.026, .030), (-.035, .022), (-.035, .012), (-.029, .004), (-.029, -.022)])


def outfit():
    out = [sculpt(f'outfit_{K}_tee', 'body', 'outfit', K, 'outfit', lambda P: smax(smax(tee(P), P[:, 2] - .388, .02), .185 - P[:, 2], .006), (-.16, -.15, .17), (.16, .15, .41), 380, h=.0036,
                  cut=lambda P: (P[:, 2] < .19) | ((P[:, 2] > .375) & (polar_body(P)[1] < .05)), slot2='outfitDark', mix=lambda P, n: .5 * smoothstep(.27, .22, P[:, 2]))]

    prof = np.vstack([curve(np.array([(.108, .246), (.118, .240), (.1255, .214), (.1290, .186), (.1285, .164), (.1200, .146), (.095, .138)]), 24), [(0, .136), (0, .246)]])

    def seat(P):                                                     # flush with the legs, which come out from under a soft fold
        return sdf.poly2d(np.stack([np.hypot(P[:, 0], (P[:, 1] - .002) / .79), P[:, 2]], 1), prof) * .92
    out.append(sculpt(f'outfit_{K}_seat', 'body', 'outfit', K, 'denim', seat, (-.17, -.16, .08), (.17, .16, .27), 440, h=.0032, cut=lambda P: tee(P) < -.004, sym=True, slot2='denimDark',
                      mix=lambda P, n: .7 * smoothstep(.172, .138, P[:, 2]) * smoothstep(.10, .0, np.abs(P[:, 0]))))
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
        c = sdf.bezier([V(s * .044, -.120, .312), V(s * .058, -.085, .356), V(s * .064, .000, .392), V(s * .050, .070, .352), V(s * .020, .105, .290), V(-s * .012, .116, .238)], 13)
        on = lambda P: smin(tee(P), seat(P), .014)
        q = sdf.project(on, c, 6, .03)
        g_ = unit(sdf.grad(on, q, .004))
        t_ = np.interp(np.linspace(0, 1, 13), [0, .12, .25, 1], [.0145, .0120, .0045, .0045])
        v, fa, n = sweep(q + g_ * t_[:, None], g_, .0130, .0050, 4, span=112)
        st.append(Part('s', 'body', 'outfit', K, 'denim', v, fa, n))
    out.append(merge(f'outfit_{K}_straps', st))
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(lambda P: tee(P) - .0165, (s * .045, -1, .312), (0, 1, 0), .0115, .0095, 9)) for s in (1, -1)]
    out.append(merge(f'outfit_{K}_buttons', bt))
    v, f, n, m = applique(lambda P: tee(P) - .0125, (0, -1, .266), (0, 1, 0), rounded(TOAST * 1.02, .012, 2), .0075, (0, .82), 22, sink=.003)
    out.append(Part(f'outfit_{K}_toast', 'body', 'outfit', K, 'toast', v, f, n, 'crust', smoothstep(.80, .92, m)))
    out.append(band(K, 'denimDark', lambda P: smin(tee(P), seat(P), .012), .240, .0100, .0065))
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
    out.append(sculpt(f'outfit_{K}_scarf', 'body', 'outfit', K, 'scarf', knot, (-.15, -.16, .28), (.15, .14, .42), 460, h=.0028, cut=lambda P: tee(P) < -.003, slot2='scarfDark',
                      mix=lambda P, n: .7 * smoothstep(.366, .345, P[:, 2])))
    out += sleeve(K, [(0, -.028), (.028, -.022), (.045, .000), (.0495, .032), (.0490, .060), (.0440, .074)], 'outfit', 'outfitDark', (.070, .0455, .0110, .0085), 'outfitDark', folds=(4, .0008))
    out += shoes(K, toe=1.06)
    out += leg(K, [(0, .176), (.040, .172), (.0600, .160), (.0670, .140), (.0675, .092), (.0610, .074), (.036, .080)], 'denim', 'denimDark', 'trouser', 20, lambda v: .5 * smoothstep(.150, .110, v[:, 2]) * smoothstep(HIP[0], .01, v[:, 0]), 1.20)
    v, f, n = ring(V(HIP[0], HIP[1], .0790), np.eye(3), .0625, .0125, 18, 6, flat=1.05, squash=1.18)
    out += pair(Part(f'outfit_{K}_turnup_legL', 'legL', 'outfit', K, 'turn', v, f, n), 'legL', 'legR')
    return out


PIECES = [face, hair, hat, outfit]
for _p in PIECES:
    _p.whole_module = True
