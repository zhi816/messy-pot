"""5-6 (ferry feast): a bright cabin dining deck with brass portholes and teak planks, a galley behind it with white marine cowl vents. Two rooms, see shop_zones.py. Everything in cells of the whole map."""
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

# Cream-white cabin planks, deep navy waist band, light teak deck, brass portholes (distinct from 5-5 coral shutters & dark pier planks)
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


def brass_porthole(r=.155):
    """flat: a round ferry cabin window framed in brass with rivets. Hole uses rise = r."""
    out = [
        solid(
            'gold',
            disc(r, Q(32, 12)),
            Q(
                [
                    (-.036, 0, 1, 0),
                    (-.034, .020, .8, .6),
                    (-.020, .032, .2, 1),
                    (-.004, .026, -.6, .8),
                    (.006, .012, -1, .2),
                    (.006, -.160, -1, 0),
                ],
                [
                    (-.036, 0, 1, .1),
                    (-.022, .030, .2, 1),
                    (.006, .014, -.8, .6),
                    (.006, -.160, -1, 0),
                ],
            ),
            mix=.15,
        )
    ]
    e = r + .004
    for q in (1, -1):
        a = np.linspace(-math.pi / 2, 0, Q(9, 3) + 1)
        out.append(
            cap(
                'wainDeep',
                np.vstack(
                    [[(q * e, -e, .0005)], np.stack([q * np.cos(a) * r, np.sin(a) * r, a * 0 + .0005], 1)]
                ),
            )
        )
    for i in range(Q(8, 0)):
        a = i * math.tau / 8 + .2
        out.append(blob('lampDeep', (math.cos(a) * (r + .020), math.sin(a) * (r + .020), .029), (.007, .007, .006), 8, 3, low=0.0, mix=0))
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
    # Curved scoop cowl turning smoothly from +z up to -y forward (exact circular Frenet frame)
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
    # Close the open horn mouth using the exact last ring G[-1] (zero gap!) + lip ring
    pts = G[-1]
    mouth = cap(throat, pts, (0, -1, 0), mix=.45)
    mf0 = mouth.f[0]
    if np.dot(np.cross(mouth.v[mf0[1]] - mouth.v[mf0[0]], mouth.v[mf0[2]] - mouth.v[mf0[0]]), (0, -1, 0)) < 0:
        mouth.f = mouth.f[:, ::-1]
    out.append(mouth)
    lip = np.array(pts)
    out.append(rope(slot, lip, np.repeat(V(0, -1, 0)[None], len(lip), 0), .012 * s, Q(7, 4), mix=.08))
    # Brass collar ring around pipe neck (top -> bottom)
    out.append(
        lathe('gold', [(r * 1.08, h * .60), (r * 1.08, h * .52)], Q(16, 8), mix=.1)
    )
    return out


def cabin_sconce():
    """flat: compact brass ship wall lamp"""
    return [
        dot('gold', (0, 0), .048, .016, Q(14, 7), .1),
        blob('bulb', (0, -.018, .042), (.030, .036, .034), Q(12, 6), Q(6, 3), low=-.2, mix=0),
        cap('gold', [(-.040, .016, .054), (.040, .016, .054), (.028, .044, .054), (-.028, .044, .054)], (0, 0, 1), .1),
    ]


def chart_board(w=.52, h=.38):
    """flat: framed nautical bay chart with compass dot and dashed route"""
    out = framed(w, h, .022, .028, slot='gold', face='tile', mix=.05)
    z = .022 * .35 + .002
    out.append(quad('water', [(-w * .38, -h * .28, z), (w * .38, -h * .28, z), (w * .38, h * .28, z), (-w * .38, h * .28, z)], (0, 0, 1), .15))
    out.append(cap('grass', [(-w * .38, h * .28, z + .001), (-w * .08, h * .28, z + .001), (-w * .16, h * .06, z + .001), (-w * .38, h * .10, z + .001)], (0, 0, 1), .2))
    out.append(ring2('gold', (w * .20, -h * .10), .048, .010, z + .002, n=Q(16, 8)))
    out.append(line('red', [(-w * .22, -h * .14), (-w * .05, .0), (w * .08, h * .12)], .012, z + .002))
    return out


