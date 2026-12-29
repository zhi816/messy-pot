#!/usr/bin/env python3
"""巷口小館＋早安早餐店 第三版草稿：1～4 人離散時間代理模擬（只用標準函式庫）。

  python3 tools/redesign/simulate.py [檔案…] [--seeds 12] [--strategy smallest|random|both] [--json out.json] [--md out.md]

真的在格子地圖上跑：玩家 BFS 走路、從工作清單貪婪挑工作、客人成組到達、耐心、候位上限、
帶位選桌、髒桌鎖定、辦桌三道菜、冷藏櫃與補貨、送菜梯、機車送餐、上課鐘與搬一批、樓梯時間。
固定亂數種子、多種子平均。近似或未模擬的部分在輸出逐條標示。
時間參數取自 docs/design/scoring.v1.json 與 docs/levels/data/catalog.json（見 TIMING_SOURCES）。
"""
import argparse, json, pathlib, random, sys
from collections import deque

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DRAFTS = ROOT / 'docs' / 'levels' / 'drafts' / 'redesign'
CFG = json.loads((ROOT / 'docs' / 'design' / 'scoring.v1.json').read_text(encoding='utf-8'))
CAT = json.loads((ROOT / 'docs' / 'levels' / 'data' / 'catalog.json').read_text(encoding='utf-8'))
RX = json.loads((HERE / 'inputs' / 'recipes-v3.json').read_text(encoding='utf-8'))
RECIPES = dict(CAT['recipes']); RECIPES.update(RX['recipes'])
PLANNER = json.loads((HERE / 'inputs' / 'planner-v3-params.json').read_text(encoding='utf-8'))

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
WALK = {'.', ',', 'X', 'H'}
DT = 0.25
STEP_STATIONS = {'chop': ['C'], 'boil': ['S'], 'stirfry': ['K'], 'grill': ['G'], 'fry': ['F'],
                 'bake': ['O', 'G'], 'assemble': ['A', 'C'], 'pour': ['L', 'M']}
COOK_STEPS = {'boil', 'stirfry', 'grill', 'fry', 'bake', 'pour'}
TWO_ZONE = {'1-4', '1-5', '1-6', '2-4', '2-5', '2-6'}

TIMING_SOURCES = {
    'walkCellsPerSec': ('scoring.v1.json work.walkCellsPerSec', CFG['work']['walkCellsPerSec']),
    'actionSec': ('scoring.v1.json work.actionSec', CFG['work']['actionSec']),
    'chopSec': ('catalog.json process.chop.sec', CAT['process']['chop']['sec']),
    'cookSec': ('catalog.json process.boil/grill/…sec', CAT['process']['boil']['sec']),
    'pourSec': ('catalog.json process.pour.sec', CAT['process']['pour']['sec']),
    'washSec': ('scoring.v1.json stationSec.wash', CFG['stationSec']['wash']),
    'burnAfterDoneSec': ('scoring.v1.json stationSec.burnAfterDone', CFG['stationSec']['burnAfterDone']),
    'eatSec': ('scoring.v1.json table.eatSec', CFG['table']['eatSec']),
}


def near(p):
    return [(p[0] + dx, p[1] + dy) for dx, dy in N4]


def feast_of(lv):
    if isinstance(lv.get('feast'), dict):
        return lv['feast']
    b = lv.get('banquet')
    if isinstance(b, dict) and 'courses' in b:
        return b
    return None


class Grid:
    def __init__(s, lv, stair_extra):
        s.lv = lv
        s.g = lv['grid']; s.H = len(s.g); s.W = len(s.g[0])
        s.at = {(x, y): c for y, r in enumerate(s.g) for x, c in enumerate(r)}
        s.walk = {p for p, c in s.at.items() if c in WALK}
        s.stairs = {p for p, c in s.at.items() if c == 'X'}
        s.stair_extra = stair_extra
        s.crates = {}
        for k, v in (lv.get('crates') or {}).items():
            s.crates[k] = v[0] if isinstance(v, list) and v else v
        s._d = {}
        s.screens = [tuple(x) for x in lv.get('screens', [])]
        s.floors = len(s.screens) >= 2 and bool(s.stairs)

    def cells(s, ch):
        return sorted(p for p, c in s.at.items() if c == ch)

    def stand(s, cells):
        return {n for c in cells for n in near(c) if n in s.walk}

    def crate_cells(s, item):
        keys = {k for k, v in s.crates.items() if v == item}
        return sorted(p for p, c in s.at.items() if c in keys)

    def screen_of(s, p):
        for i, (x, y, w, h) in enumerate(s.screens):
            if x <= p[0] < x + w and y <= p[1] < y + h:
                return i
        return 0

    def dist_from(s, src):
        if src in s._d: return s._d[src]
        d = {src: 0.0}; q = deque([src])
        # Dijkstra-lite：樓梯格多花 stair_extra 秒（換算成格數）
        while q:
            c = q.popleft()
            for n in near(c):
                if n in s.walk:
                    w = 1.0 + (s.stair_extra if n in s.stairs else 0.0)
                    nd = d[c] + w
                    if n not in d or nd < d[n] - 1e-9:
                        d[n] = nd; q.append(n)
        s._d[src] = d
        return d

    def dist(s, a, targets):
        d = s.dist_from(a)
        vals = [d[t] for t in targets if t in d]
        return min(vals) if vals else None


def infer_tables(lv, grid):
    tcells = set(grid.cells('t'))
    chairs = set(grid.cells('h'))
    out = []
    if lv.get('tables'):
        for t in lv['tables']:
            x, y = t['at']; w, h = t.get('size', [1, 1])
            out.append({'kind': t.get('kind'), 'cells': [(x + a, y + b) for b in range(h) for a in range(w)],
                        'seats': t.get('seats'), 'feastTable': bool(t.get('feastTable'))})
    else:
        rest = set(tcells)
        while rest:
            st = min(rest); z = {st}; q = deque([st])
            while q:
                c = q.popleft()
                for n in near(c):
                    if n in rest and n not in z: z.add(n); q.append(n)
            rest -= z
            out.append({'kind': None, 'cells': sorted(z), 'seats': None, 'feastTable': False})
    for i, t in enumerate(out):
        t['id'] = i
        t['chairs'] = sorted(c for c in chairs if any(n in t['cells'] for n in near(c)))
        if not t['seats']:
            t['seats'] = len(t['chairs']) or 2
        t['stand'] = grid.stand(t['cells'] + t['chairs'])
        t['screen'] = grid.screen_of(t['cells'][0])
    return out


