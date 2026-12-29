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


def feast_at_sec(feast, nplayers, default=80):
    """辦桌進場秒數：atSec 可以是單一數字、依人數的 dict，或 1～4 人的 list。"""
    a = feast.get('atSec', default)
    if isinstance(a, dict):
        return float(a.get(str(nplayers), a.get('other', default)))
    if isinstance(a, list):
        return float(a[nplayers - 1]) if 0 < nplayers <= len(a) else float(default)
    return float(a)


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
    def __init__(s, lv, nplayers, seed, strategy='smallest', efficiency=1.0, reserve_feast_lead=None):
        s.lv = lv; s.n = nplayers; s.seed = seed
        s.rng = random.Random(seed * 7919 + nplayers)  # 客人到達：各效率共用同一串
        s.prng = random.Random(seed * 104729 + nplayers * 31)  # 玩家猶豫：不影響客人序列
        s.srng = random.Random(seed * 31337 + nplayers * 17)  # 帶位選桌：獨立亂數，不影響客人序列
        s.strategy = strategy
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
        s.eat_sec = float(sim.get('eatSec') or pl.get('eatSec') or CFG['table']['eatSec'])
        s.queue_pat = seating.get('queuePatience') or pl.get('queuePatience') or {'1': 1.4, 'other': 1.0}
        s.fit_bonus = float(seating.get('fitTipBonus', pl.get('fitTipBonus', 0)) or 0)
        s.queue_max = seating.get('queueMax', pl.get('queueMax'))
        mg = seating.get('maxGroups', pl.get('maxGroups'))
        s.group_cap = int(mg[nplayers - 1]) if isinstance(mg, list) and len(mg) >= nplayers else None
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
        arc = s.curb.get('arcade')
        s.curb_arcade = {(x, y) for y in range(arc[1], arc[1] + arc[3]) for x in range(arc[0], arc[0] + arc[2])} if isinstance(arc, list) and len(arc) == 4 else None
        s.curb_patience = float(s.curb.get('patienceSec', s.curb.get('waitSec', pl.get('curbPatience', 45))))
        s.bell = lv.get('bell')
        s.stall = [tuple(c) for c in (s.bell or {}).get('stall', [])] or s.grid.cells('J')
        s.prep = [tuple(c) for c in (s.bell or {}).get('prep', [])] or s.grid.cells('N')
        s.student_walk_sec = s._student_walk_sec()
        s.rush = lv.get('rush') or pl.get('rush')
        if isinstance(s.rush, list):
            s.rush = dict(s.rush[0]) if s.rush else None
        if isinstance(s.rush, dict) and 'windowIntervalMul' not in s.rush and 'gapFactor' in s.rush:
            s.rush['windowIntervalMul'] = s.rush['gapFactor']
        s.feast = feast_of(lv)
        s.dumb = s.grid.cells('V')
        # 送菜梯 V 在共用列上，screen_of 會把它算成 1F。改用 V 兩側的站立格判斷樓層：
        # y 比較小的一側是 1F（畫面 0），y 比較大的一側是 2F（畫面 1）。
        s.dumb_sides = {}
        for v in s.dumb:
            for n in near(v):
                if n in s.grid.walk:
                    s.dumb_sides.setdefault(0 if n[1] < v[1] else 1, set()).add(n)
        s.dumb_log = []
        # 存量 alleyStock（1-2～1-6）：每格 R 一種小菜，每台 R、L 由同一樓配對的 U 補貨。
        # 開局 3、上限 3；單人開局 6、上限 6；一箱 +3。其他關的飲料機不限量。
        st_cfg = lv.get('stock') if isinstance(lv.get('stock'), dict) else None
        ast = PLANNER.get('alleyStock') or {}
        s.stock_on = bool(st_cfg) and s.lid in ast.get('levels', ['1-2', '1-3', '1-4', '1-5', '1-6'])
        s.fridge_items = dict(ast.get('fridgeItems') or {})
        s.pairs = []
        if s.stock_on:
            for pr in st_cfg.get('pairs', []):
                s.pairs.append({'station': tuple(pr['station']), 'item': pr['item'], 'supply': tuple(pr['supply'])})
        solo = nplayers == 1
        if s.stock_on:
            cap = int(st_cfg.get('soloCap', 6) if solo else st_cfg.get('cap', 3))
            start = int(st_cfg.get('soloStart', 6) if solo else st_cfg.get('start', 3))
            s.per_box = int(st_cfg.get('perBox', 3))
        else:
            cap = start = 0; s.per_box = 3
        s.station_cap = cap
        s.station_item = {pr['station']: pr['item'] for pr in s.pairs}
        s.supply_of = {pr['station']: pr['supply'] for pr in s.pairs}
        s.station_stock = {pr['station']: min(cap, start) for pr in s.pairs}
        s.fridges = [pr['station'] for pr in s.pairs if s.grid.at.get(pr['station']) == 'R']
        s.chilled = set(s.fridge_items)
        s.fridge_taken = {c: 0 for c in s.fridges}
        s.stock = [pr['supply'] for pr in s.pairs]
        s.drink_on = s.stock_on
        s.drink = {pr['station']: s.station_stock[pr['station']] for pr in s.pairs if s.grid.at.get(pr['station']) == 'L'}
        s.station_cap = cap; s.per_box = s.per_box
        s.restocks = 0; s.supply_waits = 0; s.drink_empty_events = 0
        # 玩家
        spawns = [tuple(x) for x in lv.get('spawns', []) if tuple(x) in s.grid.walk] or sorted(s.grid.walk)
        s.players = [{'id': i, 'pos': spawns[i % len(spawns)], 'busy': 0.0, 'idle': 0.0, 'hold': None, 'task': None,
                      'batch': [], 'kind_busy': None,
                      'time': {'walk': 0.0, 'work': 0.0, 'waitStove': 0.0, 'hesitate': 0.0, 'idle': 0.0}}
                     for i in range(nplayers)]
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
        s.handoff_on = s.lid == '2-4' and nplayers >= 2
        s.feast_group = None; s.feast_done = False; s.feast_spawned = False
        s.feast_courses_served = 0
        s.feast_delivered = 0; s.feast_seated = False
        s.occupy = {}  # 一般內用組依人數：入座到離桌的秒數
        s.arrivals_blocked = 0
        s.arrival_times = []
        s.waves = []
        s.handoffs = 0
        s.six_replaced = 0
        s.caps = s.compute_caps()
        s.fit_bonus_count = 0
        s.pending = None
        s.lost_by_kind = {}
        s.reserve_feast_from = None if reserve_feast_lead is None or not s.feast else feast_at_sec(s.feast, s.n) - reserve_feast_lead
        s.feast_log = {}
        s.feast_course_times = []
        s.pickup_owner = None
        s.pregenerate_customers()

    @staticmethod
    def grid_has_stairs(lv):
        return any('X' in r for r in lv['grid'])

    def compute_caps(s):
        seats = sum(t['seats'] for t in s.tables)
        if s.group_cap is not None:
            return {'kind': 'maxGroups', 'maxGroups': int(s.group_cap), 'tables': len(s.tables), 'queueMax': s.queue_max}
        if s.mode == 'player':
            q = s.queue_max if s.queue_max is not None else 3
            return {'kind': '桌數＋候位上限（組）', 'groups': len(s.tables) + int(q), 'tables': len(s.tables), 'queueMax': int(q)}
        if s.tables and s.lid.startswith('1-'):
            if s.queue_max is not None:
                return {'kind': '桌數＋候位上限（組）', 'groups': len(s.tables) + int(s.queue_max), 'tables': len(s.tables), 'queueMax': int(s.queue_max)}
            return {'kind': '自助入座', 'tables': len(s.tables), 'queueWait': 6}
        caps = {'kind': '窗口／內用／路邊', 'windowQueue': 6}
        if s.tables: caps['seats'] = seats
        if s.curb_cells: caps['curbSpots'] = len(s.curb_cells)
        if s.stall and s.bell:
            wave = s.bell.get('wave', 6)
            caps['stallWave'] = wave[s.n - 1] if isinstance(wave, list) else int(wave)
            caps['stallCap'] = int(s.bell.get('stallCap', 6))
        return caps

    # ---------- 菜單 ----------
    def current_menu(s):
        if len(s.phases) > 1 and s.swap_at is not None and s.t >= s.swap_at:
            return s.phases[1]
        return s.phases[0]

    def dish_from_draw(s, draw, allowed=None):
        items = [i for i in s.current_menu() if (allowed is None or i in allowed)]
        return items[min(len(items) - 1, int(draw * len(items)))] if items else None

    def order_dishes(s, g, count):
        plan = getattr(g, 'plan', None)
        if plan is None:
            # 僅供手動建立、沒有預生成資料的客人使用。
            items = s.current_menu()
            return [s.rng.choice(items) if items else None for _ in range(count)]
        return [s.dish_from_draw(u) for u in plan['dishDraws'][:count]]

    def price(s, rid):
        rc = RECIPES.get(rid)
        if not rc: return 20
        parts = rc.get('parts', [])
        return sum(CFG['price']['perIngredient'] + CFG['price']['perStep'] * len(p.get('steps', [])) for p in parts) or 15

    # ---------- 到達 ----------
    def present_groups(s):
        return [g for g in s.groups if g.state in ('queued', 'walking', 'seated')]

    def pregenerate_customers(s):
        # 初始化時依 seed 與人數產生完整客人序列，不受帶位、滿座或點餐時間影響。
        sizes = sorted(s.group_dist); ws = [s.group_dist[k] for k in sizes]
        curb_items = list(s.curb.get('items', [1, 2]))
        factors = [1.0]
        if s.rush:
            factors.append(float(s.rush.get('windowIntervalMul', 1.0)))
        min_factor = max(0.0, min(factors))
        s.customers = []
        s.customer_index = 0
        elapsed = 0.0
        while not s.customers or elapsed < s.T + 1.0:
            size = s.rng.choices(sizes, ws)[0]
            kind = s.choose_kind()
            if kind != 'dine':
                size = 1
            unit = s.rng.expovariate(1.0) * s.interval
            curb_count = s.rng.choice(curb_items)
            window_count = s.rng.choice([1, 1, 2])
            count = size
            if kind == 'curb':
                count = max([size] + [int(x) for x in curb_items])
            elif kind == 'window':
                count = 2
            draws = [s.rng.random() for _ in range(count)]
            s.customers.append({
                'kind': kind, 'size': size,
                'gap': max(0.5, unit), 'gapUnit': unit,
                'dishDraws': draws,
                'dishes': [s.dish_from_draw(u) for u in draws],
                'curbCount': curb_count, 'windowCount': window_count,
            })
            elapsed += max(0.5, unit * min_factor)
        s.student_customers = []
        for at in s.bell_times if s.bell else []:
            wave = s.bell.get('wave', 6)
            n = wave[s.n - 1] if isinstance(wave, list) else int(wave)
            s.student_customers.append([s.rng.random() for _ in range(n)])

    def arrival_interval(s, plan):
        gap = plan['gapUnit']
        # 企劃：辦桌進行中（已入座、還沒離開）一般客人出客間隔 ×1.4
        if s.feast_group is not None and s.feast_group.state == 'seated':
            gap *= float(s.feast.get('regularIntervalMulWhileActive', 1.4))
        if s.rush and s.rush.get('fromSec', 0) <= s.t < s.rush.get('toSec', 0):
            gap *= float(s.rush.get('windowIntervalMul', 1.0))
        return max(0.5, gap)

    def choose_kind(s):
        if not s.mix:
            if s.tables and not s.lid.startswith('1-'):
                return 'dine'
            if s.tables:
                return 'dine'
            return 'window'
        ks = sorted(s.mix); ws = [s.mix[k] for k in ks]
        return s.rng.choices(ks, ws)[0]

    def window_present(s):
        return sum(1 for g in s.groups if g.kind == 'window' and g.state in ('queued', 'seated'))

    def dine_groups_present(s):
        # 內用組：入座、候位，以及正在走向桌子的客人。窗口、機車、攤位學生不算。
        return sum(1 for g in s.groups if g.kind in ('dine', 'feast') and g.state in ('queued', 'walking', 'seated'))

    def spawn_allowed(s, size, kind='dine'):
        if kind == 'window' and s.window_present() >= 6:
            return False
        if kind == 'dine' and s.group_cap is not None and s.dine_groups_present() >= s.group_cap:
            return False
        if s.mode == 'player':
            q = [g for g in s.queue]
            if s.queue_max is not None and len(q) >= int(s.queue_max):
                return False
            # 候位區已有一組全店空桌都坐不下 → 暫停
            free = [t for t in s.tables if t['state'] == 'free' and not t['dirty']]
            if any(not any(t['seats'] >= g.size for t in free) and not any(t['seats'] >= g.size for t in s.tables if t['state'] == 'free') for g in q):
                return False
            if len(s.present_groups()) >= len(s.tables) + int(s.queue_max or 3):
                return False
        elif s.tables and s.lid.startswith('1-') and s.queue_max is not None:
            # 1-3 自己坐：同時在場組數上限＝桌數＋候位上限
            if len(s.present_groups()) >= len(s.tables) + int(s.queue_max):
                return False
            if sum(1 for g in s.queue if g.kind == 'dine') >= int(s.queue_max) and not any(
                    t['state'] == 'free' and not t['dirty'] for t in s.tables):
                return False
        else:
            queued = [g for g in s.queue if g.kind != 'student']
            if len(queued) >= 6:
                return False
        return True

    def arrive(s):
        while s.next_arrival <= s.t:
            plan = s.customers[s.customer_index]
            if s.pending is None:
                s.pending = [plan['size'], plan['kind'], False]
            size, kind, decided = s.pending
            if kind == 'dine' and size >= 6 and s.feast_reserved():
                size = 4  # 企劃：6 人桌保留給辦桌期間，抽到的一般 6 人組改成 4 人組
                s.six_replaced = getattr(s, 'six_replaced', 0) + 1
                s.pending[0] = size
            elif kind == 'dine' and size >= 6 and s.tables:
                present6 = any(g.size >= 6 and g.state in ('queued', 'walking', 'seated') for g in s.groups)
                six = [t for t in s.tables if t['seats'] >= 6]
                six_busy = bool(six) and all(t['state'] != 'free' for t in six)
                if present6 or six_busy:
                    size = 4
                    s.six_replaced = getattr(s, 'six_replaced', 0) + 1
                s.pending[0] = size
            if kind == 'window' or kind == 'curb':
                size = 1 if kind == 'window' else 1
            if not s.spawn_allowed(size if kind == 'dine' else 1, kind):
                s.arrivals_blocked += 1
                s.next_arrival = s.t + 1.0
                break
            g = Group(size if kind == 'dine' else 1, s.t, kind)
            g.plan = plan
            g.customer_index = s.customer_index
            if kind == 'curb':
                free_spots = [c for c in s.curb_cells if c not in {x.spot for x in s.groups if x.state in ('queued', 'seated') and x.kind == 'curb'}]
                if not free_spots:
                    s.next_arrival = s.t + 1.0; s.arrivals_blocked += 1; break
                g.spot = free_spots[0]
                n_items = plan['curbCount']
                g.orders = s.order_dishes(g, n_items)
            elif kind == 'window':
                rush = s.rush and s.rush.get('fromSec', 0) <= s.t < s.rush.get('toSec', 0)
                n_items = 1 if rush else plan['windowCount']
                g.orders = s.order_dishes(g, n_items)
            pat = s.patience
            if kind == 'curb': pat = s.curb_patience * (PLANNER['soloTwoZone']['patienceMul'] if s.solo_relief else 1)
            if s.mode == 'player':
                pat *= float(s.queue_pat.get('1' if g.size == 1 else 'other', 1.0))
            g.patience = pat; g.maxp = pat
            g.served = [False] * len(g.orders)
            s.groups.append(g); s.queue.append(g)
            s.total_groups += 1; s.total_customers += g.size; s.group_sizes.append(g.size)
            s.arrival_times.append(s.t)
            s.pending = None
            s.customer_index += 1
            s.next_arrival += s.arrival_interval(plan)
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
                s.waves.append({'index': i, 'arrived': n, 'served': 0, 'left': 0, 'refillsDuringWave': 0,
                                'stallAtStart': sum(s.stall_stock.values()), 'prestaged': sum(s.prep_stock.values())})
                for idx in range(n):
                    g = Group(1, s.t, 'student')
                    g.orders = [s.dish_from_draw(s.student_customers[i][idx], items)]
                    g.served = [False]
                    g.patience = at - s.t; g.maxp = max(1.0, cd); g.bell_index = i
                    # 學生從校門口走到攤位的時間（逐位錯開 0.4 秒進場）
                    g.arrive_at = s.t + s.student_walk_sec + idx * 0.4
                    s.groups.append(g); s.queue.append(g)
                    s.total_groups += 1; s.total_customers += 1; s.group_sizes.append(1)
            if i in s.bell_started and i not in s.bell_rung and s.t >= at:
                s.bell_rung.add(i)
                for g in list(s.queue):
                    if g.kind == 'student' and getattr(g, 'bell_index', None) == i:
                        g.state = 'lost'; s.lost += 1; s.queue.remove(g)
                        s.lost_by_kind['student'] = s.lost_by_kind.get('student', 0) + 1
                        s.waves[i]['left'] += 1
        # 學生自取（走到攤位後才拿）
        for g in list(s.queue):
            if g.kind == 'student' and s.t >= getattr(g, 'arrive_at', 0.0) and s.stall_stock.get(g.orders[0], 0) > 0:
                s.stall_stock[g.orders[0]] -= 1
                g.state = 'left'; s.queue.remove(g); s.done += 1; s.served_groups += 1
                s.score += s.price(g.orders[0])
                bi = getattr(g, 'bell_index', None)
                if bi is not None and bi < len(s.waves):
                    s.waves[bi]['served'] += 1

    def feast_tick(s):
        if not s.feast or s.feast_spawned: return
        if s.t >= feast_at_sec(s.feast, s.n):
            s.feast_spawned = True
            g = Group(int(s.feast.get('size', 6)), s.t, 'feast')
            cp = float(s.feast.get('coursePatience', 70))
            if s.solo_relief: cp = float(PLANNER['soloTwoZone'].get('banquetCoursePatience', 90))
            g.patience = cp; g.maxp = cp; g.course = 0
            s.groups.append(g); s.queue.append(g)
            s.feast_group = g
            s.total_groups += 1; s.total_customers += g.size; s.group_sizes.append(g.size)
            # 辦桌客到的時候，若 6 人桌還空著、只是被一般客人的帶位預約，取消那個預約，先帶辦桌客
            for tb in s.tables:
                if tb['seats'] >= 6 and tb['state'] == 'free' and tb['reserved'] is not None:
                    rid = tb['reserved']
                    tb['reserved'] = None
                    s.claimed.discard(('host', rid))
                    for pl in s.players:
                        if pl['task'] and pl['task'][0] == 'host' and pl['task'][1].id == rid:
                            pl['task'] = None

    def typical_six_group(s):
        # 一般 6 人組的典型分數：本關菜單（各時段聯集、不重複）的平均菜價 × 6，不含小費
        items = []
        for ph in s.phases:
            for d in ph:
                if d not in items:
                    items.append(d)
        avg = sum(s.price(d) for d in items) / max(1, len(items))
        return avg * 6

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

    def feast_tables(s):
        return [t for t in s.tables if t['seats'] >= 6]

    def choose_table(s, g):
        c = s.fitting_tables(g)
        if not c: return None
        reserved = False
        # 診斷用：辦桌前保留 6 人桌（不是預設行為）
        if g.kind != 'feast' and s.feast_reserved():
            # 診斷：辦桌前把 6 人桌留給辦桌；別組就算只能坐 6 人桌也先在候位區等
            c = [tb for tb in c if tb['seats'] < 6]
            reserved = True
        if not c:
            return None
        if s.strategy == 'random':
            return s.srng.choice(c)
        if s.strategy == 'largest':
            c.sort(key=lambda tb: (-tb['seats'], tb['id']))
            return c[0]
        c.sort(key=lambda tb: (tb['seats'], tb['id']))
        return c[0]

    def feast_reserved(s):
        # 企劃 reserveFromSec：從這秒起 6 人桌保留給辦桌，直到辦桌客離開（吃完或流失）
        if not s.feast or s.feast.get('reserveFromSec') is None:
            return False
        if s.t < float(s.feast['reserveFromSec']):
            return False
        g = s.feast_group
        if s.feast_spawned and (g is None or g.state not in ('queued', 'walking', 'seated')):
            return False
        return True

    def feast_done_all(s):
        return s.feast_spawned and (s.feast_group is None or s.feast_group.state not in ('queued', 'walking', 'seated'))

    def _student_walk_sec(s):
        if not s.bell or not s.bell.get('gate') or not s.stall:
            return 0.0
        gate_adj = s.grid.stand([tuple(s.bell['gate'])])
        stall_adj = s.grid.stand(s.stall)
        best = None
        for src in gate_adj:
            d = s.grid.dist_from(src)
            vals = [d[x] for x in stall_adj if x in d]
            if vals:
                m = min(vals)
                if best is None or m < best:
                    best = m
        return (best + 1.0) / s.walk_speed if best is not None else 0.0

    def guest_walk_time(s, tb):
        hosts = {c for c, ch in s.grid.at.items() if ch == 'H'}
        starts = (hosts & s.grid.walk) | s.grid.stand(hosts)
        best = None
        for h in starts:
            d = s.grid.dist_from(h)
            vals = [d[x] for x in tb['stand'] if x in d]
            if vals:
                best = min(vals) if best is None else min(best, min(vals))
        return (best or 0) / s.walk_speed  # 客人走路不受玩家效率影響

    def guest_walk_tick(s, dt):
        for g in s.groups:
            if g.state == 'walking':
                g.walk_left -= dt
                if g.walk_left <= 0:
                    tb = g.table
                    g.table = None
                    s.seat(g, tb)

    def seat(s, g, tb):
        tb['state'] = 'occupied'; tb['group'] = g; tb['reserved'] = None
        g.table = tb; g.state = 'seated'
        g.seated_at = s.t
        if g in s.queue: s.queue.remove(g)
        if g.kind == 'feast':
            s.feast_group = g
            s.feast_seated = True
            n = s.feast['courses'][0][1]
            g.orders = [s.feast_course_dish(0)] * n
            g.course_start = s.t
        elif not g.orders:
            g.orders = s.order_dishes(g, g.size)
        g.served = [False] * len(g.orders)
        g.eat_left = None
        if s.fit_bonus and tb['seats'] == g.size and g.kind != 'feast':
            g.fit = True; s.fit_bonus_count += 1
        s.jobs_for(g)

    def jobs_for(s, g):
        for i, d in enumerate(g.orders):
            key = (g.id, g.course, i)
            if key not in s.jobs:
                s.jobs[key] = {'key': key, 'group': g, 'dish': d, 'idx': i, 'stage': 'new', 'parts': None}

    def urgency(s, g):
        if g is None:
            return 0.0
        if g.kind == 'feast':
            # 辦桌：用這一道開始到現在經過的時間，不用會被重設的耐心
            start = g.course_start if g.state == 'seated' else g.arrive
            return min(1.5, max(0.0, s.t - start) / max(1.0, g.maxp))
        return 1 - max(0.0, g.patience) / g.maxp

    def feast_waiting_with_free_table(s):
        for g in s.queue:
            if g.kind == 'feast' and s.choose_table(g) is not None:
                return True
        return False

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
                    s.lost_by_kind[g.kind] = s.lost_by_kind.get(g.kind, 0) + 1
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
                    g.patience -= dt  # 企劃與 scoring.v1 都沒有內用耐心減半的規定，一律照正常速度扣
                    if g.patience <= 0:
                        g.state = 'lost'; s.lost += 1
                        s.lost_by_kind[g.kind] = s.lost_by_kind.get(g.kind, 0) + 1
                        if g.table:
                            s.note_occupy(g)
                            tb = g.table; tb['state'] = 'free'; tb['group'] = None
                            tb['dirty'] = sum(1 for x in g.served if x) if s.wash else 0
                        for k, j in s.jobs.items():
                            if j['group'] is g and j['stage'] != 'served':
                                j['stage'] = 'lost'
                        s.score = max(0.0, s.score - CFG['penalty']['customerLeft'])
        present = [g for g in s.groups if g.state in ('queued', 'walking', 'seated')]
        s.max_concurrent = max(s.max_concurrent, sum(g.size for g in present))
        s.max_groups = max(s.max_groups, len(present))

    # ---------- 工作 ----------
    def open_jobs(s):
        out = []
        for k, j in s.jobs.items():
            if j.get('stock'):
                if j['stage'] not in ('stocked', 'stored', 'lost'):
                    out.append((k, j))
                continue
            if j['group'] is not None and j['group'].state == 'seated' and j['stage'] not in ('served', 'lost'):
                out.append((k, j))
        return out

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
            steps = ['grill' if st == 'bake' else st for st in part.get('steps', [])]  # 吐司在煎台 G 煎（企劃）
            parts.append({'item': part.get('item'), 'steps': steps, 'station': part.get('station'),
                          'done': 0, 'got': False, 'finished': False})
        j['parts'] = parts
        j['container'] = rc.get('container', 'plate')
        j['stage'] = 'cook'

    def serve_targets(s, g):
        if g.kind == 'curb':
            st = s.grid.stand([g.spot]) if g.spot else set()
            return (st & s.curb_arcade) if s.curb_arcade else st
        if g.table:
            return g.table['stand']
        return s.grid.stand(s.hatches)

    def dirty_tables(s):
        out = []
        for t in s.tables:
            if not t['dirty'] or 'bus' in t:
                continue
            if t['state'] == 'free':
                out.append(t)
            elif t['state'] == 'occupied' and t.get('group') is not None and getattr(t['group'], 'await_clear', False):
                out.append(t)  # 辦桌兩道之間，客人還坐著，也要先收盤碗
        return out

    def role(s, pl):
        if not s.handoff_on:
            return 'both'
        # 2-4 分工（玩家行為）：2～3 人時 1 人後場，4 人時 2 人後場；前場編號在前。
        # 後場沒有備料可做時，可以幫忙把傳遞檯上的成品拿去送給客人。
        back = 1 if s.n <= 3 else 2
        if pl.get('helpFront'):
            return 'both'  # 後場空檔接手傳遞檯上的半成品，把它做完並送出
        return 'back' if pl['id'] >= s.n - back else 'front'

    def back_step(s, step):
        return step in ('chop', 'assemble')

    def part_needs_back(s, p):
        rest = p['steps'][p['done']:]
        if not p['got']:
            # 還沒拿原料：看這個部分的第一個步驟屬於誰；沒有步驟的原料（肉鬆）算後場備料
            if not p['steps']:
                return True
            return s.back_step(p['steps'][0])
        return any(s.back_step(st) for st in rest)

    def part_needs_front(s, p):
        return any(st in COOK_STEPS for st in p['steps'][p['done']:])

    def job_back_pending(s, j):
        if j.get('parts') is None:
            rc = RECIPES.get(j['dish']) or {'parts': []}
            parts = [{'item': p.get('item'), 'steps': list(p.get('steps', [])), 'done': 0, 'got': p.get('item') is None, 'finished': False} for p in rc.get('parts', [])]
            return any(s.part_needs_back(p) and not s.part_needs_front_now(p) for p in parts)
        return any(not p['finished'] and not p.get('onStove') and s.part_needs_back(p) and not s.part_needs_front_now(p) for p in j['parts'])

    def part_needs_front_now(s, p):
        if p['done'] < len(p['steps']):
            return p['steps'][p['done']] in COOK_STEPS
        return False

    def stock_target(s):
        wave = s.bell.get('wave', 6)
        n = wave[s.n - 1] if isinstance(wave, list) else int(wave)
        cap = int(s.bell.get('stallCap', 6))
        # 下一波還沒響：備到 min(攤位上限, 波人數) 放攤位，另外在備餐檯多備一批供波中補貨
        if len(s.bell_rung) >= len(s.bell_times):
            return 0
        return min(cap + int(s.bell.get('carryMax', 3)), n)

    def bg_limit(s):
        if s.bell and s.n >= 3:
            return 3  # 2-5 三、四人時可以同時多備一點攤位貨（玩家行為）
        return 1 if s.n == 1 else 2

    def stock_priority(s, counting):
        # 玩家行為：平常備貨排在客人點餐後面；下一次倒數開始前約 60 秒起，備貨和一般點餐同等優先，倒數中更高
        if counting:
            return 2.4
        nxt = [at - float(s.bell.get('countdownSec', 40)) for i, at in enumerate(s.bell_times) if i not in s.bell_started]
        if nxt and min(nxt) - s.t <= 60:
            return 1.3
        return 0.8

    def bg_active(s):
        return sum(1 for j in s.jobs.values() if (j.get('stock')) and j['stage'] not in ('stocked', 'stored', 'lost'))

    def stove_free_for(s, step, part):
        cells = [c for c in s.stations_for(step, part) if c in s.cookers]
        if not cells:
            return True
        return any(s.cookers.get(c) is None for c in cells)

    def drink_cell_for(s, part, pos):
        cells = [c for c in s.stations_for('pour', part) if c in s.station_stock]
        if not cells:
            return None
        d = s.grid.dist_from(pos)
        def dd(c):
            st = s.grid.stand([c])
            vals = [d[x] for x in st if x in d]
            return min(vals) if vals else 999
        stocked = [c for c in cells if s.station_stock[c] > 0]
        return min(stocked or cells, key=dd)

    def job_stove_blocked(s, j):
        """下一步需要灶台／飲料機，但現在沒有空的（或飲料機沒貨）：先不要接。"""
        if j.get('parts') is None:
            rc = RECIPES.get(j['dish']) or {'parts': []}
            parts = [{'item': p.get('item'), 'steps': list(p.get('steps', [])), 'station': p.get('station'), 'done': 0, 'got': False, 'finished': False} for p in rc.get('parts', [])]
        else:
            parts = j['parts']
        pend = [p for p in parts if not p['finished'] and not p.get('onStove')]
        if not pend:
            return False
        # 只要有一個未完成的部分現在能推進，就不算被卡住
        for p in pend:
            if not p['got'] or p['done'] >= len(p['steps']):
                return False
            step = p['steps'][p['done']]
            if step not in COOK_STEPS:
                return False
            if step == 'pour' and s.drink_on:
                cells = [c for c in s.stations_for('pour', p) if c in s.station_stock]
                if cells and not any(s.station_stock[c] > 0 for c in cells):
                    continue
            if s.stove_free_for(step, p):
                return False
        return True

    def done_stove_jobs(s):
        out = []
        for c, ck in s.cookers.items():
            if ck and ck['done'] and ck.get('key') is not None:
                out.append((c, ck['key']))
        return out

    def candidates(s, pl):
        out = []
        if pl['batch']:
            return [('drop', None, 99)]
        if s.pickup_owner == pl['id']:
            if sum(s.prep_stock.values()) > 0:
                return [('pickup', None, 99)]
            s.pickup_owner = None
        if pl['hold'] is not None:
            return [('continue', pl['hold'], 99)]
        role = s.role(pl)
        # 灶台上做好的東西：優先收回，免得燒焦
        for c, key in s.done_stove_jobs():
            if ('collect', c) in s.claimed:
                continue
            j = s.jobs.get(key)
            if not j or j['stage'] in ('lost', 'served'):
                continue
            if key in s.claimed and not any(pl2 is not pl and pl2['hold'] == ('cook', key) for pl2 in s.players):
                # 已被別人拿著處理中
                if key in s.claimed:
                    continue
            if role == 'back':
                continue
            out.append(('collect', (c, key), 6.0))
        if s.mode == 'player' and role != 'back':
            feast_first = s.feast_waiting_with_free_table()
            for g in s.queue:
                if ('host', g.id) in s.claimed: continue
                if feast_first and g.kind != 'feast':
                    continue  # 辦桌客在候位且 6 人桌空著：先帶辦桌客
                if g.size == 1 and any(t['seats'] == 1 for t in s.fitting_tables(g)):
                    continue
                tb = s.choose_table(g)
                if tb:
                    urg = s.urgency(g)
                    out.append(('host', (g, tb), 3 + urg + (3.0 if g.kind == 'feast' else 0)))
        if role != 'back':
            feast_waiting = any(g.kind == 'feast' for g in s.queue)
            for tb in s.dirty_tables():
                # 辦桌客在候位：先收 6 人桌，桌子清了才能帶辦桌客入座
                pri = 6.5 if feast_waiting and tb['seats'] >= 6 else 2.6
                out.append(('bus', tb, pri))
            if s.wash and s.sink_dirty > 0:
                out.append(('wash', None, 2.2))
        elif s.handoff_on:
            # 後場沒有備料可做時，幫忙收桌、洗碗（優先度低於備料與送菜）
            for tb in s.dirty_tables():
                out.append(('bus', tb, 0.7))
            if s.wash and s.sink_dirty > 0:
                out.append(('wash', None, 0.6))
        # 上課鐘備貨
        if s.bell and s.stall and s.prep and role != 'back':
            counting = bool(s.bell_started - s.bell_rung)
            cap = int(s.bell.get('stallCap', 6))
            carry = int(s.bell.get('carryMax', 3))
            prep_n = sum(s.prep_stock.values()); stall_n = sum(s.stall_stock.values())
            if prep_n > 0 and stall_n < cap and s.pickup_owner is None:
                if prep_n >= carry or counting or stall_n == 0:
                    out.append(('pickup', None, 3.4 if counting else 1.6))
            target = s.stock_target()
            pending = sum(1 for k, j in s.jobs.items() if j.get('stock') and j['stage'] not in ('stocked', 'lost'))
            have = prep_n + stall_n + pending
            if have < target and (pending < s.bg_limit() or counting):
                items = s.bell.get('stallItems') or []
                if items:
                    waiting = {}
                    for g in s.queue:
                        if g.kind == 'student':
                            waiting[g.orders[0]] = waiting.get(g.orders[0], 0) + 1
                    def lack(x):
                        mine = s.prep_stock.get(x, 0) + s.stall_stock.get(x, 0) + sum(
                            1 for k, j in s.jobs.items() if j.get('stock') and j['dish'] == x and j['stage'] not in ('stocked', 'lost'))
                        return (mine - waiting.get(x, 0), mine)
                    d = min(items, key=lack)
                    out.append(('stock', d, s.stock_priority(counting)))
        if s.handoff_on and role == 'back':
            for key, cell in s.ready.items():
                if key in s.claimed:
                    continue
                j = s.jobs.get(key)
                if j and j['stage'] == 'passed' and s.job_back_pending(j) and (j['group'] is None or j['group'].state == 'seated'):
                    out.append(('passpick', key, 4.3))
                elif j and j['stage'] == 'ready' and j['group'] is not None and j['group'].state == 'seated':
                    # 後場空檔幫忙送已經做好的菜；優先度低於備料
                    out.append(('passpick', key, 0.9))
                elif j and j['stage'] == 'passed' and not s.job_back_pending(j) and (j['group'] is None or j['group'].state == 'seated'):
                    # 後場空檔幫忙做完前場的部分並送出；優先度低於備料
                    out.append(('helppick', key, 0.8))
        for key, j in s.open_jobs():
            if key in s.claimed: continue
            if key in s.ready:
                continue
            g = j['group']
            bg = g is None
            urg = 0.0 if bg else s.urgency(g)
            if j['stage'] == 'ready':
                if role == 'back':
                    out.append(('topass', (key, j), 4.5 + urg))
                else:
                    out.append(('deliver', (key, j), 4 + urg + (3.0 if g is not None and g.kind == 'feast' else 0)))
            elif j['stage'] == 'dumb':
                dst = j.get('dumbDst', 1)
                # 優先交給已經在目的樓層、而且現在有空的玩家；目的樓層的人都在忙時，交給離目的側最近的空閒玩家
                on_dst = [p for p in s.players if s.grid.screen_of(p['pos']) == dst and (p is pl or (p['hold'] is None and not p['task']))]
                if on_dst:
                    if pl not in on_dst:
                        continue
                else:
                    # 目的樓層沒有空閒玩家：只在空閒玩家之間比，誰離目的側最近誰去拿
                    free = [p for p in s.players if p is pl or (p['hold'] is None and not p['task'])]
                    d = s.grid.dist(pl['pos'], s.dumb_sides.get(dst, set()))
                    best = min((s.grid.dist(p['pos'], s.dumb_sides.get(dst, set())) or 0) for p in free)
                    if d is None or d > best + 1e-9:
                        continue
                out.append(('dumbpick', (key, j), 6.2 + urg))
            elif j['stage'] in ('new', 'cook'):
                if j['stage'] == 'cook' and s.part_blocked(j):
                    continue
                if s.job_stove_blocked(j):
                    continue
                if s.handoff_on and j['stage'] != 'passed' and role == 'front' and s.job_back_pending(j) and not s.front_can_start(j):
                    continue
                if s.handoff_on and role == 'back' and not s.job_back_pending(j):
                    # 後場空檔幫忙做前場的菜（優先度低於自己的備料）
                    if not bg and j['stage'] in ('new', 'cook'):
                        out.append(('helpcook', (key, j), 0.5 + urg))
                    continue
                if bg:
                    if j.get('stock') and s.bell:
                        out.append(('cook', (key, j), max(0.6, s.stock_priority(bool(s.bell_started - s.bell_rung)) - 0.2)))
                    else:
                        out.append(('cook', (key, j), 0.6))
                    continue
                pri = 1 + urg + (3.0 if g.kind == 'feast' else 0)
                out.append(('cook', (key, j), pri))
        # 補貨：R 或 L 剩 1 份以下，就去它配對的 U 抱一箱，送到那一格補 3 份
        if s.stock_on and role != 'back':
            busy_targets = {tuple(pl2['task'][1]) for pl2 in s.players if pl2.get('task') and pl2['task'][0] == 'restock'}
            low = [c for c, n in s.station_stock.items() if n <= 1 and c not in busy_targets]
            if low:
                tgt = min(low, key=lambda c: s.station_stock[c])
                pri = 1.5
                if s.station_stock[tgt] == 0:
                    item = s.station_item.get(tgt)
                    wanted = any(j['group'] is not None and j['group'].state == 'seated' and j['stage'] not in ('served', 'lost')
                                 and (j['dish'] == item or (s.grid.at.get(tgt) == 'L' and item))
                                 for j in s.jobs.values())
                    # 空了而且有客人在等這一樣：補貨優先於開始新的菜
                    pri = 5.2 if wanted else 3.6
                out.append(('restock', tgt, pri))
        # 2-4 前場：從傳遞檯 = 拿後場做好或備好的東西
        if s.handoff_on and role == 'front':
            for key, cell in s.ready.items():
                if key in s.claimed:
                    continue
                j = s.jobs.get(key)
                if j and (j['group'] is None or j['group'].state == 'seated') and j['stage'] in ('ready', 'passed') and not (j['stage'] == 'passed' and s.job_back_pending(j)):
                    g = j['group']
                    urg = s.urgency(g)
                    out.append(('passpick', key, 4.3 + urg))
        return out

    def front_can_start(s, j):
        """前場可以先做這個工作裡屬於前場的部分（例如先煎吐司），不必等後場。"""
        if j.get('parts') is None:
            rc = RECIPES.get(j['dish']) or {'parts': []}
            parts = [{'steps': list(p.get('steps', [])), 'done': 0, 'got': p.get('item') is None, 'finished': False, 'item': p.get('item')} for p in rc.get('parts', [])]
        else:
            parts = j['parts']
        for p in parts:
            if p['finished'] or p.get('onStove'):
                continue
            if s.part_needs_front(p) and not s.part_needs_back(p):
                return True
            if s.part_needs_front(p) and p['got'] and p['done'] < len(p['steps']) and p['steps'][p['done']] in COOK_STEPS:
                return True
        return False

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
        pl['kind_busy'] = 'walk'
        return True

    def act(s, sec):
        return sec / s.eff

    def release_lost_stoves(s):
        for c, ck in list(s.cookers.items()):
            if not ck or ck.get('key') is None:
                continue
            j = s.jobs.get(ck['key'])
            if j is None or j['stage'] == 'lost' or (j['group'] is not None and j['group'].state not in ('seated',)):
                ck['part']['onStove'] = False
                s.cookers[c] = None
                s.claimed.discard(ck['key'])
                for pl in s.players:
                    if pl['hold'] == ('cook', ck['key']) or pl['hold'] == ('dish', ck['key']):
                        pl['hold'] = None


    def first_target(s, pl, kind, data):
        g = s.grid
        try:
            if kind == 'host':
                return None  # 帶位是原地兩下點擊，不用走路
            if kind == 'bus':
                return data['stand']
            if kind == 'wash':
                return g.stand(g.cells('W'))
            if kind == 'restock':
                return g.stand([s.supply_of[tuple(data)]])
            if kind == 'pickup':
                return g.stand(s.prep)
            if kind == 'drop':
                return g.stand(s.stall)
            if kind == 'collect':
                return g.stand([data[0]])
            if kind == 'passpick':
                return g.stand([s.ready[data]]) if data in s.ready else None
            if kind == 'dumbpick':
                return s.dumb_sides.get(data[1].get('dumbDst', 1), set())
            if kind in ('deliver', 'topass'):
                j = data[1]
                if kind == 'topass':
                    return g.stand(g.cells('='))
                return s.serve_targets(j['group']) if j['group'] is not None else None
            if kind == 'stock':
                return None
            if kind == 'cook':
                j = data[1]
                if j.get('parts') is None:
                    rc = RECIPES.get(j['dish']) or {'parts': []}
                    for part in rc.get('parts', []):
                        if part.get('item'):
                            cells = g.crate_cells(part['item'])
                            if cells:
                                return g.stand(cells)
                        steps = part.get('steps') or []
                        if steps:
                            return g.stand(s.stations_for(steps[0], part))
                    return None
                for p in j['parts']:
                    if p['finished'] or p.get('onStove'):
                        continue
                    if not p['got'] and p['item']:
                        cells = g.crate_cells(p['item'])
                        if cells:
                            return g.stand(cells)
                    if p['done'] < len(p['steps']):
                        return g.stand(s.stations_for(p['steps'][p['done']], p))
                return None
        except Exception:
            return None
        return None

    def decide(s, pl):
        if pl.get('helpFront') and pl['hold'] is None and not pl['task']:
            pl['helpFront'] = False
        c = s.candidates(pl)
        if not c:
            pl['idle'] += DT
            return
        # 距離成本：扣掉走到這個工作第一個目的地的時間（秒 × 0.12）
        scored = []
        for kind_, data_, pri_ in c:
            tgt = s.first_target(pl, kind_, data_)
            cost = 0.0
            if tgt:
                d = s.grid.dist(pl['pos'], tgt)
                if d is not None:
                    cost = 0.12 * d / s.walk_speed / s.eff
            scored.append((pri_ - cost, kind_, data_))
        scored.sort(key=lambda x: -x[0])
        _, kind, data = scored[0]
        if kind == 'continue':
            s.continue_hold(pl); return
        if kind == 'drop':
            st = s.grid.stand(s.stall)
            if pl['pos'] in st:
                cap = int(s.bell.get('stallCap', 6))
                while pl['batch'] and sum(s.stall_stock.values()) < cap:
                    d = pl['batch'].pop()
                    s.stall_stock[d] = s.stall_stock.get(d, 0) + 1
                    active = s.bell_started - s.bell_rung
                    for i in active:
                        if i < len(s.waves):
                            s.waves[i]['refillsDuringWave'] += 1
                pl['batch'] = []
                pl['busy'] = s.act(s.action)
                s.pickup_owner = None
            else:
                s.go(pl, st)
            return
        if kind == 'collect':
            c, key = data
            s.claimed.add(('collect', c))
            pl['task'] = ['collect', c, key]
            st = s.grid.stand([c])
            if pl['pos'] in st:
                return
            s.go(pl, st)
            return
        if kind == 'topass':
            key, j = data
            s.claimed.add(key)
            pl['hold'] = ('dish', key)
            s.continue_hold(pl)
            return
        if kind == 'pickup':
            s.pickup_owner = pl['id']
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
        if kind == 'helpcook':
            key, j = data
            if key in s.claimed or j['stage'] not in ('new', 'cook'):
                pl['task'] = None; return
            pl['helpFront'] = True
            kind = 'cook'
        if kind == 'helppick':
            key = data
            s.claimed.add(key)
            pl['task'] = ['helppick', key]
            s.go(pl, s.grid.stand([s.ready[key]]))
            return
        if kind == 'passpick':
            key = data
            s.claimed.add(key)
            pl['task'] = ['passpick', key]
            s.go(pl, s.grid.stand([s.ready[key]]))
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
            s.go(pl, s.grid.stand([s.supply_of[tuple(data)]]))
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
            st = s.dumb_sides.get(j.get('dumbDst', 1), set())
            if pl['pos'] not in st:
                s.go(pl, st)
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
            if s.dumb and s.n >= 2 and g is not None and g.table and s.grid.floors and not j.get('viaDumb'):
                src = s.grid.screen_of(pl['pos'])
                dst = g.table['screen']
                others_on_dst = any(p is not pl and s.grid.screen_of(p['pos']) == dst for p in s.players)
                if src != dst and others_on_dst and s.dumb_sides.get(src) and s.dumb_sides.get(dst):
                    st = s.dumb_sides[src]
                    if pl['pos'] in st:
                        j['viaDumb'] = True
                        j['stage'] = 'dumbwait'
                        j['dumbReady'] = s.t + 2.0
                        j['dumbDst'] = dst
                        s.dumb_log.append(('drop', src, dst))
                        pl['hold'] = None; s.claimed.discard(key)
                        pl['busy'] = s.act(s.action)
                    else:
                        s.go(pl, st)
                    return
            if False:
                passes = s.grid.cells('=')
                st = s.grid.stand(passes)
                if pl['pos'] in st:
                    cell = min(passes, key=lambda c: min((abs(c[0] - n[0]) + abs(c[1] - n[1]) for n in near(pl['pos'])), default=9))
                    s.ready[key] = cell
                    j['stage'] = 'ready'
                    pl['hold'] = None; s.claimed.discard(key)
                    pl['busy'] = s.act(s.action)
                    s.handoffs += 1
                else:
                    s.go(pl, st)
                return
            if s.handoff_on and s.role(pl) == 'front' and key in s.ready and not j.get('picked'):
                if pl['pos'] in s.grid.stand([s.ready[key]]):
                    j['picked'] = True
                    pl['busy'] = s.act(s.action)
                else:
                    s.go(pl, s.grid.stand([s.ready[key]]))
                return
            tg = s.serve_targets(g)
            if pl['pos'] in tg:
                s.ready.pop(key, None)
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
        if kind == 'topass':
            j = s.jobs[key]
            passes = s.grid.cells('=')
            st = s.grid.stand(passes)
            if not passes:
                pl['hold'] = ('dish', key); s.continue_hold(pl); return
            if pl['pos'] in st:
                cell = min(passes, key=lambda c: min((abs(c[0] - n[0]) + abs(c[1] - n[1]) for n in near(pl['pos'])), default=9))
                s.ready[key] = cell
                done_all = all(p['finished'] for p in (j['parts'] or []))
                j['stage'] = 'ready' if done_all else 'passed'
                pl['hold'] = None; s.claimed.discard(key)
                pl['busy'] = s.act(s.action)
                s.handoffs += 1
            elif not s.go(pl, st):
                pl['busy'] = 0.5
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
        if g.kind == 'feast':
            g.feast_paid = getattr(g, 'feast_paid', 0.0) + pr + tip
        pl['hold'] = None
        s.claimed.discard(key)
        pl['busy'] = s.act(s.action)
        if all(g.served):
            if g.kind == 'feast' and g.course + 1 >= len(s.feast['courses']) and not getattr(g, 'feast_bonus_done', False):
                # 第三道上齊就結算整桌獎勵，不等最後吃完，免得關卡結束前吃不完而拿不到
                g.feast_bonus_done = True
                if g.bonus_ok:
                    target = float(s.feast.get('bonusMul', 2.0)) * s.typical_six_group()
                    s.feast_bonus_paid = max(0.0, target - getattr(g, 'feast_paid', 0.0))
                    s.score += s.feast_bonus_paid
            if g.kind == 'feast':
                s.feast_delivered += 1
                s.feast_course_times.append((g.course, round(s.t - g.course_start, 2)))
            if g.table:
                g.eat_left = float(s.feast.get('eatSec', 6)) if g.kind == 'feast' else s.eat_sec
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
        # 冷藏櫃小菜：從放這種小菜的 R 拿一份。已經裝盤。小黃瓜、皮蛋豆腐之後還要切一下。
        # R 沒貨就不做這道，放下工作，讓玩家去補貨。
        if s.stock_on and j['dish'] in s.fridge_items and not j.get('fromFridge'):
            cells = [c for c in s.fridges if s.station_item.get(c) == j['dish']]
            stocked = [c for c in cells if s.station_stock.get(c, 0) > 0]
            if not stocked:
                s.supply_waits += 1
                s.claimed.discard(key); pl['hold'] = None
                pl['wait_stove'] = True
                return
            d = s.grid.dist_from(pl['pos'])
            def fd(c):
                vals = [d[x] for x in s.grid.stand([c]) if x in d]
                return min(vals) if vals else 999
            fc = min(stocked, key=fd)
            st = s.grid.stand([fc])
            if pl['pos'] in st:
                s.station_stock[fc] -= 1
                s.fridge_taken[fc] += 1
                then = (s.fridge_items.get(j['dish']) or {}).get('then')
                for p in j['parts']:
                    p['got'] = True
                    if then == 'chop':
                        p['steps'] = ['chop']; p['done'] = 0; p['finished'] = False
                    else:
                        p['done'] = len(p['steps']); p['finished'] = True
                j['fromFridge'] = True
                j['gotContainer'] = True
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
        role = s.role(pl)
        pend = [p for p in parts if not p['finished'] and not p.get('onStove')]
        def unattended_first(p):
            rest = p['steps'][p['done']:]
            return 0 if any(st in ('boil', 'grill', 'fry', 'stirfry', 'bake') for st in rest) else 1
        pend.sort(key=unattended_first)
        if s.handoff_on and role in ('back', 'front') and pend:
            if role == 'back':
                mine = [p for p in pend if s.part_needs_back(p) and not s.part_needs_front_now(p)]
            else:
                mine = [p for p in pend if not (s.part_needs_back(p) and not s.part_needs_front_now(p))]
            if not mine:
                # 自己負責的部分做完了：後場把半成品放到傳遞檯；前場若還缺後場的部分也放到傳遞檯
                if role == 'front' and j['stage'] != 'passed' and key not in s.ready:
                    pass
                j['stage'] = 'cook'
                pl['hold'] = ('topass', key)
                s.continue_hold(pl)
                return
            p = mine[0]
        else:
            p = pend[0] if pend else None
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
            if s.handoff_on and s.role(pl) == 'back':
                pl['hold'] = ('topass', key)
                s.continue_hold(pl)
                return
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
                # 新工作還沒開始時，優先拿自己這一層的食材箱
                if j.get('parts') and all(not q['got'] or q['item'] is None for q in j['parts']) and s.grid.floors:
                    same = [c for c in cells if s.grid.screen_of(c) == s.grid.screen_of(pl['pos'])]
                    if same:
                        cells = same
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
            if step == 'pour' and p.get('station') == 'L':
                # L 是 catalog 的 dispenser：點一下就拿到
                lcells = [c for c in cells if s.grid.at.get(c) == 'L'] or cells
                if s.drink_on:
                    stocked = [c for c in lcells if s.station_stock.get(c, 0) > 0]
                    if not stocked:
                        s.supply_waits += 1
                        s.claimed.discard(key); pl['hold'] = None
                        pl['wait_stove'] = True
                        return
                    lcells = stocked
                st = s.grid.stand(lcells)
                if pl['pos'] in st:
                    if s.drink_on:
                        here = [c for c in lcells if pl['pos'] in s.grid.stand([c])]
                        c = here[0] if here else lcells[0]
                        s.station_stock[c] -= 1
                        if s.station_stock[c] == 0:
                            s.drink_empty_events += 1
                    p['done'] += 1
                    p['finished'] = p['done'] >= len(p['steps'])
                    pl['busy'] = s.act(s.action)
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
                # 灶台都滿：放下這個工作，改做別的；等灶台的時間另外記
                s.claimed.discard(key); pl['hold'] = None
                pl['wait_stove'] = True
                return
            def dd(c):
                d = s.grid.dist(pl['pos'], s.grid.stand([c]))
                return 999 if d is None else d
            c = min(free, key=dd)
            st = s.grid.stand([c])
            if pl['pos'] in st:
                sec = CAT['process'].get(step, {}).get('sec', 10)
                if step == 'pour' and s.drink_on and c in s.station_stock and s.grid.at.get(c) == 'L':
                    if s.station_stock[c] <= 0:
                        s.supply_waits += 1
                        s.claimed.discard(key); pl['hold'] = None
                        pl['wait_stove'] = True
                        return
                    s.station_stock[c] -= 1
                    if s.station_stock[c] == 0:
                        s.drink_empty_events += 1
                s.cookers[c] = {'part': p, 'key': key, 'left': sec, 'done': False, 'over': 0.0, 'burns': CAT['process'].get(step, {}).get('burns', False)}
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
            if s.eff < 1.0 and s.prng.random() > s.eff + 0.1:
                # 不完美玩家：偶爾多想一下
                pl['busy'] = (1.0 - s.eff) * 1.5
                pl['kind_busy'] = 'hesitate'
                return
            s.decide(pl); return
        kind = task[0]
        if kind == 'host':
            g, tb, phase = task[1], task[2], task[3]
            if g.state != 'queued' or tb['state'] != 'free' or (tb['dirty'] and s.dirty_locks):
                tb['reserved'] = None; pl['task'] = None; s.claimed.discard(('host', g.id)); return
            # 企劃 §2.4：點候位組、再點桌子，原地兩下，約 2 × actionSec（依效率縮放）
            if phase == 0:
                pl['busy'] = s.act(2.0 * s.action)
                task[3] = 1
                return
            # 客人自己從門口 H 走到桌子；桌子先保留，客人走到才算入座
            if g in s.queue:
                s.queue.remove(g)
            g.state = 'walking'
            g.table = tb
            g.walk_left = s.guest_walk_time(tb)
            pl['task'] = None; s.claimed.discard(('host', g.id)); return
        if kind == 'bus':
            tb = task[1]
            tb.pop('bus', None)
            if tb['dirty']:
                n = tb['dirty']; tb['dirty'] = 0
                g = tb.get('group')
                if g is not None and getattr(g, 'await_clear', False) and g.state == 'seated':
                    s.advance_feast_course(g)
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
            cell = tuple(task[1])
            supply = s.supply_of[cell]
            if task[2] == 0:
                if pl['pos'] not in s.grid.stand([supply]):
                    if not s.go(pl, s.grid.stand([supply])):
                        pl['task'] = None
                    return
                pl['busy'] = s.act(s.action)  # 在配對的 U 抱起一箱
                task[2] = 1
                return
            if task[2] == 1:
                task[2] = 2
                s.go(pl, s.grid.stand([cell])); return
            if pl['pos'] in s.grid.stand([cell]):
                s.station_stock[cell] = min(s.station_cap, s.station_stock.get(cell, 0) + s.per_box)
                s.restocks += 1
                pl['busy'] = s.act(s.action)
                pl['task'] = None; return
            if not s.go(pl, s.grid.stand([cell])):
                pl['task'] = None
            return
        if kind == 'collect':
            c, key = task[1], task[2]
            s.claimed.discard(('collect', c))
            ck = s.cookers.get(c)
            pl['task'] = None
            if ck and ck['done'] and ck.get('key') == key:
                if pl['pos'] in s.grid.stand([c]):
                    s.collect(c)
                    pl['busy'] = s.act(s.action)
                    j = s.jobs.get(key)
                    if j and j['stage'] not in ('lost', 'served') and key not in s.claimed:
                        s.claimed.add(key)
                        pl['hold'] = ('cook', key)
                else:
                    pl['task'] = ['collect', c, key]
                    s.claimed.add(('collect', c))
                    s.go(pl, s.grid.stand([c]))
            return
        if kind == 'helppick':
            key = task[1]
            j = s.jobs.get(key)
            if key in s.ready and j and j['stage'] == 'passed' and (j['group'] is None or j['group'].state == 'seated'):
                s.ready.pop(key, None)
                s.claimed.add(key)
                pl['task'] = None
                pl['helpFront'] = True
                j['stage'] = 'cook'
                pl['hold'] = ('cook', key)
                s.cook_step(pl, key)
                return
            pl['task'] = None; return
        if kind == 'passpick':
            key = task[1]
            j = s.jobs.get(key)
            if key in s.ready and j and (j['group'] is None or j['group'].state == 'seated'):
                s.ready.pop(key, None)
                s.claimed.add(key)
                pl['task'] = None
                if j['stage'] == 'passed':
                    j['stage'] = 'cook'
                    pl['hold'] = ('cook', key)
                    s.cook_step(pl, key)
                else:
                    j['picked'] = True
                    pl['hold'] = ('dish', key)
                    s.continue_hold(pl)
                return
            s.claimed.discard(key)
            pl['task'] = None; return
        if kind == 'dumbpick':
            key = task[1]; j = s.jobs[key]
            st = s.dumb_sides.get(j.get('dumbDst', 1), set())
            if j['stage'] == 'dumb' and pl['pos'] in st:
                j['stage'] = 'ready'
                pl['hold'] = ('dish', key)
                s.claimed.add(key)
                s.dumb_log.append(('pick', s.grid.screen_of(pl['pos']), j.get('dumbDst', 1)))
                pl['task'] = None
                s.continue_hold(pl)
                return
            if j['stage'] == 'dumb' and s.go(pl, st):
                return
            s.claimed.discard(key)
            pl['task'] = None; return
        pl['task'] = None

    def note_occupy(s, g):
        if g.kind != 'dine' or getattr(g, 'seated_at', None) is None:
            return
        s.occupy.setdefault(g.size, []).append(s.t - g.seated_at)

    def advance_feast_course(s, g):
        courses = s.feast['courses']
        g.await_clear = False
        g.course += 1
        g.course_start = s.t
        g.orders = [s.feast_course_dish(g.course)] * courses[g.course][1]
        g.served = [False] * len(g.orders)
        cp = float(s.feast.get('coursePatience', 70))
        if s.solo_relief: cp = float(PLANNER['soloTwoZone'].get('banquetCoursePatience', 90))
        g.patience = cp; g.maxp = cp
        s.jobs_for(g)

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
                        # 企劃：收盤碗後才出下一道。桌上留下盤碗，玩家收桌後才上下一道。
                        if g.course + 1 < len(courses):
                            if tb and s.wash:
                                tb['dirty'] = len(g.orders)
                                g.await_clear = True
                                continue
                            s.advance_feast_course(g)
                            continue
                        g.state = 'left'; s.served_groups += 1
                        s.feast_group = None
                        if tb:
                            tb['state'] = 'free'; tb['group'] = None
                            tb['dirty'] = g.size if s.wash else 0
                        continue
                    g.state = 'left'; s.served_groups += 1
                    s.note_occupy(g)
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
            s.guest_walk_tick(DT)
            s.release_lost_stoves()
            for pl in s.players:
                if pl['busy'] > 0:
                    pl['busy'] -= DT
                    pl['time'][pl.get('kind_busy') or 'work'] += DT
                    continue
                pl['wait_stove'] = False
                pl['kind_busy'] = 'work'
                idle_before = pl['idle']
                s.finish_task(pl)
                if pl['idle'] > idle_before:
                    pl['time']['hesitate' if pl.get('hesitated') else 'idle'] += pl['idle'] - idle_before
                    pl['hesitated'] = False
                elif pl.get('wait_stove') and pl['busy'] <= 0:
                    pl['time']['waitStove'] += DT
                elif pl['busy'] > 0:
                    # 這一格剛開始一段走路、動作或猶豫
                    pl['time'][pl.get('kind_busy') or 'work'] += DT
                else:
                    # 決定下一步但這一格沒有移動或動作：算做事（決定）
                    pl['time']['work'] += DT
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
            'feastDelivered': s.feast_delivered,
            'feastSeated': s.feast_seated,
            'occupySec': {str(k): round(sum(v) / len(v), 1) for k, v in sorted(s.occupy.items()) if v},
            'feastFinished': bool(s.feast_delivered >= 3),
            'feastSpawned': s.feast_spawned,
            'waves': [dict(w) for w in s.waves],
            'fitTips': s.fit_bonus_count,
            'fridgeTaken': sum(s.fridge_taken.values()),
            'fridgeByCell': {f'{c[0]},{c[1]}': {'floor': s.grid.screen_of(c) + 1, 'item': s.station_item.get(c), 'taken': s.fridge_taken[c], 'left': s.station_stock.get(c, 0)} for c in s.fridges},
            'lostByKind': dict(s.lost_by_kind),
            'drinkEmptyEvents': s.drink_empty_events,
            'drinkLeft': {f'{c[0]},{c[1]}': n for c, n in s.station_stock.items() if s.grid.at.get(c) == 'L'},
            'timePct': {k: round(100.0 * sum(pl['time'][k] for pl in s.players) / (s.T * s.n), 1) for k in ('walk', 'work', 'waitStove', 'hesitate', 'idle')},
            'feastLog': dict(s.feast_log),
            'feastCourseTimes': list(s.feast_course_times),
            'dumbLog': list(getattr(s, 'dumb_log', [])),
            'restocks': s.restocks, 'supplyWaits': s.supply_waits,
            'handoffs': s.handoffs,
            'sixReplaced': s.six_replaced,
            'observedInterval': ((s.arrival_times[-1] - s.arrival_times[0]) / (len(s.arrival_times) - 1)) if len(s.arrival_times) > 1 else None,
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
        fit = float((lv.get('seating') or {}).get('fitTipBonus', 0) or 0)
        eat = (lv.get('sim') or {}).get('eatSec', CFG['table']['eatSec'])
        f.append(f'帶位取捨：近似（固定策略：最小可坐桌／隨機坐／最大空桌，選桌用獨立亂數；剛好坐滿小費 +{fit:.0%}、一般客人吃 {eat} 秒；詳見 reports/host-compare.md）')
    if feast_of(lv):
        fe = feast_of(lv)
        cs = fe.get('courses') or []
        counts = [c[1] for c in cs if isinstance(c, (list, tuple)) and len(c) > 1]
        if counts and len(set(counts)) == 1:
            portions = f'每道 {counts[0]} 份'
        elif counts:
            portions = '各道依序 ' + '／'.join(str(c) for c in counts) + ' 份，該道'
        else:
            portions = '每道'
        at = fe.get('atSec', 80)
        if isinstance(at, dict):
            at_text = '第 ' + '／'.join(f'{k} 人 {at.get(k, at.get("other", 80))} 秒' for k in ('1', '2', '3', '4') if str(k) in at or 'other' in at) + '出現'
        elif isinstance(at, list):
            at_text = '第 ' + '／'.join(f'{i + 1} 人 {v} 秒' for i, v in enumerate(at)) + '出現'
        else:
            at_text = f'第 {at} 秒出現'
        reserve = ''
        if fe.get('reserveFromSec') is not None:
            reserve = f"、從第 {fe['reserveFromSec']} 秒起保留 6 人桌直到辦桌客離開（期間一般 6 人組改成 4 人組）"
        f.append(f"辦桌：已模擬（{at_text}、{len(cs)} 道依序、{portions}上齊才吃、每道吃 {fe.get('eatSec', 12)} 秒、吃完桌上留盤碗，玩家收桌後才出下一道、每道耐心 {fe.get('coursePatience', 70)} 秒、入座期間一般客人間隔 ×{fe.get('regularIntervalMulWhileActive', 1.4)}、第三道上齊時結算整桌獎勵{reserve}）")
    if lv.get('curb') or 'k' in grid:
        f.append('路邊機車：已模擬（機車客停在騎樓外側空車位 k、1～2 樣、耐心 45 秒，玩家只能站在騎樓上交餐）')
    if lv.get('bell'):
        f.append('上課鐘：已模擬（開局起先在備餐檯 N 備貨，再從 N 一次最多搬 3 份到攤位 J；倒數開始學生從右側校門口走到攤位排隊、有貨自取、打鐘未拿到離開、攤位上限 6）')
    if lv.get('rush'):
        f.append('2-6 學生外帶潮：已模擬（時段內出客間隔 ×0.6、每單 1 樣）')
    if 'X' in grid:
        f.append('樓梯：近似（經過樓梯格每格多 1 格的走路時間，可用 sim.stairExtraCells 調整）')
    if 'V' in grid:
        f.append('送菜梯 V：近似（目的樓層有其他玩家時，放到來源樓層那一側，2 秒後在目的樓層那一側可取；單人自己搬）')
    if 'R' in grid:
        f.append('冷藏櫃 R：已模擬（企劃 alleyStock：每格 R 一種小菜，開局 3、上限 3，單人開局 6、上限 6；拿出來已裝盤，小黃瓜和皮蛋豆腐再到砧板切一下；沒有預做放回冷藏櫃）')
        if 'U' in grid:
            f.append('倉庫 U：已模擬（每台 R、L 由同一樓配對的 U 補貨；玩家到 U 抱一箱，送到對應那一格補 3 份；L 的存量規則和 R 相同；1-1 與早餐關飲料機不限量）')
    if lid == '2-4':
        f.append('2-4 前後場傳遞：已模擬（2 人以上時分工：前場人數＝人數−人數//2，其餘是後場；後場負責拿原料、切、組裝，做完自己的部分就放到傳遞檯 =；前場從 = 拿，負責煎、倒飲料，做好後送給客人。後場沒有備料時會幫忙前場。單人兩邊都做）')
    f.append('訂單份數：依企劃 orderRule，一般內用組每人一份；窗口每單 1～2 份（三分之二機率 1 份）；機車 1～2 份')
    f.append('空閒% 只算沒事做的時間；不完美玩家的猶豫、等灶台另外列在時間分配裡')
    return f


