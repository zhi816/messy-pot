#!/usr/bin/env python3
"""模擬器的幾個不變條件。"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import simulate as S  # noqa: E402

DRAFTS = HERE.parents[1] / 'docs' / 'levels' / 'drafts' / 'redesign'
FAILS = []


def check(ok, msg):
    if not ok:
        FAILS.append(msg)


def load(lid):
    return json.loads((DRAFTS / f'{lid}.json').read_text(encoding='utf-8'))


def main():
    ids = sorted(p.stem for p in DRAFTS.glob('*.json'))
    for lid in ids:
        lv = load(lid)
        for n in (1, 2, 3, 4):
            for seed in (1000, 1001):
                sim = S.Sim(lv, n, seed, 'smallest', 0.7)
                peak = {'window': 0, 'neg': 0, 'prechill_take': 0}

                def snap(sim=sim, peak=peak):
                    peak['window'] = max(peak['window'], sim.window_present())
                    for c, stock in list(sim.station_stock.items()):
                        if stock < 0 or stock > sim.station_cap:
                            peak['neg'] += 1
                    for bag in (sim.stall_stock, sim.prep_stock):
                        if any(v < 0 for v in bag.values()):
                            peak['neg'] += 1

                # 預做小菜從冷藏櫃拿出來：包住扣庫存的那一步，看當時手上的工作是不是預做
                orig_eating = sim.eating

                def eating(dt, orig_eating=orig_eating, snap=snap):
                    snap()
                    return orig_eating(dt)

                sim.eating = eating
                res = sim.run()
                snap()
                tp = res['timePct']
                total = sum(tp.values())
                check(abs(total - 100) <= 0.6, f'{lid} {n}人 seed {seed} 時間分配合計 {total:.1f}，不是 100')
                check(peak['neg'] == 0, f'{lid} {n}人 seed {seed} 出現負庫存')
                check(peak['window'] <= 6, f'{lid} {n}人 seed {seed} 窗口同時 {peak["window"]} 組，超過 6')
                log = res.get('dumbLog') or []
                if n == 1:
                    check(not log, f'{lid} 單人用了送菜梯')
                for ev in log:
                    if ev[0] == 'pick':
                        check(ev[1] == ev[2], f'{lid} {n}人 送菜梯在 {ev[1]} 樓側取出，目的地是 {ev[2]} 樓側')
                    if ev[0] == 'drop':
                        check(ev[1] != ev[2], f'{lid} {n}人 送菜梯放菜和目的地同一側')

    # 預做的小菜不能從冷藏櫃拿：直接檢查判斷式
    src = (HERE / 'simulate.py').read_text(encoding='utf-8')
    check('prechill' not in src, '舊的預做小菜邏輯還在')
    check('alleyFridge' not in src and 'alleyRestock' not in src, '還在讀舊的 alleyFridge／alleyRestock')

    # 送菜梯：2 人以上，1-5、1-6 應該真的有從目的地那一側取出
    for lid in ('1-5', '1-6'):
        lv = load(lid)
        picks = 0
        for n in (2, 4):
            sim = S.Sim(lv, n, 1000, 'smallest', 0.7)
            res = sim.run()
            picks += sum(1 for ev in res.get('dumbLog') or [] if ev[0] == 'pick' and ev[1] == ev[2])
        check(picks > 0, f'{lid} 沒有任何送菜梯取菜紀錄')

    # 星線：同一個程序先校正入門關、再校正一般關，一般關仍用 25%
    import calibrate_stars as C
    orig_scores = C.scores

    def fake_scores(lv, n, eff, runs, seed0):
        if eff == C.CAL['novice_eff']:
            return [100] * 20
        if eff == C.CAL['avg_eff']:
            return [300] * 14 + [600] * 6     # 30% 至少 600
        if eff == C.CAL['good_eff']:
            return [300] * 6 + [600] * 8 + [900] * 6   # 70% 至少 600
        return [700] * 20

    try:
        C.scores = fake_scores
        intro_res = C.calibrate((str(DRAFTS / '1-1.json'), 1, 20))[2]
        normal_res = C.calibrate((str(DRAFTS / '1-3.json'), 1, 20))[2]
    finally:
        C.scores = orig_scores
    check(C.avg3_for('1-1') == 0.35, '入門關 3★ 上限應為 0.35')
    check(C.avg3_for('1-3') == 0.25, '校正入門關之後，一般關 3★ 上限應仍為 0.25')
    check(intro_res['ok'] and intro_res['rates']['avg3'] == 0.30, f'入門關應允許一般玩家 30% 拿 3★：{intro_res}')
    check(normal_res['rates']['avg3'] <= 0.25 or not normal_res['ok'], f'一般關放寬了 3★ 上限：{normal_res}')
    check(not normal_res['ok'], f'一般關一般玩家 30% 拿 3★ 不應通過：{normal_res}')
    check(not hasattr(C, 'AVG3'), 'calibrate_stars 仍有全域 AVG3')

    # 2-3 騎樓交餐限制、獨立選桌亂數、1-4..1-6 吃飯 25 秒與 30% 滿桌小費
    lv23 = load('2-3')
    sim23 = S.Sim(lv23, 2, 1000, 'smallest', 0.7)
    check(sim23.curb_arcade is not None and len(sim23.curb_arcade) >= 10, '2-3 缺少 curb.arcade')
    for c in sim23.curb_cells:
        g_tmp = S.Group(1, 0.0, 'curb')
        g_tmp.spot = c
        st = sim23.serve_targets(g_tmp)
        check(bool(st) and st.issubset(sim23.curb_arcade), f'2-3 機車格 {c} 可從騎樓外交餐：{st}')
    for lid in ('1-4', '1-5', '1-6'):
        simh = S.Sim(load(lid), 2, 1000, 'largest', 0.7)
        check(simh.eat_sec == 25.0, f'{lid} 吃飯時間應為 25 秒，實際 {simh.eat_sec}')
        check(abs(simh.fit_bonus - 0.3) < 1e-9, f'{lid} 滿桌小費應為 30%，實際 {simh.fit_bonus}')
        check(hasattr(simh, 'srng') and simh.srng is not simh.rng, f'{lid} 選桌未用獨立亂數 srng')

    # 三種帶位策略：同序客人的原始人數與點菜抽籤必須相同
    for lid in ('1-4', '1-5', '1-6'):
        lv = load(lid)
        runs = []
        for strategy in ('smallest', 'random', 'largest'):
            simh = S.Sim(lv, 3, 1000, strategy, 0.7)
            initial = [dict(c) for c in simh.customers]
            check(bool(initial) and simh.customer_index == 0, f'{lid} 初始化未預先產生客人')
            state = simh.rng.getstate()
            simh.run()
            check(simh.customers == initial, f'{lid} {strategy} 模擬中改動了預生成客人序列')
            check(simh.rng.getstate() == state, f'{lid} {strategy} 模擬中消耗了客人亂數')
            regular = [g for g in simh.groups if g.kind not in ('feast', 'student')]
            check([g.customer_index for g in regular] == list(range(len(regular))), f'{lid} {strategy} 客人索引不連續')
            by_index = {}
            for i, g in enumerate(regular):
                c = initial[i]
                check(g.kind == c['kind'], f'{lid} {strategy} 第 {i} 組種類不同')
                check(g.size == c['size'] or (c['kind'] == 'dine' and c['size'] >= 6 and g.size == 4),
                      f'{lid} {strategy} 第 {i} 組人數不是原始人數或 6→4')
                if g.kind == 'dine' and g.orders:
                    phases = [[cdishes[min(len(cdishes)-1, int(u*len(cdishes)))] for u in c['dishDraws'][:g.size]]
                              for cdishes in simh.phases]
                    check(g.orders in phases, f'{lid} {strategy} 第 {i} 組點菜與預生成抽籤不同')
                by_index[i] = (c['kind'], c['size'], tuple(c['dishDraws']), g.size,
                               tuple(g.orders) if g.kind == 'dine' and lid != '1-6' else None)
            runs.append(by_index)
        check(initial == S.Sim(lv, 3, 1000).customers, f'{lid} 相同 seed 的客人序列不可重現')
        for other in runs[1:]:
            common = min(len(runs[0]), len(other))
            check(common > 0, f'{lid} 沒有可比對的客人')
            for i in range(common):
                a, b = runs[0][i], other[i]
                check(a[:3] == b[:3], f'{lid} 第 {i} 組在不同帶位策略下的原始人數或點菜不同')
                if a[3] == b[3] and a[4] and b[4]:
                    check(a[4] == b[4], f'{lid} 第 {i} 組在不同帶位策略下的實際點菜不同')
                else:
                    # 6→4 時，只比較保留下來的前幾道菜。
                    if a[4] and b[4]:
                        k = min(len(a[4]), len(b[4]))
                        check(a[4][:k] == b[4][:k], f'{lid} 第 {i} 組替換後的點菜前段不同')

    # check.json 的 file 要是相對 repo 的路徑
    import check_maps
    cs = check_maps.to_json(check_maps.run([DRAFTS / '1-1.json']))
    check(cs['levels'][0]['file'] == 'docs/levels/drafts/redesign/1-1.json', f"check.json 路徑不是相對路徑：{cs['levels'][0]['file']}")

    if FAILS:
        print('失敗：')
        for f in FAILS:
            print('-', f)
        return 1
    print('selftest 通過')
    return 0


if __name__ == '__main__':
    sys.exit(main())
