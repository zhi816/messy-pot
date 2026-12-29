#!/usr/bin/env python3
"""巷口小館＋早安早餐店 第三版草稿：地圖／幾何檢查（只用標準函式庫）。

  python3 tools/redesign/check_maps.py                          # docs/levels/drafts/redesign/*.json
  python3 tools/redesign/check_maps.py tools/redesign/fixtures/*.json --json out.json

規則在 tools/redesign/rules.json。有錯誤時以非 0 結束。
命名：4 人桌與 6 人桌的 kind 都是 long，桌型統計依 seats（1/2/4/6）。1-6 辦桌事件欄位是 feast。
"""
import json, pathlib, sys
from collections import deque

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DRAFTS = ROOT / 'docs' / 'levels' / 'drafts' / 'redesign'
RULES = json.loads((HERE / 'rules.json').read_text(encoding='utf-8'))
RECIPES = json.loads((HERE / 'inputs' / 'recipes-v3.json').read_text(encoding='utf-8'))['recipes']
PARAMS = json.loads((HERE / 'inputs' / 'planner-v3-params.json').read_text(encoding='utf-8'))
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
IDS = [f'{a}-{b}' for a in (1, 2) for b in range(1, 7)]


def near(p):
    return [(p[0] + dx, p[1] + dy) for dx, dy in N4]


def flood(starts, cells, blocked=frozenset()):
    seen = {s for s in starts if s in cells and s not in blocked}
    q = deque(seen)
    while q:
        c = q.popleft()
        for n in near(c):
            if n in cells and n not in seen and n not in blocked:
                seen.add(n); q.append(n)
    return seen


def components(cells):
    rest = set(cells); out = []
    while rest:
        z = flood([min(rest)], rest); out.append(z); rest -= z
    return out


def xy(p):
    return f'({p[0]},{p[1]})'


def feast_of(lv):
    """辦桌事件：正式欄位 feast；也接受舊名 banquet（只有在它是物件而且有 courses 時）。"""
    if isinstance(lv.get('feast'), dict):
        return lv['feast']
    b = lv.get('banquet')
    if isinstance(b, dict) and 'courses' in b:
        return b
    return None


class Level:
    def __init__(s, lv, rules, label=None):
        s.lv = lv; s.r = rules; s.sym = rules['symbols']
        s.id = str(lv.get('id', label or '?'))
        s.g = lv.get('grid', [])
        s.H = len(s.g); s.W = max((len(r) for r in s.g), default=0)
        s.at = {(x, y): c for y, row in enumerate(s.g) for x, c in enumerate(row)}
        s.errors = []; s.warns = []; s.notes = []
        s.table_summary = {}; s.menu_counts = []; s.unknown_for_levels_py = []
        s.tables = []

    def of(s, chars):
        chars = set(chars)
        return {p for p, c in s.at.items() if c in chars}

    def report(s, key, msg):
        sev = s.r['checks'].get(key, 'error')
        if sev == 'error': s.errors.append(msg)
        elif sev == 'warn': s.warns.append(msg)

    def screens(s):
        sc = s.lv.get('screens')
        if sc: return [tuple(v) for v in sc]
        return [(0, 0, s.W, s.H)]

    def screen_of(s, p):
        for i, s4 in enumerate(s.screens()):
            if len(s4) == 4 and s4[0] <= p[0] < s4[0] + s4[2] and s4[1] <= p[1] < s4[1] + s4[3]:
                return i
        return None


