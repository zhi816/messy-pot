"""5-6 (ferry feast): a bright cabin dining deck with panoramic ocean windows, captain's helm bridge wall, teak beverage bar, compass rose deck inlay, and an asymmetric galley with a brass-piped steel engine wall. Two rooms, see shop_zones.py. Everything in cells of the whole map."""
from shop_parts_4 import *
import shop_parts_4 as S
import shopkit as K
from shopkit import Hole, TH, TOP, hang, run
from shop_base import HIGH, LOW, ground
from shop_zones import DOOR, Zone
from shops_2 import OUT, W, WAIST, put_all
from shops_3 import ends, nook
from dining import T

BAY = 'bay-buffet'
MAP_56 = [
    '########E##L#',
    '#,,,,,,,,,,,L',
    '#,,h,h,,,,,,#',
    '#,httth,hth,I',
    '#,,ttt,,,,,,#',
    '#=,h,h,=abcd#',
    'D...........D',
    '#..=======..#',
    'W...........T',
    '=...........=',
    '1...........Y',
    'C...G...F...3',
    '=...G...F...3',
    '#...=...F...#',
    '#=C1#2C4#5CY#',
]

# Cream-white cabin planks, deep navy waist band, light teak deck, brass hardware (distinct from 5-5 coral shutters & dark pier planks)
PAL_56 = dict(
    wall='#f5efe2',
    wallDeep='#dcd2be',
    wain='#294666',
    wainB='#335478',
    wainDeep='#1d334d',
    trim='#fbf7ee',
    trimDeep='#dfd5c1',
    reveal='#ede5d4',
    cap='#233b57',
    capDeep='#17293d',
    tile='#f4f1e8',
    tileB='#dce6ec',
    grout='#a6b6c2',
    cab='#3c6387',
    cabDeep='#284764',
    cabDoor='#4d769b',
    top='#d8b88c',
    topDeep='#a8865c',
    wood='#b89268',
    woodDark='#7f5e42',
    woodPale='#e2c89f',
    lamp='#cfa042',
    lampDeep='#9b7228',
    gold='#d4a64a',
    cloth='#2f5275',
    kick='#2e3944',
    rope='#d9c396',
    pave='#d6b68a',
    paveB='#cba879',
    paveDeep='#a38259',
    road='#c8ab84',
    roadDeep='#9e825f',
    line='#e8d4b4',
    brick='#7b96a8',
    brickB='#294666',
    pot='#d5dde0',
    potDeep='#9aaab3',
    water='#5ea9bd',
    waterDeep='#347691',
    foam='#e8f4f2',
    grass='#9ab886',
    grassDeep='#729164',
    red='#c85648',
    crisp='#c88f50',
    petalA='#ecc99f',
    petalB='#f2e2ba',
    leafB='#a8c796',
)

HALL_56 = dict(
    wood='#d8b88c',
    woodDark='#a2825a',
    woodPale='#ebd4b0',
    check='#4d7294',
    checkDark='#294666',
    fabric='#2f5275',
    fabricDeep='#1f3a55',
    cushion='#d4a64a',
    tileA='#f4f1e8',
    tileB='#c9d8e2',
    grout='#9aaeb9',
    door='#2f5275',
    doorDark='#1f3a55',
    sill='#7f5e42',
    sillDeep='#58402c',
)


# ------------------------------------------------------------------ compact solid helpers
def wbox(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=.06, bottom=False):
    """standing box in world coords (x right, y back/front, z up) with outward normals"""
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    out = [
        quad(slot, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), mix * .6),
        quad(slot, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), mix),
        quad(slot, [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], (0, 1, 0), mix * 1.4),
        quad(slot, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), mix * 1.2),
        quad(slot, [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], (-1, 0, 0), mix * 1.2),
    ]
    if bottom:
        out.append(quad(slot, [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], (0, 0, -1), mix * 1.8))
    return out


def fbox(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=.06):
    """flat wall box (x along wall, y up, z out into room) with outward normals"""
    return wbox(slot, sx, sy, sz, cx, cy, cz, mix, bottom=True)


def upright(parts):
    """rotate flat-drawn parts (x right, y up, z out) so they stand upright facing -y (front)"""
    R = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    return move(parts, R, (0, 0, 0))


def check_flip(p, target_n):
    """flip triangle winding if face 0 disagrees with target_n"""
    f0 = p.f[0]
    fn = np.cross(p.v[f0[1]] - p.v[f0[0]], p.v[f0[2]] - p.v[f0[0]])
    if np.dot(fn, target_n) < 0:
        p.f = p.f[:, ::-1]
    return p


def put_wall(s, prim, cz, parts, off=0.0, z=0.0):
    """place standing parts (front = -y) flush against a wall facing into the room"""
    u = s.u(prim, *s.cell(prim.at(prim.L * .5)))
    # Project from requested cz onto straight line prim
    p0, p1 = s.cell(prim.at(0.)), s.cell(prim.at(prim.L))
    t = (cz - p0[1]) / (p1[1] - p0[1]) if abs(p1[1] - p0[1]) > 1e-5 else .5
    cx = p0[0] + (p1[0] - p0[0]) * t
    u = s.u(prim, cx, cz)
    _, n = prim.dirs(u)
    wx, wy = prim.at(u, off)
    # turn(yaw) maps (0,-1,0) -> (sin(yaw), -cos(yaw), 0)
    yaw = math.degrees(math.atan2(n[0], -n[1]))
    s.solid.extend(move(parts, turn(math.radians(yaw)), (wx, wy, z)))


# ------------------------------------------------------------------ windows & wall fixtures
def brass_porthole(r=.155):
    """flat: a round ferry cabin window framed in brass with rivets. Hole uses rise = r."""
    out = [
        solid(
            'gold',
            disc(r, Q(32, 14)),
            Q(
                [
                    (-.036, 0, 1, 0),
                    (-.034, .022, .8, .6),
                    (-.020, .034, .2, 1),
                    (-.004, .028, -.6, .8),
                    (.006, .012, -1, .2),
                    (.006, -.160, -1, 0),
                ],
                [
                    (-.036, 0, 1, .1),
                    (-.022, .032, .2, 1),
                    (.006, .014, -.8, .6),
                    (.006, -.160, -1, 0),
                ],
            ),
            mix=.15,
        )
    ]
    e = r + .005
    for q in (1, -1):
        a = np.linspace(-math.pi / 2, 0, Q(9, 4) + 1)
        out.append(
            cap(
                'wainDeep',
                np.vstack(
                    [[(q * e, -e, .0005)], np.stack([q * np.cos(a) * r, np.sin(a) * r, a * 0 + .0005], 1)]
                ),
            )
        )
    for i in range(Q(10, 6)):
        a = i * math.tau / Q(10, 6) + .2
        out.append(dot('lampDeep', (math.cos(a) * (r + .020), math.sin(a) * (r + .020)), .008, .034, Q(6, 5), .05))
    return out


def panoramic_frame(w, h, panes=3, arch=0.0):
    """flat: bold brass panoramic window casing, projecting sill, inner brass mullions (origin at hole bottom center)"""
    fw = .044
    d = .034
    out = []
    # Outer brass side jambs
    out += fbox('gold', fw, h + fw * .5, d, -w / 2 - fw / 2, h / 2, d / 2, .12)
    out += fbox('gold', fw, h + fw * .5, d, w / 2 + fw / 2, h / 2, d / 2, .12)
    # Bold projecting bottom sill (cream top highlight + brass apron)
    out += fbox('gold', w + fw * 2.6, .042, d + .038, 0, -.018, (d + .038) / 2, .10)
    out += fbox('trim', w + fw * 2.4, .016, d + .046, 0, .004, (d + .046) / 2, .05)
    # Top header (flat or arched)
    if arch > 0.01:
        pts_in, pts_out = [], []
        n = Q(14, 8)
        for i in range(n + 1):
            t = i / n
            x = -w / 2 + w * t
            a = math.pi * t
            pts_in.append((x, h - arch + arch * math.sin(a)))
            pts_out.append((x * (w + fw * 2.0) / w, h - arch + (arch + fw) * math.sin(a)))
        for i in range(n):
            a0, a1 = pts_in[i], pts_in[i + 1]
            b0, b1 = pts_out[i], pts_out[i + 1]
            out.append(quad('gold', [(a0[0], a0[1], d), (a1[0], a1[1], d), (b1[0], b1[1], d), (b0[0], b0[1], d)], (0, 0, 1), .10))
            out.append(quad('lampDeep', [(a0[0], a0[1], 0), (a1[0], a1[1], 0), (a1[0], a1[1], d), (a0[0], a0[1], d)], (0, -1, 0), .25))
            out.append(quad('gold', [(b0[0], b0[1], d), (b1[0], b1[1], d), (b1[0], b1[1], 0), (b0[0], b0[1], 0)], (0, 1, 0), .18))
    else:
        out += fbox('gold', w + fw * 2.3, fw, d + .018, 0, h + fw / 2 - .004, (d + .018) / 2, .08)
    # Inner vertical mullions
    for i in range(1, panes):
        mx = -w / 2 + w * i / panes
        top_y = h - arch + arch * math.sin(math.pi * i / panes) if arch > 0.01 else h
        out += fbox('gold', .022, top_y, .022, mx, top_y / 2, .011, .16)
    # Subtle horizontal transom bar near top of panes
    ty = h * .70
    out += fbox('gold', w, .016, .016, 0, ty, .008, .18)
    return out


