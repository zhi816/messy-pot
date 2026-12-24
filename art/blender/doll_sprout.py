"""Sprout boy, v4. Somebody planted him under an upturned flowerpot and a seedling came up through the hole.
Jagged dark hair, a level half-shut gaze, garden clothes."""
import functools
from doll_body import *
from doll_head import *
from chef_body import normals

K = 'sprout'
PALETTE = dict(skin='#f3caa8', blush='#e98f72', white='#fffdf8', light='#ffffff', eyeShade='#d3b197', iris='#6a5140', irisDark='#33261f', lash='#2f2926', brow='#3a332f', lip='#8a4a36',
               hair='#4b4746', hairTip='#7f7772', hat='#bd8263', hatRim='#e3bd9c', soil='#5a4336', soil2='#745848', leaf='#93b45f', leafDark='#6a8c45',
               outfit='#f4ecdc', outfitDark='#93a487', pants='#b39f82', pantsDark='#8f7b5f', turn='#cdbb9c', apron='#5f6b5d', apronTrim='#c79a6b', card='#f4e7c8', button='#e3c07a', shoe='#d6a546', sole='#f1e4c9')
GLOSS = dict(hair=.05, iris=.45, irisDark=.45, white=.35, hat=.12, hatRim=.12, leaf=.35, leafDark=.3, shoe=.70, button=.7)
STRIDE = .50
LIFT = .30


def face():
    """lids level and half down, no lashes, no sparkle: nothing hurries a plant"""
    p = face_part(K, [(.160, .4330, .044, .026, .62), (0, .4640, .030, .017, .45), (0, .5600, .100, .030, .20)], ear_size=1.0)
    m = front_line('mouth_' + K, 'mouth', K, 'lip', face_form, [(-.0150, .4296), (-.005, .4300), (.006, .4306), (.0150, .4326)], [.0010, .0020, .0020, .0010], n=9, lift=.0002)
    a = np.linspace(0, math.pi, 13)
    low = np.stack([.052 * np.cos(a), .0165 - .0590 * np.sin(a) ** .92], 1)                       # outer corner round the bottom to the inner one
    lid = rounded(np.vstack([[(-.0520, .0165)], [(.0520, .0195)], low[1:-1]]), .010, 5)
    e = eyes(K, lid, x=.109, iris=(.0255, .0400), at=(.0, -.0060), look=.0085, glint=(-.36, .24, .0050), flick=None,
             lash=[(0, .0034), (.04, .0058), (.20, .0064), (.33, .0066), (.38, .0050), (.43, .0014), (.46, 0), (.94, 0), (1, .0034)], shut=(.047, .004, .001, False))
    b = [front_line('b', 'eyes', K, 'brow', face_form, [(s * .064, .5480), (s * .092, .5555), (s * .130, .5530)], [.0060, .0082, .0044], t=.0026, n=9, lift=.0004) for s in (1, -1)]
    return [p, m] + e + [merge(f'eyes_{K}_brow', b)]


# ------------------------------------------------------------------ hair: big thick points thrown to one side
_h = loop([(0, .580), (11, .558), (22, .606), (33, .584), (46, .538), (60, .565), (80, .545), (110, .500), (180, .490), (250, .500), (280, .548), (300, .560), (314, .540), (328, .588), (338, .612), (348, .602)], 3)
FLIPS = [flip(p, r, .034) for p, r in (
    ([V(.205, -.030, .640), V(.276, -.020, .596), V(.330, .000, .568), V(.366, .018, .556)], [.066, .054, .034, .012]),
    ([V(.200, .050, .570), V(.258, .066, .522), V(.304, .088, .480), V(.332, .104, .452)], [.062, .051, .033, .012]),
    ([V(-.205, -.030, .650), V(-.272, -.020, .610), V(-.326, .002, .588), V(-.362, .022, .582)], [.066, .054, .034, .012]),
    ([V(-.200, .050, .580), V(-.258, .066, .534), V(-.306, .088, .498), V(-.336, .106, .474)], [.062, .051, .033, .012]),
    ([V(.100, .190, .570), V(.138, .244, .512), V(.166, .284, .470), V(.182, .308, .444)], [.062, .051, .033, .012]),
    ([V(-.110, .190, .570), V(-.148, .240, .508), V(-.176, .278, .464), V(-.192, .300, .436)], [.062, .051, .033, .012]),
    ([V(.000, .210, .560), V(-.004, .268, .498), V(-.010, .304, .450), V(-.016, .324, .418)], [.064, .052, .033, .012]))]
