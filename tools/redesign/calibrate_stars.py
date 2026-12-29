#!/usr/bin/env python3
"""依企劃 starRule 校正 1★/2★/3★，回寫草稿的 stars 欄位。

  python3 tools/redesign/calibrate_stars.py                 # 全部草稿，每組 20 次
  python3 tools/redesign/calibrate_stars.py --quick          # 每組 6 次，只看趨勢
  python3 tools/redesign/calibrate_stars.py --no-write       # 不回寫

規則（planner-v3-params.json starRule）：
  新手效率 0.5：至少 95% 拿到 1★
  一般效率 0.7：至少 90% 拿到 2★，最多 25% 拿到 3★
  熟練效率 0.9：60%～80% 拿到 3★
  相鄰星線至少差滿分的 18%
滿分 = 效率 1.0 的 20 次平均分數（四捨五入到 5 的倍數）。
帶位關用「最小可坐桌」策略。結果固定（種子固定）。
"""
import argparse, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DRAFTS = ROOT / 'docs' / 'levels' / 'drafts' / 'redesign'
sys.path.insert(0, str(HERE))
import simulate as S  # noqa: E402

PARAMS = json.loads((HERE / 'inputs' / 'planner-v3-params.json').read_text(encoding='utf-8'))
RULE = PARAMS['starRule']
CAL = RULE['calibrate']


def scores(lv, n, eff, runs, seed0):
    return sorted(S.Sim(lv, n, seed0 + i, 'smallest', eff).run()['score'] for i in range(runs))


def rate(xs, th):
    return sum(1 for x in xs if x >= th) / len(xs)


def r5(x):
    return int(round(x / 5.0) * 5)


def calibrate(lv, n, runs):
    base = 5000 + n * 100
    nov = scores(lv, n, CAL['novice_eff'], runs, base)
    avg = scores(lv, n, CAL['avg_eff'], runs, base + 1000)
    good = scores(lv, n, CAL['good_eff'], runs, base + 2000)
    full_runs = scores(lv, n, 1.0, runs, base + 3000)
    full = max(5, r5(sum(full_runs) / len(full_runs)))
    gap = RULE['minGap'] * full
    cands = list(range(0, full + 5, 5))

    # 在所有符合條件的組合中挑：1★ 盡量高（仍讓新手 ≥95%），再讓 3★ 的熟練達成率接近 70%。
    ones = [t for t in cands if rate(nov, t) >= CAL['novice_1star']]
    lo, hi = CAL['good_3star']
    best = None
    for a1 in ones:
        for a2 in cands:
            if a2 < a1 + gap or rate(avg, a2) < CAL['avg_2star']:
                continue
            for a3 in cands:
                if a3 < a2 + gap or not (lo <= rate(good, a3) <= hi) or rate(avg, a3) > CAL['avg_3star_max']:
                    continue
                key = (a1, -abs(rate(good, a3) - 0.7), -a3, -a2)
                if best is None or key > best[0]:
                    best = (key, a1, a2, a3)
    if best:
        s1, s2, s3 = best[1], best[2], best[3]
    else:
        s1 = max(ones) if ones else 0
        s2 = s3 = None
    th = [s1, s2, s3]
    ok = s2 is not None and s3 is not None
    res = {
        'thresholds': th,
        'fullScore': full,
        'rates': {
            'novice1': round(rate(nov, s1), 2),
            'avg2': round(rate(avg, s2), 2) if s2 is not None else None,
            'avg3': round(rate(avg, s3), 2) if s3 is not None else None,
            'good3': round(rate(good, s3), 2) if s3 is not None else None,
        },
        'meanScore': {'0.5': round(sum(nov) / runs, 1), '0.7': round(sum(avg) / runs, 1), '0.9': round(sum(good) / runs, 1), '1.0': round(sum(full_runs) / runs, 1)},
        'ok': ok,
        'runs': runs,
    }
    if not ok:
        why = []
        if s2 is None:
            why.append('找不到同時滿足「一般玩家 ≥90% 拿 2★」與「和 1★ 差 ≥18% 滿分」的 2★')
        else:
            why.append('找不到同時滿足熟練 60～80% 拿 3★、一般 ≤25% 拿 3★、和 2★ 差 ≥18% 滿分的 3★')
        res['why'] = '；'.join(why)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='*')
    ap.add_argument('--quick', action='store_true')
    ap.add_argument('--no-write', action='store_true')
    ap.add_argument('--report', default=str(HERE / 'reports' / 'stars.md'))
    a = ap.parse_args(argv)
    runs = 6 if a.quick else int(RULE.get('runs', 20))
    files = [pathlib.Path(f) for f in a.files] or sorted(DRAFTS.glob('*.json'))
    lines = ['# 星線校正', '', f'每組 {runs} 次' + ('（快速模式，只看趨勢）' if a.quick else ''), '',
             '| 關 | 人數 | 1★ | 2★ | 3★ | 滿分 | 新手1★ | 一般2★ | 一般3★ | 熟練3★ | 平均分 0.5/0.7/0.9/1.0 | 結果 |',
             '|---|---|---|---|---|---|---|---|---|---|---|---|']
    bad = 0
    for f in files:
        lv = json.loads(f.read_text(encoding='utf-8'))
        out = {}
        for n in (1, 2, 3, 4):
            r = calibrate(lv, n, runs)
            out[str(n)] = r
            if not r['ok']:
                bad += 1
            th = r['thresholds']
            rt = r['rates']
            ms = r['meanScore']
            lines.append('| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {}/{}/{}/{} | {} |'.format(
                lv.get('id'), n, th[0], th[1] if th[1] is not None else '—', th[2] if th[2] is not None else '—', r['fullScore'],
                rt['novice1'], rt['avg2'], rt['avg3'], rt['good3'], ms['0.5'], ms['0.7'], ms['0.9'], ms['1.0'],
                '達標' if r['ok'] else '未達標：' + r['why']))
        if not a.no_write:
            lv['stars'] = {k: {'thresholds': v['thresholds'], 'fullScore': v['fullScore']} for k, v in out.items()}
            f.write_text(json.dumps(lv, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    lines += ['', f'未達標組合：{bad}']
    text = '\n'.join(lines) + '\n'
    pathlib.Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.report).write_text(text, encoding='utf-8')
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
