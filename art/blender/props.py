"""Second-generation kitchen props for the kit (kit.py): plants, cooking equipment, serving and wall decoration.

Same toy language as the chefs: thick rounded edges, real hollows instead of flat lids, one clear silhouette each, details big
enough to read from the game camera (50 degrees, about 80 px per tile on a phone). Everything is a closed mesh with a palette slot
per part, so the pieces take the colours of every venue. Units metres, floor z = 0, front -Y, one tile = 0.75.
"""
import math
import bpy
import numpy as np
import sdf
from chef_common import sculpt
from common import link, box, sphere

TAU = math.tau
V = lambda *a: np.array(a, float)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
S = None            # set by kit.py: S(object, slot) tags the palette slot and adds the object to the piece being built
TOP = 0.52


# ------------------------------------------------------------------ tools
def raw(name, v, f, slot, keep=False):
    """numpy mesh -> tagged object, wound outwards, smooth except where two faces meet at more than 62 degrees"""
    v, f = np.asarray(v, float), [tuple(int(i) for i in q) for q in f]
    c = v.mean(0)
    vol = sum(np.dot(v[q[0]] - c, np.cross(v[q[i]] - c, v[q[i + 1]] - c)) for q in f for i in range(1, len(q) - 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], f if vol > 0 or keep else [q[::-1] for q in f])            # keep: open bowls, where the volume says nothing
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update()
    me.set_sharp_from_angle(angle=math.radians(62))
    return S(link(bpy.data.objects.new(name, me)), slot)


def fillet(pts, r=.01, n=3):
    """round the inner corners of a polyline; r is one radius or one per point (0 = keep)"""
    P = np.asarray(pts, float)
    R = np.full(len(P), r, float) if np.isscalar(r) else np.asarray(r, float)
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b = P[i - 1] - P[i], P[i + 1] - P[i]
        d = min(R[i], np.linalg.norm(a) * .48, np.linalg.norm(b) * .48)
        if d < 1e-4:
            out.append(P[i]); continue
        A, B = P[i] + unit(a) * d, P[i] + unit(b) * d
        out += [A * (1 - t) ** 2 + P[i] * 2 * t * (1 - t) + B * t * t for t in np.linspace(0, 1, n)]
    return np.array(out + [P[-1]])


def frame(axis):
    """3x3 whose z column is axis"""
    z = unit(V(*axis)); x = unit(np.cross((0, 1, 0) if abs(z[1]) < .9 else (1, 0, 0), z))
    return np.stack([x, np.cross(z, x), z], 1)


