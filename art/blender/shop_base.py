"""A shop under construction: walls, counters, floor and ground from a floor plan in cells. The levels themselves are in shops.py (4-1, 5-1) and shops_2.py (4-2, 4-3, 5-2)."""
import math
import numpy as np
import shop_parts as S
import shopkit as K
from sdf import V, unit, smoothstep
from dining import P_, LIGHT, Q, T, cap, move, rect, skin, solid, turn
from shopkit import Arc, Hole, TH, TOP, Line, hang, lid, run

HIGH, LOW = 2.30, .34                                                # walls: left, back and right to their full height, the front one low enough to look over


# ------------------------------------------------------------------ a shop under construction
class Shop:
    def __init__(s, key, venue, rows, pts, top, door, places, palette=None):
        s.key, s.venue, s.rows, s.top, s.places, s.palette = key, venue, rows, top, places, palette or {}        # palette: colours of this shop only, on top of its venue
        s.H, s.W = len(rows), len(rows[0])
        s.solid, s.out, s.glass, s.shade = [], [], [], []
        s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=False)
        s.seg = {k: p for k, p in zip(who, s.prims)}
        s.door = door
        s.place, s.floor, s.waist = [], [], []

    def xy(s, cx, cz):
        return np.array([(cx - s.W / 2) * T, (s.H / 2 - cz) * T])

    def cell(s, p):
        p = np.asarray(p)
        return p[..., 0] / T + s.W / 2, s.H / 2 - p[..., 1] / T

    def put(s, parts, cx, cz, h=0.0, yaw=0.0, to='solid'):
        x, y = s.xy(cx, cz)
        getattr(s, to).extend(move(parts, turn(math.radians(yaw)), (x, y, h)))

    def u(s, prim, cx, cz):
        """how far along a stretch of wall a spot on the map lies"""
        q = s.xy(cx, cz)
        if isinstance(prim, Arc):
            d = q - prim.c
            return ((prim.a0 - math.atan2(d[1], d[0])) * prim.side % math.tau) * prim.r
        return float((q - prim.a) @ prim.t)

    def high(s, prim, back=0.0):
        """top of the wall as a function of u"""
        return lambda u: s.top(*s.cell(prim.at(np.asarray(u, float), 0.0)))

    def steps(s, prim, h=None):
        h = h or s.high(prim)
        k = np.linspace(0, prim.L, 40)
        if np.ptp(h(k)) < .002:
            return prim.steps(.75 if isinstance(prim, Arc) else 1.2)
        us = np.unique(np.r_[0, prim.L, prim.steps(Q(.07, .17))])
        z = h(us)
        keep = np.r_[True, np.abs(z[2:] - 2 * z[1:-1] + z[:-2]) + np.abs(z[2:] - z[:-2]) > 1e-4, True]        # flat stretches need no points
        return us[keep]

    def wall(s, prim, low=('board', .42), high='wall', holes=(), tile=None, rail=True, base=True, outer='wall', coping='cap', seed=1, tall=None, close=(), joint='grout'):
        """one stretch, finished: panelling up to `low`, plaster above, tiles = (kind, from, to), windows; the back of it; the cut top"""
        q = sorted(holes, key=lambda h: h.u)
        assert all(b.u - b.w / 2 - a.u - a.w / 2 > .06 for a, b in zip(q, q[1:])), 'windows too close together'
        H = (lambda u: np.full(np.shape(u), float(tall))) if tall else s.high(prim)
        us, bend = s.steps(prim, H), isinstance(prim, Arc)
        kind, h0 = low if low else (None, 0)
        topmost = lambda u: H(u) + .004
        if kind:
            cut = lambda u: np.minimum(H(u), h0)
            s.solid += K.sheet(prim, us, -.012, cut, 'wainDeep' if kind == 'board' else 'mortar' if kind == 'brick' else 'grout', bend=bend) if kind != 'lap' else []
            if kind == 'lap':
                s.solid += K.shiplap(prim, us, 0, h0, 4)
            else:
                s.solid += K.tiles(prim, 0.0, h0, kind, top=cut, seed=seed)
        s.solid += K.sheet(prim, us, h0 or -.012, topmost, high if tile is None or tile[2] < 9 else 'mortar' if tile[0] == 'brick' else joint, holes, rows=[r for r in ((tile[1], tile[2] - .03) if tile and tile[2] < 9 else [h0 + .30] if tall is None else [])], bend=bend)       # the plaster goes on 3 cm behind the tiles, or a hair of sky shows over them; the extra row keeps the soft shadow of the floor low on the wall
        if tile:
            z1 = min(tile[2], float(H(us).max()))
            if tile[2] < 9:
                s.solid += K.sheet(prim, us, tile[1], lambda u: np.minimum(H(u), z1), 'grout', holes, d=.002, bend=bend)
            s.solid += K.tiles(prim, tile[1], z1, tile[0], holes, H, seed)
        if rail and kind:                                                     # moulding on top of the panelling
            ok = us[H(us) > h0 + .05]
            if len(ok) > 1:
                s.solid.append(run(prim, ok, Q([(.004, -.004, 1, -.2), (.030, .004, 1, -.1), (.034, .016, 1, .3), (.026, .026, .3, 1), (.0, .028, 0, 1)], [(.016, -.004, 1, -.2), (.034, .012, 1, .3), (.026, .026, .3, 1), (.0, .028, 0, 1)]), rail if isinstance(rail, str) else 'trim', h0))
        if base:
            s.solid.append(run(prim, us, Q([(.030, 0, 1, 0), (.030, .062, 1, 0), (.024, .074, .5, 1), (.012, .078, 0, 1)], [(.030, 0, 1, 0), (.030, .066, 1, .2), (.012, .078, .2, 1)]), 'trim' if base is True else base, 0, mix=.35))
        for sd in close:                                                      # -1 = where it starts, 1 = where it ends: the panelling stops here, so its cut end shows
            u, n = us[0] if sd < 0 else us[-1], 4
            if kind == 'lap':
                s.solid.append(K.end(prim, u, [(-.004, 0)] + [(d, h0 * (i + q) / n) for i in range(n) for d, q in ((.021, .04), (.012, .96))] + [(-.004, h0)], 'wainDeep', side=sd))
            if rail and kind:
                s.solid.append(K.end(prim, u, [(.0, -.004), (.030, -.004), (.034, .016), (.026, .026), (.0, .028)], rail if isinstance(rail, str) else 'trim', h0, sd))
            if base:
                s.solid.append(K.end(prim, u, [(0, 0), (.030, 0), (.030, .066), (.012, .078), (0, .078)], 'trim' if base is True else base, 0, sd, .3))
        s.solid.append(K.coping(prim, us, H, coping))
        for h in holes:
            a, g = K.window(h, bend) if h.glass else ([], [])
            s.solid += hang(prim, a, h.u); s.glass += hang(prim, g, h.u)
        s.solid += K.sheet_back(prim, us, topmost, outer, holes, bend)
        s.shade.append(K.shade(prim.at(us, .012), prim.dirs(us)[1][:, :2], .20))

    def band(s, prims, z, slot='wood', prof=None):
        """a beam or rail along whole stretches of wall, high up"""
        prof = prof or Q([(0, 0, 0, -1), (.040, 0, .3, -1), (.046, .006, 1, 0), (.046, .064, 1, .1), (.040, .070, .2, 1), (0, .070, 0, 1)], [(0, 0, 0, -1), (.044, 0, 1, -.3), (.044, .070, 1, .3), (0, .070, 0, 1)])
        for p in prims:
            h = s.high(p); us = s.steps(p); us = us[h(us) > z + .10]
            if len(us) > 1:
                s.solid.append(run(p, us, prof, slot, z, mix=.15))
                s.solid += [K.end(p, u, [(d, h_) for d, h_, *_ in prof], slot, z, sd, .3) for u, sd in ((us[0], -1), (us[-1], 1))]

    def lintel(s, z0, slot='wall'):
        """the wall above the door"""
        a, b = s.prims[-1], s.prims[0]
        p, q = a.at(np.array(a.L)), b.at(np.array(0.))
        k, us = Line(p, q), np.array([0., np.linalg.norm(q - p)])
        s.solid += K.sheet(k, us, z0, lambda u: np.full(np.shape(u), HIGH + .004), slot, (), rows=[], bend=False)
        for w, u, sd in ((a, a.L, 1), (b, 0., -1)):                           # the thickness of the wall beside the door
            s.solid.append(K.end(w, u, [(0, 0), (-TH, 0), (-TH, z0 + .02), (0, z0 + .02)], slot, side=sd))
        s.solid.append(K.coping(Line(p, q), np.array([0., np.linalg.norm(q - p)]), lambda u: np.full(np.shape(u), HIGH), 'cap'))

    def screen(s, prim, z0, z1, n, slot='wood', d=-TH / 2, w=.030, u0=0.0, u1=None, k=.022):
        """a low glazed front on top of a low wall: thin posts, one rail, glass that is seen from the street side. Nothing of it reaches higher than z1"""
        u1 = prim.L if u1 is None else u1
        us = np.unique(np.r_[u0, prim.steps(9)[(prim.steps(9) > u0 + .02) & (prim.steps(9) < u1 - .02)], u1])
        r = Q([(d - k, z1 - .034, -1, -.4), (d - k, z1 - .010, -1, .4), (d - k + .010, z1, -.4, 1), (d + k - .010, z1, .4, 1), (d + k, z1 - .010, 1, .4), (d + k, z1 - .034, 1, -.4)], [(d - k, z1 - .034, -1, 0), (d - k + .006, z1, -.4, 1), (d + k - .006, z1, .4, 1), (d + k, z1 - .034, 1, 0)])
        s.solid.append(run(prim, us, r, slot))
        s.solid += [K.end(prim, u, [(a, b) for a, b, *_ in r], slot, side=sd) for u, sd in ((u0, -1), (u1, 1))]
        for i in range(n + 1):
            u = u0 + w / 2 + (u1 - u0 - w) * i / n
            q = K.box(slot, w, z1 - .030 - z0, .034, 0, (z0 + z1 - .030) / 2, -.017, .005, 1)
            s.solid += hang(prim, q, u, 0, d) + hang(prim, [flip(p) for p in q], u, 0, d)
        for i in range(n):                                                    # panes, one at a time, so that they bend with the wall
            a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
            c = np.linspace(a, b, 2 if not isinstance(prim, Arc) else 4)
            g = run(prim, c, [(d - .002, z0, -1, 0), (d - .002, z1 - .03, -1, 0)], 'glass', mix=lambda v: 1 - smoothstep(z0, z1, v[:, 2]))
            g.f, g.n = turned(g, -prim.dirs(np.array((a + b) / 2))[1])
            s.glass.append(g)
            m, L = (a + b) / 2, z1 - .03 - z0
            for x, e in ((-.16, .040), (-.05, .016)):
                x *= (b - a) / .5
                q = [(m + x, z0 + L * .14), (m + x + e, z0 + L * .14), (m + x + e + L * .5, z0 + L * .86), (m + x + L * .5, z0 + L * .86)]
                g = S.quad('shine', [(*prim.at(np.array(u), d - .006), z) for u, z in q], -prim.dirs(np.array(m))[1])
                s.glass.append(g)

    def clad(s, prims, z0, z1, kind='brick', seed=3, slot='mortar'):
        """bricks, boards or tiles on the outside of low walls"""
        for i, p in enumerate(K.other_side(prims)):
            us = p.steps(.4 if isinstance(p, Arc) else 9)
            s.solid += K.sheet(p, us, z0, z1, slot, d=.002, bend=isinstance(p, Arc)) + K.tiles(p, z0, z1, kind, seed=seed + i)

    def step(s, pts, h=.10, slot='brickB', topslot='brick', mix=.12):
        """a raised floor in cells nobody can enter: [(x, z, r)] in cells"""
        p = [(*s.xy(x, z), r * T) for x, z, r in pts]
        a = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
        O = K.plan(p if a > 0 else p[::-1])
        s.solid += [solid(slot, O, Q([(0, 0, 1, 0), (0, h - .014, 1, .1), (.004, h - .004, .7, .7), (.014, h, .1, 1)], [(0, 0, 1, 0), (.004, h, .8, .6)]), lambda v: .6 * smoothstep(h, 0, v[:, 2])), lid(topslot, O(Q(.014, .004))[0], h, mix)]
        q, m = O(0.)
        s.shade.append(K.shade(np.vstack([q, q[:1]]), np.vstack([m, m[:1]]), .12, .0024))
        return O

    def inside(s, p):
        """how many metres a spot (metres) lies inside the outline of the walls; negative = outside"""
        a = np.vstack([q.at(q.steps(9))[:-1] if isinstance(q, Arc) else q.at(np.array([0.])) for q in s.prims] + [s.prims[-1].at(np.array([s.prims[-1].L]))])
        b = np.roll(a, -1, 0); d = b - a; p = np.asarray(p, float)
        t = np.clip(((p - a) * d).sum(1) / (d * d).sum(1), 0, 1)
        r = np.linalg.norm(a + d * t[:, None] - p, axis=1).min()
        c = (a[:, 1] > p[1]) != (b[:, 1] > p[1])
        return r if (c & (p[0] < d[:, 0] * (p[1] - a[:, 1]) / np.where(c, d[:, 1], 1) + a[:, 0])).sum() % 2 else -r

    def tiled(s, mask, kitchen='floor_kitchen', dining_='floor_planks', edge='floor_edge', corner='floor_corner'):
        """floor pieces from a picture of the floor, one letter per cell: k = kitchen, d = dining room, blank = none. A strip lies wherever the two meet"""
        out, at = [], lambda x, z: mask[z][x] if 0 <= z < s.H and 0 <= x < s.W else ' '
        put = lambda n, x, z, yaw=0: out.append([n, round(float((x + .5 - s.W / 2) * T), 4), round(float((z + .5 - s.H / 2) * T), 4), yaw])
        meet = lambda a, b: {a, b} == {'k', 'd'}
        for z in range(s.H):
            for x in range(s.W):
                if at(x, z) != ' ':
                    put(kitchen if at(x, z) == 'k' else dining_, x, z)
                if meet(at(x, z), at(x, z + 1)):
                    put(edge, x, z)
                if meet(at(x, z), at(x + 1, z)):
                    put(edge, x, z, 90)
                q = [meet(at(x, z), at(x, z + 1)), meet(at(x + 1, z), at(x + 1, z + 1)), meet(at(x, z), at(x + 1, z)), meet(at(x, z + 1), at(x + 1, z + 1))]
                if (q[0] or q[1]) and (q[2] or q[3]):                          # the strip turns here
                    put(corner, x, z)
        s.floor = out
        s.out.append(lid('grout', np.vstack([p.at(p.steps(9))[:-1] if isinstance(p, Arc) else p.at(np.array([0.])) for p in s.prims] + [s.prims[-1].at(np.array([s.prims[-1].L]))]), -.0075))

    def sun(s, prim, h, to=(.62, .34)):
        """the light a window throws on the floor: `to` = metres (into the room, along the wall) for every metre of height"""
        t, n = prim.dirs(np.array(h.u)); o = prim.at(np.array(h.u), 0.)
        for i in range(h.bars[0]):
            a, b = -h.w / 2 + h.w * i / h.bars[0] + .022, -h.w / 2 + h.w * (i + 1) / h.bars[0] - .022
            for j in range(h.bars[1]):
                z, w = h.z0 + (h.z1 - h.z0) * j / h.bars[1] + .02, h.z0 + (h.z1 - h.z0) * (j + 1) / h.bars[1] - .02
                q = [(a, z), (b, z), (b, min(w, float(h.top(b)))), (a, min(w, float(h.top(a))))]
                s.glass.append(S.quad('bulb', [(*(o + t[:2] * (x + y * to[1]) + n[:2] * (y * to[0])), .0032) for x, y in q], (0, 0, 1), .0))

    def counter(s, pts, r=.022, doors=(), O=None, step=.35, joints=(), **k):
        """pts in cells, any direction"""
        if O is None:
            p = [(*s.xy(x, z), rr * T) for x, z, rr in pts]
            s.waist += [[x, z] for x, z, rr in pts if .45 < rr and [x, z] not in s.waist]        # where two cells that only touch at a corner are joined
            a = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
            O = K.plan(p if a > 0 else p[::-1], Q(.25, step))
        s.solid += K.counter(O, [(*s.xy(x, z), yaw, w) for x, z, yaw, w in doors], **k)
        for a, b in joints:                                                   # the joints between the boards of the top, in cells
            a, b = s.xy(*a), s.xy(*b); d = unit((b - a)[None])[0]; n = np.array([-d[1], d[0]]) * Q(.0022, .003)
            s.solid.append(S.quad('topDeep', [(*(a + n), TOP + .0009), (*(a - n), TOP + .0009), (*(b - n), TOP + .0009), (*(b + n), TOP + .0009)], (0, 0, 1), .15))
        p, m = O(.070)
        s.shade.append(K.shade(np.vstack([p, p[:1]]), np.vstack([m, m[:1]]), .20, .0026))
        return O


