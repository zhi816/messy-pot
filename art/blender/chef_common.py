"""Shared body plan, face tools, mesh finishing and GLB writing for the second-generation chefs.

Contract kept from chef.glb: groups body/head/eyes/armL/armR/legL/legR with the same pivots, every node carries
extras group/cat/var/slot, so tap-to-walk and dress-up code keep working.
New: extras.slot2 + COLOR_0 = (AO, mix, 0): colour = mix(palette[slot], palette[slot2], mix) shaded by AO.
"""
import json, math, struct
from dataclasses import dataclass, field
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import sdf
from sdf import V, unit, smin, smax, smoothstep

# ---------- proportions (metres, Z up, faces -Y); pivots are identical to chef.glb ----------
SHOULDER = (0.135, 0.0, 0.335)
HIP = (0.068, 0.0, 0.125)
EYE_Z = 0.556
PIVOTS = {'body': (0, 0, 0), 'head': (0, 0, 0.36), 'eyes': (0, -0.24, EYE_Z),
          'armL': SHOULDER, 'armR': (-SHOULDER[0], 0, SHOULDER[2]), 'legL': HIP, 'legR': (-HIP[0], 0, HIP[2])}


def skull(P):
    """the one head mould every chef shares: round crown, full low cheeks"""
    top = sdf.ellipsoid(P, (0, 0.004, 0.612), (0.272, 0.254, 0.236))
    jaw = sdf.ellipsoid(P, (0, -0.016, 0.525), (0.258, 0.226, 0.158))
    return smin(top, jaw, 0.09)


def hatline(P):
    """height of the plane where every hat takes over: higher at the brow, lower at the nape"""
    return 0.722 - 0.13 * (P[:, 1] + 0.25)


HAIR_T = 0.030          # hair thickness pressed under a hat
HAT_GAP = 0.0015


def envelope(P):
    """outside of any hair under any hat. Hats are carved with this, hair is pressed into it, so hair can never
    come out through a hat, whichever pair the player picks."""
    return skull(P) - HAIR_T


def press_hair(d, P):
    room = np.maximum(hatline(P) - P[:, 2], 0) * 1.6
    return smax(d, envelope(P) - room, 0.012)


@dataclass
class Part:
    name: str
    group: str
    cat: str
    var: str
    slot: str
    v: np.ndarray
    f: np.ndarray
    n: np.ndarray
    slot2: str = ''
    mix: np.ndarray = None
    ao: np.ndarray = None

    def __post_init__(self):
        if self.mix is None:
            self.mix = np.zeros(len(self.v))
        self.mix = np.clip(self.mix, 0, 1)
        self.ao = np.ones(len(self.v))


# ------------------------------------------------------------------ mesh finishing
def to_bpy(v, f, name='tmp'):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(int(i) for i in q) for q in f])
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def from_bpy(o):
    me = o.data
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', v)
    f = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', f)
    return v.reshape(-1, 3), f.reshape(-1, 3)


def drop(v, f, keep_face):
    f = f[keep_face]
    used = np.unique(f)
    remap = np.full(len(v), -1)
    remap[used] = np.arange(len(used))
    return v[used], remap[f]


def decimate(v, f, tris, sym=False, weight=None):
    """collapse to a triangle budget. weight(points)->0..1 marks places that must keep detail"""
    o = to_bpy(v, f)
    n = sum(len(q) - 2 for q in f) if isinstance(f, list) else len(f) * (f.shape[1] - 2)
    m = o.modifiers.new('d', 'DECIMATE')
    m.ratio = min(1.0, tris / n)
    m.use_collapse_triangulate = True
    if sym:
        m.use_symmetry = True
        m.symmetry_axis = 'X'
    if weight is not None:
        g = o.vertex_groups.new(name='w')
        w = np.clip(weight(v), 0, 1)
        for lv in np.unique(np.round(w, 2)):
            g.add([int(i) for i in np.where(np.round(w, 2) == lv)[0]], float(1 - lv), 'REPLACE')
        m.vertex_group = 'w'
        m.vertex_group_factor = 1.0
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o2 = bpy.data.objects.new('r', me)
    out = from_bpy(o2)
    for x in (o, o2):
        d = x.data
        bpy.data.objects.remove(x)
        bpy.data.meshes.remove(d)
    return out


def soft_under(n, k=0.12):
    """light wraps under skin and cloth like soft vinyl: normals that point down are eased towards the horizon"""
    m = n.copy()
    m[:, 2] = np.where(m[:, 2] < 0, m[:, 2] * k, m[:, 2])
    return unit(m)


