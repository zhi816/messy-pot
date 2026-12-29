"""Redesign Pilot v2 ("老店新開" — bright, clean, cute, design-forward):
  - 1-5 樓中樓 (16x15, FLIPPED map: 2F upper rows 0..7, 1F lower rows 7..14!)
  - 2-3 機車族的早餐店 (16x8, open pergola+string-light arcade, unobstructed scooters!)

Other 10 shops remain PAUSED pending review. Shared object fixes already approved.
Zero real brands, shop names, or text.

Run:
  uv run --offline --with numpy python3 art/blender/shops_redesign_15_23.py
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
MAPS_DIR = ROOT / "art" / "redesign" / "maps"
OUT_DIR = ROOT / "assets" / "glb" / "redesign" / "shops"

MAP_15_DATA = json.loads((MAPS_DIR / "1-5.json").read_text(encoding="utf-8"))
MAP_23_DATA = json.loads((MAPS_DIR / "2-3.json").read_text(encoding="utf-8"))
MAP_15 = MAP_15_DATA["grid"]
MAP_23 = MAP_23_DATA["grid"]

# ------------------------------------------------------------------ palettes ("老店新開"!)
# 1-5: 奶油白 + 薄荷綠 base, 珊瑚橘 + 芥末黃 accents! Grounded mid-light floor so cream counters & food pop!
PAL_15_NEW = dict(
    wall="#f9f3e5", wallDeep="#e3d8c3",
    wain="#9fd4ba", wainB="#bce3cf", wainDeep="#5ea686",
    tile="#dce9e0", tileB="#c4dbcc", grout="#a2bfb0",
    pave="#e4d6c2", paveB="#c5e0cf", line="#ec8b66", paveDeep="#bdaea0",
    cab="#a0d3ba", cabDeep="#5fa284", cabDoor="#fcf8ee",
    top="#fffdf6", topDeep="#c9c0ae",
    wood="#d9aa73", woodDark="#876040", woodPale="#efd0a0",
    trim="#fffdf8", trimDeep="#dbd0bc", reveal="#eee7d7",
    cap="#eb7e5a", capDeep="#bc5436",
    red="#ee6f4d", ember="#cf5133", gold="#f2be42", crisp="#cc9424",
    lamp="#ee6f4d", lampDeep="#bc4a2e", bulb="#fff0b0",
    cloth="#ee6f4d", knob="#efba3e", kick="#57473c",
    water="#6ebdb5", waterDeep="#408e87", foam="#f7fcff",
    road="#d8d0c3", roadDeep="#b7ad9d",
    glass="#ccebf8", glassDeep="#94cde6", shine="#ffffff",
    brick="#e6a688", brickB="#d38768", brickDeep="#aa6246", mortar="#f2e8d8",
    pot="#df8d64", potDeep="#ad6142",
    leaf="#70b364", leafDark="#457d41", leafB="#95cb7d",
    petalA="#f29b7d", petalB="#ffe398", petalC="#95cfb9",
    metal="#d8e0e2", metalDark="#859a9f", iron="#536361",
    slate="#435a54", chalk="#faf6ed", rope="#e0c594",
    grass="#8dbe77", grassDeep="#619251",
)
HALL_15_NEW = dict(tileA="#dce9e0", tileB="#c4dbcc", grout="#a2bfb0")

# 2-3: 奶油黃 + 天空藍 base, 番茄紅 accent! Slightly warmer pale terrazzo so white counters pop crisply!
PAL_23_NEW = dict(
    wall="#ffeeb8", wallDeep="#e6cd8a",
    wain="#82c8ee", wainB="#a8dbf6", wainDeep="#4692c2",
    tile="#eae2d0", tileB="#dfd6c2", grout="#cdc4b0",
    pave="#d8ecf8", paveB="#fff0be", line="#e3503e", paveDeep="#b7cfe0",
    cab="#73bce5", cabDeep="#4489b5", cabDoor="#fff8e4",
    top="#fffdf8", topDeep="#cfc6b0",
    wood="#dca96f", woodDark="#87613e", woodPale="#f2d39f",
    trim="#ffffff", trimDeep="#d5dfe6", reveal="#fff3cf",
    cap="#56a8d8", capDeep="#347aa4",
    red="#e34d3c", ember="#c23626", gold="#f5c238", crisp="#d4961d",
    lamp="#e34d3c", lampDeep="#b53425", bulb="#fff1b0",
    cloth="#62b2e2", knob="#f0ba38", kick="#4c5c6a",
    water="#64b4e4", waterDeep="#3d86b8", foam="#f9fdff",
    road="#636a70", roadDeep="#4a5157",
    glass="#d6f0fc", glassDeep="#9dd3ee", shine="#ffffff",
    brick="#efa98b", brickB="#e0886a", brickDeep="#bc664c", mortar="#fff2de",
    pot="#e69168", potDeep="#b56542",
    leaf="#6cb564", leafDark="#427d40", leafB="#91cc79",
    petalA="#f49f8e", petalB="#ffe694", petalC="#86cbf0",
    metal="#e0e7eb", metalDark="#8c9ba5", iron="#44525c",
    slate="#2b3d4a", chalk="#faf8ee", rope="#e0c594",
    grass="#88be76", grassDeep="#5f9451",
)
HALL_23_NEW = dict(tileA="#f7f3ea", tileB="#e4f2fa", grout="#d5dde2")


# ------------------------------------------------------------------ shared helpers
def draw_terrazzo_floor(s, x0, z0, x1, z1, base_slot="tile", chips=("wain", "gold", "red", "metalDark"), n_chips=380, seed=101, z=0.0006):
    """Bright continuous speckled Taiwanese terrazzo floor — ZERO divider lines, ZERO borders!"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad(base_slot, [(p0[0], p0[1], z - 0.0002), (p1[0], p0[1], z - 0.0002), (p1[0], p1[1], z - 0.0002), (p0[0], p1[1], z - 0.0002)], (0, 0, 1), 0.02))
    rng = np.random.default_rng(seed)
    for _ in range(n_chips):
        gx = float(rng.uniform(x0 + 0.08, x1 - 0.08))
        gz = float(rng.uniform(z0 + 0.08, z1 - 0.08))
        px, py = s.xy(gx, gz)
        r = float(rng.uniform(0.014, 0.032))
        sl = chips[int(rng.integers(0, len(chips)))]
        s.solid.append(S.dot(sl, (px, py), r, z + 0.0005, 5, float(rng.uniform(0.0, 0.14))))


def bright_cloud_noodle_grille(w, h, frame_slot="trim", accent="gold", motif="bowl"):
    """Bright cheerful Taiwanese renovated window grille (鐵窗花) in noodle-bowl OR cloud motifs!"""
    out = []
    d = 0.032
    b = 0.016
    # Outer crisp painted border
    for y in (-h / 2, h / 2):
        out.append(S.line(frame_slot, [(-w / 2, y), (w / 2, y)], b * 1.25, d))
    for x in (-w / 2, w / 2):
        out.append(S.line(frame_slot, [(x, -h / 2), (x, h / 2)], b * 1.25, d))
    # Subtle vertical grid bars
    n = max(int(round(w / 0.20)), 3)
    for i in range(1, n):
        x = -w / 2 + w * i / n
        out.append(S.line(frame_slot, [(x, -h / 2), (x, h / 2)], b * 0.72, d))
    if motif == "bowl":
        # Cheerful stylized coral bowl + mustard broth arc + steam curls!
        r = min(w, h) * 0.26
        pts_arc = [(math.cos(a) * r, math.sin(a) * r * 0.78 + 0.02) for a in np.linspace(math.pi, math.tau, 12)]
        out.append(S.line("red", pts_arc, b * 1.35, d + 0.006))
        out.append(S.line(accent, [(-r, 0.02), (r, 0.02)], b * 1.15, d + 0.006))
        out.append(S.line(accent, [(-r * 0.52, -r * 0.76), (r * 0.52, -r * 0.76)], b * 1.0, d + 0.006))
        # Chopsticks & tiny steam curls
        out.append(S.line("trim", [(-r * 0.35, 0.07), (r * 0.55, r * 0.85)], b * 0.75, d + 0.008))
        out.append(S.line("trim", [(-r * 0.10, 0.07), (r * 0.70, r * 0.72)], b * 0.75, d + 0.008))
    else:
        # Scalloped cloud motif (bright white-mint + golden center ring!)
        r = min(w, h) * 0.18
        for ox, oy, rr, sl in ((-r * 0.9, -0.02, r * 0.72, frame_slot), (0.0, 0.05, r * 0.92, frame_slot), (r * 0.9, -0.02, r * 0.72, frame_slot)):
            out.append(S.ring2(sl, (ox, oy), rr, b * 0.95, d + 0.005, n=12))
        out.append(S.ring2(accent, (0.0, 0.05), r * 0.42, b * 0.9, d + 0.008, n=10))
    return out


def barred_bright(s, p, u, w, z0=0.70, z1=1.64, motif="bowl", frame_slot="trim", accent="gold"):
    h = Hole(u, w, z0, z1, 0.08, (2, 1), frame_slot)
    return h, hang(p, bright_cloud_noodle_grille(w - 0.04, z1 - z0 - 0.04, frame_slot, accent, motif), u, (z0 + z1) / 2)


def big_lantern_pendant(z_bot=1.32, r=0.21, slot="red", cap_slot="gold"):
    """Plump glowing Taiwanese renovated round paper lantern lamp (圓形大燈籠燈)!"""
    h = r * 1.48
    out = [
        S.lathe(slot, [(r * 0.36, h), (r * 0.78, h * 0.88), (r * 1.0, h * 0.52), (r * 0.78, h * 0.14), (r * 0.36, 0.0)], 22, (0, 0, z_bot), mix=lambda v: 0.18 * smoothstep(z_bot + h * 0.5, z_bot, v[:, 2])),
        # Warm glowing horizontal belly band
        S.lathe("bulb", [(r * 1.015, h * 0.60), (r * 1.015, h * 0.44)], 22, (0, 0, z_bot), mix=0.0),
        S.lathe(cap_slot, [(0, h + 0.025), (r * 0.42, h + 0.022), (r * 0.42, h - 0.015)], 18, (0, 0, z_bot)),
        S.lathe(cap_slot, [(r * 0.42, 0.015), (r * 0.38, -0.020), (0, -0.024)], 18, (0, 0, z_bot)),
        post(cap_slot, (0, 0, z_bot - 0.02), (0, 0, z_bot - 0.14), 0.014, 0.022, 8, k=2),
        post("woodDark", (0, 0, z_bot + h), (0, 0, z_bot + h + 0.58), 0.008, 0.008, 8, k=2),
    ]
    return out


