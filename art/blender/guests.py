"""Build the guest samples: out/guests.glb (fine), out/guests-lite.glb (light, for the game) and guests.json. Colours, joints and seat pose are in the json.
    python3 guests.py [out/guests.glb]        GUESTS=bean QUICK=1 python3 guests.py out/bean.glb
"""
import hashlib, importlib, json, os, pickle, sys, time
import numpy as np
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chef_common
from chef_common import bake_ao, unit, write_glb
import guest_kit

ALL = ['townie', 'bean', 'peg', 'capy']
SETS = os.environ.get('GUESTS', ','.join(ALL)).split(',')
chef_common.RES = 1.6 if os.environ.get('QUICK') else 1.0
mod = lambda k: importlib.import_module('guest_' + k)
FLAT = ('_mark', '_light')                       # painted marks take shade but cast none


HEAD = ('head', 'eyes', 'lids')


def grown(m, group, v):
    """the finished size: body and head grow by their own factor (SIZE = body, head, lift of the head; a factor may be three, for x y z), the head from the neck joint"""
    a, b, up = np.broadcast_to(m.SIZE[0], 3), np.broadcast_to(m.SIZE[1], 3), m.SIZE[2]
    N = np.asarray(m.NECK, float)
    return (np.asarray(v, float) - N) * b + N * a + [0, 0, up] if group in HEAD else np.asarray(v, float) * a


def joints(m):
    return {k: [round(float(x), 4) for x in grown(m, k, v)] for k, v in m.PIVOTS.items()}


def seat(m):
    """the sitting pose for the grown body: same angles, the bottom still rests on the .205 cushion"""
    (_, d_, a), S = np.broadcast_to(m.SIZE[0], 3), m.SIT
    d = dict(lift=.205 - a * (.205 - S['lift']), leg=[S['leg'][0], S['leg'][1] * a, S['leg'][2] * d_, *S['leg'][3:]], arm=list(S['arm']), fwd=0)
    d.update(getattr(m, 'SEAT', {}))
    return {k: [round(float(x), 4) for x in v] if isinstance(v, list) else round(float(v), 4) for k, v in d.items()}


def settle(m, parts):
    """light version: small painted marks (SETTLE: name = gap) lie on the coarse mesh itself, not on the smooth shape it was cut from, so none stands off at the outline"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    for p in parts:
        gap = next((g for s, g in getattr(m, 'SETTLE', {}).items() if p.name.endswith(s)), 0)
        if not gap:
            continue
        base = [q for q in parts if q.group == p.group and not q.name.endswith(FLAT)]
        n0 = np.cumsum([0] + [len(q.v) for q in base])
        t = BVHTree.FromPolygons(np.vstack([q.v for q in base]).tolist(), [[int(i) + int(o) for i in f] for q, o in zip(base, n0) for f in q.f])
        for i, (v, n) in enumerate(zip(p.v, p.n)):
            h = t.ray_cast(Vector(v + n * .02), Vector(-n), .05)[0]
            if h is not None:
                p.v[i] = np.array(h) + n * gap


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
    for p in parts:
        p.v, p.n = grown(m, p.group, p.v), unit(p.n / np.broadcast_to(m.SIZE[p.group in HEAD], 3))
    if light:
        settle(m, parts)
    seen = [p for p in parts if p.group != 'lids']
    bake_ao([p for p in seen if not p.name.endswith(FLAT)], parts, 40 if chef_common.RES > 1 else 80, .26)
    for p in parts:
        p.ao = 1 - (1 - p.ao) * m.SHADE.get(p.slot, 1)       # skin and pale cloth keep a light, warm shade
        if p.group in ('eyes', 'lids') or p.name.endswith('_light'):
            p.ao[:] = 1
        p.pivot = joints(m)[p.group]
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
        info[k] = dict(name=m.NAME, tris=n, height=round(float(top), 3), width=round(float(w), 3), pivots=joints(m), palette=m.PALETTE, gloss=m.GLOSS, sit=seat(m), stride=m.STRIDE, lift=m.LIFT)
        if hasattr(m, 'COLOURS'):
            info[k]['colors'] = {c: dict(name=n, palette=q) for c, (n, q) in m.COLOURS.items()}        # lay one over `palette`
    json.dump(dict(guests=info), open(dst.replace('.glb', '.json'), 'w'), indent=1, ensure_ascii=False)
    print('GUESTS', {k: (v['tris'], v['height'], v['width']) for k, v in info.items()})


if __name__ == '__main__':
    main()
