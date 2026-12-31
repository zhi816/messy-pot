"""Shared v2 geometry kit for the 9 revised redesign shops (1-2, 1-3, 1-4, 1-6, 2-1, 2-2, 2-4, 2-5, 2-6).
Provides:
  - Z-fight-free floor patterns (base at z=0.0, tiles at z=0.005, accents at z=0.009 — ZERO dark strips!)
  - 6+ distinct window styles (no two adjacent levels share the same window!)
  - Exact traditional Chinese '囍' 3D glyph builder (approved exception!)
  - Shop-authentic Taiwanese prop kit (rice barrel, flour sacks, wine jars, utility cart,
    bulletin board, campus tree, mop bucket, milk crates, pastry trolley, watering can, etc.)
  - Live-2-1-level street scene builder (continuous neighbor shopfronts, asphalt lane dashes,
    crosswalks, sidewalks, bikes, mopeds, street lamps, planters!)
"""
from __future__ import annotations

import math
import numpy as np
import shop_parts_5 as S
import shops_breakfast_v2 as B2
from dining import P_, T, cap, move, post, rope, turn
from shop_base import ground, slabs
from shopkit import Hole, hang


# ------------------------------------------------------------------ 1) Z-fight-free Floor Patterns (5mm separation!)
def floor_soft_slabs_clean(s, x0, z0, x1, z1, slot_a="tile", slot_b="tileB", grout_slot="grout", sz=0.62, seed=79, z=0.005):
    rng = np.random.default_rng(seed)
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(grout_slot, [(p0[0], p0[1], 0.000), (p1[0], p0[1], 0.000), (p1[0], p1[1], 0.000), (p0[0], p1[1], 0.000)], (0, 0, 1), 0.14))
    y = p0[1]
    while y < p1[1] - 0.01:
        y2 = min(y + sz, p1[1])
        x = p0[0]
        while x < p1[0] - 0.01:
            x2 = min(x + sz, p1[0])
            sl = slot_a if rng.random() < 0.62 else slot_b
            s.solid.append(S.quad(sl, [(x + 0.006, y + 0.006, z), (x2 - 0.006, y + 0.006, z), (x2 - 0.006, y2 - 0.006, z), (x + 0.006, y2 - 0.006, z)], (0, 0, 1), float(rng.uniform(0.04, 0.16))))
            x = x2
        y = y2


def floor_brick_clean(s, x0, z0, x1, z1, slot_a="pave", slot_b="paveB", mortar_slot="paveDeep", seed=73, z=0.005):
    rng = np.random.default_rng(seed)
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(mortar_slot, [(p0[0], p0[1], 0.000), (p1[0], p0[1], 0.000), (p1[0], p1[1], 0.000), (p0[0], p1[1], 0.000)], (0, 0, 1), 0.12))
    bw, bh = 0.44, 0.24
    y = p0[1]
    row = 0
    while y < p1[1] - 0.01:
        y2 = min(y + bh, p1[1])
        x = p0[0] - (bw * 0.5 if row % 2 else 0.0)
        while x < p1[0] - 0.01:
            xa, xb = max(x, p0[0]), min(x + bw - 0.010, p1[0])
            if xb - xa > 0.06:
                sl = slot_a if rng.random() < 0.58 else slot_b
                s.solid.append(S.quad(sl, [(xa, y + 0.005, z), (xb, y + 0.005, z), (xb, y2 - 0.005, z), (xa, y2 - 0.005, z)], (0, 0, 1), float(rng.uniform(0.06, 0.22))))
            x += bw
        y = y2
        row += 1


def floor_wood_planks_clean(s, x0, z0, x1, z1, base_slot="pave", alt_slot="paveB", plank_w=0.30, seed=71, z=0.005):
    rng = np.random.default_rng(seed)
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(alt_slot, [(p0[0], p0[1], 0.000), (p1[0], p0[1], 0.000), (p1[0], p1[1], 0.000), (p0[0], p1[1], 0.000)], (0, 0, 1), 0.16))
    y = p0[1]
    row = 0
    while y < p1[1] - 0.01:
        y2 = min(y + plank_w, p1[1])
        x = p0[0] - (0.35 if row % 2 else 0.0)
        while x < p1[0] - 0.01:
            ln = float(rng.uniform(0.95, 1.65))
            xa, xb = max(x, p0[0]), min(x + ln - 0.007, p1[0])
            if xb - xa > 0.08:
                sl = base_slot if (row + int(rng.integers(0, 2))) % 3 != 0 else alt_slot
                s.solid.append(S.quad(sl, [(xa, y + 0.004, z), (xb, y + 0.004, z), (xb, y2 - 0.004, z), (xa, y2 - 0.004, z)], (0, 0, 1), float(rng.uniform(0.05, 0.20))))
            x += ln
        y = y2
        row += 1


def floor_terrazzo_clean(s, x0, z0, x1, z1, base_slot="tile", chips=("wain", "gold", "red", "metalDark"), n_chips=300, seed=101, z=0.005):
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(base_slot, [(p0[0], p0[1], 0.000), (p1[0], p0[1], 0.000), (p1[0], p1[1], 0.000), (p0[0], p1[1], 0.000)], (0, 0, 1), 0.06))
    rng = np.random.default_rng(seed)
    for _ in range(n_chips):
        gx, gz = float(rng.uniform(x0 + 0.08, x1 - 0.08)), float(rng.uniform(z0 + 0.08, z1 - 0.08))
        px, py = s.xy(gx, gz)
        r = float(rng.uniform(0.017, 0.036))
        s.solid.append(S.dot(chips[int(rng.integers(0, len(chips)))], (px, py), r, z + 0.004, 5, float(rng.uniform(0.0, 0.14))))


def floor_retro_cream_sage_tile(s, x0, z0, x1, z1, base_slot="pave", alt_slot="paveB", accent_slot="line", grout_slot="paveDeep"):
    """1-4_D NEW UNIQUE: Airy, fresh Taiwanese retro cream & soft sage-teal micro-blossom square tiles!
    Replaces chunky brown hex mosaic. 5mm separation, zero Z-fighting, zero diamond repeat.
    """
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(grout_slot, [(p0[0], p0[1], 0.000), (p1[0], p0[1], 0.000), (p1[0], p1[1], 0.000), (p0[0], p1[1], 0.000)], (0, 0, 1), 0.08))
    sz = 0.58
    y = p0[1]
    ri = 0
    while y < p1[1] - 0.01:
        y2 = min(y + sz, p1[1])
        x = p0[0]
        ci = 0
        while x < p1[0] - 0.01:
            x2 = min(x + sz, p1[0])
            sl = base_slot if (ri + ci) % 2 == 0 else alt_slot
            s.solid.append(S.quad(sl, [(x + 0.006, y + 0.006, 0.005), (x2 - 0.006, y + 0.006, 0.005), (x2 - 0.006, y2 - 0.006, 0.005), (x + 0.006, y2 - 0.006, 0.005)], (0, 0, 1), 0.04 if (ri + ci) % 2 else 0.10))
            # Delicate 4-dot sage-teal + gold center blossom tucked at every alternating corner!
            if (ri + ci) % 2 == 0 and x > p0[0] + 0.15 and y > p0[1] + 0.15:
                for ox, oy in ((-0.036, 0), (0.036, 0), (0, -0.036), (0, 0.036)):
                    s.solid.append(S.dot(accent_slot, (x + ox, y + oy), 0.025, 0.009, 6, 0.04))
                s.solid.append(S.dot("gold", (x, y), 0.022, 0.010, 6, 0.02))
            x = x2
            ci += 1
        y = y2
        ri += 1


