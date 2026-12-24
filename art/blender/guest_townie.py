"""Townsperson guest: short plain hair in a few thick sweeps round one crown whorl, a scarf, a soft cardigan. A face with as little on it as possible."""
from guest_kit import *

K, NAME = 'townie', '小鎮居民'
PALETTE = dict(skin='#f3d5bc', blush='#e2a189', hair='#bba58b', hairTip='#d2bfa6', eye='#463a33', lip='#a26f5a', glint='#fffaf0',
               knit='#97a294', knitDark='#76826f', tee='#efe5d2', wood='#a58560', scarf='#8f9fa8', scarfDark='#6c7c86', trousers='#857a70', trousersDark='#6a6058', shoe='#75604f', sole='#cfc0a6')
GLOSS = dict(hair=.10, hairTip=.16, eye=.35, wood=.45, shoe=.45, sole=.15, knit=0, trousers=0)
SHADE = dict(skin=.55, tee=.6, sole=.8, scarf=.95)
NECK = V(0, .004, .362)
PIVOTS = dict(body=(0, 0, 0), head=tuple(NECK), eyes=(0, -.15, .468), lids=(0, -.15, .468), armL=(.092, .004, .300), armR=(-.092, .004, .300), legL=(.054, .004, .130), legR=(-.054, .004, .130))
SIZE = (1.22, 1.50, .008)                             # body, head, lift of the head: about as big as a player on the phone
SIT = dict(lift=.092, leg=[-1.53, .031, -.058], arm=[-.72, 0, .10])
STRIDE, LIFT = .75, .22

# ------------------------------------------------------------------ head
HC = V(0, .002, .492)
_bun = egg(HC, .166, .156, .126, .165, 2.25)
face_f = _bun                                              # no nose and no brows: two dots, a mouth and warm cheeks are all he gets
CHEEKS = blush(face_f, [(.106, .4300, .029, .017, .75)])

DC = V(0, .014, .520)
W = unit(V(.24, .34, .91))                                 # the whorl sits behind the middle, a little to one side
WX = unit(np.cross(V(0, 1, 0), W))
WY = np.cross(W, WX)
PART = np.array([-172, -118, -74, -34, 14, 62, 112, 150])                # where one thick sweep starts to lie over the next (degrees round the whorl)
TWIST = 24
_hem = lambda q: np.interp(np.abs(q), [0, 25, 48, 66, 84, 104, 130, 155, 180], [.553, .549, .533, .512, .494, .480, .446, .428, .424])


def _swirl(P):
    q = P - DC
    r = np.linalg.norm(q, axis=1)
    th = np.arccos(np.clip(q @ W / np.maximum(r, 1e-6), -1, 1))
    a = np.degrees(np.arctan2(q @ WX, q @ WY)) + TWIST * th
    a = (a + 180) % 360 - 180
    e = np.r_[PART, PART[0] + 360]
    a = np.where(a < PART[0], a + 360, a)
    k = np.clip(np.searchsorted(e, a, 'right') - 1, 0, len(PART) - 1)
    w = e[k + 1] - e[k]
    return th, (a - e[k]) / w, np.radians(w) * np.sin(np.clip(th, .3, 1.7)) * .195          # angle from the whorl, place inside the sweep 0..1, its width in metres


def shell_f(P):
    """the hair without its hem: a round shell with one step wherever a sweep lies over the next"""
    q = P - DC
    r = np.stack([np.full(len(q), .199), np.where(q[:, 1] > 0, .192, .190), np.where(q[:, 2] > 0, .186, .300)], 1)
    a, b = np.linalg.norm(q / r, axis=1), np.linalg.norm(q / r ** 2, axis=1)
    d = a * (a - 1) / np.maximum(b, 1e-6)
    th, u, w = _swirl(P)
    ridge = smoothstep(0, .020, u * w) * (1 - smoothstep(.10, 1, u) * .97)                  # steep on one side, melting away on the other
    return d - .0115 * smoothstep(.12, .75, th) * ridge + .004


