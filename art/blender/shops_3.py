"""4-5 (garden terrace with a kitchen behind it) and 4-6 (food court in a shopping arcade). Two rooms each, see shop_zones.py. Everything in cells of the whole map."""
from shop_parts_3 import *
import shop_parts_3 as S
import shopkit as K
from shopkit import Hole, TH, TOP, hang, run
from shop_base import HIGH, LOW, ground, lawn, paving, slabs, strip
from shop_zones import DOOR, Zone
from shops_2 import W, bed, put_all
from dining import T

PZ = 'corner-pizza'


def ends(s, spots, w=.20, slot='wood'):
    """posts where a high wall stops"""
    for x, z in spots:
        s.put(S.pillar(HIGH + .06, w, slot, foot=False), x, z)


def nook(s, x, z, things, h=.10, box=None):
    """a corner cell nobody can use: a low step with goods on it, never something that looks like a counter. things = [(parts, dx, dz, yaw)] from the middle of the cell"""
    a, b, c, d = box or (x, z, x + 1, z + 1)
    s.step([(a, b, 0), (c, b, 0), (c, d, 0), (a, d, 0)], h)
    for p, dx, dz, yaw in things:
        s.put(p, x + .5 + dx, z + .5 + dz, h, yaw)


def border(s, d=.10, w=.09, z=.0022, slot='cap', mix=.1):
    """a line of darker stone along the walls"""
    from shop_base import footprint
    a, b = footprint(s, d), footprint(s, d + w)
    n = min(len(a), len(b))
    s.solid.append(skin(slot, [np.c_[a[:n], np.full(n, z)], np.c_[b[:n], np.full(n, z)]], np.tile(V(0, 0, 1), (2, n, 1)), mix, False))


# ------------------------------------------------------------------ 4-5
MAP_45 = ['######E#####', '#,,,,,,,,,,#', '#,h,h,,,,,,#', '#,ttth,hth,L', '#,h,h,,,,,,L', 'T,,,,hth,t,=', 'D,,,,,,,,h,D', '#.=C===W==.#', 'O..........=', 'O..........=', 'O..........T', '1.....=....4', '1.....=....C', '#.....=....#', '#1=2C2#C3=3#']
PAL_45 = dict(wall='#f0dabb', wallDeep='#d3ad86', wain='#8b9a72', wainB='#97a57e', wainDeep='#67774f', trim='#f6ecd8', trimDeep='#d9c6a2', reveal='#ead3b0', cap='#b7755a', capDeep='#8c533e', tile='#f3ead6', tileB='#e6d8bd', grout='#c9b594',
              brick='#c48563', brickB='#b27353', cab='#8f9d77', cabDeep='#6b7a55', cabDoor='#9dab86', top='#a9764f', topDeep='#7d5237', wood='#a5795a', woodDark='#765238', woodPale='#d3b48b', lamp='#c9a24e', lampDeep='#93702c', cloth='#c98a62', kick='#5b4a3c',
              pave='#e0b592', paveB='#cd9a75', paveDeep='#b18362', grass='#8ba56c', grassDeep='#69874f', leaf='#7f9f69', leafDark='#557349', road='#cdbd9d', roadDeep='#b3a180', line='#efe4c8')
HALL_45 = dict(tileA='#f1e7d3', tileB='#d8bd9b', grout='#ab9675', check='#b98a68', fabric='#8fa07a', fabricDeep='#6d7f59', cushion='#8fa07a')


def seam_45(s):
    """the row both rooms share, and what stands along the side walls close to it"""
    s.bench(2, 7, 7, 8, face='b', r=.12)
    s.bench(8, 7, 10, 8, face='b', r=.12, cross=2)
    for z in (8.5, 9.5, 10.5):
        s.put(S.hearth(), .5, z, 0, -90)
    s.bench(11, 8, 12, 10, 'r', 'l', cross=3); s.bench(0, 11, 1, 13, 'l', 'r', cross=3); s.bench(11, 11, 12, 13, 'r', 'l', cross=3)


