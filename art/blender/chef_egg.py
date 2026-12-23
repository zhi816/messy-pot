"""Fried-egg chef. The hat is an egg that slid onto the head: puffy white with crisp brown lace, a fat yolk, a pinch of pepper.
Clothes continue the breakfast: white double-breasted jacket with yolk buttons, frying-pan apron, yolk scarf and clogs; pepper freckles."""
from chef_body import *
from chef_face import *

K = 'egg'
PALETTE = dict(skin='#f7cda8', blush='#ff8478', white='#fffdf8', light='#ffffff', eyeShade='#d3ae9d', pupil='#2f1f1a', iris='#a5622c', lash='#7a4527', lip='#9c4a3c', freckle='#b9764e',
               hair='#a8643a', hairTip='#d59152', hat='#fffaf0', hatRim='#b0630f', yolk='#ffb52b', yolkDeep='#f58a1c', pepper='#54403a', brow='#8a4f2d',
               outfit='#fffaf0', apron='#5b6675', apronDark='#454e5c', accent='#ffab2e', button='#ffb52b', trim='#efe0c8', sock='#fffaf0', shoe='#ffb52b', sole='#fffaf0')

# wide awake, but tall and square-cut rather than round, with a cheeky side glance
EYE = Eye(x=.104, w=.0445, up=.054, dn=.049, nu=2.9, nd=2.5, peak=.05, lid=.0400, lid_tilt=.10, lid_arch=7.0, tilt=.03, iris=.0280, iris_h=1.28, gaze=(.0125, -.001), lash_w=.0040, flick=.006, flick_up=.10, hl=((-.36, .34, .18),))


def face():
    p, f = head_part(EYE, K)
    m = face_line('mouth_' + K, 'mouth', K, 'lip', f, [(-.019, .4775), (-.009, .4715), (.006, .4705), (.021, .4800)], [.0011, .0020, .0021, .0011])
    b = merge('brow_' + K, [brow('x', f, [(.066, .6310), (.104, .6440), (.142, .6310)], [.0058, .0084, .0032], sides=(1,)),          # one eyebrow up
                            brow('x', f, [(.066, .6240), (.104, .6310), (.142, .6190)], [.0058, .0084, .0032], sides=(-1,))])
    b.var = K
    out = [p, m, b] + eye_parts(EYE, K, f)
    fr = []
    for x, z, r in ((-.150, .505, .0040), (-.172, .497, .0034), (-.158, .488, .0032), (.150, .505, .0036), (.171, .499, .0040), (.160, .488, .0031)):
        fr.append(face_disc('x', 'acc', K, 'freckle', f, (x, z), lambda d, r=r: np.full(len(d), r), (0, 1), 10, .0007))
    fr = merge('acc_%s_freckles' % K, fr)
    fr.v = on_mesh(p, fr.v, .0008)
    return out + [fr]


