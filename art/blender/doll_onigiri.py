"""Rice-ball boy, v4. A hand-pressed rice triangle with a sheet of nori and salmon roe on top, short fat seaweed curls under it,
eyes shaped like the rice ball itself (round on top, flat below), a linen wrap jacket and straw sandals."""
import functools
from doll_body import *
from doll_head import *
from chef_body import normals

K = 'onigiri'
PALETTE = dict(skin='#fbdcc4', blush='#eda18c', white='#fffdf8', light='#ffffff', eyeShade='#d8bba4', iris='#4c5680', irisDark='#1f2233', lash='#2b2a33', brow='#3e4a42', lip='#9a5548',
               hair='#56635a', hairTip='#8d9c84', hat='#fbf7ec', hatRim='#e6dcc6', nori='#37423a', noriLight='#5d6b56', roe='#e2703a', roeLight='#f6a764',
               outfit='#d3c5aa', outfitDark='#a99a7e', trim='#46524a', trimDark='#2f3933', belt='#a94f4b', beltDark='#7f3839', pants='#66736a', pantsDark='#47524b', turnup='#7b8878', sock='#fbf6ea', sockDark='#dccfb8', straw='#d6b67c', strawDark='#a98548')
GLOSS = dict(hair=.05, iris=.55, irisDark=.55, white=.35, hat=.16, hatRim=.10, nori=.30, noriLight=.25, roe=.85, roeLight=.85, straw=.05)
STRIDE = .42
LIFT = .30


def face():
    """a dome with a flat floor, nearly all iris, one big round light: he has just been fed"""
    p = face_part(K, [(.158, .4310, .048, .028, .95), (0, .4640, .030, .017, .50), (0, .5600, .100, .030, .22)], ear_size=1.0)
    m = front_line('mouth_' + K, 'mouth', K, 'lip', face_form, [(-.0165, .4345), (-.0070, .4285), (.0070, .4285), (.0165, .4345)], [.0010, .0021, .0021, .0010], n=11, lift=.0002)
    a = np.linspace(math.pi, 0, 17)
    top = np.stack([.0460 * np.cos(a) + .002, -.0230 + .0640 * np.sin(a) ** .80], 1)                        # from the inner corner over the top
    floor = np.array([(.0400, -.0320), (.0200, -.0290), (.0000, -.0280), (-.0190, -.0290), (-.0370, -.0320)])   # pushed up by the cheek
    lid = rounded(np.vstack([top, floor]), .012, 4)
    e = eyes(K, lid, x=.108, iris=(.0350, .0420), at=(-.0030, .0040), look=.0030, glint=(-.22, .40, .0105), flick=None,
             lash=[(0, .0016), (.06, .0036), (.12, .0044), (.25, .0050), (.40, .0058), (.52, .0056), (.60, .0034), (.65, 0), (.97, 0), (1, .0016)], shut=(.042, -.012, -.004, False))
    b = [front_line('b', 'eyes', K, 'brow', face_form, [(s * .088, .5530), (s * .100, .5562), (s * .114, .5540)], [.0050, .0092, .0050], t=.0026, n=9, lift=.0004) for s in (1, -1)]
    return [p, m] + e + [merge(f'eyes_{K}_brow', b)]


# ------------------------------------------------------------------ hair: short fat curls, every one a club that ends in a round pillow
_h = loop([(0, .624), (30, .620), (60, .606), (85, .570), (120, .530), (180, .510), (240, .530), (275, .570), (300, .606), (330, .620)], 6)
#       where it leaves the crown, where it ends (angle, height), thickness at the end
LOCKS = [((-2, .790), (-13, .624), .058), ((16, .790), (10, .612), .055), ((40, .785), (32, .626), .057), ((60, .780), (55, .604), .058), ((-24, .790), (-36, .610), .057), ((-50, .785), (-58, .622), .056),
         ((82, .770), (80, .612), .062), ((106, .770), (107, .622), .064), ((134, .770), (136, .600), .066), ((164, .770), (166, .620), .066), ((194, .770), (196, .598), .066), ((224, .770), (225, .620), .066), ((250, .770), (252, .600), .064), ((278, .770), (279, .620), .060),
         ((92, .650), (93, .536), .060), ((120, .640), (122, .508), .062), ((150, .640), (151, .488), .062), ((181, .640), (180, .500), .064), ((210, .640), (209, .486), .062), ((238, .640), (237, .512), .062), ((266, .650), (266, .540), .060)]


