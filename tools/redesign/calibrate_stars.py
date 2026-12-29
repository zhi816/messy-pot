#!/usr/bin/env python3
"""依企劃 starRule 校正 1★/2★/3★，回寫草稿的 stars 欄位。

  python3 tools/redesign/calibrate_stars.py                 # 全部草稿，每組 60 次
  python3 tools/redesign/calibrate_stars.py --quick          # 每組 6 次，只看趨勢
  python3 tools/redesign/calibrate_stars.py --no-write       # 不回寫
  python3 tools/redesign/calibrate_stars.py --jobs 4         # 平行處理

規則（planner-v3-params.json starRule）：
  新手效率 0.5：至少 95% 拿到 1★
  一般效率 0.7：至少 90% 拿到 2★，最多 25% 拿到 3★
  熟練效率 0.9：55%～80% 拿到 3★
  相鄰星線至少差「完美玩家平均分」的 18%
完美玩家平均分 = 效率 1.0 的平均分數（四捨五入到 5 的倍數）。分數可能超過它。
四種效率用同一組種子，減少亂數差異。帶位關用「最小可坐桌」策略。

沒有任何組合同時滿足全部條件時，仍寫入最接近的門檻，並標記 fallback=true 與違反的條件。
"""
import argparse, json, os, pathlib, sys
from multiprocessing import Pool

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DRAFTS = ROOT / 'docs' / 'levels' / 'drafts' / 'redesign'
sys.path.insert(0, str(HERE))
import simulate as S  # noqa: E402

PARAMS = json.loads((HERE / 'inputs' / 'planner-v3-params.json').read_text(encoding='utf-8'))
RULE = PARAMS['starRule']
CAL = RULE['calibrate']
INTRO = CAL.get('intro') or {}


def avg3_for(lid):
    if str(lid) in (INTRO.get('levels') or []):
        return float(INTRO.get('avg_3star_max', CAL['avg_3star_max']))
    return float(CAL['avg_3star_max'])


def scores(lv, n, eff, runs, seed0):
    return sorted(S.Sim(lv, n, seed0 + i, 'smallest', eff).run()['score'] for i in range(runs))


def rate(xs, th):
    return sum(1 for x in xs if x >= th) / len(xs)


def r5(x):
    return int(round(x / 5.0) * 5)


def violations(nov, avg, good, full, gap, t, avg3):
    a1, a2, a3 = t
    v = []
    if rate(nov, a1) < CAL['novice_1star']:
        v.append(f'新手拿 1★ 只有 {rate(nov, a1):.0%}（要 ≥{CAL["novice_1star"]:.0%}）')
    if rate(avg, a2) < CAL['avg_2star']:
        v.append(f'一般玩家拿 2★ 只有 {rate(avg, a2):.0%}（要 ≥{CAL["avg_2star"]:.0%}）')
    if rate(avg, a3) > avg3:
        v.append(f'一般玩家拿 3★ 有 {rate(avg, a3):.0%}（要 ≤{avg3:.0%}）')
    lo, hi = CAL['good_3star']
    if not (lo <= rate(good, a3) <= hi):
        v.append(f'熟練玩家拿 3★ 有 {rate(good, a3):.0%}（要 {lo:.0%}～{hi:.0%}）')
    if a2 - a1 < gap:
        v.append(f'2★−1★ 只差 {a2 - a1}（要 ≥{gap:.0f}，即完美玩家平均分 {full} 的 18%）')
    if a3 - a2 < gap:
        v.append(f'3★−2★ 只差 {a3 - a2}（要 ≥{gap:.0f}，即完美玩家平均分 {full} 的 18%）')
    return v


def shortfall(nov, avg, good, gap, t, avg3):
    a1, a2, a3 = t
    lo, hi = CAL['good_3star']
    g3 = rate(good, a3)
    return (max(0.0, CAL['novice_1star'] - rate(nov, a1)) + max(0.0, CAL['avg_2star'] - rate(avg, a2))
            + max(0.0, rate(avg, a3) - avg3) + max(0.0, lo - g3) + max(0.0, g3 - hi)
            + max(0.0, gap - (a2 - a1)) / max(1.0, gap) * 0.5 + max(0.0, gap - (a3 - a2)) / max(1.0, gap) * 0.5)


