"""Fried-egg boy, v4. A soft egg has slid onto his bed hair and hangs over one temple; clothes are a small diner's: tee, denim bib, toast pocket."""
import functools
from doll_body import *
from doll_head import *

K = 'egg'
PALETTE = dict(skin='#fbdac1', blush='#f6917f', white='#fffdf8', light='#ffffff', eyeShade='#d9b9a6', pupil='#1c2036', iris='#76a6da', irisDark='#4f82bf', lash='#8a3a2a', lip='#94452f', brow='#5b3323',
               hair='#8d6549', hairTip='#bd8c68', hat='#fffaf0', hatRim='#c98638', yolk='#ffb42e', yolkDeep='#f1861a', pepper='#4d3a33', chive='#7fa34a',
               outfit='#f8f4ea', outfitDark='#e2d6c2', denim='#5f7690', denimDark='#47596f', turn='#a9bccb', button='#ffb42e', scarf='#e8a033', scarfDark='#c47a1c', toast='#f7dfb0', crust='#b8763a',
               sock='#fbf1df', shoe='#e8a033', sole='#fbf1df')
GLOSS = dict(hair=.05, iris=.30, irisDark=.30, white=.35, hat=.45, hatRim=.45, yolk=.8, yolkDeep=.7, shoe=.62, button=.85)

def face():
    """steady round-topped eyes that look past you, tiny flat mouth"""
    p = face_part(K)
    m = front_line('mouth_' + K, 'mouth', K, 'lip', face_form, [(-.0135, .4300), (-.004, .4312), (.005, .4308), (.0135, .4325)], [.0010, .0019, .0019, .0010], n=9, lift=.0002)
    return [p, m] + eyes(K)


# ------------------------------------------------------------------ hair: parted off-centre, two fat locks that turn in at the temples; sides and nape close in on the head, one duck tail behind
_h = loop([(12, .640), (3, .622), (-8, .606), (-20, .600), (-31, .588), (-42, .574), (-56, .560), (-70, .556), (-84, .546), (-100, .520), (-122, .470), (-150, .432), (180, .424), (150, .432), (122, .470), (100, .520),
           (84, .546), (68, .554), (54, .564), (42, .582), (32, .596), (22, .612)], 5)
STRIDE = .45          # short legs in wide trousers take small steps
LIFT = .30            # how far he looks up at the game's camera (radians)
hem = _h              # height of the lower edge, by angle
PART = [(12, .640), (13, .69), (20, .75), (34, .82)]
GROOVES = [Overlap(PART, -1, .026, .100), Overlap([(-74, .555), (-72, .62), (-60, .70), (-34, .79)], 1, .020, .075), Overlap([(74, .550), (72, .62), (66, .70), (58, .79)], -1, .018, .075)]


def lock(path, r, k=.030):
    """a fat lock lying on the hair; path = (angle, height, distance out from the dome)"""
    p = np.asarray(path, float)
    q = on_dome(p[:, 0], p[:, 1])
    return flip(q + unit(sdf.grad(dome, q, .004)) * p[:, 2:], r, k)


FLIPS = [lock([(-10, .672, -.056), (-38, .632, -.034), (-62, .590, -.016), (-62, .560, -.010), (-48, .558, -.008), (-32, .578, -.012), (-16, .604, -.024)], [.044, .054, .052, .043, .035, .025, .010], .030),
         lock([(24, .672, -.056), (45, .630, -.038), (62, .590, -.028), (64, .562, -.018), (53, .560, -.010), (40, .578, -.012), (27, .604, -.024)], [.040, .048, .046, .040, .033, .024, .010], .030),
         flip([V(.008, .205, .505), V(.014, .244, .452), V(.030, .278, .428), V(.050, .304, .442), V(.058, .314, .470)], [.058, .056, .048, .037, .026], .045)]


def tuck(P):
    """below the fringe the hair closes in on the head instead of flaring out"""
    k = 1 + .20 * smoothstep(.600, .440, P[:, 2]) * smoothstep(-.17, -.06, P[:, 1])
    return np.stack([P[:, 0] * k, .01 + (P[:, 1] - .01) * k, P[:, 2]], 1)


