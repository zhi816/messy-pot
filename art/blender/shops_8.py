"""4-4 (外帶專賣 / takeaway pizza): narrow chamfered-top-corner street takeaway shop.
No door, no tables, no dishwashing; customers stand on the street (row 8) and collect boxed pizzas from 4 pickup windows (P).
Single-screen standalone shop (13x8), built to assets/glb/shops/4-4{,-lite}.glb and 4-4.json.

    python3 art/blender/shops_8.py [outDir]     # FAST=1 for lite only
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shop_parts_4 as S
import shopkit as K
from chef_common import Part, write_glb
from dining import LIGHT, P_, Q, T, cap, disc, move, post, rect, rope, skin, slab, solid, turn
from sdf import V, smoothstep, unit
from shop_base import HIGH, LOW, Shop, ground, paving, slabs, strip
from shopkit import Hole, TH, TOP, hang, lid, run
from shops_2 import W, put_all
from shops_3 import ends, nook
import shops as SH

VENUE = 'corner-pizza'
MAP_44 = [
    '##1=2C#C3=4##',
    '#=....O....=#',
    '#C....O....C#',
    '=.....O.....=',
    'I...........L',
    '=...........T',
    'D...........D',
    '#==P=P=P=P==#',
]

# Quiet tomato red, warm cream-white, natural wood; bright true red reserved for cola machine L & crisp accents
PAL_44 = dict(
    wall='#f3ecde',
    wallDeep='#d9ceb9',
    wain='#a84438',
    wainB='#b95244',
    wainDeep='#7f3128',
    trim='#fbf7ee',
    trimDeep='#ddd2be',
    reveal='#efe6d6',
    cap='#8e6b4f',
    capDeep='#6a4d38',
    tile='#f7f4ec',
    tileB='#ebe5d8',
    grout='#c9c1b3',
    brick='#be785c',
    brickB='#aa664c',
    brickDeep='#874d38',
    mortar='#dfd0bc',
    kick='#564a42',
    cab='#e9dfcc',
    cabDeep='#c7b9a1',
    cabDoor='#f3ebd9',
    top='#b88a5e',
    topDeep='#896340',
    wood='#b98e62',
    woodDark='#7e5c40',
    woodPale='#dfc39b',
    knob='#d8b05e',
    lamp='#b84b3e',
    lampDeep='#89342b',
    bulb='#fff1cc',
    gold='#dfaf52',
    crisp='#c88442',
    ember='#df5938',
    cloth='#bf493c',        # quiet tomato red for awnings, floor trim, delivery bags
    red='#d92920',          # unmistakable true cola red for L dispenser
    petalA='#f0c4b8',       # pastel strawberry gelato tile
    petalB='#f6e3b4',       # pastel vanilla-lemon gelato tile
    petalC='#d97664',
    water='#b5d8d2',        # pastel mint-pistachio gelato tile
    waterDeep='#8ab5ae',
    slate='#485052',
    chalk='#f5f1e6',
    rope='#d9c398',
    pot='#c07b5c',
    potDeep='#935940',
    leaf='#7e9e68',
    leafDark='#557548',
    leafB='#99b47e',
    pave='#a1a6a8',         # cool grey street slabs (clearly distinct from warm cream interior tiles)
    paveB='#93989a',
    paveDeep='#74797c',
    road='#6e7478',
    roadDeep='#595e62',
    line='#e5e0d4',
    grass='#8ca571',
    grassDeep='#6f8858',
    metal='#ccd1d2',
    metalDark='#949b9e',
    iron='#52514e',
)

HALL_44 = dict(
    tileA='#f6f1e5',
    tileB='#e8e0d1',
    grout='#c6bba8',
)

WALL_H = 2.08


# ------------------------------------------------------------------ compact solid helpers (reused from 5-6)
def wbox(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=.06, bottom=False):
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    out = [
        S.quad(slot, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), mix * .6),
        S.quad(slot, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), mix),
        S.quad(slot, [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], (0, 1, 0), mix * 1.4),
        S.quad(slot, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), mix * 1.2),
        S.quad(slot, [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], (-1, 0, 0), mix * 1.2),
    ]
    if bottom:
        out.append(S.quad(slot, [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], (0, 0, -1), mix * 1.8))
    return out


def fbox(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=.06):
    return wbox(slot, sx, sy, sz, cx, cy, cz, mix, bottom=True)


def upright(parts):
    """flat-drawn facing +z -> standing upright facing -y (used for emblems on standing signs)"""
    R = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    return move(parts, R, (0, 0, 0))


def lay_on_wall(parts):
    """standing upright (z up, front -y) -> flat-drawn on a wall (y up, front +z into room)"""
    R = np.array([[1., 0., 0.], [0., 0., 1.], [0., -1., 0.]])
    return move(parts, R, (0, 0, 0))


# ------------------------------------------------------------------ custom takeaway & wall fixtures
def bright_cola_machine(top=.52, w=.52, h=.44):
    """unmistakable true-red soda fountain with crisp white emblem band, twin chrome nozzles, and red-striped cups (front = -y)"""
    out = slab('red', rect(w, .28, .052, Q(6, 2), at=(0, .145)), top, top + h, .032, .008, mix=S.dark(top, top + .14, .35))
    # Crisp white header emblem band + graphic bottle/bubble icons (original, no brand marks)
    out += slab('trim', rect(w + .012, .292, .055, Q(6, 2), at=(0, .145)), top + h * .58, top + h * .78, .006, .006, mix=.02)
    y = .145 - .146
    out += move(
        [S.dot('red', (0, 0), .046, .003, Q(18, 10), .02), S.dot('trim', (0, 0), .028, .005, Q(14, 8), .0), S.dot('red', (-.14, 0), .022, .003, Q(12, 7), .02), S.dot('red', (.14, 0), .022, .003, Q(12, 7), .02)],
        S.FACE,
        (0, y, top + h * .68),
    )
    # Red marquee cap crest on top so it reads vividly from 50-deg top-down camera
    out += slab('red', rect(w - .06, .18, .035, Q(5, 2), at=(0, .150)), top + h - .005, top + h + .045, .012, .005, mix=.02)
    out += slab('trim', rect(w - .14, .11, .022, Q(4, 2), at=(0, .150)), top + h + .042, top + h + .052, .005, .002, mix=.0)
    # Chrome drip tray & twin nozzles
    out += slab('metal', rect(w - .02, .19, .020, Q(3, 1), at=(0, -.080)), top, top + .024, .008, .004)
    out += [cap('metalDark', np.c_[rect(w - .06, .15, .014, 1, at=(0, -.080))(0)[0], np.full(8, top + .0245)], mix=.45)]
    for x in (-.12, .12):
        out += slab('metal', rect(.062, .072, .014, Q(3, 1), at=(x, -.012)), top + h * .38, top + h * .50, .008, .006)
        out += [post('metal', (x, -.032, top + h * .40), (x, -.032, top + h * .30), .014, .011, Q(10, 5), k=2), post('red', (x, -.048, top + h * .46), (x, -.086, top + h * .54), .009, .012, Q(8, 4), k=2)]
    out += move(S.cup(band_='red', drink=True), t=(-.12, -.072, top + .025))
    out += move(S.cup(band_='red', drink=True), t=(.12, -.072, top + .025))
    return out


def gelato_cabinet(top=.52, w=.54, h=.42):
    """pastel gelato / soft-serve machine with three colorful scoop tubs + twin dispenser handles (front = -y)"""
    out = slab('trim', rect(w, .28, .048, Q(6, 2), at=(0, .145)), top, top + h, .028, .008, mix=S.dark(top, top + .14, .35))
    out += slab('petalA', rect(w + .012, .292, .050, Q(6, 2), at=(0, .145)), top + h * .70, top + h * .90, .006, .006, mix=.04)
    # Pastel awning cap on top
    for i, c in enumerate(('petalA', 'trim', 'water', 'trim', 'petalB')):
        x0 = -w / 2 + i * (w / 5)
        out += wbox(c, w / 5 - .004, .22, .036, x0 + w / 10, .135, top + h + .018, .04)
    # Twin nozzles & colorful scoop bowls on front drip shelf
    out += slab('metal', rect(w - .02, .19, .020, Q(3, 1), at=(0, -.080)), top, top + .024, .008, .004)
    for x, c in ((-.12, 'petalA'), (.12, 'water')):
        out += slab('metal', rect(.078, .076, .016, Q(3, 1), at=(x, -.016)), top + h * .40, top + h * .58, .008, .006)
        out += [post('metalDark', (x, -.032, top + h * .42), (x, -.032, top + h * .32), .016, .011, Q(10, 5), k=2), post(c, (x, -.050, top + h * .54), (x, -.092, top + h * .62), .010, .013, Q(8, 4), k=2)]
    out += move(S.cone(True, 1.05), t=(-.12, -.070, top + .025))
    out += move(S.cone(False, 1.05), t=(.12, -.070, top + .025))
    return out


def pizza_box_rack(n=5, w=.34, seed=1):
    """standing wooden takeaway box rack holding a crisp stack of pizza boxes on D (NOT plates!)"""
    out = wbox('woodDark', w + .08, w + .08, .022, 0, 0, .011, .14)
    # Corner guide rails (low, keeping top clearly visible as a box stack)
    h_tot = .022 + n * .038
    for sx in (-1, 1):
        for sy in (-1, 1):
            out += [post('wood', (sx * (w / 2 + .025), sy * (w / 2 + .025), .01), (sx * (w / 2 + .025), sy * (w / 2 + .025), h_tot + .018), .012, .012, Q(6, 4), k=2)]
    rng = np.random.default_rng(seed)
    for i in range(n):
        yaw = rng.uniform(-4.5, 4.5)
        z = .022 + i * .038
        bx = wbox('trim', w, w, .034, 0, 0, .017, .05)
        # Tomato-red graphic pizza circle emblem on top lid of topmost box
        if i == n - 1:
            bx += [
                S.dot('cloth', (0, 0), w * .26, .035, Q(14, 8), .02),
                S.dot('gold', (0, 0), w * .17, .0362, Q(12, 7), .02),
                S.dot('red', (.03, .02), .016, .0372, Q(6, 5), .0),
                S.dot('red', (-.03, -.01), .016, .0372, Q(6, 5), .0),
                S.dot('leaf', (.0, -.03), .015, .0372, Q(6, 5), .0),
            ]
        out += move(bx, turn(math.radians(yaw)), (0, 0, z))
    return out


def island_hearth(T=.75, top=.52):
    """custom brick pizza oven for center island (6,1..3):
    outer brick curb stays <= 0.556m so chefs walking on cols 5 & 7 pass HEAD (0.36m);
    sculpted central brick arch spine rises to 0.635m strictly inside |dx| <= 0.20m"""
    ri, ro = .225, .325
    # Low-profile stone hearth ring (h = 0.554m < 0.56m -> never triggers HEAD)
    a = np.linspace(0, math.tau, Q(32, 14) + 1)
    n = np.c_[np.cos(a), np.sin(a), a * 0]
    u = np.repeat(V(0, 0, 1)[None], len(a), 0)
    z_rim = top + .036
    G = [
        np.c_[np.cos(a) * ro, np.sin(a) * ro, np.full(len(a), top - .008)],
        np.c_[np.cos(a) * ro, np.sin(a) * ro, np.full(len(a), z_rim)],
        np.c_[np.cos(a) * ri, np.sin(a) * ri, np.full(len(a), z_rim)],
        np.c_[np.cos(a) * ri, np.sin(a) * ri, np.full(len(a), top - .004)],
    ]
    N = [n, n * .6 + u * .8, -n * .6 + u * .8, -n]
    out = [skin('brick', G, N, np.repeat([.4, .12, .12, .5], len(a)), False)]
    # Glowing ember bed & stone baking floor inside
    q = disc(ri + .004, Q(28, 12))(0)[0]
    out.append(cap('ember', np.c_[q, np.full(len(q), top + .002)], mix=.25))
    out.append(cap('mortar', np.c_[q * .80, np.full(len(q), top + .0045)], mix=.18))
    # Ring of individual chamfered bricks (h <= 0.556m)
    m = Q(14, 10)
    for i in range(m):
        ang = i * math.tau / m
        bx, by = math.cos(ang) * (ri + ro) * .5, math.sin(ang) * (ri + ro) * .5
        out += move(wbox('brick' if i % 2 == 0 else 'brickB', .082, .074, .036, 0, 0, top + .020, .12), turn(ang), (bx, by, 0))
    # Glowing fire embers tucked around perimeter
    for i in range(Q(8, 5)):
        ang = i * math.tau / Q(8, 5) + .2
        out.append(S.blob('ember', (math.cos(ang) * ri * .84, math.sin(ang) * ri * .84, top + .012), (.026, .024, .018), Q(7, 4), Q(4, 2), low=-.2, mix=.2))
    # Raised brick arch lip strictly on the NORTH/SOUTH edges (|x| <= 0.19m -> clears cols 5 & 7 by >= 0.41m!)
    out += wbox('brickDeep', .36, .075, .078, 0, .285, top + .058, .12)
    out += wbox('mortar', .38, .085, .018, 0, .285, top + .098, .08)
    return out


def oven_chimney_hood():
    """brick chimney breast on (6,0)# with warm copper exhaust canopy extending safely over the oven island"""
    out = []
    # Solid brick chimney pier sitting strictly inside (6,0)# (|x| <= 0.34, y in [-0.26, +0.36])
    # Wait: (5,1) and (7,1) heads are at (5.70, 1.30) -> distance to (6.0, 1.0) is 0.42*0.75 = 0.318m.
    # So keep pier recessed to |x| <= 0.28 and y >= -0.18 (cz <= 0.74)! Distance >= 0.46m >> 0.36m!
    out += wbox('brick', .56, .52, 1.48, 0, .09, .74, .10)
    out += wbox('mortar', .60, .55, .055, 0, .09, .54, .08)
    out += wbox('woodDark', .64, .58, .050, 0, .09, 1.06, .12)
    # Recessed black-iron oven flue pipe rising inside chimney top
    out += [post('iron', (0, .06, 1.46), (0, .06, WALL_H), .14, .12, Q(12, 8), k=2, mix=.15)]
    # Suspended copper/terracotta exhaust hood reaching over oven (6,1) so it reads clearly at top-center of 852x393
    # (ABOVE 1.05m HEAD band, slim width 0.46m -> 0% sight occlusion!)
    out += wbox('pot', .46, .74, .14, 0, -.52, 1.18, .10)
    out += wbox('potDeep', .34, .54, .16, 0, -.36, 1.32, .14)
    out += wbox('gold', .48, .76, .024, 0, -.52, 1.11, .08)
    # Warm glow under hood
    out += [S.quad('bulb', [(-.17, -.82, 1.098), (.17, -.82, 1.098), (.17, -.22, 1.098), (-.17, -.22, 1.098)], (0, 0, -1), .0)]
    return out


