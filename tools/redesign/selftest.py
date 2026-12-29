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
                    for c, stock in list(sim.drink.items()):
                        if stock < 0:
                            peak['neg'] += 1
                    for c, items in sim.fridge.items():
                        if any(v < 0 for v in items.values()):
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
    check("not j.get('prechill') and j['dish'] in s.chilled" in src, '預做小菜可能從冷藏櫃取出')

    # 送菜梯：2 人以上，1-5、1-6 應該真的有從目的地那一側取出
    for lid in ('1-5', '1-6'):
        lv = load(lid)
        picks = 0
        for n in (2, 4):
            sim = S.Sim(lv, n, 1000, 'smallest', 0.7)
            res = sim.run()
            picks += sum(1 for ev in res.get('dumbLog') or [] if ev[0] == 'pick' and ev[1] == ev[2])
        check(picks > 0, f'{lid} 沒有任何送菜梯取菜紀錄')

    if FAILS:
        print('失敗：')
        for f in FAILS:
            print('-', f)
        return 1
    print('selftest 通過')
    return 0


if __name__ == '__main__':
    sys.exit(main())
