"""不用 Blender 把線上每間店建一次，和 assets/glb/shops/<關>.json 對照。

    python3 art/blender/compare_live.py [關 ...]        # 不寫關就全部，需要 numpy

只比三角形數和地圖、門、位置、地板、顏色表這些資料；看不出顏色和位置有沒有不同。不寫任何檔案。
改了共用零件以後跑一次：原本相同的店不能變。
"""
import importlib
import json
import os
import sys
import time
import traceback
import warnings

art = os.path.dirname(os.path.abspath(__file__))
repo, only = os.path.dirname(os.path.dirname(art)), sys.argv[1:]
sys.dont_write_bytecode = True
warnings.simplefilter('ignore', RuntimeWarning)
sys.path.insert(0, art)
import no_bpy_shim
no_bpy_shim.install()
import numpy as np


def flat_ao(block, targets, *a, **k):
    for p in targets:
        p.ao = np.ones(len(p.v))


no_bpy_shim.bake_shop_ao = flat_ao

OLD = {'4-1': ('shops', 'shop_4_1'), '4-2': ('shops_2', 'shop_4_2'), '4-3': ('shops_2', 'shop_4_3'), '4-4': ('shops_8', 'shop_4_4'),
       '5-1': ('shops', 'shop_5_1'), '5-2': ('shops_2', 'shop_5_2'), '5-3': ('shops_9', 'shop_5_3'), '5-4': ('shops_10', 'shop_5_4')}
TWO = ('3-6', '4-5', '4-6', '5-5', '5-6')
NEW = {'1-1': ('shops_redesign_alley', ['shop_1_1_redesign']), '1-2': ('shops_redesign_alley', ['shop_1_2_redesign']),
       '1-3': ('shops_redesign_alley', ['shop_1_3_redesign']), '1-4': ('shops_redesign_alley', ['shop_1_4_unified']),
       '1-5': ('shops_redesign_15_23', ['shop_1_5_a', 'shop_1_5_b']), '1-6': ('shops_redesign_alley', ['shop_1_6_a', 'shop_1_6_b']),
       '2-1': ('shops_redesign_breakfast', ['shop_2_1_redesign']), '2-2': ('shops_redesign_breakfast', ['shop_2_2_redesign']),
       '2-3': ('shops_redesign_15_23', ['shop_2_3_redesign']), '2-4': ('shops_redesign_breakfast', ['shop_2_4_redesign']),
       '2-5': ('shops_redesign_breakfast', ['shop_2_5_unified']), '2-6': ('shops_redesign_breakfast', ['shop_2_6_a', 'shop_2_6_b'])}


def count(res):
    return {(k[1:] or 'inside'): len(v[1]) for k, v in res.items() if len(v[1])}


def norm(x):
    return json.loads(json.dumps(x, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o)))


def live(level):
    d = json.load(open(f'{repo}/assets/glb/shops/{level}.json', encoding='utf-8'))
    return d['shops'][level]


def build(level):
    """-> list of (label, built tris, built meta)"""
    if level in NEW:
        module, names = NEW[level]
        R = importlib.import_module('shops_redesign_15_23')
        M = importlib.import_module(module)
        out, zones = [], len(names) > 1
        for name in names:
            s, res = R.build_zone_or_shop(getattr(M, name), is_zone=zones)
            out.append((name, count(res), dict(map=s.rows, palette=s.palette)))
        return out
    SH = importlib.import_module('shops')
    SH.bake_ao = flat_ao
    if level in TWO:
        Z = importlib.import_module('shop_zones')
        cfg = importlib.import_module('shops_late').LEVELS[level]
        out = []
        for i in range(2):
            zone, shop, res = Z.one((cfg['zones'][i], False))
            meta = {k: shop[k] for k in ('map', 'palette') if k in shop}
            meta.update(door=cfg['door'], places=cfg['places'])
            out.append((zone['node'], count(res), meta))
        return out
    module, name = OLD[level]
    make = getattr(importlib.import_module(module), name)
    s, res = SH.build(make, False)
    return [(name, count(res), dict(map=s.rows, places=s.places, palette=s.palette, door=s.door, floor=s.floor, waist=s.waist))]


def compare(level):
    want = live(level)
    got = build(level)
    lines = []
    for i, (label, tris, meta) in enumerate(got):
        w = want['zones'][i] if len(got) > 1 else want
        wt = w.get('tris')
        if len(got) > 1 and not isinstance(wt, dict):
            wt = None
        diff = [k for k, v in meta.items() if k in want and norm(v) != want[k]] if i == 0 or len(got) == 1 else []
        if wt is None:
            verdict = 'no fine tris in live JSON (light build only)'
        elif wt == tris:
            verdict = 'TRIS SAME'
        else:
            verdict = 'TRIS DIFF ' + ' '.join(f'{k}:{tris.get(k)}/{wt.get(k)}' for k in sorted(set(tris) | set(wt)) if tris.get(k) != wt.get(k))
        if len(got) > 1:
            diff = [k for k in diff if k != 'palette']  # 兩區的 JSON 只存最後一區的顏色表
        lines.append(f'{level} {label:20} {verdict}' + (f'  meta differs: {diff}' if diff else ''))
    return lines


if __name__ == '__main__':
    for level in only or sorted([*OLD, *TWO, *NEW]):
        t = time.time()
        try:
            for line in compare(level):
                print(line, f'[{time.time() - t:.0f}s]', flush=True)
        except Exception as e:
            print(level, 'ERROR', type(e).__name__, e, flush=True)
            if len(only) == 1:
                traceback.print_exc()
