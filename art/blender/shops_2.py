"""The second three shops: 4-2 (old shop on a street corner), 4-3 (hut on the beach), 5-2 (pavilion on a lawn). Same way of working as 4-1 and 5-1 in shops.py.

Every shop has its own outline and its own colours (`palette`, on top of those of its venue). Where the map has counter cells that only touch at a corner,
the counter is drawn as one piece: a waist of 38 cm joins them, both cells keep their full square of top.
"""
from shop_parts_2 import *
import shop_parts_2 as S
import shopkit as K
from dining import T
from shopkit import Hole, TH, TOP, hang, run
from shop_base import HIGH, LOW, Shop, ground, lawn, paving, slabs, strip

WAIST, OUT = .61, .36                                                  # corners of a counter that steps from cell to cell: how round where it is hollow / where it sticks out


def W(s, p, x, z, w, z0=.52, z1=1.0, rise=.20, bars=(2, 2), style='wood', **k):
    return Hole(s.u(p, x, z), w, z0, z1, rise, bars, style, **k)


def put_all(s, parts, spots, h=0.0, to='solid'):
    for x, z, *yaw in spots:
        s.put(parts, x, z, h, *(yaw or [0]), to=to)


def bed(s, x, z, L, yaw=0, seed=0, h=-.009, d=.30):
    s.put(S.flower_bed(L, d, seed), x, z, h, yaw, 'out')


