"""Compose labeled high-res review sheets for pilot redesign revision (1-5, 2-3, 4 shared fixes).

Outputs to docs/art/redesign-shops/pilot/:
  - shared_4_fixes.jpg
  - 1-5_compare_live_vs_new.jpg
  - 2-3_compare_live_vs_new.jpg
  - 1-5_empty_and_pop_844x390.jpg
  - 1-5_empty_and_pop_667x325.jpg
  - 2-3_empty_and_pop_844x390.jpg
  - 2-3_empty_and_pop_667x325.jpg
"""
from __future__ import annotations

import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ROUND = sys.argv[1] if len(sys.argv) > 1 else "pilot1"
RAW = Path("/tmp/pilot-renders") / ROUND
OUT = ROOT / "docs" / "art" / "redesign-shops" / "pilot"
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


F_TITLE = load_font(26)
F_SUB = load_font(18)
F_CAP = load_font(14)


def grid_sheet(title: str, subtitle: str, rows: list[list[tuple[str, str]]], cell_w: int, cell_h: int, out_name: str, bg=(244, 238, 226)):
    pad = 18
    header_h = 74
    cap_h = 28
    ncols = max(len(r) for r in rows)
    nrows = len(rows)
    W = pad + ncols * (cell_w + pad)
    H = header_h + pad + nrows * (cell_h + cap_h + pad)
    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 14), title, fill=(58, 42, 34), font=F_TITLE)
    draw.text((pad, 48), subtitle, fill=(108, 86, 70), font=F_SUB)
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
                draw.rectangle((x, y, x + cell_w, y + cell_h), fill=(210, 180, 175))
                draw.text((x + 12, y + 12), f"MISSING: {fname}", fill=(120, 30, 30), font=F_CAP)
            draw.rectangle((x, y, x + cell_w, y + cell_h), outline=(188, 172, 150), width=2)
            draw.text((x + 4, y + cell_h + 6), label, fill=(65, 48, 38), font=F_CAP)
    dest = OUT / out_name
    canvas.save(dest, "JPEG", quality=92, optimize=True)
    print(f"Saved {dest.relative_to(ROOT)} ({canvas.size[0]}x{canvas.size[1]}, {dest.stat().st_size/1024:.0f} KB)")