def nooks_45(s):
    nook(s, 0, 7, [(S.firewood((4, 3, 2), .052, .30), -.10, -.16, 0), (S.basket(.24, .18, .13), -.04, .26, 0)], box=(-.02, 7, 1, 8))
    nook(s, 11, 7, [(S.barrel(.135, .32), .10, -.18, 0), (S.crate(.34, .24, .15, 'bottle', 2), .0, .24, 0)], box=(11, 7, 12.02, 8))


def shop_4_5_a():
    """the terrace: a round glazed garden room, brick below, arches all the way round, stone slabs on the floor, strings of lights"""
    a, b, z0, L, R, r = 6.5 - DOOR, 6.5 + DOOR, .134, .45, 11.55, 1.9
    pts = [(b, z0, 0), (R, z0, r), (R, 2.97, 0), (12.03, 2.97, 0), (12.03, 12.4, 0), (-.03, 12.4, 0), (-.03, 4.97, 0), (L, 4.97, 0), (L, z0, r), (a, z0, 0)]
    s = Zone('4-5_a', PZ, MAP_45, (0, 0, 12, 8), pts, False, PAL_45); s.name, s.hall = '露台', HALL_45
    g, dado = s.g, dict(low=('brick', .34), rail='trim', base=False)
    tall = dict(z0=.44, z1=1.66, rise=.42, bars=(2, 3))
    for i in (1, 8):                                                          # the round corners: two arches each
        p = s.arc(i); hs = [Hole(p.L * k, .84, style='wood', **tall) for k in (.27, .73)]
        s.wall(p, holes=hs, **dado)
        for h in hs if i == 8 else hs[:1]:
            s.sun(p, h, (.55, .18 if i == 8 else -.1))
    p = g(8); s.wall(p, holes=[W(s, p, 3.30, z0, .92, **tall), W(s, p, 4.92, z0, .92, **tall)], **dado)
    p = g(0); s.wall(p, holes=[W(s, p, 9.02, z0, .92, **tall)], **dado)
    s.solid += hang(p, S.menu_pizza(.62, .54), s.u(p, 7.76, z0), .90)
    p = g(7); w = W(s, p, L, 3.30, .92, **tall); s.wall(p, holes=[w], close=(-1,), **dado); s.sun(p, w)
    s.wall(g(1), close=(1,), **dado)
    s.wall(g(2), None, base=False); s.wall(g(6), None, base=False)
    kit = dict(low=None, tile=('tile', .50, 1.25), base=False)
    p = g(3); s.wall(p, holes=[W(s, p, 12, 6.02, .92, .74, 1.62, .30), W(s, p, 12, 8.95, .92, .74, 1.62, .30)], **kit)
    p = g(5); s.wall(p, holes=[W(s, p, 0, 6.02, .92, .74, 1.62, .30)], **kit)
    s.lintel(1.24)
    s.band([g(i) for i in (0, 1, 7, 8)] + [s.arc(1), s.arc(8)], 1.80)
    for x, z in ((L, 4.86), (R, 2.86)):
        s.put(S.pillar(HIGH - .02), x, z)

    seam_45(s)
    s.bench(11, 3, 12, 7, 'r', 'l')
    s.bench(0, 6, 1, 7, 'l', 'r', r=.06)
    for z in (3.5, 4.5):
        s.put(S.soda(), 11.5, z, 0, -90)
    nooks_45(s)

    # on the walls
    p = g(3); s.solid += hang(p, S.shelf(1.10, [(-.44, S.bowls(3)), (-.28, move(cup(), t=(0, 0, 0))), (-.16, cup()), (-.04, cup(band_='gold')), (.10, S.jar(.040, .10, fill='red')), (.24, S.bottle('leafDark')), (.33, S.bottle('crisp', .15)), (.46, S.plates(4))]), s.u(p, 12, 4.02), 1.16)
    p = g(5); s.solid += hang(p, S.peel(.62, .105), s.u(p, 0, 7.35), .52)
    for q, u, h in ((g(8), s.u(g(8), 4.11, z0), 1.18), (g(8), s.u(g(8), 2.52, z0), 1.18), (g(0), s.u(g(0), 8.28, z0) + .02, 1.18), (g(0), s.u(g(0), 9.80, z0), 1.18), (g(7), s.u(g(7), L, 4.42), 1.18)):
        s.solid += hang(q, S.sconce(), u, h)
    f = lambda x, z, h: (*s.xy(x, z), h)
    for (p0, p1, n) in ((f(.66, 4.7, 1.62), f(1.10, 1.02, 1.62), 10), (f(1.10, 1.02, 1.62), f(5.62, .36, 1.52), 12), (f(7.38, .36, 1.52), f(10.95, 1.05, 1.62), 10), (f(10.95, 1.05, 1.62), f(11.40, 2.72, 1.62), 5)):
        s.solid += S.garland(p0, p1, n, .13)

    # things that stand in the strip nobody can walk on
    s.put(S.pot_plant('ball', 1.45, 2), .80, .72)
    s.put(S.barrel(.130, .30), .72, 4.42); s.put(S.lantern(1.2), .72, 4.42, .30)
    s.put(S.basket(.30, .20, .14), 11.20, 2.45, 0, 90); s.put(S.pillow('cloth', .16), 11.22, 2.44, .10, 80)
    s.put(S.umbrella_stand(), 10.62, .52)
    s.put(S.flower_stand(.80, 2), 5.46, .52); s.put(S.easel(.50, .30), 7.52, .56, 0, -14)

    garden(s)
    x = lambda c: (c - s.mid[0]) * T
    y = lambda c: (s.mid[1] - c) * T
    s.solid += paving(s, x(-.03), x(12.03), y(7.0), y(0), .0, .56, 3, skip=lambda u, v: s.inside((u, v)) < -.16)
    border(s)
    s.tiled([' ' + 'x' * 10 + ' '] + ['x' * 12] * 6 + ['k' * 12] * 5)
    return s


