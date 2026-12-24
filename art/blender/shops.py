"""The shops: a floor plan per level, dressed with parts from shop_parts.py.

    python3 shops.py out/shops.glb      -> shops.glb + shops-lite.glb + shops.json        SHOPS=4-1 : only that one

Four nodes per shop, origin = middle of the level's map on the floor (the game's own origin), front = +Z in glTF:
    shop_<id>          walls, windows, pillars, lamps, counters, decoration: one mesh, one draw call
    shop_<id>_out      what lies outside: street or harbour
    shop_<id>_glass    window panes, draw see-through
    shop_<id>_shade    soft shadow on the floor along walls and counters, draw see-through (first number of COLOR_0 = how far it has faded, 0 = darkest)
COLOR_0 = (occlusion, palette slot / 63, blend), read like dining.glb: shops.json has `palette`, then `venues[<venue>]` on top.

The map itself is never touched: everything solid stays in cells a guest or cook cannot enter. qa_shops.py checks that, and that nothing hides them.
"""
import json, math, multiprocessing, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import dining
import sdf
import shop_parts as S
import shopkit as K
from sdf import V, unit, smoothstep
from chef_common import Part, bake_ao, write_glb
from dining import LIGHT, P_, Q, T, cap, disc, move, post, rect, rope, skin, slab, solid, turn
from shopkit import Arc, Hole, TH, TOP, Line, hang, lid, run

PAL = dict(wall='#e7e6d6', wallDeep='#c9c7b0', wain='#9aab93', wainDeep='#7b8d75', wainB='#a7b69f', trim='#f1e8d6', trimDeep='#cfc4ad', reveal='#efe5d0', cap='#a08a6c', capDeep='#76634a', tile='#eef0e6', tileB='#dfe5d8', grout='#b9bfae',
           brick='#bd8465', brickB='#ab7457', brickDeep='#8d5c45', mortar='#d9c6ac', kick='#5f5147', cab='#a3b39c', cabDeep='#80917a', cabDoor='#afbea8', top='#99704f', topDeep='#6f4d35', knob='#d2ac62', glass='#cfe3e6', glassDeep='#a9c9d1', shine='#ffffff',
           wood='#b8956e', woodDark='#836650', woodPale='#d9bd97', metal='#c9cdcd', metalDark='#969c9e', iron='#5b5955', leaf='#83a46f', leafDark='#587a4d', leafB='#98b07d', petalA='#efb48e', petalB='#f8ebcb', petalC='#d9705a', pot='#bf8464', potDeep='#955f45',
           slate='#4d5a55', chalk='#f3efe2', rope='#d9c39a', lamp='#71866b', lampDeep='#526550', bulb='#fff1cc', pave='#abb0ac', paveB='#9fa4a0', paveDeep='#81857f', road='#8a9092', roadDeep='#777d7f', line='#dcd7ca', grass='#93a877', grassDeep='#768f5e',
           water='#9fcbd0', waterDeep='#7bb0bc', foam='#e6f3f0', red='#bd5c48', gold='#e4ba62', crisp='#c98a45', ember='#d9573a', cloth='#8b9c86')
SLOTS = list(PAL)
BLEND = dict(wall='wallDeep', wallDeep='paveDeep', wain='wainDeep', wainB='wainDeep', trim='trimDeep', reveal='wallDeep', cap='capDeep', tile='tileB', tileB='grout', brick='brickDeep', brickB='brickDeep', mortar='brickDeep', cab='cabDeep', cabDoor='cabDeep', cabDeep='kick', top='topDeep', glass='glassDeep',
             wood='woodDark', woodPale='wood', metal='metalDark', leaf='leafDark', leafB='leafDark', petalA='petalC', petalB='gold', petalC='red', pot='potDeep', rope='wood', lamp='lampDeep', bulb='gold', pave='paveDeep', paveB='paveDeep', road='roadDeep', grass='grassDeep', water='waterDeep', red='brickDeep', gold='crisp',
             ember='gold', cloth='wainDeep', chalk='slate', slate='kick', foam='water')
GLOSS = dict(wall=.12, wain=.38, wainB=.38, wainDeep=.30, trim=.42, trimDeep=.35, reveal=.2, cap=.36, capDeep=.28, tile=.62, tileB=.58, brick=.10, brickB=.10, cab=.40, cabDoor=.44, cabDeep=.32, top=.42, topDeep=.34, knob=.85, glass=.9, glassDeep=.9, shine=.9, wood=.32, woodDark=.25, woodPale=.34, metal=.8, metalDark=.7, iron=.45,
             leaf=.22, leafB=.22, petalA=.12, petalB=.12, petalC=.12, pot=.20, slate=.08, lamp=.55, lampDeep=.5, bulb=.4, water=.62, waterDeep=.6, red=.45, gold=.35, cloth=.08, foam=.3, line=.1)
VENUES = {'corner-pizza': {},
          'bay-buffet': dict(wall='#a9d2e2', wallDeep='#82aec2', wain='#86a5b5', wainDeep='#5f8194', wainB='#92b0be', trim='#f2ece0', trimDeep='#cfcabb', reveal='#dde3e2', cap='#d8d0bf', capDeep='#aba18d', tile='#cbd5d5', tileB='#b7c5c8', grout='#a9babf',
                             kick='#525c61', cab='#81a3b4', cabDeep='#5c7f91', cabDoor='#8fb0c0', top='#bd9f7b', topDeep='#947656', wood='#b9a182', woodDark='#8c765d', woodPale='#cdb590', pot='#cfc8ba', potDeep='#9d9688', slate='#435e6a', rope='#cfb98e',
                             lamp='#cda876', lampDeep='#977546', pave='#b7a282', paveB='#a99371', paveDeep='#7c674b', petalA='#e8b98a', cloth='#6f91a6', leaf='#7fa37c', leafDark='#4f7558', leafB='#97b289', crisp='#bb7a3c', water='#86b7bf', waterDeep='#5b95a4', foam='#cfe3e2', red='#b85f4d')}
DRY = ('glass', 'shine', 'shade', 'bulb', 'ember', 'line')         # no occlusion painted on these


