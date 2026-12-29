#!/usr/bin/env python3
"""一鍵重跑：地圖檢查＋1～4 人模擬＋levels.py 對照。

  python3 tools/redesign/run_all.py                 # 有正式草稿就跑 docs/levels/drafts/redesign/*.json，否則跑 fixtures
  python3 tools/redesign/run_all.py --fixtures      # 強制跑 tools/redesign/fixtures/*.json
  python3 tools/redesign/run_all.py --seeds 12 檔案…

輸出固定格式，寫到 tools/redesign/reports/：
  check.txt / check.json、sim.md / sim.json、levels_py.txt、summary.md
地圖檢查有錯誤時以非 0 結束。
"""
import importlib.util, json, pathlib, sys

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
            else:
                lines.append('    好（levels.py 沒有報錯）')
        except Exception as ex:
            lines.append('    levels.py 執行中斷：' + type(ex).__name__ + ': ' + str(ex))
        lines.append('')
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
        sims.append(simulate.simulate_level(lv, seeds or simulate.merged_sim(lv)['seeds']))
    md = simulate.fmt([s for s in sims if 'skipped' not in s])
    for s in sims:
        if 'skipped' in s:
            md += '\n## ' + str(s['id']) + '：' + s['skipped'] + '\n'
    (REPORTS / 'sim.md').write_text(md, encoding='utf-8')
    (REPORTS / 'sim.json').write_text(json.dumps(sims, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    lp = run_levels_py(files)
    (REPORTS / 'levels_py.txt').write_text(lp, encoding='utf-8')
    summary = '來源：' + source + '\n\n' + text + '\n' + md + '\n' + lp
    (REPORTS / 'summary.md').write_text(summary, encoding='utf-8')
    print(summary)
    print('報告已寫入 ' + str(REPORTS.relative_to(ROOT)) + '/')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
