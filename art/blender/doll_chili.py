"""Chili boy, v4. One whole chili worn crosswise like a forage cap, stalk cocked to one side and the hot tip curling up on the other;
short wine-dark hair whose ends lick upwards like small flames, a lowered lid and one raised brow, a kitchen jacket."""
import functools
from doll_body import *
from doll_head import *
from chef_body import normals

K = 'chili'
PALETTE = dict(skin='#ecbd98', blush='#e2805f', white='#fffdf8', light='#ffffff', eyeShade='#cfa891', iris='#5f9c97', irisDark='#35686b', lash='#3f2a2c', brow='#5a3336', lip='#8f4236',
               hair='#744547', hairTip='#c98660', hat='#b8322a', hatRim='#de6a3c', leaf='#7f9b52', leafDark='#566f3a',
               outfit='#575b62', outfitDark='#43474e', trim='#f3e8d2', trimDark='#d9c6a4', button='#c9402f', scarf='#b8372e', scarfDark='#8c2822', pants='#a39c92', pantsDark='#7f786f', shoe='#4c4344', sole='#f1e4c9')
GLOSS = dict(hair=.05, iris=.35, irisDark=.35, white=.35, hat=.72, hatRim=.68, leaf=.25, leafDark=.2, shoe=.62, button=.8, outfit=.06)
STRIDE = .50
LIFT = .42             # low lids: he tips his head further back, or the hair hides his eyes from the game's camera


def star_poly(n, r0, r1, turn=0.0):
    a = turn + np.arange(2 * n) / n * math.pi
    r = np.where(np.arange(2 * n) % 2, r1, r0)
    return np.stack([np.sin(a) * r, np.cos(a) * r], 1)


def face():
    """the lid is one straight line that drops towards the nose; a bar of light in the eye, one brow up: he knows it is hot"""
    p = face_part(K, [(.160, .4330, .044, .026, .70), (0, .4640, .030, .017, .50), (0, .5600, .100, .030, .22)], ear_size=1.0, high=(134, 142))
    m = front_line('mouth_' + K, 'mouth', K, 'lip', face_form, [(-.0150, .4312), (-.006, .4290), (.006, .4300), (.0190, .4372)], [.0010, .0021, .0022, .0011], n=10, lift=.0002)
    a = np.linspace(0, math.pi, 13)
    low = np.stack([.0545 * np.cos(a), .012 - .0490 * np.sin(a) ** .86 + .010 * np.cos(a)], 1)
    lid = rounded(np.vstack([[(-.0545, .0030)], [(.0570, .0270)], low[1:-1]]), .008, 5)
    e = eyes(K, lid, x=.109, iris=(.0270, .0410), at=(.0, -.0030), look=.0080, glint=None, flick=None,
             lash=[(0, .0030), (.04, .0056), (.20, .0066), (.33, .0072), (.40, .0070), (.46, .0040), (.52, 0), (.94, 0), (1, .0030)], shut=(.048, .006, .005, True))
    bar, wing = [], []
    for s in (1, -1):                                                      # a window, not a dot
        P = Print(s, .109)
        c = np.array([.0080 * s - .0085 * s, .0055])
        bar.append(P.patch('l', K, 'light', c + rounded([(-.0034, -.0115), (.0034, -.0115), (.0034, .0105), (-.0034, .0105)], .0034, 3), .0034, c, (1,)))
        wing.append(P.patch('w', K, 'lash', sdf.bezier([(.0440, .0250), (.0560, .0335), (.0740, .0440), (.0790, .0450), (.0720, .0330), (.0615, .0175), (.0560, .0080), (.0500, .0160)], 18), .0036, (.057, .025), (1,)))
    bar, wing = merge(f'eyes_{K}_light', bar), merge(f'eyes_{K}_wing', wing)
    line = next(q for q in e if q.name.endswith('_lash') and q.group == 'eyes')
    line.v = line.v + line.n * .0005                                            # a straight lid spans the eye in few steps: lift it clear of the iris
    for q in e + [bar, wing]:
        q.pivot = (0, -.200, .509)                                          # his lids are low: from above nothing of the white may show while he blinks
    b = [front_line('b', 'eyes', K, 'brow', face_form, pts, [.0080, .0098, .0076, .0026], t=.0028, n=10, lift=.0004)
         for pts in ([(.058, .5640), (.080, .5790), (.108, .5870), (.140, .5770)], [(-.054, .5430), (-.080, .5530), (-.110, .5620), (-.146, .5600)])]
    return [p, m] + e[:-1] + [bar, wing, e[-1], merge(f'eyes_{K}_brow', b)]