def shop_4_5_b():
    """the kitchen behind the terrace: a wall with two archways and a long hatch above the topping counter, three ovens under a copper hood, round corners in front"""
    pts = [(-.03, 6.97, 0), (12.03, 6.97, 0), (12.03, 15.03, 1.3), (-.03, 15.03, 1.3)]
    s = Zone('4-5_b', PZ, MAP_45, (0, 7, 12, 8), pts, True, PAL_45); s.name, s.hall = '廚房', HALL_45
    g = s.g
    p = g(0); s.partition(p, [(.967, 2.033), (9.967, 11.033)], (2.22, 9.78), tile=('subway', .0, 9.))
    s.solid += hang(p, S.hanging_pans(1.30, 6), s.u(p, 4.05, 6.97), 1.16) + hang(p, S.slips(1.20, 7), s.u(p, 7.55, 6.97), 1.085, .032)
    s.solid += hang(p, S.awning(.98, .20, .12, 7, ('trim', 'cloth')), s.u(p, 1.5, 6.97), 1.50) + hang(p, S.awning(.98, .20, .12, 7, ('trim', 'cloth')), s.u(p, 10.5, 6.97), 1.50)
    kit = dict(low=None, tile=('subway', .50, 1.25), base=False)
    p = g(3); s.wall(p, holes=[W(s, p, 0, 12.35, .92, .74, 1.62, .30)], **{**kit, 'tile': ('subway', .0, 9.)})
    s.solid += hang(p, S.hood(2.05, .66, .40), s.u(p, 0, 9.5), 1.22)
    p = g(1); s.wall(p, holes=[W(s, p, 12, 8.95, .92, .74, 1.62, .30), W(s, p, 12, 12.25, .92, .74, 1.62, .30)], **kit)
    s.solid += hang(p, S.shelf(.74, [(-.27, S.jar(.040, .085, fill='red')), (-.16, S.jar(.040, .070, fill='gold')), (-.05, S.jar(.036, .090, fill='leafB')), (.10, S.bowls(4)), (.26, S.plates(5))]), s.u(p, 12, 10.55), .92)
    s.solid += hang(p, S.shelf(.80, [(-.24, S.pizza_boxes(5)), (.05, S.basket(.22, .15, .12)), (.29, S.bottle('leafDark', .19, .026))], .20), s.u(p, 12, 10.55), 1.38)
    for q in (s.arc(2), g(2), s.arc(3)):
        s.wall(q, None, base=False, outer='mortar', tall=LOW)
    s.clad([s.arc(2), g(2), s.arc(3)], .0, LOW - .01, seed=4)
    ends(s, ((-.03 - .080 / T, 13.70), (12.03 + .080 / T, 13.70)))
    s.band([g(1), g(3)], 1.80)

    seam_45(s)
    s.bench(1, 14, 6, 15, 'b', 't'); s.bench(7, 14, 11, 15, 'b', 't', cross=3)
    s.bench(6, 11, 7, 14, '', 'l', r=.12, cross=2)
    # corner cells: a raised brick step, no counter
    s.step([(-.03, 13.0, 0), (1.0, 13.0, 0), (1.0, 15.0, 0), (-.03 + 1.3, 15.03, 0), (.33, 14.65, 0), (-.03, 13.73, 0)], .10)
    s.step([(11.0, 13.0, 0), (12.03, 13.0, 0), (12.03, 13.73, 0), (11.67, 14.65, 0), (12.03 - 1.3, 15.03, 0), (11.0, 15.0, 0)], .10)
    s.put(S.firewood((5, 4, 3, 2), .048, .30), .44, 13.42, .10); s.put(S.barrel(.110, .24), .74, 14.36, .10)
    s.put(S.sack(1.0), 11.42, 13.42, .10); s.put(S.sack(.80, full='tileB'), 11.70, 13.62, .10, 30); s.put(S.tins(), 11.34, 14.24, .10, 10)
    nook(s, 6, 14, [(S.sack(1.15), -.18, -.12, 0), (S.barrel(.105, .26), .24, .10, 0), (S.tins(), -.16, .30, 8)], box=(6.0, 14.0, 7.0, 15.02))
    nooks_45(s)

    garden(s)
    x = lambda c: (c - s.mid[0]) * T
    y = lambda c: (s.mid[1] - c) * T
    s.solid += paving(s, x(-.03), x(12.03), y(7.0), y(0), .0, .56, 3)
    s.tiled(['x' * 12] * 7 + ['k' * 12] * 7 + [' ' + 'k' * 10 + ' '], under=[(-.03, 0), (12.03, 0), (12.03, 13.9), (11.4, 14.9), (.6, 14.9), (-.03, 13.9)])
    return s


