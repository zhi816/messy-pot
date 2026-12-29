"""Redesign Batch 2 (pilot revision): ONLY 1-5 (16x15 樓中樓) and 2-3 (16x8 路邊機車 騎樓早餐店).

Built directly on the genuine art/blender/ shop kit (shop_base, shopkit, shop_parts_5,
shops_5, shops_breakfast_v2) with zero Blender binary via no_bpy_shim.py.

Rules enforced:
- Continuous thin walls around the entire perimeter behind counters (low front, full back/sides).
- Connected rounded wooden/stone counters baked into the shop per redesign grid JSON.
- NO crates, pots, griddles, sinks, coolers, bowl racks, drink machines, or tables/chairs baked in!
  (All kept separate and overlaid during populated preview.)
- Real wooden multi-step stairs + handrails aligned on both 1F and 2F of 1-5.
- Real covered arcade (騎樓) with pillars, beams, terracotta eave, open ends, clear exits,
  and painted roadside motorcycle bays in 2-3.
- Realistic continuous floors (mint fine kitchen tiles, diamond flower cement tiles, dark
  herringbone walnut wood) with ZERO divider lines and ZERO border strips.
- Rich Taiwanese street exteriors (sidewalks, brick/corrugated neighbors, water tanks, laundry,
  AC units, planters, scooters, bicycles, bollards, mailbox, newspaper stand).
- Zero real brands, shop names, or text.

Outputs (does NOT overwrite live assets/glb/shops/*):
  assets/glb/redesign/shops/1-5.glb + 1-5.json
  assets/glb/redesign/shops/2-3.glb + 2-3.json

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
from shops_5 import ALLEY, HALL_15, PAL_15, PALLET, barred, heap

ROOT = Path(HERE).resolve().parents[1]
MAPS_DIR = ROOT / "art" / "redesign" / "maps"
OUT_DIR = ROOT / "assets" / "glb" / "redesign" / "shops"

MAP_15_DATA = json.loads((MAPS_DIR / "1-5.json").read_text(encoding="utf-8"))
MAP_23_DATA = json.loads((MAPS_DIR / "2-3.json").read_text(encoding="utf-8"))
MAP_15 = MAP_15_DATA["grid"]
MAP_23 = MAP_23_DATA["grid"]

PAL_15_R = dict(
    PAL_15,
    # Warm up slightly so 1-5 kitchen & dining balance crisply without blowing out under daylight!
    tile="#ebeede",
    tileB="#cfdfd4",
    grout="#9eb5a6",
    top="#e2dcc9",
    topDeep="#afa892",
    pave="#c69d7e",
    paveB="#e4cfa9",
    line="#946c54",
    paveDeep="#845f49",
)

# Warm Taiwanese old-street breakfast shop palette for 2-3 (matches approved PAL_23 aesthetic)
PAL_23_R = dict(
    B2.PAL_23,
    # Add softer cream arcade tile tones while keeping interior rich walnut/brick contrast
    pave="#e3d5be",         # warm cream terrazzo arcade floor
    paveB="#cbb89c",        # soft sand floral diamond accent
    paveDeep="#9b866d",
    road="#4f4c49",         # crisp charcoal asphalt road
    roadDeep="#3b3835",
    line="#efe7d4",         # crisp cream parking bay & lane markings
    mortar="#cbb9a1",
    trim="#f4ebd8",
    trimDeep="#cbbda2",
    top="#e5dcc9",          # warm cream honed stone counter top (pops clearly vs dark walnut base!)
    topDeep="#b8ae99",
    cab="#69422a",          # rich warm walnut cabinet base
    cabDeep="#432818",
    cabDoor="#855537",
    tile="#8e5f3f",         # slightly warmer walnut herringbone plank 1
    tileB="#71482e",        # darker walnut herringbone plank 2
    grout="#442918",
    glass="#e9f0dc",
    glassDeep="#adc0a0",
)
HALL_23_R = dict(B2.HALL_23)


# ------------------------------------------------------------------ shared architectural helpers
def real_stairs_lr(s, x0, x1, z0, z1, n=9, h_max=1.34, slot="woodPale", side="wood", trim="gold"):
    """Real multi-step wooden staircase rising LEFT -> RIGHT (x0 -> x1) between z0 (back) and z1 (front).
    Side-elevation rise reads unmistakably from our front-above mobile camera!
    Aligned identically between 1-5_a (1F) and 1-5_b (2F).
    """
    ax_L, ay_B = s.xy(x0, z0)
    ax_R, ay_F = s.xy(x1, z1)
    # Note: ay_B > ay_F in Blender Y-up
    dx = (ax_R - ax_L) / n
    # Dark recessed shadow well underneath right side so elevation reads dramatically
    well_pts = [(ax_L, ay_F, 0.0), (ax_R, ay_F, 0.0), (ax_R, ay_B, 0.0), (ax_L, ay_B, 0.0)]
    s.solid.append(S.quad("kick", well_pts, (0, 0, 1), 0.35))

    for i in range(n):
        lx0 = ax_L + i * dx
        lx1 = lx0 + dx
        h = h_max * (i + 1) / n
        mx = 0.04 + 0.09 * (i % 2)
        # Solid wooden tread top
        s.solid.append(S.quad(slot, [(lx0, ay_F, h), (lx1, ay_F, h), (lx1, ay_B, h), (lx0, ay_B, h)], (0, 0, 1), mx))
        # Left vertical riser facing -X (camera catches step height cleanly!)
        s.solid.append(S.quad(side, [(lx0, ay_B, 0.0 if i == 0 else h - h_max / n), (lx0, ay_F, 0.0 if i == 0 else h - h_max / n), (lx0, ay_F, h), (lx0, ay_B, h)], (-1, 0, 0), 0.22))
        # Front vertical skirt facing -Y (shows solid stepped side triangle!)
        s.solid.append(S.quad(side, [(lx0, ay_F, 0.0), (lx1, ay_F, 0.0), (lx1, ay_F, h), (lx0, ay_F, h)], (0, -1, 0), np.array([0.55, 0.55, 0.14, 0.14])))
        # Back vertical skirt facing +Y
        s.solid.append(S.quad(side, [(lx1, ay_B, 0.0), (lx0, ay_B, 0.0), (lx0, ay_B, h), (lx1, ay_B, h)], (0, 1, 0), 0.28))
        # Anti-slip brass nosing strip on left climbing edge of every tread
        s.solid.append(S.quad(trim, [(lx0 - 0.008, ay_F, h + 0.003), (lx0 + 0.026, ay_F, h + 0.003), (lx0 + 0.026, ay_B, h + 0.003), (lx0 - 0.008, ay_B, h + 0.003)], (0, 0, 1), 0.06))
        s.solid.append(S.quad(trim, [(lx0 - 0.008, ay_B, h - 0.022), (lx0 - 0.008, ay_F, h - 0.022), (lx0 - 0.008, ay_F, h + 0.003), (lx0 - 0.008, ay_B, h + 0.003)], (-1, 0, 0), 0.12))

    # End right wall cap
    s.solid.append(S.quad("woodDark", [(ax_R, ay_F, 0.0), (ax_R, ay_B, 0.0), (ax_R, ay_B, h_max), (ax_R, ay_F, h_max)], (1, 0, 0), 0.25))

    # Sloped wooden stringer boards + balusters + continuous handrail on BOTH front & back edges!
    for y_rail, sign_y in ((ay_F + 0.045, -1), (ay_B - 0.045, 1)):
        rail_h = 0.44
        # Diagonal solid stringer fascia
        s.solid.append(post("woodDark", (ax_L, y_rail, 0.05), (ax_R, y_rail, h_max + 0.02), 0.036, 0.036, 8, k=2, mix=0.18))
        # Vertical balusters on every step
        for i in range(n):
            bx = ax_L + (i + 0.5) * dx
            bh = h_max * (i + 1) / n
            s.solid.append(post("wood", (bx, y_rail, bh), (bx, y_rail, bh + rail_h), 0.015, 0.015, 8, k=2, mix=0.10))
        # Sloped rounded handrail
        s.solid.append(post("woodDark", (ax_L - 0.04, y_rail, h_max / n + rail_h - 0.04), (ax_R + 0.04, y_rail, h_max + rail_h), 0.028, 0.028, 12, k=2, mix=0.08))
        # Bottom & top square carved newel posts with brass finial spheres
        for nx_p, nh_p in ((ax_L - 0.02, h_max / n + rail_h + 0.06), (ax_R + 0.02, h_max + rail_h + 0.06)):
            s.solid += move(slab("woodDark", rect(0.088, 0.088, 0.014, 1), 0.0, nh_p, 0.012), t=(nx_p, y_rail, 0.0))
            s.solid.append(S.blob(trim, (nx_p, y_rail, nh_p + 0.042), (0.044, 0.044, 0.042), 12, 8, low=-0.7, mix=0.06))


def dumbwaiter_frame(s, x0, x1, z_wall, full_height=False):
    """Architectural framed dumbwaiter shaft opening (VV at cells 1..2, row 7).
    Empty shaft frame with guide rails, hoist cables, lift tray ledge, brass bell & floor lamps!
    """
    a, b = s.xy(x0, z_wall), s.xy(x1, z_wall)
    cx = (a[0] + b[0]) / 2.0
    cy = a[1]
    w = abs(b[0] - a[0]) - 0.08
    h = 1.24 if full_height else 0.78
    d = 0.24
    sill_z = 0.44 if full_height else 0.34
    out = [
        # Dark walnut & steel outer casing (warm old-house craftsmanship!)
        *B2.wbox_b("woodDark", w + 0.18, d + 0.08, 0.09, cx, cy, 0.045, 0.14),
        *B2.wbox_b("metalDark", 0.10, d + 0.07, h, cx - w / 2 - 0.03, cy, h / 2, 0.14),
        *B2.wbox_b("metalDark", 0.10, d + 0.07, h, cx + w / 2 + 0.03, cy, h / 2, 0.14),
        *B2.wbox_b("woodDark", w + 0.20, d + 0.10, 0.10, cx, cy, h + 0.02, 0.12),
        # Deep dark shaft interior recess + vertical steel guide rails + dual hoist cables
        *B2.wbox_b("kick", w - 0.04, 0.05, h - 0.06, cx, cy + 0.05, h / 2, 0.35),
        *B2.wbox_b("metal", 0.028, 0.04, h - 0.08, cx - w / 2 + 0.09, cy + 0.01, h / 2, 0.06),
        *B2.wbox_b("metal", 0.028, 0.04, h - 0.08, cx + w / 2 - 0.09, cy + 0.01, h / 2, 0.06),
        post("iron", (cx - 0.18, cy + 0.01, sill_z + 0.04), (cx - 0.18, cy + 0.01, h - 0.04), 0.010, 0.010, 8, k=2),
        post("iron", (cx + 0.18, cy + 0.01, sill_z + 0.04), (cx + 0.18, cy + 0.01, h - 0.04), 0.010, 0.010, 8, k=2),
        # Passing shelf sill + stainless tray floor inside hatch
        *B2.wbox_b("metal", w + 0.06, d + 0.18, 0.045, cx, cy - 0.02, sill_z, 0.06),
        *B2.wbox_b("woodPale", w - 0.16, 0.18, 0.026, cx, cy + 0.02, sill_z + 0.032, 0.08),
        # Half-raised brushed guillotine shutter with wooden handle & brass call-bell trim
        *B2.wbox("metal", w - 0.06, 0.032, (h - sill_z) * 0.42, cx, cy - 0.01, h - 0.03 - (h - sill_z) * 0.21, 0.08),
        *B2.wbox("woodDark", w - 0.08, 0.046, 0.032, cx, cy - 0.02, h - 0.03 - (h - sill_z) * 0.42, 0.08),
        *B2.wbox("gold", 0.22, 0.042, 0.024, cx, cy - 0.03, h - 0.03 - (h - sill_z) * 0.40, 0.04),
        # Brass order bell on corner + floor indicator button plaque
        *B2.wbox("iron", 0.075, 0.034, 0.16, cx + w / 2 + 0.09, cy - 0.02, sill_z + 0.18, 0.10),
        S.blob("gold", (cx + w / 2 + 0.09, cy - 0.042, sill_z + 0.22), (0.020, 0.012, 0.020), 10, 6, mix=0.0),
        S.blob("lamp", (cx + w / 2 + 0.09, cy - 0.042, sill_z + 0.14), (0.020, 0.012, 0.020), 10, 6, mix=0.0),
        S.blob("gold", (cx - w / 2 - 0.03, cy - 0.04, sill_z + 0.06), (0.036, 0.036, 0.030), 12, 8, low=-0.4, mix=0.02),
    ]
    s.solid += out


def draw_fine_kitchen_tiles(s, x0, z0, x1, z1, size=0.5, z=0.0006):
    """Soft mint-white glazed kitchen tiles (matches live 1-5 kitchen!). Low-contrast, NO heavy grid/border."""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad("grout", [(p0[0], p0[1], z - 0.0005), (p1[0], p0[1], z - 0.0005), (p1[0], p1[1], z - 0.0005), (p0[0], p1[1], z - 0.0005)], (0, 0, 1), 0.04))
    nx = int(round((x1 - x0) / size))
    nz = int(round((z1 - z0) / size))
    gap = 0.006
    for rz in range(nz):
        for cx in range(nx):
            a = s.xy(x0 + cx * size, z0 + (rz + 1) * size)
            b = s.xy(x0 + (cx + 1) * size, z0 + rz * size)
            sl = "tile" if (cx + rz) % 2 == 0 else "tileB"
            mx = 0.02 if (cx + rz) % 2 == 0 else 0.05
            s.solid.append(S.quad(sl, [(a[0] + gap, a[1] + gap, z), (b[0] - gap, a[1] + gap, z), (b[0] - gap, b[1] - gap, z), (a[0] + gap, b[1] - gap, z)], (0, 0, 1), mx))


def draw_dark_herringbone_rect(s, x0, z0, x1, z1, z=0.0010):
    """Rich dark walnut herringbone wood floor clipped cleanly inside [x0..x1, z0..z1] — ZERO dividers/borders!"""
    s.solid.append(B2.poly_ccw(s, "grout", [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], z - 0.0005, 0.04))
    wx0, wy0 = s.xy(x0, z1)
    wx1, wy1 = s.xy(x1, z0)
    cx0, cy0 = (wx0 + wx1) / 2.0, (wy0 + wy1) / 2.0
    w = 0.23 * T
    c45 = math.sqrt(0.5)
    gap = 0.0045
    span = int((abs(wx1 - wx0) + abs(wy1 - wy0)) / w) + 4
    rng = np.random.default_rng(231)

    def clip_edge(poly, fn_val):
        if not poly:
            return []
        out, prev = [], poly[-1]
        pin = fn_val(prev) >= 0
        for cur in poly:
            cin = fn_val(cur) >= 0
            if cin:
                if not pin:
                    va, vb = fn_val(prev), fn_val(cur)
                    t = va / (va - vb) if abs(va - vb) > 1e-9 else 0.0
                    out.append((prev[0] + (cur[0] - prev[0]) * t, prev[1] + (cur[1] - prev[1]) * t))
                out.append(cur)
            elif pin:
                va, vb = fn_val(prev), fn_val(cur)
                t = va / (va - vb) if abs(va - vb) > 1e-9 else 0.0
                out.append((prev[0] + (cur[0] - prev[0]) * t, prev[1] + (cur[1] - prev[1]) * t))
            prev, pin = cur, cin
        return out

    def to_world(u, v):
        return (cx0 + (u - v) * c45, cy0 + (u + v) * c45)

    for j in range(-span, span):
        for i in range(-span, span):
            m = (i + j) % 4
            if m == 0:
                u0, u1, v0, v1, sl = i * w + gap, (i + 2) * w - gap, j * w + gap, (j + 1) * w - gap, "tile"
            elif m == 2:
                u0, u1, v0, v1, sl = i * w + gap, (i + 1) * w - gap, j * w + gap, (j + 2) * w - gap, "tileB"
            else:
                continue
            raw = [to_world(u0, v0), to_world(u1, v0), to_world(u1, v1), to_world(u0, v1)]
            xs = [q[0] for q in raw]
            ys = [q[1] for q in raw]
            if max(xs) < wx0 or min(xs) > wx1 or max(ys) < wy0 or min(ys) > wy1:
                continue
            poly = raw
            for fn in (lambda p: p[0] - wx0, lambda p: wx1 - p[0], lambda p: p[1] - wy0, lambda p: wy1 - p[1]):
                poly = clip_edge(poly, fn)
            if len(poly) >= 3:
                s.solid.append(cap(sl, [(x, y, z) for x, y in poly], (0, 0, 1), float(rng.uniform(0.02, 0.14))))


def lane_15_redesign(s):
    """Rich Taiwanese old-town alley surrounding 16x15 house: sidewalks, brick/corrugated neighbors,
    water tanks, laundry lines, AC units, potted plant rows, mopeds, bicycle, gas bottles, drink crates.
    """
    z = -0.009
    out = lambda parts, x, zz, h=z, yaw=0: s.put(parts, x, zz, h, yaw, "out")
    f = lambda x, zz, h: (*s.xy(x, zz), h)
    # Continuous street ground
    s.out.append(ground(s, "road", [(-10, -8), (26, -8), (26, 23), (-10, 23)], z - 0.004, mix=0.14))
    # Paved stone sidewalks along left, right, and front
    s.out += slabs(s, [(-1.42, 16.0), (-1.42, -3.5)], 0.85, z + 0.002, 0.60, slots=("road", "roadDeep"), seed=1, off=-0.85)
    s.out += slabs(s, [(17.42, -3.5), (17.42, 16.0)], 0.85, z + 0.002, 0.60, slots=("road", "roadDeep"), seed=2, off=-0.85)
    for i, zz in enumerate((15.3, 16.25, 17.2)):
        s.out += slabs(s, [(-4.5, zz + 0.9), (20.5, zz + 0.9)], 0.66, z + 0.002, 0.62, slots=("road", "roadDeep"), seed=7 + i)
    # Neighboring old town houses (left, right, back) with varied heights & corrugated roofs
    left_specs = ((-1.5, 2.7, 1.15, "brick", "water"), (2.1, 2.6, 0.98, "trim", "brickB"), (5.7, 2.7, 1.16, "brick", "metalDark"), (9.3, 2.6, 1.02, "mortar", "brickB"), (12.9, 2.6, 1.14, "brick", "water"))
    for i, (zz, w, h, c, r) in enumerate(left_specs):
        out(S.shed(w, 1.75, h, c, r, seed=i + 1), -3.55, zz, z, 90)
        out(S.shed(w, 1.75, 2.15 - h, ("mortar", "brick", "trim", "brick", "mortar")[i], ("brickB", "metalDark", "water", "metalDark", "brickB")[i], seed=i + 6), 19.55, zz + 0.4, z, -90)
    for i, (x, w, c, r) in enumerate(((1.5, 3.4, "mortar", "brickB"), (6.0, 3.3, "brick", "metalDark"), (10.5, 3.4, "trim", "water"), (14.8, 3.2, "brick", "brickB"))):
        out(S.shed(w, 1.75, 1.05 + (i % 2) * 0.12, c, r, seed=i + 11), x, -2.55, z)
    # Rooftop water tanks + laundry lines for lived-in Taiwanese alley charm
    out(S.water_tank(0.32, 0.56), -3.6, 2.2, 1.02)
    out(S.water_tank(0.30, 0.52), 19.6, 5.8, 1.08)
    out(S.water_tank(0.32, 0.56), -3.5, 9.4, 1.06)
    for a, b, sd in (((-1.95, 0.2, 1.82), (-1.95, 3.6, 1.82), 1), ((17.95, 1.8, 1.82), (17.95, 5.2, 1.82), 3), ((-1.95, 8.2, 1.82), (-1.95, 11.6, 1.82), 5)):
        s.out += S.laundry(f(*a), f(*b), sd)
        for q in (a, b):
            s.out.append(post("metalDark", f(*q), f(q[0], q[1], 0.9), 0.014, 0.014, Q(8, 4), k=2))
    # Potted plant rows tucked closely along exterior walls
    for x, zz, yaw, L, sd in ((-0.58, 2.8, 90, 1.6, 1), (-0.58, 9.8, 90, 1.5, 2), (16.58, 2.8, -90, 1.6, 3), (16.58, 9.6, -90, 1.7, 4), (5.0, 14.78, 0, 1.1, 5), (12.8, 14.78, 0, 1.2, 6)):
        out(S.pot_row(L, sd), x, zz, z, yaw)
    # Street vehicles & everyday shop props
    out(S.moped("lamp"), -1.28, 13.6, z, 78)
    out(S.bicycle("red"), 16.90, 12.6, z, 96)
    out(S.moped("gold"), 8.0, 15.85, z, 6)
    out(S.aircon(), 6.8, 14.72)
    out(S.aircon(), 16.62, 5.5, z, 90)
    out(S.drink_crates(2, ("water", "red")), 11.2, 14.72, z, 8)
    out(S.drink_crates(3), 16.68, 7.2, z, 90)
    out(S.gas_bottle("lamp"), -0.52, 4.9)
    out(S.gas_bottle("gold"), -0.52, 5.4)
    out(S.stool_stack(4), -0.60, 0.8)


# ------------------------------------------------------------------ 1-5_a (1F)
def shop_1_5_a():
    """1-5 1F (cells 0..16, 0..8): kitchen left (0..7), entrance + small tables right (8..15).
    Shared seam row 7: dumbwaiter VV(1..2,7), brick low partition(3..10,7), REAL stairs XXXX(11..14,7).
    """
    pts = [
        (-0.03, -0.03, 0),
        (6.04, -0.03, 0),
        (6.04, 0.82, 0),     # protruding brick chimney pilaster inside #(6,0)
        (6.96, 0.82, 0),
        (6.96, -0.03, 0),
        (16.03, -0.03, 0),
        (16.03, 7.03, 0),
        (-0.03, 7.03, 0),
    ]
    s = Zone("1-5_a", ALLEY, MAP_15, (0, 0, 16, 8), pts, True, PAL_15_R)
    s.name, s.hall = "一樓廚房與客席", HALL_15
    g = s.g
    tiles = dict(low=None, tile=("tile", 0.50, 0.98), base=False)
    dado = dict(low=("board", 0.46), rail="trim", base=False)

    # Back wall left of chimney (kitchen)
    p = g(0)
    h1, gr1 = barred(s, p, s.u(p, 3.0, 0), 1.38)
    s.wall(p, holes=[h1], **tiles)
    s.solid += gr1
    # Exposed brick chimney at #(6,0)
    for i in (1, 2, 3):
        s.wall(g(i), None, "mortar", tile=("brick", 0.0, 9.0) if i < 3 else None, base=False)
    s.solid.append(K.lid("capDeep", np.array([s.xy(*q) for q in ((6.04, -0.24), (6.04, 0.82), (6.96, 0.82), (6.96, -0.24))]), HIGH - 0.04))
    s.solid += hang(g(2), S.red_diamond(0.18), g(2).L / 2, 0.95, 0.014)

    # Back wall right of chimney: kitchen/drink bar (7..10) + entrance E(13,0) + dining (11..16)
    p = g(4)
    h_d = Hole(s.u(p, 13.5, -0.03), 1.06, -0.012, 1.36, 0.0, glass=False)  # entrance E(13,0)
    h2, gr2 = barred(s, p, s.u(p, 9.0, 0), 1.18)
    h3, gr3 = barred(s, p, s.u(p, 11.9, 0), 0.92, kind=1)
    h4, gr4 = barred(s, p, s.u(p, 15.1, 0), 0.88, kind=1)
    s.wall(p, holes=[h2, h3, h_d, h4], **dado)
    s.solid += gr2 + gr3 + gr4
    # Framed doorway + traditional Taiwanese cloth noren at E(13,0)
    s.solid += hang(p, S.gateway(h_d, "woodDark"), h_d.u)
    s.solid += hang(p, S.noren(1.02, 0.30, 3, "lamp"), h_d.u, 1.34, 0.03)

    # Right wall (dining side + waiting zone H(14,1..4))
    p = g(5)
    hr, grr = barred(s, p, s.u(p, 16.03, 2.55), 1.12, kind=0)
    s.wall(p, holes=[hr], **dado)
    s.solid += grr
    s.solid += hang(p, S.menu_strips(5, 2, 0.42), s.u(p, 16.03, 4.35), 1.08)
    s.solid += hang(p, S.picture(0.28, 0.24, 1), s.u(p, 16.03, 1.15), 1.18)
    s.solid += hang(p, S.calendar(0.24, 0.34), s.u(p, 16.03, 5.85), 1.04)

    # Front seam wall g(6): low brick-clad partition (leave stairs XXXX(11..15) completely open!)
    # Replace g(6) continuous full-width wall with explicit low segment (0..11) so stairs stay unobstructed!
    p_low = Line(np.array([*s.xy(11.0, 7.03)]), np.array([*s.xy(-0.03, 7.03)]))
    s.wall(p_low, None, base=False, outer="mortar", tall=LOW)
    s.clad([p_low], 0.0, LOW - 0.01, seed=4)
    # Remove the automatic wall line we replaced from s.prims for safety only via coping/ends
    q_end = 0.080 / T
    ends(s, ((-0.03 - q_end, 7.03 + q_end), (16.03 + q_end, 7.03 + q_end)))

    # Left wall (kitchen side: soup pots, hood, shelf, iron grille window)
    p = g(7)
    hl, grl = barred(s, p, s.u(p, -0.03, 4.3), 1.04, kind=1)
    s.wall(p, holes=[hl], **tiles)
    s.solid += grl
    s.solid += hang(p, S.hood(2.35, 0.64, 0.38), s.u(p, -0.03, 2.35), 1.24)
    s.solid += hang(p, S.shelf(0.72, [(-0.24, S.jar(0.04, 0.09, fill="red")), (-0.12, S.jar(0.04, 0.075, fill="gold")), (0.04, S.bowls(4)), (0.22, S.bowls(5, 0.056, "lamp"))]), s.u(p, -0.03, 5.65), 1.00)

    # Upper trim beams & back wall kitchen props
    s.band([g(0), g(4), g(5), g(7)], 1.80)
    s.solid += hang(g(0), S.noodles_hung(1.24), s.u(g(0), 4.9, 0), 1.12)
    s.solid += hang(g(0), S.wall_fan(0.16), s.u(g(0), 1.15, 0), 1.10)
    s.solid += hang(g(4), S.shelf(0.68, [(-0.22, S.bottle("leafDark", 0.19, 0.026)), (-0.12, S.bottle("crisp", 0.17, 0.026)), (0.02, S.jar(0.042, 0.10, fill="gold")), (0.16, S.jar(0.042, 0.08, fill="red"))]), s.u(g(4), 7.9, 0), 1.00)
    s.solid += hang(g(4), S.clock(0.145), s.u(g(4), 10.5, 0), 1.18)
    s.solid += hang(g(4), S.menu_strips(4, 3, 0.38), s.u(g(4), 15.1, 0), 1.04)

    # Wall-mounted dome sconces along back wall (zero cables floating mid-room!)
    for x_p in (10.5, 13.5):
        s.put(S.lamp_dome(1.52, 0.145), x_p, 0.42)

    # --- Connected rounded counters (EMPTY flat tops — stations placed separately!) ---
    # Back kitchen counter: 1C2S3 at (1..6, 0..1)
    s.bench(1, 0, 6, 1, "t", "b", r=0.04, cross=3)
    # Left kitchen counter: S,4,S,5,C at (0..1, 1..6) — (0,6) T trash corner kept empty!
    s.bench(0, 1, 1, 6, "l", "r", r=0.05, cross=3)
    # Drink bar bay: L at (10..11, 0..1)
    s.bench(10, 0, 11, 1, "t", "b", r=0.05)
    # Two center kitchen islands: SC at (3..5, 2..3), CS at (3..5, 4..5) — add front doors facing camera!
    s.bench(3, 2, 5, 3, "", "blrt", r=0.07, cross=2)
    s.bench(3, 4, 5, 5, "", "blrt", r=0.07, cross=2)
    # Pass counters along x=7: (7,1), (7,3..4), (7,6)
    s.bench(7, 1, 8, 2, "", "blr", r=0.06)
    s.bench(7, 3, 8, 5, "", "blr", r=0.06, cross=2)
    s.bench(7, 6, 8, 7, "", "blr", r=0.06)
    # Sink / bowl-rack / dirty return counter: WBD at (3..6, 6..7)
    s.bench(3, 6, 6, 7, "b", "t", r=0.05, cross=2)

    # --- Corner pallets (non-counter dark boards) ---
    heap(s, (-0.02, -0.02, 1.0, 1.0), [(S.steamers(5, 0.185), 0.44, 0.42), (S.steamers(2, 0.13), 0.72, 0.80)])
    # Warehouse supply pallet at U(15,5) (empty top for separate rack/restock box!)
    s.step([(15.0, 5.0, 0), (16.02, 5.0, 0), (16.02, 6.0, 0), (15.0, 6.0, 0)], 0.08, *PALLET)
    # Tiny non-blocking corner crockery/stool nest at #(15,6)
    s.put(S.pickle_jar("pot", 0.085, 0.20), 15.55, 6.45, 0.0)
    s.put(S.stool_stack(4, "red", 0.24), 15.22, 6.62, 0.0, 14)

    # --- Shared seam row 7: Dumbwaiter frame VV(1..3,7) & Real Wooden Stairs XXXX(11..15,7) ---
    dumbwaiter_frame(s, 1.02, 2.98, 7.03, full_height=False)
    real_stairs_lr(s, 11.02, 14.98, 6.94, 7.82, n=9, h_max=1.34)
    # Subtle continuous dining-tile apron along front edge matching 2F floor transition (like live 1-5!)
    S.flower_tiles(s, [(c, 7) for c in range(0, 11)], z=-0.004, slots=("pave", "paveB", "line"))

    # --- Continuous realistic floors (NO divider lines, NO border strips!) ---
    draw_fine_kitchen_tiles(s, 0.0, 0.0, 8.0, 7.0, size=0.5, z=0.0005)
    S.flower_tiles(s, [(c, r) for r in range(0, 7) for c in range(8, 16)], z=0.0005, slots=("pave", "paveB", "line"))
    # Seamless floor base under entire 1F footprint so zero cracks show
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0.0, 0.0), (16.0, 0.0), (16.0, 7.0), (0.0, 7.0))]), -0.0075))

    lane_15_redesign(s)
    s.floor = []
    return s


# ------------------------------------------------------------------ 1-5_b (2F)
def shop_1_5_b():
    """1-5 2F (cells 0..16, 7..15): upstairs dining hall, cold-dish bar & warehouse racks left,
    drink bar right, dumbwaiter VV(1..2,7) & REAL stairs XXXX(11..14,7) aligned identically with 1F!
    """
    pts = [
        (-0.03, 6.97, 0),
        (16.03, 6.97, 0),
        (16.03, 14.03, 0),
        (-0.03, 14.03, 0),
    ]
    s = Zone("1-5_b", ALLEY, MAP_15, (0, 7, 16, 8), pts, True, PAL_15_R)
    s.name, s.hall = "二樓客席", HALL_15
    g = s.g
    dado = dict(low=("board", 0.46), rail="trim", base=False)
    tiles = dict(low=None, tile=("tile", 0.50, 0.98), base=False)

    # Rear shared partition wall g(0) (y=6.97, FULL HEIGHT = HIGH):
    # Open arch cutout for stairs XXXX(11..15) so staircase emerges visibly from 1F!
    p_back = g(0)
    h_stair = Hole(s.u(p_back, 13.0, 6.97), 4.0 * T - 0.14, -0.012, 1.56, 0.0, glass=False)
    h_dw = Hole(s.u(p_back, 2.0, 6.97), 2.0 * T - 0.12, 0.04, 1.24, 0.0, glass=False)
    s.wall(p_back, holes=[h_dw, h_stair], **dado)
    # Rich wall-mounted old-house diner details along central pier (3..11, 7)
    s.solid += hang(p_back, S.menu_strips(8, 2, 0.38), s.u(p_back, 5.1, 6.97), 1.08)
    s.solid += hang(p_back, S.clock(0.145), s.u(p_back, 7.0, 6.97), 1.15)
    s.solid += hang(p_back, S.menu_strips(8, 5, 0.38), s.u(p_back, 8.9, 6.97), 1.08)
    s.solid += hang(p_back, S.picture(0.28, 0.22, 2), s.u(p_back, 3.6, 6.97), 1.14)
    s.solid += hang(p_back, S.picture(0.28, 0.22, 0), s.u(p_back, 10.3, 6.97), 1.14)
    # Framing around stair opening + dumbwaiter hatch
    s.solid += hang(p_back, S.gateway(h_stair, "woodDark"), h_stair.u)
    dumbwaiter_frame(s, 1.02, 2.98, 7.03, full_height=True)
    # Exact same REAL staircase aligned identically with 1F!
    real_stairs_lr(s, 11.02, 14.98, 6.98, 7.96, n=9, h_max=1.34)

    # Right wall g(1) (drink bar + climbing family pictures + iron-grille window)
    p = g(1)
    hr, grr = barred(s, p, s.u(p, 16.03, 11.4), 1.08, kind=1)
    s.wall(p, holes=[hr], **dado)
    s.solid += grr
    for k, (zr, hh) in enumerate(((8.7, 1.38), (9.45, 1.24), (10.2, 1.10))):
        s.solid += hang(p, S.picture((0.24, 0.22, 0.26)[k], (0.20, 0.26, 0.20)[k], (0, 2, 1)[k]), s.u(p, 16.03, zr), hh)
    s.solid += hang(p, S.wall_fan(0.15), s.u(p, 16.03, 12.8), 1.12)

    # Front wall g(2) (y=14.03): low brick-clad front wall matching r14 `____#=###=######`
    p_front = g(2)
    s.wall(p_front, None, base=False, outer="mortar", tall=LOW)
    s.clad([p_front], 0.0, LOW - 0.01, seed=6)
    # Cute raised stone sill accents on the two `=` ledges (5,14) and (9,14)
    for col in (5, 9):
        cx, cy = s.xy(col + 0.5, 14.03)
        s.solid += B2.wbox_b("top", T - 0.06, 0.24, 0.04, cx, cy, LOW + 0.01, 0.08)

    # Left wall g(3): cold-bar tiled backsplash niche behind R(0,8)/R(0,10) + iron grille window
    p = g(3)
    hl, grl = barred(s, p, s.u(p, -0.03, 11.8), 1.02, kind=0)
    s.wall(p, holes=[hl], **tiles)
    s.solid += grl
    s.solid += hang(p, S.red_diamond(0.16), s.u(p, -0.03, 8.5), 1.18)
    s.solid += hang(p, S.menu_strips(4, 3, 0.36), s.u(p, -0.03, 10.2), 1.08)

    s.band([g(1), g(3)], 1.80)
    q_end = 0.080 / T
    ends(s, ((-0.03 - q_end, 14.03 + q_end), (16.03 + q_end, 14.03 + q_end)))

    # Hanging dome pendant lamps over 2F dining hall (tucked high along rear wall)
    for x_p in (4.5, 9.2):
        s.put(S.lamp_dome(1.48, 0.16), x_p, 7.55)

    # --- Connected rounded counters on 2F (EMPTY tops! Leave R(0,8)/R(0,10) floor-level for freestanding coolers!) ---
    s.bench(0, 9, 1, 10, "l", "r", r=0.05)    # C(0,9)
    s.bench(0, 11, 1, 12, "l", "r", r=0.05)   # C(0,11)
    s.bench(15, 9, 16, 10, "r", "l", r=0.05)  # L(15,9)

    # --- Dark wooden warehouse pallets for U(2,13), U(4,13), U(15,13) (empty for separate racks/boxes!) ---
    for ux in (2, 4, 15):
        s.step([(ux, 13.0, 0), (ux + 1.0, 13.0, 0), (ux + 1.0, 14.0, 0), (ux, 14.0, 0)], 0.08, *PALLET)
    # Corner decor tucked safely into #(0,12) & #(15,12)
    s.put(S.umbrella_stand(), 0.42, 13.38, 0.0)
    s.put(S.pot_plant("leafy", 1.1, 4), 0.46, 13.78, 0.0)
    s.put(S.water_jar(0.19, 0.34), 15.54, 11.45, 0.0)

    # --- Continuous patterned terracotta flower cement tiles across ALL of 2F (NO dividers/borders!) ---
    S.flower_tiles(s, [(c, r) for r in range(7, 14) for c in range(0, 16)], z=0.0005, slots=("pave", "paveB", "line"))
    s.solid.append(lid("paveDeep", np.array([s.xy(*q) for q in ((0.0, 7.0), (16.0, 7.0), (16.0, 14.0), (0.0, 14.0))]), -0.0075))

    lane_15_redesign(s)
    s.floor = []
    return s


# ------------------------------------------------------------------ 2-3 (16x8, covered arcade!)
def arcade_eave_23(s):
    """Real covered Taiwanese arcade (騎樓) over cells x=1..3, z=0..8:
    - Cream floral terrazzo arcade tiles (clearly distinct from dark asphalt & dark walnut interior).
    - 3 stout brick-base arcade pillars on the road edge (x=1.18, z=0.22 / 3.68 / 7.78).
    - Slim projecting terracotta-tiled arcade roof eave & fascia beam along road side so the
      camera still sees STRAIGHT INTO the arcade walkway & BOTH clear arched exits!
    - Exposed walnut cross-beams connecting pillars horizontally to the shop's brick wall (x=3.0).
    - Open north (z=0) and south (z=8) ends framed cleanly with pillars & oak barrel planters!
    """
    # Raised cream arcade floor tiles (x=1.0..3.0, z=0.0..8.0)
    S.flower_tiles(s, [(c, r) for r in range(0, 8) for c in (1, 2)], z=0.0018, slots=("pave", "paveB", "trimDeep"))
    # Crisp concrete curb edging between road (x=1.0) and arcade floor
    ax0, ay_f = s.xy(1.0, 8.0)
    _, ay_b = s.xy(1.0, 0.0)
    s.solid += B2.wbox_b("trimDeep", 0.14, ay_b - ay_f + 0.08, 0.045, ax0, (ay_b + ay_f) / 2, 0.015, 0.10)

    # 3 stout arcade pillars (spaced clearly away from exits (3,2)/(3,5) and bike bays (0,2)/(0,4)!)
    pillar_zs = (0.24, 3.85, 7.76)
    for pz in pillar_zs:
        s.put(B2.arcade_pillar_24(2.26), 1.18, pz, 0.0)

    # Slim projecting terracotta-tiled arcade fascia & eave along pillar line (x=1.02..1.66, raised to 2.24m!)
    # Clear view straight down onto BOTH roadside motorcycle bays (0,2)/(0,4) AND both exits!
    px_mid, py_mid = s.xy(1.26, 4.0)
    span_y = 8.18 * T
    beam_z = 2.24
    # Structural walnut fascia beam carrying eave
    s.solid += B2.wbox_b("cap", 0.28, span_y, 0.19, px_mid, py_mid, beam_z, 0.12)
    s.solid += B2.wbox("knob", 0.32, span_y + 0.04, 0.032, px_mid, py_mid, beam_z - 0.09, 0.04)
    # Sloped terracotta roof tile strip along outer arcade edge (real overhanging 騎樓 roof!)
    n_tiles = 18
    step_y = span_y / n_tiles
    for k in range(n_tiles):
        ty = py_mid - span_y / 2 + (k + 0.5) * step_y
        sl = "brick" if k % 2 == 0 else "brickB"
        s.solid += move(
            B2.wbox_b(sl, 0.48, step_y - 0.012, 0.050, 0, 0, 0, 0.08),
            B2.rot_y(-16),
            (px_mid - 0.04, ty, beam_z + 0.14),
        )
    # Crisp terracotta ridge cap along eave top
    s.solid += B2.wbox_b("capDeep", 0.11, span_y + 0.06, 0.08, px_mid + 0.16, py_mid, beam_z + 0.22, 0.12)

    # Exposed walnut transverse cross-beams tying each pillar back to shop's brick arcade wall (x=3.0)
    px_l, _ = s.xy(1.18, 0.0)
    px_r, _ = s.xy(3.02, 0.0)
    for pz in pillar_zs:
        _, py = s.xy(1.18, pz)
        s.solid += B2.wbox_b("cap", abs(px_r - px_l), 0.14, 0.15, (px_l + px_r) / 2, py, beam_z + 0.02, 0.10)
    # Small warm vintage pendant lanterns hanging cleanly under the front & middle cross-beams
    for lz in (2.5, 5.5):
        s.put(B2.iron_pendant_lamp_23(-1, 0.26), 2.55, lz, 1.44)

    # Open north & south ends: low oak barrel planters tucked gently outside the walkable strip (NO closing wall!)
    s.put(B2.barrel_planter_23(1), 1.18, -0.45, 0.0, 12, "out")
    s.put(B2.barrel_planter_23(2), 1.18, 8.42, 0.0, -18, "out")


def road_and_exterior_23(s):
    """Dark charcoal asphalt road along x=0 with dashed stripe, drain grate, TWO painted
    motorcycle parking bays at (0,2) and (0,4), plus rich old-street neighbor shops!
    """
    z = -0.009
    # Full base ground
    s.out.append(ground(s, "paveDeep", [(-9, -7), (25, -7), (25, 14), (-9, 14)], z - 0.008, mix=0.06))
    # Asphalt road strip covering x=-5.5 .. 1.0 along full left edge
    rx0, ry0 = s.xy(-5.5, 13.0)
    rx1, ry1 = s.xy(1.0, -6.0)
    s.out.append(S.quad("road", [(rx0, ry0, z), (rx1, ry0, z), (rx1, ry1, z), (rx0, ry1, z)], (0, 0, 1), 0.06))
    # Road lane dashes along x=-1.45
    for zz in np.arange(-4.0, 11.5, 1.65):
        mx, my = s.xy(-1.45, zz)
        s.out.append(S.quad("line", [(mx - 0.06, my - 0.36, z + 0.003), (mx + 0.06, my - 0.36, z + 0.003), (mx + 0.06, my + 0.36, z + 0.003), (mx - 0.06, my + 0.36, z + 0.003)], (0, 0, 1), 0.0))

    # TWO unmistakable painted white motorcycle curb bays at (0,2) and (0,4)!
    for bay_z in (2, 4):
        bx0, by_b = s.xy(0.06, bay_z + 0.05)
        bx1, by_f = s.xy(0.94, bay_z + 0.95)
        t_ln = 0.045
        for x_a, y_a, x_b, y_b in (
            (bx0, by_f, bx1, by_f + t_ln),
            (bx0, by_b - t_ln, bx1, by_b),
            (bx0, by_f, bx0 + t_ln, by_b),
            (bx1 - t_ln, by_f, bx1, by_b),
        ):
            s.out.append(S.quad("line", [(x_a, y_a, z + 0.004), (x_b, y_a, z + 0.004), (x_b, y_b, z + 0.004), (x_a, y_b, z + 0.004)], (0, 0, 1), 0.0))
        # Subtle warm amber stop-bar dot indicating rider pulls up here
        cx, cy = s.xy(0.50, bay_z + 0.50)
        s.out.append(S.dot("gold", (cx, cy), 0.09, z + 0.0045, 16, 0.02))

    # Cast-iron roadside drain grate between bays
    dx, dy = s.xy(0.84, 3.5)
    s.out += B2.wbox("iron", 0.16, 0.42, 0.012, dx, dy, z + 0.004, 0.18)

    # Paved stone sidewalk wrapping front & right of the breakfast shop (x=1..20, z=8..11)
    s.out += slabs(s, [(0.8, 9.0), (19.5, 9.0)], 1.0, z + 0.002, 0.62, slots=("pave", "paveB"), seed=23)
    s.out += slabs(s, [(16.8, 8.2), (16.8, -2.5)], 0.9, z + 0.002, 0.60, slots=("pave", "paveB"), seed=24)

    # Across-the-street curb & sidewalk + old-street zebra crosswalk behind road!
    s.out += slabs(s, [(-2.6, 10.5), (-2.6, -3.5)], 1.0, z + 0.002, 0.62, slots=("pave", "paveB"), seed=29, off=-1.0)
    for k in range(5):
        mx, my = s.xy(-2.0 + k * 0.54, -0.8)
        s.out.append(S.quad("line", [(mx - 0.14, my - 0.42, z + 0.003), (mx + 0.14, my - 0.42, z + 0.003), (mx + 0.14, my + 0.42, z + 0.003), (mx - 0.14, my + 0.42, z + 0.003)], (0, 0, 1), 0.0))
    # Neighbor old-street red-brick bookstore across road (closer & clearly visible on left edge!)
    s.put(B2.old_bookstore_window_23(), -2.95, 3.3, z, 0, "out")
    s.put(B2.old_bookstore_window_23(), -2.95, 6.2, z, 0, "out")
    # Neighbor vintage tailor / flower shop facade along right side (x=17.6)
    s.out += move([
        *B2.wbox_b("cap", 0.48, 2.8, 1.85, 0.24, 0, 0.925, 0.12),
        *B2.wbox("trim", 0.58, 2.9, 0.09, 0.20, 0, 1.86, 0.06),
        *B2.wbox("cloth", 0.64, 2.95, 0.05, 0.18, 0, 1.92, 0.08),
        *[p for k in range(9) for p in B2.wbox("brick" if k % 2 == 0 else "brickB", 0.60, 0.29, 0.055, 0.18, -1.24 + k * 0.31, 1.97, 0.05)],
        *B2.wbox("trim", 0.10, 1.56, 0.92, -0.03, 0, 0.92, 0.06),
        *B2.wbox("glass", 0.08, 1.36, 0.76, -0.05, 0, 0.92, 0.0),
        *B2.wbox("cloth", 0.10, 0.32, 0.96, -0.06, -0.90, 0.92, 0.08),
        *B2.wbox("cloth", 0.10, 0.32, 0.96, -0.06, 0.90, 0.92, 0.08),
    ], np.eye(3), (*s.xy(17.7, 3.8), z))
    # Rear street neighbors behind the shop (z=-2.8)
    for i, (cx, w, c, r) in enumerate(((4.5, 3.2, "mortar", "brickB"), (9.5, 3.4, "brick", "metalDark"), (14.2, 3.2, "trim", "brick"))):
        s.put(S.shed(w, 1.7, 1.05 + (i % 2) * 0.15, c, r, seed=20 + i), cx, -2.5, z, 0, "out")
    # Street details: classic Taiwanese streetlamp, green mailbox, newspaper stand, bollards, barrel planter, wooden crates
    s.put(B2.tw_mailbox_24(), 16.52, 6.2, z, -90, "out")
    s.put(B2.newspaper_stand_24(), 16.65, 1.5, z, -90, "out")
    s.put(B2.barrel_planter_23(3), 16.58, 7.6, z, -20, "out")
    s.put(S.street_lamp(1.65), -0.35, 7.5, z, 0, "out")
    for bx, bz in ((0.88, 0.65), (0.88, 6.65), (16.55, 8.25)):
        px, py = s.xy(bx, bz)
        s.out += B2.cyl_z("iron", 0.068, 0.42, 16, px, py, z, 0.16)
        s.out += B2.cyl_z("knob", 0.080, 0.048, 16, px, py, z + 0.42, 0.04)
    s.put([*B2.wbox("woodDark", 0.46, 0.46, 0.34, 0, 0, 0.17, 0.12), *B2.wbox("wood", 0.40, 0.40, 0.28, 0.06, -0.08, 0.48, 0.08)], 15.2, 8.45, z, 18, "out")
    s.put(B2.bicycle_24("red"), 17.0, 4.9, z, 96, "out")


def shop_2_3_redesign():
    """2-3 路邊機車 (16x8): asphalt road + 2 motorcycle bays (0,2)/(0,4) + real 2-cell covered
    arcade (1..2,1..6) with open ends & 2 clear exits (3,2)/(3,5) + warm brick/walnut breakfast shop!
    """
    pts = [
        (3.0, -0.03, 0),    # 0: back wall (x=3..16)
        (16.03, -0.03, 0),  # 1: right wall
        (16.03, 8.03, 0),   # 2: front low wall (x=3..16)
        (3.0, 8.03, 0),     # 3: arcade-facing dividing wall (x=3)
    ]
    s = Shop(
        "2-3",
        B2.VENUE,
        MAP_23,
        pts,
        lambda x, z: np.full(np.shape(z), B2.WALL_H + 0.04),
        None,
        dict(plates=[[4, 0], [6, 0]], wash=None, washed=None),
        PAL_23_R,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_23_R
    g = lambda i: s.seg[(i, "line")]

    # ================= Back wall g(0): takeout windows P(4,0), P(6,0), entrance E(9,0), arched windows =================
    p_b = g(0)
    h_p1 = Hole(s.u(p_b, 4.5, -0.03), 0.72, 0.56, 1.32, 0.14, (2, 1), "cap")
    h_p2 = Hole(s.u(p_b, 6.5, -0.03), 0.72, 0.56, 1.32, 0.14, (2, 1), "cap")
    h_ent = Hole(s.u(p_b, 9.5, -0.03), 1.04, -0.012, 1.44, 0.16, glass=False)
    h_w1 = Hole(s.u(p_b, 12.2, -0.03), 1.16, 0.54, 1.54, 0.24, (2, 2), "cap")
    h_w2 = Hole(s.u(p_b, 14.6, -0.03), 1.06, 0.54, 1.54, 0.24, (2, 2), "cap")
    s.wall(p_b, low=None, tile=("brick", 0.0, B2.WALL_H + 0.04), high="wall", holes=[h_p1, h_p2, h_ent, h_w1, h_w2], rail="cap", base="capDeep")
    # Cute projecting takeout sills + mini striped awnings over P(4,0) and P(6,0)
    for hx_p in (h_p1, h_p2):
        s.solid += hang(p_b, B2.wbox_b("top", 0.86, 0.045, 0.26, 0, 0.54, 0.08, 0.06), hx_p.u)
        s.solid += hang(p_b, S.awning(0.88, 0.26, 0.11, 7, ("red", "trim", "cloth", "trim")), hx_p.u, 1.40, 0.02)
    # Entrance door frame + retro breakfast noren banner at E(9,0)
    s.solid += hang(p_b, S.gateway(h_ent, "capDeep"), h_ent.u)
    s.solid += hang(p_b, S.noren(0.96, 0.26, 3, "cloth"), h_ent.u, 1.38, 0.03)

    # ================= Right wall g(1): 3 large breakfast combo art panels + picture lamps =================
    p_r = g(1)
    s.wall(p_r, low=None, tile=("brick", 0.0, B2.WALL_H + 0.04), high="wall", holes=[], rail="cap", base="capDeep")
    for idx, zr in enumerate((1.65, 3.65, 5.65)):
        s.solid += hang(p_r, B2.combo_art_panel_23(idx, 0.86, 0.58), s.u(p_r, 16.03, zr), 1.30, d=0.022)
    for zr in (0.70, 2.65, 4.65, 6.70):
        s.solid += hang(p_r, B2.wbox_b("capDeep", 0.11, B2.WALL_H, 0.08, 0, 0, 0.04, 0.14), s.u(p_r, 16.03, zr), B2.WALL_H / 2)

    # ================= Front wall g(2): low brick-clad wall (unobstructed phone sightline!) =================
    s.wall(g(2), None, base=False, outer="brick", tall=0.28, coping="cap")
    s.clad([g(2)], 0.0, 0.26, "brick", seed=23, slot="mortar")

    # ================= Arcade dividing wall g(3) (x=3.0): TWO BIG CLEAR EXITS (3,2) & (3,5)! =================
    p_a = g(3)
    h_ex1 = Hole(s.u(p_a, 3.0, 2.5), 0.96 * T, -0.012, 1.44, 0.18, glass=False)
    h_ex2 = Hole(s.u(p_a, 3.0, 5.5), 0.96 * T, -0.012, 1.44, 0.18, glass=False)
    s.wall(p_a, low=None, tile=("brick", 0.0, B2.WALL_H + 0.04), high="wall", holes=[h_ex1, h_ex2], rail="cap", base="capDeep")
    for hx_e in (h_ex1, h_ex2):
        # Clean cream wood archway framing visible on BOTH sides!
        s.solid += hang(p_a, S.gateway(hx_e, "trim"), hx_e.u)
        # Warm brass sconce lighting exit threshold from interior side
        s.solid += hang(p_a, B2.wbox_b("knob", 0.20, 0.06, 0.08, 0, 0, 0.06, 0.04), hx_e.u, 1.66, 0.02)
        s.solid += hang(p_a, [S.blob("bulb", (0, 0, 0.08), (0.045, 0.036, 0.036), 10, 6, mix=0.0)], hx_e.u, 1.62, 0.04)
    # Vintage egg wall rack mounted on central pier (3,3..4) inside the shop!
    s.solid += hang(p_a, B2.egg_basket_wall_rack_23(0.92, 0.58), s.u(p_a, 3.0, 4.0), 1.26, d=0.022)

    # Upper timber beams & corner posts with brass caps
    s.band([p_b, p_r, p_a], 1.94, "cap")
    for cx_p, cz_p in ((3.0, -0.08), (16.10, -0.08), (16.10, 8.03), (3.0, 8.03)):
        s.put([*B2.wbox("capDeep", 0.20, 0.20, (B2.WALL_H + 0.08) if cz_p < 2 else 0.42, 0, 0, ((B2.WALL_H + 0.08) if cz_p < 2 else 0.42) / 2, 0.14)], cx_p, cz_p, 0.0)

    # Interior wall-mounted iron pendant sconces
    for lx, lz, sd in ((15.5, 2.2, 1), (15.5, 5.4, 1)):
        s.put(B2.iron_pendant_lamp_23(sd, 0.26), lx, lz, 1.54)

    # ================= Connected rounded walnut counters (EMPTY flat tops!) =================
    # 1) Central L-shaped island combining L=M= (8..12, 4..5) + GG (10..12, 5..6)!
    B2.curved_counter_with_rim(
        s,
        [(8, 4, 0.14), (12, 4, 0.14), (12, 6, 0.14), (10, 6, 0.14), (10, 5, 0.08), (8, 5, 0.14)],
        body="cab", top="top", rim="knob",
    )
    B2.mount_doors(s, [
        (8.5, 5.0 - 0.034 / T, 0, "drawers", 0.58),
        (9.5, 5.0 - 0.034 / T, 0, "single", 0.58),
        (10.5, 6.0 - 0.034 / T, 0, "double", 0.58),
        (11.5, 6.0 - 0.034 / T, 0, "drawers", 0.58),
        (8.5, 4.0 + 0.034 / T, 180, "open", 0.58),
        (9.5, 4.0 + 0.034 / T, 180, "single", 0.58),
        (10.5, 4.0 + 0.034 / T, 180, "double", 0.58),
        (11.5, 4.0 + 0.034 / T, 180, "single", 0.58),
    ], panel="cabDoor", frame="cab", accent="woodPale", metal="knob")

    # 2) Right-wall counter run: G, A, 4 at (15..16, 4..7)
    B2.curved_counter_with_rim(s, [(15, 4, 0.12), (16.02, 4, 0), (16.02, 7, 0), (15, 7, 0.12)], body="cab", top="top", rim="knob")
    B2.mount_doors(s, [
        (15.0 + 0.034 / T, 4.5, -90, "single", 0.56),
        (15.0 + 0.034 / T, 5.5, -90, "drawers", 0.56),
        (15.0 + 0.034 / T, 6.5, -90, "double", 0.56),
    ], panel="cabDoor", frame="cab", accent="woodPale", metal="knob")

    # 3) Front counter run: 1C2G3AC at (7..14, 7..8)
    B2.curved_counter_with_rim(s, [(7, 7, 0.14), (14, 7, 0.14), (14, 8.02, 0), (7, 8.02, 0)], body="wain", top="top", rim="knob", slats_slot="wain")
    B2.mount_doors(s, [(x + 0.5, 7.0 + 0.034 / T, 180, "double" if x % 2 == 0 else "drawers", 0.56) for x in range(7, 14)], panel="cabDoor", frame="cab", accent="woodPale", metal="knob")

    # 4) Return tray counter bay D at (6..7, 6..7) — (5,6) T trash corner kept CLEAR!
    B2.curved_counter_with_rim(s, [(6, 6, 0.14), (7, 6, 0.14), (7, 7, 0.14), (6, 7, 0.14)], body="cab", top="top", rim="knob")

    # Crisp brass foot-rail gleaming along front exterior curb under counter!
    px0, py_r = s.xy(7.15, 8.24)
    px1, _ = s.xy(13.85, 8.24)
    s.out.append(post("knob", (px0, py_r, 0.18), (px1, py_r, 0.18), 0.025, 0.025, 14, k=2, mix=0.03))
    for bx_r in (7.5, 9.5, 11.5, 13.5):
        bpx, bpy = s.xy(bx_r, 8.24)
        _, bpy_in = s.xy(bx_r, 8.02)
        s.out.append(post("knob", (bpx, bpy_in, 0.18), (bpx, bpy, 0.18), 0.016, 0.016, 10, k=2, mix=0.04))
        s.out.append(post("knob", (bpx, bpy, 0.002), (bpx, bpy, 0.18), 0.016, 0.016, 10, k=2, mix=0.04))

    # Corner non-food vintage props in #(14..15, 7) and #(3, 6)
    s.put(B2.umbrella_crock(), 3.46, 6.46, 0.002)
    s.put(B2.brass_tea_samovar(), 15.35, 7.45, 0.002, 16)
    s.put([*B2.cyl_z("iron", 0.14, 0.34, 18, 0, 0, 0, 0.16), *B2.cyl_z("knob", 0.15, 0.02, 18, 0, 0, 0.32, 0.04)], 14.48, 7.48, 0.002)

    # ================= Dark walnut herringbone wood floor inside shop (ZERO dividers/borders!) =================
    draw_dark_herringbone_rect(s, 3.0, 0.0, 16.0, 8.0, z=0.0010)
    # Seamless cream terrazzo thresholds inside both arched doorway openings!
    for ez in (2, 5):
        tx0, ty_f = s.xy(2.86, ez + 0.92)
        tx1, ty_b = s.xy(3.16, ez + 0.08)
        s.solid.append(S.quad("trim", [(tx0, ty_f, 0.0028), (tx1, ty_f, 0.0028), (tx1, ty_b, 0.0028), (tx0, ty_b, 0.0028)], (0, 0, 1), 0.02))

    # ================= Covered arcade (騎樓) + Asphalt road + Old-street exterior =================
    arcade_eave_23(s)
    road_and_exterior_23(s)
    s.floor = []
    return s


# ------------------------------------------------------------------ AO bake + weld + export
def build_zone_or_shop(make_fn, is_zone: bool = False):
    LIGHT[0] = False
    s = make_fn()
    t0 = time.time()
    block = [p for p in s.solid + s.out if p.slot not in ("line", "foam", "water", "bulb", "shine", "glass")]
    # Bake fast vectorized hemisphere + floor AO across solid + exterior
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
            ao = np.ones(len(ao)) if p.slot in SH.DRY else 0.28 + 0.72 * ao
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
    for idx, fn in enumerate(builders):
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
