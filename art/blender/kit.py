"""Modular kitchen kit for 一鍋亂 (Messy Pot).

Every piece is built at the origin for a 1x1 tile (T = 0.75 m), floor at z = 0, front facing -Y (towards the camera).
Colours are not baked in: each vertex stores a palette SLOT and its baked ambient occlusion, so one set of meshes
can be re-coloured per venue at runtime.  COLOR_0 = (AO, slot / 63, 0).

Outputs
  out/kit.glb            every piece as its own named node (AO baked per piece over a dummy floor)
  out/kitchen.glb        the sample kitchen assembled from the pieces, merged into one mesh, AO baked in place
  out/kitchen.json       layout + station anchors for the sample page
  out/kit.json           manifest: pieces, footprint, anchors, triangles, palette slots, venue palettes
"""
import sys, os, math, json, time
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import bpy, bmesh
import numpy as np
from mathutils import Vector, Quaternion, Matrix
import props

T = 0.75           # tile size (m)
CH = 0.46          # counter height
WH = 1.55          # wall height
OUT = os.environ.get('ART_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'))

SLOTS = ['floorA', 'floorB', 'base', 'baseDark', 'wall', 'wainscot', 'wainTop', 'trim', 'cab', 'cabDoor', 'top', 'knob',
         'stove', 'stoveTop', 'burner', 'pot', 'potDark', 'metal', 'metalDark', 'water', 'wood', 'woodDark', 'board',
         'tomato', 'leaf', 'mush', 'mushStem', 'onion', 'onionTip', 'plate', 'plateRim', 'window', 'windowFrame',
         'plant', 'potTerra', 'bin', 'binLid', 'bell', 'mat', 'rail', 'jar1', 'jar2', 'jar3', 'ink', 'knife', 'awning', 'awning2', 'step',
         'soil', 'plantDark', 'plantLight', 'fruit', 'glaze', 'foam', 'oil', 'belt', 'cloth']      # new slots only ever go at the end
SLOT = {s: i for i, s in enumerate(SLOTS)}