def garden(s):
    """a garden at dusk: lawn, clipped hedges, slim cypresses, lanterns; a gravel lane along the front of the kitchen"""
    z = -.009
    out = lambda parts, x, zz, h=z, yaw=0: s.put(parts, x, zz, h, yaw, 'out')
    s.out.append(ground(s, 'grass', [(-9, -8), (21, -8), (21, 22), (-9, 22)], z - .004, mix=.12))
    s.out.append(ground(s, 'road', [(-9, 16.05), (21, 16.05), (21, 19.5), (-9, 19.5)], z, mix=.1))
    s.out += [strip(s, 'line', [(-9, 16.05), (21, 16.05)], .10, z + .012, off=-.05)[0]]
    s.out += slabs(s, [(-2.2, 7.2), (-2.2, 16.0)], .50, z + .004, .42, slots=('road', 'line'), seed=3) + slabs(s, [(14.8, 16.0), (14.8, 6.4)], .50, z + .004, .42, slots=('road', 'line'), seed=5)
    s.out += slabs(s, [(6.5, -.35), (6.5, -5.5)], .62, z + .004, .46, slots=('road', 'line'), seed=8, off=-.31)
    out(S.hedge(6.5, .34, .40, seed=2), 2.0, -2.5); out(S.hedge(6.5, .34, .40, seed=4), 11.6, -2.5)
    for x, zz, yaw, L in ((-3.3, 2.0, 90, 5.4), (15.6, 2.0, 90, 5.4)):
        out(S.hedge(L, .34, .42, seed=int(L * 3 + x)), x, zz, z, yaw)
    for i, (x, zz, h) in enumerate(((-.35, -.75, 1.75), (12.45, -.75, 1.7), (-1.6, 3.2, 1.6), (13.7, 1.2, 1.65), (4.1, -1.9, 1.8), (9.6, -1.9, 1.7), (-1.05, 6.55, 1.45), (16.0, 10.2, 1.6))):
        out(S.cypress(h, .20, i), x, zz)
    for x, zz in ((2.2, -1.25), (8.2, -1.25), (13.4, 3.2), (13.5, 9.9)):
        out(S.lawn_lamp(), x, zz, z + .004)
    for x, zz, L, yaw, sd in ((3.6, -.42, 2.0, 0, 3), (9.4, -.42, 1.7, 0, 4), (-.28, 3.3, 2.0, 90, 5), (-1.0, 12.6, 1.7, 90, 6), (13.0, 11.6, 1.9, 90, 7)):
        bed(s, x, zz, L, yaw, sd)
    for x, zz, k in ((-2.35, .7, 0), (14.35, .3, 1), (-2.3, 7.3, 1)):               # tables on the lawn, with a parasol
        out(S.parasol(1.42, .66, ('trim', ('wain', 'red')[k])), x, zz); out(S.cafe_table(), x, zz)
    out(S.bench(1.1), 14.2, 13.7, z, -80); out(S.crate(), -1.0, 9.95, z, 100)
    out(S.bicycle('wain'), -1.35, 14.75, z, 70); out(S.barrel(.150, .34), 12.75, 13.85) if s.key[-1] == 'b' else None
    put_all(s, S.planter(1.3, .28, .20, slot='brick', seed=5), [(3.4, 15.72), (8.6, 15.72)], z, 'out')


