"""5-5 (fried food on a pier): the seats stand on the planks of the jetty, the kitchen behind them has fryers in the middle. Two rooms, see shop_zones.py. Everything in cells of the whole map."""
from shop_parts_4 import *
import shop_parts_4 as S
import shopkit as K
from shopkit import Hole, TH, TOP, hang, run
from shop_base import HIGH, LOW, ground
from shop_zones import DOOR, Zone
from shops_2 import OUT, W, WAIST, put_all
from shops_3 import ends, nook
from dining import T

BAY = 'bay-buffet'
MAP_55 = ['######E#####', '#,,,,,,,,,,#', '#,h,h,,hth,I', '#,ttt,,,,,,I', '#,ttt,,abcd#', '#,h,h,=....=', 'D..........D', '#..=======.#', 'G..........W', 'G..........=', '=..........T', '4....F.....C', '4....F.....1', '#....F.....#', '#3Y3=#2CYC1#']
PAL_55 = dict(wall='#f0e7d3', wallDeep='#cdbf9f', wain='#54768b', wainB='#5e8197', wainDeep='#3b5669', trim='#faf3e4', trimDeep='#dacdb2', reveal='#eadfc8', cap='#436175', capDeep='#2f4657', tile='#f4f1e6', tileB='#dce6e1', grout='#b4c1bd',
              cab='#dc8264', cabDeep='#a95c45', cabDoor='#e6917a', top='#cba473', topDeep='#987247', wood='#b8936a', woodDark='#7d6148', woodPale='#dcc298', lamp='#dca452', lampDeep='#a87733', cloth='#dc8264', kick='#4a4540', rope='#d9c08f',
              pave='#ad9071', paveB='#a08364', paveDeep='#775d43', road='#b5a58c', roadDeep='#8f7e67', line='#c3b49b', brick='#8fabb8', brickB='#54768b', pot='#cdd6d6', potDeep='#93a5ab', water='#74b9c2', waterDeep='#3f8a9b', foam='#dff0eb', red='#d3614c', gold='#ecb954', crisp='#c98744', petalA='#f1a7a0', petalB='#f0d9a4', leafB='#a9cfa2')
HALL_55 = dict(wood='#dcc096', woodDark='#a98a66', woodPale='#efdfbd', check='#6f91a5', checkDark='#54768b', fabric='#54768b', fabricDeep='#3b5669', cushion='#dc8264', tileA='#f3ecdd', tileB='#bcd5d3', grout='#93aaa9', door='#dc8264', doorDark='#a95c45', sill='#775d43', sillDeep='#574330')


def louvres(s, p, u, w, h=1.18, mid=1.10, slot='cab'):
    """a pair of shutters beside a window"""
    for q in (-1, 1):
        s.solid += hang(p, S.shutter(.24, h, slot), u + q * (w / 2 + .046 + .135), mid)


def seam_55(s):
    s.bench(3, 7, 10, 8, face='b', r=.09, cross=3)
    s.bench(0, 10, 1, 13, 'l', 'r', r=.06, cross=2)
    s.bench(11, 9, 12, 10, 'r', 'l', r=.06); s.bench(11, 11, 12, 13, 'r', 'l', r=.06, cross=3)
    nook(s, 0, 7, [(S.barrel(.150, .34), -.12, -.16, 0), (S.coil(.13, 3, .020), .10, .26, 0)], box=(-.02, 7, 1, 8))
    nook(s, 11, 7, [(S.fish_box(.44, .30, .15), .02, -.20, 90), (S.float_ball(.075, 'red'), -.12, .28, 0), (S.float_ball(.062, 'gold'), .14, .20, 0)], box=(11, 7, 12.02, 8))