def menu_phases(lv):
    if lv.get('orderCycle'):
        first = []
        for o in lv['orderCycle']:
            for r in o:
                if r not in first: first.append(r)
        ch = lv.get('change') or {}
        if ch.get('orderCycle'):
            second = []
            for o in ch['orderCycle']:
                for r in o:
                    if r not in second: second.append(r)
            return [first, second], ch.get('atSec')
        return [first], None
    m = lv.get('menu')
    if isinstance(m, dict):
        items = list(m.get('items', []))
        if m.get('swapItems'):
            return [items, list(m['swapItems'])], m.get('swapAtSec')
        return [items], None
    if isinstance(m, list):
        return [[d['id'] if isinstance(d, dict) else d for d in m]], None
    return [[]], None


class Group:
    _n = 0
    def __init__(s, size, t, kind):
        Group._n += 1
        s.id = Group._n; s.size = size; s.arrive = t; s.kind = kind
        s.state = 'queued'  # queued, seated, left, lost
        s.table = None; s.orders = []; s.served = []; s.patience = 0.0; s.maxp = 1.0
        s.eat_left = None; s.spot = None; s.course = 0; s.course_start = 0.0; s.bonus_ok = True
        s.counted_lost = False


class Sim:
    def __init__(s, lv, nplayers, seed, strategy='smallest', efficiency=1.0):
        s.lv = lv; s.n = nplayers; s.rng = random.Random(seed * 7919 + nplayers); s.strategy = strategy
        s.eff = efficiency
        s.lid = str(lv.get('id'))
        sim = lv.get('sim') or {}
        s.walk_speed = CFG['work']['walkCellsPerSec']
        s.action = CFG['work']['actionSec']
        s.stair_extra = float(sim.get('stairExtraCells', 1.0))
        s.grid = Grid(lv, s.stair_extra if s.grid_has_stairs(lv) else 0.0)
        pl = PLANNER['levels'].get(s.lid, {})
        s.T = float(sim.get('levelSec') or pl.get('levelSec') or 180)
        s.t = 0.0
        s.phases, s.swap_at = menu_phases(lv)
        seating = lv.get('seating') or {}
        s.mode = seating.get('mode') or 'self'
        s.tables = infer_tables(lv, s.grid)
        for tb in s.tables:
            tb.update(state='free', group=None, dirty=0, reserved=None)
        s.service = lv.get('service') or pl.get('service') or ('table' if s.tables else 'counter')
        s.mix = lv.get('mix') or pl.get('mix')
        s.dirty_locks = seating.get('dirtyLocks', True) if s.mode == 'player' else True
        groups = seating.get('groups') or pl.get('party') or {}
        if groups:
            s.group_dist = {int(k): float(v) for k, v in groups.items() if float(v) > 0}
        elif s.tables:
            sizes = sorted({tb['seats'] for tb in s.tables})
            s.group_dist = {k: 1.0 / len(sizes) for k in sizes}
        else:
            s.group_dist = {1: 1.0}
        iv = sim.get('arrivalIntervalSec') or pl.get('interval')
        if isinstance(iv, list):
            s.interval = float(iv[nplayers - 1])
        elif isinstance(iv, dict):
            s.interval = float(iv.get(str(nplayers), 12))
        else:
            s.interval = float(iv or 12)
        s.patience = float(sim.get('patienceSec') or pl.get('patience') or 80)
        s.queue_pat = seating.get('queuePatience') or pl.get('queuePatience') or {'1': 1.4, 'other': 1.0}
        s.fit_bonus = float(seating.get('fitTipBonus', pl.get('fitTipBonus', 0)) or 0)
        s.queue_max = seating.get('queueMax', pl.get('queueMax'))
        s.solo_relief = nplayers == 1 and s.lid in TWO_ZONE
        stz = PLANNER.get('soloTwoZone', {})
        if s.solo_relief:
            s.interval *= float(stz.get('intervalMul', 1.2))
            s.patience *= float(stz.get('patienceMul', 1.3))
            bm = float(stz.get('bigPartyMul', 0.5))
            s.group_dist = {k: (v * bm if k >= 5 else v) for k, v in s.group_dist.items()}
        s.wash = bool((lv.get('features') or {}).get('wash', s.lid.startswith('1-') and bool(s.tables)))
        # 站點
        s.hatches = s.grid.cells('P') or s.grid.cells('=')
        s.curb = lv.get('curb') or {}
        s.curb_cells = [tuple(c) for c in s.curb.get('cells', [])] or s.grid.cells('k')
        s.curb_patience = float(s.curb.get('waitSec', pl.get('curbPatience', 45)))
        s.bell = lv.get('bell')
        s.stall = [tuple(c) for c in (s.bell or {}).get('stall', [])] or s.grid.cells('J')
        s.prep = [tuple(c) for c in (s.bell or {}).get('prep', [])] or s.grid.cells('N')
        s.rush = lv.get('rush') or pl.get('rush')
        if isinstance(s.rush, list):
            s.rush = dict(s.rush[0]) if s.rush else None
        if isinstance(s.rush, dict) and 'windowIntervalMul' not in s.rush and 'gapFactor' in s.rush:
            s.rush['windowIntervalMul'] = s.rush['gapFactor']
        s.feast = feast_of(lv)
        s.dumb = s.grid.cells('V')
        s.fridges = s.grid.cells('R')
        s.stock = s.grid.cells('U')
        s.chilled = set(lv.get('chilled') or pl.get('chilled') or [k for k, r in RECIPES.items() if isinstance(r, dict) and r.get('chilled')])
        s.fridge_cap = 4
        s.fridge = {d: s.fridge_cap for d in s.chilled} if s.fridges else {}
        # 玩家
        spawns = [tuple(x) for x in lv.get('spawns', []) if tuple(x) in s.grid.walk] or sorted(s.grid.walk)
        s.players = [{'id': i, 'pos': spawns[i % len(spawns)], 'busy': 0.0, 'idle': 0.0, 'hold': None, 'task': None,
                      'batch': []} for i in range(nplayers)]
        # 統計
        s.groups = []; s.queue = []
        s.next_arrival = 0.0
        s.total_customers = 0; s.total_groups = 0; s.group_sizes = []
        s.max_concurrent = 0; s.max_groups = 0
        s.done = 0; s.lost = 0; s.score = 0.0; s.served_groups = 0
        s.clean = 10; s.sink_dirty = 0
        s.jobs = {}
        s.claimed = set()
        s.cookers = {}
        for ch in ('S', 'K', 'G', 'F', 'O', 'L', 'M'):
            for c in s.grid.cells(ch):
                s.cookers[c] = None
        s.ready = {}  # job key -> 放置格
        s.dumb_slots = {'up': [], 'down': []}
        s.stall_stock = {}
        s.prep_stock = {}
        s.bell_times = sorted((s.bell or {}).get('atSec', []))
        s.bell_started = set(); s.bell_rung = set()
        s.feast_group = None; s.feast_done = False; s.feast_spawned = False
        s.feast_courses_served = 0
        s.arrivals_blocked = 0
        s.caps = s.compute_caps()
        s.fit_bonus_count = 0

    @staticmethod
    def grid_has_stairs(lv):
        return any('X' in r for r in lv['grid'])

    def compute_caps(s):
        seats = sum(t['seats'] for t in s.tables)
        if s.mode == 'player' or (s.tables and s.lid.startswith('1-')):
            q = s.queue_max if s.queue_max is not None else 3
            return {'kind': '桌數＋候位上限（組）', 'groups': len(s.tables) + int(q), 'queueMax': int(q),
                    'guestsUpper': seats + int(q) * 6}
        caps = {'kind': '窗口／內用／路邊', 'windowQueue': 6}
        if s.tables: caps['seats'] = seats
        if s.curb_cells: caps['curbSpots'] = len(s.curb_cells)
        if s.stall: caps['stallWaveMax'] = max((s.bell or {}).get('wave', [0])) if s.bell else 0
        return caps

    # ---------- 菜單 ----------
    def current_menu(s):
        if len(s.phases) > 1 and s.swap_at is not None and s.t >= s.swap_at:
            return s.phases[1]
        return s.phases[0]

    def pick_dish(s, allowed=None):
        items = [i for i in s.current_menu() if (allowed is None or i in allowed)]
        return s.rng.choice(items) if items else None

    def price(s, rid):
        rc = RECIPES.get(rid)
        if not rc: return 20
        parts = rc.get('parts', [])
        return sum(CFG['price']['perIngredient'] + CFG['price']['perStep'] * len(p.get('steps', [])) for p in parts) or 15

    # ---------- 到達 ----------
    def present_groups(s):
        return [g for g in s.groups if g.state in ('queued', 'seated')]

    def arrival_interval(s):
        gap = s.interval
        if s.feast_group is not None and s.feast_group.state in ('queued', 'seated'):
            gap *= float(s.feast.get('regularIntervalMulWhileActive', 1.4))
        if s.rush and s.rush.get('fromSec', 0) <= s.t < s.rush.get('toSec', 0):
            gap *= float(s.rush.get('windowIntervalMul', 1.0))
        return max(0.5, s.rng.expovariate(1.0 / gap))

    def choose_kind(s):
        if not s.mix:
            if s.tables and not s.lid.startswith('1-'):
                return 'dine'
            if s.tables:
                return 'dine'
            return 'window'
        ks = sorted(s.mix); ws = [s.mix[k] for k in ks]
        return s.rng.choices(ks, ws)[0]

    def spawn_allowed(s, size):
        if s.mode == 'player':
            q = [g for g in s.queue]
            if s.queue_max is not None and len(q) >= int(s.queue_max):
                return False
            if size >= 5:
                big = [g for g in s.present_groups() if g.size >= 5 and g.kind != 'feast']
                if big: return False
                six = [t for t in s.tables if t['seats'] >= 6]
                if six and all(t['state'] != 'free' for t in six): return False
            # 候位區已有一組全店空桌都坐不下 → 暫停
            free = [t for t in s.tables if t['state'] == 'free' and not t['dirty']]
            if any(not any(t['seats'] >= g.size for t in free) and not any(t['seats'] >= g.size for t in s.tables if t['state'] == 'free') for g in q):
                return False
            if len(s.present_groups()) >= len(s.tables) + int(s.queue_max or 3):
                return False
        else:
            queued = [g for g in s.queue if g.kind != 'student']
            if len(queued) >= 6:
                return False
        return True

    def arrive(s):
        while s.next_arrival <= s.t:
            sizes = sorted(s.group_dist); ws = [s.group_dist[k] for k in sizes]
            size = s.rng.choices(sizes, ws)[0]
            kind = s.choose_kind()
            if kind == 'window' or kind == 'curb':
                size = 1 if kind == 'window' else 1
            if not s.spawn_allowed(size if kind == 'dine' else 1):
                s.arrivals_blocked += 1
                s.next_arrival = s.t + 1.0
                break
            g = Group(size if kind == 'dine' else 1, s.t, kind)
            if kind == 'curb':
                free_spots = [c for c in s.curb_cells if c not in {x.spot for x in s.groups if x.state in ('queued', 'seated') and x.kind == 'curb'}]
                if not free_spots:
                    s.next_arrival = s.t + 1.0; s.arrivals_blocked += 1; break
                g.spot = free_spots[0]
                n_items = s.rng.choice(s.curb.get('items', [1, 2]))
                g.orders = [s.pick_dish() for _ in range(n_items)]
            elif kind == 'window':
                rush = s.rush and s.rush.get('fromSec', 0) <= s.t < s.rush.get('toSec', 0)
                n_items = 1 if rush else s.rng.choice([1, 1, 2])
                g.orders = [s.pick_dish() for _ in range(n_items)]
            pat = s.patience
            if kind == 'curb': pat = s.curb_patience * (PLANNER['soloTwoZone']['patienceMul'] if s.solo_relief else 1)
            if s.mode == 'player':
                pat *= float(s.queue_pat.get('1' if g.size == 1 else 'other', 1.0))
            g.patience = pat; g.maxp = pat
            g.served = [False] * len(g.orders)
            s.groups.append(g); s.queue.append(g)
            s.total_groups += 1; s.total_customers += g.size; s.group_sizes.append(g.size)
            s.next_arrival += s.arrival_interval()
        s.bell_tick()
        s.feast_tick()

    def bell_tick(s):
        if not s.bell: return
        cd = float(s.bell.get('countdownSec', s.bell.get('warnSec', 40)))
        for i, at in enumerate(s.bell_times):
            if i not in s.bell_started and s.t >= at - cd:
                s.bell_started.add(i)
                wave = s.bell.get('wave', 6)
                n = wave[s.n - 1] if isinstance(wave, list) else int(wave)
                items = s.bell.get('stallItems') or s.current_menu()
                for _ in range(n):
                    g = Group(1, s.t, 'student')
                    g.orders = [s.pick_dish(items)]
                    g.served = [False]
                    g.patience = at - s.t; g.maxp = max(1.0, cd); g.bell_index = i
                    s.groups.append(g); s.queue.append(g)
                    s.total_groups += 1; s.total_customers += 1; s.group_sizes.append(1)
            if i in s.bell_started and i not in s.bell_rung and s.t >= at:
                s.bell_rung.add(i)
                for g in list(s.queue):
                    if g.kind == 'student' and getattr(g, 'bell_index', None) == i:
                        g.state = 'lost'; s.lost += 1; s.queue.remove(g)
        # 學生自取
        for g in list(s.queue):
            if g.kind == 'student' and s.stall_stock.get(g.orders[0], 0) > 0:
                s.stall_stock[g.orders[0]] -= 1
                g.state = 'left'; s.queue.remove(g); s.done += 1; s.served_groups += 1
                s.score += s.price(g.orders[0])

    def feast_tick(s):
        if not s.feast or s.feast_spawned: return
        if s.t >= float(s.feast.get('atSec', 80)):
            s.feast_spawned = True
            g = Group(int(s.feast.get('size', 6)), s.t, 'feast')
            cp = float(s.feast.get('coursePatience', 70))
            if s.solo_relief: cp = float(PLANNER['soloTwoZone'].get('banquetCoursePatience', 90))
            g.patience = cp; g.maxp = cp; g.course = 0
            s.groups.append(g); s.queue.append(g)
            s.total_groups += 1; s.total_customers += g.size; s.group_sizes.append(g.size)

    def feast_course_dish(s, i):
        courses = s.feast.get('courses', [])
        d = courses[i][0]
        if d == 'main':
            after = s.swap_at is not None and s.t >= s.swap_at
            return s.feast.get('mainAfterChange' if after else 'mainBeforeChange', s.feast.get('mainBeforeChange'))
        return d

    # ---------- 入座 ----------
    def fitting_tables(s, g):
        out = []
        for tb in s.tables:
            if tb['state'] != 'free' or tb['reserved'] is not None: continue
            if tb['dirty'] and s.dirty_locks: continue
            if tb['seats'] < g.size: continue
            if g.kind == 'feast' and tb['seats'] < 6: continue
            out.append(tb)
        return out

    def choose_table(s, g):
        c = s.fitting_tables(g)
        if not c: return None
        if s.strategy == 'random':
            return s.rng.choice(c)
        c.sort(key=lambda tb: (tb['seats'], tb['id']))
        return c[0]

    def seat(s, g, tb):
        tb['state'] = 'occupied'; tb['group'] = g; tb['reserved'] = None
        g.table = tb; g.state = 'seated'
        if g in s.queue: s.queue.remove(g)
        if g.kind == 'feast':
            s.feast_group = g
            n = s.feast['courses'][0][1]
            g.orders = [s.feast_course_dish(0)] * n
            g.course_start = s.t
        elif not g.orders:
            g.orders = [s.pick_dish() for _ in range(g.size)]
        g.served = [False] * len(g.orders)
        g.eat_left = None
        if s.fit_bonus and tb['seats'] - g.size <= 1 and g.kind != 'feast':
            g.fit = True; s.fit_bonus_count += 1
        s.jobs_for(g)

    def jobs_for(s, g):
        for i, d in enumerate(g.orders):
            key = (g.id, g.course, i)
            if key not in s.jobs:
                s.jobs[key] = {'key': key, 'group': g, 'dish': d, 'idx': i, 'stage': 'new', 'parts': None}

    def seating_tick(s):
        # 1 人組自動坐最近的空 1 人座（帶位關卡）
        if s.mode == 'player':
            for g in list(s.queue):
                if g.size == 1 and g.kind != 'feast':
                    solos = [t for t in s.fitting_tables(g) if t['seats'] == 1]
                    if solos:
                        s.seat(g, solos[0])
            return
        for g in list(s.queue):
            if g.kind in ('student',):
                continue
            if g.kind in ('window', 'curb'):
                g.state = 'seated'; s.queue.remove(g); s.jobs_for(g); continue
            cands = [t for t in s.tables if t['state'] == 'free' and not t['dirty'] and t['seats'] >= g.size]
            if cands:
                cands.sort(key=lambda t: (t['seats'], t['id']))
                s.seat(g, cands[0])
            elif not s.tables:
                g.state = 'seated'; s.queue.remove(g); s.jobs_for(g)

    # ---------- 耐心 ----------
    def patience_tick(s, dt):
        for g in s.groups:
            if g.kind == 'student':
                continue
            if g.state == 'queued':
                g.patience -= dt
                if g.patience <= 0:
                    g.state = 'lost'; s.lost += 1
                    if g in s.queue: s.queue.remove(g)
                    s.score = max(0.0, s.score - CFG['penalty']['customerLeft'])
            elif g.state == 'seated' and g.kind in ('dine', 'window', 'curb', 'feast'):
                if g.kind == 'feast':
                    if not all(g.served) and g.eat_left is None:
                        g.patience -= dt
                        if g.patience <= 0:
                            g.bonus_ok = False
                            g.patience = g.maxp  # 這一道超時：失去整桌獎勵，但仍繼續
                    continue
                if g.orders and not all(g.served) and g.eat_left is None:
                    g.patience -= dt * (1.0 if g.kind in ('window', 'curb') else 0.5)
                    if g.patience <= 0:
                        g.state = 'lost'; s.lost += 1
                        if g.table:
                            tb = g.table; tb['state'] = 'free'; tb['group'] = None
                            tb['dirty'] = sum(1 for x in g.served if x) if s.wash else 0
                        for k, j in s.jobs.items():
                            if j['group'] is g and j['stage'] != 'served':
                                j['stage'] = 'lost'
                        s.score = max(0.0, s.score - CFG['penalty']['customerLeft'])
        present = [g for g in s.groups if g.state in ('queued', 'seated')]
        s.max_concurrent = max(s.max_concurrent, sum(g.size for g in present))
        s.max_groups = max(s.max_groups, len(present))

    # ---------- 工作 ----------
    def open_jobs(s):
        return [(k, j) for k, j in s.jobs.items() if j['group'] is not None and j['group'].state == 'seated' and j['stage'] not in ('served', 'lost')]

    def part_blocked(s, j):
        parts = j['parts'] or []
        pend = [p for p in parts if not p['finished']]
        if not pend: return False
        def cooking(p):
            ck = s.cookers.get(p.get('stove')) if p.get('onStove') else None
            return bool(ck) and not ck['done']
        return all(cooking(p) for p in pend)

    def stations_for(s, step, part):
        if step == 'pour' and part.get('station'):
            cells = s.grid.cells(part['station'])
            if cells: return cells
        for ch in STEP_STATIONS.get(step, ['C']):
            cells = s.grid.cells(ch)
            if cells: return cells
        return []

    def plan(s, j):
        rc = RECIPES.get(j['dish']) or {'parts': [{'item': None, 'steps': []}]}
        parts = []
        for part in rc.get('parts', []):
            parts.append({'item': part.get('item'), 'steps': list(part.get('steps', [])), 'station': part.get('station'),
                          'done': 0, 'got': False, 'finished': False})
        j['parts'] = parts
        j['container'] = rc.get('container', 'plate')
        j['stage'] = 'cook'

    def serve_targets(s, g):
        if g.kind == 'curb':
            return s.grid.stand([g.spot]) if g.spot else set()
        if g.table:
            return g.table['stand']
        return s.grid.stand(s.hatches)

    def dirty_tables(s):
        return [t for t in s.tables if t['dirty'] and t['state'] == 'free' and 'bus' not in t]

    def candidates(s, pl):
        out = []
        # 手上有一批攤位品
        if pl['batch']:
            return [('drop', None, 99)]
        if pl['hold'] is not None:
            return [('continue', pl['hold'], 99)]
        if s.mode == 'player':
            for g in s.queue:
                if ('host', g.id) in s.claimed: continue
                if g.size == 1 and any(t['seats'] == 1 for t in s.fitting_tables(g)):
                    continue
                tb = s.choose_table(g)
                if tb:
                    urg = 1 - max(0, g.patience) / g.maxp
                    out.append(('host', (g, tb), 3 + urg + (1 if g.kind == 'feast' else 0)))
        for tb in s.dirty_tables():
            out.append(('bus', tb, 2.6))
        if s.wash and s.sink_dirty > 0:
            out.append(('wash', None, 2.2))
        # 上課鐘備貨
        if s.bell and s.stall and s.prep:
            if sum(s.prep_stock.values()) > 0:
                out.append(('pickup', None, 2.8 if s.bell_started - s.bell_rung else 1.6))
            if sum(s.prep_stock.values()) + sum(s.stall_stock.values()) < int(s.bell.get('stallCap', 6)):
                items = s.bell.get('stallItems') or []
                for d in items:
                    pending = sum(1 for k, j in s.jobs.items() if j.get('stock') and j['dish'] == d and j['stage'] not in ('stocked',))
                    have = s.prep_stock.get(d, 0) + s.stall_stock.get(d, 0) + pending
                    if have < 2:
                        out.append(('stock', d, 1.5))
        for key, j in s.open_jobs():
            if key in s.claimed: continue
            g = j['group']
            urg = 1 - max(0.0, g.patience) / g.maxp
            if j['stage'] == 'ready':
                out.append(('deliver', (key, j), 4 + urg))
            elif j['stage'] == 'dumb':
                out.append(('dumbpick', (key, j), 4.2 + urg))
            elif j['stage'] in ('new', 'cook'):
                if j['stage'] == 'cook' and s.part_blocked(j):
                    continue
                pri = 1 + urg + (1.5 if g.kind == 'feast' else 0)
                out.append(('cook', (key, j), pri))
        # 冷藏櫃補貨
        if s.fridges and s.stock:
            for d, n in s.fridge.items():
                if n <= 1:
                    out.append(('restock', d, 1.8))
        return out

    def go(s, pl, targets):
        targets = [t for t in targets if t in s.grid.walk]
        if not targets: return False
        d = s.grid.dist_from(pl['pos'])
        reach = [t for t in targets if t in d]
        if not reach: return False
        goal = min(reach, key=lambda t: d[t])
        travel = d[goal] / s.walk_speed / s.eff
        pl['pos'] = goal
        pl['busy'] = travel
        return True

    def act(s, sec):
        return sec / s.eff

    def decide(s, pl):
        c = s.candidates(pl)
        if not c:
            pl['idle'] += DT
            return
        c.sort(key=lambda x: -x[2])
        kind, data, _ = c[0]
        if kind == 'continue':
            s.continue_hold(pl); return
        if kind == 'drop':
            st = s.grid.stand(s.stall)
            if pl['pos'] in st:
                cap = int(s.bell.get('stallCap', 6))
                while pl['batch'] and sum(s.stall_stock.values()) < cap:
                    d = pl['batch'].pop()
                    s.stall_stock[d] = s.stall_stock.get(d, 0) + 1
                pl['batch'] = []
                pl['busy'] = s.act(s.action)
            else:
                s.go(pl, st)
            return
        if kind == 'pickup':
            st = s.grid.stand(s.prep)
            if pl['pos'] in st:
                carry = int(s.bell.get('carry', s.bell.get('carryMax', 3)))
                items = sorted(s.prep_stock, key=lambda d: -s.prep_stock[d])
                while len(pl['batch']) < carry and sum(s.prep_stock.values()) > 0:
                    d = next(d for d in items if s.prep_stock[d] > 0)
                    s.prep_stock[d] -= 1
                    pl['batch'].append(d)
                pl['busy'] = s.act(s.action)
            else:
                s.go(pl, st)
            return
        if kind == 'stock':
            key = ('stock', data, len(s.jobs))
            s.jobs[key] = {'key': key, 'group': None, 'dish': data, 'idx': 0, 'stage': 'new', 'parts': None, 'stock': True}
            s.claimed.add(key)
            pl['hold'] = ('cook', key)
            s.cook_step(pl, key)
            return
        if kind == 'host':
            g, tb = data
            tb['reserved'] = g.id
            s.claimed.add(('host', g.id))
            pl['task'] = ['host', g, tb, 0]
            hosts = {p for p, ch in s.grid.at.items() if ch == 'H'}
            s.go(pl, (hosts & s.grid.walk) | s.grid.stand(hosts))
            return
        if kind == 'bus':
            tb = data
            tb['bus'] = pl['id']
            pl['task'] = ['bus', tb]
            s.go(pl, tb['stand'])
            return
        if kind == 'wash':
            pl['task'] = ['wash']
            s.go(pl, s.grid.stand(s.grid.cells('W')))
            return
        if kind == 'restock':
            pl['task'] = ['restock', data, 0]
            s.go(pl, s.grid.stand(s.stock))
            return
        if kind == 'deliver':
            key, j = data
            s.claimed.add(key)
            pl['hold'] = ('dish', key)
            s.continue_hold(pl)
            return
        if kind == 'dumbpick':
            key, j = data
            s.claimed.add(key)
            pl['task'] = ['dumbpick', key]
            s.go(pl, s.grid.stand([j['dumbAt']]))
            return
        if kind == 'cook':
            key, j = data
            if j['stage'] == 'new': s.plan(j)
            s.claimed.add(key)
            pl['hold'] = ('cook', key)
            s.cook_step(pl, key)
            return

    def continue_hold(s, pl):
        kind, key = pl['hold']
        if kind == 'dish':
            j = s.jobs[key]; g = j['group']
            if g is not None and g.state != 'seated':
                pl['hold'] = None; s.claimed.discard(key); return
            if j.get('stock'):
                st = s.grid.stand(s.prep)
                if pl['pos'] in st:
                    s.prep_stock[j['dish']] = s.prep_stock.get(j['dish'], 0) + 1
                    j['stage'] = 'stocked'; pl['hold'] = None; s.claimed.discard(key)
                    pl['busy'] = s.act(s.action)
                else:
                    s.go(pl, st)
                return
            # 送菜梯：目標在另一層而且有 V，先放到本層 V
            if s.dumb and g is not None and g.table and s.grid.floors and not j.get('viaDumb'):
                if s.grid.screen_of(pl['pos']) != g.table['screen']:
                    here = [v for v in s.dumb if s.grid.screen_of(v) == s.grid.screen_of(pl['pos'])]
                    st = s.grid.stand(here)
                    if st:
                        if pl['pos'] in st:
                            j['viaDumb'] = True
                            j['stage'] = 'dumbwait'
                            j['dumbReady'] = s.t + 2.0
                            other = [v for v in s.dumb if s.grid.screen_of(v) != s.grid.screen_of(pl['pos'])]
                            j['dumbAt'] = other[0] if other else here[0]
                            pl['hold'] = None; s.claimed.discard(key)
                            pl['busy'] = s.act(s.action)
                        else:
                            s.go(pl, st)
                        return
            tg = s.serve_targets(g)
            if pl['pos'] in tg:
                s.serve_one(pl, key)
            elif not s.go(pl, tg):
                pl['busy'] = 0.5
            return
        if kind == 'dirty':
            st = s.grid.stand(s.grid.cells('W'))
            if pl['pos'] in st or not st:
                s.sink_dirty += key
                pl['hold'] = None
                pl['busy'] = s.act(s.action)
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
        tip = 0.0
        for b in CFG['tip']:
            if left > b['patienceAbove']:
                tip = pr * b['rate']; break
        if getattr(g, 'fit', False):
            tip += pr * s.fit_bonus
        s.score += pr + tip
        pl['hold'] = None
        s.claimed.discard(key)
        pl['busy'] = s.act(s.action)
        if all(g.served):
            if g.table:
                g.eat_left = float(s.feast.get('eatSec', 12)) if g.kind == 'feast' else CFG['table']['eatSec']
            else:
                g.state = 'left'; s.served_groups += 1

    def collect(s, c):
        ck = s.cookers.get(c)
        if not ck: return
        s.cookers[c] = None
        ck['part']['onStove'] = False
        ck['part']['finished'] = True

    def cook_step(s, pl, key):
        j = s.jobs[key]
        if j.get('parts') is None:
            s.plan(j)
        g = j['group']
        if g is not None and g.state != 'seated':
            pl['hold'] = None; s.claimed.discard(key); return
        # 冷藏櫃：小菜有現貨就直接拿
        if s.fridges and j['dish'] in s.fridge and not j.get('fromFridge') and j['stage'] == 'cook' and all(not p['got'] for p in j['parts']):
            if s.fridge[j['dish']] > 0:
                st = s.grid.stand(s.fridges)
                if pl['pos'] in st:
                    s.fridge[j['dish']] -= 1
                    for p in j['parts']:
                        p['got'] = True; p['finished'] = True
                    j['fromFridge'] = True
                    pl['busy'] = s.act(s.action)
                else:
                    s.go(pl, st)
                return
        parts = j['parts']
        for p in parts:
            if p.get('onStove') and s.cookers.get(p['stove']) and s.cookers[p['stove']]['done']:
                st = s.grid.stand([p['stove']])
                if pl['pos'] in st:
                    s.collect(p['stove']); pl['busy'] = s.act(s.action)
                else:
                    s.go(pl, st)
                return
        p = next((p for p in parts if not p['finished'] and not p.get('onStove')), None)
        if p is None:
            rack = {'bowl': 'B', 'plate': 'D'}.get(j.get('container'))
            cells = (s.grid.cells(rack) or s.grid.cells('D') or s.grid.cells('B')) if rack else []
            if cells and not j.get('gotContainer'):
                st = s.grid.stand(cells)
                if pl['pos'] in st:
                    if s.wash and s.clean <= 0:
                        if s.sink_dirty > 0:
                            pl['hold'] = None; s.claimed.discard(key)
                            pl['task'] = ['wash']
                            s.go(pl, s.grid.stand(s.grid.cells('W'))); return
                        pl['busy'] = 0.5; return
                    if s.wash: s.clean -= 1
                    j['gotContainer'] = True
                    pl['busy'] = s.act(s.action); return
                s.go(pl, st); return
            j['stage'] = 'ready'
            pl['hold'] = ('dish', key)
            pl['busy'] = s.act(s.action)
            return
        if not p['got']:
            if p['item'] is None:
                p['got'] = True
            else:
                cells = s.grid.crate_cells(p['item'])
                if not cells:
                    p['got'] = True; return
                st = s.grid.stand(cells)
                if pl['pos'] in st:
                    p['got'] = True; pl['busy'] = s.act(s.action); return
                s.go(pl, st); return
        if p['done'] < len(p['steps']):
            step = p['steps'][p['done']]
            cells = s.stations_for(step, p)
            if not cells:
                p['done'] += 1; return
            if step not in COOK_STEPS:
                st = s.grid.stand(cells)
                if pl['pos'] in st:
                    p['done'] += 1
                    pl['busy'] = s.act(CAT['process']['chop']['sec'] if step == 'chop' else 2.0)
                    return
                s.go(pl, st); return
            usable = [c for c in cells if c in s.cookers]
            free = [c for c in usable if s.cookers.get(c) is None]
            if not free:
                done = [c for c in usable if s.cookers.get(c) and s.cookers[c]['done']]
                if done:
                    c = done[0]; st = s.grid.stand([c])
                    if pl['pos'] in st:
                        s.collect(c); pl['busy'] = s.act(s.action)
                    else:
                        s.go(pl, st)
                    return
                pl['busy'] = 0.5
                s.claimed.discard(key); pl['hold'] = None
                return
            def dd(c):
                d = s.grid.dist(pl['pos'], s.grid.stand([c]))
                return 999 if d is None else d
            c = min(free, key=dd)
            st = s.grid.stand([c])
            if pl['pos'] in st:
                sec = CAT['process'].get(step, {}).get('sec', 10)
                s.cookers[c] = {'part': p, 'left': sec, 'done': False, 'over': 0.0, 'burns': CAT['process'].get(step, {}).get('burns', False)}
                p['onStove'] = True; p['stove'] = c; p['done'] += 1
                pl['busy'] = s.act(s.action)
                pl['hold'] = None; s.claimed.discard(key)
                return
            s.go(pl, st); return
        p['finished'] = True

    def finish_task(s, pl):
        if pl['batch']:
            s.decide(pl); return
        if pl['hold'] is not None:
            s.continue_hold(pl); return
        task = pl['task']
        if not task:
            if s.eff < 1.0 and s.rng.random() > s.eff + 0.1:
                # 不完美玩家：偶爾多想一下
                pl['busy'] = (1.0 - s.eff) * 1.5
                pl['idle'] += pl['busy']
                return
            s.decide(pl); return
        kind = task[0]
        if kind == 'host':
            g, tb, phase = task[1], task[2], task[3]
            if g.state != 'queued' or tb['state'] != 'free' or (tb['dirty'] and s.dirty_locks):
                tb['reserved'] = None; pl['task'] = None; s.claimed.discard(('host', g.id)); return
            if phase == 0:
                pl['busy'] = s.act(1.0)
                task[3] = 1
                return
            if phase == 1:
                task[3] = 2
                s.go(pl, tb['stand']); return
            s.seat(g, tb)
            pl['task'] = None; s.claimed.discard(('host', g.id)); return
        if kind == 'bus':
            tb = task[1]
            tb.pop('bus', None)
            if tb['dirty']:
                n = tb['dirty']; tb['dirty'] = 0
                pl['hold'] = ('dirty', n)
                pl['task'] = None
                s.continue_hold(pl); return
            pl['task'] = None; return
        if kind == 'wash':
            if s.sink_dirty > 0:
                s.sink_dirty -= 1; s.clean += 1
                pl['busy'] = s.act(CFG['stationSec']['wash'])
                if s.sink_dirty == 0: pl['task'] = None
                return
            pl['task'] = None; return
        if kind == 'restock':
            d = task[1]
            if task[2] == 0:
                pl['busy'] = s.act(s.action)
                task[2] = 1
                return
            if task[2] == 1:
                task[2] = 2
                s.go(pl, s.grid.stand(s.fridges)); return
            s.fridge[d] = min(s.fridge_cap, s.fridge.get(d, 0) + 3)
            pl['busy'] = s.act(s.action)
            pl['task'] = None; return
        if kind == 'dumbpick':
            key = task[1]; j = s.jobs[key]
            if j['stage'] == 'dumb':
                j['stage'] = 'ready'
                pl['hold'] = ('dish', key)
                s.claimed.add(key)
            pl['task'] = None; return
        pl['task'] = None

    def eating(s, dt):
        for g in s.groups:
            if g.state == 'seated' and g.eat_left is not None:
                g.eat_left -= dt
                if g.eat_left <= 0:
                    g.eat_left = None
                    tb = g.table
                    if g.kind == 'feast':
                        courses = s.feast['courses']
                        s.feast_courses_served += 1
                        # 收盤碗後才出下一道
                        if tb: tb['dirty'] = 0 if not s.wash else 0
                        s.sink_dirty += sum(1 for _ in g.orders) if s.wash else 0
                        if g.course + 1 < len(courses):
                            g.course += 1
                            g.orders = [s.feast_course_dish(g.course)] * courses[g.course][1]
                            g.served = [False] * len(g.orders)
                            cp = float(s.feast.get('coursePatience', 70))
                            if s.solo_relief: cp = float(PLANNER['soloTwoZone'].get('banquetCoursePatience', 90))
                            g.patience = cp; g.maxp = cp
                            s.jobs_for(g)
                            continue
                        g.state = 'left'; s.served_groups += 1
                        base = sum(s.price(d) for d in g.orders) * g.size
                        if g.bonus_ok:
                            s.score += base * (float(s.feast.get('bonusMul', 2.0)) - 1)
                        s.feast_group = None
                        if tb:
                            tb['state'] = 'free'; tb['group'] = None
                            tb['dirty'] = g.size if s.wash else 0
                        continue
                    g.state = 'left'; s.served_groups += 1
                    if tb:
                        tb['state'] = 'free'; tb['group'] = None
                        tb['dirty'] = len(g.orders) if s.wash else 0

    def cookers_tick(s, dt):
        for c, ck in list(s.cookers.items()):
            if not ck: continue
            if not ck['done']:
                ck['left'] -= dt
                if ck['left'] <= 0: ck['done'] = True
            elif ck['burns']:
                ck['over'] += dt
                if ck['over'] > CFG['stationSec']['burnAfterDone']:
                    p = ck['part']
                    p['onStove'] = False; p['finished'] = False
                    p['done'] = max(0, p['done'] - 1)
                    s.cookers[c] = None
                    s.score = max(0.0, s.score - CFG['penalty']['burnt'])

    def dumb_tick(s):
        for j in s.jobs.values():
            if j['stage'] == 'dumbwait' and s.t >= j['dumbReady']:
                j['stage'] = 'dumb'

    def run(s):
        while s.t < s.T:
            s.arrive()
            s.seating_tick()
            s.patience_tick(DT)
            s.eating(DT)
            s.cookers_tick(DT)
            s.dumb_tick()
            for pl in s.players:
                if pl['busy'] > 0:
                    pl['busy'] -= DT
                    continue
                s.finish_task(pl)
            s.t += DT
        return s.result()

    def result(s):
        return {
            'totalCustomers': s.total_customers,
            'totalGroups': s.total_groups,
            'avgGroupSize': (sum(s.group_sizes) / len(s.group_sizes)) if s.group_sizes else 0,
            'maxConcurrent': s.max_concurrent,
            'maxConcurrentGroups': s.max_groups,
            'dishesCompleted': s.done,
            'groupsLost': s.lost,
            'groupsServed': s.served_groups,
            'idlePct': [round(100.0 * pl['idle'] / s.T, 1) for pl in s.players],
            'score': s.score,
            'caps': s.caps,
            'arrivalsBlocked': s.arrivals_blocked,
            'feastCourses': s.feast_courses_served,
        }


