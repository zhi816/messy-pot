"""Redesign Alley Shops Builder: 1-1, 1-2, 1-3, 1-4, 1-6 (standard matching approved 1-5 & 2-3!).
Each shop has its own distinct muted palette (target mean 165..180, >225 <= 10%;
1-6 night banquet target mean 140..165, >225 <= 10%), unique floor, window shape,
lighting fixture, unmistakable HERO sign readable at 667x325, continuous thin walls,
connected rounded counters with drawers/doors/trim, street scene, and Taiwanese props!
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
import shops as SH
import shops_breakfast_v2 as B2
import takeaway_window as TW
import shops_redesign_15_23 as R
from dining import P_, Q, T, cap, move, post, rect, rope, slab, turn
from sdf import V, smoothstep
from shop_base import HIGH, LOW, Shop, ground, slabs
from shop_zones import Zone
from shopkit import Hole, Line, TH, TOP, hang, lid
from shops_3 import ends

ROOT = Path(HERE).resolve().parents[1]
ALLEY = "alley-diner"
MAPS = ROOT / "docs" / "levels" / "data"
OUT_DIR = ROOT / "assets" / "glb" / "redesign" / "shops"

M11 = json.loads((MAPS / "1-1.json").read_text(encoding="utf-8"))["grid"]
M12 = json.loads((MAPS / "1-2.json").read_text(encoding="utf-8"))["grid"]
M13 = json.loads((MAPS / "1-3.json").read_text(encoding="utf-8"))["grid"]
M14 = json.loads((MAPS / "1-4.json").read_text(encoding="utf-8"))["grid"]
M16 = json.loads((MAPS / "1-6.json").read_text(encoding="utf-8"))["grid"]

# ------------------------------------------------------------------ 5 DISTINCT MUTED PALETTES
PAL_11 = dict(
    R.PAL_15_1F,
    wall="#cf9075", wallDeep="#a56a52",                 # warm terracotta red brick!
    wain="#427058", wainB="#57876d", wainDeep="#2f5340",# deep forest green canvas/dado!
    tile="#c2b8a4", tileB="#b3a894", grout="#8c8170",
    pave="#c2b09c", paveB="#d0c0ac", line="#96836c", paveDeep="#9b8b78",
    cab="#567d66", cabDeep="#3c5c4a", cabDoor="#c0b19e",
    top="#b89068", topDeep="#8d6a48",                   # oiled timber stall tops
    cap="#355e49", capDeep="#244233",
    red="#c4563e", gold="#d1a23e", lamp="#3c6952", lampDeep="#284a38",
    brick="#ba745a", brickB="#a5624a", brickDeep="#804935", mortar="#cabba8",
    metal="#a8b2b6", metalDark="#727e84",
)
PAL_12 = dict(
    R.PAL_15_1F,
    wall="#cfb99e", wallDeep="#a89378",                 # milk-tea plaster!
    wain="#b25849", wainB="#c66b5b", wainDeep="#863f33",# brick red!
    tile="#aba295", tileB="#9c9386", grout="#7b7368",
    pave="#be9076", paveB="#cca188", line="#9a6f58", paveDeep="#96715c",
    cab="#a65446", cabDeep="#7d3c31", cabDoor="#ccb79c",
    top="#a8b1b3", topDeep="#7d8688",                   # stainless noodle bar
    cap="#96473a", capDeep="#703329",
    red="#c05240", gold="#d1a140", lamp="#c2955e", lampDeep="#967042",
    brick="#b86856", brickB="#a25848", brickDeep="#7d4134", mortar="#cfc2aa",
)
PAL_13 = dict(
    R.PAL_15_1F,
    wall="#ccc3ac", wallDeep="#a89e88",                 # oat cream upper walls
    wain="#657d54", wainB="#7b9669", wainDeep="#4a5f3c",# olive green!
    tile="#a8af9d", tileB="#989f8d", grout="#757d6c",
    pave="#be9e78", paveB="#ac8b66", line="#856848", paveDeep="#8d7052",
    cab="#607850", cabDeep="#455938", cabDoor="#c6b08e",
    top="#b2885c", topDeep="#85623f",                   # rich walnut-honey timber
    wood="#b2865a", woodDark="#6e4e34", woodPale="#c8a076",
    cap="#566b46", capDeep="#3c4d30",
    red="#c6583e", gold="#d4a440", lamp="#cc6e46", lampDeep="#9c5132",
)
# 1-4 UNIFIED continuous shop palette (fresh creamy-oat + celadon-teal retro diner floor, NO ugly brown hex!)
PAL_14_UNIFIED = dict(
    R.PAL_15_1F,
    wall="#99a8a6", wallDeep="#758482",                 # calm back-alley sage-grey plaster
    wain="#4c827f", wainB="#5e9692", wainDeep="#36625f",# deep teal-green dado & trim!
    tile="#7d8c8f", tileB="#6f7e81", grout="#525d60",   # cool slate kitchen floor
    pave="#a99e8b", paveB="#9d927f", line="#588a83", paveDeep="#786f5f", # fresh airy cream + celadon blossom tiles!
    cab="#487875", cabDeep="#325754", cabDoor="#9eaea9",# ONE teal cabinet tone everywhere!
    top="#8f9ba1", topDeep="#657177",                   # ONE brushed stainless counter top everywhere!
    cap="#406967", capDeep="#2c4a48",
    metal="#a6b2b6", metalDark="#6c7a80", iron="#3e494d",
    wood="#a67c52", woodDark="#725235", woodPale="#c0966c",
    red="#c05c44", gold="#cfa240",
)
# 1-6 NIGHTTIME banquet shop (target mean 140..165, >225 <= 10%!)
PAL_16_1F = dict(
    R.PAL_15_1F,
    wall="#8f4c4a", wallDeep="#693332",                 # wine-burgundy night wall!
    wain="#5e2d2e", wainB="#753a3b", wainDeep="#421d1e",
    tile="#6e635e", tileB="#5f5550", grout="#443c38",
    pave="#8c6d5c", paveB="#9e7f6e", line="#754942", paveDeep="#664f42",
    cab="#693435", cabDeep="#472122", cabDoor="#b08c70",
    top="#8e9496", topDeep="#656b6e",                   # muted steel kitchen tops
    wood="#8c6040", woodDark="#523522", woodPale="#a87a56",
    trim="#c4b59c", trimDeep="#9c8e78",
    cap="#b38930", capDeep="#84621e",                   # banquet gold trim!
    red="#aa3535", ember="#7e2222", gold="#c99c3c",
    lamp="#c99c3c", lampDeep="#967022", bulb="#ffd46e",
    road="#42464f", roadDeep="#32353d",
    glass="#4c5c75", glassDeep="#364357",
)
PAL_16_2F = dict(
    PAL_16_1F,
    wall="#9e5a50", wallDeep="#753f37",                 # warmer festive banquet hall!
    wain="#733434", wainB="#8c4242", wainDeep="#522323",
    pave="#997762", paveB="#ab8b76", line="#8d4642", paveDeep="#735847",
    cab="#7a3838", cabDeep="#542424", cabDoor="#c4a27c",
    top="#9c724c", topDeep="#6e4e32",
)


# ------------------------------------------------------------------ Unique Lighting Fixtures & Heroes
def enamel_shade_pendant(z_bot=1.44, r=0.17, shade_slot="wain"):
    return [
        S.lathe(shade_slot, [(0.02, 0.16), (r * 0.45, 0.13), (r, 0.02), (r * 0.94, 0.0)], 18, (0, 0, z_bot)),
        S.lathe("bulb", [(0, -0.02), (0.055, 0.0), (0.055, 0.05), (0, 0.06)], 12, (0, 0, z_bot), mix=0.0),
        post("iron", (0, 0, z_bot + 0.15), (0, 0, z_bot + 0.65), 0.008, 0.008, 6, k=2),
    ]


def bamboo_cone_pendant(z_bot=1.44, r=0.20):
    return [
        S.lathe("woodPale", [(0.03, 0.18), (r * 0.62, 0.11), (r, 0.0), (r * 0.92, -0.01)], 16, (0, 0, z_bot), mix=0.08),
        S.lathe("woodDark", [(r * 1.01, 0.015), (r * 1.01, -0.008)], 16, (0, 0, z_bot)),
        S.lathe("bulb", [(0, -0.025), (0.06, 0.01), (0.05, 0.06)], 12, (0, 0, z_bot), mix=0.0),
        post("woodDark", (0, 0, z_bot + 0.18), (0, 0, z_bot + 0.62), 0.007, 0.007, 6, k=2),
    ]


def caged_iron_sconce(r=0.11):
    return [
        *B2.wbox_b("iron", 0.18, 0.14, 0.04, 0, 0, 0.0, 0.12),
        *move([S.blob("bulb", (0, 0, 0.06), (r * 0.72, r * 0.72, r * 0.95), 12, 8, mix=0.0)], B2.rot_x(-90), (0, 0, 0.04)),
        *move([S.ring2("iron", (0, 0), r * 0.85, 0.014, 0.07, n=10)], np.eye(3), (0, 0, 0.01)),
    ]


def hero_steaming_soup_pot_sign():
    """1-1 HERO: BIG steaming soup cauldron relief sign (front-facing in K.hang() frame!)."""
    out = [
        *B2.wbox_b("wain", 1.96, 1.12, 0.04, 0, 0.02, 0.0, 0.08),
        *B2.wbox_b("gold", 1.84, 1.00, 0.048, 0, 0.02, 0.012, 0.05),
        *B2.wbox_b("trim", 1.72, 0.88, 0.052, 0, 0.02, 0.018, 0.06),
    ]
    z = 0.078
    # Big cast-iron soup pot body + side handles + simmering golden broth + wonton & scallions + steam swirls!
    pts_pot = [(math.cos(a) * 0.56, math.sin(a) * 0.36 - 0.10) for a in np.linspace(math.pi, math.tau, 20)]
    out.append(cap("iron", [(x, y, z) for x, y in pts_pot], (0, 0, 1), 0.06))
    out += B2.wbox("iron", 1.24, 0.08, 0.05, 0, -0.09, z + 0.02, 0.04)
    out += B2.wbox("iron", 0.14, 0.09, 0.04, -0.62, -0.10, z + 0.01, 0.04)
    out += B2.wbox("iron", 0.14, 0.09, 0.04, 0.62, -0.10, z + 0.01, 0.04)
    out.append(S.blob("gold", (0, -0.02, z + 0.03), (0.50, 0.11, 0.06), 18, 8, mix=0.0))
    for ox, oy, sl, rr in ((-0.22, -0.01, "trim", 0.085), (0.04, 0.01, "trim", 0.075), (0.26, -0.02, "red", 0.065), (-0.08, 0.04, "leaf", 0.042), (0.16, 0.03, "leaf", 0.038)):
        out.append(S.dot(sl, (ox, oy), rr, z + 0.078, 12, 0.02))
    # Thick bold swirling steam plumes rising above pot!
    for sx in (-0.28, 0.0, 0.28):
        pts_s = [(sx + 0.065 * math.sin(t * 7.5), 0.14 + t * 0.34) for t in np.linspace(0, 1, 10)]
        out.append(S.line("foam", pts_s, 0.036, z + 0.05))
    return out


def hero_noodles_and_bamboo_scoops(w=2.72, h=1.18):
    """1-2 HERO: Bold 3D projecting wooden noodle-drying rack with 8 rounded golden noodle bundles
    hanging in real relief + two large bamboo strainer scoops (竹撈勺) cleanly flanking left & right!
    """
    out = [
        # Deep shadow-box backing frame so bright golden noodles POP unmistakably at 667x325!
        *B2.wbox_b("woodDark", w, h, 0.045, 0, 0.02, 0.0, 0.06),
        *B2.wbox_b("wain", w - 0.14, h - 0.14, 0.052, 0, 0.02, 0.012, 0.05),
        # Projecting side arms & thick round bamboo top drying bar (sticks out 0.24m from wall!)
        *B2.wbox_b("woodDark", 0.09, 0.09, 0.26, -0.98, 0.36, 0.04, 0.08),
        *B2.wbox_b("woodDark", 0.09, 0.09, 0.26, 0.98, 0.36, 0.04, 0.08),
        post("woodPale", (-1.04, 0.36, 0.23), (1.04, 0.36, 0.23), 0.042, 0.042, 12, k=2),
        # Bottom spacer peg bar keeping noodles projecting cleanly off the back panel
        post("wood", (-0.98, -0.28, 0.14), (0.98, -0.28, 0.14), 0.026, 0.026, 10, k=2),
    ]
    # 8 chunky 3D cylindrical draped golden noodle skeins hanging forward at z=0.20..0.24m!
    for i in range(8):
        nx = -0.78 + i * (1.56 / 7.0)
        # Double rounded noodle strands looped over the top bamboo bar
        out.append(post("gold", (nx - 0.026, -0.32, 0.22), (nx - 0.026, 0.37, 0.23), 0.036, 0.036, 10, k=2))
        out.append(post("gold", (nx + 0.026, -0.32, 0.22), (nx + 0.026, 0.37, 0.23), 0.036, 0.036, 10, k=2))
        out.append(S.blob("gold", (nx, -0.32, 0.21), (0.062, 0.055, 0.048), 10, 8, mix=0.04))
        out.append(S.blob("woodPale", (nx, 0.37, 0.23), (0.060, 0.046, 0.050), 10, 8, mix=0.04))
        # Crisp crimson paper belly-band tie wrapping each bundle!
        out += B2.wbox("red", 0.135, 0.08, 0.095, nx, -0.04, 0.22, 0.04)
    # Two clear oversized bamboo strainer scoops flanking LEFT & RIGHT (ZERO overlap over noodles!)
    for sx, ang in ((-1.18, -14), (1.18, 14)):
        scoop = [
            *B2.wbox("wood", 0.06, 0.72, 0.042, 0, -0.08, 0.02, 0.06),
            S.ring2("woodPale", (0, 0.28), 0.18, 0.032, 0.078, n=18),
            S.dot("wood", (0, 0.28), 0.16, 0.040, 16, 0.12),
            S.line("woodDark", [(-0.13, 0.28), (0.13, 0.28)], 0.015, 0.068),
            S.line("woodDark", [(0, 0.15), (0, 0.41)], 0.015, 0.068),
        ]
        out += move(scoop, turn(math.radians(ang)), (sx, -0.02, 0.12))
    return out


def hero_lantern_wall_arch_13(s):
    """1-3 HERO (ZERO ceiling wires!): curved row of BIG warm round paper lanterns mounted on
    short brackets along the upper back/side walls — unmistakably festive without blocking the island!
    """
    out = []
    # Back wall grand arc of 7 big lanterns tucked right along z=0.46 (high, clear of window/door/chefs!)
    for i, xl in enumerate((1.15, 2.55, 5.75, 7.65, 9.55, 11.45, 12.45)):
        sl = "red" if i % 2 == 0 else "gold"
        px, py = s.xy(xl, 0.42)
        out += move([
            S.lathe(sl, [(0.06, 0.22), (0.14, 0.18), (0.17, 0.10), (0.13, 0.02), (0.06, 0.0)], 18, (0, 0, 1.48)),
            S.lathe("bulb", [(0.172, 0.12), (0.172, 0.08)], 18, (0, 0, 1.48), mix=0.0),
            S.lathe("gold", [(0, 0.24), (0.07, 0.24), (0.07, 0.20)], 14, (0, 0, 1.48)),
            S.lathe("gold", [(0.07, 0.02), (0.06, -0.015), (0, -0.02)], 14, (0, 0, 1.48)),
            post("woodDark", (0.0, 0.0, 1.70), (0.0, 0.28, 1.78), 0.014, 0.014, 8, k=2),  # short wall bracket!
        ], np.eye(3), (px, py, 0.0))
    # Side-wall lanterns framing the room edges symmetrically
    for xl, zl, dx, sl in ((0.42, 2.2, -0.28, "gold"), (0.42, 5.2, -0.28, "red"), (12.58, 2.2, 0.28, "red"), (12.58, 4.4, 0.28, "gold")):
        px, py = s.xy(xl, zl)
        out += move([
            S.lathe(sl, [(0.055, 0.20), (0.13, 0.16), (0.155, 0.09), (0.12, 0.02), (0.055, 0.0)], 16, (0, 0, 1.48)),
            S.lathe("bulb", [(0.157, 0.11), (0.157, 0.075)], 16, (0, 0, 1.48), mix=0.0),
            S.lathe("gold", [(0, 0.22), (0.065, 0.22), (0.065, 0.18)], 12, (0, 0, 1.48)),
            post("woodDark", (0.0, 0.0, 1.68), (dx, 0.0, 1.76), 0.014, 0.014, 8, k=2),
        ], np.eye(3), (px, py, 0.0))
    return out


def hero_majolica_tile_wall_14(w=4.85, h=1.36):
    """1-4 Dining HERO: HUGE colorful Taiwanese vintage Majolica flower-tile feature wall!"""
    out = [
        *B2.wbox_b("woodDark", w + 0.12, h + 0.12, 0.024, 0, 0.0, 0.0, 0.08),
        *B2.wbox_b("trim", w, h, 0.028, 0, 0.0, 0.010, 0.06),
    ]
    nx, ny = 12, 4
    tw, th = (w - 0.14) / nx, (h - 0.14) / ny
    cols = ("wain", "gold", "red", "water", "petalA", "petalC")
    for j in range(ny):
        for i in range(nx):
            mx = -w / 2 + 0.07 + (i + 0.5) * tw
            my = -h / 2 + 0.07 + (j + 0.5) * th
            bg = "trim" if (i + j) % 2 == 0 else "paveB"
            fg = cols[(i * 2 + j * 3) % len(cols)]
            fg2 = cols[(i + j + 2) % len(cols)]
            out += B2.wbox(bg, tw - 0.014, th - 0.014, 0.010, mx, my, 0.032, 0.05)
            # Crisp 4-petal Majolica rosette medallion!
            r = min(tw, th) * 0.28
            for ox, oy in ((-r * 0.55, 0), (r * 0.55, 0), (0, -r * 0.55), (0, r * 0.55)):
                out.append(S.dot(fg, (mx + ox, my + oy), r * 0.52, 0.044, 8, 0.02))
            out.append(S.dot(fg2, (mx, my), r * 0.36, 0.048, 8, 0.0))
    return out


def alley_pipes_and_aprons_14():
    """1-4 Kitchen HERO: exposed galvanized back-alley water pipes + clothesline with hanging aprons!"""
    out = [
        # Horizontal & vertical water pipes + elbow brackets
        post("metal", (-2.1, 0.38, 0.06), (2.1, 0.38, 0.06), 0.030, 0.030, 10, k=2),
        post("metal", (-2.1, 0.54, 0.06), (1.8, 0.54, 0.06), 0.022, 0.022, 10, k=2),
        post("metalDark", (-1.45, -0.58, 0.06), (-1.45, 0.58, 0.06), 0.030, 0.030, 10, k=2),
        post("metalDark", (1.25, -0.58, 0.06), (1.25, 0.54, 0.06), 0.028, 0.028, 10, k=2),
        *B2.wbox("red", 0.09, 0.09, 0.06, -1.45, 0.38, 0.10, 0.04),  # red valve wheel!
        *B2.wbox("gold", 0.09, 0.09, 0.06, 1.25, 0.38, 0.10, 0.04),  # brass shutoff valve!
    ]
    # Hanging colorful work aprons along pipe rail (clearly cloth aprons, NOT food!)
    for ax, sl in ((-0.78, "wain"), (-0.18, "red"), (0.48, "gold")):
        out += B2.wbox("trim", 0.24, 0.04, 0.02, ax, 0.24, 0.09, 0.04)  # strap
        out += B2.wbox(sl, 0.34, 0.42, 0.024, ax, -0.02, 0.09, 0.06)   # apron body
        out += B2.wbox("trim", 0.18, 0.13, 0.030, ax, -0.05, 0.095, 0.04)  # front pocket
    return out


def hero_banquet_round_emblem_16(r=0.88):
    """1-6 HERO: EXACT traditional Chinese '囍' gleaming gold-on-crimson festive medallion!"""
    return V2.hero_true_double_xi(r)


# ------------------------------------------------------------------ 出餐窗口（問題 87）
# 客人站在店外：那段牆只留 SILL 高當窗台，櫃檯擺在上面；樑架到 BEAM 高、雨棚朝街上伸，
# 鏡頭到客人頭和上半身（0.3 公尺以上）的視線才不會被擋住
BEAM = 2.24
SILL = 0.26


def beam(s, *cells, h=BEAM, slot="woodDark"):
    for a, b in zip(cells, cells[1:]):
        s.solid.append(post(slot, (*s.xy(*a), h), (*s.xy(*b), h), 0.035, 0.035, 8, k=2))


def street_side(line):
    """the same stretch seen from the street: d > 0 is out of the shop"""
    out = -line.n * TH
    return Line(line.b + out, line.a + out)


def canopy(s, line, slots=("wain", "trim", "wainB", "trim"), depth=0.52, fall=0.22):
    o = street_side(line)
    s.solid += hang(o, S.awning(o.L, depth, fall, None, slots), o.L / 2, BEAM)


# ------------------------------------------------------------------ 1-1 第一碗湯 (10x6 街角湯攤)
def shop_1_1_redesign():
    pts = [(0, 0, 0), (7.0, 0, 0), (7.0, 2.0, 0), (10.03, 2.0, 0), (10.03, 6.03, 0), (0, 6.03, 0)]
    s = Shop("1-1", ALLEY, M11, pts, lambda x, z: np.full(np.shape(z), HIGH), None, dict(plates=[], wash=None, washed=None), PAL_11)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    g = lambda i: s.seg[(i, "line")]
    wall_m = dict(low=("brick", 0.62), rail="wood", base="trim")

    # Back wall r0 (0..7): brick + HERO steaming soup pot sign!
    p_b = g(0)
    h_bw = Hole(s.u(p_b, 1.35, 0), 1.05, 0.68, 1.56, 0.12, (2, 1), "trim")
    s.wall(p_b, holes=[h_bw], **wall_m)
    s.solid += hang(p_b, hero_steaming_soup_pot_sign(), s.u(p_b, 4.35, 0), 1.24, d=0.028)
    s.solid += hang(p_b, S.menu_strips(4, 1, 0.42), s.u(p_b, 6.35, 0), 1.22, d=0.022)
    s.solid += hang(p_b, S.calendar(0.22, 0.30), s.u(p_b, 0.50, 0), 1.22, d=0.022)

    # Right recessed corner wall r0..r2 at x=7 + top wall at z=2 (7..10): deep forest green canvas canopy!
    p_rc = g(1)
    s.wall(p_rc, **wall_m)
    s.solid += hang(p_rc, S.shelf(0.68, [(-0.20, S.jar(0.04, 0.08, fill="gold")), (0.04, S.jar(0.04, 0.09, fill="red")), (0.24, S.bowls(4, 0.05, "trim"))]), s.u(p_rc, 7.0, 1.0), 0.94)
    # 街角出餐窗口：凹口和右邊兩段只留窗台高，上面是樑和朝街上伸的條紋雨棚
    window_m = dict(base=False, outer="brick", tall=SILL, coping="cap")
    p_t2, p_r = g(2), g(3)
    for p in (p_t2, p_r):
        s.wall(p, None, **window_m)
        canopy(s, p)
    o = street_side(p_r)
    s.solid += hang(o, S.noren(1.48, 0.28, 3, "wain"), o.L / 2, BEAM - 0.04)
    s.put(S.pillar(HIGH + 0.06, 0.16, "wood", foot=False), 7.0, 2.0)
    s.put(S.pillar(BEAM, 0.07, "wood", foot=False), 10.9, 2.0)
    beam(s, (7.0, 2.0), (10.03, 2.0), (10.9, 2.0))
    beam(s, (10.03, 2.0), (10.03, 6.03))

    # Front low wall r5 (with entrance mat at E(7,5))
    p_f = g(4)
    s.wall(p_f, None, base=False, outer="brick", tall=LOW, coping="cap")
    ex, ey = s.xy(7.5, 5.5)
    s.solid += B2.wbox_b("wain", 0.90, 0.54, 0.018, ex, ey, 0.009, 0.04)

    # Left wall (x=0): arched serving window + wall fan + spice rack
    p_l = g(5)
    h_lw = Hole(s.u(p_l, 0, 2.2), 1.12, 0.64, 1.56, 0.22, (2, 1), "trim")
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, S.wall_fan(0.17), s.u(p_l, 0, 4.35), 1.24, d=0.022)
    s.solid += hang(p_l, S.rail(0.68, [(-0.22, S.tool("ladle")), (0.04, S.tool("turner", 0.22)), (0.24, S.tool("whisk", 0.22))]), s.u(p_l, 0, 1.05), 1.12, d=0.022)
    s.band([p_b, p_rc, p_l], 1.88, "woodDark")
    ends(s, ((-0.08, 6.08), (10.08, 6.08)))

    # Hanging industrial forest-green enamel shade bulbs
    for lx, lz in ((2.6, 0.6), (5.5, 0.6), (8.6, 2.7)):
        s.put(enamel_shade_pendant(1.44, 0.16, "wain"), lx, lz, 0.0)

    # Connected counters (EMPTY tops!): 1C=2S(1..6,0), S(0,1),=(0,2),S(0,3),B(0,4), center C(3,2), T=C=(1..4,5), LP(7..8,2), PP(9,3..4)
    B2.curved_counter_with_rim(s, [(1, 0, 0.08), (6, 0, 0.08), (6, 1, 0.08), (1, 1, 0.08)], body="cab", top="top", rim="woodDark")
    B2.mount_doors(s, [(x + 0.5, 1 - 0.034 / T, 0, "drawers" if x % 2 else "double", 0.56) for x in range(1, 6)], panel="cabDoor", frame="cab", accent="wood", metal="knob")
    B2.curved_counter_with_rim(s, [(0, 1, 0.08), (1, 1, 0.08), (1, 5, 0.08), (0, 5, 0.08)], body="cab", top="top", rim="woodDark")
    B2.mount_doors(s, [(1 - 0.034 / T, z + 0.5, 90, "single" if z % 2 else "drawers", 0.54) for z in range(1, 5)], panel="cabDoor", frame="cab", accent="wood", metal="knob")
    B2.curved_counter_with_rim(s, [(3, 2, 0.10), (4, 2, 0.10), (4, 3, 0.10), (3, 3, 0.10)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(2, 5, 0.08), (5, 5, 0.08), (5, 6, 0.08), (2, 6, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(7, 2, 0.08), (9, 2, 0.08), (9, 3, 0.08), (7, 3, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(9, 3, 0.08), (10.02, 3, 0), (10.02, 5, 0), (9, 5, 0.08)], body="cab", top="top", rim="woodDark")

    # Taiwanese small-shop props tucked in # corners (zero walkway block!)
    s.put(S.steamers(4, 0.16), 0.46, 0.46, 0.0)
    s.put(S.stool_stack(4, "red", 0.24), 6.52, 0.48, 0.0, 14)
    s.put(S.gas_bottle("wain", 0.54, 0.11), 0.46, 5.52, 0.0)
    s.put(R.plastic_baskets("water", "red"), 5.48, 5.52, 0.0, -10)
    s.put([*B2.wbox_b("wain", 0.48, 0.36, 0.40, 0, 0, 0.20, 0.06), *move(R.chopstick_caddy(), np.eye(3), (0, 0, 0.40))], 9.52, 5.48, 0.0)

    R.draw_brick_floor(s, 0, 0, 7, 6, "pave", "paveB", "paveDeep", seed=11)
    R.draw_brick_floor(s, 7, 2, 10, 6, "pave", "paveB", "paveDeep", seed=12)
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 0), (7, 0), (7, 2), (10, 2), (10, 6), (0, 6))]), -0.0075))

    # Exterior street corner around stall
    z = -0.009
    s.out.append(ground(s, "road", [(-6, -4), (16, -4), (16, 11), (-6, 11)], z - 0.004, mix=0.06))
    s.out += slabs(s, [(-2.5, 6.9), (12.8, 6.9)], 0.9, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=111)
    s.out += slabs(s, [(11.2, 6.9), (11.2, 0.8)], 0.9, z + 0.002, 0.60, slots=("paveB", "trimDeep"), seed=112)
    s.put(S.shed(2.6, 1.5, 1.12, "brick", "wain", seed=3), -2.8, 2.8, z, 90, "out")
    s.put(S.shed(2.6, 1.5, 1.06, "trimDeep", "gold", seed=4), 8.6, -1.6, z, 0, "out")
    s.put(S.moped("red"), 8.6, 0.8, z, -12, "out")
    s.put(S.street_lamp(1.52), 10.6, 6.3, z, 0, "out")
    s.put(S.pot_row(1.3, 1), 2.5, 6.65, z, 0, "out")
    s.put(S.easel_2(0.44, 0.28, "bowl"), 6.2, 6.55, z, -12, "out")
    s.floor = []
    return s


# ------------------------------------------------------------------ 1-2 麵攤開張 (11x7 磚紅與奶茶色)
def shop_1_2_redesign():
    pts = [(0, 0, 0), (11.03, 0, 0), (11.03, 3.9, 0), (11.03, 7.03, 0), (2.0, 7.03, 0), (2.0, 4.0, 0), (0, 4.0, 0), (0, 2.5, 0)]
    s = Shop("1-2", ALLEY, M12, pts, lambda x, z: np.full(np.shape(z), HIGH), None, dict(plates=[], wash=None, washed=None), PAL_12)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    g = lambda i: s.seg[(i, "line")]
    wall_m = dict(low=("board", 0.58), rail="wood", base="trim")

    # Back wall r0: Style A UNIQUE sliding louver windows + 3D projecting hung noodle rack & bamboo scoops!
    p_b = g(0)
    h_w1 = Hole(s.u(p_b, 1.5, 0), 1.12, 0.68, 1.50, 0.0, glass=True)
    h_w2 = Hole(s.u(p_b, 9.4, 0), 1.12, 0.68, 1.50, 0.0, glass=True)
    s.wall(p_b, holes=[h_w1, h_w2], **wall_m)
    s.solid += hang(p_b, V2.win_sliding_louver(1.08, 0.80, "wood", "woodPale"), h_w1.u, 1.09, 0.02)
    s.solid += hang(p_b, V2.win_sliding_louver(1.08, 0.80, "wood", "woodPale"), h_w2.u, 1.09, 0.02)
    s.solid += hang(p_b, hero_noodles_and_bamboo_scoops(2.76, 1.16), s.u(p_b, 5.55, 0), 1.24, d=0.028)
    s.solid += hang(p_b, S.menu_strips(4, 2, 0.42), s.u(p_b, 3.15, 0), 1.22, d=0.022)
    s.solid += hang(p_b, S.rail(0.76, [(-0.26, S.tool("ladle")), (0.0, S.tool("turner", 0.24)), (0.26, S.tool("whisk", 0.22))]), s.u(p_b, 7.85, 0), 1.16, d=0.022)

    p_r = g(1)
    s.wall(p_r, **wall_m)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 11.03, 2.2), 1.24, d=0.022)
    # 右邊出餐窗口：前半段只留窗台高
    p_w = g(2)
    s.wall(p_w, None, base=False, outer="wain", tall=SILL, coping="cap")
    canopy(s, p_w)
    s.put(S.pillar(HIGH + 0.06, 0.16, "wood", foot=False), 11.08, 3.9)
    s.put(S.pillar(BEAM, 0.07, "wood", foot=False), 11.95, 7.08)
    beam(s, (11.03, 3.9), (11.03, 7.03), (11.95, 7.08))

    p_f = g(3)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="cap")
    ex, ey = s.xy(5.5, 6.5)
    s.solid += B2.wbox_b("wain", 0.90, 0.52, 0.018, ex, ey, 0.009, 0.04)

    # 左下缺角朝鏡頭的三段是半高牆（問題 77），直接做在模型裡、不在載入時壓低；每個轉角收一根短柱（問題 100）
    low_m = dict(low=("board", 0.54), rail="wood", base="trim", outer="wain", coping="cap")
    TW.low_wall(s, 2.0, 7.03, 2.0, 4.0, **low_m)
    TW.low_wall(s, 2.0, 4.0, 0.0, 4.0, **low_m)
    TW.low_wall(s, 0.0, 4.0, 0.0, 2.5, **low_m)
    for nx, nz in ((1.893, 7.10), (1.893, 4.107), (-0.107, 4.107)):
        TW.newel(s, nx, nz, "cap", "wood")
    # 左牆後段是高牆，窗子整扇在高牆上（問題 97）。左牆是斜著看的，洞口外再疊一扇百葉窗會看起來錯開，只用洞口自己的窗框
    p_l = g(7)
    h_lw = Hole(s.u(p_l, 0, 1.38), 1.14, 0.66, 1.48, 0.0, glass=True)
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_r, V2.jar_bottle_shelf_rich(0.96), s.u(p_r, 11.03, 1.2), 1.10, d=0.020)
    V2.bunting_garland_wall(s, 0.6, 0.20, 3.8, 0.20, h=1.74, cols=("red", "gold", "trim", "wain"))
    V2.bunting_garland_wall(s, 7.3, 0.20, 10.6, 0.20, h=1.74, cols=("wain", "trim", "gold", "red"))
    s.band([p_b, p_r, p_l], 1.88, "woodDark")
    ends(s, ((-0.08, 2.42),))

    # Keep wall-bracket bamboo lamps flanking the 3D noodle rack (NEVER blocking center noodles!)
    for lx, lz in ((2.6, 0.42), (8.5, 0.42)):
        s.put([
            S.lathe("woodPale", [(0.03, 0.16), (0.12, 0.09), (0.17, 0.0), (0.155, -0.01)], 14, (0, 0, 1.50), mix=0.08),
            S.lathe("woodDark", [(0.172, 0.015), (0.172, -0.008)], 14, (0, 0, 1.50)),
            S.lathe("bulb", [(0, -0.02), (0.055, 0.01), (0.045, 0.055)], 10, (0, 0, 1.50), mix=0.0),
            post("woodDark", (0.0, 0.0, 1.66), (0.0, 0.28, 1.74), 0.012, 0.012, 6, k=2),
        ], lx, lz, 0.0)

    # Counters: 1C2S=CB=D(1..10,0), S=(0,1..2), C(10,1), L(4,3) — R(3,3) OPEN!, =(8,3), PP(10,4..5), EPP(6..7,6)
    B2.curved_counter_with_rim(s, [(1, 0, 0.08), (10, 0, 0.08), (10, 1, 0.08), (1, 1, 0.08)], body="cab", top="top", rim="woodDark")
    B2.mount_doors(s, [(x + 0.5, 1 - 0.034 / T, 0, "drawers" if x % 2 else "double", 0.56) for x in range(1, 10)], panel="cabDoor", frame="cab", accent="wood", metal="knob")
    B2.curved_counter_with_rim(s, [(0, 1, 0.08), (1, 1, 0.08), (1, 3, 0.08), (0, 3, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(10, 1, 0.08), (11.02, 1, 0), (11.02, 2, 0), (10, 2, 0.08)], body="cab", top="top", rim="woodDark")
    # Missing counter fix: L(4,3) under drink machine! Keep R(3,3) clear on floor!
    B2.curved_counter_with_rim(s, [(4, 3, 0.08), (5, 3, 0.08), (5, 4, 0.08), (4, 4, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(8, 3, 0.08), (9, 3, 0.08), (9, 4, 0.08), (8, 4, 0.08)], body="cab", top="top", rim="woodDark")
    # Missing pickup counters: PP(10,4..5)!
    B2.curved_counter_with_rim(s, [(10, 4, 0.08), (11.02, 4, 0), (11.02, 6, 0), (10, 6, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(6, 6, 0.08), (8, 6, 0.08), (8, 7.02, 0), (6, 7.02, 0)], body="cab", top="top", rim="woodDark")
    # U supply platforms U(2,4), U(2,5)
    for uz in (4, 5):
        s.step([(2.0, uz, 0), (3.0, uz, 0), (3.0, uz + 1, 0), (2.0, uz + 1, 0)], 0.06, "woodDark", "wood", 0.08)

    # Shop-authentic noodle-stall props (swapped repeated calendar & red stools!)
    s.put(S.steamers(4, 0.16), 0.48, 0.48, 0.0)
    s.put(V2.wooden_rice_barrel(), 10.48, 0.48, 0.0)
    s.put(V2.flour_sacks_pair(), 10.46, 6.46, 0.0, -18)
    s.put(V2.wine_jar_urn("red"), 2.48, 6.48, 0.0)
    s.put([*B2.wbox_b("wain", 0.48, 0.36, 0.40, 0, 0, 0.20, 0.06), *move(R.chopstick_caddy(), np.eye(3), (0, 0, 0.40))], 9.48, 3.50, 0.0)

    V2.floor_brick_clean(s, 0, 0, 11, 4, "pave", "paveB", "paveDeep", seed=121)
    V2.floor_brick_clean(s, 2, 4, 11, 7, "pave", "paveB", "paveDeep", seed=122)
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 0), (11, 0), (11, 7), (2, 7), (2, 4), (0, 4))]), -0.0075))

    z = -0.009
    V2.rich_street_block_v2(s, 11, 7, z=z, sides=("L", "R", "B", "F"))
    for k, zz in enumerate((6.62, 5.37)):  # 缺角外面鋪成停機車的小空地
        s.out += slabs(s, [(-0.09, zz), (1.88, zz)], 0.93, z + 0.002, 0.50, slots=("paveB", "trimDeep"), seed=126 + k)
    s.put(S.moped("gold"), 0.85, 5.5, z, 18, "out")
    s.put(S.drink_crates(2, ("red", "gold")), 1.25, 6.45, z, -8, "out")
    s.put(S.street_lamp(1.52), 11.7, 7.2, z, 0, "out")
    s.put(S.pot_row(1.4, 2), 10.9, 7.55, z, 0, "out")  # 不擋站在 (9,7) 的客人
    s.floor = []
    return s


# ------------------------------------------------------------------ 1-3 坐滿了 (13x8 橄欖綠與木色)
def shop_1_3_redesign():
    pts = [(0, 0, 0), (13.03, 0, 0), (13.03, 6.0, 0), (10.0, 6.0, 0), (10.0, 8.03, 0), (0, 8.03, 0)]
    s = Shop("1-3", ALLEY, M13, pts, lambda x, z: np.full(np.shape(z), HIGH), None, dict(plates=[], wash=None, washed=None), PAL_13)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    g = lambda i: s.seg[(i, "line")]
    wall_m = dict(low=("board", 0.62), rail="woodDark", base="woodDark")

    # Style B UNIQUE rectangular café grid casement windows!
    p_b = g(0)
    h_ent = Hole(s.u(p_b, 4.5, 0), 0.96, -0.012, 1.44, 0.24, glass=False)
    h_bw = Hole(s.u(p_b, 6.8, 0), 1.38, 0.56, 1.56, 0.0, glass=True)
    TW.wall_with_openings(s, p_b, [h_ent], [h_bw], **wall_m)
    s.solid += hang(p_b, V2.win_rect_cafe_grid(1.34, 0.98, "woodDark"), h_bw.u, 1.06, 0.02)
    s.solid += hang(p_b, S.gateway(h_ent, "woodDark"), h_ent.u)
    s.solid += hang(p_b, S.noren(0.88, 0.24, 3, "wain"), h_ent.u, 1.38, 0.02)
    s.solid += hang(p_b, S.menu_strips(5, 3, 0.44), s.u(p_b, 8.6, 0), 1.24, d=0.022)
    s.solid += hang(p_b, S.clock(0.16), s.u(p_b, 10.6, 0), 1.42, d=0.022)
    s.solid += hang(p_b, S.picture(0.38, 0.28, 0), s.u(p_b, 10.6, 0), 1.02, d=0.022)
    s.solid += hang(p_b, S.picture(0.34, 0.26, 3), s.u(p_b, 3.25, 0), 1.22, d=0.022)

    p_r = g(1)
    h_rw = Hole(s.u(p_r, 13.03, 2.8), 1.24, 0.56, 1.56, 0.0, glass=True)
    s.wall(p_r, holes=[h_rw], **wall_m)
    s.solid += hang(p_r, V2.win_rect_cafe_grid(1.20, 0.98, "woodDark"), h_rw.u, 1.06, 0.02)
    s.solid += hang(p_r, S.picture(0.34, 0.26, 1), s.u(p_r, 13.03, 1.2), 1.28, d=0.022)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 13.03, 5.15), 1.24, d=0.022)

    p_step_t = g(2)
    s.wall(p_step_t, None, base=False, outer="wain", tall=LOW, coping="woodDark")
    p_step_r = g(3)
    s.wall(p_step_r, None, base=False, outer="wain", tall=LOW, coping="woodDark")
    p_f = g(4)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="woodDark")

    p_l = g(5)
    h_lw = Hole(s.u(p_l, 0, 3.8), 1.28, 0.56, 1.56, 0.0, glass=True)
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, V2.win_rect_cafe_grid(1.24, 0.98, "woodDark"), h_lw.u, 1.06, 0.02)
    s.solid += hang(p_l, S.shelf(0.92, [(-0.30, S.jar(0.04, 0.09, fill="red")), (0.0, S.jar(0.04, 0.10, fill="gold")), (0.30, S.bowls(4, 0.05, "trim"))]), s.u(p_l, 0, 1.7), 1.18)
    s.solid += hang(p_l, S.menu_strips(4, 6, 0.42), s.u(p_l, 0, 5.8), 1.24, d=0.022)
    s.band([p_b, p_r, p_l], 1.88, "woodDark")
    ends(s, ((-0.08, 8.08), (13.10, 6.02)))  # 右邊高牆停在缺角，柱子要立在那裡；矮牆轉角只收短柱
    for nx, nz in ((10.107, 8.10), (10.107, 6.107)):
        TW.newel(s, nx, nz, "woodDark", "woodDark", h=0.44)
    # 缺角外面原本是一塊沒鋪的灰地：鋪成停腳踏車的門口小空地
    s.out += slabs(s, [(10.24, 7.62), (13.09, 7.62)], 1.05, -0.007, 0.54, slots=("paveB", "trimDeep"), seed=136)

    # HERO: BIG lantern arch mounted on wall brackets (ZERO ceiling wires blocking central island!)
    s.solid += hero_lantern_wall_arch_13(s)

    # Counters: C(1,0) — R(2,0) OPEN!, L(9,0), D(11,0), W(12,1), B(0,2), =(3,7), T(0,6) OPEN!, central island U-bars!
    B2.curved_counter_with_rim(s, [(1, 0, 0.08), (2, 0, 0.08), (2, 1, 0.08), (1, 1, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(9, 0, 0.08), (10, 0, 0.08), (10, 1, 0.08), (9, 1, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(11, 0, 0.08), (12, 0, 0.08), (12, 1, 0.08), (11, 1, 0.08)], body="cab", top="top", rim="woodDark")
    # Missing counter fixes: top-right sink W(12,1), left bowl rack B(0,2), bottom pass =(3,7)!
    B2.curved_counter_with_rim(s, [(12, 1, 0.08), (13.02, 1, 0), (13.02, 2, 0), (12, 2, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(0, 2, 0.08), (1, 2, 0.08), (1, 3, 0.08), (0, 3, 0.08)], body="cab", top="top", rim="woodDark")
    B2.curved_counter_with_rim(s, [(3, 7, 0.08), (4, 7, 0.08), (4, 8.02, 0), (3, 8.02, 0)], body="cab", top="top", rim="woodDark")
    for x in (5, 7):  # 問題 103：前牆多兩格空檯面
        B2.curved_counter_with_rim(s, [(x, 7, 0.08), (x + 1, 7, 0.08), (x + 1, 8.02, 0), (x, 8.02, 0)], body="cab", top="top", rim="woodDark")
    # Central island left bar: (4..6,3), (5..6,4), (4..6,5)
    B2.curved_counter_with_rim(s, [(4, 3, 0.08), (6, 3, 0.08), (6, 6, 0.08), (4, 6, 0.08), (4, 5, 0.08), (5, 5, 0.04), (5, 4, 0.04), (4, 4, 0.08)], body="cab", top="top", rim="woodDark")
    B2.mount_doors(s, [(4.5, 6 - 0.034 / T, 0, "drawers", 0.54), (5.5, 6 - 0.034 / T, 0, "double", 0.54)], panel="cabDoor", frame="cab", accent="wood", metal="knob")
    # Central island right bar: (7..9,3), (7..8,4), (7..9,5)
    B2.curved_counter_with_rim(s, [(7, 3, 0.08), (9, 3, 0.08), (9, 4, 0.08), (8, 4, 0.04), (8, 5, 0.04), (9, 5, 0.08), (9, 6, 0.08), (7, 6, 0.08)], body="cab", top="top", rim="woodDark")
    B2.mount_doors(s, [(7.5, 6 - 0.034 / T, 0, "double", 0.54), (8.5, 6 - 0.034 / T, 0, "drawers", 0.54)], panel="cabDoor", frame="cab", accent="wood", metal="knob")
    # Supply platforms U(12,4), U(1,7)
    s.step([(12, 4, 0), (13, 4, 0), (13, 5, 0), (12, 5, 0)], 0.06, "woodDark", "wood", 0.08)
    s.step([(1, 7, 0), (2, 7, 0), (2, 8, 0), (1, 8, 0)], 0.06, "woodDark", "wood", 0.08)

    # Swapped olive-dining-house props (NO red stool stack, NO calendar, NO newspaper rack!)
    s.put(V2.wine_jar_urn("gold"), 0.48, 0.48, 0.0)
    s.put(V2.vintage_radio_box(), 12.50, 0.48, 0.0, -18)
    s.put(V2.mop_bucket_prop("wain"), 0.48, 7.45, 0.0, 22)
    s.put(R.plastic_baskets("wain", "red"), 9.48, 7.45, 0.0, -16)
    s.put(V2.stainless_utility_cart(), 12.50, 5.48, 0.0, 90)
    s.put(S.umbrella_stand(), 3.48, 0.48, 0.0)

    V2.floor_wood_planks_clean(s, 0, 0, 13, 6, "pave", "paveB", plank_w=0.28, seed=131)
    V2.floor_wood_planks_clean(s, 0, 6, 10, 8, "pave", "paveB", plank_w=0.28, seed=132)
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 0), (13, 0), (13, 6), (10, 6), (10, 8), (0, 8))]), -0.0075))

    z = -0.009
    V2.rich_street_block(s, 13, 8, z=z, sides=("L", "R", "B", "F"))
    s.put(S.pot_row(1.6, 4), 11.4, 6.45, z, 0, "out")
    s.put(S.bicycle("gold"), 11.8, 7.25, z, 18, "out")
    s.put(S.street_lamp(1.52), 10.6, 8.3, z, 0, "out")
    s.floor = []
    return s


# ------------------------------------------------------------------ 1-4 後巷廚房 (23x8, ONE continuous unified model!)
def shop_1_4_unified():
    """Single continuous 23x8 shop model with ONE palette (PAL_14_UNIFIED) so kitchen & dining cameras
    see 100% identical hex-mosaic floor, brushed-steel tops, teal cabinets, and uninterrupted streetscape!
    """
    pts = [(0, 0, 0), (23.03, 0, 0), (23.03, 8.03, 0), (0, 8.03, 0)]
    s = Shop("1-4", ALLEY, M14, pts, lambda x, z: np.full(np.shape(z), HIGH), None, dict(plates=[], wash=None, washed=None), PAL_14_UNIFIED)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    g = lambda i: s.seg[(i, "line")]
    wall_m = dict(low=("tile", 0.62), rail="metalDark", base="iron")

    # Continuous back wall spanning x=0..23: kitchen iron grilles + pipes/aprons, dining Majolica tile mural + steel window + door!
    p_b = g(0)
    hw1 = Hole(s.u(p_b, 2.2, 0), 1.32, 0.68, 1.58, 0.06, (3, 2), "iron")
    hw2 = Hole(s.u(p_b, 5.4, 0), 1.32, 0.68, 1.58, 0.06, (3, 2), "iron")
    h_bw = Hole(s.u(p_b, 17.6, 0), 1.24, 0.60, 1.54, 0.0, glass=True)
    h_ent = Hole(s.u(p_b, 20.5, 0), 1.02, -0.012, 1.44, 0.16, glass=False)
    s.wall(p_b, holes=[hw1, hw2, h_bw, h_ent], **wall_m)
    s.solid += hang(p_b, S.grille(1.26, 0.84, "iron", 1), hw1.u, 1.13, 0.02)
    s.solid += hang(p_b, S.grille(1.26, 0.84, "iron", 1), hw2.u, 1.13, 0.02)
    s.solid += hang(p_b, alley_pipes_and_aprons_14(), s.u(p_b, 3.8, 0), 1.24, d=0.02)
    s.solid += hang(p_b, caged_iron_sconce(), s.u(p_b, 0.65, 0), 1.44, d=0.02)
    s.solid += hang(p_b, caged_iron_sconce(), s.u(p_b, 6.95, 0), 1.44, d=0.02)
    # Clean teal architectural pilaster marking back-wall seam at #(7,0) (NO dark grey block!)
    px_n, py_n = s.xy(7.50, 0.10)
    s.solid += B2.wbox_b("wain", 0.24, 0.16, 1.88, px_n, py_n, 0.94, 0.06)
    s.solid += hang(p_b, S.clock(0.16), s.u(p_b, 8.85, 0), 1.42, d=0.022)
    s.solid += hang(p_b, hero_majolica_tile_wall_14(4.85, 1.34), s.u(p_b, 12.6, 0), 1.22, d=0.024)
    s.solid += hang(p_b, V2.win_steel_panoramic_3(1.20, 0.90, "metalDark"), h_bw.u, 1.07, 0.02)
    s.solid += hang(p_b, S.gateway(h_ent, "wain"), h_ent.u)
    s.solid += hang(p_b, S.noren(0.94, 0.24, 3, "red"), h_ent.u, 1.38, 0.02)
    s.solid += hang(p_b, S.menu_strips(4, 4, 0.42), s.u(p_b, 21.8, 0), 1.24, d=0.022)
    s.solid += hang(p_b, V2.jar_bottle_shelf_rich(1.06), s.u(p_b, 16.0, 0), 1.12, d=0.020)
    s.solid += hang(p_b, V2.wall_chalkboard_icon(0.84, 0.56, "noodle"), s.u(p_b, 19.0, 0), 1.20, d=0.022)
    V2.bunting_garland_wall(s, 15.6, 0.22, 22.4, 0.22, h=1.74, cols=("wain", "gold", "red", "trim"))

    # Right dining wall
    p_r = g(1)
    h_rw = Hole(s.u(p_r, 23.03, 3.8), 1.38, 0.60, 1.54, 0.0, glass=True)
    s.wall(p_r, holes=[h_rw], **wall_m)
    s.solid += hang(p_r, V2.win_steel_panoramic_3(1.34, 0.90, "metalDark"), h_rw.u, 1.07, 0.02)
    s.solid += hang(p_r, V2.jar_bottle_shelf_rich(0.96), s.u(p_r, 23.03, 1.65), 1.12, d=0.020)
    s.solid += hang(p_r, V2.vintage_wall_sconce_goose("gold"), s.u(p_r, 23.03, 2.75), 1.38, d=0.020)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 23.03, 5.8), 1.24, d=0.022)

    # Continuous front low wall (x=0..23)
    p_f = g(2)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="cap")

    # Left kitchen wall
    p_l = g(3)
    h_lw = Hole(s.u(p_l, 0, 3.8), 1.38, 0.70, 1.56, 0.06, (3, 2), "iron")
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, S.grille(1.32, 0.80, "iron", 0), h_lw.u, 1.13, 0.02)
    s.solid += hang(p_l, R.stainless_exhaust_hood(1.65, 0.28, 0.30), s.u(p_l, 0, 4.9), 1.34)
    s.solid += hang(p_l, S.wall_fan(0.17), s.u(p_l, 0, 1.85), 1.26, d=0.022)
    s.band([p_b, p_r, p_l], 1.88, "cap")
    ends(s, ((-0.08, 8.08), (23.08, 8.08)))

    for xl in (9.0, 16.2, 22.0):
        s.put(enamel_shade_pendant(1.44, 0.16, "wain"), xl, 0.55, 0.0)

    # ONE unified set of counters across whole 23x8 shop!
    # Kitchen r0: 1C2S5C(1..7,0)
    B2.curved_counter_with_rim(s, [(1, 0, 0.06), (7, 0, 0.06), (7, 1, 0.06), (1, 1, 0.06)], body="cab", top="top", rim="metalDark")
    B2.mount_doors(s, [(x + 0.5, 1 - 0.034 / T, 0, "drawers" if x % 2 else "double", 0.56) for x in range(1, 7)], panel="cabDoor", frame="cab", accent="metal", metal="knob")
    # Kitchen left: 3S(0,1..2), S4SB(0,3..6)
    B2.curved_counter_with_rim(s, [(0, 1, 0.06), (1, 1, 0.06), (1, 3, 0.06), (0, 3, 0.06)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(0, 3, 0.06), (1, 3, 0.06), (1, 7, 0.06), (0, 7, 0.06)], body="cab", top="top", rim="metalDark")
    # Kitchen bottom: D=(1..3,7) — T(3,7) OPEN!, SWC(4..7,7), normal teal side-cabinet filling #(7..9,7) seam instead of dark grey cube!
    B2.curved_counter_with_rim(s, [(1, 7, 0.06), (3, 7, 0.06), (3, 8.02, 0), (1, 8.02, 0)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(4, 7, 0.06), (9, 7, 0.06), (9, 8.02, 0), (4, 8.02, 0)], body="cab", top="top", rim="metalDark")
    B2.mount_doors(s, [(x + 0.5, 7 + 0.034 / T, 180, "double" if x % 2 else "drawers", 0.54) for x in (7, 8)], panel="cabDoor", frame="cab", accent="metal", metal="knob")
    # Seam pass counters: =(7,1..3) and =(7,5) — doorways (7,4) & (7,6) open!
    B2.curved_counter_with_rim(s, [(7, 1, 0.06), (8, 1, 0.06), (8, 4, 0.06), (7, 4, 0.06)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(7, 5, 0.06), (8, 5, 0.06), (8, 6, 0.06), (7, 6, 0.06)], body="cab", top="top", rim="metalDark")
    # Kitchen islands: SC(3..4,2) & CS(3..4,5)
    for zz in (2, 5):
        B2.curved_counter_with_rim(s, [(3, zz, 0.08), (5, zz, 0.08), (5, zz + 1, 0.08), (3, zz + 1, 0.08)], body="cab", top="top", rim="metalDark")
        B2.mount_doors(s, [(3.5, zz + 1 - 0.034 / T, 0, "drawers", 0.54), (4.5, zz + 1 - 0.034 / T, 0, "double", 0.54)], panel="cabDoor", frame="cab", accent="metal", metal="knob")
    # Dining counters: C(10,0) — R(9,0) OPEN!, L(14,0)
    B2.curved_counter_with_rim(s, [(10, 0, 0.06), (11, 0, 0.06), (11, 1, 0.06), (10, 1, 0.06)], body="cab", top="top", rim="metalDark")
    B2.curved_counter_with_rim(s, [(14, 0, 0.06), (15, 0, 0.06), (15, 1, 0.06), (14, 1, 0.06)], body="cab", top="top", rim="metalDark")
    # Supply platforms U(9,7) & U(16,7)
    for ux in (9, 16):
        s.step([(ux, 7, 0), (ux + 1, 7, 0), (ux + 1, 8, 0), (ux, 8, 0)], 0.06, "woodDark", "wood", 0.08)

    # Kitchen & dining props
    s.put(S.gas_bottle("iron", 0.56, 0.115), 0.46, 0.46, 0.0)
    s.put(V2.mop_bucket_prop("water"), 0.48, 7.46, 0.0, 26)
    s.put(V2.stainless_utility_cart(), 8.48, 0.48, 0.0, 0)
    s.put(V2.milk_crate_stack("wain", "gold"), 22.48, 0.48, 0.0, -14)
    s.put(V2.vintage_radio_box(), 22.48, 7.45, 0.0, -24)
    s.put(R.plastic_baskets("water", "red"), 10.48, 7.48, 0.0, 10)
    s.put([*B2.wbox_b("wain", 0.50, 0.36, 0.40, 0, 0, 0.20, 0.06), *move(R.chopstick_caddy(), np.eye(3), (0, 0, 0.40))], 22.48, 6.45, 0.0)
    s.put(S.umbrella_stand(), 19.35, 0.48, 0.0)
    s.put(S.aircon(), -0.22, 2.2, 1.32, -90, "out")

    # ONE unified floor: cool slate kitchen + FRESH airy cream & celadon-teal blossom tiles (NO ugly brown hex!)
    V2.floor_soft_slabs_clean(s, 0, 0, 7.5, 8, "tile", "tileB", "grout", sz=0.58, seed=141)
    V2.floor_retro_cream_sage_tile(s, 7.5, 0, 23, 8, "pave", "paveB", "line", "paveDeep")
    s.solid.append(lid("grout", np.array([s.xy(*q) for q in ((0, 0), (23, 0), (23, 8), (0, 8))]), -0.0075))

    # WIDE seamless streetscape around all 4 sides (upgraded pitched-roof neighbors, ZERO copy-paste boxes!)
    z = -0.009
    V2.rich_street_block_v2(s, 23, 8, z=z, sides=("L", "R", "B", "F"), margin=14)
    s.put(S.moped("water"), -1.25, 6.2, z, 88, "out")
    s.put(S.pot_row(1.6, 5), 14.0, 8.65, z, 0, "out")
    s.put(S.street_lamp(1.52), 23.8, 8.4, z, 0, "out")
    s.floor = []
    return s


# ------------------------------------------------------------------ 1-6 巷口黃金夜 (16x15, NIGHTTIME banquet!)
def wall_bulb_garland(s, runs, h=1.80):
    """Festive warm golden bulbs tucked strictly along the upper WALL edges (ZERO ceiling wires blocking view!)."""
    for (x0, z0), (x1, z1), n in runs:
        p0, p1 = np.array([*s.xy(x0, z0), h]), np.array([*s.xy(x1, z1), h])
        pts = [p0 * (1 - t) + p1 * t for t in np.linspace(0, 1, n)]
        s.solid.append(rope("gold", np.array(pts), np.repeat(V(0, 0, 1)[None], len(pts), 0), 0.008, 6, False))
        for q in pts[1:-1]:
            s.solid.append(S.blob("bulb", (q[0], q[1], q[2] - 0.036), (0.044, 0.044, 0.048), 10, 8, mix=0.0))


def shop_1_6_a():
    pts = [(0, 6.97, 0), (16.03, 6.97, 0), (16.03, 15.03, 0), (2.0, 15.03, 0), (2.0, 13.0, 0), (0, 13.0, 0)]
    s = Zone("1-6_a", ALLEY, M16, (0, 7, 16, 8), pts, True, PAL_16_1F)
    s.name = "黃金夜一樓"
    g = s.g
    wall_m = dict(low=("board", 0.58), rail="gold", base="woodDark")

    p_b = g(0)
    h_dw = Hole(s.u(p_b, 2.0, 6.97), 2.0 * T - 0.14, 0.04, 1.24, 0.0, glass=False)
    h_st = Hole(s.u(p_b, 13.0, 6.97), 4.0 * T - 0.12, -0.012, 1.96, 0.12, glass=False)
    s.wall(p_b, holes=[h_dw, h_st], **wall_m)
    s.solid += hang(p_b, S.gateway(h_st, "gold"), h_st.u)
    R.dumbwaiter_new(s, 1.02, 2.98, 7.03, direction="up", full_height=True)
    # 1F EXACT '囍' festive emblem mounted cleanly above pass counter!
    s.solid += hang(p_b, hero_banquet_round_emblem_16(0.68), s.u(p_b, 6.8, 6.97), 1.46, d=0.024)
    s.solid += hang(p_b, S.menu_strips(4, 3, 0.42), s.u(p_b, 4.4, 6.97), 1.22, d=0.022)
    s.solid += hang(p_b, S.picture(0.36, 0.28, 3), s.u(p_b, 9.6, 6.97), 1.22, d=0.022)

    # Style C UNIQUE octagonal moon banquet windows!
    p_r = g(1)
    h_rw = Hole(s.u(p_r, 16.03, 11.4), 1.12, 0.56, 1.66, 0.36, glass=True)
    s.wall(p_r, holes=[h_rw], **wall_m)
    s.solid += hang(p_r, V2.win_octagonal_moon(0.56, "gold"), h_rw.u, 1.11, 0.022)
    s.solid += hang(p_r, S.wall_fan(0.17), s.u(p_r, 16.03, 13.8), 1.24, d=0.022)

    p_f = g(2)
    s.wall(p_f, None, base=False, outer="wain", tall=LOW, coping="gold")
    ex, ey = s.xy(10.5, 14.5)
    s.solid += B2.wbox_b("red", 0.96, 0.54, 0.018, ex, ey, 0.009, 0.04)

    # 左下缺角朝鏡頭的三段是半高牆（問題 77），直接做在模型裡；高牆收在木柱上，每個轉角收一根短柱（問題 100）
    low_m = dict(low=("board", 0.54), rail="gold", base="woodDark", outer="wain", coping="gold")
    TW.low_wall(s, 2.0, 15.03, 2.0, 13.0, **low_m)
    TW.low_wall(s, 2.0, 13.0, 0.0, 13.0, **low_m)
    TW.low_wall(s, 0.0, 13.0, 0.0, 10.6, **low_m)
    for nx, nz in ((1.893, 15.10), (1.893, 13.107), (-0.107, 13.107)):
        TW.newel(s, nx, nz, "woodDark", "gold")
    p_l = TW.part_of(g(5), s.u(g(5), 0, 10.6), g(5).L)
    h_lw = Hole(s.u(p_l, 0, 9.6), 1.12, 0.56, 1.66, 0.36, glass=True)
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, V2.win_octagonal_moon(0.56, "gold"), h_lw.u, 1.11, 0.022)
    s.band([p_b, p_r, p_l], 1.88, "gold")
    ends(s, ((-0.08, 10.54), (16.08, 15.08)))

    # Festive warm golden bulb garland tucked flush along back & side walls (ZERO lines across ceiling!)
    wall_bulb_garland(s, [((0.4, 7.18), (10.6, 7.18), 10), ((15.82, 7.4), (15.82, 14.6), 7), ((0.18, 7.4), (0.18, 10.4), 4)], h=1.80)  # 燈串跟著高牆收在柱子前
    for lx, lz in ((4.0, 7.45), (9.8, 7.45), (15.35, 7.45)):
        s.put(R.big_lantern_pendant(1.38, 0.16, "red" if lx != 9.8 else "gold", "gold"), lx, lz, 0.0)

    # Counters: D...T6=(0..7,8), SWB(0..3,9..10), 2(0,11), 4(2,12), 5(2,13), =(6,12..13), 3C1(3..6,14), L(14,14), =(15,9)
    B2.curved_counter_with_rim(s, [(0, 8, 0.08), (1, 8, 0.08), (1, 12, 0.08), (0, 12, 0.08)], body="cab", top="top", rim="gold")
    B2.curved_counter_with_rim(s, [(5, 8, 0.08), (7, 8, 0.08), (7, 9, 0.08), (5, 9, 0.08)], body="cab", top="top", rim="gold")
    B2.curved_counter_with_rim(s, [(2, 9, 0.08), (3, 9, 0.08), (3, 10, 0.08), (2, 10, 0.08)], body="cab", top="top", rim="gold")
    B2.curved_counter_with_rim(s, [(3, 10, 0.08), (5, 10, 0.08), (5, 11, 0.08), (3, 11, 0.08)], body="cab", top="top", rim="gold")
    B2.curved_counter_with_rim(s, [(2, 12, 0.08), (3, 12, 0.08), (3, 14, 0.08), (2, 14, 0.08)], body="cab", top="top", rim="gold")
    B2.curved_counter_with_rim(s, [(1, 12, 0.08), (2, 12, 0.08), (2, 13, 0.08), (1, 13, 0.08)], body="cab", top="top", rim="gold")  # 問題 103
    # Missing counter fix: =(6,12) and =(6,13)!
    B2.curved_counter_with_rim(s, [(6, 12, 0.08), (7, 12, 0.08), (7, 14, 0.08), (6, 14, 0.08)], body="cab", top="top", rim="gold")
    B2.curved_counter_with_rim(s, [(3, 14, 0.08), (6, 14, 0.08), (6, 15.02, 0), (3, 15.02, 0)], body="cab", top="top", rim="gold")
    B2.mount_doors(s, [(x + 0.5, 14 + 0.034 / T, 180, "double" if x % 2 else "drawers", 0.56) for x in range(3, 6)], panel="cabDoor", frame="cab", accent="gold", metal="knob")
    B2.curved_counter_with_rim(s, [(14, 14, 0.08), (15, 14, 0.08), (15, 15.02, 0), (14, 15.02, 0)], body="cab", top="top", rim="gold")
    B2.curved_counter_with_rim(s, [(15, 9, 0.08), (16.02, 9, 0), (16.02, 10, 0), (15, 10, 0.08)], body="cab", top="top", rim="gold")
    s.step([(15, 10, 0), (16, 10, 0), (16, 11, 0), (15, 11, 0)], 0.06, "gold", "wood", 0.08)

    # Banquet-authentic props (wine jar urns, rice barrel, steamers, caddy — NO red stool stack/calendar!)
    s.put(V2.wine_jar_urn("red"), 15.48, 14.48, 0.0)
    s.put(S.steamers(4, 0.16), 2.48, 14.48, 0.0)
    s.put(V2.wine_jar_urn("gold"), 15.48, 13.78, 0.0)
    s.put([*B2.wbox_b("wain", 0.50, 0.36, 0.40, 0, 0, 0.20, 0.06), *move(R.chopstick_caddy(), np.eye(3), (0, 0, 0.40))], 15.48, 8.48, 0.0)
    s.put(V2.wooden_rice_barrel(), 0.48, 12.48, 0.0)

    R.stairs_1f_up(s, 11.06, 14.94, 7.72, 5.50, n=10, h_top=1.54)
    # Z-FIGHT-FREE non-overlapping kitchen slab rects + UNIQUE basketweave banquet floor!
    V2.floor_soft_slabs_clean(s, 0, 7, 7, 12, "tile", "tileB", "grout", sz=0.62, seed=161)
    V2.floor_soft_slabs_clean(s, 2, 12, 7, 15, "tile", "tileB", "grout", sz=0.62, seed=162)
    V2.floor_soft_slabs_clean(s, 0, 12, 2, 13, "tile", "tileB", "grout", sz=0.62, seed=166)
    V2.floor_basketweave_parquet(s, 7, 7, 16, 15, "pave", "paveB", "line", "paveDeep")
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 7), (16, 7), (16, 15), (2, 15), (2, 13), (0, 13))]), -0.0075))

    z = -0.009
    s.out.append(ground(s, "roadDeep", [(-8, 3), (24, 3), (24, 21), (-8, 21)], z - 0.005, mix=0.06))
    s.out += slabs(s, [(-1.5, 15.9), (17.5, 15.9)], 0.95, z + 0.002, 0.62, slots=("paveDeep", "trimDeep"), seed=163)
    s.out += slabs(s, [(-1.3, 15.5), (-1.3, 7.2)], 0.90, z + 0.002, 0.60, slots=("paveDeep", "trimDeep"), seed=164, off=-0.90)
    s.out += slabs(s, [(17.3, 15.5), (17.3, 7.2)], 0.90, z + 0.002, 0.60, slots=("paveDeep", "trimDeep"), seed=165)
    for i, zz in enumerate((8.6, 11.2, 13.8)):
        px, py = s.xy(-2.65, zz)
        hb = 1.08 + (i % 2) * 0.14
        s.out += move([*B2.wbox_b("wain", 0.62, 2.2, hb, -0.31, 0, hb * 0.5, 0.06), *B2.wbox("gold", 0.72, 2.26, 0.08, -0.26, 0, hb + 0.04, 0.06), *B2.wbox("glass", 0.06, 1.32, 0.56, 0.02, 0, 0.52, 0.0)], np.eye(3), (px, py, z))
        px2, py2 = s.xy(18.65, zz)
        s.out += move([*B2.wbox_b("wain", 0.62, 2.2, hb, 0.31, 0, hb * 0.5, 0.06), *B2.wbox("red", 0.72, 2.26, 0.08, 0.26, 0, hb + 0.04, 0.06), *B2.wbox("glass", 0.06, 1.32, 0.56, -0.02, 0, 0.52, 0.0)], np.eye(3), (px2, py2, z))
    s.put(S.street_lamp(1.56), 16.5, 15.8, z, 0, "out")
    for k, zz in enumerate((14.62, 13.87)):  # 缺角外面鋪成停機車的小空地
        s.out += slabs(s, [(-0.09, zz), (1.88, zz)], 0.93 if k == 0 else 0.62, z + 0.002, 0.50, slots=("paveDeep", "trimDeep"), seed=166 + k)
    s.put(S.moped("gold"), 0.85, 14.2, z, 86, "out")
    s.floor = []
    return s


def shop_1_6_b():
    pts = [(-0.03, -0.03, 0), (13.0, -0.03, 0), (13.0, 2.0, 0), (16.03, 2.0, 0), (16.03, 7.03, 0), (-0.03, 7.03, 0)]
    s = Zone("1-6_b", ALLEY, M16, (0, 0, 16, 8), pts, True, PAL_16_2F)
    s.name = "黃金夜辦桌二樓"
    g = s.g
    wall_m = dict(low=("board", 0.58), rail="gold", base="woodDark")

    p_b = g(0)
    h_bw1 = Hole(s.u(p_b, 2.8, -0.03), 1.12, 0.56, 1.66, 0.36, glass=True)
    h_bw2 = Hole(s.u(p_b, 10.6, -0.03), 1.12, 0.56, 1.66, 0.36, glass=True)
    s.wall(p_b, holes=[h_bw1, h_bw2], **wall_m)
    s.solid += hang(p_b, V2.win_octagonal_moon(0.54, "gold"), h_bw1.u, 1.11, 0.022)
    s.solid += hang(p_b, V2.win_octagonal_moon(0.54, "gold"), h_bw2.u, 1.11, 0.022)
    # 2F BANQUET HERO: Raised festive gable crest + EXACT '囍' mounted HIGH (y=1.98, bottom 1.26m)
    # Flush gold coping cap (box3 uses CENTER cz!) & completely clear above drink machine L(6,0) and rack U(8,0)!
    cx_g, cy_g = s.xy(6.8, -0.10)
    s.solid += B2.wbox_b("wain", 2.55, 0.22, 0.96, cx_g, cy_g, 2.32, 0.06)
    s.solid += B2.wbox_b("gold", 2.75, 0.28, 0.09, cx_g, cy_g, 2.845, 0.06)
    s.solid += hang(p_b, hero_banquet_round_emblem_16(0.72), s.u(p_b, 6.8, -0.03), 1.98, d=0.042)

    p_s1 = g(1)
    s.wall(p_s1, **wall_m)
    p_s2 = g(2)
    s.wall(p_s2, **wall_m)
    p_r = g(3)
    h_rw = Hole(s.u(p_r, 16.03, 4.4), 1.12, 0.56, 1.66, 0.36, glass=True)
    s.wall(p_r, holes=[h_rw], **wall_m)
    s.solid += hang(p_r, V2.win_octagonal_moon(0.54, "gold"), h_rw.u, 1.11, 0.022)
    s.solid += hang(p_r, S.picture(0.38, 0.28, 3), s.u(p_r, 16.03, 5.95), 1.22, d=0.022)

    p_par = Line(np.array([*s.xy(11.0, 7.03)]), np.array([*s.xy(-0.03, 7.03)]))
    s.wall(p_par, None, base=False, outer="wain", tall=0.34, coping="gold")
    p_par_r = Line(np.array([*s.xy(16.03, 7.03)]), np.array([*s.xy(15.0, 7.03)]))
    s.wall(p_par_r, None, base=False, outer="wain", tall=0.34, coping="gold")

    p_l = g(5)
    h_lw = Hole(s.u(p_l, -0.03, 3.6), 1.12, 0.56, 1.66, 0.36, glass=True)
    s.wall(p_l, holes=[h_lw], **wall_m)
    s.solid += hang(p_l, V2.win_octagonal_moon(0.54, "gold"), h_lw.u, 1.11, 0.022)
    s.solid += hang(p_l, S.menu_strips(4, 5, 0.42), s.u(p_l, -0.03, 5.35), 1.22, d=0.022)
    s.band([p_b, p_s1, p_s2, p_r, p_l], 1.88, "gold")
    ends(s, ((-0.08, 7.08), (16.08, 7.08)))

    # Festive warm golden bulb garland tucked flush along back & side walls (ZERO lines across ceiling!)
    wall_bulb_garland(s, [((0.3, 0.18), (12.7, 0.18), 12), ((0.18, 0.4), (0.18, 6.6), 6), ((15.82, 2.3), (15.82, 6.6), 5)], h=1.80)
    for lx, lz in ((4.2, 0.55), (9.4, 0.55), (15.1, 2.55)):
        s.put(R.big_lantern_pendant(1.40, 0.16, "gold" if lx == 9.4 else "red", "gold"), lx, lz, 0.0)

    R.dumbwaiter_new(s, 1.02, 2.98, 7.03, direction="down", full_height=False)
    R.stairs_2f_down(s, 11.02, 14.98, 6.86, 8.54, n=9, h_drop=-1.14)

    # Counters: C(2,0) & C(4,0) — R(1,0) & R(3,0) OPEN ON FLOOR!, L(6,0), supply U(8..10,0)
    B2.curved_counter_with_rim(s, [(2, 0, 0.08), (3, 0, 0.08), (3, 1, 0.08), (2, 1, 0.08)], body="cab", top="top", rim="gold")
    B2.curved_counter_with_rim(s, [(4, 0, 0.08), (5, 0, 0.08), (5, 1, 0.08), (4, 1, 0.08)], body="cab", top="top", rim="gold")
    B2.curved_counter_with_rim(s, [(6, 0, 0.08), (7, 0, 0.08), (7, 1, 0.08), (6, 1, 0.08)], body="cab", top="top", rim="gold")
    B2.curved_counter_with_rim(s, [(0, 6, 0.08), (1, 6, 0.08), (1, 7, 0.08), (0, 7, 0.08)], body="cab", top="top", rim="gold")  # 問題 103
    for ux in (8, 9, 10):
        s.step([(ux, 0, 0), (ux + 1, 0, 0), (ux + 1, 1, 0), (ux, 1, 0)], 0.06, "gold", "wood", 0.08)

    # Banquet-authentic 2F props (NO red stool stack, NO calendar, NO newspaper rack!)
    s.put(V2.wine_jar_urn("red"), 12.45, 0.48, 0.0)
    s.put(S.folded_table(0.42), 0.42, 5.30, 0.0, 82)
    s.put(V2.wine_jar_urn("gold"), 15.48, 6.45, 0.0)
    s.put([*B2.wbox_b("wain", 0.48, 0.36, 0.40, 0, 0, 0.20, 0.06), *move(V2.watering_can_brass(), np.eye(3), (0, 0, 0.40))], 15.48, 2.55, 0.0)

    # UNIQUE banquet basketweave parquet floor (NO diamond repeat!)
    V2.floor_basketweave_parquet(s, 0, 0, 13, 7, "pave", "paveB", "line", "paveDeep")
    V2.floor_basketweave_parquet(s, 13, 2, 16, 7, "pave", "paveB", "line", "paveDeep")
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 0), (13, 0), (13, 2), (16, 2), (16, 6.86), (0, 6.86))]), -0.0075))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0, 6.86), (11, 6.86), (11, 7.03), (0, 7.03))]), -0.0075))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((15, 6.86), (16, 6.86), (16, 7.03), (15, 7.03))]), -0.0075))

    # Evening rooftops & sky + continuous 1F night facade under 2F front edge (NO blue sky void!)
    s.out.append(ground(s, "glassDeep", [(-14, -10), (30, -10), (30, 16), (-14, 16)], -2.4, mix=0.14))
    R.exterior_1f_facade_under_2f(s, z_front=7.03, wall_slot="wall", dado_slot="wain", sign_cols=("red", "gold", "wain"), aw_cols=("red", "gold", "red", "trim"), stair_hole=[(0.0, 10.75), (15.25, 16.0)])
    for cx_r, cz_r, w_r, d_r in ((-3.0, 2.5, 2.8, 2.2), (18.8, 3.8, 2.8, 2.2), (4.5, -2.5, 3.6, 1.8), (11.0, -2.6, 3.6, 1.8)):
        px, py = s.xy(cx_r, cz_r)
        s.out += B2.wbox_b("glassDeep", w_r, d_r, 0.90, px, py, -0.95, 0.14)
        s.out += B2.wbox("gold", 0.36, 0.36, 0.04, px, py - d_r * 0.51, -0.36, 0.0)
    s.floor = []
    return s


def main():
    R.export_shop_bundle(OUT_DIR / "1-1", "1-1", [shop_1_1_redesign], is_zone=False)
    R.export_shop_bundle(OUT_DIR / "1-2", "1-2", [shop_1_2_redesign], is_zone=False)
    R.export_shop_bundle(OUT_DIR / "1-3", "1-3", [shop_1_3_redesign], is_zone=False)
    R.export_shop_bundle(OUT_DIR / "1-4", "1-4", [shop_1_4_unified], is_zone=False)
    R.export_shop_bundle(OUT_DIR / "1-6", "1-6", [shop_1_6_a, shop_1_6_b], is_zone=True)


if __name__ == "__main__":
    main()