HIGH, LOW = 2.30, .34                                                # walls: left, back and right to their full height, the front one low enough to look over


# ------------------------------------------------------------------ a shop under construction
class Shop:
    def __init__(s, key, venue, rows, pts, top, door, places):
        s.key, s.venue, s.rows, s.top, s.places = key, venue, rows, top, places
        s.H, s.W = len(rows), len(rows[0])
        s.solid, s.out, s.glass, s.shade = [], [], [], []
        s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=False)
        s.seg = {k: p for k, p in zip(who, s.prims)}
        s.door = door
        s.place, s.floor = [], []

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

    def wall(s, prim, low=('board', .42), high='wall', holes=(), tile=None, rail=True, base=True, outer='wall', coping='cap', seed=1, tall=None, close=()):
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
        s.solid += K.sheet(prim, us, h0 or -.012, topmost, high if tile is None or tile[2] < 9 else 'mortar' if tile[0] == 'brick' else 'grout', holes, rows=[r for r in (tile[1:] if tile and tile[2] < 9 else [h0 + .30] if tall is None else [])], bend=bend)       # the extra row keeps the soft shadow of the floor low on the wall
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
            a = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
            O = K.plan(p if a > 0 else p[::-1], Q(.25, step))
        s.solid += K.counter(O, [(*s.xy(x, z), yaw, w) for x, z, yaw, w in doors], **k)
        for a, b in joints:                                                   # the joints between the boards of the top, in cells
            a, b = s.xy(*a), s.xy(*b); d = unit((b - a)[None])[0]; n = np.array([-d[1], d[0]]) * Q(.0022, .003)
            s.solid.append(S.quad('topDeep', [(*(a + n), TOP + .0009), (*(a - n), TOP + .0009), (*(b - n), TOP + .0009), (*(b + n), TOP + .0009)], (0, 0, 1), .15))
        p, m = O(.070)
        s.shade.append(K.shade(np.vstack([p, p[:1]]), np.vstack([m, m[:1]]), .20, .0026))
        return O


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


