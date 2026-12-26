"""5-3 (花間小館 / Garden Blossom Bistro): sunlit botanical conservatory dining room on the right,
warm terracotta & olive-sage kitchen on the left, separated by a straight limestone-and-oak buffet counter.
Stepped asymmetric footprint (外牆不齊平), right-wall conservatory door (12,3), ZERO indoor potted plants —
all lush flowering cherry/peach blossom trees, floral archways, rose beds & garden fountain live outside the big glass windows!
Single-screen standalone shop (13x8), built to assets/glb/shops/5-3{,-lite}.glb and 5-3.json.

    python3 art/blender/shops_9.py [outDir]     # FAST=1 for lite only
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shop_parts_4 as S
import shopkit as K
from chef_common import Part, write_glb
from dining import LIGHT, P_, Q, T, cap, disc, move, post, rect, rope, skin, slab, solid, turn
from sdf import V, smoothstep, unit
from shop_base import HIGH, LOW, Shop, ground, lawn, slabs, strip
from shopkit import Hole, TH, TOP, hang, lid, run
from shops_2 import W, bed
from shops_3 import ends
import shops as SH

VENUE = 'bay-buffet'
MAP_53 = [
    '#1=2=####L###',
    'G....#D,,,,,#',
    '=......,hth,#',
    'G....a,,,,,,E',
    'F....b,hth,,#',
    'F....c,,,,,,#',
    'C.....,,hth,#',
    '#3=CT=WD#####',
]

# Warm Botanical Orangery / Conservatory palette (clearly distinct from 5-2 pale mint lawn & 5-1 nautical blue!)
# Creamy limestone walls, dusty terracotta-rose brick & wainscot, dark bronze-olive conservatory frames, warm honey oak
PAL_53 = dict(
    wall='#f7efe0',
    wallDeep='#dfd2bc',
    wain='#c57a62',         # warm dusty terracotta-rose wainscot
    wainB='#d28a72',
    wainDeep='#965440',
    trim='#fbf7ee',
    trimDeep='#dfd5c1',
    reveal='#f0e7d6',
    cap='#5b6a56',          # dark botanical bronze-olive coping & conservatory mullions
    capDeep='#3e4a3b',
    tile='#f6f2e8',
    tileB='#e3eadc',
    grout='#bfc9b8',
    brick='#c47a5e',
    brickB='#b2694f',
    brickDeep='#8c4e39',
    mortar='#e6d7c2',
    kick='#4a4c44',
    cab='#7c9574',          # olive-sage kitchen cabinetry (richer & warmer than 5-2 pale sage)
    cabDeep='#5a7254',
    cabDoor='#8ca584',
    top='#d2a673',          # honey-oak kitchen worktop
    topDeep='#a3794b',
    wood='#b8895c',
    woodDark='#7a573c',
    woodPale='#e5c99f',
    knob='#d8ae56',
    lamp='#d5a44d',
    lampDeep='#9e742b',
    bulb='#fff2cc',
    gold='#dfb154',
    crisp='#c78644',
    ember='#dc5c3c',
    cloth='#d68779',        # dusty blossom rose accents
    red='#d62920',          # unmistakable bright red cola machine L
    petalA='#f3a9a2',       # cherry/peach blossom pink (outside!)
    petalB='#fae8bd',       # cream-gold blossom
    petalC='#e07268',       # deep coral-rose bloom
    water='#8cc4c6',        # garden stone fountain water
    waterDeep='#5f9aa0',
    slate='#48554d',
    chalk='#f6f2e7',
    rope='#d9c398',
    pot='#c67e5d',
    potDeep='#985b40',
    leaf='#769d62',
    leafDark='#4c7242',
    leafB='#95b679',
    pave='#e8dac2',         # warm conservatory limestone flagstones (dining floor!)
    paveB='#dfd0b4',
    paveDeep='#bda98b',
    road='#c8ba9f',
    roadDeep='#a6967a',
    line='#f3ecdc',
    grass='#8fae6d',
    grassDeep='#6f8e52',
    metal='#cfd4d5',
    metalDark='#959d9f',
    iron='#4c584a',         # conservatory wrought-iron dark bronze-green
)

# Distinct floor + cafe furniture colors matching the warm botanical conservatory
HALL_53 = dict(
    wood='#c99b6a',
    woodDark='#8c6544',
    woodPale='#e4c599',
    check='#b87860',
    checkDark='#8e5642',
    fabric='#c57a62',
    fabricDeep='#965440',
    cushion='#dfb154',
    tileA='#f6f2e8',        # crisp warm ivory-sage kitchen floor
    tileB='#dce5d6',
    grout='#b4c2ae',
    door='#5b6a56',         # dark bronze-olive conservatory double doors
    doorDark='#3e4a3b',
    sill='#8c6544',
    sillDeep='#5f432c',
)


# ------------------------------------------------------------------ compact solid helpers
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


def lay_on_wall(parts):
    """standing upright (z up, front -y) -> flat-drawn on a wall (y up, front +z into room)"""
    R = np.array([[1., 0., 0.], [0., 0., 1.], [0., -1., 0.]])
    return move(parts, R, (0, 0, 0))


# ------------------------------------------------------------------ interior fixtures (ZERO indoor potted plants!)
def bright_cola_machine(top=.52, w=.50, h=.42):
    """unmistakable bright true-red cola dispenser for the recessed drink alcove (9,0)L"""
    out = slab('red', rect(w, .27, .050, Q(6, 2), at=(0, .145)), top, top + h, .030, .008, mix=S.dark(top, top + .14, .35))
    out += slab('trim', rect(w + .012, .282, .052, Q(6, 2), at=(0, .145)), top + h * .58, top + h * .78, .006, .006, mix=.02)
    y = .145 - .141
    out += move(
        [S.dot('red', (0, 0), .044, .003, Q(16, 9), .02), S.dot('trim', (0, 0), .026, .005, Q(12, 7), .0)],
        S.FACE,
        (0, y, top + h * .68),
    )
    out += slab('red', rect(w - .06, .17, .032, Q(5, 2), at=(0, .148)), top + h - .005, top + h + .042, .010, .004, mix=.02)
    out += slab('metal', rect(w - .02, .185, .020, Q(3, 1), at=(0, -.080)), top, top + .024, .008, .004)
    out += [cap('metalDark', np.c_[rect(w - .06, .145, .014, 1, at=(0, -.080))(0)[0], np.full(8, top + .0245)], mix=.45)]
    for x in (-.115, .115):
        out += slab('metal', rect(.058, .070, .014, Q(3, 1), at=(x, -.012)), top + h * .38, top + h * .50, .008, .006)
        out += [post('metal', (x, -.030, top + h * .40), (x, -.030, top + h * .30), .013, .010, Q(10, 5), k=2), post('red', (x, -.046, top + h * .46), (x, -.082, top + h * .54), .008, .011, Q(8, 4), k=2)]
    out += move(S.cup(band_='red', drink=True), t=(-.115, -.070, top + .025))
    out += move(S.cup(band_='red', drink=True), t=(.115, -.070, top + .025))
    return out


def botanical_print(w=.44, h=.54, kind=0):
    """flat: framed pressed-flower / botanical illustration plaque (no text, pure graphic)"""
    out = S.framed(w, h, .022, .028, slot='woodDark', face='trim', mix=.05)
    z = .018
    # Soft cream inner mat + botanical stem & petals
    out.append(S.line('leafDark', [(0, -h * .28), (.01, h * .04), (-.02, h * .24)], .014, z + .001, .05))
    out.append(S.line('leaf', [(0, -.04), (-.09, .05)], .014, z + .001, .05))
    out.append(S.line('leaf', [(0, -.08), (.09, .01)], .014, z + .001, .05))
    cols = (('petalA', 'gold'), ('petalC', 'petalB'), ('water', 'gold'))[kind % 3]
    for dx, dy, r in ((0, h * .22, .048), (-.07, h * .14, .036), (.07, h * .12, .038)):
        out.append(S.dot(cols[0], (dx, dy), r, z + .003, Q(10, 6), .02))
        out.append(S.dot(cols[1], (dx, dy), r * .42, z + .005, Q(8, 5), .0))
    return out


def garden_menu_board(w=.66, h=.46):
    """flat: bronze-framed botanical slate menu with flower & veggie chalk emblems"""
    out = S.framed(w, h, .024, .028, slot='cap', face='slate', mix=.08)
    z = .019
    out.append(S.dot('petalA', (-w * .30, h * .26), .028, z + .002, Q(8, 6), .0))
    out.append(S.line('gold', [(-w * .18, h * .26), (w * .32, h * .26)], .026, z + .002, .02))
    for i, (yy, c) in enumerate(((.08, 'leafB'), (-.08, 'petalC'), (-.24, 'gold'))):
        out.append(S.dot(c, (-w * .30, h * yy), .024, z + .002, Q(8, 6), .0))
        out.append(S.line('chalk', [(-w * .18, h * yy), (w * .24, h * yy)], .018, z + .002, .04))
    return out


def herb_spice_shelf(w=1.10):
    """flat: warm honey-oak kitchen shelf with olive oil bottles, tomato tins, ceramic bowls & spice jars"""
    out = fbox('wood', w, .034, .18, 0, 0, .09, .08)
    for bx in (-w * .38, w * .38):
        out += fbox('cap', .030, .11, .14, bx, -.072, .07, .14)
    items = [
        (S.bottle('leafDark', .18, .025), -w * .38, .017, .095),
        (S.bottle('crisp', .16, .023), -w * .28, .017, .095),
        (S.tin('red', .045, .090), -w * .12, .017, .095),
        (S.tin('gold', .044, .082), -.01, .017, .100),
        (S.bowls(4, .052, 'trim'), w * .16, .017, .095),
        (S.jar(.036, .078, fill='leaf'), w * .32, .017, .095),
        (S.jar(.034, .072, fill='petalA'), w * .41, .017, .095),
    ]
    for p, ix, iy, iz in items:
        out += move(lay_on_wall(p), np.eye(3), (ix, iy, iz))
    return out


def drink_bar_shelf(w=.72):
    """flat: warm wood drink shelf above cola alcove (9,0)L with glassware & cordial bottles"""
    out = fbox('wood', w, .030, .15, 0, 0, .075, .08)
    for bx in (-w * .36, w * .36):
        out += fbox('gold', .024, .09, .12, bx, -.060, .06, .12)
    items = [
        (S.bottle('red', .16, .022), -w * .32, .015, .080),
        (S.bottle('gold', .15, .022), -w * .18, .015, .080),
        (S.bottle('water', .17, .022), -w * .04, .015, .080),
        (S.cup(.09, .032, 'trim', 'cloth', True), w * .16, .015, .080),
        (S.cup(.09, .032, 'trim', 'leaf', True), w * .30, .015, .080),
    ]
    for p, ix, iy, iz in items:
        out += move(lay_on_wall(p), np.eye(3), (ix, iy, iz))
    return out


def garden_sconce():
    """flat: wrought-iron bronze conservatory wall lantern with warm glowing glass"""
    out = [
        *fbox('iron', .055, .14, .018, 0, 0, .009, .14),
        *fbox('iron', .022, .022, .11, 0, .03, .055, .14),
        S.blob('bulb', (0, -.01, .11), (.038, .048, .038), Q(10, 6), Q(6, 3), low=-.3, mix=.0),
        *fbox('cap', .10, .024, .10, 0, .048, .11, .10),
    ]
    return out


def partition_column():
    """slender terracotta & dark bronze conservatory arch pillar on (5,1)# (recessed at x=5.62, z=1.36 -> clears HEAD >= 0.50m!)"""
    out = []
    # Base plinth (h = 0..0.46 < 0.56)
    out += wbox('brick', .32, .32, .44, 0, 0, .22, .12)
    out += wbox('trim', .36, .36, .045, 0, 0, .46, .06)
    # Slender dark bronze fluted conservatory post (r=0.075, well clear of walkable cols 4 & row 2!)
    out += [post('cap', (0, 0, .48), (0, 0, 1.98), .075, .068, Q(12, 8), k=2, mix=.12)]
    # Decorative brass collar rings & hanging warm conservatory globe lamp facing dining (+x)
    out += [
        S.lathe('gold', [(0, 1.48), (.092, 1.48), (.092, 1.42), (0, 1.42)], Q(12, 7), mix=.08),
        post('iron', (.06, 0, 1.45), (.28, 0, 1.45), .012, .012, Q(6, 4), k=2),
        S.blob('bulb', (.26, 0, 1.34), (.064, .064, .076), Q(12, 7), Q(6, 4), low=-.3, mix=.0),
        S.lathe('cap', [(0, 1.44), (.072, 1.42), (.088, 1.39), (.072, 1.39)], Q(12, 7), (.26, 0, 0), mix=.10),
    ]
    return out