TOP = [flip(p, r, .044) for p, r in (                                        # thrown to his left, seen only without headwear
    ([V(-.070, .000, .770), V(.000, -.004, .868), V(.074, .002, .924), V(.140, .012, .944)], [.112, .084, .050, .014]),
    ([V(.100, .030, .760), V(.180, .040, .818), V(.246, .054, .842), V(.296, .066, .842)], [.092, .068, .040, .013]),
    ([V(-.130, .100, .740), V(-.196, .140, .806), V(-.246, .176, .838), V(-.284, .200, .846)], [.088, .064, .040, .013]),
    ([V(-.020, .140, .760), V(-.004, .216, .826), V(.034, .274, .856), V(.074, .314, .856)], [.100, .070, .042, .013]))]
GROOVES = [Overlap([(22, .600), (14, .67), (-6, .76), (-30, .83)], 1, .018, .080, .018), Overlap([(-22, .606), (-32, .68), (-48, .75), (-66, .82)], -1, .018, .080, .018), Overlap([(60, .575), (58, .64), (48, .72), (30, .80)], 1, .016, .075)]


def hair():
    tint = lambda P, n: .85 * np.maximum(smoothstep(.290, .385, np.hypot(P[:, 0], P[:, 1] - .02)), smoothstep(.60, .53, P[:, 2]) * .7)
    ends = [q.tip for q in FLIPS + TOP]
    return hair_parts(K, hair_form(_h, GROOVES, FLIPS, edge=.030), tris=3600, mix=tint, focus=ends, extra=1300, top=.18, bare=hair_form(_h, GROOVES, FLIPS + TOP, edge=.030))


# ------------------------------------------------------------------ the pot, upside down, and what grew through the hole
O, R = V(-.004, .040, .752), tilt(9, 7)
PROF = [(.084, .176), (.088, .194), (.100, .200), (.196, .200), (.212, .194), (.2195, .180), (.2620, .064), (.2700, .058), (.2980, .056), (.3080, .046), (.3180, -.018), (.3120, -.032), (.2960, -.036), (.2600, -.030), (.2200, .000)]


def leaf(P, base, B, L, W, T, bend, fold=.22):
    """a fat leaf: B columns = along, across, up"""
    q = (P - base) @ B
    u = np.clip(q[:, 0] / L, -.2, 1.2)
    w = W * (.35 + .65 * np.sin(np.pi * np.clip(u, 0, 1) ** .72) ** .8)
    e = np.sqrt(((q[:, 0] - L / 2) / (L / 2)) ** 2 + (q[:, 1] / w) ** 2 + 1e-9)
    lat = (e - 1) * W * .85
    up = q[:, 2] - bend * q[:, 0] ** 2 / L - fold * np.sqrt(q[:, 1] ** 2 + .008 ** 2)
    return pad(up + T / 2, lat, T, T * .48) * .85


def frame3(along, up):
    a = unit(V(*along)); u = V(*up); b = unit(np.cross(u, a))
    return np.stack([a, b, np.cross(a, b)], 1)


S0 = O + R @ V(0, 0, .176)
ST = [S0, S0 + R @ V(.004, 0, .040), S0 + R @ V(-.004, -.002, .080)]
LEAVES = [(ST[2] - R @ V(.004, 0, .006), frame3(R @ V(.90, -.40, .50), R @ V(-.40, -.75, 1)), .196, .072, .024, -.42), (ST[2] - R @ V(-.004, 0, .006), frame3(R @ V(-.86, -.25, .66), R @ V(.5, -.75, 1)), .150, .056, .022, -.36)]


def seedling(P):
    d = smin(sdf.capsule(P, ST[0] - R @ V(0, 0, .02), ST[1], .0165, .0135), sdf.capsule(P, ST[1], ST[2], .0135, .0130), .006)
    for l in LEAVES:
        d = smin(d, leaf(P, *l), .012)
    return d


