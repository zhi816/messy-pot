"""Finished dishes and their tableware, same clay-toy finish as foods.py (which builds and exports them).

    dish_braised_pork_rice   small rice bowl, blue brush strokes
    dish_tomato_soup         wide two-handled soup bowl, grey-green
    dish_stir_fried_greens   shallow plate, warm brown edge
    ware_ricebowl / ware_soupbowl / ware_plate     the same three, empty

Sizes follow the dishes already in the game: bowls about .27 wide, plate about .34.  Bottom centre at the origin, front = -Y.
"""
from doll_body import *
from chef_body import normals
from foods import LIGHT, P_, place, keep, decal, solid, oval, tomato_slice


# ------------------------------------------------------------------ tools
def banded(v, f, n, row, slots, mix=None):
    """one smooth surface, several colours: slots[k] paints the strip between row k and k + 1"""
    k = row[f].min(1)
    out = []
    for s in dict.fromkeys(slots):
        sel = np.isin(k, [i for i, q in enumerate(slots) if q == s])
        if sel.any():
            ids, g = np.unique(f[sel], return_inverse=True)
            out.append(P_(s, v[ids], g.reshape(-1, 3), n[ids], None if mix is None else mix(s, v[ids], row[ids])))
    return out


def pottery(prof, slots, seg=48, mix=None):
    prof = np.asarray(prof, float)
    if LIGHT[0]:                                                    # same outline, only the rows that carry the shape or a change of colour
        rim = int(prof[:, 0].argmax())                              # highest and widest point both stay: they are the lip everyone sees
        at = sorted({0, 3, 5, 6, int(prof[:, 1].argmax()), rim, len(prof) - 1} | {i for i in range(1, len(slots)) if slots[i] != slots[i - 1]})
        prof, slots, seg = prof[at], [slots[i] for i in at[:-1]], 24
    v, f, n, (_, row) = revolve(lambda _: prof, seg)
    return (keep if LIGHT[0] else list)(banded(v, f, n, row, slots, mix))


def loft(rings):
    """(rows, around, 3) -> closed skin"""
    v, f, n = grid(np.swapaxes(np.asarray(rings), 0, 1), True)
    q = v - v.mean(0)
    if np.einsum('ij,ij->', q[f[:, 0]], np.cross(q[f[:, 1]], q[f[:, 2]])) < 0:
        f, n = f[:, ::-1], -n
    return v, f, n, np.tile(np.arange(np.shape(rings)[0]), np.shape(rings)[1])


# ------------------------------------------------------------------ tableware
RICE_IN = [(0, .0240), (.036, .0245), (.070, .0360), (.100, .0620), (.1190, .0940), (.1250, .1120)]
RICE_OUT = [(.1335, .1115), (.1295, .0960), (.1140, .0620), (.0860, .0330), (.0590, .0190)]
FOOT = [(.0570, .0175), (.0565, .0020), (.0540, .0), (.0470, .0), (.0450, .0080), (0, .0085)]


def _pot(inner, outer, foot, rim, line, body, seg, lip=.0035, k_in=8, k_out=8, stripe=(.80, .72)):
    """inside glaze, rolled rim, outside glaze with one painted line, bare clay foot"""
    a, b = curve(np.array(inner), k_in), curve(np.array(outer), np.r_[0, .10, 1 - stripe[0], 1 - stripe[1], np.linspace(.42, 1, k_out - 4)])
    m = (a[-1] + b[0]) / 2
    top = [m + V(-.0022, lip * .85), m + V(.0, lip * 1.1), m + V(.0022, lip * .85)]
    prof = np.vstack([a, top, b, foot])
    s = ['glaze'] * (len(a) - 2) + [rim] * 5 + [body, line] + [body] * (len(b) - 4) + ['clay'] * len(foot)
    return prof, s


def shape_of(prof):
    """the pot as a formula, so painted marks lie on the glaze"""
    return lambda P: sdf.poly2d(np.stack([np.hypot(P[:, 0], P[:, 1]), P[:, 2]], 1), prof)


def shade(s, v, r):
    """glaze runs a little darker towards the foot"""
    return .75 * smoothstep(.070, .014, v[:, 2]) if s in ('glazeOut', 'sage') else np.zeros(len(v))


