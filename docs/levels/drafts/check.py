#!/usr/bin/env python3
"""檢查 classic.json 的地圖（只用標準函式庫）：python3 -I docs/levels/drafts/check.py [關卡…]
  加上 seats 就印出每張桌子佔哪幾格（SEATING.md 的表）

給 W5、W6 參考：門、走路路線、桌型、椅子、餐檯、泡泡的規則就是下面這些，正式做時搬進 levels.py 的 check。
泡泡：全部座位同時有泡泡，每張椅子算出一個固定位置。找不到不重疊的位置就是座位太擠，要改地圖。
"""
import json, math, pathlib, sys
from collections import deque

HERE = pathlib.Path(__file__).resolve().parent
D = json.loads((HERE / 'classic.json').read_text(encoding='utf-8'))
DATA = HERE.parent / 'data'; KINDS = D['tableKinds']
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
KNOWN = set('#.=CSKGFMWDPT><^v,EhtOLIYabcdef123456789')
FREE = set('#.,Eh><^v')  # 不是工作站，或不用站到旁邊
TRIES = 60000  # 泡泡最多試幾次
BIG = 50  # 用餐區至少幾格才放得下大圓桌或長桌
MAX_ORDERS = 5  # 4 人時同時最多幾組客人（scoring.v1.json 的 maxOrders）
near = lambda p: [(p[0] + dx, p[1] + dy) for dx, dy in N4]

# ---------- 畫面：和 src/client/play/model/view.ts 的 fitView 同一套算法 ----------
TILE, TOP, WALL = .75, .52, .62; SIN, COS = math.sin(math.radians(50)), math.cos(math.radians(50))
HEAD, CHIN, BODY, DOOR = 1.0, .5, .3, 1.0  # 坐著的客人頭頂、下巴、椅面、門的高度（公尺）
PLATE, FOOD, REACH = .42, .56, .17  # 桌面和菜的高度、盤子的半徑（公尺）
SCREENS = {'667×375': (667, 375, 1, 5, 48, 40), '667×325': (667, 325, .9, 3, 44, 36)}  # 寬、高、介面倍率、留白、食譜欄高、一格最少
B_H, PIE, ITEM, EDGE = 34, 24, 26, 12  # 泡泡：高、耐心圓餅、一道菜、左右邊

def project(v, x, y, z):
    dy, dz = y - v['ey'], z - v['ez']; far = -dy * SIN - dz * COS; up = dy * COS - dz * SIN
    return v['cx'] + v['f'] * x / far, v['cy'] - v['f'] * up / far

def fit(sc, w, h, stand):
    """整間廚房剛好放進畫面。櫃檯關把站在外面的客人一起算進來；站左邊或右上角時讓出按鈕的寬度，站上面時讓出泡泡的高度"""
    W, H, u, gap, rail, _ = sc; wx = lambda c: (c - (w - 1) / 2) * TILE; wz = lambda r: (r - (h - 1) / 2) * TILE
    hx, hz = w * TILE / 2, h * TILE / 2
    pts = [(s * hx, y, z) for s in (-1, 1) for y, z in ((0, hz), (TOP, hz), (0, -hz), (WALL, -hz))]
    pts += [(wx(x) + s * .22, HEAD, wz(y)) for x, y in stand for s in (-1, 1)]
    l = (56 if any(x < 0 for x, _ in stand) else 5) * u; r = (56 if any(x >= w and y < 3 for x, y in stand) else 5) * u
    t = gap + (B_H + 8) * u * any(y < 0 for _, y in stand); b = rail + gap; f = H / 2 / math.tan(math.radians(15)); lo, hi = max(math.dist(p, (0, 0, 0)) for p in pts) + .5, 200
    for _ in range(45):
        m = (lo + hi) / 2; v = dict(ey=m * SIN, ez=m * COS, f=f, cx=W / 2, cy=H / 2); xs, ys = zip(*(project(v, *p) for p in pts))
        if max(xs) - min(xs) <= W - l - r and max(ys) - min(ys) <= H - t - b: hi = m
        else: lo = m
    v['cx'] += l + (W - l - r) / 2 - (min(xs) + max(xs)) / 2; v['cy'] += t + (H - t - b) / 2 - (min(ys) + max(ys)) / 2
    v['at'] = lambda x, y, high=0: project(v, wx(x), high, wz(y)); v['cell'] = project(v, TILE / 2, TOP, 0)[0] - project(v, -TILE / 2, TOP, 0)[0]
    return v

