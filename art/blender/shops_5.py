"""1-5 (an old town house: kitchen upstairs, guests below) and 1-6 (a banquet in the lane). Two rooms each, see shop_zones.py. Everything in cells of the whole map."""
from shop_parts_5 import *
import shop_parts_5 as S
import shopkit as K
from shopkit import Hole, TH, TOP, hang, run
from shop_base import HIGH, LOW, ground, paving, slabs
from shop_zones import DOOR, Zone
from shops_2 import W, put_all
from shops_3 import border, ends, nook
from dining import T

ALLEY = 'alley-diner'


def barred(s, p, u, w, z0=.74, z1=1.62, kind=0, bars=(2, 1), slot='lamp'):
    """a window with an old iron grille in front of it: the hole for wall(), and the grille for afterwards"""
    h = Hole(u, w, z0, z1, .0, bars, 'trim')
    return h, hang(p, grille(w - .03, z1 - z0 - .03, slot, kind, .034), u, (z0 + z1) / 2)


PALLET = ('wainDeep', 'woodDark')                                        # dark boards under goods, so that nobody takes them for a counter


def heap(s, box, things, h=.10):
    """like nook(), on dark boards. things = [(parts, x, z, yaw)] in cells of the map"""
    a, b, c, d = box
    s.step([(a, b, 0), (c, b, 0), (c, d, 0), (a, d, 0)], h, *PALLET)
    for p, x, z, *yaw in things:
        s.put(p, x, z, h, *(yaw or [0]))


# ------------------------------------------------------------------ 1-5
MAP_15 = ['#1C2C3#=5C=#', 'S.....=....K', 'S.....=....K', 'S.....=....K', '=..........=', 'T..........=', 'D..........D', '#.=W======.#', '#,,,,,,,,,,#', '4,,h,,,,,,,#', 'D,htt,,,h,,#', '=,,tth,,t,,#', 'E,,h,,,,h,,#', '#,,,,,,,,,,#', '####=##==###']
PAL_15 = dict(wall='#c2dccb', wallDeep='#8fb5a2', wain='#985b4b', wainB='#a46656', wainDeep='#6f4036', trim='#f4eede', trimDeep='#d6cab0', reveal='#e2e6d4', cap='#8a5546', capDeep='#633a30', tile='#f2f0e5', tileB='#dde6da', grout='#b2c3b5',
              brick='#c08a70', brickB='#a5705a', cab='#a9654f', cabDeep='#784538', cabDoor='#b77560', top='#d3d2c2', topDeep='#a5a593', wood='#9b6551', woodDark='#6e4438', woodPale='#d8b286', lamp='#3f8778', lampDeep='#2b6156', cloth='#3f8778', kick='#4a3a34',
              pave='#cdab8f', paveB='#e9d8bb', line='#a5836d', paveDeep='#94705a', road='#bdb7a9', roadDeep='#9c968a', mortar='#d8cdb8', pot='#a8644c', potDeep='#74402f', red='#c4473b', gold='#e8b64f', water='#84b7b5', waterDeep='#558d8c', slate='#4c5754', leaf='#7fa56c', leafDark='#53794c')
HALL_15 = dict(tileA='#eff0e4', tileB='#bcd2c5', grout='#94ab9d', door='#3f8778', doorDark='#2b6156', cushion='#3f8778', cushionDeep='#2b6156', check='#3f8778', checkDark='#2b6156', wood='#9b6551', woodDark='#6e4438', woodPale='#d8b286', sill='#6e4438', sillDeep='#4e2f27', mat='#a9654f')


def seam_15(s):
    s.bench(2, 7, 3, 8, face='b', r=.05); s.bench(4, 7, 10, 8, face='b', r=.05, cross=2)
    heap(s, (-.02, 7, 1, 9), [(S.water_jar(.20, .36), .5, 7.40), (S.pickle_jar(), .24, 7.96), (S.pickle_jar('potDeep', .078, .17), .52, 8.12), (S.sack(.95), .70, 8.48), (S.sack(.80), .26, 8.52, 30)])
    s.bench(0, 9, 1, 11.95, 'l', 'r', r=.05, cross=2)