def find_tables(L):
    lv = L.lv
    tcells = L.of(L.sym['table'])
    chairs = L.of(L.sym['chair'])
    kinds = L.r['tableKinds']
    out = []
    if lv.get('tables'):
        claimed = set()
        for i, t in enumerate(lv['tables']):
            x, y = t['at']; w, h = t.get('size', [1, 1])
            cells = [(x + a, y + b) for b in range(h) for a in range(w)]
            bad = [c for c in cells if c not in tcells]
            if bad:
                L.errors.append(f'tables[{i}] {xy((x, y))} 範圍內有不是桌面 t 的格子 {xy(bad[0])}')
            if [c for c in cells if c in claimed]:
                L.errors.append(f'tables[{i}] 和另一張桌子重疊')
            claimed |= set(cells)
            out.append({'i': i, 'kind': t.get('kind'), 'cells': cells, 'seats': t.get('seats'), 'feastTable': bool(t.get('feastTable'))})
        miss = sorted(tcells - claimed)
        if miss:
            L.errors.append(f'地圖上有 {len(miss)} 格桌面 t 不屬於任何 tables[]，例如 {xy(miss[0])}')
    else:
        rest = set(tcells)
        while rest:
            z = sorted(flood([min(rest)], rest)); rest -= set(z)
            out.append({'i': len(out), 'kind': None, 'cells': z, 'seats': None, 'feastTable': False})
    for t in out:
        t['chairs'] = []
    for c in sorted(chairs):
        adj = [t for t in out if any(n in t['cells'] for n in near(c))]
        if len(adj) == 1:
            adj[0]['chairs'].append(c)
        elif len(adj) > 1:
            L.errors.append(f'椅子 {xy(c)} 同時貼著 {len(adj)} 張桌子，歸屬不明')
        else:
            L.errors.append(f'椅子 {xy(c)} 沒有貼著任何桌子')
    for t in out:
        xs = [c[0] for c in t['cells']]; ys = [c[1] for c in t['cells']]
        w = max(xs) - min(xs) + 1; h = max(ys) - min(ys) + 1
        n = len(t['chairs'])
        if t['kind'] is None:
            guess = [(k, int(sz)) for k, v in kinds.items() for sz, spec in v.items()
                     if spec['chairs'] == n and sorted([w, h]) == sorted(spec['tiles'])]
            if len(guess) == 1:
                t['kind'], t['seats'] = guess[0]
                L.notes.append(f'桌子 {xy(t["cells"][0])} 未寫 tables[]，依 {w}×{h}＋{n} 椅推定為 {t["kind"]} {t["seats"]} 人')
            else:
                L.errors.append(f'桌子 {xy(t["cells"][0])}（{w}×{h}，{n} 張椅子）推不出桌型，請在 tables[] 寫 kind 與 seats')
                t['seats'] = 0
                continue
        kind = t['kind']
        if kind not in kinds:
            L.errors.append(f'桌子 {xy(t["cells"][0])} 桌型不認識：{kind}（可用 solo、round、long）')
            t['seats'] = t['seats'] or 0
            continue
        seats = t['seats']
        if seats is None:
            opts = list(kinds[kind])
            if len(opts) == 1:
                seats = int(opts[0])
            else:
                seats = n if str(n) in kinds[kind] else None
            t['seats'] = seats
        if seats is None or str(seats) not in kinds[kind]:
            L.errors.append(f'{kind} 桌 {xy(t["cells"][0])} 的 seats {t["seats"]} 不對（{kind} 可為 {"、".join(kinds[kind])} 人）')
            t['seats'] = 0
            continue
        spec = kinds[kind][str(seats)]
        if sorted([w, h]) != sorted(spec['tiles']):
            L.errors.append(f'{seats} 人 {kind} 桌 {xy(t["cells"][0])} 桌面 {w}×{h}，應為 {spec["tiles"][0]}×{spec["tiles"][1]}')
        if n != spec['chairs']:
            L.errors.append(f'{seats} 人 {kind} 桌 {xy(t["cells"][0])} 實際椅子 {n} 張，應為 {spec["chairs"]} 張')
        if t['feastTable'] and L.id != '1-6':
            L.errors.append(f'辦桌桌只能在 1-6，出現在 {L.id}')
    return out


def menu_phases(lv):
    """回傳每個時段的品項集合。優先用 orderCycle（企劃算法：orderCycle 裡不同品項數），半場換菜用 change.orderCycle 或 menu.swapItems。"""
    if lv.get('orderCycle'):
        phases = [{r for o in lv['orderCycle'] for r in o}]
        ch = lv.get('change') or {}
        if ch.get('orderCycle'):
            phases.append({r for o in ch['orderCycle'] for r in o})
        elif isinstance(lv.get('menu'), dict) and lv['menu'].get('swapItems'):
            phases.append(set(lv['menu']['swapItems']))
        return phases
    m = lv.get('menu')
    if isinstance(m, dict):
        ph = [set(m.get('items', []))]
        if m.get('swapItems'): ph.append(set(m['swapItems']))
        return ph
    if isinstance(m, list):
        return [{d['id'] if isinstance(d, dict) else d for d in m}]
    return [set()]


def negated(text, word, markers):
    i = 0
    hits = []
    while True:
        j = text.find(word, i)
        if j < 0: break
        ctx = text[max(0, j - 8): j + len(word) + 8]
        hits.append(not any(mk in ctx for mk in markers))
        i = j + len(word)
    return hits


def seam_info(L):
    scr = L.screens()
    if len(scr) < 2 or any(len(s) != 4 for s in scr):
        return None
    a, b = scr[0], scr[1]
    both = [(x, y) for (x, y) in L.at if all(s[0] <= x < s[0] + s[2] and s[1] <= y < s[1] + s[3] for s in (a, b))]
    if not both:
        return {'shared': None, 'cells': []}
    xs = sorted({p[0] for p in both}); ys = sorted({p[1] for p in both})
    axis = f'欄 x={xs[0]}' if len(xs) == 1 else (f'列 y={ys[0]}' if len(ys) == 1 else '重疊區')
    names = {'=': '出餐檯／傳遞檯', 'X': '樓梯', '.': '走道／門口', ',': '外場走道／門口', '#': '牆', 'V': '送菜梯', '_': '店外'}
    cells = [{'at': [x, y], 'symbol': L.at[(x, y)], 'role': names.get(L.at[(x, y)], '站點 ' + L.at[(x, y)])} for x, y in sorted(both, key=lambda p: (p[1], p[0]))]
    return {'shared': axis, 'cells': cells}