def cowl_vent(s=1.0, slot='trim', throat='wainDeep'):
    """standing white marine cowl ventilator pipe with curved scoop hood facing -y"""
    r = .082 * s
    h = .34 * s
    out = [
        lathe(
            'metalDark',
            [(r * 1.06, .042 * s), (r * 1.32, .026 * s), (r * 1.32, .0), (0, .0)],
            Q(16, 8),
        ),
        lathe(
            slot,
            Q(
                [(r * .92, h), (r * .98, h * .65), (r * .98, .030 * s)],
                [(r * .94, h), (r * .98, .030 * s)],
            ),
            Q(16, 8),
            mix=dark(.0, h * .5, .28),
        ),
    ]
    n_arc = Q(10, 5)
    n_ring = Q(14, 8)
    b = np.arange(n_ring) / n_ring * math.tau
    G, N = [], []
    bend = r * 1.45
    for i in range(n_arc):
        t = i / (n_arc - 1)
        ang = t * math.pi * .5
        cy = -bend * (1 - math.cos(ang))
        cz = h + bend * math.sin(ang)
        rad = r * (.94 + .58 * t * t)
        uy = math.cos(ang)
        uz = math.sin(ang)
        ring_p, ring_n = [], []
        for g in b:
            cg, sg = math.cos(g), math.sin(g)
            ring_p.append((cg * rad, cy + sg * rad * uy, cz + sg * rad * uz))
            ring_n.append((cg, sg * uy, sg * uz))
        G.append(ring_p)
        N.append(ring_n)
    scoop = skin(slot, G, N, mix=.06)
    f0 = scoop.f[0]
    fn = np.cross(scoop.v[f0[1]] - scoop.v[f0[0]], scoop.v[f0[2]] - scoop.v[f0[0]])
    if np.dot(fn, (scoop.n[f0[0]] + scoop.n[f0[1]] + scoop.n[f0[2]]) / 3) < 0:
        scoop.f = scoop.f[:, ::-1]
    out.append(scoop)
    pts = G[-1]
    mouth = cap(throat, pts, (0, -1, 0), mix=.45)
    mf0 = mouth.f[0]
    if np.dot(np.cross(mouth.v[mf0[1]] - mouth.v[mf0[0]], mouth.v[mf0[2]] - mouth.v[mf0[0]]), (0, -1, 0)) < 0:
        mouth.f = mouth.f[:, ::-1]
    out.append(mouth)
    lip = np.array(pts)
    out.append(rope(slot, lip, np.repeat(V(0, -1, 0)[None], len(lip), 0), .012 * s, Q(7, 4), mix=.08))
    out.append(
        lathe('gold', [(r * 1.08, h * .60), (r * 1.08, h * .52)], Q(16, 8), mix=.1)
    )
    return out


def cabin_sconce():
    """flat: compact brass ship wall lamp"""
    return [
        dot('gold', (0, 0), .050, .016, Q(12, 7), .1),
        blob('bulb', (0, -.018, .042), (.030, .036, .034), Q(10, 6), Q(6, 3), low=-.2, mix=0),
        cap('gold', [(-.040, .016, .054), (.040, .016, .054), (.028, .044, .054), (-.028, .044, .054)], (0, 0, 1), .1),
    ]


def chart_board(w=.54, h=.38):
    """flat: framed nautical bay chart with compass ring and dashed route"""
    out = framed(w, h, .022, .028, slot='gold', face='tile', mix=.05)
    z = .022 * .35 + .002
    out.append(quad('water', [(-w * .38, -h * .28, z), (w * .38, -h * .28, z), (w * .38, h * .28, z), (-w * .38, h * .28, z)], (0, 0, 1), .15))
    out.append(cap('grass', [(-w * .38, h * .28, z + .001), (-w * .08, h * .28, z + .001), (-w * .16, h * .06, z + .001), (-w * .38, h * .10, z + .001)], (0, 0, 1), .2))
    out.append(ring2('gold', (w * .20, -h * .10), .048, .010, z + .002, n=Q(14, 8)))
    out.append(line('red', [(-w * .22, -h * .14), (-w * .05, .0), (w * .08, h * .12)], .012, z + .002))
    return out


def ship_clock(r=.105):
    """flat: round brass marine bulkhead clock with cream dial & hands"""
    out = [
        dot('gold', (0, 0), r, .028, Q(18, 10), .12),
        dot('trim', (0, 0), r * .78, .031, Q(16, 10), .02),
        line('wainDeep', [(0, 0), (0, r * .55)], .010, .034, .0),
        line('wainDeep', [(0, 0), (r * .38, -r * .16)], .011, .034, .0),
        dot('red', (0, 0), .012, .036, Q(8, 6), .0),
    ]
    for i in range(4):
        a = i * math.pi / 2
        out.append(dot('wainDeep', (math.cos(a) * r * .62, math.sin(a) * r * .62), .008, .034, Q(6, 4), .0))
    return out


def ship_crest(w=.26, h=.28):
    """flat: brass-rimmed navy maritime shield plaque between panoramic windows"""
    out = [
        *fbox('gold', w, h * .65, .020, 0, h * .12, .010, .12),
        cap('gold', [(-w / 2, -h * .20, .020), (w / 2, -h * .20, .020), (0, -h * .50, .020)], (0, 0, 1), .12),
        quad('wain', [(-w * .38, -h * .16, .022), (w * .38, -h * .16, .022), (w * .38, h * .34, .022), (-w * .38, h * .34, .022)], (0, 0, 1), .10),
        cap('wain', [(-w * .38, -h * .16, .022), (w * .38, -h * .16, .022), (0, -h * .40, .022)], (0, 0, 1), .10),
        dot('gold', (0, h * .05), .045, .026, Q(10, 6), .05),
        line('trim', [(-w * .24, h * .20), (w * .24, h * .20)], .014, .026, .0),
    ]
    return out


def ferry_nameboard(w=1.10, h=.19):
    """flat: compact navy & brass ferry signboard sized to sit cleanly inside 852x393 above door"""
    out = framed(w, h, .024, .024, slot='gold', face='wainDeep', mix=.08)
    z = .026
    out.append(line('gold', [(-w * .34, h * .10), (w * .34, h * .10)], .028, z, .05))
    out.append(line('trim', [(-w * .26, -h * .18), (w * .26, -h * .18)], .020, z, .02))
    out.append(dot('gold', (-w * .40, 0), .030, z + .003, Q(10, 6), .05))
    out.append(dot('gold', (w * .40, 0), .030, z + .003, Q(10, 6), .05))
    return out