def hair():
    """mesh lines run along the sweeps, so every step stays one clean line from the crown to its tip"""
    e = np.r_[PART, PART[0] + 360]
    cu = Q((.0, .03, .07, .12, .18, .27, .38, .50, .62, .74, .85, .94), (.0, .17, .60))
    a = np.concatenate([e[k] + (e[k + 1] - e[k]) * np.array(cu) for k in range(len(PART))])
    uu = np.tile(cu, len(PART))
    C, N = len(a), 90
    th = np.linspace(.0, 2.35, N)

    def ray(t, i):
        az = np.radians(a[i] - TWIST * t)
        return W * np.cos(t)[:, None] + np.sin(t)[:, None] * (WX * np.sin(az)[:, None] + WY * np.cos(az)[:, None])
    ii = np.repeat(np.arange(C), N)
    d = ray(np.tile(th, C), ii)
    p = sdf.march(shell_f, DC + d * .4, -d, .4).reshape(C, N, 3)
    phi = np.degrees(np.arctan2(p[..., 0], -(p[..., 1] - .01)))
    for _ in range(3):                                         # every line of hair gets one height to end at, so the hem never folds back
        at = (np.abs(p[..., 2] - (.50 if _ == 0 else tip_[:, None])) + (th[None] < .5)).argmin(1)
        ph = np.unwrap(np.radians(phi[np.arange(C), at]))
        ph = np.degrees(ph)
        tip_ = _hem((ph + 180) % 360 - 180)
    phi = np.repeat(((ph + 180) % 360 - 180)[:, None], N, 1)
    hem = _hem(phi) + .012 - .027 * np.sin(math.pi * uu[:, None] ** .8) * (1 - .35 * smoothstep(120, 170, np.abs(phi)))
    under = (p[..., 2] < hem) & (th[None] > .5)
    k = under.argmax(1)
    f = ((p[..., 2] - hem)[np.arange(C), k - 1] / np.maximum((p[..., 2] - hem)[np.arange(C), k - 1] - (p[..., 2] - hem)[np.arange(C), k], 1e-6)).clip(0, 1)
    end = th[k - 1] + f * (th[1] - th[0])
    R = np.array(Q((0, .06, .13, .20, .27, .34, .41, .48, .55, .62, .69, .76, .83, .89, .95, 1), (0, .22, .46, .70, .88, 1)))
    M = len(R)
    ii = np.repeat(np.arange(C), M)
    d = ray((end[:, None] * R[None]).ravel(), ii)
    g = sdf.march(shell_f, DC + d * .4, -d, .4)
    n = unit(sdf.grad(shell_f, g, .004)).reshape(C, M, 3)
    g = g.reshape(C, M, 3)
    E, out_ = g[:, -1], unit((g[:, -1] - DC) * [1, 1, 0])
    T = unit(E - g[:, -2])                                     # the way the hair falls at its tip
    rim = [E + T * .0050 - out_ * .0022, E + T * .0068 - out_ * .0085, E + T * .0040 - out_ * .0165]
    rim = Q(rim, rim[1:2])
    inn = sdf.march(lambda P: _bun(P) + .006, E + out_ * .02 + V(0, 0, .002), -out_, .12)
    G = np.concatenate([g, np.stack(rim + [inn], 1)], 1)
    r = G.shape[1]
    v = G.reshape(-1, 3)
    fa = np.array([q for i in range(C) for j in ((i + 1) % C,) for t in range(r - 1) for q in ((i * r + t, i * r + t + 1, j * r + t + 1), (i * r + t, j * r + t + 1, j * r + t))])
    top = np.arange(C) * r                                      # one point at the whorl
    fa = np.where(np.isin(fa, top), 0, fa)
    fa = fa[(fa[:, 0] != fa[:, 1]) & (fa[:, 1] != fa[:, 2]) & (fa[:, 0] != fa[:, 2])]
    ref = np.concatenate([n, np.stack([T + out_ * (1 - i * .6) for i in range(len(rim))] + [T - out_], 1)], 1).reshape(-1, 3)
    fa = out(v, fa, ref)
    used = np.unique(fa)
    m = np.zeros(len(v), int); m[used] = np.arange(len(used))
    v, fa = v[used], m[fa]
    t_, u_, _ = _swirl(v)
    edge = np.tile(np.r_[np.zeros(M - 1), .4, np.full(r - M, .5)], C)[used]
    mix = np.clip(.52 * smoothstep(.60, .44, v[:, 2]) + .42 * (1 - smoothstep(.10, .60, u_)) * smoothstep(.03, .10, u_) * smoothstep(.3, .8, t_) - edge * .6, 0, 1)
    return part(K, 'hair', 'head', 'hair', v, fa, normals(v, fa), 'hairTip', mix)


