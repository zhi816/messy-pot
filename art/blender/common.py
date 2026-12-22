import bpy, bmesh, math
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj

def smooth(obj, on=True):
    me = obj.data
    me.polygons.foreach_set('use_smooth', [on] * len(me.polygons))
    me.update()

def mesh_from_bm(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))

def sphere(name, loc=(0, 0, 0), r=(1, 1, 1), seg=32, ring=16, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=1.0)
    m = Matrix.Diagonal((r[0], r[1], r[2], 1.0))
    if rot is not None:
        m = rot.to_matrix().to_4x4() @ m
    m = Matrix.Translation(Vector(loc)) @ m
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    o = mesh_from_bm(name, bm)
    smooth(o)
    return o

def capsule(name, a, b, r, seg=20, ring=12):
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r)
    for v in bm.verts:
        if v.co.z > 0:
            v.co.z += L
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bmesh.ops.transform(bm, matrix=Matrix.Translation(a) @ q.to_matrix().to_4x4(), verts=bm.verts)
    o = mesh_from_bm(name, bm)
    smooth(o)
    return o

def cylinder(name, loc, r, h, seg=32, bevel=0.0, bseg=3, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    o = mesh_from_bm(name, bm)
    if bevel > 0:
        bev(o, bevel, bseg)
    smooth(o)
    return o

def box(name, loc, size, bevel=0.0, bseg=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(loc)) @ Matrix.Diagonal((size[0], size[1], size[2], 1)), verts=bm.verts)
    o = mesh_from_bm(name, bm)
    if bevel > 0:
        bev(o, bevel, bseg)
    smooth(o)
    return o

def torus(name, loc, R, r, seg=32, cseg=12, arc=None, rot=None):
    """ring in XY plane; arc=(a0,a1) radians partial ring with round caps"""
    bm = bmesh.new()
    a0, a1 = (0, 2 * math.pi) if arc is None else arc
    full = arc is None
    n = seg
    rings = []
    for i in range(n + (0 if full else 1)):
        t = a0 + (a1 - a0) * i / n
        c = Vector((math.cos(t) * R, math.sin(t) * R, 0))
        rad = Vector((math.cos(t), math.sin(t), 0))
        ring = []
        for j in range(cseg):
            s = 2 * math.pi * j / cseg
            p = c + rad * (math.cos(s) * r) + Vector((0, 0, math.sin(s) * r))
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for i in range(len(rings) - (0 if full else 1)):
        A = rings[i]; B = rings[(i + 1) % len(rings)]
        for j in range(cseg):
            bm.faces.new((A[j], A[(j + 1) % cseg], B[(j + 1) % cseg], B[j]))
    if not full:
        for ring, t in ((rings[0], a0), (rings[-1], a1)):
            c = Vector((math.cos(t) * R, math.sin(t) * R, 0))
            cv = bm.verts.new(c)
            for j in range(cseg):
                try:
                    bm.faces.new((ring[j], ring[(j + 1) % cseg], cv))
                except ValueError:
                    pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = Matrix.Translation(Vector(loc))
    if rot is not None:
        m = m @ rot.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    o = mesh_from_bm(name, bm)
    smooth(o)
    return o

def bev(o, w, seg=3):
    m = o.modifiers.new('bev', 'BEVEL')
    m.width = w
    m.segments = seg
    m.limit_method = 'ANGLE'
    apply_mods(o)

def subsurf(o, lv=1):
    m = o.modifiers.new('ss', 'SUBSURF')
    m.levels = lv
    m.render_levels = lv
    apply_mods(o)

def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(oe)
    old = o.data
    o.modifiers.clear()
    o.data = me
    bpy.data.meshes.remove(old)

def decimate(o, ratio):
    m = o.modifiers.new('dec', 'DECIMATE')
    m.ratio = ratio
    apply_mods(o)

def meta(name, elems, res=0.012, thresh=0.6, true_r=False):
    """elems: list of dict(type='BALL'|'ELLIPSOID'|'CAPSULE', co, r, size=(x,y,z), rot=Quaternion, neg=False, stiff)"""
    mb = bpy.data.metaballs.new(name + '_mb')
    mb.resolution = res
    mb.render_resolution = res
    mb.threshold = thresh
    for e in elems:
        el = mb.elements.new(type=e.get('type', 'BALL'))
        el.co = Vector(e['co'])
        st = e.get('stiff', 2.0)
        k = 1.0 / math.sqrt(max(0.05, 1 - (thresh / st) ** (1 / 3))) if true_r else 1.0
        el.radius = e.get('r', 0.1) * k
        if 'size' in e:
            el.size_x, el.size_y, el.size_z = e['size']
        if 'rot' in e:
            el.rotation = e['rot']
        el.use_negative = e.get('neg', False)
        el.stiffness = e.get('stiff', 2.0)
    mo = link(bpy.data.objects.new(name + '_mbo', mb))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(mo.evaluated_get(dg))
    bpy.data.objects.remove(mo)
    bpy.data.metaballs.remove(mb)
    o = link(bpy.data.objects.new(name, me))
    # clean
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me); bm.free()
    smooth(o)
    return o

def join(objs, name):
    objs = [o for o in objs if o is not None]
    base = objs[0]
    bm = bmesh.new()
    for o in objs:
        me = o.data.copy()
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    for o in objs:
        bpy.data.objects.remove(o)
    o = mesh_from_bm(name, bm)
    smooth(o)
    return o

def bvh(o):
    me = o.data.copy(); me.transform(o.matrix_world)
    bm = bmesh.new(); bm.from_mesh(me)
    t = BVHTree.FromBMesh(bm)
    bm.free(); bpy.data.meshes.remove(me)
    return t

def hit(tree, origin, direction):
    loc, nor, idx, dist = tree.ray_cast(Vector(origin), Vector(direction).normalized())
    return loc, nor

def orient(o, normal, up=Vector((0, 0, 1))):
    """rotate object mesh around its own centroid so local -Y faces normal"""
    pass

def place_on(tree, name, origin, direction, r, flat=0.35, seg=24, ring=12, push=0.0, spin=0.0):
    """flattened ellipsoid decal sitting on surface. r=(rx, rz) in surface tangent plane"""
    loc, nor = hit(tree, origin, direction)
    if loc is None:
        raise RuntimeError('miss ' + name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=1.0)
    # local: x tangent, y = normal (outward = -y), z up
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((r[0], r[0] * flat if len(r) < 3 else r[2], r[1], 1)), verts=bm.verts)
    if spin:
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(spin, 3, 'Y'), verts=bm.verts)
    q = Vector((0, -1, 0)).rotation_difference(nor)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(loc + nor * push) @ q.to_matrix().to_4x4(), verts=bm.verts)
    o = mesh_from_bm(name, bm)
    smooth(o)
    return o, loc, nor

def tag(o, **kw):
    for k, v in kw.items():
        o[k] = v
    return o

def shell_from(src, name, keep, offset=0.01, thick=0.012):
    """copy src surface, keep faces where keep(center, normal) True, offset outward, solidify"""
    me = src.data.copy(); me.transform(src.matrix_world)
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    bm.normal_update()
    dele = [f for f in bm.faces if not keep(f.calc_center_median(), f.normal)]
    bmesh.ops.delete(bm, geom=dele, context='FACES')
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * offset
    o = mesh_from_bm(name, bm)
    m = o.modifiers.new('sol', 'SOLIDIFY')
    m.thickness = thick
    m.offset = 1.0
    m.use_rim = True
    apply_mods(o)
    smooth(o)
    return o

def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)