def lathe(name, pts, slot, loc=(0, 0, 0), seg=24, r=.01, n=3, axis=None, shape=None, keep=False):
    """turn a rounded profile [(radius, height)...] round an axis. shape(angle, radius, height) -> factor on the radius"""
    P = fillet(pts, r, n)
    M = np.eye(3) if axis is None else frame(axis)
    v, rows = [], []
    for rad, h in P:
        if rad < 1e-5:
            rows.append([len(v)]); v.append((0, 0, h)); continue
        rows.append(list(range(len(v), len(v) + seg)))
        for i in range(seg):
            a = i / seg * TAU
            k = rad * (shape(a, rad, h) if shape else 1)
            v.append((math.sin(a) * k, -math.cos(a) * k, h))
    f = []
    for A, B in zip(rows, rows[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(A) == 1 and len(B) == 1:
                continue
            f.append((A[0], B[j], B[i]) if len(A) == 1 else (A[i], A[j], B[0]) if len(B) == 1 else (A[i], A[j], B[j], B[i]))
    return raw(name, np.array(v) @ M.T + V(*loc), f, slot, keep)


def spline(pts, n):
    """smooth curve through the points, n samples"""
    P = np.asarray(pts, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for t in np.linspace(0, len(P) - 1, n):
        i = min(int(t), len(P) - 2); u = t - i
        a, b, c, d = Q[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


def tube(name, pts, r, slot, n=None, seg=8, flat=1.0, up=(0, 0, 1)):
    """round rod along a smooth path with round ends; r = one radius or a list spread along the path"""
    P = np.asarray(pts, float) if n is None else spline(pts, n)
    m = len(P)
    R = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r).astype(float))
    T = unit(np.gradient(P, axis=0))
    x = np.cross(T[0], up)
    x = unit(x if np.linalg.norm(x) > .1 else np.cross(T[0], (1, 0, 0)))
    c, rad, fr = [P[0] - T[0] * R[0] * .95, P[0] - T[0] * R[0] * .6], [0, R[0] * .75], [0, 0]
    c += list(P); rad += list(R); fr += list(range(m))
    c += [P[-1] + T[-1] * R[-1] * .6, P[-1] + T[-1] * R[-1] * .95]; rad += [R[-1] * .75, 0]; fr += [m - 1, m - 1]
    X = [x]
    for i in range(1, m):
        q = X[-1] - T[i] * (X[-1] @ T[i]); X.append(unit(q))
    v, rows = [], []
    for C, k, i in zip(c, rad, fr):
        if k == 0:
            rows.append([len(v)]); v.append(C); continue
        rows.append(list(range(len(v), len(v) + seg)))
        Y = np.cross(T[i], X[i])
        v += [C + (X[i] * math.cos(a) + Y * math.sin(a) * flat) * k for a in np.arange(seg) / seg * TAU]
    f = []
    for A, B in zip(rows, rows[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            f.append((A[0], B[i], B[j]) if len(A) == 1 else (A[i], B[0], A[j]) if len(B) == 1 else (A[i], B[i], B[j], A[j]))
    return raw(name, v, f, slot)


def leaf(name, root, yaw, pitch, L, W, slot, droop=1.0, fold=.22, shape=(.12, .55, .92, 1, .88, .58), th=.010, curl=0.0):
    """a thick two-sided leaf with a centre crease, bending down along its length. shape = half widths from stem to tip (tip = point)"""
    n = len(shape)
    h, s = V(math.sin(yaw), -math.cos(yaw), 0), V(math.cos(yaw), math.sin(yaw), 0)
    c, a, C, N = V(*root), pitch, [], []
    for i in range(n + 1):
        t = h * math.cos(a) + V(0, 0, 1) * math.sin(a)
        C.append(c.copy()); N.append(-h * math.sin(a) + V(0, 0, 1) * math.cos(a))
        c = c + t * L / n; a -= droop / n
    v, f = [], []
    U = (-1, -.52, 0, .52, 1)
    for i, w in enumerate(shape):
        w = w * W
        for u in U:
            v.append(C[i] + s * u * w + N[i] * (abs(u) * fold * w + (1 - u * u) * th * .5 + curl * u * u * w))
        for u in U[1:4]:
            v.append(C[i] + s * u * w + N[i] * (abs(u) * fold * w - (1 - u * u) * th * .5 - .001 + curl * u * u * w))
    tip = len(v); v.append(C[n])
    for i in range(n):
        A, B = i * 8, (i + 1) * 8
        top, bot = [0, 1, 2, 3, 4], [0, 5, 6, 7, 4]
        for k in range(4):
            if i < n - 1:
                f.append((A + top[k], A + top[k + 1], B + top[k + 1], B + top[k])); f.append((A + bot[k + 1], A + bot[k], B + bot[k], B + bot[k + 1]))
            else:
                f.append((A + top[k], A + top[k + 1], tip)); f.append((A + bot[k + 1], A + bot[k], tip))
    f += [(1, 0, 5), (2, 1, 5, 6), (3, 2, 6, 7), (4, 3, 7)]
    return raw(name, v, f, slot)


def band(name, pts, z0, z1, slot, loc=(0, 0, 0), off=.003, seg=20, r=.01, n=3):
    """painted stripe: hugs the same rounded profile between two heights"""
    P = fillet(pts, r, n)
    P = P[:np.argmax(P[:, 1]) + 1]
    zs = np.linspace(z0, z1, 4)
    R = np.interp(zs, P[:, 1], P[:, 0])
    return lathe(name, [(R[0] - .004, zs[0])] + [(a + off, z) for a, z in zip(R, zs)] + [(R[-1] - .004, zs[-1])], slot, loc, seg, 0)


def slab(name, loc, size, slot, r=.02, n=2, yaw=0.0):
    """rounded block, optionally turned about z"""
    o = box(name, (0, 0, 0), size, bevel=r, bseg=n)
    c, s = math.cos(yaw), math.sin(yaw)
    for v in o.data.vertices:
        x, y, z = v.co
        v.co = (x * c - y * s + loc[0], x * s + y * c + loc[1], z + loc[2])
    return S(o, slot)


def clay(name, f, lo, hi, tris, slot, h=.006, cut=None):
    """distance formula -> mesh (soft organic lumps)"""
    p = sculpt(name, '', '', '', '', f, lo, hi, tris, h=h, cut=cut)
    return raw(name, p.v, p.f, slot)


def extrude(name, outline, z0, z1, slot, r=.004, M=None):
    """flat rounded cut-out (knife blade, spatula). outline = ordered points in the plane"""
    P = np.asarray(outline, float)
    c = P.mean(0)
    inn = c + (P - c) * (1 - r / np.linalg.norm(P - c, axis=1).mean())
    rows = [(inn, z0), (P, z0 + r), (P, z1 - r), (inn, z1)]
    k = len(P)
    v = [(x, y, z) for Q, z in rows for x, y in Q] + [(*c, z0), (*c, z1)]
    f = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(3) for i in range(k)]
    f += [(4 * k, (i + 1) % k, i) for i in range(k)] + [(4 * k + 1, 3 * k + i, 3 * k + (i + 1) % k) for i in range(k)]
    v = np.array(v)
    return raw(name, v if M is None else v @ np.asarray(M)[:3, :3].T + np.asarray(M)[:3, 3], f, slot)


# ------------------------------------------------------------------ plants. (x, y, z) = middle of the pot's foot
def flowerpot(l, R=.15, H=.17, slot='potTerra', seg=18, saucer=True, foot=.72, band=True):
    l = V(*l)
    if saucer:
        lathe('saucer', [(0, 0), (R * .86, 0), (R * 1.02, .026), (R * .84, .014), (0, .014)], slot, l, seg, .006, 2)
        l = l + V(0, 0, .010)
    rim = [(R * .97, H * .70), (R * 1.13, H * .73), (R * 1.15, H * .97), (R * 1.08, H + .006), (R * .97, H)] if band else [(R * 1.04, H * .8), (R * 1.03, H), (R * .93, H)]
    lathe('pot', [(0, 0), (R * foot, 0)] + rim + [(R * .92, H * .84)], slot, l, seg, .010, 2)
    lathe('soil', [(R * 1.0, H * .84), (R * .80, H * .905), (0, H * .97)], 'soil', l, 12, 0)
    return l + V(0, 0, H * .92)


def plant_kumquat(l=(0, 0, 0), k=1.0):
    """little orange tree: the shop-front good-luck plant"""
    s = flowerpot(l, .150 * k, .165 * k, 'glaze')
    top = s + V(.004, 0, .075) * k
    tube('trunk', [s - V(0, 0, .02), s + V(.010, 0, .04) * k, top + V(0, 0, .03)], [.020 * k, .016 * k, .018 * k], 'woodDark', 5, 7)
    c = top + V(0, 0, .150) * k
    lumps = [(0, 0, .035, .128)] + [(math.sin(a) * .098, -math.cos(a) * .098, z, r) for a, z, r in ((.2, -.022, .088), (1.35, .010, .082), (2.5, -.030, .090), (3.7, .012, .084), (5.0, -.026, .088))] + [(.030, -.020, .118, .078)]
    lumps = [(c + V(x, y, z) * k, r * k) for x, y, z, r in lumps]

    def crown(P):
        d = sdf.union([sdf.ellipsoid(P, q, (r, r, r * .90)) for q, r in lumps], .006 * k)
        return d
    clay('crown', crown, c - .26 * k, c + .26 * k, 620, 'plant', .008 * k)
    for i, (yaw, up, z) in enumerate(((.42, .5, .11), (1.9, .3, .03), (4.3, .3, .04), (5.75, .35, .06))):      # sprigs break the round outline
        a = c + V(math.sin(yaw) * .118 * math.cos(up), -math.cos(yaw) * .118 * math.cos(up), z) * k
        for d in (-.35, .4):
            leaf('sprig', a, yaw + d, up + .3, .092 * k, .026 * k, 'plantLight' if i % 2 else 'plantDark', .9, .25, (.45, 1, .92), .014 * k)
    for yaw, z, r in ((-.35, .005, .152), (.75, .070, .140), (1.75, -.015, .158), (2.9, .055, .146), (4.05, -.005, .156), (5.2, .065, .138), (.25, .135, .100), (-1.05, .085, .132)):
        S(sphere('fruit', tuple(c + V(math.sin(yaw) * r, -math.cos(yaw) * r, z) * k), (.034 * k, .034 * k, .032 * k), 9, 6), 'fruit')


def plant_broadleaf(l=(0, 0, 0), k=1.0):
    """big soft leaves in a terracotta pot"""
    s = flowerpot(l, .135 * k, .165 * k, 'potTerra')
    spec = [(-.55, 1.18, .300, .078, 1.95, 'plantDark'), (.62, 1.12, .310, .080, 1.85, 'plant'), (1.70, 1.18, .300, .078, 1.90, 'plantDark'), (2.75, 1.15, .300, .078, 1.80, 'plant'), (3.80, 1.18, .300, .078, 1.85, 'plantDark'), (4.85, 1.12, .305, .080, 1.90, 'plant'),
            (.05, 1.40, .290, .070, 1.30, 'plantLight'), (2.15, 1.42, .300, .070, 1.15, 'plant'), (4.25, 1.42, .295, .070, 1.20, 'plantLight'), (5.60, 1.52, .280, .056, .70, 'plantLight')]
    for i, (yaw, pitch, L, W, droop, slot) in enumerate(spec):
        r = s + V(math.sin(yaw), -math.cos(yaw), 0) * .022 * k
        leaf('leaf', r, yaw, pitch, L * k, W * k, slot, droop, .20, (.13, .34, .74, .98, 1, .90, .64), .026 * k)


def plant_scallion(l=(0, 0, 0), k=1.0):
    """spring onions growing in a white fish box: every alley kitchen has one"""
    l = V(*l)
    W, D, H = .40 * k, .27 * k, .150 * k
    slab('fbox', l + V(0, 0, H / 2), (W, D, H), 'foam', .024 * k, 3)
    slab('frim', l + V(0, 0, H - .010 * k), (W + .030 * k, D + .030 * k, .038 * k), 'foam', .015 * k, 3)
    slab('fsoil', l + V(0, 0, H + .004 * k), (W - .046 * k, D - .046 * k, .018 * k), 'soil', .006 * k, 1)
    for x in (-1, 1):
        slab('fgrip', l + V(x * W * .30, -D / 2 - .001, H * .42), (.066 * k, .010 * k, .026 * k), 'metalDark', .004 * k, 1)
    rng = np.random.RandomState(7)
    for i, (x, y) in enumerate([(-.130, .030), (-.075, -.045), (-.030, .050), (.020, -.030), (.070, .045), (.128, -.035), (.140, .050)]):
        b = l + V(x, y, .148) * k
        h = (.17 + .05 * rng.rand()) * k
        lean = V(rng.rand() - .5, rng.rand() - .6, 0) * .05 * k
        tube('white', [b, b + V(0, 0, .050 * k) + lean * .1], [.0165 * k, .0150 * k], 'foam', None, 6)
        for j in range(3):
            a = i * 1.3 + j * 2.1
            o = V(math.sin(a), -math.cos(a), 0)
            e = b + lean + o * (.040 + .018 * j) * k + V(0, 0, h * (1 - .13 * j))
            bend = e + o * .040 * k + V(0, 0, -.012 * k) if (i + j) % 3 == 0 else e + o * .016 * k + V(0, 0, .034 * k)
            tube('green', [b + V(0, 0, .040 * k) + lean * .1, b + lean * .5 + o * .012 * k + V(0, 0, h * .55), e, bend], [.0110 * k, .0130 * k, .0105 * k, .0040 * k], ('plant', 'plantDark', 'plantLight')[j], 6, 4)


def plant_sword(l=(0, 0, 0), k=1.0):
    """snake plant: upright blades with pale edges in a round glazed pot"""
    l = V(*l)
    pot = [(0, 0), (.085, 0), (.150, .075), (.138, .160), (.120, .172), (.106, .160), (.104, .135)]
    lathe('pot', pot, 'foam', l, 20, .02, 3)
    band('stripe', pot, .070, .118, 'glaze', l, .003, 20, .02)
    lathe('soil', [(.112, .135), (.08, .152), (0, .158)], 'soil', l, 12, 0)
    b = l + V(0, 0, .148)
    for i, (x, y, yaw, h, w, tilt) in enumerate(((0, .012, .15, .310, .036, .04), (-.046, -.012, -.5, .235, .034, .14), (.050, -.006, .6, .262, .034, .15), (-.022, -.050, -.1, .175, .031, .16), (.030, -.046, .35, .140, .029, .22), (-.040, .050, 2.7, .255, .033, .14), (.046, .052, 3.6, .215, .032, .16))):
        for grow, th, slot in ((1.0, .011, 'plantLight'), (.70, .0165, 'plantDark')):            # a dark blade a little thicker than its pale rim
            leaf('blade', b + V(x, y, 0), yaw, math.pi / 2 - tilt, h * (1 if grow == 1 else .95), w * grow, slot, .10, .12, (.62, .90, 1, .66), th)


# ------------------------------------------------------------------ rectangular hollows
def loft(name, rows, slot, loc=(0, 0, 0), m=3, close=(True, True), ring=False, keep=False):
    """stack of rounded rectangles: rows = [(half x, half y, corner radius, z[, centre x, centre y])...]; ring joins last to first"""
    v, R = [], []
    rows = [tuple(q) for q in rows]
    if not ring:                                                                      # a flat margin inside each lid keeps edge shading at the edge (else the lid shows an X)
        inner = lambda q: (q[0] - .022, q[1] - .022, max(q[2] - .016, .008), q[3]) + q[4:]
        rows = ([inner(rows[0])] if close[0] and min(rows[0][:2]) > .09 else []) + rows + ([inner(rows[-1])] if close[1] and min(rows[-1][:2]) > .09 else [])
    for q in rows:
        hx, hy, r, z = q[:4]; cx, cy = q[4:6] if len(q) > 4 else (0, 0)
        r = min(r, hx - 1e-4, hy - 1e-4)
        R.append(list(range(len(v), len(v) + 4 * (m + 1))))
        for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(m + 1):
                a = math.pi / 2 * (k + j / m)
                v.append((cx + sx * (hx - r) + r * math.cos(a), cy + sy * (hy - r) + r * math.sin(a), z))
    n, f = len(R[0]), []
    for A, B in list(zip(R, R[1:])) + ([(R[-1], R[0])] if ring else []):
        f += [(A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]) for i in range(n)]
    if not ring:
        for on, A, flip in ((close[0], R[0], True), (close[1], R[-1], False)):
            if on:
                c = len(v); v.append(tuple(np.mean([v[i] for i in A], 0)))
                f += [(c, A[(i + 1) % n], A[i]) if flip else (c, A[i], A[(i + 1) % n]) for i in range(n)]
    return raw(name, np.array(v) + V(*loc), f, slot, keep)


def tray(name, hx, hy, z, h, slot, lip=.018, r=.04, loc=(0, 0, 0), floor=.010, m=3):
    """shallow open tray with a rounded lip"""
    b = min(.006, h * .3)
    return loft(name, [(hx - b, hy - b, r, z), (hx, hy, r, z + b), (hx, hy, r, z + h - b), (hx - b, hy - b, r, z + h), (hx - lip + b, hy - lip + b, r - lip * .6, z + h), (hx - lip, hy - lip, r - lip * .7, z + h - b), (hx - lip, hy - lip, r - lip * .7, z + floor)], slot, loc, m)


def prism(name, prof, y0, y1, slot):
    """cross-section (x, z) pulled straight along y: tiles without a seam"""
    P = np.asarray(prof, float); k = len(P); c = P.mean(0)
    v = [(x, y, z) for y in (y0, y1) for x, z in P] + [(c[0], y0, c[1]), (c[0], y1, c[1])]
    f = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [(2 * k, (i + 1) % k, i) for i in range(k)] + [(2 * k + 1, k + i, k + (i + 1) % k) for i in range(k)]
    return raw(name, v, f, slot)


# ------------------------------------------------------------------ cooking
def knob(x, z, y=-.352, r=.030, slot='trim', mark='stoveTop'):
    lathe('knob', [(0, -.004), (r, -.004), (r * .92, .024), (0, .026)], slot, (x, y, z), 14, .007, 2, axis=(0, -1, 0))
    slab('kmark', (x, y - .027, z + r * .30), (.007, .006, r * .9), mark, .002, 1)


def stove(front='oven'):
    """red range: oven door with a rail, two knobs, thick dark hob"""
    slab('body', (0, .005, .222), (.70, .67, .40), 'stove', .045, 3)
    slab('plinth', (0, .01, .03), (.62, .60, .06), 'stoveTop', .01, 1)
    slab('hob', (0, 0, .49), (.745, .735, .064), 'stoveTop', .026, 3)
    slab('door', (0, -.332, .200), (.50, .030, .235), 'stove', .012, 2)
    slab('glass', (0, -.345, .182), (.36, .018, .125), 'stoveTop', .008, 2)
    tube('rail', [(-.20, -.352, .290), (-.20, -.378, .290), (.20, -.378, .290), (.20, -.352, .290)], .011, 'metal', None, 6)
    for x in (-.24, .24):
        knob(x, .405)


def grate(z=TOP, r=.155, slot='burner'):
    lathe('burner', [(0, z - .004), (.062, z - .004), (.066, z + .010), (.040, z + .018), (0, z + .018)], 'metalDark', (0, 0, 0), 14, .005, 2)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        d = V(math.sin(a), -math.cos(a), 0)
        tube('prong', [d * r * 1.12 + V(0, 0, z - .004), d * r * 1.10 + V(0, 0, z + .026), d * .055 + V(0, 0, z + .028)], .0115, slot, None, 6)


def stove_pot():
    stove(); grate()
    z = TOP + .034
    lathe('pot', [(0, z), (.150, z), (.176, z + .050), (.176, z + .248), (.190, z + .255), (.186, z + .276), (.160, z + .274), (.153, z + .244), (.150, z + .190)], 'pot', (0, 0, 0), 26, .016, 3)
    lathe('potband', [(.170, z + .204), (.1815, z + .208), (.1815, z + .228), (.170, z + .232)], 'potDark', (0, 0, 0), 26, .004, 2)
    lathe('soup', [(.158, z + .218), (.150, z + .224), (0, z + .228)], 'water', (0, 0, 0), 18, 0)
    for s in (1, -1):
        tube('ear', [(s * .165, -.050, z + .178), (s * .232, -.044, z + .188), (s * .232, .044, z + .188), (s * .165, .050, z + .178)], .0165, 'potDark', 8, 7)


def stove_pan():
    stove(); grate()
    z = TOP + .034
    lathe('pan', [(0, z), (.150, z), (.196, z + .058), (.184, z + .064), (.146, z + .018), (0, z + .018)], 'burner', (0, 0, 0), 26, .010, 3)
    lathe('coat', [(.143, z + .0205), (0, z + .0225)], 'stoveTop', (0, 0, 0), 18, 0)
    d = unit(V(.80, -.60, 0))
    tube('steel', [d * .180 + V(0, 0, z + .050), d * .235 + V(0, 0, z + .064)], [.014, .012], 'metal', None, 7)
    tube('grip', [d * .230 + V(0, 0, z + .062), d * .300 + V(0, 0, z + .076), d * .375 + V(0, 0, z + .080)], [.0165, .0205, .0190], 'woodDark', 5, 8)


def stove_wok():
    stove()
    z = TOP
    lathe('ringstand', [(.168, z - .004), (.186, z - .004), (.170, z + .044), (.150, z + .044), (.150, z)], 'burner', (0, 0, 0), 24, .006, 2)
    lathe('wok', [(0, z + .012), (.120, z + .018), (.215, z + .062), (.284, z + .134), (.290, z + .146), (.276, z + .148), (.205, z + .078), (.110, z + .040), (0, z + .036)], 'metalDark', (0, 0, 0), 30, [0, .05, .06, .006, .008, .006, .06, .05, 0], 3)
    d = unit(V(.78, -.62, 0))
    tube('neck', [d * .284 + V(0, 0, z + .124), d * .322 + V(0, 0, z + .150)], [.018, .016], 'metal', None, 7)
    tube('grip', [d * .312 + V(0, 0, z + .147), d * .370 + V(0, 0, z + .172), d * .430 + V(0, 0, z + .186)], [.0205, .0250, .0225], 'woodDark', 5, 8)
    p = V(-d[1], d[0], 0)
    tube('ear', [-d * .286 + p * .052 + V(0, 0, z + .122), -d * .330 + p * .038 + V(0, 0, z + .152), -d * .330 - p * .038 + V(0, 0, z + .152), -d * .286 - p * .052 + V(0, 0, z + .122)], .0135, 'metal', 8, 6)


def stove_grill():
    """flat iron griddle with a splash guard, a grease drawer and a scraper"""
    slab('body', (0, .005, .215), (.70, .67, .385), 'stove', .045, 3)
    slab('plinth', (0, .01, .03), (.62, .60, .06), 'stoveTop', .01, 1)
    slab('deck', (0, 0, .455), (.745, .735, .115), 'metal', .028, 3)
    g = loft('guard', [(.352, .300, .05, .505), (.352, .300, .05, .600), (.344, .292, .044, .608), (.330, .278, .034, .608), (.322, .270, .030, .600), (.322, .270, .030, .505)], 'metal', (0, .020, 0), 3, ring=True)
    for v in g.data.vertices:
        if v.co.z > .55:
            v.co.z -= .034 * min(1, max(0, (.20 - v.co.y) / .30))
    loft('plate', [(.326, .274, .03, .520), (.326, .274, .03, .562), (.316, .264, .026, .568)], 'burner', (0, .020, 0), 3)
    slab('gutter', (0, -.330, .515), (.52, .040, .020), 'stoveTop', .006, 1)
    for x in (-.21, 0, .21):
        knob(x, .440, -.366, .034, 'tomato', 'trim')
    slab('drawer', (0, -.332, .265), (.46, .028, .110), 'metal', .012, 2)
    tube('dgrip', [(-.09, -.345, .268), (-.09, -.372, .268), (.09, -.372, .268), (.09, -.345, .268)], .010, 'metalDark', None, 6)


def stove_fry():
    """deep fryer: steel tank, hot oil, wire basket hung on the back rail"""
    slab('body', (0, .005, .215), (.70, .67, .385), 'stove', .045, 3)
    slab('plinth', (0, .01, .03), (.62, .60, .06), 'stoveTop', .01, 1)
    o, i = .345, .285
    loft('tank', [(o, .340, .05, .395), (o + .02, .358, .06, .415), (o + .02, .358, .06, .570), (o + .012, .350, .055, .586), (o - .012, .326, .05, .592), (i + .014, .264, .05, .592), (i, .250, .044, .578), (i - .010, .240, .040, .500)], 'metal', (0, 0, 0), 4)
    loft('oil', [(i - .002, .248, .042, .553), (i - .020, .230, .040, .557)], 'oil', (0, 0, 0), 4)
    zz = .586
    loft('hoop', [(.222, .180, .04, zz - .004), (.234, .192, .045, zz + .008), (.222, .180, .04, zz + .020), (.210, .168, .035, zz + .008)], 'metalDark', (0, .012, 0), 3, ring=True)
    for x in (-.140, -.047, .047, .140):
        tube('wire', [(x, -.162, zz + .006), (x, -.150, zz - .026), (x, .174, zz - .026), (x, .186, zz + .006)], .0075, 'metalDark', None, 5)
    for y in (-.085, .010, .105):
        tube('wire', [(-.216, y, zz + .006), (-.204, y, zz - .022), (.204, y, zz - .022), (.216, y, zz + .006)], .0075, 'metalDark', None, 5)
    tube('arm', [(0, -.178, zz + .010), (0, -.222, zz + .060), (0, -.262, zz + .092)], [.011, .012, .012], 'metalDark', 4, 6)
    tube('grip', [(0, -.255, zz + .087), (0, -.300, zz + .118), (0, -.348, zz + .138)], [.019, .023, .021], 'tomato', 4, 8)
    knob(-.17, .290); knob(.17, .290)
    slab('drain', (0, -.342, .290), (.12, .024, .050), 'metalDark', .008, 1)


def drinks():
    """two insulated tea barrels with taps over a drip tray. Stands on a counter; cups go in front at y = -0.14"""
    slab('stand', (0, .170, TOP + .040), (.66, .30, .080), 'woodDark', .016, 2)
    for x, tone in ((-.165, 'glaze'), (.165, 'fruit')):
        l = V(x, .175, TOP + .076)
        lathe('barrel', [(0, 0), (.146, 0), (.150, .030), (.150, .300), (.140, .318), (0, .318)], 'metal', l, 22, .012, 2)
        for z in (.030, .272):
            lathe('hoop', [(.146, z), (.1555, z + .003), (.1555, z + .019), (.146, z + .022)], 'metalDark', l, 22, .003, 2)
        lathe('label', [(.146, .100), (.1535, .103), (.1535, .222), (.146, .225)], tone, l, 22, .003, 2)
        lathe('lid', [(0, .310), (.150, .310), (.156, .322), (.146, .346), (.060, .358), (0, .360)], 'stoveTop', l, 22, .010, 2)
        lathe('lknob', [(0, .352), (.022, .352), (.034, .376), (.024, .392), (0, .394)], 'stoveTop', l, 12, .008, 2)
        t = l + V(0, -.150, .062)
        tube('tap', [t + V(0, .012, 0), t + V(0, -.050, 0), t + V(0, -.062, -.034)], [.017, .017, .014], 'metalDark', None, 8)
        tube('lever', [t + V(0, -.034, .012), t + V(0, -.040, .050)], [.009, .016], 'tomato', None, 7)
    tray('drip', .300, .125, TOP, .030, 'metalDark', .020, .034, (0, -.150, 0))
    for y in (-.215, -.172, -.129, -.086):
        slab('slat', (0, y, TOP + .0205), (.535, .020, .010), 'metal', .003, 1)


# ------------------------------------------------------------------ working and serving
def board():
    """thick board with end grain and a cleaver at the back"""
    z = TOP
    slab('board', (-.015, -.015, z + .0205), (.45, .37, .041), 'board', .014, 3)
    for s in (1, -1):
        slab('endgrain', (-.015 + s * .235, -.015, z + .0205), (.040, .374, .042), 'wood', .012, 2)
    a = math.radians(-9)
    M = np.array([[math.cos(a), -math.sin(a), 0, .110], [math.sin(a), math.cos(a), 0, .152], [0, 0, 1, z + .0425]])
    extrude('blade', [(-.105, -.044), (-.060, -.049), (.040, -.049), (.080, -.045), (.082, .036), (.070, .042), (-.098, .042), (-.110, .030)], 0, .011, 'knife', .004, M)
    p = lambda x: tuple(M[:, :3] @ V(x, .012, .009) + M[:, 3])
    tube('collar', [p(.078), p(.098)], .0135, 'metalDark', None, 7)
    tube('handle', [p(.096), p(.140), p(.186)], [.0155, .0185, .0170], 'woodDark', 4, 8)


def plate_rack():
    """low wooden tray with a cloth: clean plates are stacked on it by the game"""
    tray('rack', .245, .215, TOP, .034, 'wood', .022, .05, (0, 0, 0), .002, 4)
    loft('cloth', [(.224, .194, .036, TOP + .001), (.222, .192, .036, TOP + .004), (.210, .180, .030, TOP + .006)], 'mat', (0, 0, 0), 3)


def sink(cabinet_front):
    """a real basin (dirty plates lie in it, z = .46) and a draining rack at the back right (clean ones, z = .60)"""
    cabinet_front()
    bx, by, cx, cy = .225, .225, -.105, -.045
    o = .3725
    loft('counter', [(o - .012, o - .010, .03, .466), (o, o, .035, .478), (o, o, .035, .507), (o - .012, o - .010, .03, TOP), (o - .030, o - .028, .03, TOP), (bx + .010, by + .010, .055, TOP, cx, cy), (bx + .004, by + .004, .05, .500, cx, cy), (bx + .004, by + .004, .05, .466, cx, cy)], 'top', (0, 0, 0), 4, ring=True)
    loft('basin', [(bx + .028, by + .028, .070, TOP - .004), (bx + .030, by + .030, .070, TOP + .008), (bx + .020, by + .020, .064, TOP + .014), (bx + .002, by + .002, .052, TOP + .012), (bx - .010, by - .010, .048, TOP - .008), (bx - .020, by - .020, .046, .438), (bx - .070, by - .070, .040, .424)], 'metal', (cx, cy, 0), 4, (False, True), keep=True)
    loft('water', [(bx - .014, by - .014, .046, .4680), (bx - .040, by - .040, .040, .4700)], 'water', (cx, cy, 0), 4)
    for x, y, r in ((-.275, .110, .034), (-.232, .128, .026), (-.288, .062, .024), (-.245, .088, .022), (-.190, .134, .018)):
        S(sphere('foam', (x, y, .474), (r, r, r * .8), 9, 6), 'foam')
    lathe('tapfoot', [(.040, TOP - .002), (.040, TOP + .012), (.026, TOP + .030), (0, TOP + .032)], 'metal', (cx, .262, 0), 14, .008, 2)
    tube('tap', [(cx, .262, TOP + .02), (cx, .264, TOP + .150), (cx, .215, TOP + .212), (cx, .140, TOP + .196), (cx, .118, TOP + .140)], [.021, .020, .019, .019, .021], 'metal', 13, 9)
    for s, c in ((-1, 'tomato'), (1, 'glaze')):
        lathe('valve', [(0, TOP - .002), (.022, TOP - .002), (.018, TOP + .030), (.030, TOP + .034), (.030, TOP + .050), (0, TOP + .054)], c, (cx + s * .098, .268, 0), 11, .006, 2)
    for y in (.030, .200):                                                             # rack: two rails and five bars
        tube('rail', [(.140, y, TOP + .062), (.345, y, TOP + .062)], .0115, 'wood', None, 6)
        for x in (.152, .333):
            tube('leg', [(x, y, TOP), (x, y, TOP + .062)], .0105, 'woodDark', None, 6)
    for x in np.linspace(.160, .325, 5):
        tube('bar', [(x, .018, TOP + .070), (x, .212, TOP + .070)], .0085, 'wood', None, 5)
    slab('sponge', (.225, -.235, TOP + .018), (.110, .072, .030), 'bell', .010, 2, .3)
    slab('scourer', (.225, -.235, TOP + .037), (.108, .070, .012), 'plantDark', .004, 1, .3)


def serving(bell=True):
    """pass: steel ledge, soft mat with a stitched border, ticket rail; the bell is what players look for"""
    z = TOP
    loft('mat', [(.300, .272, .05, z - .002), (.306, .278, .055, z + .008), (.298, .270, .05, z + .015), (.282, .254, .04, z + .015), (.276, .248, .036, z + .011), (.236, .208, .024, z + .011)], 'mat', (0, -.030, 0), 4)
    loft('stitch', [(.262, .234, .034, z + .0105), (.260, .232, .034, z + .0145), (.252, .224, .030, z + .0145), (.250, .222, .030, z + .0105)], 'trim', (0, -.030, 0), 3, ring=True)
    if not bell:
        return
    slab('rail', (-.115, .300, z + .038), (.420, .034, .026), 'metalDark', .010, 2)
    for x in (-.300, .070):
        slab('foot', (x, .300, z + .014), (.030, .040, .034), 'metalDark', .006, 1)
    for x, h, a, c in ((-.240, .120, .05, 'foam'), (-.130, .096, -.04, 'jar3'), (-.022, .110, .06, 'foam')):                   # order slips
        slab('slip', (x, .278, z + .036 + h * .5), (.080, .007, h), c, .002, 1, a)
        for k in range(2):
            slab('line', (x, .2735, z + .058 + h * .5 - k * .026), (.050, .004, .008), 'ink', .001, 1, a)
    b = V(.225, .245, z)
    lathe('bellfoot', [(0, 0), (.086, 0), (.086, .018), (.070, .026), (0, .026)], 'stoveTop', b, 18, .007, 2)
    lathe('bell', [(.076, .024), (.080, .034), (.070, .074), (.034, .100), (0, .104)], 'bell', b, 20, .022, 3)
    lathe('button', [(0, .098), (.012, .098), (.012, .112), (.021, .116), (.018, .130), (0, .132)], 'bell', b, 10, .004, 2)


def bin_():
    """pedal bin: ribbed drum, bag folded over the rim, domed lid"""
    rib = lambda a, r, h: 1 + (.020 * math.cos(a * 16) if .08 < h < .36 else 0)
    lathe('drum', [(0, .020), (.190, .020), (.204, .060), (.2065, .100), (.2215, .335), (.226, .400), (.226, .432), (0, .432)], 'bin', (0, 0, 0), 32, [0, .02, .02, .01, .01, .02, .01, 0], 3, shape=rib)
    lathe('foot', [(0, 0), (.202, 0), (.206, .034), (.180, .046)], 'metalDark', (0, 0, 0), 22, .010, 2)
    lathe('bag', [(.214, .372), (.236, .378), (.240, .414), (.226, .428)], 'foam', (0, 0, 0), 28, .008, 2, shape=lambda a, r, h: 1 + (.014 * math.cos(a * 9 + 1) if h < .39 else 0))
    lathe('lid', [(0, .424), (.240, .424), (.250, .440), (.236, .474), (.130, .514), (0, .524)], 'binLid', (0, 0, 0), 26, [0, .01, .012, .03, .07, 0], 3)
    tube('grip', [(-.066, 0, .506), (-.058, 0, .546), (.058, 0, .546), (.066, 0, .506)], .0165, 'binLid', 8, 7)
    slab('pedal', (0, -.232, .026), (.105, .086, .022), 'metalDark', .009, 2)
    slab('hinge', (0, .236, .432), (.110, .036, .046), 'metalDark', .010, 2)


def crate():
    """open slatted box; what is inside comes on top (floor z = .56)"""
    slab('cfloor', (0, 0, .545), (.560, .500, .026), 'woodDark', .005, 1)
    for x in (-1, 1):
        for y in (-1, 1):
            slab('post', (x * .272, y * .242, .612), (.044, .044, .172), 'woodDark', .008, 1)
    for i, z in enumerate((.575, .650)):
        for s in (-1, 1):
            slab('side', (0, s * .272, z), (.632, .026, .058), 'wood', .010, 2, (i * 2 - 1) * s * .006)
            slab('end', (s * .302, 0, z), (.026, .530, .058), 'wood', .010, 2)


def table():
    """guest table: round top, cream cloth with a coloured band and a softly scalloped drop"""
    lathe('foot', [(0, 0), (.176, 0), (.170, .026), (.070, .052), (.052, .090), (.040, .300), (.070, .335), (0, .335)], 'woodDark', (0, 0, 0), 16, [0, .012, .014, .03, .03, 0, 0, 0], 2)
    lathe('top', [(0, .326), (.325, .326), (.345, .338), (.345, .362), (.325, .374), (0, .374)], 'wood', (0, 0, 0), 24, 0)
    wave = lambda a, r, h: 1 + .034 * math.cos(a * 10) * min(1, max(0, (.372 - h) / .15))
    lathe('cloth', [(0, .3860), (.330, .3860), (.354, .372), (.360, .310), (.372, .215), (.360, .215), (.344, .345)], 'cloth', (0, 0, 0), 36, [0, .02, .014, .02, 0, 0, 0], 2, shape=wave)
    lathe('band', [(.232, .3855), (.236, .3885), (.290, .3885), (.294, .3855)], 'awning', (0, 0, 0), 32, 0)


def belt():
    """one tile of conveyor, runs towards -y; tiles join without a seam"""
    h = .375
    prism('frame', [(-.300, 0), (.300, 0), (.300, .430), (-.300, .430)], -h, h, 'metalDark')
    for s in (-1, 1):
        prism('strip', [(s * .290, .115), (s * .314, .115), (s * .320, .124), (s * .320, .296), (s * .314, .305), (s * .290, .305)], -h, h, 'metal')
    prism('belt', [(-.246, .425), (.246, .425), (.246, .474), (.234, .480), (-.234, .480), (-.246, .474)], -h, h, 'belt')
    for s in (-1, 1):
        q = [(math.cos(a) * .030, math.sin(a) * .034) for a in np.arange(8) / 8 * TAU + .3]
        prism('rail', [(s * .278 + x, .470 + z) for x, z in q], -h, h, 'bell')
        for y in (-.250, 0, .250):
            lathe('bolt', [(0, -.002), (.026, -.002), (.022, .012), (0, .014)], 'metalDark', (s * .318, y, .208), 10, .004, 2, axis=(s, 0, 0))
    for y in (-.3125, -.1875, .1875, .3125):
        slab('cleat', (0, y, .481), (.440, .022, .010), 'burner', .003, 1)
    for s in (-1, 1):                                                                 # arrow, readable at phone size
        slab('arrow', (s * .055, -.010, .4835), (.175, .046, .009), 'jar3', .003, 1, s * .75)


def cornerbox():
    """low storage chest that fills a corner; top at z = .44"""
    slab('chest', (0, 0, .200), (.690, .690, .360), 'woodDark', .012, 1)
    slab('lid', (0, 0, .408), (.750, .750, .064), 'wood', .024, 3)
    for x in (-1, 1):
        for y in (-1, 1):
            slab('post', (x * .327, y * .327, .195), (.074, .074, .390), 'wood', .014, 2)
    for z in (.098, .204, .310):
        for x, y, a in ((0, -.346, 0), (.346, 0, 1), (-.346, 0, 1)):
            slab('plank', (x, y, z), (.024, .575, .090) if a else (.575, .024, .090), 'wood', .010, 1)


def sacks():
    """two flour sacks, one open with a scoop"""
    def bag(c, w, h, yaw, open_=False):
        c = V(*c)
        sag = lambda a, r, z: 1 + .10 * math.cos(2 * (a - yaw)) + .030 * math.cos(5 * a + yaw)
        top = [(w * .92, h * .80), (w * 1.02, h * .90), (w * .92, h * .97), (w * .76, h * .90), (w * .74, h * .78)] if open_ else [(w * .80, h * .78), (w * .34, h * .86), (w * .20, h * .91), (w * .40, h * 1.06), (w * .30, h * 1.05), (0, h * .98)]
        lathe('sack', [(0, 0), (w * .84, 0), (w * 1.06, h * .22), (w * 1.02, h * .55)] + top, 'cloth', c, 20, .045, 3, shape=sag)
        if open_:
            lathe('flour', [(w * .80, h * .80), (w * .40, h * .90), (0, h * .95)], 'foam', c, 14, .03, 2, shape=sag)
        else:
            lathe('string', [(w * .17, h * .880), (w * .28, h * .885), (w * .28, h * .925), (w * .17, h * .930)], 'awning', c, 14, .008, 2, shape=sag)
        lathe('stripe', [(w * 1.02, h * .30), (w * 1.075, h * .31), (w * 1.065, h * .42), (w * 1.00, h * .43)], 'awning' if open_ else 'glaze', c, 20, .004, 2, shape=sag)
    bag((-.120, .070, 0), .175, .330, .4)
    bag((.140, -.090, 0), .160, .230, -.3, True)
    tube('scoop', [(.150, -.110, .205), (.205, -.165, .265), (.232, -.190, .292)], [.012, .013, .016], 'woodDark', 4, 7)


def jars():
    """pickling crocks with tied cloth lids"""
    for x, y, w, h, c, lid in ((-.115, .085, .150, .300, 'potTerra', 'cloth'), (.150, .020, .120, .220, 'glaze', 'foam'), (-.010, -.185, .098, .165, 'jar3', 'cloth')):
        body = [(0, 0), (w * .62, 0), (w, h * .40), (w * .90, h * .72), (w * .62, h * .86), (w * .62, h * .95)]
        lathe('crock', body, c, (x, y, 0), 20, [0, .02, .10, .08, .02, 0], 3)
        lathe('lid', [(w * .60, h * .86), (w * .80, h * .845), (w * .70, h * .925), (w * .68, h * .99), (w * .40, h * 1.05), (0, h * 1.07)], lid, (x, y, 0), 20, [0, .006, .01, .02, .03, 0], 3, shape=lambda a, r, z, w=w, h=h: 1 + (.06 * math.cos(a * 8) if z < h * .87 else 0))
        lathe('tie', [(w * .64, h * .912), (w * .76, h * .914), (w * .76, h * .952), (w * .64, h * .954)], 'awning', (x, y, 0), 16, .006, 2)


# ------------------------------------------------------------------ walls
def window(y):
    """deep frame, half curtain on a rod, herb pot on the sill"""
    slab('frame', (0, y - .070, 1.18), (.62, .09, .58), 'windowFrame', .035, 3)
    slab('glass', (0, y - .108, 1.18), (.49, .022, .45), 'window', .012, 1)
    slab('bar', (0, y - .120, 1.18), (.036, .030, .45), 'windowFrame', .010, 1)
    slab('bar2', (0, y - .120, 1.255), (.49, .030, .034), 'windowFrame', .010, 1)
    slab('sill', (0, y - .160, .905), (.74, .150, .050), 'windowFrame', .018, 2)
    tube('rod', [(-.275, y - .150, 1.375), (.275, y - .150, 1.375)], .012, 'woodDark', None, 6)
    for s in (-1, 1):                                                                 # curtains pulled to the sides
        n, rows = 13, ((1.385, 1.0, 0), (1.25, .90, .2), (1.13, .74, .7), (1.095, .60, 1), (1.05, .72, .6), (.990, .80, .3))
        v = []
        for z, wide, tie in rows:
            for i in range(n):
                u = i / (n - 1)
                f = math.sin(u * math.pi * 6) * .013 * (1 - .45 * tie)
                v.append((s * (.262 - u * .150 * wide), y - .150 + f - .010, z))
        k = len(v)
        v += [(a, b + .010, c) for a, b, c in v]
        f = []
        for r in range(len(rows) - 1):
            for i in range(n - 1):
                a, b, c, d = r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i
                f += [(a, b, c, d), (k + b, k + a, k + d, k + c)]
        for r in range(len(rows) - 1):
            for i in (0, n - 1):
                a, d = r * n + i, (r + 1) * n + i
                f.append((a, d, k + d, k + a) if i == 0 else (d, a, k + a, k + d))
        b0 = (len(rows) - 1) * n
        f += [(b0 + i, b0 + i + 1, k + b0 + i + 1, k + b0 + i) for i in range(n - 1)] + [(i + 1, i, k + i, k + i + 1) for i in range(n - 1)]
        raw('curtain', v, f, 'cloth')
        slab('tieband', (s * .214, y - .158, 1.095), (.108, .042, .022), 'awning', .008, 1)
    herb((.215, y - .172, .930), .62)
    herb((.075, y - .172, .930), .50, 'glaze', 2.0)


def herb(l, k=1.0, slot='potTerra', turn=0.0):
    """small windowsill pot"""
    s = flowerpot(l, .100 * k, .125 * k, slot, 12, False)
    for i in range(7):
        a = turn + i * TAU / 6
        inner = i == 6
        leaf('herb', s, a, 1.45 if inner else .80 + .25 * (i % 2), (.150 if inner else .175) * k, .050 * k, ('plant', 'plantDark', 'plantLight')[i % 3], .9, .28, (.45, .95, 1, .74), .018 * k)


def shelf(y):
    """shelf with brackets: preserving jars, a sauce bottle, a stack of bowls; tools hang below the rail"""
    slab('shelf', (0, y - .150, 1.120), (.690, .180, .040), 'wood', .014, 2)
    for x in (-.250, .250):
        tube('bracket', [(x, y - .070, 1.000), (x, y - .090, 1.085), (x, y - .200, 1.098)], .013, 'metalDark', 6, 6)
    tube('trail', [(-.215, y - .105, 1.075), (.215, y - .105, 1.075)], .0085, 'metalDark', None, 6)
    for x, kind in ((-.150, 0), (.010, 1), (.150, 2)):
        tube('thook', [(x, y - .105, 1.082), (x, y - .128, 1.070), (x, y - .122, 1.052)], .006, 'metalDark', None, 5)
        tube('thandle', [(x, y - .122, 1.056), (x, y - .122, .985)], [.0125, .0105], ('tomato', 'woodDark', 'glaze')[kind], None, 7)
        tube('tstem', [(x, y - .122, .990), (x, y - .122, .945)], .007, 'metal', None, 6)
        if kind == 0:
            lathe('ladle', [(0, -.030), (.030, -.018), (.040, .010), (.032, .010), (0, -.014)], 'metal', (x, y - .140, .935), 10, .010, 2, axis=(0, -.7, .7))
        else:
            slab('tool', (x, y - .122, .915), (.062, .013, .078) if kind == 1 else (.050, .020, .070), 'wood' if kind == 1 else 'metal', .006 if kind == 1 else .0095, 2)
    z = 1.140
    for x, h, c, w in ((-.255, .165, 'jar1', .066), (-.110, .125, 'jar2', .062)):
        lathe('jar', [(0, 0), (w * .92, 0), (w, .020), (w, h * .74), (w * .70, h * .90), (w * .70, h)], c, (x, y - .150, z), 13, .018, 2)
        lathe('label', [(w * .98, h * .24), (w * 1.05, h * .26), (w * 1.05, h * .60), (w * .98, h * .62)], 'foam', (x, y - .150, z), 13, 0)
        lathe('cork', [(0, h * .92), (w * .82, h * .92), (w * .88, h * 1.12), (0, h * 1.15)], 'wood', (x, y - .150, z), 12, .008, 2)
    lathe('bottle', [(0, 0), (.040, 0), (.042, .110), (.018, .160), (.018, .196), (0, .196)], 'ink', (.020, y - .150, z), 11, .018, 2)
    lathe('blabel', [(.038, .036), (.0445, .038), (.0445, .092), (.038, .094)], 'jar3', (.020, y - .150, z), 11, 0)
    lathe('cap', [(0, .188), (.022, .188), (.022, .218), (0, .220)], 'tomato', (.020, y - .150, z), 10, .005, 2)
    for i, c in enumerate(('plate', 'glaze', 'plate')):
        zz = z + i * .034
        lathe('bowl', [(0, zz), (.044, zz), (.046, zz + .012), (.088, zz + .058), (.082, zz + .064), (.050, zz + .024), (0, zz + .020)], c, (.205, y - .150, 0), 14, .010, 2)
