"""Tomato girl, v4. A ripe tomato worn like a beret, its star of sepals on top; two rolled buns hang
below it like fruit on the vine, tied with cherry tomatoes.
Proud eyes that rise towards the temples, a pout, clothes round and ribbed like the fruit."""
import functools
from doll_body import *
from doll_head import *
from chef_body import normals

K = 'tomato'
PALETTE = dict(skin='#fbd9bf', blush='#f3866f', white='#fffdf8', light='#ffffff', eyeShade='#d9b9a6', iris='#c9924c', irisDark='#99632f', lash='#6d3526', lip='#a1452f',
               hair='#8d9669', hairTip='#b9bc8c', hat='#cf4a33', hatRim='#e58a48', leaf='#6f8f4a', leafDark='#4f6b36',
               outfit='#fbf4e6', outfitDark='#e6d6bd', skirt='#ad5241', skirtDark='#82392b', collar='#8a9560', collarDark='#6d7848', belt='#ecdcbe', button='#cf4a33', sock='#fbf1df', shoe='#7a5242', sole='#efdcbd')
GLOSS = dict(hair=.05, iris=.30, irisDark=.30, white=.35, hat=.66, hatRim=.62, leaf=.20, leafDark=.15, shoe=.60, button=.75, skirt=.08)
STRIDE = .55
LIFT = .30


def face():
    """almond eyes on the rise, the straight upper lid gives her a will of her own"""
    p = face_part(K, [(.160, .4340, .044, .026, .95), (0, .4640, .034, .018, .60), (0, .5600, .100, .030, .26)])
    m = front_line('mouth_' + K, 'mouth', K, 'lip', face_form, [(-.0120, .4286), (-.0050, .4318), (.0040, .4322), (.0125, .4302)], [.0010, .0020, .0020, .0010], n=9, lift=.0002)
    lid = [(-.0540, -.0140), (-.0490, .0050), (-.0300, .0195), (-.0030, .0280), (.0250, .0335), (.0470, .0345), (.0590, .0230), (.0545, -.0040), (.0350, -.0300), (.0050, -.0410), (-.0310, -.0370)]
    return [p, m] + eyes(K, lid, x=.111, iris=(.0370, .0450), at=(.002, -.0040), look=.0075, glint=(-.34, .36, .0060), flick=(.415, .0190, .0085, .0100),
                         lash=[(0, .0008), (.05, .0030), (.18, .0050), (.32, .0064), (.41, .0080), (.47, .0066), (.56, .0026), (.63, 0), (.96, 0), (1, .0008)], shut=(.046, .008, .010, True))


# ------------------------------------------------------------------ hair: petal fringe like the star on a tomato, two rolled buns low at the sides, tied with cherry tomatoes
_h = loop([(0, .580), (9, .606), (19, .586), (32, .552), (43, .588), (52, .560), (63, .520), (74, .500), (96, .470), (126, .456), (150, .470), (164, .440), (180, .428), (196, .440), (210, .470), (234, .456), (264, .470),
           (286, .500), (297, .520), (307, .556), (317, .592), (328, .556), (342, .572)], 3)
GROOVES = [Overlap([(9, .604), (6, .68), (2, .76), (-4, .83)], 1, .022, .080), Overlap([(43, .585), (39, .65), (30, .73), (14, .81)], -1, .020, .075), Overlap([(-43, .590), (-39, .65), (-30, .73), (-14, .81)], 1, .020, .075),
           Overlap([(180, .44), (181, .56), (180, .68), (178, .82)], 1, .012, .060), Overlap([(130, .47), (138, .55), (150, .64), (168, .80)], -1, .013, .070, .024), Overlap([(230, .47), (222, .55), (210, .64), (192, .80)], 1, .013, .070, .024)]
BUNS = [(V(s * .267, .062, .488 + .006 * s), .090, basis(unit(V(s, .34, -.16))), s) for s in (1, -1)]
LAP = (0, .25, .55, .80, .92)          # rows in one turn of the coil; the furrow runs along the last one