def head():
    rows = Q([0, 40, 62, 72, 80, 87, 93, 99, 105, 111, 118, 126, 135, 146, 160, 180], [0, 58, 78, 92, 106, 120, 138, 160])
    front = [0, 5, 10, 16, 22, 28, 35, 43, 52, 62, 74, 88, 105, 125, 150]
    cols = Q(np.array(front + [180] + [-x for x in front[:0:-1]]), np.array([0, 16, 32, 50, 72, 105, 150, 210, 255, 288, 310, 328, 344]))
    f = globe(K, 'face', 'head', 'skin', face_f, HC, rows, cols, 'blush', CHEEKS)
    f.n = chef_common.soft_under(f.n, .40)
    o = [f, hair()]

    def ear_f(P):
        c = V(.166, .010, .452)
        R = basis(unit(V(.90, -.42, .02)))
        q = (P - c) @ R
        return smax(sdf.ellipsoid(P, c, (.0205, .0275, .0125), R), -sdf.ellipsoid(P, c + R[:, 2] * .0125, (.0115, .0170, .0085), R), .005) + q[:, 0] * 0
    e = sculpt(K, 'earL', 'head', 'skin', ear_f, (.13, -.04, .41), (.21, .06, .50), (210, 44), h=.0022, slot2='blush', mix=lambda P, n: .55 * smoothstep(.012, .002, ear_f(P + n * 0) + np.linalg.norm((P - V(.176, .004, .452)) / [1, 1.2, 1.5], axis=1) - .006))
    neck = part(K, 'neck', 'body', 'skin', *_tube([(.336, .070), (.352, .062), (.372, .062), (.400, .058)], 20, 8))
    return o + [e, mirror(e, f'guest_{K}_earR', 'head'), neck]


def _tube(rows, a, b):
    v, f, n, _ = revolve(lambda _a: np.array([(r, z) for z, r in rows[::-1]]), Q(a, b), (0, .006, 0))
    return v, f, n


def face():
    return dots(K, face_f, .0640, .468, .0120, tall=1.36, bulge=.0030, glint=.32, shut=1.45) + [mouth(K, face_f, [(-.0135, .4290), (-.0070, .4252), (0, .4240), (.0070, .4252), (.0135, .4290)], .0020)]


# ------------------------------------------------------------------ clothes
SQ = .84
_b = turned([(.080, .110), (.112, .124), (.150, .1275), (.200, .1200), (.250, .1080), (.295, .0930), (.330, .0740), (.360, .0560), (.390, .045)], SQ, (0, .004))
RIB = 28


def body_f(P):
    a = np.arctan2(P[:, 0], -(P[:, 1] - .004) / SQ)
    d = _b(P)
    d = d - .0020 * np.cos(3 * a + 1.0) * np.exp(-((P[:, 2] - .185) / .035) ** 2)                                       # one or two soft creases
    d = d - .0026 * np.exp(-((P[:, 2] - .150 - .008 * np.cos(2 * a)) / .012) ** 2)                                         # the knit puffs over the ribbed hem
    return smax(smax(d, .148 - P[:, 2] - .0, .012), P[:, 2] - .366, .01)


def hem_band(name, prof, seg, group='body', O=(0, .004, 0), R=None, ribs=RIB, sq=SQ, slot='knit', depth=.0021):
    """ribbed cuff or hem: every rib is modelled on the fine one, left plain on the light one"""
    S = Q(ribs * 3, seg)
    c = np.asarray(prof, float)

    def pr(a):
        w = Q(depth, 0) * math.cos(a * ribs)
        k = np.array([0] + [1] * (len(c) - 2) + [0])
        return c + np.stack([w * k, 0 * k], 1)
    v, f, n, (ang, row) = revolve(pr, S, O, R, sq)
    m = (.5 - .5 * np.cos(ang * ribs)) * .75 * Q(1, .5)
    return part(K, name, group, slot, v, f, n, 'knitDark', m)