def hud(sc):
    """分數、放下和喊話、時間、暫停：照 ui-v2 樣張的位置。(x, y, 寬, 高)"""
    W, H, u, *_ = sc
    return {'分數': (6 * u, 6 * u, 92 * u, 52 * u), '左側按鈕': (6 * u, 64 * u, 44 * u, 96 * u),
            '時間': (W - 92 * u, 6 * u, 86 * u, 36 * u), '暫停': (W - 50 * u, 50 * u, 44 * u, 46 * u)}

hit = lambda a, b, g=0: a[0] < b[0] + b[2] + g and b[0] < a[0] + a[2] + g and a[1] < b[1] + b[3] + g and b[1] < a[1] + a[3] + g

def box_of(v, x, y, r, top, low, back=0, front=0):
    """直立的東西在畫面上的框：中心 (x, y)、半寬 r（公尺）、從 low 到 top；back、front 是往後、往前多深（格）"""
    (cx, t), (_, b) = v['at'](x, y - back, top), v['at'](x, y + front, low); w = v['cell'] * r / TILE
    return (cx - w, t, 2 * w, b - t)

def plate_at(seat, cells):
    """盤子放在椅子前面那格桌子，靠椅子這一邊"""
    x, y = seat; tx, ty = min(n for n in near(seat) if n in cells); return tx + (x - tx) * .22, ty + (y - ty) * .22

def cover(b, k):
    """泡泡 b 蓋住 k 的比例"""
    w = min(b[0] + b[2], k[0] + k[2]) - max(b[0], k[0]); h = min(b[1] + b[3], k[1] + k[3]) - max(b[1], k[1]); return w * h / (k[2] * k[3]) if w > 0 and h > 0 else 0

def bubbles(sc, v, seats, wide, door=None, plates=(), tops={}):
    """每個座位一個固定位置：先放頭上，再左右挪、抬高一點，最後才放旁邊。回傳 [(泡泡, 尖角)] 或擠在一起的座位
    不能蓋：按鈕、門、別的客人（頭和身體）、任何一個放菜的位置。盡量不蓋：檯面和工作站（tops），蓋到就加分數"""
    W, H, u, gap, rail, _ = sc; w, h = wide * u, B_H * u; floor = H - rail - 18 * u; boxes = list(hud(sc).values()) + ([door] if door else [])
    heads = []; people = []
    for x, y in seats:
        (hx, top), (_, chin), (_, low) = v['at'](x, y, HEAD), v['at'](x, y, CHIN), v['at'](x, y, BODY)
        heads.append((hx - 12 * u, top, 24 * u, chin - top)); people.append((hx - 12 * u, top, 24 * u, low - top))
    opts = []; soft = lambda b: 45 * sum(cover(b, k) for k in tops.values())
    for i, (l, top, hw, hh) in enumerate(heads):
        cx = l + hw / 2; o = []
        for lift in (0, 6, 14):
            for s in range(0, 9):
                for d in ((1, -1) if s else (1,)):
                    dx = d * s / 8 * (w / 2 - 12 * u); o.append((abs(dx) + lift * 2, (cx - w / 2 + dx, top - (6 + lift) * u - h, w, h), (cx, top - 2 * u)))
        for far in (0, 8, 16):
            for dy in (0, -8, 8, -16, 16):
                for d in (1, -1):
                    bx = cx + (15 + far) * u if d > 0 else cx - (15 + far) * u - w
                    o.append((40 + far + abs(dy), (bx, top + hh / 2 - h / 2 + dy * u, w, h), (cx + d * 13 * u, top + hh / 2)))
        o = [(c + soft(b), b, tip) for c, b, tip in o if b[0] >= 4 and b[0] + w <= W - 4 and b[1] >= 3 and b[1] + h <= floor and not any(hit(b, k, 2) for k in boxes)
             and not any(hit(b, k) for j, k in enumerate(people) if j != i) and not any(hit(b, k) for k in plates)]
        opts.append(sorted(o, key=lambda k: k[0]))
    lone = [seats[i] for i, o in enumerate(opts) if not o]
    if lone: return None, [(s, '單獨也放不下') for s in lone], heads
    order = sorted(range(len(seats)), key=lambda i: len(opts[i])); best = [1e9, None]; tries = [0]; deep = [0, None]
    def go(k, cost, got):
        if tries[0] > TRIES or cost >= best[0]: return
        if k == len(order): best[:] = [cost, dict(got)]; return
        i = order[k]
        for c, b, tip in opts[i]:
            if cost + c >= best[0]: break
            tries[0] += 1
            if any(hit(b, g[0], 3) for g in got.values()): continue
            got[i] = (b, tip); go(k + 1, cost + c, got); del got[i]
        if k > deep[0]: deep[:] = [k, seats[i]]
    go(0, 0, {})
    if best[1] is None: return None, [(deep[1], '附近太擠')], heads
    return [best[1][i] for i in range(len(seats))], [], heads

