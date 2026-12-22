#!/usr/bin/env python3
"""一鍋亂計分模擬（只用標準函式庫）。用途：檢查 docs/design/BENCHMARK.md 的星數門檻是否合理。

這是簡化模型，不是實測。下面標「假設」的數字都沒有真人資料，試玩後要換掉。
用法：python3 -I docs/design/sim/score_sim.py [每格場數]
"""
import json, math, pathlib, random, sys
from multiprocessing import Pool

# ---- 規則：直接讀 scoring.v1.json ----
CFG = json.loads((pathlib.Path(__file__).resolve().parent.parent / 'scoring.v1.json').read_text(encoding='utf-8'))
ik = lambda d: {int(k): v for k, v in d.items()}
EFF, INIT, CAP, PCT = (ik(CFG[k]) for k in ('playerEfficiency', 'initialOrders', 'maxOrders', 'starRatio'))
LOST, BURN = CFG['penalty']['customerLeft'], CFG['penalty']['burnt']
CHOP, COOK, BURN_AFTER, WASH = (CFG['stationSec'][k] for k in ('chop', 'cook', 'burnAfterDone', 'wash'))
r5 = lambda x: int(5 * math.floor(x / 5 + .5))

# 食譜：食材的 (要切, 要煮)
R = {
    'toast': [(0, 1)], 'soup1': [(1, 1)], 'salad': [(1, 0), (1, 0)],
    'burger': [(1, 1), (1, 0), (0, 0)], 'pasta': [(0, 1), (1, 0), (0, 0)],
    'stew': [(1, 1), (0, 1), (0, 0)], 'platter': [(1, 0), (1, 0), (0, 0)],
}
price = lambda r: 10 * len(R[r]) + 5 * sum(a + b for a, b in R[r])
# 關卡：秒數、負載、耐心係數、食譜輪替、桌邊服務、要洗盤、地形額外走路倍率（假設）
LV = {
    '1 入門': dict(T=180, u=.60, k=1.2, rec=['soup1'], table=0, wash=0, far=1.0),
    '4 進階': dict(T=240, u=.75, k=1.0, rec=['burger', 'salad'], table=1, wash=1, far=1.0),
    '7 機關': dict(T=240, u=.85, k=.9, rec=['burger', 'pasta', 'salad'], table=1, wash=1, far=1.15),
    '10 挑戰': dict(T=240, u=.95, k=.8, rec=['burger', 'stew', 'platter'], table=1, wash=1, far=1.15),
}
# 玩家程度（全部是假設）：每次決定的停頓秒數、走路繞路倍率、做錯重來機率、多人時撞工／發呆機率、忘記鍋子的平均秒數
SK = {
    '新手': dict(think=2.6, walk=1.35, err=.12, clash=.16, forget=7),
    '一般': dict(think=1.5, walk=1.18, err=.06, clash=.10, forget=4),
    '熟練': dict(think=.8, walk=1.06, err=.025, clash=.05, forget=2),
    '高手': dict(think=.4, walk=1.0, err=.01, clash=.02, forget=1),
}
WALK = 1.7   # 兩個工作站之間平均走路秒數（假設；長邊 4 秒）
TAP = .3     # 拿放一次的時間

def work(r, lv):
    """W：一人從頭做到出餐的估計秒數（同 BENCHMARK 的定義；煮的等待只算一半，因為可以先做別的）"""
    s = 0
    for ch, ck in R[r]:
        s += 2 * WALK * lv['far'] + 2 * TAP + ch * (CHOP + WALK * lv['far'] * ck) + ck * COOK * .5
    s += 3 * WALK * lv['far'] + 3 * TAP
    if lv['wash']: s += WASH + 2 * WALK * lv['far']
    if lv['table']: s += 3 * WALK * lv['far']
    return s

