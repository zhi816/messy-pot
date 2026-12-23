"""Mushroom girl, v4. A shiitake grown over a sleepy child: the cap is a deep bonnet whose gills frame the fringe,
the bob underneath repeats the bell shape, the dress is moss and bark."""
import functools
from doll_body import *

K = 'mushroom'
PALETTE = dict(skin='#fbdcc8', blush='#f58a80', white='#fffaf3', light='#ffffff', eyeShade='#d8b3a4', pupil='#2f2320', iris='#8fae62', lash='#7c3f2c', lip='#a5503f',
               hair='#e9cda3', hairTip='#bd8a58', hat='#7f4b36', hatRim='#cfa37a', flesh='#fff0d6', flesh2='#e2b98a', gill='#f6e3c5', gillDark='#d2a77c',
               outfit='#7d9163', outfitDark='#627549', trim='#fbf0dc', trim2='#e8d2ae', button='#8a5239', sock='#fbf0dc', shoe='#7b4a35', sole='#ecd6b4')
GLOSS = dict(hair=.42, iris=.9, pupil=.9, white=.55, hat=.50, hatRim=.30, shoe=.62, button=.6)

EYE = Eye([(.0620, .0040), (.0470, .0180), (.0160, .0235), (-.0200, .0235), (-.0460, .0165), (-.0590, -.0030), (-.0470, -.0290), (-.0180, -.0465), (.0150, -.0475), (.0450, -.0310)],
          iris=(.0385, .0430), gaze=(.0080, -.0090), hl=((-.36, .34, .135),), lash=((-.015, .0034), (.06, .0054), (.20, .0058), (.34, .0048), (.46, .0024)), wing=(.0800, -.0040),
          lower=((.80, .0008), (.88, .0016), (.96, .0022)))


def face():
    p, f = head_part(EYE, K, shadow=.36, ears=False)
    m = front_line('mouth_' + K, 'mouth', K, 'lip', f, [(-.0140, .4345), (-.006, .4362), (.006, .4362), (.0140, .4345)], [.0010, .0021, .0021, .0010])
    return [p, m] + eye_parts(EYE, K, f)


form = lambda P: hairform(P, .52, -.24)


def shell(P):
    d = form(P) - .020 - .012 * smoothstep(.80, .85, P[:, 2])
    d = smax(d, .414 - P[:, 2], .024)
    return smax(d, -window(P, .205, .655), .014)


A, B = [.012, .024, .028, .022], [.020, .030, .034, .028]
R4 = dict(tip=.040)
LOCKS = [
    # back: broad falls from the crown whose ends kick out like the rim of a cap
    Lock([(180, .835), (180, .74), (180, .58), (180, .412)], [.03, .084, .100, .092], [.018, .026, .030, .026], B, .006, **R4),
    Lock([(212, .835), (221, .74), (224, .58), (221, .416)], [.03, .078, .094, .086], [.018, .026, .030, .026], A, .008, **R4),
    Lock([(148, .835), (139, .74), (136, .58), (139, .416)], [.03, .078, .094, .086], [.018, .026, .030, .026], A, .008, **R4),
    Lock([(244, .835), (260, .74), (264, .58), (260, .420)], [.03, .072, .088, .080], [.018, .026, .030, .026], B, .010, **R4),
    Lock([(116, .835), (100, .74), (96, .58), (100, .420)], [.03, .072, .088, .080], [.018, .026, .030, .026], B, .010, **R4),
    # sides, framing the cheeks
    Lock([(286, .835), (296, .74), (299, .58), (299, .424)], [.03, .056, .064, .048], [.018, .026, .030, .026], A, .010, **R4),
    Lock([(74, .835), (64, .74), (61, .58), (61, .424)], [.03, .056, .064, .048], [.018, .026, .030, .026], A, .010, **R4),
    # fringe down to the brows: a wide sweep and two smaller falls
    Lock([(24, .825), (40, .760), (46, .680), (44, .586)], [.03, .054, .058, .034], [.016, .024, .028, .022], [.012, .022, .024, .022], .002, tip=.044),
    Lock([(20, .825), (-14, .765), (-34, .690), (-44, .584)], [.03, .060, .066, .034], [.016, .024, .030, .022], [.014, .026, .030, .026], .002, lean=.3, tip=.050),
    Lock([(22, .825), (12, .765), (4, .690), (-2, .582)], [.03, .054, .062, .034], [.016, .026, .032, .024], [.016, .032, .036, .032], .002, tip=.052),
]


