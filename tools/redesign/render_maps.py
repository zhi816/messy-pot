#!/usr/bin/env python3
"""基礎地圖渲染（不是最終總覽圖）。

  python3 tools/redesign/render_maps.py docs/levels/drafts/redesign/*.json
  python3 tools/redesign/render_maps.py --out 資料夾 --tile 56 --dirty 檔案…

預設輸出 tools/redesign/reports/maps/<id>.png，每格至少 40px。配色在 palette.json。
"""
import argparse, json, pathlib, sys
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
PAL = json.loads((HERE / 'palette.json').read_text(encoding='utf-8'))
FONT_PATH = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'

LABEL = {
    'C': '砧板', 'S': '湯鍋', 'K': '爐', 'G': '煎台', 'O': '烤箱', 'F': '炸鍋', 'M': '紅茶', 'L': '飲料',
    'I': '冰', 'Y': '優格', 'W': '洗碗', 'D': '盤架', 'P': '出餐', 'T': '垃圾桶', 'B': '碗架', 'R': '冷藏',
    'U': '倉庫', 'V': '送菜梯', 'A': '組裝', 'N': '備餐', 'Z': '備餐', 'J': '攤位', '=': '傳遞', 'E': '門',
    'X': '樓梯', 'H': '候位', 'k': '機車',
}


def font(size):
    for p in (FONT_PATH, '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc'):
        if pathlib.Path(p).exists():
            return ImageFont.truetype(p, size)
    import glob
    hits = glob.glob('/usr/share/fonts/**/Noto*CJK*', recursive=True)
    if hits:
        return ImageFont.truetype(hits[0], size)
    return ImageFont.load_default()


def feast_index(lv):
    f = lv.get('feast') or lv.get('banquet')
    if not isinstance(f, dict):
        return None
    t = f.get('table')
    tables = lv.get('tables') or []
    if isinstance(t, int):
        return t
    for i, tb in enumerate(tables):
        if tb.get('seats') == 6:
            return i
    return None


