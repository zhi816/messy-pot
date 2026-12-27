#!/usr/bin/env python3
"""檢查每關地圖的空檯面、盤子路線、牆擺的位置和擁擠的地方。

用法：python3 -I docs/levels/drafts/audit.py [關卡編號…] [--json] [--data 資料夾]
只讀 docs/levels/data/*.json，經典 12 關改讀 docs/levels/drafts/classic.json 的草案。不寫檔。
--data 只讀指定資料夾裡的正式關卡，不看草案。
「近」＝兩個工作站的站位相距 NEAR 步以內。規則見 docs/REQUIREMENTS.md「店面、檯面和盤子」。
"""
import json
import sys
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'data'
NEAR = 2
FLOOR = '.,Eh'
COOK = 'SKGFMO'
SIDES = ((0, -1), (1, 0), (0, 1), (-1, 0))


def load(data=None):
    out = {}
    for p in sorted((data or DATA).glob('[0-9]-[0-9].json')):
        d = json.loads(p.read_text(encoding='utf-8'))
        out[d['id']] = d
    if data:
        return out
    for d in json.loads((HERE / 'classic.json').read_text(encoding='utf-8'))['levels']:
        out[d['id']] = d
    return dict(sorted(out.items()))


def audit(level):
    g = level['grid']
    h, w = len(g), len(g[0])

    def at(x, y):
        return g[y][x] if 0 <= x < w and 0 <= y < h else ' '

    def walk(x, y):
        # 椅子有客人時不能踩，算路線時當成擋住
        return at(x, y) in '.,E'

    cells = [(x, y) for y in range(h) for x in range(w)]
    kitchen = {c for c in cells if at(*c) == '.'}
    use_floor = kitchen or {c for c in cells if walk(*c)}

    def stands(c, floor=None):
        return [(c[0] + a, c[1] + b) for a, b in SIDES
                if (walk(c[0] + a, c[1] + b) if floor is None else (c[0] + a, c[1] + b) in floor)]

    def far(starts):
        d = {s: 0 for s in starts}
        q = deque(starts)
        while q:
            x, y = q.popleft()
            for a, b in SIDES:
                n = (x + a, y + b)
                if n not in d and walk(*n):
                    d[n] = d[(x, y)] + 1
                    q.append(n)
        return d

    def gap(a, b):
        """兩個工作站之間最近要走幾步；走不到是 None"""
        d = far(stands(a))
        r = [d[s] for s in stands(b) if s in d]
        return min(r) if r else None

    def find(chars):
        return [c for c in cells if at(*c) in chars]

    counters = [c for c in find('=') if stands(c)]
    crates = find('123456789')
    prep, cook, sink, rack, tables = find('C') + crates, find(COOK), find('W'), find('D'), find('t')

    def close(group):
        out = []
        for c in counters:
            ds = [gap(c, s) for s in group]
            if any(v is not None and v <= NEAR for v in ds):
                out.append(c)
        return out

    def nearest(src, dst):
        """每個 src 到最近的 dst 要走幾步，取平均"""
        ds = [min([v for v in (gap(a, b) for b in dst) if v is not None], default=None) for a in src]
        ds = [v for v in ds if v is not None]
        return round(sum(ds) / len(ds), 1) if ds else None

    # 盤子裝菜在鍋爐旁或盤架旁；沒有鍋爐的菜在砧板旁
    corners = {(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)}
    walls = [c for c in find('#') if c not in corners and stands(c, kitchen)]
    inner = [c for c in walls if 0 < c[0] < w - 1 and 0 < c[1] < h - 1]

    def narrow(c):
        x, y = c
        return (not walk(x - 1, y) and not walk(x + 1, y)) or (not walk(x, y - 1) and not walk(x, y + 1))

    gate = [c for c in kitchen if any(at(c[0] + a, c[1] + b) == ',' for a, b in SIDES)]
    return {
        'id': level['id'], 'name': level['name'], 'size': [w, h],
        'buffet': level.get('service') == 'buffet',  # 自助餐的盤子是送給客人，不是拿去鍋邊
        'wash': bool(level.get('features', {}).get('wash')),
        'counters': counters,
        'prep': close(prep), 'plating': close(cook + rack), 'sink': close(sink),
        'plates': rack, 'sinks': sink,
        'platesToCook': nearest(rack, cook or prep), 'tablesToSink': nearest(tables, sink),
        'sinkToPlates': nearest(sink, rack), 'sinkToCook': nearest(sink, cook or prep),
        'wallsByKitchen': walls, 'wallsInside': inner,
        'floor': len(use_floor), 'narrow': sorted(c for c in use_floor if narrow(c)), 'gate': gate,
    }


def problems(a):
    out = []
    if len(a['counters']) < 4:
        out.append(f"空檯面只有 {len(a['counters'])} 格")
    for key, label in (('prep', '備料區'), ('plating', '裝盤區')):
        if not a[key]:
            out.append(f'{label}旁沒有空檯面')
    if a['wash'] and not a['sink']:
        out.append('水槽旁沒有空檯面')
    if a['wash'] and a['tablesToSink'] is not None and a['tablesToSink'] > 7:
        out.append(f"髒盤到水槽平均 {a['tablesToSink']} 步")
    if not a['buffet'] and a['platesToCook'] is not None and a['platesToCook'] > 4:
        out.append(f"盤架到鍋爐 {a['platesToCook']} 步")
    if len(a['wallsByKitchen']) > 2:
        out.append(f"廚房邊有 {len(a['wallsByKitchen'])} 格牆擺")
    if a['narrow']:
        out.append(f"一格寬走道 {len(a['narrow'])} 格")
    if a['floor'] < 16:
        out.append(f"廚房地板只有 {a['floor']} 格")
    return out


if __name__ == '__main__':
    args, folder = sys.argv[1:], None
    if '--data' in args:
        k = args.index('--data')
        folder = Path(args[k + 1])
        del args[k:k + 2]
    picked = [a for a in args if not a.startswith('--')]
    rows = [audit(d) for i, d in load(folder).items() if not picked or i in picked]
    if '--json' in args:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        for a in rows:
            bad = problems(a)
            print(a['id'], a['name'], '空檯面', len(a['counters']), '備料', len(a['prep']), '裝盤', len(a['plating']),
                  '水槽', len(a['sink']) if a['sinks'] else '-', '｜盤→鍋', a['platesToCook'], '桌→槽', a['tablesToSink'],
                  '槽→盤', a['sinkToPlates'], '槽→鍋', a['sinkToCook'], '｜地板', a['floor'], '牆擺', len(a['wallsByKitchen']), '內', len(a['wallsInside']),
                  '窄', len(a['narrow']), '門口', len(a['gate']), '｜', '；'.join(bad) or '好')