# ------------------------------------------------------------------ 4-2
def shop_4_2():
    """an old shop on the corner of two streets. The front left corner is cut off by one long slanted shop window, opposite to it a smaller cut with a window seat;
    a kitchen in the back left corner, one in the front right corner, the guests on the diagonal in between"""
    rows = ['#=L=##E######', 'T...,,,,,,,,#', '=...,,h,hth,#', '=...=,t,,,,,#', '#===,,h,,==D#', '##hth,,,=...O', '##,,,,,.....O', '##,,,,,.....C', '#####W=123CD#']
    a, b, z0, R, D = 6.5 - .600, 6.5 + .600, .134, 12.30, 6.2             # D: the slanted window lies on z = x + 6.2
    pts = [(b, z0, 0), (R - .985, z0, 0), (R, 1.119, 0), (R, 4.97, 0), (13.03, 4.97, 0), (13.03, 8.03, 0), (13.03, 9.03, 0), (9.03 - D, 9.03, 0), (.95, .95 + D, 0), (-.03, D - .03, 0), (-.03, -.03, 0), (4.03, -.03, 0),
           (4.03, .75, 0), (4.62, .75, 0), (4.62, z0, 0), (a, z0, 0)]
    s = Shop('4-2', 'corner-pizza', rows, pts, lambda x, z: np.full(np.shape(z), HIGH), dict(front='door_pizza', cell=[6, 0]), dict(plates=[[11, 4], [11, 8]], wash=[5, 8], washed=[6, 8]),
             dict(wall='#f0e1be', wallDeep='#d2bb8e', wain='#5f8087', wainB='#6a8b91', wainDeep='#456269', trim='#f5ead2', trimDeep='#d8c5a0', reveal='#eedcb8', cap='#4e6d75', capDeep='#37525a', tile='#f5edd9', tileB='#ebdcbd', grout='#cfbb96', cab='#e8d9b8', cabDeep='#b9a27a',
                  cabDoor='#f1e5c8', top='#8f6148', topDeep='#684331', wood='#a27a5b', woodDark='#745440', woodPale='#cfb189', lamp='#b5594a', lampDeep='#86402f', cloth='#a9604a', kick='#5d4a3e', pave='#cdc7b8', paveB='#c0b9a8', paveDeep='#9e9684', road='#85898f'))
    g = lambda i: s.seg[(i, 'line')]

    # walls, clockwise from the door
    p = g(0); s.wall(p, holes=[W(s, p, 8.12, z0, 1.06, .56, 1.34, .0, (3, 2)), W(s, p, 10.18, z0, 1.06, .56, 1.34, .0, (3, 2))])
    p = g(1); s.wall(p, holes=[Hole(p.L / 2, .66, .56, 1.44, .33, (2, 2), 'wood')])
    p = g(2); s.wall(p, holes=[W(s, p, R, 2.02, .78, .56, 1.44, .36)], close=(1,))
    s.wall(g(3), None, tile=('brick', .0, 9.), base=False)
    s.wall(g(4), None, tile=('brick', .0, 9.), base=False)
    for i in (5, 6):
        s.wall(g(i), None, base=False, outer='mortar', tall=LOW)
    s.wall(g(7), None, base=False, outer='mortar', tall=.20)
    p = g(8); w0 = Hole(p.L / 2, .74, .34, 1.62, .37, (2, 3), 'wood'); s.wall(p, None, holes=[w0], base=False, outer='mortar')
    tiled = dict(low=None, tile=('subway', .50, 1.30), base=False)
    p = g(9); s.wall(p, holes=[W(s, p, 0, 3.02, .86, .56, 1.44, .31, (2, 2)), W(s, p, 0, 5.02, .98, .44, 1.50, .36, (2, 3))], **tiled)
    p = g(10); s.wall(p, **tiled)
    for i in (11, 12, 13):
        s.wall(g(i), None, tile=('brick', .0, 9.), base=False)
    s.wall(g(14))
    s.lintel(1.24)
    s.band([g(i) for i in (0, 1, 2, 9, 10, 14)], 1.76)
    s.screen(g(7), .238, .60, 4, 'trim')
    for x, z in ((R + .03, 4.97 - .11), (13.03 + .080 / T, 8.03)):
        s.put(S.pillar(HIGH + (.06 if x > 13 else -.02), .20 if x > 13 else .15, foot=False), x, z)
    q = .080 / T / math.sqrt(2); s.put(S.pillar(HIGH + .06, .17, foot=False), .95 - q, .95 + D + q, 0, 45); s.put(S.pillar(.62, .16, foot=False), 9.03 - D - q * .6, 9.03 + q * 1.4)
    s.clad([g(5), g(6)], .0, LOW - .01, seed=5); s.clad([g(7)], .0, .20 - .01, seed=8)

    # counters
    s.counter([(1.0, -.025, 0), (1.0, 1.0, .05), (4.02, 1.0, 0), (4.02, -.025, 0)], doors=[(x + .5, 1.0 - .034 / T, 0, .62) for x in (1, 2, 3)], joints=[((1.03, .34), (3.99, .34)), ((1.03, .67), (3.99, .67))])
    # one long bar that starts at the left wall, runs in front of the back kitchen and turns up at its end
    s.counter([(-.025, 2.0, 0), (1.0, 2.0, .06), (1.0, 4.0, WAIST), (4.0, 4.0, WAIST), (4.03, 3.03, OUT), (4.97, 3.03, OUT), (4.97, 4.0, OUT), (4.0, 4.0, WAIST), (3.97, 4.97, OUT), (1.0, 4.97, .10), (1.0, 4.42, .20), (.58, 4.0, .20), (-.025, 4.0, 0)],
              doors=[(1.62, 4.97 - .034 / T, 0, .62), (2.62, 4.97 - .034 / T, 0, .62)], joints=[((1.10, 4.50), (3.55, 4.50)), ((3.76, 4.24), (4.72, 3.28)), ((.50, 2.03), (.50, 3.90)), ((.62, 4.0), (1.08, 4.46))])
    s.counter([(R - .005, 4.03, 0), (9.03, 4.03, OUT), (9.0, 5.0, WAIST), (8.03, 5.0, OUT), (8.03, 5.97, OUT), (8.97, 5.97, OUT), (9.0, 5.0, WAIST), (R - .005, 4.97, 0)],
              doors=[(10.5, 4.97 - .034 / T, 0, .62), (11.5, 4.97 - .034 / T, 0, .62), (8.5, 5.97 - .034 / T, 0, .34)], joints=[((9.35, 4.50), (12.0, 4.50)), ((9.24, 4.76), (8.28, 5.72))])
    s.counter([(6.0, 8.0, .05), (12.0, 8.0, .03), (12.0, 9.025, 0), (6.0, 9.025, 0)], joints=[((6.03, 8.34), (11.97, 8.34)), ((6.03, 8.68), (11.97, 8.68)), ((8.1, 8.03), (8.1, 8.34)), ((10.3, 8.34), (10.3, 8.68)), ((7.2, 8.68), (7.2, 8.995))])
    s.counter([(12.0, 7.0, .05), (13.025, 7.0, 0), (13.025, 8.0, 0), (12.0, 8.0, .05)], doors=[(12.0 + .034 / T, 7.5, -90, .62)], joints=[((12.34, 7.03), (12.34, 7.97)), ((12.68, 7.03), (12.68, 7.97))])
    for z in (5, 6):
        s.put(S.hearth(), 12.5, z + .5, 0, 90)
    s.put(S.soda(), 2.5, .5)

    # behind the slanted window: a raised step for the window display, never a counter
    s.step([(-.03, 4.02, 0), (.62, 4.02, .1), (1.0, 4.42, .1), (1.0, 5.0, .22), (2.0, 5.0, .30), (2.0, 8.0, .30), (4.97, 8.0, .08), (4.97, 9.03, 0), (9.03 - D, 9.03, 0), (-.03, D - .03, 0)], .10)
    s.put(S.jukebox(.66, .44, .29), .68, 5.42, .10, 24)
    s.put(S.tins(), 1.52, 5.56, .10, 60); s.put(S.barrel(.140, .30), 1.46, 6.56, .10); s.put(S.basket(.22, .16, .10), 1.46, 6.56, .40, 20); s.put(S.crate(fill='red'), 1.70, 7.38, .10, 48); s.put(S.crate(seed=3), .78, 6.36, .10, 45)
    s.put(S.sack(1.0), 2.72, 8.40, .10); s.put(S.sack(.80, full='tileB'), 3.12, 8.36, .10); s.put(S.pizza_boxes(8), 4.40, 8.46, .10, 8); s.put(S.pizza_boxes(4, seed=2), 3.86, 8.50, .10, -14)
    s.step([(12.0, 8.0, 0), (13.03, 8.0, 0), (13.03, 9.03, 0), (12.0, 9.03, 0)], .10)
    s.put(S.firewood((5, 4, 3), .048, .28), 12.5, 8.30, .10)
    s.step([(R - .985, z0, 0), (R, 1.119, 0), (R, 1.38, 0), (R - .27, 1.02, .20), (R - 1.40, .98, .25), (R - 1.40, z0, 0)], .26, 'wood', 'woodPale')        # window seat in the cut corner
    s.put(S.pot_plant('leafy', 1.15, 3), 11.63, .58, .26); s.put(S.pillow('red', .19), 11.14, .50, .26, 10)

    # on the walls
    s.put(S.dresser(), .475, .245)
    p = g(9); s.solid += hang(p, S.shelf(.80, [(-.28, S.jar(.040, .085, fill='red')), (-.16, S.jar(.040, .070, fill='gold')), (-.05, S.jar(.036, .090, fill='leafB')), (.09, S.bowls(3)), (.27, S.plates(7))]), s.u(p, 0, 1.55), .92)
    p = g(10); s.solid += hang(p, S.shelf(1.70, [(-.72, S.plates(6)), (-.55, S.plates(4)), (-.38, S.jar(.040, .10, fill='woodPale')), (-.27, S.jar(.040, .075, fill='red')), (-.02, S.lantern(.9)), (.24, S.bottle('leafDark', .19, .026)), (.33, S.bottle('crisp', .17, .026)), (.42, S.bottle('red', .15, .024)), (.62, S.basket(.24, .13, .11))], .16), s.u(p, 2.62, 0), .98)
    s.solid += hang(p, S.rail(1.30, [(-.52, S.tool('ladle')), (-.34, S.tool('whisk', .24)), (.40, S.tool('turner', .24)), (.56, S.tool('ladle', .22))]), s.u(p, 2.62, 0), .84)
    p = g(12); s.solid += hang(p, S.framed(.36, .46) + move(S.chalk_pizza(.095, .0095), t=(0, .06, 0)) + [S.line('chalk', [(-.09, -.11), (.09, -.11)], .012, .0095, .2), S.line('chalk', [(-.06, -.16), (.06, -.16)], .012, .0095, .4)], p.L / 2, .86, .013)
    s.solid += hang(p, S.clock(.120), p.L / 2, 1.30, .013)
    p = g(0)
    for x, h, k, w_, h_ in ((9.15, 1.10, 1, .22, .28), (9.15, .76, 0, .24, .20), (7.28, .98, 2, .20, .20)):
        s.solid += hang(p, S.picture(w_, h_, k), s.u(p, x, z0), h)
    p = g(2); s.solid += hang(p, S.picture(.30, .36, 3), s.u(p, R, 3.30), 1.02) + hang(p, S.picture(.22, .22, 2), s.u(p, R, 3.30) - .30, 1.10) + hang(p, S.picture(.24, .28, 1), s.u(p, R, 3.30) + .34, 1.06)
    p = g(4); s.solid += hang(p, S.hood(1.40, .60, .36), s.u(p, 13, 6.0), 1.20)
    s.solid += hang(p, move(S.peel(.60, .100), t=(-.09, .56, .004)) + move(S.peel(.52, .085), t=(.10, .58, .004)), s.u(p, 13, 7.55), .30)
    p = g(3); s.solid += hang(p, S.rail(.50, [(-.16, S.tool('turner', .24)), (.02, S.tool('ladle', .24)), (.18, S.tool('whisk', .22))]), p.L / 2 + .02, 1.16)
    for (x, z), (x2, z2) in (((4.66, .34), (7.90, .34)), ((7.90, .34), (11.20, .34))):
        s.solid += S.garland((*s.xy(x, z), 1.56), (*s.xy(x2, z2), 1.56), 9, .14)
    for x, z in ((1.62, .80), (3.18, .80), (5.10, .78), (8.52, .78), (10.10, .78)):
        s.put(S.lamp_dome(1.26, .160), x, z)
    s.put(S.umbrella_stand(), 5.18, .44); s.put(S.flower_stand(.80, 1), 7.42, .50)

    crossing(s, D)
    s.tiled(['kkkkddddddddd', 'kkkkddddddddd', 'kkkkddddddddd', 'kkkkddddddddd', ' dddddddddddd', '  ddddddkkkkk', '  dddddkkkkkk', '  dddddkkkkkk', '     kkkkkkk '])
    return s


