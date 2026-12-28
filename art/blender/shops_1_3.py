"""1-3 (坐滿了 / Full House): warm old-house ground-floor diner (老屋一樓).
Features a LARGE DIAGONAL WINDOW at the front-left corner (左前角大斜窗) looking out to a sunlit
alley planter, warm cream-yellow lime plaster walls (米黃牆), light honey-wood vertical beadboard
wainscot (淺木腰牆), seamless warm speckled terrazzo floor (磨石子地 — NO divider strip, NO border
frame, NO trench drain!). Guests dine on the left (3 round tables, chairs tucked tight), kitchen on
the right, entrance door at (3,0).

Signature hero props:
  - Row of 6 carved wooden menu plaques (牆上一排木頭菜牌) with sculpted food emblems (no text)
  - Classic vintage round mahogany wall clock (老掛鐘) with 12 brass ticks & hands

Single-screen standalone shop (13x8), FINE version only (no lite version yet).
    python3 art/blender/shops_1_3.py [outDir]     # QA=1
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shop_parts_5 as S
import shopkit as K
from chef_common import Part, bake_ao, write_glb
from dining import LIGHT, P_, Q, T, cap, disc, move, post, rect, skin, slab, solid
from sdf import V, smoothstep, unit
from shop_base import HIGH, Shop
from shopkit import TOP
import shops as SH
from shops_1_1 import fbox, cyl_ring, tapered_tube, smooth_rivet

VENUE = 'alley-diner'

# Verbatim copy of origin/mac/browser-test:docs/levels/data/1-3.json grid (never alter!)
MAP_13 = [
    '###E####1C=C#',
    '#,,,,,,.....2',
    '#,,,,,,=....=',
    '#,h,,,h=....3',
    '=,t,t,t=....S',
    '=,h,h,h=....S',
    '#,,,,,,.....S',
    '#######DWT=S#',
]

# Warm sunlit old-house cream-yellow + light honey wood + warm terrazzo + soft amber accents
# Clearly distinct from 1-1 (raw wood/shutter cart), 1-2 (green/white tile arcade), 1-4 (cool grey-blue tin), 1-5 (mint/mahogany)!
PAL_13 = dict(
    wall='#f0e2c0',         # warm cream-yellow lime plaster (米黃牆)
    wallDeep='#d1be93',
    wain='#cfa470',         # light honey-wood vertical beadboard dado (淺木腰牆)
    wainB='#d9b282',
    wainDeep='#9f7648',
    trim='#fbf4e4',         # soft ivory window mullions, plaques & trim
    trimDeep='#d5c6a8',
    reveal='#efe4cb',
    cap='#9c7145',          # warm walnut sill & wall coping cap
    capDeep='#72502f',
    tile='#f5ecda',         # warm cream square backsplash tiles (kitchen side only!)
    tileB='#eadcc3',
    grout='#b4a182',
    brick='#c78f6c',        # sunlit warm neighbor brick wall outside
    brickB='#b27958',
    brickDeep='#89563c',
    mortar='#ddd0b7',
    kick='#5b4633',
    cab='#be8a58',          # warm honey-walnut kitchen cabinets
    cabDeep='#8a5f37',
    cabDoor='#cf9d6c',
    top='#ede2ca',          # quiet pale-cream honed stone worktop
    topDeep='#bfa984',
    knob='#e2b44e',         # warm antique brass hardware
    wood='#ad7744',         # carved sign frame, window frame, clock rim
    woodDark='#6d4829',     # dark mahogany clock frame, rail, plinths
    woodPale='#e9cfa2',     # pale wood menu plaque faces, shutters
    cloth='#e9dfc6',        # warm pleated linen lamp shades / towels
    rope='#c7ab79',         # hemp hanging cords
    metal='#c7cbcb',        # brushed steel sink / pot accents
    metalDark='#828784',
    iron='#4d4640',         # dark bronze hooks, rails
    lamp='#d9a452',         # warm amber vintage wall sconce
    lampDeep='#9e6e2e',
    bulb='#fff3cf',         # cozy warm glowing bulbs
    pave='#d0c2a8',         # seamless warm toasted terrazzo base (darker than cream counters & tabletops!)
    paveB='#c1b296',        # soft warm mottling drift
    paveDeep='#8c7e66',     # muted brown terrazzo flecks
    road='#bfb198',         # warm sunlit stone sidewalk outside
    roadDeep='#968c79',
    line='#e5dccb',
    pot='#b86d48',          # warm terracotta pot / jar
    potDeep='#80472e',
    red='#cb563f',          # subtle terracotta-red menu emblem / clock second hand
    gold='#e8b853',         # brass clock ticks, rivets, frame corners
    crisp='#cc8943',        # amber wood / sauce glaze
    foam='#f8f3ea',
    slate='#5e5850',        # charcoal terrazzo flecks / clock hands
    water='#749ca3',        # soft muted ceramic jar / crate
    waterDeep='#4f7278',
    leaf='#7b9f61',         # window planter foliage & green emblem
    leafDark='#51723f',
    leafB='#9ab87d',
    petalA='#ecc09e',
    petalB='#f6e6c3',
    petalC='#d5785d',
    grass='#8fa372',
    grassDeep='#6c8252',
    chalk='#f6f1e5',
    ember='#dc6440',
    glass='#d8eaec',        # sunlit window glass
    glassDeep='#b5d1d4',
    shine='#ffffff',
)

HALL_13 = dict(
    tileA='#dfd4bf', tileB='#cfc2aa', grout='#b5a68e',
    door='#a67242', doorDark='#7a502c',
    cushion='#c98e54', cushionDeep='#9a6839',
    check='#c98e54', checkDark='#9a6839',
    wood='#ad7744', woodDark='#6d4829', woodPale='#e9cfa2',
    sill='#8c623a', sillDeep='#5e4024',
    mat='#b87c4b',
)


# ------------------------------------------------------------------ warm terrazzo floor (磨石子地)
def warm_terrazzo_floor(s):
    """seamless warm terrazzo floor covering entire interior & exterior alley —
    soft organic mottling + ~1,050 tiny fine colorful aggregate chips (terracotta, cream, amber, sage, slate).
    ZERO divider strips, ZERO region borders, ZERO floor_edge/corner, ZERO trench drain!"""
    nx, ny = 48, 30
    xs = np.linspace(-5.5, 19.0, nx + 1)
    zs = np.linspace(-4.5, 12.5, ny + 1)
    verts, norms, mixes = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, z = xs[i], zs[j]
            wx, wy = s.xy(x, z)
            m = (0.10
                 + 0.08 * math.sin(x * 0.55 + z * 0.38)
                 + 0.05 * math.cos(x * 1.18 - z * 0.88)
                 + 0.03 * math.sin(x * 2.2 + z * 1.9))
            dist_in = max(abs(x - 6.5) - 6.2, abs(z - 4.0) - 3.6, 0.0)
            m = float(np.clip(m + 0.08 * min(dist_in, 2.0), 0.0, 0.52))
            verts.append((wx, wy, -0.002))
            norms.append((0, 0, 1))
            mixes.append(m)
    faces = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + nx + 1, a + 1))
            faces.append((a + 1, a + nx + 1, a + nx + 2))
    s.out.append(P_('pave', np.array(verts), np.array(faces), np.array(norms), np.array(mixes)))

    rng = np.random.default_rng(103)
    chips = ('pot', 'gold', 'trim', 'slate', 'paveDeep', 'leaf')
    for _ in range(1050):
        px = float(rng.uniform(-1.5, 14.5))
        pz = float(rng.uniform(0.15, 8.6))
        wx, wy = s.xy(px, pz)
        r = float(rng.uniform(0.009, 0.019))
        sl = chips[int(rng.integers(0, len(chips)))]
        ang0 = float(rng.uniform(0, math.tau))
        n = 5
        pts = [(wx + math.cos(ang0 + k * math.tau / n) * r, wy + math.sin(ang0 + k * math.tau / n) * r * float(rng.uniform(0.75, 1.15)), -0.0005) for k in range(n)]
        s.out.append(P_(sl, pts, [(0, 1, 2), (0, 2, 3), (0, 3, 4)], [V(0, 0, 1)] * n, float(rng.uniform(0.08, 0.30))))


# ------------------------------------------------------------------ light-wood beadboard wainscot & cream tile kitchen backsplash
def wood_wainscot_wall(x0, x1, y_face, z0=0.0, z1=0.52, normal=(0, -1, 0), pitch=0.14):
    """vertical light honey-wood beadboard wainscot dado with beveled top cap rail & baseboard"""
    out = []
    nx, ny, nz = normal
    off = 0.006 * ny
    yf = y_face + off
    L = abs(x1 - x0)
    n = max(int(round(L / pitch)), 2)
    step = (x1 - x0) / n
    out.append(S.quad('wainDeep', [(x0, y_face, z0), (x1, y_face, z0), (x1, y_face, z1), (x0, y_face, z1)], normal, 0.22))
    for i in range(n):
        xa = x0 + i * step + (0.004 if x1 > x0 else -0.004)
        xb = x0 + (i + 1) * step - (0.004 if x1 > x0 else -0.004)
        sl = 'wain' if i % 2 == 0 else 'wainB'
        pts = [(xa, yf, z0 + 0.06), (xb, yf, z0 + 0.06), (xb, yf, z1 - 0.03), (xa, yf, z1 - 0.03)]
        if ny > 0:
            pts = pts[::-1]
        out.append(S.quad(sl, pts, normal, 0.03 + 0.05 * (i % 3)))
    cx = (x0 + x1) * 0.5
    out += fbox('woodDark', L + 0.01, 0.034, 0.062, cx, y_face + 0.012 * ny, z0 + 0.031, mix=0.16)
    out += fbox('cap', L + 0.02, 0.044, 0.038, cx, y_face + 0.016 * ny, z1 - 0.012, mix=0.10)
    return out


def cream_square_tiles(x0, x1, y_face, z0, z1, normal=(0, -1, 0), sz=0.16):
    """warm cream square ceramic backsplash tiles (kitchen zone only — distinct from 1-2's full subway tile!)"""
    out = []
    ny = normal[1]
    L, H = abs(x1 - x0), z1 - z0
    cols, rows = max(int(round(L / sz)), 1), max(int(round(H / sz)), 1)
    cw, rh = L / cols, H / rows
    gap = 0.005
    out.append(S.quad('grout', [(x0, y_face, z0), (x1, y_face, z0), (x1, y_face, z1), (x0, y_face, z1)], normal, 0.22))
    yf = y_face + 0.006 * ny
    for r in range(rows):
        for c in range(cols):
            xa, xb = x0 + c * cw + gap * 0.5, x0 + (c + 1) * cw - gap * 0.5
            za, zb = z0 + r * rh + gap * 0.5, z0 + (r + 1) * rh - gap * 0.5
            sl = 'tile' if (r + c) % 3 != 0 else 'tileB'
            pts = [(xa, yf, za), (xb, yf, za), (xb, yf, zb), (xa, yf, zb)]
            if ny > 0:
                pts = pts[::-1]
            out.append(S.quad(sl, pts, normal, 0.02 + 0.05 * ((r * 3 + c) % 4)))
    return out


# ------------------------------------------------------------------ hero prop 1: row of carved wooden menu plaques (牆上一排木頭菜牌)
def wooden_menu_plaques(n=6, spacing=0.255):
    """horizontal mahogany peg rail holding a neat row of hanging vertical carved wooden menu plaques
    with distinct sculpted 3D food emblems (NO text, NO bare color blocks!), facing -Y"""
    rw = n * spacing + 0.14
    out = []
    out += fbox('woodDark', rw, 0.032, 0.046, 0, -0.016, 0.21, mix=0.14)
    out += fbox('wood', rw + 0.04, 0.024, 0.020, 0, -0.012, 0.238, mix=0.10)
    for i in range(n):
        x = (i - (n - 1) / 2) * spacing
        out.append(smooth_rivet('gold', x, -0.032, 0.21, r=0.010, normal=(0, -1, 0)))
        out.append(post('rope', (x - 0.045, -0.026, 0.205), (x - 0.045, -0.026, 0.145), 0.004, 0.004, 6, k=2))
        out.append(post('rope', (x + 0.045, -0.026, 0.205), (x + 0.045, -0.026, 0.145), 0.004, 0.004, 6, k=2))
        sl = 'woodPale' if i % 2 == 0 else 'trim'
        out += fbox('woodDark', 0.195, 0.020, 0.30, x, -0.022, -0.005, mix=0.16)
        out += fbox(sl, 0.168, 0.022, 0.272, x, -0.028, -0.005, mix=0.04)
        # Small top brass bar & bottom carved bead accent
        out += fbox('gold', 0.125, 0.018, 0.014, x, -0.039, 0.105, mix=0.08)
        out += fbox('wood', 0.110, 0.016, 0.012, x, -0.039, -0.112, mix=0.10)
        # Distinct sculpted 3D food icon on each wooden plaque!
        k = i % 6
        if k == 0:  # braised pork rice bowl
            out += fbox('water', 0.105, 0.014, 0.040, x, -0.040, -0.030, mix=0.08)
            out.append(S.blob('trim', (x, -0.042, 0.005), (0.048, 0.014, 0.030), 14, 6, low=-0.4, mix=0.02))
            out.append(S.blob('potDeep', (x + 0.006, -0.048, 0.014), (0.032, 0.010, 0.018), 12, 6, low=-0.6, mix=0.10))
        elif k == 1:  # tomato soup bowl
            out += fbox('pot', 0.108, 0.014, 0.036, x, -0.040, -0.026, mix=0.08)
            out += fbox('red', 0.092, 0.016, 0.018, x, -0.042, -0.002, mix=0.04)
            t = np.linspace(0, 1, 6)
            out += tapered_tube('foam', np.c_[x + np.sin(t * 4) * 0.010, np.full(6, -0.046), 0.018 + t * 0.048], [0.007] * 6, sides=6, mix=0.02)
        elif k == 2:  # carved tomato
            out.append(S.blob('red', (x, -0.042, -0.008), (0.046, 0.016, 0.038), 16, 8, low=-0.8, mix=0.04))
            out.append(post('leaf', (x, -0.046, 0.028), (x + 0.018, -0.046, 0.048), 0.010, 0.006, 6, k=2))
        elif k == 3:  # mini soup pot
            out += fbox('iron', 0.096, 0.016, 0.048, x, -0.040, -0.018, mix=0.16)
            out += fbox('crisp', 0.108, 0.016, 0.016, x, -0.042, 0.014, mix=0.06)
            out.append(S.blob('wood', (x, -0.044, 0.036), (0.018, 0.010, 0.012), 10, 6, low=-0.7))
        elif k == 4:  # leafy greens
            for dx, tilt in ((-0.022, -0.018), (0.0, 0.0), (0.022, 0.018)):
                out.append(post('leaf', (x, -0.042, -0.046), (x + dx + tilt, -0.042, 0.034), 0.018, 0.008, 8, k=2, mix=0.08))
        else:       # chopsticks & white bowl
            out += fbox('trim', 0.102, 0.016, 0.038, x, -0.040, -0.026, mix=0.02)
            out += fbox('gold', 0.112, 0.016, 0.014, x, -0.042, -0.004, mix=0.06)
            out.append(post('wood', (x - 0.020, -0.046, 0.006), (x + 0.036, -0.046, 0.062), 0.006, 0.005, 6, k=2))
            out.append(post('wood', (x - 0.002, -0.046, 0.002), (x + 0.052, -0.046, 0.054), 0.006, 0.005, 6, k=2))
    return out


# ------------------------------------------------------------------ hero prop 2: classic vintage round mahogany wall clock (老掛鐘)
def vintage_wall_clock(r=0.20):
    """3-layer classic Taiwanese vintage round mahogany wall clock facing -Y (center at origin):
    1. Turned beveled dark-mahogany wooden bezel (28 sides) + brass inner trim ring
    2. Warm ivory clock dial + 12 raised brass hour tick markers
    3. Sculpted black hour/minute hands, slender red second hand & domed brass pivot cap!"""
    m = 28
    out = [
        post('woodDark', (0, 0.0, 0), (0, -0.042, 0), r * 1.08, r * 1.02, m, k=2, mix=0.14),
        post('wood', (0, -0.042, 0), (0, -0.052, 0), r * 1.00, r * 0.94, m, k=2, mix=0.08),
        post('gold', (0, -0.050, 0), (0, -0.058, 0), r * 0.90, r * 0.88, m, k=2, mix=0.08),
        post('trim', (0, -0.056, 0), (0, -0.062, 0), r * 0.85, r * 0.85, m, k=2, mix=0.02),
    ]
    # 12 raised brass hour tick markers (12, 3, 6, 9 slightly bolder!)
    for i in range(12):
        a = i * math.tau / 12
        major = (i % 3 == 0)
        r0 = r * (0.64 if major else 0.70)
        r1 = r * 0.79
        out.append(post('gold' if major else 'slate',
                        (math.sin(a) * r0, -0.066, math.cos(a) * r0),
                        (math.sin(a) * r1, -0.066, math.cos(a) * r1),
                        0.008 if major else 0.005, 0.008 if major else 0.005, 6, k=2, mix=0.12))
    # Hour (pointing ~10:10 cozy morning/lunch!), minute, slender red second hand
    out.append(post('slate', (0, -0.070, 0), (-r * 0.34, -0.070, r * 0.24), 0.011, 0.007, 8, k=2, mix=0.22))
    out.append(post('slate', (0, -0.072, 0), (r * 0.44, -0.072, r * 0.36), 0.008, 0.005, 8, k=2, mix=0.22))
    out.append(post('red', (0, -0.075, -r * 0.14), (r * 0.12, -0.075, r * 0.62), 0.004, 0.004, 6, k=2, mix=0.06))
    out.append(smooth_rivet('gold', 0, -0.076, 0, r=0.018, normal=(0, -1, 0)))
    # Small decorative bottom brass finial pendant tab
    out += fbox('woodDark', 0.068, 0.036, 0.056, 0, -0.022, -r * 1.12, mix=0.14)
    out.append(smooth_rivet('gold', 0, -0.042, -r * 1.12, r=0.012, normal=(0, -1, 0)))
    return out


def vintage_wall_sconce():
    """warm pleated-linen & brass old-house wall sconce lamp facing -Y"""
    out = [
        post('woodDark', (0, 0, 0), (0, -0.026, 0), 0.062, 0.058, 16, k=2, mix=0.14),
        post('gold', (0, -0.024, 0), (0, -0.092, 0.02), 0.010, 0.010, 8, k=2, mix=0.10),
        S.lathe('cloth', [(0.040, 0.092), (0.078, 0.025), (0.092, 0.0), (0.080, -0.004), (0.035, 0.088)], 18, (0, -0.095, 0.02), mix=0.05),
        S.blob('bulb', (0, -0.095, 0.010), (0.034, 0.034, 0.034), 12, 8, low=-0.95, mix=0.01),
    ]
    return out


# ------------------------------------------------------------------ counters & varied cabinets
def stone_top_13(s, x0, z0, x1, z1, along='x', n_strips=3, seed=13):
    rng = np.random.default_rng(seed)
    gap, inset = 0.004, 0.024
    xa0, ya0 = s.xy(x0, z1)
    xa1, ya1 = s.xy(x1, z0)
    xa, xb = min(xa0, xa1) + inset, max(xa0, xa1) - inset
    ya, yb = min(ya0, ya1) + inset, max(ya0, ya1) - inset
    out = []
    if along == 'x':
        step = (yb - ya) / n_strips
        for i in range(n_strips):
            sy0, sy1 = ya + i * step + gap * 0.5, ya + (i + 1) * step - gap * 0.5
            splits = [xa] + sorted([float(rng.uniform(xa + (xb - xa) * 0.25, xa + (xb - xa) * 0.78)) for _ in range(int((xb - xa) > 1.3) + 1)]) + [xb]
            for j in range(len(splits) - 1):
                px0, px1 = splits[j] + gap * 0.5, splits[j + 1] - gap * 0.5
                if px1 - px0 < 0.08:
                    continue
                tone = float(0.03 + 0.26 * ((i + j) % 3) * 0.5 + rng.uniform(-0.01, 0.06))
                out.append(S.quad('top', [(px0, sy0, TOP + 0.0018), (px1, sy0, TOP + 0.0018), (px1, sy1, TOP + 0.0018), (px0, sy1, TOP + 0.0018)], (0, 0, 1), tone))
                if j > 0:
                    out.append(S.quad('topDeep', [(px0 - gap, sy0, TOP + 0.0010), (px0, sy0, TOP + 0.0010), (px0, sy1, TOP + 0.0010), (px0 - gap, sy1, TOP + 0.0010)], (0, 0, 1), 0.30))
    else:
        step = (xb - xa) / n_strips
        for i in range(n_strips):
            sx0, sx1 = xa + i * step + gap * 0.5, xa + (i + 1) * step - gap * 0.5
            splits = [ya] + sorted([float(rng.uniform(ya + (yb - ya) * 0.25, ya + (yb - ya) * 0.78)) for _ in range(int((yb - ya) > 1.3) + 1)]) + [yb]
            for j in range(len(splits) - 1):
                py0, py1 = splits[j] + gap * 0.5, splits[j + 1] - gap * 0.5
                if py1 - py0 < 0.08:
                    continue
                tone = float(0.03 + 0.26 * ((i + j) % 3) * 0.5 + rng.uniform(-0.01, 0.06))
                out.append(S.quad('top', [(sx0, py0, TOP + 0.0018), (sx1, py0, TOP + 0.0018), (sx1, py1, TOP + 0.0018), (sx0, py1, TOP + 0.0018)], (0, 0, 1), tone))
    return out


def old_house_counter(s, pts, doors_spec=(), joints=(), slats_sides=False):
    p = [(*s.xy(x, z), rr * T) for x, z, rr in pts]
    s.waist += [[x, z] for x, z, rr in pts if .45 < rr and [x, z] not in s.waist]
    a = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
    O = K.plan(p if a > 0 else p[::-1], Q(.25, .35))
    s.solid += K.counter(O, [(*s.xy(x, z), yaw, w) for x, z, yaw, w in doors_spec], body='cab', front='cabDoor', top='top')
    for a_, b_ in joints:
        a_, b_ = s.xy(*a_), s.xy(*b_)
        d = unit((b_ - a_)[None])[0]
        n = np.array([-d[1], d[0]]) * 0.0028
        s.solid.append(S.quad('topDeep', [(*(a_ + n), TOP + .0009), (*(a_ - n), TOP + .0009), (*(b_ - n), TOP + .0009), (*(b_ + n), TOP + .0009)], (0, 0, 1), .16))
    if slats_sides:
        s.solid += K.slats(O, 0.12, TOP - 0.058, 0.032, pitch=0.15, slot='cab', gap=0.008)
    s.solid.append(solid('woodDark', lambda i=0.: O(0.022 + i), [(0.016, 0.06, 0, -1), (0, 0.06, 1, 0), (0, 0.125, 1, 0), (0.016, 0.125, 0, 1)], 0.16))
    s.solid.append(solid('wood', lambda i=0.: O(0.026 + i), [(0.014, TOP - 0.062, 0, -1), (0, TOP - 0.062, 1, 0), (0, TOP - 0.038, 1, 0), (0.014, TOP - 0.038, 0, 1)], 0.10))
    pm, mm = O(0.070)
    s.shade.append(K.shade(np.vstack([pm, pm[:1]]), np.vstack([mm, mm[:1]]), 0.18, 0.0024))
    return O


# ------------------------------------------------------------------ main 1-3 shop builder
def shop_1_3():
    # Big diagonal corner cut at front-left (0, 6.0) -> (2.05, 8.0) -> large diagonal window!
    pts = [(-.02, -.02, 0), (13.02, -.02, 0), (13.02, 8.02, 0), (2.02, 8.02, 0), (-.02, 6.02, 0)]
    s = Shop(
        '1-3',
        VENUE,
        MAP_13,
        pts,
        lambda x, z: np.full(np.shape(z), HIGH),
        dict(cell=[3, 0], yaw=0, venue=VENUE),
        dict(plates=[[7, 7]], wash=[8, 7], washed=[10, 7]),
        PAL_13,
    )
    s.hall = HALL_13

    # 1. SEAMLESS WARM TERRAZZO FLOOR (磨石子地 — NO divider strip, NO border frame, NO trench drain!)
    warm_terrazzo_floor(s)

    bx = lambda c: float(s.xy(c, 0)[0])
    by = float(s.xy(0, 0)[1]) + 0.04
    lx = float(s.xy(0, 0)[0]) - 0.04
    rx = float(s.xy(13.0, 0)[0]) + 0.04
    zy = lambda r: float(s.xy(0, r)[1])
    fy_front = zy(8.0) - 0.04

    # 2. BACK CREAM-YELLOW WALL WITH ENTRANCE DOOR CUTOUT AT (3, 0) & LIGHT-WOOD WAINSCOT
    # Door opening spans c=2.92..4.08 (width ~0.87m matches door_alley!)
    for c0, c1, is_kitch in ((-0.08, 2.92, False), (4.08, 13.08, True)):
        w_seg = (c1 - c0) * T
        cx = (c0 + c1) * 0.5
        s.solid += move(fbox('wall', w_seg, 0.28, HIGH, 0, 0.14, HIGH / 2, mix=0.08), t=(bx(cx), by, 0.0))
        s.solid += move(fbox('cap', w_seg + 0.04, 0.34, 0.07, 0, 0.14, HIGH + 0.035, mix=0.14), t=(bx(cx), by, 0.0))
        if not is_kitch:
            s.solid += wood_wainscot_wall(bx(c0 + 0.04), bx(c1 - 0.02), by - 0.008, 0.0, 0.52, normal=(0, -1, 0))
        else:
            # Dining portion left of x=8 gets wainscot; kitchen portion (8..13) gets cream square tile backsplash!
            s.solid += wood_wainscot_wall(bx(c0 + 0.02), bx(7.98), by - 0.008, 0.0, 0.52, normal=(0, -1, 0))
            s.solid += cream_square_tiles(bx(8.0), bx(13.0), by - 0.008, 0.48, 1.06, normal=(0, -1, 0))
    # Header lintel wall above entrance door E (c=2.92..4.08, z=1.18..HIGH — strictly clear of doorway clearance!)
    s.solid += move(fbox('wall', 1.16 * T + 0.04, 0.28, HIGH - 1.18, 0, 0.14, (1.18 + HIGH) * 0.5, mix=0.08), t=(bx(3.50), by, 0.0))
    s.solid += move(fbox('cap', 1.16 * T + 0.06, 0.34, 0.07, 0, 0.14, HIGH + 0.035, mix=0.14), t=(bx(3.50), by, 0.0))
    # Short cozy honey-wood & cream transom ledge flush on outer wall above doorway
    s.solid += move(fbox('woodDark', 1.32 * T, 0.08, 0.055, 0, 0.02, 1.21, mix=0.14), t=(bx(3.50), by, 0.0))
    s.solid += move(fbox('trim', 1.24 * T, 0.05, 0.14, 0, 0.02, 1.30, mix=0.04), t=(bx(3.50), by, 0.0))

    # Right kitchen wall (x=13, z=0..8) cut to h=1.08m with warm cream plaster + coping
    RH = 1.08
    s.solid += move(fbox('wall', 0.20, 8.04 * T, RH, 0.10, 0, RH / 2, mix=0.08), t=(rx, zy(4.0), 0.0))
    s.solid += move(fbox('cap', 0.25, 8.08 * T, 0.06, 0.10, 0, RH + 0.03, mix=0.14), t=(rx, zy(4.0), 0.0))

    # Left wall (x=0, z=0..6.52) extended flush to join diagonal front-left window with ZERO gap!
    LH = 1.04
    s.solid += move(fbox('wall', 0.18, 6.54 * T, LH, -0.09, 0, LH / 2, mix=0.08), t=(lx, zy(3.26), 0.0))
    s.solid += move(fbox('cap', 0.24, 6.58 * T, 0.06, -0.09, 0, LH + 0.03, mix=0.14), t=(lx, zy(3.26), 0.0))
    # Rear neighbor warm brick wall & small courtyard edge visible behind door/left/right
    s.out += move(fbox('brick', 5.2 * T, 0.24, 1.15, 0, 0.12, 0.575, mix=0.12), t=(bx(-2.8), by + 0.65, 0.0))
    s.out += move(fbox('cap', 5.28 * T, 0.30, 0.06, 0, 0.12, 1.18, mix=0.14), t=(bx(-2.8), by + 0.65, 0.0))
    s.out += move(fbox('brick', 5.4 * T, 0.24, 1.15, 0, 0.12, 0.575, mix=0.12), t=(bx(15.6), by + 0.65, 0.0))
    s.out += move(fbox('cap', 5.48 * T, 0.30, 0.06, 0, 0.12, 1.18, mix=0.14), t=(bx(15.6), by + 0.65, 0.0))

    # 3. LARGE DIAGONAL WINDOW AT FRONT-LEFT CORNER (左前角大斜窗: (0, 6.45) -> (2.02, 8.14) — >=0.40m head clearance!)
    pw0 = (lx, zy(6.48))
    pw1 = (bx(2.02), fy_front - 0.14)
    dw = np.array(pw1) - np.array(pw0)
    Lw = float(np.linalg.norm(dw))
    ang_w = math.degrees(math.atan2(dw[1], dw[0]))
    mid_w = (np.array(pw0) + np.array(pw1)) * 0.5
    Rw = np.array([[math.cos(math.radians(ang_w)), -math.sin(math.radians(ang_w)), 0],
                   [math.sin(math.radians(ang_w)), math.cos(math.radians(ang_w)), 0],
                   [0, 0, 1]])
    # Low warm wainscot knee wall (h=0.30m) + wide beveled honey-wood window sill + 3-pane tall mullions + real glass!
    s.solid += move(fbox('wain', Lw + 0.16, 0.22, 0.30, 0, 0.0, 0.15, mix=0.08), Rw, (mid_w[0], mid_w[1], 0.0))
    s.solid += move(fbox('woodDark', Lw + 0.18, 0.26, 0.048, 0, 0.0, 0.312, mix=0.14), Rw, (mid_w[0], mid_w[1], 0.0))
    s.solid += move(fbox('wood', Lw + 0.18, 0.20, 0.056, 0, 0.0, 0.78, mix=0.08), Rw, (mid_w[0], mid_w[1], 0.0))
    # Window vertical wood posts (4 mullions dividing 3 generous clear sunlit panes + horizontal transom & brass latch!)
    for u_m in np.linspace(-Lw * 0.46, Lw * 0.46, 4):
        s.solid += move(fbox('woodDark', 0.058, 0.16, 0.47, float(u_m), 0.0, 0.545, mix=0.14), Rw, (mid_w[0], mid_w[1], 0.0))
    s.solid += move(fbox('woodDark', Lw * 0.94, 0.06, 0.032, 0.0, 0.0, 0.62, mix=0.14), Rw, (mid_w[0], mid_w[1], 0.0))
    s.solid += move([smooth_rivet('gold', 0.0, -0.095, 0.46, r=0.012, normal=(0, -1, 0))], Rw, (mid_w[0], mid_w[1], 0.0))
    # Subtle glass glint panel filling the diagonal window bay!
    gl = [(-Lw * 0.46, 0.0, 0.336), (Lw * 0.46, 0.0, 0.336), (Lw * 0.46, 0.0, 0.752), (-Lw * 0.46, 0.0, 0.752)]
    s.glass += move([S.quad('glass', gl, (0, -1, 0), 0.12)], Rw, (mid_w[0], mid_w[1], 0.0))
    # Cozy exterior wooden flower planter box outside diagonal window with sculpted LEAFY foliage tufts (NO tennis-ball spheres!)
    s.out += move(fbox('wood', Lw * 0.86, 0.22, 0.18, 0, -0.26, 0.09, mix=0.10), Rw, (mid_w[0], mid_w[1], 0.0))
    s.out += move(fbox('woodDark', Lw * 0.90, 0.25, 0.032, 0, -0.26, 0.185, mix=0.14), Rw, (mid_w[0], mid_w[1], 0.0))
    s.out += move(fbox('kick', Lw * 0.80, 0.16, 0.018, 0, -0.26, 0.186, mix=0.30), Rw, (mid_w[0], mid_w[1], 0.0))
    for k_f, fx_p in enumerate(np.linspace(-Lw * 0.30, Lw * 0.30, 5)):
        tuft = []
        for a_l in np.linspace(0, math.tau, 5, endpoint=False):
            aa = a_l + k_f * 0.5
            tuft.append(post('leaf' if (k_f + int(a_l)) % 2 == 0 else 'leafB',
                             (float(fx_p), -0.26, 0.19),
                             (float(fx_p) + math.cos(aa) * 0.11, -0.26 + math.sin(aa) * 0.09, 0.27 + 0.03 * (k_f % 2)),
                             0.024, 0.042, 6, k=2, mix=0.06))
        s.out += move(tuft, Rw, (mid_w[0], mid_w[1], 0.0))

    # Low front dining wainscot wall (c=2.02..7.0, h=0.46m so ALL 3 round tables & seated guests stay 100% clear!)
    fw_len = (7.0 - 2.02) * T
    s.solid += move(fbox('wall', fw_len, 0.18, 0.44, 0, 0, 0.22, mix=0.08), t=(bx(4.51), fy_front, 0.0))
    s.solid += move(fbox('cap', fw_len + 0.04, 0.24, 0.046, 0, 0, 0.458, mix=0.12), t=(bx(4.51), fy_front, 0.0))
    s.solid += move(fbox('wain', fw_len - 0.08, 0.04, 0.32, 0, 0.10, 0.20, mix=0.06), t=(bx(4.51), fy_front, 0.0))

    # Soft ground ambient shade along main walls
    s.shade.append(K.shade(np.array([(bx(0.0), by - 0.02), (bx(13.0), by - 0.02)]), np.array([(0, -1), (0, -1)]), 0.24, 0.0024))
    s.shade.append(K.shade(np.array([(lx + 0.02, zy(6.0)), (lx + 0.02, zy(0.0))]), np.array([(1, 0), (1, 0)]), 0.20, 0.0024))
    s.shade.append(K.shade(np.array([(rx - 0.02, zy(0.0)), (rx - 0.02, zy(8.0))]), np.array([(-1, 0), (-1, 0)]), 0.20, 0.0024))

    # 4. HERO SIGNATURE PROPS ON BACK CREAM WALL (wooden menu plaques + vintage round clock + sconces!)
    # (A) Vintage round mahogany wall clock (老掛鐘) prominently left of door!
    s.solid += move(vintage_wall_clock(0.20), t=(bx(1.48), by - 0.015, 0.96))
    # (B) Row of 6 carved wooden menu plaques (牆上一排木頭菜牌) prominently right of door!
    s.solid += move(wooden_menu_plaques(n=6, spacing=0.255), t=(bx(5.88), by - 0.016, 0.86))
    # (C) Cozy vintage pleated-linen wall sconces flanking the doorway!
    for sc_x in (2.56, 4.44):
        s.solid += move(vintage_wall_sconce(), t=(bx(sc_x), by - 0.014, 0.94))
    # (D) Kitchen backsplash hanging brass utensil rail, wood spice shelf & wall fan (clearly right kitchen!)
    Rx_wall = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    s.solid += move(S.rail(0.68, [(-0.22, S.tool('ladle')), (0.0, S.tool('turner', 0.23)), (0.22, S.tool('ladle', 0.21))]), Rx_wall, (bx(9.20), by - 0.018, 0.92))
    s.solid += move(S.shelf(0.62, [(-0.20, S.bottle('pot', 0.17, 0.026)), (-0.09, S.bottle('crisp', 0.15, 0.025)), (0.06, S.jar(0.038, 0.085, fill='red')), (0.20, S.jar(0.038, 0.095, fill='gold'))]), Rx_wall, (bx(10.85), by - 0.018, 0.84))
    s.solid.append(post('woodDark', (bx(12.20), by - 0.010, 0.90), (bx(12.20), by - 0.022, 0.90), 0.165, 0.165, 24, k=2, mix=0.12))
    s.solid += move(S.wall_fan(0.145), Rx_wall, (bx(12.20), by - 0.022, 0.90))
    # Classic tear-off calendar on far left dining wall above wainscot
    s.solid += move(S.calendar(0.22, 0.30), Rx_wall, (bx(0.58), by - 0.016, 0.92))

    # 5. COUNTERS, PASS DIVIDER, VARIED WOOD CABINETS & QUIET CREAM STONE TOPS
    # Left playable stubs: (0,4)= (0,5)=
    old_house_counter(s, [(0.0, 4.0, 0.0), (1.0, 4.0, 0.03), (1.0, 6.0, 0.03), (0.0, 6.0, 0.0)],
                      doors_spec=[(1.0 - 0.034 / T, 4.5, -90, 0.58), (1.0 - 0.034 / T, 5.5, -90, 0.58)],
                      joints=[((0.04, 5.0), (0.96, 5.0))])
    s.solid += stone_top_13(s, 0.0, 4.0, 1.0, 6.0, along='y', n_strips=3, seed=13)

    # Center pass divider counter separating dining (left) & kitchen (right): (7,2)= (7,3)= (7,4)= (7,5)=
    old_house_counter(s, [(7.0, 2.0, 0.04), (8.0, 2.0, 0.04), (8.0, 6.0, 0.04), (7.0, 6.0, 0.04)],
                      doors_spec=[(7.0 + 0.034 / T, z + 0.5, 90, 0.58) for z in range(2, 6)] + [(8.0 - 0.034 / T, z + 0.5, -90, 0.58) for z in range(2, 6)],
                      joints=[((7.04, z), (7.96, z)) for z in (3, 4, 5)])
    s.solid += stone_top_13(s, 7.0, 2.0, 8.0, 6.0, along='y', n_strips=3, seed=26)

    # Kitchen back row: (8,0)1 (9,0)C (10,0)= (11,0)C
    old_house_counter(s, [(8.0, 0.0, 0.0), (12.0, 0.0, 0.0), (12.0, 1.0, 0.03), (8.0, 1.0, 0.03)],
                      joints=[((x, 0.04), (x, 0.96)) for x in (9, 10, 11)])
    # Mixed cabinet fronts across (8,0)..(11,0)
    _, fy_k = s.xy(0.0, 1.0 - 0.034 / T)
    fy_k -= 0.012
    for cx, kind in ((8.5, 'doorL'), (9.5, 'drawers3'), (10.5, 'shelf'), (11.5, 'doorR')):
        dx = float(s.xy(cx, 0)[0])
        if kind in ('doorL', 'doorR'):
            fl = 1 if kind == 'doorL' else -1
            s.solid += fbox('woodDark', 0.58, 0.020, 0.34, dx, fy_k, 0.28, mix=0.14)
            s.solid += fbox('cabDoor', 0.52, 0.024, 0.28, dx, fy_k - 0.006, 0.28, mix=0.05)
            s.solid.append(smooth_rivet('gold', dx + fl * 0.18, fy_k - 0.020, 0.28, r=0.015, normal=(0, -1, 0)))
        elif kind == 'drawers3':
            for rz in (0.16, 0.275, 0.39):
                s.solid += fbox('woodDark', 0.58, 0.020, 0.098, dx, fy_k, rz, mix=0.15)
                s.solid += fbox('cabDoor', 0.53, 0.024, 0.080, dx, fy_k - 0.006, rz, mix=0.06)
                s.solid += fbox('gold', 0.090, 0.020, 0.018, dx, fy_k - 0.022, rz, mix=0.08)
        else:
            s.solid += fbox('kick', 0.58, 0.016, 0.34, dx, fy_k + 0.002, 0.28, mix=0.35)
            s.solid += fbox('wood', 0.58, 0.044, 0.028, dx, fy_k - 0.012, 0.26, mix=0.08)
            s.solid += fbox('trim', 0.18, 0.036, 0.052, dx - 0.10, fy_k - 0.012, 0.30, mix=0.06)
            s.solid += fbox('cloth', 0.17, 0.036, 0.048, dx - 0.10, fy_k - 0.012, 0.348, mix=0.08)
            s.solid += fbox('metal', 0.10, 0.036, 0.10, dx + 0.13, fy_k - 0.012, 0.325, mix=0.12)
    s.solid += stone_top_13(s, 8.0, 0.0, 12.0, 1.0, along='x', n_strips=3, seed=39)

    # Kitchen right row: (12,1)2 (12,2)= (12,3)3 (12,4)S (12,5)S (12,6)S
    old_house_counter(s, [(12.0, 1.0, 0.03), (13.0, 1.0, 0.0), (13.0, 7.0, 0.0), (12.0, 7.0, 0.03)],
                      doors_spec=[(12.0 + 0.034 / T, z + 0.5, 90, 0.58) for z in (1, 2, 3)],
                      joints=[((12.04, z), (12.96, z)) for z in range(2, 7)],
                      slats_sides=True)
    s.solid += stone_top_13(s, 12.0, 1.0, 13.0, 4.0, along='y', n_strips=3, seed=52)

    # Kitchen front row: (7,7)D (8,7)W [gap at (9,7)T] (10,7)= (11,7)S
    old_house_counter(s, [(7.0, 7.0, 0.03), (9.0, 7.0, 0.03), (9.0, 8.0, 0.0), (7.0, 8.0, 0.0)],
                      joints=[((8.0, 7.04), (8.0, 7.96))], slats_sides=True)
    old_house_counter(s, [(10.0, 7.0, 0.03), (12.0, 7.0, 0.03), (12.0, 8.0, 0.0), (10.0, 8.0, 0.0)],
                      joints=[((11.0, 7.04), (11.0, 7.96))], slats_sides=True)
    s.solid += stone_top_13(s, 10.0, 7.0, 11.0, 8.0, along='x', n_strips=3, seed=65)

    # 6. NON-COUNTER `#` CORNERS (dark low boards, authentic old-house props, zero fake counters!)
    s.step([(0.0, 0.0, 0), (1.0, 0.0, 0), (1.0, 4.0, 0), (0.0, 4.0, 0)], 0.08, 'woodDark', 'kick')
    s.put(S.water_jar(0.18, 0.34, 'pot'), 0.44, 0.56, 0.08, 0)
    s.put(S.steamers(4, 0.16), 0.48, 1.38, 0.08, 0)
    s.put(S.pickle_jar('water', 0.095, 0.21), 0.42, 2.02, 0.08, 0)
    # Neatly folded linen cloth stack + wicker storage basket filling (0,2.6..3.5)# warmly (NO food lookalikes!)
    s.put(S.basket(0.32, 0.26, 0.15, 'woodPale'), 0.48, 2.75, 0.08, 8)
    s.put(S.stool_stack(2, 'wood', 0.24), 0.48, 3.45, 0.08, -10)
    # Cozy single warm leafy plant tucked cleanly near the big diagonal window inside corner!
    s.put([cap('potDeep', np.c_[disc(0.11, 24)(0)[0], np.full(24, 0.015)], (0, 0, 1), 0.20), post('potDeep', (0, 0, 0), (0, 0, 0.015), 0.112, 0.102, 24, k=2)], 0.48, 6.18, 0.0, 0)
    s.put(S.pot_plant('leafy', 1.15, 3, 'pot'), 0.48, 6.18, 0.015, 0)

    # (12,0)# back-right kitchen corner
    s.step([(12.0, 0.0, 0), (13.0, 0.0, 0), (13.0, 1.0, 0), (12.0, 1.0, 0)], 0.08, 'woodDark', 'kick')
    s.put(S.sack(0.75, slot='rope', full='trim'), 12.48, 0.48, 0.08, 20)

    # (12,7)# front-right kitchen corner: strapped gas bottle + small stool
    s.step([(12.0, 7.0, 0), (13.0, 7.0, 0), (13.0, 8.0, 0), (12.0, 8.0, 0)], 0.08, 'woodDark', 'kick')
    gx, gy = s.xy(12.46, 7.46)
    s.put(S.gas_bottle('water', 0.40, 0.11), 12.46, 7.46, 0.08, 0)
    s.solid += move([S.ring2('iron', (0, 0), 0.120, 0.015, 0.28, n=24, mix=0.18)], t=(gx, gy, 0.0))
    s.solid += fbox('iron', 0.032, 0.26, 0.024, gx, gy + 0.20, 0.28, mix=0.18)

    # 7. COHESIVE EXTERIOR ALLEY PROPS (pulled clearly visible beside side walls, aircon mounted FLUSH on right wall!)
    s.put(S.drink_crates(2, slots=('pot', 'water'), w=0.34, d=0.25, h=0.18), -1.30, 1.35, 0.0, 10, to='out')
    s.put(S.stool_stack(3, 'wood', 0.24), -1.25, 2.15, 0.0, -14, to='out')
    # Cozy wooden bench along left outer alley wall
    s.out += move(fbox('wood', 0.28, 1.15, 0.055, 0, 0, 0.28, mix=0.08) + [p for dy in (-0.44, 0.44) for p in fbox('woodDark', 0.24, 0.06, 0.26, 0, dy, 0.13, mix=0.16)], t=(lx - 0.34, zy(3.65), 0.0))
    s.put(S.stool_stack(3, 'pot', 0.24), -1.08, 5.45, 0.0, 16, to='out')
    # Right outer wall: aircon mounted cleanly on right wall with L-brackets (NOT floating in alley!)
    Rz_right = np.array([[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]])
    s.out += move(S.aircon(0.58, 0.38, 0.24), Rz_right, (rx + 0.33, zy(1.55), 0.14))
    for bz_off in (1.32, 1.78):
        s.out += fbox('iron', 0.24, 0.034, 0.032, rx + 0.22, zy(bz_off), 0.14, mix=0.20)
        s.out += fbox('iron', 0.032, 0.034, 0.16, rx + 0.12, zy(bz_off), 0.06, mix=0.20)
    s.put(S.drink_crates(2, slots=('gold', 'pot'), w=0.34, d=0.25, h=0.18), 14.05, 2.75, 0.0, -8, to='out')
    s.put(S.stool_stack(4, 'water', 0.24), 14.10, 3.55, 0.0, 18, to='out')
    s.put(S.drink_crates(1, slots=('pot',), w=0.34, d=0.25, h=0.18), 14.05, 6.65, 0.0, 6, to='out')
    s.put(S.stool_stack(2, 'wood', 0.24), 14.10, 7.35, 0.0, -12, to='out')

    s.floor = []
    return s


# ------------------------------------------------------------------ standalone fine-only builder & QA
def build_1_3():
    LIGHT[0] = False
    s = shop_1_3()
    g = 17.0
    plane = P_('wall', [(-g, -g, -.001), (g, -g, -.001), (g, g, -.001), (-g, g, -.001)], [(0, 1, 2), (0, 2, 3)], np.tile(V(0, 0, 1), (4, 1)))
    block = [p for p in s.solid + s.out if p.slot not in ('line', 'foam', 'water')]
    bake_ao(block + [plane], s.solid + s.out, Q(80, 128), .42)
    for p in s.glass + s.shade:
        p.ao = np.ones(len(p.v))
    out = {}
    tall = lambda p: p.v[:, 2].max() > .60
    for name, ps in (('', [p for p in s.solid if not tall(p)]), ('_walls', [p for p in s.solid if tall(p)]), ('_out', s.out), ('_glass', s.glass), ('_shade', s.shade)):
        done = []
        for p in ps:
            ao = np.clip(p.ao, 0, 1)
            ao = np.ones(len(ao)) if p.slot in SH.DRY else .25 + .75 * ao
            slot = 'kick' if p.slot == 'shade' else p.slot
            p.color = np.stack([p.mix if name == '_shade' else ao, np.full(len(p.v), SH.SLOTS.index(slot) / 63), p.mix], 1)
            done.append(p)
        out[name] = SH.weld(done) if done else (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32), np.zeros((0, 3), np.float32), np.zeros((0, 3), np.float32))
    return s, out