def flip(p):
    """the same drawing, looking the other way (flat parts: mirrored behind the wall line)"""
    v, n = p.v * [1, 1, -1], p.n * [1, 1, -1]
    return P_(p.slot, v, p.f[:, ::-1], n, p.mix)


def turned(p, way):
    """triangles and normals of p, facing `way`"""
    a, b, c = p.v[p.f[0]]
    return (p.f if np.cross(b - a, c - a) @ way > 0 else p.f[:, ::-1]), np.repeat(np.asarray(way, float)[None], len(p.v), 0)


def sheet_back(prim, us, top, slot, holes, bend):
    """the outside of the wall"""
    out = K.sheet(prim, us, -.012, top, slot, holes, rows=(), d=-TH, mix=lambda v: .5 * smoothstep(.12, 0, v[:, 2]), bend=bend)
    for p in out:
        p.f, p.n = p.f[:, ::-1], -p.n
    return out


K.sheet_back = sheet_back


def tiles_under(s, kitchen, dining_, edge, kit_rows):
    """which floor piece lies on which cell: [(node, x, z, yaw)], glTF metres. Cells wholly outside the walls get none"""
    poly = np.vstack([p.at(p.steps(9))[:-1] if isinstance(p, Arc) else p.at(np.array([0.])) for p in s.prims] + [s.prims[-1].at(np.array([s.prims[-1].L]))])

    def inside(q):
        a, b = poly, np.roll(poly, -1, 0)
        c = (a[:, 1] > q[1]) != (b[:, 1] > q[1])
        return (c & (q[0] < (b[:, 0] - a[:, 0]) * (q[1] - a[:, 1]) / np.where(c, b[:, 1] - a[:, 1], 1) + a[:, 0])).sum() % 2 == 1
    out = []
    for z in range(s.H):
        for x in range(s.W):
            if (x, z) not in ((0, s.H - 1), (s.W - 1, s.H - 1)) and any(inside(s.xy(x + i / 6, z + j / 6)) for i in range(7) for j in range(7)):
                c = s.xy(x + .5, z + .5)
                out.append([kitchen if z >= kit_rows else dining_, round(float(c[0]), 4), round(float(-c[1]), 4), 0])
                if z == kit_rows - 1:
                    out.append([edge, round(float(c[0]), 4), round(float(-c[1]), 4), 0])
    s.floor = out
    s.out.append(lid('grout', poly, -.0075))


