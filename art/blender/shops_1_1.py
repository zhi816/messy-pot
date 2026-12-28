"""1-1 (第一碗湯 / First Bowl of Soup): wooden alley soup cart parked in front of a neighbor's
closed corrugated steel rolling shutter. Left side (x=0) is COMPLETELY open for guests standing
in the alley (-1, 0..4). Warm natural wood counters, cream-and-oatmeal scalloped canvas awning,
seamless poured cement floor (NO divider strip / NO floor_edge / NO floor_corner).
Signature props: twin giant spoked wooden cart wheels on the open right exterior, and a 3D
steaming big soup pot signboard (right-alley pedestal + compact shutter-wall relief fascia).

Single-screen standalone shop (8x6), built to assets/glb/shops/1-1{,-lite}.glb and 1-1.json.

    python3 art/blender/shops_1_1.py [outDir]     # FAST=1 for lite only, QA=1 to run qa_shops
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import dining
import shop_parts_5 as S
import shopkit as K
from chef_common import Part, bake_ao, write_glb
from dining import LIGHT, P_, Q, T, cap, disc, move, post, rect, rope, skin, slab, solid, turn
from sdf import V, smoothstep, unit
from shop_base import HIGH, Shop, ground, slabs
from shopkit import TH, TOP, hang, lid, run
import shops as SH

VENUE = 'alley-diner'

# Verbatim copy of origin/mac/browser-test:docs/levels/data/1-1.json grid (never alter!)
MAP_11 = [
    '#1=CC=D#',
    'P......=',
    'P......T',
    '=......=',
    '=......1',
    '#=SSS=D#',
]

# Warm natural wood + cream canvas + weathered alley cement + cool grey steel shutter backdrop
PAL_11 = dict(
    wall='#dfd6c5',         # neighbor weathered warm stucco facade
    wallDeep='#b7ad9a',
    wain='#aca290',         # concrete alley plinth / curb
    wainB='#c0b7a5',
    wainDeep='#7f7666',
    trim='#f6efde',         # cream canvas stripe A / clean plaque face
    trimDeep='#d9ceb4',
    reveal='#e8dfd0',
    cap='#888072',          # concrete shutter box / wall coping
    capDeep='#625b50',
    tile='#f1ece0',
    tileB='#e3dccd',
    grout='#b7b0a2',
    brick='#ba866b',        # subtle neighbor alley brick trim
    brickB='#a6745a',
    brickDeep='#7e543f',
    mortar='#d2c5b0',
    kick='#584739',
    cab='#c6935f',          # primary warm natural honey-cedar wood (原木色)
    cabDeep='#96693d',
    cabDoor='#d3a16e',
    top='#ecd9ba',          # pale scrubbed wood worktop (quiet under red tomatoes!)
    topDeep='#be9f76',
    knob='#e2b453',
    wood='#ae7947',         # cart beams, wheel felloe, awning poles, sign frame
    woodDark='#734c2d',     # dark corner plinths (clearly NOT counters!), wheel hub
    woodPale='#e5c699',     # wheel spokes, bamboo awning rail, slatted planks
    cloth='#e9d8b8',        # cream-oatmeal canvas stripe B (米白帆布棚)
    rope='#c9ae80',
    metal='#bcc4c8',        # neighbor closed steel rolling shutter slats (鐵捲門)
    metalDark='#7d878e',    # deeper shutter grooves, tracks, T-bar lock for crisp readability
    iron='#524f4b',         # wheel iron tire rim, drain grate, bracket iron
    lamp='#c98944',         # warm amber stall hanging lantern shade
    lampDeep='#8e5b2b',
    bulb='#fff2cc',         # glowing bare warm stall bulbs
    pave='#c1c0bb',         # neutral sunlit concrete slab A (水泥地, pops warm wood & cream canvas!)
    paveB='#b5b4af',        # gentle alternating concrete slab B
    paveDeep='#8f8e88',     # concrete expansion joints / subtle wear
    road='#a6a59f',         # seamless outer alley cement ground
    roadDeep='#888781',
    line='#dbd9d2',
    pot='#a86646',          # warm terracotta soup pot signboard body
    potDeep='#7a442c',
    red='#cf4e3b',          # simmering tomato soup broth accent
    gold='#e8b853',         # brass wheel hubcaps & warm garnish accents
    crisp='#c88440',        # copper pot band
    foam='#f8f4ea',         # fluffy 3D steam puffs rising from soup pot
    slate='#4d5252',        # menu icon ink / drain backing
    water='#78a4b4',        # parked moped / neighbor pipe accent
    waterDeep='#527887',
    leaf='#7da067',
    leafDark='#527345',
    leafB='#96b47e',
    petalA='#ebb393',
    petalB='#f7e9c7',
    petalC='#d86f58',
    grass='#8fa377',
    grassDeep='#6f8557',
    chalk='#f4efe2',
    ember='#dc5c3c',
    glass='#cfe3e6',
    glassDeep='#a9c9d1',
    shine='#ffffff',
)


# ------------------------------------------------------------------ compact solid geometry helpers
def fbox(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=.06, bottom=True):
    """axis-aligned solid box with outward CCW normals (z up)"""
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    out = [
        S.quad(slot, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), mix * .5),
        S.quad(slot, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), mix),
        S.quad(slot, [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], (0, 1, 0), mix * 1.4),
        S.quad(slot, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), mix * 1.2),
        S.quad(slot, [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], (-1, 0, 0), mix * 1.2),
    ]
    if bottom:
        out.append(S.quad(slot, [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], (0, 0, -1), mix * 1.8))
    return out


def cyl_ring(slot, r_out, r_in, width, n, mix=0.06, center=(0.0, 0.0, 0.0)):
    """hollow cylindrical ring around X axis (wheel tire / felloe rim), front/back faces closed"""
    cx, cy, cz = center
    ang = np.linspace(0.0, math.tau, n, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    hw = width / 2
    out = []
    # Build as closed ring of quads
    for i in range(n):
        j = (i + 1) % n
        y0o, z0o = cy + ca[i] * r_out, cz + sa[i] * r_out
        y1o, z1o = cy + ca[j] * r_out, cz + sa[j] * r_out
        y0i, z0i = cy + ca[i] * r_in, cz + sa[i] * r_in
        y1i, z1i = cy + ca[j] * r_in, cz + sa[j] * r_in
        # outer rim face
        no = (0.0, (ca[i] + ca[j]) * .5, (sa[i] + sa[j]) * .5)
        out.append(S.quad(slot, [(cx - hw, y0o, z0o), (cx + hw, y0o, z0o), (cx + hw, y1o, z1o), (cx - hw, y1o, z1o)], no, mix))
        # inner rim face
        ni = (0.0, -(ca[i] + ca[j]) * .5, -(sa[i] + sa[j]) * .5)
        out.append(S.quad(slot, [(cx + hw, y0i, z0i), (cx - hw, y0i, z0i), (cx - hw, y1i, z1i), (cx + hw, y1i, z1i)], ni, mix + .16))
        # +X side face
        out.append(S.quad(slot, [(cx + hw, y0i, z0i), (cx + hw, y1i, z1i), (cx + hw, y1o, z1o), (cx + hw, y0o, z0o)], (1, 0, 0), mix * .6))
        # -X side face
        out.append(S.quad(slot, [(cx - hw, y1i, z1i), (cx - hw, y0i, z0i), (cx - hw, y0o, z0o), (cx - hw, y1o, z1o)], (-1, 0, 0), mix * .8))
    return out


# ------------------------------------------------------------------ signature prop 1: giant spoked wooden cart wheel (大木輪)
def big_cart_wheel(R=0.45, width=0.072, spokes=8, chock=True):
    """chunky vinyl-toy spoked wooden wheel standing upright in YZ plane (hub axis along X),
    resting on z=0. Iron outer tire, warm cedar felloe rim, 8 tapered pale-wood spokes,
    turned dark-wood hub, brass hubcap & parking wedge chocks."""
    n = Q(22, 14)
    tire_in = R - 0.028
    felloe_in = R - 0.088
    parts = []
    # Outer dark-iron tire band
    parts += cyl_ring('iron', R, tire_in, width + 0.008, n, mix=0.14, center=(0, 0, R))
    # Warm wooden felloe ring
    parts += cyl_ring('wood', tire_in + 0.002, felloe_in, width, n, mix=0.06, center=(0, 0, R))
    # Chunky turned spokes (8 radiating beams)
    for i in range(spokes):
        a = i * math.tau / spokes + math.pi / spokes
        p0 = (0.0, math.cos(a) * 0.085, R + math.sin(a) * 0.085)
        p1 = (0.0, math.cos(a) * (felloe_in + 0.015), R + math.sin(a) * (felloe_in + 0.015))
        parts.append(post('woodPale', p0, p1, 0.028, 0.022, Q(8, 6), k=2, mix=0.04 + 0.05 * (i % 2)))
    # Hub barrel along X axis + brass axle caps on both sides
    parts.append(post('woodDark', (-0.076, 0, R), (0.076, 0, R), 0.112, 0.112, Q(14, 10), k=2, mix=0.12))
    parts.append(post('iron', (-0.086, 0, R), (-0.070, 0, R), 0.086, 0.086, Q(12, 8), k=2, mix=0.16))
    parts.append(post('iron', (0.070, 0, R), (0.086, 0, R), 0.086, 0.086, Q(12, 8), k=2, mix=0.16))
    parts.append(post('gold', (-0.124, 0, R), (0.124, 0, R), 0.052, 0.052, Q(12, 8), k=2, mix=0.03))
    # Angled triangular wooden parking wedge chocks against the cement floor (strictly outward CCW normals!)
    if chock:
        hw = (width + 0.05) * 0.5
        for sy in (-1, 1):
            y_in = sy * (R * 0.42)
            y_out = sy * (R * 0.72)
            z_h = 0.092
            if sy > 0:
                # bottom (-Z), back/outer (+Y), slope (+Y/+Z), -X side, +X side
                parts.append(S.quad('woodDark', [(-hw, y_out, 0), (hw, y_out, 0), (hw, y_in, 0), (-hw, y_in, 0)], (0, 0, -1), 0.30))
                parts.append(S.quad('woodDark', [(hw, y_out, 0), (-hw, y_out, 0), (-hw, y_out, z_h), (hw, y_out, z_h)], (0, 1, 0), 0.22))
                parts.append(S.quad('woodDark', [(-hw, y_in, 0), (hw, y_in, 0), (hw, y_out, z_h), (-hw, y_out, z_h)], (0, -0.30, 0.95), 0.14))
                parts.append(P_('woodDark', [(-hw, y_in, 0), (-hw, y_out, z_h), (-hw, y_out, 0)], [(0, 1, 2)], [V(-1, 0, 0)] * 3, 0.20))
                parts.append(P_('woodDark', [(hw, y_in, 0), (hw, y_out, 0), (hw, y_out, z_h)], [(0, 1, 2)], [V(1, 0, 0)] * 3, 0.20))
            else:
                parts.append(S.quad('woodDark', [(-hw, y_in, 0), (hw, y_in, 0), (hw, y_out, 0), (-hw, y_out, 0)], (0, 0, -1), 0.30))
                parts.append(S.quad('woodDark', [(-hw, y_out, 0), (hw, y_out, 0), (hw, y_out, z_h), (-hw, y_out, z_h)], (0, -1, 0), 0.22))
                parts.append(S.quad('woodDark', [(hw, y_in, 0), (-hw, y_in, 0), (-hw, y_out, z_h), (hw, y_out, z_h)], (0, 0.30, 0.95), 0.14))
                parts.append(P_('woodDark', [(-hw, y_in, 0), (-hw, y_out, 0), (-hw, y_out, z_h)], [(0, 1, 2)], [V(-1, 0, 0)] * 3, 0.20))
                parts.append(P_('woodDark', [(hw, y_in, 0), (hw, y_out, z_h), (hw, y_out, 0)], [(0, 1, 2)], [V(1, 0, 0)] * 3, 0.20))
    return parts


# ------------------------------------------------------------------ signature prop 2: steaming big soup pot signboard (冒煙的大湯鍋招牌)
def steam_cloud(cx, cy, cz, scale=1.0):
    """fluffy stylized vinyl-toy 3D steam puffs curling upward from the soup pot"""
    out = []
    puffs = [
        (0.0, -0.02, 0.0, (0.072, 0.052, 0.068)),
        (-0.072, -0.01, 0.078, (0.060, 0.046, 0.056)),
        (0.066, -0.015, 0.115, (0.082, 0.056, 0.072)),
        (-0.012, -0.02, 0.215, (0.095, 0.062, 0.082)),
        (0.052, -0.01, 0.285, (0.064, 0.048, 0.060)),
    ]
    for dx, dy, dz, r in puffs:
        rr = (r[0] * scale, r[1] * scale, r[2] * scale)
        out.append(S.blob('foam', (cx + dx * scale, cy + dy * scale, cz + dz * scale), rr, Q(12, 7), Q(7, 4), low=-0.65, mix=0.04))
    return out


def soup_pot_medallion(r=0.33):
    """round wooden signboard medallion with chunky 3D copper-terracotta steaming soup pot emblem;
    origin at medallion center, facing -Y."""
    m = Q(24, 14)
    out = []
    # Chunky round wood plaque backing + cream inner face
    out.append(post('wood', (0, 0.026, 0), (0, -0.016, 0), r, r, m, k=2, mix=0.10))
    out.append(post('trim', (0, -0.014, 0), (0, -0.028, 0), r * 0.87, r * 0.87, m, k=2, mix=0.03))
    out.append(post('gold', (0, -0.026, 0), (0, -0.034, 0), r * 0.78, r * 0.78, Q(20, 12), k=2, mix=0.05))
    out.append(post('trim', (0, -0.033, 0), (0, -0.040, 0), r * 0.74, r * 0.74, Q(20, 12), k=2, mix=0.02))
    # 3D protruding soup pot (lower half warm terracotta/copper, rim collar, iron loop handles)
    pot_r = r * 0.56
    pz = -r * 0.14
    out += [
        S.blob('pot', (0, -0.088, pz), (pot_r, 0.088, pot_r * 0.62), Q(16, 10), Q(8, 5), low=-0.85, mix=0.10),
        # Flared pot rim + band
        post('crisp', (0, -0.088, pz + pot_r * 0.34), (0, -0.088, pz + pot_r * 0.48), pot_r * 1.06, pot_r * 1.02, Q(14, 10), k=2, mix=0.06),
        # Simmering tomato soup broth face (tilted up slightly so top-down camera clearly reads the red broth!)
        post('red', (0, -0.090, pz + pot_r * 0.44), (0, -0.090, pz + pot_r * 0.50), pot_r * 0.90, pot_r * 0.90, Q(14, 10), k=2, mix=0.03),
        # Soft cream/gold broth swirl dots (stylized graphic, NOT raw pickup ingredients!)
        post('gold', (-pot_r * 0.32, -0.095, pz + pot_r * 0.505), (-pot_r * 0.32, -0.095, pz + pot_r * 0.515), 0.026, 0.026, Q(8, 6), k=2, mix=0.0),
        post('foam', (pot_r * 0.25, -0.108, pz + pot_r * 0.505), (pot_r * 0.25, -0.108, pz + pot_r * 0.515), 0.022, 0.022, Q(8, 6), k=2, mix=0.0),
    ]
    # Side loop handles
    for sx in (-1, 1):
        out += fbox('iron', 0.062, 0.048, 0.034, sx * (pot_r + 0.034), -0.082, pz + pot_r * 0.16, mix=0.14)
    # Rising 3D fluffy steam plumes bursting out the top of the sign!
    out += steam_cloud(0.0, -0.095, pz + pot_r * 0.62, scale=r / 0.33)
    return out


def soup_sign_stand():
    """standing wooden A-frame / pedestal sign displaying the giant steaming soup pot (front = -Y, z=0 on ground),
    slightly tilted back 18° so the top-down game camera clearly reads the steaming red soup pot medallion."""
    out = []
    # Sturdy weighted dark-wood base plinth (clearly NOT a counter)
    out += fbox('woodDark', 0.90, 0.42, 0.08, 0, 0, 0.04, mix=0.18)
    # Twin vertical timber uprights + top crossbar + iron base brackets
    for sx in (-0.37, 0.37):
        out += fbox('wood', 0.078, 0.088, 1.08, sx, 0, 0.59, mix=0.10)
        out += fbox('iron', 0.092, 0.100, 0.032, sx, 0, 0.11, mix=0.18)
    out += fbox('wood', 0.88, 0.096, 0.072, 0, 0, 1.12, mix=0.10)
    # Lower wooden slatted brace
    out += fbox('woodPale', 0.66, 0.064, 0.14, 0, 0, 0.22, mix=0.08)
    # Giant hanging steaming soup pot medallion tilted 18° upward toward camera!
    a = math.radians(-18)
    R_tilt = np.array([[1., 0., 0.], [0., math.cos(a), -math.sin(a)], [0., math.sin(a), math.cos(a)]])
    out += move(soup_pot_medallion(r=0.36), R_tilt, (0.0, -0.085, 0.67))
    return out


def shutter_soup_pot_fascia():
    """compact steaming soup pot sculpted crest mounted on the rolling shutter wall behind the cart (z=0.52..0.85, facing -Y),
    carefully sized BELOW the awning valance lip so zero steam puffs are clipped!"""
    out = []
    # Wide rustic timber signboard beam
    out += fbox('wood', 2.40, 0.052, 0.30, 0, -0.026, 0.68, mix=0.10)
    out += fbox('trim', 2.22, 0.022, 0.22, 0, -0.050, 0.68, mix=0.04)
    # Wooden end-caps
    for sx in (-1.20, 1.20):
        out += fbox('woodDark', 0.06, 0.072, 0.34, sx, -0.034, 0.68, mix=0.16)
    # Decorative gold/red stripe bars flanking the center pot emblem (no text!)
    for sx in (-1, 1):
        out += fbox('red', 0.56, 0.016, 0.046, sx * 0.72, -0.060, 0.72, mix=0.04)
        out += fbox('gold', 0.44, 0.016, 0.030, sx * 0.66, -0.060, 0.64, mix=0.04)
    # Compact raised steaming soup pot relief (top of steam stays cleanly below z=0.86!)
    out += move(soup_pot_medallion(r=0.145), t=(0.0, -0.054, 0.65))
    return out


def awning_canopy(w, depth=0.36, drop=0.24, stripes=14, slots=('trim', 'cloth'), accent='woodPale'):
    """cream-and-oatmeal striped scalloped canvas awning extending toward -Y (front) from wall at y=0,
    top edge at z=0, dipping down to z=-drop at y=-depth, with outward-facing scalloped front valance tabs,
    thin accent piping ribbon & bamboo front bar cleanly offset (no z-fighting, no back-faces!)."""
    out = []
    sw = w / stripes
    n_roof = unit(V(0, -drop, depth)[None])[0]
    for i in range(stripes):
        x0 = -w / 2 + i * sw
        x1 = x0 + sw
        sl = slots[i % len(slots)]
        # Sloped roof panel (CCW outward normal = n_roof)
        out.append(S.quad(sl, [(x0, 0.0, 0.0), (x1, 0.0, 0.0), (x1, -depth, -drop), (x0, -depth, -drop)], n_roof, 0.03 if i % 2 == 0 else 0.14))
        # Underside sheet offset 0.012m below roof
        out.append(S.quad('trimDeep', [(x1, 0.0, -0.012), (x0, 0.0, -0.012), (x0, -depth, -drop - 0.012), (x1, -depth, -drop - 0.012)], -n_roof, 0.25))
        # Outward-facing (-Y) scalloped valance flap (correct CCW winding!)
        vh = 0.088
        xm = (x0 + x1) * 0.5
        out.append(S.quad(sl, [(x0, -depth, -drop - vh * 0.62), (x1, -depth, -drop - vh * 0.62), (x1, -depth, -drop), (x0, -depth, -drop)], (0, -1, 0), 0.06 if i % 2 == 0 else 0.16))
        out.append(S.quad(sl, [(x1, -depth + 0.010, -drop - vh * 0.62), (x0, -depth + 0.010, -drop - vh * 0.62), (x0, -depth + 0.010, -drop), (x1, -depth + 0.010, -drop)], (0, 1, 0), 0.24))
        # Scallop triangular point (CCW looking from -Y)
        out.append(P_(sl, [(x0, -depth, -drop - vh * 0.62), (xm, -depth, -drop - vh), (x1, -depth, -drop - vh * 0.62)], [(0, 1, 2)], [V(0, -1, 0)] * 3, 0.08 if i % 2 == 0 else 0.18))
        out.append(P_(sl, [(x1, -depth + 0.010, -drop - vh * 0.62), (xm, -depth + 0.010, -drop - vh), (x0, -depth + 0.010, -drop - vh * 0.62)], [(0, 1, 2)], [V(0, 1, 0)] * 3, 0.26))
        # Thin decorative warm piping stripe along lower valance edge
        out.append(S.quad(accent, [(x0, -depth - 0.004, -drop - vh * 0.60), (x1, -depth - 0.004, -drop - vh * 0.60), (x1, -depth - 0.004, -drop - vh * 0.44), (x0, -depth - 0.004, -drop - vh * 0.44)], (0, -1, 0), 0.08))
    # Bamboo/light-wood front stiffening pole tucked cleanly INSIDE/BELOW valance (0.044m clearance -> ZERO flicker!)
    out.append(post('woodPale', (-w / 2 - 0.02, -depth + 0.044, -drop - 0.028), (w / 2 + 0.02, -depth + 0.044, -drop - 0.028), 0.015, 0.015, Q(8, 6), k=2, mix=0.06))
    # Top timber mounting cleat
    out += fbox('woodDark', w + 0.04, 0.040, 0.042, 0.0, -0.015, 0.010, mix=0.14)
    return out


# ------------------------------------------------------------------ neighbor rolling steel shutter (鄰居鐵捲門)
def rolling_shutter(w, h=1.96, slats=18):
    """closed corrugated steel rolling shutter facing -Y (front = -y), recessed inside concrete piers,
    with guide rails, T-bar lock rail, central handle recess & rolled drum box header."""
    out = []
    # Main slat backing sheet (prevents any pinholes between slats)
    out.append(S.quad('metalDark', [(-w / 2, 0.0, 0.0), (w / 2, 0.0, 0.0), (w / 2, 0.0, h), (-w / 2, 0.0, h)], (0, -1, 0), 0.25))
    # Chunky rounded horizontal shutter slats
    sh = (h - 0.08) / slats
    for i in range(slats):
        z0 = 0.08 + i * sh
        z1 = z0 + sh * 0.84
        tone = 0.05 if i % 2 == 0 else 0.18
        if i == 0:
            tone = 0.24
        out.append(S.quad('metal', [(-w / 2 + 0.03, -0.020, z0), (w / 2 - 0.03, -0.020, z0), (w / 2 - 0.03, -0.020, z1), (-w / 2 + 0.03, -0.020, z1)], (0, -1, 0), tone))
        out.append(S.quad('metalDark', [(-w / 2 + 0.03, -0.020, z1), (w / 2 - 0.03, -0.020, z1), (w / 2 - 0.03, 0.0, z0 + sh), (-w / 2 + 0.03, 0.0, z0 + sh)], (0, -0.7, 0.7), 0.30))
    # Bottom heavy T-bar rail + center padlock handle
    out += fbox('metalDark', w - 0.02, 0.044, 0.084, 0, -0.022, 0.042, mix=0.22)
    out += fbox('iron', 0.20, 0.024, 0.034, 0, -0.046, 0.16, mix=0.20)
    # Left & right vertical steel guide tracks
    for sx in (-w / 2 + 0.015, w / 2 - 0.015):
        out += fbox('capDeep', 0.056, 0.058, h, sx, -0.024, h / 2, mix=0.18)
    # Top rolled-shutter steel box housing
    out += fbox('cap', w + 0.06, 0.22, 0.34, 0, -0.08, h + 0.17, mix=0.14)
    return out


# ------------------------------------------------------------------ alley details
def stall_bulbs(p0, p1, n=7, sag=0.05):
    """warm bare glowing bulbs on a cord tucked right under the back cream awning"""
    out = []
    a, b = np.array(p0, float), np.array(p1, float)
    pts = []
    for i in range(n * 2 + 1):
        t = i / (n * 2)
        p = a * (1 - t) + b * t
        p[2] -= sag * 4 * t * (1 - t)
        pts.append(p)
    for p, q in zip(pts[:-1], pts[1:]):
        out.append(post('iron', p, q, 0.005, 0.005, Q(6, 4), k=2, mix=0.2))
    for i in range(1, len(pts), 2):
        p = pts[i]
        out.append(post('iron', p, (p[0], p[1], p[2] - 0.026), 0.009, 0.010, Q(6, 4), k=2))
        out.append(S.blob('bulb', (p[0], p[1], p[2] - 0.050), (0.028, 0.028, 0.032), Q(8, 6), Q(5, 3), low=-0.4, mix=0.0))
    return out


def trench_drain(length=5.0, width=0.26, slots=18):
    """flat cast-iron alley trench drain grate laid flush in the cement alley (far left of queue)"""
    out = []
    out.append(S.quad('iron', [(-width / 2, -length / 2, 0.0012), (width / 2, -length / 2, 0.0012), (width / 2, length / 2, 0.0012), (-width / 2, length / 2, 0.0012)], (0, 0, 1), 0.35))
    # Border rails
    for sx in (-width / 2 + 0.016, width / 2 - 0.016):
        out.append(S.quad('metalDark', [(sx - 0.014, -length / 2, 0.0022), (sx + 0.014, -length / 2, 0.0022), (sx + 0.014, length / 2, 0.0022), (sx - 0.014, length / 2, 0.0022)], (0, 0, 1), 0.16))
    # Cross grate bars
    step = length / slots
    for i in range(slots + 1):
        yy = -length / 2 + i * step
        out.append(S.quad('metalDark', [(-width / 2, yy - 0.012, 0.0024), (width / 2, yy - 0.012, 0.0024), (width / 2, yy + 0.012, 0.0024), (-width / 2, yy + 0.012, 0.0024)], (0, 0, 1), 0.12))
    return out


def manhole_cover(r=0.28):
    """flat round cast-iron alley manhole cover"""
    m = Q(16, 12)
    out = [
        cap('paveDeep', np.c_[disc(r + 0.035, m)(0)[0], np.full(m, 0.0012)], (0, 0, 1), 0.18),
        cap('iron', np.c_[disc(r, m)(0)[0], np.full(m, 0.0022)], (0, 0, 1), 0.24),
        S.ring2('metalDark', (0, 0), r * 0.72, 0.018, 0.0030, n=m),
    ]
    return out


def wooden_menu_board(n=4):
    """hanging row of small natural wood menu plaques with geometric bowl/spoon marks (NO text, NOT food)"""
    out = []
    out += fbox('woodDark', n * 0.125 + 0.06, 0.022, 0.030, 0, -0.010, 0.20, mix=0.14)
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.125
        sl = 'woodPale' if i % 2 == 0 else 'trim'
        out += fbox(sl, 0.092, 0.018, 0.28, x, -0.012, 0.04, mix=0.05)
        out += fbox('red' if i == 0 else 'slate', 0.028, 0.008, 0.028, x, -0.023, 0.11, mix=0.08)
        out += fbox('slate', 0.020, 0.008, 0.10, x, -0.023, 0.00, mix=0.14)
    return out


def push_handles(length=0.52):
    """pair of chunky rounded wooden cart push-handles extending out the right/front corner frame,
    supported solidly by vertical dark-wood riser struts bolted to the (7,5)# chassis corner plinth."""
    out = []
    # Twin vertical timber riser posts anchoring solidly down into the z=0.08 corner plinth
    for dy in (-0.16, 0.16):
        out += fbox('woodDark', 0.068, 0.068, 0.36, 0.0, dy, 0.26, mix=0.16)
        out.append(post('woodDark', (0.0, dy, 0.16), (length * 0.42, dy, 0.43), 0.020, 0.020, Q(6, 4), k=2, mix=0.18))
    out += fbox('iron', 0.052, 0.44, 0.11, 0.010, 0.0, 0.42, mix=0.18)
    for dy in (-0.16, 0.16):
        out.append(post('wood', (-0.02, dy, 0.42), (length, dy, 0.45), 0.030, 0.032, Q(8, 6), k=2, mix=0.08))
        out.append(post('woodDark', (length - 0.15, dy, 0.442), (length + 0.02, dy, 0.452), 0.038, 0.038, Q(8, 6), k=2, mix=0.12))
    out.append(post('iron', (length * 0.56, -0.16, 0.436), (length * 0.56, 0.16, 0.436), 0.018, 0.018, Q(6, 4), k=2))
    return out


