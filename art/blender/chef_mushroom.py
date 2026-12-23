"""Mushroom chef. One idea runs through the set: a shiitake seen by a cook.
Hat = brown cap with the star a chef cuts into shiitake; hair = gills; collar = the ring on a mushroom's stem; sleeves = buttons."""
from chef_body import *
from chef_face import *

K = 'mushroom'
PALETTE = dict(skin='#fcdcc6', blush='#ff908a', white='#fffdf8', light='#ffffff', eyeShade='#d9b9ae', pupil='#3a241c', iris='#8f5a3c', lash='#87502f', brow='#c39a6c', lip='#a8564a',
               hair='#f1dfc3', hairTip='#d9b78e', hat='#8d5a3a', hatRim='#edd0a8', hatFlesh='#fff1d9', hatFlesh2='#dfb384', gill='#f3dfc0', gillDark='#cfa679',
               outfit='#fdf3e2', apron='#7f9a68', apronDark='#66814f', accent='#fdf3e2', button='#8d5a3a', sock='#fdf3e2', shoe='#7a4a33', sole='#f1dfc3')

# sleepy: a heavy lid over tall eyes
EYE = Eye(x=.106, w=.050, up=.056, dn=.050, nu=2.4, nd=2.2, lid=.0225, lid_tilt=-.13, lid_arch=3.0, tilt=-.02, iris=.0285, iris_h=1.30, gaze=(.013, -.004), lash_w=.0042, flick=.017, flick_up=-.40, hl=((-.38, .16, .17),))


def face():
    p, f = head_part(EYE, K)
    m = face_line('mouth_' + K, 'mouth', K, 'lip', f, [(-.0125, .4738), (-.005, .4709), (.005, .4709), (.0125, .4738)], [.0010, .0019, .0019, .0010])
    b = brow(K, f, [(.076, .6280), (.100, .6340), (.128, .6310)], [.0016, .0032, .0014], .0016)
    return [p, m, b] + eye_parts(EYE, K, f)


# ------------------------------------------------------------------ hair: a round bob like a mushroom cap, parted on her left
def hair():
    D = dict
    L = [  # back first, front last: each lock lies over the one before
        D(path=[(180, .845), (182, .76), (181, .62), (177, .408)], w=[.030, .085, .112, .100, .050], h=[.006, .016, .024, .022, .014], o=[.010, .013, .018, .017], cut=(.30, .32)),
        D(path=[(200, .845), (222, .76), (229, .62), (222, .420)], w=[.030, .080, .104, .092, .044], h=[.006, .016, .024, .022, .014], o=[.010, .014, .021, .019], over=-.25),
        D(path=[(160, .845), (138, .76), (131, .62), (139, .416)], w=[.030, .080, .104, .092, .044], h=[.006, .016, .024, .022, .014], o=[.010, .014, .021, .019], over=.25),
        D(path=[(230, .845), (262, .76), (272, .62), (266, .434)], w=[.030, .076, .096, .084, .038], h=[.006, .016, .025, .022, .014], o=[.010, .015, .024, .021], over=-.3, cut=(.34, .30)),
        D(path=[(130, .845), (97, .76), (88, .62), (95, .430)], w=[.030, .076, .096, .084, .038], h=[.006, .016, .025, .022, .014], o=[.010, .015, .024, .021], over=.3, cut=(-.34, .30)),
        D(path=[(330, .835), (305, .755), (300, .62), (309, .462)], w=[.026, .056, .066, .054, .024], h=[.006, .016, .024, .021, .013], o=[.010, .015, .025, .020], over=.35),
        D(path=[(40, .825), (57, .745), (62, .61), (52, .456)], w=[.026, .056, .066, .054, .024], h=[.006, .016, .024, .021, .013], o=[.010, .015, .025, .020], over=-.35),
        # fringe: a big wave thrown from the parting over her right brow, a smaller one inside it, one falling the other way
        D(path=[(25, .805), (34, .745), (43, .685), (49, .592)], w=[.022, .046, .054, .046, .020], h=[.007, .016, .022, .020, .012], o=[.012, .016, .020, .016], over=-.35),
        D(path=[(27, .800), (-2, .742), (-33, .690), (-55, .570)], w=[.022, .046, .056, .048, .020], h=[.007, .016, .022, .020, .012], o=[.011, .015, .019, .016], over=.40),
        D(path=[(26, .806), (8, .755), (-11, .705), (-27, .640)], w=[.022, .046, .054, .044, .018], h=[.007, .016, .022, .019, .012], o=[.013, .018, .024, .021], over=.35)]
    coat = [(-44, .70, .69), (0, .70, .71), (38, .70, .64), (60, .60, .47), (84, .46, .43), (125, .44, .425), (180, .44, .425), (235, .44, .43), (276, .46, .47), (300, .60, .64)]
    return [undercoat('hair_%s_coat' % K, K, coat), clumps('hair_' + K, K, L, tint=lambda t: .85 * smoothstep(.50, 1, t))]


