"""Compose labeled review sheets & measure exact sRGB luminance for Pilot v3 (1-5 & 2-3)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ROUND = sys.argv[1] if len(sys.argv) > 1 else "v3_r1"
RAW = Path("/tmp/pilot-v3-renders") / ROUND
OUT = ROOT / "docs" / "art" / "redesign-shops" / "pilot-v3"
OUT.mkdir(parents=True, exist_ok=True)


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
F_SUB = load_font(16)
F_CAP = load_font(13)


def measure_luma(fp: Path) -> tuple[float, float]:
    arr = np.asarray(Image.open(fp).convert("RGB"), dtype=np.float32)
    luma = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    mean = float(luma.mean())
    pct_hi = float((luma > 225.0).mean() * 100.0)
    return mean, pct_hi


def badge_text(fname: str, label: str, stats: dict[str, tuple[float, float]]) -> str:
    if fname in stats:
        m, hi = stats[fname]
        return f"{label}  [均亮 {m:.1f} / >225: {hi:.1f}%]"
    return label


def grid_sheet(
    title: str,
    subtitle: str,
    rows: list[list[tuple[str, str]]],
    cell_w: int,
    cell_h: int,
    out_name: str,
    stats: dict[str, tuple[float, float]],
    bg=(230, 224, 212),
):
    pad = 18
    header_h = 72
    cap_h = 28
    ncols = max(len(r) for r in rows)
    nrows = len(rows)
    W = pad + ncols * (cell_w + pad)
    H = header_h + pad + nrows * (cell_h + cap_h + pad)
    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 14), title, fill=(44, 36, 30), font=F_TITLE)
    draw.text((pad, 46), subtitle, fill=(92, 78, 66), font=F_SUB)
    for r_i, row in enumerate(rows):
        for c_i, (fname, label) in enumerate(row):
            x = pad + c_i * (cell_w + pad)
            y = header_h + pad + r_i * (cell_h + cap_h + pad)
            fp = RAW / fname
            if fp.exists():
                im = Image.open(fp).convert("RGB")
                if im.size != (cell_w, cell_h):
                    im = im.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
                canvas.paste(im, (x, y))
            else:
                draw.rectangle((x, y, x + cell_w, y + cell_h), fill=(210, 175, 170))
                draw.text((x + 12, y + 12), f"MISSING: {fname}", fill=(120, 25, 25), font=F_CAP)
            draw.rectangle((x, y, x + cell_w, y + cell_h), outline=(160, 148, 132), width=2)
            draw.text((x + 4, y + cell_h + 6), badge_text(fname, label, stats), fill=(48, 38, 32), font=F_CAP)
    dest = OUT / out_name
    canvas.save(dest, "JPEG", quality=92, optimize=True)
    print(f"Saved {dest.relative_to(ROOT)} ({canvas.size[0]}x{canvas.size[1]}, {dest.stat().st_size/1024:.0f} KB)")


def main():
    stats: dict[str, tuple[float, float]] = {}
    core_files = [
        "1-5_1F_empty_844x390.png", "1-5_1F_pop_844x390.png",
        "1-5_1F_empty_667x325.png", "1-5_1F_pop_667x325.png",
        "1-5_2F_empty_844x390.png", "1-5_2F_pop_844x390.png",
        "1-5_2F_empty_667x325.png", "1-5_2F_pop_667x325.png",
        "2-3_empty_844x390.png", "2-3_pop_844x390.png",
        "2-3_empty_667x325.png", "2-3_pop_667x325.png",
    ]
    all_pngs = sorted(RAW.glob("*.png"))
    print(f"\n=== Luminance Report ({ROUND}) — target core mean 165..180, >225 <= 10.0% ===")
    print(f"{'file':42s} {'mean':>7s} {'>225%':>7s} {'status':>10s}")
    fail_count = 0
    for fp in all_pngs:
        m, hi = measure_luma(fp)
        stats[fp.name] = (m, hi)
        is_core = fp.name in core_files
        ok = (165.0 <= m <= 180.0) and (hi <= 10.0)
        tag = "PASS" if ok else ("FAIL*" if is_core else "INFO")
        if is_core and not ok:
            fail_count += 1
        print(f"{fp.name:42s} {m:7.2f} {hi:6.2f}% {tag:>10s}")

    (OUT / "luminance_stats.json").write_text(
        json.dumps(
            {
                "round": ROUND,
                "target": {"mean_min": 165, "mean_max": 180, "gt_225_max_pct": 10.0},
                "core_pass": fail_count == 0,
                "images": {k: {"mean": round(v[0], 2), "gt_225_pct": round(v[1], 2), "core": k in core_files} for k, v in stats.items()},
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    if "--measure-only" in sys.argv:
        print(f"Core fails: {fail_count}")
        return

    # 1) Compare against live shipped 2-1 AND 4-2!
    grid_sheet(
        "1-5 翻新老麵館 v3 vs 已上線 2-1／4-2（亮度降階＋新 10 桌 26 位，844×390）",
        "左：已上線 2-1／4-2（同光照渲染）｜右：新版 1-5（目標均亮 165～180、>225 ≤ 10%）",
        [
            [("live_2-1_844x390.png", "已上線 2-1"), ("1-5_2F_empty_844x390.png", "1-5 2F 包廂 空店")],
            [("live_4-2_844x390.png", "已上線 4-2"), ("1-5_1F_empty_844x390.png", "1-5 1F 廚房與客席 空店")],
        ],
        cell_w=844, cell_h=390, out_name="1-5_compare_live_2-1_4-2.jpg", stats=stats,
    )
    grid_sheet(
        "2-3 機車族早餐店 v3 vs 已上線 2-1／4-2（亮度降階＋無橫樑騎樓，844×390）",
        "左：已上線 2-1／4-2（同光照渲染）｜右：新版 2-3（奶茶黃＋灰藍＋磚紅＋淺灰磨石子）",
        [
            [("live_2-1_844x390.png", "已上線 2-1"), ("2-3_empty_844x390.png", "2-3 空店")],
            [("live_4-2_844x390.png", "已上線 4-2"), ("2-3_pop_844x390.png", "2-3 擺設後（1.25× 機車）")],
        ],
        cell_w=844, cell_h=390, out_name="2-3_compare_live_2-1_4-2.jpg", stats=stats,
    )

    # 2) Closeups — 1-5 (stairs, mural, exhaust hood, VV arrows)
    grid_sheet(
        "1-5 放大檢視：統一木色樓梯、封閉樓梯間、麵碗壁畫、不鏽鋼抽油煙機、送菜梯",
        "檢查：2F 下樓見一樓地板無天空、麵碗無燈籠遮擋、左牆改不鏽鋼抽油煙機、VV 上下箭頭",
        [
            [("zoom_1-5_1F_up_stairs.png", "1F 統一木色上樓梯"), ("zoom_1-5_2F_down_stairs.png", "2F 室內封閉樓梯間（無天空）")],
            [("zoom_1-5_1F_mural.png", "1F 1.3× 花磚麵碗壁畫"), ("zoom_1-5_1F_exhaust_hood.png", "1F 左牆不鏽鋼抽油煙機")],
            [("zoom_1-5_1F_dumbwaiter_up.png", "1F 送菜梯 ↑"), ("zoom_1-5_2F_dumbwaiter_down.png", "2F 送菜梯 ↓")],
        ],
        cell_w=720, cell_h=540, out_name="1-5_closeups.jpg", stats=stats,
    )

    # 3) Closeups — 2-3 (scooters, soy-milk cup, awning/lightbox clearance)
    grid_sheet(
        "2-3 放大檢視：無橫樑機車位、正面豆漿杯招牌、遮雨棚／燈箱間距",
        "檢查：機車 1.25× 且無樑無柱、停車格淺底、豆漿杯正面朝鏡頭、遮雨棚與燈箱不相撞",
        [
            [("zoom_2-3_scooters_bay.png", "2-3 1.25× 機車＋淺色停車格＋無橫樑"), ("zoom_2-3_soy_milk_cup.png", "2-3 正面豆漿杯立體招牌")],
            [("zoom_2-3_awning_lightbox.png", "2-3 遮雨棚與燈箱間距＋對街連續店面"), ("2-3_pop_667x325.png", "2-3 667×325 手機實測")],
        ],
        cell_w=720, cell_h=540, out_name="2-3_closeups.jpg", stats=stats,
    )

    # 4) Empty & pop 844x390 and 667x325
    grid_sheet(
        "1-5 翻新老麵館 v3：空店與擺好東西（844×390，10 桌 26 位）",
        "上排 2F 包廂（奶茶牆＋暖木腰板＋放大淡花磚）｜下排 1F 廚房客席（前牆包住 r14 櫃檯）",
        [
            [("1-5_2F_empty_844x390.png", "1-5 2F 空店"), ("1-5_2F_pop_844x390.png", "1-5 2F 擺設後")],
            [("1-5_1F_empty_844x390.png", "1-5 1F 空店"), ("1-5_1F_pop_844x390.png", "1-5 1F 擺設後")],
        ],
        cell_w=844, cell_h=390, out_name="1-5_empty_and_pop_844x390.jpg", stats=stats,
    )
    grid_sheet(
        "1-5 翻新老麵館 v3：空店與擺好東西（667×325 手機實測）",
        "檢查最小橫向螢幕上的亮度、麵碗主角、上下樓方向、2F 包廂區別與台灣小店物件",
        [
            [("1-5_2F_empty_667x325.png", "1-5 2F 空店"), ("1-5_2F_pop_667x325.png", "1-5 2F 擺設後")],
            [("1-5_1F_empty_667x325.png", "1-5 1F 空店"), ("1-5_1F_pop_667x325.png", "1-5 1F 擺設後")],
        ],
        cell_w=667, cell_h=325, out_name="1-5_empty_and_pop_667x325.jpg", stats=stats,
    )
    grid_sheet(
        "2-3 機車族早餐店 v3：空店與擺好東西（844×390）",
        "無橫樑無前柱＋1.25× 機車＋淺色停車格＋正面豆漿杯＋對街連續店面",
        [
            [("2-3_empty_844x390.png", "2-3 空店"), ("2-3_pop_844x390.png", "2-3 擺設後")],
        ],
        cell_w=844, cell_h=390, out_name="2-3_empty_and_pop_844x390.jpg", stats=stats,
    )
    grid_sheet(
        "2-3 機車族早餐店 v3：空店與擺好東西（667×325 手機實測）",
        "檢查亮度、機車可見度、豆漿杯辨識、遮雨棚燈箱與角落小店物件",
        [
            [("2-3_empty_667x325.png", "2-3 空店"), ("2-3_pop_667x325.png", "2-3 擺設後")],
        ],
        cell_w=667, cell_h=325, out_name="2-3_empty_and_pop_667x325.jpg", stats=stats,
    )
    print(f"Core luminance fails: {fail_count}")


if __name__ == "__main__":
    main()