def brick_courses(cx, cy, w, h, rows=6, cols=6):
    """subtle recessed horizontal & staggered brick courses on the right neighbor wall (low tri count, tactile like 1-6!)"""
    out = []
    out.append(S.quad('mortar', [(cx - w / 2, cy, 0.0), (cx + w / 2, cy, 0.0), (cx + w / 2, cy, h), (cx - w / 2, cy, h)], (0, -1, 0), 0.18))
    rh = h / rows
    cw = w / cols
    g = 0.012
    for r in range(rows):
        off = 0.5 if r % 2 else 0.0
        z0 = r * rh + g
        z1 = (r + 1) * rh - g
        for c in range(-1, cols + 1):
            x0 = max(cx - w / 2, cx - w / 2 + (c + off) * cw + g)
            x1 = min(cx + w / 2, cx - w / 2 + (c + 1 + off) * cw - g)
            if x1 - x0 < 0.04:
                continue
            sl = 'brick' if (r + c) % 3 != 0 else 'brickB'
            out.append(S.quad(sl, [(x0, cy - 0.016, z0), (x1, cy - 0.016, z0), (x1, cy - 0.016, z1), (x0, cy - 0.016, z1)], (0, -1, 0), 0.05 + 0.08 * ((r * 3 + c) % 3)))
    return out