# ------------------------------------------------------------------ outside
def ground(s, slot, pts, z, hole=None, mix=None):
    """a flat piece of land, corners in cells; hole = leave out what the building covers"""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    p = np.array([s.xy(x, y) for x, y in pts])
    loops = [np.c_[p, np.full(len(p), z)]]
    if hole is not None:
        loops.append(np.c_[hole, np.full(len(hole), z)])
    v = np.vstack(loops)
    f = np.array(tessellate_polygon([[Vector(q) for q in l] for l in loops]))
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, 2]
    f = np.where((c < 0)[:, None], f[:, ::-1], f)[np.abs(c) > 1e-9]
    return P_(slot, v, f, np.repeat(V(0, 0, 1)[None], len(v), 0), mix(v) if callable(mix) else mix)


def footprint(s, d=-TH + .03):
    """outline of the walls, d into the room, all the way round"""
    p = [q.at(q.steps(9))[:-1] if False else q.at(np.r_[0, q.steps(9)[1:-1]] if isinstance(q, Arc) else np.array([0.]), d) for q in s.prims]
    return np.vstack(p + [s.prims[-1].at(np.array([s.prims[-1].L]), d)])


def strip(s, slot, pts, w, z, closed=False, mix=None, off=0.0):
    """a band along a polyline (cells), w metres wide to the left of travel, starting `off` away"""
    p = np.array([s.xy(x, y) for x, y in pts])
    t = unit(np.diff(np.vstack([p, p[:1]]) if closed else p, axis=0))
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    m = []
    for i in range(len(p)):
        a = n[(i - 1) % len(n)] if closed or i else n[0]
        b = n[i] if i < len(n) else n[-1]
        m.append((a + b) / max(1 + a @ b, .3))
    m = np.array(m)
    a, b = p + m * off, p + m * (off + w)
    return skin(slot, [np.c_[a, np.full(len(p), z)], np.c_[b, np.full(len(p), z)]], np.tile(V(0, 0, 1), (2, len(p), 1)), mix, closed), (a, b)


