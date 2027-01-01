"""The big tables for groups of six that dining.py has no model for yet. Same rules, colours and slots as dining.py (which stays untouched).

    python3 shop_tables.py out/tables.glb     -> tables.glb, tables-lite.glb, tables.json

table_long5       5x1 cells, six guests, three pairs of legs (4-6)
table_big_round   3x2 cells, oval, turntable in the middle (1-6)
table_big_deck    3x2 cells, oval of planks on two barrels (5-5)
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import dining as D
from chef_common import Part, write_glb
from dining import LIGHT, Q, T, TOP, bake, cap, cloth, disc, lathe, move, post, rect, rope, skin, slab, solid
from sdf import V, smoothstep, unit

under = lambda a, b, k=.35: lambda v: k * smoothstep(a, b, v[:, 2])


def oval(a, b, m, p=2.6):
    """an oval with fuller corners than an ellipse; call it with an inset"""
    t = np.arange(m) / m * math.tau
    t = t - .16 * np.sin(4 * t) / 2                                        # more points where it turns
    c, s = np.cos(t), np.sin(t)
    f = lambda c, s: np.stack([np.sign(c) * np.abs(c) ** (2 / p) * a, np.sign(s) * np.abs(s) ** (2 / p) * b], 1)
    q = f(c, s)
    e = np.roll(q, -1, 0) - np.roll(q, 1, 0)
    d = unit(np.stack([e[:, 1], -e[:, 0]], 1))
    return lambda i=0.0: (q - d * i, d)


def table_long5():
    """three long boards with breadboard ends on three trestles, a checked runner"""
    L, W, w = 3.69, .69, .230
    out = []
    for i in (-1, 0, 1):
        out += slab('wood', rect(L - .30, w - .004, .030, Q(4, 1), at=(0, i * w)), TOP - .050, TOP - .003, .011, .010, mix=lambda v, i=i: .12 * (i == 0) + .35 * smoothstep(TOP - .02, TOP - .05, v[:, 2]))
    for s in (-1, 1):
        out += slab('woodDark', rect(.146, W, .045, Q(5, 2), at=(s * (L / 2 - .073), 0)), TOP - .052, TOP - .001, .012, .010, mix=.0)
    s, y, n = (L - .30) / 30, .105, 30
    out += cloth([(np.array([(i - n / 2) * s, (j - 1) * y]), np.array([s, 0]), np.array([0, y]), 'check' if (i + j) % 2 else 'panel') for i in range(n) for j in range(2)], (9., 9.), TOP, .003, 1)
    for x in (-1.42, 0, 1.42):
        out += slab('woodDark', rect(.085, .56, .030, Q(4, 1), at=(x, 0)), .0, .050, .012)
        out += slab('wood', rect(.075, .52, .020, Q(4, 1), at=(x, 0)), TOP - .085, TOP - .046, .006, .008, top=False)
        out += [post('wood', (x, y * .165, TOP - .080), (x, y * .215, .040), .036, .036, Q(14, 5)) for y in (-1, 1)]
    return out + slab('wood', rect(2.84, .050, .012, Q(3, 1)), .150, .200, .008, .008, mix=.35)


def turntable(a=.44, b=.30):
    """what stands in the middle: a turning board with tea, chopsticks and sauce"""
    O = oval(a, b, Q(64, 20), 2.1)
    z = TOP + .034
    out = slab('wood', O, TOP + .008, z, .010, .006, mix=lambda v: .12 + .5 * smoothstep(TOP + .02, TOP + .008, v[:, 2]))
    out.append(solid('metal', O, Q([(.034, z + .0006, 0, 1), (.048, z + .0006, 0, 1)], [(.030, z + .0012, 0, 1), (.050, z + .0012, 0, 1)])))
    out.append(lathe('cushion', Q([(0, z + .106), (.012, z + .104), (.016, z + .092), (.040, z + .082), (.062, z + .058), (.064, z + .036), (.048, z + .006), (.044, z)], [(0, z + .106), (.040, z + .084), (.066, z + .046), (.046, z)]), Q(28, 9), (-.17, .02, 0), mix=under(z + .03, z, .6)))      # tea pot
    out.append(post('cushion', (-.115, .02, z + .040), (-.070, .02, z + .078), .014, .009, Q(10, 5), k=2))
    k = np.linspace(-1.9, 1.9, Q(11, 6))
    out.append(rope('cushion', np.stack([-.225 - np.cos(k) * .030, k * 0 + .02, z + .050 + np.sin(k) * .030], 1), np.repeat(V(0, 1, 0)[None], len(k), 0), .008, Q(8, 4), False))
    out.append(lathe('paint', Q([(.034, z + .072), (.039, z + .076), (.043, z + .070), (.043, z + .010), (.038, z)], [(.036, z + .074), (.043, z + .040), (.038, z)]), Q(24, 7), (.03, .10, 0)))
    for i, (x, y) in enumerate(((-.010, .006), (.012, .010), (.000, -.014), (.016, -.008), (-.014, -.008))[:Q(5, 3)]):
        p = V(.03 + x * .6, .10 + y * .6, z + .020)
        out.append(post('woodPale' if i % 2 else 'woodDark', p + V(x * 1.9, y * 1.9, .125), p, .0055, .0046, Q(8, 3), k=2))
    out.append(lathe('woodDark', Q([(0, z + .098), (.010, z + .097), (.012, z + .080), (.022, z + .068), (.030, z + .054), (.031, z + .010), (.028, z)], [(0, z + .100), (.012, z + .084), (.031, z + .054), (.030, z)]), Q(20, 6), (.19, .06, 0)))
    for i, (x, y) in enumerate(((.10, -.10), (-.03, -.13), (.22, -.06))):
        out.append(lathe('panel', Q([(.020, z + .020), (.026, z + .034), (.030, z + .034), (.022, z)], [(.022, z + .014), (.030, z + .034), (.020, z)]), Q(18, 7), (x, y, 0)))
    return out


def table_big_round():
    """oval table for a banquet: a cloth-coloured top with a dark rim, turntable, two turned legs"""
    m = Q(96, 34)
    O = oval(1.055, .680, m)
    out = slab('wood', O, TOP - .056, TOP, .020, .016, top=False, mix=under(TOP - .02, TOP - .055))
    ring = lambda slot, a, b, z=TOP, mix=0.: skin(slot, [np.c_[O(a)[0], np.full(m, z)], np.c_[O(b)[0], np.full(m, z)]], np.tile(V(0, 0, 1), (2, m, 1)), mix)
    out += [ring('wood', .020, .062), ring('check', .062, .092), cap('panel', np.c_[O(.092)[0], np.full(m, TOP)])]
    c = D.chips(1.0, Q(300, 80), TOP + .0012, 9)
    for p in c:                                                             # terrazzo, squeezed into the oval
        x, y = p.v[:, 0].mean(), p.v[:, 1].mean()
        p.v = p.v + V(x * (.90 - 1), y * (.545 - 1), 0)
    out += [p for p in c if ((p.v[:, 0] / .50) ** 2 + (p.v[:, 1] / .36) ** 2).min() > 1]
    out += turntable()
    for x in (-.52, .52):
        out += move([lathe('woodDark', Q([(.080, .062), (.190, .050), (.262, .034), (.270, .018), (.265, 0)], [(.070, .062), (.250, .034), (.268, 0)]), Q(44, 12)),
                     lathe('wood', Q([(.210, TOP - .052), (.140, TOP - .080), (.086, TOP - .130), (.076, .190), (.088, .110), (.130, .060)], [(.200, TOP - .052), (.080, TOP - .130), (.110, .062)]), Q(32, 9), mix=lambda v: .7 * smoothstep(.12, .05, v[:, 2]) + .5 * smoothstep(TOP - .11, TOP - .05, v[:, 2]))], t=(x, 0, 0))
    return out


def table_big_deck():
    """oval of deck planks with a painted rim, on two barrels: for the pier"""
    m = Q(96, 34)
    O = oval(1.055, .680, m)
    out = slab('cushion', O, TOP - .062, TOP - .006, .018, .014, top=False, mix=under(TOP - .02, TOP - .06, .45))
    out.append(skin('cushion', [np.c_[O(.018)[0], np.full(m, TOP - .006)], np.c_[O(.060)[0], np.full(m, TOP - .006)]], np.tile(V(0, 0, 1), (2, m, 1)), .05))
    out.append(cap('woodDark', np.c_[O(.058)[0], np.full(m, TOP - .014)], mix=.6))
    p = O(.060)[0]                                                          # planks across the short side, cut by the oval
    up = p[p[:, 1] >= 0]; up = up[np.argsort(up[:, 0])]
    half = lambda x: np.interp(x, up[:, 0], up[:, 1])
    a, b = up[0, 0], up[-1, 0]
    n = 12; w = (b - a) / n
    for i in range(n):
        x0, x1 = a + i * w + .003, a + (i + 1) * w - .003
        xs = np.linspace(x0, x1, Q(7, 3)); h = half(xs) - .001
        q = np.vstack([np.c_[xs, h], np.c_[xs[::-1], -h[::-1]]])
        out.append(cap('woodPale' if i % 3 else 'wood', np.c_[q, np.full(len(q), TOP)], mix=(.0, .22, .10, .30, .05)[i % 5]))
        for sg in (-1, 1):
            if not LIGHT[0] and half((x0 + x1) / 2) > .30:
                out.append(cap('metalDark', np.c_[disc(.008, 8, ((x0 + x1) / 2, sg * .22))(0)[0], np.full(8, TOP + .0006)]))
    r = lambda z: .200 + .040 * math.sin(math.pi * np.clip(z / .35, 0, 1))
    for x in (-.50, .50):
        zs = Q((.0, .05, .11, .175, .24, .30, .345), (0, .08, .175, .27, .345))
        out.append(lathe('wood', [(r(z), z) for z in zs[::-1]], Q(36, 12), (x, 0, 0), mix=under(.12, .0, .7)))
        for z in (.070, .280):
            out.append(lathe('metalDark', [(r(z + .020) + .003, z + .020), (r(z) + .007, z), (r(z - .020) + .003, z - .020)], Q(36, 12), (x, 0, 0)))
    z = TOP                                                                 # in the middle: a rope ring with a lantern and sauces, flat enough to look over
    k = np.arange(Q(48, 18)) / Q(48, 18) * math.tau
    out.append(rope('straw', np.stack([np.cos(k) * .150, np.sin(k) * .150, k * 0 + z + .014], 1), np.repeat(V(0, 0, 1)[None], len(k), 0), .015, Q(8, 4)))
    out.append(lathe('panel', Q([(0, z + .012), (.118, z + .012), (.140, z + .020)], [(0, z + .012), (.140, z + .018)])[::-1], Q(36, 14)))
    for (x, y, s) in ((-.055, .030, 'sauceRed'), (.045, .050, 'cheese'), (.0, -.052, 'cushion')):
        out.append(lathe(s, Q([(0, z + .120), (.008, z + .118), (.010, z + .100), (.024, z + .084), (.028, z + .070), (.028, z + .020), (.025, z + .012)], [(0, z + .120), (.012, z + .098), (.028, z + .074), (.027, z + .012)]), Q(20, 7), (x, y, 0)))
    return out


PIECES = dict(table_long5=(table_long5, (5, 1), 'corner-pizza'), table_big_round=(table_big_round, (3, 2), 'alley-diner'), table_big_deck=(table_big_deck, (3, 2), 'bay-buffet'))
SEATS = {'long:5x1': {'corner-pizza': 'seat_square'}, 'big-round:3x2': {'alley-diner': 'seat_round', 'bay-buffet': 'seat_cafe'}}
TABLES = {'long:5x1': {'corner-pizza': 'table_long5'}, 'big-round:3x2': {'alley-diner': 'table_big_round', 'bay-buffet': 'table_big_deck'}}


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'tables.glb')
    full, light, info = [], [], {}
    for name, (make, tiles, venue) in PIECES.items():
        for LIGHT[0], dst in ((False, full), (True, light)):
            v, f, n, col = bake(make(), tiles)
            if LIGHT[0]:
                f = f[D.seen(v, f, low=22, at=D.SPOTS, block=~np.isin(np.round(col[f[:, 0], 1] * 63), [D.SLOTS.index(s) for s in D.FLAT]))]
            ids, g = np.unique(f, return_inverse=True)
            p = Part(name, 'body', 'dining', 'dining', '', v[ids], g.reshape(-1, 3), n[ids])
            p.color, p.extras = col[ids], dict(item=name)
            dst.append(p)
        LIGHT[0] = False
        q = full[-1]; lo, hi = q.v.min(0), q.v.max(0)
        assert max(abs(lo[0]), hi[0]) <= tiles[0] * T / 2 and max(abs(lo[1]), hi[1]) <= tiles[1] * T / 2, (name, 'sticks out of its cells', lo, hi)
        info[name] = dict(tris=len(q.f), light=len(light[-1].f), size=[round(float(x), 3) for x in hi - lo], floor=round(float(lo[2]), 4), tiles=list(tiles), venue=venue, top=TOP)
        print(name, info[name], flush=True)
    write_glb(out, full); write_glb(out.replace('.glb', '-lite.glb'), light)
    json.dump(dict(slots=D.SLOTS, palette=D.PAL, blend=D.BLEND, gloss=D.GLOSS, venues=D.VENUES, seats=SEATS, tables=TABLES, items=info), open(out.replace('.glb', '.json'), 'w'), indent=1)
    print('TABLES', len(info))


if __name__ == '__main__':
    main()
