"""問題 43：幫每一關提座位圖。只輸出提案，不改關卡檔。
用專案自己的地圖檢查（docs/levels/tools/levels.py 的 check）把關：兩條路、椅子不相黏、
靠牆座位不過半、桌型坐得下幾位、泡泡不互相蓋、手機上一格夠大。

用法：python3 -I tools/crew/seats.py <輸出.json>
"""
import copy, json, os, pathlib, random, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'docs/levels/tools'))
import levels as L  # noqa: E402

N4 = ((0, -1), (1, 0), (0, 1), (-1, 0))
NEW_KINDS = {'corner-pizza': ['square', 'booth'], 'alley-diner': ['round'], 'bay-buffet': ['cafe']}
# 重排時可以用的大一點的桌子
WIDE_KINDS = {'corner-pizza': ['long'], 'alley-diner': ['banquet'], 'bay-buffet': ['banquet', 'long']}
RESTARTS = 8
# 每一關最多找多久（秒）
BUDGET = 200
# 同時最多幾位客人：4 人時 5 位、大桌 6 位
TOGETHER = 6

_all_bubbles = L._bubbles


def _some_bubbles(sc, v, seats, wide, door=None, plates=(), tops={}):
    """原本的檢查要「每個座位同時有客人」也不重疊。同時最多 TOGETHER 位，
    所以只查每個座位和離它最近的幾個一起出現（最擠的情況）。"""
    if len(seats) <= TOGETHER:
        return _all_bubbles(sc, v, seats, wide, door, plates, tops)
    seen = set()
    for s in seats:
        near = tuple(sorted(sorted(seats, key=lambda o: (o[0] - s[0]) ** 2 + (o[1] - s[1]) ** 2)[:TOGETHER]))
        if near in seen:
            continue
        seen.add(near)
        got, bad = _all_bubbles(sc, v, list(near), wide, door, plates, tops)
        if got is None:
            return got, bad
    return [None] * len(seats), []


L._bubbles = _some_bubbles
# 找的時候泡泡少回溯一點（放不下就早點放棄）；成品用原本的次數再查一次
FULL_TRIES, L.B_TRIES = L.B_TRIES, 4000


def passes(lv):
    growing = lv.get('_rearrange')
    skip = (lambda e: '座位太少' in e or '靠牆的座位' in e) if growing else (lambda e: False)
    L._bubbles = lambda sc, v, seats, *a, **k: ([None] * len(seats), [])
    try:
        if [e for e in L.check(lv) if not skip(e)]:
            return False
    finally:
        L._bubbles = _some_bubbles
    return not [e for e in L.check(lv) if not skip(e)]


def target(lv):
    """前面的關約 8 個，兩個畫面的大店 10 到 12 個（宇 12-26 的起始想法）"""
    if len(lv.get('screens', [])) < 2:
        return 8
    return 12 if lv['index'] >= 6 else 10


def at(g, x, y):
    return g[y][x] if 0 <= y < len(g) and 0 <= x < len(g[0]) else '#'


def put(lv, x, y, c):
    row = lv['grid'][y]
    lv['grid'][y] = row[:x] + c + row[x + 1:]


def chairs(lv):
    return [(x, y) for y, r in enumerate(lv['grid']) for x, c in enumerate(r) if c == 'h']


def cells_of(t):
    (x, y), (w, h) = t['at'], t['size']
    return [(x + i, y + j) for i in range(w) for j in range(h)]


def seated(lv, t):
    cs = set(cells_of(t))
    return [c for c in chairs(lv) if any((c[0] + dx, c[1] + dy) in cs for dx, dy in N4)]


def far(lv, p):
    return min((abs(p[0] - x) + abs(p[1] - y) for x, y in chairs(lv)), default=9)


def on_edge(lv, p):
    g = lv['grid']
    return any(x in (0, len(g[0]) - 1) or y in (0, len(g) - 1) for x, y in ((p[0] + dx, p[1] + dy) for dx, dy in N4))