# ------------------------------------------------------------------ 4-1
def shop_4_1():
    """corner pizza shop: a street corner house. The front corner is cut off for a big window, the dining room is narrower than the kitchen,
    the brick chimney wall comes forward on the right"""
    rows = ['#####E#####', '#,,,,,,,,,#', '#hth,,,hth#', '#,,,ht,,,,#', 'T.===.===.W', '1.........=', '2.........D', '#3=C=C=OO=#']
    a, b = 5.5 - .600, 5.5 + .600
    z0 = .134

    def top(x, z):
        return np.full(np.shape(z), HIGH)
    pts = [(b, z0, 0), (6.35, z0, 0), (6.82, .72, 0), (10.3, .72, 0), (10.3, 3.97, 0), (11.03, 3.97, 0), (11.03, 7.03, 0), (10.03, 8.03, 0), (.97, 8.03, 0), (-.03, 7.03, 0), (-.03, 3.97, 0), (.3, 3.97, 0), (.3, 1.55, 0), (1.55, z0, 0), (a, z0, 0)]
    s = Shop('4-1', 'corner-pizza', rows, pts, top, dict(front='door_pizza', cell=[5, 0]), dict(plates=[[10, 6]], wash=[10, 4], washed=[10, 5]))
    g = lambda i: s.seg[(i, 'line')]
    W = lambda p, x, z, w, z0=.52, z1=1.0, rise=.20, bars=(2, 2), **k: Hole(s.u(p, x, z), w, z0, z1, rise, bars, 'wood', **k)

    # walls, clockwise from the door
    s.wall(g(0)); s.wall(g(1))
    p = g(2)                                                                  # chimney wall
    n = Hole(s.u(p, 7.95, .72), .66, .20, .84, .33, glass=False)
    s.wall(p, None, tile=('brick', .0, 9.), holes=[n], base=False)
    s.solid += hang(p, S.niche(n) + S.logs(n) + S.arch_bricks(n), n.u) + hang(p, K.box('cap', n.w + .16, .040, .060, 0, n.z0 - .020, 0, .010, 1), n.u)
    s.solid += hang(p, S.menu_pizza(), s.u(p, 9.32, .72), .86, .013)
    tall = dict(z0=.52, z1=1.62, rise=.34, bars=(2, 3))
    p = g(3); s.wall(p, holes=[W(p, 10.3, 2.35, 1.10, **tall)], close=(1,))
    tiled = dict(low=None, tile=('tile', .50, 1.25), base=False)
    s.wall(g(4), **tiled)
    p = g(5); s.wall(p, holes=[W(p, 11, 6.02, .92, .74, 1.62, .30, (2, 2))], **tiled)
    for i in (6, 7, 8):
        s.wall(g(i), None, base=False, outer='wainB', tall=LOW)
    s.wall(g(9), **tiled); s.wall(g(10), **tiled)
    p = g(11); w1 = W(p, .3, 2.72, 1.12, **tall); s.wall(p, holes=[w1], close=(-1,)); s.sun(p, w1)
    p = g(12); w2 = Hole(p.L / 2, 1.02, style='wood', **{**tall, 'bars': (3, 3)}); s.wall(p, holes=[w2]); s.sun(p, w2)
    p = g(13); s.wall(p, holes=[W(p, 2.42, 0, .80), W(p, 3.82, 0, .80)])
    s.lintel(1.24)
    s.band([g(i) for i in (3, 4, 5, 9, 10, 11, 12)], 1.80)
    for x, z, w in ((-.030 - .080 / T, 7.03, .20), (11.03 + .080 / T, 7.03, .20)):       # corner posts, where the high walls end
        s.put(S.pillar(HIGH + .06, w, foot=False), x, z)

    # posts, lamps
    s.put(S.pillar(HIGH - .02), .30, 3.86); s.put(S.pillar(HIGH - .02), 10.30, 3.86)
    for x, z in ((1.62, .92), (3.12, .74), (7.02, 1.12), (8.62, 1.12)):
        s.put(S.lamp_dome(1.17 if x < 6 else 1.26), x, z)

    # counters
    s.counter([(-.025, 5.0, 0), (1.0, 5.0, .06), (1.0, 7.0, .03), (-.025, 7.0, 0)], doors=[(1.0 - .034 / T, z + .5, 90, .62) for z in (5, 6)], joints=[((.34, 5.03), (.34, 6.97)), ((.67, 5.03), (.67, 6.97))])
    s.counter([(1.0, 7.0, .03), (6.985, 7.0, .05), (6.985, 8.025, 0), (1.0, 8.025, 0)],
              joints=[((1.03, 7.34), (6.95, 7.34)), ((1.03, 7.68), (6.95, 7.68)), ((2.9, 7.03), (2.9, 7.34)), ((4.3, 7.34), (4.3, 7.68)), ((2.1, 7.68), (2.1, 7.995)), ((6.1, 7.03), (6.1, 7.34))])
    for q in (1, -1):
        m = lambda x: 5.5 + (x - 5.5) * q
        s.counter([(m(2.02), 4.22, .20), (m(4.99), 3.945, .20), (m(4.99), 4.725, .22), (m(2.02), 5.0, .22)], doors=[(m(x), z - .034 / T, 0 + q * 5.4, .60) for x, z in ((2.55, 4.950), (3.5, 4.863), (4.45, 4.775))],
                  joints=[((m(2.05), 4.477), (m(4.96), 4.208)), ((m(2.05), 4.737), (m(4.96), 4.468)), ((m(3.2), 4.14), (m(3.224), 4.366)), ((m(4.1), 4.29), (m(4.124), 4.543)), ((m(2.9), 4.662), (m(2.924), 4.89))])
    s.counter([(9.015, 7.0, .05), (10.0, 7.0, .03), (10.0, 8.025, 0), (9.015, 8.025, 0)], joints=[((9.04, 7.34), (9.97, 7.34)), ((9.04, 7.68), (9.97, 7.68))])
    s.counter([(10.0, 5.0, .05), (11.025, 5.0, 0), (11.025, 7.0, 0), (10.0, 7.0, .03)], doors=[(10.0 + .034 / T, z + .5, -90, .62) for z in (5, 6)],
              joints=[((10.34, 5.03), (10.34, 6.97)), ((10.68, 5.03), (10.68, 6.97)), ((10.34, 6.4), (10.68, 6.4)), ((10.68, 5.6), (10.99, 5.6))])
    for x in (7, 8):
        s.put(S.hearth(), x + .5, 7.5)

    # the two front corners are no counters: a raised brick step with things that belong in a corner
    s.solid += S.corner([s.xy(*q) for q in ((-.03, 7.0), (1.0, 7.0), (1.0, 8.03), (.97, 8.03), (-.03, 7.03))], 'brickB', .10, 'brick')
    s.solid += S.corner([s.xy(*q) for q in ((10.0, 7.0), (11.03, 7.0), (11.03, 7.03), (10.03, 8.03), (10.0, 8.03))], 'brickB', .10, 'brick')
    s.put(S.firewood(), .66, 7.30, .10, 45)
    s.put(S.sack(1.0), 10.32, 7.30, .10); s.put(S.sack(.80, full='tileB'), 10.60, 7.17, .10)

    # on the walls
    p = g(9); s.solid += hang(p, S.shelf(.74, [(-.27, S.jar(.040, .085, fill='red')), (-.16, S.jar(.040, .070, fill='gold')), (-.05, S.jar(.036, .090, fill='leafB')), (.09, S.plates(7)), (.25, S.bowls(3))]), s.u(p, 0, 4.62), .80)
    s.solid += hang(p, S.shelf(.86, [(-.24, S.pizza_boxes(6)), (.05, S.pizza_boxes(4, seed=2)), (.30, S.basket(.20, .15, .12))], .20), s.u(p, 0, 4.66), 1.38)
    s.solid += hang(p, S.rail(.92, [(-.36, S.tool('ladle')), (-.18, S.tool('whisk', .26)), (.0, S.tool('turner', .25)), (.18, S.tool('ladle', .22)), (.36, S.tool('whisk'))]), s.u(p, 0, 6.02), 1.10)
    s.solid += hang(p, S.clock(), s.u(p, 0, 6.02), 1.46)
    p = g(5); s.solid += hang(p, S.shelf(.70, [(-.25, S.bowls(3)), (-.10, S.bottle('leafDark')), (-.03, S.bottle('crisp', .15)), (.09, S.jar(.040, .080, fill='woodPale')), (.24, S.plates(5))]), s.u(p, 11, 4.62), .80)
    s.solid += hang(p, S.shelf(.80, [(-.24, S.pizza_boxes(3, seed=4)), (.04, S.basket(.22, .15, .12)), (.28, S.jar(.045, .110, fill='gold'))], .20), s.u(p, 11, 4.62), 1.38)
    p = g(4); s.solid += hang(p, move(S.peel(.52, .100), t=(-.12, .56, .004)) + move(S.peel(.46, .085), t=(.12, .58, .004)), p.L / 2)
    s.solid += S.pennants((*(s.xy(1.62, .30)), 1.07), (*(s.xy(4.85, .30)), 1.10), 14, .085, .095, k=.105)

    # by the door and in the corner: umbrellas and the two opening stands, no other plants
    s.put(S.umbrella_stand(), 3.12, .42)
    s.put(S.flower_stand(.84, 1), 4.36, .50); s.put(S.flower_stand(.70, 4), 6.45, .53)

    street(s)
    tiles_under(s, 'floor_kitchen', 'floor_planks', 'floor_edge', 4)
    return s


