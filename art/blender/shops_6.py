"""3-6 (the lunch of the school's birthday): big pans on the left, packing lunch boxes on the right, belts through the wall between them. Two rooms side by side, see shop_zones.py. Everything in cells of the whole map."""
from shop_parts_6 import *
import shop_parts_6 as S
import shopkit as K
from shopkit import Hole, TH, TOP, hang, run
from shop_base import HIGH, LOW, ground, paving, slabs, strip
from shop_zones import Zone
from shops_2 import W, put_all
from shops_3 import ends
from dining import T

GRANNY = 'granny-buffet'
MAP_36 = ['#1C=KKK=GG##=D=S2#2S=D#', 'C................=....=', 'C........>>>>>...=....W', '1........>>>>>...=....W', '=....C...<<<<<........=', '3....C...<<<<<........4', '=....=................T', '#3FF=#T==C=#P=P=P=P=P=#']
PAL_36 = dict(wall='#b9def2', wallDeep='#83b8d6', wain='#9d97cc', wainB='#a9a3d5', wainDeep='#7871aa', trim='#fcf7ec', trimDeep='#dccfb4', reveal='#eef1ee', cap='#8780bb', capDeep='#625b94', tile='#fdf8ea', tileB='#f6e7bd', grout='#dbcba2',
              brick='#cf7d62', brickB='#bd6c53', cab='#eebb54', cabDeep='#bb8733', cabDoor='#f4ca70', top='#dedbec', topDeep='#a9a4c8', wood='#b98a5e', woodDark='#7f5c40', woodPale='#e0bd8b', lamp='#cf5f4c', lampDeep='#9a4334', cloth='#cf5f4c', kick='#544d63',
              pave='#8fb99a', paveB='#9dc4a6', paveDeep='#6b9478', road='#d9cbb0', roadDeep='#b9a98b', line='#f6efdd', grass='#a3c17e', grassDeep='#7fa05e', red='#d4604d', gold='#f0bf55', water='#7db4cf', waterDeep='#4f89a8', slate='#4c7a62', leaf='#86ad6c', leafDark='#587f4c', leafB='#b9d59a', petalA='#f0a9a0', petalB='#f7dd97', crisp='#cf8545', pot='#8780bb', potDeep='#625b94', metal='#d3d8da', metalDark='#9aa3a8')
HALL_36 = dict(tileA='#f7f2e6', tileB='#d6d1ea', grout='#aca6c6')
A_, B_ = 12.03, 10.97                                                   # the wall between the rooms, seen from the left room and from the right one


def heap(s, box, things, h=.10):
    a, b, c, d = box
    s.step([(a, b, 0), (c, b, 0), (c, d, 0), (a, d, 0)], h, 'capDeep', 'capDeep', .25)
    for p, x, z, *yaw in things:
        s.put(p, x, z, h, *(yaw or [0]))


def between(s, p, x, side, **k):
    """the wall between the two rooms, from its own room: one wide opening, two posts, above the belts a board with a strip curtain. side = 1: the wall is on the right of the room"""
    h = Hole(s.u(p, x, 4.0), 6.066 * T, -.012, 1.30, .0, glass=False)
    s.wall(p, holes=[h], base=False, **k)
    s.solid += hang(p, S.gateway(h, 'wood'), h.u)
    for z in (2.035, 5.965):
        s.solid += hang(p, S.box('wood', .056, 1.30, TH, 0, .65, -TH, .006, 1, .1), s.u(p, x, z))
    m = s.u(p, x, 4.0); L = 3.80 * T
    s.solid += hang(p, S.box('wain', L, .34, TH * .70, 0, 1.13, -TH * .85, .010, 1, .05), m) + hang(p, S.box('wood', L, .040, TH * .86, 0, .960, -TH * .93, .008, 1, .1), m)
    s.solid += hang(p, S.curtain(L, .245), m, .945, -TH * .5)
    for q, sign in ((-1.0, S.sign_lunch), (1.0, S.sign_plate)):            # food goes over on the far pair of belts, clean plates come back on the near pair
        s.solid += hang(p, sign(.115), m + q * .72 * side, 1.13, -TH * .85 + TH * .70)
    a, b = (x - .35, x + .30) if side > 0 else (x - .30, x + .35)
    s.gates.append([a, .75, b, 7.25])


