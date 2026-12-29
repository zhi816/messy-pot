"""Things for the shops with two screens (4-5, 4-6, 5-5, 1-5, 1-6, 3-6). Same rules as shop_parts.py: standing parts have their origin on the floor, front = -y; `flat` parts are for a wall."""
from shop_parts_2 import *
from shop_parts import dark
from shopkit import TH


# ------------------------------------------------------------------ openings between the two rooms
def gateway(h, slot='wood', w=.062, inner='reveal', depth=TH, both=True):
    """flat: the finish of a doorway without a door: a board round it, the thickness of the wall inside it, the same board on the other side. Goes with Hole(glass=False, z0=0)"""
    if h.rise:
        a = np.linspace(0, math.pi, Q(20, 9)); k = h.rise / (h.w / 2)
        p = np.vstack([[(h.w / 2, h.z0)], np.stack([np.cos(a) * h.w / 2, h.z1 - h.rise + np.sin(a) * h.rise], 1), [(-h.w / 2, h.z0)]])
        n = np.vstack([[(1, 0)], unit(np.stack([np.cos(a) * k, np.sin(a)], 1)), [(-1, 0)]])
        m = n
    else:
        x = np.linspace(h.w / 2, -h.w / 2, max(int(h.w / Q(.4, 1.2)), 1) + 1)
        p = np.vstack([[(h.w / 2, h.z0), (h.w / 2, h.z1)], np.stack([x, x * 0 + h.z1], 1), [(-h.w / 2, h.z1), (-h.w / 2, h.z0)]])
        n = np.vstack([[(1, 0), (1, 0)], np.tile((0, 1), (len(x), 1)), [(-1, 0), (-1, 0)]])
        m = np.vstack([[(1, 0), (1, 1)], np.vstack([[(1, 1)], np.tile((0, 1), (len(x) - 2, 1)), [(-1, 1)]]) if len(x) > 1 else [], [(-1, 1), (-1, 0)]])
    row = lambda i, d: np.c_[p + m * i, np.full(len(p), d)]
    nr = lambda a_, b_: np.c_[n * a_, np.full(len(p), b_)]
    out = [skin(inner, [row(0, .020), row(0, -depth - (.020 if both else 0))], [nr(-1, 0)] * 2, .25, False)]
    for sg, z in ((1, 0), (-1, -depth))[:2 if both else 1]:
        P = Q([(-.002, .020, -1, .3), (.006, .028, -.4, 1), (w - .008, .028, .3, 1), (w, .020, 1, .3), (w, -.004, 1, 0)], [(-.002, .026, -.5, 1), (w, .026, .5, 1), (w, -.004, 1, 0)])
        out.append(skin(slot, [row(i, z + sg * d) for i, d, *_ in P], [nr(a_, sg * b_) for *_, a_, b_ in P], .05, False))
    return out


def counter_hatch(h, n=3, slot='wood', w=.062, inner='reveal'):
    """flat: the long opening above a counter that two rooms share, with thin posts in it"""
    out = gateway(h, slot, w, inner) + box(inner, h.w + .02, .024, TH - .004, 0, h.z0 + .004, -TH + .002, .003, 1, .2)      # and the top of the wall below it
    for i in range(1, n):
        x = -h.w / 2 + h.w * i / n
        out += box(slot, .050, h.z1 - h.z0, TH - .02, x, (h.z0 + h.z1) / 2, -TH + .01, .006, 1, .15)
    return out


def slips(w=1.0, n=6, seed=1, slot='metal'):
    """flat: a steel rail with order slips clipped to it; dots and strokes, no letters"""
    rng = np.random.default_rng(seed)
    out = box(slot, w, .030, .016, 0, 0, 0, .006, 1)
    for i in range(n):
        x, L, z = -w / 2 + w * (i + .5) / n + rng.uniform(-.03, .03), rng.uniform(.085, .120), .018 + .0008 * i
        out.append(cap('trim', [(x - .032, -L, z + .004), (x + .032, -L + rng.uniform(-.006, .006), z + .004), (x + .032, .004, z), (x - .032, .004, z)], (0, 0, 1), .0))
        for j in range(Q(3, 2)):
            out.append(line('slate' if j else 'red', [(x - .020, -.026 - .022 * j), (x + rng.uniform(-.002, .020), -.026 - .022 * j)], .007, z + .0065, .1))
    return out