def stars_for(lv, n):
    st = lv.get('stars')
    if isinstance(st, dict) and str(n) in st:
        v = st[str(n)]
        if isinstance(v, dict):
            return v, 'stars'
        return {'abs': list(v)}, 'stars'
    return None, None


def flags_for(lv):
    lid = str(lv.get('id'))
    grid = ''.join(lv['grid'])
    f = []
    mode = (lv.get('seating') or {}).get('mode')
    if mode == 'player':
        f.append('帶位取捨：近似（固定策略：最小可坐桌優先 vs 隨機坐，兩者並列；真人的策略判斷無法模擬）')
    if feast_of(lv):
        f.append('辦桌：已模擬（三道依序、每道 2 份上齊才吃、吃 12 秒、收盤碗後出下一道、每道耐心、期間一般客人間隔 ×1.4、整桌獎勵）')
    if lv.get('curb') or 'k' in grid:
        f.append('路邊機車：已模擬（機車客停在空車位 k、1～2 樣、耐心 45 秒，玩家送到車旁）')
    if lv.get('bell'):
        f.append('上課鐘：已模擬（倒數開始湧入、攤位有貨自取、打鐘未拿到離開、備餐檯一次搬最多 3 份、攤位上限 6）')
    if lv.get('rush'):
        f.append('2-6 學生外帶潮：已模擬（時段內出客間隔 ×0.6、每單 1 樣）')
    if 'X' in grid:
        f.append('樓梯：已模擬（經過樓梯格每格多 1 格的走路時間，可用 sim.stairExtraCells 調整）')
    if 'V' in grid:
        f.append('送菜梯 V：已模擬（另一層的菜放到本層 V，2 秒後在另一層 V 可取）')
    if 'R' in grid:
        f.append('冷藏櫃 R：已模擬（小菜先做好放 R，出餐時有現貨直接拿）')
        if 'U' in grid:
            f.append('倉庫 U：已模擬（R 剩 1 份以下時去 U 拿箱補 +3）')
    if lid == '2-4':
        f.append('2-4 前後場傳遞：近似（玩家可把東西放在 = 上再由別人拿，但模擬以同一位玩家做完整道菜為主，傳遞只透過檯面可走與可達反映）')
    return f