VENUES = {
    'cosy': dict(name='溫馨小廚房', bg='#f3e3cf', light='#fff0dc', pal={
        'floorA': '#f6e9d6', 'floorB': '#eccfbf', 'base': '#d7a982', 'baseDark': '#b98a66', 'wall': '#f8e2d2', 'wainscot': '#cfe3cc',
        'wainTop': '#bdd6b8', 'trim': '#fff6ea', 'cab': '#bfe0cf', 'cabDoor': '#d6ece0', 'top': '#eab47e', 'knob': '#9b6a4a',
        'stove': '#ee7b62', 'stoveTop': '#5d4a4a', 'burner': '#3a2e2e', 'pot': '#7fc3b8', 'potDark': '#5aa79c', 'metal': '#dde6ec',
        'metalDark': '#aebcc6', 'water': '#a9d8e8', 'wood': '#d9a066', 'woodDark': '#b97f4b', 'board': '#fff3df',
        'tomato': '#ef5a45', 'leaf': '#6dbb5a', 'mush': '#c78456', 'mushStem': '#fbeedd', 'onion': '#f2c6a0', 'onionTip': '#c98a5e',
        'plate': '#fffaf2', 'plateRim': '#bfe0e8', 'window': '#bfe3f0', 'windowFrame': '#fff6ea', 'plant': '#7cc06a', 'potTerra': '#e09a6e',
        'bin': '#f4b8a8', 'binLid': '#e9988a', 'bell': '#f4c34d', 'mat': '#9fcfae', 'rail': '#c3cdd3', 'jar1': '#f6b0a0',
        'jar2': '#b8dcc8', 'jar3': '#f8dc8c', 'ink': '#5a3b2e', 'knife': '#e7edf1', 'awning': '#f07a62', 'awning2': '#fff6ea', 'step': '#e8c7a4',
        'soil': '#6d4c38', 'plantDark': '#4c8c56', 'plantLight': '#a9cf7c', 'fruit': '#f29a3f', 'glaze': '#5f8ea0', 'foam': '#f8f3e9', 'oil': '#eab54c',
        'belt': '#5a5450', 'cloth': '#f4ead6'}),
    'seaside': dict(name='海邊小屋', bg='#dcefee', light='#f4fbff', pal={
        'floorA': '#f7f4ec', 'floorB': '#cfe6ee', 'base': '#e9d3b0', 'baseDark': '#cdb38d', 'wall': '#e7f4f4', 'wainscot': '#9fd0dc',
        'wainTop': '#86bfcf', 'trim': '#ffffff', 'cab': '#8ec5dc', 'cabDoor': '#b4dbea', 'top': '#f4ead8', 'knob': '#4d7f96',
        'stove': '#f3b05a', 'stove': '#f3b05a', 'stoveTop': '#4e5e6a', 'pot': '#f28a73', 'potDark': '#d86c56', 'bin': '#f7d27a', 'binLid': '#e2b552',
        'mat': '#f4c7b8', 'awning': '#5fa3c8', 'awning2': '#ffffff', 'step': '#d9e9ec', 'window': '#a6ddef'}),
    'night': dict(name='夜市小攤', bg='#2f3550', light='#ffe2b8', pal={
        'floorA': '#5b5f7e', 'floorB': '#4c5070', 'base': '#3b3f5c', 'baseDark': '#2c3048', 'wall': '#46507a', 'wainscot': '#d97a6c',
        'wainTop': '#c56658', 'trim': '#f7d58a', 'cab': '#e78b6f', 'cabDoor': '#f2a789', 'top': '#c98a56', 'knob': '#fff0d0',
        'stove': '#f2c35a', 'stoveTop': '#3a3446', 'pot': '#7fc3b8', 'bin': '#8cc49a', 'binLid': '#6fae80', 'mat': '#f7d58a',
        'window': '#ffd98c', 'windowFrame': '#f7d58a', 'awning': '#e85d5d', 'awning2': '#fff2d8', 'step': '#6a6e90', 'plant': '#5fae6a'}),
}
for v in VENUES.values():
    v['pal'] = {**VENUES['cosy']['pal'], **v['pal']}

# ------------------------------------------------------------------ helpers
cur = []           # objects of the piece being built

def S(o, slot):
    """tag every face corner of o with a palette slot (stored in G of the colour attribute)"""
    me = o.data
    if 'Col' not in me.color_attributes:
        me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    a = me.color_attributes['Col']
    g = SLOT[slot] / 63.0
    for d in a.data:
        d.color = (1.0, g, 0.0, 1.0)
    cur.append(o)
    return o

def finish(name):
    global cur
    o = join(cur, name)
    cur = []
    return o

def sub_box(name, loc, size, bevel, cuts=2, bseg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=cuts, use_grid_fill=True)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(loc)) @ Matrix.Diagonal((size[0], size[1], size[2], 1)), verts=bm.verts)
    o = mesh_from_bm(name, bm)
    if bevel:
        bev(o, bevel, bseg)
    smooth(o)
    return o

# ------------------------------------------------------------------ ingredients (shared with the item set)
def tomato(loc, s=1.0):
    l = Vector(loc)
    o = sphere('tomato', l, (0.075 * s, 0.075 * s, 0.062 * s), 15, 8)
    for v in o.data.vertices:
        d = v.co - l; a = math.atan2(d.y, d.x); k = 1 + 0.06 * math.cos(a * 5)
        v.co = l + Vector((d.x * k, d.y * k, d.z))
    S(o, 'tomato')
    for i in range(5):
        a = i / 5 * math.tau
        S(sphere('sep', l + Vector((math.cos(a) * 0.022 * s, math.sin(a) * 0.022 * s, 0.058 * s)), (0.026 * s, 0.01 * s, 0.006 * s), 6, 4, rot=Quaternion((0, 0, 1), a)), 'leaf')
    S(capsule('st', l + Vector((0, 0, 0.055 * s)), l + Vector((0.004, 0, 0.08 * s)), 0.007 * s, 6, 2), 'leaf')

