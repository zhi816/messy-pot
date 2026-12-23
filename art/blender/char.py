import sys, os, math, json
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import bpy, bmesh
from mathutils import Vector, Quaternion, Euler, Matrix

reset()
OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'chef.glb')

# ---------- proportions (Blender units, Z up, character faces -Y) ----------
HC = Vector((0, 0, 0.60))          # head centre
HR = (0.275, 0.25, 0.245)          # head radii (wide, slightly squat)
SHOULDER = (0.135, 0.0, 0.335)
HIP = (0.068, 0.0, 0.125)
PIVOTS = {'head': (0, 0, 0.36), 'eyes': (0, -0.24, 0.545), 'armL': (SHOULDER[0], 0, SHOULDER[2]), 'armR': (-SHOULDER[0], 0, SHOULDER[2]),
          'legL': (HIP[0], 0, HIP[2]), 'legR': (-HIP[0], 0, HIP[2]), 'body': (0, 0, 0)}
parts = []

def P(o, group, cat, var, slot):
    tag(o, group=group, cat=cat, var=var, slot=slot)
    parts.append(o)
    return o

# ---------- head ----------
head = sphere('head', HC, HR, 48, 32)
# soften chin / cheeks: push lower-front cheeks out a touch, flatten crown slightly
for v in head.data.vertices:
    p = v.co - HC
    if p.z < -0.05:
        k = (-p.z - 0.05) / 0.2
        p.x *= 1 + 0.06 * k
        p.y *= 1 + 0.03 * k
    v.co = HC + p
ears = [sphere('ear', (s * 0.262, 0.0, 0.575), (0.04, 0.05, 0.06), 16, 10) for s in (1, -1)]
head = join([head] + ears, 'head_base')
P(head, 'head', 'base', 'base', 'skin')
HT = bvh(head)

def face_pt(x, z):
    """surface point on face for given x,z (rays from front)"""
    loc, nor = hit(HT, (x, -1.0, z), (0, 1, 0))
    return loc, nor

def on_face(name, x, z, r, flat=0.3, push=0.0, spin=0.0, seg=18, ring=10):
    o, loc, nor = place_on(HT, name, (x, -1.0, z), (0, 1, 0), r, flat=flat, push=push, spin=spin, seg=seg, ring=ring)
    return o

# ---------- face: painted decals (vinyl-toy style) ----------
# Each face mark is a thin painted shape: a 2D outline in the face plane (x, z), filled with
# rings, projected straight back (+Y) onto the head and lifted by `push`. Paint layers stack
# about 2 mm apart so they read as printed paint on vinyl, not as stuck-on buttons.

def ellipse(cx, cz, rx, rz, n=40, rot=0.0, inner_squash=0.0, flat_top=0.0):
    out = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(n):
        t = i / n * math.tau
        x, z = math.cos(t) * rx, math.sin(t) * rz
        if inner_squash and x < 0:          # local eye space: inner corner is -x
            x *= 1 - inner_squash * (0.5 + 0.5 * z / rz)
        if flat_top and z > 0:
            z *= 1 - flat_top
        out.append((cx + x * cr - z * sr, cz + x * sr + z * cr))
    return out

def clip_convex(subject, clip):
    """Sutherland-Hodgman: subject clipped by a convex CCW polygon."""
    def inside(p, a, b):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0
    def inter(p, q, a, b):
        x1, y1, x2, y2, x3, y3, x4, y4 = p[0], p[1], q[0], q[1], a[0], a[1], b[0], b[1]
        d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(d) < 1e-12:
            return q
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / d
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
    out = list(subject)
    for i in range(len(clip)):
        a, b = clip[i], clip[(i + 1) % len(clip)]
        inp, out = out, []
        if not inp:
            return []
        s = inp[-1]
        for e in inp:
            if inside(e, a, b):
                if not inside(s, a, b):
                    out.append(inter(s, e, a, b))
                out.append(e)
            elif inside(s, a, b):
                out.append(inter(s, e, a, b))
            s = e
    return out

def resample(poly, n):
    P = [Vector(p) for p in poly]
    L = [0.0]
    for i in range(len(P)):
        L.append(L[-1] + (P[(i + 1) % len(P)] - P[i]).length)
    out, j = [], 0
    for k in range(n):
        d = L[-1] * k / n
        while L[j + 1] < d:
            j += 1
        t = (d - L[j]) / max(1e-9, L[j + 1] - L[j])
        q = P[j].lerp(P[(j + 1) % len(P)], t)
        out.append((q.x, q.y))
    return out

def decal(name, poly, push, rings=3, n=None, tree=None):
    tree = tree or HT
    if n:
        poly = resample(poly, n)
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)
    bm = bmesh.new()
    def proj(x, z):
        loc, nor = hit(tree, (x, -1.0, z), (0, 1, 0))
        return loc + nor * push
    c = bm.verts.new(proj(cx, cz))
    R = [[bm.verts.new(proj(cx + (x - cx) * k / rings, cz + (z - cz) * k / rings)) for x, z in poly] for k in range(1, rings + 1)]
    N = len(poly)
    for i in range(N):
        bm.faces.new((c, R[0][i], R[0][(i + 1) % N]))
    for k in range(rings - 1):
        for i in range(N):
            bm.faces.new((R[k][i], R[k + 1][i], R[k + 1][(i + 1) % N], R[k][(i + 1) % N]))
    bm.normal_update()
    if sum(f.normal.y for f in bm.faces) > 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    o = mesh_from_bm(name, bm)
    smooth(o)
    return o

def strip(name, pair, push):
    """quad strip between two matching edges (for curved strokes and lid bands, which a fan can't fill)"""
    L, R = pair
    bm = bmesh.new()
    def proj(x, z):
        loc, nor = hit(HT, (x, -1.0, z), (0, 1, 0))
        return loc + nor * push
    a = [bm.verts.new(proj(*p)) for p in L]
    b = [bm.verts.new(proj(*p)) for p in R]
    for i in range(len(L) - 1):
        bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bm.normal_update()
    if sum(f.normal.y for f in bm.faces) > 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    o = mesh_from_bm(name, bm); smooth(o)
    return o

def mirror_pair(pair, s):
    return tuple([(s * (EYE_X + x), EYE_Z + z) for x, z in side] for side in pair)

def stroke_poly(pts, w0, w1=None, taper=True):
    """closed outline of a line through pts; width w0->w1, ends rounded by tapering"""
    w1 = w0 if w1 is None else w1
    P = [Vector(p) for p in pts]
    L, R = [], []
    for i, p in enumerate(P):
        t = i / (len(P) - 1)
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        nrm = Vector((-d.y, d.x))
        w = (w0 + (w1 - w0) * t) * (math.sin(math.pi * (0.08 + 0.84 * t)) ** 0.5 if taper else 1)
        L.append(tuple(p + nrm * w)); R.append(tuple(p - nrm * w))
    return (L, R)

def band_poly(arc, w0, w1):
    """one-sided band along arc: inner edge is the arc, outer edge offset to the left of travel"""
    A = [Vector(p) for p in arc]
    outer = []
    for i, p in enumerate(A):
        t = i / (len(A) - 1)
        d = (A[min(i + 1, len(A) - 1)] - A[max(i - 1, 0)]).normalized()
        w = w0 + (w1 - w0) * t
        outer.append(tuple(p + Vector((-d.y, d.x)) * w * math.sin(math.pi * min(1, 0.06 + t * 1.1)) ** 0.35))
    return ([tuple(p) for p in A], outer)

def arc(cx, cz, rx, rz, a0, a1, n=18):
    return [(cx + math.cos(a0 + (a1 - a0) * i / (n - 1)) * rx, cz + math.sin(a0 + (a1 - a0) * i / (n - 1)) * rz) for i in range(n)]

