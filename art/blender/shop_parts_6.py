"""Things for the school canteen of 3-6. Same rules as shop_parts.py: standing parts have their origin on the floor, front = -y; `flat` parts are for a wall."""
from shop_parts_5 import *
from shop_parts import chalk_pizza, dark


# ------------------------------------------------------------------ on the walls
def blackboard(w=1.36, h=.66, kind=0):
    """flat: a school blackboard with a chalk tray: sun, lunch box, bowl, flowers; no letters"""
    out = framed(w, h, .024, .036, 'wood', 'slate', .0)
    z = .0105
    t = np.linspace(0, math.tau, Q(21, 11))
    ring = lambda c, x, y, r, k=1., b=.011: line(c, np.stack([x + np.cos(t) * r, y + np.sin(t) * r * k], 1), b, z)
    a, b = w / 2, h / 2
    if kind == 0:                                                           # the menu: a lunch box in the middle, fish and egg beside it
        out += [line('chalk', [(-.21, -.13), (.21, -.13), (.21, .13), (-.21, .13), (-.21, -.13)], .014, z), line('chalk', [(.02, -.13), (.02, .13)], .010, z), line('chalk', [(.02, .01), (.21, .01)], .010, z), dot('red', (-.10, .0), .026, z + .0005), ring('petalB', .115, .068, .034), dot('gold', (.115, .068), .015, z + .0005)]
        out += [line('leafB', [(.05, -.09), (.09, -.03), (.12, -.09), (.15, -.03), (.18, -.08)], .012, z)]
        out += [ring('petalB', -a + .20, .10, .066)] + [line('petalB', [(-a + .20 + math.cos(q) * .086, .10 + math.sin(q) * .086), (-a + .20 + math.cos(q) * .115, .10 + math.sin(q) * .115)], .010, z) for q in np.arange(Q(8, 6)) * math.tau / Q(8, 6)]
        out += [ring('petalA', a - .23, .10, .070, .55), line('petalA', [(a - .165, .10), (a - .125, .135), (a - .125, .065), (a - .165, .10)], .010, z)]
        out += [line('chalk', [(x0, y), (x1, y - .003)], .011, z, .2) for x0, x1, y in ((-a + .10, -a + .33, -.10), (-a + .12, -a + .29, -.16), (a - .34, a - .10, -.10), (a - .32, a - .14, -.16))]
    else:                                                                   # flowers and a rainbow
        for i, c in enumerate(('petalA', 'petalB', 'leafB')):
            q = np.linspace(.15, math.pi - .15, Q(15, 9)); r = .20 - i * .028
            out.append(line(c, np.stack([np.cos(q) * r - .05, np.sin(q) * r - .10], 1), .016, z))
        for x, y, c in ((-a + .16, -.02, 'petalA'), (a - .18, .02, 'petalB')):
            out += [dot(c, (x + math.cos(q) * .036, y + math.sin(q) * .036), .024, z, 8) for q in np.arange(5) * math.tau / 5] + [dot('gold', (x, y), .018, z + .0006, 8), line('leafB', [(x, y - .06), (x + .006, y - .17)], .010, z)]
    out += box('wood', w * .92, .024, .062, 0, -b - .004, 0, .006, 1)
    return out + [line(c, [(x, -b + .014), (x + .05, -b + .014)], .014, .048) for x, c in ((-.25, 'chalk'), (-.16, 'petalA'), (.14, 'petalB'))]


