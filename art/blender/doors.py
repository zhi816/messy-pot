"""Guest entrances, one look per venue. Built by dining.py into dining.glb:

    door_<shop>        the front with its frame, awning or roof, doormat. Stays still
    door_<shop>_leaf   the door itself (the bay has a second one, _leaf2). Origin = the hinge, on the floor. Turn it around the upright axis: 0 = shut,
                       `open` = wide open into the room
    door_<shop>_view   the street outside. Show it only while the door is open, drawn without lights or shadows
    door_<shop>_glow   light on the frame and the floor. Show it for a moment when the door opens (additive, no lighting)

The widest guest is .78 with her hair, wider than a tile, so the opening is .82 and the frame reaches .08 into the tile on either side. Those are always
storage chests in our maps. The front stands at the back of its tile, against the wall.
"""
from dining import *
import dining

W, SPRING, HIGH = .410, .800, 1.210             # half width of the opening, where the arch starts, its top
FRONT, BACK = .262, .350                        # the front of the wall and the wall behind it
X = W + .042                                    # half width of the whole front
HINGE = (-W - .011, .318)                       # just outside the opening, so an open leaf stands clear of it
THICK = .013                                    # half the thickness of a leaf
LEAF, GAP = 2 * W + .009, .020                  # width of the leaf; air under it, so it clears the doormat
FACE = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)      # drawn flat (x, height, towards you) -> upright, facing the room


def stand(parts, t=(0, 0, 0), back=False):
    """lay-flat parts put upright; back = seen from the other side of the leaf"""
    R = FACE if not back else sdf.rot((0, 0, 1), math.pi) @ FACE
    return move(parts, R, t)


def arch(w, z0, zs, x=0.0, k=None, flat=False):
    """outline of a doorway: straight sides, half round top (or a flat one). Call with an inset"""
    k = k or Q(24, 12)

    def O(i=0.0):
        if flat:
            q = [(w - i, z0 + i, 1, 0), (w - i, zs - i, 1, 0), (w - i, zs - i, 0, 1), (-w + i, zs - i, 0, 1), (-w + i, zs - i, -1, 0), (-w + i, z0 + i, -1, 0)]
        else:
            q = [(w - i, z0 + i, 1, 0)] + [((w - i) * math.cos(a), zs + (w - i) * math.sin(a), math.cos(a), math.sin(a)) for a in np.linspace(0, math.pi, k + 1)] + [(-w + i, z0 + i, -1, 0)]
        q = np.array(q + [(-w + i, z0 + i, 0, -1), (w - i, z0 + i, 0, -1)])
        return q[:, :2] + np.array([x, 0]), q[:, 2:]
    return O


def frame(slot, inner, outer, y0, y1, r=.012, mix=None, mix_in=0.0, slot_in=None):
    """wall with a hole. inner, outer: matching rows of points (x, height) from the floor up and over; y0 = front, y1 = back"""
    a, b = np.asarray(inner, float), np.asarray(outer, float)
    N = len(a)
    at = lambda p, y: np.c_[p[:, 0], np.full(N, y), p[:, 1]]

    def out(p):
        d = unit(np.gradient(p, axis=0)); d = np.stack([d[:, 1], -d[:, 0]], 1)
        return d if (d * (p - np.array([0, .5]))).sum() > 0 else -d
    na, nb = -out(a), out(b)
    f = np.repeat(V(0, -1, 0)[None], N, 0)
    up = lambda n: np.c_[n[:, 0], np.zeros(N), n[:, 1]]
    P = [skin(slot, [at(a - na * r * .7, y0), at(b - nb * r, y0)], [f, f], mix, False)]
    P.append(skin(slot, [at(b - nb * r, y0), at(b, y0 + r), at(b, y1)], [f, up(nb), up(nb)], mix, False))
    P.append(skin(slot_in or slot, [at(a - na * r * .7, y0), at(a, y0 + r * .7), at(a, y1)], [f, up(na), up(na)], mix_in, False))
    return P


def box(slot, w, h, d, x=0.0, z=0.0, y=0.0, r=.006, k=None, mix=None):
    """a small bar or board, drawn flat: w across, h up, standing d proud of y"""
    if LIGHT[0]:                                                                  # a lid and four sides
        q = np.array([(x - w / 2, z - h / 2), (x + w / 2, z - h / 2), (x + w / 2, z + h / 2), (x - w / 2, z + h / 2)])
        out = [flat(slot, q, y + d, mix)]
        for i in range(4):
            a, b = q[i], q[(i + 1) % 4]; e = unit((b - a)[None])[0]
            v = np.array([(*a, y), (*b, y), (*b, y + d), (*a, y + d)])
            out.append(P_(slot, v, [(0, 1, 2), (0, 2, 3)], np.tile(V(e[1], -e[0], .35), (4, 1)), mix(v) if callable(mix) else mix if mix is not None else .25))
        return out
    return slab(slot, rect(w, h, min(r * 1.6, w / 2.01, h / 2.01), k or Q(3, 1), at=(x, z)), y, y + d, min(r, d * .6), None, mix=mix)


def flat(slot, pts, y, mix=None):
    return cap(slot, np.c_[np.asarray(pts, float), np.full(len(pts), y)], mix=mix)