def rolled(c, r, B, s, M=20, T=.78, end=math.pi):
    """a coil of hair laid out along its own spiral, so the furrow stays crisp and the ball round"""
    k_ = len(LAP)
    N = int(end / T + 1) * k_
    th = np.array([[min(max((j // k_ - 1 + LAP[j % k_] + i / M) * T, 0), math.pi) for j in range(N + k_)] for i in range(M)])
    up = np.array([{4: -1, 0: .10, 3: .25}.get(j % k_, .3) for j in range(N + k_)])[None] * smoothstep(.04, .40, th)
    ph = (np.arange(M) / M * math.tau)[:, None] * s
    R_ = r + .0115 * up
    v = np.stack([np.sin(th) * np.cos(ph) * R_, np.sin(th) * np.sin(ph) * R_, np.cos(th) * R_], -1).reshape(-1, 3) @ B.T + c
    W, f = N + k_, []
    for i in range(M):
        for j in range(N):
            k, q = (i + 1) % M, k_ if i == M - 1 else 0
            if max(j + 1, 0) + q < W:
                p0, p1, p2, p3 = i * W + j, i * W + j + 1, k * W + j + 1 + q, k * W + j + q
                f += [(p0, p1, p2), (p0, p2, p3)]
    _, first, ids = np.unique(np.round(v, 6), axis=0, return_index=True, return_inverse=True)
    f, v = ids.ravel()[np.array(f)], v[first]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    n = normals(v, f)
    if (n * (v - c)).sum() < 0:
        f, n = f[:, ::-1], -n
    return v, f, unit(n)


def hair():
    form = hair_form(_h, GROOVES, (), edge=.032)
    out = hair_parts(K, form, tris=3500, extra=1300, top=.20, mix=lambda P, n: .80 * smoothstep(.62, .53, P[:, 2]) * smoothstep(.10, -.05, P[:, 1]))
    bun_, bead = [], []
    for c, r, B, s in BUNS:
        v, f, n = rolled(c, r, B, s)
        bun_.append(Part('b', 'head', 'hair', K, 'hair', v, f, n, 'hairTip', .75 * smoothstep(-.2, 1, (v - c) @ B[:, 2] / r)))
        for d, k in ((V(-s * .012, -.062, .078), .0280), (V(s * .040, -.066, .060), .0215)):
            bead.append(Part('b', 'head', 'hair', K, 'hat', *ball(c + unit(d) * (r + k * .45), k, 12, 8)[:3]))
    for name, ps in (('buns', bun_), ('beads', bead)):
        m = merge(f'hair_{K}_{name}', ps)
        out += [m, Part(f'hairbare_{K}_{name}', 'head', 'hairbare', K, m.slot, m.v.copy(), m.f.copy(), m.n.copy(), m.slot2, m.mix.copy())]
    return out


# ------------------------------------------------------------------ the tomato
O, R = V(-.019, .038, .754), tilt(4, -9)


def ribs(a):
    """how deep the furrows between its cheeks are, 0..1"""
    a = a + .10 * np.sin(2 * a + 1)
    return np.sqrt(np.cos(a * 3) ** 2 + .02)


def size(a, r):
    return (1 + .010 * np.cos(a + .6) + .012 * np.cos(2 * a + .3)) - .055 * (1 - ribs(a)) * smoothstep(.02, .20, r)


PROF = [(.0, .118), (.030, .128), (.066, .152), (.115, .172), (.170, .172), (.236, .150), (.294, .108), (.333, .052), (.347, -.004), (.335, -.056), (.302, -.090), (.258, -.092), (.200, -.060)]


@functools.lru_cache(None)
def outline():
    return np.vstack([curve(PROF, 70), [(0, -.06)]])


def fruit(P):
    q = sdf.to_local(P, O, R)
    a, r = np.arctan2(q[:, 0], -q[:, 1]), np.hypot(q[:, 0], q[:, 1])
    return sdf.poly2d(np.stack([r / size(a, r), q[:, 2]], 1), outline()) * .95


def over(e, l):
    """point and normal on the fruit, l along the skin from the stalk in direction e"""
    o = outline()
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o[:-1], axis=0), axis=1))]
    r, z = np.interp(l, L, o[:-1, 0]), np.interp(l, L, o[:-1, 1])
    p = sdf.project(fruit, (O + R @ (e * r * size(math.atan2(e[0], -e[1]), r) + V(0, 0, z)))[None], 4, .02)
    return p[0], unit(sdf.grad(fruit, p, .004))[0]


@functools.lru_cache(None)
def star():
    """the sepals as curves lying on the fruit, and the bent stalk"""
    out = []
    for a, l, sway in ((14, .310, .030), (72, .255, -.026), (134, .270, .024), (190, .225, -.020), (246, .260, .026), (306, .285, -.030)):
        t = math.radians(a)
        e = V(math.sin(t), -math.cos(t), 0)
        s = V(-e[1], e[0], 0)
        pts, nn = [], []
        for u, up in ((.0, .008), (.25, .008), (.50, .008), (.76, .010), (1.0, .026)):
            c, n = over(unit(e + s * sway * 8 * u * u), l * u)
            pts.append(c + n * up); nn.append(n)
        out.append((pts, nn))
    c, n = over(V(0, -1, 0), .001)
    return out, sdf.bezier([c - n * .01, c + R @ V(.002, .002, .036), c + R @ V(.012, .004, .068), c + R @ V(.036, .002, .088)], 9)


def leafy(P):
    """long sepals draped over the shoulders of the fruit, tips lifting"""
    d = np.full(len(P), 9.)
    leaves, b = star()
    for pts, nn in leaves:
        d = smin(d, sdf.lock(P, pts, [.022, .038, .036, .021, .004], [.0115, .0110, .0100, .0085, .0045], nn), .010)
    rr = np.interp(np.linspace(0, 1, 9), [0, .3, .8, 1], [.026, .0180, .0165, .0200])
    for i in range(8):
        d = smin(d, sdf.capsule(P, b[i], b[i + 1], rr[i], rr[i + 1]), .010)
    return d


def hat():
    v, f, _, _ = revolve(lambda a: curve(PROF, (0, .05, .11, .18, .26, .34, .42, .50, .57, .64, .70, .76, .82, .90, 1)), 48)
    a, r = np.arctan2(v[:, 0], -v[:, 1]), np.hypot(v[:, 0], v[:, 1])
    k = size(a, r)
    v = np.stack([v[:, 0] * k, v[:, 1] * k, v[:, 2]], 1) @ R.T + O
    v = sdf.project(fruit, v, 3, .004)
    top = over(V(0, -1, 0), .001)[0]
    out = [Part('hat_' + K, 'head', 'hat', K, 'hat', v, f, unit(sdf.grad(fruit, v, .005)), 'hatRim', .85 * smoothstep(.20, .06, np.linalg.norm(v - top, axis=1)))]
    out.append(sculpt(f'hat_{K}_leaf', 'head', 'hat', K, 'leaf', leafy, (-.32, -.34, .66), (.32, .38, 1.02), 850, h=.0026, weight=lambda P: .2 + .8 * np.exp(-(np.min([np.linalg.norm(P - s[0][-1], axis=1) for s in star()[0]], 0) / .035) ** 2), cut=lambda P: fruit(P) < -.003, slot2='leafDark', soft=.002,
                      mix=lambda P, n: .8 * smoothstep(.12, .02, np.linalg.norm(P - top, axis=1)) * smoothstep(.034, .02, np.linalg.norm(P - top, axis=1) * 0 + (P - top) @ R[:, 2])))
    return out


# ------------------------------------------------------------------ cream blouse with a collar of sepals, a skirt gathered into a second tomato
ZS = (.230, .265, .300, .345, .392)
blouse = lambda P: pear(P, ZS, (.112, .110, .100, .088, .068))
BUBBLE = [(.268, .100), (.258, .118), (.238, .142), (.208, .164), (.174, .173), (.142, .164), (.120, .140), (.112, .116)]             # height, radius


def skirt_r(a, z):
    """radius at angle a (radians): ten soft cheeks, deepest where the skirt is widest"""
    c = np.array(BUBBLE)[::-1]
    h = height_curve(z, c[:, 0], c[:, 1])
    return h - .0165 * (1 - (np.cos(a * 5) ** 2 + .015) ** .36) * smoothstep(.112, .150, z) * smoothstep(.272, .235, z)


def skirt(P):
    a, r = polar_body(P)
    return smax((r - skirt_r(np.radians(a), P[:, 2])) * .80, .112 - P[:, 2], .006)


def outfit():
    zs = (.380, .366, .345, .318, .290, .262, .250)
    v, f, _, (_, row) = revolve(lambda a: [(np.interp(z, ZS, (.112, .110, .100, .088, .068)) + .0025 * math.cos(9 * a) * (z < .30), z) for z in zs], 30, squash=SQ)
    out = [Part(f'outfit_{K}_blouse', 'body', 'outfit', K, 'outfit', v, f, normals(v, f, weld=True), 'outfitDark', .6 * smoothstep(.300, .262, v[:, 2]))]
    out[0].ao_soft = .6
    v, f, _, _ = revolve(lambda a: curve([(0, .4070), (.030, .4060), (.050, .4005), (.0625, .3900), (.0650, .3780)], 5), 20, squash=SQ)
    out.append(Part(f'outfit_{K}_neck', 'body', 'outfit', K, 'skin', v, f, normals(v, f, weld=True)))
    zs = [.268, .259, .246, .230, .211, .190, .170, .151, .135, .123, .115]
    A = np.radians(np.concatenate([[c - 18, c - 14, c - 5, c + 5, c + 14] for c in range(0, 360, 36)]))                                    # rows of points along every furrow, so it stays a line
    v, f, _, (_, row) = revolve(lambda a: [(.088, .264)] + [(float(skirt_r(a, z)), z) for z in zs] + [(.104, .112), (.098, .122), (.002, .150)], 0, squash=SQ, angles=A)
    out.append(Part(f'outfit_{K}_skirt', 'body', 'outfit', K, 'skirt', v, f, normals(v, f, weld=True), 'skirtDark', np.where(row > 11, 1, .85 * smoothstep(.158, .114, v[:, 2]))))
    # collar: the star that sits on every tomato, turned upside down round her neck
    def low(a):
        t = np.abs(((a / 51.43) % 1) - .5) * 2                      # 0 between two points, 1 on a point; a point falls in the middle of her chest
        return .350 - .056 * np.clip((t - .06) / .94, 0, 1) ** .80

    def col(P):
        a, _ = polar_body(P)
        z = low(a) - P[:, 2]
        return smax(pad(blouse(P) - .001, z * .66, .0120, .0055), P[:, 2] - .386, .006)
    out.append(sculpt(f'outfit_{K}_collar', 'body', 'outfit', K, 'collar', col, (-.15, -.14, .27), (.15, .14, .41), 640, h=.0024, soft=.003, cut=lambda P: blouse(P) < .0010, slot2='collarDark',
                      mix=lambda P, n: .7 * smoothstep(.345, .372, P[:, 2])))
    out.append(band(K, 'belt', lambda P: smin(skirt(P), blouse(P), .004), .264, .0120, .0085))
    out.append(bow_back(K, 'belt', lambda P: smin(skirt(P), blouse(P), .004), .264, 1.05))
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(blouse, (0, -1, z), (0, 1, 0), .0105, .0110, 9)) for z in (.283,)]
    out += bt
    out[-1].name = f'outfit_{K}_buttons'
    out += sleeve(K, [(0, -.032), (.032, -.027), (.054, -.004), (.064, .028), (.060, .056), (.044, .078), (.030, .086)], 'outfit', 'outfitDark', (.088, .0300, .0105, .0090), 'belt', seg=20, folds=(7, .0016), mix=lambda t: .7 * smoothstep(.045, .085, t))
    out += shoes(K, strap='button')
    out += leg(K, [(.0400, .1080), (.0465, .1065), (.0510, .1000), (.0515, .0920), (.0480, .0860), (.0420, .0850)], 'sock', name='rim')          # the sock is turned down over the edge of the shoe
    out += leg(K, [(0, .160), (.033, .158), (.0355, .122), (.0410, .112), (.0450, .102), (.0430, .092), (.0360, .082)], 'sock', 'outfitDark', 'sock', mix=lambda v: .5 * smoothstep(.110, .092, v[:, 2]))
    return out


PIECES = [face, hair, hat, outfit, hands]
for _p in PIECES:
    _p.whole_module = True