def mushroom(loc, s=1.0, rot=0.0):
    l = Vector(loc)
    S(cylinder('ms', l + Vector((0, 0, 0.03 * s)), 0.028 * s, 0.06 * s, 10, bevel=0.01 * s, bseg=1, r2=0.024 * s), 'mushStem')
    cap = sphere('mc', l + Vector((0, 0, 0.065 * s)), (0.07 * s, 0.07 * s, 0.05 * s), 14, 7)
    for v in cap.data.vertices:
        if v.co.z < l.z + 0.065 * s:
            v.co.z = l.z + 0.065 * s - (l.z + 0.065 * s - v.co.z) * 0.3
    S(cap, 'mush')
    for i in range(4):
        a = i * 1.7 + rot
        S(sphere('md', l + Vector((math.cos(a) * 0.04 * s, math.sin(a) * 0.04 * s, 0.1 * s)), (0.013 * s, 0.013 * s, 0.006 * s), 6, 4), 'mushStem')

def onion(loc, s=1.0):
    l = Vector(loc)
    o = sphere('on', l, (0.068 * s, 0.068 * s, 0.065 * s), 14, 8)
    for v in o.data.vertices:
        d = v.co - l
        if d.z > 0:
            k = 1 - 0.55 * (d.z / (0.065 * s)) ** 2
            v.co = l + Vector((d.x * k, d.y * k, d.z * 1.15))
    S(o, 'onion')
    S(capsule('ot', l + Vector((0, 0, 0.065 * s)), l + Vector((0.01, 0, 0.1 * s)), 0.01 * s, 6, 2), 'onionTip')

props.S = S

# The game multiplies the palette by 0.42 + 0.58 * COLOR_0.r. The first kit was baked with every piece in the same spot, so r was 0 almost
# everywhere and lights and palettes were tuned to that dark result. OPEN = r of an unblocked surface: keeps those tones, adds the shading.
OPEN = 0.26

# ------------------------------------------------------------------ pieces
W1 = T - 0.02
PIECES = {}        # name -> dict(build=fn, kind, top=anchor z, note)

def piece(name, kind, top=None, note='', footprint=(1, 1)):
    def deco(fn):
        PIECES[name] = dict(build=fn, kind=kind, top=top, note=note, footprint=footprint)
        return fn
    return deco

def cabinet(top_slot='top'):
    S(box('cab', (0, 0, CH / 2 - 0.02), (W1 - 0.04, W1 - 0.06, CH - 0.04), bevel=0.05, bseg=3), 'cab')
    S(box('door', (0, -(W1 / 2 - 0.03), CH / 2 - 0.03), (W1 - 0.16, 0.03, CH - 0.17), bevel=0.02, bseg=2), 'cabDoor')
    S(sphere('knob', (0.17, -(W1 / 2 - 0.03) - 0.025, CH * 0.62), (0.025, 0.02, 0.025), 12, 8), 'knob')
    if top_slot:
        S(box('top', (0, 0, CH + 0.025), (W1 + 0.03, W1 + 0.01, 0.07), bevel=0.03, bseg=3), top_slot)

TOP = CH + 0.06

@piece('floor', 'floor', note='floor tile; set slot floorA or floorB per tile for the checker (runtime swaps slot 0/1)')
def _():
    S(sub_box('tile', (0, 0, -0.025), (T - 0.035, T - 0.035, 0.05), 0.018, cuts=0, bseg=2), 'floorA')

@piece('counter', 'counter', TOP, 'plain counter: put down / pick up')
def _():
    cabinet()