def shop_5_5_a():
    """the seats: a wooden pavilion on the jetty. The left wall runs at a slant, the right corner is cut off; wide windows with shutters, ropes, a ship's wheel, water all round"""
    a, b, z0, L = 6.5 - DOOR, 6.5 + DOOR, .134, .95
    pts = [(b, z0, 0), (10.95, z0, 0), (12.03, 1.95, 0), (12.03, 12.4, 0), (-.03, 12.4, 0), (-.03, 5.97, 0), (L, z0, 0), (a, z0, 0)]
    s = Zone('5-5_a', BAY, MAP_55, (0, 0, 12, 8), pts, False, PAL_55); s.name, s.hall = '棧橋客席', HALL_55
    g, low = s.g, dict(low=('lap', .42), rail='trim', base=False)
    sash = dict(z0=.52, z1=1.68, rise=.0, bars=(2, 2), style='trim')
    p = g(6); us = (2.28, 4.42); s.wall(p, holes=[W(s, p, x, z0, .84, **sash) for x in us], **low)
    for x in us:
        louvres(s, p, s.u(p, x, z0), .84)
    p = g(0); s.wall(p, holes=[W(s, p, 9.22, z0, 1.10, **{**sash, 'bars': (3, 2)})], **low); louvres(s, p, s.u(p, 9.22, z0), 1.10)
    p = g(1); w = Hole(p.L / 2, .86, **sash); s.wall(p, holes=[w], **low)
    p = g(5); hs = [Hole(s.u(p, .55, 2.35), .92, **sash), Hole(s.u(p, .2, 4.72), .60, **sash)]; s.wall(p, holes=hs, close=(-1,), **low); louvres(s, p, hs[0].u, .92); s.sun(p, hs[0], (.55, .10))
    white = dict(low=None, tile=('subway', .50, 1.25), base=False)
    p = g(2); s.wall(p, holes=[W(s, p, 12, 9.0, .92, .74, 1.62, .0, (2, 1), 'trim')], **white)
    p = g(4); s.wall(p, holes=[], **white)
    s.lintel(1.24)
    band = K.Q([(0, 0, 0, -1), (.018, 0, 1, -.4), (.024, .050, 1, 0), (.014, .072, .4, 1), (0, .072, 0, 1)], [(0, 0, 0, -1), (.022, 0, 1, -.3), (.018, .072, 1, .3), (0, .072, 0, 1)])
    s.band([g(i) for i in (0, 1, 2, 5, 6)], 1.80, 'wain', band)
    for x, z in ((L + .06, z0 + .10), (10.90, z0 + .09), (11.93, 1.90)):    # posts wound with rope stand in the corners
        s.put(S.rope_post(HIGH - .06, .056), x, z)

    seam_55(s)
    s.bench(0, 6, 1, 7, 'l', 'r', r=.06); s.bench(11, 5, 12, 7, 'r', 'l', r=.06, cross=2); s.bench(11, 2, 12, 4, 'r', 'l', r=.06, cross=3)
    for z in (2.5, 3.5):
        s.put(S.soft_serve(), 11.60, z, 0, -90)
    nook(s, 11, 4, [(S.crab_trap(.34), .06, -.16, 90), (S.bucket('red', .070, .115), -.10, .28, 0), (S.coil(.085, 3, .016), .22, .28, 0)], box=(11, 4, 12.02, 5))
    # the buffet: planks like the side of a boat, a rope along the guests' side
    O = s.counter([(7.0, 4.02, .42), (11.0, 4.02, .06), (11.0, 5.0, .06), (7.0, 5.0, WAIST - .02), (7.0, 6.0, .30), (6.02, 6.0, .30), (6.02, 5.0, OUT), (7.0, 5.0, .485)], body='cabDeep', top='tile')
    s.solid += K.slats(O, .066, TOP - .062, .036, .125)
    s.solid.append(solid('top', O, [(-.004, TOP - .058, 1, 0), (-.006, TOP - .030, 1, 0), (.004, TOP - .026, .2, 1)], .15))
    for x in (7.5, 8.5, 9.5, 10.5):
        s.put(S.pan(.50, .36), x, 4.5, TOP)
    k = [7.45, 8.45, 9.45, 10.45]
    for i, x in enumerate(k):
        s.put([blob('knob', (0, -.006, .395), (.016, .014, .016), Q(10, 6), Q(6, 3), low=-1)], x, 4.02 + .036 / T, 0, 180)
    for x0, x1 in zip(k, k[1:]):
        t = np.linspace(0, 1, Q(9, 5)); c = np.array([[*s.xy(x0 + (x1 - x0) * q, 4.02), .39 - .085 * 4 * q * (1 - q)] for q in t]) - V(0, .010, 0)
        s.solid.append(rope('rope', c, np.tile(V(0, 1, 0), (len(t), 1)), .011, Q(7, 4), False, mix=.1))

    # on the walls
    p = g(6); s.solid += hang(p, S.wheel(.235), s.u(p, 3.36, z0), 1.06)
    p = g(0); s.solid += hang(p, S.menu_fish(.44, .40), s.u(p, 7.60, z0), .84)
    p = g(2); s.solid += hang(p, S.cone_sign(.66), s.u(p, 12, 4.52), 1.10) + hang(p, S.shelf(1.02, [(-.40, S.cone()), (-.27, S.cone(False)), (-.14, S.cone()), (.02, S.jar(.040, .09, fill='red')), (.14, S.jar(.040, .08, fill='crisp')), (.26, S.jar(.036, .095, fill='gold')), (.40, S.cone())]), s.u(p, 12, 3.02), 1.16) + hang(p, S.life_ring(.150, .040), s.u(p, 12, 6.0), 1.12)
    p = g(4); s.solid += hang(p, S.fish_net(1.25, .46), s.u(p, 0, 7.55), 1.42) + hang(p, S.starfish_flat(.075), s.u(p, 0, 6.42), 1.40)
    p = g(5); s.solid += hang(p, S.anchor(.50), s.u(p, .38, 3.66), 1.10)
    f = lambda x, z, h: (*s.xy(x, z), h)
    fl = ('red', 'trim', 'wain', 'gold')
    for (p0, p1, n) in ((f(1.12, .52, 1.52), f(3.36, .34, 1.50), 5), (f(3.36, .34, 1.50), f(5.70, .36, 1.52), 5), (f(7.30, .36, 1.52), f(10.80, .42, 1.52), 8), (f(.98, .62, 1.52), f(.55, 3.05, 1.50), 5), (f(.55, 3.05, 1.50), f(.12, 5.72, 1.52), 6)):
        s.solid += S.pennants(p0, p1, n, .07, .120, fl, .13)

    for x, z in ((1.20, 1.02), (5.62, .74), (8.36, .74), (10.62, .96)):
        s.put(S.lamp_woven(1.15), x, z)
    # things in the strip nobody walks on
    s.put(S.rods(), .40, 5.42); s.put(S.crab_trap(.32), .62, 4.36, 0, 82); s.put(S.float_ball(.070, 'red'), .74, 3.88); s.put(S.float_ball(.056, 'gold'), .82, 4.72)
    s.put(S.umbrella_stand(), 5.62, .52); s.put(S.easel_2(.50, .30), 7.52, .56, 0, -14); s.put(S.coil(.14, 4, .020), 1.36, .66)

    pier(s)
    deck_55(s, lambda x, y: s.inside((x, y)) > -.34)
    s.tiled([' ' + 'x' * 10 + ' '] + ['x' * 12] * 4 + ['x' * 7 + 'k' * 5] + ['k' * 12] * 6, base='paveDeep')
    return s