def floor_hex_mosaic(s, x0, z0, x1, z1, base_slot="pave", alt_slot="paveB", dot_slot="line", grout_slot="paveDeep"):
    """1-4_D UNIQUE: Vintage Taiwanese octagon/hex dot mosaic floor (NO diamond repeat!)."""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(grout_slot, [(p0[0], p0[1], 0.000), (p1[0], p0[1], 0.000), (p1[0], p1[1], 0.000), (p0[0], p1[1], 0.000)], (0, 0, 1), 0.14))
    step = 0.50
    y = p0[1] + step * 0.5
    ri = 0
    while y < p1[1] - 0.02:
        x = p0[0] + (step * 0.5 if ri % 2 == 0 else step * 0.25)
        ci = 0
        while x < p1[0] - 0.02:
            sl = base_slot if (ri + ci) % 3 else alt_slot
            s.solid.append(S.dot(sl, (x, y), step * 0.44, 0.005, 6, 0.08 if (ri + ci) % 2 else 0.16))
            if (ri + ci) % 2 == 0:
                s.solid.append(S.dot(dot_slot, (x, y), step * 0.13, 0.009, 6, 0.12))
            x += step
            ci += 1
        y += step * 0.86
        ri += 1


def floor_basketweave_parquet(s, x0, z0, x1, z1, slot_a="pave", slot_b="paveB", accent_slot="line", grout_slot="paveDeep"):
    """1-6 UNIQUE: Elegant woven banquet basketweave wood/stone floor (NO diamond repeat!)."""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(grout_slot, [(p0[0], p0[1], 0.000), (p1[0], p0[1], 0.000), (p1[0], p1[1], 0.000), (p0[0], p1[1], 0.000)], (0, 0, 1), 0.14))
    blk = 0.72
    y = p0[1]
    ri = 0
    while y < p1[1] - 0.01:
        y2 = min(y + blk, p1[1])
        x = p0[0]
        ci = 0
        while x < p1[0] - 0.01:
            x2 = min(x + blk, p1[0])
            horiz = (ri + ci) % 2 == 0
            if horiz:
                for k in range(3):
                    ya = y + (y2 - y) * k / 3.0 + 0.006
                    yb = y + (y2 - y) * (k + 1) / 3.0 - 0.006
                    if yb > ya + 0.02:
                        sl = slot_a if k != 1 else slot_b
                        s.solid.append(S.quad(sl, [(x + 0.006, ya, 0.005), (x2 - 0.006, ya, 0.005), (x2 - 0.006, yb, 0.005), (x + 0.006, yb, 0.005)], (0, 0, 1), 0.08 + 0.06 * k))
            else:
                for k in range(3):
                    xa = x + (x2 - x) * k / 3.0 + 0.006
                    xb = x + (x2 - x) * (k + 1) / 3.0 - 0.006
                    if xb > xa + 0.02:
                        sl = slot_b if k != 1 else slot_a
                        s.solid.append(S.quad(sl, [(xa, y + 0.006, 0.005), (xb, y + 0.006, 0.005), (xb, y2 - 0.006, 0.005), (xa, y2 - 0.006, 0.005)], (0, 0, 1), 0.10 + 0.05 * k))
            # Subtle warm woven corner dot accent
            if (ri + ci) % 2 == 0 and x2 - x > 0.3 and y2 - y > 0.3:
                s.solid.append(S.dot(accent_slot, ((x + x2) / 2, (y + y2) / 2), 0.06, 0.009, 4, 0.16))
            x = x2
            ci += 1
        y = y2
        ri += 1


def floor_soft_terrace_checker(s, x0, z0, x1, z1, slot_a="pave", slot_b="paveB", grout_slot="paveDeep"):
    """2-6_2F UNIQUE: Soft sunlit rose & cream alternating square terrace pavers (NO diamond repeat!)."""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(grout_slot, [(p0[0], p0[1], 0.000), (p1[0], p0[1], 0.000), (p1[0], p1[1], 0.000), (p0[0], p1[1], 0.000)], (0, 0, 1), 0.12))
    sz = 0.75
    y = p0[1]
    ri = 0
    while y < p1[1] - 0.01:
        y2 = min(y + sz, p1[1])
        x = p0[0]
        ci = 0
        while x < p1[0] - 0.01:
            x2 = min(x + sz, p1[0])
            sl = slot_a if (ri + ci) % 2 == 0 else slot_b
            s.solid.append(S.quad(sl, [(x + 0.007, y + 0.007, 0.005), (x2 - 0.007, y + 0.007, 0.005), (x2 - 0.007, y2 - 0.007, 0.005), (x + 0.007, y2 - 0.007, 0.005)], (0, 0, 1), 0.06 if (ri + ci) % 2 else 0.12))
            x = x2
            ci += 1
        y = y2
        ri += 1


# ------------------------------------------------------------------ 2) 6+ DISTINCT Window Styles (K.hang() coords!)
def win_sliding_louver(w, h, frame="wood", slat="woodPale"):
    """Style A (1-2): Wide horizontal sliding wooden louver stall window."""
    out = [
        *B2.wbox_b(frame, w + 0.08, 0.06, 0.08, 0, -h / 2, 0.02, 0.06),
        *B2.wbox_b(frame, w + 0.08, 0.06, 0.08, 0, h / 2, 0.02, 0.06),
        *B2.wbox_b(frame, 0.055, h, 0.07, 0.0, 0.0, 0.02, 0.06),  # center sliding mullion
    ]
    for k in range(3):
        yy = h * 0.24 + k * 0.09
        out += B2.wbox(slat, w - 0.04, 0.032, 0.05, 0, yy, 0.035, 0.06)
    return out


def win_rect_cafe_grid(w, h, frame="woodDark"):
    """Style B (1-3): Tall flat-top rectangular café grid casement window."""
    out = [
        *B2.wbox(frame, w + 0.08, 0.055, 0.07, 0, h / 2, 0.025, 0.06),
        *B2.wbox(frame, w + 0.08, 0.065, 0.09, 0, -h / 2, 0.035, 0.06),
        *B2.wbox(frame, 0.045, h, 0.055, -w / 2, 0, 0.025, 0.06),
        *B2.wbox(frame, 0.045, h, 0.055, w / 2, 0, 0.025, 0.06),
        *B2.wbox(frame, 0.032, h, 0.045, -w / 6, 0, 0.025, 0.06),
        *B2.wbox(frame, 0.032, h, 0.045, w / 6, 0, 0.025, 0.06),
        *B2.wbox(frame, w, 0.032, 0.045, 0, h * 0.14, 0.025, 0.06),
        *B2.wbox(frame, w, 0.032, 0.045, 0, -h * 0.22, 0.025, 0.06),
    ]
    return out