def bar_rack(w=1.12, h=.48):
    """flat: curved teak bottle & glass rack for the cabin beverage bar wall"""
    out = []
    # Arched mahogany backing panel
    out += fbox('woodDark', w, h * .76, .024, 0, -h * .12, .012, .12)
    n = Q(12, 7)
    a = np.linspace(0, math.pi, n + 1)
    arc_top = [(math.cos(t) * w / 2, h * .26 + math.sin(t) * .16, .024) for t in a]
    out.append(cap('woodDark', [(-w / 2, h * .26, .024)] + arc_top[::-1] + [(w / 2, h * .26, .024)], (0, 0, 1), .14))
    out.append(line('gold', [(math.cos(t) * w / 2, h * .26 + math.sin(t) * .16) for t in a], .020, .029, .10))
    # Two teak shelves + brass safety rail
    for sy in (-h * .22, h * .10):
        out += fbox('wood', w + .04, .026, .11, 0, sy, .055, .08)
        out += fbox('gold', w + .02, .010, .012, 0, sy + .042, .102, .12)
    # 6 colorful bottles standing on both shelves
    bot_colors = [('water', .19), ('gold', .17), ('red', .20), ('grass', .18), ('crisp', .17), ('wain', .19)]
    for i, (c, bh) in enumerate(bot_colors):
        bx = -w * .38 + (w * .76) * (i % 3) / 2 + (.05 if i >= 3 else -.04)
        by = (-h * .22 if i < 3 else h * .10) + .013
        out += fbox(c, .056, bh * .64, .048, bx, by + bh * .32, .060, .08)
        out += fbox(c, .024, bh * .32, .024, bx, by + bh * .78, .060, .04)
        out += fbox('gold', .028, .018, .028, bx, by + bh * .95, .060, .10)
    # Hanging stemmed glasses beneath bottom shelf
    for gx in np.linspace(-w * .34, w * .34, 4):
        out += fbox('shine', .036, .042, .032, float(gx), -h * .36, .064, .0)
        out += fbox('trim', .010, .040, .010, float(gx), -h * .30, .064, .0)
    return out


def ships_bell():
    """flat: brass ship's bell on curved wall bracket with clapper lanyard"""
    out = [
        *fbox('woodDark', .08, .20, .024, 0, .02, .012, .14),
        *fbox('gold', .024, .024, .13, 0, .08, .065, .10),
    ]
    bell = move(
        [
            lathe('gold', [(0, .15), (.028, .14), (.040, .09), (.062, .03), (.082, .0), (.0, .0)], Q(12, 8), mix=.10),
            blob('lampDeep', (0, 0, -.01), (.018, .018, .022), Q(8, 5), Q(4, 3), low=-1, mix=0),
            post('rope', (0, 0, -.02), (0, 0, -.12), .008, .009, Q(6, 4), k=2),
        ],
        np.eye(3),
        (0, .10, -.07),
    )
    return out + upright(bell)


def menu_board(w=.58, h=.44):
    """flat: brass-framed navy beverage menu board with cream title and menu rows"""
    out = framed(w, h, .024, .026, slot='gold', face='wainDeep', mix=.08)
    z = .020
    out.append(line('gold', [(-w * .34, h * .28), (w * .34, h * .28)], .030, z, .04))
    for i, yy in enumerate((.12, .0, -.12, -.24)):
        col = 'trim' if i % 2 == 0 else 'woodPale'
        out.append(line(col, [(-w * .34, h * yy), (w * .14, h * yy)], .020, z, .02))
        out.append(dot('gold', (w * .28, h * yy), .016, z + .001, Q(6, 5), .02))
    return out


def signal_flags(s, cx0, cz0, cx1, cz1, z_hi=1.34, n=7, sag=.11):
    """world 3D: draped nautical signal flags with varied colors & pennant/swallowtail shapes"""
    a, b = s.xy(cx0, cz0), s.xy(cx1, cz1)
    t = np.linspace(0, 1, Q(18, 10))
    pts = np.c_[a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z_hi - sag * 4 * t * (1 - t)]
    out = [rope('rope', pts, np.tile(V(0, 0, 1), (len(pts), 1)), .008, Q(6, 4), mix=.15)]
    dir2 = unit((b - a)[None])[0]
    n2 = np.array([-dir2[1], dir2[0]])  # perpendicular horizontal
    patterns = [
        ('red', 'trim'),
        ('gold', 'wain'),
        ('water', 'trim'),
        ('trim', 'red'),
        ('wain', 'gold'),
        ('crisp', 'trim'),
        ('red', 'gold'),
    ]
    for i in range(n):
        u = (i + .5) / n
        px = a[0] + (b[0] - a[0]) * u
        py = a[1] + (b[1] - a[1]) * u
        pz = z_hi - sag * 4 * u * (1 - u)
        hw = .085
        fl = .18
        p0 = (px - dir2[0] * hw, py - dir2[1] * hw, pz)
        p1 = (px + dir2[0] * hw, py + dir2[1] * hw, pz)
        c1, c2 = patterns[i % len(patterns)]
        if i % 2 == 0:
            # Triangular pennant
            tip = (px, py, pz - fl)
            for nn in (V(n2[0], n2[1], 0), V(-n2[0], -n2[1], 0)):
                out.append(cap(c1, [p0, p1, tip] if np.dot(np.cross(V(*p1) - V(*p0), V(*tip) - V(*p0)), nn) > 0 else [p1, p0, tip], nn, .05))
        else:
            # Swallowtail burgee with horizontal stripe
            mid_l = (px - dir2[0] * hw, py - dir2[1] * hw, pz - fl * .52)
            mid_r = (px + dir2[0] * hw, py + dir2[1] * hw, pz - fl * .52)
            bot_l = (px - dir2[0] * hw, py - dir2[1] * hw, pz - fl)
            bot_r = (px + dir2[0] * hw, py + dir2[1] * hw, pz - fl)
            notch = (px, py, pz - fl * .74)
            for nn in (V(n2[0], n2[1], 0), V(-n2[0], -n2[1], 0)):
                out.append(quad(c1, [p0, p1, mid_r, mid_l] if np.dot(n2, nn[:2]) > 0 else [p1, p0, mid_l, mid_r], nn, .06))
                pts_b = [mid_l, mid_r, bot_r, notch, bot_l]
                if np.dot(np.cross(V(*mid_r) - V(*mid_l), V(*notch) - V(*mid_l)), nn) < 0:
                    pts_b = pts_b[::-1]
                out.append(cap(c2, pts_b, nn, .06))
    return out


# ------------------------------------------------------------------ hero prop: captain's helm bridge console
def helm_console():
    """standing (front = -y, back = +y, sits strictly inside d=0.25m): dark teak & navy helm desk, spoked brass/teak ship's wheel, binnacle compass, and engine telegraph"""
    out = []
    # Main teak & navy helm desk (width 0.86m along wall, depth 0.23m from back y=+0.00 to front y=-0.23)
    out += wbox('wainDeep', .86, .21, .06, 0, -.105, .03, .22)
    out += wbox('woodDark', .82, .20, .50, 0, -.100, .31, .16)
    out += wbox('wood', .90, .24, .04, 0, -.120, .58, .08)
    # Recessed brass trim strip across front panel
    out += wbox('gold', .72, .016, .022, 0, -.206, .42, .12)
    # Slanted cream/brass instrument gauge fascia facing front (-y, tilted up)
    out += wbox('wain', .78, .10, .14, 0, -.055, .66, .14)
    for gx, col in ((-.24, 'trim'), (-.08, 'gold'), (.08, 'trim')):
        d = move(
            [dot('gold', (0, 0), .040, .008, Q(10, 6), .08), dot(col, (0, 0), .028, .012, Q(8, 6), .04)],
            np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]]),
            (gx, -.106, .67),
        )
        out += d
    # Brass helm pedestal & LARGE spoked teak/brass ship's wheel (R = 0.27m) facing -y into cabin
    out += wbox('woodDark', .14, .12, .24, -.04, -.16, .68, .14)
    wh = move(
        [
            solid('wood', disc(.20, Q(24, 12)), Q([(0, .010, 1, 0), (.022, .026, .2, 1), (.040, .010, -1, .2)], [(0, .010, 1, 0), (.020, .026, .2, 1), (.040, .012, -1, .2)]), .06),
            dot('gold', (0, 0), .058, .044, Q(14, 8), .10),
        ]
        + [
            post('gold' if i % 2 == 0 else 'wood', (math.cos(i * math.tau / 8) * .04, math.sin(i * math.tau / 8) * .04, .024), (math.cos(i * math.tau / 8) * .28, math.sin(i * math.tau / 8) * .28, .024), .012, .012, Q(7, 4), k=2, mix=.12)
            for i in range(8)
        ]
        + [
            blob('gold', (math.cos(i * math.tau / 8) * .285, math.sin(i * math.tau / 8) * .285, .024), (.017, .017, .016), Q(7, 4), Q(4, 3), low=-1, mix=.06)
            for i in range(8)
        ],
        np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]]),
        (-.04, -.215, .74),
    )
    out += wh
    # Brass Binnacle Compass on right side of helm desk with port/starboard spheres
    bx, by = .28, -.13
    out += move(
        [
            lathe('woodDark', [(0, .80), (.072, .80), (.054, .78), (.062, .60), (0, .60)], Q(12, 8), mix=.14),
            blob('gold', (0, 0, .84), (.062, .062, .056), Q(12, 8), Q(6, 3), low=-.2, mix=.08),
            blob('red', (-.085, 0, .81), (.024, .024, .024), Q(8, 5), Q(4, 3), low=-1, mix=.04),
            blob('grass', (.085, 0, .81), (.024, .024, .024), Q(8, 5), Q(4, 3), low=-1, mix=.04),
        ],
        np.eye(3),
        (bx, by, 0),
    )
    # Engine Order Telegraph standing cleanly beside the helm (inside d<=0.24m!)
    tx, ty = -.54, -.12
    out += move(
        [
            lathe('wainDeep', [(0, .65), (.050, .65), (.036, .62), (.040, .14), (.076, .08), (.088, .0), (0, .0)], Q(10, 7), mix=.16),
            lathe('gold', [(0, .82), (.085, .82), (.092, .74), (.085, .65), (0, .65)], Q(12, 8), mix=.08),
            blob('trim', (0, -.055, .74), (.068, .020, .068), Q(10, 6), Q(5, 3), low=-1, mix=.02),
            post('gold', (0, 0, .74), (.11, -.04, .88), .009, .010, Q(6, 4), k=2),
            blob('red', (.11, -.04, .88), (.018, .018, .018), Q(6, 4), Q(4, 3), low=-1, mix=.04),
        ],
        np.eye(3),
        (tx, ty, 0),
    )
    return out