def shop_5_5_b():
    """the kitchen: dark blue boards with a hatch and red-and-white cloth above it, white tiles, three fryers standing free in the middle so that both sides reach them"""
    pts = [(-.03, 6.97, 0), (12.03, 6.97, 0), (12.03, 13.30, 0), (11.03, 15.03, 0), (-.03, 15.03, 0)]
    s = Zone('5-5_b', BAY, MAP_55, (0, 7, 12, 8), pts, True, PAL_55); s.name, s.hall = '廚房', HALL_55
    g = s.g
    p = g(0); w = s.partition(p, [(.967, 3.033), (9.967, 11.033)], (3.22, 9.78), tile=('board', .0, 9.), joint='wainDeep', slot='trim', posts=4, arch=(1.30, .0), z1=.96)
    for u, L, z in ((w.u, w.w, .96), (s.u(p, 2, 6.97), 2.066 * T, 1.30), (s.u(p, 10.5, 6.97), 1.066 * T, 1.30)):     # the boards go on above the openings
        s.solid += K.tiles(p, z + .064, HIGH - .006, 'board', u0=u - L / 2 - .020, L=u + L / 2 + .020, seed=int(L * 9))
    s.solid += hang(p, S.awning(4.50, .20, .15, 25, ('trim', 'red')), s.u(p, 6.5, 6.97), 1.20)
    s.solid += hang(p, S.life_ring(.150, .040), s.u(p, .46, 6.97), 1.10) + hang(p, S.anchor(.44, 'trim'), s.u(p, 11.53, 6.97), 1.10)
    s.solid += hang(p, S.sign_box(1.7, .30, 'fish', 'bulb', 'cab'), s.u(p, 6.5, 6.97), 1.42)
    full = dict(low=None, tile=('subway', .0, 9.), base=False)
    p = g(4); s.wall(p, holes=[W(s, p, 0, 11.95, 1.30, .74, 1.62, .0, (3, 1), 'trim')], **full)
    s.solid += hang(p, S.hood(1.42, .62, .38), s.u(p, 0, 9.0), 1.20) + hang(p, S.rail(.80, [(-.28, S.tool('turner', .24)), (-.10, S.tool('ladle')), (.08, S.tool('whisk', .24)), (.26, S.tool('pan', .22))]), s.u(p, 0, 10.5), 1.10)
    s.solid += hang(p, S.fish_net(1.10, .46), s.u(p, 0, 13.85), 1.30)
    p = g(1); s.wall(p, holes=[W(s, p, 12, 9.0, .92, .74, 1.62, .0, (2, 1), 'trim'), W(s, p, 12, 12.0, .92, .74, 1.62, .0, (2, 1), 'trim')], **{**full, 'tile': ('subway', .50, 1.25)})
    s.solid += hang(p, S.shelf(.86, [(-.32, S.jar(.042, .09, fill='gold')), (-.20, S.jar(.042, .075, fill='crisp')), (-.08, S.jar(.038, .095, fill='red')), (.08, S.bowls(4)), (.26, S.plates(5))]), s.u(p, 12, 10.5), .94) + hang(p, S.slips(.80, 5), s.u(p, 12, 10.5), 1.44)
    f = lambda x, z, h: (*s.xy(x, z), h)
    for (p0, p1, n) in ((f(.10, 7.25, 1.66), f(.10, 10.9, 1.62), 8), (f(.10, 10.9, 1.62), f(.10, 14.7, 1.66), 8), (f(11.90, 7.25, 1.66), f(11.90, 10.4, 1.62), 7), (f(11.90, 10.4, 1.62), f(11.90, 13.1, 1.66), 6)):
        s.solid += S.pennants(p0, p1, n, .06, .120, ('red', 'trim', 'wain', 'gold'), .13)
    for i in (2, 3):
        s.wall(g(i), None, base=False, outer='wainDeep', tall=LOW)
    s.clad([g(2), g(3)], .0, LOW - .01, 'board', seed=4, slot='wainDeep')
    q = .080 / T
    ends(s, ((12.03 + q, 13.30), (-.03 - q, 15.03 + q)), slot='wain')
    s.band([g(1), g(4)], 1.80, 'wain')

    seam_55(s)
    s.bench(1, 14, 5, 15, 'b', 't', r=.05, cross=3); s.bench(6, 14, 11, 15, 'b', 't', r=.05, cross=2)
    for x in (2, 8):
        s.put(S.dredge(), x + .5, 14.5)
    # corners: a step of planks with things from the harbour
    s.step([(-.02, 13.0, 0), (1.0, 13.0, 0), (1.0, 15.02, 0), (-.02, 15.02, 0)], .10)
    s.step([(11.0, 13.0, 0), (12.02, 13.0, 0), (12.02, 13.31, 0), (11.03, 15.02, 0), (11.0, 15.02, 0)], .10)
    s.step([(5.0, 14.0, 0), (6.0, 14.0, 0), (6.0, 15.02, 0), (5.0, 15.02, 0)], .10)
    s.put(S.sack(1.15, full='crisp'), .40, 13.40, .10); s.put(S.sack(.90, full='crisp'), .74, 13.62, .10, 30); s.put(S.barrel(.150, .34), .42, 14.42, .10); s.put(S.float_ball(.070, 'red'), .82, 14.72, .10)
    s.put(S.fish_box(.46, .32, .15, 'trim', 2), 11.44, 13.42, .10, 80); s.put(S.coil(.10, 3, .018), 11.22, 14.12, .10)
    for dx, dz, sl in ((-.20, -.22, 'gold'), (.18, -.18, 'gold'), (-.02, .06, 'red'), (.24, .22, 'gold')):
        s.put(S.oil_can(sl), 5.5 + dx, 14.46 + dz, .10, 20 * dx)

    pier(s)
    deck_55(s)
    s.tiled(['x' * 12] * 5 + ['x' * 7 + 'k' * 5] + ['k' * 12] * 8 + ['k' * 11 + ' '], base='paveDeep')
    return s