def why_infeasible(nov, avg, good, gap, avg3):
    """說明為什麼沒有可行組合：看各條件單獨能達到的極限。"""
    top1 = max([t for t in range(0, 100000, 5) if rate(nov, t) >= CAL['novice_1star']] or [0])
    ok2 = [t for t in range(0, 100000, 5) if rate(avg, t) >= CAL['avg_2star']]
    top2 = max(ok2) if ok2 else None
    reasons = []
    if top2 is None:
        reasons.append('一般玩家的分數太分散，沒有任何 2★ 能讓 90% 的一般玩家拿到')
    elif top2 - top1 < gap:
        reasons.append(f'新手能保證 95% 拿到的最高 1★ 是 {top1}，一般玩家能保證 90% 拿到的最高 2★ 是 {top2}，'
                       f'兩者只差 {top2 - top1}，小於要求的 {gap:.0f}；新手和一般玩家的分數重疊太多')
    lo, hi = CAL['good_3star']
    threes = [t for t in range(0, 100000, 5) if lo <= rate(good, t) <= hi and rate(avg, t) <= avg3]
    if not threes:
        reasons.append(f'沒有任何 3★ 能同時讓熟練玩家 {lo:.0%}～{hi:.0%} 拿到、一般玩家最多 {avg3:.0%} 拿到；熟練和一般玩家的分數重疊太多')
    elif top2 is not None and max(threes) - top2 < gap and not any(t - top1 >= 2 * gap for t in threes):
        reasons.append(f'可用的 3★ 最高 {max(threes)}，和 2★ 上限 {top2} 的距離不足 {gap:.0f}')
    if not reasons:
        reasons.append('各條件單獨都能滿足，但組合起來互相衝突（間距與達成率無法同時成立）')
    return '；'.join(reasons)


