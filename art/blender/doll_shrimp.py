"""Fried-shrimp boy, v4. One crisp shrimp lies on a sheet of frying paper on his head, tail in the air; dusty navy hair with a lock between the
eyes and a little tail of his own at the nape, leaf-shaped violet eyes with a star in them, freckles, a fog-blue hoodie."""
import functools
from doll_body import *
from doll_head import *
from chef_body import normals

K = 'shrimp'
PALETTE = dict(skin='#f3caa6', blush='#e9967a', white='#fffdf8', light='#ffffff', eyeShade='#d3b5a0', iris='#8379b0', irisDark='#4b4478', lash='#2f3040', brow='#414f66', lip='#8a3f38', freckle='#c98a63',
               hair='#4d5e78', hairTip='#8096ad', tie='#d9765a', hat='#dc9c48', hatRim='#f3cd8a', fin='#d4603f', finDark='#a8412c', paper='#f8f1e2', paperDark='#e0d3ba', line='#5b7086', lemon='#f0cf62', lemonDark='#f8e7a4',
               outfit='#93a7b4', outfitDark='#70858f', trim='#f4ebda', cord='#f4ebda', tip='#d9765a', pants='#4d5a70', pantsDark='#3a4457', turnup='#5b6f92', sock='#fbf5ea', shoe='#d9765a', sole='#f6eedd')
GLOSS = dict(hair=.05, iris=.40, irisDark=.40, white=.35, hat=.22, hatRim=.18, fin=.55, finDark=.5, paper=.05, lemon=.4, lemonDark=.4, shoe=.35, tie=.3)
STRIDE = .42
LIFT = .31


def star(r0, r1, turn=0.0, n=5):
    a = turn + np.arange(2 * n) / n * math.pi
    r = np.where(np.arange(2 * n) % 2, r1, r0)
    return np.stack([np.sin(a) * r, np.cos(a) * r], 1)


def face():
    """two leaves blown up at the outer ends, a star in each: he has just had an idea"""
    p = face_part(K, [(.160, .4330, .042, .025, .66), (0, .4640, .030, .017, .50), (0, .5600, .100, .030, .22)], ear_size=1.0, high=(134, 142))
    top = sdf.bezier([(-.0500, -.0150), (-.0350, .0130), (-.0080, .0330), (.0220, .0370), (.0420, .0330), (.0580, .0310)], 15)
    low = sdf.bezier([(.0580, .0310), (.0500, .0060), (.0340, -.0200), (.0080, -.0330), (-.0200, -.0330), (-.0500, -.0150)], 15)[1:-1]
    lid = np.vstack([top, low])
    e = eyes(K, lid, x=.109, iris=(.0285, .0370), at=(.0010, -.0010), look=.0060, glint=None, flick=None,
             lash=[(0, .0012), (.06, .0036), (.22, .0052), (.36, .0060), (.45, .0062), (.485, .0040), (.53, .0026), (.60, 0), (.97, 0), (1, .0012)], shut=(.046, -.010, .006, True))
    st = []
    for s in (1, -1):
        P = Print(s, .109)
        c = np.array([.0010 + .0060 * s - .0095 * s, .0120])
        st.append(P.patch('l', K, 'light', c + star(.0108, .0049, .12 * s), .0034, c, (1,)))
    st = merge(f'eyes_{K}_light', st)
    st.pivot = e[0].pivot
    b = [front_line('b', 'eyes', K, 'brow', face_form, [(s * .062, .5530), (s * .088, .5670), (s * .124, .5620)], [.0050, .0092, .0034], t=.0026, n=9, lift=.0004) for s in (1, -1)]
    # half a laugh, one small pointed tooth
    P = Print(1, .0, 0, .4320)
    up = sdf.bezier([(-.0190, .0040), (-.0060, .0010), (.0070, .0014), (.0200, .0056)], 9)
    dn = sdf.bezier([(.0200, .0056), (.0150, -.0060), (.0020, -.0100), (-.0110, -.0062), (-.0190, .0040)], 9)[1:-1]
    m = [P.patch('mouth_' + K, K, 'lip', np.vstack([up, dn]), .0012, (.001, -.002), (.55, 1)), P.patch('mouth_' + K + '_tooth', K, 'white', [(.0050, .0011), (.0128, .0028), (.0098, -.0032)], .0024, (.0092, .0004), (1,))]
    for q in m:
        q.group, q.cat = 'head', 'mouth'
        q.n = unit(q.n + V(0, -.3, .5))
    fr = cheeks(K, [(.112, .4440, .0036), (.127, .4480, .0030), (.1210, .4370, .0032)], 'freckle', 'freckles', lift=.0010, n=7)
    return [p] + m + e + [st, merge(f'eyes_{K}_brow', b), fr]


