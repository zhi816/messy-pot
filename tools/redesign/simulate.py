#!/usr/bin/env python3
"""巷口小館＋早安早餐店 第三版重設計草稿：1～4 人離散時間代理模擬（只用標準函式庫）。

  python3 tools/redesign/simulate.py                          # docs/levels/drafts/redesign/*.json
  python3 tools/redesign/simulate.py tools/redesign/fixtures/*.json --seeds 12
  python3 tools/redesign/simulate.py --json out.json --md out.md [檔案…]

真的在格子地圖上跑：玩家用 BFS 走路、從工作佇列貪婪挑工作、客人成組到達、有耐心、
候位、帶位選桌（小組優先坐小桌、髒桌不能坐）。固定亂數種子，多個種子取平均。
模擬不到或只簡化模擬的新玩法會在輸出標「未模擬」或「簡化」，不捏造數字。
"""
import argparse, json, math, pathlib, random, sys
from collections import deque

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DRAFTS = ROOT / 'docs' / 'levels' / 'drafts' / 'redesign'
CAT = json.loads((ROOT / 'docs' / 'levels' / 'data' / 'catalog.json').read_text(encoding='utf-8'))
CFG = json.loads((ROOT / 'docs' / 'design' / 'scoring.v1.json').read_text(encoding='utf-8'))
RECIPES = dict(CAT['recipes'])
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
WALK = {'.', ',', 'X', 'H'}
TABLE_SEATS = {'solo': 1, 'round': 2, 'banquet': 4, 'big-round': 6}
STEP_STATION = {'chop': 'C', 'boil': 'S', 'stirfry': 'K', 'grill': 'G', 'fry': 'F', 'pour': 'L', 'bake': 'O', 'bread': 'Y', 'assemble': 'M'}
DT = 0.25

DEFAULT_SIM = {
    "_說明": "模擬參數。草稿可用 \"sim\" 區塊覆寫任何一項（含 byPlayers 內的數字）。",
    "dt": DT,
    "levelSec": None,
    "walkCellsPerSec": CFG['work']['walkCellsPerSec'],
    "actionSec": CFG['work']['actionSec'],
    "chopSec": CFG['stationSec']['chop'],
    "cookSec": CFG['stationSec']['cook'],
    "assembleSec": 2.0,
    "washSec": CFG['stationSec']['wash'],
    "eatSec": CFG['table']['eatSec'],
    "hostSec": 1.5,
    "carry": 1,
    "patienceSec": 90,
    "patience1PFactor": 1.4,
    "arrivalIntervalSec": {"1": 22, "2": 13, "3": 10, "4": 8},
    "seeds": 12,
    "cleanDishes": 8,
    "lostPenalty": CFG['penalty']['customerLeft'],
    "burntPenalty": CFG['penalty']['burnt'],
    "burnAfterDoneSec": CFG['stationSec']['burnAfterDone'],
}


def near(p):
    return [(p[0] + dx, p[1] + dy) for dx, dy in N4]


class Grid:
    def __init__(s, lv):
        s.g = lv['grid']; s.H = len(s.g); s.W = len(s.g[0])
        s.at = {(x, y): c for y, r in enumerate(s.g) for x, c in enumerate(r)}
        s.walk = {p for p, c in s.at.items() if c in WALK}
        s.crates = lv.get('crates', {})
        s._dist = {}

    def stand(s, cells):
        return {n for c in cells for n in near(c) if n in s.walk}

    def dist_from(s, src):
        if src in s._dist: return s._dist[src]
        d = {src: 0}; q = deque([src])
        while q:
            c = q.popleft()
            for n in near(c):
                if n in s.walk and n not in d:
                    d[n] = d[c] + 1; q.append(n)
        s._dist[src] = d
        return d

    def dist(s, a, targets):
        d = s.dist_from(a)
        best = min((d[t] for t in targets if t in d), default=None)
        return best

    def stations(s, ch):
        return [p for p, c in s.at.items() if c == ch]

    def crate_for(s, item):
        keys = {k for k, v in s.crates.items() if (v[0] if isinstance(v, list) and v else v) == item}
        return [p for p, c in s.at.items() if c in keys]


