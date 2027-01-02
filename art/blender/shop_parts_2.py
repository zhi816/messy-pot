"""More things for the shops, first needed by 4-2, 4-3 and 5-2. Same rules as shop_parts.py: standing parts have their origin on the floor, front = -y; `flat` parts are for a wall."""
from shop_parts import *
from shop_parts import dark


# ------------------------------------------------------------------ inside: an old corner shop
def jukebox(h=.62, w=.40, d=.27):
    """round shoulders, glowing tubes, a grille: clearly not a counter"""
    k = Q(15, 7)
    a = np.linspace(0, math.pi, k)

    def O(i=0.0):
        r = w / 2 - i
        p = np.vstack([[(r, i)], np.stack([np.cos(a) * r, h - w / 2 + np.sin(a) * r], 1), [(-r, i)]])
        n = np.vstack([[(1, 0)], np.stack([np.cos(a), np.sin(a)], 1), [(-1, 0)]])
        return p, n
    e = Q(.018, .014)
    body = [solid('wood', O, Q([(0, -d / 2, 1, 0), (0, d / 2 - e, 1, .1), (e * .3, d / 2 - e * .3, .7, .7), (e, d / 2, .1, 1)], [(0, -d / 2, 1, 0), (0, d / 2 - e, 1, .2), (e, d / 2, .3, 1)]), lambda v: .5 * smoothstep(.16, .0, v[:, 1])), cap('wood', np.c_[O(e)[0], np.full(k + 2, d / 2)])]
    z = d / 2

    def tube(r, slot, t, m):                                                       # arches of light, one inside the other
        p = np.vstack([[(r, .17, z)], np.stack([np.cos(a) * r, h - w / 2 + np.sin(a) * r, a * 0 + z], 1), [(-r, .17, z)]])
        return rope(slot, p, np.repeat(V(0, 0, 1)[None], len(p), 0), t, Q(8, 4), False, mix=m)
    out = body + [tube(w / 2 - .036, 'gold', .013, .0), tube(w / 2 - .068, 'red', .012, .1)]
    out += box('bulb', .19, .120, .010, 0, h - w / 2 - .005, z, .008, 1) + [dot('slate', (0, h - w / 2 + .10), .052, z + .003), dot('gold', (0, h - w / 2 + .10), .018, z + .0045)]
    for i in range(3):
        out += box(('wain', 'gold', 'trim')[i], .046, .070, .006, (i - 1) * .056, h - w / 2 - .010, z + .010, .003, 1)
    out += box('woodDark', .27, .150, .008, 0, .110, z, .010, 1, .2)
    out += [p for i in range(Q(7, 5)) for p in box('gold', .010, .126, .008, (i - (Q(7, 5) - 1) / 2) * Q(.036, .050), .110, z + .008, .003, 1, .15)]
    return stand_up(out)


def dresser(w=.72, d=.36, h=1.46, seed=2):
    """tall cupboard: doors below, open shelves with crockery above, a cornice"""
    m, y = .52, d / 2
    out = slab('woodDark', rect(w - .04, d - .05, .010, 1, at=(0, .010)), 0, .060, .004)
    out += slab('wood', rect(w, d, .012, Q(3, 1)), .055, m, .006, .006) + slab('wood', rect(w + .030, d + .024, .012, Q(3, 1)), m, m + .034, .008, .006, mix=.25)
    for x in (-1, 1):
        out += stand_up(box('woodPale', w / 2 - .050, m - .150, .012, x * (w / 4 - .004), (m + .070) / 2 - .008, 0, .010, 1, .12) + [blob('knob', (x * .042, .30, .022), (.013, .013, .013), Q(10, 5), Q(6, 3), low=-1, mix=0)], (0, -y, 0))
    b, t = d * .62, .024                                                          # upper part, set back
    yb = y - b / 2
    for x in (-1, 1):
        out += slab('wood', rect(t, b, .004, 1, at=(x * (w / 2 - t / 2 - .010), yb)), m + .034, h, .003, mix=.1)
    out += [quad('woodDark', [(-w / 2 + .02, y - .012, m), (w / 2 - .02, y - .012, m), (w / 2 - .02, y - .012, h), (-w / 2 + .02, y - .012, h)], (0, -1, 0), .15)]
    zs = (m + .034, m + .034 + (h - m) * .36, m + .034 + (h - m) * .70)
    for z in zs[1:]:
        out += slab('wood', rect(w - .04, b - .01, .004, 1, at=(0, yb)), z - .018, z, .004, .004, mix=.05)
    out += slab('wood', rect(w + .040, b + .040, .014, Q(3, 1), at=(0, yb - .008)), h - .012, h + .034, .012, .008, mix=.2)
    put = lambda p, x, z, dy=0.0: move(p, t=(x, yb - .02 + dy, z))
    out += put(plates(8, .062), -.20, zs[0]) + put(bowls(3, .055), -.03, zs[0]) + put(jar(.040, .100, fill='red'), .12, zs[0]) + put(jar(.040, .080, fill='gold'), .22, zs[0])
    for i, x in enumerate((-.22, -.08, .06, .20)):                                 # plates on edge against the back
        out += move([lathe('trim', Q([(0, .006), (.052, .006), (.074, .016), (.078, .012), (.060, 0)], [(0, .006), (.078, .016), (.060, 0)]), Q(22, 9)), lathe(('wain', 'red')[i % 2], [(.050, .0078), (.058, .0100)], Q(22, 9))], FACE @ sdf.rot((1, 0, 0), -.22), (x, y - .050, zs[1] + .080))
    out += put(bottle('leafDark', .19, .028), -.22, zs[2]) + put(bottle('crisp', .18, .026), -.13, zs[2]) + put(basket(.20, .12, .10), .06, zs[2]) + put(jar(.036, .090, fill='leafB'), .23, zs[2])
    return out


