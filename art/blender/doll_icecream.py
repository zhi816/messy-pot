"""Ice-cream girl, v4. A cone landed upside down on her and is melting: mint with broken chocolate, long lilac hair whose ends hang
like drops that have not let go yet, drooping raspberry eyes."""
import functools
from doll_body import *
from doll_head import *
from chef_body import normals, waffle

K = 'icecream'
PALETTE = dict(skin='#fde2d2', blush='#f3aca4', white='#fffdf8', light='#ffffff', eyeShade='#d9b9a6', iris='#a85f66', irisDark='#7a3a46', lash='#5f4560', brow='#8d7a99', lip='#a5505a',
               hair='#a99db6', hairTip='#d3c6d8', hat='#b5d6c0', hatRim='#e6f1e4', cone='#d9a566', coneDark='#a8703a', chip='#5d4036',
               outfit='#fbf5ea', outfitDark='#e4d8c6', dress='#e9c795', dressDark='#c89a5e', trim='#b5d6c0', button='#5d4036', sock='#fbf5ea', shoe='#6b4b40', sole='#f1e2cd')
GLOSS = dict(hair=.06, iris=.30, irisDark=.30, white=.35, hat=.46, hatRim=.40, cone=.10, coneDark=.05, chip=.45, shoe=.60, button=.6)
STRIDE = .55
LIFT = .30


def face():
    """tall ovals that sag towards the temples, as if they were melting too"""
    p = face_part(K, [(0, .4640, .028, .016, .50), (0, .5600, .100, .030, .22)])
    m = front_line('mouth_' + K, 'mouth', K, 'lip', face_form, [(-.0105, .4330), (-.0050, .4300), (.0015, .4292), (.0085, .4312)], [.0010, .0020, .0020, .0010], n=9, lift=.0002)
    lid = [(-.0400, .0010), (-.0360, .0270), (-.0170, .0425), (.0090, .0420), (.0310, .0270), (.0430, .0020), (.0425, -.0270), (.0270, -.0470), (.0010, -.0530), (-.0240, -.0440), (-.0380, -.0230)]
    b = [front_line('b', 'eyes', K, 'brow', face_form, [(s * .078, .5605), (s * .098, .5610), (s * .122, .5520)], [.0024, .0040, .0018], t=.0018, n=8, lift=.0004) for s in (1, -1)]
    return [p, m] + eyes(K, lid, x=.107, iris=(.0250, .0410), at=(.002, -.0060), look=.0045, glint=(-.30, .46, .0062), flick=(.470, .0150, .0010, .0062),
                         lash=[(0, .0006), (.06, .0026), (.18, .0050), (.32, .0058), (.44, .0060), (.52, .0042), (.58, .0012), (.62, 0), (.96, 0), (1, .0006)], shut=(.041, .012, -.004, True)) \
        + [merge(f'eyes_{K}_brow', b), cheeks(K, [(.153, .4410, .0195)])]


# ------------------------------------------------------------------ hair: a round fringe, then fat drops down to the shoulder blades
_h = loop([(0, .566), (13, .578), (24, .556), (38, .550), (52, .566), (64, .546), (78, .480), (96, .420), (130, .395), (180, .390), (230, .395), (264, .420), (282, .480), (296, .546), (308, .566), (324, .546), (340, .550), (350, .560)], 4)
GROOVES = [Overlap([(13, .580), (10, .65), (0, .73), (-18, .82)], 1, .020, .080), Overlap([(-52, .570), (-50, .64), (-42, .72), (-28, .80)], 1, .016, .070), Overlap([(52, .570), (52, .64), (46, .72), (34, .80)], -1, .016, .070)] \
    + [Groove([(a, .44), (a + k, .56), (a + k * 2, z)], .020, .026) for a, k, z in ((87, 1, .68), (111, 2, .74), (138, 1, .70), (166, 0, .76), (194, 0, .72), (222, -1, .76), (249, -2, .70), (273, -1, .68))]
#          angle, height of the tip, thickness at the top and near the tip
DROPS = [(76, .390, .046, .050), (98, .345, .050, .056), (124, .305, .054, .062), (152, .275, .056, .066), (180, .290, .056, .066), (208, .262, .056, .066), (236, .315, .054, .062), (262, .335, .050, .056), (284, .400, .046, .050)]