# ------------------------------------------------------------------ hair: toast-brown, short, ears showing, slept on one side
def hair():
    D = dict
    L = [D(path=[(170, .845), (172, .75), (176, .62), (186, .458)], w=[.030, .078, .090, .072, .026], h=[.007, .017, .025, .021, .012], o=[.010, .013, .018, .020], cut=(.25, .30)),
         D(path=[(200, .845), (214, .75), (220, .62), (230, .472)], w=[.030, .072, .082, .064, .024], h=[.007, .017, .024, .020, .012], o=[.010, .014, .020, .024], over=.3),
         D(path=[(140, .845), (130, .75), (131, .63), (142, .470)], w=[.030, .072, .082, .064, .024], h=[.007, .017, .024, .020, .012], o=[.010, .014, .020, .024], over=.3),
         D(path=[(228, .84), (252, .755), (260, .67), (263, .560)], w=[.028, .064, .070, .052, .020], h=[.007, .016, .022, .018, .011], o=[.010, .013, .019, .021], over=.3),
         D(path=[(112, .84), (97, .755), (94, .68), (102, .575)], w=[.028, .062, .066, .050, .020], h=[.007, .016, .022, .018, .011], o=[.010, .013, .019, .021], over=.2),
         D(path=[(304, .84), (290, .77), (287, .70), (296, .608)], w=[.026, .054, .058, .044, .018], h=[.007, .016, .021, .017, .010], o=[.010, .014, .019, .018]),
         D(path=[(56, .83), (66, .77), (71, .70), (80, .600)], w=[.026, .054, .058, .044, .018], h=[.007, .016, .021, .017, .010], o=[.010, .014, .019, .018]),
         D(path=[(-42, .82), (-55, .755), (-61, .68), (-59, .572)], w=[.022, .042, .042, .032, .013], h=[.007, .014, .018, .015, .009], o=[.010, .013, .015, .012]),
         # fringe: thick tufts all thrown over to one side, big, small, big
         D(path=[(24, .810), (32, .755), (41, .705), (56, .632)], w=[.022, .044, .050, .038, .015], h=[.008, .017, .022, .019, .011], o=[.012, .015, .019, .022], over=.35),
         D(path=[(-68, .800), (-57, .748), (-47, .705), (-28, .645)], w=[.024, .046, .050, .038, .015], h=[.008, .017, .022, .019, .011], o=[.012, .015, .019, .022], over=.35),
         D(path=[(-44, .815), (-32, .765), (-18, .715), (7, .650)], w=[.024, .050, .056, .042, .017], h=[.008, .018, .025, .021, .012], o=[.012, .016, .022, .026], over=.35),
         D(path=[(-12, .825), (0, .770), (15, .715), (38, .660)], w=[.024, .052, .058, .044, .017], h=[.008, .019, .027, .023, .013], o=[.012, .017, .027, .034], over=.40)]
    coat = [(-50, .66, .72), (0, .72, .72), (45, .66, .60), (70, .62, .625), (104, .60, .50), (140, .50, .49), (180, .50, .49), (220, .50, .50), (256, .60, .625), (290, .62, .60)]
    top = [D(path=[(160, .825), (120, .846), (40, .838), (22, .795)], w=[.026, .036, .036, .026, .010], h=[.012, .024, .026, .020, .010], o=[.014, .036, .060, .064], free=1),
           D(path=[(200, .820), (225, .845), (300, .840), (322, .80)], w=[.022, .030, .030, .021, .008], h=[.010, .020, .022, .017, .008], o=[.012, .028, .050, .060], free=1)]
    tint = lambda t: .95 * smoothstep(.45, 1.0, t)
    return [undercoat('hair_%s_coat' % K, K, coat), clumps('hair_' + K, K, L, tint=tint), clumps('hairtop_' + K, K, top, 'hairtop', tint=tint)]


# ------------------------------------------------------------------ hat
O = V(0.0, 0.030, 0.700)
R = frame_tilt(7, -6)


def lace(a):
    """the white's edge: how far it spreads and how low it hangs at angle a (0 = front)"""
    r = 0.386 + .026 * math.cos(2 * a + 2.3) + .022 * math.cos(3 * a + .4) + .009 * math.cos(5 * a + 1.1)
    z = -.018 + .018 * math.cos(3 * a + 2.2) + .010 * math.cos(5 * a + .3) + .003 * math.cos(7 * a)
    front = math.exp(-(math.atan2(math.sin(a), math.cos(a)) / .75) ** 2)
    return r * (1 - front) + front * min(r, .358), z * (1 - front) + front * max(z, .012)


def white_profile(a):
    r, z = lace(a)
    m = (r - .312) * .5
    pts = [(0, .214), (.10, .206), (.190, .172), (.256, .116), (.296, .058), (.312 + m * .8, .022 + z * .45), (r - .015, z + .016), (r, z), (r - .013, z - .018),
           (.312 + m * .7, -.004 + z * .45), (.300, .020), (.238, .060)]
    return curve(pts, [0, .11, .22, .32, .41, .475, .53, .58, .625, .665, .70, .73, .76, .80, .88, 1])