# ---------- 地圖 ----------
def flood(start, cells):
    d = {start: 0}; q = deque([start])
    while q:
        c = q.popleft()
        for n in near(c):
            if n in cells and n not in d: d[n] = d[c] + 1; q.append(n)
    return d

def one_wide(at):
    """廚房地板裡只有 1 格寬的地方：湊不成任何一塊 2×2 空地的格子"""
    fl = {p for p, c in at.items() if c in '.,'}; wide = set()
    for x, y in fl:
        q = {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}
        if q <= fl: wide |= q
    return sorted(p for p in fl - wide if at[p] == '.')

def screens_of(lv):
    """每個畫面 (左上欄, 左上列, 寬, 高)。小場地就是整張地圖；大場地兩個畫面共用中間那一排（出餐檯和門墊）"""
    return [tuple(s) for s in lv.get('screens', [[0, 0, len(lv['grid'][0]), len(lv['grid'])]])]

def on_lane(lane):
    out = [tuple(lane[0])]
    for (ax, ay), (bx, by) in zip(lane, lane[1:]):
        if ax != bx and ay != by: raise ValueError('lane 只能走直線')
        while out[-1] != (bx, by):
            x, y = out[-1]; out.append((x + (bx > x) - (bx < x), y + (by > y) - (by < y)))
    return out

def tables_of(lv):
    """[(桌型, 桌子的格子, 椅子)]：椅子是貼著那張桌子的 h"""
    chairs = {(x, y) for y, r in enumerate(lv['grid']) for x, c in enumerate(r) if c == 'h'}
    out = []
    for t in lv.get('tables', []):
        (x, y), (w, h) = t['at'], t['size']; cells = [(x + i, y + j) for j in range(h) for i in range(w)]
        out.append((t['kind'], cells, sorted(c for c in chairs if any(n in cells for n in near(c)))))
    return out

def width(lv, index):
    """這一關最寬的泡泡：最多幾道菜；有指名結帳的關要放得下金幣和名字"""
    cyc = lv['orderCycle'] + lv.get('change', {}).get('orderCycle', []); n = max(map(len, cyc))
    if lv['service'] == 'buffet': n = max([1] + [1 + sum(d in ('cola', 'ice-cream') for d in o) for o in cyc])
    return PIE + EDGE + ITEM * max(n, 2 if index >= 4 else 1)

