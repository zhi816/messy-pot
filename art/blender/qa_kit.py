"""Check out/kit.glb: rays from the directions the game camera can see must never hit the inside of a surface, pieces must keep to
their tile, stand on the floor and stay within the triangle budget.  python3 qa_kit.py [out/kit.glb]   exit code 1 = something is wrong"""
import json, math, sys, os
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out', 'kit.glb')
info = json.load(open(os.path.splitext(src)[0] + '.json'))['pieces']
BUDGET = 4600          # triangles of the most detailed piece
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
LIT = .26              # COLOR_0.r of a surface nothing shades (kit.py: OPEN)
bad = 0
for o in sorted((o for o in bpy.context.scene.objects if o.type == 'MESH'), key=lambda o: o.name):
    name = o.get('piece', o.name)
    M = o.matrix_world
    v = [M @ p.co for p in o.data.vertices]
    f = [tuple(p.vertices) for p in o.data.polygons]
    tree = BVHTree.FromPolygons(v, f)
    P = np.array(v); lo, hi = P.min(0), P.max(0); c = Vector((lo + hi) / 2); r = np.linalg.norm(hi - lo) / 2
    inside = total = 0
    wall = name.startswith('wall') or name.startswith('awning')
    for el in (38, 50, 62):
        for az in ((0,) if wall else range(0, 360, 45)):
            a, e = math.radians(az), math.radians(el)
            d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
            x = Vector((math.cos(a), math.sin(a), 0)); y = d.cross(x)
            for i in np.linspace(-r, r, 61):
                for j in np.linspace(-r, r, 61):
                    hit, n, _, _ = tree.ray_cast(c + x * float(i) + y * float(j) + d * (r + 1), -d)
                    if hit is not None:
                        total += 1; inside += n.dot(d) < -.02
    tris = sum(len(p) - 2 for p in f)
    say = []
    if inside > max(3, total * .0006): say.append(f'{inside} of {total} rays hit an inside')
    if tris > BUDGET: say.append(f'{tris} triangles')
    if name in info and not wall and (np.abs(P[:, :2]).max() > (.375 if name not in ('counter',) else .39) + .045): say.append(f'leaves its tile: {np.abs(P[:, :2]).max():.3f}')
    if lo[2] > .002 and not wall and name not in ('awning',): say.append(f'floats at {lo[2]:.3f}')
    col = o.data.color_attributes[0].data
    a = np.empty(len(col) * 4, np.float32); col.foreach_get('color', a); a = a[::4]
    lit = a.mean() / LIT
    if lit < .19 and name != 'plinth': say.append(f'shading looks unbaked: mean {lit:.2f}')
    bad += bool(say)
    if say or '-v' in sys.argv: print(f'{name:16s} {tris:5d} tris, {inside:3d}/{total} inside, light {lit:.2f}', '; '.join(say))
print('kit QA', 'FAILED: %d pieces' % bad if bad else 'ok')
sys.exit(bool(bad))