def hair():
    f = hair_form(hem, GROOVES)
    g = lambda P: functools.reduce(lambda d, q: smin(d, q(P), q.k), FLIPS, f(tuck(P)) * .9)
    return hair_parts(K, g, 3400, mix=lambda P, n: .70 * smoothstep(.58, .44, P[:, 2]) * smoothstep(-.12, .02, P[:, 1]))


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
    out = [sculpt('hat_' + K, 'head', 'hat', K, 'hat', white, (-.40, -.38, .44), (.40, .42, .96), 1800, h=.0030, weight=lambda P: .12 + .30 * smoothstep(-.075, -.030, lat(P)), cut=lambda P: (dome(P) < .004) & (lat(P) < -.030), slot2='hatRim', soft=.012,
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


BIB = [(0, .331), (18, .331), (29, .329), (34.5, .318), (37, .300), (42, .272), (54, .248), (75, .238), (100, .240), (125, .250), (150, .262), (180, .266)]                  # upper edge of the denim: (degrees from the front, height)


def outfit():
    out = [sculpt(f'outfit_{K}_tee', 'body', 'outfit', K, 'outfit', lambda P: smax(smax(tee(P), P[:, 2] - .388, .02), .185 - P[:, 2], .006), (-.16, -.15, .17), (.16, .15, .41), 300, h=.0036,
                  cut=lambda P: (P[:, 2] < .19) | ((P[:, 2] > .375) & (polar_body(P)[1] < .05)), slot2='outfitDark', mix=lambda P, n: .5 * smoothstep(.27, .22, P[:, 2]))]
    out[0].ao_soft = .5                                               # keeps the shirt white under the straps, or it reads as skin

    ov = dungarees(K, tee, BIB, hem=.078, cuff='turn')
    out += ov.parts
    st = []
    for s in (1, -1):
        c = sdf.bezier([V(s * .044, -.120, .312), V(s * .058, -.085, .356), V(s * .064, .000, .392), V(s * .056, .070, .352), V(s * .040, .105, .300), V(s * .028, .116, .246)], 13)
        on = tee
        q = sdf.project(on, c, 6, .03)
        g_ = unit(sdf.grad(on, q, .004))
        t_ = np.interp(np.linspace(0, 1, 13), [0, .12, .25, 1], [.0145, .0125, .0045, .0040])                # over the bib in front, tucked into the trousers behind
        v, fa, n = sweep(q + g_ * t_[:, None], g_, .0130, .0050, 4, span=112)
        st.append(Part('s', 'body', 'outfit', K, 'denim', v, fa, n))
    out.append(merge(f'outfit_{K}_straps', st))
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(lambda P: tee(P) - .0165, (s * .0385, -1, .3115), (0, 1, 0), .0115, .0095, 9)) for s in (1, -1)]
    out.append(merge(f'outfit_{K}_buttons', bt))
    v, f, n, m = applique(ov.cloth, (0, -1, .262), (0, 1, 0), rounded(TOAST * 1.02, .012, 2), .0075, (0, .82), 16, sink=.003)
    out.append(Part(f'outfit_{K}_toast', 'body', 'outfit', K, 'toast', v, f, n, 'crust', smoothstep(.80, .92, m)))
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
    out.append(sculpt(f'outfit_{K}_scarf', 'body', 'outfit', K, 'scarf', knot, (-.15, -.16, .28), (.15, .14, .42), 460, h=.0028, cut=lambda P: tee(P) < -.003, slot2='scarfDark',
                      mix=lambda P, n: .7 * smoothstep(.366, .345, P[:, 2])))
    out += sleeve(K, [(0, -.028), (.028, -.022), (.045, .000), (.0495, .032), (.0490, .060), (.0440, .074)], 'outfit', 'outfitDark', (.070, .0455, .0110, .0085), 'outfitDark', folds=(4, .0008))
    out += shoes(K, toe=1.06)
    return out


PIECES = [face, hair, hat, outfit, hands]
for _p in PIECES:
    _p.whole_module = True
