"""Mushroom girl, v4. A shiitake grown over a sleepy child: the cap is a deep bonnet whose gills frame the fringe,
the bob underneath repeats the bell shape, the dress is moss and bark."""
import functools
from doll_body import *
from chef_body import normals

K = 'mushroom'
PALETTE = dict(skin='#fbdcc8', blush='#f58a80', white='#fffaf3', light='#ffffff', eyeShade='#d8b3a4', pupil='#2f2320', iris='#8fae62', lash='#7c3f2c', lip='#a5503f',
               hair='#e9cda3', hairTip='#bd8a58', hat='#7f4b36', hatRim='#cfa37a', flesh='#fff0d6', flesh2='#e2b98a', gill='#f6e3c5', gillDark='#d2a77c',
               outfit='#7d9163', outfitDark='#627549', trim='#fbf0dc', trim2='#e8d2ae', button='#8a5239', sock='#fbf0dc', shoe='#7b4a35', sole='#ecd6b4')
GLOSS = dict(hair=.42, iris=.9, pupil=.9, white=.55, hat=.50, hatRim=.30, shoe=.62, button=.6)
STRIDE = .55          # small steps, so the shoes stay under the skirt

EYE = Eye([(.0700, -.0065), (.0555, .0130), (.0230, .0255), (-.0190, .0270), (-.0500, .0185), (-.0655, -.0020), (-.0550, -.0310), (-.0220, -.0525), (.0180, -.0535), (.0520, -.0360)], x=.114,
          iris=(.0480, .0510), gaze=(.0060, -.0110), pupil=.44, hl=((-.36, .40, .16), (.34, -.34, .08)), lash=((.012, .0040), (.06, .0056), (.20, .0062), (.34, .0052), (.46, .0024)), wing=(.0870, -.0120),
          lower=((.80, .0008), (.88, .0016), (.96, .0022)))


def face():
    p, f = head_part(EYE, K, shadow=.36, ears=False)
    m = front_line('mouth_' + K, 'mouth', K, 'lip', f, [(-.0140, .4345), (-.006, .4362), (.006, .4362), (.0140, .4345)], [.0010, .0021, .0021, .0010], n=9)
    return [p, m] + eye_parts(EYE, K, f)


form = lambda P: hairform(P, .51, .16)


HEM = loop([(0, .412), (58, .404), (100, .424), (140, .430), (180, .426), (220, .430), (260, .424), (302, .404)], 12)


def hem(P):
    """the bob is trimmed in one line, longest beside the cheeks, with a small notch where two strands meet"""
    return HEM(np.degrees(np.arctan2(P[:, 0], -P[:, 1]))) - P[:, 2] - .30 * np.maximum(P[:, 2] - .54, 0) * 10


def shell(P):
    d = form(P) - .020 - .012 * smoothstep(.80, .85, P[:, 2])
    d = smax(d, HEM(np.degrees(np.arctan2(P[:, 0], -P[:, 1]))) + .006 - P[:, 2], .022)
    return smax(d, -window(P, .212, .668), .014)