def check_stock(L, lv):
    """stock.pairs 要和格子、樓層、企劃一致。"""
    lid = str(lv.get('id'))
    grid = lv.get('grid') or []
    stock_levels = (PARAMS.get('alleyStock') or {}).get('levels', [])
    def cell(p):
        x, y = p
        if 0 <= y < len(grid) and 0 <= x < len(grid[y]):
            return grid[y][x]
        return None
    if lid in ('2-1', '2-2', '2-3'):
        if any(c in 'RU' for row in grid for c in row) or lv.get('stock'):
            L.errors.append(f'{lid} 不應有 R、U 或 stock')
        return
    if lid not in stock_levels:
        if lv.get('stock'):
            L.errors.append(f'{lid} 不在 alleyStock 關卡，不應有 stock')
        return
    stock = lv.get('stock')
    if not isinstance(stock, dict):
        L.errors.append(f'{lid} 缺少 stock')
        return
    for k, v in (('start', 3), ('cap', 3), ('soloStart', 6), ('soloCap', 6), ('perBox', 3)):
        if stock.get(k) != v:
            L.errors.append(f'stock.{k} 應為 {v}，現在是 {stock.get(k)!r}')
    pairs = stock.get('pairs') or []
    stations, supplies = [], []
    for pr in pairs:
        st = tuple(pr.get('station') or ())
        su = tuple(pr.get('supply') or ())
        if len(st) != 2 or len(su) != 2:
            L.errors.append(f'stock.pairs 座標格式不對：{pr}')
            continue
        ch = cell(st)
        if ch not in ('R', 'L'):
            L.errors.append(f'stock 的 station {list(st)} 在格子上是 {ch!r}，應為 R 或 L')
        if cell(su) != 'U':
            L.errors.append(f'stock 的 supply {list(su)} 在格子上是 {cell(su)!r}，應為 U')
        if L.screen_of(st) != L.screen_of(su):
            L.errors.append(f'stock 的 {list(st)} 和對應的 U {list(su)} 不在同一樓')
        stations.append(st); supplies.append(su)
    grid_st = {(x, y) for y, row in enumerate(grid) for x, c in enumerate(row) if c in ('R', 'L')}
    grid_u = {(x, y) for y, row in enumerate(grid) for x, c in enumerate(row) if c == 'U'}
    for c in sorted(grid_st):
        n = stations.count(c)
        if n != 1:
            L.errors.append(f'{grid[c[1]][c[0]]} {list(c)} 在 stock.pairs 出現 {n} 次，應恰好一次')
    for c in sorted(grid_u):
        n = supplies.count(c)
        if n != 1:
            L.errors.append(f'U {list(c)} 在 stock.pairs 出現 {n} 次，應恰好一次')
    plan = ((PARAMS.get('levels') or {}).get(lid) or {}).get('stock') or {}
    want = sorted(pr['item'] for zone in plan.values() for pr in zone.get('pairs', []))
    got = sorted(pr.get('item') for pr in pairs)
    if want != got:
        L.errors.append(f'stock.pairs 的品項 {got} 和企劃 {want} 不一致')
    crates = lv.get('crates') or {}
    keys = sorted(crates, key=lambda k: int(k) if str(k).isdigit() else 99)
    order = [crates[k] if isinstance(crates[k], str) else (crates[k][0] if crates[k] else None) for k in keys]
    want_crates = list(((PARAMS.get('levels') or {}).get(lid) or {}).get('crates') or [])
    if want_crates and order != want_crates:
        L.errors.append(f'食材箱順序 {order} 和企劃 {want_crates} 不一致')
    if keys != [str(i + 1) for i in range(len(keys))]:
        L.errors.append(f'食材箱編號應從 1 連續編號，現在是 {keys}')


