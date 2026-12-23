"""Fried-egg boy, v4. A soft egg has slid onto his bed hair and hangs over one temple; clothes are a small diner's: tee, denim bib, toast pocket."""
import functools
from doll_body import *
from doll_head import *

K = 'egg'
PALETTE = dict(skin='#fbdac1', blush='#f6917f', white='#fffdf8', light='#ffffff', eyeShade='#d9b9a6', pupil='#1c2036', iris='#76a6da', irisDark='#4f82bf', lash='#8a3a2a', lip='#94452f', brow='#5b3323',
               hair='#8d6549', hairTip='#bd8c68', hat='#fffaf0', hatRim='#c98638', yolk='#ffb42e', yolkDeep='#f1861a', pepper='#4d3a33', chive='#7fa34a',
               outfit='#fbf1df', outfitDark='#e6d3b4', denim='#5f7690', denimDark='#47596f', turn='#a9bccb', button='#ffb42e', scarf='#e8a033', scarfDark='#c47a1c', toast='#f7dfb0', crust='#b8763a',
               sock='#fbf1df', shoe='#e8a033', sole='#fbf1df')
GLOSS = dict(hair=.05, iris=.30, irisDark=.30, white=.35, hat=.45, hatRim=.45, yolk=.8, yolkDeep=.7, shoe=.62, button=.85)

def face():
    """steady round-topped eyes that look past you, tiny flat mouth"""
    p = face_part(K)
    m = front_line('mouth_' + K, 'mouth', K, 'lip', face_form, [(-.0135, .4300), (-.004, .4312), (.005, .4308), (.0135, .4325)], [.0010, .0019, .0019, .0010], n=9, lift=.0002)
    return [p, m] + eyes(K)


# ------------------------------------------------------------------ hair: one heavy sweep over the brow, two flicked ends
_h = loop([(0, .570), (30, .568), (52, .560), (74, .538), (95, .524), (125, .500), (150, .480), (180, .474), (210, .480), (235, .500), (265, .524), (286, .538), (308, .562), (335, .574)], 10)
LIFT = .30            # how far he looks up at the game's camera (radians)
NOTCH = ((-28, .034, 9), (17, .018, 8), (50, .022, 7), (172, .026, 9))                                   # where two sweeps meet the hem lifts a little


def hem(a):
    z = _h(a)
    for c, h, w in NOTCH:
        d = np.abs((a - c + 180) % 360 - 180)
        z = z + h * np.exp(-d / w) * (1 - np.exp(-(d / 3.0) ** 2) * .25)
    return z


GROOVES = [Overlap([(-28, .590), (-33, .65), (-24, .73), (6, .81)], 1, .024, .090), Overlap([(50, .575), (47, .63), (50, .71), (58, .79)], 1, .018, .075),
           Overlap([(172, .490), (164, .57), (172, .68), (200, .80)], -1, .018, .080)]
FLIPS = [flip([V(.215, -.020, .628), V(.266, -.012, .576), V(.314, .006, .551), V(.352, .030, .562), V(.374, .050, .592)], [.060, .053, .036, .018, .005], .032),
         flip([V(-.215, -.020, .626), V(-.264, -.010, .574), V(-.308, .008, .548), V(-.341, .030, .556), V(-.360, .048, .582)], [.060, .052, .034, .017, .005], .032),
         flip([V(.110, .200, .570), V(.140, .238, .516), V(.168, .266, .484), V(.190, .290, .484), V(.204, .303, .502)], [.050, .046, .031, .016, .005], .032),
         flip([V(-.120, .200, .570), V(-.150, .235, .514), V(-.178, .260, .480), V(-.200, .282, .478), V(-.214, .296, .494)], [.050, .046, .031, .016, .005], .032)]


def hair():
    return hair_parts(K, hair_form(hem, GROOVES, FLIPS), mix=lambda P, n: .75 * smoothstep(.62, .50, P[:, 2] - .20 * np.maximum(np.abs(P[:, 0]) - .30, 0)))


# ------------------------------------------------------------------ the egg: slid onto his head like a beret, one long lobe over the temple
C, AX = V(0, .020, .640), tilt(4, 12)
EDGE = loop([(0, 70), (14, 68), (34, 82), (50, 95), (68, 95), (84, 80), (98, 73), (112, 78), (130, 92), (150, 93), (168, 80), (184, 75), (200, 82), (216, 91), (232, 88), (250, 76), (262, 78), (276, 88), (292, 88),
             (306, 76), (316, 73), (330, 80), (345, 79)], 7)