A, B, H, N = [.012, .024, .028, .030], [.020, .032, .036, .034], [.018, .028, .036, .034], dict(tip=.10)
LOCKS = [
    # back and sides: broad falls from the crown that swell out like the bell of a cap
    Lock([(180, .835), (180, .74), (180, .58), (180, .36)], [.03, .090, .116, .124], H, B, **N),
    Lock([(212, .835), (221, .74), (223, .58), (223, .36)], [.03, .082, .108, .114], H, A, **N),
    Lock([(148, .835), (139, .74), (137, .58), (137, .36)], [.03, .082, .108, .114], H, A, **N),
    Lock([(244, .835), (260, .74), (264, .58), (264, .36)], [.03, .076, .100, .106], H, B, **N),
    Lock([(116, .835), (100, .74), (96, .58), (96, .36)], [.03, .076, .100, .106], H, B, **N),
    Lock([(286, .835), (296, .74), (300, .58), (300, .36)], [.03, .058, .070, .070], H, A, **N),
    Lock([(74, .835), (64, .74), (60, .58), (60, .36)], [.03, .058, .070, .070], H, A, **N),
    # fringe down to the brows: one full curtain whose five falls touch, combed to one side, each ending in a soft point
    Lock([(32, .825), (56, .765), (58, .690), (57, .630), (56, .572)], [.03, .052, .058, .048, .010], [.016, .024, .026, .024, .020], [.010, .018, .022, .022, .022], .002, lean=.3, tip=.040),
    Lock([(-6, .825), (-46, .765), (-48, .690), (-52, .630), (-57, .572)], [.03, .050, .056, .046, .010], [.016, .024, .026, .024, .020], [.010, .018, .022, .022, .022], .002, lean=-.3, tip=.040),
    Lock([(24, .825), (32, .765), (32, .690), (28, .632), (23, .583)], [.03, .046, .052, .046, .010], [.016, .026, .030, .028, .022], [.012, .022, .027, .027, .026], .002, lean=.2, tip=.042),
    Lock([(2, .825), (-22, .765), (-25, .690), (-29, .632), (-34, .580)], [.03, .048, .054, .047, .010], [.016, .026, .030, .028, .022], [.012, .022, .027, .027, .026], .002, lean=-.2, tip=.042),
    Lock([(16, .825), (6, .765), (4, .690), (0, .634), (-6, .588)], [.03, .046, .052, .046, .010], [.018, .028, .034, .031, .023], [.014, .026, .032, .032, .030], .002, tip=.044),
]


def hair():
    return hair_parts(K, functools.partial(strands, LOCKS, shell, form, hem=hem), mix=lambda P, n: smoothstep(.53, .39, P[:, 2]) * .8)


# ------------------------------------------------------------------ the cap: a bonnet tipped back to the nape, so its gills make a halo round the fringe
O, R = V(0, .050, .704), tilt(23, 5)
PROF = np.array([(0, .290), (.075, .281), (.155, .250), (.235, .190), (.298, .116), (.338, .040), (.349, -.012), (.338, -.040), (.320, -.036), (.310, -.012), (.296, .020), (.262, .050)])
_poly = np.vstack([curve(PROF, 60), [(0, .06)]])
_wave = lambda a: .007 * np.cos(2 * a + 1.2) + .006 * np.cos(3 * a) + .007 * np.cos(5 * a + .9)            # nothing that grew is a perfect circle
_wide = lambda a, r: 1 + .016 * np.cos(2 * a + .7) + .012 * np.cos(3 * a + 2.1) + .010 * np.cos(5 * a) * smoothstep(.22, .34, r)


def cap(P):
    q = sdf.to_local(P, O, R)
    a = np.arctan2(q[:, 0], -q[:, 1])
    r = np.hypot(q[:, 0], q[:, 1])
    r = r / _wide(a, r)
    z = q[:, 2] - _wave(a) * smoothstep(.14, .32, r)
    return sdf.poly2d(np.stack([r, z], 1), _poly) * .96


def star(t, L=.100, w=.0270):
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
    a = sculpt(f'hat_{K}_little{tag}', 'head', 'hat', K, 'hat', cp, top - .065 * s, top + .065 * s, 190, h=.0026, slot2='hatRim', mix=lambda P, m: smoothstep(.022, -.004, (P - top) @ ax / s))
    b = sculpt(f'hat_{K}_stem{tag}', 'head', 'hat', K, 'gill', st, c - .06, c + .08, 100, h=.0026, cut=lambda P: (cap(P) < -.003) | (cp(P) < -.004), slot2='gillDark', mix=lambda P, m: .5 * smoothstep(.02, .045, (P - c) @ ax / s))
    return [a, b]