# ------------------------------------------------------------------ hair: open forehead, one lock between the eyes, long sides, a tail at the nape
_h = loop([(0, .552), (6, .560), (13, .618), (24, .636), (38, .616), (50, .574), (60, .500), (68, .470), (75, .500), (82, .566), (92, .584), (104, .560), (122, .500), (150, .474), (180, .466), (210, .474), (238, .500), (256, .560),
           (268, .584), (278, .566), (285, .500), (292, .474), (300, .500), (310, .570), (322, .606), (336, .622), (347, .600), (355, .560)], 2)
SIDES = [flip(p, r, .024) for s in (1, -1) for p, r in (([V(s * .222, -.070, .620), V(s * .238, -.086, .540), V(s * .232, -.100, .470), V(s * .206, -.112, .424)], [.040, .036, .027, .006]),)]
LOCK = flip([V(-.012, -.196, .690), V(.006, -.226, .630), V(.016, -.226, .582), V(.010, -.214, .542)], [.040, .036, .025, .006], .022)
NAPE = [flip(p, r, .028) for p, r in (([V(.120, .170, .540), V(.156, .216, .488), V(.176, .236, .446), V(.202, .246, .422)], [.056, .044, .026, .007]), ([V(-.120, .170, .540), V(-.156, .216, .488), V(-.176, .236, .446), V(-.202, .246, .422)], [.056, .044, .026, .007]))]
TAIL = flip([V(.000, .256, .506), V(.000, .300, .508), V(.004, .340, .478), V(.006, .354, .422), V(-.002, .338, .376), V(-.012, .316, .348)], [.018, .024, .043, .041, .024, .006], .008)
KNOT = V(.000, .296, .507)
TOP = [flip(p, r, .046) for p, r in (                                        # a breaking wave, seen only without headwear
    ([V(-.090, .040, .770), V(-.084, .030, .872), V(-.024, .020, .930), V(.056, .014, .952), V(.116, .012, .988)], [.120, .100, .070, .036, .008]),
    ([V(.090, .050, .760), V(.136, .044, .826), V(.196, .040, .850), V(.248, .038, .858), V(.284, .038, .884)], [.106, .080, .052, .026, .008]),
    ([V(-.010, .150, .750), V(.006, .222, .806), V(.030, .264, .826), V(.066, .290, .802)], [.100, .074, .046, .010]))]
GROOVES = [Overlap([(-10, .600), (-8, .67), (2, .75), (16, .82)], 1, .018, .075, .014), Overlap([(16, .622), (22, .69), (26, .76), (26, .82)], 1, .015, .070, .015), Overlap([(-46, .600), (-42, .67), (-30, .75), (-12, .82)], -1, .017, .075, .016),
           Overlap([(80, .580), (78, .66), (66, .74), (44, .81)], -1, .015, .070, .016), Overlap([(-80, .580), (-78, .66), (-64, .74), (-40, .81)], 1, .015, .070, .016)]


def hair():
    F = SIDES + [LOCK] + NAPE + [TAIL]
    tint = lambda P, n: np.clip(.85 * smoothstep(.530, .440, P[:, 2]) + .55 * smoothstep(.300, .400, P[:, 1]) + .7 * smoothstep(.88, .95, P[:, 2]), 0, 1)
    out = hair_parts(K, hair_form(_h, GROOVES, F, edge=.026), tris=3600, mix=tint, focus=[q.tip for q in F], extra=1100, top=.18, bare=hair_form(_h, GROOVES, F + TOP, edge=.026))
    d = unit(V(0, 1, -.02))
    v, f, n = ring(KNOT, basis(d), .0245, .0125, 14, 6, flat=1.0)
    for name in ('hair', 'hairbare'):
        out.append(Part(f'{name}_{K}_tie', 'head', name, K, 'tie', v.copy(), f.copy(), n.copy()))
    return out


