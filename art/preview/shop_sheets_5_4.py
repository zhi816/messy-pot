"""Labelled preview sheets for standalone single-screen shop 5-4 (燈籠夜席).
Works on both Linux (WenQuanYi Zen Hei) and macOS (STHeiti / Arial Unicode).

    python3 art/preview/shop_sheets_5_4.py jobs > jobs.json
    python3 art/preview/shop_sheets_5_4.py stillsDir docs/art/shops-v1 [ref56PhoneJpg]
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from two_ways import beside, tables, ways

KEY = '5-4'
NAME = '5-4 燈籠夜席'

if sys.argv[1] == 'jobs':
    jobs = [
        dict(name='5-4_phone', shop=KEY, snug=True, w=852, h=393, lite=True, bubbles=True, bg='#3a4556'),
        dict(name='5-4_small', shop=KEY, snug=True, w=667, h=375, lite=True, bubbles=True, bg='#3a4556'),
        dict(name='5-4_tablet', shop=KEY, snug=True, w=1024, h=768, lite=True, bubbles=True, bg='#3a4556'),
        dict(name='5-4_empty', shop=KEY, snug=True, w=852, h=393, lite=True, empty=True, bg='#3a4556'),
        dict(name='5-4_fine', shop=KEY, snug=True, w=852, h=393, lite=False, empty=True, bg='#3a4556'),
        dict(name='5-4_plan', shop=KEY, snug=True, w=900, h=700, lite=True, empty=True, bg='#3a4556', at=[0, 0, 0], el=90, az=0, d=40, fov=12.2, top=True),
    ]
    print(json.dumps(jobs))
    sys.exit()

from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1:3]
REF_56 = sys.argv[3] if len(sys.argv) > 3 else None
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')
DATA = json.load(open(os.path.join(ROOT, 'assets/glb/shops/5-4.json')))['shops']['5-4']
BG, INK, SOFT = (250, 246, 238), (74, 56, 44), (130, 112, 98)


def font(size):
    for p in (
        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
        '/System/Library/Fonts/STHeiti Medium.ttc',
        '/System/Library/Fonts/PingFang.ttc',
        '/Library/Fonts/Arial Unicode.ttf',
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


load = lambda n: Image.open(os.path.join(SRC, n + '.png')).convert('RGB')


def save(im, n):
    out_p = os.path.join(OUT, n + '.jpg')
    im.save(out_p, quality=88, optimize=True, subsampling=0)
    print(n, im.size, os.path.getsize(out_p) // 1024, 'KB')


def sheet(rows, title, w=1800, gap=24):
    out, y = [], 84
    for row in rows:
        r = [im.width / im.height for im, _ in row]
        h = int((w - gap * (len(row) + 1)) / sum(r))
        x = gap
        for (im, label), a in zip(row, r):
            out.append((im.resize((int(h * a), h), Image.LANCZOS), label, x, y))
            x += int(h * a) + gap
        y += h + 58
    S = Image.new('RGB', (w, y), BG)
    d = ImageDraw.Draw(S)
    d.text((gap, 22), title, INK, font(38))
    for im, label, x, yy in out:
        S.paste(im, (x, yy))
        d.text((x + 2, yy + im.height + 10), label, SOFT, font(25))
    return S


def tag(im, text):
    k = im.width / 852
    f = font(int(17 * k))
    im = im.convert('RGBA')
    o = Image.new('RGBA', im.size)
    d = ImageDraw.Draw(o)
    t = d.textlength(text, f)
    x, y = 10 * k, 9 * k
    d.rounded_rectangle([x, y, x + t + 20 * k, y + 28 * k], 14 * k, fill=(255, 250, 240, 235), outline=INK + (255,), width=int(1.6 * k))
    d.text((x + 10 * k, y + 4.6 * k), text, INK + (255,), f)
    return Image.alpha_composite(im, o).convert('RGB')


RED, BLUE, GREEN = (206, 74, 58), (54, 128, 196), (48, 146, 92)


def routes():
    im = load('5-4_plan')
    s = DATA
    rows = s['map']
    W, H = len(rows[0]), len(rows)
    k = im.width / 900
    px = lambda cx, cz, h=.02: tuple(k * (o + v * .75 * 350 / (.10687 * (40 - h))) for o, v in ((450, cx - W / 2), (350, cz - H / 2)))
    seats = lambda t: [(x + i, y + j) for x, y in t for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if rows[y + j][x + i] == 'h']
    first = beside(rows, [tuple(s['door']['cell'])])
    start = {n for c in first for n in beside(rows, [c])}
    fire = beside(rows, [(c, r) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch in 'OFG'])
    out, bad, n = [], [], 0
    for name, a in (('門口', start), ('爐子', fire)):
        res = [ways(rows, a, beside(rows, t + seats(t))) for t in tables(rows)]
        n += len(res)
        bad += [f'{name}→第{i + 1}桌' for i, p in enumerate(res) if len(p) < 2]
        far = max(res, key=lambda p: sum(map(len, p)))
        o = Image.new('RGBA', im.size)
        d = ImageDraw.Draw(o)
        for p, col, off in zip(far, (RED, BLUE), (-.09, .09)):
            q = [px(x + .5 + off, y + .5 + off) for x, y in p]
            d.line(q, col + (235,), int(5 * k), joint='curve')
            for (x, y), R in ((q[0], 8), (q[-1], 8)):
                d.ellipse([x - R * k, y - R * k, x + R * k, y + R * k], fill=col + (255,))

        def lbl(c, r, col, t):
            x, y = px(c + .5, r + .5, .52)
            f = font(int(15 * k))
            w = d.textlength(t, f) / 2
            d.rounded_rectangle([x - w - 6 * k, y - 12 * k, x + w + 6 * k, y + 12 * k], 8 * k, fill=col + (255,))
            d.text((x - w, y - 9 * k), t, (255, 255, 255, 255), f)

        P = s['places']
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch == '=' and [c, r] != P['washed']:
                    lbl(c, r, (120, 104, 92), '空')
        lbl(*P['wash'], (150, 92, 60), '水槽')
        lbl(*P['washed'], (196, 150, 40), '洗好的')
        for c in P['plates']:
            lbl(*c, GREEN, '乾淨盤')
        out.append((Image.alpha_composite(im.convert('RGBA'), o).convert('RGB').crop([int(v * k) for v in (12, 50, 888, 650)]), f'從{name}走到最遠那張桌子：紅線、藍線兩條路，中間不共用任何一格'))
    return out, n, bad


phone_im = tag(load('5-4_phone'), NAME)
empty_im = tag(load('5-4_empty'), NAME)
save(phone_im, '5-4_phone')
save(empty_im, '5-4_empty')

F_tris = sum(DATA['tris'].values())
L_tris = sum(DATA['light'].values())
save(
    sheet([[(load('5-4_fine'), f'精細版 {F_tris:,} 面')], [(load('5-4_empty'), f'遊戲用簡化版 {L_tris:,} 面')]], f'{NAME}：精細版和簡化版（面數只算店面外殼）', 1500),
    '5-4_fine_light',
)
save(
    sheet([[(tag(load('5-4_small'), f'{NAME}｜667×375'), '小手機 667×375（有人＋泡泡）')], [(tag(load('5-4_tablet'), f'{NAME}｜1024×768'), '平板 4:3（1024×768）')]], f'{NAME}：小手機和平板', 1600),
    '5-4_screens',
)

pics, n_rt, bad_rt = routes()
print('5-4 routes', n_rt, bad_rt or 'all have two ways')
save(
    sheet([pics], f'{NAME}：門口和爐子到每張桌子都有兩條不重疊的路（查了 {n_rt} 組）' if not bad_rt else f'{NAME}：只有一條路：{bad_rt}', 2000),
    '5-4_routes',
)

ref_51 = os.path.join(OUT, '5-1_phone.jpg')
if os.path.exists(ref_51):
    im51 = Image.open(ref_51).convert('RGB')
    save(
        sheet([[(im51, '參考店：5-1 港邊第一盤（852×393）'), (phone_im, f'本關：{NAME}（852×393，簡化版）')]], f'{NAME} vs 5-1 港邊第一盤（同尺寸同角度並排）', 2200),
        '5-4_vs_5-1',
    )

if REF_56 and os.path.exists(REF_56):
    im56 = Image.open(REF_56).convert('RGB')
    w56, _ = im56.size
    cabin56 = im56.crop((24, 84, w56 - 24, 84 + int((w56 - 48) * 393 / 852)))
    save(
        sheet([[(cabin56, '參考水準：5-6 渡輪大餐 W60（船艙客席，852×393）'), (phone_im, f'本關：{NAME}（852×393，簡化版）')]], f'{NAME} vs 5-6 渡輪大餐 W60（同尺寸同角度並排）', 2200),
        '5-4_vs_5-6',
    )