def ricebowl():
    prof, s = _pot(RICE_IN, RICE_OUT, FOOT, 'indigo', 'indigo', 'glazeOut', 52)
    out = pottery(prof, s, 52, shade)
    f = shape_of(prof)
    for k in range(13):                                             # one round of brush marks: a drop leaning left, a dot beside it
        a = k * math.tau / 13 + .12
        d = V(math.sin(a), -math.cos(a), 0)
        t = np.linspace(0, math.tau, 14, endpoint=False)
        drop = np.stack([.0092 * np.sin(t) * (1 - .55 * np.cos(t)) * .80, .0165 * np.cos(t)], 1)
        c, q = math.cos(.38), math.sin(.38)
        out.append(decal('indigo', f, d * .25 + V(0, 0, .0690), -d, drop @ np.array([[c, q], [-q, c]]) * 1.12, .0011, mids=(.5,)))
        a += math.tau / 26
        d = V(math.sin(a), -math.cos(a), 0)
        out.append(decal('indigo', f, d * .25 + V(0, 0, .0650), -d, oval(.0040, .0040, n=9), .0010))
    return out


SOUP_IN = [(0, .0190), (.050, .0195), (.090, .0300), (.1180, .0540), (.1310, .0800), (.1350, .0940)]
SOUP_OUT = [(.1430, .0935), (.1395, .0790), (.1250, .0480), (.0950, .0230), (.0660, .0145)]


def soupbowl():
    prof, s = _pot(SOUP_IN, SOUP_OUT, np.array(FOOT) * [1.14, .85], 'glaze', 'sageDark', 'sage', 52, stripe=(.76, .70))
    out = pottery(prof, s, 52, shade)
    for q in (1, -1):                                               # two ear handles, fat and round
        c = sdf.bezier([(q * .1335, -.0300, .0735), (q * .1540, -.0260, .0775), (q * .1620, 0, .0790), (q * .1540, .0260, .0775), (q * .1335, .0300, .0735)], 13)
        if LIGHT[0]:
            c = c[::2]
        v, f, n = sweep(c, np.repeat(V(0, 0, 1)[None], len(c), 0), .0090, .0066, 6 if LIGHT[0] else 10)
        out += (keep if LIGHT[0] else list)([P_('sage', v, f, n)])
    return out


PLATE = [(0, .0110), (.060, .0112), (.100, .0135), (.1300, .0190), (.1540, .0262), (.1615, .0290)]


def plate():
    a = curve(np.array(PLATE), 9)
    prof = np.vstack([a, [(.1650, .0318), (.1685, .0306), (.1690, .0278), (.1650, .0245), (.1500, .0175), (.1200, .0085), (.0980, .0050), (.0960, .0), (.0880, .0), (.0860, .0040), (0, .0045)]])
    s = ['glaze'] * 8 + ['caramel'] * 4 + ['glazeOut'] * 3 + ['clay'] * 6
    return pottery(prof, s, 56, lambda q, v, r: .55 * smoothstep(.118, .158, np.hypot(v[:, 0], v[:, 1])) if q == 'glaze' else np.zeros(len(v)))


# ------------------------------------------------------------------ garnish
def herb(L=.030, turn=0.0, cup=.25, slot='herb', lobes=3):
    """a coriander leaflet: three soft lobes on a short stalk, lying in the xy plane, tip towards +y"""
    t = np.linspace(0, math.tau, 40, endpoint=False)
    r = .52 + .30 * np.abs(np.cos(lobes * .5 * t)) ** .7 + .05 * np.cos(lobes * 3 * t)
    r *= 1 - .45 * np.exp(-((t - math.pi) / .5) ** 2)
    p = np.stack([np.sin(t) * r, np.cos(t) * r], 1) * L * .62
    hgt = lambda q: cup * (np.hypot(q[:, 0], q[:, 1]) ** 2) / L - .12 * np.abs(q[:, 0])
    rows = [np.c_[p * k, hgt(p * k) + .0016] for k in (.02, .5, .9)] + [np.c_[p, hgt(p)], np.c_[p * .9, hgt(p * .9) - .0016], np.c_[p * .02, hgt(p * .02) - .0016]]
    v, f, n, row = loft(rows)
    vein = np.abs(np.sin(lobes * .5 * np.arctan2(v[:, 0], v[:, 1])))
    c = np.array([(0, -L * .20, .0), (0, -L * .55, .0), (.002, -L * .95, -.003)])
    sv, sf, sn = sweep(sdf.bezier(c, 5), np.repeat(V(0, 0, 1)[None], 5, 0), .0017, .0014, 6)
    R = sdf.rot((0, 0, 1), turn)
    return place([P_(slot, v, f, n, .55 * (1 - smoothstep(0, .5, vein)) * (row < 3)), P_(slot, sv, sf, sn, np.full(len(sv), .7))], R)