def infer_tables(lv, grid):
    tcells = {p for p, c in grid.at.items() if c == 't'}
    chairs = {p for p, c in grid.at.items() if c == 'h'}
    out = []
    if lv.get('tables'):
        for i, t in enumerate(lv['tables']):
            x, y = t['at']; w, h = t.get('size', [1, 1])
            cells = [(x + a, y + b) for b in range(h) for a in range(w)]
            out.append({'kind': t.get('kind'), 'cells': cells})
    else:
        rest = set(tcells)
        while rest:
            st = min(rest); z = {st}; q = deque([st])
            while q:
                c = q.popleft()
                for n in near(c):
                    if n in rest and n not in z: z.add(n); q.append(n)
            rest -= z
            out.append({'kind': None, 'cells': sorted(z)})
    for i, t in enumerate(out):
        t['id'] = i
        t['chairs'] = sorted(c for c in chairs if any(n in t['cells'] for n in near(c)))
        if not t['kind']:
            n = len(t['chairs'])
            t['kind'] = {1: 'solo', 2: 'round', 4: 'banquet', 6: 'big-round'}.get(n, 'round')
        t['seats'] = TABLE_SEATS.get(t['kind'], len(t['chairs']))
        t['stand'] = grid.stand(t['cells'] + t['chairs'])
    return out


def menu_of(lv):
    m = lv.get('menu')
    recipes = dict(RECIPES); recipes.update(lv.get('recipes', {}))
    if isinstance(m, dict):
        items = list(m.get('items', []))
    elif isinstance(m, list):
        items = [d['id'] if isinstance(d, dict) else d for d in m]
        for d in m:
            if isinstance(d, dict) and 'parts' in d:
                recipes[d['id']] = d
    else:
        items = sorted({r for o in lv.get('orderCycle', []) for r in o})
    weights = (m.get('weights') if isinstance(m, dict) else None) or {}
    return items, recipes, weights


def merged_sim(lv):
    p = json.loads(json.dumps(DEFAULT_SIM))
    for k, v in (lv.get('sim') or {}).items():
        if isinstance(v, dict) and isinstance(p.get(k), dict):
            p[k].update(v)
        else:
            p[k] = v
    if p['levelSec'] is None:
        idx = str(lv.get('index', 1))
        p['levelSec'] = CFG['stages'].get(idx, {}).get('levelSec', 180)
    return p


class Group:
    _n = 0
    def __init__(s, size, t, patience, kind='normal'):
        Group._n += 1
        s.id = Group._n; s.size = size; s.arrive = t; s.patience = patience; s.maxp = patience
        s.state = 'waiting'  # waiting, seated, eating_done, left, lost
        s.table = None; s.orders = []; s.kind = kind; s.course = 0