MAIN_EFF = 0.7


def cap_text(caps, n):
    if 'maxGroups' in caps:
        q = f'，候位上限 {caps["queueMax"]} 組' if caps.get('queueMax') is not None else ''
        return f'maxGroups {caps["maxGroups"]} 組（入座＋候位＋走向桌子的內用組{q}）'
    if 'queueWait' in caps:
        return f'{caps["tables"]} 桌，桌滿時門外最多再等 6 組'
    if 'groups' in caps:
        return f'最多 {caps["groups"]} 組（{caps["tables"]} 桌＋候位 {caps["queueMax"]}）'
    parts = [f'窗口排隊最多 {caps.get("windowQueue", 6)} 組']
    if 'seats' in caps:
        parts.append(f'內用 {caps["seats"]} 位')
    if 'curbSpots' in caps:
        parts.append(f'路邊 {caps["curbSpots"]} 個車位')
    if 'stallWave' in caps:
        parts.append(f'上課鐘一波 {caps["stallWave"]} 位學生、攤位最多放 {caps["stallCap"]} 份')
    return '、'.join(parts)


def course_avg(runs):
    by = {}
    for r in runs:
        for c, dt in r.get('feastCourseTimes') or []:
            by.setdefault(int(c), []).append(dt)
    return {str(c + 1): round(sum(v) / len(v), 1) for c, v in sorted(by.items())}