def awning(w=1.6, d=.30, h=.20, n=None, slots=('trim', 'red'), drop=.055):
    """flat: a striped cloth roof on the wall, back edge at y = 0, with a scalloped front"""
    n = n or max(int(round(w / .16)) | 1, 3)
    out, x = [], np.linspace(-w / 2, w / 2, n + 1)
    up = unit(V(0, d, h)[None])[0]
    for i in range(n):
        s, a, b = slots[i % 2], x[i], x[i + 1]
        out.append(quad(s, [(a, 0, .004), (b, 0, .004), (b, -h, d), (a, -h, d)], up, np.array([.25, .25, 0, 0])))
        k = np.linspace(0, math.pi, Q(7, 4)); c = (a + b) / 2
        out.append(cap(s, np.vstack([[(a, -h, d), (b, -h, d)], np.stack([c + np.cos(k) * (b - a) / 2, -h - drop * .45 - np.sin(k) * drop * .55, k * 0 + d], 1)]), (0, 0, 1), .12))
    for sg in (-1, 1):
        out.append(cap(slots[0], [(sg * w / 2, 0, .004), (sg * w / 2, -h, d), (sg * w / 2, -h, .004)], (sg, 0, 0), .4))
    return out


def sign_box(w=.86, h=.26, kind='pizza', face='bulb', slot='woodDark', d=.070):
    """flat: a glowing sign with a picture, no letters"""
    out = [solid(slot, rect(w, h, .045, Q(5, 2)), Q([(0, 0, 1, 0), (0, d - .008, 1, .1), (.008, d, .3, 1), (.020, d, -.2, 1), (.022, d - .008, -1, .3)], [(0, 0, 1, 0), (.004, d, .4, 1), (.022, d - .006, -.4, 1)]))]
    O = rect(w - .044, h - .044, .030, Q(5, 2)); z = d - .008
    out.append(cap(face, np.c_[O(0)[0], np.full(len(O(0)[0]), z)], mix=0))
    z += .0015; r = h * .32
    if kind == 'pizza':
        for q, x in enumerate((-w * .30, 0, w * .30)):
            out += [dot('crisp', (x, 0), r, z), dot('gold', (x, 0), r * .82, z + .001)] + [dot('red', (x + math.cos(a) * r * .46, math.sin(a) * r * .46), r * .17, z + .002, 8) for a in (.5 + q, 2.6 + q, 4.6 + q)]
    elif kind == 'cup':
        for x, s in ((-w * .30, 'red'), (0, 'gold'), (w * .30, 'leafB')):
            out += [cap(s, [(x - r * .5, -r * .95, z), (x + r * .5, -r * .95, z), (x + r * .72, r * .55, z), (x - r * .72, r * .55, z)], mix=0), line('trim', [(x - r * .8, r * .62), (x + r * .8, r * .62)], r * .20, z + .001, .1), line('red', [(x + r * .1, r * .7), (x + r * .35, r * 1.15)], r * .12, z + .001, .0)]
    elif kind == 'fish':
        for x in (-w * .28, w * .02, w * .30):
            a = np.linspace(0, math.tau, Q(17, 9))[:-1]
            out += [cap('water', np.stack([x + np.cos(a) * r * .95, np.sin(a) * r * .48, a * 0 + z], 1), mix=.3), cap('water', [(x + r * .7, 0, z), (x + r * 1.35, r * .45, z), (x + r * 1.35, -r * .45, z)], mix=.5), dot('slate', (x - r * .5, r * .08), r * .09, z + .001, 6)]
    elif kind == 'bowl':
        for x in (-w * .30, 0, w * .30):
            a = np.linspace(math.pi, math.tau, Q(13, 8))
            out += [cap('red', np.stack([x + np.cos(a) * r, np.sin(a) * r * .9 + r * .1, a * 0 + z], 1), mix=0), line('gold', [(x - r * .9, r * .16), (x + r * .9, r * .16)], r * .16, z + .001, 0)] + [line('petalB', [(x + k * r * .4, r * .45), (x + k * r * .4 + r * .12, r * .75), (x + k * r * .4, r * 1.0)], r * .10, z + .001, .4) for k in (-1, 0, 1)]
    return out