def stall_counter_planks(s, O, sides, pitch=0.14, slot='woodPale', gap=0.008):
    """vertical natural-wood planking along the outward faces of the stall cart"""
    return K.slats(O, 0.068, TOP - 0.056, 0.032, pitch=pitch, slot=slot, gap=gap)


# ------------------------------------------------------------------ main 1-1 shop builder
def shop_1_1():
    # Logical outline for Shop helper = just the 8x6 cart footprint (used for `inside()` & shade).
    # We construct the open left side, slatted/paneled wooden counters, wide neighbor steel shutter wall,
    # cream canvas awning, seamless cement ground, twin giant wooden cart wheels, and steaming soup pot sign directly!
    pts = [(-.02, -.02, 0), (8.02, -.02, 0), (8.02, 6.02, 0), (-.02, 6.02, 0)]
    s = Shop(
        '1-1',
        VENUE,
        MAP_11,
        pts,
        lambda x, z: np.full(np.shape(z), HIGH),
        None,                                   # outdoor alley cart: no entrance door
        dict(plates=[[6, 0], [6, 5]]),          # clean plate racks at (6,0) and (6,5); no sink (wash=false)
        PAL_11,
    )
    # 1. SEAMLESS POURED CEMENT FLOOR (水泥地) — ZERO divider strips, NO floor_edge, NO floor_corner!
    # Wide continuous alley concrete base (fills every screen viewport edge with massive margin!)
    s.out.append(ground(s, 'road', [(-7.5, -4.5), (15.5, -4.5), (15.5, 9.5), (-7.5, 9.5)], -0.008, mix=.06))
    # Subtle continuous 1x1 concrete expansion-joint slabs across the stall (0..8, 0..6) AND straight out into
    # the guest alley (-4..0, 0..6) and right side (8..11, 0..6) with ZERO border frame or divider strip!
    rng = np.random.default_rng(11)
    g = 0.007
    for r in range(0, 7):
        for c in range(-4, 11):
            a, b = s.xy(c, r + 1), s.xy(c + 1, r)
            sl = 'pave' if (c + r) % 2 == 0 else 'paveB'
            tone = float(rng.uniform(0.0, 0.14))
            # Inside cart: slightly warmer uniform cement tone; outside: gently weathered — NO dividing line!
            if c < 0 or c >= 8 or r >= 6:
                tone += 0.08
            s.out.append(S.quad(sl, [(a[0] + g, a[1] + g, -0.001), (b[0] - g, a[1] + g, -0.001), (b[0] - g, b[1] - g, -0.001), (a[0] + g, b[1] - g, -0.001)], (0, 0, 1), tone))

    # Flat authentic alley floor details (strictly away from guest queue x=-1 and cart interior!)
    s.put(trench_drain(length=6.6, width=0.25, slots=24), -2.25, 3.6, 0.0, 0, to='out')
    s.put(manhole_cover(0.28), 2.15, 6.52, 0.0, 0, to='out')

    # 2. BACK WALL — NEIGHBOR'S CLOSED CORRUGATED STEEL ROLLING SHUTTER (鄰居鐵捲門)
    # Runs wide across the entire viewport (-6.8 .. +14.8) at z = -0.04 so zero empty sky/grass leaks!
    bx = lambda c: float(s.xy(c, 0)[0])
    by = float(s.xy(0, 0)[1]) + 0.04  # wall interior face slightly behind z=0.0
    # Solid continuous weathered concrete neighbor shophouse backing wall
    wall_w = (14.8 - (-6.8)) * T
    wall_cx = (-6.8 + 14.8) * 0.5
    s.solid += move(fbox('wall', wall_w, 0.30, HIGH, 0, 0.15, HIGH / 2, mix=0.10), t=(bx(wall_cx), by, 0.0))
    # Coping ledge across top of neighbor wall
    s.solid += move(fbox('cap', wall_w + 0.04, 0.36, 0.07, 0, 0.15, HIGH + 0.035, mix=0.14), t=(bx(wall_cx), by, 0.0))
    # Concrete base plinth where visible outside the cart
    for c0, c1 in ((-6.8, -0.15), (8.05, 14.8)):
        pw = (c1 - c0) * T
        pcx = (c0 + c1) * 0.5
        s.solid += move(fbox('wain', pw, 0.06, 0.16, 0, -0.02, 0.08, mix=0.16), t=(bx(pcx), by, 0.0))
    # Concrete structural piers dividing the three rolling shutter bays
    for px in (-3.85, -0.10, 4.00, 7.98, 11.45):
        s.solid += move(fbox('wallDeep', 0.24, 0.12, HIGH, 0, -0.04, HIGH / 2, mix=0.14), t=(bx(px), by, 0.0))
    # Three closed corrugated steel rolling shutter bays (left behind waiting guests, two behind the wooden cart!)
    for c0, c1 in ((-3.60, -0.32), (0.14, 3.80), (4.20, 7.78)):
        sw = (c1 - c0) * T
        scx = (c0 + c1) * 0.5
        s.solid += move(rolling_shutter(sw, h=1.88, slats=16), t=(bx(scx), by - 0.012, 0.0))
    # Right neighbor shophouse section: real staggered brick courses + electric meter + drainpipes
    s.solid += brick_courses(bx(9.72), by - 0.012, 2.45, 0.80, rows=7, cols=6)
    s.solid += move(S.meter(), t=(bx(-0.10), by - 0.10, 0.56))
    # Subtle glass dial glint over meter face so shop_1-1_glass is non-empty
    s.glass.append(S.quad('glass', [(bx(-0.10) - 0.04, by - 0.165, 0.54), (bx(-0.10) + 0.04, by - 0.165, 0.54), (bx(-0.10) + 0.04, by - 0.165, 0.62), (bx(-0.10) - 0.04, by - 0.165, 0.62)], (0, -1, 0), 0.1))
    s.solid.append(post('capDeep', (bx(8.08), by - 0.10, 0.0), (bx(8.08), by - 0.10, HIGH), 0.032, 0.032, Q(8, 6), k=2, mix=0.16))
    s.solid.append(post('capDeep', (bx(-3.85), by - 0.10, 0.0), (bx(-3.85), by - 0.10, HIGH), 0.032, 0.032, Q(8, 6), k=2, mix=0.16))
    # Soft shadow along base of back wall
    s.shade.append(K.shade(np.array([(bx(-6.8), by - 0.02), (bx(14.8), by - 0.02)]), np.array([(0, -1), (0, -1)]), 0.22, 0.0024))

    # Side alley neighbor building facades framing the extreme left & right viewport edges (zero grass/sky leak!)
    s.out += move(fbox('wall', 1.4, 6.2 * T, 1.55, 0, 0, 0.775, mix=0.14), t=(bx(-5.15), float(s.xy(0, 3.0)[1]), 0.0))
    s.out += move(fbox('brickB', 1.46, 6.26 * T, 0.48, 0, 0, 0.24, mix=0.16), t=(bx(-5.15), float(s.xy(0, 3.0)[1]), 0.0))
    s.out += move(fbox('wall', 1.8, 5.2 * T, 1.65, 0, 0, 0.825, mix=0.14), t=(bx(12.85), float(s.xy(0, 2.4)[1]), 0.0))
    s.out += move(fbox('wain', 1.86, 5.26 * T, 0.42, 0, 0, 0.21, mix=0.16), t=(bx(12.85), float(s.xy(0, 2.4)[1]), 0.0))

    # 3. CREAM CANVAS AWNING (米白帆布棚) — clearly visible in 667x325 & 844x390!
    aw_w = 7.90 * T
    s.solid += move(awning_canopy(aw_w, depth=0.23, drop=0.14, stripes=16, slots=('trim', 'cloth'), accent='woodPale'), t=(bx(4.0), by - 0.02, 1.11))
    s.solid += move(awning_canopy(2.65 * T, depth=0.30, drop=0.15, stripes=6, slots=('trim', 'cloth'), accent='woodPale'), t=(bx(9.38), by - 0.02, 1.10))
    for gx in (0.22, 4.0, 7.80):
        px_g = bx(gx)
        s.solid.append(post('woodDark', (px_g, by - 0.02, 0.78), (px_g, by - 0.20, 0.96), 0.024, 0.024, Q(6, 4), k=2, mix=0.16))
    s.solid += stall_bulbs((bx(0.55), by - 0.19, 0.96), (bx(7.45), by - 0.19, 0.96), n=7, sag=0.04)

    # Compact steaming soup pot relief fascia centered on back shutter (z=0.52..0.86 — visible inside 667x325 & 844x390!)
    s.solid += move(shutter_soup_pot_fascia(), t=(bx(4.0), by - 0.022, 0.0))
    s.solid += move(wooden_menu_board(n=4), t=(bx(1.95), by - 0.045, 0.62))
    s.solid += move(wooden_menu_board(n=4), t=(bx(6.05), by - 0.045, 0.62))

    # 4. WOODEN STALL COUNTERS (原木色, exact map parity, ZERO decorations on `=` tops!)
    # Back row: (1,0)1 (2,0)= (3,0)C (4,0)C (5,0)= (6,0)D — paneled cedar cabinets with brass knobs!
    O_back = s.counter(
        [(1.0, 0.0, 0.0), (7.0, 0.0, 0.0), (7.0, 1.0, 0.03), (1.0, 1.0, 0.03)],
        doors=[(x + 0.5, 1.0 - 0.034 / T, 0, 0.58) for x in range(1, 7)],
        joints=[((x, 0.04), (x, 0.96)) for x in range(2, 7)],
        body='cab', front='cabDoor', top='top',
    )
    # Left side (OPEN TO GUESTS!): (0,1)P (0,2)P (0,3)= (0,4)= — slatted wood stall side!
    O_left = s.counter(
        [(0.0, 1.0, 0.03), (1.0, 1.0, 0.03), (1.0, 5.0, 0.03), (0.0, 5.0, 0.03)],
        joints=[((0.04, z), (0.96, z)) for z in (2, 3, 4)],
        body='cab', front='cabDoor', top='top',
    )
    s.solid += stall_counter_planks(s, O_left, 'lr', pitch=0.14, slot='cab', gap=0.008)
    # Subtle lower wooden serving ledge lip ONLY under the two pass windows (0,1)P & (0,2)P (h=0.45..0.50m, below TOP!)
    for pz in (1.5, 2.5):
        px, py = s.xy(0.0, pz)
        s.solid += fbox('woodPale', 0.08, 0.68, 0.042, px - 0.035, py, 0.472, mix=0.06)
        s.solid += fbox('woodDark', 0.05, 0.04, 0.08, px - 0.025, py - 0.24, 0.415, mix=0.16)
        s.solid += fbox('woodDark', 0.05, 0.04, 0.08, px - 0.025, py + 0.24, 0.415, mix=0.16)

    # Right side: (7,1)= [gap at (7,2)T for floor-standing trash bin!] (7,3)= (7,4)1
    O_right_top = s.counter(
        [(7.0, 1.0, 0.03), (8.0, 1.0, 0.03), (8.0, 2.0, 0.03), (7.0, 2.0, 0.03)],
        doors=[(7.0 + 0.034 / T, 1.5, 90, 0.58)],
        body='cab', front='cabDoor', top='top',
    )
    s.solid += stall_counter_planks(s, O_right_top, 'r', pitch=0.15, slot='cab', gap=0.008)
    s.step([(7.02, 2.02, 0), (7.98, 2.02, 0), (7.98, 2.98, 0), (7.02, 2.98, 0)], 0.02, 'paveDeep', 'roadDeep')
    O_right_bot = s.counter(
        [(7.0, 3.0, 0.03), (8.0, 3.0, 0.03), (8.0, 5.0, 0.03), (7.0, 5.0, 0.03)],
        doors=[(7.0 + 0.034 / T, z + 0.5, 90, 0.58) for z in (3, 4)],
        joints=[((7.04, 4.0), (7.96, 4.0))],
        body='cab', front='cabDoor', top='top',
    )
    s.solid += stall_counter_planks(s, O_right_bot, 'r', pitch=0.15, slot='cab', gap=0.008)

    # Front row: (1,5)= (2,5)S (3,5)S (4,5)S (5,5)= (6,5)D — slatted wooden food cart front!
    O_front = s.counter(
        [(1.0, 5.0, 0.03), (7.0, 5.0, 0.03), (7.0, 6.0, 0.0), (1.0, 6.0, 0.0)],
        joints=[((x, 5.04), (x, 5.96)) for x in range(2, 7)],
        body='cab', front='cabDoor', top='top',
    )
    s.solid += stall_counter_planks(s, O_front, 'tb', pitch=0.15, slot='cab', gap=0.008)

    # Heavy horizontal wooden cart chassis beam running across the bottom skirt of the cart
    cx_f, cy_f = s.xy(4.0, 6.0)
    s.solid += fbox('woodDark', 8.08 * T, 0.068, 0.068, cx_f, cy_f - 0.028, 0.068, mix=0.18)
    # Iron corner straps along the front wooden skirt (authentic handmade food cart!)
    for sx in (1.04, 6.96):
        ix, iy = s.xy(sx, 6.0)
        s.solid += fbox('iron', 0.055, 0.028, 0.44, ix, iy - 0.015, 0.24, mix=0.20)
    # Flush corner chassis footing blocks along front skirt (strictly under z=5.98, no nubs poking above plinth!)
    for sx in (0.48, 7.52):
        lx, ly = s.xy(sx, 5.99)
        s.solid += fbox('iron', 0.10, 0.044, 0.09, lx, ly - 0.014, 0.045, mix=0.22)

    # 5. FOUR `#` NON-COUNTER CORNERS (dark low plinths <= 0.10m, clearly NOT usable counters, NO food!)
    # (0,0)# back-left corner: timber awning corner post tucked back + ceramic water jar
    s.step([(0.0, 0.0, 0), (1.0, 0.0, 0), (1.0, 1.0, 0), (0.0, 1.0, 0)], 0.08, 'woodDark', 'wood')
    s.put(fbox('wood', 0.10, 0.10, 1.02, 0, 0, 0.51, mix=0.10), 0.22, 0.18, 0.08, 0)
    s.put(S.water_jar(0.18, 0.30, 'pot'), 0.62, 0.38, 0.08, 12)
    # (7,0)# back-right corner: main timber awning post + burlap sack + ceramic jar (no food!)
    s.step([(7.0, 0.0, 0), (8.0, 0.0, 0), (8.0, 1.0, 0), (7.0, 1.0, 0)], 0.08, 'woodDark', 'wood')
    s.put(fbox('wood', 0.11, 0.11, 1.08, 0, 0, 0.54, mix=0.10), 7.80, 0.18, 0.08, 0)
    s.put(S.sack(0.76, slot='rope', full='trim'), 7.40, 0.38, 0.08, -18)
    s.put(S.pickle_jar('pot', 0.085, 0.18), 7.66, 0.72, 0.08, 0)
    # (0,5)# front-left corner: low dark timber cart bumper + woven basket & coiled rope (no bowl-like props, <= 0.32m!)
    s.step([(0.0, 5.0, 0), (1.0, 5.0, 0), (1.0, 6.0, 0), (0.0, 6.0, 0)], 0.08, 'woodDark', 'wood')
    s.put(S.basket(0.30, 0.22, 0.13, 'lamp'), 0.40, 5.42, 0.08, 12)
    s.put(S.coil(0.11, 3, 0.018), 0.70, 5.66, 0.08, 0)
    # (7,5)# front-right corner: low dark timber bumper + small gas bottle + anchored wooden push-handles jutting right!
    s.step([(7.0, 5.0, 0), (8.0, 5.0, 0), (8.0, 6.0, 0), (7.0, 6.0, 0)], 0.08, 'woodDark', 'wood')
    s.put(S.gas_bottle('water', 0.38, 0.105), 7.46, 5.44, 0.08, 0)
    s.put(push_handles(length=0.52), 7.98, 5.46, 0.0, 0)

    # 6. SIGNATURE PROPS (100% unobstructed in 667x325 & 844x390!)
    # (A) Twin giant spoked wooden cart wheels on the open RIGHT side of the stall (x = 8.46)
    for wz in (1.75, 4.35):
        wx, wy = s.xy(8.46, wz)
        ax0, ay0 = s.xy(7.96, wz)
        s.solid.append(post('woodDark', (ax0, ay0, 0.45), (wx, wy, 0.45), 0.058, 0.058, Q(8, 6), k=2, mix=0.14))
        s.solid += fbox('iron', 0.036, 0.16, 0.16, ax0 + 0.03, ay0, 0.45, mix=0.20)
        s.put(big_cart_wheel(R=0.45, width=0.072, spokes=8, chock=True), 8.46, wz, 0.0, 0)

    # (B) Giant steaming big soup pot standing signboard pedestal (right alley, tilted toward camera!)
    s.put(soup_sign_stand(), 9.48, 1.55, 0.0, -24)

    # 7. RIGHT & LEFT ALLEY PROPS (cohesive neighborhood vignette inside 844x390; strictly 1 tiny potted plant!)
    s.put(S.stool_stack(3, 'red', 0.25), 9.42, 2.75, 0.0, 14, to='out')
    s.put(S.cooler('water', 0.46, 0.30, 0.30), 9.52, 3.65, 0.0, -8, to='out')
    s.put(S.drink_crates(2, slots=('water', 'gold'), w=0.34, d=0.25, h=0.18), 11.05, 0.85, 0.0, -10, to='out')
    s.put(S.aircon(0.56, 0.36, 0.24), 10.95, 0.14, 0.0, 0, to='out')
    s.put(S.moped('water'), 10.72, 3.05, 0.0, -58, to='out')
    s.put(S.pot_plant('leafy', 1.15, 1, 'pot'), 10.92, 1.78, 0.0, 0, to='out')  # ONLY 1 potted plant!

    # Far-left alley props (x <= -2.8, WAY clear of guest queue at x = -1 and drain grate at -2.25!)
    s.put(S.bicycle('wain'), -2.92, 3.15, 0.0, 12, to='out')
    s.put(S.drink_crates(2, slots=('red', 'water'), w=0.34, d=0.25, h=0.18), -3.15, 0.72, 0.0, 12, to='out')
    s.put(S.gas_bottle('metal', 0.42, 0.105), -2.75, 0.38, 0.0, 0, to='out')

    # Keep s.floor = [] so our seamless poured cement floor shows cleanly with ZERO divider strip!
    s.floor = []
    return s


