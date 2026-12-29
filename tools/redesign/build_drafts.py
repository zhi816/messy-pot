#!/usr/bin/env python3
"""把 maps-v3 格子圖和企劃參數合成 12 關草稿 docs/levels/drafts/redesign/<id>.json。

  python3 tools/redesign/build_drafts.py                 # 用 tools/redesign/inputs/ 裡的快照
  python3 tools/redesign/build_drafts.py --maps 檔案 --params 檔案 --out 資料夾
  python3 tools/redesign/build_drafts.py --from-maps      # 版面欄位也從 maps-v3 重新匯入

預設：草稿已存在時，保留草稿裡的版面欄位（美術可能直接改草稿），只更新企劃參數欄位。
保留的版面欄位：grid、size、screens、tables、doors、spawns、zones、window、curb.cells、
bell.prep／bell.stall、seating.host、feast.table、name、shape、screenNames、floors、crates。
sharedSeam 一律依最終 grid 與 screens 重算。

只讀 repo 內的 tools/redesign/inputs/。格式依 part3-architecture.md §5。
"""
import argparse, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
INPUTS = HERE / 'inputs'
OUT = ROOT / 'docs' / 'levels' / 'drafts' / 'redesign'
IDS = [f'{a}-{b}' for a in (1, 2) for b in range(1, 7)]
SOLO_RELIEF = {'1-4', '1-5', '1-6', '2-4', '2-5', '2-6'}
LAYOUT_KEYS = ('grid', 'size', 'screens', 'tables', 'doors', 'spawns', 'zones', 'window', 'name', 'shape',
               'screenNames', 'floors', 'crates')


def seam_from_grid(d):
    scr = d.get('screens') or []
    if len(scr) < 2 or any(len(x) != 4 for x in scr):
        return None
    a, b = scr[0], scr[1]
    g = d['grid']
    both = [(x, y) for y in range(len(g)) for x in range(len(g[y]))
            if all(s[0] <= x < s[0] + s[2] and s[1] <= y < s[1] + s[3] for s in (a, b))]
    if not both:
        return {'shared': None, 'cells': []}
    xs = sorted({p[0] for p in both}); ys = sorted({p[1] for p in both})
    axis = f'欄 x={xs[0]}' if len(xs) == 1 else (f'列 y={ys[0]}' if len(ys) == 1 else '重疊區')
    names = {'=': '出餐檯／傳遞檯', 'X': '樓梯', '.': '走道／門口', ',': '外場走道／門口', '#': '牆', 'V': '送菜梯', '_': '店外'}
    cells = [{'at': [x, y], 'symbol': g[y][x], 'role': names.get(g[y][x], '站點 ' + g[y][x])} for x, y in sorted(both, key=lambda p: (p[1], p[0]))]
    return {'shared': axis, 'cells': cells}


def keep_layout(d, old):
    """把既有草稿的版面欄位蓋回新產生的草稿。回傳有差異的欄位。"""
    changed = []
    for k in LAYOUT_KEYS:
        if k in old:
            if d.get(k) != old[k]:
                changed.append(k)
            d[k] = old[k]
        elif k in d and k in ('window', 'zones', 'doors'):
            pass
    if 'curb' in old and 'cells' in old['curb'] and 'curb' in d:
        if d['curb'].get('cells') != old['curb']['cells']:
            changed.append('curb.cells')
        d['curb']['cells'] = old['curb']['cells']
    if 'bell' in old and 'bell' in d:
        for k in ('prep', 'stall'):
            if k in old['bell']:
                if d['bell'].get(k) != old['bell'][k]:
                    changed.append('bell.' + k)
                d['bell'][k] = old['bell'][k]
    if 'seating' in old and 'host' in old['seating']:
        if d['seating'].get('host') != old['seating']['host']:
            changed.append('seating.host')
        d['seating']['host'] = old['seating']['host']
    if isinstance(old.get('feast'), dict) and 'table' in old['feast'] and isinstance(d.get('feast'), dict):
        if d['feast'].get('table') != old['feast']['table']:
            changed.append('feast.table')
        d['feast']['table'] = old['feast']['table']
    if d.get('seating', {}).get('mode') == 'player' and 'tables' in d:
        d['seating']['maxGroups'] = len(d['tables']) + int(d['seating'].get('queueMax', 0))
    return changed


def order_cycle(items):
    return [[i] for i in items]


def build(lid, layout, params):
    p = params['levels'].get(lid, {})
    d = {}
    for k in ('id', 'venue', 'index', 'name', 'size', 'grid', 'crates', 'spawns', 'screens', 'doors', 'zones',
              'features', 'teaches', 'floors', 'sharedSeam', 'screenNames', 'dispensers', 'shape', 'window'):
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
    fr = params.get('alleyFridge')
    if fr and lid in fr.get('levels', []):
        d['fridge'] = {'items': list(fr['items']), 'capPerItem': fr['capPerItem'], 'start': fr['start'], 'perFridge': fr.get('perFridge', True)}
    rs = params.get('alleyRestock')
    if rs and lid in rs.get('levels', []):
        d['restock'] = {'target': rs['target'], 'start': rs['start'], 'cap': rs['cap'], 'perBox': rs['perBox'], 'cratesUnlimited': rs.get('cratesUnlimited', True)}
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
    ap.add_argument('--from-maps', action='store_true', help='版面欄位也從 maps 重新匯入，覆蓋草稿裡的版面')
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
        path = out / f'{lid}.json'
        if path.exists() and not a.from_maps:
            old = json.loads(path.read_text(encoding='utf-8'))
            changed = keep_layout(d, old)
            if changed:
                print(f'{lid}：保留草稿裡的版面欄位（和 maps 不同：{"、".join(changed)}）')
            if 'stars' in old:
                d['stars'] = old['stars']
        seam = seam_from_grid(d)
        if seam is not None:
            d['sharedSeam'] = seam
        else:
            d.pop('sharedSeam', None)
        path.write_text(dump(d), encoding='utf-8')
        built.append(lid)
    missing = [i for i in IDS if i not in built]
    print('已產生草稿：' + ('、'.join(built) or '無'))
    if missing:
        print('尚未有格子圖：' + '、'.join(missing))
    return 0


if __name__ == '__main__':
    sys.exit(main())
