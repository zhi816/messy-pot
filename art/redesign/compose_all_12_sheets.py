"""Compose all-12 master grid + per-shop empty/pop 844x390 & 667x325 sheets + 1-5/2-3 polish closeups,
and print/save exact sRGB luminance stats (day target 165..180, night 1-6 target 140..165, >225 <= 10%!).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ROUND = sys.argv[1] if len(sys.argv) > 1 else "all12_r1"
RAW = Path("/tmp/all12-renders") / ROUND
OUT = ROOT / "docs" / "art" / "redesign-shops" / "all-12"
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
F_SUB = load_font(15)
F_CAP = load_font(13)


def measure(fp: Path) -> tuple[float, float]:
    arr = np.asarray(Image.open(fp).convert("RGB"), dtype=np.float32)
    luma = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    return float(luma.mean()), float((luma > 225.0).mean() * 100.0)


def grid_sheet(title: str, sub: str, rows: list[list[tuple[str, str]]], cw: int, ch: int, out_name: str, stats: dict, bg=(228, 222, 210)):
    pad, hh, cap_h = 16, 68, 26
    ncols = max(len(r) for r in rows)
    W = pad + ncols * (cw + pad)
    H = hh + pad + len(rows) * (ch + cap_h + pad)
    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 12), title, fill=(40, 34, 28), font=F_TITLE)
    draw.text((pad, 42), sub, fill=(88, 76, 64), font=F_SUB)
    for ri, row in enumerate(rows):
        for ci, (fn, lbl) in enumerate(row):
            x = pad + ci * (cw + pad)
            y = hh + pad + ri * (ch + cap_h + pad)
            fp = RAW / fn
            if fp.exists():
                im = Image.open(fp).convert("RGB")
                if im.size != (cw, ch):
                    im = im.resize((cw, ch), Image.Resampling.LANCZOS)
                canvas.paste(im, (x, y))
            else:
                draw.rectangle((x, y, x + cw, y + ch), fill=(210, 170, 170))
                draw.text((x + 8, y + 8), f"MISSING {fn}", fill=(120, 20, 20), font=F_CAP)
            draw.rectangle((x, y, x + cw, y + ch), outline=(156, 146, 130), width=2)
            txt = f"{lbl}  [{stats[fn][0]:.1f} / >225:{stats[fn][1]:.1f}%]" if fn in stats else lbl
            draw.text((x + 3, y + ch + 5), txt, fill=(46, 38, 30), font=F_CAP)
    dest = OUT / out_name
    canvas.save(dest, "JPEG", quality=90, optimize=True)
    print(f"Saved {dest.relative_to(ROOT)} ({canvas.size[0]}x{canvas.size[1]}, {dest.stat().st_size/1024:.0f} KB)")


def main():
    stats = {}
    fails = []
    print(f"\n=== ALL-12 Luminance Report ({ROUND}) ===")
    for fp in sorted(RAW.glob("*.png")):
        m, hi = measure(fp)
        stats[fp.name] = (m, hi)
        is_zoom = fp.name.startswith("zoom_")
        is_night = fp.name.startswith("1-6_")
        lo, mx = (140.0, 165.0) if is_night else (165.0, 180.0)
        ok = (lo <= m <= mx) and (hi <= 10.0)
        status = "INFO" if is_zoom else ("PASS" if ok else "FAIL*")
        if not is_zoom and not ok:
            fails.append((fp.name, round(m, 2), round(hi, 2)))
        print(f"{fp.name:40s} {m:7.2f} {hi:6.2f}% {status:>6s}")

    (OUT / "luminance_stats.json").write_text(
        json.dumps(
            {
                "round": ROUND,
                "target_day": {"mean": [165, 180], "gt_225_max_pct": 10.0},
                "target_night_1_6": {"mean": [140, 165], "gt_225_max_pct": 10.0},
                "fail_count": len(fails),
                "fails": fails,
                "images": {k: {"mean": round(v[0], 2), "gt_225_pct": round(v[1], 2)} for k, v in stats.items()},
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"Core fails: {len(fails)} -> {fails}")

    if "--measure-only" in sys.argv:
        return

    # 1) Master 12-shop overview sheet (667x325 mobile camera crops, populated!)
    grid_sheet(
        "12 間店面重設計總表（手機視角 667×325，擺好東西）— 巷口小館 1-1～1-6",
        "每間獨立配色、窗形、燈具、地板、街景與主角；1-6 為夜間辦桌（均亮目標 140～165）",
        [
            [("1-1_pop_667x325.png", "1-1 街角湯攤（墨綠棚＋湯鍋招牌）"), ("1-2_pop_667x325.png", "1-2 麵攤開張（掛麵＋竹撈勺）"), ("1-3_pop_667x325.png", "1-3 坐滿了（橄欖綠＋貼牆燈籠拱）")],
            [("1-4_K_pop_667x325.png", "1-4 後巷廚房（鐵窗＋水管圍裙）"), ("1-4_D_pop_667x325.png", "1-4 內用廳（彩色老花磚牆）"), ("1-5_1F_pop_667x325.png", "1-5 1F（大淡花磚＋1.3×麵碗）")],
            [("1-5_2F_pop_667x325.png", "1-5 2F 包廂（山景壁畫＋屏風＋1F外牆）"), ("1-6_1F_pop_667x325.png", "1-6 1F 黃金夜（暖燈串）"), ("1-6_2F_pop_667x325.png", "1-6 2F 辦桌（大圓囍慶掛飾）")],
        ],
        cw=667, ch=325, out_name="master_alley_1-1_to_1-6_667x325.jpg", stats=stats,
    )
    grid_sheet(
        "12 間店面重設計總表（手機視角 667×325，擺好東西）— 早安早餐店 2-1～2-6",
        "每間獨立配色、窗形、燈具、地板、街景與主角（均亮目標 165～180、>225 ≤ 10%）",
        [
            [("2-1_pop_667x325.png", "2-1 鐵門拉開（灰藍鐵皮＋半開鐵捲門）"), ("2-2_pop_667x325.png", "2-2 早八隊伍（大飯糰＋蒸籠）"), ("2-3_pop_667x325.png", "2-3 機車早餐（後牆大豆漿杯＋無樑）")],
            [("2-4_pop_667x325.png", "2-4 前後場（透明隔間窗＋掛平底鍋）"), ("2-5_S_pop_667x325.png", "2-5 校門店內（大時鐘＋磚紅草綠）"), ("2-5_G_pop_667x325.png", "2-5 校門口（校門柱圍牆＋書包架）")],
            [("2-6_1F_pop_667x325.png", "2-6 1F 早午餐（大蛋餅鐵板招牌）"), ("2-6_2F_pop_667x325.png", "2-6 2F 露台（盆栽遮陽傘＋1F外牆）")],
        ],
        cw=667, ch=325, out_name="master_breakfast_2-1_to_2-6_667x325.jpg", stats=stats,
    )

    # 2) Closeups verifying frozen 1-5/2-3 + ALL 7 revised heroes!
    grid_sheet(
        "1-5 與 2-3 保留確認（凍結未動，僅補 1-5 2F 後牆出餐檯）",
        "1-5 2F：山景壁畫＋屏風＋1F 外牆｜2-3：後牆正面大豆漿杯＋燈箱間距",
        [
            [("zoom_1-5_2F_mural_screen_facade.png", "1-5 2F（山景壁畫＋屏風＋1F外牆）"), ("zoom_2-3_back_wall_cup_gap.png", "2-3 後牆正面豆漿杯＋燈箱間距")],
        ],
        cw=720, ch=540, out_name="fixes_1-5_2-3_closeups.jpg", stats=stats,
    )
    grid_sheet(
        "本輪升級 7 大主角特寫驗收（1-2／2-1／2-2／2-4／2-5／2-6／1-6）",
        "1-2 立體掛麵｜2-1 大鐵捲門透光｜2-2 立體飯糰＋冒煙蒸籠｜2-4 白鐵隔間窗｜2-5 校門樹單時鐘｜2-6 露台花台｜1-6 正確囍字不被擋",
        [
            [("zoom_1-2_noodles.png", "1-2 立體掛麵架＋左右竹撈勺"), ("zoom_2-1_shutter.png", "2-1 放大半開鐵捲門＋透光"), ("zoom_2-2_onigiri.png", "2-2 立體大飯糰（海苔＋肉鬆）"), ("zoom_2-2_steamers.png", "2-2 七層冒煙大蒸籠")],
            [("zoom_2-4_partition.png", "2-4 白鐵框透明隔間矮窗"), ("zoom_2-5_gate_clock.png", "2-5 校門柱開門樹公布欄單時鐘"), ("zoom_2-6_2F_terrace.png", "2-6 2F 露台花台盆栽遮陽傘"), ("zoom_1-6_2F_double_xi.png", "1-6 2F 正確「囍」字高置無遮擋")],
        ],
        cw=540, ch=405, out_name="heroes_v2_closeups.jpg", stats=stats,
    )

    # 3) Batch sheets: Empty & Pop at 844x390 and 667x325 for ALL 17 views!
    groups = [
        ("alley_1-1_to_1-3", ["1-1", "1-2", "1-3"], "巷口 1-1、1-3（凍結）、1-2（精細度升級）"),
        ("alley_1-4_and_1-5", ["1-4_K", "1-4_D", "1-5_1F", "1-5_2F"], "巷口 1-4（奶油青瓷花磚＋升級）、1-5（凍結）"),
        ("alley_1-6_night", ["1-6_1F", "1-6_2F"], "巷口 1-6 黃金夜（凍結，目標均亮 140～165）"),
        ("breakfast_2-1_to_2-3", ["2-1", "2-2", "2-3"], "早餐 2-1、2-3（凍結）、2-2（立體飯糰與精細度升級）"),
        ("breakfast_2-4_and_2-5", ["2-4", "2-5_S", "2-5_G"], "早餐 2-4（後場窗＋升級）、2-5（校門口早餐推車廣場升級）"),
        ("breakfast_2-6", ["2-6_1F", "2-6_2F"], "早餐 2-6 週末早午餐（1F 門檻修＋升級、2F 凍結）"),
    ]
    for slug, keys, label in groups:
        for cw, ch in ((844, 390), (667, 325)):
            rows = [[(f"{k}_empty_{cw}x{ch}.png", f"{k} 空店"), (f"{k}_pop_{cw}x{ch}.png", f"{k} 擺設後")] for k in keys]
            grid_sheet(f"{label}：空店與擺好東西（{cw}×{ch}）", "均亮 165～180（1-6 夜景 140～165）、>225 ≤ 10%", rows, cw=cw, ch=ch, out_name=f"{slug}_{cw}x{ch}.jpg", stats=stats)

    # 4) Seam proof side-by-side sheet for 1-4 & 2-5!
    grid_sheet(
        "1-4 與 2-5 單一連續模型交界並排證明（844×390）",
        "左右兩個鏡頭拍的是同一個 shop_1-4 / shop_2-5 模型，交界地板、檯面與櫃體完全同色，四周無空地",
        [
            [("1-4_K_pop_844x390.png", "1-4 廚房鏡頭（灰青磚＋奶油青瓷花磚＋白鐵檯＋青綠櫃）"), ("1-4_D_pop_844x390.png", "1-4 內用鏡頭（完全同一模型同色）")],
            [("2-5_S_pop_844x390.png", "2-5 店內鏡頭（磨石子＋紅磚校庭＋單一時鐘）"), ("2-5_G_pop_844x390.png", "2-5 校門鏡頭（完全同一模型同色）")],
        ],
        cw=844, ch=390, out_name="seam_1-4_2-5_proof.jpg", stats=stats,
    )

    # 5) 4-shop v3 fix closeup sheet!
    grid_sheet(
        "本輪 4 間修正特寫（2-4 後場窗／2-6 1F 左窗／2-5 校門）",
        "2-4：薄荷腰牆＋粗白框玻璃＋中央開出餐口｜2-6 1F：木框窗格＋玻璃反光＋窗外街景｜2-5：雙門柱＋開門＋樹",
        [
            [("zoom_2-4_window_pop.png", "2-4 後場的窗（實擺人物）"), ("zoom_2-6_1F_left_window.png", "2-6 1F 左牆外帶窗＋玻璃反光＋街景"), ("zoom_2-5_gate_clock.png", "2-5 校門柱開門樹單時鐘")],
        ],
        cw=640, ch=480, out_name="fixes_4_shops_v3_closeups.jpg", stats=stats,
    )


if __name__ == "__main__":
    main()
