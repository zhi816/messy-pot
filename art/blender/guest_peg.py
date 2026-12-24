"""Wooden guest: a turned block for a body, a ball for a head, dowel arms and legs. Clothes and hair are coats of paint: a thin even layer with a soft edge.
The growth rings on the crown show through the paint, so it reads as wood from the game's camera too."""
from guest_kit import *

K, NAME = 'peg', '木偶人'
PALETTE = dict(wood='#d6b48e', woodLow='#b8946d', blush='#d6987d', soft='#d2b28b', hair='#d3c3a3', ring='#a99572', coat='#8a959c', coatLow='#78848b', coatGrain='#7f8a91', cream='#ece1cc', pants='#94867a',
               shoe='#665850', eye='#43372f', lip='#a06a50')
GLOSS = dict(wood=.16, woodLow=.14, soft=.16, hair=.50, ring=.40, coat=.52, coatLow=.50, coatGrain=.50, cream=.52, pants=.50, shoe=.62, eye=.55, lip=.4)
SHADE = dict(wood=.72, cream=.75, hair=.8)
NECK = V(0, 0, .338)
PIVOTS = dict(body=(0, 0, 0), head=tuple(NECK), eyes=(0, -.15, .468), lids=(0, -.15, .468), armL=(.1235, 0, .283), armR=(-.1235, 0, .283), legL=(.051, 0, .128), legR=(-.051, 0, .128))
SETTLE = dict(rings_mark=.0022)
SIZE = (1.40, 1.58, .004)                             # body, head, lift of the head: about as big as a player on the phone
SIT = dict(lift=.093, leg=[-1.46, .028, -.066], arm=[-.85, 0, .06])
STRIDE, LIFT = .7, .20

HC = V(0, 0, .482)
ball_f = egg(HC, .160, .157, .146, .152, 2.06)
_body = turned([(.095, .1130), (.118, .1160), (.160, .1175), (.210, .1160), (.260, .1125), (.300, .1070), (.320, .1020), (.334, .0960), (.350, .0900)], 1.0)
body_f = lambda P: smax(smax(_body(P), .110 - P[:, 2], .014), P[:, 2] - .3340, .046)

# ------------------------------------------------------------------ paint
T_ = .0022                                                 # thickness of a coat of paint


def _polar(phi, s):
    """ray for a place on the head: phi round the head, s degrees down from the crown"""
    p, t = np.radians(phi), np.radians(s)
    d = np.stack([np.sin(p) * np.sin(t), -np.cos(p) * np.sin(t), np.cos(t)], -1)
    return HC + d * .4, -d


_S0 = .285


def _level(phi, s):
    """ray for a place on the body: s = height, and on past the shoulders to the neck"""
    p = np.radians(phi)
    s = np.broadcast_to(np.asarray(s, float), p.shape)
    e = np.radians(np.clip((s - _S0) / .075, 0, 1) * 70)       # above _S0 the rays lean up, so paint can run over the round shoulders
    d = np.stack([np.sin(p) * np.cos(e), -np.cos(p) * np.cos(e), np.sin(e)], -1)
    return d * .35 + np.stack([p * 0, p * 0, np.minimum(s, _S0)], -1), -d