def island_firewood_cubby():
    """recessed arched firewood niche on the south end of the 3-oven brick island (h = 0.06..0.38, faces -y)"""
    out = [
        *wbox('kick', .36, .04, .26, 0, -.34, .20, .35),
        *wbox('mortar', .42, .05, .035, 0, -.34, .34, .08),
    ]
    for dx, dz in ((-.10, .12), (0, .12), (.10, .12), (-.05, .19), (.05, .19)):
        out += [post('woodDark', (dx, -.36, dz), (dx, -.31, dz), .036, .036, Q(8, 5), k=2, mix=.15)]
    return out


def pickup_window_canopy(w=.66):
    """standing (origin at counter front outer edge, facing -y toward street):
    slim wood service-window frame + tomato-red & cream striped mini takeaway awning + pickup sill mat"""
    out = []
    # Two slim warm-wood window frame posts at street outer edge (z = 0.52..0.88m)
    h_top = .86
    for sx in (-1, 1):
        out += wbox('woodDark', .042, .048, h_top - TOP, sx * (w / 2 - .021), -.02, (TOP + h_top) / 2, .12)
    # Slim header lintel beam
    out += wbox('wood', w + .04, .056, .044, 0, -.02, h_top, .08)
    # Striped tomato-red & cream mini awning sloping outward toward street (-y)
    n = 5
    d_out, h_drop = .24, .12
    for i in range(n):
        c = 'cloth' if i % 2 == 0 else 'trim'
        x0 = -w / 2 - .02 + (w + .04) * i / n
        x1 = -w / 2 - .02 + (w + .04) * (i + 1) / n
        up = unit(V(0, -h_drop, d_out)[None])[0]
        # Top sloped roof of awning
        out.append(S.quad(c, [(x0, .01, h_top + .022), (x1, .01, h_top + .022), (x1, -d_out, h_top + .022 - h_drop), (x0, -d_out, h_top + .022 - h_drop)], up, .06))
        # Scalloped front drop flap facing street (-y)
        out.append(S.quad(c, [(x0, -d_out, h_top + .022 - h_drop - .052), (x1, -d_out, h_top + .022 - h_drop - .052), (x1, -d_out, h_top + .022 - h_drop), (x0, -d_out, h_top + .022 - h_drop)], (0, -1, 0), .08))
    # Side triangular cheeks
    for sg in (-1, 1):
        xx = sg * (w / 2 + .02)
        pts = [(xx, .01, h_top + .022), (xx, -d_out, h_top + .022 - h_drop), (xx, .01, h_top + .022 - h_drop)]
        out.append(cap('cloth', pts if sg > 0 else pts[::-1], (sg, 0, 0), .25))
    # Cream & tomato-red pickup counter tray mat flush on counter top (y = +0.16..+0.54 inside cell)
    out += wbox('cloth', .50, .42, .008, 0, .34, TOP + .004, .06)
    out += wbox('trim', .44, .36, .009, 0, .34, TOP + .0055, .02)
    return out


