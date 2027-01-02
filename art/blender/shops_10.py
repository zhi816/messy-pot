"""5-4 (燈籠夜席 / Lantern Night Pavilion): cruciform old timber evening house (十字形老屋).
Upper-center kitchen with cool twilight-slate ceramic tiles; left & right dining wings + lower hall
with bespoke warm honey-cedar floorboards, walnut gallery borders, golden entry medallion & geometric carpet inlay.
Left doorway (0,3)E, deep walnut timber columns, warm rice-paper stucco, shoji lattice windows,
rows of glowing amber & persimmon paper lanterns (一排紙燈籠), and a warm lantern-lit dusk stone alley outside!
ZERO red brick or red-white awnings (distinct from 1-6).
Single-screen standalone shop (13x9), built to assets/glb/shops/5-4{,-lite}.glb and 5-4.json.

    python3 art/blender/shops_10.py [outDir]     # FAST=1 for lite only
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
from shops_2 import W
from shops_3 import ends
import shops as SH

VENUE = 'bay-buffet'
MAP_54 = [
    '##=1C2=3YT=##',
    '#F.........G#',
    '##F.......G##',
    'E,,,.....,,,=',
    '=,h,CabcD,h,=',
    '=,t,,,,,,,t,=',
    '#,h,,hth,,h,#',
    '#,,,,,,,,,,,#',
    '####==##=W###',
]

# Evening Timber & Paper-Lantern Pavilion palette:
# Bright, crisp, warm-lit interior (dishes & guests read effortlessly!) contrasted against a cool twilight-indigo dusk alley with warm amber lantern pools!
# NO red brick, NO red-white striped awning (100% distinct from 1-6!)
PAL_54 = dict(
    wall='#f3ead8',         # warm rice-paper cream stucco
    wallDeep='#d8cbb2',
    wain='#6e4e38',         # deep walnut cedar wainscoting
    wainB='#7e5b42',
    wainDeep='#4d3525',
    trim='#fbf5e8',
    trimDeep='#dcd0ba',
    reveal='#ede3cf',
    cap='#4b3324',          # deep dark walnut coping & timber beams
    capDeep='#332116',
    tile='#f0eadb',
    tileB='#d8e0e6',
    grout='#aab6c0',
    brick='#7b6654',        # warm smoked cedar-stone accent (never red brick!)
    brickB='#685545',
    brickDeep='#4d3e32',
    mortar='#d6c9b4',
    kick='#3e3632',
    cab='#587084',          # muted indigo-slate lacquer kitchen cabinets
    cabDeep='#3e5466',
    cabDoor='#688296',
    top='#ca9c68',          # warm honey-cedar worktops
    topDeep='#996f43',
    wood='#9e704a',         # roasted oak / cedar
    woodDark='#5c3e2b',     # deep walnut timber posts & lattice frames
    woodPale='#ddb989',     # warm cedar floorboards (dining!)
    knob='#e0b252',
    lamp='#df8848',         # warm amber lantern glow shade
    lampDeep='#a85b2c',
    bulb='#ffebb0',         # warm golden lantern light
    gold='#e2b250',
    crisp='#c88442',
    ember='#e06c3c',
    cloth='#465f77',        # traditional muted indigo noren/fabric
    red='#d45a3e',          # warm vermilion-persimmon lantern accent
    petalA='#f0b984',       # warm amber lantern tint
    petalB='#fbe9bf',       # cream-gold paper lantern
    petalC='#dc7248',       # persimmon paper lantern
    water='#6f95ad',        # dusk indigo accents
    waterDeep='#496982',
    slate='#384757',        # evening indigo chalkboard / timber panel
    chalk='#f6f0e2',
    rope='#d6bc8e',
    pot='#8a644b',
    potDeep='#604432',
    leaf='#637d58',         # evening muted pine/bamboo foliage outside
    leafDark='#3e553b',
    leafB='#7c966a',
    pave='#6d798b',         # cool twilight-indigo cobblestone alley outside
    paveB='#606c7e',
    paveDeep='#4a5464',
    road='#485263',         # twilight alley lane
    roadDeep='#384050',
    line='#9aa4b2',
    grass='#526856',        # dusk moss/garden ground
    grassDeep='#3c4f42',
    metal='#c5cccf',
    metalDark='#8d969a',
    iron='#3e4144',
)

HALL_54 = dict(
    wood='#b8895b',
    woodDark='#725036',
    woodPale='#dfc094',
    check='#587084',
    checkDark='#3e5466',
    fabric='#465f77',
    fabricDeep='#304457',
    cushion='#e2b250',
    tileA='#f0eadc',        # crisp warm-ivory × twilight-slate kitchen tiles
    tileB='#cfd9e1',
    grout='#9ca8b4',
    door='#6a4630',         # warm roasted-walnut timber alley entrance door (NO lifebuoy!)
    doorDark='#462d1e',
    sill='#725036',
    sillDeep='#4d3525',
    roof='#4b3324',
    roofDark='#332116',
    lantern='#ffebb0',
    lanternDeep='#e08642',
    mat='#465f77',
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
    R = np.array([[1., 0., 0.], [0., 0., 1.], [0., -1., 0.]])
    return move(parts, R, (0, 0, 0))


# ------------------------------------------------------------------ hero prop: glowing paper lanterns & dusk stone lanterns
def paper_lantern(r=.115, h=.195, slot='bulb', cap_slot='woodDark'):
    """standing glowing ribbed paper lantern suspended from origin z=0 down to -h (zero open backfaces!)"""
    out = [
        S.blob(slot, (0, 0, -h * .50), (r, r, h * .48), Q(14, 8), Q(7, 4), low=-1, mix=.0),
        S.lathe(cap_slot, [(0, -.01), (r * .52, -.01), (r * .56, -.035), (0, -.035)], Q(12, 7), mix=.12),
        S.lathe(cap_slot, [(0, -h + .035), (r * .54, -h + .035), (r * .48, -h + .005), (0, -h + .005)], Q(12, 7), mix=.12),
        post('gold', (0, 0, -h + .005), (0, 0, -h - .055), .010, .014, Q(6, 4), k=2, mix=.06),
    ]
    # Horizontal bamboo rib rings
    for zz in (-h * .30, -h * .50, -h * .70):
        rr = r * (.96 if abs(zz + h * .50) < .01 else .88)
        out.append(S.lathe(cap_slot, [(rr + .003, zz + .005), (rr + .003, zz - .005)], Q(14, 8), mix=.15))
    return out


def lantern_row(s, cx0, cz0, cx1, cz1, z_hi=1.68, n=5, sag=.07, r=.105, h=.185, to='solid'):
    """HERO PROP: draped walnut cord & row of glowing warm amber/persimmon/ivory paper lanterns (一排紙燈籠)"""
    a, b = s.xy(cx0, cz0), s.xy(cx1, cz1)
    t = np.linspace(0, 1, Q(14, 8))
    pts = np.c_[a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z_hi - sag * 4 * t * (1 - t)]
    out = [rope('woodDark', pts, np.tile(V(0, 0, 1), (len(pts), 1)), .010, Q(6, 4), mix=.12)]
    colors = ('bulb', 'petalC', 'petalB', 'bulb', 'petalA')
    for i in range(n):
        u = (i + .5) / n
        px = a[0] + (b[0] - a[0]) * u
        py = a[1] + (b[1] - a[1]) * u
        pz = z_hi - sag * 4 * u * (1 - u)
        out.append(post('woodDark', (px, py, pz), (px, py, pz - .05), .006, .006, Q(5, 4), k=2))
        out += move(paper_lantern(r, h, colors[i % len(colors)]), np.eye(3), (px, py, pz - .04))
    getattr(s, to).extend(out)


def stone_lantern(h=.86):
    """standing carved dusk stone garden lantern with warm glowing fire-box & soft light pool on the cobblestones"""
    out = [
        *wbox('paveDeep', .30, .30, .08, 0, 0, .04, .18),
        S.lathe('pave', [(0, .48), (.075, .48), (.085, .10), (.11, .08), (0, .08)], Q(10, 6), mix=.16),
        *wbox('pave', .28, .28, .06, 0, 0, .51, .14),
        # Glowing amber lantern chamber
        *wbox('bulb', .19, .19, .18, 0, 0, .63, .0),
        *wbox('woodDark', .028, .028, .18, -.09, -.09, .63, .14),
        *wbox('woodDark', .028, .028, .18, .09, -.09, .63, .14),
        *wbox('woodDark', .028, .028, .18, -.09, .09, .63, .14),
        *wbox('woodDark', .028, .028, .18, .09, .09, .63, .14),
        # Flared pagoda stone roof cap
        S.lathe('paveDeep', [(0, h), (.04, h - .04), (.16, h - .09), (.25, h - .14), (0, h - .14)], Q(8, 6), mix=.18),
        # Soft layered golden light pool cast on the dusk stone alley (smooth 24-gon, zero harsh edge)
        cap('woodPale', np.c_[disc(.46, Q(24, 16))(0)[0], np.full(Q(24, 16), .004)], mix=.55),
        cap('petalA', np.c_[disc(.28, Q(24, 16))(0)[0], np.full(Q(24, 16), .006)], mix=.35),
    ]
    return out


def plinth_lantern():
    """standing wooden-frame warm glowing table/floor paper lantern for the (6..7,8)# dark walnut plinth"""
    return [
        *wbox('woodDark', .22, .22, .04, 0, 0, .02, .14),
        *wbox('bulb', .16, .16, .24, 0, 0, .16, .0),
        *wbox('woodDark', .022, .022, .24, -.075, -.075, .16, .14),
        *wbox('woodDark', .022, .022, .24, .075, -.075, .16, .14),
        *wbox('woodDark', .022, .022, .24, -.075, .075, .16, .14),
        *wbox('woodDark', .022, .022, .24, .075, .075, .16, .14),
        *wbox('woodDark', .23, .23, .035, 0, 0, .295, .14),
        *wbox('gold', .06, .06, .03, 0, 0, .325, .06),
    ]