def telescope_tripod():
    """standing compact brass spyglass telescope on dark wood tripod (tucked inside col 0)"""
    out = []
    for i in range(3):
        a = i * math.tau / 3 + .3
        out.append(post('woodDark', (math.cos(a) * .09, math.sin(a) * .09, 0), (0, 0, .50), .011, .009, Q(6, 4), k=2))
    out += [
        lathe('gold', [(0, .54), (.032, .54), (.032, .49), (0, .49)], Q(10, 6), mix=.10),
        post('gold', (.02, .10, .53), (-.02, -.12, .62), .026, .014, Q(10, 6), k=2, mix=.08),
        blob('water', (.02, .11, .528), (.022, .009, .022), Q(8, 5), Q(4, 3), low=-1, mix=.05),
    ]
    return out


# ------------------------------------------------------------------ unique corner props (used ONCE each)
def suitcases():
    """standing stacked vintage leather & canvas suitcases"""
    out = []
    out += wbox('woodDark', .44, .28, .17, -.02, 0, .085, .14)
    out += wbox('gold', .45, .026, .175, -.02, 0, .085, .12)
    out += wbox('gold', .09, .022, .026, -.02, -.15, .12, .08)
    top = move(
        wbox('crisp', .34, .22, .14, 0, 0, .07, .12)
        + wbox('wain', .036, .225, .145, -.10, 0, .07, .10)
        + wbox('wain', .036, .225, .145, .10, 0, .07, .10)
        + wbox('gold', .075, .018, .022, 0, -.12, .11, .08),
        turn(math.radians(16)),
        (.02, .0, .17),
    )
    return out + top


def life_vest_locker():
    """standing compact marine life-vest locker with two visible bright coral vests (top <= 0.44m on step <= 0.54m)"""
    out = []
    out += wbox('wainDeep', .44, .32, .04, 0, 0, .02, .18)
    out += wbox('trim', .42, .30, .30, 0, 0, .19, .06)
    out += wbox('wain', .46, .34, .03, 0, 0, .355, .10)
    out += wbox('wainDeep', .34, .018, .20, 0, -.152, .19, .20)
    for vx, vy, vz, yaw in ((-.09, -.02, .395, -8), (.09, .02, .405, 14)):
        vest = move(
            wbox('red', .16, .18, .055, 0, 0, 0, .08) + wbox('trim', .162, .04, .058, 0, -.02, 0, .04),
            turn(math.radians(yaw)),
            (vx, vy, vz),
        )
        out += vest
    out += wbox('gold', .08, .020, .016, 0, -.164, .32, .08)
    return out


def tea_urn_stand():
    """standing teak stand with tall brass insulated tea/coffee urn & cream cups"""
    out = []
    out += wbox('woodDark', .42, .36, .05, 0, 0, .025, .16)
    out += wbox('wood', .40, .34, .36, 0, 0, .23, .12)
    out += wbox('top', .44, .38, .04, 0, 0, .43, .06)
    out += move(
        [
            lathe('metalDark', [(0, .49), (.10, .49), (.11, .45), (0, .45)], Q(12, 8)),
            lathe('gold', [(0, .86), (.022, .84), (.072, .81), (.112, .76), (.120, .64), (.115, .49), (0, .49)], Q(14, 8), mix=.10),
            post('metalDark', (0, -.11, .56), (0, -.17, .53), .012, .010, Q(6, 4), k=2),
        ],
        np.eye(3),
        (-.04, .02, 0),
    )
    for dx, dz in ((.13, .45), (.13, .51)):
        out += move([lathe('trim', [(0, .058), (.044, .058), (.038, 0), (0, 0)], Q(10, 6), mix=.04)], np.eye(3), (dx, -.07, dz))
    return out


def marine_floor_lamp():
    """standing brass marine deck floor lamp with warm glowing caged lantern"""
    return [
        lathe('wainDeep', [(0, .08), (.04, .08), (.11, .04), (.13, .0), (0, .0)], Q(12, 8), mix=.14),
        lathe('gold', [(0, .74), (.042, .74), (.018, .72), (.024, .08), (0, .08)], Q(10, 6), mix=.10),
        blob('bulb', (0, 0, .84), (.072, .072, .092), Q(12, 8), Q(6, 4), low=-.3, mix=0),
        lathe('gold', [(0, .93), (.082, .91), (.098, .88), (.084, .88)], Q(12, 8), mix=.08),
        lathe('gold', [(0, .99), (.024, .95), (0, .95)], Q(8, 5), mix=.08),
    ]


def mop_bucket():
    """standing galvanized wash bucket & wooden mop handle leaning cleanly inside corner"""
    return [
        lathe('metal', [(.112, .03), (.138, .25), (.152, .25), (.125, .0), (0, .0)], Q(12, 8), mix=.12),
        lathe('water', [(0, .20), (.136, .20)], Q(10, 6), mix=.10),
        post('wood', (.04, -.02, .12), (-.10, .06, .84), .014, .013, Q(7, 4), k=2, mix=.08),
        blob('trim', (.04, -.02, .14), (.068, .058, .045), Q(8, 5), Q(4, 3), low=-1, mix=.06),
    ]


def tool_chest():
    """standing red ribbed marine tool chest with brass clasps & oil can"""
    out = []
    out += wbox('red', .40, .24, .22, -.04, .0, .11, .10)
    out += wbox('red', .41, .25, .05, -.04, .0, .24, .06)
    out += wbox('gold', .04, .018, .036, -.15, -.126, .22, .08)
    out += wbox('gold', .04, .018, .036, .07, -.126, .22, .08)
    out += wbox('metalDark', .12, .022, .020, -.04, .0, .28, .10)
    out += move(S.oil_can('gold', .12, .10, .19), turn(math.radians(-18)), (.22, -.04, 0))
    return out


def galley_kettle_caddy():
    """standing brass ship's kettle & wooden tray with three spice jars"""
    out = []
    out += wbox('wood', .42, .28, .032, 0, 0, .016, .08)
    out += move(
        [
            lathe('gold', [(0, .24), (.042, .22), (.088, .19), (.115, .11), (.095, .032), (0, .032)], Q(12, 8), mix=.10),
            post('gold', (.08, 0, .12), (.16, 0, .21), .016, .010, Q(6, 4), k=2),
            post('woodDark', (-.06, 0, .19), (.06, 0, .28), .012, .012, Q(6, 4), k=2),
        ],
        np.eye(3),
        (-.08, .02, 0),
    )
    for dx, dy, c in ((.10, -.06, 'red'), (.15, .04, 'gold'), (.06, .07, 'grass')):
        out += move(S.jar(.036, .082, fill=c), np.eye(3), (dx, dy, .032))
    return out