# ------------------------------------------------------------------ 4-6
MAP_46 = [
    '#########E###',
    '#,,,,,,,,,,,#',
    '#,h,,,h,h,,,#',
    '#,t,httttth,=',
    '#,h,,,h,h,,,L',
    'D,,,,,,,,,,,I',
    'D,hth,,hth,,#',
    '=,,,,,,,,,,,T',
    '#.=C=====W=.#',
    'O...........=',
    'O...........W',
    'O...........=',
    'O...C...C...5',
    '=...C...=...4',
    '#...=...C...#',
    '#1=1#2C2#3=T#',
]
PAL_46 = dict(wall='#efe8dc', wallDeep='#cfc2ae', wain='#8b5d66', wainB='#96676f', wainDeep='#694550', trim='#f7f1e4', trimDeep='#dccfb6', reveal='#e8dcc6', cap='#6d4f45', capDeep='#4f3831', tile='#f2efe6', tileB='#e4dfd2', grout='#c5bcab',
              brick='#8b5d66', brickB='#7d525c', mortar='#b9a59c', cab='#d9a94e', cabDeep='#a97c31', cabDoor='#e4b95f', top='#7a5744', topDeep='#573c2e', wood='#8c6650', woodDark='#614536', woodPale='#cda987', lamp='#d2a24a', lampDeep='#9b7230', cloth='#8b5d66', kick='#4d3d38',
              pave='#ece5d8', paveB='#ddd2c1', paveDeep='#b7a994', road='#cbb9a4', roadDeep='#b29f88', line='#f2ede2', water='#7fb3bf', waterDeep='#5b8f9d', red='#c25b4a')
HALL_46 = dict(tileA='#efeae0', tileB='#c2b7ac', grout='#93877c', check='#8b5d66', checkDark='#744b54', fabric='#9a6872', fabricDeep='#744b54', cushion='#9a6872')


def inlay(s, x0, z0, x1, z1, slot='cloth', r=.085, z=.0016):
    """small diamonds where the big floor stones meet"""
    for i in range(x0, x1 + 1):
        for j in range(z0, z1 + 1):
            c = s.xy(i, j)
            s.solid.append(S.quad(slot, [(c[0] + r, c[1], z), (c[0], c[1] + r, z), (c[0] - r, c[1], z), (c[0], c[1] - r, z)], (0, 0, 1), .0))


def seam_46(s):
    s.bench(2, 8, 9, 9, face='b', r=.06); s.bench(10, 8, 11, 9, face='b', r=.06, cross=2)
    for z in (9, 10, 11, 12):
        s.put(S.hearth(), .5, z + .5, 0, -90)
    s.bench(12, 9, 13, 10, 'r', 'l', r=.04); s.bench(12, 11, 13, 14, 'r', 'l', r=.04, cross=3); s.bench(0, 13, 1, 14, 'l', 'r', r=.05)
    nook(s, 0, 8, [(S.firewood((4, 3, 2), .052, .30), -.10, -.16, 0), (S.tins(), .02, .28, 0)], box=(-.02, 8, 1, 9))
    nook(s, 12, 8, [(S.crate(.40, .28, .17, 'bottle', 2), -.02, .22, 0), (S.pizza_boxes(9), .02, -.20, 6)], box=(12, 8, 13.02, 9))