def plan(lv, n):
    """固定訂單表：(出現時間, 食譜, 耐心)"""
    ws = [work(r, lv) for r in lv['rec']]; Wm = sum(ws) / len(ws)
    gap = Wm / (EFF[n] * lv['u']); cut = lv['T'] - max(30, Wm)
    out = []; t = [0.0] * INIT[n]
    k = 1
    while k * gap <= cut: t.append(k * gap); k += 1
    for i, x in enumerate(t):
        r = lv['rec'][i % len(lv['rec'])]
        out.append((x, r, min(110, max(45, 2.5 * work(r, lv))) * lv['k']))
    return out, Wm, gap

def full(p): return sum(price(r) + r5(price(r) * .5) for _, r, _ in p)
def stars_at(p, n): M = full(p); return [r5(M * q) for q in PCT[n]]

def play(lvname, n, skills, seed, drop=None, adjust=True, single=True, slow=1.0, clash=1.0, lag=None):
    """drop=(player, from, to)：該玩家斷線區間；adjust=是否做斷線補償；single=一個失誤只扣一次"""
    rng = random.Random(seed); lv = LV[lvname]; T = lv['T']
    todo, Wm, gap = plan(lv, n); M = M0 = full(todo); cutoff = max(30, Wm); todo = list(todo)
    # 表定訂單之後再接同樣輪替的備用訂單，只有補單補得快才用得到
    ln = len(todo)
    for i in range(ln, ln * 4):
        rr = lv['rec'][i % len(lv['rec'])]; todo.append((todo[-1][0] + gap, rr, min(110, max(45, 2.5 * work(rr, lv))) * lv['k']))
    score = 0; orders = []; late = 0
    boards = [0.0] * max(2, n); pots = [None] * max(2, min(4, n + 1)); plates = CAP[n] + 1; dirty = []
    free = [0.0] * n; ev = []  # (time, fn)
    st = dict(served=0, lost=0, burn=0, ded=0, lostval=0); credits = []
    crowd = 1 + .06 * (n - 1)  # 多人互擋（假設）
    # 個人差異
    sk = [dict(SK[s]) for s in skills]
    for i, q in enumerate(sk):
        q['think'] *= slow; q['walk'] *= slow; q['clash'] *= clash
        q['think'] += lag[i] if lag else 0
    def add(x):
        nonlocal score; score = max(0, score + x)
    def w(i, m=1.0): return WALK * lv['far'] * sk[i]['walk'] * crowd * m * rng.uniform(.6, 1.4)
    t = 0.0; dt = .25; dropped_done = False; shift = 0.0; low_since = 0.0; seen = 0
    # 第 1 關：先送出第一道菜才開始計時，這裡以前 15 秒不扣時間近似
    if lvname.startswith('1'): T += 15; warm = 15
    else: warm = 0
    while t < T:
        for e in [e for e in ev if e[0] <= t]: ev.remove(e); e[1]()
        off = drop and drop[1] <= t < drop[2]
        comp = adjust and drop and drop[1] + 10 <= t < drop[2]
        conn = n - (1 if off else 0)
        # 斷線補償：10 秒後，出單時鐘按在線人數的效率放慢，目標分 M 也按同比例降低；當時在場的舊單離開不扣分
        if comp:
            k = 1 - EFF[max(1, conn)] / EFF[n]; shift += dt * k; M -= M0 * k * dt / lv['T']
        if comp and not dropped_done:
            dropped_done = True
            for o in orders: o['grace'] = True
        capn = CAP[max(1, conn)] if comp else CAP[n]
        low = INIT[max(1, conn)] if comp else INIT[n]
        if len(orders) >= low: low_since = t
        while todo and (todo[0][0] + shift + warm * (todo[0][0] > 0) <= t or t - low_since >= 3):
            early = todo[0][0] + shift + warm * (todo[0][0] > 0) - t
            if early > 0: shift -= early; low_since = t  # 提早補單，後面的單跟著往前
            if len(orders) >= capn: break
            _, r, pat = todo.pop(0)
            if t > T - cutoff: continue
            seen += 1
            orders.append(dict(r=r, t0=t, pat=pat, ing=[0] * len(R[r]), took=not lv['table'], st='open', plate=0))
        for o in orders[:]:
            if t - o['t0'] > o['pat'] + warm:
                if o['st'] == 'serving': continue
                orders.remove(o); st['lost'] += 1
                for j, p in enumerate(pots):
                    if p and p['o'] is o: p['orphan'] = True
                if o.get('grace'): continue
                c = LOST
                if single and o.get('burnt'): c -= min(LOST, BURN * min(1, o['burnt']))
                add(-c); st['ded'] += c
        for j, p in enumerate(pots):
            if p and not p.get('taken') and t > p['ready'] + BURN_AFTER:
                pots[j] = None; st['burn'] += 1; add(-BURN); st['ded'] += BURN
                if not p.get('orphan'): p['o']['ing'][p['i']] = 0; p['o']['burnt'] = p['o'].get('burnt', 0) + 1
        for i in range(n):
            if free[i] > t: continue
            if off and i == drop[0]: continue
            s = sk[i]; th = rng.expovariate(1 / s['think']) * .6 + s['think'] * .4
            if n > 1 and rng.random() < s['clash']: free[i] = t + th + w(i); continue
            if rng.random() < s['err']: free[i] = t + th + 2 * w(i); continue
            job = None
            for j, p in enumerate(pots):   # 鍋子冒煙了，先把食物盛起來
                if p and not p.get('taken') and not p.get('orphan') and t > p.setdefault('see', p['ready'] + 6 * rng.random() + rng.expovariate(1 / s['forget'])) and p['o']['ing'][p['i']] == 2:
                    p['taken'] = True; d = th * .5 + w(i) + TAP; job = d
                    ev.append((t + d, lambda j=j: pots.__setitem__(j, None))); break
            if job: free[i] = t + job; continue
            for o in sorted(orders, key=lambda o: o['t0'] + o['pat']):
                if o['st'] == 'serving': continue
                if not o['took']:
                    if o.get('tk'): continue
                    o['tk'] = 1; d = th + w(i) + TAP
                    ev.append((t + d, lambda o=o: o.__setitem__('took', True))); job = d; break
                if all(x == 2 for x in o['ing']):
                    # 裝盤與出餐
                    if plates <= 0: continue
                    fr = 0
                    for j, p in enumerate(pots):
                        if p and p['o'] is o: fr = max(fr, rng.expovariate(1 / s['forget'])) ; p['taken'] = True; p['j'] = j
                    plates -= 1; o['st'] = 'serving'; d = th + min(fr, 8) * .5 + 3 * w(i) + 3 * TAP
                    def fin(o=o, ta=t + d):
                        nonlocal plates
                        for j, p in enumerate(pots):
                            if p and p['o'] is o: pots[j] = None
                        if o not in orders: return
                        orders.remove(o); left = 1 - (ta - o['t0'] - warm) / o['pat']; P = price(o['r'])
                        if left <= 0:
                            add(-LOST); st['lost'] += 1; st['ded'] += LOST
                        else:
                            add(P + r5(P * (.5 if left > .6 else .25 if left > .3 else 0))); st['served'] += 1
                        if lv['wash']: ev.append((ta + (8 if lv['table'] else 5), lambda: dirty.append(1)))
                        else: plates += 1
                    ev.append((t + d, fin)); job = d; break
                hit = False
                for k, x in enumerate(o['ing']):
                    if x: continue
                    ch, ck = R[o['r']][k]; d = th + 2 * w(i) + 2 * TAP
                    if ch:
                        b = min(range(len(boards)), key=lambda b: boards[b])
                        if boards[b] > t + d: continue
                        boards[b] = t + d + CHOP; d += CHOP
                    if ck:
                        fp = [j for j, p in enumerate(pots) if p is None]
                        if not fp:
                            op = [j for j, p in enumerate(pots) if p.get('orphan') and not p.get('taken')]
                            if not op: continue
                            fp = op
                        if ch: d += w(i)
                        j = fp[0]; pots[j] = dict(o=o, i=k, ready=t + d + COOK)
                        o['ing'][k] = 1
                        ev.append((t + d + COOK, lambda o=o, k=k, p=pots[j]: o['ing'].__setitem__(k, 2) if o['ing'][k] == 1 and p in pots else None))
                    else:
                        o['ing'][k] = 1; ev.append((t + d, lambda o=o, k=k: o['ing'].__setitem__(k, 2)))
                    job = d; hit = True; break
                if hit: break
            if job is None and dirty:
                dirty.pop(); d = th + 2 * w(i) + WASH; job = d
                def wd():
                    nonlocal plates; plates += 1
                ev.append((t + d, wd))
            free[i] = t + (job if job else .5)
        t += dt
    th3 = [r5(M * q) for q in PCT[n]]
    return score, sum(score >= x for x in th3), M, st