def crossing(s, D):
    """two streets meet in front of the slanted window: the kerb runs round the corner with it, a zebra crossing, a delivery scooter, a side alley on the right"""
    z, F = -.009, s.H + 1.                                                      # F: where the pavement in front ends
    X = lambda c: (c - s.W / 2) * T
    s.out.append(ground(s, 'paveDeep', [(-2.28, -8), (-2.28, D - 1.0), (-2.03, D - .4), (F - 1.90 - D, F - .15), (F - 1.30 - D, F + .10), (20, F + .10), (20, -8)], z - .006))
    s.out.append(ground(s, 'grass', [(-2.4, -3.0), (20, -3.0), (20, -8), (-2.4, -8)], z + .004, mix=.3))
    k0 = D + 1.75                                                              # the kerb: z = x + k0
    kerb = [(-2.3, -8), (-2.3, k0 - 2.75), (-2.05, k0 - 2.15), (F + .05 - k0 - .20, F - .15), (F + .05 - k0 + .40, F + .10), (20, F + .10)]
    q = [s.xy(*c) for c in kerb]
    edges = []
    for c, d in zip(q, q[1:]):                                                 # the pavement ends at the kerb: its stones are cut along it
        t = S.unit((d - c)[None])[0]; edges.append((t[1], -t[0], float(np.array([t[1], -t[0]]) @ c) + .02))
    s.out += paving(s, X(-2.6), X(19.5), -(s.H / 2 + 1.4) * T, (s.H / 2 + 3.4) * T, z, skip=lambda x, y: s.inside((x, y)) > .44, keep=edges)
    band_, (p, _) = strip(s, 'trimDeep', kerb, .13, z + .012, off=-.115)
    s.out.append(band_)
    n = S.unit(np.gradient(p, axis=0)); n = np.stack([n[:, 1], -n[:, 0]], 1)
    s.out.append(skin('trimDeep', [np.c_[p, np.full(len(p), -.075)], np.c_[p, np.full(len(p), z + .012)]], [np.c_[n, n[:, 0] * 0 + .2]] * 2, .5, False))
    s.out.append(ground(s, 'road', [(-12, 17), (21, 17), (21, F), (F + .05 - k0 + .4, F), (F + .05 - k0 - .3, F - .28), (-2.05, k0 - 2.0), (-2.2, k0 - 2.8), (-2.2, -8), (-12, -8)], -.075))
    o0, along, away = s.xy(-1.55, k0 - 1.55), np.array([1, -1]) / math.sqrt(2), np.array([-1, -1]) / math.sqrt(2)
    for i in range(6):                                                         # a zebra crossing, square to the kerb
        o = o0 + away * (.42 + .56 * i)
        s.out.append(S.quad('line', [(*(o + along * a_ + away * b_), -.073) for a_, b_ in ((-.62, -.14), (.62, -.14), (.62, .14), (-.62, .14))], (0, 0, 1), .0))
    for x, zz, w, d in ((-.2, -2.35, 3.6, 1.5), (8.2, -2.35, 8.4, 1.5), (17.6, 2.0, 2.0, 7.5)):
        s.out += lawn(s, x, zz, w, d, z + .012)
    s.put(S.hedge(2.0, .34, .36, seed=2), .1, -1.75, z, to='out'); s.put(S.hedge(5.6, .34, .38, seed=3), 9.1, -1.75, z, to='out'); s.put(S.hedge(5.0, .34, .42, seed=7), 16.1, 1.6, z, 90, 'out')
    for x, zz, h, r, q in ((-1.45, -.35, 1.35, .46, 1), (4.7, -2.5, 1.3, .48, 4), (12.4, -2.1, 1.45, .54, 3), (17.6, 5.0, 1.4, .52, 5)):
        s.put(S.tree(h, r, q), x, zz, z, to='out')
    O = rect(.62, .62, .06, Q(4, 1), at=s.xy(-1.45, -.35)); s.out += [solid('trimDeep', O, [(0, z, 1, 0), (0, z + .030, 1, .4), (.05, z + .030, 0, 1)], .3), cap('grass', np.c_[O(.05)[0], np.full(len(O(0)[0]), z + .026)], mix=.4)]
    # under the windows
    put_all(s, S.planter(1.30, .30, .24, slot='brick', seed=5), [(8.12, -.62), (10.18, -.62)], z, 'out')
    q = .28 / T / math.sqrt(2) + .19
    for c, sd in ((1.44, 6), (2.36, 9)):
        s.put(S.planter(.80, .24, .16, slot='wood', seed=sd), c - q, c + D + q, z, -45, 'out')
    s.put(S.scooter('red'), .15, 9.10, -.075, -45, 'out')
    s.put(S.street_lamp(1.45), -1.35, 4.60, z, to='out'); s.put(S.easel(), 4.30, 9.84, z, 10, 'out')
    s.put(S.bicycle('cloth'), 14.02, 6.05, z, 82, 'out')
    s.put(S.crate(), 13.85, 2.95, z, 80, 'out'); s.put(S.crate(fill='red'), 14.05, 2.32, z, 100, 'out'); s.put(S.barrel(.155, .36), 14.0, 1.62, z, 0, 'out'); s.put(S.bench(1.05), 14.9, 7.6, z, 78, 'out')