def brass_rail(s, x0, x1, z_line, h=.38):
    """brass guard rail posts + horizontal bar along a cabin buffet edge"""
    xs = np.linspace(x0, x1, 4)
    for x in xs:
        s.put([lathe('gold', [(0, TOP), (.014, TOP), (.014, h), (.020, h + .018), (0, h + .022)], Q(10, 6))], x, z_line)
    a, b = s.xy(x0, z_line), s.xy(x1, z_line)
    s.solid.append(post('gold', (a[0], a[1], h - .02), (b[0], b[1], h - .02), .010, .010, Q(8, 4), k=2))


def seam_56(s):
    """row 7 shared by cabin dining deck and galley"""
    s.bench(3, 7, 10, 8, face='b', r=.08, cross=3)
    s.bench(0, 9, 1, 13, 'l', 'r', r=.06, cross=3)
    s.bench(12, 9, 13, 13, 'r', 'l', r=.06, cross=2)
    s.bench(4, 13, 5, 14, '', 'lrtb', r=.07)
    nook(
        s,
        0,
        7,
        [(S.coil(.13, 3, .019), -.08, -.16, 0), (S.lantern(.95), .14, .22, 0)],
        box=(-.02, 7, 1, 8),
    )
    nook(
        s,
        12,
        7,
        [(S.barrel(.145, .32), .06, -.16, 0), (S.float_ball(.064, 'gold'), -.14, .24, 0)],
        box=(12, 7, 13.02, 8),
    )


def deck_56(s, keep=lambda x, y: True):
    """light teak cabin floorboards in the dining deck; clean kitchen tiles behind"""
    S.planks(s, -.03, -.03, 13.03, 6.0, 'x', w=.20, z=0.0, slots=('pave', 'paveB'), seed=11, long=(1.8, 3.1), gap=.006, keep=keep)