# ------------------------------------------------------------------ frying paper: a square sheet, one corner over the forehead, the others over ears and nape
TURN = math.radians(45 + 9)


def sheet_at(u, v, off=0.0):
    """u, v = -1 .. 1 on the sheet -> a point lying on the head, edges lifting in shallow waves"""
    x, y = u * math.cos(TURN) - v * math.sin(TURN), u * math.sin(TURN) + v * math.cos(TURN)
    r = np.hypot(x, y)
    th = np.radians(59.0) * r * (1 - .035 * r * r)
    a = np.arctan2(y, x)
    d = np.stack([np.cos(a) * np.sin(th), np.sin(a) * np.sin(th), np.cos(th)], -1)
    s = d.shape
    p = sdf.march(dome, (V(*DC) + d * .6).reshape(-1, 3), -d.reshape(-1, 3), .6)
    n = unit(sdf.grad(dome, p, .006))
    e = np.maximum(np.abs(u), np.abs(v)).ravel()
    wave = np.sin(a.ravel() * 6 + 1.2) * .6 + np.sin(a.ravel() * 11 + .4) * .4
    h = .0165 + smoothstep(.55, 1.0, e) * (.0075 + .0085 * wave)
    return (p + n * (h + off)[:, None] if np.ndim(off) else p + n * (h[:, None] + off)).reshape(s)


def sheet_normal(u, v):
    e = .02
    a, b = sheet_at(u + e, v) - sheet_at(u - e, v), sheet_at(u, v + e) - sheet_at(u, v - e)
    n = unit(np.cross(a, b))
    return n * np.where((n * (sheet_at(u, v) - V(*DC))).sum(-1, keepdims=True) > 0, 1, -1)


def paper():
    M = 15
    g = np.linspace(-1, 1, M)
    U, W = np.meshgrid(g, g, indexing='ij')
    p, n = sheet_at(U, W), sheet_normal(U, W)
    i, j = np.meshgrid(np.arange(M - 1), np.arange(M - 1), indexing='ij')
    q = (i * M + j).ravel()
    f = np.vstack([np.stack([q, q + M, q + M + 1], 1), np.stack([q, q + M + 1, q + 1], 1)])
    v, nn = p.reshape(-1, 3), n.reshape(-1, 3)
    f = dungarees._out(v, f, nn)
    mix = .5 * smoothstep(.8, 1, np.maximum(np.abs(U), np.abs(W))).ravel()
    parts = [Part(f'hat_{K}_paper', 'head', 'hat', K, 'paper', v, f, nn, 'paperDark', mix)]
    # the edge and what can be seen underneath
    e = [(a, 0) for a in range(M - 1)] + [(M - 1, b) for b in range(M - 1)] + [(a, M - 1) for a in range(M - 1, 0, -1)] + [(0, b) for b in range(M - 1, 0, -1)]
    E = np.array(e); m = len(E)
    ue, ve = g[E[:, 0]], g[E[:, 1]]
    ri = .70
    P0, N0 = sheet_at(ue, ve), sheet_normal(ue, ve)
    out = unit(P0 - sheet_at(ue * .95, ve * .95))
    P1, P2 = P0 - N0 * .0042, sheet_at(ue * ri, ve * ri) - sheet_normal(ue * ri, ve * ri) * .0220
    vs, ns = np.vstack([P0, P1, P1, P2]), np.vstack([out, out, -N0, -sheet_normal(ue * ri, ve * ri)])
    fs = [t for k in range(m) for l in ((k + 1) % m,) for t in ((k, l, m + l), (k, m + l, m + k), (2 * m + k, 2 * m + l, 3 * m + l), (2 * m + k, 3 * m + l, 3 * m + k))]
    parts.append(Part('e', 'head', 'hat', K, 'paper', vs, dungarees._out(vs, np.array(fs), ns), ns, 'paperDark', np.r_[np.full(2 * m, .5), np.full(2 * m, .9)]))
    # a printed line all round, a finger's width inside the edge
    t, a, b = np.linspace(-1, 1, M), .800, .868
    L = []
    for k in range(4):
        rot = lambda x, y: ((x, y), (-y, x), (-x, -y), (y, -x))[k]
        rows = [rot(np.clip(t, -c, c) if False else t * c, np.full(M, -c)) for c in (a, b)]
        ps = [sheet_at(*r, off=.0016) for r in rows]
        ns = [sheet_normal(*r) for r in rows]
        vv, nv = np.vstack(ps), np.vstack(ns)
        ff = np.array([q for i in range(M - 1) for q in ((i, i + 1, M + i + 1), (i, M + i + 1, M + i))])
        L.append(Part('l', 'head', 'hat', K, 'line', vv, dungarees._out(vv, ff, nv), nv))
    return [merge(f'hat_{K}_paper', parts), merge(f'hat_{K}_line', L)]


