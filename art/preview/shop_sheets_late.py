"""Pictures of the levels with two screens, with the level and the room written on them. python3 -I art/preview/shop_sheets_late.py stillsDir docs/art/shops-v1 4-5,4-6
stillsDir: output of shop_shots.mjs with the jobs of `python3 art/preview/shop_sheets_late.py jobs 4-5,4-6 > jobs.json` (DPR 2)"""
import json, os, sys
from collections import deque
KEYS = sys.argv[-1].split(',')
if sys.argv[1] == 'jobs':
    o = []
    for k in KEYS:
        for z, q in enumerate('ab'):
            o += [dict(name=f'{k}_{q}_{n}', shop=k, zone=z, w=w, h=h, **e) for n, w, h, e in (('phone', 852, 393, dict(lite=True, bubbles=True)), ('small', 667, 375, dict(lite=True, bubbles=True)), ('empty', 852, 393, dict(lite=True, empty=True)), ('fine', 852, 393, dict(empty=True)), ('tablet', 1024, 768, dict(lite=True)))]
    print(json.dumps(o)); sys.exit()
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1:3]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')
DATA = {k: json.load(open(os.path.join(ROOT, f'assets/glb/shops/{k}.json')))['shops'][k] for k in KEYS}
NAMES = {'4-5': '4-5 露台晚餐', '4-6': '4-6 商場美食廣場', '5-5': '5-5 炸物碼頭', '1-5': '1-5 樓中樓', '1-6': '1-6 巷口辦桌', '3-6': '3-6 校慶午餐'}
BG, INK, SOFT = (250, 246, 238), (74, 56, 44), (130, 112, 98)
font = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', s)
load = lambda n: Image.open(os.path.join(SRC, n + '.png')).convert('RGB')
def save(im, n): im.save(os.path.join(OUT, n + '.jpg'), quality=88, optimize=True, subsampling=0); print(n, im.size, os.path.getsize(os.path.join(OUT, n + '.jpg')) // 1024, 'KB')

def sheet(rows, title, w=1800, gap=24):
    out, y = [], 84
    for row in rows:
        r = [im.width / im.height for im, _ in row]; h = int((w - gap * (len(row) + 1)) / sum(r)); x = gap
        for (im, label), a in zip(row, r): out.append((im.resize((int(h * a), h), Image.LANCZOS), label, x, y)); x += int(h * a) + gap
        y += h + 58
    S = Image.new('RGB', (w, y), BG); d = ImageDraw.Draw(S); d.text((gap, 22), title, INK, font(38))
    for im, label, x, yy in out: S.paste(im, (x, yy)); d.text((x + 2, yy + im.height + 10), label, SOFT, font(25))
    return S

# ---------------- two ways everywhere
FOOT = '.,'
def ways(rows, a, b, walls=()):
    """up to two walks from any cell of a to any cell of b that share no cell (Suurballe on a small grid: find one, turn it round, find another)"""
    H, W = len(rows), len(rows[0]); free = lambda c: 0 <= c[1] < H and 0 <= c[0] < W and (rows[c[1]][c[0]] in FOOT) and c not in walls
    near = lambda c: [(c[0] + i, c[1] + j) for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1)) if free((c[0] + i, c[1] + j))]
    used = {}                                                               # used[u] = v : the walk goes from u to v
    ends = []
    for _ in range(2):
        q, seen = deque(), {}
        for s in a:
            if s not in used and s not in ends and (s, 1) not in seen: seen[(s, 1)] = None; q.append((s, 1))                    # (cell, 1) = on it and free to leave; (cell, 0) = arrived on a cell the other walk uses: only back along it
        back = {v: u for u, v in used.items()}; hit = None
        while q and hit is None:
            c, out = q.popleft()
            if out and c in b and c not in ends: hit = (c, out); break
            nxt = [(back[c], 1)] if not out and c in back else []
            if out:
                for n in near(c):
                    if used.get(c) == n: continue
                    nxt.append((n, 0 if n in used or n in ends else 1))
                if c in used and c in back: nxt.append((back[c], 1))
            for n in nxt:
                if n not in seen: seen[n] = (c, out); q.append(n)
        if hit is None: break
        p = [hit]
        while seen[p[-1]] is not None: p.append(seen[p[-1]])
        p = [c for c, _ in p[::-1]]
        for u, v in zip(p, p[1:]):
            if used.get(v) == u: del used[v]
        for u, v in zip(p, p[1:]):
            if back.get(u) != v: used[u] = v
        ends.append(hit[0])
    out, starts = [], [u for u in used if u not in used.values()] + [c for c in a if c in ends and c not in used]
    for s in starts:
        p = [s]
        while p[-1] in used: p.append(used[p[-1]])
        out.append(p)
    return out

