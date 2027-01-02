"""Levels with two screens: two rooms that share one row (or column) of the map. One file per level.

    python3 shop_zones.py out/late            -> out/late/<id>.glb, <id>-lite.glb, <id>.json        SHOPS=4-5 : only that one, FAST=1 : light only

The game shows one room at a time, so every room is a complete shop of its own: shop_<id>_a and shop_<id>_b, each with the parts _walls, _out, _glass, _shade
(see shops.py). Show only the set of the room the camera looks at. The wall between the two rooms is only in the set of the room in front of it; it would hide
the guests of the other one. Origin of every node = middle of the whole map on the floor, the game's own origin.

In here everything is in cells of the whole map, for both rooms.
"""
import json, math, multiprocessing, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shop_parts_3 as S
import shopkit as K
from chef_common import Part, write_glb
from dining import Q, T
from shopkit import Arc, Hole, TH, TOP, hang, lid
from shop_base import HIGH, LOW, Shop

def level_grid(lid):
    """the map of a level, read from its data file so the two never drift apart"""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'levels', 'data', lid + '.json'), encoding='utf-8') as f:
        return json.load(f)['grid']


DOOR = .600                                                              # half the width of a doorway for one of the doors of doors.py, in cells


class Zone(Shop):
    def __init__(s, key, venue, rows, rect, pts, closed=True, palette=None):
        s.key, s.venue, s.rows, s.rect, s.palette = key, venue, rows, rect, palette or {}
        s.W, s.H = rect[2:]                                                  # the screen; the rest of the map lies around it
        s.mid, s.map = (rect[0] + s.W / 2, rect[1] + s.H / 2), (len(rows[0]), len(rows))
        s.top = lambda x, z: np.full(np.shape(z), HIGH)
        s.solid, s.out, s.glass, s.shade, s.floor, s.waist, s.gates = [], [], [], [], [], [], []
        s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=closed)
        s.seg = {k: p for k, p in zip(who, s.prims)}

    def xy(s, cx, cz):
        return np.array([(cx - s.mid[0]) * T, (s.mid[1] - cz) * T])

    def cell(s, p):
        p = np.asarray(p)
        return p[..., 0] / T + s.mid[0], s.mid[1] - p[..., 1] / T

    @property
    def offset(s):
        """from the middle of this screen to the middle of the map, metres, z up"""
        return np.array([(s.mid[0] - s.map[0] / 2) * T, (s.map[1] / 2 - s.mid[1]) * T, 0.])

    def g(s, i):
        return s.seg[(i, 'line')]

    def arc(s, i):
        return s.seg[(i, 'arc')]

    def tiled(s, mask, kitchen='floor_kitchen', dining_='floor_planks', base='grout', under=None):
        """floor pieces from a picture of the floor of the whole map: k = kitchen, d = dining room, blank = none, x = floor of its own (nothing laid here)"""
        W, H = s.map
        out, at = [], lambda x, z: mask[z][x] if 0 <= z < len(mask) and 0 <= x < W else ' '
        put = lambda n, x, z, yaw=0: out.append([n, round(float((x + .5 - W / 2) * T), 4), round(float((z + .5 - H / 2) * T), 4), yaw])
        soft = lambda c: 'd' if c == 'x' else c
        meet = lambda a, b: {soft(a), soft(b)} == {'k', 'd'}
        for z in range(len(mask)):
            for x in range(W):
                if at(x, z) in 'kd':
                    put(kitchen if at(x, z) == 'k' else dining_, x, z)
                if meet(at(x, z), at(x, z + 1)):
                    put('floor_edge', x, z)
                if meet(at(x, z), at(x + 1, z)):
                    put('floor_edge', x, z, 90)
        s.floor = out
        s.solid.append(lid(base, np.array([s.xy(*q) for q in under]) if under else np.vstack([p.at(p.steps(9))[:-1] if isinstance(p, Arc) else p.at(np.array([0.])) for p in s.prims]), -.0075))

    # -------------------------------------------------------------- things every room needs
    def bench(s, x0, z0, x1, z1, wall='', face='', r=.05, cross=5, body='cab', front='cabDoor', skip=(), top='top'):
        """a straight counter from corner to corner, in cells. wall = sides that touch a wall (l r t b): a hair longer there; face = sides with doors, one per cell"""
        e = .025
        a, b, c, d = x0 - e * ('l' in wall), z0 - e * ('t' in wall), x1 + e * ('r' in wall), z1 + e * ('b' in wall)
        rr = lambda p, q: 0 if p in wall or q in wall else r
        doors = []
        for f in face:
            n = int(round((x1 - x0) if f in 'tb' else (z1 - z0)))
            for i in range(n):
                if i in skip:
                    continue
                q = i + .5
                doors.append({'t': (x0 + q, z0 + .034 / T, 180, .62), 'b': (x0 + q, z1 - .034 / T, 0, .62), 'l': (x0 + .034 / T, z0 + q, -90, .62), 'r': (x1 - .034 / T, z0 + q, 90, .62)}[f])
        L, along = max(x1 - x0, z1 - z0), x1 - x0 >= z1 - z0
        J = [((a + .03, b + (d - b) * k), (c - .03, b + (d - b) * k)) if along else ((a + (c - a) * k, b + .03), (a + (c - a) * k, d - .03)) for k in (.34, .67)]
        n = int(L / 2.1)
        for i in range(n):                                                    # butt joints of the boards, never two in a line
            k, t = (i * cross) % 3, (i + .5 + .13 * ((i * 7) % 3 - 1)) / n * L
            lo, hi = (0, .34, .67)[k] , (.34, .67, 1)[k]
            J.append(((x0 + t, b + (d - b) * lo + .03 * (k == 0)), (x0 + t, b + (d - b) * hi - .03 * (k == 2))) if along else ((a + (c - a) * lo + .03 * (k == 0), z0 + t), (a + (c - a) * hi - .03 * (k == 2), z0 + t)))
        return s.counter([(a, b, rr('l', 't')), (c, b, rr('r', 't')), (c, d, rr('r', 'b')), (a, d, rr('l', 'b'))], doors=doors, joints=J, body=body, front=front, top=top)

    def partition(s, p, gates, hatch, wall=None, slot='wood', posts=4, z1=.99, arch=(1.34, .26), **k):
        """the wall between the two rooms, seen from the room in front of it: doorways to walk through and one long opening above the counter both rooms use.
        gates = [(from, to)], hatch = (from, to) in cells along the wall"""
        holes, c = [], lambda a, b: s.u(p, (a + b) / 2, s.cell(p.at(np.array(0.)))[1])
        for a, b in gates:
            holes.append(Hole(c(a, b), (b - a) * T, -.012, arch[0], arch[1], glass=False)); s.gates.append([round(float(x), 3) for x in (a - .20, s.cell(p.at(np.array(0.)))[1] - .35, b + .20, s.cell(p.at(np.array(0.)))[1] + .10)])
        w = Hole(c(*hatch), (hatch[1] - hatch[0]) * T, TOP - .03, z1, 0, glass=False)
        s.wall(p, holes=holes + [w], base=False, **{**dict(low=None), **k})
        for h in holes:
            s.solid += hang(p, S.gateway(h, slot), h.u)
        s.solid += hang(p, S.counter_hatch(w, posts, slot), w.u)
        return w