def cell(a):
    lv, n, s, runs, kw = a
    out = [play(lv, n, s, 1000 + i, **kw) for i in range(runs)]
    f = lambda k: sum(o[1] >= k for o in out) / runs
    fr = sorted(o[0] / o[2] for o in out)
    return a, f(1), f(2), f(3), fr[runs // 10], fr[runs // 2], fr[runs * 9 // 10], sum(o[3]['lost'] for o in out) / runs, sum(o[3]['burn'] for o in out) / runs, sum(o[3]['served'] for o in out) / runs

def table(title, jobs, po):
    print(f'\n## {title}\n關卡 人數 玩家 | 1★ 2★ 3★ | 得分÷M 後10% 中位 前10% | 送出 漏單 燒焦')
    for a, s1, s2, s3, lo, mid, hi, lost, burn, sv in po.imap(cell, jobs):
        print(f"{a[0]} {a[1]}人 {'+'.join(dict.fromkeys(a[2])) } {a[4] or ''} | {s1:.0%} {s2:.0%} {s3:.0%} | {lo:.2f} {mid:.2f} {hi:.2f} | {sv:.1f} {lost:.1f} {burn:.1f}")

if __name__ == '__main__':
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    for l in LV:
        for n in (1, 2, 3, 4):
            p, W, g = plan(LV[l], n); print(l, n, f'W={W:.0f} 間隔={g:.0f} 表定單數={len(p)} 耐心={p[0][2]:.0f} M={full(p)}', stars_at(p, n))
    N = (1, 2, 3, 4)
    with Pool() as po:
        table('基本', [(l, n, [s] * n, runs, {}) for l in LV for n in N for s in SK], po)
        table('敏感度：每個人都再慢 25%', [(l, n, [s] * n, runs, dict(slow=1.25)) for l in ('4 進階', '10 挑戰') for n in N for s in ('新手', '一般', '熟練')], po)
        table('敏感度：撞工多一倍', [(l, n, [s] * n, runs, dict(clash=2)) for l in ('4 進階', '10 挑戰') for n in N[1:] for s in ('一般', '熟練')], po)
        table('強弱混搭、一人網路很差（每個動作多 0.6 秒）', [('7 機關', 2, ['熟練', '新手'], runs, {}), ('7 機關', 2, ['一般', '一般'], runs, dict(lag=[0, .6])), ('7 機關', 4, ['一般'] * 4, runs, dict(lag=[0, 0, 0, .6]))], po)
        table('一人從 1:20 起斷線 60 秒／到結束：有補償與沒補償', [('7 機關', n, ['一般'] * n, runs, dict(drop=(n - 1, 80, e), adjust=x)) for n in N[1:] for e in (140, 999) for x in (True, False)], po)
        table('同一失誤扣兩次會差多少', [('10 挑戰', n, ['新手'] * n, runs, dict(single=x)) for n in N for x in (True, False)], po)
