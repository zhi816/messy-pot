#!/usr/bin/env python3
"""檢查 classic.json 的地圖（只用標準函式庫）：python3 -I docs/levels/drafts/check.py

給 W5、W6 參考：門、走路路線、桌椅、餐檯的規則就是下面這些，正式做時搬進 levels.py 的 check。
"""
import json, pathlib, sys
from collections import deque

HERE = pathlib.Path(__file__).resolve().parent
D = json.loads((HERE / 'classic.json').read_text(encoding='utf-8'))
DATA = HERE.parent / 'data'
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
KNOWN = set('#.=CSKGFMWDPT><^v,EhtOLIYabcdef123456789')
FREE = set('#.,Eh><^v')  # 不是工作站，或不用站到旁邊
near = lambda p: [(p[0] + dx, p[1] + dy) for dx, dy in N4]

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

def check(lv):
    e = []; g = lv['grid']; H = len(g); W = len(g[0])
    if any(len(r) != W for r in g): return [f'每列長度不同 {[len(r) for r in g]}'], ''
    if W > 13 or H > 8: e.append('超過 13×8')
    px = min(667 / W, (375 - 40) / (H * .8)); lo = min(667 / W, (325 - 40) / (H * .8))
    if px < 44 or lo < 40: e.append(f'一格太小 {px:.0f}／{lo:.0f}')
    at = {(x, y): c for y, r in enumerate(g) for x, c in enumerate(r)}
    of = lambda s: {p for p, c in at.items() if c in s}
    e += [f'不認識 {c}' for c in set(at.values()) - KNOWN]
    edge = {p for p in at if p[0] in (0, W - 1) or p[1] in (0, H - 1)}
    e += [f'角落要是牆 {p}' for p in ((0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)) if at[p] != '#']
    e += [f'邊緣不能是 {at[p]} {p}' for p in edge if at[p] in '.,ht']
    walk = of('.,'); start = next(iter(of('.'))); chef = flood(start, walk)
    if of('.') - set(chef): e.append('廚房地板沒有全部連通')
    for p, c in at.items():
        if c not in FREE and not any(n in chef for n in near(p)): e.append(f'{c} {p} 廚師碰不到')
    far = 0
    if lv['service'] in ('table', 'buffet'):
        doors = of('E')
        if len(doors) != 1: return e + ['要剛好一扇門'], ''
        door = next(iter(doors))
        if door not in edge: e.append('門要在最外圈')
        aisle = flood(door, of(',') | {door}); used = set()
        tables = sorted(of('t')); chairs = of('h')
        for t in tables:
            mine = [h for h in near(t) if h in chairs]
            if len(mine) != 1: e.append(f'桌子 {t} 旁邊要剛好一張椅子，現在 {len(mine)}'); continue
            used.add(mine[0]); d = [aisle[n] + 1 for n in near(mine[0]) if n in aisle]
            if not d: e.append(f'從門走不到椅子 {mine[0]}')
            else: far = max(far, min(d))
        if chairs - used or len(tables) != len(chairs): e.append('椅子和桌子要一對一')
        late = len(lv.get('change', {}).get('opens', []))
        if len(tables) - late < 5 or int(lv['id'][-1]) >= 4 and len(tables) < 6: e.append(f'桌子太少 {len(tables)}，半場前 {len(tables) - late}')
        for b in of('abcdef'):
            if not any(n in aisle for n in near(b)): e.append(f'客人碰不到餐檯 {b}')
            if not any(at.get(n) == '.' for n in near(b)): e.append(f'餐檯 {b} 沒有廚房那一側')
    else:
        lane = on_lane(lv['lane'])
        if any(p in at for p in lane): e.append('lane 要在地圖外面')
        for p in of('P'):
            out = [n for n in near(p) if n not in at]
            hit = [lane.index(n) for n in out if n in lane]
            if not hit: e.append(f'出餐口 {p} 不在 lane 旁邊')
            else: far = max(far, min(hit))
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
        while rest: rest -= set(flood(next(iter(rest)), rest)); n += 1
        if n < 2: e.append('關上 doors 後沒有分區')
        if 'zones' in lv and n != len(lv['zones']): e.append(f'分成 {n} 區，zones 寫了 {len(lv["zones"])}')
    if not of('T') or len(of('=')) < 4: e.append('缺垃圾桶或檯面少於 4')
    return e, f'{W}×{H}，一格 {px:.0f}px，桌子 {len(of("t"))}，門走到最遠 {far} 格'

todo = D['levels'] + D['rework']
for i, lane in D['lanes'].items():
    if i[0] != '_':
        f = next(x for x in DATA.glob('*.json') if x.name != 'catalog.json' and json.loads(x.read_text(encoding='utf-8'))['id'] == i)
        lv = json.loads(f.read_text(encoding='utf-8')); todo.append({'id': i, 'service': 'counter', 'grid': lv['grid'], 'lane': lane})
bad = 0
for lv in todo:
    e, info = check(lv); bad += bool(e); print('錯' if e else '好', lv['id'], lv.get('name', ''), info, *e, sep='\n    ' if e else ' ')
sys.exit(bool(bad))
