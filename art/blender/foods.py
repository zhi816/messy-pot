"""Third design round, ingredients: tomato, shiitake and egg, each raw and prepared. Same clay-toy finish as the v4 dolls.

    python3 foods.py out/foods.glb        -> foods.glb + foods.json

One mesh per node, named like the old file (item_<ingredient>_<raw|cut|cooked>), same size, bottom centre at the origin, front = -Y (+Z in glTF).
COLOR_0 = (occlusion, palette slot / 63, blend). Blend runs from the slot's colour to `blend[slot]`, `gloss[slot]` is how wet it looks.
A decoder that only knows the first two numbers still shows the right flat colours.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chef_common
from doll_body import *
from chef_body import normals
from chef_common import bake_ao, write_glb

PAL = dict(tomato='#e6402e', tomatoTop='#f58a45', flesh='#f27a64', fleshCore='#ffc4ac', gel='#d9452b', seed='#ffe7ad', leaf='#6fa84f', leafDark='#467f3b',
           cap='#7f4b36', capRim='#d2a67c', cut='#fff1da', cutDark='#e6c49a', gill='#f3dcb8', gillDark='#94694a', stem='#fbead0', stemDark='#dcbd92',
           shell='#fbe3cb', shellDark='#e8b48b', freckle='#d3a07c', white='#fffaf0', crisp='#c98638', yolk='#ffb42e', yolkDeep='#f1861a', light='#ffffff', pepper='#4d3a33',
           glaze='#fbf1e0', glazeWarm='#eed6b4', glazeOut='#f7ead6', clay='#b98a63', indigo='#4f6d8f', sage='#a3b79c', sageDark='#738c72', caramel='#94643f',
           rice='#fffaf0', riceWarm='#f0dcbc', sauce='#4e2110', sauceThin='#8c4a20', skin='#6d2f16', fat='#dd9a55', lean='#874120', radish='#fbcf4a', radishEdge='#e9a92a', herb='#5fa045', herbPale='#a9cf7a',
           soup='#dc4326', soupThin='#f0743c', cream='#fff0dc', oil='#ff9d55', greens='#2f7336', greensPale='#d3e6a8', greensDeep='#2c6a33', juice='#cfa76a', garlic='#fbeac6', garlicBrown='#d79a4c', chilli='#d93a28', wood='#c79c6d', woodDark='#93694a', stain='#7d431f', stainPale='#b97b45',
           dough='#edcb95', crust='#e2a04c', cheese='#ffd86f', bacon='#bd4744', berry='#f29aa2')                     # 64 colours: the file format has no room for more
SLOTS = list(PAL)
BLEND = dict(tomato='tomatoTop', flesh='fleshCore', leaf='leafDark', cap='capRim', cut='cutDark', gill='gillDark', stem='stemDark', shell='shellDark', white='crisp', yolk='yolkDeep',
             glaze='glazeWarm', glazeOut='glazeWarm', sage='sageDark', rice='riceWarm', sauce='sauceThin', radish='radishEdge', herb='herbPale', soup='soupThin', greens='greensPale', garlic='garlicBrown', wood='woodDark', stain='stainPale',
             dough='white', crust='caramel', cheese='garlicBrown', bacon='skin', berry='white', light='indigo', pepper='indigo')                                       # light + a breath of blue: ice and fresh cheese
GLOSS = dict(tomato=.88, tomatoTop=.80, flesh=.55, fleshCore=.45, gel=.80, seed=.6, leaf=.25, cap=.45, capRim=.25, cut=.18, shell=.30, white=.45, crisp=.40, yolk=1.0, yolkDeep=.95, light=.6,
             glaze=.72, glazeWarm=.68, glazeOut=.66, clay=.10, indigo=.66, sage=.62, sageDark=.60, caramel=.62, rice=.42, riceWarm=.36, sauce=1.0, sauceThin=.95, skin=.95, fat=.95, lean=.80, radish=.70, herb=.40,
             soup=1.0, soupThin=1.0, cream=.75, oil=1.0, greens=.72, greensPale=.66, greensDeep=.5, juice=1.0, garlic=.50, garlicBrown=.55, chilli=.90, wood=.30, woodDark=.22, stain=.45, stainPale=.40,
             dough=.12, crust=.34, cheese=.74, bacon=.62, berry=.60, pepper=.10)


LIGHT = [False]      # True while the light versions for the game are built: round things with fewer sides, fewer and bigger grains


def keep(parts):
    """already as light as it should get: lite.mjs leaves these alone"""
    for p in parts:
        p.name = 'keep'
    return parts


def P_(slot, v, f, n=None, mix=None):
    v, f = np.asarray(v, float), np.asarray(f)
    return Part(slot, 'body', 'food', 'food', slot, v, f, normals(v, f, weld=True) if n is None else n, BLEND.get(slot, ''), None if mix is None else np.clip(mix, 0, 1))


def place(parts, R=np.eye(3), t=(0, 0, 0), s=1.0):
    """copies of parts, turned, scaled and moved"""
    R = np.asarray(R)
    return [Part(p.name, p.group, p.cat, p.var, p.slot, (p.v * s) @ R.T + V(*t), p.f, p.n @ R.T, p.slot2, p.mix.copy()) for p in parts]


def decal(slot, f, o, d, poly, thick, mix=None, mids=(), up=(0, 0, 1)):
    """thin padded shape on a curved surface: a fan, inner rings where the surface bends (mids), and one rolled edge"""
    p0, n0 = on_surface(f, o, d)
    B = basis(n0, up)
    poly = np.asarray(poly, float)
    lay = lambda p: sdf.march(f, p0 + p @ B[:, :2].T + n0 * .06, np.repeat(-n0[None], len(p), 0), .2)
    q = lay(poly)
    m = unit(sdf.grad(f, q, .003))
    c, cn = p0 + n0 * thick, n0
    N = len(poly)
    out = unit(q - p0 - ((q - p0) @ n0)[:, None] * n0)
    rows = [(w, unit(sdf.grad(f, w, .003)), thick) for w in (lay(poly * k) for k in mids)] + [(q - out * thick * .5, m, thick), (q + out * thick * .4, unit(out + m * .35), -.001)]
    v = np.vstack([c] + [a + (b if i < len(mids) else m) * h for i, (a, b, h) in enumerate(rows)])
    n = np.vstack([cn] + [b for _, b, _ in rows])
    fa = [(0, 1 + i, 1 + (i + 1) % N) for i in range(N)]
    for k in range(len(rows) - 1):
        a, b = 1 + k * N, 1 + (k + 1) * N
        fa += [t for i in range(N) for j in ((i + 1) % N,) for t in ((a + i, b + i, b + j), (a + i, b + j, a + j))]
    fa = np.array(fa)
    if np.cross(v[fa[0, 1]] - v[0], v[fa[0, 2]] - v[0]) @ n0 < 0:
        fa = fa[:, ::-1]
    r = np.r_[0, np.repeat([*mids, 1, 1], N)]
    return P_(slot, v, fa, unit(n), None if mix is None else mix(v, r))


def solid(slot, prof, seg, warp=None, O=(0, 0, 0), R=None, mix=None):
    v, f, _, (a, row) = revolve(lambda _: prof, seg)
    if warp:
        v = warp(v)
    n = normals(v, f, weld=True)
    m = None if mix is None else mix(v, row)
    R = np.eye(3) if R is None else R
    return P_(slot, v @ R.T + V(*O), f, n @ R.T, m)


# ------------------------------------------------------------------ tomato
def _lobes(v, k=.026):
    a, r = np.arctan2(v[:, 0], -v[:, 1]), np.hypot(v[:, 0], v[:, 1])
    s = 1 + k * np.cos(a * 6 + .3) * smoothstep(.0, .05, r) + .018 * np.cos(a * 2 + 1)
    return np.stack([v[:, 0] * s, v[:, 1] * s, v[:, 2] - .0035 * np.cos(a * 6 + .3) * smoothstep(.012, .05, r) * (v[:, 2] > .07)], 1)


def unwarp(warp, f):
    """the formula of a surface after its mesh was warped, so marks sit on the skin that is really there"""
    def g(P):
        q = P.copy()
        for _ in range(3):
            q = q - (warp(q) - P)
        return f(q)
    return g


def oval(a, b, turn=0.0, n=12):
    q = np.arange(n) / n * math.tau
    return np.stack([np.cos(q) * a, np.sin(q) * b], 1) @ np.array([[math.cos(turn), math.sin(turn)], [-math.sin(turn), math.cos(turn)]])


BODY = np.array([(0, .1180), (.010, .1190), (.024, .1275), (.045, .1335), (.068, .1215), (.0845, .0930), (.0870, .0650), (.0770, .0330), (.0560, .0110), (.0300, .0015), (0, .0000)])


def tomato_raw():
    body = solid('tomato', curve(BODY, 13), 44, _lobes, mix=lambda v, r: 1.0 * smoothstep(.050, .008, np.hypot(v[:, 0], v[:, 1])) * (v[:, 2] > .08))
    f = unwarp(_lobes, lambda P: sdf.poly2d(np.stack([np.hypot(P[:, 0], P[:, 1]), P[:, 2]], 1), np.vstack([curve(BODY, 40), [(0, 0)]])))
    out = [body]
    for i, (a, l) in enumerate(((.25, .056), (1.55, .050), (2.75, .058), (4.05, .051), (5.2, .055))):              # sepals: fat, pointed, curling up at the tips
        d = V(math.sin(a), -math.cos(a), 0)
        t = np.linspace(0, 1, 9)
        c = d * (.004 + l * t)[:, None]
        g = sdf.march(f, c + V(0, 0, .25), np.repeat(V(0, 0, -1)[None], 9, 0), .4)
        c = g + V(0, 0, 1) * (.0035 + .016 * t ** 3)[:, None]
        c += np.cross(V(0, 0, 1), d) * (.006 * np.sin(t * 3) * (-1) ** i)[:, None]
        T = unit(np.gradient(c, axis=0)); n = unit(V(0, 0, 1) - T * T[:, 2:3])
        v, fa, nn = sweep(c, n, sdf.sample_smooth([.0085, .0118, .0085, .0024], 9), np.interp(t, [0, 1], [.0042, .0024]), 8)
        out.append(P_('leaf', v, fa, nn, .8 * smoothstep(.022, .004, np.hypot(v[:, 0], v[:, 1]))))
    c = sdf.bezier([(0, 0, .116), (.001, -.001, .132), (.005, -.003, .146), (.011, -.004, .157)], 7)
    w = sdf.sample_smooth([.0070, .0062, .0060, .0078], 7)
    v, fa, nn = sweep(c, np.repeat(V(0, -1, 0)[None], 7, 0), w, w, 10, cap=.45)
    out.append(P_('leaf', v, fa, nn, .9 * smoothstep(.150, .125, v[:, 2])))
    return out


def tomato_slice(turn=0.0, r=.057, h=.023):
    """a thick round: skin outside, pale walls, four wet chambers with seeds"""
    lob = lambda v: np.stack([v[:, 0] * (1 + .016 * np.cos(np.arctan2(v[:, 0], v[:, 1]) * 4 + 1)), v[:, 1] * (1 + .016 * np.cos(np.arctan2(v[:, 0], v[:, 1]) * 4 + 1)), v[:, 2]], 1)
    face = solid('flesh', np.array([(0, h), (r * .30, h), (r * .60, h), (r * .90, h - .0008)]), 34, lob, mix=lambda v, k: np.array([1, .85, .45, 0])[k])
    skin = solid('tomato', np.array([(r * .90, h - .0006), (r * .965, h - .0020), (r, h * .72), (r * 1.005, h * .4), (r * .96, .002), (0, .0)]), 34, lob)
    top = lambda P: P[:, 2] - h
    out = [face, skin]
    for k in range(4):
        a0 = k * math.pi / 2 + .30 + turn
        t = np.linspace(-1, 1, 4)
        w = .56
        arc = [np.array([math.sin(a0 + w * u), math.cos(a0 + w * u)]) * r * (.79 - .06 * abs(u) ** 3) for u in t] + [np.array([math.sin(a0 + .52 * w * u), math.cos(a0 + .52 * w * u)]) * r * .36 for u in (.8, -.8)]
        poly = np.array(arc)
        c = np.array([math.sin(a0), math.cos(a0)]) * r * .60
        out.append(decal('gel', top, (c[0], c[1], h + .05), (0, 0, -1), rounded(poly - c, .0100, 3), .0024, up=(0, 1, 0)))
        for q, (da, rr) in enumerate(((-.27, .66), (.05, .54), (.30, .68))):
            p = np.array([math.sin(a0 + da), math.cos(a0 + da)]) * r * rr
            v, f, _, _ = revolve(lambda _: [(0, .0030), (.0042, -.0004)], 8, squash=.62)
            if LIGHT[0]:                                            # two triangles
                v, f = np.array([(-.0044, 0, .0010), (0, -.0030, .0010), (.0044, 0, .0010), (0, .0030, .0010)]), np.array([(0, 1, 2), (0, 2, 3)])
            v = v @ sdf.rot((0, 0, 1), -(a0 + da)).T + V(p[0], p[1], h + .0022)
            out += keep([P_('seed', v, f)]) if LIGHT[0] else [P_('seed', v, f)]
    return out


def tomato_cut():
    """three rounds leaning on each other, faces to the player"""
    out = []
    for x, y, z, tx, ty, turn in ((-.0565, .034, .004, .50, .0, .2), (.0565, .028, .000, .46, .0, .9), (-.004, -.038, .034, .40, .0, .5)):
        R = sdf.rot((1, 0, 0), tx) @ sdf.rot((0, 1, 0), ty)
        s = place(tomato_slice(turn), R)
        lo = min(p.v[:, 2].min() for p in s)
        out += place(s, np.eye(3), (x, y, z - lo))
    return out


# ------------------------------------------------------------------ shiitake
CAP = np.array([(0, .1360), (.026, .1330), (.052, .1215), (.074, .1010), (.0865, .0790), (.0880, .0660), (.0840, .0590), (.0770, .0600), (.0730, .0650)])


def _wob(v):
    a, r = np.arctan2(v[:, 0], -v[:, 1]), np.hypot(v[:, 0], v[:, 1])
    k = 1 + (.030 * np.cos(2 * a + .6) + .018 * np.cos(3 * a + 2)) * smoothstep(.02, .08, r)
    return np.stack([v[:, 0] * k, v[:, 1] * k, v[:, 2] - (.0040 * np.cos(2 * a + 1.5) + .0030 * np.cos(5 * a)) * smoothstep(.03, .085, r)], 1)


def star_poly(L, w, n=6, turn=.2):
    """six fat petals: the star a cook cuts into the cap"""
    pts = []
    for k in range(n):
        a = k * math.tau / n + turn
        d, s = V(math.cos(a), math.sin(a), 0)[:2], V(-math.sin(a), math.cos(a), 0)[:2]
        pts += [d * L * x + s * L * y for x, y in ((.50, -.125), (.80, -.112), (.93, -.078), (.99, -.028), (.99, .028), (.93, .078), (.80, .112), (.50, .125))]
        a += math.pi / n
        pts.append(np.array([math.cos(a), math.sin(a)]) * w)
    return np.array(pts)


def mushroom_raw():
    cap = solid('cap', curve(CAP, 14), 44, _wob, mix=lambda v, r: smoothstep(.088, .064, v[:, 2]) ** 1.1)
    f = unwarp(_wob, lambda P: sdf.poly2d(np.stack([np.hypot(P[:, 0], P[:, 1]), P[:, 2]], 1), np.vstack([curve(CAP, 40), [(0, .066)]])))
    d = unit(V(-.06, -.30, 1))
    out = [cap, decal('cut', f, V(0, 0, .08) + d * .15, -d, star_poly(.058, .0190), .0046, lambda v, r: .45 * smoothstep(.65, 0, r), (.33, .66), up=(0, 1, 0))]
    for x, y, s, t in ((.95, .20, .0075, .4), (-.98, .05, .0065, 1.2), (.35, 1.00, .0080, 2.0), (-.50, .90, .0055, .2), (.90, -.72, .0060, 2.4), (-.80, -.75, .0050, .8)):
        e = unit(V(x, y, .75))
        out.append(decal('capRim', f, V(0, 0, .07) + e * .15, -e, oval(s, s * .6, t), .0009))
    M = 44                                                          # gills: pleats from the rim to the stem
    a = np.arange(M) / M * math.tau
    rows = [np.stack([np.sin(a) * r, -np.cos(a) * r, z + (np.arange(M) % 2) * dz], 1) for r, z, dz in ((.0790, .0630, .000), (.0620, .0610, .0075), (.0300, .0640, .0080))]
    v, fa, n = grid(np.stack(rows, 1), True)
    if (np.cross(v[fa[:, 1]] - v[fa[:, 0]], v[fa[:, 2]] - v[fa[:, 0]])[:, 2]).sum() > 0:
        fa, n = fa[:, ::-1], -n
    out.append(P_('gill', _wob(v), fa, n, np.tile([.15, .0, .35], M) + np.repeat(np.arange(M) % 2, 3) * np.tile([.2, .75, .6], M)))
    bend = lambda v: v + V(.010, -.004, 0) * ((1 - v[:, 2] / .07) ** 2)[:, None]
    out.append(solid('stem', curve(np.array([(.0240, .0680), (.0235, .0500), (.0265, .0300), (.0320, .0130), (.0290, .0020), (0, .0)]), 8), 16, bend, mix=lambda v, r: .75 * smoothstep(.040, .066, v[:, 2]) + .45 * smoothstep(.014, .0, v[:, 2])))
    return out


def _outline_mushroom():
    """half outline of a mushroom cut lengthwise, mirrored: (x, z), and which points are skin"""
    h = np.array([(0, .092), (.022, .0900), (.045, .0800), (.062, .0630), (.0705, .0440), (.0690, .0330), (.0590, .0285), (.0440, .0330), (.0270, .0360), (.0195, .0290), (.0185, .0120), (.0215, -.0080), (.0200, -.0220), (.0100, -.0290)])
    skin = np.array([1., 1, 1, 1, 1, 1, .5, 0, 0, 0, 0, 0, 0, 0])
    g = sdf.bezier(np.c_[np.vstack([h, [(0, -.0300)]]), np.r_[skin, 0]], 29)                    # rounder than its control points
    g[[0, -1], 0] = 0
    return np.vstack([g[:, :2], g[-2:0:-1, :2] * [-1, 1]]), np.r_[g[:, 2], g[-2:0:-1, 2]] > .45


def mushroom_slice(t=.020):
    """a slab cut lengthwise: the outline everyone knows, brown skin on the cap, gills as a dark arc"""
    p, skin = _outline_mushroom()
    N, c = len(p), np.array([0, .052])                              # sees the whole outline, or the fan would fold
    nx = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)); nx = np.stack([-nx[:, 1], nx[:, 0]], 1)
    nx = nx if (nx * (p - c)).sum() > 0 else -nx
    y = lambda q, d: np.stack([q[:, 0], np.full(len(q), d), q[:, 1]], 1)
    inset = (.0045 + .0050 * skin)[:, None]                                       # the skin shows as a band on the cut face too
    rows = [y(p - nx * inset, 0), y(p - nx * .0014, .0012), y(p, .0050), y(p, t - .0050), y(p - nx * inset, t)]
    v = np.vstack([[(0, 0, c[1])], *rows, [(0, t, c[1])]])
    f = [(0, 1 + i, 1 + (i + 1) % N) for i in range(N)]
    for k in range(4):
        a, b = 1 + k * N, 1 + (k + 1) * N
        f += [q for i in range(N) for j in ((i + 1) % N,) for q in ((a + i, b + i, b + j), (a + i, b + j, a + j))]
    e = 1 + 4 * N
    f += [(len(v) - 1, e + (i + 1) % N, e + i) for i in range(N)]
    f = np.array(f)
    q = v - v.mean(0)
    if np.einsum('ij,ij->', q[f[:, 0]], np.cross(q[f[:, 1]], q[f[:, 2]])) < 0:
        f = f[:, ::-1]
    # the skin is its own band of faces, so its edge is crisp
    onskin = np.r_[0, np.tile(skin, 5), 0] > .4
    rim = np.r_[False, np.zeros(N, bool), np.ones(3 * N, bool), np.zeros(N, bool), False] | np.r_[False, np.ones(5 * N, bool), False]
    band_ = (onskin & rim)[f].all(1) & (f != 0).all(1) & (f != len(v) - 1).all(1)
    n = normals(v, f, weld=True)
    out = []
    for slot, sel, m in (('cut', ~band_, .0), ('cap', band_, .0)):
        ids, g = np.unique(f[sel], return_inverse=True)
        out.append(P_(slot, v[ids], g.reshape(-1, 3), n[ids], np.full(len(ids), m)))
    front = lambda P: P[:, 1]
    for s in (1, -1):
        c = sdf.bezier([(.0560, .0385), (.0440, .0435), (.0330, .0456), (.0215, .0450)], 9)              # a brush stroke: thick in the middle, pointed ends
        u = unit(np.gradient(c, axis=0)); w = .0030 * np.sqrt(np.clip(1 - np.linspace(-1, 1, 9) ** 2, 0, 1))[:, None]
        k = np.stack([-u[:, 1], u[:, 0]], 1)
        g = np.vstack([c + k * w, (c - k * w)[-2:0:-1]]) * [s, 1]
        m = g.mean(0)
        out.append(decal('gillDark', lambda P: -P[:, 1], (m[0], -.05, m[1]), (0, 1, 0), (g - m) * [1, 1], .0012, up=(0, 0, 1)))
    return out


def mushroom_cut():
    out = []
    for x, y, lean, yaw, roll, lift in ((-.058, .052, 1.02, .16, .0, .000), (.058, .046, 1.02, -.16, .0, .000), (.000, -.004, 1.02, .0, .0, .034)):
        R = sdf.rot((0, 0, 1), yaw) @ sdf.rot((1, 0, 0), -lean) @ sdf.rot((0, 1, 0), roll)
        s = place(mushroom_slice(), R, s=.84)
        lo = min(p.v[:, 2].min() for p in s)
        out += place(s, np.eye(3), (x, y - .02, lift - lo))
    return out


# ------------------------------------------------------------------ egg
def egg_raw():
    t = np.linspace(0, math.pi, 14)
    prof = np.stack([.0600 * np.sin(t) * (1 - .115 * np.cos(t)), .0735 * np.cos(t)], 1)
    R = sdf.rot((0, 1, 0), .16) @ sdf.rot((1, 0, 0), -.10)
    body = solid('shell', prof, 36, mix=lambda v, r: .85 * smoothstep(-.012, -.074, v[:, 2]))
    f = lambda P: sdf.poly2d(np.stack([np.hypot(P[:, 0], P[:, 1]), P[:, 2]], 1), np.vstack([prof, [(0, 0)]]))
    out = [body]
    rng = np.random.default_rng(5)
    for i in range(15):                                                       # freckles, thicker towards the round end
        a, z, s = i * 2.4 + rng.uniform(-.4, .4), .85 - 1.45 * ((i + .5) / 15) ** .9, rng.uniform(.0018, .0040)
        e = unit(V(math.sin(a), -math.cos(a), z))
        out.append(decal('freckle', f, e * .15, -e, oval(s * 1.2, s, n=10), .0003))
    out = place(out, R)
    lo = min(p.v[:, 2].min() for p in out)
    return place(out, np.eye(3), (0, 0, -lo))


def egg_cooked():
    E = loop([(0, .083), (35, .096), (70, .082), (105, .094), (140, .100), (175, .084), (210, .092), (245, .101), (280, .085), (315, .089), (340, .078)], 9)
    crisp = lambda a: .0016 * np.sin(np.radians(a) * 11 + .4) + .0012 * np.sin(np.radians(a) * 17 + 1)
    yc = V(.012, -.010, 0)

    def lat(P):
        a = np.degrees(np.arctan2(P[:, 0], -P[:, 1])) % 360
        return np.hypot(P[:, 0], P[:, 1]) - E(a) - crisp(a)

    def white(P):
        l = lat(P)
        near = np.hypot(P[:, 0] - yc[0], P[:, 1] - yc[1])
        a = np.arctan2(P[:, 0], -P[:, 1])
        t = .0105 + .0050 * np.exp(-((l + .014) / .010) ** 2) + .0130 * smoothstep(.066, .030, near)
        for x, y, s, h in ((-.055, .030, .013, .006), (.050, .052, .015, .006), (-.030, -.058, .011, .005), (.066, -.030, .010, .005)):
            t = t + h * np.exp(-((P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2) / s ** 2)
        lift = (.0035 + .0035 * np.cos(3 * a + 1)) * smoothstep(-.022, 0, l)                 # crisp edge curls up in places
        return pad(P[:, 2] - lift, l, t, .0065) * .9

    def fry(P, n):
        a = np.arctan2(P[:, 0], -P[:, 1])
        k = np.clip(.62 + .4 * np.cos(4 * a + 1) * np.cos(7 * a + 2) + .2 * np.cos(11 * a), .15, 1)
        return smoothstep(-.005 - .018 * k, .001, lat(P)) * (.6 + .4 * k)
    w = sculpt('white', 'body', 'food', 'food', 'white', white, (-.12, -.12, -.004), (.12, .12, .045), 1000, h=.0016, cut=lambda P: P[:, 2] < .0012, slot2='crisp', mix=fry)
    y = solid('yolk', curve(np.array([(0, .0265), (.014, .0250), (.027, .0185), (.0350, .0080), (.0365, .0010), (.0345, -.0050)]), 8), 32, O=yc + V(0, 0, .0200), mix=lambda v, r: .9 * smoothstep(.016, .0, v[:, 2]))
    yf = lambda P: sdf.ellipsoid(P, yc + V(0, 0, .0200), (.0365, .0365, .0265))
    e = unit(V(-.45, -.35, 1))
    out = [w, y, decal('light', yf, yc + V(0, 0, .02) + e * .1, -e, oval(.0075, .0032, n=16), .0008, up=(-.5, 1, 0))]
    for x, yy, s in ((-.040, -.020, .0030), (-.050, -.004, .0022), (-.032, .040, .0028), (.045, .036, .0026), (.020, -.056, .0030), (.052, -.040, .0022), (.062, .004, .0024)):
        g = lambda P: np.minimum(white(P), yf(P))
        out.append(decal('pepper', g, (x, yy, .09), (0, 0, -1), oval(s, s * .8, x * 40, 8), .0012, up=(0, 1, 0)))
    return out


ITEMS = dict(item_tomato_raw=tomato_raw, item_tomato_cut=tomato_cut, item_mushroom_raw=mushroom_raw, item_mushroom_cut=mushroom_cut, item_egg_raw=egg_raw, item_egg_cooked=egg_cooked)
FLAT = ('freckle', 'pepper', 'light', 'seed', 'gillDark', 'capRim', 'oil')


def seen(v, f, rays=40, low=30, block=None, at=((1 / 3, 1 / 3, 1 / 3), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8))):
    """faces a camera above the table can ever see: the game looks down at food, so the rest is left out of the light version.
    block = the faces that can hide others, when some are only paint on a surface"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(v.tolist(), (f if block is None else f[block]).tolist())
    i = np.arange(rays) + .5
    z = math.sin(math.radians(low)) + (1 - math.sin(math.radians(low))) * i / rays
    a = math.pi * (1 + 5 ** .5) * i
    D = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], 1)
    T = v[f]
    n = unit(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]))
    out = np.zeros(len(f), bool)
    for w in at:
        c = np.einsum('k,ikj->ij', np.array(w), T) + n * 2e-4
        for k in np.where(~out)[0]:
            o = Vector(c[k])
            out[k] = any(tree.ray_cast(o, Vector(d), 1.0)[0] is None for d in D[D @ n[k] > .02])
    return out


