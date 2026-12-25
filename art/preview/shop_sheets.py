"""Puts the stills of the five shops with one screen on labelled sheets. python3 -I art/preview/shop_sheets.py stillsDir docs/art/shops-v1 oldDir [referenceDir]
stillsDir: output of shop_shots.mjs with the jobs of `python3 -I art/preview/shop_sheets.py jobs > jobs.json` (DPR 2). oldDir: the pictures <level>_phone.jpg of the
version before (git show cdc57ce:docs/art/shops-v1/4-1_phone.jpg). referenceDir: the screenshots of grok/benchmark-ready-set-cook, only for the comparison. ONLY=5-2 in the environment: just that shop and the sheets with all of them."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from two_ways import beside, tables, ways
NAMES = {'4-1': '4-1 開幕第一爐', '4-2': '4-2 街角兩排座', '4-3': '4-3 靠海的窗邊', '5-1': '5-1 港邊第一盤', '5-2': '5-2 草地俱樂部'}
if sys.argv[1] == 'jobs':
    print(json.dumps([dict(name=f'{k}_{n}', shop=k, w=w, h=h, **e) for k in NAMES for n, w, h, e in (('phone', 852, 393, dict(lite=True, bubbles=True)), ('small', 667, 375, dict(lite=True, bubbles=True)), ('tablet', 1024, 768, dict(lite=True, bubbles=True)),
        ('empty', 852, 393, dict(lite=True, empty=True)), ('fine', 852, 393, dict(empty=True)), ('plan', 900, 700, dict(lite=True, empty=True, at=[0, 0, 0], el=90, az=0, d=40, fov=12.2, top=True)))])); sys.exit()
from PIL import Image, ImageDraw, ImageFilter, ImageFont
SRC, OUT, OLD = sys.argv[1:4]; REF = sys.argv[4] if len(sys.argv) > 4 else None
DATA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/glb/shops/shops.json')))['shops']
WAS = {'4-1': '11×9（客人是小廚師替身）', '4-2': '13×8（客人是小廚師替身）', '4-3': '13×8（客人是小廚師替身）', '5-1': '10×8（客人是小廚師替身）', '5-2': '13×8，空檯面 4 格'}      # the map before
NOW = {'5-2': '，空檯面 7 格：廚房中間多一座中島，右前角多一格'}
ONLY = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else list(NAMES)
BG, INK, SOFT = (250, 246, 238), (74, 56, 44), (130, 112, 98)
font = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', s)
load = lambda n: Image.open(os.path.join(SRC, n + '.png')).convert('RGB')
def save(im, n): im.save(os.path.join(OUT, n + '.jpg'), quality=88, optimize=True, subsampling=0); print(n, im.size, os.path.getsize(os.path.join(OUT, n + '.jpg')) // 1024, 'KB')

def sheet(rows, title, w=1800, gap=24):
    """rows = [[(image, label), ...], ...]: each row is scaled to the same width."""
    out, y = [], 84
    for row in rows:
        r = [im.width / im.height for im, _ in row]; h = int((w - gap * (len(row) + 1)) / sum(r)); x = gap
        for (im, label), a in zip(row, r):
            out.append((im.resize((int(h * a), h), Image.LANCZOS), label, x, y)); x += int(h * a) + gap
        y += h + 58
    S = Image.new('RGB', (w, y), BG); d = ImageDraw.Draw(S); d.text((gap, 22), title, INK, font(38))
    for im, label, x, yy in out: S.paste(im, (x, yy)); d.text((x + 2, yy + im.height + 10), label, SOFT, font(25))
    return S

def tag(im, text):
    """the number of the level, written on the picture itself"""
    k = im.width / 852; f = font(int(17 * k)); im = im.convert('RGBA'); o = Image.new('RGBA', im.size); d = ImageDraw.Draw(o); t = d.textlength(text, f); x, y = 10 * k, 9 * k
    d.rounded_rectangle([x, y, x + t + 20 * k, y + 28 * k], 14 * k, fill=(255, 250, 240, 235), outline=INK + (255,), width=int(1.6 * k)); d.text((x + 10 * k, y + 4.6 * k), text, INK + (255,), f)
    return Image.alpha_composite(im, o).convert('RGB')

RED, BLUE, GREEN = (206, 74, 58), (54, 128, 196), (48, 146, 92)
def routes(key):
    """from above: the two ways to the table that is furthest away, once from the door and once from the stoves. Returns two pictures, how many pairs were checked and which of them have one way only"""
    im = load(key + '_plan'); s = DATA[key]; rows = s['map']; W, H = len(rows[0]), len(rows); k = im.width / 900
    px = lambda cx, cz, h=.02: tuple(k * (o + v * .75 * 350 / (.10687 * (40 - h))) for o, v in ((450, cx - W / 2), (350, cz - H / 2)))     # .10687 = tan(12.2 / 2 degrees)
    seats = lambda t: [(x + i, y + j) for x, y in t for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if rows[y + j][x + i] == 'h']
    first = beside(rows, [tuple(s['door']['cell'])]); start = {n for c in first for n in beside(rows, [c])}          # the one cell in front of the door does not count, nor does the last one beside a chair
    fire = beside(rows, [(c, r) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch in 'OF'])
    out, bad, n = [], [], 0
    for name, a in (('門口', start), ('爐子', fire)):
        res = [ways(rows, a, beside(rows, t + seats(t))) for t in tables(rows)]; n += len(res); bad += [f'{name}→第{i + 1}桌' for i, p in enumerate(res) if len(p) < 2]
        far = max(res, key=lambda p: sum(map(len, p))); o = Image.new('RGBA', im.size); d = ImageDraw.Draw(o)
        for p, col, off in zip(far, (RED, BLUE), (-.09, .09)):
            q = [px(x + .5 + off, y + .5 + off) for x, y in p]; d.line(q, col + (235,), int(5 * k), joint='curve')
            for (x, y), R in ((q[0], 8), (q[-1], 8)): d.ellipse([x - R * k, y - R * k, x + R * k, y + R * k], fill=col + (255,))
        def label(c, r, col, t):
            x, y = px(c + .5, r + .5, .52); f = font(int(15 * k)); w = d.textlength(t, f) / 2; d.rounded_rectangle([x - w - 6 * k, y - 12 * k, x + w + 6 * k, y + 12 * k], 8 * k, fill=col + (255,)); d.text((x - w, y - 9 * k), t, (255, 255, 255, 255), f)
        P = s['places']; [label(c, r, (120, 104, 92), '空') for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == '=' and [c, r] != P['washed']]; label(*P['wash'], (150, 92, 60), '水槽'); label(*P['washed'], (196, 150, 40), '洗好的'); [label(*c, GREEN, '乾淨盤') for c in P['plates']]
        out.append((Image.alpha_composite(im.convert('RGBA'), o).convert('RGB').crop([int(v * k) for v in (12, 50 if H > 8 else 62, 888, 650 if H > 8 else 638)]), f'從{name}走到最遠那張桌子：紅線、藍線兩條路，中間不共用任何一格'))
    return out, n, bad

for key, name in ((k, NAMES[k]) for k in ONLY):
    L, F, s = DATA[key]['light'], DATA[key]['tris'], DATA[key]; size = f'{s["cells"][0]}×{s["cells"][1]}'
    save(tag(load(key + '_phone'), name), key + '_phone'); save(tag(load(key + '_empty'), name), key + '_empty')
    old = Image.open(os.path.join(OLD, key + '_phone.jpg')).convert('RGB')
    save(sheet([[(tag(old, f'{name}　舊版'), f'舊版：{WAS[key]}')], [(tag(load(key + '_phone'), f'{name}　新版'), f'新版：{size}{NOW.get(key, "，照 12/25 的新地圖，角色和客人 90%")}')]], f'{name}：前後對照（手機 852×393）', 1500), key + '_before_after')
    save(sheet([[(load(key + '_fine'), f'精細版 {sum(F.values()):,} 面')], [(load(key + '_empty'), f'遊戲用簡化版 {sum(L.values()):,} 面')]], f'{name}：精細版和簡化版（面數只算店面）', 1500), key + '_fine_light')
    pics, n, bad = routes(key); print(key, 'routes', n, bad or 'all have two ways')
    save(sheet([pics], f'{name}：門口和爐子到每張桌子都有兩條不重疊的路（查了 {n} 組）' if not bad else f'{name}：只有一條路：{bad}', 2000), key + '_routes')
save(sheet([[(tag(load(k + '_phone'), NAMES[k]), NAMES[k]) for k in q] for q in (('4-1', '4-2', '4-3'), ('5-1', '5-2'))], '照新地圖重做的五間店', 2100), 'overview')
save(sheet([[(load(k + '_small'), NAMES[k]) for k in NAMES], [(load(k + '_tablet'), NAMES[k]) for k in NAMES]], '小手機 667×375（上）和平板 4:3（下）', 3000), 'screens')
if REF:
    for key, f, names, crop, t in (('4-1', 'yt_italian_3p_gameplay_hud.jpg', [(712, 288, 800, 314)], (12, 0, 1268, 720), '披薩店'), ('5-1', 'yt_buffet_3p_gameplay.jpg', [(856, 296, 944, 324)], (12, 0, 1268, 720), '自助餐'),
                                    ('4-2', 'yt_italian_3p_gameplay_hud.jpg', [(712, 288, 800, 314)], (12, 0, 1268, 720), '披薩店'), ('4-3', 'yt_terrace_curved_counter.jpg', [(312, 202, 392, 232)], (0, 0, 1280, 606), '露台店'), ('5-2', 'yt_buffet_3p_gameplay.jpg', [(856, 296, 944, 324)], (12, 0, 1268, 720), '自助餐')):
        if key not in ONLY: continue
        im = Image.open(os.path.join(REF, f)).convert('RGB')
        for b in names: im.paste(im.crop(b).resize((6, 2), Image.BOX).resize((b[2] - b[0], b[3] - b[1])).filter(ImageFilter.GaussianBlur(5)), b[:2])      # a player's name
        save(sheet([[(im.crop(crop), f'參考：FB 版{t}（影片截圖，玩家名稱已模糊）'), (load(key + '_small'), f'一鍋亂 {NAMES[key]}（667×375，遊戲用簡化版）')]], f'{NAMES[key]}：和 FB 版並排（只比空間感，不是要做得一樣）', 1950), 'compare_' + key)
