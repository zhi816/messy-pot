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

def face_arc(name, x, z, R, r, a0, a1, push=0.004, scale=(1, 1)):
    """an arc drawn on the face (for closed eyes, smiles), in face plane then bent to surface"""
    loc, nor = face_pt(x, z)
    o = torus(name, (0, 0, 0), R, r, seg=16, cseg=8, arc=(a0, a1))
    # torus is in XY plane: map local XY -> face X/Z
    me = o.data
    q = Vector((0, -1, 0)).rotation_difference(nor)
    for v in me.vertices:
        c = Vector((v.co.x * scale[0], -v.co.z * 0.6, v.co.y * scale[1]))
        v.co = q @ c + loc + nor * push
    # project each vertex back onto surface keeping offset
    for v in me.vertices:
        l2, n2 = hit(HT, v.co - nor * 0.2 + Vector((0, -0.4, 0)), (0, 1, 0))
        if l2 is not None:
            off = (v.co - loc).dot(nor)
            v.co = l2 + n2 * (off + push)
    me.update()
    return o

EYE_X, EYE_Z = 0.105, 0.545
INK, = ['ink']

# eyes: round
def eyes_round(big=False):
    objs = []
    for s in (1, -1):
        rx, rz = (0.042, 0.052) if big else (0.032, 0.042)
        e = on_face('eye', s * EYE_X, EYE_Z, (rx, rz), flat=0.45, push=-0.004)
        objs.append(e)
    eye = join(objs, 'eyes')
    hi = []
    for s in (1, -1):
        hx = s * EYE_X + (0.012 if s > 0 else 0.012)
        hi.append(on_face('hl', hx, EYE_Z + (0.02 if big else 0.016), (0.011 if big else 0.009,) * 2, flat=0.6, push=0.012))
        if big:
            hi.append(on_face('hl2', s * EYE_X - 0.014, EYE_Z - 0.02, (0.006, 0.006), flat=0.6, push=0.012))
    return eye, join(hi, 'eyehl')

for var, big in (('round', False), ('sparkle', True)):
    e, h = eyes_round(big)
    e.name = 'eyes_' + var; h.name = 'eyeshl_' + var
    P(e, 'eyes', 'eyes', var, 'ink'); P(h, 'eyes', 'eyes', var, 'white')

# sleepy: downward arcs (closed, content)
objs = [face_arc('sl', s * EYE_X, EYE_Z - 0.005, 0.03, 0.0075, math.pi * 1.1, math.pi * 1.9) for s in (1, -1)]
P(join(objs, 'eyes_sleepy'), 'eyes', 'eyes', 'sleepy', 'ink')
# happy ^ ^
objs = [face_arc('hp', s * EYE_X, EYE_Z - 0.012, 0.032, 0.0085, math.pi * 0.12, math.pi * 0.88) for s in (1, -1)]
P(join(objs, 'eyes_happy'), 'eyes', 'eyes', 'happy', 'ink')

# mouths
MZ = 0.47
P(face_arc('mouth_smile', 0, MZ + 0.012, 0.024, 0.0065, math.pi * 1.15, math.pi * 1.85), 'head', 'mouth', 'smile', 'ink')
mo = on_face('mouth_open', 0, MZ, (0.026, 0.022), flat=0.4, push=-0.006)
tongue = on_face('tongue', 0, MZ - 0.009, (0.015, 0.009), flat=0.4, push=0.0)
# keep only lower half of open mouth (D shape): squash top verts
loc0, nor0 = face_pt(0, MZ)
for v in mo.data.vertices:
    if v.co.z > MZ + 0.004:
        v.co.z = MZ + 0.004 + (v.co.z - MZ - 0.004) * 0.15
P(mo, 'head', 'mouth', 'open', 'mouth'); P(tongue, 'head', 'mouth', 'open', 'tongue')
P(on_face('mouth_o', 0, MZ, (0.011, 0.013), flat=0.5, push=-0.003), 'head', 'mouth', 'pout', 'mouth')
cat = join([face_arc('c1', 0.0125, MZ + 0.006, 0.0125, 0.0055, math.pi * 1.0, math.pi * 2.0),
            face_arc('c2', -0.0125, MZ + 0.006, 0.0125, 0.0055, math.pi * 1.0, math.pi * 2.0)], 'mouth_cat')
