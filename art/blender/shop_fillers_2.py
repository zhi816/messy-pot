"""More stand-in food for the sample pictures of the levels with two screens; the real models are made elsewhere.   python3 shop_fillers_2.py out/fillers-2.glb"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import sdf
import shop_fillers as F
import shop_parts_4 as S
import shops
from sdf import V
from chef_common import Part, bake_ao, write_glb
from dining import LIGHT, Q, cap, disc, lathe, move, post, rect, rope, slab, turn
many = F.many


def greens(i=0):
    """a small head of leaf cabbage with white stems"""
    out = [S.blob('trim', (0, 0, .020), (.036, .036, .030), 12, 6, low=-.9, mix=.1)]
    return move(out + S.tuft(7, .085, .036, ('leaf', 'leafB')[i % 2], i, .62, (0, 0, .030), .5), t=(0, 0, 0))


def cabbage(i=0):
    return [S.blob(('leafB', 'leaf')[i % 2], (0, 0, .070), (.092, .090, .074), 16, 8, low=-.9, lump=.07, seed=i, mix=.05)] + S.tuft(6, .085, .040, 'leafB', i, .8, (0, 0, .030), .4)


def nest(i=0):
    """dry noodles rolled up"""
    out = []
    for k in range(5):
        n = 14; a = np.arange(n) / n * math.tau; r = .074 - .012 * (k % 3) - .008 * k / 2
        out.append(rope('petalB', np.stack([np.cos(a) * r + .006 * (k % 2), np.sin(a) * r, .016 + k * .014 + .006 * np.sin(a * 3 + k)], 1), np.repeat(V(0, 0, 1)[None], n, 0), .011, 6, True, mix=.10 * (k % 3)))
    return out + [S.blob('petalB', (0, 0, .034), (.045, .045, .030), 10, 5, low=-.5, mix=.3)]


def scallions():
    out = []
    for i in range(9):
        x, y = -.13 + .032 * i, .012 * (-1) ** i
        out += [post('trim', (x, -.15 + y, .040 + .012 * (i % 3)), (x, .0 + y, .040 + .012 * (i % 3)), .013, .012, 8, k=2), post('leaf', (x, .0 + y, .040 + .012 * (i % 3)), (x * 1.15, .155 + y, .048 + .012 * (i % 3)), .012, .007, 8, k=2, mix=.05 * (i % 3))]
    return out + slab('red', rect(.30, .022, .006, 1), .020, .082, .004)


def meat(slot='petalA', fat='trim', n=3):
    out = []
    for i in range(n):
        O = rect(.150, .105, .030, 4)
        p = slab(slot, O, 0, .036, .012, .010, mix=.12 * i) + [cap(fat, np.array([(-.066, .026, .0366), (.066, .026, .0366), (.066, .042, .0366), (-.066, .042, .0366)]), (0, 0, 1), .1), cap(fat, np.array([(-.050, -.030, .0366), (.030, -.030, .0366), (.030, -.022, .0366), (-.050, -.022, .0366)]), (0, 0, 1), .1)]
        out += move(p, turn(.25 * (-1) ** i), ((-.075, .080, .0)[i], (-.05, -.03, .07)[i], (.0, .0, .034)[i]))
    return out


def rice():
    """raw rice in a wooden tub"""
    return [lathe('wood', [(.150, .115), (.160, .120), (.168, .112), (.162, 0)], 26, mix=.2), lathe('trim', [(0, .124), (.08, .118), (.152, .094)], 26, mix=.05), lathe('iron', [(.1685, .080), (.1665, .062)], 26, mix=.2)]


def egg(i=0):
    return [S.blob('crisp', (0, 0, .040), (.052, .042, .040), 14, 8, low=-.95, mix=.55)]


def fishes():
    return [p for i in range(4) for p in S.fish(.27, ('water', 'petalA')[i % 2], ((-.09, .0), (.09, .0), (.0, .02), (-.02, -.02))[i] + (.0 if i < 2 else .040,), math.pi / 2 + (.12, -.1, .05, .3)[i])]


def bowl(r=.150, h=.090, soup='crisp', slot='red'):
    return [lathe('trim', [(r - .010, h - .006), (r - .003, h), (r, h - .010), (r * .60, .012), (r * .50, 0)], 34, mix=.05), lathe(slot, [(r * .985, h - .018), (r * .925, h - .030)], 34, mix=0), cap(soup, np.c_[disc(r - .012, 34)(0)[0], np.full(34, h - .018)], mix=.25)]


def noodle_soup():
    """a bowl of beef noodles"""
    out = bowl(soup='crisp')
    for k in range(7):
        t = np.linspace(-1, 1, 9)
        out.append(rope('petalB', np.stack([t * .105, .018 * np.sin(t * 5 + k) - .045 + k * .012, .078 + .012 * np.cos(t * 1.5)], 1), np.repeat(V(0, 0, 1)[None], 9, 0), .008, 6, False, mix=.05 * (k % 3)))
    for x, y, a in ((.045, .060, .2), (-.020, .075, .9), (.080, .020, 1.7)):
        out += move(slab('pot', rect(.056, .040, .010, 2), 0, .026, .008, mix=.5), turn(a), (x, y, .076))
    return out + S.tuft(5, .040, .012, 'leaf', 2, .7, (-.070, .045, .086), .5)


def bento():
    """a lunch box: rice, an egg, greens, a cutlet"""
    O = rect(.340, .240, .030, 4)
    out = slab('red', O, 0, .050, .010, .008, mix=.1) + [cap('kick', np.c_[O(.014)[0], np.full(len(O(0)[0]), .0506)], mix=.2)]
    out += slab('trim', rect(.140, .190, .018, 3, at=(-.080, 0)), .050, .068, .012, mix=.03) + [S.blob('red', (-.080, 0, .070), (.017, .017, .012), 10, 5, low=-.3, mix=.2)]
    out += slab('crisp', rect(.140, .090, .030, 4, at=(.080, -.048)), .050, .074, .012, mix=.1)
    out += move(S.tuft(7, .050, .020, 'leaf', 1, .9, (0, 0, .0), .4), t=(.045, .055, .052)) + [S.blob('crisp', (.120, .055, .052), (.034, .028, .026), 12, 6, low=-.1, mix=.5)]
    return out


ITEMS = dict(fill_greens=lambda: many(greens, 1.0, top=.060), fill_ice=lambda: S.cone(True, 1.15), fill_noodle=lambda: many(nest, 1.0, top=.070), fill_scallion=scallions, fill_pork=meat, fill_beef=lambda: meat('red', 'petalA'), fill_rice=rice, fill_cabbage=lambda: many(cabbage, .92, top=.095), fill_braised_egg=lambda: many(egg, .92, top=.060), fill_fish=fishes, fill_chop=lambda: meat('petalA', 'petalB', 3), fill_noodle_soup=noodle_soup, fill_bento=bento)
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
    write_glb(sys.argv[1] if len(sys.argv) > 1 else 'out/fillers-2.glb', done)
