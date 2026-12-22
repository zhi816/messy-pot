#!/usr/bin/env python3
"""三星門檻檢查：用 score_sim.py 模擬「程度不一的隊伍」，比較現行門檻和 COMPARISON.md 的建議。

score_sim 的表假設每個人程度相同，所以結果偏向全過或全不過。這裡讓每一隊、每個人都有落差，比較接近真的朋友團。
隊伍程度與落差都是假設，沒有真人資料；試玩後要換掉。
用法：python3 -I docs/design/sim/star_fit.py [每格場數，預設 800，約 20 秒]
"""
import pathlib, random, sys
from multiprocessing import Pool
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import score_sim as S

ORDER = ['新手', '一般', '熟練', '高手']            # score_sim 的四種程度 = 0、1、2、3
GROUPS = {'新手團': (0.2, .35), '一般團': (1.0, .35), '練過的團': (1.6, .30), '熟練團': (2.0, .25)}
# 建議門檻：佔 M 的比例，1–4 人
TWO = {'1 入門': (.65, .65, .70, .75), '4 進階': (.60, .60, .70, .80), '7 機關': (.55, .50, .60, .70), '10 挑戰': (.55, .50, .60, .70)}
THREE = {'1 入門': (1.0, 1.0, 1.05, 1.05), '4 進階': (.90, .90, 1.05, 1.15), '7 機關': (.85, .80, .90, 1.0), '10 挑戰': (.85, .80, .95, 1.05)}

def skill(x):
    x = min(3, max(-.4, x)); i = min(2, max(0, int(x))); a, b = S.SK[ORDER[i]], S.SK[ORDER[i + 1]]
    return {k: max(.01, a[k] + (b[k] - a[k]) * (x - i)) for k in a}

def cell(a):
    lv, n, g, runs = a; mu, sd = GROUPS[g]; rng = random.Random(int(mu * 100) + n * 7 + len(lv) * 31); out = []
    for i in range(runs):
        base = rng.gauss(mu, sd * .7); names = []
        for j in range(n):
            S.SK[f'p{j}'] = skill(base + rng.gauss(0, sd * .7)); names.append(f'p{j}')
        r = S.play(lv, n, names, 5000 + i); out.append(r[0] / r[2])
    return (lv, n, g), sorted(out)

if __name__ == '__main__':
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    with Pool() as po: D = dict(po.imap(cell, [(l, n, g, runs) for l in S.LV for n in (1, 2, 3, 4) for g in GROUPS]))
    pct = lambda f, x: round(100 * sum(v >= x - 1e-9 for v in f) / len(f))
    now = lambda l, n: S.PCT[n]
    new = lambda l, n: (S.PCT[n][0], TWO[l][n - 1], THREE[l][n - 1])
    for title, th in (('現行 scoring.v1.json', now), ('建議', new)):
        print(f'\n## {title}（1★/2★/3★ 達成率 %）\n關卡 人數 門檻 ' + ' '.join(GROUPS))
        for l in S.LV:
            for n in (1, 2, 3, 4):
                t = th(l, n); print(l, n, '/'.join(f'{x:.2f}' for x in t), ' '.join('/'.join(str(pct(D[l, n, g], x)) for x in t) for g in GROUPS))
