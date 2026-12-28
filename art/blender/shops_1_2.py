"""1-2 (麵攤開張 / Noodle Stall Opens): bespoke covered Taiwanese arcade noodle stall (騎樓麵攤).
Completely redesigned with ZERO shared shell/cabinet/floor helpers from 1-1/1-3/1-4:
  - Right exterior is a TRUE covered arcade corridor (騎樓走廊): floral cement corridor tiles
    (花磚), TWO grand vintage-tiled forest-green square pillars (墨綠大方柱, sightline-checked
    0 occluded for guests at x=9!), stone curb, dark asphalt road (馬路) with white edge stripe,
    and a row of 3 parked Taiwanese scooters (一排停好的機車)!
  - Interior floor: crisp white & sage-green small checkerboard square tiles (白綠小方磚),
    contrasting sharply with the outside floral corridor tiles & dark asphalt — NO divider line!
  - Oversized hanging drying noodle rack (大晾麵架) mounted prominently on INNER LEFT WALL
    (facing +X straight toward camera!), paired with a sculpted hand-cranked noodle-pressing
    machine (壓麵機) and tied canvas flour sacks (麵粉袋).
  - Front noodle-boiling counter: brushed stainless steel top (不鏽鋼檯面) with a prominent row
    of 6 hanging bamboo noodle strainer ladles (竹撈麵杓) across the FRONT apron facing camera!
  - Center vertical island: thick rounded-pill-end wooden dough workbench (厚木麵案) with subtle
    dusted flour smudges along the outer edges (playable board cells stay crisp & clean).

Single-screen standalone shop (9x7), FINE version only (no lite version yet).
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

# Crisp emerald-arcade + white/green small square tiles + floral corridor tiles + dark asphalt road!
PAL_12 = dict(
    wall='#e8e6de',         # weathered cream arcade plaster
    wallDeep='#bfbdb4',
    wain='#285944',         # deep forest-green arcade pillar / tile trim (墨綠大方柱)
    wainB='#367056',
    wainDeep='#1a3c2d',
    trim='#eeeae0',         # calm warm off-white floral tile base (quiet under guests!)
    trimDeep='#d8d5cc',
    reveal='#e6e8e1',
    cap='#224d3a',          # dark green glazed pillar cap
    capDeep='#153225',
    tile='#eef1ea',         # white small square interior tiles (白綠小方磚)
    tileB='#92b49f',        # sage-green small square interior tiles
    grout='#b4bdb6',
    brick='#dfd9cc',        # quiet warm beige arcade corridor floral tile base
    brickB='#ddd0c3',       # very soft muted terracotta-blush diamond (調淡不搶客人!)
    brickDeep='#cfd8cf',    # very soft muted pale sage diamond (調淡不搶客人!)
    mortar='#d8d4ca',
    kick='#2c3732',
    cab='#32644e',          # forest-green enameled stall cabinet frame
    cabDeep='#1e4132',
    cabDoor='#427860',
    top='#c5cfd4',          # brushed stainless steel front cooking counter (不鏽鋼檯面)
    topDeep='#919fa6',
    knob='#e4b550',         # brass hooks, strainer ferrules, crank knob
    wood='#a47040',         # thick butcher-block dough island wood (厚木麵案)
    woodDark='#684223',     # dark oak legs, drying rack brackets, strainer rim
    woodPale='#e5c896',     # fresh bamboo poles, strainer mesh, flour sacks
    cloth='#e9e3d0',        # clean folded linen dough cloths
    rope='#be9f6c',
    metal='#c6d0d5',        # stainless steel noodle-press machine & rolling shutter
    metalDark='#748086',    # dark steel tracks, rollers
    iron='#3c4240',         # wrought-iron brackets & scooter tires
    lamp='#285944',         # emerald enameled pendant shades
    lampDeep='#17382a',
    bulb='#fff1c5',
    pave='#c9b79f',         # warm floral corridor base (騎樓花磚)
    paveB='#d8cab4',
    paveDeep='#8c7963',
    road='#50555c',         # dark asphalt street (馬路!)
    roadDeep='#3b3f45',     # wheel shadow / curb edge
    line='#e8e6dd',         # crisp white road edge stripe
    pot='#b06444',          # terracotta tile accent / scooter red
    potDeep='#7a3f28',
    red='#c84c3a',          # red paper noodle tie-bands & parked scooter
    gold='#e8b853',         # brass noodle hooks & sign accents
    crisp='#c78b46',
    foam='#f7f4ec',         # dusted flour smudges (麵粉痕跡!) & steam
    slate='#42494a',
    water='#5b8ca3',        # dusty blue parked scooter
    waterDeep='#3c6375',
    leaf='#638e59',         # single pot plant
    leafDark='#3d6037',
    leafB='#84ab78',
    petalA='#ecc69e',
    petalB='#f6e7c1',       # golden-cream hanging drying noodles (掛晾麵條!)
    petalC='#cf8262',
    grass='#7f9670',
    grassDeep='#596f4d',
    chalk='#f4f2ea',
    ember='#dc5c3c',
    glass='#cde3e4',
    glassDeep='#a0c2c6',
    shine='#ffffff',
)


# ------------------------------------------------------------------ local geometry helpers (bespoke for 1-2)
def bx2(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=0.06, bottom=True):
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


def tube2(slot, pts, radii, sides=8, mix=0.04):
    P = np.asarray(pts, float)
    R = np.asarray([radii] * len(P), float) if np.isscalar(radii) else np.asarray(radii, float)
    m = len(P)
    ang = np.linspace(0.0, math.tau, sides, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    rings, norms, prev_n = [], [], None
    for i in range(m):
        t = unit((P[1] - P[0])[None])[0] if i == 0 else (unit((P[-1] - P[-2])[None])[0] if i == m - 1 else unit((P[i + 1] - P[i - 1])[None])[0])
        if prev_n is None:
            ref = V(0, 1, 0) if abs(t[1]) < 0.85 else V(1, 0, 0)
            n = unit(np.cross(ref, t)[None])[0]
        else:
            n = prev_n - t * float(prev_n @ t)
            n = unit(n[None])[0] if np.linalg.norm(n) > 1e-4 else unit(np.cross(V(0, 1, 0) if abs(t[1]) < 0.85 else V(1, 0, 0), t)[None])[0]
        b = unit(np.cross(t, n)[None])[0]
        prev_n = n
        rn = ca[:, None] * n[None] + sa[:, None] * b[None]
        rings.append(P[i][None] + rn * R[i])
        norms.append(rn)
    out = [skin(slot, rings, norms, mix=mix, loop=True)]
    out.append(P_(slot, rings[0], [(0, i + 1, i) for i in range(1, sides - 1)], np.tile(-unit((P[1] - P[0])[None])[0], (sides, 1)), mix + 0.08))
    out.append(P_(slot, rings[-1], [(0, i, i + 1) for i in range(1, sides - 1)], np.tile(unit((P[-1] - P[-2])[None])[0], (sides, 1)), mix))
    return out


# ------------------------------------------------------------------ floors: white-green square tiles INSIDE | floral corridor tiles + asphalt street OUTSIDE
def interior_white_green_tiles(s):
    """crisp white & sage-green small checkerboard square tiles (白綠小方磚) covering x=0..9, z=0..7 (chamfer clipped)"""
    xa0, ya0 = s.xy(0.0, 7.0)
    xa1, ya1 = s.xy(9.0, 0.0)
    # Inset grout base slightly and clip chamfered right-rear corner (7.86, 0) -> (8.82, 0.78)
    cx_ch, cy_ch0 = s.xy(7.86, 0.0)
    cx_ch1, cy_ch1 = s.xy(8.82, 0.78)
    s.solid.append(S.quad('grout', [(xa0 + 0.012, ya0 + 0.012, -0.002), (xa1 - 0.012, ya0 + 0.012, -0.002),
                                    (xa1 - 0.012, cy_ch1, -0.002), (cx_ch, ya1 - 0.012, -0.002),
                                    (xa0 + 0.012, ya1 - 0.012, -0.002)][:4], (0, 0, 1), 0.14))
    # Add chamfered cap triangle for the back-left corner so base covers everything cleanly inside walls
    s.solid.append(P_('grout', [(xa0 + 0.012, ya0 + 0.012, -0.002), (xa1 - 0.012, ya0 + 0.012, -0.002),
                                (xa1 - 0.012, cy_ch1, -0.002), (cx_ch, ya1 - 0.012, -0.002), (xa0 + 0.012, ya1 - 0.012, -0.002)],
                      [(0, 1, 2), (0, 2, 3), (0, 3, 4)], np.tile(V(0, 0, 1), (5, 1)), 0.14))
    # Remove unused earlier 4-vert quad (overwrite cleanly by popping)
    s.solid.pop(-2)
    sz = 0.25   # 3x3 small tiles per cell!
    nx = int(round((xa1 - xa0) / sz))
    ny = int(round((ya1 - ya0) / sz))
    cw, ch = (xa1 - xa0) / nx, (ya1 - ya0) / ny
    gap = 0.006
    for r in range(ny):
        for c in range(nx):
            mx = xa0 + (c + 0.5) * cw
            my = ya0 + (r + 0.5) * ch
            gx, gz = mx / T + 4.5, 3.5 - my / T
            # Clip tiles outside the chamfered right-rear corner wall (7.86,0)->(8.82,0.78)
            if (gx > 7.86 and gz < (gx - 7.86) * (0.78 / (8.82 - 7.86))) or gx > 8.86:
                continue
            px0, px1 = xa0 + c * cw + gap * 0.5, xa0 + (c + 1) * cw - gap * 0.5
            py0, py1 = ya0 + r * ch + gap * 0.5, ya0 + (r + 1) * ch - gap * 0.5
            sl = 'tile' if (r + c) % 2 == 0 else 'tileB'
            tone = 0.02 + 0.05 * ((r * 3 + c * 5) % 4)
            s.solid.append(S.quad(sl, [(px0, py0, 0.0), (px1, py0, 0.0), (px1, py1, 0.0), (px0, py1, 0.0)], (0, 0, 1), tone))


def arcade_floral_corridor_and_road(s):
    """REAL Taiwanese covered arcade corridor (騎樓花磚) on left/right/front + curb + dark asphalt road (馬路)!"""
    # Base asphalt road covering entire outer plane at z=-0.016
    s.out.append(S.quad('road', [(*s.xy(-8.0, -5.0), -0.016), (*s.xy(19.0, -5.0), -0.016),
                                 (*s.xy(19.0, 12.0), -0.016), (*s.xy(-8.0, 12.0), -0.016)], (0, 0, 1), 0.08))
    # Subtle tire-track road wear strips on asphalt (x > 11.4)
    for rx_t in (12.1, 13.4):
        s.out.append(S.quad('roadDeep', [(*s.xy(rx_t, -4.0), -0.014), (*s.xy(rx_t + 0.45, -4.0), -0.014),
                                         (*s.xy(rx_t + 0.45, 11.0), -0.014), (*s.xy(rx_t, 11.0), -0.014)], (0, 0, 1), 0.24))
    # Crisp white street edge line along the right curb (x=11.35)
    s.out.append(S.quad('line', [(*s.xy(11.32, -4.0), -0.012), (*s.xy(11.46, -4.0), -0.012),
                                 (*s.xy(11.46, 11.0), -0.012), (*s.xy(11.32, 11.0), -0.012)], (0, 0, 1), 0.04))
    # Dashed road lane markings further right (x=13.5)
    for zr in np.arange(-2.0, 10.5, 2.2):
        s.out.append(S.quad('line', [(*s.xy(13.50, zr), -0.012), (*s.xy(13.64, zr), -0.012),
                                     (*s.xy(13.64, zr + 1.05), -0.012), (*s.xy(13.50, zr + 1.05), -0.012)], (0, 0, 1), 0.08))
    # Stone curb step separating arcade floral corridor (x=-6.0..11.05, z=-1.0..8.6) from asphalt road!
    xa0, ya0 = s.xy(-6.0, 8.6)
    xa1, ya1 = s.xy(11.05, -0.5)
    # Use calm warm cream backing (ZERO dark brown grid lines between floral tiles!)
    s.out.append(S.quad('trim', [(xa0, ya0, -0.006), (xa1, ya0, -0.006), (xa1, ya1, -0.006), (xa0, ya1, -0.006)], (0, 0, 1), 0.08))
    s.out += bx2('mortar', 0.18, ya1 - ya0, 0.016, xa1 + 0.09, (ya0 + ya1) * 0.5, -0.008, mix=0.12)
    # Front curb edge along z=8.6
    s.out += bx2('mortar', xa1 - xa0 + 0.18, 0.18, 0.016, (xa0 + xa1) * 0.5, ya0 - 0.09, -0.008, mix=0.12)
    # Softened seamless floral cement tiles (花磚 — NO brown grid lines, calm muted diamonds so guests stand out!)
    sz = 0.375
    nx = int(round((xa1 - xa0) / sz))
    ny = int(round((ya1 - ya0) / sz))
    cw, ch = (xa1 - xa0) / nx, (ya1 - ya0) / ny
    for r in range(ny):
        for c in range(nx):
            mx = xa0 + (c + 0.5) * cw
            my = ya0 + (r + 0.5) * ch
            gx = mx / T + 4.5
            gz = 3.5 - my / T
            # Skip deep inside stall where white-green square tiles sit (keep floral corridor behind chamfer corner!)
            in_chamfer = gx > 7.86 and gz < (gx - 7.86) * (0.78 / (8.82 - 7.86)) - 0.14
            if 0.02 < gx < 8.86 and 0.02 < gz < 6.96 and not in_chamfer:
                continue
            hw, hh = cw * 0.5, ch * 0.5
            s.out.append(S.quad('trim', [(mx - hw, my - hh, -0.004), (mx + hw, my - hh, -0.004), (mx + hw, my + hh, -0.004), (mx - hw, my + hh, -0.004)], (0, 0, 1), 0.03 + 0.03 * ((r + c) % 2)))
            # Soft muted coral-blush & pale-sage diamond floral motif (zero harsh coffee grid!)
            q = hw * 0.68
            s.out.append(S.quad('brickB' if (r + c) % 2 == 0 else 'brickDeep',
                                [(mx, my - q, -0.003), (mx + q, my, -0.003), (mx, my + q, -0.003), (mx - q, my, -0.003)], (0, 0, 1), 0.0))
            k = hw * 0.28
            s.out.append(S.quad('trim', [(mx - k, my - k, -0.002), (mx + k, my - k, -0.002), (mx + k, my + k, -0.002), (mx - k, my + k, -0.002)], (0, 0, 1), 0.02))


# ------------------------------------------------------------------ grand vintage-tiled forest-green square arcade pillars (墨綠大方柱)
def grand_arcade_pillar(w=0.44, h=1.42):
    """chunky vintage ceramic-tiled forest-green square arcade pillar standing on z=0:
    1. Chamfered concrete plinth base
    2. Glazed dark-green small ceramic tile cladding with crisp grout bands
    3. Cream-and-brass vintage corner badge & molded capital crown"""
    out = []
    out += bx2('mortar', w + 0.08, w + 0.08, 0.16, 0, 0, 0.08, mix=0.12)
    out += bx2('trim', w + 0.05, w + 0.05, 0.036, 0, 0, 0.178, mix=0.06)
    sh0, sh1 = 0.196, h - 0.16
    out += bx2('wainDeep', w, w, sh1 - sh0, 0, 0, (sh0 + sh1) * 0.5, mix=0.18)
    # 5 horizontal rows of glazed vintage green square tiles wrapping all 4 pillar sides!
    rows = 5
    rh = (sh1 - sh0) / rows
    for r in range(rows):
        rz = sh0 + (r + 0.5) * rh
        for col in (-1, 0, 1):
            off = col * (w * 0.31)
            sl = 'wain' if (r + col) % 2 == 0 else 'wainB'
            out += bx2(sl, w * 0.28, 0.014, rh - 0.014, off, -w * 0.5 - 0.003, rz, mix=0.04)
            out += bx2(sl, w * 0.28, 0.014, rh - 0.014, off, w * 0.5 + 0.003, rz, mix=0.08)
            out += bx2(sl, 0.014, w * 0.28, rh - 0.014, -w * 0.5 - 0.003, off, rz, mix=0.06)
            out += bx2(sl, 0.014, w * 0.28, rh - 0.014, w * 0.5 + 0.003, off, rz, mix=0.06)
    # Small vintage ivory-and-brass medallion band
    out += bx2('trim', w * 0.34, 0.020, 0.14, 0, -w * 0.5 - 0.010, sh0 + (sh1 - sh0) * 0.62, mix=0.04)
    out += bx2('gold', w * 0.20, 0.024, 0.08, 0, -w * 0.5 - 0.012, sh0 + (sh1 - sh0) * 0.62, mix=0.08)
    # Molded capital crown
    out += bx2('cap', w + 0.06, w + 0.06, 0.075, 0, 0, h - 0.122, mix=0.10)
    out += bx2('trim', w + 0.10, w + 0.10, 0.042, 0, 0, h - 0.062, mix=0.04)
    out += bx2('capDeep', w + 0.13, w + 0.13, 0.038, 0, 0, h - 0.019, mix=0.14)
    return out


# ------------------------------------------------------------------ HUGE hero drying noodle rack, noodle-press machine & flour sacks
def grand_noodle_rack(w=2.45, seed=122):
    """oversized double-tier bamboo drying noodle rack (大晾麵架) facing -Y (rotate +X for inner left wall!):
    thick carved oak scroll brackets, twin bamboo drying bars, 22 plump golden-wheat noodle bundles
    tied with red paper bands hanging prominently into camera view!"""
    rng = np.random.default_rng(seed)
    out = []
    for bx_p in (-w * 0.45, 0.0, w * 0.45):
        out += bx2('woodDark', 0.056, 0.030, 0.62, bx_p, -0.015, 0.04, mix=0.14)
        out += bx2('wood', 0.048, 0.16, 0.050, bx_p, -0.080, 0.26, mix=0.08)
        out.append(post('woodDark', (bx_p, -0.02, 0.10), (bx_p, -0.14, 0.25), 0.018, 0.018, 8, k=2, mix=0.16))
        out += bx2('wood', 0.042, 0.10, 0.044, bx_p, -0.050, 0.01, mix=0.10)
    tiers = [(0.275, -0.145, 18, 0.34, 0.44), (0.02, -0.085, 16, 0.34, 0.42)]
    for rz, ry, n_h, l0, l1 in tiers:
        out.append(post('woodPale', (-w * 0.50, ry, rz), (w * 0.50, ry, rz), 0.019, 0.019, 14, k=2, mix=0.05))
        for ex in (-w * 0.505, w * 0.505):
            out.append(post('woodDark', (ex - 0.014, ry, rz), (ex + 0.014, ry, rz), 0.024, 0.024, 12, k=2, mix=0.16))
        for i, x in enumerate(np.linspace(-w * 0.42, w * 0.42, n_h)):
            if any(abs(x - b) < 0.075 for b in (-w * 0.45, 0.0, w * 0.45)):
                continue
            L = float(rng.uniform(l0, l1))
            sway = float(rng.uniform(-0.020, 0.020))
            rad = float(rng.uniform(0.022, 0.028))
            pts = [
                (x, ry + 0.024, rz - L * 0.85), (x, ry + 0.028, rz - 0.02), (x, ry + 0.008, rz + 0.028),
                (x, ry - 0.026, rz + 0.012), (x + sway * 0.4, ry - 0.032, rz - L * 0.35),
                (x + sway, ry - 0.028, rz - L * 0.72), (x + sway * 1.15, ry - 0.022, rz - L),
            ]
            rs = [rad * 0.82, rad * 0.90, rad, rad * 0.96, rad * 0.92, rad * 0.86, rad * 0.70]
            out += tube2('petalB' if i % 3 != 0 else 'trim', pts, rs, sides=8, mix=0.03 + 0.06 * (i % 2))
            if i % 3 == 1:
                out.append(post('red', (x - 0.004, ry - 0.030, rz - 0.088), (x + 0.004, ry - 0.030, rz - 0.062), rad * 1.14, rad * 1.14, 10, k=2, mix=0.05))
    return out


def noodle_press_machine():
    """sculpted vintage Taiwanese hand-cranked noodle-pressing machine (壓麵機) standing on floor/plinth:
    wooden table stand, heavy cast-iron frame, twin chrome rollers, hopper funnel, crank handle & dough sheet!"""
    out = []
    # Sturdy timber base stand (z=0..0.34)
    for sx in (-0.18, 0.18):
        for sy in (-0.13, 0.13):
            out.append(post('woodDark', (sx, sy, 0.0), (sx, sy, 0.32), 0.026, 0.030, 8, k=2, mix=0.16))
    out += bx2('wood', 0.44, 0.34, 0.044, 0, 0, 0.34, mix=0.08)
    # Cast-iron side housings (layer 1+2)
    for sx in (-0.14, 0.14):
        out += bx2('metalDark', 0.048, 0.24, 0.24, sx, 0, 0.48, mix=0.16)
    # Twin gleaming chrome press rollers + brass dial knob
    for rz in (0.45, 0.52):
        out.append(post('metal', (-0.13, 0.0, rz), (0.13, 0.0, rz), 0.036, 0.036, 18, k=2, mix=0.04))
    out += bx2('metal', 0.26, 0.12, 0.09, 0, 0.06, 0.61, mix=0.06)   # top feed chute
    # Pressed cream dough sheet rolling cleanly out the front chute!
    out.append(S.quad('petalB', [(-0.10, -0.02, 0.49), (0.10, -0.02, 0.49), (0.10, -0.17, 0.37), (-0.10, -0.17, 0.37)], (0, -0.7, 0.7), 0.03))
    # Big hand-crank arm & turned wooden grip on right side!
    out.append(post('iron', (0.165, 0.0, 0.49), (0.24, 0.0, 0.49), 0.016, 0.016, 10, k=2))
    out.append(post('iron', (0.23, 0.0, 0.49), (0.23, -0.11, 0.58), 0.012, 0.012, 8, k=2))
    out.append(post('woodDark', (0.23, -0.11, 0.58), (0.31, -0.11, 0.58), 0.020, 0.020, 12, k=2, mix=0.12))
    return out


def flour_sacks_pair():
    """two plump tied canvas flour sacks (麵粉袋) with warm woven patch emblem (NO text!)"""
    out = []
    for ox, oy, sc, yaw in ((-0.12, 0.0, 1.0, 12), (0.14, 0.06, 0.86, -18)):
        sk = S.sack(0.95 * sc, slot='woodPale', full='trim')
        sk += [post('red', (-0.05 * sc, -0.08 * sc, 0.20 * sc), (0.05 * sc, -0.08 * sc, 0.20 * sc), 0.012 * sc, 0.012 * sc, 8, k=2)]
        a = math.radians(yaw)
        R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        out += move(sk, R, (ox, oy, 0.0))
    return out


def bamboo_ladle_hero(scale=1.0):
    """chunky sculpted Taiwanese bamboo noodle strainer ladle (竹撈麵杓) hanging from origin z=0, facing -Y"""
    out = tube2('gold', [(0, 0, 0.024), (0, -0.016, 0.0), (0, 0, -0.020)], 0.006 * scale, sides=6, mix=0.06)
    out.append(post('woodPale', (0, -0.016, -0.014), (0, -0.020, -0.22 * scale), 0.013 * scale, 0.016 * scale, 10, k=2, mix=0.06))
    out += bx2('gold', 0.044 * scale, 0.032 * scale, 0.034 * scale, 0, -0.024, -0.225 * scale, mix=0.08)
    r, cz, cy = 0.095 * scale, -0.32 * scale, -0.032
    pts = [(math.cos(a) * r, cy - 0.016 * scale, cz + math.sin(a) * r) for a in np.linspace(0, math.tau, 24, endpoint=False)]
    for i in range(24):
        out.append(post('woodDark', pts[i], pts[(i + 1) % 24], 0.012 * scale, 0.012 * scale, 6, k=2, mix=0.12))
    prof = [(r * 0.90, 0.0), (r * 0.78, 0.03 * scale), (r * 0.50, 0.06 * scale), (0.0, 0.072 * scale),
            (0.0, 0.080 * scale), (r * 0.56, 0.068 * scale), (r * 0.84, 0.034 * scale), (r * 0.96, 0.0)]
    Rx = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    out += move([S.lathe('woodPale', prof, 24, (0, 0, 0), mix=0.08)], Rx, (0, cy + 0.008, cz))
    for a in np.linspace(0, math.tau, 8, endpoint=False):
        out.append(post('wood', (math.cos(a) * r * 0.94, cy - 0.010 * scale, cz + math.sin(a) * r * 0.94),
                        (0.0, cy - 0.056 * scale, cz), 0.0045 * scale, 0.0045 * scale, 6, k=2, mix=0.18))
    return out


# ------------------------------------------------------------------ counters: stainless front boil line + rounded thick-wood dough island!
def arcade_counter_custom(s, pts, top_slot='top', body_slot='cab', front_slot='cabDoor', doors_spec=(), joints=(), slats_sides=False, curtains=()):
    p = [(*s.xy(x, z), rr * T) for x, z, rr in pts]
    s.waist += [[x, z] for x, z, rr in pts if 0.45 < rr and [x, z] not in s.waist]
    a = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
    O = K.plan(p if a > 0 else p[::-1], Q(0.22, 0.32))
    s.solid += K.counter(O, [(*s.xy(x, z), yaw, w) for x, z, yaw, w in doors_spec], body=body_slot, front=front_slot, top=top_slot)
    for a_, b_ in joints:
        a_, b_ = s.xy(*a_), s.xy(*b_)
        d = unit((b_ - a_)[None])[0]
        n = np.array([-d[1], d[0]]) * 0.0028
        s.solid.append(S.quad('woodDark' if top_slot == 'wood' else f'{top_slot}Deep', [(*(a_ + n), TOP + 0.0012), (*(a_ - n), TOP + 0.0012), (*(b_ - n), TOP + 0.0012), (*(b_ + n), TOP + 0.0012)], (0, 0, 1), 0.16))
    if slats_sides:
        s.solid += K.slats(O, 0.12, TOP - 0.058, 0.032, pitch=0.145, slot=body_slot, gap=0.008)
    s.solid.append(solid('cabDeep', lambda i=0.: O(0.022 + i), [(0.016, 0.055, 0, -1), (0, 0.055, 1, 0), (0, 0.120, 1, 0), (0.016, 0.120, 0, 1)], 0.16))
    s.solid.append(solid('metalDark' if top_slot == 'top' else 'woodDark', lambda i=0.: O(0.026 + i), [(0.014, TOP - 0.064, 0, -1), (0, TOP - 0.064, 1, 0), (0, TOP - 0.038, 1, 0), (0.014, TOP - 0.038, 0, 1)], 0.12))
    for cx, cz, yaw_deg, cw in curtains:
        mx, my = s.xy(cx, cz)
        Ry = math.radians(yaw_deg)
        Rm = np.array([[math.cos(Ry), -math.sin(Ry), 0], [math.sin(Ry), math.cos(Ry), 0], [0, 0, 1]])
        flat = bx2('kick', cw, 0.020, 0.30, 0, 0.008, 0.27, mix=0.35)
        flat.append(post('woodPale', (-cw * 0.52, -0.024, 0.42), (cw * 0.52, -0.024, 0.42), 0.008, 0.008, 8, k=2))
        for k_p in range(6):
            px = (k_p - 2.5) * (cw / 6.0)
            flat += bx2('cloth' if k_p % 2 == 0 else 'tileB', cw / 6.0 - 0.006, 0.018 + 0.010 * (k_p % 2), 0.26, px, -0.022, 0.28, mix=0.04 * (k_p % 2))
        s.solid += move(flat, Rm, (mx, my, 0.0))
    pm, mm = O(0.070)
    s.shade.append(K.shade(np.vstack([pm, pm[:1]]), np.vstack([mm, mm[:1]]), 0.20, 0.0024))
    return O


# ------------------------------------------------------------------ main 1-2 shop builder
def shop_1_2():
    pts = [(-.02, -.02, 0), (7.86, -.02, 0), (8.82, 0.80, 0), (8.82, 7.02, 0), (-.02, 7.02, 0)]
    s = Shop(
        '1-2',
        VENUE,
        MAP_12,
        pts,
        lambda x, z: np.full(np.shape(z), HIGH),
        None,
        dict(plates=[[0, 1], [0, 5]]),
        PAL_12,
    )

    # 1. CONTRASTING FLOORS: white-green small square tiles INSIDE | floral corridor tiles + asphalt road + parked scooters OUTSIDE!
    arcade_floral_corridor_and_road(s)
    interior_white_green_tiles(s)

    bx = lambda c: float(s.xy(c, 0)[0])
    by = float(s.xy(0, 0)[1]) + 0.04
    lx = float(s.xy(0, 0)[0]) - 0.04
    zy = lambda r: float(s.xy(0, r)[1])

    # 2. BACK WHITE-GREEN TILED WALL + CHAMFERED RIGHT-REAR CORNER + TALL INNER LEFT WALL
    s.solid += move(bx2('wall', (7.86 - (-6.8)) * T, 0.26, HIGH, 0, 0.13, HIGH / 2, mix=0.08), t=(bx((-6.8 + 7.86) * 0.5), by, 0.0))
    s.solid += move(bx2('cap', (7.86 - (-6.8)) * T + 0.04, 0.34, 0.07, 0, 0.13, HIGH + 0.035, mix=0.14), t=(bx((-6.8 + 7.86) * 0.5), by, 0.0))
    # Back ceramic tile backsplash inside stall
    s.solid += move(bx2('tile', 7.86 * T, 0.022, 1.38, 0, -0.011, 0.69, mix=0.04), t=(bx(3.93), by, 0.0))
    s.solid += move(bx2('wain', 7.88 * T, 0.046, 0.070, 0, -0.020, 1.40, mix=0.10), t=(bx(3.93), by, 0.0))
    # Subtle horizontal green tile stripes on back wall so it reads crisp in B&W!
    for rz_t in (0.56, 0.88, 1.18):
        s.solid += move(bx2('tileB', 7.84 * T, 0.026, 0.032, 0, -0.013, rz_t, mix=0.08), t=(bx(3.93), by, 0.0))

    # Chamfered right-rear corner wall (7.86, 0.0) -> (8.82, 0.78) — matched ceramic tile backsplash, green stripes, dado & corner pilasters!
    p_c0, p_c1 = (bx(7.86), by), (float(s.xy(8.82, 0)[0]), zy(0.78))
    d_c = np.array(p_c1) - np.array(p_c0)
    L_c = float(np.linalg.norm(d_c))
    ang_c = math.degrees(math.atan2(d_c[1], d_c[0]))
    Rm_c = np.array([[math.cos(math.radians(ang_c)), -math.sin(math.radians(ang_c)), 0],
                     [math.sin(math.radians(ang_c)), math.cos(math.radians(ang_c)), 0], [0, 0, 1]])
    mid_c = (np.array(p_c0) + np.array(p_c1)) * 0.5
    CH_H = 1.48
    s.solid += move(bx2('wall', L_c + 0.16, 0.24, CH_H, 0, 0.12, CH_H / 2, mix=0.08), Rm_c, (mid_c[0], mid_c[1], 0.0))
    s.solid += move(bx2('tile', L_c + 0.04, 0.022, 1.38, 0, -0.011, 0.69, mix=0.04), Rm_c, (mid_c[0], mid_c[1], 0.0))
    for rz_t in (0.56, 0.88, 1.18):
        s.solid += move(bx2('tileB', L_c + 0.04, 0.026, 0.032, 0, -0.013, rz_t, mix=0.08), Rm_c, (mid_c[0], mid_c[1], 0.0))
    s.solid += move(bx2('wain', L_c + 0.06, 0.040, 0.44, 0, -0.018, 0.22, mix=0.10), Rm_c, (mid_c[0], mid_c[1], 0.0))
    s.solid += move(bx2('wain', L_c + 0.08, 0.046, 0.070, 0, -0.020, 1.40, mix=0.10), Rm_c, (mid_c[0], mid_c[1], 0.0))
    s.solid += move(bx2('cap', L_c + 0.22, 0.30, 0.065, 0, 0.12, CH_H + 0.032, mix=0.14), Rm_c, (mid_c[0], mid_c[1], 0.0))
    # Corner green trim pilasters cleanly bridging both ends of the chamfer wall!
    s.solid += move(bx2('wain', 0.16, 0.30, CH_H + 0.02, 0, 0.10, CH_H / 2, mix=0.12), t=(p_c0[0], p_c0[1], 0.0))
    s.solid += move(bx2('cap', 0.22, 0.34, 0.068, 0, 0.10, CH_H + 0.034, mix=0.14), t=(p_c0[0], p_c0[1], 0.0))
    s.solid += move(bx2('wain', 0.16, 0.24, CH_H + 0.02, 0, 0.04, CH_H / 2, mix=0.12), t=(p_c1[0], p_c1[1], 0.0))
    s.solid += move(bx2('cap', 0.22, 0.28, 0.068, 0, 0.04, CH_H + 0.034, mix=0.14), t=(p_c1[0], p_c1[1], 0.0))

    # TALL LEFT INNER WALL (h = 1.48m!) so the BIG hanging drying noodle rack & press machine show FULL inside 667x325!
    LH = 1.48
    s.solid += move(bx2('wall', 0.20, 7.04 * T, LH, -0.10, 0, LH / 2, mix=0.08), t=(lx, zy(3.5), 0.0))
    s.solid += move(bx2('cap', 0.26, 7.08 * T, 0.065, -0.10, 0, LH + 0.032, mix=0.14), t=(lx, zy(3.5), 0.0))
    # Green lower dado accent stripe along inner left wall
    s.solid += move(bx2('wain', 0.028, 7.00 * T, 0.54, 0.012, 0, 0.27, mix=0.08), t=(lx, zy(3.5), 0.0))

    # Left neighbor storefront closed rolling shutter & awning
    s.out += move(bx2('metalDark', 3.4 * T, 0.04, 1.50, 0, -0.01, 0.75, mix=0.22), t=(bx(-2.65), by, 0.0))
    for i in range(13):
        sz0 = 0.08 + i * 0.108
        s.out.append(S.quad('metal', [(bx(-4.30), by - 0.032, sz0), (bx(-1.00), by - 0.032, sz0), (bx(-1.00), by - 0.032, sz0 + 0.090), (bx(-4.30), by - 0.032, sz0 + 0.090)], (0, -1, 0), 0.06 + 0.10 * (i % 2)))
    s.out += move(bx2('wain', 3.55 * T, 0.42, 0.10, 0, -0.20, 1.52, mix=0.08), t=(bx(-2.65), by, 0.0))
    # Far-right background neighbor arcade wall (behind corridor & parked scooters!)
    s.out += move(bx2('wall', 7.2 * T, 0.26, HIGH, 0, 0.13, HIGH / 2, mix=0.08), t=(bx(12.2), by, 0.0))
    s.out += move(bx2('cap', 7.2 * T + 0.04, 0.34, 0.07, 0, 0.13, HIGH + 0.035, mix=0.14), t=(bx(12.2), by, 0.0))
    s.out += move(bx2('wain', 7.2 * T, 0.06, 0.46, 0, -0.02, 0.23, mix=0.10), t=(bx(12.2), by, 0.0))

    # Electric meter + glass pane (keeps shop_1-2_glass non-empty!)
    s.solid += move(S.meter(), t=(bx(-0.18), by - 0.055, 0.72))
    s.glass.append(S.quad('glass', [(bx(-0.18) - 0.04, by - 0.120, 0.70), (bx(-0.18) + 0.04, by - 0.120, 0.70), (bx(-0.18) + 0.04, by - 0.120, 0.78), (bx(-0.18) - 0.04, by - 0.120, 0.78)], (0, -1, 0), 0.1))

    # 3. TWO GRAND FOREST-GREEN TILED SQUARE ARCADE PILLARS (墨綠大方柱) FORMING THE RIGHT CORRIDOR!
    # Positioned at x=10.55 (OUTSIDE the guest queue x=9!) so ZERO occlusion & HUGE impressive arcade scale!
    s.put(grand_arcade_pillar(0.46, 1.48), 10.52, 0.52, 0.0, 0, to='out')
    s.put(grand_arcade_pillar(0.46, 1.32), 10.52, 6.42, 0.0, 0, to='out')
    # Rear arcade fascia trim right along the far-right wall (no floating beam over guest!)
    s.out += move(bx2('wain', 3.8 * T, 0.18, 0.14, 0, -0.02, 1.48, mix=0.08), t=(bx(10.55), by, 0.0))

    # 4. HUGE HERO PROPS: LEFT WALL DRYING NOODLES + NOODLE-PRESS MACHINE + FLOUR SACKS + FRONT BAMBOO STRAINER ROW!
    Rz_left_in = np.array([[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]])   # local -Y -> +X (facing camera!)
    # (A) OVERSIZED hanging drying noodle rack prominently on INNER LEFT WALL!
    s.solid += move(grand_noodle_rack(w=2.75, seed=122), Rz_left_in, (lx + 0.025, zy(3.45), 1.06))
    # Plus smaller drying rack peeking along back wall above (1..3,0) — lowered so full rack reads inside 844x390!
    s.solid += move(grand_noodle_rack(w=2.05, seed=123), t=(bx(2.85), by - 0.020, 0.85))
    # Sculpted 3D green-framed noodle-bowl signboard (zero text!) — lowered cleanly into frame
    sg = bx2('cap', 1.32, 0.06, 0.30, 0, -0.02, 0.0, mix=0.10) + bx2('trim', 1.22, 0.064, 0.22, 0, -0.03, 0.0, mix=0.03)
    sg.append(post('wain', (0, -0.065, -0.02), (0, -0.09, -0.02), 0.09, 0.09, 24, k=2))
    sg += bx2('petalB', 0.14, 0.024, 0.045, 0, -0.095, 0.02, mix=0.04)
    sg.append(post('woodPale', (0.01, -0.102, 0.03), (0.10, -0.102, 0.09), 0.008, 0.006, 8, k=2))
    s.solid += move(sg, t=(bx(5.35), by - 0.018, 0.86))

    # (B) Hand-cranked noodle-pressing machine (壓麵機) & raised tied flour sacks (麵粉袋) in (0,0)# corner!
    s.step([(0.0, 0.0, 0), (1.0, 0.0, 0), (1.0, 1.0, 0), (0.0, 1.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(noodle_press_machine(), 0.36, 0.34, 0.08, 42)
    # Low wooden duckboard crate lifting the tied flour sacks so both press & sacks read clearly!
    s.solid += move(bx2('woodDark', 0.42, 0.36, 0.20, 0, 0, 0.10, mix=0.16), t=(*s.xy(0.76, 0.40), 0.08))
    s.put(flour_sacks_pair(), 0.76, 0.40, 0.28, -14)

    # (C) FRONT COOKING COUNTER ROW (2..5,6)S — ROW OF 6 HANGING BAMBOO STRAINER LADLES across the FRONT apron (+Z facing camera)!
    for k_l, cx_ladle in enumerate(np.linspace(2.25, 5.75, 6)):
        lx_w, ly_w = s.xy(float(cx_ladle), 7.0)
        s.solid += move(bamboo_ladle_hero(scale=0.86 + 0.08 * (k_l % 2)), t=(lx_w, ly_w - 0.048, 0.44))
    # Horizontal brass rail mounting all 6 front bamboo strainer ladles cleanly!
    s.solid.append(post('gold', (bx(2.05), zy(7.0) - 0.056, 0.44), (bx(5.95), zy(7.0) - 0.056, 0.44), 0.011, 0.011, 10, k=2, mix=0.06))
    # Plus 2 hero bamboo ladles mounted cleanly on a brass rail across the chamfered right-rear corner wall!
    cham_ladles = [post('gold', (-0.30, -0.028, 1.02), (0.30, -0.028, 1.02), 0.011, 0.011, 10, k=2, mix=0.06)]
    for u_off in (-0.17, 0.17):
        cham_ladles += move(bamboo_ladle_hero(scale=0.92), t=(u_off, -0.024, 1.02))
    s.solid += move(cham_ladles, Rm_c, (mid_c[0], mid_c[1], 0.0))

    # 5. COUNTERS: brushed stainless front cooking line + rounded thick-wood flour-dusted center dough island!
    # Back row: (1,0)1 (2,0)= (3,0)2 (4,0)= (5,0)3 (6,0)= [gap at (7,0)T]
    arcade_counter_custom(s, [(1.0, 0.0, 0.0), (7.0, 0.0, 0.0), (7.0, 1.0, 0.12), (1.0, 1.0, 0.12)],
                          top_slot='top', joints=[((x, 0.04), (x, 0.96)) for x in range(2, 7)],
                          curtains=[(3.5, 1.0 - 0.028 / T, 0, 0.56), (6.5, 1.0 - 0.028 / T, 0, 0.56)])
    _, fy_k = s.xy(0.0, 1.0 - 0.034 / T)
    fy_k -= 0.012
    for cx, kind in ((1.5, 'doorL'), (2.5, 'drawers3'), (4.5, 'doorR'), (5.5, 'drawers2')):
        dx = float(s.xy(cx, 0)[0])
        if kind in ('doorL', 'doorR'):
            fl = 1 if kind == 'doorL' else -1
            s.solid += bx2('cabDeep', 0.58, 0.020, 0.34, dx, fy_k, 0.28, mix=0.14)
            s.solid += bx2('cabDoor', 0.52, 0.024, 0.28, dx, fy_k - 0.006, 0.28, mix=0.05)
            s.solid.append(post('gold', (dx + fl * 0.18, fy_k - 0.020, 0.28), (dx + fl * 0.18, fy_k - 0.034, 0.28), 0.015, 0.010, 8, k=2))
        elif kind == 'drawers3':
            for rz in (0.16, 0.275, 0.39):
                s.solid += bx2('cabDeep', 0.58, 0.020, 0.098, dx, fy_k, rz, mix=0.15)
                s.solid += bx2('cabDoor', 0.53, 0.024, 0.080, dx, fy_k - 0.006, rz, mix=0.06)
                s.solid += bx2('gold', 0.090, 0.020, 0.018, dx, fy_k - 0.022, rz, mix=0.08)
        else:
            for rz in (0.195, 0.365):
                s.solid += bx2('cabDeep', 0.58, 0.020, 0.145, dx, fy_k, rz, mix=0.15)
                s.solid += bx2('cabDoor', 0.53, 0.024, 0.125, dx, fy_k - 0.006, rz, mix=0.06)
                s.solid += bx2('gold', 0.088, 0.020, 0.018, dx, fy_k - 0.022, rz, mix=0.08)

    # Left row (0,1..5) — stainless top
    arcade_counter_custom(s, [(0.0, 1.0, 0.0), (1.0, 1.0, 0.10), (1.0, 6.0, 0.10), (0.0, 6.0, 0.0)],
                          top_slot='top', doors_spec=[(1.0 - 0.034 / T, z + 0.5, -90, 0.56) for z in range(1, 6)],
                          joints=[((0.04, z), (0.96, z)) for z in range(2, 6)], slats_sides=True)

    # CENTER VERTICAL ISLAND (4,2..4) -> THICK ROUNDED BUTCHER-BLOCK DOUGH WORKBENCH (厚木麵案) with subtle flour smudges!
    arcade_counter_custom(s, [(4.0, 2.0, 0.44), (5.0, 2.0, 0.44), (5.0, 5.0, 0.44), (4.0, 5.0, 0.44)],
                          top_slot='wood', body_slot='woodDark', front_slot='woodPale',
                          doors_spec=[(4.0 + 0.034 / T, 2.5, 90, 0.54), (4.0 + 0.034 / T, 4.5, 90, 0.54),
                                      (5.0 - 0.034 / T, 2.5, -90, 0.54), (5.0 - 0.034 / T, 4.5, -90, 0.54)],
                          joints=[((4.04, z), (4.96, z)) for z in (3, 4)],
                          curtains=[(4.0 + 0.028 / T, 3.5, 90, 0.54), (5.0 - 0.028 / T, 3.5, -90, 0.54)])
    # Subtle soft dusted flour flecks along the outer edges of the thick wood dough workbench (non-overlapping to prevent z-flicker!)
    placed_f = [
        (4.15, 2.94, 0.036, 0.0014, 'petalB'), (4.24, 3.02, 0.028, 0.0014, 'woodPale'),
        (4.12, 3.12, 0.022, 0.0014, 'petalB'), (4.22, 3.18, 0.016, 0.0014, 'woodPale'),
        (4.84, 3.44, 0.038, 0.0014, 'petalB'), (4.74, 3.54, 0.026, 0.0014, 'woodPale'),
        (4.88, 3.60, 0.022, 0.0014, 'petalB'), (4.78, 3.68, 0.018, 0.0014, 'woodPale'),
        (4.18, 3.66, 0.030, 0.0014, 'petalB'), (4.28, 3.76, 0.022, 0.0014, 'woodPale'),
        (4.14, 3.80, 0.017, 0.0014, 'petalB'),
    ]
    rng_f = np.random.default_rng(1202)
    for fx_c, fz_c, rr, dz, sl_f in placed_f:
        mx, my = s.xy(fx_c, fz_c)
        pts_f = [(mx + math.cos(a) * rr * float(rng_f.uniform(0.75, 1.15)),
                  my + math.sin(a) * rr * float(rng_f.uniform(0.75, 1.15)), TOP + dz)
                 for a in np.linspace(0, math.tau, 8, endpoint=False)]
        s.solid.append(P_(sl_f, pts_f, [(0, i, i + 1) for i in range(1, 7)], np.tile(V(0, 0, 1), (8, 1)), 0.14))

    # Right row (8,1..5) — stainless top + crisp oak pass tray mats at (8,2)P, (8,3)P
    arcade_counter_custom(s, [(8.0, 1.0, 0.10), (9.0, 1.0, 0.10), (9.0, 6.0, 0.10), (8.0, 6.0, 0.10)],
                          top_slot='top', joints=[((8.04, z), (8.96, z)) for z in (2, 3, 4, 5)], slats_sides=True)
    for pz in (2.5, 3.5):
        px_e, py_e = s.xy(9.0, pz)
        cx_p, cy_p = s.xy(8.5, pz)
        s.solid += bx2('woodDark', 0.58, 0.56, 0.006, cx_p, cy_p, TOP + 0.003, mix=0.14)
        s.solid += bx2('woodPale', 0.52, 0.50, 0.006, cx_p, cy_p, TOP + 0.005, mix=0.04)
        s.solid += bx2('wood', 0.046, 0.72, 0.036, px_e - 0.025, py_e, TOP + 0.018, mix=0.08)
        s.solid += bx2('woodPale', 0.095, 0.68, 0.040, px_e + 0.045, py_e, 0.482, mix=0.05)

    # Front cooking row (1..7,6) — brushed stainless steel top (不鏽鋼檯面)!
    arcade_counter_custom(s, [(1.0, 6.0, 0.12), (8.0, 6.0, 0.12), (8.0, 7.0, 0.0), (1.0, 7.0, 0.0)],
                          top_slot='top', joints=[((x, 6.04), (x, 6.96)) for x in range(2, 8)], slats_sides=True)

    # Corner `#` bases
    s.step([(7.86, 0.0, 0), (8.82, 0.78, 0), (8.82, 1.0, 0), (8.0, 1.0, 0), (8.0, 0.0, 0)], 0.08, 'kick', 'woodDark')
    s.step([(0.0, 6.0, 0), (1.0, 6.0, 0), (1.0, 7.0, 0), (0.0, 7.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(S.gas_bottle('water', 0.42, 0.115), 0.34, 6.46, 0.08, 0)
    s.put(S.basins(3, r=0.175, slots=('wain', 'trim', 'water')), 0.70, 6.66, 0.08, 0)
    s.step([(8.0, 6.0, 0), (8.82, 6.0, 0), (8.82, 7.0, 0), (8.0, 7.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(S.stool_stack(3, 'wain', 0.22), 8.46, 6.46, 0.08, -12)

    # 6. LIVELY ARCADE STREET EXTERIOR: ROW OF 3 PARKED SCOOTERS (一排停好的機車!) + LEFT ARCADE CLUSTERS!
    for sc_z, sc_slot, sc_yaw in ((1.92, 'water', 108), (3.18, 'red', 104), (4.42, 'trim', 112)):
        s.put(S.moped(sc_slot), 11.92, sc_z, 0.0, sc_yaw, to='out')
    # Left neighbor arcade bay props (grouped cleanly along shutter & stall corner — zero lonely stray props!)
    s.put(S.moped('water'), -1.55, 1.85, 0.0, 74, to='out')
    s.put(S.drink_crates(2, slots=('wain', 'red'), w=0.34, d=0.25, h=0.18), -3.25, 0.44, 0.0, 5, to='out')
    s.put(S.stool_stack(4, 'red', 0.24), -2.45, 0.46, 0.0, -14, to='out')
    s.put(S.pot_plant('leafy', 1.15, 7, 'pot'), -3.85, 0.56, 0.0, 0, to='out')
    s.put(S.stool_stack(3, 'wain', 0.24), -0.46, 6.58, 0.0, 16, to='out')
    s.put(S.pot_plant('leafy', 0.72, 6, 'pot'), -0.96, 6.72, 0.0, 22, to='out')
    s.put(S.drink_crates(2, slots=('wain', 'red'), w=0.34, d=0.25, h=0.18), 11.75, 0.42, 0.0, -12, to='out')
    s.put(S.pot_plant('leafy', 0.85, 6, 'pot'), -2.35, 3.65, 0.0, 0, to='out')

    # Soft wall shade strips
    s.shade.append(K.shade(np.array([(bx(0.0), by - 0.02), (bx(7.86), by - 0.02)]), np.array([(0, -1), (0, -1)]), 0.22, 0.0024))
    s.shade.append(K.shade(np.array([(lx + 0.02, zy(7.0)), (lx + 0.02, zy(0.0))]), np.array([(1, 0), (1, 0)]), 0.22, 0.0024))

    s.floor = []
    return s


# ------------------------------------------------------------------ standalone fine-only builder & QA
def build_1_2():
    LIGHT[0] = False
    s = shop_1_2()
    g = 17.0
    plane = P_('roadDeep', [(-g, -g, -.024), (g, -g, -.024), (g, g, -.024), (-g, g, -.024)], [(0, 1, 2), (0, 2, 3)], np.tile(V(0, 0, 1), (4, 1)))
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
    s, res = build_1_2()
    parts, n = [], {}
    for part, (v, f, nn, c) in res.items():
        if len(f) == 0:
            continue
        p = Part(f'shop_1-2{part}', 'body', 'shop', 'shop', '', v, f, nn)
        p.color, p.extras = c, dict(item=p.name)
        parts.append(p)
        n[part[1:] or 'inside'] = len(f)
    info = dict(venue=s.venue, map=s.rows, places=s.places, palette=s.palette,
                cells=[s.W, s.H], floor=s.floor, door=s.door, waist=s.waist, tris=n)
    write_glb(os.path.join(out_dir, '1-2.glb'), parts)
    print('1-2 fine', n, sum(n.values()), flush=True)
    meta = dict(slots=SH.SLOTS, palette=SH.PAL, blend=SH.BLEND, gloss=SH.GLOSS,
                venues={VENUE: SH.VENUES.get(VENUE, {})}, shops={'1-2': info})
    with open(os.path.join(out_dir, '1-2.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(out_dir):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, '1-2.json')))['shops']['1-2']
    W_, H_ = meta['cells']
    qa_info = dict(map=meta['map'], waist=meta['waist'], door=meta['door'],
                   zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=False))
    line, bad = qa_shops.check((os.path.join(out_dir, '1-2.glb'), '1-2', qa_info, False))
    print(line, flush=True)
    print('QA', 'OK' if not bad else f'{bad} PROBLEMS', flush=True)
    return bad


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '1-2')
    build_standalone(out)
    if os.environ.get('QA'):
        sys.exit(1 if run_qa(out) else 0)