def drops(P, d):
    for a, z, r0, r1 in DROPS:
        n = V(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)
        x = on_dome(a, .56)[0] - n * (r0 - .008)                      # they leave the shell high up, each at its own height
        c = sdf.bezier([on_dome(a, .66 + .03 * math.sin(a * 7))[0] - n * (r0 - .001), x, x + V(0, 0, -.06), V(*(x - n * .018)[:2], z + r1 + (.50 - z) * .30), V(*(x - n * .012)[:2], z + r1)], 10)
        r = np.interp(np.linspace(0, 1, 10), [0, .5, .82, 1], [r0, r0 * .92, r1, r1 * .96])
        near = np.where(np.hypot(P[:, 0] - x[0], P[:, 1] - x[1]) < .22)[0]
        if len(near):
            e = functools.reduce(np.minimum, [sdf.capsule(P[near], c[i], c[i + 1], r[i], r[i + 1]) for i in range(9)])
            d[near] = smin(d[near], e, .022)
    return d


def hair():
    out = hair_parts(K, hair_form(_h, GROOVES, (), edge=.040, extra=drops), tris=3800, extra=1200, top=.18, mix=lambda P, n: .95 * smoothstep(.50, .30, P[:, 2]) + .5 * smoothstep(.62, .55, P[:, 2]) * smoothstep(-.10, -.20, P[:, 1]))
    out[0].ao_soft = .6                                                # the runs would leave their shade behind when another hat is worn
    return out


# ------------------------------------------------------------------ the scoop: a frilled skirt, runs of every length below it, the cone tipped forward on top
C, AX = V(0, .022, .640), tilt(3, -5)
DRIPS = [(-38, 15, 24), (-6, 12, 13), (31, 16, 29), (68, 13, 16), (101, 17, 36), (139, 14, 20), (174, 18, 33), (212, 15, 24), (249, 16, 27), (287, 14, 18)]            # angle, half width, length (degrees)


def _edge():
    """high and even between the drips; every drip ends in a half circle"""
    g = np.arange(-60, 421).astype(float)
    e = 66 + 5 * np.sin(np.radians(g * 2 + 40)) + 6 * (1 - np.cos(np.radians(g))) / 2
    for c, w, l in DRIPS:
        x = np.abs((g - c + 180) % 360 - 180) / w
        e = e + l * np.sqrt(np.clip(1 - x ** 2.2, 0, 1))
    k = np.hanning(13)[1:-1]
    e = np.convolve(e, k / k.sum(), 'same')
    return lambda a: np.interp(np.asarray(a) % 360, g, e)


EDGE = _edge()
lat_of = rim(EDGE)
CO, CR = V(.022, .012, .900), tilt(-4, 13)


def glaze(P):
    a, th = polar(P, C, AX)
    lat, deg = lat_of(a, th), np.degrees(th)
    ph = np.radians(a)
    t = .0230 + .0100 * np.exp(-((lat + .024) / .020) ** 2) + .014 * smoothstep(62, 30, deg)
    d = pad(dome(P) + .004, lat, t + .004, .0170) * .90
    # squeezed out all round when the cone came down
    q = (P - CO) @ CR
    ph, r = np.arctan2(q[:, 0], q[:, 1]), np.hypot(q[:, 0], q[:, 1])
    fr = np.hypot((r - .142 - .009 * np.cos(ph * 5 + 1) - .006 * np.cos(ph * 8)) / 1.15, dome(P) - .026 - .004 * np.cos(ph * 3)) - .030
    return smin(d, fr, .022)


def cone(u, t):
    a = u * math.tau
    r = .118 * (1 - t) + .020 * t + .006 * np.sin(np.pi * t)
    d = np.stack([np.sin(a), -np.cos(a), a * 0], 1)
    p = d * r[:, None]
    p[:, 2] = t * .215
    return p @ CR.T + CO, unit(d + V(0, 0, .45)) @ CR.T