SEA = -.34


def deck_55(s, keep=lambda x, y: True):
    """the planks the guests walk on; behind the buffet lie kitchen tiles"""
    S.planks(s, -.03, -.03, 7, 6, 'z', seed=4, keep=keep); S.planks(s, 7, -.03, 12.03, 5, 'z', seed=9, keep=keep)


def pier(s):
    """a jetty round the house, posts with ropes, water, boats, buoys"""
    z = -.012
    x0, x1, z0, z1 = -1.15, 13.15, -.62, 16.35                               # the edge of the jetty
    S.planks(s, x0, -.04, .0, z1 - 1.0, 'x', w=.21, z=z, slots=('road', 'line'), seed=1, long=(9, 9), to='out')
    S.planks(s, 10.9, -.04, x1, z1 - 1.0, 'x', w=.21, z=z, slots=('road', 'line'), seed=2, long=(9, 9), to='out')
    S.planks(s, x0, z0, x1, -.04, 'z', w=.21, z=z, slots=('road', 'line'), seed=3, long=(9, 9), to='out')
    S.planks(s, x0, z1 - 1.0, x1, z1, 'z', w=.21, z=z, slots=('road', 'line'), seed=5, long=(9, 9), to='out')
    s.out.append(ground(s, 'roadDeep', [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], z - .010, mix=.6))
    P = [s.xy(*q) for q in ((x0, z1), (x1, z1), (x1, z0), (x0, z0))]           # the side of the deck: a thick beam
    for i in range(4):
        a, b = P[i], P[(i + 1) % 4]; t = unit((b - a)[None])[0]; n = V(t[1], -t[0], 0)
        s.out.append(skin('woodDark', [np.array([(*a, z), (*b, z)]), np.array([(*a, z - .13), (*b, z - .13)])], [[n, n]] * 2, np.array([.0, .0, .7, .7]), False))
    e = .045 / T
    row = lambda pts: [tuple(s.xy(*q)) for q in pts]
    lx, rx = x0 + e, x1 - e
    s.out += S.rail_rope(row([(lx, zz) for zz in (.2, 2.5, 4.8, 7.1, 9.4, 11.7, 14.0)]), sea=SEA) + S.rail_rope(row([(rx, zz) for zz in (.2, 2.5, 4.8, 7.1, 9.4, 11.7, 14.0)]), sea=SEA)
    s.out += S.rail_rope(row([(x, z1 - e) for x in (.6, 3.0, 5.4)]), sea=SEA) + S.rail_rope(row([(x, z1 - e) for x in (7.6, 10.0, 12.4)]), sea=SEA)
    # the sea
    m = np.array([*s.xy(6, 7.5)]); hx, hy = 7.15 * T, 8.5 * T
    gx, gy = m[0] + np.linspace(-14, 14, Q(29, 15)), m[1] + np.linspace(-11, 12, Q(25, 13))
    near = lambda v: np.clip(np.hypot(np.maximum(np.abs(v[:, 0] - m[0]) - hx, 0), np.maximum(np.abs(v[:, 1] - m[1]) - hy, 0)) / 3.4, 0, 1)
    s.out.append(skin('water', np.array([[(x, y, SEA) for x in gx] for y in gy]), np.tile(V(0, 0, 1), (len(gy), len(gx), 1)), lambda v: .95 * near(v) ** .8, False))
    for i in range(4):                                                         # foam where it meets the jetty
        a, b = P[i], P[(i + 1) % 4]; t = unit((b - a)[None])[0]; n = np.array([t[1], -t[0]])
        s.out.append(skin('foam', [np.array([(*(a + n * .02), SEA + .004), (*(b + n * .02), SEA + .004)]), np.array([(*(a + n * .10), SEA + .004), (*(b + n * .10), SEA + .004)])], np.tile(V(0, 0, 1), (2, 2, 1)), .25, False))
    rng = np.random.default_rng(6)
    for i in range(Q(60, 40)):
        x, y = m[0] + rng.uniform(-9.5, 9.5), m[1] + rng.uniform(-8.5, 9.5)
        if abs(x - m[0]) < hx + .4 and abs(y - m[1]) < hy + .3:
            continue
        L, h = rng.uniform(.18, .46), rng.uniform(.012, .022); t = np.linspace(-1, 1, Q(9, 4))
        s.out.append(skin('foam', [np.stack([x + t * L / 2, y + .035 * np.cos(t * 1.4) + k * h * (1 - t * t), t * 0 + SEA + .003], 1) for k in (-1, 1)], np.tile(V(0, 0, 1), (2, len(t), 1)), .35, False))
    B = lambda parts, x, zz, yaw=0, h=SEA: s.put(parts, x, zz, h, yaw, 'out')
    for x, zz, yaw, L, c, mast in ((-2.55, 2.2, 82, 1.35, 'red', False), (-2.7, 6.0, 98, 1.2, 'gold', False), (14.6, 1.7, 95, 1.4, 'wain', False), (14.75, 5.4, 80, 1.25, 'red', False), (3.6, -1.75, 4, 1.3, 'gold', False), (9.3, -1.85, 176, 1.25, 'red', False), (-2.6, 10.6, 86, 1.3, 'wain', False), (14.7, 9.8, 100, 1.35, 'gold', False), (4.4, 17.6, 176, 1.3, 'red', False), (-4.6, .2, 60, 1.6, 'wain', True), (17.0, -1.2, 120, 1.6, 'red', True)):
        B(S.boat(L, c, mast), x, zz, yaw)
    for x, zz, c in ((-3.6, 8.4, 'red'), (15.9, 7.6, 'gold'), (6.4, -2.3, 'red'), (-3.5, 13.0, 'gold'), (15.8, 13.0, 'red'), (9.4, 17.8, 'gold')):
        B(S.buoy(c, 1.2), x, zz)
    D = lambda parts, x, zz, yaw=0: s.put(parts, x, zz, z, yaw, 'out')
    D(S.gull(), -.62, 1.45, 215); D(S.gull(), 12.62, 3.3, 160); D(S.gull(), 6.5, 15.72, 205); D(S.gull(), 6.95, 15.86, 150)
    D(S.fish_box(), -.60, 3.55, 85); D(S.barrel(.150, .34), 12.62, 6.05); D(S.crab_trap(.32), -.60, 8.4, 95); D(S.crab_trap(.32), 12.64, 11.0, 80); D(S.fish_box(slot='gold', seed=3), 12.66, 8.6, 92); D(S.coil(.14, 3, .020), -.58, 11.2); D(S.bollard(.20), 2.0, 15.86); D(S.bollard(.20), 11.4, 15.86)