# ------------------------------------------------------------------ wall props: left gelato wall, back prep wall, right delivery wall
def pastel_tile_band(prim, u0, u1, z0=.46, z1=1.22):
    """world 3D: calm pastel gelato tile pattern (strawberry, cream, mint, vanilla) along left wall"""
    out = []
    cols = ('petalA', 'trim', 'water', 'trim', 'petalB', 'trim')
    nx = max(int(round((u1 - u0) / .20)), 4)
    nz = 4
    du = (u1 - u0) / nx
    dz = (z1 - z0) / nz
    gap = .006
    for ix in range(nx):
        for iz in range(nz):
            c = cols[(ix + iz * 2) % len(cols)]
            ua, ub = u0 + ix * du + gap, u0 + (ix + 1) * du - gap
            za, zb = z0 + iz * dz + gap, z0 + (iz + 1) * dz - gap
            out += hang(prim, [S.quad(c, [(-(ub - ua) / 2, za, .008), ((ub - ua) / 2, za, .008), ((ub - ua) / 2, zb, .008), (-(ub - ua) / 2, zb, .008)], (0, 0, 1), .05)], (ua + ub) / 2, 0)
    return out


def cone_holder_rack(w=.58):
    """flat: wall-mounted wooden waffle-cone holder with 4 golden cones & colorful pastel scoops IN FRONT of the wall"""
    out = [
        *fbox('wood', w, .040, .14, 0, 0, .070, .08),
        *fbox('woodDark', w + .02, .052, .024, 0, .052, .012, .14),
    ]
    for i, c in enumerate(('petalA', 'trim', 'water', 'petalB')):
        cx = -w * .36 + i * (w * .24)
        # Inverted waffle cone + big pastel scoop sitting visibly in front of wall (+z = 0.085)
        cone_p = [
            S.lathe('crisp', [(0, .024), (.046, .024), (.042, .015), (0, -.13)], Q(10, 6), mix=.10),
            S.blob(c, (0, 0, .058), (.046, .046, .042), Q(10, 6), Q(5, 3), low=-.3, mix=.03),
        ]
        out += move(lay_on_wall(cone_p), np.eye(3), (cx, .005, .085))
    return out


def gelato_flavor_board(w=.64, h=.48):
    """flat: pastel-framed ice cream flavor board with 4 colorful scoop icons (no text)"""
    out = S.framed(w, h, .024, .030, slot='petalA', face='slate', mix=.08)
    z = .020
    # Scalloped cream header strip
    out += fbox('trim', w - .08, .072, .012, 0, h * .34, z, .02)
    out.append(S.dot('petalA', (-.12, h * .34), .024, z + .008, Q(8, 6), .0))
    out.append(S.dot('water', (0, h * .34), .024, z + .008, Q(8, 6), .0))
    out.append(S.dot('petalB', (.12, h * .34), .024, z + .008, Q(8, 6), .0))
    # 4 flavor rows: pastel scoop dot + chalk price line
    for i, (yy, c) in enumerate(((.12, 'petalA'), (-.02, 'water'), (-.16, 'petalB'), (-.30, 'trim'))):
        out.append(S.dot(c, (-w * .28, h * yy), .032, z + .003, Q(10, 6), .02))
        out.append(S.line('chalk', [(-w * .14, h * yy), (w * .26, h * yy)], .018, z + .003, .05))
    return out


def gelato_tall_cabinet():
    """standing tall pastel gelato display & cone storage cabinet inside (0,2)# (recessed to stay clear of (1,3) HEAD)"""
    out = []
    out += wbox('trim', .48, .44, .06, 0, 0, .03, .12)
    out += wbox('water', .46, .42, .62, 0, 0, .37, .08)
    out += wbox('petalA', .48, .44, .04, 0, 0, .70, .06)
    # Upper display cubby with pastel jars & cone stacks (h = 0.72..1.26)
    out += wbox('trim', .44, .34, .54, 0, .04, .99, .06)
    out += wbox('petalA', .48, .38, .05, 0, .04, 1.28, .06)
    for dx, c in ((-.12, 'petalA'), (0, 'petalB'), (.12, 'water')):
        out += move(S.jar(.038, .09, fill=c), np.eye(3), (dx, -.06, .72))
    out += move(S.cone(True, 1.1), np.eye(3), (-.10, -.06, 1.30))
    out += move(S.cone(True, 1.1), np.eye(3), (.08, -.06, 1.30))
    return out