def hat():
    loc = lambda P: sdf.to_local(P, O, R)
    v, f, _, _ = revolve(lambda a: curve(PROF, (0, .07, .14, .21, .28, .35, .42, .49, .55, .60, .642, .682, .722, .77, .83, 1)), 40)       # rows and columns, so the outline stays round
    a, r = np.arctan2(v[:, 0], -v[:, 1]), np.hypot(v[:, 0], v[:, 1])
    v = np.stack([v[:, 0] * _wide(a, r), v[:, 1] * _wide(a, r), v[:, 2] + _wave(a) * smoothstep(.14, .32, r)], 1) @ R.T + O
    v = sdf.project(cap, v, 3, .004)
    out = [Part('hat_' + K, 'head', 'hat', K, 'hat', v, f, unit(sdf.grad(cap, v, .004)), 'hatRim', smoothstep(.036, -.026, loc(v)[:, 2] - _wave(np.arctan2(loc(v)[:, 0], -loc(v)[:, 1]))) ** 1.2)]
    d = R @ unit(V(-.17, -.88, .56))
    t = np.linspace(0, math.tau, 48, endpoint=False)
    r = star(t)
    v, f, n, m = applique(cap, O + d * .7, -d, np.stack([np.cos(t + .22) * r, np.sin(t + .22) * r], 1), .0070, (0,), 48, edge=.0055, sink=.002)
    out.append(Part(f'hat_{K}_star', 'head', 'hat', K, 'flesh', v, f, n, 'flesh2', .0 * m))
    # paler flecks where the skin of the cap has split
    fl = []
    for x, y, s, turn in ((.60, -.50, .020, .3), (.44, -.76, .012, 1.0), (-.74, -.24, .018, 2.0), (.05, .55, .022, .6), (-.50, .42, .014, 1.7), (.55, .38, .015, 2.6), (.30, .92, .013, .9), (-.28, .86, .019, 2.2), (-.92, .30, .012, 1.2)):
        e = R @ unit(V(x, y, .52))
        c, n = on_surface(cap, O + e * .7, -e)
        fl.append(Part('x', 'head', 'hat', K, 'hatRim', *revolve(lambda a: [(0, .0034), (s * .95, .0026), (s * 1.2, -.0015)], 10, c, basis(n) @ sdf.rot((0, 0, 1), turn), squash=.62)[:3]))
    out.append(merge(f'hat_{K}_flecks', fl))
    # gills: fat pleats fanning from the rolled rim in to the hair
    M, rr = 32, (.324, .304, .276, .240)
    v, m = [], []
    for j, r0 in enumerate(rr):
        for i in range(M * 2):
            a = i / (M * 2) * math.tau
            deep = (0, .010)[i % 2] if j else 0                         # every second line lies deeper
            v.append([math.sin(a) * r0, -math.cos(a) * r0, (-.030, -.030, -.018, .004)[j] + deep + _wave(a) * (1, .8, .4, 0)[j]])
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
def sdf_r(a, z):
    """radius of the dress at angle a (radians) and height z: soft folds that open towards the hem"""
    return np.interp(z, (.095, .125, .17, .22, .265, .30, .345, .392), (.184, .174, .154, .133, .112, .101, .088, .068)) + .0055 * smoothstep(.275, .105, z) * np.cos(a * 8)


def dress(P, grow=0.0):
    a, r = polar_body(P)
    z = P[:, 2]
    R_ = sdf_r(np.radians(a), z)
    d = (r - R_ - grow) * .82
    d = smax(d, .112 - z, .014)
    return d