# ------------------------------------------------------------------ the shrimp
BODY = sdf.bezier([V(-.244, -.062, .858), V(-.160, -.058, .920), V(-.050, -.034, .948), V(.060, .006, .940), V(.156, .048, .936), V(.216, .080, .984), V(.236, .094, 1.044)], 30)
FAT = np.interp(np.linspace(0, 1, 30), [0, .10, .30, .50, .72, .88, 1], [.056, .078, .086, .080, .062, .044, .034])


def prawn(P):
    d, at = np.full(len(P), 9.), np.zeros(len(P))
    for i in range(29):
        ab = BODY[i + 1] - BODY[i]
        t = np.clip((P - BODY[i]) @ ab / (ab @ ab), 0, 1)
        e = np.linalg.norm(P - BODY[i] - t[:, None] * ab, axis=1) - (FAT[i] + (FAT[i + 1] - FAT[i]) * t)
        k = e < d
        d[k], at[k] = e[k], (i + t[k]) / 29
    x, y, z = (P * 1.0).T
    n = np.sin(x * 61 + 2.1 * np.sin(z * 23)) * np.sin(y * 57 + 1.7 * np.sin(x * 31)) + .8 * np.sin(z * 73 + 1.3 * np.sin(y * 41 + x * 20)) * np.sin(x * 47 + y * 38 + 1)
    return (d - .0062 * n * smoothstep(1.0, .9, at) - .0030 * np.sin(at * 34)) * .74


def fan():
    """three stiff leaves and the little spike between them, gold where they were fried"""
    o, d = BODY[-1], unit(BODY[-1] - BODY[-4])
    s = unit(np.cross(d, V(-.36, -1, .1)))
    b = np.cross(s, d)
    if b[1] > 0:
        b = -b
    out = []
    for a, L, W, k in ((-34, .118, .036, .006), (34, .118, .036, .006), (0, .108, .030, -.006)):
        q = math.radians(a)
        e, w = d * math.cos(q) + s * math.sin(q), s * math.cos(q) - d * math.sin(q)
        t = np.linspace(0, 1, 7)
        c = o - d * .016 + e * (t * L)[:, None] + b * (k + .010 * np.sin(t * 2.6))[:, None] + b * (.022 * t ** 2)[:, None]
        r = W * np.interp(t, [0, .2, .5, .8, .94, 1], [.42, .62, .92, 1, .74, .40])
        N = np.repeat(b[None], 7, 0)
        v, f, n = sweep(c, N, r, np.interp(t, [0, .6, 1], [.0145, .0105, .0060]), 8, cap=.8)
        m = smoothstep(.75, .05, (v - o) @ e / L) + .35 * np.exp(-(((v - o) @ w) / .006) ** 2)
        out.append(Part('f', 'head', 'hat', K, 'fin', v, f, n, 'finDark', np.clip(m, 0, 1) * .9))
    return merge(f'hat_{K}_tail', out)