def shop_1_5_a():
    """the kitchen upstairs: mint walls, iron grilles, soup pots on the left, woks on the right, a brick chimney in the middle of the back wall with the long table in front of it"""
    pts = [(-.03, -.03, 0), (6.04, -.03, 0), (6.04, .90, 0), (6.96, .90, 0), (6.96, -.03, 0), (12.03, -.03, 0), (12.03, 12.4, 0), (-.03, 12.4, 0)]
    s = Zone('1-5_a', ALLEY, MAP_15, (0, 0, 12, 8), pts, True, PAL_15); s.name, s.hall = '樓上廚房', HALL_15
    g = s.g; tiles = dict(low=None, tile=('tile', .50, .98), base=False)
    p = g(0); h, a = barred(s, p, s.u(p, 2.52, 0), 1.34); s.wall(p, holes=[h], **tiles); s.solid += a
    for i in (1, 2, 3):                                                       # the right side of the chimney always looks away from the camera
        s.wall(g(i), None, 'mortar', tile=('brick', .0, 9.) if i < 3 else None, base=False)
    p = g(4); h, a = barred(s, p, s.u(p, 9.55, 0), 1.34); s.wall(p, holes=[h], **tiles); s.solid += a
    p = g(5); h, a = barred(s, p, s.u(p, 12, 5.55), 1.02, kind=1); s.wall(p, holes=[h], **tiles); s.solid += a
    p = g(7); h, a = barred(s, p, s.u(p, 0, 5.55), 1.02, kind=1); s.wall(p, holes=[h], **tiles); s.solid += a
    s.solid.append(K.lid('capDeep', np.array([s.xy(*q) for q in ((6.04, -.24), (6.04, .90), (6.96, .90), (6.96, -.24))]), HIGH - .04))
    s.band([g(i) for i in (0, 4, 5, 7)], 1.80)
    # smoke goes up here
    p = g(7); s.solid += hang(p, S.hood(2.02, .66, .40), s.u(p, 0, 2.5), 1.20) + hang(p, S.shelf(.62, [(-.22, S.jar(.040, .09, fill='red')), (-.11, S.jar(.040, .075, fill='gold')), (.02, S.bowls(4)), (.19, S.bowls(5, .056, 'lamp'))]), s.u(p, 0, 4.36), .96)
    p = g(5); s.solid += hang(p, S.hood(2.02, .66, .40), s.u(p, 12, 2.5), 1.20) + hang(p, S.rail(.62, [(-.20, S.tool('ladle')), (.0, S.tool('turner', .24)), (.20, S.tool('ladle', .22))]), s.u(p, 12, 4.36), 1.14)
    # back wall, over the counters
    p = g(0); s.solid += hang(p, S.noodles_hung(1.18), s.u(p, 4.86, 0), 1.10) + hang(p, S.wall_fan(.15), s.u(p, .68, 0), 1.06)
    p = g(2); s.solid += hang(p, S.red_diamond(.19), p.L / 2, .93, .013)
    p = g(4); s.solid += hang(p, S.shelf(.62, [(-.22, S.bottle('leafDark', .19, .026)), (-.13, S.bottle('crisp', .17, .026)), (.0, S.jar(.042, .10, fill='gold')), (.12, S.jar(.042, .08, fill='red')), (.23, S.jar(.038, .10, fill='leafB'))]), s.u(p, 7.62, 0), .96) + hang(p, S.calendar(), s.u(p, 11.12, 0), 1.00)

    seam_15(s)
    s.bench(1, 0, 6, 1, 't', 'b', r=.04, cross=2); s.bench(7, 0, 11, 1, 't', 'b', r=.04, cross=3); s.bench(6, 1, 7, 4, '', 'lr', r=.08, cross=2)
    s.bench(0, 4, 1, 5, 'l', 'r', r=.05); s.bench(0, 6, 1, 7, 'l', 'r', r=.05); s.bench(11, 4, 12, 7, 'r', 'l', r=.05, cross=2)
    # corners
    heap(s, (-.02, -.02, 1, 1), []); s.put(S.steamers(5, .185), .42, .40, .10); s.put(S.steamers(2, .13), .72, .80, .10)
    heap(s, (11, -.02, 12.02, 1), []); s.put(S.gas_bottle('lamp'), 11.32, .36, .10); s.put(S.gas_bottle('gold'), 11.70, .50, .10)
    heap(s, (11, 7, 12.02, 9), [(S.sack(1.1, full='leafB'), 11.40, 7.34), (S.basket(.26, .20, .13), 11.60, 7.80), (S.gas_bottle('lamp', .46, .10), 11.72, 8.5)])

    lane(s)
    hall_15(s, 13)
    s.tiled(['k' * 12] * 8 + ['x' * 12] * 5, base='paveDeep')
    return s


