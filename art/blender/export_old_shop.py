"""不用 Blender 重建 3～5 主題的單畫面舊店（shops_8、shops_9、shops_10 這些），輸出輕量版。

    python3 art/blender/export_old_shop.py 輸出資料夾 關 ...        # 需要 numpy，例：out/old 5-4

寫出 <關>.glb（還沒壓縮）和 <關>.json，不碰 assets/。之後用 gltfpack 壓成 <關>-lite.glb 再放進去。
和 Blender 版不同的地方：陰影改用相容層的算法；看不到的面不剔掉，所以面數比線上舊檔多。
"""
import json
import os
import sys

art = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, art)
import no_bpy_shim
no_bpy_shim.install()
import importlib

import numpy as np
import shops as SH
from chef_common import Part, write_glb
from compare_live import OLD
from dining import LIGHT


def build(make, light=True):
    LIGHT[0] = light
    s = make()
    block = [p for p in s.solid + s.out if p.slot not in ('line', 'foam', 'water')]
    no_bpy_shim.bake_shop_ao(block, s.solid + s.out, rays=16, dist=.42)
    tall = lambda p: p.v[:, 2].max() > .60
    out = {}
    for name, ps in (('', [p for p in s.solid if not tall(p)]), ('_walls', [p for p in s.solid if tall(p)]), ('_out', s.out), ('_glass', s.glass), ('_shade', s.shade)):
        for p in ps:
            ao = np.ones(len(p.v)) if p.slot in SH.DRY or name in ('_glass', '_shade') else .42 + .58 * np.clip(p.ao, 0, 1)
            slot = 'kick' if p.slot == 'shade' else p.slot
            p.color = np.stack([p.mix if name == '_shade' else ao, np.full(len(p.v), SH.SLOTS.index(slot) / 63), p.mix], 1)
        out[name] = SH.weld([p for p in ps if len(p.f)])
    LIGHT[0] = False
    return s, out


def main():
    out, *levels = sys.argv[1:]
    os.makedirs(out, exist_ok=True)
    for level in levels:
        module, name = OLD[level]
        make = getattr(importlib.import_module(module), name)
        fine = {k[1:] or 'inside': len(v[1]) for k, v in build(make, False)[1].items()}
        s, res = build(make)
        parts = []
        for part, (v, f, n, c) in res.items():
            p = Part(f'shop_{level}{part}', 'body', 'shop', 'shop', '', v, f, n)
            p.color, p.extras = c, dict(item=p.name)
            parts.append(p)
        write_glb(os.path.join(out, f'{level}.glb'), parts)
        # 其他欄位沿用線上那份：門、站位這些有些是後來才加的
        d = json.load(open(os.path.join(os.path.dirname(os.path.dirname(art)), 'assets', 'glb', 'shops', f'{level}.json'), encoding='utf-8'))
        d['shops'][level].update(map=s.rows, places=s.places, palette=s.palette, hall=s.hall, floor=s.floor, waist=s.waist, tris=fine, light={k[1:] or 'inside': len(v[1]) for k, v in res.items()})
        with open(os.path.join(out, f'{level}.json'), 'w', encoding='utf-8') as fp:
            json.dump(d, fp, indent=1, ensure_ascii=False, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
        print(level, d['shops'][level]['light'], flush=True)


if __name__ == '__main__':
    main()