def ferry_outside(s):
    """outer teak deck walkway, cream-navy gunwale, brass rail, sea with white wake, distant hilly bay shore"""
    z = -.012
    x0, x1, z0, z1 = -1.25, 14.25, -.75, 16.35
    S.planks(s, x0, -.05, .02, z1 - .9, 'z', w=.21, z=z, slots=('road', 'line'), seed=21, long=(9, 9), to='out')
    S.planks(s, 12.98, -.05, x1, z1 - .9, 'z', w=.21, z=z, slots=('road', 'line'), seed=22, long=(9, 9), to='out')
    S.planks(s, x0, z0, x1, -.05, 'x', w=.21, z=z, slots=('road', 'line'), seed=23, long=(9, 9), to='out')
    S.planks(s, x0, z1 - .9, x1, z1, 'x', w=.21, z=z, slots=('road', 'line'), seed=24, long=(9, 9), to='out')
    s.out.append(ground(s, 'roadDeep', [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], z - .010, mix=.45))

    # Hull gunwale wall (solid cream-and-navy parapet wrapping perimeter deck: outer + inner + top cap so zero back-faces)
    P = [s.xy(*q) for q in ((x0, z1), (x1, z1), (x1, z0), (x0, z0))]
    gw = .06
    for i in range(4):
        a, b = P[i], P[(i + 1) % 4]
        t = unit((b - a)[None])[0]
        no = V(t[1], -t[0], 0)
        ni = -no
        ai, bi = a + ni[:2] * gw, b + ni[:2] * gw
        # outer face (normals out)
        s.out.append(skin('wain', [np.array([(*a, z + .14), (*b, z + .14)]), np.array([(*a, z - .16), (*b, z - .16)])], [[no, no]] * 2, np.array([.0, .0, .45, .45]), False))
        s.out.append(skin('trim', [np.array([(*a, z + .20), (*b, z + .20)]), np.array([(*a, z + .14), (*b, z + .14)])], [[no, no]] * 2, np.array([.0, .0, .15, .15]), False))
        # inner face (normals in)
        s.out.append(skin('wain', [np.array([(*bi, z + .14), (*ai, z + .14)]), np.array([(*bi, z - .02), (*ai, z - .02)])], [[ni, ni]] * 2, np.array([.0, .0, .35, .35]), False))
        s.out.append(skin('trim', [np.array([(*bi, z + .20), (*ai, z + .20)]), np.array([(*bi, z + .14), (*ai, z + .14)])], [[ni, ni]] * 2, np.array([.0, .0, .15, .15]), False))
        # top cap (normal up)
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

    # Wake foam along ferry flanks
    for i in range(4):
        a, b = P[i], P[(i + 1) % 4]
        t = unit((b - a)[None])[0]
        n = np.array([t[1], -t[0]])
        s.out.append(skin('foam', [np.array([(*(a + n * .03), SEA + .004), (*(b + n * .03), SEA + .004)]), np.array([(*(a + n * .16), SEA + .004), (*(b + n * .16), SEA + .004)])], np.tile(V(0, 0, 1), (2, 2, 1)), .22, False))

    rng = np.random.default_rng(56)
    for i in range(Q(36, 22)):
        x, y = m[0] + rng.uniform(-11.0, 11.0), m[1] + rng.uniform(-9.0, 9.5)
        if abs(x - m[0]) < hx + .5 and abs(y - m[1]) < hy + .4:
            continue
        L, h = rng.uniform(.22, .52), rng.uniform(.014, .024)
        t = np.linspace(-1, 1, Q(7, 4))
        s.out.append(skin('foam', [np.stack([x + t * L / 2, y + .04 * np.cos(t * 1.4) + k * h * (1 - t * t), t * 0 + SEA + .003], 1) for k in (-1, 1)], np.tile(V(0, 0, 1), (2, len(t), 1)), .35, False))

    # Distant hilly shoreline beyond the far horizon (behind row 0) + tiny lighthouse
    shore_y = s.xy(6.5, -6.5)[1]
    sx = m[0] + np.linspace(-16, 16, Q(25, 13))
    hill_p = [[(x, shore_y, SEA - .02) for x in sx], [(x, shore_y + 1.4, SEA + .55 + .45 * math.sin(x * .22) + .22 * math.cos(x * .47)) for x in sx]]
    s.out.append(skin('grass', hill_p, np.tile(V(0, -0.35, 0.94), (2, len(sx), 1)), .35, False))
    s.out.append(skin('road', [[(x, shore_y - .35, SEA + .02) for x in sx], [(x, shore_y + .18, SEA + .05) for x in sx]], np.tile(V(0, 0, 1), (2, len(sx), 1)), .18, False))
    # Tiny distant lighthouse on the bay hill
    lh_x, lh_y = s.xy(11.5, -6.8)
    s.out += move(
        [
            lathe('trim', [(0, 1.3), (.18, 1.3), (.26, .0)], Q(12, 8)),
            lathe('wain', [(.22, .65), (.24, .38)], Q(12, 8)),
            lathe('red', [(.0, 1.56), (.22, 1.38), (.20, 1.30)], Q(12, 8)),
            blob('bulb', (0, 0, 1.34), (.10, .10, .08), Q(8, 5), Q(5, 3), low=-1, mix=0),
        ],
        np.eye(3),
        (lh_x, lh_y, SEA + .42),
    )

    # Distant sailboats/buoys on open water
    B = lambda parts, x, zz, yaw=0: s.put(parts, x, zz, SEA, yaw, 'out')
    for x, zz, yaw, L, c, mast in (
        (-3.2, 2.2, 86, 1.35, 'wain', True),
        (16.2, 2.6, 94, 1.35, 'red', True),
        (-3.4, 9.8, 82, 1.25, 'gold', False),
        (16.2, 10.6, 98, 1.25, 'wain', False),
        (4.2, -3.2, 4, 1.25, 'trim', True),
    ):
        B(S.boat(L, c, mast), x, zz, yaw)
    for x, zz, c in ((-2.4, 6.2, 'red'), (15.4, 6.8, 'gold')):
        B(S.buoy(c, 1.1), x, zz)


SEA = -.36