def hall_15(s, rows):
    flower_tiles(s, [(c, r) for r in range(8, rows) for c in range(1, 11)] + [(0, 12), (0, 13)] * (rows > 13) + [(11, 13)] * (rows > 13), slots=('pave', 'paveB', 'line'))


def shop_1_5_b():
    """the guests downstairs: patterned cement tiles, a wooden dado, a staircase full of goods along the right wall, a bay of low wall in front"""
    D, x0 = 12.5, .134
    pts = [(x0, D - DOOR, 0), (x0, 11.72, 0), (-.03, 11.72, 0), (-.03, 6.97, 0), (12.03, 6.97, 0), (12.03, 14.22, 0), (9.05, 14.22, 0), (9.05, 15.03, 0), (3.95, 15.03, 0), (3.95, 14.22, 0), (x0, 14.22, 0), (x0, D + DOOR, 0)]
    s = Zone('1-5_b', ALLEY, MAP_15, (0, 7, 12, 8), pts, False, PAL_15); s.name, s.hall = '樓下客席', HALL_15
    g = s.g; dado = dict(low=('board', .46), rail='trim', base=False)
    p = g(3); s.partition(p, [(.967, 2.033), (9.967, 11.033)], (2.22, 9.78), slot='wood', posts=4, z1=.82, arch=(1.26, .0), **{'tile': ('tile', .0, .46)})
    s.solid += hang(p, S.menu_strips(9, 2, .34), s.u(p, 4.02, 6.97), 1.05) + hang(p, S.menu_strips(9, 5, .34), s.u(p, 7.98, 6.97), 1.05) + hang(p, S.clock(.135), s.u(p, 6, 6.97), 1.06)
    p = g(2); h, a = barred(s, p, s.u(p, 0, 9.62), 1.10); s.wall(p, holes=[h], low=None, tile=('tile', .50, .98), base=False); s.solid += a
    s.solid += hang(p, S.menu_strips(4, 3, .36), s.u(p, 0, 11.10), 1.02) + hang(p, S.red_diamond(.15), s.u(p, 0, 7.95), 1.06)
    s.wall(g(0), **dado); s.wall(g(1), None, base=False)
    p = g(4); h, a = barred(s, p, s.u(p, 12, 12.72), .92, .84, 1.62); s.wall(p, holes=[h], **dado); s.solid += a
    s.wall(g(10), **dado); s.solid += hang(g(10), S.calendar(.22, .32), s.u(g(10), x0, 13.68), 1.02)
    s.lintel(1.24)
    front = [g(i) for i in (5, 6, 7, 8, 9)]
    for q in front:
        s.wall(q, None, base=False, outer='mortar', tall=LOW)
    s.clad(front, .0, LOW - .01, seed=4)
    q = .080 / T
    ends(s, ((x0 - q, 14.22 + q), (12.03 + q, 14.22 + q)))
    s.band([g(2), g(4)], 1.80)
    for k, (z, h) in enumerate(((11.46, .96), (10.62, 1.12), (9.78, 1.30), (8.94, 1.44))):     # family pictures climb along with the stairs
        s.solid += hang(g(4), S.picture((.24, .20, .26, .22)[k], (.20, .26, .20, .24)[k], (0, 2, 1, 3)[k]), s.u(g(4), 12, z), h)

    seam_15(s)
    s.bench(4, 14, 5, 15, 'b', 't', r=.05); s.bench(7, 14, 9, 15, 'b', 't', r=.05)
    heap(s, (5, 14, 7, 15.02), [(S.drink_crates(2), 5.48, 14.5), (S.basins(3, .19), 6.44, 14.48)])
    # the stairs: nobody goes up here, they are full of things
    stairs(s, 11.24, 12.03, 12.35, 7.0, 11, 1.18)
    for z, k, parts in ((11.62, 1, S.pickle_jar('pot', .085, .19)), (11.10, 2, S.basket(.24, .18, .13)), (10.62, 3, S.pickle_jar('potDeep', .080, .17)), (10.14, 4, S.tins()), (9.20, 6, S.pickle_jar('pot', .085, .19)), (8.70, 7, S.steamers(2, .12))):
        s.put(parts, 11.74, z, 1.18 * (k + 1) / 11 + .001)
    s.put(S.water_jar(.20, .34), 11.58, 12.74); s.put(S.stool_stack(4, 'red', .24), 11.58, 13.50, 0, 12)
    s.put(S.umbrella_stand(), .46, 13.44); s.put(S.pot_plant('leafy', 1.2, 4), .50, 13.92)
    for x in (3.2, 8.2):
        s.put(S.lamp_dome(1.30, .165), x, 7.42)

    lane(s)
    hall_15(s, 14)
    s.tiled(['k' * 12] * 8 + ['x' * 12] * 6 + ['   ' + 'x' * 6 + '   '], base='paveDeep')
    return s


