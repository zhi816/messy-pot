#!/usr/bin/env python3
"""把 maps-v3 格子圖和企劃參數合成 12 關草稿 docs/levels/drafts/redesign/<id>.json。

  python3 tools/redesign/build_drafts.py                 # 用 tools/redesign/inputs/ 裡的快照
  python3 tools/redesign/build_drafts.py --maps 檔案 --params 檔案 --out 資料夾

只讀 repo 內的 tools/redesign/inputs/。格式依 part3-architecture.md §5。
"""
import argparse, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
INPUTS = HERE / 'inputs'
OUT = ROOT / 'docs' / 'levels' / 'drafts' / 'redesign'
IDS = [f'{a}-{b}' for a in (1, 2) for b in range(1, 7)]
SOLO_RELIEF = {'1-4', '1-5', '1-6', '2-4', '2-5', '2-6'}


def order_cycle(items):
    return [[i] for i in items]


def build(lid, layout, params):
    p = params['levels'].get(lid, {})
    d = {}
    for k in ('id', 'venue', 'index', 'name', 'size', 'grid', 'crates', 'spawns', 'screens', 'doors', 'zones',
              'features', 'teaches', 'floors', 'sharedSeam', 'screenNames', 'dispensers', 'shape'):
        if k in layout:
            d[k] = layout[k]
    d['id'] = lid
    if 'dispensers' in d:
        d['drinks'] = {k: (v[0] if isinstance(v, list) and v else v) for k, v in d.pop('dispensers').items()}
    menu_items = list(p.get('menu') or (layout.get('menu') or {}).get('items', []))
    d['orderCycle'] = order_cycle(menu_items)
    d['menu'] = {'max': 6}
    if p.get('change'):
        ch = p['change']
        after = [ch['in'] if x == ch['out'] else x for x in menu_items]
        d['change'] = {'atSec': ch['atSec'], 'orderCycle': order_cycle(after)}
    if layout.get('tables'):
        d['tables'] = layout['tables']
    mode = {'table-host': 'player', 'table-self': 'auto'}.get(p.get('service'))
    seating = dict(layout.get('seating') or {})
    if mode is None:
        mode = seating.get('mode') or ('auto' if lid.startswith('1-') else 'self')
    seating['mode'] = mode
    seating['merge'] = False
    if p.get('party'):
        seating['groups'] = p['party']
    if 'queueMax' in p:
        seating['queueMax'] = p['queueMax']
    if 'fitTipBonus' in p:
        seating['fitTipBonus'] = p['fitTipBonus']
    if 'queuePatience' in p:
        seating['queuePatience'] = p['queuePatience']
    if mode == 'player':
        seating['dirtyLocks'] = True
        if 'host' not in seating:
            seating['host'] = [[x, y] for y, row in enumerate(layout['grid']) for x, c in enumerate(row) if c == 'H']
        ntables = len(layout.get('tables') or [])
        seating['maxGroups'] = ntables + int(seating.get('queueMax', 0))
    d['seating'] = seating
    if p.get('mix'):
        d['flow'] = p['mix']
    feast = p.get('feast')
    if feast and lid == '1-6':
        f = dict(feast)
        tables = layout.get('tables') or []
        idx = next((i for i, t in enumerate(tables) if t.get('seats') == 6), None)
        f['table'] = idx
        d['feast'] = f
    if lid == '2-3':
        cells = (layout.get('curb') or {}).get('cells') or [[x, y] for y, row in enumerate(layout['grid']) for x, c in enumerate(row) if c == 'k']
        d['curb'] = {'cells': cells, 'patienceSec': p.get('curbPatience', 45), 'items': p.get('curbItems', [1, 2])}
    if lid == '2-5' and p.get('bell'):
        b = p['bell']
        lb = layout.get('bell') or {}
        grid = layout['grid']
        prep = lb.get('prep') or [[x, y] for y, row in enumerate(grid) for x, c in enumerate(row) if c in 'NZ']
        stall = lb.get('stall') or [[x, y] for y, row in enumerate(grid) for x, c in enumerate(row) if c == 'J']
        d['bell'] = {'prep': prep, 'stall': stall, 'atSec': b['atSec'], 'countdownSec': b.get('countdownSec', 40),
                     'stallItems': b.get('stallItems', []), 'wave': b['wave'], 'stallCap': b.get('stallCap', 6),
                     'carryMax': b.get('carryMax', 3)}
    if p.get('rush'):
        r = p['rush']
        d['rush'] = [{'fromSec': r['fromSec'], 'toSec': r['toSec'], 'gapFactor': r.get('windowIntervalMul', 1.0),
                      'flow': 'window', 'items': r.get('items', 1)}]
    if lid in SOLO_RELIEF:
        d['soloRelief'] = True
    d['sim'] = {'levelSec': p.get('levelSec', 180), 'arrivalIntervalSec': {str(i + 1): v for i, v in enumerate(p.get('interval', []))},
                'patienceSec': p.get('patience', 80)}
    d['service'] = layout.get('service', 'counter')
    return d


def dump(d):
    return json.dumps(d, ensure_ascii=False, indent=2) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--maps', default=str(INPUTS / 'maps-v3.json'))
    ap.add_argument('--params', default=str(INPUTS / 'planner-v3-params.json'))
    ap.add_argument('--out', default=str(OUT))
    a = ap.parse_args(argv)
    maps = json.loads(pathlib.Path(a.maps).read_text(encoding='utf-8'))
    params = json.loads(pathlib.Path(a.params).read_text(encoding='utf-8'))
    levels = maps.get('levels', maps)
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    built = []
    for lid in IDS:
        if lid not in levels:
            continue
        d = build(lid, levels[lid], params)
        (out / f'{lid}.json').write_text(dump(d), encoding='utf-8')
        built.append(lid)
    missing = [i for i in IDS if i not in built]
    print('已產生草稿：' + ('、'.join(built) or '無'))
    if missing:
        print('尚未有格子圖：' + '、'.join(missing))
    return 0


if __name__ == '__main__':
    sys.exit(main())