# ------------------------------------------------------------------ braised pork rice
def cube(w, d, h, r=.0045, layers=(('skin', .16), ('fat', .22), ('lean', .62))):
    """a die of pork belly: skin, a glassy layer of fat, lean meat"""
    p = rounded([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], r, 3)
    if LIGHT[0]:                                                    # a plain box, its soft edges faked by the normals
        q = np.array([(-w, -d), (w, -d), (w, d), (-w, d)]) * .485
        z = h / 2 - np.cumsum([0] + [k for _, k in layers]) * h
        v, f, n, row = loft([q[:, [0, 1, 1]] * [1e-6, 1e-6, 0] + [0, 0, z[0]]] + [np.c_[q, np.full(4, k)] for k in z] + [q[:, [0, 1, 1]] * [1e-6, 1e-6, 0] + [0, 0, z[-1]]])
        return keep(banded(v, f, n, row, [layers[0][0]] + [k for k, _ in layers] + [layers[-1][0]]))
    slots, z = [], h / 2
    rows = [(0, h / 2 + .0008), (.62, h / 2 + .0004), (1 - r / w * .9, h / 2 - r * .25), (1, h / 2 - r)]
    slots = [layers[0][0]] * 3
    for name, q in layers:
        z -= q * h
        rows.append((1 + (.035 if name == 'fat' else 0), max(z, -h / 2 + r)))
        slots.append(name)
    rows += [(1 - r / w * .9, -h / 2 + r * .25), (0, -h / 2)]
    slots += [layers[-1][0]] * 2
    v, f, n, row = loft([np.c_[p * max(k, 1e-6), np.full(len(p), z)] for k, z in rows])
    return banded(v, f, n, row, slots)


def rice_top(P):
    """height of the rice above the table"""
    r = np.hypot(P[:, 0], P[:, 1])
    return .1200 + .030 * (1 - np.clip(r / .124, 0, 1) ** 2.2) - .016 * smoothstep(.110, .125, r)