# ------------------------------------------------------------------ bespoke garden conservatory floor & buffet counter
def botanical_buffet_counter(s):
    """straight limestone & bronze-slatted buffet counter on col 5, rows 3..5 (a,b,c) with rounded ends & brass guard rail"""
    O = s.counter([(5.02, 3.04, .14), (5.98, 3.04, .14), (5.98, 5.96, .14), (5.02, 5.96, .14)], body='wain', front='wainB', top='trim')
    s.solid += K.slats(O, .064, TOP - .062, .034, pitch=.115, slot='top', gap=.008)
    # Brass tray rail along guest-facing right edge (x = 5.99, h = 0.42 < 0.56!)
    a, b = s.xy(6.02, 3.22), s.xy(6.02, 5.78)
    s.solid.append(post('gold', (a[0], a[1], .44), (b[0], b[1], .44), .010, .010, Q(8, 4), k=2, mix=.06))
    for zz in (3.30, 4.50, 5.70):
        p0, p1 = s.xy(5.96, zz), s.xy(6.02, zz)
        s.solid.append(post('gold', (p0[0], p0[1], .44), (p1[0], p1[1], .44), .008, .008, Q(6, 4), k=2))
    # 3 recessed stainless buffet warming pans at (5,3)a, (5,4)b, (5,5)c
    for zz in (3.5, 4.5, 5.5):
        s.put(S.pan(.48, .36), 5.5, zz, TOP, 90)


