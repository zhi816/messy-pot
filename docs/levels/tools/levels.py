#!/usr/bin/env python3
"""一鍋亂關卡工具（只用標準函式庫）。

  python3 -I docs/levels/tools/levels.py check          檢查所有關卡檔，有錯就以非 0 結束
  python3 -I docs/levels/tools/levels.py write          重算工作量、出單、M、星線，寫回關卡檔的 generated
  python3 -I docs/levels/tools/levels.py tune [場數] [關卡…]  用模擬重定星線（starTune），再重算 generated
  python3 -I docs/levels/tools/levels.py sim [場數] [關卡…]  用真實地圖模擬 1–4 人、四種程度的過關率

模擬是估計，不是實測；玩家程度的數字都是假設，見 SK。
"""
import heapq, json, math, pathlib, random, sys
from collections import deque
from multiprocessing import Pool

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE.parent / 'data'
CFG = json.loads((HERE.parent.parent / 'design' / 'scoring.v1.json').read_text(encoding='utf-8'))
CAT = json.loads((DATA / 'catalog.json').read_text(encoding='utf-8'))
ik = lambda d: {int(k): v for k, v in d.items()}
EFF, INIT, CAP, PCT = (ik(CFG[k]) for k in ('playerEfficiency', 'initialOrders', 'maxOrders', 'starRatio'))
STAGE = ik(CFG['stages']); PAT = CFG['patience']; WK = CFG['work']; ST = CFG['stationSec']
LOST, BURN = CFG['penalty']['customerLeft'], CFG['penalty']['burnt']
NC = CFG['namedCheckout']; CT = CFG['customerTypes']; SPEED = WK['walkCellsPerSec']; PROC = CAT['process']; REC = CAT['recipes']; TILE = CAT['tiles']
r5 = lambda x: int(5 * math.floor(x / 5 + .5))
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
INTERACT = {'counter', 'board', 'pot', 'wok', 'griddle', 'fryer', 'drinks', 'oven', 'dispenser', 'cooler', 'supply', 'bowls', 'assemble', 'prep', 'stall', 'breading', 'buffet', 'sink', 'rack', 'hatch', 'trash', 'table', 'chair', 'entrance', 'belt', 'crate'}
KINDS = CAT['tableKinds']; NARROW = set(CAT.get('narrow', {}))
BELT_CELLS_PER_SEC = 1.0
# 畫面與泡泡幾何（對齊 src/client/play/model/view.ts 與 drafts/check.py）
TILE_M, TOP_M, WALL_M = .75, .52, .62
SIN50, COS50 = math.sin(math.radians(50)), math.cos(math.radians(50))
HEAD_M, CHIN_M, BODY_M, DOOR_M = 1.0, .5, .3, 1.0
PLATE_M, FOOD_M, REACH_M = .42, .56, .17
SCREENS_SPEC = {'667×375': (667, 375, 1, 5, 48, 40), '667×325': (667, 325, .9, 3, 44, 36)}
B_H, B_PIE, B_ITEM, B_EDGE, B_TRIES = 34, 24, 26, 12, 60000

def price(r):
    rc = REC[r]
    return sum(CFG['price']['perIngredient'] + CFG['price']['perStep'] * len(p['steps']) for p in rc['parts']) + (CFG['price']['perStep'] if rc.get('cook') else 0)
def tip(p, left):
    for b in CFG['tip']:
        if left > b['patienceAbove']: return r5(p * b['rate'])
    return 0

class Map:
    def __init__(s, lv):
        s.lv = lv; s.g = lv['grid']; s.H = len(s.g); s.W = len(s.g[0]); s.floor = set(); s.st = {}
        for y, row in enumerate(s.g):
            for x, c in enumerate(row):
                k = 'crate' if c.isdigit() else 'buffet' if c in lv.get('buffet', {}) else TILE[c]['kind'] if c in TILE else None
                if k in ('floor', 'dining', 'host', 'stairs'): s.floor.add((x, y))
                elif k not in ('wall', 'outside'): s.st[(x, y)] = (k, lv['crates'].get(c) if c.isdigit() else lv['buffet'][c]['dish'] if k == 'buffet' else None)
        s.acc = {p: [(p[0] + dx, p[1] + dy) for dx, dy in N4 if (p[0] + dx, p[1] + dy) in s.floor] for p in s.st}
        s.dist = {c: s.bfs(c) for c in s.floor}
        s.by = {}
        for p, (k, it) in s.st.items():
            if s.acc[p]:
                s.by.setdefault(k if k != 'crate' else 'crate:' + str(it), []).append(p)
                if k == 'buffet': s.by.setdefault('buffet:' + str(it), []).append(p)
                if k == 'dispenser':
                    ch = s.g[p[1]][p[0]]
                    offered = lv.get('dispensers', {}).get(ch) or [rid for rid, rc in REC.items() if rc.get('dispense', {}).get('tile') == ch]
                    for rid in offered: s.by.setdefault('dispenser:' + rid, []).append(p)
        s.puts = s.by.get('counter', []) + (s.by.get('hatch', []) if lv['service'] in ('table', 'buffet') else [])
        s.belts = s.belt_links()
    def bfs(s, a, blocked=()):
        d = {a: 0}; q = deque([a])
        while q:
            c = q.popleft()
            for dx, dy in N4:
                n = (c[0] + dx, c[1] + dy)
                if n in s.floor and n not in d and n not in blocked: d[n] = d[c] + 1; q.append(n)
        return d
    def to(s, c, p):
        """從格子 c 走到能用工作站 p 的最近格子：(步數, 格子)"""
        d = s.dist[c]; b = min(((d.get(a, 999), a) for a in s.acc[p]), default=(999, c)); return b
    def near(s, c, ps): return min(ps, key=lambda p: s.to(c, p)[0])
    def belt_links(s):
        """輸送帶：放在哪一格 → 最後停在哪一格、要幾秒"""
        o = {}
        for p, (k, _) in s.st.items():
            if k != 'belt': continue
            q = p; n = 0
            while True:
                d = TILE[s.g[q[1]][q[0]]]['dir']; e = (q[0] + d[0], q[1] + d[1])
                if s.st.get(e, ('',))[0] != 'belt' or n > 40: break
                q = e; n += 1
            o[p] = (q, n / BELT_CELLS_PER_SEC)
        return o

# ---------- 工作量 W：一個人照最順的路線做一次 ----------
def eff_container(lv, rc):
    if rc['container'] == 'none': return 'none'
    c = lv.get('container')
    return c if c and c in rc.get('containers', [rc['container']]) else rc['container']

def work_recipe(m, r):
    """回傳秒數。大鍋菜的烹煮工作平均分給每一份。"""
    lv = m.lv; rc = REC[r]; walk = lambda n: n * WK['walkFactor'] / SPEED; A = WK['actionSec']
    serve = (m.by.get('chair') or m.by['table']) if lv['service'] in ('table', 'buffet') else m.by['hatch']
    best = 1e9
    for sv in serve if lv['service'] == 'counter' else serve[:1]:
        c0 = m.acc[sv][0]; t = 0; c = c0; ends = []
        if lv['service'] == 'buffet' and rc['container'] != 'none':
            bf = m.by.get('buffet:' + r) or m.by.get('buffet', [])
            slot = m.near(c, bf)
            for part in rc['parts']:
                s = m.near(c, m.by['crate:' + part['item']]); n, c = m.to(c, s); t += walk(n) + A
                for st in part['steps']:
                    p = PROC[st]; s = m.near(c, m.by[p['station']]); n, c = m.to(c, s)
                    t += walk(n) + A + p['sec'] * (1 if p['attended'] else WK['unattendedRatio'])
                n, c = m.to(c, slot); t += walk(n) + A
            k = sum(m.to(c0, x)[0] for x in serve) / len(serve)
            ra = m.near(c0, m.by['rack']); t += 2 * walk(max(k, m.to(c0, ra)[0])) + 2 * A
            if lv['features']['wash']:
                w = m.near(c0, m.by['sink']); t += 2 * walk(m.to(c0, w)[0]) + 2 * A + ST['wash']
            best = min(best, t); continue
        if rc.get('dispense'):
            ds = m.by.get('dispenser:' + r) or m.by.get('dispenser', [])
            s = m.near(c, ds); n, c = m.to(c, s); t += walk(n) + A
            n, _ = m.to(c, sv); t += walk(n) + A
            if lv['service'] == 'table':
                k = sum(m.to(c0, x)[0] for x in serve) / len(serve); t += 2 * walk(max(k, 3)) + 2 * A
            best = min(best, t); continue
        if rc.get('cook'):
            asm = m.near(c, m.by['counter'])
            for part in rc['parts']:
                s = m.near(c, m.by['crate:' + part['item']]); n, c = m.to(c, s); t += walk(n) + A
                for st in part['steps']:
                    p = PROC[st]; s = m.near(c, m.by[p['station']]); n, c = m.to(c, s)
                    t += walk(n) + A + p['sec'] * (1 if p['attended'] else WK['unattendedRatio'])
                n, c = m.to(c, asm); t += walk(n) + A
            p = PROC[rc['cook']]; ov = m.near(c, m.by[p['station']]); n, c = m.to(c, ov)
            t += walk(n) + A + p['sec'] * (1 if p['attended'] else WK['unattendedRatio'])
            ra = m.near(c, m.by['rack']); n, c = m.to(c, ra); t += walk(n) + A
            n, c = m.to(c, ov); t += walk(n) + A
            n, _ = m.to(c, sv); t += walk(n) + A
            cont = eff_container(lv, rc)
            if lv['service'] == 'table':
                k = sum(m.to(c0, x)[0] for x in serve) / len(serve); t += 2 * walk(max(k, 3)) + 2 * A
            if lv['features']['wash'] and cont != 'none' and CAT['containers'][cont]['reusable']:
                w = m.near(c0, m.by['sink']); t += 2 * walk(m.to(c0, w)[0]) + 2 * A + ST['wash']
            best = min(best, t); continue
        for part in rc['parts']:
            pt = 0; c_list = m.by.get('crate:' + part['item'])
            if not c_list and any(pr['item'] == r for pr in lv.get('stock', {}).get('pairs', [])):
                c_list = m.by.get('cooler', [])
            s = m.near(c, c_list); n, c = m.to(c, s); pt += walk(n) + A
            for st in part['steps']:
                p = PROC[st]; s = m.near(c, m.by[p['station']]); n, c = m.to(c, s)
                pt += walk(n) + A + p['sec'] * (1 if p['attended'] else WK['unattendedRatio'])
            ends.append((s, bool(part['steps']))); t += pt / rc.get('batch', 1)
        if rc['container'] != 'none':
            ra_list = m.by.get('bowls' if rc['container'] == 'bowl' else 'rack') or m.by['rack']
            ra = m.near(c, ra_list); n, c = m.to(c, ra); t += walk(n) + A
        for s, done in ends: n, c = m.to(c, s); t += walk(n) + A
        n, _ = m.to(c, sv); t += walk(n) + A
        if lv['service'] == 'table':
            k = sum(m.to(c0, x)[0] for x in serve) / len(serve); t += 2 * walk(max(k, 3)) + 2 * A  # 點餐、收盤子各一趟
        if lv['features']['wash'] and CAT['containers'][rc['container']]['reusable']:
            w = m.near(c0, m.by['sink']); t += 2 * walk(m.to(c0, w)[0]) + 2 * A + ST['wash']
        best = min(best, t)
    return best