def lane(s):
    """the lane round the house: old paving, low neighbours with corrugated roofs, pots along the walls, a scooter, gas bottles"""
    z = -.009
    out = lambda parts, x, zz, h=z, yaw=0: s.put(parts, x, zz, h, yaw, 'out')
    s.out.append(ground(s, 'road', [(-9, -8), (21, -8), (21, 23), (-9, 23)], z - .004, mix=.15))
    for x, sd in ((-1.42, 1), (12.42, 2)):
        s.out += slabs(s, [(x, 15.4), (x, -4)][::1], .72, z + .002, .58, slots=('road', 'roadDeep'), seed=sd, off=-.72 if x < 0 else -.72)
    for i, zz in enumerate((15.55, 16.50, 17.45)):
        s.out += slabs(s, [(-4, zz + .9), (17, zz + .9)], .66, z + .002, .62, slots=('road', 'roadDeep'), seed=7 + i)
    for i, (zz, w, h, c, r) in enumerate(((-1.6, 2.5, 1.10, 'brick', 'water'), (2.0, 2.4, .95, 'trim', 'brickB'), (5.5, 2.5, 1.12, 'brick', 'metalDark'), (9.0, 2.4, .98, 'mortar', 'brickB'), (12.5, 2.5, 1.10, 'brick', 'water'))):
        out(S.shed(w, 1.7, h, c, r), -3.75, zz, z, 90)
        out(S.shed(w, 1.7, 2.07 - h, ('mortar', 'brick', 'trim', 'brick', 'mortar')[i], ('brickB', 'metalDark', 'water', 'metalDark', 'brickB')[i]), 15.75, zz + .7, z, -90)
    for x, w, c, r in ((1.2, 3.2, 'mortar', 'brickB'), (5.8, 3.0, 'brick', 'metalDark'), (10.4, 3.2, 'trim', 'water')):
        out(S.shed(w, 1.7, 1.0, c, r), x, -2.6, z)
    for x, zz, yaw, L, sd in ((-.60, 3.2, 90, 1.5, 1), (-.60, 9.2, 90, 1.2, 2), (12.62, 2.2, -90, 1.4, 3), (12.62, 9.4, -90, 1.6, 4), (1.0, 14.75, 0, .9, 5), (11.3, 14.75, 0, .6, 6)):
        out(S.pot_row(L, sd), x, zz, z, yaw)
    out(S.moped('lamp'), -1.35, 14.6, z, 72); out(S.bicycle('red'), 12.95, 13.4, z, 95); out(S.moped('gold'), 6.2, 16.15, z, 4)
    out(S.aircon(), 2.75, 14.80); out(S.drink_crates(2, ('water', 'red')), 9.75, 14.80, z, 6)
    out(S.aircon(), 12.66, 5.9, z, 90); out(S.gas_bottle('lamp'), -.55, 6.3); out(S.gas_bottle('gold'), -.55, 6.75); out(S.drink_crates(3), 12.72, 7.5, z, 90); out(S.stool_stack(4), -.62, .9)