def shop_5_6_a():
    """cabin dining deck: rounded corners, side walls gently tapering inward, brass portholes, wheel, life buoy, light teak deck"""
    a, b, z0 = 8.5 - DOOR, 8.5 + DOOR, .134
    # Rounded bow-like corners without pointing into a sharp prow; gently tapered upper side walls clearing L@(11,0), L@(12,1), I@(12,3)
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

    # Back wall left of door: row of 3 round brass-framed portholes
    p = g(7)
    p_holes = [Hole(s.u(p, x, z0), .34, .88, 1.22, .17) for x in (2.35, 4.35, 6.35)]
    s.wall(p, holes=p_holes, **cabin)
    for h in p_holes:
        s.solid += hang(p, brass_porthole(.17), h.u, 1.05)
    s.solid += hang(p, S.wheel(.23, 'wood'), s.u(p, 5.35, z0), 1.38)
    s.solid += hang(p, chart_board(.48, .36), s.u(p, 3.35, z0), 1.38)
    s.solid += hang(p, cabin_sconce(), s.u(p, 7.35, z0), 1.26)

    # Back wall right of door (near L@(11,0)): brass porthole + life buoy
    p = g(0)
    h_r = Hole(s.u(p, 10.25, z0), .32, .94, 1.26, .16)
    s.wall(p, holes=[h_r], **cabin)
    s.solid += hang(p, brass_porthole(.16), h_r.u, 1.10)
    s.solid += hang(p, S.life_ring(.145, .038), s.u(p, 11.45, z0), 1.36)

    # Rounded top-right & top-left corner arcs + tapered right upper wall + straight right lower wall
    s.wall(s.arc(1), holes=[], **cabin)
    s.wall(s.arc(7), holes=[], **cabin)
    s.wall(g(1), holes=[], **cabin)
    p = g(2)
    rp_holes = [Hole(s.u(p, 12.97, 2.35), .32, .94, 1.26, .16)]
    s.wall(p, holes=rp_holes, **cabin)
    s.solid += hang(p, brass_porthole(.16), rp_holes[0].u, 1.10)
    p = g(3)
    rw_holes = [Hole(s.u(p, 13.03, 5.20), .32, .94, 1.26, .16), Hole(s.u(p, 13.03, 9.20), .84, .74, 1.60, .0, (2, 1), 'gold')]
    s.wall(p, holes=rw_holes, **cabin)
    s.solid += hang(p, brass_porthole(.16), rw_holes[0].u, 1.10)
    s.solid += hang(p, S.life_ring(.145, .038), s.u(p, 13.03, 4.45), 1.10)

    # Tapered left wall: two brass portholes + anchor
    p = g(6)
    lw_holes = [Hole(s.u(p, .50, 1.85), .32, .94, 1.26, .16), Hole(s.u(p, .22, 4.10), .32, .94, 1.26, .16)]
    s.wall(p, holes=lw_holes, close=(-1,), **cabin)
    for h in lw_holes:
        s.solid += hang(p, brass_porthole(.16), h.u, 1.10)
    s.solid += hang(p, S.anchor(.42, 'wainDeep'), s.u(p, .36, 3.00), 1.14)
    s.sun(p, lw_holes[0], (.55, .10))

    # Seam side wall
    p = g(5)
    s.wall(p, holes=[], low=None, tile=('subway', .50, 1.25), base=False)

    s.lintel(1.24)
    s.band([g(0), s.arc(1), g(1), g(2), g(3), g(6), s.arc(7), g(7)], 1.80, 'wain')

    # Dining deck stations matching MAP_56 verbatim
    seam_56(s)
    # L@(11, 0) & L@(12, 1) cola dispensers, I@(12, 3) ice-cream dispenser
    s.bench(11, 0, 12, 1, 't', 'b', r=.04)
    s.put(S.soda(), 11.5, .42, 0, 0)
    s.bench(12, 1, 13, 2, 'r', 'l', r=.04)
    s.put(S.soda(), 12.60, 1.5, 0, -90)
    s.bench(12, 3, 13, 4, 'r', 'l', r=.04)
    s.put(S.soft_serve(), 12.60, 3.5, 0, -90)
    # Counters (1,5), D@(0,6), D@(12,6)
    s.bench(1, 5, 2, 6, '', 'tb', r=.06)
    s.bench(0, 6, 1, 7, 'l', 'r', r=.06)
    s.bench(12, 6, 13, 7, 'r', 'l', r=.06)
    # Buffet counter (=abcd at 7..12, row 5) with 4 warming pans & brass guard rail
    s.bench(7, 5, 12, 6, 'r', 'tb', r=.06, cross=3, body='cabDeep', top='top')
    for x in (8.5, 9.5, 10.5, 11.5):
        s.put(S.pan(.50, .36), x, 5.5, TOP)
    brass_rail(s, 8.2, 11.8, 5.06)

    # Nooks (clearly non-usable props, never counters)
    nook(s, 0, 5, [(S.barrel(.14, .32), .08, -.08, 0)], box=(.0, 5, 1.0, 6))
    nook(s, 12, 2, [(S.lantern(.95), .05, .0, 0)], box=(12, 2, 13.02, 3))
    nook(s, 12, 4, [(S.coil(.10, 3, .016), .0, .0, 0)], box=(12, 4, 13.02, 5))

    # Warm cabin dome lamps along upper wall corners
    for x, z in ((1.65, .75), (6.55, .65), (10.50, .75)):
        s.put(S.lamp_dome(1.24, .14), x, z)

    ferry_outside(s)
    deck_56(s, lambda x, y: s.inside((x, y)) > -.34)
    s.tiled(
        [' ' + 'x' * 11 + ' '] + ['x' * 13] * 5 + ['k' * 13] * 9,
        base='paveDeep',
    )
    return s


