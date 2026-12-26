"""Labelled preview sheets for standalone single-screen shop 4-4 (外帶專賣).
Works on both Linux (WenQuanYi Zen Hei) and macOS (STHeiti / Arial Unicode).

    python3 art/preview/shop_sheets_4_4.py jobs > jobs.json
    python3 art/preview/shop_sheets_4_4.py stillsDir docs/art/shops-v1 [ref56PhoneJpg]
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from two_ways import FOOT, ways

KEY = '4-4'
NAME = '4-4 外帶專賣'

if sys.argv[1] == 'jobs':
    jobs = [
        dict(name='4-4_phone', shop=KEY, zone=1, snug=True, w=852, h=393, lite=True, bubbles=True),
        dict(name='4-4_small', shop=KEY, zone=1, snug=True, w=667, h=375, lite=True, bubbles=True),
        dict(name='4-4_tablet', shop=KEY, zone=1, snug=True, w=1024, h=768, lite=True, bubbles=True),
        dict(name='4-4_empty', shop=KEY, zone=1, snug=True, w=852, h=393, lite=True, empty=True),
        dict(name='4-4_fine', shop=KEY, zone=1, snug=True, w=852, h=393, lite=False, empty=True),
        dict(name='4-4_plan', shop=KEY, zone=1, snug=True, w=900, h=700, lite=True, empty=True, at=[0, 0, 0], el=90, az=0, d=40, fov=12.2, top=True),
    ]
    print(json.dumps(jobs))
    sys.exit()

from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1:3]
REF_56 = sys.argv[3] if len(sys.argv) > 3 else None
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')
DATA = json.load(open(os.path.join(ROOT, 'assets/glb/shops/4-4.json')))['shops']['4-4']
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


def routes():
    """two disjoint paths from brick ovens (O) to pickup windows (P), cola (L), and ice cream (I)"""
    rows = DATA['map']
    H, W = len(rows), len(rows[0])
    im = load('4-4_plan')
    k = im.width / 900
    px = lambda cx, cz, h=.02: tuple(k * (o + v * .75 * 350 / (.10687 * (40 - h))) for o, v in ((450, cx - W / 2), (350, cz - H / 2)))
    beside = lambda cells: {(c + i, r + j) for c, r in cells for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= r + j < H and 0 <= c + i < W and rows[r + j][c + i] in FOOT}
    cells = lambda s: [(c, r) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch in s]
    ovens = beside(cells('O'))
    targets = [
        ('烤箱→出餐口 P', ovens, beside(cells('P'))),
        ('備料區→出餐口 P', beside(cells('1234')), beside(cells('P'))),
        ('烤箱→冰淇淋區 I（最後一格除外）', ovens, {n for c in beside(cells('I')) for n in beside([c])}),
        ('烤箱→飲料機區 L（最後一格除外）', ovens, {n for c in beside(cells('L')) for n in beside([c])}),
    ]
    res = [(n, ways(rows, a, b)) for n, a, b in targets]
    bad = [n for n, p in res if len(p) < 2]
    o = Image.new('RGBA', im.size)
    d = ImageDraw.Draw(o)
    for p, col, off in zip(res[0][1], ((206, 74, 58), (54, 128, 196)), (-.09, .09)):
        q = [px(x + .5 + off, y + .5 + off) for x, y in p]
        d.line(q, col + (235,), int(5 * k), joint='curve')
        for (x, y), R in ((q[0], 8), (q[-1], 8)):
            d.ellipse([x - R * k, y - R * k, x + R * k, y + R * k], fill=col + (255,))

    def lbl(c, r, col, t):
        x, y = px(c + .5, r + .5, .52)
        f = font(int(14 * k))
        w = d.textlength(t, f) / 2
        d.rounded_rectangle([x - w - 5 * k, y - 11 * k, x + w + 5 * k, y + 11 * k], 7 * k, fill=col + (255,))
        d.text((x - w, y - 8 * k), t, (255, 255, 255, 255), f)

    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == '=':
                lbl(c, r, (120, 104, 92), '空')
            elif ch == 'D':
                lbl(c, r, (48, 146, 92), '盒架')
            elif ch == 'P':
                lbl(c, r, (191, 73, 60), '出餐')
            elif ch == 'L':
                lbl(c, r, (217, 41, 32), '可樂')
            elif ch == 'I':
                lbl(c, r, (186, 118, 126), '冰櫃')
            elif ch == 'T':
                lbl(c, r, (86, 74, 66), '垃圾')
    out_im = Image.alpha_composite(im.convert('RGBA'), o).convert('RGB').crop([int(v * k) for v in (12, 62, 888, 638)])
    return out_im, len(res), bad


phone_im = tag(load('4-4_phone'), NAME)
empty_im = tag(load('4-4_empty'), NAME)
save(phone_im, '4-4_phone')
save(empty_im, '4-4_empty')

F_tris = sum(DATA['tris'].values())
L_tris = sum(DATA['light'].values())
save(
    sheet(
        [[(load('4-4_fine'), f'精細版 {F_tris:,} 面')], [(load('4-4_empty'), f'遊戲用簡化版 {L_tris:,} 面')]],
        f'{NAME}：精細版和簡化版（面數只算店面外殼）',
        1500,
    ),
    '4-4_fine_light',
)
save(
    sheet(
        [[(tag(load('4-4_small'), f'{NAME}｜667×375'), '小手機 667×375（有人＋泡泡）')], [(tag(load('4-4_tablet'), f'{NAME}｜1024×768'), '平板 4:3（1024×768）')]],
        f'{NAME}：小手機和平板',
        1600,
    ),
    '4-4_screens',
)

rt_im, n_rt, bad_rt = routes()
print('4-4 routes', n_rt, bad_rt or 'all have two ways')
save(
    sheet(
        [[(rt_im, '紅線、藍線＝從烤箱到出餐口的兩條路，中間不共用任何一格；外帶專賣不用洗盤，D 為披薩盒架')]],
        f'{NAME}：主要工作站之間都有兩條不重疊的路（查了 {n_rt} 組）' if not bad_rt else f'{NAME}：只有一條路：{bad_rt}',
        1400,
    ),
    '4-4_routes',
)

# Side-by-side comparisons: 4-2 (standard shop) and 5-6 (W60 benchmark)
ref_42 = os.path.join(OUT, '4-2_phone.jpg')
if os.path.exists(ref_42):
    im42 = Image.open(ref_42).convert('RGB')
    save(
        sheet(
            [[(im42, '標準店：4-2 街角兩排座（852×393）'), (phone_im, f'本關：{NAME}（852×393，簡化版）')]],
            f'{NAME} vs 標準店 4-2 街角兩排座（同尺寸同角度並排）',
            2200,
        ),
        '4-4_vs_4-2',
    )

if REF_56 and os.path.exists(REF_56):
    im56 = Image.open(REF_56).convert('RGB')
    # 5-6_phone.jpg is two stacked zones; crop top cabin zone (or use full width scaled cleanly) — let's compare both stacked vs 4-4!
    w56, h56 = im56.size
    # Top panel of 5-6_phone.jpg is roughly y=84..y=84+760; take clean crop of cabin panel for 1:1 aspect match
    cabin56 = im56.crop((24, 84, w56 - 24, 84 + int((w56 - 48) * 393 / 852)))
    save(
        sheet(
            [[(cabin56, '參考水準：5-6 渡輪大餐 W60（船艙客席，852×393）'), (phone_im, f'本關：{NAME}（852×393，簡化版）')]],
            f'{NAME} vs 5-6 渡輪大餐 W60（同尺寸同角度並排）',
            2200,
        ),
        '4-4_vs_5-6',
    )