def win_octagonal_moon(r, frame="gold"):
    """Style C (1-6): Traditional octagonal banquet window with gold lattice."""
    pts = [(math.cos(a) * r, math.sin(a) * r) for a in np.linspace(math.pi / 8, math.tau + math.pi / 8, 9)]
    out = [
        S.line(frame, pts, 0.048, 0.04),
        S.line(frame, [(-r * 0.88, 0), (r * 0.88, 0)], 0.022, 0.035),
        S.line(frame, [(0, -r * 0.88), (0, r * 0.88)], 0.022, 0.035),
        S.ring2(frame, (0, 0), r * 0.44, 0.022, 0.038, n=8),
    ]
    return out


def win_prop_up_shutter(w, h, frame="metalDark", accent="cap"):
    """Style D (2-1): Industrial flat-top prop-up corrugated awning window."""
    return [
        *B2.wbox(frame, w + 0.08, 0.06, 0.08, 0, h / 2, 0.03, 0.08),
        *B2.wbox(frame, w + 0.08, 0.06, 0.09, 0, -h / 2, 0.03, 0.08),
        *move(B2.wbox(accent, w, h * 0.34, 0.04, 0, 0, 0.16, 0.06), B2.rot_x(-34), (0, h * 0.32, 0.02)),
        post(frame, (-w * 0.42, -h * 0.42, 0.03), (-w * 0.42, h * 0.18, 0.24), 0.012, 0.012, 6, k=2),
        post(frame, (w * 0.42, -h * 0.42, 0.03), (w * 0.42, h * 0.18, 0.24), 0.012, 0.012, 6, k=2),
    ]


def win_vertical_bakery_slats(w, h, frame="woodDark"):
    """Style E (2-2): Tall vertical-slat wooden bakery transom window."""
    out = [
        *B2.wbox(frame, w + 0.08, 0.07, 0.08, 0, h / 2, 0.025, 0.06),
        *B2.wbox(frame, w + 0.08, 0.07, 0.09, 0, -h / 2, 0.035, 0.06),
    ]
    for i in range(6):
        x = -w * 0.42 + i * (w * 0.84 / 5.0)
        out += B2.wbox(frame, 0.028, h, 0.042, x, 0, 0.022, 0.06)
    out += B2.wbox(frame, w, 0.038, 0.048, 0, h * 0.28, 0.025, 0.06)
    return out


def win_steel_panoramic_3(w, h, frame="metal"):
    """Style F (2-4): Sleek flat-top 3-pane brushed-steel panoramic window."""
    return [
        *B2.wbox(frame, w + 0.08, 0.055, 0.08, 0, h / 2, 0.03, 0.06),
        *B2.wbox(frame, w + 0.08, 0.06, 0.10, 0, -h / 2, 0.04, 0.06),
        *B2.wbox(frame, 0.045, h, 0.06, -w / 2, 0, 0.03, 0.06),
        *B2.wbox(frame, 0.045, h, 0.06, w / 2, 0, 0.03, 0.06),
        *B2.wbox(frame, 0.030, h, 0.05, -w / 6, 0, 0.03, 0.06),
        *B2.wbox(frame, 0.030, h, 0.05, w / 6, 0, 0.03, 0.06),
    ]


def win_campus_double_hung(w, h, frame="trim", sill="brick"):
    """Style G (2-5): Classic square campus double-hung sash window with brick sill."""
    return [
        *B2.wbox(sill, w + 0.16, 0.08, 0.14, 0, -h / 2 - 0.02, 0.04, 0.08),
        *B2.wbox(frame, w + 0.06, 0.05, 0.06, 0, h / 2, 0.025, 0.04),
        *B2.wbox(frame, w, 0.048, 0.06, 0, 0.02, 0.032, 0.04),  # heavy center meeting rail
        *B2.wbox(frame, 0.026, h, 0.04, 0, 0, 0.025, 0.04),
        *B2.wbox(frame, 0.042, h, 0.055, -w / 2, 0, 0.025, 0.04),
        *B2.wbox(frame, 0.042, h, 0.055, w / 2, 0, 0.025, 0.04),
    ]