def conservatory_dining_floor(s):
    """custom warm limestone flagstone floor for the right garden dining room (cols 6..12, rows 1..6),
    with terracotta-and-sage diamond corner inlays, floral entrance medallion at (11.2, 3.5),
    and a dark oak threshold strip separating kitchen tiles from dining flagstones!"""
    z = .0004
    rng = np.random.default_rng(53)
    gap = .008
    # Flagstone tiles across dining zone cols 6..12, rows 0..7 (clipped cleanly inside walls!)
    for c in range(6, 13):
        for r in range(0, 7):
            if r == 0 and c != 9:
                continue
            if c == 12 and r not in (1, 2, 3, 4, 5, 6):
                continue
            a, b = s.xy(c, r + 1), s.xy(c + 1, r)
            # Clip slightly to stay strictly inside dining walls (z >= 0.58 except alcoves, x <= 12.84)
            x0, x1 = a[0] + gap, min(b[0] - gap, s.xy(12.84, 0)[0])
            y0, y1 = a[1] + gap, b[1] - gap
            if r == 0:
                y1 = min(y1, s.xy(0, .00)[1])
            elif r == 1:
                y1 = min(y1, s.xy(0, .58)[1] if c >= 6 else y1)
            if x1 - x0 < .08 or y1 - y0 < .08:
                continue
            slot = 'pave' if (c + r) % 2 == 0 else 'paveB'
            s.solid.append(S.quad(slot, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], (0, 0, 1), rng.uniform(0, .14)))

    # Botanical diamond corner accents at grid intersections inside dining room (z = 0.0020)
    zd = .0020
    dr = .072
    for c in range(7, 12):
        for r in range(2, 7):
            cx, cy = s.xy(c, r)
            col = 'wain' if (c + r) % 2 == 0 else 'cab'
            s.solid.append(S.quad(col, [(cx, cy - dr, zd), (cx + dr, cy, zd), (cx, cy + dr, zd), (cx - dr, cy, zd)], (0, 0, 1), .08))

    # Perimeter terracotta-bronze framing band around the dining conservatory floor (z = 0.0018)
    w = .085
    ring = [(6.25, 1.15), (11.82, 1.15), (11.82, 6.82), (6.25, 6.82), (6.25, 1.15)]
    for pa_, pb_ in zip(ring, ring[1:]):
        pa, pb = s.xy(*pa_), s.xy(*pb_)
        d = unit((pb - pa)[None])[0]
        n = np.array([-d[1], d[0]]) * (w / 2)
        s.solid.append(S.quad('wain', [(*(pa - n), .0018), (*(pb - n), .0018), (*(pb + n), .0018), (*(pa + n), .0018)], (0, 0, 1), .12))

    # Floral blossom mosaic welcome medallion right inside the right entrance door (11.35, 3.5)
    mx, my = s.xy(11.35, 3.5)
    med = [
        S.ring2('cap', (0, 0), .36, .036, .0028, n=Q(24, 14), mix=.12),
        S.dot('trim', (0, 0), .32, .0022, Q(20, 12), .04),
        S.dot('gold', (0, 0), .09, .0042, Q(12, 8), .04),
    ]
    for i in range(6):
        ang = i * math.tau / 6
        px, py = math.cos(ang) * .18, math.sin(ang) * .18
        med.append(S.dot('cloth' if i % 2 == 0 else 'petalA', (px, py), .088, .0034, Q(10, 6), .06))
    s.solid += move(med, np.eye(3), (mx, my, 0))

    # Crisp dark-oak threshold strip separating kitchen ceramic tiles (col 5) from conservatory flagstones (col 6)
    for z0, z1 in ((1.98, 3.04), (5.96, 7.02)):
        pa, pb = s.xy(6.00, z0), s.xy(6.00, z1)
        s.solid.append(S.quad('woodDark', [(pa[0] - .048, pb[1], .0026), (pa[0] + .048, pb[1], .0026), (pa[0] + .048, pa[1], .0026), (pa[0] - .048, pa[1], .0026)], (0, 0, 1), .12))

    # Kitchen terracotta floor border framing the left kitchen floor (clearly distinct from dining floor!)
    k_ring = [(1.14, 1.14), (4.86, 1.14), (4.86, 6.86), (1.14, 6.86), (1.14, 1.14)]
    for pa_, pb_ in zip(k_ring, k_ring[1:]):
        pa, pb = s.xy(*pa_), s.xy(*pb_)
        d = unit((pb - pa)[None])[0]
        n = np.array([-d[1], d[0]]) * .042
        s.solid.append(S.quad('cabDeep', [(*(pa - n), .0020), (*(pb - n), .0020), (*(pb + n), .0020), (*(pa + n), .0020)], (0, 0, 1), .10))