def outside(O):
    """daylight behind the door: pale sky, warm street"""
    z = lambda v: smoothstep(.62, .05, v[:, 2])
    p = O(0)[0]
    out = [cap('outside', np.c_[p[:, 0], np.full(len(p), BACK - .004), p[:, 1]], (0, -1, 0), z)]
    e = [(-W, .0), (W, .0), (W, .190), (-W, .150)]
    out.append(cap('street', [(x, BACK - .0055, h) for x, h in e], (0, -1, 0)))
    for x, h, r in ((-.17, .24, .100), (-.04, .22, .070), (.21, .28, .120)):
        a = np.linspace(0, math.pi, Q(14, 6))
        out.append(cap('hedge', [(np.clip(x + r * math.cos(t), -W, W), BACK - .005, h * .55 + r * math.sin(t)) for t in a] + [(max(x - r, -W), BACK - .005, .04), (min(x + r, W), BACK - .005, .04)], (0, -1, 0)))
    return out


def closed(X, Z):
    """what stands behind the leaf: a dark panel, and the back of the front"""
    q = [(-W, BACK - .002, 0), (W, BACK - .002, 0), (W, BACK - .002, HIGH), (-W, BACK - .002, HIGH)]
    b = [(-X, BACK, 0), (X, BACK, 0), (X, BACK, Z), (-X, BACK, Z)]
    return [cap('woodDark', q, (0, -1, 0), .5), cap('woodDark', b, (0, 1, 0), .3)]


def light_up(path):
    """the shine of an opening door: a band around the opening and a patch on the floor"""
    p = np.asarray(path, float)
    d = unit(np.gradient(p, axis=0)); n = np.stack([d[:, 1], -d[:, 0]], 1)
    n = n if (n * (p - np.array([0, .5]))).sum() > 0 else -n
    y = FRONT - .004
    at = lambda q: np.c_[q[:, 0], np.full(len(q), y), q[:, 1]]
    f = np.repeat(V(0, -1, 0)[None], len(p), 0)
    out = [skin('glow', [at(p), at(p + n * .030)], [f, f], np.repeat([0., 1.], len(p)), False)]
    x, y = np.array([-.955, -.70, 0, .70, .955]), np.array([FRONT, .06, -.10, -.33])          # fades to nothing on three sides
    G = np.array([[(a * W, b, .0165) for a in x] for i, b in enumerate(y)])
    out.append(skin('glow', G, np.tile(V(0, 0, 1), (4, 5, 1)), np.array([[1, .15 + .28 * i, .28 * i, .15 + .28 * i, 1] if i < 3 else [1] * 5 for i in range(4)]).ravel(), False))
    return out


def doormat(slot, line):
    out = slab(slot, rect(.640, .250, .035, Q(6, 2), at=(0, -.170)), 0, .013, .006)
    O = rect(.580, .190, .020, Q(6, 1), at=(0, -.170))
    a, b = O(0)[0], O(.012)[0]
    return out + [skin(line, [np.c_[a, np.full(len(a), .0142)], np.c_[b, np.full(len(b), .0142)]], np.tile(V(0, 0, 1), (2, len(a), 1)))]


def handle_ball(x, z, y):
    return [lathe('brass', Q([(.026, y), (.026, y + .004), (.012, y + .008), (.011, y + .020), (.022, y + .026), (.028, y + .038), (.022, y + .050), (0, y + .055)], [(.013, y), (.028, y + .034), (0, y + .054)])[::-1], Q(20, 6), (x, z, 0))]


# ------------------------------------------------------------------ corner pizza shop
def pizza_sign(r=.160):
    """a round pizza with one slice pulled out, drawn flat"""
    out, n = slab('wood', disc(r * 1.13, Q(48, 12)), -.016, .001, .006, .004, under=not LIGHT[0]), 6
    for s in range(n):
        a0, a1 = s * math.tau / n + math.pi / 6 + .028, (s + 1) * math.tau / n + math.pi / 6 - .028
        m = (a0 + a1) / 2
        d = np.array([math.cos(m), math.sin(m)])
        o = d * (.034 if s == 5 else .003)
        a = np.linspace(a0, a1, Q(9, 3))
        c, g = np.stack([np.cos(a), np.sin(a)], 1), np.full(Q(9, 3), 1.)[:, None]
        out.append(flat('cheese', np.vstack([o, o + c * r * .84]), .022))
        P = [np.c_[o + c * r * k, g * z] for k, z in Q([(.80, .020), (.83, .031), (.90, .036), (.97, .030), (1.0, .014), (.98, .0)], [(.82, .022), (.91, .035), (1.0, .0)])]
        N = [np.c_[c * k, g * z] for k, z in Q([(-1, .3), (-.6, 1), (0, 1), (.7, .8), (1, .1), (1, -.1)], [(-.5, 1), (.1, 1), (1, .1)])]
        out.append(skin('crust', P, N, lambda v, o=o: .8 * smoothstep(.030, .006, v[:, 2]), False))
        for e in (a0, a1):                                                       # cut sides
            q = np.array([math.cos(e), math.sin(e)]); k = np.array([-q[1], q[0]]) * (1 if e == a1 else -1)
            v = [(*o, .022), (*(o + q * r * .97), .024), (*(o + q * r * .97), .0), (*o, .0)]
            out.append(P_('crust', v, [(0, 1, 2), (0, 2, 3)] if e == a0 else [(0, 2, 1), (0, 3, 2)], np.tile(V(*k, 0), (4, 1)), .2))
        p = o + np.array([math.cos(m + (.12 if s % 2 else -.10)), math.sin(m + (.12 if s % 2 else -.10))]) * r * (.55 if s % 2 else .50)
        if s % 2 == 0 or s == 5:
            out.append(lathe('sauceRed', Q([(.023, .022), (.023, .0255), (.020, .0275), (0, .0280)], [(.024, .022), (0, .0285)])[::-1], Q(16, 6), (*p, 0)))
        else:
            b = m + 1.0; u, w = np.array([math.cos(b), math.sin(b)]) * .026, np.array([-math.sin(b), math.cos(b)]) * .012
            out.append(flat('leaf', [p - u, p - u * .2 - w, p + u * .5 - w * .8, p + u, p + u * .5 + w * .8, p - u * .2 + w], .0245, [.6, .2, .1, 0, .1, .2]))
    return out


