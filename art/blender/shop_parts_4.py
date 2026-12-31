"""Things for the shops on a pier (5-5) and those after it. Same rules as shop_parts.py: standing parts have their origin on the floor, front = -y; `flat` parts are for a wall."""
from shop_parts_3 import *
from shop_parts import dark
from dining import T


# ------------------------------------------------------------------ boards on the floor
def planks(s, x0, z0, x1, z1, along='z', w=.19, z=.0, slots=('pave', 'paveB'), seed=0, long=(1.6, 2.9), gap=.007, to='solid', keep=lambda x, y: True):
    """a deck in cells: boards side by side, cut to random lengths. along = the way they run. keep(x, y) = metres, where a piece may lie"""
    r = np.random.default_rng(seed)
    a0, a1, b0, b1 = (x0, x1, z0, z1) if along == 'z' else (z0, z1, x0, x1)          # a = across the boards, b = along them
    n = max(int(round((a1 - a0) * T / w)), 1)
    out = getattr(s, to)
    for i in range(n):
        p, q = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        b, first = b0, True
        while b < b1 - 1e-6:
            L = r.uniform(*long) / T * (r.uniform(.35, 1) if first else 1); e = b + L
            first = False
            if b1 - e < .5 / T:
                e = b1
            c = [s.xy(*k) for k in (((p, b), (q, b), (q, e), (p, e)) if along == 'z' else ((b, p), (e, p), (e, q), (b, q)))]
            m = np.mean(c, 0)
            if keep(*m):
                c = np.array(c); d = np.abs(c[0] - m) - gap / 2
                out.append(quad(slots[int(r.random() < .45)], [(m[0] + u * d[0], m[1] + v * d[1], z) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (0, 0, 1), r.uniform(0, .5)))
            b = e


# ------------------------------------------------------------------ on the walls
def shutter(w=.25, h=1.10, slot='cab', n=9):
    """flat: a louvred shutter, middle at (0, 0)"""
    out = box(slot, w, h, .026, 0, 0, 0, .008, 1, .0)
    n = Q(n, 5)
    for i in range(n):
        y = -h / 2 + .07 + (h - .14) * (i + .5) / n; k = (h - .14) / n
        out.append(quad(slot, [(-w / 2 + .035, y - k * .42, .0275), (w / 2 - .035, y - k * .42, .0275), (w / 2 - .035, y + k * .42, .0275), (-w / 2 + .035, y + k * .42, .0275)], (0, 0, 1), np.array([.0, .0, .85, .85])))
    return out


def wheel(R=.24, slot='wood'):
    """flat: a ship's wheel"""
    out = [solid(slot, disc(R * .72, Q(32, 14)), Q([(0, .012, 1, 0), (0, .030, 1, .4), (.008, .036, .2, 1), (.034, .036, -.2, 1), (.042, .012, -1, .2)], [(0, .012, 1, 0), (.004, .036, .5, 1), (.042, .030, -.6, .6)]), .05), dot('gold', (0, 0), R * .17, .046, Q(18, 8), .1)]
    for i in range(8):
        a = i * math.tau / 8 + .2; c, s = math.cos(a), math.sin(a)
        out += [post(slot, (c * R * .12, s * R * .12, .026), (c * R * 1.0, s * R * 1.0, .026), .011, .012, Q(9, 4), k=2, mix=.15), blob(slot, (c * R * 1.0, s * R * 1.0, .026), (.017, .017, .015), Q(9, 5), Q(5, 3), low=-1, mix=.05)]
    return out + [solid('gold', disc(R * .20, Q(18, 8)), [(0, .010, 1, 0), (0, .040, 1, .3), (.010, .046, .1, 1)], .3)]


def anchor(h=.46, slot='wainDeep'):
    """flat: an iron anchor with a rope through its ring"""
    out = [line(slot, [(0, -h * .46), (0, h * .32)], .040, .020, .0), line(slot, [(-h * .20, h * .22), (h * .20, h * .22)], .034, .022, .0), ring2(slot, (0, h * .41), h * .075, .020, .020)]
    a = np.linspace(math.pi * 1.06, math.pi * 1.94, Q(17, 9))
    out.append(line(slot, np.stack([np.cos(a) * h * .36, np.sin(a) * h * .36 - h * .10], 1), .042, .021, .0))
    for q in (-1, 1):
        x, y = q * h * .355, -h * .165
        out.append(cap(slot, [(x - h * .085, y, .022), (x + h * .085, y, .022), (x + q * h * .03, y + h * .15, .022)], (0, 0, 1), .0))
    return out + [line('rope', [(h * .05, h * .42), (h * .22, h * .34), (h * .14, h * .05), (-h * .06, -h * .10), (h * .05, -h * .30)], .018, .030, .1)]


def cone_sign(h=.62):
    """flat: a big ice-cream cone with three scoops"""
    w = h * .22
    out = [solid('petalB', lambda i=0.: (np.array([(0, -h * .5 + i * 2), (w - i, h * .06 - i), (-w + i, h * .06 - i)]), unit(np.array([(0, -1.), (1, .3), (-1, .3)]))), [(0, 0, 1, 0), (0, .040, 1, .2), (.006, .046, .2, 1)], .55), cap('petalB', [(0, -h * .5 + .012, .046), (w - .006, h * .06 - .006, .046), (-w + .006, h * .06 - .006, .046)], (0, 0, 1), .55)]
    for k in range(3) if not LIGHT[0] else ():
        out += [line('pot', [(-w * .8 + k * w * .5, h * .04), (w * .10 + k * w * .28, -h * .36 + k * h * .10)], .007, .047, .2), line('pot', [(w * .8 - k * w * .5, h * .04), (-w * .10 - k * w * .28, -h * .36 + k * h * .10)], .007, .047, .2)]
    for x, y, r, s in ((-w * .52, h * .14, h * .150, 'petalA'), (w * .52, h * .14, h * .150, 'trim'), (0, h * .32, h * .155, 'leafB')):
        out.append(blob(s, (x, y, .030), (r, r, .062), Q(20, 9), Q(8, 4), low=-.2, mix=.05))
    return out + [blob('red', (.01, h * .50, .050), (.030, .030, .028), Q(10, 6), Q(6, 3), low=-.4, mix=0)]


def starfish_flat(r=.08, slot='petalA'):
    """flat: a starfish on the wall"""
    return starfish(r, slot)


def rods(n=4, h=1.25):
    """fishing rods and a net standing in a barrel"""
    out = barrel(.135, .34)
    for i in range(n):
        a = i * 2.1 + .5; x, y = math.cos(a) * .050, math.sin(a) * .050; k = h * (.86 + .14 * ((i * 7) % 3) / 2)
        out += [post('woodPale' if i % 2 else 'woodDark', (x, y, .22), (x * 1.9 - .05, y * 1.9 + .05, k), .011, .005, Q(8, 4), k=2), post('red' if i % 2 else 'gold', (x * 1.35, y * 1.2 + .005, .42), (x * 1.60, y * 1.3 + .010, .53), .016, .016, Q(8, 4), k=2)]
    return out


def fish(L=.24, slot='water', at=(0, 0, 0), yaw=0):
    """one fish lying on its side"""
    b = [blob(slot, (0, 0, .022), (L * .40, L * .17, .026), Q(14, 8), Q(6, 3), low=-.4, mix=lambda v: .7 * smoothstep(-.0, .06, v[:, 1])), cap(slot, [(L * .34, 0, .026), (L * .56, -L * .15, .020), (L * .50, 0, .022), (L * .56, L * .15, .020)], (0, 0, 1), .5), dot('slate', (-L * .26, L * .03), L * .030, .0465, 6)]
    return move(b, turn(yaw), at)


def fish_box(w=.46, d=.32, h=.15, slot='trim', seed=1):
    """an open box of ice with fish on top; goods for corners, not a crate the cooks take from"""
    O = rect(w, d, .012, 1)
    out = [solid(slot, O, [(0, 0, 1, 0), (0, h, 1, .1), (.016, h, -.1, 1), (.016, .05, -1, .2)], lambda v: .5 * smoothstep(h, 0, v[:, 2])), cap('foam', np.c_[O(.016)[0], np.full(len(O(0)[0]), h - .030)], mix=.1)]
    for i in range(3):
        out += fish(.25, ('water', 'petalA', 'water')[i], ((i - 1) * w * .27, .01 * (-1) ** i, h - .032), math.pi / 2 + .12 * (-1) ** i)
    return out


def rail_rope(pts, h=.36, sag=.05, post_slot='woodDark', r=.040, sea=-.34):
    """round posts with two ropes between them, for the edge of a jetty. pts in metres; the posts reach down into the water"""
    out = []
    for x, y in pts:
        out += [lathe(post_slot, Q([(0, h + .030), (r * .7, h + .026), (r, h + .008), (r, sea)], [(0, h + .030), (r, h + .012), (r, sea)]), Q(16, 7), (x, y, 0), mix=lambda v: .7 * smoothstep(.05, sea, v[:, 2])), lathe('rope', [(r + .006, h - .030), (r + .006, h - .085)], Q(16, 7), (x, y, 0), mix=.2)]
    t = np.linspace(0, 1, Q(11, 5))
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a), np.array(b)
        n = unit((b - a)[None])[0]; n = V(-n[1], n[0], 0)
        for z in Q((h - .055, h * .48), (h - .055,)):
            c = np.c_[a + (b - a) * t[:, None], z - sag * 4 * t * (1 - t)]
            out.append(rope('rope', c, np.repeat(n[None], len(c), 0), .011, Q(7, 4), False, mix=.15))
    return out