def checker(s, cells, z=.0, slots=('pave', 'paveB'), n=1, g=.004):
    for c, r in cells:
        for i in range(n):
            for j in range(n):
                a, b = s.xy(c + i / n, r + j / n), s.xy(c + (i + 1) / n, r + (j + 1) / n)
                s.solid.append(S.quad(slots[((c + r) * n + i + j) % 2], [(a[0] + g, b[1] + g, z), (b[0] - g, b[1] + g, z), (b[0] - g, a[1] - g, z), (a[0] + g, a[1] - g, z)], (0, 0, 1), .04 * ((c * 5 + r * 3) % 4)))


def shop_3_6_a():
    """the big kitchen: three pans and a griddle under hoods along the back, a blackboard on the cupboard that stands forward, belts through the wall on the right"""
    pts = [(-.03, -.03, 0), (10.04, -.03, 0), (10.04, .68, 0), (A_, .68, 0), (A_, 8.03, 0), (.97, 8.03, 0), (-.03, 7.03, 0)]
    s = Zone('3-6_a', GRANNY, MAP_36, (0, 0, 12, 8), pts, True, PAL_36); s.name, s.hall = '大鍋廚房', HALL_36
    g = s.g; tiles = dict(low=None, tile=('subway', .50, 1.02), base=False)
    p = g(0); s.wall(p, holes=[W(s, p, 2.05, 0, 1.36, .66, 1.62, .0, (3, 2), 'trim')], **tiles)
    s.solid += hang(p, S.hood(2.20, .62, .30), s.u(p, 5.5, 0), 1.22) + hang(p, S.hood(1.44, .62, .30), s.u(p, 9.0, 0), 1.22) + hang(p, S.rail(.60, [(-.20, S.tool('ladle')), (.0, S.tool('turner', .24)), (.20, S.tool('whisk', .24))]), s.u(p, 7.46, 0), 1.06) + hang(p, S.clock(.12), s.u(p, 3.50, 0), 1.10)
    s.wall(g(1), None, 'wain', base=False)
    p = g(2); s.wall(p, low=('board', .40), rail='gold', base=False); s.solid += hang(p, S.blackboard(1.32, .62), p.L / 2, .88)
    between(s, g(3), A_, 1, low=None, tile=('subway', .50, 1.02))
    p = g(6); hs = [W(s, p, 0, z, 1.10, .66, 1.62, .0, (2, 2), 'trim') for z in (4.75,)]; s.wall(p, holes=hs, **tiles)
    s.solid += hang(p, S.shelf(.96, [(-.38, S.jar(.042, .09, fill='red')), (-.26, S.jar(.042, .075, fill='gold')), (-.14, S.jar(.040, .10, fill='crisp')), (.02, S.bowls(4, .054, 'wain')), (.18, S.bowls(5, .054, 'trim')), (.36, S.plates(7))]), s.u(p, 0, 1.55), .98) + hang(p, S.drawings(4, 2), s.u(p, 0, 3.0), 1.12) + hang(p, S.wall_fan(.15), s.u(p, 0, 6.40), 1.14)
    front = [g(4), g(5)]
    for q in front:
        s.wall(q, None, base=False, outer='wainDeep', tall=LOW)
    s.clad(front, .0, LOW - .01, 'board', seed=2, slot='wainDeep')
    q = .080 / T
    ends(s, ((-.03 - q, 7.03 + q * .4), (A_ + q, 8.03 + q)), slot='cap')
    s.solid.append(K.lid('capDeep', np.array([s.xy(*q) for q in ((10.04, -.24), (10.04, .68), (A_ + .21, .68), (A_ + .21, -.24))]), HIGH - .04))
    s.band([g(0), g(6)], 1.80, 'gold')

    s.bench(1, 0, 4, 1, 't', 'b', r=.04, cross=2); s.bench(7, 0, 8, 1, 't', 'b', r=.04)
    s.bench(0, 1, 1, 7, 'l', 'r', r=.05, cross=2); s.bench(5, 4, 6, 7, '', 'lr', r=.08)
    s.bench(1, 7, 2, 8, 'b', 't', r=.05); s.bench(4, 7, 5, 8, 'b', 't', r=.05); s.bench(7, 7, 11, 8, 'b', 't', r=.05, cross=2)
    heap(s, (-.02, -.02, 1, 1), [(S.sack(1.15), .40, .42), (S.sack(.85, full='gold'), .74, .74)])
    s.step([(-.02, 7.0, 0), (1.0, 7.0, 0), (1.0, 8.02, 0), (.97, 8.02, 0)], .10, 'capDeep', 'capDeep', .25); s.put(S.tins(), .68, 7.30, .10, 40)
    heap(s, (5, 7, 6, 8.02), [(S.tray_stack(9), 5.5, 7.40), (S.sack(.70, full='leafB'), 5.48, 7.80)])
    heap(s, (11, 7, A_ - .01, 8.02), [(S.drink_crates(2, ('red', 'water')), 11.48, 7.46, 4)])

    yard(s)
    s.tiled(['k' * 12 + ' ' * 11] * 7 + [' ' + 'k' * 11 + ' ' * 11], base='paveDeep', under=[(-.03, -.03), (15.2, -.03), (15.2, 8.03), (.97, 8.03), (-.03, 7.03)])
    checker(s, [(c, r) for c in (12, 13, 14) for r in range(1, 8)])
    return s