def render(path, out_dir, tile, dirty=False):
    lv = json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
    grid = lv['grid']
    H, W = len(grid), len(grid[0])
    tile = max(40, int(tile))
    top = tile
    img = Image.new('RGB', (W * tile + 2, H * tile + top + 2), PAL['background'])
    dr = ImageDraw.Draw(img)
    f_title = font(max(16, tile // 2))
    f_small = font(max(11, tile // 4))
    f_seat = font(max(18, int(tile * 0.55)))
    dr.text((6, 4), f"{lv.get('id', '')} {lv.get('name', '')}", fill=PAL['label'], font=f_title)

    tables = lv.get('tables') or []
    owner = {}
    for i, tb in enumerate(tables):
        x0, y0 = tb['at']
        w, h = tb.get('size', [1, 1])
        for dy in range(h):
            for dx in range(w):
                owner[(x0 + dx, y0 + dy)] = i
    fi = feast_index(lv)

    def cell_box(x, y):
        return (x * tile + 1, y * tile + top + 1, (x + 1) * tile, (y + 1) * tile + top)

    for y, row in enumerate(grid):
        for x, c in enumerate(row):
            box = cell_box(x, y)
            if c == '#':
                fill = PAL['wall']
            elif c in PAL['floor']:
                fill = PAL['floor'][c]
            elif c == '=':
                fill = PAL['pass']
            elif c == 'E':
                fill = PAL['door']
            elif c.isdigit():
                fill = PAL['crate']
            elif c == 't':
                i = owner.get((x, y))
                seats = tables[i].get('seats') if i is not None else 2
                fill = PAL['feastCloth'] if i is not None and i == fi else PAL['tables'].get(str(seats), PAL['tables']['2'])
            elif c == 'h':
                fill = PAL['floor'][',']
            elif c == 'k':
                fill = PAL['curb']
            elif c == 'J':
                fill = PAL['stall']
            elif c in 'NZ':
                fill = PAL['prep']
            elif c == 'A':
                fill = PAL['assembly']
            elif c == 'V':
                fill = PAL['dumbwaiter']
            else:
                fill = PAL['station']
            dr.rectangle(box, fill=fill, outline=PAL['gridLine'])
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            if c == 'h':
                r = tile * 0.28
                dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=PAL['chair'])
            elif c == 'H':
                dr.text((cx, cy), '候位', fill=PAL['label'], font=f_small, anchor='mm')
            elif c in LABEL and c not in ('=',):
                dr.text((cx, cy - tile * 0.12), c, fill='#ffffff' if c in 'kJV' else PAL['stationText'], font=f_small, anchor='mm')
                dr.text((cx, cy + tile * 0.22), LABEL[c], fill='#ffffff' if c in 'kJV' else PAL['stationText'], font=f_small, anchor='mm')
            elif c == '=':
                dr.text((cx, cy), '=', fill='#ffffff', font=f_small, anchor='mm')
            elif c.isdigit():
                dr.text((cx, cy), c, fill='#ffffff', font=f_seat, anchor='mm')

    for i, tb in enumerate(tables):
        x0, y0 = tb['at']
        w, h = tb.get('size', [1, 1])
        cx = (x0 + w / 2) * tile + 1
        cy = (y0 + h / 2) * tile + top + 1
        dr.text((cx, cy), str(tb.get('seats', '')), fill=PAL['seatNumber'], font=f_seat, anchor='mm')
        if i == fi:
            dr.text((cx, cy + tile * 0.42), '辦桌', fill='#ffebee', font=f_small, anchor='mm')
        if dirty and tb.get('dirty'):
            dr.rectangle((x0 * tile + 3, y0 * tile + top + 3, (x0 + w) * tile - 2, (y0 + h) * tile + top - 2), outline=PAL['dirty'], width=4)

    curb = lv.get('curb')
    if isinstance(curb, dict) and isinstance(curb.get('arcade'), list) and len(curb['arcade']) == 4:
        ax, ay, aw, ah = curb['arcade']
        dr.rectangle((ax * tile + 2, ay * tile + top + 2, (ax + aw) * tile, (ay + ah) * tile + top), outline='#5c6bc0', width=3)
        dr.text(((ax + aw / 2) * tile + 1, ay * tile + top + tile * 0.25), '騎樓', fill='#3949ab', font=f_small, anchor='mm')

    bell = lv.get('bell')
    if isinstance(bell, dict):
        cd = bell.get('countdownSec', 40)
        for x, y in bell.get('stall') or []:
            box = cell_box(x, y)
            dr.text(((box[0] + box[2]) / 2, box[1] + tile * 0.12), f'{cd}秒', fill='#fff3e0', font=f_small, anchor='mm')
        if isinstance(bell.get('gate'), list) and len(bell['gate']) == 2:
            gx, gy = bell['gate']
            box = cell_box(gx, gy)
            dr.text(((box[0] + box[2]) / 2, box[1] + tile * 0.8), '校門', fill='#ffffff', font=f_small, anchor='mm')
        for idx, (qx, qy) in enumerate(bell.get('queue') or [], 1):
            box = cell_box(qx, qy)
            dr.rectangle((box[0] + 4, box[1] + 4, box[2] - 4, box[3] - 4), outline='#ef6c00', width=2)
            dr.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), str(idx), fill='#e65100', font=f_small, anchor='mm')

    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"{lv.get('id', pathlib.Path(path).stem)}.png"
    img.save(dest)
    return dest


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--out', default=str(HERE / 'reports' / 'maps'))
    ap.add_argument('--tile', type=int, default=PAL.get('tile', 48))
    ap.add_argument('--dirty', action='store_true', help='疊上髒桌外框（桌子 dirty=true 時）')
    a = ap.parse_args(argv)
    for f in a.files:
        dest = render(f, a.out, a.tile, a.dirty)
        try:
            print(dest.resolve().relative_to(HERE.parent.parent).as_posix())
        except ValueError:
            print(dest.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