def hat():
    pr = curve(PROF[1:7], (0, .10, .20, .55, .82, .92, 1.0))
    c = lambda a: np.vstack([PROF[:1], [(r, z) for r, z in PROF[1:6]], [(.2335, .144), (.248, .104)], PROF[6:]])
    v, f, n, (_, row) = revolve(c, 44, O, R)
    loc = sdf.to_local(v, O, R)
    out = [Part('hat_' + K, 'head', 'hat', K, 'hat', v, f, n, 'hatRim', smoothstep(.100, .196, loc[:, 2] + .018 * np.sin(3 * np.arctan2(loc[:, 0], loc[:, 1]) + 1)) * .62)]
    # soil heaped in the hole
    rng = np.random.default_rng(3)
    v, f, n, _ = revolve(lambda a: [(0, .206 - .002), (.030, .202 + .003 * math.cos(3 * a)), (.058, .194 + .003 * math.cos(5 * a + 1)), (.078, .184), (.090, .168)], 20, O, R)
    out.append(Part(f'hat_{K}_soil', 'head', 'hat', K, 'soil', v, f, n, 'soil2', rng.uniform(0, 1, len(v))))
    out.append(sculpt(f'hat_{K}_leaf', 'head', 'hat', K, 'leaf', seedling, (-.26, -.22, .88), (.30, .26, 1.20), 850, h=.0026, cut=lambda P: (P - S0) @ R[:, 2] < .012, slot2='leafDark', soft=.0015,
                      mix=lambda P, n: .85 * np.maximum(smoothstep(.055, .0, np.linalg.norm(P - ST[2], axis=1)), smoothstep(.1, -.5, n[:, 2]))))
    return out


# ------------------------------------------------------------------ garden clothes: raglan shirt, waxed apron with a seed packet in the pocket, rolled trousers, rubber boots
ZS = (.080, .130, .180, .235, .290, .345, .392)
tee = lambda P: pear(P, ZS, (.085, .090, .095, .1035, .100, .088, .068))
APRON = rounded([(.043, .321), (-.043, .321), (-.047, .288), (-.066, .262), (-.116, .246), (-.124, .160), (-.104, .134), (.104, .134), (.124, .160), (.116, .246), (.066, .262), (.047, .288)], .016, 4)


