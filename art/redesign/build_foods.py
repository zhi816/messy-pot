"""Build Batch 1 shared food & ingredient models covering ALL items in spec section 2.1.

Outputs (detailed high-poly clay-toy glazed versions matching foods-lite.glb style):
  assets/glb/redesign/foods.glb + foods.json

Run:
  uv run --offline --with numpy python3 art/redesign/build_foods.py
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from build_shared import make_plate_mesh, make_soup_bowl_mesh
from geo import (
    PLATE_DIAMETER,
    Part,
    bake_ao_fast,
    banded_lathe,
    bevel_box,
    capsule,
    catmull_rom,
    cylinder,
    ground,
    pipe,
    recolor,
    sphere,
    torus,
    write_bundle,
    xform,
)
from palettes import shared_book

OUT_DIR = Path(__file__).resolve().parents[2] / "assets" / "glb" / "redesign"


def _cup_drink(liquid_slot: str, band_slot: str, seal_slot: str = "paper", ice: bool = True, straw_slot: str = "coral") -> list[Part]:
    """Generous Taiwanese takeout drink cup (diameter ~0.16 m, height ~0.27 m, clearly readable in hand & 22px!)."""
    prof = [
        (0.0, 0.005), (0.056, 0.005), (0.060, 0.0), (0.064, 0.0),
        (0.076, 0.145), (0.082, 0.215), (0.088, 0.222), (0.080, 0.228),
        (0.0, 0.226),
    ]
    slots = [liquid_slot, liquid_slot, liquid_slot, liquid_slot, liquid_slot, band_slot, seal_slot, seal_slot]
    parts = banded_lathe(prof, slots, segs=36)
    # Crisp sleeve/band accent wrapping middle
    parts.append(cylinder(band_slot, 0.076, 0.058, r_top=0.079, bevel=0.006, segs=32, c=(0, 0.085, 0)))
    # Top translucent sealing film rim ring
    parts.append(torus(seal_slot, 0.083, 0.008, segs=32, tube_segs=8, c=(0, 0.225, 0)))
    if ice:
        for ix, iz, ry in [(-0.028, 0.015, 22), (0.026, -0.020, 68), (0.005, 0.032, 110)]:
            parts.append(xform(bevel_box("coolLight", 0.036, 0.026, 0.036, r=0.008, segs=2), t=(ix, 0.214, iz), ry=ry, rx=14))
    # Thick angled drinking straw
    parts.append(pipe(straw_slot, [(0.016, 0.17, 0.0), (0.026, 0.30, 0.018), (0.045, 0.34, 0.026)], 0.011, segs=12))
    return bake_ao_fast(ground(parts), floor_y=0.0, strength=0.28)


def _scallion_rings(n: int = 10, seed: int = 11, y: float = 0.0, radius: float = 0.075) -> list[Part]:
    rng = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a = k * 2.399 + float(rng.uniform(-0.2, 0.2))
        rr = radius * math.sqrt((k + 0.3) / n)
        sl = "green" if k % 3 else "greenPale"
        out.append(xform(torus(sl, 0.016, 0.006, segs=14, tube_segs=6), t=(math.cos(a) * rr, y + 0.008 + float(rng.uniform(0, 0.01)), math.sin(a) * rr), rx=float(rng.uniform(-22, 22)), rz=float(rng.uniform(-22, 22))))
    return out


def _wonton_piece(slot: str = "paper", fill_slot: str = "porkRaw", scale: float = 1.0) -> list[Part]:
    """Plump pleated Taiwanese wonton: silky skirt tail + round meat belly peeking through."""
    ps = [
        sphere(slot, 0.038, 0.026, 0.034, segs=18, rings=10, c=(0, 0.022, 0.004)),
        sphere(fill_slot, 0.025, 0.018, 0.023, segs=14, rings=8, c=(0, 0.024, 0.010)),
        # Ruffled translucent wrapper tail fold
        xform(bevel_box(slot, 0.068, 0.012, 0.044, r=0.006, segs=2), t=(0, 0.026, -0.028), rx=18),
        xform(bevel_box(slot, 0.048, 0.010, 0.032, r=0.005, segs=2), t=(-0.018, 0.030, -0.036), ry=26, rx=22),
        xform(bevel_box(slot, 0.048, 0.010, 0.032, r=0.005, segs=2), t=(0.018, 0.030, -0.036), ry=-26, rx=22),
    ]
    return xform(ps, s=scale)


def _noodle_swirl(slot: str, y0: float = 0.01, radius: float = 0.095, height: float = 0.045, strands: int = 8) -> list[Part]:
    """Glossy wavy cooked wheat noodle nest."""
    rng = np.random.default_rng(27)
    out = [sphere(slot, radius * 0.92, height * 0.55, radius * 0.88, segs=18, rings=8, c=(0, y0 + height * 0.35, 0))]
    for k in range(strands):
        ph = k * math.tau / strands
        ts = np.linspace(0, math.pi * 1.4, 14)
        rr = radius * (0.42 + 0.48 * np.sin(ts * 0.8))
        pts = [
            (math.cos(ph + t) * r_i, y0 + height * (0.35 + 0.45 * math.sin(t * 1.4 + k)), math.sin(ph + t) * r_i)
            for t, r_i in zip(ts, rr)
        ]
        out.append(pipe(slot, pts, 0.0125 + float(rng.uniform(-0.001, 0.002)), segs=8))
    return out


def _cucumber_slices(n: int = 7, y: float = 0.01, r_spread: float = 0.095, chili: bool = True) -> list[Part]:
    rng = np.random.default_rng(31)
    out = []
    for k in range(n):
        a = k * 2.399
        rr = r_spread * math.sqrt(k / max(n, 1))
        cx, cz = math.cos(a) * rr, math.sin(a) * rr
        tilt_x = float(rng.uniform(-16, 16))
        tilt_z = float(rng.uniform(-16, 16))
        out.extend(
            xform(
                [
                    cylinder("green", 0.048, 0.022, bevel=0.006, segs=18),
                    cylinder("greenPale", 0.038, 0.024, bevel=0.004, segs=16),
                ],
                t=(cx, y + (k % 2) * 0.012, cz),
                rx=tilt_x,
                rz=tilt_z,
            )
        )
    if chili:
        for k in range(5):
            a = k * 1.25 + 0.4
            out.append(sphere("tomato", 0.012, 0.007, 0.010, segs=8, rings=6, c=(math.cos(a) * 0.07, y + 0.032, math.sin(a) * 0.07)))
        for k in range(4):
            a = k * 1.55 + 0.1
            out.append(sphere("eggWhite", 0.010, 0.007, 0.009, segs=8, rings=6, c=(math.cos(a) * 0.045, y + 0.034, math.sin(a) * 0.045)))
    return out


def _open_bag_cradle() -> list[Part]:
    """Open kraft wrap/bag sized 0.39 m (0.96x plate width!) for plated breakfast items."""
    bw, bd = 0.39, 0.32
    return [
        bevel_box("kraft", bw - 0.02, 0.018, bd - 0.02, r=0.008, segs=3, c=(0, 0.009, 0)),
        bevel_box("paper", bw - 0.055, 0.010, bd - 0.055, r=0.005, segs=2, c=(0, 0.020, 0)),
        *[xform(bevel_box("kraft", 0.018, 0.068, bd - 0.02, r=0.006, segs=2), t=(sx * (bw / 2 - 0.008), 0.036, 0), rz=sx * -28) for sx in (-1, 1)],
        xform(bevel_box("kraft", bw - 0.01, 0.080, 0.018, r=0.006, segs=2), t=(0, 0.040, -(bd / 2 - 0.010)), rx=-24),
        xform(bevel_box("kraftDark", bw - 0.02, 0.044, 0.016, r=0.005, segs=2), t=(0, 0.026, bd / 2 - 0.010), rx=30),
    ]


def build_foods() -> dict[str, list[Part]]:
    out: dict[str, list[Part]] = {}
    plate = make_plate_mesh(PLATE_DIAMETER, 0.038, rim_slot="indigo", body_slot="glaze")
    bowl = make_soup_bowl_mesh(0.80, dirty=False)
    bowl_d = PLATE_DIAMETER * 0.80  # 0.3245 m
    bowl_h = bowl_d * 0.44          # 0.1428 m
    soup_y = bowl_h * 0.78          # 0.1114 m (broth sits high so surface & toppings read crystal clear!)

    # ═══════════════ ALLEY DINER (巷口小館) ═══════════════

    # 1. 冬瓜茶杯 (Winter melon tea — golden amber cup, cream-gold band, distinct straw!)
    out["dish_winter_melon_tea"] = _cup_drink("winterMelon", "gold", seal_slot="paper", ice=True, straw_slot="amberDeep")

    # 2. 餛飩 (Raw wontons) & 餛飩湯 (Wonton soup in 0.80x bowl!)
    w_raw = [
        *xform(_wonton_piece("glazeWarm", "porkRaw", 1.18), t=(-0.058, 0.0, 0.02), ry=20),
        *xform(_wonton_piece("glazeWarm", "porkRaw", 1.18), t=(0.058, 0.0, -0.02), ry=-35),
        *xform(_wonton_piece("glazeWarm", "porkRaw", 1.18), t=(0.0, 0.036, 0.058), ry=110),
    ]
    out["item_wonton_raw"] = bake_ao_fast(ground(w_raw), floor_y=0.0, strength=0.38)

    ws = [
        *bowl,
        cylinder("broth", bowl_d * 0.425, 0.016, bevel=0.005, segs=40, c=(0, soup_y - 0.008, 0)),
        # Plump silky floating wontons peeking clearly above golden broth!
        *xform(_wonton_piece("glaze", "porkRaw", 1.05), t=(-0.055, soup_y - 0.008, -0.025), ry=28),
        *xform(_wonton_piece("glaze", "porkRaw", 1.05), t=(0.058, soup_y - 0.008, -0.018), ry=-42),
        *xform(_wonton_piece("glaze", "porkRaw", 1.05), t=(-0.01, soup_y - 0.006, 0.058), ry=140),
        # Vibrant green scallion rings + tiny seaweed curls
        *_scallion_rings(9, seed=731, y=soup_y + 0.004, radius=0.095),
        *xform(bevel_box("nori", 0.028, 0.005, 0.018, r=0.002, segs=1), t=(0.06, soup_y + 0.008, 0.045), ry=35),
        *xform(bevel_box("nori", 0.026, 0.005, 0.016, r=0.002, segs=1), t=(-0.065, soup_y + 0.008, 0.035), ry=-25),
    ]
    out["dish_wonton_soup"] = bake_ao_fast(ground(ws), floor_y=0.0, strength=0.30)

    # 3. 青蔥 (Scallion raw & cut)
    sc_raw = [
        pipe("paper", [(-0.035, 0.02, 0.11), (-0.02, 0.02, 0.03)], 0.016, segs=10),
        pipe("green", [(-0.02, 0.02, 0.03), (-0.005, 0.022, -0.11)], 0.017, segs=10),
        pipe("paper", [(0.0, 0.024, 0.12), (0.005, 0.024, 0.03)], 0.016, segs=10),
        pipe("green", [(0.005, 0.024, 0.03), (0.018, 0.024, -0.11)], 0.017, segs=10),
        pipe("paper", [(0.035, 0.02, 0.10), (0.026, 0.02, 0.02)], 0.016, segs=10),
        pipe("green", [(0.026, 0.02, 0.02), (0.042, 0.022, -0.10)], 0.017, segs=10),
        bevel_box("coral", 0.10, 0.030, 0.024, r=0.008, segs=2, c=(0.005, 0.028, 0.04)),
    ]
    out["item_scallion_raw"] = bake_ao_fast(ground(sc_raw), floor_y=0.0, strength=0.28)
    out["item_scallion_cut"] = bake_ao_fast(ground(_scallion_rings(14, seed=14, y=0.0, radius=0.092)), floor_y=0.0, strength=0.26)

    # 4. 涼拌小黃瓜 (Cold cucumber salad — plated generous portion!)
    cuc_body = [
        xform(capsule("green", 0.042, 0.19, segs=20, rings=6), t=(0, 0.0, 0), rz=90),
        *[xform(capsule("greenDeep", 0.011, 0.145, segs=8, rings=4), t=(0, 0.032 * math.cos(a), 0.032 * math.sin(a)), rz=90) for a in (-0.8, 0.0, 0.8)],
        xform(cylinder("greenPale", 0.025, 0.010, bevel=0.003, segs=14), t=(-0.132, 0.0, 0.0), rz=90),
    ]
    out["item_cucumber_raw"] = bake_ao_fast(ground(xform(cuc_body, t=(0, 0.042, 0), ry=24)), floor_y=0.0, strength=0.32)
    out["dish_cold_cucumber"] = bake_ao_fast(ground([*plate, *_cucumber_slices(9, y=0.020, r_spread=0.115, chili=True)]), floor_y=0.0, strength=0.30)

    # 5. 麵條 (Raw noodle & cooked) + 乾麵 (Dry noodles on plate!)
    out["item_noodle_raw"] = bake_ao_fast(ground(_noodle_swirl("noodle", 0.0, radius=0.10, height=0.06, strands=9)), floor_y=0.0, strength=0.28)
    out["item_noodle_cooked"] = bake_ao_fast(ground(_noodle_swirl("noodleCook", 0.0, radius=0.105, height=0.065, strands=10)), floor_y=0.0, strength=0.30)
    dry_n = [
        *plate,
        cylinder("sauce", 0.128, 0.012, bevel=0.004, segs=36, c=(0, 0.018, 0)),
        *_noodle_swirl("noodleCook", y0=0.022, radius=0.122, height=0.068, strands=12),
        # Glossy minced braised pork ragu crown + crisp bok choy + scallion rings!
        *[sphere("porkCook", 0.024, 0.018, 0.022, segs=12, rings=6, c=(math.cos(k * 1.1) * 0.036, 0.095, math.sin(k * 1.1) * 0.032)) for k in range(6)],
        xform(bevel_box("green", 0.095, 0.018, 0.062, r=0.014, segs=2), t=(-0.09, 0.068, 0.045), rx=22, ry=30),
        *_scallion_rings(7, seed=44, y=0.098, radius=0.065),
    ]
    out["dish_dry_noodles"] = bake_ao_fast(ground(dry_n), floor_y=0.0, strength=0.32)

    # 6. 白飯 (Steamed rice), 滷肉 (Braised pork raw & cooked), 滷肉飯 (in 0.80x bowl!)
    rice_parts = [sphere("rice", 0.115, 0.078, 0.115, segs=24, rings=12, c=(0, 0.056, 0))]
    rng_r = np.random.default_rng(7)
    for k in range(18):
        a = k * 2.399
        rr = 0.088 * math.sqrt(k / 18)
        rice_parts.append(sphere("rice", 0.020, 0.012, 0.014, segs=8, rings=6, c=(math.cos(a) * rr, 0.115 - rr * 0.35, math.sin(a) * rr)))
    out["item_rice_raw"] = bake_ao_fast(ground(rice_parts), floor_y=0.0, strength=0.26)

    pork_raw = [
        # Layered pork belly cut (skin + fat + lean + fat + lean) — unmistakably meat, not soap!
        bevel_box("porkCook", 0.21, 0.014, 0.145, r=0.008, segs=2, c=(0, 0.007, 0)),
        bevel_box("paper", 0.214, 0.020, 0.148, r=0.008, segs=2, c=(0, 0.022, 0)),
        bevel_box("porkRaw", 0.210, 0.020, 0.145, r=0.008, segs=2, c=(0, 0.038, 0)),
        bevel_box("paper", 0.210, 0.014, 0.144, r=0.006, segs=2, c=(0, 0.052, 0)),
        bevel_box("porkRaw", 0.205, 0.016, 0.140, r=0.008, segs=2, c=(0, 0.064, 0)),
    ]
    out["item_braised_pork_raw"] = bake_ao_fast(ground(pork_raw), floor_y=0.0, strength=0.34)

    pork_cook = [
        cylinder("sauce", 0.105, 0.018, bevel=0.006, segs=24, c=(0, 0.0, 0)),
        *[xform(bevel_box("porkCook", 0.044, 0.036, 0.040, r=0.010, segs=2), t=(math.cos(k * 1.05) * 0.055, 0.028 + (k % 2) * 0.018, math.sin(k * 1.05) * 0.052), ry=k * 37) for k in range(8)],
    ]
    out["item_braised_pork_cooked"] = bake_ao_fast(ground(pork_cook), floor_y=0.0, strength=0.30)

    lrf = [
        *bowl,
        # Fluffy white rice mound sized cleanly inside blue rim!
        sphere("rice", bowl_d * 0.40, 0.072, bowl_d * 0.40, segs=30, rings=14, c=(0, soup_y - 0.002, 0)),
        # Glossy dark braised pork sauce draped snugly over center rice peak!
        sphere("sauce", bowl_d * 0.30, 0.036, bowl_d * 0.29, segs=26, rings=10, c=(-0.006, soup_y + 0.048, 0.004)),
        *[xform(bevel_box("porkCook", 0.042, 0.030, 0.036, r=0.009, segs=2), t=(-0.006 + math.cos(k * 0.9) * 0.052, soup_y + 0.074 + (k % 2) * 0.010, 0.006 + math.sin(k * 0.9) * 0.048), ry=k * 43) for k in range(8)],
        # Classic bright yellow pickled radish slices (黃蘿蔔) tucked cleanly on rice shoulder!
        xform(cylinder("radish", 0.040, 0.012, bevel=0.004, segs=18), t=(0.078, soup_y + 0.046, 0.052), rx=26, rz=-22),
        xform(cylinder("radish", 0.038, 0.012, bevel=0.004, segs=18), t=(0.056, soup_y + 0.054, 0.072), rx=22, rz=-14),
        *_scallion_rings(5, seed=91, y=soup_y + 0.084, radius=0.046),
    ]
    out["dish_braised_pork_rice"] = bake_ao_fast(ground(lrf), floor_y=0.0, strength=0.32)

    # 7. 皮蛋豆腐 (Century egg tofu — silky chilled white tofu + dark glossy century egg wedges + soy glaze + scallions!)
    cet_raw = [
        bevel_box("eggWhite", 0.16, 0.082, 0.13, r=0.014, segs=3, c=(-0.03, 0.041, 0)),
        sphere("centuryEgg", 0.052, 0.038, 0.062, segs=16, rings=10, c=(0.075, 0.036, 0)),
    ]
    out["item_century_egg_tofu_raw"] = bake_ao_fast(ground(cet_raw), floor_y=0.0, strength=0.28)
    cet = [
        *plate,
        cylinder("sauce", 0.135, 0.009, bevel=0.003, segs=36, c=(0, 0.017, 0)),
        # Neatly sliced silky white tofu slabs
        *[bevel_box("eggWhite", 0.145, 0.058, 0.046, r=0.009, segs=2, c=(0, 0.050, -0.056 + k * 0.056)) for k in range(3)],
        # Radiant dark glossy century egg wedges showing olive-emerald creamy center
        *[
            xform(
                [
                    sphere("centuryEgg", 0.036, 0.028, 0.044, segs=16, rings=8),
                    sphere("centuryYolk", 0.022, 0.020, 0.024, segs=12, rings=8, c=(0, 0.018, 0)),
                ],
                t=(sx * 0.095, 0.054, sz * 0.050),
                rz=sx * -18,
            )
            for sx, sz in [(-1, -1), (1, -1), (-1, 1), (1, 1)]
        ],
        # Light pork floss tuft & green scallion crown on top of tofu!
        sphere("amber", 0.038, 0.020, 0.032, segs=12, rings=8, c=(0, 0.088, 0)),
        *_scallion_rings(6, seed=55, y=0.086, radius=0.068),
    ]
    out["dish_century_egg_tofu"] = bake_ao_fast(ground(cet), floor_y=0.0, strength=0.30)

    # 8. 牛肉 (Raw & cut) + 牛肉麵 (Beef noodles in 0.80x bowl!)
    beef_raw = [
        bevel_box("beefRaw", 0.21, 0.072, 0.15, r=0.022, segs=3, c=(0, 0.036, 0)),
        # Flush inlaid marbling ribbons seated snugly inside top contour (no floating sticks!)
        *[xform(bevel_box("paper", 0.135, 0.006, 0.013, r=0.003, segs=1), t=(0, 0.070, -0.034 + k * 0.034), ry=18) for k in range(3)],
    ]
    out["item_beef_raw"] = bake_ao_fast(ground(beef_raw), floor_y=0.0, strength=0.32)
    beef_cut = [xform(bevel_box("beefRaw", 0.070, 0.054, 0.066, r=0.016, segs=2), t=(ox, 0.027, oz), ry=ry) for ox, oz, ry in [(-0.052, 0.015, 22), (0.054, -0.022, -30), (0.004, 0.068, 70)]]
    out["item_beef_cut"] = bake_ao_fast(ground(beef_cut), floor_y=0.0, strength=0.28)

    bn = [
        *bowl,
        cylinder("brothBeef", bowl_d * 0.425, 0.018, bevel=0.005, segs=40, c=(0, soup_y - 0.008, 0)),
        *_noodle_swirl("noodleCook", y0=soup_y - 0.018, radius=0.118, height=0.042, strands=10),
        # 3 hearty glistening braised beef chunks!
        *[
            xform(bevel_box("beefCook", 0.072, 0.046, 0.058, r=0.018, segs=3), t=(ox, soup_y + 0.026, oz), ry=ry)
            for ox, oz, ry in [(-0.055, -0.025, 24), (0.060, -0.020, -35), (0.005, 0.062, 75)]
        ],
        # Crisp bright green bok choy leaf & scallion rings
        xform(bevel_box("green", 0.078, 0.018, 0.052, r=0.012, segs=2), t=(-0.065, soup_y + 0.028, 0.052), ry=-28, rx=16),
        *_scallion_rings(8, seed=88, y=soup_y + 0.020, radius=0.095),
    ]
    out["dish_beef_noodles"] = bake_ao_fast(ground(bn), floor_y=0.0, strength=0.32)

    # ═══════════════ BREAKFAST SHOP (早安早餐店) ═══════════════

    # 9. 豆漿杯 (Soy milk — creamy warm ivory cup, teal breakfast band, unmistakable vs milk tea & black tea!)
    out["dish_soy_milk"] = _cup_drink("soyMilk", "teal", seal_slot="paper", ice=False, straw_slot="tealDeep")

    # 10. 紅茶杯 (Black tea — deep ruby amber cup, crimson/cream band, ice & coral straw!)
    out["dish_black_tea"] = _cup_drink("teaBlack", "crimson", seal_slot="paper", ice=True, straw_slot="gold")

    # 11. 吐司 (Raw & toasted), 生菜 (Raw & cut), 三明治 (Classic Taiwanese triangle sandwich in 0.96x open paper cradle!)
    out["item_toast_raw"] = bake_ao_fast(ground([bevel_box("dough", 0.18, 0.044, 0.18, r=0.016, segs=3, c=(0, 0.022, 0)), bevel_box("paper", 0.15, 0.016, 0.15, r=0.007, segs=2, c=(0, 0.041, 0))]), floor_y=0.0, strength=0.25)
    out["item_toast_cooked"] = bake_ao_fast(ground([bevel_box("crust", 0.18, 0.046, 0.18, r=0.016, segs=3, c=(0, 0.023, 0)), bevel_box("toast", 0.15, 0.016, 0.15, r=0.007, segs=2, c=(0, 0.043, 0)), bevel_box("yolk", 0.048, 0.018, 0.048, r=0.007, segs=2, c=(0.01, 0.056, 0.0))]), floor_y=0.0, strength=0.28)

    lett_raw = [sphere("greenPale", 0.095, 0.088, 0.095, segs=20, rings=10, c=(0, 0.082, 0))]
    for k in range(5):
        a = k * math.tau / 5
        lett_raw.append(xform(sphere("green", 0.068, 0.075, 0.036, segs=14, rings=8), t=(math.sin(a) * 0.058, 0.078, math.cos(a) * 0.058), ry=math.degrees(a)))
    out["item_lettuce_raw"] = bake_ao_fast(ground(lett_raw), floor_y=0.0, strength=0.28)
    out["item_lettuce_cut"] = bake_ao_fast(ground([xform(bevel_box("greenPale" if k % 2 else "green", 0.11, 0.016, 0.085, r=0.010, segs=2), t=((k - 1) * 0.035, 0.015 + k * 0.012, (k % 2 - 0.5) * 0.03), ry=k * 42) for k in range(3)]), floor_y=0.0, strength=0.26)

    def _triangle_sandwich_half() -> list[Part]:
        tri = [(-0.095, -0.075), (0.095, -0.075), (0.0, 0.095)]
        def layer(sl: str, y0: float, y1: float) -> Part:
            from geo import poly_prism
            return poly_prism(sl, tri, y0, y1)
        return [
            layer("crust", 0.0, 0.010),
            layer("paper", 0.010, 0.028),
            layer("green", 0.028, 0.042),
            layer("porkRaw", 0.042, 0.054),
            layer("yolk", 0.054, 0.068),
            layer("tomato", 0.068, 0.078),
            layer("paper", 0.078, 0.098),
            layer("crust", 0.098, 0.108),
        ]
    sw = [
        *_open_bag_cradle(),
        # Two crisp triangle sandwich halves laid slightly fanned facing UP so colorful multi-layers pop straight at the camera!
        *xform(_triangle_sandwich_half(), t=(-0.068, 0.044, -0.012), rx=-18, ry=-16, rz=14),
        *xform(_triangle_sandwich_half(), t=(0.072, 0.062, 0.018), rx=-28, ry=14, rz=-12),
    ]
    out["dish_sandwich"] = bake_ao_fast(ground(sw), floor_y=0.0, strength=0.32)

    # 12. 肉鬆 (Pork floss) & 飯糰 (Taiwanese oblong WHITE rice ball cut open showing pork floss, inside a folded paper bag — NO nori!)
    floss = [sphere("amber", 0.095, 0.048, 0.088, segs=18, rings=10, c=(0, 0.036, 0))]
    rng_f = np.random.default_rng(15)
    for k in range(28):
        a = k * 2.399
        rr = 0.090 * math.sqrt(k / 28)
        floss.append(
            xform(
                pipe("crust" if k % 2 else "amber", [(-0.022, 0, 0), (0, 0.009, 0.008), (0.022, 0.002, -0.006)], 0.0095, segs=6),
                t=(math.cos(a) * rr, 0.072 - rr * 0.30 + float(rng_f.uniform(-0.008, 0.014)), math.sin(a) * rr),
                rx=float(rng_f.uniform(-35, 35)),
                ry=float(rng_f.uniform(0, 180)),
            )
        )
    out["item_pork_floss"] = bake_ao_fast(ground(floss), floor_y=0.0, strength=0.36)

    # Warm high-contrast kraft breakfast paper bag cradling snowy white Taiwanese rice ball (ZERO nori!)
    rb_bag = [
        bevel_box("kraft", 0.36, 0.018, 0.26, r=0.008, segs=2, c=(0.0, 0.009, 0.0)),
        bevel_box("kraftDark", 0.34, 0.008, 0.24, r=0.004, segs=2, c=(0.0, 0.018, 0.0)),
        # Rear folded kraft sleeve wrapping left/lower half of rice ball for bold contrast vs white rice!
        xform(bevel_box("kraft", 0.19, 0.15, 0.016, r=0.006, segs=2), t=(-0.082, 0.076, -0.104), rx=-12),
        xform(bevel_box("kraft", 0.19, 0.105, 0.016, r=0.006, segs=2), t=(-0.082, 0.056, 0.104), rx=16),
        xform(bevel_box("kraft", 0.016, 0.132, 0.215, r=0.006, segs=2), t=(-0.175, 0.068, 0.0), rz=-14),
        # Crisp cream rolled-cuff stripe around paper bag opening
        xform(bevel_box("paper", 0.192, 0.024, 0.020, r=0.005, segs=2), t=(-0.082, 0.134, -0.112), rx=-12),
        xform(bevel_box("paper", 0.192, 0.022, 0.020, r=0.005, segs=2), t=(-0.082, 0.098, 0.114), rx=16),
        xform(bevel_box("paper", 0.020, 0.024, 0.220, r=0.005, segs=2), t=(-0.184, 0.122, 0.0), rz=-14),
        # Retro crimson band on kraft sleeve
        xform(bevel_box("coral", 0.036, 0.11, 0.020, r=0.004, segs=1), t=(-0.11, 0.062, 0.112), rx=16),
    ]
    # Plump oblong white glutinous rice ball sliced OPEN near middle showing vibrant golden pork floss, cruller & radish!
    rng_rb = np.random.default_rng(121)
    rb_grains = []
    for k in range(38):
        ang = float(rng_rb.uniform(0, math.tau))
        ux = float(rng_rb.uniform(-0.145, 0.045))
        rr_env = 0.082 * math.sqrt(max(0.10, 1.0 - ((ux + 0.05) / 0.15) ** 2))
        rb_grains.append(
            sphere(
                "rice",
                0.017, 0.013, 0.015, segs=8, rings=6,
                c=(ux, 0.102 + math.sin(ang) * rr_env, math.cos(ang) * rr_env),
            )
        )
    # Rich generous golden-amber pork floss (肉鬆) filling bursting straight from the cut plane!
    floss_fill = [sphere("amber", 0.058, 0.064, 0.066, segs=16, rings=10, c=(0.052, 0.106, 0.0))]
    for k in range(24):
        a = k * 2.399
        floss_fill.append(
            xform(
                pipe("crustDark" if k % 3 == 0 else "amber", [(-0.020, 0, 0), (0, 0.010, 0.008), (0.020, -0.004, -0.006)], 0.010, segs=6),
                t=(0.082 + float(rng_rb.uniform(-0.010, 0.022)), 0.104 + math.sin(a) * 0.042, math.cos(a) * 0.046),
                rx=float(rng_rb.uniform(-45, 45)), ry=float(rng_rb.uniform(0, 180)),
            )
        )
    rb = [
        *rb_bag,
        # Main oblong white rice roll body (plump snowy oval, ZERO nori!)
        xform(capsule("rice", 0.085, 0.118, segs=28, rings=10), t=(-0.068, 0.102, 0.0), rz=90),
        *rb_grains,
        # Subtle white rice collar framing the bold cut cross-section right near center!
        xform(torus("rice", 0.072, 0.022, segs=26, tube_segs=8), t=(0.036, 0.102, 0.0), rz=90),
        *floss_fill,
        # Crispy dark-golden cruller (油條) & bright yellow pickled radish clearly visible in cut cross-section
        xform(cylinder("crustDark", 0.028, 0.068, bevel=0.008, segs=14), t=(0.074, 0.120, 0.032), rz=90),
        xform(cylinder("radish", 0.024, 0.056, bevel=0.007, segs=12), t=(0.078, 0.072, 0.028), rz=90),
        # Second sliced half laid tilted open facing UP so overhead game camera clearly reads white rice ring + amber floss!
        xform(
            [
                cylinder("rice", 0.082, 0.054, bevel=0.015, segs=26),
                sphere("amber", 0.052, 0.034, 0.050, segs=16, rings=8, c=(0.0, 0.036, -0.004)),
                *[xform(pipe("crustDark" if j % 2 else "amber", [(-0.018, 0, 0), (0, 0.008, 0.007), (0.018, 0, -0.006)], 0.009, segs=6), t=(math.cos(j * 1.3) * 0.028, 0.058, math.sin(j * 1.3) * 0.028), ry=j * 50) for j in range(6)],
                xform(cylinder("crustDark", 0.022, 0.032, bevel=0.006, segs=12), t=(0.026, 0.044, 0.020)),
                sphere("radish", 0.021, 0.020, 0.021, segs=10, rings=6, c=(-0.024, 0.044, 0.026)),
            ],
            t=(0.118, 0.056, 0.046), rx=34, rz=-20,
        ),
    ]
    out["dish_rice_ball"] = bake_ao_fast(ground(rb), floor_y=0.0, strength=0.32)

    # 13. 蛋餅皮 (Raw crepe skin), 蛋 (Raw & fried egg), 蛋餅 (Rolled flat Taiwanese egg crepe cut into angled segments!)
    cr_raw = [
        cylinder("dough", 0.135, 0.016, bevel=0.006, segs=32, c=(0, 0.0, 0)),
        *_scallion_rings(6, seed=101, y=0.012, radius=0.095),
    ]
    out["item_crepe_skin_raw"] = bake_ao_fast(ground(cr_raw), floor_y=0.0, strength=0.22)

    out["item_egg_raw"] = bake_ao_fast(ground([sphere("eggWhite", 0.066, 0.086, 0.066, segs=24, rings=14, c=(0, 0.082, 0))]), floor_y=0.0, strength=0.24)
    out["item_egg_cooked"] = bake_ao_fast(
        ground([
            cylinder("eggWhite", 0.105, 0.020, bevel=0.009, segs=28, c=(0, 0.0, 0)),
            sphere("yolk", 0.044, 0.028, 0.044, segs=20, rings=10, c=(0.012, 0.024, -0.008)),
        ]),
        floor_y=0.0,
        strength=0.24,
    )

    def _crepe_segment(seg_w: float = 0.072) -> list[Part]:
        """Horizontal flattened rolled Taiwanese egg crepe segment (NOT an upright sushi cylinder!)."""
        # Built lying along X, flattened oval profile (wider in Z than tall in Y), golden blistered skin + bright yellow egg + green scallions!
        ps: list[Part] = [
            # Outer thin pale-dough crepe skin folded snugly as a flat roll
            bevel_box("dough", seg_w, 0.044, 0.108, r=0.019, segs=3, c=(0, 0.022, 0)),
            # Subtle toasted golden-brown pan-seared blister patches on top of crepe skin
            bevel_box("crust", seg_w * 0.72, 0.010, 0.056, r=0.004, segs=2, c=(0.004, 0.041, -0.008)),
            bevel_box("crust", seg_w * 0.44, 0.009, 0.036, r=0.004, segs=2, c=(-0.006, 0.041, 0.026)),
            # Bright unmistakable yellow egg sheet folded inside & peeking cleanly from both cut faces!
            bevel_box("yolk", seg_w + 0.005, 0.028, 0.088, r=0.010, segs=2, c=(0, 0.022, 0)),
            # Folded inner pale crepe spiral lip visible on the cut ends so it unmistakably reads as a rolled crepe
            bevel_box("dough", seg_w + 0.009, 0.010, 0.056, r=0.004, segs=2, c=(0, 0.023, -0.008)),
            # Vibrant green scallion flecks embedded on BOTH cut sides and peeking through the top skin!
            sphere("green", 0.011, 0.007, 0.011, segs=8, rings=6, c=(-0.012, 0.044, 0.010)),
            sphere("greenPale", 0.010, 0.007, 0.010, segs=8, rings=6, c=(0.014, 0.044, -0.014)),
            sphere("green", 0.011, 0.008, 0.012, segs=8, rings=6, c=(seg_w / 2 + 0.003, 0.025, 0.024)),
            sphere("green", 0.011, 0.008, 0.011, segs=8, rings=6, c=(seg_w / 2 + 0.003, 0.018, -0.022)),
            sphere("green", 0.011, 0.008, 0.011, segs=8, rings=6, c=(-seg_w / 2 - 0.003, 0.026, -0.018)),
        ]
        return ps

    crepe_pieces = []
    # Lay 4 soft rolled egg crepe segments closely side-by-side horizontally along tray, slightly angled so egg + scallions pop!
    for k in range(4):
        cx = -0.108 + k * 0.072
        cz = (k % 2 - 0.5) * 0.012 - 0.004
        crepe_pieces.extend(
            xform(
                _crepe_segment(0.068),
                t=(cx, 0.024, cz),
                ry=-16 + k * 5,
                rz=3 if k % 2 == 0 else -3,
            )
        )
    # Soft glossy smooth soy-paste drizzle hugging tightly along top of crepe rolls (NO stiff angular wire!)
    drizzle_pts = catmull_rom(
        [(-0.126, 0.067, -0.018), (-0.088, 0.070, 0.018), (-0.044, 0.071, -0.018), (0.0, 0.071, 0.018), (0.046, 0.070, -0.016), (0.092, 0.069, 0.016), (0.122, 0.066, -0.010)],
        steps_per_seg=6,
    )
    crepe_pieces.append(pipe("sauce", drizzle_pts, 0.0052, segs=8))
    out["dish_egg_crepe"] = bake_ao_fast(ground([*_open_bag_cradle(), *crepe_pieces]), floor_y=0.0, strength=0.30)

    # 14. 蘿蔔糕 (Raw block & golden seared breakfast radish cake in open paper cradle!)
    out["item_radish_cake_raw"] = bake_ao_fast(ground([bevel_box("paper", 0.21, 0.095, 0.145, r=0.016, segs=3, c=(0, 0.0475, 0))]), floor_y=0.0, strength=0.25)
    rc_slices = []
    for k in range(3):
        cx = -0.095 + k * 0.095
        rc_slices.extend(
            xform(
                [
                    bevel_box("glazeWarm", 0.082, 0.044, 0.165, r=0.012, segs=3, c=(0, 0.022, 0)),
                    bevel_box("crust", 0.068, 0.012, 0.145, r=0.006, segs=2, c=(0, 0.044, 0)),
                    bevel_box("crustDark", 0.052, 0.008, 0.120, r=0.004, segs=1, c=(0, 0.048, 0)),
                ],
                t=(cx, 0.028, 0.0),
                rz=(k - 1) * -6,
                ry=(k - 1) * 5,
            )
        )
    out["dish_radish_cake"] = bake_ao_fast(ground([*_open_bag_cradle(), *rc_slices]), floor_y=0.0, strength=0.30)

    # 15. 漢堡包 (Bun), 豬排 (Pork chop raw & seared), 豬排漢堡 (Pork burger!)
    bun_bot = cylinder("crust", 0.105, 0.042, r_top=0.108, bevel=0.014, segs=28, c=(0, 0.0, 0))
    bun_top = [
        sphere("crust", 0.108, 0.068, 0.108, segs=28, rings=12, c=(0, 0.012, 0)),
        *[sphere("paper", 0.009, 0.006, 0.014, segs=6, rings=4, c=(math.cos(k * 1.1) * 0.052, 0.068 + (0.01 if k % 2 else 0.0), math.sin(k * 1.1) * 0.052)) for k in range(8)],
    ]
    out["item_bun_raw"] = bake_ao_fast(ground([bun_bot, *xform(bun_top, t=(0, 0.048, 0))]), floor_y=0.0, strength=0.28)
    out["item_pork_chop_raw"] = bake_ao_fast(ground([bevel_box("porkRaw", 0.21, 0.042, 0.16, r=0.018, segs=3, c=(0, 0.021, 0))]), floor_y=0.0, strength=0.26)
    pork_chop_c = [
        bevel_box("porkCook", 0.20, 0.044, 0.155, r=0.018, segs=3, c=(0, 0.022, 0)),
        # Flush inlaid sear lines seated cleanly inside beveled chop surface
        *[xform(bevel_box("sauce", 0.125, 0.006, 0.013, r=0.003, segs=1), t=(0, 0.043, -0.036 + k * 0.036), ry=20) for k in range(3)],
    ]
    out["item_pork_chop_cooked"] = bake_ao_fast(ground(pork_chop_c), floor_y=0.0, strength=0.28)

    burger = [
        *_open_bag_cradle(),
        *xform([bun_bot], t=(0, 0.024, 0)),
        *xform(pork_chop_c, t=(0, 0.064, 0), s=0.92),
        xform(bevel_box("green", 0.20, 0.020, 0.18, r=0.010, segs=2), t=(0, 0.106, 0), ry=24),
        xform(cylinder("tomato", 0.088, 0.016, bevel=0.005, segs=24), t=(0, 0.118, 0)),
        *xform(bun_top, t=(0, 0.128, 0)),
    ]
    out["dish_pork_burger"] = bake_ao_fast(ground(burger), floor_y=0.0, strength=0.30)
    return out


def main() -> None:
    book = shared_book()
    foods = build_foods()
    res = write_bundle(OUT_DIR / "foods.glb", OUT_DIR / "foods.json", foods, book)
    print(f"foods.glb: {res['bytes']/1024:.1f} KB, {res['nodes']} nodes")
    for k, v in res["items"].items():
        print(f"  {k:28s} size={v['size']} tris={v['tris']}")


if __name__ == "__main__":
    main()