# ------------------------------------------------------------------ standalone build & QA (accurate 8x6 cameras)
EYES_11 = [
    V(0.0, -6.2, 7.38),   # 844x390 / 852x393 / 932x430 center
    V(0.0, -5.85, 6.98),  # 667x325 center
    V(0.0, -6.65, 7.95),  # 1024x768 tablet
    V(-1.0, -6.2, 7.38),
    V(1.0, -6.2, 7.38),
]


def build_1_1(light):
    from mathutils.bvhtree import BVHTree
    LIGHT[0] = light
    s = shop_1_1()
    g = 14.0
    plane = P_('wall', [(-g, -g, -.001), (g, -g, -.001), (g, g, -.001), (-g, g, -.001)], [(0, 1, 2), (0, 2, 3)], np.tile(V(0, 0, 1), (4, 1)))
    block = [p for p in s.solid + s.out if p.slot not in ('line', 'foam', 'water')]
    bake_ao(block + [plane], s.solid + s.out, Q(80, 128), .42)
    for p in s.glass + s.shade:
        p.ao = np.ones(len(p.v))
    if light:
        V_, F_, b = [], [], 0
        for p in s.solid + s.out:
            V_.append(p.v); F_.append(p.f + b); b += len(p.v)
        tree = BVHTree.FromPolygons(np.vstack(V_).tolist(), np.vstack(F_).tolist())
        # Temporarily swap SH.EYES only during light culling for accurate 8x6 visibility
        old_eyes = SH.EYES
        SH.EYES = EYES_11
        try:
            drawn = SH.on_screen(np.vstack(V_), np.vstack(F_), EYES_11[:3])
        finally:
            SH.EYES = old_eyes
        b = 0
        for p in s.solid + s.out:
            p.drawn = drawn[b:b + len(p.f)]; b += len(p.f)
    out = {}
    tall = lambda p: p.v[:, 2].max() > .60
    for name, ps in (('', [p for p in s.solid if not tall(p)]), ('_walls', [p for p in s.solid if tall(p)]), ('_out', s.out), ('_glass', s.glass), ('_shade', s.shade)):
        done = []
        for p in ps:
            ao = np.clip(p.ao, 0, 1)
            ao = np.ones(len(ao)) if p.slot in SH.DRY else .42 + .58 * ao if light else .25 + .75 * ao
            slot = 'kick' if p.slot == 'shade' else p.slot
            p.color = np.stack([p.mix if name == '_shade' else ao, np.full(len(p.v), SH.SLOTS.index(slot) / 63), p.mix], 1)
            if light and name != '_shade' and len(p.f):
                old_eyes = SH.EYES
                SH.EYES = EYES_11
                try:
                    k = SH.in_sight(p.v, p.f, tree) | getattr(p, 'drawn', False)
                finally:
                    SH.EYES = old_eyes
                if name == '_out' and p.slot in SH.GROUND:
                    c, z = p.v[p.f].mean(1), np.ptp(p.v[p.f][:, :, 2], axis=1)
                    k |= (z < .02) & (c[:, 2] < .05) & (np.abs(c[:, 0]) < 8.5) & (np.abs(c[:, 1]) < 6.0)
                if not k.any():
                    continue
                p.f = p.f[k]
            done.append(p)
        out[name] = SH.weld(done) if done else (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32), np.zeros((0, 3), np.float32), np.zeros((0, 3), np.float32))
    LIGHT[0] = False
    return s, out