# ------------------------------------------------------------------ hero outdoor garden: flowering trees, floral arch & stone fountain (ALL flowers outside!)
def blossom_tree(h=1.55, r=.52, seed=1, petal='petalA'):
    """lush flowering fruit/cherry blossom tree with warm bark trunk, leafy crown & clusters of pink/cream blossoms"""
    rng = np.random.default_rng(seed)
    out = [
        S.lathe('woodDark', [(.055, h * .54), (.072, h * .24), (.095, .0), (0, .0)], Q(10, 6), mix=.30),
    ]
    # Layered leafy + blossom canopy puffs
    for dx, dy, dz, rr, sl in (
        (0, 0, h * .76, r * .88, 'leaf'),
        (-.24, .14, h * .66, r * .66, 'leafB'),
        (.26, -.10, h * .68, r * .64, 'leaf'),
        (.04, .22, h * .82, r * .62, petal),
        (-.18, -.16, h * .78, r * .58, petal),
        (.20, .12, h * .74, r * .55, 'petalB'),
        (0, -.04, h * .92, r * .52, petal),
    ):
        out.append(S.blob(sl, (dx, dy, dz), (rr, rr * .92, rr * .74), Q(12, 7), Q(6, 4), low=-.5, mix=.06))
    # Bright blossom dots crowning canopy
    for i in range(Q(12, 7)):
        ang = rng.uniform(0, math.tau)
        rad = rng.uniform(.10, r * .85)
        zz = h * .76 + rng.uniform(-.08, r * .46)
        out.append(S.blob(('petalA', 'petalB', 'petalC')[i % 3], (math.cos(ang) * rad, math.sin(ang) * rad, zz), (.058, .058, .048), Q(7, 5), Q(4, 3), low=-1, mix=.02))
    return out