def paving(s, x0, x1, z0, z1, z, a=.60, seed=0, skip=lambda x, y: False):
    """square stones in a regular grid (metres from the middle of the map), every other row shifted"""
    rng, out, g = np.random.default_rng(seed), [], .006
    for j in range(int(math.ceil((z1 - z0) / a))):
        for i in range(-1, int(math.ceil((x1 - x0) / a))):
            p, q = x0 + (i + (.5 if j % 2 else 0)) * a, x0 + (i + 1 + (.5 if j % 2 else 0)) * a
            p, q, v, w = max(p, x0), min(q, x1), z1 - (j + 1) * a, z1 - j * a
            if q - p < .05 or skip((p + q) / 2, (v + w) / 2):
                continue
            out.append(S.quad('pave' if rng.random() < .62 else 'paveB', [(p + g, v + g, z), (q - g, v + g, z), (q - g, w - g, z), (p + g, w - g, z)], (0, 0, 1), rng.uniform(0, .35)))
    return out


def street(s):
    """a street corner: paving around the shop, greenery under the windows, a zebra crossing, trees, a terrace"""
    z = -.009
    hx, hy = s.W / 2 * T, s.H / 2 * T
    edge, front = -hx - 1.16, -hy - .84                                       # where the pavement ends
    inside = lambda x, y: abs(x) < hx - .5 and abs(y) < hy - .5
    s.out.append(ground(s, 'paveDeep', [(-1.6, 9.14), (19, 9.14), (19, -7), (-1.6, -7)], z - .006))
    s.out.append(ground(s, 'grass', [(-1.5, -3.3), (19, -3.3), (19, -7), (-1.5, -7)], z + .004, mix=.3))
    s.out += paving(s, edge, 9.4, front, 5.45, z, skip=inside)
    k = [(edge / T + s.W / 2, -6.2), (edge / T + s.W / 2, 8.35), (edge / T + s.W / 2 + .22, 8.88), (edge / T + s.W / 2 + .75, 9.10), (19, 9.10)]
    s.out.append(strip(s, 'trimDeep', k, .13, z + .010, off=-.115)[0])
    p = strip(s, 'trimDeep', k, .001, 0, off=-.115)[1][0]
    n = unit(np.gradient(p, axis=0)); n = np.stack([n[:, 1], -n[:, 0]], 1) * np.sign(-(n[0, 1] * 1))
    s.out.append(skin('trimDeep', [np.c_[p, np.full(len(p), -.075)], np.c_[p, np.full(len(p), z + .010)]], [np.c_[n, n[:, 0] * 0 + .2]] * 2, .5, False))
    s.out.append(ground(s, 'road', [(-10, 15), (20, 15), (20, 9.0), (.2, 9.0), (-1.45, 7.9), (-1.45, -7), (-10, -7)], -.075))
    for i in range(7):                                                        # zebra crossing on the left
        x, y = s.xy(-6.9 + i * .74, 4.9)
        s.out.append(S.quad('line', [(x, y - .72, -.073), (x + .30, y - .72, -.073), (x + .30, y + .72, -.073), (x, y + .72, -.073)], (0, 0, 1), .0))
    # green behind the shop and along the far side of the terrace
    for x, zz, w, d in ((2.3, -2.55, 5.4, 1.7), (9.6, -2.55, 6.2, 1.7), (16.9, 2.5, 2.2, 8.4)):
        s.out += lawn(s, x, zz, w, d, z + .012)
    s.put(S.hedge(3.3, .34, .36, seed=2), 2.35, -1.78, z, to='out'); s.put(S.hedge(3.6, .34, .36, seed=3), 9.1, -1.78, z, to='out')
    s.put(S.hedge(4.6, .34, .40, seed=7), 15.35, 1.9, z, 90, 'out')
    for x, zz, h, r, q in ((-.98, 1.9, 1.30, .46, 1), (-.95, -1.55, 1.35, .48, 2), (13.1, -1.9, 1.42, .52, 3), (5.6, -2.6, 1.3, .46, 4), (16.9, 4.6, 1.4, .52, 5)):
        s.put(S.tree(h, r, q), x, zz, z, to='out')
        if x < 0:
            O = rect(.62, .62, .06, Q(4, 1), at=s.xy(x, zz)); s.out += [solid('trimDeep', O, [(0, z, 1, 0), (0, z + .030, 1, .4), (.05, z + .030, 0, 1)], .3), cap('grass', np.c_[O(.05)[0], np.full(len(O(0)[0]), z + .026)], mix=.4)]
    # beds seen through the windows
    s.put(S.planter(2.10, .34, .24, slot='brick', seed=5), 10.98, 2.24, z, 90, 'out')
    s.put(S.planter(2.60, .36, .30, slot='brick', seed=6), 3.15, -.66, z, to='out')
    s.put(S.planter(1.50, .34, .28, slot='brick', seed=8), .28, .16, z, 41, 'out')
    s.put(S.planter(1.50, .30, .26, slot='brick', seed=9), -.40, 2.68, z, 90, 'out')
    s.put(S.street_lamp(1.45), -1.22, 6.9, z, to='out')
    s.put(S.bicycle(), -.35, 8.72, z, 8, 'out')
    s.put(S.parasol(), 13.35, 1.75, z, to='out'); s.put(S.cafe_table(), 13.35, 1.75, z, to='out')
    for a in (200, 335, 95):
        s.put(S.stool(), 13.35 + math.cos(math.radians(a)) * .62, 1.75 - math.sin(math.radians(a)) * .62, z, to='out')
    s.put(S.easel(), 12.2, 7.75, z, -16, 'out'); s.put(S.bench(), 13.6, 5.9, z, -70, 'out')