# ------------------------------------------------------------------ 4-3
def shop_4_3():
    """a hut on the beach, L-shaped: a long narrow kitchen on the left, the guests on the right in front of a bow window as long as the wall, the door on the side"""
    rows = ['#1=2T3=######', 'C.....,,,,ht#', 'C.....,h,,,t#', 'O....=,t,,,t#', 'O....W,h,,ht#', '=....=,,,,,t#', '=....=,th,,,#', '##=D==,,,,,,E', '######L==####']
    X, z0, F = 12.866, .134, 8.32
    y0, y1 = .62, 5.70                                                         # the bow window: from here to there, .95 cells deep
    c = (y1 - y0) / 2; f = 2 * math.atan(.95 / c)
    pts = [(X, 8.1, 0), (X, F, 0), (9.95, F, 0), (9.24, 9.03, 0), (6.28, 9.03, 0), (5.28, 8.03, 0), (1.97, 8.03, 0), (1.97, 7.03, 0), (-.03, 7.03, 0), (-.03, .93, 0), (.93, -.03, 0), (7.02, -.03, 0), (7.02, z0, 0), (11.62, z0, 0), (12.0, y0, 0),
           (12.0 + c * math.tan(f), (y0 + y1) / 2, c / math.sin(f) * .99999), (12.0, y1, 0), (X, y1, 0), (X, 6.9, 0)]
    s = Shop('4-3', 'corner-pizza', rows, pts, lambda x, z: np.full(np.shape(z), HIGH), dict(front='door_pizza', cell=[12, 7], yaw=-90), dict(plates=[[3, 7]], wash=[5, 4], washed=[5, 5]),
             dict(wall='#f6efe1', wallDeep='#d8cdb6', wain='#cfe2dc', wainB='#c0d7d0', wainDeep='#93b3aa', trim='#fdf8ec', trimDeep='#ddd1b8', reveal='#efe6d3', cap='#a5c4b8', capDeep='#7f9f93', tile='#dfeae2', tileB='#cbdcd2', grout='#b3c6bb', cab='#a9c3b6', cabDeep='#7f9d8f',
                  cabDoor='#b7cfc3', top='#d9c09c', topDeep='#ad9069', wood='#c3a076', woodDark='#92724f', woodPale='#e0c79c', lamp='#d9b57e', lampDeep='#a98249', cloth='#d98d76', kick='#6a5d50', red='#d0705a', petalC='#dc7f66',
                  pave='#cdab7e', paveB='#bf9b6d', paveDeep='#a58459', road='#ebe1cb', roadDeep='#d0c0a0', line='#dccfb2', water='#93cdd2', waterDeep='#5fa9b8', foam='#f2f8f2', grass='#c8c58c', grassDeep='#a9ab70'))
    g = lambda i: s.seg[(i, 'line')]
    bow = s.seg[(15, 'arc')]

    # walls
    boards = dict(low=('lap', .46), rail='trim', base='trimDeep')
    s.wall(g(0), **boards)
    for i in range(1, 8):
        s.wall(g(i), None, base=False, outer='wain', tall=LOW)
    kit = dict(low=None, tile=('tile', .50, 1.25), base=False)
    p = g(8); s.wall(p, holes=[W(s, p, 0, 6.10, 1.06, .60, 1.44, .0, (3, 2), 'trim'), W(s, p, 0, 1.62, .84, .60, 1.44, .0, (2, 2), 'trim')], **kit)
    p = g(9); s.wall(p, holes=[Hole(p.L / 2, .34, .90, 1.24, .17, glass=False)], **kit)
    s.solid += hang(p, S.porthole(.165), p.L / 2, 1.07); s.glass += hang(p, [S.dot('glass', (0, 0), .164, -.045, Q(28, 12))], p.L / 2, 1.07)
    p = g(10); s.wall(p, holes=[W(s, p, 5.05, 0, 1.00, .66, 1.36, .0, (3, 1), 'trim')], **kit)
    s.wall(g(11), None, base=False)
    p = g(12); s.wall(p, holes=[W(s, p, 8.45, z0, 1.10, .62, 1.40, .0, (3, 2), 'trim')], **boards)
    s.wall(g(13), **boards)
    n, m = 7, .10; w = (bow.L - 2 * m) / n                                      # m: the deep frame of the first and last light must not come through the wall next to it
    lights = [Hole(m + w * (i + .5), w - .11, .40, 1.66, .10, (1, 2), 'trim', sill=False) for i in range(n)]
    s.wall(bow, None, holes=lights, base=False)
    s.wall(g(16), **boards); s.wall(g(17), **boards)
    s.lintel(1.24)
    for p, h in ((bow, lights[1]), (bow, lights[3]), (bow, lights[5])):
        s.sun(p, h, (.55, .10))
    s.band([g(8), g(9), g(10), g(12), g(13)], 1.72, 'trim')
    for x, z, w_ in ((X + .080 / T, F + .088, .20), (-.03 - .080 / T, 7.03 + .088, .20)):
        s.put(S.pillar(HIGH + .06, w_, 'woodPale', foot=False), x, z)
    s.put(S.rope_post(HIGH - .06), 11.98, y0 - .14); s.put(S.rope_post(HIGH - .06), 7.12, .30)
    for i in range(1, 8):                                                      # boards on the outside of the low walls
        q = K.other_side([g(i)])[0]; s.solid += K.shiplap(q, q.steps(9), .0, LOW - .012, 3, 'wainB')
        if i in (2, 3, 5):                                                     # a corner board where two walls meet
            (x, y), e = q.at(np.array([0.]))[0], q.dirs(np.array([0.]))[0][0]
            s.solid += move(slab('wainB', rect(.060, .060, .008, 1), 0, LOW - .012, .002, mix=.2, top=False), turn(math.atan2(e[1], e[0]) - math.radians(0 if i == 5 else 22.5)), (x, y, 0))

    # the ledge of the bow window: low, wide, with finds from the beach on it
    u = bow.steps(.3); q = bow.at(u, 0.)
    s.solid += ledge(s, q, .32)
    for t, parts, h in ((.14, S.lantern(1.2), 0), (.27, S.shell(.075), 0), (.36, S.starfish(.080, 'petalC'), 0), (.50, S.float_ball(.070), 0), (.60, S.shell(.060, 'petalA'), 0), (.72, S.coil(.085, 2, .014), 0), (.86, S.float_ball(.055, 'red'), 0)):
        x, y = bow.at(np.array(bow.L * t), .165); s.solid += move(parts, turn(t * 9), (x, y, .32))

    # counters
    s.counter([(1.0, -.025, 0), (1.0, 1.0, .05), (4.0, 1.0, .05), (4.0, -.025, 0)], doors=[(x + .5, 1.0 - .034 / T, 0, .62) for x in (1, 2, 3)], joints=[((1.03, .34), (3.97, .34)), ((1.03, .67), (3.97, .67))])
    s.counter([(5.0, -.025, 0), (5.0, 1.0, .05), (7.0, 1.0, .14), (7.0, -.025, 0)], doors=[(x + .5, 1.0 - .034 / T, 0, .62) for x in (5, 6)], joints=[((5.03, .34), (6.97, .34)), ((5.03, .67), (6.97, .67))])
    s.counter([(-.025, 1.0, 0), (1.0, 1.0, .05), (1.0, 3.0, 0), (-.025, 3.0, 0)], doors=[(1.0 - .034 / T, z + .5, 90, .62) for z in (1, 2)], joints=[((.34, 1.03), (.34, 2.97)), ((.67, 1.03), (.67, 2.97))])
    s.counter([(-.025, 5.0, 0), (1.0, 5.0, 0), (1.0, 7.0, .10), (.0, 7.025, 0), (-.025, 7.025, 0)], doors=[(1.0 - .034 / T, z + .5, 90, .62) for z in (5, 6)], joints=[((.34, 5.03), (.34, 6.97)), ((.67, 5.03), (.67, 6.97)), ((.03, 6.1), (.34, 6.1)), ((.34, 5.7), (.67, 5.7))])
    for z in (3, 4):
        s.put(S.hearth(), .5, z + .5, 0, -90)
    s.counter([(5.03, 3.03, .20), (5.97, 3.03, .20), (5.97, 4.0, .02), (5.03, 4.0, .02)], doors=[(5.97 - .034 / T, 3.52, 90, .56), (5.03 + .034 / T, 3.52, -90, .56)])
    s.counter([(5.0, 5.0, .02), (6.0, 5.0, .02), (6.0, 8.0, WAIST), (8.97, 8.0, .16), (8.97, 9.02, 0), (6.29, 9.02, 0), (5.29, 8.02, 0), (2.0, 8.02, 0), (2.0, 7.0, .10), (5.0, 7.0, .30)],
              doors=[(6.0 - .034 / T, z + .46, 90, .60) for z in (5, 6)] + [(7.5, 8.0 + .034 / T, 180, .5)], joints=[((2.03, 7.50), (5.10, 7.50)), ((5.50, 5.04), (5.50, 7.10)), ((5.46, 7.44), (6.62, 8.60)), ((7.02, 8.50), (8.94, 8.50)), ((3.98, 7.03), (3.98, 7.50)), ((3.02, 7.50), (3.02, 7.99)), ((5.50, 6.2), (5.97, 6.2))])
    s.put(S.ice_tub(), 6.5, 8.54)
    s.step([(9.0, 8.0, 0), (X, 8.0, 0), (X, F, 0), (9.95, F, 0), (9.24, 9.03, 0), (9.0, 9.03, 0)], .06, 'wainDeep', 'wainB')                    # mint, not wood: nobody may take it for a counter

    # on the walls
    p = g(8); s.solid += hang(p, S.rail(.90, [(-.34, S.tool('ladle')), (-.17, S.tool('whisk', .26)), (.0, S.tool('turner', .25)), (.17, S.tool('ladle', .22)), (.34, S.tool('whisk'))]), s.u(p, 0, 3.80), 1.12)
    p = g(10); s.solid += hang(p, S.shelf(1.50, [(-.62, S.jar(.042, .09, fill='red')), (-.50, S.jar(.042, .075, fill='gold')), (-.38, S.jar(.040, .095, fill='leafB')), (-.16, S.plates(7)), (.02, S.bowls(3)), (.22, S.float_ball(.050)), (.36, S.bottle('leafDark', .18, .026)), (.45, S.bottle('crisp', .16, .026)), (.62, S.basket(.20, .13, .11))], .16), s.u(p, 2.60, 0), .92)
    p = g(12); s.solid += hang(p, move(S.surfboard(1.42, .34, 'trim', 'red'), sdf.rot((0, 0, 1), .05)), s.u(p, 10.02, z0), .012, .045) + hang(p, move(S.surfboard(1.26, .32, 'gold', 'trim'), sdf.rot((0, 0, 1), -.06)), s.u(p, 10.72, z0), .012, .050)
    s.solid += hang(p, S.fish_net(1.0, .40), s.u(p, 8.45, z0), 1.70, .012)
    p = g(16); s.solid += hang(p, S.life_ring(.135, .036), p.L / 2 + .02, 1.02)
    s.solid += S.pennants((*s.xy(7.16, .36), 1.42), (*s.xy(11.66, .36), 1.42), 16, .13, .095, ('trim', 'red', 'gold', 'wain'), k=.105)
    for x, z in ((1.75, .80), (3.55, .80), (5.40, .80), (7.70, .82), (9.60, .82)):
        s.put(S.lamp_woven(1.20, .180), x, z)
    s.put(S.pot_plant('spike', 1.2, 2), 9.42, 8.44, .06)

    beach(s, X)
    s.tiled(['kkkkkkdddddd ', 'kkkkkkdddddd ', 'kkkkkkdddddd ', 'kkkkkkdddddd ', 'kkkkkkdddddd ', 'kkkkkkdddddd ', 'kkkkkkddddddd', '  kkkkddddddd', '      ddd    '])
    return s