def awning(slots, w, path, scallop, n):
    """striped cloth roof: path = (depth, height) from the wall to the front edge"""
    out, c = [], Q(8, 4)
    p = np.array(path, float)
    p = p if LIGHT[0] else np.vstack([curve(p[:3], 8), p[3:]])
    for i in range(n):
        x = -w / 2 + w * (i + np.arange(c + 1) / c) / n
        G = np.array([[(a, y, z - (scallop * math.sqrt(max(1 - (2 * j / c - 1) ** 2, 0)) if k == len(p) - 1 else 0)) for k, (y, z) in enumerate(p)] for j, a in enumerate(x)])
        d = unit(np.gradient(p, axis=0)); nn = np.stack([0 * d[:, 0], d[:, 1], -d[:, 0]], 1)
        nn = nn if nn[1, 2] > 0 else -nn
        N = np.repeat(nn[None], c + 1, 0)
        s = skin(slots[i % 2], G.transpose(1, 0, 2), N.transpose(1, 0, 2), np.repeat(np.linspace(.0, .35, len(p)), c + 1), False)
        out.append(s)
        if not LIGHT[0]:                                                          # underside, seen when the camera is low
            out.append(P_(s.slot, s.v - s.n * .006, s.f[:, ::-1], -s.n, .7))
    return out


def door_pizza():
    """arched door in sage green under a striped awning, with a pizza for a sign"""
    k = Q(24, 12)
    a = np.linspace(0, math.pi, k + 1)
    inner = np.vstack([[(W, 0)], np.stack([W * np.cos(a), SPRING + W * np.sin(a)], 1), [(-W, 0)]])
    Z = 1.480
    ray = lambda t: min((X / abs(math.cos(t))) if abs(math.cos(t)) > 1e-6 else 9, ((Z - SPRING) / math.sin(t)) if math.sin(t) > 1e-6 else 9)
    c = math.atan2(Z - SPRING, X)
    ts = np.array([min((c, math.pi - c), key=lambda q: abs(q - t)) if min(abs(c - t), abs(math.pi - c - t)) < math.pi / k / 2 + 1e-6 else t for t in a])
    outer = np.vstack([[(X, 0)], [(math.cos(t) * ray(t), SPRING + math.sin(t) * ray(t)) for t in ts], [(-X, 0)]])
    out = frame('plaster', inner, outer, FRONT, BACK, .016, lambda v: .8 * smoothstep(.16, .0, v[:, 2]), .6)
    ro = lambda i, y, n, s=1: np.c_[(W + i) * np.r_[1, np.cos(a), -1], np.full(k + 3, y), np.r_[0, SPRING + (W + i) * np.sin(a), 0]]
    dr = np.c_[np.r_[1, np.cos(a), -1], np.zeros(k + 3), np.r_[0, np.sin(a), 0]]
    prof = Q([(-.004, FRONT + .02, -1, 0), (-.004, FRONT - .010, -.9, -.4), (.004, FRONT - .018, -.3, -1), (.032, FRONT - .018, .3, -1), (.039, FRONT - .010, .9, -.4), (.039, FRONT, 1, 0)],
             [(-.004, FRONT + .02, -1, -.1), (.002, FRONT - .016, -.2, -1), (.034, FRONT - .016, .2, -1), (.039, FRONT, 1, 0)])
    out.append(skin('wood', [ro(i, y, 0) for i, y, _, _ in prof], [dr * u + V(0, f, 0) for _, _, u, f in prof], None, False))                 # moulding around the arch
    out += closed(X, Z)
    out.append(P_('wood', [(-W, FRONT - .01, .012), (W, FRONT - .01, .012), (W, BACK, .012), (-W, BACK, .012)], [(0, 1, 2), (0, 2, 3)], np.tile(V(0, 0, 1), (4, 1)), .5))
    out += awning(('door', 'panel'), 2 * X + .012, [(FRONT - .002, 1.505), (.120, 1.462), (.035, 1.385), (.024, 1.366), (.022, 1.322)], .030, 7)
    out += slab('wood', rect(2 * X + .012, BACK - FRONT + .008, .006, Q(3, 1), at=(0, (FRONT + BACK) / 2)), Z, Z + .022, .007)
    tilt = sdf.rot((1, 0, 0), math.radians(52))
    out += move(pizza_sign(), tilt, (0, .080, 1.470))
    return out + doormat('mat', 'panel')


