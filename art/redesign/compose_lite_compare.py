"""Compose real rendered Fine vs -lite.glb side-by-side comparison sheets for ALL 12 shops,
with exact triangle count, raw KB, gzip KB, and mean absolute RGB difference (MAE).
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FINE = Path("/tmp/all12-renders/all12_v3_final")
LITE = Path("/tmp/all12-renders/all12_v3_lite")
OUT = ROOT / "docs" / "art" / "redesign-shops" / "all-12"
STATS = {r["id"]: r for r in json.loads((OUT / "lite_stats.json").read_text(encoding="utf-8"))}


def load_font(sz: int):
    for fp in (
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ):
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                pass
    return ImageFont.load_default()


F_TITLE = load_font(24)
F_SUB = load_font(15)
F_CAP = load_font(13)


def make_sheet(title: str, sub: str, entries: list[tuple[str, str]], out_name: str):
    cw, ch, pad, hh, cap_h = 667, 325, 14, 68, 28
    W = pad + 2 * (cw + pad)
    H = hh + pad + len(entries) * (ch + cap_h + pad)
    canvas = Image.new("RGB", (W, H), (228, 222, 210))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 12), title, fill=(40, 34, 28), font=F_TITLE)
    draw.text((pad, 42), sub, fill=(88, 76, 64), font=F_SUB)
    diffs = {}
    for ri, (sid, img_key) in enumerate(entries):
        fn = f"{img_key}_pop_667x325.png"
        f_im = Image.open(FINE / fn).convert("RGB")
        l_im = Image.open(LITE / fn).convert("RGB")
        fa = np.asarray(f_im, dtype=np.float32)
        la = np.asarray(l_im, dtype=np.float32)
        mae = float(np.abs(fa - la).mean())
        diffs[img_key] = round(mae, 3)
        st = STATS[sid]
        y = hh + pad + ri * (ch + cap_h + pad)
        for ci, (im, lbl) in enumerate([
            (f_im, f"{img_key} 精細版 [{st['fine_tris']:,} 面 | {st['fine_raw']/1024:.0f} KB | gz {st['fine_gz']/1024:.1f} KB]"),
            (l_im, f"{img_key} 輕量版 -lite.glb [{st['lite_tris']:,} 面 | {st['lite_raw']/1024:.0f} KB | gz {st['lite_gz']/1024:.1f} KB | MAE {mae:.2f}]"),
        ]):
            x = pad + ci * (cw + pad)
            canvas.paste(im, (x, y))
            draw.rectangle((x, y, x + cw, y + ch), outline=(156, 146, 130), width=2)
            draw.text((x + 4, y + ch + 6), lbl, fill=(46, 38, 30), font=F_CAP)
    dest = OUT / out_name
    canvas.save(dest, "JPEG", quality=90, optimize=True)
    print(f"Saved {dest.relative_to(ROOT)} ({canvas.size[0]}x{canvas.size[1]}, {dest.stat().st_size/1024:.0f} KB) MAE={diffs}")
    return diffs


def main():
    d1 = make_sheet(
        "精細版 vs 輕量版 -lite.glb 並排對照（巷口 1-1～1-6，手機 667×325）",
        "gltfpack 1.3.0 (-cc -kn -ke -vp 16 -vn 10)：面數零減損、gzip 縮至 22%～29%",
        [("1-1", "1-1"), ("1-2", "1-2"), ("1-3", "1-3"), ("1-4", "1-4_K"), ("1-4", "1-4_D"), ("1-5", "1-5_1F"), ("1-6", "1-6_2F")],
        "fine_vs_lite_alley_1-1_to_1-6.jpg",
    )
    d2 = make_sheet(
        "精細版 vs 輕量版 -lite.glb 並排對照（早餐 2-1～2-6，手機 667×325）",
        "gltfpack 1.3.0 (-cc -kn -ke -vp 16 -vn 10)：面數零減損、gzip 縮至 22%～29%",
        [("2-1", "2-1"), ("2-2", "2-2"), ("2-3", "2-3"), ("2-4", "2-4"), ("2-5", "2-5_S"), ("2-5", "2-5_G"), ("2-6", "2-6_1F"), ("2-6", "2-6_2F")],
        "fine_vs_lite_breakfast_2-1_to_2-6.jpg",
    )
    # Also compute MAE across ALL 17 views and save into lite_stats.json!
    all_mae = {}
    for fp in sorted(LITE.glob("*_pop_667x325.png")):
        key = fp.name.replace("_pop_667x325.png", "")
        fa = np.asarray(Image.open(FINE / fp.name).convert("RGB"), dtype=np.float32)
        la = np.asarray(Image.open(fp).convert("RGB"), dtype=np.float32)
        all_mae[key] = round(float(np.abs(fa - la).mean()), 4)
    print("All 17-view Fine vs Lite RGB MAE:", all_mae)
    (OUT / "fine_vs_lite_mae.json").write_text(json.dumps(all_mae, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