# eye layout (local space of the wearer's LEFT eye: origin at eye centre, -x = inner corner)
EYE_X, EYE_Z = 0.112, 0.533
ERX, ERZ = 0.053, 0.052
ETILT = 0.09
P0, DL = 0.0022, 0.0016

def to_face(poly, s):
    pts = [(s * (EYE_X + x), EYE_Z + z) for x, z in poly]
    return pts[::-1] if s < 0 else pts    # mirroring flips winding

def sclera_local(flat_top=0.0):
    return ellipse(0, 0, ERX, ERZ, 48, rot=ETILT, inner_squash=0.12, flat_top=flat_top)

def lid_arc_local(sc, start=0.10, end=1.0):
    """points along the top of the sclera from inner corner (-x) to outer corner (+x)"""
    n = len(sc)
    # sclera starts at angle 0 (outer, +x) and runs CCW: top is the first half; walk it backwards
    top = sc[:n // 2 + 1][::-1]
    a, b = int(len(top) * start), int(len(top) * end)
    return top[a:b]

def eye_set(var, look=(0.0, 0.0), iris=0.94, lidcut=None, hl=(True, True), lid_w=(0.0055, 0.0115), lash=True):
    """painted open eye, both sides. look: iris offset in eye radii in WORLD x (+ = wearer's left) and z."""
    layers = {'sclera': [], 'iris': [], 'pupil': [], 'white': [], 'lid': []}
    for s in (1, -1):
        sc = sclera_local()
        if lidcut is not None:      # sleepy / bored: straight lid across the eye, tilted down to the outside
            zc = ERZ * lidcut
            k = -0.018 / (2.06 * ERX); zl = lambda x: zc + 0.006 + k * (x + 1.02 * ERX)
            sc = clip_convex(sc, [(-1, -1), (1, -1), (1, zl(1)), (-1, zl(-1))])
        lx = look[0] * s
        ix, iz = lx * ERX, look[1] * ERZ + ERZ * 0.06
        ir = ERZ * iris
        irs = clip_convex(ellipse(ix, iz, ir * 0.93, ir, 40), sc)
        pu = clip_convex(ellipse(ix + lx * 0.004, iz + ir * 0.12, ir * 0.66, ir * 0.72, 36), irs)
        layers['sclera'].append(decal('sc', to_face(sc, s), P0, rings=3, n=48))
        layers['iris'].append(decal('ir', to_face(irs, s), P0 + DL, rings=2, n=40))
        if len(pu) > 2:
            layers['pupil'].append(decal('pu', to_face(pu, s), P0 + 2 * DL, rings=2, n=36))
        hls = []
        if hl[0]:   # main highlight: up and toward the light (same world side for both eyes)
            hls.append(ellipse(ix + s * ir * 0.30, iz + ir * 0.40, ir * 0.24, ir * 0.26, 24))
        if hl[1]:
            hls.append(ellipse(ix - s * ir * 0.28, iz - ir * 0.38, ir * 0.10, ir * 0.10, 16))
        for h in hls:
            h = clip_convex(h, sc)
            if len(h) > 2:
                layers['white'].append(decal('hl', to_face(h, s), P0 + 3 * DL, rings=1))
        # upper lid line
        if lidcut is None:
            top = [(x * 0.97, z * 0.93 - 0.001) for x, z in lid_arc_local(sclera_local())]
            if lash:   # little outward flick at the outer corner
                e = Vector(top[-1]); d = (Vector(top[-1]) - Vector(top[-3])).normalized()
                top = top + [tuple(e + d * 0.006 + Vector((0.004, 0.0))), tuple(e + d * 0.010 + Vector((0.009, -0.001)))]
            lid = band_poly(top, lid_w[0], lid_w[1])
        else:
            zc = ERZ * lidcut
            line = [(-ERX * 1.02 + 2.06 * ERX * i / 15, zc + 0.006 - 0.018 * i / 15) for i in range(16)]
            line = [(x, z) for x, z in line]
            lid = band_poly(line, lid_w[1] * 0.9, lid_w[1] * 1.15)
        layers['lid'].append(strip('lid', mirror_pair(lid, s), P0 + 4 * DL))
    out = []
    for slot, objs in layers.items():
        if objs:
            out.append((join(objs, f'eyes_{var}_{slot}'), slot))
    return out

def closed_eye(var, shape='happy'):
    objs = []
    for s in (1, -1):
        if shape == 'happy':     # ^ ^  (cheeks pushed up)
            pts = arc(0, -0.010, ERX * 0.82, ERZ * 0.62, math.pi * 0.95, math.pi * 0.05)
        else:                    # sleeping / content: soft downward curve with a tiny lash
            pts = arc(0, 0.012, ERX * 0.85, ERZ * 0.55, math.pi * 1.05, math.pi * 1.95)
        objs.append(strip('ce', mirror_pair(stroke_poly(pts, 0.0065), s), P0 + 4 * DL))
    return [(join(objs, f'eyes_{var}_lid'), 'lid')]

def wink_eye(var):
    """wearer's right eye winks, left eye open and glancing"""
    layers = {}
    keep = eye_set(var + 'L', look=(0.22, 0.0))
    for o, slot in keep:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x < 0], context='VERTS')
        bm.to_mesh(o.data); bm.free()
        o.name = f'eyes_{var}_{slot}'
        layers[slot] = o
    pts = arc(0, 0.004, ERX * 0.80, ERZ * 0.5, math.pi * 0.95, math.pi * 0.05)
    w = strip('wk', mirror_pair(stroke_poly(pts, 0.0065), -1), P0 + 4 * DL)
    layers['lid'] = join([layers['lid'], w], f'eyes_{var}_lid')
    return [(o, slot) for slot, o in layers.items()]

EYES = {
    'round':   lambda: eye_set('round', look=(0.0, 0.0)),                          # big clear eyes, two highlights
    'glance':  lambda: eye_set('glance', look=(0.30, 0.0), iris=0.90),             # looking to the side
    'sparkle': lambda: eye_set('sparkle', look=(0.0, 0.0), iris=0.97, lid_w=(0.0045, 0.0095)),
    'sleepy':  lambda: eye_set('sleepy', look=(0.06, -0.10), iris=0.88, lidcut=0.30, hl=(True, False)),
    'happy':   lambda: closed_eye('happy', 'happy'),
    'wink':    lambda: wink_eye('wink'),
}
for var, fn in EYES.items():
    for o, slot in fn():
        P(o, 'eyes', 'eyes', var, slot)

# tiny nose: a soft bump plus a warm airbrushed tip (always on, part of the head)
nose = on_face('nose', 0, 0.478, (0.012, 0.009), flat=0.55, push=-0.004, seg=16, ring=8)
P(nose, 'head', 'base', 'base', 'skin')

# mouths: small and low, painted
MZ = 0.452
P(strip('mouth_smile', stroke_poly(arc(0, MZ + 0.016, 0.019, 0.014, math.pi * 1.22, math.pi * 1.78), 0.0032), P0 + DL), 'head', 'mouth', 'smile', 'ink')
P(strip('mouth_smirk', stroke_poly(arc(0.006, MZ + 0.013, 0.016, 0.010, math.pi * 1.30, math.pi * 1.95), 0.0030), P0 + DL), 'head', 'mouth', 'smirk', 'ink')
mo = [(x, z) for x, z in ellipse(0, MZ - 0.002, 0.017, 0.014, 32)]
mo = clip_convex(mo, [(-1, -1), (1, -1), (1, MZ + 0.003), (-1, MZ + 0.003)])
P(decal('mouth_open', mo, P0, rings=2), 'head', 'mouth', 'open', 'mouth')
tg = clip_convex(ellipse(0, MZ - 0.010, 0.010, 0.006, 24), mo)
P(decal('mouth_open_tongue', tg, P0 + DL, rings=1), 'head', 'mouth', 'open', 'tongue')
P(decal('mouth_pout', ellipse(0, MZ, 0.0065, 0.0075, 24), P0, rings=1), 'head', 'mouth', 'pout', 'mouth')
cat = stroke_poly(arc(0.0085, MZ + 0.006, 0.0085, 0.008, math.pi * 1.0, math.pi * 2.0, 10)[::-1] + arc(-0.0085, MZ + 0.006, 0.0085, 0.008, math.pi * 2.0, math.pi * 1.0, 10)[::-1][1:], 0.0026, taper=True)
P(strip('mouth_cat', cat, P0 + DL), 'head', 'mouth', 'cat', 'ink')