# ------------------------------------------------------------------ galley engine wall & prep wall props
def steel_bulkhead_ribs(prim, u_list, z0=.42, z1=1.62):
    """world 3D: dark marine steel panel seam battens & brass rivets on engine bulkhead"""
    out = []
    for u in u_list:
        out += hang(prim, fbox('metalDark', .036, z1 - z0, .018, 0, (z0 + z1) / 2, .009, .18), u, 0)
        for rz in np.linspace(z0 + .12, z1 - .14, 4):
            out += hang(prim, [dot('gold', (0, float(rz)), .008, .022, Q(6, 4), .1)], u, 0)
    return out


def pipe_run(prim, u0, u1, z, r, slot='gold', flange_n=3):
    """world 3D: horizontal marine brass or copper pipe spanning along a wall with collars"""
    a = prim.at(u0, r + .022)
    b = prim.at(u1, r + .022)
    out = [post(slot, (a[0], a[1], z), (b[0], b[1], z), r, r, Q(10, 6), k=2, mix=.10)]
    for u in np.linspace(u0 + .15, u1 - .15, flange_n):
        out += hang(prim, [solid('metalDark', disc(r * 1.45, Q(10, 6)), [(0, .004, 1, 0), (0, r * 2.2, 1, 0)], .18)], float(u), z)
    return out


def valve_wheel(r=.085, slot='red'):
    """flat: red ship's handwheel valve projecting proudly in front of the bulkhead pipes"""
    z_out = .102
    out = [
        dot('metalDark', (0, 0), .024, z_out - .004, Q(10, 6), .16),
        ring2(slot, (0, 0), r, .022, z_out, n=Q(14, 8), mix=.08),
    ]
    for i in range(4):
        a = i * math.pi / 2 + .3
        out.append(line(slot, [(0, 0), (math.cos(a) * r, math.sin(a) * r)], .016, z_out - .002, .08))
    return out


def pressure_gauge(r=.098):
    """flat: brass marine pressure gauge with cream dial, red danger zone & needle"""
    return [
        dot('gold', (0, 0), r, .034, Q(16, 10), .12),
        dot('trim', (0, 0), r * .78, .038, Q(14, 8), .02),
        ring2('red', (0, 0), r * .60, .012, .040, a0=-.3, a1=1.2, n=Q(10, 6)),
        line('wainDeep', [(0, 0), (r * .44, r * .36)], .010, .042, .0),
        dot('metalDark', (0, 0), .012, .044, Q(6, 4), .0),
    ]


def voice_tube():
    """flat: flared brass speaking tube curving forward from the engine wall"""
    out = [
        dot('gold', (0, 0), .054, .022, Q(12, 8), .10),
        *fbox('gold', .042, .042, .09, 0, .02, .045, .10),
    ]
    horn = move(
        [
            lathe('gold', [(.060, .14), (.072, .14), (.038, .08), (.028, .0), (0, .0)], Q(12, 8), mix=.10),
            lathe('wainDeep', [(0, .135), (.058, .135)], Q(10, 6), mix=.40),
        ],
        np.eye(3),
        (0, -.09, .02),
    )
    return out + upright(horn)


def dish_rack(w=.66):
    """flat: wall-mounted kitchen dish drying rack with upright cream plates, soap bottle & towel"""
    out = [
        *fbox('wood', w, .024, .14, 0, -.04, .07, .08),
        *fbox('metal', w, .012, .012, 0, .07, .12, .10),
    ]
    for i in range(4):
        px = -w * .34 + i * .10
        out += fbox('trim', .018, .16, .13, px, .05, .07, .04)
    out += fbox('water', .06, .15, .055, w * .30, .045, .08, .06)
    out += fbox('trim', .026, .035, .026, w * .30, .13, .08, .04)
    out += fbox('petalA', .14, .20, .032, w * .12, -.14, .08, .06)
    return out


# ------------------------------------------------------------------ counters & floor details
def slatted_counter(s, x0, z0, x1, z1, r=.16, cross=3):
    """warm teak vertical-slat counter with rounded ends (clearly distinct from blue wall counters)"""
    O = s.bench(x0, z0, x1, z1, wall='', face='', r=r, cross=cross, body='wood', front='woodDark', top='top')
    s.solid += K.slats(O, .064, TOP - .060, .036, pitch=.11, slot='top', gap=.008)
    return O


def brass_rail(s, x0, x1, z_line, h=TOP + .025):
    """sleek low brass guard rail along the cabin buffet edge (strictly <= 0.555m, clears QA HEAD)"""
    xs = np.linspace(x0, x1, 4)
    for x in xs:
        s.put([lathe('gold', [(0, h + .010), (.014, h + .008), (.011, h), (.011, TOP)], Q(10, 6))], x, z_line)
    a, b = s.xy(x0, z_line), s.xy(x1, z_line)
    s.solid.append(post('gold', (a[0], a[1], h - .006), (b[0], b[1], h - .006), .008, .008, Q(8, 4), k=2))


def brass_foot_rail(s, x0, x1, z_line, sign=1, h=.10):
    """low brass foot rail + brackets tucked tight against the customer face of a slatted counter"""
    a, b = s.xy(x0, z_line), s.xy(x1, z_line)
    s.solid.append(post('gold', (a[0], a[1], h), (b[0], b[1], h), .012, .012, Q(8, 4), k=2, mix=.08))
    for x in np.linspace(x0 + .12, x1 - .12, 4):
        p = s.xy(float(x), z_line)
        q = s.xy(float(x), z_line - sign * .06)
        s.solid.append(post('gold', (p[0], p[1], h), (q[0], q[1], h), .009, .009, Q(6, 4), k=2))
        s.solid.append(post('gold', (p[0], p[1], h), (p[0], p[1], .005), .009, .009, Q(6, 4), k=2))


def compass_rose(s, cx, cz, r=.52, z=.0030):
    """flush inlaid dark-teak & brass compass rose inside the cabin entrance (separated z layers so zero z-fighting)"""
    x, y = s.xy(cx, cz)
    out = [
        ring2('woodDark', (0, 0), r, .052, z, n=Q(28, 16), mix=.12),
        ring2('gold', (0, 0), r * .76, .016, z + .0016, n=Q(24, 14), mix=.06),
        dot('woodDark', (0, 0), r * .16, z + .0048, Q(12, 8), .10),
        dot('gold', (0, 0), r * .08, z + .0064, Q(10, 6), .04),
    ]
    for i in range(8):
        a = i * math.pi / 4
        big = i % 2 == 0
        L = r * (.90 if big else .64)
        w = r * (.13 if big else .09)
        c, sn = math.cos(a), math.sin(a)
        px, py = -sn * w, c * w
        zs = z + .0032
        tip = (c * L, sn * L, zs)
        out.append(cap('gold' if big else 'woodDark', [(0, 0, zs), (px, py, zs), tip], (0, 0, 1), .06))
        out.append(cap('trim' if big else 'wain', [(0, 0, zs), tip, (-px, -py, zs)], (0, 0, 1), .06))
    s.solid.extend(move(out, np.eye(3), (x, y, 0)))


def deck_inlay(s, x0, z0, x1, z1, w=.09, slot='woodDark', z=.0020):
    """flush rectangular perimeter inlay border on cabin or galley floor"""
    for a, b in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
        pa, pb = s.xy(*a), s.xy(*b)
        d = unit((pb - pa)[None])[0]
        n = np.array([-d[1], d[0]]) * (w / 2)
        s.solid.append(quad(slot, [(*(pa - n), z), (*(pa + n), z), (*(pb + n), z), (*(pb - n), z)], (0, 0, 1), .14))


def seam_56(s):
    """row 7 shared by cabin dining deck and galley"""
    # Distinctive rounded-end teak slat shared pass counter with camera-facing brass foot rail
    slatted_counter(s, 3, 7, 10, 8, r=.16, cross=3)
    brass_foot_rail(s, 3.24, 9.76, 7.99, sign=1, h=.11)
    s.bench(0, 9, 1, 13, 'l', 'r', r=.06, cross=3)
    s.bench(12, 9, 13, 13, 'r', 'l', r=.06, cross=2)
    s.bench(4, 13, 5, 14, '', 'lrtb', r=.07)
    # Unique seam corner props: life vest locker (left) & brass tea/coffee urn stand (right)
    nook(
        s,
        0,
        7,
        [(life_vest_locker(), -.06, -.02, 12)],
        box=(-.02, 7, 1, 8),
    )
    nook(
        s,
        12,
        7,
        [(tea_urn_stand(), .06, -.02, -10)],
        box=(12, 7, 13.02, 8),
    )