RES = 1.0       # 1 = final quality, 2 = quick look


def sculpt(name, group, cat, var, slot, f, lo, hi, tris, h=0.0025, cut=None, sym=False, weight=None, slot2='', mix=None, soft=6e-4):
    """formula -> mesh -> triangle budget -> pulled back onto the formula, with exact normals.
    cut(points) True = never visible, faces removed. mix(points, normals) -> 0..1 blend towards slot2"""
    v, q = sdf.mesh(f, lo, hi, h * RES)
    if len(v) == 0:
        raise RuntimeError('empty sculpt ' + name)
    if cut is not None:
        hid = cut(v)
        v, q = drop(v, q, ~hid[q].all(1))
    v, t = decimate(v, q, tris, sym, weight)
    v = sdf.project(f, v, 3, 0.003)
    n = unit(sdf.grad(f, v, soft))
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    fn = np.cross(b - a, c - a)
    ok = np.linalg.norm(fn, axis=1) > 1e-10
    t = t[ok]
    p = Part(name, group, cat, var, slot, v, t, n, slot2, None if mix is None else mix(v, n))
    return p


def cached(fn, *a):
    """reuse a finished piece while its formula and the shared tools are unchanged (out/cache)"""
    import hashlib, inspect, os, pickle
    here = os.path.dirname(os.path.abspath(__file__))
    key = hashlib.sha1(repr((fn.__module__, fn.__name__, a, RES)).encode())
    for m in ('sdf.py', 'chef_common.py', 'chef_face.py', 'chef_body.py', 'doll.py', 'doll_body.py', 'doll_head.py'):
        key.update(open(os.path.join(here, m), 'rb').read())
    key.update(inspect.getsource(inspect.getmodule(fn) if getattr(fn, 'whole_module', False) else fn).encode())
    for d in getattr(fn, 'uses', ()):
        key.update((inspect.getsource(d) if callable(d) else repr(d)).encode())
    p = os.path.join(here, 'out', 'cache', f'{fn.__name__}-{key.hexdigest()[:16]}.pkl')
    if os.path.exists(p):
        return pickle.load(open(p, 'rb'))
    r = fn(*a)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    pickle.dump(r, open(p, 'wb'))
    return r


def uses(*deps):
    """what a piece depends on besides its own source"""
    def mark(fn):
        fn.uses = deps
        return fn
    return mark


def mirror(p, name, group):
    s = np.array([-1, 1, 1])
    q = Part(name, group, p.cat, p.var, p.slot, p.v * s, p.f[:, ::-1].copy(), p.n * s, p.slot2, p.mix.copy())
    return q


def merge(name, parts):
    b, vs, fs, ns, ms = 0, [], [], [], []
    for p in parts:
        vs.append(p.v); ns.append(p.n); ms.append(p.mix); fs.append(p.f + b)
        b += len(p.v)
    a = parts[0]
    return Part(name, a.group, a.cat, a.var, a.slot, np.vstack(vs), np.vstack(fs), np.vstack(ns), a.slot2, np.concatenate(ms))


def moved(p, T, R=None):
    """rigid copy: rotate by R (columns = new axes) then translate"""
    v = p.v if R is None else p.v @ np.asarray(R).T
    n = p.n if R is None else p.n @ np.asarray(R).T
    return Part(p.name, p.group, p.cat, p.var, p.slot, v + np.asarray(T), p.f, n, p.slot2, p.mix.copy())


# ------------------------------------------------------------------ crisp painted shapes (eyes, mouth, inlays)
def ray_poly(center, poly, dirs):
    """distance from center to the polygon border along each direction"""
    a, b = poly, np.roll(poly, -1, 0)
    e = b - a
    out = np.full(len(dirs), 1e9)
    for i, d in enumerate(dirs):
        den = d[0] * e[:, 1] - d[1] * e[:, 0]
        w = a - center
        with np.errstate(divide='ignore', invalid='ignore'):
            t = (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0]) / den
            u = (w[:, 0] * d[1] - w[:, 1] * d[0]) / den
        ok = (np.abs(den) > 1e-12) & (t > 0) & (u >= -1e-9) & (u <= 1 + 1e-9)
        if ok.any():
            out[i] = t[ok].min()
    return out