def hair():
    return hair_parts(K, functools.partial(strands, LOCKS, shell, form), mix=lambda P, n: smoothstep(.52, .37, P[:, 2]) * .85)


# ------------------------------------------------------------------ the cap: a bonnet tipped back to the nape, so its gills make a halo round the fringe
O, R = V(0, .058, .704), tilt(29, 5)
PROF = np.array([(0, .290), (.075, .280), (.155, .247), (.235, .186), (.298, .112), (.336, .038), (.343, -.016), (.322, -.050), (.290, -.048), (.268, -.018), (.262, .010)])
_poly = np.vstack([curve(PROF, 60), [(0, .02)]])


def cap(P):
    q = sdf.to_local(P, O, R)
    a = np.arctan2(q[:, 0], -q[:, 1])
    r = np.hypot(q[:, 0], q[:, 1]) / (1 + .016 * np.cos(2 * a + .7) + .012 * np.cos(3 * a + 2.1) + .010 * np.cos(5 * a) * smoothstep(.22, .34, np.hypot(q[:, 0], q[:, 1])))
    z = q[:, 2] - (.007 * np.cos(2 * a + 1.2) + .006 * np.cos(3 * a) + .007 * np.cos(5 * a + .9)) * smoothstep(.14, .32, r)
    return sdf.poly2d(np.stack([r, z], 1), _poly) * .96


def star(t, L=.108, w=.0235):
    """outline of three crossed leaf-shaped cuts, the way a cook dresses a shiitake"""
    best = np.zeros(len(t))
    r = np.linspace(.004, L, 160)[None]
    for k in range(3):
        c, s = np.abs(np.cos(t - k * math.pi / 3)), np.abs(np.sin(t - k * math.pi / 3))
        ok = r * s[:, None] <= w * np.maximum(1 - (r * c[:, None] / L) ** 2, 0) ** .8 + 1e-9
        best = np.maximum(best, r[0][np.where(ok, np.arange(160), 0).max(1)])
    return best


def little(c, ax, s, tag):
    """a baby mushroom"""
    B = basis(ax)
    top = c + ax * .046 * s

    def cp(P):
        q = sdf.to_local(P, top, B) / s
        d = sdf.ellipsoid(q, (0, 0, .002), (.047, .047, .040))
        return smax(d, -.008 + .012 * (1 - (np.hypot(q[:, 0], q[:, 1]) / .047) ** 2) - q[:, 2], .014) * s
    st = lambda P: smin(sdf.capsule(P, c - ax * .02, c + ax * .044 * s, .0190 * s, .0145 * s), sdf.sphere(P, c, .021 * s), .012)
    a = sculpt(f'hat_{K}_little{tag}', 'head', 'hat', K, 'hat', cp, top - .065 * s, top + .065 * s, 230, h=.0026, slot2='hatRim', mix=lambda P, m: smoothstep(.022, -.004, (P - top) @ ax / s))
    b = sculpt(f'hat_{K}_stem{tag}', 'head', 'hat', K, 'gill', st, c - .06, c + .08, 130, h=.0026, cut=lambda P: (cap(P) < -.003) | (cp(P) < -.004), slot2='gillDark', mix=lambda P, m: .5 * smoothstep(.02, .045, (P - c) @ ax / s))
    return [a, b]


