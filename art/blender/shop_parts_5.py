"""Things for the old town: the house of 1-5, the alley banquet of 1-6. Same rules as shop_parts.py: standing parts have their origin on the floor, front = -y; `flat` parts are for a wall."""
from shop_parts_4 import *
from shop_parts import dark
from dining import T


# ------------------------------------------------------------------ on the walls
def grille(w, h, slot='trim', kind=0, d=.030):
    """flat: an old wrought-iron window grille, middle at (0, 0): upright bars, rings, a curl in the middle"""
    out, z, b = [], d, .016
    n = max(int(round(w / Q(.13, .16))), 3)
    r = min(w, h) * .20
    for i in range(n + 1):
        x = -w / 2 + w * i / n
        gap = math.sqrt(max(r * r - x * x, 0)) if kind == 0 else 0
        if gap > .02:
            out += [line(slot, [(x, -h / 2), (x, -gap)], b, z), line(slot, [(x, gap), (x, h / 2)], b, z)]
        else:
            out.append(line(slot, [(x, -h / 2), (x, h / 2)], b, z))
    for y in (-h / 2, h / 2) if kind == 0 else (-h / 2, -h / 6, h / 6, h / 2):
        out.append(line(slot, [(-w / 2 - b / 2, y), (w / 2 + b / 2, y)], b * 1.2, z + .001))
    if kind == 0:
        out.append(ring2(slot, (0, 0), r - b / 2, b, z + .001))
        for i in range(Q(6, 4)):
            a = i * math.tau / Q(6, 4) + .3
            out.append(ring2(slot, (math.cos(a) * r * .50, math.sin(a) * r * .50), r * .26, b * .8, z + .002, n=Q(16, 7)))
    else:
        k = Q(n, 2)
        for i in range(0, n, max(n // k, 1)):
            x = -w / 2 + w * (i + .5) / n
            out.append(ring2(slot, (x, 0), min(w / n, h / 3) * .34, b * .8, z + .002, n=Q(14, 6)))
    return out


def menu_strips(n=5, seed=1, h=.44):
    """flat: strips of red paper with golden strokes, the menu of a small diner; no letters"""
    rng, out = np.random.default_rng(seed), []
    for i in range(n):
        x, L = (i - (n - 1) / 2) * .135, h * rng.uniform(.90, 1.0)
        out.append(cap('red' if i % 3 != 1 else 'petalB', [(x - .048, h / 2 - L, .006), (x + .048, h / 2 - L + rng.uniform(-.008, .008), .012), (x + .048, h / 2, .004), (x - .048, h / 2, .004)], (0, 0, 1), .05 * (i % 2)))
        for j in range(Q(4, 3)):
            y = h / 2 - .06 - j * L * .21
            out.append(line('gold' if i % 3 != 1 else 'red', [(x - .022, y), (x + .022, y - .004)], .014, .0135, .1)); out.append(line('gold' if i % 3 != 1 else 'red', [(x + rng.uniform(-.01, .01), y + .022), (x, y - .034)], .011, .0140, .1)) if not LIGHT[0] else None
    return [p for p in out if p is not None]


def calendar(w=.24, h=.34):
    """flat: a tear-off calendar with a picture on top"""
    out = [solid('trim', rect(w, h, .008, 1), [(0, 0, 1, 0), (0, .014, 1, .2)], .3), cap('trim', np.c_[rect(w, h, .008, 1)(0)[0], np.full(8, .014)], mix=0)]
    out += [cap('water', [(-w * .44, h * .06, .0155), (w * .44, h * .06, .0155), (w * .44, h * .45, .0155), (-w * .44, h * .45, .0155)], mix=.1), cap('leaf', [(-w * .44, h * .06, .0165), (w * .44, h * .06, .0165), (w * .30, h * .24, .0165), (-w * .05, h * .17, .0165), (-w * .28, h * .28, .0165), (-w * .44, h * .18, .0165)], mix=.1), dot('red', (w * .26, h * .35), .020, .0165, 9)]
    for i in range(Q(12, 4)):
        c, r = (i % 4, i // 4) if not LIGHT[0] else (i, 1)
        out.append(cap('red' if c == 3 else 'slate', [(-w * .36 + c * w * .22, -h * .10 - r * h * .12, .0155), (-w * .24 + c * w * .22, -h * .10 - r * h * .12, .0155), (-w * .24 + c * w * .22, -h * .04 - r * h * .12, .0155), (-w * .36 + c * w * .22, -h * .04 - r * h * .12, .0155)], mix=.35))
    return out


def wall_fan(r=.17):
    """flat: an old electric fan on a bracket"""
    out = box('trim', .070, .13, .10, 0, -r * .6, 0, .014, 1) + [post('metalDark', (0, -r * .3, .08), (0, 0, .13), .016, .016, Q(9, 5), k=2)]
    z = .15
    for i in range(4):
        a = i * math.tau / 4 + .4; t = np.linspace(-.42, .42, Q(6, 3))
        p = np.vstack([[(0, 0)], np.stack([np.cos(a + t) * r * .84, np.sin(a + t) * r * .84], 1)])
        out.append(cap('water', np.c_[p, np.full(len(p), z)], (0, 0, 1), .15 + .2 * (i % 2)))
    out += [ring2('trim', (0, 0), r - .008, .016, z + .016), ring2('trim', (0, 0), r * .60, .008, z + .024), dot('red', (0, 0), r * .20, z + .030, Q(14, 8))]
    for i in range(Q(12, 6)):
        a = i * math.tau / Q(12, 6)
        out.append(line('trim', [(math.cos(a) * r * .18, math.sin(a) * r * .18), (math.cos(a) * r, math.sin(a) * r)], .006, z + .020, .1))
    return out


def noodles_hung(w=.80, seed=3):
    """flat: fresh noodles hanging over a bamboo pole"""
    rng = np.random.default_rng(seed)
    out = [post('woodPale', (-w / 2 - .05, 0, .070), (w / 2 + .05, 0, .070), .013, .013, Q(9, 4), k=2)] + [post('woodDark', (x, 0, 0), (x, 0, .070), .010, .010, Q(8, 4), k=2) for x in (-w / 2, w / 2)]
    n = Q(26, 11)
    for i in range(n):
        x, L, b = -w / 2 + .04 + (w - .08) * i / (n - 1), rng.uniform(.30, .38), (w - .08) / n * .74
        out.append(cap('petalB', [(x - b / 2, -L, .086), (x + b / 2, -L + .012, .086), (x + b / 2, .014, .086), (x - b / 2, .014, .086)], (0, 0, 1), .08 + .22 * (i % 2)))
    return out


def noren(w=.90, h=.26, n=3, slot='red', kind='bowl'):
    """flat: a short curtain in a doorway, in strips, with one picture"""
    out = [post('woodPale', (-w / 2 - .03, 0, .030), (w / 2 + .03, 0, .030), .012, .012, Q(9, 4), k=2)]
    for i in range(n):
        x0, x1 = -w / 2 + w * i / n + .006, -w / 2 + w * (i + 1) / n - .006
        out.append(cap(slot, [(x0, -h, .040 + .012 * (i % 2)), (x1, -h, .040 + .012 * (i % 2)), (x1, .010, .034), (x0, .010, .034)], (0, 0, 1), .06 * (i % 2)))
    a = np.linspace(math.pi, math.tau, Q(13, 7)); r = h * .28
    return out + [cap('trim', np.stack([np.cos(a) * r, np.sin(a) * r * .85 - h * .42, a * 0 + .056], 1), (0, 0, 1), 0)]


def red_diamond(s=.15):
    """flat: red paper on its corner with a golden flower"""
    out = [cap('red', [(0, -s, .005), (s, 0, .005), (0, s, .005), (-s, 0, .005)], (0, 0, 1), .0), ring2('gold', (0, 0), s * .36, s * .06, .0065, n=Q(18, 9))]
    return out + [dot('gold', (math.cos(a) * s * .18, math.sin(a) * s * .18), s * .10, .0070, 7) for a in np.arange(4) * math.tau / 4 + .8]


def meter():
    """flat: an electricity meter with its pipe"""
    return box('metalDark', .15, .20, .055, 0, 0, 0, .014, 1) + [dot('glass', (0, .03), .052, .057, Q(18, 9), .2), line('red', [(-.030, .030), (.030, .030)], .010, .0585), post('metalDark', (0, .10, .030), (0, .62, .030), .014, .014, Q(8, 4), k=2)]


def paper_lantern(z=1.10, r=.115, cable=1.1, slot='red'):
    """a round red lantern hanging on a cord; z = its lowest point without the tassel"""
    h = r * 1.55; m = Q(24, 9)
    prof = [(r * .42, h), (r * .80, h * .86), (r, h * .5), (r * .80, h * .14), (r * .42, 0)]
    out = [lathe(slot, Q([(r * .42, h), (r * .62, h * .95), (r * .86, h * .80), (r, h * .5), (r * .86, h * .20), (r * .62, h * .05), (r * .42, 0)], prof), m, (0, 0, z), mix=lambda v: .25 * smoothstep(z + h * .5, z, v[:, 2]))]
    out += [lathe('gold', [(0, h + .016), (r * .44, h + .014), (r * .44, h - .012)], m, (0, 0, z)), lathe('gold', [(r * .44, .012), (r * .40, -.014), (0, -.016)], m, (0, 0, z)), post('gold', (0, 0, z - .014), (0, 0, z - .105), .012, .016, Q(8, 4), k=2, mix=.1)]
    return out + [post('iron', (0, 0, z + h), (0, 0, z + cable), .0055, .0055, Q(8, 3), k=2)]


# ------------------------------------------------------------------ standing in corners
def steamers(n=4, r=.18, lid_=True):
    """a tower of bamboo steamers"""
    out, h = [], .085
    for i in range(n):
        out += [lathe('woodPale', Q([(r * .92, h - .004), (r, h - .008), (r, h * .52), (r * .985, h * .50), (r * .985, .004)], [(r * .92, h), (r, h - .008), (r * .98, 0)]), Q(30, 11), (0, 0, i * h), mix=lambda v, i=i: .15 + .35 * smoothstep(i * h + .03, i * h, v[:, 2])), lathe('wood', [(r + .003, h * .56 + i * h), (r + .003, h * .30 + i * h)], Q(30, 11), mix=.2)]
    z = n * h
    out.append(lathe('woodPale', Q([(0, z + .050), (r * .40, z + .044), (r * .80, z + .024), (r * .98, z)], [(0, z + .050), (r * .70, z + .032), (r * .98, z)]), Q(30, 11), mix=.05))
    return out + ([post('wood', (0, 0, z + .044), (0, 0, z + .075), .020, .026, Q(10, 5), k=2)] if lid_ else []) + ([ring2('wood', (0, 0), r * .60, .010, z + .041)] if not LIGHT[0] else [])


def gas_bottle(slot='leaf', h=.56, r=.115):
    out = [lathe(slot, Q([(.030, h), (.050, h - .020), (r * .80, h - .055), (r, h - .110), (r, .05), (r * .94, .02), (r * .90, 0)], [(.040, h), (r * .86, h - .06), (r, h - .12), (r * .92, 0)]), Q(24, 9), mix=lambda v: .5 * smoothstep(.12, 0, v[:, 2]))]
    out += [lathe('metalDark', Q([(r * .52, h - .030), (r * .54, h + .066), (r * .58, h + .074), (r * .62, h + .070), (r * .64, h - .030)], [(r * .54, h - .030), (r * .58, h + .074), (r * .64, h - .035)]), Q(20, 8), mix=.1), lathe('metalDark', [(0, h + .040), (.022, h + .038), (.024, h - .01)], Q(12, 6), mix=.3), lathe('trim', [(r + .002, h * .52), (r + .002, h * .44)], Q(24, 9))]
    return out


def water_jar(r=.23, h=.40, slot='pot'):
    """a big glazed jar with a wooden lid"""
    out = [lathe(slot, Q([(r * .70, h), (r * .78, h + .004), (r * .80, h - .024), (r * .92, h * .78), (r, h * .56), (r * .86, h * .22), (r * .62, 0)], [(r * .72, h), (r * .80, h - .01), (r, h * .60), (r * .62, 0)]), Q(32, 12), mix=lambda v: .10 + .55 * smoothstep(h * .55, 0, v[:, 2]))]
    out.append(lathe('trim', [(r * 1.004, h * .60), (r * .975, h * .47)], Q(32, 12), mix=.4))
    return out + slab('woodPale', disc(r * .80, Q(28, 11)), h - .002, h + .026, .008, mix=.15) + slab('wood', rect(r * .9, .045, .010, 1), h + .026, h + .050, .006)


def pickle_jar(slot='pot', r=.090, h=.20):
    out = [lathe(slot, Q([(r * .55, h * .92), (r * .62, h * .84), (r * .95, h * .62), (r, h * .42), (r * .66, 0)], [(r * .58, h * .90), (r, h * .5), (r * .66, 0)]), Q(22, 8), mix=lambda v: .1 + .5 * smoothstep(h * .5, 0, v[:, 2])), lathe('red', Q([(0, h), (r * .50, h * .985), (r * .66, h * .90), (r * .72, h * .80)], [(0, h), (r * .72, h * .82)]), Q(18, 8))]
    return out + ([lathe('rope', [(r * .64, h * .86), (r * .66, h * .82)], Q(18, 8))] if not LIGHT[0] else [])


def stool_stack(n=5, slot='red', w=.27):
    """round-cornered plastic stools, one in the other"""
    out, h, k = [], .30, .052
    for i in range(n):
        z = i * k; O = rect(w, w, .050, Q(5, 2)); O2 = rect(w * 1.16, w * 1.16, .050, Q(5, 2))
        if i == 0:
            out.append(skin(slot, [np.c_[O2(0)[0], np.zeros(len(O2(0)[0]))], np.c_[O(0)[0], np.full(len(O(0)[0]), h - .02)]], [np.c_[O2(0)[1], np.full(len(O2(0)[0]), .1)], np.c_[O(0)[1], np.full(len(O(0)[0]), .1)]], np.repeat([.65, .15], len(O(0)[0]))))
        out += slab(slot, O, z + h - .040, z + h, .012, .008, mix=.0 + .12 * (i % 2))
    return out + [cap('kick', np.c_[disc(.024, Q(12, 6))(0)[0], np.full(Q(12, 6), h + (n - 1) * k + .001)], mix=.3)]


def drink_crates(n=3, slots=('red', 'gold', 'water'), w=.38, d=.28, h=.20):
    """plastic crates of glass bottles on top of each other"""
    out = []
    for i in range(n):
        O = rect(w, d, .014, 1); z = i * h; s = slots[i % len(slots)]
        out.append(solid(s, O, Q([(.004, z, 1, 0), (.004, z + h * .30, 1, 0), (.0, z + h * .32, 1, .2), (.0, z + h - .010, 1, .1), (.004, z + h - .004, .5, .9), (.016, z + h - .004, -.2, 1), (.016, z + .04, -1, 0)], [(.0, z, 1, 0), (.0, z + h - .004, 1, .1), (.016, z + h - .004, -.3, 1), (.016, z + .04, -1, 0)]), lambda v, z=z: .10 + .45 * smoothstep(z + h * .5, z, v[:, 2])))
    z = (n - 1) * h
    out.append(cap(slots[(n - 1) % len(slots)], np.c_[rect(w - .03, d - .03, .01, 1)(0)[0], np.full(8, z + .045)], mix=.7))
    for i in range(4):
        for j in range(3):
            if LIGHT[0] and (i + j) % 2:
                continue
            out += move(bottle(('leafDark', 'crisp')[(i + j) % 2], .21, .027), t=((i - 1.5) * w * .235, (j - 1) * d * .29, z + .046))
    return out


def basins(n=3, r=.21, slots=('red', 'trim', 'water')):
    """enamel basins in a pile"""
    out = []
    for i in range(n):
        z = i * .030; q = r * (1 - .02 * i)
        out.append(lathe(slots[i % 3], Q([(q * .66, z + .012), (q * .74, z + .022), (q * .94, z + .100), (q, z + .108), (q * 1.02, z + .100), (q * .76, z), (q * .70, z)], [(q * .70, z + .014), (q * .96, z + .106), (q * 1.02, z + .100), (q * .72, z)]), Q(30, 11), mix=.05))
    z = (n - 1) * .030
    return out + [cap(slots[(n - 1) % 3], np.c_[disc(r * .70, Q(24, 10))(0)[0], np.full(Q(24, 10), z + .014)], mix=.25)] + [lathe('kick', [(r * 1.0, z + .1095), (r * 1.022, z + .103)], Q(30, 11), mix=.2)]


def cooler(slot='water', w=.50, d=.34, h=.34):
    """an ice box with a white lid"""
    out = slab(slot, rect(w, d, .040, Q(4, 1)), 0, h, .010, .012, mix=dark(0, .12, .5)) + slab('trim', rect(w + .02, d + .02, .045, Q(4, 1)), h, h + .055, .020, .006)
    return out + slab('trim', rect(w * .34, .040, .012, 1, at=(0, 0)), h + .055, h + .075, .006)


# ------------------------------------------------------------------ outside: an old lane
def shed(w=2.6, d=1.5, h=1.05, slot='brick', roof='wain', seed=1):
    """the low house next door seen from above: walls and a corrugated roof; front = -y"""
    out = []
    a, b = w / 2, d / 2
    for (x0, y0), (x1, y1), n in (((-a, -b), (a, -b), (0, -1, 0)), ((a, -b), (a, b), (1, 0, 0)), ((-a, b), (-a, -b), (-1, 0, 0))):
        out.append(quad(slot, [(x0, y0, 0), (x1, y1, 0), (x1, y1, h), (x0, y0, h)], n, np.array([.6, .6, .1, .1])))
    m = max(int(w / Q(.13, .26)), 3); e = .12
    rise = .26
    x = np.linspace(-a - e, a + e, 2 * m + 1); z = np.where(np.arange(2 * m + 1) % 2, .030, 0.)
    G = [np.c_[x, np.full(len(x), y), h + z + k] for y, k in ((-b - e, .0), (b + e, rise))]
    n = np.where(np.arange(2 * m + 1) % 2, 0, 0.)
    out.append(skin(roof, G, np.tile(unit(V(0, -.18, 1)[None])[0], (2, len(x), 1)), np.tile(np.where(np.arange(2 * m + 1) % 2, .0, .55), 2), False))
    return out




def pot_row(L=1.6, seed=0, n=None):
    """mixed pots along a wall: pointed leafy rosettes, tall spikes & tiny 5-petal flowers (ZERO round green balls!)"""
    rng, out = np.random.default_rng(seed), []
    n = n or max(int(L / .30), 2)
    for i in range(n):
        sc = float(rng.uniform(1.0, 1.45))
        ps = ('pot', 'trim', 'water')[int(rng.integers(0, 3))]
        k = ('leafy', 'bloom_leafy', 'spike')[int(rng.integers(0, 3))]
        tx = ((i - (n - 1) / 2) * L / n, float(rng.uniform(-.05, .05)), 0)
        if k == 'bloom_leafy':
            import redesign_kit_v2 as V2
            p_base = pot(.085 * sc, .125 * sc, ps)
            fc = ('red', 'gold', 'petalA')[(seed + i) % 3]
            p_top = V2.leafy_shrub_tuft(at=(0, 0, .115 * sc), r=.18 * sc, h=.20 * sc, n_outer=5, n_inner=3, flowers=[(.03 * sc, -.03 * sc, .19 * sc, .046 * sc, fc), (-.04 * sc, .03 * sc, .17 * sc, .040 * sc, 'trim')], seed=seed + i)
            out += move(p_base + p_top, t=tx)
        else:
            out += move(pot_plant(k, sc, seed + i, ps), t=tx)
    return out


def aircon(w=.62, h=.40, d=.26):
    """the box of an air conditioner on the ground, fan to the front"""
    out = slab('trim', rect(w, d, .020, Q(3, 1)), .03, h, .010, .006, mix=dark(.03, .12, .4))
    return out + stand_up([dot('slate', (-w * .14, h * .52), h * .36, .003, Q(24, 12), .3), ring2('trim', (-w * .14, h * .52), h * .22, .012, .006), ring2('trim', (-w * .14, h * .52), h * .34, .014, .006), dot('trim', (-w * .14, h * .52), h * .07, .008, 10), line('slate', [(w * .30, h * .24), (w * .30, h * .82)], .030, .003, .5)], (0, -d / 2, 0))


def flower_tiles(s, spots, z=.0, size=.5, slots=('pave', 'paveB', 'line'), to='solid'):
    """old patterned cement tiles, four to a cell: a dark lozenge, a pale flower in its middle, quarters in the corners. spots = cells"""
    out = getattr(s, to)
    g = .005
    for c, r in spots:
        for i in range(2):
            for j in range(2):
                m = s.xy(c + .25 + .5 * i, r + .25 + .5 * j); a = size * T / 2 - g
                out.append(quad(slots[0], [(m[0] - a, m[1] - a, z), (m[0] + a, m[1] - a, z), (m[0] + a, m[1] + a, z), (m[0] - a, m[1] + a, z)], (0, 0, 1), .10 * ((c * 2 + i + r * 2 + j) % 2) + .06 * ((c * 7 + r * 5) % 3)))
                q = a * .74
                out.append(quad(slots[1], [(m[0], m[1] - q, z + .0010), (m[0] + q, m[1], z + .0010), (m[0], m[1] + q, z + .0010), (m[0] - q, m[1], z + .0010)], (0, 0, 1), .06 * ((c + r + i) % 3)))
                k = a * .30
                out.append(quad(slots[2], [(m[0] - k, m[1] - k, z + .0020), (m[0] + k, m[1] - k, z + .0020), (m[0] + k, m[1] + k, z + .0020), (m[0] - k, m[1] + k, z + .0020)], (0, 0, 1), .1))


def stairs(s, x0, x1, z0, z1, n, top, rail=.42, slot='woodPale', side='wood'):
    """wooden stairs in cells: up from z0 (front) to z1 (back), between x0 and x1; a handrail along x0"""
    d = (z0 - z1) / n
    for i in range(n):
        za, h = z0 - d * i, top * (i + 1) / n
        a, b = s.xy(x0, za), s.xy(x1, za - d)
        s.solid += [quad(slot, [(a[0], a[1], h), (b[0], a[1], h), (b[0], b[1], h), (a[0], b[1], h)], (0, 0, 1), .05 + .10 * (i % 2)),
                    quad(side, [(a[0], a[1], 0), (b[0], a[1], 0), (b[0], a[1], h - .02), (a[0], a[1], h - .02)], (0, -1, 0), np.array([.7, .7, .25, .25])),
                    quad(slot, [(a[0], a[1] - .012, h - .030), (b[0], a[1] - .012, h - .030), (b[0], a[1] - .012, h), (a[0], a[1] - .012, h)], (0, -1, 0), .25),
                    quad(slot, [(a[0], a[1] - .012, h), (b[0], a[1] - .012, h), (b[0], a[1], h), (a[0], a[1], h)], (0, 0, 1), .05 + .10 * (i % 2)),
                    quad(side, [(a[0], b[1], 0), (a[0], a[1], 0), (a[0], a[1], h), (a[0], b[1], h)], (-1, 0, 0), np.array([.7, .7, .1, .1]))]
    pts = []
    for i in range(0, n, Q(1, 2)):
        za, h = z0 - d * (i + .5), top * (i + 1) / n
        q = s.xy(x0, za); s.solid.append(post(side, (q[0] + .035, q[1], h), (q[0] + .035, q[1], h + rail), .014, .014, Q(9, 4), k=2, mix=.1))
    a, b = s.xy(x0, z0 - d * .5), s.xy(x0, z1 + d * .5)
    s.solid.append(rope(side, np.array([(a[0] + .035, a[1] - .10, top / n + rail - .06), (a[0] + .035, a[1], top / n + rail), (b[0] + .035, b[1], top + rail), (b[0] + .035, b[1] + .10, top + rail)]), np.repeat(V(1, 0, 0)[None], 4, 0), .026, Q(9, 5), False))
    q = s.xy(x0, z0); s.solid += move(slab(side, rect(.085, .085, .012, 1), 0, .60, .012), t=(q[0] + .035, q[1] - .02, 0)) + [blob(side, (q[0] + .035, q[1] - .02, .635), (.046, .046, .044), Q(14, 7), Q(8, 4), low=-.8, mix=.1)]


# ------------------------------------------------------------------ the banquet in the lane
def stripes(prim, u0, u1, z0, z1, w=.17, slots=('red', 'trim', 'water', 'trim'), d=.010, sag=.0):
    """a sheet of striped canvas hung in front of a stretch of wall: upright stripes, and folds as soft light and dark"""
    n = max(int(round((u1 - u0) / w)), 1)
    out, n_ = [], prim.dirs(np.array(prim.L / 2))[1]
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        p = [(*prim.at(np.array(a), d), z0), (*prim.at(np.array(b), d), z0), (*prim.at(np.array(b), d), z1), (*prim.at(np.array(a), d), z1)]
        out.append(quad(slots[i % len(slots)], p, n_, np.array([.30, .05, .05, .30]) if i % 2 else np.array([.10, .34, .34, .10])))
    return out


def old_door(w=.84, h=1.18, slot='wain', couplets=True):
    """flat, lower edge at y = 0: a closed wooden double door of an old house, red paper on both leaves and beside it"""
    out = box('woodDark', w + .13, .065, .050, 0, h + .032, 0, .010, 1) + [p for s in (-1, 1) for p in box('woodDark', .065, h, .046, s * (w / 2 + .032), h / 2, 0, .010, 1)]
    for s in (-1, 1):
        x = s * w / 4
        out += box(slot, w / 2 - .008, h, .020, x, h / 2, 0, .006, 1, .1)
        out += box(slot, w / 2 - .12, h * .34, .030, x, h * .24, 0, .010, 1, .35) + box(slot, w / 2 - .12, h * .40, .030, x, h * .70, 0, .010, 1, .35)
        out += move(red_diamond(.105), t=(x, h * .70, .030)) + [ring2('gold', (s * .045, h * .47), .020, .010, .034, n=Q(14, 7))]
        if couplets:
            X = s * (w / 2 + .155)
            out += [cap('red', [(X - .055, h * .10, .006), (X + .055, h * .10, .006), (X + .055, h * .93, .006), (X - .055, h * .93, .006)], (0, 0, 1), .0)]
            out += [line('gold', [(X - .022 + .008 * (i % 2), h * (.24 + .19 * i)), (X + .024, h * (.22 + .19 * i))], .016, .0075, .1) for i in range(4)] + [line('gold', [(X, h * (.19 + .19 * i)), (X - .006 * (i % 2), h * (.30 + .19 * i))], .014, .0080, .1) for i in range(4)]
    return out + box('mortar', w + .30, .060, .100, 0, .030, 0, .012, 1)


def laundry(a, b, seed=0, h=.42):
    """washing on a line between two spots (world)"""
    rng = np.random.default_rng(seed); a, b = V(*a), V(*b); L = np.linalg.norm(b - a); t = (b - a) / L; n = V(t[1], -t[0], 0)
    out = [post('trim', a, b, .006, .006, Q(6, 3), k=2)]
    x = .12
    while x < L - .30:
        w, k = rng.uniform(.24, .34), int(rng.integers(0, 3)); s = ('trim', 'water', 'red', 'gold', 'wain')[int(rng.integers(0, 5))]; hh = h * rng.uniform(.7, 1)
        q = {0: [(0, -hh), (w, -hh), (w, 0), (0, 0)], 1: [(w * .18, -hh), (w * .82, -hh), (w * .82, -hh * .42), (w * 1.05, -hh * .48), (w * .95, 0), (w * .05, 0), (-w * .05, -hh * .48), (w * .18, -hh * .42)], 2: [(0, -hh), (w * .42, -hh), (w * .50, -hh * .35), (w * .58, -hh), (w, -hh), (w * .92, 0), (w * .08, 0)]}[k]
        for sg in (1, -1):
            c = [a + t * (x + u) + V(0, 0, v) + n * .0015 * sg for u, v in q]
            if k == 0 or k == 1:
                out.append(P_(s, c if sg > 0 else c, [(0, i, i + 1) if sg > 0 else (0, i + 1, i) for i in range(1, len(c) - 1)] if k == 0 else ([(0, 1, 2), (0, 2, 7), (2, 3, 4), (2, 4, 5), (2, 5, 7), (7, 5, 6)] if sg > 0 else [(0, 2, 1), (0, 7, 2), (2, 4, 3), (2, 5, 4), (2, 7, 5), (7, 6, 5)]), np.tile(n * sg, (len(c), 1)), .12))
            else:
                f = [(0, 1, 6), (1, 2, 6), (2, 5, 6), (2, 3, 4), (2, 4, 5)]
                out.append(P_(s, c, f if sg > 0 else [(i, k_, j) for i, j, k_ in f], np.tile(n * sg, (len(c), 1)), .12))
        x += w + rng.uniform(.08, .20)
    return out


def water_tank(r=.36, h=.62):
    """the steel tank on every roof here"""
    out = [post('metalDark', (math.cos(q) * r * .7, math.sin(q) * r * .7, .22), (math.cos(q) * r * .8, math.sin(q) * r * .8, 0), .020, .020, Q(8, 3), k=2) for q in (.8, 2.4, 3.9, 5.5)]
    p = [(0, .22 + h + .12), (r * .22, .22 + h + .11), (r * .24, .22 + h + .07), (r * .80, .22 + h)]
    for i in range(Q(4, 2)):
        z = .22 + h - i * h / Q(4, 2); p += [(r, z - .03), (r, z - h / Q(4, 2) + .05), (r * .97, z - h / Q(4, 2) + .02)]
    return out + [lathe('metal', p, Q(34, 14), mix=lambda v: .55 * smoothstep(.22 + h * .6, .22, v[:, 2]))]


def tent_pole(h=1.55, slot='trim'):
    """a pole of the tent in a foot of cast concrete"""
    return [lathe('roadDeep', Q([(0, .10), (.095, .10), (.115, .085), (.125, 0)], [(0, .10), (.105, .095), (.125, 0)]), Q(24, 10)), post(slot, (0, 0, h), (0, 0, .09), .026, .026, Q(14, 6), k=2)]


def folded_table(r=.46):
    """a round table top leaning on the wall behind it, seen from the front; lower edge at 0"""
    a = math.radians(14)
    R = np.array([[1, 0, 0], [0, math.sin(a), -math.cos(a)], [0, math.cos(a), math.sin(a)]])
    m = Q(40, 16)
    return move([solid('red', disc(r, m), Q([(.0, 0, 1, -.2), (-.002, .012, 1, 0), (.0, .024, 1, .3), (.008, .028, .2, 1)], [(.0, 0, 1, 0), (.002, .028, .4, 1)]), .1), cap('petalA', np.c_[disc(r - .008, m)(0)[0], np.full(m, .028)], (0, 0, 1), .0), ring2('red', (0, 0), r * .80, .018, .0295, n=m)], R, (0, .0, r * math.cos(a)))


def moped(slot='red'):
    """the scooter of shop_parts_2.py without the pizza on its box"""
    return [p for p in scooter(slot) if not (p.v[:, 2].min() > .628 and np.ptp(p.v[:, 2]) < 1e-6 and p.v[:, 0].max() < -.28)]