def barrel(r=.150, h=.34):
    """a wine barrel standing on end"""
    out = [lathe('wood', Q([(r * .80, h - .014), (r * .84, h), (r * .90, h - .006), (r, h * .56), (r, h * .44), (r * .88, 0)], [(r * .82, h - .010), (r * .88, h), (r, h * .5), (r * .88, 0)]), Q(28, 10), mix=lambda v: .12 + .5 * smoothstep(.10, 0, v[:, 2])), cap('woodPale', np.c_[disc(r * .82, Q(28, 10))(0)[0], np.full(Q(28, 10), h - .014)], mix=.25)]
    for z in (.18, .82):
        q = r * (.88 + .12 * math.sin(math.pi * min(z, 1 - z) * 2) ** .7) + .004
        out.append(lathe('iron', Q([(q - .016, h * z + .016), (q, h * z + .016), (q, h * z - .016)], [(q, h * z + .016), (q, h * z - .016)]), Q(28, 10), mix=.1))
    return out


def tin(slot='red', r=.050, h=.095):
    """a big can of tomatoes with a label"""
    return [lathe('metal', Q([(0, h - .005), (r * .88, h - .005), (r * .92, h), (r, h - .002), (r, .002), (r * .96, 0)], [(0, h - .002), (r, h), (r, 0)]), Q(20, 8), mix=.1), lathe(slot, [(r + .0014, h * .84), (r + .0014, h * .16)], Q(20, 8), mix=0)] \
        + ([lathe('trim', [(r + .0024, h * .62), (r + .0024, h * .38)], Q(20, 8), mix=0)] if not LIGHT[0] else [])


def tins(n=3):
    """a little pyramid of them in the window"""
    out, r, h = [], .052, .096
    for lay_ in range(n):
        for i in range(n - lay_):
            for j in range(2 if lay_ == 0 else 1):
                out += move(tin(('red', 'gold', 'red')[(i + lay_) % 3], r - .002), turn(i * .4), ((i - (n - lay_ - 1) / 2) * r * 2.04, (j - .5) * r * 2.02 if lay_ == 0 else 0, lay_ * h))
    return out


def picture(w=.30, h=.24, kind=0, slot='woodDark'):
    """flat: a small framed picture: hills, a tomato, a shop front, a pizza"""
    f = .022
    out = framed(w, h, .020, f, slot, 'trim', .1)
    z = .020 * .35 + .0014
    if kind == 0:
        out += [cap('water', [(-w / 2 + .034, -h / 2 + .034, z), (w / 2 - .034, -h / 2 + .034, z), (w / 2 - .034, h / 2 - .034, z), (-w / 2 + .034, h / 2 - .034, z)], mix=0)]
        q = np.linspace(-1, 1, Q(13, 7)); ww, b = w / 2 - .034, -h / 2 + .034
        out += [cap('leaf', [(-ww, b, z + .001)] + [(ww, b, z + .001)] + [(x * ww, b + h * (.26 + .12 * math.cos(x * 2.4 + .8)), z + .001) for x in q[::-1]], mix=.1), dot('gold', (ww * .45, h * .14), .020, z + .0012, 10)]
    elif kind == 1:
        out += [dot('red', (0, -.010), h * .23, z), dot('leafDark', (0, h * .17), h * .08, z + .001, 7)]
    elif kind == 2:
        out += [dot('crisp', (0, 0), h * .30, z), dot('gold', (0, 0), h * .25, z + .001)] + [dot('red', (math.cos(q) * h * .14, math.sin(q) * h * .14), h * .045, z + .002, 8) for q in (.4, 2.4, 4.5)]
    else:
        out += [cap('wain', [(-w * .26, -h * .24, z), (w * .26, -h * .24, z), (w * .26, h * .10, z), (-w * .26, h * .10, z)], mix=0), cap('red', [(-w * .30, h * .10, z + .001), (w * .30, h * .10, z + .001), (w * .22, h * .24, z + .001), (-w * .22, h * .24, z + .001)], mix=0), cap('woodDark', [(-w * .06, -h * .24, z + .001), (w * .06, -h * .24, z + .001), (w * .06, h * .02, z + .001), (-w * .06, h * .02, z + .001)], mix=0)]
    return out


