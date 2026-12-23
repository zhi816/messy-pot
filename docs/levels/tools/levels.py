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
INTERACT = {'counter', 'board', 'pot', 'wok', 'griddle', 'fryer', 'drinks', 'oven', 'dispenser', 'breading', 'buffet', 'sink', 'rack', 'hatch', 'trash', 'table', 'belt', 'crate'}
BELT_CELLS_PER_SEC = 1.0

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
                if k == 'floor': s.floor.add((x, y))
                elif k != 'wall': s.st[(x, y)] = (k, lv['crates'].get(c) if c.isdigit() else lv['buffet'][c]['dish'] if k == 'buffet' else None)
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
    serve = m.by['table'] if lv['service'] in ('table', 'buffet') else m.by['hatch']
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
            pt = 0; s = m.near(c, m.by['crate:' + part['item']]); n, c = m.to(c, s); pt += walk(n) + A
            for st in part['steps']:
                p = PROC[st]; s = m.near(c, m.by[p['station']]); n, c = m.to(c, s)
                pt += walk(n) + A + p['sec'] * (1 if p['attended'] else WK['unattendedRatio'])
            ends.append((s, bool(part['steps']))); t += pt / rc.get('batch', 1)
        if rc['container'] != 'none':
            ra = m.near(c, m.by['rack']); n, c = m.to(c, ra); t += walk(n) + A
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

def plan(m, n, extra=0):
    """預定名單 [(秒, 訂單, 耐心)]、平均 W、基本間隔"""
    lv = m.lv; sg = STAGE[lv['index']]; T = sg['levelSec']; ch = lv.get('change') or {}
    cyc = [lv['orderCycle'], ch.get('orderCycle', lv['orderCycle'])]; at = ch.get('atSec', 1e9)
    wr = {r: work_recipe(m, r) for c in cyc for o in c for r in o}
    ow = lambda o: sum(wr[r] for r in o); Ws = [sum(map(ow, c)) / len(c) for c in cyc]
    load = sg['load'] * lv.get('loadAdjust', {}).get(str(n), 1); gap = [W / (EFF[n] * load) for W in Ws]
    out = []; k = [0, 0]
    def put(t):
        h = t >= at; o = cyc[h][k[h] % len(cyc[h])]; k[h] += 1; he = lv.get('hurryEvery'); out.append((t, o, patience(ow(o), sg) * (CT['hurry']['patienceFactor'] if he and len(out) % he == he - 1 else 1)))
    for _ in range(INIT[n]): put(0.0)
    t = 0.0
    while True:
        f = next((r['gapFactor'] for r in lv.get('rush', []) if r['fromSec'] <= t < r['toSec']), 1); t += gap[t >= at] * f
        if t > T - max(CFG['lastOrderSec'], Ws[t >= at]): break
        put(t)
    c = len(out)
    for i in range(extra): put(out[-1][0] + gap[at < 1e9])
    return out, c, Ws[-1], gap[0], wr

def target(pl): return sum(order_price(o) + tip(order_price(o), 1) for _, o, _ in pl)
def stars(M, n, lv): return [r5(M * q) for q in lv.get('starTune', {}).get(str(n), PCT[n])]

def generated(m):
    out = {'rulesVersion': CFG['rulesVersion'], 'levelSec': STAGE[m.lv['index']]['levelSec'], 'players': {}}
    for n in range(1, CFG['maxPlayers'] + 1):
        pl, k, W, gap, wr = plan(m, n); M = target(pl[:k])
        out['players'][str(n)] = {'intervalSec': round(gap, 1), 'orders': k, 'fullScore': M, 'stars': stars(M, n, m.lv)}
    out['workSec'] = {r: round(w, 3) for r, w in wr.items()}
    out['patienceSec'] = [round(p, 1) for _, _, p in pl[:len(m.lv['orderCycle'])]]
    return out

# ---------- 檢查 ----------
def cell_px(w, h, vw, vh, side=0, top=40, bottom=0, squash=.8): return min((vw - 2 * side) / w, (vh - top - bottom) / (h * squash))

