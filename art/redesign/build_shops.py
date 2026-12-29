"""Build Batch 2: 12 completely distinct Taiwanese shop architectural shells (1-1..1-6, 2-1..2-6).

CRITICAL RULES:
  - Reads exact grids from art/redesign/maps/<id>.json (snapshot of grok/issue-72-redesign-spec 418cae0).
  - ONLY architecture and exterior/wall decor! NO counters (=), tables (t), chairs (h), crates (1..9),
    boards (C), stoves (S/G), machines (L/M), sinks (W), racks (D/B), bins (T), host mats (H),
    coolers (R), storage racks (U), onigiri (A), prep (N), stall (J), dumbwaiters (V), stairs (X), or food!
  - Every walkable cell (., ,, H, X) is 100% flat unobstructed floor. NO divider lines or floor borders!
  - Foreground (bottom/camera) walls kept low so players, guests, and stations are never occluded.
  - Zero real brands, shop names, or school names (2-5 uses fictional '梧桐國小' relief crest).
  - High-detail versions (no tri cap yet; lite versions follow after Claude review).

Outputs:
  assets/glb/redesign/shops/<id>.glb + <id>.json

Run:
  uv run --offline --with numpy python3 art/redesign/build_shops.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Callable

import numpy as np

from geo import (
    TILE,
    Part,
    bake_ao_fast,
    bevel_box,
    box,
    capsule,
    corrugated_panel,
    cylinder,
    ground,
    pipe,
    poly_prism,
    quad,
    rolling_shutter,
    sphere,
    torus,
    write_bundle,
    xform,
)
from palettes import SHOP_PALETTES, shop_book

ROOT = Path(__file__).resolve().parents[2]
MAPS_DIR = Path(__file__).resolve().parent / "maps"
OUT_DIR = ROOT / "assets" / "glb" / "redesign" / "shops"

# Cell classification
WALK_FLOOR = set(".,HX")
EQUIPMENT_FLOOR = set("=123456789CSGLMWTDBPNJRAUVk")
SHOP_SOLID = set("#E")
VOID_CELL = set("_")


def wx(W: int, col: float) -> float:
    return (col - (W - 1) / 2.0) * TILE


def wz(H: int, row: float) -> float:
    return (row - (H - 1) / 2.0) * TILE


def load_map(level_id: str) -> dict:
    return json.loads((MAPS_DIR / f"{level_id}.json").read_text(encoding="utf-8"))


# ─────────────────────── REUSABLE ARCHITECTURAL PROPS (DECOR ONLY) ───────────────────────


def _floor_cell(slot: str, W: int, H: int, x: int, y: int, top_y: float = 0.0, thick: float = 0.14) -> Part:
    """Clean seamless flat floor tile slab extending downward to prevent any gaps/leaks."""
    cx, cz = wx(W, x), wz(H, y)
    return box(slot, TILE + 0.004, thick, TILE + 0.004, c=(cx, top_y - thick / 2.0, cz), mix=0.04, bottom=False)


def _floor_rect(
    slot: str,
    W: int,
    H: int,
    cells: list[tuple[int, int]],
    top_y: float = 0.0,
    thick: float = 0.16,
    checker_slot: str | None = None,
) -> list[Part]:
    """Emit solid floor slabs for exact list of cells. Optional subtle checker keeps material cohesive (NO divider lines!)."""
    out = []
    for x, y in cells:
        sl = checker_slot if (checker_slot and (x + y) % 2 == 1) else slot
        out.append(_floor_cell(sl, W, H, x, y, top_y=top_y, thick=thick))
    return out


def _wall_block(
    W: int,
    H: int,
    x: int,
    y: int,
    h: float,
    upper: str = "wall",
    wain: str = "wain",
    cap: str = "cap",
    wain_h: float = 0.42,
    inset: float = 0.0,
    corrugated: bool = False,
) -> list[Part]:
    """Architectural wall segment occupying cell (x, y) — unmistakably wall/pillar, NEVER a counter (=)."""
    cx, cz = wx(W, x), wz(H, y)
    sz = TILE - inset
    parts = [
        # Lower wainscoting base + kick plinth
        bevel_box("kick", sz + 0.01, 0.08, sz + 0.01, r=0.008, segs=1, c=(cx, 0.04, cz)),
    ]
    if h <= wain_h + 0.10:
        parts.append(bevel_box(wain, sz, max(h - 0.10, 0.12), sz, r=0.014, segs=2, c=(cx, 0.08 + max(h - 0.10, 0.12) / 2, cz)))
    else:
        parts.append(bevel_box(wain, sz, wain_h - 0.08, sz, r=0.012, segs=2, c=(cx, 0.08 + (wain_h - 0.08) / 2, cz)))
        parts.append(bevel_box("trim", sz + 0.036, 0.048, sz + 0.036, r=0.010, segs=2, c=(cx, wain_h, cz)))
        uh = h - wain_h - 0.08
        parts.append(bevel_box(upper, sz, uh, sz, r=0.014, segs=2, c=(cx, wain_h + 0.02 + uh / 2, cz)))
        # Subtle recessed architectural molding reveal band near top of upper wall so walls look tailored, not plain cubes!
        if uh > 0.42:
            parts.append(bevel_box("trim", sz + 0.024, 0.032, sz + 0.024, r=0.008, segs=1, c=(cx, h - 0.14, cz)))
        if corrugated:
            parts.append(corrugated_panel("wainB", sz - 0.04, h - 0.14, depth=0.028, ribs=5, c=(cx, 0.08 + (h - 0.14) / 2, cz + sz / 2 + 0.006)))
    # Stepped chamfered coping cap clearly signaling structural wall (not flat tabletop!)
    parts.append(bevel_box(cap, sz + 0.052, 0.068, sz + 0.052, r=0.014, segs=2, c=(cx, h - 0.015, cz)))
    return parts


def _pillar(cx: float, cz: float, h: float, w: float = 0.28, body: str = "wain", cap: str = "cap", base: str = "trim") -> list[Part]:
    """Square architectural column / arcade pier."""
    return [
        bevel_box(base, w + 0.09, 0.16, w + 0.09, r=0.016, segs=2, c=(cx, 0.08, cz)),
        bevel_box(body, w, max(h - 0.26, 0.2), w, r=0.018, segs=2, c=(cx, 0.16 + max(h - 0.26, 0.2) / 2, cz)),
        bevel_box(cap, w + 0.11, 0.11, w + 0.11, r=0.018, segs=2, c=(cx, h - 0.055, cz)),
    ]


def _door_frame(cx: float, cz: float, h: float = 1.38, width: float = 0.68, rot_y: float = 0.0, jamb: str = "woodDark", lintel: str = "trim", mat: str = "cloth") -> list[Part]:
    """Clear open guest entrance doorway frame (no closed door blocking sightline)."""
    ps = [
        bevel_box(jamb, 0.11, h, 0.16, r=0.014, segs=2, c=(-width / 2, h / 2, 0)),
        bevel_box(jamb, 0.11, h, 0.16, r=0.014, segs=2, c=(width / 2, h / 2, 0)),
        bevel_box(lintel, width + 0.24, 0.16, 0.22, r=0.018, segs=2, c=(0, h + 0.04, 0)),
        bevel_box(jamb, width + 0.30, 0.06, 0.26, r=0.012, segs=2, c=(0, h + 0.14, 0)),
        # Welcoming warm brass threshold strip flush on floor (tiny height, clearly entry)
        bevel_box("gold", width - 0.04, 0.012, 0.18, r=0.004, segs=1, c=(0, 0.006, 0)),
        # Subtle welcome transom glass panel above head height
        bevel_box("glass", width - 0.06, 0.22, 0.04, r=0.006, segs=1, c=(0, h - 0.15, 0)),
        bevel_box("shine", width - 0.14, 0.06, 0.045, r=0.004, segs=1, c=(0, h - 0.14, 0)),
    ]
    return xform(ps, t=(cx, 0.0, cz), ry=rot_y)


def _window_insert(cx: float, cy: float, cz: float, w: float = 0.60, h: float = 0.62, ry: float = 0.0, frame: str = "woodDark", panes: int = 2) -> list[Part]:
    ps = [
        bevel_box(frame, w + 0.10, h + 0.10, 0.10, r=0.012, segs=2, c=(0, 0, 0)),
        bevel_box("glass", w, h, 0.05, r=0.006, segs=1, c=(0, 0, 0.025)),
        bevel_box("shine", w * 0.26, h * 0.72, 0.058, r=0.004, segs=1, c=(-w * 0.22, 0.03, 0.028)),
        bevel_box(frame, w + 0.16, 0.055, 0.16, r=0.010, segs=2, c=(0, -h / 2 - 0.03, 0.03)),
    ]
    for k in range(1, panes):
        ox = -w / 2 + w * k / panes
        ps.append(bevel_box(frame, 0.036, h, 0.075, r=0.005, segs=1, c=(ox, 0, 0.025)))
    ps.append(bevel_box(frame, w, 0.032, 0.072, r=0.005, segs=1, c=(0, 0.05, 0.025)))
    return xform(ps, t=(cx, cy, cz), ry=ry)


def _awning_strip(cx: float, cy: float, cz: float, length: float, depth: float = 0.56, slope_deg: float = 20, slot_a: str = "cloth", slot_b: str = "trim", stripes: int = 6, ry: float = 0.0) -> list[Part]:
    """Scalloped Taiwanese striped canvas awning."""
    sw = length / stripes
    ps = []
    for k in range(stripes):
        sl = slot_a if k % 2 == 0 else slot_b
        ox = -length / 2 + sw * (k + 0.5)
        ps.append(bevel_box(sl, sw - 0.006, 0.036, depth, r=0.012, segs=2, c=(ox, 0, depth / 2)))
        # Rounded scalloped front flap hanging vertically
        ps.append(sphere(sl, sw * 0.49, 0.095, 0.028, segs=14, rings=6, c=(ox, -0.05, depth - 0.01)))
    return xform(ps, t=(cx, cy, cz), rx=slope_deg, ry=ry)


def _potted_plant(cx: float, cz: float, scale: float = 1.0, pot_slot: str = "pot", leaf_slot: str = "leaf", tall: bool = False) -> list[Part]:
    """Decorative exterior/corner terracotta potted plant (NOT on walkable floor!)."""
    ps = [
        cylinder(pot_slot, 0.13, 0.22, r_top=0.18, bevel=0.016, segs=20, c=(0, 0.0, 0)),
        cylinder("potDeep", 0.185, 0.042, bevel=0.010, segs=20, c=(0, 0.19, 0)),
        cylinder("kick", 0.15, 0.018, bevel=0.004, segs=16, c=(0, 0.21, 0)),
    ]
    if tall:
        ps.append(pipe("woodDark", [(0, 0.20, 0), (0.02, 0.62, -0.02)], [0.028, 0.022], segs=10))
        for dx, dy, dz, r_l, sl in [(0, 0.72, 0, 0.22, leaf_slot), (0.14, 0.62, 0.08, 0.16, "leafB"), (-0.13, 0.64, -0.09, 0.17, "leafDark"), (0.04, 0.84, -0.06, 0.15, "leafB")]:
            ps.append(sphere(sl, r_l, r_l * 0.85, r_l, segs=16, rings=10, c=(dx, dy, dz)))
    else:
        for k in range(5):
            a = k * math.tau / 5
            ps.append(xform(sphere(leaf_slot if k % 2 == 0 else "leafB", 0.11, 0.06, 0.18, segs=12, rings=8), t=(math.sin(a) * 0.08, 0.30, math.cos(a) * 0.08), ry=math.degrees(a), rx=-28))
        ps.append(sphere("leafDark", 0.10, 0.10, 0.10, segs=12, rings=8, c=(0, 0.34, 0)))
    return xform(ps, t=(cx, 0.0, cz), s=scale)


def _planter_box(cx: float, cz: float, sx: float = 0.68, sz: float = 0.42, h: float = 0.34, body: str = "brick", leaf: str = "leaf") -> list[Part]:
    """Low terracotta/brick planter box (ideal for 2-3 open arcade ends!)."""
    ps = [
        bevel_box(body, sx, h, sz, r=0.018, segs=2, c=(0, h / 2, 0)),
        bevel_box("trim", sx + 0.05, 0.05, sz + 0.05, r=0.012, segs=2, c=(0, h, 0)),
        bevel_box("kick", sx - 0.08, 0.03, sz - 0.08, r=0.008, segs=1, c=(0, h + 0.015, 0)),
    ]
    n_bushes = max(2, int(round(sx / 0.28)))
    for k in range(n_bushes):
        ox = -sx * 0.32 + sx * 0.64 * k / max(n_bushes - 1, 1)
        sl = leaf if k % 2 == 0 else "leafB"
        ps.append(sphere(sl, 0.15, 0.14, 0.14, segs=14, rings=8, c=(ox, h + 0.12, (k % 2 - 0.5) * 0.03)))
        ps.append(sphere("petalA" if k % 2 == 0 else "petalB", 0.032, 0.028, 0.032, segs=8, rings=6, c=(ox + 0.04, h + 0.22, 0.04)))
    return xform(ps, t=(cx, 0.0, cz))


def _lantern(cx: float, cy: float, cz: float, slot: str = "red", glow: str = "bulb", scale: float = 1.0) -> list[Part]:
    ps = [
        pipe("iron", [(0, 0.20, 0), (0, 0.38, 0)], 0.009, segs=6),
        cylinder("gold", 0.055, 0.026, bevel=0.006, segs=16, c=(0, 0.16, 0)),
        sphere(slot, 0.125, 0.165, 0.125, segs=20, rings=12, c=(0, 0.0, 0)),
        torus(glow, 0.12, 0.008, segs=20, tube_segs=6, c=(0, 0.0, 0)),
        cylinder("gold", 0.052, 0.024, bevel=0.006, segs=16, c=(0, -0.175, 0)),
        pipe("gold", [(0, -0.17, 0), (0, -0.28, 0)], 0.011, segs=8),
    ]
    return xform(ps, t=(cx, cy, cz), s=scale)


def _hanging_lamp(cx: float, cy: float, cz: float, cord_top: float, shade: str = "lamp", bulb: str = "bulb") -> list[Part]:
    return [
        pipe("iron", [(cx, cord_top, cz), (cx, cy + 0.06, cz)], 0.008, segs=6),
        cylinder(shade, 0.14, 0.08, r_top=0.055, bevel=0.012, segs=20, c=(cx, cy, cz)),
        sphere(bulb, 0.048, 0.045, 0.048, segs=12, rings=8, c=(cx, cy - 0.01, cz)),
    ]


def _parked_bicycle(cx: float, cz: float, ry: float = 0.0, frame: str = "water") -> list[Part]:
    """Exterior alley bicycle prop — unmistakable street story."""
    ps = [
        *[
            xform([torus("iron", 0.24, 0.024, segs=24, tube_segs=8), torus("metal", 0.22, 0.010, segs=20, tube_segs=6)], t=(ox, 0.26, 0), rx=90)
            for ox in (-0.36, 0.36)
        ],
        pipe(frame, [(-0.36, 0.26, 0), (-0.08, 0.56, 0), (0.28, 0.56, 0), (0.36, 0.26, 0)], 0.018, segs=8),
        pipe(frame, [(-0.36, 0.26, 0), (-0.02, 0.26, 0), (-0.08, 0.56, 0)], 0.016, segs=8),
        pipe(frame, [(-0.02, 0.26, 0), (0.28, 0.56, 0)], 0.016, segs=8),
        pipe("iron", [(0.24, 0.56, 0), (0.22, 0.72, 0)], 0.015, segs=8),
        pipe("iron", [(0.22, 0.72, -0.16), (0.22, 0.72, 0.16)], 0.014, segs=8),
        bevel_box("woodDark", 0.15, 0.042, 0.10, r=0.016, segs=2, c=(-0.10, 0.62, 0)),
        # Small woven front basket
        bevel_box("rope", 0.18, 0.14, 0.22, r=0.016, segs=2, c=(0.35, 0.60, 0)),
    ]
    return xform(ps, t=(cx, 0.0, cz), ry=ry)


def _utility_pole(cx: float, cz: float, h: float = 2.8) -> list[Part]:
    return [
        cylinder("cap", 0.11, h, r_top=0.085, bevel=0.014, segs=18, c=(cx, 0, cz)),
        # Classic Taiwanese yellow/black hazard wrap bands near base!
        *[cylinder("gold" if k % 2 == 0 else "iron", 0.114, 0.12, bevel=0.004, segs=18, c=(cx, 0.22 + k * 0.12, cz)) for k in range(4)],
        bevel_box("iron", 0.55, 0.06, 0.07, r=0.01, segs=1, c=(cx, h - 0.25, cz)),
    ]


def _drain_grate(cx: float, cz: float, sx: float = 0.52, sz: float = 0.28, ry: float = 0.0) -> list[Part]:
    ps = [bevel_box("slate", sx, 0.018, sz, r=0.005, segs=1, c=(0, 0.002, 0))]
    for k in range(6):
        ox = -sx * 0.38 + sx * 0.76 * k / 5
        ps.append(bevel_box("metalDark", 0.032, 0.024, sz - 0.06, r=0.004, segs=1, c=(ox, 0.004, 0)))
    return xform(ps, t=(cx, 0.0, cz), ry=ry)


def _street_lamp(cx: float, cz: float, h: float = 2.15) -> list[Part]:
    return [
        cylinder("iron", 0.09, 0.16, r_top=0.06, bevel=0.01, segs=16, c=(cx, 0, cz)),
        cylinder("iron", 0.036, h, r_top=0.028, bevel=0.006, segs=14, c=(cx, 0.12, cz)),
        pipe("iron", [(cx, h + 0.06, cz), (cx + 0.22, h + 0.18, cz), (cx + 0.34, h + 0.08, cz)], 0.020, segs=10),
        cylinder("lamp", 0.13, 0.08, r_top=0.045, bevel=0.01, segs=18, c=(cx + 0.34, h - 0.02, cz)),
        sphere("bulb", 0.052, 0.052, 0.052, segs=12, rings=8, c=(cx + 0.34, h - 0.03, cz)),
    ]


def _exterior_ground(W: int, H: int, slot: str = "road", pad_x: float = 2.6, pad_z_back: float = 1.6, pad_z_front: float = 1.5, y: float = -0.055) -> Part:
    """Surrounding street/plaza apron sitting cleanly beneath floor top y=0 so diorama never floats in void!"""
    total_w = W * TILE + pad_x * 2
    total_d = H * TILE + pad_z_back + pad_z_front
    cz = (pad_z_front - pad_z_back) / 2.0
    return box(slot, total_w, 0.14, total_d, c=(0.0, y - 0.07, cz), mix=0.08, bottom=False)


def _auto_wall_shell(
    grid: list[str],
    W: int,
    H: int,
    *,
    y_range: tuple[int, int] | None = None,
    x_range: tuple[int, int] | None = None,
    back_h: float = 1.55,
    side_h: float = 1.25,
    front_h: float = 0.42,
    upper: str = "wall",
    wain: str = "wain",
    cap: str = "cap",
    corrugated_sides: bool = False,
    skip_cells: set[tuple[int, int]] | None = None,
    override_h: dict[tuple[int, int], float] | None = None,
) -> tuple[list[Part], list[tuple[np.ndarray, np.ndarray]]]:
    """Build walls for every # cell within range, low at camera-facing edge, tall at rear/side."""
    y0, y1 = y_range if y_range else (0, H)
    x0, x1 = x_range if x_range else (0, W)
    skips = skip_cells or set()
    ovh = override_h or {}
    parts: list[Part] = []
    wall_boxes: list[tuple[np.ndarray, np.ndarray]] = []
    for y in range(y0, y1):
        for x in range(x0, x1):
            if (x, y) in skips:
                continue
            ch = grid[y][x]
            if ch != "#":
                continue
            # Determine wall height based on position relative to active zone
            if (x, y) in ovh:
                h = ovh[(x, y)]
            elif y == y1 - 1:
                h = front_h
            elif y == y0:
                h = back_h
            elif x == x0 or x == x1 - 1:
                # Gently taper down toward the camera-facing front edge
                t_f = (y - y0) / max(y1 - 1 - y0, 1)
                h = back_h * (1 - t_f * 0.45) if t_f < 0.72 else max(front_h + 0.14, side_h * (1 - t_f * 0.55))
            else:
                h = 0.92 if y < y1 - 2 else front_h + 0.18
            parts.extend(_wall_block(W, H, x, y, h, upper=upper, wain=wain, cap=cap, corrugated=(corrugated_sides and x in (x0, x1 - 1))))
            cx, cz = wx(W, x), wz(H, y)
            wall_boxes.append((np.array([cx - TILE / 2, 0.0, cz - TILE / 2]), np.array([cx + TILE / 2, h, cz + TILE / 2])))
    return parts, wall_boxes