def hat():
    out = [sculpt('hat_' + K, 'head', 'hat', K, 'hat', glaze, (-.40, -.36, .44), (.40, .40, .98), 2350, h=.0032, weight=lambda P: .14 + .30 * smoothstep(-.060, -.020, lat_of(*polar(P, C, AX))), slot2='hatRim', soft=.006,
                  cut=lambda P: ((dome(P) < .004) & (lat_of(*polar(P, C, AX)) < -.030)) | (np.linalg.norm(((P - CO) @ CR)[:, :2], axis=1) < .090) & (((P - CO) @ CR)[:, 2] > -.02),
                  mix=lambda P, n: .70 * smoothstep(-.034, -.004, lat_of(*polar(P, C, AX))) + .30 * smoothstep(.86, .93, P[:, 2]))]
    v, f, n, H = waffle(cone, 6, 3, .20, h=.0052)
    out.append(Part(f'hat_{K}_cone', 'head', 'hat', K, 'cone', v, f, n, 'coneDark', H * .8))
    v, f, n, _ = revolve(lambda a: curve([(.104, .034), (.119, .036), (.1285, .027), (.1310, .006), (.1290, -.022), (.120, -.034)], 7), 26, CO, CR)
    out.append(Part(f'hat_{K}_lip', 'head', 'hat', K, 'cone', v, f, n))
    v, f, n, _ = revolve(lambda a: curve([(0, .028), (.012, .0255), (.0215, .015), (.0265, 0), (.0285, -.014), (.022, -.020)], 7), 14, CO + CR @ V(0, 0, .213), CR)
    out.append(Part(f'hat_{K}_tip', 'head', 'hat', K, 'cone', v, f, n))
    # chocolate broken with a knife: every piece has its own corners
    rng, ch = np.random.default_rng(11), []
    for a, th in ((-20, 57), (12, 50), (40, 62), (62, 52), (92, 66), (120, 56), (150, 70), (176, 52), (205, 64), (232, 54), (262, 68), (290, 54), (318, 66), (-2, 68), (72, 80), (268, 86), (172, 86)):
        a, th = math.radians(a + rng.uniform(-5, 5)), math.radians(th)
        d = AX @ V(math.sin(a) * math.sin(th), -math.cos(a) * math.sin(th), math.cos(th))
        c, n = on_surface(glaze, C + d * .7, -d)
        if lat_of(*polar(c[None], C, AX))[0] > -.024:
            continue                                                     # would hang over the edge
        m, turn, s = rng.integers(3, 6), rng.uniform(0, 6), rng.uniform(.0140, .0235)
        w = np.sort(rng.uniform(.0, .5, m) + np.arange(m)) / m * math.tau + turn
        B = basis(unit(n + rng.normal(0, .16, 3)))
        ring_ = np.stack([np.cos(w) * s, np.sin(w) * s * .8, w * 0], 1)
        lo, hi = ring_ @ B.T + c - n * .006, (ring_ * .74) @ B.T + c + B[:, 2] * .0062
        v = np.vstack([lo, hi, (c + B[:, 2] * .0066)[None]])
        f = [q for i in range(m) for q in ((i, (i + 1) % m, m + (i + 1) % m), (i, m + (i + 1) % m, m + i), (m + i, m + (i + 1) % m, 2 * m))]
        v, f = v[np.array(f)].reshape(-1, 3), np.arange(3 * len(f)).reshape(-1, 3)              # flat facets
        nn = normals(v, f)
        if (nn * (v - c)).sum() < 0:
            f, nn = f[:, ::-1], -nn
        ch.append(Part('c', 'head', 'hat', K, 'chip', v, f, nn))
    out.append(merge(f'hat_{K}_chips', ch))
    return out


# ------------------------------------------------------------------ cream bodice, a skirt baked in the waffle iron, mint running down over it
ZS, RS = (.230, .265, .300, .345, .392), (.116, .108, .100, .088, .068)
bodice = lambda P: pear(P, ZS, RS)
flare = lambda z: np.interp(z, (.112, .150, .190, .225, .262, .275), (.186, .172, .152, .130, .109, .106))


def skirt(P):
    a, r = polar_body(P)
    return smax((r - flare(P[:, 2])) * .85, .112 - P[:, 2], .006)


RUNS = [(-52, 17, .044), (-20, 13, .070), (11, 15, .038), (40, 14, .082), (74, 17, .046), (108, 15, .074), (142, 17, .042), (176, 15, .066), (210, 17, .040), (244, 15, .078), (278, 16, .050)]


def _runs():
    g = np.arange(-60, 421).astype(float)
    e = g * 0 + .008
    for c, w, l in RUNS:
        e = e + l * np.sqrt(np.clip(1 - np.abs(((g - c + 180) % 360 - 180) / w) ** 2.2, 0, 1))
    k = np.hanning(9)[1:-1]
    e = .244 - np.convolve(e, k / k.sum(), 'same')
    s = np.gradient(e) / np.radians(1) / .14                          # steepness, so the rims are equally round everywhere
    return lambda a: (np.interp(a % 360, g, e), np.sqrt(1 + np.interp(a % 360, g, s) ** 2))


RUN = _runs()