# ------------------------------------------------------------------ hair: short, thrown to his right, every end licks upwards
_h = loop([(0, .592), (10, .616), (20, .640), (30, .624), (41, .572), (46, .590), (55, .546), (63, .566), (78, .530), (104, .512), (140, .490), (180, .478), (220, .490), (256, .512), (280, .528),
           (295, .546), (304, .522), (312, .566), (323, .540), (333, .584), (346, .560)], 3)


def lick(x, y, z, k, r=.058, out=.128, up=.078, side=0.0):
    """one flame: leaves the shell low, swings out and turns up into a short thick point"""
    o, d, t = V(x, y, z), unit(V(*k, 0)), unit(V(-k[1], k[0], 0)) * side
    return flip([o, o + d * out * .46 + V(0, 0, -.026), o + d * out * .82 + V(0, 0, -.018) + t * .3, o + d * out + V(0, 0, up * .38) + t * .7, o + d * out * .97 + V(0, 0, up) + t], [r, r * .95, r * .78, r * .48, .007], .034)


FLIPS = [lick(.212, -.028, .566, (.99, .10), .054, .122, .050), lick(-.212, -.028, .568, (-.99, .10), .054, .122, .050),
         lick(.176, .112, .540, (.72, .69), .062, .118, .050, -.050), lick(.040, .180, .512, (.18, .98), .066, .118, .060, -.056), lick(-.104, .166, .508, (-.50, .87), .066, .118, .056, -.056), lick(-.196, .070, .552, (-.92, .40), .058, .114, .056, -.030)]
TOP = [flip(p, r, .052) for p, r in (                                        # a fire without its hat: every tongue leans the same way
    ([V(-.020, .020, .770), V(-.050, .010, .866), V(-.040, .000, .934), V(.018, -.006, .984), V(.060, -.006, 1.014)], [.142, .112, .078, .036, .007]),
    ([V(.110, .040, .760), V(.146, .036, .832), V(.176, .032, .878), V(.224, .030, .912), V(.246, .030, .926)], [.106, .080, .052, .022, .007]),
    ([V(-.140, .040, .740), V(-.200, .034, .806), V(-.216, .030, .858), V(-.186, .026, .912), V(-.170, .026, .936)], [.100, .074, .050, .022, .007]),
    ([V(-.010, .140, .760), V(-.034, .210, .822), V(-.030, .238, .878), V(.010, .240, .926), V(.028, .238, .944)], [.108, .082, .054, .022, .007]))]
GROOVES = [Overlap([(19, .640), (12, .70), (-6, .77), (-34, .83)], -1, .018, .085, .018), Overlap([(-27, .588), (-34, .67), (-48, .75), (-68, .82)], -1, .017, .075, .018), Overlap([(43, .590), (44, .66), (38, .74), (22, .81)], 1, .017, .075, .018)]


def hair():
    glow = lambda P, n: np.clip(.85 * smoothstep(.052, .098, dome(P)) * smoothstep(.535, .600, P[:, 2]) * smoothstep(.76, .70, P[:, 2]) + .45 * smoothstep(.600, .545, P[:, 2]) * smoothstep(-.02, -.12, P[:, 1]) * smoothstep(.235, .275, np.abs(P[:, 0])) + .85 * smoothstep(.880, 1.01, P[:, 2]), 0, 1)          # ember only where a flame ends
    return hair_parts(K, hair_form(_h, GROOVES, FLIPS, edge=.030), tris=3500, mix=glow, focus=[q.tip for q in FLIPS], extra=1300, top=.18, bare=hair_form(_h, GROOVES, FLIPS + TOP, edge=.030))


# ------------------------------------------------------------------ the chili, bent over his head from ear to ear
Y0 = .034
SPINE = sdf.bezier([V(-.176, Y0, .782), V(-.085, Y0, .816), V(.020, Y0, .826), V(.120, Y0, .806), V(.212, Y0 - .004, .766), V(.288, Y0 - .010, .742), V(.341, Y0 - .016, .768), V(.358, Y0 - .020, .836), V(.340, Y0 - .022, .902), V(.306, Y0 - .022, .930)], 40)
GIRTH = np.interp(np.linspace(0, 1, 40), [0, .10, .22, .36, .50, .64, .78, .90, 1], [.138, .150, .152, .136, .108, .078, .053, .030, .008])
WIDE = lambda x: 1.06 + .34 * np.exp(-((x - .01) / .155) ** 4)                # deeper than it is high where it crosses the crown, or hair would be missing behind it
STALK = unit(V(-.76, -.16, .62))