def check_level(lv, rules=RULES, label=None):
    L = Level(lv, rules, label)
    sym = rules['symbols']
    g = L.g
    if not g or not isinstance(g, list):
        L.errors.append('沒有 grid'); return L
    if any(len(r) != len(g[0]) for r in g):
        L.errors.append(f'不是矩形：每列長度不同 {[len(r) for r in g]}'); return L
    if 'size' in lv and list(lv['size']) != [L.W, L.H]:
        L.errors.append(f'size {lv["size"]} 和 grid {L.W}×{L.H} 不符')
    example = bool(lv.get('example')) or L.id.startswith('example')
    partial = bool(lv.get('partial'))

    known = set(sym['known'])
    for c in sorted({c for c in L.at.values() if c not in known}):
        L.errors.append(f'不認識的符號 {c!r}：' + '、'.join(xy(p) for p, k in sorted(L.at.items(), key=lambda a: (a[0][1], a[0][0])) if k == c))
    L.unknown_for_levels_py = sorted({c for c in L.at.values() if c not in set(sym['catalogKnown'])})

    # 畫面與每關上限
    scr = L.screens()
    limits = rules['screenLimits'].get(L.id)
    for i, s4 in enumerate(scr):
        if len(s4) != 4:
            L.errors.append(f'screens[{i}] 要是 [x, y, w, h]'); continue
        w, h = s4[2], s4[3]
        if w > rules['screen']['maxW'] or h > rules['screen']['maxH']:
            L.errors.append(f'畫面 {i + 1} {w}×{h} 超過單畫面 {rules["screen"]["maxW"]}×{rules["screen"]["maxH"]} 格')
        if limits and not example:
            lim = limits[i] if i < len(limits) else limits[-1]
            if w > lim[0] or h > lim[1]:
                L.errors.append(f'{L.id} 畫面 {i + 1} {w}×{h} 超過本關上限 {lim[0]}×{lim[1]}')
    covered = set()
    for s4 in scr:
        if len(s4) == 4:
            x, y, w, h = s4
            covered |= {(a, b) for a in range(x, x + w) for b in range(y, y + h)}
    missing = sorted(p for p in L.at if p not in covered)
    if missing:
        L.errors.append(f'有 {len(missing)} 格不在任何畫面裡，例如 {xy(missing[0])}')
    need = rules['splitScreenLevels'].get(L.id)
    if need and len(scr) < need and not example:
        L.errors.append(f'{L.id} 應分成 {need} 個畫面，screens 只有 {len(scr)} 個')
    if len(scr) >= 2:
        L.seam = seam_info(L)
        if lv.get('sharedSeam') is None and not example:
            L.warns.append('分畫面關卡建議寫 sharedSeam（共用列／欄與每格用途）')

    walk = L.of(sym['walkable'])
    aisle = L.of(sym['fohAisle'])
    doors = sorted(L.of(sym['door']))
    if not doors:
        L.errors.append('沒有客人入口 E')
    door_adj = {n for d in doors for n in near(d) if n in walk}
    if doors and not door_adj:
        L.errors.append('大門 E 旁邊沒有可走的格子')

    comps = components(walk)
    if len(comps) > 1:
        L.report('zoneConnectivity', f'可走地板分成 {len(comps)} 塊：' + '；'.join(f'{len(c)} 格，例如 {xy(min(c))}' for c in comps))
    for i, s4 in enumerate(scr):
        if len(s4) != 4: continue
        x, y, w, h = s4
        sub = {p for p in walk if x <= p[0] < x + w and y <= p[1] < y + h}
        cs = components(sub)
        if len(cs) > 1:
            L.report('zoneConnectivity', f'畫面 {i + 1} 內可走地板分成 {len(cs)} 塊：' + '；'.join(f'{len(c)} 格，例如 {xy(min(c))}' for c in cs))

    stations = L.of(sym['stations']) | {p for p, c in L.at.items() if c.isdigit()}
    reach_all = flood(door_adj, walk)
    for p in sorted(stations):
        acc = {n for n in near(p) if n in walk}
        if not acc:
            L.report('stationReachable', f'工作站 {L.at[p]} {xy(p)} 沒有人站得到')
        elif door_adj and not (reach_all & acc):
            L.report('stationReachable', f'工作站 {L.at[p]} {xy(p)} 從門口走不到')

    tables = find_tables(L)
    L.tables = tables
    chairs = L.of(sym['chair'])

    def access(cells):
        return {n for c in cells for n in near(c) if n in walk}

    # 外場純 , 連通：只對有內用座位的關卡要求；早餐窗口／路邊／攤位關卡玩家可以走出店外，沒有椅子時不檢查
    if chairs:
        waiting_all = L.of(sym['waiting'])
        entry = aisle | waiting_all | L.of(sym['stairs'])
        foh_src = {n for d in doors for n in near(d) if n in entry}
        foh_src = (flood(foh_src, entry) & aisle) | (foh_src & aisle)
        if len(scr) > 1 or L.of(sym['stairs']):
            for xx in L.of(sym['stairs']):
                foh_src |= {n for n in near(xx) if n in aisle}
        foh_reach = flood(foh_src, aisle)
        if doors and aisle and not foh_src:
            L.report('fohPureAisle', '大門 E（或樓梯 X）旁邊沒有外場走道 ,')
        for c in sorted(chairs):
            if not any(n in foh_reach for n in near(c)):
                L.report('fohPureAisle', f'椅子 {xy(c)} 無法只走外場 , 從大門抵達')
        iso = sorted(aisle - foh_reach)
        if iso and foh_src:
            L.report('fohPureAisle', f'外場 , 有 {len(iso)} 格和大門的外場不相連，例如 {xy(iso[0])}')
    elif L.id in rules.get('breakfastWalkOutLevels', []) or not aisle:
        L.notes.append('沒有內用座位：不檢查外場純 , 連通（窗口／路邊／攤位由玩家走出去送）')

    # 兩條路：桌子是錯誤、不豁免；工作站只提醒，且工作站唯一的站立格不算
    def chokes(targets, sources, exempt=frozenset()):
        bad = []
        threshold = sources if len(sources) == 1 else set()
        for v in sorted(walk - threshold - set(exempt)):
            src = sources - {v}; tgt = targets - {v}
            if not src or not tgt or not (flood(src, walk, {v}) & tgt):
                bad.append(v)
        return bad

    # 大門→桌子的兩條路只算外場走道 , 和樓梯 X，不算廚房 . 和候位區 H
    foh_walk = aisle | L.of(sym['stairs'])
    foh_door = {n for d in doors for n in near(d) if n in foh_walk}
    if not foh_door:
        # 門內第一格是候位區 H 時，從 H 旁邊的外場 , 開始
        waiting_in = {n for d in doors for n in near(d) if L.at.get(n) == 'H'}
        foh_door = {n for wq in waiting_in for n in near(wq) if n in foh_walk}
    for t in tables:
        acc_all = access(t['cells'] + t['chairs'])
        if not acc_all:
            L.errors.append(f'桌子 {xy(t["cells"][0])} 旁邊沒有可走地板'); continue
        if not door_adj: continue
        if not (reach_all & acc_all):
            L.errors.append(f'大門走不到桌子 {xy(t["cells"][0])}'); continue
        acc = acc_all & foh_walk
        if not foh_door or not acc or not (flood(foh_door, foh_walk) & acc):
            L.report('twoRoutesToTables', f'大門→{t["seats"]} 人桌 {xy(t["cells"][0])} 只走外場 , 和樓梯 X 到不了')
            continue
        bad = []
        threshold = foh_door if len(foh_door) == 1 else set()
        for v in sorted(foh_walk - threshold):
            src = foh_door - {v}; tgt = acc - {v}
            if not src or not tgt or not (flood(src, foh_walk, {v}) & tgt):
                bad.append(v)
        if bad:
            L.report('twoRoutesToTables', f'大門→{t["seats"]} 人桌 {xy(t["cells"][0])} 只走外場 , 和樓梯 X 只有一條路：擋住 {"、".join(xy(b) for b in bad[:4])} 其中任一格就到不了')
    for p in sorted(stations):
        acc = access([p])
        if not acc or not door_adj or not (reach_all & acc) or L.at[p] == '=':
            continue
        exempt = acc if len(acc) == 1 else frozenset()
        bad = chokes(acc, door_adj, exempt)
        if bad:
            if not hasattr(L, 'station_chokes'):
                L.station_chokes = {}
            L.station_chokes.setdefault(tuple(sorted(bad)), []).append(f'{L.at[p]} {xy(p)}')

    # 候位區
    seating = lv.get('seating') or {}
    mode = seating.get('mode') or rules['seatingMode'].get(L.id)
    hosting = mode == 'player'
    waiting = L.of(sym['waiting'])
    if hosting and not partial:
        if not waiting:
            L.errors.append('帶位關卡（seating.mode=player）門口要有候位區 H')
        elif doors and not any(abs(a[0] - d[0]) + abs(a[1] - d[1]) <= 2 for a in waiting for d in doors):
            L.errors.append('候位區 H 不在大門 E 附近（距離 ≤2）')
        qm = seating.get('queueMax')
        if waiting and qm is not None and len(waiting) < int(qm):
            L.errors.append(f'候位區 H 只有 {len(waiting)} 格，少於候位上限 queueMax {qm}')
        host = {tuple(p) for p in seating.get('host', [])}
        if host and host != waiting:
            L.errors.append(f'seating.host {sorted(host)} 和地圖上的 H {sorted(waiting)} 不一致')
    if waiting and door_adj:
        rest = walk - waiting
        src = door_adj - waiting
        if not src:
            src = {n for wq in waiting for n in near(wq) if n in rest}
        reach = flood(src, rest)
        for t in tables:
            acc0 = access(t['cells'] + t['chairs']); acc = acc0 - waiting
            if (reach_all & acc0) and not (acc and reach & acc):
                L.report('waitingOffMainAisle', f'候位區佔住主要走道：拿掉候位區 H 後到不了桌子 {xy(t["cells"][0])}')
        for p in sorted(stations):
            acc0 = access([p]); acc = acc0 - waiting
            if (reach_all & acc0) and not (acc and reach & acc):
                L.report('waitingOffMainAisle', f'候位區佔住主要走道：拿掉候位區 H 後到不了工作站 {L.at[p]} {xy(p)}')

    # seating
    exp_mode = rules['seatingMode'].get(L.id)
    if seating:
        if exp_mode and seating.get('mode') != exp_mode and not example:
            L.errors.append(f'{L.id} 的 seating.mode 應為 "{exp_mode}"，現在是 {seating.get("mode")!r}')
        if seating.get('merge') not in (False, None):
            L.errors.append('不做併桌：seating.merge 必須是 false')
        if hosting and seating.get('dirtyLocks') is not True:
            L.errors.append('帶位關卡 seating.dirtyLocks 必須是 true（髒桌不能帶位）')
        seat_sizes = [t['seats'] for t in tables if t['seats']]
        for k in (seating.get('groups') or {}):
            if seat_sizes and not any(sz >= int(k) for sz in seat_sizes):
                L.errors.append(f'seating.groups 有 {k} 人組，但本關沒有坐得下的桌子（座位 {sorted(set(seat_sizes))}）')
    elif exp_mode and not example and not partial:
        L.warns.append(f'沒有 seating 區塊（應寫 mode "{exp_mode}"）')

    # 菜單與 orderCycle
    phases = menu_phases(lv)
    cap = rules['menu']['maxSimultaneous']
    for i, ph in enumerate(phases):
        if len(ph) > cap:
            L.errors.append(f'{"半場後" if i else "同時"}在賣 {len(ph)} 樣（飲料也算），超過 {cap} 樣')
    L.menu_counts = [len(p) for p in phases]
    all_items = set().union(*phases) if phases else set()
    recipes = dict(RECIPES); recipes.update(lv.get('recipes', {}))
    for it in sorted(all_items):
        if it not in recipes:
            L.errors.append(f'菜單品項 {it} 沒有食譜')

    # 食材箱：一箱一種、都要用到
    crates = lv.get('crates', {})
    fridge_dishes = set(((PARAMS.get('alleyStock') or {}).get('fridgeItems') or {}).keys())
    need_items = set()
    for it in all_items:
        if it in fridge_dishes:
            continue  # 冷藏櫃供應的小菜不再有自己的食材箱
        for part in (recipes.get(it) or {}).get('parts', []):
            if part.get('item'): need_items.add(part['item'])
    crate_items = {}
    for k, v in crates.items():
        if isinstance(v, list):
            if len(v) != 1: L.errors.append(f'食材箱 {k} 放了 {len(v)} 種食材 {v}，一個箱子只能放一種')
            v = v[0] if v else None
        elif not isinstance(v, str):
            L.errors.append(f'食材箱 {k} 內容格式不對：{v!r}')
        crate_items[k] = v
    vals = list(crate_items.values())
    for v in sorted({v for v in vals if isinstance(v, str) and vals.count(v) > 1}):
        L.warns.append(f'同一種食材放在多個箱子：{v}')
    for p, c in sorted(L.at.items()):
        if c.isdigit() and c not in crates:
            L.errors.append(f'食材箱 {c} {xy(p)} 沒有在 crates 定義')
    for k in crates:
        if k not in L.at.values():
            (L.errors if RULES.get('checks', {}).get('unusedCrate', 'error') == 'error' else L.warns).append(f'crates 定義了 {k}，但地圖上沒有這個箱子（用不到的箱子）')
    if all_items and not partial:
        for k, v in sorted(crate_items.items()):
            if v and v not in need_items:
                L.report('unusedCrate', f'食材箱 {k}（{v}）沒有任何菜單用到')
        for it in sorted(need_items):
            if it not in vals:
                L.errors.append(f'菜單需要食材 {it}，但沒有食材箱放它')
        # 烹飪站是否用得到
        used_steps = set()
        drink_stations = set()
        for it in all_items:
            rc = recipes.get(it) or {}
            for part in rc.get('parts', []):
                used_steps |= set(part.get('steps', []))
                if part.get('station'): drink_stations.add(part['station'])
        step_station = {'chop': {'C'}, 'boil': {'S'}, 'stirfry': {'K'}, 'grill': {'G'}, 'fry': {'F'},
                        'bake': {'O', 'G'}, 'assemble': {'A', 'C'}, 'pour': drink_stations or {'L', 'M'}}
        useful = set()
        for st in used_steps:
            useful |= step_station.get(st, set())
        for p, c in sorted(L.at.items()):
            if c in sym['cookingStations'] and c not in useful:
                L.report('unusedCookingStation', f'烹飪站 {c} {xy(p)} 沒有任何菜單步驟用到')

    # 禁用符號、擺放與文字
    fb = rules['forbidden']
    for c, why in fb['symbolsAnywhere'].items():
        if c in L.at.values():
            L.errors.append(f'地圖上有 {c}：{why}')
    if not example:
        for c, allowed in sym['symbolOnlyIn'].items():
            if c in L.at.values() and L.id not in allowed:
                L.report('symbolPlacement', f'符號 {c} 只能用在 {"、".join(allowed)}，但出現在 {L.id}')
        for c, banned in sym.get('symbolForbiddenIn', {}).items():
            if c in L.at.values() and L.id in banned:
                L.report('symbolPlacement', f'{L.id} 不放 {c}（企劃：巷口沒有炒菜）')
    # 文字：只看說明類欄位，否定句（例如「方案 B 已刪除」「不做併桌」）不算
    text_fields = {k: v for k, v in lv.items() if k in ('name', 'teaches', 'notes', 'note', 'comment', 'comments', 'design', 'plan', 'description') or k.startswith('_')}
    text = json.dumps(text_fields, ensure_ascii=False) + ' ' + str(lv.get('plan', ''))
    for word in fb['mergeWords']:
        if any(negated(text, word, fb['negationMarkers'])) or lv.get('mergeTables'):
            L.errors.append(f'草稿出現「{word}」：不做併桌')
    for word in fb['planBWords']:
        if any(negated(text, word, fb['negationMarkers'])) or str(lv.get('plan', 'A')).upper() == 'B':
            L.errors.append(f'草稿出現「{word}」：方案 B 已刪除')
    if seating.get('merge') not in (False, None):
        pass
    feast = feast_of(lv)
    if 'banquet' in lv and feast is lv.get('banquet'):
        L.warns.append('辦桌事件用了舊欄名 banquet，正式欄名是 feast')
    if feast is not None and 'table' in feast:
        ft = feast['table']
        tl = lv.get('tables') or []
        if not isinstance(ft, int) or not (0 <= ft < len(tl)):
            L.errors.append(f'feast.table {ft} 不是 tables[] 的有效索引')
        elif tl[ft].get('seats') != 6:
            L.errors.append(f'feast.table {ft} 指向 {tl[ft].get("seats")} 人桌，必須是 6 人桌')
    if feast is not None and L.id not in fb['feastOnlyIn'] and not example:
        L.errors.append(f'辦桌事件 feast 只能在 1-6，出現在 {L.id}')
    if 'feast' in json.dumps(text_fields, ensure_ascii=False):
        pass
    if '辦桌' in text and L.id != '1-6' and not example:
        L.errors.append(f'「辦桌」只能出現在 1-6，但出現在 {L.id}')
    if 'curb' in lv and L.id != '2-3' and not example:
        L.errors.append(f'curb 只能在 2-3，出現在 {L.id}')
    if 'bell' in lv and L.id != '2-5' and not example:
        L.errors.append(f'bell 只能在 2-5，出現在 {L.id}')
    if 'curb' in lv:
        ks = L.of('k')
        for c in lv['curb'].get('cells', []):
            if tuple(c) not in ks:
                L.errors.append(f'curb.cells {xy(c)} 在地圖上不是 k')
        arc = lv['curb'].get('arcade')
        if not isinstance(arc, list) or len(arc) != 4:
            L.errors.append('2-3 缺少 curb.arcade（[x, y, w, h]）')
        else:
            ax, ay, aw, ah = arc
            if aw < 2:
                L.errors.append(f'2-3 騎樓寬度 {aw} 格，至少要 2 格')
            arc_cells = {(x, y) for y in range(ay, ay + ah) for x in range(ax, ax + aw)}
            bad_arc = [p for p in sorted(arc_cells) if p not in walk]
            if bad_arc:
                L.errors.append(f'2-3 騎樓包含不可走格：{"、".join(xy(p) for p in bad_arc[:6])}')
            # 店面到騎樓至少兩個出口（與騎樓相鄰的非騎樓可走格，算連通出口數）
            exits = {n for p in arc_cells for n in near(p) if n in walk and n not in arc_cells}
            if len(exits) < 2:
                L.errors.append(f'2-3 店面到騎樓只有 {len(exits)} 個出口，至少要 2 個')
            # k 只能從騎樓交餐，不能從店內相鄰格交
            for k in sorted(ks):
                adj_walk = {n for n in near(k) if n in walk}
                if not (adj_walk & arc_cells):
                    L.errors.append(f'2-3 機車格 k {xy(k)} 沒鄰接騎樓')
                inside_adj = adj_walk - arc_cells
                if inside_adj:
                    L.errors.append(f'2-3 機車格 k {xy(k)} 鄰接店內可走格 {"、".join(xy(p) for p in sorted(inside_adj))}，不可從店內交餐')
    if 'bell' in lv:
        b = lv['bell']
        for c in b.get('stall', []):
            if L.at.get(tuple(c)) != 'J':
                L.errors.append(f'bell.stall {xy(c)} 在地圖上不是 J')
        for c in b.get('prep', []):
            if L.at.get(tuple(c)) != sym['prep']:
                L.errors.append(f'bell.prep {xy(c)} 在地圖上不是 {sym["prep"]}')
        if not b.get('prep') and sym['prep'] not in L.at.values() and not example:
            L.warns.append('2-5 沒有備餐檯 N（bell.prep）')
        gate = b.get('gate')
        queue = [tuple(c) for c in (b.get('queue') or [])]
        if not gate or len(gate) != 2:
            L.errors.append('2-5 缺少校門口 bell.gate')
        else:
            gt = tuple(gate)
            if L.at.get(gt) != sym['door']:
                L.errors.append(f'2-5 校門口 bell.gate {xy(gt)} 在地圖上不是 E')
            if gt[0] != L.W - 1:
                L.errors.append(f'2-5 校門口 bell.gate {xy(gt)} 不在右側邊界')
        wave = b.get('wave', 10)
        need_q = max(wave) if isinstance(wave, list) else int(wave)
        if len(set(queue)) < need_q:
            L.errors.append(f'2-5 學生排隊格 bell.queue 只有 {len(set(queue))} 格，4 人波次需要至少 {need_q} 格')
        bad_q = [p for p in queue if p not in walk]
        if bad_q:
            L.errors.append(f'2-5 學生排隊格不可走：{"、".join(xy(p) for p in bad_q[:6])}')
        if gate and queue and not bad_q:
            gate_adj = {n for n in near(tuple(gate)) if n in walk}
            reach_q = flood(gate_adj, walk)
            if not set(queue).issubset(reach_q):
                L.errors.append('2-5 學生排隊格從校門口走不到')
            stall_adj = {n for c in b.get('stall', []) for n in near(tuple(c)) if n in walk}
            if not (set(queue) & stall_adj):
                L.errors.append('2-5 學生排隊格沒有接到攤位 J')
            # 學生排滿時不能擋住玩家從備餐檯 N 補貨到攤位 J 的路
            prep_adj = {n for c in b.get('prep', []) for n in near(tuple(c)) if n in walk}
            walk_free = walk - set(queue)
            if prep_adj and stall_adj:
                if not (flood(prep_adj & walk_free, walk_free) & (stall_adj & walk_free)):
                    L.errors.append('2-5 學生排隊格會擋住玩家從備餐檯補貨到攤位的路')

    # 桌數／座位
    lr = rules['levelRules'].get(L.id, {})
    seats = sum(t['seats'] or 0 for t in tables)
    counts = {}
    for t in tables:
        key = str(t['seats'])
        counts[key] = counts.get(key, 0) + 1
    per_screen = {}
    for t in tables:
        si = str(L.screen_of(t['cells'][0]))
        per_screen.setdefault(si, {})
        per_screen[si][str(t['seats'])] = per_screen[si].get(str(t['seats']), 0) + 1
    L.table_summary = {'tables': len(tables), 'seats': seats, 'bySeats': counts,
                       'chairTiles': sum(len(t['chairs']) for t in tables), 'perScreenBySeats': per_screen}
    if not partial and not example:
        if 'minTables' in lr and len(tables) < lr['minTables']:
            L.errors.append(f'{L.id} 至少 {lr["minTables"]} 桌，現在 {len(tables)} 桌')
        if 'minSeats' in lr and seats < lr['minSeats']:
            L.errors.append(f'{L.id} 至少 {lr["minSeats"]} 位，現在 {seats} 位')
        for k, n in lr.get('seatCountsAtLeast', {}).items():
            if counts.get(k, 0) < n:
                L.errors.append(f'{L.id} 需要至少 {k} 人桌×{n}，現在 {counts.get(k, 0)}')
        if lr.get('allFourSeatSizes'):
            miss = [k for k in ('1', '2', '4', '6') if not counts.get(k)]
            if miss:
                L.errors.append(f'{L.id} 四種桌型都要有，缺 {"、".join(miss)} 人桌')
        if lr.get('tablesOnEveryScreen') and len(scr) >= 2:
            if len([k for k in per_screen if k != 'None']) < len(scr):
                L.errors.append(f'{L.id} 樓上樓下都要有桌子（各畫面 {per_screen}）')
    check_stock(L, lv)
    sp = [tuple(p) for p in lv.get('spawns', [])]
    if sp and (len(set(sp)) != 4 or any(p not in walk for p in sp)):
        L.warns.append('spawns 建議 4 個不同的可走地板格')
    return L