# ------------------------------------------------------------------ 1-6
MAP_16 = ['########E####', '#,,,,,,,,,,,#', '#,,h,h,,hth,6', '#,httt,,,,,,D', '#,,ttth,,,,,D', '#,,h,h,,,,,,=', '=,,,,,,,,,,,=', '#.=W======..#', '=...........D', '1...........=', '1...........T', 'C...S...K...4', '3...S...K...C', '#...S...=...#', '#2C3#5C4#=C=#']
PAL_16 = dict(wall='#efdcb8', wallDeep='#cdb084', wain='#6fa0a8', wainB='#7dacb3', wainDeep='#4b7a84', trim='#f6f0e2', trimDeep='#d8ceb8', reveal='#e6d6b4', cap='#a39c8f', capDeep='#7b756a', tile='#eef0ea', tileB='#dde3de', grout='#b7beb9',
              brick='#b96f58', brickB='#a7604c', brickDeep='#834636', mortar='#d3bfa4', cab='#5587a8', cabDeep='#375f7b', cabDoor='#6496b5', top='#cfd4d2', topDeep='#98a1a2', wood='#8f6a50', woodDark='#654936', woodPale='#cfaa7c', lamp='#c9473b', lampDeep='#97322a', cloth='#c9473b', kick='#45423f',
              pave='#cbc5b8', paveB='#bcb5a7', paveDeep='#958d7f', road='#aea99e', roadDeep='#8e897e', line='#ded8ca', pot='#a8644c', potDeep='#74402f', red='#cb4a3d', gold='#ecb84c', water='#6aa3c4', waterDeep='#41789a', leaf='#7fa56c', leafDark='#53794c', petalA='#eda99c', slate='#4c5557')
HALL_16 = dict(tileA='#c9d6d6', tileB='#a8bcc0', grout='#8b9fa4', panel='#eda89b', check='#f6e6c8', checkDark='#d9b98a', wood='#bb453a', woodDark='#6a4a3a', woodPale='#d9b48a', cushion='#cb4a3d', cushionDeep='#97322a', chipA='#f3bdb1', chipB='#e2938a', chipC='#f6cfc0', chipD='#e59d90', door='#5a8a94', doorDark='#3d6670', sill='#8e897e', sillDeep='#6b665d', paint='#f6f0e2', mat='#bb453a')


def seam_16(s):
    s.bench(2, 7, 3, 8, face='b', r=.05); s.bench(4, 7, 10, 8, face='b', r=.05, cross=2)
    s.bench(0, 8, 1, 13, 'l', 'r', r=.05, cross=2); s.bench(12, 8, 13, 10, 'r', 'l', r=.05)
    heap(s, (-.02, 7, 1, 8), [(S.gas_bottle('lamp'), .34, 7.36), (S.gas_bottle('water', .50), .68, 7.62)])
    heap(s, (12, 7, 13.02, 8), [(S.drink_crates(2), 12.48, 7.34, 90), (S.basins(3, .16), 12.44, 7.76)])