def slabs(s, pts, w, z, size=.46, off=0.0, slots=('pave', 'paveB'), seed=0, gap=.012, closed=False):
    """paving stones laid along a polyline, one course, w wide"""
    rng = np.random.default_rng(seed)
    _, (a, b) = strip(s, slots[0], pts, w, z, closed, off=off)
    if closed:
        a, b = np.vstack([a, a[:1]]), np.vstack([b, b[:1]])
    out = []
    for i in range(len(a) - 1):
        L = np.linalg.norm(a[i + 1] - a[i] + b[i + 1] - b[i]) / 2
        n = max(int(round(L / size)), 1)
        k = gap / 2 / (L / n)
        for j in range(n):
            t0, t1 = (j + k) / n, (j + 1 - k) / n
            q = [a[i] + (a[i + 1] - a[i]) * t0, a[i] + (a[i + 1] - a[i]) * t1, b[i] + (b[i + 1] - b[i]) * t1, b[i] + (b[i + 1] - b[i]) * t0]
            c = [q[0] + (q[3] - q[0]) * gap / 2 / w, q[1] + (q[2] - q[1]) * gap / 2 / w, q[2] - (q[2] - q[1]) * gap / 2 / w, q[3] - (q[3] - q[0]) * gap / 2 / w]
            out.append(S.quad(slots[(i + j) % 2] if rng.random() < .8 else slots[0], [(*e, z) for e in c], (0, 0, 1), rng.uniform(0, .45)))
    return out