def delivery_route_map(w=.68, h=.46):
    """flat: framed neighborhood delivery route map with street blocks, tomato-red dashed route, and pins"""
    out = S.framed(w, h, .024, .028, slot='woodDark', face='trim', mix=.06)
    z = .018
    # Soft city blocks on map
    for bx, by, bw, bh, c in (
        (-.18, .10, .14, .11, 'wallDeep'),
        (.02, .11, .16, .10, 'water'),
        (.20, .09, .12, .12, 'wallDeep'),
        (-.16, -.10, .18, .11, 'leafB'),
        (.08, -.10, .18, .10, 'wallDeep'),
    ):
        out.append(S.quad(c, [(bx - bw / 2, by - bh / 2, z), (bx + bw / 2, by - bh / 2, z), (bx + bw / 2, by + bh / 2, z), (bx - bw / 2, by + bh / 2, z)], (0, 0, 1), .10))
    # Bright tomato-red delivery route path + 4 stop pins
    pts = [(-.24, -.15), (-.06, -.02), (.04, .06), (.22, .14)]
    out.append(S.line('red', pts, .016, z + .002, .0))
    out.append(S.line('red', [(-.06, -.02), (.16, -.14)], .014, z + .002, .0))
    for px, py, c in ((-.24, -.15, 'cloth'), (.04, .06, 'gold'), (.22, .14, 'red'), (.16, -.14, 'gold')):
        out.append(S.dot(c, (px, py), .024, z + .004, Q(8, 6), .0))
    return out


def thermal_delivery_bag(s=1.0):
    """standing chunky tomato-red insulated pizza delivery bag with cream lid stripe & black carry straps"""
    w, d, h = .36 * s, .34 * s, .24 * s
    out = [
        *wbox('cloth', w, d, h, 0, 0, h / 2, .08),
        *wbox('trim', w + .010, d + .010, .036 * s, 0, 0, h * .76, .04),
        *wbox('iron', .028 * s, d + .018, h + .012, -w * .24, 0, h / 2, .15),
        *wbox('iron', .028 * s, d + .018, h + .012, w * .24, 0, h / 2, .15),
        *wbox('gold', .09 * s, .014 * s, .055 * s, 0, -d / 2 - .007, h * .45, .04),
    ]
    return out


def delivery_bag_wall():
    """flat: insulated red delivery bag hanging cleanly on a brass wall peg"""
    out = [
        *fbox('woodDark', .08, .12, .022, 0, .14, .011, .14),
        *fbox('gold', .022, .022, .08, 0, .15, .04, .10),
        *fbox('cloth', .32, .30, .10, 0, -.04, .065, .08),
        *fbox('trim', .33, .045, .106, 0, .04, .065, .04),
        *fbox('iron', .024, .31, .110, -.08, -.04, .065, .15),
        *fbox('iron', .024, .31, .110, .08, -.04, .065, .15),
    ]
    return out


def box_tower_cabinet():
    """standing tall wooden shelving tower packed with stacked takeaway pizza boxes inside (12,2)# (recessed from (11,3) HEAD)"""
    out = []
    out += wbox('woodDark', .48, .46, .05, 0, 0, .025, .16)
    for sx in (-1, 1):
        for sy in (-1, 1):
            out += [post('woodDark', (sx * .21, sy * .20, .04), (sx * .21, sy * .20, 1.34), .020, .020, Q(6, 4), k=2)]
    for sz in (.05, .48, .92, 1.32):
        out += wbox('wood', .48, .44, .032, 0, 0, sz, .10)
    # Stacks of pizza boxes on all 3 shelves (lean count for comfortable <=65KB gzip margin)
    out += move(S.pizza_boxes(5, .34, seed=1), np.eye(3), (0, 0, .068))
    out += move(S.pizza_boxes(5, .34, seed=3), np.eye(3), (0, 0, .498))
    out += move(S.pizza_boxes(4, .34, seed=5), np.eye(3), (0, 0, .938))
    return out


def cheese_wheel(r=.095, h=.068):
    """standing golden cheese wheel with a small wedge cut"""
    return [
        S.lathe('gold', [(0, h), (r * .95, h), (r, h - .008), (r, .008), (r * .95, 0), (0, 0)], Q(14, 8), mix=.08),
        S.lathe('petalB', [(0, h + .001), (r * .78, h + .001)], Q(12, 7), mix=.02),
    ]


def prep_wall_shelf(w=1.36, seed=1):
    """flat: sturdy warm-wood kitchen prep shelf loaded with flour sack, cheese wheel, red tomato tins, olive oil & spice jars"""
    out = fbox('wood', w, .034, .20, 0, 0, .10, .08)
    for bx in (-w * .38, w * .38):
        out += fbox('woodDark', .032, .12, .15, bx, -.075, .075, .14)
    # Props standing upright on top of shelf (y = +0.017, z = +0.105 projecting into the room!)
    items = [
        (S.sack(.52, full='trim'), -w * .36, .017, .110),
        (cheese_wheel(.088, .062), -w * .14, .017, .110),
        (S.tin('red', .048, .098), w * .04, .017, .100),
        (S.tin('red', .046, .090), w * .13, .017, .115),
        (S.bottle('leafDark', .19, .026), w * .24, .017, .105),
        (S.jar(.038, .080, fill='gold'), w * .33, .017, .105),
        (S.jar(.036, .074, fill='leaf'), w * .41, .017, .105),
    ]
    for p, ix, iy, iz in items:
        out += move(lay_on_wall(p), np.eye(3), (ix, iy, iz))
    return out