def order_price(o): return sum(price(r) for r in o)
def patience(w, stage): return min(PAT['maxSec'], max(PAT['minSec'], PAT['timesWork'] * w)) * stage['patienceFactor']

def batch(o, n):
    """一批一樣的東西在 n 人玩時留幾份，和 orders.ts 的 cycleOf 相同"""
    most = CT['batch']['byCrew'][str(n)]; return [r for i, r in enumerate(o) if o[:i].count(r) < most]

def party_size(full, n):
    """整桌客人在 n 人玩時來幾位，和 rules.ts 的 RULES.party.size 相同"""
    p = CT['party']; return min(full, max(p['minSize'], math.floor(full * p['sizeByCrew'][str(n)] + .5)))

def party_menu(cyc, k):
    """整桌客人點的幾種菜，和 orders.ts 的 partyMenu 相同"""
    out = []
    for i in range(len(cyc)):
        o = cyc[(k + i) % len(cyc)]
        if o not in out: out.append(o)
        if len(out) == CT['party']['dishKinds']: break
    return out

def plan(m, n, extra=0):
    """預定名單 [(秒, 訂單, 耐心)]、平均 W、基本間隔"""
    lv = m.lv; sg = STAGE[lv['index']]; T = sg['levelSec']; ch = lv.get('change') or {}
    cyc = [[batch(o, n) for o in c] for c in (lv['orderCycle'], ch.get('orderCycle', lv['orderCycle']))]; at = ch.get('atSec', 1e9)
    wr = {r: work_recipe(m, r) for c in cyc for o in c for r in o}
    ow = lambda o: sum(wr[r] for r in o); Ws = [sum(map(ow, c)) / len(c) for c in cyc]
    load = sg['load'] * lv.get('loadAdjust', {}).get(str(n), 1); gap = [W / (EFF[n] * load) for W in Ws]; pa = lv.get('patienceAdjust', {}).get(str(n), 1)
    out = []; k = [0, 0]; visits = list(lv.get('party', [])); group = []
    def put(t):
        h = t >= at
        if not group and visits and t >= visits[0]['atSec']:
            kinds = party_menu(cyc[h], k[h]); k[h] += len(kinds)
            group.extend(kinds[i % len(kinds)] for i in range(party_size(visits.pop(0)['size'], n)))
        if group: o = group.pop(0); out.append((t, o, patience(ow(o), sg) * pa)); return
        o = cyc[h][k[h] % len(cyc[h])]; k[h] += 1; he = lv.get('hurryEvery'); out.append((t, o, patience(ow(o), sg) * pa * (CT['hurry']['patienceFactor'] if he and len(out) % he == he - 1 else 1)))
    # 披薩館/自助餐照 CREW_REPORT 批次時間表 + 開店備料（問題 13），對齊 orders.ts planLevel
    crew_tt = lv['venue'] in ('corner-pizza', 'bay-buffet', 'alley-diner', 'breakfast-shop')
    prep = ([15, 12, 10, 8] if lv['index'] <= 2 and not lv.get('party') else [20, 16, 13, 10] if lv['index'] <= 4 and not lv.get('party') else [25, 20, 16, 12])[min(max(n, 1), 4) - 1] if crew_tt else 0
    later = lv['index'] >= 3
    sizes = [1] if n <= 1 else [1, 2] if n == 2 and later else [1] if n == 2 else [2] if n == 3 and later else [1, 2] if n == 3 else [2, 3] if later else [2]
    if not crew_tt: sizes = [1]
    for i in range(INIT[n]): put(prep + i * (2 if prep else 0))
    t = float(prep); bi = 0
    while True:
        cnt = sizes[bi % len(sizes)]; bi += 1
        f = next((r['gapFactor'] for r in lv.get('rush', []) if r['fromSec'] <= t < r['toSec']), 1)
        # 前慢後湧（問題 13，對齊 orders.ts）：前半間隔乘 0.95、後半乘 0.75，備料時間靠後半加密補回
        pace = 0.95 if prep and t < T / 2 else 0.75 if prep else 1
        t += gap[t >= at] * cnt * f * pace
        if t > T - max(CFG['lastOrderSec'], Ws[t >= at]): break
        for j in range(cnt): put(t + j * (2 if prep else 0))
    c = len(out)
    for i in range(extra): put(out[-1][0] + gap[at < 1e9])
    return out, c, Ws[-1], gap[0], wr

def target(pl): return sum(order_price(o) + tip(order_price(o), 1) for _, o, _ in pl)
def stars(M, n, lv): return [r5(M * q) for q in lv.get('starTune', {}).get(str(n), PCT[n])]

def generated(m):
    if 'sim' in m.lv:
        sim = m.lv['sim']
        old_players = m.lv.get('generated', {}).get('players', {})
        out = {'rulesVersion': CFG['rulesVersion'], 'levelSec': sim['levelSec'], 'players': old_players}
        cycles = list(m.lv['orderCycle']) + list(m.lv.get('change', {}).get('orderCycle', []))
        wr = {r: work_recipe(m, r) for o in cycles for r in o}
        out['workSec'] = {r: round(w, 3) for r, w in wr.items()}
        pat = sim['patienceSec']
        pat_val = pat.get('2', next(iter(pat.values()))) if isinstance(pat, dict) else pat
        out['patienceSec'] = [pat_val] * len(m.lv['orderCycle'])
        return out
    out = {'rulesVersion': CFG['rulesVersion'], 'levelSec': STAGE[m.lv['index']]['levelSec'], 'players': {}}
    for n in range(1, CFG['maxPlayers'] + 1):
        pl, k, W, gap, wr = plan(m, n); M = target(pl[:k])
        out['players'][str(n)] = {'intervalSec': round(gap, 1), 'orders': k, 'fullScore': M, 'stars': stars(M, n, m.lv)}
    out['workSec'] = {r: round(w, 3) for r, w in wr.items()}
    out['patienceSec'] = [round(p, 1) for _, _, p in pl[:len(m.lv['orderCycle'])]]
    return out

# ---------- 檢查 ----------
def cell_px(w, h, vw, vh, side=0, top=40, bottom=0, squash=.8): return min((vw - 2 * side) / w, (vh - top - bottom) / (h * squash))

def _project(v, x, y, z):
    dy, dz = y - v['ey'], z - v['ez']; far = -dy * SIN50 - dz * COS50; up = dy * COS50 - dz * SIN50
    return v['cx'] + v['f'] * x / far, v['cy'] - v['f'] * up / far

def _fit(sc, w, h, stand):
    W, H, u, gap, rail, _ = sc; wx = lambda c: (c - (w - 1) / 2) * TILE_M; wz = lambda r: (r - (h - 1) / 2) * TILE_M
    hx, hz = w * TILE_M / 2, h * TILE_M / 2
    pts = [(s * hx, y, z) for s in (-1, 1) for y, z in ((0, hz), (TOP_M, hz), (0, -hz), (WALL_M, -hz))]
    pts += [(wx(x) + s * .22, HEAD_M, wz(y)) for x, y in stand for s in (-1, 1)]
    l = (56 if any(x < 0 for x, _ in stand) else 5) * u; r = (56 if any(x >= w and y < 3 for x, y in stand) else 5) * u
    t = gap + (B_H + 8) * u * any(y < 0 for _, y in stand); b = rail + gap; f = H / 2 / math.tan(math.radians(15))
    lo, hi = max(math.dist(p, (0, 0, 0)) for p in pts) + .5, 200
    for _ in range(45):
        md = (lo + hi) / 2; v = dict(ey=md * SIN50, ez=md * COS50, f=f, cx=W / 2, cy=H / 2)
        xs, ys = zip(*(_project(v, *p) for p in pts))
        if max(xs) - min(xs) <= W - l - r and max(ys) - min(ys) <= H - t - b: hi = md
        else: lo = md
    v['cx'] += l + (W - l - r) / 2 - (min(xs) + max(xs)) / 2; v['cy'] += t + (H - t - b) / 2 - (min(ys) + max(ys)) / 2
    v['at'] = lambda x, y, high=0: _project(v, wx(x), high, wz(y))
    v['cell'] = _project(v, TILE_M / 2, TOP_M, 0)[0] - _project(v, -TILE_M / 2, TOP_M, 0)[0]
    return v

