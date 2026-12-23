"""Chili chef, a boy who thinks he is the hot one. Hat = one whole chili lying over the head: stem and green crown above the brow, the hot end sweeping back and curling up;
dark spiky hair scorched red at the tips; charcoal tee with a chili badge, canvas half apron, rolled-up jeans, red shoes."""
from chef_body import *
from chef_face import *

K = 'chili'
PALETTE = dict(skin='#eebb91', blush='#f0785f', white='#fffdf8', light='#ffffff', eyeShade='#c9a08c', pupil='#2c211f', iris='#7c4a33', lash='#4a2c24', lip='#8f4236', brow='#3b2a28',
               hair='#463231', hairTip='#e0843c', hat='#c5362a', hatRim='#e8703f', leaf='#6f9a4c', leafDark='#4e7a38',
               outfit='#4a525c', trim='#f0e2c8', apron='#eadcc0', apronDark='#cbb48c', accent='#c5362a', pants='#64809b', pantsDark='#93abc0', shoe='#c5362a', sole='#fbf3e4')

# scowl: the lid presses down towards the nose
EYE = Eye(x=.107, w=.050, up=.052, dn=.043, nu=2.7, nd=2.3, tilt=.06, lid=.0235, lid_tilt=.34, lid_arch=0, iris=.0265, iris_h=1.26, gaze=(.013, -.002), lash_w=.0040, flick=.007, flick_up=.30, hl=((-.34, .20, .17),))


def face():
    p, f = head_part(EYE, K)
    m = face_line('mouth_' + K, 'mouth', K, 'lip', f, [(-.018, .4690), (-.008, .4745), (.006, .4750), (.020, .4715)], [.0011, .0021, .0021, .0011])
    b = brow(K, f, [(.044, .6000), (.072, .6170), (.106, .6330), (.146, .6330)], [.0066, .0094, .0088, .0030])
    return [p, m, b] + eye_parts(EYE, K, f)


# ------------------------------------------------------------------ hair: short and spiky, scorched at the tips
def hair():
    D = dict
    S = lambda p0, p1, z, w, lay, lift, s0=.835, over=0, h=.024: D(path=[(p0, s0), (p0 * .6 + p1 * .4, .745), (p0 * .2 + p1 * .8, z + .075), (p1, z)], w=w, h=h, lay=lay, lift=lift, shape='spike', over=over)
    # back: three close to the neck, four thick ones of different size standing off over them
    L = [S(180, 174, .466, .096, 0, .034), S(200, 224, .484, .092, 1, .036), S(160, 134, .488, .092, 1, .034),
         S(224, 256, .548, .080, 3, .036), S(136, 104, .552, .078, 3, .038), S(194, 206, .566, .082, 5, .044), S(168, 158, .552, .072, 4, .038)]
    # over the ears, pointing back; sideburns
    L += [D(path=[(58, .83), (70, .765), (81, .70), (97, .604)], w=.072, h=.023, lay=4, lift=.012, shape='spike'), D(path=[(-58, .83), (-70, .765), (-82, .70), (-100, .596)], w=.072, h=.023, lay=4, lift=.012, shape='spike'),
          D(path=[(46, .81), (55, .74), (60, .67), (60, .566)], w=.048, h=.018, lay=2, shape='spike'), D(path=[(-46, .81), (-55, .74), (-60, .67), (-60, .560)], w=.048, h=.018, lay=2, shape='spike')]
    # brow: big and small tufts thrown to his right, like a flame in a draught
    L += [D(path=[(36, .825), (42, .765), (46, .71), (52, .622)], w=.050, h=.020, lay=4, lift=.014, shape='spike'), D(path=[(-34, .825), (-36, .770), (-44, .710), (-58, .618)], w=.054, h=.021, lay=4, lift=.016, shape='spike', over=-.3),
          D(path=[(26, .83), (28, .775), (27, .720), (22, .640)], w=.046, h=.020, lay=5, lift=.012, shape='spike', over=-.3), D(path=[(-10, .83), (-12, .775), (-20, .715), (-35, .630)], w=.058, h=.023, lay=5, lift=.020, shape='spike', over=-.3),
          D(path=[(12, .835), (12, .780), (6, .720), (-7, .627)], w=.056, h=.024, lay=6, lift=.018, shape='spike', over=-.3)]
    coat = [(-68, .60), (-58, .62), (-46, .69), (0, .735), (46, .69), (58, .62), (68, .60), (78, .625), (96, .62), (108, .57), (124, .515), (180, .50), (236, .515), (252, .57), (264, .62), (282, .625)]
    # without a hat the crown is a flame: every tongue sweeps up and back
    top = [D(path=[(-30, .765), (-34, .815), (-60, .846), (200, .835)], w=.050, h=.030, lay=0, lift=.070, shape='spike'), D(path=[(34, .765), (40, .815), (70, .846), (165, .835)], w=.048, h=.030, lay=0, lift=.064, shape='spike'),
           D(path=[(2, .755), (2, .805), (4, .846), (182, .820)], w=.060, h=.034, lay=2, lift=.092, shape='spike'), D(path=[(-92, .78), (-110, .825), (-150, .835), (-165, .79)], w=.046, h=.026, lay=0, lift=.055, shape='spike'),
           D(path=[(92, .78), (110, .825), (150, .835), (165, .79)], w=.046, h=.026, lay=0, lift=.055, shape='spike')]
    return [hair_coat('hair_%s_coat' % K, K, coat), locks('hair_' + K, K, L, tint=(.66, 1, .95)), locks('hairtop_' + K, K, top, 'hairtop', (.60, 1, .95), False)]