@piece('board', 'board', TOP + 0.04, 'chopping board on a counter')
def _():
    cabinet(); props.board()

@piece('stove_pot', 'pot', TOP + 0.262, 'stove with soup pot; the soup surface is drawn by code inside the rim (r 0.15, rim at 0.83)')
def _():
    props.stove_pot()

@piece('stove_pan', 'pan', TOP + 0.08, 'stove with frying pan')
def _():
    props.stove_pan()

@piece('sink', 'sink', TOP, 'sink (wash plates)')
def _():
    props.sink(lambda: cabinet(None))

@piece('plates', 'plates', TOP + 0.13, 'plate stack (endless plates)')
def _():
    cabinet()
    for i in range(3):
        S(cylinder('pl', (0, 0, TOP + 0.015 + i * 0.03), 0.15, 0.024, 24, bevel=0.01, bseg=1, r2=0.125), 'plate')
    S(torus('plr', (0, 0, TOP + 0.086), 0.13, 0.006, 24, 4), 'plateRim')

def crate(filler):
    cabinet(); props.crate()
    for i, (x, y) in enumerate([(-0.15, -0.12), (0.0, -0.13), (0.15, -0.11), (-0.13, 0.10), (0.12, 0.11), (0.0, 0.0)]):
        filler((x, y, 0.625 + (0.045 if i == 5 else 0)))

@piece('crate_tomato', 'crate', TOP + 0.3, 'endless tomatoes')
def _():
    crate(tomato)

@piece('crate_mush', 'crate', TOP + 0.3, 'endless mushrooms')
def _():
    crate(lambda l: mushroom(l, rot=l[0] * 7))

@piece('crate_onion', 'crate', TOP + 0.3, 'endless onions')
def _():
    crate(onion)

@piece('pass', 'pass', TOP, 'serving counter (hand in finished dishes)')
def _():
    cabinet('metal'); props.serving(False)

@piece('pass_bell', 'pass', TOP, 'serving counter with bell and order spike')
def _():
    cabinet('metal'); props.serving()

@piece('awning', 'decor', None, 'striped awning above a pass column; sits on top of a back/side wall at 1.35 m')
def _():
    n = 4
    for i in range(n):
        x = -T / 2 + (i + 0.5) * T / n
        o = box('aw', (x, -0.18, 1.35), (T / n + 0.004, 0.42, 0.03), bevel=0.012, bseg=2)
        # slope it down towards the front
        for v in o.data.vertices:
            v.co.z -= (-(v.co.y) - 0.0) * 0.45
        S(o, 'awning' if i % 2 == 0 else 'awning2')
    for i in range(n):
        x = -T / 2 + (i + 0.5) * T / n
        S(sphere('sc', (x, -0.39, 1.235), (T / n / 2, 0.03, 0.05), 16, 8), 'awning' if i % 2 == 0 else 'awning2')

@piece('bin', 'bin', 0.53, 'rubbish bin (throw away held item)')
def _():
    props.bin_()

def wall_base():
    y = T / 2 + 0.12
    S(box('wall', (0, y + 0.06, WH / 2), (T + 0.002, 0.22, WH), bevel=0.0), 'wall')
    S(box('wain', (0, y - 0.07, 0.42), (T + 0.002, 0.06, 0.84), bevel=0.0), 'wainscot')
    for i in range(3):
        x = -T / 2 + T / 6 + i * T / 3
        S(box('wg', (x, y - 0.105, 0.42), (T / 3 - 0.05, 0.02, 0.78), bevel=0.009, bseg=2), 'wainscot' if i % 2 else 'wainTop')
    S(box('wtrim', (0, y - 0.09, 0.86), (T + 0.002, 0.1, 0.06), bevel=0.0), 'trim')
    return y

@piece('wall', 'wall', None, 'back wall segment for one tile column (place on the tile in front of it); repeat side by side')
def _():
    wall_base()