def shop_3_6_b():
    """where the lunch boxes are packed: a green sports floor with white lines, flags, children's pictures, a long counter with five windows for the pupils outside"""
    pts = [(B_, .68, 0), (11.96, .68, 0), (11.96, -.03, 0), (23.03, -.03, 0), (23.03, 7.03, 0), (22.03, 8.03, 0), (B_, 8.03, 0)]
    s = Zone('3-6_b', GRANNY, MAP_36, (11, 0, 12, 8), pts, True, PAL_36); s.name, s.hall = '便當檯', HALL_36
    g = s.g; dado = dict(low=('board', 1.0), rail='gold', base=False)
    s.wall(g(0), **dado)
    s.wall(g(1), None, 'wain', base=False)
    p = g(2); s.wall(p, holes=[W(s, p, x, 0, 1.50, .66, 1.62, .0, (3, 2), 'trim') for x in (14.05, 20.15)], low=None, tile=('tile', .50, .98), base=False)
    s.solid += hang(p, S.blackboard(1.20, .60, 1), s.u(p, 17.0, 0), .98) + hang(p, S.shelf(.50, [(-.16, S.trophy(.16)), (.0, S.trophy(.20)), (.16, S.trophy(.15, 'metal'))]), s.u(p, 12.46, 0), .92)
    s.solid += hang(p, S.clock(.12), s.u(p, 21.85, 0), 1.08)
    p = g(3); s.wall(p, holes=[W(s, p, 23, 4.75, 1.10, .66, 1.62, .0, (2, 2), 'trim')], low=None, tile=('tile', .50, .98), base=False)
    s.solid += hang(p, S.drawings(5, 3), s.u(p, 23, 2.35), 1.10) + hang(p, S.banner(.30, .60, 'cloth', 1), s.u(p, 23, 6.45), 1.46)
    between(s, g(6), B_, -1, low=None, tile=('tile', .50, .98))
    s.wall(g(4), None, base=False, outer='wainDeep', tall=LOW); s.wall(g(5), None, base=False, outer='wainDeep', tall=.44, coping='gold')
    s.clad([g(4)], .0, LOW - .01, 'board', seed=2, slot='wainDeep'); s.clad([g(5)], .0, .43, 'board', seed=3, slot='wainDeep')
    q = .080 / T
    ends(s, ((23.03 + q, 7.03 + q * .4), (B_ - q, 8.03 + q)), slot='cap')
    s.solid.append(K.lid('capDeep', np.array([s.xy(*q) for q in ((B_ - .21, -.24), (B_ - .21, .68), (11.96, .68), (11.96, -.24))]), HIGH - .04))
    s.band([g(2), g(3)], 1.80, 'gold')
    f = lambda x, z, h: (*s.xy(x, z), h)
    fl = ('red', 'gold', 'water', 'petalA', 'leafB')
    for p0, p1, n in ((f(12.05, .12, 1.52), f(17.0, .12, 1.46), 12), (f(17.0, .12, 1.46), f(22.9, .12, 1.52), 14), (f(22.9, .15, 1.52), f(22.9, 6.9, 1.50), 15)):
        s.solid += S.pennants(p0, p1, n, .10, .125, fl, .14)

    s.bench(12, 0, 15, 1, 't', 'b', r=.04, cross=2); s.bench(16, 0, 17, 1, 't', 'b', r=.04); s.bench(18, 0, 19, 1, 't', 'b', r=.04); s.bench(20, 0, 22, 1, 't', 'b', r=.04, cross=3)
    s.bench(17, 1, 18, 4, '', 'lr', r=.08); s.bench(22, 1, 23, 2, 'r', 'l', r=.05); s.bench(22, 4, 23, 6, 'r', 'l', r=.05)
    s.bench(12, 7, 22, 8, 'b', 't', r=.05, cross=3)
    heap(s, (17, -.02, 18, 1), [(S.bento_stack(8, 1), 17.28, .30, 4), (S.bento_stack(6, 2), 17.72, .34, -5), (S.bento_stack(4, 3), 17.48, .74, 8)])
    heap(s, (22, -.02, 23.02, 1), [(S.tray_stack(12, 'red'), 22.46, .46, 90)])
    s.step([(22.0, 7.0, 0), (23.02, 7.0, 0), (22.03, 8.02, 0), (22.0, 8.02, 0)], .10, 'capDeep', 'capDeep', .25); s.put(S.bento_stack(4, 4), 22.36, 7.26, .10, 40)
    heap(s, (B_ + .01, 7, 12, 8.02), [(S.bento_stack(7, 3), 11.42, 7.34, 4), (S.bento_stack(5, 0), 11.62, 7.74, -6)])

    yard(s)
    s.tiled(['k' * 11 + ' ' * 12] * 8, base='paveDeep', under=[(7.8, -.03), (23.03, -.03), (23.03, 7.03), (22.03, 8.03), (7.8, 8.03)])
    checker(s, [(c, r) for c in range(11, 23) for r in range(1, 8) if (c, r) != (22, 7)])
    lines(s)
    return s