def lawn(s, cx, cz, w, d, z=.02, slot='grass'):
    return [cap(slot, np.c_[rect(w, d, min(w, d) * .3, Q(8, 4), at=s.xy(cx, cz))(0)[0], np.full(4 * (Q(8, 4) + 1), z)], mix=.1)]


def trim_to(p, keep):
    """a convex piece cut along straight lines: keep = [(a, b, c)] means a x + b y <= c"""
    for a, b, c in keep:
        out = []
        for i, q in enumerate(p):
            w = p[i - 1]; dq, dw = a * q[0] + b * q[1] - c, a * w[0] + b * w[1] - c
            if (dq <= 0) != (dw <= 0):
                k = dw / (dw - dq); out.append((w[0] + (q[0] - w[0]) * k, w[1] + (q[1] - w[1]) * k))
            if dq <= 0:
                out.append(q)
        p = out
    return p


def paving(s, x0, x1, z0, z1, z, a=.60, seed=0, skip=lambda x, y: False, keep=()):
    """square stones in a regular grid (metres from the middle of the map), every other row shifted; keep = where the ground ends, see trim_to"""
    rng, out, g = np.random.default_rng(seed), [], .006
    for j in range(int(math.ceil((z1 - z0) / a))):
        for i in range(-1, int(math.ceil((x1 - x0) / a))):
            p, q = x0 + (i + (.5 if j % 2 else 0)) * a, x0 + (i + 1 + (.5 if j % 2 else 0)) * a
            p, q, v, w = max(p, x0), min(q, x1), z1 - (j + 1) * a, z1 - j * a
            if q - p < .05 or skip((p + q) / 2, (v + w) / 2):
                continue
            slot, tone, c = 'pave' if rng.random() < .62 else 'paveB', rng.uniform(0, .35), [(p + g, v + g), (q - g, v + g), (q - g, w - g), (p + g, w - g)]
            e = trim_to(c, keep) if keep else c
            if e == c:
                out.append(S.quad(slot, [(*k, z) for k in c], (0, 0, 1), tone))
            elif len(e) > 2:                                                  # cut by an edge: a fan
                out.append(P_(slot, [(*k, z) for k in e], [(0, i, i + 1) for i in range(1, len(e) - 1)], np.tile(V(0, 0, 1), (len(e), 1)), tone))
    return out
