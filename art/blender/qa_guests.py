"""Mesh checks for the guest samples, run on the finished GLB in the same poses the page and the game use.
    python3 qa_guests.py out/guests.glb [out/dining.glb] [-v]       exits 1 when a check fails, -v prints every measurement
winding, holes, floating parts and flicker come from qa.py (the chefs' checks). Added here: nodding, walking, sitting, shut eyes, how deep a seated guest goes into each chair, and whether the table or the next seat is in the way.
"""
import json, math, sys
from multiprocessing import Pool
import numpy as np
from qa import holes, layers, load, touching, tree, winding        # first: it brings in bpy, and with it mathutils
from mathutils import Euler, Vector

ARGS = [a for a in sys.argv[1:] if not a.startswith('-')]
to3 = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)
back = lambda v: np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)
JOINTS = ('body', 'head', 'eyes', 'lids', 'armL', 'armR', 'legL', 'legR')


def pose(parts, m, how, w=0.0, blink=False):
    """the poses of art/preview/guests.js, in Blender axes"""
    P = {k: to3(np.array(m['pivots'][k], float)) for k in JOINTS}
    R, T = {k: np.eye(3) for k in JOINTS}, {k: P[k].copy() for k in JOINTS}
    X = lambda *a: np.array(Euler(a, 'ZYX').to_matrix())               # three's XYZ order
    bob, br = np.zeros(3), np.eye(3)
    if how == 'nod':
        R['head'] = X(-m['lift'], 0, 0)
    if how == 'walk':
        s = math.sin(w)
        L = s * .75 * m['stride']
        R['head'] = X(-m['lift'], 0, 0)
        bob, br = np.array([0, abs(s) * .035, 0]), X(.05, 0, s * .10)
        R['legL'], R['legR'] = X(L, 0, 0), X(-L, 0, 0)
        T['legL'][1] += max(0, -s) * .02; T['legR'][1] += max(0, s) * .02
        R['armL'], R['armR'] = X(-s * .6, 0, .08), X(s * .6, 0, -.08)
    if how == 'sit':
        S = m['sit']
        bob = np.array([0, S['lift'] + (w - .205 if w else 0), S.get('fwd', 0)])
        for k, s in (('L', 1), ('R', -1)):
            g = S['leg']
            R['leg' + k] = X(g[0], s * (g[3] if len(g) > 3 else 0), 0)
            T['leg' + k] += [0, g[1], -g[2]]
            R['arm' + k] = X(S['arm'][0], s * S['arm'][1], s * S['arm'][2])
    out = []
    for p in parts:
        g = p['group']
        if g == ('eyes' if blink else 'lids'):
            continue
        j = 'head' if g in ('eyes', 'lids') else g
        v = to3(p['v'] + p['pivot']) - P[j]
        v = v @ R[j].T + T[j]
        out.append(dict(p, w=back(v @ br.T + bob), m=back(to3(p['n']) @ R[j].T @ br.T)))
    return out


def seats():
    if len(ARGS) < 2:
        return {}
    info = json.load(open(ARGS[1].replace('.glb', '.json').replace('-lite', '')))
    P = load(ARGS[1])
    return {k: ([dict(p, w=p['v'] + p['pivot']) for p in P if p['name'] == k or p['name'].startswith(k + '_') or p.get('var') == k], v['seat']) for k, v in info['items'].items() if v.get('seat')}


def tables():
    """table piece -> (its parts, [where its middle is, seen from each kind of seat; the guest faces -Y])"""
    info = json.load(open(ARGS[1].replace('.glb', '.json').replace('-lite', '')))
    P = load(ARGS[1])
    at = {'banquet': [(s * .375, -1.125) for s in (1, -1)], 'long': [(s * .75, -.75) for s in (-1, 0, 1)], 'bar': [(s * .75, -.75) for s in (-2, 0, 2)]}
    return {f'table_{k}': ([dict(p, w=p['v'] + p['pivot']) for p in P if p['name'] == f'table_{k}' or p['name'].startswith(f'table_{k}_') or p.get('var') == f'table_{k}'], at.get(k, [(0, -.75)]),
                           sorted({info['items'][n]['seat'] for n in v.values()})) for k, v in info['seats'].items()}