def ledge(s, q, h):
    """a deep window sill: straight towards the room, round towards the window"""
    p = np.vstack([[s.xy(12.0, s.H / 2 - q[0][1] / T)], q, [s.xy(12.0, s.H / 2 - q[-1][1] / T)]])
    a, b = p[0], p[-1]
    y0, y1 = b[1], a[1]
    x = a[0]
    out = [K.lid('trim', p, h, .05), S.quad('trimDeep', [(x, y0, 0), (x, y1, 0), (x, y1, h - .03), (x, y0, h - .03)], (-1, 0, 0), np.array([.6, .6, .15, .15]))]
    out.append(skin('woodPale', [np.array([(x + d, y, z) for y in (y0, y1)]) for d, z in ((0, h - .034), (-.022, h - .034), (-.026, h - .006), (-.018, h + .004), (.030, h + .004), (.034, h))], [[(-a_, 0, b_)] * 2 for a_, b_ in ((.2, -1), (.8, -.5), (1, .3), (.2, 1), (-.2, 1), (-1, .3))], .1, False))
    return out


def beach(s, X):
    """sand all round, the sea on the right, a rowing boat pulled up in the corner of the L, a boardwalk to the door"""
    z = -.012
    rng = np.random.default_rng(8)
    wx, wy = s.W / 2 * T, s.H / 2 * T
    ys = np.linspace(-7.8, 8.6, Q(49, 29))                                       # sand and water share these rows, so they meet without a gap
    shore = lambda y: 5.52 + .16 * np.sin(y * .95 + .4) + .07 * np.sin(y * 2.1) + 1.05 * smoothstep(-.4, -1.9, y) + .45 * smoothstep(1.6, 4.5, y)
    near = lambda v: np.clip(1 - np.hypot(np.maximum(np.abs(v[:, 0]) - wx, 0), np.maximum(np.abs(v[:, 1]) - wy, 0)) / 1.3, 0, 1)
    ridge = lambda v: .5 + .5 * np.sin(v[:, 0] * 1.3 + 1.1 * np.sin(v[:, 1] * .7) + v[:, 1] * 1.7)
    wet = lambda v: smoothstep(-.75, .05, v[:, 0] - shore(v[:, 1]))
    # sand: a grid that ends on the waterline
    G = []
    for y in ys:
        e = shore(np.array([y]))[0] + .06
        G.append([(x, y, z) for x in np.r_[np.linspace(-12.5, e - 1.0, Q(25, 9)), e - .62, e - .30, e - .12, e]])
    s.out.append(skin('road', np.array(G), np.tile(V(0, 0, 1), (len(ys), Q(29, 13), 1)), lambda v: np.clip(.22 * ridge(v) + .30 * near(v) + .75 * wet(v), 0, 1), False))
    ln = lambda d, h: np.stack([shore(ys) + d, ys, np.full(len(ys), h)], 1)
    up = np.tile(V(0, 0, 1), (2, len(ys), 1))
    s.out.append(skin('water', [ln(0, z - .004), ln(.55, z - .004)], up, np.repeat([.05, .35], len(ys)), False))
    s.out.append(skin('water', [ln(.55, z - .004), ln(7, z - .004)], up, np.repeat([.35, 1.], len(ys)), False))
    for d, w, m in ((.0, .085, 0), (.42, .045, .35), (.95, .035, .55)):
        k = w * (1 + .35 * np.sin(ys * 3.1 + d * 5))
        s.out.append(skin('foam', [np.stack([shore(ys + d * .5) + d - k, ys, np.full(len(ys), z + .003)], 1), np.stack([shore(ys + d * .5) + d + k, ys, np.full(len(ys), z + .003)], 1)], up, m, False))
    B = lambda parts, x, zz, yaw=0, h=z: s.put(parts, x, zz, h, yaw, 'out')
    # boardwalk: from the door along the front
    def planks(x0, x1, z0_, z1_, along, seed):
        r = np.random.default_rng(seed); L = (x1 - x0) if along == 'x' else (z1_ - z0_); n = int(round(L * T / .145))
        for i in range(n):
            a_, b_ = i / n, (i + 1) / n; j = r.uniform(-.05, .05, 2)
            q = [(x0 + (x1 - x0) * a_, z0_ + j[0]), (x0 + (x1 - x0) * b_, z0_ + j[0]), (x0 + (x1 - x0) * b_, z1_ + j[1]), (x0 + (x1 - x0) * a_, z1_ + j[1])] if along == 'x' else [(x0 + j[0], z0_ + (z1_ - z0_) * a_), (x1 + j[1], z0_ + (z1_ - z0_) * a_), (x1 + j[1], z0_ + (z1_ - z0_) * b_), (x0 + j[0], z0_ + (z1_ - z0_) * b_)]
            c_ = np.array([s.xy(*k) for k in q]); m_ = c_.mean(0); c_ = m_ + (c_ - m_) * (1 - np.array([.010, .010]) / np.ptp(c_, axis=0))
            s.out.append(S.quad(('pave', 'paveB')[int(r.integers(0, 2))], [(*k, .004) for k in c_], (0, 0, 1), r.uniform(0, .45)))
        c_ = np.array([s.xy(*k) for k in ((x0, z0_), (x1, z0_), (x1, z1_), (x0, z1_))]); s.out.append(S.quad('paveDeep', [(*k, -.004) for k in c_], (0, 0, 1), .5))
    planks(13.10, 14.42, 6.78, 9.52, 'z', 1); planks(9.1, 14.42, 9.52, 10.50, 'x', 2)
    put_all(s, S.bollard(.20), [(14.62, 6.9), (14.62, 8.2)], z, 'out')
    B(S.boat(1.55, 'red'), -.05, 8.62, 24, z + .012); B(S.coil(.12, 3, .018), 1.55, 9.55)
    B(S.crab_trap(.30), -1.75, 7.05, 18); B(S.float_ball(.070, 'gold'), -1.42, 7.52); B(S.gull(), 3.05, 8.95, 200); B(S.gull(), 3.62, 9.18, 150)
    B(S.parasol(1.25, .60, ('trim', 'red')), -1.72, 2.15); B(S.deck_chair('red'), -1.05, 2.95, -18); B(S.towel(.48, .95), -2.15, 3.35, 12); B(S.bucket('red'), -1.55, 4.35)
    B(S.castle(1.0), 4.75, 9.72, 0); B(S.bucket('gold'), 5.45, 9.86); B(S.starfish(.10), 6.55, 9.70, 20); B(S.shell(.065, 'petalA'), 7.3, 9.92, 40); B(S.shell(.050), 2.3, 9.95, 110)
    B(S.boat(1.35, 'gold', True), 17.4, .7, 80, z - .02); B(S.buoy('red', 1.15), 16.6, 3.6); B(S.buoy('gold', 1.1), 17.3, 6.3); B(S.rock(.42, 7), 16.4, -2.2); B(S.rock(.27, 9), 15.7, -1.9)
    for x, zz, h, q in ((-1.35, -.55, 1.75, 1), (13.9, -.9, 1.65, 2), (4.0, -2.4, 1.6, 3)):
        B(S.palm(h, q), x, zz, 200 if x < 0 else -20); B([S.blob('road', (0, 0, 0), (.42, .34, .085), Q(18, 9), Q(6, 3), low=.0, mix=.30)], x, zz)
    for i in range(Q(16, 11)):                                                 # tufts of beach grass, along the back
        x, zz = (-2.6, 1.0, 1.9, 5.6, 7.1, 8.2, 9.3, 10.8, -2.4, 12.3, 2.9, -.4, 6.3, 11.6, -1.9, 3.4)[i], (-1.6, -1.35, -2.1, -1.5, -2.2, -1.45, -1.9, -1.4, .6, -2.2, -1.5, -2.3, -2.6, -2.7, 5.2, -2.9)[i]
        B(S.tuft(7, .16, .22, ('leafB', 'leaf')[i % 2], i * 2.1, .16), x, zz)
    for i in range(Q(22, 12)):                                                 # ripples in the sand
        x, y = rng.uniform(-8.6, 4.6), rng.uniform(-4.0, 6.6)
        if s.inside((x, y)) > -.55 or (y < -2.4 and x > 1.7):
            continue
        L, t = rng.uniform(.25, .60), np.linspace(-1, 1, Q(9, 4))
        s.out.append(skin('line', [np.stack([x + t * L / 2, y + .05 * np.sin(t * 2 + i) + k * .012 * (1 - t * t), t * 0 + z + .003], 1) for k in (-1, 1)], np.tile(V(0, 0, 1), (2, len(t), 1)), .0, False))