@piece('wall_window', 'wall', None, 'wall segment with a small window and a plant')
def _():
    props.window(wall_base())

@piece('wall_shelf', 'wall', None, 'wall segment with a shelf of jars and hanging spoons')
def _():
    props.shelf(wall_base())

@piece('divider', 'wall', None, 'low divider wall through the middle of a tile (blocks walking, can be seen over)')
def _():
    S(box('div', (0, 0, 0.3), (T, 0.2, 0.6), bevel=0.06, bseg=3), 'wainscot')
    S(box('divt', (0, 0, 0.62), (T + 0.02, 0.26, 0.06), bevel=0.025, bseg=3), 'trim')

@piece('step', 'step', 0.0, 'level edge: half step down (0.3 m) for split-level maps; walkable')
def _():
    S(sub_box('stp', (0, 0, -0.15), (T - 0.035, T - 0.035, 0.3), 0.03, cuts=2), 'step')

@piece('plinth', 'base', None, 'diorama base block under one tile; repeat for any map shape')
def _():
    S(box('pl', (0, 0, -0.21), (T + 0.002, T + 0.002, 0.32), bevel=0.0), 'base')

# ------------------------------------------------------------------ plants: stand-alone, foot at z = 0 (put them on a corner cabinet, a sill or the floor)
piece('plant_kumquat', 'decor', None, 'little orange tree in a glazed pot')(props.plant_kumquat)
piece('plant_broadleaf', 'decor', None, 'big leaves in a terracotta pot')(props.plant_broadleaf)
piece('plant_scallion', 'decor', None, 'spring onions growing in a white foam box')(props.plant_scallion)
piece('plant_sword', 'decor', None, 'snake plant in a round pot')(props.plant_sword)
piece('sacks', 'decor', None, 'flour sacks')(props.sacks)
piece('jars', 'decor', None, 'pickling crocks')(props.jars)
piece('corner', 'block', 0.44, 'storage chest for cells nobody can use; decoration stands on it')(props.cornerbox)

# ------------------------------------------------------------------ equipment the game used to build from plain boxes
piece('stove_wok', 'stove', TOP + 0.05, 'gas wok')(props.stove_wok)
piece('stove_grill', 'stove', 0.57, 'iron griddle')(props.stove_grill)
piece('stove_fry', 'stove', 0.57, 'deep fryer with basket')(props.stove_fry)
piece('drinks', 'stove', 0.55, 'tea barrels on a counter; cups stand in front, 0.14 m from the middle')(lambda: (cabinet(), props.drinks()))
piece('crate', 'crate', 0.56, 'empty crate on a counter; the game puts the food in')(lambda: (cabinet(), props.crate()))
piece('plate_rack', 'plates', TOP + 0.006, 'tray for clean plates on a counter; the game stacks the plates')(lambda: (cabinet(), props.plate_rack()))
piece('table', 'table', 0.39, 'guest table')(props.table)
piece('belt', 'belt', 0.48, 'one tile of conveyor, runs towards the camera')(props.belt)

ROT = {'s': 0, 'e': 90, 'w': -90, 'n': 180}   # which way the door faces: s = towards camera

