"""Fried-egg chef. The hat is an egg that slid onto the head: puffy white with crisp brown lace, a fat yolk, a pinch of pepper.
Clothes continue the breakfast: white double-breasted jacket with yolk buttons, frying-pan apron, yolk scarf and clogs; pepper freckles."""
from chef_body import *
from chef_face import *

K = 'egg'
PALETTE = dict(skin='#f7cda8', blush='#ff8478', white='#fffdf8', light='#ffffff', eyeShade='#d3ae9d', pupil='#2f1f1a', iris='#a5622c', lash='#7a4527', lip='#9c4a3c', freckle='#b9764e',
               hair='#a8643a', hairTip='#d59152', hat='#fffaf0', hatRim='#c98445', yolk='#ffb52b', yolkDeep='#f58a1c', pepper='#54403a', brow='#8a4f2d',
               outfit='#fffaf0', apron='#5b6675', apronDark='#454e5c', accent='#ffab2e', button='#ffb52b', trim='#efe0c8', sock='#fffaf0', shoe='#ffb52b', sole='#fffaf0')

EYE = Eye(tilt=0.07, up=0.054, dn=0.045, gaze=(0.018, 0.005), flick_up=0.05)


def face():
    p, f = head_part(EYE, K)
    m = face_line('mouth_' + K, 'mouth', K, 'lip', f, [(-.019, .4775), (-.009, .4715), (.006, .4705), (.021, .4800)], [.0011, .0020, .0021, .0011])
    out = [p, m] + eye_parts(EYE, K, f)
    fr = []
    for x, z, r in ((-.150, .505, .0040), (-.172, .497, .0034), (-.158, .488, .0032), (.150, .505, .0036), (.171, .499, .0040), (.160, .488, .0031), (-.022, .5215, .0028), (.021, .5225, .0028)):
        fr.append(face_disc('x', 'acc', K, 'freckle', f, (x, z), lambda d, r=r: np.full(len(d), r), (0, 1), 10, .0007))
    fr = merge('acc_%s_freckles' % K, fr)
    return out + [fr]


# ------------------------------------------------------------------ hair: toast-brown, tousled, tips flick out
def hair():
    L = []
    # fringe swept from a parting on the chef's right
    for p0, p1, z, w in ((-14, -34, .612, .044), (-30, -50, .580, .042), (-4, 8, .618, .044), (10, 26, .610, .045), (28, 47, .585, .043)):
        L.append(([(p0, .80, .012), (p0 * .9 + p1 * .1, .73, .016), ((p0 + p1) / 2, .675, .021), (p0 * .1 + p1 * .9, z + .024, .021), (p1, z, .017)],
                  [.040, w, w, w * .82, w * .52], [.012, .018, .022, .021, .014]))
    # sides: hug the cheek, then flip out
    for s in (1, -1):
        for a0, a1, z, o in ((60, 62, .478, .040), (82, 86, .462, .048), (106, 108, .455, .050)):
            L.append(([(s * a0, .80, .014), (s * a0, .70, .020), (s * a0, .585, .026), (s * a1, z + .045, .024), (s * (a1 + 5), z, o)],
                      [.044, .052, .050, .042, .024], [.012, .019, .024, .022, .014], dict(seg=10, spread=165)))
    # back: three layers of one big flip
    for a, z, o in ((130, .448, .050), (152, .440, .050), (174, .436, .050), (-163, .440, .050), (-141, .446, .050)):
        L.append(([(a, .80, .014), (a, .70, .020), (a, .57, .024), (a, z + .045, .022), (a + 3, z, o)], [.046, .056, .054, .045, .026], [.012, .019, .024, .022, .014], dict(spread=150)))
    tint = lambda t, v: 0.95 * smoothstep(0.62, 1.0, t)
    return [cap_part('hair_%s_cap' % K, K, 0.462), hair_locks('hair_' + K, K, L, rows=10, seg=8, tint=tint)]


# ------------------------------------------------------------------ hat
O = V(0.0, 0.030, 0.700)
R = frame_tilt(7, -6)