def _auto_doors(grid: list[str], W: int, H: int, y_range: tuple[int, int] | None = None, x_range: tuple[int, int] | None = None, jamb: str = "woodDark", lintel: str = "trim", h: float = 1.38) -> list[Part]:
    y0, y1 = y_range if y_range else (0, H)
    x0, x1 = x_range if x_range else (0, W)
    out = []
    for y in range(y0, y1):
        for x in range(x0, x1):
            if grid[y][x] != "E":
                continue
            ry = 0.0
            if x == x0:
                ry = 90.0
            elif x == x1 - 1:
                ry = -90.0
            dh = min(h, 0.72) if y == y1 - 1 else h
            out.extend(_door_frame(wx(W, x), wz(H, y), h=dh, rot_y=ry, jamb=jamb, lintel=lintel))
    return out


def _roof_tile_eave(cx: float, cy: float, cz: float, length: float, depth: float = 0.45, ry: float = 0.0, slot: str = "brick") -> list[Part]:
    """Sloped clay-tile Taiwanese eave awning (zero flat sheet look!)."""
    n_ribs = max(4, int(round(length / 0.16)))
    ps = [bevel_box(slot, length, 0.055, depth, r=0.014, segs=2, c=(0, 0, depth / 2))]
    for k in range(n_ribs):
        ox = -length / 2 + length * (k + 0.5) / n_ribs
        ps.append(xform(cylinder("brickB" if k % 2 else slot, 0.052, depth + 0.02, bevel=0.01, segs=12), t=(ox, 0.032, -0.01), rx=90))
    return xform(ps, t=(cx, cy, cz), rx=18, ry=ry)