def hood(w=1.42, h=.62, d=.34):
    """flat: a copper hood over the ovens, bottom edge at y = 0"""
    a, b, t = w / 2, w * .24, .060
    P = [(-a, 0, d), (a, 0, d), (a, t, d), (b, h, .13), (-b, h, .13), (-a, t, d)]
    out = [quad('pot', [(-a, 0, d), (a, 0, d), (a, t, d), (-a, t, d)], (0, 0, 1), .05), quad('pot', [(-a, t, d), (a, t, d), (b, h, .13), (-b, h, .13)], (0, .35, 1), np.array([.0, .0, .35, .35]))]
    for s in (-1, 1):
        out += [quad('pot', [(s * a, 0, 0), (s * a, 0, d), (s * a, t, d), (s * a, t, 0)], (s, 0, 0), .4), quad('pot', [(s * a, t, 0), (s * a, t, d), (s * b, h, .13), (s * b, h, 0)], (s, .4, 0), .45)]
    out += [quad('pot', [(-b, h, .13), (b, h, .13), (b, h, 0), (-b, h, 0)], (0, 1, 0), .1)]
    return out + box('knob', w + .012, .022, .012, 0, .030, d - .002, .005, 1)


def garland(a, b, n=9, sag=.12, slot='bulb'):
    """a string of small round bulbs between two points in the room"""
    a, b = V(*a), V(*b)
    f = lambda t: a + (b - a) * t + V(0, 0, -4 * sag * t * (1 - t))
    c = np.array([f(t) for t in np.linspace(0, 1, Q(2 * n + 1, n + 1))])
    out = [rope('iron', c, np.repeat(V(0, 0, 1)[None], len(c), 0), .0045, Q(6, 3), False)]
    for i in range(n):
        p = f((i + .5) / n)
        out += [blob(slot, p + V(0, 0, -.036), (.024, .024, .028), Q(12, 6), Q(8, 4), low=-1, mix=0), post('iron', p + V(0, 0, -.014), p + V(0, 0, .002), .010, .008, Q(8, 4), k=2)]
    return out


