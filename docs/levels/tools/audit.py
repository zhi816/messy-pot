#!/usr/bin/env python3
"""檢查每關地圖的空檯面、盤子路線、每個 `#` 的位置與 1 格寬走道。

用法：
  python3 -I docs/levels/tools/audit.py [關卡編號…] [--json] [--check] [--data 資料夾]

只用 Python 標準函式庫，不寫檔、不改任何地圖或星線。
「近」＝兩個工作站的站位相距 NEAR 步以內（沿廚師可走的 `.` 與 `,`）。
規則見 docs/REQUIREMENTS.md「店面、檯面和盤子」。
"""
import json
import sys
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'data'
NEAR = 2
COOK = 'SKGFMO'
SIDES = ((0, -1), (1, 0), (0, 1), (-1, 0))


def load(data=None):
    out = {}
    folder = Path(data) if data else DATA
    for p in sorted(folder.glob('[0-9]-[0-9].json')):
        d = json.loads(p.read_text(encoding='utf-8'))
        out[d['id']] = d
    return dict(sorted(out.items()))


def audit(level):
    g = level['grid']
    h = len(g)
    w = max((len(r) for r in g), default=0)

    def at(x, y):
        if 0 <= y < h and 0 <= x < len(g[y]):
            return g[y][x]
        return '#'

    def walk(x, y):
        # 與 src/shared/levels/parse.ts 一致：廚師可走 '.'（內場）、','（外場）與 'H'（候位區）
        return 0 <= x < w and 0 <= y < h and at(x, y) in '.,H'

    cells = [(x, y) for y in range(h) for x in range(w)]
    spawns = [(int(x), int(y)) for x, y in level.get('spawns', []) if walk(int(x), int(y))]

    # 從出生點做 BFS 找出所有廚師走得到的地板
    reachable = set()
    q = deque(spawns)
    for s in spawns:
        reachable.add(s)
    while q:
        x, y = q.popleft()
        for a, b in SIDES:
            n = (x + a, y + b)
            if n not in reachable and walk(*n):
                reachable.add(n)
                q.append(n)
    # 測試或合成關卡若未提供 spawns，退回所有可走地板
    if not spawns:
        reachable = {c for c in cells if walk(*c)}

    kitchen = {c for c in cells if at(*c) == '.'}
    use_floor = kitchen or {c for c in cells if walk(*c)}

    def stands(c, floor=None):
        pool = reachable if floor is None else floor
        return [(c[0] + a, c[1] + b) for a, b in SIDES if (c[0] + a, c[1] + b) in pool]

    def far(starts):
        d = {s: 0 for s in starts}
        dq = deque(starts)
        while dq:
            x, y = dq.popleft()
            for a, b in SIDES:
                n = (x + a, y + b)
                if n not in d and n in reachable:
                    d[n] = d[(x, y)] + 1
                    dq.append(n)
        return d

    def gap(a, b):
        """兩個工作站之間最近要走幾步；走不到是 None"""
        sa = stands(a)
        sb = stands(b)
        if not sa or not sb:
            return None
        d = far(sa)
        r = [d[s] for s in sb if s in d]
        return min(r) if r else None

    def find(chars):
        return [c for c in cells if at(*c) in chars]

    # 空檯面只算 '='；T、O、Y、L、I、S、K、G、F、M、P、C、D、W、輸送帶與自助餐檯都不算
    all_counters = find('=')
    counters = [c for c in all_counters if stands(c)]
    unreachable_counters = [c for c in all_counters if not stands(c)]

    all_plates = find('D')
    unreachable_plates = [c for c in all_plates if not stands(c)]
    all_bowls = find('B')

    all_sinks = find('W')
    unreachable_sinks = [c for c in all_sinks if not stands(c)]

    crates = find('123456789')
    prep = find('C') + crates + find('Y')
    cook = find(COOK)
    tables = find('t')

    def close(group):
        out = []
        for c in counters:
            if any((v is not None and v <= NEAR) for v in (gap(c, s) for s in group)):
                out.append(c)
        return out

    def nearest(src, dst):
        if not src or not dst:
            return None
        ds = [min([v for v in (gap(a, b) for b in dst) if v is not None], default=None) for a in src]
        ds = [v for v in ds if v is not None]
        return round(sum(ds) / len(ds), 1) if ds else None

    # 每個 '#' 的位置分類：店外（outside）、店內（inside）、緊鄰廚房（byKitchen）
    all_hashes = find('#')
    hash_set = set(all_hashes)
    edge_hashes = [c for c in all_hashes if c[0] == 0 or c[0] == w - 1 or c[1] == 0 or c[1] == h - 1]
    outside_set = set(edge_hashes)
    oq = deque(edge_hashes)
    while oq:
        x, y = oq.popleft()
        for a, b in SIDES:
            n = (x + a, y + b)
            if n in hash_set and n not in outside_set:
                outside_set.add(n)
                oq.append(n)
    # 緊鄰可走地板的邊界牆仍算緊鄰廚房／店界；只有完全不貼可走地板的才是純店外
    walls_outside = [c for c in sorted(outside_set) if not any(walk(c[0] + a, c[1] + b) for a, b in SIDES)]
    walls_inside = [c for c in all_hashes if 0 < c[0] < w - 1 and 0 < c[1] < h - 1 and c not in outside_set]
    corners = {(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)}
    walls_by_kitchen = [c for c in all_hashes if c not in corners and stands(c, kitchen)]

    def narrow(c):
        x, y = c
        return (not walk(x - 1, y) and not walk(x + 1, y)) or (not walk(x, y - 1) and not walk(x, y + 1))

    gate = [c for c in kitchen if any(at(c[0] + a, c[1] + b) == ',' for a, b in SIDES)]
    wash = bool(level.get('features', {}).get('wash'))
    # 與 src/shared/sim/kitchen.ts:413 一致：洗好的盤子在水槽與盤架都拿得到
    wash_drop = sorted(set(all_sinks + all_plates)) if wash else []
    buffet = level.get('service') == 'buffet'

    def xy_list(items):
        return [[x, y] for x, y in items]

    return {
        'id': level['id'],
        'name': level['name'],
        'size': [w, h],
        'service': level.get('service', 'counter'),
        'buffet': buffet,
        'wash': wash,
        'screens': len(level.get('screens') or []) or 1,
        'allCounters': xy_list(all_counters),
        'counters': xy_list(counters),
        'unreachableCounters': xy_list(unreachable_counters),
        'prep': xy_list(close(prep)),
        'plating': xy_list(close(cook + all_plates)),
        'sink': xy_list(close(all_sinks)),
        'plates': xy_list(all_plates),
        'unreachablePlates': xy_list(unreachable_plates),
        'sinks': xy_list(all_sinks),
        'unreachableSinks': xy_list(unreachable_sinks),
        'bowls': xy_list(all_bowls),
        'washDrop': xy_list(wash_drop),
        'platesToCook': nearest(all_plates, cook or prep),
        'tablesToSink': nearest(tables, all_sinks),
        'sinkToPlates': nearest(all_sinks, all_plates),
        'sinkToCook': nearest(all_sinks, cook or prep),
        'walls': xy_list(all_hashes),
        'wallsOutside': xy_list(walls_outside),
        'wallsInside': xy_list(walls_inside),
        'wallsByKitchen': xy_list(walls_by_kitchen),
        'floor': len(use_floor),
        'narrow': xy_list(sorted(c for c in use_floor if narrow(c))),
        'gate': xy_list(gate),
    }