def braised_pork_rice():
    out = ricebowl()
    rng = np.random.default_rng(11)
    heap = solid('rice', np.array([(r, rice_top(np.array([[r, 0, 0]]))[0]) for r in np.r_[np.linspace(0, .108, 8), .112, .1150, .1180, .1205, .1235]] + [(.116, .085)]), 40, mix=lambda v, r: np.full(len(v), .75))
    if LIGHT[0]:                                                    # as round as the bowl around it, or the blue inside shows through at the corners
        heap = keep([solid('rice', np.array([(r, rice_top(np.array([[r, 0, 0]]))[0]) for r in (0, .045, .080, .108, .1165, .1250)]), 24, mix=lambda v, r: np.full(len(v), .45))])[0]
    out.append(heap)
    # the meat sits a little to the front right and runs down over the edge of the rice
    C = V(.014, -.016, 0)
    E = loop([(0, .086), (30, .080), (62, .092), (95, .079), (130, .076), (165, .066), (200, .072), (235, .066), (270, .074), (300, .070), (330, .083)], 7)

    def lat(P):
        q = P - C
        return np.hypot(q[:, 0], q[:, 1]) - E(np.degrees(np.arctan2(q[:, 0], -q[:, 1])) % 360)

    def sauce(P):
        l = lat(P)
        t = .0085 + .0050 * np.exp(-((l + .012) / .010) ** 2) + .010 * smoothstep(-.02, -.07, l)
        return pad(P[:, 2] - rice_top(P), l, t, .0050) * .85
    out.append(sculpt('sauce', 'body', 'food', 'food', 'sauce', sauce, (-.10, -.13, .088), (.13, .09, .183), 950, h=.0022, cut=lambda P: P[:, 2] - rice_top(P) < .0010, slot2='sauceThin', mix=lambda P, n: smoothstep(-.014, .001, lat(P))))
    # single grains wherever the rice shows, thrown until no gap is left for another one
    C2 = rng.uniform(-.123, .123, (30000, 2))
    C2 = C2[np.hypot(*C2.T) < .1228]
    C2 = np.c_[C2, rice_top(C2) + .0015]
    C2 = C2[sauce(C2) > .0012]                                      # right up to the edge of the sauce
    got = np.zeros((0, 3))
    for q in C2:                                                    # apart in space, not as seen from above: the rice falls away steeply at the rim
        if not len(got) or np.linalg.norm(got - q, axis=1).min() > (.0133 if LIGHT[0] else .0072):
            got = np.vstack([got, q])
    for q in got[:, :2]:
        p = V(*q, 0)
        p[2] = rice_top(p[None])[0] + .0010
        n = unit(V(*[(rice_top(p[None] - q) - rice_top(p[None] + q))[0] / .004 for q in np.eye(3)[:2] * .002], 1))
        if LIGHT[0]:                                                # two triangles a grain, lying on the rice
            B = basis(unit(n + rng.normal(size=3) * .10), unit(rng.normal(size=3)))
            v = np.array([(0, -.0110, 0), (.0054, .0012, .0), (0, .0110, 0), (-.0054, -.0012, .0)]) + V(0, 0, .0016)
            out += keep([P_('rice', v @ B.T + p, np.array([(0, 1, 2), (0, 2, 3)]), unit(np.tile(n, (4, 1)) + (v * [60, 30, 0]) @ B.T), np.full(4, rng.uniform(0, .22)))])
            continue
        B = basis(unit(n + rng.normal(size=3) * .16), unit(rng.normal(size=3)))
        v, f, n = ball((0, 0, 0), (.0046, .0098, .0040), 6, 5)
        up = v[f].mean(1)[:, 2] > -.0012
        ids, f = np.unique(f[up], return_inverse=True)
        out.append(P_('rice', v[ids] @ B.T + p, f.reshape(-1, 3), n[ids] @ B.T, np.full(len(ids), rng.uniform(0, .22))))
    top = lambda x, y: sdf.march(lambda P: np.minimum(sauce(P), P[:, 2] - rice_top(P)), V(x, y, .25)[None], V(0, 0, -1)[None], .3)[0, 2]
    spots = [(.000, .62, 0), (.95, .66, 0), (1.95, .64, 0), (2.95, .60, 0), (3.95, .62, 0), (5.05, .60, 0), (.45, .36, .002), (1.60, .33, .003), (2.80, .34, .002), (4.00, .33, .003), (5.30, .34, .002),
             (.05, .05, .012), (.52, .90, -.003), (5.70, .92, -.003), (1.45, .93, -.002), (3.50, .16, .014)]
    for a, r, dz in spots:
        w = rng.uniform(.0225, .0275)
        e = E(math.degrees(a) % 360) * r
        x, y = C[0] + math.sin(a) * e, C[1] - math.cos(a) * e
        n = unit(V(x * 3.0, y * 3.0, .24))
        R = basis(n, unit(V(math.cos(a * 3 + r), math.sin(a * 3 + r), .2))) @ sdf.rot((1, 0, 0), rng.choice([0, math.pi / 2, math.pi / 2, -math.pi / 2]) + rng.uniform(-.2, .2)) @ sdf.rot((0, 0, 1), rng.uniform(-.5, .5))
        out += place(cube(w, w * rng.uniform(.88, 1.05), w * rng.uniform(.80, .95)), R, (x, y, top(x, y) + w * .26 + dz))
    # two half moons of pickled radish and a sprig of coriander
    t = np.linspace(-math.pi / 2, math.pi / 2, 13)
    moon = np.vstack([np.stack([np.sin(t) * .034, np.cos(t) * .034], 1), [(.017, -.0008), (0, -.0012), (-.017, -.0008)]])
    rows = [np.c_[moon * k + [0, .013 * (1 - k)], np.full(len(moon), z)] for k, z in ((.0, .0043), (.80, .0043), (.95, .0034), (1.0, .0010), (1.0, -.0010), (.95, -.0034), (.0, -.0040))]
    v, f, n, row = loft(rows)
    for x, y, lift, yaw, lean in ((-.074, .024, .010, .62, 1.05), (-.060, .056, .014, .35, 1.02)):
        R = sdf.rot((0, 0, 1), yaw) @ sdf.rot((1, 0, 0), lean)
        out += place([P_('radish', v, f, n, .8 * smoothstep(.024, .034, np.hypot(v[:, 0], v[:, 1])))], R, (x, y, rice_top(np.array([[x, y, 0.]]))[0] + lift - .004))
    for x, y, yaw, L, tip in ((.016, -.006, .5, .036, .30), (-.008, .008, 2.5, .031, .45), (.026, .018, -1.3, .030, .35)):
        out += place(herb(L), sdf.rot((0, 0, 1), yaw) @ sdf.rot((1, 0, 0), tip), (x, y, .1860))
    return out