# blush: soft two-tone airbrush (outer pale ring, inner warmer core)
BLX, BLZ = 0.170, 0.468
# five close steps toward the core read as a soft airbrushed cheek (no texture needed)
for i, (k, slot) in enumerate(((1.0, 'blush'), (0.80, 'blush2'), (0.62, 'blush3'), (0.45, 'blush4'), (0.29, 'blushCore'))):
    objs = [decal('bl', ellipse(s * BLX, BLZ - 0.002 * (1 - k), 0.046 * k, 0.028 * k, 36), 0.0008 + 0.0003 * i, rings=2) for s in (1, -1)]
    P(join(objs, 'blush' if i == 0 else 'blush_' + slot), 'head', 'blush', 'on', slot)
# brows: short soft dashes
br = [strip('br', stroke_poly(arc(s * 0.112, 0.598, 0.026, 0.012, math.pi * (0.30 if s > 0 else 0.70), math.pi * (0.62 if s > 0 else 0.38)), 0.0045), P0) for s in (1, -1)]
P(join(br, 'brows'), 'head', 'brows', 'on', 'hairdark')
# freckles (accessory)
fr = [decal('fr', ellipse(x, z, 0.0042, 0.0042, 12), P0, rings=1) for x, z in ((0.048, 0.495), (0.062, 0.483), (0.036, 0.481), (-0.048, 0.495), (-0.062, 0.483), (-0.036, 0.481))]
P(join(fr, 'acc_freckles'), 'head', 'acc', 'freckles', 'freckle')

# ---------- hair (metaballs) ----------
def hair_shell(extra, carve=True, back_len=0.0, res=0.011):
    el = [dict(type='ELLIPSOID', co=HC + Vector((0, 0.012, 0.035)), r=0.30, size=(0.98, 0.98, 0.97), stiff=2.0)]
    # back clumps give sculpted strands
    for i in range(7):
        a = math.pi * (0.15 + 0.7 * i / 6)
        x = math.cos(a) * 0.24
        y = math.sin(a) * 0.21 + 0.03
        el.append(dict(type='CAPSULE', co=HC + Vector((x, y, -0.07 - back_len * 0.5)), r=0.075, size=(0.05 + back_len * 0.5, 0, 0),
                       rot=Quaternion((0, 1, 0), math.pi / 2), stiff=1.6))
    if carve:
        el.append(dict(type='ELLIPSOID', co=HC + Vector((0, -0.26, -0.17)), r=0.34, size=(0.74, 0.6, 0.62), neg=True, stiff=2.0))
        el.append(dict(type='ELLIPSOID', co=HC + Vector((0, -0.05, -0.30)), r=0.32, size=(1.0, 1.0, 0.6), neg=True, stiff=2.0))
    el += extra
    return el

def bangs(xs, z=0.70, tilt=0.0, length=0.06, r=0.07, w=1.0):
    el = []
    for i, x in enumerate(xs):
        loc, nor = face_pt(x, z)
        if loc is None:
            continue
        q = Vector((0, -1, 0)).rotation_difference(nor) @ Quaternion((0, 1, 0), tilt)
        el.append(dict(type='ELLIPSOID', co=loc + nor * 0.012, r=r, size=(0.62 * w, 0.42, 0.85), rot=q, stiff=2.2))
    return el

hair_defs = {}
# 1. round bob with heavy bangs and cheek-length sides
el = hair_shell(bangs([-0.15, -0.05, 0.05, 0.15], z=0.695, r=0.075))
for s in (1, -1):
    el.append(dict(type='CAPSULE', co=HC + Vector((s * 0.25, -0.015, -0.08)), r=0.072, size=(0.07, 0, 0), rot=Quaternion((0, 1, 0), math.pi / 2 - s * 0.12), stiff=1.8))
    el.append(dict(type='BALL', co=HC + Vector((s * 0.235, -0.05, -0.16)), r=0.06, stiff=1.6))
hair_defs['bob'] = el
# 2. twin buns low on the sides, side-parted short fringe
el = hair_shell(bangs([-0.13, -0.04, 0.06], z=0.70, tilt=0.35, r=0.072, w=1.15), back_len=-0.03)
for s in (1, -1):
    el.append(dict(type='BALL', co=HC + Vector((s * 0.25, 0.06, 0.12)), r=0.115, stiff=2.0))
hair_defs['buns'] = el
# 3. short crop with a curled cowlick tuft and swept fringe
el = hair_shell(bangs([-0.13, -0.04, 0.05, 0.14], z=0.705, tilt=-0.45, r=0.068), back_len=-0.04)
tuft = []
for i in range(7):
    t = i / 6
    a = t * math.pi * 1.4
    tuft.append(dict(type='BALL', co=HC + Vector((0.05 + math.sin(a) * 0.05, -0.02, 0.27 + t * 0.06 + math.cos(a) * 0.04 - 0.04)), r=0.045 * (1 - t * 0.55), stiff=2.0))
el += tuft
hair_defs['tuft'] = el
# 4. low side ponytail (to the right shoulder)
el = hair_shell(bangs([-0.14, -0.04, 0.06, 0.15], z=0.695, tilt=0.25, r=0.072))
for i in range(6):
    t = i / 5
    el.append(dict(type='BALL', co=HC + Vector((-0.20 - t * 0.06, 0.12 + t * 0.03, -0.06 - t * 0.22)), r=0.085 * (1 - t * 0.45), stiff=1.8))
el.append(dict(type='BALL', co=HC + Vector((-0.19, 0.12, -0.04)), r=0.05, stiff=2.0))
hair_defs['pony'] = el
# 5. short curly crop: the shell covered in soft round curls, curly fringe
el = hair_shell(bangs([-0.16, -0.08, 0.0, 0.08, 0.16], z=0.70, r=0.058, w=0.9), back_len=-0.02)
import random
rng = random.Random(7)
for i in range(46):
    u = (i + 0.5) / 46
    th = math.acos(1 - 1.25 * u)               # cover the top ~ 3/4 of the shell
    ph = i * 2.39996
    d = Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph) * 0.95, math.cos(th)))
    if d.y < -0.55 and d.z < 0.35:           # keep the face clear
        continue
    el.append(dict(type='BALL', co=HC + Vector((0, 0.012, 0.035)) + d * (0.262 + rng.uniform(-0.004, 0.004)), r=0.041 + rng.uniform(-0.004, 0.005), stiff=2.4))
hair_defs['curly'] = el

for var, el in hair_defs.items():
    h = meta('hair_' + var, el, res=0.0105, true_r=True)
    decimate(h, 0.28)
    P(h, 'head', 'hair', var, 'hair')
# hair tie for buns/pony (accent)
P(join([torus('tie', HC + Vector((s * 0.205, 0.055, 0.105)), 0.06, 0.016, rot=Quaternion((0, 1, 0), s * 1.25)) for s in (1, -1)], 'hair_buns_tie'), 'head', 'hair', 'buns', 'accent')
P(torus('hair_pony_tie', HC + Vector((-0.20, 0.12, -0.04)), 0.045, 0.016, rot=Quaternion((1, 0, 0), 0.4) @ Quaternion((0, 1, 0), 0.6)), 'head', 'hair', 'pony', 'accent')