def flower_arch_pergola(w=1.36, h=1.56):
    """HERO PROP: lush dark-bronze garden flower arch pergola draped in climbing roses & blossoms over the right entrance walkway"""
    out = []
    for sx in (-1, 1):
        # Twin trellis posts on each side
        for sy in (-.14, .14):
            out.append(post('cap', (sx * w / 2, sy, 0), (sx * w / 2, sy, h - .26), .026, .024, Q(7, 4), k=2, mix=.12))
        for rz in (.30, .66, 1.02):
            out.append(post('cap', (sx * w / 2, -.14, rz), (sx * w / 2, .14, rz), .016, .016, Q(6, 4), k=2))
    # Curved arched timber/iron canopy ribs
    n_arc = Q(12, 7)
    a = np.linspace(0, math.pi, n_arc)
    for sy in (-.14, .14):
        pts = np.c_[np.cos(a) * (w / 2), np.full(n_arc, sy), h - .26 + np.sin(a) * .36]
        out.append(rope('cap', pts, np.repeat(V(0, 1, 0)[None], n_arc, 0), .024, Q(6, 4), False))
    # Climbing foliage & abundant pink/coral/cream flowers climbing up the arch!
    for i in range(Q(11, 7)):
        t = i / (Q(11, 7) - 1)
        ang = math.pi * t
        ax, az = math.cos(ang) * (w / 2 + .02), h - .26 + math.sin(ang) * .38
        out.append(S.blob('leaf' if i % 2 == 0 else 'leafB', (ax, .0, az), (.14, .18, .12), Q(8, 5), Q(4, 3), low=-.5, mix=.08))
        out.append(S.blob(('petalA', 'petalC', 'petalB')[i % 3], (ax, -.10 if i % 2 else .10, az + .06), (.078, .078, .066), Q(7, 5), Q(4, 3), low=-.8, mix=.02))
    for sx in (-1, 1):
        for bz in (.48, .88):
            out.append(S.blob('leafB', (sx * (w / 2 + .04), 0, bz), (.13, .16, .14), Q(8, 5), Q(4, 3), low=-.5, mix=.08))
            out.append(S.blob('petalA' if sx < 0 else 'petalC', (sx * (w / 2 + .06), -.08, bz + .04), (.072, .072, .062), Q(7, 5), Q(4, 3), low=-.8, mix=.02))
    return out


def stone_garden_fountain(r=.44):
    """tiered limestone garden fountain with vivid turquoise water basin & bubbling spout in front-right garden courtyard"""
    out = [
        S.lathe('trimDeep', [(0, .18), (r, .18), (r + .035, .20), (r + .035, .0), (0, .0)], Q(22, 12), mix=.16),
        S.dot('water', (0, 0), r - .03, .204, Q(20, 12), .05),
        S.ring2('trim', (0, 0), r * .55, .022, .207, n=Q(16, 10), mix=.0),
        S.lathe('trim', [(0, .58), (.07, .56), (.18, .52), (.06, .45), (.085, .19), (0, .19)], Q(16, 10), mix=.10),
        S.dot('water', (0, 0), .13, .530, Q(12, 8), .04),
        S.blob('water', (0, 0, .61), (.062, .062, .042), Q(10, 6), Q(5, 3), low=-.4, mix=.02),
    ]
    return out


def garden_53(s):
    """lush flower garden wrapping the conservatory: flowering blossom trees, flower arch at right entrance,
    tiered stone fountain & blooming beds in front-right courtyard, stepping-stone garden path, ZERO indoor plants!"""
    z = -.009
    wx, wy = s.W / 2 * T, s.H / 2 * T
    # Wide sunlit garden lawn (zero voids on all 4 phones & tablet!)
    gx, gy = np.linspace(-10.5, 10.5, Q(33, 17)), np.linspace(-7.5, 9.5, Q(25, 13))
    near = lambda v: np.clip(1 - np.hypot(np.maximum(np.abs(v[:, 0]) - wx, 0), np.maximum(np.abs(v[:, 1]) - wy, 0)) / 1.4, 0, 1)
    s.out.append(skin('grass', np.array([[(x, y, z) for x in gx] for y in gy]), np.tile(V(0, 0, 1), (len(gy), len(gx), 1)), lambda v: np.clip(.28 * near(v) + .08, 0, 1), False))

    B = lambda parts, x, zz, yaw=0, h=z: s.put(parts, x, zz, h, yaw, 'out')

    # Warm limestone garden terrace around right entrance & front-right courtyard (8..13, 7..9)
    s.out.append(ground(s, 'paveDeep', [(7.8, 7.0), (14.8, 7.0), (14.8, 9.2), (7.8, 9.2)], z + .001, mix=.22))
    s.out += slabs(s, [(13.15, 1.5), (13.15, 7.25), (8.2, 7.25)], .52, z + .005, .48, 0.0, seed=53)
    # Garden stepping-stone path leading out from the right entrance door (12,3)E through the flower arch!
    for i, (x, zz) in enumerate(((13.45, 3.50), (14.25, 3.55), (15.05, 3.45), (15.85, 3.60))):
        B(S.stepping(6, .24, 'trimDeep'), x, zz, i * 35)

    # HERO PROPS: Flower Arch Pergola framing right entrance + Blooming Blossom Trees visible right through all conservatory windows!
    B(flower_arch_pergola(1.36, 1.52), 13.78, 3.50, 90)
    B(blossom_tree(1.52, .56, seed=1, petal='petalA'), 14.05, 1.55)
    B(blossom_tree(1.48, .54, seed=2, petal='petalC'), 13.95, 5.75)
    B(blossom_tree(1.32, .56, seed=3, petal='petalA'), 7.45, -.58)
    B(blossom_tree(1.28, .52, seed=4, petal='petalC'), 11.15, -.52)
    B(blossom_tree(1.45, .54, seed=5, petal='petalA'), -1.10, 5.45)
    B(blossom_tree(1.42, .50, seed=6, petal='petalB'), -1.08, 1.45)

    # Tiered stone fountain + low curved flowerbeds in the sunlit front-right garden courtyard (8.5..12.6, 7.6..8.9)
    B(stone_garden_fountain(.42), 10.65, 8.15)
    bed(s, 8.95, 7.95, 1.35, 0, 11, z + .004)
    bed(s, 12.25, 7.95, 1.35, 0, 12, z + .004)
    # Lush flowerbeds directly outside every window so flowers pour up to the glass!
    bed(s, 7.45, .05, 1.90, 0, 1, z + .004)
    bed(s, 11.20, .05, 1.45, 0, 2, z + .004)
    bed(s, 2.50, -.75, 2.30, 0, 3, z + .004)
    bed(s, -.72, 2.50, 1.80, 90, 4, z + .004)
    bed(s, -.72, 5.55, 1.60, 90, 5, z + .004)
    bed(s, 13.55, 2.15, 1.25, 90, 6, z + .004)
    bed(s, 13.55, 4.95, 1.25, 90, 7, z + .004)

    # Low garden hedges & wooden garden bench outside
    B(S.hedge(3.8, .30, .38, seed=3), 3.6, -2.0)
    B(S.hedge(3.6, .30, .38, seed=6), 10.2, -2.1)
    B(S.bench(.95), 4.2, 8.85, 0)
    B(S.street_lamp(1.55), 13.35, 7.55, 0)
    B(S.easel(.58, .36), 13.45, 4.55, -72)

    # Scattered blossom petals / daisies on the lawn
    rng = np.random.default_rng(530)
    for i in range(Q(24, 14)):
        x, y = rng.uniform(-9.0, 9.2), rng.uniform(-5.2, 6.2)
        if s.inside((x, y)) > -.55:
            continue
        s.out.append(S.dot(('petalA', 'petalB', 'petalC')[i % 3], (x, y), .030, z + .012, 6, 0))