def drawings(n=5, seed=1, w=.18, h=.23):
    """flat: children's pictures pinned in a row"""
    rng, out = np.random.default_rng(seed), []
    for i in range(n):
        x, y, a = (i - (n - 1) / 2) * w * 1.32, rng.uniform(-.02, .02), rng.uniform(-.09, .09)
        p = [cap(('trim', 'petalB', 'trim')[i % 3], [(-w / 2, -h / 2, .004), (w / 2, -h / 2, .004), (w / 2, h / 2, .004), (-w / 2, h / 2, .004)], (0, 0, 1), .0), dot('red', (0, h / 2 - .016), .010, .0065, 7)]
        k = (i * 2 + seed) % 5
        if k == 0:
            p += [cap('water', [(-w * .42, 0, .005), (w * .42, 0, .005), (w * .42, h * .36, .005), (-w * .42, h * .36, .005)], (0, 0, 1), .0), cap('leaf', [(-w * .42, -h * .40, .005), (w * .42, -h * .40, .005), (w * .42, 0, .005), (-w * .42, 0, .005)], (0, 0, 1), .0), dot('gold', (w * .18, h * .20), .024, .0056, 9)]
        elif k == 1:
            p += [dot('red', (0, -.01), .056, .005, Q(16, 9)), dot('leafDark', (0, .042), .022, .0056, 7)]
        elif k == 2:
            p += [dot('petalA', (math.cos(q) * .034, math.sin(q) * .034), .022, .005, 8) for q in np.arange(5) * math.tau / 5] + [dot('gold', (0, 0), .020, .0056, 8)]
        elif k == 3:
            p += [cap('wain', [(-.050, -.070, .005), (.050, -.070, .005), (.050, .010, .005), (-.050, .010, .005)], (0, 0, 1), .0), cap('red', [(-.066, .010, .005), (.066, .010, .005), (0, .070, .005)], (0, 0, 1), .0)]
        else:
            p += [cap('gold', [(-.058, -.02, .005), (.030, -.045, .005), (.030, .045, .005), (-.058, .02, .005)], (0, 0, 1), .0), cap('gold', [(.020, 0, .0052), (.068, -.036, .0052), (.068, .036, .0052)], (0, 0, 1), .2)]
        out += move(p, sdf.rot((0, 0, 1), a), (x, y, 0))
    return out


def hoop_fan(r=.17):
    """flat: an exhaust fan in a square frame"""
    w = r * 2 + .10
    out = framed(w, w, .034, .040, 'trim', 'kick', .2)
    z = .016
    for i in range(4):
        a = i * math.tau / 4 + .3; t = np.linspace(-.40, .40, Q(5, 3))
        p = np.vstack([[(0, 0)], np.stack([np.cos(a + t) * r * .92, np.sin(a + t) * r * .92], 1)])
        out.append(cap('metal', np.c_[p, np.full(len(p), z)], (0, 0, 1), .2 + .2 * (i % 2)))
    return out + [ring2('metal', (0, 0), r, .014, z + .010), dot('metalDark', (0, 0), r * .22, z + .012, Q(14, 8))]


def trophy(h=.17, slot='gold'):
    r = h * .30
    out = [lathe(slot, Q([(r * .84, h - .004), (r * .92, h), (r, h - .006), (r * .92, h * .62), (r * .30, h * .42), (r * .20, h * .24)], [(r * .84, h - .01), (r, h - .002), (r * .9, h * .60), (r * .20, h * .26)]), Q(22, 8), mix=.05), lathe('woodDark', [(0, h * .25), (r * .74, h * .24), (r * .80, 0)], Q(4, 4) * 2)]
    return out + [ring_ for s in (-1, 1) for ring_ in [rope(slot, np.array([(s * r * .95, 0, h * .90), (s * r * 1.45, 0, h * .84), (s * r * 1.35, 0, h * .62), (s * r * .70, 0, h * .54)]), np.repeat(V(0, 1, 0)[None], 4, 0), .006, Q(7, 4), False)]]


# ------------------------------------------------------------------ in corners
def bento_stack(n=6, seed=1, slots=('red', 'gold', 'wain', 'leaf')):
    """lunch boxes with lids on top of each other"""
    rng, out = np.random.default_rng(seed), []
    for i in range(n):
        p = slab(slots[(i + seed) % len(slots)], rect(.30, .21, .030, Q(4, 1)), 0, .050, .010, .008, mix=.05) + ([ring2('trim', (0, 0), .070, .010, .0515, n=Q(20, 8))] if i == n - 1 else [])
        out += move(p, turn(rng.uniform(-.09, .09)), (rng.uniform(-.008, .008), rng.uniform(-.008, .008), i * .0505))
    return out