def clothes():
    top = globe(K, 'cardigan', 'body', 'knit', body_f, (0, .004, .230), Q([18, 28, 38, 50, 62, 74, 86, 98, 109, 118, 126, 133, 139, 145, 152], [18, 38, 62, 86, 108, 126, 140, 152]), Q(48, 16), 'knitDark',
                lambda P, n: .55 * smoothstep(.172, .150, P[:, 2]) + .30 * smoothstep(.29, .35, P[:, 2]))
    o = [top, hem_band('hem', [(.100, .1520), (.1255, .1500), (.1290, .1440), (.1285, .1230), (.1250, .1150), (.1130, .1135), (.02, .1150)] if not LIGHT[0] else [(.100, .1520), (.1290, .1450), (.1275, .1200), (.1130, .1135), (.03, .1150)], 20)]
    # button band and three wooden buttons down the front, two patch pockets
    zs = np.linspace(.344, .1155, 9)
    full = lambda P: smin(_b(P), np.hypot(P[:, 0], (P[:, 1] - .004) / SQ) - .1285 + (np.abs(P[:, 2] - .132) > .02) * 9, .002) if False else _b(P) - .0016
    q, n = cast(full, [(0, -.12, z) for z in zs])
    v, f, m, sh = knit(q + n * .0010, n, .0135, .0050, ribs=1.0, depth=.0010, n=(16, 5), seg=(10, 5), square=.60)
    o.append(part(K, 'placket', 'body', 'knit', v, f, m, 'knitDark', .30 + sh * .4))
    o.append(part(K, 'buttons', 'body', 'wood', *lump([bead(full, (0, -.12, z), .0098, .0092, (0, .004, z), (12, 6)) for z in (.300, .238, .176)])))
    pk = [part(K, 'p', 'body', 'knit', *_pocket(s)) for s in (1, -1)]
    pk = part(K, 'pockets', 'body', 'knit', *lump([(p.v, p.f, p.n) for p in pk]), 'knitDark', None)
    pk.mix = .30 + .45 * smoothstep(.177, .187, pk.v[:, 2])
    o.append(pk)
    return o


def _pocket(s):
    from chef_body import applique
    a = math.radians(40) * s
    z = .172
    f = lambda P: _b(P) - .0016
    p = V(math.sin(a) * .14, -math.cos(a) * .14, z)
    d = V(-math.sin(a), math.cos(a), 0)
    poly = rounded(np.array([(-.0265, -.026), (.0265, -.026), (.0275, .0150), (-.0275, .0150)]), .010, 4)
    v, fa, n, m = applique(f, p, d, poly, .0060, Q((0, .84), (0, .8)), Q(16, 7), sink=.002)
    return v, fa, n


def limbs():
    S = V(*PIVOTS['armL'])
    A = unit(V(.44, -.10, -.88))
    X = unit(V(0, -1, 0) + A * A[1])
    R = np.stack([np.cross(X, A), X, A], 1)
    prof = [(0, -.030), (.024, -.024), (.0360, -.004), (.0375, .022), (.0365, .050), (.0370, .072), (.0345, .086), (.026, .092)]
    v, f, n, (ang, row) = revolve(lambda a: curve(prof, Q(11, 6)) + np.stack([.0011 * np.cos(2 * a + np.linspace(0, 5, Q(11, 6))) * np.linspace(0, 1, Q(11, 6)), np.zeros(Q(11, 6))], 1), Q(20, 9), S, R @ np.diag([1, -1, 1]))
    sl = part(K, 'sleeve_armL', 'armL', 'knit', v, out(v, f, n), n, 'knitDark', .45 * smoothstep(.055, .088, (v - S) @ A))
    c = hem_band('cuff_armL', [(.020, .0830), (.0318, .0840), (.0338, .0880), (.0334, .1040), (.0305, .1090), (.0210, .1080)][::1] if not LIGHT[0] else [(.020, .0830), (.0338, .0880), (.0334, .1040), (.0210, .1080)], 9, 'armL', S, R @ np.diag([1, -1, 1]), 12, 1.0, depth=.0014)
    c.f = out(c.v, c.f, c.n)
    w = S + A * .120
    H = np.stack([np.cross(X, -A), X, -A], 1)
    hand = lambda P: smin(sdf.capsule(P, S + A * .092, w, .0215, .0225), smin(sdf.ellipsoid(P, w + A * .004, (.0225, .0275, .0275), H), sdf.capsule(P, w + X * .014 - A * .004, w + X * .031 + A * .006, .0110, .0100), .009), .012)
    h = sculpt(K, 'hand_armL', 'armL', 'skin', hand, w - .07, w + .07, (260, 60), h=.0026, slot2='blush', mix=lambda P, n: .30 * smoothstep(.010, .032, (P - w) @ A), cut=lambda P: (P - S) @ A < .096)
    h.n = chef_common.soft_under(h.n)
    # trousers: a round thigh that turns inside the hem, so nothing opens when he sits or walks
    hx, hy, hz = PIVOTS['legL']
    leg = lambda P: smin(sdf.sphere(P, (hx, hy, hz), .0520), sdf.capsule(P, (hx, hy, hz), (hx + .001, hy, .062), .0520, .0495), .004)
    leg_ = lambda P: smax(leg(P), .0480 - P[:, 2], .005)
    t = globe(K, 'trouser_legL', 'legL', 'trousers', leg_, (hx, hy, .100), Q([0, 28, 52, 74, 96, 116, 130, 139, 146, 156], [0, 44, 86, 122, 142, 154]), Q(20, 9), 'trousersDark', lambda P, n: .8 * smoothstep(.070, .050, P[:, 2]))
    foot = stadium((hx + .003, -.040), (hx + .001, .024), .0420, .0375)
    shoe = lambda P: smax(smin(sdf.ellipsoid(P, (hx + .003, -.036, .026), (.0425, .0500, .0345)), sdf.capsule(P, (hx + .001, .016, .034), (hx, .008, .062), .0385, .0360), .022), .012 - P[:, 2], .004)
    s = globe(K, 'shoe_legL', 'legL', 'shoe', shoe, (hx + .002, -.018, .030), Q([24, 38, 50, 61, 71, 80, 89, 98, 106, 113, 119], [26, 50, 72, 94, 116]), Q(30, 12), soft=.003)
    return pair(sl) + pair(c) + pair(h) + pair(t, 'legL', 'legR') + pair(s, 'legL', 'legR') + pair(sole(K, foot, (hx + .002, -.010, 0), z=(0, .0185), lip=.0035, n=(26, 10)), 'legL', 'legR')