def _hud(sc):
    W, H, u, *_ = sc
    return {'分數': (6 * u, 6 * u, 92 * u, 52 * u), '左側按鈕': (6 * u, 64 * u, 44 * u, 96 * u),
            '時間': (W - 92 * u, 6 * u, 86 * u, 36 * u), '暫停': (W - 50 * u, 50 * u, 44 * u, 46 * u)}

_hit = lambda a, b, g=0: a[0] < b[0] + b[2] + g and b[0] < a[0] + a[2] + g and a[1] < b[1] + b[3] + g and b[1] < a[1] + a[3] + g

def _box_of(v, x, y, r, top, low, back=0, front=0):
    (cx, t), (_, b) = v['at'](x, y - back, top), v['at'](x, y + front, low); w = v['cell'] * r / TILE_M
    return (cx - w, t, 2 * w, b - t)

def _plate_at(seat, cells):
    x, y = seat; tx, ty = min((x + dx, y + dy) for dx, dy in N4 if (x + dx, y + dy) in cells)
    return tx + (x - tx) * .22, ty + (y - ty) * .22

def _cover(b, k):
    w = min(b[0] + b[2], k[0] + k[2]) - max(b[0], k[0]); h = min(b[1] + b[3], k[1] + k[3]) - max(b[1], k[1])
    return w * h / (k[2] * k[3]) if w > 0 and h > 0 else 0

def _bubbles(sc, v, seats, wide, door=None, plates=(), tops={}):
    W, H, u, gap, rail, _ = sc; w, h = wide * u, B_H * u; floor = H - rail - 18 * u
    boxes = list(_hud(sc).values()) + ([door] if door else [])
    heads = []; people = []
    for x, y in seats:
        (hx, top), (_, chin), (_, low) = v['at'](x, y, HEAD_M), v['at'](x, y, CHIN_M), v['at'](x, y, BODY_M)
        heads.append((hx - 12 * u, top, 24 * u, chin - top)); people.append((hx - 12 * u, top, 24 * u, low - top))
    opts = []; soft = lambda b: 45 * sum(_cover(b, k) for k in tops.values())
    for i, (l, top, hw, hh) in enumerate(heads):
        cx = l + hw / 2; o = []
        for lift in (0, 6, 14):
            for s in range(0, 9):
                for d in ((1, -1) if s else (1,)):
                    dx = d * s / 8 * (w / 2 - 12 * u)
                    o.append((abs(dx) + lift * 2, (cx - w / 2 + dx, top - (6 + lift) * u - h, w, h), (cx, top - 2 * u)))
        for far in (0, 8, 16):
            for dy in (0, -8, 8, -16, 16):
                for d in (1, -1):
                    bx = cx + (15 + far) * u if d > 0 else cx - (15 + far) * u - w
                    o.append((40 + far + abs(dy), (bx, top + hh / 2 - h / 2 + dy * u, w, h), (cx + d * 13 * u, top + hh / 2)))
        o = [(c + soft(b), b, tip) for c, b, tip in o if b[0] >= 4 and b[0] + w <= W - 4 and b[1] >= 3 and b[1] + h <= floor
             and not any(_hit(b, k, 2) for k in boxes) and not any(_hit(b, k) for j, k in enumerate(people) if j != i)
             and not any(_hit(b, k) for k in plates)]
        opts.append(sorted(o, key=lambda k: k[0]))
    lone = [seats[i] for i, o in enumerate(opts) if not o]
    if lone: return None, [(s, '單獨也放不下') for s in lone]
    order = sorted(range(len(seats)), key=lambda i: len(opts[i])); best = [1e9, None]; tries = [0]; deep = [0, None]
    def go(k, cost, got):
        if tries[0] > B_TRIES or cost >= best[0]: return
        if k == len(order): best[:] = [cost, dict(got)]; return
        i = order[k]
        for c, b, tip in opts[i]:
            if cost + c >= best[0]: break
            tries[0] += 1
            if any(_hit(b, g[0], 3) for g in got.values()): continue
            got[i] = (b, tip); go(k + 1, cost + c, got); del got[i]
        if k > deep[0]: deep[:] = [k, seats[i]]
    go(0, 0, {})
    if best[1] is None: return None, [(deep[1], '附近太擠')]
    return [best[1][i] for i in range(len(seats))], []

def _flood(start, cells):
    d = {start: 0}; q = deque([start])
    while q:
        c = q.popleft()
        for dx, dy in N4:
            n = (c[0] + dx, c[1] + dy)
            if n in cells and n not in d: d[n] = d[c] + 1; q.append(n)
    return d

def _near(p): return [(p[0] + dx, p[1] + dy) for dx, dy in N4]

def _screens_of(lv):
    return [tuple(s) for s in lv.get('screens', [[0, 0, len(lv['grid'][0]), len(lv['grid'])]])]

def _on_lane(lane):
    out = [tuple(lane[0])]
    for (ax, ay), (bx, by) in zip(lane, lane[1:]):
        if ax != bx and ay != by: raise ValueError('lane 只能走直線')
        while out[-1] != (bx, by):
            x, y = out[-1]; out.append((x + (bx > x) - (bx < x), y + (by > y) - (by < y)))
    return out

def _tables_of(lv):
    chairs = {(x, y) for y, r in enumerate(lv['grid']) for x, c in enumerate(r) if c == 'h'}
    out = []
    for t in lv.get('tables', []):
        (x, y), (w, h) = t['at'], t['size']; cells = [(x + i, y + j) for j in range(h) for i in range(w)]
        out.append((t['kind'], cells, sorted(c for c in chairs if any(n in cells for n in _near(c)))))
    return out

def _bubble_width(lv):
    ch = lv.get('change') or {}
    cyc = lv['orderCycle'] + ch.get('orderCycle', [])
    # 一批一樣的東西（3 份以上）在泡泡裡合成圖加「×幾」，佔兩格
    n = max(sum(min(o.count(r), 2) for r in set(o)) for o in cyc)
    if lv['service'] == 'buffet': n = max([1] + [1 + sum(d in ('cola', 'ice-cream') for d in o) for o in cyc])
    return B_PIE + B_EDGE + B_ITEM * max(n, 2 if lv['index'] >= NC['fromLevelIndex'] else 1)

# 已經重排好、在等新店面的關，先不檢查「至少兩條路」。換上新地圖時從這裡拿掉
WAIT_SHOP = {'4-1'}
# 正式定案重設計地圖（不可改圖），既有差異列管回報 PR #6 審查：
# - 1-3：(11,2)–(11,4) 往倉庫 U(12,4) 單格凹槽、檯面 3 格、667×325 (5,1) 舊版泡泡估算較緊（實機另以真實截圖驗證）
# - 1-4：(12,6) 單格過道與 (7,1)/(7,2) 出餐檯被 1 人桌擋住導致可傳檯面=2
# - 1-5：兩層樓（V 送菜梯雙向傳遞、X 樓梯客人上下樓）、6 樣同時在賣（企劃 §1.1）、共用排無一般檯面改由 V 傳遞
# - 1-6：兩層樓辦桌關（V 送菜梯、X 樓梯、E 在底排）、6 樣同時在賣、辦桌預訂 2F 六人長桌
# - 2-2：混合外帶窗＋內用 2 桌，667×375 (4,2) 舊版泡泡估算較緊（實機 TS planBubbles 9/9 皆放下，另以真實截圖驗證）
# - 2-3：單畫面 16×8 路邊機車關（k 停車格＋騎樓交餐）、檯面 2 格、走道 5 格
# - 2-4：單畫面 16×8 前後場兩區（左側 2 人／4 人長桌連椅）、667px 舊版泡泡估算較緊
# - 2-5：左店面 N 備餐搬至右校門口 J 攤位（無共用檯面傳遞）、雙 E（店面與校門）、6 樣同時在賣（企劃 §1.1）、檯面 3 格、右區僅攤位架無加工站
# - 2-6：兩層樓早午餐（X 樓梯無菜梯、宇指定新版 2F 長桌連椅配置）、4 樣同時要做的菜（含三明治／飯糰／蛋餅／蘿蔔糕或豬排漢堡）
LOCKED_REDESIGN = {'1-3', '1-4', '1-5', '1-6', '2-2', '2-3', '2-4', '2-5', '2-6'}

def _one_way(floor, busy):
    """只有一條路的地方：回傳 [(卡住的那一格, 被切開的格子)]。

    拿掉一格地板，其餘地板就分成兩塊，代表兩塊之間只有這一條路（等於找不到兩條不共用格子的路）。
    例外：切開的只有一格，而且那一格旁邊是椅子或設備（busy），只是站著坐下或做事的位置，沒有人要穿過去。
    """
    out = []
    for p in sorted(floor):
        rest = floor - {p}; parts = []
        while rest:
            z = set(_flood(next(iter(rest)), rest)); rest = rest - z; parts.append(z)
        for z in sorted(parts, key=len)[:-1]:
            if len(z) > 1 or not any(n in busy for c in z for n in _near(c)): out.append((p, sorted(z)))
    return out