def crumbs():
    """loose flakes of batter: no two alike, sharp corners"""
    rng, out = np.random.default_rng(8), []
    got = []
    for _ in range(900):
        if len(got) >= 46:
            break
        i = rng.integers(0, 27)
        a = rng.uniform(0, math.tau)
        t = unit(BODY[i + 1] - BODY[i]); s = unit(np.cross(t, V(0, 0, 1))); u = np.cross(s, t)
        d = s * math.cos(a) + u * math.sin(a)
        if d[2] < -.45:
            continue
        c, n = on_surface(prawn, BODY[i] + d * .2, -d)
        if got and np.min(np.linalg.norm(np.array(got) - c, axis=1)) < .026:
            continue
        got.append(c)
        m, r = rng.integers(3, 5), rng.uniform(.0105, .0180)
        w = np.sort(rng.uniform(0, .5, m) + np.arange(m)) / m * math.tau
        B = basis(unit(n + rng.normal(0, .35, 3)))
        lo = np.stack([np.cos(w) * r * rng.uniform(.7, 1.2, m), np.sin(w) * r * .75, np.full(m, -.004)], 1) @ B.T + c
        top = c + B @ V(rng.uniform(-.004, .004), rng.uniform(-.004, .004), rng.uniform(.0055, .0100))
        v = np.vstack([lo, top[None]])
        f = np.array([(k, (k + 1) % m, m) for k in range(m)])
        v, f = v[f].reshape(-1, 3), np.arange(3 * m).reshape(-1, 3)
        nn = normals(v, f)
        if (nn * (v - c + n * .01)).sum() < 0:
            f, nn = f[:, ::-1], -nn
        out.append(Part('c', 'head', 'hat', K, 'hat', v, f, unit(nn * .8 + n), 'hatRim', np.full(len(v), rng.uniform(.35, 1))))
    p = merge(f'hat_{K}_crumbs', out)
    p.ao_from = np.repeat(np.arange(2, len(p.v), 3), 3)                       # their feet stand in the batter: shaded like their tips
    return p


def hat():
    x = lambda P: np.sin(P[:, 0] * 61 + 2.1 * np.sin(P[:, 2] * 23)) * np.sin(P[:, 1] * 57 + 1.7 * np.sin(P[:, 0] * 31))
    out = [sculpt('hat_' + K, 'head', 'hat', K, 'hat', prawn, (-.36, -.24, .72), (.34, .22, 1.12), 1900, h=.0034, slot2='hatRim', soft=.0025, cut=lambda P: dome(P) < .012,
                  mix=lambda P, n: np.clip(.45 + .55 * x(P), 0, 1))]
    return out + [crumbs(), fan()] + paper()


# ------------------------------------------------------------------ hoodie, shorts, socks, sneakers
ZS = (.080, .130, .180, .235, .290, .345, .392)
tee = lambda P: pear(P, ZS, (.085, .090, .095, .1035, .100, .088, .068))
HEM = .178