# ------------------------------------------------------------------ outside: street
def scooter(slot='red'):
    """a delivery scooter with a box, side on (front = +x), on its stand"""
    out, r = [], .115
    for x in (-.290, .300):
        out += move([lathe('iron', Q([(r * .615, .028), (r * .65, .040), (r * .92, .040), (r, .022), (r, -.022), (r * .92, -.040), (r * .65, -.040), (r * .615, -.028)], [(r * .62, .036), (r, .030), (r, -.030), (r * .62, -.036)]), Q(26, 10)), cap('metal', np.c_[disc(r * .62, Q(20, 8))(0)[0], np.full(Q(20, 8), .030)]), cap('metal', np.c_[disc(r * .62, Q(20, 8))(0)[0][::-1], np.full(Q(20, 8), -.030)], (0, 0, -1))], FACE, (x, 0, r))
    b = lambda s, c, q, **k: blob(s, c, q, Q(18, 8), Q(10, 5), **{'low': -1, 'mix': .05, **k})
    out += [b(slot, (-.255, 0, .235), (.200, .105, .135), mix=lambda v: .55 * smoothstep(.26, .10, v[:, 2])), b(slot, (.300, 0, .215), (.105, .062, .070)), b('iron', (-.200, 0, .372), (.165, .078, .036))]
    out += slab(slot, rect(.300, .170, .040, Q(4, 2), at=(.060, 0)), .110, .142, .012, .008, mix=.2)
    p = [(.185, -.105), (.185, .105), (.155, .130), (.155, -.130)]                    # leg shield, leaning back
    for y0, y1 in ((-.115, 0), (0, .115)):
        q = [(.200 - .02 * abs(y0) / .115, y0, .125), (.200 - .02 * abs(y1) / .115, y1, .125), (.255 - .03 * abs(y1) / .115, y1, .470), (.255 - .03 * abs(y0) / .115, y0, .470)]
        out += [quad(slot, q, (1, 0, .1), np.array([.4, .4, 0, 0])), quad(slot, [V(*c) - V(.016, 0, 0) for c in q], (-1, 0, .2), np.array([.5, .5, .1, .1])), quad(slot, [q[3], q[2], V(*q[2]) - V(.016, 0, 0), V(*q[3]) - V(.016, 0, 0)], (0, 0, 1), 0)]
    out += [quad(slot, [(.180, y, .125), (.164, y, .125), (.209, y, .470), (.225, y, .470)], (0, y, 0), .2) for y in (-.115, .115)]
    out += [post('metal', (.305, 0, .20), (.235, 0, .560), .015, .013, Q(10, 5), k=2), b(slot, (.250, 0, .560), (.050, .056, .042)), blob('bulb', (.292, 0, .562), (.020, .030, .030), Q(12, 6), Q(6, 3), low=-1, mix=.1)]
    out += [post('iron', (.225, s * .040, .572), (.200, s * .165, .590), .011, .013, Q(8, 4), k=2) for s in (-1, 1)]
    out += slab('trim', rect(.240, .240, .020, Q(4, 1), at=(-.385, 0)), .390, .600, .016, .010, mix=dark(.40, .5, .3)) + slab(slot, rect(.250, .250, .022, Q(4, 1), at=(-.385, 0)), .592, .628, .014, .004)
    z = .6285
    out += [dot('crisp', (-.385, 0), .078, z), dot('gold', (-.385, 0), .062, z + .001)] + [dot('red', (-.385 + math.cos(q) * .034, math.sin(q) * .034), .013, z + .002, 7) for q in (.3, 2.4, 4.5)]
    return out + [post('metal', (-.05, .06, .11), (-.09, .13, 0), .008, .008, Q(6, 3), k=2)]


def crate(w=.34, d=.24, h=.16, fill='bottle', seed=0):
    """an open wooden box with bottles or vegetables in it"""
    O = rect(w, d, .008, 1)
    out = [solid('wood', O, [(0, 0, 1, 0), (0, h, 1, .1), (.014, h, -.1, 1), (.014, .03, -1, .2)], lambda v: .55 * smoothstep(h, 0, v[:, 2])), cap('woodDark', np.c_[O(.014)[0], np.full(len(O(0)[0]), .035)], mix=.5)]
    for i in range(3):
        for j in range(2):
            x, y = (i - 1) * w * .29, (j - .5) * d * .44
            out += move(bottle(('leafDark', 'crisp')[(i + j) % 2], .20, .030), t=(x, y, .036)) if fill == 'bottle' else [blob(fill, (x, y, h - .015), (.050, .050, .044), Q(12, 6), Q(6, 3), low=-.5, mix=.1 + .1 * ((i + j) % 3))]
    return out


# ------------------------------------------------------------------ outside: beach
def surfboard(L=1.45, w=.34, slot='trim', stripe='red'):
    """flat: standing upright, foot at (0, 0)"""
    n = Q(15, 7)
    t = np.linspace(0, 1, n)
    q = w / 2 * np.clip(np.sin(np.pi * (.06 + .94 * t) ** .80), 0, 1) ** .62
    q[0], q[-1] = w * .13, .004
    y = t * L

    def O(i=0.0):
        k = np.clip(q - i, .002, None)
        p = np.vstack([np.c_[k, y], np.c_[-k, y][::-1]])
        g = np.gradient(q, y)
        m = np.vstack([np.c_[np.ones(n), -g], np.c_[-np.ones(n), -g][::-1]])
        return p, unit(m)
    out = [solid(slot, O, Q([(.004, 0, 1, -.2), (0, .016, 1, 0), (.010, .032, .5, 1), (.040, .038, .1, 1)], [(0, 0, 1, 0), (0, .018, 1, .1), (.022, .036, .2, 1)]), .05), cap(slot, np.c_[O(Q(.040, .022))[0], np.full(2 * n, Q(.038, .036))])]
    z = .0395
    out += [quad(stripe, [(-.010, L * .06, z), (.010, L * .06, z), (.010, L * .93, z), (-.010, L * .93, z)], (0, 0, 1), 0)]
    for a in (.60, .66):
        b = np.interp(a, t, q) - .030
        out += [quad(stripe if a < .63 else 'gold', [(-b, L * a, z + .0004), (b, L * a, z + .0004), (b, L * (a + .036), z + .0004), (-b, L * (a + .036), z + .0004)], (0, 0, 1), 0)]
    return out