def main():
    # 1) 4 fixed shared objects closeup sheet
    grid_sheet(
        "共用物件四項修正特寫",
        "台灣飯糰（去海苔白飯切面露肉鬆＋紙袋）、橫切蛋餅（黃蛋＋蔥花）、碗架（深碗）、湯碗（貼面花紋）",
        [
            [("fix_rice_ball_34.png", "飯糰 3/4 視角（白飯＋切面肉鬆＋紙袋）"), ("fix_rice_ball_top.png", "飯糰 遊戲俯視")],
            [("fix_egg_crepe_34.png", "蛋餅 3/4 視角（蛋皮捲切段＋黃蛋蔥花）"), ("fix_egg_crepe_top.png", "蛋餅 遊戲俯視")],
            [("fix_bowl_rack_34.png", "碗架 3/4 視角（疊碗＋斜立深碗）"), ("fix_bowl_rack_top.png", "碗架 遊戲俯視")],
            [("fix_soup_bowl_34.png", "乾淨湯碗 3/4（貼面釉彩線條）"), ("fix_wonton_soup_top.png", "餛飩湯 俯視（0.80x 湯碗）")],
            [("fix_soup_bowl_dirty_34.png", "髒碗 3/4（無外凸方塊）"), ("fix_bowl_stack4_34.png", "碗疊×4 3/4")],
        ],
        cell_w=560, cell_h=420, out_name="shared_4_fixes.jpg",
    )

    # 2) Side-by-side comparisons: Live shipped vs Redesign (844x390)
    grid_sheet(
        "1-5 樓中樓：已上線 vs 新版並排比較（844×390 空店）",
        "左：已上線 assets/glb/shops/1-5-lite.glb｜右：本次重做新版（16×15 雙層同棟、真實高低樓梯＋扶手）",
        [
            [("live_1-5_a_844x390.png", "已上線 1-5 樓上廚房（舊 12×15）"), ("1-5_1F_empty_844x390.png", "新版 1-5 一樓廚房與客席（空店，16×15）")],
            [("live_1-5_b_844x390.png", "已上線 1-5 樓下客席（舊 12×15）"), ("1-5_2F_empty_844x390.png", "新版 1-5 二樓客席（空店，16×15）")],
        ],
        cell_w=844, cell_h=390, out_name="1-5_compare_live_vs_new.jpg",
    )

    grid_sheet(
        "2-3 路邊機車：已上線 2-1 vs 新版 2-3 並排比較（844×390）",
        "左：已上線 assets/glb/shops/2-1-lite.glb｜右：本次重做新版 2-3（空店／擺設後，含騎樓與路邊機車格）",
        [
            [("live_2-1_844x390.png", "已上線 2-1（參考質感基準）"), ("2-3_empty_844x390.png", "新版 2-3 騎樓早餐店（空店，16×8）")],
            [("live_2-1_667x325.png", "已上線 2-1（667×325 參考）"), ("2-3_pop_844x390.png", "新版 2-3 騎樓早餐店（擺好設備桌椅人物）")],
        ],
        cell_w=844, cell_h=390, out_name="2-3_compare_live_vs_new.jpg",
    )

    # 3) Empty + populated exact mobile frames
    grid_sheet(
        "1-5 樓中樓：空店與擺設後（844×390）",
        "櫃檯隨店面連成一體且檯面平整；鍋子、水槽、碗架、冷藏櫃、飲料機、貨架、桌椅、人物皆為獨立物件擺上",
        [
            [("1-5_1F_empty_844x390.png", "1-5 1F 空店 844×390"), ("1-5_1F_pop_844x390.png", "1-5 1F 擺好設備桌椅人物 844×390")],
            [("1-5_2F_empty_844x390.png", "1-5 2F 空店 844×390"), ("1-5_2F_pop_844x390.png", "1-5 2F 擺好設備桌椅人物 844×390")],
        ],
        cell_w=844, cell_h=390, out_name="1-5_empty_and_pop_844x390.jpg",
    )
    grid_sheet(
        "1-5 樓中樓：空店與擺設後（667×325 手機實測尺寸）",
        "確認最小橫向螢幕下牆面細節、樓梯、菜梯、通道與桌椅皆清晰不遮擋",
        [
            [("1-5_1F_empty_667x325.png", "1-5 1F 空店 667×325"), ("1-5_1F_pop_667x325.png", "1-5 1F 擺設後 667×325")],
            [("1-5_2F_empty_667x325.png", "1-5 2F 空店 667×325"), ("1-5_2F_pop_667x325.png", "1-5 2F 擺設後 667×325")],
        ],
        cell_w=667, cell_h=325, out_name="1-5_empty_and_pop_667x325.jpg",
    )
    grid_sheet(
        "2-3 路邊機車：空店與擺設後（844×390）",
        "左側騎樓有柱子、屋簷與兩個明顯出口，上下端開放（柱子＋木桶花台），兩台機車停在馬路格",
        [
            [("2-3_empty_844x390.png", "2-3 空店 844×390"), ("2-3_pop_844x390.png", "2-3 擺好設備桌椅機車人物 844×390")],
        ],
        cell_w=844, cell_h=390, out_name="2-3_empty_and_pop_844x390.jpg",
    )
    grid_sheet(
        "2-3 路邊機車：空店與擺設後（667×325 手機實測尺寸）",
        "確認最小橫向螢幕下騎樓、兩出口、機車格、鄰街書店與店內動線皆清晰",
        [
            [("2-3_empty_667x325.png", "2-3 空店 667×325"), ("2-3_pop_667x325.png", "2-3 擺設後 667×325")],
        ],
        cell_w=667, cell_h=325, out_name="2-3_empty_and_pop_667x325.jpg",
    )


if __name__ == "__main__":
    main()