def outfit():
    zs = (.380, .366, .345, .318, .290, .266, .250)
    v, f, _, _ = revolve(lambda a: [(np.interp(z, ZS, RS), z) for z in zs], 28, squash=SQ)
    out = [Part(f'outfit_{K}_bodice', 'body', 'outfit', K, 'outfit', v, f, normals(v, f, weld=True), 'outfitDark', .5 * smoothstep(.300, .262, v[:, 2]))]
    out[0].ao_soft = .6
    v, f, _, _ = revolve(lambda a: curve([(0, .4070), (.030, .4060), (.050, .4005), (.0625, .3900), (.0650, .3780)], 5), 20, squash=SQ)
    out.append(Part(f'outfit_{K}_neck', 'body', 'outfit', K, 'skin', v, f, normals(v, f, weld=True)))

    def surf(u, t):
        a, z = u * math.tau, .262 - t * .144
        r = flare(z)
        d = np.stack([np.sin(a), -np.cos(a) * SQ, a * 0], 1)
        n = unit(np.stack([np.sin(a), -np.cos(a) / SQ, a * 0 + .48], 1))
        p = d * r[:, None]
        p[:, 2] = z
        return p, n
    v, f, n, H = waffle(surf, 11, 2, .20, h=.0050)
    out.append(Part(f'outfit_{K}_skirt', 'body', 'outfit', K, 'dress', v, f, n, 'dressDark', H * .75))
    v, f, _, (_, row) = revolve(lambda a: [(.176, .1300), (.1865, .1270), (.1925, .1190), (.1890, .1110), (.1790, .1085), (.1700, .1130), (.004, .150)], 40, squash=SQ)       # rolled hem, closed underneath
    out.append(Part(f'outfit_{K}_hem', 'body', 'outfit', K, 'dress', v, f, normals(v, f, weld=True), 'dressDark', 1.0 * (row > 4)))

    def run(P):
        lo, k = RUN(polar_body(P)[0])
        lat = np.maximum((lo - P[:, 2]) / k, P[:, 2] - .272)
        th = .0135 + .0050 * np.exp(-((lat + .015) / .012) ** 2)
        return pad(np.minimum(skirt(P), bodice(P)) - .001, lat, th, .0085) * .9
    out.append(sculpt(f'outfit_{K}_glaze', 'body', 'outfit', K, 'trim', run, (-.22, -.20, .13), (.22, .20, .29), 1150, h=.0026, weight=lambda P: .2 + .5 * smoothstep(.022, .008, P[:, 2] - RUN(polar_body(P)[0])[0]), soft=.003, cut=lambda P: np.minimum(skirt(P), bodice(P)) < .0020, slot2='hatRim',
                      mix=lambda P, n: .7 * smoothstep(.030, .004, P[:, 2] - RUN(polar_body(P)[0])[0])))
    # round collar with a chocolate bow
    low = loop([(0, .356), (10, .338), (38, .318), (80, .326), (140, .332), (180, .330), (220, .332), (280, .326), (322, .318), (350, .338)], 6)
    col = lambda P: smax(pad(bodice(P) - .001, (low(polar_body(P)[0]) - P[:, 2]) * .95, .0120, .0058), P[:, 2] - .390, .006)
    out.append(sculpt(f'outfit_{K}_collar', 'body', 'outfit', K, 'trim', col, (-.15, -.14, .29), (.15, .14, .41), 400, h=.0024, soft=.004, cut=lambda P: bodice(P) < .0010, slot2='hatRim',
                      mix=lambda P, n: .6 * smoothstep(.016, .002, P[:, 2] - low(polar_body(P)[0]))))
    over_ = lambda P: bodice(P) - .0115
    B_ = rounded([(-.037, .0165), (-.0375, -.0165), (-.0085, -.0070), (.0085, -.0070), (.0375, -.0165), (.037, .0165), (.0085, .0070), (-.0085, .0070)], .0075, 4)
    v, f, n, m = applique(over_, (0, -1, .343), (0, 1, 0), B_, .0095, (0, .55, .85), 30, edge=.0070, sink=.006)
    out.append(Part(f'outfit_{K}_tie', 'body', 'outfit', K, 'button', v, f, n))
    out.append(Part(f'outfit_{K}_knot', 'body', 'outfit', K, 'button', *button(lambda P: over_(P) - .0060, (0, -1, .343), (0, 1, 0), .0100, .0100, 12)))
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(bodice, (0, -1, z), (0, 1, 0), .0095, .0090, 9)) for z in (.310, .284)]
    out.append(merge(f'outfit_{K}_buttons', bt))
    out += sleeve(K, [(0, -.030), (.030, -.024), (.048, .000), (.0540, .030), (.0545, .056), (.0545, .074)], 'outfit', 'outfitDark', (.074, .0530, .0125, .0100), 'trim', seg=20, folds=(6, .0016), mix=lambda t: .5 * smoothstep(.05, .08, t))
    out += shoes(K, strap='trim')
    out += leg(K, [(.0400, .1080), (.0465, .1065), (.0510, .1000), (.0515, .0920), (.0480, .0860), (.0420, .0850)], 'sock', name='rim')          # the sock is turned down over the edge of the shoe
    out += leg(K, [(0, .160), (.033, .158), (.0350, .122), (.0385, .108), (.0420, .100), (.0400, .090), (.0360, .080)], 'sock', 'outfitDark', 'sock', mix=lambda v: .5 * smoothstep(.110, .092, v[:, 2]))
    return out


PIECES = [face, hair, hat, outfit, hands]
for _p in PIECES:
    _p.whole_module = True