def simulate_level(lv, seeds, players=(1, 2, 3, 4), strategies=('smallest',), efficiency=MAIN_EFF, perfect_ref=True):
    rows = []
    for strat in strategies:
        for n in players:
            runs = [Sim(lv, n, 1000 + i, strat, efficiency).run() for i in range(seeds)]
            avg = lambda k: sum(r[k] for r in runs) / len(runs)
            idle = [sum(r['idlePct'][i] for r in runs) / len(runs) for i in range(n)]
            stars, src = stars_for(lv, n)
            obs = [r['observedInterval'] for r in runs if r['observedInterval'] is not None]
            waves = []
            if runs[0]['waves']:
                for w in range(len(runs[0]['waves'])):
                    waves.append({k: round(sum(r['waves'][w][k] for r in runs) / len(runs), 2)
                                  for k in ('arrived', 'served', 'left', 'refillsDuringWave', 'stallAtStart', 'prestaged')})
            perfect = None
            if perfect_ref and n == 1:
                pr = [Sim(lv, 1, 1000 + i, strat, 1.0).run() for i in range(seeds)]
                perfect = {'score': round(sum(r['score'] for r in pr) / len(pr), 1),
                           'lost': round(sum(r['groupsLost'] for r in pr) / len(pr), 2)}
            rows.append({
                'strategy': strat,
                'efficiency': efficiency,
                'players': n,
                'totalCustomers': round(avg('totalCustomers'), 1),
                'totalGroups': round(avg('totalGroups'), 1),
                'arrivalIntervalSec': round(Sim(lv, n, 1, strat).interval, 1),
                'observedIntervalSec': round(sum(obs) / len(obs), 1) if obs else None,
                'avgGroupSize': round(avg('avgGroupSize'), 2),
                'maxConcurrent': round(avg('maxConcurrent'), 1),
                'maxConcurrentGroups': round(avg('maxConcurrentGroups'), 1),
                'caps': runs[0]['caps'],
                'dishesCompleted': round(avg('dishesCompleted'), 1),
                'groupsLost': round(avg('groupsLost'), 2),
                'idlePct': [round(x, 1) for x in idle],
                'score': round(avg('score'), 1),
                'stars': stars,
                'feastCourses': round(avg('feastCourses'), 2),
                'feastAllThreeRate': round(sum(1 for r in runs if r['feastFinished']) / len(runs), 2),
                'feastSeatedRate': round(sum(1 for r in runs if r['feastSeated']) / len(runs), 2),
                'feastDelivered': round(avg('feastDelivered'), 2),
                'feastCourseAvgSec': course_avg(runs),
                'waves': waves,
                'fitTips': round(avg('fitTips'), 2),
                'fridgeTaken': round(avg('fridgeTaken'), 1),
                'restocks': round(avg('restocks'), 1),
                'supplyWaits': round(avg('supplyWaits'), 1),
                'handoffs': round(avg('handoffs'), 1),
                'sixReplaced': round(avg('sixReplaced'), 1),
                'perfectSolo': perfect,
                'arrivalsBlocked': round(avg('arrivalsBlocked'), 1),
                'timePct': {k: round(sum(r['timePct'][k] for r in runs) / len(runs), 1) for k in ('walk', 'work', 'waitStove', 'hesitate', 'idle')},
                'lostByKind': {k: round(sum(r['lostByKind'].get(k, 0) for r in runs) / len(runs), 2) for k in sorted(set().union(*[set(r['lostByKind']) for r in runs]))},
                'fridgeByCell': {c: {'floor': runs[0]['fridgeByCell'][c]['floor'],
                                     'item': runs[0]['fridgeByCell'][c].get('item'),
                                     'left': round(sum(r['fridgeByCell'][c]['left'] for r in runs) / len(runs), 2),
                                     'taken': round(sum(r['fridgeByCell'][c]['taken'] for r in runs) / len(runs), 2)}
                                 for c in runs[0]['fridgeByCell']},
                'drinkEmptyEvents': round(avg('drinkEmptyEvents'), 2),
                'restocks': round(avg('restocks'), 1),
            })
    perfect = []
    if feast_of(lv) and 'smallest' in strategies and efficiency != 1.0:
        for n in players:
            rs = [Sim(lv, n, 1000 + i, 'smallest', 1.0).run() for i in range(seeds)]
            perfect.append({'players': n,
                            'feastSeatedRate': round(sum(1 for r in rs if r['feastSeated']) / len(rs), 2),
                            'feastDelivered': round(sum(r['feastDelivered'] for r in rs) / len(rs), 2),
                            'feastAllThreeRate': round(sum(1 for r in rs if r['feastFinished']) / len(rs), 2),
                            'feastCourseAvgSec': course_avg(rs),
                            'score': round(sum(r['score'] for r in rs) / len(rs), 1)})
    return {'id': lv.get('id'), 'example': bool(lv.get('example')), 'levelSec': Sim(lv, 1, 1).T, 'seeds': seeds,
            'efficiency': efficiency, 'rows': rows, 'flags': flags_for(lv),
            'hasFeast': feast_of(lv) is not None, 'hasBell': bool(lv.get('bell')), 'feastPerfect': perfect}


