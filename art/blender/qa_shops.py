"""Checks every shop against its map.   python3 qa_shops.py out

  room     nothing solid where a guest or cook can walk (their feet, r = .3 of a cell, also when they cut a corner), nothing at head height too near
  street   nothing from outside comes through a wall
  sight    from the game's camera on four phones: how much of a person is hidden by the building, at every place one can stand or sit
  holes    rays through the whole picture: every one ends on the front of something, never on a back or in the void
  flicker  no two colours in the same place
  budget   triangles of the light version
"""
import json, math, multiprocessing, os, struct, sys
import numpy as np
import bpy  # noqa: F401  (brings mathutils along)
from mathutils import Vector
from mathutils.bvhtree import BVHTree

T, FEET, HAIR, TALL = .75, .30 * .75, .36, 1.12       # one cell; how far a body reaches; half the widest head; the tallest hat
PHONES = [(667, 375), (667, 325), (852, 393), (932, 430)]
LIMIT = 14500


def read(path):
    """a plain, uncompressed glb -> {node: (points, triangles, slots)}, z up"""
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    g, d = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]
        t = {5126: np.float32, 5125: np.uint32, 5121: np.uint8}[a['componentType']]
        return np.frombuffer(d, t, a['count'] * {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']], v['byteOffset']).reshape(a['count'], -1)
    out = {}
    for q in g['nodes']:
        p = g['meshes'][q['mesh']]['primitives'][0]
        v = acc(p['attributes']['POSITION']).astype(float)
        out[q['name']] = (np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1), acc(p['indices']).reshape(-1, 3).astype(int), np.round(acc(p['attributes']['COLOR_0'])[:, 1] / 255 * 63).astype(int))
    return out


def eye(w, h, cols, rows, snug=False, stands=False):
    """view.ts of the game: distance of the camera and how far the picture is shifted. snug = the front of the front counters may sink behind the bar at the bottom; stands = guests wait in front of the shop"""
    P, u = math.radians(50), min(h / 375, 1.6)
    low = h < 350
    gap, wall = (3 if low else 5 * u), ((0 if rows > 6 else .62) if low else .42 if rows > 7 else .95) if stands else (.62 if low else .95)
    f, S, C = h / 2 / math.tan(math.radians(15)), math.sin(P), math.cos(P)
    hx, hz = cols * T / 2, rows * T / 2
    pts = np.array([(x, y, z) for x in (-hx, hx) for y, z in ((0, hz), (.52, hz), (0, -hz), (.52, -hz), (wall, -hz - .29)) if not snug or y > 0 or z < 0] + ([(x, y, hz + T / 2) for x in (-hx, hx) for y in (.90, .42)] if stands else []))

    def box(d):
        dy, dz = pts[:, 1] - d * S, pts[:, 2] - d * C
        k = f / (-dy * S - dz * C)
        X, Y = w / 2 + k * pts[:, 0], h / 2 - k * (dy * C - dz * S)
        return X.min(), X.max(), Y.min(), Y.max()
    a, b = 4., 200.
    fw, fh, top = w - 10 * u, h - 2 * gap - max(48 * u, 44), gap
    for _ in range(40):
        m = (a + b) / 2; r = box(m)
        a, b = (a, m) if r[1] - r[0] <= fw and r[3] - r[2] <= fh else (m, b)
    r = box(b)
    return b, f, (5 * u + fw / 2 - (r[0] + r[1]) / 2, top + fh / 2 - (r[2] + r[3]) / 2)


def disc_grow(m, r):
    """grow a picture of yes / no by a round brush"""
    out, k = m.copy(), int(math.ceil(r))
    for i in range(-k, k + 1):
        for j in range(-k, k + 1):
            if i * i + j * j <= r * r:
                out |= np.roll(np.roll(m, i, 0), j, 1)
    return out


def check(job):
    """one shop, or one room of a level with two screens: then info['zone'] holds its name, its rectangle on the map and the doorways to the other room"""
    path, key, info, lite = job
    N = read(path)
    rows = info['map']; H, W = len(rows), len(rows[0])
    zone = info.get('zone') or dict(rect=[0, 0, W, H], own=[0, 0, W, H], gates=[], more=[])
    zx, zz, zw, zh = zone['rect']; ox, oy = (zx + zw / 2 - W / 2) * T, (H / 2 - zz - zh / 2) * T
    ours = lambda c, r: zone['own'][0] <= c < zone['own'][0] + zone['own'][2] and zone['own'][1] <= r < zone['own'][1] + zone['own'][3]
    views = [False] if 'zone' not in info else [True, False]
    say, bad = [], 0
    I_, J_ = N[f'shop_{key}'], N[f'shop_{key}_walls']
    V_, F_, S_ = np.vstack([I_[0], J_[0]]), np.vstack([I_[1], J_[1] + len(I_[0])]), np.concatenate([I_[2], J_[2]])
    xy = lambda c, r: ((c - W / 2) * T, (H / 2 - r) * T)
    # ---------------- room
    K, pad = 32, 1
    walk = np.zeros(((H + 2 * pad) * K, (W + 2 * pad) * K), bool)
    for r in range(H):
        for c in range(W):
            if rows[r][c] in '.,E' and ours(c, r) or [c, r] in zone['more']:
                walk[(r + pad) * K:(r + pad + 1) * K, (c + pad) * K:(c + pad + 1) * K] = True
    middle = ~disc_grow(~walk, .30 * K)                                        # where the middle of a body can be
    feet = disc_grow(middle, .30 * K - 1.2)
    tri = V_[F_]
    n = np.clip(np.ceil(np.linalg.norm(tri - np.roll(tri, 1, 1), axis=2).max(1) / .05), 1, 60).astype(int)
    pts = []
    for q in np.unique(n):
        a, b = np.meshgrid(np.arange(q + 1), np.arange(q + 1)); ok = a + b <= q
        w = np.stack([a[ok], b[ok], q - a[ok] - b[ok]], 1) / q
        pts.append(np.einsum('kj,ijd->ikd', w, tri[n == q]).reshape(-1, 3))
    pts = np.vstack(pts)
    at = lambda p: (np.clip(((H / 2 - p[:, 1] / T + pad) * K).astype(int), 0, walk.shape[0] - 1), np.clip(((p[:, 0] / T + W / 2 + pad) * K).astype(int), 0, walk.shape[1] - 1))
    # the edge of a top may lean over the feet by up to 4.5 cm: a top starts above the hips
    f1, f2 = feet, ~disc_grow(~feet, .06 * K)
    low = (pts[:, 2] > .02) & (pts[:, 2] < TALL)
    top = low & (pts[:, 2] > .40) & (pts[:, 2] < .53)
    # where a counter steps from one cell to the next, its waist may lean 6.5 cm further into the hollow corner on both sides
    waist = np.zeros(len(pts), bool)
    for x, z in info.get('waist', []):
        waist |= np.hypot(pts[:, 0] - xy(x, z)[0], pts[:, 1] - xy(x, z)[1]) < .62 * T
    f3 = ~disc_grow(~feet, (.06 + .065 / T) * K)
    hit = pts[(low & ~top) & (f1[at(pts)] & ~waist | f3[at(pts)])]
    hit2 = pts[top & (f2[at(pts)] & ~waist | f3[at(pts)])]
    if len(hit) + len(hit2):
        bad += 1; q = np.vstack([hit, hit2]); say.append(f'ROOM  {len(q)} points in the way, e.g. ' + ', '.join(f'({p[0] / T + W / 2:.2f}, {H / 2 - p[1] / T:.2f}) h {p[2]:.2f}' for p in q[:: max(len(q) // 4, 1)][:4]))
    else:
        say.append('room ok')
    o = N[f'shop_{key}_out'][0]; cx, cz = o[:, 0] / T + W / 2, H / 2 - o[:, 1] / T                # nothing from the street may come through a wall
    ch = np.array([list(r) for r in rows])[np.clip(cz.astype(int), 0, H - 1), np.clip(cx.astype(int), 0, W - 1)]
    if 'zone' in info:
        ch = np.where((cz >= zone['own'][1]) & (cz < zone['own'][1] + zone['own'][3]) & (cx >= zone['own'][0]) & (cx < zone['own'][0] + zone['own'][2]), ch, '#')
    m = (o[:, 2] > .005) & (cx > .02) & (cx < W - .02) & (cz > .02) & (cz < H) & ~np.isin(ch, ['#', 'E'])
    if 'zone' in info and zone['rect'][0] + zone['rect'][2] < W or 'zone' in info and zone['rect'][0] > 0:         # rooms side by side: the roof of the next room lies over that room, higher than its walls
        m &= ~((o[:, 2] > 1.9) & ((cx < zone['rect'][0]) | (cx > zone['rect'][0] + zone['rect'][2])))
    if m.any():
        bad += 1; q = o[m]; say.append(f'STREET {m.sum()} points of the outside are in the room, e.g. ({cx[m][0]:.2f}, {cz[m][0]:.2f}) h {q[0, 2]:.2f}')
    dc, side = info['door']['cell'] if info['door'] else (-99, -99), info['door'].get('yaw', 0) if info['door'] else 0; left = side == 90
    dx, dy = xy(dc[0] + .5, dc[1] + .5)
    gate = (np.abs(pts[:, 1] - dy) < .62) & (pts[:, 0] < -(W / 2 - .45) * T if left else pts[:, 0] > (W / 2 - .45) * T) if side else (np.abs(pts[:, 0] - dx) < .62) & (pts[:, 1] > (H / 2 - .45) * T)      # the doorway has its own measure
    for a, b, c, d in zone['gates']:
        gate |= (pts[:, 0] / T + W / 2 > a) & (pts[:, 0] / T + W / 2 < c) & (H / 2 - pts[:, 1] / T > b) & (H / 2 - pts[:, 1] / T < d)
    head = pts[(pts[:, 2] > .56) & (pts[:, 2] < 1.05) & ~gate]
    m = np.argwhere(middle)[::7]; c = np.stack([(m[:, 1] / K - pad - W / 2) * T, (H / 2 - m[:, 0] / K + pad) * T], 1)
    d, k, i = min((lambda q: (float(q.min()), int(q.min(0).argmin()), int(q.min(1).argmin()) + i))(np.sqrt(((c[i:i + 400, None] - head[None, ::5, :2]) ** 2).sum(2))) for i in range(0, len(c), 400))
    q = head[::5][k]
    say.append(f'nearest thing to a head {d:.2f} m at ({q[0] / T + W / 2:.2f}, {H / 2 - q[1] / T:.2f}) h {q[2]:.2f}')
    if d < HAIR:
        bad += 1; say[-1] = 'HEAD ' + say[-1]
    # ---------------- everything in one tree
    names = [k for k in (f'shop_{key}', f'shop_{key}_walls', f'shop_{key}_out') if k in N]
    vs = np.vstack([N[k][0] for k in names]); off = np.cumsum([0] + [len(N[k][0]) for k in names])
    fs = np.vstack([N[k][1] + o for k, o in zip(names, off)]); slot = np.concatenate([N[k][2] for k in names])
    tree = BVHTree.FromPolygons(vs.tolist(), fs.tolist())
    nn = np.cross(vs[fs[:, 1]] - vs[fs[:, 0]], vs[fs[:, 2]] - vs[fs[:, 0]])
    P = math.radians(50); S, C = math.sin(P), math.cos(P)

    def sees_back(D, e):
        loc, _, i, _ = tree.ray_cast(e, D)
        if loc is None or Vector(nn[i]).dot(D) <= 0:
            return False
        if any(Vector(nn[j]).dot(D) < 0 for _, _, j, _ in tree.find_nearest_range(loc, 2e-4)):
            return False                                                       # two faces back to back
        l2, _, j, _ = tree.ray_cast(loc + D * 1e-5, D, .004)
        return l2 is None or Vector(nn[j]).dot(D) >= 0
    # ---------------- sight
    worst, count, places = 0, 0, [(c + .5, r + .5, rows[r][c]) for r in range(H) for c in range(W) if rows[r][c] in '.,hE' and zx <= c < zx + zw and zz <= r < zz + zh]
    a = np.arange(12) / 12 * math.tau
    body = [(math.cos(q) * R, math.sin(q) * R, z) for q in a for R, z in ((.13, .12), (.16, .30), (.30, .55), (.36, .75), (.26, .92))] + [(0, 0, 1.0), (0, 0, 1.25), (-.12, 0, 1.25), (.12, 0, 1.25), (0, 0, 1.35)]
    for snug, (w, h) in [(a, b) for a in views for b in PHONES]:
        d, f, sh = eye(w, h, zw, zh, snug, zone.get('stands')); e = Vector((ox, oy - d * C, d * S))
        for cx, cz, ch in places:
            x, y = xy(cx, cz); hid = 0
            for bx, by, bz in body:
                p = Vector((x + bx, y + by, bz + (.105 if ch == 'h' else 0)))
                v = p - e; L = v.length
                loc, _, _, far = tree.ray_cast(e, v / L, L - .01)
                if loc is not None and loc.z > .60 and loc.z > 0:              # counters are part of the map, everything taller is ours
                    hid += 1
            count += hid > 0
            if hid / len(body) > worst:
                worst, who = hid / len(body), (cx, cz, w, h)
    if worst > 0:
        bad += 1; say.append(f'SIGHT {count} places partly hidden, worst {worst:.0%} at cell ({who[0]}, {who[1]}) on {who[2]}x{who[3]}')
    else:
        say.append(f'sight ok ({len(places)} places x {len(PHONES) * len(views)} views)')
    # ---------------- holes and flicker
    back, void, near = [], [], []
    rng = np.random.default_rng(1)
    for snug, (w, h) in [(a, b) for a in views for b in PHONES[1:3]]:
        d, f, sh = eye(w, h, zw, zh, snug, zone.get('stands')); e = Vector((ox, oy - d * C, d * S))
        for py in range(1, h, 3):
            for px in range(1, w, 3):
                jx, jy = rng.uniform(-1.4, 1.4, 2)
                u, v = (px + jx - w / 2 - sh[0]) / f, -(py + jy - h / 2 - sh[1]) / f
                D = Vector((u, C + v * S, -S + v * C)); D.normalize()
                loc, _, i, L = tree.ray_cast(e, D)
                if loc is None:                                                # a single ray can slip along the shared edge of two triangles: look at a quarter of a pixel around it
                    fan = [tree.ray_cast(e, Vector((u + q * .25 / f, C + (v + k * .25 / f) * S, -S + (v + k * .25 / f) * C)).normalized())[0] is None for q in np.linspace(-1, 1, 9) for k in np.linspace(-1, 1, 9)]
                    if np.mean(fan) > .03:
                        g = e + D * (-e.z / D.z); void.append((round(g.x / T + W / 2, 2), round(H / 2 - g.y / T, 2), f'{np.mean(fan):.0%}'))
                    continue
                if (abs(loc.y - dy) < .47 and (loc.x < -(W / 2 - .5) * T if left else loc.x > (W / 2 - .5) * T)) if side else (abs(loc.x - dx) < .47 and loc.y > (H / 2 - .5) * T):
                    continue                                                   # the doorway is filled by the door
                if Vector(nn[i]).dot(D) > 0:                                   # a back is skipped by the graphics card: fine when a front lies right behind it, or when it is only the thin edge of a leaf
                    ways = [sees_back(Vector((u + q * .25 / f, C + (v + k * .25 / f) * S, -S + (v + k * .25 / f) * C)).normalized(), e) for q in (-1, 0, 1) for k in (-1, 0, 1)]
                    if sum(ways) < 5:
                        continue
                    back.append((round(loc.x / T + W / 2, 2), round(H / 2 - loc.y / T, 2), round(loc.z, 2), int(slot[fs[i, 0]]))); continue
                l2, _, j, L2 = tree.ray_cast(loc + D * 1e-5, D, .0012)
                if l2 is not None and j != i and Vector(nn[j]).dot(D) < 0 and (l2 - loc).length * abs(D.dot(Vector(nn[i]).normalized())) < 2e-4 and slot[fs[i, 0]] != slot[fs[j, 0]] and abs(Vector(nn[i]).normalized().dot(Vector(nn[j]).normalized())) > .9995:
                    near.append((round(loc.x / T + W / 2, 2), round(H / 2 - loc.y / T, 2), round(loc.z, 2), int(slot[fs[i, 0]]), int(slot[fs[j, 0]])))
    far = [q for q in back if not (-.3 < q[0] < W + .3 and -.3 < q[1] < H + .3)]            # outside: the thin tip of a boat, never more than a pixel
    back = [q for q in back if q not in far] + (far if len(far) > 8 else [])
    for name, q, few in (('HOLES backs', back, 3 * len(views)), ('HOLES void', void, 0), ('FLICKER', near, 0)):      # the back of a leaf or two is no hole
        if len(q) > few:
            bad += 1; say.append(f'{name} {len(q)}: ' + ' '.join(map(str, q[:: max(len(q) // 6, 1)][:7])))
    if len(back) <= 3 * len(views) and not void:
        say.append('no holes')
    if not near:
        say.append('no flicker')
    t = sum(len(q[1]) for k, q in N.items() if k.startswith(f'shop_{key}'))
    if lite and t > LIMIT:
        bad += 1; say.append(f'BUDGET {t} > {LIMIT}')
    return f"{key} {'light' if lite else 'fine '} {t:>6} tris | " + ' | '.join(say), bad


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'out'
    info = json.load(open(os.path.join(out, 'shops.json')))['shops']
    jobs = [(os.path.join(out, f), k, i, l) for f, l in (('shops-lite.glb', True), ('shops.glb', False)) if os.path.exists(os.path.join(out, f)) and not (os.environ.get('FAST') and not l) for k, i in info.items()]
    with multiprocessing.get_context('fork').Pool(min(len(jobs), os.cpu_count() or 1)) as p:
        res = p.map(check, jobs, 1)
    for line, _ in res:
        print(line)
    print('QA', 'OK' if not sum(b for _, b in res) else f'{sum(b for _, b in res)} PROBLEMS')
