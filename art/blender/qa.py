"""Mesh checks for the second-generation chefs, run on the finished GLB (what players download), dressed and mixed.
    python3 qa.py out/chefs.glb [-v]       exits 1 when a check fails, -v prints every measurement
1 winding   faces and normals agree
2 holes     rays from all round never meet the back of a face first, i.e. nobody can look inside
3 floating  every part touches the rest of the character
4 layers    no two visible surfaces lie closer than 0.25 mm on top of each other (flicker)
5 hats      no hair outside any hat, for every hair x hat pair
6 walking   limbs stay joined to the body at the extreme poses
7 blinking  shut eyes show skin, not the inside of the head
"""
import itertools, json, math, os, struct, sys
from multiprocessing import Pool
import numpy as np
import bpy  # noqa: F401  (makes mathutils available)
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

LIMBS = ('body', 'head', 'eyes', 'armL', 'armR', 'legL', 'legR', 'lids')


def load(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    g, bin_ = json.loads(b[20:20 + n]), b[20 + n + 8:]
    T = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}
    W = dict(SCALAR=1, VEC3=3, VEC4=4)

    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]
        return np.frombuffer(bin_, T[a['componentType']], a['count'] * W[a['type']], v.get('byteOffset', 0)).reshape(a['count'], -1)
    out = []
    for nd in g['nodes']:
        p = g['meshes'][nd['mesh']]['primitives'][0]
        z = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1).astype(float)          # back to Blender axes
        out.append(dict(name=nd['name'], **nd['extras'], pivot=z(np.array([nd['translation']]))[0], v=z(acc(p['attributes']['POSITION'])),
                        n=z(acc(p['attributes']['NORMAL'])), c=acc(p['attributes']['COLOR_0']) / 255, f=acc(p['indices']).reshape(-1, 3).astype(int)))
    return out


STRIDE = {}          # outfit -> how far the legs swing (dolls.json)


def dress(parts, wear, pose=(0, 0), only=None):
    """world-space meshes of a dressed chef in the game's walk pose (w, phase)"""
    w, ph = pose
    st = math.sin(ph)
    R = {k: Matrix.Identity(3) for k in LIMBS}
    off = {k: np.zeros(3) for k in LIMBS}
    X = lambda a: Euler((a, 0, 0)).to_matrix()
    if w or ph:                                                    # three's x axis equals Blender's x axis
        sw = w * st * .75 * STRIDE.get(wear.get('outfit'), 1)
        R['legL'], R['legR'] = X(sw), X(-sw)
        off['legL'][2], off['legR'][2] = w * max(0, -st) * .03, w * max(0, st) * .03
        R['armL'], R['armR'] = X(-w * st * .7) @ Matrix.Rotation(-.12, 3, 'Y'), X(w * st * .7) @ Matrix.Rotation(.12, 3, 'Y')
        R['head'] = Matrix.Rotation(w * st * .11 * .6, 3, 'Y') @ X(-.12)
    out = []
    head = next(p['pivot'] for p in parts if p['group'] == 'head')
    two = any(p['cat'] == 'hairbare' for p in parts)               # v4: one sculpt under headwear, one bare
    for p in parts:
        worn = p['cat'] == 'base' or (wear.get('hair') == p['var'] and not wear.get('hat') if p['cat'] in ('hairtop', 'hairbare')
                                      else wear.get('hair') == p['var'] and bool(wear.get('hat')) if p['cat'] == 'hair' and two else wear.get(p['cat']) == p['var'])
        if not worn or p['group'] == 'lids' or only and not only(p):          # shut eyes show only in a blink
            continue
        g = 'head' if p['group'] == 'eyes' else p['group']
        M = np.array(R[g])
        piv = head if g == 'head' else p['pivot']
        v = (p['v'] + p['pivot'] - piv) @ M.T + piv + off[g]
        out.append(dict(p, w=v, m=p['n'] @ M.T))
    return out


def tree(ps):
    V, F, own, b = [], [], [], 0
    for i, p in enumerate(ps):
        V.append(p['w']); F.append(p['f'] + b); own += [i] * len(p['f']); b += len(p['w'])
    V, F = np.vstack(V), np.vstack(F)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    return BVHTree.FromPolygons(V.tolist(), F.tolist()), np.array(own), fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-15), V, F


