#!/usr/bin/env python3
"""換地圖工具（只用 Python 標準函式庫）。

讀取一張新地圖 JSON（格式與 drafts/classic.json 的單關相同，或整包 JSON 搭配 --id），
保留原關卡的訂單、耐心、編號與難度設定，只替換地圖與版面欄位；接著跑 levels.py 檢查、
用真規則 playHuman（4 執行緒）與 stars.py 同公式重算 1–4 人星線並印出達標檢查表。

用法：
  python3 -I docs/levels/tools/swap_map.py <新地圖.json> [--id <關卡編號>] [--runs 100] [--dry-run] [--no-sim]
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import math
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE.parent / 'data'
ROOT = HERE.parent.parent.parent

# 只替換地圖與版面欄位；訂單、耐心、編號與難度設定（loadAdjust、rush 等）一律保留原關卡
OPTIONAL_LAYOUT_KEYS = ('tables', 'screens', 'doors', 'zones', 'lane', 'stand', 'buffet', 'dispensers')
CHANGE_LAYOUT_KEYS = ('opens', 'buffet')
WHO = ('novice', 'casual', 'skilled')

RUNNER_SCRIPT = r"""
import { readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { isMainThread, parentPort, Worker, workerData } from 'node:worker_threads';

const [rawPath, outPath, runsStr, root] = process.argv.slice(2);
const runs = Number(runsStr);

if (isMainThread) {
  const jobs = [];
  for (const cooks of [1, 2, 3, 4]) {
    for (const profile of ['novice', 'casual', 'skilled']) {
      jobs.push([cooks, profile]);
    }
  }
  const scores = {};
  let live = Math.min(4, jobs.length);
  for (let i = 0; i < live; i++) {
    const worker = new Worker(new URL(import.meta.url), {
      workerData: { rawPath, runs, root },
      execArgv: ['--experimental-transform-types', '--no-warnings'],
    });
    worker.on('error', (error) => {
      console.error(error);
      process.exit(1);
    });
    worker.on('message', (done) => {
      if (done) scores[done[0]] = done[1];
      const job = jobs.shift();
      if (job) return worker.postMessage(job);
      worker.terminate();
      if (--live === 0) writeFileSync(outPath, JSON.stringify(scores));
    });
  }
} else {
  const dataMod = await import(pathToFileURL(`${workerData.root}/src/shared/levels/data.ts`).href);
  const humanMod = await import(pathToFileURL(`${workerData.root}/tests/helpers/human.ts`).href);
  const raw = JSON.parse(readFileSync(workerData.rawPath, 'utf-8'));
  const level = dataMod.toLevel(raw);
  parentPort.on('message', ([cooks, profile]) => {
    const list = Array.from(
      { length: workerData.runs },
      (_, i) => humanMod.playHuman(level, cooks, { profile, seed: 1000 + i * 17 }).summary.score,
    );
    parentPort.postMessage([`${level.id}|${cooks}|${profile}`, list]);
  });
  parentPort.postMessage(null);
}
"""


def load_levels_module():
    spec = importlib.util.spec_from_file_location('levels_mod', HERE / 'levels.py')
    if spec is None or spec.loader is None:
        raise RuntimeError('無法載入 docs/levels/tools/levels.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def r5(x: float) -> int:
    return 5 * math.floor(x / 5 + 0.5)


def down5(x: float) -> int:
    return 5 * math.floor(x / 5)


def reach(xs: list[int], s: int) -> float:
    return sum(x >= s for x in xs) / len(xs)


def at(xs: list[int], share: float) -> int:
    return sorted(xs, reverse=True)[max(0, math.ceil(share * len(xs)) - 1)]


def star_lines(index: int, full: int, novice: list[int], casual: list[int], skilled: list[int]) -> list[int]:
    """與 docs/levels/drafts/stars.py 完全相同的公式。"""
    s3 = r5(min(at(casual, 0.2), at(skilled, 0.7)))
    while reach(casual, s3) > 0.4 and reach(skilled, s3 + 5) >= 0.6:
        s3 += 5
    s2 = max(r5(s3 * 0.4), min(r5(s3 * 0.65), down5(at(novice, 0.55 if index < 5 else 0.4))))
    s1 = max(r5(full * 0.05) or 5, min(down5(s3 / 3), down5(at(novice, 0.95))))
    return [s1, s2, s3]


def read_new_map(path: pathlib.Path, want_id: str | None) -> tuple[str, dict]:
    doc = json.loads(path.read_text(encoding='utf-8'))
    if isinstance(doc, dict) and 'levels' in doc:
        pool = doc['levels']
        if not want_id:
            raise ValueError('整包 JSON（含 "levels"）必須加上 --id 指定關卡編號')
        for item in pool:
            if item.get('id') == want_id:
                return want_id, item
        raise ValueError(f'在 {path} 的 levels 中找不到關卡 {want_id}')
    if not isinstance(doc, dict):
        raise ValueError(f'{path} 內容不是 JSON 物件')
    lid = want_id or doc.get('id')
    if not lid:
        raise ValueError('找不到關卡編號：請在 JSON 補上 "id" 或加上 --id')
    return str(lid), doc


def merge_map(base: dict, patch: dict) -> dict:
    """只替換地圖與版面欄位，保留原關卡的訂單、耐心、編號與難度設定。"""
    merged = copy.deepcopy(base)
    if 'grid' not in patch:
        raise ValueError('新地圖 JSON 缺少 "grid"')
    grid = patch['grid']
    if not isinstance(grid, list) or not grid or not all(isinstance(r, str) for r in grid):
        raise ValueError('新地圖 "grid" 格式不正確')
    merged['grid'] = copy.deepcopy(grid)
    merged['size'] = [len(grid[0]), len(grid)]

    for key in ('spawns', 'crates'):
        if key in patch:
            merged[key] = copy.deepcopy(patch[key])

    for key in OPTIONAL_LAYOUT_KEYS:
        if key in patch:
            merged[key] = copy.deepcopy(patch[key])
        else:
            merged.pop(key, None)

    # 若原關卡有 change，只更新 change 裡的版面子欄（opens、buffet），保留訂單與時間
    if 'change' in merged and isinstance(patch.get('change'), dict):
        p_ch = patch['change']
        for sub in CHANGE_LAYOUT_KEYS:
            if sub in p_ch:
                merged['change'][sub] = copy.deepcopy(p_ch[sub])

    # 清掉 levels.py check 可能會寫入的暫存鍵
    for k in list(merged):
        if k.startswith('_'):
            merged.pop(k)
    return merged


def run_star_sim(raw_level: dict, runs: int) -> dict[str, list[int]]:
    with tempfile.TemporaryDirectory(prefix='swap_map_') as tmpdir:
        tmp = pathlib.Path(tmpdir)
        raw_path = tmp / 'level.json'
        out_path = tmp / 'runs.json'
        script_path = tmp / 'runner.mjs'
        raw_path.write_text(json.dumps(raw_level, ensure_ascii=False), encoding='utf-8')
        script_path.write_text(RUNNER_SCRIPT, encoding='utf-8')
        subprocess.check_call(
            ['node', '--experimental-transform-types', '--no-warnings', str(script_path), str(raw_path), str(out_path), str(runs), str(ROOT)],
        )
        return json.loads(out_path.read_text(encoding='utf-8'))


def flag_targets(q: list[float]) -> str:
    issues: list[str] = []
    if q[0] < 0.94:
        issues.append('新手1★<94%')
    if not (0.10 <= q[2] <= 0.40):
        issues.append('一般3★不在10-40%')
    if q[3] < 0.60:
        issues.append('熟練3★<60%')
    return '、'.join(issues) if issues else '達標'


def main() -> int:
    parser = argparse.ArgumentParser(description='換地圖工具：自動檢查、重算星線並印出達標報告')
    parser.add_argument('map_json', type=pathlib.Path, help='新地圖 JSON 檔（單關或整包）')
    parser.add_argument('--id', dest='level_id', default=None, help='目標關卡編號（例如 4-1）')
    parser.add_argument('--runs', type=int, default=100, help='每組程度試算場數（預設 100）')
    parser.add_argument('--dry-run', action='store_true', help='只檢查與印出結果，不寫入關卡檔')
    parser.add_argument('--no-sim', action='store_true', help='只跑 check 與工作量重算，不跑 Node 真規則模擬')
    args = parser.parse_args()

    try:
        lid, patch = read_new_map(args.map_json, args.level_id)
    except ValueError as err:
        print(f'錯誤：{err}', file=sys.stderr)
        return 1

    target_path = DATA / f'{lid}.json'
    if not target_path.exists():
        print(f'錯誤：找不到現有關卡檔 {target_path}', file=sys.stderr)
        return 1

    base = json.loads(target_path.read_text(encoding='utf-8'))
    try:
        merged = merge_map(base, patch)
    except ValueError as err:
        print(f'錯誤：{err}', file=sys.stderr)
        return 1

    lv_mod = load_levels_module()
    errors = lv_mod.check(merged)
    if errors:
        print(f'錯 {lid} {base.get("name", "")}：新地圖未通過檢查（共 {len(errors)} 項，未寫入檔案）')
        for msg in errors:
            print(f'    - {msg}')
        return 1

    # 先重算工作量與 fullScore（不改 loadAdjust 或難度規則）
    old_gen = base.get('generated', {})
    merged['generated'] = lv_mod.generated(lv_mod.Map(merged))
    merged.pop('_handoff', None)

    print(f'好 {lid} {merged["name"]} {merged["size"][0]}×{merged["size"][1]}：檢查通過')

    if args.no_sim:
        print('（已指定 --no-sim，略過星線模擬）')
    else:
        print(f'正在用真規則試算 {lid}（1–4 人 × 3 種程度 × {args.runs} 場）...')
        runs = run_star_sim(merged, args.runs)
        new_tune: dict[str, list[float]] = {}
        print('')
        print('| 人 | 滿分 | 舊星線 | 新星線 | 新手 1★ | 新手 2★ | 一般 3★ | 熟練 3★ | 目標檢查 |')
        print('|---|---|---|---|---|---|---|---|---|')
        for n in ('1', '2', '3', '4'):
            full = merged['generated']['players'][n]['fullScore']
            old_stars = old_gen.get('players', {}).get(n, {}).get('stars', [])
            xs = [runs[f'{lid}|{n}|{w}'] for w in WHO]
            s = star_lines(merged['index'], full, *xs)
            q = [reach(xs[0], s[0]), reach(xs[0], s[1]), reach(xs[1], s[2]), reach(xs[2], s[2])]
            new_tune[n] = [round(v / full, 3) for v in s]
            old_txt = '／'.join(map(str, old_stars)) if old_stars else '-'
            new_txt = '／'.join(map(str, s))
            print(
                f'| {n} | {full} | {old_txt} | {new_txt} '
                f'| {q[0]*100:.0f}% | {q[1]*100:.0f}% | {q[2]*100:.0f}% | {q[3]*100:.0f}% '
                f'| {flag_targets(q)} |'
            )
        merged['starTune'] = new_tune
        merged['generated'] = lv_mod.generated(lv_mod.Map(merged))
        print('')
        print(f'新 starTune：{json.dumps(new_tune, ensure_ascii=False)}')

    for k in list(merged):
        if k.startswith('_'):
            merged.pop(k)

    if args.dry_run:
        print(f'（--dry-run：未寫入 {target_path.relative_to(ROOT)}）')
        return 0

    post_errors = lv_mod.check(merged)
    if post_errors:
        print('錯誤：寫入前二次檢查未通過，已中止寫檔：', file=sys.stderr)
        for msg in post_errors:
            print(f'    - {msg}', file=sys.stderr)
        return 1
    for k in list(merged):
        if k.startswith('_'):
            merged.pop(k)
    target_path.write_text(lv_mod.dump(merged), encoding='utf-8')
    print(f'已寫入 {target_path.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
