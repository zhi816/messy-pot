"""Build the v4 dolls into one file: out/dolls.glb + dolls.json (see build.sh).   DOLL_SETS=egg QUICK=1 python3 dolls.py out/egg.glb"""
import importlib, json, os, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doll                                       # noqa: F401  sets the pivots before anything is written
import chef_common
from chef_common import cached, bake_ao, write_glb, PIVOTS

SETS = os.environ.get('DOLL_SETS', 'mushroom,egg,tomato,sprout,icecream,chili,onigiri,shrimp').split(',')
chef_common.RES = 1.7 if os.environ.get('QUICK') else 1.0
mod = lambda k: importlib.import_module('doll_' + k)
# painted marks and thin lines take shade but cast none, or they would smear on the big triangles under them
TINY = ('_lash', '_light', '_pupil', '_mark', '_stitch')


def piece(job):
    k, i = job
    t = time.time()
    r = cached(mod(k).PIECES[i])
    print(f'{k} {mod(k).PIECES[i].__name__} ' + ' '.join(f'{p.name.replace(k, "")}:{len(p.f)}' for p in r) + f' {time.time() - t:.0f}s', flush=True)
    return job, r


def shade(job):
    k, parts, bare = job
    worn = [p for p in parts if p.cat not in ('mouth', 'hairbare') and not p.name.endswith(TINY)]
    bake_ao(worn, [p for p in parts if p.cat != 'hairbare'], 80)
    if bare:                                       # the full hairdo is shaded without anything on top of it
        bake_ao([p for p in worn if p.cat not in ('hat', 'hair')] + bare, bare, 80)
    for p in parts:                                # corners tucked inside the next piece take their shade from the visible edge
        if hasattr(p, 'ao_from'):
            p.ao = p.ao[p.ao_from]
        if hasattr(p, 'ao_soft'):
            p.ao = 1 - (1 - p.ao) * p.ao_soft
    for p in worn:                                 # skin glows: shade on it stays light and warm
        if p.slot == 'skin':
            p.ao = 1 - (1 - p.ao) * .52
    return k, parts


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'dolls.glb')
    jobs = [(k, i) for k in SETS for i in range(len(mod(k).PIECES))][::-1]
    with Pool(4) as pool:
        got = dict(pool.imap_unordered(piece, jobs, 1))
        sets = {k: sum((got[(k, i)] for i in range(len(mod(k).PIECES))), []) for k in SETS}
        res = dict(pool.map(shade, [(k, sets[k], [p for p in sets[k] if p.cat == 'hairbare']) for k in SETS], 1))
    parts = [p for i, k in enumerate(SETS) for p in res[k] if i == 0 or p.cat != 'base']      # everyone shares one pair of hands
    write_glb(out, parts)
    dressed = {k: sum(len(p.f) for p in res[k] if p.cat != 'hairbare') for k in SETS}
    json.dump(dict(palettes={k: mod(k).PALETTE for k in SETS}, gloss={k: mod(k).GLOSS for k in SETS}, tris={p.name: len(p.f) for p in parts}, tris_dressed=dressed, pivots=PIVOTS, lift={k: getattr(mod(k), 'LIFT', .12) for k in SETS}, stride={k: getattr(mod(k), 'STRIDE', 1.0) for k in SETS},
                   sets={k: {c: k for c in sorted({p.cat for p in sets[k]})} for k in SETS}), open(out.replace('.glb', '.json'), 'w'), indent=1)
    print('PARTS', len(parts), 'DRESSED', dressed)


if __name__ == '__main__':
    main()