def build_standalone(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    s, res = build_1_3()
    parts, n = [], {}
    for part, (v, f, nn, c) in res.items():
        if len(f) == 0:
            continue
        p = Part(f'shop_1-3{part}', 'body', 'shop', 'shop', '', v, f, nn)
        p.color, p.extras = c, dict(item=p.name)
        parts.append(p)
        n[part[1:] or 'inside'] = len(f)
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
        tris=n,
    )
    write_glb(os.path.join(out_dir, '1-3.glb'), parts)
    print('1-3 fine', n, sum(n.values()), flush=True)
    meta = dict(
        slots=SH.SLOTS,
        palette=SH.PAL,
        blend=SH.BLEND,
        gloss=SH.GLOSS,
        venues={VENUE: SH.VENUES.get(VENUE, {})},
        shops={'1-3': info},
    )
    with open(os.path.join(out_dir, '1-3.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(out_dir):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, '1-3.json')))['shops']['1-3']
    W_, H_ = meta['cells']
    qa_info = dict(
        map=meta['map'],
        waist=meta['waist'],
        door=meta['door'],
        zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=False),
    )
    p = os.path.join(out_dir, '1-3.glb')
    line, bad = qa_shops.check((p, '1-3', qa_info, False))
    print(line, flush=True)
    print('QA', 'OK' if not bad else f'{bad} PROBLEMS', flush=True)
    return bad


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '1-3')
    build_standalone(out)
    if os.environ.get('QA'):
        sys.exit(1 if run_qa(out) else 0)