# ------------------------------------------------------------------ AO bake
def bake_ao(obj, samples=96, dist=0.55, full=1.0):
    """occlusion into COLOR_0.r; full = value written where nothing blocks the light"""
    me = obj.data
    me.color_attributes.new('AO', 'FLOAT_COLOR', 'CORNER')
    me.color_attributes.active_color = me.color_attributes['AO']
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = samples
    scn.render.bake.target = 'VERTEX_COLORS'
    if not me.materials:
        mat = bpy.data.materials.new('m'); mat.use_nodes = True; me.materials.append(mat)
    if scn.world is None:
        scn.world = bpy.data.worlds.new('w')
    scn.world.light_settings.distance = dist
    for o in scn.objects:
        o.select_set(False)
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type='AO')
    col = me.color_attributes['Col'].data; ao = me.color_attributes['AO'].data
    # one value per vertex: the baker shades every face corner on its own, which shows up as a checker pattern on round shapes
    k = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', k)
    a = np.empty(len(k) * 4, np.float32); ao.foreach_get('color', a); a = a[::4]
    a = (np.bincount(k, a, len(me.vertices)) / np.maximum(np.bincount(k, None, len(me.vertices)), 1))[k] * full
    c = np.empty(len(k) * 4, np.float32); col.foreach_get('color', c); c = c.reshape(-1, 4)
    col.foreach_set('color', np.stack([a, c[:, 1], a * 0, a * 0 + 1], 1).astype(np.float32).ravel())
    me.color_attributes.remove(me.color_attributes['AO'])
    me.color_attributes.active_color = me.color_attributes['Col']
    me.materials.clear()

def place(src, x, y, rot_deg, name):
    me = src.data.copy(); me.name = name
    me.transform(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(rot_deg), 4, 'Z'))
    return link(bpy.data.objects.new(name, me))

def export(objs, path):
    for o in bpy.context.scene.objects:
        o.select_set(o in objs)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_extras=True, export_yup=True,
                              export_materials='NONE', export_vertex_color='ACTIVE', export_texcoords=False, export_normals=True,
                              export_active_vertex_color_when_no_material=True)