def _plaque_school_wutong(cx: float, cy: float, cz: float, ry: float = -90.0) -> list[Part]:
    """Fictional elementary school gate plaque: '梧桐國小' with stylized wutong leaf crest (pure 3D relief!)."""
    # Cream stone arch lintel with crisp sage-green border & raised leaf emblem + stylized fictional 4-char blocks
    w, h = 1.68, 0.42
    ps = [
        bevel_box("water", w + 0.14, h + 0.12, 0.16, r=0.022, segs=2, c=(0, 0, 0)),
        bevel_box("trim", w, h, 0.12, r=0.016, segs=2, c=(0, 0, 0.035)),
        # Stylized wutong-leaf emblem left side
        cylinder("gold", 0.125, 0.035, bevel=0.008, segs=20, c=(-0.60, -0.0, 0.095)),
        sphere("leaf", 0.072, 0.088, 0.025, segs=12, rings=8, c=(-0.60, 0.01, 0.115)),
    ]
    # Clean, legible simplified 3D glyph relief strokes representing fictional 「梧桐國小」 (4 balanced ideograms!)
    def stroke(ox: float, dx: float, dy: float, sx: float, sy: float) -> Part:
        return bevel_box("waterDeep", sx, sy, 0.028, r=0.004, segs=1, c=(ox + dx, dy, 0.102))

    # Crisp dark inner pinstripe frame around plaque face
    ps += [
        bevel_box("water", w - 0.08, 0.016, 0.018, r=0.003, segs=1, c=(0, h / 2 - 0.04, 0.092)),
        bevel_box("water", w - 0.08, 0.016, 0.018, r=0.003, segs=1, c=(0, -h / 2 + 0.04, 0.092)),
    ]
    # 梧 (x=-0.30)
    gx = -0.30
    ps += [
        stroke(gx, -0.068, 0.0, 0.024, 0.21), stroke(gx, -0.068, 0.035, 0.072, 0.020),
        stroke(gx, 0.042, 0.080, 0.088, 0.020), stroke(gx, 0.032, 0.028, 0.020, 0.095),
        stroke(gx, 0.042, 0.024, 0.080, 0.020), stroke(gx, 0.078, 0.002, 0.020, 0.048),
        stroke(gx, 0.042, -0.022, 0.096, 0.020),
        stroke(gx, 0.006, -0.068, 0.020, 0.072), stroke(gx, 0.078, -0.068, 0.020, 0.072),
        stroke(gx, 0.042, -0.042, 0.078, 0.018), stroke(gx, 0.042, -0.095, 0.078, 0.018),
    ]
    # 桐 (x=-0.01)
    gx = -0.01
    ps += [
        stroke(gx, -0.068, 0.0, 0.024, 0.21), stroke(gx, -0.068, 0.035, 0.072, 0.020),
        stroke(gx, 0.044, 0.082, 0.106, 0.020),
        stroke(gx, 0.000, -0.008, 0.020, 0.185), stroke(gx, 0.088, -0.008, 0.020, 0.185),
        stroke(gx, 0.044, 0.042, 0.068, 0.018),
        stroke(gx, 0.026, -0.024, 0.046, 0.016), stroke(gx, 0.026, -0.062, 0.046, 0.016),
        stroke(gx, 0.008, -0.043, 0.016, 0.052), stroke(gx, 0.044, -0.043, 0.016, 0.052),
    ]
    # 國 (x=+0.28)
    gx = 0.28
    ps += [
        stroke(gx, 0.0, 0.092, 0.156, 0.020), stroke(gx, 0.0, -0.092, 0.156, 0.020),
        stroke(gx, -0.070, 0.0, 0.020, 0.195), stroke(gx, 0.070, 0.0, 0.020, 0.195),
        stroke(gx, 0.0, 0.048, 0.095, 0.018), stroke(gx, -0.024, 0.000, 0.046, 0.016),
        stroke(gx, -0.024, -0.036, 0.046, 0.016), stroke(gx, 0.032, -0.012, 0.018, 0.100),
        stroke(gx, -0.022, -0.062, 0.052, 0.016),
    ]
    # 小 (x=+0.56)
    gx = 0.56
    ps += [
        stroke(gx, 0.0, 0.0, 0.026, 0.21),
        stroke(gx, -0.056, -0.016, 0.024, 0.095),
        stroke(gx, 0.056, -0.016, 0.024, 0.095),
    ]
    # Flip emblem circle upright facing +Z
    ps[2] = xform(cylinder("gold", 0.125, 0.035, bevel=0.008, segs=20), t=(-0.60, 0.0, 0.092), rx=90)[0]
    return xform(ps, t=(cx, cy, cz), ry=ry)


def _seating_plaster_arch(cx: float, cy: float, cz: float, width: float, ry: float = 0.0, slot: str = "wood") -> list[Part]:
    """Decorative arched wood wall niche / molding on dining room back wall (non-food!)."""
    ps = [
        bevel_box(slot, width, 0.56, 0.05, r=0.012, segs=2, c=(0, 0, 0)),
        bevel_box("trim", width - 0.10, 0.44, 0.06, r=0.010, segs=2, c=(0, 0, 0.01)),
        # Stylized graphic ceramic bowl emblem etched in center
        xform(cylinder("gold", 0.095, 0.026, bevel=0.006, segs=20), t=(0, 0, 0.038), rx=90),
    ]
    return xform(ps, t=(cx, cy, cz), ry=ry)


def _noodle_drying_rack(cx: float, cy: float, cz: float) -> list[Part]:
    """Empty decorative bamboo noodle-drying rack high on 1-2 back wall (pure vertical wooden rods, NOT pickable food)."""
    ps = [
        bevel_box("woodDark", 0.07, 0.85, 0.10, r=0.014, segs=2, c=(-0.56, 0, 0)),
        bevel_box("woodDark", 0.07, 0.85, 0.10, r=0.014, segs=2, c=(0.56, 0, 0)),
        *[pipe("woodPale", [(-0.56, sy, 0.02), (0.56, sy, 0.02)], 0.020, segs=10) for sy in (0.28, 0.02, -0.24)],
        # Hanging pale woven linen drying curtains / vertical bamboo strips
        *[bevel_box("cloth", 0.065, 0.22, 0.016, r=0.005, segs=1, c=(-0.38 + k * 0.11, 0.15, 0.032)) for k in range(8)],
    ]
    return xform(ps, t=(cx, cy, cz))


