"""Standalone builder & QA verifier for crew-0151 5 rebuilt shops: 4-2, 4-5, 4-6 (13x16), 5-2, 5-3.
Builds ONLY standalone assets/glb/shops/{4-2,4-5,4-6,5-2,5-3}-lite.glb and .json (never modifies shared shops*.glb / shops.json).
Runs single-threaded (macOS-safe with bpy), checks verbatim map parity vs muse/crew-0151, qa_shops, and two_ways routes.

    python3 art/blender/build_crew_0151.py [outDir]
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../preview'))

import qa_shops
import shops as SH
import shops_2 as S2
import shops_9 as S9
from chef_common import Part, write_glb
from shop_zones import one as build_zone
from shops_late import LEVELS
from two_ways import beside, tables, ways

SINGLE = {
    '4-2': S2.shop_4_2,
    '5-2': S2.shop_5_2,
    '5-3': S9.shop_5_3,
}
TWO = ('4-5', '4-6', '5-5', '5-6')


def build_single(sid, make, out_dir, fine=False):
    info = None
    for lite in ((True,) if not fine else (False, True)):
        s, res = SH.build(make, lite)
        parts, n = [], {}
        for part, (v, f, nn, c) in res.items():
            p = Part(f'shop_{sid}{part}', 'body', 'shop', 'shop', '', v, f, nn)
            p.color, p.extras = c, dict(item=p.name)
            parts.append(p)
            n[part[1:] or 'inside'] = len(f)
        if info is None:
            info = dict(
                venue=s.venue,
                map=s.rows,
                places=s.places,
                palette=s.palette,
                hall=getattr(s, 'hall', {}),
                cells=[s.W, s.H],
                floor=s.floor,
                door=s.door,
                waist=s.waist,
            )
        info['light' if lite else 'tris'] = n
        write_glb(os.path.join(out_dir, f'{sid}{"-lite" if lite else ""}.glb'), parts)
        print(sid, 'light' if lite else 'fine', n, sum(n.values()), flush=True)
    meta = dict(
        slots=SH.SLOTS,
        palette=SH.PAL,
        blend=SH.BLEND,
        gloss=SH.GLOSS,
        venues={info['venue']: SH.VENUES.get(info['venue'], {})},
        shops={sid: info},
    )
    with open(os.path.join(out_dir, f'{sid}.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return info


def build_two(sid, out_dir, fine=False):
    cfg = LEVELS[sid]
    info = None
    for lite in ((True,) if not fine else (False, True)):
        parts = []
        for idx in range(2):
            zone, shop, res = build_zone((cfg['zones'][idx], lite))
            n = {}
            for part, (v, f, nn, c) in res.items():
                p = Part(zone['node'] + part, 'body', 'shop', 'shop', '', v, f, nn)
                p.color, p.extras = c, dict(item=p.name)
                parts.append(p)
                n[part[1:] or 'inside'] = len(f)
            if info is None:
                info = {
                    **shop,
                    'door': cfg['door'],
                    'places': cfg['places'],
                    'stands': cfg.get('stands', False),
                    'zones': [None, None],
                }
            z = info['zones'][idx] or zone
            z['light' if lite else 'tris'] = n
            info['zones'][idx] = z
            print(zone['node'], 'light' if lite else 'fine', n, sum(n.values()), flush=True)
        write_glb(os.path.join(out_dir, f'{sid}{"-lite" if lite else ""}.glb'), parts)
    meta = dict(
        slots=SH.SLOTS,
        palette=SH.PAL,
        blend=SH.BLEND,
        gloss=SH.GLOSS,
        venues={info['venue']: SH.VENUES.get(info['venue'], {})},
        shops={sid: info},
    )
    with open(os.path.join(out_dir, f'{sid}.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return info


def qa_all(out_dir, sids, fine=False):
    problems = 0
    for sid in sids:
        meta = json.load(open(os.path.join(out_dir, f'{sid}.json')))['shops'][sid]
        rows, (W_, H_) = meta['map'], meta['cells']
        if 'zones' in meta:
            for k, z in enumerate(meta['zones']):
                x, y, w, h = z['rect']
                own = [x, y, w, h] if k else ([x, y, w, h + 3] if h < H_ else [x, y, w + 3, h])
                more = []
                if k:
                    more = [[c, y - 1] for c in range(W_) if rows[y][c] in '.,' and rows[y - 1][c] in '.,'] if y else [[x - 1, r] for r in range(H_) if rows[r][x] in '.,' and rows[r][x - 1] in '.,']
                zone = dict(rect=z['rect'], own=own, gates=z['gates'], more=more, stands=bool(k and meta.get('stands')))
                for lite in ((True,) if not fine else (True, False)):
                    p = os.path.join(out_dir, f'{sid}{"-lite" if lite else ""}.glb')
                    if os.path.exists(p):
                        line, bad = qa_shops.check((p, z['node'][5:], dict(map=rows, waist=z['waist'], door=meta['door'] if meta['door'] and meta['door']['zone'] == k else None, zone=zone), lite))
                        print(line, flush=True)
                        problems += bad
        else:
            zone = dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=False)
            for lite in ((True,) if not fine else (True, False)):
                p = os.path.join(out_dir, f'{sid}{"-lite" if lite else ""}.glb')
                if os.path.exists(p):
                    line, bad = qa_shops.check((p, sid, dict(map=rows, waist=meta['waist'], door=meta['door'], zone=zone), lite))
                    print(line, flush=True)
                    problems += bad
    print('QA', 'OK' if not problems else f'{problems} PROBLEMS', flush=True)
    return problems


def check_routes(out_dir, sids):
    bad = 0
    for sid in sids:
        s = json.load(open(os.path.join(out_dir, f'{sid}.json')))['shops'][sid]
        rows = s['map']
        W_, H_ = len(rows[0]), len(rows)
        seats = lambda t: [(x + i, y + j) for x, y in t for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= y + j < H_ and 0 <= x + i < W_ and rows[y + j][x + i] == 'h']
        first = beside(rows, [tuple(s['door']['cell'])])
        start = {n for c in first for n in beside(rows, [c])}
        stoves = beside(rows, [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c in 'OFGKS'])
        tbls = tables(rows)
        ok_n = 0
        total = 0
        for src_name, src in (('door', start), ('stove', stoves)):
            for t in tbls:
                total += 1
                ws = ways(rows, src, beside(rows, seats(t)))
                if len(ws) == 2:
                    ok_n += 1
                else:
                    print(f'ROUTE WARN {sid} {src_name}->{t}: only {len(ws)} ways', flush=True)
                    bad += 1
        print(f'{sid} routes {ok_n}/{total} {"all have two ways" if ok_n == total else "SOME SINGLE"}', flush=True)
    return bad


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'crew-0151')
    os.makedirs(out, exist_ok=True)
    only = os.environ['SHOPS'].split(',') if os.environ.get('SHOPS') else ['4-2', '4-5', '4-6', '5-2', '5-3', '5-5', '5-6']
    fine = bool(os.environ.get('FINE'))
    for sid in only:
        if sid in SINGLE:
            build_single(sid, SINGLE[sid], out, fine=fine)
        elif sid in TWO:
            build_two(sid, out, fine=fine)
    rc = 0
    if os.environ.get('QA'):
        rc |= 1 if qa_all(out, only, fine=fine) else 0
        check_routes(out, only)
    sys.exit(rc)