def shop_4_6_a():
    """the seats under the glass roof of a shopping arcade: cut corners, shop windows all along the back, stone floor with small diamonds, toy machines in a bay on the left (13x16 layout: 9-row atrium)"""
    a, b, z0, R = 9.5 - DOOR, 9.5 + DOOR, .134, 12.55
    pts = [(b, z0, 0), (11.35, z0, 0), (R, 1.334, 0), (R, 2.97, 0), (13.03, 2.97, 0), (13.03, 13.4, 0), (-.03, 13.4, 0), (-.03, 1.364, 0), (1.20, z0, 0), (a, z0, 0)]
    s = Zone('4-6_a', PZ, MAP_46, (0, 0, 13, 9), pts, False, PAL_46); s.name, s.hall = '中庭', HALL_46
    g, dado = s.g, dict(low=('board', .30), rail='lamp', base=False)
    p = g(8); us = [2.62, 5.05, 7.46]
    s.wall(p, holes=[W(s, p, x, z0, 1.56, .38, 1.72, .0, (3, 1)) for x in us], **dado)
    for x, k, c in zip(us, ('clothes', 'bakery', 'toys'), ('petalB', 'petalA', 'wallDeep')):
        s.put(S.shop_window(k, 1.66, 1.62, .60, c), x, z0 - (TH + .012) / T, .22, 0, 'out')
    s.wall(g(0), **dado); s.wall(g(2), close=(1,), **dado)
    for i in (1, 7):
        p = g(i); s.wall(p, holes=[Hole(p.L / 2, .74, .38, 1.72, .0, (2, 1), 'wood')], **dado)
    s.wall(g(3), None, base=False)
    tile = dict(low=None, tile=('subway', .50, 1.25), base=False)
    p = g(4); s.wall(p, holes=[W(s, p, 13, 10.5, 1.10, .74, 1.62, .0, (2, 1))], **tile)
    p = g(6); s.wall(p, holes=[], **dado)
    s.lintel(1.24)
    s.band([g(i) for i in (0, 1, 2, 6, 7, 8)], 1.80, 'lamp')
    s.put(S.pillar(HIGH - .02, foot=False), R, 2.86)
    for x in (3.84, 6.25, 8.70, 10.30):                                     # flat pillars between the windows, brass foot and head
        p = g(8) if x < 9 else g(0); u = s.u(p, x, z0)
        s.solid += hang(p, S.box('trim', .17, HIGH - .02, .040, 0, HIGH / 2, 0, .008, 1, .1) + S.box('lamp', .20, .060, .052, 0, .33, 0, .008, 1) + S.box('lamp', .20, .050, .052, 0, 1.46, 0, .008, 1), u)
        s.solid += hang(p, S.sconce(), u, 1.02, .040)

    seam_46(s)
    s.bench(0, 5, 1, 8, 'l', 'r', r=.05); s.bench(12, 3, 13, 6, 'r', 'l', r=.05)
    s.put(S.soda(), 12.5, 4.5, 0, -90); s.put(S.soft_serve(), 12.62, 5.5, 0, -90)
    s.step([(12.0, 6.0, 0), (13.02, 6.0, 0), (13.02, 7.0, 0), (12.0, 7.0, 0)], .08); s.put(S.capsules(1, .62, ('water',)), 12.66, 6.5, .08, -90)
    # the bay on the left (rows 2..4 '#' strictly inside col 0)
    s.put(S.claw_machine(1.36), .40, 4.38, 0, 90); s.put(S.capsules(3, .84), .30, 3.16, 0, 90)
    s.put(S.easel(.52, .32), 8.42, .58, 0, 10); s.put(S.umbrella_stand(), 10.62, .52)

    # on the walls
    p = g(4); s.solid += hang(p, S.sign_box(.92, .27, 'cup', 'bulb', 'wainDeep'), s.u(p, 13, 5.0), 1.22) + hang(p, S.shelf(.66, [(-.22, move(S.cup(), t=(0, 0, 0))), (-.11, S.cup()), (.0, S.cup(band_='gold')), (.14, S.cone()), (.25, S.cone())]), s.u(p, 13, 7.35), .92)
    p = g(6); s.solid += hang(p, S.banner(.34, .66, 'cloth', 0), s.u(p, 0, 6.05), 1.50) + hang(p, S.banner(.34, .66, 'cab', 2), s.u(p, 0, 7.15), 1.50) + hang(p, S.clock(.13), s.u(p, 0, 5.36), 1.42)
    p = g(2); s.solid += hang(p, S.banner(.32, .62, 'cloth', 1), p.L * .5, 1.50)

    arcade(s)
    x, y = lambda c: (c - s.mid[0]) * T, lambda c: (s.mid[1] - c) * T
    s.solid += paving(s, x(0), x(13), y(8.0), y(0), .0, T, 5, skip=lambda u, v: s.inside((u, v)) < -.30 or v > y(1) and (u < x(1) or u > x(12)))
    inlay(s, 1, 1, 12, 7); border(s, .11, .07)
    s.tiled([' ' + 'x' * 11 + ' '] + ['x' * 13] * 7 + ['k' * 13] * 5)
    return s