def fish_net(w=.95, h=.44, n=9):
    """flat: a net hung up by its corners, with floats"""
    k = Q(5, 3)
    u = np.linspace(-1, 1, n)
    top = lambda x: -.10 * (1 - x * x)
    out, f = [], .0045
    for i in range(n):                                                               # slanting twine, both ways
        for s in (-1, 1):
            p = []
            for j in range(k + 1):
                t = j / k; x = u[i] + s * t * .5
                if abs(x) > 1.001:
                    break
                p.append((x * w / 2, top(x) - t * h * (1 - .45 * x * x), .012 + .006 * (j % 2)))
            if len(p) > 1:
                out.append(line('rope', [q[:2] for q in p], f * 2, .014 + .002 * (s > 0), mix=.15))
    x = np.linspace(-1, 1, Q(17, 9))
    c = np.stack([x * w / 2, top(x), np.full(len(x), .018)], 1)
    out.append(rope('rope', c, np.repeat(V(0, 0, 1)[None], len(c), 0), .009, Q(6, 3), False, mix=.3))
    for q, sl in ((-.72, 'red'), (-.24, 'trim'), (.24, 'red'), (.72, 'trim')):
        out += [blob(sl, (q * w / 2, top(q) - .010, .040), (.034, .034, .034), Q(12, 6), Q(8, 4), low=-1, mix=.1)]
    return out


def starfish(r=.085, slot='petalC'):
    a = np.arange(10) * math.pi / 5
    p = np.stack([np.cos(a) * np.where(np.arange(10) % 2, r * .42, r), np.sin(a) * np.where(np.arange(10) % 2, r * .42, r)], 1)
    q = np.c_[p, np.full(10, .004)]
    return [cap(slot, q, mix=np.r_[np.where(np.arange(10) % 2, .1, .45), .0], centre=(0, 0, .030))]


def palm(h=1.7, seed=0, n=7):
    """a leaning trunk with rings, a crown of drooping leaves"""
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 1, Q(9, 5))
    c = np.stack([.30 * t ** 1.8 * h / 1.7, t * 0, t * h], 1)
    out = [rope('wood', c, np.repeat(V(0, 1, 0)[None], len(c), 0), .052, Q(12, 6), False, mix=.3)]
    e = c[-1]
    out += [blob('crisp', e + V(math.cos(a) * .06, math.sin(a) * .06, -.05), (.045, .045, .050), Q(12, 6), Q(8, 4), low=-1, mix=.3) for a in (.4, 2.4, 4.6)]
    for i in range(n):
        a = i * math.tau / n + rng.uniform(-.2, .2)
        L, k = h * .40 * rng.uniform(.9, 1.1), Q(9, 5)
        s = np.linspace(0, 1, k)
        m = np.stack([s * L, s * 0, .16 * np.sin(s * 2.2) - .34 * s ** 2.4], 1) * [1, 1, h / 1.7]
        w = .115 * np.sin(np.pi * np.clip(s * .92 + .08, 0, 1)) ** .7
        G = [m + V(0, 1, 0) * w[:, None] * q + V(0, 0, -.045) * abs(q) * (w / .115)[:, None] for q in (-1, 0, 1)]
        dn = unit(np.stack([-np.gradient(m[:, 2], s), s * 0, np.gradient(m[:, 0], s)], 1))
        N = [unit(dn + V(0, .4, 0) * q) for q in (-1, 0, 1)]
        p = skin(('leaf', 'leafB')[i % 2], G, N, np.concatenate([np.full(k, .45), np.full(k, .05), np.full(k, .45)]), False)
        if np.cross(p.v[p.f[0, 1]] - p.v[p.f[0, 0]], p.v[p.f[0, 2]] - p.v[p.f[0, 0]])[2] < 0:
            p.f = p.f[:, ::-1]
        out += move([p], turn(a), e)
    return out


def towel(w=.50, L=1.0, slots=('trim', 'red')):
    out, n = [], 7
    for i in range(n):
        out.append(quad(slots[i % 2], [(-w / 2, -L / 2 + L * i / n, .008), (w / 2, -L / 2 + L * i / n, .008), (w / 2, -L / 2 + L * (i + 1) / n, .008), (-w / 2, -L / 2 + L * (i + 1) / n, .008)], (0, 0, 1), .05))
    return out