def wall_arrow_plaque(direction="up", slot="red"):
    """Big unmistakable glowing UP (↑) or DOWN (↓) directional plaque for dumbwaiter / stairs!"""
    s_dir = 1.0 if direction == "up" else -1.0
    out = [
        *B2.wbox_b("trim", 0.34, 0.36, 0.032, 0, 0, 0.016, 0.04),
        *B2.wbox(slot, 0.28, 0.30, 0.016, 0, 0, 0.030, 0.04),
        # Thick white/mustard chevron shaft & arrowhead in XY plane (flat on wall!)
        *B2.wbox("bulb", 0.068, 0.14, 0.022, 0, -s_dir * 0.042, 0.038, 0.0),
        cap("bulb", [(-0.11, s_dir * 0.00, 0.049), (0.11, s_dir * 0.00, 0.049), (0.0, s_dir * 0.125, 0.049)] if s_dir > 0 else [(0.11, 0.0, 0.049), (-0.11, 0.0, 0.049), (0.0, -0.125, 0.049)], (0, 0, 1), 0.0),
    ]
    return out


def dumbwaiter_new(s, x0, x1, z_wall, direction="up", full_height=True):
    """Bright mint-steel & honey-oak dumbwaiter lift (VV) with clear UP ↑ (1F) / DOWN ↓ (2F) sign!"""
    a, b = s.xy(x0, z_wall), s.xy(x1, z_wall)
    cx = (a[0] + b[0]) / 2.0
    cy = a[1]
    w = abs(b[0] - a[0]) - 0.08
    h = 1.24 if full_height else 0.72
    d = 0.22
    sill_z = 0.44 if full_height else 0.32
    accent = "red" if direction == "up" else "water"
    out = [
        *B2.wbox_b("wood", w + 0.18, d + 0.08, 0.08, cx, cy, 0.04, 0.08),
        *B2.wbox_b("wainDeep", 0.09, d + 0.07, h, cx - w / 2 - 0.03, cy, h / 2, 0.10),
        *B2.wbox_b("wainDeep", 0.09, d + 0.07, h, cx + w / 2 + 0.03, cy, h / 2, 0.10),
        *B2.wbox_b("wood", w + 0.22, d + 0.10, 0.10, cx, cy, h + 0.02, 0.08),
        *B2.wbox_b("slate", w - 0.04, 0.05, h - 0.06, cx, cy + 0.04, h / 2, 0.25),
        *B2.wbox_b("metal", w - 0.06, 0.03, (h - sill_z) * 0.38, cx, cy - 0.01, h - 0.03 - (h - sill_z) * 0.19, 0.06),
        *B2.wbox_b("metal", w + 0.06, d + 0.16, 0.045, cx, cy - 0.02, sill_z, 0.05),
        *B2.wbox_b("woodPale", w - 0.18, 0.18, 0.026, cx, cy + 0.01, sill_z + 0.030, 0.06),
        post("iron", (cx - 0.16, cy + 0.01, sill_z + 0.04), (cx - 0.16, cy + 0.01, h - 0.04), 0.010, 0.010, 8, k=2),
        post("iron", (cx + 0.16, cy + 0.01, sill_z + 0.04), (cx + 0.16, cy + 0.01, h - 0.04), 0.010, 0.010, 8, k=2),
    ]
    # Prominent front-facing UP / DOWN arrow plaque right on the dumbwaiter header!
    plaque = move(wall_arrow_plaque(direction, accent), B2.rot_x(90), (cx, cy - d / 2 - 0.06, h + 0.22 if not full_height else h + 0.20))
    # Rotate arrow plaque to face -Y (camera): rot_x(90) maps +Z -> -Y and +Y -> +Z!
    out += plaque
    # Brass call bell
    out.append(S.blob("gold", (cx - w / 2 - 0.02, cy - 0.04, sill_z + 0.06), (0.038, 0.038, 0.030), 12, 8, low=-0.4, mix=0.02))
    s.solid += out


# ------------------------------------------------------------------ 1-5 Hero: Mosaic Noodle Bowl Mural!
def noodle_bowl_mosaic_mural(w=3.20, h=1.22):
    """flat-on-wall HERO for 1-5: Giant colorful mosaic ceramic-tile noodle bowl mural!"""
    out = [
        # Outer mustard-gold & cream frame border
        *B2.wbox_b("gold", w + 0.10, h + 0.10, 0.024, 0, 0, 0.012, 0.05),
        *B2.wbox_b("trim", w, h, 0.028, 0, 0, 0.016, 0.03),
    ]
    # Background mosaic tile checkerboard (soft cream & pale mint — bright cheerful frame!)
    nx, ny = 16, 6
    tw, th = (w - 0.14) / nx, (h - 0.14) / ny
    for j in range(ny):
        for i in range(nx):
            mx = -w / 2 + 0.07 + (i + 0.5) * tw
            my = -h / 2 + 0.07 + (j + 0.5) * th
            sl = "wainB" if (i + j) % 2 == 0 else "trim"
            if j == 0 or j == ny - 1 or i == 0 or i == nx - 1:
                sl = "red" if (i + j) % 2 == 0 else "gold"
            out += B2.wbox(sl, tw - 0.010, th - 0.010, 0.008, mx, my, 0.031, 0.04)
    z = 0.038
    # Giant ceramic noodle bowl centered!
    rb = 0.54
    # Deep teal/turquoise ribbed ceramic bowl semicircle + foot base
    pts_b = [(math.cos(a) * rb, math.sin(a) * rb * 0.66 - 0.02) for a in np.linspace(math.pi, math.tau, 20)]
    out.append(cap("water", [(x, y, z + 0.004) for x, y in pts_b], (0, 0, 1), 0.04))
    out.append(S.line("red", pts_b, 0.038, z + 0.008))
    out += B2.wbox("trim", rb * 2.04, 0.052, 0.016, 0, -0.02, z + 0.010, 0.02)
    out += B2.wbox("waterDeep", rb * 0.85, 0.072, 0.014, 0, -rb * 0.68, z + 0.008, 0.06)
    # Coral wave decorative stripe across middle of bowl
    wave = [(x, -0.19 + 0.032 * math.sin(x * 16.0)) for x in np.linspace(-rb * 0.72, rb * 0.72, 16)]
    out.append(S.line("red", wave, 0.024, z + 0.012))
    # Sunny golden broth oval!
    pts_br = [(math.cos(a) * rb * 0.90, math.sin(a) * 0.14 + 0.04) for a in np.linspace(0, math.tau, 24)]
    out.append(cap("gold", [(x, y, z + 0.006) for x, y in pts_br], (0, 0, 1), 0.02))
    # Wavy cream noodle strands rising playfully!
    for ox in (-0.22, 0.0, 0.22):
        n_pts = [(ox + 0.05 * math.sin(t * 7.0), 0.06 + t * 0.30) for t in np.linspace(0, 1, 10)]
        out.append(S.line("petalB", n_pts, 0.028, z + 0.012))
    # Cute giant chopsticks diagonal + soft boiled egg half + scallions!
    out.append(S.line("woodDark", [(-0.08, 0.10), (0.86, 0.44)], 0.028, z + 0.018))
    out.append(S.line("woodDark", [(0.04, 0.04), (0.92, 0.36)], 0.028, z + 0.018))
    out.append(S.dot("trim", (-0.28, 0.10), 0.11, z + 0.015, 16, 0.01))
    out.append(S.dot("red", (-0.28, 0.10), 0.065, z + 0.018, 14, 0.02))
    for sx, sy in ((-0.08, 0.08), (0.14, 0.12), (0.30, 0.06)):
        out.append(S.dot("leaf", (sx, sy), 0.036, z + 0.016, 10, 0.02))
    # Whimsical side steam cloud curls!
    for sx_c, sy_c in ((-0.92, 0.08), (1.06, 0.10)):
        out.append(S.ring2("trim", (sx_c, sy_c), 0.11, 0.026, z + 0.012, n=12))
        out.append(S.ring2("gold", (sx_c + (0.08 if sx_c < 0 else -0.08), sy_c + 0.14), 0.07, 0.022, z + 0.012, n=10))
    return out


# ------------------------------------------------------------------ 1-5 Split Stairs (SEPARATE 1F UP vs 2F DOWN!)
def stairs_1f_up(s, x0=11.06, x1=14.94, z_front=7.78, z_back=5.55, n=10, h_top=1.56):
    """1F BACK WALL STAIRCASE (XXXX at r7):
    Climbs UP and BACKWARD INTO the wall (2 cells deep behind r7!).
    Front tread risers face STRAIGHT AT THE CAMERA with glowing warm 2F sunlight at top!
    """
    ax_L, ay_F = s.xy(x0, z_front)
    ax_R, ay_B = s.xy(x1, z_back)
    # Note: ay_B > ay_F in Blender Y-up
    dy = (ay_B - ay_F) / n
    # Bright glowing recessed stairwell enclosure walls + ceiling light behind r7!
    s.solid.append(S.quad("wainB", [(ax_L - 0.02, ay_F, 0.0), (ax_L - 0.02, ay_B, 0.0), (ax_L - 0.02, ay_B, 2.30), (ax_L - 0.02, ay_F, 2.30)], (1, 0, 0), 0.08))
    s.solid.append(S.quad("wainB", [(ax_R + 0.02, ay_B, 0.0), (ax_R + 0.02, ay_F, 0.0), (ax_R + 0.02, ay_F, 2.30), (ax_R + 0.02, ay_B, 2.30)], (-1, 0, 0), 0.08))
    # Bright golden-cream 2F light pouring down from the back doorway!
    s.solid.append(S.quad("bulb", [(ax_L - 0.02, ay_B, h_top - 0.05), (ax_R + 0.02, ay_B, h_top - 0.05), (ax_R + 0.02, ay_B, 2.30), (ax_L - 0.02, ay_B, 2.30)], (0, -1, 0), 0.0))
    s.solid.append(S.quad("trim", [(ax_L - 0.02, ay_F, 2.28), (ax_R + 0.02, ay_F, 2.28), (ax_R + 0.02, ay_B, 2.28), (ax_L - 0.02, ay_B, 2.28)], (0, 0, -1), 0.0))
    # Treads climbing UP & BACK — front risers face straight at camera (-Y)!
    for i in range(n):
        ty0 = ay_F + i * dy
        ty1 = ty0 + dy
        h = h_top * (i + 1) / n
        h_prev = h_top * i / n
        # Honey-oak tread top
        s.solid.append(S.quad("woodPale" if i % 2 == 0 else "wood", [(ax_L, ty0, h), (ax_R, ty0, h), (ax_R, ty1, h), (ax_L, ty1, h)], (0, 0, 1), 0.04))
        # Bright crisp cream/mint vertical riser facing camera!
        s.solid.append(S.quad("trim" if i % 2 == 0 else "wainB", [(ax_L, ty0, h_prev), (ax_R, ty0, h_prev), (ax_R, ty0, h), (ax_L, ty0, h)], (0, -1, 0), 0.04))
        # Coral & mustard anti-slip front lip nosing!
        s.solid.append(S.quad("red" if i % 2 == 0 else "gold", [(ax_L, ty0 - 0.008, h - 0.026), (ax_R, ty0 - 0.008, h - 0.026), (ax_R, ty0 - 0.008, h + 0.004), (ax_L, ty0 - 0.008, h + 0.004)], (0, -1, 0), 0.02))
        s.solid.append(S.quad("red" if i % 2 == 0 else "gold", [(ax_L, ty0 - 0.008, h + 0.004), (ax_R, ty0 - 0.008, h + 0.004), (ax_R, ty0 + 0.024, h + 0.004), (ax_L, ty0 + 0.024, h + 0.004)], (0, 0, 1), 0.02))
    # Top 2F landing slab glowing warm
    s.solid.append(S.quad("bulb", [(ax_L, ay_B - 0.16, h_top + 0.004), (ax_R, ay_B - 0.16, h_top + 0.004), (ax_R, ay_B + 0.30, h_top + 0.004), (ax_L, ay_B + 0.30, h_top + 0.004)], (0, 0, 1), 0.0))
    # Sloped handrails & coral balusters on BOTH sides!
    for x_r in (ax_L + 0.045, ax_R - 0.045):
        s.solid.append(post("red", (x_r, ay_F - 0.02, 0.56), (x_r, ay_B, h_top + 0.50), 0.030, 0.030, 12, k=2, mix=0.05))
        for i in range(0, n, 1):
            by = ay_F + (i + 0.5) * dy
            bh = h_top * (i + 1) / n
            s.solid.append(post("trim", (x_r, by, bh), (x_r, by, bh + 0.44), 0.016, 0.016, 8, k=2, mix=0.04))
        # Cute front newel post with mustard sphere finial
        s.solid += move(slab("wood", rect(0.095, 0.095, 0.015, 1), 0.0, 0.62, 0.012), t=(x_r, ay_F - 0.03, 0.0))
        s.solid.append(S.blob("gold", (x_r, ay_F - 0.03, 0.665), (0.048, 0.048, 0.044), 12, 8, low=-0.6, mix=0.02))
    # Prominent UP arrow sign mounted beside stair entrance!
    s.solid += move(wall_arrow_plaque("up", "red"), B2.rot_x(90), (ax_L - 0.24, ay_F + 0.58, 1.48))