# ------------------------------------------------------------------ main shop builder: 5-3 花間小館
def shop_5_3():
    """5-3 花間小館 (Garden Blossom Bistro): stepped asymmetric botanical conservatory (right) + kitchen (left),
    straight limestone buffet counter, bespoke limestone/mosaic dining floor vs ceramic kitchen floor,
    ZERO indoor potted plants — blooming trees, flower arch, and stone fountain right outside big conservatory windows!"""
    X, z_din = 12.866, .58
    # Open clockwise from right-wall doorway (12,3)E: (X, 4.10) -> front -> left kitchen -> stepped back -> alcove (9,0)L -> right conservatory -> (X, 2.90)
    pts = [
        (X, 4.10, 0),       # 0: right wall south of door -> (X, 6.25)
        (X, 6.25, 0),       # 1: lower-right chamfer -> (12.05, 7.03)
        (12.05, 7.03, 0),   # 2: front-right low conservatory wall -> (8.03, 7.03)
        (8.03, 7.03, 0),    # 3: step down to kitchen front row 7 -> (8.03, 8.03)
        (8.03, 8.03, 0),    # 4: front-left kitchen low wall -> (.97, 8.03)
        (.97, 8.03, 0),     # 5: bottom-left kitchen chamfer -> (-.03, 7.03)
        (-.03, 7.03, 0),    # 6: left kitchen wall -> (-.03, -.03)
        (-.03, -.03, 0),    # 7: back kitchen wall -> (5.03, -.03)
        (5.03, -.03, 0),    # 8: step back into dining conservatory -> (5.26, z_din)
        (5.26, z_din, 0),   # 9: back dining left conservatory wall -> (8.97, z_din)
        (8.97, z_din, 0),   # 10: left cheek of drink alcove (9,0)L -> (8.97, -.03)
        (8.97, -.03, 0),    # 11: back of drink alcove -> (10.03, -.03)
        (10.03, -.03, 0),   # 12: right cheek of drink alcove -> (10.03, z_din)
        (10.03, z_din, 0),  # 13: back dining right conservatory wall -> (12.15, z_din)
        (12.15, z_din, 0),  # 14: upper-right botanical chamfer -> (X, 1.38)
        (X, 1.38, 0),       # 15: right wall north of door -> (X, 2.90)
        (X, 2.90, 0),
    ]

    s = Shop(
        '5-3',
        VENUE,
        MAP_53,
        pts,
        lambda x, z: np.full(np.shape(z), HIGH),
        dict(front='door_bay', cell=[12, 3], yaw=-90),
        dict(plates=[[6, 1], [7, 7]], wash=[6, 7], washed=[5, 7]),
        PAL_53,
    )
    s.hall = HALL_53
    g = lambda i: s.seg[(i, 'line')]

    # ================= RIGHT CONSERVATORY WALL g(0), g(1), g(14), g(15) — 「花架拱門迎賓牆」 =================
    # Warm timber vertical boards + bronze conservatory mullion arch windows (NO subway tiles!)
    cons_wall = dict(low=('board', .44), high='wall', rail='cap', base='trimDeep')
    p = g(0)
    h_r1 = Hole(s.u(p, X, 5.20), 1.10, .48, 1.62, .24, (2, 2), 'cap')
    s.wall(p, holes=[h_r1], **cons_wall)
    s.sun(p, h_r1, (.58, .12))

    p = g(1)
    s.wall(p, None, base=False, outer='wain', tall=LOW, coping='cap')

    p = g(14)
    s.wall(p, holes=[], **cons_wall)
    s.solid += hang(p, botanical_print(.40, .48, kind=0), p.L * .50, 1.06)

    p = g(15)
    h_r2 = Hole(s.u(p, X, 2.14), .88, .48, 1.58, .20, (2, 2), 'cap')
    s.wall(p, holes=[h_r2], **cons_wall)
    s.solid += hang(p, garden_sconce(), s.u(p, X, 2.74), 1.24)
    s.sun(p, h_r2, (.55, .10))

    # ================= BACK CONSERVATORY WALL & DRINK ALCOVE g(9)..g(13) — 「玻璃花房飲品吧牆」 =================
    # Warm exposed brick + big arched greenhouse glass windows looking out at blooming blossom trees!
    brick_cons = dict(low=('brick', .48), high='wall', rail='trim', base=False)
    p = g(9)
    h_bd1 = Hole(s.u(p, 7.45, z_din), 1.64, .52, 1.62, .26, (3, 2), 'cap')
    s.wall(p, holes=[h_bd1], **brick_cons)
    s.solid += hang(p, botanical_print(.40, .48, kind=1), s.u(p, 5.95, z_din), 1.06)
    s.sun(p, h_bd1, (.58, .08))

    # Recessed cola alcove (9,0)L
    s.wall(g(10), low=None, high='wall', tile=('subway', .50, 1.35), base=False)
    p = g(11)
    s.wall(p, low=None, high='wall', tile=('subway', .50, 1.35), base=False)
    s.solid += hang(p, drink_bar_shelf(.68), p.L * .50, 1.08)
    s.wall(g(12), low=None, high='wall', tile=('subway', .50, 1.35), base=False)

    p = g(13)
    h_bd2 = Hole(s.u(p, 11.10, z_din), 1.18, .52, 1.60, .22, (2, 2), 'cap')
    s.wall(p, holes=[h_bd2], **brick_cons)
    s.sun(p, h_bd2, (.58, .08))

    # Stepped transition wall g(8)
    s.wall(g(8), low=('brick', .48), high='wall', rail='trim', base=False)

    # ================= BACK KITCHEN WALL g(7) — 「鮮蔬備料牆」 =================
    p = g(7)
    h_bk = Hole(s.u(p, 2.55, -.03), 1.56, .62, 1.54, .0, (3, 2), 'wood')
    s.wall(p, low=None, high='wall', tile=('subway', .48, 1.24), holes=[h_bk], base=False)
    s.solid += hang(p, garden_menu_board(.66, .46), s.u(p, 4.30, -.03), 1.06)
    s.solid += hang(p, S.clock(.115), s.u(p, 1.02, -.03), 1.16)
    s.solid += hang(p, S.rail(.64, [(-.22, S.tool('ladle')), (0, S.tool('turner', .23)), (.22, S.tool('whisk', .23))]), s.u(p, 1.02, -.03), .84)

    # ================= LEFT KITCHEN WALL g(6) — 「鐵藝香料煎炸牆」 =================
    # White subway tiles + bronze exhaust hood + copper pans + oak spice shelf + 1 large rectangular kitchen garden window
    p = g(6)
    h_lk = Hole(s.u(p, -.03, 5.55), 1.24, .60, 1.56, .0, (3, 2), 'wood')
    s.wall(p, low=None, high='wall', tile=('subway', .48, 1.26), holes=[h_lk], base=False)
    s.solid += hang(p, S.hood(1.48, .56, .28), s.u(p, -.03, 2.00), 1.16)
    s.solid += hang(p, herb_spice_shelf(1.06), s.u(p, -.03, 3.85), .98)
    s.solid += hang(p, S.hanging_pans(.88, 4, seed=3), s.u(p, -.03, 3.85), 1.44)
    s.sun(p, h_lk, (.52, .12))

    # ================= FRONT LOW WALLS g(2)..g(5) =================
    # Front-right conservatory low wall g(2) gets low glazed botanical screen so diners look straight out at the stone fountain!
    s.wall(g(2), None, base=False, outer='wain', tall=.22, coping='trim')
    s.screen(g(2), .238, .54, 4, 'cap')
    for q in (g(3), g(4), g(5)):
        s.wall(q, None, base=False, outer='wain', tall=LOW, coping='cap')
    s.clad([g(1), g(2), g(3), g(4), g(5)], .0, .20, 'board', seed=5, slot='wainDeep')

    # Doorway lintel & top timber beam
    s.lintel(1.24)
    s.band([g(0), g(6), g(7), g(9), g(13), g(14), g(15)], 1.76, 'cap')
    eq = .080 / T
    ends(s, ((-.03 - eq, 7.03), (X + eq, 6.25)), slot='cap')
    # Corner posts capping both ends of the front-right low glazed screen g(2) (matching 5-2: h=0.55 < 0.56 HEAD threshold)
    s.put(S.pillar(.55, .16, 'cap', foot=False), 8.03 + .03, 7.03 + eq)
    s.put(S.pillar(.55, .16, 'cap', foot=False), 12.05 + .03, 7.03 + eq)

    # ================= COUNTERS & STATIONS (100% MATCHING MAP_53) =================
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

    # Back kitchen counters row 0: (1,0)1, (2,0)=, (3,0)2, (4,0)=
    bench(1, 0, 5, 1, 't', 'b', r=.05)
    # Left kitchen counters: (0,2)= and (0,6)C (G at (0,1),(0,3) and F at (0,4),(0,5) are whole pieces!)
    bench(0, 2, 1, 3, 'l', 'r', r=.05)
    bench(0, 6, 1, 7, 'l', 'r', r=.05)
    # Front kitchen counters row 7: (1..3, 7) [3, =, C], gap at (4,7)T, (5,7)=, gap at (6,7)W, (7,7)D
    bench(1, 7, 4, 8, 'b', 't', r=.05)
    bench(5, 7, 6, 8, 'b', 't', r=.05)
    bench(7, 7, 8, 8, 'b', 't', r=.05)
    # Upper plate rack counter (6,1)D
    bench(6, 1, 7, 2, '', 'b', r=.06)
    # Recessed cola alcove counter (9,0)L + bright unmistakable red cola machine!
    bench(9, 0, 10, 1, 'lrt', 'b', r=.04)
    s.put(bright_cola_machine(), 9.5, .44, 0, 0)

    # Straight bespoke limestone-and-oak buffet counter separating kitchen & dining: (5,3)a, (5,4)b, (5,5)c
    botanical_buffet_counter(s)

    # ================= NON-COUNTER '#' CORNERS (ZERO INDOOR PLANTS!) =================
    # (5,1)# partition conservatory column (recessed safely at x=5.62, z=1.36 -> clears HEAD >= 0.50m!)
    s.put(partition_column(), 5.62, 1.36, 0.0, 0)
    # (0,0)# back-left kitchen corner step with flour sacks & wooden crate
    s.step([(-.02, -.02, 0), (1.0, -.02, 0), (1.0, 1.0, 0), (-.02, 1.0, 0)], .10, 'brickB', 'brick')
    s.put(S.sack(.95, full='trim'), .42, .46, .10)
    s.put(S.tins(3), .74, .28, .10, 18)
    # (0,7)# front-left kitchen corner step with drink crates & copper oil can (NO plant!)
    s.step([(-.02, 7.0, 0), (1.0, 7.0, 0), (1.0, 8.02, 0), (.97, 8.02, 0), (-.02, 7.03, 0)], .10, 'brickB', 'brick')
    s.put(S.crate(.34, .24, .18, fill='bottle', seed=3), .52, 7.36, .10, 32)
    s.put(S.oil_can('gold', .14, .10, .20), .78, 7.22, .10, -15)

    # Low cushioned botanical window-bench along right conservatory wall inside (12,4..6)# (strictly x >= 12.22 -> clears HEAD!)
    s.step([(12.24, 4.35, 0), (X - .01, 4.35, 0), (X - .01, 6.18, 0), (12.24, 6.18, 0)], .26, 'woodDark', 'woodPale')
    s.solid += S.cushion(g(0), s.u(g(0), X, 4.48), s.u(g(0), X, 6.04), .26, .035, .40, slot='cloth', mix=.08)
    s.solid += hang(g(0), lay_on_wall(S.pillow('trim', .16)), s.u(g(0), X, 4.86), .30, .09)
    s.solid += hang(g(0), lay_on_wall(S.pillow('gold', .16)), s.u(g(0), X, 5.66), .30, .09)

    # Warm brass-and-woven conservatory pendant lamps + fairy string lights hugging the back conservatory wall (0% SIGHT occlusion!)
    for x, z in ((2.6, .65), (7.45, .86), (11.10, .86)):
        s.put(S.lamp_woven(1.32, .155), x, z)
    s.solid += S.garland((*s.xy(5.9, .78), 1.52), (*s.xy(11.7, .78), 1.52), 9, .10)

    # ================= BESPOKE FLOORS & OUTDOOR FLOWER GARDEN =================
    garden_53(s)
    conservatory_dining_floor(s)
    # Kitchen uses ceramic tiles ('k'); dining uses bespoke limestone flagstones + diamond inlays (' ' so tiled doesn't overwrite!)
    mask = [
        ' kkkk        ',
        'kkkkk        ',
        'kkkkkk       ',
        'kkkkkk       ',
        'kkkkkk       ',
        'kkkkkk       ',
        'kkkkkk       ',
        ' kkkkkkk     ',
    ]
    s.tiled(mask, kitchen='floor_kitchen', dining_='floor_boards')
    return s