def club(a, b, r):
    """from the crown down along the head, swelling, then rolled in at the end"""
    m = [(a[0] + (b[0] - a[0]) * t + 3.5 * math.sin(t * math.pi * 1.6), a[1] + (b[1] - a[1]) * t) for t in (0, .35, .7, 1)]
    c = np.array([on_dome(*q)[0] for q in m])
    n = unit(sdf.grad(dome, c, .004))
    R = r * np.array([.62, .84, 1, .96])
    c = c - n * (R * np.interp(c[:, 2], (.55, .61, .66, .74), (.58, .80, 1.0, 1.06)))[:, None]                    # flush with the head where a hat may sit, plump below
    f = flip(list(c), list(R), .0095)
    f.c, f.r = c.mean(0), np.linalg.norm(c[0] - c[-1]) / 2 + r * 1.6
    return f


def lay(locks):
    def g(P, d):
        for q in locks:
            near = np.where(np.linalg.norm(P - q.c, axis=1) < q.r)[0]
            if len(near):
                d[near] = smin(d[near], q(P[near]), q.k)
        return d
    return g


WORN = [club(*q) for q in LOCKS]


def crown(P, d):
    """without the rice ball: the same curls, whirled round the top"""
    d = lay(WORN)(P, d)
    for i in range(7):
        a = math.radians(i * 51.4 + 12)
        pts = [V(*DC) + V(math.sin(a + w) * math.sin(h), -math.cos(a + w) * math.sin(h), math.cos(h)) * .6 for w, h in ((-1.0, .06), (-.6, .34), (-.2, .60), (.1, .84))]
        c = sdf.march(dome, np.array(pts), unit(V(*DC) - np.array(pts)), .6)
        R = np.array([.040, .056, .066, .062]) * (1 + .06 * math.sin(i * 2.3))
        c = c - unit(c - V(*DC)) * (R * [.8, .5, .30, .45])[:, None]
        q = flip(list(c), list(R), .0095)
        near = np.where(np.linalg.norm(P - c.mean(0), axis=1) < .24)[0]
        d[near] = smin(d[near], q(P[near]), q.k)
    return d


def hair():
    mix = lambda P, n: np.clip(.85 * smoothstep(.004, .040, dome(P)) * smoothstep(-.6, .3, n[:, 2]) + .15 * smoothstep(.60, .50, P[:, 2]), 0, 1)
    return hair_parts(K, hair_form(_h, (), (), edge=.034, extra=lay(WORN)), tris=3500, mix=mix, extra=1500, top=.30, bare=hair_form(_h, (), (), edge=.034, extra=crown))


# ------------------------------------------------------------------ the rice ball
C, AX = V(0, .034, .742), tilt(3, -6)
TRI = rounded([(-.392, -.062), (.392, -.062), (0, .476)], .235, 14)
DEEP = lambda z: np.interp(z, (-.07, .02, .14, .26, .38), (.268, .274, .234, .172, .100))


def rice(P):
    q = (P - C) @ AX
    t = sdf.poly2d(q[:, [0, 2]], TRI)
    d = smax(t, np.abs(q[:, 1]) - DEEP(q[:, 2]), .115)
    x, y, z = q.T * 34
    lump = np.sin(x + 1.3 * np.sin(z * .7)) * np.sin(y * .9 + 1.1) + np.sin(z * 1.1 + .8 * np.sin(x * .8)) * np.sin(y * .7 + x * .4 + 2)
    dent = .040 * np.exp(-((q[:, 0] - .010) ** 2 + (q[:, 1] + .010) ** 2) / .062 ** 2) * smoothstep(.20, .30, q[:, 2])          # pressed in for the filling
    return (d + .0030 * lump + dent) * .88


NORI = rounded([(-.112, -.20), (.112, -.20), (.104, .120), (-.104, .120)], .014, 4)


def nori(P):
    q = (P - C) @ AX
    ruf = .0022 * np.sin(q[:, 2] * 46) * np.sin(q[:, 0] * 31 + 1)
    return pad(rice(P) + .0022 * np.sin(q[:, 0] * 60) * .4, sdf.poly2d(q[:, [0, 2]], NORI) + ruf, .0090, .0042) * .9


def grain(c, B, L, W, H):
    """one grain seen from above: widest a little off the middle, narrow blunt ends, a ridge along it; only the half that shows. B columns = along, across, up"""
    e = np.array([(1, .36), (.44, .96), (-.36, 1), (-1, .40), (-1, -.36), (-.40, -.96), (.36, -1), (1, -.40)]) * [L, W]
    v = np.vstack([np.c_[e, np.full(8, -.0016)], [[.42 * L, 0, H], [-.42 * L, 0, H]]])
    n = np.vstack([np.c_[e / W * [.6, 1], np.full(8, .45)], [[.25, 0, 1], [-.25, 0, 1]]])
    f = [(i, (i + 1) % 8, 8 if i in (0, 5, 6, 7) else 9) for i in range(8)] + [(1, 9, 8), (5, 8, 9)]
    return v @ B.T + c, np.array(f), unit(n @ B.T)


