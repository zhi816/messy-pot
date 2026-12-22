"""Ingredient and dish pieces for 一鍋亂, in the same toy style as the chefs and the kitchen kit.

Every node sits on the floor at the origin (bottom centre = pivot), metres, front = -Y in Blender (+Z in glTF).
Names: item_<ingredient>_<state>, state = raw | cut | cooked | burnt;  ware_<name>;  fx_<name>.
Colour: COLOR_0.g = palette slot / 63 (same decoder as kit.glb), COLOR_0.r = 1 (no baked AO, items move).
"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import bpy, bmesh
from mathutils import Vector, Quaternion, Matrix

OUT = os.environ.get('ART_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'))
ISLOTS = ['tomato', 'tomatoIn', 'leaf', 'leafLight', 'mush', 'mushStem', 'onion', 'onionTip', 'onionIn', 'corn', 'cornHusk',
          'fish', 'fishBelly', 'fishFin', 'fried', 'grill', 'shrimp', 'shrimpRaw', 'eggShell', 'eggWhite', 'yolk', 'rice', 'sack',
          'sackTie', 'noodle', 'noodleDry', 'burnt', 'smoke', 'ink', 'plate', 'plateRim', 'bowl', 'bowlRim', 'soup', 'steam']
IS = {s: i for i, s in enumerate(ISLOTS)}
IPAL = {'tomato': '#ef5a45', 'tomatoIn': '#ff9f86', 'leaf': '#6dbb5a', 'leafLight': '#a8dc8a', 'mush': '#c78456', 'mushStem': '#fbeedd',
        'onion': '#f2c6a0', 'onionTip': '#c98a5e', 'onionIn': '#f8ead8', 'corn': '#f7cd48', 'cornHusk': '#a9d37a', 'fish': '#8fb8d8',
        'fishBelly': '#eaf2f6', 'fishFin': '#6f9cc4', 'fried': '#e8a85c', 'grill': '#9a5a34', 'shrimp': '#ff8f5e', 'shrimpRaw': '#c9b8c0',
        'eggShell': '#fbefe0', 'eggWhite': '#ffffff', 'yolk': '#ffc23d', 'rice': '#fffaf0', 'sack': '#e8d2ae', 'sackTie': '#b97f4b',
        'noodle': '#f6dc95', 'noodleDry': '#efd08a', 'burnt': '#3b2a25', 'smoke': '#8f8a8c', 'ink': '#3d2a24', 'plate': '#fffaf2',
        'plateRim': '#bfe0e8', 'bowl': '#fff3e3', 'bowlRim': '#7fc3b8', 'soup': '#ef7a52', 'steam': '#ffffff'}
SOUPS = {'tomato-soup': '#ef6a4c', 'mushroom-soup': '#c9925f', 'corn-soup': '#f6cf5a'}

cur = []
def S(o, slot):
    me = o.data
    if 'Col' not in me.color_attributes:
        me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    g = IS[slot] / 63.0
    for d in me.color_attributes['Col'].data:
        d.color = (1.0, g, 0.0, 1.0)
    cur.append(o)
    return o

NODES = {}
def node(name, **meta):
    global cur
    o = join(cur, name); cur = []
    o['item'] = name; [o.__setitem__(k, v) for k, v in meta.items()]
    NODES[name] = o
    return o

def lump(name, loc, r, seg=12, ring=7, rot=None):
    return sphere(name, loc, r, seg, ring, rot=rot)

# ---------------------------------------------------------------- tomato
def tomato_body(l, s=1.0):
    o = sphere('t', l, (0.085 * s, 0.085 * s, 0.07 * s), 16, 9)
    for v in o.data.vertices:
        d = v.co - Vector(l); a = math.atan2(d.y, d.x); k = 1 + 0.06 * math.cos(a * 5)
        v.co = Vector(l) + Vector((d.x * k, d.y * k, d.z))
    S(o, 'tomato')
    for i in range(5):
        a = i / 5 * math.tau
        S(sphere('sep', Vector(l) + Vector((math.cos(a) * 0.026 * s, math.sin(a) * 0.026 * s, 0.066 * s)), (0.03 * s, 0.011 * s, 0.006 * s), 6, 4, rot=Quaternion((0, 0, 1), a)), 'leaf')
    S(capsule('st', Vector(l) + Vector((0, 0, 0.062 * s)), Vector(l) + Vector((0.004, 0, 0.09 * s)), 0.008 * s, 6, 2), 'leaf')
tomato_body((0, 0, 0.07)); node('item_tomato_raw', ingredient='tomato', state='raw')
for dx, dy, a in [(-0.055, 0.02, 0.4), (0.055, 0.025, -0.3), (0.0, -0.045, 1.6)]:
    w = cylinder('tw', (0, 0, 0), 0.05, 0.03, 14, bevel=0.01, bseg=1)
    w.data.transform(Matrix.Translation((dx, dy, 0.016)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal((1, 0.75, 1, 1)))
    S(w, 'tomatoIn')
    r = torus('twr', (0, 0, 0), 0.05, 0.01, 14, 4)
    r.data.transform(Matrix.Translation((dx, dy, 0.02)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal((1, 0.75, 1, 1)))
    S(r, 'tomato')
node('item_tomato_cut', ingredient='tomato', state='cut')

# ---------------------------------------------------------------- lettuce
for i, (a, r, z, s) in enumerate([(0, 0.0, 0.07, 0.075), (0.0, 0.05, 0.055, 0.06), (2.1, 0.05, 0.055, 0.06), (4.2, 0.05, 0.055, 0.06), (1.0, 0.06, 0.04, 0.05), (3.1, 0.06, 0.04, 0.05), (5.2, 0.06, 0.04, 0.05)]):
    S(sphere('lf', (math.cos(a) * r, math.sin(a) * r, z), (s, s, s * 0.9), 12, 7), 'leaf' if i > 3 else 'leafLight')
node('item_lettuce_raw', ingredient='lettuce', state='raw')
for i in range(9):
    a = i * 2.4; r = 0.025 + 0.02 * (i % 3)
    o = box('ls', (0, 0, 0), (0.07, 0.025, 0.012), bevel=0.006, bseg=1)
    o.data.transform(Matrix.Translation((math.cos(a) * r, math.sin(a) * r, 0.012 + 0.008 * (i % 2))) @ Matrix.Rotation(a * 1.3, 4, 'Z'))
    S(o, 'leaf' if i % 2 else 'leafLight')
node('item_lettuce_cut', ingredient='lettuce', state='cut')

# ---------------------------------------------------------------- mushroom
def mush(l, s=1.0):
    l = Vector(l)
    S(cylinder('ms', l + Vector((0, 0, 0.035 * s)), 0.032 * s, 0.07 * s, 10, bevel=0.012 * s, bseg=1, r2=0.027 * s), 'mushStem')
    cap = sphere('mc', l + Vector((0, 0, 0.078 * s)), (0.085 * s, 0.085 * s, 0.06 * s), 14, 7)
    for v in cap.data.vertices:
        if v.co.z < l.z + 0.078 * s:
            v.co.z = l.z + 0.078 * s - (l.z + 0.078 * s - v.co.z) * 0.3
    S(cap, 'mush')
    for i in range(4):
        S(sphere('md', l + Vector((math.cos(i * 1.7) * 0.048 * s, math.sin(i * 1.7) * 0.048 * s, 0.122 * s)), (0.016 * s, 0.016 * s, 0.007 * s), 6, 4), 'mushStem')
mush((0, 0, 0)); node('item_mushroom_raw', ingredient='mushroom', state='raw')
for dx, dy in [(-0.06, 0.02), (0.0, -0.03), (0.06, 0.025)]:
    S(cylinder('msl', (dx, dy, 0.012), 0.045, 0.024, 14, bevel=0.008, bseg=1), 'mushStem')
    S(torus('msr', (dx, dy, 0.016), 0.045, 0.012, 14, 4, arc=(0, math.pi)), 'mush')
node('item_mushroom_cut', ingredient='mushroom', state='cut')

# ---------------------------------------------------------------- onion
o = sphere('on', (0, 0, 0.07), (0.075, 0.075, 0.07), 14, 8)
for v in o.data.vertices:
    d = v.co.z - 0.07
    if d > 0:
        k = 1 - 0.55 * (d / 0.07) ** 2; v.co.x *= k; v.co.y *= k; v.co.z = 0.07 + d * 1.15
S(o, 'onion'); S(capsule('ot', (0, 0, 0.14), (0.012, 0, 0.18), 0.011, 6, 2), 'onionTip')
node('item_onion_raw', ingredient='onion', state='raw')
for dx, dy in [(-0.05, 0.03), (0.05, 0.02), (0.0, -0.04)]:
    S(torus('or', (dx, dy, 0.012), 0.04, 0.012, 16, 6), 'onionIn')
    S(torus('or2', (dx, dy, 0.012), 0.022, 0.009, 12, 4), 'onionIn')
node('item_onion_cut', ingredient='onion', state='cut')

# ---------------------------------------------------------------- corn
cob = capsule('cob', (0, -0.08, 0.045), (0, 0.08, 0.045), 0.045, 12, 6)
S(cob, 'corn')
for i in range(5):
    S(box('kr', (0, -0.06 + i * 0.03, 0.09), (0.07, 0.006, 0.006), bevel=0.002, bseg=1), 'cornHusk' if False else 'corn')
cur.pop(); cur.pop(); cur.pop(); cur.pop(); cur.pop()          # kernel rows read as noise at phone size: dropped
for sx in (1, -1):
    h = sphere('hk', (sx * 0.035, 0.07, 0.04), (0.03, 0.08, 0.022), 10, 6, rot=Quaternion((0, 0, 1), sx * 0.25))
    S(h, 'cornHusk')
node('item_corn_raw', ingredient='corn', state='raw')
for i in range(14):
    a = i * 2.4; r = 0.012 + 0.006 * i ** 0.8
    S(sphere('k', (math.cos(a) * r * 0.9, math.sin(a) * r * 0.9, 0.015 + 0.012 * (i % 2)), (0.017, 0.015, 0.014), 8, 5), 'corn')
node('item_corn_cut', ingredient='corn', state='cut')

# ---------------------------------------------------------------- fish
def fish(slot_body, slot_fin):
    b = sphere('fb', (0, 0, 0.05), (0.12, 0.055, 0.05), 16, 9)
    for v in b.data.vertices:
        if v.co.x > 0.04:
            k = (v.co.x - 0.04) / 0.08; v.co.y *= 1 - 0.45 * k; v.co.z = 0.05 + (v.co.z - 0.05) * (1 - 0.35 * k)
    S(b, slot_body)
    S(sphere('bel', (-0.01, 0, 0.032), (0.09, 0.045, 0.025), 12, 6), 'fishBelly')
    t = sphere('tail', (0.15, 0, 0.05), (0.04, 0.012, 0.045), 10, 6); S(t, slot_fin)
    S(sphere('fin', (0.0, 0, 0.1), (0.04, 0.01, 0.02), 8, 4), slot_fin)
    for sy in (1, -1):
        S(sphere('eye', (-0.075, sy * 0.042, 0.065), (0.012, 0.006, 0.012), 8, 4), 'ink')
fish('fish', 'fishFin'); node('item_fish_raw', ingredient='fish', state='raw')
f = box('fil', (0, 0, 0.018), (0.17, 0.09, 0.036), bevel=0.016, bseg=2); S(f, 'fishBelly')
node('item_fish_cut', ingredient='fish', state='cut')
f = box('filc', (0, 0, 0.02), (0.17, 0.09, 0.04), bevel=0.018, bseg=2); S(f, 'fried')
for i in range(3):
    S(box('gm', (-0.05 + i * 0.05, 0, 0.041), (0.012, 0.08, 0.004), bevel=0.002, bseg=1), 'grill')
node('item_fish_cooked', ingredient='fish', state='cooked')

# ---------------------------------------------------------------- shrimp
def shrimp(slot, peeled=False, loc=(0, 0, 0), sc=1.0, rot=0.0):
    pts = []
    for i in range(6):
        a = math.pi * 0.15 + i / 5 * math.pi * 1.1
        pts.append(Vector((math.cos(a) * 0.05, math.sin(a) * 0.05, 0.03)))
    for i in range(5):
        r = 0.026 - i * 0.003
        o = capsule('sg', pts[i], pts[i + 1], r, 10, 4)
        o.data.transform(Matrix.Translation(loc) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(sc, 4))
        S(o, slot)
    t = sphere('st', pts[5] + Vector((0.018, -0.012, 0)), (0.02, 0.012, 0.022), 8, 4)
    t.data.transform(Matrix.Translation(loc) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(sc, 4))
    S(t, slot if peeled else 'ink' if False else slot)
    if not peeled:
        e = sphere('se', pts[0] + Vector((-0.01, 0.018, 0.012)), (0.007, 0.007, 0.007), 6, 4)
        e.data.transform(Matrix.Translation(loc) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(sc, 4))
        S(e, 'ink')
shrimp('shrimpRaw'); node('item_shrimp_raw', ingredient='shrimp', state='raw')
shrimp('shrimpRaw', True, (-0.035, 0.0, 0), 0.75, 0.3); shrimp('shrimpRaw', True, (0.04, 0.01, 0), 0.75, 2.6)
node('item_shrimp_cut', ingredient='shrimp', state='cut')
shrimp('shrimp', True, (-0.035, 0.0, 0), 0.75, 0.3); shrimp('shrimp', True, (0.04, 0.01, 0), 0.75, 2.6)
node('item_shrimp_cooked', ingredient='shrimp', state='cooked')

# ---------------------------------------------------------------- egg
e = sphere('egg', (0, 0, 0.07), (0.062, 0.062, 0.075), 14, 8)
for v in e.data.vertices:
    if v.co.z > 0.07:
        v.co.x *= 1 - 0.22 * (v.co.z - 0.07) / 0.075; v.co.y *= 1 - 0.22 * (v.co.z - 0.07) / 0.075
S(e, 'eggShell'); node('item_egg_raw', ingredient='egg', state='raw')
w = cylinder('ew', (0, 0, 0.008), 0.085, 0.016, 18, bevel=0.007, bseg=2)
for v in w.data.vertices:
    a = math.atan2(v.co.y, v.co.x); k = 1 + 0.1 * math.sin(a * 3) + 0.05 * math.sin(a * 5 + 1)
    v.co.x *= k; v.co.y *= k
S(w, 'eggWhite')
S(sphere('yk', (0.012, -0.008, 0.02), (0.034, 0.034, 0.022), 14, 7), 'yolk')
node('item_egg_cooked', ingredient='egg', state='cooked')

# ---------------------------------------------------------------- rice
sack = sphere('sk', (0, 0, 0.075), (0.075, 0.06, 0.075), 14, 8)
for v in sack.data.vertices:
    if v.co.z > 0.1:
        k = min(1, (v.co.z - 0.1) / 0.05); v.co.x *= 1 - 0.55 * k; v.co.y *= 1 - 0.55 * k
S(sack, 'sack'); S(torus('tie', (0, 0, 0.128), 0.03, 0.009, 12, 4), 'sackTie')
S(sphere('top', (0, 0, 0.15), (0.03, 0.025, 0.018), 10, 5), 'sack')
node('item_rice_raw', ingredient='rice', state='raw')
S(sphere('rm', (0, 0, 0.0), (0.07, 0.07, 0.055), 14, 8), 'rice')
node('item_rice_cooked', ingredient='rice', state='cooked', note='sits inside ware_bowl at z = 0.07')

# ---------------------------------------------------------------- noodle
for i in range(7):
    x = -0.03 + i * 0.01
    S(box('nd', (x, 0, 0.03), (0.007, 0.15, 0.007 + 0.002 * (i % 2)), bevel=0.003, bseg=1), 'noodleDry')
for z in (0.03,):
    S(box('band', (0, 0, z), (0.085, 0.022, 0.016), bevel=0.007, bseg=1), 'sackTie')
for o in cur:
    o.data.transform(Matrix.Translation((0, 0, -0.012)))
node('item_noodle_raw', ingredient='noodle', state='raw')
for i in range(5):
    a = i * 1.26
    S(torus('nl', (math.cos(a) * 0.02, math.sin(a) * 0.02, 0.012 + i * 0.006), 0.045, 0.008, 18, 4), 'noodle')
node('item_noodle_cooked', ingredient='noodle', state='cooked', note='sits inside ware_bowl at z = 0.07')

# ---------------------------------------------------------------- burnt + effects
for i, (dx, dy, s) in enumerate([(0, 0, 0.06), (0.04, 0.025, 0.04), (-0.035, 0.03, 0.038), (0.01, -0.04, 0.036)]):
    S(sphere('bl', (dx, dy, s * 0.6), (s, s, s * 0.75), 10, 6), 'burnt')
node('item_burnt', ingredient='any', state='burnt', note='replaces any cooked food left too long')
for i, (dx, dz, s) in enumerate([(0, 0.0, 0.07), (0.05, 0.05, 0.055), (-0.04, 0.07, 0.05), (0.01, 0.12, 0.045)]):
    S(sphere('sm', (dx, 0, dz + s), (s, s * 0.9, s * 0.9), 12, 7), 'smoke')
node('fx_smoke', note='puff, animate scale/opacity in code')
for i, (dx, dz, s) in enumerate([(0, 0.0, 0.04), (0.025, 0.045, 0.032), (-0.02, 0.08, 0.026)]):
    S(sphere('sm', (dx, 0, dz + s), (s, s * 0.9, s * 0.9), 10, 6), 'steam')
node('fx_steam', note='done/ready puff')

# ---------------------------------------------------------------- ware (plate, bowl, food fill for pot/pan)
S(cylinder('plate', (0, 0, 0.012), 0.13, 0.024, 28, bevel=0.01, bseg=2, r2=0.105), 'plate')
S(torus('prim', (0, 0, 0.022), 0.112, 0.006, 28, 4), 'plateRim')
node('ware_plate', note='dish base; food sits at z = 0.025')
b = sphere('bowl', (0, 0, 0.075), (0.09, 0.09, 0.07), 20, 10)
for v in b.data.vertices:
    if v.co.z > 0.09:
        v.co.z = 0.09
S(b, 'bowl'); S(torus('br', (0, 0, 0.09), 0.083, 0.008, 20, 4), 'bowlRim')
node('ware_bowl', note='rice / noodle / soup bowl; contents at z = 0.07..0.09')
S(cylinder('soup', (0, 0, 0.003), 0.08, 0.006, 20), 'soup')
for a in (0.3, 2.4, 4.4):
    S(sphere('g', (math.cos(a) * 0.035, math.sin(a) * 0.035, 0.008), (0.014, 0.01, 0.004), 6, 3, rot=Quaternion((0, 0, 1), a)), 'leaf')
node('ware_soupfill', note='soup surface inside ware_bowl at z = 0.088, or scaled ×1.85 inside the stove pot; colour by recipe')

# ---------------------------------------------------------------- export
for o in list(bpy.data.objects):
    if o not in NODES.values():
        bpy.data.objects.remove(o)
for i, (name, o) in enumerate(NODES.items()):
    o.data.name = name
info = {}
for name, o in NODES.items():
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    info[name] = dict(tris=tri_count(o), size=[round(max(v[i] for v in bb) - min(v[i] for v in bb), 3) for i in range(3)],
                      **{k: o[k] for k in o.keys() if k not in ('item',) and isinstance(o[k], str)})
for o in bpy.context.scene.objects:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT + '/items.glb', export_format='GLB', use_selection=True, export_extras=True, export_yup=True,
                          export_materials='NONE', export_vertex_color='ACTIVE', export_texcoords=False, export_normals=True,
                          export_active_vertex_color_when_no_material=True)
json.dump(dict(slots=ISLOTS, palette=IPAL, soups=SOUPS, items=info), open(OUT + '/items.json', 'w'), indent=1, ensure_ascii=False)
print('ITEMS', len(NODES), 'TRIS', sum(v['tris'] for v in info.values()))
