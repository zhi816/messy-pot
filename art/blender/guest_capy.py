"""Animal guest: a small upright capybara in an open-collared striped shirt and shorts. It is the animal itself: one furry head with a real muzzle, paws and bare feet.
Low round ears and a flat crown leave room for an order bubble; no tail, so it sits on any chair."""
from guest_kit import *

K, NAME = 'capy', '小動物客人（水豚）'
PALETTE = dict(fur='#c3ae95', muzzle='#ab957c', stroke='#9b8670', nose='#7a6759', nostril='#3a2b24', eye='#2f2621', glint='#fffaf0', lip='#58412f', ear='#8b7763', paw='#857160',
               shirt='#a6b4ba', shirtLow='#84949c', stripe='#e0d9ca', button='#a58a68', shorts='#848b7e', shortsLow='#6c7367')
GLOSS = dict(fur=.06, muzzle=.10, nose=.42, nostril=.35, eye=.90, button=.5, paw=.14)
SHADE = dict(shirt=.70, stripe=.70, fur=.85)
NECK = V(0, .010, .360)
EZ = .5330
PIVOTS = dict(body=(0, 0, 0), head=tuple(NECK), eyes=(0, -.11, EZ), lids=(0, -.11, EZ), armL=(.094, 0, .298), armR=(-.094, 0, .298), legL=(.055, .004, .116), legR=(-.055, .004, .116))
SEAT = dict(fwd=.012)
SETTLE = dict(fur_mark=.0026)
SIZE = (1.50, 1.62, .002)                             # body, head, lift of the head: about as big as a player on the phone
SIT = dict(lift=.0965, leg=[-1.50, .0385, -.076], arm=[-.70, 0, .10])
STRIDE, LIFT = .7, .10


# ------------------------------------------------------------------ head: a loaf with a blunt muzzle
def head_f(P):
    """a soft loaf: round skull, full cheeks, and the capybara's short deep muzzle cut off blunt in front"""
    skull = sdf.ellipsoid(P, (0, .036, .4960), (.144, .142, .112))
    cheek = sdf.ellipsoid(np.stack([np.sqrt(P[:, 0] ** 2 + .0004), P[:, 1], P[:, 2]], 1), (.046, -.006, .447), (.106, .114, .079))
    muz = sdf.rbox(P, (0, -.092, .4680), (.088, .102, .0760), .056, sdf.rot((1, 0, 0), .05))
    return smin(smin(skull, cheek, .060), muz, .064)