def _exhaust_duct(cx: float, cz: float, length_z: float) -> list[Part]:
    """Chunky stainless steel back-alley kitchen exhaust pipe & elbows (1-4 hero silhouette!)."""
    pts = [
        (cx, 1.38, cz - length_z / 2),
        (cx, 1.38, cz + length_z * 0.35),
        (cx - 0.36, 1.38, cz + length_z * 0.38),
        (cx - 0.42, 0.90, cz + length_z * 0.38),
    ]
    ps = [pipe("metal", pts, 0.145, segs=20)]
    for kz in np.linspace(cz - length_z * 0.4, cz + length_z * 0.25, 4):
        ps.append(xform(torus("metalDark", 0.152, 0.016, segs=20, tube_segs=8), t=(cx, 1.38, kz), rx=90))
    return ps


def _shutter_housing_strip(cx: float, cy: float, cz: float, length: float, ry: float = 0.0, drop: float = 0.26) -> list[Part]:
    """Classic Taiwanese half-rolled steel rolling shutter box (2-1 hero!)."""
    ps = [
        bevel_box("metalDark", length, 0.24, 0.26, r=0.020, segs=2, c=(0, 0.12, 0)),
        rolling_shutter("metal", length - 0.08, drop, depth=0.022, slats=6, c=(0, -drop / 2, 0.09)),
        bevel_box("metalDark", length - 0.06, 0.045, 0.055, r=0.010, segs=2, c=(0, -drop, 0.09)),
    ]
    return xform(ps, t=(cx, cy, cz), ry=ry)


def _floor_cells_matching(grid: list[str], pred: Callable[[str, int, int], bool], y_range: tuple[int, int] | None = None, x_range: tuple[int, int] | None = None) -> list[tuple[int, int]]:
    H, W = len(grid), len(grid[0])
    y0, y1 = y_range if y_range else (0, H)
    x0, x1 = x_range if x_range else (0, W)
    return [(x, y) for y in range(y0, y1) for x in range(x0, x1) if pred(grid[y][x], x, y)]


# ─────────────────────── 12 INDIVIDUAL SHOPS ───────────────────────


def build_1_1(d: dict) -> tuple[dict[str, list[Part]], dict]:
    """1-1 第一碗湯 (10x6): Corner inverted-L soup cart stall at sunlit T-intersection, NE notch."""
    grid, (W, H) = d["grid"], d["size"]
    solid = _floor_cells_matching(grid, lambda c, x, y: c != "_")
    parts = [
        _exterior_ground(W, H, "road", pad_x=2.4, pad_z_back=1.4, pad_z_front=1.4),
        # Raised poured alley concrete apron under shop & NE intersection sidewalk
        *_floor_rect("pave", W, H, solid, top_y=0.0, checker_slot="paveB"),
    ]
    # Road edge white stripe along NE intersection notch
    parts.append(bevel_box("line", 2.35, 0.010, 0.09, r=0.002, segs=1, c=(wx(W, 8.2), -0.048, wz(H, 1.6))))
    parts.append(bevel_box("line", 0.09, 0.010, 1.65, r=0.002, segs=1, c=(wx(W, 6.62), -0.048, wz(H, 0.4))))
    walls, wboxes = _auto_wall_shell(grid, W, H, back_h=1.62, side_h=1.30, front_h=0.38, upper="wall", wain="brick", cap="cap", corrugated_sides=False)
    parts.extend(walls)
    parts.extend(_auto_doors(grid, W, H, jamb="woodDark", lintel="woodPale", h=1.32))
    # Rear neighbor closed steel rolling shutter spanning behind wood stall
    parts.append(rolling_shutter("metal", TILE * 5.2, 1.38, depth=0.032, slats=14, c=(wx(W, 3.0), 0.72, wz(H, 0) - 0.42)))
    parts.append(bevel_box("cap", TILE * 5.5, 0.24, 0.30, r=0.018, segs=2, c=(wx(W, 3.0), 1.50, wz(H, 0) - 0.42)))
    # Scalloped cream canvas awning + bamboo rail + warm stall bulbs along back eave
    parts.extend(_awning_strip(wx(W, 3.0), 1.55, wz(H, 0) - 0.28, TILE * 5.6, depth=0.52, slope_deg=22, slot_a="cloth", slot_b="trim", stripes=7))
    parts.append(pipe("woodPale", [(wx(W, 0.1), 1.40, wz(H, 0) + 0.16), (wx(W, 5.9), 1.40, wz(H, 0) + 0.16)], 0.026, segs=10))
    for lx in (1.2, 3.0, 4.8):
        parts.extend(_hanging_lamp(wx(W, lx), 1.18, wz(H, 0) - 0.05, 1.42, shade="lamp", bulb="bulb"))
    # Exterior street storytelling: utility pole + drain grate + bicycle outside left brick alley + single corner plant!
    parts.extend(_utility_pole(wx(W, 8.9), wz(H, 0.2), h=2.65))
    parts.extend(_drain_grate(wx(W, 8.0), wz(H, 1.25), sx=0.58, sz=0.28))
    parts.extend(_parked_bicycle(wx(W, -1.25), wz(H, 2.2), ry=78, frame="water"))
    parts.extend(_potted_plant(wx(W, 8.2), wz(H, -0.8), scale=1.05, tall=True))
    parts.extend(_potted_plant(wx(W, -0.95), wz(H, 4.1), scale=0.92))
    # Subtle neighbor brick wall wing far left
    parts.append(bevel_box("brick", 0.36, 1.95, TILE * 5.5, r=0.02, segs=2, c=(wx(W, -2.0), 0.92, wz(H, 2.2))))
    return {"shop_1-1": bake_ao_fast(parts, floor_y=0.0, wall_boxes=wboxes, strength=0.34)}, {}


def build_1_2(d: dict) -> tuple[dict[str, list[Part]], dict]:
    """1-2 麵攤開張 (11x7): Arcade corridor noodle stall (騎樓麵攤), SW notch."""
    grid, (W, H) = d["grid"], d["size"]
    solid = _floor_cells_matching(grid, lambda c, x, y: c != "_")
    parts = [
        _exterior_ground(W, H, "road", pad_x=2.4, pad_z_back=1.4, pad_z_front=1.4),
        # Seamless interior pale-sage tile vs warm arcade paving outside SW notch (zero divider strips!)
        *_floor_rect("tile", W, H, [(x, y) for x, y in solid if y < 4 or x >= 3], top_y=0.0, checker_slot="tileB"),
        *_floor_rect("pave", W, H, [(x, y) for x, y in solid if y >= 4 and x < 3], top_y=0.0, checker_slot="paveB"),
    ]
    walls, wboxes = _auto_wall_shell(grid, W, H, back_h=1.58, side_h=1.28, front_h=0.40, upper="wall", wain="wain", cap="cap")
    parts.extend(walls)
    parts.extend(_auto_doors(grid, W, H, jamb="wainDeep", lintel="trim", h=1.30))
    # Deep forest-green square arcade pillars framing stepped SW notch!
    parts.extend(_pillar(wx(W, 2.0), wz(H, 3.0), 1.68, w=0.38, body="wain", cap="cap", base="trim"))
    parts.extend(_pillar(wx(W, 0.0), wz(H, 3.0), 1.68, w=0.38, body="wain", cap="cap", base="trim"))
    parts.extend(_pillar(wx(W, 2.0), wz(H, 6.0), 1.48, w=0.34, body="wain", cap="cap", base="trim"))
    # Cool blue-grey striped canvas awning above back & noodle drying rack on back wall
    parts.extend(_awning_strip(wx(W, 5.0), 1.56, wz(H, 0) - 0.30, TILE * 9.5, depth=0.58, slope_deg=20, slot_a="cloth", slot_b="trim", stripes=9))
    parts.extend(_noodle_drying_rack(wx(W, 4.8), 1.15, wz(H, 0) + 0.05))
    # Street details in SW notch outside playable area
    parts.extend(_drain_grate(wx(W, 0.4), wz(H, 5.3), sx=0.54, sz=0.28, ry=90))
    parts.extend(_potted_plant(wx(W, -1.05), wz(H, 2.1), scale=1.05, tall=True))
    parts.extend(_potted_plant(wx(W, 11.15), wz(H, 1.5), scale=0.95))
    # Hanging glass transom windows left/right rear
    parts.extend(_window_insert(wx(W, 1.2), 1.08, wz(H, 0) - 0.38, w=1.0, h=0.52, frame="wainDeep", panes=3))
    parts.extend(_window_insert(wx(W, 8.8), 1.08, wz(H, 0) - 0.38, w=1.0, h=0.52, frame="wainDeep", panes=3))
    return {"shop_1-2": bake_ao_fast(parts, floor_y=0.0, wall_boxes=wboxes, strength=0.36)}, {}