# ------------------------------------------------------------------ standalone build & QA entry point
def build_standalone(out_dir, fast=False):
    os.makedirs(out_dir, exist_ok=True)
    info = None
    for lite in ((True,) if fast else (False, True)):
        s, res = SH.build(shop_5_3, lite)
        parts, n = [], {}
        for part, (v, f, nn, c) in res.items():
            p = Part(f'shop_5-3{part}', 'body', 'shop', 'shop', '', v, f, nn)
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
                door=s.door,
                waist=s.waist,
            )
        info['light' if lite else 'tris'] = n
        write_glb(os.path.join(out_dir, f'5-3{"-lite" if lite else ""}.glb'), parts)
        print('5-3', 'light' if lite else 'fine', n, sum(n.values()), flush=True)
    meta = dict(
        slots=SH.SLOTS,
        palette=SH.PAL,
        blend=SH.BLEND,
        gloss=SH.GLOSS,
        venues={'bay-buffet': SH.VENUES.get('bay-buffet', {})},
        shops={'5-3': info},
    )
    with open(os.path.join(out_dir, '5-3.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(out_dir, fast=False):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, '5-3.json')))['shops']['5-3']
    W_, H_ = meta['cells']
    qa_info = dict(
        map=meta['map'],
        waist=meta['waist'],
        door=meta['door'],
        zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=False),
    )
    problems = 0
    for lite in ((True,) if fast else (True, False)):
        p = os.path.join(out_dir, f'5-3{"-lite" if lite else ""}.glb')
        if os.path.exists(p):
            line, bad = qa_shops.check((p, '5-3', qa_info, lite))
            print(line, flush=True)
            problems += bad
    print('QA', 'OK' if not problems else f'{problems} PROBLEMS', flush=True)
    return problems


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '5-3')
    fast = bool(os.environ.get('FAST'))
    build_standalone(out, fast=fast)
    if os.environ.get('QA'):
        sys.exit(1 if run_qa(out, fast=fast) else 0)