def disc_patch(center, radius_fn, place, rings=(0, .4, .7, .9, 1), seg=48, lift=0.0, mix=None):
    """fill a star-shaped outline with clean rings and lay it on a surface.
    radius_fn(dirs)->radius; place(uv, lift)->(points, normals); mix(uv, ring)->0..1"""
    center = np.asarray(center, float)
    ang = np.arange(seg) / seg * math.tau
    dirs = np.stack([np.cos(ang), np.sin(ang)], 1)
    R = radius_fn(dirs)
    uv, rr = [center[None]], [np.zeros(1)]
    for r in rings[1:]:
        uv.append(center + dirs * (R * r)[:, None])
        rr.append(np.full(seg, r))
    uv, rr = np.vstack(uv), np.concatenate(rr)
    f = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
    for k in range(len(rings) - 2):
        a, b = 1 + k * seg, 1 + (k + 1) * seg
        for i in range(seg):
            j = (i + 1) % seg
            f += [(a + i, b + i, b + j), (a + i, b + j, a + j)]
    v, n = place(uv, lift)
    f = np.array(f)
    fn = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])
    if fn @ n[0] < 0:
        f = f[:, ::-1]
    return v, f, n, (np.zeros(len(v)) if mix is None else mix(uv, rr))


def sweep(pts, nrm, half_w, half_t, seg=8, closed=False, span=0, cap=1.0):
    """a flattened tube along a curve that already lies on a surface. The cross-section is built from the surface
    normal at each point and never projected again, so thin lines keep an even width (face_arc did not).
    span = degrees either side of the normal: leaves out the back of belts and cuffs, which lies inside the cloth"""
    c = np.asarray(pts, float)
    m = len(c)
    T = np.roll(c, -1, 0) - np.roll(c, 1, 0) if closed else np.gradient(c, axis=0)
    T = unit(T)
    N = unit(nrm)
    N = unit(N - (N * T).sum(1, keepdims=True) * T)
    B = np.cross(T, N)
    w, h = np.broadcast_to(half_w, m), np.broadcast_to(half_t, m)
    a = np.radians(np.linspace(90 - span, 90 + span, seg + 1)) if span else np.arange(seg) / seg * math.tau
    ca, sa = np.cos(a), np.sin(a)
    v = c[:, None] + B[:, None] * (w[:, None] * ca)[..., None] + N[:, None] * (h[:, None] * sa)[..., None]
    n = B[:, None] * (ca / np.maximum(w, 1e-5)[:, None])[..., None] + N[:, None] * (sa / np.maximum(h, 1e-5)[:, None])[..., None]
    v, n = v.reshape(-1, 3), unit(n.reshape(-1, 3))
    f, W = [], len(a)
    for i in range(m if closed else m - 1):
        p, q = i * W, ((i + 1) % m) * W
        for j in range(seg):
            k = (j + 1) % W
            f += [(p + j, p + k, q + k), (p + j, q + k, q + j)]
    if not closed:
        for i, sgn in ((0, -1), (m - 1, 1)):
            v = np.vstack([v, c[i] + T[i] * sgn * min(w[i], h[i]) * cap])
            n = np.vstack([n, T[i] * sgn])
            for j in range(seg):
                k = (j + 1) % W
                f.append((len(v) - 1, i * W + j, i * W + k) if sgn > 0 else (len(v) - 1, i * W + k, i * W + j))
    f = np.array(f)
    # outward winding
    i = len(f) // 2
    fn = np.cross(v[f[i, 1]] - v[f[i, 0]], v[f[i, 2]] - v[f[i, 0]])
    if fn @ n[f[i, 0]] < 0:
        f = f[:, ::-1]
    return v, f, n


def ball(c, r, seg=16, ring=10, R=None):
    """ellipsoid mesh with exact normals"""
    vs, ns = [], []
    r = np.asarray(r if np.ndim(r) else (r, r, r), float)
    for i in range(ring + 1):
        th = math.pi * i / ring
        for j in range(seg if 0 < i < ring else 1):
            a = math.tau * j / seg
            d = np.array([math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)])
            vs.append(d * r); ns.append(d / r)
    f = []
    idx = lambda i, j: 0 if i == 0 else (1 + (ring - 1) * seg if i == ring else 1 + (i - 1) * seg + j % seg)
    for i in range(ring):
        for j in range(seg):
            a, b, c_, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            if i > 0:
                f.append((a, b, d))
            if i < ring - 1:
                f.append((d, b, c_) if i > 0 else (a, b, c_))
    f = np.array(f)
    # rows between poles need both triangles; pole rows one
    v, n = np.array(vs), unit(np.array(ns))
    if R is not None:
        v, n = v @ np.asarray(R).T, n @ np.asarray(R).T
    return v + np.asarray(c), f, n


# ------------------------------------------------------------------ ambient occlusion
def _dirs(n):
    i = np.arange(n) + 0.5
    r, a = np.sqrt(i / n), math.pi * (1 + 5 ** 0.5) * i
    return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], 1)


