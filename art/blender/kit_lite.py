"""Light twin of the kitchen kit: the same nodes, origins, sizes and palette slots as kit.py, a fraction of the triangles.

    python3 kit_lite.py out/kit.glb out/kit-lite.glb [out/kit-rest-lite.glb]       see build_kit_lite.sh

What cooks touch (counter, stoves, sink, crates, belt ...) is drawn again here with as few faces as the phone can show; decoration (walls, plants, sacks) is the
fine model thinned out by lite.mjs. Colour slots and the baked shading of every point are read from the fine model, so both look alike.
Nothing in kit.py or props.py changes: those stay the source of the fine kit.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                            # brings mathutils
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import dining as D
from chef_common import Part, write_glb
from dining import P_, cap, disc, lathe, move, rect, rope, skin, solid, turn
from foods import seen
from sdf import V, unit

D.LIGHT[0] = True
TOP = .52
LOW = dict(stove_grill=.375, stove_fry=.380)
SAME = .80            # take over the normal of the fine model where it differs less than this (cosine)
ON = .5188            # lowest point of what stands on a counter: everything above .5185 is cut off as "the thing on top" where a shop brings its own counters


# ------------------------------------------------------------------ shapes
def face(slot, p, n):
    """a flat piece with 3+ corners; n = one normal or one per corner"""
    p = np.asarray(p, float); n = np.asarray(n, float)
    n = np.repeat(n[None], len(p), 0) if n.ndim == 1 else n
    f = np.array([(0, i, i + 1) for i in range(1, len(p) - 1)])
    if np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]).sum(0) @ n.sum(0) < 0:
        f = f[:, ::-1]
    return P_(slot, p, f, n)


def bar(slot, c, size, b=0.0, yaw=0.0, top=True, sides='fblr', soft=.0):
    """a block with sharp upright edges and a rolled upper edge b. soft tilts the light on its sides upwards, which rounds thin bars for free"""
    (x, y, z), (w, d, h) = c, size
    z0, z1 = z - h / 2, z + h / 2; X, Y = w / 2, d / 2; out = []
    for s, a, e, n in (('f', (-X, -Y), (X, -Y), (0, -1)), ('r', (X, -Y), (X, Y), (1, 0)), ('b', (X, Y), (-X, Y), (0, 1)), ('l', (-X, Y), (-X, -Y), (-1, 0))):
        if s not in sides:
            continue
        side = unit(V(*n, soft)[None])[0]
        out.append(face(slot, [(*a, z0), (*e, z0), (*e, z1 - b), (*a, z1 - b)], side))
        if b:
            i = lambda q: (q[0] - math.copysign(b, q[0]), q[1] - math.copysign(b, q[1]))
            out.append(face(slot, [(*a, z1 - b), (*e, z1 - b), (*i(e), z1), (*i(a), z1)], [side, side, (0, 0, 1), (0, 0, 1)]))
    if top:
        out.append(face(slot, [(-X + b, -Y + b, z1), (X - b, -Y + b, z1), (X - b, Y - b, z1), (-X + b, Y - b, z1)], (0, 0, 1)))
    return move(out, turn(yaw), (x, y, 0))


def loft(slot, rows, at=(0, 0), k=1, lid=False):
    """rounded rectangles on top of each other: (half width, half depth, corner radius, height, normal out, normal up)"""
    G, N = [], []
    for hx, hy, r, z, a, u in rows:
        p, d = rect(hx * 2, hy * 2, r, k, at)(0.)
        G.append(np.c_[p, np.full(len(p), z)]); N.append(np.c_[d * a, np.full(len(p), u)])
    out = [skin(slot, G, N)] + ([cap(slot, G[-1])] if lid else [])
    if lid:
        out[1].name = 'pool'
    return out


def panel(slot, x, z, w, h, y, d, b=.010):
    """a door or drawer on the front: face at y, d thick, with a rolled edge"""
    X, Z = w / 2, h / 2; c = [(-X, -Z), (X, -Z), (X, Z), (-X, Z)]; q = [(math.copysign(X - b, a), math.copysign(Z - b, e)) for a, e in c]
    out = [face(slot, [(x + a, y, z + e) for a, e in q], (0, -1, 0))]
    for i in range(4):
        j = (i + 1) % 4; n = V(c[i][0] + c[j][0], 0, c[i][1] + c[j][1]); n = unit(n[None])[0]
        out.append(face(slot, [(x + c[i][0], y + d, z + c[i][1]), (x + c[j][0], y + d, z + c[j][1]), (x + q[j][0], y, z + q[j][1]), (x + q[i][0], y, z + q[i][1])], [n, n, (0, -1, 0), (0, -1, 0)]))
    return out


FRONT = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)          # up -> towards the camera


def stud(slot, at, r, h, m=7, up=False):
    """a small dome: one ring and a tip, the normals make it round. The big ones get a shoulder, or they look like a cone"""
    a = np.arange(m) / m * math.tau + math.pi / 2
    if not up:
        return move([lathe(slot, [(0, h), (r * .72, h * .74), (r, h * .15), (r * .9, 0)], m)], FRONT, at)
    p = np.vstack([np.stack([np.cos(a) * r, np.sin(a) * r, a * 0], 1), [(0, 0, h)]]); n = np.vstack([np.stack([np.cos(a), np.sin(a), a * 0 + .35], 1), [(0, 0, 1)]])
    q = P_(slot, p, [(i, (i + 1) % m, m) for i in range(m)], n)
    return move([q], np.eye(3) if up else FRONT, at)


def rod(slot, pts, r, m=5, up=(0, 0, 1)):
    """round rod with closed ends; up = any direction that is never along it"""
    p = np.asarray(pts, float)
    r = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r).astype(float))
    return [rope(slot, p, np.repeat(V(*up)[None], len(p), 0), r, m, False)]


def shadow(slot, *shape):
    """an underside nobody sees. Shadow maps draw the faces that look away from the sun, so a model without its underside loses its shadow on the floor"""
    p = [cap(slot, np.c_[q, np.full(len(q), z)], (0, 0, -1)) for q, z in shape]
    for q in p:
        q.name = 'keep'
    return p


def block(w, d, z, at=(0, 0), e=.017):                                     # e: stays inside the cut corners of what is above it
    w, d = w - 2 * e, d - 2 * e
    return np.array([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]) + at, z


def rim(hx, hy, r, z, at=(0, 0)):
    """underside that ends exactly at the lower edge of a loft(): no strip of light between the two shadows"""
    return rect(hx * 2, hy * 2, r, 2, at)(0)[0], z


def pool(slot, p, z):
    """level surface inside something: a point in the middle keeps the centre bright. Its edge takes the shading from a little further in, where the fine model has left the dark rim"""
    p = np.asarray(p, float)[:, :2]; q = cap(slot, np.c_[p, np.full(len(p), z)], centre=(*p.mean(0), z)); q.name = 'pool'
    return [q]


def kept(parts):
    """stays even where nobody sees it: it casts the shadow"""
    for q in parts:
        q.name = 'keep'
    return parts


def round_(r, z, m=8, at=(0, 0)):
    return disc(r, m, at)(0)[0], z


def turned(slot, prof, m=14, at=(0, 0, 0), sharp=()):
    return [lathe(slot, prof, m, at, sharp=sharp)]


def flat_ring(slot, a, b, r, z, at=(0, 0)):
    """painted border between two rounded rectangles"""
    return loft(slot, [(*a, r, z, 0, 1), (*b, r * .8, z, 0, 1)], at)


# ------------------------------------------------------------------ counters and stoves
def cabinet(top='top'):
    out = loft('cab', [(.310, .300, .040, .0, .8, -.5), (.345, .335, .050, .050, 1, 0), (.345, .335, .050, .455, 1, 0)], k=2)
    out += panel('cabDoor', 0, .200, .570, .290, -.350, .020) + stud('knob', (.17, -.348, .285), .026, .034)
    if top:
        out += loft(top, [(.380, .370, .026, .452, 1, 0), (.380, .370, .026, .498, 1, 0), (.360, .350, .020, TOP, 0, 1)], k=2, lid=True) + shadow(top, rim(.380, .370, .026, .452))
    return out


def knob(x, z, y=-.352, r=.030, slot='trim', mark='stoveTop'):
    m = 8; a = np.arange(m) / m * math.tau + math.pi / m; c, s = np.cos(a), np.sin(a)
    side = skin(slot, [np.stack([c * r, s * r, a * 0], 1), np.stack([c * r * .90, s * r * .90, a * 0 + .025], 1)], [np.stack([c, s, a * 0], 1)] * 2)
    lid = cap(slot, np.stack([c * r * .90, s * r * .90, a * 0 + .025], 1))
    dash = face(mark, [(-.0045, r * -.10, .0265), (.0045, r * -.10, .0265), (.0045, r * .74, .0265), (-.0045, r * .74, .0265)], (0, 0, 1))
    return move([side, lid, dash], FRONT, (x, y, z))


def body(z1=.465):
    return loft('stove', [(.320, .305, .040, .022, .8, -.6), (.350, .335, .045, .064, 1, 0), (.350, .335, .045, z1, 1, 0)], (0, .005), 2) + bar('stoveTop', (0, .01, .018), (.56, .52, .036), top=False)


def stove():
    out = body() + loft('stoveTop', [(.3725, .3675, .024, .458, 1, 0), (.3725, .3675, .024, .502, 1, 0), (.352, .347, .018, .522, 0, 1)], k=2, lid=True)
    out += panel('stove', 0, .200, .50, .235, -.347, .018) + panel('stoveTop', 0, .182, .36, .125, -.354, .009, .006)
    out += rod('metal', [(-.20, -.345, .290), (-.20, -.378, .290), (.20, -.378, .290), (.20, -.345, .290)], .011, 4)
    return out + knob(-.24, .405) + knob(.24, .405) + shadow('stoveTop', rim(.3725, .3675, .024, .458))


def prongs(a=.12, b=.174):
    out = []
    for i in range(4):
        w = math.pi / 4 + i * math.pi / 2
        out += move(bar('burner', (0, -(a + b) / 2, TOP + .010), (.019, b - a, .036), .006, sides='flr'), turn(w))
    return out


def stove_pot():
    z = TOP + .034
    out = stove() + prongs() + turned('pot', [(.150, z + .200), (.155, z + .262), (.172, z + .278), (.190, z + .264), (.176, z + .246), (.176, z + .050), (.152, z)], 20) + shadow('pot', round_(.166, z + .222, 12))
    out += turned('potDark', [(.170, z + .234), (.1815, z + .229), (.1815, z + .207), (.170, z + .202)], 20) + pool('water', disc(.156, 16)(0)[0], z + .226)
    for s in (1, -1):
        out += rod('potDark', [(s * .168, -.050, z + .178), (s * .220, -.046, z + .186), (s * .234, 0, z + .189), (s * .220, .046, z + .186), (s * .168, .050, z + .178)], .0165, 5)
    return out


def stove_pan():
    z = TOP + .034; d = unit(V(.80, -.60, 0)[None])[0]; u = V(0, 0, 1)
    out = stove() + prongs(.12, .176) + turned('burner', [(.140, z + .018), (.186, z + .064), (.196, z + .058)], 20) + kept(turned('burner', [(.196, z + .058), (.150, z)], 20)) + [cap('stoveTop', np.c_[disc(.144, 16)(0)[0], np.full(16, z + .0215)])]
    out += rod('metal', [d * .180 + u * (z + .050), d * .236 + u * (z + .064)], [.014, .012])
    return out + rod('woodDark', [d * .230 + u * (z + .062), d * .300 + u * (z + .076), d * .375 + u * (z + .080)], [.0165, .0205, .0190], 6)


def stove_wok():
    z = TOP; d = unit(V(.78, -.62, 0)[None])[0]; p = V(-d[1], d[0], 0); u = V(0, 0, 1)
    out = stove() + turned('burner', [(.150, z + .044), (.172, z + .044), (.186, z)], 12)
    out += turned('metalDark', [(0, z + .036), (.110, z + .042), (.205, z + .080), (.274, z + .146), (.290, z + .147)], 24) + kept(turned('metalDark', [(.290, z + .147), (.215, z + .062), (.150, z + .028)], 24))
    out += rod('metal', [d * .280 + u * (z + .124), d * .322 + u * (z + .150)], [.018, .016]) + rod('woodDark', [d * .312 + u * (z + .147), d * .370 + u * (z + .172), d * .430 + u * (z + .186)], [.0205, .0250, .0225], 6)
    return out + rod('metal', [-d * .284 + p * .052 + u * (z + .122), -d * .322 + p * .044 + u * (z + .148), -d * .336 + p * .014 + u * (z + .154), -d * .336 - p * .014 + u * (z + .154), -d * .322 - p * .044 + u * (z + .148), -d * .284 - p * .052 + u * (z + .122)], .0135, 4)


def stove_grill():
    out = body(.410) + loft('metal', [(.3725, .3675, .028, .400, 1, 0), (.3725, .3675, .028, .490, 1, 0), (.350, .345, .022, .5125, 0, 1)], k=2, lid=True) + shadow('metal', rim(.3725, .3675, .028, .400))
    g = loft('metal', [(.352, .300, .05, .508, 1, 0), (.351, .299, .05, .602, 1, .3), (.337, .285, .040, .608, 0, 1), (.323, .271, .030, .602, -1, .3), (.322, .270, .030, .560, -1, 0)], (0, .020), 2)
    for q in g:                                                             # the guard is lower in front
        q.v[:, 2] -= np.where(q.v[:, 2] > .58, .034 * np.clip((.20 - q.v[:, 1]) / .30, 0, 1), 0)
    out += g + pool('burner', rect(.648, .544, .03, 2, (0, .020))(0)[0], .568) + bar('stoveTop', (0, -.330, .518), (.52, .040, .016), sides='')
    for x in (-.21, 0, .21):
        out += knob(x, .440, -.366, .034, 'tomato', 'trim')
    return out + panel('metal', 0, .265, .46, .110, -.346, .017) + rod('metalDark', [(-.09, -.344, .268), (-.09, -.372, .268), (.09, -.372, .268), (.09, -.344, .268)], .010, 4)


def stove_fry():
    z = .586
    out = body(.420) + loft('metal', [(.365, .358, .06, .402, 1, 0), (.365, .358, .06, .572, 1, 0), (.340, .333, .05, .592, 0, 1), (.297, .262, .05, .592, 0, 1), (.285, .250, .044, .576, -1, .2), (.280, .245, .040, .550, -1, 0)], k=2) + shadow('metal', (rect(.73, .716, .06, 2)(0)[0], .402))
    out += pool('oil', rect(.566, .496, .042, 2)(0)[0], .557)
    out += loft('metalDark', [(.234, .192, .045, z + .004, 1, .2), (.222, .180, .04, z + .020, 0, 1), (.210, .168, .035, z + .004, -1, .2)], (0, .012), 2)
    out += [face('metalDark', [(x - .0075, -.160, z - .020), (x + .0075, -.160, z - .020), (x + .0075, .184, z - .020), (x - .0075, .184, z - .020)], (0, 0, 1)) for x in (-.140, -.047, .047, .140)]
    out += [face('metalDark', [(-.214, y - .0075, z - .0175), (.214, y - .0075, z - .0175), (.214, y + .0075, z - .0175), (-.214, y + .0075, z - .0175)], (0, 0, 1)) for y in (-.085, .010, .105)]
    out += rod('metalDark', [(0, -.178, z + .010), (0, -.222, z + .060), (0, -.262, z + .092)], .012, 4, (1, 0, 0)) + rod('tomato', [(0, -.255, z + .087), (0, -.300, z + .118), (0, -.348, z + .138)], [.019, .023, .021], 6, (1, 0, 0))
    return out + knob(-.17, .290) + knob(.17, .290) + panel('metalDark', 0, .290, .12, .050, -.354, .024, .006)


def drinks():
    out = cabinet() + bar('woodDark', (0, .170, TOP + .0394), (.66, .30, .0812), .012)
    for x, tone in ((-.165, 'glaze'), (.165, 'fruit')):
        z0 = TOP + .076; l = V(x, .175, z0); at = tuple(l)
        out += turned('metal', [(.150, .312), (.150, .0)], 14, at) + turned('stoveTop', [(0, .360), (.070, .357), (.146, .346), (.156, .324), (.150, .310)], 14, at) + shadow('stoveTop', round_(.150, z0 + .312, 10, (x, .175))) + turned('stoveTop', [(0, .394), (.031, .382), (.022, .352)], 8, at)
        for z in (.030, .272):
            out += turned('metalDark', [(.148, z + .021), (.1555, z + .019), (.1555, z + .003)], 14, at)
        out += turned(tone, [(.148, .225), (.1535, .222), (.1535, .103)], 14, at)
        t = l + V(0, -.150, .062)
        out += rod('metalDark', [t + V(0, .012, 0), t + V(0, -.050, 0), t + V(0, -.062, -.034)], [.017, .017, .014], 5, (1, 0, 0)) + rod('tomato', [t + V(0, -.034, .012), t + V(0, -.040, .050)], [.009, .016], 5, (1, 0, 0))
    z = TOP
    out += loft('metalDark', [(.300, .125, .034, ON, 1, 0), (.297, .122, .034, z + .030, .5, 1), (.283, .108, .026, z + .030, -.5, 1), (.280, .105, .024, z + .010, -1, 0)], (0, -.150), lid=True)
    return out + [face('metal', [(-.2675, y - .010, z + .0255), (.2675, y - .010, z + .0255), (.2675, y + .010, z + .0255), (-.2675, y + .010, z + .0255)], (0, 0, 1)) for y in (-.215, -.172, -.129, -.086)]


# ------------------------------------------------------------------ working and serving
def board():
    z = TOP; out = cabinet() + bar('board', (-.015, -.015, z + .0199), (.474, .370, .0422), .010, sides='fb') + shadow('board', block(.50, .37, .530, (-.015, -.015)))
    for s in (1, -1):
        out += bar('wood', (-.015 + s * .235, -.015, z + .0204), (.040, .374, .0432), .009)
    a = math.radians(-9); R = turn(a); at = V(.110, .152, z + .0425)
    O = np.array([(-.105, -.044), (-.060, -.049), (.040, -.049), (.080, -.045), (.082, .036), (.070, .042), (-.098, .042), (-.110, .030)])
    d = unit(O - O.mean(0)); lift = lambda h, i=0.: np.c_[O - d * i, np.full(len(O), h)]
    out += move([skin('knife', [lift(0), lift(.0112, .002)], [np.c_[d, d[:, 0] * 0 + .3], np.c_[d * .4, d[:, 0] * 0 + 1]]), cap('knife', lift(.0112, .002))], R, at)
    p = lambda x: R @ V(x, .012, .009) + at
    return out + rod('metalDark', [p(.078), p(.098)], .0135) + rod('woodDark', [p(.096), p(.140), p(.186)], [.0155, .0185, .0170], 6)


def plate_rack():
    z = TOP
    out = cabinet() + loft('wood', [(.245, .215, .05, ON, 1, 0), (.243, .213, .05, z + .034, .5, 1), (.225, .195, .036, z + .034, -.5, 1), (.223, .193, .036, z + .004, -1, 0)], k=2)
    return out + pool('mat', rect(.446, .386, .036, 2)(0)[0], z + .006)


def plates():
    z = TOP; out = cabinet()
    for i in range(3):
        out += turned('plate', [(.127, z + .027 + i * .03), (.148, z + .010 + i * .03), (.147, z + .003 + i * .03)], 20)
    return out + [cap('plate', np.c_[disc(.128, 20)(0)[0], np.full(20, z + .087)]), skin('plateRim', [np.c_[disc(r, 20)(0)[0], np.full(20, z + .0915)] for r in (.137, .124)], np.tile(V(0, 0, 1), (2, 20, 1)))] + shadow('plate', round_(.147, z + .064, 12))


def sink():
    z, at = TOP, (-.105, -.045)
    out = cabinet(None)
    G = [np.c_[rect(2 * w, 2 * d, r, 2, c)(0)[0], np.full(12, h)] for w, d, r, h, c in ((.3725, .3725, .035, .466, (0, 0)), (.3725, .3725, .035, .502, (0, 0)), (.352, .352, .030, z, (0, 0)), (.238, .238, .055, z, at))]
    e = rect(1, 1, .1, 2)(0)[1]; N = [np.c_[e, e[:, 0] * 0]] * 2 + [np.tile(V(0, 0, 1), (12, 1))] * 2
    out.append(skin('top', G, N)); out += shadow('top', (rect(.745, .745, .035, 2)(0)[0], .466))
    out += loft('metal', [(.255, .255, .070, z - .001, 1, .2), (.249, .249, .068, z + .013, .2, 1), (.229, .229, .054, z + .013, -.3, 1), (.211, .211, .048, .466, -1, 0)], at, 2) + pool('water', rect(.424, .424, .048, 2, at)(0)[0], .4695)
    for x, y, r in ((-.275, .110, .034), (-.232, .128, .026), (-.288, .062, .024), (-.245, .088, .022), (-.190, .134, .018)):
        out += stud('foam', (x, y, .468), r, r * .95, 7, True)
    cx = at[0]
    out += turned('metal', [(0, z + .032), (.027, z + .029), (.040, z + .010), (.040, ON)], 9, (cx, .262, 0))
    out += rod('metal', [(cx, .262, z + .020), (cx, .264, z + .150), (cx, .243, z + .198), (cx, .196, z + .211), (cx, .142, z + .194), (cx, .118, z + .136)], .0198, 6, (1, 0, 0))
    for s, c in ((-1, 'tomato'), (1, 'glaze')):
        out += turned(c, [(0, z + .054), (.029, z + .049), (.029, z + .034), (.020, ON)], 8, (cx + s * .098, .268, 0))
    for y in (.030, .200):
        out += bar('wood', (.2425, y, z + .062), (.212, .021, .021), soft=.4)
        for x in (.152, .333):
            out += bar('woodDark', (x, y, z + .026), (.019, .019, .056), top=False, soft=.3)
    for x in np.linspace(.160, .325, 5):
        out += bar('wood', (x, .115, z + .071), (.016, .200, .015), soft=.4)
    return out + bar('bell', (.225, -.235, z + .0159), (.110, .072, .0342), yaw=.3, top=False, soft=.2) + bar('plantDark', (.225, -.235, z + .037), (.108, .070, .012), .004, yaw=.3)


def serving(bell):
    z = TOP; at = (0, -.030); out = cabinet('metal')
    out += loft('mat', [(.306, .278, .055, ON, 1, 0), (.304, .276, .054, z + .010, 1, .3), (.296, .268, .050, z + .0145, 0, 1)], at, 2, True) + flat_ring('trim', (.2615, .2335), (.2505, .2225), .034, z + .0158, at)
    if not bell:
        return out
    out += bar('metalDark', (-.115, .300, z + .038), (.420, .034, .026), .006)
    for x in (-.300, .070):
        out += bar('metalDark', (x, .300, z + .012), (.030, .040, .0264), top=False)
    for x, h, a, c in ((-.240, .120, .05, 'foam'), (-.130, .096, -.04, 'jar3'), (-.022, .110, .06, 'foam')):
        out += bar(c, (x, .278, z + .036 + h * .5), (.080, .007, h), yaw=a)
        R = turn(a)
        for k in range(2):
            q = z + .058 + h * .5 - k * .026
            out += move([face('ink', [(-.025, -.0048, q - .004), (.025, -.0048, q - .004), (.025, -.0048, q + .004), (-.025, -.0048, q + .004)], (0, -1, 0))], R, (x, .278, 0))
    b = (.225, .245, z)
    return out + turned('stoveTop', [(.074, .026), (.086, .017), (.086, -.0012)], 14, b) + turned('bell', [(0, .104), (.036, .099), (.066, .078), (.080, .034), (.077, .024)], 14, b) + turned('bell', [(0, .132), (.020, .124), (.012, .100)], 7, b)


def bin_():
    out = shadow('binLid', round_(.232, .426, 12)) + turned('bin', [(.225, .400), (.2065, .100), (.192, .036)], 20) + turned('metalDark', [(.188, .042), (.206, .032), (.203, 0)], 14)
    out += turned('foam', [(.224, .430), (.240, .413), (.236, .378), (.216, .371)], 20) + turned('binLid', [(0, .524), (.130, .511), (.222, .479), (.250, .443), (.238, .425)], 20)
    out += rod('binLid', [(-.066, 0, .506), (-.052, 0, .542), (.052, 0, .542), (.066, 0, .506)], .0165, 6, (0, 1, 0))
    return out + bar('metalDark', (0, -.232, .026), (.105, .086, .022), .006) + bar('metalDark', (0, .236, .432), (.110, .036, .046), .006)


def box_():
    out = pool('woodDark', [(-.29, -.26), (.29, -.26), (.29, .26), (-.29, .26)], .558) + shadow('woodDark', block(.60, .54, .554))
    for x in (-1, 1):
        for y in (-1, 1):
            out += bar('woodDark', (x * .272, y * .242, .6084), (.044, .044, .1792), .005)
    for i, z in enumerate((.575, .650)):
        for s in (-1, 1):
            t = (i * 2 - 1) * s * .006
            out += bar('wood', (0, s * .272, z), (.632, .026, .056), .007, t, soft=.35) + bar('wood', (s * .302, 0, z), (.026, .530, .056), .007, soft=.35, sides='lr' if i == 0 else 'fblr')
    return out


def tomato(l):
    a = np.arange(10) / 10 * math.tau; r = np.where(np.arange(10) % 2, .012, .046)
    star = np.stack([np.cos(a) * r, np.sin(a) * r, .0635 - r * .16], 1)
    return turned('tomato', [(0, .059), (.034, .055), (.066, .029), (.075, 0), (.058, -.040)], 9, l) + move([P_('leaf', np.vstack([star, [(0, 0, .068)]]), [(i, (i + 1) % 10, 10) for i in range(10)], np.tile(V(0, 0, 1), (11, 1)))], t=l)


def mushroom(l):
    rot = l[0] * 7
    out = turned('mushStem', [(.024, .060), (.028, 0)], 7, l) + turned('mush', [(0, .115), (.036, .108), (.062, .087), (.070, .065), (.052, .054)], 9, l)
    for i in range(4):
        a = i * 1.7 + rot; n = V(math.cos(a) * .55, math.sin(a) * .55, 1)
        out += [cap('mushStem', move([P_('mushStem', np.c_[disc(.013, 6)(0)[0], np.zeros(6)], [(0, 1, 2)], np.tile(V(0, 0, 1), (6, 1)))], frame(n), V(*l) + V(math.cos(a) * .042, math.sin(a) * .042, .1065))[0].v, n)]
    return out


def frame(z):
    z = unit(np.asarray(z, float)[None])[0]; x = unit(np.cross((0, 1, 0) if abs(z[1]) < .9 else (1, 0, 0), z)[None])[0]
    return np.stack([x, np.cross(z, x), z], 1)


def onion(l):
    return turned('onion', [(.006, .075), (.030, .058), (.0565, .030), (.068, 0), (.056, -.037)], 9, l) + turned('onionTip', [(0, .109), (.012, .098), (.009, .066)], 6, l)


def crate(what=None):
    out = cabinet() + box_()
    for i, (x, y) in enumerate([(-.15, -.12), (0., -.13), (.15, -.11), (-.13, .10), (.12, .11), (0., 0.)]) if what else ():
        out += what((x, y, .625 + (.045 if i == 5 else 0)))
    return out


def divider():
    return bar('wainscot', (0, 0, .30), (.75, .20, .60), .03) + bar('trim', (0, 0, .62), (.77, .26, .06), .022) + shadow('trim', block(.77, .26, .594))


def belt():
    h = .375; out = []
    for s in (-1, 1):
        n = V(s, 0, 0); q = lambda x, z0, z1: [(s * x, -h, z0), (s * x, h, z0), (s * x, h, z1), (s * x, -h, z1)]
        out += [face('metalDark', q(.300, 0, .430), n), face('metal', q(.320, .120, .300), n), face('metal', [(s * .300, -h, .305), (s * .300, h, .305), (s * .320, h, .300), (s * .320, -h, .300)], (0, 0, 1))]
        out += [face('metal', [(s * .300, y, .120), (s * .320, y, .120), (s * .320, y, .300), (s * .300, y, .305)], (0, np.sign(y), 0)) for y in (-h, h)]
        r = np.array([(s * .300, .430), (s * .309, .470), (s * .294, .498), (s * .262, .498), (s * .247, .470)]); m = unit(np.array([(s, -.2), (s, .25), (s * .5, 1), (-s * .5, 1), (-s, .2)]))
        out.append(skin('bell', [np.c_[r[:, 0], np.full(5, y), r[:, 1]] for y in (-h, h)], [np.c_[m[:, 0], m[:, 0] * 0, m[:, 1]]] * 2, loop=False))
        e = np.vstack([r, [(s * .246, .430)]]); out += [face('bell', np.c_[e[:, 0], np.full(6, y), e[:, 1]], (0, np.sign(y), 0)) for y in (-h, h)]
        R = np.array([[0, 0, s], [s, 0, 0], [0, 1, 0]], float)
        for y in (-.250, 0, .250):
            out += move(stud('metalDark', (0, 0, 0), .026, .015, 6, True), R, (s * .3195, y, .208))
    for y in (-h, h):
        out += [face('metalDark', [(-.300, y, 0), (.300, y, 0), (.300, y, .430), (-.300, y, .430)], (0, np.sign(y), 0)), face('belt', [(-.246, y, .425), (.246, y, .425), (.246, y, .480), (-.246, y, .480)], (0, np.sign(y), 0))]
    out += shadow('belt', block(.60, .75, .428))
    out.append(face('belt', [(-.250, -h, .480), (.250, -h, .480), (.250, h, .480), (-.250, h, .480)], (0, 0, 1)))
    for y in (-.3125, -.1875, .1875, .3125):
        out += bar('burner', (0, y, .4825), (.440, .022, .007), soft=.6)
    for s in (-1, 1):
        out += bar('jar3', (s * .055, -.010, .484), (.175, .046, .009), yaw=s * .75, soft=.6)
    return out


PIECES = dict(counter=cabinet, board=board, stove_pot=stove_pot, stove_pan=stove_pan, stove_wok=stove_wok, stove_grill=stove_grill, stove_fry=stove_fry, sink=sink, plates=plates, plate_rack=plate_rack, drinks=drinks, bin=bin_, belt=belt, divider=divider,
              crate=crate, crate_tomato=lambda: crate(tomato), crate_mush=lambda: crate(mushroom), crate_onion=lambda: crate(onion), **{'pass': lambda: serving(False), 'pass_bell': lambda: serving(True)})
# the rest is thinned out by lite.mjs: triangles for each
REST = dict(floor=40, plinth=12, step=60, wall=70, wall_window=620, wall_shelf=760, awning=260, corner=170, table=760, sacks=900, jars=900, plant_kumquat=640, plant_broadleaf=760, plant_scallion=620, plant_sword=460)


# ------------------------------------------------------------------ files
def read(path):
    """nodes of a plain GLB -> {name: (v, f, n, colour, extras)}, z up"""
    b = open(path, 'rb').read(); k = int.from_bytes(b[12:16], 'little'); g = json.loads(b[20:20 + k]); raw = b[28 + k:]
    kind = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}

    def get(i):
        a = g['accessors'][i]; w = g['bufferViews'][a['bufferView']]; m = dict(SCALAR=1, VEC3=3, VEC4=4)[a['type']]; t = kind[a['componentType']]
        q = np.frombuffer(raw, t, a['count'] * m, w.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, m)
        return q.astype(float) / (np.iinfo(t).max if a.get('normalized') else 1)
    out = {}
    for q in g['nodes']:
        p = g['meshes'][q['mesh']]['primitives'][0]; at = p['attributes']; z = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)
        out[q['name']] = (z(get(at['POSITION'])), get(p['indices']).astype(int).reshape(-1, 3), z(get(at['NORMAL'])), get(at['COLOR_0']), q['extras'])
    return out


BELOW = dict(cab=.415, stove=.425)      # the upper edge of a cabinet hides under its top, in the dark: take the shading from just below, where the eye meets it


def shading(p, slot, fine, inward=0., below=9.):
    """occlusion and normal of the fine model at the points of a light part: the nearest spot of the same colour that faces the same way"""
    at = p.v + (p.v.mean(0) - p.v) * inward; at[:, 2] = np.minimum(at[:, 2], below)
    v, f, n, c, _ = fine; g = np.round(c[:, 1] * 63).astype(int); mine = f[g[f[:, 0]] == slot]
    assert len(mine), f'slot {slot} is not in the fine model'
    tree = BVHTree.FromPolygons(v.tolist(), mine.tolist()); out, N = np.zeros(len(p.v)), p.n.copy()
    for i, (q, m) in enumerate(zip(at, p.n)):
        near = [h for h in tree.find_nearest_range(Vector(q), .045)] or [tree.find_nearest(Vector(q))]
        co, no, k, d = min(near, key=lambda h: h[3] + .05 * (1 - float(np.dot(h[1], m))))
        t = mine[k]; a, b, e = v[t]; w = np.linalg.lstsq(np.vstack([np.stack([a, b, e], 1), np.ones(3)]), np.r_[co, 1], rcond=None)[0]
        w = np.clip(w, 0, 1) / max(np.clip(w, 0, 1).sum(), 1e-6); out[i] = w @ c[t, 0]; k = unit((w @ n[t])[None])[0]
        if k @ m > SAME and not inward:                                                    # the fine boxes are shaded softly right across their faces
            N[i] = k
    return out, N


def main():
    src, dst = sys.argv[1:3]; info = json.load(open(src.replace('.glb', '.json'))); slots = info['slots']; fine = read(src)
    if dst.endswith('rest.glb'):                                            # first step: decoration without the faces nobody sees, for lite.mjs
        rest = []
        for name in REST:
            v, f, n, c, ex = fine[name]; t = v[f]; m = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); under = (name == 'table') & (m[:, 2] < -.9 * np.linalg.norm(m, axis=1)) & (t[:, :, 2].min(1) > .3)     # casts the shadow of the table
            f = f[seen(v, f, low=20, rays=90, at=D.SPOTS) | under]; ids, g = np.unique(f, return_inverse=True)
            p = Part(name, 'body', '', '', '', v[ids], g.reshape(-1, 3), n[ids]); p.color, p.extras = np.c_[c[ids, 0], c[ids, 1], ids * 0.], ex; rest.append(p)
        write_glb(dst, rest); json.dump(REST, open(dst.replace('.glb', '.json'), 'w')); return print('REST', len(rest))
    thin = read(sys.argv[3]); out, pieces = [], {}
    for name in fine:
        ex = fine[name][4]
        if name in PIECES:
            V_, F, N, C, b, keep = [], [], [], [], 0, []
            for p in PIECES[name]():
                s = slots.index(p.slot); ao, nn = shading(p, s, fine[name], .22 if p.name == 'pool' else 0, min(BELOW.get(p.slot, 9), LOW.get(name, 9)) if p.slot in BELOW else 9); keep += [p.name == 'keep'] * len(p.f); V_.append(p.v); N.append(nn); F.append(np.asarray(p.f) + b); b += len(p.v); C.append(np.stack([ao, np.full(len(p.v), s / 63), np.zeros(len(p.v))], 1))
            v, f, n, c = map(np.vstack, (V_, F, N, C)); keep = np.array(keep); f = f[seen(v, f, low=20, rays=60, at=D.SPOTS, block=~keep) | keep]
        else:
            v, f, n, c = thin[name][:4]; low = v[:, 2].min()
            if abs(fine[name][0][:, 2].min()) < 1e-3:                       # its foot went with the hidden faces: stand it on the floor again
                v[v[:, 2] < low + .001, 2] = 0
        ids, g = np.unique(f, return_inverse=True)
        p = Part(name, 'body', '', '', '', v[ids], g.reshape(-1, 3), n[ids]); p.color, p.extras = c[ids, :3], ex; out.append(p)
        a, b = fine[name][0], p.v; off = max(np.abs(a.min(0) - b.min(0)).max(), np.abs(a.max(0) - b.max(0)).max())
        pieces[name] = {**info['pieces'][name], 'fine': len(fine[name][1]), 'tris': len(p.f), 'by': 'hand' if name in PIECES else 'lite.mjs', 'off_mm': round(off * 1000, 1)}
        print(f'{name:16s} {len(fine[name][1]):5d} -> {len(p.f):4d}   box differs {off * 1000:4.1f} mm   {pieces[name]["by"]}')
    write_glb(dst, out); json.dump({**info, 'pieces': pieces}, open(dst.replace('.glb', '.json'), 'w'), indent=1, ensure_ascii=False)
    print('KIT LITE', sum(p['fine'] for p in pieces.values()), '->', sum(p['tris'] for p in pieces.values()))


if __name__ == '__main__':
    main()