lat_of = rim(EDGE)
YOLK_AT = (20.0, 25.0)                   # where the yolk sits: angle round the head, angle down from the top


@functools.lru_cache(None)
def at(a, th, f=dome):
    """point and normal on the seat in egg coordinates"""
    a, th = math.radians(a), math.radians(th)
    d = AX @ V(math.sin(a) * math.sin(th), -math.cos(a) * math.sin(th), math.cos(th))
    return on_surface(f, C + d * .8, -d)


def white(P):
    a, th = polar(P, C, AX)
    lat = lat_of(a, th)
    near = np.linalg.norm(P - at(*YOLK_AT)[0], axis=1)
    t = .0225 + .0085 * np.exp(-((lat + .026) / .022) ** 2) + .020 * smoothstep(.200, .105, near)
    return pad(dome(P) + .004, lat, t + .004, .0165) * .92


def hat():
    lat = lambda P: lat_of(*polar(P, C, AX))
    out = [sculpt('hat_' + K, 'head', 'hat', K, 'hat', white, (-.40, -.38, .44), (.40, .42, .96), 2100, h=.0030, weight=lambda P: .12 + .30 * smoothstep(-.075, -.030, lat(P)), cut=lambda P: (dome(P) < .004) & (lat(P) < -.030), slot2='hatRim', soft=.007,
                  mix=lambda P, n: .60 * smoothstep(-.030, -.004, lat(P)))]
    c, n = at(*YOLK_AT)
    B = basis(n)
    c = c + n * .034
    prof = np.array([(0, .0800), (.040, .0762), (.077, .0615), (.103, .0375), (.1140, .0120), (.1130, -.006), (.1050, -.022)])
    v, f, nr, (_, row) = revolve(lambda a: curve(prof, 10), 36, c, B)
    out.append(Part(f'hat_{K}_yolk', 'head', 'hat', K, 'yolk', v, f, normals(v, f, weld=True), 'yolkDeep', .85 * smoothstep(.040, -.004, (v - c) @ n)))
    return out


# ------------------------------------------------------------------ diner clothes: tee, denim bib with a toast pocket, scarf, turned-up legs
ZS = (.080, .130, .180, .235, .290, .345, .392)
tee = lambda P: pear(P, ZS, (.085, .090, .095, .1035, .100, .088, .068))
TOAST = np.array([(-.026, -.027), (.026, -.027), (.029, -.022), (.029, .004), (.035, .012), (.035, .022), (.026, .030), (.010, .029), (0, .026), (-.010, .029), (-.026, .030), (-.035, .022), (-.035, .012), (-.029, .004), (-.029, -.022)])