def stairs_2f_down(s, x0=11.02, x1=14.98, z_back=6.88, z_front=8.52, n=9, h_drop=-1.36):
    """2F FRONT EDGE STAIRWELL OPENING (XXXX at r7):
    Actual VOID cutout in 2F floor! Steps descend DOWNWARD & TOWARD THE CAMERA,
    revealing bright 1F mint/cream floor & warm amber glow below!
    Left & right railings; NORTH interior side stays COMPLETELY OPEN to walk down!
    """
    ax_L, ay_B = s.xy(x0, z_back)
    ax_R, ay_F = s.xy(x1, z_front)
    dy = (ay_B - ay_F) / n
    # Bright 1F floor visible deep BELOW the stairwell opening!
    s.solid.append(S.quad("tileB", [(ax_L - 0.05, ay_F - 0.25, h_drop), (ax_R + 0.05, ay_F - 0.25, h_drop), (ax_R + 0.05, ay_B + 0.05, h_drop), (ax_L - 0.05, ay_B + 0.05, h_drop)], (0, 0, 1), 0.04))
    # Soft warm glowing light pool from 1F kitchen/dining right inside opening!
    s.solid.append(S.quad("bulb", [(ax_L + 0.12, ay_F - 0.12, h_drop + 0.008), (ax_R - 0.12, ay_F - 0.12, h_drop + 0.008), (ax_R - 0.12, ay_B - 0.12, h_drop + 0.008), (ax_L + 0.12, ay_B - 0.12, h_drop + 0.008)], (0, 0, 1), 0.0))
    # Clean stairwell concrete/mint side pit walls (down to 1F floor!)
    s.solid.append(S.quad("wainB", [(ax_L, ay_F, h_drop), (ax_L, ay_B, h_drop), (ax_L, ay_B, 0.0), (ax_L, ay_F, 0.0)], (1, 0, 0), 0.08))
    s.solid.append(S.quad("wainB", [(ax_R, ay_B, h_drop), (ax_R, ay_F, h_drop), (ax_R, ay_F, 0.0), (ax_R, ay_B, 0.0)], (-1, 0, 0), 0.08))
    # Open top threshold honey-oak nosing bar on 2F side (INVITES players to walk down!)
    s.solid += B2.wbox_b("wood", ax_R - ax_L + 0.08, 0.14, 0.025, (ax_L + ax_R) / 2, ay_B + 0.05, 0.012, 0.04)
    # Subtle glowing downward floor mat chevron right inside 2F entrance!
    cx_m = (ax_L + ax_R) / 2
    s.solid.append(S.quad("red", [(cx_m - 0.34, ay_B + 0.14, 0.006), (cx_m + 0.34, ay_B + 0.14, 0.006), (cx_m + 0.34, ay_B + 0.42, 0.006), (cx_m - 0.34, ay_B + 0.42, 0.006)], (0, 0, 1), 0.0))
    s.solid.append(cap("bulb", [(cx_m + 0.16, ay_B + 0.34, 0.012), (cx_m - 0.16, ay_B + 0.34, 0.012), (cx_m, ay_B + 0.18, 0.012)], (0, 0, 1), 0.0))

    # Descending treads stepping DOWN toward camera!
    for i in range(n):
        ty_hi = ay_B - i * dy
        ty_lo = ty_hi - dy
        h = h_drop * (i + 1) / n
        h_prev = h_drop * i / n
        s.solid.append(S.quad("woodPale" if i % 2 == 0 else "wood", [(ax_L, ty_lo, h), (ax_R, ty_lo, h), (ax_R, ty_hi, h), (ax_L, ty_hi, h)], (0, 0, 1), 0.05))
        # Vertical riser stepping down facing camera (-Y)
        s.solid.append(S.quad("wainB" if i % 2 == 0 else "trim", [(ax_L, ty_hi, h), (ax_R, ty_hi, h), (ax_R, ty_hi, h_prev), (ax_L, ty_hi, h_prev)], (0, -1, 0), 0.05))
        # Coral edge strip emphasizing each downward step
        s.solid.append(S.quad("red" if i % 2 == 0 else "gold", [(ax_L, ty_lo, h + 0.004), (ax_R, ty_lo, h + 0.004), (ax_R, ty_lo + 0.032, h + 0.004), (ax_L, ty_lo + 0.032, h + 0.004)], (0, 0, 1), 0.02))

    # Left & right coral railings + cream balusters framing the void (north side OPEN!)
    for x_r in (ax_L - 0.02, ax_R + 0.02):
        # Upper edge guardrail running back along pit lip + sloped rail diving downward!
        s.solid.append(post("red", (x_r, ay_B, 0.44), (x_r, ay_F, 0.44), 0.026, 0.026, 10, k=2, mix=0.04))
        s.solid.append(post("wood", (x_r, ay_B, 0.40), (x_r, ay_F, h_drop + 0.56), 0.024, 0.024, 10, k=2, mix=0.05))
        for j in range(6):
            by = ay_B - j * (ay_B - ay_F) / 5.0
            s.solid.append(post("trim", (x_r, by, 0.0), (x_r, by, 0.44), 0.015, 0.015, 8, k=2, mix=0.04))
        for py_n in (ay_B, ay_F):
            s.solid += move(slab("wood", rect(0.088, 0.088, 0.014, 1), 0.0, 0.50, 0.012), t=(x_r, py_n, 0.0))
            s.solid.append(S.blob("gold", (x_r, py_n, 0.545), (0.044, 0.044, 0.040), 12, 8, low=-0.6, mix=0.02))


# ------------------------------------------------------------------ 1-5 Exteriors (SEPARATE 1F alley vs 2F sky/rooftops!)
def exterior_1f_alley_15(s):
    """Bright sunny renovated Taiwanese alley around 1F (x=0..16, z=7..14)."""
    z = -0.009
    out = lambda parts, x, zz, h=z, yaw=0: s.put(parts, x, zz, h, yaw, "out")
    s.out.append(ground(s, "road", [(-9, 1), (25, 1), (25, 22), (-9, 22)], z - 0.004, mix=0.06))
    # Bright sunny sidewalks left, right, and front
    s.out += slabs(s, [(-1.3, 15.6), (-1.3, 6.2)], 0.90, z + 0.002, 0.60, slots=("pave", "trim"), seed=11, off=-0.90)
    s.out += slabs(s, [(17.3, 6.2), (17.3, 15.6)], 0.90, z + 0.002, 0.60, slots=("pave", "trim"), seed=12, off=-0.90)
    s.out += slabs(s, [(-4.0, 15.6), (20.0, 15.6)], 1.0, z + 0.002, 0.62, slots=("pave", "trim"), seed=13)
    # Cute renovated neighboring alley shops (mint / cream / peach / coral roofs!)
    for i, (zz, w, h, c, r) in enumerate(((8.4, 2.5, 1.08, "wainB", "brick"), (11.6, 2.6, 1.18, "trim", "water"), (14.4, 2.2, 1.02, "brick", "gold"))):
        out(S.shed(w, 1.65, h, c, r, seed=i + 1), -3.2, zz, z, 90)
        out(S.shed(w, 1.65, 1.14 + (i % 2) * 0.14, ("trim", "wainB", "brick")[i], ("water", "brick", "gold")[i], seed=i + 6), 19.2, zz, z, -90)
    # Street greenery, retro scooter, bicycle, streetlamp, front menu A-frame by E(13,14)!
    for x, zz, yaw, L, sd in ((-0.58, 10.6, 90, 1.5, 1), (16.58, 10.4, -90, 1.5, 2), (7.6, 14.78, 0, 1.1, 3), (15.1, 14.78, 0, 0.85, 4)):
        out(S.pot_row(L, sd), x, zz, z, yaw)
    out(S.moped("water"), -1.12, 13.8, z, 82)
    out(S.bicycle("red"), 16.85, 13.4, z, 98)
    out(S.street_lamp(1.52), 16.3, 14.9, z, 0)
    out(S.easel_2(0.46, 0.30, "bowl"), 12.15, 14.68, z, -12)
    out(S.drink_crates(2, ("water", "gold")), 6.2, 14.68, z, 6)
    out(S.stool_stack(4, "red"), -0.58, 8.2)