def sconce(slot='lamp'):
    """flat: a small wall lantern"""
    return box('iron', .046, .110, .012, 0, 0, 0, .008, 1) + [post('iron', (0, .030, .010), (0, .055, .085), .008, .007, Q(8, 4), k=2)] + lay([lathe(slot, Q([(0, .098), (.018, .096), (.062, .062), (.066, .054), (.050, .054)], [(0, .098), (.064, .058), (.050, .054)]), Q(18, 8)), lathe('bulb', Q([(.040, .058), (.046, .030), (.034, 0), (0, -.004)], [(.042, .058), (.044, .024), (0, -.004)]), Q(16, 7), mix=0)], (0, 0, .085))


def lay(p, t):
    """a standing part on a flat drawing"""
    return move(p, np.array([(1, 0, 0), (0, 0, 1), (0, -1, 0)], float), t)


def hanging_pans(w=1.0, n=5, seed=1, slots=('pot', 'metal', 'pot', 'iron', 'pot')):
    """flat: a rail with pans, bottoms to the room"""
    out = [post('iron', (-w / 2, 0, .040), (w / 2, 0, .040), .0075, .0075, Q(8, 4), k=2)] + [post('iron', (x, 0, 0), (x, 0, .040), .0075, .0075, Q(8, 4), k=2) for x in (-w / 2 + .02, w / 2 - .02)]
    for i in range(n):
        x, r, s = -w / 2 + w * (i + .5) / n, (.074, .058, .066, .050, .070)[(i + seed) % 5], slots[(i + seed) % len(slots)]
        out += [post(s, (x, -.010, .034), (x, -.105, .034), .0075, .0065, Q(8, 4), k=2)] + move(slab(s, disc(r, Q(28, 10)), .012, .050, .010), t=(x, -.100 - r, 0)) + [ring2(s, (x, -.100 - r), r * .72, .006, .0506, 0, math.tau, .8)]
    return out


def tiny_bulbs(a, b, n, sag=.10):
    return garland(a, b, n, sag)


# ------------------------------------------------------------------ on a counter
def soft_serve(top=.52, w=.50, h=.42):
    """ice-cream machine: a tall steel box with two nozzles, a tray, a stack of cones; front = -y"""
    out = slab('trim', rect(w, .27, .045, Q(5, 2), at=(0, .150)), top, top + h, .030, .008, mix=dark(top, top + .16, .5))
    y = .150 - .136
    out += slab('petalA', rect(w + .012, .282, .048, Q(5, 2), at=(0, .150)), top + h * .70, top + h * .90, .006, .006)
    F = np.array([(1, 0, 0), (0, 0, -1), (0, 1, 0)], float)
    for x in (-.115, .115):
        out += slab('metal', rect(.085, .080, .020, Q(3, 1), at=(x, -.020)), top + h * .42, top + h * .62, .010, .006) + [post('metalDark', (x, -.034, top + h * .44), (x, -.034, top + h * .34), .018, .012, Q(10, 6), k=2), post('red' if x < 0 else 'gold', (x, -.052, top + h * .56), (x, -.095, top + h * .64), .009, .012, Q(8, 5), k=2)]
    out += slab('metal', rect(w - .02, .185, .020, Q(3, 1), at=(0, -.080)), top, top + .024, .008, .004) + [cap('metalDark', np.c_[rect(w - .06, .145, .014, 1, at=(0, -.080))(0)[0], np.full(8, top + .0245)], mix=.5)]
    return out + move(cone(), t=(-.115, -.060, top + .025)) + move(cone(False), t=(.115, -.060, top + .025))