def build_1_3(d: dict) -> tuple[dict[str, list[Part]], dict]:
    """1-3 坐滿了 (13x8): Vintage old-house eatery, dark walnut floor, SE tiled neighbor notch."""
    grid, (W, H) = d["grid"], d["size"]
    solid = _floor_cells_matching(grid, lambda c, x, y: c != "_")
    parts = [
        _exterior_ground(W, H, "road", pad_x=2.4, pad_z_back=1.4, pad_z_front=1.4),
        # Rich DARK walnut dining planks throughout outer hall, terracotta tile in center island footprint (no borders!)
        *_floor_rect("tile", W, H, [(x, y) for x, y in solid if not (4 <= x <= 8 and 3 <= y <= 5)], top_y=0.0, checker_slot="tileB"),
        *_floor_rect("pave", W, H, [(x, y) for x, y in solid if (4 <= x <= 8 and 3 <= y <= 5)], top_y=0.0, checker_slot="paveB"),
    ]
    walls, wboxes = _auto_wall_shell(grid, W, H, back_h=1.66, side_h=1.34, front_h=0.40, upper="wall", wain="wain", cap="cap")
    parts.extend(walls)
    parts.extend(_auto_doors(grid, W, H, jamb="woodDark", lintel="wood", h=1.38))
    # Tall vintage wooden lattice windows along left facade + clay-tile roof eaves along back & SE notch!
    parts.extend(_window_insert(wx(W, 0) - 0.38, 1.02, wz(H, 2.2), w=1.35, h=0.72, ry=90, frame="woodDark", panes=4))
    parts.extend(_window_insert(wx(W, 0) - 0.38, 1.02, wz(H, 4.8), w=1.10, h=0.72, ry=90, frame="woodDark", panes=3))
    parts.extend(_roof_tile_eave(wx(W, 6.0), 1.62, wz(H, 0) - 0.36, TILE * 12.2, depth=0.48, slot="brick"))
    # Vintage terracotta neighbor house facade tucked in SE void notch (outside walkable!)
    parts.append(bevel_box("brick", TILE * 2.5, 1.38, TILE * 1.15, r=0.02, segs=2, c=(wx(W, 11.4), 0.64, wz(H, 7.2))))
    parts.extend(_roof_tile_eave(wx(W, 11.4), 1.36, wz(H, 6.65), TILE * 2.6, depth=0.52, slot="brickDeep"))
    # Red vintage paper lanterns along back wall flanks (never blocking walkway!)
    parts.extend(_lantern(wx(W, 1.2), 1.35, wz(H, 0) + 0.16, "red", "bulb", 0.92))
    parts.extend(_lantern(wx(W, 6.5), 1.38, wz(H, 0) + 0.16, "red", "bulb", 0.92))
    parts.extend(_lantern(wx(W, 11.0), 1.35, wz(H, 0) + 0.16, "red", "bulb", 0.92))
    parts.extend(_seating_plaster_arch(wx(W, 7.0), 1.16, wz(H, 0) + 0.04, 1.3, slot="woodDark"))
    parts.extend(_potted_plant(wx(W, -1.0), wz(H, 1.2), scale=1.08, tall=True))
    parts.extend(_potted_plant(wx(W, 13.0), wz(H, 2.2), scale=0.95))
    return {"shop_1-3": bake_ao_fast(parts, floor_y=0.0, wall_boxes=wboxes, strength=0.38)}, {}


def build_1_4(d: dict) -> tuple[dict[str, list[Part]], dict]:
    """1-4 後巷廚房 (23x8): Left tin-roof alley kitchen (8x8) + Right ivory-sage diner hall (16x8)."""
    grid, (W, H) = d["grid"], d["size"]
    z0_cells = _floor_cells_matching(grid, lambda c, x, y: c != "_", x_range=(0, 8))
    z1_cells = _floor_cells_matching(grid, lambda c, x, y: c != "_", x_range=(7, 23))

    # Shared exterior ground
    ext = _exterior_ground(W, H, "road", pad_x=2.2, pad_z_back=1.4, pad_z_front=1.4)

    # Zone 0: Gritty cool slate-blue corrugated tin back-alley kitchen!
    z0_parts = [
        ext,
        *_floor_rect("pave", W, H, z0_cells, top_y=0.0, checker_slot="paveB"),
    ]
    z0_walls, z0_wb = _auto_wall_shell(grid, W, H, x_range=(0, 8), back_h=1.64, side_h=1.36, front_h=0.40, upper="wall", wain="wain", cap="cap", corrugated_sides=True)
    z0_parts.extend(z0_walls)
    z0_parts.extend(_exhaust_duct(wx(W, 0.0) - 0.16, wz(H, 3.2), TILE * 5.2))
    # Back-alley warm orange festoon bulbs hugging rear wall
    for lx in (1.5, 3.5, 5.5):
        z0_parts.extend(_hanging_lamp(wx(W, lx), 1.32, wz(H, 0) + 0.06, 1.56, shade="lamp", bulb="bulb"))
    z0_parts.append(corrugated_panel("wainB", TILE * 6.8, 1.25, depth=0.030, ribs=14, c=(wx(W, 3.5), 0.90, wz(H, 0) - 0.39)))
    z0_parts.extend(_potted_plant(wx(W, -1.05), wz(H, 5.5), scale=0.88, pot_slot="metalDark", leaf_slot="leafDark"))

    # Zone 1: Bright warm ivory-sage dining hall!
    z1_parts = [
        ext,
        *_floor_rect("tile", W, H, z1_cells, top_y=0.0, checker_slot="tileB"),
    ]
    z1_walls, z1_wb = _auto_wall_shell(grid, W, H, x_range=(7, 23), back_h=1.62, side_h=1.32, front_h=0.40, upper="trim", wain="cab", cap="cap")
    z1_parts.extend(z1_walls)
    z1_parts.extend(_auto_doors(grid, W, H, x_range=(7, 23), jamb="woodDark", lintel="woodPale", h=1.38))
    # Arched storefront windows along back wall & glowing wood-slatted decor niches
    for wx_i in (11.2, 16.5, 18.2):
        z1_parts.extend(_window_insert(wx(W, wx_i), 1.06, wz(H, 0) - 0.39, w=1.08, h=0.62, frame="woodDark", panes=2))
    z1_parts.extend(_seating_plaster_arch(wx(W, 12.2), 1.10, wz(H, 0) + 0.04, 1.25, slot="wood"))
    z1_parts.extend(_awning_strip(wx(W, 19.6), 1.56, wz(H, 0) - 0.30, TILE * 3.8, depth=0.48, slope_deg=20, slot_a="red", slot_b="trim", stripes=5))
    z1_parts.extend(_potted_plant(wx(W, 23.0), wz(H, 1.8), scale=1.10, tall=True))
    z1_parts.extend(_potted_plant(wx(W, 23.0), wz(H, 6.2), scale=0.92))
    # Clean seam-side arch frame flanking x=7 pass opening (NO obstruction at (7,4) or (7,6)!)
    z1_parts.extend(_pillar(wx(W, 7.0), wz(H, 0.0), 1.68, w=0.32, body="woodDark", cap="cap"))

    return {
        "shop_1-4_z0": bake_ao_fast(z0_parts, floor_y=0.0, wall_boxes=z0_wb, strength=0.38),
        "shop_1-4_z1": bake_ao_fast(z1_parts, floor_y=0.0, wall_boxes=z1_wb, strength=0.34),
    }, {"screens": d["screens"], "zones": d.get("zones")}