def outfit():
    ov = dungarees(K, tee, [(0, .258), (45, .258), (90, .258), (135, .259), (180, .260)], hem=.080, cuff='turnup', slot='pants', slot2='pantsDark')
    out = ov.parts
    rows = [(.110, .1860), (.1290, .1735), (.1360, .1770), (.1370, .1880), (.1360, .1990), (.1362, .1996), (.1440, .2100), (.1455, .2260), (.1390, .2550), (.1235, .2950), (.1070, .3450), (.0900, .3800), (.0600, .3900)]          # full above a tight ribbed hem
    v, f, n, (_, row) = revolve(lambda a: rows, 28, squash=SQ)
    out.append(Part(f'outfit_{K}_hoodie', 'body', 'outfit', K, 'outfit', v, f, normals(v, f, weld=True), 'outfitDark', np.where(row < 5, .85, 0)))
    out[-1].ao_soft = .6
    coat = lambda P: pear(P, [r[1] for r in rows[3:]], [r[0] for r in rows[3:]])
    v, f, _, _ = revolve(lambda a: curve([(0, .4070), (.030, .4060), (.050, .4005), (.0640, .3925), (.0700, .3800)], 5), 28, squash=SQ)
    out.append(Part(f'outfit_{K}_neck', 'body', 'outfit', K, 'skin', v, f, normals(v, f, weld=True)))

    def hood(P):                                                      # pushed back: a thick roll, low and open in front, a soft bag behind
        a, r = polar_body(P)
        c = np.cos(np.radians(a))
        z = .378 - .020 * smoothstep(-.1, 1, c) + .004 * smoothstep(0, -1, c)
        R = .0960 + .010 * smoothstep(0, -1, c)
        w = .0235 + .0075 * smoothstep(.2, -1, c)
        d = np.hypot((r - R) * .95, P[:, 2] - z) - w
        gap = np.hypot(P[:, 0], (P[:, 2] - .330) * .55) - .0085                                         # the two edges do not quite meet in front
        d = np.where(P[:, 1] < 0, smax(d, -gap, .010), d)
        bag = sdf.ellipsoid(P, (0, .098, .334), (.098, .046, .062), sdf.rot((1, 0, 0), .22))
        return smin(d, bag, .026)
    out.append(sculpt(f'outfit_{K}_hood', 'body', 'outfit', K, 'outfit', hood, (-.17, -.17, .25), (.17, .20, .44), 700, h=.0032, cut=lambda P: coat(P) < -.003, slot2='outfitDark', soft=.004,
                      mix=lambda P, n: .8 * smoothstep(.2, .9, n[:, 2]) * smoothstep(.092, .078, polar_body(P)[1])))
    tuck(ov.parts, coat, HEM + .012)
    # pocket across the belly, both hands would fit
    pk = rounded([(-.044, .034), (.044, .034), (.078, -.006), (.078, -.034), (-.078, -.034), (-.078, -.006)], .009, 3)
    v, f, n, m = applique(coat, (0, -1, .244), (0, 1, 0), pk, .0056, (0, .5, .88), 30, sink=.002, wrap=.128)
    out.append(Part(f'outfit_{K}_pocket', 'body', 'outfit', K, 'outfit', v, f, n, 'outfitDark', .65 * smoothstep(.86, 1, m)))
    g = lambda P: np.minimum(coat(P), hood(P))
    cords, tips = [], []
    for s, L in ((1, .283), (-1, .292)):
        o = np.array([(s * x, -.4, z) for x, z in ((.022, .352), (.026, .334), (.029, .314), (.030, L + .010))])
        p = sdf.march(g, o, np.repeat(V(0, 1, 0)[None], 4, 0), .5)
        n = unit(sdf.grad(g, p, .006))
        v, f, m = sweep(sdf.bezier(p + n * .0030, 7), np.repeat(V(0, -1, .1)[None], 7, 0), .0046, .0046, 6)
        cords.append(Part('c', 'body', 'outfit', K, 'cord', v, f, m))
        v, f, m = ball(p[-1] + n[-1] * .0040 - V(0, 0, .004), (.0078, .0078, .0125), 8, 6)
        tips.append(Part('t', 'body', 'outfit', K, 'tip', v, f, m))
    out += [merge(f'outfit_{K}_cords', cords), merge(f'outfit_{K}_tips', tips)]
    out += sleeve(K, [(0, -.030), (.031, -.024), (.050, .000), (.0560, .028), (.0560, .052), (.0480, .072)], 'outfit', 'outfitDark', (.074, .0460, .0130, .0085), 'outfitDark', folds=(4, .0), cuff_seg=16)
    out += shoes(K, toe=1.05)
    # toe cap and laces
    hx = HIP[0] + .002
    up = lambda P: smin(sdf.ellipsoid(P, (hx, -.046, .030), (.0540 * 1.05, .0610, .0470)), sdf.capsule(P, (hx, .022, .040), (hx, .012, .086), .0460, .0400), .030)
    lc = []
    for y in (-.056, -.036):
        x = np.linspace(-.026, .026, 6)
        p = sdf.march(up, np.stack([hx + x, x * 0 + y, x * 0 + .5], 1), np.repeat(V(0, 0, -1)[None], 6, 0), .6)
        n = unit(sdf.grad(up, p, .003))
        v, f, m = sweep(p, n, .0052, .0042, 5, span=104)
        lc.append(Part('l', 'legL', 'outfit', K, 'cord', v, f, m))
    out += pair(merge(f'outfit_{K}_laces_legL', lc), 'legL', 'legR')
    out += leg(K, [(0, .160), (.033, .158), (.0360, .122), (.0440, .110), (.0470, .1015), (.0440, .092), (.0360, .084)], 'sock', name='sock')
    return out


PIECES = [face, hair, hat, outfit, hands]
for _p in PIECES:
    _p.whole_module = True
