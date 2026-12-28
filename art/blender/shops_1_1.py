"""1-1 (第一碗湯 / First Bowl of Soup): wooden alley soup cart parked in front of a neighbor's
closed corrugated steel rolling shutter. Left side (x=0) is COMPLETELY open for guests standing
in the alley (-1, 0..4). Warm natural wood counters with beveled butcher-block edges & paneled
cabinets, curved cream canvas awning with scalloped waves / wood brackets / tie ropes, seamless
poured cement floor (NO divider strip, NO grid checkerboard, NO trench drain!).

Single-screen standalone shop (8x6), built to assets/glb/shops/1-1{,-lite}.glb and 1-1.json.
Budget: <= 14,000 tris (light), <= 75 KB gzipped.

    python3 art/blender/shops_1_1.py [outDir]     # FAST=1 for lite only, QA=1 to run qa_shops
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shop_parts_5 as S
import shopkit as K
from chef_common import Part, bake_ao, write_glb
from dining import LIGHT, P_, Q, T, cap, disc, move, post, rect, skin, slab, solid
from sdf import V, smoothstep, unit
from shop_base import HIGH, Shop, ground
from shopkit import TOP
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

# Warm natural wood + cream canvas + smooth weathered alley cement + cool grey steel shutter backdrop
PAL_11 = dict(
    wall='#dfd6c5',         # neighbor weathered warm stucco facade
    wallDeep='#b7ad9a',
    wain='#aca290',         # concrete alley plinth / curb
    wainB='#c0b7a5',
    wainDeep='#7d7465',
    trim='#f6efde',         # cream canvas stripe A / clean plaque face
    trimDeep='#d5c9ad',
    reveal='#e8dfd0',
    cap='#888072',          # concrete shutter box / wall coping
    capDeep='#5f584d',
    tile='#f1ece0',
    tileB='#e3dccd',
    grout='#b7b0a2',
    brick='#ba8568',        # neighbor alley brick wall
    brickB='#a26e53',
    brickDeep='#7b503b',
    mortar='#d2c4ae',
    kick='#564436',
    cab='#c6925d',          # warm natural honey-cedar wood (原木色)
    cabDeep='#8e6135',
    cabDoor='#d6a470',
    top='#eedbb9',          # pale scrubbed butcher-block wood worktop (quiet under red tomatoes!)
    topDeep='#b8976c',
    knob='#e4b550',
    wood='#aa7340',         # structural timber, wheel felloe, cart chassis, sign beam
    woodDark='#6d4628',     # dark chassis girders, corner bumpers, wheel hub, brackets
    woodPale='#e5c798',     # wheel spokes, bamboo awning rail, steamers, tray frames
    cloth='#e7d5b2',        # cream-oatmeal canvas stripe B (米白帆布棚)
    rope='#c4a673',         # awning tie ropes & coiled hemp rope
    metal='#bcc4c8',        # neighbor closed steel rolling shutter slats (鐵捲門)
    metalDark='#7b858d',    # shutter grooves, tracks, T-bar lock
    iron='#4c4945',         # wheel iron tire hoop, rivets, sign bracket, chains, manhole
    lamp='#c98944',         # warm amber stall hanging lantern shade
    lampDeep='#8e5b2b',
    bulb='#fff2cc',         # glowing bare warm stall bulbs
    pave='#c0bfb9',         # poured alley concrete base A (水泥地)
    paveB='#b2b1ab',        # subtle troweled repair patch / weathered drift
    paveDeep='#8c8a83',     # hairline cement cracks / subtle patch edges
    road='#52575d',         # dark asphalt cross-street at alley intersection (柏油路!)
    roadDeep='#3a3e44',     # dark asphalt wear / curb gutter shadow
    line='#e8e5dc',         # crisp painted intersection road edge line
    pot='#a96444',          # copper-terracotta big soup pot body
    potDeep='#754029',
    red='#cf4c39',          # simmering tomato soup broth / carved tomato emblem
    gold='#e8b853',         # brass rivets, hubcaps, broth sheen
    crisp='#c7823d',        # copper pot rim collar & soup ripple ring
    foam='#f7f3ea',         # wispy curving steam ribbons
    slate='#4a4e4e',        # manhole recessed iron / meter backing
    water='#74a1b2',        # gas cylinder / neighbor pipe / crate accent
    waterDeep='#4f7584',
    leaf='#7ba065',         # single outside potted plant & tomato calyx emblem
    leafDark='#4f7142',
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
    """hollow cylindrical ring around X axis (wheel tire / felloe rim), all faces closed & CCW outward"""
    cx, cy, cz = center
    ang = np.linspace(0.0, math.tau, n, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    hw = width / 2
    out = []
    for i in range(n):
        j = (i + 1) % n
        y0o, z0o = cy + ca[i] * r_out, cz + sa[i] * r_out
        y1o, z1o = cy + ca[j] * r_out, cz + sa[j] * r_out
        y0i, z0i = cy + ca[i] * r_in, cz + sa[i] * r_in
        y1i, z1i = cy + ca[j] * r_in, cz + sa[j] * r_in
        no = (0.0, (ca[i] + ca[j]) * .5, (sa[i] + sa[j]) * .5)
        ni = (0.0, -no[1], -no[2])
        # Subtle plank-joint tone variation on wooden felloe
        t_var = mix + (0.06 if (i % (max(n // 8, 1)) == 0) else 0.0)
        out.append(S.quad(slot, [(cx - hw, y0o, z0o), (cx + hw, y0o, z0o), (cx + hw, y1o, z1o), (cx - hw, y1o, z1o)], no, t_var))
        out.append(S.quad(slot, [(cx + hw, y0i, z0i), (cx - hw, y0i, z0i), (cx - hw, y1i, z1i), (cx + hw, y1i, z1i)], ni, t_var + .14))
        out.append(S.quad(slot, [(cx + hw, y0i, z0i), (cx + hw, y1i, z1i), (cx + hw, y1o, z1o), (cx + hw, y0o, z0o)], (1, 0, 0), t_var * .7))
        out.append(S.quad(slot, [(cx - hw, y1i, z1i), (cx - hw, y0i, z0i), (cx - hw, y0o, z0o), (cx - hw, y1o, z1o)], (-1, 0, 0), t_var * .9))
    return out


def tapered_tube(slot, pts, radii, sides=10, mix=0.04, cap_ends=True):
    """smooth swept circular tube along 3D polyline `pts` with per-point radius `radii` (for wispy steam, handles, ropes!)"""
    P = np.asarray(pts, float)
    R = np.asarray(radii, float)
    m = len(P)
    ang = np.linspace(0.0, math.tau, sides, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    rings = []
    norms = []
    prev_n = None
    for i in range(m):
        if i == 0:
            t = unit((P[1] - P[0])[None])[0]
        elif i == m - 1:
            t = unit((P[-1] - P[-2])[None])[0]
        else:
            t = unit((P[i + 1] - P[i - 1])[None])[0]
        if prev_n is None:
            ref = V(0, 1, 0) if abs(t[1]) < 0.85 else V(1, 0, 0)
            n = unit(np.cross(ref, t)[None])[0]
        else:
            n = prev_n - t * float(prev_n @ t)
            if np.linalg.norm(n) < 1e-4:
                ref = V(0, 1, 0) if abs(t[1]) < 0.85 else V(1, 0, 0)
                n = unit(np.cross(ref, t)[None])[0]
            else:
                n = unit(n[None])[0]
        b = unit(np.cross(t, n)[None])[0]
        prev_n = n
        rn = ca[:, None] * n[None] + sa[:, None] * b[None]
        rings.append(P[i][None] + rn * R[i])
        norms.append(rn)
    out = [skin(slot, rings, norms, mix=mix, loop=True)]
    if cap_ends:
        t0 = unit((P[0] - P[1])[None])[0]
        t1 = unit((P[-1] - P[-2])[None])[0]
        out.append(P_(slot, rings[0], [(0, i + 1, i) for i in range(1, sides - 1)], np.tile(t0, (sides, 1)), mix + 0.08))
        out.append(P_(slot, rings[-1], [(0, i, i + 1) for i in range(1, sides - 1)], np.tile(t1, (sides, 1)), mix))
    return out


def smooth_rivet(slot, cx, cy, cz, r=0.011, normal=(0, -1, 0)):
    """tiny domed rivet head protruding slightly along `normal`"""
    nx, ny, nz = normal
    if abs(nx) > 0.5:
        return post(slot, (cx, cy, cz), (cx + nx * r * 0.85, cy, cz), r, r * 0.55, 8, k=2, mix=0.12)
    if abs(ny) > 0.5:
        return post(slot, (cx, cy, cz), (cx, cy + ny * r * 0.85, cz), r, r * 0.55, 8, k=2, mix=0.12)
    return post(slot, (cx, cy, cz), (cx, cy, cz + nz * r * 0.85), r, r * 0.55, 8, k=2, mix=0.12)


# ------------------------------------------------------------------ signature prop 1: 32-sided giant spoked wooden cart wheel (大木輪)
def big_cart_wheel(R=0.45, width=0.084, spokes=8, chock=True):
    """chunky 32-sided vinyl-toy spoked wooden wheel upright in YZ plane (hub axis along X), resting on z=0.
    3 layers: silhouette, iron tire hoop + wood felloe + tapered lathe spokes + hub rings, 12 domed iron rivets & chock wedges."""
    n = 32  # strictly >= 24 even in light version!
    tire_in = R - 0.026
    felloe_in = R - 0.088
    parts = []
    # Layer 1+2: Outer dark-iron tire hoop + warm cedar felloe rim
    parts += cyl_ring('iron', R, tire_in, width + 0.010, n, mix=0.14, center=(0, 0, R))
    parts += cyl_ring('wood', tire_in + 0.002, felloe_in, width, n, mix=0.05, center=(0, 0, R))
    # Subtle brass inner accent trim ring on outer face
    parts += cyl_ring('woodDark', felloe_in + 0.008, felloe_in - 0.002, width + 0.006, 28, mix=0.18, center=(0, 0, R))
    # Layer 3: 12 iron tire rivets studding outer face (+X and -X)
    for i in range(12):
        a = i * math.tau / 12
        ry = math.cos(a) * (tire_in + 0.012)
        rz = R + math.sin(a) * (tire_in + 0.012)
        parts.append(smooth_rivet('gold', width * 0.5 + 0.005, ry, rz, r=0.012, normal=(1, 0, 0)))
        parts.append(smooth_rivet('gold', -width * 0.5 - 0.005, ry, rz, r=0.012, normal=(-1, 0, 0)))
    # 8 lathe-turned tapered wooden spokes with collared shoulder rings
    for i in range(spokes):
        a = i * math.tau / spokes + math.pi / spokes
        cy, cz = math.cos(a), math.sin(a)
        p0 = (0.0, cy * 0.092, R + cz * 0.092)
        pm = (0.0, cy * 0.220, R + cz * 0.220)
        p1 = (0.0, cy * (felloe_in + 0.014), R + cz * (felloe_in + 0.014))
        parts.append(post('woodPale', p0, pm, 0.032, 0.025, 10, k=2, mix=0.04 + 0.05 * (i % 2)))
        parts.append(post('woodPale', pm, p1, 0.025, 0.019, 10, k=2, mix=0.08 + 0.05 * (i % 2)))
        # Dark wood collar ring near rim joint
        pc0 = (0.0, cy * (felloe_in - 0.012), R + cz * (felloe_in - 0.012))
        pc1 = (0.0, cy * (felloe_in + 0.006), R + cz * (felloe_in + 0.006))
        parts.append(post('woodDark', pc0, pc1, 0.026, 0.026, 10, k=2, mix=0.16))
    # Smooth 24-sided hub barrel + iron clamping bands + brass hubcap + linchpin
    parts.append(post('woodDark', (-0.084, 0, R), (0.084, 0, R), 0.114, 0.114, 24, k=2, mix=0.12))
    parts.append(post('iron', (-0.092, 0, R), (-0.070, 0, R), 0.094, 0.094, 24, k=2, mix=0.16))
    parts.append(post('iron', (0.070, 0, R), (0.092, 0, R), 0.094, 0.094, 24, k=2, mix=0.16))
    parts.append(post('gold', (-0.128, 0, R), (0.128, 0, R), 0.052, 0.052, 24, k=2, mix=0.03))
    parts.append(post('iron', (0.112, 0, R - 0.068), (0.112, 0, R + 0.068), 0.010, 0.010, 8, k=2, mix=0.20))
    # Solid outward-normal triangular wooden wheel chock wedges
    if chock:
        hw = (width + 0.048) * 0.5
        for sy in (-1, 1):
            y_in = sy * (R * 0.42)
            y_out = sy * (R * 0.72)
            z_h = 0.092
            if sy > 0:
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


# ------------------------------------------------------------------ signature prop 2: hanging steaming big soup pot signboard (掛在攤車上的冒煙大湯鍋招牌)
def steam_wisp(origin=(0, 0, 0), scale=1.0, phase=0.0):
    """soft, plump, dreamy cartoon-steam cloud trail (ONE gentle swirling S-plume + 2 detached round puffs;
    zero sharp claws, zero V-shaped crossing bunny ears!)"""
    ox, oy, oz = origin
    t = np.linspace(0.0, 1.0, 18)
    xs = ox + (np.sin(t * math.pi * 1.6 + phase) * 0.032) * scale
    ys = oy + (np.cos(t * math.pi * 1.1 + phase) * 0.012) * scale
    zs = oz + (t * 0.16) * scale
    rs = (0.026 + 0.020 * np.sin(t * math.pi) ** 0.5) * scale
    out = tapered_tube('foam', np.c_[xs, ys, zs], rs, sides=16, mix=0.01, cap_ends=True)
    # Soft puffy rounded clouds at base, mid, top & two cute floating detached puffs above
    out.append(S.blob('foam', (xs[0], ys[0], zs[0] + 0.01 * scale), (rs[0] * 1.18, rs[0] * 1.02, rs[0] * 0.96), 14, 8, low=-0.95, mix=0.01))
    out.append(S.blob('foam', (xs[9], ys[9], zs[9]), (rs[9] * 1.25, rs[9] * 1.05, rs[9] * 1.05), 14, 8, low=-0.95, mix=0.01))
    out.append(S.blob('foam', (xs[-1], ys[-1], zs[-1] + 0.01 * scale), (rs[-1] * 1.32, rs[-1] * 1.08, rs[-1] * 1.10), 14, 8, low=-0.95, mix=0.01))
    out.append(S.blob('foam', (ox + 0.055 * scale, oy, oz + 0.22 * scale), (0.032 * scale, 0.026 * scale, 0.026 * scale), 14, 8, low=-0.95, mix=0.01))
    out.append(S.blob('foam', (ox - 0.038 * scale, oy + 0.01 * scale, oz + 0.27 * scale), (0.023 * scale, 0.020 * scale, 0.020 * scale), 14, 8, low=-0.95, mix=0.01))
    return out


def sculpted_soup_pot(r=0.22, h=0.22, with_lid=True, with_steam=True):
    """thick hollow 28-sided copper-terracotta soup pot with rolled rim lip, riveted loop handles,
    propped domed lid with wooden finial knob, recessed simmering tomato soup broth, and wispy rising steam ribbons!
    Note: S.lathe expects profile points ordered TOP -> BOTTOM (outer wall) so normals face strictly OUTWARD!"""
    m = 32  # >= 24 ultra-smooth!
    out = []
    # Hollow thick pot body (inner throat bottom->top, rolled rim lip, outer belly top->bottom!)
    prof = [
        (r * 0.85, h * 0.78),
        (r * 0.87, h * 0.95),
        (r * 0.96, h * 1.02),
        (r * 1.08, h * 1.00),
        (r * 1.06, h * 0.92),
        (r * 0.95, h * 0.82),
        (r * 0.99, h * 0.48),
        (r * 0.88, h * 0.16),
        (r * 0.56, 0.0),
    ]
    out.append(S.lathe('pot', prof, m, (0, 0, 0), mix=lambda v: 0.05 + 0.35 * smoothstep(h * 0.55, 0.0, v[:, 2])))
    # Brass/copper decorative belly hoop around the pot (top -> bottom!)
    out.append(S.lathe('crisp', [(r * 0.998, h * 0.56), (r * 0.998, h * 0.44)], m, (0, 0, 0), mix=0.08))
    # Dark iron bottom base ring (top -> bottom!)
    out.append(S.lathe('iron', [(r * 0.62, 0.028), (r * 0.55, 0.0)], m, (0, 0, 0), mix=0.20))
    # Solid recessed tomato soup broth surface (湯面) + concentric ripple rings + floating herb specks
    bz = h * 0.84
    out.append(cap('red', np.c_[disc(r * 0.86, m)(0)[0], np.full(m, bz)], (0, 0, 1), 0.03))
    out.append(S.ring2('crisp', (0, 0), r * 0.58, 0.011, bz + 0.0025, n=28, mix=0.02))
    out.append(S.ring2('gold', (0, 0), r * 0.28, 0.009, bz + 0.0035, n=24, mix=0.0))
    for hx, hy, hr in ((-r * 0.34, r * 0.24, r * 0.062), (r * 0.26, -r * 0.22, r * 0.052), (r * 0.06, r * 0.40, r * 0.044)):
        out.append(cap('leafDark', np.c_[disc(hr, 12, at=(hx, hy))(0)[0], np.full(12, bz + 0.004)], (0, 0, 1), 0.05))
    # Twin sturdy curved iron loop pot handles (鍋耳) with mounting plates & brass rivets
    for sx in (-1, 1):
        plate_x = sx * (r * 0.96)
        out += fbox('iron', 0.022, r * 0.46, h * 0.22, plate_x, 0.0, h * 0.62, mix=0.18)
        for ry in (-r * 0.16, r * 0.16):
            out.append(smooth_rivet('gold', plate_x + sx * 0.011, ry, h * 0.62, r=0.009, normal=(sx, 0, 0)))
        loop = [
            (plate_x, -r * 0.18, h * 0.62),
            (plate_x + sx * 0.078, -r * 0.16, h * 0.66),
            (plate_x + sx * 0.095, 0.0, h * 0.72),
            (plate_x + sx * 0.078, r * 0.16, h * 0.66),
            (plate_x, r * 0.18, h * 0.62),
        ]
        out += tapered_tube('iron', loop, [0.015] * 5, sides=8, mix=0.16, cap_ends=False)
    # Slightly propped domed pot lid (鍋蓋) resting off-center on the rim so BOTH lid & soup broth show!
    if with_lid:
        lid_parts = [
            S.lathe('crisp', [(0, h * 0.26), (r * 0.34, h * 0.24), (r * 0.74, h * 0.15), (r * 0.96, h * 0.03), (r * 0.99, 0.0), (r * 0.92, -0.01)], m, (0, 0, 0), mix=0.06),
            S.lathe('iron', [(r * 0.995, 0.014), (r * 0.995, 0.0), (r * 0.92, 0.0)], m, (0, 0, 0), mix=0.18),
            post('woodDark', (0, 0, h * 0.25), (0, 0, h * 0.36), 0.018, 0.024, 14, k=2, mix=0.14),
            S.blob('wood', (0, 0, h * 0.40), (0.044, 0.044, 0.032), 20, 8, low=-0.5, mix=0.06),
        ]
        ax = math.radians(-28)
        ay = math.radians(24)
        Rx = np.array([[1., 0., 0.], [0., math.cos(ax), -math.sin(ax)], [0., math.sin(ax), math.cos(ax)]])
        Ry = np.array([[math.cos(ay), 0., math.sin(ay)], [0., 1., 0.], [-math.sin(ay), 0., math.cos(ay)]])
        out += move(lid_parts, Ry @ Rx, (r * 0.28, r * 0.26, h * 1.05))
    # Graceful soft swirling steam plume rising cleanly from the broth (ONE plump curl + detached round puffs!)
    if with_steam:
        out += steam_wisp((-r * 0.06, -r * 0.05, bz + 0.035), scale=(r / 0.22) * 1.0, phase=0.25)
    return out


def hanging_soup_pot_bracket():
    """cantilevered timber & wrought-iron hanging sign arm bolted DIRECTLY onto the cart's back-right post (7,0)#,
    suspending the sculpted thick steaming soup pot signboard FORWARD of the arm so ZERO steam clips the wood beam,
    with wide outer iron suspension chains (clear of pot rim & handles!)."""
    out = []
    # Vertical iron collar & riveted gusset plate bolted tightly onto the post (x=0)
    out += fbox('iron', 0.045, 0.145, 0.24, 0.012, 0.0, 0.86, mix=0.18)
    for rz in (0.79, 0.93):
        out.append(smooth_rivet('gold', 0.036, -0.045, rz, r=0.010, normal=(1, 0, 0)))
        out.append(smooth_rivet('gold', 0.036, 0.045, rz, r=0.010, normal=(1, 0, 0)))
    # Heavy horizontal cantilevered timber sign arm extending rightward at h=1.04m, BEHIND (y=+0.12) pot center!
    out += fbox('wood', 1.16, 0.092, 0.082, 0.56, 0.12, 1.04, mix=0.08)
    out += fbox('woodDark', 0.070, 0.112, 0.100, 1.14, 0.12, 1.04, mix=0.14)
    # Sturdy diagonal timber knee-brace tying arm back into lower post at h=0.56m
    out.append(post('woodDark', (0.0, 0.04, 0.56), (0.66, 0.12, 1.02), 0.034, 0.034, 8, k=2, mix=0.16))
    out += fbox('iron', 0.045, 0.130, 0.12, 0.012, 0.0, 0.56, mix=0.18)
    # Wide twin iron suspension chains (±0.35m -> completely clear of pot body, handles & steam!)
    pot_x, pot_y = 0.72, -0.18
    chain_y = pot_y + 0.02
    for sx in (-0.35, 0.35):
        cx = pot_x + sx
        out += fbox('iron', 0.040, 0.30, 0.034, cx, -0.02, 1.04, mix=0.18)
        out.append(smooth_rivet('gold', cx, chain_y, 1.058, r=0.011, normal=(0, 0, 1)))
        # Chain rod + 6 tactile oval link collars
        out.append(post('iron', (cx, chain_y, 1.02), (cx, chain_y, 0.44), 0.010, 0.010, 10, k=2, mix=0.18))
        for lz in np.linspace(0.50, 0.94, 6):
            out.append(S.blob('iron', (cx, chain_y, float(lz)), (0.018, 0.014, 0.024), 10, 6, low=-0.6, mix=0.20))
        out += fbox('gold', 0.048, 0.048, 0.032, cx, chain_y, 1.01, mix=0.08)
        out += fbox('iron', 0.052, 0.052, 0.028, cx, chain_y, 0.44, mix=0.18)
    # Curved wood cradle beam & thick 32-sided wooden disc backing (pot sits cleanly IN FRONT & BELOW beam!)
    out += fbox('woodDark', 0.78, 0.24, 0.048, pot_x, pot_y, 0.40, mix=0.14)
    out.append(post('wood', (pot_x, pot_y, 0.42), (pot_x, pot_y, 0.46), 0.34, 0.32, 32, k=2, mix=0.06))
    out.append(post('trim', (pot_x, pot_y, 0.458), (pot_x, pot_y, 0.474), 0.29, 0.29, 32, k=2, mix=0.02))
    out += move(sculpted_soup_pot(r=0.22, h=0.22, with_lid=True, with_steam=True), t=(pot_x, pot_y, 0.474))
    return out


# ------------------------------------------------------------------ carved 3D signboard plaques (NO flat red/yellow blocks, NO text!)
def carved_bowl_icon(r=0.085):
    """flat-backed sculpted 3D soup bowl icon facing -Y"""
    out = []
    # Cream medallion disc (24 sides)
    out.append(post('trim', (0, 0.01, 0), (0, -0.012, 0), r * 1.15, r * 1.15, 24, k=2, mix=0.02))
    # Curved ceramic bowl half-profile
    bowl_pts = [(-r * 0.72, -0.026, r * 0.05), (-r * 0.58, -0.026, -r * 0.42), (-r * 0.32, -0.026, -r * 0.64),
                (r * 0.32, -0.026, -r * 0.64), (r * 0.58, -0.026, -r * 0.42), (r * 0.72, -0.026, r * 0.05)]
    out.append(P_('woodPale', bowl_pts, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)], [V(0, -1, 0)] * 6, 0.05))
    # Bowl rim bar & foot ring
    out += fbox('wood', r * 1.56, 0.022, 0.024, 0, -0.028, r * 0.08, mix=0.08)
    out += fbox('woodDark', r * 0.70, 0.022, 0.024, 0, -0.028, -r * 0.66, mix=0.14)
    # Broth red top sliver & tilted wooden spoon handle
    out += fbox('red', r * 1.24, 0.024, 0.032, 0, -0.030, r * 0.14, mix=0.04)
    out.append(post('gold', (r * 0.18, -0.032, r * 0.10), (r * 0.54, -0.032, r * 0.62), 0.012, 0.010, 8, k=2, mix=0.06))
    # Delicate little sculpted steam wave above bowl
    t = np.linspace(0, 1, 7)
    out += tapered_tube('foam', np.c_[-r * 0.18 + np.sin(t * 4.5) * 0.014, np.full(7, -0.034), r * 0.25 + t * r * 0.55], 0.008 + 0.004 * np.sin(t * math.pi), sides=6, mix=0.02)
    return out


def carved_tomato_icon(r=0.085):
    """flat-backed sculpted 3D carved tomato icon facing -Y (emblem on wooden sign, NOT a pickup tomato!)"""
    out = []
    out.append(post('trim', (0, 0.01, 0), (0, -0.012, 0), r * 1.15, r * 1.15, 24, k=2, mix=0.02))
    out.append(S.blob('red', (0, -0.026, -r * 0.08), (r * 0.70, 0.030, r * 0.58), 20, 10, low=-0.85, mix=0.04))
    # Star calyx leaves + stem
    for a in (-0.8, 0.0, 0.8):
        out.append(post('leaf', (0, -0.044, r * 0.42), (math.sin(a) * r * 0.46, -0.040, r * 0.42 + math.cos(a) * r * 0.22 - r * 0.12), 0.014, 0.006, 6, k=2, mix=0.05))
    out.append(post('leafDark', (0, -0.042, r * 0.40), (r * 0.06, -0.042, r * 0.66), 0.012, 0.010, 8, k=2, mix=0.10))
    return out


def shutter_wood_signboard():
    """rich framed rustic wooden signboard mounted behind the cart (z=0.50..0.78, facing -Y — 100% BELOW awning valance!),
    featuring 3 REAL sculpted 3D graphic emblems: Soup Bowl | Steaming Soup Pot | Tomato (zero text, zero flat blocks!)."""
    out = []
    # Main heavy carved wood board with mitered frame trim & brass corner rivets
    out += fbox('woodDark', 2.52, 0.050, 0.28, 0, -0.025, 0.64, mix=0.14)
    out += fbox('wood', 2.38, 0.042, 0.22, 0, -0.044, 0.64, mix=0.06)
    for sx in (-1.18, 1.18):
        for sz in (0.54, 0.74):
            out.append(smooth_rivet('gold', sx, -0.062, sz, r=0.011, normal=(0, -1, 0)))
    # Vertical wood divider bars between the 3 graphic plaques
    for sx in (-0.44, 0.44):
        out += fbox('woodDark', 0.036, 0.030, 0.22, sx, -0.064, 0.64, mix=0.16)
    # 3 real sculpted 3D emblems (Soup Bowl | Mini Pot | Tomato)
    out += move(carved_bowl_icon(r=0.082), t=(-0.82, -0.068, 0.64))
    cp = []
    cp.append(post('trim', (0, 0.01, 0), (0, -0.012, 0), 0.102, 0.102, 24, k=2, mix=0.02))
    cp.append(S.blob('pot', (0, -0.028, -0.014), (0.068, 0.034, 0.044), 20, 10, low=-0.8, mix=0.08))
    cp += fbox('crisp', 0.146, 0.030, 0.016, 0, -0.030, 0.022, mix=0.06)
    cp += fbox('red', 0.124, 0.028, 0.018, 0, -0.032, 0.036, mix=0.04)
    for sx in (-0.078, 0.078):
        cp += fbox('iron', 0.020, 0.022, 0.024, sx, -0.030, -0.004, mix=0.18)
    for ph, dx in ((0.3, -0.024), (2.2, 0.022)):
        t = np.linspace(0, 1, 7)
        cp += tapered_tube('foam', np.c_[dx + np.sin(t * 4.5 + ph) * 0.010, np.full(7, -0.034), 0.044 + t * 0.056], 0.006 + 0.003 * np.sin(t * math.pi), sides=6, mix=0.02)
    out += move(cp, t=(0.0, -0.068, 0.635))
    out += move(carved_tomato_icon(r=0.082), t=(0.82, -0.068, 0.64))
    return out


def hanging_paddle_menu(n=3):
    """wooden peg rail holding carved wooden hanging menu paddles with little sculpted bowl/dot icons (NO text, NO bare stripes!)"""
    out = []
    rw = n * 0.175 + 0.08
    out += fbox('woodDark', rw, 0.026, 0.034, 0, -0.013, 0.18, mix=0.14)
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.175
        out.append(smooth_rivet('gold', x, -0.026, 0.18, r=0.009, normal=(0, -1, 0)))
        out.append(post('rope', (x, -0.024, 0.18), (x, -0.024, 0.13), 0.004, 0.004, 6, k=2))
        sl = 'woodPale' if i % 2 == 0 else 'trim'
        out += fbox(sl, 0.125, 0.018, 0.20, x, -0.020, 0.02, mix=0.05)
        out += fbox('wood', 0.135, 0.022, 0.018, x, -0.020, 0.12, mix=0.08)
        # Cute sculpted miniature bowl/tomato dot graphic on each wood paddle
        if i == 0:
            out.append(S.blob('red', (x, -0.030, 0.03), (0.034, 0.010, 0.028), 14, 6, low=-0.8, mix=0.04))
            out.append(post('leaf', (x, -0.032, 0.056), (x + 0.01, -0.032, 0.072), 0.006, 0.004, 6, k=2))
        elif i == 1:
            out += fbox('pot', 0.070, 0.010, 0.034, x, -0.030, 0.01, mix=0.08)
            out += fbox('red', 0.062, 0.010, 0.012, x, -0.032, 0.032, mix=0.04)
        else:
            out.append(S.blob('crisp', (x, -0.030, 0.025), (0.032, 0.010, 0.032), 14, 6, low=-0.8, mix=0.06))
    return out


# ------------------------------------------------------------------ curved cream canvas awning with waves, brackets & tie ropes
def awning_canopy_curved(w, depth=0.28, drop=0.16, stripes=16, slots=('trim', 'cloth'), accent='woodPale'):
    """curved sagging cream canvas awning extending toward -Y from wall at y=0, top z=0:
    - smooth catenary curve roof (5 longitudinal segments!)
    - gentle transverse fabric sag between ribs
    - rounded semicircular wave valance (10 arc segments per scallop, facing both -Y and +Y!)
    - bamboo front rail with iron end-caps
    - visible dark-wood wall brackets underneath & curving rope tie-downs!"""
    out = []
    sw = w / stripes
    ny_segs = 5
    # Catenary droop roof profile (y from 0 -> -depth, z from 0 -> -drop with graceful sag!)
    ys = np.linspace(0.0, -depth, ny_segs + 1)
    u = np.linspace(0.0, 1.0, ny_segs + 1)
    zs = -drop * u - 0.036 * np.sin(u * math.pi)
    for i in range(stripes):
        x0 = -w / 2 + i * sw
        x1 = x0 + sw
        sl = slots[i % len(slots)]
        # Slight alternating seam ridge + deeper cloth drape fold!
        dip0 = 0.018 if i % 2 == 0 else 0.004
        for j in range(ny_segs):
            sag0 = dip0 * math.sin(u[j] * math.pi)
            sag1 = dip0 * math.sin(u[j + 1] * math.pi)
            p00 = (x0, ys[j], zs[j] - sag0)
            p10 = (x1, ys[j], zs[j] - sag0)
            p11 = (x1, ys[j + 1], zs[j + 1] - sag1)
            p01 = (x0, ys[j + 1], zs[j + 1] - sag1)
            dy, dz = ys[j + 1] - ys[j], (zs[j + 1] - sag1) - (zs[j] - sag0)
            n_top = unit(V(0, dz, -dy)[None])[0]
            if n_top[2] < 0:
                n_top = -n_top
            out.append(S.quad(sl, [p00, p10, p11, p01], n_top, 0.03 if i % 2 == 0 else 0.14))
            # Underside fabric sheet offset 0.012m down (zero flicker!)
            out.append(S.quad('trimDeep', [(x1, ys[j], zs[j] - sag0 - 0.012), (x0, ys[j], zs[j] - sag0 - 0.012), (x0, ys[j + 1], zs[j + 1] - sag1 - 0.012), (x1, ys[j + 1], zs[j + 1] - sag1 - 0.012)], -n_top, 0.24))
        # Rounded semicircular wave valance (明顯的波浪邊, 8 smooth segments per wave!)
        vh_top = -drop
        vh_band = 0.038
        wave_r = sw * 0.5
        wave_h = 0.068
        arc_n = 8
        th = np.linspace(math.pi, math.tau, arc_n + 1)
        xm = (x0 + x1) * 0.5
        # Upper flat valance band
        out.append(S.quad(sl, [(x0, -depth, vh_top - vh_band), (x1, -depth, vh_top - vh_band), (x1, -depth, vh_top), (x0, -depth, vh_top)], (0, -1, 0), 0.06 if i % 2 == 0 else 0.15))
        out.append(S.quad('trimDeep', [(x1, -depth + 0.010, vh_top - vh_band), (x0, -depth + 0.010, vh_top - vh_band), (x0, -depth + 0.010, vh_top), (x1, -depth + 0.010, vh_top)], (0, 1, 0), 0.25))
        # Accent stitched seam ribbon across valance
        out.append(S.quad(accent, [(x0, -depth - 0.004, vh_top - vh_band + 0.004), (x1, -depth - 0.004, vh_top - vh_band + 0.004), (x1, -depth - 0.004, vh_top - vh_band + 0.018), (x0, -depth - 0.004, vh_top - vh_band + 0.018)], (0, -1, 0), 0.06))
        # Smooth rounded scalloped wave bottom (front -Y + back +Y)
        pts_f = [(xm, -depth, vh_top - vh_band)] + [(xm + math.cos(a) * wave_r, -depth, vh_top - vh_band + math.sin(a) * wave_h) for a in th]
        pts_b = [(xm, -depth + 0.010, vh_top - vh_band)] + [(xm + math.cos(a) * wave_r, -depth + 0.010, vh_top - vh_band + math.sin(a) * wave_h) for a in th]
        out.append(P_(sl, pts_f, [(0, k, k + 1) for k in range(1, arc_n + 1)], [V(0, -1, 0)] * len(pts_f), 0.08 if i % 2 == 0 else 0.18))
        out.append(P_('trimDeep', pts_b, [(0, k + 1, k) for k in range(1, arc_n + 1)], [V(0, 1, 0)] * len(pts_b), 0.26))
    # Bamboo front stiffening rail cleanly tucked underneath valance (-depth + 0.045, zero flicker!)
    out.append(post('woodPale', (-w / 2 - 0.03, -depth + 0.045, -drop - 0.030), (w / 2 + 0.03, -depth + 0.045, -drop - 0.030), 0.016, 0.016, 12, k=2, mix=0.06))
    # Iron end-cap collars on bamboo bar
    for sx in (-w / 2 - 0.025, w / 2 + 0.025):
        out.append(post('iron', (sx - 0.014, -depth + 0.045, -drop - 0.030), (sx + 0.014, -depth + 0.045, -drop - 0.030), 0.020, 0.020, 10, k=2, mix=0.18))
    # Heavy dark-wood top wall mounting cleat with rivets
    out += fbox('woodDark', w + 0.05, 0.044, 0.046, 0.0, -0.016, 0.012, mix=0.14)
    # Visible dark-wood awning support arms (支架) tucked STRICTLY UNDER canvas (no poking through cloth!)
    n_arms = max(int(round(w / 1.45)), 2)
    for k in range(n_arms + 1):
        ax = -w / 2 + 0.08 + (w - 0.16) * (k / n_arms)
        out.append(post('woodDark', (ax, -0.01, -0.25), (ax, -depth + 0.055, -drop - 0.036), 0.022, 0.020, 8, k=2, mix=0.16))
        out += fbox('iron', 0.052, 0.026, 0.052, ax, -0.015, -0.25, mix=0.20)
    # Visible curving rope tie-downs (綁繩) across brackets & corners wrapping bamboo bar!
    rope_xs = np.linspace(-w / 2 + 0.14, w / 2 - 0.14, max(n_arms + 1, 3))
    for sx in rope_xs:
        out.append(post('rope', (sx - 0.016, -depth + 0.045, -drop - 0.030), (sx + 0.016, -depth + 0.045, -drop - 0.030), 0.022, 0.022, 10, k=2, mix=0.08))
        rope_pts = [
            (sx, -depth + 0.045, -drop - 0.030),
            (sx * 0.992, -depth * 0.62, -drop - 0.130),
            (sx * 0.988, -0.03, -0.22),
        ]
        out += tapered_tube('rope', rope_pts, [0.012, 0.011, 0.012], sides=8, mix=0.10)
    return out


# ------------------------------------------------------------------ neighbor rolling steel shutter (鄰居鐵捲門)
def rolling_shutter(w, h=1.96, slats=18):
    """closed corrugated steel rolling shutter facing -Y, recessed inside concrete piers"""
    out = []
    out.append(S.quad('metalDark', [(-w / 2, 0.0, 0.0), (w / 2, 0.0, 0.0), (w / 2, 0.0, h), (-w / 2, 0.0, h)], (0, -1, 0), 0.25))
    sh = (h - 0.08) / slats
    for i in range(slats):
        z0 = 0.08 + i * sh
        z1 = z0 + sh * 0.84
        tone = 0.04 if i % 2 == 0 else 0.18
        out.append(S.quad('metal', [(-w / 2 + 0.03, -0.022, z0), (w / 2 - 0.03, -0.022, z0), (w / 2 - 0.03, -0.022, z1), (-w / 2 + 0.03, -0.022, z1)], (0, -1, 0), tone))
        out.append(S.quad('metalDark', [(-w / 2 + 0.03, -0.022, z1), (w / 2 - 0.03, -0.022, z1), (w / 2 - 0.03, 0.0, z0 + sh), (-w / 2 + 0.03, 0.0, z0 + sh)], (0, -0.7, 0.7), 0.30))
    out += fbox('metalDark', w - 0.02, 0.046, 0.086, 0, -0.023, 0.043, mix=0.22)
    out += fbox('iron', 0.22, 0.026, 0.036, 0, -0.048, 0.16, mix=0.20)
    for sx in (-w / 2 + 0.015, w / 2 - 0.015):
        out += fbox('capDeep', 0.056, 0.058, h, sx, -0.024, h / 2, mix=0.18)
    out += fbox('cap', w + 0.06, 0.22, 0.34, 0, -0.08, h + 0.17, mix=0.14)
    return out


# ------------------------------------------------------------------ poured cement floor (NO grid checkerboard, NO trench drain!)
def poured_cement_floor(s):
    """continuous hand-troweled concrete slab covering (-7.5..15.5, -4.5..9.5) with gentle organic mottling,
    soft feathered troweled stains/repair patches (NO hard pentagon stickers!), and ultra-subtle organic
    multi-segment hairline cement cracks (NO ruler zigzags, NO grid lines, NO borders!)."""
    nx, ny = 40, 26
    xs = np.linspace(-7.5, 15.5, nx + 1)
    zs = np.linspace(-4.5, 9.5, ny + 1)
    # Feathered patch centers (cx, cz, rx, rz, strength) — blended smoothly via vertex colors (zero hard edge!)
    blots = [
        (1.9, 2.85, 0.95, 0.72, 0.22),
        (5.6, 3.95, 0.85, 0.65, 0.20),
        (-1.35, 4.10, 0.80, 0.68, 0.22),
        (9.35, 2.90, 0.90, 0.70, 0.18),
        (4.1, 1.85, 1.10, 0.60, 0.14),
    ]
    verts, norms, mixes = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, z = xs[i], zs[j]
            wx, wy = s.xy(x, z)
            m = (0.12
                 + 0.10 * math.sin(x * 0.58 + z * 0.37)
                 + 0.07 * math.cos(x * 1.12 - z * 0.84)
                 + 0.04 * math.sin(x * 2.15 + z * 1.85))
            # Smooth feathered troweled repair patches (soft organic concrete color drift!)
            for bx_, bz_, rx, rz, st in blots:
                dd = ((x - bx_) / rx) ** 2 + ((z - bz_) / rz) ** 2
                if dd < 1.8:
                    m += st * math.exp(-dd * 1.7)
            dist_in = max(abs(x - 4.0) - 3.6, abs(z - 3.0) - 2.6, 0.0)
            m = float(np.clip(m + 0.05 * min(dist_in, 2.0), 0.0, 0.66))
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

    # Ultra-subtle organic curved hairline cement fissures (smooth multi-segment arcs, tiny width, soft contrast!)
    def soft_crack(x0, z0, length, angle, seed, branch=False):
        rng = np.random.default_rng(seed)
        pts = [(x0, z0)]
        a = angle
        steps = 12
        for _ in range(steps):
            a += float(rng.uniform(-0.32, 0.32))
            pts.append((pts[-1][0] + math.cos(a) * (length / steps), pts[-1][1] + math.sin(a) * (length / steps)))
        s.out.append(S.line('paveDeep', [s.xy(x, z) for x, z in pts], 0.0065, 0.0004, 0.22))
        if branch:
            bx_, bz_ = pts[steps // 2]
            ba = a + 0.65
            bpts = [(bx_, bz_)]
            for _ in range(5):
                ba += float(rng.uniform(-0.28, 0.28))
                bpts.append((bpts[-1][0] + math.cos(ba) * (length * 0.05), bpts[-1][1] + math.sin(ba) * (length * 0.05)))
            s.out.append(S.line('paveDeep', [s.xy(x, z) for x, z in bpts], 0.0045, 0.0004, 0.18))

    soft_crack(2.4, 2.2, 1.05, 0.42, 11, branch=True)
    soft_crack(5.2, 3.6, 0.85, -0.58, 22, branch=False)
    soft_crack(-1.65, 2.35, 0.78, 1.18, 33, branch=True)
    soft_crack(9.05, 2.85, 0.70, 0.25, 44, branch=False)


def manhole_cover_round(r=0.18):
    """smaller, lighter weathered cast-iron round alley manhole cover sitting FLUSH on the cement ground"""
    m = 32  # >= 24!
    out = [
        cap('wain', np.c_[disc(r, m)(0)[0], np.full(m, 0.0014)], (0, 0, 1), 0.28),
        S.ring2('paveDeep', (0, 0), r * 0.88, 0.011, 0.0024, n=m, mix=0.18),
        S.ring2('paveDeep', (0, 0), r * 0.52, 0.007, 0.0024, n=28, mix=0.20),
    ]
    for d in (-0.07, -0.025, 0.025, 0.07):
        span = math.sqrt(max(0.0, (r * 0.78) ** 2 - d * d))
        out.append(S.line('paveDeep', [(-span, d), (span, d)], 0.006, 0.0020, 0.22))
        out.append(S.line('paveDeep', [(d, -span), (d, span)], 0.006, 0.0020, 0.22))
    for sx in (-r * 0.66, r * 0.66):
        out.append(cap('cap', np.c_[rect(0.024, 0.012, 0.003, 1, at=(sx, 0))(0)[0], np.full(8, 0.0028)], (0, 0, 1), 0.24))
    return out


def drain_grate_compact(w=0.44, d=0.26):
    """compact roadside cast-iron slotted storm drain grate tucked against curb/wall (水溝蓋, NOT a floor divider!)"""
    out = fbox('paveDeep', w + 0.03, d + 0.03, 0.006, 0, 0, 0.001, mix=0.26)
    out += fbox('metalDark', w, d, 0.008, 0, 0, 0.002, mix=0.18)
    for ox in np.linspace(-w * 0.40, w * 0.40, 7):
        out += fbox('slate', 0.026, d - 0.04, 0.006, float(ox), 0, 0.0045, mix=0.24)
    return out


def alley_utility_pole(h=2.15):
    """Taiwanese concrete alley utility pole (電線桿) with black/yellow warning bands, steel crossarm & ceramic insulators"""
    out = [
        post('cap', (0, 0, 0.0), (0, 0, h), 0.125, 0.095, 20, k=2, mix=0.10),
        post('iron', (0, 0, 0.0), (0, 0, 0.08), 0.136, 0.136, 20, k=2, mix=0.18),
    ]
    # Classic Taiwanese black-and-yellow diagonal-stripe hazard collar near base
    for i in range(4):
        z0 = 0.24 + i * 0.11
        sl = 'gold' if i % 2 == 0 else 'iron'
        out.append(post(sl, (0, 0, z0), (0, 0, z0 + 0.11), 0.128, 0.126, 20, k=2, mix=0.06 if sl == 'gold' else 0.18))
    # Iron climbing pegs
    for i, cz in enumerate((0.92, 1.18, 1.44, 1.70)):
        sx = -1 if i % 2 == 0 else 1
        out.append(post('iron', (sx * 0.09, 0, cz), (sx * 0.17, 0, cz), 0.009, 0.009, 6, k=2))
    # Steel crossarm & white ceramic pin insulators
    out += fbox('iron', 0.72, 0.048, 0.048, 0, 0, h - 0.24, mix=0.20)
    for ix in (-0.28, 0.0, 0.28):
        out.append(post('trim', (ix, 0, h - 0.21), (ix, 0, h - 0.15), 0.024, 0.018, 12, k=2, mix=0.04))
    return out


def mini_warm_lantern(drop=0.08):
    """small warm glowing round paper-glass stall lantern hanging cleanly under cart awning (小燈!)"""
    return [
        post('iron', (0, 0, 0.0), (0, 0, -drop), 0.005, 0.005, 6, k=2),
        post('gold', (0, 0, -drop), (0, 0, -drop - 0.022), 0.026, 0.030, 12, k=2, mix=0.06),
        S.blob('bulb', (0, 0, -drop - 0.068), (0.056, 0.056, 0.052), 18, 10, low=-0.95, mix=0.0),
        post('lamp', (0, 0, -drop - 0.040), (0, 0, -drop - 0.046), 0.058, 0.058, 18, k=2, mix=0.06),
        post('lamp', (0, 0, -drop - 0.090), (0, 0, -drop - 0.096), 0.056, 0.056, 18, k=2, mix=0.06),
        post('gold', (0, 0, -drop - 0.114), (0, 0, -drop - 0.128), 0.020, 0.012, 10, k=2, mix=0.08),
    ]


# ------------------------------------------------------------------ stall bulbs, brick wall, integrated push handles & corner props
def stall_bulbs(p0, p1, n=7, sag=0.04):
    out = []
    a, b = np.array(p0, float), np.array(p1, float)
    pts = []
    for i in range(n * 2 + 1):
        t = i / (n * 2)
        p = a * (1 - t) + b * t
        p[2] -= sag * 4 * t * (1 - t)
        pts.append(p)
    for p, q in zip(pts[:-1], pts[1:]):
        out.append(post('iron', p, q, 0.005, 0.005, 6, k=2, mix=0.2))
    for i in range(1, len(pts), 2):
        p = pts[i]
        out.append(post('iron', p, (p[0], p[1], p[2] - 0.026), 0.009, 0.010, 8, k=2))
        out.append(S.blob('bulb', (p[0], p[1], p[2] - 0.050), (0.028, 0.028, 0.032), 10, 6, low=-0.4, mix=0.0))
    return out


def brick_courses(cx, cy, w, h, rows=7, cols=6):
    out = [S.quad('mortar', [(cx - w / 2, cy, 0.0), (cx + w / 2, cy, 0.0), (cx + w / 2, cy, h), (cx - w / 2, cy, h)], (0, -1, 0), 0.18)]
    rh, cw, g = h / rows, w / cols, 0.012
    for r in range(rows):
        off = 0.5 if r % 2 else 0.0
        z0, z1 = r * rh + g, (r + 1) * rh - g
        for c in range(-1, cols + 1):
            x0 = max(cx - w / 2, cx - w / 2 + (c + off) * cw + g)
            x1 = min(cx + w / 2, cx - w / 2 + (c + 1 + off) * cw - g)
            if x1 - x0 < 0.04:
                continue
            sl = 'brick' if (r + c) % 3 != 0 else 'brickB'
            out.append(S.quad(sl, [(x0, cy - 0.016, z0), (x1, cy - 0.016, z0), (x1, cy - 0.016, z1), (x0, cy - 0.016, z1)], (0, -1, 0), 0.04 + 0.10 * ((r * 3 + c) % 3)))
    return out


def smooth_steamers(n=4, r=0.165):
    """28-sided smooth stacked bamboo steamers (疊好的蒸籠), profile ordered TOP -> BOTTOM for strict outward normals!"""
    m, h, out = 28, 0.072, []
    for i in range(n):
        z = i * h
        out.append(S.lathe('woodPale', [(r * 0.94, z + h - 0.004), (r, z + h - 0.010), (r, z + 0.004), (r * 0.96, z)], m, (0, 0, 0), mix=0.08 + 0.08 * (i % 2)))
        out.append(S.lathe('wood', [(r + 0.004, z + h * 0.62), (r + 0.004, z + h * 0.28)], m, (0, 0, 0), mix=0.18))
    z = n * h
    out.append(S.lathe('woodPale', [(0, z + 0.048), (r * 0.45, z + 0.042), (r * 0.85, z + 0.020), (r * 0.99, z)], m, (0, 0, 0), mix=0.04))
    out.append(S.ring2('wood', (0, 0), r * 0.68, 0.011, z + 0.030, n=24, mix=0.15))
    out.append(post('woodDark', (0, 0, z + 0.038), (0, 0, z + 0.070), 0.022, 0.028, 12, k=2, mix=0.14))
    return out


def hanging_ladles_rack():
    """timber rail bolted solidly on the LEFT into the (0,0)# corner post AND on the BACK into the shutter pier,
    holding 2 hanging soup ladles (掛著的湯勺) with brass hooks — ZERO floating!"""
    out = []
    # Main bar spans x=-0.30 (inside (0,0)# post!) to x=+0.34 (bolted into back-counter frame edge!)
    out += fbox('woodDark', 0.64, 0.036, 0.046, 0.02, 0.0, 0.56, mix=0.16)
    # Iron end-mounting brackets tying cleanly into both ends
    out += fbox('iron', 0.044, 0.060, 0.080, -0.29, 0.0, 0.56, mix=0.18)
    out += fbox('iron', 0.044, 0.060, 0.080, 0.33, 0.0, 0.56, mix=0.18)
    for sx in (-0.06, 0.10):
        out.append(smooth_rivet('gold', sx, -0.019, 0.56, r=0.010, normal=(0, -1, 0)))
        out.append(post('iron', (sx, -0.020, 0.56), (sx, -0.048, 0.54), 0.007, 0.007, 8, k=2))
        out.append(post('wood', (sx, -0.048, 0.54), (sx, -0.048, 0.28), 0.010, 0.009, 10, k=2, mix=0.10))
        out.append(S.blob('metal' if sx < 0 else 'woodPale', (sx, -0.048, 0.25), (0.048, 0.032, 0.046), 18, 8, low=-0.65, mix=0.08))
    return out


def wooden_utensil_barrel(r=0.125, h=0.28):
    """28-sided banded wood barrel holding tall bamboo ladles / chopsticks (strictly TOP->BOTTOM lathe profile -> OUTWARD normals!)"""
    m = 28
    out = [
        S.lathe('wood', [(r * 0.82, h * 0.5), (r * 0.82, h), (r * 0.92, h), (r * 0.96, h * 0.45), (r * 0.86, 0.0)], m, (0, 0, 0), mix=0.10),
        S.lathe('iron', [(r * 0.97, h * 0.30), (r * 0.97, h * 0.24)], m, (0, 0, 0), mix=0.22),
        S.lathe('iron', [(r * 0.945, h * 0.84), (r * 0.945, h * 0.78)], m, (0, 0, 0), mix=0.22),
        cap('woodDark', np.c_[disc(r * 0.83, m)(0)[0], np.full(m, h * 0.65)], (0, 0, 1), 0.30),
    ]
    for dx, dy, tx, ty, lh in ((-0.03, 0.02, -0.06, 0.04, 0.44), (0.03, -0.01, 0.06, -0.02, 0.46), (0.0, 0.04, -0.01, 0.08, 0.41), (-0.04, -0.03, -0.08, -0.05, 0.42)):
        out.append(post('woodPale', (dx, dy, h * 0.62), (tx, ty, lh), 0.009, 0.008, 8, k=2, mix=0.06))
    return out


def smooth_gas_bottle(slot='water', h=0.40, r=0.11):
    """28-sided smooth gas cylinder with safety collar ring & curved regulator brass valve (TOP->BOTTOM lathe!)"""
    m = 28
    out = [
        S.lathe(slot, [(0.032, h), (0.052, h - 0.022), (r * 0.82, h - 0.056), (r, h - 0.112), (r, 0.045), (r * 0.94, 0.016), (r * 0.90, 0)], m, (0, 0, 0), mix=lambda v: 0.45 * smoothstep(0.11, 0, v[:, 2])),
        S.lathe('metalDark', [(r * 0.50, h - 0.024), (r * 0.52, h + 0.058), (r * 0.60, h + 0.066), (r * 0.64, h - 0.028)], 24, (0, 0, 0), mix=0.14),
        S.lathe('gold', [(0, h + 0.036), (0.020, h + 0.034), (0.024, h - 0.01)], 12, (0, 0, 0), mix=0.08),
        S.lathe('trim', [(r + 0.002, h * 0.54), (r + 0.002, h * 0.45)], m, (0, 0, 0), mix=0.05),
    ]
    return out


def smooth_coil_rope(R=0.11, n=3, t=0.018):
    """24-sided smooth coiled hemp rope resting on deck"""
    out = []
    for k in range(n):
        ang = np.linspace(0, math.tau, 24, endpoint=False)
        rk = R - k * (t * 0.55)
        pts = np.c_[np.cos(ang) * rk, np.sin(ang) * rk, np.full(24, t + k * t * 1.45)]
        pts = np.vstack([pts, pts[:1]])
        out += tapered_tube('rope', pts, [t] * 25, sides=8, mix=0.08 + 0.06 * (k % 2), cap_ends=False)
    return out


def dark_toolbox():
    """compact dark-wood latched stall supply box (strictly low h<=0.24m for (0,5)# corner!)"""
    out = fbox('woodDark', 0.34, 0.22, 0.16, 0, 0, 0.08, mix=0.14)
    out += fbox('wood', 0.36, 0.24, 0.045, 0, 0, 0.175, mix=0.08)
    out += fbox('iron', 0.06, 0.016, 0.06, 0, -0.115, 0.15, mix=0.18)
    out += fbox('gold', 0.028, 0.020, 0.028, 0, -0.122, 0.15, mix=0.06)
    # Carrying handle on lid
    out += tapered_tube('iron', [(-0.08, 0, 0.198), (-0.08, 0, 0.238), (0.08, 0, 0.238), (0.08, 0, 0.198)], [0.010] * 4, sides=6, mix=0.18)
    return out


def integrated_push_handles():
    """ONE clean unified pair of heavy curved wooden cart-chassis push-handles emerging directly out of
    the (7,5)# skirt frame — no redundant floating lower beam, solid riveted iron clamps & rest leg!"""
    out = []
    # Vertical iron clamp cheek plates bolted flush to the cart corner skirt (x=0.0)
    for dy in (-0.17, 0.17):
        out += fbox('iron', 0.065, 0.086, 0.16, 0.0, dy, 0.16, mix=0.18)
        out.append(smooth_rivet('gold', 0.0, dy - 0.044, 0.20, r=0.010, normal=(0, -1, 0)))
        out.append(smooth_rivet('gold', 0.0, dy - 0.044, 0.12, r=0.010, normal=(0, -1, 0)))
        # ONE sleek continuous sweeping timber handle beam embedded from x=-0.16 -> x=+0.58!
        rail_pts = [(-0.16, dy, 0.15), (0.02, dy, 0.16), (0.18, dy, 0.20), (0.36, dy, 0.30), (0.56, dy, 0.36)]
        out += tapered_tube('wood', rail_pts, [0.034, 0.033, 0.032, 0.031, 0.030], sides=12, mix=0.08)
        # Turned dark-wood ergonomic grip sleeve
        out.append(post('woodDark', (0.44, dy, 0.326), (0.62, dy, 0.376), 0.038, 0.038, 16, k=2, mix=0.12))
    # Horizontal timber tie crossbar + iron handle cross-bar
    out += fbox('woodDark', 0.062, 0.42, 0.056, 0.20, 0.0, 0.21, mix=0.14)
    out.append(post('iron', (0.47, -0.17, 0.335), (0.47, 0.17, 0.335), 0.018, 0.018, 12, k=2, mix=0.18))
    # Solid twin angled dark-wood parking leg struts directly connecting crossbar to cement ground!
    for dy in (-0.17, 0.17):
        out.append(post('woodDark', (0.20, dy, 0.21), (0.20, dy, 0.02), 0.028, 0.024, 8, k=2, mix=0.18))
        out += fbox('iron', 0.072, 0.072, 0.026, 0.20, dy, 0.013, mix=0.22)
    return out


# ------------------------------------------------------------------ counters with real bevels, frames, panel doors & hinges
def wood_plank_top(s, x0, z0, x1, z1, along='x', n_strips=4, seed=11):
    """subtle alternating butcher-block wood plank strips on counter tops (z=TOP+0.0006m, ZERO clutter, keeps P pass brightest/most distinct!)"""
    rng = np.random.default_rng(seed)
    gap = 0.004
    inset = 0.025
    xa0, ya0 = s.xy(x0, z1)
    xa1, ya1 = s.xy(x1, z0)
    xa, xb = min(xa0, xa1) + inset, max(xa0, xa1) - inset
    ya, yb = min(ya0, ya1) + inset, max(ya0, ya1) - inset
    out = []
    if along == 'x':
        step = (yb - ya) / n_strips
        for i in range(n_strips):
            sy0, sy1 = ya + i * step + gap * 0.5, ya + (i + 1) * step - gap * 0.5
            # Split into 2–3 staggered lengths for natural butcher-block variation
            splits = [xa] + sorted([float(rng.uniform(xa + (xb - xa) * 0.25, xa + (xb - xa) * 0.78)) for _ in range(int((xb - xa) > 1.2) + 1)]) + [xb]
            for j in range(len(splits) - 1):
                px0, px1 = splits[j] + gap * 0.5, splits[j + 1] - gap * 0.5
                if px1 - px0 < 0.08:
                    continue
                tone = float((0.02 + 0.24 * ((i + j) % 3) * 0.5) + rng.uniform(-0.01, 0.07))
                out.append(S.quad('top', [(px0, sy0, TOP + 0.0018), (px1, sy0, TOP + 0.0018), (px1, sy1, TOP + 0.0018), (px0, sy1, TOP + 0.0018)], (0, 0, 1), tone))
                if j > 0:
                    out.append(S.quad('topDeep', [(px0 - gap, sy0, TOP + 0.0010), (px0, sy0, TOP + 0.0010), (px0, sy1, TOP + 0.0010), (px0 - gap, sy1, TOP + 0.0010)], (0, 0, 1), 0.32))
    else:
        step = (xb - xa) / n_strips
        for i in range(n_strips):
            sx0, sx1 = xa + i * step + gap * 0.5, xa + (i + 1) * step - gap * 0.5
            splits = [ya] + sorted([float(rng.uniform(ya + (yb - ya) * 0.25, ya + (yb - ya) * 0.78)) for _ in range(int((yb - ya) > 1.2) + 1)]) + [yb]
            for j in range(len(splits) - 1):
                py0, py1 = splits[j] + gap * 0.5, splits[j + 1] - gap * 0.5
                if py1 - py0 < 0.08:
                    continue
                tone = float((0.02 + 0.24 * ((i + j) % 3) * 0.5) + rng.uniform(-0.01, 0.07))
                out.append(S.quad('top', [(sx0, py0, TOP + 0.0018), (sx1, py0, TOP + 0.0018), (sx1, py1, TOP + 0.0018), (sx0, py1, TOP + 0.0018)], (0, 0, 1), tone))
    return out


def back_cabinet_mix(s):
    """varied back-row cabinet fronts across (1,0)..(6,0):
    (1,0) single door | (2,0) 3 drawers | (3,0) open shelf | (4,0) single door (flipped) | (5,0) 2 wide drawers | (6,0) open shelf"""
    out = []
    _, wy = s.xy(0.0, 1.0 - 0.034 / T)
    fy = wy - 0.012
    # (1,0) & (4,0): Single paneled doors with twin brass hinges & opposite-hand knobs!
    for cx, flip in ((1.5, 1), (4.5, -1)):
        dx = float(s.xy(cx, 0)[0])
        out += fbox('woodDark', 0.58, 0.020, 0.34, dx, fy, 0.28, mix=0.14)
        out += fbox('cabDoor', 0.52, 0.024, 0.28, dx, fy - 0.006, 0.28, mix=0.05)
        out.append(smooth_rivet('gold', dx + flip * 0.18, fy - 0.020, 0.28, r=0.015, normal=(0, -1, 0)))
        for rz in (0.20, 0.36):
            out.append(post('gold', (dx - flip * 0.22, fy - 0.020, rz - 0.016), (dx - flip * 0.22, fy - 0.020, rz + 0.016), 0.007, 0.007, 8, k=2, mix=0.10))
    # (2,0): 3 stacked horizontal drawers with brass cup-pulls!
    dx = float(s.xy(2.5, 0)[0])
    for rz, h_d in ((0.16, 0.088), (0.275, 0.088), (0.39, 0.088)):
        out += fbox('woodDark', 0.58, 0.020, h_d + 0.012, dx, fy, rz, mix=0.15)
        out += fbox('cabDoor', 0.53, 0.024, h_d - 0.008, dx, fy - 0.006, rz, mix=0.04 + 0.05 * ((int(rz * 10)) % 2))
        out += fbox('gold', 0.092, 0.020, 0.020, dx, fy - 0.022, rz, mix=0.08)
    # (5,0): 2 wide stacked drawers with twin brass pulls!
    dx = float(s.xy(5.5, 0)[0])
    for rz, h_d in ((0.195, 0.135), (0.365, 0.135)):
        out += fbox('woodDark', 0.58, 0.020, h_d + 0.012, dx, fy, rz, mix=0.15)
        out += fbox('cabDoor', 0.53, 0.024, h_d - 0.008, dx, fy - 0.006, rz, mix=0.06)
        for sx in (-0.12, 0.12):
            out += fbox('gold', 0.068, 0.020, 0.018, dx + sx, fy - 0.022, rz, mix=0.08)
    # (3,0) & (6,0): Recessed open storage shelves holding folded cloth towels & small wooden tray (NO pickup food/bowls!)
    for cx, mode in ((3.5, 0), (6.5, 1)):
        dx = float(s.xy(cx, 0)[0])
        # Dark recessed interior cavity illusion + middle shelf + wooden dividers
        out += fbox('kick', 0.58, 0.016, 0.34, dx, fy + 0.002, 0.28, mix=0.35)
        out += fbox('wood', 0.58, 0.044, 0.028, dx, fy - 0.012, 0.26, mix=0.08)  # middle shelf
        out += fbox('woodDark', 0.58, 0.044, 0.028, dx, fy - 0.012, 0.115, mix=0.14)  # bottom shelf
        for sx in (-0.28, 0.28):
            out += fbox('woodDark', 0.028, 0.044, 0.34, dx + sx, fy - 0.012, 0.28, mix=0.14)
        if mode == 0:
            # Neatly folded linen kitchen towels + small metal tin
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


def smooth_alley_bicycle(slot='water'):
    """clean 24-sided vintage Taiwanese alley bicycle (NOT jagged low-poly wheels!)"""
    out = []
    r, w = 0.26, 0.026
    for wx in (-0.36, 0.36):
        wh = cyl_ring('iron', r, r - 0.022, w, 24, mix=0.18, center=(0, 0, r))
        wh += [post('metal', (0, 0, r), (0, math.cos(a) * (r - 0.02), r + math.sin(a) * (r - 0.02)), 0.004, 0.004, 6, k=2) for a in np.linspace(0, math.tau, 8, endpoint=False)]
        wh.append(post('iron', (-0.028, 0, r), (0.028, 0, r), 0.018, 0.018, 12, k=2))
        out += move(wh, np.array([[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]]), (wx, 0, 0))
    # Frame tubes
    for a, b in (((-0.36, 0, r), (-0.04, 0, r)), ((-0.04, 0, r), (-0.16, 0, 0.56)), ((-0.36, 0, r), (-0.16, 0, 0.56)),
                 ((-0.04, 0, r), (0.28, 0, 0.54)), ((-0.16, 0, 0.56), (0.28, 0, 0.54)), ((0.36, 0, r), (0.26, 0, 0.68))):
        out.append(post(slot, a, b, 0.014, 0.014, 8, k=2, mix=0.08))
    # Handlebar, saddle, front basket (woven empty!) + rear kickstand touching cement!
    out.append(post('metal', (0.26, -0.17, 0.70), (0.26, 0.17, 0.70), 0.012, 0.012, 8, k=2))
    out += fbox('woodDark', 0.12, 0.10, 0.036, -0.18, 0, 0.60, mix=0.16)
    out += move(S.basket(0.20, 0.16, 0.13, 'lamp'), t=(0.33, 0, 0.52))
    out.append(post('iron', (-0.08, -0.02, r), (-0.12, -0.14, 0.0), 0.008, 0.007, 6, k=2, mix=0.18))
    return out


def cart_counter_block(s, pts, doors_spec=(), joints=(), slats_sides=False):
    """rich vinyl-toy counter: thick chamfered butcher-block top, recessed framed cabinet doors with
    brass knobs & tiny hinges, horizontal belly rails & vertical plank slats!"""
    p = [(*s.xy(x, z), rr * T) for x, z, rr in pts]
    s.waist += [[x, z] for x, z, rr in pts if .45 < rr and [x, z] not in s.waist]
    a = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
    O = K.plan(p if a > 0 else p[::-1], Q(.25, .35))
    s.solid += K.counter(O, [(*s.xy(x, z), yaw, w) for x, z, yaw, w in doors_spec], body='cab', front='cabDoor', top='top')
    # Counter top board joints
    for a_, b_ in joints:
        a_, b_ = s.xy(*a_), s.xy(*b_)
        d = unit((b_ - a_)[None])[0]
        n = np.array([-d[1], d[0]]) * 0.0028
        s.solid.append(S.quad('topDeep', [(*(a_ + n), TOP + .0009), (*(a_ - n), TOP + .0009), (*(b_ - n), TOP + .0009), (*(b_ + n), TOP + .0009)], (0, 0, 1), .16))
    if slats_sides:
        s.solid += K.slats(O, 0.12, TOP - 0.058, 0.032, pitch=0.145, slot='cab', gap=0.008)
    # Continuous dark-wood lower belly rail & upper moulding with closed top/bottom bevel lips (zero back-faces!)
    s.solid.append(solid('woodDark', lambda i=0.: O(0.022 + i), [(0.016, 0.06, 0, -1), (0, 0.06, 1, 0), (0, 0.125, 1, 0), (0.016, 0.125, 0, 1)], 0.16))
    s.solid.append(solid('wood', lambda i=0.: O(0.026 + i), [(0.014, TOP - 0.062, 0, -1), (0, TOP - 0.062, 1, 0), (0, TOP - 0.038, 1, 0), (0.014, TOP - 0.038, 0, 1)], 0.10))
    pm, mm = O(0.070)
    s.shade.append(K.shade(np.vstack([pm, pm[:1]]), np.vstack([mm, mm[:1]]), 0.18, 0.0024))
    return O


# ------------------------------------------------------------------ main 1-1 shop builder
def shop_1_1():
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

    # 1. SEAMLESS POURED CEMENT ALLEY + REAL ASPHALT CROSS-STREET (柏油路) + COMPACT ROADSIDE DRAIN GRATES (水溝蓋) + SMALLER LIGHTER MANHOLE!
    poured_cement_floor(s)
    # Dark asphalt road wrapping the intersection across the front (z>=6.60) and far-right cross-lane (x>=9.65)
    s.out.append(S.quad('road', [(*s.xy(-8.0, 6.60), -0.0005), (*s.xy(16.0, 6.60), -0.0005),
                                 (*s.xy(16.0, 10.5), -0.0005), (*s.xy(-8.0, 10.5), -0.0005)], (0, 0, 1), 0.12))
    s.out.append(S.quad('road', [(*s.xy(9.65, -4.5), -0.0005), (*s.xy(16.0, -4.5), -0.0005),
                                 (*s.xy(16.0, 7.0), -0.0005), (*s.xy(9.65, 7.0), -0.0005)], (0, 0, 1), 0.12))
    # Stone curb step & crisp white painted edge stripe along intersection asphalt edge
    s.out += fbox('mortar', 24.0 * T, 0.14, 0.018, float(s.xy(4.0, 6.53)[0]), float(s.xy(0, 6.53)[1]), 0.006, mix=0.14)
    s.out.append(S.quad('line', [(*s.xy(-6.0, 6.72), 0.0008), (*s.xy(9.50, 6.72), 0.0008),
                                 (*s.xy(9.50, 6.80), 0.0008), (*s.xy(-6.0, 6.80), 0.0008)], (0, 0, 1), 0.04))
    s.out += fbox('mortar', 0.14, 11.2 * T, 0.018, float(s.xy(9.58, 0)[0]), float(s.xy(0, 1.0)[1]), 0.006, mix=0.14)
    s.out.append(S.quad('line', [(*s.xy(9.80, -1.0), 0.0008), (*s.xy(9.88, -1.0), 0.0008),
                                 (*s.xy(9.88, 6.72), 0.0008), (*s.xy(9.80, 6.72), 0.0008)], (0, 0, 1), 0.04))
    # Compact roadside cast-iron storm drain grates (水溝蓋) tucked cleanly against road curb!
    s.put(drain_grate_compact(0.46, 0.24), -1.90, 6.38, 0.0, 0, to='out')
    s.put(drain_grate_compact(0.46, 0.24), 5.65, 6.38, 0.0, 0, to='out')
    s.put(drain_grate_compact(0.44, 0.24), 9.38, 3.65, 0.0, 90, to='out')
    # Smaller, lighter weathered round manhole cover sitting flush on cement
    s.put(manhole_cover_round(0.18), 2.30, 6.30, 0.0, 0, to='out')

    # 2. BACK WALL — NEIGHBOR'S CLOSED CORRUGATED STEEL ROLLING SHUTTER (鄰居鐵捲門)
    bx = lambda c: float(s.xy(c, 0)[0])
    by = float(s.xy(0, 0)[1]) + 0.04
    wall_w = (14.8 - (-6.8)) * T
    wall_cx = (-6.8 + 14.8) * 0.5
    s.solid += move(fbox('wall', wall_w, 0.30, HIGH, 0, 0.15, HIGH / 2, mix=0.10), t=(bx(wall_cx), by, 0.0))
    s.solid += move(fbox('cap', wall_w + 0.04, 0.36, 0.07, 0, 0.15, HIGH + 0.035, mix=0.14), t=(bx(wall_cx), by, 0.0))
    for c0, c1 in ((-6.8, -0.15), (8.05, 14.8)):
        s.solid += move(fbox('wain', (c1 - c0) * T, 0.06, 0.16, 0, -0.02, 0.08, mix=0.16), t=(bx((c0 + c1) * 0.5), by, 0.0))
    # Concrete piers ONLY flanking shutters — NO center concrete pillar poking through the awning!
    for px in (-3.85, -0.14, 8.04, 11.45):
        s.solid += move(fbox('wallDeep', 0.24, 0.08, HIGH, 0, -0.01, HIGH / 2, mix=0.14), t=(bx(px), by, 0.0))
    # One wide seamless neighbor shutter behind the cart (0.14..7.78) + left neighbor shutter (-3.60..-0.36)
    for c0, c1 in ((-3.60, -0.36), (0.14, 7.78)):
        sw = (c1 - c0) * T
        s.solid += move(rolling_shutter(sw, h=1.88, slats=16), t=(bx((c0 + c1) * 0.5), by - 0.012, 0.0))
    # Right neighbor brick wall section with real staggered brick courses + stone coping ledge + drainpipe
    s.solid += brick_courses(bx(9.75), by - 0.012, 2.48, 0.84, rows=7, cols=6)
    s.solid += move(fbox('cap', 2.54, 0.064, 0.048, 0, -0.022, 0.864, mix=0.14), t=(bx(9.75), by, 0.0))
    s.solid.append(post('capDeep', (bx(8.14), by - 0.07, 0.0), (bx(8.14), by - 0.07, HIGH), 0.032, 0.032, 12, k=2, mix=0.16))
    s.solid.append(post('capDeep', (bx(-3.85), by - 0.07, 0.0), (bx(-3.85), by - 0.07, HIGH), 0.032, 0.032, 12, k=2, mix=0.16))
    # Vintage electric meter mounted on steel backing plate with conduit pipe rising cleanly up the wall
    s.solid += move(fbox('capDeep', 0.22, 0.026, 0.28, 0, -0.02, 0.56, mix=0.18), t=(bx(-0.14), by - 0.02, 0.0))
    s.solid += move(S.meter(), t=(bx(-0.14), by - 0.06, 0.56))
    s.solid.append(post('metalDark', (bx(-0.14), by - 0.06, 0.68), (bx(-0.14), by - 0.06, 1.35), 0.014, 0.014, 10, k=2))
    s.glass.append(S.quad('glass', [(bx(-0.14) - 0.04, by - 0.125, 0.54), (bx(-0.14) + 0.04, by - 0.125, 0.54), (bx(-0.14) + 0.04, by - 0.125, 0.62), (bx(-0.14) - 0.04, by - 0.125, 0.62)], (0, -1, 0), 0.1))
    s.shade.append(K.shade(np.array([(bx(-6.8), by - 0.02), (bx(14.8), by - 0.02)]), np.array([(0, -1), (0, -1)]), 0.22, 0.0024))

    # Side alley neighbor building facades forming a TRUE narrow alley around guest queue x=-1!
    # Left brick wall brought INSIDE 844x390 & 667x325 left margin (x=-2.95, backing strictly behind brick face!)
    s.out += move(fbox('wall', 1.4, 7.0 * T, 1.52, -0.72, 0, 0.76, mix=0.14), t=(bx(-2.95), float(s.xy(0, 3.1)[1]), 0.0))
    s.out += move(fbox('cap', 1.50, 7.08 * T, 0.06, -0.72, 0, 1.54, mix=0.14), t=(bx(-2.95), float(s.xy(0, 3.1)[1]), 0.0))
    Rz_left_in = np.array([[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]])
    s.out += move(brick_courses(0.0, 0.0, 6.8 * T, 0.92, rows=8, cols=10), Rz_left_in, (bx(-2.95), float(s.xy(0, 3.1)[1]), 0.0))
    # Utility pole (電線桿) with black/yellow stripes clearly visible inside the left alley margin — power wires stay strictly LEFT of cart (x <= -0.3)!
    pole_x, pole_z = -2.62, 5.25
    s.put(alley_utility_pole(2.05), pole_x, pole_z, 0.0, 0, to='out')
    px_w, py_w = s.xy(pole_x, pole_z)
    for ox_wire, tx_wire in ((-0.26, -2.75), (0.0, -1.65), (0.26, -0.55)):
        pts_w = []
        p_end = np.array([bx(tx_wire), by + 0.02, 1.78])
        p_start = np.array([px_w + ox_wire, py_w, 1.88])
        for k in range(11):
            t_w = k / 10.0
            pp = p_start * (1 - t_w) + p_end * t_w
            pp[2] -= 0.14 * 4 * t_w * (1 - t_w)
            pts_w.append(pp)
        s.out += tapered_tube('iron', pts_w, [0.008] * len(pts_w), sides=6, mix=0.22)
    # Right neighbor brick building wall tucked along the cross-lane (backing strictly behind brick face!)
    s.out += move(fbox('wall', 1.8, 5.4 * T, 1.65, 0.92, 0, 0.825, mix=0.14), t=(bx(11.14), float(s.xy(0, 2.3)[1]), 0.0))
    s.out += move(fbox('cap', 1.90, 5.48 * T, 0.06, 0.92, 0, 1.68, mix=0.14), t=(bx(11.14), float(s.xy(0, 2.3)[1]), 0.0))
    Rz_right_in = np.array([[0., 1., 0.], [-1., 0., 0.], [0., 0., 1.]])
    s.out += move(brick_courses(0.0, 0.0, 5.2 * T, 0.90, rows=8, cols=8), Rz_right_in, (bx(11.14), float(s.xy(0, 2.3)[1]), 0.0))

    # 3. CURVED CREAM CANVAS AWNING (米白帆布棚 — lifted slightly so full carved signboard shows cleanly!)
    aw_w = 7.90 * T
    s.solid += move(awning_canopy_curved(aw_w, depth=0.23, drop=0.13, stripes=16, slots=('trim', 'cloth'), accent='woodPale'), t=(bx(4.0), by - 0.02, 1.17))
    # Right brick-wall awning starts cleanly RIGHT of the cantilevered soup-pot sign (x=9.65..11.65) -> ZERO overlap!
    s.solid += move(awning_canopy_curved(1.98 * T, depth=0.25, drop=0.14, stripes=5, slots=('trim', 'cloth'), accent='woodPale'), t=(bx(10.65), by - 0.02, 1.16))
    s.solid += stall_bulbs((bx(0.55), by - 0.19, 1.01), (bx(7.45), by - 0.19, 1.01), n=7, sag=0.04)
    # 3 small warm glowing hanging stall lanterns (小燈!) tucked under the curved awning rail!
    for lx_lan in (0.62, 4.00, 7.38):
        s.solid += move(mini_warm_lantern(drop=0.05), t=(bx(lx_lan), by - 0.20, 1.01))

    # Back shutter carved wood signboard (湯碗 | 湯鍋 | 番茄 sculpted emblems — 100% unobstructed below valance!)
    s.solid += move(shutter_wood_signboard(), t=(bx(4.0), by - 0.020, 0.0))
    s.solid += move(hanging_paddle_menu(n=3), t=(bx(1.88), by - 0.036, 0.59))
    s.solid += move(hanging_paddle_menu(n=3), t=(bx(6.12), by - 0.036, 0.59))

    # 4. WOODEN STALL COUNTERS & HEAVY CART CHASSIS (原木色, 倒角厚度, 櫃框門板, 空檯面淨空!)
    # Back row: (1,0)1 (2,0)= (3,0)C (4,0)C (5,0)= (6,0)D — MIXED doors, drawers & open shelves!
    cart_counter_block(
        s,
        [(1.0, 0.0, 0.0), (7.0, 0.0, 0.0), (7.0, 1.0, 0.03), (1.0, 1.0, 0.03)],
        doors_spec=(),
        joints=[((x, 0.04), (x, 0.96)) for x in range(2, 7)],
        slats_sides=False,
    )
    s.solid += back_cabinet_mix(s)
    s.solid += wood_plank_top(s, 1.0, 0.0, 7.0, 1.0, along='x', n_strips=4, seed=11)
    # Left side (OPEN TO GUESTS!): (0,1)P (0,2)P (0,3)= (0,4)=
    cart_counter_block(
        s,
        [(0.0, 1.0, 0.03), (1.0, 1.0, 0.03), (1.0, 5.0, 0.03), (0.0, 5.0, 0.03)],
        joints=[((0.04, z), (0.96, z)) for z in (2, 3, 4)],
        slats_sides=True,
    )
    s.solid += wood_plank_top(s, 0.0, 3.0, 1.0, 5.0, along='y', n_strips=4, seed=22)
    # Pass windows (0,1)P & (0,2)P: clearly distinguished from `=` via tray mats, framed outer ledge & low curb rails (0% guest occlusion!)
    for pz in (1.5, 2.5):
        px_e, py_e = s.xy(0.0, pz)
        cx_p, cy_p = s.xy(0.5, pz)
        # Recessed bamboo/dark-wood serving tray mat flush on pass counter (h<=0.526m!)
        s.solid += fbox('woodDark', 0.58, 0.56, 0.006, cx_p, cy_p, TOP + 0.003, mix=0.14)
        s.solid += fbox('woodPale', 0.52, 0.50, 0.006, cx_p, cy_p, TOP + 0.005, mix=0.04)
        # Low framing border curb strips along outer (-X) & dividing edges (only 4cm tall -> NEVER blocks faces!)
        s.solid += fbox('wood', 0.046, 0.72, 0.038, px_e + 0.025, py_e, TOP + 0.019, mix=0.08)
        # Projecting wooden serving ledge on guest (-X) side supported by 2 triangular corbels!
        s.solid += fbox('woodPale', 0.095, 0.68, 0.040, px_e - 0.045, py_e, 0.482, mix=0.05)
        for dy in (-0.23, 0.23):
            s.solid += fbox('woodDark', 0.068, 0.042, 0.11, px_e - 0.028, py_e + dy, 0.41, mix=0.16)
        # Decorative cream-and-wood apron band beneath serving ledge
        s.solid += fbox('trim', 0.018, 0.56, 0.12, px_e - 0.010, py_e, 0.29, mix=0.04)
        s.solid.append(smooth_rivet('gold', px_e - 0.020, py_e - 0.22, 0.29, r=0.009, normal=(-1, 0, 0)))
        s.solid.append(smooth_rivet('gold', px_e - 0.020, py_e + 0.22, 0.29, r=0.009, normal=(-1, 0, 0)))
    # Low transverse wooden divider lip separating (0,2)P from (0,3)= (trimmed flush inside pass width!)
    px_d, py_d = s.xy(0.5, 3.0)
    s.solid += fbox('woodDark', 0.58, 0.030, 0.024, px_d, py_d, TOP + 0.012, mix=0.14)

    # Right side: (7,1)= [gap at (7,2)T for floor-standing trash bin on seamless concrete!] (7,3)= (7,4)1
    cart_counter_block(
        s,
        [(7.0, 1.0, 0.03), (8.0, 1.0, 0.03), (8.0, 2.0, 0.03), (7.0, 2.0, 0.03)],
        doors_spec=[(7.0 + 0.034 / T, 1.5, 90, 0.58)],
        slats_sides=True,
    )
    s.solid += wood_plank_top(s, 7.0, 1.0, 8.0, 2.0, along='y', n_strips=4, seed=33)
    # Continuous seamless cement right under (7,2)T — NO hard rectangular grey floor patch!
    cart_counter_block(
        s,
        [(7.0, 3.0, 0.03), (8.0, 3.0, 0.03), (8.0, 5.0, 0.03), (7.0, 5.0, 0.03)],
        doors_spec=[(7.0 + 0.034 / T, z + 0.5, 90, 0.58) for z in (3, 4)],
        joints=[((7.04, 4.0), (7.96, 4.0))],
        slats_sides=True,
    )
    s.solid += wood_plank_top(s, 7.0, 3.0, 8.0, 5.0, along='y', n_strips=4, seed=44)

    # Front row: (1,5)= (2,5)S (3,5)S (4,5)S (5,5)= (6,5)D
    cart_counter_block(
        s,
        [(1.0, 5.0, 0.03), (7.0, 5.0, 0.03), (7.0, 6.0, 0.0), (1.0, 6.0, 0.0)],
        joints=[((x, 5.04), (x, 5.96)) for x in range(2, 7)],
        slats_sides=True,
    )
    s.solid += wood_plank_top(s, 1.0, 5.0, 2.0, 6.0, along='x', n_strips=4, seed=55)
    s.solid += wood_plank_top(s, 5.0, 5.0, 7.0, 6.0, along='x', n_strips=4, seed=66)

    # 5. UNIFIED HEAVY TIMBER CART CHASSIS FRAME & BEAMS (車架 + 橫樑 + 鐵件 + 鉚釘)
    cx_f, cy_f = s.xy(4.0, 6.0)
    cx_r, cy_r = s.xy(8.0, 3.0)
    # Heavy front horizontal chassis girder spanning entire cart width (0..8) with iron end-caps
    s.solid += fbox('woodDark', 8.08 * T, 0.082, 0.088, cx_f, cy_f - 0.028, 0.082, mix=0.16)
    for ex_s, nx_s in ((-1, -1), (1, 1)):
        ex = cx_f + ex_s * (4.04 * T + 0.012)
        s.solid += fbox('iron', 0.030, 0.096, 0.102, ex, cy_f - 0.028, 0.082, mix=0.18)
        s.solid.append(smooth_rivet('gold', ex + nx_s * 0.016, cy_f - 0.028, 0.082, r=0.011, normal=(nx_s, 0, 0)))
    # Continuous right longitudinal chassis beam unifying (7,1), (7,2)T, (7,3), (7,4), (7,5) into ONE wheeled cart!
    s.solid += fbox('woodDark', 0.082, 6.02 * T, 0.088, cx_r + 0.026, cy_r, 0.082, mix=0.16)
    # Iron corner gusset plates, wooden mortise-and-tenon joinery pegs (木頭榫接!) & brass rivets along front beams
    for sx in (0.04, 1.04, 6.96, 7.96):
        ix, iy = s.xy(sx, 6.0)
        s.solid += fbox('iron', 0.070, 0.034, 0.11, ix, iy - 0.068, 0.085, mix=0.18)
        s.solid.append(smooth_rivet('gold', ix, iy - 0.086, 0.085, r=0.011, normal=(0, -1, 0)))
    # Visible protruding mortise-and-tenon pegs & iron straps along front apron facing camera!
    for sx in (1.02, 2.02, 5.98, 6.98):
        ix, iy = s.xy(sx, 6.0)
        s.solid += fbox('woodPale', 0.044, 0.036, 0.044, ix, iy - 0.072, 0.082, mix=0.06)
        s.solid.append(smooth_rivet('woodDark', ix, iy - 0.091, 0.082, r=0.010, normal=(0, -1, 0)))
    # Extra hanging wooden/metal soup ladles on a small iron rail along front-left apron (1.15..1.85, z=0.40)
    lx_a0, ly_a0 = s.xy(1.12, 6.0)
    lx_a1, ly_a1 = s.xy(1.88, 6.0)
    s.solid.append(post('iron', (lx_a0, ly_a0 - 0.042, 0.41), (lx_a1, ly_a1 - 0.042, 0.41), 0.009, 0.009, 8, k=2, mix=0.18))
    for cx_ld, sl_ld in ((1.30, 'metal'), (1.50, 'woodPale'), (1.70, 'metal')):
        px_ld, py_ld = s.xy(cx_ld, 6.0)
        s.solid.append(smooth_rivet('gold', px_ld, py_ld - 0.042, 0.41, r=0.010, normal=(0, -1, 0)))
        s.solid.append(post('wood', (px_ld, py_ld - 0.052, 0.40), (px_ld, py_ld - 0.052, 0.19), 0.009, 0.008, 8, k=2, mix=0.08))
        s.solid.append(S.blob(sl_ld, (px_ld, py_ld - 0.054, 0.16), (0.040, 0.024, 0.040), 16, 8, low=-0.7, mix=0.08))
    # Twin front mini warm hanging lantern brackets at cart front corners (0.18, 5.95) & (7.82, 5.95)
    for cx_fl, sign_x in ((0.18, -1), (7.82, 1)):
        fx_l, fy_l = s.xy(cx_fl, 5.96)
        s.solid += fbox('iron', 0.036, 0.036, 0.09, fx_l, fy_l - 0.030, 0.42, mix=0.18)
        s.solid.append(post('iron', (fx_l, fy_l - 0.036, 0.44), (fx_l + sign_x * 0.10, fy_l - 0.09, 0.44), 0.008, 0.008, 8, k=2))
        s.solid += move(mini_warm_lantern(drop=0.04), t=(fx_l + sign_x * 0.10, fy_l - 0.09, 0.44))
    for sx in (1.04, 6.96):
        ix, iy = s.xy(sx, 6.0)
        s.solid += fbox('iron', 0.056, 0.030, 0.44, ix, iy - 0.016, 0.27, mix=0.20)
        for rz in (0.18, 0.32, 0.44):
            s.solid.append(smooth_rivet('gold', ix, iy - 0.032, rz, r=0.010, normal=(0, -1, 0)))
    # Front corner leveling leg blocks flush under girder (0.48, 7.52)
    for sx in (0.48, 7.52):
        lx, ly = s.xy(sx, 5.99)
        s.solid += fbox('iron', 0.10, 0.052, 0.086, lx, ly - 0.018, 0.043, mix=0.22)

    # 6. FOUR `#` NON-COUNTER CORNERS (meaningful soup-stall props, dark low plinths, zero fake counters, zero food!)
    # (0,0)# back-left corner: shorter post tucked cleanly UNDER awning (no poking!) + hanging ladles + 4-tier bamboo steamers!
    s.step([(0.0, 0.0, 0), (1.0, 0.0, 0), (1.0, 1.0, 0), (0.0, 1.0, 0)], 0.08, 'woodDark', 'wood')
    s.put(fbox('wood', 0.10, 0.10, 0.84, 0, 0, 0.42, mix=0.10), 0.20, 0.16, 0.08, 0)  # top=0.92 <= awning underside!
    s.put(fbox('iron', 0.12, 0.12, 0.05, 0, 0, 0.025, mix=0.18), 0.20, 0.16, 0.08, 0)
    s.put(hanging_ladles_rack(), 0.58, 0.16, 0.12, 0)
    s.put(smooth_steamers(n=4, r=0.16), 0.54, 0.54, 0.08, 0)

    # (7,0)# back-right corner: main post carrying the CANTILEVERED HANGING BIG SOUP POT SIGN + utensil barrel + sack!
    s.step([(7.0, 0.0, 0), (8.0, 0.0, 0), (8.0, 1.0, 0), (7.0, 1.0, 0)], 0.08, 'woodDark', 'wood')
    s.put(fbox('wood', 0.12, 0.12, 0.88, 0, 0, 0.44, mix=0.10), 7.82, 0.18, 0.08, 0)  # top=0.96 <= awning underside!
    s.put(fbox('iron', 0.14, 0.14, 0.06, 0, 0, 0.03, mix=0.18), 7.82, 0.18, 0.08, 0)
    s.put(wooden_utensil_barrel(r=0.125, h=0.28), 7.36, 0.36, 0.08, 0)
    s.put(S.sack(0.76, slot='rope', full='trim'), 7.62, 0.68, 0.08, -22)

    # (0,5)# front-left corner: low dark timber chassis deck with edge lip + latched toolbox + coiled rope + hand brush (<= 0.30m!)
    s.step([(0.0, 5.0, 0), (1.0, 5.0, 0), (1.0, 6.0, 0), (0.0, 6.0, 0)], 0.08, 'woodDark', 'wood')
    s.put(dark_toolbox(), 0.38, 5.38, 0.08, 12)
    s.put(smooth_coil_rope(0.115, 3, 0.018), 0.72, 5.66, 0.08, 0)
    # Flat wooden hand-brush tucked beside toolbox
    s.put(fbox('woodPale', 0.22, 0.055, 0.026, 0, 0, 0.013, mix=0.06) + [post('wood', (-0.08, 0, 0.020), (-0.20, 0, 0.028), 0.014, 0.012, 8, k=2)], 0.42, 5.74, 0.08, -20)

    # (7,5)# front-right corner: gas bottle strapped SOLIDLY to (7,4) counter skirt + ONE unified push-handle frame!
    s.step([(7.0, 5.0, 0), (8.0, 5.0, 0), (8.0, 6.0, 0), (7.0, 6.0, 0)], 0.08, 'woodDark', 'wood')
    gx, gy = s.xy(7.42, 5.42)
    s.put(smooth_gas_bottle('water', 0.40, 0.11), 7.42, 5.42, 0.08, 0)
    s.solid += move([S.ring2('iron', (0, 0), 0.122, 0.016, 0.28, n=28, mix=0.18)], t=(gx, gy, 0.0))
    # Iron anchor strut bolting gas safety ring solidly back into the (7,4) cabinet edge!
    s.solid += fbox('iron', 0.032, 0.24, 0.026, gx, gy + 0.20, 0.28, mix=0.18)
    s.put(integrated_push_handles(), 7.98, 5.46, 0.0, 0)

    # 7. SIGNATURE PROPS (100% attached to the cart, wheels TUCKED SNUG against cart body x=8.20!)
    for wz in (1.72, 4.35):
        wx, wy = s.xy(8.20, wz)
        ax0, ay0 = s.xy(7.96, wz)
        # Short chunky bolted axle hub + iron U-clamp flush against cart chassis (NO long stick axle!)
        s.solid.append(post('woodDark', (ax0, ay0, 0.45), (wx, wy, 0.45), 0.068, 0.068, 16, k=2, mix=0.14))
        s.solid += fbox('iron', 0.048, 0.19, 0.19, ax0 + 0.04, ay0, 0.45, mix=0.18)
        for rz in (0.38, 0.52):
            s.solid.append(smooth_rivet('gold', ax0 + 0.066, ay0 - 0.065, rz, r=0.010, normal=(1, 0, 0)))
        s.put(big_cart_wheel(R=0.45, width=0.084, spokes=8, chock=True), 8.20, wz, 0.0, 0)

    # (B) Hero steaming big soup pot signboard HANGING DIRECTLY FROM THE CART'S (7,0)# POST!
    s.put(hanging_soup_pot_bracket(), 7.88, 0.20, 0.0, -8)

    # 8. COHESIVE GROUPED ALLEY EDGES (left wall, right wall, bottom corners — guest queue x=-1 completely OPEN!)
    # Right neighbor wall group: wall-mounted AC on iron L-brackets with conduit pipe + stacked drink crates + 1 plant on saucer!
    s.put(S.aircon(0.58, 0.38, 0.24), 10.65, 0.16, 0.08, 0, to='out')
    for bx_off in (10.42, 10.88):
        s.out += fbox('iron', 0.034, 0.24, 0.032, bx(bx_off), by - 0.12, 0.08, mix=0.20)
        s.out += fbox('iron', 0.034, 0.032, 0.12, bx(bx_off), by - 0.016, 0.04, mix=0.20)
    s.out.append(post('trimDeep', (bx(10.22), by - 0.10, 0.26), (bx(10.22), by - 0.01, 0.26), 0.022, 0.022, 10, k=2))
    s.put(S.drink_crates(2, slots=('water', 'gold'), w=0.34, d=0.25, h=0.18), 9.92, 0.36, 0.0, -4, to='out')
    s.put([cap('potDeep', np.c_[disc(0.115, 24)(0)[0], np.full(24, 0.016)], (0, 0, 1), 0.20), post('potDeep', (0, 0, 0), (0, 0, 0.016), 0.118, 0.108, 24, k=2)], 11.25, 0.42, 0.0, 0, to='out')
    s.put(S.pot_plant('leafy', 1.15, 1, 'pot'), 11.25, 0.42, 0.015, 0, to='out')

    # Left neighbor shutter wall group (tucked strictly between x=-2.90..-1.75 inside the cozy brick alley!)
    s.put(S.drink_crates(2, slots=('red', 'water'), w=0.34, d=0.25, h=0.18), -2.52, 0.38, 0.0, 6, to='out')
    s.put(S.stool_stack(4, 'water', 0.25), -2.02, 0.38, 0.0, -14, to='out')
    s.put(S.folded_table(0.42), -1.35, 0.12, 0.0, 0, to='out')
    s.put(smooth_alley_bicycle('water'), -2.38, 1.98, 0.0, 82, to='out')
    s.put([cap('potDeep', np.c_[disc(0.105, 24)(0)[0], np.full(24, 0.014)], (0, 0, 1), 0.20), post('potDeep', (0, 0, 0), (0, 0, 0.014), 0.108, 0.098, 24, k=2)], -2.52, 3.65, 0.0, 0, to='out')
    s.put(S.pot_plant('leafy', 1.05, 2, 'pot'), -2.52, 3.65, 0.014, 0, to='out')

    # Subtle bottom-left & bottom-right edge-framing alley clusters (clear of front skirt, curb & manhole!)
    s.put(S.stool_stack(3, 'red', 0.24), -1.05, 6.18, 0.0, 18, to='out')
    s.put(S.drink_crates(1, slots=('gold',), w=0.36, d=0.26, h=0.18), -0.46, 6.26, 0.0, -8, to='out')
    s.put(S.stool_stack(3, 'water', 0.24), 8.65, 6.18, 0.0, -16, to='out')
    s.put([cap('potDeep', np.c_[disc(0.105, 24)(0)[0], np.full(24, 0.014)], (0, 0, 1), 0.20), post('potDeep', (0, 0, 0), (0, 0, 0.014), 0.108, 0.098, 24, k=2)], 9.16, 6.20, 0.0, 0, to='out')
    s.put(S.pot_plant('leafy', 0.98, 4, 'pot'), 9.16, 6.20, 0.014, 0, to='out')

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
    """Build 1-1 fine or gentle fine-derived light version (culling only hidden/back/bottom/off-screen faces,
    keeping exact fine silhouettes, smooth 24–32-sided circles, wood planks, rivets & steam curls intact!)."""
    from mathutils.bvhtree import BVHTree
    # ALWAYS keep fine geometry tessellation (LIGHT[0] = False) so lite is derived directly from the fine mesh!
    LIGHT[0] = False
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
        old_eyes = SH.EYES
        SH.EYES = EYES_11
        try:
            drawn = SH.on_screen(np.vstack(V_), np.vstack(F_), EYES_11[:3], px=4.0e-4)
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
            ao = np.ones(len(ao)) if p.slot in SH.DRY else .25 + .75 * ao
            slot = 'kick' if p.slot == 'shade' else p.slot
            p.color = np.stack([p.mix if name == '_shade' else ao, np.full(len(p.v), SH.SLOTS.index(slot) / 63), p.mix], 1)
            if light and name != '_shade' and len(p.f):
                old_eyes = SH.EYES
                SH.EYES = EYES_11
                try:
                    k = SH.in_sight(p.v, p.f, tree) | getattr(p, 'drawn', False)
                finally:
                    SH.EYES = old_eyes
                if name == '_out' and p.slot in ('pave', 'paveB', 'road', 'paveDeep'):
                    c, z = p.v[p.f].mean(1), np.ptp(p.v[p.f][:, :, 2], axis=1)
                    k |= (z < .02) & (c[:, 2] < .05) & (np.abs(c[:, 0]) < 8.5) & (np.abs(c[:, 1]) < 6.0)
                if not k.any():
                    continue
                p.f = p.f[k]
            done.append(p)
        out[name] = SH.weld(done) if done else (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32), np.zeros((0, 3), np.float32), np.zeros((0, 3), np.float32))
    LIGHT[0] = False
    return s, out


def build_standalone(out_dir, fast=False, fine_only=False):
    os.makedirs(out_dir, exist_ok=True)
    info = None
    modes = (False,) if fine_only else ((True,) if fast else (False, True))
    for lite in modes:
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


def run_qa(out_dir, fast=False, fine_only=False):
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
    modes = (False,) if fine_only else ((True,) if fast else (True, False))
    for lite in modes:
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
    fine_only = bool(os.environ.get('FINE_ONLY'))
    build_standalone(out, fast=fast, fine_only=fine_only)
    if os.environ.get('QA'):
        sys.exit(1 if run_qa(out, fast=fast, fine_only=fine_only) else 0)