def shop_1_6_a():
    """the banquet: a lane between brick houses, striped canvas along the walls, red lanterns, grey stones on the ground, a big red table for six"""
    a, b, z0, L, R = 8.5 - DOOR, 8.5 + DOOR, .134, .48, 12.42
    pts = [(b, z0, 0), (R, z0, 0), (R, 1.97, 0), (13.03, 1.97, 0), (13.03, 12.4, 0), (-.03, 12.4, 0), (-.03, 5.97, 0), (L, 5.97, 0), (L, z0, 0), (a, z0, 0)]
    s = Zone('1-6_a', ALLEY, MAP_16, (0, 0, 13, 8), pts, False, PAL_16); s.name, s.hall = '宴席', HALL_16
    g = s.g; red = dict(low=None, tile=('brick', .0, 9.), base='mortar')
    p = g(8); hs = [barred(s, p, s.u(p, x, z0), w, .60, 1.40, k) for x, w, k in ((2.20, 1.10, 0), (5.60, 1.10, 0))]
    s.wall(p, holes=[h for h, _ in hs], **red)
    for _, q in hs:
        s.solid += q
    s.solid += hang(p, S.old_door(.78, 1.10), s.u(p, 3.90, z0), 0, .012) + hang(p, S.meter(), s.u(p, 7.22, z0), .92, .012)
    p = g(0); h, q = barred(s, p, s.u(p, 10.86, z0), 1.20, .60, 1.40, 1); s.wall(p, holes=[h], low=('brick', .34), rail='trim', base=False); s.solid += q
    p = g(1); s.wall(p, close=(1,), low=('brick', .34), rail='trim', base=False); s.wall(g(2), None, base=False)
    s.solid += hang(p, S.menu_strips(4, 6, .40), p.L * .48, .98)
    p = g(3); h, q = barred(s, p, s.u(p, 13, 9.9), 1.0, .74, 1.50, 1); s.wall(p, holes=[h], low=None, tile=('board', .0, 9.), joint='wainDeep', base=False); s.solid += q
    p = g(7); h, q = barred(s, p, s.u(p, L, 4.55), .96, .60, 1.40, 1, slot='wain'); s.wall(p, holes=[h], close=(-1,), low=('brick', .34), rail='trim', base=False); s.solid += q
    s.wall(g(6), None, base=False)
    p = g(5); h, q = barred(s, p, s.u(p, 0, 9.9), 1.0, .74, 1.50, 1); s.wall(p, holes=[h], **red); s.solid += q
    s.lintel(1.24)
    s.solid += hang(g(7), S.old_door(.78, 1.10, 'lamp'), s.u(g(7), L, 2.30), 0, .004)
    aw = ('red', 'trim', 'water', 'trim')
    p = g(8); s.solid += hang(p, S.awning(5.00, .40, .15, 29, aw), s.u(p, 3.92, z0), 1.42, .02)
    p = g(0); s.solid += hang(p, S.awning(2.30, .40, .15, 13, aw), s.u(p, 10.80, z0), 1.42, .02)
    p = g(3); s.solid += hang(p, S.awning(1.75, .30, .13, 11, aw), s.u(p, 13, 3.25), 1.52, .02)
    p = g(3); s.solid += hang(p, S.shelf(.90, [(-.36, S.bowls(5, .056, 'water')), (-.20, S.bowls(4, .056, 'trim')), (-.04, S.bottle('leafDark', .19, .026)), (.05, S.bottle('crisp', .17, .026)), (.15, S.bottle('leafDark', .19, .026)), (.33, S.plates(6))]), s.u(p, 13, 5.35), 1.00) + hang(p, S.red_diamond(.17), s.u(p, 13, 3.25), 1.02, .024) + hang(p, S.menu_strips(4, 8, .38), s.u(p, 13, 6.70), 1.04, .024)
    for x, zz, sz in ((1.32, .92, .115), (6.86, .92, .115), (9.72, .92, .115), (11.92, .92, .115)):
        s.put(S.paper_lantern(1.17, sz), x, zz)

    seam_16(s)
    s.bench(12, 2, 13, 7, 'r', 'l', r=.05, cross=2); s.bench(0, 6, 1, 7, 'l', 'r', r=.05)
    # in the strip nobody walks on: what a banquet needs
    s.put(S.stool_stack(5, 'red'), .76, 3.42, 0, 8); s.put(S.stool_stack(4, 'water'), .76, 3.86, 0, -10)
    s.put(S.drink_crates(2), .76, 5.35, 0, 90); s.put(S.pot_plant('leafy', 1.25, 3), .76, .62)
    s.put(S.easel_2(.50, .30, 'bowl'), 7.52, .52, 0, -12); s.put(S.umbrella_stand(), 9.44, .50)

    lane_16(s)
    x, y = lambda c: (c - s.mid[0]) * T, lambda c: (s.mid[1] - c) * T
    stones(s, x, y); border(s, .05, .09, slot='paveDeep')
    s.tiled([' ' + 'x' * 11 + ' '] + ['x' * 13] * 6 + ['k' * 13] * 5, base='paveDeep')
    return s