def lace(a):
    """the white's edge: how far it spreads and how low it hangs at angle a (0 = front)"""
    r = 0.402 + .034 * math.cos(2 * a + 2.3) + .026 * math.cos(3 * a + .4) + .014 * math.cos(5 * a + 1.1)
    z = -.026 + .020 * math.cos(3 * a + 2.2) + .017 * math.cos(5 * a + .3) + .008 * math.cos(7 * a)
    front = math.exp(-(math.atan2(math.sin(a), math.cos(a)) / .75) ** 2)
    return r * (1 - front) + front * min(r, .358), z * (1 - front) + front * max(z, .012)


def white_profile(a):
    r, z = lace(a)
    m = (r - .312) * .5
    pts = [(0, .214), (.10, .206), (.190, .172), (.256, .116), (.296, .058), (.312 + m * .8, .022 + z * .45), (r - .012, z + .013), (r, z), (r - .010, z - .014),
           (.312 + m * .7, -.004 + z * .45), (.300, .020), (.292, .045)]
    return curve(pts, [0, .10, .20, .30, .40, .48, .555, .62, .672, .705, .735, .765, .80, .87, .94, 1])


def white(P):
    q = sdf.to_local(P, O, R)
    r = np.hypot(q[:, 0], q[:, 1])
    c = np.array([(0, .214), (.10, .206), (.190, .172), (.256, .116), (.296, .058), (.330, .010), (.300, -.02), (0, -.02)])
    return sdf.poly2d(np.stack([r, q[:, 2]], 1), curve(np.vstack([c, c[:1]]), 60)[:-1])


YC = V(0.018, -0.082, 0.180)          # yolk centre, hat axes
YR = frame_tilt(-16, 4)               # it leans forward, towards the player


def hat():
    v, f, n, (a, row) = revolve(white_profile, 56, O, R)
    q = sdf.to_local(v, O, R)
    r = np.hypot(q[:, 0], q[:, 1])
    edge = np.array([lace(x)[0] for x in a])
    fry = 0.62 + 0.38 * np.cos(4 * a + .8) * np.cos(7 * a + 2.0)
    m = smoothstep(.046, .000, edge - r) * np.clip(fry, .15, 1) * .92
    m = np.where(row > 9, m * .75, m)
    out = [Part('hat_' + K, 'head', 'hat', K, 'hat', v, f, n, 'hatRim', m)]
    # yolk: sits in the white with a soft skirt, slightly heavier at the front
    yo = O + R @ YC
    Ry = R @ YR

    def yprof(a):
        k = 1 + .025 * math.cos(a) + .015 * math.cos(2 * a + .8)
        c = curve([(0, .098), (.050, .092), (.094, .068), (.124, .030), (.132, .000), (.128, -.026), (.112, -.050)], 11)
        return c * [k, 1]
    v, f, n, (a, row) = revolve(yprof, 36, yo, Ry)
    y = sdf.to_local(v, yo, Ry)
    out.append(Part('hat_%s_yolk' % K, 'head', 'hat', K, 'yolk', v, f, n, 'yolkDeep', smoothstep(.060, -.020, y[:, 2]) * .85))
    # one painted shine, the same idea as the eyes
    yolk = lambda P: sdf.ellipsoid(P, yo - Ry[:, 2] * .004, (.131, .131, .102), Ry)
    d = Ry @ unit(V(-.52, -.44, .72))
    v, f, n, _ = applique(yolk, yo + d * .4, -d, rounded([(-.022, -.007), (.020, -.013), (.027, .001), (.012, .011), (-.018, .010)], .012), .0016, (0,), 20, edge=.002, sink=.001)
    out.append(Part('hat_%s_shine' % K, 'head', 'hat', K, 'light', v, f, n))
    # pepper
    pep = []
    for x, y_, s in ((-.150, -.180, .0080), (-.176, -.140, .0062), (-.125, -.205, .0056), (.175, -.120, .0070), (.196, -.150, .0055), (.120, .110, .0075), (.150, .135, .0056), (-.110, .150, .0070), (-.060, .185, .0055), (-.200, .020, .0060)):
        c, nn = on_surface(white, O + R @ V(x, y_, .5), -R[:, 2])
        pep.append(Part('x', 'head', 'hat', K, 'pepper', *ball(c, (s, s * .8, s * .55), 7, 4, basis(nn))))
    out.append(merge('hat_%s_pepper' % K, pep))
    return out