class Sim:
    def __init__(s, lv, nplayers, seed, params):
        s.lv = lv; s.n = nplayers; s.rng = random.Random(seed); s.p = params
        s.grid = Grid(lv); s.T = params['levelSec']; s.t = 0.0
        s.items, s.recipes, s.weights = menu_of(lv)
        s.tables = infer_tables(lv, s.grid)
        for tb in s.tables:
            tb.update(state='free', group=None, dirty=0)
        seating = lv.get('seating') or {}
        s.mode = seating.get('mode') or ('player' if lv.get('id') in ('1-4', '1-5', '1-6') else 'self')
        s.dirty_locks = seating.get('dirtyLocks', True)
        groups = seating.get('groups')
        if groups:
            s.group_dist = {int(k): float(v) for k, v in groups.items()}
        elif s.tables:
            sizes = sorted({tb['seats'] for tb in s.tables})
            s.group_dist = {k: 1.0 / len(sizes) for k in sizes}
        else:
            s.group_dist = {1: 0.7, 2: 0.3}
        s.max_guests = seating.get('maxGuests')
        s.service_table = bool(s.tables) and lv.get('service', 'table' if s.tables else 'counter') != 'counter'
        s.wash = bool((lv.get('features') or {}).get('wash', s.service_table))
        s.hatches = s.grid.stations('P') or s.grid.stations('=')
        s.flags = []
        # 新玩法
        s.curb = lv.get('curb'); s.bell = lv.get('bell'); s.banquet = lv.get('banquet')
        s.curb_cells = [tuple(c) for c in (s.curb or {}).get('cells', [])] or s.grid.stations('k')
        s.stall = [tuple(c) for c in (s.bell or {}).get('stall', [])] or s.grid.stations('J')
        s.stairs = s.grid.stations('X')
        s.dumb = s.grid.stations('V')
        # 玩家
        spawns = [tuple(x) for x in lv.get('spawns', []) if tuple(x) in s.grid.walk] or sorted(s.grid.walk)
        s.players = []
        for i in range(nplayers):
            s.players.append({'id': i, 'pos': spawns[i % len(spawns)], 'busy': 0.0, 'idle': 0.0, 'task': None,
                              'hold': None, 'work': 0.0, 'move': 0.0})
        s.groups = []; s.waiting = []
        s.next_arrival = 0.0
        s.interval = float(params['arrivalIntervalSec'].get(str(nplayers), 10))
        s.patience = float(params['patienceSec']) * (params['patience1PFactor'] if nplayers == 1 and s.mode == 'player' else 1)
        s.clean = params['cleanDishes']
        s.sink_dirty = 0
        s.score = 0.0; s.done = 0; s.lost = 0; s.served_groups = 0
        s.total_customers = 0; s.total_groups = 0; s.max_concurrent = 0
        s.group_sizes = []
        s.bell_events = sorted((s.bell or {}).get('atSec', []))
        s.bell_next = 0
        s.stall_stock = {}
        s.banquet_times = sorted((s.banquet or {}).get('atSec', []))
        s.banquet_next = 0
        s.banquet_active = None
        s.cookers = {}  # station cell -> {'dish':..., 'left':..., 'done':bool, 'over':0}
        for c in s.grid.stations('S') + s.grid.stations('K') + s.grid.stations('G') + s.grid.stations('F') + s.grid.stations('O') + s.grid.stations('L'):
            s.cookers[c] = None
        s.counters = {}  # 檯面上暫放的半成品 dish id -> cell
        s.ready = []  # 做好放在出餐處的菜
        s.jobs = {}  # dish key -> progress
        s.claimed = set()
        s.lost_penalty_total = 0

    # ---------- 菜單 ----------
    def pick_dish(s):
        if not s.items: return None
        ws = [float(s.weights.get(i, 1)) for i in s.items]
        return s.rng.choices(s.items, ws)[0]

    def price(s, rid):
        rc = s.recipes.get(rid)
        if not rc: return 20
        if 'price' in rc: return rc['price']
        return sum(CFG['price']['perIngredient'] + CFG['price']['perStep'] * len(p.get('steps', [])) for p in rc.get('parts', [])) + (CFG['price']['perStep'] if rc.get('cook') else 0)

    # ---------- 到達 ----------
    def arrive(s):
        while s.next_arrival <= s.t:
            sizes = sorted(s.group_dist); ws = [s.group_dist[k] for k in sizes]
            size = s.rng.choices(sizes, ws)[0]
            present = sum(g.size for g in s.groups if g.state in ('waiting', 'seated'))
            g = Group(size, s.t, s.patience)
            if s.curb and s.curb_cells:
                g.kind = 'curb'
            s.groups.append(g); s.waiting.append(g)
            s.total_groups += 1; s.total_customers += size; s.group_sizes.append(size)
            gap = s.rng.expovariate(1.0 / s.interval)
            if s.banquet_active is not None:
                gap *= float(s.banquet.get('othersGapFactor', 1.0))
            s.next_arrival += max(1.0, gap)
            if s.max_guests and present + size > s.max_guests * 2:
                pass
        # 上課鐘：一波學生
        if s.bell and s.bell_next < len(s.bell_events) and s.t >= s.bell_events[s.bell_next] - float(s.bell.get('warnSec', 0)):
            pass
        if s.bell and s.bell_next < len(s.bell_events) and s.t >= s.bell_events[s.bell_next]:
            wave = int(s.bell.get('wave', 6))
            for _ in range(wave):
                g = Group(1, s.t, float(s.bell.get('studentPatienceSec', 20)), kind='student')
                g.orders = [s.pick_dish()]
                s.groups.append(g); s.waiting.append(g)
                s.total_groups += 1; s.total_customers += 1; s.group_sizes.append(1)
            s.bell_next += 1
        # 辦桌
        if s.banquet and s.banquet_next < len(s.banquet_times) and s.t >= s.banquet_times[s.banquet_next] and s.banquet_active is None:
            ti = s.banquet.get('table', 0)
            tb = s.tables[ti] if ti < len(s.tables) else None
            if tb and tb['state'] == 'free' and not tb['dirty']:
                g = Group(tb['seats'], s.t, s.patience * 2, kind='banquet')
                s.groups.append(g); s.total_groups += 1; s.total_customers += tb['seats']; s.group_sizes.append(tb['seats'])
                s.seat(g, tb); g.course = 0
                g.orders = [s.course_dish(0)] * tb['seats']
                s.banquet_active = g
            s.banquet_next += 1

    def course_dish(s, i):
        courses = (s.banquet or {}).get('dishes')
        if courses and i < len(courses): return courses[i]
        return s.items[min(i, len(s.items) - 1)] if s.items else None

    def seat(s, g, tb):
        tb['state'] = 'occupied'; tb['group'] = g; g.table = tb; g.state = 'seated'
        if g in s.waiting: s.waiting.remove(g)
        if not g.orders:
            g.orders = [s.pick_dish() for _ in range(g.size)]
        g.served = [False] * len(g.orders)
        g.eat_left = None
        s.jobs_for(g)

    def jobs_for(s, g):
        for i, d in enumerate(g.orders):
            key = (g.id, i, g.course)
            if key not in s.jobs:
                s.jobs[key] = {'group': g, 'dish': d, 'idx': i, 'stage': 'new', 'parts': None, 'where': None}

    def choose_table(s, g):
        cands = []
        for tb in s.tables:
            if tb['state'] != 'free': continue
            if tb['dirty'] and s.dirty_locks: continue
            if tb['seats'] < g.size: continue
            cands.append(tb)
        if not cands: return None
        # 策略：坐得下的最小桌；同大小挑離候位近的
        cands.sort(key=lambda tb: (tb['seats'], tb['id']))
        return cands[0]

    def self_seat(s):
        if s.mode == 'player':
            return
        for g in list(s.waiting):
            if g.kind == 'student':
                continue
            if not s.service_table:
                # 櫃檯／外帶：客人在窗口排隊，直接點餐
                g.state = 'seated'; g.table = None; s.waiting.remove(g)
                g.orders = [s.pick_dish() for _ in range(g.size)] if g.kind != 'curb' else [s.pick_dish() for _ in range(g.size)]
                g.served = [False] * len(g.orders); g.eat_left = None
                s.jobs_for(g)
                continue
            tb = s.choose_table(g)
            if tb: s.seat(g, tb)

    # ---------- 耐心 ----------
    def patience_tick(s, dt):
        for g in s.groups:
            if g.state == 'waiting':
                g.patience -= dt
                if g.patience <= 0:
                    g.state = 'lost'; s.lost += 1; s.waiting.remove(g)
                    s.score = max(0, s.score - s.p['lostPenalty'])
            elif g.state == 'seated' and g.kind != 'banquet':
                if not all(getattr(g, 'served', [True])):
                    g.patience -= dt * 0.5  # 入座後等菜，耐心掉比較慢
                    if g.patience <= 0:
                        g.state = 'lost'; s.lost += 1
                        if g.table: g.table['state'] = 'free'; g.table['group'] = None
                        s.score = max(0, s.score - s.p['lostPenalty'])
        present = sum(g.size for g in s.groups if g.state in ('waiting', 'seated'))
        s.max_concurrent = max(s.max_concurrent, present)

    # ---------- 工作 ----------
    def open_jobs(s):
        out = []
        for key, j in s.jobs.items():
            g = j['group']
            if g.state != 'seated': continue
            if j['stage'] in ('served', 'lost'): continue
            out.append((key, j))
        return out

    def station_for_step(s, step):
        ch = STEP_STATION.get(step, 'C')
        cells = s.grid.stations(ch)
        if not cells and ch == 'L': cells = s.grid.stations('M')
        if not cells and ch == 'M': cells = s.grid.stations('C')
        return cells

    def plan_dish(s, j):
        """把一道菜拆成步驟鏈：每個部分 取料 → 各加工步驟；最後 取容器、組合、送出。"""
        rc = s.recipes.get(j['dish']) or {'parts': [{'item': None, 'steps': []}]}
        parts = []
        for part in rc.get('parts', []):
            parts.append({'item': part.get('item'), 'steps': list(part.get('steps', [])), 'done': 0, 'got': False, 'finished': False})
        if rc.get('cook') and parts:
            parts[0]['steps'].append(rc['cook'])
        j['parts'] = parts
        j['container'] = rc.get('container', 'plate')
        j['stage'] = 'cook'

    def serve_targets(s, g):
        if g.kind == 'curb':
            return s.grid.stand(s.curb_cells)
        if g.kind == 'student':
            return s.grid.stand(s.stall)
        if g.table:
            return g.table['stand']
        return s.grid.stand(s.hatches)

    def pick_task(s, pl):
        """貪婪：先處理手上的東西，再挑最急的工作。回傳 (kind, data) 或 None。"""
        if pl['hold'] is not None:
            return ('continue', pl['hold'])
        best = None
        # 1. 帶位
        if s.mode == 'player':
            for g in s.waiting:
                if ('host', g.id) in s.claimed: continue
                tb = s.choose_table(g)
                if tb:
                    urg = 1.0 - g.patience / g.maxp
                    best = s.better(best, (3 + urg, 'host', (g, tb)))
                    break
        # 2. 收髒桌
        for tb in s.tables:
            if tb['dirty'] and tb['state'] == 'free':
                best = s.better(best, (2.5, 'bus', tb))
        # 3. 洗碗
        if s.sink_dirty > 0 and s.wash:
            best = s.better(best, (2.0, 'wash', None))
        # 4. 上課鐘：先做好放攤位
        # 5. 做菜／送菜
        for key, j in s.open_jobs():
            g = j['group']
            if key in s.claimed: continue
            urg = 1.0 - max(0.0, g.patience) / g.maxp
            if j['stage'] == 'ready':
                best = s.better(best, (4 + urg, 'deliver', (key, j)))
            elif j['stage'] in ('new', 'cook'):
                if j['stage'] == 'cook' and s.part_waiting_cook(j):
                    continue
                best = s.better(best, (1 + urg, 'cook', (key, j)))
        # 學生：攤位上有貨就不用做；沒貨時提前做
        if best is None and s.bell and s.stall:
            pass
        return None if best is None else (best[1], best[2])

    def better(s, best, cand):
        if best is None or cand[0] > best[0] + 1e-9: return cand
        return best

    def part_waiting_cook(s, j):
        # 若所有未完成部分都在爐上煮，這道菜暫時不用人
        parts = j['parts'] or []
        pend = [p for p in parts if not p['finished']]
        def cooking(p):
            ck = s.cookers.get(p.get('stove')) if p.get('onStove') else None
            return bool(ck) and not ck['done']
        return bool(pend) and all(cooking(p) for p in pend)

    def go(s, pl, targets):
        targets = [t for t in targets if t in s.grid.walk]
        if not targets: return False
        d = s.grid.dist(pl['pos'], targets)
        if d is None: return False
        # 走到最近的目標
        goal = min((t for t in targets if t in s.grid.dist_from(pl['pos'])), key=lambda t: s.grid.dist_from(pl['pos'])[t])
        travel = d / s.p['walkCellsPerSec']
        pl['pos'] = goal
        pl['busy'] = travel
        pl['move'] += travel
        return True

    def start_task(s, pl):
        task = s.pick_task(pl)
        if task is None:
            pl['idle'] += s.p['dt']
            return
        kind, data = task
        if kind == 'continue':
            s.continue_hold(pl)
            return
        if kind == 'host':
            g, tb = data
            if g.state != 'waiting': return
            hosts = s.grid.of('H') if hasattr(s.grid, 'of') else {p for p, c in s.grid.at.items() if c == 'H'}
            pl['task'] = ('host', g, tb, 'toHost')
            s.claimed.add(('host', g.id))
            if not s.go(pl, s.grid.stand(hosts) | (hosts & s.grid.walk) or [pl['pos']]):
                pl['busy'] = 0
            return
        if kind == 'bus':
            tb = data
            pl['task'] = ('bus', tb)
            tb['claimed'] = pl['id']
            s.go(pl, tb['stand'])
            return
        if kind == 'wash':
            sinks = s.grid.stations('W')
            pl['task'] = ('wash',)
            s.go(pl, s.grid.stand(sinks))
            return
        if kind == 'deliver':
            key, j = data
            s.claimed.add(key)
            pl['hold'] = ('dish', key)
            pl['task'] = ('deliver', key)
            s.go(pl, [j['where']] if j['where'] in s.grid.walk else s.grid.stand([j['where']] if j['where'] else []) or [pl['pos']])
            return
        if kind == 'cook':
            key, j = data
            if j['stage'] == 'new': s.plan_dish(j)
            s.claimed.add(key)
            pl['hold'] = ('cook', key)
            s.continue_hold(pl)
            return

    def continue_hold(s, pl):
        kind, key = pl['hold']
        if kind == 'dish':
            j = s.jobs[key]; g = j['group']
            if g.state != 'seated':
                pl['hold'] = None; s.claimed.discard(key); return
            tg = s.serve_targets(g)
            if pl['pos'] in tg:
                s.serve_one(pl, key)
            else:
                if not s.go(pl, tg):
                    pl['busy'] = s.p['actionSec']
            return
        if kind == 'dirty':
            sinks = s.grid.stations('W')
            st = s.grid.stand(sinks)
            if pl['pos'] in st or not sinks:
                s.sink_dirty += key
                pl['hold'] = None
                pl['busy'] = s.p['actionSec']
            else:
                s.go(pl, st)
            return
        if kind == 'cook':
            s.cook_step(pl, key)

    def serve_one(s, pl, key):
        j = s.jobs[key]; g = j['group']
        j['stage'] = 'served'
        g.served[j['idx']] = True
        s.done += 1
        left = max(0.0, g.patience) / g.maxp
        pr = s.price(j['dish'])
        tip = 0
        for b in CFG['tip']:
            if left > b['patienceAbove']:
                tip = pr * b['rate']; break
        s.score += pr + tip
        pl['hold'] = None
        s.claimed.discard(key)
        pl['busy'] = s.p['actionSec']
        if g.kind == 'student':
            g.state = 'left'
        if all(g.served) and g.state == 'seated':
            if g.table or g.kind == 'banquet':
                g.eat_left = s.p['eatSec']
            else:
                g.state = 'left'; s.served_groups += 1

    def collect(s, c):
        ck = s.cookers.get(c)
        if not ck: return
        part = ck['part']
        s.cookers[c] = None
        part['onStove'] = False; part['finished'] = True

    def cook_step(s, pl, key):
        j = s.jobs[key]
        g = j['group']
        if g.state != 'seated':
            pl['hold'] = None; s.claimed.discard(key); return
        parts = j['parts']
        # 先看有沒有煮好的鍋可以收
        for p in parts:
            if p.get('onStove') and s.cookers.get(p['stove']) and s.cookers[p['stove']]['done']:
                st = s.grid.stand([p['stove']])
                if pl['pos'] in st:
                    s.collect(p['stove'])
                    pl['busy'] = s.p['actionSec']
                    return
                s.go(pl, st); return
        # 下一個未完成部分
        p = next((p for p in parts if not p['finished'] and not p.get('onStove')), None)
        if p is None:
            # 全部完成：取容器、組合
            if not j.get('plated'):
                rack = 'B' if j.get('container') == 'bowl' else 'D'
                cells = s.grid.stations(rack) or s.grid.stations('D') or s.grid.stations('B')
                if j.get('container') in ('none', 'bag') and not cells:
                    cells = []
                if cells and not j.get('gotContainer'):
                    st = s.grid.stand(cells)
                    if pl['pos'] in st:
                        if s.wash and s.clean <= 0 and j.get('container') not in ('bag', 'none'):
                            # 沒有乾淨碗盤：先去洗碗
                            if s.sink_dirty > 0:
                                pl['hold'] = None; s.claimed.discard(key)
                                sinks = s.grid.stand(s.grid.stations('W'))
                                pl['task'] = ('wash',)
                                s.go(pl, sinks); return
                            pl['busy'] = 0.5; return
                        if s.wash and j.get('container') not in ('bag', 'none'):
                            s.clean -= 1
                        j['gotContainer'] = True
                        pl['busy'] = s.p['actionSec']; return
                    s.go(pl, st); return
                j['plated'] = True
            # 放到出餐處（所在格）
            j['stage'] = 'ready'
            j['where'] = pl['pos']
            pl['hold'] = None
            s.claimed.discard(key)
            pl['busy'] = s.p['assembleSec']
            return
        if not p['got']:
            cells = s.grid.crate_for(p['item']) if p['item'] else []
            if not cells:
                p['got'] = True; return
            st = s.grid.stand(cells)
            if pl['pos'] in st:
                p['got'] = True; pl['busy'] = s.p['actionSec']; return
            s.go(pl, st); return
        if p['done'] < len(p['steps']):
            step = p['steps'][p['done']]
            cells = s.station_for_step(step)
            if not cells:
                p['done'] += 1; return
            if step == 'chop' or step == 'bread' or step == 'assemble':
                st = s.grid.stand(cells)
                if pl['pos'] in st:
                    p['done'] += 1
                    pl['busy'] = s.p['chopSec'] if step == 'chop' else s.p['assembleSec']
                    return
                s.go(pl, st); return
            # 爐具：放下就走
            free = [c for c in cells if s.cookers.get(c) is None]
            if not free:
                # 爐滿：先收煮好的那鍋（可能是別道菜的），否則稍等
                done = [c for c in cells if s.cookers.get(c) and s.cookers[c]['done']]
                if done:
                    c = done[0]; st = s.grid.stand([c])
                    if pl['pos'] in st:
                        s.collect(c); pl['busy'] = s.p['actionSec']
                    else:
                        s.go(pl, st)
                    return
                pl['busy'] = 0.5
                s.claimed.discard(key); pl['hold'] = None
                return
            c = min(free, key=lambda c: (lambda d: 999 if d is None else d)(s.grid.dist(pl['pos'], s.grid.stand([c]))))
            st = s.grid.stand([c])
            if pl['pos'] in st:
                s.cookers[c] = {'part': p, 'left': s.p['cookSec'] if step != 'pour' else 4.0, 'done': False, 'over': 0.0, 'job': key}
                p['onStove'] = True; p['stove'] = c; p['done'] += 1
                pl['busy'] = s.p['actionSec']
                # 放下後放手，去做別的
                pl['hold'] = None; s.claimed.discard(key)
                return
            s.go(pl, st); return
        p['finished'] = True

    def finish_task(s, pl):
        task = pl['task']
        if pl['hold'] is not None:
            s.continue_hold(pl); return
        if not task:
            s.start_task(pl); return
        kind = task[0]
        if kind == 'host':
            _, g, tb, phase = task
            if g.state != 'waiting' or tb['state'] != 'free' or (tb['dirty'] and s.dirty_locks):
                pl['task'] = None; s.claimed.discard(('host', g.id)); return
            if phase == 'toHost':
                pl['busy'] = s.p['hostSec']
                pl['task'] = ('host', g, tb, 'toTable')
                return
            if phase == 'toTable':
                if pl.get('_atTable') == g.id:
                    s.seat(g, tb); pl['task'] = None; s.claimed.discard(('host', g.id)); return
                pl['_atTable'] = g.id
                s.go(pl, tb['stand']); return
        if kind == 'bus':
            tb = task[1]
            if tb['dirty']:
                n = tb['dirty']; tb['dirty'] = 0
                pl['hold'] = ('dirty', n)
                tb.pop('claimed', None)
                pl['task'] = None
                s.continue_hold(pl); return
            tb.pop('claimed', None); pl['task'] = None; return
        if kind == 'wash':
            if s.sink_dirty > 0:
                n = min(s.sink_dirty, 1)
                s.sink_dirty -= n; s.clean += n
                pl['busy'] = s.p['washSec']
                if s.sink_dirty == 0: pl['task'] = None
                return
            pl['task'] = None; return
        pl['task'] = None

    def eating(s, dt):
        for g in s.groups:
            if g.state == 'seated' and getattr(g, 'eat_left', None) is not None:
                g.eat_left -= dt
                if g.eat_left <= 0:
                    if g.kind == 'banquet':
                        courses = s.banquet.get('courses', ['cold', 'soup', 'main'])
                        if g.course + 1 < len(courses):
                            g.course += 1
                            g.orders = [s.course_dish(g.course)] * g.size
                            g.served = [False] * g.size
                            g.eat_left = None
                            s.jobs_for(g)
                            continue
                        s.banquet_active = None
                    g.state = 'left'; g.eat_left = None; s.served_groups += 1
                    if g.table:
                        tb = g.table
                        tb['state'] = 'free'; tb['group'] = None
                        tb['dirty'] = g.size if s.wash else 0
                        if not s.wash: tb['dirty'] = 0

    def cookers_tick(s, dt):
        for c, ck in list(s.cookers.items()):
            if not ck: continue
            if not ck['done']:
                ck['left'] -= dt
                if ck['left'] <= 0: ck['done'] = True
            else:
                ck['over'] += dt
                if ck['over'] > s.p['burnAfterDoneSec'] and not ck.get('burnt'):
                    ck['burnt'] = True
                    ck['part']['onStove'] = False
                    ck['part']['got'] = False
                    ck['part']['done'] = 0
                    ck['part']['finished'] = False
                    s.cookers[c] = None
                    s.score = max(0, s.score - s.p['burntPenalty'])

    def run(s):
        dt = s.p['dt']
        while s.t < s.T:
            s.arrive()
            s.self_seat()
            s.patience_tick(dt)
            s.eating(dt)
            s.cookers_tick(dt)
            for pl in s.players:
                if pl['busy'] > 0:
                    pl['busy'] -= dt
                    continue
                s.finish_task(pl)
            s.t += dt
        return s.result()

    def result(s):
        busy_total = s.T
        idle = [round(100.0 * pl['idle'] / busy_total, 1) for pl in s.players]
        return {
            'totalCustomers': s.total_customers,
            'totalGroups': s.total_groups,
            'avgGroupSize': (sum(s.group_sizes) / len(s.group_sizes)) if s.group_sizes else 0,
            'maxConcurrent': s.max_concurrent,
            'dishesCompleted': s.done,
            'groupsLost': s.lost,
            'groupsServed': s.served_groups,
            'idlePct': idle,
            'score': s.score,
        }