# ------------------------------------------------------------------ 5-2
def shop_5_2():
    """garden pavilion: an octagon, its four slanted sides all glass, a lawn outside. The kitchen is a half ring on the right, the buffet between the two a row of three round tops, like a cloud, and an island in the middle of the kitchen"""
    rows = ['####E#D2=1###', '###,,,....3##', '#hth,,,....C#', '#,,,,h,a.=..F', '#,th,t,b.=..F', 'L,h,,h,c....Y', '#,,,,,,W....=', '########=T==#']
    a, b, z0, X = 4.5 - .600, 4.5 + .600, .134, .70
    pts = [(b, z0, 0), (5.94, z0, 0), (5.94, -.03, 0), (10.17, -.03, 0), (13.03, 2.83, 0), (13.03, 7.01, 0), (12.01, 8.03, 0), (7.97, 8.03, 0), (7.97, 7.04, 0), (3.40, 7.04, 0), (.98, 7.04, 0), (-.03, 6.03, 0), (-.03, 4.97, 0), (X, 4.97, 0), (X, 1.86, 0), (X + 1.726, z0, 0), (a, z0, 0)]
    s = Shop('5-2', 'bay-buffet', rows, pts, lambda x, z: np.full(np.shape(z), HIGH), dict(front='door_bay', cell=[4, 0]), dict(plates=[[6, 0]], wash=[7, 6], washed=[8, 7]),
             dict(wall='#f3f1e6', wallDeep='#d3d4c2', wain='#b4c6a3', wainB='#bfd0ae', wainDeep='#8ca37d', trim='#fbf8ee', trimDeep='#dcd8c6', reveal='#ecebdd', cap='#f1ecdc', capDeep='#c6c0ab', tile='#f4f1e4', tileB='#e3e3d2', grout='#c6c9b6', cab='#a8bd97', cabDeep='#7d9670', cabDoor='#b6c9a5',
                  top='#d3b48a', topDeep='#a98a61', wood='#c4a67e', woodDark='#967a58', woodPale='#dcc49d', lamp='#dcc08a', lampDeep='#a98c55', cloth='#e3a98c', kick='#5a5f52', grass='#a5c07e', grassDeep='#86a463', pave='#d8d2c0', paveB='#cbc5b2', paveDeep='#a9a592', leaf='#7ea568', leafDark='#547c4a', leafB='#97b777',
                  petalA='#f0b49a', petalB='#fbf0cf', petalC='#dd7f6e', red='#cf6a58', pot='#cf9a7a', potDeep='#a06f53', water='#9fcfd6', waterDeep='#74acba'))
    g = lambda i: s.seg[(i, 'line')]

    # walls
    low = dict(low=('board', .36), rail='trim', base='trimDeep')

    def lights(p, n, z0=.44, z1=1.66, k=.10, rise=.0, u0=0.0, u1=None):
        u1 = p.L if u1 is None else u1
        w = (u1 - u0) / n
        return [Hole(u0 + w * (i + .5), w - k, z0, z1, rise, (1, 3), 'trim', sill=False) for i in range(n)]
    s.wall(g(0), **low); s.wall(g(1), None, base=False)
    tiled = dict(low=None, tile=('tile', .50, 1.10), base=False)
    p = g(2); s.wall(p, holes=[W(s, p, 7.0, 0, .92, .62, 1.36, .30, (2, 2), 'trim'), W(s, p, 8.95, 0, .92, .62, 1.36, .30, (2, 2), 'trim')], **tiled)
    p = g(3); br = lights(p, 5, .56); s.wall(p, None, holes=br, base=False)
    p = g(4); s.wall(p, holes=lights(p, 5, .62, 1.52, .16), **tiled)
    for i in (5, 9, 10):
        s.wall(g(i), None, base=False, outer='wain', tall=.20)
    for i in (6, 7, 8):
        s.wall(g(i), None, base=False, outer='wain', tall=LOW)
    s.wall(g(11), **tiled); s.wall(g(12), **tiled)
    p = g(13); lf = lights(p, 4); s.wall(p, None, holes=lf, base='trimDeep')
    p = g(14); bl = lights(p, 3); s.wall(p, None, holes=bl, base=False)
    s.wall(g(15), **low)
    s.lintel(1.24)
    s.screen(g(5), .238, .60, 2, 'trim'); s.screen(g(9), .238, .54, 3, 'trim'); s.screen(g(10), .238, .54, 2, 'trim')
    for p, h in ((g(13), lf[0]), (g(13), lf[2]), (g(14), bl[1]), (g(3), br[3])):
        s.sun(p, h, (.70, .22))
    band = Q([(0, 0, 0, -1), (.018, 0, 1, -.4), (.022, .040, 1, 0), (.014, .060, .4, 1), (0, .060, 0, 1)], [(0, 0, 0, -1), (.020, 0, 1, -.3), (.018, .060, 1, .3), (0, .060, 0, 1)])
    s.band([g(i) for i in (2, 3, 4, 13, 14, 15)], 1.76, 'trim', band)
    for i in (5, 6, 7, 8, 9, 10):                                              # upright boards on the outside of the low walls
        s.clad([g(i)], .0, (.20 if i in (5, 9, 10) else LOW) - .012, 'board', 3, 'wainDeep')
    q = .080 / T
    for x, z, yaw in ((13.03 + q, 7.01 + .04, 0), (3.40, 7.04 + q, 0)):       # the last high posts on both sides
        s.put(S.pillar(HIGH + .06 if x > 9 else .555, .20 if x > 9 else .16, 'trim', foot=False), x, z, 0, yaw)
    s.put(S.pillar(HIGH + .06, .20, 'trim', foot=False), -.03 - q, 6.03 + .088)
    s.put(S.pillar(.64, .16, 'trim', foot=False), 12.01 + .02, 8.03 + q * .7); s.put(S.pillar(.555, .16, 'trim', foot=False), .98 - .02, 7.04 + q * .8)

    # counters: the half ring
    s.counter([(6.0, -.025, 0), (6.0, 1.0, .05), (10.0, 1.0, WAIST), (10.0, 2.0, OUT), (11.0, 2.0, WAIST), (11.0, 3.0, OUT), (13.02, 3.0, 0), (13.02, 2.835, 0), (10.168, -.022, 0)],
              doors=[(x + .5, 1.0 - .034 / T, 0, .62) for x in (6, 7, 8)], joints=[((6.03, .34), (10.50, .34)), ((6.03, .67), (9.9, .67)), ((10.32, .67), (12.62, 2.97)), ((10.0, .80), (12.17, 2.97))])
    s.counter([(13.02, 5.0, 0), (12.0, 5.0, .05), (12.0, 7.0, .22), (10.0, 7.0, .12), (10.0, 8.022, 0), (12.005, 8.022, 0), (13.02, 7.005, 0)],
              doors=[(12.0 + .034 / T, 5.5, -90, .62), (12.0 + .034 / T, 6.4, -90, .56), (10.5, 7.0 + .034 / T, 180, .62), (11.4, 7.0 + .034 / T, 180, .56)], joints=[((12.5, 5.03), (12.5, 7.02)), ((10.03, 7.5), (12.02, 7.5)), ((12.06, 7.06), (12.27, 7.27))])
    s.solid += S.corner([s.xy(13.02, 7.03), s.xy(12.03, 8.022), s.xy(12.03, 7.52), s.xy(12.52, 7.03)], 'cab', .62, 'trim')       # the corner behind it belongs to nobody: higher and white, not a counter
    for x, z, sl in ((12.74, 7.19, 'red'), (12.47, 7.44, 'lamp'), (12.20, 7.72, 'leaf')):
        s.put(S.jar(.036, .078, fill=sl), x, z, .62)
    # the island, a long octagon like the house
    s.counter([(9.0, 3.27, .08), (9.27, 3.0, .08), (9.73, 3.0, .08), (10.0, 3.27, .08), (10.0, 4.73, .08), (9.73, 5.0, .08), (9.27, 5.0, .08), (9.0, 4.73, .08)],
              doors=[(9.5, 5.0 - .034 / T, 0, .28)], joints=[((9.34, 3.03), (9.34, 4.97)), ((9.66, 3.03), (9.66, 4.97))])
    s.counter([(8.0, 7.0, .12), (9.0, 7.0, .06), (9.0, 8.022, 0), (8.0, 8.022, 0)], doors=[(8.5, 7.0 + .034 / T, 180, .62)], joints=[((8.03, 7.34), (8.97, 7.34)), ((8.03, 7.68), (8.97, 7.68))])
    s.put(S.dredge(), 12.5, 5.5)
    s.counter([(-.025, 5.0, 0), (1.0, 5.0, .08), (1.0, 6.0, .08), (-.025, 6.022, 0)], doors=[(1.0 - .034 / T, 5.5, 90, .62)])
    s.put(S.soda(), .5, 5.5, 0, 90)
    # the cloud
    O = s.counter(None, O=cloud([s.xy(7.5, z) for z in (3.5, 4.5, 5.5)], .485 * T, .075), body='cabDeep', top='tile')
    s.solid += K.slats(O, .066, TOP - .062, .036, .115)
    s.solid.append(solid('top', O, [(-.004, TOP - .058, 1, 0), (-.006, TOP - .030, 1, 0), (.004, TOP - .026, .2, 1)], .15))
    for z in (3.5, 4.5, 5.5):
        s.put(S.pan(.44, .34), 7.5, z, TOP)

    # a window seat in the back corner, a step behind the front corner
    H = .28
    seat = [(X, 1.86, 0), (X + 1.726, z0, 0), (3.0, z0, 0), (3.0, 1.0, .10), (2.62, 1.30, .3), (2.30, 1.97, .3), (X, 1.97, 0)]
    s.step(seat, H, 'wain', 'woodPale')
    p = g(14)
    s.solid += S.cushion(p, .10, p.L / 2 - .02, H, .035, .40, slot='cloth', mix=.05) + S.cushion(p, p.L / 2 + .02, p.L - .10, H, .035, .40, slot='cloth', mix=.25)
    for u, sl in ((.34, 'trim'), (1.02, 'wain'), (1.52, 'trim')):
        s.solid += hang(p, S.lay(S.pillow(sl, .19)), u, H + .045, .090)
    s.step([(-.01, 6.04, 0), (1.0, 6.04, .08), (1.0, 7.03, 0)], .10, 'wainDeep', 'wainB'); s.put(S.pot_plant('ball', .95, 2, 'trim'), .68, 6.34, .10)
    s.step([(X, 1.98, 0), (1.0, 1.98, 0), (1.0, 4.98, .04), (X, 4.98, 0)], .10, 'wain', 'woodPale')

    # on the walls, lamps
    s.solid += S.garland((*s.xy(5.30, .32), 1.50), (*s.xy(9.90, .32), 1.50), 11, .15); s.solid += S.garland((*s.xy(X + .30, 1.92), 1.50), (*s.xy(3.62, .32), 1.50), 7, .12)
    for x, z in ((2.52, 1.02), (6.42, .80), (8.05, .80), (9.68, .92)):
        s.put(S.lamp_woven(1.20, .185), x, z)
    s.put(S.flower_stand(.78, 3), 5.42, .52)

    garden(s)
    s.tiled(['   dddkkkkk  ', '  ddddkkkkkk ', ' ddddddkkkkkk', ' ddddddkkkkkk', ' ddddddkkkkkk', 'dddddddkkkkkk', ' ddddddkkkkk ', '        kkk  '], dining_='floor_boards')
    return s