def deck_chair(slot='red'):
    """a folding beach chair, seat facing -y"""
    out = []
    for x in (-.17, .17):
        out += [post('woodPale', (x, -.26, 0), (x, .24, .52), .013, .013, Q(8, 4), k=2), post('woodPale', (x * .92, .24, 0), (x * .92, -.20, .235), .013, .013, Q(8, 4), k=2)]
    c = np.array([(-.215, .235), (-.10, .120), (.02, .115), (.12, .250), (.235, .510)])
    s = np.linspace(0, 4, Q(17, 9)); y, z = np.interp(s, range(5), c[:, 0]), np.interp(s, range(5), c[:, 1])
    if not LIGHT[0]:
        y, z = np.convolve(np.r_[y[0], y, y[-1]], [.25, .5, .25], 'valid'), np.convolve(np.r_[z[0], z, z[-1]], [.25, .5, .25], 'valid')
    t = unit(np.stack([np.gradient(y), np.gradient(z)], 1)); n = np.stack([t[:, 0] * 0, -t[:, 1], t[:, 0]], 1)
    for i in range(4):
        x0, x1 = -.155 + i * .0775, -.155 + (i + 1) * .0775
        for q in (1, -1):
            G = [np.stack([y * 0 + x, y, z + .003 * q], 1) for x in ((x0, x1) if q > 0 else (x1, x0))]
            p = skin((slot, 'trim')[i % 2], G, [n * q, n * q], .1 if q > 0 else .5, False)
            if (np.cross(p.v[p.f[0, 1]] - p.v[p.f[0, 0]], p.v[p.f[0, 2]] - p.v[p.f[0, 0]]) @ n[0]) * q < 0:
                p.f = p.f[:, ::-1]
            out.append(p)
    return out + [post('woodPale', (-.17, .24, .52), (.17, .24, .52), .012, .012, Q(8, 4), k=2), post('woodPale', (-.17, -.215, .235), (.17, -.215, .235), .012, .012, Q(8, 4), k=2)]


def bucket(slot='gold', r=.062, h=.105):
    k = Q(18, 8)
    out = [lathe(slot, Q([(r * .92, h - .006), (r, h), (r * 1.03, h - .010), (r * .78, 0)], [(r * .92, h - .004), (r, h), (r * .78, 0)]), k, mix=dark(0, h, .4)), cap('pave', np.c_[disc(r * .93, k)(0)[0], np.full(k, h - .012)], mix=.2)]
    a = np.linspace(0, math.pi, Q(9, 5))
    return out + [rope('trim', np.stack([np.cos(a) * r, -np.sin(a) * r * .75, h + np.sin(a) * r * .55], 1), np.repeat(V(0, 1, .2)[None], len(a), 0), .005, Q(6, 3), False), post('red', (r * 1.2, .02, .0), (r * 1.7, .03, .16), .008, .009, Q(8, 4), k=2)]


def castle(s=1.0):
    """a sand castle: three towers turned out of a bucket"""
    t = lambda r, h: [lathe('paveB', Q([(0, h), (r * .80, h), (r * .84, h - .008), (r, .004), (r * 1.06, 0)], [(0, h), (r * .82, h), (r, 0)]), Q(18, 8), mix=dark(0, h, .55))]
    out = [blob('paveB', (0, 0, 0), (.24 * s, .20 * s, .060 * s), Q(20, 9), Q(6, 3), low=.0, mix=.45)]
    for x, y, r, h in ((0, .02, .075, .19), (-.12, -.04, .055, .13), (.12, -.05, .055, .12)):
        out += move(t(r * s, h * s), t=(x * s, y * s, .03 * s))
    return out + [post('woodPale', (0, .02 * s, .2 * s), (0, .02 * s, .31 * s), .004, .004, Q(6, 3), k=2), quad('red', [(0, .02 * s, .31 * s), (0, .02 * s, .25 * s), (.07 * s, .02 * s, .275 * s), (.07 * s, .02 * s, .285 * s)], (0, -1, 0), 0)]


# ------------------------------------------------------------------ outside: lawn
def picket(L=1.6, h=.30, slot='trim'):
    """a low garden fence along x"""
    n = max(int(round(L / .115)), 2)
    out = box(slot, L, .026, .016, 0, h * .34, .010, .004, 1, .3) + box(slot, L, .026, .016, 0, h * .72, .010, .004, 1, .3)
    for i in range(n):
        x, w = -L / 2 + L * (i + .5) / n, .034
        q = np.array([(x - w, 0), (x + w, 0), (x + w, h - .034), (x, h), (x - w, h - .034)])
        out += [cap(slot, np.c_[q, np.full(5, .040)], mix=lambda v: .5 * smoothstep(.10, 0, v[:, 1])), cap(slot, np.c_[q[::-1], np.full(5, .024)], (0, 0, -1), .4)]
        out += [quad(slot, [(*q[a], .024), (*q[a], .040), (*q[b], .040), (*q[b], .024)], (*n_, 0), .15) for a, b, n_ in ((2, 3, (.7, .7)), (3, 4, (-.7, .7)), (1, 2, (1, 0)), (4, 0, (-1, 0)))[:Q(4, 2)]]
    return stand_up(out, (0, .024, 0))