def head():
    rows = Q([0, 11, 22, 32, 41, 50, 58, 66, 73, 80, 87, 94, 101, 108, 116, 124, 133, 142, 152, 165, 180], [0, 26, 48, 66, 82, 98, 116, 138, 180])
    a = Q(np.r_[np.arange(-60, 61, 5), np.arange(68, 293, 8)], np.r_[-60, -42, -25, -8, 8, 25, 42, 60, np.arange(84, 290, 24)])

    def tone(P, n):
        return np.clip(.95 * smoothstep(-.07, -.175, P[:, 1]) * smoothstep(.570, .515, P[:, 2]) * .85 + .45 * smoothstep(.415, .370, P[:, 2]), 0, 1)
    h = globe(K, 'head', 'head', 'fur', head_f, (0, -.030, .466), rows, a, 'muzzle', tone, soft=.006)
    o = [h]
    # nose: what makes it a capybara and not a bear: a wide low pad, nearly fur coloured, with two big nostrils far apart
    N0 = _front(head_f, V(0, -.4, .5060))

    def nose_f(P):
        d = head_f(P)
        q = P - N0
        lat = np.sqrt((q[:, 0] / 1.95) ** 2 + (q[:, 2] / .88) ** 2 + (q[:, 1] * .45) ** 2 + 1e-9) - .0215
        return smax(smax(d - .0044, lat, .009), -(d + .006), .004)
    o.append(sculpt(K, 'nose', 'head', 'nose', nose_f, (-.07, -.25, .45), (.07, -.10, .57), (360, 84), h=.0022, slot2='muzzle', mix=lambda P, n: .75 * smoothstep(.0040, .0003, head_f(P)), cut=lambda P: head_f(P) < -Q(.002, .0052), sym=True, soft=.003))
    o.append(part(K, 'nostril_mark', 'head', 'nostril', *lump([spot(nose_f, (s * .0245, -.26, N0[2] - .0010), oval(.0056, .0098, (14, 8), turn=38 * s), lift=.0012, c=(s * .0245, -.10, N0[2] - .0030)) for s in (1, -1)])))
    o.append(part(K, 'philtrum_mark', 'head', 'lip', *_line(head_f, np.array([_front(head_f, V(0, -.4, z)) for z in (.4880, .4770, .4660, .4550)]), np.array([.5, 1, 1, .9]) * .0016, n=(8, 4))))
    o.append(mouth(K, head_f, [(-.0360, .4530), (-.0260, .4450), (-.0120, .4460), (0, .4550), (.0120, .4460), (.0260, .4450), (.0360, .4530)], .0021, n=(31, 11)))
    # ears
    for s in (1,):
        c = V(.087, .094, .5865)
        N = unit(V(.42, -.80, .30))
        B = basis(N)
        def ear(P):
            d = sdf.ellipsoid(P, c, (.0180, .0225, .0125), B)
            return smax(d, -sdf.ellipsoid(P, c + N * .0125, (.0105, .0140, .0095), B), .006)
        e = sculpt(K, 'earL', 'head', 'fur', ear, c - .045, c + .045, (300, 64), h=.0024, slot2='ear', mix=lambda P, n: smoothstep(.0160, .008, np.linalg.norm((P - c) @ B[:, :2], axis=1)) * ((P - c) @ N > .0), soft=.003, cut=lambda P: head_f(P) < -.006)
        o += [e, mirror(e, f'guest_{K}_earR', 'head')]
    # a few short brush strokes for fur, in twos and threes
    st = []
    for x, y, w_ in ((0, -.030, .034), (.012, -.012, .030), (-.013, -.010, .032), (.026, .012, .028), (-.024, .016, .026), (.003, .022, .034)):                 # combed back over the crown
        p = np.array([V(x, y, .62), V(x * 1.12, y + w_ * .5, .62), V(x * 1.3, y + w_, .62)])
        st.append(ribbon(head_f, p, np.array([.15, 1, .8, .1]) * .0025, Q(.0011, .0007), (6, 4), (0, .02, .40)))
    for x, y, z, dx, dz in ((.118, -.030, .490, .006, -.026), (.128, -.012, .478, .006, -.028), (.132, .010, .490, .005, -.026), (.070, .165, .545, .004, -.030), (.052, .170, .530, .003, -.030), (.030, .175, .552, .002, -.028), (-.050, .170, .500, -.004, -.030), (-.070, .165, .512, -.004, -.028),
                            (.010, .175, .470, 0, -.028), (-.012, .178, .480, 0, -.030), (.105, .120, .500, .005, -.030), (.118, .100, .486, .005, -.028), (-.110, .115, .540, -.005, -.030), (-.122, .095, .526, -.005, -.030)):
        for s in ((1, -1) if y < .05 else (1,)):
            p = np.array([V(x * s, y, z), V((x + dx * .5) * s, y + .002, z + dz * .5), V((x + dx) * s, y, z + dz)])
            st.append(ribbon(head_f, p - V(0, 0, .022), np.array([.15, 1, .8, .1]) * .0024, Q(.0011, .0007), (6, 4), (0, .0, .470)))
    o.append(part(K, 'fur_mark', 'head', 'stroke', *lump(st[::Q(1, 2)])))
    return o