def outfit():
    out = [sculpt(f'outfit_{K}_tee', 'body', 'outfit', K, 'outfit', lambda P: smax(smax(tee(P), P[:, 2] - .380, .014), .185 - P[:, 2], .006), (-.16, -.15, .17), (.16, .15, .41), 300, h=.0036,
                  cut=lambda P: (P[:, 2] < .19) | ((P[:, 2] > .375) & (polar_body(P)[1] < .05)), slot2='outfitDark', mix=lambda P, n: 0 * P[:, 2])]
    out[0].ao_soft = .55
    ov = dungarees(K, tee, [(0, .258), (45, .258), (90, .258), (135, .259), (180, .260)], hem=.080, cuff='turn', slot='pants', slot2='pantsDark')
    out += ov.parts
    v, f, n, m = applique(ov.cloth, (0, -1, .236), (0, 1, 0), APRON - V(0, .236, 0)[:2], .0095, (0, .42, .74, .905, .910), 46, sink=.002, wrap=.118)
    out.append(Part(f'outfit_{K}_apron', 'body', 'outfit', K, 'apron', v, f, n, 'apronTrim', (m > .907) * 1.0))
    st = []
    for s in (1, -1):                                                 # over the shoulders and crossed behind
        c = sdf.bezier([V(s * .031, -.120, .300), V(s * .037, -.112, .330), V(s * .056, -.074, .358), V(s * .072, .000, .372), V(s * .044, .072, .346), V(0, .106, .300), V(-s * .046, .112, .244)], 16)
        q = sdf.project(tee, c, 6, .03)
        g_ = unit(sdf.grad(tee, q, .004))
        u = np.linspace(0, 1, 16)
        t_ = np.interp(u, [0, .13, .24, .85, .95, 1], [.0140, .0130, .0045, .0045, .0135, .0130]) + .0050 * (s < 0) * np.exp(-((u - .80) / .09) ** 2)
        v, fa, n = sweep(q + g_ * t_[:, None], g_, .0120, .0048, 4, span=112)
        st.append(Part('s', 'body', 'outfit', K, 'apronTrim', v, fa, n))
    out.append(merge(f'outfit_{K}_straps', st))
    top = lambda P: ov.cloth(P) - .0090
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(top, (s * .031, -1, .306), (0, 1, 0), .0095, .0085, 9)) for s in (1, -1)]
    bt += [Part('b', 'body', 'outfit', K, 'button', *button(lambda P: ov.cloth(P) - .0065, (s * .044, 1, .2475), (0, -1, 0), .0090, .0085, 9)) for s in (1, -1)]
    out.append(merge(f'outfit_{K}_buttons', bt))
    pk = lambda h, w, r, x=0, z=0: rounded([(x - w, z - h), (x + w, z - h), (x + w, z + h), (x - w, z + h)], r, 3)
    # the packet stands in the pocket: a card with a printed leaf
    turn = lambda q, a: np.asarray(q) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    v, f, n, _ = applique(top, (.012, -1, .222), (0, 1, 0), turn(pk(.034, .025, .005), -.14), .0060, (0, .85), 14, sink=.002)
    out.append(Part(f'outfit_{K}_packet', 'body', 'outfit', K, 'card', v, f, n))
    lf = np.array([(0, -.013), (.0085, -.004), (.0090, .005), (0, .0145), (-.0090, .005), (-.0085, -.004)])
    v, f, n, _ = applique(lambda P: top(P) - .0060, (.0145, -1, .2375), (0, 1, 0), turn(sdf.bezier(np.vstack([lf, lf[:1]]), 14)[:-1], -.5), .0022, (0,), 12, sink=.0015)
    out.append(Part(f'outfit_{K}_print', 'body', 'outfit', K, 'leafDark', v, f, n))
    v, f, n, m = applique(top, (0, -1, .186), (0, 1, 0), rounded([(-.050, .027), (-.047, -.018), (-.036, -.028), (.036, -.028), (.047, -.018), (.050, .027)], .012, 3), .0088, (0, .84), 22, sink=.002)
    out.append(Part(f'outfit_{K}_pocket', 'body', 'outfit', K, 'apron', v, f, n))
    x = np.linspace(-.0475, .0475, 11)
    o = np.stack([x, x * 0 - .4, x * 0 + .2085], 1)
    q = sdf.march(top, o, np.repeat(V(0, 1, 0)[None], 11, 0), .6)
    n = unit(sdf.grad(top, q, .004))
    out.append(Part(f'outfit_{K}_piping', 'body', 'outfit', K, 'apronTrim', *sweep(q + n * .0082, n, .0052, .0040, 5, span=110)))
    v, f, _, _ = revolve(lambda a: curve([(0, .4070), (.030, .4060), (.050, .4005), (.0625, .3900), (.0650, .3780)], 5), 20, squash=SQ)
    out.append(Part(f'outfit_{K}_neck', 'body', 'outfit', K, 'skin', v, f, normals(v, f, weld=True)))
    # small soft collar
    low = loop([(0, .362), (12, .346), (34, .330), (60, .336), (120, .348), (180, .344), (240, .348), (300, .336), (326, .330), (348, .346)], 6)
    col = lambda P: smax(pad(tee(P) - .001, (low(polar_body(P)[0]) - P[:, 2]) * .95, .0120, .0058), P[:, 2] - .390, .006)
    out.append(sculpt(f'outfit_{K}_collar', 'body', 'outfit', K, 'outfitDark', col, (-.15, -.14, .30), (.15, .14, .41), 360, h=.0024, soft=.004, cut=lambda P: tee(P) < .0010))
    out += sleeve(K, [(0, -.028), (.028, -.022), (.045, .000), (.0480, .032), (.0455, .060), (.0420, .078)], 'outfitDark', 'outfit', (.076, .0430, .0125, .0085), 'outfit', folds=(4, .0008))
    out += shoes(K, toe=1.10)
    out += leg(K, [(0, .104), (.0440, .102), (.0500, .096), (.0525, .086), (.0520, .072), (.0475, .064), (.036, .066)], 'shoe', name='boot')
    return out


PIECES = [face, hair, hat, outfit, hands]
for _p in PIECES:
    _p.whole_module = True