def deck_56(s, keep=lambda x, y: True):
    """light teak cabin floorboards in the dining deck; clean kitchen tiles behind"""
    S.planks(s, -.03, -.03, 13.03, 6.0, 'x', w=.20, z=0.0, slots=('pave', 'paveB'), seed=11, long=(1.8, 3.1), gap=.006, keep=keep)


# ------------------------------------------------------------------ outside sea & 3 distinct window vignettes
def harbor_pier_vignette():
    """wooden harbor jetty with compact cargo gantry crane (NO lighthouse!)"""
    out = [
        *wbox('woodDark', 1.35, .52, .22, 0, 0, .06, .18),
        *wbox('wood', 1.40, .56, .04, 0, 0, .19, .08),
    ]
    for px in (-.52, 0, .52):
        out += [post('woodDark', (px, -.24, -.36), (px, -.24, .18), .045, .045, Q(8, 5), k=2)]
    # Compact harbor crane silhouette sized to sit right inside center panoramic window
    out += [
        post('crisp', (.22, -.05, .21), (.22, -.05, .72), .052, .040, Q(6, 4), k=2),
        post('crisp', (.22, -.05, .66), (-.46, -.08, .80), .032, .024, Q(6, 4), k=2),
        post('metalDark', (-.42, -.08, .78), (-.42, -.08, .44), .010, .010, Q(4, 3), k=2),
        *wbox('red', .28, .24, .22, -.42, -.08, .36, .10),
    ]
    return out


def coastal_headland_vignette():
    """green coastal headland rock with red tugboat silhouette in front"""
    out = [
        blob('grass', (.10, -.55, -.05), (.95, .65, .62), Q(12, 7), Q(6, 4), low=-.4, mix=.14),
        blob('grassDeep', (-.55, -.40, -.10), (.52, .48, .44), Q(10, 6), Q(5, 3), low=-.4, mix=.16),
    ]
    return out


def ferry_outside(s):
    """outer teak deck walkway, cream-navy gunwale, brass rail, ocean wake, and 3 distinct harbor views behind the panoramic windows"""
    z = -.012
    x0, x1, z0, z1 = -1.25, 14.25, -.75, 16.35
    S.planks(s, x0, -.05, .02, z1 - .9, 'z', w=.21, z=z, slots=('road', 'line'), seed=21, long=(9, 9), to='out')
    S.planks(s, 12.98, -.05, x1, z1 - .9, 'z', w=.21, z=z, slots=('road', 'line'), seed=22, long=(9, 9), to='out')
    S.planks(s, x0, z0, x1, -.05, 'x', w=.21, z=z, slots=('road', 'line'), seed=23, long=(9, 9), to='out')
    S.planks(s, x0, z1 - .9, x1, z1, 'x', w=.21, z=z, slots=('road', 'line'), seed=24, long=(9, 9), to='out')
    s.out.append(ground(s, 'roadDeep', [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], z - .010, mix=.45))

    # Hull gunwale wall wrapping perimeter deck (outer + inner + top cap)
    P = [s.xy(*q) for q in ((x0, z1), (x1, z1), (x1, z0), (x0, z0))]
    gw = .06
    for i in range(4):
        a, b = P[i], P[(i + 1) % 4]
        t = unit((b - a)[None])[0]
        no = V(t[1], -t[0], 0)
        ni = -no
        ai, bi = a + ni[:2] * gw, b + ni[:2] * gw
        s.out.append(skin('wain', [np.array([(*a, z + .14), (*b, z + .14)]), np.array([(*a, z - .16), (*b, z - .16)])], [[no, no]] * 2, np.array([.0, .0, .45, .45]), False))
        s.out.append(skin('trim', [np.array([(*a, z + .20), (*b, z + .20)]), np.array([(*a, z + .14), (*b, z + .14)])], [[no, no]] * 2, np.array([.0, .0, .15, .15]), False))
        s.out.append(skin('wain', [np.array([(*bi, z + .14), (*ai, z + .14)]), np.array([(*bi, z - .02), (*ai, z - .02)])], [[ni, ni]] * 2, np.array([.0, .0, .35, .35]), False))
        s.out.append(skin('trim', [np.array([(*bi, z + .20), (*ai, z + .20)]), np.array([(*bi, z + .14), (*ai, z + .14)])], [[ni, ni]] * 2, np.array([.0, .0, .15, .15]), False))
        up = V(0, 0, 1)
        s.out.append(skin('trim', [np.array([(*a, z + .20), (*b, z + .20)]), np.array([(*ai, z + .20), (*bi, z + .20)])], [[up, up]] * 2, np.array([.0, .0, .08, .08]), False))

    # Brass stanchion rail around outer deck
    e = .06 / T
    lx, rx = x0 + e, x1 - e
    row = lambda pts: [tuple(s.xy(*q)) for q in pts]
    s.out += S.rail_rope(row([(lx, zz) for zz in (.4, 3.0, 5.6, 8.2, 10.8, 13.4)]), h=.42, sag=.04, post_slot='gold', r=.030, sea=SEA)
    s.out += S.rail_rope(row([(rx, zz) for zz in (.4, 3.0, 5.6, 8.2, 10.8, 13.4)]), h=.42, sag=.04, post_slot='gold', r=.030, sea=SEA)
    s.out += S.rail_rope(row([(x, z1 - e) for x in (.6, 3.6, 6.5, 9.4, 12.4)]), h=.42, sag=.04, post_slot='gold', r=.030, sea=SEA)

    # Outer deck marine cowl vents flanking cabin
    s.put(cowl_vent(1.05), -.68, 10.2, z, -90, 'out')
    s.put(cowl_vent(1.05), -.68, 12.6, z, -90, 'out')
    s.put(cowl_vent(1.05), 13.68, 10.2, z, 90, 'out')
    s.put(cowl_vent(1.05), 13.68, 12.6, z, 90, 'out')
    s.put(S.life_ring(.14, .036), -.72, 4.0, z + .38, -90, 'out')
    s.put(S.coil(.14, 3, .020), 13.64, 5.2, z, 0, 'out')
    s.put(S.bollard(.18), -.68, 15.65, z, 0, 'out')
    s.put(S.bollard(.18), 13.68, 15.65, z, 0, 'out')

    # Wide ocean sea plane + foam wake
    m = np.array([*s.xy(6.5, 7.5)])
    hx, hy = 7.7 * T, 8.7 * T
    gx = m[0] + np.linspace(-15, 15, Q(25, 13))
    gy = m[1] + np.linspace(-12, 13, Q(21, 11))
    near = lambda v: np.clip(np.hypot(np.maximum(np.abs(v[:, 0] - m[0]) - hx, 0), np.maximum(np.abs(v[:, 1] - m[1]) - hy, 0)) / 4.0, 0, 1)
    s.out.append(skin('water', np.array([[(x, y, SEA) for x in gx] for y in gy]), np.tile(V(0, 0, 1), (len(gy), len(gx), 1)), lambda v: .92 * near(v) ** .78, False))

    for i in range(4):
        a, b = P[i], P[(i + 1) % 4]
        t = unit((b - a)[None])[0]
        n = np.array([t[1], -t[0]])
        s.out.append(skin('foam', [np.array([(*(a + n * .03), SEA + .004), (*(b + n * .03), SEA + .004)]), np.array([(*(a + n * .16), SEA + .004), (*(b + n * .16), SEA + .004)])], np.tile(V(0, 0, 1), (2, 2, 1)), .22, False))

    rng = np.random.default_rng(56)
    for i in range(Q(32, 18)):
        x, y = m[0] + rng.uniform(-11.0, 11.0), m[1] + rng.uniform(-9.0, 9.5)
        if abs(x - m[0]) < hx + .5 and abs(y - m[1]) < hy + .4:
            continue
        L, h = rng.uniform(.22, .52), rng.uniform(.014, .024)
        t = np.linspace(-1, 1, Q(7, 4))
        s.out.append(skin('foam', [np.stack([x + t * L / 2, y + .04 * np.cos(t * 1.4) + k * h * (1 - t * t), t * 0 + SEA + .003], 1) for k in (-1, 1)], np.tile(V(0, 0, 1), (2, len(t), 1)), .35, False))

    # Distant soft coastal hills (NO lighthouse — keeps 5-6 distinct from 5-1!)
    shore_y = s.xy(6.5, -6.5)[1]
    sx = m[0] + np.linspace(-16, 16, Q(25, 13))
    hill_p = [[(x, shore_y, SEA - .02) for x in sx], [(x, shore_y + 1.4, SEA + .55 + .45 * math.sin(x * .22) + .22 * math.cos(x * .47)) for x in sx]]
    s.out.append(skin('grass', hill_p, np.tile(V(0, -0.35, 0.94), (2, len(sx), 1)), .35, False))
    s.out.append(skin('road', [[(x, shore_y - .35, SEA + .02) for x in sx], [(x, shore_y + .18, SEA + .05) for x in sx]], np.tile(V(0, 0, 1), (2, len(sx), 1)), .18, False))

    # 3 distinct sea/harbor vignettes right behind the 3 back panoramic windows:
    B = lambda parts, x, zz, yaw=0: s.put(parts, x, zz, SEA, yaw, 'out')
    # Window 1 (left, x≈2.75): navy sailboat + red navigation buoy
    B(S.boat(1.35, 'wain', True), 2.35, -2.10, 12)
    B(S.buoy('red', 1.15), 3.35, -1.65, 0)
    # Window 2 (center, x≈5.45): wooden harbor pier jetty + compact cargo crane
    B(harbor_pier_vignette(), 5.45, -1.70, 0)
    # Window 3 (right, x≈10.35): coastal headland + red tugboat
    B(coastal_headland_vignette(), 10.65, -2.10, 0)
    B(S.boat(1.15, 'red', False), 10.00, -1.35, -14)
    # Side ocean boats visible through left bridge window & side rail
    for x, zz, yaw, L, c, mast in (
        (-2.8, 2.2, 86, 1.35, 'wain', True),
        (16.0, 2.6, 94, 1.35, 'gold', True),
        (-3.2, 9.8, 82, 1.25, 'gold', False),
        (16.2, 10.6, 98, 1.25, 'wain', False),
    ):
        B(S.boat(L, c, mast), x, zz, yaw)
    for x, zz, c in ((-2.2, 6.2, 'red'), (15.4, 6.8, 'gold')):
        B(S.buoy(c, 1.1), x, zz)