def cone(full=True, s=1.0):
    """a cup of ice cream: easier to read from above than a cone lying down"""
    out = [lathe('petalB', Q([(.039 * s, .045 * s), (.041 * s, .056 * s), (.044 * s, .058 * s), (.046 * s, .052 * s), (.034 * s, 0)], [(.046 * s, .058 * s), (.034 * s, 0)]), Q(18, 8), mix=.2)]
    if full:
        out += [blob('trim', (0, 0, z * s), (r * s, r * s, h * s), Q(16, 8), Q(6, 3), low=-.3, mix=.05) for z, r, h in ((.062, .044, .024), (.084, .032, .022), (.104, .018, .024))]
    else:
        out += [cap('petalB', np.c_[disc(.040 * s, Q(18, 8))(0)[0], np.full(Q(18, 8), .046 * s)], mix=.6)]
    return out


# ------------------------------------------------------------------ outside: the garden behind the terrace
def cypress(h=1.7, r=.20, seed=0, slot='leafDark'):
    """a tall slim tree"""
    z = np.array([.10, .16, .34, .58, .80, .95, 1.0]) * h
    w = np.array([.02, .70, 1.0, .88, .58, .22, .0]) * r
    m = Q(18, 8); a = np.arange(m) / m * math.tau
    lump = lambda k: 1 + Q(.07, .05) * np.sin(a * 5 + k * 2.1 + seed)
    G = [np.c_[np.cos(a) * w_ * lump(k), np.sin(a) * w_ * lump(k), np.full(m, z_)] for k, (z_, w_) in enumerate(zip(z, w))]
    up = np.array([-.9, -.3, .0, .15, .35, .7, 1.])
    return [lathe('woodDark', [(.026, .20 * h), (.036, 0)], Q(10, 5), mix=.4), skin(slot, G, [np.c_[np.cos(a), np.sin(a), np.full(m, u)] for u in up], lambda v: np.clip(1 - v[:, 2] / h, 0, .9))]


def lawn_lamp(h=.42):
    """a lantern on a short post and the light it throws on the grass"""
    return [post('iron', (0, 0, 0), (0, 0, h), .016, .013, Q(8, 5))] + move(lantern(1.1), t=(0, 0, h)) + [cap('bulb', np.c_[disc(.42, Q(30, 12))(0)[0], np.full(Q(30, 12), .004)], mix=.75)]


def trellis(w=.9, h=1.2, slot='wood', n=5):
    """flat: a lattice of thin slats"""
    out = framed(w, h, .026, .030, slot, 'trim', .2)[:1]
    for sg in (-1, 1):
        for i in range(-n, n + 1):
            c = i * (w + h) / (2 * n)
            pts = []
            for x, y in ((-w / 2, sg * -w / 2 + c), (w / 2, sg * w / 2 + c)):
                pts.append((x, y))
            (x0, y0), (x1, y1) = pts
            lo, hi = sorted(((-h / 2 - y0) / (y1 - y0), (h / 2 - y0) / (y1 - y0)))
            lo, hi = max(lo, 0), min(hi, 1)
            if hi - lo > .04:
                out.append(line(slot, [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for t in (lo, hi)], .016, .008 + .006 * (sg > 0), .15 + .2 * (sg < 0)))
    return out


# ------------------------------------------------------------------ the shopping arcade
def capsules(n=2, h=.86, slots=('red', 'gold', 'water')):
    """toy machines side by side: a clear box of coloured balls on a stand with a knob; clearly not a counter"""
    out, w = [], .30
    for i in range(n):
        x = (i - (n - 1) / 2) * (w + .02)
        s = slots[i % len(slots)]
        out += slab(s, rect(w, .30, .030, Q(4, 1), at=(x, 0)), .0, h * .50, .010, .010) + slab(s, rect(w, .30, .030, Q(4, 1), at=(x, 0)), h * .90, h, .014, .004)
        out += [cap('trim', np.c_[rect(w - .05, .25, .02, 1, at=(x, 0))(0)[0], np.full(8, h * .50 + .001)], mix=.2)]
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            out += slab(s, rect(.022, .022, .004, 1, at=(x + a * (w / 2 - .013), b * .137)), h * .49, h * .91, .002, top=False)
        rng = np.random.default_rng(i + 4)
        for k in range(Q(20, 7)):
            c = (x + rng.uniform(-.095, .095), rng.uniform(-.095, .095), h * .50 + .030 + rng.uniform(0, .13) * (k % 3 > 0))
            out.append(blob(('red', 'gold', 'leafB', 'water', 'petalA', 'trim')[k % 6], c, (.036, .036, .036), Q(10, 6), Q(6, 4), low=-1, mix=0))
        out += stand_up([dot('metal', (x, h * .34), .050, .004), dot('gold', (x, h * .34), .030, .010)] + box('metalDark', .046, .012, .014, x, h * .34, .008, .003, 1) + box('slate', .100, .070, .006, x, h * .14, 0, .008, 1), (0, -.150, 0))
    return out