def build_standalone(out_dir, fast=False):
    os.makedirs(out_dir, exist_ok=True)
    info = None
    for lite in ((True,) if fast else (False, True)):
        s, res = build_1_1(lite)
        parts, n = [], {}
        for part, (v, f, nn, c) in res.items():
            if len(f) == 0:
                continue
            p = Part(f'shop_1-1{part}', 'body', 'shop', 'shop', '', v, f, nn)
            p.color, p.extras = c, dict(item=p.name)
            parts.append(p)
            n[part[1:] or 'inside'] = len(f)
        if info is None:
            info = dict(
                venue=s.venue,
                map=s.rows,
                places=s.places,
                palette=s.palette,
                cells=[s.W, s.H],
                floor=s.floor,
                door=s.door,
                waist=s.waist,
            )
        info['light' if lite else 'tris'] = n
        write_glb(os.path.join(out_dir, f'1-1{"-lite" if lite else ""}.glb'), parts)
        print('1-1', 'light' if lite else 'fine', n, sum(n.values()), flush=True)
    meta = dict(
        slots=SH.SLOTS,
        palette=SH.PAL,
        blend=SH.BLEND,
        gloss=SH.GLOSS,
        venues={VENUE: SH.VENUES.get(VENUE, {})},
        shops={'1-1': info},
    )
    with open(os.path.join(out_dir, '1-1.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(out_dir, fast=False):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, '1-1.json')))['shops']['1-1']
    W_, H_ = meta['cells']
    qa_info = dict(
        map=meta['map'],
        waist=meta['waist'],
        door=meta['door'],
        zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=False),
    )
    problems = 0
    for lite in ((True,) if fast else (True, False)):
        p = os.path.join(out_dir, f'1-1{"-lite" if lite else ""}.glb')
        if os.path.exists(p):
            line, bad = qa_shops.check((p, '1-1', qa_info, lite))
            print(line, flush=True)
            problems += bad
    print('QA', 'OK' if not problems else f'{problems} PROBLEMS', flush=True)
    return problems


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '1-1')
    fast = bool(os.environ.get('FAST'))
    build_standalone(out, fast=fast)
    if os.environ.get('QA'):
        sys.exit(1 if run_qa(out, fast=fast) else 0)
