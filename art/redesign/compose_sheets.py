"""Compose labeled overview sheets, 12-shop color & grayscale comparison sheets, and 667x325 JPGs.

Run:
  uv run --offline --with pillow python3 art/redesign/compose_sheets.py [roundLabel]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROUND = sys.argv[1] if len(sys.argv) > 1 else "r1"
RAW = Path("/tmp/redesign-renders") / ROUND
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "art" / "redesign-shops"
OUT_SHOPS = OUT / "shops"
OUT_QA = OUT / "qa"
OUT_SHOPS.mkdir(parents=True, exist_ok=True)
OUT_QA.mkdir(parents=True, exist_ok=True)

SHOP_NAMES = {
    "1-1": "1-1 第一碗湯",
    "1-2": "1-2 麵攤開張",
    "1-3": "1-3 坐滿了",
    "1-4": "1-4 後巷廚房 (左廚/右廳)",
    "1-5": "1-5 樓中樓 (1F/2F)",
    "1-6": "1-6 巷口黃金夜 (1F/2F)",
    "2-1": "2-1 鐵門拉開",
    "2-2": "2-2 早八的隊伍",
    "2-3": "2-3 路邊機車",
    "2-4": "2-4 前後場",
    "2-5": "2-5 校門口 (店/校門)",
    "2-6": "2-6 週末早午餐 (1F/2F)",
}


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    ]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


FONT_TITLE = load_font(30)
FONT_LABEL = load_font(18)
FONT_SMALL = load_font(12)


def grid_sheet(
    title: str,
    entries: list[tuple[str, Image.Image]],
    cols: int,
    cell_w: int,
    cell_h: int,
    save_path: Path,
    *,
    bg=(243, 234, 217),
    grayscale: bool = False,
) -> None:
    pad = 16
    hdr = 60
    lbl_h = 30
    rows = (len(entries) + cols - 1) // cols
    W = pad + cols * (cell_w + pad)
    H = hdr + pad + rows * (cell_h + lbl_h + pad)
    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, W, hdr], fill=(64, 48, 38) if not grayscale else (72, 72, 72))
    draw.text((pad, 14), title, font=FONT_TITLE, fill=(252, 246, 232))

    for i, (label, im) in enumerate(entries):
        r, c = divmod(i, cols)
        x = pad + c * (cell_w + pad)
        y = hdr + pad + r * (cell_h + lbl_h + pad)
        tile = im.convert("RGB")
        if grayscale:
            tile = ImageOps.grayscale(tile).convert("RGB")
        tile = ImageOps.contain(tile, (cell_w, cell_h))
        card = Image.new("RGB", (cell_w, cell_h), (255, 252, 246) if not grayscale else (240, 240, 240))
        ox = (cell_w - tile.width) // 2
        oy = (cell_h - tile.height) // 2
        card.paste(tile, (ox, oy))
        canvas.paste(card, (x, y))
        draw.rectangle([x, y, x + cell_w, y + cell_h], outline=(165, 145, 120) if not grayscale else (130, 130, 130), width=1)
        draw.rectangle([x, y + cell_h, x + cell_w, y + cell_h + lbl_h], fill=(82, 62, 48) if not grayscale else (86, 86, 86))
        draw.text((x + 8, y + cell_h + 6), label, font=FONT_SMALL, fill=(252, 246, 232))
    canvas.save(save_path, quality=90)
    print(f"wrote {save_path} ({W}x{H})")


def compose_shop_card(id_str: str) -> Image.Image:
    p_full = RAW / "shops" / f"{id_str}_667x325.png"
    if p_full.exists():
        return Image.open(p_full)
    p0 = Image.open(RAW / "shops" / f"{id_str}_z0_667x325.png")
    p1 = Image.open(RAW / "shops" / f"{id_str}_z1_667x325.png")
    # Pair side-by-side cleanly for comparison thumbnail
    out = Image.new("RGB", (667 * 2 + 8, 325), (48, 38, 32))
    out.paste(p0, (0, 0))
    out.paste(p1, (667 + 8, 0))
    return out


def save_labeled_667(src: Path, dst: Path, badge: str) -> None:
    im = Image.open(src).convert("RGB")
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle([8, 8, 8 + max(130, len(badge) * 14 + 20), 34], radius=6, fill=(42, 32, 26))
    draw.text((16, 12), badge, font=FONT_SMALL, fill=(252, 246, 232))
    im.save(dst, quality=90)


def main() -> None:
    # 1) Save every 667x325 mobile view JPG with level ID badge
    for p in sorted((RAW / "shops").glob("*.png")):
        parts = p.stem.replace("_667x325", "").split("_")
        lvl = parts[0]
        zone = f" {parts[1].upper()}" if len(parts) > 1 else ""
        save_labeled_667(p, OUT_SHOPS / f"{p.stem}.jpg", f"{lvl}{zone}")
    print("saved individual 667x325 shop JPGs")

    # 2) 12-shop COLOR and GRAYSCALE comparison sheets (6x2 -> clean readable!)
    entries_12 = [(SHOP_NAMES[i], compose_shop_card(i)) for i in ["1-1","1-2","1-3","1-4","1-5","1-6","2-1","2-2","2-3","2-4","2-5","2-6"]]
    grid_sheet("一鍋亂 重設計 12 間店面 — 彩色總覽 (高細節版)", entries_12, cols=3, cell_w=540, cell_h=240, save_path=OUT / "shops_12_color.jpg", grayscale=False)
    grid_sheet("一鍋亂 重設計 12 間店面 — 灰階辨識總覽 (檢核外形與明暗)", entries_12, cols=3, cell_w=540, cell_h=240, save_path=OUT / "shops_12_grayscale.jpg", grayscale=True)

    # 3) Shared tables + wares sheet
    tw_items = []
    for k in ["table_solo","chair_solo","table_round_2","chair_2","table_long_4","chair_4","table_long_6","chair_6","table_feast_6","chair_feast"]:
        tw_items.append((k, Image.open(RAW / "shared" / f"tables__{k}.png")))
    wares_json = json.loads((ROOT / "assets/glb/redesign/wares.json").read_text())
    p_ref = wares_json["plateRefDiameter"]
    for k in ["ware_plate_ref","ware_soup_bowl_075","ware_soup_bowl","ware_soup_bowl_085","ware_soup_bowl_stack_2","ware_soup_bowl_stack_4","ware_soup_bowl_dirty","ware_soup_bowl_dirty_stack_3","ware_feast_platter","ware_feast_bowl","ware_tray_large","ware_paper_bag_open","ware_takeout_box_open","ware_cup_empty"]:
        ratio = wares_json["items"][k]["size"][0] / p_ref
        tw_items.append((f"{k} ({ratio:.2f}x)", Image.open(RAW / "shared" / f"wares__{k}.png")))
    grid_sheet("共用物件 — 桌椅與容器 (碗 0.75~0.85x、托盤/紙袋 ≥0.9x)", tw_items, cols=6, cell_w=250, cell_h=195, save_path=OUT / "shared_tables_wares.jpg")

    # 4) Shared equipment sheet
    eq_names = sorted(p.stem.split("__", 1)[1] for p in (RAW / "shared").glob("equip__*.png"))
    eq_items = [(n, Image.open(RAW / "shared" / f"equip__{n}.png")) for n in eq_names]
    grid_sheet("共用物件 — 設備 (候位/冷藏/倉庫/碗架/樓梯/菜梯/飯糰/備餐/攤位/飲料機/機車)", eq_items, cols=5, cell_w=280, cell_h=220, save_path=OUT / "shared_equipment.jpg")

    # 5) Shared foods sheets (Alley vs Breakfast)
    all_foods = sorted(p.stem.split("__", 1)[1] for p in (RAW / "shared").glob("foods__*.png"))
    alley_keys = [k for k in all_foods if any(t in k for t in ["winter_melon","wonton","scallion","cucumber","noodle","rice_raw","braised_pork","century_egg","beef"])]
    bk_keys = [k for k in all_foods if k not in alley_keys]
    grid_sheet("共用物件 — 巷口小館 §2.1 食物與食材 (細緻版)", [(n, Image.open(RAW / "shared" / f"foods__{n}.png")) for n in alley_keys], cols=5, cell_w=265, cell_h=210, save_path=OUT / "shared_foods_alley.jpg")
    grid_sheet("共用物件 — 早安早餐店 §2.1 食物與食材 (細緻版)", [(n, Image.open(RAW / "shared" / f"foods__{n}.png")) for n in bk_keys], cols=5, cell_w=265, cell_h=210, save_path=OUT / "shared_foods_breakfast.jpg")

    # 6) QA zoomed collage for this round
    qa_names = ["qa_bowl_vs_plate","qa_tray_bag_box","qa_tables_lineup","qa_2_3_arcade","qa_2_5_gate","qa_1_6_stairs_night","qa_cooler_drinks","qa_1_5_stairs_pair"]
    qa_items = [(n, Image.open(RAW / "qa" / f"{n}.png")) for n in qa_names if (RAW / "qa" / f"{n}.png").exists()]
    grid_sheet(f"放大自我檢查 — {ROUND.upper()} (破面 / 穿模 / 浮空 / 比例 / 動線)", qa_items, cols=2, cell_w=760, cell_h=450, save_path=OUT_QA / f"qa_{ROUND}.jpg")


if __name__ == "__main__":
    main()
