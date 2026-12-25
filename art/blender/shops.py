"""The shops: a floor plan per level, dressed with parts from shop_parts.py.

    python3 shops.py out/shops.glb      -> shops.glb + shops-lite.glb + shops.json        SHOPS=4-1 : only that one

Four nodes per shop, origin = middle of the level's map on the floor (the game's own origin), front = +Z in glTF:
    shop_<id>          walls, windows, pillars, lamps, counters, decoration: one mesh, one draw call
    shop_<id>_out      what lies outside: street or harbour
    shop_<id>_glass    window panes, draw see-through
    shop_<id>_shade    soft shadow on the floor along walls and counters, draw see-through (first number of COLOR_0 = how far it has faded, 0 = darkest)
COLOR_0 = (occlusion, palette slot / 63, blend), read like dining.glb: shops.json has `palette`, then `venues[<venue>]`, then `shops[<id>].palette` on top.
shops[<id>].door.yaw = which way the door looks (degrees, 0 = into the room from the back wall, -90 = from the right wall).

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
from shops_2 import shop_4_2, shop_4_3, shop_5_2
from shop_base import HIGH, LOW, Shop, footprint, ground, lawn, paving, slabs, strip, tiles_under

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


# ------------------------------------------------------------------ 4-1
def shop_4_1():
    """corner pizza shop: a street corner house. The front corner is cut off for a big window, the dining room is narrower than the kitchen,
    the brick chimney wall comes forward on the right. The guests are served over three islands, two slanted ones and a round one, with a way through between any two of them"""
    rows = ['######E######', '#,,,,,,,,,,,#', '#,hth,t,hth,#', '#,,,,,h,,,,,#', 'T.===.=.===.W', '1...........=', '=...........=', '2...........D', '#3=C=C=OO===#']
    a, b = 6.5 - .600, 6.5 + .600
    z0 = .134

    def top(x, z):
        return np.full(np.shape(z), HIGH)
    pts = [(b, z0, 0), (7.75, z0, 0), (8.22, .72, 0), (12.3, .72, 0), (12.3, 3.97, 0), (13.03, 3.97, 0), (13.03, 8.03, 0), (12.03, 9.03, 0), (.97, 9.03, 0), (-.03, 8.03, 0), (-.03, 3.97, 0), (.3, 3.97, 0), (.3, 1.55, 0), (1.55, z0, 0), (a, z0, 0)]
    s = Shop('4-1', 'corner-pizza', rows, pts, top, dict(front='door_pizza', cell=[6, 0]), dict(plates=[[12, 7]], wash=[12, 4], washed=[12, 5]))
    g = lambda i: s.seg[(i, 'line')]
    W = lambda p, x, z, w, z0=.52, z1=1.0, rise=.20, bars=(2, 2), **k: Hole(s.u(p, x, z), w, z0, z1, rise, bars, 'wood', **k)

    # walls, clockwise from the door
    s.wall(g(0)); s.wall(g(1))
    p = g(2)                                                                  # chimney wall
    n = Hole(s.u(p, 9.42, .72), .74, .20, .88, .37, glass=False)
    s.wall(p, None, tile=('brick', .0, 9.), holes=[n], base=False)
    s.solid += hang(p, S.niche(n) + S.logs(n) + S.arch_bricks(n), n.u) + hang(p, K.box('cap', n.w + .16, .040, .060, 0, n.z0 - .020, 0, .010, 1), n.u)
    s.solid += hang(p, S.menu_pizza(), s.u(p, 11.05, .72), .86, .013)
    tall = dict(z0=.52, z1=1.62, rise=.34, bars=(2, 3))
    p = g(3); s.wall(p, holes=[W(p, 12.3, 2.35, 1.10, **tall)], close=(1,))
    tiled = dict(low=None, tile=('tile', .50, 1.25), base=False)
    s.wall(g(4), **tiled)
    p = g(5); s.wall(p, holes=[W(p, 13, 6.45, .92, .74, 1.62, .30, (2, 2))], **tiled)
    for i in (6, 7, 8):
        s.wall(g(i), None, base=False, outer='wainB', tall=LOW)
    s.wall(g(9), **tiled); s.wall(g(10), **tiled)
    p = g(11); w1 = W(p, .3, 2.72, 1.12, **tall); s.wall(p, holes=[w1], close=(-1,)); s.sun(p, w1)
    p = g(12); w2 = Hole(p.L / 2, 1.02, style='wood', **{**tall, 'bars': (3, 3)}); s.wall(p, holes=[w2]); s.sun(p, w2)
    p = g(13); s.wall(p, holes=[W(p, x, 0, .80) for x in (2.34, 3.60, 4.86)])
    s.lintel(1.24)
    s.band([g(i) for i in (3, 4, 5, 9, 10, 11, 12)], 1.80)
    for x, z, w in ((-.030 - .080 / T, 8.03, .20), (13.03 + .080 / T, 8.03, .20)):       # corner posts, where the high walls end
        s.put(S.pillar(HIGH + .06, w, foot=False), x, z)

    # posts, lamps
    s.put(S.pillar(HIGH - .02), .30, 3.86); s.put(S.pillar(HIGH - .02), 12.30, 3.86)
    for x, z in ((1.72, .92), (3.44, .74), (5.02, .74), (8.42, 1.12), (10.02, 1.12), (11.86, 1.12)):
        s.put(S.lamp_dome(1.17 if x < 6 else 1.26), x, z)

    # counters
    s.counter([(-.025, 5.0, 0), (1.0, 5.0, .06), (1.0, 8.0, .03), (-.025, 8.0, 0)], doors=[(1.0 - .034 / T, z + .5, 90, .62) for z in (5, 6, 7)], joints=[((.34, 5.03), (.34, 7.97)), ((.67, 5.03), (.67, 7.97)), ((.03, 6.3), (.34, 6.3)), ((.34, 6.75), (.67, 6.75))])
    s.counter([(1.0, 8.0, .03), (6.985, 8.0, .05), (6.985, 9.025, 0), (1.0, 9.025, 0)],
              joints=[((1.03, 8.34), (6.95, 8.34)), ((1.03, 8.68), (6.95, 8.68)), ((2.9, 8.03), (2.9, 8.34)), ((4.3, 8.34), (4.3, 8.68)), ((2.1, 8.68), (2.1, 8.995)), ((6.1, 8.03), (6.1, 8.34))])
    for q in (1, -1):                                                         # two slanted islands, mirrored
        m = lambda x: 6.5 + (x - 6.5) * q
        s.counter([(m(2.02), 4.22, .20), (m(4.99), 3.945, .20), (m(4.99), 4.725, .22), (m(2.02), 5.0, .22)], doors=[(m(x), z - .034 / T, 0 + q * 5.4, .60) for x, z in ((2.55, 4.950), (3.5, 4.863), (4.45, 4.775))],
                  joints=[((m(2.05), 4.477), (m(4.96), 4.208)), ((m(2.05), 4.737), (m(4.96), 4.468)), ((m(3.2), 4.14), (m(3.224), 4.366)), ((m(4.1), 4.29), (m(4.124), 4.543)), ((m(2.9), 4.662), (m(2.924), 4.89))])
    O = disc(.490 * T, Q(40, 18), at=s.xy(6.5, 4.44))                          # the round one between them
    s.counter(None, O=O); s.solid += K.slats(O, .066, TOP - .062, .036, .118)
    x, y = s.xy(6.5, 4.44); s.solid.append(S.ring2('topDeep', (x, y), .285, .0045, TOP + .0009, mix=.15))
    s.counter([(9.015, 8.0, .05), (12.0, 8.0, .03), (12.0, 9.025, 0), (9.015, 9.025, 0)], joints=[((9.04, 8.34), (11.97, 8.34)), ((9.04, 8.68), (11.97, 8.68)), ((10.3, 8.03), (10.3, 8.34)), ((11.1, 8.34), (11.1, 8.68)), ((9.9, 8.68), (9.9, 8.995))])
    s.counter([(12.0, 5.0, .05), (13.025, 5.0, 0), (13.025, 8.0, 0), (12.0, 8.0, .03)], doors=[(12.0 + .034 / T, z + .5, -90, .62) for z in (5, 6, 7)],
              joints=[((12.34, 5.03), (12.34, 7.97)), ((12.68, 5.03), (12.68, 7.97)), ((12.34, 6.4), (12.68, 6.4)), ((12.03, 7.0), (12.34, 7.0)), ((12.68, 5.6), (12.99, 5.6))])
    for x in (7, 8):
        s.put(S.hearth(), x + .5, 8.5)

    # the two front corners are no counters: a raised brick step with things that belong in a corner
    s.solid += S.corner([s.xy(*q) for q in ((-.03, 8.0), (1.0, 8.0), (1.0, 9.03), (.97, 9.03), (-.03, 8.03))], 'brickB', .10, 'brick')
    s.solid += S.corner([s.xy(*q) for q in ((12.0, 8.0), (13.03, 8.0), (13.03, 8.03), (12.03, 9.03), (12.0, 9.03))], 'brickB', .10, 'brick')
    s.put(S.firewood(), .66, 8.30, .10, 45)
    s.put(S.sack(1.0), 12.32, 8.30, .10); s.put(S.sack(.80, full='tileB'), 12.60, 8.17, .10)

    # on the walls
    p = g(9); s.solid += hang(p, S.shelf(.74, [(-.27, S.jar(.040, .085, fill='red')), (-.16, S.jar(.040, .070, fill='gold')), (-.05, S.jar(.036, .090, fill='leafB')), (.09, S.plates(7)), (.25, S.bowls(3))]), s.u(p, 0, 4.62), .80)
    s.solid += hang(p, S.shelf(.86, [(-.24, S.pizza_boxes(6)), (.05, S.pizza_boxes(4, seed=2)), (.30, S.basket(.20, .15, .12))], .20), s.u(p, 0, 4.66), 1.38)
    s.solid += hang(p, S.rail(.92, [(-.36, S.tool('ladle')), (-.18, S.tool('whisk', .26)), (.0, S.tool('turner', .25)), (.18, S.tool('ladle', .22)), (.36, S.tool('whisk'))]), s.u(p, 0, 6.45), 1.10)
    s.solid += hang(p, S.clock(), s.u(p, 0, 6.45), 1.46)
    p = g(5); s.solid += hang(p, S.shelf(.70, [(-.25, S.bowls(3)), (-.10, S.bottle('leafDark')), (-.03, S.bottle('crisp', .15)), (.09, S.jar(.040, .080, fill='woodPale')), (.24, S.plates(5))]), s.u(p, 13, 4.62), .80)
    s.solid += hang(p, S.shelf(.80, [(-.24, S.pizza_boxes(3, seed=4)), (.04, S.basket(.22, .15, .12)), (.28, S.jar(.045, .110, fill='gold'))], .20), s.u(p, 13, 4.62), 1.38)
    p = g(4); s.solid += hang(p, move(S.peel(.52, .100), t=(-.12, .56, .004)) + move(S.peel(.46, .085), t=(.12, .58, .004)), p.L / 2)
    s.solid += S.pennants((*(s.xy(1.62, .30)), 1.07), (*(s.xy(5.85, .30)), 1.10), 18, .095, .095, k=.105)

    # by the door and in the corner: umbrellas and the two opening stands, no other plants
    s.put(S.umbrella_stand(), 2.97, .42)
    s.put(S.flower_stand(.84, 1), 5.46, .50); s.put(S.flower_stand(.70, 4), 7.45, .53)

    street(s)
    tiles_under(s, 'floor_kitchen', 'floor_planks', 'floor_edge', 4)
    return s


def street(s):
    """a street corner: paving around the shop, greenery under the windows, a zebra crossing, trees, a terrace"""
    z = -.009
    hx, hy = s.W / 2 * T, s.H / 2 * T
    edge, front = -hx - 1.16, -hy - .84                                       # where the pavement ends
    inside = lambda x, y: abs(x) < hx - .5 and abs(y) < hy - .5
    R = s.W - 11                                                              # how much wider than the first plan: what stands on the right moves along
    s.out.append(ground(s, 'paveDeep', [(-1.6, 10.14), (20, 10.14), (20, -7), (-1.6, -7)], z - .006))
    s.out.append(ground(s, 'grass', [(-1.5, -3.3), (20, -3.3), (20, -7), (-1.5, -7)], z + .004, mix=.3))
    s.out += paving(s, edge, 9.4, front, hy + 2.45, z, skip=inside)
    k = [(edge / T + s.W / 2, -6.2), (edge / T + s.W / 2, 9.35), (edge / T + s.W / 2 + .22, 9.88), (edge / T + s.W / 2 + .75, 10.10), (20, 10.10)]
    s.out.append(strip(s, 'trimDeep', k, .13, z + .010, off=-.115)[0])
    p = strip(s, 'trimDeep', k, .001, 0, off=-.115)[1][0]
    n = unit(np.gradient(p, axis=0)); n = np.stack([n[:, 1], -n[:, 0]], 1) * np.sign(-(n[0, 1] * 1))
    s.out.append(skin('trimDeep', [np.c_[p, np.full(len(p), -.075)], np.c_[p, np.full(len(p), z + .010)]], [np.c_[n, n[:, 0] * 0 + .2]] * 2, .5, False))
    s.out.append(ground(s, 'road', [(-10, 15), (21, 15), (21, 10.0), (.2, 10.0), (-1.45, 8.9), (-1.45, -7), (-10, -7)], -.075))
    for i in range(7):                                                        # zebra crossing on the left
        x, y = s.xy(-6.9 + i * .74, 5.9)
        s.out.append(S.quad('line', [(x, y - .72, -.073), (x + .30, y - .72, -.073), (x + .30, y + .72, -.073), (x, y + .72, -.073)], (0, 0, 1), .0))
    # green behind the shop and along the far side of the terrace
    for x, zz, w, d in ((2.3, -2.55, 5.4, 1.7), (9.6 + R, -2.55, 8.2, 1.7), (16.4 + R, 2.5, 2.2, 8.4)):
        s.out += lawn(s, x, zz, w, d, z + .012)
    s.put(S.hedge(3.3, .34, .36, seed=2), 2.35, -1.78, z, to='out'); s.put(S.hedge(4.6, .34, .36, seed=3), 9.8, -1.78, z, to='out')
    s.put(S.hedge(4.6, .34, .40, seed=7), 14.95 + R, 1.9, z, 90, 'out')
    for x, zz, h, r, q in ((-.98, 1.9, 1.30, .46, 1), (-.95, -1.55, 1.35, .48, 2), (13.1 + R, -1.9, 1.42, .52, 3), (6.6, -2.6, 1.3, .46, 4), (16.4 + R, 4.6, 1.4, .52, 5)):
        s.put(S.tree(h, r, q), x, zz, z, to='out')
        if x < 0:
            O = rect(.62, .62, .06, Q(4, 1), at=s.xy(x, zz)); s.out += [solid('trimDeep', O, [(0, z, 1, 0), (0, z + .030, 1, .4), (.05, z + .030, 0, 1)], .3), cap('grass', np.c_[O(.05)[0], np.full(len(O(0)[0]), z + .026)], mix=.4)]
    # beds seen through the windows
    s.put(S.planter(2.10, .34, .24, slot='brick', seed=5), 10.98 + R, 2.24, z, 90, 'out')
    s.put(S.planter(2.90, .36, .30, slot='brick', seed=6), 3.60, -.66, z, to='out')
    s.put(S.planter(1.50, .34, .28, slot='brick', seed=8), .28, .16, z, 41, 'out')
    s.put(S.planter(1.50, .30, .26, slot='brick', seed=9), -.40, 2.68, z, 90, 'out')
    s.put(S.street_lamp(1.45), -1.22, 7.9, z, to='out')
    s.put(S.bicycle(), -.35, 9.72, z, 8, 'out')
    s.put(S.parasol(), 13.05 + R, 1.75, z, to='out'); s.put(S.cafe_table(), 13.05 + R, 1.75, z, to='out')
    for a in (200, 335, 95):
        s.put(S.stool(), 13.05 + R + math.cos(math.radians(a)) * .62, 1.75 - math.sin(math.radians(a)) * .62, z, to='out')
    s.put(S.easel(), 11.95 + R, 8.75, z, -16, 'out'); s.put(S.bench(), 12.9 + R, 6.3, z, -78, 'out')



# ------------------------------------------------------------------ 5-1
def shop_5_1():
    """bay buffet: a boat house on a jetty. The kitchen is a square room on the left; the guests sit in the round bow of the house on the right, with windows
    and a bench that follow the wall all the way round to the front. Between the two a long buffet that runs down the room in waves"""
    rows = ['#C=C=###E####', '1.....,,,,,,#', '=....=,hth,,#', '2....a,,,,,,D', '=....b,h,h,,#', 'T....D,t,t,,#', '=.....,,,h,,#', '#=Y=FF=W#####']
    a, b, z0, bow = 8.5 - .600, 8.5 + .600, .134, 2.4

    def top(x, z):
        return LOW + (HIGH - LOW) * (1 - smoothstep(6.55, 7.85, z))                # sweeps down round the front corners
    pts = [(b, z0, 0), (13.03, z0, bow), (13.03, 8.03, bow), (-.03, 8.03, 1.0), (-.03, -.03, 1.2), (5.06, -.03, 0), (5.06, z0, 0), (a, z0, 0)]
    s = Shop('5-1', 'bay-buffet', rows, pts, top, dict(front='door_bay', cell=[8, 0]), dict(plates=[[5, 5], [12, 3]], wash=[7, 7], washed=[6, 7]))
    L = lambda i: s.seg[(i, 'line')]
    A = lambda i: s.seg[(i, 'arc')]
    A(1).deg = A(2).deg = 9                                                  # the big bow is seen from close by: more pieces than a small corner
    low, win = ('lap', .40), dict(z0=.47, z1=1.56)

    def lights(p, n, u0=0.0, u1=None, w=.56, **q):
        u1, q = p.L if u1 is None else u1, {**win, **q}
        return [Hole(u0 + (u1 - u0) * (i + .5) / n, w, q['z0'], q['z1'], .14, (1, 2), 'trim', sill=False) for i in range(n)]
    pk = lambda i, z: s.u(L(i), 0, z)                                          # along a side wall, by row
    k = dict(low=low, rail='trim', base='trimDeep')
    # dining room: the right half, windows all the way
    s.wall(L(0), holes=lights(L(0), 1, .30, L(0).L), **k); s.wall(A(1), holes=lights(A(1), 4), **k); s.wall(L(1), holes=lights(L(1), 3), **k)
    for q in (A(2), L(2), A(3)):
        s.wall(q, None, base=False, outer='wain')
    s.wall(L(6), holes=lights(L(6), 3, .06), close=(-1,), **k)
    # kitchen: tiles, portholes on the left, windows over the worktop
    side = {**k, 'low': None, 'base': False, 'tile': ('subway', .50, 1.40)}
    port = lambda i, z, r=.165, h=1.08: Hole(pk(i, z), 2 * r, h - r, h + r, r, glass=False)
    ports = (2.05, 3.15, 4.25)
    s.wall(L(3), holes=[port(3, z) for z in ports], **side); s.wall(A(4), **side)
    s.wall(L(4), holes=lights(L(4), 3, .10, L(4).L - .06, .70, z0=.70, z1=1.52), **side); s.wall(L(5), None, base=False)
    s.lintel(1.24)
    for z in ports:
        s.solid += hang(L(3), S.porthole(.165), pk(3, z), 1.08); s.glass += hang(L(3), [S.dot('glass', (0, 0), .164, -.045, Q(28, 12))], pk(3, z), 1.08)
    s.band([L(0), A(1), L(1), L(3), A(4), L(4), L(6)], 1.72, 'trim', Q([(0, 0, 0, -1), (.018, 0, 1, -.4), (.022, .040, 1, 0), (.014, .060, .4, 1), (0, .060, 0, 1)], [(0, 0, 0, -1), (.020, 0, 1, -.3), (.018, .060, 1, .3), (0, .060, 0, 1)]))
    for h in (0, 1, 2):
        s.sun(L(6), lights(L(6), 3, .06)[h], (.80, .30))

    # the bench below the windows, cushions on it
    D = .325
    seat = Q([(.0, .300, 0, 1), (D - .016, .300, .1, 1), (D, .288, 1, .3), (D, .268, 1, -.2), (D - .020, .262, 1, -.2), (D - .020, .062, 1, 0), (D - .045, .058, .4, -1), (D - .045, .0, 1, 0)],
             [(.0, .300, 0, 1), (D - .014, .300, .2, 1), (D, .284, 1, .1), (D - .018, .262, 1, -.1), (D - .020, .0, 1, 0)])
    r0, r1, f1 = pk(1, 2.97), pk(1, 4.03), s.u(L(2), 8.04, 8.03)              # it makes room for the plate rack in the right wall, and stops at the sink
    parts = [(L(0), 0.02, None), (A(1), 0, None), (L(1), 0, r0), (L(1), r1, None), (A(2), 0, None), (L(2), 0, f1), (L(6), .02, L(6).L - .02)]
    for i, (p, u0, u1) in enumerate(parts):
        u1 = p.L if u1 is None else u1
        us = np.unique(np.r_[u0, p.steps(.4)[(p.steps(.4) > u0 + .03) & (p.steps(.4) < u1 - .03)], u1])
        s.solid.append(run(p, us, seat, 'woodPale', mix=lambda v: .75 * smoothstep(.26, .02, v[:, 2])))
        n = max(int(round((u1 - u0) / .30)), 1)
        for j in range(n + 1):                                                # boards along its front
            u = u0 + (u1 - u0) * j / n
            if 0 < j < n and not LIGHT[0]:
                s.solid += hang(p, K.box('woodDark', .006, .200, .001, 0, .162, D - .0205, .0005, 1), u)
    for p, u, sd in ((L(0), .02, -1), (L(1), r0, 1), (L(1), r1, -1), (L(2), f1, 1), (L(6), .02, -1), (L(6), L(6).L - .02, 1)):
        s.solid.append(K.end(p, u, [(0, 0), (D - .02, 0), (D - .02, .262), (D, .27), (D, .29), (D - .014, .3), (0, .3)], 'woodPale', side=sd, mix=.4))
    pads = [(L(0), .42, 1.10), (A(1), .06, .72), (A(1), .76, 1.42), (A(1), 1.46, 2.12), (A(1), 2.16, 2.80), (L(1), r1 + .05, L(1).L - .02), (A(2), .04, .72), (A(2), .76, 1.42), (A(2), 1.46, 2.12), (A(2), 2.16, 2.80), (L(2), .04, .96), (L(2), 1.00, f1 - .06),
            (L(6), .08, 1.04), (L(6), 1.08, L(6).L - .08)]
    for i, (p, u0, u1) in enumerate(pads):
        s.solid += S.cushion(p, u0, u1, .300, .035, D - .012, slot='cloth', mix=(0, .30, .12)[i % 3])
    on = lambda p, u, parts, d=.17, h=.30: s.solid.extend(hang(p, S.lay(parts), u, h, d))
    for p, u, sl in ((A(1), .36, 'trim'), (A(1), 1.66, 'wain'), (A(1), 2.46, 'gold'), (L(6), .30, 'wain'), (L(6), 1.72, 'trim')):
        s.solid.extend(hang(p, S.lay(S.pillow(sl)), u, .345, .085))
    on(L(0), .20, S.pot_plant('spike', .95, 2), .16)                          # the only plant, beside the door

    # posts, lamps, on the walls
    s.put(S.rope_post(HIGH - .06), 5.24, .36); s.put(S.rope_post(HIGH - .06), 12.68, 4.16)
    for x, z in ((1.72, .56), (3.42, .56), (6.00, .78), (7.22, .78), (10.30, .80), (12.02, 1.42)):
        s.put(S.lamp_woven(1.15 if x > 5 else 1.24), x, z)
    p = L(3); s.solid += hang(p, S.life_ring(.150, .040), pk(3, 5.30), 1.10); s.solid += hang(p, S.oars(.95), pk(3, 6.24), 1.04)

    # the buffet: a wave from the back to the front, the middle of every cell lies on its middle line
    z = np.linspace(2.37, 5.63, Q(64, 26))
    path = np.array([s.xy(5.5 + .115 * math.sin(math.pi * (q - 3.5)), q) for q in z])
    O = K.ribbon(path, .262)
    s.counter(None, O=O, body='cabDeep', top='tile')
    s.solid += K.slats(O, .066, TOP - .062, .036, .125)
    t = unit(np.gradient(path, axis=0)); n = np.stack([-t[:, 1], t[:, 0]], 1)
    s.solid.append(solid('top', O, [(-.004, TOP - .058, 1, 0), (-.006, TOP - .030, 1, 0), (.004, TOP - .026, .2, 1)], .15))        # wooden band around the stone
    for d in (.286, .324):                                                    # tray rail on the guests' side
        q = path + n * d
        s.solid.append(rope('knob', np.c_[q, np.full(len(q), TOP - .050)], np.repeat(V(0, 0, 1)[None], len(q), 0), .0095, Q(8, 4), False))
    for i in np.linspace(3, len(z) - 4, Q(7, 6)).astype(int):
        q = path[i]; s.solid.append(post('knob', (*(q + n[i] * .229), TOP - .080), (*(q + n[i] * .329), TOP - .058), .008, .008, Q(8, 4), k=2))
    for q in (3.5, 4.5):
        s.put(S.pan(.50, .34), 5.5, q, TOP, 90)

    # counters
    c = lambda *p, **k: s.counter(p, **k)
    c((-.025, 5.0, 0), (1.0, 5.0, .06), (1.0, 1.0, .61), (5.0, 1.0, .08), (5.0, -.025, 0), (1.0, -.025, 0), (1.0, .58, .20), (.58, 1.0, .20), (-.025, 1.0, 0),
      doors=[(1.0 - .034 / T, q + .5, 90, .62) for q in (2, 3, 4)] + [(q + .5, 1.0 - .034 / T, 0, .62) for q in (2, 3, 4)],
      joints=[((.34, 1.10), (.34, 4.97)), ((.67, 1.30), (.67, 4.97)), ((1.10, .34), (4.97, .34)), ((1.30, .67), (4.97, .67)), ((.78, .78), (1.16, 1.16))])
    c((-.025, 6.0, 0), (1.0, 6.0, .06), (1.0, 7.0, .03), (-.025, 7.0, 0), doors=[(1.0 - .034 / T, 6.5, 90, .62)], joints=[((.34, 6.03), (.34, 6.97)), ((.67, 6.03), (.67, 6.97))])
    c((1.0, 7.0, .03), (3.985, 7.0, .05), (3.985, 8.025, 0), (1.0, 8.025, 0), joints=[((1.03, 7.34), (3.95, 7.34)), ((1.03, 7.68), (3.95, 7.68)), ((3.1, 7.03), (3.1, 7.34)), ((1.9, 7.68), (1.9, 7.995))])
    c((6.015, 7.0, .05), (7.0, 7.0, 0), (7.0, 8.025, 0), (6.015, 8.025, 0), joints=[((6.05, 7.34), (6.97, 7.34)), ((6.05, 7.68), (6.97, 7.68))])
    c((12.0, 3.0, .10), (13.025, 3.0, 0), (13.025, 4.0, 0), (12.0, 4.0, .10), doors=[(12.0 + .034 / T, 3.5, -90, .62)])          # the second plate rack, let into the bench
    s.put(S.dredge(), 2.5, 7.5)
    # the back corner: a cupboard, higher than the worktop
    r_ = A(4).at(A(4).steps(.4), .004)
    s.solid += S.corner([*r_, s.xy(1.0, -.02), s.xy(1.0, .52), s.xy(.52, 1.0), s.xy(-.02, 1.0)], 'cab', .70, 'trim')
    s.put(S.lantern(1.15), .62, .50, .70); s.put(S.float_ball(.055, 'red'), .36, .80, .70); s.put(S.jar(.040, .090, fill='gold'), .88, .30, .70)
    # the round front corner is no counter: a step of decking with rope and a float
    r_ = A(3).at(A(3).steps(.5), 0.)
    s.solid += S.corner([s.xy(-.03, 7.0), s.xy(1.0, 7.0), s.xy(1.0, 8.03), *r_], 'wainDeep', .10)
    s.put(S.coil(.135), .60, 7.36, .10); s.put(S.float_ball(.075), .60, 7.36, .10)

    harbour(s)
    s.tiled(['kkkkkdddddddd'] + ['kkkkkkddddddd'] * 6 + [' kkkkkkkdddd '], dining_='floor_boards')
    return s


def harbour(s):
    """a jetty all the way round, water, boats, a lighthouse"""
    z, w = -.009, .62
    r = lambda p, d: p.at(np.r_[0, p.steps(9)[1:]] if isinstance(p, Arc) else np.array([0., p.L]), d)
    base = K.outline([(*s.xy(x, zz), q * T) for x, zz, q in ((13.03, -.03, 2.4), (13.03, 8.03, 2.4), (-.03, 8.03, 1.0), (-.03, -.03, 1.2))])[0]
    rng = np.random.default_rng(3)
    for p in base:
        p.deg = 9
    for p in base:                                                            # boards across the jetty, following the wall
        n = max(int(round(p.L / .165)), 1)
        for i in range(n):
            a, b = p.L * i / n, p.L * (i + 1) / n
            g = .005
            q = [p.at(np.array(a + g), -TH + .02), p.at(np.array(b - g), -TH + .02), p.at(np.array(b - g), -w - .012 * ((i * 7) % 3)), p.at(np.array(a + g), -w - .012 * ((i * 7) % 3))]
            s.out.append(S.quad(('pave', 'paveB')[(i * 5 % 3) % 2], [(*c, .004) for c in q], (0, 0, 1), rng.uniform(0, .45)))              # a hair higher than the floor inside, whose square pieces reach out under the round corner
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
        x, y = rng.uniform(-10.5, 10.5), rng.uniform(-4.6, 7.0)
        if abs(x) < wx + 1.0 and abs(y) < wy + 1.0:
            continue
        L, h = rng.uniform(.16, .42), rng.uniform(.012, .022)
        t = np.linspace(-1, 1, Q(9, 4))
        s.out.append(skin('foam', [np.stack([x + t * L / 2, y + .035 * np.cos(t * 1.4) + k * h * (1 - t * t), t * 0 + sea + .003], 1) for k in (-1, 1)], np.tile(V(0, 0, 1), (2, len(t), 1)), .35, False))
    B = lambda parts, x, y, h=sea, yaw=0: s.out.extend(move(parts, turn(math.radians(yaw)), (x, y, h)))
    B(S.boat(1.25, 'cloth'), -6.45, -1.45, sea, 74); B(S.boat(1.5, 'red', True), 7.30, .75, sea, 150); B(S.boat(1.0, 'gold'), -3.6, 4.6, sea, 172); B(S.boat(1.1, 'gold'), 1.0, 5.1, sea, 8)
    B(S.rock(.62, 1), -7.05, 1.65, sea); B(S.rock(.40, 2), -6.55, 1.32, sea); B(S.rock(.34, 5), -7.55, 1.25, sea); B(S.lighthouse(1.45), -7.05, 1.68, sea + .28)
    for x, y, c in ((6.9, 3.4, 'red'), (6.7, -1.0, 'gold'), (-5.9, -2.95, 'gold'), (5.75, -2.95, 'red')):
        B(S.buoy(c, 1.15), x, y, sea)
    B(S.rock(.42, 7), 8.2, 2.6, sea); B(S.rock(.26, 9), 7.75, 2.35, sea)
    s.put(S.bollard(), -.62, 5.1, z, to='out'); s.put(S.bollard(), 13.62, 4.9, z, to='out'); s.put(S.bollard(), 2.4, 8.62, z, to='out'); s.put(S.bollard(), 7.6, 8.62, z, to='out')
    s.put(S.crab_trap(), 13.58, 3.5, z, 80, 'out'); s.put(S.crab_trap(.26), 13.60, 3.0, z, 100, 'out')
    s.put(S.gull(), -.60, 3.35, z, 215, 'out'); s.put(S.gull(), 5.05, 8.52, z, 205, 'out'); s.put(S.gull(), 5.42, 8.62, z, 160, 'out')
    s.put(S.coil(.13, 3, .018), 4.0, 8.52, z, to='out')


SHOPS = {'4-1': shop_4_1, '4-2': shop_4_2, '4-3': shop_4_3, '5-1': shop_5_1, '5-2': shop_5_2}

# where the game looks from: pitch 50, lens 30, as in view.ts; a little around it for other phones
EYES = [V(x, y, h) for x, y, h in ((0, -7.95, 8.87), (0, -9.1, 10.2), (0, -7.0, 7.8), (-.8, -7.9, 8.8), (.8, -7.9, 8.8), (0, -8.8, 8.0), (0, -7.0, 9.6))]


WIDE = [(a / 16 * .985 + .005, b / 16 * .985 + .005, (16 - a - b) / 16 * .985 + .005) for a in range(17) for b in range(17 - a)]


GROUND = ('road', 'grass', 'pave', 'paveB', 'paveDeep', 'water', 'sand')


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
    bake_ao(block + ([plane] if s.key not in ('5-1',) else []), s.solid + s.out, Q(80, 128), .42)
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
                if name == '_out' and p.slot in GROUND:                      # keep the ground whole around the house: a camera that shakes or stands a little further away must not look through it
                    c, z = p.v[p.f].mean(1), np.ptp(p.v[p.f][:, :, 2], axis=1)
                    k |= (z < .02) & (c[:, 2] < .05) & (np.abs(c[:, 0]) < s.W / 2 * T + 1.9) & (np.abs(c[:, 1]) < s.H / 2 * T + 1.6) & np.array([s.inside(q[:2]) < .30 for q in c])
                if not k.any():
                    continue
                p.f = p.f[k]
            done.append(p)
        out[name] = weld(done)
    LIGHT[0] = False
    return s, out


def one(job):
    s, res = build(SHOPS[job[0]], job[1])
    return dict(venue=s.venue, map=s.rows, places=s.places, palette=s.palette, cells=[s.W, s.H], floor=s.floor, door=s.door, waist=s.waist), res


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
