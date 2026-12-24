"""Bean guest: one smooth bean with a bean's bend and the little scar on its back, short limbs, big round eyes, a small scarf.
The scarf hides the joint where the upper half nods."""
from guest_kit import *
from guest_kit import _front, _line

K, NAME = 'bean', '豆豆人'
# one model, many colours: the game picks one per guest. Clean milky tones, lighter than the wooden floor and calmer than the players; the low side keeps the hue instead of going grey
COLOURS = dict(
    pea=('豌豆綠', dict(body='#b2c993', bodyLow='#b7dc8a', limb='#a9c188', speck='#8fa96e', hilum='#f6eedb', hilumRim='#839a63', lip='#5f6b45', blush='#dfa98b', scarf='#f3e8d2', scarfDark='#d0b993')),
    butter=('奶油黃', dict(body='#efd697', bodyLow='#fbdc8c', limb='#e9cd8b', speck='#d3b06c', hilum='#fcf6e6', hilumRim='#bf9a5a', lip='#856745', blush='#eaab82', scarf='#93b0bb', scarfDark='#6f909e')),
    sky=('天空藍', dict(body='#a9c8da', bodyLow='#a6d6f4', limb='#a0c1d5', speck='#82a7bd', hilum='#f8f1e2', hilumRim='#7a9cb2', lip='#526b7b', blush='#e2b0a2', scarf='#f0dbae', scarfDark='#cfae74')),
    taro=('芋頭紫', dict(body='#b5abd4', bodyLow='#b9acec', limb='#aba1cd', speck='#9184b3', hilum='#f8f1e4', hilumRim='#877ba8', lip='#625a7b', blush='#d9a8ac', scarf='#efccab', scarfDark='#cfa27c')),
    cream=('米豆白', dict(body='#f1e8d6', bodyLow='#fdeccb', limb='#ece0ca', speck='#ceb090', hilum='#7a5a49', hilumRim='#ab8a70', lip='#8a6856', blush='#eab196', scarf='#9dbb9f', scarfDark='#779a7b')),
    mint=('薄荷綠', dict(body='#abd3c5', bodyLow='#a2e3cb', limb='#a0cbbc', speck='#82b2a1', hilum='#f8f1e2', hilumRim='#79a695', lip='#4d7468', blush='#e3ae98', scarf='#dfa67f', scarfDark='#bb815a')))
PALETTE = dict(COLOURS['pea'][1], eye='#3a312b', eyeLow='#8a6248', glint='#fffaf0')
GLOSS = dict(body=.34, bodyLow=.06, blush=.3, speck=.34, hilum=.30, limb=.32, eye=.85, eyeLow=.55)
SHADE = dict(body=.28, limb=.35, scarf=.65)
NECK = V(.012, -.004, .318)
EYE = (-.006, .436)                                       # middle of the face
LOOK = (.0640, .4215, .0236, 1.10, .0088)
PIVOTS = dict(body=(0, 0, 0), head=tuple(NECK), eyes=(EYE[0], -.13, EYE[1]), lids=(EYE[0], -.13, EYE[1]), armL=(.118, -.004, .252), armR=(-.108, -.004, .252), legL=(.058, .004, .070), legR=(-.058, .004, .070))
SEAT = dict(fwd=.085)                              # sits forward, the round back needs room
SETTLE = dict(specks_body_mark=.0016, specks_head_mark=.0016)
SIZE = ((1.56, 1.38, 1.54), (1.56, 1.38, 1.54), 0)                             # body, head, lift of the head: about as big as a player on the phone
SIT = dict(lift=.1785, leg=[-1.30, .012, -.096], arm=[-.80, 0, .16])
STRIDE, LIFT = .8, .16

# bent like a real bean: tummy forward, head back and a little to one side
SPINE = [V(-.012, .036, .172), V(.006, -.002, .230), V(.016, -.016, .300), V(.006, .000, .376), V(-.022, .040, .456)]
RAD = [.148, .151, .127, .135, .136]
_w = worm(SPINE, RAD, 44)


def body(P):
    d = _w(P * [1 / 1.06, 1, 1])
    a = np.hypot(P[:, 0] - SCAR[0], (P[:, 2] - SCAR[2]) / 1.9)
    return d + .0070 * np.exp(-(a / .015) ** 2) * (P[:, 1] > 0)


SCAR = V(.004, .3, .212)                                  # where it hung in its pod
FACE = blush(body, [(.088, .404, .024, .015, .62)])
seam = lambda P: (P - NECK) @ unit(V(-.10, .12, 1))