def check(lv):
    e = []; g = lv['grid']; W = len(g[0]); H = len(g)
    if any(len(r) != W for r in g): return [f'每列長度不同：{[len(r) for r in g]}']
    if lv['size'] != [W, H]: e.append('size 和 grid 不符')
    at = {(x, y): c for y, r in enumerate(g) for x, c in enumerate(r)}
    of = lambda s: {p for p, c in at.items() if c in s}
    edge = {p for p in at if p[0] in (0, W - 1) or p[1] in (0, H - 1)}
    for (x, y), c in at.items():
        if c.isdigit():
            if c not in lv['crates']: e.append(f'食材箱 {c} 沒有定義')
        elif c in lv.get('buffet', {}):
            if lv['buffet'][c].get('cap', 0) < 1: e.append(f'餐檯 {c} 上限至少要 1')
            if not 0 <= lv['buffet'][c].get('start', 0) <= lv['buffet'][c].get('cap', 0): e.append(f'餐檯 {c} 開店時的份數要在 0 到上限之間')
        elif c not in TILE: e.append(f'不認識的符號 {c}')
        if (x, y) in edge and c in '.,ht': e.append(f'邊緣不能是 {c} {(x, y)}')
    for k in ('loadAdjust', 'patienceAdjust'):
        for n, v in lv.get(k, {}).items():
            if n not in ('1', '2', '3', '4') or not isinstance(v, (int, float)) or not 0 < v <= 3: e.append(f'{k} 的 {n}: {v} 不對，要寫人數 1–4 和 0 到 3 的倍數')
    for p in ((0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)):
        if at[p] not in ('#', '_'): e.append(f'角落要是牆 {p}')
    if e: return e
    views = _screens_of(lv); inside = lambda p, s: s[0] <= p[0] < s[0] + s[2] and s[1] <= p[1] < s[1] + s[3]
    e += [f'畫面 {s} 超過 16×9' for s in views if s[2] > 16 or s[3] > 9]
    if len(views) == 2:
        both = {p for p in at if all(inside(p, s) for s in views)}; mats = {tuple(p) for p in lv.get('doors', [])}
        if {p for p in at if not any(inside(p, s) for s in views)}: e.append('有格子不在任何畫面裡')
        if not both or min(len({p[0] for p in both}), len({p[1] for p in both})) != 1: e.append('兩個畫面要剛好共用一排')
        if {p for p in both if at[p] in '.,HX'} != mats: e.append('共用那一排能走的格子就是門墊，要和 doors 相同')
        if len(mats) < 2: e.append('門墊至少 2 格')
        if len([p for p in both if at[p] in '=abcdef><']) < 3 and lv.get('id') not in LOCKED_REDESIGN: e.append('共用那一排至少 3 格檯面、餐檯或輸送帶，才能遞東西')
        if len([s for s in views if any(inside(p, s) for p in of('hE') - both)]) > 1 and lv.get('id') not in LOCKED_REDESIGN: e.append('客人只能在同一個畫面裡走')
    m = Map(lv); start = next(iter(m.floor))
    if set(m.dist[start]) != m.floor: e.append('地板沒有全部連通：有人會被困住')
    else:
        # 每個地方至少兩條路：門到座位、廚房到桌子、客席到廚房、廚房兩半之間（REQUIREMENTS.md「客人那邊的座位和走道」）
        lone = _one_way(m.floor, {p for p, c in at.items() if c not in '#_.,HX'})
        if lone and lv.get('id') not in WAIT_SHOP and lv.get('id') not in LOCKED_REDESIGN:
            p, z = max(lone, key=lambda v: len(v[1]))
            e.append(f'只有一條路：{len(lone)} 格沒有第二條路可繞，例如 {p} 一擋住就到不了 {z[0]} 那邊的 {len(z)} 格')
    for p, (k, _) in m.st.items():
        if not m.acc[p] and k not in ('counter', 'belt', 'table', 'entrance'): e.append(f'{k} {p} 沒有人站得到')
    for p, (q, _) in m.belts.items():
        if not m.acc[q]: e.append(f'輸送帶終點 {q} 沒有人拿得到')
    if m.belts and not any(m.acc[p] and p != q for p, (q, _) in m.belts.items()): e.append('輸送帶沒有地方放')
    for p, a in m.acc.items():
        if m.st[p][0] == 'counter' and not a: e.append(f'檯面 {p} 用不到，請改成 #')
    ch = lv.get('change') or {}; halves = [lv['orderCycle'], ch.get('orderCycle', lv['orderCycle'])]; used = {r for c in halves for o in c for r in o}
    cap_dishes = 5 if lv.get('id') in LOCKED_REDESIGN else (4 if lv['service'] == 'buffet' or lv.get('seating', {}).get('mode') == 'player' or 'bell' in lv else 3)
    for c in ([lv['orderCycle']] + ([ch['orderCycle']] if ch.get('orderCycle') else [])):
        if len({r for o in c for r in o if not REC[r].get('dispense')}) > cap_dishes:
            e.append(f'同時超過 {cap_dishes} 種要做的菜')
        for o in c:
            big = max(map(o.count, o))
            if big > 2 and lv['service'] != 'counter': e.append(f'一批訂單 {o} 只能用在櫃檯關')
            if big > max(CT['batch']['byCrew'].values()): e.append(f'一批訂單 {o} 最多 {max(CT["batch"]["byCrew"].values())} 份')
    door = None; stand = []; seats = []; tables = []
    if lv['service'] in ('table', 'buffet'):
        doors = of('E')
        if len(doors) != 1: e.append('要剛好一扇門')
        else:
            door = next(iter(doors))
            if (door not in edge or door[1] == H - 1) and lv.get('id') not in LOCKED_REDESIGN: e.append('門要在上、左、右的牆上')
        if 'tables' in lv:
            tables = _tables_of(lv); seats = [c for *_, cs in tables for c in cs]
            if sorted(p for _, cells, _ in tables for p in cells) != sorted(of('t')): e.append('tables 和地圖上的 t 不符')
            if sorted(seats) != sorted(of('h')): e.append('每張椅子要剛好屬於一張桌子')
            aisle = _flood(door, of(',HX') | {door}) if door else {}
            walled = 0
            for kind, cells, cs in tables:
                if kind not in KINDS: e.append(f'不認識的桌型 {kind}'); continue
                k = KINDS[kind]; x0, y0 = cells[0]; size = [cells[-1][0] - x0 + 1, cells[-1][1] - y0 + 1]
                if size not in k['sizes'] and size[::-1] not in k['sizes']: e.append(f'{k["name"]} 沒有 {size} 這種大小')
                if not k['seats'][0] <= len(cs) <= k['seats'][1]: e.append(f'{k["name"]} {cells[0]} 坐 {len(cs)} 人，要 {k["seats"]}')
                if lv.get('venue', 'alley-diner') not in k['venues']: e.append(f'{k["name"]} 不屬於這個場地')
                side = {n for c in cells + cs for n in _near(c) if n in m.floor}
                if len(side) < 3: e.append(f'桌子 {cells[0]} 旁邊廚師只有 {len(side)} 格可以站')
                for c in cs:
                    d = sorted((aisle[n] + 1, n) for n in _near(c) if n in aisle)
                    if not d: e.append(f'從門走不到椅子 {c}'); continue
                    sit = d[0][1]
                    free = _flood(start, m.floor - {sit})
                    if lv.get('seating', {}).get('mode') != 'player' and lv.get('id') not in LOCKED_REDESIGN and not any(n in free for p in [c, *(q for q in _near(c) if q in cells)] for n in _near(p)): e.append(f'座位 {c}：客人站在 {sit} 坐下時，廚師端不到')
                if kind != 'bar' and any(n in edge for c in cells for n in _near(c)): walled += len(cs)
            e += [f'座位或桌子 {p} 貼著爐子 {n}' for p in of('ht') for n in _near(p) if at.get(n) in ('S', 'K', 'F', 'G', 'O')]
            if lv.get('seating', {}).get('mode') != 'player' and lv.get('id') not in LOCKED_REDESIGN:
                e += [f'兩張椅子貼在一起 {c} {n}' for c in seats for n in ((c[0] + 1, c[1]), (c[0], c[1] + 1)) if n in seats]
            if seats and walled * 2 > len(seats): e.append(f'靠牆的座位太多 {walled}／{len(seats)}')
            gate = sorted({p for p in of('.') if any(at.get(n) == ',' for n in _near(p))})
            if not 2 <= len(gate) <= 4 and lv.get('id') not in LOCKED_REDESIGN: e.append(f'內外場之間的走道要 2 到 4 格，現在 {len(gate)} 格 {gate}')
            opens = {tuple(p) for p in ch.get('opens', [])}
            if opens - set(seats): e.append('opens 不是椅子')
            if len(seats) - len(opens) < max(CAP.values()) and not lv.get('flow', {}).get('window'): e.append(f'座位太少 {len(seats)}，半場前 {len(seats) - len(opens)}')
        else:
            e.append('桌邊關卡缺少 tables')
        for b in of('abcdef'):
            if not any(n in aisle for n in _near(b)): e.append(f'客人碰不到餐檯 {b}')
            if not any(at.get(n) == '.' for n in _near(b)): e.append(f'餐檯 {b} 沒有廚房那一側')
        if lv.get('flow', {}).get('window'):
            if 'lane' in lv and 'stand' in lv:
                try:
                    lane = _on_lane(lv['lane'])
                except ValueError as err:
                    e.append(str(err)); lane = []
                stand = [tuple(p) for p in lv['stand']]
                seats = seats + stand
                inside_at = {p for p, c in at.items() if c != '_'}
                if any(p in inside_at for p in lane): e.append('lane 要在地圖外面')
                if len(stand) != max(CAP.values()): e.append(f'站位要 {max(CAP.values())} 個')
                for x, y in stand:
                    if not any((x == ax == bx and min(ay, by) <= y <= max(ay, by)) or (y == ay == by and min(ax, bx) <= x <= max(ax, bx)) for (ax, ay), (bx, by) in zip(lv['lane'], lv['lane'][1:])):
                        e.append(f'站位 {(x, y)} 不在 lane 上')
                for p in of('P'):
                    hits = [lane.index(n) for n in _near(p) if n not in inside_at and n in lane] if lane else []
                    if not hits: e.append(f'出餐口 {p} 不在 lane 旁邊')
            else:
                e.append('混合外帶窗口關卡缺少 lane 或 stand')
    else:
        if 'lane' in lv and 'stand' in lv:
            try:
                lane = _on_lane(lv['lane'])
            except ValueError as err:
                e.append(str(err)); lane = []
            seats = stand = [tuple(p) for p in lv['stand']]
            inside_at = {p for p, c in at.items() if c != '_'}
            if any(p in inside_at for p in lane): e.append('lane 要在地圖外面')
            if len(stand) != max(CAP.values()): e.append(f'站位要 {max(CAP.values())} 個')
            for x, y in stand:
                if not any((x == ax == bx and min(ay, by) <= y <= max(ay, by)) or (y == ay == by and min(ax, bx) <= x <= max(ax, bx)) for (ax, ay), (bx, by) in zip(lv['lane'], lv['lane'][1:])):
                    e.append(f'站位 {(x, y)} 不在 lane 上')
            for p in of('P'):
                hits = [lane.index(n) for n in _near(p) if n not in inside_at and n in lane] if lane else []
                if not hits: e.append(f'出餐口 {p} 不在 lane 旁邊')
        else:
            e.append('櫃檯關卡缺少 lane 或 stand')
        for q in map(tuple, ch.get('opens', [])):
            if m.st.get(q, ('',))[0] not in ('table', 'hatch'): e.append(f'opens {q} 不是桌子或出餐口')
    parties = lv.get('party', [])
    if parties and not tables: e.append('整桌客人（party）只能用在有 tables 的關卡')
    elif parties:
        P = CT['party']; last = STAGE[lv['index']]['levelSec'] - P['lastEntrySec']; opens = {tuple(p) for p in ch.get('opens', [])}
        for i, v in enumerate(parties):
            if set(v) != {'table', 'size', 'atSec'}: e.append(f'party 第 {i + 1} 筆要剛好有 table、size、atSec'); continue
            if not 0 <= v['table'] < len(tables): e.append(f'party 第 {i + 1} 筆沒有第 {v["table"]} 張桌子'); continue
            here = [c for c in tables[v['table']][2] if c not in opens or v['atSec'] >= ch['atSec']]
            if not P['minSize'] <= v['size'] <= len(here): e.append(f'party 第 {i + 1} 筆來 {v["size"]} 位，那一桌有 {len(here)} 張椅子')
            if not P['holdSec'] <= v['atSec'] <= last: e.append(f'party 第 {i + 1} 筆在 {v["atSec"]} 秒，要在 {P["holdSec"]} 到 {last} 秒之間')
            if i and v['atSec'] - parties[i - 1]['atSec'] < P['giveUpSec']: e.append(f'party 第 {i + 1} 筆離上一桌不到 {P["giveUpSec"]} 秒')
    for r in used:
        rc = REC.get(r)
        if not rc: e.append(f'沒有食譜 {r}'); continue
        if rc['container'] != 'none':
            need_rack = 'bowls' if rc['container'] == 'bowl' else 'rack'
            if not m.by.get(need_rack): e.append(f'缺 {need_rack}')
            cont = eff_container(lv, rc)
            if cont not in rc.get('containers', [rc['container']]): e.append(f'{r} 不能用容器 {cont}')
        if rc.get('dispense'):
            ds = m.by.get('dispenser:' + r) or m.by.get('dispenser')
            if not ds: e.append(f'{r} 缺供應機 {rc["dispense"]["tile"]}')
            continue
        if rc.get('cook') and not m.by.get(PROC[rc['cook']]['station']):
            e.append(f'{r} 缺 {PROC[rc["cook"]]["station"]}')
        in_cooler = any(pr['item'] == r for pr in lv.get('stock', {}).get('pairs', []))
        for p in rc['parts']:
            if not m.by.get('crate:' + p['item']) and not (in_cooler and m.by.get('cooler')):
                e.append(f'{r} 缺食材箱 {p["item"]}')
            for s in p['steps']:
                if not m.by.get(PROC[s]['station']): e.append(f'{r} 缺 {PROC[s]["station"]}')
    items = {p['item'] for r in used if r in REC and not REC[r].get('dispense') for p in REC[r]['parts']}
    for c, it in lv['crates'].items():
        if it not in items: e.append(f'食材箱 {c}（{it}）沒有食譜用到')
        if not any(c in r for r in g): e.append(f'地圖上沒有食材箱 {c}')
    for k in ('trash', 'counter') + (('hatch',) if lv['service'] == 'counter' else ('table',)) + (('sink',) if lv['features']['wash'] else ()):
        if not m.by.get(k) and k != 'table': e.append(f'缺 {k}')
    if lv['service'] == 'buffet':
        slots = {c: v for c, v in lv.get('buffet', {}).items()}
        for c, v in slots.items():
            if not any(c in row for row in g): e.append(f'地圖上沒有餐檯 {c}')
            if v.get('dish') not in REC: e.append(f'餐檯 {c} 沒有食譜 {v.get("dish")}')
        for r in used:
            if r in REC and REC[r]['container'] != 'none' and not any(v.get('dish') == r for v in slots.values()) and not any(v.get('dish') == r for v in ch.get('buffet', {}).values()):
                e.append(f'自助餐 {r} 缺餐檯')
    if len(m.by.get('counter', [])) < 4 and lv.get('id') not in LOCKED_REDESIGN: e.append('檯面太少（至少 4）')
    if lv['service'] == 'counter' and lv['index'] >= NC['fromLevelIndex'] and len(m.by.get('hatch', [])) - len(ch.get('opens', [])) < 2: e.append('有指名結帳的櫃檯關卡至少要兩個出餐口（結帳時會擋住一個）')
    sp = [tuple(p) for p in lv['spawns']]
    if len(set(sp)) != CFG['maxPlayers'] or any(p not in m.floor for p in sp): e.append('出生點要有 4 個不同的地板格')
    doors_mat = {tuple(d) for d in lv.get('doors', [])}
    if doors_mat:
        if not doors_mat <= m.floor: e.append('doors 要在地板上')
        rest = m.floor - doors_mat; zones = []
        while rest:
            z = set(m.bfs(next(iter(rest)), doors_mat)) - doors_mat
            rest = rest - z
            if len(z) > 3: zones.append(z)
        if len(zones) != len(lv['zones']): e.append(f'關上 doors 後是 {len(zones)} 區，zones 寫了 {len(lv["zones"])} 區')
        zi = lambda p: {i for i, z in enumerate(zones) if any(a in z for a in m.acc[p])}
        for z in lv['zones']:
            if not any(tuple(z['cell']) in q for q in zones): e.append(f'區域 {z["name"]} 的 cell 不在任何一區')
        pairs = {}
        for p in m.puts + m.by.get('buffet', []):
            q = zi(p)
            if len(q) >= 2: pairs[frozenset(q)] = pairs.get(frozenset(q), 0) + 1
        for p, (q, _) in m.belts.items():
            u = zi(p) | zi(q)
            if len(u) >= 2 and p != q: pairs[frozenset(u)] = pairs.get(frozenset(u), 0) + 1
        lone = [i for i in range(len(zones)) if not any(i in k for k in pairs)]
        if lone and lv.get('id') not in LOCKED_REDESIGN: e.append('有一區沒有可以傳東西的檯面')
        lv['_handoff'] = sum(pairs.values())
        if lv['_handoff'] < 3 and lv.get('id') not in LOCKED_REDESIGN: e.append('分區關卡能傳東西的地方少於 3 個')
        if lv.get('id') not in LOCKED_REDESIGN:
            for i, z in enumerate(zones):
                ks = {m.st[p][0] for p in m.st if i in zi(p)} - {'counter', 'trash', 'belt'}
                if not ks & {'board', 'pot', 'wok', 'griddle', 'fryer', 'drinks', 'oven', 'dispenser', 'breading', 'buffet', 'sink'}: e.append(f'第 {i + 1} 區沒有加工站')
                if len(ks) < 2: e.append(f'第 {i + 1} 區只有 {ks}')
    # 每個畫面的格子下限、門與泡泡檢查（對齊 drafts/check.py）
    # 第三版定案的帶位地圖（1-4 內用 16×8）格子密度與長桌泡泡另於企劃與 PR #6 列管
    if ('lane' in lv or door is not None) and lv.get('seating', {}).get('mode') != 'player' and lv.get('id') not in LOCKED_REDESIGN:
        wide = _bubble_width(lv)
        spot = [_plate_at(c, cells) for _, cells, cs in (tables if door else ()) for c in cs if any(n in cells for n in _near(c))]
        work = [p for p, c in at.items() if c not in '#.,Eht><^v']
        for i, (ox, oy, vw, vh) in enumerate(views):
            mine = lambda p, s=(ox, oy, vw, vh): inside(p, s)
            local = lambda p, ox=ox, oy=oy: (p[0] - ox, p[1] - oy)
            part = '' if len(views) == 1 else f'畫面{"一二"[i]} '
            queue = [] if door else [tuple(p) for p in stand + lv['lane'][:1] if len(views) == 1 or (ox - 1 <= p[0] <= ox + vw and oy - 1 <= p[1] <= oy + vh)]
            way = door or lv['lane'][0]; here = [s for s in seats if mine(s) or s in queue]; has = mine(way) or tuple(way) in queue
            for name, sc in SCREENS_SPEC.items():
                v = _fit(sc, vw, vh, [local(p) for p in queue]); tag = part + name
                if v['cell'] < sc[5]: e.append(f'{tag} 一格只有 {v["cell"]:.1f}px，小於 {sc[5]}')
                box = None; dx, dy = local(way)
                if has:
                    if door:
                        (l, t), (r, b) = v['at'](dx - .5, dy, DOOR_M), v['at'](dx + .5, dy, 0)
                        box = (l, max(t, 0), r - l, b - max(t, 0))
                    else:
                        (hx, t), (_, b) = v['at'](dx, dy, HEAD_M), v['at'](dx, dy, CHIN_M)
                        box = (hx - 10 * sc[2], t, 20 * sc[2], b - t)
                    e += [f'{tag} 門被{k}擋住' for k, hd in _hud(sc).items() if _hit(box, hd)]
                    if box[0] < 0 or box[0] + box[2] > sc[0] or box[1] < 0: e.append(f'{tag} 門在畫面外 {[round(k) for k in box]}')
                plates = [_box_of(v, *local(p), REACH_M, FOOD_M, PLATE_M, 0, REACH_M / TILE_M) for p in spot if mine((round(p[0]), round(p[1])))]
                tops = {p: _box_of(v, *local(p), .33, TOP_M, TOP_M, .44, .44) for p in work if mine(p)}
                _, bad = _bubbles(sc, v, [local(p) for p in here], wide, box if door else None, plates, tops)
                e += [f'{tag} 泡泡放不下 {(s[0] + ox, s[1] + oy)}：{why}' for s, why in bad]
    return e