def lines(s, z=.0022):
    """the white lines of a sports floor; paint, nothing to trip over"""
    x0, x1, z0, z1, w = 12.2, 21.8, 1.25, 6.75, .045
    P = [s.xy(*q) for q in ((x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0))]
    for a, b in zip(P, P[1:]):
        t = unit((b - a)[None])[0]; n = np.array([-t[1], t[0]]) * w / 2
        s.solid.append(S.quad('line', [(*(a - n), z), (*(b - n), z), (*(b + n), z), (*(a + n), z)], (0, 0, 1), .1))
    for cx in (15.5, 20.0):
        c = s.xy(cx, 4.7); a = np.linspace(0, math.tau, Q(49, 25)); r = .62
        s.solid.append(skin('line', [np.stack([c[0] + np.cos(a) * q, c[1] + np.sin(a) * q, a * 0 + z], 1) for q in (r + w / 2, r - w / 2)], np.tile(V(0, 0, 1), (2, len(a), 1)), .1, False))


def yard(s):
    """round the school: the flat roof of the room next door, a running track, grass, a slide, a basketball stand, balloons for the birthday"""
    z = -.009; left = s.key[-1] == 'a'
    out = lambda parts, x, zz, h=z, yaw=0: s.put(parts, x, zz, h, yaw, 'out')
    s.out.append(ground(s, 'road', [(-10, -8), (33, -8), (33, 17), (-10, 17)], z - .004, mix=.1))
    s.out.append(ground(s, 'grass', [(-10, -8), (33, -8), (33, -1.0), (-10, -1.0)], z, mix=.15))
    a, b = (-10, -1.2) if left else (24.2, 33)
    s.out.append(ground(s, 'grass', [(a, -1.0), (b, -1.0), (b, 9.6), (a, 9.6)], z, mix=.15))
    s.out.append(ground(s, 'brick', [(-10, 10.4), (33, 10.4), (33, 14.4), (-10, 14.4)], z, mix=.05))                       # the track
    s.out += [strip(s, 'line', [(-10, q), (33, q)], .045, z + .003)[0] for q in (10.5, 11.8, 13.1, 14.35)]
    # the roof of the other room: it covers what stands there
    h = 2.06
    x0, x1 = (12.26, 24.4) if left else (-1.4, 10.74)
    c = [s.xy(*q) for q in ((x0, 8.24), (x1, 8.24), (x1, -.24), (x0, -.24))]
    s.out.append(S.quad('topDeep', [(*q, h) for q in c], (0, 0, 1), np.array([.10, .10, .25, .25])))
    s.out.append(S.quad('wain', [(*c[0], -.02), (*c[1], -.02), (*c[1], h + .10), (*c[0], h + .10)], (0, -1, 0), np.array([.6, .6, .1, .1])))
    e = .16
    s.out += S.slab('cap', S.rect(c[1][0] - c[0][0], e, .02, 1, at=((c[0][0] + c[1][0]) / 2, c[0][1] + e / 2)), h, h + .13, .012)
    n = 5
    for i in range(1, n):                                                    # seams of the roofing
        x = c[0][0] + (c[1][0] - c[0][0]) * i / n
        s.out.append(S.quad('top', [(x - .02, c[0][1] + e, h + .003), (x + .02, c[0][1] + e, h + .003), (x + .02, c[2][1], h + .003), (x - .02, c[2][1], h + .003)], (0, 0, 1), .2))
    R = lambda parts, x, zz, yaw=0: out(parts, x, zz, h, yaw)
    if left:
        R(S.vent(), 13.6, 1.6); R(S.vent(), 13.7, 3.4); R(S.water_tank(.40, .62), 15.3, 2.4); R(S.aircon(), 14.0, 5.6, 20); R(S.ball(), 13.2, 6.9)
        out(S.slide('red'), -2.5, 3.0, z, 60); out(S.tree(1.7, .50, 1), -3.0, .3); out(S.cones(3), -1.9, 6.7, z, 70); out(S.ball(slot='red'), -1.5, 5.3); out(S.tree(1.5, .44, 4), -3.6, 6.2)
        out(S.balloons(7, 1), 2.7, 9.1); out(S.bench(1.1), 5.6, 9.2); out(S.bicycle('red'), 9.0, 9.25, z, 4); out(S.cones(4, .62), 7.2, 11.2)
    else:
        R(S.vent(), 9.4, 1.2); R(S.vent(), 9.3, 3.0); R(S.vent(), 9.4, 4.8); R(S.water_tank(.40, .62), 7.7, 2.2); R(S.aircon(), 8.6, 6.6, -10)
        out(S.hoop(1.75), 25.3, 2.4, z, -52); out(S.ball(), 24.7, 3.9); out(S.tree(1.6, .48, 2), 26.0, .1); out(S.slide('water'), 25.6, 6.4, z, -60)
        out(S.balloons(7, 2), 23.0, 8.9); out(S.balloons(6, 5), 11.2, 9.0); out(S.cones(4, .62), 19.4, 11.2)
    for i, x in enumerate(np.arange(-1.0, 24.0, 1.9)):                     # a hedge between yard and track
        if not 11.0 < x < 22.6 or left:
            out(S.hedge(1.15, .24, .24, seed=i), x, 9.95) if (x < 12) == left else None
