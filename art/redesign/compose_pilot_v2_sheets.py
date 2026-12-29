"""Compose labeled review sheets for Pilot v2 ("老店新開": 1-5 flipped + 2-3 open arcade)."""
from __future__ import annotations

import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ROUND = sys.argv[1] if len(sys.argv) > 1 else "v2_r1"
RAW = Path("/tmp/pilot-v2-renders") / ROUND
OUT = ROOT / "docs" / "art" / "redesign-shops" / "pilot-v2"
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


F_TITLE = load_font(25)
F_SUB = load_font(17)
F_CAP = load_font(14)


def grid_sheet(title: str, subtitle: str, rows: list[list[tuple[str, str]]], cell_w: int, cell_h: int, out_name: str, bg=(247, 243, 234)):
    pad = 18
    header_h = 72
    cap_h = 28
    ncols = max(len(r) for r in rows)
    nrows = len(rows)
    W = pad + ncols * (cell_w + pad)
    H = header_h + pad + nrows * (cell_h + cap_h + pad)
    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 14), title, fill=(48, 40, 34), font=F_TITLE)
    draw.text((pad, 46), subtitle, fill=(102, 86, 74), font=F_SUB)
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
                draw.rectangle((x, y, x + cell_w, y + cell_h), fill=(220, 185, 180))
                draw.text((x + 12, y + 12), f"MISSING: {fname}", fill=(120, 25, 25), font=F_CAP)
            draw.rectangle((x, y, x + cell_w, y + cell_h), outline=(190, 178, 160), width=2)
            draw.text((x + 4, y + cell_h + 6), label, fill=(58, 46, 38), font=F_CAP)
    dest = OUT / out_name
    canvas.save(dest, "JPEG", quality=92, optimize=True)
    print(f"Saved {dest.relative_to(ROOT)} ({canvas.size[0]}x{canvas.size[1]}, {dest.stat().st_size/1024:.0f} KB)")