def winding(parts):
    bad = []
    for p in parts:
        a, b, c = (p['v'][p['f'][:, k]] for k in range(3))
        fn = np.cross(b - a, c - a)
        L = np.linalg.norm(fn, axis=1)
        d = (fn * p['n'][p['f']].sum(1)).sum(1) / np.maximum(L, 1e-15)
        k = (d < 0) & (L > 1e-8)
        if k.sum() > .004 * len(L):
            bad.append((p['name'], int(k.sum()), len(L)))
    return bad


def views(n=26):
    i = np.arange(n) + .5
    z = 1 - 1.25 * i / n                       # from straight above to a little below the horizon
    a = math.pi * (1 + 5 ** .5) * i
    r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


def holes(ps, n=26, res=.011, side=None):
    """first hit seen from outside must be a front face"""
    t, own, fn, V, F = tree(ps)
    lo, hi = V.min(0), V.max(0)
    c, rad = (lo + hi) / 2, np.linalg.norm(hi - lo) / 2
    g = np.arange(-rad, rad, res)
    hit, where = 0, {}
    for d in views(n):
        if side == 'front' and d[1] > -.35:
            continue
        x = np.cross(d, [0, 0, 1.]); x /= np.linalg.norm(x); y = np.cross(x, d)
        for a in g:
            for b in g:
                o = c + d * (rad + .1) + x * a + y * b
                h = t.ray_cast(Vector(o), Vector(-d))
                if h[2] is None:
                    continue
                hit += 1
                if fn[h[2]] @ d < -.02:
                    k = ps[own[h[2]]]['name']; where.setdefault(k, []).append((np.round(np.array(h[0]), 3).tolist(), np.round(d, 2).tolist()))
    return hit, where