def white(P):
    q = sdf.to_local(P, O, R)
    r = np.hypot(q[:, 0], q[:, 1])
    c = np.array([(0, .214), (.10, .206), (.190, .172), (.256, .116), (.296, .058), (.330, .010), (.300, -.02), (0, -.02)])
    return sdf.poly2d(np.stack([r, q[:, 2]], 1), curve(np.vstack([c, c[:1]]), 60)[:-1])


YC = V(0.018, -0.082, 0.180)          # yolk centre, hat axes
YR = frame_tilt(-16, 4)               # it leans forward, towards the player


YOLK = [(0, .098), (.050, .092), (.094, .068), (.124, .030), (.132, .000), (.128, -.026), (.112, -.050)]


def hat():
    v, f, n, (a, row) = revolve(white_profile, 58, O, R)
    q = sdf.to_local(v, O, R)
    r = np.hypot(q[:, 0], q[:, 1])
    edge = np.array([lace(x)[0] for x in a])
    fry = np.clip(0.62 + 0.45 * np.cos(4 * a + .8) * np.cos(7 * a + 2.0) + .20 * np.cos(11 * a), .25, 1)      # crisper in places
    m = smoothstep(.022 + .052 * fry, .000, edge - r) * (.74 + .26 * fry)
    m = np.where(row > 10, np.maximum(m * .8, .10), m)
    out = [Part('hat_' + K, 'head', 'hat', K, 'hat', v, f, n, 'hatRim', m)]
    # yolk: sits in the white with a soft skirt, slightly heavier at the front
    yo = O + R @ YC
    Ry = R @ YR

    def yprof(a):
        k = 1 + .025 * math.cos(a) + .015 * math.cos(2 * a + .8)
        return curve(YOLK, 9) * [k, 1]
    v, f, n, (a, row) = revolve(yprof, 32, yo, Ry)
    y = sdf.to_local(v, yo, Ry)
    out.append(Part('hat_%s_yolk' % K, 'head', 'hat', K, 'yolk', v, f, n, 'yolkDeep', smoothstep(.060, -.020, y[:, 2]) * .85))
    # one painted shine, the same idea as the eyes
    yolk = revolved(YOLK, yo, Ry, (0, -.05))
    d = Ry @ unit(V(-.52, -.44, .72))
    v, f, n, _ = applique(yolk, yo + d * .4, -d, rounded([(-.026, -.008), (.022, -.016), (.031, .000), (.014, .013), (-.020, .013)], .013, 3), .0026, (0, .6), 12, edge=.0026, sink=.001)
    out.append(Part('hat_%s_shine' % K, 'head', 'hat', K, 'light', v, f, n))
    # pepper
    pep = []
    for x, y_, s in ((-.150, -.180, .0080), (-.176, -.140, .0062), (-.125, -.205, .0056), (.175, -.120, .0070), (.196, -.150, .0055), (.120, .110, .0075), (.150, .135, .0056), (-.110, .150, .0070), (-.060, .185, .0055), (-.200, .020, .0060)):
        c, nn = on_surface(white, O + R @ V(x, y_, .5), -R[:, 2])
        pep.append(Part('x', 'head', 'hat', K, 'pepper', *revolve(lambda a: [(0, s * .55), (s * .75, s * .38), (s, -.001)], 7, c, basis(nn), squash=.8)[:3]))
    out.append(merge('hat_%s_pepper' % K, pep))
    return out


# ------------------------------------------------------------------ clothes
WAIST = 0.232
coat = lambda P: torso(P, 0.0, 0.0, 0.004 + 0.020 * smoothstep(WAIST, 0.10, P[:, 2]))
over = lambda P: coat(P) - 0.0075
APRON = rounded([(-.165, .046), (.165, .046), (.172, -.036), (.152, -.071), (-.152, -.071), (-.172, -.036)], .034, 7)      # arc length around the body, height
FLAP = rounded([(-.050, .075), (.046, .075), (.052, -.075), (-.056, -.075)], .012, 3)
WHITE_PATCH = np.array([(math.cos(t) * (.031 + .005 * math.cos(3 * t + .5) + .003 * math.cos(5 * t)), math.sin(t) * (.026 + .004 * math.cos(3 * t + .5) + .002 * math.cos(5 * t))) for t in np.linspace(0, math.tau, 26, endpoint=False)])