SEA = -.36


# ------------------------------------------------------------------ Zone A: cabin dining deck
def shop_5_6_a():
    """cabin dining deck: panoramic ocean windows, captain's helm bridge wall, teak beverage bar wall, slatted pass/buffet counters, compass rose floor inlay"""
    a, b, z0 = 8.5 - DOOR, 8.5 + DOOR, .134
    pts = [
        (b, z0, 0),
        (12.20, z0, .55),
        (12.92, 1.05, 0),
        (13.03, 3.85, 0),
        (13.03, 12.40, 0),
        (-.03, 12.40, 0),
        (-.03, 5.80, 0),
        (.72, z0, .65),
        (a, z0, 0),
    ]
    s = Zone('5-6_a', BAY, MAP_56, (0, 0, 13, 8), pts, False, PAL_56)
    s.name, s.hall = '船艙客席', HALL_56
    g = s.g
    cabin = dict(low=('lap', .42), rail='trim', base=False)

    # ---- Back wall left g(7): 2 LARGE panoramic brass-framed ocean windows (unclipped inside 852x393)
    p = g(7)
    w_l = [
        Hole(s.u(p, 2.75, z0), 1.32, .44, 1.20, .0, (3, 1), 'gold'),
        Hole(s.u(p, 5.55, z0), 1.32, .44, 1.20, .0, (3, 1), 'gold'),
    ]
    s.wall(p, holes=w_l, **cabin)
    for h in w_l:
        s.solid += hang(p, panoramic_frame(1.32, .76, panes=3), h.u, .44)
    s.solid += hang(p, cabin_sconce(), s.u(p, 4.15, z0), 1.08)
    s.solid += hang(p, ship_crest(.26, .28), s.u(p, 4.15, z0), .78)
    s.solid += hang(p, cabin_sconce(), s.u(p, 7.20, z0), 1.08)
    s.solid += hang(p, ferry_nameboard(.64, .18), s.u(p, 7.20, z0), .78)

    # ---- Back wall right g(0): 1 LARGE panoramic harbor window + brass ship's clock
    p = g(0)
    w_r = [Hole(s.u(p, 10.25, z0), 1.06, .44, 1.18, .0, (2, 1), 'gold')]
    s.wall(p, holes=w_r, **cabin)
    s.solid += hang(p, panoramic_frame(1.06, .74, panes=2), w_r[0].u, .44)
    s.solid += hang(p, ship_clock(.105), s.u(p, 11.42, z0), 1.06)

    # Corner arcs & upper right transition
    s.wall(s.arc(1), holes=[], **cabin)
    s.wall(s.arc(7), holes=[], **cabin)

    # ---- Right wall g(1), g(2), g(3): SHIP BEVERAGE BAR (warm teak paneling, ZERO portholes!)
    bar_wall = dict(low=('board', .42), high='wood', rail='gold', base=False)
    s.wall(g(1), holes=[], **bar_wall)
    p = g(2)
    s.wall(p, holes=[], **bar_wall)
    s.solid += hang(p, bar_rack(1.08, .46), s.u(p, 12.97, 2.38), .96)
    s.solid += hang(p, ships_bell(), s.u(p, 12.97, 1.28), 1.06)
    p = g(3)
    s.wall(p, holes=[], **bar_wall)
    s.solid += hang(p, menu_board(.58, .44), s.u(p, 13.03, 4.62), .94)
    s.solid += hang(p, cabin_sconce(), s.u(p, 13.03, 5.55), 1.08)
    s.solid += signal_flags(s, 12.66, 1.15, 12.78, 5.65, z_hi=1.24, n=7, sag=.12)

    # ---- Left wall g(6): CAPTAIN'S BRIDGE (HERO WALL — arch bridge window + helm console + telescope + chart + clock)
    p = g(6)
    bridge_win = Hole(s.u(p, .45, 2.25), 1.32, .56, 1.28, .12, (3, 1), 'gold')
    s.wall(p, holes=[bridge_win], close=(-1,), **cabin)
    s.solid += hang(p, panoramic_frame(1.32, .72, panes=3, arch=.12), bridge_win.u, .56)
    s.solid += hang(p, chart_board(.54, .38), s.u(p, .20, 4.18), .96)
    s.solid += hang(p, ship_clock(.105), s.u(p, .06, 5.10), 1.04)
    s.sun(p, bridge_win, (.55, .10))

    # Hero captain's helm console & brass telescope strictly inside col 0 along angled left wall g(6)
    put_wall(s, g(6), 3.00, helm_console(), off=.01, z=0.0)
    put_wall(s, g(6), 1.65, telescope_tripod(), off=.03, z=0.0)

    # Seam side wall
    p = g(5)
    s.wall(p, holes=[], low=None, tile=('subway', .50, 1.25), base=False)

    # Keep door lintel at 1.24 so arched door frame top stays crisp & unclipped
    s.lintel(1.24)
    s.band([g(0), s.arc(1), g(1), g(2), g(3), g(6), s.arc(7), g(7)], 1.80, 'wain')

    # ---- Dining deck stations matching MAP_56 verbatim
    seam_56(s)
    # Wall counters stay navy blue (cab/cabDoor/top) — distinct from rounded slatted wood counters!
    s.bench(11, 0, 12, 1, 't', 'b', r=.04)
    s.put(S.soda(), 11.5, .42, 0, 0)
    s.bench(12, 1, 13, 2, 'r', 'l', r=.04)
    s.put(S.soda(), 12.60, 1.5, 0, -90)
    s.bench(12, 3, 13, 4, 'r', 'l', r=.04)
    s.put(S.soft_serve(), 12.60, 3.5, 0, -90)
    s.bench(1, 5, 2, 6, '', 'tb', r=.06)
    s.bench(0, 6, 1, 7, 'l', 'r', r=.06)
    s.bench(12, 6, 13, 7, 'r', 'l', r=.06)

    # Buffet counter (=abcd at 7..12, row 5): rounded ends, vertical teak slats, camera-facing brass foot rail + back guard rail
    slatted_counter(s, 7, 5, 12, 6, r=.16, cross=3)
    for x in (8.5, 9.5, 10.5, 11.5):
        s.put(S.pan(.50, .36), x, 5.5, TOP)
    brass_rail(s, 8.2, 11.8, 5.14, h=TOP + .025)
    brass_foot_rail(s, 7.24, 11.76, 5.99, sign=1, h=.11)

    # Unique cabin corners (zero repetition!)
    nook(s, 0, 5, [(suitcases(), .05, .02, 10)], box=(.0, 5, 1.0, 6))
    nook(s, 12, 2, [(marine_floor_lamp(), .04, .0, 0)], box=(12, 2, 13.02, 3))
    nook(s, 12, 4, [(S.coil(.105, 3, .016), .0, .0, 0)], box=(12, 4, 13.02, 5))

    # Warm cabin dome lamps kept slightly forward so they never clip at top edge
    for x, z in ((1.65, .82), (6.55, .74), (10.50, .82)):
        s.put(S.lamp_dome(1.20, .13), x, z)

    ferry_outside(s)
    deck_56(s, lambda x, y: s.inside((x, y)) > -.34)
    # Cabin deck floor inlays: dark teak perimeter border + compass rose at entrance
    deck_inlay(s, 1.08, .66, 11.92, 4.78, w=.09, slot='woodDark', z=.0020)
    compass_rose(s, 8.5, 1.38, r=.50, z=.0026)

    s.tiled(
        [' ' + 'x' * 11 + ' '] + ['x' * 13] * 5 + ['k' * 13] * 9,
        base='paveDeep',
    )
    return s