def outfit():
    out = [sculpt(f'outfit_{K}_tee', 'body', 'outfit', K, 'outfit', lambda P: smax(smax(tee(P), P[:, 2] - .388, .02), .185 - P[:, 2], .006), (-.16, -.15, .17), (.16, .15, .41), 380, h=.0036,
                  cut=lambda P: (P[:, 2] < .19) | ((P[:, 2] > .375) & (polar_body(P)[1] < .05)), slot2='outfitDark', mix=lambda P, n: .5 * smoothstep(.27, .22, P[:, 2]))]

    prof = np.vstack([curve(np.array([(.108, .246), (.118, .240), (.1255, .214), (.1290, .186), (.1285, .164), (.1200, .146), (.095, .138)]), 24), [(0, .136), (0, .246)]])

    def seat(P):                                                     # flush with the legs, which come out from under a soft fold
        return sdf.poly2d(np.stack([np.hypot(P[:, 0], (P[:, 1] - .002) / .79), P[:, 2]], 1), prof) * .92
    out.append(sculpt(f'outfit_{K}_seat', 'body', 'outfit', K, 'denim', seat, (-.17, -.16, .08), (.17, .16, .27), 440, h=.0032, cut=lambda P: tee(P) < -.004, sym=True, slot2='denimDark',
                      mix=lambda P, n: .7 * smoothstep(.172, .138, P[:, 2]) * smoothstep(.10, .0, np.abs(P[:, 0]))))
    bibt = lambda P: smin(tee(P), seat(P), .004)

    def bib(P):
        a, r = polar_body(P)
        x = ((a + 180) % 360 - 180) * .00185
        w = .066 - .012 * smoothstep(.25, .33, P[:, 2])
        lat = smax(np.abs(x) - w, smax(P[:, 2] - .326, .225 - P[:, 2], .004), .020)
        return pad(tee(P), lat, .0125, .0055)
    out.append(sculpt(f'outfit_{K}_bib', 'body', 'outfit', K, 'denim', bib, (-.10, -.16, .21), (.10, .0, .34), 260, h=.0026, cut=lambda P: (tee(P) < .0015) | (seat(P) < -.003), sym=True))
    top = lambda P: smin(tee(P), smin(seat(P), bib(P), .001), .001)
    st = []
    for s in (1, -1):
        c = sdf.bezier([V(s * .044, -.120, .312), V(s * .058, -.085, .356), V(s * .064, .000, .392), V(s * .050, .070, .352), V(s * .020, .105, .290), V(-s * .012, .116, .238)], 13)
        on = lambda P: smin(tee(P), seat(P), .014)
        q = sdf.project(on, c, 6, .03)
        g_ = unit(sdf.grad(on, q, .004))
        t_ = np.interp(np.linspace(0, 1, 13), [0, .12, .25, 1], [.0145, .0120, .0045, .0045])
        v, fa, n = sweep(q + g_ * t_[:, None], g_, .0130, .0050, 4, span=112)
        st.append(Part('s', 'body', 'outfit', K, 'denim', v, fa, n))
    out.append(merge(f'outfit_{K}_straps', st))
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(lambda P: tee(P) - .0165, (s * .045, -1, .312), (0, 1, 0), .0115, .0095, 9)) for s in (1, -1)]
    out.append(merge(f'outfit_{K}_buttons', bt))
    v, f, n, m = applique(lambda P: tee(P) - .0125, (0, -1, .266), (0, 1, 0), rounded(TOAST * 1.02, .012, 2), .0075, (0, .82), 16, sink=.003)
    out.append(Part(f'outfit_{K}_toast', 'body', 'outfit', K, 'toast', v, f, n, 'crust', smoothstep(.80, .92, m)))
    out.append(band(K, 'denimDark', lambda P: smin(tee(P), seat(P), .012), .240, .0100, .0065))
    # scarf rolled round the neck, knotted on his left
    def sc(P):
        a, r = polar_body(P)
        ra = np.radians(a)
        z0 = .372 - .010 * np.cos(ra)
        rr = np.interp(P[:, 2], (.34, .392), (.106, .094)) + .0035 * np.cos(ra * 5 + .6)
        return np.hypot((r - rr + .012) / 1.05, (P[:, 2] - z0) / 1.0) - .0225
    k_ = V(.062, -.090, .356)
    knot = lambda P: sdf.union([sc(P), sdf.ellipsoid(P, k_ + V(0, -.008, 0), (.020, .017, .018)),
                                sdf.ellipsoid(P, k_ + V(.022, -.014, -.030), (.015, .0095, .033), sdf.rot((0, 1, 0), -.55)),
                                sdf.ellipsoid(P, k_ + V(-.008, -.019, -.036), (.015, .0095, .034), sdf.rot((0, 1, 0), .20))], .007)
    out.append(sculpt(f'outfit_{K}_scarf', 'body', 'outfit', K, 'scarf', knot, (-.15, -.16, .28), (.15, .14, .42), 560, h=.0028, cut=lambda P: tee(P) < -.003, slot2='scarfDark',
                      mix=lambda P, n: .7 * smoothstep(.366, .345, P[:, 2])))
    out += sleeve(K, [(0, -.028), (.028, -.022), (.045, .000), (.0495, .032), (.0490, .060), (.0440, .074)], 'outfit', 'outfitDark', (.070, .0455, .0110, .0085), 'outfitDark', folds=(4, .0008))
    out += shoes(K, toe=1.06)
    out += leg(K, [(0, .176), (.040, .172), (.0600, .160), (.0670, .140), (.0675, .092), (.0610, .074), (.036, .080)], 'denim', 'denimDark', 'trouser', 20, lambda v: .5 * smoothstep(.150, .110, v[:, 2]) * smoothstep(HIP[0], .01, v[:, 0]), 1.20)
    v, f, n = ring(V(HIP[0], HIP[1], .0790), np.eye(3), .0625, .0125, 18, 6, flat=1.05, squash=1.18)
    out += pair(Part(f'outfit_{K}_turnup_legL', 'legL', 'outfit', K, 'turn', v, f, n), 'legL', 'legR')
    return out


PIECES = [face, hair, hat, outfit, hands]
for _p in PIECES:
    _p.whole_module = True
