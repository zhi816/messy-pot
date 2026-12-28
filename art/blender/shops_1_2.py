"""1-2 (麵攤開張 / Noodle Stall Opens): covered Taiwanese arcade (騎樓) noodle stall with chamfered
right-rear corner, TWO forest-green square arcade pillars (墨綠方柱) on the right (sightline-verified
0 occlusion for guests at x=9!), crisp white subway tile walls (白磁磚), seamless speckled wash-stone
floor (洗石子地 — NO divider strip, NO border frame, NO trench drain!).

Signature hero props:
  - Full-width wall-mounted hanging drying noodle rack (一整排掛著晾的麵條)
  - Hanging bamboo noodle strainer ladles (竹撈麵杓) on left wall & chamfered right pillar
  - Sculpted 3D green-rimmed noodle bowl & chopsticks tile-mosaic signboard (no text)

Single-screen standalone shop (9x7), FINE version only (no lite version yet).
    python3 art/blender/shops_1_2.py [outDir]     # FINE_ONLY=1 QA=1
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

# Verbatim copy of origin/mac/browser-test:docs/levels/data/1-2.json grid (never alter!)
MAP_12 = [
    '#1=2=3=T#',
    'D.......=',
    '=...C...P',
    '=...=...P',
    '=...C...=',
    'D.......=',
    '#=SSSS=1#',
]

# Crisp arcade forest-green + white subway tile + speckled wash-stone + pale honed stone tops
# Distinct from 1-1 (raw wood/cream/cement shutter) and 1-5 (mint/mahogany)!
PAL_12 = dict(
    wall='#e3e2da',         # neighbor weathered limestone-cream arcade plaster
    wallDeep='#b8b7ae',
    wain='#32634e',         # deep forest-green arcade pillar / tile dado (墨綠方柱)
    wainB='#427961',
    wainDeep='#204334',
    trim='#f5f4ee',         # crisp white tile edge / clean molding / enamel rim
    trimDeep='#cfd0c8',
    reveal='#e7e8e2',
    cap='#2b5643',          # dark forest-green pillar cap / wall coping
    capDeep='#1b382b',
    tile='#f1f2ec',         # crisp white subway tile (白磁磚)
    tileB='#e3e6df',
    grout='#adb5af',
    brick='#b8b5ab',        # pale neighbor stone block wall
    brickB='#a19d92',
    brickDeep='#7b786e',
    mortar='#d4d2c9',
    kick='#2e3833',         # deep charcoal-green recessed plinth
    cab='#3f725b',          # forest-green painted stall cabinets (matches pillars!)
    cabDeep='#284c3c',
    cabDoor='#50856d',
    top='#dfdacf',          # warm honed stone worktop (slightly richer so it separates from white tile & floor!)
    topDeep='#a8a395',
    knob='#e3b655',         # brushed brass hardware
    wood='#b08253',         # natural bamboo/ash handles, trim & tray racks
    woodDark='#6d4c2e',     # dark oak brackets, chassis rails, strainer base
    woodPale='#e7cca0',     # fresh bamboo poles, noodle drying rods, strainer weave
    cloth='#e9e3d2',        # clean folded linen kitchen towels
    rope='#c5ad7b',         # hemp lashing twine
    metal='#c0c7ca',        # stainless steel trim / neighbor shutter
    metalDark='#7b8589',    # dark steel tracks / exhaust
    iron='#404543',         # wrought-iron hooks, brackets, manhole
    lamp='#2e5e48',         # emerald enameled pendant shades
    lampDeep='#1c3e2e',
    bulb='#fff1c8',         # warm arcade bare bulbs
    pave='#beb9af',         # seamless speckled wash-stone base (洗石子地 — darker than tile/counter!)
    paveB='#aba69c',        # gentle aggregate mottling drift
    paveDeep='#716e66',     # dark wash-stone mineral pebbles
    road='#b5b0a6',         # seamless outer arcade stone (no hard zone border!)
    roadDeep='#8f8c83',
    line='#dbd7ce',
    pot='#a86646',          # warm stoneware jar accent
    potDeep='#73422b',
    red='#cc4e3b',          # subtle accent crate / chili / tomato emblem
    gold='#e8b853',         # brass bands, ferrules, rivets
    crisp='#c78b46',        # warm bamboo ring / soy amber
    foam='#f8f5ee',         # steam curl
    slate='#48514e',        # dark charcoal wash-stone chips / meter
    water='#608ea3',        # dusty blue-grey moped / plastic crate
    waterDeep='#3f6475',
    leaf='#6e9660',         # potted foliage & scallion emblem
    leafDark='#46683d',
    leafB='#8db07c',
    petalA='#ebc6a0',
    petalB='#f6e7c3',       # fresh wheat noodles (掛晾麵條)
    petalC='#d28062',
    grass='#829972',
    grassDeep='#5e7450',
    chalk='#f4f2ea',
    ember='#dc5c3c',
    glass='#d2e6e7',
    glassDeep='#aac8cd',
    shine='#ffffff',
)


# ------------------------------------------------------------------ subway tile walls & speckled wash-stone floor
def subway_tile_wall(x0, x1, y_face, z0, z1, normal=(0, -1, 0), tw=0.22, th=0.11):
    """crisp staggered white subway ceramic tiles facing `normal` with dark grout backing"""
    out = []
    nx, ny, nz = normal
    L = abs(x1 - x0)
    H = z1 - z0
    rows = max(int(round(H / th)), 1)
    rh = H / rows
    cols = max(int(round(L / tw)), 1)
    cw = L / cols
    gap = 0.0045
    # Grout backing slab flush behind tiles
    out.append(S.quad('grout', [(x0, y_face, z0), (x1, y_face, z0), (x1, y_face, z1), (x0, y_face, z1)], normal, 0.25))
    off = 0.006 * ny
    for r in range(rows):
        za, zb = z0 + r * rh + gap * 0.5, z0 + (r + 1) * rh - gap * 0.5
        shift = (cw * 0.5) if (r % 2) else 0.0
        for c in range(-1, cols + 1):
            xa = max(x0 + gap * 0.5, x0 + c * cw + shift + gap * 0.5)
            xb = min(x1 - gap * 0.5, x0 + (c + 1) * cw + shift - gap * 0.5)
            if xb - xa < 0.025:
                continue
            sl = 'tile' if ((r * 3 + c) % 4 != 0) else 'tileB'
            tone = 0.02 + 0.06 * ((r * 5 + c * 7) % 5) * 0.25
            yf = y_face + off
            pts = [(xa, yf, za), (xb, yf, za), (xb, yf, zb), (xa, yf, zb)]
            if ny > 0:
                pts = pts[::-1]
            out.append(S.quad(sl, pts, normal, tone))
    return out


def subway_tile_wall_side(x_face, y0, y1, z0, z1, normal=(1, 0, 0), tw=0.22, th=0.11):
    """crisp staggered white subway tiles on X-facing side walls"""
    out = []
    nx = normal[0]
    L = abs(y1 - y0)
    H = z1 - z0
    rows = max(int(round(H / th)), 1)
    rh = H / rows
    cols = max(int(round(L / tw)), 1)
    cw = L / cols
    gap = 0.0045
    pts_g = [(x_face, y0, z0), (x_face, y1, z0), (x_face, y1, z1), (x_face, y0, z1)]
    if nx < 0:
        pts_g = pts_g[::-1]
    out.append(S.quad('grout', pts_g, normal, 0.25))
    xf = x_face + 0.006 * nx
    for r in range(rows):
        za, zb = z0 + r * rh + gap * 0.5, z0 + (r + 1) * rh - gap * 0.5
        shift = (cw * 0.5) if (r % 2) else 0.0
        for c in range(-1, cols + 1):
            ya = max(y0 + gap * 0.5, y0 + c * cw + shift + gap * 0.5)
            yb = min(y1 - gap * 0.5, y0 + (c + 1) * cw + shift - gap * 0.5)
            if yb - ya < 0.025:
                continue
            sl = 'tile' if ((r * 3 + c) % 4 != 0) else 'tileB'
            tone = 0.02 + 0.06 * ((r * 5 + c * 7) % 5) * 0.25
            pts = [(xf, ya, za), (xf, yb, za), (xf, yb, zb), (xf, ya, zb)]
            if nx < 0:
                pts = pts[::-1]
            out.append(S.quad(sl, pts, normal, tone))
    return out


def subway_tile_wall_angled(p0, p1, z0, z1, tw=0.22, th=0.11):
    """crisp white subway tile panel along arbitrary horizontal segment p0->p1 (for chamfered right-rear corner!)"""
    out = []
    a, b = np.array(p0, float), np.array(p1, float)
    d = b - a
    L = float(np.linalg.norm(d))
    t = d / L
    # Facing inward-front toward stall interior
    n2 = np.array([t[1], -t[0]])
    if n2[1] > 0:
        n2 = -n2
    normal = (float(n2[0]), float(n2[1]), 0.0)
    out.append(S.quad('grout', [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], normal, 0.25))
    rows = max(int(round((z1 - z0) / th)), 1)
    rh = (z1 - z0) / rows
    cols = max(int(round(L / tw)), 1)
    cw = L / cols
    gap = 0.0045
    off = n2 * 0.006
    for r in range(rows):
        za, zb = z0 + r * rh + gap * 0.5, z0 + (r + 1) * rh - gap * 0.5
        shift = (cw * 0.5) if (r % 2) else 0.0
        for c in range(-1, cols + 1):
            u0 = max(gap * 0.5, c * cw + shift + gap * 0.5)
            u1 = min(L - gap * 0.5, (c + 1) * cw + shift - gap * 0.5)
            if u1 - u0 < 0.025:
                continue
            q0, q1 = a + t * u0 + off, a + t * u1 + off
            sl = 'tile' if ((r * 3 + c) % 4 != 0) else 'tileB'
            tone = 0.02 + 0.06 * ((r * 5 + c * 7) % 5) * 0.25
            out.append(S.quad(sl, [(q0[0], q0[1], za), (q1[0], q1[1], za), (q1[0], q1[1], zb), (q0[0], q0[1], zb)], normal, tone))
    return out


def wash_stone_floor(s):
    """seamless speckled Taiwanese wash-stone floor (洗石子地) spanning entire arcade & street —
    ZERO divider strips, ZERO region borders, ZERO floor_edge/corner, ZERO trench drain!"""
    nx, ny = 42, 28
    xs = np.linspace(-7.0, 16.5, nx + 1)
    zs = np.linspace(-4.5, 10.5, ny + 1)
    verts, norms, mixes = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, z = xs[i], zs[j]
            wx, wy = s.xy(x, z)
            m = (0.14
                 + 0.08 * math.sin(x * 0.65 + z * 0.42)
                 + 0.06 * math.cos(x * 1.35 - z * 0.95)
                 + 0.04 * math.sin(x * 2.40 + z * 2.10))
            dist_in = max(abs(x - 4.5) - 4.2, abs(z - 3.5) - 3.2, 0.0)
            m = float(np.clip(m + 0.04 * min(dist_in, 2.0), 0.0, 0.56))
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

    # Scatter dense FINE organic stone pebble chips (authentic 洗石子地, NOT sparse big polka-dots!)
    rng = np.random.default_rng(102)
    pebble_slots = ('paveDeep', 'slate', 'trimDeep', 'mortar', 'paveB')
    for _ in range(950):
        px = float(rng.uniform(-4.8, 13.8))
        pz = float(rng.uniform(0.10, 8.6))
        wx, wy = s.xy(px, pz)
        r = float(rng.uniform(0.008, 0.017))
        sl = pebble_slots[int(rng.integers(0, len(pebble_slots)))]
        ang0 = float(rng.uniform(0, math.tau))
        n = 5
        pts = [(wx + math.cos(ang0 + k * math.tau / n) * r, wy + math.sin(ang0 + k * math.tau / n) * r * float(rng.uniform(0.75, 1.15)), -0.0005) for k in range(n)]
        s.out.append(P_(sl, pts, [(0, 1, 2), (0, 2, 3), (0, 3, 4)], [V(0, 0, 1)] * n, float(rng.uniform(0.04, 0.24))))


# ------------------------------------------------------------------ forest-green square arcade pillar (墨綠方柱)
def green_arcade_pillar(w=0.34, h=HIGH, with_plaque=False):
    """3-layer forest-green tiled square arcade pillar standing on z=0:
    1. Stone plinth base with chamfered bevel skirt
    2. Forest-green recessed vertical flute panels + pale mortar grout border
    3. Molded dark-green capital crown + optional small brass diamond medallion"""
    out = []
    # Stone plinth base (layer 2)
    out += fbox('mortar', w + 0.06, w + 0.06, 0.14, 0, 0, 0.07, mix=0.14)
    out += fbox('trimDeep', w + 0.04, w + 0.04, 0.036, 0, 0, 0.158, mix=0.10)
    # Main forest-green tiled shaft (layer 1)
    sh0, sh1 = 0.176, h - 0.16
    out += fbox('wain', w, w, sh1 - sh0, 0, 0, (sh0 + sh1) * 0.5, mix=0.06)
    # Horizontal tile seam lines & subtle recessed vertical fluted corner strips (layer 2 + 3)
    for rz in np.linspace(sh0 + 0.20, sh1 - 0.18, 5):
        out += fbox('wainDeep', w + 0.012, w + 0.012, 0.016, 0, 0, float(rz), mix=0.20)
    for sx in (-1, 1):
        for sy in (-1, 1):
            out += fbox('cap', 0.036, 0.036, sh1 - sh0, sx * (w * 0.5 - 0.008), sy * (w * 0.5 - 0.008), (sh0 + sh1) * 0.5, mix=0.14)
    # Small brass corner rivets & diamond accent tile
    for rz in (0.46, 0.88):
        out += fbox('trim', w * 0.36, 0.014, 0.022, 0, -w * 0.5 - 0.004, rz, mix=0.06)
    if with_plaque:
        out += fbox('trim', 0.12, 0.016, 0.16, 0, -w * 0.5 - 0.006, 0.80, mix=0.02)
        out += fbox('gold', 0.08, 0.020, 0.10, 0, -w * 0.5 - 0.008, 0.80, mix=0.06)
    # Molded capital crown
    out += fbox('cap', w + 0.05, w + 0.05, 0.08, 0, 0, h - 0.12, mix=0.12)
    out += fbox('trim', w + 0.08, w + 0.08, 0.044, 0, 0, h - 0.058, mix=0.06)
    out += fbox('capDeep', w + 0.11, w + 0.11, 0.038, 0, 0, h - 0.019, mix=0.16)
    return out


# ------------------------------------------------------------------ hero prop 1: hanging drying noodles rack (一整排掛著晾的麵條)
def hanging_noodle_rack(w=2.40, rows=2, seed=12):
    """flat wall-mounted wooden drying rack facing -Y (wall at y=0, mounted around z=0):
    twin tiered bamboo poles with turned node rings, carved dark-wood scroll brackets, brass hooks,
    and 20 thick rounded draped cream wheat-noodle hanks hanging in gentle organic U-loops!"""
    rng = np.random.default_rng(seed)
    out = []
    # Top/bottom carved wooden mounting arms projecting toward -Y
    for bx_ in (-w * 0.46, 0.0, w * 0.46):
        out += fbox('woodDark', 0.052, 0.026, 0.52, bx_, -0.013, 0.06, mix=0.14)
        for rz in (-0.12, 0.24):
            out.append(smooth_rivet('gold', bx_, -0.028, rz, r=0.009, normal=(0, -1, 0)))
        out += fbox('wood', 0.044, 0.13, 0.046, bx_, -0.065, 0.24, mix=0.08)
        out.append(post('woodDark', (bx_, -0.02, 0.12), (bx_, -0.11, 0.23), 0.016, 0.016, 8, k=2, mix=0.16))
        if rows > 1:
            out += fbox('wood', 0.040, 0.09, 0.042, bx_, -0.045, 0.03, mix=0.10)
    # Tier 1 (upper forward) and Tier 2 (lower slightly recessed) bamboo poles + draped noodle hanks
    tiers = [(0.245, -0.115, 18, 0.29, 0.36)] if rows == 1 else [(0.26, -0.125, 16, 0.24, 0.31), (0.04, -0.075, 14, 0.26, 0.34)]
    for rz, ry, n_hanks, l_min, l_max in tiers:
        out.append(post('woodPale', (-w * 0.51, ry, rz), (w * 0.51, ry, rz), 0.017, 0.017, 14, k=2, mix=0.06))
        # Bamboo node rings & turned dark end caps
        for nx_ in np.linspace(-w * 0.42, w * 0.42, 6):
            out.append(post('wood', (float(nx_) - 0.009, ry, rz), (float(nx_) + 0.009, ry, rz), 0.021, 0.021, 12, k=2, mix=0.12))
        for ex in (-w * 0.515, w * 0.515):
            out.append(post('woodDark', (ex - 0.012, ry, rz), (ex + 0.012, ry, rz), 0.022, 0.022, 12, k=2, mix=0.16))
        # Thick rounded draped cream wheat-noodle hanks curving smoothly over the bamboo rod!
        xs = np.linspace(-w * 0.44, w * 0.44, n_hanks)
        for i, x in enumerate(xs):
            # Skip right over center/end wood brackets
            if any(abs(x - b) < 0.065 for b in (-w * 0.46, 0.0, w * 0.46)):
                continue
            L = float(rng.uniform(l_min, l_max))
            sway = float(rng.uniform(-0.018, 0.018))
            rad = float(rng.uniform(0.019, 0.025))
            pts = [
                (x, ry + 0.024, rz - L * 0.85),
                (x, ry + 0.026, rz - 0.02),
                (x, ry + 0.008, rz + 0.024),
                (x, ry - 0.022, rz + 0.010),
                (x + sway * 0.4, ry - 0.028, rz - L * 0.35),
                (x + sway, ry - 0.025, rz - L * 0.72),
                (x + sway * 1.15, ry - 0.020, rz - L),
            ]
            rs = [rad * 0.82, rad * 0.90, rad, rad * 0.96, rad * 0.92, rad * 0.86, rad * 0.72]
            sl = 'petalB' if i % 3 != 0 else 'trim'
            out += tapered_tube(sl, pts, rs, sides=8, mix=0.04 + 0.06 * (i % 2), cap_ends=True)
            # Subtle red paper tie-band binding the top loop of every 3rd hank (classic Taiwanese dried noodle bundle!)
            if i % 3 == 1:
                out.append(post('red', (x - 0.004, ry - 0.026, rz - 0.075), (x + 0.004, ry - 0.026, rz - 0.055), rad * 1.12, rad * 1.12, 10, k=2, mix=0.06))
    return out


# ------------------------------------------------------------------ hero prop 2: bamboo noodle strainer ladles (竹撈麵杓)
def bamboo_strainer_ladle(scale=1.0):
    """authentic Taiwanese 切仔麵 bamboo strainer ladle hanging vertically downward from origin (hook at z=0, facing -Y):
    turned tapered bamboo handle, bamboo node rings, brass hanging hook & ferrule,
    double concentric woven bamboo rim rings, flared hemispherical woven mesh cup!"""
    out = []
    # Brass hook loop at top (z=0)
    out += tapered_tube('gold', [(0, 0, 0.022), (0, -0.014, 0.0), (0, 0, -0.018)], [0.005 * scale] * 3, sides=6, mix=0.08)
    # Tapered bamboo handle descending down to z=-0.24
    out.append(post('woodPale', (0, -0.014, -0.012), (0, -0.018, -0.24 * scale), 0.012 * scale, 0.015 * scale, 10, k=2, mix=0.06))
    for nz in (-0.08, -0.15):
        out.append(post('wood', (0, -0.016, nz * scale - 0.006), (0, -0.016, nz * scale + 0.006), 0.016 * scale, 0.016 * scale, 10, k=2, mix=0.14))
    # Brass ferrule collar joining handle solidly to basket rim
    out += fbox('gold', 0.042 * scale, 0.032 * scale, 0.036 * scale, 0, -0.022, -0.245 * scale, mix=0.08)
    # Flared deep woven bamboo mesh basket cup (open side facing -Y so profile & ribs show clearly!)
    r = 0.095 * scale
    cz = -0.345 * scale
    cy = -0.028
    # Outer thick dark-bamboo rim + inner pale rim (facing -Y -> rotated cylinder around Y!)
    rim_pts_o = [(math.cos(a) * r, cy - 0.018 * scale, cz + math.sin(a) * r) for a in np.linspace(0, math.tau, 24, endpoint=False)]
    for i in range(24):
        j = (i + 1) % 24
        out.append(post('woodDark', rim_pts_o[i], rim_pts_o[j], 0.011 * scale, 0.011 * scale, 6, k=2, mix=0.12))
    # Deep closed double-walled woven bamboo cone basket cup (strictly CCW outward normals, zero back-faces!)
    prof = [
        (r * 0.90, 0.0),
        (r * 0.80, 0.026 * scale),
        (r * 0.56, 0.056 * scale),
        (r * 0.26, 0.070 * scale),
        (0.0, 0.074 * scale),
        (0.0, 0.082 * scale),
        (r * 0.30, 0.078 * scale),
        (r * 0.62, 0.062 * scale),
        (r * 0.86, 0.030 * scale),
        (r * 0.96, 0.0),
    ]
    cup = S.lathe('woodPale', prof, 24, (0, 0, 0), mix=lambda v: 0.08 + 0.25 * smoothstep(0.08 * scale, 0.0, v[:, 1]))
    # Rotate cup so opening faces -Y (local +Z -> -Y: rotate +90 deg around X)
    Rx = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    out += move([cup], Rx, (0, cy + 0.008, cz))
    # Crisp dark-bamboo radial weave ribs across basket face (3rd layer of craft detail!)
    for a in np.linspace(0, math.tau, 8, endpoint=False):
        p_out = (math.cos(a) * r * 0.95, cy - 0.010 * scale, cz + math.sin(a) * r * 0.95)
        p_mid = (math.cos(a) * r * 0.50, cy - 0.048 * scale, cz + math.sin(a) * r * 0.50)
        p_ctr = (0.0, cy - 0.060 * scale, cz)
        out.append(post('wood', p_out, p_mid, 0.004 * scale, 0.004 * scale, 6, k=2, mix=0.18))
        out.append(post('wood', p_mid, p_ctr, 0.004 * scale, 0.004 * scale, 6, k=2, mix=0.18))
    return out


def bamboo_strainer_rail(n=4, spacing=0.25):
    """wrought-iron hook rail holding a neat row of hanging bamboo noodle strainer ladles facing -Y"""
    rw = n * spacing + 0.14
    out = fbox('woodDark', rw, 0.028, 0.048, 0, -0.014, 0.0, mix=0.14)
    out.append(post('iron', (-rw * 0.46, -0.036, 0.0), (rw * 0.46, -0.036, 0.0), 0.008, 0.008, 10, k=2, mix=0.18))
    for i in range(n):
        x = (i - (n - 1) / 2) * spacing
        out.append(smooth_rivet('gold', x, -0.036, 0.0, r=0.010, normal=(0, -1, 0)))
        sc = 0.94 + 0.14 * (i % 2)
        out += move(bamboo_strainer_ladle(scale=sc), t=(x, -0.036, -0.008))
    return out


# ------------------------------------------------------------------ hero prop 3: sculpted 3D noodle-bowl signboard (no text!)
def noodle_bowl_signboard():
    """white-and-forest-green tiled ceramic signboard above back wall featuring sculpted 3D noodle bowl,
    golden noodles lifted by tilted bamboo chopsticks, scallion specks & soft steam curl!"""
    out = []
    out += fbox('cap', 1.48, 0.072, 0.36, 0, -0.028, 0.0, mix=0.12)
    out += fbox('trim', 1.38, 0.068, 0.28, 0, -0.040, 0.0, mix=0.03)
    out += fbox('wain', 1.30, 0.060, 0.22, 0, -0.050, 0.0, mix=0.08)
    # Brass corner rivets
    for sx in (-0.61, 0.61):
        for sz in (-0.08, 0.08):
            out.append(smooth_rivet('gold', sx, -0.080, sz, r=0.010, normal=(0, -1, 0)))
    # Center cream medallion (24 sides) + sculpted green-rimmed noodle bowl emblem
    out.append(post('trim', (0, -0.060, 0), (0, -0.086, 0), 0.125, 0.125, 24, k=2, mix=0.02))
    out += fbox('wain', 0.16, 0.024, 0.055, 0, -0.095, -0.032, mix=0.06)
    out += fbox('trim', 0.18, 0.026, 0.018, 0, -0.097, 0.0, mix=0.02)
    out += fbox('woodDark', 0.085, 0.024, 0.018, 0, -0.095, -0.066, mix=0.14)
    # Golden wavy noodle strands peeking over bowl rim + lifted strands & bamboo chopsticks!
    for dx in (-0.045, -0.015, 0.015, 0.045):
        out += fbox('petalB', 0.024, 0.024, 0.042, dx, -0.098, 0.028, mix=0.04)
    out.append(post('woodPale', (0.01, -0.105, 0.040), (0.095, -0.105, 0.102), 0.008, 0.006, 8, k=2))
    out.append(post('woodPale', (0.02, -0.105, 0.024), (0.102, -0.105, 0.082), 0.008, 0.006, 8, k=2))
    for sx in (-0.03, 0.02):
        out.append(post('leaf', (sx, -0.106, 0.02), (sx, -0.114, 0.02), 0.010, 0.010, 8, k=2))
    # Flanking sculpted miniature bamboo strainer & scallion emblem medallions
    for sx in (-0.42, 0.42):
        out.append(post('trim', (sx, -0.060, 0), (sx, -0.084, 0), 0.096, 0.096, 24, k=2, mix=0.02))
        if sx < 0:
            # Tiny sculpted red-accented soup/chili icon
            out.append(S.blob('red', (sx, -0.092, -0.010), (0.046, 0.018, 0.038), 16, 8, low=-0.85, mix=0.04))
            out.append(post('leaf', (sx, -0.094, 0.025), (sx + 0.020, -0.094, 0.046), 0.009, 0.005, 6, k=2))
        else:
            # Tiny sculpted wheat/noodle sheaf emblem
            for dx, ang in ((-0.020, -0.18), (0.0, 0.0), (0.020, 0.18)):
                out.append(post('petalB', (sx + dx, -0.094, -0.048), (sx + dx + ang * 0.06, -0.094, 0.048), 0.010, 0.009, 8, k=2))
            out += fbox('red', 0.072, 0.022, 0.018, sx, -0.096, -0.010, mix=0.06)
    return out


def arcade_pendant_lamp(drop=0.32):
    """classic forest-green enameled Taiwanese arcade pendant saucer lamp hanging from ceiling z=0 downward"""
    out = [
        post('iron', (0, 0, 0.0), (0, 0, -drop), 0.008, 0.008, 8, k=2, mix=0.18),
        post('gold', (0, 0, -drop + 0.02), (0, 0, -drop - 0.02), 0.028, 0.034, 16, k=2, mix=0.08),
        S.lathe('lamp', [
            (0.032, -drop - 0.015), (0.085, -drop - 0.032), (0.145, -drop - 0.075), (0.155, -drop - 0.085),
            (0.135, -drop - 0.090), (0.080, -drop - 0.044), (0.028, -drop - 0.030),
        ], 24, (0, 0, 0), mix=0.08),
        S.blob('bulb', (0, 0, -drop - 0.080), (0.046, 0.046, 0.046), 14, 8, low=-0.95, mix=0.02),
    ]
    return out


def bamboo_tray_stack(n=4, r=0.22):
    """low neat stack of wide woven bamboo noodle-drying colander trays (竹篩 — NOT food, NOT usable counter!)"""
    out = []
    for i in range(n):
        z = i * 0.048
        ox = math.sin(i * 1.4) * 0.012
        out += [
            S.lathe('woodPale', [(0, z + 0.014), (r * 0.92, z + 0.014), (r * 0.95, z + 0.042), (r, z + 0.042), (r * 0.98, z + 0.010), (r * 0.90, z), (0, z)], 24, (ox, 0, 0), mix=0.08 + 0.05 * (i % 2)),
            S.lathe('woodDark', [(r + 0.006, z + 0.044), (r + 0.006, z + 0.028), (r * 0.99, z + 0.028)], 24, (ox, 0, 0), mix=0.16),
        ]
    return out


# ------------------------------------------------------------------ counters, varied cabinets & honed stone tops
def stone_slab_top(s, x0, z0, x1, z1, along='x', n_strips=3, seed=12):
    """subtle honed pale-stone / light-oak top strips (distinct tone variation, keeps (8,2)P/(8,3)P brightest!)"""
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
                tone = float(0.04 + 0.30 * ((i + j) % 3) * 0.5 + rng.uniform(-0.01, 0.06))
                out.append(S.quad('top', [(px0, sy0, TOP + 0.0018), (px1, sy0, TOP + 0.0018), (px1, sy1, TOP + 0.0018), (px0, sy1, TOP + 0.0018)], (0, 0, 1), tone))
                if j > 0:
                    out.append(S.quad('topDeep', [(px0 - gap, sy0, TOP + 0.0010), (px0, sy0, TOP + 0.0010), (px0, sy1, TOP + 0.0010), (px0 - gap, sy1, TOP + 0.0010)], (0, 0, 1), 0.34))
    else:
        step = (xb - xa) / n_strips
        for i in range(n_strips):
            sx0, sx1 = xa + i * step + gap * 0.5, xa + (i + 1) * step - gap * 0.5
            splits = [ya] + sorted([float(rng.uniform(ya + (yb - ya) * 0.25, ya + (yb - ya) * 0.78)) for _ in range(int((yb - ya) > 1.3) + 1)]) + [yb]
            for j in range(len(splits) - 1):
                py0, py1 = splits[j] + gap * 0.5, splits[j + 1] - gap * 0.5
                if py1 - py0 < 0.08:
                    continue
                tone = float(0.04 + 0.30 * ((i + j) % 3) * 0.5 + rng.uniform(-0.01, 0.06))
                out.append(S.quad('top', [(sx0, py0, TOP + 0.0018), (sx1, py0, TOP + 0.0018), (sx1, py1, TOP + 0.0018), (sx0, py1, TOP + 0.0018)], (0, 0, 1), tone))
    return out


def back_cabinet_mix_12(s):
    """varied forest-green cabinet fronts across (1,0)..(6,0):
    single door | 3 drawers | open shelf | single door (flipped) | 2 wide drawers | open shelf"""
    out = []
    _, wy = s.xy(0.0, 1.0 - 0.034 / T)
    fy = wy - 0.012
    for cx, flip in ((1.5, 1), (4.5, -1)):
        dx = float(s.xy(cx, 0)[0])
        out += fbox('cabDeep', 0.58, 0.020, 0.34, dx, fy, 0.28, mix=0.14)
        out += fbox('cabDoor', 0.52, 0.024, 0.28, dx, fy - 0.006, 0.28, mix=0.05)
        out.append(smooth_rivet('gold', dx + flip * 0.18, fy - 0.020, 0.28, r=0.015, normal=(0, -1, 0)))
        for rz in (0.20, 0.36):
            out.append(post('gold', (dx - flip * 0.22, fy - 0.020, rz - 0.016), (dx - flip * 0.22, fy - 0.020, rz + 0.016), 0.007, 0.007, 8, k=2, mix=0.10))
    dx = float(s.xy(2.5, 0)[0])
    for rz, h_d in ((0.16, 0.088), (0.275, 0.088), (0.39, 0.088)):
        out += fbox('cabDeep', 0.58, 0.020, h_d + 0.012, dx, fy, rz, mix=0.15)
        out += fbox('cabDoor', 0.53, 0.024, h_d - 0.008, dx, fy - 0.006, rz, mix=0.04 + 0.05 * ((int(rz * 10)) % 2))
        out += fbox('gold', 0.092, 0.020, 0.020, dx, fy - 0.022, rz, mix=0.08)
    dx = float(s.xy(5.5, 0)[0])
    for rz, h_d in ((0.195, 0.135), (0.365, 0.135)):
        out += fbox('cabDeep', 0.58, 0.020, h_d + 0.012, dx, fy, rz, mix=0.15)
        out += fbox('cabDoor', 0.53, 0.024, h_d - 0.008, dx, fy - 0.006, rz, mix=0.06)
        for sx in (-0.12, 0.12):
            out += fbox('gold', 0.068, 0.020, 0.018, dx + sx, fy - 0.022, rz, mix=0.08)
    for cx, mode in ((3.5, 0), (6.5, 1)):
        dx = float(s.xy(cx, 0)[0])
        out += fbox('kick', 0.58, 0.016, 0.34, dx, fy + 0.002, 0.28, mix=0.35)
        out += fbox('wood', 0.58, 0.044, 0.028, dx, fy - 0.012, 0.26, mix=0.08)
        out += fbox('woodDark', 0.58, 0.044, 0.028, dx, fy - 0.012, 0.115, mix=0.14)
        for sx in (-0.28, 0.28):
            out += fbox('cabDeep', 0.028, 0.044, 0.34, dx + sx, fy - 0.012, 0.28, mix=0.14)
        if mode == 0:
            out += fbox('trim', 0.18, 0.036, 0.052, dx - 0.11, fy - 0.012, 0.30, mix=0.06)
            out += fbox('cloth', 0.17, 0.036, 0.048, dx - 0.11, fy - 0.012, 0.348, mix=0.08)
            out += fbox('metal', 0.10, 0.036, 0.11, dx + 0.14, fy - 0.012, 0.33, mix=0.12)
            out += fbox('woodPale', 0.34, 0.036, 0.068, dx - 0.04, fy - 0.012, 0.165, mix=0.08)
        else:
            out += fbox('cloth', 0.20, 0.036, 0.056, dx + 0.08, fy - 0.012, 0.302, mix=0.08)
            out += fbox('woodPale', 0.14, 0.036, 0.092, dx - 0.14, fy - 0.012, 0.32, mix=0.08)
            out += fbox('trim', 0.22, 0.036, 0.062, dx - 0.06, fy - 0.012, 0.16, mix=0.06)
            out += fbox('iron', 0.09, 0.036, 0.088, dx + 0.15, fy - 0.012, 0.175, mix=0.16)
    return out


def arcade_counter_block(s, pts, doors_spec=(), joints=(), slats_sides=False):
    """forest-green framed arcade counter with thick honed stone top, brass rivets & dark kick rail"""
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
    s.solid.append(solid('cabDeep', lambda i=0.: O(0.022 + i), [(0.016, 0.06, 0, -1), (0, 0.06, 1, 0), (0, 0.125, 1, 0), (0.016, 0.125, 0, 1)], 0.16))
    s.solid.append(solid('wood', lambda i=0.: O(0.026 + i), [(0.014, TOP - 0.062, 0, -1), (0, TOP - 0.062, 1, 0), (0, TOP - 0.038, 1, 0), (0.014, TOP - 0.038, 0, 1)], 0.10))
    pm, mm = O(0.070)
    s.shade.append(K.shade(np.vstack([pm, pm[:1]]), np.vstack([mm, mm[:1]]), 0.18, 0.0024))
    return O


# ------------------------------------------------------------------ main 1-2 shop builder
def shop_1_2():
    # Chamfered right-rear corner at (8,0)#!
    pts = [(-.02, -.02, 0), (7.86, -.02, 0), (9.02, 1.08, 0), (9.02, 7.02, 0), (-.02, 7.02, 0)]
    s = Shop(
        '1-2',
        VENUE,
        MAP_12,
        pts,
        lambda x, z: np.full(np.shape(z), HIGH),
        None,                                   # guests stand outside on the right (x=9)
        dict(plates=[[0, 1], [0, 5]]),          # clean plate racks on left wall; no wash
        PAL_12,
    )

    # 1. SEAMLESS SPECKLED WASH-STONE FLOOR (洗石子地 — zero divider strips, zero border frames!)
    wash_stone_floor(s)

    # Helper coords
    bx = lambda c: float(s.xy(c, 0)[0])
    by = float(s.xy(0, 0)[1]) + 0.04
    lx = float(s.xy(0, 0)[0]) - 0.04
    zy = lambda r: float(s.xy(0, r)[1])

    # 2. BACK WHITE SUBWAY TILE WALL + CHAMFERED RIGHT-REAR CORNER + NEIGHBOR ARCADE WALLS
    # Main back structural wall behind stall (0..7.86) + left neighbor storefront (-6.8..0)
    s.solid += move(fbox('wall', (7.86 - (-6.8)) * T, 0.30, HIGH, 0, 0.15, HIGH / 2, mix=0.10), t=(bx((-6.8 + 7.86) * 0.5), by, 0.0))
    s.solid += move(fbox('cap', (7.86 - (-6.8)) * T + 0.04, 0.36, 0.07, 0, 0.15, HIGH + 0.035, mix=0.14), t=(bx((-6.8 + 7.86) * 0.5), by, 0.0))
    # Crisp white subway tiles across stall back wall (0.0..7.86), forest-green top band!
    s.solid += subway_tile_wall(bx(0.0), bx(7.86), by - 0.010, 0.0, 1.38, normal=(0, -1, 0))
    s.solid += move(fbox('wain', 7.88 * T, 0.056, 0.068, 0, -0.022, 1.40, mix=0.10), t=(bx(3.93), by, 0.0))
    # Upper plaster above green stripe band
    s.solid += move(fbox('trim', 7.88 * T, 0.042, HIGH - 1.43, 0, -0.015, (1.43 + HIGH) * 0.5, mix=0.06), t=(bx(3.93), by, 0.0))

    # Chamfered right-rear corner wall segment (7.86, 0.0) -> (8.82, 0.78) — keeps (9,0) guest visible!
    p_c0 = (bx(7.86), by)
    p_c1 = (float(s.xy(8.82, 0)[0]), zy(0.78))
    d_c = np.array(p_c1) - np.array(p_c0)
    ang_c = math.degrees(math.atan2(d_c[1], d_c[0]))
    mid_c = (np.array(p_c0) + np.array(p_c1)) * 0.5
    L_c = float(np.linalg.norm(d_c))
    Rm_c = np.array([[math.cos(math.radians(ang_c)), -math.sin(math.radians(ang_c)), 0],
                     [math.sin(math.radians(ang_c)), math.cos(math.radians(ang_c)), 0],
                     [0, 0, 1]])
    s.solid += move(fbox('wall', L_c + 0.14, 0.28, HIGH, 0, 0.14, HIGH / 2, mix=0.10), Rm_c, (mid_c[0], mid_c[1], 0.0))
    s.solid += move(fbox('cap', L_c + 0.18, 0.34, 0.07, 0, 0.14, HIGH + 0.035, mix=0.14), Rm_c, (mid_c[0], mid_c[1], 0.0))
    s.solid += subway_tile_wall_angled(p_c0, p_c1, 0.0, 1.38)
    s.solid += move(fbox('wain', L_c + 0.04, 0.056, 0.068, 0, -0.022, 1.40, mix=0.10), Rm_c, (mid_c[0], mid_c[1], 0.0))

    # Left enclosure white subway tile wall cut down to h=1.08m, slim 0.16m thickness!
    LH = 1.08
    s.solid += move(fbox('wall', 0.16, 7.04 * T, LH, -0.08, 0, LH / 2, mix=0.10), t=(lx, zy(3.5), 0.0))
    s.solid += move(fbox('cap', 0.21, 7.08 * T, 0.055, -0.08, 0, LH + 0.028, mix=0.14), t=(lx, zy(3.5), 0.0))
    s.solid += subway_tile_wall_side(lx + 0.012, zy(7.0), zy(0.0), 0.0, LH - 0.06, normal=(1, 0, 0))
    s.solid += move(fbox('wain', 0.052, 7.02 * T, 0.06, 0.020, 0, LH - 0.03, mix=0.10), t=(lx, zy(3.5), 0.0))

    # Far-right background continuation wall FLUSH with back wall y=by (no floating aircon brackets!)
    s.out += move(fbox('wall', 9.0 * T, 0.30, HIGH, 0, 0.15, HIGH / 2, mix=0.10), t=(bx(13.0), by, 0.0))
    s.out += move(fbox('cap', 9.0 * T + 0.04, 0.36, 0.07, 0, 0.15, HIGH + 0.035, mix=0.14), t=(bx(13.0), by, 0.0))
    s.out += move(fbox('wain', 9.0 * T, 0.06, 0.44, 0, -0.02, 0.22, mix=0.14), t=(bx(13.0), by, 0.0))
    # Left neighbor storefront closed rolling shutter (matches Taiwanese covered arcade!)
    s.out += move(fbox('metalDark', 3.4 * T, 0.04, 1.50, 0, -0.01, 0.75, mix=0.22), t=(bx(-2.65), by, 0.0))
    for i in range(13):
        sz0 = 0.08 + i * 0.108
        s.out.append(S.quad('metal', [(bx(-4.30), by - 0.032, sz0), (bx(-1.00), by - 0.032, sz0), (bx(-1.00), by - 0.032, sz0 + 0.090), (bx(-4.30), by - 0.032, sz0 + 0.090)], (0, -1, 0), 0.06 + 0.10 * (i % 2)))
    s.out += move(fbox('cap', 3.45 * T, 0.16, 0.22, 0, -0.04, 1.58, mix=0.14), t=(bx(-2.65), by, 0.0))
    # Electric meter + glass pane (keeps shop_1-2_glass non-empty!)
    s.solid += move(S.meter(), t=(bx(-0.18), by - 0.055, 0.72))
    s.glass.append(S.quad('glass', [(bx(-0.18) - 0.04, by - 0.120, 0.70), (bx(-0.18) + 0.04, by - 0.120, 0.70), (bx(-0.18) + 0.04, by - 0.120, 0.78), (bx(-0.18) - 0.04, by - 0.120, 0.78)], (0, -1, 0), 0.1))
    # Soft ambient ground shade strip along back wall & left wall
    s.shade.append(K.shade(np.array([(bx(-6.8), by - 0.02), (bx(7.86), by - 0.02)]), np.array([(0, -1), (0, -1)]), 0.22, 0.0024))
    s.shade.append(K.shade(np.array([(lx + 0.02, zy(7.0)), (lx + 0.02, zy(0.0))]), np.array([(1, 0), (1, 0)]), 0.20, 0.0024))

    # 3. TWO FOREST-GREEN SQUARE ARCADE PILLARS (墨綠方柱) ON RIGHT — cut cleanly for minimal occlusion!
    s.put(green_arcade_pillar(0.30, 1.24, with_plaque=True), 8.02, 0.36, 0.0, 0)
    s.put(green_arcade_pillar(0.32, 0.96, with_plaque=True), 8.46, 6.72, 0.0, 0)
    # Short high arcade eaves overhang along back wall ONLY
    s.solid += move(fbox('wain', 8.0 * T, 0.30, 0.07, 0, -0.15, 1.36, mix=0.10), t=(bx(3.92), by, 0.0))
    s.solid += move(fbox('trim', 8.04 * T, 0.32, 0.036, 0, -0.16, 1.315, mix=0.06), t=(bx(3.92), by, 0.0))
    # Emerald enameled pendant saucer lamps positioned cleanly BETWEEN noodle rack, sign & fan (zero overlap!)
    for cx_l in (1.42, 3.92, 6.32):
        s.put(arcade_pendant_lamp(drop=0.08), cx_l, 0.24, 1.315, 0)

    # 4. HERO SIGNATURE PROPS CLEARLY VISIBLE IN FRAME (noodles rack + bamboo strainer ladles + noodle-bowl sign + fan + calendar!)
    s.solid += move(hanging_noodle_rack(w=2.12, rows=2, seed=12), t=(bx(2.65), by - 0.015, 0.78))
    s.solid += move(noodle_bowl_signboard(), t=(bx(5.32), by - 0.014, 0.89))
    # HERO bamboo noodle strainer ladles (竹撈麵杓) mounted conspicuously on BACK WALL left of noodles!
    s.solid += move(bamboo_strainer_rail(n=3, spacing=0.23), t=(bx(0.82), by - 0.018, 0.94))
    # Plus 2 bamboo strainer ladles hanging on the chamfered right-rear corner wall!
    s.solid += move(bamboo_strainer_rail(n=2, spacing=0.24), Rm_c, (mid_c[0] + float(-d_c[1] / L_c) * 0.03, mid_c[1] + float(d_c[0] / L_c) * 0.03, 0.94))
    Rx_wall = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    # Dark wood backing disc behind wall fan so its white grille pops cleanly against white subway tile!
    s.solid.append(post('woodDark', (bx(6.75), by - 0.010, 0.90), (bx(6.75), by - 0.022, 0.90), 0.175, 0.175, 24, k=2, mix=0.12))
    s.solid += move(S.wall_fan(0.155), Rx_wall, (bx(6.75), by - 0.022, 0.90))
    s.solid += move(S.calendar(0.22, 0.30), Rx_wall, (bx(7.42), by - 0.016, 0.90))

    # 5. COUNTERS, VARIED CABINETS, VERTICAL CENTER ISLAND & DISTINCT PASS WINDOWS
    # Back row: (1,0)1 (2,0)= (3,0)2 (4,0)= (5,0)3 (6,0)=  [gap at (7,0)T for trash bin!]
    arcade_counter_block(
        s,
        [(1.0, 0.0, 0.0), (7.0, 0.0, 0.0), (7.0, 1.0, 0.03), (1.0, 1.0, 0.03)],
        joints=[((x, 0.04), (x, 0.96)) for x in range(2, 7)],
    )
    s.solid += back_cabinet_mix_12(s)
    s.solid += stone_slab_top(s, 1.0, 0.0, 7.0, 1.0, along='x', n_strips=3, seed=12)

    # Left row: (0,1)D (0,2)= (0,3)= (0,4)= (0,5)D
    arcade_counter_block(
        s,
        [(0.0, 1.0, 0.0), (1.0, 1.0, 0.03), (1.0, 6.0, 0.03), (0.0, 6.0, 0.0)],
        doors_spec=[(1.0 - 0.034 / T, z + 0.5, -90, 0.58) for z in range(1, 6)],
        joints=[((0.04, z), (0.96, z)) for z in range(2, 6)],
        slats_sides=True,
    )
    s.solid += stone_slab_top(s, 0.0, 1.0, 1.0, 6.0, along='y', n_strips=3, seed=24)

    # VERTICAL CENTER ISLAND: (4,2)C (4,3)= (4,4)C — signature gameplay hub of 1-2!
    arcade_counter_block(
        s,
        [(4.0, 2.0, 0.05), (5.0, 2.0, 0.05), (5.0, 5.0, 0.05), (4.0, 5.0, 0.05)],
        doors_spec=[(4.0 + 0.034 / T, z + 0.5, 90, 0.58) for z in (2, 3, 4)] + [(5.0 - 0.034 / T, z + 0.5, -90, 0.58) for z in (2, 3, 4)],
        joints=[((4.04, z), (4.96, z)) for z in (3, 4)],
    )
    s.solid += stone_slab_top(s, 4.0, 2.0, 5.0, 5.0, along='y', n_strips=3, seed=36)
    # Corner brass protective angle strips wrapping the island
    for ix_c in (4.03, 4.97):
        for iz_c in (2.03, 4.97):
            cx_i, cy_i = s.xy(ix_c, iz_c)
            s.solid += fbox('gold', 0.042, 0.042, 0.44, cx_i, cy_i, 0.27, mix=0.10)

    # Right row (OPEN TO GUESTS x=9!): (8,1)= (8,2)P (8,3)P (8,4)= (8,5)=
    arcade_counter_block(
        s,
        [(8.0, 1.0, 0.03), (9.0, 1.0, 0.03), (9.0, 6.0, 0.03), (8.0, 6.0, 0.03)],
        joints=[((8.04, z), (8.96, z)) for z in (2, 3, 4, 5)],
        slats_sides=True,
    )
    s.solid += stone_slab_top(s, 8.0, 1.0, 9.0, 2.0, along='y', n_strips=3, seed=48)
    s.solid += stone_slab_top(s, 8.0, 4.0, 9.0, 6.0, along='y', n_strips=3, seed=60)
    # Pass windows (8,2)P & (8,3)P: crisp oak tray mats + projecting guest-side (+X) serving ledges (h<=0.526m!)
    for pz in (2.5, 3.5):
        px_e, py_e = s.xy(9.0, pz)
        cx_p, cy_p = s.xy(8.5, pz)
        s.solid += fbox('woodDark', 0.58, 0.56, 0.006, cx_p, cy_p, TOP + 0.003, mix=0.14)
        s.solid += fbox('woodPale', 0.52, 0.50, 0.006, cx_p, cy_p, TOP + 0.005, mix=0.04)
        s.solid += fbox('wood', 0.046, 0.72, 0.038, px_e - 0.025, py_e, TOP + 0.019, mix=0.08)
        s.solid += fbox('woodPale', 0.095, 0.68, 0.040, px_e + 0.045, py_e, 0.482, mix=0.05)
        for dy in (-0.23, 0.23):
            s.solid += fbox('woodDark', 0.068, 0.042, 0.11, px_e + 0.028, py_e + dy, 0.41, mix=0.16)
        s.solid += fbox('trim', 0.018, 0.56, 0.12, px_e + 0.010, py_e, 0.29, mix=0.04)
        s.solid.append(smooth_rivet('gold', px_e + 0.020, py_e - 0.22, 0.29, r=0.009, normal=(1, 0, 0)))
        s.solid.append(smooth_rivet('gold', px_e + 0.020, py_e + 0.22, 0.29, r=0.009, normal=(1, 0, 0)))
    for pz_sep in (2.0, 4.0):
        px_d, py_d = s.xy(8.5, pz_sep)
        s.solid += fbox('woodDark', 0.58, 0.030, 0.024, px_d, py_d, TOP + 0.012, mix=0.14)

    # Front row: (1,6)= (2,6)S (3,6)S (4,6)S (5,6)S (6,6)= (7,6)1
    arcade_counter_block(
        s,
        [(1.0, 6.0, 0.03), (8.0, 6.0, 0.03), (8.0, 7.0, 0.0), (1.0, 7.0, 0.0)],
        joints=[((x, 6.04), (x, 6.96)) for x in range(2, 8)],
        slats_sides=True,
    )
    s.solid += stone_slab_top(s, 1.0, 6.0, 2.0, 7.0, along='x', n_strips=3, seed=72)
    s.solid += stone_slab_top(s, 6.0, 6.0, 7.0, 7.0, along='x', n_strips=3, seed=84)

    # 6. FOUR `#` NON-COUNTER CORNERS (authentic noodle-stall props, dark low plinths, zero fake counters!)
    # (0,0)# back-left corner: bamboo drying tray stack + glazed condiment jar
    s.step([(0.0, 0.0, 0), (1.0, 0.0, 0), (1.0, 1.0, 0), (0.0, 1.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(bamboo_tray_stack(n=4, r=0.22), 0.44, 0.42, 0.08, 0)
    s.put(S.water_jar(0.14, 0.24, 'pot'), 0.78, 0.78, 0.08, 0)

    # (8,0)# back-right chamfered corner: green arcade pillar sits here + wooden barrel of spare bamboo utensils
    s.step([(7.86, 0.0, 0), (9.0, 1.06, 0), (9.0, 1.0, 0), (8.0, 1.0, 0), (8.0, 0.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(S.pickle_jar('pot', 0.10, 0.22), 8.22, 0.34, 0.08, 0)

    # (0,6)# front-left corner: strapped gas cylinder + enamel wash basins
    s.step([(0.0, 6.0, 0), (1.0, 6.0, 0), (1.0, 7.0, 0), (0.0, 7.0, 0)], 0.08, 'kick', 'woodDark')
    gx, gy = s.xy(0.34, 6.46)
    s.put(S.gas_bottle('water', 0.42, 0.115), 0.34, 6.46, 0.08, 0)
    s.solid += move([S.ring2('iron', (0, 0), 0.125, 0.015, 0.28, n=24, mix=0.18)], t=(gx, gy, 0.0))
    s.solid += fbox('iron', 0.032, 0.28, 0.024, gx, gy + 0.22, 0.28, mix=0.18)
    s.put(S.basins(3, r=0.175, slots=('wain', 'trim', 'water')), 0.70, 6.66, 0.08, 0)

    # (8,6)# front-right corner: green arcade pillar sits here + dark latched wooden toolbox + small green stool
    s.step([(8.0, 6.0, 0), (9.0, 6.0, 0), (9.0, 7.0, 0), (8.0, 7.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(S.stool_stack(2, 'wain', 0.22), 8.68, 6.20, 0.08, -12)

    # 7. COHESIVE EXTERIOR ARCADE PROPS (guest queue x=9, z=0..5 COMPLETELY CLEAR!)
    # Left neighbor arcade bay: Taiwanese blue-grey moped parked clearly visible in front of shutter!
    s.put(S.moped('water'), -1.95, 2.55, 0.0, 64, to='out')
    s.put(S.drink_crates(2, slots=('wain', 'red'), w=0.34, d=0.25, h=0.18), -3.25, 0.42, 0.0, 5, to='out')
    s.put(S.stool_stack(4, 'red', 0.24), -2.45, 0.44, 0.0, -14, to='out')
    s.put([cap('potDeep', np.c_[disc(0.115, 24)(0)[0], np.full(24, 0.016)], (0, 0, 1), 0.20), post('potDeep', (0, 0, 0), (0, 0, 0.016), 0.118, 0.108, 24, k=2)], -3.85, 0.56, 0.0, 0, to='out')
    s.put(S.pot_plant('leafy', 1.15, 7, 'pot'), -3.85, 0.56, 0.015, 0, to='out')
    # Subtle bottom-left edge-framing stools & crate
    s.put(S.stool_stack(3, 'wain', 0.24), -1.10, 7.18, 0.0, 18, to='out')
    s.put(S.drink_crates(1, slots=('gold',), w=0.36, d=0.26, h=0.18), -0.45, 7.36, 0.0, -8, to='out')

    # Far-right background wall FLUSH at y=by (beyond guest queue x >= 10.6): aircon firmly bracketed to wall!
    s.put(S.aircon(0.58, 0.38, 0.24), 11.45, 0.16, 0.10, 0, to='out')
    for bx_off in (11.22, 11.68):
        s.out += fbox('iron', 0.034, 0.24, 0.032, bx(bx_off), by - 0.12, 0.10, mix=0.20)
        s.out += fbox('iron', 0.034, 0.032, 0.14, bx(bx_off), by - 0.016, 0.04, mix=0.20)
    s.put(S.drink_crates(2, slots=('water', 'gold'), w=0.34, d=0.25, h=0.18), 10.65, 0.42, 0.0, -6, to='out')
    s.put(S.stool_stack(3, 'red', 0.24), 10.22, 6.95, 0.0, -14, to='out')
    s.put(S.drink_crates(1, slots=('wain',), w=0.34, d=0.25, h=0.18), 10.82, 7.08, 0.0, 8, to='out')
    s.put(S.drink_crates(2, slots=('red', 'water'), w=0.34, d=0.25, h=0.18), 12.15, 3.25, 0.0, -12, to='out')
    s.put(S.stool_stack(3, 'wain', 0.24), 12.22, 2.55, 0.0, 22, to='out')

    # Seamless wash-stone floor only — NO Shop.floor tile sprites!
    s.floor = []
    return s


# ------------------------------------------------------------------ standalone fine-only builder & QA
def build_1_2(fine_only=True):
    LIGHT[0] = False
    s = shop_1_2()
    g = 15.0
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
    s, res = build_1_2(fine_only=True)
    parts, n = [], {}
    for part, (v, f, nn, c) in res.items():
        if len(f) == 0:
            continue
        p = Part(f'shop_1-2{part}', 'body', 'shop', 'shop', '', v, f, nn)
        p.color, p.extras = c, dict(item=p.name)
        parts.append(p)
        n[part[1:] or 'inside'] = len(f)
    info = dict(
        venue=s.venue,
        map=s.rows,
        places=s.places,
        palette=s.palette,
        cells=[s.W, s.H],
        floor=s.floor,
        door=s.door,
        waist=s.waist,
        tris=n,
    )
    write_glb(os.path.join(out_dir, '1-2.glb'), parts)
    print('1-2 fine', n, sum(n.values()), flush=True)
    meta = dict(
        slots=SH.SLOTS,
        palette=SH.PAL,
        blend=SH.BLEND,
        gloss=SH.GLOSS,
        venues={VENUE: SH.VENUES.get(VENUE, {})},
        shops={'1-2': info},
    )
    with open(os.path.join(out_dir, '1-2.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(out_dir):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, '1-2.json')))['shops']['1-2']
    W_, H_ = meta['cells']
    qa_info = dict(
        map=meta['map'],
        waist=meta['waist'],
        door=meta['door'],
        zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=False),
    )
    p = os.path.join(out_dir, '1-2.glb')
    line, bad = qa_shops.check((p, '1-2', qa_info, False))
    print(line, flush=True)
    print('QA', 'OK' if not bad else f'{bad} PROBLEMS', flush=True)
    return bad


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '1-2')
    build_standalone(out)
    if os.environ.get('QA'):
        sys.exit(1 if run_qa(out) else 0)