def signature(L):
    """版面特徵：每種符號的相對位置分布，用來比較兩關是否太像。"""
    feats = {}
    for (x, y), c in L.at.items():
        feats.setdefault(c, []).append((x / max(1, L.W - 1), y / max(1, L.H - 1)))
    return feats


def similarity(a, b):
    fa, fb = signature(a), signature(b)
    keys = set(fa) | set(fb)
    inter = union = 0.0
    for k in keys:
        na, nb = len(fa.get(k, [])), len(fb.get(k, []))
        # 以符號數量比例 + 重心距離比較
        inter += min(na, nb); union += max(na, nb)
    count_sim = inter / union if union else 1
    dist = 0.0; n = 0
    for k in keys:
        if k in fa and k in fb:
            ca = (sum(p[0] for p in fa[k]) / len(fa[k]), sum(p[1] for p in fa[k]) / len(fa[k]))
            cb = (sum(p[0] for p in fb[k]) / len(fb[k]), sum(p[1] for p in fb[k]) / len(fb[k]))
            dist += abs(ca[0] - cb[0]) + abs(ca[1] - cb[1]); n += 1
        else:
            dist += 0.5; n += 1
    pos_sim = 1 - min(1.0, dist / max(1, n))
    shape = 1.0 if (a.W, a.H) == (b.W, b.H) else 0.8
    return round(count_sim * 0.5 + pos_sim * 0.5, 3) * shape