def grains():
    """single grains lying on the ball in all directions, half sunk"""
    rng, out, kept = np.random.default_rng(5), [], []
    for _ in range(1200):
        if len(kept) >= 62:
            break
        u = unit(rng.normal(0, 1, 3) * V(1, 1, .8))
        if u[2] < -.25:
            continue
        o = C + AX @ (u * .7 + V(0, 0, .10))
        c, n = on_surface(rice, o, -(AX @ u))
        if dome(c[None])[0] < .030 or nori(c[None])[0] < .020 or (kept and np.min(np.linalg.norm(np.array(kept) - c, axis=1)) < .043):
            continue
        if any(np.linalg.norm(c - r_[0]) < r_[1] + .018 for r_ in ROE):
            continue
        kept.append(c)
        v, f, m = grain(c, basis(n) @ sdf.rot((0, 0, 1), rng.uniform(0, math.pi)), rng.uniform(.0195, .0245), rng.uniform(.0092, .0108), .0074)
        out.append(Part('g', 'head', 'hat', K, 'hat', v, f, m, 'hatRim', np.full(len(v), .35 * rng.random())))
    return [merge(f'hat_{K}_grains', out[:23]), merge(f'hat_{K}_grains_more', out[23:])]                       # the light version leaves out the second lot


def _roe():
    """eggs heaped in the dent"""
    out = []
    for x, y, h, r in ((-.038, -.034, 0, .0300), (.026, -.046, 0, .0320), (.062, .004, 0, .0290), (.028, .046, 0, .0310), (-.036, .036, 0, .0300), (-.066, .000, 0, .0270), (-.004, .000, .030, .0330), (.034, -.006, .046, .0270)):
        o = C + AX @ V(x + .010, y - .010, .7)
        c, n = on_surface(rice, o, -AX[:, 2])
        out.append((c + AX[:, 2] * (r * .30 + h), r))
    return out


ROE = _roe()


def hat():
    g = lambda P: sdf.poly2d(((P - C) @ AX)[:, [0, 2]], TRI)
    out = [sculpt('hat_' + K, 'head', 'hat', K, 'hat', rice, (-.42, -.34, .56), (.42, .40, 1.20), 1700, h=.0040, slot2='hatRim', soft=.006, cut=lambda P: (dome(P) < .002) | (nori(P) < -.0045),
                  mix=lambda P, n: .55 * smoothstep(-.1, -.8, n[:, 2]) + .35 * smoothstep(.05, .0, dome(P))),
           sculpt(f'hat_{K}_nori', 'head', 'hat', K, 'nori', nori, (-.20, -.34, .56), (.20, .40, .96), 620, h=.0030, slot2='noriLight', soft=.004, cut=lambda P: (dome(P) < .002) | (rice(P) < .0015),
                  mix=lambda P, n: .55 * smoothstep(-.012, .0, sdf.poly2d(((P - C) @ AX)[:, [0, 2]], NORI)))]
    out += grains()
    e = []
    for i, (c, r) in enumerate(ROE):
        v, f, n = ball(c, r, 11, 7)
        hid = (rice(v) < -.003) | np.any([np.linalg.norm(v - c2, axis=1) < r2 - .002 for j, (c2, r2) in enumerate(ROE) if j != i], 0)
        v, f = v, f[~hid[f].all(1)]
        e.append(Part('r', 'head', 'hat', K, 'roe', v, f, n, 'roeLight', .75 * smoothstep(.2, -.9, n[:, 2])))                      # light comes through from below
    out.append(merge(f'hat_{K}_roe', e))
    return out


# ------------------------------------------------------------------ linen wrap jacket, shorts, split-toe socks, straw sandals
ZS = (.080, .130, .180, .235, .290, .345, .392)
tee = lambda P: pear(P, ZS, (.085, .090, .095, .1035, .100, .088, .068))
HEM = .172


