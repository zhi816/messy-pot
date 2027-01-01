"""Stand-in food for the sample pictures only: the real models are made elsewhere and replace these.   python3 shop_fillers.py out/fillers.glb"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import sdf
import shop_parts as S
import shop_parts_2 as S2
import shops
from sdf import V
from chef_common import Part, bake_ao, write_glb
from dining import LIGHT, Q, cap, disc, lathe, move, slab, turn

FIVE = [(-.10, -.09), (.10, -.10), (0, .02), (-.11, .11), (.11, .11)]


def many(make, r=1.0, z=0.0, top=None):
    out = [p for i, (x, y) in enumerate(FIVE) for p in move(make(i), turn(i * 1.3), (x * r, y * r, z))]
    return out + (move(make(7), turn(.7), (.02, .0, top)) if top else [])


def dough(i):
    return [S.blob('petalB', (0, 0, .050), (.072, .070, .052), 16, 8, low=-.9, mix=lambda v: np.clip(.22 - v[:, 2] * 2, 0, .3))]


def tomato(i):
    return [S.blob('red', (0, 0, .055), (.066, .066, .056), 16, 8, low=-.9, mix=0)] + S.tuft(5, .036, .012, 'leaf', i, .5, (0, 0, .108), .6)


def cheese(i):
    return [S.blob('trim', (0, 0, .050), (.064, .064, .052), 16, 8, low=-.9, mix=.05), S.blob('trim', (0, 0, .106), (.022, .022, .018), 10, 5, low=-.9, mix=.3)]


def potato(i):
    return [S.blob('rope', (0, 0, .050), (.082, .058, .050), 16, 8, low=-.9, lump=.06, seed=i, mix=.35)]


def drum(i, cooked=False):
    c = ('crisp', 0) if cooked else ('petalA', .1)
    p = [S.blob(c[0], (0, 0, 0), (.062, .050, .046), 14, 8, low=-1, lump=.10 if cooked else .02, seed=i, mix=c[1]), S.blob(c[0], (.055, 0, 0), (.040, .026, .024), 10, 6, low=-1, mix=c[1])]
    from dining import post
    return move(p + [post('trim', (.075, 0, 0), (.128, 0, 0), .011, .010, 8, k=2), S.blob('trim', (.130, .008, 0), (.013, .013, .013), 8, 5, low=-1, mix=0), S.blob('trim', (.130, -.008, 0), (.013, .013, .013), 8, 5, low=-1, mix=0)], t=(-.02, 0, .046))


def pizza(raw=False):
    r = .200
    rim = lathe('petalB' if raw else 'crisp', [(r - .050, .012), (r - .040, .024), (r - .020, .030), (r - .004, .022), (r, .012), (r - .010, 0)], 44, mix=0)
    out = [rim, cap('red', np.c_[disc(r - .034, 44)(0)[0], np.full(44, .017)], mix=.0), cap('gold' if not raw else 'trim', np.c_[disc(r - .052, 44, wave=.04, waves=9)(0)[0], np.full(44, .0185)], centre=(0, 0, .021), mix=.05)]
    for i in range(6):
        a = i * math.tau / 6 + .3
        out += slab('red', disc(.028, 16, (math.cos(a) * .092, math.sin(a) * .092)), .018, .0245, .003, mix=.12)
    for i in range(5):
        a = i * math.tau / 5
        out += S.tuft(3, .024, .008, 'leaf', a, .9, (math.cos(a) * .045, math.sin(a) * .045, .022), .8)
    return out


def fries():
    from dining import rect
    rng, out = np.random.default_rng(2), []
    for i in range(120):
        L, w = rng.uniform(.075, .125), .0165
        k = 1 - (i / 120) ** 1.4
        x, y = rng.uniform(-.185, .185) * (.55 + .45 * k), rng.uniform(-.105, .105) * (.55 + .45 * k)
        p = slab('gold', rect(L, w, .003, 1), -w / 2, w / 2, .003, .003, mix=rng.uniform(0, .5))
        out += move(p, sdf.rot((0, 0, 1), rng.uniform(0, math.pi)) @ sdf.rot((0, 1, 0), rng.uniform(-.35, .35)), (x, y, .016 + .075 * (i / 120) * (1 - (x / .23) ** 2) * (1 - (y / .15) ** 2)))
    return out


def chicken():
    out = []
    for i, (x, y, z, a) in enumerate([(-.15, -.05, 0, 20), (0, -.06, 0, 200), (.14, -.05, 0, 340), (-.10, .07, 0, 150), (.05, .07, 0, 30), (.17, .06, 0, 250), (-.06, 0, .06, 80), (.09, .01, .06, 300)]):
        out += move(drum(i, True), turn(math.radians(a)) @ sdf.rot((0, 1, 0), -.12), (x, y, z + .004))
    return out


def shrimp(i=0, cooked=False, s=1.0):
    """a curled prawn, raw or in crumbs"""
    c = ('crisp', .0) if cooked else ('petalA', .25)
    n, k = Q(11, 7), Q(10, 7)
    t = np.linspace(-.5, 3.6, n)
    r = np.interp(t, (-.5, .3, 1.6, 3.0, 3.6), (.016, .030, .028, .016, .010))
    p = np.stack([np.cos(t) * .046, np.sin(t) * .046, t * 0 + .030], 1)
    from chef_body import sweep
    v, f, m = sweep(p, np.repeat(V(0, 0, 1)[None], n, 0), r, r, k)
    from dining import P_
    out = [P_(c[0], v, f, m, np.full(len(v), c[1]))]
    e = p[-1]
    out += [S.blob('red' if not cooked else 'petalC', e + V(-.014, .010 * q - .012, -.006), (.018, .008, .006), 8, 4, low=-1, mix=.1) for q in (-1, 1)]
    return move(out, turn(i * 1.9), (0, 0, 0))


def shrimps():
    out = []
    for i, (x, y, z) in enumerate([(-.14, -.05, 0), (-.02, -.06, 0), (.12, -.04, 0), (-.08, .06, 0), (.05, .06, 0), (.16, .06, 0), (-.06, 0, .045), (.09, .01, .045)]):
        out += move(shrimp(i, True), t=(x, y, z + .004))
    return out


def salad():
    """tomato and mozzarella slices in turns, a leaf on top"""
    out = [lathe('trim', [(0, .006), (.120, .006), (.165, .022), (.170, .018), (.120, 0)], 36, mix=.05)]
    for i in range(7):
        a = i * math.tau / 7
        out += move(slab(('red', 'trim')[i % 2] if i < 6 else 'red', disc(.046, 18), 0, .014, .004, mix=.05), turn(a) @ sdf.rot((0, 1, 0), -.42), (math.cos(a) * .070, math.sin(a) * .070, .020))
    return out + S.tuft(6, .060, .020, 'leaf', 1, .5, (0, 0, .034), .6)


ITEMS = dict(fill_shrimp=lambda: many(lambda i: shrimp(i), .9, top=.045), fill_shrimp_fried=shrimps, fill_salad=salad, fill_cola=lambda: S2.cup(.115, .040), fill_plates=lambda: S.plates(9, .115), fill_plates_few=lambda: S.plates(4, .100), fill_dough=lambda: many(dough, top=.075), fill_tomato=lambda: many(tomato, top=.080), fill_cheese=lambda: many(cheese, .95, top=.075), fill_potato=lambda: many(potato, 1.0, top=.070), fill_drum=lambda: many(drum, .8, top=.06),
             fill_pizza=pizza, fill_pizza_raw=lambda: pizza(True), fill_fries=fries, fill_chicken=chicken)
if __name__ == '__main__':
    done = []
    for name, make in ITEMS.items():
        LIGHT[0] = False
        ps = make()
        bake_ao(ps, ps, 64, .12)
        for p in ps:
            p.color = np.stack([.3 + .7 * np.clip(p.ao, 0, 1), np.full(len(p.v), shops.SLOTS.index(p.slot) / 63), p.mix], 1)
        v, f, n, c = shops.weld(ps)
        q = Part(name, 'body', 'shop', 'shop', '', v, f, n)
        q.color, q.extras = c, dict(item=name)
        done.append(q); print(name, len(f))
    write_glb(sys.argv[1] if len(sys.argv) > 1 else 'out/fillers.glb', done)