def _two_floor_shophouse(
    d: dict,
    *,
    id_str: str,
    f1_floor_slot: str,
    f1_floor_alt: str,
    f2_floor_slot: str,
    f2_floor_alt: str,
    wall_upper: str,
    wain: str,
    cap: str,
    jamb: str,
    stair_cols: tuple[int, int],
    dumbwaiter_cols: tuple[int, int] | None,
    night: bool = False,
    breakfast_gable: bool = False,
) -> tuple[dict[str, list[Part]], dict]:
    """Unified two-story builder ensuring 1F and 2F share exact architectural identity & stair/shaft alignment!"""
    grid, (W, H) = d["grid"], d["size"]
    ext_slot = "road"
    ext = _exterior_ground(W, H, ext_slot, pad_x=2.2, pad_z_back=1.4, pad_z_front=1.4)

    # ── 1F (rows 0..7) ──
    z0_cells = _floor_cells_matching(grid, lambda c, x, y: c != "_", y_range=(0, 8))
    z0_parts = [ext, *_floor_rect(f1_floor_slot, W, H, z0_cells, top_y=0.0, checker_slot=f1_floor_alt)]
    z0_walls, z0_wb = _auto_wall_shell(grid, W, H, y_range=(0, 8), back_h=1.64, side_h=1.34, front_h=0.44, upper=wall_upper, wain=wain, cap=cap)
    z0_parts.extend(z0_walls)
    z0_parts.extend(_auto_doors(grid, W, H, y_range=(0, 8), jamb=jamb, lintel="trim", h=1.36))

    # ── 2F (rows 7..14) ──
    z1_cells = _floor_cells_matching(grid, lambda c, x, y: c != "_", y_range=(7, 15))
    z1_parts = [ext, *_floor_rect(f2_floor_slot, W, H, z1_cells, top_y=0.0, checker_slot=f2_floor_alt)]
    z1_walls, z1_wb = _auto_wall_shell(grid, W, H, y_range=(7, 15), back_h=1.56, side_h=1.32, front_h=0.42, upper=wall_upper, wain=wain, cap=cap)
    z1_parts.extend(z1_walls)

    # ── IDENTICAL ALIGNED STAIRWELL FRAMING on BOTH 1F & 2F (row 7!) ──
    sx0, sx1 = stair_cols
    scx = wx(W, (sx0 + sx1) / 2.0)
    sw_span = (sx1 - sx0 + 1) * TILE
    for target in (z0_parts, z1_parts):
        # Matching brick/steel stairwell flank piers + brass stair edge threshold!
        target.extend(_pillar(scx - sw_span / 2 - 0.14, wz(H, 7), 1.38 if target is z0_parts else 1.48, w=0.28, body=wain, cap=cap))
        target.extend(_pillar(scx + sw_span / 2 + 0.14, wz(H, 7), 1.38 if target is z0_parts else 1.48, w=0.28, body=wain, cap=cap))
        target.append(bevel_box("gold" if not breakfast_gable else "metal", sw_span - 0.08, 0.014, 0.12, r=0.004, segs=1, c=(scx, 0.007, wz(H, 7) - 0.32)))

    # ── IDENTICAL ALIGNED DUMBWAITER SHAFT JAMBS on BOTH 1F & 2F (row 7!) ──
    if dumbwaiter_cols is not None:
        dx0, dx1 = dumbwaiter_cols
        dcx = wx(W, (dx0 + dx1) / 2.0)
        dw_span = (dx1 - dx0 + 1) * TILE
        for target in (z0_parts, z1_parts):
            target.append(bevel_box("metalDark", 0.10, 1.18, 0.72, r=0.014, segs=2, c=(dcx - dw_span / 2 - 0.04, 0.59, wz(H, 7))))
            target.append(bevel_box("metalDark", 0.10, 1.18, 0.72, r=0.014, segs=2, c=(dcx + dw_span / 2 + 0.04, 0.59, wz(H, 7))))
            target.append(bevel_box("gold", dw_span + 0.22, 0.08, 0.76, r=0.014, segs=2, c=(dcx, 1.18, wz(H, 7))))

    # ── Theme-specific exterior character! ──
    if id_str == "1-5":
        # Sunlit terracotta-brick mezzanine shophouse!
        for wx_i in (6.8, 8.2):
            z0_parts.extend(_window_insert(wx(W, wx_i), 1.08, wz(H, 0) - 0.39, w=1.05, h=0.60, frame="woodDark", panes=2))
        z0_parts.extend(_awning_strip(wx(W, 13.0), 1.56, wz(H, 0) - 0.30, TILE * 3.0, depth=0.50, slot_a="wain", slot_b="trim", stripes=5))
        z0_parts.extend(_potted_plant(wx(W, 16.0), wz(H, 2.0), scale=1.05, tall=True))
        # 2F balcony railing overlooking SW notch (rows 14, cols 0..3) + sunlit back bay windows
        z1_parts.append(bevel_box("brick", TILE * 3.8, 0.56, 0.16, r=0.016, segs=2, c=(wx(W, 1.5), 0.28, wz(H, 13.65))))
        z1_parts.append(bevel_box("trim", TILE * 3.9, 0.06, 0.22, r=0.012, segs=2, c=(wx(W, 1.5), 0.58, wz(H, 13.65))))
        z1_parts.extend(_roof_tile_eave(wx(W, 8.0), 1.56, wz(H, 7) - 0.36, TILE * 6.0, depth=0.44, slot="brick"))
        z1_parts.extend(_potted_plant(wx(W, 1.2), wz(H, 14.5), scale=1.0, tall=True))
        z1_parts.extend(_potted_plant(wx(W, 16.0), wz(H, 11.2), scale=0.95))
    elif id_str == "1-6":
        # Nighttime golden-lantern banquet house (巷口黃金夜)!
        # Deep indigo night sky exterior + warm amber glowing paper lanterns EVERYWHERE along eaves & walls!
        for lx in (1.5, 4.5, 7.5, 11.5, 14.5):
            z0_parts.extend(_lantern(wx(W, lx), 1.48, wz(H, 0) + 0.14, "red", "bulb", 0.96))
        z0_parts.extend(_awning_strip(wx(W, 10.0), 1.58, wz(H, 0) - 0.30, TILE * 3.4, depth=0.52, slot_a="red", slot_b="gold", stripes=6))
        z0_parts.append(bevel_box("brick", TILE * 1.9, 1.42, TILE * 1.9, r=0.02, segs=2, c=(wx(W, 0.5), 0.66, wz(H, 0.5))))
        z0_parts.extend(_roof_tile_eave(wx(W, 0.5), 1.40, wz(H, 1.35), TILE * 2.0, depth=0.45, slot="brickDeep"))
        # 2F glowing golden banquet lanterns + carved moon-gate wall medallion overlooking twilight SE terrace!
        for lx in (2.2, 5.2, 8.2, 11.2):
            z1_parts.extend(_lantern(wx(W, lx), 1.42, wz(H, 7) + 0.18, "lamp", "bulb", 1.0))
        z1_parts.extend(_lantern(wx(W, 14.2), 1.24, wz(H, 11.6), "red", "bulb", 0.90))
        # Subtle moon-window circular ornament on 2F left wall
        z1_parts.append(xform(torus("gold", 0.42, 0.045, segs=28, tube_segs=10), t=(wx(W, 0) - 0.36, 1.02, wz(H, 11.0)), ry=90))
        z1_parts.append(xform(cylinder("bulb", 0.39, 0.04, bevel=0.008, segs=24), t=(wx(W, 0) - 0.38, 1.02, wz(H, 11.0)), ry=90))
        # Night SE terrace roof lantern post
        z1_parts.extend(_street_lamp(wx(W, 14.6), wz(H, 13.8), h=1.85))
    elif id_str == "2-6":
        # Sunlit Scandinavian-Taiwanese brunch house (navy-charcoal mullions + honey oak + gable eave)!
        z0_parts.extend(_awning_strip(wx(W, 0) - 0.32, 1.50, wz(H, 1.5), TILE * 2.4, depth=0.52, slot_a="cloth", slot_b="trim", stripes=5, ry=-90))
        for wx_i in (4.0, 9.5):
            z0_parts.extend(_window_insert(wx(W, wx_i), 1.08, wz(H, 0) - 0.38, w=1.45, h=0.66, frame="wain", panes=3))
        z0_parts.extend(_potted_plant(wx(W, -1.0), wz(H, 6.0), scale=1.05, pot_slot="trim", leaf_slot="leaf", tall=True))
        # 2F SE rooftop terrace notch (rows 11..14, cols 13..15): sleek glass-and-navy balcony parapet + potted shrubs!
        z1_parts.append(bevel_box("wain", TILE * 2.8, 0.46, 0.10, r=0.014, segs=2, c=(wx(W, 14.0), 0.23, wz(H, 12.1))))
        z1_parts.append(bevel_box("glass", TILE * 2.6, 0.28, 0.05, r=0.006, segs=1, c=(wx(W, 14.0), 0.56, wz(H, 12.1))))
        z1_parts.append(bevel_box("wood", TILE * 2.9, 0.05, 0.14, r=0.010, segs=2, c=(wx(W, 14.0), 0.71, wz(H, 12.1))))
        z1_parts.extend(_potted_plant(wx(W, 14.2), wz(H, 13.4), scale=1.10, pot_slot="trim", leaf_slot="leafB", tall=True))
        z1_parts.extend(_window_insert(wx(W, 0) - 0.38, 1.02, wz(H, 10.6), w=1.65, h=0.72, ry=90, frame="wain", panes=3))
        z1_parts.extend(_awning_strip(wx(W, 10.5), 1.50, wz(H, 7) - 0.30, TILE * 5.0, depth=0.46, slot_a="wain", slot_b="trim", stripes=7))

    # Exterior street lighting & festive trim: roof parapet rail on 1-6 + warm floor-wash glow strips behind lanterns
    if id_str == "1-6":
        z0_parts.append(bevel_box("gold", TILE * 10.0, 0.04, 0.08, r=0.01, segs=1, c=(wx(W, 8.0), 1.66, wz(H, 0) + 0.36)))
        z1_parts.append(bevel_box("gold", TILE * 12.0, 0.04, 0.08, r=0.01, segs=1, c=(wx(W, 8.0), 1.58, wz(H, 7) + 0.36)))
    return {
        f"shop_{id_str}_z0": bake_ao_fast(z0_parts, floor_y=0.0, wall_boxes=z0_wb, strength=0.38 if night else 0.34),
        f"shop_{id_str}_z1": bake_ao_fast(z1_parts, floor_y=0.0, wall_boxes=z1_wb, strength=0.38 if night else 0.34),
    }, {"screens": d["screens"], "floors": d.get("floors"), "stairCols": list(stair_cols)}


def build_2_1(d: dict) -> tuple[dict[str, list[Part]], dict]:
    """2-1 鐵門拉開 (13x6): Narrow horizontal shutter-up breakfast shop."""
    grid, (W, H) = d["grid"], d["size"]
    solid = _floor_cells_matching(grid, lambda c, x, y: c != "_")
    parts = [
        _exterior_ground(W, H, "road", pad_x=2.2, pad_z_back=1.4, pad_z_front=1.4),
        *_floor_rect("tile", W, H, solid, top_y=0.0, checker_slot="tileB"),
    ]
    walls, wboxes = _auto_wall_shell(grid, W, H, back_h=1.60, side_h=1.24, front_h=0.38, upper="wall", wain="wain", cap="cap")
    parts.extend(walls)
    parts.extend(_auto_doors(grid, W, H, jamb="woodDark", lintel="trim", h=1.34))
    # Iconic half-rolled teal-grey steel rolling shutters across rear facade header + front window corners!
    parts.extend(_shutter_housing_strip(wx(W, 6.0), 1.48, wz(H, 0) - 0.32, TILE * 11.4, drop=0.22))
    # Front morning sidewalk apron + cute corner planter & sunny yellow fascia accent!
    parts.append(box("pave", TILE * 13.4, 0.08, 1.0, c=(0, -0.04, wz(H, 5.95)), mix=0.05, bottom=False))
    parts.extend(_potted_plant(wx(W, -0.95), wz(H, 4.6), scale=0.95, tall=True))
    parts.extend(_potted_plant(wx(W, 13.0), wz(H, 4.6), scale=0.90))
    # Graphic morning sun icon plaque on left wall (zero text/brand!)
    parts.append(xform(cylinder("gold", 0.24, 0.05, bevel=0.012, segs=24), t=(wx(W, 0) - 0.36, 1.04, wz(H, 2.5)), ry=90))
    parts.append(xform(cylinder("red", 0.14, 0.06, bevel=0.010, segs=20), t=(wx(W, 0) - 0.35, 1.04, wz(H, 2.5)), ry=90))
    return {"shop_2-1": bake_ao_fast(parts, floor_y=0.0, wall_boxes=wboxes, strength=0.32)}, {}