def coat(name, group, slot, f, place, a, b, rows, cols, slot2='', mix=None, t=T_, edges=(True, True), off=0.0, unit_=1.0):
    """a layer of paint between two borders a(phi) and b(phi), with soft rolled edges. unit_ = metres per step of s"""
    phi = np.arange(cols) / cols * 360 - 180 if np.ndim(cols) == 0 else np.asarray(cols, float)
    A, B = a(phi), b(phi)
    e = .0034 / unit_ * np.sign(np.mean(B - A))
    R = [(A - e * .15, -.0012), (A + e * .10, t * .62), (A + e * .8, t)] if edges[0] else [(A, t)]
    R += [(A + e * .8 * edges[0] + (B - A - e * .8 * (int(edges[0]) + int(edges[1]))) * u, t) for u in np.linspace(0, 1, rows + 1)[1:-1]]
    R += [(B - e * .8, t), (B - e * .10, t * .62), (B + e * .15, -.0012)] if edges[1] else [(B, t)]
    G, N_ = [], []
    for s, h in R:
        o, d = place(phi, s)
        q = sdf.march(f, o, d, .5)
        n = unit(sdf.grad(f, q, .004))
        G.append(q + n * (h + off)); N_.append(n)
    G, N_ = np.stack(G, 1), np.stack(N_, 1)
    M, r = len(phi), len(R)
    fa = np.array([q for i in range(M) for j in ((i + 1) % M,) for k in range(r - 1) for q in ((i * r + k, i * r + k + 1, j * r + k + 1), (i * r + k, j * r + k + 1, j * r + k))])
    v, n = G.reshape(-1, 3), N_.reshape(-1, 3)
    fa = out(v, fa, n)
    area = np.linalg.norm(np.cross(v[fa[:, 1]] - v[fa[:, 0]], v[fa[:, 2]] - v[fa[:, 0]]), axis=1)
    fa = fa[area > 1e-9]
    nn = n.copy().reshape(M, r, 3)                           # the rolled edge catches the light
    gn = normals(v, fa, weld=True).reshape(M, r, 3)
    for i, on in ((1, edges[0]), (r - 2, edges[1])):
        if on:
            nn[:, i] = unit(nn[:, i] + gn[:, i] * .9)
    return part(K, name, group, slot, v, fa, nn.reshape(-1, 3), slot2, None if mix is None else mix(v))


def grain(f, runs, lift, c=None, fine=.012, least=4, most=11):
    """thin tapering streaks: runs = [(points, half width)]"""
    o = []
    for p, w in runs:
        n = max(Q(least, min(least, 9)), min(Q(48, most), int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / Q(fine, .34 / (most - 1))) + 2))
        o.append(ribbon(f, p, np.array([.10, .8, 1, .9, 1, .75, .10]) * w * Q(1, 1.35), lift, (n, n), c))
    return lump(o)


def runs_of(mask):
    """index ranges where mask holds, round a closed line"""
    n = len(mask)
    if mask.all():
        return [np.arange(n + 1) % n]
    s = int(np.argmin(mask))
    m = np.roll(mask, -s)
    o, i = [], 0
    while i < n:
        if m[i]:
            j = i
            while j < n and m[j]:
                j += 1
            if j - i > 5:
                o.append((np.arange(i, j) + s) % n)
            i = j
        else:
            i += 1
    return o


# ------------------------------------------------------------------ head
CHEEK = blush(ball_f, [(.092, .4290, .025, .015, .80)])


_hl = np.array([(-180, 117), (-150, 114), (-122, 104), (-100, 99), (-84, 96), (-70, 84), (-52, 76), (-30, 73), (-8, 68), (12, 62), (25, 58), (37, 63), (54, 75), (72, 87), (86, 97), (102, 99), (124, 105), (152, 114), (180, 117)], float)
_hx = np.arange(-180, 180)
_hy = np.interp(_hx, _hl[:, 0], _hl[:, 1])
_hw = np.exp(-(np.arange(-15, 16) / 5.5) ** 2 / 2)
_hy = np.convolve(np.r_[_hy[-15:], _hy, _hy[:15]], _hw / _hw.sum(), 'valid')
HAIRLINE = lambda p: np.interp((np.asarray(p) + 180) % 360 - 180, np.r_[_hx, 180], np.r_[_hy, _hy[0]])              # short painted hair, brushed to one side: degrees down from the crown


def _angles(v):
    q = v - HC
    return np.degrees(np.arctan2(q[:, 0], -q[:, 1])), np.degrees(np.arccos(np.clip(q[:, 2] / np.linalg.norm(q, axis=1), -1, 1)))