def shop_4_6_b():
    """the kitchen of the food court: lit pictures above the hatch, four ovens in a row, two islands, slanted front corners (13x16 layout: rows 8..15)"""
    pts = [(-.03, 7.97, 0), (13.03, 7.97, 0), (13.03, 14.72, 0), (11.60, 16.03, 0), (1.40, 16.03, 0), (-.03, 14.72, 0)]
    s = Zone('4-6_b', PZ, MAP_46, (0, 8, 13, 8), pts, True, PAL_46); s.name, s.hall = '廚房', HALL_46
    g = s.g
    p = g(0); s.partition(p, [(.967, 2.033), (10.967, 12.033)], (2.22, 10.78), tile=('subway', .0, 9.), z1=.90, arch=(1.24, .0), slot='lamp', posts=5)
    for x, k in ((3.65, 'pizza'), (6.5, 'cup'), (9.35, 'pizza')):
        s.solid += hang(p, S.sign_box(1.62, .235, k, 'bulb', 'wainDeep', .080), s.u(p, x, 7.97), 1.075)
    tile = dict(low=None, tile=('subway', .0, 9.), base=False)
    p = g(5); s.wall(p, holes=[], **tile)
    for z in (10.0, 12.0):
        s.solid += hang(p, S.hood(1.36, .60, .38), s.u(p, 0, z), 1.20)
    p = g(1); s.wall(p, holes=[W(s, p, 13, 10.5, 1.10, .74, 1.62, .0, (2, 1))], **{**tile, 'tile': ('subway', .50, 1.25)})
    for i in (2, 3, 4):
        s.wall(g(i), None, base=False, outer='mortar', tall=LOW)
    s.clad([g(2), g(3), g(4)], .0, LOW - .01, 'board', seed=4)
    ends(s, ((-.03 - .080 / T, 14.72), (13.03 + .080 / T, 14.72)))
    s.band([g(1), g(5)], 1.80, 'lamp')

    seam_46(s)
    for x, z in ((4, 12), (8, 12)):
        s.bench(x, z, x + 1, z + 3, '', 'lr', r=.10, cross=x)
    s.bench(1, 15, 4, 16, 'b', 't', r=.04, cross=2); s.bench(5, 15, 8, 16, 'b', 't', r=.04, cross=3); s.bench(9, 15, 11, 16, 'b', 't', r=.04)
    goods = ((S.sack(1.15), -.18, -.12, 0), (S.sack(.85, full='gold'), .22, .02, 0), (S.tins(), .16, .32, 0)), ((S.crate(.42, .30, .18, 'bottle', 5), -.02, -.18, 0), (S.barrel(.10, .22), .16, .24, 0), (S.tins(), -.22, .26, 0))
    for x, q in zip((4, 8), goods):
        nook(s, x, 15, q, box=(x, 15, x + 1, 16.02))
    s.step([(-.03, 14.0, 0), (1.0, 14.0, 0), (1.0, 15.64, 0), (-.03, 14.70, 0)], .10); s.step([(12.0, 14.0, 0), (13.03, 14.0, 0), (13.03, 14.70, 0), (12.0, 15.64, 0)], .10)
    s.put(S.firewood((5, 4, 3, 2), .048, .30), .46, 14.44, .10); s.put(S.pizza_boxes(12), 12.36, 14.38, .10, 8); s.put(S.pizza_boxes(7), 12.68, 14.32, .10, -4)

    # on the wall on the right
    p = g(1); s.solid += hang(p, S.shelf(.86, [(-.32, S.jar(.042, .09, fill='red')), (-.20, S.jar(.042, .075, fill='gold')), (-.08, S.jar(.038, .095, fill='leafB')), (.08, S.bowls(4)), (.26, S.plates(5))]), s.u(p, 13, 12.55), .94)
    s.solid += hang(p, S.rail(.84, [(-.30, S.tool('ladle')), (-.12, S.tool('whisk', .24)), (.06, S.tool('turner', .24)), (.24, S.tool('pan', .22))]), s.u(p, 13, 12.55), 1.42)
    s.solid += hang(p, S.clock(.12), s.u(p, 13, 14.0), 1.16)

    arcade(s)
    x, y = lambda c: (c - s.mid[0]) * T, lambda c: (s.mid[1] - c) * T
    s.solid += paving(s, x(0), x(13), y(8.0), y(0), .0, T, 5); inlay(s, 1, 3, 12, 7)
    s.tiled(['x' * 13] * 8 + ['k' * 13] * 7 + [' ' + 'k' * 11 + ' '], under=[(-.03, 0), (13.03, 0), (13.03, 14.72), (11.6, 16.0), (1.4, 16.0), (-.03, 14.72)])
    return s