def croquet():
    """a hoop, two balls and a mallet left on the lawn"""
    a = np.linspace(0, math.pi, Q(9, 5))
    c = np.vstack([[(.075, 0, 0)], np.stack([np.cos(a) * .075, a * 0, .13 + np.sin(a) * .045], 1), [(-.075, 0, 0)]])
    out = [rope('trim', c, np.repeat(V(0, 1, 0)[None], len(c), 0), .0085, Q(8, 4), False)]
    out += [blob(s, (x, y, .042), (.042, .042, .042), Q(16, 8), Q(10, 5), low=-1, mix=dark(.0, .06, .5)) for s, x, y in (('red', .24, -.10), ('gold', -.05, -.26))]
    return out + move([post('woodPale', (0, 0, .03), (0, .62, .03), .012, .012, Q(8, 4), k=2), post('wood', (-.085, 0, .038), (.085, 0, .038), .034, .034, Q(14, 7), k=2), blob('wood', (-.085, 0, .038), (.006, .034, .034), Q(10, 6), Q(6, 3), low=-1, mix=.2), blob('wood', (.085, 0, .038), (.006, .034, .034), Q(10, 6), Q(6, 3), low=-1, mix=.2)], turn(.9), (.42, -.42, 0))


def picnic(w=1.05, d=.85, slots=('red', 'trim')):
    """a checked blanket with a basket, plates and apples"""
    n, m, out = 6, 5, []
    for i in range(n):
        for j in range(m):
            x, y = -w / 2 + w * i / n, -d / 2 + d * j / m
            out.append(quad(slots[(i + j) % 2], [(x, y, .010), (x + w / n, y, .010), (x + w / n, y + d / m, .010), (x, y + d / m, .010)], (0, 0, 1), .10))
    out += move(basket(.30, .20, .15), turn(.3), (-.20, .16, .010)) + move(plates(1, .085), t=(.20, -.10, .010)) + move(plates(1, .085), t=(-.12, -.22, .010))
    out += [blob('red', (.20 + x, -.10 + y, .044), (.030, .030, .028), Q(12, 6), Q(8, 4), low=-1, mix=.05) for x, y in ((0, .02), (-.035, -.02))] + move(bottle('leafDark', .20, .030), t=(.30, .20, .010))
    return out


def bird_bath(h=.42, r=.20):
    out = [lathe('trimDeep', Q([(r * .84, h - .018), (r * .92, h), (r, h - .010), (r * .78, h - .055), (.050, h - .085), (.040, h * .5), (.060, .070), (.115, .035), (.120, 0)], [(r * .84, h - .016), (r, h - .004), (.05, h - .08), (.045, .08), (.120, 0)]), Q(28, 10), mix=dark(0, h, .5)), cap('water', np.c_[disc(r * .86, Q(28, 10))(0)[0], np.full(Q(28, 10), h - .020)], mix=.1)]
    return out


def flower_bed(L=1.2, d=.30, seed=0, slots=('petalA', 'petalB', 'petalC')):
    """a strip of green cushions and blossoms straight in the ground"""
    rng = np.random.default_rng(seed)
    n = max(int(round(L / .17)), 2)
    s = [(-L / 2 + L * (i + .5) / n + rng.uniform(-.02, .02), rng.uniform(-d * .16, d * .16), .03, rng.uniform(.080, .112)) for i in range(n)]
    out = [cap('grassDeep', np.c_[rect(L + .06, d, d * .45, Q(6, 3))(0)[0], np.full(4 * (Q(6, 3) + 1), .006)], mix=.5)] + bush(s, ('leaf', 'leafB')[seed % 2])
    return out + flowers([(x + rng.uniform(-.05, .05), y - rng.uniform(.0, .06), z + r * rng.uniform(.72, .95)) for x, y, z, r in s for _ in range(2)], slots, .026)


def stepping(n=6, r=.17, slot='pave'):
    """one stone of a garden path, slightly uneven"""
    return [solid(slot, disc(r, Q(18, 9), wave=.05, waves=n), [(0, 0, 1, 0), (.004, .014, .6, .8)], .4), cap(slot, np.c_[disc(r - .004, Q(18, 9), wave=.05, waves=n)(0)[0], np.full(Q(18, 9), .014)], mix=.1)]