FINE_AT = [(a / 12, b / 12, 1 - (a + b) / 12) for a in range(1, 12, 3) for b in range(1, 12 - a, 3)] + [(.96, .02, .02), (.02, .96, .02), (.02, .02, .96), (.49, .49, .02), (.49, .02, .49), (.02, .49, .49)]      # big flat faces need a closer look


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'foods.glb')
    from dishes import DISHES
    from wares import WARES, PLACES, STAND
    import fried, pizza
    NEW = {**pizza.PIZZA, **fried.FRIED}
    OLD = {**ITEMS, **DISHES, **WARES}
    only = os.environ.get('FOODS')                                  # FOODS=dish,ware python3 foods.py out/x.glb : a few of them, for a quick look
    parts, light, info = [], [], {}

    def bake(ps):
        bake_ao([p for p in ps if p.slot not in FLAT or p.var == 'thick'], ps, 80, .10)      # paint casts no shade; a block of cheese in the same colour does
        v, f, n, col, b = [], [], [], [], 0
        for p in ps:
            if p.slot == 'rice':                                    # steamed rice glows: light passes between the grains
                p.ao = 1 - (1 - p.ao) * .5
            if p.slot == 'pepper' and p.var == 'thick' and len(p.v) > 60:      # charcoal is darker than any colour we have
                p.ao = p.ao * .25
            if p.var == 'deep':                                     # what shows between the curls of mince
                p.ao = p.ao * .30
            if p.slot == 'greens':                                  # thin leaves let light through
                p.ao = 1 - (1 - p.ao) * .70
            v.append(p.v); n.append(p.n); f.append(p.f + b); b += len(p.v)
            col.append(np.stack([p.ao, np.full(len(p.v), SLOTS.index(p.slot) / 63), p.mix, np.full(len(p.v), p.name != 'keep')], 1))      # alpha 0 = keep as it is
        return np.vstack(v), np.vstack(f), np.vstack(n), np.vstack(col)

    for name, make in {**OLD, **NEW}.items():
        if only and not name.startswith(tuple(only.split(','))):
            continue
        v, f, n, col = bake(make())
        q = Part(name, 'body', 'food', 'food', '', v, f, n)
        q.color, q.extras = col[:, :3], dict(item=name)
        parts.append(q)
        LIGHT[0] = True
        v, f, n, col = bake(make())
        LIGHT[0] = False
        ids, g = np.unique(f[seen(v, f, **({} if name in OLD else dict(at=FINE_AT)))], return_inverse=True)      # what lite.mjs starts from
        w = Part(name, 'body', 'food', 'food', '', v[ids], g.reshape(-1, 3), n[ids])
        w.color, w.extras = col[ids], q.extras
        light.append(w)
        info[name] = dict(tris=len(q.f), size=[round(float(x), 3) for x in np.ptp(q.v, 0)], floor=round(float(q.v[:, 2].min()), 4))
        print(name, info[name], flush=True)
    write_glb(out, parts)
    write_glb(out.replace('.glb', '_seen.glb'), light)
    if 'ware_rack' in info:                                         # where the game puts single plates (ware_plate): glTF position, and the turn around X
        info['ware_rack'].update(hold=[[round(float(q), 4) for q in (p[0], p[2], -p[1])] for p in PLACES], tilt=round(math.degrees(STAND), 1))
    book = {'tomato': ['item_tomato_raw'], 'tomato+': ['item_tomato_cut'], 'mushroom': ['item_mushroom_raw'], 'mushroom+': ['item_mushroom_cut'], 'egg': ['item_egg_raw'], 'grill(egg)': ['item_egg_cooked'], **pizza.book(), **fried.BOOK}
    for name, y in pizza.LIFT.items():
        if name in info:
            info[name]['lift'] = y                                  # how high it sits on the game's plate (ware_plate at 1.2)
    json.dump(dict(slots=SLOTS, palette=PAL, blend=BLEND, gloss=GLOSS, items=info, parts=book), open(out.replace('.glb', '.json'), 'w'), indent=1)
    print('FOODS', len(parts), 'TRIS', sum(i['tris'] for i in info.values()))


if __name__ == '__main__':
    import foods                                                    # one copy of this module, shared with dishes.py and wares.py
    foods.main()