# ---------- hats: one signature hat per character ----------
# Every hat is seated on the real outer surface of the hair (all styles merged), so no hair pokes
# through a band or brim. 'tuft' (cowlick) is the one style a covering hat hides: see HIDES_TUFT.
# seat surface = the shared hair shell every style is built on (buns/pony/tuft extras excluded)
_seat = meta('hat_seat_tmp', hair_shell([]), res=0.014, true_r=True)
HU = bvh(_seat)
bpy.data.objects.remove(_seat)
HSC = HC + Vector((0, 0.012, 0.035))      # centre of the hair shell

def surf(d):
    """outermost hair/head surface point in direction d (unit) from the shell centre"""
    d = Vector(d).normalized()
    loc, nor = hit(HU, HSC + d * 1.2, -d)
    return loc, nor

def seat_radius(z0, z1):
    """largest horizontal reach of any hair style (tuft excluded) between heights z0..z1"""
    r = 0.0
    for o in parts:
        if o['cat'] == 'hair' and o['var'] != 'tuft' or o['cat'] == 'base' and o['group'] == 'head':
            for v in o.data.vertices:
                if z0 <= v.co.z <= z1:
                    r = max(r, math.hypot(v.co.x, v.co.y - 0.012))
    return r

def cap_dir(theta, phi, axis):
    """direction at polar angle theta / azimuth phi around a (tilted) cap axis"""
    axis = Vector(axis).normalized()
    q = Vector((0, 0, 1)).rotation_difference(axis)
    return q @ Vector((math.sin(theta) * math.cos(phi), math.sin(theta) * math.sin(phi), math.cos(theta)))

def draped(name, axis, theta_max, thick, lift=0.014, wobble=0.0, wob_n=7, rings=6, seg=26, res=0.010, puff=0.0, edge_roll=1.0):
    """a soft cap that lies on the hair: flattened metaballs placed along the surface and aligned to it"""
    el = []
    for k in range(rings + 1):
        th = theta_max * k / rings
        n = 1 if k == 0 else seg
        for i in range(n):
            ph = i / n * math.tau + (0.5 / n * math.tau if k % 2 else 0)
            w = 1 + wobble * math.sin(ph * wob_n + 0.7) if k == rings else 1
            d = cap_dir(min(th * w, theta_max * 1.25), ph, axis)
            loc, nor = surf(d)
            if loc is None:
                continue
            t = k / rings
            h = max(0.030, thick * (1 - 0.4 * t ** 2) * (edge_roll if k == rings else 1)) + puff * (1 - t) ** 1.5
            q = Vector((0, 0, 1)).rotation_difference(nor)
            el.append(dict(type='ELLIPSOID', co=loc + nor * (lift + h * 0.5), r=0.075, size=(1.0, 1.0, h / 0.075), rot=q, stiff=2.0))
    o = meta(name, el, res=res, true_r=False)
    return o

HAT_TILT = Quaternion((1, 0, 0), -0.08) @ Quaternion((0, 1, 0), 0.10)
def tilt_obj(o, about=Vector((0, 0, 0.84)), q=HAT_TILT):
    me = o.data
    for v in me.vertices:
        v.co = q @ (v.co - about) + about
    me.update()
    return o

def lift_clear(o, gap=0.008):
    """push any vertex that dips under the hair surface back out (along the shell ray)"""
    for v in o.data.vertices:
        d = (v.co - HSC)
        if d.length < 1e-6:
            continue
        loc, nor = surf(d)
        if loc is not None and (v.co - HSC).length < (loc - HSC).length + gap:
            v.co = loc + d.normalized() * gap
    o.data.update()
    return o

HATS = {}
def hat(var, o, slot):
    o.name = f'hat_{var}' if f'hat_{var}' not in bpy.data.objects else f'hat_{var}_{slot}'
    HATS.setdefault(var, []).append(o)
    return P(o, 'head', 'hat', var, slot)

# 1. classic puffy toque (the one traditional chef hat). The band is a truncated cone fitted to the
#    hair shell, so it hugs the hair all round instead of floating or sinking in.
def shell_r(z, pad):
    dz = (z - HSC.z) / (0.30 * 0.97)
    return 0.30 * 0.98 * math.sqrt(max(0.0, 1 - dz * dz)) + pad
BZ0, BZ1 = 0.775, 0.875
band = cylinder('band', (0, 0.012, (BZ0 + BZ1) / 2), shell_r(BZ0, 0.016), BZ1 - BZ0, seg=48, bevel=0.022, bseg=4, r2=shell_r(BZ0, 0.016) * 0.97)
BR = shell_r(BZ0, 0.016) * 0.97
puff = [dict(type='ELLIPSOID', co=(0, 0.012, BZ1 + 0.015), r=BR * 1.03, size=(1, 1, 0.30), stiff=2)]
puff.append(dict(type='BALL', co=(0, 0.012, BZ1 + 0.20), r=0.11, stiff=3.0))
for i in range(6):
    a = i / 6 * math.tau + 0.3
    puff.append(dict(type='BALL', co=(math.cos(a) * 0.175, 0.012 + math.sin(a) * 0.175, BZ1 + 0.125), r=0.105, stiff=3.0))
puff = meta('puff', puff, res=0.012, true_r=True); decimate(puff, 0.35)
for v in puff.data.vertices:      # tuck the puff's underside inside the band so the seam is a clean overhang
    if v.co.z < BZ1 - 0.03:
        v.co.z = BZ1 - 0.03
hat('toque', tilt_obj(join([band, puff], 'hat_toque'), about=Vector((0, 0, BZ0)), q=Quaternion((0, 1, 0), 0.06)), 'hat')

# 2. tomato (red by default, follows hat colour)
tom = sphere('tom', (0, 0.012, 0.80), (0.31, 0.31, 0.21), 48, 24)
for v in tom.data.vertices:
    p = v.co - Vector((0, 0.012, 0.80))
    a = math.atan2(p.y, p.x)
    lob = 1 + 0.045 * math.cos(a * 5)
    p.x *= lob; p.y *= lob
    if p.z < 0:
        p.z *= 0.55
    v.co = p + Vector((0, 0.012, 0.80))
tilt_obj(tom); lift_clear(tom, 0.012)
hat('tomato', tom, 'hat')
leaves = []
for i in range(5):
    a = i / 5 * math.tau + 0.4
    q = Quaternion((0, 0, 1), a) @ Quaternion((0, 1, 0), -0.25)
    leaves.append(sphere('lf', (math.cos(a) * 0.075, math.sin(a) * 0.075, 1.005), (0.085, 0.034, 0.014), 16, 8, rot=q))
leaves.append(capsule('stem', (0, 0, 0.995), (0.015, 0.02, 1.075), 0.018, 12, 8))
hat('tomato', tilt_obj(join(leaves, 'hat_tomato_leaf')), 'leaf')

# 3. mushroom cap with gills underneath
cap = sphere('cap', (0, 0.012, 0.78), (0.37, 0.37, 0.26), 48, 24)
for v in cap.data.vertices:
    if v.co.z < 0.78:
        k = (0.78 - v.co.z) / 0.26
        v.co.z = 0.78 - 0.07 * k ** 0.7
        v.co.x *= 1 - 0.18 * k ** 2
        v.co.y *= 1 - 0.18 * k ** 2
tilt_obj(cap); lift_clear(cap, 0.012)
hat('mushroom', cap, 'hat')
CT = bvh(cap)
spots = []
for a, el_, rr in [(0.3, 0.9, 0.06), (1.6, 0.6, 0.05), (2.7, 0.75, 0.065), (3.9, 0.5, 0.045), (5.0, 0.8, 0.055), (0.9, 0.3, 0.04), (4.5, 0.25, 0.05), (2.1, 0.2, 0.04), (0, 1.45, 0.05)]:
    d = Vector((math.cos(a) * math.cos(el_), math.sin(a) * math.cos(el_), math.sin(el_)))
    o, _, _ = place_on(CT, 'spot', Vector((0, 0.012, 0.78)) + d * 1.0, -d, (rr, rr * 0.9), flat=0.25, push=-0.004, seg=16, ring=8)
    spots.append(o)