def main():
    # 1) Compare against live shipped 2-1 AND 4-2!
    grid_sheet(
        "1-5 翻新老麵館 vs 已上線 2-1／4-2（豐富度與明亮復古並排對照，844×390）",
        "左：已上線 2-1／4-2｜右：新版 1-5（上＝2F 包廂，下＝1F 廚房與客席，奶油白＋薄荷綠＋珊瑚橘＋芥末黃）",
        [
            [("live_2-1_844x390.png", "已上線 2-1（明亮基準）"), ("1-5_2F_empty_844x390.png", "新版 1-5 2F 二樓包廂（窗外屋頂藍天＋前緣樓梯口）")],
            [("live_4-2_844x390.png", "已上線 4-2（豐富度基準）"), ("1-5_1F_empty_844x390.png", "新版 1-5 1F 一樓（花磚麵碗壁畫主角＋上樓階梯）")],
        ],
        cell_w=844, cell_h=390, out_name="1-5_compare_live_2-1_4-2.jpg",
    )
    grid_sheet(
        "2-3 機車族早餐店 vs 已上線 2-1／4-2（豐富度與明亮復古並排對照，844×390）",
        "左：已上線 2-1／4-2｜右：新版 2-3（奶油黃＋天空藍＋番茄紅＋淺色磨石子＋開放式細樑燈串騎樓）",
        [
            [("live_2-1_844x390.png", "已上線 2-1（明亮基準）"), ("2-3_empty_844x390.png", "新版 2-3 空店（大豆漿杯＋機車燈箱＋安全帽架＋車牌黑板）")],
            [("live_4-2_844x390.png", "已上線 4-2（豐富度基準）"), ("2-3_pop_844x390.png", "新版 2-3 擺設後（兩台機車與騎士完全無遮擋！）")],
        ],
        cell_w=844, cell_h=390, out_name="2-3_compare_live_2-1_4-2.jpg",
    )

    # 2) Zoomed closeups of split UP/DOWN stairs + dumbwaiter arrows + 2-3 arcade hero!
    grid_sheet(
        "1-5 雙層異構樓梯與送菜梯方向箭頭放大檢視（＋2-3 騎樓主角近拍）",
        "1F 往後往上走進牆裡（盡頭透二樓暖光）；2F 前緣開洞往前往下走（見一樓薄荷磁磚暖光）",
        [
            [("zoom_1-5_1F_up_stairs.png", "1F 後牆上樓梯（階面朝鏡頭＋↑箭頭＋二樓暖光）"), ("zoom_1-5_2F_down_stairs.png", "2F 前緣樓梯口（往下踏＋↓地墊箭頭＋見一樓地板）")],
            [("zoom_1-5_1F_dumbwaiter_up.png", "1F 送菜梯 VV（↑往上箭頭）"), ("zoom_1-5_2F_dumbwaiter_down.png", "2F 送菜梯 VV（↓往下箭頭）")],
            [("zoom_2-3_arcade_scooters_hero.png", "2-3 騎樓近拍（細樑燈串＋豆漿杯立體招牌＋兩台無遮擋機車）"), ("2-3_pop_667x325.png", "2-3 667×325 手機視角對照")],
        ],
        cell_w=720, cell_h=540, out_name="1-5_stairs_and_2-3_hero_closeup.jpg",
    )

    # 3) Empty & populated at exact 844x390 and 667x325
    grid_sheet(
        "1-5 翻新老麵館：空店與擺好東西（844×390，樓上在上排、樓下在下排）",
        "新地圖 y → 14−y；連貫圓角空櫃檯＋獨立設備／冷藏櫃／貨架／桌椅／人物",
        [
            [("1-5_2F_empty_844x390.png", "1-5 2F 空店 844×390"), ("1-5_2F_pop_844x390.png", "1-5 2F 擺設後 844×390")],
            [("1-5_1F_empty_844x390.png", "1-5 1F 空店 844×390"), ("1-5_1F_pop_844x390.png", "1-5 1F 擺設後 844×390")],
        ],
        cell_w=844, cell_h=390, out_name="1-5_empty_and_pop_844x390.jpg",
    )
    grid_sheet(
        "1-5 翻新老麵館：空店與擺好東西（667×325 手機實測尺寸）",
        "檢查最小橫向螢幕是否一眼看出麵碗壁畫主角、上下樓方向、二樓視野與滿牆細節",
        [
            [("1-5_2F_empty_667x325.png", "1-5 2F 空店 667×325"), ("1-5_2F_pop_667x325.png", "1-5 2F 擺設後 667×325")],
            [("1-5_1F_empty_667x325.png", "1-5 1F 空店 667×325"), ("1-5_1F_pop_667x325.png", "1-5 1F 擺設後 667×325")],
        ],
        cell_w=667, cell_h=325, out_name="1-5_empty_and_pop_667x325.jpg",
    )
    grid_sheet(
        "2-3 機車族早餐店：空店與擺好東西（844×390）",
        "奶油黃＋天空藍＋番茄紅＋淺色磨石子；細樑燈串騎樓讓兩台機車與騎士完全清楚",
        [
            [("2-3_empty_844x390.png", "2-3 空店 844×390"), ("2-3_pop_844x390.png", "2-3 擺設後 844×390")],
        ],
        cell_w=844, cell_h=390, out_name="2-3_empty_and_pop_844x390.jpg",
    )
    grid_sheet(
        "2-3 機車族早餐店：空店與擺好東西（667×325 手機實測尺寸）",
        "檢查兩台機車、騎樓兩出口、豆漿杯立體招牌、機車燈箱、安全帽架與點餐黑板",
        [
            [("2-3_empty_667x325.png", "2-3 空店 667×325"), ("2-3_pop_667x325.png", "2-3 擺設後 667×325")],
        ],
        cell_w=667, cell_h=325, out_name="2-3_empty_and_pop_667x325.jpg",
    )


if __name__ == "__main__":
    main()