# ------------------------------------------------------------------ tomato soup
def tomato_soup():
    out = soupbowl()
    z = .0800
    Rin = float(np.interp(z, *curve(np.array(SOUP_IN), 60)[20:].T[::-1]))
    out.append(solid('soup', np.array([(0, z), (.050, z), (.095, z), (Rin - .010, z + .0002), (Rin - .003, z + .0012), (Rin + .0006, z + .0034), (Rin - .006, z - .012)]), 48,
                     mix=lambda v, r: np.array([.0, .10, .30, .62, .90, 1, 1])[r]))
    flat = lambda P: P[:, 2] - z
    # cream poured in a slow spiral
    t = np.linspace(0, 1, 46)
    a = 2.2 + t * 8.6
    r = .010 + .062 * t ** .9
    c = np.stack([.004 + np.sin(a) * r, -.032 - np.cos(a) * r * .84, np.full(46, z + .0006)], 1)
    w = .0062 * np.sin(np.clip(t * 1.04 + .03, 0, 1) * math.pi) ** .55 + .0006
    v, f, n = sweep(c, np.repeat(V(0, 0, 1)[None], 46, 0), w, np.full(46, .0014), 6, span=80)
    out.append(P_('cream', v, f, n, np.full(len(v), .0)))
    for x, y, turn, tx, ty, rr, dz in ((-.058, .046, .2, .20, .16, .0415, .0030), (.010, .066, .9, .30, .0, .0425, .0105), (.070, .036, .5, .16, -.18, .0405, .0040)):     # three rounds of tomato, half sunk
        out += place(tomato_slice(turn, rr, .0145), sdf.rot((1, 0, 0), tx) @ sdf.rot((0, 1, 0), ty), (x, y, z - .0085 + dz))
    for x, y, yaw, L, tip in ((.014, -.020, .3, .044, .10), (-.016, -.026, 2.3, .037, .12), (.016, -.046, -1.9, .035, .08)):      # leaves float in the middle
        out += place(herb(L, cup=.16), sdf.rot((0, 0, 1), yaw) @ sdf.rot((1, 0, 0), tip), (x, y, z + .0058))
    rng = np.random.default_rng(4)
    for i in range(16):                                             # drops of oil along the edge
        a, r, s = i * 2.4 + .6, rng.uniform(.088, .120), rng.uniform(.0022, .0050)
        out.append(decal('oil', flat, (math.sin(a) * r, -math.cos(a) * r, z + .05), (0, 0, -1), oval(s, s * .92, n=10), .0007, up=(0, 1, 0)))
    return out