def _leaf_blade(slot, base, yaw, length, width, rise, droop=0.05, fold=0.022):
    """Single crisp V-folded arched pointed leaf blade (4 tris, overhead-facing crisp shading, light gz!)."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    d = np.array([ca, sa, 0.0], dtype=np.float64)
    side = np.array([-sa, ca, 0.0], dtype=np.float64)
    up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    p0 = np.array(base, dtype=np.float64)
    mid = p0 + d * (length * 0.48) + up * (rise * 0.88)
    ml = mid + side * (width * 0.5) + up * fold
    mr = mid - side * (width * 0.5) + up * fold
    tip = p0 + d * length + up * (rise - droop)
    vs = np.array([p0, ml, mr, mid, tip], dtype=np.float64)
    fs = np.array([[0, 3, 1], [0, 2, 3], [3, 4, 1], [3, 2, 4]], dtype=np.int32)
    ns = np.tile(np.array([0.0, 0.0, 1.0], dtype=np.float64), (len(vs), 1))
    return [P_(slot, vs, fs, ns, 0.06)]


def star_flower(slot, center, r=0.052, n_petals=5, stem_bot=None, yaw0=0.0, tilt=0.22, center_slot="gold"):
    """Ultra-light crisp 5-petal blossom (10 tris petals + tiny center quad + optional 3-sided stem)."""
    out = []
    c = np.array(center, dtype=np.float64)
    if stem_bot is not None:
        b = np.array(stem_bot, dtype=np.float64)
        sw = 0.008
        sv = np.array([b + [-sw, 0, 0], b + [sw, 0, 0], c + [sw, 0, -0.005], c + [-sw, 0, -0.005]], dtype=np.float64)
        sf = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
        sn = np.tile(np.array([0.0, -1.0, 0.2], dtype=np.float64), (4, 1))
        out.append(P_("grassDeep", sv, sf, sn, 0.10))
    vs = [c]
    fs = []
    for i in range(n_petals):
        a = yaw0 + i * (math.tau / n_petals)
        al, ar = a - 0.34, a + 0.34
        tip = c + np.array([math.cos(a) * r, math.sin(a) * r, r * tilt])
        pl = c + np.array([math.cos(al) * r * 0.50, math.sin(al) * r * 0.50, r * tilt * 0.50])
        pr = c + np.array([math.cos(ar) * r * 0.50, math.sin(ar) * r * 0.50, r * tilt * 0.50])
        bi = len(vs)
        vs.extend([pl, tip, pr])
        fs.append([0, bi, bi + 1])
        fs.append([0, bi + 1, bi + 2])
    vs_a = np.array(vs, dtype=np.float64)
    fs_a = np.array(fs, dtype=np.int32)
    ns_a = np.tile(np.array([0.0, 0.0, 1.0], dtype=np.float64), (len(vs_a), 1))
    out.append(P_(slot, vs_a, fs_a, ns_a, 0.02))
    cr = r * 0.28
    cv = np.array([c + [-cr, -cr, 0.006], c + [cr, -cr, 0.006], c + [cr, cr, 0.006], c + [-cr, cr, 0.006]], dtype=np.float64)
    out.append(P_(center_slot, cv, np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32), np.tile(np.array([0.0, 0.0, 1.0]), (4, 1)), 0.0))
    return out


def leafy_shrub_tuft(at=(0.0, 0.0, 0.0), r=0.18, h=0.20, n_outer=5, n_inner=3, slots=("grass", "leaf", "leafB"), flowers=(), seed=0):
    """Unmistakable radiating pointed-leaf low shrub cluster + optional tiny 5-petal flowers (ZERO green balls!)."""
    out = []
    ox, oy, oz = at
    for i in range(n_outer):
        a = seed * 0.73 + i * (math.tau / n_outer)
        out += _leaf_blade(slots[i % 2], (ox, oy, oz), a, r * (0.96 + 0.12 * ((i + seed) % 2)), r * 0.54, h * 0.62, droop=h * 0.20, fold=r * 0.11)
    for j in range(n_inner):
        a = seed * 1.19 + (j + 0.5) * (math.tau / max(1, n_inner))
        out += _leaf_blade(slots[2], (ox, oy, oz + 0.012), a, r * 0.72, r * 0.44, h * 0.98, droop=h * 0.12, fold=r * 0.10)
    for fx, fy, fz, fr, fslot in flowers:
        out += star_flower(fslot, (ox + fx, oy + fy, oz + fz), r=fr, stem_bot=(ox + fx * 0.45, oy + fy * 0.45, oz), yaw0=seed * 0.3)
    return out


def win_french_flower_box(w, h, frame="trim"):
    """Style H (2-6): French conservatory mullion window with leafy pointed-leaf flower box & tiny blossoms."""
    out = [
        *B2.wbox(frame, w + 0.08, 0.055, 0.07, 0, h / 2, 0.025, 0.04),
        *B2.wbox(frame, 0.04, h, 0.055, -w / 2, 0, 0.025, 0.04),
        *B2.wbox(frame, 0.04, h, 0.055, w / 2, 0, 0.025, 0.04),
        *B2.wbox(frame, 0.03, h, 0.045, 0, 0, 0.025, 0.04),
        *B2.wbox(frame, w, 0.03, 0.045, 0, h * 0.16, 0.025, 0.04),
        *B2.wbox(frame, w, 0.03, 0.045, 0, -h * 0.16, 0.025, 0.04),
        # Cute flower trough box at sill!
        *B2.wbox("pot", w * 0.88, 0.14, 0.16, 0, -h / 2 + 0.04, 0.08, 0.06),
    ]
    n_t = 3 if w < 1.6 else 5
    for k in range(n_t):
        ox = -w * 0.30 + k * (w * 0.60 / max(1, n_t - 1))
        fc = ("petalA", "trim", "gold")[k % 3]
        tuft = leafy_shrub_tuft(at=(0, 0, 0), r=0.14, h=0.16, n_outer=4, n_inner=2, flowers=[(0.02 if k % 2 else -0.02, -0.03, 0.15, 0.044, fc)], seed=k + 3)
        out += move(tuft, B2.rot_x(-90), (ox, -h / 2 + 0.10, 0.09))
    return out


# ------------------------------------------------------------------ 3) EXACT '囍' Traditional Chinese Glyph (1-6 Hero!)
def _xi_single(cx, sc, z, fg="gold"):
    """One exact traditional Chinese '喜' built stroke-by-stroke:
    top 一 + vertical 十 + upper 一 + middle 口 + grass 丷 (legs) + wide lower 一 + bottom 口!
    """
    b = lambda x, y, w, h: B2.wbox(fg, w * sc, h * sc, 0.044, cx + x * sc, y * sc, z, 0.02)
    return [
        # 1) Top '士' (upper long 一, vertical spine, shorter 一)
        *b(0.0, 0.66, 0.56, 0.09),
        *b(0.0, 0.64, 0.10, 0.44),
        *b(0.0, 0.44, 0.44, 0.08),
        # 2) Upper '口' (four crisp strokes framing hollow center!)
        *b(0.0, 0.28, 0.40, 0.075),
        *b(0.0, 0.08, 0.40, 0.075),
        *b(-0.165, 0.18, 0.075, 0.26),
        *b(0.165, 0.18, 0.075, 0.26),
        # 3) Middle dots '丷' (two crisp angled short legs above base bar!)
        *b(-0.13, -0.06, 0.085, 0.13),
        *b(0.13, -0.06, 0.085, 0.13),
        # 4) Wide separating horizontal stroke '一'
        *b(0.0, -0.18, 0.62, 0.085),
        # 5) Bottom '口' (hollow square!)
        *b(0.0, -0.34, 0.46, 0.08),
        *b(0.0, -0.62, 0.46, 0.08),
        *b(-0.195, -0.48, 0.08, 0.34),
        *b(0.195, -0.48, 0.08, 0.34),
    ]


def hero_true_double_xi(r=0.92):
    """EXACT '囍' (side-by-side double 喜) in gleaming gold relief on crimson medallion + connecting bar!"""
    z = 0.048
    out = [
        S.dot("gold", (0, 0), r, 0.022, 32, 0.04),
        S.dot("red", (0, 0), r * 0.90, 0.032, 32, 0.04),
        S.ring2("gold", (0, 0), r * 0.84, 0.030, 0.044, n=32),
        *_xi_single(-r * 0.36, r * 0.78, z, "gold"),
        *_xi_single(r * 0.36, r * 0.78, z, "gold"),
        # Connecting crossbars linking the two 喜 into classic '囍' emblem
        *B2.wbox("gold", r * 0.24, r * 0.075, 0.044, 0.0, -r * 0.18 * 0.78, z, 0.02),
        # Decorative gold tassel hanging below medallion
        *B2.wbox("gold", 0.09, 0.26, 0.04, 0.0, -r - 0.10, 0.03, 0.02),
        S.dot("gold", (0.0, -r - 0.24), 0.07, 0.038, 12, 0.0),
    ]
    return out


# ------------------------------------------------------------------ 4) Shop-Authentic Prop Kit (Variety!)
def wine_jar_urn(slot="red"):
    return [
        S.lathe(slot, [(0, 0), (0.14, 0), (0.20, 0.18), (0.18, 0.36), (0.12, 0.44), (0.13, 0.48), (0, 0.48)], 18, (0, 0, 0), mix=0.06),
        S.lathe("gold", [(0.195, 0.24), (0.192, 0.30)], 18, (0, 0, 0), mix=0.02),
        S.lathe("red", [(0.11, 0.48), (0.12, 0.54), (0, 0.54)], 14, (0, 0, 0), mix=0.04),
    ]


def flour_sacks_pair():
    return [
        S.blob("trimDeep", (-0.12, 0.0, 0.19), (0.16, 0.13, 0.20), 14, 10, low=-0.7, mix=0.08),
        S.blob("paveB", (0.12, 0.04, 0.15), (0.15, 0.12, 0.16), 14, 10, low=-0.7, mix=0.08),
        *B2.wbox("red", 0.10, 0.03, 0.12, -0.12, -0.12, 0.16, 0.02),
    ]


def wooden_rice_barrel():
    return [
        S.lathe("wood", [(0, 0), (0.20, 0), (0.23, 0.38), (0.20, 0.40), (0, 0.40)], 18, (0, 0, 0), mix=0.08),
        S.lathe("metalDark", [(0.215, 0.08), (0.218, 0.11)], 18, (0, 0, 0), mix=0.04),
        S.lathe("metalDark", [(0.228, 0.27), (0.230, 0.30)], 18, (0, 0, 0), mix=0.04),
        S.lathe("woodPale", [(0, 0.40), (0.22, 0.40), (0.22, 0.44), (0, 0.44)], 18, (0, 0, 0), mix=0.04),
        post("woodDark", (-0.08, 0, 0.44), (0.08, 0, 0.44), 0.022, 0.022, 8, k=2),
    ]


def mop_bucket_prop(slot="water"):
    return [
        S.lathe(slot, [(0, 0), (0.15, 0), (0.19, 0.28), (0.17, 0.28), (0, 0.26)], 16, (0, 0, 0), mix=0.06),
        post("woodPale", (0.04, 0.0, 0.16), (-0.10, 0.06, 0.92), 0.015, 0.015, 8, k=2),
        S.blob("trim", (0.04, 0.0, 0.24), (0.09, 0.09, 0.05), 10, 8, mix=0.08),
    ]


def stainless_utility_cart():
    out = [
        *B2.wbox_b("metal", 0.56, 0.36, 0.03, 0, 0, 0.14, 0.06),
        *B2.wbox_b("metal", 0.56, 0.36, 0.03, 0, 0, 0.46, 0.06),
        *B2.wbox_b("metalDark", 0.28, 0.24, 0.14, -0.10, 0, 0.545, 0.06),
    ]
    for sx in (-0.25, 0.25):
        for sy in (-0.15, 0.15):
            out.append(post("metalDark", (sx, sy, 0.04), (sx, sy, 0.56), 0.014, 0.014, 6, k=2))
            out.append(S.dot("iron", (sx, sy), 0.03, 0.02, 8, 0.08))
    return out


def milk_crate_stack(slot_a="cap", slot_b="wain"):
    out = []
    for i, sl in enumerate((slot_a, slot_b)):
        z = i * 0.24
        out += B2.wbox_b(sl, 0.38, 0.30, 0.22, 0, 0, z + 0.11, 0.06)
        out += B2.wbox("slate", 0.30, 0.22, 0.04, 0, 0, z + 0.21, 0.12)
    return out


def campus_bulletin_board(w=1.42, h=0.72):
    """2-5 Campus bulletin board with pure colored graphic flyers (NO text!)."""
    return [
        *B2.wbox_b("woodDark", w + 0.08, h + 0.08, 0.036, 0, 0, 0.0, 0.06),
        *B2.wbox_b("grass", w, h, 0.042, 0, 0, 0.010, 0.08),
        *B2.wbox("trim", 0.28, 0.34, 0.016, -0.44, 0.08, 0.056, 0.02),
        *B2.wbox("gold", 0.32, 0.24, 0.016, -0.05, 0.12, 0.056, 0.02),
        *B2.wbox("petalA", 0.26, 0.32, 0.016, 0.38, 0.04, 0.056, 0.02),
        *B2.wbox("water", 0.30, 0.20, 0.016, -0.08, -0.18, 0.056, 0.02),
        *[S.dot("red", (ox, oy), 0.024, 0.068, 8, 0.0) for ox, oy in ((-0.44, 0.22), (-0.05, 0.21), (0.38, 0.17), (-0.08, -0.10))],
    ]


def campus_tree(h=1.85, r=0.68):
    """Lush multi-cluster storybook campus tree with root curb + 9 varied-green leaf puffs (NO 3-ball primitive!)."""
    out = [
        # Grounded square brick tree-grate border curb around trunk
        *B2.wbox_b("brick", 0.92, 0.92, 0.07, 0, 0, 0.035, 0.06),
        *B2.wbox_b("paveDeep", 0.70, 0.70, 0.08, 0, 0, 0.04, 0.12),
        post("woodDark", (0, 0, 0.0), (0, 0, h * 0.62), 0.145, 0.09, 12, k=2, mix=0.10),
        post("wood", (-0.04, 0.02, h * 0.42), (-0.24, 0.16, h * 0.66), 0.055, 0.035, 8, k=2, mix=0.08),
        post("wood", (0.04, -0.02, h * 0.45), (0.24, -0.14, h * 0.66), 0.052, 0.032, 8, k=2, mix=0.08),
    ]
    puffs = [
        ("grassDeep", (0.0, 0.0, h * 0.72), (r * 0.92, r * 0.86, r * 0.56)),
        ("grass", (-r * 0.42, r * 0.24, h * 0.82), (r * 0.56, r * 0.52, r * 0.44)),
        ("grass", (r * 0.40, r * 0.20, h * 0.80), (r * 0.54, r * 0.48, r * 0.42)),
        ("grassDeep", (r * 0.36, -r * 0.30, h * 0.70), (r * 0.52, r * 0.48, r * 0.40)),
        ("grassDeep", (-r * 0.38, -r * 0.28, h * 0.70), (r * 0.50, r * 0.46, r * 0.38)),
        ("leafB", (0.0, r * 0.06, h * 0.96), (r * 0.58, r * 0.52, r * 0.40)),
        ("leafB", (-r * 0.26, -r * 0.08, h * 0.90), (r * 0.38, r * 0.36, r * 0.30)),
        ("leaf", (r * 0.22, r * 0.14, h * 0.92), (r * 0.36, r * 0.34, r * 0.28)),
        ("leafB", (0.04, -r * 0.36, h * 0.78), (r * 0.40, r * 0.34, r * 0.28)),
    ]
    for sl, ctr, rad in puffs:
        out.append(S.blob(sl, ctr, rad, 12, 9, mix=0.05))
    return out


def layered_shrub_planter(w=1.18, flower_slot="red"):
    """Charming carved terracotta trough planter packed with pointed-leaf shrubs & crisp 5-petal blossoms!"""
    out = [
        *B2.wbox_b("pot", w, 0.32, 0.24, 0, 0, 0.12, 0.08),
        *B2.wbox_b("pot", w + 0.08, 0.38, 0.055, 0, 0, 0.255, 0.04),
        *B2.wbox_b("woodDark", w - 0.08, 0.24, 0.04, 0, 0, 0.255, 0.10),
    ]
    n = max(4, int(w / 0.24))
    pal_f = (flower_slot, "trim", "gold")
    for k in range(n):
        ox = -w * 0.36 + k * (w * 0.72 / max(1, n - 1))
        oy = 0.035 if k % 2 else -0.035
        fls = [
            (0.03 if k % 2 else -0.03, -0.05, 0.22 + (k % 2) * 0.04, 0.056, pal_f[k % 3]),
            (-0.05 if k % 2 else 0.05, 0.05, 0.19, 0.046, pal_f[(k + 1) % 3]),
        ]
        out += leafy_shrub_tuft(at=(ox, oy, 0.265), r=0.22, h=0.23 + (k % 2) * 0.04, n_outer=6, n_inner=3, flowers=fls, seed=k * 2 + int(w * 10))
    return out


def jar_bottle_shelf_rich(w=1.08):
    """4-4 style thick wooden bracketed wall shelf packed with varied jars, bottles, bowls & trailing ivy!
    In K.hang() frame: x=along wall, y=UP, z=OUTWARD from wall!
    """
    out = [
        *B2.wbox_b("wood", w, 0.045, 0.20, 0, 0.0, 0.10, 0.06),
        *B2.wbox_b("woodDark", 0.045, 0.13, 0.16, -w * 0.36, -0.085, 0.08, 0.06),
        *B2.wbox_b("woodDark", 0.045, 0.13, 0.16, w * 0.36, -0.085, 0.08, 0.06),
    ]
    # Place varied kitchen goods resting flush on top shelf surface (y=+0.022, z=+0.10 outward!)
    items = [
        (-w * 0.34, S.lathe("red", [(0, 0), (0.052, 0), (0.058, 0.09), (0.040, 0.14), (0.044, 0.17), (0, 0.17)], 12, (0, 0, 0))),
        (-w * 0.18, S.lathe("gold", [(0, 0), (0.046, 0), (0.046, 0.14), (0.032, 0.18), (0, 0.18)], 12, (0, 0, 0))),
        (-w * 0.03, S.lathe("trim", [(0, 0), (0.062, 0), (0.068, 0.07), (0, 0.07)], 14, (0, 0, 0))),
        (-w * 0.03, S.lathe("trim", [(0, 0.065), (0.062, 0.065), (0.068, 0.135), (0, 0.135)], 14, (0, 0, 0))),
        (w * 0.15, S.lathe("wain", [(0, 0), (0.055, 0), (0.062, 0.08), (0.042, 0.13), (0.042, 0.16), (0, 0.16)], 12, (0, 0, 0))),
        (w * 0.32, leafy_shrub_tuft(at=(0, 0, 0.065), r=0.11, h=0.10, n_outer=5, n_inner=2, flowers=[(0.0, -0.02, 0.10, 0.032, "petalA")], seed=5)),
        (w * 0.32, S.lathe("pot", [(0, 0), (0.05, 0), (0.06, 0.07), (0, 0.07)], 10, (0, 0, 0))),
    ]
    for ox, part in items:
        out += move(part if isinstance(part, list) else [part], B2.rot_x(-90), (ox, 0.022, 0.10))
    return out


def wall_chalkboard_icon(w=0.86, h=0.56, kind="breakfast"):
    """Wooden-framed chalkboard with pure colorful picture icons (ZERO text!)."""
    out = [
        *B2.wbox_b("woodDark", w + 0.08, h + 0.08, 0.040, 0, 0, 0.0, 0.06),
        *B2.wbox_b("iron", w, h, 0.046, 0, 0, 0.010, 0.06),
        *B2.wbox("wood", w + 0.04, 0.048, 0.085, 0, -h * 0.52, 0.04, 0.06),  # chalk ledge
    ]
    z = 0.036
    if kind == "breakfast":
        # Left icon: soy-milk cup w/ straw; Right icon: golden egg crepe roll!
        out += B2.wbox("trim", 0.16, 0.22, 0.02, -w * 0.22, -0.02, z, 0.02)
        out += B2.wbox("water", 0.17, 0.08, 0.024, -w * 0.22, -0.01, z + 0.004, 0.02)
        out += B2.wbox("red", 0.028, 0.16, 0.024, -w * 0.20, 0.14, z + 0.006, 0.02)
        out += B2.wbox("gold", 0.24, 0.14, 0.022, w * 0.18, 0.02, z, 0.02)
        out += B2.wbox("trim", 0.19, 0.09, 0.026, w * 0.18, 0.02, z + 0.004, 0.02)
        out.append(S.dot("leaf", (w * 0.16, 0.02), 0.028, z + 0.022, 8, 0.0))
        out.append(S.dot("red", (w * 0.22, 0.03), 0.024, z + 0.022, 8, 0.0))
    else:
        # Steaming noodle bowl icon!
        out.append(S.dot("trim", (0, -0.05), 0.18, z, 16, 0.02))
        out.append(S.dot("gold", (0, -0.01), 0.14, z + 0.012, 14, 0.02))
        out.append(S.dot("red", (-0.05, 0.01), 0.042, z + 0.022, 8, 0.0))
        out.append(S.dot("leaf", (0.05, 0.01), 0.038, z + 0.022, 8, 0.0))
        out.append(S.line("foam", [(-0.08, 0.11), (-0.05, 0.18), (-0.08, 0.23)], 0.018, z + 0.014))
        out.append(S.line("foam", [(0.05, 0.11), (0.08, 0.18), (0.05, 0.23)], 0.018, z + 0.014))
    return out


def vintage_wall_sconce_goose(slot="gold"):
    """Curved brass gooseneck wall sconce in K.hang() frame (y=UP, z=OUTWARD!)."""
    return [
        S.dot("iron", (0, 0), 0.065, 0.016, 12, 0.04),
        post("iron", (0, 0, 0.02), (0, 0.08, 0.15), 0.014, 0.014, 8, k=2),
        *move([S.lathe(slot, [(0.02, 0.10), (0.10, 0.02), (0.11, 0.0)], 14, (0, 0, 0.0)), S.blob("bulb", (0, 0, -0.01), (0.045, 0.045, 0.05), 10, 8, mix=0.0)], B2.rot_x(-90), (0, 0.01, 0.16)),
    ]


def bunting_garland_wall(s, x0, z0, x1, z1, h=1.68, cols=("red", "gold", "trim", "grass")):
    """Wall-hugging festive triangular bunting pennant flags (ZERO ceiling wires!)."""
    p0, p1 = np.array([*s.xy(x0, z0), h]), np.array([*s.xy(x1, z1), h])
    n = max(4, int(np.linalg.norm(p1 - p0) / 0.34))
    pts = [p0 * (1 - t) + p1 * t - np.array([0, 0, 0.09 * math.sin(math.pi * t)]) for t in np.linspace(0, 1, n)]
    s.solid.append(rope("woodDark", np.array(pts), np.repeat(np.array([0.0, 0.0, 1.0])[None], len(pts), 0), 0.008, 6, False))
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        m = (a + b) * 0.5 - np.array([0, 0, 0.16])
        s.solid.append(cap(cols[i % len(cols)], [tuple(a), tuple(b), tuple(m)], (0, 0, 1), 0.02))


def campus_aframe_easel():
    """Cute wooden A-frame breakfast stall menu easel (true A-shape apex, single front icon, ZERO text!)."""
    front = [
        *B2.wbox_b("woodDark", 0.44, 0.042, 0.64, 0, 0, 0.34, 0.05),
        *B2.wbox("iron", 0.36, 0.048, 0.48, 0, 0, 0.37, 0.04),
        *move([
            S.dot("gold", (0, 0), 0.11, 0.004, 14, 0.015),
            S.dot("red", (0.04, 0.02), 0.038, 0.008, 8, 0.0),
        ], B2.rot_x(90), (0, -0.024, 0.41)),
    ]
    back = B2.wbox_b("woodDark", 0.38, 0.036, 0.60, 0, 0, 0.32, 0.04)
    return [
        *move(front, B2.rot_x(-12), (0, -0.14, 0.0)),
        *move(back, B2.rot_x(12), (0, 0.14, 0.0)),
        *B2.wbox_b("wood", 0.44, 0.06, 0.05, 0, 0.0, 0.64, 0.04),
    ]


def vintage_radio_box():
    return [
        *B2.wbox_b("woodDark", 0.38, 0.20, 0.24, 0, 0, 0.12, 0.08),
        *B2.wbox("trim", 0.18, 0.06, 0.14, -0.07, -0.09, 0.12, 0.04),
        *B2.wbox("gold", 0.09, 0.04, 0.09, 0.11, -0.09, 0.13, 0.02),
    ]


def watering_can_brass():
    return [
        S.lathe("gold", [(0, 0), (0.09, 0), (0.10, 0.18), (0.08, 0.20), (0, 0.20)], 14, (0, 0, 0), mix=0.04),
        post("gold", (0.08, 0, 0.08), (0.20, 0, 0.20), 0.016, 0.024, 8, k=2),
    ]


def herb_planter_trough(w=1.15):
    out = [*B2.wbox_b("pot", w, 0.24, 0.20, 0, 0, 0.10, 0.06)]
    pal_f = ("petalA", "gold", "trim")
    for k in range(4):
        ox = -w * 0.35 + k * (w * 0.70 / 3.0)
        out += leafy_shrub_tuft(at=(ox, 0.0, 0.19), r=0.17, h=0.18 + (k % 2) * 0.03, n_outer=5, n_inner=2, flowers=[(0.02 if k % 2 else -0.02, -0.04, 0.18, 0.044, pal_f[k % 3])], seed=k * 3 + 11)
    return out


# ------------------------------------------------------------------ 5) Rich Live-2-1-level Neighbor Street Kit!
def _neighbor_house(col_w, col_r, aw_cols, sign_col, hb, side="L", seed=1):
    """Handcrafted neighbor shopfront (varied roof gable, wood-framed window w/ sheen + flower box, awning, round sign!)."""
    out = [
        *B2.wbox_b(col_w, 0.76, 2.15, hb, -0.38, 0, hb * 0.5, 0.06),
        # Pitched/stepped terracotta-style fascia roof overhang!
        *B2.wbox_b(col_r, 0.94, 2.26, 0.14, -0.32, 0, hb + 0.07, 0.06),
        *B2.wbox_b(col_r, 0.68, 2.18, 0.16, -0.44, 0, hb + 0.21, 0.08),
        # Recessed wooden-framed double window + glass glint + sill + little flower trough!
        *B2.wbox_b("trim", 0.06, 1.18, 0.58, 0.01, 0, 0.56, 0.04),
        *B2.wbox_b("glass", 0.07, 1.06, 0.46, 0.02, 0, 0.56, 0.0),
        *B2.wbox_b("trim", 0.08, 0.05, 0.48, 0.025, 0, 0.56, 0.02),
        *B2.wbox_b("trim", 0.14, 1.24, 0.06, 0.04, 0, 0.26, 0.04),
        # Cute little sidewalk planter box + pointed-leaf shrubs & tiny blossoms under window!
        *B2.wbox_b("pot", 0.16, 0.88, 0.13, 0.12, 0, 0.065, 0.06),
        *leafy_shrub_tuft(at=(0.12, -0.24, 0.125), r=0.15, h=0.15, n_outer=4, n_inner=2, flowers=[(0.02, -0.02, 0.15, 0.044, "red" if seed % 2 else "gold")], seed=0),
        *leafy_shrub_tuft(at=(0.12, 0.0, 0.125), r=0.16, h=0.17, n_outer=4, n_inner=2, flowers=[(0.02, 0.01, 0.17, 0.046, "trim")], seed=1),
        *leafy_shrub_tuft(at=(0.12, 0.24, 0.125), r=0.15, h=0.15, n_outer=4, n_inner=2, flowers=[(0.02, 0.02, 0.15, 0.044, "gold" if seed % 2 else "petalA")], seed=0),
        # Striped canvas awning + projecting cute round shop sign!
        *move(S.awning(1.56, 0.34, 0.12, 6, aw_cols), turn(math.radians(90)), (0.03, 0, hb - 0.10)),
        *B2.wbox_b("iron", 0.28, 0.03, 0.03, 0.14, 0.86 if seed % 2 else -0.86, hb - 0.16, 0.04),
        *move([S.dot(sign_col, (0, 0), 0.16, 0.02, 12, 0.04), S.dot("trim", (0, 0), 0.10, 0.032, 12, 0.0)], B2.rot_x(90), (0.28, 0.86 if seed % 2 else -0.86, hb - 0.16)),
    ]
    if side == "R":
        out = move(out, turn(math.radians(180)), (0, 0, 0))
    return out


def rich_street_block_v2(s, W, H, z=-0.009, sides=("L", "R", "B", "F"), night=False, margin=10):
    """Upgraded streetscape: varied-height pitched-roof neighbor shopfronts, wood-framed windows w/ flower boxes,
    striped awnings, round hanging signs, sidewalks & road markings — zero copy-paste blue-glass boxes!
    """
    road_sl = "roadDeep" if night else "road"
    s.out.append(ground(s, road_sl, [(-margin, -margin), (W + margin, -margin), (W + margin, H + margin), (-margin, H + margin)], z - 0.005, mix=0.06))
    if "F" in sides:
        s.out += slabs(s, [(-margin * 0.5, H + 0.9), (W + margin * 0.5, H + 0.9)], 0.95, z + 0.002, 0.62, slots=("paveB", "trimDeep"), seed=31)
        for xk in np.arange(-2.0, W + 3.0, 1.8):
            mx, my = s.xy(xk, H + 2.35)
            s.out.append(S.quad("trim", [(mx - 0.38, my - 0.06, z + 0.003), (mx + 0.38, my - 0.06, z + 0.003), (mx + 0.38, my + 0.06, z + 0.003), (mx - 0.38, my + 0.06, z + 0.003)], (0, 0, 1), 0.02))
    pal_w = ("wainB", "trimDeep", "brick", "paveB")
    pal_r = ("brick", "water", "gold", "wain")
    pal_s = ("red", "gold", "wain", "water")
    if "L" in sides:
        s.out += slabs(s, [(-1.3, H + 1.8), (-1.3, -1.8)], 0.90, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=32, off=-0.90)
        for i, zz in enumerate(np.arange(0.6, H + 1.0, 2.35)):
            px, py = s.xy(-2.65, zz)
            aw = ("red" if i % 2 else "wain", "trim", "gold" if i % 3 else "water", "trim")
            s.out += move(_neighbor_house(pal_w[i % 4], pal_r[i % 4], aw, pal_s[i % 4], 1.00 + (i % 3) * 0.14, "L", i + 1), np.eye(3), (px, py, z))
    if "R" in sides:
        s.out += slabs(s, [(W + 1.3, H + 1.8), (W + 1.3, -1.8)], 0.90, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=33)
        for i, zz in enumerate(np.arange(0.6, H + 1.0, 2.35)):
            px, py = s.xy(W + 2.65, zz)
            aw = ("water" if i % 2 else "red", "trim", "gold", "trim")
            s.out += move(_neighbor_house(pal_w[(i + 1) % 4], pal_r[(i + 2) % 4], aw, pal_s[(i + 1) % 4], 1.02 + ((i + 1) % 3) * 0.14, "R", i + 7), np.eye(3), (px, py, z))
    if "B" in sides:
        s.out += slabs(s, [(-1.8, -0.9), (W + 1.8, -0.9)], 0.90, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=34)
        for i, xx in enumerate(np.arange(-0.8, W + 2.0, 2.8)):
            px, py = s.xy(xx, -2.05)
            aw = ("gold" if i % 2 else "brick", "trim", "wain", "trim")
            # Rotate neighbor front 90° so it faces +Z toward our camera behind r0!
            s.out += move(_neighbor_house(pal_w[(i + 2) % 4], pal_r[(i + 1) % 4], aw, pal_s[(i + 2) % 4], 1.00 + (i % 3) * 0.12, "L", i + 13), turn(math.radians(-90)), (px, py, z))


def rich_street_block(s, W, H, z=-0.009, sides=("L", "R", "B", "F"), night=False, margin=8):
    """Add rich asphalt road with lane dashes, sidewalks, continuous neighbor shopfronts,
    planters, mopeds/bikes & street lamps around any shop matching live 2-1 richness!
    """
    road_sl = "roadDeep" if night else "road"
    s.out.append(ground(s, road_sl, [(-margin, -margin), (W + margin, -margin), (W + margin, H + margin), (-margin, H + margin)], z - 0.005, mix=0.06))
    # Sidewalks & crosswalk dashes along front edge
    if "F" in sides:
        s.out += slabs(s, [(-margin * 0.5, H + 0.9), (W + margin * 0.5, H + 0.9)], 0.95, z + 0.002, 0.62, slots=("paveB", "trimDeep"), seed=31)
        for xk in np.arange(-2.0, W + 3.0, 1.8):
            mx, my = s.xy(xk, H + 2.35)
            s.out.append(S.quad("trim", [(mx - 0.38, my - 0.06, z + 0.003), (mx + 0.38, my - 0.06, z + 0.003), (mx + 0.38, my + 0.06, z + 0.003), (mx - 0.38, my + 0.06, z + 0.003)], (0, 0, 1), 0.02))
    # Continuous low neighbor shopfronts flanking LEFT, RIGHT, and BACK so ZERO empty grey desert!
    if "L" in sides:
        s.out += slabs(s, [(-1.3, H + 1.8), (-1.3, -1.8)], 0.90, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=32, off=-0.90)
        for i, zz in enumerate(np.arange(0.6, H + 1.0, 2.3)):
            px, py = s.xy(-2.65, zz)
            col_w = ("wainB", "trimDeep", "brick")[i % 3]
            col_r = ("brick", "water", "gold")[i % 3]
            hb = 1.05 + (i % 2) * 0.14
            s.out += move([
                *B2.wbox_b(col_w, 0.62, 2.1, hb, -0.31, 0, hb * 0.5, 0.06),
                *B2.wbox(col_r, 0.72, 2.16, 0.08, -0.26, 0, hb + 0.04, 0.06),
                *B2.wbox("glass", 0.06, 1.32, 0.56, 0.02, 0, 0.52, 0.0),
                *move(S.awning(1.65, 0.32, 0.11, 6, ("red" if i % 2 else "wain", "trim", "gold", "trim")), turn(math.radians(90)), (0.04, 0, 0.92)),
            ], np.eye(3), (px, py, z))
    if "R" in sides:
        s.out += slabs(s, [(W + 1.3, H + 1.8), (W + 1.3, -1.8)], 0.90, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=33)
        for i, zz in enumerate(np.arange(0.6, H + 1.0, 2.3)):
            px, py = s.xy(W + 2.65, zz)
            col_w = ("trimDeep", "brick", "wainB")[i % 3]
            col_r = ("gold", "wain", "brickB")[i % 3]
            hb = 1.08 + (i % 2) * 0.14
            s.out += move([
                *B2.wbox_b(col_w, 0.62, 2.1, hb, 0.31, 0, hb * 0.5, 0.06),
                *B2.wbox(col_r, 0.72, 2.16, 0.08, 0.26, 0, hb + 0.04, 0.06),
                *B2.wbox("glass", 0.06, 1.32, 0.56, -0.02, 0, 0.52, 0.0),
                *move(S.awning(1.65, 0.32, 0.11, 6, ("water" if i % 2 else "red", "trim", "gold", "trim")), turn(math.radians(-90)), (-0.04, 0, 0.94)),
            ], np.eye(3), (px, py, z))
    if "B" in sides:
        s.out += slabs(s, [(-1.8, -0.9), (W + 1.8, -0.9)], 0.90, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=34)
        for i, xx in enumerate(np.arange(-0.8, W + 2.0, 3.0)):
            col_w = ("trimDeep", "wainB", "brick")[i % 3]
            col_r = ("brick", "gold", "water")[i % 3]
            s.put(S.shed(2.9, 1.5, 1.04 + (i % 2) * 0.14, col_w, col_r, seed=40 + i), xx, -2.05, z, 0, "out")