def check(lv):
    e = []; g = lv['grid']; H = len(g); W = len(g[0]); index = int(lv['id'][-1])
    if any(len(r) != W for r in g): return [f'每列長度不同 {[len(r) for r in g]}'], '', {}
    views = screens_of(lv); inside = lambda p, s: s[0] <= p[0] < s[0] + s[2] and s[1] <= p[1] < s[1] + s[3]
    e += [f'畫面 {s} 超過 13×8' for s in views if s[2] > 13 or s[3] > 8]
    at = {(x, y): c for y, r in enumerate(g) for x, c in enumerate(r)}
    of = lambda s: {p for p, c in at.items() if c in s}
    e += [f'不認識 {c}' for c in set(at.values()) - KNOWN]
    edge = {p for p in at if p[0] in (0, W - 1) or p[1] in (0, H - 1)}
    e += [f'角落要是牆 {p}' for p in ((0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)) if at[p] != '#']
    e += [f'邊緣不能是 {at[p]} {p}' for p in edge if at[p] in '.,ht']
    if len(views) == 2:
        both = {p for p in at if all(inside(p, s) for s in views)}; mats = {tuple(p) for p in lv.get('doors', [])}
        if {p for p in at if not any(inside(p, s) for s in views)}: e.append('有格子不在任何畫面裡')
        if min(len({p[0] for p in both}), len({p[1] for p in both})) != 1: e.append('兩個畫面要剛好共用一排')
        if {p for p in both if at[p] in '.,'} != mats: e.append('共用那一排能走的格子就是門墊，要和 doors 相同')
        if len(mats) < 2: e.append('門墊至少 2 格')
        if len([p for p in both if at[p] in '=abcdef><']) < 3: e.append('共用那一排至少 3 格檯面、餐檯或輸送帶，才能遞東西')
        if len([s for s in views if any(inside(p, s) for p in of('hE') - both)]) > 1: e.append('客人只能在同一個畫面裡走')
    big = [KINDS[t['kind']]['name'] for t in lv.get('tables', []) if t['kind'] in ('banquet', 'long')]
    if big and len(of(',ht')) < BIG: e.append(f'用餐區只有 {len(of(",ht"))} 格，放不下{"、".join(big)}，要 {BIG} 格以上')
    thin = one_wide(at)
    if thin and lv['id'] not in D['narrow']: e.append(f'廚房有 1 格寬的地方，要在 narrow 寫原因 {thin}')
    walk = of('.,'); home = tuple(lv['spawns'][0]) if 'spawns' in lv else min(of('.')); chef = flood(home, walk)
    if walk - set(chef): e.append(f'地板沒有全部連通 {sorted(walk - set(chef))}')
    e += [f'{c} {p} 廚師碰不到' for p, c in at.items() if c not in FREE | {'t'} and not any(n in chef for n in near(p))]
    far = 0; door = None; stand = []; note = ''
    if lv['service'] in ('table', 'buffet'):
        doors = of('E')
        if len(doors) != 1: return e + ['要剛好一扇門'], '', {}
        door = next(iter(doors))
        if door not in edge or door[1] == H - 1: e.append('門要在上、左、右的牆上')
        aisle = flood(door, of(',') | {door}); tables = tables_of(lv); seats = [c for *_, cs in tables for c in cs]
        if sorted(p for _, cells, _ in tables for p in cells) != sorted(of('t')): e.append('tables 和地圖上的 t 不符')
        if sorted(seats) != sorted(of('h')): e.append('每張椅子要剛好屬於一張桌子')
        walled = 0
        for kind, cells, cs in tables:
            k = KINDS[kind]; x0, y0 = cells[0]; size = [cells[-1][0] - x0 + 1, cells[-1][1] - y0 + 1]
            if size not in k['sizes'] and size[::-1] not in k['sizes']: e.append(f'{k["name"]} 沒有 {size} 這種大小')
            if not k['seats'][0] <= len(cs) <= k['seats'][1]: e.append(f'{k["name"]} {cells[0]} 坐 {len(cs)} 人，要 {k["seats"]}')
            if lv.get('venue', 'alley-diner') not in k['venues']: e.append(f'{k["name"]} 不屬於這個場地')
            side = {n for c in cells + cs for n in near(c) if n in chef}
            if len(side) < 3: e.append(f'桌子 {cells[0]} 旁邊廚師只有 {len(side)} 格可以站')
            for c in cs:
                d = sorted((aisle[n] + 1, n) for n in near(c) if n in aisle)
                if not d: e.append(f'從門走不到椅子 {c}'); continue
                far = max(far, d[0][0]); sit = d[0][1]  # 客人從這一格坐下。那格有人時，廚師要繞得過去，站到別格端菜、收錢
                free = flood(home, walk - {sit})
                if not any(n in free for p in [c, *(q for q in near(c) if q in cells)] for n in near(p)): e.append(f'座位 {c}：客人站在 {sit} 坐下時，廚師端不到')
            if kind != 'bar' and any(n in edge for c in cells for n in near(c)): walled += len(cs)
        e += [f'座位或桌子 {p} 貼著爐子 {n}' for p in of('ht') for n in near(p) if at.get(n) in ('S', 'K', 'F', 'G', 'O')]
        e += [f'兩張椅子貼在一起 {c} {n}' for c in seats for n in ((c[0] + 1, c[1]), (c[0], c[1] + 1)) if n in seats]
        if walled * 2 > len(seats): e.append(f'靠牆的座位太多 {walled}／{len(seats)}')
        gate = sorted({p for p in of('.') if any(at.get(n) == ',' for n in near(p))})
        if not 2 <= len(gate) <= 4: e.append(f'內外場之間的走道要 2 到 4 格，現在 {len(gate)} 格 {gate}')
        opens = {tuple(p) for p in lv.get('change', {}).get('opens', [])}
        if opens - set(seats): e.append('opens 不是椅子')
        if len(seats) - len(opens) < MAX_ORDERS: e.append(f'座位太少 {len(seats)}，半場前 {len(seats) - len(opens)}')
        note = f'{len(seats)} 位（' + '、'.join(f'{KINDS[k]["name"]} {len(c)} 位' for k, _, c in tables) + f'），走道 {len(gate)} 格'
        for b in of('abcdef'):
            if not any(n in aisle for n in near(b)): e.append(f'客人碰不到餐檯 {b}')
            if not any(at.get(n) == '.' for n in near(b)): e.append(f'餐檯 {b} 沒有廚房那一側')
    else:
        lane = on_lane(lv['lane']); seats = stand = [tuple(p) for p in lv['stand']]
        if any(p in at for p in lane): e.append('lane 要在地圖外面')
        if len(stand) != MAX_ORDERS: e.append(f'站位要 {MAX_ORDERS} 個')
        for x, y in stand:
            if not any((x == ax == bx and min(ay, by) <= y <= max(ay, by)) or (y == ay == by and min(ax, bx) <= x <= max(ax, bx)) for (ax, ay), (bx, by) in zip(lane, lane[1:])): e.append(f'站位 {(x, y)} 不在 lane 上')
        for p in of('P'):
            hits = [lane.index(n) for n in near(p) if n not in at and n in lane]
            if not hits: e.append(f'出餐口 {p} 不在 lane 旁邊')
            else: far = max(far, min(hits))
        note = f'{len(of("P"))} 個出餐口、{len(stand)} 個站位'
    if 'spawns' in lv:
        sp = {tuple(p) for p in lv['spawns']}
        if len(sp) != 4 or sp - set(chef): e.append('出生點要是 4 個不同的地板')
    for z in lv.get('zones', []):
        if tuple(z['cell']) not in chef: e.append(f'zones 的 {z["cell"]} 不是地板')
    if 'crates' in lv:
        ds = {c for c in at.values() if c.isdigit()}
        if ds != set(lv['crates']): e.append(f'食材箱不符 {ds ^ set(lv["crates"])}')
    if 'buffet' in lv and set(lv['buffet']) != {at[p] for p in of('abcdef')}: e.append('餐檯和 buffet 不符')
    if 'doors' in lv:
        gap = {tuple(p) for p in lv['doors']}
        if gap - set(chef): e.append('doors 不在地板上')
        rest = set(chef) - gap; n = 0
        while rest: part = set(flood(next(iter(rest)), rest)); rest -= part; n += len(part) > 3  # 桌子後面的小角落不算一區
        if n < 2: e.append('關上 doors 後沒有分區')
        if 'zones' in lv and n != len(lv['zones']): e.append(f'分成 {n} 區，zones 寫了 {len(lv["zones"])}')
    if not of('T') or len(of('=')) < 4: e.append('缺垃圾桶或檯面少於 4')
    # 畫面
    wide = width(lv, index); shot = {}; cells = []; seen = {}
    spot = [plate_at(c, cells) for _, cells, cs in (tables if door else ()) for c in cs if any(n in cells for n in near(c))]
    work = [p for p, c in at.items() if c not in '#.,Eht><^v']
    for i, (ox, oy, w, h) in enumerate(views):
        mine = lambda p: inside(p, views[i]); local = lambda p: (p[0] - ox, p[1] - oy); part = '' if len(views) == 1 else f'畫面{"一二"[i]} '
        queue = [] if door else [tuple(p) for p in stand + lv['lane'][:1] if len(views) == 1 or (ox - 1 <= p[0] <= ox + w and oy - 1 <= p[1] <= oy + h)]
        way = door or lv['lane'][0]; here = [s for s in seats if mine(s) or s in queue]; has = mine(way) or tuple(way) in queue
        for name, sc in SCREENS.items():
            v = fit(sc, w, h, [local(p) for p in queue]); tag = part + name; cells.append(f'{v["cell"]:.1f}')
            if v['cell'] < sc[5]: e.append(f'{tag} 一格只有 {v["cell"]:.1f}px')
            box = None; dx, dy = local(way)
            if has:
                if door: (l, t), (r, b) = v['at'](dx - .5, dy, DOOR), v['at'](dx + .5, dy, 0); box = (l, max(t, 0), r - l, b - max(t, 0))
                else: (hx, t), (_, b) = v['at'](dx, dy, HEAD), v['at'](dx, dy, CHIN); box = (hx - 10 * sc[2], t, 20 * sc[2], b - t)
                e += [f'{tag} 門被{k}擋住' for k, hd in hud(sc).items() if hit(box, hd)]
                if box[0] < 0 or box[0] + box[2] > sc[0] or box[1] < 0: e.append(f'{tag} 門在畫面外 {[round(k) for k in box]}')
            plates = [box_of(v, *local(p), REACH, FOOD, PLATE, 0, REACH / TILE) for p in spot if mine((round(p[0]), round(p[1])))]
            tops = {p: box_of(v, *local(p), .33, TOP, TOP, .44, .44) for p in work if mine(p)}
            got, bad, heads = bubbles(sc, v, [local(p) for p in here], wide, box if door else None, plates, tops)
            for (b, _), s in zip(got or (), here):
                for p, k in tops.items():
                    if cover(b, k) > .2: seen.setdefault(p, []).append(f'{at[p]} {p} 被 {s} 的泡泡蓋 {cover(b, k):.0%}（{name}）')
            e += [f'{tag} 泡泡放不下 {(s[0] + ox, s[1] + oy)}：{why}' for s, why in bad]
            for s, hd in zip(here, heads): e += [f'{tag} 客人 {s} 的頭被{k}擋住' for k, h2 in hud(sc).items() if hit(hd, h2)]
            shot[name if not i else name + '二'] = dict(view=v, bubbles=got or [], seats=here, heads=heads, door=box, hud=hud(sc), plates=plates, tops=tops, at=(ox, oy, w, h))
    return e, f'{W}×{H}，一格 {"／".join(cells)}px，{note}，泡泡寬 {wide}，門走到最遠 {far} 格' + (f'\n    廚房 1 格寬：{thin}' if thin else '') + ''.join('\n    蓋到檯面：' + '、'.join(k) for k in seen.values()), shot