def build_2_2(d: dict) -> tuple[dict[str, list[Part]], dict]:
    """2-2 早八的隊伍 (13x8): Cobalt-sky blue corner breakfast shop, NE patio notch."""
    grid, (W, H) = d["grid"], d["size"]
    solid = _floor_cells_matching(grid, lambda c, x, y: c != "_")
    parts = [
        _exterior_ground(W, H, "road", pad_x=2.2, pad_z_back=1.4, pad_z_front=1.4),
        *_floor_rect("tile", W, H, solid, top_y=0.0, checker_slot="tileB"),
    ]
    walls, wboxes = _auto_wall_shell(grid, W, H, back_h=1.58, side_h=1.30, front_h=0.40, upper="wall", wain="wain", cap="cap")
    parts.extend(walls)
    parts.extend(_auto_doors(grid, W, H, jamb="cap", lintel="trim", h=1.36))
    # Crisp cobalt-blue striped awning across storefront & arched blue corner windows!
    parts.extend(_awning_strip(wx(W, 5.0), 1.56, wz(H, 0) - 0.30, TILE * 9.8, depth=0.56, slot_a="wain", slot_b="trim", stripes=10))
    parts.extend(_window_insert(wx(W, 0) - 0.38, 1.04, wz(H, 2.2), w=1.45, h=0.68, ry=90, frame="wain", panes=3))
    # Sunny courtyard hedge bed tucked cleanly in NE void notch (cols 11..12, rows 0..3)
    parts.extend(_planter_box(wx(W, 11.75), wz(H, 1.4), sx=1.25, sz=2.1, h=0.36, body="trim", leaf="leaf"))
    # Morning crosswalk stripes far outside left street
    for k in range(4):
        parts.append(bevel_box("line", 0.90, 0.012, 0.24, r=0.002, segs=1, c=(wx(W, -1.55), -0.046, wz(H, 1.0 + k * 0.65))))
    parts.extend(_potted_plant(wx(W, 11.8), wz(H, 3.6), scale=0.95, pot_slot="trim"))
    return {"shop_2-2": bake_ao_fast(parts, floor_y=0.0, wall_boxes=wboxes, strength=0.32)}, {}


def build_2_3(d: dict) -> tuple[dict[str, list[Part]], dict]:
    """2-3 路邊機車 (16x8): Dark asphalt curb (x=0) + 2-cell wide OPEN arcade (x=1..2) + two obvious exits (3,2) & (3,5)!"""
    grid, (W, H) = d["grid"], d["size"]
    arcade_cells = [(x, y) for y in range(1, 7) for x in (1, 2)]
    arcade_open_ends = [(1, 0), (2, 0), (1, 7), (2, 7)]
    interior_cells = _floor_cells_matching(grid, lambda c, x, y: x >= 3 and c != "_")
    road_cells = [(0, y) for y in range(H)]

    parts = [
        _exterior_ground(W, H, "road", pad_x=2.2, pad_z_back=1.4, pad_z_front=1.4),
        # x=0 dark asphalt road with crisp white edge stripe + motorcycle bay markings at (0,2) and (0,4)!
        *_floor_rect("road", W, H, road_cells, top_y=-0.02, thick=0.14),
        bevel_box("line", 0.075, 0.012, H * TILE, r=0.002, segs=1, c=(wx(W, 0.45), -0.012, wz(H, (H - 1) / 2.0))),
        # Painted white motorcycle parking boxes at (0,2) & (0,4)
        *[
            xform(
                [
                    bevel_box("line", 0.62, 0.012, 0.045, r=0.002, segs=1, c=(0, 0, -0.34)),
                    bevel_box("line", 0.62, 0.012, 0.045, r=0.002, segs=1, c=(0, 0, 0.34)),
                    bevel_box("line", 0.045, 0.012, 0.72, r=0.002, segs=1, c=(-0.29, 0, 0)),
                ],
                t=(wx(W, 0), -0.010, wz(H, cy)),
            )
            for cy in (2, 4)
        ],
        *_drain_grate(wx(W, -0.58), wz(H, 6.2), sx=0.28, sz=0.62),
        # 2-cell wide WALKABLE ARCADE CORRIDOR (x=1..2, y=1..6): smooth sandstone tile, ZERO divider strips or borders!
        *_floor_rect("pave", W, H, arcade_cells + arcade_open_ends, top_y=0.0, checker_slot="paveB"),
        # Shop interior warm cream tile
        *_floor_rect("tile", W, H, interior_cells, top_y=0.0, checker_slot="tileB"),
    ]

    # Interior & exterior walls (DO NOT close north/south ends of arcade!)
    skip_walls = {(1, 0), (2, 0), (1, 7), (2, 7)}
    walls, wboxes = _auto_wall_shell(grid, W, H, x_range=(3, W), back_h=1.60, side_h=1.32, front_h=0.40, upper="wall", wain="wain", cap="cap", skip_cells=skip_walls)
    parts.extend(walls)
    parts.extend(_auto_doors(grid, W, H, x_range=(3, W), jamb="woodDark", lintel="trim", h=1.36))

    # ── ARCADE NORTH & SOUTH OPEN ENDS: square pillars + LOW terracotta planters (NOT closed walls!) ──
    parts.extend(_pillar(wx(W, 0.62), wz(H, 0.0), 1.56, w=0.26, body="brick", cap="trim"))
    parts.extend(_pillar(wx(W, 2.38), wz(H, 0.0), 1.56, w=0.26, body="brick", cap="trim"))
    parts.extend(_planter_box(wx(W, 1.50), wz(H, -0.78), sx=1.12, sz=0.38, h=0.30, body="brick", leaf="leaf"))
    parts.extend(_pillar(wx(W, 0.62), wz(H, 7.0), 0.72, w=0.26, body="brick", cap="trim"))
    parts.extend(_pillar(wx(W, 2.38), wz(H, 7.0), 0.72, w=0.26, body="brick", cap="trim"))
    parts.extend(_planter_box(wx(W, 1.50), wz(H, 7.78), sx=1.12, sz=0.38, h=0.28, body="brick", leaf="leafB"))

    # ── TWO UNMISTAKABLE ARCHWAY EXITS at (3,2) and (3,5) connecting shop to arcade! ──
    for ey in (2, 5):
        parts.extend(_door_frame(wx(W, 3.0), wz(H, ey), h=1.32, width=0.66, rot_y=90, jamb="trim", lintel="gold"))
        # Warm brass step guide stripe on threshold (still flat, zero obstacle)
        parts.append(bevel_box("gold", 0.14, 0.010, 0.64, r=0.003, segs=1, c=(wx(W, 3.0), 0.005, wz(H, ey))))

    # Subtle overhanging arcade awning strip seated OUTSIDE the shop wall on arcade face (never clipping # blocks or archways!)
    # Split cleanly around exits (3,2) & (3,5) so doorway headroom & sightlines stay 100% open!
    parts.extend(_awning_strip(wx(W, 2.38), 1.62, wz(H, 1.15), TILE * 1.15, depth=0.38, slope_deg=24, slot_a="cloth", slot_b="trim", stripes=3, ry=-90))
    parts.extend(_awning_strip(wx(W, 2.38), 1.62, wz(H, 3.55), TILE * 1.55, depth=0.38, slope_deg=24, slot_a="cloth", slot_b="trim", stripes=4, ry=-90))
    parts.extend(_window_insert(wx(W, 12.2), 1.06, wz(H, 0) - 0.39, w=1.55, h=0.64, frame="woodDark", panes=3))
    parts.extend(_potted_plant(wx(W, 16.0), wz(H, 2.2), scale=1.02, tall=True))
    return {"shop_2-3": bake_ao_fast(parts, floor_y=0.0, wall_boxes=wboxes, strength=0.34)}, {"curb": d.get("curb")}