def pepper(P):
    q = np.stack([P[:, 0], (P[:, 1] - Y0) / WIDE(P[:, 0]) + Y0, P[:, 2]], 1)
    near = np.full(len(P), 9.)
    for i in range(39):
        near = np.minimum(near, sdf.capsule(q, SPINE[i], SPINE[i + 1], GIRTH[i], GIRTH[i + 1]))
    # shoulders round the stalk, two long shallow dents along the body
    w = q - SPINE[0]
    h = w @ STALK
    e = unit(np.cross(STALK, V(0, 1, 0)))
    a, r = np.arctan2(w @ np.cross(STALK, e), w @ e), np.linalg.norm(w - h[:, None] * STALK, axis=1)
    near = near + smoothstep(.03, .10, h) * (.0070 * np.cos(3 * a + .7) * smoothstep(.015, .08, r) + .016 * np.exp(-(r / .042) ** 2))
    b = np.arctan2(q[:, 1] - Y0, q[:, 2] - .80)
    dent = np.exp(-((b + .62) / .20) ** 2) + .8 * np.exp(-((b - .70) / .22) ** 2)
    return (near + .0065 * dent * smoothstep(-.22, -.06, P[:, 0]) * smoothstep(.32, .18, P[:, 0])) * .84


def hat():
    tip = SPINE[-1]
    # rows along the spine, columns round it: highlights run clean from end to end
    M = 28
    T = unit(np.gradient(SPINE, axis=0))
    side = np.repeat(V(0, 1, 0)[None], 40, 0); side = unit(side - (side * T).sum(1, keepdims=True) * T); up = np.cross(side, T)
    a = np.arange(M) / M * math.tau
    rows = [(0, -math.cos(math.radians(w)), math.sin(math.radians(w))) for w in (0, 13, 26, 40, 55, 72)] + [(i, 0, 1) for i in (0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38)] + [(39, 1, .0)]
    G = np.stack([SPINE[i] + T[i] * GIRTH[i] * o + GIRTH[i] * r * (np.cos(a)[:, None] * up[i] + np.sin(a)[:, None] * side[i] * WIDE(SPINE[i][0])) for i, o, r in rows], 1)
    v, f, _ = grid(G, True)
    v = sdf.project(pepper, v, 10, .008)
    _, first, ids = np.unique(np.round(v, 5), axis=0, return_index=True, return_inverse=True)
    v, f = v[first], ids.ravel()[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    v, f = chef_common.drop(v, f, ~(dome(v) < -.006)[f].all(1))
    # its lower edge follows the hair exactly: corners that would lie deeper slide along the skin of the chili up to the same line
    for _ in range(12):
        k = np.where(dome(v) < .0008)[0]
        g, h = sdf.grad(pepper, v[k], .003), sdf.grad(dome, v[k], .003)
        gg, hh, gh = (g * g).sum(1), (h * h).sum(1), (g * h).sum(1)
        a_, b_ = -pepper(v[k]), .0010 - dome(v[k])
        D = np.maximum(gg * hh - gh * gh, 1e-4)
        s = ((a_ * hh - b_ * gh) / D)[:, None] * g + ((b_ * gg - a_ * gh) / D)[:, None] * h
        v[k] += s * np.minimum(1, .012 / np.maximum(np.linalg.norm(s, axis=1), 1e-9))[:, None]
    n = unit(sdf.grad(pepper, v, .004))
    out = [Part('hat_' + K, 'head', 'hat', K, 'hat', v, dungarees._out(v, f, n), n, 'hatRim', .85 * smoothstep(.24, .02, np.linalg.norm(v - tip, axis=1)) + .30 * smoothstep(.10, .02, np.linalg.norm(v - S0, axis=1)))]
    star = sdf.bezier(np.vstack([star_poly(5, .104, .056, .25)] + [star_poly(5, .104, .056, .25)[:1]]), 61)[:-1]
    v, f, n, m = applique(pepper, SPINE[0] + STALK * .6, -STALK, star, .0125, (0, .30, .60, .85), 46, edge=.0100, up=(0, 1, 0))
    out.append(Part(f'hat_{K}_leaf', 'head', 'hat', K, 'leaf', v, f, n, 'leafDark', .85 * smoothstep(.55, .0, m)))
    c = sdf.bezier([S0 - STALK * .012, S0 + STALK * .034, S0 + STALK * .074 + V(-.004, 0, .008), S0 + STALK * .094 + V(.014, 0, .030)], 9)
    r = np.interp(np.linspace(0, 1, 9), [0, .18, .45, .8, 1], [.040, .0245, .0185, .0190, .0235])
    v, f, n = sweep(c, np.repeat(V(0, 1, 0)[None], 9, 0), r, r, 10, cap=.30)
    out.append(Part(f'hat_{K}_stem', 'head', 'hat', K, 'leaf', v, f, n, 'leafDark', .8 * smoothstep(.02, .06, (v - S0) @ STALK)))
    return out


S0 = on_surface(pepper, SPINE[0] + STALK * .6, -STALK)[0]

# ------------------------------------------------------------------ kitchen jacket, charcoal and double-breasted, with a red neckerchief and half an apron
ZS = (.080, .130, .180, .235, .290, .345, .392)
tee = lambda P: pear(P, ZS, (.085, .090, .095, .1035, .100, .088, .068))
HEM = .186


def outfit():
    ov = dungarees(K, tee, [(0, .258), (45, .258), (90, .258), (135, .259), (180, .260)], hem=.078, cuff='trim', slot='pants', slot2='pantsDark')
    out = ov.parts
    coat = lambda P: smin(tee(P) - .0035, ov.cloth(P) - .0080 - .006 * smoothstep(.23, HEM, P[:, 2]), .020)
    out.append(sculpt(f'outfit_{K}_coat', 'body', 'outfit', K, 'outfit', lambda P: smax(smax(coat(P), P[:, 2] - .370, .012), HEM - P[:, 2], .007), (-.18, -.17, .16), (.18, .17, .41), 620, h=.0032,
                      cut=lambda P: ((P[:, 2] < HEM + .003) & (ov.cloth(P) < -.004)) | ((P[:, 2] > .366) & (polar_body(P)[1] < .05)), slot2='outfitDark', soft=.003, mix=lambda P, n: .8 * smoothstep(.215, HEM, P[:, 2])))
    tuck(ov.parts, coat, HEM + .012)
    # the front panel, buttoned on both sides
    v, f, n, m = applique(coat, (0, -1, .285), (0, 1, 0), rounded([(-.062, .070), (.062, .070), (.046, -.060), (-.046, -.060)], .006, 3), .0046, (0, .5, .9), 34, sink=.002, wrap=.115)
    out.append(Part(f'outfit_{K}_panel', 'body', 'outfit', K, 'outfit', v, f, n, 'outfitDark', .7 * (m > .95)))
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(lambda P: coat(P) - .0050, (s * x, -1, z), (0, 1, 0), .0098, .0085, 9)) for s in (1, -1) for x, z in ((.0440, .322), (.0405, .287), (.0370, .252))]
    out.append(merge(f'outfit_{K}_buttons', bt))
    v, f, _, _ = revolve(lambda a: curve([(0, .4070), (.030, .4060), (.050, .4005), (.0625, .3900), (.0650, .3780)], 5), 20, squash=SQ)
    out.append(Part(f'outfit_{K}_neck', 'body', 'outfit', K, 'skin', v, f, normals(v, f, weld=True)))

    def sc(P):                                                        # rolled neckerchief, knot in front, two short ends
        a, r = polar_body(P)
        ra = np.radians(a)
        rr = np.interp(P[:, 2], (.34, .392), (.110, .100)) + .0026 * np.cos(ra * 6 + .4)
        return np.hypot(r - rr + .010, (P[:, 2] - .371 + .010 * np.cos(ra)) / 1.0) - .0225
    k_ = V(.004, -.118, .352)
    knot = lambda P: sdf.union([sc(P), sdf.ellipsoid(P, k_, (.0190, .0165, .0165)),
                                sdf.ellipsoid(P, k_ + V(.026, -.004, -.026), (.0135, .0085, .0330), sdf.rot((0, 1, 0), -.62)),
                                sdf.ellipsoid(P, k_ + V(-.022, -.005, -.028), (.0135, .0085, .0320), sdf.rot((0, 1, 0), .50))], .007)
    out.append(sculpt(f'outfit_{K}_scarf', 'body', 'outfit', K, 'scarf', knot, (-.15, -.16, .28), (.15, .14, .42), 460, h=.0028, cut=lambda P: tee(P) < -.003, slot2='scarfDark', mix=lambda P, n: .7 * smoothstep(.362, .338, P[:, 2])))
    # half apron over the hem of the jacket
    over_ = lambda P: smin(coat(P), ov.cloth(P), .010)
    v, f, n, m = sheet(over_, .128, .228, .122, .116, .0050, stripes=((.142, .150),))
    out.append(Part(f'outfit_{K}_apron', 'body', 'outfit', K, 'trim', v, f, n, 'scarf', m))
    out.append(band(K, 'trim', over_, .226, .0115, .0090))
    out.append(bow_back(K, 'trim', over_, .226, 1.0))
    out += sleeve(K, [(0, -.028), (.029, -.022), (.047, .000), (.0505, .030), (.0470, .056), (.0420, .078)], 'outfit', 'outfitDark', (.073, .0460, .0120, .0085), 'trim', folds=(4, .0), cuff_seg=16)
    out += shoes(K, toe=1.06)
    return out


PIECES = [face, hair, hat, outfit, hands]
for _p in PIECES:
    _p.whole_module = True