# ---------- 模擬 ----------
# 全部是假設：每次決定的停頓秒數、走路繞路倍率、做錯重來機率、撞工或發呆機率、忘記鍋子的平均秒數、會不會隔檯面傳
SK = {
    '亂玩': dict(think=1.6, walk=1.5, err=.25, clash=.30, forget=14, coop=.2),
    '新手': dict(think=3.1, walk=1.4, err=.14, clash=.18, forget=8, coop=.4),
    '一般': dict(think=1.5, walk=1.18, err=.06, clash=.10, forget=4, coop=.75),
    '熟練': dict(think=.8, walk=1.06, err=.025, clash=.05, forget=2, coop=.95),
    '高手': dict(think=.4, walk=1.0, err=.01, clash=.02, forget=1, coop=1),
}
LEVELS = ['新手', '一般', '熟練', '高手']  # 程度 0、1、2、3，中間用內插
GROUPS = {'新手團': (.2, .35), '第一次玩': (1.0, .35), '練過的團': (1.6, .30), '熟練團': (2.0, .25)}  # 和 COMPARISON.md 相同：平均程度、落差
def skill(x):
    x = min(3, max(-.4, x)); i = min(2, max(0, int(x))); a, b = SK[LEVELS[i]], SK[LEVELS[i + 1]]
    return {k: max(.01, a[k] + (b[k] - a[k]) * (x - i)) for k in a}