def stars_for(lv, n):
    st = lv.get('stars')
    if isinstance(st, dict) and str(n) in st:
        return list(st[str(n)]), 'stars'
    gen = (lv.get('generated') or {}).get('players', {}).get(str(n))
    if gen and gen.get('stars'):
        return list(gen['stars']), 'generated.stars'
    return None, None


def flags_for(lv, grid):
    flags = []
    lid = lv.get('id')
    if (lv.get('seating') or {}).get('mode') == 'player':
        flags.append('帶位取捨：簡化（貪婪挑坐得下的最小乾淨空桌；髒桌鎖定依 dirtyLocks）')
    if lv.get('banquet'):
        if lv['banquet'].get('dishes'):
            flags.append('辦桌：簡化（依序上 dishes 各道，整桌吃完才上下一道；othersGapFactor 放慢一般客人）')
        else:
            flags.append('辦桌：簡化（未給 banquet.dishes，各道依菜單順序取代；整桌吃完才上下一道）')
    if lv.get('curb') or 'k' in grid.at.values():
        flags.append('路邊機車：簡化（機車客在 k 旁等候，玩家把餐送到 k 旁即完成；不下車、不排隊結帳）')
    if lv.get('bell'):
        flags.append('上課鐘：簡化（到 atSec 一次湧入 wave 位學生，耐心 studentPatienceSec 預設 20 秒；尚未模擬「先做好放攤位、一次搬 carry 份」，學生餐點仍逐份現做現送）')
    if 'X' in grid.at.values():
        flags.append('樓梯：簡化（X 視為可走格，上下樓不加額外時間）')
    if 'V' in grid.at.values():
        flags.append('送菜梯 V：未模擬（玩家一律自己走樓梯／走道送）')
    if 'R' in grid.at.values() or 'U' in grid.at.values():
        flags.append('冷藏櫃 R／倉庫補貨 U：未模擬（存量與補貨不影響出餐）')
    return flags


