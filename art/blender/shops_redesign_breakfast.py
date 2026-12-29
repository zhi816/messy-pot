"""Redesign Breakfast Shops Builder: 2-1, 2-2, 2-4, 2-5, 2-6 (standard matching approved 1-5 & 2-3!).
Each shop has its own distinct muted palette (target mean 165..180, >225 <= 10%),
unique floor, window shape, lighting fixture, unmistakable HERO sign readable at 667x325,
continuous thin walls, connected rounded counters with drawers/doors/trim, street scene, and props!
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
import shop_parts_5 as S
import shopkit as K
import shops as SH
import shops_breakfast_v2 as B2
import shops_redesign_15_23 as R
from dining import P_, Q, T, cap, move, post, rect, rope, slab, turn
from shop_base import HIGH, LOW, Shop, ground, slabs
from shop_zones import Zone
from shopkit import Hole, Line, TH, TOP, hang, lid
from shops_3 import ends

ROOT = Path(HERE).resolve().parents[1]
VENUE = B2.VENUE
MAPS = ROOT / "art" / "redesign" / "maps"
OUT_DIR = ROOT / "assets" / "glb" / "redesign" / "shops"

M21 = json.loads((MAPS / "2-1.json").read_text(encoding="utf-8"))["grid"]
M22 = json.loads((MAPS / "2-2.json").read_text(encoding="utf-8"))["grid"]
M24 = json.loads((MAPS / "2-4.json").read_text(encoding="utf-8"))["grid"]
M25 = json.loads((MAPS / "2-5.json").read_text(encoding="utf-8"))["grid"]
M26 = json.loads((MAPS / "2-6.json").read_text(encoding="utf-8"))["grid"]

# ------------------------------------------------------------------ 5 DISTINCT MUTED PALETTES
PAL_21 = dict(
    R.PAL_23_V3,
    wall="#94a8b8", wallDeep="#708596",                 # slate-blue corrugated tin!
    wain="#5c768a", wainB="#728da1", wainDeep="#3f5566",
    tile="#9e9b92", tileB="#8e8b82", grout="#6e6b63",
    pave="#b0a596", paveB="#c0b5a6", line="#cc6d38", paveDeep="#8c8173",
    cab="#567085", cabDeep="#394f61", cabDoor="#b6c2cb",
    top="#9ca6ab", topDeep="#6f7a80",
    cap="#cc6d38", capDeep="#9a4e24",                   # tangerine orange accent!
    red="#cc6d38", ember="#9a4e24", gold="#d6a03e",
    lamp="#cc6d38", lampDeep="#964c22",
)
PAL_22 = dict(
    R.PAL_23_V3,
    wall="#e6c66e", wallDeep="#c0a048",                 # rich mustard yellow!
    wain="#806147", wainB="#967457", wainDeep="#614733",# deep walnut wood!
    tile="#ccc2b0", tileB="#bdb3a1", grout="#968d7e",
    pave="#d6bd95", paveB="#dcc6a0", line="#a8865c", paveDeep="#a88e6a",
    cab="#86664a", cabDeep="#644a34", cabDoor="#d8c69b",
    top="#be966b", topDeep="#906e4d",
    road="#848078", roadDeep="#6c6860",
    wood="#8c6444", woodDark="#543a24", woodPale="#b88e66",
    cap="#5e422c", capDeep="#422d1e",
    red="#c4563d", gold="#d8ac42", lamp="#c49544", lampDeep="#966f2e",
)
PAL_24 = dict(
    R.PAL_23_V3,
    wall="#9ebcb1", wallDeep="#7c9a8f",                 # muted mint subway tile + brushed steel!
    wain="#609887", wainB="#77ac9b", wainDeep="#447364",
    tile="#879297", tileB="#788388", grout="#5a6368",   # cool slate-grey kitchen tiles
    pave="#96aca4", paveB="#a7bab3", line="#548273", paveDeep="#758882",
    cab="#558777", cabDeep="#3a6356", cabDoor="#a8b9b2",
    top="#8e9aa0", topDeep="#657075",                   # brushed stainless steel (no blowout!)
    cap="#487566", capDeep="#305247",
    metal="#9ca7ad", metalDark="#657278", iron="#38444a",
    red="#bd5440", gold="#c99a3a",
)
PAL_25 = dict(
    R.PAL_23_V3,
    wall="#c4a694", wallDeep="#9e816f",                 # warm campus brick & cream!
    wain="#b25b49", wainB="#c46e5c", wainDeep="#823f31",# campus terracotta brick-red!
    tile="#a69d8e", tileB="#968d7f", grout="#756d61",
    pave="#9ca88c", paveB="#aeb89f", line="#5e8f53", paveDeep="#7c876e",
    cab="#5e8f53", cabDeep="#416938", cabDoor="#c4baa6",# fresh grass-green!
    top="#a69b8a", topDeep="#7c7263",
    cap="#9c4b3b", capDeep="#703226",
    grass="#5e8f53", grassDeep="#416938",
    brick="#b05947", brickB="#994b3b", brickDeep="#753629", mortar="#c8baa6",
    red="#bd4e3c", gold="#d1a038", lamp="#5e8f53", lampDeep="#3f6636",
)
PAL_26_1F = dict(
    R.PAL_23_V3,
    wall="#ccc0b0", wallDeep="#a69887",                 # warm linen plaster
    wain="#c28c8e", wainB="#cf9fa1", wainDeep="#966567",# soft dusty-rose pink!
    tile="#b59468", tileB="#a38258", grout="#7d623f",
    pave="#c09662", paveB="#cfa876", line="#a36c6e", paveDeep="#947148",
    cab="#b88486", cabDeep="#8c5e60", cabDoor="#cfc2b0",
    top="#b58d5e", topDeep="#856540",                   # sunny golden-oak tops!
    wood="#b58a58", woodDark="#755533", woodPale="#cca678",
    cap="#a87678", capDeep="#7c5254",
    red="#bf6468", gold="#cfa044", lamp="#cca044", lampDeep="#9a742c",
)
PAL_26_2F = dict(
    PAL_26_1F,
    wall="#b89e98", wallDeep="#947c76",                 # sunny muted rose-wood terrace!
    wain="#99734c", wainB="#ab845c", wainDeep="#6e5032",
    pave="#ae908d", paveB="#bda4a0", line="#966c6e", paveDeep="#876c69",
)


# ------------------------------------------------------------------ Unique Fixtures & Heroes
def rolling_shutter_half_open(w=1.88, h=1.42, open_frac=0.52):
    """2-1 HERO: Iconic half-raised corrugated steel rolling shutter (鐵捲門拉開 — in K.hang() frame!)."""
    out = [
        # Side guide rails
        *B2.wbox_b("metalDark", 0.08, h + 0.08, 0.09, -w / 2, 0.0, 0.0, 0.12),
        *B2.wbox_b("metalDark", 0.08, h + 0.08, 0.09, w / 2, 0.0, 0.0, 0.12),
        # Top chunky rolling-shutter drum hood box!
        *B2.wbox_b("cap", w + 0.16, 0.28, 0.26, 0, h - 0.12, 0.08, 0.08),
        *B2.wbox("metalDark", w + 0.08, 0.04, 0.28, 0, h - 0.24, 0.08, 0.10),
    ]
    # Half-lowered corrugated steel slats hanging from drum!
    shut_h = h * (1.0 - open_frac)
    y_bot = h - 0.24 - shut_h
    n_slats = max(4, int(shut_h / 0.075))
    for i in range(n_slats):
        sy = y_bot + (i + 0.5) * (shut_h / n_slats)
        out += B2.wbox("metal" if i % 2 == 0 else "metalDark", w - 0.06, (shut_h / n_slats) - 0.012, 0.045, 0, sy, 0.04, 0.06)
    # Bright tangerine/gold bottom locking bar & center handle!
    out += B2.wbox("cap", w - 0.02, 0.075, 0.065, 0, y_bot, 0.055, 0.04)
    out += B2.wbox("gold", 0.34, 0.036, 0.03, 0, y_bot, 0.095, 0.02)
    return out


def hero_taiwan_onigiri_sign():
    """2-2 HERO: Giant 3D Taiwanese rice-ball (飯糰: white long-oval rice + pork floss + kraft paper bag, NO nori!)."""
    out = [
        *B2.wbox_b("woodDark", 1.56, 1.06, 0.038, 0, 0.02, 0.0, 0.08),
        *B2.wbox_b("trim", 1.44, 0.94, 0.046, 0, 0.02, 0.012, 0.06),
    ]
    z = 0.078
    # Kraft paper bag cupping the lower half
    out += move(B2.wbox("woodPale", 0.62, 0.38, 0.08, 0, -0.18, z + 0.02, 0.06), turn(math.radians(8)), (0, 0, 0))
    # Big chubby white rice-ball oval peeking out cleanly (NO black nori wrap!)
    out += move([S.blob("trim", (0, 0.06, z + 0.06), (0.36, 0.24, 0.14), 20, 12, mix=0.04)], turn(math.radians(10)), (0, 0, 0))
    # Exposed cross-section showing rich golden-brown pork floss & crunchy youtiao filling!
    out.append(S.dot("red", (0.14, 0.10), 0.11, z + 0.17, 14, 0.04))
    out.append(S.dot("gold", (0.11, 0.07), 0.065, z + 0.19, 12, 0.02))
    out.append(S.dot("leaf", (0.19, 0.14), 0.038, z + 0.19, 10, 0.02))
    # Little radiating burst rays framing the hero!
    for a in np.linspace(-0.7, 0.7, 5):
        out.append(S.line("gold", [(math.cos(a + math.pi / 2) * 0.42, math.sin(a + math.pi / 2) * 0.34 + 0.02), (math.cos(a + math.pi / 2) * 0.56, math.sin(a + math.pi / 2) * 0.44 + 0.02)], 0.022, z + 0.02))
    return out


def hero_hanging_pans_rack_24(w=2.45):
    """2-4 HERO: Brushed-steel wall rail hanging 6 gleaming frying pans (掛一排平底鍋 — K.hang() frame!)."""
    out = [
        *B2.wbox_b("iron", w, 0.06, 0.08, 0, 0.26, 0.05, 0.10),
        *B2.wbox("metal", w - 0.06, 0.03, 0.09, 0, 0.26, 0.06, 0.04),
    ]
    for i in range(6):
        px = -w * 0.40 + i * (w * 0.80 / 5.0)
        r = 0.135 if i % 2 == 0 else 0.115
        sl = "iron" if i % 2 == 0 else "metalDark"
        out += B2.wbox("metal", 0.024, 0.08, 0.025, px, 0.20, 0.075, 0.04)     # hook
        out += B2.wbox("woodDark", 0.034, 0.24, 0.026, px, 0.06, 0.075, 0.06)  # handle
        out.append(S.dot(sl, (px, -0.14), r, 0.085, 16, 0.06))                 # round pan body
        out.append(S.ring2("metal", (px, -0.14), r * 0.94, 0.018, 0.096, n=16))# gleaming rim
        if i in (1, 4):
            out.append(S.dot("gold", (px, -0.14), r * 0.34, 0.098, 12, 0.0))   # sunny egg accent dot!
    return out


def hero_school_clock_25(r=0.46):
    """2-5 HERO: Giant unmistakable round campus wall clock (大時鐘 — zero digits/text!)."""
    out = [
        S.dot("wain", (0, 0), r, 0.03, 28, 0.05),
        S.dot("gold", (0, 0), r * 0.90, 0.042, 28, 0.04),
        S.dot("trim", (0, 0), r * 0.82, 0.052, 28, 0.02),
    ]
    for i in range(12):
        a = i * math.tau / 12.0
        out.append(S.dot("iron", (math.cos(a) * r * 0.66, math.sin(a) * r * 0.66), 0.032 if i % 3 == 0 else 0.018, 0.064, 8, 0.0))
    # Hands set to ~7:50 AM morning school rush!
    out.append(S.line("iron", [(0, 0), (-r * 0.42, -r * 0.14)], 0.034, 0.068))
    out.append(S.line("red", [(0, 0), (-r * 0.24, r * 0.56)], 0.024, 0.072))
    out.append(S.dot("gold", (0, 0), 0.042, 0.076, 10, 0.0))
    return out


def hero_school_gate_crest_25():
    """Fictional geometric campus crest emblem (pure shapes, zero text, zero real school name!)."""
    return [
        *B2.wbox_b("grass", 0.52, 0.62, 0.04, 0, 0, 0.0, 0.06),
        *B2.wbox_b("gold", 0.44, 0.54, 0.046, 0, 0, 0.010, 0.04),
        cap("trim", [(0, 0.18, 0.062), (0.14, -0.06, 0.062), (-0.14, -0.06, 0.062)], (0, 0, 1), 0.02),
        S.dot("red", (0, 0.02), 0.075, 0.068, 12, 0.02),
        *B2.wbox("grass", 0.24, 0.055, 0.018, 0, -0.14, 0.064, 0.02),
    ]


def hero_egg_crepe_griddle_sign_26():
    """2-6 1F HERO: Giant round griddle pan with rolled golden scallion egg-crepe slices & spatula!"""
    out = [
        *B2.wbox_b("woodDark", 1.98, 1.12, 0.036, 0, 0.02, 0.0, 0.08),
        *B2.wbox_b("wain", 1.86, 1.00, 0.044, 0, 0.02, 0.010, 0.05),
    ]
    z = 0.076
    # Round cast-iron skillet/griddle plate + side handle
    out.append(S.dot("iron", (-0.12, -0.02), 0.40, z, 24, 0.08))
    out.append(S.ring2("metalDark", (-0.12, -0.02), 0.39, 0.032, z + 0.016, n=24))
    out += move(B2.wbox("woodDark", 0.44, 0.085, 0.04, 0.48, -0.02, z + 0.01, 0.06), turn(math.radians(8)), (0, 0, 0))
    # 3 golden rolled egg-crepe slices showing scallion speckles!
    for ox, oy in ((-0.26, 0.06), (-0.06, 0.08), (-0.15, -0.14)):
        out += move(B2.wbox("gold", 0.24, 0.13, 0.06, ox, oy, z + 0.035, 0.05), turn(math.radians(14)), (0, 0, 0))
        out += move(B2.wbox("trim", 0.20, 0.085, 0.066, ox, oy, z + 0.038, 0.04), turn(math.radians(14)), (0, 0, 0))
        out.append(S.dot("leaf", (ox - 0.04, oy), 0.028, z + 0.074, 8, 0.02))
        out.append(S.dot("leaf", (ox + 0.05, oy + 0.01), 0.024, z + 0.074, 8, 0.02))
    # Cute angled metal spatula next to griddle
    out += move([*B2.wbox("metal", 0.036, 0.44, 0.02, 0, 0, 0, 0.04), *B2.wbox("metal", 0.16, 0.18, 0.024, 0, 0.24, 0, 0.04), *B2.wbox("red", 0.054, 0.18, 0.03, 0, -0.22, 0, 0.04)], turn(math.radians(-28)), (0.58, 0.02, z + 0.03))
    return out


def brunch_parasol_mini(col_a="wain", col_b="trim", r=0.58, h=1.42):
    """Cute striped brunch terrace parasol (compact so it stays in corners/balcony, zero walkway block!)."""
    out = [
        *B2.cyl_z("woodDark", 0.18, 0.06, 16, 0, 0, 0.0, 0.08),
        post("woodDark", (0, 0, 0.04), (0, 0, h), 0.024, 0.024, 10, k=2),
    ]
    for i in range(8):
        a0, a1 = i * math.tau / 8, (i + 1) * math.tau / 8
        sl = col_a if i % 2 == 0 else col_b
        out.append(cap(sl, [(0, 0, h + 0.18), (math.cos(a0) * r, math.sin(a0) * r, h - 0.10), (math.cos(a1) * r, math.sin(a1) * r, h - 0.10)], (0, 0, 1), 0.04))
    out.append(S.blob("gold", (0, 0, h + 0.20), (0.045, 0.045, 0.045), 10, 8, mix=0.0))
    return out


# ------------------------------------------------------------------ 2-1 鐵門拉開 (13x6)
def shop_2_1_redesign():
    pts = [(0, 0, 0), (13.03, 0, 0), (13.03, 6.03, 0), (0, 6.03, 0)]
    s = Shop("2-1", VENUE, M21, pts, lambda x, z: np.full(np.shape(z), HIGH), None, dict(plates=[], wash=None, washed=None), PAL_21)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    g = lambda i: s.seg[(i, "line")]
    wall_m = dict(low=("board", 0.56), rail="cap", base="iron")

    p_b = g(0)
    # HERO: Giant half-raised corrugated steel rolling shutter mounted prominently across center back bay!
    s.wall(p_b, **wall_m)
    s.solid += hang(p_b, rolling_shutter_half_open(2.55, 1.38, open_frac=0.46), s.u(p_b, 6.5, 0), 0.50, 0.02)
    s.solid += hang(p_b, S.menu_strips(5, 1, 0.42), s.u(p_b, 2.2, 0), 1.24, d=0.022)
    s.solid += hang(p_b, S.clock(0.16), s.u(p_b, 3.6, 0), 1.44, d=0.022)
    s.solid += hang(p_b, S.calendar(0.24, 0.34), s.u(p_b, 10.6, 0), 1.22, d=0.022)
    s.solid += hang(p_b, S.wall_fan(0.17), s.u(p_b, 11.7, 0), 1.26, d=0.022)

    p_r = g(1)
    h_ent = Hole(s.u(p_r, 13.03, 2.5), 1.14, -0.012, 1.48, 0.08, glass=False)
    s.wall(p_r, holes=[h_ent], **wall_m)
    # Matching half-raised shutter right over the entrance doorway!
    s.solid += hang(p_r, rolling_shutter_half_open(1.24, 1.56, open_frac=0.68), h_ent.u, 0.0, 0.02)
    s.solid += hang(p_r, S.awning(1.38, 0.36, 0.14, 7, ("cap", "trim", "wain", "trim")), h_ent.u, 1.62, 0.02)

    p_f = g(2)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="cap")
    # Overhead shutter drum box framing front counter (high edge, ZERO obstruction!)
    s.solid += hang(p_f, B2.wbox_b("cap", 5.2, 0.16, 0.18, 0, 0.0, 0.0, 0.06), s.u(p_f, 5.5, 6.03), 0.36, -0.10)

    p_l = g(3)
    h_lw = Hole(s.u(p_l, 0, 2.6), 1.18, 0.64, 1.52, 0.08, (2, 1), "trim")
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, S.shelf(0.76, [(-0.22, S.jar(0.04, 0.08, fill="cap")), (0.0, S.jar(0.04, 0.09, fill="gold")), (0.24, S.bowls(4, 0.05, "trim"))]), s.u(p_l, 0, 4.75), 1.10)
    s.band([p_b, p_r, p_l], 1.88, "cap")
    ends(s, ((-0.08, 6.08), (13.08, 6.08)))

    # Wall-bracket industrial orange sconces along back wall (ZERO mid-room hanging cords!)
    for lx, lz in ((2.6, 0.42), (9.8, 0.42)):
        s.put([S.lathe("cap", [(0.02, 0.14), (0.14, 0.02), (0.13, 0.0)], 14, (0, 0, 1.48)), S.lathe("bulb", [(0, -0.02), (0.05, 0.02), (0.04, 0.05)], 10, (0, 0, 1.48), mix=0.0), post("iron", (0, 0, 1.62), (0, 0.28, 1.72), 0.012, 0.012, 6, k=2)], lx, lz, 0.0)

    # Counters: 1=2=C=D=L=T(1..12,0), G=G(0,1..4), C(1,4), GG(4..6,2), C(8,2), =P=P=P=(2..9,5)
    B2.curved_counter_with_rim(s, [(1, 0, 0.08), (12, 0, 0.08), (12, 1, 0.08), (1, 1, 0.08)], body="cab", top="top", rim="cap")
    B2.mount_doors(s, [(x + 0.5, 1 - 0.034 / T, 0, "drawers" if x % 2 else "double", 0.56) for x in range(1, 12)], panel="cabDoor", frame="cab", accent="cap", metal="knob")
    B2.curved_counter_with_rim(s, [(0, 1, 0.08), (1, 1, 0.08), (1, 4, 0.08), (0, 4, 0.08)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(1, 4, 0.08), (2, 4, 0.08), (2, 5, 0.08), (1, 5, 0.08)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(4, 2, 0.08), (6, 2, 0.08), (6, 3, 0.08), (4, 3, 0.08)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(8, 2, 0.08), (9, 2, 0.08), (9, 3, 0.08), (8, 3, 0.08)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(2, 5, 0.08), (9, 5, 0.08), (9, 6.02, 0), (2, 6.02, 0)], body="cab", top="top", rim="cap")

    s.put(S.stool_stack(4, "red", 0.24), 12.48, 5.48, 0.0, -14)
    s.put(R.plastic_baskets("cap", "wain"), 0.48, 5.48, 0.0, 14)
    s.put(R.newspaper_rack_prop(), 11.45, 5.48, 0.0, 180)
    s.put(S.steamers(3, 0.15), 12.50, 0.48, 0.0)
    s.put([*B2.wbox_b("wain", 0.46, 0.34, 0.38, 0, 0, 0.19, 0.06), *move(R.chopstick_caddy(), np.eye(3), (0, 0, 0.38))], 10.48, 5.48, 0.0)
    # Shutter pull hook pole tucked cleanly in corner!
    s.put([post("iron", (0, 0, 0), (0, 0, 1.38), 0.014, 0.014, 8, k=2)], 0.42, 0.42, 0.0)

    R.draw_soft_slab_floor(s, 0, 0, 13, 6, "pave", "paveB", "paveDeep", sz=0.66, seed=211)
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 0), (13, 0), (13, 6), (0, 6))]), -0.0075))
    z = -0.009
    s.out.append(ground(s, "road", [(-5, -4), (18, -4), (18, 11), (-5, 11)], z - 0.004, mix=0.06))
    s.out += slabs(s, [(-1.5, 6.9), (14.5, 6.9)], 0.9, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=212)
    s.put(S.shed(3.2, 1.5, 1.08, "trimDeep", "wain", seed=21), 6.2, -1.7, z, 0, "out")
    s.put(S.moped("cap"), 14.0, 4.2, z, 96, "out")
    s.put(S.street_lamp(1.52), 13.7, 6.5, z, 0, "out")
    s.put(S.pot_row(1.4, 3), 5.2, 6.65, z, 0, "out")
    s.floor = []
    return s


# ------------------------------------------------------------------ 2-2 早八的隊伍 (13x8)
def shop_2_2_redesign():
    pts = [(0, 0, 0), (11.0, 0, 0), (11.0, 4.0, 0), (13.03, 4.0, 0), (13.03, 8.03, 0), (0, 8.03, 0)]
    s = Shop("2-2", VENUE, M22, pts, lambda x, z: np.full(np.shape(z), HIGH), None, dict(plates=[], wash=None, washed=None), PAL_22)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    g = lambda i: s.seg[(i, "line")]
    wall_m = dict(low=("board", 0.62), rail="woodDark", base="woodDark")

    p_b = g(0)
    h_ent = Hole(s.u(p_b, 3.5, 0), 1.04, -0.012, 1.44, 0.14, glass=False)
    s.wall(p_b, holes=[h_ent], **wall_m)
    s.solid += hang(p_b, S.gateway(h_ent, "woodDark"), h_ent.u)
    s.solid += hang(p_b, S.noren(0.96, 0.24, 3, "red"), h_ent.u, 1.38, 0.02)
    # HERO: GIANT 3D Taiwanese rice-ball sign in center back wall!
    s.solid += hang(p_b, hero_taiwan_onigiri_sign(), s.u(p_b, 8.0, 0), 1.24, d=0.028)
    s.solid += hang(p_b, S.menu_strips(4, 2, 0.42), s.u(p_b, 1.65, 0), 1.22, d=0.022)
    s.solid += hang(p_b, S.calendar(0.24, 0.34), s.u(p_b, 10.1, 0), 1.20, d=0.022)

    p_rc = g(1)
    h_rw = Hole(s.u(p_rc, 11.0, 2.0), 1.18, 0.68, 1.54, 0.08, (4, 1), "woodDark")
    s.wall(p_rc, holes=[h_rw], **wall_m)
    p_st = g(2)
    s.wall(p_st, **wall_m)
    p_r = g(3)
    s.wall(p_r, **wall_m)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 13.03, 5.2), 1.26, d=0.022)

    p_f = g(4)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="woodDark")
    p_l = g(5)
    h_lw = Hole(s.u(p_l, 0, 2.5), 1.22, 0.66, 1.54, 0.08, (4, 1), "woodDark")
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, S.shelf(0.84, [(-0.26, S.jar(0.04, 0.09, fill="red")), (0.0, S.jar(0.04, 0.09, fill="gold")), (0.26, S.bowls(4, 0.05, "trim"))]), s.u(p_l, 0, 5.4), 1.12)
    s.band([p_b, p_rc, p_st, p_r, p_l], 1.88, "woodDark")
    ends(s, ((-0.08, 8.08), (13.08, 8.08)))

    # Wall-bracket wood/brass bell sconces along back wall (ZERO mid-room hanging cords!)
    for lx, lz in ((4.8, 0.42), (9.8, 0.42)):
        s.put([S.lathe("woodDark", [(0.02, 0.14), (0.14, 0.04), (0.16, 0.0)], 14, (0, 0, 1.48)), S.lathe("gold", [(0.16, 0.01), (0.16, -0.01)], 14, (0, 0, 1.48)), S.lathe("bulb", [(0, -0.02), (0.05, 0.02), (0.04, 0.05)], 10, (0, 0, 1.48), mix=0.0), post("woodDark", (0, 0, 1.62), (0, 0.28, 1.72), 0.012, 0.012, 6, k=2)], lx, lz, 0.0)

    # Counters: L(5,0), D====,=T=(2..10,4), PP(0,5..6), A(12,5), G(12,6), 1G2C3A4=C=(1..11,7)
    B2.curved_counter_with_rim(s, [(5, 0, 0.08), (6, 0, 0.08), (6, 1, 0.08), (5, 1, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(2, 4, 0.08), (7, 4, 0.08), (7, 5, 0.08), (2, 5, 0.08)], body="cab", top="top", rim="woodDark")
    B2.mount_doors(s, [(x + 0.5, 5 - 0.034 / T, 0, "drawers" if x % 2 else "double", 0.56) for x in range(2, 7)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(8, 4, 0.08), (11, 4, 0.08), (11, 5, 0.08), (8, 5, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(0, 5, 0.08), (1, 5, 0.08), (1, 7, 0.08), (0, 7, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(12, 5, 0.08), (13.02, 5, 0), (13.02, 7, 0), (12, 7, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(1, 7, 0.08), (11, 7, 0.08), (11, 8.02, 0), (1, 8.02, 0)], body="cab", top="top", rim="woodDark")

    # Tall iconic stack of bamboo steamers (一疊蒸籠!) + small-shop props!
    s.put(S.steamers(6, 0.195), 0.52, 0.52, 0.0)
    s.put(S.steamers(4, 0.175), 11.48, 4.48, 0.0)
    s.put(S.stool_stack(4, "red", 0.24), 12.48, 7.45, 0.0, -14)
    s.put(R.plastic_baskets("red", "gold"), 0.48, 7.45, 0.0, 14)
    s.put(R.newspaper_rack_prop(), 11.55, 7.45, 0.0, 180)
    s.put([*B2.wbox_b("wain", 0.46, 0.34, 0.38, 0, 0, 0.19, 0.06), *move(R.chopstick_caddy(), np.eye(3), (0, 0, 0.38))], 10.48, 0.48, 0.0)

    R.draw_terrazzo_floor(s, 0, 0, 11, 4, "tile", ("wain", "gold", "red", "metalDark"), 300, 221)
    R.draw_terrazzo_floor(s, 0, 4, 13, 8, "pave", ("wain", "gold", "red", "trim"), 340, 222)
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 0), (11, 0), (11, 4), (13, 4), (13, 8), (0, 8))]), -0.0075))
    z = -0.009
    s.out.append(ground(s, "road", [(-5, -4), (18, -4), (18, 12), (-5, 12)], z - 0.004, mix=0.06))
    s.out += slabs(s, [(-1.5, 8.9), (14.5, 8.9)], 0.9, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=223)
    s.put(S.shed(3.2, 1.5, 1.08, "trimDeep", "gold", seed=22), 5.6, -1.7, z, 0, "out")
    s.put(B2.bicycle_24("red"), 11.8, 2.2, z, 18, "out")
    s.put(S.pot_row(1.4, 2), 6.2, 8.65, z, 0, "out")
    s.put(S.street_lamp(1.52), 13.7, 8.4, z, 0, "out")
    s.floor = []
    return s


# ------------------------------------------------------------------ 2-4 前後場 (16x8)
def shop_2_4_redesign():
    pts = [(0, 0, 0), (16.03, 0, 0), (16.03, 8.03, 0), (3.0, 8.03, 0), (3.0, 6.0, 0), (0, 6.0, 0)]
    s = Shop("2-4", VENUE, M24, pts, lambda x, z: np.full(np.shape(z), HIGH), None, dict(plates=[], wash=None, washed=None), PAL_24)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    g = lambda i: s.seg[(i, "line")]
    wall_m = dict(low=("tile", 0.62), rail="metal", base="metalDark")

    p_b = g(0)
    h_ent = Hole(s.u(p_b, 4.5, 0), 1.04, -0.012, 1.44, 0.14, glass=False)
    h_bw = Hole(s.u(p_b, 2.2, 0), 1.24, 0.62, 1.54, 0.12, (2, 1), "metal")
    s.wall(p_b, holes=[h_ent, h_bw], **wall_m)
    s.solid += hang(p_b, S.gateway(h_ent, "metalDark"), h_ent.u)
    s.solid += hang(p_b, S.noren(0.96, 0.24, 3, "wain"), h_ent.u, 1.38, 0.02)
    # HERO #1: Row of 6 gleaming hanging frying pans across back kitchen wall (x=10..15)!
    s.solid += hang(p_b, hero_hanging_pans_rack_24(2.65), s.u(p_b, 12.6, 0), 1.28, d=0.024)
    s.solid += hang(p_b, S.menu_strips(4, 3, 0.42), s.u(p_b, 6.8, 0), 1.24, d=0.022)
    s.solid += hang(p_b, S.calendar(0.24, 0.34), s.u(p_b, 15.1, 0), 1.22, d=0.022)

    p_r = g(1)
    h_rw = Hole(s.u(p_r, 16.03, 3.8), 1.24, 0.64, 1.54, 0.12, (2, 1), "metal")
    s.wall(p_r, holes=[h_rw], **wall_m)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 16.03, 6.2), 1.26, d=0.022)

    p_f = g(2)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="metal")
    p_s1 = g(3)
    s.wall(p_s1, **wall_m)
    p_s2 = g(4)
    s.wall(p_s2, **wall_m)
    p_l = g(5)
    h_lw = Hole(s.u(p_l, 0, 2.8), 1.24, 0.62, 1.54, 0.12, (2, 1), "metal")
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.band([p_b, p_r, p_s1, p_s2, p_l], 1.88, "metalDark")
    ends(s, ((-0.08, 6.05), (3.0, 8.08), (16.08, 8.08)))

    # HERO #2: Sleek transparent brushed-steel glass partition frame separating front dining & back kitchen (x=9.0)!
    gx, gy0 = s.xy(9.0, 0.25)
    _, gy1 = s.xy(9.0, 3.95)
    # Overhead steel transom frame + two thin side mullions (walks right underneath, zero block!)
    s.solid.append(post("metalDark", (gx, gy0, 1.38), (gx, gy0, 1.88), 0.032, 0.032, 8, k=2))
    s.solid.append(post("metalDark", (gx, gy1, 1.38), (gx, gy1, 1.88), 0.032, 0.032, 8, k=2))
    s.solid += B2.wbox_b("metal", 0.08, abs(gy0 - gy1), 0.07, gx, (gy0 + gy1) / 2, 1.82, 0.06)
    s.solid += B2.wbox_b("metal", 0.08, abs(gy0 - gy1), 0.05, gx, (gy0 + gy1) / 2, 1.38, 0.06)
    s.glass.append(S.quad("glass", [(gx, gy1, 1.43), (gx, gy0, 1.43), (gx, gy0, 1.82), (gx, gy1, 1.82)], (1, 0, 0), 0.0))

    # Wall-bracket opal steel sconces along back wall (ZERO mid-room hanging cords!)
    for lx, lz in ((6.2, 0.42), (10.5, 0.42)):
        s.put([S.lathe("metal", [(0.02, 0.14), (0.14, 0.02)], 12, (0, 0, 1.50)), S.blob("bulb", (0, 0, 1.44), (0.08, 0.08, 0.08), 12, 8, mix=0.0), post("metalDark", (0, 0, 1.64), (0, 0.28, 1.72), 0.012, 0.012, 6, k=2)], lx, lz, 0.0)

    # Counters: back TLPPGG(9..15,0), M6GD45(15,1..7), pass =(9..13,4), C(9,5), island GG(12..14,2), front 1C2A3(10..15,7)
    B2.curved_counter_with_rim(s, [(9, 0, 0.06), (15, 0, 0.06), (15, 1, 0.06), (9, 1, 0.06)], body="cab", top="top", rim="metalDark")
    B2.mount_doors(s, [(x + 0.5, 1 - 0.034 / T, 0, "drawers" if x % 2 else "double", 0.56) for x in range(9, 15)], panel="cabDoor", frame="cab", accent="metal", metal="knob")
    B2.curved_counter_with_rim(s, [(15, 1, 0.06), (16.02, 1, 0), (16.02, 7, 0), (15, 7, 0.06)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(9, 4, 0.06), (13, 4, 0.06), (13, 5, 0.06), (9, 5, 0.06)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(9, 5, 0.06), (10, 5, 0.06), (10, 6, 0.06), (9, 6, 0.06)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(12, 2, 0.06), (14, 2, 0.06), (14, 3, 0.06), (12, 3, 0.06)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(10, 7, 0.06), (15, 7, 0.06), (15, 8.02, 0), (10, 8.02, 0)], body="cab", top="top", rim="metalDark")

    s.put(S.stool_stack(4, "red", 0.24), 0.48, 0.48, 0.0, 12)
    s.put(R.newspaper_rack_prop(), 3.48, 7.45, 0.0, 90)
    s.put(S.steamers(4, 0.16), 15.48, 0.48, 0.0)
    s.put(R.plastic_baskets("wain", "red"), 15.48, 7.45, 0.0, -14)
    s.put([*B2.wbox_b("wain", 0.46, 0.34, 0.38, 0, 0, 0.19, 0.06), *move(R.chopstick_caddy(), np.eye(3), (0, 0, 0.38))], 8.48, 0.48, 0.0)

    R.draw_terrazzo_floor(s, 0, 0, 9, 6, "pave", ("wain", "gold", "red", "trim"), 320, 241)
    R.draw_terrazzo_floor(s, 3, 6, 9, 8, "pave", ("wain", "gold", "red", "trim"), 140, 242)
    R.draw_soft_slab_floor(s, 9, 0, 16, 8, "tile", "tileB", "grout", sz=0.58, seed=243)
    s.solid.append(lid("grout", np.array([s.xy(*q) for q in ((0, 0), (16, 0), (16, 8), (3, 8), (3, 6), (0, 6))]), -0.0075))
    z = -0.009
    s.out.append(ground(s, "road", [(-5, -4), (21, -4), (21, 12), (-5, 12)], z - 0.004, mix=0.06))
    s.out += slabs(s, [(-1.5, 8.9), (17.5, 8.9)], 0.9, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=244)
    s.put(S.shed(3.4, 1.5, 1.08, "trimDeep", "wain", seed=24), 8.2, -1.7, z, 0, "out")
    s.put(B2.tw_mailbox_24(), 16.55, 5.8, z, -90, "out")
    s.put(B2.bicycle_24("water"), 17.0, 3.6, z, 96, "out")
    s.put(S.street_lamp(1.52), 16.6, 8.4, z, 0, "out")
    s.put(S.pot_row(1.4, 4), 7.8, 8.65, z, 0, "out")
    s.floor = []
    return s


# ------------------------------------------------------------------ 2-5 校門口 (17x8, two zones: a=shop 0..10, b=school gate 9..17)
def shop_2_5_a():
    pts = [(-0.03, -0.03, 0), (9.50, -0.03, 0), (9.50, 8.03, 0), (-0.03, 8.03, 0)]
    s = Zone("2-5_a", VENUE, M25, (0, 0, 10, 8), pts, True, PAL_25)
    s.name = "校門早餐店"
    g = s.g
    wall_m = dict(low=("brick", 0.60), rail="trim", base="woodDark")

    p_b = g(0)
    h_bw = Hole(s.u(p_b, 2.2, -0.03), 1.18, 0.64, 1.56, 0.30, (2, 1), "trim")
    s.wall(p_b, holes=[h_bw], **wall_m)
    # HERO: Giant round school morning clock on back wall!
    s.solid += hang(p_b, hero_school_clock_25(0.46), s.u(p_b, 5.8, -0.03), 1.32, d=0.026)
    s.solid += hang(p_b, S.menu_strips(4, 1, 0.42), s.u(p_b, 8.2, -0.03), 1.22, d=0.022)
    s.solid += hang(p_b, S.calendar(0.24, 0.34), s.u(p_b, 0.65, -0.03), 1.22, d=0.022)

    p_l = g(3)
    h_lw = Hole(s.u(p_l, -0.03, 3.6), 1.22, 0.64, 1.56, 0.30, (2, 1), "trim")
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, S.wall_fan(0.17), s.u(p_l, -0.03, 5.8), 1.26, d=0.022)
    p_f = g(2)
    s.wall(p_f, None, base=False, outer="brick", tall=LOW, coping="trim")
    s.band([p_b, p_l], 1.88, "cap")
    ends(s, ((-0.08, 8.08),))

    for lx, lz in ((3.2, 0.65), (7.6, 0.65)):
        s.put([S.lathe("grass", [(0.02, 0.14), (0.14, 0.02)], 12, (0, 0, 1.46)), S.blob("bulb", (0, 0, 1.40), (0.075, 0.075, 0.075), 12, 8, mix=0.0), post("iron", (0, 0, 1.60), (0, 0, 2.02), 0.008, 0.008, 6, k=2)], lx, lz, 0.0)

    # Counters: 1G2C3A4A(1..9,0), 5G6G7C(0,1..7), island GG/AN(3..5,3..4), =(6,4),(8,5), LMD=TPP(1..8,7)
    B2.curved_counter_with_rim(s, [(1, 0, 0.06), (9, 0, 0.06), (9, 1, 0.06), (1, 1, 0.06)], body="cab", top="top", rim="cap")
    B2.mount_doors(s, [(x + 0.5, 1 - 0.034 / T, 0, "drawers" if x % 2 else "double", 0.56) for x in range(1, 9)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(0, 1, 0.06), (1, 1, 0.06), (1, 7, 0.06), (0, 7, 0.06)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(3, 3, 0.08), (5, 3, 0.08), (5, 5, 0.08), (3, 5, 0.08)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(6, 4, 0.06), (7, 4, 0.06), (7, 5, 0.06), (6, 5, 0.06)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(8, 5, 0.06), (9, 5, 0.06), (9, 6, 0.06), (8, 6, 0.06)], body="cab", top="top", rim="cap")
    B2.curved_counter_with_rim(s, [(1, 7, 0.06), (8, 7, 0.06), (8, 8.02, 0), (1, 8.02, 0)], body="cab", top="top", rim="cap")

    s.put(S.steamers(4, 0.16), 0.48, 0.48, 0.0)
    s.put(R.plastic_baskets("grass", "red"), 0.48, 7.46, 0.0, 14)
    s.put(S.stool_stack(4, "red", 0.24), 8.55, 7.46, 0.0, -14)
    R.draw_terrazzo_floor(s, 0, 0, 9.5, 8, "tile", ("grass", "brick", "gold", "trim"), 380, 251)
    s.solid.append(lid("grout", np.array([s.xy(*q) for q in ((0, 0), (9.5, 0), (9.5, 8), (0, 8))]), -0.0075))
    z = -0.009
    s.out.append(ground(s, "road", [(-5, -4), (11, -4), (11, 12), (-5, 12)], z - 0.004, mix=0.06))
    s.put(S.shed(2.6, 1.5, 1.08, "brick", "grass", seed=25), -2.5, 3.8, z, 90, "out")
    s.put(S.moped("red"), -1.2, 6.2, z, 88, "out")
    s.floor = []
    return s


def shop_2_5_b():
    pts = [(9.50, -0.03, 0), (17.03, -0.03, 0), (17.03, 8.03, 0), (9.50, 8.03, 0)]
    s = Zone("2-5_b", VENUE, M25, (9, 0, 8, 8), pts, True, PAL_25)
    s.name = "校門口廣場"
    g = s.g
    wall_m = dict(low=("brick", 0.62), rail="trim", base="woodDark")

    p_b = g(0)
    s.wall(p_b, **wall_m)
    # HERO #1: Campus schoolbag hook rack (書包架) + second big round clock!
    s.solid += hang(p_b, B2.schoolbag_hooks_25(), s.u(p_b, 12.2, -0.03), 1.06, d=0.024)
    s.solid += hang(p_b, hero_school_clock_25(0.38), s.u(p_b, 15.2, -0.03), 1.32, d=0.024)

    # Right edge: BRICK CAMPUS PERIMETER FENCE + GATE PILLARS + FICTIONAL CREST (E at x=16, z=4)!
    p_r = g(1)
    h_gate = Hole(s.u(p_r, 17.03, 4.5), 1.24, -0.012, 1.62, 0.0, glass=False)
    s.wall(p_r, holes=[h_gate], low=("brick", 0.88), rail="trim", base="woodDark", tall=1.22, coping="trim")
    # Two chunky brick campus gate pillars flanking E(16,4)!
    for gz in (3.55, 5.45):
        s.put([
            *B2.wbox_b("brick", 0.44, 0.44, 1.68, 0, 0, 0.0, 0.08),
            *B2.wbox("trim", 0.52, 0.52, 0.12, 0, 0, 1.68, 0.06),
            *B2.wbox("grass", 0.34, 0.34, 0.14, 0, 0, 1.80, 0.04),
            S.blob("gold", (0, 0, 2.02), (0.08, 0.08, 0.08), 10, 8, mix=0.0),
        ], 16.92, gz, 0.0)
    # Fictional geometric crest emblem hanging on north gate pillar (ZERO real name, ZERO text!)
    s.solid += hang(p_r, hero_school_gate_crest_25(), s.u(p_r, 17.03, 2.35), 1.12, d=0.028)

    p_f = g(2)
    s.wall(p_f, None, base=False, outer="brick", tall=0.42, coping="trim")
    s.band([p_b], 1.88, "cap")
    ends(s, ((17.08, 8.08),))

    # Stall stand platform JJ(11..12,3) — student queue strictly CLEAR!
    s.step([(11, 3, 0), (13, 3, 0), (13, 4, 0), (11, 4, 0)], 0.06, "grass", "wood", 0.08)
    s.put(R.newspaper_rack_prop(), 10.05, 7.42, 0.0, 90)
    s.put(S.stool_stack(4, "red", 0.24), 16.35, 7.42, 0.0, -14)
    s.put([*B2.wbox_b("grass", 0.48, 0.34, 0.38, 0, 0, 0.19, 0.06), *move(R.chopstick_caddy(), np.eye(3), (0, 0, 0.38))], 16.35, 0.60, 0.0)

    R.draw_brick_floor(s, 9.5, 0, 17, 8, "pave", "paveB", "paveDeep", seed=255)
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((9.5, 0), (17, 0), (17, 8), (9.5, 8))]), -0.0075))
    z = -0.009
    s.out.append(ground(s, "grass", [(8, -4), (24, -4), (24, 12), (8, 12)], z - 0.004, mix=0.10))
    s.out += slabs(s, [(17.4, 8.8), (17.4, -1.0)], 0.9, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=256)
    s.put(B2.traffic_cone_25(), 18.0, 3.2, z, 0, "out")
    s.put(B2.traffic_cone_25(), 18.0, 5.8, z, 0, "out")
    s.put(B2.bicycle_24("red"), 18.6, 1.8, z, 96, "out")
    s.put(S.pot_row(1.4, 6), 13.0, 8.65, z, 0, "out")
    s.put(S.street_lamp(1.52), 17.5, 8.4, z, 0, "out")
    s.floor = []
    return s


# ------------------------------------------------------------------ 2-6 週末早午餐 (16x15, STAIRS AT x=4..8!)
def shop_2_6_a():
    pts = [(-0.03, 6.97, 0), (16.03, 6.97, 0), (16.03, 15.03, 0), (-0.03, 15.03, 0)]
    s = Zone("2-6_a", VENUE, M26, (0, 7, 16, 8), pts, True, PAL_26_1F)
    s.name = "早午餐一樓"
    g = s.g
    wall_m = dict(low=("board", 0.58), rail="wood", base="woodDark")

    p_b = g(0)
    # EXACT GRID r07: ####XXXX######## -> stairs at cols 4..8!
    h_st = Hole(s.u(p_b, 6.0, 6.97), 4.0 * T - 0.12, -0.012, 1.96, 0.12, glass=False)
    h_bw = Hole(s.u(p_b, 2.0, 6.97), 1.18, 0.58, 1.62, 0.30, (2, 2), "trim")
    s.wall(p_b, holes=[h_st, h_bw], **wall_m)
    s.solid += hang(p_b, S.gateway(h_st, "woodDark"), h_st.u)
    # HERO: HUGE 3D egg-crepe griddle sign on back wall right side!
    s.solid += hang(p_b, hero_egg_crepe_griddle_sign_26(), s.u(p_b, 11.4, 6.97), 1.24, d=0.028)
    s.solid += hang(p_b, S.menu_strips(4, 5, 0.42), s.u(p_b, 14.3, 6.97), 1.22, d=0.022)
    s.solid += hang(p_b, S.calendar(0.24, 0.34), s.u(p_b, 0.65, 6.97), 1.20, d=0.022)

    p_r = g(1)
    h_rw = Hole(s.u(p_r, 16.03, 11.2), 1.24, 0.58, 1.62, 0.30, (2, 2), "trim")
    s.wall(p_r, holes=[h_rw], **wall_m)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 16.03, 13.6), 1.24, d=0.022)

    p_f = g(2)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="wood")
    p_l = g(3)
    h_ex = Hole(s.u(p_l, -0.03, 10.5), 1.02, -0.012, 1.44, 0.16, glass=False)
    h_pk = Hole(s.u(p_l, -0.03, 13.0), 1.46, 0.56, 1.42, 0.12, glass=False)
    s.wall(p_l, holes=[h_ex, h_pk], **wall_m)
    s.solid += hang(p_l, S.noren(0.96, 0.24, 3, "wain"), h_ex.u, 1.38, 0.02)
    s.band([p_b, p_r, p_l], 1.88, "woodDark")
    ends(s, ((-0.08, 15.08), (16.08, 15.08)))

    # Wall-bracket brass dome lamps along back wall (ZERO mid-room hanging cords!)
    for lx, lz in ((9.6, 7.42), (13.2, 7.42)):
        s.put([S.lathe("gold", [(0.03, 0.16), (0.14, 0.04), (0.175, 0.0)], 16, (0, 0, 1.50)), S.lathe("bulb", [(0, -0.02), (0.055, 0.01), (0.045, 0.05)], 10, (0, 0, 1.50), mix=0.0), post("woodDark", (0, 0, 1.66), (0, 0.28, 1.74), 0.012, 0.012, 6, k=2)], lx, lz, 0.0)

    # Counters: 1G2C3A(15,8..14), DT(5..6,10), GG=(10..12,10), D=(6..7,12), C=A(10..12,12), front L=M=8G9G4A5G67(1..15,14)
    B2.curved_counter_with_rim(s, [(15, 8, 0.08), (16.02, 8, 0), (16.02, 14, 0), (15, 14, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(5, 10, 0.08), (7, 10, 0.08), (7, 11, 0.08), (5, 11, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(10, 10, 0.08), (13, 10, 0.08), (13, 11, 0.08), (10, 11, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(6, 12, 0.08), (8, 12, 0.08), (8, 13, 0.08), (6, 13, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(10, 12, 0.08), (13, 12, 0.08), (13, 13, 0.08), (10, 13, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(1, 14, 0.08), (15, 14, 0.08), (15, 15.02, 0), (1, 15.02, 0)], body="cab", top="top", rim="woodDark")
    B2.mount_doors(s, [(x + 0.5, 14 + 0.034 / T, 180, "double" if x % 2 else "drawers", 0.56) for x in range(1, 15)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(0, 12, 0.08), (1, 12, 0.08), (1, 14, 0.08), (0, 14, 0.08)], body="cab", top="top", rim="woodDark")

    s.put(S.steamers(4, 0.16), 15.48, 14.48, 0.0)
    s.put(S.stool_stack(4, "red", 0.24), 0.48, 14.48, 0.0, 14)
    s.put(R.plastic_baskets("wain", "gold"), 0.48, 7.48, 0.0, -10)
    s.put([*B2.wbox_b("wain", 0.48, 0.34, 0.38, 0, 0, 0.19, 0.06), *move(R.chopstick_caddy(), np.eye(3), (0, 0, 0.38))], 15.48, 7.48, 0.0)

    # Unified wood UP stairs at cols 4..8!
    R.stairs_1f_up(s, 4.06, 7.94, 7.72, 5.50, n=10, h_top=1.54)
    R.draw_wood_planks(s, 0, 7, 16, 15, "pave", "paveB", plank_w=0.28, seed=261)
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 7), (16, 7), (16, 15), (0, 15))]), -0.0075))
    z = -0.009
    s.out.append(ground(s, "road", [(-6, 3), (22, 3), (22, 20), (-6, 20)], z - 0.004, mix=0.06))
    s.out += slabs(s, [(-1.5, 15.9), (17.5, 15.9)], 0.9, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=263)
    s.put(S.shed(2.6, 1.5, 1.08, "trimDeep", "wain", seed=26), -2.5, 10.6, z, 90, "out")
    s.put(S.shed(2.6, 1.5, 1.08, "brick", "gold", seed=27), 18.5, 11.2, z, -90, "out")
    s.put(S.street_lamp(1.52), 16.6, 15.8, z, 0, "out")
    s.put(S.pot_row(1.6, 5), 8.2, 15.65, z, 0, "out")
    s.floor = []
    return s


def shop_2_6_b():
    pts = [(-0.03, -0.03, 0), (13.0, -0.03, 0), (13.0, 3.0, 0), (16.03, 3.0, 0), (16.03, 7.03, 0), (-0.03, 7.03, 0)]
    s = Zone("2-6_b", VENUE, M26, (0, 0, 16, 8), pts, True, PAL_26_2F)
    s.name = "早午餐露台二樓"
    g = s.g
    wall_m = dict(low=("board", 0.56), rail="wood", base="woodDark")

    p_b = g(0)
    hw1 = Hole(s.u(p_b, 2.8, -0.03), 1.48, 0.52, 1.66, 0.34, (2, 2), "trim")
    hw2 = Hole(s.u(p_b, 7.6, -0.03), 2.15, 0.48, 1.72, 0.38, (3, 2), "trim")
    s.wall(p_b, holes=[hw1, hw2], **wall_m)
    s.solid += hang(p_b, S.picture(0.36, 0.26, 2), s.u(p_b, 11.0, -0.03), 1.32, d=0.022)
    s.solid += hang(p_b, S.calendar(0.24, 0.34), s.u(p_b, 11.0, -0.03), 0.92, d=0.022)
    s.solid += hang(p_b, S.clock(0.16), s.u(p_b, 5.1, -0.03), 1.42, d=0.022)

    p_s1 = g(1)
    s.wall(p_s1, **wall_m)
    p_s2 = g(2)
    s.wall(p_s2, **wall_m)
    p_r = g(3)
    h_rw = Hole(s.u(p_r, 16.03, 5.0), 1.24, 0.58, 1.62, 0.28, (2, 2), "trim")
    s.wall(p_r, holes=[h_rw], **wall_m)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 16.03, 6.2), 1.24, d=0.022)

    p_par_l = Line(np.array([*s.xy(4.0, 7.03)]), np.array([*s.xy(-0.03, 7.03)]))
    s.wall(p_par_l, None, base=False, outer="wain", tall=0.34, coping="wood")
    p_par_r = Line(np.array([*s.xy(16.03, 7.03)]), np.array([*s.xy(8.0, 7.03)]))
    s.wall(p_par_r, None, base=False, outer="wain", tall=0.34, coping="wood")
    p_l = g(5)
    h_lw = Hole(s.u(p_l, -0.03, 2.2), 1.32, 0.58, 1.62, 0.28, (2, 2), "trim")
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, S.menu_strips(4, 2, 0.42), s.u(p_l, -0.03, 4.9), 1.22, d=0.022)
    s.band([p_b, p_s1, p_s2, p_r, p_l], 1.88, "woodDark")
    ends(s, ((-0.08, 7.08), (16.08, 7.08)))

    # 2F TERRACE HERO: Striped brunch parasols & lush potted plants on outdoor balcony notch (13..16, 0..3) AND corner!
    s.out += B2.wbox_b("woodPale", 2.35, 2.35, 0.12, *s.xy(14.5, 1.5), -0.06, 0.08)
    s.put(brunch_parasol_mini("wain", "trim", 0.62, 1.38), 14.5, 1.55, 0.06, 0, "out")
    s.put(S.pot_plant("leafy", 1.05, 3), 13.7, 0.65, 0.06, 0, "out")
    s.put(S.pot_plant("leafy", 0.92, 5), 15.3, 0.72, 0.06, 0, "out")
    s.put(S.pot_plant("leafy", 0.95, 2), 0.52, 0.52, 0.0)
    s.put(S.pot_plant("leafy", 0.92, 4), 12.45, 0.52, 0.0)
    s.put(brunch_parasol_mini("red", "trim", 0.48, 1.32), 15.35, 3.65, 0.0)
    s.put(R.newspaper_rack_prop(), 15.48, 6.45, 0.0, -90)
    s.put(S.stool_stack(4, "red", 0.24), 0.52, 6.42, 0.0, 12)
    s.put([*B2.wbox_b("wain", 0.48, 0.34, 0.38, 0, 0, 0.19, 0.06), *move(R.chopstick_caddy(), np.eye(3), (0, 0, 0.38))], 12.48, 2.55, 0.0)

    # Unified wood DOWN stairwell at EXACT cols 4..8 matching 1F!
    R.stairs_2f_down(s, 4.02, 7.98, 6.86, 8.54, n=9, h_drop=-1.14)

    R.large_soft_flower_tiles(s, 0, 0, 13, 7, z=0.0005, slots=("pave", "paveB", "line"))
    R.large_soft_flower_tiles(s, 13, 3, 16, 7, z=0.0005, slots=("pave", "paveB", "line"))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 0), (13, 0), (13, 3), (16, 3), (16, 6.86), (0, 6.86))]), -0.0075))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 6.86), (4, 6.86), (4, 7.03), (0, 7.03))]), -0.0075))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((8, 6.86), (16, 6.86), (16, 7.03), (8, 7.03))]), -0.0075))

    # Rooftops + blue sky + CONTINUOUS 1F facade under 2F front edge (ZERO sky void below stairs!)
    R.exterior_2f_sky_rooftops_15(s)
    R.exterior_1f_facade_under_2f(s, z_front=7.03, wall_slot="wall", dado_slot="wain", sign_cols=("wain", "gold", "red"), aw_cols=("red", "trim", "gold", "trim"), stair_hole=[(0.0, 3.75), (8.25, 16.0)])
    s.floor = []
    return s


def main():
    R.export_shop_bundle(OUT_DIR / "2-1", "2-1", [shop_2_1_redesign], is_zone=False)
    R.export_shop_bundle(OUT_DIR / "2-2", "2-2", [shop_2_2_redesign], is_zone=False)
    R.export_shop_bundle(OUT_DIR / "2-4", "2-4", [shop_2_4_redesign], is_zone=False)
    R.export_shop_bundle(OUT_DIR / "2-5", "2-5", [shop_2_5_a, shop_2_5_b], is_zone=True)
    R.export_shop_bundle(OUT_DIR / "2-6", "2-6", [shop_2_6_a, shop_2_6_b], is_zone=True)


if __name__ == "__main__":
    main()