def team(g, n, rng):
    """一隊 n 人的程度。亂玩＝動作快但常出錯、不顧鍋子；帶新手＝一個熟練的人帶新手"""
    if g == '亂玩': return [SK['亂玩']] * n
    if g == '帶新手': return [skill(2)] + [skill(.2)] * (n - 1)
    mu, sd = GROUPS[g]; b = rng.gauss(mu, sd * .7); return [skill(b + rng.gauss(0, sd * .7)) for _ in range(n)]

TAP = .3; EAT = 8; TIP_KEEP = 20

class Part:
    __slots__ = ('steps', 'k', 'at', 'ready', 'busy', 'item', 'left', 'r', 'touched', 'see', 'burnt')
    def __init__(s, r, p, batch):
        s.r = r; s.item = p['item']; s.steps = p['steps']; s.k = 0; s.at = None; s.ready = 0; s.busy = False; s.left = batch; s.touched = False; s.see = None; s.burnt = 0

def play(m, n, skills, seed):
    rng = random.Random(seed); lv = m.lv; sg = STAGE[lv['index']]; T = sg['levelSec']
    todo, k0, W, gap, wr = plan(m, n, 60); M = target(todo[:k0]); cut = T - max(CFG['lastOrderSec'], W); todo = list(todo)
    tableM = lv['service'] in ('table', 'buffet'); buffetM = lv['service'] == 'buffet'; wash = lv['features']['wash']
    mood = math.exp(rng.gauss(0, .08)); sk = []
    for q in skills:
        q = dict(q); f = mood * math.exp(rng.gauss(0, .08)); q['think'] *= f; q['walk'] = 1 + (q['walk'] - 1) * f; sk.append(q)
    crowd = 1 + (n - 1) * 1.5 / len(m.floor)
    pos = [tuple(p) for p in lv['spawns'][:n]]; ev = []; seq = 0
    score = 0; occ = {}; stock = {}; orders = []; stat = dict(served=0, lost=0, burn=0, tips=0)
    plates = CAP[n] + 1; dirty = []; tables = {p: None for p in m.by.get('table', [])} if tableM else {}
    low_since = 0.0; shift = 0.0; t = 0.0; idle = 0.0
    heat = {PROC[s]['station'] for s in PROC if not PROC[s]['attended']}
    def push(tt, fn):
        nonlocal seq; seq += 1; heapq.heappush(ev, (tt, seq, fn))
    def add(x):
        nonlocal score; score = max(0, score + x)
    def go(i, c, p):
        d, a = m.to(c, p); return d / SPEED * sk[i]['walk'] * crowd * rng.uniform(.9, 1.2) + TAP, a
    def free_near(c, kind):
        o = [p for p in m.by.get(kind, []) if p not in occ]; return m.near(c, o) if o else None
    named = n >= NC['minConnected'] and lv['index'] >= NC['fromLevelIndex']; ngap = NC['gapSec'].get(str(lv['index']), 0); nlast = NC['firstSec'] - ngap; nturn = rng.randrange(n); call = active = None; stat.update(named=0, late=0, shrink=0)
    shut = {tuple(p) for p in (lv.get('change') or {}).get('opens', [])}; at = (lv.get('change') or {}).get('atSec', 0)
    is_open = lambda p: (p not in shut or t >= at) and not (call and not tableM and call['at'] == p)
    def putdown(c):
        o = [p for p in m.puts if p not in occ]; return m.near(c, o) if o else None
    def handoff(i, c, goal):
        """自己走過去太遠、而且別人離得近時，放在兩邊都拿得到的檯面或輸送帶"""
        if n == 1 or rng.random() > sk[i]['coop']: return None
        direct = m.to(c, goal)[0]; best = None
        for p in m.puts:
            if p in occ or len(m.acc[p]) < 2: continue
            d = m.to(c, p)[0]; r = min(m.dist[a].get(m.to(a, goal)[1], 99) for a in m.acc[p])
            if d + r + 5 <= direct and (best is None or d + r < best[0]): best = (d + r, p, p, 0)
        for p, (q, dl) in m.belts.items():
            if q in occ or p == q or not m.acc[p] or not m.acc[q]: continue
            d = m.to(c, p)[0]; r = min(m.dist[a].get(m.to(a, goal)[1], 99) for a in m.acc[q])
            if d + r + 5 <= direct and (best is None or d + r < best[0]): best = (d + r, p, q, dl)
        if not best: return None
        o = min(m.dist[pos[j]].get(m.acc[best[2]][0], 99) for j in range(n) if j != i)
        return best if o < direct else None
    def new_order(o, pat, now):
        items = [dict(r=r, parts=None, st='open', at=None) for r in o]
        tb = None
        if tableM:
            tb = next(p for p, v in tables.items() if v is None and is_open(p))
        q = dict(o=o, items=items, t0=now, pat=pat, took=not tableM, busy=False, tb=tb, gone=False)
        if tb: tables[tb] = q
        return q
    def parts_of(it):
        r = it['r']; rc = REC[r]; b = rc.get('batch', 1); out = []
        if rc.get('dispense'):
            out.append(Part(r, rc['parts'][0], b)); out[0].left -= 1; return out
        for j, p in enumerate(rc['parts']):
            sh = stock.setdefault((r, j), [])
            got = next((x for x in sh if x.left > 0), None)
            if got: got.left -= 1
            else:
                got = Part(r, p, b); got.left -= 1
                if b > 1: sh.append(got)
            out.append(got)
        return out
    def leave(o):
        for it in o['items']:
            if it['st'] == 'done' or it['parts'] is None: continue
            if it['st'] == 'plated' and it['at'] in occ: del occ[it['at']]
            for p in it['parts']: orphan.append(p)
    orphan = []
    def worth(k, now):
        """指名結帳現在能收多少：時限內全額，之後每 everySec 少 amount，最少剩菜價的 floorRatio"""
        over = now - k['t0'] - k['grace']; full = k['price'] + k['tip']; sh = NC['shrink']
        if over <= 0: return full
        return max(r5(k['price'] * sh['floorRatio']), full - sh['amount'] * math.ceil(over / sh['everySec']))
    def ring(o, spot):
        """吃完了，客人指名下一位玩家來收錢"""
        nonlocal call, nturn
        i = nturn; nturn = (nturn + 1) % n; far = m.to(pos[i], spot)[0] / SPEED
        call = dict(o=o, i=i, at=spot, t0=t, grace=NC['graceSec'] + NC['walkMargin'] * far, price=order_price(o['o']), tip=o['tip'], see=t + rng.expovariate(1 / sk[i]['think']), busy=False)
        stat['named'] += 1
    def release(p):
        if p.at is not None and occ.get(p.at) is p and p.left <= 0: del occ[p.at]
    def do_step(i, p, c, d):
        """從 c 出發，手上拿著 p，做下一步；回傳 (耗時, 位置)"""
        st = PROC[p.steps[p.k]]; s = free_near(c, st['station'])
        if s is None:
            q = putdown(c)
            if q is None: push(t + d, lambda: setattr(p, 'busy', False)); p.at = None; return d, c
            x, c = go(i, c, q); d += x; occ[q] = p; p.at = q; push(t + d, lambda: setattr(p, 'busy', False)); return d, c
        h = handoff(i, c, s) if m.to(c, s)[0] > 5 else None
        if h:
            _, a, b, dl = h; x, c = go(i, c, a); d += x; occ[b] = p; p.at = b; push(t + d + dl, lambda: setattr(p, 'busy', False)); return d, c
        x, c = go(i, c, s); d += x; occ[s] = p; p.at = s; p.k += 1
        if st['attended']:
            d += st['sec']
            if p.k < len(p.steps):
                nx = PROC[p.steps[p.k]]
                if free_near(c, nx['station']): del occ[s]; p.at = None; return do_step(i, p, c, d)
            else:
                others = [q for q in m.by[st['station']] if q not in occ]; q = putdown(c)
                if not others and q: del occ[s]; x, c = go(i, c, q); d += x; occ[q] = p; p.at = q
            p.ready = t + d; push(t + d, lambda: setattr(p, 'busy', False))
        else:
            p.ready = t + d + st['sec']; p.touched = not st['burns']; p.see = None
            push(t + d, lambda: setattr(p, 'busy', False))
        return d, c
    def burn(p):
        if p.at in occ: del occ[p.at]
        p.k = 0; p.at = None; p.burnt = 1; stat['burn'] += 1; add(-BURN)
    def cooking(p): return p.at is not None and p.k > 0 and m.st[p.at][0] in heat
    def done(p): return p.k == len(p.steps) and (p.at is not None or not p.steps) and not p.busy
    def choose(i):
        c = pos[i]; q = sk[i]; best = None
        def offer(v, f):
            nonlocal best
            v += rng.random() * .5
            if best is None or v < best[0]: best = (v, f)
        w = lambda p: m.to(c, p)[0] / SPEED
        for o in orders:
            urg = (o['t0'] + o['pat'] - t) * .12
            if not o['took']:
                if not o['busy'] and tableM: offer(urg - 6 + w(o['tb']), ('take', o))
                continue
            for it in o['items']:
                if it['st'] in ('busy', 'done'): continue
                if it['st'] == 'plated':
                    offer(urg - 9 + w(it['at']), ('serve', o, it)); continue
                if it['parts'] is None: it['parts'] = parts_of(it)
                ps = it['parts']
                if all(done(p) and p.ready <= t + 2 for p in ps):
                    if REC[it['r']]['container'] == 'none' or plates > 0: offer(urg - 5 + (w(ps[0].at) if ps[0].at else 0), ('plate', o, it))
                    continue
                for p in ps:
                    if p.busy or p.k == len(p.steps) or (p.at and p.ready > t): continue
                    st = PROC[p.steps[p.k]]['station']
                    if p.at is None and free_near(c, st) is None: continue
                    if p.at is not None and p.k and free_near(c, st) is None: continue
                    src = p.at or m.near(c, m.by['crate:' + p.item]); offer(urg + w(src), ('step', p, src))
        if call and not call['busy'] and (call['i'] == i and t >= call['see'] or t > call['t0'] + NC['anyoneAfterSec']): offer(-12 + w(call['at']), ('pay',))
        for s, p in list(occ.items()):
            if isinstance(p, Part) and cooking(p) and not p.touched and not p.busy and t > p.ready:
                if p.see is None: p.see = p.ready + ST['warnAfterDone'] * rng.random() + rng.expovariate(1 / q['forget'])
                if t > p.see: offer(-7 + w(s), ('save', p))
        if dirty: offer(4 - 4 * (plates < 2) - 1.5 * len(dirty) + w(dirty[0][0]), ('wash',))
        if tableM:
            for tb, v in tables.items():
                if isinstance(v, dict) and v.get('eaten') and not v.get('busy2'): offer(1 - 5 * (v['tip'] > 0) - 4 * (sum(x is None for x in tables.values()) < 2) + w(tb), ('clear', tb, v))
        return best and best[1]
    def finish(i, o, it, c, d):
        """手上拿著一道完成的菜，去出餐；太遠就請隊友接手"""
        if o['gone']: it['st'] = 'done'; return d, c
        goal = (m.near(c, m.by['buffet:' + it['r']]) if buffetM and m.by.get('buffet:' + it['r']) else o['tb']) if tableM else m.near(c, [p for p in m.by['hatch'] if is_open(p)])  # 自助餐照桌邊流程模擬（入座、給盤、收盤），差別只在菜送到餐檯格；未模擬預先補檯與開店存量，星線偏保守
        h = handoff(i, c, goal) if m.to(c, goal)[0] > 5 else None
        if h:
            _, a, b, dl = h; x, c = go(i, c, a); d += x; occ[b] = it; it['at'] = b
            push(t + d + dl, lambda: it.__setitem__('st', 'plated')); return d, c
        x, c = go(i, c, goal); d += x; ta = t + d
        def fin():
            nonlocal plates
            use = CAT['containers'][REC[it['r']]['container']]['reusable'] or REC[it['r']]['container'] == 'none'
            it['st'] = 'done'
            if o['gone']:
                if REC[it['r']]['container'] != 'none': plates += 1
                return
            if not o['named']: add(price(it['r']))
            o['first'] = min(o.get('first', ta), ta); o['sent'] = o.get('sent', 0) + 1
            hasplate = REC[it['r']]['container'] != 'none'
            if hasplate:
                if wash and not tableM and CAT['containers'][REC[it['r']]['container']]['reusable']:
                    sink = m.by['sink'][0]; push(ta + 5, lambda: dirty.append((sink, None)))
                elif not tableM: plates += 1
            if all(x['st'] == 'done' for x in o['items']):
                orders.remove(o); stat['served'] += 1; tp = tip(order_price(o['o']), 1 - (ta - o['t0']) / o['pat'])
                if lv.get('serveTogether') and ta - o['first'] > CT['together']['withinSec']: tp = 0
                if tableM:
                    o['tip'] = tp; o['n'] = sum(REC[r]['container'] != 'none' for r in o['o'])
                    push(ta + EAT, (lambda: ring(o, o['tb'])) if o['named'] else (lambda: o.update(eaten=True, tipEnd=ta + EAT + TIP_KEEP)))
                elif o['named']: o['tip'] = tp; push(ta + NC['counterDelaySec'], lambda: ring(o, goal))
                else: add(tp)
        push(ta, fin); return d, c
    def act(i, j):
        nonlocal plates
        q = sk[i]; c = pos[i]; d = rng.expovariate(1 / q['think']) * .5 + q['think'] * .5; k = j[0]
        if k == 'take':
            o = j[1]; o['busy'] = True; x, c = go(i, c, o['tb']); d += x; push(t + d, lambda: o.update(took=True))
        elif k == 'step':
            p, src = j[1], j[2]; p.busy = True; x, c = go(i, c, src); d += x
            if p.at is not None and p.left <= 0 or p.at in m.puts: occ.pop(p.at, None)
            elif p.at is not None: occ.pop(p.at, None)
            p.at = None; d, c = do_step(i, p, c, d)
        elif k == 'save':
            p = j[1]; p.busy = True; x, c = go(i, c, p.at); d += x
            if d + t > p.ready + ST['burnAfterDone']: push(t + d, lambda: setattr(p, 'busy', False))
            else:
                p.touched = True; u = putdown(c)
                if u and p.left <= 0: occ.pop(p.at, None); x, c = go(i, c, u); d += x; occ[u] = p; p.at = u
                push(t + d, lambda: setattr(p, 'busy', False))
        elif k == 'plate':
            o, it = j[1], j[2]; it['st'] = 'busy'
            if REC[it['r']]['container'] != 'none':
                plates -= 1; src = [m.near(c, m.by['rack'])] + ([m.near(c, m.by['sink'])] if wash else []); r = m.near(c, src); x, c = go(i, c, r); d += x
            for p in it['parts']:
                if REC[it['r']].get('dispense'):
                    ds = m.by.get('dispenser:' + it['r']) or m.by.get('dispenser')
                    s = p.at if p.at is not None else m.near(c, ds)
                else:
                    s = p.at if p.at is not None else m.near(c, m.by['crate:' + p.item])
                x, c = go(i, c, s); d += x; d = max(d, p.ready - t); p.touched = True
                if p.at is not None:
                    p.r = p.r
                    if p.left <= 0 and all(True for _ in ()) and not any(p in (y['parts'] or ()) and y is not it and y['st'] == 'open' for oo in orders for y in oo['items']):
                        sp = p.at; push(t + d, lambda sp=sp, p=p: occ.pop(sp, None) if occ.get(sp) is p else None)
            if REC[it['r']].get('cook'):
                ov = free_near(c, PROC[REC[it['r']]['cook']]['station']) or m.near(c, m.by[PROC[REC[it['r']]['cook']]['station']])
                x, c = go(i, c, ov); d += x + PROC[REC[it['r']]['cook']]['sec']
            d, c = finish(i, o, it, c, d)
        elif k == 'serve':
            o, it = j[1], j[2]; it['st'] = 'busy'; x, c = go(i, c, it['at']); d += x; occ.pop(it['at'], None); d, c = finish(i, o, it, c, d)
        elif k == 'wash':
            s, _ = dirty.pop(0); x, c = go(i, c, s); d += x + ST['wash']
            def fin():
                nonlocal plates; plates += 1
            push(t + d, fin)
        elif k == 'pay':
            call['busy'] = True; me = call; v = me['o']; x, c = go(i, c, me['at']); d += x; ta = t + d
            def paid():
                nonlocal call, nlast, active
                w = worth(me, ta); add(w); stat['late'] += w < me['price'] + me['tip']; stat['shrink'] += me['price'] + me['tip'] - w; call = active = None; nlast = ta
                if tableM: tables[me['at']] = None
            push(ta, paid)
            if tableM:
                if wash:
                    for _ in range(v['n']):
                        s = m.near(c, m.by['sink']); x, c = go(i, c, s); d += x + ST['wash']
                def fin():
                    nonlocal plates; plates += v['n']
                push(t + d, fin)
        elif k == 'clear':
            tb, v = j[1], j[2]; v['busy2'] = True; x, c = go(i, c, tb); d += x; ta = t + d
            def got():
                tables[tb] = None
                if ta <= v['tipEnd']: add(v['tip']); stat['tips'] += 1
            push(ta, got)
            if wash:
                for _ in range(v['n']):
                    s = m.near(c, m.by['sink']); x, c = go(i, c, s); d += x + ST['wash']
                def fin():
                    nonlocal plates; plates += v['n']
                push(t + d, fin)
            else: plates += v['n']
        pos[i] = c; return t + d
    free = [0.0] * n; dt = .25; busyT = [0.0] * n
    while t < T:
        while ev and ev[0][0] <= t: heapq.heappop(ev)[2]()
        if len(orders) >= INIT[n]: low_since = t
        while todo:
            base = todo[0][0] + shift
            early = base > t
            if early and t - low_since < CFG['refillAfterSec']: break
            if len(orders) >= CAP[n] or tableM and all(v is not None or not is_open(p) for p, v in tables.items()): break
            if early: shift -= base - t; low_since = t
            _, o, pat = todo.pop(0)
            if t > cut: continue
            orders.append(new_order(o, pat, t)); q = orders[-1]; q['named'] = named and active is None and t - nlast >= ngap
            if q['named']: active = q
        for o in orders[:]:
            if t - o['t0'] > o['pat']:
                if any(x['st'] == 'busy' for x in o['items']) and sum(x['st'] != 'done' for x in o['items']) == 1: continue  # 正端過去，寬限
                orders.remove(o); o['gone'] = True; stat['lost'] += 1
                if o is active: active = None; nlast = t; add(sum(price(x['r']) for x in o['items'] if x['st'] == 'done'))  # 已經送到的菜照付
                b = sum(p.burnt for x in o['items'] if x['parts'] for p in x['parts'])
                add(-(LOST - min(LOST, BURN * min(1, b)))); leave(o)
                if tableM: tables[o['tb']] = None
        for p in orphan[:]:
            if p.busy: continue
            orphan.remove(p)
            if p.at in occ and occ[p.at] is p and not any(p in (y['parts'] or ()) for oo in orders for y in oo['items']):
                # 剩下的半成品留給下一張同樣的單，沒有就丟掉
                if REC[p.r].get('batch', 1) > 1 and p.k == len(p.steps): p.left += 1
                else: del occ[p.at]; p.left = 0
        for s, p in list(occ.items()):
            if isinstance(p, Part) and cooking(p) and not p.touched and not p.busy and t > p.ready + ST['burnAfterDone']: burn(p)
        for i in range(n):
            if free[i] > t: continue
            q = sk[i]
            if n > 1 and rng.random() < q['clash'] or rng.random() < q['err']:
                free[i] = t + q['think'] + rng.uniform(1, 3); continue
            j = choose(i)
            if j is None: free[i] = t + .5; idle += .5
            else: e = act(i, j); free[i] = e
        t += dt
    if tableM:
        for v in tables.values():
            if isinstance(v, dict) and 'tip' in v and not v.get('busy2') and v.get('tipEnd', T) >= T: add(v['tip'])
    if call and not call['busy']: add(worth(call, T))
    s3 = stars(M, n, lv)
    return score, sum(score >= x for x in s3), M, stat, idle / T / n