def cloud(c, r, w):
    """outline of a row of round tops that have grown together: circles around c (metres, one below the other), `w` = how round the hollows between them are"""
    c = np.asarray(c, float); d = np.linalg.norm(c[1] - c[0]) / 2
    q = math.acos(d / (r + w))                                                # where a small circle of radius w touches two big ones from outside
    side = []
    for i, (x, y) in enumerate(c):                                             # down the right side, seen from above
        a0, a1 = (math.pi / 2 if i == 0 else math.pi / 2 - q), (-math.pi / 2 if i == len(c) - 1 else -math.pi / 2 + q)
        a = np.linspace(a0, a1, Q(26, 10)); side += [(x + r * math.cos(b), y + r * math.sin(b), math.cos(b), math.sin(b)) for b in a[1 if i == 0 else 0:len(a) - (1 if i == len(c) - 1 else 0)]]
        if i < len(c) - 1:                                                    # the hollow
            m = np.array([x + math.sqrt((r + w) ** 2 - d * d), y - d]); b = np.linspace(math.pi / 2 + q, 3 * math.pi / 2 - q, Q(12, 5))
            b0 = math.atan2(*(np.array([x, y]) - m)[::-1]); b = np.linspace(b0, math.tau - b0, Q(12, 5)); side += [(m[0] + w * math.cos(e), m[1] + w * math.sin(e), -math.cos(e), -math.sin(e)) for e in b[1:-1]]
    R = np.array(side); x0 = c[0][0]
    top, low = np.array([[x0, c[0][1] + r, 0, 1]]), np.array([[x0, c[-1][1] - r, 0, -1]])
    L_ = R * [-1, 1, -1, 1] + [2 * x0, 0, 0, 0]
    p = np.vstack([top, L_, low, R[::-1]])                                     # anticlockwise: down the left side, up the right one
    return lambda i=0.0: (p[:, :2] - p[:, 2:] * i, p[:, 2:])