# ------------------------------------------------------------------ 5-1
def shop_5_1():
    """bay buffet: a boat house on a jetty. One long round wall of windows, a bench that follows it, a buffet that bends like a wave"""
    rows = ['#######E##', '#,h,,,,,h#', 'D,t,hth,t#', '#,h,,,,,,#', 'T.=a=b==.D', '1........W', '2........=', '#C=C=Y=FF#']
    a, b, z0 = 7.5 - .600, 7.5 + .600, .134

    def top(x, z):
        return LOW + (HIGH - LOW) * (1 - smoothstep(6.55, 7.85, z))                # sweeps down round the front corners
    pts = [(b, z0, 0), (10.03, z0, 1.72), (10.03, 8.03, 1.0), (-.03, 8.03, 1.0), (-.03, z0, 2.4), (a, z0, 0)]
    s = Shop('5-1', 'bay-buffet', rows, pts, top, dict(front='door_bay', cell=[7, 0]), dict(plates=[[9, 4], [0, 2]], wash=[9, 5], washed=[9, 6]))
    L = lambda i: s.seg[(i, 'line')]
    A = lambda i: s.seg[(i, 'arc')]
    low, win = ('lap', .40), dict(z0=.47, z1=1.56)

    def lights(p, n, u0=0.0, u1=None, w=.56):
        u1 = p.L if u1 is None else u1
        return [Hole(u0 + (u1 - u0) * (i + .5) / n, w, win['z0'], win['z1'], .14, (1, 2), 'trim', sill=False) for i in range(n)]
    pk = lambda i, z: s.u(L(i), 0, z)                                          # along a side wall, by row
    k = dict(low=low, rail='trim', base='trimDeep')
    s.wall(L(0), **k); s.wall(A(1), holes=lights(A(1), 3), close=(1,), **k)
    r_post, l_post = pk(1, 3.80), pk(3, 3.80)
    side = {**k, 'low': None, 'base': False, 'tile': ('subway', .50, 1.40)}
    port = lambda i, z, r=.165, h=1.08: Hole(pk(i, z), 2 * r, h - r, h + r, r, glass=False)
    s.wall(L(1), holes=lights(L(1), 2, 0, r_post) + [port(1, 4.55), port(1, 5.45)], **side)
    for q in (A(2), L(2), A(3)):
        s.wall(q, None, base=False, outer='wain')
    s.wall(L(3), holes=[port(3, 4.62)] + lights(L(3), 1, l_post, L(3).L, .74), **side)
    s.wall(A(4), holes=lights(A(4), 4), close=(-1,), **k); s.wall(L(4), holes=lights(L(4), 5, 0, L(4).L - .02), **k)
    s.lintel(1.24)
    for i, z in ((1, 4.55), (1, 5.45), (3, 4.62)):
        s.solid += hang(L(i), S.porthole(.165), pk(i, z), 1.08); s.glass += hang(L(i), [S.dot('glass', (0, 0), .164, -.045, Q(28, 12))], pk(i, z), 1.08)
    s.band([L(0), A(1), L(1), L(3), A(4), L(4)], 1.72, 'trim', Q([(0, 0, 0, -1), (.018, 0, 1, -.4), (.022, .040, 1, 0), (.014, .060, .4, 1), (0, .060, 0, 1)], [(0, 0, 0, -1), (.020, 0, 1, -.3), (.018, .060, 1, .3), (0, .060, 0, 1)]))
    for p, h in ((A(4), 1), (A(4), 2), (L(3), 0)):
        s.sun(p, lights(p, 4)[h] if p is A(4) else lights(p, 1, l_post, L(3).L, .74)[0], (.80, .30))

    # the bench below the windows, cushions on it
    D = .325
    seat = Q([(.0, .300, 0, 1), (D - .016, .300, .1, 1), (D, .288, 1, .3), (D, .268, 1, -.2), (D - .020, .262, 1, -.2), (D - .020, .062, 1, 0), (D - .045, .058, .4, -1), (D - .045, .0, 1, 0)],
             [(.0, .300, 0, 1), (D - .014, .300, .2, 1), (D, .284, 1, .1), (D - .018, .262, 1, -.1), (D - .020, .0, 1, 0)])
    parts = [(L(0), 0.02, None), (A(1), 0, None), (L(1), 0, r_post - .02), (L(3), l_post + .02, pk(3, 3.02)), (A(4), .44, None), (L(4), 0, L(4).L - .02)]
    for i, (p, u0, u1) in enumerate(parts):
        u1 = p.L if u1 is None else u1
        us = np.unique(np.r_[u0, p.steps(.4)[(p.steps(.4) > u0 + .03) & (p.steps(.4) < u1 - .03)], u1])
        s.solid.append(run(p, us, seat, 'woodPale', mix=lambda v: .75 * smoothstep(.26, .02, v[:, 2])))
        n = max(int(round((u1 - u0) / .30)), 1)
        for j in range(n + 1):                                                # boards along its front
            u = u0 + (u1 - u0) * j / n
            if 0 < j < n and not LIGHT[0]:
                s.solid += hang(p, K.box('woodDark', .006, .200, .001, 0, .162, D - .0205, .0005, 1), u)
    for p, u, sd in ((L(0), .02, -1), (L(4), L(4).L - .02, 1), (L(1), r_post - .02, 1), (L(3), l_post + .02, -1), (L(3), pk(3, 3.02), 1), (A(4), .44, -1)):
        s.solid.append(K.end(p, u, [(0, 0), (D - .02, 0), (D - .02, .262), (D, .27), (D, .29), (D - .014, .3), (0, .3)], 'woodPale', side=sd, mix=.4))
    pads = [(A(1), .12, .98), (A(1), 1.02, 1.90), (L(1), .06, r_post - .10), (L(3), l_post + .06, pk(3, 3.02) - .04), (A(4), .50, 1.24), (A(4), 1.28, 2.02), (A(4), 2.06, 2.76), (L(4), .04, 1.10), (L(4), 1.14, 2.22), (L(4), 2.26, L(4).L - .05)]
    for i, (p, u0, u1) in enumerate(pads):
        s.solid += S.cushion(p, u0, u1, .300, .035, D - .012, slot='cloth', mix=(0, .30, .12)[i % 3])
    on = lambda p, u, parts, d=.17, h=.30: s.solid.extend(hang(p, S.lay(parts), u, h, d))
    for p, u, sl in ((A(1), .30, 'trim'), (A(1), 1.62, 'wain'), (A(4), .70, 'wain'), (A(4), 1.46, 'gold'), (A(4), 2.52, 'trim'), (L(4), .28, 'trim'), (L(4), 2.50, 'wain')):
        s.solid.extend(hang(p, move(S.lay(S.pillow(sl)), t=(0, 0, 0)), u, .345, .085))
    on(L(0), .16, S.pot_plant('spike', .95, 2), .16)                          # the only plant, beside the door

    # posts, lamps, on the walls
    for x in (.36, 9.64):
        s.put(S.rope_post(HIGH - .06), x, 3.80)
    for x, z in ((1.12, .98), (3.28, .74), (5.56, .74), (9.06, .98)):
        s.put(S.lamp_woven(1.15), x, z)
    p = L(3); s.solid += hang(p, S.life_ring(.150, .040), pk(3, 5.55), 1.08)
    p = L(1); s.solid += hang(p, S.oars(.95), pk(1, 6.32), 1.02)

    # counters
    x = np.linspace(2.37, 7.63, Q(64, 22))
    path = np.array([s.xy(q, 4.5 + .110 * math.sin(math.pi * (q - 3.5) / 2)) for q in x])
    O = K.ribbon(path, .268)
    s.counter(None, O=O, body='cabDeep', top='tile')
    s.solid += K.slats(O, .066, TOP - .062, .036, .125)
    t = unit(np.gradient(path, axis=0)); n = np.stack([-t[:, 1], t[:, 0]], 1)
    s.solid.append(solid('top', O, [(-.004, TOP - .058, 1, 0), (-.006, TOP - .030, 1, 0), (.004, TOP - .026, .2, 1)], .15))        # wooden band around the stone
    for d in (.292, .330):                                                    # tray rail on the guests' side
        q = path + n * d
        s.solid.append(rope('knob', np.c_[q, np.full(len(q), TOP - .050)], np.repeat(V(0, 0, 1)[None], len(q), 0), .0095, Q(8, 4), False))
    for i in np.linspace(3, len(x) - 4, Q(7, 6)).astype(int):
        q = path[i]; s.solid.append(post('knob', (*(q + n[i] * .235), TOP - .080), (*(q + n[i] * .335), TOP - .058), .008, .008, Q(8, 4), k=2))
    for q in (3.5, 5.5):
        s.put(S.pan(), q, 4.5, TOP)
    c = lambda *p, **k: s.counter(p, **k)
    c((-.025, 5.0, 0), (1.0, 5.0, .06), (1.0, 7.0, .03), (-.025, 7.0, 0), doors=[(1.0 - .034 / T, z + .5, 90, .62) for z in (5, 6)], joints=[((.34, 5.03), (.34, 6.97)), ((.67, 5.03), (.67, 6.97))])
    c((1.0, 7.0, .03), (6.985, 7.0, .05), (6.985, 8.025, 0), (1.0, 8.025, 0),
      joints=[((1.03, 7.34), (6.95, 7.34)), ((1.03, 7.68), (6.95, 7.68)), ((3.1, 7.03), (3.1, 7.34)), ((5.6, 7.34), (5.6, 7.68)), ((1.9, 7.68), (1.9, 7.995))])
    c((9.0, 6.0, .05), (10.025, 6.0, 0), (10.025, 7.0, 0), (9.0, 7.0, .10), doors=[(9.0 + .034 / T, 6.5, -90, .62)], joints=[((9.34, 6.03), (9.34, 6.97)), ((9.68, 6.03), (9.68, 6.97))])
    c((.045, 2.0, 0), (1.0, 2.0, .06), (1.0, 3.0, .06), (-.025, 3.0, 0), (-.025, 2.5, 0), doors=[(1.0 - .034 / T, 2.5, 90, .62)])          # the second plate rack, let into the bench
    c((9.0, 4.0, .10), (10.025, 4.0, 0), (10.025, 5.0, 0), (9.0, 5.0, .05), doors=[(9.0 + .034 / T, 4.5, -90, .62)])
    s.put(S.dredge(), 5.5, 7.5)
    # the two round front corners are no counters: a step of decking with rope, floats and a trap
    for q, x0, x1 in ((A(3), 1.0, -.03), (A(2), 9.0, 10.03)):
        r_ = q.at(q.steps(.5), 0.); r_ = r_ if q is A(3) else r_[::-1]
        s.solid += S.corner([s.xy(x1, 7.0), s.xy(x0, 7.0), s.xy(x0, 8.03), *r_], 'wainDeep', .10)
    s.put(S.coil(.135), .60, 7.36, .10); s.put(S.float_ball(.075), .60, 7.36, .10)
    s.put(S.crab_trap(.24), 9.38, 7.34, .10, 12); s.put(S.float_ball(.050, 'red'), 9.66, 7.20, .10)

    harbour(s)
    tiles_under(s, 'floor_kitchen', 'floor_boards', 'floor_edge', 4)
    return s