hat('mushroom', join(spots, 'hat_mushroom_spots'), 'white')

# 4. fried egg, slid to one side, with a sleepy little face on the yolk
EAX = (0.22, -0.30, 1.0)
egg = draped('egg', EAX, 0.74, 0.036, wobble=0.16, wob_n=5, res=0.0095)
decimate(egg, 0.45)
hat('egg', egg, 'white')
yd = cap_dir(0.10, 0.9, EAX)
yl, yn = surf(yd)
yolk = sphere('yolk', yl + yn * 0.05, (0.10, 0.10, 0.068), 28, 16, rot=Vector((0, 0, 1)).rotation_difference(yn))
hat('egg', yolk, 'yolk')
YT = bvh(yolk)
ef = []
for s in (1, -1):
    o, _, _ = place_on(YT, 'ye', yl + yn * 0.05 + Vector((s * 0.030, -0.3, 0.012)), Vector((0, 1, -0.25)), (0.0095, 0.011), flat=0.4, push=-0.0015, seg=12, ring=6)
    ef.append(o)
hat('egg', join(ef, 'hat_egg_face'), 'ink')

# 5. melting ice cream: a scoop that drips over the hair, cone upside down on top, sprinkles
IAX = (-0.06, 0.04, 1.0)
scoop = draped('scoop', IAX, 0.80, 0.07, puff=0.07, wobble=0.10, wob_n=6, res=0.0105, edge_roll=1.15)
# drips: short rounded runs down the hair at the edge
drips = []
for ph, ln in ((0.35, 0.10), (1.25, 0.06), (2.2, 0.12), (3.3, 0.07), (4.1, 0.11), (5.3, 0.08), (5.85, 0.05)):
    el = []
    for j in range(5):
        th = 0.80 + ln * 2.2 * j / 4
        loc, nor = surf(cap_dir(th, ph, IAX))
        if loc is None:
            continue
        r = 0.030 * (1 - 0.25 * j / 4) if j < 4 else 0.034
        el.append(dict(type='BALL', co=loc + nor * (0.006 + r * 0.55), r=r, stiff=1.8))
    drips += el
dr = meta('drips', drips, res=0.0095)
ice = join([scoop, dr], 'hat_icecream')
decimate(ice, 0.5)
hat('icecream', ice, 'hat')
tl, tn = surf(cap_dir(0.0, 0, IAX))
cone_axis = (tn + Vector((0.25, 0.1, 0))).normalized()
cone = cylinder('cone', (0, 0, 0), 0.075, 0.20, seg=24, bevel=0.0, r2=0.008)
for v in cone.data.vertices:    # waffle bumps: crossing ridges
    a = math.atan2(v.co.y, v.co.x); zz = v.co.z
    k = 0.004 * (abs(math.sin(a * 4 + zz * 40)) + abs(math.sin(a * 4 - zz * 40)))
    rr = math.hypot(v.co.x, v.co.y)
    if rr > 1e-4:
        v.co.x *= 1 + k / rr; v.co.y *= 1 + k / rr
q = Vector((0, 0, 1)).rotation_difference(cone_axis)
cone.data.transform(Matrix.Translation(tl + tn * 0.13 + cone_axis * 0.075) @ q.to_matrix().to_4x4())
hat('icecream', cone, 'cone')
rim = torus('conerim', (0, 0, 0), 0.078, 0.014, seg=24, cseg=8)
rim.data.transform(Matrix.Translation(tl + tn * 0.13 + cone_axis * -0.025) @ q.to_matrix().to_4x4())
hat('icecream', rim, 'coneDark')
IT = bvh(ice)
spr = {'paint1': [], 'paint2': [], 'white': []}
for i in range(15):
    th = 0.15 + 0.55 * ((i * 0.618) % 1); ph = i * 2.4
    d = cap_dir(th, ph, IAX)
    loc, nor = hit(IT, HSC + d * 1.5, -d)
    if loc is None:
        continue
    t = Vector((0, 0, 1)).cross(nor).normalized()
    t = Quaternion(nor, ph * 1.7) @ t
    c = capsule('sp', loc + nor * 0.004 - t * 0.011, loc + nor * 0.004 + t * 0.011, 0.0055, 8, 4)
    spr[('paint1', 'paint2', 'white')[i % 3]].append(c)
for sl, objs in spr.items():
    hat('icecream', join(objs, f'hat_icecream_spr_{sl}'), sl)

# 6. painter's beret, tipped to the side, with a stalk and a few paint dabs
BAX = Vector((-0.34, 0.06, 1.0)).normalized()
bl0, bn0 = surf(BAX)
qbx = Vector((0, 0, 1)).rotation_difference(BAX)
ber = sphere('beret', (0, 0, 0), (0.29, 0.29, 0.10), 48, 20)
for v in ber.data.vertices:            # flat underside, soft puffy crown, slight rolled lip
    if v.co.z < 0:
        v.co.z *= 0.35
    ra = math.hypot(v.co.x, v.co.y); rr = ra / 0.29
    v.co.z += 0.012 * math.sin(math.atan2(v.co.y, v.co.x) * 3) * rr ** 3 - ra * ra / 0.6 * 0.80   # slouch over the crown
ber.data.transform(Matrix.Translation(bl0 + BAX * 0.035) @ qbx.to_matrix().to_4x4())
lift_clear(ber, 0.012)
hat('beret', ber, 'hat')
bl_, bn_ = surf(cap_dir(0.0, 0, BAX))
BT2 = bvh(ber)
loc, nor = hit(BT2, HSC + BAX * 1.5, -BAX)
hat('beret', capsule('stalk', loc - nor * 0.005, loc + nor * 0.035 + Vector((0.01, 0, 0)), 0.017, 10, 6), 'hat')
dabs = {'paint1': [], 'paint2': [], 'paint3': []}
for i, (th, ph, rr) in enumerate(((0.35, 4.3, 0.026), (0.48, 3.6, 0.019), (0.30, 5.2, 0.016))):
    d = cap_dir(th, ph, BAX)
    o, _, _ = place_on(BT2, 'dab', HSC + d * 1.5, -d, (rr, rr * 0.85), flat=0.22, push=-0.003, seg=14, ring=6)
    dabs[('paint1', 'paint2', 'paint3')[i]].append(o)
for sl, objs in dabs.items():
    hat('beret', join(objs, f'hat_beret_{sl}'), sl)

# 7. sprout: a seedling growing out of the crown (two leaves and a curl)
sl0, sn0 = surf((0.02, -0.02, 1))
stem_pts = [sl0 - sn0 * 0.01 + Vector((math.sin(t * 2.2) * 0.02 * t, 0, t * 0.13)) for t in [i / 7 for i in range(8)]]
stem = join([capsule('sst', stem_pts[i], stem_pts[i + 1], 0.012 - 0.003 * i / 7, 10, 4) for i in range(7)], 'sstem')
top = stem_pts[-1]
lvs = []
for s in (1, -1):
    q = Quaternion((0, 0, 1), 0.3 * s) @ Quaternion((0, 1, 0), -s * 0.55)
    lf = sphere('slf', (0, 0, 0), (0.090, 0.050, 0.013), 22, 10)
    for v in lf.data.vertices:          # teardrop: pinch toward the stem
        if v.co.x * 1 < 0:
            v.co.y *= 1 + v.co.x / 0.090 * 0.65
        v.co.z += 0.010 * (v.co.x / 0.075) ** 2 - 0.006 * (v.co.y / 0.042) ** 2
    lf.data.transform(Matrix.Translation(top + q @ Vector((0.084, 0, 0))) @ q.to_matrix().to_4x4() if s > 0 else
                      Matrix.Translation(top + q @ Vector((-0.084, 0, 0))) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.pi, 4, 'Z'))
    lvs.append(lf)