P(cat, 'head', 'mouth', 'cat', 'ink')

# blush
bl = join([on_face('bl', s * 0.165, 0.49, (0.045, 0.026), flat=0.25, push=-0.006) for s in (1, -1)], 'blush')
P(bl, 'head', 'blush', 'on', 'blush')
# tiny brows (optional, part of face set "brows")
br = join([face_arc('br', s * 0.105, 0.625, 0.03, 0.006, math.pi * 0.25, math.pi * 0.75) for s in (1, -1)], 'brows')
P(br, 'head', 'brows', 'on', 'hairdark')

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

for var, el in hair_defs.items():
    h = meta('hair_' + var, el, res=0.0105, true_r=True)
    decimate(h, 0.28)
    P(h, 'head', 'hair', var, 'hair')
# hair tie for buns/pony (accent)
P(join([torus('tie', HC + Vector((s * 0.205, 0.055, 0.105)), 0.06, 0.016, rot=Quaternion((0, 1, 0), s * 1.25)) for s in (1, -1)], 'hair_buns_tie'), 'head', 'hair', 'buns', 'accent')
P(torus('hair_pony_tie', HC + Vector((-0.20, 0.12, -0.04)), 0.045, 0.016, rot=Quaternion((1, 0, 0), 0.4) @ Quaternion((0, 1, 0), 0.6)), 'head', 'hair', 'pony', 'accent')

# ---------- hats ----------
HAT_TILT = Quaternion((1, 0, 0), -0.10) @ Quaternion((0, 1, 0), 0.06)

def tilt_obj(o, about=Vector((0, 0, 0.80)), q=HAT_TILT):
    me = o.data
    for v in me.vertices:
        v.co = q @ (v.co - about) + about
    me.update()
    return o

# a. puffy toque
band = cylinder('band', (0, 0, 0.805), 0.232, 0.10, seg=48, bevel=0.03, bseg=4, r2=0.24)
puff = [dict(type='BALL', co=(0, 0, 0.98), r=0.19)]
for i in range(6):
    a = i / 6 * math.tau + 0.3
    puff.append(dict(type='BALL', co=(math.cos(a) * 0.15, math.sin(a) * 0.15, 0.945), r=0.145))
puff.append(dict(type='ELLIPSOID', co=(0, 0, 0.87), r=0.24, size=(1, 1, 0.4)))
puff = meta('puff', puff, res=0.012)
decimate(puff, 0.35)
P(tilt_obj(join([band, puff], 'hat_toque')), 'head', 'hat', 'toque', 'hat')

# b. tall pleated toque
seg = 64
bm = bmesh.new()
rows = 10
vs = []
for j in range(rows + 1):
    z = 0.80 + j / rows * 0.30
    rr = 0.205 + 0.02 * (j / rows)
    row = []
    for i in range(seg):
        a = i / seg * math.tau
        pl = 1 + 0.035 * math.cos(a * 12)
        row.append(bm.verts.new((math.cos(a) * rr * pl, math.sin(a) * rr * pl, z)))
    vs.append(row)
for j in range(rows):
    for i in range(seg):
        bm.faces.new((vs[j][i], vs[j][(i + 1) % seg], vs[j + 1][(i + 1) % seg], vs[j + 1][i]))
col = mesh_from_bm('col', bm); smooth(col)
m = col.modifiers.new('sol', 'SOLIDIFY'); m.thickness = 0.015; apply_mods(col)
band2 = cylinder('band2', (0, 0, 0.80), 0.235, 0.09, seg=48, bevel=0.03, bseg=4)
top = [dict(type='BALL', co=(0, 0, 1.15), r=0.17)]
for i in range(5):
    a = i / 5 * math.tau
    top.append(dict(type='BALL', co=(math.cos(a) * 0.12, math.sin(a) * 0.12, 1.12), r=0.12))