# ------------------------------------------------------------------ hat
O = V(0.0, 0.046, 0.690)
R = frame_tilt(9, 5)
RAD = 0.350
SPROUT = V(0.265, 0.150, 0.150)      # little mushroom growing on the cap, hat axes
PROFILE = [(0, .305), (.10, .297), (.195, .262), (.280, .192), (.335, .100), (.355, .026), (.346, -.018), (.314, -.030), (.282, -.012)]
ROWS = np.array([0, .075, .15, .225, .30, .375, .45, .52, .59, .655, .71, .755, .795, .835, .88, .93, 1.0])


def swell(a):
    """not a perfect circle: caps grow a little uneven"""
    return 1 + 0.018 * math.cos(2 * a + .6) + 0.013 * math.cos(3 * a + 2.0)


def cap_profile(a):
    p = curve(PROFILE, ROWS)
    k = swell(a)
    return np.stack([p[:, 0] * k, p[:, 1] + 0.006 * math.cos(2 * a + 1.0) * smoothstep(.1, .3, p[:, 0])], 1)


def under(r):
    return -0.030 + 0.030 * smoothstep(.325, .24, r)


def cap(P):
    """formula of the same cap, used to seat the star and the sprout"""
    q = sdf.to_local(P, O, R)
    a = np.arctan2(q[:, 0], -q[:, 1])
    r = np.hypot(q[:, 0], q[:, 1]) / (1 + wobble(a, (2, .018, .6), (3, .013, 2.0)))
    c = curve(PROFILE, 40)
    poly = np.vstack([c, [(0, -.012)]])
    return sdf.poly2d(np.stack([r, q[:, 2] - .006 * np.cos(2 * a + 1.0) * smoothstep(.1, .3, r)], 1), poly) * .97


def star_r(ang, L=0.100, w=0.0175, n=3):
    """outline of three crossed leaf-shaped cuts"""
    best = np.full(len(ang), 0.0)
    for k in range(n):
        b = ang - k * math.pi / n
        c, s = np.abs(np.cos(b)), np.abs(np.sin(b))
        r = np.linspace(0.004, L, 160)[None]
        ok = r * s[:, None] <= w * np.maximum(1 - (r * c[:, None] / L) ** 2, 0) + 1e-9
        idx = np.where(ok, np.arange(160), 0).max(1)
        best = np.maximum(best, r[0][idx])
    return best