curl = [capsule('cl', top + Vector((0.004 * math.cos(a), 0, 0.0)) + Vector((math.cos(a) * 0.02 - 0.02, 0, math.sin(a) * 0.02 + 0.02)),
                top + Vector((math.cos(a + 0.5) * 0.02 - 0.02, 0, math.sin(a + 0.5) * 0.02 + 0.02)), 0.005, 8, 4) for a in [k * 0.5 for k in range(9)]]
hat('sprout', join([stem] + lvs + curl, 'hat_sprout'), 'leaf')
hat('sprout', join([sphere('seed', sl0 + sn0 * 0.004, (0.030, 0.030, 0.014), 16, 8, rot=Vector((0, 0, 1)).rotation_difference(sn0))], 'hat_sprout_seed'), 'leafDark')

# 8. steamed bun (baozi) with pleats swirling to a knot, and a tiny face
UAX = (0.10, 0.0, 1.0)
ul, un = surf(cap_dir(0, 0, UAX))
bun = sphere('bun', ul + un * 0.035, (0.20, 0.20, 0.145), 48, 24, rot=Vector((0, 0, 1)).rotation_difference(un))
qb = Vector((0, 0, 1)).rotation_difference(un)
inv = qb.inverted()
for v in bun.data.vertices:            # pleats: twisting ridges that fade toward the rim
    p = inv @ (v.co - (ul + un * 0.035))
    if p.z > 0:
        a = math.atan2(p.y, p.x) + p.z * 9
        k = (p.z / 0.145) ** 1.2
        g = 1 + 0.06 * k * max(0, math.cos(a * 9)) ** 3
        p.x *= g; p.y *= g
        p.z += 0.02 * k ** 3
    v.co = qb @ p + ul + un * 0.035
lift_clear(bun, 0.012)
knot_ = sphere('knot', ul + un * 0.19, (0.034, 0.034, 0.024), 16, 10, rot=qb)
hat('bun', join([bun, knot_], 'hat_bun'), 'hat')
UT = bvh(HATS['bun'][0])
bf = []
for s in (1, -1):
    o, _, _ = place_on(UT, 'bfe', ul + un * 0.05 + Vector((s * 0.05, -1.0, 0.0)), (0, 1, 0), (0.0095, 0.011), flat=0.35, push=-0.0015, seg=12, ring=6)
    bf.append(o)
sm = torus('bsm', (0, 0, 0), 0.016, 0.0042, seg=14, cseg=6, arc=(math.pi * 1.15, math.pi * 1.85))
l2, n2 = hit(UT, ul + un * 0.05 + Vector((0, -1.0, -0.035)), (0, 1, 0))
qq = Vector((0, 0, 1)).rotation_difference(n2)
sm.data.transform(Matrix.Translation(l2 + n2 * 0.001) @ qq.to_matrix().to_4x4() @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Rotation(math.pi / 2, 4, 'X').inverted())
hat('bun', join(bf, 'hat_bun_face'), 'ink')
bch = []
for s in (1, -1):
    o, _, _ = place_on(UT, 'bch', ul + un * 0.05 + Vector((s * 0.09, -1.0, -0.03)), (0, 1, 0), (0.018, 0.011), flat=0.3, push=-0.0015, seg=12, ring=6)
    bch.append(o)
hat('bun', join(bch, 'hat_bun_blush'), 'blushCore')
bpy.data.objects.remove(sm)

HIDES_TUFT = ['toque', 'tomato', 'mushroom', 'egg', 'icecream', 'beret', 'bun']


# ---------- body ----------
def torso_mesh(name, seg=40, ring=26):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        t = (z + 1) / 2
        rx = 0.158 - 0.045 * t ** 2
        ry = 0.138 - 0.035 * t ** 2
        if z < -0.6:
            z = -0.6 - (-0.6 - z) * 0.5   # flatter bottom
        v.co = Vector((x * rx, y * ry, 0.25 + z * 0.15))
    o = mesh_from_bm(name, bm); smooth(o)
    return o

torso = torso_mesh('torso')
TT = bvh(torso)

def on_torso(name, x, z, r, flat=0.4, push=0.0, seg=16, ring=8):
    o, loc, nor = place_on(TT, name, (x, -1, z), (0, 1, 0), r, flat=flat, push=push, seg=seg, ring=ring)
    return o


def skirt(name, z_top, z_bot, gap=1.75, pad=0.007, flare=0.014, thick=0.011, seg=40, rows=10, front_drop=0.0):
    """apron skirt: hangs straight down from the waist (never tucks under the belly), open at the back.
    gap = angular width of the back opening in radians; front_drop lengthens the hem at the front."""
    bm = bmesh.new()
    grid = []
    a0 = -math.pi / 2 + gap / 2 - math.pi      # angles measured from +x; back is +y (pi/2)
    span = math.tau - gap
    prev = [0.0] * (seg + 1)
    for j in range(rows + 1):
        t = j / rows
        row = []
        for i in range(seg + 1):
            a = math.pi / 2 + gap / 2 + span * i / seg
            d = Vector((math.cos(a), math.sin(a), 0))
            front = max(0.0, -d.y)
            z = z_top + (z_bot - front_drop * front - z_top) * t
            loc, _ = hit(TT, Vector((0, 0, z)) + d * 1.0, -d)
            r = (loc - Vector((0, 0, z))).length + pad if loc is not None else prev[i]
            r = max(r, prev[i]) + (flare / rows if j else 0)
            prev[i] = r
            row.append(bm.verts.new((d.x * r, d.y * r, z)))
        grid.append(row)
    for j in range(rows):
        for i in range(seg):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_from_bm(name, bm)
    if sum(p.normal.dot(p.center) for p in o.data.polygons) < 0:
        o.data.flip_normals()
    m = o.modifiers.new('sol', 'SOLIDIFY'); m.thickness = thick; m.offset = 1.0; m.use_rim = True
    m2 = o.modifiers.new('bv', 'BEVEL'); m2.width = 0.003; m2.segments = 2; m2.limit_method = 'ANGLE'
    apply_mods(o); smooth(o)
    return o

def on_skirt(sk, name, x, z, r, flat=0.15, push=0.004):
    o, _, _ = place_on(bvh(sk), name, (x, -1, z), (0, 1, 0), r, flat=flat, push=push, seg=16, ring=8)
    return o

# outfit 1: double-breasted chef coat (torso + collar + buttons)
coat = torso_mesh('outfit_coat_torso')
collar = torus('collar', (0, 0, 0.375), 0.105, 0.03, seg=36, cseg=10)
# coat flap overlap line (slightly raised panel on wearer's right)
flap = shell_from(torso, 'flap', lambda c, n: n.y < -0.2 and c.x < 0.04 and c.x > -0.09 and c.z > 0.13 and c.z < 0.37, offset=0.004, thick=0.008)
P(join([coat, collar, flap], 'outfit_coat'), 'body', 'outfit', 'coat', 'outfit')
btn = []
for z in (0.31, 0.245, 0.18):
    for x in (0.055, -0.035):
        btn.append(on_torso('b', x, z, (0.016, 0.016), flat=0.5, push=0.004))
P(join(btn, 'outfit_coat_btn'), 'body', 'outfit', 'coat', 'button')

# outfit 2: coat + waist apron (signature)
coat2 = torso_mesh('outfit_coatapron_torso')
collar2 = torus('collar2', (0, 0, 0.375), 0.105, 0.03, seg=36, cseg=10)
btn2 = [on_torso('b', x, z, (0.015, 0.015), flat=0.5, push=0.004) for z in (0.33, 0.28) for x in (0.05, -0.03)]
P(join([coat2, collar2], 'outfit_coatapron'), 'body', 'outfit', 'coatapron', 'outfit')
P(join(btn2, 'outfit_coatapron_btn'), 'body', 'outfit', 'coatapron', 'button')
# waist apron hangs as a skirt from the tie (no faces under the belly or between the legs)
wap = skirt('wapron', 0.236, 0.112, gap=1.6, front_drop=0.012)
tie = torus('waisttie', (0, 0, 0.232), 0.15, 0.014, seg=40, cseg=8)
for v in tie.data.vertices:
    v.co.y *= 0.88