top = meta('ttop', top, res=0.012); decimate(top, 0.35)
P(tilt_obj(join([col, band2, top], 'hat_tall')), 'head', 'hat', 'tall', 'hat')

# c. bandana / headscarf with knot at back
bandana = shell_from(head, 'bandana', lambda c, n: (c - HC).normalized().z > 0.30 - 0.25 * max(0, (c - HC).normalized().y), offset=0.068, thick=0.02)
knot = [sphere('k', (0, 0.30, 0.70), (0.05, 0.04, 0.05), 16, 10),
        sphere('k1', (0.05, 0.325, 0.64), (0.035, 0.025, 0.075), 16, 10, rot=Quaternion((0, 1, 0), 0.6)),
        sphere('k2', (-0.04, 0.325, 0.63), (0.03, 0.022, 0.07), 16, 10, rot=Quaternion((0, 1, 0), -0.5))]
P(join([bandana] + knot, 'hat_bandana'), 'head', 'hat', 'bandana', 'hat')
# polka dots on bandana
BT = bvh(parts[-1])
dots = []
for i in range(18):
    a = i * 2.39996
    zz = 0.70 + (i % 5) * 0.035
    d = Vector((math.cos(a), math.sin(a), 0))
    try:
        o, _, _ = place_on(BT, 'dot', HC + Vector((0, 0, zz - 0.6)) + d * 0.6, -d + Vector((0, 0, -0.2)), (0.026, 0.026), flat=0.3, push=-0.002, seg=12, ring=6)
        if o.location.z < 0:
            pass
        dots.append(o)
    except RuntimeError:
        pass
P(join(dots, 'hat_bandana_dots'), 'head', 'hat', 'bandana', 'white')

# d. mushroom cap (ingredient hat)
cap = sphere('cap', (0, 0, 0.80), (0.36, 0.36, 0.25), 48, 24)
for v in cap.data.vertices:
    if v.co.z < 0.80:
        k = (0.80 - v.co.z) / 0.25
        v.co.z = 0.80 - 0.07 * k ** 0.7
        v.co.x *= 1 - 0.18 * k ** 2
        v.co.y *= 1 - 0.18 * k ** 2
P(tilt_obj(cap), 'head', 'hat', 'mushroom', 'hat')
cap.name = 'hat_mushroom'
CT = bvh(cap)
spots = []
for i, (a, el_, rr) in enumerate([(0.3, 0.9, 0.06), (1.6, 0.6, 0.05), (2.7, 0.75, 0.065), (3.9, 0.5, 0.045), (5.0, 0.8, 0.055), (0.9, 0.3, 0.04), (4.5, 0.25, 0.05), (2.1, 0.2, 0.04), (0, 1.45, 0.05)]):
    d = Vector((math.cos(a) * math.cos(el_), math.sin(a) * math.cos(el_), math.sin(el_)))
    o, _, _ = place_on(CT, 'spot', Vector((0, 0, 0.8)) + d * 1.0, -d, (rr, rr * 0.9), flat=0.25, push=-0.004, seg=16, ring=8)
    spots.append(o)
P(join(spots, 'hat_mushroom_spots'), 'head', 'hat', 'mushroom', 'white')

# e. tomato cap
tom = sphere('tom', (0, 0, 0.84), (0.31, 0.31, 0.21), 48, 24)
for v in tom.data.vertices:
    p = v.co - Vector((0, 0, 0.84))
    a = math.atan2(p.y, p.x)
    lob = 1 + 0.045 * math.cos(a * 5)
    p.x *= lob; p.y *= lob
    if p.z < 0:
        p.z *= 0.55
    v.co = p + Vector((0, 0, 0.84))
P(tilt_obj(tom), 'head', 'hat', 'tomato', 'hat')
tom.name = 'hat_tomato'
leaves = []
for i in range(5):
    a = i / 5 * math.tau + 0.4
    q = Quaternion((0, 0, 1), a) @ Quaternion((0, 1, 0), -0.25)
    c = Vector((math.cos(a) * 0.075, math.sin(a) * 0.075, 1.04))
    leaves.append(sphere('lf', c, (0.085, 0.034, 0.014), 16, 8, rot=q))