def harbour(s):
    """a jetty all the way round, water, boats, a lighthouse"""
    z, w = -.009, .62
    r = lambda p, d: p.at(np.r_[0, p.steps(9)[1:]] if isinstance(p, Arc) else np.array([0., p.L]), d)
    base = K.outline([(*s.xy(x, zz), q * T) for x, zz, q in ((10.03, .134, 1.72), (10.03, 8.03, 1.0), (-.03, 8.03, 1.0), (-.03, .134, 2.4))])[0]
    rng = np.random.default_rng(3)
    for p in base:                                                            # boards across the jetty, following the wall
        n = max(int(round(p.L / .165)), 1)
        for i in range(n):
            a, b = p.L * i / n, p.L * (i + 1) / n
            g = .005
            q = [p.at(np.array(a + g), -TH + .02), p.at(np.array(b - g), -TH + .02), p.at(np.array(b - g), -w - .012 * ((i * 7) % 3)), p.at(np.array(a + g), -w - .012 * ((i * 7) % 3))]
            s.out.append(S.quad(('pave', 'paveB')[(i * 5 % 3) % 2], [(*c, z) for c in q], (0, 0, 1), rng.uniform(0, .45)))
        us = p.steps(.6)
        s.out.append(run(p, us, [(-w + .03, z - .012, 0, 1), (-TH + .02, z - .012, 0, 1)], 'paveDeep', mix=.4))
        s.out.append(run(p, us, Q([(-w + .02, z - .004, -1, .2), (-w + .02, -.10, -1, 0), (-w + .05, -.10, 0, -1)], [(-w + .02, z - .004, -1, .2), (-w + .02, -.10, -1, 0)]), 'woodDark', mix=.3))
        m = max(int(round(p.L / 1.45)), 1)
        for i in range(m):                                                    # piles
            q = p.at(np.array(p.L * (i + .5) / m), -w - .005)
            s.out += move([S.lathe('woodDark', Q([(0, .115), (.046, .110), (.052, .095), (.052, -.34)], [(0, .112), (.050, .100), (.052, -.34)]), Q(16, 7), mix=lambda v: .7 * smoothstep(.0, -.3, v[:, 2]))], t=(*q, 0))
            s.out += move([S.lathe('rope', [(.056, .055), (.056, .015)], Q(16, 7), mix=.2)], t=(*q, 0))
    sea = -.30
    X, Y = 14., 12.
    gx, gy = np.linspace(-X, X, Q(29, 15)), np.linspace(-Y * .75, Y, Q(22, 11))
    G = np.array([[(x, y, sea) for x in gx] for y in gy])
    wx, wy = s.W / 2 * T, s.H / 2 * T
    near = lambda v: np.clip(np.hypot(np.maximum(np.abs(v[:, 0]) - wx, 0), np.maximum(np.abs(v[:, 1]) - wy, 0)) / 3.6, 0, 1)
    s.out.append(skin('water', G, np.tile(V(0, 0, 1), (len(gy), len(gx), 1)), lambda v: .95 * near(v) ** .8, False))
    for p in base:                                                            # foam where the water meets the piles
        us = p.steps(.35)
        s.out.append(run(p, us, [(-w - .10, 0, 0, 1), (-w - .025, 0, 0, 1)], 'foam', sea + .004, mix=.25))
    for i in range(Q(46, 34)):                                                # glints
        x, y = rng.uniform(-9.5, 9.5), rng.uniform(-4.6, 7.0)
        if abs(x) < wx + 1.0 and abs(y) < wy + 1.0:
            continue
        L, h = rng.uniform(.16, .42), rng.uniform(.012, .022)
        t = np.linspace(-1, 1, Q(9, 4))
        s.out.append(skin('foam', [np.stack([x + t * L / 2, y + .035 * np.cos(t * 1.4) + k * h * (1 - t * t), t * 0 + sea + .003], 1) for k in (-1, 1)], np.tile(V(0, 0, 1), (2, len(t), 1)), .35, False))
    B = lambda parts, x, y, h=sea, yaw=0: s.out.extend(move(parts, turn(math.radians(yaw)), (x, y, h)))
    B(S.boat(1.25, 'cloth'), -5.75, -1.15, sea, 74); B(S.boat(1.5, 'red', True), 6.55, .35, sea, 150); B(S.boat(1.0, 'gold'), -3.6, 4.6, sea, 172); B(S.boat(1.1, 'gold'), 1.0, 5.1, sea, 8)
    B(S.rock(.62, 1), -6.55, 1.75, sea); B(S.rock(.40, 2), -6.05, 1.42, sea); B(S.rock(.34, 5), -7.05, 1.35, sea); B(S.lighthouse(1.45), -6.55, 1.78, sea + .28)
    for x, y, c in ((5.4, 3.4, 'red'), (5.9, -1.0, 'gold'), (-5.0, -2.75, 'gold'), (5.05, -2.35, 'red')):
        B(S.buoy(c, 1.15), x, y, sea)
    B(S.rock(.42, 7), 7.3, 2.5, sea); B(S.rock(.26, 9), 6.85, 2.25, sea)
    at = lambda p, u, d: p.at(np.array(u), d)
    e, f = base[1], base[5] if len(base) > 5 else base[-1]
    s.put(S.bollard(), -.62, 5.1, z, to='out'); s.put(S.bollard(), 10.62, 4.4, z, to='out'); s.put(S.bollard(), 2.4, 8.62, z, to='out'); s.put(S.bollard(), 7.6, 8.62, z, to='out')
    s.put(S.crab_trap(), 10.60, 2.5, z, 80, 'out'); s.put(S.crab_trap(.26), 10.62, 2.0, z, 100, 'out')
    s.put(S.gull(), -.60, 3.35, z, 215, 'out'); s.put(S.gull(), 5.05, 8.52, z, 205, 'out'); s.put(S.gull(), 5.42, 8.62, z, 160, 'out')
    s.put(S.coil(.13, 3, .018), 4.0, 8.52, z, to='out')