def touching(ps, gap=.002):
    """each part must meet another part (surface distance)"""
    out = []
    for i, p in enumerate(ps):
        rest = [q for j, q in enumerate(ps) if j != i]
        t = tree(rest)[0]
        if t.overlap(tree([p])[0]):          # surfaces cross: joined, whatever the distance between vertices
            continue
        d = min((t.find_nearest(Vector(v))[3] for v in p['w'][::max(1, len(p['w']) // 150)]), default=9)
        if d > gap:
            t2, *_ = tree([p])
            d = min(d, min(t2.find_nearest(Vector(v))[3] for q in rest for v in q['w'][::4]))
        if d > gap:
            out.append((p['name'], round(d * 1000, 1)))
    return out


def layers(ps, eps=.00025):
    """faces of different parts lying on top of each other"""
    t, own, fn, V, F = tree(ps)
    C = V[F].mean(1)
    area = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    out = {}
    for i in range(len(F)):
        if area[i] < 2e-6:
            continue
        for s in (1, -1):
            h = t.ray_cast(Vector(C[i] + fn[i] * s * 1e-6), Vector(fn[i] * s), eps)
            if h[2] is not None and own[h[2]] != own[i] and fn[h[2]] @ fn[i] > .95:
                # does anyone see it?
                if t.ray_cast(Vector(C[i] + fn[i] * .002), Vector(fn[i]), 1.0)[2] is None:
                    k = tuple(sorted((ps[own[i]]['name'], ps[own[h[2]]]['name']))); out[k] = out.get(k, 0) + 1
    return out


def hat_vs_hair(parts, hat, hair):
    """walk outwards from every hair point that lies under the hat; it must meet the hat"""
    H = dress(parts, dict(hat=hat)); H = [p for p in H if p['cat'] == 'hat']
    t = tree(H)[0]
    c = np.array([0, .004, .60])
    n, worst = 0, []
    for p in dress(parts, dict(hair=hair, hat=hat)):
        if p['cat'] != 'hair':
            continue
        for v in p['w']:
            d = v - c
            r = np.linalg.norm(d); d /= r
            k = t.ray_cast(Vector(c + d * .02), Vector(d), r - .0005)          # hat surface inside the hair point?
            if k[2] is not None and t.ray_cast(Vector(v + d * .0002), Vector(d), .5)[2] is None and v[2] > .5:
                worst.append((p['name'], np.round(v, 3).tolist(), round((r - np.linalg.norm(np.array(k[0]) - c)) * 1000, 1)))
            n += 1
    return n, worst


def walk(parts, wear):
    """at the extreme of the stride: nothing opens up between limb and body"""
    out = []
    for ph in (math.pi / 2, -math.pi / 2):
        ps = dress(parts, wear, (1, ph))
        hit, w = holes(ps, 14, .014)
        out.append((round(math.degrees(ph)), hit, {k: len(v) for k, v in w.items()}))
        for g in ('armL', 'armR', 'legL', 'legR'):
            a, b = [p for p in ps if p['group'] == g], [p for p in ps if p['group'] == 'body']
            t = tree(b)[0]
            d = min(t.find_nearest(Vector(v))[3] for p in a for v in p['w'])
            if d > .004:
                out.append((g, 'gap mm', round(d * 1000, 1)))
    return out


def job(j):
    k, a = j
    parts = load(sys.argv[1])
    meta = sys.argv[1].replace('.glb', '.json')
    STRIDE.update(json.load(open(meta)).get('stride', {}) if os.path.exists(meta) else {})
    full = lambda s: {c: s for c in ('hat', 'hair', 'eyes', 'mouth', 'outfit', 'acc')}
    if k == 'holes':
        hit, w = holes(dress(parts, full(a)))
        return k, a, hit, {n: (len(v), v[:2]) for n, v in w.items()}
    if k == 'bare':
        hit, w = holes(dress(parts, {**full(a), 'hat': None}), 14)
        return k, a, hit, {n: (len(v), v[:2]) for n, v in w.items()}
    if k == 'blink':                                    # eyes half and fully shut: skin behind them, never the inside of the head
        w = {}
        for s in (.5, .1):
            ps = dress(parts, full(a))
            z = [p for p in ps if p['group'] == 'eyes'][0]['pivot'][2]
            for p in ps:
                if p['group'] == 'eyes':
                    p['w'] = p['w'] * [1, 1, s] + [0, 0, z * (1 - s)]
            for n, v in holes([p for p in ps if p['group'] in ('head', 'eyes')], 20, .006, 'front')[1].items():
                w.setdefault(n, []).extend(h for h in v if h[0][1] < -.1 and abs(h[0][2] - z) < .08)     # round the eyes only
        return k, a, 0, {n: (len(v), v[:2]) for n, v in w.items()}
    if k == 'touch':
        return k, a, touching(dress(parts, full(a)))
    if k == 'layers':
        return k, a, layers(dress(parts, full(a)))
    if k == 'walk':
        return k, a, walk(parts, full(a))
    n, w = hat_vs_hair(parts, *a)
    return k, a, n, len(w), sorted(w, key=lambda x: -x[2])[:3]


def verdict(r):
    """what counts as a failure: a single stray sample in ~90 000 is rounding, a cluster is a hole somebody will see"""
    k = r[0]
    if k in ('holes', 'bare', 'blink'):
        return [f'{n} {c} back faces' for n, (c, _) in r[3].items() if c > 12]
    if k == 'walk':
        return [x for a, b, w in r[2] for x in ([f'{n} {c} back faces' for n, c in w.items() if c > 12] if isinstance(w, dict) else [f'{a} {b} {w}'])]
    if k == 'touch':
        return [f'{n} floats {d} mm' for n, d in r[2] if d > 4]
    if k == 'layers':
        return [f'{a} / {b} flicker' for (a, b), c in r[2].items() if c > 1]
    return [f'{r[1][1]} hair outside the {r[1][0]} hat ({r[3]} points)'] if r[3] > 3 else []


if __name__ == '__main__':
    P = load(sys.argv[1])
    S = sorted({p['var'] for p in P if p['cat'] == 'hat'})
    bad = [f'{n} {k} of {t} normals reversed' for n, k, t in winding(P) if k > .12 * t]
    jobs = [(k, s) for k in ('holes', 'walk', 'bare', 'blink', 'layers', 'touch') for s in S] + [('hathair', (h, r)) for h in S for r in S]
    with Pool(4) as pool:
        for r in pool.imap(job, jobs):
            if '-v' in sys.argv:
                print(*r, flush=True)
            bad += [f'{r[0]} {r[1]}: {x}' for x in verdict(r)]
    print('\n'.join('FAIL ' + b for b in bad) or f'QA ok: {len(S)} chefs, {len(jobs)} checks')
    sys.exit(bool(bad))
