"""Redesign Breakfast Shops Builder v2: 2-1, 2-2, 2-4, 2-5, 2-6.
(2-3 PASSED and lives untouched in shops_redesign_15_23.py!)
Fixes ALL review items:
  - Missing/blocked counters verified by check_counters.py (0 missing, 0 blocked, 0 R/T under top!)
  - 2-5 3-cell seam extension in BOTH zones (no empty void at x=9!)
  - 2-4 z-fight-free kitchen floor (5mm separation, zero dark strip!)
  - Upgraded heroes: 2x rolling shutter w/ sunlight (2-1), 3D sculpted rice-ball w/ nori + steaming 7-tier steamers (2-2),
    real brushed-steel framed glass partition window (2-4), grand brick gate + open iron gates + bulletin board + trees +
    ONE big clock only at gate (2-5), lush planter-box terrace w/ wall bulbs & corner parasol (2-6)!
  - 6+ distinct windows, unique terrace checker floor on 2-6_2F, swapped props, rich live-2-1-level street scenes!
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import no_bpy_shim

no_bpy_shim.install()

import numpy as np
import redesign_kit_v2 as V2
import shop_parts_5 as S
import shopkit as K
import shops_breakfast_v2 as B2
import shops_redesign_15_23 as R
import takeaway_window as TW
from dining import T, cap, move, post, rope, turn
from sdf import V
from shop_base import HIGH, LOW, Shop, ground, slabs
from shop_zones import Zone
from shopkit import Hole, Line, TH, hang, lid
from shops_3 import ends

ROOT = Path(HERE).resolve().parents[1]
VENUE = B2.VENUE
MAPS = ROOT / "docs" / "levels" / "data"
OUT_DIR = ROOT / "assets" / "glb" / "redesign" / "shops"

M21 = json.loads((MAPS / "2-1.json").read_text(encoding="utf-8"))["grid"]
M22 = json.loads((MAPS / "2-2.json").read_text(encoding="utf-8"))["grid"]
M24 = json.loads((MAPS / "2-4.json").read_text(encoding="utf-8"))["grid"]
M25 = json.loads((MAPS / "2-5.json").read_text(encoding="utf-8"))["grid"]
M26 = json.loads((MAPS / "2-6.json").read_text(encoding="utf-8"))["grid"]

# Approved luminance-tuned palettes kept!
PAL_21 = dict(
    R.PAL_23_V3,
    wall="#94a8b8", wallDeep="#708596",
    wain="#5c768a", wainB="#728da1", wainDeep="#3f5566",
    tile="#9e9b92", tileB="#8e8b82", grout="#6e6b63",
    pave="#b0a596", paveB="#c0b5a6", line="#cc6d38", paveDeep="#8c8173",
    cab="#567085", cabDeep="#394f61", cabDoor="#b6c2cb",
    top="#9ca6ab", topDeep="#6f7a80",
    cap="#cc6d38", capDeep="#9a4e24",
    red="#cc6d38", ember="#9a4e24", gold="#d6a03e",
    lamp="#cc6d38", lampDeep="#964c22",
)
PAL_22 = dict(
    R.PAL_23_V3,
    wall="#d9bc62", wallDeep="#b39642",
    wain="#806147", wainB="#967457", wainDeep="#614733",
    tile="#bcb19e", tileB="#ada28f", grout="#8c8374",
    pave="#c4ab83", paveB="#ccb58d", line="#9e7d54", paveDeep="#9a825f",
    cab="#86664a", cabDeep="#644a34", cabDoor="#d8c69b",
    top="#be966b", topDeep="#906e4d",
    wood="#8c6444", woodDark="#543a24", woodPale="#b88e66",
    cap="#5e422c", capDeep="#422d1e",
    red="#c4563d", gold="#d8ac42", lamp="#c49544", lampDeep="#966f2e",
    road="#848078", roadDeep="#6c6860",
)
PAL_24 = dict(
    R.PAL_23_V3,
    wall="#9ebcb1", wallDeep="#7c9a8f",
    wain="#609887", wainB="#77ac9b", wainDeep="#447364",
    tile="#879297", tileB="#788388", grout="#5a6368",
    pave="#96aca4", paveB="#a7bab3", line="#548273", paveDeep="#758882",
    cab="#558777", cabDeep="#3a6356", cabDoor="#a8b9b2",
    top="#8e9aa0", topDeep="#657075",
    cap="#487566", capDeep="#305247",
    metal="#9ca7ad", metalDark="#657278", iron="#38444a",
    red="#bd5440", gold="#c99a3a",
)
PAL_25 = dict(
    R.PAL_23_V3,
    wall="#b79886", wallDeep="#917362",
    wain="#b25b49", wainB="#c46e5c", wainDeep="#823f31",
    tile="#948b7c", tileB="#857c6e", grout="#686054",
    # Warm inviting milky-terracotta courtyard bricks (replaces pale dull green-tan!)
    pave="#c09d84", paveB="#cca990", line="#58874e", paveDeep="#8d6e58",
    cab="#5e8f53", cabDeep="#416938", cabDoor="#c4baa6",
    top="#a69b8a", topDeep="#7c7263",
    cap="#9c4b3b", capDeep="#703226",
    grass="#5e8f53", grassDeep="#416938",
    brick="#b05947", brickB="#994b3b", brickDeep="#753629", mortar="#b8a894",
    red="#bd4e3c", gold="#d1a038", lamp="#5e8f53", lampDeep="#3f6636",
)
PAL_26_1F = dict(
    R.PAL_23_V3,
    wall="#ccc0b0", wallDeep="#a69887",
    wain="#c28c8e", wainB="#cf9fa1", wainDeep="#966567",
    tile="#b59468", tileB="#a38258", grout="#7d623f",
    pave="#c09662", paveB="#cfa876", line="#a36c6e", paveDeep="#947148",
    cab="#b88486", cabDeep="#8c5e60", cabDoor="#cfc2b0",
    top="#b58d5e", topDeep="#856540",
    wood="#b58a58", woodDark="#755533", woodPale="#cca678",
    cap="#a87678", capDeep="#7c5254",
    red="#bf6468", gold="#cfa044", lamp="#cca044", lampDeep="#9a742c",
)
PAL_26_2F = dict(
    PAL_26_1F,
    wall="#ac918b", wallDeep="#896f69",
    wain="#946e48", wainB="#a67f58", wainDeep="#694b2f",
    pave="#ad8b88", paveB="#baa99f", line="#8f6567", paveDeep="#7d6260",
)


# ------------------------------------------------------------------ Upgraded Heroes
def rolling_shutter_big_sunlit(w=3.85, h=1.52, open_frac=0.50):
    """2-1 HERO: 2x BIGGER half-raised corrugated steel rolling shutter with bright sunlight streaming through open bottom!"""
    out = [
        # Heavy side guide tracks
        *B2.wbox_b("metalDark", 0.12, h + 0.08, 0.12, -w / 2, 0.0, 0.02, 0.12),
        *B2.wbox_b("metalDark", 0.12, h + 0.08, 0.12, w / 2, 0.0, 0.02, 0.12),
        # Giant corrugated drum housing at top!
        *B2.wbox_b("cap", w + 0.24, 0.30, 0.30, 0, h - 0.12, 0.10, 0.08),
        *B2.wbox("metalDark", w + 0.14, 0.05, 0.32, 0, h - 0.26, 0.10, 0.10),
        # Bright sunlit morning glow shining cleanly through open LOWER half!
        *B2.wbox("bulb", w - 0.12, h * open_frac - 0.04, 0.025, 0, h * open_frac * 0.50, 0.02, 0.0),
        *B2.wbox("shine", w - 0.20, h * open_frac - 0.14, 0.032, 0, h * open_frac * 0.50, 0.026, 0.0),
        # Diagonal sunbeam slats across sunlit window
        *move(B2.wbox("trim", 0.34, h * open_frac * 1.05, 0.036, 0, 0, 0.028, 0.0), turn(math.radians(22)), (-w * 0.22, h * open_frac * 0.48, 0.0)),
        *move(B2.wbox("trim", 0.22, h * open_frac * 1.05, 0.036, 0, 0, 0.028, 0.0), turn(math.radians(22)), (w * 0.16, h * open_frac * 0.48, 0.0)),
    ]
    shut_h = h - 0.26 - h * open_frac
    y_bot = h * open_frac
    n_slats = max(5, int(shut_h / 0.085))
    for i in range(n_slats):
        sy = y_bot + (i + 0.5) * (shut_h / n_slats)
        out += B2.wbox("metal" if i % 2 == 0 else "metalDark", w - 0.08, (shut_h / n_slats) - 0.012, 0.06, 0, sy, 0.06, 0.06)
    # Chunky orange bottom locking bar + center grab handle!
    out += B2.wbox("cap", w - 0.04, 0.095, 0.095, 0, y_bot, 0.08, 0.04)
    out += B2.wbox("gold", 0.54, 0.045, 0.04, 0, y_bot, 0.135, 0.02)
    return out


def hero_3d_onigiri_sign_22():
    """2-2 HERO: Sculpted rounded-triangle Taiwanese rice-ball plaque protruding boldly from wall!
    Features wood-tray frame, plump 3-lobe white rice w/ sesame seeds, dark nori wrap & overflowing egg/floss/scallion filling!
    """
    out = [
        *B2.wbox_b("woodDark", 1.82, 1.18, 0.045, 0, 0.02, 0.0, 0.08),
        *B2.wbox_b("wain", 1.66, 1.04, 0.052, 0, 0.02, 0.012, 0.06),
        *B2.wbox_b("woodPale", 1.54, 0.92, 0.056, 0, 0.02, 0.018, 0.06),
    ]
    rice = [
        # Soft plump rounded triangle formed by 3 overlapping smooth white lobes!
        S.blob("trim", (0.0, 0.14, 0.18), (0.38, 0.34, 0.24), 20, 14, mix=0.03),
        S.blob("trim", (-0.24, -0.10, 0.18), (0.28, 0.24, 0.195), 18, 12, mix=0.03),
        S.blob("trim", (0.24, -0.10, 0.18), (0.28, 0.24, 0.195), 18, 12, mix=0.03),
        S.blob("trim", (0.0, -0.12, 0.20), (0.42, 0.22, 0.19), 18, 12, mix=0.03),
        # Subtle toasted sesame specks across upper rice shoulder
        *[S.dot("woodDark", (ox, oy), 0.016, 0.39, 6, 0.0) for ox, oy in ((-0.16, 0.26), (0.14, 0.28), (-0.06, 0.34), (0.20, 0.18), (-0.22, 0.14))],
        # Crisp curved dark-nori collar wrapping bottom belly (seamless flush over rice puffs!)
        *B2.wbox("iron", 0.72, 0.28, 0.40, 0.0, -0.22, 0.195, 0.09),
        *B2.wbox("iron", 0.64, 0.06, 0.41, 0.0, -0.07, 0.195, 0.06),
        # Lush overflowing filling window: amber pork floss + bright golden egg + fresh green scallions!
        S.blob("red", (0.05, 0.08, 0.37), (0.18, 0.14, 0.08), 14, 10, mix=0.04),
        S.blob("gold", (-0.05, 0.06, 0.41), (0.12, 0.095, 0.065), 12, 8, mix=0.02),
        S.blob("leaf", (0.12, 0.12, 0.42), (0.058, 0.048, 0.048), 10, 8, mix=0.02),
        S.blob("leafB", (0.03, 0.15, 0.42), (0.046, 0.040, 0.040), 10, 8, mix=0.02),
    ]
    return out + move(rice, np.eye(3), (0.0, 0.0, 0.04))


def steaming_giant_steamers(n=7, r=0.22):
    out = list(S.steamers(n, r))
    # Actual steamer tier height in shop_parts_5.steamers() is h=0.085, lid handle at n*0.085 + 0.075!
    top_z = n * 0.085 + 0.070
    for ox, oy, oz, rr in ((-0.05, -0.02, 0.05, 0.075), (0.05, 0.03, 0.14, 0.092), (-0.02, -0.04, 0.24, 0.110), (0.06, 0.02, 0.35, 0.088)):
        out.append(S.blob("foam", (ox, oy, top_z + oz), (rr, rr * 0.85, rr * 0.78), 12, 8, mix=0.02))
    return out


def hero_hanging_pans_rack_24(w=2.65):
    out = [
        *B2.wbox_b("iron", w, 0.06, 0.08, 0, 0.26, 0.05, 0.10),
        *B2.wbox("metal", w - 0.06, 0.03, 0.09, 0, 0.26, 0.06, 0.04),
    ]
    for i in range(6):
        px = -w * 0.40 + i * (w * 0.80 / 5.0)
        r = 0.14 if i % 2 == 0 else 0.12
        sl = "iron" if i % 2 == 0 else "metalDark"
        out += B2.wbox("metal", 0.024, 0.08, 0.025, px, 0.20, 0.075, 0.04)
        out += B2.wbox("woodDark", 0.034, 0.24, 0.026, px, 0.06, 0.075, 0.06)
        out.append(S.dot(sl, (px, -0.14), r, 0.085, 16, 0.06))
        out.append(S.ring2("metal", (px, -0.14), r * 0.94, 0.018, 0.096, n=16))
        if i in (1, 4):
            out.append(S.dot("gold", (px, -0.14), r * 0.34, 0.098, 12, 0.0))
    return out


def hero_school_clock_25(r=0.52):
    out = [
        S.dot("wain", (0, 0), r, 0.03, 28, 0.05),
        S.dot("gold", (0, 0), r * 0.90, 0.042, 28, 0.04),
        S.dot("trim", (0, 0), r * 0.82, 0.052, 28, 0.02),
    ]
    for i in range(12):
        a = i * math.tau / 12.0
        out.append(S.dot("iron", (math.cos(a) * r * 0.66, math.sin(a) * r * 0.66), 0.034 if i % 3 == 0 else 0.019, 0.064, 8, 0.0))
    out.append(S.line("iron", [(0, 0), (-r * 0.42, -r * 0.14)], 0.036, 0.068))
    out.append(S.line("red", [(0, 0), (-r * 0.24, r * 0.56)], 0.026, 0.072))
    out.append(S.dot("gold", (0, 0), 0.044, 0.076, 10, 0.0))
    return out


def hero_school_gate_crest_25():
    return [
        *B2.wbox_b("grass", 0.54, 0.64, 0.04, 0, 0, 0.0, 0.06),
        *B2.wbox_b("gold", 0.46, 0.56, 0.046, 0, 0, 0.010, 0.04),
        cap("trim", [(0, 0.18, 0.062), (0.14, -0.06, 0.062), (-0.14, -0.06, 0.062)], (0, 0, 1), 0.02),
        S.dot("red", (0, 0.02), 0.075, 0.068, 12, 0.02),
        *B2.wbox("grass", 0.24, 0.055, 0.018, 0, -0.14, 0.064, 0.02),
    ]


def hero_egg_crepe_griddle_sign_26():
    out = [
        *B2.wbox_b("woodDark", 2.02, 1.14, 0.036, 0, 0.02, 0.0, 0.08),
        *B2.wbox_b("wain", 1.90, 1.02, 0.044, 0, 0.02, 0.010, 0.05),
    ]
    z = 0.076
    out.append(S.dot("iron", (-0.12, -0.02), 0.40, z, 24, 0.08))
    out.append(S.ring2("metalDark", (-0.12, -0.02), 0.39, 0.032, z + 0.016, n=24))
    out += move(B2.wbox("woodDark", 0.44, 0.085, 0.04, 0.48, -0.02, z + 0.01, 0.06), turn(math.radians(8)), (0, 0, 0))
    for ox, oy in ((-0.26, 0.06), (-0.06, 0.08), (-0.15, -0.14)):
        out += move(B2.wbox("gold", 0.24, 0.13, 0.06, ox, oy, z + 0.035, 0.05), turn(math.radians(14)), (0, 0, 0))
        out += move(B2.wbox("trim", 0.20, 0.085, 0.066, ox, oy, z + 0.038, 0.04), turn(math.radians(14)), (0, 0, 0))
        out.append(S.dot("leaf", (ox - 0.04, oy), 0.028, z + 0.074, 8, 0.02))
        out.append(S.dot("leaf", (ox + 0.05, oy + 0.01), 0.024, z + 0.074, 8, 0.02))
    out += move([*B2.wbox("metal", 0.036, 0.44, 0.02, 0, 0, 0, 0.04), *B2.wbox("metal", 0.16, 0.18, 0.024, 0, 0.24, 0, 0.04), *B2.wbox("red", 0.054, 0.18, 0.03, 0, -0.22, 0, 0.04)], turn(math.radians(-28)), (0.58, 0.02, z + 0.03))
    return out


def brunch_parasol_big(col_a="wain", col_b="trim", r=0.72, h=1.48):
    out = [
        *B2.cyl_z("woodDark", 0.20, 0.07, 16, 0, 0, 0.0, 0.08),
        post("woodDark", (0, 0, 0.05), (0, 0, h), 0.026, 0.026, 10, k=2),
    ]
    for i in range(8):
        a0, a1 = i * math.tau / 8, (i + 1) * math.tau / 8
        sl = col_a if i % 2 == 0 else col_b
        out.append(cap(sl, [(0, 0, h + 0.20), (math.cos(a0) * r, math.sin(a0) * r, h - 0.12), (math.cos(a1) * r, math.sin(a1) * r, h - 0.12)], (0, 0, 1), 0.04))
    out.append(S.blob("gold", (0, 0, h + 0.22), (0.05, 0.05, 0.05), 10, 8, mix=0.0))
    return out


# ------------------------------------------------------------------ 2-1 鐵門拉開 (13x6)
def shop_2_1_redesign():
    pts = [(0, 0, 0), (13.03, 0, 0), (13.03, 6.03, 0), (0, 6.03, 0)]
    s = Shop("2-1", VENUE, M21, pts, lambda x, z: np.full(np.shape(z), HIGH), None, dict(plates=[], wash=None, washed=None), PAL_21)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    g = lambda i: s.seg[(i, "line")]
    wall_m = dict(low=("board", 0.56), rail="cap", base="iron")

    # Back wall: 2x BIGGER sunlit half-raised rolling shutter spanning center!
    p_b = g(0)
    s.wall(p_b, **wall_m)
    s.solid += hang(p_b, rolling_shutter_big_sunlit(3.85, 1.54, open_frac=0.46), s.u(p_b, 6.5, 0), 0.42, 0.02)
    s.solid += hang(p_b, S.menu_strips(4, 1, 0.42), s.u(p_b, 2.0, 0), 1.24, d=0.022)
    s.solid += hang(p_b, S.wall_fan(0.17), s.u(p_b, 11.4, 0), 1.26, d=0.022)

    p_r = g(1)
    h_ent = Hole(s.u(p_r, 13.03, 2.5), 1.14, -0.012, 1.48, 0.08, glass=False)
    s.wall(p_r, holes=[h_ent], **wall_m)
    s.solid += hang(p_r, rolling_shutter_big_sunlit(1.26, 1.58, open_frac=0.68), h_ent.u, 0.0, 0.02)
    s.solid += hang(p_r, S.awning(1.38, 0.36, 0.14, 7, ("cap", "trim", "wain", "trim")), h_ent.u, 1.62, 0.02)

    p_f = g(2)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="cap")
    s.solid += hang(p_f, B2.wbox_b("cap", 5.2, 0.16, 0.18, 0, 0.0, 0.0, 0.06), s.u(p_f, 5.5, 6.03), 0.36, -0.10)

    # Style D UNIQUE window: prop-up corrugated awning window!
    p_l = g(3)
    h_lw = Hole(s.u(p_l, 0, 2.6), 1.22, 0.64, 1.52, 0.0, glass=True)
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, V2.win_prop_up_shutter(1.18, 0.86, "metalDark", "cap"), h_lw.u, 1.08, 0.02)
    s.solid += hang(p_l, S.shelf(0.76, [(-0.22, S.jar(0.04, 0.08, fill="cap")), (0.0, S.jar(0.04, 0.09, fill="gold")), (0.24, S.bowls(4, 0.05, "trim"))]), s.u(p_l, 0, 4.75), 1.10)
    s.band([p_b, p_r, p_l], 1.88, "cap")
    ends(s, ((-0.08, 6.08), (13.08, 6.08)))

    for lx, lz in ((2.6, 0.42), (10.3, 0.42)):
        s.put([S.lathe("cap", [(0.02, 0.14), (0.14, 0.02), (0.13, 0.0)], 14, (0, 0, 1.48)), S.lathe("bulb", [(0, -0.02), (0.05, 0.02), (0.04, 0.05)], 10, (0, 0, 1.48), mix=0.0), post("iron", (0, 0, 1.62), (0, 0.28, 1.72), 0.012, 0.012, 6, k=2)], lx, lz, 0.0)

    # Counters: 1=2=C=D=L(1..11,0), T(11,0) OPEN ON FLOOR!, G=G(0,1..4), C(1,4), GG(4..6,2), C(8,2), =P=P=P=(2..9,5)
    B2.curved_counter_with_rim(s, [(1, 0, 0.08), (11, 0, 0.08), (11, 1, 0.08), (1, 1, 0.08)], body="cab", top="top", rim="cap")
    B2.mount_doors(s, [(x + 0.5, 1 - 0.034 / T, 0, "drawers" if x % 2 else "double", 0.56) for x in range(1, 11)], panel="cabDoor", frame="cab", accent="cap", metal="knob")
    B2.curved_counter_with_rim(s, [(0, 1, 0.08), (1, 1, 0.08), (1, 4, 0.08), (0, 4, 0.08)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(1, 4, 0.08), (2, 4, 0.08), (2, 5, 0.08), (1, 5, 0.08)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(4, 2, 0.08), (6, 2, 0.08), (6, 3, 0.08), (4, 3, 0.08)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(8, 2, 0.08), (9, 2, 0.08), (9, 3, 0.08), (8, 3, 0.08)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(2, 5, 0.08), (9, 5, 0.08), (9, 6.02, 0), (2, 6.02, 0)], body="cab", top="top", rim="cap")

    # Shop-authentic props (milk crates, shutter hook pole, mop bucket, gas bottle!)
    s.put(V2.milk_crate_stack("cap", "wain"), 12.48, 5.45, 0.0, -14)
    s.put(V2.mop_bucket_prop("cap"), 0.48, 5.45, 0.0, 20)
    s.put(S.gas_bottle("wain", 0.54, 0.11), 12.50, 0.48, 0.0)
    s.put(R.newspaper_rack_prop(), 11.45, 5.48, 0.0, 180)
    s.put([post("iron", (0, 0, 0), (0, 0, 1.38), 0.014, 0.014, 8, k=2)], 0.42, 0.42, 0.0)

    V2.floor_soft_slabs_clean(s, 0, 0, 13, 6, "pave", "paveB", "paveDeep", sz=0.66, seed=211)
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 0), (13, 0), (13, 6), (0, 6))]), -0.0075))
    V2.rich_street_block(s, 13, 6, z=-0.009, sides=("L", "R", "B", "F"))
    s.put(S.moped("cap"), 14.0, 4.2, -0.009, 96, "out")
    s.put(S.street_lamp(1.52), 13.7, 6.5, -0.009, 0, "out")
    s.put(S.pot_row(1.4, 3), 5.2, 6.65, -0.009, 0, "out")
    s.floor = []
    return s


# ------------------------------------------------------------------ 2-2 早八的隊伍 (13x8)
def takeaway_22(s, wall, h):
    """飯糰店的木窗：深色木框、捲起來的竹簾、竹片出餐檯，檯頭掛一塊飯糰布"""
    s.solid += hang(wall, TW.serving_frame(h, "woodDark", "woodPale", "red"), h.u)
    # 竹簾捲在窗頂上，兩條紅繩綁著
    L = h.w + 0.10
    roll = [post("woodPale", (-L / 2, 0, 0.075), (L / 2, 0, 0.075), 0.058, 0.058, 12, k=2)]
    for x in (-L * 0.36, -L * 0.12, L * 0.12, L * 0.36):
        roll += B2.wbox_b("red", 0.03, 0.13, 0.13, x, 0, 0.075, 0.05)
    for sg in (-1, 1):
        roll += B2.wbox_b("woodDark", 0.05, 0.17, 0.15, sg * L / 2, 0.01, 0.07, 0.06)
    s.solid += hang(wall, roll, h.u, 2.09)
    # 檯頭和檯側的布
    onigiri = [*B2.wbox("red", 0.58, 0.27, 0.012, 0, -0.135, 0.004, 0.03), S.dot("trim", (0, -0.13), 0.10, 0.014, 18, 0.0), cap("trim", [(-0.085, -0.19, 0.016), (0.085, -0.19, 0.016), (0.0, -0.045, 0.016)], (0, 0, 1), 0.0), *B2.wbox("iron", 0.075, 0.05, 0.006, 0, -0.178, 0.018, 0.0)]
    x1, y1 = s.xy(1.0, 7.0)
    x0, _ = s.xy(0.0, 7.0)
    s.solid += hang(Line(np.array([x0, y1 - 0.012]), np.array([x1, y1 - 0.012])), onigiri, T / 2, 0.475)
    # 窗邊放提袋和吸管的矮架（# 格，不是檯面）
    s.put([*TW.side_rack("woodDark", "woodPale", 0.50, 0.50, 0.28), *move(TW.paper_bags(3), np.eye(3), (0.0, 0.10, 0.31)), *move(TW.napkin_box("red"), np.eye(3), (-0.10, -0.13, 0.31)), *move(TW.straw_cup("trim"), np.eye(3), (0.13, -0.12, 0.31))], 0.46, 4.50)


def shop_2_2_redesign():
    pts = [(0, 0, 0), (11.0, 0, 0), (11.0, 4.0, 0), (13.03, 4.0, 0), (13.03, 8.03, 0), (0, 8.03, 0)]
    s = Shop("2-2", VENUE, M22, pts, lambda x, z: np.full(np.shape(z), HIGH), None, dict(plates=[], wash=None, washed=None), PAL_22)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    g = lambda i: s.seg[(i, "line")]
    wall_m = dict(low=("board", 0.62), rail="woodDark", base="woodDark")

    p_b = g(0)
    h_ent = Hole(s.u(p_b, 3.5, 0), 1.04, -0.012, 1.44, 0.14, glass=False)
    TW.wall_with_openings(s, p_b, [h_ent], coping="cap", **wall_m)
    s.solid += hang(p_b, S.gateway(h_ent, "woodDark"), h_ent.u)
    s.solid += hang(p_b, S.noren(0.96, 0.24, 3, "red"), h_ent.u, 1.38, 0.02)
    # HERO: HUGE 3D SCULPTED TAIWANESE RICE-BALL SIGN (with dark nori + golden pork-floss filling!)
    s.solid += hang(p_b, hero_3d_onigiri_sign_22(), s.u(p_b, 8.0, 0), 1.24, d=0.026)
    s.solid += hang(p_b, S.menu_strips(4, 2, 0.42), s.u(p_b, 1.65, 0), 1.22, d=0.022)

    # Style E UNIQUE window: tall vertical-slat wooden bakery transom!
    p_rc = g(1)
    h_rw = Hole(s.u(p_rc, 11.0, 2.0), 1.22, 0.64, 1.56, 0.0, glass=True)
    s.wall(p_rc, holes=[h_rw], **wall_m)
    s.solid += hang(p_rc, V2.win_vertical_bakery_slats(1.18, 0.90, "woodDark"), h_rw.u, 1.10, 0.02)
    p_st = g(2)
    s.wall(p_st, **wall_m)
    s.solid += hang(p_st, V2.wall_chalkboard_icon(0.76, 0.50, "breakfast"), s.u(p_st, 12.0, 4.0), 1.18, d=0.022)
    p_r = g(3)
    s.wall(p_r, **wall_m)
    s.solid += hang(p_r, V2.jar_bottle_shelf_rich(0.98), s.u(p_r, 13.03, 5.1), 1.14, d=0.020)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 13.03, 6.7), 1.26, d=0.022)

    p_f = g(4)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="woodDark")
    p_l = g(5)
    # 外帶窗 3 格寬（問題 100）：第 1～4 位站在窗外，第 5 位站在後面那扇落地展示窗外
    h_tw = TW.span(s, p_l, 0, 4.50, 0, 7.48, TW.SIDE_SILL, TW.SIDE_TOP)
    h_lw = TW.span(s, p_l, 0, 2.08, 0, 3.47, TW.SIDE_SILL, TW.SIDE_TOP)
    TW.wall_with_openings(s, p_l, [h_tw, h_lw], **wall_m)
    TW.display_window(s, p_l, h_lw, "woodDark", "woodPale")
    takeaway_22(s, p_l, h_tw)
    s.solid += hang(p_l, V2.jar_bottle_shelf_rich(0.54), s.u(p_l, 0, 3.96), 1.16, d=0.020)
    V2.bunting_garland_wall(s, 0.6, 0.22, 2.8, 0.22, h=1.76, cols=("red", "gold", "trim", "wain"))
    V2.bunting_garland_wall(s, 9.25, 0.22, 10.65, 0.22, h=1.78, cols=("gold", "wain", "red", "trim"))
    s.solid += hang(p_b, V2.wall_chalkboard_icon(0.84, 0.56, "breakfast"), s.u(p_b, 5.6, 0), 1.22, d=0.022)
    s.solid += hang(p_b, V2.vintage_wall_sconce_goose("gold"), s.u(p_b, 2.68, 0), 1.32, d=0.020)
    s.band([p_b, p_rc, p_st, p_r, p_l], 1.88, "woodDark")
    ends(s, ((-0.08, 8.08), (13.08, 8.08)))

    for lx, lz in ((4.8, 0.42), (9.9, 0.42)):
        s.put([S.lathe("woodDark", [(0.02, 0.14), (0.14, 0.04), (0.16, 0.0)], 14, (0, 0, 1.48)), S.lathe("gold", [(0.16, 0.01), (0.16, -0.01)], 14, (0, 0, 1.48)), S.lathe("bulb", [(0, -0.02), (0.05, 0.02), (0.04, 0.05)], 10, (0, 0, 1.48), mix=0.0), post("woodDark", (0, 0, 1.62), (0, 0.28, 1.72), 0.012, 0.012, 6, k=2)], lx, lz, 0.0)

    # Counters: L(5,0), D====(2..7,4), =(8,4), =(10,4) — T(9,4) OPEN ON FLOOR!, PP(0,5..6), A(12,5), G(12,6), 1G2C3A4=C=(1..11,7)
    B2.curved_counter_with_rim(s, [(5, 0, 0.08), (6, 0, 0.08), (6, 1, 0.08), (5, 1, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(2, 4, 0.08), (7, 4, 0.08), (7, 5, 0.08), (2, 5, 0.08)], body="cab", top="top", rim="woodDark")
    B2.mount_doors(s, [(x + 0.5, 5 - 0.034 / T, 0, "drawers" if x % 2 else "double", 0.56) for x in range(2, 7)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(8, 4, 0.08), (9, 4, 0.08), (9, 5, 0.08), (8, 5, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(10, 4, 0.08), (11, 4, 0.08), (11, 5, 0.08), (10, 5, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(0, 5, 0), (1, 5, 0.08), (1, 7, 0.08), (0, 7, 0)], body="woodDark", top="woodPale", rim="red", slats_slot="top")
    B2.curved_counter_with_rim(s, [(12, 5, 0.08), (13.02, 5, 0), (13.02, 7, 0), (12, 7, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(1, 7, 0.08), (11, 7, 0.08), (11, 8.02, 0), (1, 8.02, 0)], body="cab", top="top", rim="woodDark")

    # Giant STEAMING 7-tier bamboo steamers + shop-authentic flour sacks & wooden rice barrel!
    s.put(steaming_giant_steamers(7, 0.22), 0.55, 0.55, 0.0)
    s.put(V2.wooden_rice_barrel(), 10.35, 0.52, 0.0)
    s.put(V2.flour_sacks_pair(), 11.48, 4.48, 0.0, -18)
    s.put(S.steamers(4, 0.175), 12.48, 7.45, 0.0)
    s.put(V2.milk_crate_stack("red", "gold"), 0.48, 7.45, 0.0, 14)

    V2.floor_terrazzo_clean(s, 0, 0, 11, 4, "tile", ("wain", "gold", "red", "metalDark"), 280, 221)
    V2.floor_terrazzo_clean(s, 0, 4, 13, 8, "pave", ("wain", "gold", "red", "trim"), 320, 222)
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 0), (11, 0), (11, 4), (13, 4), (13, 8), (0, 8))]), -0.0075))
    V2.rich_street_block_v2(s, 13, 8, z=-0.009, sides=("L", "R", "B", "F"))
    s.put(B2.bicycle_24("red"), 11.8, 2.2, -0.009, 18, "out")
    s.put(S.pot_row(1.4, 2), 6.2, 8.65, -0.009, 0, "out")
    s.put(S.street_lamp(1.52), 13.7, 8.4, -0.009, 0, "out")
    s.floor = []
    return s


# ------------------------------------------------------------------ 2-4 前後場 (16x8)
def takeaway_24(s, wall, h):
    """不鏽鋼外帶窗：窗頂是捲起來的鐵捲門，出餐檯前面貼紅白格子磚"""
    s.solid += hang(wall, TW.serving_frame(h, "metal", "metal", "metalDark"), h.u)
    w = h.w + 0.22
    box = [*B2.wbox_b("metalDark", w, 0.20, 0.13, 0, 0, 0.065, 0.06)]
    for k in range(3):
        box += B2.wbox_b("metal", w - 0.08, 0.040, 0.028, 0, -0.060 + k * 0.060, 0.138, 0.04)
    for sg in (-1, 1):
        box += B2.wbox_b("wain", 0.06, 0.24, 0.17, sg * w / 2, 0, 0.08, 0.06)
    box += B2.wbox_b("red", 0.22, 0.045, 0.05, 0, -0.118, 0.11, 0.0)
    s.solid += hang(wall, box, h.u, 1.72)
    # 出餐檯前面：兩排紅白格子磚，上下壓不鏽鋼條
    front = Line(s.xy(11.0, 1 - 0.034 / T), s.xy(13.0, 1 - 0.034 / T))
    n, step = 14, (front.L - 0.10) / 14
    face = [*B2.wbox_b("metal", front.L - 0.06, 0.345, 0.016, 0, 0.265, 0.0, 0.05), *B2.wbox_b("metalDark", front.L - 0.06, 0.03, 0.026, 0, 0.445, 0.004, 0.05), *B2.wbox_b("metalDark", front.L - 0.06, 0.03, 0.026, 0, 0.098, 0.004, 0.05)]
    for r in range(3):
        for k in range(n):
            x = -front.L / 2 + 0.05 + step * (k + 0.5)
            face.append(S.quad("red" if (k + r) % 2 else "trim", [(x - step / 2, 0.118 + r * 0.104, 0.0095), (x + step / 2, 0.118 + r * 0.104, 0.0095), (x + step / 2, 0.222 + r * 0.104, 0.0095), (x - step / 2, 0.222 + r * 0.104, 0.0095)], (0, 0, 1), 0.03))
    s.solid += hang(front, face, front.L / 2)


def shop_2_4_redesign():
    pts = [(0, 0, 0), (16.03, 0, 0), (16.03, 8.03, 0), (3.0, 8.03, 0), (3.0, 6.0, 0), (0, 6.0, 0)]
    s = Shop("2-4", VENUE, M24, pts, lambda x, z: np.full(np.shape(z), HIGH), None, dict(plates=[], wash=None, washed=None), PAL_24)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    g = lambda i: s.seg[(i, "line")]
    wall_m = dict(low=("tile", 0.62), rail="metal", base="metalDark")

    p_b = g(0)
    h_ent = Hole(s.u(p_b, 4.5, 0), 1.04, -0.012, 1.44, 0.14, glass=False)
    # 外帶窗 2.5 格寬（問題 100）：前兩位站在廚房這扇窗外，再來兩位、最後一位站在用餐區兩扇低玻璃窗外
    h_tw = TW.span(s, p_b, 10.75, 0, 13.25, 0, TW.BACK_SILL, TW.BACK_TOP)
    h_dw = TW.span(s, p_b, 6.72, 0, 8.56, 0, TW.BACK_SILL, 1.50)
    h_bw = TW.span(s, p_b, 1.35, 0, 3.05, 0, TW.BACK_SILL, 1.50)
    TW.wall_with_openings(s, p_b, [h_bw, h_ent, h_dw, h_tw], **wall_m)
    for h in (h_bw, h_dw):
        TW.display_window(s, p_b, h, "metal", "trim", bars=(0.0,))
    takeaway_24(s, p_b, h_tw)
    s.solid += hang(p_b, S.gateway(h_ent, "metalDark"), h_ent.u)
    s.solid += hang(p_b, S.noren(0.96, 0.24, 3, "wain"), h_ent.u, 1.38, 0.02)
    s.solid += hang(p_b, hero_hanging_pans_rack_24(1.50), s.u(p_b, 14.68, 0), 1.30, d=0.024)
    s.solid += hang(p_b, V2.jar_bottle_shelf_rich(0.74), s.u(p_b, 5.93, 0), 1.02, d=0.020)
    s.solid += hang(p_b, S.menu_strips(3, 3, 0.42), s.u(p_b, 9.55, 0), 1.24, d=0.022)
    s.solid += hang(p_b, V2.vintage_wall_sconce_goose("gold"), s.u(p_b, 0.72, 0), 1.38, d=0.020)
    V2.bunting_garland_wall(s, 0.4, 0.20, 8.9, 0.20, h=1.80, cols=("wain", "trim", "gold", "red"))

    p_r = g(1)
    h_rw = Hole(s.u(p_r, 16.03, 3.8), 1.28, 0.64, 1.54, 0.0, glass=True)
    s.wall(p_r, holes=[h_rw], **wall_m)
    s.solid += hang(p_r, V2.win_steel_panoramic_3(1.24, 0.88, "metal"), h_rw.u, 1.09, 0.02)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 16.03, 6.2), 1.26, d=0.022)
    s.solid += hang(p_r, V2.wall_chalkboard_icon(0.84, 0.56, "breakfast"), s.u(p_r, 16.03, 1.55), 1.24, d=0.022)

    p_f = g(2)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="metal")
    # 左下缺角朝鏡頭的三段做成半高牆，才看得到後面的座位（問題 77）；高牆、矮牆、轉角都收在柱子上
    low_m = dict(low=("tile", 0.54), rail="metal", base="metalDark", outer="wain", coping="cap")
    TW.low_wall(s, 3.0, 8.03, 3.0, 6.0, **low_m)
    TW.low_wall(s, 3.0, 6.0, 0.0, 6.0, **low_m)
    TW.low_wall(s, 0.0, 6.0, 0.0, 4.4, **low_m)
    for nx, nz in ((2.893, 8.10), (2.893, 6.107), (-0.107, 6.107)):
        TW.newel(s, nx, nz, "cap", "metal")
    s.put(V2.layered_shrub_planter(1.18, "red"), 1.5, 6.62, -0.009, 0, "out")
    # 缺角外面原本是一整片深灰空地（問題 80）：鋪成門口的小廣場
    s.out += slabs(s, [(-0.09, 7.62), (2.79, 7.62)], 1.21, -0.007, 0.54, slots=("paveB", "trimDeep"), seed=36)
    s.put(S.easel_2(0.46, 0.30, "lunch"), 2.25, 7.62, -0.007, -12, "out")
    s.put(S.pot_plant("leafy", 1.0, 3), 0.35, 7.55, -0.007, 0, "out")

    p_l = TW.part_of(g(5), s.u(g(5), 0, 4.4), g(5).L)
    h_lw = Hole(s.u(p_l, 0, 2.8), 1.28, 0.64, 1.54, 0.0, glass=True)
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, V2.win_steel_panoramic_3(1.24, 0.88, "metal"), h_lw.u, 1.09, 0.02)
    s.band([p_b, p_r, p_l], 1.88, "metalDark")
    ends(s, ((-0.10, 4.42), (16.08, 8.08)), slot="cap")

    # 用餐區和廚房中間走得過去（問題 78）：只在垃圾桶旁留一小段矮隔牆，地面用一條金屬壓條分開兩種地板
    s.put([*B2.wbox("wain", 0.15, 0.66, 0.80, 0, 0, 0.40, 0.06), *B2.wbox_b("metal", 0.21, 0.70, 0.045, 0, 0, 0.82, 0.05)], 9.0, 0.45)
    TW.newel(s, 9.0, 0.90, "cap", "metal", h=0.90)
    _, seam0 = s.xy(9.0, 1.0)
    seam_x, seam1 = s.xy(9.0, 8.0)
    s.solid += B2.wbox("metal", 0.05, seam0 - seam1, 0.010, seam_x, (seam0 + seam1) / 2, 0.005, 0.1)

    for lx, lz in ((3.42, 0.42), (10.16, 0.42)):
        s.put([S.lathe("metal", [(0.02, 0.14), (0.14, 0.02)], 12, (0, 0, 1.50)), S.blob("bulb", (0, 0, 1.44), (0.08, 0.08, 0.08), 12, 8, mix=0.0), post("metalDark", (0, 0, 1.64), (0, 0.28, 1.72), 0.012, 0.012, 6, k=2)], lx, lz, 0.0)

    # Counters: LPPGG(10..15,0) — T(9,0) OPEN ON FLOOR!, M6GD45(15,1..7), pass =(9..13,4), C(9,5), island GG(12..14,2), front =1C2A3(9..15,7)
    B2.curved_counter_with_rim(s, [(10, 0, 0.06), (15, 0, 0.06), (15, 1, 0.06), (10, 1, 0.06)], body="cab", top="top", rim="metalDark")
    B2.mount_doors(s, [(x + 0.5, 1 - 0.034 / T, 0, "drawers" if x % 2 else "double", 0.56) for x in (10, 13, 14)], panel="cabDoor", frame="cab", accent="metal", metal="knob")
    B2.curved_counter_with_rim(s, [(15, 1, 0.06), (16.02, 1, 0), (16.02, 7, 0), (15, 7, 0.06)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(9, 4, 0.06), (13, 4, 0.06), (13, 5, 0.06), (9, 5, 0.06)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(9, 5, 0.06), (10, 5, 0.06), (10, 6, 0.06), (9, 6, 0.06)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(12, 2, 0.06), (14, 2, 0.06), (14, 3, 0.06), (12, 3, 0.06)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(9, 7, 0.06), (15, 7, 0.06), (15, 8.02, 0), (9, 8.02, 0)], body="cab", top="top", rim="metalDark")

    # Shop-authentic stainless utility cart, mop bucket, gas bottle (varied props!)
    # 靠牆那一圈走得到（問題 100），只有四個角落擺了東西才過不去：推車、收音機櫃、盆栽、水桶
    s.put(V2.stainless_utility_cart(), 0.52, 0.52, 0.0, 12)
    s.put(V2.mop_bucket_prop("wain"), 3.48, 7.45, 0.0, 28)
    s.put(S.pot_plant("leafy", 1.5, 5), 0.50, 5.50)
    s.put(S.umbrella_stand(), 3.82, 7.72)
    s.put(S.steamers(4, 0.16), 15.48, 0.48, 0.0)
    s.put(V2.milk_crate_stack("wain", "metalDark"), 15.48, 7.45, 0.0, -14)
    s.put([*B2.wbox_b("wain", 0.48, 0.32, 0.38, 0, 0, 0.19, 0.06), *move(V2.vintage_radio_box(), np.eye(3), (0, 0, 0.38))], 8.42, 0.42, 0.0)

    # Z-fight-free floors (non-overlapping exact rects, 5mm separation!)
    with TW.evenly_shaded(s):
        V2.floor_terrazzo_clean(s, 0, 0, 9, 6, "pave", ("wain", "gold", "red", "trim"), 280, 241)
        V2.floor_terrazzo_clean(s, 3, 6, 9, 8, "pave", ("wain", "gold", "red", "trim"), 120, 242)
    V2.floor_soft_slabs_clean(s, 9, 0, 16, 8, "tile", "tileB", "grout", sz=0.58, seed=243)
    s.solid.append(lid("grout", np.array([s.xy(*q) for q in ((0, 0), (16, 0), (16, 8), (3, 8), (3, 6), (0, 6))]), -0.0075))
    V2.rich_street_block_v2(s, 16, 8, z=-0.009, sides=("L", "R", "B", "F"))
    s.put(B2.tw_mailbox_24(), 16.55, 5.8, -0.009, -90, "out")
    s.put(B2.bicycle_24("water"), 17.0, 3.6, -0.009, 96, "out")
    s.put(S.street_lamp(1.52), 16.6, 8.4, -0.009, 0, "out")
    s.put(S.pot_row(1.4, 4), 7.8, 8.65, -0.009, 0, "out")
    s.floor = []
    return s


# ------------------------------------------------------------------ 2-5 校門口 (17x8, ONE continuous unified model!)
# ───────── 2-5 校門口：早餐攤和內外分隔（問題 107）。局部座標：x 東、y 北、z 上，公尺 ─────────
def stripes_25(width, depth, height, y, z, n=8):
    """紅白直條布：攤車正面、棚子、備餐檯正面同一款，看得出是一組"""
    w = width / n
    return [q for i in range(n) for q in B2.wbox_b("trim" if i % 2 else "red", w, depth, height, -width / 2 + w * (i + .5), y, z, .04)]


def wheel_25(x, y, z, r=.13):
    flat = lambda parts: [q for p in parts for q in (p if isinstance(p, list) else [p])]
    return [*move(flat(B2.cyl_z("iron", r, .05, 16, cap_bot=True)), B2.rot_x(90), (x, y, z)),
            *move(flat(B2.cyl_z("gold", r * .35, .02, 10, cap_bot=True)), B2.rot_x(90), (x, y - .05, z))]


def stall_cart_25():
    """兩格寬的早餐攤車：車身、輪子、後面兩根柱子撐著條紋棚，正面一塊空白板（之後放預約）。

    車頂高 0.52：上面那兩個菜架由遊戲畫。棚子在後半格不擋菜架，高度壓在 1.0 左右，
    才不會擋到站在攤車後面的人（test shop-walls）；板子放正面，「攤位 0/6」的牌子蓋不到。
    """
    out = [*B2.wbox_b("woodDark", 1.44, .60, .04, 0, 0, .14, .05),
           *B2.wbox_b("red", 1.40, .56, .34, 0, 0, .31, .06),
           *B2.wbox_b("wood", 1.46, .64, .035, 0, 0, .50, .04)]
    # 空白板：木框、米白板面，什麼都不寫
    out += [*B2.wbox_b("woodDark", .74, .04, .24, 0, -.29, .27, .04), *B2.wbox_b("trim", .66, .02, .18, 0, -.31, .27, .02)]
    # 車頂前緣垂一條紅白布：棚子被牌子蓋住時也看得出是攤販
    out += stripes_25(1.46, .03, .11, -.33, .455, 14)
    for x in (-.52, .52):
        out += wheel_25(x, -.30, .13)
    for x in (-.69, .69):
        out.append(post("woodDark", (x, .31, .50), (x, .31, .96), .022, .022, 8, k=2))
    out += stripes_25(1.46, .28, .045, .23, .98)
    out += stripes_25(1.46, .025, .09, .085, .935, 16)
    return out


def divider_25():
    """(9,3)～(9,5) 走不到的三格：矮磚牆分開店裡和校門口，上面放保溫箱、紙袋、菜單板（看得到的都拿不走）"""
    out = [*B2.wbox_b("brick", .52, 2.18, .46, 0, 0, .23, .08),
           *B2.wbox_b("trim", .60, 2.24, .05, 0, 0, .485, .04)]
    # 蓋著的保溫箱
    out += [*B2.wbox_b("red", .40, .52, .24, 0, -.62, .63, .05), *B2.wbox_b("trim", .43, .55, .06, 0, -.62, .78, .03),
            *B2.wbox_b("woodDark", .16, .05, .035, 0, -.62, .83, .02)]
    # 一疊摺好的牛皮紙袋
    for i, (dx, turn_by) in enumerate(((0, 0), (.015, 6), (-.012, -5))):
        out += move(B2.wbox_b("wood", .26, .34, .04, 0, 0, 0, .04 + i * .03), turn(math.radians(turn_by)), (dx, .02, .53 + i * .042))
    # 立著的小菜單板
    out += [*B2.wbox_b("woodDark", .42, .05, .36, 0, .66, .69, .05), *B2.wbox_b("iron", .34, .02, .28, 0, .63, .69, .03)]
    for i, w in enumerate((.24, .18, .22)):
        out += B2.wbox_b("trim", w, .012, .028, -.02, .615, .77 - i * .08, .02)
    return out


def menu_stand_25():
    """落地菜單板：兩腳、深色板面、三道粉筆線"""
    out = [post("woodDark", (x, 0, 0), (x, 0, .62), .022, .022, 8, k=2) for x in (-.30, .30)]
    out += [*B2.wbox_b("woodDark", .74, .05, .42, 0, 0, .56, .05), *B2.wbox_b("iron", .64, .02, .32, 0, -.03, .56, .03)]
    for i, w in enumerate((.40, .30, .36)):
        out += B2.wbox_b("trim", w, .012, .03, -.04, -.045, .65 - i * .09, .02)
    out += [*B2.wbox_b("red", .74, .07, .06, 0, 0, .80, .04)]
    return out


def school_sign_25():
    """路邊的黃色菱形告示牌（不寫字）"""
    diamond = move(B2.wbox_b("gold", .34, .04, .34, 0, 0, 0, .04), B2.rot_y(45), (0, -.02, 1.02))
    return [post("iron", (0, 0, 0), (0, 0, 1.0), .025, .025, 8, k=2), *diamond,
            *B2.wbox_b("iron", .06, .012, .14, 0, -.048, 1.05, .02), *B2.wbox_b("iron", .06, .012, .05, 0, -.048, .92, .02),
            *B2.wbox_b("woodDark", .20, .20, .05, 0, 0, .025, .05)]


def bench_25():
    """長凳上放兩個蓋著的保溫箱"""
    out = [*B2.wbox_b("wood", 1.10, .34, .05, 0, 0, .27, .05)]
    for x in (-.45, .45):
        out += B2.wbox_b("woodDark", .07, .30, .25, x, 0, .125, .05)
    for x, slot in ((-.28, "grass"), (.24, "red")):
        out += [*B2.wbox_b(slot, .40, .30, .22, x, 0, .41, .05), *B2.wbox_b("trim", .43, .33, .05, x, 0, .545, .03),
                *B2.wbox_b("woodDark", .14, .04, .03, x, 0, .585, .02)]
    return out


def shop_2_5_unified():
    """Single continuous 17x8 school-gate breakfast shop + courtyard model (ZERO void edges, ONE palette!)."""
    pts = [(0, 0, 0), (17.03, 0, 0), (17.03, 8.03, 0), (0, 8.03, 0)]
    s = Shop("2-5", VENUE, M25, pts, lambda x, z: np.full(np.shape(z), HIGH), None, dict(plates=[], wash=None, washed=None), PAL_25)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    g = lambda i: s.seg[(i, "line")]
    wall_m = dict(low=("brick", 0.60), rail="trim", base="woodDark")

    # Continuous back wall x=0..17: shop sash window + bulletin board + menu + rich shelf + chalkboard + bunting + sconces + ONE big school clock!
    p_b = g(0)
    h_bw = Hole(s.u(p_b, 2.2, 0), 1.18, 0.64, 1.56, 0.0, glass=True)
    s.wall(p_b, holes=[h_bw], **wall_m)
    s.solid += hang(p_b, V2.win_campus_double_hung(1.14, 0.90, "trim", "brick"), h_bw.u, 1.10, 0.02)
    s.solid += hang(p_b, V2.campus_bulletin_board(1.42, 0.72), s.u(p_b, 5.8, 0), 1.24, d=0.024)
    s.solid += hang(p_b, S.menu_strips(4, 1, 0.42), s.u(p_b, 8.2, 0), 1.22, d=0.022)
    # Rich campus morning-market back wall behind JJ stall!
    s.solid += hang(p_b, V2.jar_bottle_shelf_rich(1.06), s.u(p_b, 10.6, 0), 1.04, d=0.020)
    s.solid += hang(p_b, B2.schoolbag_hooks_25(), s.u(p_b, 12.1, 0), 1.06, d=0.024)
    s.solid += hang(p_b, V2.wall_chalkboard_icon(0.84, 0.56, "breakfast"), s.u(p_b, 13.55, 0), 1.22, d=0.022)
    # ONLY big campus clock on the whole level, flanked by brass gooseneck sconces!
    s.solid += hang(p_b, hero_school_clock_25(0.52), s.u(p_b, 15.2, 0), 1.32, d=0.026)
    s.solid += hang(p_b, V2.vintage_wall_sconce_goose("gold"), s.u(p_b, 14.42, 0), 1.44, d=0.020)
    s.solid += hang(p_b, V2.vintage_wall_sconce_goose("gold"), s.u(p_b, 16.02, 0), 1.44, d=0.020)
    V2.bunting_garland_wall(s, 9.8, 0.22, 16.7, 0.22, h=1.74, cols=("red", "gold", "trim", "grass"))

    # Right school gate wall: brick + green iron fence, richly dressed brick pillars, open double wrought-iron gates!
    p_r = g(1)
    h_gate = Hole(s.u(p_r, 17.03, 4.5), 1.56, -0.012, 1.72, 0.0, glass=False)
    s.wall(p_r, holes=[h_gate], low=("brick", 0.88), rail="trim", base="woodDark", tall=1.22, coping="trim")
    for fz0, fz1 in ((0.4, 3.3), (5.7, 7.6)):
        for zz in np.arange(fz0, fz1, 0.34):
            fx, fy = s.xy(17.03, zz)
            s.solid.append(post("grass", (fx, fy, 1.22), (fx, fy, 1.72), 0.018, 0.018, 6, k=2))
        fx0, fy0 = s.xy(17.03, fz0)
        _, fy1 = s.xy(17.03, fz1)
        s.solid.append(post("grass", (fx0, fy0, 1.66), (fx0, fy1, 1.66), 0.022, 0.022, 6, k=2))
    for gz in (3.42, 5.58):
        s.put([
            *B2.wbox_b("trim", 0.62, 0.62, 0.14, 0, 0, 0.07, 0.04),   # carved stone base plinth!
            *B2.wbox_b("brick", 0.56, 0.56, 1.78, 0, 0, 1.03, 0.08),
            *B2.wbox_b("trim", 0.59, 0.59, 0.08, 0, 0, 1.12, 0.04),   # mid brick belt trim!
            *B2.wbox_b("trim", 0.68, 0.68, 0.14, 0, 0, 1.99, 0.06),
            *B2.wbox_b("grass", 0.44, 0.44, 0.16, 0, 0, 2.14, 0.04),
            S.blob("gold", (0, 0, 2.30), (0.10, 0.10, 0.10), 12, 8, mix=0.0),
            # Side wrought-iron glowing pillar lantern sconce!
            post("iron", (-0.28, 0, 1.56), (-0.42, 0, 1.56), 0.015, 0.015, 6, k=2),
            S.blob("bulb", (-0.42, 0, 1.48), (0.068, 0.068, 0.082), 10, 8, mix=0.0),
            S.lathe("grass", [(0.02, 0.08), (0.09, 0.0)], 10, (-0.42, 0, 1.54)),
        ], 16.92, gz, 0.0)
    for gz, yaw in ((3.72, -55), (5.28, 55)):
        leaf = [
            *B2.wbox_b("grass", 0.68, 0.04, 0.08, 0.34, 0, 0.12, 0.06),
            *B2.wbox_b("grass", 0.68, 0.04, 0.08, 0.34, 0, 1.24, 0.06),
            *[post("grass", (0.08 + k * 0.12, 0, 0.12), (0.08 + k * 0.12, 0, 1.38), 0.015, 0.015, 6, k=2) for k in range(5)],
        ]
        s.put(leaf, 17.08, gz, 0.0, yaw, "out")
    s.solid += hang(p_r, hero_school_gate_crest_25(), s.u(p_r, 17.03, 2.15), 1.12, d=0.028)

    # Continuous front low wall x=0..17
    p_f = g(2)
    s.wall(p_f, None, base=False, outer="brick", tall=0.42, coping="trim")

    # Left shop wall
    p_l = g(3)
    h_lw = Hole(s.u(p_l, 0, 3.6), 1.22, 0.64, 1.56, 0.0, glass=True)
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, V2.win_campus_double_hung(1.18, 0.90, "trim", "brick"), h_lw.u, 1.10, 0.02)
    s.solid += hang(p_l, S.wall_fan(0.17), s.u(p_l, 0, 5.8), 1.26, d=0.022)
    s.band([p_b, p_l], 1.88, "cap")
    ends(s, ((-0.08, 8.08), (17.08, 8.08)))

    # Richly dressed brick dividing column on #(9,1) w/ plinth, chalkboard menu & brass wall sconce!
    px_d, py_d = s.xy(9.5, 1.5)
    s.solid += B2.wbox_b("trim", 0.62, 0.62, 0.14, px_d, py_d, 0.07, 0.04)
    s.solid += B2.wbox_b("brick", 0.56, 0.56, 1.04, px_d, py_d, 0.66, 0.08)
    s.solid += B2.wbox_b("trim", 0.66, 0.66, 0.09, px_d, py_d, 1.22, 0.04)
    s.solid += B2.wbox_b("grass", 0.44, 0.44, 0.10, px_d, py_d, 1.31, 0.04)
    s.solid += move(V2.wall_chalkboard_icon(0.46, 0.34, "breakfast"), B2.rot_x(90), (px_d, py_d - 0.30, 0.86))
    s.solid += move([post("iron", (0.28, 0, 0), (0.40, 0, 0.06), 0.014, 0.014, 6, k=2), S.blob("bulb", (0.40, 0, 0.0), (0.06, 0.06, 0.07), 10, 8, mix=0.0)], np.eye(3), (px_d, py_d, 1.12))

    for lx, lz in ((3.2, 0.42), (7.6, 0.42)):
        s.put([S.lathe("grass", [(0.02, 0.14), (0.14, 0.02)], 12, (0, 0, 1.50)), S.blob("bulb", (0, 0, 1.44), (0.075, 0.075, 0.075), 12, 8, mix=0.0), post("iron", (0, 0, 1.64), (0, 0.28, 1.72), 0.012, 0.012, 6, k=2)], lx, lz, 0.0)

    # Counters + RICH walnut-trimmed JJ morning-market stall base pad (exact footprint 11..13, 3..4!)
    B2.curved_counter_with_rim(s, [(1, 0, 0.06), (9, 0, 0.06), (9, 1, 0.06), (1, 1, 0.06)], body="cab", top="top", rim="cap")
    B2.mount_doors(s, [(x + 0.5, 1 - 0.034 / T, 0, "drawers" if x % 2 else "double", 0.56) for x in range(1, 9)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(0, 1, 0.06), (1, 1, 0.06), (1, 7, 0.06), (0, 7, 0.06)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(3, 3, 0.08), (5, 3, 0.08), (5, 5, 0.08), (3, 5, 0.08)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(6, 2, 0.06), (7, 2, 0.06), (7, 5, 0.06), (6, 5, 0.06)], body="cab", top="top", rim="cap")  # 問題 103：往上接兩格
    B2.curved_counter_with_rim(s, [(2, 2, 0.08), (3, 2, 0.08), (3, 3, 0.08), (2, 3, 0.08)], body="cab", top="top", rim="cap")  # 問題 103
    B2.mount_doors(s, [(2.5, 3 - 0.034 / T, 0, "drawers", 0.56), (6.5, 5 - 0.034 / T, 0, "double", 0.56)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(8, 5, 0.06), (9, 5, 0.06), (9, 6, 0.06), (8, 6, 0.06)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(1, 7, 0.06), (5, 7, 0.06), (5, 8.02, 0), (1, 8.02, 0)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(6, 7, 0.06), (8, 7, 0.06), (8, 8.02, 0), (6, 8.02, 0)], body="cab", top="top", rim="cap")
    s.step([(11, 3, 0), (13, 3, 0), (13, 4, 0), (11, 4, 0)], 0.06, "woodDark", "wood", 0.08)
    for cx_b, cz_b in ((11.08, 3.08), (12.92, 3.08), (11.08, 3.92), (12.92, 3.92)):
        bx, by = s.xy(cx_b, cz_b)
        s.solid.append(S.blob("gold", (bx, by, 0.068), (0.045, 0.045, 0.025), 10, 6, mix=0.0))

    # 校門口的早餐攤、內外分隔、備餐檯（N 4,4）正面同款條紋布（問題 107）
    s.put(stall_cart_25(), 12.0, 3.5)
    s.put(divider_25(), 9.5, 4.5)
    s.put(stripes_25(.66, .02, .26, 0, 0), 4.5, 5 - .022 / T, .24)

    # Grouped lively breakfast-stall plaza props strictly in NON-WALKABLE # wall rims/corners!
    s.put(V2.milk_crate_stack("grass", "gold"), 0.48, 0.48, 0.0)
    s.put(V2.mop_bucket_prop("grass"), 0.48, 7.46, 0.0, 20)
    # Front wall # rim (r07: x=9..16): varied clusters of layered flower planters, A-frame easel, wooden bench & milk crates!
    s.put(menu_stand_25(), 11.4, 7.45)
    s.put(bench_25(), 14.6, 7.45)
    s.put(V2.campus_aframe_easel(), 13.0, 7.34, 0.0, 12)
    s.put(S.umbrella_stand(), 9.48, 7.46, 0.0)
    s.put(V2.milk_crate_stack("grass", "trim"), 16.38, 7.44, 0.0, -14)
    # Back wall # rim (r00: x=10..16): wooden stool stack + lush blossom planter!
    s.put(V2.layered_shrub_planter(1.06, "gold"), 16.12, 0.56, 0.0, -90)
    s.put(S.stool_stack(4, "red", 0.23), 15.80, 7.42, 0.0, 12)
    s.put(school_sign_25(), 16.38, 1.85)
    s.put(menu_stand_25(), 16.38, 6.35, 0.0, -90)
    # Cute subtle cream stepping stones embedded flat guiding gate -> stall -> shop (even spacing, zero dark border!)
    for sx_p, sz_p in ((15.6, 4.5), (14.4, 4.5), (10.3, 4.5), (12.0, 2.25), (12.0, 5.25)):
        mx, my = s.xy(sx_p, sz_p)
        s.solid.append(S.quad("trim", [(mx - 0.30, my - 0.22, 0.0065), (mx + 0.30, my - 0.22, 0.0065), (mx + 0.30, my + 0.22, 0.0065), (mx - 0.30, my + 0.22, 0.0065)], (0, 0, 1), 0.04))

    # ONE unified floor: terrazzo shop (0..9.5) + WARM terracotta-brick campus plaza (9.5..17)!
    V2.floor_terrazzo_clean(s, 0, 0, 9.5, 8, "tile", ("grass", "brick", "gold", "trim"), 340, 251)
    V2.floor_brick_clean(s, 9.5, 0, 17, 8, "pave", "paveB", "paveDeep", seed=255)
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 0), (17, 0), (17, 8), (0, 8))]), -0.0075))

    # WIDE seamless campus exterior w/ UPGRADED varied pitched-roof neighbors + fluffy 9-puff trees!
    z = -0.009
    s.out.append(ground(s, "road", [(-12, -10), (32, -10), (32, 18), (-12, 18)], z - 0.005, mix=0.06))
    s.out += slabs(s, [(-4.0, 9.1), (22.0, 9.1)], 1.25, z + 0.002, 0.62, slots=("paveB", "trimDeep"), seed=256)
    s.out += slabs(s, [(-1.3, 9.2), (-1.3, -1.8)], 0.95, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=257, off=-0.95)
    s.out += slabs(s, [(17.7, 11.8), (17.7, -3.0)], 1.25, z + 0.002, 0.62, slots=("paveB", "trimDeep"), seed=258)
    s.out += slabs(s, [(-3.0, -1.1), (19.0, -1.1)], 0.95, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=259)
    pal_w, pal_r, pal_s = ("brick", "trimDeep", "wainB"), ("grass", "gold", "brick"), ("red", "gold", "grass")
    for i, zz in enumerate(np.arange(0.6, 8.8, 2.35)):
        px, py = s.xy(-2.65, zz)
        aw = ("grass" if i % 2 else "red", "trim", "gold", "trim")
        s.out += move(V2._neighbor_house(pal_w[i % 3], pal_r[i % 3], aw, pal_s[i % 3], 1.02 + (i % 3) * 0.14, "L", i + 1), np.eye(3), (px, py, z))
    for i, xx in enumerate(np.arange(0.5, 19.5, 2.9)):
        px, py = s.xy(xx, -2.15)
        aw = ("gold" if i % 2 else "grass", "trim", "brick", "trim")
        s.out += move(V2._neighbor_house(pal_w[(i + 1) % 3], pal_r[(i + 2) % 3], aw, pal_s[(i + 1) % 3], 1.04 + (i % 3) * 0.14, "L", i + 11), turn(math.radians(-90)), (px, py, z))
    # Campus park lawn + lush 9-puff trees + street shrubs + yellow crossing!
    s.out.append(ground(s, "grass", [(21.2, -5.0), (29.0, -5.0), (29.0, 13.0), (21.2, 13.0)], z + 0.001, mix=0.14))
    for k in range(4):
        mx, my = s.xy(19.9, 3.1 + k * 0.85)
        s.out.append(S.quad("gold", [(mx - 0.62, my - 0.16, z + 0.003), (mx + 0.62, my - 0.16, z + 0.003), (mx + 0.62, my + 0.16, z + 0.003), (mx - 0.62, my + 0.16, z + 0.003)], (0, 0, 1), 0.02))
    s.put(V2.campus_tree(1.88, 0.72), 18.6, 0.8, z, 0, "out")
    s.put(V2.campus_tree(1.78, 0.66), 18.6, 7.6, z, 20, "out")
    s.put(V2.campus_tree(1.94, 0.76), 22.8, 2.2, z, 35, "out")
    s.put(V2.campus_tree(1.82, 0.70), 22.8, 6.4, z, 15, "out")
    s.put(V2.layered_shrub_planter(1.30, "red"), 19.6, 8.8, z, 0, "out")
    s.put(V2.layered_shrub_planter(1.10, "gold"), 12.2, 8.8, z, 0, "out")
    s.put(B2.traffic_cone_25(), 18.1, 3.05, z, 0, "out")
    s.put(B2.traffic_cone_25(), 18.1, 5.95, z, 0, "out")
    s.put(B2.bicycle_24("red"), 18.2, 2.0, z, 96, "out")
    s.put(S.moped("red"), -1.2, 6.2, z, 88, "out")
    s.put(S.street_lamp(1.56), 17.6, 8.8, z, 0, "out")
    s.floor = []
    return s


# ------------------------------------------------------------------ 2-6 Bespoke Brunch Cafe Wall Decor (UNIQUE, ZERO copy-paste, ZERO text!)
def _hanging_ceramic_plate(r=0.14, rim_slot="wain", art_kind=0):
    """Hand-painted café ceramic wall plate in K.hang() frame (x=along, y=UP, z=outward)."""
    out = [
        S.dot(rim_slot, (0, 0), r, 0.016, 16, 0.04),
        S.dot("trim", (0, 0), r * 0.80, 0.022, 16, 0.01),
    ]
    if art_kind == 0:  # sunny-side-up egg
        out.append(S.dot("gold", (0.01, 0.0), r * 0.34, 0.027, 12, 0.0))
        out.append(S.dot("foam", (-0.02, 0.02), r * 0.10, 0.030, 8, 0.0))
    elif art_kind == 1:  # botanical leaf medallion
        out += [
            S.dot("grass", (-r * 0.20, 0.0), r * 0.22, 0.026, 8, 0.02),
            S.dot("leafB", (r * 0.20, 0.0), r * 0.22, 0.026, 8, 0.02),
            S.dot("red", (0.0, r * 0.16), r * 0.14, 0.029, 8, 0.0),
        ]
    elif art_kind == 2:  # warm morning stripes
        for ky, sl in ((-0.32, "gold"), (0.0, "red"), (0.32, "wain")):
            out += B2.wbox(sl, r * 1.15, r * 0.18, 0.012, 0, r * ky, 0.025, 0.02)
    else:  # sunburst dots
        out.append(S.dot("gold", (0, 0), r * 0.24, 0.027, 10, 0.0))
        for k in range(6):
            a = k * math.tau / 6
            out.append(S.dot("red" if k % 2 else "wain", (math.cos(a) * r * 0.48, math.sin(a) * r * 0.48), r * 0.11, 0.027, 8, 0.0))
    return out


def brunch_plate_cluster_26(seed=0):
    """Asymmetrical trio of hand-painted café ceramic wall plates."""
    return [
        *move(_hanging_ceramic_plate(0.16, "wain", seed % 4), np.eye(3), (-0.18, 0.10, 0.0)),
        *move(_hanging_ceramic_plate(0.13, "gold", (seed + 1) % 4), np.eye(3), (0.14, 0.20, 0.0)),
        *move(_hanging_ceramic_plate(0.11, "red", (seed + 2) % 4), np.eye(3), (0.10, -0.14, 0.0)),
    ]


def brunch_arched_mirror_26(w=0.68, h=0.92):
    """Brass-framed arched café wall mirror with soft sky glass reflection & tiny ivy sprig."""
    out = [
        *B2.wbox_b("gold", w + 0.08, h * 0.72, 0.036, 0, -h * 0.14, 0.018, 0.04),
        *move([S.dot("gold", (0, 0), (w + 0.08) * 0.5, 0.036, 18, 0.04)], np.eye(3), (0, h * 0.22, 0.0)),
        *B2.wbox("glass", w - 0.04, h * 0.66, 0.042, 0, -h * 0.14, 0.022, 0.0),
        *move([S.dot("glass", (0, 0), (w - 0.04) * 0.5, 0.042, 18, 0.0)], np.eye(3), (0, h * 0.22, 0.0)),
        # Diagonal sunlit sheen streaks across mirror glass
        *move(B2.wbox("shine", 0.08, h * 0.62, 0.046, 0, 0, 0.024, 0.0), turn(math.radians(24)), (-0.10, -0.04, 0.0)),
        *move(B2.wbox("shine", 0.04, h * 0.42, 0.046, 0, 0, 0.024, 0.0), turn(math.radians(24)), (0.10, 0.06, 0.0)),
    ]
    return out


def brunch_gallery_wall_26():
    """2-6 2F HERO asymmetrical café gallery wall: 5 varied wood-framed graphic brunch/botanical art prints!"""
    def frame(w, h, fg, bg, kind):
        p = [
            *B2.wbox_b(fg, w + 0.07, h + 0.07, 0.032, 0, 0, 0.016, 0.06),
            *B2.wbox(bg, w, h, 0.038, 0, 0, 0.020, 0.02),
        ]
        z = 0.040
        if kind == "egg":
            p += [S.dot("iron", (0, -0.02), min(w, h) * 0.34, z, 14, 0.04), S.dot("foam", (0, -0.02), min(w, h) * 0.24, z + 0.004, 12, 0.0), S.dot("gold", (0.02, 0.0), min(w, h) * 0.12, z + 0.008, 10, 0.0)]
        elif kind == "cup":
            p += [*B2.wbox("trim", 0.18, 0.20, 0.014, 0, -0.04, z, 0.02), *B2.wbox("wain", 0.19, 0.08, 0.018, 0, -0.04, z + 0.002, 0.02), S.line("foam", [(-0.04, 0.10), (-0.01, 0.16), (-0.04, 0.21)], 0.016, z + 0.004), S.line("foam", [(0.05, 0.10), (0.08, 0.16), (0.05, 0.21)], 0.016, z + 0.004)]
        elif kind == "croissant":
            p += [S.dot("gold", (0, -0.02), 0.16, z, 12, 0.02), S.dot(bg, (0, 0.06), 0.12, z + 0.004, 10, 0.0)]
        elif kind == "leaf":
            p += [S.line("grassDeep", [(0, -0.14), (0, 0.14)], 0.014, z + 0.002)]
            for oy, ox in ((-0.06, -0.08), (-0.02, 0.08), (0.05, -0.07), (0.09, 0.07)):
                p.append(S.dot("grass", (ox, oy), 0.055, z + 0.004, 8, 0.02))
        else:  # sunrise arch
            p += [*B2.wbox("red", 0.26, 0.14, 0.012, 0, -0.06, z, 0.02), S.dot("gold", (0, 0.02), 0.11, z + 0.004, 12, 0.02)]
        return p

    return [
        *move(frame(0.58, 0.44, "woodDark", "trim", "egg"), np.eye(3), (-0.68, 0.18, 0.0)),
        *move(frame(0.42, 0.56, "wood", "petalB", "leaf"), np.eye(3), (-0.08, 0.12, 0.0)),
        *move(frame(0.48, 0.36, "woodDark", "water", "cup"), np.eye(3), (0.48, 0.24, 0.0)),
        *move(frame(0.40, 0.32, "wain", "trim", "croissant"), np.eye(3), (0.50, -0.18, 0.0)),
        *move(frame(0.46, 0.30, "wood", "trim", "sunrise"), np.eye(3), (-0.64, -0.26, 0.0)),
    ]


def brunch_rose_trellis_26(w=2.15, h=1.08):
    """2-6 2F HERO botanical wood trellis wrapped with pointed arched vine leaves & dainty coral/cream blossoms!"""
    out = [
        *B2.wbox_b("woodDark", w + 0.08, 0.055, 0.045, 0, h * 0.48, 0.022, 0.06),
        *B2.wbox_b("woodDark", w + 0.08, 0.055, 0.045, 0, -h * 0.48, 0.022, 0.06),
    ]
    n_v = 7
    for i in range(n_v):
        vx = -w * 0.48 + i * (w * 0.96 / (n_v - 1))
        out += B2.wbox("wood", 0.042, h * 0.96, 0.036, vx, 0.0, 0.020, 0.06)
    for ry in (-h * 0.16, h * 0.16):
        out += B2.wbox("wood", w * 0.96, 0.038, 0.042, 0.0, ry, 0.026, 0.06)
    # Lush pointed vine rosettes + dainty 5-petal coral/cream/gold blooms (rotated upward in hang frame!)
    spots = [
        (-w * 0.38, -h * 0.24, "red"), (-w * 0.22, h * 0.08, "trim"), (-w * 0.04, h * 0.28, "gold"),
        (w * 0.14, -h * 0.10, "red"), (w * 0.30, h * 0.18, "petalA"), (w * 0.40, -h * 0.26, "trim"),
        (-w * 0.18, h * 0.34, "petalA"), (w * 0.06, -h * 0.30, "gold"),
    ]
    for k, (sx, sy, fc) in enumerate(spots):
        t_part = V2.leafy_shrub_tuft(at=(0, 0, 0), r=0.18, h=0.17, n_outer=4, n_inner=2, flowers=(), seed=k * 1.1)
        out += move(t_part, B2.rot_x(-90), (sx, sy, 0.062))
        out += V2.star_flower(fc, (sx, sy, 0.115), r=0.072, n_petals=5, stem_bot=None, yaw0=k * 0.65, tilt=0.20, center_slot="trim" if fc == "gold" else "gold")
    return out


def brunch_coffee_shelf_bar_26(w=1.42):
    """2-6 2F alcove step-wall café shelf: pour-over kettle, pastel ceramic mugs, jam jars & framed mini menu."""
    out = [
        *B2.wbox_b("woodDark", w, 0.048, 0.20, 0, -0.10, 0.10, 0.06),
        *B2.wbox_b("woodDark", w * 0.84, 0.044, 0.18, 0, 0.26, 0.09, 0.06),
        *B2.wbox("iron", 0.036, 0.50, 0.14, -w * 0.36, 0.08, 0.07, 0.14),
        *B2.wbox("iron", 0.036, 0.50, 0.14, w * 0.36, 0.08, 0.07, 0.14),
    ]
    # Lower shelf: pour-over kettle + 3 varied mugs
    lower = [
        (-w * 0.30, S.lathe("gold", [(0, 0), (0.072, 0), (0.055, 0.14), (0.042, 0.17), (0, 0.17)], 12, (0, 0, 0))),
        (-w * 0.08, S.lathe("wain", [(0, 0), (0.048, 0), (0.050, 0.095), (0, 0.095)], 10, (0, 0, 0))),
        (w * 0.09, S.lathe("trim", [(0, 0), (0.048, 0), (0.050, 0.105), (0, 0.105)], 10, (0, 0, 0))),
        (w * 0.26, S.lathe("water", [(0, 0), (0.046, 0), (0.048, 0.090), (0, 0.090)], 10, (0, 0, 0))),
    ]
    for ox, part in lower:
        out += move([part], B2.rot_x(-90), (ox, -0.076, 0.11))
    # Upper shelf: jars + leafy mini plant!
    upper = [
        (-w * 0.22, S.lathe("red", [(0, 0), (0.050, 0), (0.054, 0.11), (0.040, 0.15), (0, 0.15)], 10, (0, 0, 0))),
        (0.0, S.lathe("gold", [(0, 0), (0.048, 0), (0.048, 0.13), (0.036, 0.16), (0, 0.16)], 10, (0, 0, 0))),
        (w * 0.22, [S.lathe("pot", [(0, 0), (0.048, 0), (0.058, 0.07), (0, 0.07)], 10, (0, 0, 0)), *V2.leafy_shrub_tuft(at=(0, 0, 0.065), r=0.11, h=0.11, n_outer=4, n_inner=2, flowers=[(0.0, -0.02, 0.10, 0.034, "petalA")], seed=2)]),
    ]
    for ox, part in upper:
        out += move(part if isinstance(part, list) else [part], B2.rot_x(-90), (ox, 0.282, 0.10))
    return out


def brunch_woven_tapestry_26(w=0.62, h=0.76):
    """Warm hand-woven geometric wall tapestry (coral, mustard, sage & cream stripes + tassel)."""
    out = [
        *B2.wbox("woodDark", w + 0.14, 0.045, 0.045, 0, h * 0.48, 0.026, 0.06),
        *B2.wbox("trim", w, h * 0.88, 0.028, 0, 0.02, 0.018, 0.02),
        *B2.wbox("wain", w * 0.90, h * 0.20, 0.032, 0, h * 0.22, 0.020, 0.02),
        *B2.wbox("gold", w * 0.90, h * 0.14, 0.032, 0, -h * 0.02, 0.020, 0.02),
        *B2.wbox("grass", w * 0.90, h * 0.16, 0.032, 0, -h * 0.22, 0.020, 0.02),
        S.dot("red", (0, -h * 0.02), 0.068, 0.040, 10, 0.0),
    ]
    for k in range(5):
        tx = -w * 0.36 + k * (w * 0.72 / 4)
        out += B2.wbox("woodPale" if k % 2 else "gold", 0.044, 0.14, 0.022, tx, -h * 0.46, 0.020, 0.02)
    return out


def brunch_parapet_box_varied_26(idx=0):
    """Low indoor-balcony flower boxes tucked flush against the INNER parapet face (top <= 0.34m!):
    varied widths, pot colors, pointed-leaf shrubs + bright 5-petal flowers (ZERO green balls, ZERO awning clip!).
    """
    configs = [
        (0.62, "pot", "red", 0.125, "vine"),
        (0.68, "woodDark", "gold", 0.130, None),
        (0.76, "wain", "trim", 0.135, "vine"),
        (0.64, "wood", "petalA", 0.125, None),
    ]
    w, pslot, fslot, rh, extra = configs[idx % len(configs)]
    out = [
        # Slim planter box (z_local 0.0..0.18 -> world 0.0..0.18m, flush on floor against inner parapet wall!)
        *B2.wbox_b(pslot, w, 0.22, 0.18, 0, 0, 0.09, 0.06),
        *B2.wbox_b(pslot, w + 0.04, 0.25, 0.032, 0, 0, 0.19, 0.04),
    ]
    n_t = 3
    pal_f = (fslot, "trim", "gold" if fslot != "gold" else "petalA")
    for k in range(n_t):
        ox = -w * 0.31 + k * (w * 0.62 / (n_t - 1))
        # Leaves + bright 5-petal flowers top out at z_local <= 0.32m (strictly <= parapet 0.34m!)
        out += V2.leafy_shrub_tuft(at=(ox, 0.015 if k % 2 else -0.015, 0.20), r=rh, h=0.105 + (k % 2) * 0.015, n_outer=5, n_inner=2, flowers=[(0.0, 0.02, 0.105, 0.046, pal_f[k % 3])], seed=idx * 3 + k)
    if extra == "vine":
        # Small trailing vine facing inward (+y in grid-flip = into room)
        out += move(V2.leafy_shrub_tuft(at=(0, 0, 0), r=0.10, h=0.08, n_outer=4, n_inner=1, flowers=[(0, 0.01, 0.07, 0.034, fslot)], seed=idx + 5), B2.rot_x(-112), (-w * 0.18, 0.12, 0.15))
    return out


# ------------------------------------------------------------------ 2-6 週末早午餐 (16x15, STAIRS AT x=4..8!)
def takeaway_26(s, wall, h):
    """早午餐店的外帶窗：奶油色窗框、玫瑰色波浪遮棚、大理石色出餐檯，旁邊的矮架放提袋和小花"""
    s.solid += hang(wall, TW.serving_frame(h, "trim", "wood", "gold"), h.u)
    s.solid += hang(wall, S.awning(h.w + 0.30, 0.19, 0.10, 11, ("wain", "trim"), 0.045), h.u, 2.27, 0.01)
    # 檯側的波浪短布
    side = Line(s.xy(1 + 0.008 / T, 13.94), s.xy(1 + 0.008 / T, 12.06))
    side = Line(side.b, side.a)
    s.solid += hang(side, TW.cloth(("wain", "trim"), side.L, 0.13, 10, 0.04), side.L / 2, 0.465, 0.004)
    s.put([*TW.side_rack("cab", "trim", 0.50, 0.52, 0.28), *move(TW.paper_bags(3, "trim", "red"), np.eye(3), (0.0, 0.11, 0.31)), *move(TW.napkin_box("wain"), np.eye(3), (-0.11, -0.13, 0.31)), *move(S.pot_plant("leafy", 0.42, 4), np.eye(3), (0.12, -0.12, 0.31))], 0.46, 11.50)


def shop_2_6_a():
    pts = [(-0.03, 6.97, 0), (16.03, 6.97, 0), (16.03, 15.03, 0), (-0.03, 15.03, 0)]
    s = Zone("2-6_a", VENUE, M26, (0, 7, 16, 8), pts, True, PAL_26_1F)
    s.name = "早午餐一樓"
    g = s.g
    wall_m = dict(low=("board", 0.58), rail="wood", base="woodDark")

    p_b = g(0)
    h_st = Hole(s.u(p_b, 6.0, 6.97), 4.0 * T - 0.12, -0.012, 1.96, 0.12, glass=False)
    h_bw = Hole(s.u(p_b, 2.0, 6.97), 1.24, 0.58, 1.62, 0.0, glass=True)
    s.wall(p_b, holes=[h_st, h_bw], **wall_m)
    s.solid += hang(p_b, V2.win_french_flower_box(1.20, 1.00, "trim"), h_bw.u, 1.10, 0.02)
    s.solid += hang(p_b, S.gateway(h_st, "woodDark"), h_st.u)
    # 1F Back-left enrichment (no blank space beside window/stairs!)
    s.solid += hang(p_b, brunch_arched_mirror_26(0.60, 0.80), s.u(p_b, 0.72, 6.97), 1.18, d=0.020)
    s.solid += hang(p_b, brunch_plate_cluster_26(0), s.u(p_b, 3.25, 6.97), 1.24, d=0.022)
    V2.bunting_garland_wall(s, 1.18, 7.20, 3.85, 7.20, h=1.80, cols=("gold", "trim", "wain", "grass"))
    # 1F Back-right hero griddle zone + flanking ceramic plates & tapestry accent!
    s.solid += hang(p_b, hero_egg_crepe_griddle_sign_26(), s.u(p_b, 11.4, 6.97), 1.24, d=0.028)
    s.solid += hang(p_b, S.menu_strips(4, 5, 0.42), s.u(p_b, 14.3, 6.97), 1.22, d=0.022)
    s.solid += hang(p_b, V2.jar_bottle_shelf_rich(1.00), s.u(p_b, 9.15, 6.97), 1.12, d=0.020)
    s.solid += hang(p_b, brunch_plate_cluster_26(2), s.u(p_b, 15.25, 6.97), 1.22, d=0.022)
    s.solid += hang(p_b, V2.vintage_wall_sconce_goose("gold"), s.u(p_b, 13.05, 6.97), 1.38, d=0.020)
    V2.bunting_garland_wall(s, 8.2, 7.20, 15.6, 7.20, h=1.74, cols=("wain", "trim", "gold", "red"))

    # 1F Right bakery wall (turn bare wall into cozy brunch gallery & shelf!)
    p_r = g(1)
    h_rw = Hole(s.u(p_r, 16.03, 11.2), 1.28, 0.58, 1.62, 0.0, glass=True)
    s.wall(p_r, holes=[h_rw], **wall_m)
    s.solid += hang(p_r, V2.win_french_flower_box(1.24, 1.00, "trim"), h_rw.u, 1.10, 0.02)
    s.solid += hang(p_r, V2.wall_chalkboard_icon(0.84, 0.56, "breakfast"), s.u(p_r, 16.03, 8.65), 1.22, d=0.022)
    s.solid += hang(p_r, V2.vintage_wall_sconce_goose("gold"), s.u(p_r, 16.03, 9.95), 1.38, d=0.020)
    s.solid += hang(p_r, V2.vintage_wall_sconce_goose("gold"), s.u(p_r, 16.03, 12.18), 1.38, d=0.020)
    s.solid += hang(p_r, V2.jar_bottle_shelf_rich(0.96), s.u(p_r, 16.03, 12.92), 1.08, d=0.020)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 16.03, 13.85), 1.28, d=0.022)
    s.solid += hang(p_r, brunch_woven_tapestry_26(0.56, 0.68), s.u(p_r, 16.03, 7.62), 1.22, d=0.022)

    p_f = g(2)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="wood")
    p_l = g(3)
    h_ex = Hole(s.u(p_l, -0.03, 10.5), 1.02, -0.012, 1.44, 0.16, glass=False)
    # 外帶窗 3 格寬（問題 100）：第 1～4 位站在窗外，門口讓出來，第 5 位站在門後面那扇落地窗外
    h_tw = TW.span(s, p_l, -0.03, 11.65, -0.03, 14.55, TW.SIDE_SILL, TW.SIDE_TOP)
    h_dw = TW.span(s, p_l, -0.03, 8.05, -0.03, 9.43, TW.SIDE_SILL, TW.SIDE_TOP)
    TW.wall_with_openings(s, p_l, [h_tw, h_ex, h_dw], **wall_m)
    TW.display_window(s, p_l, h_dw, "trim", "wood")
    takeaway_26(s, p_l, h_tw)
    s.solid += hang(p_l, S.gateway(h_ex, "woodDark"), h_ex.u)
    s.solid += hang(p_l, S.noren(0.96, 0.24, 3, "wain"), h_ex.u, 1.38, 0.02)
    s.solid += hang(p_l, brunch_plate_cluster_26(1), s.u(p_l, -0.03, 7.50), 1.24, d=0.022)
    s.band([p_b, p_r, p_l], 1.88, "woodDark")
    ends(s, ((-0.08, 15.08), (16.08, 15.08)))

    for lx, lz in ((9.6, 7.42), (13.2, 7.42)):
        s.put([S.lathe("gold", [(0.03, 0.16), (0.14, 0.04), (0.175, 0.0)], 16, (0, 0, 1.50)), S.lathe("bulb", [(0, -0.02), (0.055, 0.01), (0.045, 0.05)], 10, (0, 0, 1.50), mix=0.0), post("woodDark", (0, 0, 1.66), (0, 0.28, 1.74), 0.012, 0.012, 6, k=2)], lx, lz, 0.0)

    # Counters: 1G2C3A(15,8..14), D(5,10) — T(6,10) OPEN!, =(4,11) ADDED!, GG=(10..12,10), D=(6..7,12), C=A(10..12,12), front(1..15,14), left(0,12..14)
    B2.curved_counter_with_rim(s, [(15, 8, 0.08), (16.02, 8, 0), (16.02, 14, 0), (15, 14, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(5, 10, 0.08), (6, 10, 0.08), (6, 11, 0.08), (5, 11, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(4, 11, 0.08), (5, 11, 0.08), (5, 12, 0.08), (4, 12, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(10, 10, 0.08), (13, 10, 0.08), (13, 11, 0.08), (10, 11, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(6, 12, 0.08), (8, 12, 0.08), (8, 13, 0.08), (6, 13, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(10, 12, 0.08), (13, 12, 0.08), (13, 13, 0.08), (10, 13, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(1, 14, 0.08), (15, 14, 0.08), (15, 15.02, 0), (1, 15.02, 0)], body="cab", top="top", rim="woodDark")
    B2.mount_doors(s, [(x + 0.5, 14 + 0.034 / T, 180, "double" if x % 2 else "drawers", 0.56) for x in range(1, 15)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(0, 12, 0), (1, 12, 0.10), (1, 14, 0.10), (0, 14, 0)], body="cab", top="trim", rim="gold")
    B2.mount_doors(s, [(1 - 0.034 / T, z + 0.5, 90, "double", 0.58) for z in (12, 13)], panel="trim", frame="cab", accent="gold", metal="knob")

    s.put(V2.flour_sacks_pair(), 15.48, 14.48, 0.0)
    s.put(V2.wooden_rice_barrel(), 0.48, 14.48, 0.0)
    s.put(V2.watering_can_brass(), 0.48, 7.48, 0.0)
    s.put(V2.vintage_radio_box(), 15.48, 7.48, 0.0)

    R.stairs_1f_up(s, 4.06, 7.94, 7.72, 5.50, n=10, h_top=1.54)
    V2.floor_wood_planks_clean(s, 0, 7, 16, 15, "pave", "paveB", plank_w=0.28, seed=261)
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 7), (16, 7), (16, 15), (0, 15))]), -0.0075))
    V2.rich_street_block_v2(s, 16, 15, z=-0.009, sides=("L", "R", "F"))
    s.put(S.street_lamp(1.52), 16.6, 15.8, -0.009, 0, "out")
    s.put(S.pot_row(1.6, 5), 8.2, 15.65, -0.009, 0, "out")
    s.floor = []
    return s


def shop_2_6_b():
    """2-6 2F SUNNY BRUNCH TERRACE: unique soft rose/cream checker pavers, planter-box parapet railings,
    row of lush potted plants, wall-hugging warm bulb garland, big corner parasol!
    """
    pts = [(-0.03, -0.03, 0), (13.0, -0.03, 0), (13.0, 3.0, 0), (16.03, 3.0, 0), (16.03, 7.03, 0), (-0.03, 7.03, 0)]
    s = Zone("2-6_b", VENUE, M26, (0, 0, 16, 8), pts, True, PAL_26_2F)
    s.name = "早午餐露台二樓"
    g = s.g
    wall_m = dict(low=("board", 0.56), rail="wood", base="woodDark")

    p_b = g(0)
    hw1 = Hole(s.u(p_b, 2.8, -0.03), 1.48, 0.52, 1.66, 0.0, glass=True)
    hw2 = Hole(s.u(p_b, 7.6, -0.03), 2.15, 0.48, 1.72, 0.0, glass=True)
    s.wall(p_b, holes=[hw1, hw2], **wall_m)
    s.solid += hang(p_b, V2.win_french_flower_box(1.44, 1.12, "trim"), hw1.u, 1.09, 0.02)
    s.solid += hang(p_b, V2.win_french_flower_box(2.10, 1.20, "trim"), hw2.u, 1.10, 0.02)
    # Back wall rich bespoke café curation (ZERO lonely tiny picture!):
    s.solid += hang(p_b, brunch_arched_mirror_26(0.68, 0.86), s.u(p_b, 1.05, -0.03), 1.14, d=0.022)
    s.solid += hang(p_b, S.clock(0.18), s.u(p_b, 5.10, -0.03), 1.46, d=0.022)
    s.solid += hang(p_b, brunch_plate_cluster_26(3), s.u(p_b, 5.10, -0.03), 0.94, d=0.022)
    s.solid += hang(p_b, brunch_gallery_wall_26(), s.u(p_b, 10.85, -0.03), 1.18, d=0.024)
    s.solid += hang(p_b, V2.vintage_wall_sconce_goose("gold"), s.u(p_b, 9.25, -0.03), 1.40, d=0.020)
    s.solid += hang(p_b, V2.vintage_wall_sconce_goose("gold"), s.u(p_b, 12.40, -0.03), 1.40, d=0.020)

    # Alcove step wall p_s1 (x=13, z=0..3): tiered café coffee/mug display bar + sconce!
    p_s1 = g(1)
    s.wall(p_s1, **wall_m)
    s.solid += hang(p_s1, brunch_coffee_shelf_bar_26(1.38), s.u(p_s1, 13.0, 1.48), 1.14, d=0.022)
    # Alcove hero wall p_s2 (z=3, x=13..16, faces straight at camera!): botanical rose & vine trellis!
    p_s2 = g(2)
    s.wall(p_s2, **wall_m)
    s.solid += hang(p_s2, brunch_rose_trellis_26(2.22, 0.98), s.u(p_s2, 14.50, 3.0), 1.13, d=0.024)
    s.solid += hang(p_s2, V2.vintage_wall_sconce_goose("gold"), s.u(p_s2, 13.55, 3.0), 1.74, d=0.022)
    s.solid += hang(p_s2, V2.vintage_wall_sconce_goose("gold"), s.u(p_s2, 15.45, 3.0), 1.74, d=0.022)

    p_r = g(3)
    h_rw = Hole(s.u(p_r, 16.03, 5.0), 1.28, 0.58, 1.62, 0.0, glass=True)
    s.wall(p_r, holes=[h_rw], **wall_m)
    s.solid += hang(p_r, V2.win_french_flower_box(1.24, 1.00, "trim"), h_rw.u, 1.10, 0.02)
    s.solid += hang(p_r, brunch_plate_cluster_26(1), s.u(p_r, 16.03, 3.72), 1.24, d=0.022)
    s.solid += hang(p_r, V2.wall_chalkboard_icon(0.76, 0.50, "breakfast"), s.u(p_r, 16.03, 6.28), 1.20, d=0.022)

    p_par_l = Line(np.array([*s.xy(4.0, 7.03)]), np.array([*s.xy(-0.03, 7.03)]))
    s.wall(p_par_l, None, base=False, outer="wain", tall=0.34, coping="wood")
    p_par_r = Line(np.array([*s.xy(16.03, 7.03)]), np.array([*s.xy(8.0, 7.03)]))
    s.wall(p_par_r, None, base=False, outer="wain", tall=0.34, coping="wood")
    p_l = g(5)
    h_lw = Hole(s.u(p_l, -0.03, 2.2), 1.32, 0.58, 1.62, 0.0, glass=True)
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, V2.win_french_flower_box(1.28, 1.00, "trim"), h_lw.u, 1.10, 0.02)
    # Left wall rich brunch café curation (zero blank wall from z=3..7!)
    s.solid += hang(p_l, brunch_woven_tapestry_26(0.66, 0.78), s.u(p_l, -0.03, 4.10), 1.22, d=0.022)
    s.solid += hang(p_l, V2.wall_chalkboard_icon(0.84, 0.56, "breakfast"), s.u(p_l, -0.03, 5.45), 1.20, d=0.022)
    s.solid += hang(p_l, brunch_plate_cluster_26(2), s.u(p_l, -0.03, 0.85), 1.22, d=0.022)
    s.solid += hang(p_l, V2.vintage_wall_sconce_goose("gold"), s.u(p_l, -0.03, 3.30), 1.40, d=0.020)
    s.solid += hang(p_l, V2.vintage_wall_sconce_goose("gold"), s.u(p_l, -0.03, 6.42), 1.40, d=0.020)
    V2.bunting_garland_wall(s, 0.25, 3.2, 0.25, 6.75, h=1.74, cols=("gold", "trim", "wain", "red"))
    s.band([p_b, p_s1, p_s2, p_r, p_l], 1.88, "woodDark")
    ends(s, ((-0.08, 7.08), (16.08, 7.08)))

    # Wall-hugging warm bulb garland (ZERO lines crossing ceiling!)
    for (x0, z0), (x1, z1), n in (((0.3, 0.18), (12.7, 0.18), 11), ((0.18, 0.4), (0.18, 6.6), 6), ((15.82, 3.2), (15.82, 6.6), 4)):
        p0, p1 = np.array([*s.xy(x0, z0), 1.80]), np.array([*s.xy(x1, z1), 1.80])
        pts_b = [p0 * (1 - t) + p1 * t for t in np.linspace(0, 1, n)]
        s.solid.append(rope("gold", np.array(pts_b), np.repeat(V(0, 0, 1)[None], len(pts_b), 0), 0.008, 6, False))
        for q in pts_b[1:-1]:
            s.solid.append(S.blob("bulb", (q[0], q[1], q[2] - 0.036), (0.042, 0.042, 0.044), 10, 8, mix=0.0))

    # Varied balcony flower boxes tucked flush against INNER parapet face (<= parapet top 0.34m!) on NO-table gaps only:
    # (3,6) left gap & (10..12,6) right gap — clears [1,6]/(2,6), [8,6]/(9,6), and (13,6)/[14,6] completely, zero awning clip!
    for idx_f, px_f in enumerate((3.50, 10.50, 11.48, 12.42)):
        s.put(brunch_parapet_box_varied_26(idx_f), px_f, 6.84, 0.0)
    # Outdoor rooftop terrace deck (13..16, 0..3, top at z=+0.06) + lush pots & BIG corner striped parasols!
    s.out += B2.wbox_b("woodPale", 2.35, 2.35, 0.12, *s.xy(14.5, 1.5), 0.0, 0.08)
    s.put(brunch_parasol_big("wain", "trim", 0.72, 1.48), 14.5, 1.55, 0.06, 0, "out")
    for px_p, pz_p, sc_p in ((13.55, 0.55, 1.05), (15.45, 0.55, 1.02), (13.55, 2.45, 0.88), (15.45, 2.45, 0.90)):
        s.put(S.pot_plant("leafy", sc_p, 3), px_p, pz_p, 0.06, 0, "out")
    # Interior floor props removed so all 2F walkways, 7 tables & 18 chairs stay 100% clear (decor strictly on walls & outdoor deck/parapet!).

    R.stairs_2f_down(s, 4.02, 7.98, 6.86, 8.54, n=9, h_drop=-1.14)

    # UNIQUE terrace soft rose-and-cream checker pavers (NO 1-5 diamond repeat!)
    V2.floor_soft_terrace_checker(s, 0, 0, 13, 7, "pave", "paveB", "paveDeep")
    V2.floor_soft_terrace_checker(s, 13, 3, 16, 7, "pave", "paveB", "paveDeep")
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 0), (13, 0), (13, 3), (16, 3), (16, 6.86), (0, 6.86))]), -0.0075))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 6.86), (4, 6.86), (4, 7.03), (0, 7.03))]), -0.0075))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((8, 6.86), (16, 6.86), (16, 7.03), (8, 7.03))]), -0.0075))

    R.exterior_2f_sky_rooftops_15(s)
    R.exterior_1f_facade_under_2f(s, z_front=7.03, wall_slot="wall", dado_slot="wain", sign_cols=("wain", "gold", "red"), aw_cols=("red", "trim", "gold", "trim"), stair_hole=[(0.0, 3.75), (8.25, 16.0)])
    s.floor = []
    return s


def main():
    R.export_shop_bundle(OUT_DIR / "2-1", "2-1", [shop_2_1_redesign], is_zone=False)
    R.export_shop_bundle(OUT_DIR / "2-2", "2-2", [shop_2_2_redesign], is_zone=False)
    R.export_shop_bundle(OUT_DIR / "2-4", "2-4", [shop_2_4_redesign], is_zone=False)
    R.export_shop_bundle(OUT_DIR / "2-5", "2-5", [shop_2_5_unified], is_zone=False)
    R.export_shop_bundle(OUT_DIR / "2-6", "2-6", [shop_2_6_a, shop_2_6_b], is_zone=True)


if __name__ == "__main__":
    main()