def todo():
    out = D['levels'] + D['rework']; files = {j['id']: j for j in (json.loads(f.read_text(encoding='utf-8')) for f in DATA.glob('*.json') if f.name != 'catalog.json')}
    for lv in D['rework']:  # 菜單照舊，泡泡寬度要看訂單
        old = files[lv['id']]; lv.setdefault('orderCycle', old['orderCycle']); lv.setdefault('change', {}).setdefault('orderCycle', old.get('change', {}).get('orderCycle', []))
    for i, w in D['lanes'].items():
        if i[0] != '_': out.append({**files[i], 'service': 'counter', **w})
    return out

def seat_rows(lv):
    """每張桌子一列：桌子的格子、椅子、客人從哪一格坐下、廚師站哪幾格端菜"""
    at = {(x, y): c for y, r in enumerate(lv['grid']) for x, c in enumerate(r)}; f = lambda ps: ' '.join(f'{x},{y}' for x, y in ps) or '無'
    door = next(p for p, c in at.items() if c == 'E'); aisle = flood(door, {p for p, c in at.items() if c in ',E'})
    for kind, cells, cs in tables_of(lv):
        into = [min((n for n in near(c) if n in aisle), key=lambda n: (aisle[n], n)) for c in cs]
        side = sorted({n for c in cells + cs for n in near(c) if at.get(n) in ('.', ',')})
        yield f'| {lv["id"]} | {KINDS[kind]["name"]} | {f(cells)} | {f(cs)} | {f(into)} | {f(side)} |'

if __name__ == '__main__':
    bad = 0
    if 'seats' in sys.argv: print(*(r for lv in todo() if 'tables' in lv for r in seat_rows(lv)), sep='\n'); sys.exit()
    for lv in todo():
        if sys.argv[1:] and lv['id'] not in sys.argv[1:]: continue
        e, info, _ = check(lv); bad += bool(e); print('錯' if e else '好', lv['id'], lv.get('name', ''), info, *e, sep='\n    ' if e else ' ')
    sys.exit(bool(bad))