def door_pizza_leaf():
    w = LEAF / 2
    O = arch(w, GAP, SPRING - .006, w)
    t = THICK
    core = [solid('door', O, bevel(t, .007) + bevel(-t, .007, up=-1))]
    core += [cap('door', np.c_[O(.007)[0], np.full(len(O(0)[0]), t)]), cap('door', np.c_[O(.007)[0], np.full(len(O(0)[0]), -t)], (0, 0, -1))]
    G = arch(w - .082, .545, SPRING - .006, w)
    face = [cap('glass', np.c_[G(0)[0], np.full(len(G(0)[0]), t + .0015)], mix=lambda v: smoothstep(.98, .55, v[:, 1]))]
    prof = Q([(-.022, t, 1, 0), (-.020, t + .008, .7, .7), (-.010, t + .013, 0, 1), (.000, t + .010, -.7, .7), (.003, t + .001, -1, .2)], [(-.022, t, 1, .2), (-.011, t + .012, 0, 1), (.002, t + .001, -1, .2)])
    face.append(solid('panel', G, prof))
    face += box('panel', .014, .560, .008, w, .826, t + .001, .004) + box('panel', 2 * w - .170, .014, .008, w, SPRING - .02, t + .001, .004)
    for x in (.075, .115):                                                         # two slanting shines on the glass
        face.append(flat('shine', [(w - x - .010, .60), (w - x + .010 + .010 * (x > .1), .60), (w - x + .075 + .010 * (x > .1), .745), (w - x + .055, .745)], t + .0025))
    face += box('door', .620, .330, .010, w, .285, t - .002, .008, Q(5, 1), .45) + box('door', .550, .260, .008, w, .285, t + .008, .006, Q(5, 1), .0)
    out = stand(core + face) + stand(face, (LEAF, 0, 0), True)
    out += stand(handle_ball(LEAF - .050, .500, t)) + stand(handle_ball(.050, .500, t), (LEAF, 0, 0), True)
    return out


def door_pizza_view():
    return outside(arch(W, 0, SPRING))


def door_pizza_glow():
    a = np.linspace(0, math.pi, Q(24, 10))
    return light_up(np.vstack([[(W, 0)], np.stack([W * np.cos(a), SPRING + W * np.sin(a)], 1), [(-W, 0)]]))


# ------------------------------------------------------------------ alley diner
TALL = 1.100