def garden(s):
    """a lawn with beds under the windows, a white fence, a path of stones to the door, croquet, a picnic, a bird bath"""
    z = -.009
    rng = np.random.default_rng(12)
    wx, wy = s.W / 2 * T, s.H / 2 * T
    gx, gy = np.linspace(-9.5, 9.5, Q(39, 20)), np.linspace(-6.8, 8.6, Q(31, 16))
    near = lambda v: np.clip(1 - np.hypot(np.maximum(np.abs(v[:, 0]) - wx, 0), np.maximum(np.abs(v[:, 1]) - wy, 0)) / 1.0, 0, 1)
    s.out.append(skin('grass', np.array([[(x, y, z) for x in gx] for y in gy]), np.tile(V(0, 0, 1), (len(gy), len(gx), 1)), lambda v: np.clip(.30 * near(v) + .10, 0, 1), False))
    for i in range(-14, 16, 2):                                                # mown in stripes, slanting like the glass
        q = [(i * .62 + 8.6, 8.6), (i * .62 + .62 + 8.6, 8.6), (i * .62 + .62 - 6.8, -6.8), (i * .62 - 6.8, -6.8)]
        s.out.append(S.quad('grass', [(np.clip(x, -30, 30), y, z + .002) for x, y in q], (0, 0, 1), .34))
    B = lambda parts, x, zz, yaw=0, h=z: s.put(parts, x, zz, h, yaw, 'out')
    # a paved edge round the house, following every corner
    ring = [(X_, z_) for X_, z_ in ((13.27, 2.73), (13.27, 7.11), (12.11, 8.27), (7.73, 8.27), (7.73, 7.28), (.88, 7.28), (-.13, 6.27), (-.27, 6.27), (-.27, 4.73), (.46, 4.73), (.46, 1.76), (2.33, -.11), (3.6, -.11))]
    s.out += slabs(s, ring, .36, z + .005, .42, 0.0, seed=2)
    for i, (x, zz) in enumerate(((4.5, -.62), (4.42, -1.42), (4.62, -2.2), (4.9, -3.0))):
        B(S.stepping(5 + i % 3, .22), x, zz, i * 40)
    # beds and hedges
    for x, zz, L, yaw, sd in ((14.35, 4.3, 1.9, 90, 1), (13.52, 8.52, 1.4, 45, 2), (-.55, 7.55, 1.3, -45, 3), (-.02, 3.2, 1.5, 90, 4), (.72, .02, 1.7, 45, 5), (12.62, .35, 2.3, -45, 6), (8.0, -.80, 2.6, 0, 7)):
        bed(s, x, zz, L, yaw, sd, z + .004)
    B(S.hedge(5.2, .36, .40, seed=4), 9.6, -2.35); B(S.hedge(2.6, .36, .40, seed=6), 1.2, -2.35)
    B(S.picket(2.2), -2.35, .9, 90); B(S.picket(2.2), -2.35, 4.2, 90); B(S.picket(3.2), 16.0, 1.4, -90); B(S.picket(2.4), 16.0, 6.0, -90)
    for x, zz, h, r, q in ((-1.35, -.95, 1.45, .56, 1), (15.0, -1.1, 1.5, .58, 3), (6.7, -2.9, 1.35, .50, 4), (17.4, 3.8, 1.4, .54, 5)):
        B(S.tree(h, r, q), x, zz)
    B(S.picnic(), 1.75, 8.70, 14); B(S.croquet(), 5.05, 8.45, 15); B(S.bird_bath(), -1.45, 2.55)
    B(S.parasol(1.25, .60, ('trim', 'cloth')), 15.05, 1.95); B(S.cafe_table(), 15.05, 1.95)
    for q in (200, 340):
        B(S.stool(), 15.05 + math.cos(math.radians(q)) * .80, 1.95 - math.sin(math.radians(q)) * .80)
    B(S.gull(), 3.25, 8.20, 200); B(S.gull(), 14.9, 8.55, 150)
    for i in range(Q(30, 16)):                                                 # daisies in the grass
        x, y = rng.uniform(-8.6, 8.8), rng.uniform(-4.2, 6.5)
        if s.inside((x, y)) > -.65:
            continue
        s.out += [S.dot(('petalB', 'petalB', 'petalA')[i % 3], (x + rng.uniform(-.12, .12), y + rng.uniform(-.12, .12)), .022, z + .012, 6, 0) for _ in range(3)]
