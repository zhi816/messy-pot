"""Plates on their way round the kitchen, built and exported with the ingredients by foods.py.

    ware_plates_2 / ware_plates_4     clean, one inside the other (a single one is ware_plate in dishes.py)
    ware_plates_dirty                 three pushed together after a meal: crooked, sauce, scraps, chopsticks
    ware_rack / ware_rack_full        drying rack for the spot beside the sink, empty and with four plates

Bottom centre at the origin, front = -Y, one tile (.75) holds each of them.  Every plate is the plate of dishes.py.
"""
from doll_body import *
import dining
from dining import cap, rect
from dining import solid as ring
from dishes import PLATE, banded, pottery, shape_of
from foods import LIGHT, P_, decal, keep, place

dining.LIGHT = LIGHT                                                # its building blocks follow our switch between fine and light
STEP = .0195                                                        # how far each plate raises the next: more than real ones, so the rims can be counted from the game's camera


def outline():
    a = curve(np.array(PLATE), 9)
    prof = np.vstack([a, [(.1650, .0318), (.1685, .0306), (.1690, .0278), (.1650, .0245), (.1500, .0175), (.1200, .0085), (.0980, .0050), (.0960, .0), (.0880, .0), (.0860, .0040), (0, .0045)]])
    return prof, ['glaze'] * 8 + ['caramel'] * 4 + ['glazeOut'] * 3 + ['clay'] * 6


LOW = [(0, .0110), (.098, .0132), (.1608, .0288), (.1655, .0318), (.1690, .0278), (.1200, .0085)]                # the light plate, without its foot


def plate(top=True, foot=True, back=False):
    """top / foot = False: leaves out what the neighbour in the stack hides; back: standing up, so the light one needs its underside"""
    tint = lambda q, v, r: .55 * smoothstep(.118, .158, np.hypot(v[:, 0], v[:, 1])) if q == 'glaze' else np.zeros(len(v))
    if LIGHT[0]:
        prof, s = LOW[:], ['glaze', 'glaze', 'caramel', 'caramel', 'glazeOut']
        if not top:
            prof[:2], s[:2] = [(.132, .0195)], ['glaze']
        if back:
            prof, s = prof + [(0, .0085)], s + ['glazeOut']
        v, f, n, (_, row) = revolve(lambda _: np.array(prof), 24)
        return banded(v, f, n, row, s, tint)
    prof, s = outline()
    a, b = 0 if top else int(np.argmax(prof[:9, 0] > .088)), len(prof) if foot else int(np.where(prof[:, 0] > .097)[0][-1]) + 1
    return pottery(prof[a:b], s[a:b - 1], 56, tint)


def stack(n):
    out = []
    for i in range(n):                                              # nobody stacks them dead centre
        a = i * 2.4
        out += place(plate(i == n - 1, i == 0), sdf.rot((0, 0, 1), a), (math.sin(a) * .0035 * (i > 0), math.cos(a) * .0035 * (i > 0), i * STEP))
    return keep(out)


# ------------------------------------------------------------------ after the meal
def blob(r, n, amp, k, seed, sx=1.0, turn=0.0):
    """a spill: round with a few soft tongues"""
    a = np.arange(n) / n * math.tau
    q = r * (1 + amp * np.sin(a * k + seed) + amp * .5 * np.sin(a * (k + 2) + seed * 2.3))
    c, s = math.cos(turn), math.sin(turn)
    return np.stack([np.cos(a) * q * sx, np.sin(a) * q], 1) @ np.array([[c, s], [-s, c]])


def swipe(r0, r1, a0, a1, w, n):
    """what is left where the last bite was wiped up: an arc, thick at the start, thin and split at the end"""
    a = np.radians(np.linspace(a0, a1, n))
    r = np.linspace(r0, r1, n)
    h = w * np.interp(np.linspace(0, 1, n), [0, .05, .20, .55, 1], [.25, .70, 1, .80, .22])
    p = lambda q: np.stack([np.sin(a) * q, -np.cos(a) * q], 1)
    return np.vstack([p(r + h), p(r - h)[::-1]])