def hard_errors(a):
    """一定要過的檢查：每個 =、D、W 都走得到；需要洗盤子的關要有 W 也有 D。"""
    out = []
    lid = a['id']
    for x, y in a['unreachableCounters']:
        out.append(f"{lid} 空檯面 = ({x}, {y}) 走不到")
    for x, y in a['unreachablePlates']:
        out.append(f"{lid} 盤架 D ({x}, {y}) 走不到")
    for x, y in a['unreachableSinks']:
        out.append(f"{lid} 水槽 W ({x}, {y}) 走不到")
    if a['wash'] and not a['sinks']:
        out.append(f"{lid} 需要洗盤子但沒有水槽 W")
    if a['wash'] and not a['plates']:
        out.append(f"{lid} 需要洗盤子但沒有盤架 D")
    return out


def warnings(a):
    """只列出來的已知問題（放進已知清單管控，新關卡不可新增）。"""
    out = []
    if a['wash'] and not a['sink']:
        out.append({'code': 'no-sink-counter', 'message': '水槽旁沒有空檯面'})
    if a['wash'] and a['tablesToSink'] is not None and a['tablesToSink'] > 7:
        out.append({'code': 'sink-too-far', 'message': f"髒盤到水槽平均 {a['tablesToSink']} 步"})
    return out


def advisories(a):
    """供人閱讀的完整建議（不阻擋 CI）。"""
    out = [w['message'] for w in warnings(a)]
    if len(a['counters']) < 4:
        out.append(f"空檯面只有 {len(a['counters'])} 格")
    if not a['prep']:
        out.append('備料區旁沒有空檯面')
    if not a['plating']:
        out.append('裝盤區旁沒有空檯面')
    if not a['buffet'] and a['platesToCook'] is not None and a['platesToCook'] > 4:
        out.append(f"盤架到鍋爐 {a['platesToCook']} 步")
    if len(a['wallsByKitchen']) > 2:
        out.append(f"廚房邊有 {len(a['wallsByKitchen'])} 格牆擺")
    if a['narrow']:
        out.append(f"一格寬走道 {len(a['narrow'])} 格")
    if a['floor'] < 16:
        out.append(f"廚房地板只有 {a['floor']} 格")
    return out


def main(argv):
    args = list(argv)
    folder = None
    if '--data' in args:
        k = args.index('--data')
        folder = args[k + 1]
        del args[k:k + 2]
    as_json = '--json' in args
    do_check = '--check' in args
    picked = [a for a in args if not a.startswith('--')]

    rows = [audit(d) for i, d in load(folder).items() if not picked or i in picked]
    errs = []
    for a in rows:
        a['errors'] = hard_errors(a)
        a['warnings'] = warnings(a)
        a['advisories'] = advisories(a)
        errs.extend(a['errors'])

    if as_json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        for a in rows:
            notes = a['errors'] + a['advisories']
            print(
                f"{a['id']} {a['name']} "
                f"空檯面 {len(a['counters'])} 備料 {len(a['prep'])} 裝盤 {len(a['plating'])} "
                f"水槽 {len(a['sink']) if a['sinks'] else '-'} "
                f"｜盤→鍋 {a['platesToCook']} 桌→槽 {a['tablesToSink']} "
                f"槽→盤 {a['sinkToPlates']} 槽→鍋 {a['sinkToCook']} "
                f"洗好落點 {len(a['washDrop'])} "
                f"｜畫面 {a['screens']} 地板 {a['floor']} "
                f"#外 {len(a['wallsOutside'])} #內 {len(a['wallsInside'])} #廚邊 {len(a['wallsByKitchen'])} "
                f"窄 {len(a['narrow'])} 門口 {len(a['gate'])} "
                f"｜{'；'.join(notes) or '好'}"
            )
    if do_check and errs:
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