def face():
    """two round bead eyes set into the fur, turned towards the front so they look at you from every side"""
    o = dots(K, head_f, .0840, EZ, .0150, tall=1.16, shut=1.30, line=.0030)[1:]        # only the shut lids from here
    N = unit(V(.50, -.82, .16))
    p = _front(head_f, V(.0840, -.4, EZ))
    c = p + N * .0018
    B = basis(N)
    eye = lambda P: sdf.ellipsoid(P, c, (.0168, .0202, .0118), B)
    a = np.arange(Q(22, 10)) / Q(22, 10) * math.tau
    v, f, n = [], [], []
    for t in Q((0, 18, 36, 54, 72, 90, 108), (0, 40, 74, 106)):
        d = np.stack([np.cos(a) * math.sin(math.radians(t)), np.sin(a) * math.sin(math.radians(t)), a * 0 + math.cos(math.radians(t))], 1) * [.0168, .0202, .0118]
        v.append(c + d @ B.T); n.append(unit((d / np.array([.0168, .0202, .0118]) ** 2) @ B.T))
    M, R = len(a), len(v)
    f = np.array([q for r in range(R - 1) for i in range(M) for k in ((i + 1) % M,) for q in ((r * M + i, (r + 1) * M + i, (r + 1) * M + k), (r * M + i, (r + 1) * M + k, r * M + k))])
    v, n = np.vstack(v), np.vstack(n)
    f = np.where(f < M, 0, f)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    e = part(K, 'eyes', 'eyes', 'eye', *_used(v, out(v, f, n), n))
    g = spot(eye, c + N * .02 + V(-.0040, 0, .0046), oval(.0044, .0048, (12, 7)), lift=.0006, c=tuple(c))
    # heavy upper lids: the calm, half asleep look
    R_, cap = np.array([.0168, .0202, .0118]), []
    up = unit(V(.20, 1, -.06))                                             # local: x across, y up, z out of the face
    X = basis(up, (0, 0, 1))
    b_ = np.arange(Q(24, 12)) / Q(24, 12) * math.tau
    rows = [(t, 1.10) for t in Q((0, 16, 30, 42, 51), (0, 28, 51))] + [(55, 1.07), (54, .96)][Q(0, 1):]
    for t, k in rows:
        t = math.radians(t)
        cap.append((np.stack([np.cos(b_) * math.sin(t), np.sin(b_) * math.sin(t), b_ * 0 + math.cos(t)], 1) @ X.T) * R_ * k)
    M = len(b_)
    lf = np.array([q for r in range(len(rows) - 1) for i in range(M) for k in ((i + 1) % M,) for q in ((r * M + i, (r + 1) * M + i, (r + 1) * M + k), (r * M + i, (r + 1) * M + k, r * M + k))])
    lf = np.where(lf < M, 0, lf)
    lf = lf[(lf[:, 0] != lf[:, 1]) & (lf[:, 1] != lf[:, 2]) & (lf[:, 0] != lf[:, 2])]
    cap = np.vstack(cap)
    ln = unit((cap / R_ ** 2) @ B.T)
    lv = c + cap @ B.T
    lid = part(K, 'lid', 'eyes', 'fur', *_used(lv, out(lv, lf, ln), ln))
    lid2 = mirror(lid, 'lid2', 'eyes')
    o.append(part(K, 'eyes_lid', 'eyes', 'fur', *lump([(lid.v, lid.f, lid.n), (lid2.v, lid2.f, lid2.n)]), 'muzzle', np.full(2 * len(lid.v), .55)))
    e2, g2 = mirror(e, 'e2', 'eyes'), part(K, 'eyes_light', 'eyes', 'glint', *g)
    m = mirror(g2, 'g2', 'eyes')
    return [part(K, 'eyes', 'eyes', 'eye', *lump([(e.v, e.f, e.n), (e2.v, e2.f, e2.n)])), part(K, 'eyes_light', 'eyes', 'glint', *lump([(g2.v, g2.f, g2.n), (m.v, m.f, m.n)]))] + o