def simulate_level(lv, seeds, players=(1, 2, 3, 4)):
    params = merged_sim(lv)
    grid = Grid(lv)
    rows = []
    for n in players:
        runs = [Sim(lv, n, 1000 + i, params).run() for i in range(seeds)]
        avg = lambda k: sum(r[k] for r in runs) / len(runs)
        idle = [sum(r['idlePct'][i] for r in runs) / len(runs) for i in range(n)]
        stars, src = stars_for(lv, n)
        score = avg('score')
        if stars:
            got = sum(score >= x for x in stars)
            rate = [sum(r['score'] >= x for r in runs) / len(runs) for x in stars]
        else:
            got = None; rate = None
        rows.append({
            'players': n,
            'totalCustomers': round(avg('totalCustomers'), 1),
            'arrivalIntervalSec': params['arrivalIntervalSec'].get(str(n)),
            'avgGroupSize': round(avg('avgGroupSize'), 2),
            'maxConcurrent': round(avg('maxConcurrent'), 1),
            'dishesCompleted': round(avg('dishesCompleted'), 1),
            'groupsLost': round(avg('groupsLost'), 2),
            'idlePct': [round(x, 1) for x in idle],
            'score': round(score, 1),
            'stars': stars,
            'starSource': src,
            'avgStar': got,
            'starRates': rate,
        })
    return {'id': lv.get('id'), 'example': bool(lv.get('example')), 'levelSec': params['levelSec'], 'seeds': seeds,
            'rows': rows, 'flags': flags_for(lv, grid)}