bow = [sphere('bw', (s * 0.035, 0.135, 0.235), (0.035, 0.015, 0.022), 12, 8, rot=Quaternion((0, 1, 0), s * 0.4)) for s in (1, -1)]
pocket = on_skirt(wap, 'pk', 0.0, 0.165, (0.058, 0.034), flat=0.14, push=0.002)   # rides on the apron surface
P(join([wap, tie] + bow, 'outfit_coatapron_ap'), 'body', 'outfit', 'coatapron', 'apron')
P(pocket, 'body', 'outfit', 'coatapron', 'apronDark'); pocket.name = 'outfit_coatapron_pocket'

# outfit 3: shirt + bib apron with straps
shirt = torso_mesh('outfit_bib_torso')
P(shirt, 'body', 'outfit', 'bib', 'outfit')
bibtop = shell_from(torso, 'bibtop', lambda c, n: n.y < -0.35 and abs(c.x) < 0.085 + (0.37 - c.z) * 0.15 and 0.215 < c.z < 0.36, offset=0.007, thick=0.012)
bibsk = skirt('bibsk', 0.236, 0.112, gap=1.6, front_drop=0.012, pad=0.008)
bib = join([bibtop, bibsk], 'bib')
straps = [join([capsule('st', (s * 0.07, -0.11, 0.355), (s * 0.085, 0.10, 0.36), 0.011, 10, 6), capsule('stb', (s * 0.085, 0.10, 0.36), (s * 0.055, 0.128, 0.235), 0.011, 10, 6)], 'st') for s in (1, -1)]
tie3 = torus('tie3', (0, 0, 0.225), 0.148, 0.013, seg=40, cseg=8)
for v in tie3.data.vertices:
    v.co.y *= 0.9
P(join([bib, tie3] + straps, 'outfit_bib_ap'), 'body', 'outfit', 'bib', 'apron')
P(on_skirt(bibsk, 'pk2', 0.0, 0.17, (0.055, 0.032), flat=0.14, push=0.002) if False else on_torso('pk2', 0.0, 0.29, (0.045, 0.028), flat=0.15, push=0.020), 'body', 'outfit', 'bib', 'apronDark')
parts[-1].name = 'outfit_bib_pocket'

# outfit 4: overalls over shirt
shirt4 = torso_mesh('outfit_over_torso')
P(shirt4, 'body', 'outfit', 'over', 'outfit')
ov = shell_from(torso, 'ov', lambda c, n: c.z < 0.2 or (n.y < -0.4 and abs(c.x) < 0.07 and c.z < 0.33), offset=0.008, thick=0.014)
straps4 = [join([capsule('st4', (s * 0.055, -0.115, 0.325), (s * 0.08, 0.10, 0.36), 0.014, 10, 6), capsule('st4b', (s * 0.08, 0.10, 0.36), (s * 0.05, 0.13, 0.20), 0.014, 10, 6)], 'st4') for s in (1, -1)]
P(join([ov] + straps4, 'outfit_over_ap'), 'body', 'outfit', 'over', 'apron')
P(join([on_torso('ob', s * 0.055, 0.315, (0.014, 0.014), flat=0.5, push=0.016) for s in (1, -1)], 'outfit_over_btn'), 'body', 'outfit', 'over', 'button')

# ---------- limbs ----------
def arm(side, sleeve_slot='outfit'):
    s = side
    sh = Vector((s * SHOULDER[0], 0, SHOULDER[2]))
    el = sh + Vector((s * 0.06, -0.01, -0.10))
    sl = capsule('sleeve', sh, el, 0.048, 20, 12)
    cuff = torus('cuff', (0, 0, 0), 0.042, 0.014, seg=20, cseg=8)
    d = (el - sh).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d)
    for v in cuff.data.vertices:
        v.co = q @ v.co + el + d * 0.02
    hand = sphere('hand', el + d * 0.06, (0.045, 0.043, 0.048), 20, 12)
    return sl, cuff, hand

for s, g in ((1, 'armL'), (-1, 'armR')):
    sl, cuff, hand = arm(s)
    P(join([sl, cuff], 'sleeve_' + g), g, 'base', 'base', 'outfit')
    P(hand, g, 'base', 'base', 'skin'); hand.name = 'hand_' + g

for s, g in ((1, 'legL'), (-1, 'legR')):
    hp = Vector((s * HIP[0], 0, HIP[2]))
    leg = capsule('leg', hp, (s * HIP[0], 0.0, 0.055), 0.046, 16, 10)
    P(leg, g, 'base', 'base', 'pants'); leg.name = 'leg_' + g
    shoe = sphere('shoe', (s * HIP[0], -0.022, 0.038), (0.058, 0.08, 0.042), 24, 12)
    for v in shoe.data.vertices:
        if v.co.z < 0.012:
            v.co.z = 0.012 - (0.012 - v.co.z) * 0.25
    P(shoe, g, 'base', 'base', 'shoe'); shoe.name = 'shoe_' + g

# ---------- accessories ----------
nk = torus('nk', (0, 0, 0.372), 0.115, 0.022, seg=36, cseg=10)
knot = on_torso('nkk', 0.0, 0.345, (0.03, 0.026), flat=0.8, push=0.02)
tails = [sphere('tl', (s * 0.02, -0.145, 0.30), (0.024, 0.014, 0.045), 12, 8, rot=Quaternion((0, 1, 0), s * 0.35)) for s in (1, -1)]
P(join([nk, knot] + tails, 'acc_scarf'), 'body', 'acc', 'scarf', 'accent')
bt = [sphere('bt', (s * 0.035, -0.128, 0.37), (0.035, 0.016, 0.024), 16, 8, rot=Quaternion((0, 1, 0), s * 0.3)) for s in (1, -1)]
bt.append(sphere('btk', (0, -0.138, 0.37), (0.014, 0.014, 0.016), 12, 8))
P(join(bt, 'acc_bow'), 'body', 'acc', 'bow', 'accent')
# round glasses (head group)
gl = []
for s in (1, -1):
    loc, nor = face_pt(s * EYE_X, EYE_Z)
    r = torus('gl', (0, 0, 0), 0.068, 0.0075, seg=32, cseg=8)
    q = Vector((0, 0, 1)).rotation_difference(nor)
    for v in r.data.vertices:
        v.co = q @ v.co + loc + nor * 0.022
    gl.append(r)
for s in (1, -1):   # temples run back into the hair above the ears, so the frame is held, not floating
    loc, nor = face_pt(s * EYE_X, EYE_Z)
    a = loc + nor * 0.022 + Vector((s * 0.066, 0, 0.004))
    gl.append(capsule('tp', a, Vector((s * 0.268, 0.015, 0.585)), 0.0065, 8, 6))
gl.append(capsule('br', face_pt(0.05, EYE_Z + 0.01)[0] + Vector((0, -0.022, 0)), face_pt(-0.05, EYE_Z + 0.01)[0] + Vector((0, -0.022, 0)), 0.007, 8, 6))
P(join(gl, 'acc_glasses'), 'head', 'acc', 'glasses', 'accent')
# flower hair clip (head group, wearer's left temple)
fc = HC + Vector((0.22, -0.13, 0.13))
nrm = (fc - HC).normalized()
q = Vector((0, 0, 1)).rotation_difference(nrm)
pet = []
for i in range(5):
    a = i / 5 * math.tau
    c = q @ Vector((math.cos(a) * 0.032, math.sin(a) * 0.032, 0)) + fc
    pet.append(sphere('pt', c, (0.026, 0.026, 0.012), 14, 8, rot=q))