def stones(s, x, y):
    s.solid += paving(s, x(-.03), x(13.03), y(7.0), y(0), .0, .5, 11, skip=lambda u, v: s.key[-1] == 'a' and s.inside((u, v)) < -.26 or s.key[-1] == 'b' and v > y(3))


def shop_1_6_b():
    """the kitchen under the tent: striped canvas with a hatch, a brick house on the left, blue iron sheets on the right, soup pots and woks standing free in the middle"""
    pts = [(-.03, 6.97, 0), (13.03, 6.97, 0), (13.03, 13.03, 0), (12.03, 13.03, 0), (12.03, 15.03, 0), (.97, 15.03, 0), (.97, 13.03, 0), (-.03, 13.03, 0)]
    s = Zone('1-6_b', ALLEY, MAP_16, (0, 7, 13, 8), pts, True, PAL_16); s.name, s.hall = '廚房', HALL_16
    g = s.g; aw = ('red', 'trim', 'water', 'trim')
    p = g(0); w = s.partition(p, [(.967, 2.033), (9.967, 12.033)], (2.22, 9.78), slot='trim', posts=5, z1=.90, arch=(1.26, .0))
    for a, b, z0, z1 in ((-.03, .86, .0, HIGH), (12.14, 13.03, .0, HIGH), (.86, 2.14, 1.34, HIGH), (2.14, 9.86, .98, HIGH), (9.86, 12.14, 1.34, HIGH), (2.14, 9.86, .0, .47)):
        s.solid += S.stripes(p, s.u(p, a, 6.97), s.u(p, b, 6.97), z0, z1 - .002)
    for x in (2.9, 4.9, 7.1, 9.1):
        s.put(S.paper_lantern(1.17, .110), x, 7.36)
    s.solid += hang(p, S.slips(1.3, 8), s.u(p, 6, 6.97), 1.06, .012)
    p = g(7); hs = [barred(s, p, s.u(p, 0, z), 1.10, .74, 1.50, 1) for z in (9.95,)]
    s.wall(p, holes=[h for h, _ in hs], low=None, tile=('brick', .0, 9.), base=False)
    for _, q in hs:
        s.solid += q
    s.solid += hang(p, S.awning(3.0, .30, .13, 17, aw), s.u(p, 0, 9.95), 1.62, .02)
    s.solid += hang(p, S.shelf(.80, [(-.30, S.jar(.042, .09, fill='red')), (-.18, S.jar(.042, .075, fill='gold')), (-.05, S.jar(.040, .10, fill='crisp')), (.10, S.bowls(4, .054, 'water')), (.27, S.bowls(5, .054, 'trim'))]), s.u(p, 0, 11.95), .96) + hang(p, S.meter(), s.u(p, 0, 8.35), 1.02, .012)
    p = g(1); h, q = barred(s, p, s.u(p, 13, 9.0), 1.0, .74, 1.50, 1); s.wall(p, holes=[h], low=None, tile=('board', .0, 9.), joint='wainDeep', base=False); s.solid += q
    s.solid += hang(p, S.rail(.90, [(-.34, S.tool('ladle')), (-.16, S.tool('turner', .24)), (.02, S.tool('ladle', .22)), (.20, S.tool('whisk', .24)), (.36, S.tool('pan', .22))]), s.u(p, 13, 11.9), 1.14) + hang(p, S.wall_fan(.16), s.u(p, 13, 10.5), 1.10)
    front = [g(i) for i in (2, 3, 4, 5, 6)]
    for q in front:
        s.wall(q, None, base=False, outer='mortar', tall=LOW)
    s.clad(front, .0, LOW - .01, seed=6)
    q = .080 / T
    ends(s, ((-.03 - q, 13.03 + q), (13.03 + q, 13.03 + q)), slot='cap')
    s.band([g(7)], 1.80); s.band([g(1)], 1.80, 'wainDeep')

    seam_16(s)
    s.bench(12, 11, 13, 13, 'r', 'l', r=.05)
    s.bench(1, 14, 4, 15, 'b', 't', r=.05, cross=2); s.bench(5, 14, 8, 15, 'b', 't', r=.05); s.bench(9, 14, 12, 15, 'b', 't', r=.05, cross=3)
    s.bench(8, 13, 9, 14, '', 'lr', r=.05)
    heap(s, (4, 14, 5, 15.02), [(S.gas_bottle('lamp', .44, .10), 4.30, 14.40), (S.gas_bottle('gold', .44, .10), 4.70, 14.58)])
    heap(s, (8, 14, 9, 15.02), [(S.sack(1.1), 8.34, 14.40), (S.sack(.85, full='leafB'), 8.72, 14.62)])

    lane_16(s)
    x, y = lambda c: (c - s.mid[0]) * T, lambda c: (s.mid[1] - c) * T
    stones(s, x, y)
    s.tiled(['x' * 13] * 7 + ['k' * 13] * 6 + [' ' + 'k' * 11 + ' '] * 2, base='paveDeep')
    return s


