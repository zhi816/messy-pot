#!/usr/bin/env python3
"""由 run_all 呼叫：畫辦桌入座／三道都上齊，以及 1-5、1-6 四人時間分配。"""
import pathlib
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',
]


def _font(size):
    for p in FONT_CANDIDATES:
        if pathlib.Path(p).exists():
            try:
                return ImageFont.truetype(p, size, index=0)
            except OSError:
                continue
    return ImageFont.load_default()


def _series(sim):
    out = []
    default = [(x['players'], x['feastSeatedRate'], x['feastAllThreeRate'])
               for x in sim['rows'] if x['strategy'] == 'smallest']
    out.append(('預設', '#4C78A8', sorted(default)))
    by = {}
    for d in sim.get('feastReserveDiagnostic') or []:
        by.setdefault(d['leadSec'], []).append((d['players'], d['feastSeatedRate'], d['feastAllThreeRate']))
    colors = {40: '#F58518', 60: '#54A24B'}
    for lead in sorted(by):
        label = '從頭保留 6 人桌' if lead >= 80 else f'提前 {int(lead)} 秒保留'
        out.append((label, colors.get(int(lead), '#E45756'), sorted(by[lead])))
    return out


def _panel(dr, box, title, series, idx, font, small):
    x0, y0, x1, y1 = box
    dr.text((x0, y0 - 34), title, fill='black', font=font)
    dr.rectangle([x0, y0, x1, y1], outline='#bbbbbb')
    for pct in (0, 25, 50, 75, 100):
        y = y1 - (y1 - y0) * pct / 100
        dr.line([x0, y, x1, y], fill='#eeeeee')
        dr.text((x0 - 42, y - 10), f'{pct}%', fill='#444444', font=small)
    groups = [1, 2, 3, 4]
    gw = (x1 - x0) / len(groups)
    nser = max(1, len(series))
    bw = gw / (nser + 1.2)
    for gi, n in enumerate(groups):
        gx = x0 + gi * gw
        dr.text((gx + gw / 2 - 18, y1 + 6), f'{n} 人', fill='black', font=small)
        for si, (lab, col, rows) in enumerate(series):
            hit = next((r for r in rows if r[0] == n), None)
            if not hit:
                continue
            val = float(hit[idx])
            bx = gx + 0.4 * bw + si * bw
            h = (y1 - y0) * val
            dr.rectangle([bx, y1 - h, bx + bw * 0.82, y1], fill=col)
            if val >= 0.92:
                dr.text((bx + 2, y1 - h + 4), f'{val:.0%}', fill='white', font=small)
            else:
                dr.text((bx, y1 - h - 20), f'{val:.0%}', fill='black', font=small)


def draw(sims, path):
    feast = next((s for s in sims if s.get('hasFeast')), None)
    font = _font(24)
    small = _font(16)
    title = _font(30)
    W, H = 1500, 1080
    img = Image.new('RGB', (W, H), 'white')
    dr = ImageDraw.Draw(img)
    dr.text((36, 18), '辦桌診斷與四人時間分配', fill='black', font=title)
    dr.text((36, 62), '上：1-6 辦桌，效率 0.7，預設與保留 6 人桌的診斷。下：1-5、1-6 四人時間分配。', fill='#333333', font=small)
    series = _series(feast) if feast else []
    _panel(dr, (80, 150, 720, 520), '辦桌客入座率', series, 1, font, small)
    _panel(dr, (840, 150, 1460, 520), '三道都上齊的比例', series, 2, font, small)
    ly = 560
    for i, (lab, col, _) in enumerate(series):
        dr.rectangle([80 + i * 280, ly, 80 + i * 280 + 20, ly + 20], fill=col)
        dr.text((108 + i * 280, ly - 2), lab, fill='black', font=small)

    keys = [('walk', '走路', '#4C78A8'), ('work', '做事', '#54A24B'), ('waitStove', '等爐', '#F58518'),
            ('hesitate', '猶豫', '#B279A2'), ('idle', '空閒', '#E45756')]
    dr.text((80, 620), '四人時間分配（效率 0.7）', fill='black', font=font)
    row_i = 0
    for sim in sims:
        if sim.get('id') not in ('1-5', '1-6'):
            continue
        for x in sim['rows']:
            if x['strategy'] != 'smallest' or x['players'] != 4:
                continue
            tp = x.get('timePct') or {}
            y = 680 + row_i * 110
            dr.text((80, y), f"{sim['id']}　空閒 {tp.get('idle', 0)}%", fill='black', font=font)
            left = 360
            total_w = 1000
            for key, name, col in keys:
                w = total_w * float(tp.get(key, 0)) / 100.0
                dr.rectangle([left, y, left + w, y + 40], fill=col, outline='white')
                if w > 40:
                    dr.text((left + 6, y + 8), f"{name} {tp.get(key, 0):.1f}%", fill='white', font=small)
                left += w
            row_i += 1
    lx, ly = 80, 680 + row_i * 110 + 8
    for i, (_, name, col) in enumerate(keys):
        dr.rectangle([lx + i * 140, ly, lx + i * 140 + 18, ly + 18], fill=col)
        dr.text((lx + i * 140 + 24, ly - 2), name, fill='black', font=small)
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path