def _used(v, f, n):
    u = np.unique(f)
    m = np.zeros(len(v), int)
    m[u] = np.arange(len(u))
    return v[u], m[f], n[u]


# ------------------------------------------------------------------ shirt, shorts
SQ = .90
_b = turned([(.078, .108), (.110, .1190), (.150, .1240), (.200, .1210), (.250, .1110), (.295, .0960), (.330, .0760), (.360, .0580), (.385, .050)], SQ, (0, .004))
shirt_f = lambda P: smax(smax(_b(P) - .0016 * np.cos(4 * np.radians(about(P)) + .6) * smoothstep(.22, .14, P[:, 2]), .1220 + .010 * np.cos(np.radians(about(P)) * 2) - P[:, 2], .008), P[:, 2] - .366, .01)


def clothes():
    b = globe(K, 'shirt', 'body', 'shirt', shirt_f, (0, .004, .230), Q([18, 30, 42, 54, 66, 78, 90, 101, 111, 120, 127, 133, 138, 143, 148, 156], [20, 42, 64, 88, 110, 128, 140, 150]), Q(48, 18), 'shirtLow', lambda P, n: .85 * smoothstep(.175, .125, P[:, 2]) + .25 * smoothstep(.31, .35, P[:, 2]))
    o = [b]
    st = []
    for a in Q((22, 40, 58, 76, 94, 112, 130, 148, 166, -166, -148, -130, -112, -94, -76, -58, -40, -22), (20, 60, 120, 160, -160, -120, -60, -20)):
        t = math.radians(a)
        lo = .1220 + .010 * math.cos(2 * t) + .0170
        p = [V(math.sin(t) * .12, -math.cos(t) * .12, z) for z in np.linspace(.3420, lo, 6)]
        st.append(ribbon(shirt_f, p, Q(.0028, .0044), Q(.0010, .0016), (13, 7)))
    o.append(part(K, 'stripes_mark', 'body', 'stripe', *lump(st)))
    # button band, collar, pocket; a yoke seam and a small loop behind
    q, n = cast(shirt_f, [(0, -.12, z) for z in np.linspace(.334, .1480, 8)])
    v, f, m, _ = knit(q, n, .0125, .0042, ribs=1, depth=0, n=(16, 6), seg=(12, 6), square=.55)
    o.append(part(K, 'placket', 'body', 'shirt', v, f, m, 'shirtLow', np.full(len(v), .28)))
    o.append(part(K, 'buttons', 'body', 'button', *lump([bead(shirt_f, (0, -.12, z), .0082, .0076, (0, .004, z), (14, 6)) for z in (.288, .244, .200, .160)[:Q(4, 3)]])))
    o.append(collar())
    v, f, m, _ = revolve(lambda a: np.array([(.060, .410), (.060, .375), (.063, .350), (.068, .338)]), Q(24, 10), (0, .006, 0))
    o.append(part(K, 'neck', 'body', 'fur', v, f, m, 'muzzle', np.full(len(v), .5)))
    a = math.radians(41)
    from chef_body import applique
    poly = rounded(np.array([(-.0215, .021), (-.0215, -.014), (0, -.024), (.0215, -.014), (.0215, .021)]), .005, 3)
    v, f, n, m = applique(shirt_f, V(math.sin(a) * .14, -math.cos(a) * .14, .236), V(-math.sin(a), math.cos(a), 0), poly, .0044, Q((0, .6, .88), (0, .86)), Q(24, 9), sink=.002)
    o.append(part(K, 'pocket', 'body', 'shirt', v, f, n, 'shirtLow', .25 + .5 * smoothstep(.248, .254, v[:, 2])))
    seam = [ribbon(shirt_f, [V(math.sin(math.radians(a)) * .1, -math.cos(math.radians(a)) * .1, .2960 - .004 * math.cos(math.radians((a - 180) * 2))) for a in np.linspace(112, 248, 7)], .0013, Q(.0018, .0022), (22, 8))]
    seam += [ribbon(shirt_f, [V(x, .12, z) for z in np.linspace(.290, .1500, 6)], .0012, Q(.0018, .0022), (12, 5)) for x in (.0090, -.0090)]
    if LIGHT[0]:                                          # the light shirt keeps its stripes; a seam this thin would only flicker against them
        return _shorts(o)
    o.append(part(K, 'yoke_mark', 'body', 'shirtLow', *lump(seam)))
    return _shorts(o)