# ------------------------------------------------------------------ build library
if __name__ == '__main__':
    reset()
    os.makedirs(OUT, exist_ok=True)
    lib = {}
    want = [a for a in sys.argv[1:] if a in PIECES]
    for name, p in PIECES.items():
        if want and name not in want:
            continue
        p['build']()
        lib[name] = finish('src_' + name)

    # ---- 1. kit: each piece alone, AO baked over a dummy floor ----
    kit_objs = []
    only = [a for a in sys.argv[1:] if a in PIECES]          # python3 kit.py plant_sword bin: quick look at some pieces, kit.glb only
    if only:
        lib = {k: v for k, v in lib.items() if k in only}
    manifest = dict(tile=T, counterHeight=CH, wallHeight=WH, up='+Y (glTF)', front='+Z (glTF) = towards camera',
                    colour='COLOR_0.r = baked AO, COLOR_0.g = palette slot / 63; colour = venue.pal[SLOTS[round(g*63)]] * mix(0.42, 1, r)',
                    slots=SLOTS, venues={k: dict(name=v['name'], bg=v['bg'], light=v['light'], pal=v['pal']) for k, v in VENUES.items()},
                    pieces={})
    t0 = time.time()
    for o in bpy.context.scene.objects:
        o.hide_render = True                     # every piece sits at the origin: only the one being baked may block light
    for name, src in lib.items():
        o = place(src, 0, 0, 0, name)
        o.hide_render = False
        floor = None
        if PIECES[name]['kind'] not in ('floor', 'base', 'step'):
            cur.clear(); S(box('dummyfloor', (0, 0, -0.05), (T * 3, T * 3, 0.1)), 'floorA'); floor = finish('dummy')
        bake_ao(o, samples=64, full=OPEN)
        if floor is not None:
            bpy.data.objects.remove(floor)
        o.hide_render = True
        o['piece'] = name; o['kind'] = PIECES[name]['kind']
        kit_objs.append(o)
        manifest['pieces'][name] = dict(kind=PIECES[name]['kind'], footprint=PIECES[name]['footprint'],
                                        anchorTop=PIECES[name]['top'], note=PIECES[name]['note'], tris=tri_count(o))
    print('kit bake s', round(time.time() - t0, 1))
    export(kit_objs, OUT + '/kit.glb')
    manifest['rotations'] = 'door faces -Z in Blender... rotate around +Y: s=0, e=+90, w=-90, n=180 (degrees)'
    json.dump(manifest, open(OUT + '/kit.json', 'w'), indent=1, ensure_ascii=False)
    for o in kit_objs:
        bpy.data.objects.remove(o)

    if only:
        print({k: v['tris'] for k, v in manifest['pieces'].items()}); sys.exit()

    for o in bpy.context.scene.objects:
        o.hide_render = False

    # ---- 2. sample kitchen: assembled from the same pieces, one mesh, AO baked in place ----
    LAYOUT = [
        "TCSPKCLCO",
        "M.......W",
        "C..BIB..V",
        "C.......C",
        "X.......C",
        ".........",
    ]
    MAP = {'C': 'counter', 'I': 'counter', 'B': 'board', 'S': 'stove_pan', 'P': 'stove_pot', 'K': 'sink', 'L': 'plates',
           'T': 'crate_tomato', 'M': 'crate_mush', 'O': 'crate_onion', 'W': 'pass_bell', 'V': 'pass', 'X': 'bin'}
    KIND = {'T': 'T', 'M': 'M', 'O': 'O', 'C': 'C', 'I': 'C', 'B': 'B', 'S': 'S', 'P': 'S', 'K': 'K', 'L': 'P', 'W': 'W', 'V': 'W', 'X': 'X'}
    ROWS, COLS = len(LAYOUT), len(LAYOUT[0])
    def txy(c, r):
        return ((c - (COLS - 1) / 2) * T, ((ROWS - 1) / 2 - r) * T)
    parts = []; stations = []
    for r, row in enumerate(LAYOUT):
        for c, k in enumerate(row):
            x, y = txy(c, r)
            f = place(lib['floor'], x, y, 0, 'f')
            if (r + c) % 2:
                a = f.data.color_attributes['Col']
                for d in a.data:
                    d.color = (1, SLOT['floorB'] / 63, 0, 1)
            parts.append(f)
            parts.append(place(lib['plinth'], x, y, 0, 'pl'))
            if k == '.':
                continue
            rot = 0
            if c == 0 and r > 0: rot = 90
            if c == COLS - 1 and r > 0: rot = -90
            parts.append(place(lib[MAP[k]], x, y, rot, k))
            top = PIECES[MAP[k]]['top']
            stations.append(dict(c=c, r=r, kind=KIND[k], piece=MAP[k], top=[x, top, -y]))
    # back wall above row 0 (pieces sit on the row-0 tile and extend behind it)
    walls = ['wall', 'wall', 'wall_window', 'wall', 'wall', 'wall', 'wall_shelf', 'wall', 'wall']
    for c in range(COLS):
        x, y = txy(c, 0)
        parts.append(place(lib[walls[c]], x, y, 0, 'w'))
    # awning over the serving column, on the right side wall line
    # rim around the diorama
    cur.clear()
    S(box('rim', (0, 0, -0.39), (COLS * T + 0.16, ROWS * T + 0.16, 0.1), bevel=0.05, bseg=3), 'baseDark')
    parts.append(finish('rim'))
    for o in lib.values():
        bpy.data.objects.remove(o)
    kit = join(parts, 'kitchen')
    print('kitchen tris', tri_count(kit), 'verts', len(kit.data.vertices))
    t0 = time.time(); bake_ao(kit, samples=96); print('bake s', round(time.time() - t0, 1))
    kit['group'] = 'kitchen'
    export([kit], OUT + '/kitchen.glb')
    json.dump(dict(T=T, CH=CH, layout=[''.join('.' if ch == '.' else ch for ch in row) for row in LAYOUT], kinds=KIND,
                   stations=stations, slots=SLOTS, venues={k: dict(name=v['name'], bg=v['bg'], light=v['light'], pal=v['pal']) for k, v in VENUES.items()}),
              open(OUT + '/kitchen.json', 'w'), ensure_ascii=False)
    print('SIZE', os.path.getsize(OUT + '/kitchen.glb'), os.path.getsize(OUT + '/kit.glb'))