# ------------------------------------------------------------------ output
def one(job):
    import shops
    make, light = job
    s, res = shops.build(make, light)
    o = s.offset
    info = dict(node=f'shop_{s.key}', name=s.name, rect=list(s.rect), floor=s.floor, waist=s.waist, gates=s.gates)
    return info, dict(venue=s.venue, map=s.rows, cells=list(s.map), palette=s.palette, hall=getattr(s, 'hall', {})), {k: (v + o, f, n, c) for k, (v, f, n, c) in res.items()}


def main():
    import shops
    from shops_late import LEVELS
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'late')
    os.makedirs(out, exist_ok=True)
    only = os.environ['SHOPS'].split(',') if os.environ.get('SHOPS') else list(LEVELS)
    todo = [(key, i, lite) for key in only for i in range(2) for lite in (False, True) if lite or not os.environ.get('FAST')]
    parts, info = {}, {}
    with multiprocessing.get_context('fork').Pool(min(len(todo), os.cpu_count() or 1)) as pool:
        for (key, i, lite), (zone, shop, res) in zip(todo, pool.imap(one, [(LEVELS[k]['zones'][i], l) for k, i, l in todo])):
            n = {}
            for part, (v, f, nn, c) in res.items():
                p = Part(zone['node'] + part, 'body', 'shop', 'shop', '', v, f, nn)
                p.color, p.extras = c, dict(item=p.name)
                parts.setdefault((key, lite), []).append(p); n[part[1:] or 'inside'] = len(f)
            q = info.setdefault(key, {**shop, 'door': LEVELS[key]['door'], 'places': LEVELS[key]['places'], 'stands': LEVELS[key].get('stands', False), 'zones': [None, None]})
            q['palette'], q['hall'] = shop['palette'], shop['hall']
            z = q['zones'][i] or zone; z['light' if lite else 'tris'] = n; q['zones'][i] = z
            print(zone['node'], 'light' if lite else 'fine', n, sum(n.values()), flush=True)
    for (key, lite), p in parts.items():
        write_glb(os.path.join(out, f'{key}{"-lite" if lite else ""}.glb'), p)
    for key, i in info.items():
        json.dump(dict(slots=shops.SLOTS, palette=shops.PAL, blend=shops.BLEND, gloss=shops.GLOSS, venues={i['venue']: shops.VENUES.get(i['venue'], {})}, shops={key: i}), open(os.path.join(out, key + '.json'), 'w'), indent=1, ensure_ascii=False)
    print('LEVELS', len(info))


if __name__ == '__main__':
    main()