def exterior_2f_sky_rooftops_15(s):
    """2F HIGH-ELEVATION VIEW:
    - Clear soft sky-blue sky plane far below & behind 2F!
    - Fluffy sculpted white 3D clouds drifting past!
    - Opposite building upper terracotta/coral tiled rooftops + top edges of vertical shop signs!
    - Delicate sagging black overhead utility wires between rooftops!
    - ZERO sidewalk, ZERO street potted plants, ZERO motorcycles!
    """
    # Expansive sky-blue horizon plane far below floor so windows clearly look out into open sky!
    s.out.append(ground(s, "glass", [(-14, -10), (30, -10), (30, 16), (-14, 16)], -2.4, mix=0.10))
    # Back sky backdrop ribbon behind back window row (z=-4.5)
    sx0, sy0 = s.xy(-12, -3.8)
    sx1, _ = s.xy(28, -3.8)
    s.out.append(S.quad("glass", [(sx0, sy0, -2.4), (sx1, sy0, -2.4), (sx1, sy0, 4.2), (sx0, sy0, 4.2)], (0, -1, 0), 0.15))

    # Fluffy sculpted white clouds drifting behind back & side windows!
    for cx_c, cz_c, ch_c, sc_c in ((2.0, -2.4, 0.4, 1.0), (8.2, -2.7, 0.7, 1.25), (14.4, -2.2, 0.5, 1.05), (-2.6, 2.2, 0.2, 0.9), (18.6, 2.6, 0.3, 0.95), (4.8, 9.6, -1.6, 1.1)):
        px, py = s.xy(cx_c, cz_c)
        for ox, oy, oz, rr in ((-0.35, 0.0, -0.05, 0.34), (0.0, 0.04, 0.12, 0.44), (0.38, -0.02, -0.04, 0.32), (0.16, 0.08, -0.10, 0.30)):
            s.out.append(S.blob("foam", (px + ox * sc_c, py + oy * sc_c, ch_c + oz * sc_c), (rr * sc_c, rr * 0.65 * sc_c, rr * 0.58 * sc_c), 12, 8, low=-0.4, mix=0.0))

    # Opposite building UPPER rooftops ONLY (elevated -1.5m..-0.1m — NO ground or sidewalks!)
    for cx_r, cz_r, w_r, d_r, c_roof, yaw in (
        (-3.2, 1.8, 3.0, 2.2, "brick", 90),
        (-3.2, 5.4, 2.8, 2.2, "water", 90),
        (19.2, 1.8, 3.0, 2.2, "brickB", -90),
        (19.2, 5.4, 2.8, 2.2, "gold", -90),
        (3.0, -2.9, 3.4, 1.8, "brick", 0),
        (9.0, -3.1, 3.6, 1.8, "water", 0),
        (14.5, -2.9, 3.2, 1.8, "brickB", 0),
    ):
        px, py = s.xy(cx_r, cz_r)
        # Just the pitched upper roof deck & ridge peeking cleanly above window sill!
        roof = [
            *B2.wbox_b("trim", w_r, d_r, 0.85, 0, 0, -0.95, 0.06),
            *move(B2.wbox_b(c_roof, w_r + 0.16, d_r * 0.62, 0.10, 0, -d_r * 0.25, -0.36, 0.06), B2.rot_x(20), (0, 0, 0)),
            *move(B2.wbox_b(c_roof, w_r + 0.16, d_r * 0.62, 0.10, 0, d_r * 0.25, -0.36, 0.06), B2.rot_x(-20), (0, 0, 0)),
            *B2.wbox_b("capDeep", w_r + 0.20, 0.16, 0.14, 0, 0, -0.18, 0.08),
        ]
        s.out += move(roof, turn(math.radians(yaw)), (px, py, 0.0))

    # Vintage upper edges of projecting vertical shop signs peeking up beside opposing roofs (pure geometric bars!)
    for sx_s, sz_s, col_s, acc_s in ((-2.05, 3.6, "red", "gold"), (-2.0, 6.2, "water", "trim"), (18.05, 3.5, "gold", "red"), (18.0, 6.1, "red", "trim"), (6.1, -1.9, "water", "gold")):
        px, py = s.xy(sx_s, sz_s)
        s.out += B2.wbox_b(col_s, 0.18, 0.48, 0.96, px, py, 0.12, 0.04)
        s.out += B2.wbox(acc_s, 0.22, 0.34, 0.24, px, py, 0.32, 0.02)
        s.out.append(S.blob("trim", (px, py, -0.12), (0.12, 0.14, 0.14), 10, 6, mix=0.0))

    # Delicate sagging overhead utility wires STRICTLY OUTSIDE behind & beside 2F (never crossing inside!)
    f = lambda x, zz, h: np.array([*s.xy(x, zz), h])
    for a, b, sag in (
        ((-2.2, -1.35, 1.50), (18.2, -1.35, 1.44), 0.24),
        ((-2.2, -2.05, 1.66), (18.2, -2.05, 1.60), 0.26),
        ((-2.2, 1.2, 1.54), (-2.2, 6.4, 1.46), 0.16),
        ((18.2, 1.2, 1.54), (18.2, 6.4, 1.46), 0.16),
    ):
        pa, pb = f(*a), f(*b)
        pts = [pa * (1 - t) + pb * t - np.array([0, 0, sag * 4 * t * (1 - t)]) for t in np.linspace(0, 1, 14)]
        s.out.append(rope("iron", np.array(pts), np.repeat(V(0, 0, 1)[None], len(pts), 0), 0.011, 6, False))


# ------------------------------------------------------------------ 1-5_a (1F, LOWER half rows 7..14!)
def shop_1_5_a():
    """1-5 1F (rows 7..14): cream-white & mint-green renovated alley noodle shop!
    Hero: giant mosaic noodle-bowl mural + big coral lantern lamps!
    Back wall r7: VV(1..2,7) UP arrow dumbwaiter, XXXX(11..14,7) stairs climbing UP & BACK into wall!
    """
    pts = [
        (-0.03, 6.97, 0),    # 0: back wall r7 (x=0..16)
        (16.03, 6.97, 0),    # 1: right wall
        (16.03, 14.03, 0),   # 2: front low wall r14
        (-0.03, 14.03, 0),   # 3: left wall
    ]
    s = Zone("1-5_a", ALLEY, MAP_15, (0, 7, 16, 8), pts, True, PAL_15_NEW)
    s.name, s.hall = "一樓廚房與客席", HALL_15_NEW
    g = s.g
    wall_2mat = dict(low=("board", 0.56), rail="trim", base="trim")

    # Back wall g(0) (r7): full height! Two cutouts: VV dumbwaiter + HUGE arched stairwell XXXX!
    p_b = g(0)
    h_dw = Hole(s.u(p_b, 2.0, 6.97), 2.0 * T - 0.14, 0.04, 1.24, 0.0, glass=False)
    h_st = Hole(s.u(p_b, 13.0, 6.97), 4.0 * T - 0.12, -0.012, 1.96, 0.12, glass=False)
    s.wall(p_b, holes=[h_dw, h_st], **wall_2mat)
    # Framing around stairs + glowing UP doorway
    s.solid += hang(p_b, S.gateway(h_st, "wood"), h_st.u)
    dumbwaiter_new(s, 1.02, 2.98, 7.03, direction="up", full_height=True)
    # HERO: Giant colorful mosaic noodle-bowl mural spanning x=3.2..9.6!
    s.solid += hang(p_b, noodle_bowl_mosaic_mural(3.25, 1.18), s.u(p_b, 6.6, 6.97), 1.32, d=0.025)
    # Left back cluster: herb/spice shelf + red diamond charm over (0,7)
    s.solid += hang(p_b, S.red_diamond(0.16), s.u(p_b, 0.52, 6.97), 1.38, d=0.022)
    s.solid += hang(p_b, S.shelf(0.60, [(-0.18, S.jar(0.04, 0.09, fill="red")), (0.0, S.jar(0.04, 0.08, fill="gold")), (0.18, S.bowls(4, 0.05, "water"))]), s.u(p_b, 0.55, 6.97), 0.90)
    # Right back cluster by stairs: framed menu board + big round coral lanterns!
    s.solid += hang(p_b, S.menu_strips(4, 4, 0.42), s.u(p_b, 15.45, 6.97), 1.18, d=0.022)
    for xl, zl in ((4.0, 7.45), (6.6, 7.48), (9.2, 7.45)):
        s.put(big_lantern_pendant(1.36, 0.21, "red" if xl != 6.6 else "gold"), xl, zl, 0.0)

    # Right wall g(1): mint wainscot + cream plaster + bright cloud window + clustered menus/clock/art + sconce!
    p_r = g(1)
    hr, grr = barred_bright(s, p_r, s.u(p_r, 16.03, 10.6), 1.24, motif="cloud", frame_slot="trim", accent="gold")
    s.wall(p_r, holes=[hr], **wall_2mat)
    s.solid += grr
    s.solid += hang(p_r, S.menu_strips(6, 2, 0.44), s.u(p_r, 16.03, 8.65), 1.22, d=0.022)
    s.solid += hang(p_r, S.clock(0.16), s.u(p_r, 16.03, 12.2), 1.38, d=0.022)
    s.solid += hang(p_r, S.picture(0.32, 0.26, 1), s.u(p_r, 16.03, 12.9), 1.06, d=0.022)
    s.solid += hang(p_r, S.calendar(0.24, 0.34), s.u(p_r, 16.03, 13.5), 1.12, d=0.022)
    s.put(big_lantern_pendant(1.34, 0.16, "red"), 15.5, 11.4, 0.0)

    # Left wall g(3): mint tile + cream plaster + bright bowl window + coral exhaust hood + clustered shelves/tools/fan!
    p_l = g(3)
    hl, grl = barred_bright(s, p_l, s.u(p_l, -0.03, 9.6), 1.20, motif="bowl", frame_slot="trim", accent="gold")
    s.wall(p_l, holes=[hl], **wall_2mat)
    s.solid += grl
    s.solid += hang(p_l, S.hood(2.35, 0.62, 0.38), s.u(p_l, -0.03, 12.1), 1.24)
    s.solid += hang(p_l, S.noodles_hung(1.06), s.u(p_l, -0.03, 8.3), 1.26, d=0.022)
    s.solid += hang(p_l, S.rail(0.76, [(-0.26, S.tool("ladle")), (0.0, S.tool("turner", 0.24)), (0.26, S.tool("whisk", 0.24))]), s.u(p_l, -0.03, 10.65), 1.12, d=0.022)
    s.solid += hang(p_l, S.wall_fan(0.16), s.u(p_l, -0.03, 13.6), 1.24, d=0.022)
    s.put(big_lantern_pendant(1.36, 0.15, "gold"), 0.45, 9.4, 0.0)

    # Front low wall g(2) (r14): low cream/mint scalloped wall, wide welcoming E(13,14) mat + coral awning!
    p_f = g(2)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="cap")
    s.clad([p_f], 0.0, LOW - 0.01, "tile", seed=15, slot="mortar")
    # Welcoming coral entry mat + subtle doorway floor trim at E(13,14)
    ex, ey = s.xy(13.5, 13.92)
    s.solid += B2.wbox_b("red", 0.96, 0.48, 0.018, ex, ey, 0.009, 0.04)
    s.solid += B2.wbox("trim", 0.80, 0.34, 0.022, ex, ey, 0.010, 0.02)
    s.solid += hang(p_f, S.awning(1.24, 0.34, 0.14, 9, ("red", "trim", "gold", "trim")), s.u(p_f, 13.5, 14.03), 0.38, -0.22)

    s.band([p_b, p_r, p_l], 1.88, "wood")
    q_end = 0.080 / T
    ends(s, ((-0.03 - q_end, 14.03 + q_end), (16.03 + q_end, 14.03 + q_end)))

    # --- Connected rounded honey-oak/mint counters (EMPTY tops!) ---
    # Back counter WBD(3..6, 8..9)
    s.bench(3, 8, 6, 9, "", "blrt", r=0.05, cross=2)
    # Pass counters along x=7: (7,8), (7,10..12), (7,13)
    s.bench(7, 8, 8, 9, "", "blr", r=0.06)
    s.bench(7, 10, 8, 12, "", "blr", r=0.06, cross=2)
    s.bench(7, 13, 8, 14, "", "blr", r=0.06)
    # Islands CS(3..5, 10..11) and SC(3..5, 12..13)
    s.bench(3, 10, 5, 11, "", "blrt", r=0.07, cross=2)
    s.bench(3, 12, 5, 13, "", "blrt", r=0.07, cross=2)
    # Left kitchen wall run C,5,S,4,S at (0..1, 9..14) — T(0,8) left clear for trash bin!
    s.bench(0, 9, 1, 14, "l", "r", r=0.05, cross=3)
    # Front counter run 1C2S3 at (1..6, 14..15) and L(10..11, 14..15)
    s.bench(1, 14, 6, 15, "b", "t", r=0.04, cross=3)
    s.bench(10, 14, 11, 15, "b", "t", r=0.05)

    # --- Corner handling (NO dark slabs!) ---
    # Light-oak slatted supply pallet at U(15,9)
    s.step([(15.0, 9.0, 0), (16.02, 9.0, 0), (16.02, 10.0, 0), (15.0, 10.0, 0)], 0.06, "wood", "woodPale", 0.06)
    # Corners: steamer stack #(0,14), umbrella stand & leafy pot #(15,14), cute low cabinet #(15,8)
    s.put(S.steamers(4, 0.175), 0.48, 13.52, 0.0)
    s.put(S.pot_plant("leafy", 1.15, 3), 15.52, 13.55, 0.0)
    s.put(S.umbrella_stand(), 14.95, 13.65, 0.0)
    s.put([*B2.wbox_b("wain", 0.56, 0.44, 0.46, 0, 0, 0.23, 0.06), *B2.wbox("woodPale", 0.62, 0.50, 0.04, 0, 0, 0.47, 0.04), *S.pickle_jar("pot", 0.075, 0.17)], 15.52, 8.38, 0.0)

    # --- Separate UPWARD staircase XXXX(11..14, 7) climbing BACK INTO the wall! ---
    stairs_1f_up(s, 11.06, 14.94, 7.72, 5.50, n=10, h_top=1.54)

    # --- Bright continuous floors (ZERO dividers, ZERO borders!) ---
    draw_terrazzo_floor(s, 0.0, 7.0, 8.0, 14.0, base_slot="tile", chips=("wain", "gold", "red", "metalDark"), n_chips=320, seed=151)
    S.flower_tiles(s, [(c, r) for r in range(7, 14) for c in range(8, 16)], z=0.0005, slots=("pave", "paveB", "line"))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0.0, 7.0), (16.0, 7.0), (16.0, 14.0), (0.0, 14.0))]), -0.0075))

    exterior_1f_alley_15(s)
    s.floor = []
    return s