def trunk():
    low = lambda P, n: smoothstep(.25, .06, P[:, 2])
    r_low = Q(np.linspace(0, 143, 22), [0, 24, 48, 70, 88, 102, 112, 121, 130, 143])
    r_top = Q(np.linspace(0, 141, 21), [0, 24, 46, 66, 84, 100, 110, 118, 130])
    a = globe(K, 'body', 'body', 'body', body, (0, .006, .190), r_low, Q(56, 20), 'bodyLow', low, up=(0, 0, -1), keep=lambda v: seam(v) < .004, tuck=lambda v: Q(.012, .022) * smoothstep(-.012, .004, seam(v)))
    b = globe(K, 'top', 'head', 'body', body, (-.004, .012, .420), r_top, Q(56, 22), 'blush', FACE, keep=lambda v: seam(v) > -.022, tuck=lambda v: .014 * smoothstep(-.013, -.034, seam(v)))
    rim = part(K, 'hilum_mark', 'body', 'hilumRim', *spot(body, SCAR, oval(.0138, .0310, (26, 14), power=2.3), lift=Q(.0020, .0028), rings=Q((.62, 1), (1,))))
    eye = part(K, 'hilum_light', 'body', 'hilum', *spot(body, SCAR, oval(.0108, .0276, (22, 12), power=2.3), lift=Q(.0028, .0040), rings=Q((.6, 1), (1,)), dome=.0016))
    slit = part(K, 'hilum_slit_light', 'body', 'hilumRim', *spot(body, SCAR, oval(.0014, .0150, (12, 8)), lift=Q(.0050, .0060)))
    return [a, b, rim, eye, slit]


def specks():
    """a few small freckles on the crown and the back"""
    o = {'body': [], 'head': []}
    g = np.random.default_rng(4)
    for x, y, z, s in ((-.060, .030, .60, .0095), (.030, .055, .61, .0070), (-.010, .110, .58, .0088), (.062, .100, .55, .0060), (-.085, .110, .53, .0070), (-.030, .160, .52, .0060), (.040, .165, .50, .0092), (-.100, .020, .57, .0058),
                       (.105, .060, .48, .0066), (-.125, .100, .46, .0086), (.150, .100, .240, .0076), (.120, .150, .160, .0090), (.075, .170, .235, .0058), (-.085, .180, .150, .0080), (-.150, .080, .215, .0064), (-.045, .180, .110, .0062), (.040, .170, .098, .0070)):
        hd = z > .40
        q = cast(body, (x, y, z), (-.004, .012, .420) if hd else (0, .006, .190))[0][0]
        n = Q(12, 6)
        t = np.arange(n) / n * math.tau
        rr = s * (1 + .10 * np.cos(2 * t + g.uniform(0, 6)))
        o['head' if hd else 'body'].append(spot(body, q, np.stack([np.cos(t) * rr * .86, np.sin(t) * rr * 1.12], 1), lift=Q(.0011, .0008), c=_behind(q), turn=g.uniform(-30, 30)))
    return [part(K, 'specks_' + k + '_mark', k, 'speck', *lump(m)) for k, m in o.items()]


def _behind(q):
    return q - unit(sdf.grad(body, q[None], .004))[0] * .05


def eyes(x, z, r, tall, h, big=.32, small=.15, shut=1.05):
    """big round glossy eyes, set low and wide apart: a warm glow along the bottom, one large and one small highlight that lie on the curve"""
    e, g, lid = [], [], []
    for s in (1, -1):
        p = _front(body, V(EYE[0] + x * s, -.4, z))
        q0, n0 = cast(body, p, _behind(p))
        B = basis(n0[0], (0, 0, 1))

        def disc(c, a, b, seg, rings, up):
            t = np.arange(seg) / seg * math.tau
            w = np.vstack([[c]] + [np.stack([c[0] + np.cos(t) * a * k, c[1] + np.sin(t) * b * k], 1) for k in rings])          # in eye radii
            q = sdf.march(body, q0[0] + (w * [r, r * tall]) @ B[:, :2].T + n0[0] * .06, np.repeat(-n0[:1], len(w), 0), .16)
            nn = unit(sdf.grad(body, q, .004))
            f = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
            for k in range(len(rings) - 1):
                i0, i1 = 1 + k * seg, 1 + (k + 1) * seg
                f += [u for i in range(seg) for j in ((i + 1) % seg,) for u in ((i0 + i, i1 + i, i1 + j), (i0 + i, i1 + j, i0 + j))]
            v = q + nn * (h * np.sqrt(np.maximum(1 - (w ** 2).sum(1), 0)) + up)[:, None]
            f = out(v, f, nn)
            return (v, f, normals(v, f)), w
        m, w = disc((0, 0), 1, 1, Q(30, 18), Q((.3, .55, .75, .9, 1), (.5, .84, 1)), -.0012)
        e.append((m, .85 * smoothstep(-.25, -.95, w[:, 1]) * smoothstep(1.05, .80, np.hypot(w[:, 0], w[:, 1]))))
        g.append(disc((-.30, .36), big, big * 1.12, Q(14, 8), (1,), .0004)[0])
        g.append(disc((.36, -.34), small, small, Q(10, 6), (1,), .0004)[0])
        u = np.linspace(-1, 1, 7)
        pts = np.array([_front(body, V(EYE[0] + (x + a * r * shut) * s, -.4, z - r * .1 - r * .55 * (1 - a * a))) for a in u])
        lid.append(_line(body, pts, .0032 * np.sqrt(np.maximum(1 - u ** 4, .02)), .0016))
    return [part(K, 'eyes', 'eyes', 'eye', *lump([a for a, _ in e]), 'eyeLow', np.concatenate([b for _, b in e])), part(K, 'eyes_light', 'eyes', 'glint', *lump(g)), part(K, 'lids_mark', 'lids', 'eye', *lump(lid))]