def simulate_level(lv, seeds, players=(1, 2, 3, 4), strategies=('smallest',)):
    rows = []
    for strat in strategies:
        for n in players:
            runs = [Sim(lv, n, 1000 + i, strat).run() for i in range(seeds)]
            avg = lambda k: sum(r[k] for r in runs) / len(runs)
            idle = [sum(r['idlePct'][i] for r in runs) / len(runs) for i in range(n)]
            stars, src = stars_for(lv, n)
            score = avg('score')
            rows.append({
                'strategy': strat,
                'players': n,
                'totalCustomers': round(avg('totalCustomers'), 1),
                'totalGroups': round(avg('totalGroups'), 1),
                'arrivalIntervalSec': round(Sim(lv, n, 1, strat).interval, 1),
                'avgGroupSize': round(avg('avgGroupSize'), 2),
                'maxConcurrent': round(avg('maxConcurrent'), 1),
                'maxConcurrentGroups': round(avg('maxConcurrentGroups'), 1),
                'caps': runs[0]['caps'],
                'dishesCompleted': round(avg('dishesCompleted'), 1),
                'groupsLost': round(avg('groupsLost'), 2),
                'idlePct': [round(x, 1) for x in idle],
                'score': round(score, 1),
                'stars': stars,
                'feastCourses': round(avg('feastCourses'), 2),
                'arrivalsBlocked': round(avg('arrivalsBlocked'), 1),
            })
    return {'id': lv.get('id'), 'example': bool(lv.get('example')), 'levelSec': Sim(lv, 1, 1).T, 'seeds': seeds,
            'rows': rows, 'flags': flags_for(lv)}