def _shorts(o):
    sh = lambda P: smax(turned([(.060, .070), (.100, .0880), (.118, Q(.1020, .0990)), (.135, Q(.1050, .0990)), (.170, .096)], SQ, (0, .004))(P), smax(.1080 - P[:, 2], P[:, 2] - .15, .004), .014)
    o.append(globe(K, 'shorts', 'body', 'shorts', sh, (0, .004, .120), Q([70, 88, 98, 106, 114, 124, 142, 180], [70, 92, 104, 118, 180]), Q(36, 16), 'shortsLow', lambda P, n: smoothstep(.125, .095, P[:, 2]) * .8))
    return o


def collar():
    """a soft shirt collar in one piece: it stands round the neck, folds over, and ends in two points beside the opening"""
    s = 1
    a = np.radians(np.linspace(4, 356, Q(47, 18)))
    G = []
    u = 1 - np.abs(np.linspace(-1, 1, len(a)))
    drop = np.interp(u, [0, .10, .30, .6, 1], [.030, .040, .031, .024, .023])                       # the point hangs lowest beside the opening
    for r0, dz, th in ((.0, .0, 0), (.0035, .0060, 0), (.0110, .0060, 0), (.0170, -.0040, 0), (.0, 0, 1), (.0, 0, 2), (0, 0, 3)):
        pts = []
        for i, t in enumerate(a):
            d = V(math.sin(t) * s, -math.cos(t) * SQ, 0)
            top = V(0, .004, .3500) + d * .0660
            if th == 0:
                pts.append(top + d * r0 + V(0, 0, dz))
                continue
            z = .3500 - drop[i] * (.55 if th == 1 else 1)
            q, n = cast(shirt_f, d * .12 + V(0, 0, z))
            pts.append(q[0] + n[0] * (.0110 if th == 1 else .0085 if th == 2 else -.0005))
        G.append(pts)
    G = np.array(G).transpose(1, 0, 2)
    v, f, n = grid(G, False)
    c = V(0, .004, .335)
    if (n * (v - c) * [1, 1, .2]).sum() < 0:
        f, n = f[:, ::-1], -n
    e = [0, len(a) - 1]                                                                        # close both ends
    K_ = G.shape[1]
    ex = [(i * K_ + 0, i * K_ + j, i * K_ + j + 1) for i in e for j in range(1, K_ - 1)]
    f = np.vstack([f, ex, np.array(ex)[:, ::-1]])
    return part(K, 'collar', 'body', 'shirt', v, f, n, 'shirtLow', np.clip(.15 + .7 * smoothstep(.330, .322, v[:, 2]) * 0 + .12, 0, 1) + v[:, 0] * 0)