def cross_checks(results, rules=RULES):
    out = []
    by_id = {}
    for f, L in results:
        if not L.lv.get('example'):
            by_id[L.id] = L
    a, b = rules['similarity']['compareFloorMix']
    if a in by_id and b in by_id:
        ma = by_id[a].table_summary.get('perScreenBySeats'); mb = by_id[b].table_summary.get('perScreenBySeats')
        if ma == mb:
            out.append(f'{a} 與 {b} 各樓層桌型組合相同 {json.dumps(ma, ensure_ascii=False, sort_keys=True)}：1-6 應該和 1-5 不同')
    ids = [i for i in IDS if i in by_id]
    thr = rules['similarity']['warnAbove']
    for i, x in enumerate(ids):
        for y in ids[i + 1:]:
            ssim = similarity(by_id[x], by_id[y])
            if ssim >= thr:
                out.append(f'{x} 與 {y} 版面相似度 {ssim:.2f} ≥ {thr}，可能像同一間店')
    return out


def display_path(p):
    # 輸出用路徑：repo 內的檔案寫成相對 repo 根目錄的路徑
    p = pathlib.Path(p)
    try:
        return p.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        # repo 外的檔案只顯示檔名
        return p.name


def run(files, rules=RULES):
    results = []
    for f in files:
        lv = json.loads(pathlib.Path(f).read_text(encoding='utf-8'))
        results.append((display_path(f), check_level(lv, rules, pathlib.Path(f).stem)))
    return results