# ------------------------------------------------------------------ 1-5_b (2F, UPPER half rows 0..7!)
def shop_1_5_b():
    """1-5 2F (rows 0..7): bright airy private dining room with panoramic sky windows,
    small balcony, opposing rooftops + sign tops + power wires + clouds outside!
    Front edge r7: actual VOID floor opening for DOWNWARD stairs XXXX(11..14,7) + VV(1..2,7) DOWN arrow!
    """
    pts = [
        (-0.03, -0.03, 0),   # 0: back wall r0 (panoramic windows + small balcony!)
        (16.03, -0.03, 0),   # 1: right wall
        (16.03, 7.03, 0),    # 2: front parapet edge r7
        (-0.03, 7.03, 0),    # 3: left wall
    ]
    s = Zone("1-5_b", ALLEY, MAP_15, (0, 0, 16, 8), pts, True, PAL_15_NEW)
    s.name, s.hall = "二樓包廂", HALL_15_NEW
    g = s.g
    wall_2mat = dict(low=("board", 0.56), rail="trim", base="trim")

    # Back wall g(0) (r0): big panoramic sky-view windows + small projecting coral-rail balcony!
    p_b = g(0)
    hw1, gr1 = barred_bright(s, p_b, s.u(p_b, 2.8, -0.03), 1.48, z0=0.58, z1=1.68, motif="cloud", frame_slot="trim", accent="gold")
    hw2, gr2 = barred_bright(s, p_b, s.u(p_b, 7.8, -0.03), 2.55, z0=0.50, z1=1.74, motif="bowl", frame_slot="trim", accent="gold")
    hw3, gr3 = barred_bright(s, p_b, s.u(p_b, 13.0, -0.03), 1.48, z0=0.58, z1=1.68, motif="cloud", frame_slot="trim", accent="gold")
    s.wall(p_b, holes=[hw1, hw2, hw3], **wall_2mat)
    s.solid += gr1 + gr2 + gr3
    # Back wall decor between windows (ZERO 3 consecutive empty cells!)
    s.solid += hang(p_b, S.menu_strips(5, 3, 0.42), s.u(p_b, 0.85, -0.03), 1.24, d=0.022)
    s.solid += hang(p_b, S.clock(0.16), s.u(p_b, 5.1, -0.03), 1.46, d=0.022)
    s.solid += hang(p_b, S.picture(0.32, 0.26, 2), s.u(p_b, 5.1, -0.03), 1.05, d=0.022)
    s.solid += hang(p_b, S.picture(0.32, 0.26, 0), s.u(p_b, 10.6, -0.03), 1.38, d=0.022)
    s.solid += hang(p_b, S.calendar(0.24, 0.34), s.u(p_b, 10.6, -0.03), 0.96, d=0.022)
    s.solid += hang(p_b, S.red_diamond(0.16), s.u(p_b, 15.1, -0.03), 1.38, d=0.022)
    # Cheerful coral & mustard round lantern pendants flanking windows (never blocking window view!)
    for xl in (4.9, 10.6, 14.9):
        s.put(big_lantern_pendant(1.42, 0.17, "red" if xl != 10.6 else "gold"), xl, 0.48, 0.0)
    # Small projecting wooden balcony right outside central panoramic window (5.6..10.0, -0.8)!
    bx0, by_in = s.xy(5.6, -0.08)
    bx1, by_out = s.xy(10.0, -0.92)
    s.out += B2.wbox_b("woodPale", bx1 - bx0, by_out - by_in, 0.12, (bx0 + bx1) / 2, (by_in + by_out) / 2, 0.42, 0.06)
    s.out.append(post("red", (bx0 + 0.06, by_out - 0.06, 0.96), (bx1 - 0.06, by_out - 0.06, 0.96), 0.026, 0.026, 10, k=2))
    for k in range(11):
        rx = bx0 + 0.08 + (bx1 - bx0 - 0.16) * k / 10.0
        s.out.append(post("trim", (rx, by_out - 0.06, 0.46), (rx, by_out - 0.06, 0.96), 0.014, 0.014, 8, k=2))
    for px_p in (6.4, 9.2):
        s.put(S.pot_plant("leafy", 0.72, 2), px_p, -0.55, 0.48, 0, "out")

    # Right wall g(1): sky-view cloud window + framed pastel trio + wall fan + coral sconce!
    p_r = g(1)
    hr, grr = barred_bright(s, p_r, s.u(p_r, 16.03, 2.8), 1.32, z0=0.58, z1=1.66, motif="cloud", frame_slot="trim", accent="gold")
    s.wall(p_r, holes=[hr], **wall_2mat)
    s.solid += grr
    for k, (zr, hh) in enumerate(((1.15, 1.32), (4.35, 1.34), (5.35, 1.18))):
        s.solid += hang(p_r, S.picture(0.30, 0.24, k % 3), s.u(p_r, 16.03, zr), hh, d=0.022)
    s.solid += hang(p_r, S.wall_fan(0.16), s.u(p_r, 16.03, 6.2), 1.24, d=0.022)
    s.put(big_lantern_pendant(1.36, 0.15, "red"), 15.5, 4.2, 0.0)

    # Left wall g(3): sky-view bowl window + menu cluster + coral diamond + sconce!
    p_l = g(3)
    hl, grl = barred_bright(s, p_l, s.u(p_l, -0.03, 2.4), 1.24, z0=0.58, z1=1.66, motif="bowl", frame_slot="trim", accent="gold")
    s.wall(p_l, holes=[hl], **wall_2mat)
    s.solid += grl
    s.solid += hang(p_l, S.menu_strips(5, 5, 0.42), s.u(p_l, -0.03, 4.4), 1.22, d=0.022)
    s.solid += hang(p_l, S.red_diamond(0.16), s.u(p_l, -0.03, 5.9), 1.34, d=0.022)
    s.put(big_lantern_pendant(1.36, 0.15, "gold"), 0.45, 3.8, 0.0)

    # Front parapet edge r7 (女兒牆): low cream/mint parapet left of stairwell (0..11) & right corner (15..16)!
    # Leave x=11..15 COMPLETELY OPEN for descending stairs!
    p_par = Line(np.array([*s.xy(11.0, 7.03)]), np.array([*s.xy(-0.03, 7.03)]))
    s.wall(p_par, None, base=False, outer="wain", tall=0.34, coping="cap")
    s.clad([p_par], 0.0, 0.32, "tile", seed=17, slot="mortar")
    # Cute coral balcony railing bar + tiny flower planter boxes along front parapet!
    pa0, pa_y = s.xy(3.15, 7.03)
    pa1, _ = s.xy(10.85, 7.03)
    s.solid.append(post("red", (pa0, pa_y, 0.48), (pa1, pa_y, 0.48), 0.020, 0.020, 8, k=2))
    for px_f in (4.5, 6.8, 9.2):
        fx, fy = s.xy(px_f, 7.06)
        s.solid += B2.wbox_b("pot", 0.56, 0.22, 0.18, fx, fy, 0.42, 0.04)
        for ox in (-0.16, 0.0, 0.16):
            s.solid.append(S.blob("leaf" if ox == 0 else "leafB", (fx + ox, fy, 0.54), (0.095, 0.09, 0.075), 10, 8, low=-0.3, mix=0.04))
            s.solid.append(S.blob("petalA" if ox < 0 else "gold", (fx + ox, fy, 0.60), (0.045, 0.045, 0.038), 8, 6, mix=0.0))

    p_par_r = Line(np.array([*s.xy(16.03, 7.03)]), np.array([*s.xy(15.0, 7.03)]))
    s.wall(p_par_r, None, base=False, outer="wain", tall=0.34, coping="cap")

    s.band([p_b, p_r, p_l], 1.88, "wood")
    q_end = 0.080 / T
    ends(s, ((-0.03 - q_end, 7.03 + q_end), (16.03 + q_end, 7.03 + q_end)))

    # --- Dumbwaiter VV(1..2, 7) with clear DOWN ↓ arrow + Descending Stairwell XXXX(11..14, 7)! ---
    dumbwaiter_new(s, 1.02, 2.98, 7.03, direction="down", full_height=False)
    stairs_2f_down(s, 11.02, 14.98, 6.86, 8.54, n=9, h_drop=-1.36)

    # --- Connected rounded honey-oak/mint counters (EMPTY tops!) ---
    s.bench(0, 3, 1, 4, "l", "r", r=0.05)    # C(0,3)
    s.bench(0, 5, 1, 6, "l", "r", r=0.05)    # C(0,5)
    s.bench(15, 5, 16, 6, "r", "l", r=0.05)  # L(15,5)

    # --- Bright slatted light-oak supply platforms U(2,1), U(4,1), U(15,1) (NO dark slabs!) ---
    for ux in (2, 4, 15):
        s.step([(ux, 1.0, 0), (ux + 1.0, 1.0, 0), (ux + 1.0, 2.0, 0), (ux, 2.0, 0)], 0.06, "wood", "woodPale", 0.06)

    # --- Corner handling (NO empty dark corners!) ---
    # (0,1) cream-mint storage cupboard + umbrella stand
    s.put([*B2.wbox_b("wain", 0.62, 0.48, 0.72, 0, 0, 0.36, 0.06), *B2.wbox("woodPale", 0.66, 0.52, 0.04, 0, 0, 0.73, 0.04), *B2.wbox("cabDoor", 0.52, 0.04, 0.52, 0, -0.24, 0.36, 0.04)], 0.50, 1.38, 0.0)
    s.put(S.pot_plant("leafy", 1.15, 4), 0.48, 0.52, 0.0)
    # (15,6) potted corner plant + standing menu sign
    s.put(S.pot_plant("leafy", 1.05, 2), 15.52, 6.48, 0.0)
    s.put(S.umbrella_stand(), 0.48, 6.52, 0.0)

    # --- Continuous airy floral cement tiles WITH ACTUAL HOLE at stairwell (11..14, 6.88..7.0)! ---
    # Lay tiles cleanly over all cells except the descending stairwell opening!
    S.flower_tiles(s, [(c, r) for r in range(0, 7) for c in range(0, 16) if not (r == 6 and 11 <= c <= 14)], z=0.0005, slots=("pave", "paveB", "line"))
    # Fill walk-in front part of r=6 behind the open stair edge cleanly (z=6.0..6.86)
    S.flower_tiles(s, [(c, 6) for c in range(11, 15)], z=0.0005, slots=("pave", "paveB", "line"))
    # Solid thin slab base EXCLUDING the stairwell void (x=11..15, z=6.86..7.03)!
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0.0, 0.0), (16.0, 0.0), (16.0, 6.86), (0.0, 6.86))]), -0.0075))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0.0, 6.86), (11.0, 6.86), (11.0, 7.03), (0.0, 7.03))]), -0.0075))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((15.0, 6.86), (16.0, 6.86), (16.0, 7.03), (15.0, 7.03))]), -0.0075))

    exterior_2f_sky_rooftops_15(s)
    s.floor = []
    return s