SHOPS = {'4-1': shop_4_1, '5-1': shop_5_1}

# where the game looks from: pitch 50, lens 30, as in view.ts; a little around it for other phones
EYES = [V(x, y, h) for x, y, h in ((0, -7.95, 8.87), (0, -9.1, 10.2), (0, -7.0, 7.8), (-.8, -7.9, 8.8), (.8, -7.9, 8.8), (0, -8.8, 8.0), (0, -7.0, 9.6))]


WIDE = [(a / 16 * .985 + .005, b / 16 * .985 + .005, (16 - a - b) / 16 * .985 + .005) for a in range(17) for b in range(17 - a)]


def in_sight(v, f, tree):
    """triangles that some camera can see"""
    from mathutils import Vector
    t = v[f]
    n = unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))
    out = np.zeros(len(f), bool)
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
    for k in range(len(f)):
        spots = WIDE if area[k] > .015 else dining.SPOTS if area[k] > .003 else dining.SPOTS[::4]
        for w in spots:
            c = w[0] * t[k, 0] + w[1] * t[k, 1] + w[2] * t[k, 2] + n[k] * 4e-4
            for e in EYES:
                d = e - c
                if d @ n[k] <= 0:
                    continue
                L = np.linalg.norm(d)
                if tree.ray_cast(Vector(c), Vector(d / L), L)[0] is None:
                    out[k] = True; break
            if out[k]:
                break
    return out


