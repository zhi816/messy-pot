"""Checks both rooms of every level with two screens, with the measures of qa_shops.py: once with the camera close (front counters touch the bar at the bottom) and once further away.

    python3 qa_zones.py out/late [4-5,4-6]
"""
import json, multiprocessing, os, sys
import qa_shops


def jobs(out, only):
    for f in sorted(os.listdir(out)):
        if not f.endswith('.json') or (only and f[:-5] not in only):
            continue
        for key, i in json.load(open(os.path.join(out, f)))['shops'].items():
            rows, (W, H) = i['map'], i['cells']
            for k, z in enumerate(i['zones']):
                x, y, w, h = z['rect']
                own = [x, y, w, h] if k else ([x, y, w, h + 3] if h < H else [x, y, w + 3, h])                    # the first room shows some of the second one behind the bar
                more = []
                if k:                                                                                          # one step through every doorway
                    more = [[c, y - 1] for c in range(W) if rows[y][c] in '.,' and rows[y - 1][c] in '.,'] if y else [[x - 1, r] for r in range(H) if rows[r][x] in '.,' and rows[r][x - 1] in '.,']
                zone = dict(rect=z['rect'], own=own, gates=z['gates'], more=more, stands=bool(k and i.get('stands')))
                for lite in (True, False):
                    p = os.path.join(out, f'{key}{"-lite" if lite else ""}.glb')
                    if os.path.exists(p) and not (os.environ.get('FAST') and not lite):
                        yield p, z['node'][5:], dict(map=rows, waist=z['waist'], door=i['door'] if i['door'] and i['door']['zone'] == k else None, zone=zone), lite


if __name__ == '__main__':
    todo = list(jobs(sys.argv[1] if len(sys.argv) > 1 else 'out/late', sys.argv[2].split(',') if len(sys.argv) > 2 and sys.argv[2] else None))
    with multiprocessing.get_context('fork').Pool(min(len(todo), os.cpu_count() or 1)) as p:
        res = p.map(qa_shops.check, todo, 1)
    for line, _ in res:
        print(line)
    print('QA', 'OK' if not sum(b for _, b in res) else f'{sum(b for _, b in res)} PROBLEMS')
