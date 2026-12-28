"""1-3 (坐滿了 / Full House): bespoke warm Taiwanese old-house ground-floor diner (老屋食堂).
Completely redesigned with ZERO shared shell/cabinet/floor helpers from 1-1/1-2/1-4:
  - Large multi-pane wooden lattice diagonal corner window (左前角大木格斜窗) casting a warm
    golden window-grid sunlight patch diagonally across the dark wood floor!
  - Direct floor contrast (NO divider line, NO framing border!): dark aged walnut floorboards
    (深色舊木地板) in the dining area directly meeting terracotta-red hexagonal tiles (紅色六角磚)
    in the kitchen!
  - Packed inner left wall (facing +X straight toward camera): vintage glass dish cupboard (老碗櫃),
    tufted forest-green cushioned long wooden bench (有坐墊長木椅), large round mahogany clock
    (大老掛鐘), wooden menu plaques (木頭菜牌), and vintage tabletop radio (老收音機).
  - Cream-yellow plaster upper walls (米黃牆) + deep forest-green vertical wood wainscot (墨綠木腰牆)
    + dark timber ceiling beam stubs (木梁) + opal-glass vintage pendant lamps (老式吊燈).
  - Deep walnut rounded-end pill pass counter with pleated half-curtain, drawers & towel cubbies.
  - Real old-street exterior (老街): staggered stone flagstone street (石板路), red-brick neighbor
    walls (紅磚牆), ceramic breeze-block lattice windows (花窗), dark clay-tile roof eaves (屋瓦),
    and stone flower planters (花台).

Single-screen standalone shop (13x8), FINE version only (no lite version yet).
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

# Warm old-house cream + deep forest-green dado + rich dark walnut wood + terracotta red hex tiles!
PAL_13 = dict(
    wall='#f0e0bb',         # warm cream-yellow old plaster (米黃牆)
    wallDeep='#ccb78c',
    wain='#2c5844',         # deep forest-green vertical wood wainscot (墨綠木腰牆)
    wainB='#366852',
    wainDeep='#1d3c2e',
    trim='#f8f0dc',         # warm ivory molding / curtain / plate face
    trimDeep='#d2c3a4',
    reveal='#ece0c3',
    cap='#6b4528',          # dark walnut dado rail & coping
    capDeep='#4a2f1b',
    tile='#b24e3d',         # terracotta red hexagonal kitchen tiles (紅色六角磚)
    tileB='#c45f4d',
    grout='#cfc1a8',        # warm pale mortar between hex tiles
    brick='#b45e43',        # old-street red brick walls (紅磚牆)
    brickB='#9d4d35',
    brickDeep='#743825',
    mortar='#d4c6ae',
    kick='#3e2919',
    cab='#e9dcc2',          # warm antique-cream cabinet bodies (contrasting under dark walnut tops!)
    cabDeep='#beac8e',
    cabDoor='#f2e7d0',
    top='#6c4427',          # rich deep walnut counter tops (just like 4-2!)
    topDeep='#4b2e19',
    knob='#e2b44e',         # warm brass pulls & hardware
    wood='#855734',         # dark aged oak floorboards & furniture (深色舊木地板)
    woodDark='#53341d',     # walnut ceiling beams, bench frame, clock bezel, cupboard trim
    woodPale='#d4ad7d',     # light warm wood accents & menu plaques
    cloth='#3a6852',        # tufted forest-green bench cushion & half-curtain
    rope='#b99869',
    metal='#c0c4c2',
    metalDark='#7a807d',
    iron='#433c36',         # dark wrought-iron brackets, roof ridge, lantern post
    lamp='#e3aa56',         # warm brass/amber lamp glow
    lampDeep='#9e6d2c',
    bulb='#ffefb8',         # cozy warm sunlight/lamp patch
    pave='#7c5335',         # dark wood floorboard base tone
    paveB='#684329',        # plank variation
    paveDeep='#4a2f1b',     # wood plank joint seams
    road='#9c9890',         # old-street weathered stone flagstone road (石板路)
    roadDeep='#6d6962',     # stone slab joints / curb shade
    line='#dbd2be',
    pot='#b5633e',          # terracotta flower planter / ceramic glaze
    potDeep='#7a3d24',
    red='#cb5038',          # clay-red roof tiles accent / menu icon / second hand
    gold='#e6b74e',         # brass clock ticks, radio dial, pulls
    crisp='#c27d3c',
    foam='#f8f3e8',
    slate='#484c4d',        # dark clay roof tiles (屋瓦)
    water='#6f99a3',        # vintage blue-glazed bowl inside cupboard
    waterDeep='#496b73',
    leaf='#638a52',         # lush old-street planter shrubs
    leafDark='#405f35',
    leafB='#84a86c',
    petalA='#ecc29c',
    petalB='#f6e6c5',
    petalC='#d26e54',       # warm flower blossoms in planters
    grass='#6c8256',        # subtle mossy crack tint
    grassDeep='#4c5f3b',
    chalk='#f6efe0',
    ember='#dc643e',
    glass='#cde3e6',
    glassDeep='#a2c3c8',
    shine='#fff5d6',        # golden window-grid sunlight beams on floor!
)

HALL_13 = dict(
    tileA='#dfd4bf', tileB='#cfc2aa', grout='#b5a68e',
    door='#2c5844', doorDark='#1e3d2f',
    cushion='#b84e3c', cushionDeep='#853427',
    check='#2c5844', checkDark='#1e3d2f',
    wood='#7d5232', woodDark='#4d311c', woodPale='#d6b082',
    sill='#5a3922', sillDeep='#3d2515',
    mat='#9c4c3b',
)


# ------------------------------------------------------------------ local geometry primitives (bespoke for 1-3)
def bx3(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=0.06, bottom=True):
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    out = [
        S.quad(slot, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), mix * 0.5),
        S.quad(slot, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), mix),
        S.quad(slot, [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], (0, 1, 0), mix * 1.4),
        S.quad(slot, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), mix * 1.2),
        S.quad(slot, [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], (-1, 0, 0), mix * 1.2),
    ]
    if bottom:
        out.append(S.quad(slot, [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], (0, 0, -1), mix * 1.8))
    return out


def knob_dot(slot, cx, cy, cz, r=0.011, normal=(0, -1, 0)):
    nx, ny, nz = normal
    return post(slot, (cx, cy, cz), (cx + nx * r * 0.9, cy + ny * r * 0.9, cz + nz * r * 0.9), r, r * 0.55, 8, k=2, mix=0.10)


# ------------------------------------------------------------------ floors: dark wood planks + red hex tiles + old-street stone flagstones
def old_street_flagstones(s):
    """continuous exterior weathered flagstone street (石板路) at z=-0.010 so interior floors sit cleanly on top"""
    s.out.append(S.quad('roadDeep', [(*s.xy(-8.0, -5.0), -0.014), (*s.xy(21.0, -5.0), -0.014),
                                     (*s.xy(21.0, 13.0), -0.014), (*s.xy(-8.0, 13.0), -0.014)], (0, 0, 1), 0.28))
    # Staggered stone slabs across visible street margins (left, right, front, back behind door)
    rng = np.random.default_rng(1301)
    sw, sd, gap = 0.62, 0.44, 0.016
    for row_i, z0 in enumerate(np.arange(-3.0, 11.4, sd)):
        shift = (sw * 0.5) if (row_i % 2) else 0.0
        for x0 in np.arange(-6.0 - shift, 19.0, sw):
            # Skip deep interior (hidden under dark wood / red hex tiles)
            cx_g = (x0 + sw * 0.5) / T + 6.5
            cz_g = (z0 + sd * 0.5) / T + 4.0
            if 0.8 < cx_g < 12.2 and 0.8 < cz_g < 7.2:
                continue
            xa, xb = x0 + gap, x0 + sw - gap
            ya, yb = -(z0 + sd - gap), -(z0 + gap)
            sl = 'road' if rng.random() > 0.24 else 'mortar'
            tone = float(rng.uniform(0.02, 0.24))
            s.out.append(S.quad(sl, [(xa, ya, -0.008), (xb, ya, -0.008), (xb, yb, -0.008), (xa, yb, -0.008)], (0, 0, 1), tone))


def dining_dark_wood_floor(s):
    """rich dark aged walnut floorboards (深色舊木地板) covering dining area x=0..7, z=0..8 (no border strip!)"""
    rng = np.random.default_rng(1302)
    xa0, ya0 = s.xy(0.0, 8.0)
    xa1, ya1 = s.xy(7.0, 0.0)
    # Dark wood joint backing STRICTLY clipped inside diagonal window line (0, 6.48) -> (2.02, 8.0)!
    xc, yc = s.xy(2.02, 8.0)
    xd, yd = s.xy(0.0, 6.48)
    s.solid.append(P_('paveDeep', [(xa0, yd, -0.002), (xc, ya0, -0.002), (xa1, ya0, -0.002), (xa1, ya1, -0.002), (xa0, ya1, -0.002)],
                      [(0, 1, 2), (0, 2, 3), (0, 3, 4)], [V(0, 0, 1)] * 5, 0.30))
    n_rows = 24
    step = (ya1 - ya0) / n_rows
    gap = 0.005
    for r in range(n_rows):
        y0, y1 = ya0 + r * step + gap * 0.5, ya0 + (r + 1) * step - gap * 0.5
        offset = (r * 0.67) % 1.4
        xs = [xa0]
        x_cur = xa0 + 0.55 + offset * 0.55
        while x_cur < xa1 - 0.35:
            xs.append(x_cur)
            x_cur += float(rng.uniform(0.95, 1.45))
        xs.append(xa1)
        for j in range(len(xs) - 1):
            px0, px1 = xs[j] + gap * 0.5, xs[j + 1] - gap * 0.5
            # Clip front-left chamfer corner (diagonal line approx (0,6.28)->(2.02,8.0))
            sl = 'pave' if (r + j) % 3 != 0 else 'paveB'
            tone = float(rng.uniform(0.0, 0.24))
            # Strictly clip dark floorboards INSIDE the front-left diagonal window line (0, 6.48) -> (2.02, 8.0)!
            gx0 = px0 / T + 6.5
            gz0 = 4.0 - y0 / T
            # Line: (gz - 6.48) / (8.0 - 6.48) = gx / 2.02  -> outside when gz > 6.48 + 0.752 * gx
            if gz0 > 6.48 + 0.752 * gx0:
                continue
            s.solid.append(S.quad(sl, [(px0, y0, 0.0), (px1, y0, 0.0), (px1, y1, 0.0), (px0, y1, 0.0)], (0, 0, 1), tone))


def kitchen_red_hex_tiles(s):
    """warm terracotta RED hexagonal ceramic tiles (紅色六角磚) covering kitchen x=7..13, z=0..8 —
    meets dark wood floorboards directly at x=7.0 with ZERO divider line or border frame!"""
    rng = np.random.default_rng(1303)
    xa0, ya0 = s.xy(7.0, 8.0)
    xa1, ya1 = s.xy(13.0, 0.0)
    s.solid.append(S.quad('grout', [(xa0, ya0, -0.002), (xa1, ya0, -0.002), (xa1, ya1, -0.002), (xa0, ya1, -0.002)], (0, 0, 1), 0.16))
    R = 0.135
    dx = R * 1.5
    dy = R * math.sqrt(3.0)
    r_in = R - 0.006
    ang = np.linspace(0, math.tau, 6, endpoint=False)
    ca, sa = np.cos(ang) * r_in, np.sin(ang) * r_in
    col = 0
    cx = xa0 + R * 0.45
    while cx < xa1 + R * 0.2:
        y_off = (dy * 0.5) if (col % 2) else 0.0
        cy = ya0 + y_off
        while cy < ya1 + R * 0.2:
            pts = []
            for k in range(6):
                px = min(max(cx + ca[k], xa0 + 0.002), xa1 - 0.002)
                py = min(max(cy + sa[k], ya0 + 0.002), ya1 - 0.002)
                pts.append((px, py, 0.0))
            if max(p[0] for p in pts) - min(p[0] for p in pts) > 0.025 and max(p[1] for p in pts) - min(p[1] for p in pts) > 0.025:
                sl = 'tile' if rng.random() > 0.35 else 'tileB'
                tone = float(rng.uniform(0.0, 0.26))
                s.solid.append(P_(sl, pts, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)], [V(0, 0, 1)] * 6, tone))
            cy += dy
        cx += dx
        col += 1


def sunlight_window_beams(s):
    """warm diagonal golden sunlight patches casting the wood-lattice window grid onto the dark wood floor!"""
    base_x, base_y = s.xy(0.82, 5.88)
    dx1, dy1 = 0.36, 0.16
    dx2, dy2 = 0.36, 0.62
    for i in range(3):
        for j in range(2):
            u = i * 0.44 + 0.05 * j
            v = j * 0.68
            ox = base_x + u * dx1 + v * dx2
            oy = base_y + u * dy1 + v * dy2
            pts = [
                (ox, oy, 0.0022),
                (ox + dx1 * 0.90, oy + dy1 * 0.90, 0.0022),
                (ox + dx1 * 0.90 + dx2 * 0.74, oy + dy1 * 0.90 + dy2 * 0.74, 0.0022),
                (ox + dx2 * 0.74, oy + dy2 * 0.74, 0.0022),
            ]
            s.glass.append(S.quad('shine', pts, (0, 0, 1), 0.10 - 0.04 * j))


# ------------------------------------------------------------------ green wainscot & cream wall & roof beams & pendant lamps
def green_wainscot_run(p0, p1, z0=0.0, z1=0.56, pitch=0.14):
    """vertical deep forest-green beadboard wainscot (墨綠木腰牆) with walnut cap rail & baseboard"""
    a, b = np.array(p0, float), np.array(p1, float)
    d = b - a
    L = float(np.linalg.norm(d))
    t = d / L
    # Inward normal assuming counter-clockwise perimeter around interior
    n2 = np.array([t[1], -t[0]])
    ang = math.degrees(math.atan2(d[1], d[0]))
    Rm = np.array([[math.cos(math.radians(ang)), -math.sin(math.radians(ang)), 0],
                   [math.sin(math.radians(ang)), math.cos(math.radians(ang)), 0],
                   [0, 0, 1]])
    mid = (a + b) * 0.5
    local = [S.quad('wainDeep', [(-L / 2, 0, z0), (L / 2, 0, z0), (L / 2, 0, z1), (-L / 2, 0, z1)], (0, -1, 0), 0.22)]
    n = max(int(round(L / pitch)), 2)
    step = L / n
    for i in range(n):
        xa = -L / 2 + i * step + 0.005
        xb = -L / 2 + (i + 1) * step - 0.005
        sl = 'wain' if i % 2 == 0 else 'wainB'
        local.append(S.quad(sl, [(xa, -0.007, z0 + 0.07), (xb, -0.007, z0 + 0.07), (xb, -0.007, z1 - 0.03), (xa, -0.007, z1 - 0.03)], (0, -1, 0), 0.03 + 0.06 * (i % 3)))
    local += bx3('woodDark', L + 0.01, 0.034, 0.070, 0, -0.017, z0 + 0.035, mix=0.14)
    local += bx3('cap', L + 0.02, 0.048, 0.040, 0, -0.022, z1 - 0.012, mix=0.10)
    return move(local, Rm, (mid[0], mid[1], 0.0))


def vintage_opal_pendant(drop=0.18):
    """old-house brass & scalloped warm opal-glass pendant lamp (老式吊燈)"""
    return [
        post('iron', (0, 0, 0.0), (0, 0, -drop), 0.008, 0.008, 8, k=2, mix=0.20),
        post('gold', (0, 0, -drop + 0.02), (0, 0, -drop - 0.025), 0.028, 0.036, 16, k=2, mix=0.06),
        S.lathe('trim', [(0.032, -drop - 0.020), (0.095, -drop - 0.040), (0.150, -drop - 0.088), (0.156, -drop - 0.098), (0.136, -drop - 0.100), (0.086, -drop - 0.052), (0.028, -drop - 0.034)], 24, (0, 0, 0), mix=0.04),
        S.blob('bulb', (0, 0, -drop - 0.088), (0.046, 0.046, 0.048), 14, 8, low=-0.95, mix=0.0),
    ]


# ------------------------------------------------------------------ bespoke left-wall hero fixtures (facing +X straight at camera!)
def old_dish_cupboard():
    """classic Taiwanese glass-fronted wooden dish cupboard (老碗櫃), front = -Y (rotate to +X!):
    turned wooden feet, double lower wood doors, upper recessed ceramic bowl display + sliding framed glass!"""
    w, d = 0.72, 0.34
    out = []
    # Turned stubby wooden feet
    for sx in (-w * 0.42, w * 0.42):
        for sy in (-d * 0.38, d * 0.38):
            out.append(post('woodDark', (sx, sy, 0.0), (sx, sy, 0.08), 0.028, 0.034, 12, k=2, mix=0.16))
    # Lower wooden cabinet base (z=0.08..0.52)
    out += bx3('wood', w, d, 0.44, 0, 0, 0.30, mix=0.08)
    for sx in (-w * 0.23, w * 0.23):
        out += bx3('woodDark', w * 0.42, 0.024, 0.34, sx, -d * 0.5 - 0.006, 0.30, mix=0.16)
        out += bx3('woodPale', w * 0.35, 0.028, 0.27, sx, -d * 0.5 - 0.010, 0.30, mix=0.06)
        out.append(knob_dot('gold', sx + (0.09 if sx < 0 else -0.09), -d * 0.5 - 0.024, 0.30, r=0.014, normal=(0, -1, 0)))
    # Projecting beveled mid-counter ledge
    out += bx3('woodDark', w + 0.05, d + 0.05, 0.038, 0, -0.015, 0.535, mix=0.14)
    # Upper recessed dish display hutch (z=0.55..1.16)
    hd = d * 0.80
    out += bx3('wood', w, hd, 0.61, 0, d * 0.10, 0.855, mix=0.08)
    out += bx3('kick', w - 0.08, 0.02, 0.52, 0, -hd * 0.5 + d * 0.10 + 0.01, 0.84, mix=0.30)
    # Upper shelves & BRIGHT stacked blue/cream vintage porcelain bowls visible clearly in cupboard front!
    for sz in (0.72, 0.92):
        out += bx3('woodDark', w - 0.06, hd - 0.02, 0.026, 0, d * 0.10, sz, mix=0.14)
        for bx_p, sl in ((-0.20, 'trim'), (-0.02, 'water'), (0.16, 'trim')):
            for k in range(3):
                out.append(post(sl, (bx_p, -0.06, sz + 0.014 + k * 0.034), (bx_p, -0.06, sz + 0.044 + k * 0.034), 0.056, 0.072, 16, k=2, mix=0.02))
    # Outer vertical mullion stiles, cream framed trim & crown cornice
    for sx in (-w * 0.48, 0.0, w * 0.48):
        out += bx3('woodDark', 0.044, 0.034, 0.59, sx, -hd * 0.5 + d * 0.10 - 0.012, 0.85, mix=0.14)
    out += bx3('trim', w - 0.04, 0.018, 0.022, 0, -hd * 0.5 + d * 0.10 - 0.024, 0.56, mix=0.04)
    out += bx3('woodDark', w + 0.08, hd + 0.08, 0.052, 0, d * 0.08, 1.18, mix=0.14)
    return out


def cushioned_long_bench(length=1.92):
    """cozy old-house long wooden bench with forest-green tufted cushion & backrest (有坐墊的長木椅), front = -Y"""
    d, sh = 0.38, 0.32
    out = []
    # Chunky turned legs + cross stretchers
    for sx in (-length * 0.46, 0.0, length * 0.46):
        for sy in (-d * 0.40, d * 0.40):
            out.append(post('woodDark', (sx, sy, 0.0), (sx, sy, sh - 0.04), 0.032, 0.038, 10, k=2, mix=0.16))
        out += bx3('woodDark', 0.044, d * 0.82, 0.036, sx, 0, 0.12, mix=0.16)
    # Seat apron deck
    out += bx3('wood', length, d, 0.052, 0, 0, sh - 0.026, mix=0.08)
    # Plush forest-green upholstered seat cushion divided into 3 soft bolsters!
    cw = (length - 0.08) / 3.0
    for i in range(3):
        cx = (i - 1) * cw
        out += bx3('cloth', cw - 0.018, d - 0.05, 0.072, cx, -0.008, sh + 0.036, mix=0.04 + 0.04 * (i % 2))
        out.append(knob_dot('trim', cx, -0.008, sh + 0.074, r=0.014, normal=(0, 0, 1)))
    # Slatted wooden backrest leaning against wall + top rail
    out += bx3('woodDark', length + 0.02, 0.046, 0.052, 0, d * 0.44, sh + 0.36, mix=0.14)
    for sx in np.linspace(-length * 0.46, length * 0.46, 11):
        out += bx3('wood', 0.038, 0.026, 0.34, float(sx), d * 0.44, sh + 0.17, mix=0.08)
    # Curved solid wooden armrests at both ends
    for sx in (-length * 0.48, length * 0.48):
        out += bx3('woodDark', 0.056, d * 0.90, 0.042, sx, 0.0, sh + 0.16, mix=0.14)
        out += bx3('woodDark', 0.048, 0.048, 0.17, sx, -d * 0.36, sh + 0.075, mix=0.16)
    # One warm cream & terracotta accent throw pillow resting on seat
    out += bx3('petalC', 0.18, 0.075, 0.16, -length * 0.34, 0.08, sh + 0.14, mix=0.06)
    return out


def vintage_table_radio():
    """large nostalgic wooden tabletop radio (老收音機) with slatted speaker grille & glowing dial!"""
    out = []
    out += bx3('woodDark', 0.34, 0.19, 0.22, 0, 0, 0.11, mix=0.14)
    out += bx3('wood', 0.30, 0.17, 0.18, 0, -0.016, 0.11, mix=0.06)
    # Woven cream speaker cloth panel + horizontal slats
    out += bx3('trim', 0.14, 0.018, 0.13, -0.065, -0.104, 0.11, mix=0.04)
    for rz in (0.075, 0.110, 0.145):
        out += bx3('woodDark', 0.14, 0.014, 0.012, -0.065, -0.112, rz, mix=0.14)
    # Warm glowing tuning dial window + red needle
    out += bx3('bulb', 0.105, 0.016, 0.068, 0.078, -0.104, 0.132, mix=0.02)
    out += bx3('red', 0.008, 0.018, 0.056, 0.086, -0.112, 0.132, mix=0.04)
    # Twin turned brass tuning knobs & telescoping chrome antenna
    for kx in (0.048, 0.108):
        out.append(knob_dot('gold', kx, -0.108, 0.068, r=0.020, normal=(0, -1, 0)))
    out.append(post('metal', (0.12, 0.04, 0.21), (0.20, 0.04, 0.42), 0.006, 0.004, 8, k=2))
    return out


def big_old_clock(r=0.25):
    """oversized classic round mahogany wall clock (大老掛鐘), facing -Y (rotate to +X or back wall!)"""
    m = 28
    out = [
        post('woodDark', (0, 0.0, 0), (0, -0.050, 0), r * 1.10, r * 1.04, m, k=2, mix=0.14),
        post('wood', (0, -0.050, 0), (0, -0.062, 0), r * 1.02, r * 0.96, m, k=2, mix=0.06),
        post('gold', (0, -0.060, 0), (0, -0.070, 0), r * 0.91, r * 0.89, m, k=2, mix=0.06),
        post('trim', (0, -0.068, 0), (0, -0.075, 0), r * 0.86, r * 0.86, m, k=2, mix=0.02),
    ]
    for i in range(12):
        a = i * math.tau / 12
        major = (i % 3 == 0)
        r0, r1 = r * (0.62 if major else 0.70), r * 0.80
        out.append(post('gold' if major else 'slate',
                        (math.sin(a) * r0, -0.080, math.cos(a) * r0),
                        (math.sin(a) * r1, -0.080, math.cos(a) * r1),
                        0.010 if major else 0.006, 0.010 if major else 0.006, 6, k=2, mix=0.10))
    out.append(post('slate', (0, -0.084, 0), (-r * 0.36, -0.084, r * 0.25), 0.013, 0.008, 8, k=2, mix=0.22))
    out.append(post('slate', (0, -0.088, 0), (r * 0.48, -0.088, r * 0.38), 0.010, 0.006, 8, k=2, mix=0.22))
    out.append(post('red', (0, -0.092, -r * 0.14), (r * 0.12, -0.092, r * 0.66), 0.005, 0.005, 6, k=2, mix=0.04))
    out.append(knob_dot('gold', 0, -0.094, 0, r=0.022, normal=(0, -1, 0)))
    # Classic wooden drop pendulum window tab below clock
    out += bx3('woodDark', 0.14, 0.046, 0.14, 0, -0.024, -r * 1.18, mix=0.14)
    out += bx3('gold', 0.06, 0.052, 0.06, 0, -0.028, -r * 1.18, mix=0.06)
    return out


def menu_plaque_row(n=5, spacing=0.26):
    """hanging carved wooden menu plaques with distinct sculpted food emblems (NO text!), facing -Y"""
    rw = n * spacing + 0.12
    out = bx3('woodDark', rw, 0.032, 0.048, 0, -0.016, 0.20, mix=0.14)
    for i in range(n):
        x = (i - (n - 1) / 2) * spacing
        out.append(knob_dot('gold', x, -0.034, 0.20, r=0.011, normal=(0, -1, 0)))
        out.append(post('rope', (x - 0.042, -0.026, 0.195), (x - 0.042, -0.026, 0.135), 0.004, 0.004, 6, k=2))
        out.append(post('rope', (x + 0.042, -0.026, 0.195), (x + 0.042, -0.026, 0.135), 0.004, 0.004, 6, k=2))
        sl = 'woodPale' if i % 2 == 0 else 'trim'
        out += bx3('woodDark', 0.20, 0.022, 0.28, x, -0.022, -0.005, mix=0.16)
        out += bx3(sl, 0.17, 0.024, 0.25, x, -0.028, -0.005, mix=0.04)
        k = i % 5
        if k == 0:
            out += bx3('water', 0.10, 0.014, 0.036, x, -0.042, -0.028, mix=0.06)
            out.append(S.blob('trim', (x, -0.044, 0.008), (0.048, 0.014, 0.028), 12, 6, low=-0.4))
            out.append(S.blob('potDeep', (x, -0.050, 0.018), (0.030, 0.010, 0.018), 10, 6, low=-0.6))
        elif k == 1:
            out += bx3('pot', 0.105, 0.014, 0.036, x, -0.042, -0.025, mix=0.06)
            out += bx3('red', 0.088, 0.016, 0.018, x, -0.044, 0.0, mix=0.04)
        elif k == 2:
            out.append(S.blob('red', (x, -0.044, -0.008), (0.046, 0.016, 0.038), 14, 6, low=-0.8))
            out.append(post('leaf', (x, -0.048, 0.026), (x + 0.018, -0.048, 0.044), 0.010, 0.006, 6, k=2))
        elif k == 3:
            out += bx3('wain', 0.092, 0.016, 0.044, x, -0.042, -0.015, mix=0.08)
            out += bx3('gold', 0.106, 0.016, 0.014, x, -0.044, 0.014, mix=0.06)
        else:
            for dx in (-0.022, 0.0, 0.022):
                out.append(post('leaf', (x, -0.044, -0.042), (x + dx * 1.4, -0.044, 0.034), 0.016, 0.008, 6, k=2))
    return out


# ------------------------------------------------------------------ old-street exterior architecture (紅磚牆, 花窗, 屋瓦, 花台)
def clay_tile_eaves(length, depth=0.46, slope=0.14):
    """dark slate-grey corrugated Taiwanese clay-tile roof eaves (屋瓦) extending toward -Y"""
    n = max(int(length / 0.14), 6)
    xs = np.linspace(-length / 2, length / 2, 2 * n + 1)
    zs = np.where(np.arange(2 * n + 1) % 2, 0.032, 0.0)
    G = [np.c_[xs, np.full(len(xs), depth * 0.5), slope + zs],
         np.c_[xs, np.full(len(xs), -depth * 0.5), zs]]
    out = [skin('slate', G, np.tile(unit(V(0, -slope, depth)[None])[0], (2, len(xs), 1)),
                np.tile(np.where(np.arange(2 * n + 1) % 2, 0.05, 0.30), 2), False)]
    # Curved drip-tile end caps along lower eave edge
    for i in range(1, 2 * n + 1, 2):
        out.append(post('slate', (float(xs[i]), -depth * 0.5, 0.018), (float(xs[i]), -depth * 0.5 - 0.024, 0.016), 0.034, 0.030, 8, k=2, mix=0.18))
    return out


def brick_house_with_breeze_window(length=2.8, h=1.22):
    """old-street neighbor red-brick wall (紅磚牆) with decorative terracotta breeze-block lattice window (花窗),
    clay-tile roof eaves (屋瓦) & lush stone flower planter (花台) at base! Front = -Y."""
    out = bx3('brickDeep', length, 0.24, h, 0, 0.12, h / 2, mix=0.14)
    # Staggered relief brick courses
    rows, cols = 8, max(int(length / 0.36), 4)
    rh, cw = (h - 0.08) / rows, (length - 0.06) / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2) else 0.0
        for c in range(-1, cols + 1):
            xa = max(-length / 2 + 0.02, -length / 2 + 0.03 + c * cw + off + 0.008)
            xb = min(length / 2 - 0.02, -length / 2 + 0.03 + (c + 1) * cw + off - 0.008)
            if xb - xa < 0.05:
                continue
            sl = 'brick' if (r + c) % 3 != 0 else 'brickB'
            out += bx3(sl, xb - xa, 0.016, rh - 0.012, (xa + xb) * 0.5, -0.008, 0.04 + (r + 0.5) * rh, mix=0.04 + 0.08 * ((r * 3 + c) % 3), bottom=False)
    # Decorative ceramic breeze-block lattice window (花窗!) recessed in upper-middle wall
    win_w, win_h, wz = min(length * 0.44, 0.96), 0.42, 0.78
    out += bx3('mortar', win_w + 0.10, 0.042, win_h + 0.10, 0, -0.020, wz, mix=0.08)
    out += bx3('kick', win_w, 0.046, win_h, 0, -0.022, wz, mix=0.32)
    # 3x2 crisp creamy geometric hollow terracotta lattice rings protruding cleanly inside 花窗!
    for ix in (-win_w * 0.30, 0.0, win_w * 0.30):
        for iz in (wz - win_h * 0.22, wz + win_h * 0.22):
            out.append(post('trim', (ix, -0.038, iz), (ix, -0.058, iz), 0.068, 0.068, 12, k=2, mix=0.04))
            out.append(post('kick', (ix, -0.056, iz), (ix, -0.062, iz), 0.042, 0.042, 12, k=2, mix=0.30))
    out += move(clay_tile_eaves(length + 0.16, depth=0.52, slope=0.18), t=(0, -0.04, h - 0.02))
    # Stone flower planter box (花台) at base with layered leafy foliage & warm blossoms!
    pw = length * 0.72
    out += bx3('road', pw, 0.34, 0.26, 0, -0.17, 0.13, mix=0.10)
    out += bx3('mortar', pw + 0.05, 0.39, 0.044, 0, -0.17, 0.275, mix=0.08)
    out += bx3('kick', pw - 0.08, 0.26, 0.020, 0, -0.17, 0.268, mix=0.30)
    for k_f, fx in enumerate(np.linspace(-pw * 0.38, pw * 0.38, max(int(pw / 0.34), 3))):
        for a_l in np.linspace(0, math.tau, 5, endpoint=False):
            aa = a_l + k_f * 0.6
            out.append(post('leaf' if (k_f + int(a_l)) % 2 == 0 else 'leafB',
                            (float(fx), -0.17, 0.27),
                            (float(fx) + math.cos(aa) * 0.13, -0.17 + math.sin(aa) * 0.10, 0.36 + 0.05 * (k_f % 2)),
                            0.026, 0.048, 6, k=2, mix=0.06))
        if k_f % 2 == 0:
            out.append(S.blob('petalC', (float(fx), -0.17, 0.42), (0.040, 0.040, 0.032), 10, 6, low=-0.6, mix=0.04))
    return out


# ------------------------------------------------------------------ bespoke dark-walnut rounded-end counters
def walnut_counter(s, pts, doors_spec=(), joints=(), slats_sides=False, curtains=()):
    """4-2-grade deep walnut rounded-end bullnose counter with antique cream framed cabinets & half-curtains!"""
    p = [(*s.xy(x, z), rr * T) for x, z, rr in pts]
    s.waist += [[x, z] for x, z, rr in pts if 0.45 < rr and [x, z] not in s.waist]
    a = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
    O = K.plan(p if a > 0 else p[::-1], Q(0.22, 0.32))
    s.solid += K.counter(O, [(*s.xy(x, z), yaw, w) for x, z, yaw, w in doors_spec], body='cab', front='cabDoor', top='top')
    for a_, b_ in joints:
        a_, b_ = s.xy(*a_), s.xy(*b_)
        d = unit((b_ - a_)[None])[0]
        n = np.array([-d[1], d[0]]) * 0.0028
        s.solid.append(S.quad('topDeep', [(*(a_ + n), TOP + 0.0012), (*(a_ - n), TOP + 0.0012), (*(b_ - n), TOP + 0.0012), (*(b_ + n), TOP + 0.0012)], (0, 0, 1), 0.18))
    if slats_sides:
        s.solid += K.slats(O, 0.12, TOP - 0.058, 0.032, pitch=0.145, slot='cab', gap=0.008)
    # Chunky dark walnut bottom rail & upper bevel apron
    s.solid.append(solid('woodDark', lambda i=0.: O(0.022 + i), [(0.016, 0.055, 0, -1), (0, 0.055, 1, 0), (0, 0.120, 1, 0), (0.016, 0.120, 0, 1)], 0.16))
    s.solid.append(solid('wood', lambda i=0.: O(0.026 + i), [(0.014, TOP - 0.064, 0, -1), (0, TOP - 0.064, 1, 0), (0, TOP - 0.038, 1, 0), (0.014, TOP - 0.038, 0, 1)], 0.10))
    # Pleated fabric half-curtains (布簾) tucked inside cabinet fronts!
    for cx, cz, yaw_deg, cw in curtains:
        mx, my = s.xy(cx, cz)
        Ry = math.radians(yaw_deg)
        Rm = np.array([[math.cos(Ry), -math.sin(Ry), 0], [math.sin(Ry), math.cos(Ry), 0], [0, 0, 1]])
        cp = [bx3('kick', cw, 0.020, 0.30, 0, 0.008, 0.27, mix=0.35),
              [post('wood', (-cw * 0.52, -0.024, 0.42), (cw * 0.52, -0.024, 0.42), 0.008, 0.008, 8, k=2)]]
        flat = cp[0] + cp[1]
        for k_p in range(6):
            px = (k_p - 2.5) * (cw / 6.0)
            flat += bx3('cloth' if k_p % 2 == 0 else 'wainB', cw / 6.0 - 0.006, 0.018 + 0.010 * (k_p % 2), 0.26, px, -0.022, 0.28, mix=0.05 * (k_p % 2))
        s.solid += move(flat, Rm, (mx, my, 0.0))
    pm, mm = O(0.072)
    s.shade.append(K.shade(np.vstack([pm, pm[:1]]), np.vstack([mm, mm[:1]]), 0.20, 0.0024))
    return O


# ------------------------------------------------------------------ main 1-3 shop builder
def shop_1_3():
    pts = [(-.02, -.02, 0), (13.02, -.02, 0), (13.02, 8.02, 0), (2.02, 8.02, 0), (-.02, 6.42, 0)]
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

    # 1. CONTRASTING FLOORS: old-street flagstone road OUTSIDE, dark walnut planks (dining) + red hex tiles (kitchen) INSIDE!
    # Direct edge-to-edge transition at x=7.0 — ZERO divider line, ZERO border frame!
    old_street_flagstones(s)
    dining_dark_wood_floor(s)
    kitchen_red_hex_tiles(s)
    # Note: hard-edged glass sunlight quad removed per review so wood floor reads naturally clean!

    bx = lambda c: float(s.xy(c, 0)[0])
    by = float(s.xy(0, 0)[1]) + 0.04
    lx = float(s.xy(0, 0)[0]) - 0.04
    rx = float(s.xy(13.0, 0)[0]) + 0.04
    zy = lambda r: float(s.xy(0, r)[1])
    fy_front = zy(8.0) - 0.04

    # 2. BACK WALL: cream-yellow plaster + DEEP FOREST-GREEN vertical wood wainscot + doorway E=(3,0)
    for c0, c1 in ((-0.08, 2.92), (4.08, 13.08)):
        w_seg = (c1 - c0) * T
        cx = (c0 + c1) * 0.5
        s.solid += move(bx3('wall', w_seg, 0.26, HIGH, 0, 0.13, HIGH / 2, mix=0.06), t=(bx(cx), by, 0.0))
        s.solid += move(bx3('cap', w_seg + 0.04, 0.34, 0.07, 0, 0.13, HIGH + 0.035, mix=0.14), t=(bx(cx), by, 0.0))
        s.solid += green_wainscot_run((bx(c0 + 0.04), by - 0.008), (bx(c1 - 0.02), by - 0.008), 0.0, 0.56)
    # Door E header (z >= 1.18m strictly clear!)
    s.solid += move(bx3('wall', 1.16 * T + 0.04, 0.26, HIGH - 1.18, 0, 0.13, (1.18 + HIGH) * 0.5, mix=0.06), t=(bx(3.50), by, 0.0))
    s.solid += move(bx3('cap', 1.16 * T + 0.06, 0.34, 0.07, 0, 0.13, HIGH + 0.035, mix=0.14), t=(bx(3.50), by, 0.0))
    s.solid += move(bx3('woodDark', 1.32 * T, 0.08, 0.055, 0, 0.02, 1.21, mix=0.14), t=(bx(3.50), by, 0.0))

    # Left wall (x=0, z=0..6.54) — TALL enough (1.42m!) to showcase clock, menu plaques, dish cupboard & green wainscot!
    LH = 1.42
    s.solid += move(bx3('wall', 0.20, 6.56 * T, LH, -0.10, 0, LH / 2, mix=0.06), t=(lx, zy(3.27), 0.0))
    s.solid += move(bx3('cap', 0.26, 6.60 * T, 0.065, -0.10, 0, LH + 0.032, mix=0.14), t=(lx, zy(3.27), 0.0))
    s.solid += green_wainscot_run((lx + 0.010, zy(6.50)), (lx + 0.010, zy(0.0)), 0.0, 0.56)

    # Right kitchen wall (x=13, z=0..8) with forest-green dado & warm cream upper plaster
    RH = 1.18
    s.solid += move(bx3('wall', 0.20, 8.04 * T, RH, 0.10, 0, RH / 2, mix=0.06), t=(rx, zy(4.0), 0.0))
    s.solid += move(bx3('cap', 0.26, 8.08 * T, 0.06, 0.10, 0, RH + 0.03, mix=0.14), t=(rx, zy(4.0), 0.0))
    s.solid += green_wainscot_run((rx - 0.010, zy(0.0)), (rx - 0.010, zy(8.0)), 0.0, 0.56)

    # Exposed dark-timber ceiling beam stubs (木梁) along top edges + 3 warm vintage opal-glass pendant lamps (shifted clear of decor!)
    for cx_b in (2.30, 5.25, 9.65):
        s.solid += move(bx3('woodDark', 0.14, 0.42, 0.12, 0, -0.20, 1.50, mix=0.14), t=(bx(cx_b), by, 0.0))
    for cx_l in (2.30, 5.25, 9.65):
        s.put(vintage_opal_pendant(drop=0.14), cx_l, 0.34, 1.44, 0)

    # 3. CLEAN FLAT-TOPPED WOODEN LATTICE DIAGONAL WINDOW (左前角大木格斜窗) — crisp sash, visible glass & lattice, zero jagged overhangs!
    pw0 = (lx + 0.04, zy(6.48))
    pw1 = (bx(2.02), fy_front + 0.04)
    dw = np.array(pw1) - np.array(pw0)
    Lw = float(np.linalg.norm(dw))
    ang_w = math.degrees(math.atan2(dw[1], dw[0]))
    mid_w = (np.array(pw0) + np.array(pw1)) * 0.5
    Rw = np.array([[math.cos(math.radians(ang_w)), -math.sin(math.radians(ang_w)), 0],
                   [math.sin(math.radians(ang_w)), math.cos(math.radians(ang_w)), 0],
                   [0, 0, 1]])
    # Flush corner trim piers joining cleanly to the left wall cap & front brick curb (no poking ears!)
    s.solid += move(bx3('wain', 0.18, 0.20, 0.84, 0, 0, 0.42, mix=0.06), t=(lx - 0.02, zy(6.48), 0.0))
    s.solid += move(bx3('cap', 0.22, 0.24, 0.055, 0, 0, 0.86, mix=0.12), t=(lx - 0.02, zy(6.48), 0.0))
    s.solid += move(bx3('brick', 0.18, 0.18, 0.46, 0, 0, 0.23, mix=0.10), t=(bx(2.02), fy_front, 0.0))
    s.solid += move(bx3('cap', 0.22, 0.22, 0.048, 0, 0, 0.46, mix=0.12), t=(bx(2.02), fy_front, 0.0))
    # Low cream-wainscot sill wall shifted slightly OUTWARD onto the street edge so top rail stays strictly clear (HEAD >= 0.41m!)
    win_h0, win_h1 = 0.24, 0.72
    tilt = math.radians(-30.0)
    sh_h = (win_h1 - win_h0) / math.cos(tilt)
    sill_out = -(win_h1 - win_h0) * math.tan(abs(tilt))   # bottom sits -0.27m outward (-Y)!
    Rx_t = np.array([[1., 0., 0.], [0., math.cos(tilt), -math.sin(tilt)], [0., math.sin(tilt), math.cos(tilt)]])
    R_win = Rw @ Rx_t
    s.solid += move(bx3('wain', Lw, 0.14, win_h0 - 0.02, 0, sill_out, (win_h0 - 0.02) * 0.5, mix=0.06), Rw, (mid_w[0], mid_w[1], 0.0))
    s.solid += move(bx3('woodDark', Lw + 0.04, 0.18, 0.036, 0, sill_out, win_h0, mix=0.12), Rw, (mid_w[0], mid_w[1], 0.0))
    # Side triangular cheek panels sealing both ends of the angled bay window cleanly (strictly outward CCW normals!)
    for sx_c in (-Lw * 0.5, Lw * 0.5):
        nx_c = -1.0 if sx_c < 0 else 1.0
        pts_c = [(sx_c, 0.0, win_h0), (sx_c, 0.0, win_h1), (sx_c, sill_out, win_h0)]
        if sx_c < 0:
            pts_c = pts_c[::-1]
        s.solid += move([P_('wain', pts_c, [(0, 1, 2)], [V(nx_c, 0, 0)] * 3, 0.08)], Rw, (mid_w[0], mid_w[1], 0.0))
        s.solid += move(bx3('woodDark', 0.045, abs(sill_out) + 0.06, win_h0, sx_c, sill_out * 0.5, win_h0 * 0.5, mix=0.12), Rw, (mid_w[0], mid_w[1], 0.0))
    # Mid-center offset shifts top rail cleanly back to y=0.0 (strictly clear of room!) while window glass & lattice face camera!
    mid_shift = Rw @ np.array([0.0, sill_out * 0.5, 0.0])
    win_origin = (mid_w[0] + mid_shift[0], mid_w[1] + mid_shift[1], (win_h0 + win_h1) * 0.5)
    sash_parts = []
    # Walnut outer top/bottom frame bars + cream inner sash bars (completely flat, clean, zero jaggies!)
    sash_parts += bx3('wood', Lw + 0.02, 0.056, 0.046, 0, 0, sh_h * 0.5 + 0.008, mix=0.08)
    sash_parts += bx3('trim', Lw - 0.04, 0.038, 0.030, 0, -0.004, -sh_h * 0.5 + 0.015, mix=0.04)
    sash_parts += bx3('trim', Lw - 0.04, 0.038, 0.030, 0, -0.004, sh_h * 0.5 - 0.020, mix=0.04)
    # 5 crisp vertical cream wooden mullions & 2 horizontal muntins creating classic multi-pane Taiwanese 木格窗!
    for u_m in np.linspace(-(Lw - 0.10) * 0.5, (Lw - 0.10) * 0.5, 5):
        sash_parts += bx3('trim', 0.038, 0.042, sh_h - 0.02, float(u_m), -0.006, -0.004, mix=0.04)
    for fz in (-0.16, 0.16):
        sash_parts += bx3('trim', Lw - 0.06, 0.040, 0.026, 0.0, -0.006, sh_h * fz, mix=0.04)
    # Backing dark-sky blue window tint behind the glass so glass reads clearly even against dark walnut floorboards!
    sash_parts.append(S.quad('water', [(-(Lw - 0.10) * 0.5, 0.014, -sh_h * 0.46), ((Lw - 0.10) * 0.5, 0.014, -sh_h * 0.46),
                                       ((Lw - 0.10) * 0.5, 0.014, sh_h * 0.46), (-(Lw - 0.10) * 0.5, 0.014, sh_h * 0.46)], (0, -1, 0), 0.18))
    s.solid += move(sash_parts, R_win, win_origin)
    # Clear sky-blue glossy glass pane over the lattice frame!
    glass_q = [S.quad('glass', [(-(Lw - 0.10) * 0.5, -0.016, -sh_h * 0.46), ((Lw - 0.10) * 0.5, -0.016, -sh_h * 0.46),
                                ((Lw - 0.10) * 0.5, -0.016, sh_h * 0.46), (-(Lw - 0.10) * 0.5, -0.016, sh_h * 0.46)], (0, -1, 0), 0.06)]
    s.glass += move(glass_q, R_win, win_origin)

    # Low front red-brick & green-wainscot curb wall (c=2.02..7.0, h=0.46m so all 3 tables stay 100% open!)
    fw_len = (7.0 - 2.02) * T
    s.solid += move(bx3('brick', fw_len, 0.18, 0.42, 0, 0, 0.21, mix=0.10), t=(bx(4.51), fy_front, 0.0))
    s.solid += move(bx3('cap', fw_len + 0.04, 0.24, 0.048, 0, 0, 0.444, mix=0.14), t=(bx(4.51), fy_front, 0.0))

    # 4. HERO INNER WALL PROPS — PACKED ON LEFT WALL (facing +X straight toward camera!) & BACK WALL!
    Rz_left_in = np.array([[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]])   # local -Y -> +X (inward facing room!)
    # (A) (0,0..1)# Glass-fronted old wooden dish cupboard (老碗櫃)
    s.solid += move(old_dish_cupboard(), Rz_left_in, (lx + 0.22, zy(0.56), 0.0))
    # (B) (0,1.1..3.9)# Cozy forest-green cushioned long wooden bench (有坐墊長木椅)
    s.solid += move(cushioned_long_bench(length=1.96), Rz_left_in, (lx + 0.24, zy(2.50), 0.0))
    # (C) Small wooden end-table + vintage tabletop radio (老收音機) right beside bench!
    s.solid += move(bx3('woodDark', 0.36, 0.26, 0.34, 0, 0, 0.17, mix=0.14), Rz_left_in, (lx + 0.20, zy(3.75), 0.0))
    s.solid += move(vintage_table_radio(), Rz_left_in, (lx + 0.22, zy(3.75), 0.34))
    # (D) BIG round mahogany wall clock (大老掛鐘) prominently on LEFT WALL above bench!
    s.solid += move(big_old_clock(0.24), Rz_left_in, (lx + 0.020, zy(2.10), 1.06))
    # (E) Row of 5 carved wooden menu plaques (木頭菜牌) on LEFT WALL right next to clock & ALSO 4 on BACK WALL!
    s.solid += move(menu_plaque_row(n=5, spacing=0.25), Rz_left_in, (lx + 0.020, zy(4.55), 0.96))
    s.solid += move(menu_plaque_row(n=6, spacing=0.255), t=(bx(5.88), by - 0.016, 0.90))
    # Vintage framed landscape art on back wall left of door (no overlap with pendant!)
    s.solid += move(bx3('woodDark', 0.44, 0.028, 0.34, 0, -0.014, 0.0, mix=0.14) + bx3('trim', 0.38, 0.032, 0.28, 0, -0.018, 0.0, mix=0.03) +
                    bx3('water', 0.34, 0.034, 0.14, 0, -0.022, 0.05, mix=0.08) + bx3('leaf', 0.34, 0.036, 0.10, 0, -0.024, -0.06, mix=0.06), t=(bx(1.42), by - 0.016, 0.96))
    Rx_wall = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    s.solid += move(S.rail(0.72, [(-0.24, S.tool('ladle')), (0.0, S.tool('turner', 0.23)), (0.24, S.tool('ladle', 0.21))]), Rx_wall, (bx(9.20), by - 0.018, 0.94))
    s.solid += move(S.shelf(0.66, [(-0.20, S.bottle('pot', 0.17, 0.026)), (-0.08, S.bottle('crisp', 0.15, 0.025)), (0.08, S.jar(0.038, 0.085, fill='red')), (0.20, S.jar(0.038, 0.095, fill='gold'))]), Rx_wall, (bx(10.85), by - 0.018, 0.86))
    # Brass rack on right kitchen inner wall (x=13)
    Rz_right_in = np.array([[0., 1., 0.], [-1., 0., 0.], [0., 0., 1.]])
    s.solid += move(menu_plaque_row(n=3, spacing=0.24), Rz_right_in, (rx - 0.020, zy(2.50), 0.90))

    # 5. DEEP WALNUT ROUNDED-END COUNTERS (照 4-2 圓角、深胡桃木檯面、布簾與抽屜!)
    # Left playable stubs (0,4)= (0,5)=
    walnut_counter(s, [(0.0, 4.0, 0.0), (1.0, 4.0, 0.12), (1.0, 6.0, 0.12), (0.0, 6.0, 0.0)],
                   doors_spec=[(1.0 - 0.034 / T, 4.5, -90, 0.56)],
                   joints=[((0.04, 5.0), (0.96, 5.0))],
                   curtains=[(1.0 - 0.028 / T, 5.5, -90, 0.54)])

    # Center pass divider counter (7,2..5)= with GENEROUS ROUNDED PILL ENDS (r=0.46)!
    walnut_counter(s, [(7.0, 2.0, 0.42), (8.0, 2.0, 0.42), (8.0, 6.0, 0.42), (7.0, 6.0, 0.42)],
                   doors_spec=[(7.0 + 0.034 / T, 2.5, 90, 0.56), (7.0 + 0.034 / T, 4.5, 90, 0.56),
                               (8.0 - 0.034 / T, 3.5, -90, 0.56), (8.0 - 0.034 / T, 5.5, -90, 0.56)],
                   joints=[((7.04, z), (7.96, z)) for z in (3, 4, 5)],
                   curtains=[(7.0 + 0.028 / T, 3.5, 90, 0.54), (7.0 + 0.028 / T, 5.5, 90, 0.54),
                             (8.0 - 0.028 / T, 2.5, -90, 0.54), (8.0 - 0.028 / T, 4.5, -90, 0.54)])

    # Kitchen back row: (8,0)1 (9,0)C (10,0)= (11,0)C — varied doors, drawers & curtain!
    walnut_counter(s, [(8.0, 0.0, 0.0), (12.0, 0.0, 0.0), (12.0, 1.0, 0.14), (8.0, 1.0, 0.14)],
                   joints=[((x, 0.04), (x, 0.96)) for x in (9, 10, 11)],
                   curtains=[(10.5, 1.0 - 0.028 / T, 0, 0.56)])
    _, fy_k = s.xy(0.0, 1.0 - 0.034 / T)
    fy_k -= 0.012
    for cx, kind in ((8.5, 'doorL'), (9.5, 'drawers3'), (11.5, 'doorR')):
        dx = float(s.xy(cx, 0)[0])
        if kind in ('doorL', 'doorR'):
            fl = 1 if kind == 'doorL' else -1
            s.solid += bx3('woodDark', 0.58, 0.020, 0.34, dx, fy_k, 0.28, mix=0.14)
            s.solid += bx3('cabDoor', 0.52, 0.024, 0.28, dx, fy_k - 0.006, 0.28, mix=0.05)
            s.solid.append(knob_dot('gold', dx + fl * 0.18, fy_k - 0.020, 0.28, r=0.015, normal=(0, -1, 0)))
        else:
            for rz in (0.16, 0.275, 0.39):
                s.solid += bx3('woodDark', 0.58, 0.020, 0.098, dx, fy_k, rz, mix=0.15)
                s.solid += bx3('cabDoor', 0.53, 0.024, 0.080, dx, fy_k - 0.006, rz, mix=0.06)
                s.solid += bx3('gold', 0.090, 0.020, 0.018, dx, fy_k - 0.022, rz, mix=0.08)

    # Kitchen right row (12,1..6) & front row (7..11,7)
    walnut_counter(s, [(12.0, 1.0, 0.12), (13.0, 1.0, 0.0), (13.0, 7.0, 0.0), (12.0, 7.0, 0.12)],
                   doors_spec=[(12.0 + 0.034 / T, z + 0.5, 90, 0.56) for z in (1, 2, 3)],
                   joints=[((12.04, z), (12.96, z)) for z in range(2, 7)], slats_sides=True)
    walnut_counter(s, [(7.0, 7.0, 0.14), (9.0, 7.0, 0.14), (9.0, 8.0, 0.0), (7.0, 8.0, 0.0)],
                   joints=[((8.0, 7.04), (8.0, 7.96))], slats_sides=True)
    walnut_counter(s, [(10.0, 7.0, 0.14), (12.0, 7.0, 0.14), (12.0, 8.0, 0.0), (10.0, 8.0, 0.0)],
                   joints=[((11.0, 7.04), (11.0, 7.96))], slats_sides=True)

    # Small corner `#` accents inside: (12,0)# water jar, (12,7)# gas bottle strapped, single plant near window!
    s.step([(12.0, 0.0, 0), (13.0, 0.0, 0), (13.0, 1.0, 0), (12.0, 1.0, 0)], 0.08, 'woodDark', 'kick')
    s.put(S.water_jar(0.18, 0.34, 'pot'), 12.48, 0.48, 0.08, 0)
    s.step([(12.0, 7.0, 0), (13.0, 7.0, 0), (13.0, 8.0, 0), (12.0, 8.0, 0)], 0.08, 'woodDark', 'kick')
    gx, gy = s.xy(12.46, 7.46)
    s.put(S.gas_bottle('wain', 0.40, 0.11), 12.46, 7.46, 0.08, 0)
    s.solid += move([S.ring2('iron', (0, 0), 0.120, 0.015, 0.28, n=24, mix=0.18)], t=(gx, gy, 0.0))
    s.solid += bx3('iron', 0.032, 0.26, 0.024, gx, gy + 0.20, 0.28, mix=0.18)
    s.put(S.pot_plant('leafy', 1.15, 3, 'pot'), 0.48, 6.18, 0.0, 0)

    # 6. REAL OLD-STREET EXTERIOR (紅磚牆 + 花窗 + 屋瓦 + 花台 + 石板路 + 老街燈 — ZERO empty plane!)
    # Left old-street red-brick houses with 花窗 & clay-tile eaves flanking left wall!
    s.out += move(brick_house_with_breeze_window(3.4, 1.24), Rz_left_in, (bx(-2.85), zy(1.85), 0.0))
    s.out += move(brick_house_with_breeze_window(2.8, 1.16), Rz_left_in, (bx(-2.85), zy(6.25), 0.0))
    # Rear neighbor red-brick courtyard wall behind door
    s.out += move(brick_house_with_breeze_window(3.8, 1.18), t=(bx(0.55), by + 0.72, 0.0))
    s.out += move(brick_house_with_breeze_window(4.2, 1.18), t=(bx(14.55), by + 0.72, 0.0))
    # Right old-street red-brick houses with 花窗 & clay-tile eaves flanking right wall!
    s.out += move(brick_house_with_breeze_window(3.6, 1.22), Rz_right_in, (bx(15.65), zy(2.20), 0.0))
    s.out += move(brick_house_with_breeze_window(3.0, 1.16), Rz_right_in, (bx(15.65), zy(6.45), 0.0))
    # Old-street cast-iron lamp posts & cozy stone flower planter along front sidewalk!
    for lx_p, lz_p in ((-1.10, 5.20), (14.05, 5.20)):
        s.put([post('iron', (0, 0, 0), (0, 0, 1.15), 0.032, 0.022, 12, k=2, mix=0.20),
               post('iron', (0, 0, 0), (0, 0, 0.14), 0.085, 0.055, 12, k=2, mix=0.22),
               S.blob('bulb', (0, 0, 1.20), (0.075, 0.075, 0.090), 12, 8, low=-0.95, mix=0.0)], lx_p, lz_p, 0.0, 0, to='out')
    # Front stone flower planter box & low wooden bench along old-street curb
    s.out += move(bx3('road', 2.2, 0.34, 0.24, 0, 0, 0.12, mix=0.08) + bx3('mortar', 2.26, 0.38, 0.04, 0, 0, 0.25, mix=0.06), t=(bx(4.45), fy_front - 0.56, 0.0))
    for k_f, fx in enumerate(np.linspace(-0.85, 0.85, 5)):
        for a_l in np.linspace(0, math.tau, 5, endpoint=False):
            s.out.append(post('leaf' if k_f % 2 == 0 else 'leafB', (bx(4.45) + float(fx), fy_front - 0.56, 0.25),
                              (bx(4.45) + float(fx) + math.cos(a_l + k_f) * 0.12, fy_front - 0.56 + math.sin(a_l + k_f) * 0.09, 0.35), 0.024, 0.046, 6, k=2))
    # Subtle soft shade strips along interior walls
    s.shade.append(K.shade(np.array([(bx(0.0), by - 0.02), (bx(13.0), by - 0.02)]), np.array([(0, -1), (0, -1)]), 0.24, 0.0024))
    s.shade.append(K.shade(np.array([(lx + 0.02, zy(6.48)), (lx + 0.02, zy(0.0))]), np.array([(1, 0), (1, 0)]), 0.22, 0.0024))
    s.shade.append(K.shade(np.array([(rx - 0.02, zy(0.0)), (rx - 0.02, zy(8.0))]), np.array([(-1, 0), (-1, 0)]), 0.20, 0.0024))

    s.floor = []
    return s


# ------------------------------------------------------------------ standalone fine-only builder & QA
def build_1_3():
    LIGHT[0] = False
    s = shop_1_3()
    g = 19.0
    plane = P_('roadDeep', [(-g, -g, -.020), (g, -g, -.020), (g, g, -.020), (-g, g, -.020)], [(0, 1, 2), (0, 2, 3)], np.tile(V(0, 0, 1), (4, 1)))
    block = [p for p in s.solid + s.out if p.slot not in ('line', 'foam', 'water', 'shine')]
    bake_ao(block + [plane], s.solid + s.out, Q(80, 128), .40)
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
    info = dict(venue=s.venue, map=s.rows, places=s.places, palette=s.palette, hall=s.hall,
                cells=[s.W, s.H], floor=s.floor, door=s.door, waist=s.waist, tris=n)
    write_glb(os.path.join(out_dir, '1-3.glb'), parts)
    print('1-3 fine', n, sum(n.values()), flush=True)
    meta = dict(slots=SH.SLOTS, palette=SH.PAL, blend=SH.BLEND, gloss=SH.GLOSS,
                venues={VENUE: SH.VENUES.get(VENUE, {})}, shops={'1-3': info})
    with open(os.path.join(out_dir, '1-3.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(out_dir):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, '1-3.json')))['shops']['1-3']
    W_, H_ = meta['cells']
    qa_info = dict(map=meta['map'], waist=meta['waist'], door=meta['door'],
                   zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=False))
    line, bad = qa_shops.check((os.path.join(out_dir, '1-3.glb'), '1-3', qa_info, False))
    print(line, flush=True)
    print('QA', 'OK' if not bad else f'{bad} PROBLEMS', flush=True)
    return bad


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '1-3')
    build_standalone(out)
    if os.environ.get('QA'):
        sys.exit(1 if run_qa(out) else 0)