# ------------------------------------------------------------------ 2-3 Heroes & Thematic Sets!
def giant_soy_milk_cup_sign():
    """HERO #1 for 2-3: Giant 3D sculpted soy-milk cup signboard perched proudly on arcade pillar!"""
    out = [
        # Circular glowing halo mount ring + tomato-red bracket
        *move(B2.cyl_z("water", 0.44, 0.08, 26, 0, 0, -0.04, 0.04), B2.rot_x(90), (0, 0.08, 0.34)),
        *move(B2.cyl_z("bulb", 0.39, 0.09, 26, 0, 0, -0.045, 0.0), B2.rot_x(90), (0, 0.08, 0.34)),
        # Giant ribbed ivory soy-milk cup (0.62 m tall!)
        S.lathe("trim", [(0, 0.06), (0.19, 0.06), (0.25, 0.56), (0.27, 0.58), (0.24, 0.60), (0, 0.59)], 24, (0, -0.06, 0.0), mix=0.04),
        # Cheerful sky-blue belly sleeve & tomato-red stripe
        S.lathe("water", [(0.21, 0.24), (0.23, 0.42)], 24, (0, -0.06, 0.0), mix=0.04),
        S.lathe("red", [(0.232, 0.42), (0.236, 0.46)], 24, (0, -0.06, 0.0), mix=0.02),
        # Dome sky-blue sealing lid + thick angled tomato-red straw!
        S.lathe("waterDeep", [(0.265, 0.57), (0.22, 0.68), (0, 0.72)], 22, (0, -0.06, 0.0), mix=0.04),
        post("red", (0.04, -0.06, 0.56), (0.18, -0.10, 0.94), 0.036, 0.038, 10, k=2, mix=0.02),
        post("trim", (0.11, -0.08, 0.74), (0.13, -0.085, 0.80), 0.040, 0.040, 10, k=2, mix=0.02),
        # Mounting pole down into pillar cap
        post("iron", (0, 0.0, -0.18), (0, 0.0, 0.10), 0.036, 0.036, 10, k=2),
    ]
    return out


def scooter_lightbox_sign(w=0.96, h=0.62):
    """HERO #2 for 2-3 (flat-on-wall): Glowing sky-blue & tomato-red scooter-shaped lightbox!"""
    out = [
        *B2.wbox_b("red", w + 0.08, h + 0.08, 0.045, 0, 0, 0.022, 0.04),
        *B2.wbox_b("water", w, h, 0.052, 0, 0, 0.026, 0.04),
        *B2.wbox("bulb", w - 0.10, h - 0.10, 0.012, 0, 0, 0.052, 0.0),
    ]
    z = 0.064
    # Stylized chunky retro tomato-red scooter silhouette facing right!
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
        # Speed breeze lines!
        S.line("water", [(-0.40, 0.04), (-0.30, 0.04)], 0.018, z + 0.004),
        S.line("water", [(-0.38, -0.04), (-0.29, -0.04)], 0.018, z + 0.004),
    ]
    return out


def helmet_display_rack(w=1.32, h=0.56):
    """flat-on-wall thematic decor for 2-3: Timber & steel wall rack displaying 5 colorful retro helmets!"""
    out = [
        *B2.wbox_b("wood", w, 0.055, 0.036, 0, -0.08, 0.09, 0.06),
        *B2.wbox_b("woodDark", w, 0.042, 0.020, 0, -0.22, 0.018, 0.08),
        *B2.wbox("waterDeep", w + 0.04, h, 0.016, 0, 0.02, 0.008, 0.06),
    ]
    cols = ("red", "water", "gold", "petalC", "trim")
    for i, sl in enumerate(cols):
        hx = -w / 2 + 0.17 + i * ((w - 0.34) / 4.0)
        # Chunky rounded open-face scooter helmet facing outward (+Z normal = off wall!)
        out.append(S.blob(sl, (hx, 0.08, 0.14), (0.105, 0.098, 0.108), 16, 10, low=-0.3, mix=0.04))
        out.append(S.blob("gold" if i % 2 == 0 else "trim", (hx, 0.10, 0.22), (0.026, 0.068, 0.028), 10, 6, mix=0.02))
        out.append(S.blob("slate", (hx, 0.03, 0.22), (0.082, 0.036, 0.032), 12, 8, mix=0.02))
        # Cute little hook below each helmet
        out += B2.wbox("knob", 0.026, 0.08, 0.04, hx, -0.14, 0.038, 0.04)
    return out


def graphic_license_plates_cluster():
    """flat-on-wall clustered retro geometric license-plate plaques — ZERO text, ZERO numbers!"""
    specs = [
        (-0.34, 0.16, 0.44, 0.22, "gold", "red", "sun"),
        (0.24, 0.18, 0.46, 0.22, "trim", "water", "wave"),
        (-0.08, -0.14, 0.48, 0.23, "red", "gold", "checker"),
        (0.38, -0.12, 0.36, 0.19, "water", "trim", "bolt"),
    ]
    out = []
    for ox, oy, pw, ph, bg, fg, sym in specs:
        out += B2.wbox_b("iron", pw + 0.025, ph + 0.025, 0.018, ox, oy, 0.009, 0.08)
        out += B2.wbox_b(bg, pw, ph, 0.024, ox, oy, 0.012, 0.04)
        # Screw dots
        for sx in (-1, 1):
            out.append(S.dot("metalDark", (ox + sx * (pw / 2 - 0.035), oy + ph / 2 - 0.035), 0.012, 0.026, 8, 0.0))
        if sym == "sun":
            out.append(S.dot(fg, (ox, oy), 0.068, 0.026, 14, 0.0))
            out += B2.wbox(fg, pw - 0.10, 0.020, 0.010, ox, oy - 0.06, 0.025, 0.0)
        elif sym == "wave":
            out.append(S.line(fg, [(ox - 0.14 + t * 0.28, oy + 0.03 * math.sin(t * 10.0)) for t in np.linspace(0, 1, 10)], 0.024, 0.027))
        elif sym == "checker":
            for c in range(6):
                out += B2.wbox(fg if c % 2 == 0 else "trim", 0.062, 0.056, 0.010, ox - 0.155 + c * 0.062, oy + (0.028 if c % 2 == 0 else -0.028), 0.026, 0.0)
        else:
            out.append(S.line(fg, [(ox - 0.08, oy + 0.04), (ox + 0.02, oy + 0.01), (ox - 0.02, oy - 0.01), (ox + 0.08, oy - 0.04)], 0.028, 0.027))
    return out


def breakfast_menu_chalkboard(w=1.42, h=0.78):
    """flat-on-wall bright framed graphic breakfast chalkboard (ZERO text!) + yellow picture lamp!"""
    out = [
        *B2.wbox_b("wood", w, h, 0.038, 0, 0, 0.019, 0.06),
        *B2.wbox_b("slate", w - 0.10, h - 0.10, 0.044, 0, 0, 0.022, 0.04),
        # 4 cheerful graphic food icon tiles: egg crepe, triangle sandwich, rice ball, soy-milk cup!
        # Egg crepe (top-left)
        *B2.wbox("gold", 0.28, 0.10, 0.014, -0.36, 0.12, 0.046, 0.0),
        *B2.wbox("trim", 0.24, 0.05, 0.016, -0.36, 0.12, 0.048, 0.0),
        # Triangle sandwich (top-right)
        cap("trim", [(0.16, 0.04, 0.048), (0.48, 0.04, 0.048), (0.32, 0.24, 0.048)], (0, 0, 1), 0.0),
        cap("red", [(0.22, 0.08, 0.050), (0.42, 0.08, 0.050), (0.32, 0.19, 0.050)], (0, 0, 1), 0.0),
        # Soy milk cup (bottom-left)
        *B2.wbox("trim", 0.14, 0.18, 0.014, -0.36, -0.14, 0.046, 0.0),
        *B2.wbox("water", 0.16, 0.05, 0.016, -0.36, -0.05, 0.048, 0.0),
        S.line("red", [(-0.34, -0.04), (-0.28, 0.02)], 0.020, 0.050),
        # White rice ball (bottom-right)
        S.blob("trim", (0.32, -0.14, 0.046), (0.14, 0.09, 0.016), 14, 8, mix=0.0),
        S.dot("gold", (0.35, -0.14), 0.045, 0.056, 10, 0.0),
        # Decorative chalk divider & stars
        S.line("gold", [(0.0, -0.26), (0.0, 0.26)], 0.012, 0.046),
        S.line("water", [(-0.56, 0.0), (0.56, 0.0)], 0.012, 0.046),
        # Picture lamp overhead
        *B2.wbox("gold", 0.52, 0.055, 0.06, 0, h / 2 + 0.04, 0.06, 0.04),
        *B2.wbox("bulb", 0.44, 0.032, 0.02, 0, h / 2 + 0.01, 0.065, 0.0),
    ]
    return out


