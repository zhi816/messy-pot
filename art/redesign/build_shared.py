"""Build Batch 1 shared redesign models: tables/chairs, wares, and equipment.

Outputs (detailed high-poly versions — no tri cap yet, per review instructions):
  assets/glb/redesign/tables.glb + tables.json
  assets/glb/redesign/wares.glb + wares.json
  assets/glb/redesign/equipment.glb + equipment.json

Run:
  uv run --offline --with numpy python3 art/redesign/build_shared.py
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from geo import (
    CHAIR_TOP,
    PLATE_DIAMETER,
    TABLE_TOP,
    TILE,
    TOP,
    Part,
    arc_pts,
    bake_ao_fast,
    banded_lathe,
    bevel_box,
    bounds,
    capsule,
    catmull_rom,
    cylinder,
    grid_mesh,
    ground,
    lathe,
    pipe,
    poly_prism,
    quad,
    recolor,
    sphere,
    torus,
    write_bundle,
    xform,
)
from palettes import shared_book

OUT_DIR = Path(__file__).resolve().parents[2] / "assets" / "glb" / "redesign"


# ─────────────────────── SMALL HELPERS ───────────────────────


def _digit_relief(digit: str, slot: str = "cream", h: float = 0.008, scale: float = 1.0) -> list[Part]:
    """Simple crisp raised geometric numeral (1, 2, 4, 6) facing +Y, no textures/fonts needed."""
    strokes: dict[str, list[tuple[float, float, float, float]]] = {
        # (cx, cz, sx, sz) in normalized space around 0
        "1": [(0.0, 0.0, 0.24, 0.88), (-0.12, -0.32, 0.26, 0.20), (0.0, 0.40, 0.56, 0.16)],
        "2": [
            (0.0, -0.36, 0.58, 0.18),
            (0.20, -0.18, 0.18, 0.34),
            (0.0, 0.0, 0.58, 0.18),
            (-0.20, 0.18, 0.18, 0.34),
            (0.0, 0.36, 0.62, 0.18),
        ],
        "4": [
            (-0.20, -0.14, 0.18, 0.52),
            (0.18, 0.0, 0.18, 0.88),
            (0.0, 0.06, 0.60, 0.18),
        ],
        "6": [
            (0.0, -0.36, 0.56, 0.17),
            (-0.20, 0.0, 0.18, 0.82),
            (0.0, 0.0, 0.56, 0.17),
            (0.20, 0.18, 0.18, 0.44),
            (0.0, 0.36, 0.56, 0.17),
        ],
    }
    parts = []
    for cx, cz, sx, sz in strokes[digit]:
        parts.append(bevel_box(slot, sx * scale, h, sz * scale, r=0.012 * scale, segs=2, c=(cx * scale, h / 2, cz * scale)))
    return parts


def _badge_plate(digit: str, bg: str = "indigo", fg: str = "cream", r: float = 0.072, y: float = TABLE_TOP + 0.002) -> list[Part]:
    return [
        cylinder(bg, r, 0.009, bevel=0.003, segs=28, c=(0, y, 0)),
        *xform(_digit_relief(digit, fg, h=0.007, scale=r * 1.15), t=(0, y + 0.0075, 0)),
    ]


def _make_chair(wood: str, wood_dark: str, cushion: str | None = None, back_h: float = 0.42, style: str = "diner") -> list[Part]:
    """Chunky rounded Taiwanese diner chair/stool, seat top exactly at CHAIR_TOP (0.20 m), facing +Z."""
    parts: list[Part] = []
    sw, sd = (0.31, 0.31) if style != "stool" else (0.27, 0.27)
    seat_thick = 0.042
    # Seat
    if style == "stool":
        parts.append(cylinder(wood, 0.148, seat_thick, bevel=0.012, segs=28, c=(0, CHAIR_TOP - seat_thick, 0)))
        if cushion:
            parts.append(cylinder(cushion, 0.125, 0.018, bevel=0.008, segs=24, c=(0, CHAIR_TOP - 0.004, 0)))
        # 4 splayed round legs + cross stretchers
        for sx in (-1, 1):
            for sz in (-1, 1):
                p0 = (sx * 0.105, 0.0, sz * 0.105)
                p1 = (sx * 0.08, CHAIR_TOP - seat_thick + 0.01, sz * 0.08)
                parts.append(pipe(wood_dark, [p0, p1], [0.019, 0.023], segs=12))
        parts.append(torus(wood_dark, 0.095, 0.011, segs=24, tube_segs=10, c=(0, 0.075, 0)))
    else:
        parts.append(bevel_box(wood, sw, seat_thick, sd, r=0.014, segs=3, c=(0, CHAIR_TOP - seat_thick / 2, 0)))
        if cushion:
            parts.append(bevel_box(cushion, sw - 0.04, 0.022, sd - 0.04, r=0.01, segs=3, c=(0, CHAIR_TOP + 0.004, 0.006)))
        # 4 sturdy chamfered legs
        for sx in (-1, 1):
            for sz in (-1, 1):
                lx, lz = sx * (sw / 2 - 0.036), sz * (sd / 2 - 0.036)
                parts.append(pipe(wood_dark, [(lx * 1.08, 0.0, lz * 1.08), (lx, CHAIR_TOP - 0.02, lz)], [0.020, 0.024], segs=12))
        # Side rungs
        for sz in (-1, 1):
            parts.append(pipe(wood_dark, [(-0.115, 0.068, sz * 0.115), (0.115, 0.068, sz * 0.115)], 0.010, segs=10))
        # Rounded backrest on -Z edge
        for sx in (-1, 1):
            parts.append(pipe(wood_dark, [(sx * 0.115, CHAIR_TOP - 0.01, -0.12), (sx * 0.115, back_h, -0.145)], [0.020, 0.018], segs=12))
        parts.append(bevel_box(wood, sw - 0.02, 0.095, 0.032, r=0.012, segs=3, c=(0, back_h - 0.045, -0.142)))
        parts.append(bevel_box(wood_dark, sw - 0.10, 0.026, 0.022, r=0.008, segs=2, c=(0, CHAIR_TOP + 0.095, -0.132)))
    return bake_ao_fast(ground(parts, 0.0), floor_y=0.0, strength=0.35)


# ─────────────────────── TABLES & CHAIRS ───────────────────────


def build_tables() -> dict[str, list[Part]]:
    out: dict[str, list[Part]] = {}

    # 1P Solo table: 1x1 light honey-birch, pedestal + flared base, crisp badge "1"
    solo: list[Part] = [
        bevel_box("woodPale", 0.56, 0.048, 0.56, r=0.020, segs=3, c=(0, TABLE_TOP - 0.024, 0)),
        bevel_box("woodLight", 0.48, 0.032, 0.48, r=0.012, segs=2, c=(0, TABLE_TOP - 0.06, 0)),
        # Tapered central pedestal + warm splayed base
        cylinder("woodLight", 0.072, TABLE_TOP - 0.08, r_top=0.058, bevel=0.01, segs=24, c=(0, 0.03, 0)),
        cylinder("woodMid", 0.21, 0.036, r_top=0.14, bevel=0.012, segs=28, c=(0, 0.0, 0)),
        # Brass edge trim pin accent
        torus("gold", 0.062, 0.007, segs=24, tube_segs=8, c=(0, 0.045, 0)),
        *_badge_plate("1", bg="teal", fg="cream", r=0.072),
    ]
    out["table_solo"] = bake_ao_fast(ground(solo), floor_y=0.0, strength=0.34)
    out["chair_solo"] = _make_chair("woodPale", "woodLight", cushion="cream", back_h=0.39)

    # 2P Round/soft-square table: 1x1 warm medium oak, round tabletop (clearly distinct shape & tone vs solo!)
    t2: list[Part] = [
        cylinder("woodLight", 0.345, 0.048, bevel=0.016, segs=40, c=(0, TABLE_TOP - 0.048, 0)),
        cylinder("woodMid", 0.305, 0.026, bevel=0.008, segs=32, c=(0, TABLE_TOP - 0.070, 0)),
        torus("woodDark", 0.338, 0.009, segs=40, tube_segs=10, c=(0, TABLE_TOP - 0.028, 0)),
        # 4 splayed wooden legs
        *[
            pipe("woodMid", [(sx * 0.21, 0.0, sz * 0.21), (sx * 0.16, TABLE_TOP - 0.05, sz * 0.16)], [0.026, 0.030], segs=12)
            for sx in (-1, 1)
            for sz in (-1, 1)
        ],
        torus("woodDark", 0.18, 0.013, segs=28, tube_segs=10, c=(0, 0.10, 0)),
        *_badge_plate("2", bg="amber", fg="cream", r=0.076),
    ]
    out["table_round_2"] = bake_ao_fast(ground(t2), floor_y=0.0, strength=0.36)
    out["chair_2"] = _make_chair("woodLight", "woodMid", cushion="sage", back_h=0.41)

    # 4P Long table: 2x1 rich dark walnut, solid trestle legs, badge "4"
    w4, d4 = TILE * 2 - 0.14, 0.62
    t4: list[Part] = [
        bevel_box("woodMid", w4, 0.052, d4, r=0.020, segs=3, c=(0, TABLE_TOP - 0.026, 0)),
        bevel_box("woodDark", w4 - 0.12, 0.040, d4 - 0.12, r=0.012, segs=2, c=(0, TABLE_TOP - 0.068, 0)),
        # Subtle plank groove bevel strips along top length
        bevel_box("woodDark", w4 - 0.04, 0.006, 0.012, r=0.002, segs=1, c=(0, TABLE_TOP - 0.001, -0.10)),
        bevel_box("woodDark", w4 - 0.04, 0.006, 0.012, r=0.002, segs=1, c=(0, TABLE_TOP - 0.001, 0.10)),
        # Twin trestle end frames
        *[
            xform(
                [
                    bevel_box("woodDark", 0.062, TABLE_TOP - 0.05, 0.062, r=0.012, segs=2, c=(0, (TABLE_TOP - 0.05) / 2, -0.20)),
                    bevel_box("woodDark", 0.062, TABLE_TOP - 0.05, 0.062, r=0.012, segs=2, c=(0, (TABLE_TOP - 0.05) / 2, 0.20)),
                    bevel_box("woodDark", 0.052, 0.046, 0.44, r=0.010, segs=2, c=(0, 0.095, 0)),
                ],
                t=(sx * (w4 / 2 - 0.14), 0.0, 0.0),
            )
            for sx in (-1, 1)
        ],
        bevel_box("woodDark", w4 - 0.28, 0.046, 0.046, r=0.010, segs=2, c=(0, 0.095, 0)),
        *_badge_plate("4", bg="coral", fg="cream", r=0.080),
    ]
    out["table_long_4"] = bake_ao_fast(ground(t4), floor_y=0.0, strength=0.38)
    out["chair_4"] = _make_chair("woodMid", "woodDark", cushion="amber", back_h=0.42)

    # 6P Long table: 3x1 deepest espresso rosewood, heavy double-braced frame, badge "6"
    w6, d6 = TILE * 3 - 0.14, 0.65
    t6: list[Part] = [
        bevel_box("woodDark", w6, 0.058, d6, r=0.022, segs=3, c=(0, TABLE_TOP - 0.029, 0)),
        bevel_box("iron", w6 - 0.12, 0.046, d6 - 0.12, r=0.014, segs=2, c=(0, TABLE_TOP - 0.075, 0)),
        # Brass inlay runner band along sides
        bevel_box("gold", w6 - 0.16, 0.009, 0.016, r=0.003, segs=1, c=(0, TABLE_TOP - 0.028, d6 / 2 + 0.001)),
        bevel_box("gold", w6 - 0.16, 0.009, 0.016, r=0.003, segs=1, c=(0, TABLE_TOP - 0.028, -d6 / 2 - 0.001)),
        # 3 heavy trestle frames (left, mid, right)
        *[
            xform(
                [
                    bevel_box("woodDark", 0.070, TABLE_TOP - 0.06, 0.070, r=0.014, segs=2, c=(0, (TABLE_TOP - 0.06) / 2, -0.22)),
                    bevel_box("woodDark", 0.070, TABLE_TOP - 0.06, 0.070, r=0.014, segs=2, c=(0, (TABLE_TOP - 0.06) / 2, 0.22)),
                    bevel_box("woodDark", 0.056, 0.050, 0.48, r=0.012, segs=2, c=(0, 0.10, 0)),
                ],
                t=(ox, 0.0, 0.0),
            )
            for ox in (-(w6 / 2 - 0.15), 0.0, w6 / 2 - 0.15)
        ],
        bevel_box("woodDark", w6 - 0.30, 0.050, 0.052, r=0.012, segs=2, c=(0, 0.10, 0)),
        *_badge_plate("6", bg="indigoDeep", fg="gold", r=0.086),
    ]
    out["table_long_6"] = bake_ao_fast(ground(t6), floor_y=0.0, strength=0.40)
    out["chair_6"] = _make_chair("woodDark", "iron", cushion="indigo", back_h=0.43)

    # 6P Feast table (1-6 辦桌): 3x1 draped crimson vinyl tablecloth + ivory runner + scalloped skirt + gold medallion!
    cloth_drop = 0.23
    skirt_pts_u = np.linspace(0, math.tau, 84, endpoint=False)
    # Build soft superellipse draped skirt around w6 x d6
    rx_c, rz_c = w6 / 2 + 0.016, d6 / 2 + 0.016
    nu, nv = 85, 9
    us = np.linspace(0, math.tau, nu)
    vs = np.linspace(0, 1, nv)
    P = np.zeros((nu, nv, 3))
    for i, u in enumerate(us):
        cu, su = math.cos(u), math.sin(u)
        # Rounded rectangle (superellipse p=6)
        sx = math.copysign(abs(cu) ** 0.35, cu) * rx_c
        sz = math.copysign(abs(su) ** 0.35, su) * rz_c
        pleat = 0.016 * math.sin(u * 20.0)
        for j, v in enumerate(vs):
            flare = 1.0 + 0.045 * (v ** 1.6) + (pleat / max(rx_c, 0.1)) * (v ** 1.2)
            # Soft lip over edge then hang down with gentle scalloped hem
            if v < 0.18:
                t = v / 0.18
                y = TABLE_TOP + 0.008 - 0.020 * (1 - math.cos(t * math.pi / 2))
                rad = 0.96 + 0.04 * math.sin(t * math.pi / 2)
            else:
                t = (v - 0.18) / 0.82
                y = TABLE_TOP - 0.012 - t * cloth_drop + 0.016 * abs(math.sin(u * 10.0)) * (t ** 2)
                rad = flare
            P[i, j] = (sx * rad, y, sz * rad)
    skirt = grid_mesh("crimson", P, wrap_u=False, wrap_v=False, flip=True)
    # Make sure normals point outward
    if np.dot(skirt.n[0], np.array([P[0, 4, 0], 0.0, P[0, 4, 2]])) < 0:
        skirt.f = skirt.f[:, [0, 2, 1]]
        skirt.n = -skirt.n

    feast: list[Part] = [
        # Inner dark wood legs peeking underneath skirt
        *[
            bevel_box("woodDark", 0.068, TABLE_TOP - 0.04, 0.068, r=0.012, segs=2, c=(ox, (TABLE_TOP - 0.04) / 2, oz))
            for ox in (-(w6 / 2 - 0.18), w6 / 2 - 0.18)
            for oz in (-0.21, 0.21)
        ],
        # Tablecloth flat top + rounded draped skirt
        bevel_box("crimson", w6 + 0.02, 0.036, d6 + 0.02, r=0.018, segs=3, c=(0, TABLE_TOP - 0.010, 0)),
        skirt,
        # Gold trim band just under table edge + ivory festive runner along center
        bevel_box("gold", w6 + 0.032, 0.016, d6 + 0.032, r=0.006, segs=2, c=(0, TABLE_TOP - 0.024, 0)),
        bevel_box("paper", w6 - 0.08, 0.010, 0.22, r=0.004, segs=2, c=(0, TABLE_TOP + 0.009, 0)),
        # Corner gold tassel knots
        *[
            sphere("gold", 0.024, 0.030, 0.024, segs=12, rings=8, c=(sx * (w6 / 2 + 0.025), TABLE_TOP - 0.16, sz * (d6 / 2 + 0.025)))
            for sx in (-1, 1)
            for sz in (-1, 1)
        ],
        # Central banquet medallion "6"
        cylinder("gold", 0.105, 0.012, bevel=0.004, segs=32, c=(0, TABLE_TOP + 0.010, 0)),
        cylinder("crimson", 0.086, 0.014, bevel=0.004, segs=32, c=(0, TABLE_TOP + 0.011, 0)),
        *xform(_digit_relief("6", "gold", h=0.009, scale=0.105), t=(0, TABLE_TOP + 0.023, 0)),
    ]
    out["table_feast_6"] = bake_ao_fast(ground(feast), floor_y=0.0, strength=0.36)
    out["chair_feast"] = _make_chair("crimson", "crimsonDeep", cushion="crimson", style="stool")
    return out


# ─────────────────────── WARES (CONTAINERS) ───────────────────────


def make_plate_mesh(d_outer: float = PLATE_DIAMETER, h: float = 0.038, rim_slot: str = "indigo", body_slot: str = "glaze") -> list[Part]:
    """Reference ceramic dinner plate (default exact 0.4056 m rendered diameter)."""
    r = d_outer / 2.0
    prof = [
        (0.0, 0.004),
        (r * 0.56, 0.004),
        (r * 0.62, 0.0),
        (r * 0.68, 0.0),
        (r * 0.72, 0.008),
        (r * 0.94, h * 0.72),
        (r, h * 0.94),
        (r * 0.98, h),
        (r * 0.92, h * 0.98),
        (r * 0.68, h * 0.46),
        (r * 0.54, 0.016),
        (0.0, 0.016),
    ]
    slots = ["clay", "clay", "clay", body_slot, body_slot, body_slot, rim_slot, rim_slot, body_slot, body_slot, body_slot]
    return banded_lathe(prof, slots, segs=44)


def make_soup_bowl_mesh(scale_vs_plate: float = 0.80, dirty: bool = False) -> list[Part]:
    """Deep ceramic Taiwanese soup bowl. Width = scale_vs_plate * PLATE_DIAMETER (default 0.80x = 0.3245 m)."""
    d = PLATE_DIAMETER * scale_vs_plate
    r = d / 2.0
    h = d * 0.44  # deep unmistakable bowl silhouette (~0.143 m tall vs plate 0.038 m!)
    rf = r * 0.46  # foot radius
    body_in = "soiled" if dirty else "glaze"
    body_out = "soiledDark" if dirty else "glazeOut"
    rim = "soiledDark" if dirty else "indigo"
    stripe = "soiled" if dirty else "indigo"
    prof = [
        (0.0, 0.014),
        (rf * 0.84, 0.014),
        (rf * 0.90, 0.0),
        (rf * 1.00, 0.0),
        (rf * 1.04, 0.022),
        (r * 0.64, h * 0.22),
        (r * 0.78, h * 0.42),
        (r * 0.82, h * 0.47),   # flush lower painted pinstripe
        (r * 0.86, h * 0.54),
        (r * 0.91, h * 0.64),   # flush mid painted band (classic alley bowl!)
        (r * 0.935, h * 0.72),
        (r * 0.955, h * 0.80),  # flush upper painted band
        (r * 0.97, h * 0.86),
        (r * 0.985, h * 0.93),
        (r * 1.01, h * 0.98),   # gently flared lip
        (r * 0.96, h * 1.02),
        (r * 0.915, h * 0.98),  # inner lip rim
        (r * 0.90, h * 0.91),   # flush inner accent line
        (r * 0.87, h * 0.80),
        (r * 0.78, h * 0.52),
        (r * 0.56, h * 0.26),
        (r * 0.30, h * 0.16),
        (0.0, h * 0.14),
    ]
    slots = [
        "clay", "clay", "clay", "clay",
        body_out, body_out,
        stripe, body_out,       # thin lower flush pinstripe
        stripe, body_out,       # bold mid flush ceramic band
        stripe, body_out,       # crisp upper flush stripe
        rim, rim, rim,          # lip rim
        stripe,                 # subtle flush inner rim ring
        body_in, body_in, body_in, body_in, body_in, body_in,
    ]
    parts = banded_lathe(prof, slots, segs=48)
    if dirty:
        # Unmistakable greasy broth ring clinging up deep interior wall + residue smears + soup spoon!
        parts.append(torus("sauce", r * 0.68, 0.011, segs=36, tube_segs=10, c=(0, h * 0.44, 0), mix=0.25))
        parts.append(cylinder("sauceThin", r * 0.48, 0.012, bevel=0.004, segs=32, c=(0, h * 0.15, 0), mix=0.35))
        # Dripped broth stains over rim
        for ang, len_d in [(0.5, 0.042), (2.2, 0.036), (4.1, 0.050)]:
            sx, sz = math.sin(ang) * (r * 0.955), math.cos(ang) * (r * 0.955)
            parts.append(pipe("sauceThin", [(sx * 0.92, h * 0.96, sz * 0.92), (sx * 1.03, h * 0.98, sz * 1.03), (sx * 1.01, h * 0.98 - len_d, sz * 1.01)], [0.008, 0.010, 0.007], segs=8))
        # Clinging red chili oil droplets, scallion bits, minced pork crumbs
        rng = np.random.default_rng(73)
        for _ in range(9):
            a = float(rng.uniform(0, math.tau))
            rad = float(rng.uniform(0.02, r * 0.62))
            yy = h * (0.16 + 0.34 * (rad / (r * 0.72)) ** 2)
            sl = str(rng.choice(["green", "porkCook", "tomato", "noodleCook"]))
            parts.append(sphere(sl, 0.014, 0.007, 0.011, segs=10, rings=6, c=(math.cos(a) * rad, yy, math.sin(a) * rad)))
        # Classic tilted Taiwanese white ceramic soup spoon resting inside dirty bowl
        spoon_pts = [(-0.02, h * 0.22, -0.02), (0.04, h * 0.56, 0.03), (0.11, h * 1.05, 0.09)]
        parts.append(pipe("soiled", spoon_pts, [0.012, 0.011, 0.015], segs=10))
        parts.append(xform(sphere("soiled", 0.032, 0.012, 0.045, segs=14, rings=8), t=(-0.03, h * 0.22, -0.025), rx=25, ry=-40))
    return bake_ao_fast(ground(parts), floor_y=0.0, strength=0.32, inner_darken=0.22)


def make_wares() -> dict[str, list[Part]]:
    out: dict[str, list[Part]] = {}
    out["ware_plate_ref"] = bake_ao_fast(ground(make_plate_mesh(PLATE_DIAMETER, 0.038, rim_slot="indigo", body_slot="glaze")), floor_y=0.0, strength=0.28)

    # Clean soup bowl at exact 0.80x plate width (0.3245 m) — plus 0.75x and 0.84x (0.85x incl. lip flare) reference variants!
    out["ware_soup_bowl"] = make_soup_bowl_mesh(0.80, dirty=False)
    out["ware_soup_bowl_075"] = make_soup_bowl_mesh(0.75, dirty=False)
    out["ware_soup_bowl_085"] = make_soup_bowl_mesh(0.84, dirty=False)

    # Clean nested stacks (clearly nested ceramic rims peeking!)
    b_clean = make_soup_bowl_mesh(0.80, dirty=False)
    out["ware_soup_bowl_stack_2"] = bake_ao_fast(ground([*b_clean, *xform(b_clean, t=(0, 0.046, 0), ry=22)]), floor_y=0.0, strength=0.34)
    out["ware_soup_bowl_stack_4"] = bake_ao_fast(
        ground([p for k in range(4) for p in xform(b_clean, t=(0, k * 0.042, 0), ry=k * 31)]),
        floor_y=0.0,
        strength=0.36,
    )

    # Dirty bowl & dirty stack of 3 (slightly askew, unmistakable soiled glaze + stains + spoon!)
    out["ware_soup_bowl_dirty"] = make_soup_bowl_mesh(0.80, dirty=True)
    b_dirty = make_soup_bowl_mesh(0.80, dirty=True)
    out["ware_soup_bowl_dirty_stack_3"] = bake_ao_fast(
        ground([
            *xform(make_soup_bowl_mesh(0.80, dirty=True), t=(0.0, 0.0, 0.0), ry=0),
            *xform(make_soup_bowl_mesh(0.80, dirty=True), t=(0.015, 0.068, -0.01), ry=65, rz=6),
            *xform(b_dirty, t=(-0.012, 0.132, 0.014), ry=155, rz=-5),
        ]),
        floor_y=0.0,
        strength=0.38,
    )

    # Feast (辦桌) large platter (0.54 m wide oval crimson-gold porcelain!)
    pl_raw = make_plate_mesh(0.50, 0.048, rim_slot="crimson", body_slot="glaze")
    feast_pl = xform(pl_raw, s=(1.08, 1.0, 0.84))
    feast_pl.append(xform(torus("gold", 0.232, 0.006, segs=44, tube_segs=8, c=(0, 0.044, 0)), s=(1.08, 1.0, 0.84)))
    out["ware_feast_platter"] = bake_ao_fast(ground(feast_pl), floor_y=0.0, strength=0.30)

    # Feast (辦桌) large two-handled sharing bowl / tureen (0.45 m wide crimson-gold porcelain!)
    d_fb = 0.45
    r_fb, h_fb = d_fb / 2.0, 0.175
    prof_fb = [
        (0.0, 0.014), (r_fb * 0.48, 0.014), (r_fb * 0.52, 0.0), (r_fb * 0.58, 0.0),
        (r_fb * 0.62, 0.028), (r_fb * 0.86, h_fb * 0.45), (r_fb * 0.96, h_fb * 0.78),
        (r_fb * 1.02, h_fb * 0.96), (r_fb * 0.97, h_fb * 1.02), (r_fb * 0.90, h_fb * 0.96),
        (r_fb * 0.82, h_fb * 0.55), (r_fb * 0.52, h_fb * 0.20), (0.0, h_fb * 0.16),
    ]
    slots_fb = ["clay", "clay", "clay", "crimson", "crimson", "crimson", "gold", "gold", "glaze", "glaze", "glaze", "glaze"]
    fb = banded_lathe(prof_fb, slots_fb, segs=48)
    for sx in (-1, 1):
        fb.append(
            pipe(
                "gold",
                [(sx * r_fb * 0.90, h_fb * 0.68, -0.04), (sx * (r_fb + 0.045), h_fb * 0.74, -0.028), (sx * (r_fb + 0.045), h_fb * 0.74, 0.028), (sx * r_fb * 0.90, h_fb * 0.68, 0.04)],
                0.012,
                segs=10,
            )
        )
    out["ware_feast_bowl"] = bake_ao_fast(ground(fb), floor_y=0.0, strength=0.34, inner_darken=0.20)

    # Large serving tray (>= 0.9x plate width -> 0.42 m = 1.04x plate width!)
    tw, td = 0.42, 0.33
    tray: list[Part] = [
        bevel_box("metalDark", tw, 0.020, td, r=0.010, segs=3, c=(0, 0.010, 0)),
        bevel_box("cream", tw - 0.04, 0.008, td - 0.04, r=0.004, segs=2, c=(0, 0.021, 0)),
        # Raised curved brushed-steel rims & two side handles
        *[bevel_box("metal", tw, 0.036, 0.020, r=0.008, segs=3, c=(0, 0.026, sz * (td / 2 - 0.010))) for sz in (-1, 1)],
        *[bevel_box("metal", 0.020, 0.036, td, r=0.008, segs=3, c=(sx * (tw / 2 - 0.010), 0.026, 0)) for sx in (-1, 1)],
        *[
            pipe("metal", [(sx * (tw / 2 + 0.002), 0.036, -0.065), (sx * (tw / 2 + 0.022), 0.046, -0.045), (sx * (tw / 2 + 0.022), 0.046, 0.045), (sx * (tw / 2 + 0.002), 0.036, 0.065)], 0.008, segs=10)
            for sx in (-1, 1)
        ],
    ]
    out["ware_tray_large"] = bake_ao_fast(ground(tray), floor_y=0.0, strength=0.30)

    # Open kraft paper bag / wrap cradle (0.39 m = 0.96x plate width — readable toast/sandwich/rice-ball!)
    bw, bd = 0.39, 0.32
    bag: list[Part] = [
        bevel_box("kraft", bw - 0.02, 0.018, bd - 0.02, r=0.008, segs=3, c=(0, 0.009, 0)),
        bevel_box("paper", bw - 0.055, 0.010, bd - 0.055, r=0.005, segs=2, c=(0, 0.020, 0)),
        # Outward-flared folded kraft side flaps + scalloped back pocket lip
        *[xform(bevel_box("kraft", 0.018, 0.072, bd - 0.02, r=0.006, segs=2), t=(sx * (bw / 2 - 0.008), 0.038, 0), rz=sx * -28) for sx in (-1, 1)],
        xform(bevel_box("kraft", bw - 0.01, 0.088, 0.018, r=0.006, segs=2), t=(0, 0.044, -(bd / 2 - 0.010)), rx=-24),
        xform(bevel_box("kraftDark", bw - 0.02, 0.048, 0.016, r=0.005, segs=2), t=(0, 0.028, bd / 2 - 0.010), rx=30),
        # Coral breakfast-shop decorative band stripe across front lip (zero text/brand!)
        xform(bevel_box("coral", bw * 0.56, 0.016, 0.008, r=0.002, segs=1), t=(0, 0.026, bd / 2 + 0.004), rx=30),
    ]
    out["ware_paper_bag_open"] = bake_ao_fast(ground(bag), floor_y=0.0, strength=0.30)

    # Open clamshell takeout box (0.39 m = 0.96x plate width!)
    box_open: list[Part] = [
        bevel_box("kraft", bw - 0.02, 0.022, bd - 0.02, r=0.009, segs=3, c=(0, 0.011, 0)),
        bevel_box("paper", bw - 0.058, 0.010, bd - 0.058, r=0.004, segs=2, c=(0, 0.024, 0)),
        # Box walls (slightly tapered outward)
        *[xform(bevel_box("kraft", 0.018, 0.056, bd - 0.02, r=0.006, segs=2), t=(sx * (bw / 2 - 0.012), 0.036, 0), rz=sx * -14) for sx in (-1, 1)],
        xform(bevel_box("kraft", bw - 0.02, 0.056, 0.018, r=0.006, segs=2), t=(0, 0.036, -(bd / 2 - 0.012)), rx=-14),
        xform(bevel_box("kraft", bw - 0.02, 0.050, 0.018, r=0.006, segs=2), t=(0, 0.033, bd / 2 - 0.012), rx=14),
        # Open hinged clamshell lid tilted back cleanly (shows food clearly from camera +Z!)
        xform(
            [
                bevel_box("kraft", bw - 0.01, 0.016, bd * 0.62, r=0.007, segs=2, c=(0, 0, -bd * 0.31)),
                bevel_box("paper", bw - 0.05, 0.006, bd * 0.50, r=0.003, segs=2, c=(0, 0.008, -bd * 0.28)),
                bevel_box("kraftDark", 0.09, 0.014, 0.032, r=0.005, segs=2, c=(0, 0.012, -bd * 0.62)),
            ],
            t=(0, 0.062, -(bd / 2 - 0.004)),
            rx=76,
        ),
    ]
    out["ware_takeout_box_open"] = bake_ao_fast(ground(box_open), floor_y=0.0, strength=0.32)

    # Empty frosted cup
    cup_prof = [(0.0, 0.005), (0.054, 0.005), (0.058, 0.0), (0.062, 0.0), (0.074, 0.165), (0.080, 0.172), (0.072, 0.176), (0.068, 0.165), (0.054, 0.012), (0.0, 0.012)]
    cup_slots = ["glass", "glass", "glass", "glass", "glass", "paper", "paper", "glass", "glass"]
    out["ware_cup_empty"] = bake_ao_fast(ground(banded_lathe(cup_prof, cup_slots, segs=32)), floor_y=0.0, strength=0.25)
    return out


# ─────────────────────── EQUIPMENT ───────────────────────


def _base_cabinet(body: str = "cream", kick: str = "iron", top: str = "metal", w: float = 0.72, d: float = 0.68, h: float = TOP) -> list[Part]:
    """Unified commercial base cabinet resting at y=0, countertop at y=h."""
    return [
        bevel_box(kick, w - 0.04, 0.065, d - 0.05, r=0.008, segs=2, c=(0, 0.0325, 0)),
        bevel_box(body, w, h - 0.095, d, r=0.018, segs=3, c=(0, 0.065 + (h - 0.095) / 2, 0)),
        bevel_box(top, w + 0.02, 0.044, d + 0.02, r=0.012, segs=3, c=(0, h - 0.022, 0)),
    ]


def _make_cooler(variant: str = "mixed") -> list[Part]:
    """R: Cold side-dish glass refrigerated display case — unmistakably NOT a counter or crate!"""
    w, d = 0.72, 0.66
    parts: list[Part] = [
        # Lower compressor unit with louver vents + rubber feet
        bevel_box("iron", w - 0.04, 0.055, d - 0.06, r=0.008, segs=2, c=(0, 0.0275, 0)),
        bevel_box("metalDark", w, 0.38, d, r=0.018, segs=3, c=(0, 0.245, 0)),
        bevel_box("cream", w - 0.06, 0.24, 0.020, r=0.008, segs=2, c=(0, 0.25, d / 2 - 0.002)),
        # Front louver grille slots
        *[bevel_box("iron", 0.44, 0.018, 0.018, r=0.004, segs=1, c=(0, 0.145 + k * 0.040, d / 2 + 0.004)) for k in range(4)],
        # Digital temp strip indicator (cool ice-blue dots!)
        bevel_box("iron", 0.15, 0.042, 0.014, r=0.004, segs=2, c=(0.20, 0.35, d / 2 + 0.005)),
        *[sphere("coolLight", 0.009, 0.009, 0.006, segs=8, rings=6, c=(0.16 + k * 0.035, 0.35, d / 2 + 0.013)) for k in range(3)],
        # Cool-lit interior refrigerated deck
        bevel_box("coolLight", w - 0.06, 0.038, d - 0.06, r=0.008, segs=2, c=(0, 0.455, 0)),
        bevel_box("metal", w, 0.04, 0.10, r=0.010, segs=2, c=(0, 0.46, -d / 2 + 0.05)),
        # Curved commercial glass display hood (slim back-side frame so pans inside remain super clear!)
        bevel_box("metal", 0.036, 0.42, d - 0.10, r=0.008, segs=2, c=(-w / 2 + 0.018, 0.67, -0.04)),
        bevel_box("metal", 0.036, 0.42, d - 0.10, r=0.008, segs=2, c=(w / 2 - 0.018, 0.67, -0.04)),
        bevel_box("metal", w, 0.042, 0.18, r=0.010, segs=2, c=(0, 0.88, -d / 2 + 0.10)),
        # Cool LED strip glowing inside top hood
        bevel_box("coolLight", w - 0.10, 0.020, 0.050, r=0.006, segs=2, c=(0, 0.85, -d / 2 + 0.14)),
        # Back chilled mirror-glass panel
        bevel_box("glassIce", w - 0.08, 0.38, 0.020, r=0.006, segs=2, c=(0, 0.67, -d / 2 + 0.02)),
        # Elevated chilled gastro pans so cold dishes sit bold & proud above rim
        *[
            bevel_box("metal", 0.195, 0.095, 0.44, r=0.010, segs=2, c=(ox, 0.525, 0.02))
            for ox in (-0.21, 0.0, 0.21)
        ],
    ]
    # Populate gastro pans inside case (bold chilled portions visible at 50° & 667x325!)
    def add_cucumber_pan(cx: float) -> list[Part]:
        ps = [bevel_box("greenPale", 0.16, 0.030, 0.37, r=0.006, segs=2, c=(cx, 0.578, 0.02))]
        for kz in (-0.12, -0.04, 0.04, 0.12):
            for kx in (-0.038, 0.038):
                ps.append(xform(cylinder("green", 0.038, 0.020, bevel=0.005, segs=16), t=(cx + kx, 0.590, 0.02 + kz), rx=16, rz=12))
                ps.append(xform(cylinder("greenPale", 0.028, 0.021, bevel=0.004, segs=14), t=(cx + kx, 0.591, 0.02 + kz), rx=16, rz=12))
        ps.append(sphere("tomato", 0.016, 0.009, 0.012, segs=8, rings=6, c=(cx, 0.610, -0.01)))
        ps.append(sphere("tomato", 0.014, 0.009, 0.011, segs=8, rings=6, c=(cx + 0.02, 0.608, 0.08)))
        return ps

    def add_tofu_pan(cx: float) -> list[Part]:
        ps = [bevel_box("sauce", 0.16, 0.024, 0.37, r=0.005, segs=2, c=(cx, 0.576, 0.02))]
        for kz in (-0.09, 0.07):
            ps.append(bevel_box("eggWhite", 0.135, 0.062, 0.12, r=0.010, segs=2, c=(cx - 0.008, 0.612, 0.02 + kz)))
            # Dark glossy century egg wedge next to tofu
            ps.append(xform(sphere("centuryEgg", 0.036, 0.028, 0.040, segs=12, rings=8), t=(cx + 0.030, 0.638, 0.02 + kz + 0.01)))
            ps.append(sphere("centuryYolk", 0.018, 0.016, 0.018, segs=10, rings=6, c=(cx + 0.030, 0.654, 0.02 + kz + 0.01)))
        return ps

    def add_edamame_pan(cx: float) -> list[Part]:
        ps = [bevel_box("green", 0.16, 0.028, 0.37, r=0.006, segs=2, c=(cx, 0.576, 0.02))]
        rng = np.random.default_rng(19)
        for _ in range(14):
            ex = cx + float(rng.uniform(-0.045, 0.045))
            ez = 0.02 + float(rng.uniform(-0.13, 0.13))
            ps.append(xform(capsule("greenPale" if rng.random() < 0.35 else "green", 0.016, 0.060, segs=10, rings=4), t=(ex, 0.602, ez), ry=float(rng.uniform(0, 180)), rx=90))
        return ps

    if variant == "cucumber":
        parts.extend(add_cucumber_pan(-0.21))
        parts.extend(add_cucumber_pan(0.0))
        parts.extend(add_cucumber_pan(0.21))
    elif variant == "tofu":
        parts.extend(add_tofu_pan(-0.21))
        parts.extend(add_tofu_pan(0.0))
        parts.extend(add_tofu_pan(0.21))
    else:
        parts.extend(add_cucumber_pan(-0.21))
        parts.extend(add_tofu_pan(0.0))
        parts.extend(add_edamame_pan(0.21))

    # Open curved glass sneeze-guard display hood (slim stainless ribs + glossy ice-blue back glow + exposed chilled pans clearly visible!)
    # Instead of an opaque curved wall that hides the food, we build authentic low side glass frames, slim front arch ribs,
    # a narrow top cool-lit glass canopy shelf, and an angled front crystal lip so cucumber/tofu/edamame pop crisply!
    parts.append(bevel_box("metal", w, 0.024, 0.028, r=0.007, segs=2, c=(0, 0.482, d / 2 - 0.018)))
    # Curved slim side arches tracing the commercial refrigerated case silhouette
    for sx in (-1, 1):
        arch_pts = [
            (sx * (w / 2 - 0.024), 0.48, d / 2 - 0.02),
            (sx * (w / 2 - 0.024), 0.64, d / 2 - 0.06),
            (sx * (w / 2 - 0.024), 0.78, d / 2 - 0.14),
            (sx * (w / 2 - 0.024), 0.87, -0.02),
            (sx * (w / 2 - 0.024), 0.88, -d / 2 + 0.06),
        ]
        parts.append(pipe("metal", arch_pts, 0.018, segs=10))
    # Narrow rear-top sneeze-guard glass canopy (stays behind camera view cone so ALL 3 cold pans stay 100% readable!)
    parts.append(bevel_box("glassIce", w - 0.09, 0.016, 0.16, r=0.006, segs=2, c=(0, 0.885, -d / 2 + 0.18)))
    parts.append(bevel_box("coolLight", w - 0.12, 0.018, 0.036, r=0.005, segs=1, c=(0, 0.865, -d / 2 + 0.24)))
    parts.append(bevel_box("coolLight", w - 0.08, 0.012, 0.012, r=0.004, segs=1, c=(0, 0.56, d / 2 - 0.03)))
    # Top badge band colored by variant
    band_slot = {"cucumber": "green", "tofu": "indigo", "mixed": "teal"}[variant]
    parts.append(bevel_box(band_slot, w - 0.14, 0.032, 0.024, r=0.006, segs=2, c=(0, 0.902, -d / 2 + 0.12)))
    return bake_ao_fast(ground(parts), floor_y=0.0, strength=0.36)


def _make_restock_box(accent: str, icon: str) -> list[Part]:
    """Color-coded supply crate carried from U to restock R or L (clearly distinct from raw ingredient crates!)."""
    w, d, h = 0.42, 0.34, 0.26
    parts: list[Part] = [
        bevel_box("kraft", w, h, d, r=0.014, segs=3, c=(0, h / 2, 0)),
        bevel_box("kraftDark", w - 0.05, 0.025, d - 0.05, r=0.006, segs=2, c=(0, h - 0.008, 0)),
        # Color-coded pairing band around box matching its R/L station!
        bevel_box(accent, w + 0.012, 0.068, d + 0.012, r=0.008, segs=2, c=(0, h * 0.56, 0)),
        # Cutout side handle bars
        *[bevel_box("iron", 0.018, 0.032, 0.12, r=0.006, segs=2, c=(sx * (w / 2 + 0.005), h * 0.80, 0)) for sx in (-1, 1)],
    ]
    if icon == "cucumber":
        parts.extend([
            xform(cylinder("green", 0.044, 0.024, bevel=0.006, segs=18), t=(-0.055, h + 0.005, 0.0)),
            xform(cylinder("greenPale", 0.033, 0.026, bevel=0.004, segs=16), t=(-0.055, h + 0.006, 0.0)),
            xform(cylinder("green", 0.044, 0.024, bevel=0.006, segs=18), t=(0.055, h + 0.005, 0.02)),
            xform(cylinder("greenPale", 0.033, 0.026, bevel=0.004, segs=16), t=(0.055, h + 0.006, 0.02)),
        ])
    elif icon == "tofu":
        parts.extend([
            bevel_box("eggWhite", 0.13, 0.052, 0.11, r=0.010, segs=2, c=(-0.055, h + 0.024, 0.0)),
            sphere("centuryEgg", 0.044, 0.034, 0.048, segs=14, rings=10, c=(0.068, h + 0.028, 0.0)),
        ])
    else:  # drink jug
        parts.extend([
            cylinder("winterMelon", 0.066, 0.145, r_top=0.056, bevel=0.012, segs=20, c=(-0.065, h - 0.01, 0.0)),
            cylinder("cream", 0.028, 0.030, bevel=0.006, segs=14, c=(-0.065, h + 0.135, 0.0)),
            cylinder("winterMelon", 0.066, 0.145, r_top=0.056, bevel=0.012, segs=20, c=(0.075, h - 0.01, 0.0)),
            cylinder("cream", 0.028, 0.030, bevel=0.006, segs=14, c=(0.075, h + 0.135, 0.0)),
        ])
    return bake_ao_fast(ground(parts), floor_y=0.0, strength=0.34)


def _make_drink_dispenser(body: str, body_dark: str, liquid: str, accent: str, double_spout: bool = False) -> list[Part]:
    """Unified Taiwanese commercial countertop drink dispenser sitting on a clean counter."""
    w, d = 0.56, 0.48
    parts: list[Part] = [
        # Countertop base cabinet matching game stations
        *_base_cabinet("cream", "iron", "metal", w=0.72, d=0.68, h=TOP),
        # Machine chassis on top (y=TOP)
        bevel_box(body, w, 0.36, 0.30, r=0.032, segs=3, c=(0, TOP + 0.18, -0.09)),
        bevel_box(accent, w - 0.08, 0.075, 0.024, r=0.010, segs=2, c=(0, TOP + 0.25, 0.065)),
        # Top clear refrigerated tank filled with visible drink liquid!
        cylinder("glass", 0.205, 0.24, r_top=0.205, bevel=0.016, segs=36, c=(0, TOP + 0.35, -0.09)),
        cylinder(liquid, 0.182, 0.195, r_top=0.182, bevel=0.014, segs=32, c=(0, TOP + 0.362, -0.09)),
        # Lid dome with knob
        cylinder(body_dark, 0.214, 0.045, r_top=0.195, bevel=0.014, segs=36, c=(0, TOP + 0.585, -0.09)),
        sphere("gold", 0.036, 0.026, 0.036, segs=16, rings=10, c=(0, TOP + 0.642, -0.09)),
        # Metal drip tray + grates
        bevel_box("metal", w - 0.04, 0.032, 0.26, r=0.010, segs=2, c=(0, TOP + 0.016, 0.16)),
        *[bevel_box("iron", w - 0.14, 0.010, 0.014, r=0.002, segs=1, c=(0, TOP + 0.034, 0.10 + k * 0.032)) for k in range(4)],
    ]
    xs = (-0.13, 0.13) if double_spout else (0.0,)
    for sx in xs:
        parts.extend([
            bevel_box("iron", 0.085, 0.082, 0.095, r=0.016, segs=2, c=(sx, TOP + 0.19, 0.10)),
            pipe("gold", [(sx, TOP + 0.20, 0.14), (sx, TOP + 0.26, 0.175)], [0.014, 0.018], segs=10),
            cylinder("metal", 0.020, 0.042, bevel=0.005, segs=14, c=(sx, TOP + 0.115, 0.125)),
        ])
    if double_spout:
        # Extra retro crown rim on black-tea machine M so grayscale silhouette differs clearly from L!
        parts.append(torus("gold", 0.214, 0.016, segs=32, tube_segs=10, c=(0, TOP + 0.59, -0.09)))
        parts.append(bevel_box(body_dark, 0.14, 0.055, 0.08, r=0.014, segs=2, c=(0, TOP + 0.655, -0.09)))
    return bake_ao_fast(ground(parts), floor_y=0.0, strength=0.35)


def _make_stairs_4(wood: str = "woodLight", wood_dark: str = "woodDark", rail: str = "woodMid", trim: str = "gold") -> list[Part]:
    """X: 4-cell wide staircase (3.00 m wide x 0.75 m deep), clearly readable treads & side balustrades!"""
    W = TILE * 4.0  # 3.00 m
    D = TILE        # 0.75 m
    n_steps = 5
    step_h = 0.095
    step_d = D / n_steps
    parts: list[Part] = [
        # Solid structural base skirt
        bevel_box(wood_dark, W - 0.08, 0.08, D, r=0.012, segs=2, c=(0, 0.04, 0)),
    ]
    for k in range(n_steps):
        z = D / 2 - step_d * (k + 0.5)
        h = (k + 1) * step_h
        parts.append(bevel_box(wood, W - 0.16, h, step_d - 0.006, r=0.010, segs=2, c=(0, h / 2, z)))
        # Brass/warm anti-slip nosing strip on front lip of every tread
        parts.append(bevel_box(trim, W - 0.22, 0.012, 0.022, r=0.004, segs=1, c=(0, h + 0.003, z + step_d / 2 - 0.014)))
    # Twin side balustrades & newel posts (kept low near front so sightline stays clear!)
    for sx in (-1, 1):
        px = sx * (W / 2 - 0.06)
        parts.append(bevel_box(wood_dark, 0.10, 0.44, 0.10, r=0.016, segs=2, c=(px, 0.22, D / 2 - 0.07)))
        parts.append(sphere(trim, 0.042, 0.036, 0.042, segs=14, rings=8, c=(px, 0.46, D / 2 - 0.07)))
        parts.append(bevel_box(wood_dark, 0.10, 0.74, 0.10, r=0.016, segs=2, c=(px, 0.37, -D / 2 + 0.07)))
        parts.append(sphere(trim, 0.042, 0.036, 0.042, segs=14, rings=8, c=(px, 0.76, -D / 2 + 0.07)))
        parts.append(pipe(rail, [(px, 0.40, D / 2 - 0.07), (px, 0.70, -D / 2 + 0.07)], 0.030, segs=12))
    return bake_ao_fast(ground(parts), floor_y=0.0, strength=0.38)


def _make_scooter(body_slot: str, accent_slot: str, rider: bool = False) -> list[Part]:
    """k: Chunky Taiwanese clay-toy commuter scooter facing +X (or road parallel +Z!)."""
    # Built facing +Z along curb; rotated as needed by level layout
    parts: list[Part] = [
        # Front & rear chunky rubber tires + rims
        *[
            xform(
                [
                    torus("iron", 0.145, 0.056, segs=24, tube_segs=12),
                    cylinder("metal", 0.098, 0.058, bevel=0.008, segs=18, c=(0, -0.029, 0)),
                    cylinder("iron", 0.034, 0.072, bevel=0.006, segs=12, c=(0, -0.036, 0)),
                ],
                t=(0, 0.20, wz),
                rz=90,
            )
            for wz in (0.34, -0.32)
        ],
        # Low step-through footboard deck
        bevel_box("iron", 0.28, 0.055, 0.40, r=0.016, segs=2, c=(0, 0.24, 0.02)),
        # Rear sculpted body shell covering rear wheel
        bevel_box(body_slot, 0.30, 0.24, 0.42, r=0.065, segs=3, c=(0, 0.40, -0.26)),
        # Cushioned dark seat
        bevel_box("iron", 0.25, 0.088, 0.38, r=0.036, segs=3, c=(0, 0.54, -0.20)),
        # Front curved leg shield apron
        xform(bevel_box(body_slot, 0.30, 0.44, 0.15, r=0.052, segs=3), t=(0, 0.46, 0.25), rx=-16),
        bevel_box(accent_slot, 0.24, 0.14, 0.04, r=0.014, segs=2, c=(0, 0.50, 0.33)),
        # Steering neck & handlebar cowling
        pipe("metalDark", [(0, 0.38, 0.26), (0, 0.72, 0.20)], 0.032, segs=12),
        bevel_box(body_slot, 0.24, 0.12, 0.13, r=0.040, segs=3, c=(0, 0.74, 0.20)),
        # Round retro headlight glowing warm cream
        xform(cylinder("metal", 0.072, 0.042, bevel=0.010, segs=20), t=(0, 0.74, 0.26), rx=90),
        xform(cylinder("coolLight", 0.058, 0.020, bevel=0.008, segs=18), t=(0, 0.74, 0.285), rx=90),
        # Handlebars + grips + round side mirrors
        pipe("iron", [(-0.26, 0.74, 0.16), (-0.10, 0.74, 0.20), (0.10, 0.74, 0.20), (0.26, 0.74, 0.16)], 0.022, segs=12),
        *[pipe("metal", [(sx * 0.16, 0.78, 0.20), (sx * 0.22, 0.90, 0.20)], 0.008, segs=8) for sx in (-1, 1)],
        *[sphere("metal", 0.042, 0.038, 0.018, segs=14, rings=8, c=(sx * 0.22, 0.92, 0.20)) for sx in (-1, 1)],
        # Rear grab rail + blank license plate + tail light
        pipe("metal", [(-0.12, 0.56, -0.44), (-0.12, 0.58, -0.52), (0.12, 0.58, -0.52), (0.12, 0.56, -0.44)], 0.014, segs=10),
        bevel_box("crimson", 0.12, 0.052, 0.026, r=0.012, segs=2, c=(0, 0.44, -0.47)),
        bevel_box("paper", 0.13, 0.075, 0.012, r=0.004, segs=1, c=(0, 0.34, -0.48)),
        # Kickstand
        pipe("iron", [(-0.12, 0.20, -0.05), (-0.19, 0.01, -0.05)], 0.010, segs=8),
    ]
    if rider:
        # Neutral jacket bean-shaped waiting rider (NO chef hat/apron/food head -> clearly a customer!)
        parts.extend([
            # Legs on footboard
            *[pipe("indigoDeep", [(sx * 0.10, 0.52, -0.10), (sx * 0.13, 0.42, 0.10), (sx * 0.10, 0.26, 0.08)], 0.055, segs=12) for sx in (-1, 1)],
            # Torso jacket (soft sage/teal commuter jacket)
            bevel_box("teal", 0.28, 0.32, 0.22, r=0.09, segs=3, c=(0, 0.72, -0.12)),
            # Arms reaching to handlebars
            *[pipe("teal", [(sx * 0.14, 0.80, -0.10), (sx * 0.21, 0.76, 0.04), (sx * 0.23, 0.74, 0.16)], 0.044, segs=10) for sx in (-1, 1)],
            # Soft rounded head + pastel helmet + clear visor
            sphere("glazeWarm", 0.135, 0.132, 0.135, segs=22, rings=12, c=(0, 1.01, -0.10)),
            xform(sphere("cream", 0.158, 0.135, 0.155, segs=24, rings=12), t=(0, 1.055, -0.115)),
            # Helmet stripe + tinted visor
            xform(bevel_box("amber", 0.052, 0.025, 0.24, r=0.008, segs=2), t=(0, 1.175, -0.115), rx=6),
            xform(bevel_box("glassIce", 0.23, 0.082, 0.06, r=0.020, segs=2), t=(0, 1.03, 0.025), rx=-10),
        ])
    return bake_ao_fast(ground(parts), floor_y=0.0, strength=0.35)


def build_equipment() -> dict[str, list[Part]]:
    out: dict[str, list[Part]] = {}

    # H: Host waiting mat + standing waiting sign
    host_mat: list[Part] = [
        bevel_box("coral", 0.68, 0.020, 0.68, r=0.010, segs=3, c=(0, 0.010, 0)),
        bevel_box("cream", 0.60, 0.008, 0.60, r=0.004, segs=2, c=(0, 0.022, 0)),
        bevel_box("coralDeep", 0.52, 0.006, 0.52, r=0.003, segs=2, c=(0, 0.026, 0)),
        # Footstep dot guides (inviting guest queue spot)
        sphere("gold", 0.032, 0.010, 0.032, segs=14, rings=8, c=(-0.09, 0.029, 0.02)),
        sphere("gold", 0.032, 0.010, 0.032, segs=14, rings=8, c=(0.09, 0.029, -0.02)),
    ]
    out["eq_host_mat"] = bake_ao_fast(ground(host_mat), floor_y=0.0, strength=0.22)

    host_sign: list[Part] = [
        cylinder("iron", 0.16, 0.034, r_top=0.12, bevel=0.010, segs=24, c=(0, 0.0, 0)),
        cylinder("gold", 0.026, 0.62, bevel=0.006, segs=18, c=(0, 0.03, 0)),
        # Warm framed standing waiting board (pure person-icon silhouettes, zero text!)
        bevel_box("woodDark", 0.42, 0.34, 0.050, r=0.016, segs=3, c=(0, 0.78, 0)),
        bevel_box("paper", 0.35, 0.27, 0.020, r=0.008, segs=2, c=(0, 0.78, 0.020)),
        # 2 little waiting guest icons on board
        *[sphere("coral", 0.040, 0.040, 0.016, segs=14, rings=8, c=(ox, 0.83, 0.034)) for ox in (-0.075, 0.075)],
        *[bevel_box("teal", 0.075, 0.088, 0.018, r=0.020, segs=2, c=(ox, 0.735, 0.034)) for ox in (-0.075, 0.075)],
    ]
    out["eq_host_sign"] = bake_ao_fast(ground(host_sign), floor_y=0.0, strength=0.34)

    # R: Cold side-dish refrigerated display cases (mixed + cucumber + tofu!)
    out["eq_cooler"] = _make_cooler("mixed")
    out["eq_cooler_cucumber"] = _make_cooler("cucumber")
    out["eq_cooler_tofu"] = _make_cooler("tofu")

    # U: Warehouse storage rack + color-coded restock crates
    rack: list[Part] = [
        *[bevel_box("metalDark", 0.052, 0.92, 0.052, r=0.008, segs=2, c=(sx * 0.31, 0.46, sz * 0.27)) for sx in (-1, 1) for sz in (-1, 1)],
        *[bevel_box("metal", 0.68, 0.034, 0.60, r=0.008, segs=2, c=(0, sy, 0)) for sy in (0.12, 0.48, 0.86)],
        # Diagonal rear cross-bracing
        pipe("metalDark", [(-0.30, 0.14, -0.27), (0.30, 0.84, -0.27)], 0.010, segs=8),
        pipe("metalDark", [(0.30, 0.14, -0.27), (-0.30, 0.84, -0.27)], 0.010, segs=8),
        # Amber/blue label bar along front edge
        bevel_box("indigo", 0.36, 0.042, 0.020, r=0.005, segs=2, c=(0, 0.88, 0.30)),
    ]
    out["eq_storage_rack"] = bake_ao_fast(ground(rack), floor_y=0.0, strength=0.36)
    out["eq_restock_box_cucumber"] = _make_restock_box("green", "cucumber")
    out["eq_restock_box_tofu"] = _make_restock_box("indigo", "tofu")
    out["eq_restock_box_drink"] = _make_restock_box("amber", "drink")

    # B: Clean bowl rack (unmistakably holding DEEP BOWLS — neat upright stack + separated leaning deep bowls, zero clipping!)
    b_upright = make_soup_bowl_mesh(0.68, dirty=False)
    b_lean = xform(make_soup_bowl_mesh(0.66, dirty=False), rx=22)
    bowl_rack: list[Part] = [
        *_base_cabinet("woodLight", "woodDark", "cream", w=0.72, d=0.68, h=TOP),
        # Stainless steel drip tray & raised rear drying rail
        bevel_box("metalDark", 0.64, 0.024, 0.56, r=0.008, segs=2, c=(0, TOP + 0.012, 0)),
        *[bevel_box("metal", 0.024, 0.16, 0.024, r=0.006, segs=2, c=(sx * 0.29, TOP + 0.08, -0.24)) for sx in (-1, 1)],
        pipe("metal", [(-0.29, TOP + 0.16, -0.24), (0.29, TOP + 0.16, -0.24)], 0.014, segs=10),
        pipe("metal", [(-0.29, TOP + 0.060, 0.25), (0.29, TOP + 0.060, 0.25)], 0.012, segs=10),
        *[bevel_box("metal", 0.020, 0.060, 0.020, r=0.005, segs=2, c=(sx * 0.29, TOP + 0.030, 0.25)) for sx in (-1, 1)],
        # Center divider bar separating left stack from right drying bowls
        pipe("metal", [(0.0, TOP + 0.022, -0.24), (0.0, TOP + 0.022, 0.25)], 0.012, segs=8),
        # Left: tall unmistakable nested upright stack of 4 deep ceramic soup bowls
        *[xform(b_upright, t=(-0.155, TOP + 0.024 + k * 0.044, 0.0), ry=k * 28) for k in range(4)],
        # Right: 2 clearly separated bowls (rear tilted forward showing hollow, front upright pair — ZERO overlap!)
        *xform(b_lean, t=(0.155, TOP + 0.048, -0.145)),
        *xform(b_upright, t=(0.155, TOP + 0.024, 0.13)),
        *xform(b_upright, t=(0.155, TOP + 0.066, 0.13), ry=36),
    ]
    out["eq_bowl_rack"] = bake_ao_fast(ground(bowl_rack), floor_y=0.0, strength=0.36)

    # X: 4-cell wide staircases (1-5/1-6 wood+brass, 2-6 oak+navy!)
    out["eq_stairs_4"] = _make_stairs_4("woodLight", "woodDark", "woodMid", "gold")
    out["eq_stairs_4_breakfast"] = _make_stairs_4("woodPale", "indigoDeep", "woodLight", "metal")

    # V: 2-cell wide bidirectional dumbwaiter (1.50 m wide x 0.75 m deep)
    W_v = TILE * 2.0
    dw: list[Part] = [
        # Outer brushed-steel vertical shaft housing
        bevel_box("metalDark", W_v - 0.04, 1.06, 0.68, r=0.020, segs=3, c=(0, 0.53, 0)),
        bevel_box("metal", W_v - 0.16, 0.52, 0.56, r=0.012, segs=2, c=(0, 0.54, 0.08)),
        # Recessed lit serving cabin opening facing +Z
        bevel_box("cream", W_v - 0.24, 0.42, 0.48, r=0.010, segs=2, c=(0, 0.55, 0.14)),
        # Sliding stainless hatch top & bottom edge
        bevel_box("metalDark", W_v - 0.20, 0.06, 0.04, r=0.008, segs=2, c=(0, 0.78, 0.34)),
        bevel_box("woodMid", W_v - 0.12, 0.045, 0.24, r=0.010, segs=2, c=(0, 0.33, 0.30)),
        # Illuminated Up / Down indicator triangles on right brass jamb
        bevel_box("iron", 0.095, 0.24, 0.026, r=0.006, segs=2, c=(W_v / 2 - 0.09, 0.58, 0.345)),
        xform(poly_prism("gold", [(0, -0.04), (-0.032, 0.02), (0.032, 0.02)], 0, 0.016), t=(W_v / 2 - 0.09, 0.635, 0.358), rx=90),
        xform(poly_prism("teal", [(0, 0.04), (-0.032, -0.02), (0.032, -0.02)], 0, 0.016), t=(W_v / 2 - 0.09, 0.525, 0.358), rx=90),
        # Top cap cornice
        bevel_box("gold", W_v, 0.048, 0.72, r=0.012, segs=2, c=(0, 1.07, 0)),
    ]
    out["eq_dumbwaiter"] = bake_ao_fast(ground(dw), floor_y=0.0, strength=0.38)

    # A: Rice-ball assembly counter (飯糰組裝檯)
    onigiri_st: list[Part] = [
        *_base_cabinet("sage", "iron", "woodPale", w=0.72, d=0.68, h=TOP),
        # Wooden hangiri rice tub (木桶) with copper hoop
        cylinder("woodLight", 0.155, 0.115, r_top=0.172, bevel=0.012, segs=28, c=(-0.14, TOP, -0.09)),
        torus("amber", 0.165, 0.008, segs=28, tube_segs=8, c=(-0.14, TOP + 0.055, -0.09)),
        sphere("rice", 0.145, 0.055, 0.145, segs=22, rings=10, c=(-0.14, TOP + 0.105, -0.09)),
        # Dark nori sheet box + pork floss ceramic jar + spoon
        bevel_box("nori", 0.18, 0.085, 0.14, r=0.010, segs=2, c=(0.17, TOP + 0.042, -0.14)),
        cylinder("glaze", 0.088, 0.095, bevel=0.010, segs=22, c=(0.18, TOP, 0.12)),
        sphere("amber", 0.072, 0.032, 0.072, segs=16, rings=8, c=(0.18, TOP + 0.095, 0.12)),
        # Bamboo rolling mat flat in front
        bevel_box("woodLight", 0.28, 0.014, 0.22, r=0.005, segs=2, c=(-0.09, TOP + 0.007, 0.16)),
        *[bevel_box("woodMid", 0.26, 0.006, 0.008, r=0.002, segs=1, c=(-0.09, TOP + 0.015, 0.08 + k * 0.032)) for k in range(6)],
    ]
    out["eq_onigiri_station"] = bake_ao_fast(ground(onigiri_st), floor_y=0.0, strength=0.35)

    # N: Prep counter (2-5 備餐檯 — carry up to 3 at once!)
    prep: list[Part] = [
        *_base_cabinet("coral", "iron", "cream", w=0.72, d=0.68, h=TOP),
        # 3 clearly raised staging slots with warm brass frame indicating batch-of-3!
        bevel_box("gold", 0.66, 0.018, 0.44, r=0.008, segs=2, c=(0, TOP + 0.009, 0.02)),
        *[bevel_box("paper", 0.185, 0.024, 0.36, r=0.008, segs=2, c=(ox, TOP + 0.020, 0.02)) for ox in (-0.21, 0.0, 0.21)],
        # Front coral indicator bar with 3 round dots
        bevel_box("coralDeep", 0.48, 0.055, 0.026, r=0.008, segs=2, c=(0, TOP - 0.10, 0.345)),
        *[sphere("gold", 0.022, 0.022, 0.012, segs=12, rings=8, c=(ox, TOP - 0.10, 0.362)) for ox in (-0.12, 0.0, 0.12)],
    ]
    out["eq_prep_counter"] = bake_ao_fast(ground(prep), floor_y=0.0, strength=0.36)

    # J: School-gate grab-and-go stall rack (2-5 攤位架, 6 cubbies matching stallCap=6!)
    stall: list[Part] = [
        bevel_box("woodLight", 0.72, 0.46, 0.62, r=0.018, segs=3, c=(0, 0.23, 0)),
        bevel_box("coral", 0.66, 0.18, 0.020, r=0.006, segs=2, c=(0, 0.26, 0.305)),
        # Angled dual-tier 2x3 clear acrylic display shelf (6 slots!)
        *[bevel_box("woodPale", 0.68, 0.028, 0.26, r=0.008, segs=2, c=(0, sy, sz)) for sy, sz in [(0.50, 0.12), (0.68, -0.10)]],
        *[
            bevel_box("glass", 0.016, 0.11, 0.24, r=0.004, segs=1, c=(ox, sy + 0.06, sz))
            for sy, sz in [(0.50, 0.12), (0.68, -0.10)]
            for ox in (-0.33, -0.11, 0.11, 0.33)
        ],
        # Charming side awning poles + bright striped mini canopy
        *[pipe("woodDark", [(sx * 0.34, 0.44, -0.26), (sx * 0.34, 0.96, -0.26)], 0.018, segs=10) for sx in (-1, 1)],
        *[
            xform(bevel_box("coral" if k % 2 == 0 else "paper", 0.145, 0.032, 0.56, r=0.008, segs=2), t=(-0.29 + k * 0.145, 0.96, -0.04), rx=16)
            for k in range(5)
        ],
    ]
    out["eq_stall_rack"] = bake_ao_fast(ground(stall), floor_y=0.0, strength=0.35)

    # Drink dispensers (unified mature family: L winter melon, L soy milk, M black tea!)
    out["eq_winter_melon_machine"] = _make_drink_dispenser("amber", "amberDeep", "winterMelon", "cream", double_spout=False)
    out["eq_soy_milk_machine"] = _make_drink_dispenser("teal", "tealDeep", "soyMilk", "cream", double_spout=False)
    out["eq_black_tea_machine"] = _make_drink_dispenser("crimson", "crimsonDeep", "teaBlack", "gold", double_spout=True)

    # k: Roadside parked scooter, rider variant, and mint-teal alternate scooter
    out["eq_scooter_parked"] = _make_scooter("coral", "cream", rider=False)
    out["eq_scooter_rider"] = _make_scooter("amber", "cream", rider=True)
    out["eq_scooter_alt"] = _make_scooter("mint", "cream", rider=False)
    return out


def main() -> None:
    book = shared_book()
    t = build_tables()
    rt = write_bundle(OUT_DIR / "tables.glb", OUT_DIR / "tables.json", t, book)
    print(f"tables.glb: {rt['bytes']/1024:.1f} KB, {rt['nodes']} nodes")

    w = make_wares()
    rw = write_bundle(
        OUT_DIR / "wares.glb",
        OUT_DIR / "wares.json",
        w,
        book,
        meta_extra={
            "plateRefDiameter": round(PLATE_DIAMETER, 4),
            "bowlWidthRatio": round(rw_ratio := (w_b := w and 0.80), 4),
            "trayWidthRatio": round(0.42 / PLATE_DIAMETER, 4),
            "paperBagWidthRatio": round(0.39 / PLATE_DIAMETER, 4),
        },
    )
    for k in ["ware_plate_ref", "ware_soup_bowl", "ware_soup_bowl_075", "ware_soup_bowl_085", "ware_soup_bowl_dirty", "ware_tray_large", "ware_paper_bag_open", "ware_takeout_box_open"]:
        d = rw["items"][k]["size"][0]
        print(f"  {k}: width={d:.4f}m ({d/PLATE_DIAMETER:.3f}x plate), tris={rw['items'][k]['tris']}")
    print(f"wares.glb: {rw['bytes']/1024:.1f} KB, {rw['nodes']} nodes")

    e = build_equipment()
    re_ = write_bundle(OUT_DIR / "equipment.glb", OUT_DIR / "equipment.json", e, book)
    print(f"equipment.glb: {re_['bytes']/1024:.1f} KB, {re_['nodes']} nodes")


if __name__ == "__main__":
    main()