# ------------------------------------------------------------------ hat: a whole chili lying over the head
TAIL = [(0, .02, .790, .232), (.010, .150, .815, .190), (.045, .285, .825, .135), (.100, .395, .845, .090), (.158, .455, .905, .057), (.192, .462, .985, .032), (.186, .440, 1.055, .012)]


def body_of_chili(P):
    a = np.array(TAIL)
    c = np.stack([sdf.bezier(np.stack([a[:, i], a[:, i] * 0], 1), 19)[:, 0] for i in range(4)], 1)
    d = np.full(len(P), 9.0)
    for p, q in zip(c[:-1], c[1:]):
        d = np.minimum(d, sdf.capsule(P, p[:3], q[:3], p[3], q[3]))
    dome = skull(P) - .043
    # three soft shoulders round the stem, the way peppers grow
    x, y = P[:, 0], P[:, 1] - STEM[1]
    a = np.arctan2(x, -y)
    r = np.hypot(x, y)
    dome = dome + .010 * np.cos(3 * a + .5) * smoothstep(.02, .10, r) * smoothstep(.26, .15, r) * smoothstep(.80, .86, P[:, 2]) + .020 * np.exp(-(r / .045) ** 2) * (P[:, 2] > .8)
    return smin(dome, d, .05)


STEM = V(-.030, -.085, 0)
BRIM = lambda P: hatline(P) - .026 - P[:, 2]


def chili(P):
    return smax(body_of_chili(P), BRIM(P), .008)


def hat():
    f = lambda P: hat_inside(chili(P), P)
    out = [sculpt('hat_' + K, 'head', 'hat', K, 'hat', f, (-.36, -.34, .56), (.36, .62, 1.12), 1500, h=.0045, cut=hat_hidden, soft=.0015, slot2='hatRim',
                  weight=lambda P: .45 + .3 * smoothstep(.36, .46, P[:, 1]), mix=lambda P, n: .85 * smoothstep(.86, 1.05, P[:, 2] + .25 * np.maximum(P[:, 1] - .25, 0)) * smoothstep(.30, .40, P[:, 1]))]
    # rolled rim
    a = np.arange(40) / 40 * math.tau
    d = np.stack([np.sin(a), -np.cos(a), a * 0], 1)
    r = np.full(40, .30)
    for _ in range(4):                                                      # where the brim plane meets the hat
        o = d * [1, 1, 0] * r[:, None]
        z = .722 - .13 * (o[:, 1] + .25) - .015
        p = sdf.march(body_of_chili, d * .62 + np.stack([a * 0, a * 0, z], 1), -d, .6)
        r = np.hypot(p[:, 0], p[:, 1])
    g = unit(sdf.grad(body_of_chili, p, .003) * [1, 1, .3])
    v, fa, nn = sweep(p - g * .004, g, .0150, .0150, 7, closed=True)
    out.append(Part('hat_%s_rim' % K, 'head', 'hat', K, 'hatRim', v, fa, nn))
    # green crown: five uneven sepals draped over the shoulders
    c, n = on_surface(chili, (STEM[0], STEM[1], 1.2), (0, 0, -1))
    a = np.linspace(0, math.tau, 102, endpoint=False)
    leaf = lambda a: .058 + .026 * np.abs(np.cos(2.5 * (a - .35))) ** 1.3 + .008 * np.cos(2 * a + .8)
    star = np.stack([np.cos(a), np.sin(a)], 1) * leaf(a)[:, None]
    v, fa, nn, m = applique(chili, (STEM[0], STEM[1], 1.2), (0, 0, -1), star[::3], .0120, (0, .45, .8), 34, edge=.008, up=(0, 1, 0))
    out.append(Part('hat_%s_crown' % K, 'head', 'hat', K, 'leaf', v, fa, nn, 'leafDark', .75 * smoothstep(.35, 1, m)))
    P0 = c + V(0, 0, .002)
    st = [P0, P0 + V(-.004, -.012, .034), P0 + V(-.018, -.036, .070), P0 + V(-.046, -.066, .092)]
    pts = curve(np.array(st), np.linspace(0, 1, 6))
    v, fa, nn = sweep(pts, [(1, 0, 0)] * 6, np.array([.034, .0230, .0180, .0170, .0180, .0205]), np.array([.034, .0230, .0180, .0170, .0180, .0205]), 9, cap=.35)
    out.append(Part('hat_%s_stem' % K, 'head', 'hat', K, 'leafDark', v, fa, nn))
    # one painted shine along the shoulder
    v, fa, nn, _ = applique(chili, (-.150, -.40, .845), (0, 1, 0), rounded([(-.040, -.030), (-.026, -.034), (.012, .010), (.034, .022), (.030, .036), (.004, .030), (-.026, .002)], .007, 3), .0022, (0, .6), 14, edge=.0022, sink=.001)
    out.append(Part('hat_%s_shine' % K, 'head', 'hat', K, 'light', v, fa, nn))
    return out


