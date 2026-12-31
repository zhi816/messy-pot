"""TRUE point-in-triangle GLB counter & walkway checker for all 12 redesign shops!
    python3 check_counters.py [dir with uncompressed <id>.glb] [id ...]

Default: assets/glb/redesign/shops and the 12 shops of 1-1..2-6. Reads the level map docs/levels/data/<id>.json and tests every cell center (wx, wz) against
EVERY actual triangle in shop_* (non-wall/out/glass/shade) inside y in [0.44, 0.58] (counter top)
and y in [0.03, 0.16] (platform base for U/J).
Also checks that every walkway/seat cell (., ,, H, h, t, E) is NOT blocked by a counter top!
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LEVELS = ROOT / "docs" / "levels" / "data"
SHOPS = ROOT / "assets" / "glb" / "redesign" / "shops"
TILE = 0.75

NEED_COUNTER = set("=123456789CSGANWBDLM")
NEED_BASE = set("UJ")
NO_COUNTER = set(".,HhtE")


def load_glb_inside_tris(glb_path: Path):
    """Return list of (node_name, tris_Mx3x3_float64) for every inside mesh."""
    raw = glb_path.read_bytes()
    jlen = struct.unpack("<I", raw[12:16])[0]
    j = json.loads(raw[20 : 20 + jlen])
    buf = raw[20 + jlen + 8 :]
    out = []
    for n in j["nodes"]:
        nm = n.get("name", "")
        if not nm.startswith("shop_"):
            continue
        if any(nm.endswith(s) for s in ("_walls", "_out", "_glass", "_shade")):
            continue
        mi = n.get("mesh")
        if mi is None:
            continue
        trans = np.array(n.get("translation", [0.0, 0.0, 0.0]), dtype=np.float64)
        for prim in j["meshes"][mi]["primitives"]:
            pa = j["accessors"][prim["attributes"]["POSITION"]]
            pbv = j["bufferViews"][pa["bufferView"]]
            pts = np.frombuffer(buf, dtype=np.float32, count=pa["count"] * 3, offset=pbv.get("byteOffset", 0) + pa.get("byteOffset", 0)).reshape(-1, 3).astype(np.float64) + trans
            if "indices" in prim:
                ia = j["accessors"][prim["indices"]]
                ibv = j["bufferViews"][ia["bufferView"]]
                dt = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[ia["componentType"]]
                idx = np.frombuffer(buf, dtype=dt, count=ia["count"], offset=ibv.get("byteOffset", 0) + ia.get("byteOffset", 0)).reshape(-1, 3)
            else:
                idx = np.arange(len(pts)).reshape(-1, 3)
            out.append((nm, pts[idx]))
    return out


def point_in_tris_xz(px: float, pz: float, tris: np.ndarray) -> bool:
    """Vectorized 2D barycentric test: is (px, pz) inside any triangle's XZ projection?"""
    if len(tris) == 0:
        return False
    ax, az = tris[:, 0, 0], tris[:, 0, 2]
    bx, bz = tris[:, 1, 0], tris[:, 1, 2]
    cx, cz = tris[:, 2, 0], tris[:, 2, 2]
    v0x, v0z = cx - ax, cz - az
    v1x, v1z = bx - ax, bz - az
    v2x, v2z = px - ax, pz - az
    dot00 = v0x * v0x + v0z * v0z
    dot01 = v0x * v1x + v0z * v1z
    dot02 = v0x * v2x + v0z * v2z
    dot11 = v1x * v1x + v1z * v1z
    dot12 = v1x * v2x + v1z * v2z
    denom = dot00 * dot11 - dot01 * dot01
    good = np.abs(denom) > 1e-10
    if not np.any(good):
        return False
    inv = np.zeros_like(denom)
    inv[good] = 1.0 / denom[good]
    u = (dot11 * dot02 - dot01 * dot12) * inv
    v = (dot00 * dot12 - dot01 * dot02) * inv
    eps = 0.02
    return bool(np.any(good & (u >= -eps) & (v >= -eps) & (u + v <= 1.0 + eps)))


def main():
    shops = Path(sys.argv[1]) if len(sys.argv) > 1 else SHOPS
    ids = sys.argv[2:] or ["1-1", "1-2", "1-3", "1-4", "1-5", "1-6", "2-1", "2-2", "2-3", "2-4", "2-5", "2-6"]
    tot_miss = 0
    tot_blk = 0
    tot_rt = 0
    tot_p = 0
    for sid in ids:
        grid = json.loads((LEVELS / f"{sid}.json").read_text(encoding="utf-8"))["grid"]
        W, H = len(grid[0]), len(grid)
        meshes = load_glb_inside_tris(shops / f"{sid}.glb")
        all_tris = np.concatenate([t for _, t in meshes], axis=0)
        # Filter horizontal surface triangles once!
        ymin = all_tris[:, :, 1].min(axis=1)
        ymax = all_tris[:, :, 1].max(axis=1)
        top_tris = all_tris[(ymin >= 0.44) & (ymax <= 0.58)]
        base_tris = all_tris[(ymin >= 0.025) & (ymax <= 0.16)]
        # Also detect non-horizontal? No, curved_counter_with_rim top slab is flat at ~0.52.
        missing, blocked, rt_bad, p_bad = [], [], [], []
        for cz, row in enumerate(grid):
            for cx, ch in enumerate(row):
                if ch in ("#", "_", "V", "X"):
                    continue
                wx = (cx + 0.5 - W / 2.0) * TILE
                wz = (cz + 0.5 - H / 2.0) * TILE
                has_top = point_in_tris_xz(wx, wz, top_tris)
                has_base = point_in_tris_xz(wx, wz, base_tris)
                if ch in NEED_COUNTER and not has_top:
                    missing.append((cx, cz, ch))
                elif ch in NEED_BASE and not (has_base or has_top):
                    missing.append((cx, cz, ch))
                elif ch in NO_COUNTER and has_top:
                    blocked.append((cx, cz, ch))
                elif ch in ("R", "T") and has_top:
                    rt_bad.append((cx, cz, ch))
                elif ch == "P" and not has_top:
                    # Note: 'P' means pickup window/cell on outer wall — let's report clearly!
                    p_bad.append((cx, cz, ch))
        tot_miss += len(missing)
        tot_blk += len(blocked)
        tot_rt += len(rt_bad)
        tot_p += len(p_bad)
        ok = not missing and not blocked and not rt_bad
        print(f"[{sid}] {'PASS' if ok else 'FAIL'}  missing={len(missing)} {missing}  blocked={len(blocked)} {blocked}  R/T_under_top={rt_bad}  P_no_top={p_bad}")
    print(f"\nTOTAL: missing={tot_miss}  blocked={tot_blk}  R/T_under_top={tot_rt}  P_no_top={tot_p}")
    sys.exit(1 if tot_miss or tot_blk or tot_rt else 0)


if __name__ == "__main__":
    main()