def door_alley():
    """wooden front under a small tiled roof, a short curtain with a bowl on it, one paper lantern"""
    Z = 1.420
    inner = np.array([(W, 0), (W, TALL), (-W, TALL), (-W, 0)], float)
    f = np.array([(X, 0), (X, Z), (-X, Z), (-X, 0)], float)
    at = lambda p, y: np.c_[p[:, 0], np.full(len(p), y), p[:, 1]]
    out = []
    for i in range(3):                                                              # each side of the frame on its own, so corners stay sharp
        a, b, c, d = inner[i], inner[i + 1], f[i + 1], f[i]
        u = unit(np.array([[b[1] - a[1], 0, a[0] - b[0]]]))[0] * (1 if i != 1 else 1)
        u = u if u @ V(*(np.array([0, .5]) - (a + b) / 2)[[0]], 0, (np.array([0, .5]) - (a + b) / 2)[1]) > 0 else -u
        q = np.array([a, b, c, d])
        out.append(cap('wood' if i != 1 else 'plaster', at(q, FRONT), (0, -1, 0), lambda v: .8 * smoothstep(.14, .0, v[:, 2])))
        out.append(cap('wood', [(a[0], FRONT, a[1]), (b[0], FRONT, b[1]), (b[0], BACK, b[1]), (a[0], BACK, a[1])], u, .6))
        out.append(cap('wood' if i != 1 else 'plaster', [(d[0], FRONT, d[1]), (c[0], FRONT, c[1]), (c[0], BACK, c[1]), (d[0], BACK, d[1])], -u, .3))
    for s in (-1, 1):                                                               # posts and beams standing proud
        out += stand(box('wood', .042, Z - .03, .022, s * (X - .021), (Z - .03) / 2, 0, .008, mix=lambda v: .7 * smoothstep(.14, .0, v[:, 1])), (0, FRONT, 0))
        out += stand(box('woodDark', .052, .090, .030, s * (X - .021), .045, 0, .008), (0, FRONT, 0))
    out += stand(box('wood', 2 * X + .008, .056, .034, 0, TALL + .026, 0, .009, mix=.25), (0, FRONT, 0))
    out += closed(X, Z)
    out.append(P_('wood', [(-W, FRONT - .01, .012), (W, FRONT - .01, .012), (W, BACK, .012), (-W, BACK, .012)], [(0, 1, 2), (0, 2, 3)], np.tile(V(0, 0, 1), (4, 1)), .5))
    # roof: a sloping board, round tiles running down it, a ridge
    y0, z0, y1, z1 = .345, 1.560, .020, 1.385
    d = unit(np.array([[0, y1 - y0, z1 - z0]]))[0]; n = V(0, d[2], -d[1]); n = n if n[2] > 0 else -n
    L = math.hypot(y1 - y0, z1 - z0)
    R = np.stack([V(1, 0, 0), -d, n], 1)
    O = V(0, y0, z0) + d * L / 2
    out += move(slab('roof', rect(2 * X + .016, L, .010, Q(3, 1)), -.024, .0, .006, mix=.65, under=not LIGHT[0]), R, O)
    m = 7
    for i in range(m):
        x = (i - (m - 1) / 2) * .1298
        a = np.linspace(0, math.pi, Q(9, 4))
        c = np.stack([np.cos(a) * .042, np.sin(a) * .036], 1)
        rows = np.linspace(-L / 2 - .010, L / 2 - .01, Q(4, 2))
        step = Q([0, .0, 0, 0], [0, 0])
        G = [np.c_[c[:, 0] + x, np.full(len(c), y), c[:, 1]] for y in rows]
        nn = np.c_[np.cos(a), a * 0, np.sin(a)]
        t = [skin('roof', G, [nn] * len(G), np.repeat(np.linspace(0, .35, len(G)), len(c)), False)]
        for y in Q((-L / 2 + .085, -L / 2 + .180, -L / 2 + .275), ()):               # where one tile lies over the next
            t.append(skin('roof', [np.c_[c[:, 0] * k + x, np.full(len(c), y + e), c[:, 1] * k] for k, e in ((1.0, -.010), (1.09, -.008), (1.09, .0), (1.0, .004))], [nn * .6 + V(0, -1, 0), nn, nn, nn], .15, False))
        t.append(cap('roof', np.r_[[(x + .046, -L / 2 - .012, -.010)], np.c_[c[:, 0] * 1.10 + x, np.full(len(c), -L / 2 - .012), c[:, 1] * 1.12], [(x - .046, -L / 2 - .012, -.010)]], (0, -1, 0), .05))
        if not LIGHT[0]:
            t.append(lathe('panel', [(0, .003), (.014, .003), (.016, .0)], 16))
            t[-1] = move([t[-1]], FACE, (x, -L / 2 - .012, .014))[0]
        out += move(t, R, O)
    out.append(rope('roof', [(x, y0 - .006, z0 + .010) for x in np.linspace(-X + .030, X - .030, Q(6, 2))], np.repeat(V(0, 0, 1)[None], Q(6, 2), 0), .036, Q(14, 6), False, .25))
    # curtain on a rod: three flaps, a bowl on them
    y, zt, zb = .058, 1.338, 1.128
    out.append(rope('woodDark', [(x, y, zt) for x in np.linspace(-X + .020, X - .147, Q(4, 2))], np.repeat(V(0, 0, 1)[None], Q(4, 2), 0), .010, Q(10, 4), False))
    x0, w = -X + .040, .218
    for i in range(3):
        u, h = np.linspace(0, 1, Q(9, 3)), np.linspace(0, 1, Q(6, 2))
        X_ = x0 + i * (w + .006) + u * w
        wave = lambda q, e: -.007 * e * np.cos((q * 1.0 + i * .3) * math.tau)
        G = np.array([[(a, y - .011 + wave(q, e), zt + .006 - e * (zt - zb + .006)) for a, q in zip(X_, u)] for e in h])
        v, fa, nn = grid(G.transpose(1, 0, 2), False)
        nn = nn if nn[:, 1].sum() < 0 else -nn
        fa = fa if (np.cross(v[fa[:, 1]] - v[fa[:, 0]], v[fa[:, 2]] - v[fa[:, 0]])[:, 1]).sum() < 0 else fa[:, ::-1]
        out.append(P_('cushion', v, fa, nn, .35 * smoothstep(zb + .1, zt, v[:, 2])))
        if not LIGHT[0]:
            out.append(P_('cushion', v + V(0, .004, 0), fa[:, ::-1], -nn, .7))
    cx, cz, yy = x0 + 1.5 * w + .006, (zt + zb) / 2 - .022, y - .0205
    bowl = [(math.cos(t) * .074, math.sin(t) * .062) for t in np.linspace(math.pi, math.tau, Q(18, 7))]
    out.append(cap('panel', [(cx + a, yy, cz + .012 + b) for a, b in bowl], (0, -1, 0)))
    out.append(cap('panel', [(cx + a, yy, cz + b) for a, b in ((-.030, -.056), (.030, -.056), (.030, -.040), (-.030, -.040))], (0, -1, 0)))
    for s in Q((-.030, .0, .030), (-.022, .022)):                                    # steam
        q = np.linspace(0, 1, Q(9, 3))
        c = np.stack([cx + s + .007 * np.sin(q * math.tau), cz + .028 + q * .046], 1)
        g = .0042 * np.sqrt(np.clip(1 - (2 * q - 1) ** 2, .15, 1))
        out.append(cap('panel', [(a - e, yy, b) for (a, b), e in zip(c, g)] + [(a + e, yy, b) for (a, b), e in list(zip(c, g))[::-1]], (0, -1, 0))if LIGHT[0] else
                   skin('panel', [[(a - e, yy, b) for (a, b), e in zip(c, g)], [(a + e, yy, b) for (a, b), e in zip(c, g)]], np.tile(V(0, -1, 0), (2, len(q), 1)), None, False))
    # lantern
    lx, ly, lz, r = X - .082, .052, 1.205, .066
    t = np.linspace(-1, 1, Q(13, 4))
    prof = [(r * math.sqrt(max(1 - (.86 * q) ** 2, 0)) * (1 + Q(.025, 0) * math.cos(q * 6 * math.pi)), lz + q * .070) for q in t][::-1]
    out.append(lathe('lantern', prof, Q(24, 8), (lx, ly, 0), mix=lambda v: .75 * smoothstep(.02, .070, np.abs(v[:, 2] - lz))))
    for s in (1, -1):
        z_ = lz + s * .070
        out.append(lathe('woodDark', [(.0, z_ + .012), (.036, z_ + .012), (.036, z_ - .008)] if s > 0 else [(.036, z_ + .008), (.036, z_ - .010), (0, z_ - .010)], Q(18, 8), (lx, ly, 0), sharp=(1,)))
    out.append(post('woodDark', (lx, ly, lz + .16), (lx, ly, lz + .075), .004, .004, Q(6, 3), k=2))
    return out + doormat('woodPale', 'woodDark')