P(join(pet, 'acc_flower'), 'head', 'acc', 'flower', 'accent')
P(sphere('acc_flower_c', fc + nrm * 0.008, (0.016, 0.016, 0.012), 12, 8, rot=q), 'head', 'acc', 'flower', 'button')


# ---------- props (held / placed) ----------
def prop(o, var, slot):
    return P(o, 'prop', 'prop', var, slot)

def tomato_whole(var):
    o = sphere('pt', (0, 0, 0.065), (0.085, 0.085, 0.07), 24, 14)
    for v in o.data.vertices:
        a = math.atan2(v.co.y, v.co.x)
        k = 1 + 0.06 * math.cos(a * 5)
        v.co.x *= k; v.co.y *= k
    prop(o, var, 'tomato')
    lv = [sphere('sep', (math.cos(i / 5 * math.tau) * 0.026, math.sin(i / 5 * math.tau) * 0.026, 0.133), (0.03, 0.011, 0.007), 10, 6, rot=Quaternion((0, 0, 1), i / 5 * math.tau)) for i in range(5)]
    lv.append(capsule('st', (0, 0, 0.128), (0.004, 0, 0.158), 0.008, 8, 4))
    prop(join(lv, 'ptl'), var, 'leaf')
tomato_whole('tomato')
# cut tomato: two halves face up
for s in (1, -1):
    h = sphere('th', (s * 0.05, 0, 0.0), (0.068, 0.068, 0.055), 22, 12)
    for v in h.data.vertices:
        if v.co.z > 0.035:
            v.co.z = 0.035
    prop(h, 'tomatoCut', 'tomato')
    f = cylinder('tf', (s * 0.05, 0, 0.036), 0.058, 0.004, 22)
    prop(f, 'tomatoCut', 'flesh')
    for i in range(3):
        a = i / 3 * math.tau + 0.5
        prop(sphere('sd', (s * 0.05 + math.cos(a) * 0.025, math.sin(a) * 0.025, 0.04), (0.012, 0.008, 0.004), 8, 4), 'tomatoCut', 'tomato')
def mush_whole(var, l=(0, 0, 0), s=1.0, spots=True):
    l = Vector(l)
    prop(cylinder('ms', l + Vector((0, 0, 0.035 * s)), 0.032 * s, 0.07 * s, 16, bevel=0.012 * s, bseg=2, r2=0.027 * s), var, 'stem')
    cap = sphere('mc', l + Vector((0, 0, 0.078 * s)), (0.085 * s, 0.085 * s, 0.06 * s), 22, 12)
    for v in cap.data.vertices:
        if v.co.z < l.z + 0.078 * s:
            v.co.z = l.z + 0.078 * s - (l.z + 0.078 * s - v.co.z) * 0.3
    prop(cap, var, 'mushroom')
    if spots:
        prop(join([sphere('md', l + Vector((math.cos(i * 1.7) * 0.048 * s, math.sin(i * 1.7) * 0.048 * s, 0.122 * s)), (0.016 * s, 0.016 * s, 0.007 * s), 10, 6) for i in range(4)], 'mdots'), var, 'stem')
mush_whole('mush')
for i, (dx, dy) in enumerate([(-0.06, 0.02), (0.0, -0.03), (0.06, 0.025)]):
    sl = cylinder('msl', (dx, dy, 0.012), 0.045, 0.024, 18, bevel=0.008, bseg=2)
    prop(sl, 'mushCut', 'stem')
    prop(torus('msr', (dx, dy, 0.016), 0.045, 0.012, 18, 6, arc=(0, math.pi)), 'mushCut', 'mushroom')
def onion_whole(var):
    o = sphere('on', (0, 0, 0.07), (0.075, 0.075, 0.07), 20, 12)
    for v in o.data.vertices:
        d = v.co.z - 0.07
        if d > 0:
            k = 1 - 0.55 * (d / 0.07) ** 2
            v.co.x *= k; v.co.y *= k; v.co.z = 0.07 + d * 1.15
    prop(o, var, 'onion')
    prop(capsule('ot', (0, 0, 0.14), (0.012, 0, 0.18), 0.011, 8, 4), var, 'onionTip')
onion_whole('onion')
for i, (dx, dy) in enumerate([(-0.05, 0.03), (0.05, 0.02), (0.0, -0.04)]):
    prop(torus('or', (dx, dy, 0.012), 0.04, 0.012, 22, 8), 'onionCut', 'onionIn')
    prop(torus('or2', (dx, dy, 0.012), 0.022, 0.009, 18, 6), 'onionCut', 'onionIn')
# plate and soup bowl on a plate
for var in ('plate', 'soup'):
    prop(cylinder('plate', (0, 0, 0.012), 0.13, 0.024, 40, bevel=0.01, bseg=3, r2=0.105), var, 'plate')
    prop(torus('prim', (0, 0, 0.022), 0.112, 0.006, 40, 6), var, 'plateRim')
bowl = sphere('bowl', (0, 0, 0.09), (0.095, 0.095, 0.075), 28, 14)
for v in bowl.data.vertices:
    if v.co.z > 0.105:
        v.co.z = 0.105
prop(bowl, 'soup', 'bowl')
prop(cylinder('sp', (0, 0, 0.106), 0.083, 0.006, 28), 'soup', 'soup')
prop(join([sphere('g', (math.cos(a) * 0.035, math.sin(a) * 0.035, 0.112), (0.014, 0.01, 0.004), 8, 4, rot=Quaternion((0, 0, 1), a)) for a in (0.3, 2.4, 4.4)], 'garn'), 'soup', 'leaf')

# ---------- triangle budget (phones): collapse-decimate heavy parts, keep left/right symmetry ----------
for o in parts:
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    if o['cat'] in ('eyes', 'mouth', 'blush', 'brows') or (o['cat'] == 'acc' and o['var'] == 'freckles'):
        # painted face marks are one-sided sheets: every face must point out of the face (-Y),
        # or a single-sided material in the game would cull them
        bm.normal_update()
        flip = [f for f in bm.faces if f.normal.y > 0]
        if flip:
            bmesh.ops.reverse_faces(bm, faces=flip)
    bm.to_mesh(o.data); bm.free()
CAP = {'hair': 2600, 'hat': 1700, 'base': 1900, 'outfit': 1300, 'acc': 700, 'armL': 320, 'armR': 320, 'legL': 320, 'legR': 320, 'eyes': 640, 'blush': 320, 'prop': 520}
CAP_GROUP = {'armL', 'armR', 'legL', 'legR'}
for o in parts:
    cap = CAP[o['group']] if o['group'] in CAP_GROUP else CAP.get(o['cat'], 99999)
    n = tri_count(o)
    if n > cap * 1.08:
        m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = cap / n; m.use_symmetry = True; m.symmetry_axis = 'X'
        apply_mods(o)
        print('DEC', o.name, o['group'], o['cat'], n, '->', tri_count(o))

# ---------- finish: pivot-relative, export ----------
info = {}
for o in parts:
    g = o['group']
    piv = Vector(PIVOTS.get(g, (0, 0, 0)))
    o.data.transform(Matrix.Translation(-piv))
    o.location = piv
    info[o.name] = tri_count(o)
for o in list(bpy.data.objects):
    if o not in parts:
        bpy.data.objects.remove(o)

if os.environ.get('CHAR_NOEXPORT'):
    raise SystemExit(0)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_apply=True, export_yup=True,
                          export_materials='NONE', export_vertex_color='NONE', export_texcoords=False, export_normals=True, export_meshopt_compression_enable=True)
json.dump({'tris': info, 'pivots': PIVOTS}, open(OUT.replace('.glb', '.json'), 'w'), indent=1)
print('PARTS', len(parts), 'TRIS', sum(info.values()))
print('SIZE', os.path.getsize(OUT))