def format_report(results, cross=None):
    lines = ['# 地圖檢查報告', '']
    bad = 0
    for f, L in results:
        ok = not L.errors
        bad += not ok
        ts = L.table_summary
        tag = ('範例' if L.lv.get('example') else '草稿') + ('・局部草圖' if L.lv.get('partial') else '')
        lines.append(f'{"PASS" if ok else "FAIL"} {L.id}（{tag}）{L.W}×{L.H}，畫面 {len(L.screens())}，'
                     f'桌 {ts.get("tables", 0)} 張／{ts.get("seats", 0)} 位／椅子 {ts.get("chairTiles", 0)} 張，'
                     f'依人數桌數 {json.dumps(ts.get("bySeats", {}), sort_keys=True)}，同時在賣（各時段）{L.menu_counts}')
        for e in L.errors: lines.append(f'    錯：{e}')
        for w in L.warns: lines.append(f'    提醒：{w}')
        for choke, sts in getattr(L, 'station_chokes', {}).items():
            lines.append(f'    提醒：工作站瓶頸：擋住 {"、".join(xy(b) for b in choke[:6])} 其中任一格，就到不了 {len(sts)} 個工作站（{"、".join(sts)}）')
        for w in L.notes: lines.append(f'    註：{w}')
        if L.unknown_for_levels_py:
            lines.append(f'    levels.py（catalog.json）不認識的符號：{" ".join(L.unknown_for_levels_py)}')
    if cross:
        lines.append('')
        lines.append('## 跨關比較')
        for c in cross: lines.append(f'    提醒：{c}')
    lines.append('')
    lines.append(f'合計 {len(results)} 份，{len(results) - bad} 份通過，{bad} 份有錯')
    return '\n'.join(lines) + '\n', bad


def to_json(results, cross=None):
    return {'levels': [{'file': display_path(f), 'id': L.id, 'errors': L.errors, 'warnings': L.warns, 'notes': L.notes,
                        'tables': L.table_summary, 'menuCounts': L.menu_counts,
                        'unknownForLevelsPy': L.unknown_for_levels_py} for f, L in results],
            'cross': cross or []}


def main(argv):
    out_json = None; args = []
    it = iter(argv)
    for a in it:
        if a == '--json': out_json = next(it)
        else: args.append(a)
    files = [pathlib.Path(a) for a in args] or sorted(DRAFTS.glob('*.json'))
    if not files:
        print(f'沒有草稿：{display_path(DRAFTS)} 目前沒有 json（12 關草稿稍後放入）')
        return 0
    results = run(files)
    cross = cross_checks(results)
    text, bad = format_report(results, cross)
    print(text, end='')
    if out_json:
        pathlib.Path(out_json).write_text(json.dumps(to_json(results, cross), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