def oil_can(slot='gold', w=.17, d=.12, h=.24):
    """a tin of frying oil with a handle"""
    out = slab(slot, rect(w, d, .016, Q(3, 1)), 0, h, .010, .006, mix=dark(0, .06, .5)) + slab('trim', rect(w * .30, w * .30, .010, 1, at=(w * .22, 0)), h, h + .022, .004)
    out.append(rope('metalDark', np.array([(-w * .36, 0, h), (-w * .30, 0, h + .034), (w * .02, 0, h + .034), (w * .08, 0, h)]), np.repeat(V(0, 1, 0)[None], 4, 0), .008, Q(7, 4), False))
    return out + stand_up([dot('trim', (0, h * .50), w * .27, .002), blob('crisp', (0, h * .48, .001), (w * .13, w * .17, .004), Q(10, 6), Q(4, 2), low=0, mix=0)], (0, -d / 2, 0))


def easel_2(h=.50, w=.30, kind='fish'):
    """the folding board of shop_parts.easel with another drawing on it: fish, bowl or lunch box"""
    a = math.radians(14)
    f = framed(w, h, .020, .028); z = .020 * .35 + .0016
    t = np.linspace(0, math.tau, Q(25, 12)); u = np.linspace(math.pi, math.tau, Q(13, 7))
    if kind == 'fish':
        f += [line('chalk', np.stack([np.cos(t) * .072 - .016, np.sin(t) * .040 + .070], 1), .010, z), line('chalk', [(.056, .070), (.094, .102), (.094, .038), (.056, .070)], .009, z), dot('chalk', (-.056, .080), .008, z)]
    elif kind == 'bowl':
        f += [line('chalk', np.stack([np.cos(u) * .078, np.sin(u) * .066 + .070], 1), .010, z), line('chalk', [(-.092, .072), (.092, .072)], .012, z)] + [line('chalk', [(x, .096), (x + .010, .118), (x - .002, .142)], .008, z, .2) for x in (-.034, 0, .034)]
    else:
        f += [line('chalk', [(-.085, .026), (.085, .026), (.085, .124), (-.085, .124), (-.085, .026)], .010, z), line('chalk', [(.010, .026), (.010, .124)], .008, z), line('chalk', [(.010, .072), (.085, .072)], .008, z), dot('red', (-.038, .076), .015, z)]
    f += [line('chalk', [(-w * .30, -h * .16), (w * .24, -h * .16)], .011, z, .2), line('chalk', [(-w * .20, -h * .27), (w * .16, -h * .27)], .011, z, .4)]
    return move(stand_up(f), sdf.rot((1, 0, 0), -a), (0, -.075, h / 2)) + move(box('wood', w, h, .014, 0, 0, 0, .004, 1, .4), sdf.rot((1, 0, 0), a) @ sdf.rot((0, 0, 1), math.pi) @ FACE, (0, .075, h / 2 - .004)) \
        + move([quad('woodDark', [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], (0, 0, 1), .3)], sdf.rot((1, 0, 0), a) @ FACE, (0, .066, h / 2 - .004)) + move(slab('wood', rect(w * .92, .060, .010, 2), -.016, .0, .005), t=(0, .0, h * .985))