leaves.append(capsule('stem', (0, 0, 1.03), (0.015, 0.02, 1.11), 0.018, 12, 8))
P(tilt_obj(join(leaves, 'hat_tomato_leaf')), 'head', 'hat', 'tomato', 'leaf')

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
wap = shell_from(torso, 'wapron', lambda c, n: c.z < 0.235 and c.z > 0.085 and (n.y < 0.15), offset=0.006, thick=0.012)
tie = torus('waisttie', (0, 0, 0.232), 0.15, 0.014, seg=40, cseg=8)
for v in tie.data.vertices:
    v.co.y *= 0.88
bow = [sphere('bw', (s * 0.035, 0.135, 0.235), (0.035, 0.015, 0.022), 12, 8, rot=Quaternion((0, 1, 0), s * 0.4)) for s in (1, -1)]
pocket = on_torso('pk', 0.0, 0.16, (0.06, 0.035), flat=0.15, push=0.012)
P(join([wap, tie] + bow, 'outfit_coatapron_ap'), 'body', 'outfit', 'coatapron', 'apron')
P(pocket, 'body', 'outfit', 'coatapron', 'apronDark'); pocket.name = 'outfit_coatapron_pocket'

# outfit 3: shirt + bib apron with straps
shirt = torso_mesh('outfit_bib_torso')
P(shirt, 'body', 'outfit', 'bib', 'outfit')
bib = shell_from(torso, 'bib', lambda c, n: n.y < 0.05 and (c.z < 0.235 or (n.y < -0.35 and abs(c.x) < 0.085 + (0.37 - c.z) * 0.15 and c.z < 0.36)) and c.z > 0.085, offset=0.007, thick=0.012)
straps = [capsule('st', (s * 0.07, -0.11, 0.355), (s * 0.085, 0.10, 0.36), 0.011, 10, 6) for s in (1, -1)]
tie3 = torus('tie3', (0, 0, 0.225), 0.148, 0.013, seg=40, cseg=8)
for v in tie3.data.vertices:
    v.co.y *= 0.9
P(join([bib, tie3] + straps, 'outfit_bib_ap'), 'body', 'outfit', 'bib', 'apron')
P(on_torso('pk2', 0.0, 0.18, (0.055, 0.032), flat=0.15, push=0.013), 'body', 'outfit', 'bib', 'apronDark')
parts[-1].name = 'outfit_bib_pocket'

# outfit 4: overalls over shirt
shirt4 = torso_mesh('outfit_over_torso')
P(shirt4, 'body', 'outfit', 'over', 'outfit')
ov = shell_from(torso, 'ov', lambda c, n: c.z < 0.2 or (n.y < -0.4 and abs(c.x) < 0.07 and c.z < 0.33), offset=0.008, thick=0.014)
straps4 = [capsule('st4', (s * 0.055, -0.115, 0.325), (s * 0.08, 0.10, 0.36), 0.014, 10, 6) for s in (1, -1)]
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
    r = torus('gl', (0, 0, 0), 0.058, 0.0075, seg=32, cseg=8)
    q = Vector((0, 0, 1)).rotation_difference(nor)
    for v in r.data.vertices:
        v.co = q @ v.co + loc + nor * 0.022
    gl.append(r)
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
CAP = {'hair': 2600, 'hat': 1700, 'base': 1900, 'outfit': 1300, 'acc': 700, 'armL': 320, 'armR': 320, 'legL': 320, 'legR': 320, 'eyes': 420, 'blush': 320, 'prop': 520}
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

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_apply=True, export_yup=True,
                          export_materials='NONE', export_vertex_color='NONE', export_texcoords=False, export_normals=True, export_meshopt_compression_enable=True)
json.dump({'tris': info, 'pivots': PIVOTS}, open(OUT.replace('.glb', '.json'), 'w'), indent=1)
print('PARTS', len(parts), 'TRIS', sum(info.values()))
print('SIZE', os.path.getsize(OUT))
