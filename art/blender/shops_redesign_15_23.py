"""Redesign Pilot v3 ("老店新開" — tuned to mean luminance 165..180, >225 <= 10%!):
  - 1-5 樓中樓 (16x15, canonical origin/claude/multi-ai-handoff JSON: 10 tables / 26 seats!)
    * 1F lower half r7..r14 (front wall OUTSIDE r14 at z=15.03!)
    * 2F upper half r0..r7 (DISTINCT warm milk-tea/wood private dining room 包廂!)
    * Unified wood UP/DOWN split stairs (2F descends into ENCLOSED indoor stairwell, NO sky!)
    * Enlarged 1.3x noodle-bowl mural unobstructed by lanterns, brushed-steel exhaust hood!
  - 2-3 機車族的早餐店 (16x8)
    * Muted butter-mustard + dusty sky-blue + brick-tomato red + deeper pale terrazzo + steel tops!
    * NO longitudinal beam over bikes, NO pillar in front of bays, light-painted bays!
    * Front-facing soy-milk cup drink hero, zero awning/lightbox overlap, continuous opposite shops!
  - Both packed with Taiwanese small-shop props (red stools, chopstick caddy, vintage fan,
    calendar, steamers, newspaper rack, empty plastic utility baskets — zero food resemblance!).

Other 10 shops PAUSED. Zero game code changes.
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import no_bpy_shim

no_bpy_shim.install()

import numpy as np
import shop_parts_5 as S
import shopkit as K
import shops as SH
import shops_breakfast_v2 as B2
from chef_common import Part, write_glb
from dining import LIGHT, P_, Q, T, cap, move, post, rect, rope, skin, slab, solid, turn
from sdf import V, smoothstep, unit
from shop_base import HIGH, LOW, Shop, ground, paving, slabs
from shop_zones import Zone
from shopkit import Arc, Hole, Line, TH, TOP, hang, lid, run
from shops_3 import ends

ROOT = Path(HERE).resolve().parents[1]
ALLEY = "alley-diner"
MAPS_DIR = ROOT / "docs" / "levels" / "data"
OUT_DIR = ROOT / "assets" / "glb" / "redesign" / "shops"

MAP_15_DATA = json.loads((MAPS_DIR / "1-5.json").read_text(encoding="utf-8"))
MAP_23_DATA = json.loads((MAPS_DIR / "2-3.json").read_text(encoding="utf-8"))
MAP_15 = MAP_15_DATA["grid"]
MAP_23 = MAP_23_DATA["grid"]

# ------------------------------------------------------------------ 3 DISTINCT MUTED PALETTES (target mean 165-180, >225 <= 10%!)
# 1-5 1F: 灰薄荷 + 奶茶磚橘 + 不鏽鋼檯面 (bustling renovated alley noodle shop!)
PAL_15_1F = dict(
    wall="#b7c6b9", wallDeep="#8ea393",
    wain="#6e9b86", wainB="#82ad98", wainDeep="#4b7361",
    tile="#8e9d93", tileB="#7e8e84", grout="#5e6c63",
    pave="#b19982", paveB="#bda791", line="#a3816e", paveDeep="#87705e",
    cab="#678f7c", cabDeep="#476959", cabDoor="#a4b6a7",
    top="#9aa4a7", topDeep="#6f797d",   # brushed stainless steel! (no glaring white)
    wood="#b5865a", woodDark="#6d4b31", woodPale="#cfa476",
    trim="#d6cec0", trimDeep="#b2a898", reveal="#c7c4b5",
    cap="#be6a48", capDeep="#934c31",
    red="#c4563a", ember="#9c3f29", gold="#cc9830", crisp="#a47620",
    lamp="#c45a3c", lampDeep="#953f29", bulb="#ffda7a",
    cloth="#c4563a", knob="#d8a840", kick="#42362e",
    water="#5f9c98", waterDeep="#3d7370", foam="#cfd8dc",
    road="#7e7970", roadDeep="#635f57",
    glass="#98bfcc", glassDeep="#6b96a6", shine="#d4e6ec",
    brick="#c48266", brickB="#ab6b51", brickDeep="#844e39", mortar="#c9bca8",
    pot="#ba6f4d", potDeep="#8e4f34",
    leaf="#5d9454", leafDark="#3a6636", leafB="#7cb06c",
    petalA="#cc8066", petalB="#d6be86", petalC="#74a895",
    metal="#a8b2b6", metalDark="#6d7a80", iron="#3e4948",
    slate="#354642", chalk="#d9d4c8", rope="#bfa47c",
    grass="#6f965c", grassDeep="#4e703f",
)
HALL_15_1F = dict(tileA="#94a399", tileB="#b0937a", grout="#627067")

# 1-5 2F: 奶茶牆 + 暖木腰板 + 放大變淡舊花磚 (cozy warm private dining room 包廂 — CLEARLY distinct from 1F!)
PAL_15_2F = dict(
    PAL_15_1F,
    wall="#c4b299", wallDeep="#9c8970",
    wain="#82634b", wainB="#96755b", wainDeep="#5e4635",
    pave="#a3876b", paveB="#b2987d", line="#94785e", paveDeep="#846b54",
    cab="#87664c", cabDeep="#5e4532", cabDoor="#b8a186",
    top="#ab8054", topDeep="#7d5a38",   # warm wood tops for private room!
    cap="#b57148", capDeep="#8a5232",
    lamp="#cc9636", lampDeep="#9e7124",
    water="#649490", waterDeep="#436e6a",
)
HALL_15_2F = dict(tileA="#a3876b", tileB="#b2987d", grout="#846b54")

# 2-3: 奶茶奶油黃 + 灰天空藍 + 番茄磚紅 + 淺灰磨石子 + 不鏽鋼檯面
PAL_23_V3 = dict(
    wall="#cbb784", wallDeep="#a59260",
    wain="#6396b5", wainB="#7ba9c4", wainDeep="#436f8c",
    tile="#9f9a8d", tileB="#8f8a7d", grout="#726d62",   # muted pale-grey terrazzo floor!
    pave="#9ab2c2", paveB="#bdb394", line="#be4738", paveDeep="#7d96a6",
    cab="#5a8ca8", cabDeep="#3c6680", cabDoor="#cbc09e",
    top="#9ea7ab", topDeep="#727c80",   # brushed stainless steel!
    wood="#b88b5b", woodDark="#725034", woodPale="#d1ab7e",
    trim="#d6d1c6", trimDeep="#afa99c", reveal="#c6b78f",
    cap="#4c7f9e", capDeep="#315a75",
    red="#bd4737", ember="#963427", gold="#cf9c2e", crisp="#a4771d",
    lamp="#bd4737", lampDeep="#8f3225", bulb="#ffd97a",
    cloth="#5c92b3", knob="#d4a438", kick="#3a4854",
    water="#5c9ec4", waterDeep="#3c7399", foam="#d0d8dc",
    road="#4d5359", roadDeep="#3a4045",
    glass="#98bed0", glassDeep="#6992a6", shine="#d2e4ec",
    brick="#c48268", brickB="#b06d54", brickDeep="#8a503b", mortar="#cbc0ad",
    pot="#c47854", potDeep="#965638",
    leaf="#5a9452", leafDark="#376634", leafB="#7bb068",
    petalA="#cc8272", petalB="#d6c086", petalC="#74aac4",
    metal="#aeb7bc", metalDark="#6e7c85", iron="#38444d",
    slate="#263440", chalk="#dad5c8", rope="#bfa47c",
    grass="#6c965c", grassDeep="#4d703f",
)
HALL_23_V3 = dict(tileA="#9f9a8d", tileB="#9ab2c2", grout="#726d62")


# ------------------------------------------------------------------ shared helpers & Taiwanese small-shop props!
def draw_terrazzo_floor(s, x0, z0, x1, z1, base_slot="tile", chips=("wain", "gold", "red", "metalDark"), n_chips=380, seed=101, z=0.0006):
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(base_slot, [(p0[0], p0[1], z - 0.0002), (p1[0], p0[1], z - 0.0002), (p1[0], p1[1], z - 0.0002), (p0[0], p1[1], z - 0.0002)], (0, 0, 1), 0.04))
    rng = np.random.default_rng(seed)
    for _ in range(n_chips):
        gx = float(rng.uniform(x0 + 0.08, x1 - 0.08))
        gz = float(rng.uniform(z0 + 0.08, z1 - 0.08))
        px, py = s.xy(gx, gz)
        r = float(rng.uniform(0.016, 0.036))
        sl = chips[int(rng.integers(0, len(chips)))]
        s.solid.append(S.dot(sl, (px, py), r, z + 0.0005, 5, float(rng.uniform(0.0, 0.14))))


def large_soft_flower_tiles(s, x0, z0, x1, z1, z=0.0005, slots=("pave", "paveB", "line")):
    """1.0-cell ENLARGED softer patterned cement tiles (淡雅大格花磚 — NO grid lines/borders!)."""
    g = 0.004
    for r in range(z0, z1):
        for c in range(x0, x1):
            m = s.xy(c + 0.5, r + 0.5)
            a = T / 2.0 - g
            s.solid.append(S.quad(slots[0], [(m[0] - a, m[1] - a, z), (m[0] + a, m[1] - a, z), (m[0] + a, m[1] + a, z), (m[0] - a, m[1] + a, z)], (0, 0, 1), 0.10 if (c + r) % 2 else 0.18))
            q = a * 0.66
            s.solid.append(S.quad(slots[1], [(m[0], m[1] - q, z + 0.0008), (m[0] + q, m[1], z + 0.0008), (m[0], m[1] + q, z + 0.0008), (m[0] - q, m[1], z + 0.0008)], (0, 0, 1), 0.14))
            k = a * 0.22
            s.solid.append(S.quad(slots[2], [(m[0] - k, m[1] - k, z + 0.0014), (m[0] + k, m[1] - k, z + 0.0014), (m[0] + k, m[1] + k, z + 0.0014), (m[0] - k, m[1] + k, z + 0.0014)], (0, 0, 1), 0.24))


def draw_wood_planks(s, x0, z0, x1, z1, base_slot="woodPale", alt_slot="wood", plank_w=0.30, seed=71, z=0.0005):
    """Staggered warm wood planks (NO black divider lines, gentle natural tone variation)."""
    rng = np.random.default_rng(seed)
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(alt_slot, [(p0[0], p0[1], z - 0.0003), (p1[0], p0[1], z - 0.0003), (p1[0], p1[1], z - 0.0003), (p0[0], p1[1], z - 0.0003)], (0, 0, 1), 0.16))
    y = p0[1]
    row = 0
    while y < p1[1] - 0.01:
        y2 = min(y + plank_w, p1[1])
        x = p0[0] - (0.35 if row % 2 else 0.0)
        while x < p1[0] - 0.01:
            ln = float(rng.uniform(0.95, 1.65))
            xa, xb = max(x, p0[0]), min(x + ln - 0.006, p1[0])
            if xb - xa > 0.08:
                sl = base_slot if (row + int(rng.integers(0, 2))) % 3 != 0 else alt_slot
                s.solid.append(S.quad(sl, [(xa, y + 0.004, z), (xb, y + 0.004, z), (xb, y2 - 0.004, z), (xa, y2 - 0.004, z)], (0, 0, 1), float(rng.uniform(0.05, 0.22))))
            x += ln
        y = y2
        row += 1


def draw_brick_floor(s, x0, z0, x1, z1, slot_a="pave", slot_b="paveB", mortar_slot="paveDeep", seed=73, z=0.0005):
    """Muted staggered clay/terracotta floor bricks (NO hard dark borders)."""
    rng = np.random.default_rng(seed)
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(mortar_slot, [(p0[0], p0[1], z - 0.0003), (p1[0], p0[1], z - 0.0003), (p1[0], p1[1], z - 0.0003), (p0[0], p1[1], z - 0.0003)], (0, 0, 1), 0.14))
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
                s.solid.append(S.quad(sl, [(xa, y + 0.005, z), (xb, y + 0.005, z), (xb, y2 - 0.005, z), (xa, y2 - 0.005, z)], (0, 0, 1), float(rng.uniform(0.06, 0.24))))
            x += bw
        y = y2
        row += 1


def draw_soft_slab_floor(s, x0, z0, x1, z1, slot_a="tile", slot_b="tileB", grout_slot="grout", sz=0.68, seed=79, z=0.0005):
    """Large muted stone/concrete slabs with subtle tonal variation (NO dark grid lines!)."""
    rng = np.random.default_rng(seed)
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(grout_slot, [(p0[0], p0[1], z - 0.0003), (p1[0], p0[1], z - 0.0003), (p1[0], p1[1], z - 0.0003), (p0[0], p1[1], z - 0.0003)], (0, 0, 1), 0.14))
    y = p0[1]
    while y < p1[1] - 0.01:
        y2 = min(y + sz, p1[1])
        x = p0[0]
        while x < p1[0] - 0.01:
            x2 = min(x + sz, p1[0])
            sl = slot_a if rng.random() < 0.62 else slot_b
            s.solid.append(S.quad(sl, [(x + 0.005, y + 0.005, z), (x2 - 0.005, y + 0.005, z), (x2 - 0.005, y2 - 0.005, z), (x + 0.005, y2 - 0.005, z)], (0, 0, 1), float(rng.uniform(0.04, 0.18))))
            x = x2
        y = y2


def mountain_bird_mural(w=3.26, h=1.22):
    """Large framed Taiwanese mountain-and-plum-blossom bird mural (2F 包廂 hero!)."""
    out = [
        *B2.wbox_b("woodDark", w + 0.14, h + 0.14, 0.028, 0, 0, 0.014, 0.06),
        *B2.wbox_b("gold", w + 0.04, h + 0.04, 0.032, 0, 0, 0.016, 0.04),
        *B2.wbox_b("trim", w, h, 0.034, 0, 0, 0.018, 0.06),
    ]
    z = 0.040
    # Warm cream-sky dusk wash bands
    out += B2.wbox("petalB", w - 0.12, h * 0.42, 0.006, 0, h * 0.24, z, 0.14)
    # Soft coral rising sun disk behind mountains
    out.append(S.dot("red", (0.72, 0.24), 0.19, z + 0.004, 18, 0.08))
    # Layered misty hills (far muted teal -> mid sage -> near olive-jade)
    out.append(cap("glassDeep", [(-w * 0.47, -h * 0.44, z + 0.008), (-0.75, 0.20, z + 0.008), (-0.05, -0.04, z + 0.008), (0.62, 0.26, z + 0.008), (w * 0.47, -0.10, z + 0.008), (w * 0.47, -h * 0.44, z + 0.008)], (0, 0, 1), 0.10))
    out.append(cap("wain", [(-w * 0.47, -h * 0.44, z + 0.012), (-1.12, -0.02, z + 0.012), (-0.42, -0.18, z + 0.012), (0.28, 0.08, z + 0.012), (1.08, -0.12, z + 0.012), (w * 0.47, 0.05, z + 0.012), (w * 0.47, -h * 0.44, z + 0.012)], (0, 0, 1), 0.08))
    out.append(cap("grassDeep", [(-w * 0.47, -h * 0.44, z + 0.016), (-0.68, -0.24, z + 0.016), (0.08, -0.32, z + 0.016), (0.95, -0.18, z + 0.016), (w * 0.47, -h * 0.44, z + 0.016)], (0, 0, 1), 0.10))
    # Graceful sweeping plum branch + coral blossoms + two cute stylized birds!
    out.append(S.line("woodDark", [(-1.35, -0.10), (-0.82, 0.08), (-0.28, 0.22), (0.25, 0.18)], 0.036, z + 0.020))
    out.append(S.line("woodDark", [(-0.82, 0.08), (-0.54, 0.34)], 0.024, z + 0.020))
    for bx, by, rr, sl in ((-1.02, 0.05, 0.068, "red"), (-0.70, 0.26, 0.058, "petalA"), (-0.46, 0.38, 0.062, "red"), (-0.12, 0.28, 0.054, "petalA"), (0.18, 0.22, 0.050, "gold")):
        out.append(S.dot(sl, (bx, by), rr, z + 0.024, 10, 0.02))
        out.append(S.dot("gold", (bx, by), rr * 0.34, z + 0.027, 8, 0.0))
    # Two stylized geometric birds on right hill / branch
    for ox, oy, sl in ((-0.28, 0.18, "water"), (0.92, 0.32, "trim")):
        out.append(S.blob(sl, (ox, oy, z + 0.026), (0.095, 0.052, 0.016), 12, 8, mix=0.04))
        out.append(S.line("gold", [(ox + 0.08, oy + 0.01), (ox + 0.13, oy + 0.02)], 0.016, z + 0.028))
    return out


def folding_screen_3(h=1.42, pw=0.44):
    """3-panel traditional Taiwanese wooden folding privacy screen (三折屏風 for 2F 包廂 corner!)."""
    out = []
    configs = [(-pw * 0.90, 0.08, -28), (0.0, 0.0, 8), (pw * 0.90, 0.08, 34)]
    for ox, oy, yaw in configs:
        panel = [
            *B2.wbox_b("woodDark", pw, 0.045, h, 0, 0, 0.0, 0.08),
            *B2.wbox_b("trim", pw - 0.08, 0.050, h - 0.24, 0, 0, 0.14, 0.08),
            *B2.wbox("wain", pw - 0.12, 0.054, 0.28, 0, 0, 0.32, 0.08),
            *B2.wbox("red", 0.14, 0.060, 0.14, 0, 0, 0.72, 0.04),
            *B2.wbox("gold", 0.08, 0.064, 0.08, 0, 0, 0.72, 0.02),
            *B2.wbox("gold", pw - 0.12, 0.056, 0.04, 0, 0, 0.88, 0.06),
            *B2.wbox("wood", pw - 0.12, 0.056, 0.04, 0, 0, 1.12, 0.06),
        ]
        out += move(panel, turn(math.radians(yaw)), (ox, oy, 0.0))
    return out


def exterior_1f_facade_under_2f(s, z_front=7.03, wall_slot="wall", dado_slot="wain", sign_cols=("red", "gold", "water"), aw_cols=("red", "trim", "gold", "trim"), stair_hole=None):
    """Continuous 1F exterior facade, sign tops & striped awnings beneath a 2F front edge
    so the 2F floor and stairs NEVER float over empty blue sky!
    """
    x0, y_top = s.xy(-2.2, z_front + 0.04)
    x1, y_bot = s.xy(18.2, z_front + 2.45)
    # Continuous street/roof deck below 1F facade edge (blocks ALL sky below front edge!)
    s.out.append(S.quad("road", [(x0, y_bot - 1.6, -1.62), (x1, y_bot - 1.6, -1.62), (x1, y_top + 0.6, -1.62), (x0, y_top + 0.6, -1.62)], (0, 0, 1), 0.10))
    # Continuous 1F facade ledge/roof eaves jutting forward beneath the 2F floor edge
    s.out += B2.wbox_b(wall_slot, x1 - x0, 0.56, 1.56, (x0 + x1) / 2, y_top - 0.28, -1.60, 0.12)
    s.out += B2.wbox_b(dado_slot, x1 - x0, 0.60, 0.54, (x0 + x1) / 2, y_top - 0.30, -1.60, 0.10)
    # Projecting sign top edges & colorful awnings across the whole width (skip stair opening if requested)
    spans = [(0.1, 10.6), (15.3, 16.0)] if stair_hole is None else stair_hole
    for idx, (xa, xb) in enumerate(spans):
        ax0, ay = s.xy(xa, z_front + 0.12)
        ax1, _ = s.xy(xb, z_front + 0.12)
        w = max(ax1 - ax0, 0.5)
        s.out += move(S.awning(w, 0.56, 0.18, max(5, int(w / 0.22)), aw_cols), np.eye(3), ((ax0 + ax1) / 2, ay - 0.08, -0.14))
        # Cute projecting signboards peeking along the 1F eaves
        for k, frac in enumerate((0.20, 0.54, 0.84)):
            if w < 1.2 and k > 0:
                continue
            sx = ax0 + w * frac
            col = sign_cols[(idx + k) % len(sign_cols)]
            s.out += B2.wbox_b(col, 0.92, 0.16, 0.30, sx, ay - 0.44, -0.58, 0.06)
            s.out += B2.wbox("trim", 0.78, 0.18, 0.18, sx, ay - 0.44, -0.52, 0.04)
    # Flanking neighbor awning roofs left & right so 2F sits snugly in a street block
    for sx_a in (-1.4, 17.2):
        px, py = s.xy(sx_a, z_front + 0.55)
        s.out += B2.wbox_b("brick", 1.85, 1.35, 0.14, px, py, -0.22, 0.10)
        s.out += B2.wbox_b("trimDeep", 1.85, 1.35, 1.38, px, py, -1.60, 0.12)


def stainless_exhaust_hood(w=1.88, d=0.58, h=0.40):
    """Unmistakable Taiwanese commercial brushed-steel exhaust hood (不鏽鋼抽油煙機)!
    Built in K.hang() coordinates: x = along wall, y = UP (+Z world), z = OUTWARD from wall!
    """
    duct_h = 0.44
    out = [
        # Upper rear stainless manifold + twin vertical exhaust ducts rising STRAIGHT UP to ceiling band!
        *B2.wbox_b("metal", w, 0.14, 0.22, 0, h - 0.02, 0.11, 0.06),
        *B2.wbox_b("metalDark", 0.28, duct_h, 0.22, -w * 0.26, h + duct_h / 2 + 0.02, 0.11, 0.08),
        *B2.wbox_b("metalDark", 0.28, duct_h, 0.22, w * 0.26, h + duct_h / 2 + 0.02, 0.11, 0.08),
        # Flanged collars where ducts meet the hood top
        *B2.wbox("metal", 0.34, 0.04, 0.26, -w * 0.26, h + 0.05, 0.12, 0.04),
        *B2.wbox("metal", 0.34, 0.04, 0.26, w * 0.26, h + 0.05, 0.12, 0.04),
        # Main sloped trapezoidal hood canopy (wide bottom y=0, tapering toward wall at top y=h!)
        S.quad("metal", [(-w / 2, 0.0, 0.02), (w / 2, 0.0, 0.02), (w / 2, 0.0, d), (-w / 2, 0.0, d)], (0, -1, 0), 0.05),
        S.quad("metalDark", [(-w / 2, h, 0.02), (w / 2, h, 0.02), (w / 2, 0.16, d), (-w / 2, 0.16, d)], (0, 0.72, 0.70), 0.07),
        S.quad("metal", [(-w / 2, 0.0, d), (w / 2, 0.0, d), (w / 2, 0.16, d), (-w / 2, 0.16, d)], (0, 0, 1), 0.03),
        S.quad("metalDark", [(-w / 2, 0.0, 0.02), (-w / 2, 0.0, d), (-w / 2, 0.16, d), (-w / 2, h, 0.02)], (-1, 0, 0), 0.10),
        S.quad("metalDark", [(w / 2, 0.0, d), (w / 2, 0.0, 0.02), (w / 2, h, 0.02), (w / 2, 0.16, d)], (1, 0, 0), 0.10),
        # Front stainless baffle lip, recessed dark filter box, 6 bright baffle slats & glowing warm LED strip!
        *B2.wbox("metal", w + 0.02, 0.045, 0.035, 0, 0.015, d + 0.005, 0.04),
        *B2.wbox("iron", w - 0.14, 0.028, d - 0.16, 0, -0.006, d * 0.46, 0.22),
        *[p for k in range(6) for p in B2.wbox("metal", 0.045, 0.020, d - 0.20, -w * 0.375 + k * w * 0.15, -0.016, d * 0.46, 0.06)],
        *B2.wbox("bulb", w - 0.24, 0.018, 0.055, 0, -0.012, d - 0.06, 0.0),
        # Front switch panel (red power + gold fan) & right-side stainless oil drip cup
        *B2.wbox("iron", 0.24, 0.062, 0.035, w * 0.32, 0.085, d + 0.018, 0.08),
        *B2.wbox("red", 0.042, 0.032, 0.022, w * 0.28, 0.085, d + 0.036, 0.02),
        *B2.wbox("gold", 0.042, 0.032, 0.022, w * 0.36, 0.085, d + 0.036, 0.02),
        *B2.wbox("metalDark", 0.15, 0.075, 0.065, w * 0.44, -0.045, 0.22, 0.08),
    ]
    return out


def chopstick_caddy():
    """Cute Taiwanese tableware chopstick/spoon holder caddy (筷筒 — wall ledge/corner prop, NOT food!)."""
    return [
        *B2.cyl_z("red", 0.082, 0.19, 18, 0, 0, 0, 0.06),
        *B2.cyl_z("trim", 0.072, 0.195, 16, 0, 0, 0.004, 0.04),
        *B2.cyl_z("slate", 0.066, 0.198, 14, 0, 0, 0.006, 0.10),
        *[post("woodPale", (ox, oz, 0.10), (ox * 1.6, oz * 1.6, 0.34), 0.008, 0.006, 6, k=2) for ox, oz in ((-0.02, 0.01), (0.01, 0.02), (0.025, -0.01), (-0.015, -0.025), (0.0, 0.0))],
    ]


def plastic_baskets(slot_a="water", slot_b="red"):
    """Empty nested slotted Taiwanese plastic utility baskets (塑膠菜籃 — clearly EMPTY, zero food inside!)."""
    out = []
    for i, sl in enumerate((slot_a, slot_b)):
        z = i * 0.15
        w, d, h = 0.42 - i * 0.02, 0.32 - i * 0.02, 0.16
        out += [
            *B2.wbox_b(sl, w, d, 0.024, 0, 0, z + 0.012, 0.08),
            *B2.wbox_b(sl, w, 0.022, h, 0, -d / 2 + 0.011, z + h / 2, 0.06),
            *B2.wbox_b(sl, w, 0.022, h, 0, d / 2 - 0.011, z + h / 2, 0.08),
            *B2.wbox_b(sl, 0.022, d, h, -w / 2 + 0.011, 0, z + h / 2, 0.06),
            *B2.wbox_b(sl, 0.022, d, h, w / 2 - 0.011, 0, z + h / 2, 0.06),
            # Slatted dark ventilation holes illusion along front face
            *[p for k in range(4) for p in B2.wbox("slate", 0.055, 0.028, 0.065, -0.12 + k * 0.08, -d / 2 + 0.010, z + 0.085, 0.18)],
            # Thick rolled rim collar
            *B2.wbox(sl, w + 0.03, d + 0.03, 0.022, 0, 0, z + h, 0.04),
        ]
    return out


def newspaper_rack_prop():
    """Standing metal magazine/newspaper rack with colorful folded graphic papers (zero text!)."""
    out = [
        *B2.wbox_b("iron", 0.46, 0.24, 0.032, 0, 0, 0.016, 0.12),
        post("iron", (-0.21, 0, 0.02), (-0.21, 0, 0.72), 0.014, 0.014, 8, k=2),
        post("iron", (0.21, 0, 0.02), (0.21, 0, 0.72), 0.014, 0.014, 8, k=2),
        post("iron", (-0.21, 0, 0.72), (0.21, 0, 0.72), 0.014, 0.014, 8, k=2),
    ]
    for k, (h_s, col) in enumerate(((0.18, "trim"), (0.38, "gold"), (0.54, "petalC"))):
        out += B2.wbox_b("iron", 0.40, 0.14, 0.022, 0, -0.02, h_s, 0.10)
        out += move(B2.wbox_b(col, 0.34, 0.032, 0.22, 0, 0.0, 0.11, 0.04), B2.rot_x(-14), (0, -0.02, h_s + 0.02))
        out += move(B2.wbox("red" if k == 1 else "water", 0.24, 0.036, 0.05, 0, 0.0, 0.16, 0.02), B2.rot_x(-14), (0, -0.02, h_s + 0.02))
    return out


def bright_cloud_noodle_grille(w, h, frame_slot="trim", accent="gold", motif="bowl"):
    out = []
    d, b = 0.032, 0.016
    for y in (-h / 2, h / 2):
        out.append(S.line(frame_slot, [(-w / 2, y), (w / 2, y)], b * 1.25, d))
    for x in (-w / 2, w / 2):
        out.append(S.line(frame_slot, [(x, -h / 2), (x, h / 2)], b * 1.25, d))
    n = max(int(round(w / 0.22)), 3)
    for i in range(1, n):
        x = -w / 2 + w * i / n
        out.append(S.line(frame_slot, [(x, -h / 2), (x, h / 2)], b * 0.72, d))
    if motif == "bowl":
        r = min(w, h) * 0.26
        pts_arc = [(math.cos(a) * r, math.sin(a) * r * 0.78 + 0.02) for a in np.linspace(math.pi, math.tau, 12)]
        out.append(S.line("red", pts_arc, b * 1.35, d + 0.006))
        out.append(S.line(accent, [(-r, 0.02), (r, 0.02)], b * 1.15, d + 0.006))
        out.append(S.line("trim", [(-r * 0.35, 0.07), (r * 0.55, r * 0.85)], b * 0.75, d + 0.008))
    else:
        r = min(w, h) * 0.18
        for ox, oy, rr in ((-r * 0.9, -0.02, r * 0.72), (0.0, 0.05, r * 0.92), (r * 0.9, -0.02, r * 0.72)):
            out.append(S.ring2(frame_slot, (ox, oy), rr, b * 0.95, d + 0.005, n=12))
        out.append(S.ring2(accent, (0.0, 0.05), r * 0.42, b * 0.9, d + 0.008, n=10))
    return out


def barred_bright(s, p, u, w, z0=0.68, z1=1.64, motif="bowl", frame_slot="trim", accent="gold"):
    h = Hole(u, w, z0, z1, 0.08, (2, 1), frame_slot)
    return h, hang(p, bright_cloud_noodle_grille(w - 0.04, z1 - z0 - 0.04, frame_slot, accent, motif), u, (z0 + z1) / 2)


def big_lantern_pendant(z_bot=1.34, r=0.20, slot="red", cap_slot="gold"):
    h = r * 1.48
    return [
        S.lathe(slot, [(r * 0.36, h), (r * 0.78, h * 0.88), (r * 1.0, h * 0.52), (r * 0.78, h * 0.14), (r * 0.36, 0.0)], 22, (0, 0, z_bot), mix=lambda v: 0.20 * smoothstep(z_bot + h * 0.5, z_bot, v[:, 2])),
        S.lathe("bulb", [(r * 1.015, h * 0.60), (r * 1.015, h * 0.44)], 22, (0, 0, z_bot), mix=0.0),
        S.lathe(cap_slot, [(0, h + 0.025), (r * 0.42, h + 0.022), (r * 0.42, h - 0.015)], 18, (0, 0, z_bot)),
        S.lathe(cap_slot, [(r * 0.42, 0.015), (r * 0.38, -0.020), (0, -0.024)], 18, (0, 0, z_bot)),
        post(cap_slot, (0, 0, z_bot - 0.02), (0, 0, z_bot - 0.14), 0.014, 0.022, 8, k=2),
        post("woodDark", (0, 0, z_bot + h), (0, 0, z_bot + h + 0.56), 0.008, 0.008, 8, k=2),
    ]


def wall_arrow_plaque(direction="up", slot="red"):
    s_dir = 1.0 if direction == "up" else -1.0
    return [
        *B2.wbox_b("trim", 0.34, 0.36, 0.032, 0, 0, 0.016, 0.04),
        *B2.wbox(slot, 0.28, 0.30, 0.016, 0, 0, 0.030, 0.04),
        *B2.wbox("bulb", 0.068, 0.14, 0.022, 0, -s_dir * 0.042, 0.038, 0.0),
        cap("bulb", [(-0.11, 0.0, 0.049), (0.11, 0.0, 0.049), (0.0, 0.125, 0.049)] if s_dir > 0 else [(0.11, 0.0, 0.049), (-0.11, 0.0, 0.049), (0.0, -0.125, 0.049)], (0, 0, 1), 0.0),
    ]


def dumbwaiter_new(s, x0, x1, z_wall, direction="up", full_height=True):
    a, b = s.xy(x0, z_wall), s.xy(x1, z_wall)
    cx, cy = (a[0] + b[0]) / 2.0, a[1]
    w, h, d = abs(b[0] - a[0]) - 0.08, (1.24 if full_height else 0.72), 0.22
    sill_z = 0.44 if full_height else 0.32
    accent = "red" if direction == "up" else "water"
    out = [
        *B2.wbox_b("wood", w + 0.18, d + 0.08, 0.08, cx, cy, 0.04, 0.08),
        *B2.wbox_b("wainDeep", 0.09, d + 0.07, h, cx - w / 2 - 0.03, cy, h / 2, 0.12),
        *B2.wbox_b("wainDeep", 0.09, d + 0.07, h, cx + w / 2 + 0.03, cy, h / 2, 0.12),
        *B2.wbox_b("wood", w + 0.22, d + 0.10, 0.10, cx, cy, h + 0.02, 0.08),
        *B2.wbox_b("slate", w - 0.04, 0.05, h - 0.06, cx, cy + 0.04, h / 2, 0.25),
        *B2.wbox_b("metal", w - 0.06, 0.03, (h - sill_z) * 0.38, cx, cy - 0.01, h - 0.03 - (h - sill_z) * 0.19, 0.08),
        *B2.wbox_b("metal", w + 0.06, d + 0.16, 0.045, cx, cy - 0.02, sill_z, 0.06),
        *B2.wbox_b("woodPale", w - 0.18, 0.18, 0.026, cx, cy + 0.01, sill_z + 0.030, 0.06),
        post("iron", (cx - 0.16, cy + 0.01, sill_z + 0.04), (cx - 0.16, cy + 0.01, h - 0.04), 0.010, 0.010, 8, k=2),
        post("iron", (cx + 0.16, cy + 0.01, sill_z + 0.04), (cx + 0.16, cy + 0.01, h - 0.04), 0.010, 0.010, 8, k=2),
    ]
    out += move(wall_arrow_plaque(direction, accent), B2.rot_x(90), (cx, cy - d / 2 - 0.06, h + 0.20))
    out.append(S.blob("gold", (cx - w / 2 - 0.02, cy - 0.04, sill_z + 0.06), (0.038, 0.038, 0.030), 12, 8, low=-0.4, mix=0.02))
    s.solid += out


# ------------------------------------------------------------------ 1-5 Hero: 1.3x Mosaic Noodle Bowl Mural!
def noodle_bowl_mosaic_mural(w=4.22, h=1.52):
    """flat-on-wall HERO for 1-5 (1.3x enlarged!): giant colorful mosaic noodle-bowl mural!"""
    out = [
        *B2.wbox_b("gold", w + 0.12, h + 0.12, 0.024, 0, 0, 0.012, 0.06),
        *B2.wbox_b("trim", w, h, 0.028, 0, 0, 0.016, 0.04),
    ]
    nx, ny = 18, 7
    tw, th = (w - 0.16) / nx, (h - 0.16) / ny
    for j in range(ny):
        for i in range(nx):
            mx = -w / 2 + 0.08 + (i + 0.5) * tw
            my = -h / 2 + 0.08 + (j + 0.5) * th
            sl = "wainB" if (i + j) % 2 == 0 else "trim"
            if j == 0 or j == ny - 1 or i == 0 or i == nx - 1:
                sl = "red" if (i + j) % 2 == 0 else "gold"
            out += B2.wbox(sl, tw - 0.010, th - 0.010, 0.008, mx, my, 0.031, 0.05)
    z = 0.038
    rb = 0.72
    pts_b = [(math.cos(a) * rb, math.sin(a) * rb * 0.65 - 0.04) for a in np.linspace(math.pi, math.tau, 22)]
    out.append(cap("water", [(x, y, z + 0.004) for x, y in pts_b], (0, 0, 1), 0.05))
    out.append(S.line("red", pts_b, 0.046, z + 0.008))
    out += B2.wbox("trim", rb * 2.04, 0.062, 0.016, 0, -0.04, z + 0.010, 0.02)
    out += B2.wbox("waterDeep", rb * 0.85, 0.088, 0.014, 0, -rb * 0.67, z + 0.008, 0.06)
    wave = [(x, -0.26 + 0.040 * math.sin(x * 12.0)) for x in np.linspace(-rb * 0.72, rb * 0.72, 18)]
    out.append(S.line("red", wave, 0.030, z + 0.012))
    pts_br = [(math.cos(a) * rb * 0.90, math.sin(a) * 0.17 + 0.05) for a in np.linspace(0, math.tau, 26)]
    out.append(cap("gold", [(x, y, z + 0.006) for x, y in pts_br], (0, 0, 1), 0.02))
    for ox in (-0.30, 0.0, 0.30):
        n_pts = [(ox + 0.065 * math.sin(t * 7.0), 0.07 + t * 0.38) for t in np.linspace(0, 1, 10)]
        out.append(S.line("petalB", n_pts, 0.034, z + 0.012))
    out.append(S.line("woodDark", [(-0.10, 0.12), (1.14, 0.56)], 0.034, z + 0.018))
    out.append(S.line("woodDark", [(0.05, 0.04), (1.22, 0.45)], 0.034, z + 0.018))
    out.append(S.dot("trim", (-0.36, 0.12), 0.145, z + 0.015, 16, 0.02))
    out.append(S.dot("red", (-0.36, 0.12), 0.085, z + 0.018, 14, 0.02))
    for sx, sy in ((-0.10, 0.10), (0.18, 0.15), (0.40, 0.08)):
        out.append(S.dot("leaf", (sx, sy), 0.046, z + 0.016, 10, 0.02))
    for sx_c, sy_c in ((-1.22, 0.10), (1.38, 0.12)):
        out.append(S.ring2("trim", (sx_c, sy_c), 0.14, 0.032, z + 0.012, n=12))
        out.append(S.ring2("gold", (sx_c + (0.10 if sx_c < 0 else -0.10), sy_c + 0.18), 0.09, 0.026, z + 0.012, n=10))
    return out


# ------------------------------------------------------------------ 1-5 UNIFIED WOOD Split Stairs!
def stairs_1f_up(s, x0=11.06, x1=14.94, z_front=7.78, z_back=5.55, n=10, h_top=1.56):
    """1F BACK WALL STAIRCASE: unified warm honey/walnut wood (NO rainbow stripes!), climbing UP & BACK."""
    ax_L, ay_F = s.xy(x0, z_front)
    ax_R, ay_B = s.xy(x1, z_back)
    dy = (ay_B - ay_F) / n
    s.solid.append(S.quad("wainB", [(ax_L - 0.02, ay_F, 0.0), (ax_L - 0.02, ay_B, 0.0), (ax_L - 0.02, ay_B, 2.30), (ax_L - 0.02, ay_F, 2.30)], (1, 0, 0), 0.10))
    s.solid.append(S.quad("wainB", [(ax_R + 0.02, ay_B, 0.0), (ax_R + 0.02, ay_F, 0.0), (ax_R + 0.02, ay_F, 2.30), (ax_R + 0.02, ay_B, 2.30)], (-1, 0, 0), 0.10))
    s.solid.append(S.quad("bulb", [(ax_L - 0.02, ay_B, h_top - 0.05), (ax_R + 0.02, ay_B, h_top - 0.05), (ax_R + 0.02, ay_B, 2.30), (ax_L - 0.02, ay_B, 2.30)], (0, -1, 0), 0.0))
    s.solid.append(S.quad("woodDark", [(ax_L - 0.02, ay_F, 2.28), (ax_R + 0.02, ay_F, 2.28), (ax_R + 0.02, ay_B, 2.28), (ax_L - 0.02, ay_B, 2.28)], (0, 0, -1), 0.15))
    for i in range(n):
        ty0, ty1 = ay_F + i * dy, ay_F + (i + 1) * dy
        h, h_prev = h_top * (i + 1) / n, h_top * i / n
        # Unified wood treads & risers (subtle light/dark natural wood grain alternation!)
        s.solid.append(S.quad("woodPale", [(ax_L, ty0, h), (ax_R, ty0, h), (ax_R, ty1, h), (ax_L, ty1, h)], (0, 0, 1), 0.05 + 0.07 * (i % 2)))
        s.solid.append(S.quad("wood", [(ax_L, ty0, h_prev), (ax_R, ty0, h_prev), (ax_R, ty0, h), (ax_L, ty0, h)], (0, -1, 0), 0.18))
        # Subtle dark walnut anti-slip nosing strip
        s.solid.append(S.quad("woodDark", [(ax_L, ty0 - 0.008, h - 0.022), (ax_R, ty0 - 0.008, h - 0.022), (ax_R, ty0 - 0.008, h + 0.004), (ax_L, ty0 - 0.008, h + 0.004)], (0, -1, 0), 0.12))
    s.solid.append(S.quad("bulb", [(ax_L, ay_B - 0.16, h_top + 0.004), (ax_R, ay_B - 0.16, h_top + 0.004), (ax_R, ay_B + 0.30, h_top + 0.004), (ax_L, ay_B + 0.30, h_top + 0.004)], (0, 0, 1), 0.0))
    for x_r in (ax_L + 0.045, ax_R - 0.045):
        s.solid.append(post("woodDark", (x_r, ay_F - 0.02, 0.56), (x_r, ay_B, h_top + 0.50), 0.030, 0.030, 12, k=2, mix=0.06))
        for i in range(n):
            by, bh = ay_F + (i + 0.5) * dy, h_top * (i + 1) / n
            s.solid.append(post("wood", (x_r, by, bh), (x_r, by, bh + 0.44), 0.016, 0.016, 8, k=2, mix=0.08))
        s.solid += move(slab("woodDark", rect(0.095, 0.095, 0.015, 1), 0.0, 0.62, 0.012), t=(x_r, ay_F - 0.03, 0.0))
        s.solid.append(S.blob("gold", (x_r, ay_F - 0.03, 0.665), (0.046, 0.046, 0.042), 12, 8, low=-0.6, mix=0.04))
    s.solid += move(wall_arrow_plaque("up", "red"), B2.rot_x(90), (ax_L - 0.24, ay_F + 0.58, 1.48))


def stairs_2f_down(s, x0=11.02, x1=14.98, z_back=6.88, z_front=8.52, n=9, h_drop=-1.14):
    """2F FRONT STAIRWELL (unified warm wood!): descends into an ENCLOSED indoor stairwell box
    showing 1F's muted mint terrazzo floor & warm light — ZERO sky visible anywhere!
    """
    ax_L, ay_B = s.xy(x0, z_back)
    ax_R, ay_F = s.xy(x1, z_front)
    dy = (ay_B - ay_F) / n
    y_end = ay_F - 0.72
    # Solid enclosed indoor stairwell floor (1F muted mint terrazzo landing clearly visible!)
    s.solid.append(S.quad("tile", [(ax_L - 0.06, y_end, h_drop), (ax_R + 0.06, y_end, h_drop), (ax_R + 0.06, ay_B + 0.06, h_drop), (ax_L - 0.06, ay_B + 0.06, h_drop)], (0, 0, 1), 0.02))
    # Subtle warm mint-tinted terrazzo strip & warm light pool on 1F landing
    s.solid.append(S.quad("wainB", [(ax_L + 0.12, y_end + 0.14, h_drop + 0.005), (ax_R - 0.12, y_end + 0.14, h_drop + 0.005), (ax_R - 0.12, ay_F + 0.06, h_drop + 0.005), (ax_L + 0.12, ay_F + 0.06, h_drop + 0.005)], (0, 0, 1), 0.08))
    s.solid.append(S.quad("bulb", [(ax_L + 0.34, y_end + 0.24, h_drop + 0.009), (ax_R - 0.34, y_end + 0.24, h_drop + 0.009), (ax_R - 0.34, y_end + 0.62, h_drop + 0.009), (ax_L + 0.34, y_end + 0.62, h_drop + 0.009)], (0, 0, 1), 0.0))
    # Tall solid stairwell shaft enclosure walls plunging straight down to 1F floor (blocks ALL blue sky!)
    s.solid.append(S.quad("wain", [(ax_L, y_end, h_drop), (ax_L, ay_B, h_drop), (ax_L, ay_B, 0.0), (ax_L, y_end, 0.0)], (1, 0, 0), 0.12))
    s.solid.append(S.quad("wain", [(ax_R, ay_B, h_drop), (ax_R, y_end, h_drop), (ax_R, y_end, 0.0), (ax_R, ay_B, 0.0)], (-1, 0, 0), 0.12))
    # Front end enclosed low parapet wall of stairwell (h_drop .. 0.14) — low enough to clearly see 1F landing!
    s.solid.append(S.quad("wall", [(ax_L, y_end, h_drop), (ax_R, y_end, h_drop), (ax_R, y_end, 0.02), (ax_L, y_end, 0.02)], (0, 1, 0), 0.14))
    s.solid.append(S.quad("cap", [(ax_L - 0.10, y_end, 0.02), (ax_R + 0.10, y_end, 0.02), (ax_R + 0.10, y_end, 0.14), (ax_L - 0.10, y_end, 0.14)], (0, 1, 0), 0.10))
    s.solid.append(S.quad("cap", [(ax_L - 0.10, y_end - 0.12, 0.14), (ax_R + 0.10, y_end - 0.12, 0.14), (ax_R + 0.10, y_end, 0.14), (ax_L - 0.10, y_end, 0.14)], (0, 0, 1), 0.08))
    # Outer skirt faces of stairwell box so no hollow backface ever shows from camera!
    s.solid.append(S.quad("wallDeep", [(ax_R + 0.06, y_end - 0.12, h_drop), (ax_L - 0.06, y_end - 0.12, h_drop), (ax_L - 0.06, y_end - 0.12, 0.14), (ax_R + 0.06, y_end - 0.12, 0.14)], (0, -1, 0), 0.15))
    s.solid.append(S.quad("wallDeep", [(ax_L - 0.06, y_end - 0.12, h_drop), (ax_L - 0.06, ay_B, h_drop), (ax_L - 0.06, ay_B, 0.0), (ax_L - 0.06, y_end - 0.12, 0.14)], (-1, 0, 0), 0.15))
    s.solid.append(S.quad("wallDeep", [(ax_R + 0.06, ay_B, h_drop), (ax_R + 0.06, y_end - 0.12, h_drop), (ax_R + 0.06, y_end - 0.12, 0.14), (ax_R + 0.06, ay_B, 0.0)], (1, 0, 0), 0.15))

    # Open top threshold & subtle downward floor chevron arrow
    s.solid += B2.wbox_b("woodDark", ax_R - ax_L + 0.08, 0.14, 0.025, (ax_L + ax_R) / 2, ay_B + 0.05, 0.012, 0.06)
    cx_m = (ax_L + ax_R) / 2
    s.solid.append(S.quad("red", [(cx_m - 0.34, ay_B + 0.14, 0.006), (cx_m + 0.34, ay_B + 0.14, 0.006), (cx_m + 0.34, ay_B + 0.42, 0.006), (cx_m - 0.34, ay_B + 0.42, 0.006)], (0, 0, 1), 0.0))
    s.solid.append(cap("bulb", [(cx_m + 0.16, ay_B + 0.34, 0.012), (cx_m - 0.16, ay_B + 0.34, 0.012), (cx_m, ay_B + 0.18, 0.012)], (0, 0, 1), 0.0))

    # Unified warm wood descending treads (NO colored stripes!)
    for i in range(n):
        ty_hi, ty_lo = ay_B - i * dy, ay_B - (i + 1) * dy
        h, h_prev = h_drop * (i + 1) / n, h_drop * i / n
        s.solid.append(S.quad("woodPale", [(ax_L, ty_lo, h), (ax_R, ty_lo, h), (ax_R, ty_hi, h), (ax_L, ty_hi, h)], (0, 0, 1), 0.06 + 0.07 * (i % 2)))
        s.solid.append(S.quad("wood", [(ax_L, ty_hi, h), (ax_R, ty_hi, h), (ax_R, ty_hi, h_prev), (ax_L, ty_hi, h_prev)], (0, -1, 0), 0.18))
        s.solid.append(S.quad("woodDark", [(ax_L, ty_lo, h + 0.004), (ax_R, ty_lo, h + 0.004), (ax_R, ty_lo + 0.028, h + 0.004), (ax_L, ty_lo + 0.028, h + 0.004)], (0, 0, 1), 0.10))

    # Left & right unified wood railings framing the opening (north side OPEN!)
    for x_r in (ax_L - 0.02, ax_R + 0.02):
        s.solid.append(post("woodDark", (x_r, ay_B, 0.44), (x_r, y_end, 0.44), 0.026, 0.026, 10, k=2, mix=0.06))
        s.solid.append(post("woodDark", (x_r, ay_B, 0.38), (x_r, ay_F, h_drop + 0.54), 0.022, 0.022, 10, k=2, mix=0.08))
        for j in range(6):
            by = ay_B - j * (ay_B - y_end) / 5.0
            s.solid.append(post("wood", (x_r, by, 0.0), (x_r, by, 0.44), 0.015, 0.015, 8, k=2, mix=0.06))
        for py_n in (ay_B, y_end):
            s.solid += move(slab("woodDark", rect(0.088, 0.088, 0.014, 1), 0.0, 0.50, 0.012), t=(x_r, py_n, 0.0))
            s.solid.append(S.blob("gold", (x_r, py_n, 0.545), (0.044, 0.044, 0.040), 12, 8, low=-0.6, mix=0.04))


# ------------------------------------------------------------------ 1-5 Exteriors
def exterior_1f_alley_15(s):
    z = -0.009
    out = lambda parts, x, zz, h=z, yaw=0: s.put(parts, x, zz, h, yaw, "out")
    s.out.append(ground(s, "road", [(-9, 1), (25, 1), (25, 23), (-9, 23)], z - 0.004, mix=0.08))
    s.out += slabs(s, [(-1.3, 16.6), (-1.3, 6.2)], 0.90, z + 0.002, 0.60, slots=("pave", "trimDeep"), seed=11, off=-0.90)
    s.out += slabs(s, [(17.3, 6.2), (17.3, 16.6)], 0.90, z + 0.002, 0.60, slots=("pave", "trimDeep"), seed=12, off=-0.90)
    s.out += slabs(s, [(-4.0, 16.4), (20.0, 16.4)], 1.0, z + 0.002, 0.62, slots=("pave", "trimDeep"), seed=13)
    for i, (zz, w, h, c, r) in enumerate(((8.4, 2.5, 1.08, "wainB", "brick"), (11.6, 2.6, 1.18, "trimDeep", "water"), (14.8, 2.2, 1.02, "brick", "gold"))):
        out(S.shed(w, 1.65, h, c, r, seed=i + 1), -3.2, zz, z, 90)
        out(S.shed(w, 1.65, 1.14 + (i % 2) * 0.14, ("trimDeep", "wainB", "brick")[i], ("water", "brick", "gold")[i], seed=i + 6), 19.2, zz, z, -90)
    for x, zz, yaw, L, sd in ((-0.58, 10.6, 90, 1.5, 1), (16.58, 10.4, -90, 1.5, 2), (7.6, 15.65, 0, 1.1, 3), (15.1, 15.65, 0, 0.85, 4)):
        out(S.pot_row(L, sd), x, zz, z, yaw)
    out(S.moped("water"), -1.12, 14.5, z, 82)
    out(S.bicycle("red"), 16.85, 13.8, z, 98)
    out(S.street_lamp(1.52), 16.3, 15.8, z, 0)
    out(S.easel_2(0.46, 0.30, "bowl"), 12.15, 15.65, z, -12)
    out(S.drink_crates(2, ("water", "gold")), 6.2, 15.65, z, 6)
    out(S.stool_stack(4, "red"), -0.58, 8.2)


def exterior_2f_sky_rooftops_15(s):
    s.out.append(ground(s, "glass", [(-14, -10), (30, -10), (30, 16), (-14, 16)], -2.4, mix=0.14))
    sx0, sy0 = s.xy(-12, -3.8)
    sx1, _ = s.xy(28, -3.8)
    s.out.append(S.quad("glass", [(sx0, sy0, -2.4), (sx1, sy0, -2.4), (sx1, sy0, 4.2), (sx0, sy0, 4.2)], (0, -1, 0), 0.16))
    for cx_c, cz_c, ch_c, sc_c in ((2.0, -2.4, 0.4, 1.0), (8.2, -2.7, 0.7, 1.25), (14.4, -2.2, 0.5, 1.05), (-2.6, 2.2, 0.2, 0.9), (18.6, 2.6, 0.3, 0.95)):
        px, py = s.xy(cx_c, cz_c)
        for ox, oy, oz, rr in ((-0.35, 0.0, -0.05, 0.34), (0.0, 0.04, 0.12, 0.44), (0.38, -0.02, -0.04, 0.32)):
            s.out.append(S.blob("foam", (px + ox * sc_c, py + oy * sc_c, ch_c + oz * sc_c), (rr * sc_c, rr * 0.65 * sc_c, rr * 0.58 * sc_c), 12, 8, low=-0.4, mix=0.05))
    for cx_r, cz_r, w_r, d_r, c_roof, yaw in (
        (-3.2, 1.8, 3.0, 2.2, "brick", 90), (-3.2, 5.4, 2.8, 2.2, "water", 90),
        (19.2, 1.8, 3.0, 2.2, "brickB", -90), (19.2, 5.4, 2.8, 2.2, "gold", -90),
        (3.0, -2.9, 3.4, 1.8, "brick", 0), (9.0, -3.1, 3.6, 1.8, "water", 0), (14.5, -2.9, 3.2, 1.8, "brickB", 0),
    ):
        px, py = s.xy(cx_r, cz_r)
        roof = [
            *B2.wbox_b("trimDeep", w_r, d_r, 0.85, 0, 0, -0.95, 0.08),
            *move(B2.wbox_b(c_roof, w_r + 0.16, d_r * 0.62, 0.10, 0, -d_r * 0.25, -0.36, 0.08), B2.rot_x(20), (0, 0, 0)),
            *move(B2.wbox_b(c_roof, w_r + 0.16, d_r * 0.62, 0.10, 0, d_r * 0.25, -0.36, 0.08), B2.rot_x(-20), (0, 0, 0)),
            *B2.wbox_b("capDeep", w_r + 0.20, 0.16, 0.14, 0, 0, -0.18, 0.10),
        ]
        s.out += move(roof, turn(math.radians(yaw)), (px, py, 0.0))
    for sx_s, sz_s, col_s, acc_s in ((-2.05, 3.6, "red", "gold"), (-2.0, 6.2, "water", "trim"), (18.05, 3.5, "gold", "red"), (18.0, 6.1, "red", "trim"), (6.1, -1.9, "water", "gold")):
        px, py = s.xy(sx_s, sz_s)
        s.out += B2.wbox_b(col_s, 0.18, 0.48, 0.96, px, py, 0.12, 0.06)
        s.out += B2.wbox(acc_s, 0.22, 0.34, 0.24, px, py, 0.32, 0.04)
    f = lambda x, zz, h: np.array([*s.xy(x, zz), h])
    for a, b, sag in (((-2.2, -1.35, 1.50), (18.2, -1.35, 1.44), 0.24), ((-2.2, -2.05, 1.66), (18.2, -2.05, 1.60), 0.26), ((-2.2, 1.2, 1.54), (-2.2, 6.4, 1.46), 0.16), ((18.2, 1.2, 1.54), (18.2, 6.4, 1.46), 0.16)):
        pa, pb = f(*a), f(*b)
        pts = [pa * (1 - t) + pb * t - np.array([0, 0, sag * 4 * t * (1 - t)]) for t in np.linspace(0, 1, 14)]
        s.out.append(rope("iron", np.array(pts), np.repeat(V(0, 0, 1)[None], len(pts), 0), 0.011, 6, False))


# ------------------------------------------------------------------ 1-5_a (1F, rows 7..15 — FRONT WALL OUTSIDE r14!)
def shop_1_5_a():
    """1-5 1F (z=6.97 .. 15.03): muted sage-mint kitchen & dining, 1.3x noodle mural,
    brushed-steel exhaust hood, detailed kitchen counter drawers/doors/edge trim,
    unified wood UP stairs, front wall wrapped cleanly OUTSIDE r14 counters!
    """
    pts = [
        (-0.03, 6.97, 0),    # 0: back wall r7
        (16.03, 6.97, 0),    # 1: right wall
        (16.03, 15.03, 0),   # 2: front low wall OUTSIDE r14!
        (-0.03, 15.03, 0),   # 3: left wall
    ]
    s = Zone("1-5_a", ALLEY, MAP_15, (0, 7, 16, 8), pts, True, PAL_15_1F)
    s.name, s.hall = "一樓廚房與客席", HALL_15_1F
    g = s.g
    wall_2mat = dict(low=("board", 0.56), rail="trim", base="trim")

    # Back wall r7: VV dumbwaiter + 1.3x noodle-bowl mural (unobstructed!) + unified wood UP stairs!
    p_b = g(0)
    h_dw = Hole(s.u(p_b, 2.0, 6.97), 2.0 * T - 0.14, 0.04, 1.24, 0.0, glass=False)
    h_st = Hole(s.u(p_b, 13.0, 6.97), 4.0 * T - 0.12, -0.012, 1.96, 0.12, glass=False)
    s.wall(p_b, holes=[h_dw, h_st], **wall_2mat)
    s.solid += hang(p_b, S.gateway(h_st, "woodDark"), h_st.u)
    dumbwaiter_new(s, 1.02, 2.98, 7.03, direction="up", full_height=True)
    # 1.3x HERO noodle bowl mural centered at x=6.6 (spans ~x=3.8..9.4)!
    s.solid += hang(p_b, noodle_bowl_mosaic_mural(4.22, 1.48), s.u(p_b, 6.6, 6.97), 1.26, d=0.025)
    # Lanterns strictly CLEAR of mural (left of mural 3.3, right of mural 10.0, far right 15.4)!
    for xl, zl in ((3.25, 7.45), (10.05, 7.45), (15.35, 7.45)):
        s.put(big_lantern_pendant(1.36, 0.18, "red" if xl != 10.05 else "gold"), xl, zl, 0.0)
    # Left back cluster: herb shelf + red diamond
    s.solid += hang(p_b, S.red_diamond(0.16), s.u(p_b, 0.52, 6.97), 1.40, d=0.022)
    s.solid += hang(p_b, S.shelf(0.60, [(-0.18, S.jar(0.04, 0.09, fill="red")), (0.0, S.jar(0.04, 0.08, fill="gold")), (0.18, S.bowls(4, 0.05, "water"))]), s.u(p_b, 0.55, 6.97), 0.90)
    s.solid += hang(p_b, S.menu_strips(4, 4, 0.42), s.u(p_b, 15.45, 6.97), 1.18, d=0.022)

    # Right wall: bright cloud window + menu strips + clock + art + calendar + fan!
    p_r = g(1)
    hr, grr = barred_bright(s, p_r, s.u(p_r, 16.03, 11.2), 1.28, motif="cloud", frame_slot="trim", accent="gold")
    s.wall(p_r, holes=[hr], **wall_2mat)
    s.solid += grr
    s.solid += hang(p_r, S.menu_strips(6, 2, 0.44), s.u(p_r, 16.03, 8.75), 1.24, d=0.022)
    s.solid += hang(p_r, S.clock(0.16), s.u(p_r, 16.03, 12.8), 1.42, d=0.022)
    s.solid += hang(p_r, S.picture(0.32, 0.26, 1), s.u(p_r, 16.03, 13.5), 1.06, d=0.022)
    s.solid += hang(p_r, S.calendar(0.24, 0.34), s.u(p_r, 16.03, 14.3), 1.14, d=0.022)
    s.put(big_lantern_pendant(1.36, 0.15, "red"), 15.5, 11.8, 0.0)

    # Left wall: bowl window + REAL BRUSHED-STEEL EXHAUST HOOD + hanging noodles + utensil rail + vintage fan!
    p_l = g(3)
    hl, grl = barred_bright(s, p_l, s.u(p_l, -0.03, 9.8), 1.22, motif="bowl", frame_slot="trim", accent="gold")
    s.wall(p_l, holes=[hl], **wall_2mat)
    s.solid += grl
    s.solid += hang(p_l, stainless_exhaust_hood(1.88, 0.58, 0.40), s.u(p_l, -0.03, 12.25), 1.12)
    s.solid += hang(p_l, S.noodles_hung(1.06), s.u(p_l, -0.03, 8.4), 1.28, d=0.022)
    s.solid += hang(p_l, S.rail(0.76, [(-0.26, S.tool("ladle")), (0.0, S.tool("turner", 0.24)), (0.26, S.tool("whisk", 0.24))]), s.u(p_l, -0.03, 10.75), 1.14, d=0.022)
    s.solid += hang(p_l, S.wall_fan(0.17), s.u(p_l, -0.03, 14.35), 1.24, d=0.022)

    # Front wall OUTSIDE r14 (z = 15.03): low brick/mint wall + welcoming entrance mat & coral awning!
    p_f = g(2)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="cap")
    s.clad([p_f], 0.0, LOW - 0.01, "tile", seed=15, slot="mortar")
    ex, ey = s.xy(13.5, 14.55)
    s.solid += B2.wbox_b("red", 0.96, 0.56, 0.018, ex, ey, 0.009, 0.04)
    s.solid += B2.wbox("trim", 0.80, 0.40, 0.022, ex, ey, 0.010, 0.02)
    s.solid += hang(p_f, S.awning(1.24, 0.34, 0.14, 9, ("red", "trim", "gold", "trim")), s.u(p_f, 13.5, 15.03), 0.38, -0.22)

    s.band([p_b, p_r, p_l], 1.88, "woodDark")
    q_end = 0.080 / T
    ends(s, ((-0.03 - q_end, 15.03 + q_end), (16.03 + q_end, 15.03 + q_end)))

    # --- Connected rounded stainless-topped counters WITH explicit drawers, doors & edge trim! ---
    B2.curved_counter_with_rim(s, [(3, 8, 0.10), (6, 8, 0.10), (6, 9, 0.10), (3, 9, 0.10)], body="cab", top="top", rim="metalDark")
    B2.mount_doors(s, [(3.5, 9 - 0.034 / T, 0, "drawers", 0.56), (4.5, 9 - 0.034 / T, 0, "double", 0.56), (5.5, 9 - 0.034 / T, 0, "single", 0.56)], panel="cabDoor", frame="cab", accent="wood", metal="knob")
    B2.curved_counter_with_rim(s, [(7, 8, 0.08), (8, 8, 0.08), (8, 9, 0.08), (7, 9, 0.08)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(7, 10, 0.08), (8, 10, 0.08), (8, 12, 0.08), (7, 12, 0.08)], body="cab", top="top", rim="metalDark")
    B2.mount_doors(s, [(8 - 0.034 / T, 10.5, 90, "drawers", 0.54), (8 - 0.034 / T, 11.5, 90, "single", 0.54)], panel="cabDoor", frame="cab", accent="wood", metal="knob")
    B2.curved_counter_with_rim(s, [(7, 13, 0.08), (8, 13, 0.08), (8, 14, 0.08), (7, 14, 0.08)], body="cab", top="top", rim="metalDark")
    for yy in (10, 12):
        B2.curved_counter_with_rim(s, [(3, yy, 0.10), (5, yy, 0.10), (5, yy + 1, 0.10), (3, yy + 1, 0.10)], body="cab", top="top", rim="metalDark")
        B2.mount_doors(s, [(3.5, yy + 1 - 0.034 / T, 0, "drawers", 0.56), (4.5, yy + 1 - 0.034 / T, 0, "double", 0.56)], panel="cabDoor", frame="cab", accent="wood", metal="knob")
    # Left kitchen wall run (0..1, 9..14) — T(0,8) left clear for trash bin!
    B2.curved_counter_with_rim(s, [(-0.02, 9, 0), (1, 9, 0.08), (1, 14, 0.08), (-0.02, 14, 0)], body="cab", top="top", rim="metalDark")
    B2.mount_doors(s, [(1 - 0.034 / T, z + 0.5, 90, "drawers" if z % 2 == 0 else "double", 0.56) for z in range(9, 14)], panel="cabDoor", frame="cab", accent="wood", metal="knob")
    # Front counter run INSIDE z=15.03 wall: 1C2S3(1..6, 14..15) and L(10..11, 14..15)!
    B2.curved_counter_with_rim(s, [(1, 14, 0.08), (6, 14, 0.08), (6, 15.02, 0), (1, 15.02, 0)], body="cab", top="top", rim="metalDark")
    B2.mount_doors(s, [(x + 0.5, 14 + 0.034 / T, 180, "double" if x % 2 == 0 else "drawers", 0.56) for x in range(1, 6)], panel="cabDoor", frame="cab", accent="wood", metal="knob")
    B2.curved_counter_with_rim(s, [(10, 14, 0.08), (11, 14, 0.08), (11, 15.02, 0), (10, 15.02, 0)], body="cab", top="top", rim="metalDark")

    # --- Taiwanese small-shop wall-edge props (zero food resemblance, zero walkway block!) ---
    s.step([(15.0, 9.0, 0), (16.02, 9.0, 0), (16.02, 10.0, 0), (15.0, 10.0, 0)], 0.06, "woodDark", "wood", 0.08)
    s.put(S.steamers(4, 0.175), 0.48, 14.48, 0.0)                      # #(0,14) steamers!
    s.put(plastic_baskets("water", "red"), 15.48, 14.48, 0.0, 14)     # #(15,14) empty plastic baskets!
    s.put(S.stool_stack(5, "red", 0.25), 14.88, 14.55, 0.0, -12)      # red plastic stools!
    s.put(S.umbrella_stand(), 15.48, 13.78, 0.0)
    s.put(S.pot_plant("leafy", 1.10, 3), 15.52, 8.35, 0.0)            # #(15,8) plant + chopstick caddy!
    s.put([*B2.wbox_b("wain", 0.52, 0.36, 0.40, 0, 0, 0.20, 0.08), *move(chopstick_caddy(), np.eye(3), (0.0, 0.0, 0.40))], 15.52, 8.68, 0.0)

    stairs_1f_up(s, 11.06, 14.94, 7.72, 5.50, n=10, h_top=1.54)

    draw_terrazzo_floor(s, 0.0, 7.0, 8.0, 15.0, base_slot="tile", chips=("wain", "gold", "red", "metalDark"), n_chips=360, seed=151)
    # Doubled 1.0-cell softer faded terracotta diamond tiles (matches 2F calm scale!)
    large_soft_flower_tiles(s, 8, 7, 16, 15, z=0.0005, slots=("pave", "paveB", "line"))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0.0, 7.0), (16.0, 7.0), (16.0, 15.0), (0.0, 15.0))]), -0.0075))

    exterior_1f_alley_15(s)
    s.floor = []
    return s


# ------------------------------------------------------------------ 1-5_b (2F, rows 0..7 — DISTINCT Private Room 包廂!)
def shop_1_5_b():
    """1-5 2F 包廂: warm milk-tea plaster + walnut wood dado + wood lattice privacy screens +
    ENLARGED faded floral tiles + unified wood stairwell descending into ENCLOSED indoor box!
    """
    pts = [(-0.03, -0.03, 0), (16.03, -0.03, 0), (16.03, 7.03, 0), (-0.03, 7.03, 0)]
    s = Zone("1-5_b", ALLEY, MAP_15, (0, 0, 16, 8), pts, True, PAL_15_2F)
    s.name, s.hall = "二樓包廂", HALL_15_2F
    g = s.g
    wall_2mat = dict(low=("board", 0.58), rail="wood", base="woodDark")

    # Back wall: TWO side windows + LARGE center mountain & bird mural (2F 包廂 hero!)
    p_b = g(0)
    hw1, gr1 = barred_bright(s, p_b, s.u(p_b, 2.55, -0.03), 1.48, z0=0.58, z1=1.68, motif="cloud", frame_slot="trim", accent="gold")
    hw3, gr3 = barred_bright(s, p_b, s.u(p_b, 13.35, -0.03), 1.48, z0=0.58, z1=1.68, motif="cloud", frame_slot="trim", accent="gold")
    s.wall(p_b, holes=[hw1, hw3], **wall_2mat)
    s.solid += gr1 + gr3
    # Center BIG mountain & plum-blossom bird mural!
    s.solid += hang(p_b, mountain_bird_mural(3.26, 1.22), s.u(p_b, 7.95, -0.03), 1.20, d=0.024)
    s.solid += hang(p_b, S.menu_strips(5, 3, 0.42), s.u(p_b, 0.85, -0.03), 1.24, d=0.022)
    s.solid += hang(p_b, S.clock(0.16), s.u(p_b, 4.75, -0.03), 1.44, d=0.022)
    s.solid += hang(p_b, S.picture(0.32, 0.26, 2), s.u(p_b, 4.75, -0.03), 1.04, d=0.022)
    s.solid += hang(p_b, S.picture(0.32, 0.26, 0), s.u(p_b, 11.15, -0.03), 1.38, d=0.022)
    s.solid += hang(p_b, S.calendar(0.24, 0.34), s.u(p_b, 11.15, -0.03), 0.96, d=0.022)
    s.solid += hang(p_b, S.red_diamond(0.16), s.u(p_b, 15.1, -0.03), 1.38, d=0.022)
    for xl in (4.55, 11.35, 14.9):
        s.put(big_lantern_pendant(1.42, 0.16, "gold" if xl != 14.9 else "red"), xl, 0.48, 0.0)
    # Small wooden balcony outside left-back / right-back upper eaves
    bx0, by_in = s.xy(5.6, -0.08)
    bx1, by_out = s.xy(10.0, -0.92)
    s.out += B2.wbox_b("woodPale", bx1 - bx0, by_out - by_in, 0.12, (bx0 + bx1) / 2, (by_in + by_out) / 2, 0.42, 0.08)
    s.out.append(post("woodDark", (bx0 + 0.06, by_out - 0.06, 0.96), (bx1 - 0.06, by_out - 0.06, 0.96), 0.026, 0.026, 10, k=2))
    for k in range(11):
        rx = bx0 + 0.08 + (bx1 - bx0 - 0.16) * k / 10.0
        s.out.append(post("wood", (rx, by_out - 0.06, 0.46), (rx, by_out - 0.06, 0.96), 0.014, 0.014, 8, k=2))
    for px_p in (6.4, 9.2):
        s.put(S.pot_plant("leafy", 0.72, 2), px_p, -0.55, 0.48, 0, "out")

    # Right & Left walls with windows, lamps, framed art, vintage fan, menu cluster!
    p_r = g(1)
    hr, grr = barred_bright(s, p_r, s.u(p_r, 16.03, 2.8), 1.32, z0=0.58, z1=1.66, motif="cloud", frame_slot="trim", accent="gold")
    s.wall(p_r, holes=[hr], **wall_2mat)
    s.solid += grr
    for k, (zr, hh) in enumerate(((1.15, 1.32), (4.35, 1.34), (5.35, 1.18))):
        s.solid += hang(p_r, S.picture(0.30, 0.24, k % 3), s.u(p_r, 16.03, zr), hh, d=0.022)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 16.03, 6.2), 1.24, d=0.022)
    s.put(big_lantern_pendant(1.36, 0.15, "gold"), 15.5, 4.2, 0.0)

    p_l = g(3)
    hl, grl = barred_bright(s, p_l, s.u(p_l, -0.03, 2.4), 1.24, z0=0.58, z1=1.66, motif="bowl", frame_slot="trim", accent="gold")
    s.wall(p_l, holes=[hl], **wall_2mat)
    s.solid += grl
    s.solid += hang(p_l, S.menu_strips(5, 5, 0.42), s.u(p_l, -0.03, 4.4), 1.22, d=0.022)
    s.solid += hang(p_l, S.calendar(0.24, 0.34), s.u(p_l, -0.03, 5.85), 1.22, d=0.022)
    s.put(big_lantern_pendant(1.36, 0.15, "red"), 0.45, 3.8, 0.0)

    # Folding 3-panel privacy screen in left-back # corner (包廂氛圍!) + lattice dividers cleanly clear of mural
    s.put(folding_screen_3(1.38, 0.36), 0.92, 0.88, 0.0, -28)
    for sx_sc in (5.15, 10.75):
        px_s, py_s = s.xy(sx_sc, 0.32)
        s.solid += B2.wbox_b("woodDark", 0.08, 0.44, 1.56, px_s, py_s, 0.78, 0.08)
        for kz in range(3):
            s.solid += B2.wbox("wood", 0.04, 0.38, 0.035, px_s, py_s, 0.48 + kz * 0.38, 0.06)

    # Front parapet edge r7 + enclosed stairwell!
    p_par = Line(np.array([*s.xy(11.0, 7.03)]), np.array([*s.xy(-0.03, 7.03)]))
    s.wall(p_par, None, base=False, outer="wain", tall=0.34, coping="cap")
    s.clad([p_par], 0.0, 0.32, "tile", seed=17, slot="mortar")
    pa0, pa_y = s.xy(3.15, 7.03)
    pa1, _ = s.xy(10.85, 7.03)
    s.solid.append(post("woodDark", (pa0, pa_y, 0.48), (pa1, pa_y, 0.48), 0.020, 0.020, 8, k=2))
    import redesign_kit_v2 as V2
    for k_f, px_f in enumerate((4.5, 6.8, 9.2)):
        fx, fy = s.xy(px_f, 7.06)
        s.solid += B2.wbox_b("pot", 0.56, 0.22, 0.18, fx, fy, 0.42, 0.06)
        for j_f, ox in enumerate((-0.16, 0.0, 0.16)):
            fc = ("petalA", "trim", "gold")[(k_f + j_f) % 3]
            s.solid += V2.leafy_shrub_tuft(at=(fx + ox, fy, 0.50), r=0.14, h=0.15, n_outer=4, n_inner=2, flowers=[(0.0, -0.02, 0.14, 0.042, fc)], seed=k_f * 5 + j_f)
    p_par_r = Line(np.array([*s.xy(16.03, 7.03)]), np.array([*s.xy(15.0, 7.03)]))
    s.wall(p_par_r, None, base=False, outer="wain", tall=0.34, coping="cap")

    s.band([p_b, p_r, p_l], 1.88, "woodDark")
    q_end = 0.080 / T
    ends(s, ((-0.03 - q_end, 7.03 + q_end), (16.03 + q_end, 7.03 + q_end)))

    dumbwaiter_new(s, 1.02, 2.98, 7.03, direction="down", full_height=False)
    stairs_2f_down(s, 11.02, 14.98, 6.86, 8.54, n=9, h_drop=-1.14)

    # Counters (EMPTY wood tops matching 包廂! Including back-wall pass counters =(5,0) & =(9,0)!)
    B2.curved_counter_with_rim(s, [(5, -0.02, 0), (6, -0.02, 0), (6, 1, 0.08), (5, 1, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(9, -0.02, 0), (10, -0.02, 0), (10, 1, 0.08), (9, 1, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(-0.02, 3, 0), (1, 3, 0.08), (1, 4, 0.08), (-0.02, 4, 0)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(-0.02, 5, 0), (1, 5, 0.08), (1, 6, 0.08), (-0.02, 6, 0)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(15, 5, 0.08), (16.02, 5, 0), (16.02, 6, 0), (15, 6, 0.08)], body="cab", top="top", rim="woodDark")

    # Warm wood supply platforms U(2,1), U(4,1), U(15,1)
    for ux in (2, 4, 15):
        s.step([(ux, 1.0, 0), (ux + 1.0, 1.0, 0), (ux + 1.0, 2.0, 0), (ux, 2.0, 0)], 0.06, "woodDark", "wood", 0.08)

    # Corners with Taiwanese small-shop props!
    s.put([*B2.wbox_b("wain", 0.56, 0.42, 0.62, 0, 0, 0.31, 0.08), *move(chopstick_caddy(), np.eye(3), (0.08, 0.0, 0.62))], 0.50, 1.42, 0.0)
    s.put(newspaper_rack_prop(), 15.52, 6.50, 0.0, -90)
    s.put(S.stool_stack(4, "red", 0.24), 15.50, 2.65, 0.0, 15)
    s.put(S.umbrella_stand(), 0.48, 6.52, 0.0)
    s.put(S.pot_plant("leafy", 1.05, 4), 0.46, 0.52, 0.0)

    # ENLARGED softer 1.0-cell floor tiles excluding stairwell void!
    large_soft_flower_tiles(s, 0, 0, 16, 7, z=0.0005, slots=("pave", "paveB", "line"))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0.0, 0.0), (16.0, 0.0), (16.0, 6.86), (0.0, 6.86))]), -0.0075))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0.0, 6.86), (11.0, 6.86), (11.0, 7.03), (0.0, 7.03))]), -0.0075))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((15.0, 6.86), (16.0, 6.86), (16.0, 7.03), (15.0, 7.03))]), -0.0075))

    exterior_2f_sky_rooftops_15(s)
    # Continuous 1F exterior wall, sign tops & striped awnings under 2F front edge (ZERO sky void below stairs!)
    exterior_1f_facade_under_2f(s, z_front=7.03, wall_slot="wall", dado_slot="wain", sign_cols=("red", "gold", "water"), aw_cols=("red", "trim", "gold", "trim"), stair_hole=[(0.0, 10.75), (15.25, 16.0)])
    s.floor = []
    return s


# ------------------------------------------------------------------ 2-3 Heroes & Thematic Sets
def giant_soy_milk_cup_wall_hero():
    """HUGE front-facing 3D sculpted soy-milk cup sign mounted directly on the back wall (正面朝鏡頭)!
    Built in K.hang() coordinates (x=along wall, y=UP, z=outward) so the mobile camera sees the
    FULL cup body, sky-blue sleeve, tomato-red ring, dome lid, striped straw & amber droplet!
    """
    out = [
        # Soft backing plaque framing the silhouette
        *B2.wbox_b("cap", 0.88, 1.06, 0.04, 0, 0.04, 0.0, 0.08),
        *B2.wbox_b("trim", 0.80, 0.98, 0.046, 0, 0.04, 0.012, 0.04),
    ]
    # Sculpted 3D half-cup profile protruding straight out along +z (clearly visible from 50° overhead!)
    cup_parts = [
        S.lathe("trim", [(0, 0.0), (0.21, 0.0), (0.28, 0.56), (0.31, 0.59), (0.28, 0.62), (0, 0.61)], 24, (0, 0, 0), mix=0.04),
        S.lathe("water", [(0.232, 0.16), (0.268, 0.42)], 24, (0, 0, 0), mix=0.04),
        S.lathe("red", [(0.270, 0.42), (0.277, 0.47)], 24, (0, 0, 0), mix=0.02),
        S.lathe("waterDeep", [(0.30, 0.59), (0.24, 0.71), (0, 0.75)], 22, (0, 0, 0), mix=0.05),
        post("red", (0.04, 0.0, 0.58), (0.16, -0.05, 1.02), 0.040, 0.042, 12, k=2, mix=0.02),
        post("trim", (0.09, -0.02, 0.76), (0.11, -0.03, 0.83), 0.044, 0.044, 12, k=2, mix=0.02),
        S.blob("gold", (0.0, -0.26, 0.29), (0.088, 0.032, 0.096), 14, 10, mix=0.0),
    ]
    # Rotate upright cup (local Z=up, -Y=front) into K.hang() frame (local Y=up, +Z=outward)!
    # rot_x(-90) maps Z -> Y and -Y -> Z!
    out += move(cup_parts, B2.rot_x(-90), (0.0, -0.40, 0.16))
    return out


def scooter_lightbox_sign(w=0.96, h=0.62):
    out = [
        *B2.wbox_b("red", w + 0.08, h + 0.08, 0.045, 0, 0, 0.022, 0.06),
        *B2.wbox_b("water", w, h, 0.052, 0, 0, 0.026, 0.05),
        *B2.wbox("bulb", w - 0.10, h - 0.10, 0.012, 0, 0, 0.052, 0.0),
    ]
    z = 0.064
    out += [
        S.dot("iron", (-0.22, -0.13), 0.095, z, 16, 0.05),
        S.dot("trim", (-0.22, -0.13), 0.050, z + 0.004, 14, 0.02),
        S.dot("iron", (0.22, -0.13), 0.095, z, 16, 0.05),
        S.dot("trim", (0.22, -0.13), 0.050, z + 0.004, 14, 0.02),
        *B2.wbox("red", 0.34, 0.16, 0.024, -0.14, -0.02, z, 0.04),
        *B2.wbox("iron", 0.24, 0.06, 0.028, -0.12, 0.08, z + 0.004, 0.08),
        *B2.wbox("gold", 0.20, 0.06, 0.022, 0.05, -0.09, z, 0.04),
        *B2.wbox("red", 0.14, 0.28, 0.024, 0.19, 0.02, z, 0.04),
        S.dot("bulb", (0.28, 0.14), 0.052, z + 0.008, 12, 0.0),
        S.line("iron", [(0.17, 0.16), (0.11, 0.23)], 0.022, z + 0.006),
    ]
    return out


def helmet_display_rack(w=1.32, h=0.56):
    out = [
        *B2.wbox_b("wood", w, 0.055, 0.036, 0, -0.08, 0.09, 0.08),
        *B2.wbox_b("woodDark", w, 0.042, 0.020, 0, -0.22, 0.018, 0.10),
        *B2.wbox("waterDeep", w + 0.04, h, 0.016, 0, 0.02, 0.008, 0.08),
    ]
    for i, sl in enumerate(("red", "water", "gold", "petalC", "trim")):
        hx = -w / 2 + 0.17 + i * ((w - 0.34) / 4.0)
        out.append(S.blob(sl, (hx, 0.08, 0.14), (0.105, 0.098, 0.108), 16, 10, low=-0.3, mix=0.05))
        out.append(S.blob("gold" if i % 2 == 0 else "trim", (hx, 0.10, 0.22), (0.026, 0.068, 0.028), 10, 6, mix=0.02))
        out.append(S.blob("slate", (hx, 0.03, 0.22), (0.082, 0.036, 0.032), 12, 8, mix=0.02))
        out += B2.wbox("knob", 0.026, 0.08, 0.04, hx, -0.14, 0.038, 0.04)
    return out


def graphic_license_plates_cluster():
    specs = [(-0.34, 0.16, 0.44, 0.22, "gold", "red", "sun"), (0.24, 0.18, 0.46, 0.22, "trim", "water", "wave"), (-0.08, -0.14, 0.48, 0.23, "red", "gold", "checker"), (0.38, -0.12, 0.36, 0.19, "water", "trim", "bolt")]
    out = []
    for ox, oy, pw, ph, bg, fg, sym in specs:
        out += B2.wbox_b("iron", pw + 0.025, ph + 0.025, 0.018, ox, oy, 0.009, 0.10)
        out += B2.wbox_b(bg, pw, ph, 0.024, ox, oy, 0.012, 0.05)
        if sym == "sun":
            out.append(S.dot(fg, (ox, oy), 0.068, 0.026, 14, 0.0))
        elif sym == "wave":
            out.append(S.line(fg, [(ox - 0.14 + t * 0.28, oy + 0.03 * math.sin(t * 10.0)) for t in np.linspace(0, 1, 10)], 0.024, 0.027))
        elif sym == "checker":
            for c in range(6):
                out += B2.wbox(fg if c % 2 == 0 else "trim", 0.062, 0.056, 0.010, ox - 0.155 + c * 0.062, oy + (0.028 if c % 2 == 0 else -0.028), 0.026, 0.0)
        else:
            out.append(S.line(fg, [(ox - 0.08, oy + 0.04), (ox + 0.02, oy + 0.01), (ox - 0.02, oy - 0.01), (ox + 0.08, oy - 0.04)], 0.028, 0.027))
    return out


def breakfast_menu_chalkboard(w=1.42, h=0.78):
    return [
        *B2.wbox_b("wood", w, h, 0.038, 0, 0, 0.019, 0.08),
        *B2.wbox_b("slate", w - 0.10, h - 0.10, 0.044, 0, 0, 0.022, 0.06),
        *B2.wbox("gold", 0.28, 0.10, 0.014, -0.36, 0.12, 0.046, 0.0),
        *B2.wbox("trim", 0.24, 0.05, 0.016, -0.36, 0.12, 0.048, 0.0),
        cap("trim", [(0.16, 0.04, 0.048), (0.48, 0.04, 0.048), (0.32, 0.24, 0.048)], (0, 0, 1), 0.0),
        cap("red", [(0.22, 0.08, 0.050), (0.42, 0.08, 0.050), (0.32, 0.19, 0.050)], (0, 0, 1), 0.0),
        *B2.wbox("trim", 0.14, 0.18, 0.014, -0.36, -0.14, 0.046, 0.0),
        *B2.wbox("water", 0.16, 0.05, 0.016, -0.36, -0.05, 0.048, 0.0),
        S.line("red", [(-0.34, -0.04), (-0.28, 0.02)], 0.020, 0.050),
        S.blob("trim", (0.32, -0.14, 0.046), (0.14, 0.09, 0.016), 14, 8, mix=0.0),
        S.dot("gold", (0.35, -0.14), 0.045, 0.056, 10, 0.0),
        S.line("gold", [(0.0, -0.26), (0.0, 0.26)], 0.012, 0.046),
        S.line("water", [(-0.56, 0.0), (0.56, 0.0)], 0.012, 0.046),
        *B2.wbox("gold", 0.52, 0.055, 0.06, 0, h / 2 + 0.04, 0.06, 0.04),
        *B2.wbox("bulb", 0.44, 0.032, 0.02, 0, h / 2 + 0.01, 0.065, 0.0),
    ]


# ------------------------------------------------------------------ 2-3 Zero-Beam Open Arcade!
def open_arcade_no_beam_23(s):
    """ZERO longitudinal beam over bikes, ZERO pillar in front of bays (0,2)/(0,4)!
    Only 2 corner end-pillars at z=0.25 & z=7.75! String lights draped well right at x=2.28!
    """
    S.flower_tiles(s, [(c, r) for r in range(0, 8) for c in (1, 2)], z=0.0016, slots=("pave", "paveB", "water"))
    ax0, ay_f = s.xy(1.0, 8.0)
    _, ay_b = s.xy(1.0, 0.0)
    s.solid += B2.wbox_b("trim", 0.14, ay_b - ay_f + 0.06, 0.040, ax0, (ay_b + ay_f) / 2, 0.014, 0.06)

    # ONLY 2 end pillars — ZERO pillar anywhere in front of the motorcycles (z=1..6)!
    for pz in (0.28, 7.72):
        s.put([
            *B2.wbox_b("paveDeep", 0.28, 0.28, 0.06, 0, 0, 0.03, 0.10),
            *B2.wbox_b("wain", 0.24, 0.24, 0.58, 0, 0, 0.35, 0.06),
            *B2.wbox("red", 0.26, 0.26, 0.04, 0, 0, 0.66, 0.04),
            *B2.wbox_b("trim", 0.20, 0.20, 0.96, 0, 0, 1.16, 0.05),
            *B2.wbox("cap", 0.28, 0.28, 0.08, 0, 0, 1.68, 0.06),
        ], 1.18, pz, 0.0)
        # Short end cross-tie linking pillar back to shop wall ONLY at the very north/south ends!
        px_l, py = s.xy(1.18, pz)
        px_r, _ = s.xy(3.0, pz)
        s.solid.append(post("cap", (px_l, py, 1.70), (px_r, py, 1.70), 0.034, 0.034, 8, k=2, mix=0.06))

    # Festive glowing string lights running strictly along x=2.30 (inside arcade, well clear of bikes!)
    px_s, py_0 = s.xy(2.30, 0.28)
    _, py_1 = s.xy(2.30, 7.72)
    pts = [(px_s, py_0 + (py_1 - py_0) * t, 1.68 - 0.14 * math.sin(t * math.pi * 2) ** 2) for t in np.linspace(0, 1, 18)]
    s.solid.append(rope("iron", np.array(pts), np.repeat(V(1, 0, 0)[None], len(pts), 0), 0.008, 6, False))
    for k in range(1, 17, 2):
        p_b = pts[k]
        s.solid.append(S.blob("bulb", (p_b[0], p_b[1], p_b[2] - 0.038), (0.040, 0.040, 0.046), 10, 8, mix=0.0))

    # Corner pillars topped cleanly with brass/globe lantern (soy-milk cup moved to back wall center!)
    for pz in (0.28, 7.72):
        s.put([S.blob("bulb", (0, 0, 0.12), (0.11, 0.11, 0.11), 14, 10, mix=0.0), *B2.cyl_z("gold", 0.13, 0.06, 14, 0, 0, 0.0, 0.04)], 1.18, pz, 1.72, 0.0)

    # Open ends: cute barrel planters outside walkway
    s.put(B2.barrel_planter_23(1), 1.18, -0.45, 0.0, 14, "out")
    s.put(B2.barrel_planter_23(2), 1.18, 8.42, 0.0, -20, "out")


def road_and_exterior_23_v3(s):
    z = -0.009
    s.out.append(ground(s, "paveDeep", [(-9, -7), (25, -7), (25, 14), (-9, 14)], z - 0.008, mix=0.06))
    rx0, ry0 = s.xy(-3.4, 13.0)
    rx1, ry1 = s.xy(1.0, -6.0)
    s.out.append(S.quad("road", [(rx0, ry0, z), (rx1, ry0, z), (rx1, ry1, z), (rx0, ry1, z)], (0, 0, 1), 0.06))
    for zz in np.arange(-3.5, 11.5, 1.65):
        mx, my = s.xy(-1.55, zz)
        s.out.append(S.quad("trim", [(mx - 0.06, my - 0.36, z + 0.003), (mx + 0.06, my - 0.36, z + 0.003), (mx + 0.06, my + 0.36, z + 0.003), (mx - 0.06, my + 0.36, z + 0.003)], (0, 0, 1), 0.02))

    # TWO LIGHT-FILLED elongated painted motorcycle parking bays (fits 1.25x scooters with clear gap!)
    for bay_z0, bay_z1 in ((1.02, 2.98), (3.88, 5.84)):
        bx0, by_b = s.xy(-0.36, bay_z0)
        bx1, by_f = s.xy(0.88, bay_z1)
        # Light concrete-cream pad inside bay so scooters pop vividly!
        s.out.append(S.quad("trimDeep", [(bx0, by_f, z + 0.0025), (bx1, by_f, z + 0.0025), (bx1, by_b, z + 0.0025), (bx0, by_b, z + 0.0025)], (0, 0, 1), 0.02))
        t_ln = 0.056
        for x_a, y_a, x_b, y_b in ((bx0, by_f, bx1, by_f + t_ln), (bx0, by_b - t_ln, bx1, by_b), (bx0, by_f, bx0 + t_ln, by_b), (bx1 - t_ln, by_f, bx1, by_b)):
            s.out.append(S.quad("trim", [(x_a, y_a, z + 0.0045), (x_b, y_a, z + 0.0045), (x_b, y_b, z + 0.0045), (x_a, y_b, z + 0.0045)], (0, 0, 1), 0.0))
        cx, cy = s.xy(0.26, (bay_z0 + bay_z1) / 2.0)
        s.out.append(S.dot("gold", (cx, cy), 0.13, z + 0.005, 16, 0.02))

    # Crosswalk stripes across north road
    for k in range(4):
        mx, my = s.xy(-2.3 + k * 0.62, -0.7)
        s.out.append(S.quad("trim", [(mx - 0.15, my - 0.42, z + 0.003), (mx + 0.15, my - 0.42, z + 0.003), (mx + 0.15, my + 0.42, z + 0.003), (mx - 0.15, my + 0.42, z + 0.003)], (0, 0, 1), 0.02))

    # Sidewalks front, right, AND across road!
    s.out += slabs(s, [(0.8, 9.0), (19.6, 9.0)], 1.0, z + 0.002, 0.62, slots=("paveB", "trimDeep"), seed=23)
    s.out += slabs(s, [(16.8, 8.2), (16.8, -2.5)], 0.9, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=24)
    s.out += slabs(s, [(-3.4, 10.5), (-3.4, -2.5)], 0.9, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=29, off=-0.9)

    # CONTINUOUS ROW of 4 cute low-profile renovated shops across the street (對街連續店面)!
    row_specs = [
        (0.2, 2.1, 1.08, "wainB", "brick", ("red", "trim")),
        (2.4, 2.2, 1.24, "trimDeep", "water", ("water", "trim")),
        (4.7, 2.2, 1.12, "brick", "gold", ("gold", "trim")),
        (7.0, 2.2, 1.20, "wainB", "brickB", ("red", "gold")),
    ]
    for cz_s, w_s, h_s, col_w, col_r, aw_cols in row_specs:
        px_n, py_n = s.xy(-3.65, cz_s)
        s.out += move([
            *B2.wbox_b(col_w, 0.46, w_s, h_s, -0.23, 0, h_s / 2, 0.06),
            *B2.wbox(col_r, 0.56, w_s + 0.06, 0.08, -0.18, 0, h_s + 0.04, 0.06),
            *B2.wbox("glass", 0.06, w_s * 0.62, h_s * 0.50, 0.02, 0, h_s * 0.46, 0.0),
            *move(S.awning(w_s * 0.80, 0.30, 0.11, 7, (*aw_cols, *aw_cols)), turn(math.radians(90)), (0.04, 0, h_s - 0.10)),
        ], np.eye(3), (px_n, py_n, z))

    # Right neighbor shop + rear buildings
    s.out += move([
        *B2.wbox_b("trimDeep", 0.48, 3.0, 1.68, 0.24, 0, 0.84, 0.06),
        *B2.wbox("wain", 0.58, 3.1, 0.10, 0.20, 0, 1.70, 0.06),
        *B2.wbox("gold", 0.62, 3.14, 0.05, 0.18, 0, 1.76, 0.04),
        *B2.wbox("glass", 0.08, 1.6, 0.88, -0.02, 0, 0.86, 0.0),
    ], np.eye(3), (*s.xy(17.8, 3.8), z))
    for i, (cx, w, c, r) in enumerate(((4.5, 3.2, "trimDeep", "brick"), (9.8, 3.4, "wainB", "gold"), (14.4, 3.2, "brick", "water"))):
        s.put(S.shed(w, 1.6, 0.96 + (i % 2) * 0.12, c, r, seed=20 + i), cx, -2.5, z, 0, "out")
    s.put(B2.tw_mailbox_24(), 16.55, 6.2, z, -90, "out")
    s.put(B2.newspaper_stand_24(), 16.65, 1.6, z, -90, "out")
    s.put(B2.bicycle_24("red"), 17.0, 4.7, z, 96, "out")
    s.put(B2.barrel_planter_23(3), 16.58, 7.65, z, -18, "out")
    s.put(S.street_lamp(1.56), -0.45, 7.45, z, 0, "out")
    s.put(S.easel_2(0.46, 0.30, "lunch"), 14.9, 8.65, z, -14, "out")
    s.put(S.pot_row(1.4, 5), 5.4, 8.58, z, 0, "out")


# ------------------------------------------------------------------ 2-3 Main Shop
def shop_2_3_redesign():
    pts = [(3.0, -0.03, 0), (16.03, -0.03, 0), (16.03, 8.03, 0), (3.0, 8.03, 0)]
    s = Shop("2-3", B2.VENUE, MAP_23, pts, lambda x, z: np.full(np.shape(z), B2.WALL_H + 0.04), None, dict(plates=[[4, 0], [6, 0]], wash=None, washed=None), PAL_23_V3)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_23_V3
    g = lambda i: s.seg[(i, "line")]
    wall_2mat = dict(low=("board", 0.60), rail="red", base="trim")

    # Back wall: spaced cleanly with >=0.19m gap between 2nd awning and scooter lightbox!
    # HERO: HUGE front-facing 3D soy-milk cup centered on back wall (10.65)!
    p_b = g(0)
    h_p1 = Hole(s.u(p_b, 4.30, -0.03), 0.76, 0.56, 1.32, 0.14, (2, 1), "trim")
    h_p2 = Hole(s.u(p_b, 6.05, -0.03), 0.76, 0.56, 1.32, 0.14, (2, 1), "trim")
    h_ent = Hole(s.u(p_b, 9.0, -0.03), 1.06, -0.012, 1.44, 0.14, glass=False)
    h_w1 = Hole(s.u(p_b, 15.05, -0.03), 1.02, 0.62, 1.54, 0.24, (2, 2), "trim")
    s.wall(p_b, holes=[h_p1, h_p2, h_ent, h_w1], **wall_2mat)
    for hx_p in (h_p1, h_p2):
        s.solid += hang(p_b, B2.wbox_b("top", 0.84, 0.048, 0.26, 0, 0.54, 0.08, 0.06), hx_p.u)
        s.solid += hang(p_b, S.awning(0.80, 0.26, 0.11, 7, ("red", "trim", "water", "trim")), hx_p.u, 1.42, 0.02)
    s.solid += hang(p_b, S.gateway(h_ent, "cap"), h_ent.u)
    s.solid += hang(p_b, S.noren(0.98, 0.26, 3, "red"), h_ent.u, 1.38, 0.03)
    # Scooter lightbox at x=7.50 (left gap to 2nd awning = 0.287m, right gap to entrance = 0.195m — BOTH >= 0.15m!)
    s.solid += hang(p_b, scooter_lightbox_sign(0.72, 0.48), s.u(p_b, 7.50, -0.03), 1.26, d=0.024)
    # HERO #1: GIANT FRONT-FACING 3D SOY-MILK CUP SIGN on back wall center!
    s.solid += hang(p_b, giant_soy_milk_cup_wall_hero(), s.u(p_b, 10.65, -0.03), 1.22, d=0.026)
    s.solid += hang(p_b, breakfast_menu_chalkboard(1.16, 0.68), s.u(p_b, 12.40, -0.03), 1.24, d=0.022)
    s.solid += hang(p_b, move(graphic_license_plates_cluster(), np.diag([0.82, 0.82, 1.0]), (0, 0, 0)), s.u(p_b, 13.78, -0.03), 1.22, d=0.022)
    s.solid += hang(p_b, S.calendar(0.24, 0.34), s.u(p_b, 3.48, -0.03), 1.22, d=0.022)
    for xs in (3.48, 5.20):
        s.put(big_lantern_pendant(1.48, 0.12, "gold" if xs < 4 else "red"), xs, 0.42, 0.0)

    # Right wall: window + helmet display rack + license plates + vintage electric fan + lamps!
    p_r = g(1)
    hr = Hole(s.u(p_r, 16.03, 1.85), 1.18, 0.62, 1.54, 0.24, (2, 2), "trim")
    s.wall(p_r, holes=[hr], **wall_2mat)
    s.solid += hang(p_r, helmet_display_rack(1.36, 0.56), s.u(p_r, 16.03, 4.15), 1.32, d=0.024)
    s.solid += hang(p_r, graphic_license_plates_cluster(), s.u(p_r, 16.03, 6.25), 1.18, d=0.024)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 16.03, 7.25), 1.30, d=0.022)
    s.put(big_lantern_pendant(1.40, 0.13, "red"), 15.5, 2.8, 0.0)
    s.put(big_lantern_pendant(1.40, 0.13, "gold"), 15.5, 5.5, 0.0)

    # Front low wall
    s.wall(g(2), None, base=False, outer="wain", tall=0.30, coping="gold")
    s.clad([g(2)], 0.0, 0.28, "tile", seed=23, slot="mortar")

    # Arcade dividing wall: TWO clear exits + mini awnings & scooter lightbox mounted on OUTER arcade face (-X)!
    p_a = g(3)
    h_ex1 = Hole(s.u(p_a, 3.0, 2.5), 0.96 * T, -0.012, 1.46, 0.18, glass=False)
    h_ex2 = Hole(s.u(p_a, 3.0, 5.5), 0.96 * T, -0.012, 1.46, 0.18, glass=False)
    s.wall(p_a, holes=[h_ex1, h_ex2], **wall_2mat)
    # Outward-facing line (normal = -X, toward arcade & scooters!) so awnings, sconces & lightbox face OUT!
    p_a_out = Line(p_a.b, p_a.a)
    for hx_e, z_door in ((h_ex1, 2.5), (h_ex2, 5.5)):
        s.solid += hang(p_a, S.gateway(hx_e, "trim"), hx_e.u)
        u_out = s.u(p_a_out, 3.0, z_door)
        # Keep awning strictly narrower (0.76m) and higher (1.68m) — zero collision with lightbox at z=4.0, h=1.18!
        s.solid += hang(p_a_out, S.awning(0.76, 0.24, 0.09, 5, ("red", "trim", "water", "trim")), u_out, 1.72, TH + 0.005)
        s.solid += hang(p_a_out, [*B2.wbox("gold", 0.22, 0.06, 0.08, 0, 0, 0.05, 0.02), S.blob("bulb", (0, 0, 0.09), (0.048, 0.036, 0.036), 10, 6, mix=0.0)], u_out, 1.56, TH + 0.015)
    # Scooter lightbox mounted flush on OUTER arcade wall, centered cleanly between both exits!
    s.solid += hang(p_a_out, scooter_lightbox_sign(0.84, 0.56), s.u(p_a_out, 3.0, 4.0), 1.18, d=TH + 0.010)

    s.band([p_b, p_r, p_a], 1.94, "cap")
    for cx_p, cz_p in ((3.0, -0.08), (16.10, -0.08), (16.10, 8.03), (3.0, 8.03)):
        hh = (B2.WALL_H + 0.08) if cz_p < 2 else 0.40
        s.put(B2.wbox("cap", 0.20, 0.20, hh, 0, 0, hh / 2, 0.06), cx_p, cz_p, 0.0)

    # Connected stainless-topped sky-blue counters WITH drawers, doors & edge trim!
    B2.curved_counter_with_rim(s, [(8, 4, 0.14), (13, 4, 0.14), (13, 5, 0.14), (12, 5, 0.08), (12, 6, 0.14), (10, 6, 0.14), (10, 5, 0.08), (8, 5, 0.14)], body="cab", top="top", rim="red")
    B2.mount_doors(s, [(8.5, 5 - 0.034 / T, 0, "drawers", 0.58), (9.5, 5 - 0.034 / T, 0, "single", 0.58), (10.5, 6 - 0.034 / T, 0, "double", 0.58), (11.5, 6 - 0.034 / T, 0, "drawers", 0.58), (8.5, 4 + 0.034 / T, 180, "open", 0.58), (9.5, 4 + 0.034 / T, 180, "single", 0.58), (10.5, 4 + 0.034 / T, 180, "double", 0.58), (11.5, 4 + 0.034 / T, 180, "single", 0.58), (12.5, 4 + 0.034 / T, 180, "double", 0.58), (12.5, 5 - 0.034 / T, 0, "single", 0.58)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(15, 4, 0.12), (16.02, 4, 0), (16.02, 7, 0), (15, 7, 0.12)], body="cab", top="top", rim="red")
    B2.mount_doors(s, [(15 + 0.034 / T, 4.5, -90, "single", 0.56), (15 + 0.034 / T, 5.5, -90, "drawers", 0.56), (15 + 0.034 / T, 6.5, -90, "double", 0.56)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(7, 7, 0.14), (15, 7, 0.14), (15, 8.02, 0), (7, 8.02, 0)], body="wain", top="top", rim="red", slats_slot="wain")
    B2.mount_doors(s, [(x + 0.5, 7 + 0.034 / T, 180, "double" if x % 2 == 0 else "drawers", 0.56) for x in range(7, 15)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(6, 6, 0.14), (7, 6, 0.14), (7, 7, 0.14), (6, 7, 0.14)], body="cab", top="top", rim="red")

    # Tomato-red curb rail along front exterior
    px0, py_r = s.xy(7.15, 8.22)
    px1, _ = s.xy(13.85, 8.22)
    s.out.append(post("red", (px0, py_r, 0.18), (px1, py_r, 0.18), 0.024, 0.024, 12, k=2, mix=0.02))
    for bx_r in (7.5, 9.5, 11.5, 13.5):
        bpx, bpy = s.xy(bx_r, 8.22)
        _, bpy_in = s.xy(bx_r, 8.02)
        s.out.append(post("trim", (bpx, bpy_in, 0.18), (bpx, bpy, 0.18), 0.015, 0.015, 8, k=2))
        s.out.append(post("trim", (bpx, bpy, 0.002), (bpx, bpy, 0.18), 0.015, 0.015, 8, k=2))

    # --- Taiwanese small-shop props tucked along walls/corners (zero walkway block, zero food!) ---
    s.put(newspaper_rack_prop(), 3.42, 6.42, 0.002, 90)               # newspaper rack!
    s.put(plastic_baskets("water", "red"), 3.44, 7.22, 0.002, 12)     # empty plastic baskets!
    s.put(S.umbrella_stand(), 3.92, 7.45, 0.002)
    s.put(S.stool_stack(5, "red", 0.25), 4.90, 7.46, 0.002, 16)      # red plastic stools!
    s.put([*B2.wbox_b("wain", 0.56, 0.44, 0.42, 0, 0, 0.21, 0.08), *move(chopstick_caddy(), np.eye(3), (0.0, 0.0, 0.42))], 15.48, 7.45, 0.002)
    s.put(S.steamers(3, 0.155), 15.52, 0.55, 0.002)                   # bamboo steamers in corner #(15,0)!
    s.put(S.pot_plant("leafy", 0.95, 2), 3.45, 0.55, 0.002)

    draw_terrazzo_floor(s, 3.0, 0.0, 16.0, 8.0, base_slot="tile", chips=("wain", "gold", "red", "metalDark"), n_chips=620, seed=232)
    for ez in (2, 5):
        tx0, ty_f = s.xy(2.86, ez + 0.92)
        tx1, ty_b = s.xy(3.16, ez + 0.08)
        s.solid.append(S.quad("trim", [(tx0, ty_f, 0.0024), (tx1, ty_f, 0.0024), (tx1, ty_b, 0.0024), (tx0, ty_b, 0.0024)], (0, 0, 1), 0.04))

    open_arcade_no_beam_23(s)
    road_and_exterior_23_v3(s)
    s.floor = []
    return s


# ------------------------------------------------------------------ AO bake + export (per-zone palette override support!)
def build_zone_or_shop(make_fn, is_zone: bool = False):
    LIGHT[0] = False
    s = make_fn()
    t0 = time.time()
    block = [p for p in s.solid + s.out if p.slot not in ("line", "foam", "water", "bulb", "shine", "glass")]
    no_bpy_shim.bake_shop_ao(block, s.solid + s.out, rays=16, dist=0.62)
    for p in s.glass + s.shade:
        p.ao = np.ones(len(p.v))

    off = s.offset if is_zone else np.zeros(3, dtype=np.float64)
    out = {}
    tall = lambda p: p.v[:, 2].max() > 0.60
    groups = (
        ("", [p for p in s.solid if not tall(p)]),
        ("_walls", [p for p in s.solid if tall(p)]),
        ("_out", s.out),
        ("_glass", s.glass),
        ("_shade", s.shade),
    )
    for name, ps in groups:
        done = []
        for p in ps:
            if len(p.v) == 0 or len(p.f) == 0:
                continue
            ao = np.clip(p.ao, 0.0, 1.0)
            # Rich cozy diorama depth (shadows in corners & under counters!)
            ao = np.ones(len(ao)) if p.slot in SH.DRY else 0.30 + 0.70 * ao
            slot = "kick" if p.slot == "shade" else p.slot
            if slot not in SH.SLOTS:
                raise KeyError(f"Unknown slot '{slot}' in {s.key}")
            p.color = np.stack([ao, np.full(len(p.v), SH.SLOTS.index(slot) / 63.0), p.mix], axis=1)
            done.append(p)
        if not done:
            out[name] = (np.zeros((0, 3)), np.zeros((0, 3), np.int32), np.zeros((0, 3)), np.zeros((0, 3)))
        else:
            v, f, n, c = SH.weld(done)
            out[name] = (v + off, f, n, c)
    print(f"Built {s.key} in {time.time()-t0:.2f}s  " + "  ".join(f"{k or 'inside'}:{len(v[1])}" for k, v in out.items()), flush=True)
    return s, out


def export_shop_bundle(out_base: Path, shop_id: str, builders, is_zone: bool):
    parts = []
    zones_info = []
    shop_meta = None
    for fn in builders:
        s, res = build_zone_or_shop(fn, is_zone=is_zone)
        n_dict = {}
        for part_suffix, (v, f, nn, c) in res.items():
            if len(f) == 0:
                continue
            p = Part(f"shop_{s.key}{part_suffix}", "body", "shop", "shop", "", v, f, nn)
            p.pivot = (0.0, 0.0, 0.0)
            p.color = c
            p.extras = dict(item=p.name, name=p.name)
            parts.append(p)
            n_dict[part_suffix[1:] or "inside"] = int(len(f))
        if is_zone:
            zones_info.append(dict(node=f"shop_{s.key}", name=s.name, rect=list(s.rect), palette=s.palette, tris=n_dict))
        shop_meta = dict(
            venue=s.venue,
            map=s.rows,
            cells=list(s.map if is_zone else [s.W, s.H]),
            palette=s.palette,
            hall=getattr(s, "hall", {}),
            tris=n_dict,
        )
    if is_zone:
        shop_meta["zones"] = zones_info
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    glb_path = out_base.with_suffix(".glb")
    json_path = out_base.with_suffix(".json")
    write_glb(str(glb_path), parts)
    meta = dict(
        slots=SH.SLOTS,
        palette=SH.PAL,
        blend=SH.BLEND,
        gloss=SH.GLOSS,
        venues={shop_meta["venue"]: SH.VENUES.get(shop_meta["venue"], {})},
        shops={shop_id: shop_meta},
    )
    json_path.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {glb_path.name}: {glb_path.stat().st_size / (1024*1024):.2f} MB, {len(parts)} nodes\n", flush=True)


def main():
    export_shop_bundle(OUT_DIR / "1-5", "1-5", [shop_1_5_a, shop_1_5_b], is_zone=True)
    export_shop_bundle(OUT_DIR / "2-3", "2-3", [shop_2_3_redesign], is_zone=False)


if __name__ == "__main__":
    main()
