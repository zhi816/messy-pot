"""座位排不到目標的關，再「拆一兩張桌子、重新排」多找一輪。

用法：PART=0/3 python3 -I tools/crew/seats_more.py <輸出.json> <seats.py 的結果.json...>
"""
import copy, json, os, pathlib, random, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ns = {'__file__': str(HERE / 'seats.py')}
exec(compile((HERE / 'seats.py').read_text().replace('\nmain()\n', '\n'), 'seats.py', 'exec'), ns)
L, chairs, seated, cells_of, put = (ns[k] for k in ('L', 'chairs', 'seated', 'cells_of', 'put'))
SECONDS = int(os.environ.get('SECONDS_EACH', '240'))


def ruin(lv, rng):
    """拆掉一到三張桌子和它們的椅子（整桌客人的大桌和吧檯不拆）"""
    lv = copy.deepcopy(lv)
    keep = {p['table'] for p in lv.get('party', [])}
    free = [i for i, t in enumerate(lv['tables']) if i not in keep and t['kind'] != 'bar']
    gone = set(rng.sample(free, min(len(free), rng.choice((1, 2, 2, 3)))))
    held = {c for i, t in enumerate(lv['tables']) if i not in gone for c in seated(lv, t)}
    for c in chairs(lv):
        if c not in held:
            put(lv, *c, ',')
    index, stay = {}, []
    for i, t in enumerate(lv['tables']):
        if i in gone:
            for c in cells_of(t):
                put(lv, *c, ',')
        else:
            index[i] = len(stay)
            stay.append(t)
    lv['tables'] = stay
    for p in lv.get('party', []):
        p['table'] = index[p['table']]
    lv['_rearrange'] = True
    return lv


def valid(lv):
    got = copy.deepcopy(lv)
    got.pop('_rearrange', None)
    quick, L.B_TRIES = L.B_TRIES, ns['FULL_TRIES']
    errors = L.check(got)
    L.B_TRIES = quick
    return None if errors else got


def improve(item):
    rng = random.Random(7)
    want = item['target']
    best = now = item['level']
    until = time.time() + SECONDS
    while time.time() < until and len(chairs(best)) < want:
        got = ns['fill'](ruin(now, rng), want, rng, until)
        # 一樣多也換過去，才走得出死角
        if len(chairs(got)) >= len(chairs(now)) - (rng.random() < 0.1):
            ok = valid(got)
            if ok:
                now = ok
                if len(chairs(ok)) > len(chairs(best)):
                    best = ok
    return best


def main():
    out, items = sys.argv[1], []
    for f in sys.argv[2:]:
        items += [s for s in json.loads(pathlib.Path(f).read_text()) if s.get('seats') is not None]
    part, parts = map(int, os.environ.get('PART', '0/1').split('/'))
    short = sorted((s for s in items if s['seats'] < s['target']), key=lambda s: s['id'])
    done = []
    for s in short[part::parts]:
        level = improve(s)
        n = len(chairs(level))
        if n > s['seats']:
            s.update(seats=n, level=level, how=s['how'] + '，再調整', crowded=ns['any_together'](level),
                     tables=len(level['tables']) - len(json.loads((HERE.parents[1] / f"docs/levels/data/{s['id']}.json").read_text())['tables']))
        done.append(s)
        print(s['id'], '→', n, '/', s['target'], flush=True)
        pathlib.Path(out).write_text(json.dumps(done, ensure_ascii=False))


main()