def shop_5_6_b():
    """galley kitchen: rounded stern corners, cream-navy cabin planks, white subway tiles, white marine cowl vents"""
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

    # Partition wall on row 7: doorways (1..3) and (10..12), serving hatch (3.30..9.70)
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
    # Navy cabin planks on the wide outer wall ends and cleanly above the hatch/doorways (no trim overlap)
    s.solid += K.tiles(p, .0, HIGH - .006, 'board', u0=.02, L=s.u(p, .85, 6.97), seed=11)
    s.solid += K.tiles(p, .0, HIGH - .006, 'board', u0=s.u(p, 12.15, 6.97), L=p.L - .02, seed=13)
    for u, L, z in ((w.u, w.w, .96), (s.u(p, 2.0, 6.97), 2.00 * T, 1.30), (s.u(p, 11.0, 6.97), 2.00 * T, 1.30)):
        s.solid += K.tiles(p, z + .064, HIGH - .006, 'board', u0=u - L / 2 + .06, L=u + L / 2 - .06, seed=int(L * 7))
    s.solid += hang(p, S.awning(4.20, .20, .15, 21, ('trim', 'wain')), s.u(p, 6.5, 6.97), 1.20)
    s.solid += hang(p, S.life_ring(.135, .036), s.u(p, .48, 6.97), 1.12) + hang(p, S.wheel(.20, 'wood'), s.u(p, 12.50, 6.97), 1.14)

    full = dict(low=None, tile=('subway', .0, 9.), base=False)
    p = g(5)
    lh = [Hole(s.u(p, -.03, 10.20), .32, .94, 1.26, .16), Hole(s.u(p, -.03, 12.40), .32, .94, 1.26, .16)]
    s.wall(p, holes=lh, **full)
    for h in lh:
        s.solid += hang(p, brass_porthole(.16), h.u, 1.10)
    s.solid += hang(p, S.rail(.76, [(-.26, S.tool('turner', .23)), (-.08, S.tool('ladle')), (.10, S.tool('whisk', .23)), (.26, S.tool('pan', .21))]), s.u(p, -.03, 11.30), 1.10)

    p = g(1)
    rh = [Hole(s.u(p, 13.03, 10.20), .32, .94, 1.26, .16), Hole(s.u(p, 13.03, 12.40), .32, .94, 1.26, .16)]
    s.wall(p, holes=rh, **full)
    for h in rh:
        s.solid += hang(p, brass_porthole(.16), h.u, 1.10)
    s.solid += hang(p, S.shelf(.82, [(-.28, S.jar(.040, .085, fill='gold')), (-.14, S.jar(.040, .072, fill='crisp')), (.04, S.bowls(4)), (.24, S.plates(5))]), s.u(p, 13.03, 11.30), .96)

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

    # Low maritime steps in # corners & dividers — white cowl vents stand cleanly in stern corners
    s.step([(-.02, 13.0, 0), (1.0, 13.0, 0), (1.0, 15.02, 0), (-.02, 15.02, 0)], .10)
    s.step([(12.0, 13.0, 0), (13.02, 13.0, 0), (13.02, 15.02, 0), (12.0, 15.02, 0)], .10)
    s.step([(4.0, 14.0, 0), (5.0, 14.0, 0), (5.0, 15.02, 0), (4.0, 15.02, 0)], .10)
    s.step([(8.0, 14.0, 0), (9.0, 14.0, 0), (9.0, 15.02, 0), (8.0, 15.02, 0)], .10)
    s.put(cowl_vent(.92), .48, 13.52, .10, -45)
    s.put(cowl_vent(.92), 12.52, 13.52, .10, 45)
    s.put(S.coil(.10, 3, .016), .46, 14.42, .10)
    s.put(S.sack(.95, full='crisp'), 12.50, 14.36, .10)
    for dx, dz, sl in ((-.16, -.16, 'gold'), (.16, -.14, 'gold'), (.0, .14, 'red')):
        s.put(S.oil_can(sl), 4.5 + dx, 14.48 + dz, .10, 20 * dx)
    for dx, dz, sl in ((-.16, -.14, 'gold'), (.16, .10, 'wain')):
        s.put(S.oil_can(sl), 8.5 + dx, 14.48 + dz, .10, -15 * dx)

    ferry_outside(s)
    deck_56(s)
    s.tiled(['x' * 13] * 6 + ['k' * 13] * 9, base='paveDeep')
    return s