def arcade(s):
    """the arcade round the food court: pale stone with darker bands, stalls with striped roofs, benches, a balloon cart"""
    z = -.009
    out = lambda parts, x, zz, h=z, yaw=0: s.put(parts, x, zz, h, yaw, 'out')
    s.out.append(ground(s, 'road', [(-9, -8), (22, -8), (22, 23), (-9, 23)], z - .004, mix=.1))
    for x in (-2.6, 15.6):
        s.out += slabs(s, [(x, -7.5), (x, 22)], .30, z + .002, .70, slots=('paveDeep', 'paveB'), seed=abs(int(x)), off=-.15)
    for zz in (-2.4, 18.2):
        s.out += slabs(s, [(-9, zz), (22, zz)], .30, z + .003, .70, slots=('paveDeep', 'paveB'), seed=int(zz + 9), off=-.15)
    for x, zz, yaw, c, k in ((-3.5, -.6, 90, 'red', 'bakery'), (-3.5, 3.4, 90, 'gold', 'toys'), (-3.5, 7.4, 90, 'water', 'clothes'), (-3.5, 11.4, 90, 'red', 'bakery'), (16.5, -.6, -90, 'water', 'toys'), (16.5, 3.4, -90, 'red', 'clothes'), (16.5, 7.4, -90, 'gold', 'bakery'), (16.5, 11.4, -90, 'water', 'toys')):
        out(S.stall(c, k), x, zz, z, yaw)
    for x, zz, yaw in ((-1.35, 4.8, 90), (14.4, 4.4, -90), (-1.3, 14.0, 70), (14.6, 13.6, -80)) + (() if s.key == '4-6_a' else ((3.4, 17.4, 180), (9.6, 17.4, 180))):
        out(S.bench(1.05), x, zz, z, yaw)
    out(S.balloon_cart(), -1.45, 9.5, z, 60); out(S.balloon_cart(), 14.55, 8.8, z, -70); out(S.path_sign(), -.95, 16.1, z, 25); out(S.path_sign(), 14.0, -.7, z, -20)
    if s.key != '4-6_a':
        for x, zz in ((13.9, 15.6),):
            out(S.pot_plant('ball', 1.9, 3, 'lamp'), x, zz)