def claw_machine(h=1.40, slot='red'):
    """glass case full of soft toys, a claw on a wire, a slanted panel with a joystick"""
    w, d, m = .62, .56, .46
    out = slab(slot, rect(w, d, .040, Q(5, 2)), 0, m, .012, .012) + slab(slot, rect(w, d, .040, Q(5, 2)), h - .20, h, .020, .006)
    out += [cap('trim', np.c_[rect(w - .04, d - .04, .03, 1)(0)[0], np.full(8, m + .001)], mix=.25)]
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        out += slab('trim', rect(.034, .034, .006, 1, at=(a * (w / 2 - .020), b * (d / 2 - .020))), m - .01, h - .19, .002, top=False)
    out += stand_up(box('petalA', w - .06, h - m - .20, .004, 0, (h + m - .20) / 2, 0, .004, 1, .3), (0, d / 2 - .030, 0))
    rng = np.random.default_rng(6)
    for i in range(Q(15, 7)):                                                    # soft toys: a head with two ears
        x, y, z = rng.uniform(-.22, .22), rng.uniform(-.19, .15), m + .055 + .05 * (i % 3 == 0)
        s = ('gold', 'petalA', 'trim', 'water', 'leafB')[i % 5]
        out += [blob(s, (x, y, z), (.062, .056, .056), Q(14, 7), Q(8, 4), low=-1, mix=0)] + [blob(s, (x + e * .040, y, z + .050), (.022, .014, .024), Q(8, 5), Q(5, 3), low=-1, mix=.3) for e in (-1, 1)]
    out += [post('metalDark', (.05, .02, h - .20), (.05, .02, h - .42), .006, .006, Q(8, 4), k=2), blob('metal', (.05, .02, h - .43), (.034, .034, .024), Q(12, 6), Q(6, 3), low=-1)]
    for a in (.3, 2.4, 4.5):
        out.append(post('metal', (.05 + math.cos(a) * .02, .02 + math.sin(a) * .02, h - .44), (.05 + math.cos(a) * .055, .02 + math.sin(a) * .055, h - .52), .007, .005, Q(8, 3), k=2))
    F = [(-w / 2 + .02, -d / 2, m - .10), (w / 2 - .02, -d / 2, m - .10), (w / 2 - .02, -d / 2 - .13, m - .13), (-w / 2 + .02, -d / 2 - .13, m - .13)]
    out += slab('trim', rect(w - .05, .15, .020, Q(3, 1), at=(0, -d / 2 - .055)), m - .16, m - .08, .010, .008)
    out += [post('iron', (-.10, -d / 2 - .06, m - .08), (-.10, -d / 2 - .06, m - .02), .008, .008, Q(8, 4), k=2), blob('gold', (-.10, -d / 2 - .06, m - .010), (.022, .022, .022), Q(12, 6), Q(7, 4), low=-1), lathe('gold', [(0, m - .066), (.026, m - .068), (.028, m - .080)], Q(16, 7), (.10, -d / 2 - .06, 0))]
    out += stand_up(box('slate', .20, .15, .006, .13, .16, 0, .014, 1) + [dot('gold', (-.14, .20), .050, .004), dot(slot, (-.14, .20), .030, .006)], (0, -d / 2, 0))
    k = Q(7, 4)
    out += [blob('bulb', (-w / 2 + .05 + (w - .10) * i / (k - 1), -d / 2 - .004, h - .10), (.020, .016, .020), Q(10, 5), Q(6, 3), low=-1, mix=0) for i in range(k)]
    return out