def calibrate(args):
    path, n, runs = args
    lv = json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
    avg3 = avg3_for(lv.get('id'))
    base = 5000 + n * 100
    nov = scores(lv, n, CAL['novice_eff'], runs, base)
    avg = scores(lv, n, CAL['avg_eff'], runs, base)
    good = scores(lv, n, CAL['good_eff'], runs, base)
    full_runs = scores(lv, n, 1.0, runs, base)
    full = max(5, r5(sum(full_runs) / len(full_runs)))
    gap = RULE['minGap'] * full
    top = max(full, max(good + avg + nov + full_runs)) + 10
    cands = list(range(0, int(top) + 5, 5))
    lo, hi = CAL['good_3star']
    ones = [t for t in cands if rate(nov, t) >= CAL['novice_1star']]
    # 1★ 下限：一般為完美玩家平均分的 10%（scoring.v1.json starRule.oneMin）；1-1 單人至少 20%。
    floor1 = (0.2 if str(lv.get('id')) == '1-1' and n == 1 else 0.1) * full
    ones_floor = [t for t in ones if t >= floor1]
    init = RULE.get('init', [0.3, 0.5, 0.72])
    best = None
    for a1 in (ones_floor or ones):
        for a2 in cands:
            if a2 < a1 + gap or rate(avg, a2) < CAL['avg_2star']:
                continue
            for a3 in cands:
                if a3 < a2 + gap or not (lo <= rate(good, a3) <= hi) or rate(avg, a3) > avg3:
                    continue
                # 在所有合格組合中，選最接近企劃初值 30%／50%／72% 的
                dist = abs(a1 - init[0] * full) + abs(a2 - init[1] * full) + abs(a3 - init[2] * full)
                key = (-dist, -abs(rate(good, a3) - 0.7), a1)
                if best is None or key > best[0]:
                    best = (key, a1, a2, a3)
    fallback = best is None
    if best:
        th = [best[1], best[2], best[3]]
    else:
        fb = None
        ones_fb = ones_floor or ones or [0]
        for a1 in ones_fb:
            for a2 in cands:
                if a2 <= a1:
                    continue
                for a3 in cands:
                    if a3 <= a2:
                        continue
                    t = (a1, a2, a3)
                    v = violations(nov, avg, good, full, gap, t, avg3)
                    key = (len(v), round(shortfall(nov, avg, good, gap, t, avg3), 4), -a1, a3)
                    if fb is None or key < fb[0]:
                        fb = (key, t)
        th = list(fb[1])
    viol = violations(nov, avg, good, full, gap, th, avg3)
    res = {
        'thresholds': th,
        'fullScore': full,
        'rates': {'novice1': round(rate(nov, th[0]), 2), 'avg2': round(rate(avg, th[1]), 2),
                  'avg3': round(rate(avg, th[2]), 2), 'good3': round(rate(good, th[2]), 2)},
        'meanScore': {'0.5': round(sum(nov) / runs, 1), '0.7': round(sum(avg) / runs, 1),
                      '0.9': round(sum(good) / runs, 1), '1.0': round(sum(full_runs) / runs, 1)},
        'ok': not fallback,
        'fallback': fallback,
        'violations': viol,
        'runs': runs,
    }
    if fallback:
        res['why'] = why_infeasible(nov, avg, good, gap, avg3)
    notes = []
    if th[0] < floor1:
        notes.append(f'1★ {th[0]} 低於完美玩家平均分 {full} 的 10%（{floor1:.0f}）')
    if th[0] < 0.15 * full:
        notes.append(f'1★ 只有完美玩家平均分的 {th[0] / full:.0%}')
    res['notes'] = notes
    res['floor1'] = round(floor1, 1)
    return str(lv.get('id')), n, res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='*')
    ap.add_argument('--quick', action='store_true')
    ap.add_argument('--no-write', action='store_true')
    ap.add_argument('--jobs', type=int, default=max(1, min(8, os.cpu_count() or 1)))
    ap.add_argument('--report', default=str(HERE / 'reports' / 'stars.md'))
    a = ap.parse_args(argv)
    runs = 6 if a.quick else int(RULE.get('runs', 60))
    files = [pathlib.Path(f) for f in a.files] or sorted(DRAFTS.glob('*.json'))
    tasks = [(str(f), n, runs) for f in files for n in (1, 2, 3, 4)]
    if a.jobs > 1:
        with Pool(a.jobs) as pool:
            results = pool.map(calibrate, tasks)
    else:
        results = [calibrate(t) for t in tasks]
    by = {}
    for lid, n, r in results:
        by.setdefault(lid, {})[str(n)] = r
    lines = ['# 星線校正', '', f'每組 {runs} 次' + ('（快速模式，只看趨勢）' if a.quick else '') + '；四種效率共用同一組種子。', '',
             '「完美玩家平均分」= 效率 1.0 的平均分數。分數可能超過它。', '',
             '| 關 | 人數 | 1★ | 2★ | 3★ | 完美玩家平均分 | 新手1★ | 一般2★ | 一般3★ | 熟練3★ | 平均分 0.5/0.7/0.9/1.0 | 結果 |',
             '|---|---|---|---|---|---|---|---|---|---|---|---|']
    bad = []
    for f in files:
        lv = json.loads(f.read_text(encoding='utf-8'))
        out = by[str(lv.get('id'))]
        for n in (1, 2, 3, 4):
            r = out[str(n)]
            th = r['thresholds']; rt = r['rates']; ms = r['meanScore']
            if r['ok']:
                status = '達標'
            else:
                status = '退而求其次（fallback）：' + '；'.join(r['violations']) + '。原因：' + r['why']
                bad.append((lv.get('id'), n, r))
            lines.append('| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {}/{}/{}/{} | {} |'.format(
                lv.get('id'), n, th[0], th[1], th[2], r['fullScore'], rt['novice1'], rt['avg2'], rt['avg3'], rt['good3'],
                ms['0.5'], ms['0.7'], ms['0.9'], ms['1.0'], status))
        if not a.no_write:
            stars = {}
            for k, v in out.items():
                e = {'thresholds': v['thresholds'], 'fullScore': v['fullScore']}
                if v['fallback']:
                    e['fallback'] = True
                    e['violated'] = v['violations']
                stars[k] = e
            lv['stars'] = stars
            f.write_text(json.dumps(lv, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    low = []
    for f in files:
        lv = json.loads(pathlib.Path(f).read_text(encoding='utf-8'))
        for n in (1, 2, 3, 4):
            r = by[str(lv.get('id'))][str(n)]
            if r.get('notes'):
                low.append(f'- {lv.get("id")} {n} 人：' + '；'.join(r['notes']))
    lines += ['', '偏低的 1★：' + ('無' if not low else str(len(low)))]
    lines += low
    lines += ['', f'未達標組合：{len(bad)}']
    for lid, n, r in bad:
        lines.append(f'- {lid} {n} 人：退而求其次門檻 {r["thresholds"]}；違反：' + '；'.join(r['violations']))
    text = '\n'.join(lines) + '\n'
    pathlib.Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.report).write_text(text, encoding='utf-8')
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