def outfit():
    zs = (.390, .372, .338, .300, .268, .240, .205, .170, .138, .1175, .1125, .1160, .150, .158)
    v, f, _, (_, row) = revolve(lambda a: [(max(sdf_r(a, z) - (0, 0, .004, .022, 9)[max(0, i - 9)], .002), z) for i, z in enumerate(zs)], 40, squash=SQ)
    out = [Part(f'outfit_{K}_dress', 'body', 'outfit', K, 'outfit', v, f, normals(v, f, weld=True), 'outfitDark', np.where(row > 9, 1, .9 * smoothstep(.160, .112, v[:, 2])))]
    # collar: two round petals in front, two behind
    low = loop([(0, .352), (14, .334), (45, .312), (80, .322), (100, .330), (135, .316), (166, .330), (180, .346), (194, .330), (225, .316), (260, .330), (280, .322), (315, .312), (346, .334)], 7)
    col = lambda P: pad(dress(P), (low(polar_body(P)[0]) - P[:, 2]) * .95, .0125, .0060)
    out.append(sculpt(f'outfit_{K}_collar', 'body', 'outfit', K, 'trim', lambda P: smax(col(P), P[:, 2] - .392, .006), (-.15, -.14, .28), (.15, .14, .41), 410, h=.0026,
                      cut=lambda P: dress(P) < .0015, slot2='trim2', mix=lambda P, n: .7 * smoothstep(.016, .002, P[:, 2] - low(polar_body(P)[0]))))
    # apron: wraps the front, hem cut like the edge of a cap
    hem = lambda a: .158 - .0070 * np.abs(np.cos(np.radians(a) * 6.0)) ** .7

    def apr(P):
        a, _ = polar_body(P)
        a = (a + 180) % 360 - 180
        side = (np.abs(a) - 62) * .0025
        lat = smax(side, smax((hem(a) - P[:, 2]) * .9, P[:, 2] - .262, .004), .030)
        return pad(dress(P), lat, .0085, .0041)
    out.append(sculpt(f'outfit_{K}_apron', 'body', 'outfit', K, 'trim', apr, (-.19, -.20, .12), (.19, .04, .28), 410, h=.0026, cut=lambda P: dress(P) < .0012, slot2='trim2',
                      mix=lambda P, n: .75 * smoothstep(.020, .003, P[:, 2] - hem(((polar_body(P)[0] + 180) % 360) - 180))))
    out.append(band(K, 'outfitDark', lambda P: dress(P, .003), .262, .0105, .0080))
    out.append(bow_back(K, 'outfitDark', lambda P: dress(P, .003), .262, 1.05))
    # pocket: a little mushroom
    top = lambda P: dress(P) - .0085
    cp = np.array([(-.031, -.004), (-.029, .012), (-.017, .024), (0, .028), (.017, .024), (.029, .012), (.031, -.004), (.020, -.009), (0, -.010), (-.020, -.009)])
    v, f, n, _ = applique(top, (0, -1, .198), (0, 1, 0), rounded([(-.011, .0), (.011, .0), (.013, -.020), (-.013, -.020)], .008, 2), .0050, (0,), 10, sink=.002)
    out.append(Part(f'outfit_{K}_stalk', 'body', 'outfit', K, 'trim2', v, f, n))
    v, f, n, _ = applique(top, (0, -1, .198), (0, 1, 0), sdf.bezier(np.vstack([cp, cp[:1]]), 20)[:-1], .0085, (0,), 16, sink=.002, center=(0, .008))
    out.append(Part(f'outfit_{K}_pocket', 'body', 'outfit', K, 'button', v, f, n))
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(dress, (0, -1, z), (0, 1, 0), .0105, .0095, 9)) for z in (.320, .288)]
    out.append(merge(f'outfit_{K}_buttons', bt))
    out += sleeve(K, [(0, -.030), (.030, -.024), (.050, .000), (.058, .034), (.053, .066), (.036, .084)], 'outfit', 'outfitDark', (.086, .0300, .0100, .0085), 'trim', mix=lambda t: .8 * smoothstep(.045, .085, t))
    out += shoes(K, strap='trim')
    out += leg(K, [(0, .160), (.033, .158), (.0355, .122), (.0410, .112), (.0450, .102), (.0430, .092), (.0360, .082)], 'sock', 'trim2', 'sock', mix=lambda v: .5 * smoothstep(.110, .092, v[:, 2]))
    return out


PIECES = [face, hair, hat, outfit, hands]
for _p in PIECES:
    _p.whole_module = True