def tray_stack(n=8, slot='water', w=.36, d=.26):
    out = []
    for i in range(n if not LIGHT[0] else max(n // 2, 2)):
        k = 1 if not LIGHT[0] else 2
        out += slab(slot if i % 2 else 'trim', rect(w, d, .040, Q(4, 1)), i * .020 * k, i * .020 * k + .017 * k, .006, .004, mix=.05)
    z = n * .020
    return out + [cap(slot, np.c_[rect(w - .05, d - .05, .025, Q(4, 1))(0)[0], np.full(4 * (Q(4, 1) + 1), z + .001)], mix=.35)]


def sign_lunch(r=.115):
    """flat: a round sign with a lunch box"""
    k = r / .115
    return [dot('trim', (0, 0), r, .010, Q(28, 14)), ring2('gold', (0, 0), r, .012 * k, .0125, n=Q(28, 14))] + [cap(c, [(a * k, b * k, z), (d * k, b * k, z), (d * k, e * k, z), (a * k, e * k, z)], (0, 0, 1), .0) for c, a, b, d, e, z in (('red', -.072, -.048, .072, .048, .0118), ('trim', -.062, -.038, .002, .038, .0132), ('leaf', .010, .004, .062, .038, .0132), ('gold', .010, -.038, .062, -.004, .0132))] + [dot('red', (-.030 * k, 0), .012 * k, .0146, 8)]


def sign_plate(r=.115):
    """flat: a round sign with a clean plate"""
    k = r / .115
    return [dot('wainDeep', (0, 0), r, .010, Q(28, 14)), ring2('gold', (0, 0), r, .012 * k, .0125, n=Q(28, 14)), dot('trim', (0, 0), .068 * k, .0118, Q(24, 12)), ring2('water', (0, 0), .046 * k, .008 * k, .0132, n=Q(24, 12))]


def curtain(w, h, n=None, slot='glass'):
    """flat: a rubber strip curtain, top edge at y = 0"""
    n = n or max(int(round(w / Q(.10, .16))), 2); out = []
    for i in range(n):
        x0, x1 = -w / 2 + w * i / n + .003, -w / 2 + w * (i + 1) / n - .003; z = .004 + .006 * (i % 2)
        for s in (1, -1):
            q = [(x0, -h, z), (x1, -h, z), (x1, 0, z), (x0, 0, z)]
            out.append(quad(slot, q if s > 0 else q[::-1], (0, 0, s), np.array([.45, .45, .1, .1]) if s > 0 else np.array([.1, .1, .45, .45])))
    return out


# ------------------------------------------------------------------ outside: the school yard and the roofs
def vent(r=.17):
    """a turning cowl on a flat roof"""
    out = [lathe('metal', [(r * .62, .16), (r * .62, 0)], Q(20, 8), mix=.3), lathe('metal', Q([(0, .40), (r * .40, .39), (r * .92, .32), (r, .26), (r * .90, .19), (r * .60, .15)], [(0, .40), (r * .90, .33), (r, .25), (r * .60, .15)]), Q(24, 8), mix=lambda v: .1 + .5 * (np.sin(np.arctan2(v[:, 1], v[:, 0]) * Q(12, 4)) > 0))]
    return out


def hoop(h=1.85):
    """a basketball stand seen from the front (ring towards -y)"""
    out = [lathe('roadDeep', [(0, .10), (.16, .10), (.19, 0)], Q(18, 8), (0, .30, 0)), post('wain', (0, .30, h - .10), (0, .30, .05), .032, .036, Q(14, 6)), post('wain', (0, .02, h - .06), (0, .30, h - .22), .020, .020, Q(9, 4), k=2)]
    out += move(box('trim', .62, .44, .026, 0, 0, 0, .010, 1) + [line('red', [(-.10, -.12), (.10, -.12), (.10, .04), (-.10, .04), (-.10, -.12)], .018, .028)], FACE, (0, .02, h))
    a = np.linspace(0, math.tau, Q(25, 11))
    out.append(rope('red', np.stack([np.cos(a) * .115, np.sin(a) * .115 - .135, a * 0 + h - .13], 1)[:-1], np.repeat(V(0, 0, 1)[None], len(a) - 1, 0), .011, Q(8, 4), True))
    out += [lathe('trim', q, Q(12, 7), (0, -.135, 0), mix=.4) for q in ([(.112, h - .14), (.075, h - .32)], [(.071, h - .32), (.108, h - .14)])]
    return out


def slide(slot='red', L=1.25, h=.78):
    """a playground slide, going down towards -y"""
    out, w = [], .30
    y = np.linspace(0, 1, Q(15, 6)); z = h * (1 - smoothstep(0, 1, y)) * .94 + .05
    for sgn, xs in ((1, (-w / 2, w / 2)),):
        P = np.array([[(x, .30 - q * L, k) for x in xs] for q, k in zip(y, z)])
        g = np.gradient(z, y * L); n = unit(np.stack([g * 0, g, np.ones(len(g))], 1))
        out.append(skin(slot, P, np.repeat(n[:, None], 2, 1), .05, False))
        for s in (-1, 1):
            a = np.stack([np.full(len(y), s * w / 2), .30 - y * L, z - .02], 1); b = a + V(0, 0, .13)
            out += [skin('gold', np.stack([a, b], 1), np.repeat(np.repeat(V(-s, 0, 0)[None, None], len(y), 0), 2, 1), .1, False), skin('gold', np.stack([a + V(s * .022, 0, 0), b + V(s * .022, 0, 0)], 1), np.repeat(np.repeat(V(s, 0, 0)[None, None], len(y), 0), 2, 1), .3, False), skin('gold', np.stack([b, b + V(s * .022, 0, 0)], 1), np.tile(V(0, 0, 1), (len(y), 2, 1)), .0, False)]
    out += slab('wain', rect(.36, .34, .02, 1, at=(0, .46)), h - .03, h + .005, .006)
    out += [post('wain', (x, yy, h + .34), (x, yy, 0), .020, .020, Q(9, 4), k=2) for x in (-.17, .17) for yy in (.31, .62)]
    out += [post('gold', (-.17, .66 + .10 * (1 - k / 5), h * k / 5), (.17, .66 + .10 * (1 - k / 5), h * k / 5), .014, .014, Q(8, 3), k=2) for k in range(1, Q(6, 4))]
    return out + [post('gold', (x, .31, h + .34), (x, .62, h + .34), .018, .018, Q(8, 4), k=2) for x in (-.17, .17)]


def balloons(n=6, seed=0, h=.75, slots=('red', 'gold', 'water', 'petalA', 'leafB')):
    """a bunch of balloons on strings tied to a small weight"""
    rng, out = np.random.default_rng(seed), slab('wain', disc(.055, Q(14, 7)), 0, .05, .010)
    for i in range(n):
        a = i * 2.4 + rng.uniform(0, .5); r = .05 + .125 * math.sqrt(i / n); z = h + rng.uniform(-.10, .14) - r * .5
        p = (math.cos(a) * r, math.sin(a) * r, z)
        out += [blob(slots[i % len(slots)], p, (.085, .085, .102), Q(16, 7), Q(10, 5), low=-1, mix=.08)] + [post('trim', (p[0], p[1], z - .10), (0, 0, .05), .004, .004, 3, k=2)]
    return out


def cones(n=3, gap=.34):
    return [q for i in range(n) for q in move([lathe('red', Q([(0, .24), (.014, .24), (.030, .17), (.062, .025)], [(0, .24), (.062, .02)]), Q(16, 7), mix=0), lathe('trim', [(.0345, .155), (.048, .092)], Q(16, 7))] + slab('red', rect(.17, .17, .014, 1), 0, .022, .005), t=((i - (n - 1) / 2) * gap, .03 * (i % 2), 0))]


def ball(r=.075, slot='crisp'):
    return [blob(slot, (0, 0, r), (r, r, r), Q(18, 8), Q(11, 6), low=-1, mix=.1)] + ([line('kick', [(-r * .8, 0), (r * .8, 0)], .006, 2 * r + .001)] if not LIGHT[0] else [])