def door_alley_leaf():
    """wooden door, six panes of patterned glass"""
    w, h, t = LEAF / 2, TALL - .006, THICK
    O = rect(LEAF, h - GAP, .006, Q(2, 1), at=(w, (h + GAP) / 2))
    core = slab('wood', O, -t, t, .005, .005, under=True)
    z0, z1, gx = .440, 1.000, .330
    face = [flat('glass', [(w - gx, z0), (w + gx, z0), (w + gx, z1), (w - gx, z1)], t + .0012, [.8, .8, .1, .1])]
    ch, cw = (z1 - z0) / 3, gx * 2 / 3
    for i in range(3):
        for j in range(3):
            c = np.array([w - gx + cw * (j + .5), z0 + ch * (i + .5)])
            if LIGHT[0]:
                face.append(flat('shine', [c + q for q in np.array([(-.036, 0), (0, -.036), (.036, 0), (0, .036)])], t + .0022))
            else:                                                                   # four petals, the old window glass everyone here grew up with
                a = np.arange(48) / 48 * math.tau
                r = .030 + .030 * np.abs(np.cos(2 * a)) ** .7
                face.append(cap('shine', np.c_[c + np.stack([np.cos(a), np.sin(a)], 1) * r[:, None], np.full(48, t + .0022)], centre=(*c, t + .0022)))
                b = np.arange(12) / 12 * math.tau
                face.append(flat('glass', [c + np.array([math.cos(q), math.sin(q)]) * .012 for q in b], t + .0030, .6))
                for e in (45, 135, 225, 315):
                    q = c + np.array([math.cos(math.radians(e)) * 1.0, math.sin(math.radians(e)) * .85]) * .096
                    face.append(flat('shine', [q + np.array([math.cos(g), math.sin(g)]) * .012 for g in b], t + .0022))
    bar = .010
    for s in (-1, 1):
        face += box('woodPale', .020, z1 - z0, bar, w + s * cw / 2, (z0 + z1) / 2, t, .004)
    for i in (1, 2):
        face += box('woodPale', 2 * gx, .020, bar, w, z0 + ch * i, t, .004)
    for x in (w - gx - .009, w + gx + .009):
        face += box('woodPale', .022, z1 - z0 + .036, bar + .003, x, (z0 + z1) / 2, t, .005)
    for z in (z0 - .009, z1 + .009):
        face += box('woodPale', 2 * gx + .036, .022, bar + .003, w, z, t, .005)
    for i in range(3):
        face += box('wood', .206, .300, .009, w + (i - 1) * .222, .235, t - .001, .006, mix=.35)
    out = stand(core + face) + stand(face, (LEAF, 0, 0), True)
    grip = lambda x: box('woodDark', .022, .150, .026, x, .560, t, .009, Q(4, 1))
    return out + stand(grip(LEAF - .038)) + stand(grip(.038), (LEAF, 0, 0), True)


def door_alley_view():
    return outside(arch(W, 0, TALL, flat=True))


def door_alley_glow():
    return light_up([(W, 0), (W, TALL * .5), (W, TALL - 1e-3), (W - 1e-3, TALL), (-W + 1e-3, TALL), (-W, TALL - 1e-3), (-W, TALL * .5), (-W, 0)])


# ------------------------------------------------------------------ bay buffet
def mirror(parts):
    return [Part(p.name, p.group, p.cat, p.var, p.slot, p.v * [-1, 1, 1], p.f[:, ::-1], p.n * [-1, 1, 1], p.slot2, p.mix.copy()) for p in parts]


def thatch(R, y0, y1, a, L):
    """straw roof with its ridge running from back (y0) to front (y1): layers on both slopes, a fringe across the front"""
    out, c, s = [], math.cos(a), math.sin(a)
    m = Q(17, 7)                                                                  # points along the depth, every other one a tip
    ys = np.linspace(y0, y1, m)
    tip = np.where(np.arange(m) % 2, .020, -.012) + (np.random.default_rng(5).uniform(-.006, .006, m) if not LIGHT[0] else 0)
    one = []
    for v0, v1, up in Q(((.340, L, .0), (.215, .405, .016), (.090, .285, .030), (.0, .165, .042)), ((.255, L, .0), (.0, .300, .030))):
        P = lambda v, h: np.stack([v * c + h * s, ys, R - v * s + h * c], 1)
        n, d = np.tile(V(s, 0, c), (m, 1)), np.tile(V(c, 0, -s), (m, 1))
        e = v1 + tip
        rows = [P(np.full(m, v0), up - .012), P(np.full(m, v0 + (v1 - v0) * .62), up + .004), P(e, up), P(e - .004, up - .020)]
        one.append(skin('straw', rows, [n, n, unit(n + d * .5), d], np.concatenate([np.full(m, .85), np.full(m, .15), np.where(np.arange(m) % 2, .0, .35), np.full(m, .9)]), False))
    k = Q(19, 8)
    v = np.linspace(-.006, L + .004, k)
    cut = np.where(np.arange(k) % 2, .016, -.016) + (np.random.default_rng(9).uniform(-.006, .006, k) if not LIGHT[0] else 0)
    top = np.stack([v * c + .040 * s, np.full(k, y1 - .002), R - v * s + .040 * c + .004], 1)
    low = np.stack([v * c, np.full(k, y1 - .016), R - v * s - .062 - cut], 1)
    f = np.tile(V(0, -1, .25), (k, 1))
    one.append(skin('straw', [top, low], [f, f], np.r_[np.full(k, .0), np.where(np.arange(k) % 2, .30, .75)], False))
    out += one + mirror(one)
    out.append(rope('straw', [(0, y, R + .040) for y in np.linspace(y0 - .026, y1 + .016, Q(7, 2))], np.repeat(V(0, 0, 1)[None], Q(7, 2), 0), .026, Q(12, 6), False, .10))
    if not LIGHT[0]:
        for y in (y0 - .05, (y0 + y1) / 2, y1 + .04):
            b = np.arange(16) / 16 * math.tau
            out.append(rope('panel', np.stack([np.cos(b) * .028, b * 0 + y, R + .040 + np.sin(b) * .028], 1), np.repeat(V(0, 1, 0)[None], 16, 0), .0045, 6))
    return out


