"""Build every second-generation chef into one file: assets/glb/characters/chefs.glb (see build.sh).
    python3 chefs.py [out.glb] [quick]
Every set is hat + hair + face + clothes designed together, yet each piece still swaps with the others."""
import importlib, json, math, os, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import chef_common as C
from chef_common import cached, bake_ao, write_glb, PIVOTS

SETS = os.environ.get('CHEF_SETS', 'mushroom,egg,icecream,chili').split(',')          # CHEF_SETS=egg builds one set while designing


def piece(job):
    k, i = job
    t = time.time()
    if k == 'base':
        import chef_body
        r = cached(chef_body.hand)
    else:
        r = cached(importlib.import_module('chef_' + k).PIECES[i])
    print(f'{k} {i} {sum(len(p.f) for p in r)} tris {time.time() - t:.1f}s', flush=True)
    return job, r


def shade(job):
    k, parts, own = job
    # tiny pieces lie on big triangles: a shadow from them would smear, so they receive shade but cast none
    tiny = ('_lash', '_light', '_pupil', '_pepper', '_button', '_buttons', '_patch', '_patchyolk', '_shine', '_freckles', '_star', 'sprinkleA', 'sprinkleB', 'sprinkleC', '_pocket')
    cast = [p for p in parts if p.cat != 'mouth' and not p.name.endswith(tiny)]
    bake_ao(cast, own, 80)
    return k, own


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'chefs.glb')
    jobs = [('base', 0)] + [(k, i) for k in SETS for i in range(len(importlib.import_module('chef_' + k).PIECES))]
    with Pool(4) as pool:
        got = dict(pool.map(piece, jobs, 1))
        base = got[('base', 0)]
        sets = {k: sum((r for (s, _), r in got.items() if s == k), []) for k in SETS}
        res = dict(pool.map(shade, [(k, base + sets[k], (base if k == SETS[0] else []) + sets[k]) for k in SETS], 1))
    parts = sum((res[k] for k in SETS), [])
    write_glb(out, parts)
    pal = {k: importlib.import_module('chef_' + k).PALETTE for k in SETS}
    tris = {k: sum(len(p.f) for p in parts if p.var in (k, 'base')) for k in SETS}
    json.dump(dict(palettes=pal, tris={p.name: len(p.f) for p in parts}, tris_dressed=tris, pivots=PIVOTS,
                   sets={k: {c: k for c in sorted({p.cat for p in sets[k]})} for k in SETS}), open(out.replace('.glb', '.json'), 'w'), indent=1)
    print('PARTS', len(parts), 'DRESSED', tris)


if __name__ == '__main__':
    main()