def hat():
    loc = lambda P: sdf.to_local(P, O, R)
    seat = lambda P: (np.hypot(*loc(P)[:, :2].T) < .272) & (loc(P)[:, 2] < .02)
    p = sculpt('hat_' + K, 'head', 'hat', K, 'hat', cap, (-.40, -.36, .52), (.40, .46, 1.02), 1300, h=.0045, cut=seat, slot2='hatRim',
               mix=lambda P, n: smoothstep(.040, -.030, loc(P)[:, 2]) ** 1.2)
    out = [p]
    d = R @ unit(V(-.20, -.66, .72))
    t = np.linspace(0, math.tau, 48, endpoint=False)
    r = star(t)
    v, f, n, m = applique(cap, O + d * .7, -d, np.stack([np.cos(t + .22) * r, np.sin(t + .22) * r], 1), .0075, (0, .5), 48, edge=.0050, sink=.002)
    out.append(Part(f'hat_{K}_star', 'head', 'hat', K, 'flesh', v, f, n, 'flesh2', .75 * smoothstep(.6, .0, m)))
    # paler flecks where the skin of the cap has split
    fl = []
    for x, y, s, turn in ((.60, -.50, .020, .3), (.44, -.76, .012, 1.0), (-.74, -.24, .018, 2.0), (.05, .55, .022, .6), (-.50, .42, .014, 1.7), (.55, .38, .015, 2.6)):
        e = R @ unit(V(x, y, .52))
        q = np.linspace(0, math.tau, 10, endpoint=False)
        v, f, n, _ = applique(cap, O + e * .7, -e, np.stack([np.cos(q + turn) * s * 1.25, np.sin(q + turn) * s * .72], 1), .0034, (0,), 10, edge=.0030, sink=.001)
        fl.append(Part('x', 'head', 'hat', K, 'hatRim', v, f, n))
    out.append(merge(f'hat_{K}_flecks', fl))
    # gills: fat pleats fanning from the rolled rim in to the hair
    M, rr = 56, (.318, .304, .276, .240)
    v, m = [], []
    wave = lambda a: .007 * np.cos(2 * a + 1.2) + .006 * np.cos(3 * a) + .007 * np.cos(5 * a + .9)
    for j, r0 in enumerate(rr):
        for i in range(M * 2):
            a = i / (M * 2) * math.tau
            deep = (0, .004, .009, .009)[i % 2 * 3] if j else 0                         # every second line lies deeper
            v.append([math.sin(a) * r0, -math.cos(a) * r0, (-.046, -.040, -.022, .000)[j] + deep + wave(a) * (1, .8, .4, 0)[j]])
            m.append((i % 2) * (.35, .85, .9, 1)[j] + (.0, .0, .1, .45)[j])
    M *= 2
    v = np.array(v) @ R.T + O
    fs = []
    for j in range(len(rr) - 1):
        for i in range(M):
            k = (i + 1) % M
            a, b = j * M, (j + 1) * M
            fs += [(a + i, b + k, a + k), (a + i, b + i, b + k)]
    fs = np.array(fs)
    nn = np.zeros_like(v)
    fn = np.cross(v[fs[:, 1]] - v[fs[:, 0]], v[fs[:, 2]] - v[fs[:, 0]])
    if (fn @ R[:, 2]).sum() > 0:
        fs, fn = fs[:, ::-1], -fn
    for k in range(3):
        np.add.at(nn, fs[:, k], fn)
    out.append(Part(f'hat_{K}_gills', 'head', 'hat', K, 'gill', v, fs, unit(unit(nn) - R[:, 2] * .25), 'gillDark', np.array(m)))
    # a family growing on her left
    for i, (x, y, z, s, lean) in enumerate(((.80, -.42, .40, 1.15, (.55, -.2, 1)), (.93, -.10, .26, .80, (1, .0, .7)))):
        e = R @ unit(V(x, y, z))
        c, n = on_surface(cap, O + e * .7, -e)
        out += little(c - n * .004, unit(n * .55 + unit(V(*lean)) * .6), s, i)
    return out


# ------------------------------------------------------------------ moss dress, petal collar, scalloped cook's apron
def dress(P, grow=0.0):
    a, r = polar_body(P)
    z = P[:, 2]
    k = smoothstep(.275, .105, z)
    R_ = np.interp(z, (.095, .125, .17, .22, .265, .30, .345, .392), (.184, .174, .154, .133, .112, .101, .088, .068)) + .0065 * k * np.cos(np.radians(a) * 8)
    d = (r - R_ - grow) * .82
    d = smax(d, .112 - z, .014)
    return d