def fmt(results):
    out = ['# 1～4 人模擬報告', '']
    for r in results:
        tag = '（範例，非正式關卡）' if r['example'] else ''
        out.append(f'## {r["id"]}{tag}　關卡 {r["levelSec"]} 秒，{r["seeds"]} 個種子平均')
        out.append('')
        out.append('| 人數 | 客人總數 | 平均幾秒來一組 | 平均一組幾人 | 同時在場最多 | 完成份數 | 流失組數 | 各玩家空閒% | 得分 | 星線 1★/2★/3★ | 平均達星 | 各星達成率 |')
        out.append('|---|---|---|---|---|---|---|---|---|---|---|---|')
        for x in r['rows']:
            stars = '/'.join(str(v) for v in x['stars']) if x['stars'] else '未提供'
            avgstar = '—' if x['avgStar'] is None else f'{x["avgStar"]}★'
            rates = '—' if x['starRates'] is None else '/'.join(f'{v:.0%}' for v in x['starRates'])
            idle = ' / '.join(f'{v:.1f}' for v in x['idlePct'])
            out.append(f'| {x["players"]} | {x["totalCustomers"]} | {x["arrivalIntervalSec"]} | {x["avgGroupSize"]} | {x["maxConcurrent"]} | {x["dishesCompleted"]} | {x["groupsLost"]} | {idle} | {x["score"]} | {stars} | {avgstar} | {rates} |')
        one = r['rows'][0]
        if one['stars']:
            out.append('')
            out.append(f'- 單人{"可以" if one["score"] >= one["stars"][0] else "不能"}達到 1★（單人平均 {one["score"]}，1★ {one["stars"][0]}）')
            s1, s2, s3 = one['stars']
            sep = s1 < s2 < s3
            out.append(f'- 星線遞增：{"是" if sep else "否"}')
        for f in r['flags']:
            out.append(f'- {f}')
        out.append('')
    return '\n'.join(out) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='*')
    ap.add_argument('--seeds', type=int, default=None)
    ap.add_argument('--json')
    ap.add_argument('--md')
    a = ap.parse_args(argv)
    files = [pathlib.Path(f) for f in a.files] or sorted(DRAFTS.glob('*.json'))
    if not files:
        print(f'沒有草稿：{DRAFTS} 目前沒有 json（12 關草稿稍後放入）')
        return 0
    results = []
    for f in files:
        lv = json.loads(f.read_text(encoding='utf-8'))
        if lv.get('partial'):
            results.append({'id': lv.get('id'), 'example': True, 'levelSec': 0, 'seeds': 0, 'rows': [], 'flags': ['局部草圖，沒有廚房與菜單，未模擬'], 'skipped': True})
            continue
        seeds = a.seeds or merged_sim(lv)['seeds']
        results.append(simulate_level(lv, seeds))
    text = fmt([r for r in results if not r.get('skipped')] ) if any(not r.get('skipped') for r in results) else ''
    for r in results:
        if r.get('skipped'):
            text += f'\n## {r["id"]}：局部草圖，未模擬\n'
    print(text, end='')
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if a.md:
        pathlib.Path(a.md).write_text(text, encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