def scarf():
    a = np.radians(np.arange(0, 360, 30))
    c, w = [], []
    for t in a:
        z = .3520 - .0130 * math.cos(t) + .003 * math.sin(2 * t)
        c.append(V(math.sin(t) * .0880, -math.cos(t) * .0830 + .002, z)); w.append(V(math.sin(t), -math.cos(t), .42))
    v, f, n, m = knit(c, w, .0350, .0275, ribs=2.4, depth=.0032, n=(40, 16), closed=True, seg=(20, 8), square=.80, flow=1.0)
    o = [part(K, 'scarf', 'body', 'scarf', v, f, n, 'scarfDark', m)]
    base = lambda P: _b(P) - .004
    for i, (deg, z0, z1, L, turn) in enumerate(((34, .334, .212, .022, .002), (158, .356, .196, .022, -.004))):
        t = math.radians(deg)
        d, side = V(math.sin(t), -math.cos(t), 0), V(math.cos(t), math.sin(t), 0)
        pts, nr = [], []
        for u, off in ((0, .016), (.20, .0250), (.52, .0125), (1, .0085)):
            q, n = cast(base, d * .15 + V(0, 0, z0 + (z1 - z0) * u) + side * turn * u)
            pts.append(q[0] + n[0] * [1, 1, 0] * off); nr.append(unit(n[0] * [1, 1, .3]))
        v, f, n, m = knit(pts, nr, [.0240, .0275, .0290], .0095, ribs=1.6, depth=.0018, n=(20, 6), seg=(14, 6), square=.72, flow=.4, bands=((.70, .77), (.84, .91)) if not LIGHT[0] else ((.80, .90),))
        o.append(part(K, f'scarf_end{i}', 'body', 'scarf', v, f, n, 'scarfDark', m))
        al = unit(pts[-1] - pts[-2])
        o.append(part(K, f'scarf_fringe{i}', 'body', 'scarf', *fringe(pts[-1], al, unit(np.cross(al, nr[-1])), .0265, L, count=(7, 4), seg=(5, 3), rnd=i + 5), 'scarfDark', None))
        o[-1].mix[:] = .35
    t = math.radians(33)
    v, f, n, m = knot(V(math.sin(t) * .0880, -math.cos(t) * .0830 + .002, .3400), (math.sin(t), -math.cos(t), .10), (0, 0, 1), w=.0215, r=(.0385, .0350), t=.0070, turn=.05)
    o.append(part(K, 'scarf_knot', 'body', 'scarf', v, f, n, 'scarfDark', m))
    return o


PIECES = [head, face, clothes, limbs, scarf]