# ------------------------------------------------------------------ stir-fried greens
def leaf(pts, nrm, W=.026, stem=.0085, split=.42, ruffle=1.0, seed=0, rows=17, light=0.0):
    """pak choi: one skin from the fat pale stem to the round dark blade"""
    u = np.r_[np.linspace(0, split, 4)[:-1], split + (1 - split) * np.sin(np.linspace(0, 1, rows - 3) * math.pi / 2) ** .9]      # rows crowd towards the round tip
    at = lambda q: np.stack([np.interp(u, np.linspace(0, 1, 80), k) for k in sdf.bezier(q, 80).T], 1)
    c, N, T = at(pts), unit(at(nrm)), unit(at(np.gradient(sdf.bezier(pts, 5), axis=0)))
    N = unit(N - (N * T).sum(1, keepdims=True) * T)
    B = np.cross(T, N)
    s = np.clip((u - split) / (1 - split), 0, 1)
    w = stem * (1.15 - .30 * smoothstep(0, split, u)) * (1 - smoothstep(0, .35, s)) + W * np.sqrt(np.clip(1 - (1 - np.minimum(s / .52, 1)) ** 2, 0, 1)) * np.sqrt(np.clip(1 - np.clip((s - .52) / .505, 0, 1) ** 2.4, 0, 1)) * smoothstep(0, .30, s)
    h = np.interp(u, [0, split, split + .25, 1], [.0056, .0046, .0030, .0020])
    x = np.array([-1, -.80, -.42, -.10, 0, .10, .42, .80, 1, .55, 0, -.55])
    over = np.array([0, .75, .95, 1.0, 1.25, 1.0, .95, .75, 0, -.8, -1.0, -.8])
    blade = smoothstep(.02, .35, s)[:, None]
    wave = ruffle * .0052 * np.sin(u[:, None] * 13 + seed + (x > 0) * 1.7) * np.abs(x) ** 1.4 * blade * (1 - s[:, None] ** 3)
    dish = .0070 * np.abs(x)[None] ** 1.4 * blade + .0030 * x[None] ** 2 * (1 - blade)
    P = c[:, None] + B[:, None] * (w[:, None] * x)[..., None] + N[:, None] * (h[:, None] * over + wave + dish - .0022 * np.exp(-(x / .14) ** 2) * blade)[..., None]
    P = np.concatenate([c[:1, None] + np.zeros((1, len(x), 3)), P, c[-1:, None] + T[-1] * W * .03 + np.zeros((1, len(x), 3))])
    v, f, n, row = loft(P)
    col = np.repeat(np.arange(len(x)), len(P))
    U = np.r_[0, u, 1][row]
    S = np.r_[0, s, 1][row]
    rib = np.isin(col, (4, 10)) * (.85 - .70 * S)
    vein = .13 * (row % 2) * np.isin(col, (2, 6)) * (S > .1)
    edge = np.isin(col, (0, 8)) | (row >= len(u))                   # the rim catches the light like the leaf itself, and is a touch paler
    up = np.vstack([N[:1], N, N[-1:]])[row]
    n = np.where(edge[:, None], unit(n * .25 + up), n)
    return P_('greens', v, f, n, np.maximum(1 - smoothstep(split + .01, split + .13, U), np.maximum(rib, vein + light + .10 * edge)))