def lane_16(s):
    """old houses close together: roofs with steel tanks and washing, a street with a drain in front, scooters"""
    z = -.009
    out = lambda parts, x, zz, h=z, yaw=0: s.put(parts, x, zz, h, yaw, 'out')
    f = lambda x, zz, h: (*s.xy(x, zz), h)
    s.out.append(ground(s, 'road', [(-9, -8), (22, -8), (22, 23), (-9, 23)], z - .004, mix=.1))
    for i, (zz, w, h, c, r) in enumerate(((-1.8, 2.6, 1.30, 'wall', 'brickB'), (1.9, 2.6, 1.10, 'brick', 'metalDark'), (5.6, 2.6, 1.34, 'trim', 'wain'), (9.3, 2.6, 1.12, 'brick', 'brickB'), (13.0, 2.6, 1.30, 'wall', 'metalDark'))):
        out(S.shed(w, 1.9, h, c, r), -2.35, zz, z, 90)
        out(S.shed(w, 1.9, 2.42 - h, ('brick', 'wall', 'brick', 'trim', 'brick')[i], ('wain', 'brickB', 'metalDark', 'brickB', 'wain')[i]), 15.35, zz + .8, z, -90)
    for x, w, c, r in ((1.0, 3.2, 'brick', 'brickB'), (5.6, 3.2, 'wall', 'metalDark'), (10.6, 3.2, 'brick', 'wain')):
        out(S.shed(w, 1.7, 1.0, c, r), x, -2.6, z)
    out(S.water_tank(), -2.6, 3.2, 1.24); out(S.water_tank(.30, .52), 15.6, 6.6, 1.20); out(S.water_tank(.30, .52), -2.5, 11.2, 1.22)
    for a, b, sd in (((-1.45, -.2, 1.86), (-1.45, 3.4, 1.86), 1), ((14.45, 1.2, 1.86), (14.45, 4.6, 1.86), 3), ((-1.45, 7.2, 1.80), (-1.45, 10.4, 1.80), 5), ((14.45, 9.0, 1.80), (14.45, 12.2, 1.80), 6)):
        s.out += S.laundry(f(*a), f(*b), sd)
        for q in (a, b):
            s.out.append(post('metalDark', f(*q), f(q[0], q[1], .9), .014, .014, Q(8, 4), k=2))
    for i, zz in enumerate((16.05, 17.0, 17.95)):
        s.out += slabs(s, [(-5, zz + .9), (18, zz + .9)], .66, z + .002, .62, slots=('road', 'roadDeep'), seed=17 + i)
    s.out += slabs(s, [(-5, 15.98), (18, 15.98)], .16, z + .004, .40, slots=('roadDeep', 'paveDeep'), seed=4)
    if s.key[-1] == 'b':
        out(S.moped('red'), -.30, 14.75, z, 76); out(S.moped('water'), 6.8, 16.9, z, 176); out(S.bicycle('lamp'), 12.72, 14.5, z, 96)
        out(S.pot_row(.9, 7, 3), 13.5, 13.75, z); out(S.aircon(), .22, 13.62, z); out(S.drink_crates(3), 2.6, 15.5, z, 4); out(S.basins(4, .22), 9.4, 15.52, z); out(S.folded_table(.40), 11.0, 15.50, z)
        out(S.pot_row(.6, 9, 2), 4.4, 15.50, z)
