"""1-4 (後巷廚房 / Back-Alley Kitchen): cool corrugated-tin back-alley extension (後巷鐵皮加蓋).
Features a RECESSED back-left corner (左後角退縮) and SLANTED corrugated roof eaves edge (斜屋頂邊),
cool grey-blue corrugated tin walls (灰藍鐵皮), smooth architectural board-formed concrete (清水模)
with tie-rod pinholes, cool troweled concrete floor (水泥地 — NO divider strip, NO border frame,
NO trench drain!), and warm small orange industrial cage lamps (小橘燈).
Kitchen on the LEFT, dining on the RIGHT (3 round tables, chairs tucked tight), door at (7,0).
Distinctly COOL palette contrasting sharply with 1-3 (warm old-house) and 1-5 (mint/mahogany)!

Signature hero props:
  - Large riveted galvanized-steel exhaust duct running along the back/left kitchen wall (沿牆走的大排風管)
  - Tall stacks of ventilated utilitarian plastic baskets (疊高的塑膠籃) in non-counter alcoves

Single-screen standalone shop (13x8), FINE version only (no lite version yet).
    python3 art/blender/shops_1_4.py [outDir]     # QA=1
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

# Verbatim copy of origin/mac/browser-test:docs/levels/data/1-4.json grid (never alter!)
MAP_14 = [
    '#1C2C##E#####',
    '3.....,,,,,,#',
    'S....=,,hth,#',
    'S....=,,,,,,#',
    'S....=hth,t,#',
    'K....=,,,,h,#',
    'T.....,,,,,,W',
    '#4=D=##D=####',
]

# Distinctly COOL grey-blue corrugated tin + exposed concrete + warm small orange lamps!
# Strongly contrasts with 1-3 (warm cream-yellow/honey wood) and 1-5 (mint/mahogany)!
PAL_14 = dict(
    wall='#a5b0b8',         # smooth exposed board-formed concrete (清水模)
    wallDeep='#818c94',
    wain='#566d80',         # cool grey-blue corrugated tin (灰藍鐵皮)
    wainB='#667e92',
    wainDeep='#3c4e5e',
    trim='#dce3e8',         # pale galvanized flashings / enamel light rim
    trimDeep='#adb8c0',
    reveal='#c8d1d8',
    cap='#465969',          # dark slate-blue steel roof eaves / coping
    capDeep='#2e3c48',
    tile='#b7c1c8',         # cool concrete panel accent
    tileB='#a6b1b9',
    grout='#7c8790',
    brick='#838e96',        # cool grey neighbor cinderblock wall outside
    brickB='#707b83',
    brickDeep='#545f67',
    mortar='#a5aeb5',
    kick='#36414a',
    cab='#4e6678',          # cool steel-blue kitchen cabinets
    cabDeep='#354754',
    cabDoor='#5e788c',
    top='#bcc6ce',          # cool brushed-stone/stainless worktop (contrasts clearly against white sink & plates!)
    topDeep='#89959e',
    knob='#d89c4c',         # subtle brushed brass/orange hardware
    wood='#7f8b94',         # industrial grey-ash structural rail/frames (cool!)
    woodDark='#475159',     # dark steel-grey plinths & frames
    woodPale='#b8c2c9',     # light galvanized sheet / shelf plates
    cloth='#cfd6dc',        # cool folded cotton kitchen towels
    rope='#8d9aa3',
    metal='#b5c0c8',        # galvanized steel exhaust duct (大排風管)
    metalDark='#6c7882',    # riveted duct flanges, tracks, brackets
    iron='#373f47',         # dark iron hangers, straps, bolts
    lamp='#e37e32',         # warm small orange industrial cage lamp shade (小橘燈!)
    lampDeep='#a8531b',
    bulb='#ffdf9e',         # warm amber glowing filament bulb
    pave='#aab2b8',         # seamless cool troweled concrete floor (no divider lines!)
    paveB='#98a1a8',        # subtle cool trowel mottling drift
    paveDeep='#727b82',     # subtle hairline concrete wear
    road='#8f98a0',         # cool back-alley asphalt/concrete outside
    roadDeep='#666f77',
    line='#c8d0d6',
    pot='#c96d3c',          # subtle terracotta/orange plastic basket accent
    potDeep='#8d4724',
    red='#cf5b3f',          # subtle accent crate / knob
    gold='#e8a246',         # warm amber-orange utility basket & brass
    crisp='#b86c36',
    foam='#f2f5f7',
    slate='#404952',        # dark industrial rubber / tie-rod pinholes / chalkboard
    water='#528099',        # cool teal-blue plastic utility baskets (疊高的塑膠籃)
    waterDeep='#34586c',
    leaf='#638b66',         # single cool-toned leafy plant outside
    leafDark='#416044',
    leafB='#7fa47f',
    petalA='#d89c78',
    petalB='#e6dfd1',
    petalC='#bd674f',
    grass='#718a74',
    grassDeep='#506652',
    chalk='#ebf0f2',
    ember='#e67630',
    glass='#c5dce6',
    glassDeep='#9ab9c7',
    shine='#ffffff',
)

HALL_14 = dict(
    tileA='#b8c1c8', tileB='#a7b2ba', grout='#8c98a1',
    door='#4c6475', doorDark='#324452',
    cushion='#d67b38', cushionDeep='#9c5321',   # subtle warm orange accent cushions on cool tables!
    check='#528099', checkDark='#34586c',
    wood='#7d8891', woodDark='#4c565e', woodPale='#c4ccd2',
    sill='#58646e', sillDeep='#3a434a',
    mat='#4d6475',
)


# ------------------------------------------------------------------ cool troweled concrete floor (no divider strip!)
def cool_concrete_floor(s):
    """seamless cool back-alley troweled concrete floor covering entire interior & exterior —
    soft mottled wear drift, zero divider strips, zero zone borders, zero trench drain!"""
    nx, ny = 48, 30
    xs = np.linspace(-5.5, 19.0, nx + 1)
    zs = np.linspace(-4.5, 12.5, ny + 1)
    blots = [
        (2.4, 3.8, 1.4, 1.1, 0.20),
        (8.6, 3.4, 1.5, 1.2, 0.16),
        (10.8, 5.2, 1.2, 0.9, 0.18),
        (3.8, 6.2, 1.3, 0.8, 0.14),
    ]
    verts, norms, mixes = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, z = xs[i], zs[j]
            wx, wy = s.xy(x, z)
            m = (0.14
                 + 0.08 * math.sin(x * 0.52 + z * 0.41)
                 + 0.06 * math.cos(x * 1.15 - z * 0.78)
                 + 0.03 * math.sin(x * 2.30 + z * 1.80))
            for bx_, bz_, rx_, rz_, st in blots:
                dd = ((x - bx_) / rx_) ** 2 + ((z - bz_) / rz_) ** 2
                if dd < 1.8:
                    m += st * math.exp(-dd * 1.6)
            dist_in = max(abs(x - 6.5) - 6.2, abs(z - 4.0) - 3.6, 0.0)
            m = float(np.clip(m + 0.10 * min(dist_in, 2.0), 0.0, 0.62))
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

    # Ultra-subtle organic curved hairline fissures (no grid lines!)
    def soft_crack(x0, z0, length, angle, seed):
        rng = np.random.default_rng(seed)
        pts = [(x0, z0)]
        a = angle
        for _ in range(10):
            a += float(rng.uniform(-0.30, 0.30))
            pts.append((pts[-1][0] + math.cos(a) * (length / 10), pts[-1][1] + math.sin(a) * (length / 10)))
        s.out.append(S.line('paveDeep', [s.xy(x, z) for x, z in pts], 0.006, 0.0004, 0.22))

    soft_crack(1.8, 2.8, 1.15, 0.35, 141)
    soft_crack(7.8, 5.2, 0.90, -0.45, 142)
    soft_crack(10.6, 2.2, 0.78, 0.65, 143)


# ------------------------------------------------------------------ corrugated tin wall & board-formed concrete (清水模)
def corrugated_tin_panel(x0, x1, y_face, z0, z1, normal=(0, -1, 0), pitch=0.14):
    """REAL 3D vertical corrugated grey-blue sheet metal ribs facing -Y (layer 1+2+3 with rivets!)"""
    out = []
    ny = normal[1]
    L = abs(x1 - x0)
    n = max(int(round(L / pitch)), 3)
    xs = np.linspace(x0, x1, 2 * n + 1)
    out.append(S.quad('wainDeep', [(x0, y_face, z0), (x1, y_face, z0), (x1, y_face, z1), (x0, y_face, z1)], normal, 0.24))
    for i in range(2 * n):
        xa, xb = float(xs[i]), float(xs[i + 1])
        ya = y_face + (0.022 if (i % 2 == 0) else 0.006) * ny
        yb = y_face + (0.006 if (i % 2 == 0) else 0.022) * ny
        sl = 'wain' if (i % 2 == 0) else 'wainB'
        nx_s = -0.35 if (i % 2 == 0) else 0.35
        n_rib = tuple(unit(V(nx_s, ny, 0.0)[None])[0])
        pts = [(xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1)]
        if ny > 0:
            pts = pts[::-1]
        out.append(S.quad(sl, pts, n_rib, 0.05 + 0.14 * (i % 2)))
    # Horizontal steel purlin flashing & tiny bolt heads
    cx = (x0 + x1) * 0.5
    out += fbox('metalDark', L + 0.01, 0.036, 0.034, cx, y_face + 0.024 * ny, z0 + 0.02, mix=0.18)
    out += fbox('cap', L + 0.02, 0.042, 0.034, cx, y_face + 0.024 * ny, z1 - 0.018, mix=0.14)
    return out


def concrete_formwork_panel(x0, x1, y_face, z0, z1, normal=(0, -1, 0)):
    """architectural board-formed exposed concrete (清水模) with subtle panel seams & tie-rod pinholes!"""
    out = []
    ny = normal[1]
    L = abs(x1 - x0)
    H = z1 - z0
    cols = max(int(round(L / 0.90)), 1)
    cw = L / cols
    yf = y_face + 0.006 * ny
    out.append(S.quad('wallDeep', [(x0, y_face, z0), (x1, y_face, z0), (x1, y_face, z1), (x0, y_face, z1)], normal, 0.16))
    for c in range(cols):
        xa = x0 + c * cw + 0.006
        xb = x0 + (c + 1) * cw - 0.006
        pts = [(xa, yf, z0 + 0.005), (xb, yf, z0 + 0.005), (xb, yf, z1 - 0.005), (xa, yf, z1 - 0.005)]
        if ny > 0:
            pts = pts[::-1]
        out.append(S.quad('wall', pts, normal, 0.02 + 0.05 * (c % 2)))
        # Signature 清水模 recessed tie-rod form pinholes (4 per panel!)
        for px_f in (xa + (xb - xa) * 0.22, xa + (xb - xa) * 0.78):
            for pz_f in (z0 + H * 0.28, z0 + H * 0.74):
                out.append(post('slate', (px_f, yf, pz_f), (px_f, yf + 0.008 * ny, pz_f), 0.013, 0.013, 8, k=2, mix=0.22))
    return out


# ------------------------------------------------------------------ hero prop 1: big riveted galvanized exhaust duct (沿牆走的大排風管)
def big_exhaust_duct(length=3.35):
    """chunky 3-layer riveted galvanized sheet-metal exhaust duct running along kitchen back wall (x=0..length, facing -Y):
    1. Large brushed-steel rectangular trunk duct with beveled top seam
    2. Raised bolted flange collar rings with tiny brass/steel rivets every 0.70m
    3. Iron ceiling angle hanger straps & curved cylindrical side intake elbow dropping toward stoves!"""
    out = []
    hd, hh = 0.24, 0.22
    # Main trunk duct body
    out += fbox('metal', length, hd, hh, length * 0.5, -hd * 0.5, 0.0, mix=0.06)
    # Recessed dark front seam ribs & bolted flange collars every ~0.72m
    n_fl = max(int(round(length / 0.72)), 2)
    for fx in np.linspace(0.18, length - 0.12, n_fl):
        out += fbox('metalDark', 0.036, hd + 0.036, hh + 0.036, float(fx), -hd * 0.5, 0.0, mix=0.18)
        for rz in (-hh * 0.34, hh * 0.34):
            out.append(smooth_rivet('iron', float(fx), -hd - 0.018, rz, r=0.010, normal=(0, -1, 0)))
        # Iron vertical wall-hanger bracket strap bolting duct firmly to upper wall/roof
        out += fbox('iron', 0.028, 0.032, 0.26, float(fx), -0.08, hh * 0.5 + 0.13, mix=0.22)
    # Flared intake exhaust hood skirt centered slightly left-mid over kitchen prep/wok side
    hx = 0.42
    out += fbox('metalDark', 0.76, hd + 0.10, 0.040, hx, -hd * 0.5 - 0.04, -hh * 0.5 - 0.02, mix=0.16)
    # Curved cylindrical riser elbow connecting left end cleanly out through roof notch!
    out.append(post('metal', (0.04, -hd * 0.5, 0.0), (-0.18, -hd * 0.5, 0.0), 0.105, 0.105, 24, k=2, mix=0.08))
    out.append(post('metalDark', (-0.18, -hd * 0.5, 0.0), (-0.22, -hd * 0.5, 0.0), 0.118, 0.118, 24, k=2, mix=0.18))
    # Louvered round exhaust cap face at right duct terminal (x=length)
    out.append(post('metalDark', (length, -hd * 0.5, 0.0), (length + 0.04, -hd * 0.5, 0.0), 0.112, 0.112, 24, k=2, mix=0.18))
    out.append(post('iron', (length + 0.04, -hd * 0.5, 0.0), (length + 0.05, -hd * 0.5, 0.0), 0.085, 0.085, 20, k=2, mix=0.22))
    return out


# ------------------------------------------------------------------ hero prop 2: tall stacked ventilated plastic baskets (疊高的塑膠籃)
def stacked_plastic_baskets(n=5, slots=('water', 'trim', 'gold', 'water', 'pot'), w=0.40, d=0.29, h=0.145):
    """tall recognizable stack of empty ventilated utilitarian Taiwanese plastic baskets (疊高的塑膠籃):
    thick rolled rim lips, side grip cutout bars, slatted side vents (NO food inside, zero ingredient lookalikes!)"""
    out = []
    for i in range(n):
        z = i * (h + 0.001)
        sl = slots[i % len(slots)]
        dx = 0.008 * math.cos(i * 2.1)
        # Outer rim collar + bottom solid tray base (zero nesting overlap / zero z-fighting!)
        out += fbox(sl, w, d, 0.024, dx, 0, z + 0.012, mix=0.16)
        out += fbox(sl, w + 0.026, d + 0.026, 0.026, dx, 0, z + h - 0.013, mix=0.05)
        # 4 chunky corner posts strictly between base & rim (zero vertical/face overlap!)
        for sx in (-1, 1):
            for sy in (-1, 1):
                out += fbox(sl, 0.034, 0.034, h - 0.054, dx + sx * (w * 0.5 - 0.020), sy * (d * 0.5 - 0.020), z + h * 0.5 - 0.002, mix=0.10)
        # Slatted ventilated horizontal side ribs (slightly inset from corner posts -> ZERO z-fighting!)
        for rz in (z + h * 0.36, z + h * 0.62):
            for sy in (-1, 1):
                out += fbox(sl, w - 0.068, 0.014, 0.022, dx, sy * (d * 0.5 - 0.012), rz, mix=0.08 + 0.06 * (i % 2))
            for sx in (-1, 1):
                out += fbox(sl, 0.014, d - 0.068, 0.022, dx + sx * (w * 0.5 - 0.012), 0, rz, mix=0.12)
        # Dark recessed interior floor illusion on top basket so it clearly looks EMPTY!
        if i == n - 1:
            out += fbox('kick', w - 0.05, d - 0.05, 0.012, dx, 0, z + 0.026, mix=0.32)
            # Small grip bars on short sides
            for sx in (-1, 1):
                out += fbox('slate', 0.022, 0.11, 0.018, dx + sx * (w * 0.5 + 0.008), 0, z + h - 0.014, mix=0.18)
    return out


# ------------------------------------------------------------------ hero prop 3: small warm orange industrial cage lamp (小橘燈)
def orange_cage_lamp(drop=0.16):
    """compact warm orange enameled industrial pendant light with glowing warm amber bulb & iron guard"""
    return [
        post('iron', (0, 0, 0.0), (0, 0, -drop), 0.007, 0.007, 8, k=2, mix=0.20),
        post('iron', (0, 0, -drop + 0.02), (0, 0, -drop - 0.02), 0.024, 0.028, 14, k=2, mix=0.18),
        S.lathe('lamp', [(0.028, -drop - 0.016), (0.072, -drop - 0.034), (0.115, -drop - 0.072), (0.122, -drop - 0.080), (0.106, -drop - 0.082)], 20, (0, 0, 0), mix=0.04),
        S.blob('bulb', (0, 0, -drop - 0.078), (0.040, 0.040, 0.044), 14, 8, low=-0.95, mix=0.0),
    ]


# ------------------------------------------------------------------ counters & cool stone/steel tops
def steel_slab_top_14(s, x0, z0, x1, z1, along='x', n_strips=3, seed=14):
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
                tone = float(0.03 + 0.26 * ((i + j) % 3) * 0.5 + rng.uniform(-0.01, 0.05))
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
                tone = float(0.03 + 0.26 * ((i + j) % 3) * 0.5 + rng.uniform(-0.01, 0.05))
                out.append(S.quad('top', [(sx0, py0, TOP + 0.0018), (sx1, py0, TOP + 0.0018), (sx1, py1, TOP + 0.0018), (sx0, py1, TOP + 0.0018)], (0, 0, 1), tone))
    return out


def tin_shop_counter(s, pts, doors_spec=(), joints=(), slats_sides=False):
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
    s.solid.append(solid('capDeep', lambda i=0.: O(0.022 + i), [(0.016, 0.06, 0, -1), (0, 0.06, 1, 0), (0, 0.125, 1, 0), (0.016, 0.125, 0, 1)], 0.16))
    s.solid.append(solid('metalDark', lambda i=0.: O(0.026 + i), [(0.014, TOP - 0.062, 0, -1), (0, TOP - 0.062, 1, 0), (0, TOP - 0.038, 1, 0), (0.014, TOP - 0.038, 0, 1)], 0.12))
    pm, mm = O(0.070)
    s.shade.append(K.shade(np.vstack([pm, pm[:1]]), np.vstack([mm, mm[:1]]), 0.18, 0.0024))
    return O


# ------------------------------------------------------------------ main 1-4 shop builder
def shop_1_4():
    # Recessed back-left corner notch behind (0,0)#!
    pts = [(0.92, -.02, 0), (13.02, -.02, 0), (13.02, 8.02, 0), (-.02, 8.02, 0), (-.02, 0.92, 0), (0.92, 0.92, 0)]
    s = Shop(
        '1-4',
        VENUE,
        MAP_14,
        pts,
        lambda x, z: np.full(np.shape(z), HIGH),
        dict(cell=[7, 0], yaw=0, venue=VENUE),
        dict(plates=[[3, 7], [7, 7]], wash=[12, 6], washed=[11, 6]),
        PAL_14,
    )
    s.hall = HALL_14

    # 1. SEAMLESS COOL TROWELED CONCRETE FLOOR (zero divider strips, zero border frames!)
    cool_concrete_floor(s)

    bx = lambda c: float(s.xy(c, 0)[0])
    by = float(s.xy(0, 0)[1]) + 0.04
    lx = float(s.xy(0, 0)[0]) - 0.04
    rx = float(s.xy(13.0, 0)[0]) + 0.04
    zy = lambda r: float(s.xy(0, r)[1])
    fy_front = zy(8.0) - 0.04

    # 2. RECESSED BACK-LEFT CORNER + GREY-BLUE CORRUGATED TIN (kitchen left) + 清水模 CONCRETE (dining right) + SLANTED ROOF EDGE!
    # Left kitchen back wall (c=0.92..6.92) — grey-blue corrugated tin!
    s.solid += move(fbox('capDeep', 6.04 * T, 0.28, 1.48, 0, 0.14, 0.74, mix=0.14), t=(bx(3.92), by, 0.0))
    s.solid += corrugated_tin_panel(bx(0.95), bx(6.90), by - 0.008, 0.0, 1.42, normal=(0, -1, 0), pitch=0.13)
    # Recessed back-left corner wall segment around (0,0)# notch:
    # Step-in wall at x=0.92 (z=0..0.92) + step-back wall at z=0.92 (x=0..0.92)
    s.solid += move(fbox('wall', 0.18, 0.96 * T, 1.24, -0.09, 0, 0.62, mix=0.12), t=(bx(0.92), zy(0.46), 0.0))
    s.solid += move(fbox('capDeep', 0.24, 1.00 * T, 0.06, -0.09, 0, 1.27, mix=0.16), t=(bx(0.92), zy(0.46), 0.0))
    s.solid += move(fbox('capDeep', 0.96 * T, 0.20, 1.24, 0, 0.10, 0.62, mix=0.14), t=(bx(0.46), zy(0.92), 0.0))
    s.solid += corrugated_tin_panel(bx(0.0), bx(0.92), zy(0.92) - 0.010, 0.0, 1.18, normal=(0, -1, 0), pitch=0.12)
    # Slanted corrugated roof eaves edge crowning the back-left tin kitchen (visibly sloped!)
    sl_n = 16
    xs_r = np.linspace(bx(0.92), bx(6.96), 2 * sl_n + 1)
    zs_r = np.where(np.arange(2 * sl_n + 1) % 2, 0.024, 0.0)
    slope_drop = (xs_r - bx(0.92)) / (bx(6.96) - bx(0.92)) * 0.16
    G_roof = [np.c_[xs_r, np.full(len(xs_r), by + 0.30), 1.56 - slope_drop + zs_r],
              np.c_[xs_r, np.full(len(xs_r), by - 0.24), 1.40 - slope_drop + zs_r]]
    s.solid.append(skin('cap', G_roof, np.tile(unit(V(0.02, -0.26, 1.0)[None])[0], (2, len(xs_r), 1)),
                        np.tile(np.where(np.arange(2 * sl_n + 1) % 2, 0.04, 0.28), 2), False))
    # Fascia steel trim along slanted eaves front edge
    s.solid.append(post('capDeep', (bx(0.92), by - 0.24, 1.40), (bx(6.96), by - 0.24, 1.24), 0.026, 0.026, 6, k=2, mix=0.20))

    # Dining right back wall (c=8.08..13.08) — smooth architectural board-formed concrete (清水模)!
    s.solid += move(fbox('wall', 5.04 * T, 0.28, 1.42, 0, 0.14, 0.71, mix=0.08), t=(bx(10.56), by, 0.0))
    s.solid += move(fbox('cap', 5.08 * T, 0.34, 0.07, 0, 0.14, 1.455, mix=0.14), t=(bx(10.56), by, 0.0))
    s.solid += concrete_formwork_panel(bx(8.08), bx(13.00), by - 0.008, 0.0, 1.40, normal=(0, -1, 0))
    # Header lintel above entrance door E at (7,0) (c=6.92..8.08, strictly clear z>=1.18m!)
    s.solid += move(fbox('wall', 1.16 * T + 0.04, 0.28, 1.42 - 1.18, 0, 0.14, (1.18 + 1.42) * 0.5, mix=0.08), t=(bx(7.50), by, 0.0))
    s.solid += move(fbox('cap', 1.16 * T + 0.06, 0.34, 0.07, 0, 0.14, 1.455, mix=0.14), t=(bx(7.50), by, 0.0))
    s.solid += move(fbox('capDeep', 1.32 * T, 0.08, 0.055, 0, 0.02, 1.21, mix=0.18), t=(bx(7.50), by, 0.0))

    # Left corrugated-tin kitchen wall (x=0, z=0.92..8.0) with crisp SLANTED steel fascia cap descending forward!
    s.solid += move(fbox('capDeep', 0.18, 7.12 * T, 1.04, -0.09, 0, 0.52, mix=0.14), t=(lx, zy(4.46), 0.0))
    y_l0, y_l1 = zy(0.92), zy(8.02)
    z_l0, z_l1 = 1.18, 0.90
    s.solid.append(S.quad('cap', [(lx - 0.21, y_l0, z_l0), (lx + 0.03, y_l0, z_l0), (lx + 0.03, y_l1, z_l1), (lx - 0.21, y_l1, z_l1)], (0, 0.05, 0.99), 0.10))
    s.solid.append(S.quad('capDeep', [(lx - 0.21, y_l0, z_l0 - 0.06), (lx - 0.21, y_l1, z_l1 - 0.06), (lx - 0.21, y_l1, z_l1), (lx - 0.21, y_l0, z_l0)], (-1, 0, 0), 0.20))
    s.solid.append(S.quad('capDeep', [(lx + 0.03, y_l1, z_l1 - 0.06), (lx + 0.03, y_l0, z_l0 - 0.06), (lx + 0.03, y_l0, z_l0), (lx + 0.03, y_l1, z_l1)], (1, 0, 0), 0.18))
    # East dining concrete wall (x=13, z=0..6.0) stopping cleanly BEFORE (12,6)W sink!
    RH = 1.06
    s.solid += move(fbox('wall', 0.18, 6.02 * T, RH, 0.09, 0, RH / 2, mix=0.08), t=(rx, zy(3.0), 0.0))
    s.solid += move(fbox('cap', 0.24, 6.06 * T, 0.06, 0.09, 0, RH + 0.03, mix=0.14), t=(rx, zy(3.0), 0.0))
    s.solid += move(fbox('wall', 0.18, 2.02 * T, 0.64, 0.09, 0, 0.32, mix=0.08), t=(rx, zy(7.0), 0.0))
    s.solid += move(fbox('cap', 0.24, 2.06 * T, 0.05, 0.09, 0, 0.665, mix=0.14), t=(rx, zy(7.0), 0.0))
    # Low front concrete curb wall under (5..6,7)# & (9..12,7)# (h=0.44m, dining tables stay 100% clear!)
    for c0, c1 in ((5.0, 7.0), (9.0, 13.0)):
        wl = (c1 - c0) * T
        s.solid += move(fbox('wall', wl, 0.18, 0.44, 0, 0, 0.22, mix=0.08), t=(bx((c0 + c1) * 0.5), fy_front, 0.0))
        s.solid += move(fbox('cap', wl + 0.04, 0.24, 0.046, 0, 0, 0.458, mix=0.14), t=(bx((c0 + c1) * 0.5), fy_front, 0.0))
    # Neighbor cool cinderblock wall behind door & left/right background
    s.out += move(fbox('brick', 5.2 * T, 0.24, 1.15, 0, 0.12, 0.575, mix=0.12), t=(bx(-2.8), by + 0.65, 0.0))
    s.out += move(fbox('cap', 5.28 * T, 0.30, 0.06, 0, 0.12, 1.18, mix=0.16), t=(bx(-2.8), by + 0.65, 0.0))
    s.out += move(fbox('brick', 5.2 * T, 0.24, 1.15, 0, 0.12, 0.575, mix=0.12), t=(bx(15.6), by + 0.65, 0.0))
    s.out += move(fbox('cap', 5.28 * T, 0.30, 0.06, 0, 0.12, 1.18, mix=0.16), t=(bx(15.6), by + 0.65, 0.0))

    # Electric meter + glass pane (keeps shop_1-4_glass non-empty!)
    s.solid += move(S.meter(), t=(bx(8.38), by - 0.055, 0.78))
    s.glass.append(S.quad('glass', [(bx(8.38) - 0.04, by - 0.120, 0.76), (bx(8.38) + 0.04, by - 0.120, 0.76), (bx(8.38) + 0.04, by - 0.120, 0.84), (bx(8.38) - 0.04, by - 0.120, 0.84)], (0, -1, 0), 0.1))
    s.shade.append(K.shade(np.array([(bx(0.92), by - 0.02), (bx(13.0), by - 0.02)]), np.array([(0, -1), (0, -1)]), 0.24, 0.0024))
    s.shade.append(K.shade(np.array([(lx + 0.02, zy(8.0)), (lx + 0.02, zy(0.92))]), np.array([(1, 0), (1, 0)]), 0.20, 0.0024))
    s.shade.append(K.shade(np.array([(rx - 0.02, zy(0.0)), (rx - 0.02, zy(8.0))]), np.array([(-1, 0), (-1, 0)]), 0.20, 0.0024))

    # 3. HERO SIGNATURE PROPS (BIG WALL-RUNNING EXHAUST DUCT + SMALL ORANGE LIGHTS + UTILITY DETAILS!)
    # (A) Big riveted galvanized exhaust duct spanning entire kitchen back wall (1.0..5.6, z=0.98)
    s.solid += move(big_exhaust_duct(length=3.35), t=(bx(1.08), by - 0.015, 0.98))
    # (B) Small warm orange industrial pendant cage lamps (小橘燈) — raised cleanly above exhaust duct line!
    for cx_l, lz in ((2.15, 1.44), (4.55, 1.38), (9.35, 1.42), (11.55, 1.42)):
        s.put(orange_cage_lamp(drop=0.08), cx_l, 0.24, lz, 0)
    # (C) Clean industrial stainless utensil rail under exhaust duct + galvanized wall shelf on right dining concrete wall
    Rx_wall = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    s.solid += move(S.rail(0.76, [(-0.26, S.tool('ladle')), (0.0, S.tool('turner', 0.22)), (0.26, S.tool('ladle', 0.21))]), Rx_wall, (bx(2.65), by - 0.018, 0.72))
    s.solid += move(S.shelf(0.70, [(-0.22, S.bottle('water', 0.16, 0.026)), (-0.10, S.jar(0.036, 0.085, fill='gold')), (0.06, S.jar(0.036, 0.095, fill='pot')), (0.22, S.bottle('slate', 0.17, 0.026))]), Rx_wall, (bx(9.55), by - 0.018, 0.94))
    # Small slate menu chalkboard with geometric chalk strokes (no text!)
    s.solid += move(fbox('woodDark', 0.62, 0.026, 0.36, 0, -0.013, 0.0, mix=0.16) + fbox('slate', 0.56, 0.028, 0.30, 0, -0.016, 0.0, mix=0.22), t=(bx(10.85), by - 0.014, 0.90))
    for k_c, rz_c in enumerate((0.08, 0.02, -0.04, -0.09)):
        s.solid += move(fbox('chalk', 0.36 - 0.04 * (k_c % 2), 0.010, 0.016, -0.04, -0.032, rz_c, mix=0.05), t=(bx(10.85), by - 0.014, 0.90))
        s.solid += move(fbox('gold', 0.05, 0.010, 0.016, 0.19, -0.032, rz_c, mix=0.06), t=(bx(10.85), by - 0.014, 0.90))
    # Cool industrial wall fan on dark steel backing disc
    s.solid.append(post('slate', (bx(12.22), by - 0.010, 0.92), (bx(12.22), by - 0.022, 0.92), 0.165, 0.165, 24, k=2, mix=0.18))
    s.solid += move(S.wall_fan(0.145), Rx_wall, (bx(12.22), by - 0.022, 0.92))

    # 4. COUNTERS, PASS DIVIDER, VARIED STEEL-BLUE CABINETS & COOL STONE TOPS
    # Kitchen back row: (1,0)1 (2,0)C (3,0)2 (4,0)C
    tin_shop_counter(s, [(1.0, 0.0, 0.0), (5.0, 0.0, 0.0), (5.0, 1.0, 0.03), (1.0, 1.0, 0.03)],
                     joints=[((x, 0.04), (x, 0.96)) for x in (2, 3, 4)])
    _, fy_k = s.xy(0.0, 1.0 - 0.034 / T)
    fy_k -= 0.012
    for cx, kind in ((1.5, 'doorL'), (2.5, 'drawers3'), (3.5, 'shelf'), (4.5, 'doorR')):
        dx = float(s.xy(cx, 0)[0])
        if kind in ('doorL', 'doorR'):
            fl = 1 if kind == 'doorL' else -1
            s.solid += fbox('capDeep', 0.58, 0.020, 0.34, dx, fy_k, 0.28, mix=0.14)
            s.solid += fbox('cabDoor', 0.52, 0.024, 0.28, dx, fy_k - 0.006, 0.28, mix=0.05)
            s.solid.append(smooth_rivet('knob', dx + fl * 0.18, fy_k - 0.020, 0.28, r=0.015, normal=(0, -1, 0)))
        elif kind == 'drawers3':
            for rz in (0.16, 0.275, 0.39):
                s.solid += fbox('capDeep', 0.58, 0.020, 0.098, dx, fy_k, rz, mix=0.15)
                s.solid += fbox('cabDoor', 0.53, 0.024, 0.080, dx, fy_k - 0.006, rz, mix=0.06)
                s.solid += fbox('knob', 0.090, 0.020, 0.018, dx, fy_k - 0.022, rz, mix=0.08)
        else:
            s.solid += fbox('kick', 0.58, 0.016, 0.34, dx, fy_k + 0.002, 0.28, mix=0.35)
            s.solid += fbox('metalDark', 0.58, 0.044, 0.028, dx, fy_k - 0.012, 0.26, mix=0.12)
            s.solid += fbox('cloth', 0.18, 0.036, 0.052, dx - 0.10, fy_k - 0.012, 0.30, mix=0.06)
            s.solid += fbox('metal', 0.10, 0.036, 0.10, dx + 0.13, fy_k - 0.012, 0.325, mix=0.10)
    s.solid += steel_slab_top_14(s, 1.0, 0.0, 5.0, 1.0, along='x', n_strips=3, seed=14)

    # Kitchen left row: (0,1)3 (0,2)S (0,3)S (0,4)S (0,5)K [gap at (0,6)T for floor trash bin!]
    tin_shop_counter(s, [(0.0, 1.0, 0.0), (1.0, 1.0, 0.03), (1.0, 6.0, 0.03), (0.0, 6.0, 0.0)],
                     doors_spec=[(1.0 - 0.034 / T, 1.5, -90, 0.58)],
                     joints=[((0.04, z), (0.96, z)) for z in (2, 3, 4, 5)],
                     slats_sides=True)
    s.solid += steel_slab_top_14(s, 0.0, 1.0, 1.0, 2.0, along='y', n_strips=3, seed=28)

    # Pass divider separating kitchen (left) & dining (right): (5,2)= (5,3)= (5,4)= (5,5)=
    tin_shop_counter(s, [(5.0, 2.0, 0.04), (6.0, 2.0, 0.04), (6.0, 6.0, 0.04), (5.0, 6.0, 0.04)],
                     doors_spec=[(5.0 + 0.034 / T, z + 0.5, 90, 0.58) for z in range(2, 6)] + [(6.0 - 0.034 / T, z + 0.5, -90, 0.58) for z in range(2, 6)],
                     joints=[((5.04, z), (5.96, z)) for z in (3, 4, 5)])
    s.solid += steel_slab_top_14(s, 5.0, 2.0, 6.0, 6.0, along='y', n_strips=3, seed=42)

    # Kitchen front row: (1,7)4 (2,7)= (3,7)D (4,7)=
    tin_shop_counter(s, [(1.0, 7.0, 0.03), (5.0, 7.0, 0.03), (5.0, 8.0, 0.0), (1.0, 8.0, 0.0)],
                     joints=[((x, 7.04), (x, 7.96)) for x in (2, 3, 4)], slats_sides=True)
    s.solid += steel_slab_top_14(s, 2.0, 7.0, 3.0, 8.0, along='x', n_strips=3, seed=56)
    s.solid += steel_slab_top_14(s, 4.0, 7.0, 5.0, 8.0, along='x', n_strips=3, seed=70)

    # Dining wash/plate row: (7,7)D (8,7)= and right-edge sink (12,6)W
    tin_shop_counter(s, [(7.0, 7.0, 0.03), (9.0, 7.0, 0.03), (9.0, 8.0, 0.0), (7.0, 8.0, 0.0)],
                     joints=[((8.0, 7.04), (8.0, 7.96))], slats_sides=True)
    s.solid += steel_slab_top_14(s, 8.0, 7.0, 9.0, 8.0, along='x', n_strips=3, seed=84)
    tin_shop_counter(s, [(12.0, 6.0, 0.03), (13.0, 6.0, 0.0), (13.0, 7.0, 0.0), (12.0, 7.0, 0.03)])

    # 5. NON-COUNTER `#` ALCOVES — HERO STACKED PLASTIC BASKETS (疊高的塑膠籃)!
    # (5,0)# & (6,0)# alcove between kitchen back row & entrance door: HERO tall stacked plastic baskets!
    s.step([(5.0, 0.0, 0), (7.0, 0.0, 0), (7.0, 1.0, 0), (5.0, 1.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(stacked_plastic_baskets(n=5, slots=('water', 'trim', 'water', 'gold', 'water')), 5.50, 0.44, 0.08, 6)
    s.put(stacked_plastic_baskets(n=4, slots=('gold', 'pot', 'trim', 'water'), w=0.36, d=0.26, h=0.14), 6.26, 0.48, 0.08, -8)

    # (0,7)# front-left corner: strapped gas bottle + enamel basin
    s.step([(0.0, 7.0, 0), (1.0, 7.0, 0), (1.0, 8.0, 0), (0.0, 8.0, 0)], 0.08, 'kick', 'woodDark')
    gx, gy = s.xy(0.46, 7.46)
    s.put(S.gas_bottle('water', 0.40, 0.11), 0.46, 7.46, 0.08, 0)
    s.solid += move([S.ring2('iron', (0, 0), 0.120, 0.015, 0.28, n=24, mix=0.18)], t=(gx, gy, 0.0))
    s.solid += fbox('iron', 0.032, 0.26, 0.024, gx, gy + 0.20, 0.28, mix=0.18)

    # (5,7)# & (6,7)# low dark utility strip behind front curb wall
    s.step([(5.0, 7.0, 0), (7.0, 7.0, 0), (7.0, 8.0, 0), (5.0, 8.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(S.basins(3, r=0.17, slots=('water', 'trim', 'lamp')), 5.65, 7.42, 0.08, 0)
    s.put(S.stool_stack(2, 'lamp', 0.22), 6.45, 7.42, 0.08, -10)

    # (12, 0..5)# east dining wall alcove strip: 2nd hero basket stack + gas bottle + 1 leafy pot!
    s.step([(12.0, 0.0, 0), (13.0, 0.0, 0), (13.0, 6.0, 0), (12.0, 6.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(stacked_plastic_baskets(n=5, slots=('trim', 'water', 'water', 'pot', 'trim')), 12.48, 0.52, 0.08, -6)
    s.put(S.drink_crates(2, slots=('water', 'lamp'), w=0.34, d=0.25, h=0.18), 12.48, 1.48, 0.08, 8)
    s.put(S.stool_stack(3, 'water', 0.23), 12.48, 2.38, 0.08, -12)
    s.put(stacked_plastic_baskets(n=2, slots=('lamp', 'water'), w=0.34, d=0.25, h=0.14), 12.48, 3.25, 0.08, 4)
    s.put(S.basins(2, r=0.15, slots=('water', 'trim')), 12.48, 4.18, 0.08, 0)
    s.put([cap('potDeep', np.c_[disc(0.11, 24)(0)[0], np.full(24, 0.015)], (0, 0, 1), 0.20), post('potDeep', (0, 0, 0), (0, 0, 0.015), 0.112, 0.102, 24, k=2)], 12.48, 5.20, 0.08, 0)
    s.put(S.pot_plant('leafy', 1.12, 5, 'pot'), 12.48, 5.20, 0.095, 0)

    # (12,7)# & (9..11,7)# front-right low curb alcove
    s.step([(9.0, 7.0, 0), (13.0, 7.0, 0), (13.0, 8.0, 0), (9.0, 8.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(S.drink_crates(1, slots=('water',), w=0.34, d=0.25, h=0.18), 9.65, 7.42, 0.08, -6)
    s.put(S.drink_crates(1, slots=('lamp',), w=0.34, d=0.25, h=0.18), 10.65, 7.42, 0.08, 6)
    s.put(S.stool_stack(2, 'water', 0.22), 12.35, 7.42, 0.08, -10)

    # 6. COHESIVE COOL BACK-ALLEY EXTERIOR PROPS (pulled clearly visible into alley margins!)
    s.put(S.basins(2, r=0.16, slots=('metalDark', 'water')), 0.36, 0.44, 0.0, 0, to='out')
    s.put(S.drink_crates(2, slots=('water', 'lamp'), w=0.34, d=0.25, h=0.18), -1.35, 1.45, 0.0, 10, to='out')
    s.put(S.stool_stack(3, 'lamp', 0.24), -1.35, 2.25, 0.0, -14, to='out')
    Rz_left = np.array([[0., 1., 0.], [-1., 0., 0.], [0., 0., 1.]])
    s.out += move(S.aircon(0.58, 0.38, 0.24), Rz_left, (lx - 0.33, zy(4.15), 0.14))
    for bz_off in (3.92, 4.38):
        s.out += fbox('iron', 0.24, 0.034, 0.032, lx - 0.22, zy(bz_off), 0.14, mix=0.20)
        s.out += fbox('iron', 0.032, 0.034, 0.16, lx - 0.12, zy(bz_off), 0.06, mix=0.20)
    s.put(S.stool_stack(3, 'water', 0.24), -1.18, 6.45, 0.0, 16, to='out')
    s.put(S.drink_crates(2, slots=('lamp', 'water'), w=0.34, d=0.25, h=0.18), 14.35, 1.85, 0.0, -8, to='out')
    s.put(S.stool_stack(3, 'lamp', 0.24), 14.35, 2.65, 0.0, 14, to='out')
    s.put(S.drink_crates(1, slots=('water',), w=0.34, d=0.25, h=0.18), 14.22, 6.85, 0.0, 6, to='out')
    s.put(S.stool_stack(2, 'metalDark', 0.24), 14.25, 7.50, 0.0, -12, to='out')

    s.floor = []
    return s


# ------------------------------------------------------------------ standalone fine-only builder & QA
def build_1_4():
    LIGHT[0] = False
    s = shop_1_4()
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
    s, res = build_1_4()
    parts, n = [], {}
    for part, (v, f, nn, c) in res.items():
        if len(f) == 0:
            continue
        p = Part(f'shop_1-4{part}', 'body', 'shop', 'shop', '', v, f, nn)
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
    write_glb(os.path.join(out_dir, '1-4.glb'), parts)
    print('1-4 fine', n, sum(n.values()), flush=True)
    meta = dict(
        slots=SH.SLOTS,
        palette=SH.PAL,
        blend=SH.BLEND,
        gloss=SH.GLOSS,
        venues={VENUE: SH.VENUES.get(VENUE, {})},
        shops={'1-4': info},
    )
    with open(os.path.join(out_dir, '1-4.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(out_dir):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, '1-4.json')))['shops']['1-4']
    W_, H_ = meta['cells']
    qa_info = dict(
        map=meta['map'],
        waist=meta['waist'],
        door=meta['door'],
        zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=False),
    )
    p = os.path.join(out_dir, '1-4.glb')
    line, bad = qa_shops.check((p, '1-4', qa_info, False))
    print(line, flush=True)
    print('QA', 'OK' if not bad else f'{bad} PROBLEMS', flush=True)
    return bad


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '1-4')
    build_standalone(out)
    if os.environ.get('QA'):
        sys.exit(1 if run_qa(out) else 0)