def job(j):
    check, k = j
    m = json.load(open(ARGS[0].replace('.glb', '.json').replace('-lite', '')))['guests'][k]
    parts = [p for p in load(ARGS[0]) if p['var'] == k]
    P = lambda *a, **b: pose(parts, m, *a, **b)
    bad, note = [], ''
    if check == 'winding':
        r = winding(parts)
        bad = [f'{n} {c} of {t} normals reversed' for n, c, t in r if c > .12 * t]
        note = r
    elif check in ('stand', 'nod', 'sit', 'walk+', 'walk-'):
        how = check.rstrip('+-')
        ps = P(how, {'walk+': math.pi / 2, 'walk-': -math.pi / 2}.get(check, 0))
        hit, w = holes(ps, 26, .011)
        note = f'{hit} rays, back faces {({n: (len(v), v[:2]) for n, v in w.items()})}'
        bad = [f'{n} {len(v)} back faces, e.g. {v[0]}' for n, v in w.items() if len(v) > max(3, .0008 * hit)]
        body = tree([p for p in ps if p['group'] == 'body'])[0]
        for g in ('head', 'armL', 'armR', 'legL', 'legR'):
            q = [p for p in ps if p['group'] == g]
            if not body.overlap(tree(q)[0]):
                d = min(body.find_nearest(Vector(v))[3] for p in q for v in p['w'][::2])
                note += f' {g} gap {d * 1000:.1f}mm'
                if d > .003:
                    bad.append(f'{g} hangs {d * 1000:.1f} mm away from the body')
    elif check == 'touch':
        r = touching(P('stand'))
        note = r
        bad = [f'{n} floats {d} mm' for n, d in r if d > 3]
    elif check == 'layers':
        for h in ('stand', 'sit'):
            r = layers(P(h))
            note += f'{h} {r} '
            bad += [f'{h}: {a} / {b} flicker x{c}' for (a, b), c in r.items() if c > 1]
    elif check == 'blink':
        ps = P('stand', blink=True)
        w = holes([p for p in ps if p['group'] in ('head', 'lids')], 20, .008, 'front')[1]
        near = [h for v in w.values() for h in v if abs(h[0][2] - m['pivots']['lids'][2]) < .05 and h[0][1] < .05]        # the face only: marks on the back of the head belong to 'stand'
        t, own, *_ = tree(ps)
        seen = n = 0
        for p in ps:
            if p['group'] != 'lids':
                continue
            for v in p['w']:                                       # every point of a shut eye must be the first thing seen from in front of it
                h = t.ray_cast(Vector(v + [0, -.5, 0]), Vector((0, 1, 0)))
                n += 1
                seen += h[2] is not None and ps[own[h[2]]]['group'] == 'lids' or np.linalg.norm(np.array(h[0]) - v) < .003
        note = f'lids seen {seen}/{n}, holes {len(near)}'
        bad = ([f'{len(near)} back faces round the shut eyes'] if len(near) > 3 else []) + ([f'shut eyes hidden: {seen}/{n}'] if seen < .97 * n else [])
    elif check == 'chair':
        for name, (S, top) in seats().items():
            t, own, fn, V, F = tree(S)
            ps = P('sit', top)
            deep, where = {}, {}
            for p in ps:
                for v in p['w']:
                    if v[2] < top - .10 or np.abs(v[:2]).max() > .36:
                        continue
                    h = t.find_nearest(Vector(v))
                    d = (np.array(h[0]) - v) @ fn[h[2]]
                    if h[2] is not None and 0 < d < .08:
                        zone = 'back' if h[0][2] > top + .02 else 'cushion'
                        if d > deep.get(zone, 0):
                            deep[zone], where[zone] = d, p['name'].split('_', 2)[2]
            for p in ps:                                           # chair backs are thin: what counts is how far the guest is behind the front of the back, not the nearest face
                for v in p['w']:
                    if v[2] > top + .04 and abs(v[0]) < .13 and v[1] > 0:
                        h = t.ray_cast(Vector((v[0], 0, v[2])), Vector((0, 1, 0)))[0]
                        if h is not None and v[1] - h[1] > deep.get('back', 0):
                            deep['back'], where['back'] = v[1] - h[1], p['name'].split('_', 2)[2]
            low = min(p['w'][:, 2].min() for p in ps if p['group'] == 'body')
            note += f'\n     {name}: ' + ', '.join(f'{z} {d * 1000:.0f}mm ({where[z]})' for z, d in deep.items()) + f', body {(low - top) * 1000:+.0f}mm from the cushion, feet reach {-min(p["w"][:, 1].min() for p in ps if p["group"][:3] == "leg"):.3f}, top {max(p["w"][:, 2].max() for p in ps):.3f}'
            bad += [f'{name}: {d * 1000:.0f} mm into the {z} ({where[z]})' for z, d in deep.items() if d > dict(cushion=.022, back=.012)[z]]
            if low > top + .002:
                bad.append(f'{name}: hovers {(low - top) * 1000:.0f} mm above the cushion')
    elif check == 'table':
        for name, (S, at, tops) in tables().items():
            for top in tops:
                ps = P('sit', top)
                q = np.vstack([p['w'] for p in ps])
                wide = np.abs(q[:, 0]).max()
                for x, y in at:
                    t, own, fn, V, F = tree([dict(p, w=p['w'] + [x, y, 0]) for p in S])
                    near = q[np.linalg.norm(q[:, :2] - [0, y / 2], axis=1) < .6]
                    gap = min(((h := t.find_nearest(Vector(v)))[3] for v in near[::3]), default=9)
                    hit = len(tree(ps)[0].overlap(t))
                    note += f'\n     {name} {x:+.2f}: gap {gap * 1000:.0f}mm, half width {wide:.3f}'
                    if hit:
                        bad.append(f'{name}: runs into the table ({hit} faces)')
                if wide > .365:
                    bad.append(f'{name}: {wide * 2:.2f} m wide, touches the next seat')
    return check, k, bad, note


if __name__ == '__main__':
    K = list(json.load(open(ARGS[0].replace('.glb', '.json').replace('-lite', '')))['guests'])
    jobs = [(c, k) for c in ('stand', 'nod', 'sit', 'walk+', 'walk-', 'layers', 'touch', 'blink', 'winding') + (('chair', 'table') if len(ARGS) > 1 else ()) for k in K]
    fails = []
    with Pool(4) as pool:
        for c, k, bad, note in pool.imap(job, jobs):
            if '-v' in sys.argv:
                print(c, k, note, flush=True)
            fails += [f'{c} {k}: {b}' for b in bad]
    print('\n'.join('FAIL ' + f for f in fails) or f'QA ok: {len(K)} guests, {len(jobs)} checks')
    sys.exit(bool(fails))