def grains(f, at, z):
    out = []
    for i, (x, y) in enumerate(at):
        q, m = on_surface(f, (x, y, .2), (0, 0, -1))
        B = basis(m, (math.cos(i * 2.2), math.sin(i * 2.2), 0))
        v, fa = ball((0, 0, 0), 1, 6 if LIGHT[0] else 10, 3 if LIGHT[0] else 7)[:2]
        out += place([P_('rice', v * V(.0046, .0088, .0046), fa)], B, q + m * z)
    return out


def dirty():
    f = shape_of(np.array(LOW + [(0, .0085)]) if LIGHT[0] else outline()[0])                                                        # marks lie on the plate that is really there
    N = lambda fine, light: light if LIGHT[0] else fine

    def spot(slot, x, y, poly, h=.0016, mids=(.55,), mix=None):     # stays inside the rim
        q = poly * [-1, 1] + [x, y]
        q *= np.minimum(1, .1535 / np.maximum(np.hypot(*q.T), 1e-9))[:, None]
        c = np.array([x, y]) * min(1, .140 / max(math.hypot(x, y), 1e-9))
        return decal(slot, f, (*c, .2), (0, 0, -1), (q - c) * [-1, 1], h, mix, mids, (0, 1, 0))
    out = []
    # tilt, turn and place of each plate, lowest first; the marks are painted on before it is put down
    for i, (tx, ty, a, x, y, z) in enumerate(((0, 0, .4, .004, .006, 0), (1.2, -1.6, 2.0, -.017, .012, .0215), (-1.2, 2.6, 0, .012, -.012, .0525))):
        p = plate()
        if i < 2:                                                   # below: only what runs over the edge can be seen
            for b, w in ((.3, .024), (1.9, .017), (3.5, .021), (5.0, .016)):
                p.append(spot('stain', math.sin(b) * .146, -math.cos(b) * .146, blob(w, N(16, 8), .16, 3, b, .75, -b), mix=lambda v, r: .5 * (1 - r)))
        else:
            p.append(spot('stain', -.012, .014, blob(.064, N(44, 18), .10, 3, 1.1, 1.14, .5), .0020, (.4, .75), lambda v, r: .75 * (1 - r ** 4)))
            for r0, r1, a0, a1, w in ((.118, .100, 18, 92, .0085), (.096, .086, 26, 78, .0050)):
                c = swipe(r0, r1, a0, a1, w, N(12, 5))
                p.append(spot('stain', *c.mean(0), c - c.mean(0), .0015, (), lambda v, r: np.full(len(v), .30)))
            p.append(spot('flesh', .078, .058, blob(.0200, N(16, 8), .10, 3, 2.0, 1.35, .6), .0070, (.6,), lambda v, r: .5 * (1 - r)))          # the end of a tomato
            for x_, y_, r_ in ((-.100, .052, .0105), (-.118, .020, .0065), (-.030, -.104, .0080)):
                p.append(spot('stain', x_, y_, blob(r_, N(12, 7), .06, 2, x_ * 9), .0015, (), lambda v, r: np.full(len(v), .1)))
            for x_, y_, t_, l_ in ((-.046, -.022, .6, .036), (.034, .040, 2.5, .030)):          # a bit of leaf nobody wanted
                a_ = np.arange(N(16, 8)) / N(16, 8) * math.tau
                q = np.stack([np.cos(a_) * l_ * (1 + .10 * np.cos(a_ * 3)), np.sin(a_) * l_ * .50 * (1 + .16 * np.sin(a_ * 4 + 1))], 1)
                q = q @ np.array([[math.cos(t_), math.sin(t_)], [-math.sin(t_), math.cos(t_)]])
                p.append(spot('greens', x_, y_, q, .0060, (.5,), lambda v, r: .30 * (1 - r)))
            p += grains(f, ((.030, -.030), (.043, -.024), (-.012, .056), (-.070, .040), (.066, .020), (.012, -.012)), .0050)
        out += place(p, sdf.rot((1, 0, 0), math.radians(tx)) @ sdf.rot((0, 1, 0), math.radians(ty)) @ sdf.rot((0, 0, 1), a), (x, y, z))
    T = sdf.rot((1, 0, 0), math.radians(-1.2)) @ sdf.rot((0, 1, 0), math.radians(2.6))
    for a, b in (((-.130, -.155, .0395), (.150, .118, .0400)), ((-.092, -.178, .0395), (.186, .070, .0400))):                               # chopsticks left lying across the rim
        a, b = T @ V(*a) + V(.012, -.012, .0525), T @ V(*b) + V(.012, -.012, .0525)
        m = N(5, 2)
        t = np.linspace(0, 1, m)[:, None]
        r = .0050 + .0030 * t[:, 0]
        v, fa, n = sweep(a + (b - a) * t, np.repeat(V(0, 0, 1)[None], m, 0), r, r, N(10, 5), cap=.3)
        out.append(P_('wood', v, fa, n, .5 * smoothstep(.62, .66, t.repeat(1, 1)[:, 0])[np.minimum(np.arange(len(v)) // max(len(v) // m, 1), m - 1)]))
    return keep(out)


# ------------------------------------------------------------------ the rack
W, D, LEAN, SLOT = .400, .330, math.radians(24), .056              # tray, how far the plates lean back, distance between them


def rack():
    N = lambda fine, light: light if LIGHT[0] else fine
    O = rect(W, D, .060, N(7, 3))
    out = [ring('sage', O, [(.022, .0, 1, -.3), (.006, .006, 1, -.4), (0, .020, 1, .0), (.0035, .0275, .5, 1), (.0095, .0280, -.4, 1), (.0160, .0200, -1, .5), (.0240, .0125, -.4, 1)] if not LIGHT[0] else [(.014, .0, 1, -.2), (0, .020, 1, .1), (.0060, .0290, 0, 1), (.0220, .0125, -.6, 1)]),
           cap('sage', np.c_[O(.0240 if not LIGHT[0] else .0220)[0], np.full(len(O(0)[0]), .0125)], mix=.45)]
    z, up = .0400, V(0, math.sin(LEAN), math.cos(LEAN))
    for s in (1, -1):                                               # two rails, their ends resting on the rim of the tray
        c = V(s * .088, 0, z)
        v, f, n = sweep(np.array([c + V(0, y, 0) for y in np.linspace(-.172, .172, N(7, 2))]), np.repeat(V(0, 0, 1)[None], N(7, 2), 0), .0115, .0115, N(12, 6), cap=.4)
        out.append(P_('wood', v, f, n))
        for k in range(5):                                          # pegs between the plates, leaning with them
            a = V(s * .088, -.150 + k * SLOT, z)
            m = N(6, 2)
            t = np.linspace(0, 1, m)[:, None]
            v, f, n = sweep(a + up * .135 * t, np.repeat(V(1, 0, 0)[None], m, 0), .0088, .0088, N(10, 5), cap=.6)
            out.append(P_('wood', v, f, n, .55 * smoothstep(.02, .0, (v - a) @ up)))
    return keep(out)


STAND = math.pi / 2 - LEAN                                          # a plate in the rack: turned up by this much, then moved to one of the places
RIM = V(0, -.169 * math.cos(STAND) - .0278 * math.sin(STAND), -.169 * math.sin(STAND) + .0278 * math.cos(STAND))                            # the point it stands on
PLACES = [V(0, -.1395 + k * SLOT, .0312) - RIM for k in range(4)]


def rack_full():
    out = rack()
    for k, p in enumerate(PLACES):
        out += keep(place(plate(back=True), sdf.rot((1, 0, 0), STAND) @ sdf.rot((0, 0, 1), k * 1.3), p))
    return out


WARES = dict(ware_plates_2=lambda: stack(2), ware_plates_4=lambda: stack(4), ware_plates_dirty=dirty, ware_rack=rack, ware_rack_full=rack_full)
