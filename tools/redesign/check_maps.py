#!/usr/bin/env python3
"""巷口小館＋早安早餐店 第三版重設計草稿：地圖／幾何檢查（只用標準函式庫）。

  python3 tools/redesign/check_maps.py                          # 檢查 docs/levels/drafts/redesign/*.json
  python3 tools/redesign/check_maps.py tools/redesign/fixtures/*.json
  python3 tools/redesign/check_maps.py --json out.json [檔案…]

草稿格式對齊架構師 part3-architecture.md 第 3～5 節；規則在 tools/redesign/rules.json。
有錯誤時以非 0 結束。

命名注意：tables[].kind == "banquet" 是 4 人桌；關卡的 "banquet" 區塊是 1-6 的「辦桌」事件。
"""
import json, pathlib, sys
from collections import deque

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DRAFTS = ROOT / 'docs' / 'levels' / 'drafts' / 'redesign'
RULES = json.loads((HERE / 'rules.json').read_text(encoding='utf-8'))
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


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


class Level:
    def __init__(s, lv, rules, label=None):
        s.lv = lv; s.r = rules; s.sym = rules['symbols']
        s.id = str(lv.get('id', label or '?'))
        s.g = lv.get('grid', [])
        s.H = len(s.g); s.W = max((len(r) for r in s.g), default=0)
        s.at = {(x, y): c for y, row in enumerate(s.g) for x, c in enumerate(row)}
        s.errors = []; s.warns = []; s.notes = []
        s.table_summary = {}; s.menu_counts = []; s.unknown_for_levels_py = []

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
        # 共用欄／列上的格子算第一個包含它的畫面
        for i, (x, y, w, h) in enumerate(s.screens()):
            if x <= p[0] < x + w and y <= p[1] < y + h: return i
        return None