def bake_ao(parts, targets, rays=96, dist=0.30):
    """occlusion of `targets` by everything in `parts` (the dressed character), stored per vertex"""
    V_, F_, b = [], [], 0
    for p in parts:
        V_.append(p.v); F_.append(p.f + b); b += len(p.v)
    tree = BVHTree.FromPolygons(np.vstack(V_).tolist(), np.vstack(F_).tolist())
    D = _dirs(rays)
    for p in targets:
        ao = np.empty(len(p.v))
        up = np.where(np.abs(p.n[:, 2:3]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]])
        X = unit(np.cross(up, p.n))
        Y = np.cross(p.n, X)
        for i in range(len(p.v)):
            o = Vector(p.v[i] + p.n[i] * 0.0012)
            W = D[:, :1] * X[i] + D[:, 1:2] * Y[i] + D[:, 2:] * p.n[i]
            s = 0.0
            for d in W:
                h = tree.ray_cast(o, Vector(d), dist)[3]
                if h is not None:
                    s += 1 - (h / dist) ** 0.7
            ao[i] = 1 - s / rays
        # even out the ray noise across neighbours
        e = np.vstack([p.f[:, [0, 1]], p.f[:, [1, 2]], p.f[:, [2, 0]]])
        _, ids = np.unique(np.round(p.v, 6), axis=0, return_inverse=True)
        ids = ids.ravel()
        k = ids.max() + 1
        cnt = np.maximum(np.bincount(ids, minlength=k), 1)
        a = np.bincount(ids, ao, k) / cnt
        for _ in range(3):
            i, j = ids[e[:, 0]], ids[e[:, 1]]
            w = np.maximum(np.bincount(i, minlength=k) + np.bincount(j, minlength=k), 1)
            a = .45 * a + .55 * (np.bincount(i, a[j], k) + np.bincount(j, a[i], k)) / w
        ao = a[ids]
        p.ao = ao if not p.name.startswith('eyes_') else np.full(len(ao), 0.97)      # the lid shade on the white is painted


# ------------------------------------------------------------------ GLB
def write_glb(path, parts, extra=None):
    """plain glTF binary: one node per part at its pivot, POSITION/NORMAL/COLOR_0, extras for the game"""
    buf, views, acc, meshes, nodes = bytearray(), [], [], [], []

    def add(a, target, ctype, typ, mm=False, norm=False):
        while len(buf) % 4:
            buf.append(0)
        views.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes, target=target))
        buf.extend(a.tobytes())
        d = dict(bufferView=len(views) - 1, componentType=ctype, count=len(a) if typ != 'SCALAR' else a.size, type=typ)
        if mm:
            d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        if norm:
            d['normalized'] = True
        acc.append(d)
        return len(acc) - 1

    yup = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype(np.float32)
    for p in parts:
        piv = np.array(getattr(p, 'pivot', PIVOTS[p.group]), float)
        col = np.stack([p.ao, p.mix, p.mix * 0, p.mix * 0 + 1], 1) if getattr(p, 'color', None) is None else p.color if p.color.shape[1] == 4 else np.c_[p.color, np.ones(len(p.v))]
        col = np.round(np.clip(col, 0, 1) * 255).astype(np.uint8)
        at = dict(POSITION=add(yup(p.v - piv), 34962, 5126, 'VEC3', mm=True), NORMAL=add(yup(unit(p.n)), 34962, 5126, 'VEC3'),
                  COLOR_0=add(col, 34962, 5121, 'VEC4', norm=True))
        meshes.append(dict(name=p.name, primitives=[dict(attributes=at, indices=add(p.f.astype(np.uint32).ravel(), 34963, 5125, 'SCALAR'))]))
        ex = getattr(p, 'extras', None) or dict(group=p.group, cat=p.cat, var=p.var, slot=p.slot)
        if p.slot2:
            ex['slot2'] = p.slot2
        nodes.append(dict(name=p.name, mesh=len(meshes) - 1, translation=[piv[0], piv[2], -piv[1]], extras=ex))
    g = dict(asset=dict(version='2.0', generator='messy-pot chefs.py'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))],
             nodes=nodes, meshes=meshes, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))])
    js = json.dumps(g).encode()
    js += b' ' * (-len(js) % 4)
    buf.extend(b'\0' * (-len(buf) % 4))
    with open(path, 'wb') as fh:
        fh.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf)))
        fh.write(struct.pack('<II', len(js), 0x4E4F534A) + js)
        fh.write(struct.pack('<II', len(buf), 0x004E4942) + bytes(buf))