def face():
    x, z = EYE
    return eyes(*LOOK) + [mouth(K, body, [(x - .0120, .4100), (x - .006, .4070), (x, .4062), (x + .006, .4070), (x + .0120, .4100)], .0021)]


def limbs():
    S = V(*PIVOTS['armL'])
    A = unit(V(.76, -.20, -.62))
    arm = worm([S - A * .006, S + A * .034, S + A * .066, S + A * .086], [.0225, .0245, .0290, .0280], 12, .004)
    a = sculpt(K, 'armL', 'armL', 'limb', arm, S - .09, S + .14, (300, 88), h=.0030, slot2='bodyLow', mix=lambda P, n: .5 * smoothstep(.03, .10, (P - S) @ A), soft=.004)
    r = mirror(a, f'guest_{K}_armR', 'armR')
    r.v = r.v + (V(*PIVOTS['armR']) - S * [-1, 1, 1])
    hx = PIVOTS['legL'][0]
    foot = lambda P: smax(smin(sdf.ellipsoid(P, (hx + .003, -.024, .022), (.0385, .0540, .0300)), sdf.capsule(P, (hx, .004, .096), (hx + .001, -.002, .040), .0360, .0350), .022), .0015 - P[:, 2], .006)
    f = sculpt(K, 'legL', 'legL', 'limb', foot, (hx - .08, -.12, -.01), (hx + .08, .08, .15), (420, 110), h=.0030, slot2='bodyLow', mix=lambda P, n: .85 * smoothstep(.075, .010, P[:, 2]), soft=.004)
    return [a, r] + pair(f, 'legL', 'legR')


def scarf():
    a = np.radians(np.arange(0, 360, 30))
    c, w = [], []
    for t in a:
        z = NECK[2] - .013 * math.cos(t) + .004 * math.sin(2 * t)
        q, n = cast(body, V(.012 + math.sin(t) * .15, -math.cos(t) * .15, z), (.012, -.004, z))
        c.append(q[0] + n[0] * [1, 1, .3] * Q(.0085, .0110)); w.append(n[0] * [1, 1, .4])
    v, f, n, m = knit(c, w, .0285, .0165, ribs=2.4, depth=.0030, n=(44, 18), closed=True, seg=(20, 8), square=.80, flow=.9)
    o = [part(K, 'scarf', 'body', 'scarf', v, f, n, 'scarfDark', m)]
    for i, (deg, z1, L, turn) in enumerate(((40, .216, .021, .002), (146, .214, .020, -.006))):          # one end over the tummy, one behind
        t = math.radians(deg)
        d, side = V(math.sin(t), -math.cos(t), 0), V(math.cos(t), math.sin(t), 0)
        pts, nr = [], []
        for u, off in ((0, .004), (.28, .0140), (.62, .0120), (1, .0100)):
            q, n = cast(body, d * .15 + V(0, 0, NECK[2] - .002 + (z1 - NECK[2]) * u) + side * turn * u)
            pts.append(q[0] + n[0] * off); nr.append(n[0])
        v, f, n, m = knit(pts, nr, [.0195, .0235, .0250], .0088, ribs=1.6, depth=.0016, n=(20, 6), seg=(14, 6), square=.72, flow=.4, bands=((.66, .74), (.82, .90)) if not LIGHT[0] else ((.80, .90),))
        o.append(part(K, f'scarf_end{i}', 'body', 'scarf', v, f, n, 'scarfDark', m))
        al = unit(pts[-1] - pts[-2])
        o.append(part(K, f'scarf_fringe{i}', 'body', 'scarf', *fringe(pts[-1], al, unit(np.cross(al, nr[-1])), .0228, L, count=(6, 4), seg=(5, 3), rnd=i), 'scarfDark', None))
        o[-1].mix[:] = .35
    t = math.radians(38)                                                # the knot: one soft loop over the band
    q, n = cast(body, V(math.sin(t) * .15, -math.cos(t) * .15, NECK[2] - .010))
    v, f, n, m = knot(q[0] + n[0] * .0085, n[0], (0, 0, 1), w=.0185, r=(.0325, .0245), t=.0062, back=.002, turn=.05)
    o.append(part(K, 'scarf_knot', 'body', 'scarf', v, f, n, 'scarfDark', m))
    return o


PIECES = [trunk, specks, face, limbs, scarf]