def head():
    rows = Q([0, 12, 24, 35, 45, 54, 62, 70, 78, 86, 94, 102, 110, 118, 126, 134, 142, 150, 159, 169, 180], [0, 26, 48, 66, 82, 98, 114, 134, 156, 180])

    def sink(v):                                             # the wood lies deeper where paint covers it
        p, s = _angles(v)
        return .0050 * smoothstep(3, 9, HAIRLINE(p) - s)
    h = globe(K, 'head', 'head', 'wood', ball_f, HC, rows, Q(56, 20), 'blush', CHEEK, tuck=sink)
    t = Q(T_ * 1.25, .0045)
    hr = coat('hair', 'head', 'hair', ball_f, _polar, lambda p: p * 0, HAIRLINE, Q(12, 5), Q(56, 20), t=t, edges=(False, True), unit_=.0027)
    # growth rings: circles round the heart of the wood, which comes out just behind the crown
    A = unit(V(.05, .36, 1))
    X = unit(np.cross(V(0, 1, 0), A)); Y = np.cross(A, X)
    a = np.arange(120) / 120 * math.tau
    on = []
    for i, r in enumerate(Q((.009, .021, .034, .048, .062, .077, .091, .104), (.014, .040, .068, .096))):
        rr = r * (1 + .05 * np.cos(2 * a + .8) + .025 * np.cos(3 * a + 2 + i * .3))
        p = HC + V(.004, 0, 0) + (np.cos(a) * rr)[:, None] * X + (np.sin(a) * rr)[:, None] * Y + A * .3
        q = sdf.march(ball_f, p, np.repeat(-A[None], len(a), 0), .4)
        on.append((q[np.r_[np.arange(120), 0]][::Q(3, 4)], Q((.0012, .0021)[i % 2], .0026)))
    out_ = [h, hr, part(K, 'rings_mark', 'head', 'ring', *grain(ball_f, on, t + Q(.0007, .0018), tuple(HC), .009, 18, 34))]
    if not LIGHT[0]:                                         # the same rings come out again below the hair, very faint, and stop short of the face
        low = []
        for i, r in enumerate((.146, .137, .126, .113)):
            rr = r * (1 + .012 * np.cos(2 * a + .8 + i) + .010 * np.cos(3 * a + 2 + i * .5))
            p = HC + V(.004, 0, 0) + (np.cos(a) * rr)[:, None] * X + (np.sin(a) * rr)[:, None] * Y - A * .3
            q = sdf.march(ball_f, p, np.repeat(A[None], len(a), 0), .4)
            phi, s_ = _angles(q)
            for k in runs_of((np.abs(phi) > 70 + 6 * (i % 2)) & (s_ > HAIRLINE(phi) + 3) & (q[:, 2] < HC[2] + .01)):
                low.append((q[k], (.0013, .0020)[i % 2]))
        if low:
            out_.append(part(K, 'head_grain_mark', 'head', 'soft', *grain(ball_f, low, .0006, tuple(HC))))
    return out_


def face():
    return dots(K, ball_f, .0580, .468, .0130, tall=1.22, shut=1.35) + [mouth(K, ball_f, [(-.0155, .4290), (-.0080, .4243), (0, .4228), (.0080, .4243), (.0155, .4290)], .0021)]


# ------------------------------------------------------------------ body
HEM = lambda p: .1560 + .0016 * np.sin(np.radians(p) * 3 + 1) + .0010 * np.sin(np.radians(p) * 5)
flat = lambda z: (lambda p: p * 0 + z)