def moves(lv, left, rng):
    """下一步可以做的事：在舊桌子旁加一張椅子，或放一張新小桌帶一到兩張椅子"""
    g = lv['grid']
    out = []
    for i, t in enumerate(lv['tables']):
        kind = L.KINDS[t['kind']]
        if len(seated(lv, t)) >= kind['seats'][1] or t['kind'] in ('booth', 'bar'):
            continue
        for cx, cy in cells_of(t):
            for dx, dy in N4:
                p = (cx + dx, cy + dy)
                if at(g, *p) == ',':
                    out.append((far(lv, p) + rng.random(), [p], None))
    for kind in NEW_KINDS.get(lv.get('venue', 'alley-diner'), []):
        for y, row in enumerate(g):
            for x, c in enumerate(row):
                # 桌子不貼著最外側
                if c != ',' or on_edge(lv, (x, y)):
                    continue
                near = [(x + dx, y + dy) for dx, dy in N4]
                if any(at(g, *n) in 'th' for n in near):
                    continue
                free = [n for n in near if at(g, *n) == ',']
                pairs = [[a, b] for i, a in enumerate(free) for b in free[i + 1:] if a[0] == b[0] or a[1] == b[1]]
                for seats in (pairs if left > 1 else [[n] for n in free]):
                    out.append((min(far(lv, s) for s in seats) + 0.6 + rng.random(), seats, {'kind': kind, 'at': [x, y], 'size': [1, 1]}))
    if lv.get('_rearrange'):
        for kind in WIDE_KINDS.get(lv.get('venue', 'alley-diner'), []):
            k = L.KINDS[kind]
            for w0, h0 in k['sizes']:
                for w, h in {(w0, h0), (h0, w0)}:
                    if w * h > 4:
                        continue
                    for y, row in enumerate(g):
                        for x in range(len(row)):
                            cells = [(x + i, y + j) for i in range(w) for j in range(h)]
                            if any(at(g, *c) != ',' or on_edge(lv, c) for c in cells):
                                continue
                            near = sorted({(c[0] + dx, c[1] + dy) for c in cells for dx, dy in N4} - set(cells))
                            if any(at(g, *n) in 'th' for n in near):
                                continue
                            free = [n for n in near if at(g, *n) == ',']
                            rng.shuffle(free)
                            seats = []
                            for n in free:
                                if all(abs(n[0] - o[0]) + abs(n[1] - o[1]) > 1 for o in seats):
                                    seats.append(n)
                            seats = seats[:min(k['seats'][1], max(left, k['seats'][0]))]
                            if len(seats) < k['seats'][0]:
                                continue
                            table = {'kind': kind, 'at': [x, y], 'size': [w, h]}
                            out.append((len(seats) * 1.2 + rng.random() * 2, seats, table))
    out.sort(key=lambda m: -m[0])
    return out


def cleared(lv):
    """把客人區的小桌和椅子清掉重排。整桌客人用的大桌留著（桌號跟著改）"""
    lv = copy.deepcopy(lv)
    keep = {p['table'] for p in lv.get('party', [])}
    old = lv['tables']
    stay = []
    index = {}
    for i, t in enumerate(old):
        if i in keep or t['kind'] == 'bar':
            index[i] = len(stay)
            stay.append(t)
    held = {c for t in stay for c in seated(lv, t)}
    for c in chairs(lv):
        if c not in held:
            put(lv, *c, ',')
    for i, t in enumerate(old):
        if i not in index:
            for c in cells_of(t):
                put(lv, *c, ',')
    lv['tables'] = stay
    for p in lv.get('party', []):
        p['table'] = index[p['table']]
    lv['_rearrange'] = True
    return lv


def fill(base, want, rng, until):
    lv = copy.deepcopy(base)
    while len(chairs(lv)) < want and time.time() < until:
        for _, seats, table in moves(lv, want - len(chairs(lv)), rng):
            nxt = copy.deepcopy(lv)
            for p in seats:
                put(nxt, *p, 'h')
            if table:
                put(nxt, *table['at'], 't')
                nxt['tables'].append(dict(table))
            if time.time() > until:
                return lv
            if passes(nxt):
                lv = nxt
                break
        else:
            break
    return lv


def shift(lv, axis, start):
    """座標 >= start 的東西往後移一格"""
    def move(p):
        q = list(p)
        if q[axis] >= start:
            q[axis] += 1
        return q
    for t in lv['tables']:
        t['at'] = move(t['at'])
    for k in ('spawns', 'doors', 'lane', 'stand'):
        if k in lv:
            lv[k] = [move(p) for p in lv[k]]
    for z in lv.get('zones', []):
        z['cell'] = move(z['cell'])
    if lv.get('change', {}).get('opens'):
        lv['change']['opens'] = [move(p) for p in lv['change']['opens']]
    if 'screens' in lv:
        out = []
        for r in lv['screens']:
            r = list(r)
            if r[axis] >= start:
                r[axis] += 1
            elif r[axis] + r[axis + 2] >= start:
                r[axis + 2] += 1
            out.append(r)
        lv['screens'] = out