def outfit():
    body = lambda P: smax(smax(dress(P), P[:, 2] - .388, .02), -smax((polar_body(P)[1] - .150) * .8, P[:, 2] - .138, .01), .006)
    out = [sculpt(f'outfit_{K}_dress', 'body', 'outfit', K, 'outfit', body, (-.23, -.21, .07), (.23, .21, .41), 760, h=.0036, slot2='outfitDark',
                  cut=lambda P: (P[:, 2] > .372) & (polar_body(P)[1] < .05), mix=lambda P, n: .9 * smoothstep(.160, .112, P[:, 2]))]
    # collar: two round petals in front, two behind
    low = loop([(0, .352), (14, .334), (45, .312), (80, .322), (100, .330), (135, .316), (166, .330), (180, .346), (194, .330), (225, .316), (260, .330), (280, .322), (315, .312), (346, .334)], 7)
    col = lambda P: pad(dress(P), (low(polar_body(P)[0]) - P[:, 2]) * .95, .0125, .0060)
    out.append(sculpt(f'outfit_{K}_collar', 'body', 'outfit', K, 'trim', lambda P: smax(col(P), P[:, 2] - .392, .006), (-.15, -.14, .28), (.15, .14, .41), 460, h=.0026,
                      cut=lambda P: dress(P) < .0015, slot2='trim2', mix=lambda P, n: .7 * smoothstep(.016, .002, P[:, 2] - low(polar_body(P)[0]))))
    # apron: wraps the front, hem cut like the edge of a cap
    hem = lambda a: .158 - .0070 * np.abs(np.cos(np.radians(a) * 6.0)) ** .7

    def apr(P):
        a, _ = polar_body(P)
        a = (a + 180) % 360 - 180
        side = (np.abs(a) - 62) * .0025
        lat = smax(side, smax((hem(a) - P[:, 2]) * .9, P[:, 2] - .262, .004), .030)
        return pad(dress(P), lat, .0085, .0041)
    out.append(sculpt(f'outfit_{K}_apron', 'body', 'outfit', K, 'trim', apr, (-.19, -.20, .12), (.19, .04, .28), 460, h=.0026, cut=lambda P: dress(P) < .0012, slot2='trim2',
                      mix=lambda P, n: .75 * smoothstep(.020, .003, P[:, 2] - hem(((polar_body(P)[0] + 180) % 360) - 180))))
    out.append(band(K, 'outfitDark', lambda P: dress(P, .003), .262, .0105, .0080))
    out.append(bow_back(K, 'outfitDark', lambda P: dress(P, .003), .262, 1.05))
    # pocket: a little mushroom
    top = lambda P: dress(P) - .0085
    cp = np.array([(-.031, -.004), (-.029, .012), (-.017, .024), (0, .028), (.017, .024), (.029, .012), (.031, -.004), (.020, -.009), (0, -.010), (-.020, -.009)])
    v, f, n, _ = applique(top, (0, -1, .198), (0, 1, 0), rounded([(-.011, .0), (.011, .0), (.013, -.020), (-.013, -.020)], .008, 2), .0050, (0,), 10, sink=.002)
    out.append(Part(f'outfit_{K}_stalk', 'body', 'outfit', K, 'trim2', v, f, n))
    v, f, n, _ = applique(top, (0, -1, .198), (0, 1, 0), sdf.bezier(np.vstack([cp, cp[:1]]), 26)[:-1], .0085, (0, .7), 20, sink=.002, center=(0, .008))
    out.append(Part(f'outfit_{K}_pocket', 'body', 'outfit', K, 'button', v, f, n))
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(dress, (0, -1, z), (0, 1, 0), .0105, .0095, 14)) for z in (.320, .288)]
    out.append(merge(f'outfit_{K}_buttons', bt))
    out += sleeve(K, [(0, -.030), (.030, -.024), (.050, .000), (.058, .034), (.053, .066), (.036, .084)], 'outfit', 'outfitDark', (.086, .0300, .0100, .0085), 'trim', mix=lambda t: .8 * smoothstep(.045, .085, t))
    out += shoes(K, strap='trim')
    out += leg(K, [(0, .160), (.033, .158), (.0355, .122), (.0410, .112), (.0450, .102), (.0430, .092), (.0360, .082)], 'sock', 'trim2', 'sock', mix=lambda v: .5 * smoothstep(.110, .092, v[:, 2]))
    return out


PIECES = [face, hair, hat, outfit, hands]
for _p in PIECES:
    _p.whole_module = True