# ------------------------------------------------------------------ clothes
WAIST = .222
shirt = lambda P: torso(P, 0.0, 0.0, .002)
seat = lambda P: torso(P, 0.0, 0.0, .000)
APRON = rounded([(-.112, .040), (.112, .040), (.120, -.052), (-.120, -.052)], .022, 5)
POCKET = rounded([(-.040, .024), (.040, .024), (.037, -.022), (-.037, -.022)], .010, 3)


def outfit():
    out = [shirt_mesh('outfit_%s_shirt' % K, K, 'outfit', shirt, WAIST - .02, .392, 26, 6)]
    out += trousers(K, seat, WAIST)
    # ringer collar
    v, f, n = ring((0, 0, .384), np.eye(3), .096, .0125, 26, 7, flat=.95, squash=.90)
    out.append(Part('outfit_%s_collar' % K, 'body', 'outfit', K, 'trim', v, f, n))
    # chest badge: a small chili
    body = [(-.038, .012), (-.030, .021), (-.016, .020), (.006, .008), (.026, .004), (.042, .012), (.034, -.006), (.012, -.016), (-.014, -.014), (-.032, -.004)]
    v, f, n, _ = applique(shirt, (.004, -1, .296), (0, 1, 0), rounded(body, .006, 3), .0045, (0, .6), 26, edge=.004)
    out.append(Part('outfit_%s_badge' % K, 'body', 'outfit', K, 'accent', v, f, n))
    v, f, n, _ = applique(lambda P: shirt(P) - .002, (-.031, -1, .312), (0, 1, 0), rounded([(-.014, -.004), (-.010, .008), (-.013, .019), (-.005, .019), (.002, .009), (.012, .004), (.006, -.007), (-.004, -.010)], .003, 2), .0055, (0, .6), 14, edge=.004)
    out.append(Part('outfit_%s_badgeleaf' % K, 'body', 'outfit', K, 'leaf', v, f, n))
    # canvas half apron
    v, f, n, _ = applique(seat, (0, -1, .182), (0, 1, 0), APRON, .0062, (0, .4, .75), 34, wrap=.15)
    out.append(Part('outfit_%s_apron' % K, 'body', 'outfit', K, 'apron', v, f, n, 'apronDark'))
    v, f, n, _ = applique(lambda P: seat(P) - .0062, (.040, -1, .172), (0, 1, 0), POCKET, .0045, (0, .8), 16)
    out.append(Part('outfit_%s_pocket' % K, 'body', 'outfit', K, 'apronDark', v, f, n))
    out.append(belt('outfit_%s_belt' % K, K, 'apronDark', shirt, WAIST, .0115, .0110))
    out.append(bow('outfit_%s_bow' % K, K, 'apronDark', shirt, WAIST, .95, 300))
    return out + tee(K, 'outfit', 'trim', .78)


PIECES = [face, hair, hat, outfit]
for _p in PIECES:
    _p.whole_module = True