# ------------------------------------------------------------------ 2-3 Open Pergola Arcade (UNOBSTRUCTED scooters!)
def open_pergola_arcade_23(s):
    """LIGHT, AIRY, COMPLETELY UNOBSTRUCTED covered arcade (騎樓) at x=1..2, z=0..8:
    - Sky-cream geometric arcade floor tiles.
    - 3 slender sky-blue & butter-yellow tiled pillars at x=1.18, z=0.35 / 3.85 / 7.65.
    - NO heavy continuous roof! Slim steel pergola cross-beams + sagging warm glowing string lights!
    - Giant 3D Soy-Milk Cup Hero Signboard mounted on the middle pillar!
    - Open north & south ends with low barrel planters outside walkway.
    """
    S.flower_tiles(s, [(c, r) for r in range(0, 8) for c in (1, 2)], z=0.0016, slots=("pave", "paveB", "water"))
    # Clean crisp curb edging between road and arcade
    ax0, ay_f = s.xy(1.0, 8.0)
    _, ay_b = s.xy(1.0, 0.0)
    s.solid += B2.wbox_b("trim", 0.14, ay_b - ay_f + 0.06, 0.040, ax0, (ay_b + ay_f) / 2, 0.014, 0.06)

    # 3 slender sky-blue & butter-yellow pillars (h=1.68 keeps top rail clear of roadside scooters in 667x325!)
    pillar_zs = (0.35, 3.85, 7.65)
    for pz in pillar_zs:
        s.put([
            *B2.wbox_b("paveDeep", 0.26, 0.26, 0.06, 0, 0, 0.03, 0.08),
            *B2.wbox_b("wain", 0.22, 0.22, 0.50, 0, 0, 0.31, 0.05),
            *B2.wbox("red", 0.24, 0.24, 0.04, 0, 0, 0.58, 0.04),
            *B2.wbox_b("trim", 0.18, 0.18, 1.02, 0, 0, 1.11, 0.04),
            *B2.wbox("cap", 0.26, 0.26, 0.08, 0, 0, 1.66, 0.05),
        ], 1.18, pz, 0.0)

    # Slim sleek pergola rails connecting pillars (ONLY 0.08m wide — zero bike occlusion!)
    px_l, _ = s.xy(1.18, 0.0)
    px_r, _ = s.xy(3.0, 0.0)
    _, py_0 = s.xy(1.18, 0.25)
    _, py_1 = s.xy(1.18, 7.75)
    s.solid.append(post("cap", (px_l, py_0, 1.68), (px_l, py_1, 1.68), 0.040, 0.040, 8, k=2, mix=0.05))
    for pz in pillar_zs:
        _, py = s.xy(1.18, pz)
        s.solid.append(post("cap", (px_l, py, 1.68), (px_r, py, 1.68), 0.036, 0.036, 8, k=2, mix=0.05))

    # Warm glowing festoon bulb string lights draped playfully across the open pergola!
    for z_a, z_b in ((0.35, 3.85), (3.85, 7.65)):
        _, ya = s.xy(1.18, z_a)
        _, yb = s.xy(1.18, z_b)
        pts = [(px_l + 0.02, ya + (yb - ya) * t, 1.64 - 0.14 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 12)]
        s.solid.append(rope("iron", np.array(pts), np.repeat(V(1, 0, 0)[None], len(pts), 0), 0.008, 6, False))
        for k in range(1, 6):
            p_b = pts[k * 2]
            s.solid.append(S.blob("bulb", (p_b[0], p_b[1], p_b[2] - 0.038), (0.040, 0.040, 0.046), 10, 8, mix=0.0))

    # HERO #1: Giant 3D Soy-Milk Cup Signboard on NORTH pillar (1.18, 0.35) — zero overlap with scooters!
    s.put(giant_soy_milk_cup_sign(), 1.18, 0.35, 1.70, -24)

    # Open north & south ends: cute low colorful barrel planters tucked gently outside the walkway!
    s.put(B2.barrel_planter_23(1), 1.18, -0.45, 0.0, 14, "out")
    s.put(B2.barrel_planter_23(2), 1.18, 8.42, 0.0, -20, "out")


def road_and_exterior_23_new(s):
    """Bright sunny road with TWO completely unobstructed painted motorcycle bays (0,2)/(0,4),
    SHRUNK slim neighbor shopfront on left edge (giving screen space to motorcycles!),
    plus cheerful morning corner props on right & front!
    """
    z = -0.009
    s.out.append(ground(s, "paveDeep", [(-9, -7), (25, -7), (25, 14), (-9, 14)], z - 0.008, mix=0.04))
    # Bright crisp medium-slate asphalt road (x=-4.2 .. 1.0)
    rx0, ry0 = s.xy(-4.2, 13.0)
    rx1, ry1 = s.xy(1.0, -6.0)
    s.out.append(S.quad("road", [(rx0, ry0, z), (rx1, ry0, z), (rx1, ry1, z), (rx0, ry1, z)], (0, 0, 1), 0.04))
    # Road lane dashes along x=-1.4
    for zz in np.arange(-3.5, 11.5, 1.65):
        mx, my = s.xy(-1.4, zz)
        s.out.append(S.quad("trim", [(mx - 0.06, my - 0.36, z + 0.003), (mx + 0.06, my - 0.36, z + 0.003), (mx + 0.06, my + 0.36, z + 0.003), (mx - 0.06, my + 0.36, z + 0.003)], (0, 0, 1), 0.0))

    # TWO bright white & yellow painted motorcycle curb bays at (0,2) and (0,4)!
    for bay_z in (2, 4):
        bx0, by_b = s.xy(-0.32, bay_z + 0.05)
        bx1, by_f = s.xy(0.88, bay_z + 0.95)
        t_ln = 0.052
        for x_a, y_a, x_b, y_b in (
            (bx0, by_f, bx1, by_f + t_ln),
            (bx0, by_b - t_ln, bx1, by_b),
            (bx0, by_f, bx0 + t_ln, by_b),
            (bx1 - t_ln, by_f, bx1, by_b),
        ):
            s.out.append(S.quad("trim", [(x_a, y_a, z + 0.004), (x_b, y_a, z + 0.004), (x_b, y_b, z + 0.004), (x_a, y_b, z + 0.004)], (0, 0, 1), 0.0))
        cx, cy = s.xy(0.28, bay_z + 0.50)
        s.out.append(S.dot("gold", (cx, cy), 0.11, z + 0.0045, 16, 0.0))

    # Crosswalk stripes across north road edge
    for k in range(4):
        mx, my = s.xy(-2.2 + k * 0.62, -0.7)
        s.out.append(S.quad("trim", [(mx - 0.15, my - 0.42, z + 0.003), (mx + 0.15, my - 0.42, z + 0.003), (mx + 0.15, my + 0.42, z + 0.003), (mx - 0.15, my + 0.42, z + 0.003)], (0, 0, 1), 0.0))

    # Bright sidewalk wrapping front & right!
    s.out += slabs(s, [(0.8, 9.0), (19.6, 9.0)], 1.0, z + 0.002, 0.62, slots=("paveB", "trim"), seed=23)
    s.out += slabs(s, [(16.8, 8.2), (16.8, -2.5)], 0.9, z + 0.002, 0.60, slots=("paveB", "trim"), seed=24)

    # SHRUNK cute pale-mint neighbor shop across road (awning properly facing +X toward road!)
    px_n, py_n = s.xy(-3.15, 1.35)
    s.out += move([
        *B2.wbox_b("trim", 0.36, 2.2, 1.15, -0.18, 0, 0.575, 0.04),
        *B2.wbox("brick", 0.48, 2.3, 0.08, -0.15, 0, 1.18, 0.05),
        *B2.wbox("glass", 0.06, 1.2, 0.65, 0.02, 0, 0.62, 0.0),
        *move(S.awning(1.36, 0.28, 0.10, 7, ("red", "trim", "water", "trim")), turn(math.radians(90)), (0.04, 0, 1.02)),
    ], np.eye(3), (px_n, py_n, z))

    # Neighbor bright sunny bakery/flower shop on right side (x=17.8)
    s.out += move([
        *B2.wbox_b("trim", 0.48, 3.0, 1.68, 0.24, 0, 0.84, 0.04),
        *B2.wbox("wain", 0.58, 3.1, 0.10, 0.20, 0, 1.70, 0.04),
        *B2.wbox("gold", 0.62, 3.14, 0.05, 0.18, 0, 1.76, 0.04),
        *B2.wbox("glass", 0.08, 1.6, 0.88, -0.02, 0, 0.86, 0.0),
        *S.awning(2.0, 0.38, 0.16, 11, ("water", "trim", "red", "trim")),
    ], np.eye(3), (*s.xy(17.8, 3.8), z))
    # Rear street buildings behind shop
    for i, (cx, w, c, r) in enumerate(((4.5, 3.2, "trim", "brick"), (9.8, 3.4, "wainB", "gold"), (14.4, 3.2, "brick", "water"))):
        s.put(S.shed(w, 1.6, 0.96 + (i % 2) * 0.12, c, r, seed=20 + i), cx, -2.5, z, 0, "out")
    # Cheerful foreground props: mailbox, bike rack, potted plants, streetlamp, A-frame menu stand!
    s.put(B2.tw_mailbox_24(), 16.55, 6.2, z, -90, "out")
    s.put(B2.newspaper_stand_24(), 16.65, 1.6, z, -90, "out")
    s.put(B2.bicycle_24("red"), 17.0, 4.7, z, 96, "out")
    s.put(B2.barrel_planter_23(3), 16.58, 7.65, z, -18, "out")
    s.put(S.street_lamp(1.56), -0.35, 7.45, z, 0, "out")
    s.put(S.easel_2(0.46, 0.30, "lunch"), 14.9, 8.65, z, -14, "out")
    s.put(S.pot_row(1.4, 5), 5.4, 8.58, z, 0, "out")