# ------------------------------------------------------------------ Zone B: galley kitchen
def shop_5_6_b():
    """galley kitchen: asymmetric left prep wall (subway tile + large brass porthole + dish rack) vs right engine bulkhead (slate steel + brass/copper pipes + valves + gauges + voice tube)"""
    pts = [
        (-.03, 6.97, 0),
        (13.03, 6.97, 0),
        (13.03, 14.00, .85),
        (12.00, 15.03, 0),
        (1.00, 15.03, 0),
        (-.03, 14.00, .85),
    ]
    s = Zone('5-6_b', BAY, MAP_56, (0, 7, 13, 8), pts, True, PAL_56)
    s.name, s.hall = '廚房', HALL_56
    g = s.g

    # Partition wall on row 7: doorways (1..3) and (10..12), serving hatch (3.42..9.58)
    p = g(0)
    w = s.partition(
        p,
        [(0.967, 3.033), (9.967, 12.033)],
        (3.42, 9.58),
        tile=None,
        slot='trim',
        posts=4,
        arch=(1.30, .0),
        z1=.96,
    )
    s.solid += K.tiles(p, .0, HIGH - .006, 'board', u0=.02, L=s.u(p, .85, 6.97), seed=11)
    s.solid += K.tiles(p, .0, HIGH - .006, 'board', u0=s.u(p, 12.15, 6.97), L=p.L - .02, seed=13)
    for u, L, z in ((w.u, w.w, .96), (s.u(p, 2.0, 6.97), 2.00 * T, 1.30), (s.u(p, 11.0, 6.97), 2.00 * T, 1.30)):
        s.solid += K.tiles(p, z + .064, HIGH - .006, 'board', u0=u - L / 2 + .06, L=u + L / 2 - .06, seed=int(L * 7))
    s.solid += hang(p, S.awning(4.20, .20, .15, 21, ('trim', 'wain')), s.u(p, 6.5, 6.97), 1.20)
    s.solid += hang(p, S.life_ring(.135, .036), s.u(p, .48, 6.97), 1.12)
    s.solid += hang(p, ship_clock(.110), s.u(p, 12.50, 6.97), 1.12)

    # ---- Left wall g(5): PREP / WASH WALL (white subway tile + ONE large brass porthole >= 60px + utensils + dish rack)
    p = g(5)
    lh = [Hole(s.u(p, -.03, 10.45), .54, .78, 1.32, .27)]
    s.wall(p, holes=lh, low=None, tile=('subway', .0, 9.), base=False)
    s.solid += hang(p, brass_porthole(.27), lh[0].u, 1.05)
    s.solid += hang(
        p,
        S.rail(.76, [(-.26, S.tool('turner', .23)), (-.08, S.tool('ladle')), (.10, S.tool('whisk', .23)), (.26, S.tool('pan', .21))]),
        s.u(p, -.03, 11.72),
        1.08,
    )
    s.solid += hang(p, dish_rack(.64), s.u(p, -.03, 12.76), .98)

    # ---- Right wall g(1): MARINE ENGINE BULKHEAD (NO portholes! steel ribs + brass/copper pipes + red valves + pressure gauges + voice tube)
    p = g(1)
    s.wall(p, holes=[], low=('board', .42), high='brick', rail='metalDark', base=False)
    s.solid += steel_bulkhead_ribs(p, [s.u(p, 13.03, cz) for cz in (9.65, 10.85, 12.05, 13.20)], z0=.42, z1=1.58)
    u_a, u_b = s.u(p, 13.03, 9.25), s.u(p, 13.03, 13.10)
    s.solid += pipe_run(p, u_a, u_b, 1.32, .034, 'gold', flange_n=4)
    s.solid += pipe_run(p, u_a, u_b, 1.16, .019, 'crisp', flange_n=4)
    s.solid += hang(p, valve_wheel(.086, 'red'), s.u(p, 13.03, 10.10), 1.16)
    s.solid += hang(p, valve_wheel(.080, 'red'), s.u(p, 13.03, 12.50), 1.32)
    s.solid += hang(p, pressure_gauge(.100), s.u(p, 13.03, 10.65), .92)
    s.solid += hang(p, pressure_gauge(.088), s.u(p, 13.03, 11.30), .96)
    s.solid += hang(p, voice_tube(), s.u(p, 13.03, 12.15), .98)

    low_segs = [s.arc(2), g(2), g(3), g(4), s.arc(5)]
    for q in low_segs:
        s.wall(q, None, base=False, outer='wainDeep', tall=LOW)
    s.clad(low_segs, .0, LOW - .01, 'board', seed=7, slot='wainDeep')
    eq = .080 / T
    lx, lz = s.cell(g(5).at(0.))
    rx, rz = s.cell(g(1).at(g(1).L))
    ends(s, ((lx - eq, lz), (rx + eq, rz)), slot='wain')
    s.band([g(1), g(5)], 1.80, 'wain')

    seam_56(s)
    # Right breading station Y@(12, 10)
    s.put(S.dredge(), 12.5, 10.5)
    # Front counters row 14: #=C1#2C4#5CY#
    s.bench(1, 14, 4, 15, 'b', 't', r=.05, cross=2)
    s.bench(5, 14, 8, 15, 'b', 't', r=.05, cross=3)
    s.bench(9, 14, 12, 15, 'b', 't', r=.05, cross=2)
    s.put(S.dredge(), 11.5, 14.5)

    # Low maritime steps in # corners & dividers — every corner gets a UNIQUE prop!
    s.step([(-.02, 13.0, 0), (1.0, 13.0, 0), (1.0, 15.02, 0), (-.02, 15.02, 0)], .10)
    s.step([(12.0, 13.0, 0), (13.02, 13.0, 0), (13.02, 15.02, 0), (12.0, 15.02, 0)], .10)
    s.step([(4.0, 14.0, 0), (5.0, 14.0, 0), (5.0, 15.02, 0), (4.0, 15.02, 0)], .10)
    s.step([(8.0, 14.0, 0), (9.0, 14.0, 0), (9.0, 15.02, 0), (8.0, 15.02, 0)], .10)
    s.put(cowl_vent(.92), .48, 13.52, .10, -45)
    s.put(cowl_vent(.92), 12.52, 13.52, .10, 45)
    s.put(mop_bucket(), .48, 14.42, .10, 20)
    s.put(S.crate(.32, .22, .15, fill='bottle', seed=3), 12.48, 14.22, .10, -14)
    s.put(S.sack(.78, full='crisp'), 12.52, 14.62, .10, 18)
    s.put(tool_chest(), 4.50, 14.48, .10, 0)
    s.put(galley_kettle_caddy(), 8.50, 14.48, .10, -8)

    ferry_outside(s)
    deck_56(s)
    # Deep navy perimeter tile band framing the galley floor
    deck_inlay(s, 1.16, 8.16, 11.84, 13.78, w=.14, slot='wain', z=.0022)
    s.tiled(['x' * 13] * 6 + ['k' * 13] * 9, base='paveDeep')
    return s