# ------------------------------------------------------------------ clothes
WAIST = 0.232
coat = lambda P: torso(P, 0.0, 0.0, 0.004 + 0.020 * smoothstep(WAIST, 0.10, P[:, 2]))
over = lambda P: coat(P) - 0.0075
APRON = rounded([(-.128, .046), (.128, .046), (.136, -.098), (.090, -.122), (-.090, -.122), (-.136, -.098)], .040, 7)
FLAP = rounded([(-.050, .075), (.046, .075), (.052, -.075), (-.056, -.075)], .012)
WHITE_PATCH = np.array([(math.cos(t) * (.031 + .005 * math.cos(3 * t + .5) + .003 * math.cos(5 * t)), math.sin(t) * (.026 + .004 * math.cos(3 * t + .5) + .002 * math.cos(5 * t))) for t in np.linspace(0, math.tau, 40, endpoint=False)])


def outfit():
    out = [skirt_mesh('outfit_%s_coat' % K, K, 'outfit', coat, [.392, .372, .345, .310, .270, .232, .195, .160, .130, .108], 36, 'trim', lambda v, row: .55 * smoothstep(8, 10, row))]
    v, f, n, _ = applique(coat, (-.006, -1, .300), (0, 1, 0), FLAP, .0055, (0, .9), 28)
    out.append(Part('outfit_%s_flap' % K, 'body', 'outfit', K, 'outfit', v, f, n, 'trim'))
    fl = lambda P: coat(P) - .0055
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(fl, (x - .006, -1, z), (0, 1, 0), .0125, .0095, 12, 5)) for z in (.318, .272) for x in (.030, -.034)]
    out.append(merge('outfit_%s_buttons' % K, bt))
    # frying-pan apron, waist tied, with an egg for a pocket
    v, f, n, _ = applique(coat, (0, -1, .186), (0, 1, 0), APRON, .008, (0, .45, .85), 40)
    out.append(Part('outfit_%s_apron' % K, 'body', 'outfit', K, 'apron', v, f, n, 'apronDark'))
    out.append(belt('outfit_%s_belt' % K, K, 'apronDark', coat, WAIST, .010, .0075))
    out.append(bow('outfit_%s_bow' % K, K, 'apronDark', coat, WAIST, 1.0, 380))
    ap = lambda P: coat(P) - .008
    v, f, n, _ = applique(ap, (0, -1, .165), (0, 1, 0), WHITE_PATCH, .005, (0, .8), 28)
    out.append(Part('outfit_%s_patch' % K, 'body', 'outfit', K, 'outfit', v, f, n))
    c, nn = on_surface(lambda P: ap(P) - .005, (.003, -1, .166), (0, 1, 0))
    out.append(Part('outfit_%s_patchyolk' % K, 'body', 'outfit', K, 'button', *ball(c, (.0125, .0125, .0095), 14, 6, basis(nn))))
    # yolk scarf
    def sprof(a):
        g = math.cos(a * 4 + .6)
        return curve([(.078, .398), (.104, .396), (.122 + .002 * g, .382), (.124 + .002 * g, .364), (.108, .352), (.090, .352)], 7)
    v, f, n, _ = revolve(sprof, 32, squash=.90)
    out.append(Part('outfit_%s_scarf' % K, 'body', 'outfit', K, 'accent', v, f, n, 'yolkDeep'))
    k = V(.0, -.118, .362)
    knot = lambda P: sdf.union([sdf.ellipsoid(P, k, (.020, .014, .016)),
                                sdf.ellipsoid(P, k + V(.030, -.004, -.024), (.017, .0095, .033), sdf.rot((0, 1, 0), -.75)),
                                sdf.ellipsoid(P, k + V(-.022, -.005, -.030), (.017, .0095, .034), sdf.rot((0, 1, 0), .5))], .006)
    out.append(sculpt('outfit_%s_knot' % K, 'body', 'outfit', K, 'accent', knot, k - .08, k + .08, 340, h=.0025, cut=lambda P: coat(P) < -.004, slot2='yolkDeep',
                      mix=lambda P, n: .5 * smoothstep(.0, -.05, P[:, 2] - k[2])))
    clog = boot(HIP)
    return out + tee(K, 'outfit', 'trim', .88) + feet(K, mix=lambda P, n: smoothstep(.018, .013, P[:, 2]))


PIECES = [face, hair, hat, outfit]
for _p in PIECES:
    _p.whole_module = True