# ------------------------------------------------------------------ 2-3 Main Shop
def shop_2_3_redesign():
    """2-3 機車族的早餐店 (16x8): sunny butter-yellow & sky-blue + tomato-red accents,
    pale terrazzo floor, giant 3D soy-milk cup hero sign, scooter lightbox, helmet rack,
    graphic license-plate plaques, menu chalkboard, and open pergola arcade with string lights!
    """
    pts = [
        (3.0, -0.03, 0),    # 0: back wall
        (16.03, -0.03, 0),  # 1: right wall
        (16.03, 8.03, 0),   # 2: front low wall
        (3.0, 8.03, 0),     # 3: arcade dividing wall
    ]
    s = Shop("2-3", B2.VENUE, MAP_23, pts, lambda x, z: np.full(np.shape(z), B2.WALL_H + 0.04), None, dict(plates=[[4, 0], [6, 0]], wash=None, washed=None), PAL_23_NEW)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_23_NEW
    g = lambda i: s.seg[(i, "line")]
    wall_2mat = dict(low=("board", 0.60), rail="red", base="trim")

    # Back wall g(0): NO 3 consecutive empty cells! Takeout hatches, entrance, chalkboard, license plates, arched window!
    p_b = g(0)
    h_p1 = Hole(s.u(p_b, 4.5, -0.03), 0.78, 0.56, 1.32, 0.14, (2, 1), "trim")
    h_p2 = Hole(s.u(p_b, 6.5, -0.03), 0.78, 0.56, 1.32, 0.14, (2, 1), "trim")
    h_ent = Hole(s.u(p_b, 9.0, -0.03), 1.06, -0.012, 1.44, 0.14, glass=False)
    h_w1 = Hole(s.u(p_b, 14.9, -0.03), 1.12, 0.62, 1.54, 0.24, (2, 2), "trim")
    s.wall(p_b, holes=[h_p1, h_p2, h_ent, h_w1], **wall_2mat)
    # Takeout hatches P(4,0) & P(6,0)
    for hx_p in (h_p1, h_p2):
        s.solid += hang(p_b, B2.wbox_b("top", 0.88, 0.048, 0.26, 0, 0.54, 0.08, 0.04), hx_p.u)
        s.solid += hang(p_b, S.awning(0.90, 0.28, 0.11, 7, ("red", "trim", "water", "trim")), hx_p.u, 1.40, 0.02)
    # Entrance door frame + sunny sky-blue noren banner at E(9,0)
    s.solid += hang(p_b, S.gateway(h_ent, "cap"), h_ent.u)
    s.solid += hang(p_b, S.noren(0.98, 0.26, 3, "red"), h_ent.u, 1.38, 0.03)
    # Clustered Breakfast Menu Chalkboard + Retro Graphic License-Plate Plaques + Mini Scooter Emblem facing camera!
    s.solid += hang(p_b, scooter_lightbox_sign(0.76, 0.50), s.u(p_b, 7.65, -0.03), 1.30, d=0.022)
    s.solid += hang(p_b, breakfast_menu_chalkboard(1.42, 0.78), s.u(p_b, 11.4, -0.03), 1.24, d=0.022)
    s.solid += hang(p_b, graphic_license_plates_cluster(), s.u(p_b, 13.4, -0.03), 1.24, d=0.022)
    # Tomato-red wall sconces framing takeout
    for xs in (3.55, 5.50):
        s.put(big_lantern_pendant(1.48, 0.12, "gold" if xs < 4 else "red"), xs, 0.42, 0.0)

    # Right wall g(1): Sky-blue tiles + yellow plaster + arched window + HELMET DISPLAY RACK + scooter lightbox!
    p_r = g(1)
    hr = Hole(s.u(p_r, 16.03, 1.85), 1.18, 0.62, 1.54, 0.24, (2, 2), "trim")
    s.wall(p_r, holes=[hr], **wall_2mat)
    s.solid += hang(p_r, helmet_display_rack(1.36, 0.56), s.u(p_r, 16.03, 4.15), 1.32, d=0.024)
    s.solid += hang(p_r, graphic_license_plates_cluster(), s.u(p_r, 16.03, 6.25), 1.18, d=0.024)
    s.put(big_lantern_pendant(1.40, 0.13, "red"), 15.5, 2.8, 0.0)
    s.put(big_lantern_pendant(1.40, 0.13, "gold"), 15.5, 5.5, 0.0)

    # Front low wall g(2): crisp sky-blue tiled low wall + butter-yellow coping!
    s.wall(g(2), None, base=False, outer="wain", tall=0.30, coping="gold")
    s.clad([g(2)], 0.0, 0.28, "tile", seed=23, slot="mortar")

    # Arcade dividing wall g(3): TWO WIDE CLEAR EXITS (3,2) & (3,5) + SCOOTER LIGHTBOX HERO!
    p_a = g(3)
    h_ex1 = Hole(s.u(p_a, 3.0, 2.5), 0.96 * T, -0.012, 1.46, 0.18, glass=False)
    h_ex2 = Hole(s.u(p_a, 3.0, 5.5), 0.96 * T, -0.012, 1.46, 0.18, glass=False)
    s.wall(p_a, holes=[h_ex1, h_ex2], **wall_2mat)
    for hx_e in (h_ex1, h_ex2):
        s.solid += hang(p_a, S.gateway(hx_e, "trim"), hx_e.u)
        # Tiny slim wall-hugging striped awning above each exit (0.28m deep — ZERO bike occlusion!)
        s.solid += hang(p_a, S.awning(0.88, 0.28, 0.10, 7, ("red", "trim", "water", "trim")), hx_e.u, 1.62, -0.18)
        # Warm glowing beacon sconce above each exit inside
        s.solid += hang(p_a, [*B2.wbox("gold", 0.22, 0.06, 0.08, 0, 0, 0.05, 0.02), S.blob("bulb", (0, 0, 0.09), (0.048, 0.036, 0.036), 10, 6, mix=0.0)], hx_e.u, 1.70, 0.03)
    # HERO #2: Scooter-shaped glowing lightbox right on the central pier (3, 4.0) facing inside!
    s.solid += hang(p_a, scooter_lightbox_sign(0.96, 0.62), s.u(p_a, 3.0, 4.0), 1.24, d=0.024)

    # Upper trim beams + bright sky-blue corner posts
    s.band([p_b, p_r, p_a], 1.94, "cap")
    for cx_p, cz_p in ((3.0, -0.08), (16.10, -0.08), (16.10, 8.03), (3.0, 8.03)):
        hh = (B2.WALL_H + 0.08) if cz_p < 2 else 0.40
        s.put(B2.wbox("cap", 0.20, 0.20, hh, 0, 0, hh / 2, 0.06), cx_p, cz_p, 0.0)

    # --- Connected rounded sky-blue & cream counters (EMPTY tops!) ---
    B2.curved_counter_with_rim(s, [(8, 4, 0.14), (12, 4, 0.14), (12, 6, 0.14), (10, 6, 0.14), (10, 5, 0.08), (8, 5, 0.14)], body="cab", top="top", rim="red")
    B2.mount_doors(s, [
        (8.5, 5.0 - 0.034 / T, 0, "drawers", 0.58),
        (9.5, 5.0 - 0.034 / T, 0, "single", 0.58),
        (10.5, 6.0 - 0.034 / T, 0, "double", 0.58),
        (11.5, 6.0 - 0.034 / T, 0, "drawers", 0.58),
        (8.5, 4.0 + 0.034 / T, 180, "open", 0.58),
        (9.5, 4.0 + 0.034 / T, 180, "single", 0.58),
        (10.5, 4.0 + 0.034 / T, 180, "double", 0.58),
        (11.5, 4.0 + 0.034 / T, 180, "single", 0.58),
    ], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(15, 4, 0.12), (16.02, 4, 0), (16.02, 7, 0), (15, 7, 0.12)], body="cab", top="top", rim="red")
    B2.mount_doors(s, [(15.0 + 0.034 / T, 4.5, -90, "single", 0.56), (15.0 + 0.034 / T, 5.5, -90, "drawers", 0.56), (15.0 + 0.034 / T, 6.5, -90, "double", 0.56)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(7, 7, 0.14), (14, 7, 0.14), (14, 8.02, 0), (7, 8.02, 0)], body="wain", top="top", rim="red", slats_slot="wain")
    B2.mount_doors(s, [(x + 0.5, 7.0 + 0.034 / T, 180, "double" if x % 2 == 0 else "drawers", 0.56) for x in range(7, 14)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(6, 6, 0.14), (7, 6, 0.14), (7, 7, 0.14), (6, 7, 0.14)], body="cab", top="top", rim="red")

    # Tomato-red curb rail along front exterior under counter
    px0, py_r = s.xy(7.15, 8.22)
    px1, _ = s.xy(13.85, 8.22)
    s.out.append(post("red", (px0, py_r, 0.18), (px1, py_r, 0.18), 0.024, 0.024, 12, k=2, mix=0.02))
    for bx_r in (7.5, 9.5, 11.5, 13.5):
        bpx, bpy = s.xy(bx_r, 8.22)
        _, bpy_in = s.xy(bx_r, 8.02)
        s.out.append(post("trim", (bpx, bpy_in, 0.18), (bpx, bpy, 0.18), 0.015, 0.015, 8, k=2))
        s.out.append(post("trim", (bpx, bpy, 0.002), (bpx, bpy, 0.18), 0.015, 0.015, 8, k=2))

    # Corners handled brightly: umbrella stand + potted plant at (3,6), condiment cabinet + red stools at (14..15,7)!
    s.put(S.umbrella_stand(), 3.45, 6.45, 0.002)
    s.put(S.pot_plant("leafy", 1.0, 2), 3.46, 7.25, 0.002)
    s.put([*B2.wbox_b("wain", 0.56, 0.44, 0.42, 0, 0, 0.21, 0.04), *B2.wbox("woodPale", 0.60, 0.48, 0.04, 0, 0, 0.43, 0.04)], 15.48, 7.45, 0.002)
    s.put(S.stool_stack(4, "red", 0.24), 14.52, 7.46, 0.002, 16)

    # --- Bright pale speckled terrazzo floor (淺色磨石子 — slightly larger chips so crisp vs counters!) ---
    draw_terrazzo_floor(s, 3.0, 0.0, 16.0, 8.0, base_slot="tile", chips=("wain", "gold", "red", "metalDark"), n_chips=620, seed=232)
    # Seamless cream doorway thresholds connecting interior to arcade!
    for ez in (2, 5):
        tx0, ty_f = s.xy(2.86, ez + 0.92)
        tx1, ty_b = s.xy(3.16, ez + 0.08)
        s.solid.append(S.quad("trim", [(tx0, ty_f, 0.0024), (tx1, ty_f, 0.0024), (tx1, ty_b, 0.0024), (tx0, ty_b, 0.0024)], (0, 0, 1), 0.02))

    open_pergola_arcade_23(s)
    road_and_exterior_23_new(s)
    s.floor = []
    return s


# ------------------------------------------------------------------ AO bake + export
def build_zone_or_shop(make_fn, is_zone: bool = False):
    LIGHT[0] = False
    s = make_fn()
    t0 = time.time()
    block = [p for p in s.solid + s.out if p.slot not in ("line", "foam", "water", "bulb", "shine", "glass")]
    no_bpy_shim.bake_shop_ao(block, s.solid + s.out, rays=16, dist=0.58)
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
            # Keep retro bright palette airy & fresh (soft AO floor 0.42 instead of gloomy 0.28!)
            ao = np.ones(len(ao)) if p.slot in SH.DRY else 0.42 + 0.58 * ao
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
            zones_info.append(dict(node=f"shop_{s.key}", name=s.name, rect=list(s.rect), tris=n_dict))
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
    sz_mb = glb_path.stat().st_size / (1024 * 1024)
    print(f"Wrote {glb_path.name}: {sz_mb:.2f} MB, {len(parts)} mesh nodes\n", flush=True)


def main():
    export_shop_bundle(OUT_DIR / "1-5", "1-5", [shop_1_5_a, shop_1_5_b], is_zone=True)
    export_shop_bundle(OUT_DIR / "2-3", "2-3", [shop_2_3_redesign], is_zone=False)


if __name__ == "__main__":
    main()