def build_2_4(d: dict) -> tuple[dict[str, list[Part]], dict]:
    """2-4 前後場 (16x8): Sage-mint split front/back cafe, SW garden notch, distinct floor zones (no divider lines!)."""
    grid, (W, H) = d["grid"], d["size"]
    solid = _floor_cells_matching(grid, lambda c, x, y: c != "_")
    parts = [
        _exterior_ground(W, H, "road", pad_x=2.2, pad_z_back=1.4, pad_z_front=1.4),
        # Three smooth material zones (ZERO divider strips!): left birch seating, top-right white griddle bay, bottom-right warm stone backroom!
        *_floor_rect("pave", W, H, [(x, y) for x, y in solid if x <= 8], top_y=0.0, checker_slot="paveB"),
        *_floor_rect("tile", W, H, [(x, y) for x, y in solid if x >= 9 and y <= 4], top_y=0.0, checker_slot="tileB"),
        *_floor_rect("trim", W, H, [(x, y) for x, y in solid if x >= 9 and y >= 5], top_y=0.0, checker_slot="tileB"),
    ]
    walls, wboxes = _auto_wall_shell(grid, W, H, back_h=1.60, side_h=1.32, front_h=0.40, upper="wall", wain="wain", cap="cap")
    parts.extend(walls)
    parts.extend(_auto_doors(grid, W, H, jamb="cap", lintel="trim", h=1.36))
    # SW garden terrace notch (cols 0..2, rows 6..7): brick planter + morning streetlamp!
    parts.extend(_planter_box(wx(W, 1.0), wz(H, 6.7), sx=1.85, sz=0.95, h=0.34, body="brick", leaf="grass"))
    parts.extend(_street_lamp(wx(W, -0.85), wz(H, 6.6), h=1.85))
    parts.extend(_awning_strip(wx(W, 2.2), 1.56, wz(H, 0) - 0.30, TILE * 3.8, depth=0.50, slot_a="wain", slot_b="trim", stripes=6))
    parts.extend(_window_insert(wx(W, 6.5), 1.06, wz(H, 0) - 0.39, w=1.40, h=0.62, frame="cap", panes=3))
    parts.extend(_potted_plant(wx(W, 16.0), wz(H, 3.0), scale=1.05, tall=True))
    return {"shop_2-4": bake_ao_fast(parts, floor_y=0.0, wall_boxes=wboxes, strength=0.33)}, {}


def build_2_5(d: dict) -> tuple[dict[str, list[Part]], dict]:
    """2-5 校門口 (17x8): Left sunny butter-yellow breakfast shop (10x8) + Right fictional '梧桐國小' gate & clear plaza (8x8)!"""
    grid, (W, H) = d["grid"], d["size"]
    z0_cells = _floor_cells_matching(grid, lambda c, x, y: c != "_", x_range=(0, 10))
    z1_cells = _floor_cells_matching(grid, lambda c, x, y: c != "_", x_range=(9, 17))
    ext = _exterior_ground(W, H, "road", pad_x=2.4, pad_z_back=1.4, pad_z_front=1.4)

    # Zone 0: Sunny butter-yellow corner breakfast shop
    z0_parts = [ext, *_floor_rect("tile", W, H, z0_cells, top_y=0.0, checker_slot="tileB")]
    z0_walls, z0_wb = _auto_wall_shell(grid, W, H, x_range=(0, 10), back_h=1.60, side_h=1.32, front_h=0.40, upper="wall", wain="wain", cap="cap")
    z0_parts.extend(z0_walls)
    z0_parts.extend(_auto_doors(grid, W, H, x_range=(0, 10), jamb="woodDark", lintel="trim", h=1.36))
    z0_parts.extend(_awning_strip(wx(W, 4.5), 1.56, wz(H, 0) - 0.30, TILE * 8.4, depth=0.52, slot_a="cloth", slot_b="trim", stripes=9))
    z0_parts.extend(_potted_plant(wx(W, -1.0), wz(H, 2.5), scale=1.05, tall=True))

    # Zone 1: Sunlit school courtyard plaza — student queue cells (13..15,3..6) 100% FLAT & CLEAR!
    z1_parts = [ext, *_floor_rect("pave", W, H, z1_cells, top_y=0.0, checker_slot="paveB")]
    # Skip right perimeter wall x=16 so we build iconic Taiwanese low brick wall + wrought-iron picket fence + GATE!
    skip_r = {(16, y) for y in range(H)}
    z1_walls, z1_wb = _auto_wall_shell(grid, W, H, x_range=(9, 17), back_h=1.52, side_h=1.24, front_h=0.38, upper="wall", wain="brick", cap="trim", skip_cells=skip_r)
    z1_parts.extend(z1_walls)

    # ── RIGHT SIDE: SCHOOL WALL, GREEN WROUGHT-IRON FENCE, TWIN GATE PIERS, '梧桐國小' PLAQUE! ──
    fx = wx(W, 16.0)
    for y in range(H):
        if y == 4:
            continue  # Open school gate E(16,4)!
        cz = wz(H, y)
        # Low brick base wall + cream cap
        z1_parts.append(bevel_box("brick", 0.34, 0.42, TILE, r=0.014, segs=2, c=(fx, 0.21, cz)))
        z1_parts.append(bevel_box("trim", 0.40, 0.055, TILE + 0.02, r=0.010, segs=2, c=(fx, 0.44, cz)))
        # Sage-green wrought-iron picket fence rods
        for k in range(4):
            oz = cz - TILE * 0.35 + k * TILE * 0.23
            z1_parts.append(pipe("water", [(fx, 0.46, oz), (fx, 1.02, oz)], 0.016, segs=8))
        z1_parts.append(bevel_box("waterDeep", 0.05, 0.045, TILE, r=0.008, segs=1, c=(fx, 0.96, cz)))

    # Twin stately school gate piers flanking E(16,4)
    z1_parts.extend(_pillar(fx, wz(H, 3.35), 1.72, w=0.44, body="trim", cap="brick", base="brick"))
    z1_parts.extend(_pillar(fx, wz(H, 4.65), 1.72, w=0.44, body="trim", cap="brick", base="brick"))
    # Arched fictional school gate lintel + '梧桐國小' plaque (cleanly oriented toward camera & courtyard!)
    z1_parts.append(bevel_box("trim", 0.44, 0.16, 1.85, r=0.020, segs=2, c=(fx, 1.76, wz(H, 4.0))))
    z1_parts.extend(_plaque_school_wutong(fx - 0.24, 1.80, wz(H, 4.0), ry=-90.0))

    # Outside right schoolyard decorative multi-lobe camphor trees & grass bed (well outside walkway/queue!)
    z1_parts.append(box("grass", 2.0, 0.10, TILE * 8.2, c=(fx + 1.45, -0.02, 0), mix=0.06, bottom=False))
    for tz in (1.2, 6.2):
        z1_parts.append(pipe("woodDark", [(fx + 1.35, 0.0, wz(H, tz)), (fx + 1.25, 1.08, wz(H, tz))], [0.12, 0.078], segs=12))
        for ox, oy, oz, rr, sl in [(0.0, 1.38, 0.0, 0.56, "grass"), (-0.30, 1.26, 0.24, 0.36, "leaf"), (0.28, 1.28, -0.22, 0.38, "leafDark"), (0.06, 1.62, 0.10, 0.36, "leafB"), (-0.12, 1.54, -0.22, 0.32, "leaf")]:
            z1_parts.append(sphere(sl, rr, rr * 0.78, rr, segs=16, rings=10, c=(fx + 1.25 + ox, oy, wz(H, tz) + oz)))

    # Clear seam arch stubs framing (9,2) and (9,6) passages between shop & courtyard
    z1_parts.extend(_pillar(wx(W, 9.0), wz(H, 0.0), 1.62, w=0.30, body="wain", cap="trim"))
    z1_parts.extend(_pillar(wx(W, 9.0), wz(H, 7.0), 0.72, w=0.30, body="wain", cap="trim"))

    return {
        "shop_2-5_z0": bake_ao_fast(z0_parts, floor_y=0.0, wall_boxes=z0_wb, strength=0.32),
        "shop_2-5_z1": bake_ao_fast(z1_parts, floor_y=0.0, wall_boxes=z1_wb, strength=0.32),
    }, {"screens": d["screens"], "zones": d.get("zones"), "bell": d.get("bell")}


SHOPS = {
    "1-1": build_1_1,
    "1-2": build_1_2,
    "1-3": build_1_3,
    "1-4": build_1_4,
    "1-5": lambda d: _two_floor_shophouse(
        d, id_str="1-5",
        f1_floor_slot="pave", f1_floor_alt="paveB",
        f2_floor_slot="tile", f2_floor_alt="tileB",
        wall_upper="wall", wain="wain", cap="cap", jamb="woodDark",
        stair_cols=(11, 14), dumbwaiter_cols=(1, 2), night=False,
    ),
    "1-6": lambda d: _two_floor_shophouse(
        d, id_str="1-6",
        f1_floor_slot="pave", f1_floor_alt="paveB",
        f2_floor_slot="tile", f2_floor_alt="tileB",
        wall_upper="wall", wain="wain", cap="cap", jamb="woodDark",
        stair_cols=(11, 14), dumbwaiter_cols=(1, 2), night=True,
    ),
    "2-1": build_2_1,
    "2-2": build_2_2,
    "2-3": build_2_3,
    "2-4": build_2_4,
    "2-5": build_2_5,
    "2-6": lambda d: _two_floor_shophouse(
        d, id_str="2-6",
        f1_floor_slot="pave", f1_floor_alt="paveB",
        f2_floor_slot="tile", f2_floor_alt="tileB",
        wall_upper="wall", wain="wain", cap="cap", jamb="wain",
        stair_cols=(4, 7), dumbwaiter_cols=None, breakfast_gable=True,
    ),
}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for level_id, builder in SHOPS.items():
        d = load_map(level_id)
        venue, pal = SHOP_PALETTES[level_id]
        nodes, extra = builder(d)
        book = shop_book(venue, pal)
        meta = {
            "id": level_id,
            "name": d["name"],
            "size": d["size"],
            "grid": d["grid"],
            "screens": d.get("screens"),
            "detail": "high-detail-pre-review",
            **extra,
        }
        res = write_bundle(
            OUT_DIR / f"{level_id}.glb",
            OUT_DIR / f"{level_id}.json",
            nodes,
            book,
            extras_fn=lambda n: {"name": n, "group": "shop", "level": level_id},
            meta_extra=meta,
        )
        tris = sum(v["tris"] for v in res["items"].values())
        print(f"shop {level_id} ({d['name']}): {res['bytes']/1024:.1f} KB, {res['nodes']} nodes, {tris:,} tris")


if __name__ == "__main__":
    main()