def body():
    b = globe(K, 'body', 'body', 'wood', body_f, (0, 0, .215), Q([0, 14, 26, 120, 128, 134, 139, 143, 147, 152, 162, 180], [0, 24, 122, 134, 142, 150, 180]), Q(44, 18), 'woodLow', lambda P, n: .7 * smoothstep(.130, .112, P[:, 2]), tuck=lambda v: .0045 * smoothstep(.128, .134, v[:, 2]))
    n = Q(np.unique(np.r_[-180:180:8, -4, 4, -12, 12, -20, 20]), np.unique(np.r_[-180:180:20, -8, 8, -28, 28]))
    cp = np.array([(0, .3300), (3, .3190), (7, .3020), (13, .2870), (21, .2800), (31, .2810), (44, .2880), (62, .2945), (90, .2970), (130, .2950), (180, .2930)])
    dip = lambda p: np.interp(np.abs((np.asarray(p) + 180) % 360 - 180), cp[:, 0], cp[:, 1])
    me = np.unique(np.r_[n, Q([-7, 7, -10, 10, -14, 14, -17, 17, -28, 28, -34, 34, -2, 2, 0], [-4, 4, -14, 14])])
    ct = coat('coat', 'body', 'coat', body_f, _level, HEM, lambda p: np.minimum(.3370, dip(p) + Q(.0120, .0030)), Q(12, 6), me, 'coatLow', lambda v: smoothstep(.24, .16, v[:, 2]))
    pt = coat('pants', 'body', 'pants', body_f, _level, flat(.1270), lambda p: HEM(p) + .002, Q(2, 1), n, t=T_ * .75)
    st = coat('stripe', 'body', 'cream', body_f, _level, lambda p: HEM(p) + .0150, lambda p: HEM(p) + .0222, 1, n, t=.0010, off=T_, edges=(False, False))
    o = [b, ct, pt, st]
    if Q(1, 0):
        o.append(coat('stripe2', 'body', 'cream', body_f, _level, lambda p: HEM(p) + .0270, lambda p: HEM(p) + .0295, 1, n, t=.0010, off=T_, edges=(False, False)))
    # neck ring: one turned bead between body and head
    v, f, m, _ = revolve(lambda a: np.array([(.050, .3610), (.0620, .3550), (.0715, .3465), (.0750, .3380), (.0730, .3285), (.0600, .3220)])[Q([0, 1, 2, 3, 4, 5], [0, 2, 3, 5])], Q(36, 14))
    o.append(part(K, 'collar_ring', 'body', 'wood', v, out(v, f, m), m))
    top = lambda P: body_f(P) - T_
    # painted collar, buttons, pockets, and a half belt behind
    o.append(coat('collar', 'body', 'cream', body_f, _level, dip, flat(.3360), Q(5, 2), me, t=Q(.0022, .0040), off=T_, edges=(True, False)))
    o.append(part(K, 'opening_mark', 'body', 'coatGrain', *ribbon(top, [(.010, -.12, z) for z in np.linspace(.306, .1590, 7)], .0011, .0010, (12, 5), (0, 0, .22))))
    o.append(part(K, 'buttons', 'body', 'cream', *lump([bead(top, (0, -.12, z), .0088, .0042, (0, 0, z), (16, 7)) for z in (.258, .226, .194)])))
    pk = [ribbon(top, [V(math.sin(math.radians(a)) * .12, -math.cos(math.radians(a)) * .12, .2140 + .0010 * s * (a - 38 * s) / 13) for a in np.linspace(38 * s - 12, 38 * s + 12, 5)], .0030, .0012, (9, 5), (0, 0, .21)) for s in (1, -1)]
    pk.append(ribbon(top, [V(math.sin(math.radians(a)) * .12, -math.cos(math.radians(a)) * .12, .2180) for a in np.linspace(142, 218, 7)], np.array([.7, 1, 1, 1, .7]) * .0056, .0012, (13, 6), (0, 0, .218)))
    o.append(part(K, 'pocket_mark', 'body', 'cream', *lump(pk)))
    o.append(part(K, 'belt_buttons', 'body', 'wood', *lump([bead(lambda P: top(P) - .0012, (math.sin(math.radians(a)) * .12, -math.cos(math.radians(a)) * .12, .2180), .0070, .0034, (0, 0, .218), (14, 6)) for a in (150, 210)])))
    if not LIGHT[0]:                                         # long grain, showing through the paint, and flecks on the bare foot of the block
        g = np.random.default_rng(8)
        c1 = []
        for phi in np.arange(-176, 180, 10.5):
            p = phi + g.uniform(-4, 4)
            if abs(p) < 9:
                continue
            z0, z1 = .186 + g.uniform(0, .030), .284 - g.uniform(0, .050)
            u = np.linspace(0, 1, 5)
            o_, d_ = _level(p + 1.2 * np.sin(u * 2.4 + phi), z0 + (z1 - z0) * u)
            c1.append((o_ + d_ * .22, g.uniform(.0007, .0013)))
        o.append(part(K, 'coat_grain_mark', 'body', 'coatGrain', *grain(body_f, c1, T_ + .0008, None, .022)))
    return o