# ------------------------------------------------------------------ asymmetric wall fixtures (left tea wall vs right sake moon-window wall)
def moon_window_frame(r=.44):
    """flat: square-framed round dark-walnut traditional lattice moon window (方框滿月格子窗) for right wall.
    Seals all 4 corners between the wall opening and circular aperture completely (zero fine QA backfaces!)."""
    out = [
        solid('woodDark', disc(r, Q(28, 14)), Q([(-.040, 0, 1, 0), (-.036, .028, .6, .8), (.008, .028, -.6, .8), (.008, -.170, -1, 0)], [(-.040, 0, 1, .1), (-.018, .028, 0, 1), (.008, -.170, -1, 0)]), mix=.14),
        S.ring2('gold', (0, 0), r + .018, .016, .030, n=Q(24, 12), mix=.08),
    ]
    # Solid front & back spandrel triangles filling the 4 corners between the rectangular wall opening (±(r+.02)) and the circular ring
    n_arc = Q(28, 14)
    sq = r + .028
    # Build 4 quadrant spandrel plates spanning z = -0.165 .. +0.020 so ZERO rays can slip into the wall cavity!
    for qx, qy, a0, a1 in ((1, 1, 0, math.pi / 2), (-1, 1, math.pi / 2, math.pi), (-1, -1, math.pi, 1.5 * math.pi), (1, -1, 1.5 * math.pi, 2 * math.pi)):
        ang = np.linspace(a0, a1, n_arc // 4 + 1)
        corner = (qx * sq, qy * sq)
        for i in range(len(ang) - 1):
            p0 = (math.cos(ang[i]) * (r - .005), math.sin(ang[i]) * (r - .005))
            p1 = (math.cos(ang[i + 1]) * (r - .005), math.sin(ang[i + 1]) * (r - .005))
            out.append(S.quad('wood', [(*corner, .018), (*p0, .018), (*p1, .018), (*corner, .018)], (0, 0, 1), .10))
            out.append(S.quad('woodDark', [(*corner, -.166), (*p1, -.166), (*p0, -.166), (*corner, -.166)], (0, 0, -1), .14))
    # Outer square walnut moulding frame framing the moon window cleanly
    out += fbox('woodDark', sq * 2 + .04, .042, .036, 0, sq, .014, .14)
    out += fbox('woodDark', sq * 2 + .04, .042, .036, 0, -sq, .014, .14)
    out += fbox('woodDark', .042, sq * 2 + .04, .036, -sq, 0, .014, .14)
    out += fbox('woodDark', .042, sq * 2 + .04, .036, sq, 0, .014, .14)
    # Vertical & horizontal wooden lattice bars inside circle
    for off in (-.15, .15):
        span = math.sqrt(max(r * r - off * off, .01))
        out += fbox('woodDark', .020, span * 2, .022, off, 0, .010, .14)
        out += fbox('woodDark', span * 2, .020, .022, 0, off, .010, .14)
    return out


def indigo_noren(w=.76, h=.34):
    """flat: traditional 3-panel muted indigo cloth noren curtain with golden circular crest (no text)"""
    out = [post('woodDark', (-w / 2 - .04, 0, .028), (w / 2 + .04, 0, .028), .012, .012, Q(8, 4), k=2)]
    pw = (w - .04) / 3
    for i in range(3):
        cx = -w / 2 + pw * (i + .5) + i * .02
        out += fbox('cloth', pw, h, .012, cx, -h / 2, .026, .08)
        out.append(S.ring2('gold', (cx, -h * .46), .052, .012, .034, n=Q(12, 8), mix=.04))
    return out


def tea_shelf(w=.78):
    """flat: walnut wall shelf with ceramic teapot, stacked teacups & wooden caddy (left tea wall)"""
    out = fbox('woodDark', w, .032, .16, 0, 0, .08, .12)
    items = [
        (S.jar(.055, .10, slot='pot', lid='woodDark', fill='gold'), -w * .32, .016, .085),
        (S.cup(.075, .030, 'trim', 'cloth', True), -w * .08, .016, .085),
        (S.cup(.075, .030, 'trim', 'cloth', True), w * .08, .016, .085),
        (S.bowls(4, .048, 'trim'), w * .30, .016, .085),
    ]
    for p, ix, iy, iz in items:
        out += move(lay_on_wall(p), np.eye(3), (ix, iy, iz))
    return out


def sake_display_rack(w=.86, h=.54):
    """flat: dark-walnut wooden sake bottle & lacquer cup rack for right wall (asymmetric vs left wall!)"""
    out = [
        *fbox('woodDark', w, h, .024, 0, 0, .012, .14),
        *fbox('wood', w - .06, h - .06, .014, 0, 0, .024, .10),
    ]
    for sy in (-h * .22, h * .14):
        out += fbox('woodDark', w + .03, .028, .13, 0, sy, .065, .12)
    bottles = [
        ('trim', -w * .32, -h * .20),
        ('cloth', -w * .10, -h * .20),
        ('pot', w * .12, -h * .20),
        ('gold', w * .32, -h * .20),
        ('leafDark', -w * .24, h * .16),
        ('trim', .0, h * .16),
        ('petalC', w * .24, h * .16),
    ]
    for col, bx, by in bottles:
        out += move(lay_on_wall(S.bottle(col, .17, .025)), np.eye(3), (bx, by, .080))
    return out


def scroll_and_fan(w=.34, h=.56):
    """flat: hanging cream-and-gold evening scroll plaque with warm persimmon moon graphic (no text)"""
    out = [
        *fbox('woodDark', w + .06, .024, .024, 0, h / 2, .012, .14),
        *fbox('woodDark', w + .06, .024, .024, 0, -h / 2, .012, .14),
        *fbox('cloth', w, h, .012, 0, 0, .008, .10),
        *fbox('trim', w - .06, h - .10, .016, 0, 0, .010, .04),
        S.dot('petalC', (0, h * .10), .072, .020, Q(14, 8), .02),
        S.line('woodDark', [(-w * .28, -h * .12), (0, -h * .02), (w * .28, -h * .16)], .018, .020, .10),
    ]
    return out


def night_kitchen_shelf(w=1.24):
    """flat: walnut kitchen shelf loaded with bamboo steamers, ceramic sauce bottles & spice jars"""
    out = fbox('woodDark', w, .034, .18, 0, 0, .09, .12)
    items = [
        (S.bowls(4, .056, 'woodPale'), -w * .36, .017, .095),
        (S.bottle('woodDark', .18, .025), -w * .14, .017, .095),
        (S.bottle('cloth', .17, .024), -.02, .017, .095),
        (S.jar(.040, .085, fill='gold'), w * .14, .017, .095),
        (S.jar(.038, .078, fill='petalC'), w * .28, .017, .095),
        (S.jar(.036, .072, fill='leaf'), w * .40, .017, .095),
    ]
    for p, ix, iy, iz in items:
        out += move(lay_on_wall(p), np.eye(3), (ix, iy, iz))
    return out


def wall_lantern_sconce():
    """flat: wooden bracket wall lantern with warm glowing rice-paper box"""
    return [
        *fbox('woodDark', .07, .16, .020, 0, 0, .010, .14),
        *fbox('woodDark', .028, .028, .12, 0, .05, .06, .14),
        *fbox('bulb', .11, .16, .11, 0, -.04, .11, .0),
        *fbox('woodDark', .13, .022, .13, 0, .05, .11, .12),
        *fbox('woodDark', .13, .022, .13, 0, -.13, .11, .12),
    ]


# ------------------------------------------------------------------ bespoke cruciform floors & central walnut buffet island
def lantern_buffet_island(s):
    """central 5-cell-wide dark walnut & golden-slatted lantern buffet island at (4..8, 4):
    (4,4)C, (5,4)a, (6,4)b, (7,4)c, (8,4)D — rounded ends, warm ivory stone top, distinct from indigo wall cabinets!"""
    O = s.counter([(4.02, 4.02, .15), (8.98, 4.02, .15), (8.98, 4.98, .15), (4.02, 4.98, .15)], body='wainDeep', front='wain', top='trim')
    s.solid += K.slats(O, .064, TOP - .062, .034, pitch=.115, slot='top', gap=.008)
    # Brass tray rail along south dining-facing edge (z = 5.01, h = 0.44 < 0.56)
    a, b = s.xy(4.25, 5.02), s.xy(8.75, 5.02)
    s.solid.append(post('gold', (a[0], a[1], .44), (b[0], b[1], .44), .010, .010, Q(8, 4), k=2, mix=.06))
    for xx in (4.35, 6.50, 8.65):
        p0, p1 = s.xy(xx, 4.96), s.xy(xx, 5.02)
        s.solid.append(post('gold', (p0[0], p0[1], .44), (p1[0], p1[1], .44), .008, .008, Q(6, 4), k=2))
    # 3 steel buffet pans at (5,4)a, (6,4)b, (7,4)c
    for xx in (5.5, 6.5, 7.5):
        s.put(S.pan(.48, .36), xx, 4.5, TOP, 0)


def cruciform_evening_floors(s):
    """bespoke floor treatment separating the twilight-slate ceramic kitchen (upper center)
    from the warm honey-cedar timber floorboards of the left wing, right wing, and lower hall —
    clean, calm, zero cluttered border boxes, with a single crisp walnut threshold seam and quiet bamboo doorway mat."""
    # 1. Warm honey-cedar timber planks laid in exact rectangular zones (ZERO bleed into kitchen tiles or outside low walls!)
    S.planks(s, .02, 2.66, 3.98, 4.02, 'x', w=.20, z=.0004, slots=('woodPale', 'top'), seed=54, long=(1.2, 2.2), gap=.006)
    S.planks(s, 9.02, 2.66, 12.98, 4.02, 'x', w=.20, z=.0004, slots=('woodPale', 'top'), seed=55, long=(1.2, 2.2), gap=.006)
    S.planks(s, .02, 4.02, 12.98, 6.06, 'x', w=.20, z=.0004, slots=('woodPale', 'top'), seed=56, long=(1.6, 2.6), gap=.006)
    S.planks(s, .76, 6.06, 12.24, 8.01, 'x', w=.20, z=.0004, slots=('woodPale', 'top'), seed=57, long=(1.6, 2.6), gap=.006)
    S.planks(s, 3.99, 8.01, 10.01, 9.00, 'x', w=.20, z=.0004, slots=('woodPale', 'top'), seed=58, long=(1.2, 2.0), gap=.006)

    # 2. Quiet woven natural bamboo/walnut welcome mat right inside the left entrance door (0,3)E
    mx, my = s.xy(1.36, 3.50)
    mat = [
        *wbox('wood', .44, .64, .003, 0, 0, .0020, .12),
        *wbox('rope', .36, .56, .003, 0, 0, .0026, .08),
    ]
    s.solid += move(mat, np.eye(3), (mx, my, 0))

    # 3. Single clean walnut threshold strip ONLY along the kitchen-tile to timber-floorboard transition seam
    for x0, z0, x1, z1 in ((3.0, 2.98, 4.0, 2.98), (4.0, 2.98, 4.0, 4.02), (9.0, 2.98, 9.0, 4.02), (9.0, 2.98, 10.0, 2.98)):
        pa, pb = s.xy(x0, z0), s.xy(x1, z1)
        d = unit((pb - pa)[None])[0]
        n = np.array([-d[1], d[0]]) * .038
        s.solid.append(S.quad('wood', [(*(pa - n), .0026), (*(pb - n), .0026), (*(pb + n), .0026), (*(pa + n), .0026)], (0, 0, 1), .12))


def timber_fence(L=2.2, h=.44, slot='woodDark'):
    """watertight solid walnut timber courtyard rail fence along x (zero backfaces in fine QA!)"""
    n = max(int(round(L / .55)), 2)
    out = [
        *wbox(slot, L, .036, .044, 0, 0, h * .34, .14, bottom=True),
        *wbox(slot, L, .036, .044, 0, 0, h * .78, .12, bottom=True),
    ]
    for i in range(n + 1):
        px = -L / 2 + L * i / n
        out += wbox(slot, .056, .056, h, px, 0, h / 2, .14)
        out += wbox('cap', .072, .072, .026, px, 0, h + .013, .16, bottom=True)
    return out


# ------------------------------------------------------------------ evening dusk alley & lantern courtyard outside
def evening_alley_54(s):
    """twilight slate-blue stone cobblestone alley with warm glowing stone lanterns, dusk pines/trees,
    wooden courtyard fences, and warm lit eaves of neighboring old-town evening houses"""
    z = -.009
    # Twilight cobblestone base spanning wide enough for zero void on all 4 phones & tablet
    s.out.append(ground(s, 'road', [(-10, -7), (23, -7), (23, 17), (-10, 17)], z - .040))
    # Stone courtyard paving around the cruciform house
    s.out.append(ground(s, 'paveDeep', [(-2.2, -2.8), (15.2, -2.8), (15.2, 11.2), (-2.2, 11.2)], z - .006))
    inside = lambda x, y: s.inside((x, y)) > .20
    s.out += paving(s, (-2.0 - s.W / 2) * T, (15.0 - s.W / 2) * T, (s.H / 2 - 11.0) * T, (s.H / 2 + 2.4) * T, z, a=.74, seed=54, skip=inside)

    B = lambda parts, x, zz, yaw=0, h=z: s.put(parts, x, zz, h, yaw, 'out')

    # Stepping stones leading up to the left-wall entrance door (0,3)E
    for i, (x, zz) in enumerate(((-.55, 3.50), (-1.25, 3.55), (-1.95, 3.45))):
        B(S.stepping(6, .24, 'trimDeep'), x, zz, i * 30)

    # Warm glowing stone garden lanterns in the recessed cruciform notches & front courtyard corners (casting warm golden pools!)
    B(stone_lantern(.86), -.68, 1.85)       # upper-left cruciform courtyard
    B(stone_lantern(.86), 13.55, 1.85)      # upper-right cruciform courtyard (visible through right moon window!)
    B(stone_lantern(.82), -.08, 7.15)       # lower-left courtyard nook (0,6..7)#
    B(stone_lantern(.82), 13.08, 7.15)      # lower-right courtyard nook (12,6..7)#
    B(stone_lantern(.84), 6.50, -1.35)      # back alley center (visible through back lattice windows!)

    # Evening courtyard trees & wooden fences (cool pine greens + warm autumn lantern glow!)
    B(S.tree(1.52, .48, 2, 'leaf'), -1.45, 5.40)
    B(S.tree(1.48, .46, 5, 'leaf'), 14.35, 5.50)
    B(S.tree(1.45, .46, 3, 'leafB'), 14.20, .35)
    B(S.tree(1.45, .46, 4, 'leafB'), -1.25, .45)
    B(S.tree(1.40, .44, 1, 'leaf'), 3.60, -1.65)
    B(S.tree(1.40, .44, 6, 'leaf'), 9.45, -1.65)

    # Dark walnut courtyard timber rail fences framing the evening alley (100% watertight solid geometry!)
    B(timber_fence(2.2, .44, 'woodDark'), -2.1, 1.2, 90)
    B(timber_fence(2.2, .44, 'woodDark'), -2.1, 6.2, 90)
    B(timber_fence(2.2, .44, 'woodDark'), 15.1, 1.2, 90)
    B(timber_fence(2.2, .44, 'woodDark'), 15.1, 6.2, 90)
    B(S.hedge(1.9, .30, .38, 'leafDark', seed=2), 2.15, 8.85)
    B(S.hedge(1.7, .30, .38, 'leafDark', seed=4), 11.55, 8.85)

    # Neighboring old-town evening timber facade eaves glowing warmly across the side alleys (with shoji wood lattice muntins!)
    for bx, bz, bw, bd in ((-3.5, 4.0, 1.6, 4.2), (16.5, 3.8, 1.6, 4.2)):
        cx, cy = s.xy(bx, bz)
        s.out += wbox('wainDeep', bw * T, bd * T, 1.45, cx, cy, z + .725, .18)
        s.out += wbox('capDeep', (bw + .15) * T, (bd + .15) * T, .10, cx, cy, z + 1.50, .20)
        face_x = cx + (bw * T / 2 + .02) if bx < 0 else cx - (bw * T / 2 + .02)
        s.out += wbox('bulb', .04, 1.44, .56, face_x, cy, z + .86, .0)
        # Shoji timber lattice frame & muntins over the glowing side-house window
        fx = face_x + (.022 if bx < 0 else -.022)
        for dy in (-.72, -.24, .24, .72):
            s.out += wbox('woodDark', .022, .035, .58, fx, cy + dy, z + .86, .14)
        for dz in (-.28, .0, .28):
            s.out += wbox('woodDark', .022, 1.48, .035, fx, cy, z + .86 + dz, .14)

    # Exterior glowing paper lantern garlands strung along the side eaves & front courtyard!
    lantern_row(s, -.95, 2.55, -.95, 4.45, z_hi=1.62, n=4, sag=.06, r=.105, h=.180, to='out')
    lantern_row(s, 13.75, 2.55, 13.75, 5.20, z_hi=1.62, n=4, sag=.06, r=.105, h=.180, to='out')
    lantern_row(s, 1.4, 8.48, 3.7, 8.48, z_hi=.68, n=3, sag=.035, r=.095, h=.160, to='out')
    lantern_row(s, 10.3, 8.48, 12.5, 8.48, z_hi=.68, n=3, sag=.035, r=.095, h=.160, to='out')

    # Wooden alley bench & sake barrel cluster outside
    B(S.bench(.95), 2.2, 9.55, 0)
    B(S.barrel(.14, .32), 11.45, 8.35, 0)
    B(S.barrel(.12, .28), 11.82, 8.45, 18)


SHOULDER = .60                                                          # 爐台前面那段牆的高度：看得到後面整台機器


def shoulder_ledge(s, x_out, x_wall, x_in, walls):
    """half-height ledge between a dining wing and the stove corner behind it (問題 105). A full-height wall here hid two thirds
    of the inner fryer and griddle. x_out = the outer wall, x_wall = the kitchen side wall, x_in = the free end, in cells.
    What stands on it stays on the outer half, out of the way between the camera and the stove."""
    front, *back = walls
    s.wall(front, low=('board', .44), high='wall', rail='woodDark', base='woodDark', tall=SHOULDER, coping='woodDark')
    for p in back:
        s.wall(p, low=None, high='wall', base=False, tall=SHOULDER, coping='woodDark')
    side = 1 if x_in > x_out else -1
    a, b = x_out - side * .10, x_in + side * .03
    (xa, ya), (xb, yb) = s.xy(a, 1.99), s.xy(b, 2.66)
    w, d, cx, cy = abs(xb - xa), abs(ya - yb), (xa + xb) / 2, (ya + yb) / 2
    s.solid += wbox('wainDeep', w - .05, d - .06, SHOULDER - .02, cx, cy, (SHOULDER - .02) / 2, .16)
    s.solid += wbox('woodDark', w, d, .050, cx, cy, SHOULDER + .012, .08, bottom=True)
    # the high walls stop here: a timber post closes each of them
    for px, pz in ((x_wall - side * .07, 2.05), (x_out - side * .07, 2.60)):
        s.put(S.pillar(HIGH - .02, .20, 'woodDark', foot=False), px, pz)
    top = SHOULDER + .037
    at = lambda q: x_out + side * q
    s.put(plinth_lantern(), at(.22), 2.34, top, 0)
    s.put(S.barrel(.085, .17), at(.50), 2.36, top, 10)
    s.put(S.jar(.036, .085, fill='red'), at(.66), 2.44, top)


# ------------------------------------------------------------------ main shop builder: 5-4 燈籠夜席
def shop_5_4():
    """5-4 燈籠夜席 (Lantern Night Pavilion): cruciform old timber house with upper kitchen & left/right/south dining wings,
    left doorway (0,3)E, deep walnut posts, rice-paper stucco, shoji lattice windows + moon window,
    rows of glowing paper lanterns, bespoke timber dining floors vs twilight ceramic kitchen floor"""
    x0 = .134
    # Clockwise cruciform outline starting from top edge of left-wall doorway (0,3)E: (x0, 2.90) -> ... -> (x0, 4.10)
    pts = [
        (x0, 2.90, 0),      # 0: left wing north of door -> (x0, 2.62)
        (x0, 2.62, 0),      # 1: left cruciform shoulder -> (1.82, 2.62)
        (1.82, 2.62, 0),    # 2: step north around (2,2)F -> (1.82, 2.02)
        (1.82, 2.02, 0),    # 3: step west around (1,1)F -> (.97, 2.02)
        (.97, 2.02, 0),     # 4: left kitchen wall -> (.97, .97)
        (.97, .97, 0),      # 5: upper-left chamfer -> (1.97, -.03)
        (1.97, -.03, 0),    # 6: back kitchen wall -> (11.03, -.03)
        (11.03, -.03, 0),   # 7: upper-right chamfer -> (12.03, .97)
        (12.03, .97, 0),    # 8: right kitchen wall -> (12.03, 2.02)
        (12.03, 2.02, 0),   # 9: step west around (10,2)G -> (11.18, 2.02)
        (11.18, 2.02, 0),   # 10: step south -> (11.18, 2.62)
        (11.18, 2.62, 0),   # 11: right cruciform shoulder -> (13.03, 2.62)
        (13.03, 2.62, 0),   # 12: right wing wall -> (13.03, 6.08)
        (13.03, 6.08, 0),   # 13: step in to lower-right wing -> (12.26, 6.08)
        (12.26, 6.08, 0),   # 14: lower-right low wall -> (12.26, 8.03)
        (12.26, 8.03, 0),   # 15: front-right low wall -> (10.03, 8.03)
        (10.03, 8.03, 0),   # 16: step south to sink bay row 8 -> (10.03, 9.03)
        (10.03, 9.03, 0),   # 17: front-center sink bay low wall -> (3.97, 9.03)
        (3.97, 9.03, 0),    # 18: step north from row 8 -> (3.97, 8.03)
        (3.97, 8.03, 0),    # 19: front-left low wall -> (.74, 8.03)
        (.74, 8.03, 0),     # 20: lower-left low wall -> (.74, 6.08)
        (.74, 6.08, 0),     # 21: step out to left counters -> (-.03, 6.08)
        (-.03, 6.08, 0),    # 22: left wing wall south of door -> (-.03, 4.32)
        (-.03, 4.32, 0),    # 23: doorway cheek step (outside col 0 row 3!) -> (x0, 4.32)
        (x0, 4.32, 0),      # 24: doorway south stub -> (x0, 4.06)
        (x0, 4.06, 0),
    ]

    s = Shop(
        '5-4',
        VENUE,
        MAP_54,
        pts,
        lambda x, z: np.full(np.shape(z), HIGH),
        dict(front='door_alley', venue='alley-diner', cell=[0, 3], yaw=90),
        dict(plates=[[8, 4]], wash=[9, 8], washed=[8, 8]),
        PAL_54,
    )
    s.hall = HALL_54
    g = lambda i: s.seg[(i, 'line')]

    # ================= BACK KITCHEN WALL g(6) + CHAMFERS g(5), g(7) — 「夜廚炙燒格子牆」 =================
    # Cream-slate kitchen tiles + walnut rafters + TWO wide wooden shoji lattice windows + spice/steamer shelf + exhaust hood
    p = g(6)
    h_bk_l = Hole(s.u(p, 4.10, -.03), 1.48, .56, 1.54, .0, (4, 3), 'woodDark')
    h_bk_r = Hole(s.u(p, 8.75, -.03), 1.48, .56, 1.54, .0, (4, 3), 'woodDark')
    s.wall(p, low=None, high='wall', tile=('subway', .48, 1.24), holes=[h_bk_l, h_bk_r], base=False)
    s.solid += hang(p, night_kitchen_shelf(1.18), s.u(p, 6.45, -.03), .84)
    s.solid += hang(p, S.clock(.110), s.u(p, 6.45, -.03), 1.20)
    s.solid += hang(p, S.rail(.64, [(-.22, S.tool('ladle')), (0, S.tool('turner', .23)), (.22, S.tool('whisk', .23))]), s.u(p, 2.55, -.03), .92)
    s.solid += hang(p, wall_lantern_sconce(), s.u(p, 10.42, -.03), 1.06)

    # Upper-left & upper-right kitchen chamfers & stove alcoves (asymmetric: hood on right grill, shelf & hanging pans on left fry!)
    s.wall(g(5), low=None, high='wall', tile=('subway', .48, 1.24), base=False)
    s.solid += hang(g(5), S.hanging_pans(.74, 3, seed=1), g(5).L * .50, 1.24)
    s.wall(g(4), low=None, high='wall', tile=('subway', .48, 1.24), base=False)

    s.wall(g(7), low=None, high='wall', tile=('subway', .48, 1.24), base=False)
    s.solid += hang(g(7), S.hood(.92, .52, .26), g(7).L * .50, 1.16)
    s.wall(g(8), low=None, high='wall', tile=('subway', .48, 1.24), base=False)

    # ================= LEFT WING WALL g(0), g(1), g(22), g(23) — 「提燈迎賓茶屋牆」 =================
    # Rice-paper cream stucco + deep walnut wainscoting + rectangular wooden lattice window + indigo noren + tea shelf
    stucco = dict(low=('board', .44), high='wall', rail='woodDark', base='woodDark')
    s.wall(g(0), **stucco)
    shoulder_ledge(s, .134, .97, 1.82, (g(1), g(2), g(3)))

    p = g(22)
    h_lw = Hole(s.u(p, -.03, 5.15), 1.06, .58, 1.54, .0, (3, 3), 'woodDark')
    s.wall(p, holes=[h_lw], **stucco)
    s.solid += hang(p, wall_lantern_sconce(), s.u(p, -.03, 4.46), 1.18)
    s.sun(p, h_lw, (.52, .10))
    s.wall(g(23), None, base=False)
    s.wall(g(24), **stucco)

    # ================= RIGHT WING WALL g(11), g(12) — 「清酒花窗夜席牆」 =================
    # Deep roasted timber paneling (NO stucco — completely asymmetric vs left wall!) + ROUND MOON LATTICE WINDOW + sake bottle rack + hanging scroll
    timber_wall = dict(low=('board', .44), high='wood', rail='gold', base='woodDark')
    shoulder_ledge(s, 13.03, 12.03, 11.18, (g(11), g(10), g(9)))

    p = g(12)
    h_moon = Hole(s.u(p, 13.03, 4.55), .88, .66, 1.54, .44, glass=False)
    s.wall(p, holes=[h_moon], **timber_wall)
    s.solid += hang(p, moon_window_frame(.44), h_moon.u, 1.10)
    s.glass += hang(p, [S.dot('glass', (0, 0), .43, -.045, Q(24, 12))], h_moon.u, 1.10)
    s.solid += hang(p, sake_display_rack(.80, .52), s.u(p, 13.03, 3.25), 1.04)
    s.solid += hang(p, scroll_and_fan(.34, .54), s.u(p, 13.03, 5.56), 1.08)

    # ================= LOWER FRONT LOW WALLS g(13)..g(21) =================
    # Low dark-walnut courtyard walls + glazed wooden lattice screens along front-left & front-right wings!
    for idx in (13, 16, 17, 18, 21):
        s.wall(g(idx), None, base=False, outer='wainDeep', tall=LOW, coping='cap')
    for idx, panes in ((14, 2), (15, 2), (19, 3), (20, 2)):
        s.wall(g(idx), None, base=False, outer='wainDeep', tall=.22, coping='woodDark')
        s.screen(g(idx), .238, .52, panes, 'woodDark')
    s.clad([g(i) for i in range(13, 22)], .0, .20, 'board', seed=7, slot='wainDeep')

    # Doorway lintel, heavy walnut roof beams, and dark walnut corner pillars (capping low screens cleanly at h=0.55 < 0.56!)
    s.lintel(1.24)
    s.band([g(0), g(6), g(12), g(22)], 1.76, 'woodDark')
    eq = .107 / T
    ends(s, ((-.03 - eq, 6.08 + eq), (13.03 + eq, 6.08 + eq)), w=.28, slot='woodDark')
    for px, pz in ((.74 - .09, 6.08 + .09), (.74 - eq, 8.03 + eq), (3.97 - .03, 8.03 + eq), (10.03 + .03, 8.03 + eq), (12.26 + eq, 8.03 + eq), (12.26 + .09, 6.08 + .09)):
        s.put(S.pillar(.55, .24, 'woodDark', foot=False), px, pz)

    # ================= HERO PROP: ROWS OF GLOWING PAPER LANTERNS (一排紙燈籠) =================
    # Strung along the back kitchen eave & flanking both dining wings — 100% unclipped in 852x393 & 667x375, 0% SIGHT occlusion!
    lantern_row(s, 2.35, .58, 10.65, .58, z_hi=1.44, n=7, sag=.055, r=.118, h=.200, to='solid')

    # ================= COUNTERS & STATIONS (100% MATCHING MAP_54) =================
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

    # Row 0 back kitchen counters: (2..8, 0) [=,1,C,2,=,3,Y], gap at (9,0)T for trash bin, (10,0)=
    bench(2, 0, 9, 1, 't', 'b', r=.05)
    s.put(S.dredge(), 8.5, .5)
    bench(10, 0, 11, 1, 't', 'b', r=.05)

    # Left wing counters: (0,4)=, (0,5)= — L-notch tucked cleanly behind the doorway cheek at (x0, 4.32) with ZERO overlap!
    s.counter(
        [(x0, 4.05, 0), (1.0, 4.05, .05), (1.0, 6.0, .05), (-.025, 6.0, 0), (-.025, 4.32, 0), (x0, 4.32, 0)],
        doors=[(1.0 - .034 / T, 4.5, 90, .62), (1.0 - .034 / T, 5.5, 90, .62)],
    )
    # Right wing counters: (12,3)=, (12,4)=, (12,5)=
    bench(12, 3, 13, 6, 'r', 'l', r=.05)

    # Front-bottom row 8 recessed counters: (4..5, 8) [=,=], gap at (6..7, 8)#, (8,8)=, gap at (9,8)W
    bench(4, 8, 6, 9, 'b', 't', r=.05)
    bench(8, 8, 9, 9, 'b', 't', r=.05)

    # Central walnut & golden-slat lantern buffet island (4..8, 4): C, a, b, c, D
    lantern_buffet_island(s)

    # ================= NON-COUNTER '#' PLINTH AT (6..7, 8)# =================
    # Low dark-walnut evening display plinth (h=0.12, NOT a counter!) with ceramic sake/tea jars, woven basket & glowing floor lantern
    s.step([(6.0, 8.0, 0), (8.0, 8.0, 0), (8.0, 9.02, 0), (6.0, 9.02, 0)], .12, 'wainDeep', 'woodDark')
    s.put(S.barrel(.13, .30), 6.42, 8.48, .12, 10)
    s.put(S.basket(.30, .22, .14, 'woodPale'), 7.00, 8.48, .12, -8)
    s.put(plinth_lantern(), 7.56, 8.46, .12, 0)

    # ================= BESPOKE FLOORS & TWILIGHT DUSK ALLEY =================
    evening_alley_54(s)
    cruciform_evening_floors(s)
    # Upper-center kitchen uses twilight ceramic tiles ('k'); dining wings & lower hall use custom honey-cedar planks (' ')
    mask = [
        '  kkkkkkkkk  ',
        ' kkkkkkkkkkk ',
        '  kkkkkkkkk  ',
        '    kkkkk    ',
        '             ',
        '             ',
        '             ',
        '             ',
        '             ',
    ]
    s.tiled(mask, kitchen='floor_kitchen', dining_='floor_boards')
    return s


# ------------------------------------------------------------------ standalone build & QA entry point
def build_standalone(out_dir, fast=False):
    os.makedirs(out_dir, exist_ok=True)
    info = None
    for lite in ((True,) if fast else (False, True)):
        s, res = SH.build(shop_5_4, lite)
        parts, n = [], {}
        for part, (v, f, nn, c) in res.items():
            p = Part(f'shop_5-4{part}', 'body', 'shop', 'shop', '', v, f, nn)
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
        write_glb(os.path.join(out_dir, f'5-4{"-lite" if lite else ""}.glb'), parts)
        print('5-4', 'light' if lite else 'fine', n, sum(n.values()), flush=True)
    meta = dict(
        slots=SH.SLOTS,
        palette=SH.PAL,
        blend=SH.BLEND,
        gloss=SH.GLOSS,
        venues={'bay-buffet': SH.VENUES.get('bay-buffet', {})},
        shops={'5-4': info},
    )
    with open(os.path.join(out_dir, '5-4.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(out_dir, fast=False):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, '5-4.json')))['shops']['5-4']
    W_, H_ = meta['cells']
    qa_info = dict(
        map=meta['map'],
        waist=meta['waist'],
        door=meta['door'],
        zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=False),
    )
    problems = 0
    for lite in ((True,) if fast else (True, False)):
        p = os.path.join(out_dir, f'5-4{"-lite" if lite else ""}.glb')
        if os.path.exists(p):
            line, bad = qa_shops.check((p, '5-4', qa_info, lite))
            print(line, flush=True)
            problems += bad
    print('QA', 'OK' if not problems else f'{problems} PROBLEMS', flush=True)
    return problems


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '5-4')
    fast = bool(os.environ.get('FAST'))
    build_standalone(out, fast=fast)
    if os.environ.get('QA'):
        sys.exit(1 if run_qa(out, fast=fast) else 0)