def find_tables(L):
    """回傳桌子清單。優先用 tables[]；沒寫時由相連的 t 自動分桌並用椅子數推桌型。"""
    lv = L.lv
    tcells = L.of(L.sym['table'])
    chairs = L.of(L.sym['chair'])
    kinds = L.r['tableKinds']
    out = []
    if lv.get('tables'):
        claimed = set()
        for i, t in enumerate(lv['tables']):
            (x, y) = t['at']; (w, h) = t.get('size', [1, 1])
            cells = [(x + a, y + b) for b in range(h) for a in range(w)]
            bad = [c for c in cells if c not in tcells]
            if bad:
                L.errors.append(f'tables[{i}] {xy((x, y))} 範圍內有不是桌面 t 的格子 {xy(bad[0])}')
            dup = [c for c in cells if c in claimed]
            if dup:
                L.errors.append(f'tables[{i}] 和另一張桌子重疊在 {xy(dup[0])}')
            claimed |= set(cells)
            out.append({'i': i, 'kind': t.get('kind'), 'cells': cells, 'size': [w, h], 'seatsDeclared': t.get('seats')})
        miss = sorted(tcells - claimed)
        if miss:
            L.errors.append(f'地圖上有 {len(miss)} 格桌面 t 不屬於任何 tables[]，例如 {xy(miss[0])}')
    else:
        rest = set(tcells)
        while rest:
            z = sorted(flood([min(rest)], rest)); rest -= set(z)
            out.append({'i': len(out), 'kind': None, 'cells': z, 'size': None, 'seatsDeclared': None, 'inferred': True})
    # 椅子歸屬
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
            guess = [k for k, v in kinds.items() if v['chairs'] == n and ([w, h] in v['sizes'] or len(t['cells']) == v['sizes'][0][0] * v['sizes'][0][1])]
            t['kind'] = guess[0] if len(guess) == 1 else None
            if t['kind'] is None:
                L.errors.append(f'桌子 {xy(t["cells"][0])}（{w}×{h}，{n} 張椅子）推不出桌型，請在 tables[] 寫 kind')
            else:
                L.notes.append(f'桌子 {xy(t["cells"][0])} 未寫 tables[]，依 {w}×{h}＋{n} 椅推定為 {t["kind"]}')
        spec = kinds.get(t['kind'])
        if t['kind'] is not None and not spec:
            L.errors.append(f'桌子 {xy(t["cells"][0])} 桌型不認識：{t["kind"]}（可用 {"、".join(kinds)}）'); spec = None
        t['seats'] = spec['seats'] if spec else 0
        if spec:
            if sorted([w, h]) != sorted(spec['sizes'][0]) and [w, h] not in spec['sizes']:
                L.errors.append(f'{t["kind"]} 桌 {xy(t["cells"][0])} 桌面 {w}×{h}，應為 {spec["sizes"]}')
            if n != spec['chairs']:
                L.errors.append(f'{t["kind"]}（{spec["seats"]} 人）桌 {xy(t["cells"][0])} 實際椅子 {n} 張，應為 {spec["chairs"]} 張')
            if t['seatsDeclared'] is not None and t['seatsDeclared'] != spec['seats']:
                L.errors.append(f'{t["kind"]} 桌 {xy(t["cells"][0])} seats 寫 {t["seatsDeclared"]}，應為 {spec["seats"]}')
    return out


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

    known = set(sym['known'])
    unknown = sorted({c for c in L.at.values() if c not in known})
    for c in unknown:
        L.errors.append(f'不認識的符號 {c!r}：' + '、'.join(xy(p) for p, k in sorted(L.at.items(), key=lambda a: (a[0][1], a[0][0])) if k == c))
    L.unknown_for_levels_py = sorted({c for c in L.at.values() if c not in set(sym['catalogKnown'])})

    # 畫面
    scr = L.screens()
    mx, my = rules['screen']['maxW'], rules['screen']['maxH']
    for i, s4 in enumerate(scr):
        if len(s4) != 4:
            L.errors.append(f'screens[{i}] 要是 [x, y, w, h]'); continue
        x, y, w, h = s4
        if w > mx or h > my:
            L.errors.append(f'畫面 {i + 1} {w}×{h} 超過單畫面 {mx}×{my} 格（667×325 每格 ≥40px）')
    covered = set()
    for s4 in scr:
        if len(s4) == 4:
            x, y, w, h = s4
            covered |= {(a, b) for a in range(x, x + w) for b in range(y, y + h)}
    missing = sorted(p for p in L.at if p not in covered)
    if missing:
        L.errors.append(f'有 {len(missing)} 格不在任何畫面裡，例如 {xy(missing[0])}')
    need = rules['splitScreenLevels'].get(L.id)
    if need and len(scr) < need and not lv.get('example'):
        L.errors.append(f'{L.id} 應分成 {need} 個畫面，screens 只有 {len(scr)} 個')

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

    # 外場純 , 連通：從大門旁的 , 出發；其他畫面從樓梯 X 旁的 , 出發
    waiting_all = L.of(sym['waiting'])
    entry = aisle | waiting_all | L.of(sym['stairs'])
    # 大門可以先經過候位格 H 或樓梯再踏上 ,
    foh_src = {n for d in doors for n in near(d) if n in entry}
    foh_src = flood(foh_src, entry) & aisle | (foh_src & aisle)
    if len(scr) > 1 or L.of(sym['stairs']):
        for xx in L.of(sym['stairs']):
            foh_src |= {n for n in near(xx) if n in aisle}
    # 兩區左右相連：內用區若沒有自己的大門，從共用出餐檯旁的 , 或跨區走道格起算
    if len(scr) > 1 and not foh_src:
        foh_src = set()
    foh_reach = flood(foh_src, aisle)
    chairs = L.of(sym['chair'])
    if chairs or aisle:
        if doors and aisle and chairs and not foh_src:
            L.report('fohPureAisle', '大門 E（或樓梯 X）旁邊沒有外場走道 ,')
        for c in sorted(chairs):
            if not any(n in foh_reach for n in near(c)):
                L.report('fohPureAisle', f'椅子 {xy(c)} 無法只走外場 , 從大門抵達')
        iso = sorted(aisle - foh_reach)
        if iso and foh_src:
            L.report('fohPureAisle', f'外場 , 有 {len(iso)} 格和大門的外場不相連，例如 {xy(iso[0])}')

    def access(cells):
        return {n for c in cells for n in near(c) if n in walk}

    def chokes(targets, sources):
        bad = []
        # 大門只有一格寬時，門內第一格本來就必經，不算「只有一條路」
        threshold = sources if len(sources) == 1 else set()
        for v in sorted(walk - threshold):
            src = sources - {v}; tgt = targets - {v}
            if not src or not tgt or not (flood(src, walk, {v}) & tgt):
                bad.append(v)
        return bad

    for t in tables:
        acc = access(t['cells'] + t['chairs'])
        if not acc:
            L.errors.append(f'桌子 {xy(t["cells"][0])} 旁邊沒有可走地板'); continue
        if not door_adj: continue
        if not (reach_all & acc):
            L.errors.append(f'大門走不到桌子 {xy(t["cells"][0])}'); continue
        bad = chokes(acc, door_adj)
        if bad:
            L.report('twoRoutesToTables', f'大門→{t["kind"]} 桌 {xy(t["cells"][0])} 只有一條路：擋住 {"、".join(xy(b) for b in bad[:4])} 其中任一格就到不了')
    for p in sorted(stations):
        acc = access([p])
        if not acc or not door_adj or not (reach_all & acc) or L.at[p] == '=':
            continue
        bad = chokes(acc, door_adj)
        if bad:
            L.report('twoRoutesToStations', f'大門→工作站 {L.at[p]} {xy(p)} 只有一條路：擋住 {"、".join(xy(b) for b in bad[:4])} 其中任一格就到不了')

    # 候位區
    seating = lv.get('seating') or {}
    mode = seating.get('mode') or rules['seatingMode'].get(L.id)
    hosting = mode == 'player'
    waiting = L.of(sym['waiting'])
    if hosting:
        if not waiting:
            L.errors.append('帶位關卡（seating.mode=player）門口要有候位區 H')
        elif doors and not any(abs(a[0] - d[0]) + abs(a[1] - d[1]) <= 2 for a in waiting for d in doors):
            L.errors.append('候位區 H 不在大門 E 附近（距離 ≤2）')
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
            acc0 = access(t['cells'] + t['chairs'])
            acc = acc0 - waiting
            if (reach_all & acc0) and not (acc and reach & acc):
                L.report('waitingOffMainAisle', f'候位區佔住主要走道：拿掉候位區 H 後到不了桌子 {xy(t["cells"][0])}')
        for p in sorted(stations):
            acc0 = access([p]); acc = acc0 - waiting
            if (reach_all & acc0) and not (acc and reach & acc):
                L.report('waitingOffMainAisle', f'候位區佔住主要走道：拿掉候位區 H 後到不了工作站 {L.at[p]} {xy(p)}')

    # seating 規則
    exp_mode = rules['seatingMode'].get(L.id)
    if seating:
        if exp_mode and seating.get('mode') != exp_mode:
            L.errors.append(f'{L.id} 的 seating.mode 應為 "{exp_mode}"，現在是 {seating.get("mode")!r}')
        if seating.get('merge') not in (False, None):
            L.errors.append('不做併桌：seating.merge 必須是 false')
        if hosting and seating.get('dirtyLocks') is not True:
            L.errors.append('帶位關卡 seating.dirtyLocks 必須是 true（髒桌不能帶位）')
        present = {t['seats'] for t in tables if t['seats']}
        for k in (seating.get('groups') or {}):
            if int(k) not in present and not (int(k) == 3 and 4 in present):
                L.errors.append(f'seating.groups 有 {k} 人組，但本關沒有坐得下的桌型（本關座位 {[s for s in sorted(present)]}）')
    elif exp_mode and not lv.get('example') and not lv.get('partial'):
        L.warns.append(f'沒有 seating 區塊（應寫 mode "{exp_mode}"）')

    # 食材箱
    crates = lv.get('crates', {})
    menu = lv.get('menu')
    for k, v in crates.items():
        if isinstance(v, list):
            if len(v) != 1: L.errors.append(f'食材箱 {k} 放了 {len(v)} 種食材 {v}，一個箱子只能放一種')
        elif not isinstance(v, str):
            L.errors.append(f'食材箱 {k} 內容格式不對：{v!r}')
    vals = [v[0] if isinstance(v, list) and v else v for v in crates.values()]
    dup = sorted({v for v in vals if isinstance(v, str) and vals.count(v) > 1})
    if dup:
        L.warns.append(f'同一種食材放在多個箱子：{"、".join(dup)}')
    for p, c in sorted(L.at.items()):
        if c.isdigit() and c not in crates:
            L.errors.append(f'食材箱 {c} {xy(p)} 沒有在 crates 定義')
    for k in crates:
        if k not in L.at.values():
            L.warns.append(f'crates 定義了 {k}，但地圖上沒有這個箱子')

    # 菜單：同時在賣 ≤ 6（飲料也算）
    cap = rules['menu']['maxSimultaneous']
    if isinstance(menu, dict):
        items = list(menu.get('items', []))
        if menu.get('max', cap) != cap:
            L.warns.append(f'menu.max 寫 {menu.get("max")}，規則是 {cap}')
        after = menu.get('swapItems')
        phases = [items] + ([list(after)] if after else [])
        if menu.get('swapAtSec') and not after:
            L.notes.append('menu.swapAtSec 有寫但沒有 swapItems，半場後品項以 items 計')
    elif isinstance(menu, list):
        phases = [[d['id'] if isinstance(d, dict) else d for d in menu]]
    else:
        phases = [sorted({r for o in lv.get('orderCycle', []) for r in o})]
        if lv.get('orderCycle'):
            L.notes.append('沒有 menu 區塊，改用 orderCycle 計數')
    for i, ph in enumerate(phases):
        if len(set(ph)) > cap:
            L.errors.append(f'{"半場後" if i else "同時"}在賣 {len(set(ph))} 樣（飲料也算），超過 {cap} 樣')
    L.menu_counts = [len(set(p)) for p in phases]

    # 禁用符號、擺放位置與文字
    fb = rules['forbidden']
    for c, why in fb['symbolsAnywhere'].items():
        if c in L.at.values():
            L.errors.append(f'地圖上有 {c}：{why}')
    for c, allowed in sym['symbolOnlyIn'].items():
        if c in L.at.values() and L.id not in allowed and not L.id.startswith('example'):
            L.report('symbolPlacement', f'符號 {c} 只能用在 {"、".join(allowed)}，但出現在 {L.id}')
    text = json.dumps({k: v for k, v in lv.items() if k != 'tables'}, ensure_ascii=False)
    for word, why in fb['textAnywhere'].items():
        if word in text:
            L.errors.append(f'草稿出現「{word}」：{why}')
    for blk, allowed in fb['blocksOnlyIn'].items():
        if blk in lv and L.id not in allowed and not L.id.startswith('example'):
            L.errors.append(f'"{blk}" 區塊只能出現在 {"、".join(allowed)}，但出現在 {L.id}')
    if 'banquet' in lv and '辦桌' not in text and L.id == '1-6':
        L.notes.append('1-6 有 banquet 區塊（辦桌事件）')
    if '辦桌' in text and L.id not in fb['banquetEventOnlyIn'] and not L.id.startswith('example'):
        L.errors.append(f'「辦桌」只能出現在 1-6，但出現在 {L.id}')
    if lv.get('mergeTables') or (lv.get('features') or {}).get('mergeTables'):
        L.errors.append('不做併桌，草稿不能開啟併桌')
    if str(lv.get('plan', 'A')).upper() == 'B':
        L.errors.append('方案 B 已刪除，草稿不能用方案 B')
    if 'curb' in lv:
        ks = L.of('k')
        for c in lv['curb'].get('cells', []):
            if tuple(c) not in ks:
                L.errors.append(f'curb.cells {xy(c)} 在地圖上不是 k')
    if 'bell' in lv:
        for c in lv['bell'].get('stall', []):
            if L.at.get(tuple(c)) != 'J':
                L.errors.append(f'bell.stall {xy(c)} 在地圖上不是 J')

    # 各關桌數／座位
    lr = rules['levelRules'].get(L.id, {})
    seats = sum(t['seats'] for t in tables)
    counts = {}
    for t in tables:
        counts[t['kind'] or '?'] = counts.get(t['kind'] or '?', 0) + 1
    L.table_summary = {'tables': len(tables), 'seats': seats, 'kinds': counts,
                       'chairTiles': sum(len(t['chairs']) for t in tables),
                       'perScreen': {}}
    for t in tables:
        si = L.screen_of(t['cells'][0])
        L.table_summary['perScreen'][str(si)] = L.table_summary['perScreen'].get(str(si), 0) + 1
    partial = bool(lv.get('partial'))
    if not partial:
        if 'minTables' in lr and len(tables) < lr['minTables']:
            L.errors.append(f'{L.id} 至少 {lr["minTables"]} 桌，現在 {len(tables)} 桌')
        if 'minSeats' in lr and seats < lr['minSeats']:
            L.errors.append(f'{L.id} 至少 {lr["minSeats"]} 位，現在 {seats} 位')
        for k, n in lr.get('kindCountsAtLeast', {}).items():
            if counts.get(k, 0) < n:
                L.errors.append(f'{L.id} 需要至少 {k}×{n}，現在 {counts.get(k, 0)}')
        if lr.get('allFourKinds'):
            miss = [k for k in ('solo', 'round', 'banquet', 'big-round') if not counts.get(k)]
            if miss:
                L.errors.append(f'{L.id} 四種桌型都要有，缺 {"、".join(miss)}')
        if lr.get('tablesOnEveryScreen') and len(scr) >= 2:
            if len([k for k in L.table_summary['perScreen'] if k != 'None']) < len(scr):
                L.errors.append(f'{L.id} 樓上樓下都要有桌子（各畫面桌數 {L.table_summary["perScreen"]}）')
    sp = [tuple(p) for p in lv.get('spawns', [])]
    if sp and (len(set(sp)) != 4 or any(p not in walk for p in sp)):
        L.warns.append('spawns 建議 4 個不同的可走地板格')
    return L


