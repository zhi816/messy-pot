#!/usr/bin/env python3
"""一鍵重跑：地圖檢查＋1～4 人模擬＋levels.py 對照。

  python3 tools/redesign/run_all.py                 # 有正式草稿就跑 docs/levels/drafts/redesign/*.json，否則跑 fixtures
  python3 tools/redesign/run_all.py --fixtures      # 強制跑 tools/redesign/fixtures/*.json
  python3 tools/redesign/run_all.py --seeds 12 檔案…

輸出固定格式，寫到 tools/redesign/reports/：
  check.txt / check.json、sim.md / sim.json、levels_py.txt、summary.md、unsimulated.md、diagnosis.png、maps/*.png
地圖檢查有錯誤時以非 0 結束。
"""
import importlib.util, json, pathlib, sys
sys.dont_write_bytecode = True

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DRAFTS = ROOT / 'docs' / 'levels' / 'drafts' / 'redesign'
FIXTURES = HERE / 'fixtures'
REPORTS = HERE / 'reports'
sys.path.insert(0, str(HERE))
import check_maps  # noqa: E402
import simulate  # noqa: E402


def load_levels_py():
    path = ROOT / 'docs' / 'levels' / 'tools' / 'levels.py'
    spec = importlib.util.spec_from_file_location('levels_tool', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_levels_py(files):
    """levels.py 只讀 docs/levels/data，沒有路徑參數；這裡直接呼叫它的 check()，不改它、不寫進 data。"""
    mod = load_levels_py()
    lines = ['# levels.py check() 對照', '',
             'levels.py 的用法是 python3 -I docs/levels/tools/levels.py check，只讀 docs/levels/data/*.json，不能指定路徑。',
             '以下用 import 直接呼叫 levels.check(草稿)，所以草稿不必放進 data。', '']
    for f in files:
        lv = json.loads(pathlib.Path(f).read_text(encoding='utf-8'))
        lines.append('## ' + str(lv.get('id')) + '（' + pathlib.Path(f).name + '）')
        try:
            errs = mod.check(json.loads(json.dumps(lv)))
            if errs:
                lines += ['    ' + str(e) for e in errs]
                lines.append(f'    結果：levels.py 回報 {len(errs)} 項')
            else:
                lines.append('    好（levels.py 沒有報錯）')
                lines.append('    結果：levels.py 沒有報錯')
        except Exception as ex:
            lines.append('    levels.py 執行中斷：' + type(ex).__name__ + ': ' + str(ex))
            lines.append('    結果：levels.py 中斷，後面的檢查沒有跑到')
        lines.append('')
    lines += levels_summary(files)
    return '\n'.join(lines) + '\n'


def levels_summary(files):
    """把 levels.py 的原始輸出整理成摘要：不認識的符號、不認識的菜單／食材、其他舊檢查、是否中斷。"""
    import re
    mod = load_levels_py()
    out = ['', '## 摘要（原始輸出照貼在上面）', '']
    for f in files:
        lv = json.loads(pathlib.Path(f).read_text(encoding='utf-8'))
        lid = str(lv.get('id'))
        try:
            errs = [str(e) for e in (mod.check(json.loads(json.dumps(lv))) or [])]
            crashed = None
        except Exception as ex:
            crashed = type(ex).__name__ + ': ' + str(ex)
            errs = []
        syms, ids, other = [], [], []
        for e in errs:
            m = re.search(r'不認識的符號\s*(\S+)', e)
            if m:
                if m.group(1) not in syms:
                    syms.append(m.group(1))
                continue
            if ('菜單' in e or '食材' in e or '品項' in e) and ('不認識' in e or '未知' in e or '沒有' in e):
                m = re.search(r'[A-Za-z][\w-]*', e)
                if m and m.group(0) not in ids:
                    ids.append(m.group(0))
                continue
            other.append(e)
        cat = json.loads((ROOT / 'docs' / 'levels' / 'data' / 'catalog.json').read_text(encoding='utf-8'))
        known_menu = set(cat.get('recipes') or {})
        known_ing = set(cat.get('items') or {})
        menu_ids = []
        for cyc in [lv.get('orderCycle') or [], (lv.get('change') or {}).get('orderCycle') or []]:
            for o in cyc:
                for rid in (o if isinstance(o, list) else [o]):
                    if isinstance(rid, dict):
                        rid = rid.get('id')
                    if rid not in menu_ids:
                        menu_ids.append(rid)
        drink_ids = [v for v in (lv.get('drinks') or {}).values()]
        crate_ids = list((lv.get('crates') or {}).values())
        unknown_menu = list(dict.fromkeys(x for x in menu_ids + drink_ids if x not in known_menu))
        unknown_ing = [x for x in crate_ids if x not in known_ing]
        ids = []
        for x in unknown_menu:
            ids.append(x + '（菜單）')
        for x in unknown_ing:
            ids.append(x + '（食材）')
        if crashed:
            out.append(f'- {lid}：levels.py 中斷（{crashed}），中斷之後的檢查沒有跑到，所以這一關的清單不完整。')
            out.append('    對照 catalog.json：不認識的菜單／食材 id：' + ('、'.join(ids) if ids else '無'))
            m = re.search(r"KeyError: '([^']+)'", crashed)
            if m:
                out.append(f'    不認識的菜單／食材 id：{m.group(1)}')
            continue
        bits = ['不認識的符號：' + (' '.join(syms) if syms else '無'),
                '不認識的菜單／食材 id：' + ('、'.join(ids) if ids else '無'),
                '其他舊檢查：' + ('；'.join(other) if other else '無')]
        out.append(f'- {lid}：' + '｜'.join(bits))
    return out


def one_page(results, check_results, levels_text):
    out = ['# 第三版草稿模擬摘要', '',
           '主表與下列數字都用玩家效率 0.7（一般玩家），12 個種子平均，帶位關用「最小可坐桌」。', '',
           '## 地圖檢查', '']
    bad = [L.id for f, L in check_results if L.errors]
    out.append(f'- {len(check_results)} 份草稿，{len(check_results) - len(bad)} 份通過' + (f'；有錯：{"、".join(bad)}' if bad else '，沒有錯誤'))
    out += ['', '## 各關 4 人空閒與單人過關', '',
            '| 關 | 4 人各玩家空閒% | 4 人得分 | 4 人流失組 | 單人效率 0.7 得分 | 單人完美玩家得分 | 1★ | 單人 0.7 達 1★ | 完美單人達 1★ |',
            '|---|---|---|---|---|---|---|---|---|']
    for r in results:
        rows = [x for x in r['rows'] if x['strategy'] == 'smallest']
        four = next(x for x in rows if x['players'] == 4)
        one = next(x for x in rows if x['players'] == 1)
        th = ((one.get('stars') or {}).get('thresholds') or [None])[0]
        ps = one.get('perfectSolo') or {}
        yn = lambda sc: '—' if th is None or sc is None else ('是' if sc >= th else '否')
        out.append(f'| {r["id"]} | {" / ".join(str(v) for v in four["idlePct"])} | {four["score"]} | {four["groupsLost"]} | {one["score"]} | {ps.get("score", "—")} | {th if th is not None else "—"} | {yn(one["score"])} | {yn(ps.get("score"))} |')
    out += ['', '## 2-5 上課鐘每一波', '']
    for r in results:
        if not r.get('hasBell'):
            continue
        out += ['| 人數 | 波 | 來的學生 | 拿到 | 沒拿到離開 | 倒數開始時攤位份數 | 倒數期間補上攤位份數 |', '|---|---|---|---|---|---|---|']
        for x in r['rows']:
            if x['strategy'] != 'smallest':
                continue
            for i, w in enumerate(x['waves']):
                out.append(f'| {x["players"]} | {i + 1} | {w["arrived"]} | {w["served"]} | {w["left"]} | {w["stallAtStart"]} | {w["refillsDuringWave"]} |')
        waves = {}
        for x in r['rows']:
            if x['strategy'] == 'smallest':
                wv = x['caps'].get('stallWave')
                waves[x['players']] = wv
        cap = next((x['caps'].get('stallCap') for x in r['rows']), 6)
        out.append('')
        out.append(f'- 攤位上限 {cap} 份。各人數一波學生數：' + '、'.join(f'{n} 人 {w}' for n, w in waves.items()) + '。')
        out.append('- 一波人數超過攤位上限時，要在 40 秒倒數內補貨。倒數期間補上攤位的份數大於 0，代表補貨做得到；能不能補滿看「拿到」是否接近「來的學生」。')
    out += ['', '## 1-6 辦桌', '']
    for r in results:
        if r.get('hasFeast'):
            for fl in r.get('flags') or []:
                if fl.startswith('辦桌：'):
                    out += ['- ' + fl, '']
    for r in results:
        if r.get('hasFeast'):
            for x in r['rows']:
                if x['strategy'] == 'smallest':
                    out.append(f'- {x["players"]} 人：三道都上齊 {x["feastAllThreeRate"]:.0%}，辦桌客入座 {x["feastSeatedRate"]:.0%}，平均上齊 {x["feastDelivered"]} 道')
                    ca = x.get('feastCourseAvgSec') or {}
                    if ca:
                        out.append('  - 各道平均用時（秒，從該道開始算到上齊）：' + '、'.join(f'第 {k} 道 {v}' for k, v in ca.items()))
            for x in r.get('feastPerfect') or []:
                ca = x.get('feastCourseAvgSec') or {}
                extra = ('；各道平均 ' + '、'.join(f'第 {k} 道 {v} 秒' for k, v in ca.items())) if ca else ''
                out.append(f'- 效率 1.0，{x["players"]} 人：三道都上齊 {x["feastAllThreeRate"]:.0%}，辦桌客入座 {x["feastSeatedRate"]:.0%}，平均上齊 {x["feastDelivered"]} 道{extra}')
    out += ['', '## 帶位策略比較（效率 0.7）', '',
            '| 關 | 人數 | 最小可坐桌 得分 | 隨機坐 得分 | 最小可坐桌 流失 | 隨機坐 流失 | 最小可坐桌 剛好坐滿 | 隨機坐 剛好坐滿 |',
            '|---|---|---|---|---|---|---|---|']
    for r in results:
        for x in r['rows']:
            if x['strategy'] != 'random':
                continue
            y = next(z for z in r['rows'] if z['strategy'] == 'smallest' and z['players'] == x['players'])
            out.append(f'| {r["id"]} | {x["players"]} | {y["score"]} | {x["score"]} | {y["groupsLost"]} | {x["groupsLost"]} | {y["fitTips"]} | {x["fitTips"]} |')
    out += ['', '## 星線', '']
    stars = HERE / 'reports' / 'stars.md'
    if stars.exists():
        txt = stars.read_text(encoding='utf-8').splitlines()
        fb = [l for l in txt if l.startswith('- ') and '退而求其次' in l]
        cnt = next((l for l in txt if l.startswith('未達標組合')), '')
        out.append('- ' + cnt + '（詳見 reports/stars.md）')
        out += ['  ' + l for l in fb]
    out += ['', '## levels.py', '']
    for l in levels_text.splitlines():
        if l.startswith('- ') and '：' in l:
            out.append(l)
    out += ['', '## 4 人時間分配（%）', '', '走路、做事、等灶台、猶豫（不完美玩家）、沒事做。空閒% 只算沒事做。', '',
            '| 關 | 走路 | 做事 | 等灶台 | 猶豫 | 沒事做 |', '|---|---|---|---|---|---|']
    for r in results:
        four = next(x for x in r['rows'] if x['strategy'] == 'smallest' and x['players'] == 4)
        tp = four.get('timePct') or {}
        out.append(f"| {r['id']} | {tp.get('walk')} | {tp.get('work')} | {tp.get('waitStove')} | {tp.get('hesitate')} | {tp.get('idle')} |")
    out += ['', '## 1-5、1-6 各台冷藏櫃（效率 0.7）', '']
    for r in results:
        if r['id'] not in ('1-5', '1-6'):
            continue
        row = next((x for x in r['rows'] if x['strategy'] == 'smallest'), None)
        cells = (row.get('fridgeByCell') or {}) if row else {}
        floors = {}
        for cell, v in cells.items():
            floors.setdefault(v['floor'], []).append(f"({cell}) {v.get('item')}")
        if floors:
            desc = '；'.join(f"{fl}F {len(items)} 台：" + '、'.join(items) for fl, items in sorted(floors.items()))
            out.append(f"- {r['id']} 共 {len(cells)} 台冷藏櫃 R。{desc}。")
        else:
            out.append(f"- {r['id']} 沒有冷藏櫃 R。")
    out += ['',
            '| 關 | 人數 | 冷藏櫃位置 | 樓層 | 品項 | 取出份數 | 結束時剩餘 |', '|---|---|---|---|---|---|']
    for r in results:
        if r['id'] not in ('1-5', '1-6'):
            continue
        for x in r['rows']:
            if x['strategy'] != 'smallest':
                continue
            for cell, v in (x.get('fridgeByCell') or {}).items():
                out.append(f"| {r['id']} | {x['players']} | ({cell}) | {v['floor']}F | {v.get('item')} | {v['taken']} | {v.get('left')} |")
    out += ['', '## 2-5 流失：學生與店面客人分開', '', '| 人數 | 學生流失 | 店面客人流失 |', '|---|---|---|']
    for r in results:
        if r.get('hasBell'):
            for x in r['rows']:
                if x['strategy'] == 'smallest':
                    lk = x.get('lostByKind') or {}
                    out.append(f"| {x['players']} | {lk.get('student', 0)} | {lk.get('window', 0)} |")
    out += ['', '## 仍待處理', '']
    issues = []
    for r in results:
        if r.get('hasFeast'):
            fs = [x for x in r['rows'] if x['strategy'] == 'smallest']
            issues.append('1-6 辦桌（效率 0.7，本次模擬）：' + '、'.join(
                f'{x["players"]} 人入座 {x["feastSeatedRate"]:.0%}、三道都上齊 {x["feastAllThreeRate"]:.0%}、平均上齊 {x["feastDelivered"]} 道' for x in fs) + '。')
        if r.get('hasBell'):
            w1 = [x for x in r['rows'] if x['strategy'] == 'smallest' and x['players'] == 1]
            if w1 and w1[0]['waves'] and w1[0]['waves'][0]['stallAtStart'] < 1:
                issues.append('2-5 第一波倒數開始前，攤位上常常還沒有貨，學生要等倒數期間補貨。')
    issues.append('levels.py 仍不認識新符號與新菜單 id，接進遊戲前要改 levels.py；草稿本身沒有為此改設計。')
    out += ['- ' + i for i in issues]
    return '\n'.join(out) + '\n'


def host_compare(files, seeds=40, efficiency=0.7):
    import math
    strats = ('smallest', 'random', 'largest')
    lines = [
        '# 帶位策略比較（1-4～1-6）', '',
        f'每組 {seeds} 次配對模擬（seed 1000～{1000 + seeds - 1}），玩家效率 {efficiency}。',
        '三種策略在初始化時依相同 seed 與人數預先產生同一串客人（種類、人數、到達間隔、點菜抽籤），選桌用獨立亂數（`s.srng`）。',
        '',
        '實際遊戲事件仍會造成以下差異：',
        '- 滿座或候位已滿時，下一組延後進場；因此實際到達時間、進場組數，以及該組入座點餐時的菜單階段可能不同。',
        '- 6 人桌被占用或保留給辦桌時，一般 6 人組會改成 4 人組，並使用該組預先抽好的前 4 道菜。',
        '- 換菜單時，同一筆點菜抽籤對應到該組實際點餐時的菜單；若兩種策略的同序客人分別在換菜前後點餐，該道若為換掉的菜就會不同。',
        '- 1-6 辦桌進行中（已入座、尚未離開），一般客人的預生成到達間隔仍乘以 1.4；辦桌結束時間會隨帶位策略而不同。',
        '',
        '剛好坐滿小費 +30%，一般客人吃飯 25 秒（1-6 辦桌每道 6 秒）。', '',
        '## 總表（平均分 ± 標準誤 SE）', '',
        '| 關 | 人數 | 最小可坐桌 | 隨機坐 | 最大空桌 | 最大 vs 最小（差值 ± SE） | 最大 vs 最小差距% |',
        '|---|---|---|---|---|---|---|',
    ]
    gaps = []
    for f in files:
        lv = json.loads(pathlib.Path(f).read_text(encoding='utf-8'))
        if (lv.get('seating') or {}).get('mode') != 'player':
            continue
        lid = str(lv.get('id'))
        for n in (1, 2, 3, 4):
            sc = {st: [simulate.Sim(lv, n, 1000 + i, st, efficiency).run()['score'] for i in range(seeds)] for st in strats}
            def ms(xs):
                m = sum(xs) / len(xs)
                var = sum((x - m) ** 2 for x in xs) / max(1, len(xs) - 1)
                return m, math.sqrt(var / len(xs))
            m_s, se_s = ms(sc['smallest'])
            m_r, se_r = ms(sc['random'])
            m_l, se_l = ms(sc['largest'])
            diffs = [l - s for l, s in zip(sc['largest'], sc['smallest'])]
            m_d, se_d = ms(diffs)
            pct = (m_d / m_s * 100.0) if m_s > 0 else 0.0
            lines.append(
                f'| {lid} | {n} | {m_s:.1f} ± {se_s:.1f} | {m_r:.1f} ± {se_r:.1f} | {m_l:.1f} ± {se_l:.1f} | {m_d:+.1f} ± {se_d:.1f} | {pct:+.2f}% |'
            )
            if n >= 2:
                gaps.append((lid, n, pct, m_s, m_l))
    lines += ['', '## 2～4 人差距摘要（目標：最大桌比最小可坐桌少 5% 以上）', '']
    hit = sum(1 for _, _, pct, _, _ in gaps if pct <= -5.0)
    lines.append(f'- 9 組中有 {hit} 組達到「最大空桌比最小可坐桌少 5% 以上」。')
    for lid, n, pct, m_s, m_l in gaps:
        mark = '達標' if pct <= -5.0 else '未達 -5%'
        lines.append(f'- {lid} {n} 人：{pct:+.2f}%（最小 {m_s:.1f} → 最大 {m_l:.1f}，{mark}）')
    return '\n'.join(lines) + '\n'


def main(argv):
    seeds = None
    use_fixtures = False
    files = []
    it = iter(argv)
    for a in it:
        if a == '--seeds': seeds = int(next(it))
        elif a == '--fixtures': use_fixtures = True
        else: files.append(pathlib.Path(a))
    source = '指定檔案'
    if not files:
        drafts = sorted(DRAFTS.glob('*.json'))
        if drafts and not use_fixtures:
            files = drafts; source = 'docs/levels/drafts/redesign'
        else:
            files = sorted(FIXTURES.glob('*.json')); source = 'tools/redesign/fixtures（範例，非正式 12 關）'
    REPORTS.mkdir(exist_ok=True)
    results = check_maps.run(files)
    text, bad = check_maps.format_report(results)
    (REPORTS / 'check.txt').write_text(text, encoding='utf-8')
    (REPORTS / 'check.json').write_text(json.dumps(check_maps.to_json(results), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    sims = []
    for f in files:
        lv = json.loads(pathlib.Path(f).read_text(encoding='utf-8'))
        if lv.get('partial'):
            sims.append({'id': lv.get('id'), 'example': bool(lv.get('example')), 'skipped': '局部草圖，沒有廚房與菜單，未模擬'})
            continue
        hosting = (lv.get('seating') or {}).get('mode') == 'player'
        sims.append(simulate.simulate_level(lv, seeds or 12, strategies=('smallest', 'random') if hosting else ('smallest',)))
    md = simulate.fmt([s for s in sims if 'skipped' not in s])
    for s in sims:
        if 'skipped' in s:
            md += '\n## ' + str(s['id']) + '：' + s['skipped'] + '\n'
    (REPORTS / 'sim.md').write_text(md, encoding='utf-8')
    (REPORTS / 'sim.json').write_text(json.dumps(sims, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    lp = run_levels_py(files)
    (REPORTS / 'levels_py.txt').write_text(lp, encoding='utf-8')
    (REPORTS / 'full.md').write_text('來源：' + source + '\n\n' + text + '\n' + md + '\n' + lp, encoding='utf-8')
    import render_maps
    import diagnosis_chart
    map_files = [str(f) for f in files if not json.loads(pathlib.Path(f).read_text(encoding='utf-8')).get('partial')]
    if map_files:
        render_maps.main(map_files)
    diagnosis_chart.draw([s for s in sims if 'skipped' not in s], REPORTS / 'diagnosis.png')
    host_md = host_compare(files, seeds=40, efficiency=0.7)
    (REPORTS / 'host-compare.md').write_text(host_md, encoding='utf-8')
    summary = one_page([s for s in sims if 'skipped' not in s], results, lp)
    import unsimulated
    unsimulated.write(REPORTS / 'unsimulated.md')
    summary = summary.rstrip() + '\n\n' + unsimulated.text()
    (REPORTS / 'summary.md').write_text(summary, encoding='utf-8')
    print(summary)
    print('報告已寫入 ' + str(REPORTS.relative_to(ROOT)) + '/')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