def hat():
    v, f, n, (ang_, row) = revolve(cap_profile, 42, O, R)
    p = Part('hat_' + K, 'head', 'hat', K, 'hat', v, f, n)
    rim = lambda P, n: np.maximum(smoothstep(0.135, 0.010, sdf.to_local(P, O, R)[:, 2]) ** 1.3, 0)
    # the cook's star, cut into the front of the crown where the game camera looks
    dirn = R @ unit(V(-0.12, -0.80, 0.72))
    c, n = on_surface(cap, O + dirn * 0.7, -dirn)
    B = basis(n)
    seg = 72
    ang = np.arange(seg) / seg * math.tau + 0.26
    D = np.stack([np.cos(ang), np.sin(ang)], 1)

    def lay(uv):
        o = c + uv @ B[:, :2].T + n * 0.12
        q = sdf.march(cap, o, np.repeat(-n[None], len(uv), 0), 0.4)
        return q, unit(sdf.grad(cap, q, 0.002))
    sr = star_r(ang - 0.26)
    # rounded lips around the cut: outer ring is a soft blob, inner ring the exact star
    blob = np.maximum(sr + 0.007, 0.036)
    for _ in range(3):
        blob = np.maximum(blob, 0.5 * (np.roll(blob, 1) + np.roll(blob, -1)) - 0.0015)
    rows, rn = [], []
    for r, dep in ((blob, 0), (sr + 0.0032, 0), (sr + 0.0008, 0.0012), (sr - 0.0004, 0.0045)):
        q, m = lay(D * r[:, None])
        rows.append(q - m * dep); rn.append(m if dep < .001 else unit(m + (D @ B[:, :2].T) * -0.8 * (dep > .002)))

    def uv_of(v):
        q = v - c
        return q @ B[:, :2], (np.abs(q @ n) < 0.09) & (np.linalg.norm(q, axis=1) < 0.2)
    poly = D * blob[:, None]
    p = stitch(p, uv_of, lambda uv: sdf.poly2d(uv, poly), 0.004, rows, rn)
    p.slot2, p.mix = 'hatRim', np.clip(rim(p.v, p.n), 0, 1)
    # pale flesh inside: a valley along every cut
    fl_v, fl_uv = [], []
    depth = lambda uv, k: 0.004 + 0.013 * (1 - k)
    vs, fs = [lay(np.zeros((1, 2)))[0] - n * 0.017], []
    ks = (0.33, 0.66, 1.0)
    axis = np.abs(((np.arange(seg) * 6 / seg) + 0.5) % 1 - 0.5) * 2          # 0 on a cut's axis, 1 between cuts
    for k in ks:
        q, m = lay(D * (sr * k + (0.0004 if k == 1 else 0))[:, None])
        side = np.clip(axis * 1.0 / np.maximum(1 - k * 0.72, 0.28), 0, 1) if k < 1 else np.ones(seg)
        dep = np.where(k < 1, 0.017 * (1 - k ** 3 * .75) * (1 - 0.55 * side), 0.0030)
        vs.append(q - m * dep[:, None])
    v = np.vstack(vs)
    for i in range(seg):
        j = (i + 1) % seg
        fs.append((0, 1 + i, 1 + j))
        for r in range(len(ks) - 1):
            a, b = 1 + r * seg, 1 + (r + 1) * seg
            fs += [(a + i, b + i, b + j), (a + i, b + j, a + j)]
    fs = np.array(fs)
    nn = np.zeros_like(v)
    fn = np.cross(v[fs[:, 1]] - v[fs[:, 0]], v[fs[:, 2]] - v[fs[:, 0]])
    if (fn @ n).sum() < 0:
        fs, fn = fs[:, ::-1], -fn
    for k in range(3):
        np.add.at(nn, fs[:, k], fn)
    mixv = np.concatenate([[0.9], *[np.full(seg, m) for m in (.55, .25, .0)]])
    flesh = Part('hat_%s_star' % K, 'head', 'hat', K, 'hatFlesh', v, fs, unit(nn), 'hatFlesh2', mixv)
    # gills under the cap
    M, rr = 80, np.array([0.236, 0.268, 0.300])
    v, m = [], []
    for ir, r0 in enumerate(rr):
        for i in range(M):
            a = i / M * math.tau
            s = 1 + float(wobble(np.array([a]), (2, .018, .6), (3, .014, 2.0))[0])
            up = (i % 2) * 0.010 * (1 if ir < 2 else .2)
            v.append([math.sin(a) * r0 * s, -math.cos(a) * r0 * s, under(r0) + 0.004 + up]); m.append(0.85 * (i % 2) * (1 if ir < 2 else .4) + 0.25 * (ir == 0))
    v = np.array(v) @ R.T + O
    fs = []
    for ir in range(len(rr) - 1):
        for i in range(M):
            j = (i + 1) % M
            a, b = ir * M, (ir + 1) * M
            fs += [(a + i, a + j, b + j), (a + i, b + j, b + i)]
    fs = np.array(fs)
    fn = np.cross(v[fs[:, 1]] - v[fs[:, 0]], v[fs[:, 2]] - v[fs[:, 0]])
    if (fn @ R[:, 2]).sum() > 0:
        fs, fn = fs[:, ::-1], -fn
    nn = np.zeros_like(v)
    for k in range(3):
        np.add.at(nn, fs[:, k], fn)
    gills = Part('hat_%s_gills' % K, 'head', 'hat', K, 'gill', v, fs, unit(unit(nn) - R[:, 2] * .3), 'gillDark', np.array(m))
    return [p, flesh, gills] + sprout()


