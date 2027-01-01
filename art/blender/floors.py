"""Two floors per venue, so the kitchen and the dining room are told apart at a glance. Built by dining.py into dining.glb, one tile each:

    floor_kitchen            small square tiles, light and dark by turns
    floor_planks             dining room of the pizza shop: wooden boards, joints staggered
    floor_parquet            alley diner: blocks of three slats, every other block turned
    floor_boards             bay buffet: wide bleached boards running towards the sea
    floor_edge               wooden strip on the border between the two; lies on the front (+Z) side of its tile
    floor_corner             square knob where the strip turns a corner; lies on the front right corner of its tile

Every pattern runs on across the border of its tile, whatever tile of the same kind lies next to it. Tops at height 0; put the ground 7 mm lower or deeper.
"""
from dining import *

UNDER = -.006


def slat(slot, x0, x1, y0, y1, mix=0.0, g=.0035, sides='xXyY'):
    """one board between the lines x0..x1, y0..y1. A side that runs on into the next tile gets no gap there"""
    a, b = x0 + (g if 'x' in sides else 0), x1 - (g if 'X' in sides else 0)
    c, d = y0 + (g if 'y' in sides else 0), y1 - (g if 'Y' in sides else 0)
    if LIGHT[0]:
        return [cap(slot, [(a, c, 0), (b, c, 0), (b, d, 0), (a, d, 0)], mix=mix)]
    r = .0045                                                                       # rounded shoulders, only on real edges
    A, B, C, D = a + r * ('x' in sides), b - r * ('X' in sides), c + r * ('y' in sides), d - r * ('Y' in sides)
    out = [cap(slot, [(A, C, 0), (B, C, 0), (B, D, 0), (A, D, 0)], mix=mix)]
    q = np.array([(A, C, 0), (B, C, 0), (B, D, 0), (A, D, 0)]); o = np.array([(a, c, UNDER), (b, c, UNDER), (b, d, UNDER), (a, d, UNDER)])
    for i, (k, n) in enumerate((('y', (0, -1, 0)), ('X', (1, 0, 0)), ('Y', (0, 1, 0)), ('x', (-1, 0, 0)))):
        if k in sides:
            j = (i + 1) % 4
            out.append(P_(slot, [q[i], q[j], o[j], o[i]], [(0, 2, 1), (0, 3, 2)], [(0, 0, 1), (0, 0, 1), V(*n) + V(0, 0, .4), V(*n) + V(0, 0, .4)], [mix, mix, min(mix + .5, 1), min(mix + .5, 1)]))
    return out


def ground(slot):
    h = T / 2
    return [cap(slot, [(-h, -h, UNDER), (h, -h, UNDER), (h, h, UNDER), (-h, h, UNDER)])]


def floor_kitchen():
    out, h = ground('grout'), T / 2
    for i in range(2):
        for j in range(2):
            out += slat('tileB' if (i + j) % 2 else 'tileA', (i - 1) * h, i * h, (j - 1) * h, j * h, (0, .18, .10, .04)[i * 2 + j])
    return out


def floor_planks(n=4, tone=(.05, .55, .25, .75)):
    """odd rows have their joint on the border of the tile, even rows in the middle and run on into the next tile"""
    out, h, w = ground('plankGap'), T / 2, T / n
    for i in range(n):
        y0, y1 = -h + i * w, -h + (i + 1) * w
        if i % 2 == 0:
            out += slat('plank', -h, h, y0, y1, tone[i])
        else:
            out += slat('plank', -h, 0, y0, y1, tone[i], sides='XyY') + slat('plank', 0, h, y0, y1, tone[i], sides='xyY')
    return out


def floor_boards():
    return move(floor_planks(3, (.10, .50, .28)), turn(math.pi / 2))


def floor_parquet():
    out, h = ground('plankGap'), T / 2
    for i in range(2):
        for j in range(2):
            for k in range(3):
                a, w = (k * h / 3, (k + 1) * h / 3), (0, h)
                x, y = (a, w) if (i + j) % 2 else (w, a)
                out += slat('plank', (i - 1) * h + x[0], (i - 1) * h + x[1], (j - 1) * h + y[0], (j - 1) * h + y[1], ((.10, .45, .25), (.60, .30, .50))[(i + j) % 2][k], .0028)
    return out


def floor_edge():
    """low rounded strip along the front border of the tile"""
    h = T / 2
    p = Q([(-.034, UNDER, -1, .2), (-.030, .006, -.7, .7), (-.018, .011, -.2, 1), (.018, .011, .2, 1), (.030, .006, .7, .7), (.034, UNDER, 1, .2)], [(-.034, UNDER, -1, .5), (-.022, .010, -.3, 1), (.022, .010, .3, 1), (.034, UNDER, 1, .5)])
    G = np.array([[(x, -h + y, z) for y, z, _, _ in p] for x in (-h, h)])
    return [skin('sill', G, np.array([[(0, a, b) for _, _, a, b in p]] * 2), np.tile([.6 if z < 0 else 0. for _, z, _, _ in p], 2), False)]


def floor_corner():
    h = T / 2
    return slab('sill', rect(.076, .076, .010, Q(3, 1), at=(h, -h)), UNDER, .014, .005, mix=.15)


_dining = {'corner-pizza': 'floor_planks', 'alley-diner': 'floor_parquet', 'bay-buffet': 'floor_boards'}
PIECES = {n: (globals()[n], (1, 1), v) for n, v in dict(floor_kitchen='', floor_planks='corner-pizza', floor_parquet='alley-diner', floor_boards='bay-buffet', floor_edge='', floor_corner='').items()}
INFO = {v: dict(kitchen='floor_kitchen', dining=n, edge='floor_edge', corner='floor_corner') for v, n in _dining.items()}
