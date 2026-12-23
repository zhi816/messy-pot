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
MAX_ORDERS = 5  # 4 人時同時最多幾組客人（scoring.v1.json 的 maxOrders）
near = lambda p: [(p[0] + dx, p[1] + dy) for dx, dy in N4]

# ---------- 畫面：和 src/client/play/model/view.ts 的 fitView 同一套算法 ----------
TILE, TOP, WALL = .75, .52, .62; SIN, COS = math.sin(math.radians(50)), math.cos(math.radians(50))
HEAD, CHIN, DOOR = 1.0, .5, 1.0  # 坐著的客人頭頂、下巴、門的高度（公尺）
SCREENS = {'667×375': (667, 375, 1, 5, 48, 39), '667×325': (667, 325, .9, 3, 44, 36)}  # 寬、高、介面倍率、留白、食譜欄高、一格最少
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

def bubbles(sc, v, seats, wide, door=None):
    """每個座位一個固定位置：先放頭上，再左右挪、抬高一點，最後才放旁邊。回傳 [(泡泡, 尖角)] 或擠在一起的座位"""
    W, H, u, gap, rail, _ = sc; w, h = wide * u, B_H * u; floor = H - rail - 18 * u; boxes = list(hud(sc).values()) + ([door] if door else [])
    heads = []
    for x, y in seats:
        (hx, top), (_, chin) = v['at'](x, y, HEAD), v['at'](x, y, CHIN); heads.append((hx - 12 * u, top, 24 * u, chin - top))
    opts = []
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
        o = [(c, b, tip) for c, b, tip in o if b[0] >= 4 and b[0] + w <= W - 4 and b[1] >= 3 and b[1] + h <= floor and not any(hit(b, k, 2) for k in boxes) and not any(hit(b, k) for j, k in enumerate(heads) if j != i)]
        opts.append(sorted(o, key=lambda k: k[0]))
    lone = [seats[i] for i, o in enumerate(opts) if not o]
    if lone: return None, [(s, '單獨也放不下') for s in lone], heads
    order = sorted(range(len(seats)), key=lambda i: len(opts[i])); best = [1e9, None]; tries = [0]; deep = [0, None]
    def go(k, cost, got):
        if tries[0] > 60000 or cost >= best[0]: return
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
    if W > 13 or H > 8: e.append('超過 13×8')
    at = {(x, y): c for y, r in enumerate(g) for x, c in enumerate(r)}
    of = lambda s: {p for p, c in at.items() if c in s}
    e += [f'不認識 {c}' for c in set(at.values()) - KNOWN]
    edge = {p for p in at if p[0] in (0, W - 1) or p[1] in (0, H - 1)}
    e += [f'角落要是牆 {p}' for p in ((0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)) if at[p] != '#']
    e += [f'邊緣不能是 {at[p]} {p}' for p in edge if at[p] in '.,ht']
    walk = of('.,'); chef = flood(min(of('.')), walk)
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
                if not any(n in chef for p in [c, *(q for q in near(c) if q in cells)] for n in near(p)): e.append(f'座位 {c} 廚師端不到')
                d = [aisle[n] + 1 for n in near(c) if n in aisle]
                if not d: e.append(f'從門走不到椅子 {c}')
                else: far = max(far, min(d))
            if kind != 'bar' and any(n in edge for c in cells for n in near(c)): walled += len(cs)
        e += [f'椅子左右相鄰 {c}' for c in seats if (c[0] + 1, c[1]) in seats]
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
    wide = width(lv, index); shot = {}; cells = []
    for name, sc in SCREENS.items():
        v = fit(sc, W, H, stand + [tuple(p) for p in lv.get('lane', [])[:1]]); cells.append(f'{v["cell"]:.1f}')
        if v['cell'] < sc[5]: e.append(f'{name} 一格只有 {v["cell"]:.1f}px')
        dx, dy = door or lv['lane'][0]
        if door:
            (l, t), (r, b) = v['at'](dx - .5, dy, DOOR), v['at'](dx + .5, dy, 0); box = (l, max(t, 0), r - l, b - max(t, 0))
        else:
            (hx, t), (_, b) = v['at'](dx, dy, HEAD), v['at'](dx, dy, CHIN); box = (hx - 10 * sc[2], t, 20 * sc[2], b - t)
        for k, h in hud(sc).items():
            if hit(box, h): e.append(f'{name} 門被{k}擋住')
        if box[0] < 0 or box[0] + box[2] > sc[0] or box[1] < 0: e.append(f'{name} 門在畫面外 {[round(k) for k in box]}')
        got, bad, heads = bubbles(sc, v, seats, wide, box if door else None)
        e += [f'{name} 泡泡放不下 {s}：{why}' for s, why in bad]
        for s, hd in zip(seats, heads): e += [f'{name} 客人 {s} 的頭被{k}擋住' for k, h in hud(sc).items() if hit(hd, h)]
        shot[name] = dict(view=v, bubbles=got, seats=seats, heads=heads, door=box, hud=hud(sc))
    return e, f'{W}×{H}，一格 {"／".join(cells)}px，{note}，泡泡寬 {wide}，門走到最遠 {far} 格', shot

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
