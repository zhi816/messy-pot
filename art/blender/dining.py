"""Guest side of the shop: tables and seats, one look per venue. Same clay-toy finish as the v4 dolls and dishes.

    python3 dining.py out/dining.glb      -> dining.glb + dining-lite.glb + dining.json

One mesh per node (`table_<kind>`, `seat_<kind>`), origin on the floor in the middle of its own tiles, front of a seat = -Y (+Z in glTF), where its table stands.
COLOR_0 = (occlusion, palette slot / 63, blend), read like foods.glb. The colours come from dining.json: `palette` first, then `venues[<venue>]` on top.
Every piece is built twice: the light one straight from the same formulas with fewer steps, not simplified afterwards, so edges stay clean.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import sdf
from sdf import V, unit, smoothstep
from chef_body import grid, normals, curve
from chef_common import Part, bake_ao, write_glb, sweep
from foods import seen

T = .75                 # one tile
TOP = .40               # where a plate stands (the game's topHeight for tables)
SEAT = .205             # height of a cushion

PAL = dict(wood='#b8956e', woodDark='#836650', woodPale='#d9bd97', panel='#f6ebd9', plaster='#f1ecdc', plasterDeep='#d3cdb8', panelWarm='#e6cfae', check='#9dac95', checkDark='#889a82', fabric='#8b9c86', fabricDeep='#5d705c', piping='#f6e8cf',
           metal='#cfc4b2', metalDark='#a5967f', chipA='#8399a8', chipB='#b98a62', chipC='#8fa086', chipD='#d9b98a', cushion='#8fa5b3', cushionDeep='#637b8c', leaf='#7f9f6c', leafDark='#58794f', paint='#f3e4c9', paintDeep='#d9bd93',
           door='#8b9c86', doorDark='#6c7f68', glass='#c9dbe0', glassDeep='#9db8c2', shine='#eef4f2', brass='#d2ac62', brassDark='#a27c3c', outside='#dfeaea', outsideDeep='#f0dfc2', street='#dcc7a6', hedge='#a9bd98', hedgeDark='#8aa37b',
           roof='#7f91a0', roofDark='#5d6f7e', mat='#a7937a', lantern='#f8e6c2', lanternDeep='#e3b777', crust='#d59c58', crustDark='#a86c35', cheese='#f4cf7c', sauceRed='#c9553c', glow='#ffd894', glowEnd='#000000',
           straw='#e2c78f', strawDeep='#a9854f', tileA='#c9cdc6', tileB='#a5af9f', grout='#868f80', plank='#bf9f7c', plankDeep='#ab8864', plankGap='#8a6d50', sill='#86654a', sillDeep='#5d4633')
SLOTS = list(PAL)
BLEND = dict(wood='woodDark', woodDark='woodDark', woodPale='wood', panel='panelWarm', plaster='plasterDeep', check='checkDark', fabric='fabricDeep', piping='panelWarm', metal='metalDark', cushion='cushionDeep', leaf='leafDark', paint='paintDeep',
             door='doorDark', glass='glassDeep', brass='brassDark', outside='outsideDeep', hedge='hedgeDark', roof='roofDark', lantern='lanternDeep', crust='crustDark', glow='glowEnd', straw='strawDeep', tileA='tileB', tileB='grout', plank='plankDeep', sill='sillDeep')
GLOSS = dict(plaster=.15, plasterDeep=.12, wood=.34, woodDark=.26, woodPale=.36, panel=.50, panelWarm=.42, check=.50, checkDark=.45, fabric=.10, fabricDeep=.05, piping=.25, metal=.70, metalDark=.55, chipA=.5, chipB=.5, chipC=.5, chipD=.5,
             cushion=.12, cushionDeep=.06, leaf=.30, leafDark=.20, paint=.45, paintDeep=.35,
             door=.40, doorDark=.34, glass=.85, glassDeep=.80, shine=.80, brass=.85, brassDark=.70, roof=.45, roofDark=.35, mat=.05, lantern=.30, lanternDeep=.25, crust=.30, crustDark=.25, cheese=.55, sauceRed=.60, straw=.08, strawDeep=.05, tileA=.45, tileB=.42, grout=.05, plank=.28, plankDeep=.25, plankGap=.05, sill=.35, sillDeep=.30)
VENUES = {'corner-pizza': {},
          'alley-diner': dict(tileA='#cad3d6', tileB='#a3b5be', grout='#81929b', plank='#a98869', plankDeep='#967455', plankGap='#7b5f46', sill='#755840', sillDeep='#523d2c'),
          'bay-buffet': dict(wood='#c8b08e', woodDark='#a08a70', woodPale='#cfb48e', check='#8fa9b8', checkDark='#7893a3', fabric='#86a0b0', fabricDeep='#5b7788', door='#82a3b5', doorDark='#5f8296',
                              tileA='#ced6d8', tileB='#a4bac3', grout='#839ba4', plank='#cdbda5', plankDeep='#bcaa8d', plankGap='#998870', sill='#a18a6c', sillDeep='#776347')}

LIGHT = [False]
Q = lambda fine, light: light if LIGHT[0] else fine


def P_(slot, v, f, n, mix=None):
    v, f = np.asarray(v, float), np.asarray(f)
    return Part(slot, 'body', 'dining', 'dining', slot, v, f, unit(n), BLEND.get(slot, ''), None if mix is None else np.clip(np.broadcast_to(mix, len(v)), 0, 1).astype(float))


def move(parts, R=np.eye(3), t=(0, 0, 0)):
    R = np.asarray(R)
    return [Part(p.name, p.group, p.cat, p.var, p.slot, p.v @ R.T + V(*t), p.f, p.n @ R.T, p.slot2, p.mix.copy()) for p in parts]


def turn(a):
    return sdf.rot((0, 0, 1), a)


# ------------------------------------------------------------------ building blocks: exact normals, so few triangles still look round
def skin(slot, G, N, mix=None, loop=True):
    """rows of rings (K, M, 3) with their normals"""
    G, N = np.asarray(G, float), np.asarray(N, float)
    K, M = G.shape[:2]
    v, n = G.reshape(-1, 3), N.reshape(-1, 3)
    f = [t for k in range(K - 1) for i in range(M if loop else M - 1) for j in ((i + 1) % M,) for t in ((k * M + i, k * M + M + i, k * M + M + j), (k * M + i, k * M + M + j, k * M + j))]
    f = np.array(f)
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    f, c = f[np.linalg.norm(c, axis=1) > 1e-9], c[np.linalg.norm(c, axis=1) > 1e-9]
    if (c * n[f].mean(1)).sum() < 0:
        f = f[:, ::-1]
    return P_(slot, v, f, n, mix(v) if callable(mix) else mix)


def cap(slot, p, n=(0, 0, 1), mix=None, centre=None):
    """a flat (or, with a centre, slightly domed) lid over one ring"""
    p, n = np.asarray(p, float), V(*n)
    keep = np.linalg.norm(p - np.roll(p, 1, 0), axis=1) > 1e-6
    p = p[keep]
    f = [(0, i, i + 1) for i in range(1, len(p) - 1)] if centre is None else [(len(p), i, (i + 1) % len(p)) for i in range(len(p))]
    v = p if centre is None else np.vstack([p, centre])
    f = np.array(f)
    if np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]).sum(0) @ n < 0:
        f = f[:, ::-1]
    return P_(slot, v, f, np.repeat(n[None], len(v), 0), mix(v) if callable(mix) else mix)


def rect(w, d, r, k=None, at=(0, 0)):
    """outline of a rounded rectangle; call it with an inset"""
    k = k or Q(7, 2)
    a = np.concatenate([np.linspace(q * 90, q * 90 + 90, k + 1) for q in range(4)])
    s = np.repeat(np.array([(1, 1), (-1, 1), (-1, -1), (1, -1)], float), k + 1, 0)
    dr = np.stack([np.cos(np.radians(a)), np.sin(np.radians(a))], 1)

    def O(i=0.0):
        c = s * (np.array([w / 2, d / 2]) - r - max(i - r, 0))
        return c + dr * max(r - i, 0) + np.array(at), dr
    return O


def disc(r, m=None, at=(0, 0), wave=0.0, waves=0):
    m = m or Q(48, 16)
    a = np.arange(m) / m * math.tau + math.pi / m
    dr = np.stack([np.cos(a), np.sin(a)], 1)
    return lambda i=0.0: (dr * (r - i) * (1 + wave * np.cos(a * waves))[:, None] + np.array(at), dr)


def solid(slot, O, rows, mix=None):
    """an outline carried through rows of (inset, height, how much the normal points out, up)"""
    G, N = [], []
    for i, z, a, b in rows:
        p, d = O(i)
        G.append(np.c_[p, np.full(len(p), z)]); N.append(np.c_[d * a, np.full(len(p), b)])
    return skin(slot, G, N, mix)


def bevel(z, r, k=None, up=1, side=0.0):
    """a rolled edge that ends in the flat of the top (up=1) or underside (up=-1)"""
    k = k or Q(3, 1)
    t = np.linspace(0, math.pi / 2, k + 1)
    q = [(side + r * (1 - math.sin(x)), z - up * r * (1 - math.cos(x)), math.sin(x), up * math.cos(x)) for x in t]
    return q if up > 0 else q[::-1]


def slab(slot, O, z0, z1, rt, rb=None, mix=None, top=True, slot_top=None, under=False):
    """a board: rolled edge above and below"""
    rows = bevel(z1, rt) + (bevel(z0, rb, up=-1) if rb else [(0, z0, 1, 0)])
    out = [solid(slot, O, rows, mix)]
    if top:
        out.append(cap(slot_top or slot, np.c_[O(rt)[0], np.full(len(O(rt)[0]), z1)], mix=mix))
    if under:
        out.append(cap(slot, np.c_[O(rb or 0)[0], np.full(len(O(0)[0]), z0)], (0, 0, -1), mix))
    return out


def lathe(slot, prof, m=None, O=(0, 0, 0), mix=None, sharp=()):
    """turned part from (radius, height) points; the normals follow the curve, except where it is sharp"""
    p = np.asarray(prof, float)
    m = m or Q(32, 8)
    a = np.arange(m) / m * math.tau + math.pi / m
    seg = unit(np.stack([-(p[1:, 1] - p[:-1, 1]), p[1:, 0] - p[:-1, 0]], 1))
    rows, nrm = [], []
    for i in range(len(p)):
        s = [seg[j] for j in (i - 1, i) if 0 <= j < len(seg)]
        for q in (s if i in sharp else [unit(np.sum(s, 0)[None])[0]]):
            rows.append(p[i]); nrm.append(q)
    G = [np.stack([np.cos(a) * r, np.sin(a) * r, np.full(m, z)], 1) + V(*O) for r, z in rows]
    N = [np.stack([np.cos(a) * -q[0] * np.sign(1), np.sin(a) * -q[0], np.full(m, -q[1])], 1) * -1 for q in nrm]
    return skin(slot, G, N, mix)


def post(slot, a, b, ra, rb, m=None, mix=None, k=None):
    """a straight round leg"""
    a, b = V(*a), V(*b)
    t = np.linspace(0, 1, k or Q(5, 2))[:, None]
    d = unit((b - a)[None])[0]
    v, f, n = sweep(a + (b - a) * t, np.repeat(V(d[1], -d[0], .01)[None] + V(.01, .02, 0), len(t), 0), ra + (rb - ra) * t[:, 0], ra + (rb - ra) * t[:, 0], m or Q(12, 4), cap=.0)
    return P_(slot, v, f, n, mix(v) if callable(mix) else mix)


def rope(slot, pts, up, r, m=None, closed=True, mix=None):
    v, f, n = sweep(pts, up, r, r, m or Q(8, 4), closed)
    return P_(slot, v, f, n, mix)


# ------------------------------------------------------------------ corner pizza shop: shell sofa and a checked table
def seat_booth():
    """one person sofa: a padded wall in fat channels that wraps the sitter, a loose cushion with cream piping"""
    a, yf, yb, R, th = .300, -.235, .300, .165, .052
    ll = [yb - R - yf, math.pi / 2 * R, 2 * (a - R), math.pi / 2 * R, yb - R - yf]
    L, C = sum(ll), 9

    def path(s):
        q = np.clip(s, 0, L)
        p, n = np.zeros((len(q), 2)), np.zeros((len(q), 2))
        e = np.cumsum([0] + ll)
        for i, x in enumerate(q):
            if x <= e[1]: p[i], n[i] = (-a, yf + x), (-1, 0)
            elif x <= e[2]: b = (x - e[1]) / R; p[i], n[i] = (-a + R - R * math.cos(b), yb - R + R * math.sin(b)), (-math.cos(b), math.sin(b))
            elif x <= e[3]: p[i], n[i] = (-a + R + x - e[2], yb), (0, 1)
            elif x <= e[4]: b = (x - e[3]) / R; p[i], n[i] = (a - R + R * math.sin(b), yb - R + R * math.cos(b)), (math.sin(b), math.cos(b))
            else: p[i], n[i] = (a, yb - R - (x - e[4])), (1, 0)
        return p, n
    E = .055
    per = Q(8, 2)
    s = np.linspace(0, L, C * per + 1)
    ends = Q([0, .0008, .003, .008, .016, .028, .042], [0, .012])
    s = np.unique(np.round(np.r_[s, ends, L - np.array(ends)], 5)); s[0], s[-1] = 0, L
    p, n = path(s)
    x = (s / L * C) % 1
    x[np.abs(s / L * C - np.round(s / L * C)) < 1e-3] = 0
    e = np.minimum(s, L - s)
    k = np.sqrt(np.clip(1 - (1 - np.minimum(e / E, 1)) ** 2, 0, 1))              # the arms end in a round nose
    puff = .024 * np.sqrt(np.clip(1 - (2 * x - 1) ** 2, 0, 1)) * k
    H = .345 + .130 * smoothstep(-.10, .24, p[:, 1]) - .040 * (1 - k)
    groove = np.exp(-(np.minimum(x, 1 - x) / .10) ** 2) * smoothstep(0, .09, e)
    r = .046
    rows = [(-1, .045, None), (-1, .200, None), (-1, 0, 'in')] + [(None, t, 'arc') for t in Q(np.linspace(20, 160, 8), (62, 118))] + [(1, 0, 'in'), (.97, .200, None), (.90, .045, None)]
    G, mixs = [], []
    for u, z, how in rows:
        if how == 'arc':
            t = math.radians(z)
            w = np.where(math.cos(t) > 0, th + puff, th)
            off, h = -math.cos(t) * w, H - r + r * math.sin(t) + puff * .35 * math.sin(t)
        else:
            off, h = u * th - (puff if u < 0 else 0), (H - r if how else np.full(len(s), z))
        off = off * k
        G.append(np.c_[p + n * off[:, None], h])
        mixs.append(groove * (.85 if u is None or u < 0 else .25) + (.25 * smoothstep(0, .06, e) if (u or 0) > 0 and not how else 0))
    G = np.stack(G)
    v, f, nn = grid(G.transpose(1, 0, 2), False)
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    ok = np.linalg.norm(c, axis=1) > 1e-9
    if (c * nn[f].mean(1)).sum() < 0:
        f = f[:, ::-1]
    mid = v - np.repeat(np.c_[p, H * .5], len(rows), 0)
    if (nn * mid).sum() < 0:
        nn, f = -nn, f[:, ::-1]
    nn = nn.reshape(len(s), len(rows), 3).copy()
    for i in (0, -1):                                                                               # both sides of the nose share one normal, so no crease
        for j, (_, _, how) in enumerate(rows):
            nn[i, j] = (0, -1, 0) if how != 'arc' else unit(np.array([[0, -1, .45]]))[0]
    nn = nn.reshape(-1, 3)
    out = [P_('fabric', v, f[ok], nn, np.stack(mixs, 1).ravel())]
    O = rect(.530, .500, .110, at=(0, -.030))
    z = SEAT
    out.append(solid('fabric', O, [(.006, z - .062, .8, -.6), (0, z - .040, 1, 0), (.004, z - .022, .95, .3)], mix=lambda v: .55 * smoothstep(z - .030, z - .06, v[:, 2])))
    if LIGHT[0]:                                                                                    # the piping is the rolled edge itself, in cream
        out.append(solid('piping', O, [(.004, z - .022, .9, .45), (.022, z - .012 + .016 * math.sqrt(1 - .89 ** 2), .5, .85)]))
    else:
        q = O(.006)[0]
        out.append(rope('piping', np.c_[q, np.full(len(q), z - .016)], np.repeat(V(0, 0, 1)[None], len(q), 0), .0085))
    t = Q([.012, .030, .060, .110, .170], [.022, .110])
    top = lambda i: z - .012 + .016 * math.sqrt(1 - (1 - min(i, .20) / .20) ** 2)
    rows = [(i, top(i), .55 * (1 - i / t[-1]) ** 1.2, 1) for i in t]
    out.append(solid('fabric', O, rows, 0.0))
    g = O(t[-1])[0]
    out.append(cap('fabric', np.c_[g, np.full(len(g), top(t[-1]))], centre=(0, -.030, z + .004)))
    B = rect(.560, .490, .050, at=(0, -.010))                                                       # box under the cushion
    out.append(solid('fabric', B, [(0, .160, 1, 0), (0, .050, 1, 0)], .55))
    out.append(cap('fabric', np.c_[B(0)[0], np.full(len(B(0)[0]), .160)], mix=.9))
    out.append(solid('woodDark', rect(.600, .540, .130, at=(0, .015)), [(0, .056, 1, 0), (.008, 0, 1, 0)], .3))
    return out


def checks(size, n, z, corner=0.0):
    """every other square of a checked top; the light squares are the board underneath"""
    out, h = [], size / n
    for i in range(n):
        for j in range(n):
            if (i + j) % 2 == 0:
                continue
            x, y = -size / 2 + i * h, -size / 2 + j * h
            q = np.array([(x, y), (x + h, y), (x + h, y + h), (x, y + h)])
            c = (i in (0, n - 1)) and (j in (0, n - 1))
            if c and corner:                                             # follow the round corner of the board
                k = [(0 if i == 0 else 1), (0 if j == 0 else 1)]
                e = {(0, 0): 0, (1, 0): 1, (1, 1): 2, (0, 1): 3}[tuple(k)]
                sx, sy = (1 if i == 0 else -1), (1 if j == 0 else -1)
                ce = q[e] + np.array([sx, sy]) * corner
                a0 = math.atan2(-sy, -sx)
                arc = [ce + corner * np.array([math.cos(a0 + d), math.sin(a0 + d)]) for d in np.linspace(-math.pi / 4, math.pi / 4, Q(7, 3))]
                q = np.vstack([arc if False else q[:e], arc, q[e + 1:]])
                m = q.mean(0); a = np.arctan2(*(q - m).T[::-1]); q = q[np.argsort(a)]
            out.append(cap('check', np.c_[q, np.full(len(q), z)]))
    return out


def pedestal(r=.205, h=.36, slot='woodDark', col='wood'):
    return [lathe(slot, Q([(.090, .046), (.150, .040), (r - .008, .028), (r, .016), (r - .004, 0)], [(.070, .046), (r - .010, .028), (r, 0)]), Q(40, 12)),
            lathe(col, Q([(.150, h), (.095, h - .022), (.060, h - .070), (.050, .170), (.056, .100), (.092, .048), (.110, .043)], [(.140, h), (.054, h - .080), (.050, .120), (.095, .045)]), Q(28, 8), mix=lambda v: .8 * smoothstep(.10, .045, v[:, 2]) + .6 * smoothstep(h - .06, h, v[:, 2]))]


def table_booth():
    """square table for the sofas: thick wooden rim, cream top with soft green checks, one turned leg"""
    O = rect(.690, .690, .110)
    out = slab('wood', O, TOP - .052, TOP, .016, .014, top=False, mix=lambda v: .35 * smoothstep(TOP - .02, TOP - .05, v[:, 2]))
    I = rect(.610, .610, .072)
    q, d = O(.016); w, _ = I(0)
    out.append(skin('wood', [np.c_[q, np.full(len(q), TOP)], np.c_[w, np.full(len(w), TOP)]], np.tile(V(0, 0, 1), (2, len(q), 1))))
    out.append(cap('panel', np.c_[w, np.full(len(w), TOP)]))
    return out + checks(.610, 6, TOP + .0012, .072) + pedestal(h=TOP - .050)


# ------------------------------------------------------------------ alley diner: terrazzo top and cut-out chairs
def chips(r, n, z, seed=3):
    """terrazzo: small uneven stones, none touching"""
    rng = np.random.default_rng(seed)
    out, at = [], []
    for _ in range(4000):
        if len(at) >= n:
            break
        a, d, s = rng.uniform(0, math.tau), r * math.sqrt(rng.uniform(0, 1)), rng.uniform(.008, .024) * Q(1, 1.1)
        p = np.array([math.cos(a), math.sin(a)]) * d
        if d + s > r or any(np.hypot(*(p - q)) < s + t + .006 for q, t in at):
            continue
        at.append((p, s))
        m = Q(6, 4) + int(rng.integers(0, 2))
        b = np.sort((np.arange(m) + rng.uniform(-.28, .28, m)) / m) * math.tau + rng.uniform(0, 6)
        g = p + np.stack([np.cos(b), np.sin(b) * rng.uniform(.6, .95)], 1) * s * rng.uniform(.8, 1.15, (m, 1))
        out.append(cap('chip' + 'ABCD'[len(at) % 4], np.c_[g, np.full(m, z)]))
    return out


def table_round():
    """small round table: terrazzo set in a fat wooden ring, four splayed legs"""
    m = Q(64, 20)
    O = disc(.352, m)
    out = slab('wood', O, TOP - .050, TOP, .018, .014, top=False, mix=lambda v: .35 * smoothstep(TOP - .02, TOP - .05, v[:, 2]))
    I = disc(.312, m)
    q, w = O(.018)[0], I(0)[0]
    out.append(skin('wood', [np.c_[q, np.full(m, TOP)], np.c_[w, np.full(m, TOP)]], np.tile(V(0, 0, 1), (2, m, 1))))
    out.append(cap('panel', np.c_[w, np.full(m, TOP)]))
    out += chips(.302, Q(96, 34), TOP + .0012)
    for a in (45, 135, 225, 315):
        d = V(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
        out.append(post('wood', d * .170 + V(0, 0, TOP - .046), d * .262 + V(0, 0, .006), .030, .021, Q(14, 5), mix=lambda v: .7 * smoothstep(.06, .0, v[:, 2])))
    if not LIGHT[0]:
        out += slab('woodDark', disc(.190, m), TOP - .066, TOP - .049, .004, .004, under=True)
    b = np.arange(Q(40, 8)) / Q(40, 8) * math.tau
    out.append(rope('woodDark', np.stack([np.cos(b) * .226, np.sin(b) * .226, b * 0 + .135], 1), np.repeat(V(0, 0, 1)[None], len(b), 0), .012, Q(8, 3)))
    return out


def polar(poly, a):
    """distance from the origin to a closed outline in the directions a"""
    p = np.asarray(poly, float); q = np.roll(p, -1, 0); r = np.full(len(a), np.nan)
    for i, x in enumerate(a):
        d = np.array([math.cos(x), math.sin(x)])
        e = q - p
        den = d[0] * e[:, 1] - d[1] * e[:, 0]
        with np.errstate(all='ignore'):
            t = (p[:, 0] * e[:, 1] - p[:, 1] * e[:, 0]) / den
            u = (p[:, 0] * d[1] - p[:, 1] * d[0]) / den
        r[i] = np.max(t[(t > 0) & (u >= -1e-6) & (u <= 1 + 1e-6)])
    return r


def backrest(slot, outer, hole, c, y0, z0, bend, lean, th=.030, angles=None):
    """a curved board with a picture cut out of it. outer, hole: outlines (sideways, up) around the point c"""
    a = angles if angles is not None else np.arange(Q(72, 20)) / Q(72, 20) * math.tau
    d = np.stack([np.cos(a), np.sin(a)], 1)
    ro, rh = polar(np.asarray(outer) - c, a)[:, None], polar(np.asarray(hole) - c, a)[:, None]

    def at(q, t):                                    # board coordinates and depth (positive = towards the sitter) -> chair
        u, w = q[:, 0], q[:, 1]
        b = u / bend
        return np.stack([(bend - t) * np.sin(b), y0 + (bend - t) * np.cos(b) - bend + lean * w, z0 + w - lean * t], 1)
    h = th / 2
    if LIGHT[0]:
        rows = [(ro - .004, -h), (ro, h - .006), (ro - .020, h), (rh, h), (rh + .004, -h)]
        flat = [0, 0, 1, 1, 0]
    else:
        R = .011
        q = np.linspace(0, math.pi / 2, 4)
        E = [(R * (1 - math.sin(x)), h - R * (1 - math.cos(x))) for x in q]
        mid = [(ro - R) * w + (rh + R) * (1 - w) for w in (.75, .5, .25)]
        rows = [(ro - i, z) for i, z in E] + [(ro - i, -z) for i, z in E[::-1]] + [(m, -h) for m in mid] + [(rh + i, -z) for i, z in E] + [(rh + i, z) for i, z in E[::-1]] + [(m, h) for m in mid[::-1]]
        rows.append(rows[0])
        flat = [1, 0, 0, 0, 0, 0, 0, -1, -1, -1, -1, -1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1]
    G = np.stack([at(c + d * r, t) for r, t in rows])
    v, f, n = grid(G.transpose(1, 0, 2), True)
    if not LIGHT[0]:                                 # first and last row are the same place: share the normal
        K = len(rows); n = n.reshape(-1, K, 3); m = unit(n[:, 0] + n[:, -1]); n[:, 0] = n[:, -1] = m; n = n.reshape(-1, 3)
    mid = at(c + d * (ro + rh) / 2, 0)
    if (n * (v - np.repeat(mid, len(rows), 0))).sum() < 0:
        n, f = -n, f[:, ::-1]
    n = n.reshape(-1, len(rows), 3).copy()
    for k, (r, t) in enumerate(rows):
        if flat[k]:
            q = c + d * r
            n[:, k] = unit(at(q, t + .001) - at(q, t)) * flat[k]
    return P_(slot, v, f, n.reshape(-1, 3), 0.0)


def ring(p, k=None):
    """soft corners for an outline"""
    p = np.asarray(p, float)
    for _ in range(3):
        q = np.roll(p, -1, 0)
        p = np.stack([p * .75 + q * .25, p * .25 + q * .75], 1).reshape(-1, 2)
    return p


BOWL = [(-.086, .034), (-.079, .042), (.079, .042), (.086, .034), (.080, .004), (.060, -.024), (.036, -.036), (.036, -.050), (-.036, -.050), (-.036, -.036), (-.060, -.024), (-.080, .004)]


SLICE = [(-.082, .040), (-.050, .050), (0, .053), (.050, .050), (.082, .040), (.078, .030), (.012, -.058), (0, -.064), (-.012, -.058), (-.078, .030)]
FISH = [(-.088, .034), (-.070, .036), (-.040, .012), (-.010, .034), (.030, .040), (.066, .024), (.088, .000), (.066, -.024), (.030, -.040), (-.010, -.034), (-.040, -.012), (-.070, -.036), (-.088, -.034), (-.076, .000)]


def chair(O, hole, wood='wood', leg='wood', pad='cushion', angles=None):
    """fat seat, thin cushion, four splayed legs, bent back with the shop's picture cut out of it. O(inset) = outline of the seat"""
    z, r = SEAT, .19
    m = len(O(0)[0])
    out = slab(wood, O, z - .062, z - .020, .012, .012, top=False, mix=lambda v: .4 * smoothstep(z - .04, z - .062, v[:, 2]))
    C = lambda i: O(i + .0075)
    top = lambda i: z - .010 + .014 * math.sqrt(max(1 - (1 - min(i, r) / r) ** 2, 0))
    t = Q([.002, .014, .040, .080, .130], [.010, .080])
    out.append(solid(pad, C, [(.006, z - .026, .9, -.2), (0, z - .016, 1, .15)] + [(i, top(i), .7 * (1 - i / t[-1]) ** 1.5, 1) for i in t], lambda v: .7 * smoothstep(z - .008, z - .024, v[:, 2])))
    g = C(t[-1])[0]
    out.append(cap(pad, np.c_[g, np.full(m, top(t[-1]))], centre=(0, 0, z + .004)))
    for a in (40, 140, 222, 318):
        d = V(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
        out.append(post(leg, d * .150 + V(0, 0, z - .058), d * .205 + V(0, 0, .006), .026, .019, Q(12, 4), mix=lambda v: .7 * smoothstep(.05, .0, v[:, 2])))
    board = ring([(-.172, .150), (-.130, .212), (.130, .212), (.172, .150), (.160, .020), (.100, -.050), (.078, -.098), (-.078, -.098), (-.100, -.050), (-.160, .020)])
    c = np.array([0, .100])
    out.append(backrest(wood, board, np.asarray(hole) + c, c, .185, z + .045, .300, .14, .034, np.radians(angles) if LIGHT[0] else None))
    return out


def seat_round():
    """alley diner: round seat, a bowl in the back"""
    return chair(disc(.205, Q(44, 14)), BOWL, angles=[3, 27, 60, 90, 120, 153, 177, 202, 225, 234, 270, 306, 315, 338])


def seat_square():
    """pizza shop: square seat, a slice of pizza in the back"""
    return chair(rect(.385, .375, .090, Q(9, 2)), SLICE, pad='fabric', angles=[2, 25, 60, 90, 120, 155, 178, 205, 240, 262, 278, 300, 335])


def seat_cafe():
    """seaside buffet: painted chair, a fish in the back"""
    return chair(rect(.390, .375, .130, Q(9, 2)), FISH, 'paint', 'woodPale', 'cushion', angles=[0, 20, 52, 90, 128, 157, 180, 203, 232, 270, 308, 340])


def seat_stool():
    """for the window bar: a fat round cushion on one turned leg"""
    z, m = SEAT, Q(40, 14)
    C = disc(.180, m)
    top = lambda i: z - .012 + .016 * math.sqrt(max(1 - (1 - min(i, .17) / .17) ** 2, 0))
    t = Q([.002, .014, .040, .080, .120], [.012, .080])
    out = [solid('fabric', C, [(.016, z - .062, .8, -.6), (.002, z - .046, 1, -.2), (0, z - .030, 1, .1)] + [(i, top(i), .7 * (1 - i / t[-1]) ** 1.5, 1) for i in t], lambda v: .75 * smoothstep(z - .030, z - .060, v[:, 2]))]
    g = C(t[-1])[0]
    out.append(cap('fabric', np.c_[g, np.full(m, top(t[-1]))], centre=(0, 0, z + .005)))
    out.append(solid('piping', C, Q([(-.0005, z - .040, .8, -.5), (-.005, z - .034, 1, 0), (-.0005, z - .028, .8, .5)], [(-.002, z - .040, 1, -.1), (-.002, z - .028, 1, .3)])))
    out.append(lathe('wood', Q([(.100, z - .058), (.052, z - .074), (.040, z - .100), (.044, .060), (.070, .034), (.120, .026), (.145, .016), (.148, .008), (.144, 0)], [(.090, z - .060), (.040, .090), (.060, .036), (.140, .018), (.146, 0)]), Q(32, 9), mix=lambda v: .7 * smoothstep(.03, .0, v[:, 2])))
    return out


# ------------------------------------------------------------------ the other tables
def legs4(dx, dy, sx, sy, h, slot='wood', r=(.030, .021)):
    return [post(slot, (x * dx, y * dy, h), (x * (dx + sx), y * (dy + sy), .006), *r, Q(14, 5), mix=lambda v: .7 * smoothstep(.06, .0, v[:, 2])) for x in (-1, 1) for y in (-1, 1)]


def fold(p, h, r, drop=0.0):
    """a cloth lying on a table: what reaches past the edge h hangs down, over a small round edge"""
    q = p.copy()
    for k in range(2):
        s = np.abs(p[:, k]) - (h[k] - r)
        a = np.clip(s / r, 0, math.pi / 2)
        over = np.maximum(s - r * math.pi / 2, 0)
        q[:, k] = np.where(s > 0, np.sign(p[:, k]) * (h[k] - r + r * np.sin(a) + over * .10), q[:, k])
        q[:, 2] -= np.where(s > 0, r * (1 - np.cos(a)) + over, 0)
    return q


def cloth(cells, h, z, r, fine=4, light=1):
    """checked cloth. cells = [(corner, side a, side b, slot)]; every square is its own patch, so the colours stay crisp"""
    n, out = Q(fine, light), []
    for o, a, b, slot in cells:
        u = np.arange(n + 1) / n
        g = np.array([[o + a * x + b * y for y in u] for x in u])
        P = fold(np.c_[g.reshape(-1, 2), np.full((n + 1) ** 2, z)], h, r)
        f = []
        for i in range(n):
            for j in range(n):
                k = [i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1]
                w = g.reshape(-1, 2)[k]                                                    # split along the edge of the table, never across it
                bad = any((w[[0, 2], x] - s * h[x]).prod() < -1e-9 for x in (0, 1) for s in (-1, 1))
                f += [(k[0], k[1], k[3]), (k[1], k[2], k[3])] if bad else [(k[0], k[1], k[2]), (k[0], k[2], k[3])]
        f = np.array(f)
        m = g.reshape(-1, 2)[f].mean(1)
        side = np.where(np.abs(m[:, 0]) > h[0], 1 + (m[:, 0] > 0), np.where(np.abs(m[:, 1]) > h[1], 3 + (m[:, 1] > 0), 0))      # lying flat, or hanging on one of four sides
        for q in np.unique(side):
            ids, e = np.unique(f[side == q], return_inverse=True)
            nn = [(0, 0, 1), (-1, 0, .30), (1, 0, .30), (0, -1, .30), (0, 1, .30)][q]
            out.append(P_(slot, P[ids], e.reshape(-1, 3), np.repeat(V(*nn)[None], len(ids), 0), 0.0 if q == 0 else .5 * np.clip((z - P[ids, 2]) / .1, 0, 1)))
    return out


def table_square():
    """pizza shop: wooden table with the checked cloth thrown on cornerwise, points hanging over the edges"""
    h, k, n = .338, 4, 6
    d = h / k
    out = slab('wood', rect(2 * h - .008, 2 * h - .008, .055), TOP - .052, TOP - .004, .014, .012, mix=lambda v: .35 * smoothstep(TOP - .02, TOP - .05, v[:, 2]))
    a, b = np.array([d, d]), np.array([-d, d])
    cells = [(np.array([0, -n * d]) + a * i + b * j, a, b, 'check' if (i + j) % 2 else 'panel') for i in range(n) for j in range(n)]
    out += cloth(cells, (h, h), TOP, .003, 2)
    return out + legs4(.262, .262, .030, .030, TOP - .05)


def table_long():
    """three boards on two trestles, a checked runner down the middle"""
    L, W, w = 2.19, .69, .230
    out = []
    for i in (-1, 0, 1):
        out += slab('wood', rect(L - (0 if i else .0), w - .004, .045, Q(5, 1), at=(0, i * w)), TOP - .050, TOP - .003, .011, .010, mix=lambda v, i=i: .12 * (i == 0) + .35 * smoothstep(TOP - .02, TOP - .05, v[:, 2]))
    s, y, n = L / 20 + .0004, .105, 22
    cells = [(np.array([(i - n / 2) * s, (j - 1) * y]), np.array([s, 0]), np.array([0, y]), 'check' if (i + j) % 2 else 'panel') for i in range(n) for j in range(2)]
    out += cloth(cells, (10 * s, 9.), TOP, .003, 2)
    for x in (-.78, .78):
        out += slab('woodDark', rect(.085, .56, .030, Q(4, 1), at=(x, 0)), .0, .050, .012)
        out += slab('wood', rect(.075, .52, .020, Q(4, 1), at=(x, 0)), TOP - .085, TOP - .046, .006, .008, top=False)
        out += [post('wood', (x, y * .165, TOP - .080), (x, y * .215, .040), .036, .036, Q(14, 5)) for y in (-1, 1)]
    out += slab('wood', rect(1.56, .050, .012, Q(3, 1)), .150, .200, .008, .008, mix=.35)
    return out


def table_bar():
    """window bar: one long top on three turned legs, a band of tiles along both sides"""
    L, W = 3.69, .600
    O, I = rect(L, W, .120, Q(9, 3)), rect(L - .080, W - .080, .082, Q(9, 3))
    out = slab('wood', O, TOP - .054, TOP, .016, .014, top=False, mix=lambda v: .35 * smoothstep(TOP - .02, TOP - .05, v[:, 2]))
    q, w = O(.016)[0], I(0)[0]
    out.append(skin('wood', [np.c_[q, np.full(len(q), TOP)], np.c_[w, np.full(len(w), TOP)]], np.tile(V(0, 0, 1), (2, len(q), 1))))
    out.append(cap('panel', np.c_[w, np.full(len(w), TOP)]))
    n, a, b = 29, .1210, .062
    for s in (-1, 1):
        for i in range(n):                                                                  # two rows of small tiles, like the top of the square table
            x, y = (i - n / 2) * a, s * (W / 2 - .040 - .012) - (b if s > 0 else 0)
            y = y - s * b * (i % 2)
            out.append(cap('check', [(x, y, TOP + .0012), (x + a, y, TOP + .0012), (x + a, y + b, TOP + .0012), (x, y + b, TOP + .0012)]))
    for x in (-1.36, 0, 1.36):
        out += move(pedestal(.190, TOP - .052), t=(x, 0, 0))
    return out


def table_cafe():
    """seaside: four rounded boards on a painted frame"""
    w, out = .1725, []
    for i in range(4):
        out += slab('cushion' if i in (0, 3) else 'woodPale', rect(.690, w - .005, .040, Q(6, 2), at=(0, (i - 1.5) * w)), TOP - .036, TOP, .011, .009, mix=lambda v, i=i: (.0, .10, .25, .0)[i] + .35 * smoothstep(TOP - .015, TOP - .036, v[:, 2]))
    out += slab('cushion', rect(.600, .600, .060, Q(6, 2)), TOP - .088, TOP - .034, .004, .010, top=False, mix=lambda v: .45 * smoothstep(TOP - .05, TOP - .088, v[:, 2]))
    return out + legs4(.235, .235, .045, .045, TOP - .06, 'paint', (.032, .022))


def table_banquet():
    """big round table for a whole group: terrazzo, a turntable in the middle with chopsticks, sauce and a small plant"""
    m = Q(88, 28)
    O, I = disc(.722, m), disc(.668, m)
    out = slab('wood', O, TOP - .056, TOP, .020, .016, top=False, mix=lambda v: .35 * smoothstep(TOP - .02, TOP - .055, v[:, 2]))
    q, w = O(.020)[0], I(0)[0]
    out.append(skin('wood', [np.c_[q, np.full(m, TOP)], np.c_[w, np.full(m, TOP)]], np.tile(V(0, 0, 1), (2, m, 1))))
    out.append(cap('panel', np.c_[w, np.full(m, TOP)]))
    c = chips(.655, Q(300, 74), TOP + .0012, 9)
    out += [p for p in c if np.hypot(*p.v[:, :2].T).min() > .29]
    D = disc(.262, Q(56, 18))                                                               # turntable
    out += slab('wood', D, TOP + .008, TOP + .030, .009, .006, mix=lambda v: .15 + .5 * smoothstep(TOP + .02, TOP + .008, v[:, 2]))
    out.append(solid('metal', D, Q([(.034, TOP + .0306, 0, 1), (.046, TOP + .0306, 0, 1)], [(.030, TOP + .0312, 0, 1), (.048, TOP + .0312, 0, 1)])))
    z = TOP + .030
    out.append(lathe('cushion', Q([(.030, z + .072), (.036, z + .076), (.041, z + .070), (.043, z + .040), (.038, z + .004), (.036, z)], [(.036, z + .074), (.043, z + .040), (.037, z)]), Q(24, 7), (-.075, .040, 0), mix=lambda v: .6 * smoothstep(z + .03, z, v[:, 2])))
    for i, (x, y) in enumerate(((-.010, .006), (.012, .010), (.000, -.014), (.016, -.008))[:Q(4, 3)]):                          # chopsticks
        b = V(-.075 + x * .6, .040 + y * .6, z + .020)
        out.append(post('woodPale' if i % 2 else 'woodDark', b + V(x * 1.9, y * 1.9, .125), b, .0052, .0045, Q(8, 3), k=2))
    out.append(lathe('woodDark', Q([(0, z + .098), (.010, z + .097), (.012, z + .080), (.022, z + .068), (.030, z + .054), (.031, z + .010), (.028, z)], [(0, z + .100), (.012, z + .084), (.031, z + .054), (.030, z)]), Q(20, 6), (.086, .028, 0)))
    out.append(lathe('paint', Q([(.034, z + .046), (.041, z + .046), (.041, z + .038), (.033, z)], [(.041, z + .046), (.033, z)]), Q(24, 7), (.000, -.080, 0)))
    for i in range(Q(9, 5)):                                                                # a tuft of round leaves
        a = i * 2.4; d = V(math.cos(a), math.sin(a), 0); L = .040 + .012 * (i % 3)
        p = V(0, -.080, z + .040); tip = p + d * L * (.55 + .5 * (i % 2)) + V(0, 0, L * (1.25 - .5 * (i % 2)))
        s = np.cross(d, V(0, 0, 1)) * .021
        v = np.array([p, (p + tip) / 2 + s + V(0, 0, .008), tip, (p + tip) / 2 - s + V(0, 0, .008)])
        n_ = unit(np.cross(v[1] - v[0], v[3] - v[0])[None])[0]
        n_ = n_ if n_[2] > 0 else -n_
        f = np.array([(0, 1, 2), (0, 2, 3)]); f = f if np.cross(v[1] - v[0], v[2] - v[0]) @ n_ > 0 else f[:, ::-1]
        out += [P_('leaf', v, f, np.repeat(n_[None], 4, 0), [.6, .2, 0, .2]), P_('leaf', v, f[:, ::-1], np.repeat(-n_[None], 4, 0), .6)]
    out += [lathe('woodDark', Q([(.110, .062), (.260, .052), (.350, .036), (.360, .020), (.355, 0)], [(.090, .062), (.340, .036), (.358, 0)]), Q(56, 14)),
            lathe('wood', Q([(.300, TOP - .052), (.190, TOP - .080), (.120, TOP - .130), (.105, .190), (.120, .110), (.170, .062)], [(.280, TOP - .052), (.110, TOP - .130), (.150, .062)]), Q(40, 10), mix=lambda v: .7 * smoothstep(.12, .05, v[:, 2]) + .5 * smoothstep(TOP - .11, TOP - .05, v[:, 2]))]
    return out


PZ, AL, BAY = 'corner-pizza', 'alley-diner', 'bay-buffet'
PIECES = dict(table_booth=(table_booth, (1, 1), PZ), seat_booth=(seat_booth, (1, 1), PZ), table_square=(table_square, (1, 1), PZ), seat_square=(seat_square, (1, 1), PZ),
              table_round=(table_round, (1, 1), AL), seat_round=(seat_round, (1, 1), AL), table_banquet=(table_banquet, (2, 2), AL),
              table_cafe=(table_cafe, (1, 1), BAY), seat_cafe=(seat_cafe, (1, 1), BAY), table_long=(table_long, (3, 1), PZ), table_bar=(table_bar, (5, 1), PZ), seat_stool=(seat_stool, (1, 1), PZ))
SEATS = {'booth': {PZ: 'seat_booth'}, 'square': {PZ: 'seat_square'}, 'round': {AL: 'seat_round'}, 'cafe': {BAY: 'seat_cafe'}, 'banquet': {AL: 'seat_round', BAY: 'seat_cafe'},
         'long': {PZ: 'seat_square', BAY: 'seat_cafe'}, 'bar': {PZ: 'seat_stool', BAY: 'seat_stool'}}         # which seat stands at which table, per venue
FLAT = ('check', 'chipA', 'chipB', 'chipC', 'chipD', 'glass', 'shine', 'street', 'hedge', 'glow', 'cheese', 'doorDark', 'plasterDeep')


SPOTS = [(a / 7 * .97 + .01, b / 7 * .97 + .01, (7 - a - b) / 7 * .97 + .01) for a in range(8) for b in range(8 - a)]      # where a triangle is tested for being in sight


def bake(ps, tiles):
    w, d = tiles[0] * T, tiles[1] * T
    floor = P_('panel', [(-w, -d, 0), (w, -d, 0), (w, d, 0), (-w, d, 0)], [(0, 1, 2), (0, 2, 3)], np.tile(V(0, 0, 1), (4, 1)))
    bake_ao([p for p in ps if p.slot not in FLAT] + [floor], ps, Q(96, 160), .26)
    v, f, n, col, b = [], [], [], [], 0
    for p in ps:
        ao = np.clip(p.ao, 0, 1)
        if LIGHT[0]:
            ao = .42 + .58 * ao                                     # few points: one dark corner would smear over a whole leg
        v.append(p.v); n.append(p.n); f.append(p.f + b); b += len(p.v)
        col.append(np.stack([ao, np.full(len(p.v), SLOTS.index(p.slot) / 63), p.mix], 1))
    return np.vstack(v), np.vstack(f), np.vstack(n), np.vstack(col)


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'dining.glb')
    only = os.environ.get('DINING')                                 # DINING=table_booth,seat python3 dining.py out/x.glb : a few of them, for a quick look
    full, light, info = [], [], {}
    import doors, floors
    for name, (make, tiles, venue) in {**PIECES, **doors.PIECES, **floors.PIECES}.items():
        if only and not name.startswith(tuple(only.split(','))):
            continue
        for LIGHT[0], dst in ((False, full), (True, light)):
            v, f, n, col = bake(make(), tiles)
            if name.startswith('floor_'):                            # nothing stands on it here; the gaps are dark by colour
                col[:, 0] = 1
            col[np.isin(np.round(col[:, 1] * 63), [SLOTS.index(s) for s in ('glass', 'shine')]), 0] = 1
            if name.endswith(('_glow', '_view')):                    # drawn without light
                col[:, 0] = 1
            elif LIGHT[0]:
                f = f[seen(v, f, low=22, at=SPOTS, block=~np.isin(np.round(col[f[:, 0], 1] * 63), [SLOTS.index(s) for s in FLAT]))]
            ids, g = np.unique(f, return_inverse=True)
            p = Part(name, 'body', 'dining', 'dining', '', v[ids], g.reshape(-1, 3), n[ids])
            p.color, p.extras = col[ids], dict(item=name)
            dst.append(p)
        LIGHT[0] = False
        q = full[-1]
        lo, hi = q.v.min(0), q.v.max(0)
        over = .10 if name.startswith('door_') else 0
        assert '_leaf' in name or name in ('floor_edge', 'floor_corner') or max(abs(lo[0]), hi[0]) <= tiles[0] * T / 2 + over and max(abs(lo[1]), hi[1]) <= tiles[1] * T / 2, (name, 'sticks out of its tiles', lo, hi)
        info[name] = dict(tris=len(q.f), light=len(light[-1].f), size=[round(float(x), 3) for x in hi - lo], floor=round(float(lo[2]), 4), tiles=list(tiles), venue=venue, **({'top': TOP} if name.startswith('table') else {'seat': SEAT} if name.startswith('seat') else {}))
        print(name, info[name], flush=True)
    write_glb(out, full)
    write_glb(out.replace('.glb', '-lite.glb'), light)
    json.dump(dict(slots=SLOTS, palette=PAL, blend=BLEND, gloss=GLOSS, venues=VENUES, seats=SEATS, doors=doors.INFO, floors=floors.INFO, items=info), open(out.replace('.glb', '.json'), 'w'), indent=1)
    print('DINING', len(full), 'TRIS', sum(i['tris'] for i in info.values()), 'LIGHT', sum(i['light'] for i in info.values()))


if __name__ == '__main__':
    import dining                                                   # one copy of this module, shared with doors.py
    dining.main()