def shop_window(kind, w=1.5, h=1.5, d=.55, back='petalA'):
    """what one sees through a shop window: a lit back wall, a floor, goods on shelves. Front = -y, x from -w/2 to w/2"""
    out = [quad(back, [(-w / 2, d, 0), (w / 2, d, 0), (w / 2, d, h), (-w / 2, d, h)], (0, -1, 0), [.5, .5, 0, 0]), quad('trim', [(-w / 2, 0, .004), (w / 2, 0, .004), (w / 2, d, .004), (-w / 2, d, .004)], (0, 0, 1), .25)]
    for sg in (-1, 1):
        out.append(quad(back, [(sg * w / 2, 0, 0), (sg * w / 2, d, 0), (sg * w / 2, d, h), (sg * w / 2, 0, h)], (-sg, 0, 0), [.6, .6, .2, .2]))
    out.append(quad('trimDeep', [(-w / 2, 0, h), (w / 2, 0, h), (w / 2, d, h), (-w / 2, d, h)], (0, 0, 1), .3))
    lv = (.34, .66, .98)
    at = lambda p, x, y, z: move(p, t=(x, y, z))
    if kind == 'clothes':
        for x, s, t in ((-w * .30, 'water', 'trim'), (w * .02, 'gold', 'wood')):          # shirts on stands
            out += at([lathe('woodDark', Q([(.012, .44), (.012, .02), (.090, .012), (.092, 0)], [(.014, .44), (.080, .014), (.092, 0)]), Q(16, 7)), lathe(s, Q([(0, .90), (.034, .89), (.050, .86), (.120, .82), (.130, .74), (.104, .62), (.128, .46), (.120, .44)], [(0, .90), (.050, .87), (.128, .80), (.104, .62), (.126, .44)]), Q(18, 9), mix=lambda v: .3 * (v[:, 2] < .6)), blob('woodPale', (0, 0, .99), (.055, .055, .070), Q(14, 7), Q(8, 4), low=-1)], x, .24, 0)
        out += [post('iron', (w * .20, .30, 1.06), (w * .46, .30, 1.06), .010, .010, Q(8, 4), k=2)]
        for i in range(Q(6, 5)):
            out += slab(('red', 'trim', 'leafB', 'petalB', 'water', 'gold')[i], rect(.034, .24, .010, 1, at=(w * .22 + i * w * .045, .30)), .62, 1.03, .010, mix=.1)
        out += slab('woodPale', rect(w * .30, .26, .02, 1, at=(w * .32, .30)), 0, .30, .008) + [q for i, s in enumerate(('gold', 'petalA', 'trim')) for q in slab(s, rect(.16, .20, .02, 1, at=(w * .24 + i * .13, .30)), .30, .30 + .07 + .03 * (i % 2), .012)]
    elif kind == 'bakery':
        for j, z in enumerate(lv):
            out += slab('wood', rect(w - .10, .22, .01, 1, at=(0, d - .13)), z, z + .024, .004)
            for i in range(Q(8, 5)):
                x = (-.5 + (i + .5) / Q(8, 5)) * (w - .20)
                if (i + j) % 3 == 0:
                    out.append(blob('crisp', (x, d - .14, z + .055), (.075, .055, .045), Q(12, 7), Q(6, 3), low=-.6, mix=.0))
                elif (i + j) % 3 == 1:
                    out.append(blob('woodPale', (x, d - .14, z + .050), (.052, .052, .042), Q(12, 7), Q(6, 3), low=-.6, mix=.0))
                else:
                    out += [lathe('petalA', [(.048, z + .060), (.036, z + .024)], Q(12, 6), (x, d - .14, 0)), blob('trim', (x, d - .14, z + .066), (.050, .050, .036), Q(12, 6), Q(6, 3), low=-.3)]
        for i, x in enumerate((-w * .28, w * .02, w * .30)):                          # cakes on stands in front
            z = (.24, .34, .20)[i]
            out += [lathe('trim', Q([(.0, z), (.14, z), (.142, z - .014), (.020, z - .03), (.022, .03), (.070, 0)], [(.0, z), (.142, z - .006), (.022, z - .04), (.070, 0)]), Q(22, 9), (x, .16, 0)), lathe(('petalA', 'trim', 'petalB')[i], Q([(0, z + .110), (.100, z + .110), (.112, z + .096), (.112, z)], [(0, z + .110), (.108, z + .106), (.112, z)]), Q(22, 9), (x, .16, 0), mix=.05)]
            out += [blob('red', (x + math.cos(a) * .07, .16 + math.sin(a) * .07, z + .118), (.018, .018, .018), Q(8, 5), Q(5, 3), low=-.7) for a in np.arange(Q(6, 4)) * math.tau / Q(6, 4)]
    else:                                                                            # toys
        for j, z in enumerate(lv[:2] + (.98,)):
            out += slab('trim', rect(w - .10, .20, .01, 1, at=(0, d - .12)), z, z + .024, .004)
            for i in range(Q(7, 5)):
                x, s = (-.5 + (i + .5) / Q(7, 5)) * (w - .20), ('red', 'gold', 'water', 'leafB', 'petalA')[(i * 2 + j) % 5]
                if (i + j) % 3 == 0:
                    out.append(blob(s, (x, d - .13, z + .080), (.056, .056, .056), Q(14, 8), Q(8, 5), low=-1))
                elif (i + j) % 3 == 1:
                    out += slab(s, rect(.11, .10, .01, 1, at=(x, d - .13)), z + .024, z + .134, .008)
                else:
                    out += [lathe(s, [(0, z + .20), (.030, z + .13), (.052, z + .024)], Q(12, 6), (x, d - .13, 0))]
        b = (-w * .24, .20)                                                           # a big bear and a ball
        out += [blob('woodPale', (*b, .16), (.15, .13, .16), Q(18, 9), Q(10, 5), low=-1), blob('woodPale', (*b, .40), (.125, .115, .115), Q(18, 9), Q(10, 5), low=-1)] + [blob('wood', (b[0] + e * .095, b[1], .50), (.045, .030, .045), Q(10, 6), Q(6, 4), low=-1) for e in (-1, 1)]
        out += [blob('trim', (b[0], b[1] - .10, .375), (.050, .030, .040), Q(10, 6), Q(6, 4), low=-1), blob('slate', (b[0], b[1] - .13, .392), (.014, .010, .012), 6, 4, low=-1)] + [blob('slate', (b[0] + e * .045, b[1] - .104, .435), (.012, .008, .014), 6, 4, low=-1) for e in (-1, 1)]
        out += [blob('red', (w * .10, .15, .12), (.12, .12, .12), Q(20, 10), Q(12, 6), low=-1), lathe('trim', [(.1205, .145), (.1215, .12), (.1205, .095)], Q(20, 10), (w * .10, .15, 0))]
        for i, s in enumerate(('gold', 'water', 'leafB')):
            out += slab(s, rect(.13, .13, .012, 1, at=(w * .28 + (i % 2) * .14, .20)), .13 * (i // 2), .13 * (i // 2) + .128, .010)
    return out


def banner(w=.34, h=.80, slot='cloth', kind=0):
    """flat: a cloth hanging from a rod, with a picture"""
    out = [post('wood', (-w / 2 - .03, 0, .030), (w / 2 + .03, 0, .030), .011, .011, Q(10, 5), k=2)] + [post('iron', (x, 0, 0), (x, 0, .030), .007, .007, Q(8, 4), k=2) for x in (-w / 2, w / 2)]
    out.append(cap(slot, [(-w / 2, .004, .026), (w / 2, .004, .026), (w / 2, -h, .022), (0, -h - .09, .022), (-w / 2, -h, .022)], (0, 0, 1), .0))
    for y in (-.05, -h + .03):
        out.append(line('trim', [(-w / 2 + .012, y), (w / 2 - .012, y)], .014, .0275, .1))
    y = -h * .48
    if kind == 0:
        out += [dot('crisp', (0, y), w * .34, .0275), dot('gold', (0, y), w * .28, .0285)] + [dot('red', (math.cos(a) * w * .15, y + math.sin(a) * w * .15), w * .055, .0295, 8) for a in (.4, 2.0, 3.6, 5.2)]
    elif kind == 1:
        out += [cap('petalB', [(-w * .22, y, .0275), (w * .22, y, .0275), (0, y - w * .55, .0275)], (0, 0, 1), .6), dot('trim', (0, y + w * .06), w * .25, .0285), dot('petalA', (-w * .02, y + w * .26), w * .19, .0295), dot('red', (0, y + w * .46), w * .07, .0305, 8)]
    else:
        a = np.arange(10) * math.tau / 10 + math.pi / 2
        out.append(cap('gold', np.stack([np.cos(a) * w * np.where(np.arange(10) % 2, .15, .34), y + np.sin(a) * w * np.where(np.arange(10) % 2, .15, .34), a * 0 + .0275], 1), (0, 0, 1), 0, centre=(0, y, .0285)))
    return out


def balloon_cart():
    """a small cart with a bunch of balloons, for outside"""
    out = slab('trim', rect(.60, .40, .040, Q(4, 1)), .22, .52, .014, .012) + slab('red', rect(.66, .46, .050, Q(4, 1)), .52, .56, .012, .010)
    for x in (-.24, .24):
        out += move([lathe('woodDark', [(.02, .025), (.13, .022), (.14, .0), (.13, -.022), (.02, -.025)], Q(20, 9))], sdf.rot((1, 0, 0), math.pi / 2), (x, -.18, .14))
    rng = np.random.default_rng(3)
    for i in range(7):
        a = i * 2.4; r = .10 + .11 * (i % 3)
        x, y, z = math.cos(a) * r, math.sin(a) * r, 1.02 + .13 * (i % 3) + rng.uniform(0, .08)
        out += [blob(('red', 'gold', 'water', 'petalA', 'leafB')[i % 5], (x, y, z), (.105, .105, .125), Q(16, 8), Q(10, 5), low=-1), post('iron', (0, 0, .56), (x, y, z - .12), .004, .004, Q(6, 3), k=2)]
    return out


def path_sign():
    """a post with three arrows: straight on, left, right"""
    out = [post('iron', (0, 0, 0), (0, 0, 1.30), .028, .024, Q(12, 6)), lathe('iron', [(0, .03), (.13, .02), (.14, 0)], Q(20, 9))]
    for i, (s, sg) in enumerate((('red', 1), ('gold', -1), ('water', 1))):
        z = 1.16 - i * .17
        p = np.array([(-.17, -.055), (.13, -.055), (.21, 0), (.13, .055), (-.17, .055)]) * [sg, 1]
        out += stand_up([cap(s, np.c_[p, np.full(5, .020)]), cap('trim', np.c_[p * [.30, .34], np.full(5, .021)])], (0, -.02, z))
    return out


def stall(slot='red', kind='bakery', w=1.9):
    """a small shop on the other side of the arcade, front = -y: a window with goods, a counter front, a striped roof"""
    out = move(shop_window(kind, w - .10, 1.36, .50, 'petalA'), t=(0, .02, .34))
    out += box_(('wain', 'trim', 'wainDeep'), w)
    F = lambda p, z: stand_up(p, (0, -.02, z))
    n = 9
    return out + F(awning(w + .10, .42, .26, n, ('trim', slot), .07), 1.62)


def box_(slots, w):
    a, b, c = slots
    out = slab(a, rect(w, .14, .02, 1, at=(0, -.02)), 0, .34, .008, .006) + slab(b, rect(w + .04, .18, .02, 1, at=(0, -.02)), .34, .375, .008, .006)
    for sg in (-1, 1):
        out += slab(b, rect(.10, .60, .02, 1, at=(sg * w / 2, .25)), 0, 1.72, .010, .006)
    return out + slab(c, rect(w + .20, .72, .03, Q(3, 1), at=(0, .26)), 1.66, 1.78, .016, .010)