def sprout():
    """a baby mushroom growing out of the cap"""
    d = R @ unit(SPROUT)
    c, n = on_surface(cap, O + d * 0.8, -d)
    ax = unit(n * 0.6 + V(0, 0, 1) * 0.6 + V(0.15, 0.1, 0))
    B = basis(ax)
    stem = lambda P: smin(sdf.capsule(P, c - ax * 0.02, c + ax * 0.045, 0.019, 0.015), sdf.ellipsoid(P, c, (0.027, 0.027, 0.012), basis(n)), 0.016)
    top = c + ax * 0.050

    def cp(P):
        q = sdf.to_local(P, top, B)
        d = sdf.ellipsoid(q, (0, 0, 0.0), (0.050, 0.050, 0.043))
        return smax(d, -0.006 + 0.010 * (1 - (np.hypot(q[:, 0], q[:, 1]) / .05) ** 2) - q[:, 2], 0.012)
    a = sculpt('hat_%s_sprout' % K, 'head', 'hat', K, 'hat', cp, top - 0.07, top + 0.07, 260, h=0.003, slot2='hatRim',
               mix=lambda P, m: 0.9 * smoothstep(0.018, -0.002, (P - top) @ ax))
    b = sculpt('hat_%s_stem' % K, 'head', 'hat', K, 'gill', stem, c - 0.07, c + 0.09, 160, h=0.003, cut=lambda P: cap(P) < -0.004, slot2='gillDark',
               mix=lambda P, m: 0.5 * smoothstep(0.03, 0.05, (P - c) @ ax))
    return [a, b]


# ------------------------------------------------------------------ clothes
WAIST = 0.258
shirt = lambda P: torso(P, 0.0)


def skirt(P):
    a, _ = around(P)
    k = smoothstep(WAIST, 0.10, P[:, 2])
    return torso(P, 0.0, 0.0, 0.006 + 0.046 * k ** .8 + 0.006 * k * np.cos(a * 9))


BIB = rounded([(-.078, -.052), (.078, -.052), (.066, .044), (-.066, .044)], .030)
POCKET = rounded([(-.040, .024), (.040, .024), (.040, -.034), (-.040, -.034)], .024)


def outfit():
    out = [shirt_mesh('outfit_%s_shirt' % K, K, 'outfit', shirt, WAIST - .03, 0.392, 26, 4)]
    # pinafore: pleated skirt whose folds line up with the grid, waistband, padded bib, straps, bow
    out.append(skirt_mesh('outfit_%s_dress' % K, K, 'apron', skirt, [WAIST, .238, .210, .180, .150, .122, .100], 45, 'apronDark', lambda v, row: 0.8 * smoothstep(3, 7, row)))
    out.append(belt('outfit_%s_band' % K, K, 'apronDark', skirt, WAIST - .002))
    v, f, n, _ = applique(shirt, (0, -1, .298), (0, 1, 0), BIB, .009, (0, .5, .8, .94), 24)
    out.append(Part('outfit_%s_bib' % K, 'body', 'outfit', K, 'apron', v, f, n))
    st = []
    for s in (1, -1):
        c = sdf.bezier([V(s * .052, -.112, .325), V(s * .070, -.078, .368), V(s * .076, .0, .392), V(s * .058, .085, .350), V(s * .034, .115, .262)], 12)
        q = sdf.project(shirt, c, 6, 0.03)
        g = unit(sdf.grad(shirt, q, .003))
        v, fa, n = sweep(q + g * .0046, g, .0125, .0055, 4, span=100)
        st.append(Part('s', 'body', 'outfit', K, 'apron', v, fa, n))
    out.append(merge('outfit_%s_straps' % K, st))
    # collar = the mushroom's ring: a soft wavy skirt around the neck
    def cprof(a):
        w = math.cos(a * 9)
        return curve([(.080, .394), (.108, .386), (.134, .370), (.150 + .005 * w, .350 + .006 * w), (.156 + .006 * w, .339 + .008 * w), (.150 + .006 * w, .333 + .008 * w), (.136 + .005 * w, .344 + .006 * w), (.110, .362)],
                     [0, .18, .36, .54, .66, .75, 1])
    v, f, n, (_, row) = revolve(cprof, 45, squash=.90)
    out.append(Part('outfit_%s_collar' % K, 'body', 'outfit', K, 'accent', v, f, n, 'hairTip', 0.6 * smoothstep(1.8, 4, row)))
    bib = lambda P: shirt(P) - .009
    bt = [Part('b', 'body', 'outfit', K, 'button', *button(bib, (s * .042, -1, .312), (0, 1, 0), .0125, .009)) for s in (1, -1)]
    out.append(merge('outfit_%s_buttons' % K, bt))
    v, f, n, m = applique(skirt, (0, -1, .186), (0, 1, 0), POCKET, .007, (0, .9), 24, sink=.006)
    out.append(Part('outfit_%s_pocket' % K, 'body', 'outfit', K, 'apronDark', v, f, n))
    out.append(bow('outfit_%s_bow' % K, K, 'apronDark', skirt, WAIST, 1.1, 320))
    return out + tee(K) + feet(K)


PIECES = [face, hair, hat, outfit]
for _p in PIECES:
    _p.whole_module = True
