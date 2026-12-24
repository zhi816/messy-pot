"""Build the guest samples: out/guests.glb (fine), out/guests-lite.glb (light, for the game) and guests.json. Colours, joints and seat pose are in the json.
    python3 guests.py [out/guests.glb]        GUESTS=bean QUICK=1 python3 guests.py out/bean.glb
"""
import hashlib, importlib, json, os, pickle, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chef_common
from chef_common import bake_ao, write_glb
import guest_kit

ALL = ['townie', 'bean', 'peg', 'capy']
SETS = os.environ.get('GUESTS', ','.join(ALL)).split(',')
chef_common.RES = 1.6 if os.environ.get('QUICK') else 1.0
mod = lambda k: importlib.import_module('guest_' + k)
FLAT = ('_mark', '_light')                       # painted marks take shade but cast none


def build(job):
    k, light, i = job
    t = time.time()
    m = mod(k)
    key = hashlib.sha1(repr((k, light, i, chef_common.RES)).encode())
    for n in ('sdf.py', 'chef_common.py', 'chef_body.py', 'guest_kit.py', f'guest_{k}.py'):
        key.update(open(os.path.join(HERE, n), 'rb').read())
    c = os.path.join(HERE, 'out', 'cache', f'guest-{k}-{key.hexdigest()[:16]}.pkl')
    if os.path.exists(c):
        return job, pickle.load(open(c, 'rb'))
    guest_kit.LIGHT[0] = light
    r = m.PIECES[i]()
    os.makedirs(os.path.dirname(c), exist_ok=True)
    pickle.dump(r, open(c, 'wb'))
    print(k, 'light' if light else 'fine', m.PIECES[i].__name__, ' '.join(f'{p.name.split("_", 2)[2]}:{len(p.f)}' for p in r), f'{time.time() - t:.0f}s', flush=True)
    return job, r


def shade(job):
    k, light, parts = job
    m = mod(k)
    seen = [p for p in parts if p.group != 'lids']
    bake_ao([p for p in seen if not p.name.endswith(FLAT)], parts, 40 if chef_common.RES > 1 else 80, .26)
    for p in parts:
        p.ao = 1 - (1 - p.ao) * m.SHADE.get(p.slot, 1)       # skin and pale cloth keep a light, warm shade
        if p.group in ('eyes', 'lids') or p.name.endswith('_light'):
            p.ao[:] = 1
        p.pivot = m.PIVOTS[p.group]
    return (k, light), parts


def main():
    dst = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, 'out', 'guests.glb')
    jobs = [(k, l, i) for k in SETS for l in (False, True) for i in range(len(mod(k).PIECES))]
    with Pool(4) as pool:
        got = dict(pool.imap_unordered(build, jobs, 1))
        done = dict(pool.imap_unordered(shade, [(k, l, sum((got[(k, l, i)] for i in range(len(mod(k).PIECES))), [])) for k in SETS for l in (False, True)], 1))
    for l in (False, True):
        write_glb(dst.replace('.glb', '-lite.glb') if l else dst, [p for k in SETS for p in done[(k, l)]])
    info = {}
    for k in SETS:
        m, n = mod(k), {}
        for l in (False, True):
            n['light' if l else 'fine'] = sum(len(p.f) for p in done[(k, l)] if p.group != 'lids')
        top = max(p.v[:, 2].max() for p in done[(k, False)])
        w = max(p.v[:, 0].max() for p in done[(k, False)]) * 2
        info[k] = dict(name=m.NAME, tris=n, height=round(float(top), 3), width=round(float(w), 3), pivots=m.PIVOTS, palette=m.PALETTE, gloss=m.GLOSS, sit=m.SIT, stride=m.STRIDE, lift=m.LIFT)
    json.dump(dict(guests=info), open(dst.replace('.glb', '.json'), 'w'), indent=1, ensure_ascii=False)
    print('GUESTS', {k: (v['tris'], v['height'], v['width']) for k, v in info.items()})


if __name__ == '__main__':
    main()