def star_text(row):
    st = row['stars']
    if not st: return '未校正', '—'
    full = st.get('fullScore')
    th = st.get('thresholds')
    if not th: return '未校正', '—'
    got = sum(1 for x in th if x is not None and row['score'] >= x)
    fb = '，退而求其次' if st.get('fallback') else ''
    return '/'.join('—' if x is None else str(x) for x in th) + (f'（完美玩家平均分 {full}{fb}）' if full else ''), f'{got}★'


def fmt(results):
    out = ['# 1～4 人模擬報告', '',
           '主表玩家效率 0.7（一般玩家）。效率同時影響走路與動作速度（時間 ÷ 效率），效率 <1 時偶爾多停頓。',
           '單人另列完美玩家（效率 1.0）參考，用來判斷單人能否過關。', '',
           '時間參數來源：' + '；'.join(f'{k}={v[1]}（{v[0]}）' for k, v in TIMING_SOURCES.items()), '']
    for r in results:
        tag = '（範例，非正式關卡）' if r['example'] else ''
        out.append(f'## {r["id"]}{tag}　關卡 {r["levelSec"]:.0f} 秒，{r["seeds"]} 個種子平均，玩家效率 {r.get("efficiency", 1.0)}')
        out.append('')
        out.append('| 策略 | 人數 | 客人總數 | 設定出客間隔（秒） | 實際平均出客間隔（秒） | 平均一組幾人 | 同時在場最多（組） | 同時在場最多（人） | 同時在場上限 | 完成份數 | 流失組數 | 各玩家空閒% | 得分 | 星線 1★/2★/3★ | 平均達星 |')
        out.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        for x in r['rows']:
            idle = ' / '.join(f'{v:.1f}' for v in x['idlePct'])
            st, got = star_text(x)
            sname = {'smallest': '最小可坐桌', 'random': '隨機坐', 'largest': '最大空桌'}.get(x['strategy'], x['strategy'])
            out.append(f'| {sname} | {x["players"]} | {x["totalCustomers"]} | {x["arrivalIntervalSec"]} | {x["observedIntervalSec"]} | {x["avgGroupSize"]} | {x["maxConcurrentGroups"]} | {x["maxConcurrent"]} | {cap_text(x["caps"], x["players"])} | {x["dishesCompleted"]} | {x["groupsLost"]} | {idle} | {x["score"]} | {st} | {got} |')
        out.append('')
        for x in r['rows']:
            if x['players'] == 1 and x.get('perfectSolo') and x['strategy'] == 'smallest':
                ps = x['perfectSolo']
                st = x['stars'] or {}
                th = (st.get('thresholds') or [None])[0]
                verdict = ''
                if th is not None:
                    verdict = f'；效率 0.7 單人{"達到" if x["score"] >= th else "未達到"} 1★，完美玩家{"達到" if ps["score"] >= th else "未達到"} 1★（1★ {th}）'
                out.append(f'- 單人參考：效率 0.7 得分 {x["score"]}、流失 {x["groupsLost"]}；完美玩家（效率 1.0）得分 {ps["score"]}、流失 {ps["lost"]}{verdict}')
        if r.get('hasFeast'):
            fs = [x for x in r['rows'] if x['strategy'] == 'smallest']
            out.append('- 辦桌三道都完成的比例：' + '、'.join(f'{x["players"]} 人 {x["feastAllThreeRate"]:.0%}（辦桌客入座 {x["feastSeatedRate"]:.0%}，平均上齊 {x["feastDelivered"]} 道）' for x in fs))
        if r.get('hasBell'):
            for x in r['rows']:
                if x['strategy'] != 'smallest' or not x['waves']:
                    continue
                txt = '；'.join(f'第 {i + 1} 波 來 {w["arrived"]}、拿到 {w["served"]}、沒拿到離開 {w["left"]}（倒數開始時攤位 {w["stallAtStart"]} 份、備餐檯 {w["prestaged"]} 份、倒數期間補上攤位 {w["refillsDuringWave"]} 份）'
                               for i, w in enumerate(x['waves']))
                out.append(f'- 上課鐘 {x["players"]} 人：{txt}')
        hosting = [x for x in r['rows'] if x['strategy'] == 'random']
        if hosting:
            out.append('')
            out.append('帶位策略比較（效率 0.7）：')
            out.append('')
            out.append('| 人數 | 最小可坐桌 得分 | 隨機坐 得分 | 最小可坐桌 流失組 | 隨機坐 流失組 | 最小可坐桌 剛好坐滿組數 | 隨機坐 剛好坐滿組數 |')
            out.append('|---|---|---|---|---|---|---|')
            for x in hosting:
                y = next(z for z in r['rows'] if z['strategy'] == 'smallest' and z['players'] == x['players'])
                out.append(f'| {x["players"]} | {y["score"]} | {x["score"]} | {y["groupsLost"]} | {x["groupsLost"]} | {y["fitTips"]} | {x["fitTips"]} |')
        for f in r['flags']:
            out.append(f'- {f}')
        out.append('')
    return '\n'.join(out) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='*')
    ap.add_argument('--seeds', type=int, default=12)
    ap.add_argument('--strategy', default='both', choices=['smallest', 'random', 'largest', 'both', 'all'])
    ap.add_argument('--efficiency', type=float, default=MAIN_EFF)
    ap.add_argument('--json'); ap.add_argument('--md')
    a = ap.parse_args(argv)
    files = [pathlib.Path(f) for f in a.files] or sorted(DRAFTS.glob('*.json'))
    if not files:
        print(f'沒有草稿：{DRAFTS.relative_to(ROOT).as_posix()} 目前沒有 json')
        return 0
    results = []
    for f in files:
        lv = json.loads(f.read_text(encoding='utf-8'))
        if lv.get('partial'):
            continue
        hosting = (lv.get('seating') or {}).get('mode') == 'player'
        if hosting and a.strategy == 'all':
            strats = ('smallest', 'random', 'largest')
        elif hosting and a.strategy == 'both':
            strats = ('smallest', 'random')
        else:
            strats = ('smallest',) if a.strategy in ('both', 'all') else (a.strategy,)
        results.append(simulate_level(lv, a.seeds, strategies=strats, efficiency=a.efficiency))
    text = fmt(results)
    print(text, end='')
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if a.md:
        pathlib.Path(a.md).write_text(text, encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