def open_pizza_box_sign(w=.68):
    """standing (origin at roof eave coping, front = -y, tilted toward camera):
    giant open takeaway pizza box rooftop/eave sign bolted to a striped eave plinth,
    with chunky 3D pizza inside and pure-graphic red-checkered lid emblem (ZERO text!)"""
    out = []
    # Solid striped rooftop eave plinth + iron mounting struts bolted cleanly onto wall coping
    out += wbox('woodDark', .64, .24, .06, 0, 0, .03, .14)
    out += wbox('cloth', .60, .20, .05, 0, 0, .085, .08)
    out += [
        post('iron', (-.22, 0, .08), (-.22, 0, .20), .022, .020, Q(8, 5), k=2),
        post('iron', (.22, 0, .08), (.22, 0, .20), .022, .020, Q(8, 5), k=2),
        *wbox('iron', .54, .06, .042, 0, 0, .18, .15),
    ]
    # Assemble the open box in local coords (base flat on z=0), then tilt toward camera!
    box_p = []
    bh = .074
    box_p += wbox('trim', w, w, bh, 0, 0, bh / 2, .05, bottom=True)
    box_p += wbox('cloth', w + .008, w + .008, .024, 0, 0, bh * .48, .04)
    # Chunky 3D pizza sitting snugly inside the open box base!
    pr = w * .41
    pz = bh + .002
    box_p += [
        S.lathe('crisp', [(0, pz + .026), (pr * .86, pz + .024), (pr * .96, pz + .038), (pr, pz + .022), (pr * .96, pz), (0, pz)], Q(22, 12), mix=.06),
        S.dot('gold', (0, 0), pr * .84, pz + .028, Q(18, 10), .02),
    ]
    for i in range(7):
        ang = i * math.tau / 7 + .3
        rr = pr * (.50 if i % 2 == 0 else .26)
        box_p.append(S.dot('red', (math.cos(ang) * rr, math.sin(ang) * rr), .042, pz + .034, Q(8, 6), .02))
    for i in range(4):
        ang = i * math.tau / 4 + .8
        rr = pr * .42
        box_p.append(S.blob('leaf', (math.cos(ang) * rr, math.sin(ang) * rr, pz + .038), (.036, .020, .012), Q(7, 5), Q(4, 2), low=-.5, mix=.04))
    for i in range(4):
        ang = i * math.pi / 4
        box_p.append(S.line('crisp', [(-math.cos(ang) * pr * .82, -math.sin(ang) * pr * .82), (math.cos(ang) * pr * .82, math.sin(ang) * pr * .82)], .010, pz + .031, .15))

    # Hinged open lid propped up at back edge (y = +w/2), pure-graphic emblem (ZERO letters!)
    lid_p = []
    lid_p += wbox('trim', w, .034, w * .82, 0, 0, w * .41, .04, bottom=True)
    lid_p += wbox('cloth', w - .06, .040, w * .72, 0, -.004, w * .41, .04)
    emblem = [
        S.dot('trim', (0, 0), w * .28, .023, Q(16, 10), .0),
        S.dot('gold', (0, 0), w * .21, .026, Q(14, 8), .02),
        S.dot('red', (-.038, .045), .028, .029, Q(7, 5), .0),
        S.dot('red', (.055, -.018), .028, .029, Q(7, 5), .0),
        S.dot('red', (-.028, -.055), .026, .029, Q(7, 5), .0),
        S.dot('leaf', (.038, .055), .024, .029, Q(7, 5), .0),
    ]
    lid_p += move(upright(emblem), np.eye(3), (0, -.002, w * .41))
    for bx in np.linspace(-w * .38, w * .38, 5):
        lid_p.append(S.blob('bulb', (float(bx), -.024, w * .79), (.022, .018, .022), Q(7, 5), Q(4, 3), low=-1, mix=.0))
    ca, sa = math.cos(math.radians(-16)), math.sin(math.radians(-16))
    Rx_lid = np.array([[1., 0., 0.], [0., ca, -sa], [0., sa, ca]])
    box_p += move(lid_p, Rx_lid, (0, w / 2 - .017, bh))

    cb, sb = math.cos(math.radians(28)), math.sin(math.radians(28))
    Rx_tilt = np.array([[1., 0., 0.], [0., cb, -sb], [0., sb, cb]])
    out += move(box_p, Rx_tilt, (0, 0, .22))
    return out


# ------------------------------------------------------------------ curved front takeaway counter & floor border
def curved_takeaway_counter(s):
    """row 7 (x=1..12): gently outward-curving wood-slatted takeaway counter with 4 pickup windows P (3,5,7,9)
    and completely empty '=' counter tops (1,2,4,6,8,10,11)"""
    n_arc = Q(28, 16)
    xs = np.linspace(1.00, 12.00, n_arc)
    # Gentle outward bow: 0.00 at ends, +0.20 cells (~15cm) at center x=6.5 — clearly curved!
    front_z = 8.00 + .20 * np.sin(np.pi * (xs - 1.0) / 11.0)
    # Build closed polygon in world coords (counter-clockwise for K.plan)
    pts_top = [(*s.xy(float(x), 7.00), .05 * T if x in (1.0, 12.0) else 0.0) for x in (1.0, 12.0)]
    pts_front = [(*s.xy(float(x), float(z)), 0.0) for x, z in zip(xs[::-1], front_z[::-1])]
    poly = pts_top + pts_front
    a = sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))
    O = K.plan(poly if a > 0 else poly[::-1], Q(.22, .35))
    # Distinct counter style: warm slatted wood & tomato-red body (clearly distinct from cream prep cabinets!)
    s.counter(None, O=O, body='cloth', front='woodDark', top='top')
    s.solid += K.slats(O, .064, TOP - .062, .034, pitch=.115, slot='top', gap=.008)
    # Plank seams across the wooden top
    for k in (.34, .67):
        a0, b0 = s.xy(1.04, 7.0 + k), s.xy(11.96, 7.0 + k)
        s.solid.append(S.quad('topDeep', [(a0[0], a0[1] - .003, TOP + .0009), (b0[0], b0[1] - .003, TOP + .0009), (b0[0], b0[1] + .003, TOP + .0009), (a0[0], a0[1] + .003, TOP + .0009)], (0, 0, 1), .15))

    # Four pickup windows P at cols 3, 5, 7, 9 with window posts, striped awnings & pickup trays!
    for col in (3, 5, 7, 9):
        cx = col + .5
        fz = 8.00 + .20 * math.sin(math.pi * (cx - 1.0) / 11.0)
        # Tangent angle along the gentle curve
        dfz = .20 * (math.pi / 11.0) * math.cos(math.pi * (cx - 1.0) / 11.0)
        yaw = -math.degrees(math.atan2(dfz, 1.0))
        s.put(pickup_window_canopy(.64), cx, fz, 0.0, yaw)


def tomato_floor_border(s, z=.0022):
    """crisp tomato-red perimeter tile border inside the kitchen floor (distinct from street paving)"""
    w = .10
    # Trace inside perimeter along walkable kitchen zone
    pts = [
        (2.12, 1.12),
        (10.88, 1.12),
        (10.88, 3.12),
        (11.88, 3.12),
        (11.88, 6.88),
        (1.12, 6.88),
        (1.12, 3.12),
        (2.12, 3.12),
        (2.12, 1.12),
    ]
    for a, b in zip(pts, pts[1:]):
        pa, pb = s.xy(*a), s.xy(*b)
        d = unit((pb - pa)[None])[0]
        n = np.array([-d[1], d[0]]) * (w / 2)
        s.solid.append(S.quad('cloth', [(*(pa - n), z), (*(pb - n), z), (*(pb + n), z), (*(pa + n), z)], (0, 0, 1), .10))