def outfit():
    ov = dungarees(K, tee, [(0, .258), (45, .258), (90, .258), (135, .259), (180, .260)], hem=.080, cuff='turnup', slot='pants', slot2='pantsDark')
    out = ov.parts
    coat = lambda P: pear(P, (.150, .190, .225, .250, .290, .345, .392), (.1450, .1390, .1310, .1245, .1140, .1000, .0800))          # falls straight from the belt
    opening = lambda P: (P[:, 1] < 0) & (P[:, 2] > .312 + .058 * np.minimum(np.abs(P[:, 0] - .002) / .058, 1.6))                     # what the lapels leave free
    out.append(sculpt(f'outfit_{K}_coat', 'body', 'outfit', K, 'outfit', lambda P: smax(smax(coat(P), P[:, 2] - .380, .012), HEM - P[:, 2], .007), (-.19, -.18, .14), (.19, .18, .41), 640, h=.0032,
                      cut=lambda P: ((P[:, 2] < HEM + .003) & (ov.cloth(P) < -.004)) | ((P[:, 2] > .375) & (polar_body(P)[1] < .05)) | opening(P), slot2='outfitDark', soft=.004, mix=lambda P, n: .7 * smoothstep(.200, HEM, P[:, 2])))
    tuck(ov.parts, coat, HEM + .012)
    v, f, _, _ = revolve(lambda a: curve([(0, .4070), (.030, .4060), (.050, .4005), (.0640, .3925), (.0760, .3800), (.0860, .3600), (.0950, .3350), (.0970, .3120)], 8), 22, squash=SQ)
    out.append(Part(f'outfit_{K}_neck', 'body', 'outfit', K, 'skin', v, f, normals(v, f, weld=True)))
    under = strip(K, 'lapelR', 'trim', coat, [(-186, .392), (-120, .392), (-72, .388), (-34, .364), (-8, .330), (4, .312)], .0135, .0050, 20)
    over = strip(K, 'lapelL', 'trim', lambda P: coat(P) - .0022, [(186, .392), (120, .392), (72, .388), (34, .362), (0, .318), (-20, .284), (-31, .244)], .0135, .0062, 24)
    out += [under, over]
    wrap_ = lambda P: coat(P) - .0040
    out.append(band(K, 'belt', wrap_, .238, .0125, .0070))
    # flat knot on the hip, two short ends
    kc, kn = on_surface(wrap_, (-.8, -1, .238), (.62, .78, 0))
    B = basis(kn)
    knot = lambda P: sdf.union([sdf.ellipsoid(P, kc + kn * .007, (.0150, .0135, .0120), B), sdf.ellipsoid(P, kc + B @ V(.014, -.030, .006), (.0095, .0300, .0068), B @ sdf.rot((0, 0, 1), .40)),
                                sdf.ellipsoid(P, kc + B @ V(-.012, -.034, .006), (.0095, .0330, .0068), B @ sdf.rot((0, 0, 1), -.30))], .006)
    out.append(sculpt(f'outfit_{K}_knot', 'body', 'outfit', K, 'belt', knot, kc - .085, kc + .085, 260, h=.0024, cut=lambda P: wrap_(P) < -.004, slot2='beltDark', mix=lambda P, n: .6 * smoothstep(.226, .196, P[:, 2])))
    # a small crest between the shoulders: himself, in two pieces of felt
    v, f, n, m = applique(coat, (0, 1, .318), (0, -1, 0), rounded([(-.032, -.018), (.032, -.018), (0, .036)], .014, 3), .0036, (0, .8), 16, sink=.002)
    out.append(Part(f'outfit_{K}_crest', 'body', 'outfit', K, 'sock', v, f, n))
    v, f, n, m = applique(lambda P: coat(P) - .0030, (0, 1, .306), (0, -1, 0), rounded([(-.010, -.0090), (.010, -.0090), (.0095, .0090), (-.0095, .0090)], .0025, 2), .0026, (0, .7), 8, sink=.002)
    out.append(Part(f'outfit_{K}_crest_nori', 'body', 'outfit', K, 'trim', v, f, n))
    out += sleeve(K, [(0, -.030), (.031, -.024), (.050, .000), (.0550, .030), (.0560, .054), (.0550, .075)], 'outfit', 'outfitDark', (.075, .0545, .0110, .0072), 'trim', folds=(4, .0), mix=lambda t: .3 * smoothstep(.04, .08, t), cuff_seg=16)
    # feet
    out += [p if 'sole' not in p.name else p for p in shoes(K, slot='sock', sole='straw')]
    hx = HIP[0] + .002
    up = lambda P: smin(sdf.ellipsoid(P, (hx, -.046, .030), (.0540, .0610, .0470)), sdf.capsule(P, (hx, .022, .040), (hx, .012, .086), .0460, .0400), .030)
    for i, side in enumerate((1, -1)):                                   # the thong: from between the toes back to both sides
        d = unit(sdf.bezier([V(-.04, -.80, .52), V(side * .22, -.52, .86), V(side * .66, -.12, .72), V(side * .95, .22, .14), V(side * .97, .26, -.16)], 11))
        o = V(hx, -.040, .034)
        p = sdf.march(up, o + d * .16, -d, .16)
        n = unit(sdf.grad(up, p, .003))
        v, f, m = sweep(p, n, np.interp(np.arange(11), (0, 10), (.0060, .0092)), .0050, 5, span=104)
        out += pair(Part(f'outfit_{K}_thong{i}_legL', 'legL', 'outfit', K, 'belt', v, f, m), 'legL', 'legR')
    return out


PIECES = [face, hair, hat, outfit, hands]
for _p in PIECES:
    _p.whole_module = True