def life_ring(R=.112, r=.033):
    """a life ring with a wooden fish on a board in the middle, drawn flat"""
    out = slab('woodPale', disc(R, Q(48, 12)), -.012, .004, .004, None)
    n, m = Q(48, 16), Q(14, 5)
    a, b = np.arange(n + 1) / n * math.tau + math.pi / 4, np.arange(m) / m * math.tau
    for q in range(8):                                                            # white and blue by turns, four blue bands
        w = (.70, .30)[q % 2]
        a0 = (q // 2) * math.pi / 2 + (0 if q % 2 == 0 else math.pi / 2 * .70) + math.pi / 4 + math.pi / 2 * .15
        t = np.linspace(a0, a0 + math.pi / 2 * w, Q((10, 5), (4, 2))[q % 2] + 1)
        c = np.stack([np.cos(t), np.sin(t), t * 0], 1)
        G = np.array([[p * (R + r * math.cos(g)) + V(0, 0, .012 + r * .85 * math.sin(g)) for g in b] for p in c])
        N = np.array([[p * math.cos(g) + V(0, 0, math.sin(g)) for g in b] for p in c])
        G = G + N * (.0016 if q % 2 else 0)
        out.append(skin('check' if q % 2 else 'panel', G, N, None))
    t = np.linspace(0, math.tau, Q(40, 10), endpoint=False)
    body = np.stack([.060 * np.cos(t) - .010, .034 * np.sin(t) * (1 - .25 * np.cos(t))], 1)
    tail = np.array([(.036, .0), (.074, .036), (.066, .0), (.074, -.036)])
    out += [cap('cushion', np.c_[body, np.full(len(t), .0125)], centre=(-.010, 0, .0125)), cap('cushion', np.c_[tail, np.full(4, .012)], centre=(.055, 0, .012), mix=.5)]
    if not LIGHT[0]:
        out.append(skin('cushion', [np.c_[body, np.full(len(t), .004)], np.c_[body, np.full(len(t), .0125)]], np.repeat(np.c_[unit(np.gradient(body, axis=0)) @ np.array([[0, -1], [1, 0]]), t * 0][None], 2, 0), .6))
        out.append(cap('panel', [(-.044 + .006 * math.cos(q), .010 + .006 * math.sin(q), .0135) for q in np.arange(12) / 12 * math.tau]))
        out.append(rope('panel', [(-.012 + .010 * math.cos(q), .026 * math.sin(q), .0125) for q in np.linspace(-1.1, 1.1, 9)], np.repeat(V(0, 0, 1)[None], 9, 0), .0026, 5, False))
    return out


def door_bay():
    """beach hut: straw roof, a life ring, little flags, white boards"""
    out, E, R = [], 1.235, 1.500
    m = lambda v: .8 * smoothstep(.16, .0, v[:, 2])
    for s in (-1, 1):
        q = [(s * W, FRONT, 0), (s * X, FRONT, 0), (s * X, FRONT, TALL), (s * W, FRONT, TALL)]
        out.append(cap('plaster', q, (0, -1, 0), m))
        out.append(cap('plaster', [(s * W, FRONT, 0), (s * W, BACK, 0), (s * W, BACK, TALL), (s * W, FRONT, TALL)], (-s, 0, 0), .6))
        out.append(cap('plaster', [(s * X, FRONT, 0), (s * X, BACK, 0), (s * X, BACK, E), (s * X, FRONT, E)], (s, 0, 0), .3))
        out.append(post('woodPale', (s * (X - .018), FRONT - .006, 0), (s * (X - .018), FRONT - .006, E), .025, .023, Q(14, 6), k=Q(4, 2), mix=lambda v: .7 * smoothstep(.12, .0, v[:, 2])))
        for z in Q((.80, .822, .844), (.822,)):
            b = np.arange(Q(18, 6)) / Q(18, 6) * math.tau
            out.append(rope('panel', np.stack([np.cos(b) * .0255 + s * (X - .018), np.sin(b) * .0255 + FRONT - .006, b * 0 + z], 1), np.repeat(V(0, 0, 1)[None], len(b), 0), Q(.011, .016), Q(8, 3)))
    out.append(cap('plaster', [(X, FRONT, TALL), (X, FRONT, E), (0, FRONT, R), (-X, FRONT, E), (-X, FRONT, TALL)], (0, -1, 0), .15))
    out.append(cap('plaster', [(-W, FRONT, TALL), (W, FRONT, TALL), (W, BACK, TALL), (-W, BACK, TALL)], (0, 0, -1), .7))
    for x in Q((-.324, -.216, -.108, .0, .108, .216, .324), ()):                     # joints between the boards
        z = R - abs(x) / X * (R - E)
        out.append(flat('plasterDeep', [(x - .003, 0), (x + .003, 0), (x + .003, z - TALL), (x - .003, z - TALL)], 0, 0)); out[-1] = move(stand([out[-1]]), t=(0, FRONT - .0012, TALL))[0]
    out += stand(box('woodPale', 2 * X + .008, .050, .026, 0, TALL + .024, 0, .008, mix=.2), (0, FRONT, 0))
    q = [(-W, BACK - .002, 0), (W, BACK - .002, 0), (W, BACK - .002, TALL), (-W, BACK - .002, TALL)]
    out += [cap('woodDark', q, (0, -1, 0), .5), cap('woodDark', [(X, BACK, 0), (X, BACK, E), (0, BACK, R), (-X, BACK, E), (-X, BACK, 0)], (0, 1, 0), .3)]
    out.append(P_('woodPale', [(-W, FRONT - .01, .012), (W, FRONT - .01, .012), (W, BACK, .012), (-W, BACK, .012)], [(0, 1, 2), (0, 2, 3)], np.tile(V(0, 0, 1), (4, 1)), .5))
    out += thatch(R + .008, .374, .120, math.atan2(R - E, X), .510)
    # string of flags under the eaves
    y, n = .112, 7
    sag = lambda x: 1.205 - .055 * (1 - (x / (X - .032)) ** 2)
    if not LIGHT[0]:
        out.append(rope('woodDark', [(x, y, sag(x)) for x in np.linspace(-X + .032, X - .032, 17)], np.repeat(V(0, 1, 0)[None], 17, 0), .0032, 5, False))
    for i in range(n):
        x = (i - (n - 1) / 2) * .117
        out.append(P_(('plaster', 'check', 'woodPale')[i % 3], [(x - .046, y - .009, sag(x - .046) - .004), (x + .046, y - .009, sag(x + .046) - .004), (x, y - .016, sag(x) - .090)], [(0, 2, 1)], np.tile(V(0, -1, .1), (3, 1)), [.15, .15, 0]))
        if not LIGHT[0]:
            p = out[-1]; out.append(P_(p.slot, p.v + V(0, .002, 0), p.f[:, ::-1], -p.n, .6))
    out += move(life_ring(), sdf.rot((1, 0, 0), math.radians(50)), (0, .072, 1.455))
    return out + doormat('check', 'panel')


def bay_leaf():
    """one half of the double door: blue boards, a round window"""
    w, L, t = (W + .009) / 2, W + .009, THICK
    h = TALL - .006
    core = slab('door', rect(L, h - GAP, .005, Q(2, 1), at=(w, (h + GAP) / 2)), -t, t, .004, .004, under=True)
    face = []
    for i in (1, 2) if LIGHT[0] else (1, 2, 3):                                    # joints
        x = L * i / Q(4, 3)
        face.append(flat('doorDark', [(x - .0035, GAP + .01), (x + .0035, GAP + .01), (x + .0035, h - .01), (x - .0035, h - .01)], t + .0010))
    c, r = (w, .775), .102
    b = np.arange(Q(40, 12)) / Q(40, 12) * math.tau
    d = np.stack([np.cos(b), np.sin(b)], 1)
    face.append(cap('glass', np.c_[c + d * r, np.full(len(b), t + .003)], mix=lambda v: smoothstep(.86, .69, v[:, 1])))
    face.append(flat('shine', [(c[0] - .052, c[1] - .030), (c[0] - .030, c[1] - .044), (c[0] + .030, c[1] + .050), (c[0] + .008, c[1] + .064)], t + .0042))
    prof = Q([(.128, .0, 1, 0), (.127, .012, .8, .6), (.115, .018, 0, 1), (.103, .012, -.8, .6), (.101, .003, -1, 0)], [(.128, .0, 1, .1), (.115, .017, 0, 1), (.101, .003, -1, .1)])
    face.append(skin('panel', [np.c_[c + d * R, np.full(len(b), t + z)] for R, z, _, _ in prof], [np.c_[d * u, np.full(len(b), q)] for _, _, u, q in prof]))
    for z, k in ((.105, .060), (.520, .050), (1.030, .050)):
        face += box('panel', L - .030, k, .009, w, z, t - .001, .004)
    p = np.array([(.030, .140), (.075, .140), (L - .030, .490), (L - .075, .490)])
    q = np.c_[p, np.full(4, t + .0075)]                                             # the slanting board
    face.append(cap('panel', q))
    for i, j in ((0, 3), (1, 2)):
        v = np.array([q[i], q[j], q[j] - V(0, 0, .009), q[i] - V(0, 0, .009)]); e = unit((v[1] - v[0])[None])[0]; s = 1 if i else -1
        face.append(P_('panel', v if i else v[::-1], [(0, 2, 1), (0, 3, 2)], np.tile(V(e[1] * s, -e[0] * s, .3), (4, 1)), .35))
    grip = lambda x: box('brass', .018, .120, .024, x, .640, t, .008, Q(4, 1))
    return stand(core + face) + stand(face, (L, 0, 0), True) + stand(grip(L - .026)) + stand(grip(.026), (L, 0, 0), True)


def door_bay_leaf():
    return bay_leaf()


def door_bay_leaf2():
    return mirror(bay_leaf())


door_bay_view, door_bay_glow = door_alley_view, door_alley_glow

DOORS = {'corner-pizza': 'door_pizza', 'alley-diner': 'door_alley', 'bay-buffet': 'door_bay'}
PIECES = {n + s: (globals()[n + s], (1, 1), v) for v, n in DOORS.items() for s in ('', '_leaf', '_leaf2', '_view', '_glow') if n + s in globals()}
_hinge = lambda s: [round(HINGE[0] * s, 4), 0, round(-HINGE[1], 4)]
INFO = {v: dict(front=n, view=n + '_view', glow=n + '_glow', clear=[round(2 * W, 3), round(SPRING + W if n == 'door_pizza' else TALL, 3)],
                leaves=[dict(node=n + '_leaf', hinge=_hinge(1), open=-90)] + ([dict(node=n + '_leaf2', hinge=_hinge(-1), open=90)] if n + '_leaf2' in PIECES else [])) for v, n in DOORS.items()}