def stir_fried_greens():
    out = plate()
    rng = np.random.default_rng(7)
    H = lambda x, y: .0140 + .0400 * np.exp(-(np.hypot(x, y) / .072) ** 2.4)
    out.append(solid('juice', np.array([(0, .0150), (.090, .0158), (.108, .0172), (.114, .0168), (.112, .0140)]), 40, lambda v: v * np.c_[np.repeat((1 + .035 * np.sin(np.arctan2(v[:, 0], v[:, 1]) * 5 + 1))[:, None], 2, 1), np.ones(len(v))]))
    out.append(solid('greensDeep', np.array([(r, H(r, 0) - .003) for r in np.linspace(0, .086, 8)] + [(.084, .012)]), 26))
    # three layers, every leaf thrown its own way: (start angle, start radius, heading, length, lift, half width)
    for i, (a, r, hd, L, up, W) in enumerate((
            (.10, .020, .30, .106, .004, .033), (1.00, .022, 1.12, .098, .007, .031), (1.90, .020, 1.80, .106, .004, .034), (2.75, .020, 2.74, .098, .006, .032), (3.60, .020, 3.50, .104, .004, .033), (4.50, .022, 4.56, .100, .006, .033), (5.40, .020, 5.36, .106, .004, .032),
            (.20, .004, -.36, .094, .011, .030), (1.50, .004, .74, .092, .013, .029), (5.0, .004, 4.96, .090, .012, .029),
            (.55, -.034, .42, .104, .019, .032), (1.75, -.030, 1.52, .098, .021, .031), (3.05, -.032, 3.22, .100, .019, .031), (4.15, -.034, 4.05, .102, .021, .032), (5.25, -.030, 5.72, .102, .022, .031),
            (1.10, -.056, 1.05, .094, .033, .029), (3.60, -.052, 3.85, .096, .033, .030), (5.75, -.050, 6.20, .094, .036, .029))):
        d, e = V(math.sin(hd), -math.cos(hd), 0), V(math.cos(hd), math.sin(hd), 0)
        o = V(math.sin(a) * r, -math.cos(a) * r, 0)
        bend = rng.uniform(-.014, .014)
        pts, nr = [], []
        for u in np.linspace(0, 1, 5):
            p = o + d * L * u + e * bend * math.sin(u * math.pi)
            p[2] = max(H(p[0], p[1]) + up * (1 - .30 * u) + .004 * math.sin(u * math.pi), .0215)
            pts.append(p)
            nr.append(V(p[0] * 4.5, p[1] * 4.5, 1) + e * rng.uniform(-.34, .34))
        out.append(leaf(pts, nr, W, seed=i * 1.9, split=.34 + .10 * rng.uniform(), light=rng.choice([0, 0, .07, .14])))
    for x, y, q, L, z in ((.022, -.032, .9, .054, .088), (-.026, -.008, 2.4, .050, .090), (.012, .028, -.35, .052, .090), (-.040, -.062, .35, .046, .066), (.062, .006, 1.9, .044, .068)):     # cut stems on top
        d = V(math.cos(q), math.sin(q), 0)
        c = np.array([V(x, y, z) + d * L * (u - .5) - V(0, 0, 1) * .020 * (u - .5) ** 2 * 4 * .5 for u in np.linspace(0, 1, 7)])
        v, fa, n = sweep(c, np.repeat(V(0, 0, 1)[None], 7, 0), np.linspace(.0100, .0080, 7), np.linspace(.0062, .0050, 7), 10, cap=.25)
        out.append(P_('greens', v, fa, n, 1 - .35 * smoothstep(.2, .5, (v - V(x, y, z)) @ d / L)))
    f = lambda P: P[:, 2] - H(P[:, 0], P[:, 1]) - .031 * np.exp(-(np.hypot(P[:, 0], P[:, 1]) / .05) ** 2) - .008
    for x, y, s, q in ((-.022, -.048, .0135, .4), (.050, -.026, .0120, 1.6), (.012, .030, .0130, 2.8), (-.058, .018, .0120, 3.9), (.030, -.082, .0110, 5.0)):         # sliced garlic, fried at the edge
        v, fa, n, row = loft([np.c_[oval(s, s * .74, 0, 14) * k * np.c_[1 + .18 * np.cos(np.arange(14) / 14 * math.tau), np.ones(14)], np.full(14, h)] for k, h in ((.0, .0034), (.72, .0034), (.95, .0024), (1, .0004), (.9, -.0020), (.0, -.0024))])
        p, m = on_surface(f, (x, y, .2), (0, 0, -1))
        out += place([P_('garlic', v, fa, n, .85 * smoothstep(s * .55, s * 1.05, np.hypot(v[:, 0], v[:, 1])))], basis(unit(m + V(*rng.uniform(-.25, .25, 2), 0)), (math.cos(q), math.sin(q), .1)), p + m * .0040)
    for x, y, q in ((-.004, -.022, .5), (.064, .020, 1.9), (-.050, -.030, 3.0), (.020, .062, .9), (-.024, .044, 2.2), (.040, -.056, 4.1)):                               # rings of red chilli
        t = np.arange(12) / 12 * math.tau
        p, m = on_surface(f, (x, y, .2), (0, 0, -1))
        B = basis(unit(m + V(*rng.uniform(-.5, .5, 2), 0)), (math.cos(q), math.sin(q), .1))
        c = np.stack([np.cos(t) * .0076, np.sin(t) * .0066, t * 0], 1)
        v, fa, n = sweep(c, np.repeat(V(0, 0, 1)[None], 12, 0), .0021, .0036, 6, closed=True)
        out += place([P_('chilli', v, fa, n)], B, p + m * .0042)
    return out


DISHES = dict(dish_braised_pork_rice=braised_pork_rice, dish_tomato_soup=tomato_soup, dish_stir_fried_greens=stir_fried_greens, ware_ricebowl=ricebowl, ware_soupbowl=soupbowl, ware_plate=plate)