def star_text(row):
    st = row['stars']
    if not st: return '未校正', '—'
    full = st.get('fullScore')
    th = st.get('thresholds')
    if not th: return '未校正', '—'
    got = sum(1 for x in th if x is not None and row['score'] >= x)
    return '/'.join('—' if x is None else str(x) for x in th) + (f'（滿分 {full}）' if full else ''), f'{got}★'


def fmt(results):
    out = ['# 1～4 人模擬報告', '', '時間參數來源：' + '；'.join(f'{k}={v[1]}（{v[0]}）' for k, v in TIMING_SOURCES.items()), '']
    for r in results:
        tag = '（範例，非正式關卡）' if r['example'] else ''
        out.append(f'## {r["id"]}{tag}　關卡 {r["levelSec"]:.0f} 秒，{r["seeds"]} 個種子平均')
        out.append('')
        out.append('| 策略 | 人數 | 客人總數 | 平均幾秒來一組 | 平均一組幾人 | 同時在場最多（人） | 同時在場上限 | 完成份數 | 流失組數 | 各玩家空閒% | 得分 | 星線 1★/2★/3★ | 平均達星 |')
        out.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        for x in r['rows']:
            idle = ' / '.join(f'{v:.1f}' for v in x['idlePct'])
            caps = x['caps']
            cap_txt = '、'.join(f'{k}={v}' for k, v in caps.items() if k != 'kind')
            st, got = star_text(x)
            sname = {'smallest': '最小可坐桌', 'random': '隨機坐'}.get(x['strategy'], x['strategy'])
            out.append(f'| {sname} | {x["players"]} | {x["totalCustomers"]} | {x["arrivalIntervalSec"]} | {x["avgGroupSize"]} | {x["maxConcurrent"]} | {cap_txt} | {x["dishesCompleted"]} | {x["groupsLost"]} | {idle} | {x["score"]} | {st} | {got} |')
        strat_rows = [x for x in r['rows'] if x['strategy'] == 'smallest'] or r['rows']
        one = strat_rows[0]
        if one['stars'] and one['stars'].get('thresholds'):
            th = one['stars']['thresholds']
            out.append('')
            out.append(f'- 單人{"可以" if one["score"] >= th[0] else "不能"}達到 1★（單人平均 {one["score"]}，1★ {th[0]}）')
        for f in r['flags']:
            out.append(f'- {f}')
        out.append('')
    return '\n'.join(out) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='*')
    ap.add_argument('--seeds', type=int, default=12)
    ap.add_argument('--strategy', default='both', choices=['smallest', 'random', 'both'])
    ap.add_argument('--json'); ap.add_argument('--md')
    a = ap.parse_args(argv)
    files = [pathlib.Path(f) for f in a.files] or sorted(DRAFTS.glob('*.json'))
    if not files:
        print(f'沒有草稿：{DRAFTS} 目前沒有 json')
        return 0
    results = []
    for f in files:
        lv = json.loads(f.read_text(encoding='utf-8'))
        if lv.get('partial'):
            continue
        hosting = (lv.get('seating') or {}).get('mode') == 'player'
        strats = ('smallest', 'random') if (hosting and a.strategy == 'both') else (('smallest',) if a.strategy == 'both' else (a.strategy,))
        results.append(simulate_level(lv, a.seeds, strategies=strats))
    text = fmt(results)
    print(text, end='')
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if a.md:
        pathlib.Path(a.md).write_text(text, encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