def back_row(base):
    """客人區多一排（大門那一排下面）"""
    lv = copy.deepcopy(base)
    g = lv['grid']
    row = ''.join(',' if c in ',th' else '.' if c == '.' else '#' for c in g[1])
    shift(lv, 1, 1)
    lv['grid'] = [g[0], row, *g[1:]]
    lv['size'] = [len(g[0]), len(g) + 1]
    return lv


def side_column(base):
    """右牆裡面多一欄"""
    lv = copy.deepcopy(base)
    g = lv['grid']
    w = len(g[0])
    shift(lv, 0, w - 1)
    lv['grid'] = [r[:w - 1] + (',' if r[w - 2] in ',th' else '#') + r[w - 1] for r in g]
    lv['size'] = [w + 1, len(g)]
    return lv


VARIANTS = [
    ('原地加', lambda lv: lv),
    ('重排桌椅', cleared),
    ('客人區多一排再加', back_row),
    ('客人區多一排並重排', lambda lv: cleared(back_row(lv))),
    ('客人區多一欄並重排', lambda lv: cleared(side_column(lv))),
]


def propose(lv):
    want = target(lv)
    best = None
    start = time.time()
    for v, (how, grow) in enumerate(VARIANTS):
        # 剩下的時間平分給剩下的做法
        until = time.time() + max(10, start + BUDGET - time.time()) / (len(VARIANTS) - v)
        base = grow(lv)
        probe = copy.deepcopy(base)
        errors = [e for e in L.check(probe) if not ('座位太少' in e or '靠牆的座位' in e)]
        if errors:
            continue
        for seed in range(RESTARTS):
            if time.time() > until:
                break
            got = fill(base, want, random.Random(seed), until)
            n = len(chairs(got))
            got.pop('_rearrange', None)
            L.B_TRIES, quick = FULL_TRIES, L.B_TRIES
            ok = not L.check(got)
            L.B_TRIES = quick
            if ok and (best is None or n > best[0]):
                best = (n, how, got)
            if n >= want:
                return want, best
    return want, best


def any_together(lv):
    """提案的成品再抽查 300 組「任意幾位同時出現」，回傳放不下的比例"""
    views = L._screens_of(lv)
    wide = L._bubble_width(lv)
    door = next((x, y) for y, r in enumerate(lv['grid']) for x, c in enumerate(r) if c == 'E')
    rng = random.Random(1)
    bad = total = 0
    for ox, oy, vw, vh in views:
        here = [(x - ox, y - oy) for x, y in chairs(lv) if ox <= x < ox + vw and oy <= y < oy + vh]
        if len(here) <= TOGETHER:
            continue
        sc = L.SCREENS_SPEC['667×325']
        v = L._fit(sc, vw, vh, [])
        dx, dy = door[0] - ox, door[1] - oy
        (l, t), (r, b) = v['at'](dx - .5, dy, L.DOOR_M), v['at'](dx + .5, dy, 0)
        for _ in range(300):
            total += 1
            got, _why = _all_bubbles(sc, v, rng.sample(here, TOGETHER), wide, (l, max(t, 0), r - l, b - max(t, 0)))
            bad += got is None
    return round(100 * bad / total) if total else 0


def main():
    out = []
    part, parts = map(int, os.environ.get('PART', '0/1').split('/'))
    files = sorted((ROOT / 'docs/levels/data').glob('[0-9]-[0-9].json'))
    files = sorted(files, key=lambda f: json.loads(f.read_text())['service'] not in ('table', 'buffet'))
    for i, f in enumerate(files):
        if i % parts != part:
            continue
        lv = json.loads(f.read_text())
        if lv['service'] not in ('table', 'buffet'):
            out.append({'id': lv['id'], 'seats': None})
            continue
        want, (n, how, got) = propose(lv)
        L.B_TRIES = FULL_TRIES
        assert not L.check(got), lv['id']
        L.B_TRIES = 4000
        out.append({'id': lv['id'], 'target': want, 'before': len(chairs(lv)), 'seats': n, 'how': how,
                    'tables': len(got['tables']) - len(lv['tables']), 'old': lv['grid'], 'level': got,
                    'crowded': any_together(got)})
        print(lv['id'], len(chairs(lv)), '→', n, '/', want, how, '抽查放不下', out[-1]['crowded'], '%', flush=True)
        pathlib.Path(sys.argv[1]).write_text(json.dumps(out, ensure_ascii=False))
    pathlib.Path(sys.argv[1]).write_text(json.dumps(out, ensure_ascii=False))


main()