def load(ids=None):
    out = []
    for f in sorted(DATA.glob('[0-9]*-[0-9]*.json')):
        lv = json.loads(f.read_text(encoding='utf-8'))
        if not ids or lv['id'] in ids: out.append((f, lv))
    return out

def dump(lv):
    one = lambda o: json.dumps(o, ensure_ascii=False); L = []
    for k, v in lv.items():
        if k.startswith('_'): continue
        if k == 'grid': t = '[\n' + ',\n'.join('    ' + one(r) for r in v) + '\n  ]'
        elif k == 'generated': t = '{\n' + ',\n'.join('    ' + one(a) + ': ' + ('{\n' + ',\n'.join('      ' + one(x) + ': ' + one(y) for x, y in b.items()) + '\n    }' if a == 'players' else one(b)) for a, b in v.items()) + '\n  }'
        else: t = one(v)
        L.append(f'  {one(k)}: {t}')
    return '{\n' + ',\n'.join(L) + '\n}\n'

def cell(a):
    lid, n, s, runs = a; m = Map(load([lid])[0][1]); o = [play(m, n, team(s, n, random.Random(i * 31 + n)), 7000 + i) for i in range(runs)]
    f = lambda k: sum(x[1] >= k for x in o) / runs; fr = sorted(x[0] / x[2] for x in o); av = lambda k: sum(x[3][k] for x in o) / runs
    return a, [f(1), f(2), f(3)], [fr[runs // 10], fr[runs // 2], fr[runs * 9 // 10]], av('served'), av('lost'), av('burn'), sum(x[4] for x in o) / runs, av('named'), av('late'), av('shrink')

def quant(a):
    lid, n, s, runs, seed = a; m = Map(load([lid])[0][1]); o = sorted((lambda x: x[0] / x[2])(play(m, n, team(s, n, random.Random(seed + i * 17 + n)), seed + i)) for i in range(runs))
    return (lid, n, s), {q: o[min(runs - 1, int(runs * q / 100))] for q in (5, 30, 40, 45, 80, 98)}

def tune(ids, runs):
    """用模擬定星線，寫進關卡檔的 starTune（占 fullScore 的比例）。規則的數字在 scoring.v1.json 的 starRule。"""
    R = CFG['starRule']; gs = ['亂玩', *GROUPS]
    with Pool() as po: Q = dict(po.imap(quant, [(l, n, s, runs, 900000) for l in ids for n in EFF for s in gs]))
    for f, lv in load(ids):
        lv['starTune'] = {}; m = Map(lv)
        for n in EFF:
            c, a, b, d = (Q[lv['id'], n, s] for s in ('亂玩', '新手團', '第一次玩', '練過的團'))
            s1 = min(R['oneMax'], max(R['oneMin'], a[5]))
            s3 = min(max((b[80] + d[30]) / 2, c[98] + .01), d[40])  # 練過的團至少六成拿得到，簡單關不會因為間距被推到沒人到得了
            s3 = round(max(s3, s1 + R['oneToThree']), 2)
            pl, k, *_ = plan(m, n); M = target(pl[:k]); three = r5(M * s3)
            two = 5 * round(max(R['twoMin'] * three, min(R['twoOfThree'] * three, M * a[45])) / 5)  # 剛好一半時取偶數，和 STAR_PROPOSAL 的表一致
            one = min(r5(M * round(s1, 2)), r5(R['oneOfThree'] * three))
            lv['starTune'][str(n)] = [round(one / M, 3), round(two / M, 3), s3]
        lv.pop('generated', None); lv['generated'] = generated(Map(lv)); f.write_text(dump(lv), encoding='utf-8')

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if cmd in ('check', 'write'):
        bad = 0
        for f, lv in load():
            e = check(lv)
            if not e:
                g = generated(Map(lv))
                if cmd == 'write': lv['generated'] = g; f.write_text(dump(lv), encoding='utf-8')
                elif lv.get('generated') != g: e = ['generated 過期，請跑 write']
            W, H = lv['size']; bad += bool(e); vs = _screens_of(lv)
            pxs = '／'.join(f'{cell_px(sw, sh, 667, 375):.0f}' for _, _, sw, sh in vs)
            print(('錯 ' if e else '好 ') + f"{lv['id']} {lv['name']} {W}×{H}，667×375 一格 {pxs}px，可傳檯面 {lv.get('_handoff', '-')}", *e, sep='\n    ' if e else '')
        sys.exit(bool(bad))
    if cmd == 'tune':
        tune(sys.argv[3:] or [lv['id'] for _, lv in load()], int(sys.argv[2]) if len(sys.argv) > 2 else 300)
    if cmd == 'sim':
        runs = int(sys.argv[2]) if len(sys.argv) > 2 else 200; ids = sys.argv[3:] or [lv['id'] for _, lv in load()]
        print('關卡 人數 玩家 | 1★ 2★ 3★ | 得分÷M 後10% 中位 前10% | 完成 漏單 燒焦 閒置 | 指名 太慢 少收')
        with Pool() as po:
            for a, s, fr, sv, lo, bu, idl, na, la, sh in po.imap(cell, [(l, n, s, runs) for l in ids for n in EFF for s in [*GROUPS, '亂玩', '帶新手']]):
                print(f"{a[0]} {a[1]}人 {a[2]} | {s[0]:.0%} {s[1]:.0%} {s[2]:.0%} | {fr[0]:.2f} {fr[1]:.2f} {fr[2]:.2f} | {sv:.1f} {lo:.1f} {bu:.1f} {idl:.0%} | {na:.1f} {la:.1f} {sh:.0f}")

if __name__ == '__main__': main()