# ------------------------------------------------------------------ outside street, back alley, opposite shopfront
def opposite_shop_snippet(s, z=-.009):
    """a charming snippet of across-the-street storefronts visible along left street edge & bottom curb"""
    # Left across-the-lane corner bakery/cafe facade (x = -4.2 .. -2.05, cz = 1.0 .. 6.6) facing right (+x)
    bx0, bx1, bz0, bz1 = -4.2, -2.05, 1.0, 6.6
    p0, p1 = s.xy(bx0, bz1), s.xy(bx1, bz0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    s.out += wbox('wallDeep', sx, sy, 1.65, cx, cy, z + .825, .14)
    s.out += wbox('brick', sx + .04, sy + .04, .44, cx, cy, z + .22, .16)
    s.out += wbox('capDeep', sx + .08, sy + .08, .08, cx, cy, z + 1.69, .18)
    # Striped sage-green & cream awning + framed display window along opposite shop's east face
    awn = move(
        [
            *wbox('leaf', .36, sy * .84, .06, .18, 0, 1.20, .08),
            *wbox('trim', .38, sy * .18, .066, .18, -sy * .28, 1.20, .04),
            *wbox('trim', .38, sy * .18, .066, .18, 0.0, 1.20, .04),
            *wbox('trim', .38, sy * .18, .066, .18, sy * .28, 1.20, .04),
            *wbox('wood', .05, sy * .72, .70, .025, 0, .78, .10),
            *wbox('glass', .06, sy * .64, .58, .035, 0, .78, .05),
            *wbox('woodDark', .07, .04, .60, .04, 0, .78, .10),
            *wbox('woodDark', .07, .04, .60, .04, -sy * .20, .78, .10),
            *wbox('woodDark', .07, .04, .60, .04, sy * .20, .78, .10),
        ],
        np.eye(3),
        (*s.xy(bx1, (bz0 + bz1) / 2), z),
    )
    s.out += awn

    # Bottom across-the-street storefront eaves (cz = 10.6 .. 12.2, visible on 667x375 & 1024x768)
    for x0, x1, wall_c, awn_c in ((-1.0, 4.4, 'wallDeep', 'water'), (4.5, 9.2, 'petalB', 'leaf'), (9.3, 14.2, 'wallDeep', 'pot')):
        qa, qb = s.xy(x0, 12.0), s.xy(x1, 10.75)
        mx, my = (qa[0] + qb[0]) / 2, (qa[1] + qb[1]) / 2
        sw, sd = abs(qb[0] - qa[0]), abs(qb[1] - qa[1])
        s.out += wbox(wall_c, sw, sd, 1.25, mx, my, z + .625, .12)
        s.out += wbox('cap', sw + .06, sd + .06, .06, mx, my, z + 1.28, .15)
        s.out += wbox(awn_c, sw - .18, .28, .06, mx, qb[1] + .12, z + .96, .06)


def street_44(s):
    """city takeaway street: cool grey sidewalk slabs, clear customer queue zone (row 8),
    visible street lamps, parked delivery scooter, A-frame menu easel, across-the-street shopfront, and rich back alley behind windows"""
    z = -.009
    s.out.append(ground(s, 'road', [(-10, -7), (23, -7), (23, 16), (-10, 16)], z - .065))

    # Sidewalk platform around the shop (wide clear queuing terrace in front: cz = 7.8 .. 9.45)
    sw_x0, sw_x1, sw_z0, sw_z1 = -1.25, 14.35, -.45, 9.40
    s.out.append(ground(s, 'paveDeep', [(sw_x0, sw_z0), (sw_x1, sw_z0), (sw_x1, sw_z1), (sw_x0, sw_z1)], z - .006))
    inside = lambda x, y: s.inside((x, y)) > .20
    # Leaner paving tile pitch keeps gzip comfortably under 65 KB while crisp and clean!
    s.out += paving(s, (sw_x0 - s.W / 2) * T, (sw_x1 - s.W / 2) * T, (s.H / 2 - sw_z1) * T, (s.H / 2 - sw_z0) * T, z, a=.74, seed=44, skip=inside)

    # Crisp stone curb along left, bottom, and right sidewalk edges
    curb_pts = [(sw_x0, -.40), (sw_x0, sw_z1), (sw_x1, sw_z1), (sw_x1, -.40)]
    s.out.append(strip(s, 'trimDeep', curb_pts, .12, z + .010, off=-.12)[0])
    c0, c1 = s.xy(sw_x0, sw_z1), s.xy(sw_x1, sw_z1)
    s.out.append(S.quad('trimDeep', [(c0[0], c0[1], z - .065), (c1[0], c1[1], z - .065), (c1[0], c1[1], z + .010), (c0[0], c0[1], z + .010)], (0, -1, 0), .35))

    # Left crosswalk & road lane stripes
    for i in range(5):
        x, y = s.xy(-1.68, 6.2 + i * .58)
        s.out.append(S.quad('line', [(x - .30, y - .11, z - .062), (x + .30, y - .11, z - .062), (x + .30, y + .11, z - .062), (x - .30, y + .11, z - .062)], (0, 0, 1), .0))
    for i in range(6):
        x, y = s.xy(.6 + i * 2.2, 10.05)
        s.out.append(S.quad('line', [(x - .48, y - .07, z - .062), (x + .48, y - .07, z - .062), (x + .48, y + .07, z - .062), (x - .48, y + .07, z - .062)], (0, 0, 1), .0))

    # Opposite sidewalk strips (left side across lane & bottom across lane)
    s.out.append(ground(s, 'pave', [(-5.0, -4.0), (-2.00, -4.0), (-2.00, 9.4), (-5.0, 9.4)], z - .004, mix=.15))
    s.out.append(ground(s, 'pave', [(-5.0, 10.55), (18.0, 10.55), (18.0, 15.0), (-5.0, 15.0)], z - .004, mix=.15))

    # ---- Back alley behind upper chamfered & back windows (z < 0, rich visible view directly through g(7) & g(0)!)
    s.out.append(ground(s, 'paveDeep', [(-2.0, -4.4), (15.0, -4.4), (15.0, -.35), (-2.0, -.35)], z - .004))
    s.out += paving(s, (-1.6 - s.W / 2) * T, (14.6 - s.W / 2) * T, (s.H / 2 + .40) * T, (s.H / 2 + 2.2) * T, z, a=.92, seed=45)
    # Warm brick back-alley courtyard wall & greenery visible through the back & chamfer windows
    ba0, ba1 = s.xy(-1.2, -1.85), s.xy(14.2, -1.85)
    s.out += wbox('brick', abs(ba1[0] - ba0[0]), .22, 1.10, (ba0[0] + ba1[0]) / 2, ba0[1], z + .55, .14)
    s.out += wbox('cap', abs(ba1[0] - ba0[0]) + .08, .28, .06, (ba0[0] + ba1[0]) / 2, ba0[1], z + 1.13, .12)
    # Vignette directly outside top-left chamfer window g(7) (visible in 852x393 & 667x375!):
    # warm brick alley planter, tomato crates, and lush greenery
    s.put(S.planter(1.25, .28, .26, slot='brick', seed=4), .38, -.08, z, 45, 'out')
    s.put(S.crate(.38, .28, .22, fill='bottle', seed=2), -.05, .52, z, 42, 'out')
    s.put(S.hedge(2.0, .30, .44, seed=2), 3.6, -1.45, z, 0, 'out')
    s.put(S.hedge(1.8, .30, .44, seed=5), 9.6, -1.45, z, 0, 'out')
    s.put(S.planter(1.05, .28, .24, slot='brick', seed=3), 3.9, -.65, z, 0, 'out')
    s.put(S.planter(1.00, .28, .24, slot='brick', seed=7), 9.7, -.65, z, 0, 'out')

    # ---- Street props — placed in the OPEN VISIBLE FOREGROUND & SIDE STREET (row 8 customer queue x=2.0..11.2 COMPLETELY CLEAR!)
    # Vintage iron street lamps: left front corner sidewalk & left across-the-lane sidewalk (BOTH clearly visible!)
    s.put(S.street_lamp(1.55), -.68, 7.22, z, 0, 'out')
    s.put(S.street_lamp(1.55), -1.70, 5.15, z, 0, 'out')
    # Sidewalk A-frame pizza menu easel (立牌) at left front sidewalk
    s.put(S.easel(.60, .36), -.32, 8.20, z, 24, 'out')
    # Parked delivery scooter (等外送的機車) with pizza box right by the right delivery corner — 100% visible in 852 & 667!
    s.put(S.scooter('red'), 12.65, 8.62, z, -14, 'out')
    # Small sidewalk herb planter outside left gelato window
    s.put(S.planter(.95, .26, .22, slot='wood', seed=9), -.62, 5.50, z, 90, 'out')
    # Opposite across-the-street shopfront snippet
    opposite_shop_snippet(s, z)


# ------------------------------------------------------------------ main shop builder: 4-4 外帶專賣
def shop_4_4():
    """4-4 takeaway pizza: chamfered top-corner narrow street shop, 3 themed asymmetric walls,
    vertical 3-oven brick island with chimney/hood, curved 4-window takeaway counter, giant open pizza box eave sign"""
    # Closed outline clockwise from top-left chamfer -> back -> top-right chamfer -> right -> front corners -> open front
    pts = [
        (1.97, -.03, 0),    # 0: back wall start -> 1: back wall end (11.03, -.03)
        (11.03, -.03, 0),   # 1: top-right 45-deg chamfer -> (13.03, 1.97)
        (13.03, 1.97, 0),   # 2: right delivery wall -> (13.03, 7.03)
        (13.03, 7.03, 0),   # 3: bottom-right front chamfer -> (12.03, 8.03)
        (12.03, 8.03, 0),   # 4: front open takeaway wall (low apron under curved counter) -> (.97, 8.03)
        (.97, 8.03, 0),     # 5: bottom-left front chamfer -> (-.03, 7.03)
        (-.03, 7.03, 0),    # 6: left gelato wall -> (-.03, 1.97)
        (-.03, 1.97, 0),    # 7: top-left 45-deg chamfer -> (1.97, -.03)
    ]

    def top(x, z):
        return np.full(np.shape(z), WALL_H)

    s = Shop(
        '4-4',
        VENUE,
        MAP_44,
        pts,
        top,
        None,
        dict(plates=[[0, 6], [12, 6]], wash=None, washed=None),
        PAL_44,
    )
    # Close the loop manually by re-initializing prims closed=True (no doorway opening!)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_44
    g = lambda i: s.seg[(i, 'line')]

    # ================= WALL 1: BACK PREP WALL g(0) + UPPER CHAMFERS g(7), g(1) =================
    # White subway tiles + warm cream plaster + large back-alley windows + wooden prep shelves
    p = g(0)
    h_back_l = Hole(s.u(p, 3.85, -.03), 1.44, .54, 1.38, .0, (3, 2), 'wood')
    h_back_r = Hole(s.u(p, 9.75, -.03), .92, .54, 1.34, .18, (2, 2), 'wood')
    s.wall(p, low=None, high='wall', tile=('subway', .48, 1.24), holes=[h_back_l, h_back_r], base=False)
    # Wooden prep shelves loaded with flour sacks, cheese wheels, red tomato cans, olive oil & spice jars
    s.solid += hang(p, prep_wall_shelf(1.18, seed=1), s.u(p, 8.15, -.03), .62)
    s.solid += hang(p, S.rail(.76, [(-.26, S.tool('ladle')), (-.08, S.tool('turner', .23)), (.10, S.tool('whisk', .23)), (.26, S.tool('pan', .20))]), s.u(p, 5.20, -.03), .76)
    s.solid += hang(p, S.peel(.54, .095), s.u(p, 2.35, -.03), .68)
    s.solid += hang(p, S.clock(.115), s.u(p, 6.50, -.03), 1.56)

    # Top-left 45-deg chamfer g(7): LARGE back-alley prep window (100% visible in 852x393!) + prep shelf
    p = g(7)
    h_cl = Hole(p.L * .50, 1.12, .56, 1.44, .0, (2, 2), 'wood')
    s.wall(p, low=None, high='wall', tile=('subway', .48, 1.24), holes=[h_cl], base=False)
    s.sun(p, h_cl, (.52, .12))

    # Top-right 45-deg chamfer g(1): Brick & wood prep pantry wall (asymmetric vs g(7)!) with 2-tier stocked wood shelves
    p = g(1)
    s.wall(p, low=None, high='wall', tile=('brick', .0, 1.36), holes=[], base=False)
    s.solid += hang(p, prep_wall_shelf(1.24, seed=2), p.L * .50, .74)
    s.solid += hang(p, S.hanging_pans(.96, 4, seed=2), p.L * .50, 1.34)

    # ================= WALL 2: LEFT GELATO WALL g(6) =================
    # Pastel gelato tile band + cream plaster + arched window + cone rack + flavor menu board (ZERO repetition with right!)
    p = g(6)
    h_left = Hole(s.u(p, -.03, 5.55), 1.06, .58, 1.50, .24, (2, 2), 'trim')
    s.wall(p, low=('board', .44), high='wall', holes=[h_left], rail='petalA', base=False)
    s.solid += pastel_tile_band(p, s.u(p, -.03, 4.92), s.u(p, -.03, 2.25), z0=.46, z1=1.24)
    s.solid += hang(p, cone_holder_rack(.56), s.u(p, -.03, 3.25), .98)
    s.solid += hang(p, gelato_flavor_board(.66, .48), s.u(p, -.03, 4.32), 1.02)
    s.solid += hang(p, S.cone_sign(.44), s.u(p, -.03, 6.58), 1.16)
    s.sun(p, h_left, (.50, .14))

    # ================= WALL 3: RIGHT BOXING & DELIVERY WALL g(2) =================
    # Warm red brick + dark wood trim + rectangular industrial window + order slips + route map + delivery bag + stacked boxes
    p = g(2)
    h_right = Hole(s.u(p, 13.03, 2.95), .88, .62, 1.46, .0, (2, 2), 'iron')
    s.wall(p, low=('board', .44), high='wall', tile=('brick', .46, 1.42), holes=[h_right], rail='woodDark', base=False)
    s.solid += hang(p, delivery_bag_wall(), s.u(p, 13.03, 3.78), 1.06)
    s.solid += hang(p, S.slips(.82, 6, seed=4), s.u(p, 13.03, 4.55), 1.24)
    s.solid += hang(p, delivery_route_map(.68, .46), s.u(p, 13.03, 5.60), 1.04)
    s.solid += hang(p, S.shelf(.68, [(-.14, S.pizza_boxes(5, .24, seed=2)), (.18, S.pizza_boxes(4, .24, seed=4))], .22), s.u(p, 13.03, 6.48), 1.14)

    # ================= FRONT LOW WALLS g(3), g(4), g(5) =================
    for q in (g(3), g(5)):
        s.wall(q, None, base=False, outer='wainDeep', tall=LOW, coping='cap')
    # Low apron along open front g(4) flush with g(3) & g(5) height (zero exposed corner step)
    s.wall(g(4), None, base=False, outer='wainDeep', tall=LOW, coping='cap')
    s.clad([g(3), g(5)], .0, LOW - .01, 'brick', seed=4, slot='mortar')

    # High corner timber posts & top band framing the chamfered shell
    s.band([g(0), g(1), g(2), g(6), g(7)], 1.72, 'wood')
    eq = .080 / T
    ends(s, ((-.03 - eq, 7.03), (13.03 + eq, 7.03)), slot='wood')

    # ================= HERO PROP: GIANT OPEN PIZZA BOX SIGN ON ROOF EAVE =================
    # Perched boldly on the right-side roof eave (x=12.86, cz=4.55, h=WALL_H) — 100% unclipped in both 852x393 & 667x375!
    s.put(open_pizza_box_sign(.68), 12.86, 4.55, WALL_H, -16)

    # ================= COUNTERS & STATIONS (100% MATCHING MAP_44) =================
    # Helper for straight cream wall cabinets (style 1: cream cabinet + wood top)
    def bench(x0, z0, x1, z1, wall='', face='', r=.05):
        e = .025
        a, b, c, d = x0 - e * ('l' in wall), z0 - e * ('t' in wall), x1 + e * ('r' in wall), z1 + e * ('b' in wall)
        rr = lambda p_, q_: 0 if p_ in wall or q_ in wall else r
        doors = []
        for f in face:
            n = int(round((x1 - x0) if f in 'tb' else (z1 - z0)))
            for i in range(n):
                q = i + .5
                doors.append({'t': (x0 + q, z0 + .034 / T, 180, .62), 'b': (x0 + q, z1 - .034 / T, 0, .62), 'l': (x0 + .034 / T, z0 + q, -90, .62), 'r': (x1 - .034 / T, z0 + q, 90, .62)}[f])
        s.counter([(a, b, rr('l', 't')), (c, b, rr('r', 't')), (c, d, rr('r', 'b')), (a, d, rr('l', 'b'))], doors=doors)

    # Row 0 prep counters: left (2..6) and right (7..11), separated by chimney pier at (6,0)#
    bench(2, 0, 6, 1, 't', 'b', r=.05)
    bench(7, 0, 11, 1, 't', 'b', r=.05)

    # Upper side prep counters (1,1..3) and (11,1..3)
    bench(1, 1, 2, 3, '', 'r', r=.05)
    bench(11, 1, 12, 3, '', 'l', r=.05)

    # Left wall station run: (0,3)=, (0,4)I, (0,5)=, (0,6)D
    bench(0, 3, 1, 7, 'l', 'r', r=.05)
    s.put(gelato_cabinet(), .46, 4.5, 0, 90)
    s.put(pizza_box_rack(5, .34, seed=1), .50, 6.5, TOP, 0)

    # Right wall station runs: (12,3)=, (12,4)L [gap at (12,5)T for standalone trash bin!], (12,6)D
    bench(12, 3, 13, 5, 'r', 'l', r=.05)
    s.put(bright_cola_machine(), 12.54, 4.5, 0, -90)
    bench(12, 6, 13, 7, 'r', 'l', r=.05)
    s.put(pizza_box_rack(5, .34, seed=3), 12.50, 6.5, TOP, 0)

    # Center vertical 3-oven brick island (6,1..4) + brick chimney pier & hood on (6,0)# + firewood cubby at south end
    s.counter([(6.03, 1.00, .06), (6.97, 1.00, .06), (6.97, 3.98, .16), (6.03, 3.98, .16)], body='brick', front='brickB', top='mortar')
    for row_z in (1.5, 2.5, 3.5):
        s.put(island_hearth(), 6.5, row_z)
    s.put(island_firewood_cubby(), 6.5, 3.52, 0, 0)
    s.put(oven_chimney_hood(), 6.5, .50, 0, 0)

    # Curved front takeaway counter (row 7, x=1..12) with 4 pickup windows P & awnings
    curved_takeaway_counter(s)

    # ================= NON-COUNTER '#' CORNERS (CLEARLY NOT COUNTERS!) =================
    # Upper side '#' nooks (0,2) and (12,2): tall floor-to-upper cabinets recessed safely from (1,3)/(11,3) HEAD
    s.put(gelato_tall_cabinet(), .36, 2.42, 0.0, 90)
    s.put(box_tower_cabinet(), 12.64, 2.42, 0.0, -90)

    # Bottom front '#' corners (0,7) and (12,7): low raised brick steps (h=0.10) with unique non-counter props!
    s.step([(-.02, 7.0, 0), (1.0, 7.0, 0), (1.0, 8.02, 0), (.97, 8.02, 0), (-.02, 7.03, 0)], .10, 'brickB', 'brick')
    s.put(S.pot_plant('leafy', .82, seed=2), .62, 7.36, .10)  # Potted plant #1 (max 2 total!)
    s.put(S.firewood((3, 2), .045, .26, seed=3), .36, 7.22, .10, 42)

    s.step([(12.0, 7.0, 0), (13.02, 7.0, 0), (13.02, 7.03, 0), (12.03, 8.02, 0), (12.0, 8.02, 0)], .10, 'brickB', 'brick')
    s.put(thermal_delivery_bag(.92), 12.36, 7.34, .10, -24)
    s.put(thermal_delivery_bag(.80), 12.36, 7.34, .32, -8)

    # Warm pendant lamps along back & front kitchen (kept well within frame)
    for x, z in ((3.6, 1.65), (9.4, 1.65)):
        s.put(S.lamp_dome(1.58, .125), x, z)

    # ================= FLOOR & STREET =================
    street_44(s)
    tomato_floor_border(s)
    mask = [
        '  kkkkkkkkk  ',
        ' kkkkkkkkkkk ',
        ' kkkkkkkkkkk ',
        'kkkkkkkkkkkkk',
        'kkkkkkkkkkkkk',
        'kkkkkkkkkkkkk',
        'kkkkkkkkkkkkk',
        ' kkkkkkkkkkk ',
    ]
    s.tiled(mask, kitchen='floor_kitchen', dining_='floor_planks')
    return s


# ------------------------------------------------------------------ standalone build & QA entry point
def build_standalone(out_dir, fast=False):
    os.makedirs(out_dir, exist_ok=True)
    info = None
    for lite in ((True,) if fast else (False, True)):
        s, res = SH.build(shop_4_4, lite)
        parts, n = [], {}
        for part, (v, f, nn, c) in res.items():
            p = Part(f'shop_4-4{part}', 'body', 'shop', 'shop', '', v, f, nn)
            p.color, p.extras = c, dict(item=p.name)
            parts.append(p)
            n[part[1:] or 'inside'] = len(f)
        if info is None:
            info = dict(
                venue=s.venue,
                map=s.rows,
                places=s.places,
                palette=s.palette,
                hall=s.hall,
                cells=[s.W, s.H],
                floor=s.floor,
                door=None,
                stands=True,
                waist=s.waist,
            )
        info['light' if lite else 'tris'] = n
        write_glb(os.path.join(out_dir, f'4-4{"-lite" if lite else ""}.glb'), parts)
        print('4-4', 'light' if lite else 'fine', n, sum(n.values()), flush=True)
    meta = dict(
        slots=SH.SLOTS,
        palette=SH.PAL,
        blend=SH.BLEND,
        gloss=SH.GLOSS,
        venues={'corner-pizza': SH.VENUES.get('corner-pizza', {})},
        shops={'4-4': info},
    )
    with open(os.path.join(out_dir, '4-4.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(out_dir, fast=False):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, '4-4.json')))['shops']['4-4']
    W_, H_ = meta['cells']
    qa_info = dict(
        map=meta['map'],
        waist=meta['waist'],
        door=None,
        zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=True),
    )
    problems = 0
    for lite in ((True,) if fast else (True, False)):
        p = os.path.join(out_dir, f'4-4{"-lite" if lite else ""}.glb')
        if os.path.exists(p):
            line, bad = qa_shops.check((p, '4-4', qa_info, lite))
            print(line, flush=True)
            problems += bad
    print('QA', 'OK' if not problems else f'{problems} PROBLEMS', flush=True)
    return problems


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '4-4')
    fast = bool(os.environ.get('FAST'))
    build_standalone(out, fast=fast)
    if os.environ.get('QA'):
        sys.exit(1 if run_qa(out, fast=fast) else 0)