def on_screen(v, f, eyes, px=4.5e-4):
    """triangles that own at least one pixel of the game's picture (three pixels per point). in_sight() tries a few spots of
    each triangle, which misses a large sheet that only shows through the narrow gaps between boards; this one does not"""
    a = math.radians(50); fwd, up = V(0, math.cos(a), -math.sin(a)), V(0, math.sin(a), math.cos(a))
    W, H = int(1.30 / px), int(.74 / px)
    out = np.zeros(len(f), bool)
    for e in eyes:
        q = v - e; z = q @ fwd
        p = np.stack([q[:, 0] / z / px + W / 2, q @ up / z / px + H / 2, 1 / z], 1)[f]                # 1/z is linear on the screen
        d = (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0])
        lo = np.clip(np.ceil(p[:, :, :2].min(1)), 0, None).astype(int); hi = np.minimum(np.floor(p[:, :, :2].max(1)), (W - 1, H - 1)).astype(int) + 1
        near, own = np.zeros((H, W)), np.full((H, W), -1, np.int32)
        for k in np.nonzero((d > 1e-9) & (hi > lo).all(1))[0]:
            (x0, y0), (x1, y1) = lo[k], hi[k]
            A, B, C = p[k]; X, Y = np.arange(x0, x1), np.arange(y0, y1)[:, None]
            w1 = ((X - A[0]) * (C[1] - A[1]) - (Y - A[1]) * (C[0] - A[0])) / d[k]
            w2 = ((Y - A[1]) * (B[0] - A[0]) - (X - A[0]) * (B[1] - A[1])) / d[k]
            h = A[2] + w1 * (B[2] - A[2]) + w2 * (C[2] - A[2])
            n = near[y0:y1, x0:x1]; m = (w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1) & (h > n)
            n[m] = h[m]; own[y0:y1, x0:x1][m] = k
        out[np.unique(own[own >= 0])] = True
    return out


def weld(parts):
    """one mesh; corners that agree in everything become one point"""
    v = np.vstack([p.v for p in parts]); n = np.vstack([p.n for p in parts]); c = np.vstack([p.color for p in parts])
    b = np.cumsum([0] + [len(p.v) for p in parts[:-1]])
    f = np.vstack([p.f + o for p, o in zip(parts, b)])
    k = np.c_[np.round(v * 2e4), np.round(n * 200), np.round(c * 255)].astype(np.int64)
    _, i, j = np.unique(k, axis=0, return_index=True, return_inverse=True)
    f = j.ravel()[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    ids, g = np.unique(f, return_inverse=True)
    return v[i][ids], g.reshape(-1, 3), n[i][ids], c[i][ids]


def build(make, light):
    from mathutils.bvhtree import BVHTree
    LIGHT[0] = light
    s = make()
    g = 14.
    plane = P_('wall', [(-g, -g, -.001), (g, -g, -.001), (g, g, -.001), (-g, g, -.001)], [(0, 1, 2), (0, 2, 3)], np.tile(V(0, 0, 1), (4, 1)))
    block = [p for p in s.solid + s.out if p.slot not in ('line', 'foam', 'water')]
    bake_ao(block + ([plane] if s.key != '5-1' else []), s.solid + s.out, Q(80, 128), .42)
    for p in s.glass + s.shade:
        p.ao = np.ones(len(p.v))
    if light:
        V_, F_, b = [], [], 0
        for p in s.solid + s.out:
            V_.append(p.v); F_.append(p.f + b); b += len(p.v)
        tree = BVHTree.FromPolygons(np.vstack(V_).tolist(), np.vstack(F_).tolist())
        drawn = on_screen(np.vstack(V_), np.vstack(F_), EYES[:1] + EYES[3:5]); b = 0
        for p in s.solid + s.out:
            p.drawn = drawn[b:b + len(p.f)]; b += len(p.f)
    out = {}
    tall = lambda p: p.v[:, 2].max() > .60
    for name, ps in (('', [p for p in s.solid if not tall(p)]), ('_walls', [p for p in s.solid if tall(p)]), ('_out', s.out), ('_glass', s.glass), ('_shade', s.shade)):
        done = []
        for p in ps:
            ao = np.clip(p.ao, 0, 1)
            ao = np.ones(len(ao)) if p.slot in DRY else .42 + .58 * ao if light else .25 + .75 * ao
            slot = 'kick' if p.slot == 'shade' else p.slot
            p.color = np.stack([p.mix if name == '_shade' else ao, np.full(len(p.v), SLOTS.index(slot) / 63), p.mix], 1)
            if light and name != '_shade' and len(p.f):
                k = in_sight(p.v, p.f, tree) | getattr(p, 'drawn', False)
                if not k.any():
                    continue
                p.f = p.f[k]
            done.append(p)
        out[name] = weld(done)
    LIGHT[0] = False
    return s, out


def one(job):
    s, res = build(SHOPS[job[0]], job[1])
    return dict(venue=s.venue, map=s.rows, places=s.places, cells=[s.W, s.H], floor=s.floor, door=s.door), res


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'shops.glb')
    only = os.environ.get('SHOPS', '').split(',') if os.environ.get('SHOPS') else list(SHOPS)
    full, light, info = [], [], {}
    todo = [(key, lite) for key in only for lite in (False, True) if lite or not os.environ.get('FAST')]
    with multiprocessing.get_context('fork').Pool(min(len(todo), os.cpu_count() or 1)) as pool:
        for (key, lite), (i, res) in zip(todo, pool.imap(one, todo)):
            n = {}
            for part, (v, f, nn, c) in res.items():
                p = Part(f'shop_{key}{part}', 'body', 'shop', 'shop', '', v, f, nn)
                p.color, p.extras = c, dict(item=p.name)
                (light if lite else full).append(p); n[part[1:] or 'inside'] = len(f)
            info.setdefault(key, i)['light' if lite else 'tris'] = n
            print(key, 'light' if lite else 'fine', n, sum(n.values()), flush=True)
    if full:
        write_glb(out, full)
    write_glb(out.replace('.glb', '-lite.glb'), light)
    json.dump(dict(slots=SLOTS, palette=PAL, blend=BLEND, gloss=GLOSS, venues=VENUES, shops=info), open(out.replace('.glb', '.json'), 'w'), indent=1, ensure_ascii=False)
    print('SHOPS', len(info))


if __name__ == '__main__':
    main()