# ------------------------------------------------------------------ drinks: stand-ins like the oven and the flour bowl, until the real machine is made
def cup(h=.105, r=.036, slot='trim', band_='red', drink=True):
    k = Q(18, 8)
    out = [lathe(slot, Q([(r * .92, h - .004), (r, h), (r * 1.02, h - .008), (r * .76, 0)], [(r, h), (r * .76, 0)]), k, mix=dark(0, h, .3)), lathe(band_, [(r * .96 + .0014, h * .66), (r * .86 + .0014, h * .32)], k, mix=0)]
    return out + ([cap('woodDark', np.c_[disc(r * .95, k)(0)[0], np.full(k, h - .010)], mix=.4), post(band_, (.008, .004, h - .02), (.020, .010, h + .055), .0045, .0045, Q(6, 3), k=2)] if drink else [])


def soda(top=.52, w=.50, h=.40):
    """a round-shouldered drink dispenser with two taps, front = -y; stands against a wall"""
    out = slab('red', rect(w, .27, .055, Q(6, 2), at=(0, .150)), top, top + h, .035, .008, mix=dark(top, top + .16, .5))
    out += slab('trim', rect(w + .012, .282, .058, Q(6, 2), at=(0, .150)), top + h * .56, top + h * .74, .006, .006)
    y = .150 - .141
    out += move([dot(s, (x, 0), r, .001 * i + .002, Q(18, 9)) for x in (-.115, .115) for i, (s, r) in enumerate((('red', .036), ('gold', .022)))], FACE, (0, y, top + h * .65))
    out += slab('metal', rect(w - .02, .185, .020, Q(3, 1), at=(0, -.080)), top, top + .024, .008, .004) + [cap('metalDark', np.c_[rect(w - .06, .145, .014, 1, at=(0, -.080))(0)[0], np.full(8, top + .0245)], mix=.5)]
    for x in (-.115, .115):
        out += slab('metal', rect(.058, .070, .014, Q(3, 1), at=(x, -.012)), top + h * .40, top + h * .50, .008, .006) + [post('metal', (x, -.030, top + h * .42), (x, -.030, top + h * .32), .013, .010, Q(10, 5), k=2), post('iron', (x, -.045, top + h * .47), (x, -.080, top + h * .54), .008, .011, Q(8, 4), k=2)]
    out += move(cup(), t=(-.115, -.070, top + .025))
    return out + [lathe('trim', Q([(.036, .0), (.037, .012), (.034, .013), (.035, .026), (.032, .027), (.033, .044), (.026, .048), (.024, .044), (0, .044)][::-1], [(0, .044), (.030, .046), (.037, 0)]), Q(18, 8), (.115, -.070, top + .025), mix=.2)]


def ice_tub(top=.52, r=.255):
    """low version for a front counter: a tub of ice with bottles in it, low enough to look over"""
    k = Q(36, 14)
    out = [lathe('metal', Q([(r - .024, top + .040), (r - .016, top + .064), (r - .004, top + .070), (r + .006, top + .062), (r - .004, top + .030), (r - .030, top)], [(r - .020, top + .040), (r - .006, top + .070), (r + .004, top + .060), (r - .030, top)]), k, mix=dark(top, top + .05, .4)),
           cap('foam', np.c_[disc(r - .022, k)(0)[0], np.full(k, top + .038)], mix=.35)]
    rng = np.random.default_rng(4)
    for i in range(Q(26, 12)):                                                # ice cubes
        a, q = rng.uniform(0, math.tau), (r - .050) * math.sqrt(rng.uniform(0, 1))
        out += move(slab(('foam', 'glass')[i % 2], rect(.046, .046, .008, 1), 0, .034, .008, mix=.05 + .15 * rng.random()), sdf.rot((1, 0, 0), rng.uniform(-.4, .4)) @ turn(rng.uniform(0, 3)), (math.cos(a) * q, math.sin(a) * q, top + .026))
    for i, (x, y, a) in enumerate(((-.10, .085, .05), (.10, .085, -.06), (0, .02, 0), (-.105, -.075, .10), (.105, -.080, -.10))):       # bottles standing in the ice
        b = [lathe('woodDark', Q([(0, .235), (.013, .235), (.014, .185), (.036, .125), (.040, .110), (.038, 0)], [(0, .235), (.014, .232), (.014, .180), (.040, .115), (.038, 0)]), Q(18, 8), mix=.55),
             lathe('red', [(.0412, .100), (.0400, .045)], Q(18, 8), mix=0), lathe('trim', [(.0422, .080), (.0415, .062)], Q(18, 8), mix=0), lathe('gold', Q([(0, .246), (.015, .245), (.017, .230)], [(0, .246), (.017, .232)]), Q(14, 7), mix=0)]
        out += move(b, sdf.rot((0, 1, 0), a), (x, y, top + .034))
    return out