def outfit():
    out = [skirt_mesh('outfit_%s_coat' % K, K, 'outfit', coat, [.392, .372, .345, .310, .270, .232, .195, .160, .130, .108], 36, 'trim', lambda v, row: .55 * smoothstep(8, 10, row))]
    v, f, n, _ = applique(coat, (-.006, -1, .300), (0, 1, 0), FLAP, .0055, (0, .9), 28)
    out.append(Part('outfit_%s_flap' % K, 'body', 'outfit', K, 'outfit', v, f, n, 'trim'))
    fl = lambda P: coat(P) - .0055
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(fl, (x - .006, -1, z), (0, 1, 0), .0125, .0095)) for z in (.302, .262) for x in (.030, -.034)]
    out.append(merge('outfit_%s_buttons' % K, bt))
    # frying-pan apron, waist tied, with an egg for a pocket
    v, f, n, _ = applique(coat, (0, -1, .186), (0, 1, 0), APRON, .0058, (0, .4, .75), 40, wrap=.15)
    out.append(Part('outfit_%s_apron' % K, 'body', 'outfit', K, 'apron', v, f, n, 'apronDark'))
    out.append(belt('outfit_%s_belt' % K, K, 'apronDark', coat, WAIST, .0115, .0110))
    out.append(bow('outfit_%s_bow' % K, K, 'apronDark', coat, WAIST, 1.0, 320))
    ap = lambda P: coat(P) - .0058
    v, f, n, _ = applique(ap, (0, -1, .165), (0, 1, 0), WHITE_PATCH, .005, (0, .8), 28)
    out.append(Part('outfit_%s_patch' % K, 'body', 'outfit', K, 'outfit', v, f, n))
    c, nn = on_surface(lambda P: ap(P) - .005, (.003, -1, .166), (0, 1, 0))
    out.append(Part('outfit_%s_patchyolk' % K, 'body', 'outfit', K, 'button', *ball(c, (.0125, .0125, .0095), 14, 6, basis(nn))))
    # yolk scarf
    def sprof(a):
        g = math.cos(a * 4 + .6)
        return curve([(.080, .399), (.104, .4005), (.126 + .002 * g, .393), (.139 + .003 * g, .375), (.133 + .003 * g, .356), (.114 + .002 * g, .347), (.096, .350)], 8)
    v, f, n, _ = revolve(sprof, 36, squash=.90)
    out.append(Part('outfit_%s_scarf' % K, 'body', 'outfit', K, 'accent', v, f, n, 'yolkDeep'))
    k = V(.0, -.128, .358)
    knot = lambda P: sdf.union([sdf.ellipsoid(P, k, (.020, .014, .016)),
                                sdf.ellipsoid(P, k + V(.030, -.004, -.024), (.017, .0095, .033), sdf.rot((0, 1, 0), -.75)),
                                sdf.ellipsoid(P, k + V(-.022, -.005, -.030), (.017, .0095, .034), sdf.rot((0, 1, 0), .5))], .006)
    out.append(sculpt('outfit_%s_knot' % K, 'body', 'outfit', K, 'accent', knot, k - .08, k + .08, 340, h=.0025, cut=lambda P: coat(P) < -.004, slot2='yolkDeep',
                      mix=lambda P, n: .5 * smoothstep(.0, -.05, P[:, 2] - k[2])))
    return out + tee(K, 'outfit', 'trim', .88) + feet(K)


PIECES = [face, hair, hat, outfit]
for _p in PIECES:
    _p.whole_module = True
