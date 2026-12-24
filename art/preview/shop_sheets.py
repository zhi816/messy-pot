"""Puts the stills of the shops on labelled sheets. python3 -I art/preview/shop_sheets.py stillsDir docs/art/shops-v1 [referenceDir]
stillsDir: output of shop_shots.mjs with shop_jobs.json (DPR 2.5). referenceDir: the screenshots of grok/benchmark-ready-set-cook, only for the comparison."""
import json, os, sys
from collections import deque
from PIL import Image, ImageDraw, ImageFilter, ImageFont
SRC, OUT = sys.argv[1:3]; REF = sys.argv[3] if len(sys.argv) > 3 else None
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')
DATA = json.load(open(os.path.join(ROOT, 'assets/glb/shops/shops.json')))['shops']
NAMES = {'4-1': '4-1 開幕第一爐', '4-2': '4-2 街角兩排座', '4-3': '4-3 靠海的窗邊', '5-1': '5-1 港邊第一盤', '5-2': '5-2 草地俱樂部'}
SETS = {'': ('4-1', '5-1'), '_2': ('4-2', '4-3', '5-2')}                      # pictures that show several shops, one file for each round of work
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

def path(rows, table, goal, foot='.,'):
    """Shortest walk over floor cells from beside a table (its cells) to beside goal."""
    near = lambda c: [(c[0] + i, c[1] + j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= c[1] + j < len(rows) and 0 <= c[0] + i < len(rows[0])]
    ok = lambda c: rows[c[1]][c[0]] in foot
    q = deque([c] for a in table for c in near(a) if ok(c)); seen = {p[0] for p in q}; ends = {c for c in near(goal) if ok(c)}
    while q:
        p = q.popleft()
        if p[-1] in ends: return p
        for c in near(p[-1]):
            if ok(c) and c not in seen: seen.add(c); q.append(p + [c])

def plan(key):
    im = load(key + '_plan'); s = DATA[key]; rows = s['map']; W, H = len(rows[0]), len(rows); k = im.width / 900; over = Image.new('RGBA', im.size); d = ImageDraw.Draw(over)
    px = lambda cx, cz, h=.52: tuple(k * (o + v * .75 * 350 / (.10687 * (40 - h))) for o, v in ((450, cx - W / 2), (350, cz - H / 2)))     # .10687 = tan(12.2 / 2 degrees)
    def tile(c, r, col, txt=None, h=.52):
        a, b = px(c + .06, r + .06, h), px(c + .94, r + .94, h); d.rounded_rectangle([*a, *b], 10 * k, outline=col + (255,), width=int(3.4 * k), fill=col + (70,))
        if txt: x, y = px(c + .5, r + .5, h); t = d.textlength(txt, font(int(15 * k))) / 2; d.rounded_rectangle([x - t - 5 * k, y - 11 * k, x + t + 5 * k, y + 11 * k], 7 * k, fill=col + (255,)); d.text((x - t, y - 9 * k), txt, (255, 255, 255, 255), font(int(15 * k)))
    P = s['places']; blue, green, red, sand = (54, 128, 196), (48, 146, 92), (206, 74, 58), (196, 150, 40)
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == '=' and [c, r] != P['washed']: tile(c, r, sand)
    tables, steps = [], []
    for t in ((c, r) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == 't'):              # cells that touch are one table
        for q in tables:
            if any(abs(t[0] - x) + abs(t[1] - y) == 1 for x, y in q): q.append(t); break
        else: tables.append([t])
    for n, t in enumerate(tables):
        p = path(rows, t, tuple(P['wash'])); steps.append(len(p) - 1); pts = [px(c + .5 + (n - 1) * .10, r + .5 + (n - 1) * .10, 0) for c, r in p]; pts = [px(*min(((x + .5, y + .5) for x, y in t), key=lambda q: abs(q[0] - p[0][0] - .5) + abs(q[1] - p[0][1] - .5)), .4)] + pts + [px(P['wash'][0] + .5, P['wash'][1] + .5)]
        d.line(pts, red + (230,), int(4 * k), joint='curve'); x, y = pts[0]; d.ellipse([x - 8 * k, y - 8 * k, x + 8 * k, y + 8 * k], fill=red + (255,))
    tile(*P['wash'], red, '水槽'); tile(*P['washed'], blue, '洗好的'); [tile(*c, green, '乾淨盤') for c in P['plates']]
    return Image.alpha_composite(im.convert('RGBA'), over).convert('RGB').crop([int(v * k) for v in ((60, 60 if H < 9 else 25, 840, 640 if H < 9 else 675) if W < 12 else (12, 60, 888, 640))]), steps

for key, name in NAMES.items():
    for n in ('phone', 'phone_small', 'empty', 'shell'): save(load(f'{key}_{n}'), f'{key}_{n}')
    L, F = DATA[key]['light'], DATA[key]['tris']
    save(sheet([[(load(key + '_fine'), f'精細版 {sum(F.values()):,} 面')], [(load(key + '_empty'), f'遊戲用簡化版 {sum(L.values()):,} 面')]], f'{name}：精細版和簡化版（面數只算店面）', 1500), key + '_fine_light')
    save(sheet([[(load(f'{key}_close_{q}'), t) for q, t in zip('abc', T)] for T in [{'4-1': ('轉角斜牆和窗', '磚牆和菜單板', '水槽、洗好的盤子、盤架'), '5-1': ('弧形窗和卡座', '波浪餐檯', '牆角：漁網繩圈，不是檯面'),
        '4-2': ('斜的店面玻璃，後面是展示台', '一整塊的斜檯面、窯爐和銅罩', '左後方的飲料檯和餐具櫃'), '4-3': ('整面弧形凸窗和窗台', '從水槽一路斜到前面的長檯', '斜牆角的圓窗和備料檯'), '5-2': ('月牙形餐檯和半圈廚房', '靠窗的長椅、左邊的飲料檯', '右後方整面斜玻璃')}[key]]], f'{name}：近看', 1950), key + '_details')
for end, keys in SETS.items():
    plans = [(plan(k), NAMES[k]) for k in keys]
    save(sheet([[(p, f'{n}　髒盤走到水槽：{"、".join(map(str, st))} 步') for (p, st), n in plans]], '盤子放哪裡：綠＝乾淨盤架，紅線＝髒盤走到水槽，藍＝洗好先放這，黃＝其他空檯面', 950 * len(keys)), 'plates' + end)
    save(sheet([[(load(k + '_tablet'), NAMES[k]) for k in keys]], '平板 4:3：看得到後牆的完整高度', 900 * len(keys)), 'tablet' + end)
def actual(keys, name):                                                      # one dot of the picture = one point of the phone
    A = [load(k + '_phone').resize((852, 393), Image.LANCZOS) for k in keys]
    S = Image.new('RGB', (852, 393 * len(A) + 12 * (len(A) - 1)), BG); [S.paste(a, (0, 405 * i)) for i, a in enumerate(A)]; save(S, name)
actual(SETS['_2'], 'actual_size'); actual(['4-1'], '4-1_actual_size')
save(sheet([[(load(k + '_empty'), NAMES[k]) for k in q] for q in (('4-1', '4-2', '4-3'), ('5-1', '5-2'))], '五間店放在一起：外形、顏色、窗外都不同', 2100), 'overview')
if REF:
    for key, f, names, crop, t in (('4-1', 'yt_italian_3p_gameplay_hud.jpg', [(712, 288, 800, 314)], (12, 0, 1268, 720), '披薩店'), ('5-1', 'yt_buffet_3p_gameplay.jpg', [(856, 296, 944, 324)], (12, 0, 1268, 720), '自助餐'),
                                    ('4-2', 'yt_italian_3p_gameplay_hud.jpg', [(712, 288, 800, 314)], (12, 0, 1268, 720), '披薩店'), ('4-3', 'yt_terrace_curved_counter.jpg', [(312, 202, 392, 232)], (0, 0, 1280, 606), '露台店'), ('5-2', 'yt_buffet_3p_gameplay.jpg', [(856, 296, 944, 324)], (12, 0, 1268, 720), '自助餐')):
        im = Image.open(os.path.join(REF, f)).convert('RGB')
        for b in names: im.paste(im.crop(b).resize((6, 2), Image.BOX).resize((b[2] - b[0], b[3] - b[1])).filter(ImageFilter.GaussianBlur(5)), b[:2])      # a player's name
        save(sheet([[(im.crop(crop), f'參考：FB 版{t}（影片截圖，玩家名稱已模糊）'), (load(key + '_phone_small'), f'一鍋亂 {NAMES[key]}（667×375，遊戲用簡化版）')]], f'{NAMES[key]}：和 FB 版並排（只比空間感，不是要做得一樣）', 1950), 'compare_' + key)