def run(files, rules=RULES):
    results = []
    for f in files:
        lv = json.loads(pathlib.Path(f).read_text(encoding='utf-8'))
        results.append((str(f), check_level(lv, rules, pathlib.Path(f).stem)))
    return results


def format_report(results):
    lines = ['# 地圖檢查報告', '']
    bad = 0
    for f, L in results:
        ok = not L.errors
        bad += not ok
        ts = L.table_summary
        tag = ('範例' if L.lv.get('example') else '草稿') + ('・局部草圖' if L.lv.get('partial') else '')
        lines.append(f'{"PASS" if ok else "FAIL"} {L.id}（{tag}）{L.W}×{L.H}，畫面 {len(L.screens())}，'
                     f'桌 {ts.get("tables", 0)} 張／{ts.get("seats", 0)} 位／椅子 {ts.get("chairTiles", 0)} 張，'
                     f'桌型 {json.dumps(ts.get("kinds", {}), ensure_ascii=False, sort_keys=True)}，同時在賣 {L.menu_counts}')
        for e in L.errors: lines.append(f'    錯：{e}')
        for w in L.warns: lines.append(f'    提醒：{w}')
        for w in L.notes: lines.append(f'    註：{w}')
        if L.unknown_for_levels_py:
            lines.append(f'    levels.py（catalog.json）不認識的符號：{" ".join(L.unknown_for_levels_py)}')
    lines.append('')
    lines.append(f'合計 {len(results)} 份，{len(results) - bad} 份通過，{bad} 份有錯')
    return '\n'.join(lines) + '\n', bad


def to_json(results):
    return [{'file': f, 'id': L.id, 'errors': L.errors, 'warnings': L.warns, 'notes': L.notes,
             'tables': L.table_summary, 'menuCounts': L.menu_counts,
             'unknownForLevelsPy': L.unknown_for_levels_py} for f, L in results]


def main(argv):
    out_json = None; args = []
    it = iter(argv)
    for a in it:
        if a == '--json': out_json = next(it)
        else: args.append(a)
    files = [pathlib.Path(a) for a in args] or sorted(DRAFTS.glob('*.json'))
    if not files:
        print(f'沒有草稿：{DRAFTS} 目前沒有 json（12 關草稿稍後放入）')
        return 0
    results = run(files)
    text, bad = format_report(results)
    print(text, end='')
    if out_json:
        pathlib.Path(out_json).write_text(json.dumps(to_json(results), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