def dowel(name, group, slot, prof, S, A, seg, slot2='', mix=None):
    """round bar along A from S: prof = (radius, distance along it)"""
    X = unit(V(0, -1, 0) + A * A[1])
    R = np.stack([np.cross(X, A), X, A], 1) @ np.diag([1, -1, 1])
    v, f, n, _ = revolve(lambda a: np.asarray(prof, float), Q(*seg), S, R)
    n = normals(v, f)
    if ((v - v.mean(0)) * n).sum() < 0:
        f, n = f[:, ::-1], -n
    return part(K, name, group, slot, v, f, n, slot2, None if mix is None else mix(v))


def limbs():
    S = V(*PIVOTS['armL'])
    A = unit(V(.27, -.05, -.96))
    # arm: a painted sleeve with a cream line, then the bare round hand
    sl = dowel('sleeve_armL', 'armL', 'coat', Q([(0, -.0330), (.0120, -.0315), (.0220, -.0250), (.0290, -.0130), (.0310, .003), (.0315, .040), (.0322, .0770), (.0315, .0800), (.0270, .0806), (.0165, .0800)], [(0, -.0330), (.0200, -.0260), (.0305, -.0040), (.0322, .0790), (.0165, .0800)]), S, A, (22, 9), 'coatLow', lambda v: .8 * smoothstep(.0, .08, (v - S) @ A))
    cu = dowel('cuff_armL', 'armL', 'cream', [(.0326, .0640), (.0333, .0650), (.0334, .0700), (.0329, .0710)], S, A, (22, 9))
    hd = dowel('hand_armL', 'armL', 'wood', Q([(.0180, .0740), (.0190, .0830), (.0225, .0880), (.0268, .0960), (.0282, .1050), (.0262, .1150), (.0200, .1240), (.0110, .1292), (0, .1310)], [(.0190, .0760), (.0225, .0870), (.0282, .1040), (.0200, .1240), (0, .1310)]), S, A, (20, 9), 'woodLow', lambda v: .5 * smoothstep(.10, .13, (v - S) @ A))
    # a wooden washer where the arm is pinned to the body
    wa = part(K, 'pin_L', 'body', 'wood', *_washer(S))
    # leg: painted trouser, bare ankle, painted shoe
    H = V(*PIVOTS['legL'])
    D = V(0, 0, -1)
    lg = dowel('trouser_legL', 'legL', 'pants', Q([(0, -.0370), (.0150, -.0340), (.0290, -.0220), (.0350, -.006), (.0355, .030), (.0355, .0580), (.0345, .0600), (.0280, .0606)], [(0, -.0370), (.0270, -.0240), (.0355, .002), (.0355, .0590), (.0280, .0606)]), H, D, (22, 9))
    ak = dowel('ankle_legL', 'legL', 'wood', [(.0265, .0560), (.0265, .0900)], H, D, (18, 8))
    foot = lambda P: smax(sdf.ellipsoid(P, (H[0], -.014, .012), (.0400, .0540, .0340)), .010 - P[:, 2], .005)
    sh = globe(K, 'shoe_legL', 'legL', 'shoe', foot, (H[0], -.014, .020), Q([0, 22, 40, 56, 70, 84, 97, 108, 118], [0, 34, 62, 88, 106]), Q(26, 11))
    so = sole(K, stadium((H[0], -.032), (H[0], .006), .0395, .0385), (H[0], -.013, 0), z=(0, .0130), lip=.0022, n=(28, 12), slot='wood')
    return pair(sl) + pair(cu) + pair(hd) + [wa, mirror(wa, f'guest_{K}_pin_R', 'body')] + pair(lg, 'legL', 'legR') + pair(ak, 'legL', 'legR') + pair(sh, 'legL', 'legR') + pair(so, 'legL', 'legR')


def _washer(S):
    p, n = on_surface(body_f, (S[0] + .1, 0, S[2]), (-1, 0, 0))
    v, f, m, _ = revolve(lambda a: Q([(0, .014), (.0190, .0135), (.0215, .0110), (.0215, -.004)], [(0, .014), (.0210, .0120), (.0215, -.004)]), Q(20, 9), p, basis(n))
    m = normals(v, f)
    if (m @ n).sum() < 0:
        f, m = f[:, ::-1], -m
    return v, f, m


PIECES = [head, face, body, limbs]