def check(lv):
    e = []; g = lv['grid']; W = len(g[0]); H = len(g)
    if any(len(r) != W for r in g): return [f'每列長度不同：{[len(r) for r in g]}']
    if lv['size'] != [W, H]: e.append('size 和 grid 不符')
    for y, r in enumerate(g):
        for x, c in enumerate(r):
            if c.isdigit():
                if c not in lv['crates']: e.append(f'食材箱 {c} 沒有定義')
            elif c in lv.get('buffet', {}):
                if lv['buffet'][c].get('cap', 0) < 1: e.append(f'餐檯 {c} 上限至少要 1')
            elif c not in TILE: e.append(f'不認識的符號 {c}')
            if (x in (0, W - 1) or y in (0, H - 1)) and c == '.': e.append(f'邊緣不能是地板 {(x, y)}')
    if e: return e
    m = Map(lv); start = next(iter(m.floor))
    if set(m.dist[start]) != m.floor: e.append('地板沒有全部連通：有人會被困住')
    for p, (k, _) in m.st.items():
        if not m.acc[p] and k not in ('counter', 'belt'): e.append(f'{k} {p} 沒有人站得到')
    for p, (q, _) in m.belts.items():
        if not m.acc[q]: e.append(f'輸送帶終點 {q} 沒有人拿得到')
    if m.belts and not any(m.acc[p] and p != q for p, (q, _) in m.belts.items()): e.append('輸送帶沒有地方放')
    for p, a in m.acc.items():
        if m.st[p][0] == 'counter' and not a: e.append(f'檯面 {p} 用不到，請改成 #')
    ch = lv.get('change') or {}; halves = [lv['orderCycle'], ch.get('orderCycle', lv['orderCycle'])]; used = {r for c in halves for o in c for r in o}
    for c in halves:
        if len({r for o in c for r in o}) > 3: e.append('同時超過 3 種菜')
    for q in map(tuple, ch.get('opens', [])):
        if m.st.get(q, ('',))[0] not in ('table', 'hatch'): e.append(f'opens {q} 不是桌子或出餐口')
    for r in used:
        rc = REC.get(r)
        if not rc: e.append(f'沒有食譜 {r}'); continue
        if rc['container'] != 'none':
            if not m.by.get('rack'): e.append('缺容器架')
            cont = eff_container(lv, rc)
            if cont not in rc.get('containers', [rc['container']]): e.append(f'{r} 不能用容器 {cont}')
        if rc.get('dispense'):
            ds = m.by.get('dispenser:' + r) or m.by.get('dispenser')
            if not ds: e.append(f'{r} 缺供應機 {rc["dispense"]["tile"]}')
            continue
        if rc.get('cook') and not m.by.get(PROC[rc['cook']]['station']):
            e.append(f'{r} 缺 {PROC[rc["cook"]]["station"]}')
        for p in rc['parts']:
            if not m.by.get('crate:' + p['item']): e.append(f'{r} 缺食材箱 {p["item"]}')
            for s in p['steps']:
                if not m.by.get(PROC[s]['station']): e.append(f'{r} 缺 {PROC[s]["station"]}')
    items = {p['item'] for r in used if r in REC and not REC[r].get('dispense') for p in REC[r]['parts']}
    for c, it in lv['crates'].items():
        if it not in items: e.append(f'食材箱 {c}（{it}）沒有食譜用到')
        if not any(c in r for r in g): e.append(f'地圖上沒有食材箱 {c}')
    for k in ('trash', 'counter') + (('hatch',) if lv['service'] == 'counter' else ('table',)) + (('sink',) if lv['features']['wash'] else ()):
        if not m.by.get(k): e.append(f'缺 {k}')
    if lv['service'] == 'buffet':
        slots = {c: v for c, v in lv.get('buffet', {}).items()}
        for c, v in slots.items():
            if not any(c in row for row in g): e.append(f'地圖上沒有餐檯 {c}')
            if v.get('dish') not in REC: e.append(f'餐檯 {c} 沒有食譜 {v.get("dish")}')
        for r in used:
            if r in REC and REC[r]['container'] != 'none' and not any(v.get('dish') == r for v in slots.values()) and not any(v.get('dish') == r for v in ch.get('buffet', {}).values()):
                e.append(f'自助餐 {r} 缺餐檯')
    if lv['service'] in ('table', 'buffet') and len(m.by.get('table', [])) - len(ch.get('opens', [])) < max(CAP.values()): e.append('桌子少於同時訂單上限')
    if len(m.by.get('counter', [])) < 4: e.append('檯面太少（至少 4）')
    if lv['service'] == 'counter' and lv['index'] >= NC['fromLevelIndex'] and len(m.by.get('hatch', [])) - len(ch.get('opens', [])) < 2: e.append('有指名結帳的櫃檯關卡至少要兩個出餐口（結帳時會擋住一個）')
    sp = [tuple(p) for p in lv['spawns']]
    if len(set(sp)) != CFG['maxPlayers'] or any(p not in m.floor for p in sp): e.append('出生點要有 4 個不同的地板格')
    doors = {tuple(d) for d in lv.get('doors', [])}
    if doors:
        if not doors <= m.floor: e.append('doors 要在地板上')
        rest = m.floor - doors; zones = []
        while rest:
            z = set(m.bfs(next(iter(rest)), doors)) - doors; zones.append(z); rest = rest - z
        if len(zones) != len(lv['zones']): e.append(f'關上 doors 後是 {len(zones)} 區，zones 寫了 {len(lv["zones"])} 區')
        zi = lambda p: {i for i, z in enumerate(zones) if any(a in z for a in m.acc[p])}
        for z in lv['zones']:
            if not any(tuple(z['cell']) in q for q in zones): e.append(f'區域 {z["name"]} 的 cell 不在任何一區')
        pairs = {}
        for p in m.puts:
            q = zi(p)
            if len(q) >= 2: pairs[frozenset(q)] = pairs.get(frozenset(q), 0) + 1
        for p, (q, _) in m.belts.items():
            u = zi(p) | zi(q)
            if len(u) >= 2 and p != q: pairs[frozenset(u)] = pairs.get(frozenset(u), 0) + 1
        lone = [i for i in range(len(zones)) if not any(i in k for k in pairs)]
        if lone: e.append('有一區沒有可以傳東西的檯面')
        lv['_handoff'] = sum(pairs.values())
        if lv['_handoff'] < 3: e.append('分區關卡能傳東西的地方少於 3 個')
        # 每一區至少有兩種工作站，免得有人沒事做
        for i, z in enumerate(zones):
            ks = {m.st[p][0] for p in m.st if i in zi(p)} - {'counter', 'trash', 'belt'}
            if not ks & {'board', 'pot', 'wok', 'griddle', 'fryer', 'drinks', 'oven', 'dispenser', 'breading', 'buffet', 'sink'}: e.append(f'第 {i + 1} 區沒有加工站')
            if len(ks) < 2: e.append(f'第 {i + 1} 區只有 {ks}')
    px = cell_px(W, H, 667, 375); lo = cell_px(W, H, 667, 325)
    if px < 44: e.append(f'667×375 時一格只有 {px:.0f}px，小於 44')
    if lo < 40: e.append(f'有瀏覽器工具列時一格只有 {lo:.0f}px，小於 40')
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
    rng = random.Random(seed); lv = m.lv; sg = STAGE[lv['index']]; T = sg['levelSec']; warm = 15 if lv.get('tutorial') else 0; T += warm
    todo, k0, W, gap, wr = plan(m, n, 60); M = target(todo[:k0]); cut = T - max(CFG['lastOrderSec'], W); todo = list(todo)
    tableM = lv['service'] == 'table'; wash = lv['features']['wash']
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
    named = n >= NC['minConnected'] and lv['index'] >= NC['fromLevelIndex']; ngap = NC['gapSec'].get(str(lv['index']), 0); nlast = NC['firstSec'] + warm - ngap; nturn = rng.randrange(n); call = active = None; stat.update(named=0, late=0, shrink=0)
    shut = {tuple(p) for p in (lv.get('change') or {}).get('opens', [])}; at = (lv.get('change') or {}).get('atSec', 0) + warm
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
        q = dict(o=o, items=items, t0=now, pat=pat + (warm if now < 1 else 0), took=not tableM, busy=False, tb=tb, gone=False)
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
        goal = o['tb'] if tableM else m.near(c, [p for p in m.by['hatch'] if is_open(p)])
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
            base = todo[0][0] + shift + (warm if todo[0][0] > 0 else 0)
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
            W, H = lv['size']; bad += bool(e)
            print(('錯 ' if e else '好 ') + f"{lv['id']} {lv['name']} {W}×{H}，667×375 一格 {cell_px(W, H, 667, 375):.0f}px，可傳檯面 {lv.get('_handoff', '-')}", *e, sep='\n    ' if e else '')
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