def limbs():
    S = V(*PIVOTS['armL'])
    A = unit(V(.50, -.12, -.84))
    X = unit(V(0, -1, 0) + A * A[1])
    R = np.stack([np.cross(X, A), X, A], 1) @ np.diag([1, -1, 1])
    prof = [(0, -.030), (.024, -.024), (.0370, -.002), (.0405, .022), (.0430, .046)]
    m = Q(8, 4)
    v, f, n, _ = revolve(lambda a: np.vstack([curve(prof, m), [(.0440, .0500), (.0436, .0540), (.0360, .0535), (.0300, .044)]]), Q(22, 9), S, R)
    n = normals(v, f)
    if ((v - (S + A * .015)) * n).sum() < 0:
        f, n = f[:, ::-1], -n
    sl = part(K, 'sleeve_armL', 'armL', 'shirt', v, f, n, 'shirtLow', .7 * smoothstep(.030, .054, (v - S) @ A))
    band = part(K, 'sleeve_stripe_armL', 'armL', 'stripe', *_ringline(S, A, R, [(.0424, .0400), (.0434, .0445)], Q(22, 9), Q(.0010, .0016)))
    w = S + A * .098
    arm = lambda P: smin(sdf.capsule(P, S + A * .030, w, .0265, .0260), smin(sdf.ellipsoid(P, w + A * .004, (.0275, .0270, .0270)), sdf.capsule(P, w + X * .012, w + X * .026 + A * .004, .0125, .0110), .010), .010)
    h = sculpt(K, 'arm_armL', 'armL', 'fur', arm, w - .10, w + .07, (320, 84), h=.0028, slot2='paw', mix=lambda P, n: .95 * smoothstep(-.012, .022, (P - w) @ A), cut=lambda P: (P - S) @ A < .040, soft=.003)
    hx, hy, hz = PIVOTS['legL']
    cuff = [(0, -.046), (.030, -.040), (.0470, -.018), (.0495, .004), (.0500, .0360), (.0488, .0400), (.0430, .0400), (.039, .030)]
    D = np.diag([1, 1, -1])
    v, f, n, _ = revolve(lambda a: np.asarray(cuff)[Q(slice(None), [0, 2, 3, 5, 7])] * [1 + .13 * math.cos(a) ** 2, 1], Q(26, 11), (hx, hy, hz), D)
    n = normals(v, f)
    if ((v - V(hx, hy, hz)) * n).sum() < 0:
        f, n = f[:, ::-1], -n
    t = part(K, 'short_legL', 'legL', 'shorts', v, f, n, 'shortsLow', .8 * smoothstep(hz - .010, hz - .040, v[:, 2]))
    foot = lambda P: smax(smin(sdf.capsule(P, (hx, hy, .10), (hx, hy - .002, .040), .0400, .0365), smin(sdf.ellipsoid(P, (hx + .003, -.030, .022), (.0430, .0560, .0260)), functools.reduce(np.minimum, [sdf.sphere(P, (hx + .003 + x, -.076 + abs(x) * .30, .0165), .0160) for x in (-.024, 0, .024)]), .012), .020), .001 - P[:, 2], .005)
    g = sculpt(K, 'foot_legL', 'legL', 'fur', foot, (hx - .07, -.12, -.01), (hx + .07, .07, .13), (560, 120), h=.0028, slot2='paw', mix=lambda P, n: .95 * smoothstep(-.030, -.070, P[:, 1]) + .4 * smoothstep(.05, .01, P[:, 2]), cut=lambda P: P[:, 2] > .098, soft=.003)
    return pair(sl) + pair(band) + pair(h) + pair(t, 'legL', 'legR') + pair(g, 'legL', 'legR')


def _ringline(S, A, R, prof, seg, lift):
    v, f, n, _ = revolve(lambda a: [(r + lift, z) for r, z in prof], seg, S, R)
    n = normals(v, f)
    if ((v - (S + A * .04)) * n).sum() < 0:
        f, n = f[:, ::-1], -n
    return v, f, n


from guest_kit import _front, _behind, _line, _drop        # noqa: E402  small helpers without a public name
DROP = .013                                               # the head sits low between the shoulders
PIVOTS.update(eyes=(0, -.11, EZ - DROP), lids=(0, -.11, EZ - DROP))


def _low(make):
    def low():
        o = make()
        for p in o:
            p.v = p.v - V(0, 0, DROP)
        return o
    low.__name__ = make.__name__
    return low


PIECES = [_low(head), _low(face), clothes, limbs]