def routes(k):
    s, C = DATA[k], 46; rows = s['map']; H, W = len(rows), len(rows[0]); im = Image.new('RGB', (W * C * 2, H * C * 2), BG); d = ImageDraw.Draw(im); c2 = C * 2
    tone = {'.': (238, 232, 218), ',': (247, 226, 196), '#': (214, 205, 194), 't': (166, 118, 84), 'h': (226, 158, 120), 'E': (120, 150, 120)}
    for r, row in enumerate(rows):
        for c, ch in enumerate(row): d.rectangle([c * c2 + 1, r * c2 + 1, c * c2 + c2 - 2, r * c2 + c2 - 2], tone.get(ch, (150, 128, 108)))
    label = {'O': '窯', 'W': '水槽', 'D': '盤架', 'T': '垃圾', 'C': '切', 'F': '炸', 'G': '煎', 'S': '湯', 'K': '炒', 'L': '可樂', 'I': '冰', 'E': '門', 'Y': '裹粉', 'P': '出餐', '>': '▶', '<': '◀'}
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            t = label.get(ch, '料' if ch.isdigit() else '餐' if ch in 'abcd' else '')
            if t: q = d.textlength(t, font(26)) / 2; d.text((c * c2 + C - q, r * c2 + C - 16), t, (255, 250, 240), font(26))
    side = s['zones'][1]['rect'][0] > 0; seam = s['zones'][1]['rect'][0 if side else 1]
    d.line([(seam * c2, 0), (seam * c2, H * c2)] if side else [(0, seam * c2), (W * c2, seam * c2)], (120, 96, 160), 5)
    tables = []
    for t in ((c, r) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == 't'):
        for q in tables:
            if any(abs(t[0] - x) + abs(t[1] - y) == 1 for x, y in q): q.append(t); break
        else: tables.append([t])
    beside = lambda cells: {(c + i, r + j) for c, r in cells for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= r + j < H and 0 <= c + i < W and rows[r + j][c + i] in FOOT}
    ovens = [(c, r) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch in 'OFGSK']; bad = []
    def draw(p, col, off): d.line([(x * c2 + C + off, y * c2 + C + off) for x, y in p], col, 11, joint='curve'); [d.ellipse([x * c2 + C + off - 12, y * c2 + C + off - 12, x * c2 + C + off + 12, y * c2 + C + off + 12], col) for x, y in (p[0], p[-1])]
    want = [('廚房到桌子', beside(ovens), beside(t + [c for c in ((x + i, y + j) for x, y in t for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))) if rows[c[1]][c[0]] == 'h'])) for t in tables]
    dc = s['door'] and tuple(s['door']['cell'])
    if dc:                                                                   # the one cell in front of the door and the last one beside a chair do not count
        first = beside([dc]); want += [('門口到桌子', {n for c in first for n in beside([c])} , w[2]) for w in want]
    if not tables:                                                           # guests stand outside: from the stoves of the first room over to the windows and to the sink of the second one
        cells = lambda s: [(c, r) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch in s]; far_side = lambda q: {c for c in q if c[0 if side else 1] >= seam}
        cook = beside([q for q in ovens if q[0 if side else 1] < seam]) - far_side(beside(ovens)); want = [(f'第一區爐子到{n}', cook, far_side(beside(cells(ch)))) for n, ch in (('出餐口', 'P'), ('水槽', 'W'))]
    res = [(n, ways(rows, a, b)) for n, a, b in want]
    for n, p in res:
        if len(p) < 2: bad.append(n)
    far = res[0] if not tables else max((q for q in res if q[0] != '門口到桌子'), key=lambda q: sum(map(len, q[1])))
    for p, col, off in zip(far[1], ((206, 74, 58), (54, 128, 196)), (-7, 7)): draw(p, col, off)
    return im, len(res), bad

P = []
for k in KEYS:
    z = [q['name'] for q in DATA[k]['zones']]; name = NAMES[k]
    if sys.argv[1] != 'routes':
        save(sheet([[(load(f'{k}_{q}_phone'), f'{name}｜{n}')] for q, n in zip('ab', z)], f'{name}：兩個畫面（手機 852×393，遊戲用簡化版）', 1704), k + '_phone')
        save(sheet([[(load(f'{k}_{q}_empty'), f'{name}｜{n}')] for q, n in zip('ab', z)], f'{name}：空店面', 1704), k + '_empty')
        save(sheet([[(load(f'{k}_{q}_{v}'), f'{n}｜{t} {sum(DATA[k]["zones"][i]["tris" if v == "fine" else "light"].values()):,} 面') for v, t in (('fine', '精細版'), ('empty', '遊戲用簡化版'))] for i, (q, n) in enumerate(zip('ab', z))], f'{name}：精細版和簡化版（面數只算店面）', 2100), k + '_fine_light')
        save(sheet([[(load(f'{k}_{q}_{v}'), f'{n}｜{t}') for q, n in zip('ab', z)] for v, t in (('small', '小手機 667×375'), ('tablet', '平板 4:3'))], f'{name}：小手機和平板', 1900), k + '_screens')
    im, n, bad = routes(k); P.append((im, f'{name}：{"門口、廚房到每張桌子" if DATA[k]["door"] else "爐子到出餐口、水槽"}都有兩條不重疊的路（查了 {n} 組）' if not bad else f'{name}：只有一條路：{bad}')); print(k, 'routes', n, bad or 'all have two ways')
for i, (im, t) in enumerate(P): save(sheet([[(im, f'紅線、藍線＝{"走最遠那張桌子" if DATA[KEYS[i]]["door"] else "從左邊爐子到出餐口"}的兩條路，中間不共用任何一格；紫線＝兩個畫面的分界')]], t, 1300), KEYS[i] + '_routes')
