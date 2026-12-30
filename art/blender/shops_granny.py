"""阿嬤自助餐（Granny Buffet）獨立建模腳本：3-1 到 3-6 精細版。

設計原則：
- 六間外觀、牆體、地板、主色、招牌物件、店外場景各自完全獨立，絕不共用樣板。
- 地圖格子、T 垃圾桶、走道、設備位置 100% 照 docs/levels/data/3-*.json。
- T 格完全留空（地板完整、無檯面覆蓋）；地板無分隔線、無鑲邊框。
- 招牌全純圖形（無文字、無真實品牌）；牆、屋簷、燈不擋廚師、客人與出餐口。
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shop_parts_5 as S
import shopkit as K
from chef_common import Part, write_glb
from dining import LIGHT, P_, Q, T, cap, disc, move, post, rect, rope, skin, slab, solid, turn
from sdf import V, smoothstep, unit
from shop_base import HIGH, LOW, Shop, ground, lawn, paving, slabs, strip
from shopkit import Arc, Hole, TH, TOP, hang, lid, run
import shops as SH

VENUE = 'granny-buffet'
WALL_H = 2.02


# ------------------------------------------------------------------ generic clean geometry helpers
def box3(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=.06, bottom=False):
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    out = [
        S.quad(slot, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), mix * .5),
        S.quad(slot, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), mix),
        S.quad(slot, [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], (0, 1, 0), mix * 1.4),
        S.quad(slot, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), mix * 1.2),
        S.quad(slot, [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], (-1, 0, 0), mix * 1.2),
    ]
    if bottom:
        out.append(S.quad(slot, [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], (0, 0, -1), mix * 1.8))
    return out


def wbox(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=.06):
    return box3(slot, sx, sy, sz, cx, cy, cz, mix, bottom=False)


def wbox_b(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=.06):
    return box3(slot, sx, sy, sz, cx, cy, cz, mix, bottom=True)


def cyl_z(slot, r, h, n=24, cx=0.0, cy=0.0, cz=0.0, mix=.06, cap_bot=False):
    n = Q(n, max(8, int(round(n * .6))))
    out = [S.lathe(slot, [(r, cz + h), (r, cz)], n, (cx, cy, 0), mix=mix)]
    out.append(S.dot(slot, (cx, cy), r, cz + h, n, mix * .5))
    if cap_bot:
        out.append(move([S.dot(slot, (0, 0), r, 0, n, mix * 1.5)], np.diag([1., -1., -1.]), (cx, cy, cz)))
    return out


def rot_x(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array([[1., 0., 0.], [0., c, -s], [0., s, c]])


def rot_y(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0., s], [0., 1., 0.], [-s, 0., c]])


def poly_ccw(s, slot, pts_cell, z_h, mix=.04):
    pts = [s.xy(x, z) for x, z in pts_cell]
    a2 = sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))
    if a2 < 0:
        pts = pts[::-1]
    return cap(slot, [(x, y, z_h) for x, y in pts], (0, 0, 1), mix)


def counter_rimmed(s, pts_cell_r, body='cab', top='top', rim='knob', front='cabDoor', slats_slot=None):
    pts = [(*s.xy(x, z), r * T) for x, z, r in pts_cell_r]
    a2 = sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))
    if a2 < 0:
        pts = pts[::-1]
    O = K.plan(pts)
    s.counter(None, O=O, body=body, top=top, front=front, doors=())
    # 實心封閉 C 型外凸收邊，上下收進檯面 bevel 內，絕無背面洞！
    s.solid.append(solid(rim, O, [(.028, TOP - .060, 0, -1), (-.008, TOP - .054, 1, -.15), (-.008, TOP - .028, 1, .15), (.024, TOP - .022, .2, 1)], .06))
    if slats_slot:
        s.solid += K.slats(O, .064, TOP - .062, .034, pitch=.145, slot=slats_slot, gap=.010)
    return O


def cab_door(kind, w=.58, h=.29, panel='cabDoor', frame='cab', accent='woodPale', metal='knob'):
    out = []
    if kind == 'single':
        t = .046
        out += [
            *box3(panel, w - t * 1.4, .012, h - t * 1.4, 0, -.004, .262, .04),
            *box3(frame, w, .018, t, 0, -.008, .262 + h / 2 - t / 2, .06),
            *box3(frame, w, .018, t, 0, -.008, .262 - h / 2 + t / 2, .10),
            *box3(frame, t, .018, h - 2 * t, -w / 2 + t / 2, -.008, .262, .07),
            *box3(frame, t, .018, h - 2 * t, w / 2 - t / 2, -.008, .262, .07),
            *box3(metal, .112, .014, .014, 0, -.024, .346, .04),
        ]
    elif kind == 'drawers':
        out += box3('woodDark', w - .012, .008, h - .006, 0, -.002, .262, .24)
        dh = (h - .022) / 3
        for i in range(3):
            zc = .262 - h / 2 + dh / 2 + i * (dh + .011)
            out += box3(frame, w, .016, dh, 0, -.007, zc, .06)
            out += box3(accent if i % 2 == 0 else panel, w - .038, .018, dh - .022, 0, -.010, zc, .04)
            out += box3(metal, .10, .014, .016, 0, -.023, zc + .004, .04)
    elif kind == 'double':
        out += box3('woodDark', .014, .010, h - .010, 0, -.003, .262, .26)
        sw, t = (w - .016) / 2, .036
        for sx in (-1, 1):
            cx = sx * (sw / 2 + .008)
            out += [
                *box3(panel, sw - t * 1.4, .012, h - t * 1.4, cx, -.004, .262, .04),
                *box3(frame, sw, .018, t, cx, -.008, .262 + h / 2 - t / 2, .06),
                *box3(frame, sw, .018, t, cx, -.008, .262 - h / 2 + t / 2, .10),
                *box3(frame, t, .018, h - 2 * t, cx - sw / 2 + t / 2, -.008, .262, .07),
                *box3(frame, t, .018, h - 2 * t, cx + sw / 2 - t / 2, -.008, .262, .07),
                *box3(metal, .016, .018, .048, sx * .030, -.022, .308, .04),
            ]
    else:
        t = .026
        out += [
            *box3('woodDark', w, .008, h, 0, -.002, .262, .28),
            *box3(frame, w, .024, t, 0, -.012, .262 + h / 2 - t / 2, .06),
            *box3(frame, w, .024, t, 0, -.012, .262 - h / 2 + t / 2, .10),
            *box3(accent, t, .024, h - 2 * t, -w / 2 + t / 2, -.012, .262, .08),
            *box3(accent, t, .024, h - 2 * t, w / 2 - t / 2, -.012, .262, .08),
            *box3(accent, w - 2 * t, .026, .020, 0, -.013, .262, .05),
        ]
        S_y = np.diag([.054, .013, 1.0])
        for dx, hh in ((-.13, .064), (.02, .050)):
            out += move(cyl_z('trim', 1.0, hh, 16, 0, 0, .148, .03), S_y, (dx, -.016, 0))
            out += move(cyl_z('trim', .75, .040, 14, 0, 0, .274, .04), S_y, (dx, -.016, 0))
        out += box3(accent, .13, .018, .052, .17, -.016, .175, .05)
    return out


def mount_doors(s, spec, panel='cabDoor', frame='cab', accent='woodPale', metal='knob'):
    for x, z, yaw, kind, w in spec:
        cx, cy = s.xy(x, z)
        s.solid += move(cab_door(kind, w, .29, panel, frame, accent, metal), turn(math.radians(yaw)), (cx, cy, 0))


def pass_tray(s, col, row, rim='cloth', base='trim', stripe='gold'):
    cx, cy = s.xy(col + .5, row + .5)
    s.solid += [
        *wbox(rim, .58, .44, .008, cx, cy, TOP + .004, .03),
        *wbox(base, .52, .38, .010, cx, cy, TOP + .0055, .02),
        *wbox(stripe, .44, .042, .011, cx, cy - .12, TOP + .0068, .02),
    ]


# ==================================================================
# 3-1 第一盤菜（8×6，阿嬤老家客廳改的小店，暖黃配紅：
# 客人在後面 row 0，後牆矮開零擋臉！木窗花、磨石子地、老電視、日曆、竹椅、左前大圓角！）
# ==================================================================
MAP_31 = [
    '#P=PP=T#',
    '=......=',
    'D......D',
    '=......=',
    '1......2',
    '#CC=KSK#',
]

PAL_31 = dict(
    wall='#cfb982',         # 阿嬤家暖黃粉刷牆（溫潤不刺眼）
    wallDeep='#ae965c',
    wain='#915430',         # 紅褐色老檜木腰牆
    wainB='#a8673e',
    wainDeep='#61341b',
    trim='#d4cbb8',         # 柔米白舊漆線板
    trimDeep='#b8aa90',
    reveal='#cbb990',
    cap='#663b22',          # 深檜木門窗框
    capDeep='#402211',
    tile='#d4cab8',         # 溫潤米灰磨石子基底（均亮 168～172）
    tileB='#b36e4b',        # 紅磚色碎石子
    grout='#9c9384',
    brick='#d18e72',        # 老院子暖赤紅磚（均亮 168～172）
    brickB='#c48064',
    brickDeep='#7a402d',
    mortar='#bfb29f',
    kick='#3e291d',
    cab='#ab3f30',          # 主角阿嬤喜氣紅木櫥櫃框
    cabDeep='#78281d',
    cabDoor='#cfbfa2',      # 暖奶油木門板
    top='#c4b49e',          # 磨石子檯面／淺石面
    topDeep='#8f826f',
    wood='#ad7d48',         # 溫潤竹椅／老電視木殼
    woodDark='#6b4825',
    woodPale='#c7ab7c',
    knob='#c99a42',         # 古銅金旋鈕與門把
    glass='#b8ccc2',
    glassDeep='#84a194',
    shine='#d6d1c4',
    metal='#b5bcbf',
    metalDark='#636a6e',
    iron='#30302e',
    lamp='#bf4935',         # 復古紅琺瑯吊燈
    lampDeep='#872d1e',
    bulb='#e6d496',
    gold='#d4a644',
    crisp='#b57634',
    ember='#cb5532',
    cloth='#b53d30',        # 阿嬤大紅花布／日曆紅頭
    red='#bd3a2b',
    petalA='#d6968c',
    petalB='#e0cd92',
    petalC='#988eb4',
    water='#7da3ad',
    waterDeep='#4f7580',
    foam='#d4cfc4',
    slate='#2e3633',        # 老電視黑玻璃螢幕
    chalk='#cfc8b8',
    rope='#bba276',
    pot='#b56f49',
    potDeep='#804629',
    leaf='#558544',
    leafDark='#345828',
    leafB='#79a45d',
    pave='#b0a596',         # 老家前院水泥石板地
    paveB='#9e9384',
    paveDeep='#7d7367',
    road='#6e6860',
    roadDeep='#524e48',
    line='#cfc8ba',
    grass='#6c904b',
    grassDeep='#4a6630',
)

HALL_31 = dict(tileA='#e5decf', tileB='#d6cebe', grout='#b5ac9c')


def _leaf_blade_g(slot, base, yaw, length, width, rise, droop=0.05, fold=0.02):
    ca, sa = math.cos(yaw), math.sin(yaw)
    d = np.array([ca, sa, 0.0], dtype=np.float64)
    side = np.array([-sa, ca, 0.0], dtype=np.float64)
    up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    p0 = np.array(base, dtype=np.float64)
    mid = p0 + d * (length * 0.48) + up * (rise * 0.88)
    ml = mid + side * (width * 0.5) + up * fold
    mr = mid - side * (width * 0.5) + up * fold
    tip = p0 + d * length + up * (rise - droop)
    vs = np.array([p0, ml, mr, mid, tip], dtype=np.float64)
    fs = np.array([[0, 3, 1], [0, 2, 3], [3, 4, 1], [3, 2, 4]], dtype=np.int32)
    ns = np.tile(up, (5, 1))
    return [P_(slot, vs, fs, ns, 0.06), P_(slot, vs - up * 0.004, fs[:, ::-1], -ns, 0.16)]


def _star_flower_g(slot, center, r=0.056, center_slot='gold', yaw0=0.0):
    c = np.array(center, dtype=np.float64)
    vs, fs = [c], []
    for i in range(5):
        a = yaw0 + i * (math.tau / 5)
        tip = c + np.array([math.cos(a) * r, math.sin(a) * r, r * 0.22])
        pl = c + np.array([math.cos(a - 0.34) * r * 0.50, math.sin(a - 0.34) * r * 0.50, r * 0.11])
        pr = c + np.array([math.cos(a + 0.34) * r * 0.50, math.sin(a + 0.34) * r * 0.50, r * 0.11])
        bi = len(vs); vs.extend([pl, tip, pr])
        fs.extend([[0, bi, bi + 1], [0, bi + 1, bi + 2]])
    up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    vs_a, fs_a = np.array(vs), np.array(fs, dtype=np.int32)
    ns_a = np.tile(up, (len(vs), 1))
    cr = r * 0.28
    cv = np.array([c + [-cr, -cr, 0.006], c + [cr, -cr, 0.006], c + [cr, cr, 0.006], c + [-cr, cr, 0.006]], dtype=np.float64)
    cf = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
    cn = np.tile(up, (4, 1))
    return [P_(slot, vs_a, fs_a, ns_a, 0.02),
            P_(slot, vs_a - up * 0.004, fs_a[:, ::-1], -ns_a, 0.12),
            P_(center_slot, cv, cf, cn, 0.0),
            P_(center_slot, cv - up * 0.004, cf[:, ::-1], -cn, 0.08)]


def leafy_flower_cluster_g(at=(0, 0, 0), r=0.20, h=0.20, flower_slot='petalA', seed=0):
    out = []
    ox, oy, oz = at
    for i in range(6):
        out += _leaf_blade_g(('leafDark', 'leaf')[i % 2], (ox, oy, oz), seed + i * (math.tau / 6), r, r * 0.52, h * 0.62, droop=h * 0.20, fold=r * 0.11)
    for j in range(3):
        out += _leaf_blade_g('leafB', (ox, oy, oz + 0.014), seed + (j + 0.5) * (math.tau / 3), r * 0.72, r * 0.44, h * 0.98, droop=h * 0.12, fold=r * 0.10)
    out += _star_flower_g(flower_slot, (ox + 0.04, oy - 0.04, oz + h * 0.95), r=0.056, yaw0=seed)
    out += _star_flower_g('trim', (ox - 0.06, oy + 0.04, oz + h * 0.80), r=0.046, yaw0=seed + 0.6)
    return out


def pillar_cap(cap_slot='cap', trim_slot='trim', accent_slot='cloth', w=.34, h=WALL_H, mix=.12, emblem='3-1'):
    """三層造型轉角柱＋各店專屬頂部徽飾（告別空白白色方塊燈箱！）"""
    out = [
        *wbox_b(trim_slot, w + .05, w + .05, .18, 0, 0, .09, mix * .5),
        *wbox_b(cap_slot, w, w, h - .24, 0, 0, .18 + (h - .24) / 2, mix),
        *wbox(trim_slot, w + .04, w + .04, .055, 0, 0, h - .08, mix * .4),
        *wbox(accent_slot, w + .07, w + .07, .055, 0, 0, h - .025, mix * .3),
    ]
    if emblem == '3-1':
        # 阿嬤廚房：紅金雙層湯鍋蓋頂飾
        out += [*cyl_z('cloth', w * .40, .048, 16, 0, 0, h, .04), S.blob('gold', (0, 0, h + .075), (.058, .058, .040), 10, 6, mix=0)]
    elif emblem == '3-2':
        # 工地：黃黑斜條底座＋琥珀圓頂警示燈
        out += [*wbox('iron', w * .84, w * .84, .036, 0, 0, h + .018, .16), *wbox('gold', w * .86, w * .34, .038, 0, 0, h + .019, .02), S.blob('ember', (0, 0, h + .08), (.072, .072, .062), 12, 8, mix=0)]
    elif emblem == '3-3':
        # 傳統市場：紅金圓燈籠帽飾
        out += [*cyl_z('gold', w * .38, .028, 16, 0, 0, h, .02), S.blob('cloth', (0, 0, h + .09), (.092, .092, .078), 12, 8, mix=.02), *cyl_z('gold', .045, .024, 10, 0, 0, h + .16, .02)]
    elif emblem == '3-4':
        # 中央廚房：銀灰薄荷排風百葉圓帽
        out += [*cyl_z('wain', w * .40, .034, 16, 0, 0, h, .04), *cyl_z('metal', w * .30, .042, 16, 0, 0, h + .034, .04), *cyl_z('metalDark', w * .14, .024, 12, 0, 0, h + .076, .10)]
    else:
        # 3-5 老透天：階梯黃銅鑽石帽飾
        out += [*wbox('knob', w * .72, w * .72, .044, 0, 0, h + .022, .02), *move(wbox('gold', w * .46, w * .46, .052, 0, 0, h + .068, .02), turn(math.radians(45)), (0, 0, 0))]
    out += wbox(accent_slot, w + .016, w - .12, .10, 0, 0, 1.05, .04)
    out += wbox(accent_slot, w - .12, w + .016, .10, 0, 0, 1.05, .04)
    return out


def wall_lamp(arm_slot='iron', shade_slot='lamp', bulb_slot='bulb', sd=-1, arm=.44):
    """三層壁裝琺瑯吊燈（牆座圓盤＋彎臂鐵管＋捲邊燈罩＋暖亮燈泡！）"""
    return [
        *move(cyl_z(arm_slot, .055, .022, 14, 0, 0, 0, .14), rot_y(90), (sd * arm, 0, .28)),
        post(arm_slot, (sd * arm, 0, .28), (0, 0, .28), .014, .012, 8, k=2),
        post(arm_slot, (0, 0, .28), (0, 0, .11), .010, .010, 8, k=2),
        *cyl_z(arm_slot, .036, .038, 14, 0, 0, .09, .14),
        S.lathe(shade_slot, [(0, .115), (.055, .092), (.135, .038), (.19, -.018), (.172, -.028), (0, .038)], Q(24, 14), mix=.06),
        S.blob(bulb_slot, (0, 0, -.02), (.054, .054, .050), Q(12, 8), Q(8, 5), low=-.2, mix=.0),
    ]


def tree_round(trunk_slot='woodDark', leaf_a='leafDark', leaf_b='leaf', leaf_c='leafB', s_scale=1.0):
    """圓潤繪本風院落小樹（多層次球冠，無尖角折紙葉！）"""
    sc = s_scale
    return [
        post(trunk_slot, (0, 0, 0), (0, 0, .72 * sc), .09 * sc, .062 * sc, 12, k=2, mix=.14),
        S.blob(leaf_a, (0, 0, .92 * sc), (.46 * sc, .44 * sc, .32 * sc), Q(16, 10), Q(10, 6), low=-.3, mix=.08),
        S.blob(leaf_b, (-.18 * sc, .10 * sc, 1.08 * sc), (.32 * sc, .30 * sc, .24 * sc), Q(14, 8), Q(8, 5), low=-.3, mix=.06),
        S.blob(leaf_c, (.16 * sc, -.08 * sc, 1.15 * sc), (.26 * sc, .26 * sc, .20 * sc), Q(14, 8), Q(8, 5), low=-.3, mix=.04),
    ]


def draw_terrazzo_31(s):
    """老式磨石子地板（裁切進左前圓角，近千顆細碎紅棕／深灰／奶白／草綠／金石粒，零分隔線零框邊！）"""
    zd = .0010
    def arc_pts(cx, cz, r, a0, a1, n=12):
        return [(cx + math.cos(a0 + (a1 - a0) * k / n) * r, cz + math.sin(a0 + (a1 - a0) * k / n) * r) for k in range(n + 1)]
    poly = [(0.0, 0.0), (8.0, 0.0), (8.0, 6.0)] + arc_pts(0.76, 5.24, 0.76, math.pi / 2, math.pi, 12)
    s.solid.append(poly_ccw(s, 'tile', poly, zd - .0004, .02))
    rng = np.random.default_rng(311)
    for _ in range(980):
        gx, gz = float(rng.uniform(.08, 7.92)), float(rng.uniform(.08, 5.92))
        if gx < .76 and gz > 5.24 and math.hypot(gx - .76, gz - 5.24) > .72:
            continue
        px, py = s.xy(gx, gz)
        r = float(rng.uniform(.009, .024))
        sl = ('tileB', 'paveDeep', 'trim', 'leafDark', 'gold')[int(rng.integers(0, 5))]
        s.solid.append(S.dot(sl, (px, py), r, zd + .0004, Q(6, 5), float(rng.uniform(.02, .14))))


def wood_lattice_window_31(w=1.28, h=.82):
    """flat-on-wall 3-1 台灣老屋木窗花（四邊中空深檜木框＋暖亮毛玻璃＋十字與菱形木格花，透光不烏黑！）"""
    fr = .062
    out = [
        *wbox('cap', w, fr, .048, 0, h / 2 - fr / 2, .024, .12),
        *wbox('cap', w, fr, .048, 0, -h / 2 + fr / 2, .024, .12),
        *wbox('cap', fr, h - 2 * fr, .048, -w / 2 + fr / 2, 0, .024, .12),
        *wbox('cap', fr, h - 2 * fr, .048, w / 2 - fr / 2, 0, .024, .12),
        # 淺透暖毛玻璃背景，讓木窗花對比鮮明！
        *wbox('reveal', w - 2 * fr, h - 2 * fr, .012, 0, 0, .008, .02),
        *wbox('trim', w - .08, .028, .026, 0, h / 2 - fr, .034, .04),
        *wbox('trim', w - .08, .028, .026, 0, -h / 2 + fr, .034, .04),
    ]
    for dx in (-.36, 0.0, .36):
        out += wbox('cap', .030, h - 2 * fr, .024, dx, 0, .032, .10)
    for dy in (-.18, 0.0, .18):
        out += wbox('cap', w - 2 * fr, .028, .024, 0, dy, .032, .10)
    for sx, sy in ((-.18, .09), (.18, .09), (-.18, -.09), (.18, -.09)):
        out.append(S.line('wood', [(sx, sy + .085), (sx + .11, sy), (sx, sy - .085), (sx - .11, sy), (sx, sy + .085)], .018, .044, .06))
    return out


def vintage_calendar_31():
    """flat-on-wall 3-1 阿嬤家紅頭撕頁日曆（純紅塊＋白日曆紙塊格線，零文字零數字！）"""
    out = [
        *wbox('cloth', .38, .16, .024, 0, .20, .012, .04),
        *wbox('knob', .16, .032, .030, 0, .24, .018, .02),
        *wbox('trim', .34, .36, .030, 0, -.06, .015, .02),
        *wbox('red', .16, .16, .010, 0, -.05, .033, .02),
    ]
    for yy in (.06, -.16):
        out += wbox('paveDeep', .26, .018, .008, 0, yy, .033, .08)
    return out


def pot_lid_rack_31():
    """flat-on-wall 3-1 牆掛大鍋蓋＋鋁湯杓裝飾"""
    out = [*wbox('wood', .76, .06, .028, 0, .14, .014, .08)]
    for dx, rr in ((-.20, .165), (.16, .140)):
        out += [
            S.dot('metal', (dx, -.02), rr, .034, Q(24, 14), .06),
            S.dot('metalDark', (dx, -.02), rr * .72, .038, Q(20, 12), .08),
            S.dot('woodDark', (dx, -.02), .036, .052, 12, .12),
        ]
    return out


def vintage_crt_tv_31():
    """flat-on-wall 3-1 復古木殼映像管老電視（正確水平頂蓋！架在右牆高木層板上，花邊布墊＋兔耳天線＋圓旋鈕＋弧面黑螢幕！）"""
    out = [
        # 鎖牆深木電視架板＋花邊小布墊＋雙三角託架
        *wbox('cap', .84, .048, .38, 0, -.23, .19, .12),
        *wbox('trim', .66, .010, .28, 0, -.20, .20, .02),
        post('capDeep', (-.30, -.40, .04), (-.30, -.24, .30), .020, .020, 8, k=2),
        post('capDeep', (.30, -.40, .04), (.30, -.24, .30), .020, .020, 8, k=2),
        # 木殼機身（修正：頂蓋改水平 thin-Y deep-Z，不再豎立穿破天線！）
        *wbox_b('woodDark', .62, .40, .30, 0, -.01, .16, .12),
        *wbox('wood', .66, .044, .33, 0, .20, .17, .06),
        *wbox('wood', .64, .028, .32, 0, -.195, .17, .06),
        # 圓角深灰螢幕框＋微反光玻璃
        *wbox('trim', .42, .30, .028, -.06, -.01, .318, .04),
        *wbox('slate', .37, .25, .018, -.06, -.01, .334, .04),
        S.line('shine', [(-.18, .06), (-.09, .085)], .020, .345, .0),
        # 右側轉台黃銅圓旋鈕＋細條喇叭格柵
        S.dot('knob', (.22, .08), .038, .326, 16, .03),
        S.dot('knob', (.22, -.01), .038, .326, 16, .03),
        *[wbox('iron', .095, .012, .010, .22, -.08 - k * .026, .322, .16) for k in range(3)],
        # 經典 V 型兔耳天線＋圓底座
        *cyl_z('iron', .045, .024, 14, 0, .22, .16, .16),
        post('metal', (0, .23, .16), (-.22, .48, .16), .010, .008, 8, k=2),
        post('metal', (0, .23, .16), (.22, .48, .16), .010, .008, 8, k=2),
        S.blob('metal', (-.22, .48, .16), (.020, .020, .020), 8, 6, low=-.2, mix=.04),
        S.blob('metal', (.22, .48, .16), (.020, .020, .020), 8, 6, low=-.2, mix=.04),
    ]
    return [p for item in out for p in (item if isinstance(item, list) else [item])]


def wall_clock_31():
    """flat-on-wall 3-1 復古紅框圓掛鐘（純圖形刻度指針，零文字！）"""
    return [
        *cyl_z('cloth', .16, .042, 24, 0, 0, .0, .05),
        S.dot('trim', (0, 0), .136, .045, 24, .0),
        S.dot('knob', (0, 0), .018, .052, 10, .02),
        S.line('iron', [(0, 0), (.045, .078)], .012, .050, .0),
        S.line('red', [(0, 0), (-.068, .028)], .010, .050, .0),
        *[S.dot('iron', (math.cos(k * math.tau / 4) * .108, math.sin(k * math.tau / 4) * .108), .012, .048, 8, .0) for k in range(4)],
    ]


def hanging_apron_31():
    """flat-on-wall 3-1 牆掛阿嬤碎花圍裙與木掛鉤排"""
    return [
        *wbox('wood', .42, .055, .028, 0, .26, .014, .08),
        *cyl_z('knob', .018, .042, 10, -.12, .26, .024, .04),
        *cyl_z('knob', .018, .042, 10, .12, .26, .024, .04),
        S.line('cloth', [(-.08, .12), (-.06, .26), (.06, .26), (.08, .12)], .012, .022, .04),
        *wbox('cloth', .24, .18, .022, 0, .06, .020, .04),
        *wbox('cloth', .34, .28, .024, 0, -.14, .022, .04),
        *wbox('gold', .22, .12, .010, 0, -.14, .036, .02),
        *wbox('trim', .34, .032, .026, 0, -.27, .023, .02),
    ]


def bamboo_stool_31():
    """standing 3-1 台灣經典矮竹椅（編織圓坐墊＋斜撐竹腳＋橫竹襯桿！）"""
    out = [
        *cyl_z('woodPale', .19, .038, 22, 0, 0, .27, .06),
        *cyl_z('wood', .196, .016, 22, 0, 0, .27, .08),
    ]
    for i in range(4):
        a = i * math.tau / 4 + math.pi / 4
        ca, sa = math.cos(a), math.sin(a)
        out.append(post('wood', (ca * .13, sa * .13, .27), (ca * .19, sa * .19, 0.0), .020, .018, 10, k=2, mix=.08))
        b = (i + 1) * math.tau / 4 + math.pi / 4
        out.append(post('woodDark', (ca * .16, sa * .16, .12), (math.cos(b) * .16, math.sin(b) * .16, .12), .014, .014, 8, k=2, mix=.10))
    return out


# ------------------------------------------------------------------ exterior craft helpers
def pave_grid(s, x0, z0, x1, z1, sx=.90, sz=.90, slot_a='pave', slot_b='paveB', z_base=-.009, seed=1, gap=0.0, h=.008):
    """將整片戶外地面鋪滿無分隔線石板／紅磚地（gap 固定 0.0，靠色差區分，零暗黑格線！）"""
    rng = np.random.default_rng(seed)
    nx = max(1, int(round((x1 - x0) / sx)))
    nz = max(1, int(round((z1 - z0) / sz)))
    dx, dz = (x1 - x0) / nx, (z1 - z0) / nz
    w, d = dx * T, dz * T
    for r in range(nz):
        off = (dx * .5 if (r % 2 and slot_a == 'brick') else 0.0)
        for c in range(nx):
            cx = x0 + (c + .5) * dx + off
            cz = z0 + (r + .5) * dz
            if cx > x1 + .05:
                continue
            if (cx + dx * .46 > -.06 and cx - dx * .46 < s.W + .06) and (cz + dz * .46 > -.06 and cz - dz * .46 < s.H + .06):
                continue
            px, py = s.xy(cx, cz)
            sl = slot_a if rng.random() > .36 else slot_b
            mx = float(rng.uniform(.02, .12))
            s.out += wbox(sl, w, d, h, px, py, z_base + h / 2, mx)


def manhole_round(s, gx, gz, z_base=-.009, r=.27):
    px, py = s.xy(gx, gz)
    s.out += [
        *cyl_z('iron', r + .035, .009, 20, px, py, z_base, .18),
        S.dot('metalDark', (px, py), r, z_base + .011, 20, .14),
        *[S.line('iron', [(px - r * .72, py + oy), (px + r * .72, py + oy)], .012, z_base + .013, .20) for oy in (-.10, 0.0, .10)],
    ]


def street_lamp(pole_slot='iron', globe_slot='bulb', h=1.68, arm_dir=0):
    out = [
        *cyl_z(pole_slot, .12, .14, 16, 0, 0, 0, .16),
        *cyl_z(pole_slot, .085, .10, 14, 0, 0, .14, .14),
        post(pole_slot, (0, 0, .24), (0, 0, h), .036, .026, 10, k=2, mix=.14),
    ]
    gx = arm_dir * .24
    if arm_dir != 0:
        out.append(post(pole_slot, (0, 0, h - .06), (gx, 0, h + .04), .022, .018, 8, k=2))
    out += [
        *cyl_z(pole_slot, .075, .035, 14, gx, 0, h + .01, .16),
        S.blob(globe_slot, (gx, 0, h + .14), (.125, .125, .13), Q(14, 10), Q(10, 6), low=-.2, mix=.0),
        *cyl_z(pole_slot, .09, .030, 14, gx, 0, h + .25, .14),
    ]
    return out


def vintage_bicycle(frame_slot='cloth', basket_slot='woodPale'):
    """可愛台灣老街腳踏車（雙輪＋車架＋彎把＋皮座＋前竹籃＋腳架！）"""
    out = []
    for wx in (-.38, .38):
        pts = [(wx + math.cos(k * math.tau / 18) * .25, math.sin(k * math.tau / 18) * .25) for k in range(19)]
        out += move([S.line('iron', pts, .026, 0, .18), S.dot('metal', (wx, 0), .045, 0, 10, .05)], rot_x(90), (0, 0, .26))
        out += move([S.line('metal', [(wx - .23, 0), (wx + .23, 0)], .008, 0, .04), S.line('metal', [(wx, -.23), (wx, .23)], .008, 0, .04)], rot_x(90), (0, 0, .26))
    out += [
        post(frame_slot, (-.38, 0, .26), (-.04, 0, .26), .016, .016, 8, k=2),
        post(frame_slot, (-.38, 0, .26), (-.14, 0, .60), .016, .016, 8, k=2),
        post(frame_slot, (-.04, 0, .26), (-.14, 0, .60), .018, .018, 8, k=2),
        post(frame_slot, (-.04, 0, .26), (.26, 0, .62), .018, .018, 8, k=2),
        post(frame_slot, (.38, 0, .26), (.24, 0, .74), .016, .016, 8, k=2),
        # 彎車把＋咖啡皮坐墊＋前藤編車籃
        post('metal', (.24, -.20, .76), (.24, .20, .76), .014, .014, 8, k=2),
        *wbox('woodDark', .18, .12, .05, -.16, 0, .64, .12),
        *wbox_b(basket_slot, .22, .28, .20, .38, 0, .64, .08),
        *wbox('woodDark', .18, .24, .03, .38, 0, .73, .14),
    ]
    return out


def taiwan_scooter(body_slot='cloth', seat_slot='woodDark', basket=True):
    """台灣經典可愛歐兜邁機車（圓頭燈＋後照鏡＋坐墊＋腳踏板＋後菜籃／外送架！）"""
    out = [
        # 前後寬輪胎
        *move(cyl_z('iron', .18, .12, 18, 0, 0, -.06, .20), rot_x(90), (-.42, 0, .18)),
        *move(cyl_z('metal', .09, .13, 14, 0, 0, -.065, .05), rot_x(90), (-.42, 0, .18)),
        *move(cyl_z('iron', .18, .12, 18, 0, 0, -.06, .20), rot_x(90), (.42, 0, .18)),
        *move(cyl_z('metal', .09, .13, 14, 0, 0, -.065, .05), rot_x(90), (.42, 0, .18)),
        # 車身＋踏板＋厚實圓潤車殼＋皮坐墊
        *wbox_b('iron', .50, .30, .06, -.02, 0, .20, .16),
        *wbox_b(body_slot, .56, .34, .34, -.28, 0, .44, .06),
        *wbox_b(body_slot, .24, .34, .58, .30, 0, .48, .06),
        *wbox_b('trim', .16, .28, .14, .42, 0, .46, .03),
        *wbox_b(seat_slot, .48, .28, .10, -.26, 0, .64, .10),
        # 車頭龍頭＋圓頭燈＋後照鏡
        *wbox('trim', .16, .30, .14, .28, 0, .82, .03),
        *move(cyl_z('bulb', .075, .05, 14, 0, 0, 0, .0), rot_y(90), (.35, 0, .82)),
        post('iron', (.26, -.14, .82), (.26, -.26, .82), .012, .012, 8, k=2),
        post('iron', (.26, .14, .82), (.26, .26, .82), .012, .012, 8, k=2),
    ]
    if basket:
        out += [
            *wbox_b('metalDark', .26, .30, .04, -.60, 0, .54, .12),
            *wbox_b('woodPale', .24, .28, .18, -.60, 0, .65, .06),
        ]
    return out


def a_frame_sign(frame_slot='woodDark', board_slot='slate', icon_slot='gold'):
    """小巧立牌黑板（純圓形／碗形圖示，零文字！）"""
    out = []
    for sgn in (-1, 1):
        out += move([
            *wbox_b(frame_slot, .38, .034, .54, 0, 0, .27, .10),
            *wbox(board_slot, .30, .040, .40, 0, 0, .30, .04),
            S.dot(icon_slot, (0, .32), .085, .024, 14, .02),
            *wbox('trim', .16, .044, .026, 0, 0, .18, .02),
        ], rot_x(sgn * 14), (0, sgn * .08, 0))
    return out


def courtyard_31(s):
    """3-1 阿嬤家老宅紅磚三合院小巷：滿滿磚石地坪＋腳踏車＋竹椅泡茶組＋庭園燈＋紅磚花台＋鄰屋屋簷＋後院樹牆＋1 盆桂花盆栽！"""
    z = -.009
    s.out.append(ground(s, 'paveDeep', [(-8, -6), (16, -6), (16, 12), (-8, 12)], z - .006, mix=.06))
    s.out.append(ground(s, 'grass', [(-8, -6), (16, -6), (16, -2.35), (-8, -2.35)], z - .003, mix=.10))
    # 整片沉穩赤紅磚老宅巷地（相近雙磚色，無棋盤格也無分隔線！）
    pave_grid(s, -5.0, -2.3, 13.0, 8.6, .88, .58, 'brick', 'brickB', z, seed=311, gap=0.0)
    # 屋前紅磚緣石（從 0..8 對齊門面）
    for col in range(0, 8):
        bx, by = s.xy(col + .5, 6.46)
        s.out += wbox('brickB', .70, .24, .016, bx, by, z + .004, .10 if col % 2 else .06)
    # 後院矮木柵欄＋磚柱＋4 棵圓潤院樹＋灌木叢（畫面頂端翠綠豐富！）
    for col in range(-4, 13):
        fx, fy = s.xy(col + .5, -2.42)
        s.out += wbox_b('wood', .11, .06, .48, fx, fy, z + .24, .10)
    s.out += wbox('woodDark', 13.5, .05, .06, *s.xy(4.0, -2.42), z + .34, .12)
    for tx, tz, sc in ((-2.65, -2.05, 1.15), (1.35, -2.95, 1.05), (6.55, -2.95, 1.08), (10.75, -2.05, 1.08)):
        s.put(tree_round(s_scale=sc), tx, tz, z, int(tx * 17), 'out')
    for k_b, (bx, bz) in enumerate(((-1.05, -2.65), (3.85, -2.72), (8.95, -2.65))):
        px, py = s.xy(bx, bz)
        s.out += leafy_flower_cluster_g(at=(px, py, z + .02), r=.28, h=.28, flower_slot='petalA', seed=k_b * 1.4)
    # 院子整齊淺赤磚踏板（後院客人區 z=-1）
    for col in range(-3, 11):
        px, py = s.xy(col + .5, -1.45)
        s.out += wbox('paveB', .68, .62, .012, px, py, z + .003, .05)
    # 左院：連角紅磚老院牆（雙層屋瓦脊！）＋停放復古腳踏車＋竹椅泡茶組＋庭園矮燈＋信箱＋立牌！
    px, py = s.xy(-2.55, 1.55)
    s.out += wbox_b('brick', .30, 2.55, .64, px, py, z + .32, .10)
    s.out += wbox('capDeep', .42, 2.66, .08, px, py, z + .66, .12)
    for k in range(7):
        s.out += wbox('brickB', .46, .22, .05, px, py - 1.05 + k * .35, z + .71, .08)
    s.put(vintage_bicycle('cloth', 'woodPale'), -1.92, 1.55, z, 86, 'out')
    s.put(bamboo_stool_31(), -1.32, 3.25, z, 18, 'out')
    s.put(bamboo_stool_31(), -1.42, 4.45, z, -30, 'out')
    s.put([
        *cyl_z('wood', .30, .042, 24, 0, 0, .38, .06),
        post('woodDark', (0, 0, 0), (0, 0, .38), .045, .040, 12, k=2),
        *cyl_z('woodDark', .20, .028, 20, 0, 0, 0, .12),
        S.lathe('cloth', [(0, .54), (.04, .54), (.075, .49), (.065, .42), (0, .42)], 14, (.04, .02, 0), mix=.04),
        *cyl_z('trim', .036, .048, 12, -.11, -.08, .42, .02),
        *cyl_z('trim', .036, .048, 12, -.06, .12, .42, .02),
    ], -2.02, 3.85, z, 0, 'out')
    s.put(street_lamp('capDeep', 'bulb', h=1.42, arm_dir=1), -2.62, 5.15, z, 0, 'out')
    s.put([
        *wbox_b('brick', .26, .26, .14, 0, 0, .07, .08),
        post('woodDark', (0, 0, .14), (0, 0, .82), .036, .032, 10, k=2),
        *wbox_b('red', .28, .22, .34, 0, 0, .90, .04),
        *wbox('trim', .20, .02, .03, 0, -.115, .98, .02),
    ], -1.68, 5.48, z, 15, 'out')
    s.put(a_frame_sign('woodDark', 'slate', 'gold'), -.96, 5.88, z, 18, 'out')
    # 右院：鄰屋老紅磚矮花台＋木頭長凳＋竹椅＋蓮葉水缸＋1 盆圓葉桂花陶盆＋庭園矮燈＋鄰屋斜屋簷邊角！
    px, py = s.xy(10.65, 2.35)
    s.out += wbox_b('brick', .56, 2.85, .30, px, py, z + .15, .10)
    s.out += wbox('trim', .62, 2.94, .05, px, py, z + .32, .04)
    for k in range(4):
        fy = py - .95 + k * .64
        s.out += leafy_flower_cluster_g(at=(px, fy, z + .33), r=.22, h=.22, flower_slot='petalB' if k % 2 else 'petalA', seed=k * 1.1)
    s.put([
        *wbox_b('wood', .38, 1.15, .05, 0, 0, .30, .06),
        *wbox_b('woodDark', .32, .07, .28, 0, -.46, .14, .12),
        *wbox_b('woodDark', .32, .07, .28, 0, .46, .14, .12),
    ], 9.85, 3.65, z, 6, 'out')
    s.put(bamboo_stool_31(), 9.25, 3.15, z, 14, 'out')
    s.put(bamboo_stool_31(), 9.32, 4.35, z, 65, 'out')
    s.put(street_lamp('capDeep', 'bulb', h=1.42, arm_dir=-1), 10.68, 4.88, z, 0, 'out')
    px, py = s.xy(9.65, 1.48)
    s.out += [
        S.lathe('potDeep', [(0, .38), (.24, .38), (.29, .22), (.20, .02), (0, .02)], Q(22, 14), (px, py, z), mix=.12),
        S.dot('water', (px, py), .20, z + .365, Q(20, 12), .05),
        S.dot('leafB', (px - .06, py + .05), .07, z + .370, 12, .02),
        S.dot('leaf', (px + .07, py - .04), .055, z + .370, 12, .02),
    ]
    # 唯一一盆老宅紅陶桂花盆栽（尖葉＋金桂小花，右前角外完全清晰）
    px, py = s.xy(9.68, 5.42)
    s.out += [
        *cyl_z('potDeep', .25, .035, 20, px, py, z, .14),
        S.lathe('pot', [(0, .32), (.22, .32), (.24, .25), (.17, .03), (0, .03)], Q(22, 14), (px, py, z), mix=.10),
        *leafy_flower_cluster_g(at=(px, py, z + .31), r=.28, h=.32, flower_slot='gold', seed=2.2),
    ]
    # 左右外緣老宅門柱：圓紅燈籠＋碎花布短幡（不擋後排 z=-1 客人！）
    for bx in (-1.22, 9.22):
        mx, my = s.xy(bx, .25)
        s.out += [
            post('cap', (mx, my, z), (mx, my, z + 1.48), .036, .032, 10, k=2),
            post('cap', (mx, my, z + 1.42), (mx + (.38 if bx > 0 else -.38), my, z + 1.42), .024, .022, 8, k=2),
            S.blob('cloth', (mx + (.28 if bx > 0 else -.28), my, z + 1.18), (.15, .15, .18), Q(16, 10), Q(10, 6), low=-.2, mix=.04),
            *cyl_z('gold', .06, .028, 12, mx + (.28 if bx > 0 else -.28), my, z + 1.35, .02),
            *cyl_z('gold', .055, .028, 12, mx + (.28 if bx > 0 else -.28), my, z + 1.00, .02),
            post('gold', (mx + (.28 if bx > 0 else -.28), my, z + 1.00), (mx + (.28 if bx > 0 else -.28), my, z + .88), .010, .006, 6, k=2),
        ]


def shop_3_1():
    """3-1 第一盤菜（8×6，阿嬤老家客廳，客人在後面 z=-1，後牆矮開！）"""
    pts = [
        (-.03, -.03, 0),       # 0: back wall (LOW for guests at z=-1!)
        (8.03, -.03, 0),       # 1: right tall wall
        (8.03, 6.03, 0),       # 2: front wall
        (-.03, 6.03, .76),     # 3: rounded front-left corner!
    ]
    s = Shop(
        '3-1', VENUE, MAP_31, pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[1, 0], [3, 0], [4, 0]], wash=None, washed=None),
        PAL_31,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_31
    g = lambda i: s.seg[(i, 'line')]

    # ================= 後牆 g(0) 低矮開放（客人站在後面 row 0，絕不擋臉！） =================
    s.wall(g(0), None, base=False, outer='brick', tall=.24, coping='cap')
    # 後排兩角矮門柱＋小碎花紅門簾短掛（只掛兩側角落邊邊，絕不擋客人的臉！）
    for cx_p in (-.10, 8.10):
        s.put([*wbox_b('cap', .22, .22, WALL_H, 0, 0, WALL_H / 2, .12), *wbox('cloth', .26, .26, .06, 0, 0, WALL_H, .05)], cx_p, -.04, 0.0)

    # ================= 右牆 g(1)：復古木殼老電視＋大木窗花＋紅框掛鐘！ =================
    p_r = g(1)
    s.wall(p_r, low=('board', .48), high='wall', holes=[], rail='cap', base='capDeep')
    s.solid += hang(p_r, vintage_crt_tv_31(), s.u(p_r, 8.03, 2.30), 1.38, d=.024)
    s.solid += hang(p_r, wood_lattice_window_31(1.18, .78), s.u(p_r, 8.03, 4.30), 1.30, d=.020)
    s.glass += hang(p_r, wbox('glass', 1.06, .66, .01, 0, 0, .018, .0), s.u(p_r, 8.03, 4.30), 1.30, d=.022)
    s.solid += hang(p_r, wall_clock_31(), s.u(p_r, 8.03, 1.35), 1.44, d=.024)

    # ================= 左牆 g(3)：木窗花＋紅頭撕頁日曆＋碎花圍裙＋牆掛大鍋蓋！ =================
    p_l = g(3)
    s.wall(p_l, low=('board', .48), high='wall', holes=[], rail='cap', base='capDeep')
    s.solid += hang(p_l, wood_lattice_window_31(1.18, .78), s.u(p_l, -.03, 1.98), 1.30, d=.020)
    s.glass += hang(p_l, wbox('glass', 1.06, .66, .01, 0, 0, .018, .0), s.u(p_l, -.03, 1.98), 1.30, d=.022)
    s.solid += hang(p_l, vintage_calendar_31(), s.u(p_l, -.03, 3.25), 1.30, d=.022)
    s.solid += hang(p_l, hanging_apron_31(), s.u(p_l, -.03, 4.02), 1.24, d=.022)
    s.solid += hang(p_l, pot_lid_rack_31(), s.u(p_l, -.03, 4.82), 1.24, d=.022)

    # ================= 前排低矮開放 (3-1 客人在後、鏡頭從前俯視，前牆必須矮才能看清廚師與鍋！) =================
    s.wall(g(2), None, base=False, outer='brick', tall=.24, coping='cap')
    s.wall(s.seg[(3, 'arc')], None, base=False, outer='brick', tall=.24, coping='cap')
    s.band([p_r, p_l], 1.90, 'cap')
    # 前左右轉角三層造型柱（寬 .36 包住 TH=0.16m 外牆厚度，零 HOLES！）
    for cx_p, cz_p in ((8.14, 6.12), (-.14, 5.24)):
        s.put(pillar_cap('cap', 'trim', 'cloth', .34, WALL_H + .04, emblem='3-1'), cx_p, cz_p, 0.0)

    # ================= 兩側壁內紅琺瑯吊燈（鐵臂鎖牆不浮空！） =================
    for lx, lz, sd in ((.48, 1.55, -1), (7.52, 1.55, 1)):
        s.put(wall_lamp('iron', 'lamp', 'bulb', sd=sd, arm=.44), lx, lz, 1.54)

    # ================= 檯面（100% 符合 MAP_31，(6,0) T 垃圾桶完全留空！） =================
    # row 0: #P=PP=T# -> counter (1..6, 0), LEAVE (6, 0) T OPEN!
    counter_rimmed(s, [(1, -.025, 0), (6, -.025, 0), (6, 1, .20), (1, 1, .20)], body='cab', top='top', rim='knob', slats_slot='wain')
    mount_doors(s, [(x + .5, 1.0 - .034 / T, 0, 'double' if x % 2 else 'drawers', .48 if x in (1, 5) else .58) for x in range(1, 6)], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')
    for col in (1, 3, 4):
        pass_tray(s, col, 0, rim='cloth', base='trim', stripe='gold')

    # 左右側排 (0, 1..4) 與 (7, 1..4)
    counter_rimmed(s, [(-.025, 1, 0), (1, 1, .14), (1, 5, .14), (-.025, 5, 0)], body='cab', top='top', rim='knob')
    counter_rimmed(s, [(7, 1, .14), (8.025, 1, 0), (8.025, 5, 0), (7, 5, .14)], body='cab', top='top', rim='knob')
    mount_doors(s, [
        (1.0 - .034 / T, 1.5, 90, 'single', .56), (1.0 - .034 / T, 2.5, 90, 'open', .56), (1.0 - .034 / T, 3.5, 90, 'drawers', .56), (1.0 - .034 / T, 4.5, 90, 'single', .56),
        (7.0 + .034 / T, 1.5, -90, 'drawers', .56), (7.0 + .034 / T, 2.5, -90, 'single', .56), (7.0 + .034 / T, 3.5, -90, 'open', .56), (7.0 + .034 / T, 4.5, -90, 'single', .56),
    ], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')

    # 前排 row 5: #CC=KSK# -> counter (1..4, 5), KSK (4..6, 5) 留空!
    counter_rimmed(s, [(1, 5, .14), (4, 5, .14), (4, 6.02, 0), (1, 6.02, 0)], body='cab', top='top', rim='knob')
    mount_doors(s, [(1.5, 5.0 + .034 / T, 180, 'double', .56), (2.5, 5.0 + .034 / T, 180, 'drawers', .56), (3.5, 5.0 + .034 / T, 180, 'single', .56)], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')

    # ================= # 角落擺設（方形木櫃／疊竹凳／木傘架，絕無像垃圾桶的圓桶！） =================
    s.put([*wbox_b('woodDark', .44, .34, .32, 0, 0, .16, .10), *wbox_b('cloth', .36, .28, .12, 0, 0, .38, .06), *wbox('gold', .22, .16, .04, 0, 0, .46, .02)], 7.48, .50, .002, -8)
    s.put([*move(bamboo_stool_31(), np.eye(3), (0, 0, 0)), *move(bamboo_stool_31(), turn(math.radians(24)), (0, 0, .28))], 7.48, 5.48, .002)
    s.put([*wbox_b('woodDark', .32, .32, .36, 0, 0, .18, .10), *wbox('trim', .26, .26, .04, 0, 0, .36, .02), post('cloth', (-.06, 0, .20), (.08, .04, .64), .016, .016, 6, k=2), post('gold', (.06, -.04, .20), (-.06, .04, .58), .015, .015, 6, k=2)], .62, 5.36, .002)

    draw_terrazzo_31(s)
    courtyard_31(s)
    s.tiled([' ' * 8 for _ in range(6)], kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


# ==================================================================
# 3-2 十一點半（9×7，工地旁的鐵皮屋，藍綠配橘：
# 客人在後面 row 0，後牆矮開！浪板牆、工業大電扇、安全帽掛牆上、店外三角錐與藍白發財小貨車！）
# ==================================================================
MAP_32 = [
    '#=PP=PP=#',
    'D.......D',
    '=...C...=',
    '=...C...=',
    '1...C...2',
    '=.......=',
    '#=KK=GGT#',
]

PAL_32 = dict(
    wall='#3e7f87',         # 工地藍綠鐵皮浪板牆
    wallDeep='#295c63',
    wain='#2c6269',
    wainB='#4d9199',
    wainDeep='#1d4347',
    trim='#c2cacb',         # 鍍鋅柔銀／白框
    trimDeep='#9ea8ac',
    reveal='#568f96',
    cap='#2a3e45',          # 角鐵深藍灰骨架
    capDeep='#1b292e',
    tile='#b0b9bd',         # 工地素面水泥磨平地（均亮 168～173）
    tileB='#929ba0',
    grout='#7d8689',
    brick='#788285',        # 工地灰混凝土矮基座
    brickB='#687175',
    brickDeep='#4b5254',
    mortar='#9aa2a5',
    kick='#253136',
    cab='#38767d',          # 藍綠鐵櫃體
    cabDeep='#234e54',
    cabDoor='#bfc9ca',      # 淺灰藍鐵櫃門
    top='#a2abb0',          # 鍍鋅不鏽鋼檯面
    topDeep='#7d878c',
    wood='#b8905c',
    woodDark='#73532c',
    woodPale='#e0c8a0',
    knob='#e6772e',         # 工地安全橘主角點綴！
    glass='#cbe2e8',
    glassDeep='#8fb3bd',
    shine='#f2f8fa',
    metal='#d0d6da',
    metalDark='#6d767a',
    iron='#2d3235',
    lamp='#e3752b',         # 橘色工業吊燈
    lampDeep='#a14a14',
    bulb='#ffeda8',
    gold='#f2b938',         # 工程黃安全帽
    crisp='#c28038',
    ember='#ea6e28',        # 亮橘三角錐／安全帽
    cloth='#e06e26',        # 工地亮橘飾條／出餐框
    red='#d44d3b',
    petalA='#eba694',
    petalB='#f7e49e',
    petalC='#9eaec4',
    water='#4c8cc9',        # 台灣經典藍色發財小貨車車色！
    waterDeep='#2d6094',
    foam='#f5f7f8',
    slate='#2d383c',
    chalk='#f0f4f5',
    rope='#cfb890',
    pot='#8a9194',
    potDeep='#5a6063',
    leaf='#5b8f48',
    leafDark='#375e2b',
    leafB='#84b366',
    pave='#b2b8bc',         # 工地旁粗糙水泥地坪
    paveB='#b2b8bc',
    paveDeep='#949a9e',
    road='#747a7e',         # 柏油便道
    roadDeep='#404447',
    line='#f2c43d',         # 黃線工地標線
    grass='#769452',
    grassDeep='#516934',
)

HALL_32 = dict(tileA='#b8c0c2', tileB='#acb4b8', grout='#8c9599')


def draw_concrete_floor_32(s):
    """工地水泥磨平地坪（細微刷痕與深淺色差，無分隔線、無鑲邊框！）"""
    zd = .0010
    poly = [(0.92, 0.0), (8.08, 0.0), (9.0, 0.92), (9.0, 7.0), (0.0, 7.0), (0.0, 0.92)]
    s.solid.append(poly_ccw(s, 'tile', poly, zd - .0004, .03))
    rng = np.random.default_rng(321)
    for _ in range(160):
        gx, gz = float(rng.uniform(.15, 8.85)), float(rng.uniform(.15, 6.85))
        if gx + gz < .96 or (9.0 - gx) + gz < .96:
            continue
        px, py = s.xy(gx, gz)
        r = float(rng.uniform(.022, .055))
        s.solid.append(S.dot('tileB' if rng.random() > .35 else 'grout', (px, py), r, zd + .0004, 6, float(rng.uniform(.02, .09))))


def corrugated_ribs_32(s, prim, u0, u1, z0=0.0, z1=1.96, pitch=.14, slot='wainB'):
    """沿牆面做真正的 3D 浪板金屬垂直凹凸條紋！"""
    n = max(2, int((u1 - u0) / pitch))
    for i in range(n):
        uu = u0 + (i + .5) * (u1 - u0) / n
        if i % 2 == 0:
            s.solid += hang(prim, wbox_b(slot, pitch * .46, z1 - z0, .026, 0, 0, .013, .08), uu, (z0 + z1) / 2)


def industrial_fan_32():
    """flat-on-wall 3-2 工業大電扇（鋼管腳架＋電線插座＋鏤空鐵絲雙圈護網＋粗藍綠馬達＋三片寬傾斜大扇葉！）"""
    out = [
        # 鎖牆鋼架＋粗支臂＋牆插座與電源線
        *wbox('iron', .16, .20, .032, 0, -.04, .016, .18),
        post('iron', (0, -.04, .028), (0, -.04, .18), .028, .024, 12, k=2),
        *wbox('trim', .09, .11, .028, .12, -.34, .014, .04),
        S.line('iron', [(0, -.12), (.04, -.24), (.12, -.34)], .010, .026, .16),
        # 馬達圓鼓
        *cyl_z('cap', .10, .13, 20, 0, -.04, .11, .14),
        *cyl_z('iron', .06, .04, 16, 0, -.04, .24, .18),
    ]
    # 真正鏤空的雙圈金屬鐵絲護網（圓周 24 段環線，不遮住後面扇葉！）
    for r_ring, z_ring, w_ring in ((.33, .290, .012), (.22, .302, .009)):
        pts_r = [(math.cos(k * math.tau / 24) * r_ring, -.04 + math.sin(k * math.tau / 24) * r_ring) for k in range(25)]
        out.append(S.line('metal', pts_r, w_ring, z_ring, .04))
    # 護網背圈（深鐵灰）
    pts_b = [(math.cos(k * math.tau / 24) * .325, -.04 + math.sin(k * math.tau / 24) * .325) for k in range(25)]
    out.append(S.line('iron', pts_b, .012, .258, .16))
    # 三片寬厚工業扇葉＋橘色中心軸帽
    for i in range(3):
        a = i * math.tau / 3 + .35
        out += move([*wbox('metal', .24, .12, .016, .14, 0, .276, .04), *wbox('trim', .16, .08, .018, .17, 0, .278, .02)], turn(a), (0, -.04, 0))
    out += [
        S.dot('cloth', (0, -.04), .072, .294, 18, .04),
        S.dot('gold', (0, -.04), .030, .298, 12, .02),
        # 前護網放射細鐵絲（四根十字＋對角）
        S.line('metal', [(-.33, -.04), (.33, -.04)], .008, .308, .05),
        S.line('metal', [(0, -.37), (0, .29)], .008, .308, .05),
        S.line('metal', [(-.23, -.27), (.23, .19)], .007, .308, .05),
        S.line('metal', [(-.23, .19), (.23, -.27)], .007, .308, .05),
    ]
    return out


def hardhat_rack_32():
    """flat-on-wall 3-2 牆掛三頂工程安全帽（亮黃／安全橘／純白）＋下掛橘色反光工地背心！"""
    out = [
        *wbox('cap', 1.18, .14, .034, 0, .14, .017, .14),
        *wbox('trim', 1.14, .03, .040, 0, .14, .020, .04),
    ]
    for cx, col in ((-.36, 'gold'), (0.0, 'ember'), (.36, 'trim')):
        out += [
            post('iron', (cx, .14, .030), (cx, .12, .09), .016, .014, 8, k=2),
            S.blob(col, (cx, .06, .14), (.14, .15, .12), Q(16, 12), Q(10, 6), low=-.3, mix=.04),
            *wbox(col, .046, .20, .042, cx, .07, .235, .02),
            *wbox(col, .25, .10, .026, cx, -.06, .095, .04),
        ]
    # 右側懸掛亮橘反光安全背心（一看就是工地制服，非食材！）
    out += [
        *wbox('ember', .28, .26, .022, 0, -.20, .024, .04),
        *wbox('trim', .29, .032, .026, 0, -.16, .028, .02),
        *wbox('trim', .29, .032, .026, 0, -.25, .028, .02),
        *wbox('cap', .10, .08, .026, 0, -.09, .026, .12),
    ]
    return out


def kei_truck_32():
    """standing 3-2 台灣經典藍白小貨車（發財車！圓潤車頂＋後照鏡＋雨刷＋前格柵＋工具箱＋木棧板＋捲帆布＋三角錐！）"""
    out = [
        # 藍色車頭底盤與駕駛艙
        *wbox_b('water', 1.06, 1.40, .66, -1.05, 0, .52, .06),
        *wbox('foam', 1.02, 1.36, .60, -1.05, 0, 1.13, .03),
        *wbox('water', 1.08, 1.40, .11, -1.05, 0, 1.47, .05),
        *wbox('foam', .92, 1.24, .04, -1.05, 0, 1.54, .02),
        # 擋風玻璃＋雙雨刷＋前散熱格柵＋圓頭燈＋橘色方向燈＋兩側後照鏡
        *wbox('glass', .08, 1.18, .46, -1.56, 0, 1.14, .0),
        S.line('iron', [(-1.605, -.34), (-1.605, -.05)], .014, .95, .18),
        *wbox('iron', .06, .76, .18, -1.58, 0, .56, .16),
        *wbox('capDeep', .14, 1.46, .18, -1.61, 0, .28, .14),
        *wbox('gold', .04, .42, .09, -1.67, 0, .28, .02),
        *move(cyl_z('bulb', .09, .06, 16, 0, 0, 0, .0), rot_y(-90), (-1.56, -.46, .56)),
        *move(cyl_z('bulb', .09, .06, 16, 0, 0, 0, .0), rot_y(-90), (-1.56, .46, .56)),
        *wbox('ember', .04, .11, .07, -1.59, -.60, .46, .02),
        *wbox('ember', .04, .11, .07, -1.59, .60, .46, .02),
        *wbox('iron', .08, .10, .18, -1.38, -.78, 1.12, .16),
        *wbox('iron', .08, .10, .18, -1.38, .78, 1.12, .16),
        # 後藍色開放式貨斗＋三側護欄＋白色安全條＋金屬扣
        *wbox_b('waterDeep', 1.76, 1.44, .14, .38, 0, .44, .08),
        *wbox_b('water', 1.76, .08, .38, .38, -.68, .69, .06),
        *wbox_b('water', 1.76, .08, .38, .38, .68, .69, .06),
        *wbox_b('water', .08, 1.44, .38, 1.22, 0, .69, .06),
        *wbox('foam', 1.70, .03, .05, .38, -.73, .69, .02),
        *wbox('foam', 1.70, .03, .05, .38, .73, .69, .02),
        # 貨斗內：橘色工具箱＋木棧板＋橫捲白帆布＋黑色輪胎線圈！
        *wbox_b('wood', 1.28, 1.14, .06, .34, 0, .54, .10),
        *wbox_b('ember', .52, .44, .32, -.04, -.28, .72, .06),
        *wbox('iron', .12, .04, .06, -.04, -.51, .76, .16),
        *move(cyl_z('trim', .15, .96, 18, 0, 0, -.48, .04), rot_x(90), (.72, 0.0, .72)),
        *move(cyl_z('gold', .06, .12, 12, 0, 0, 0, .04), rot_x(90), (.72, -.52, .72)),
        *cyl_z('iron', .18, .12, 16, .04, .34, .57, .16),
    ]
    # 四個車輪
    for wx in (-1.05, .64):
        for wy in (-.73, .57):
            out += move(cyl_z('iron', .26, .16, 22, 0, 0, 0, .20), rot_x(90), (wx, wy, .26))
            out += move(cyl_z('metal', .14, .18, 16, 0, 0, 0, .05), rot_x(90), (wx, wy - .01 if wy < 0 else wy + .01, .26))
    return out


def cone_32():
    return [
        *wbox_b('ember', .32, .32, .048, 0, 0, .024, .08),
        S.lathe('ember', [(0, .48), (.046, .48), (.125, .048), (0, .048)], Q(20, 12), mix=.06),
        S.lathe('trim', [(0, .33), (.084, .33), (.104, .22), (0, .22)], Q(20, 12), mix=.02),
    ]


def cement_mixer_32():
    """standing 3-2 工地迷你橘色水泥攪拌機（斜桶＋鐵架＋飛輪＋膠輪！）"""
    out = [
        *wbox_b('iron', .58, .44, .06, 0, 0, .14, .18),
        *move(cyl_z('iron', .13, .08, 14, 0, 0, -.04, .20), rot_x(90), (-.22, -.22, .13)),
        *move(cyl_z('iron', .13, .08, 14, 0, 0, -.04, .20), rot_x(90), (-.22, .22, .13)),
        post('cap', (-.14, -.16, .16), (0, -.16, .48), .024, .022, 8, k=2),
        post('cap', (-.14, .16, .16), (0, .16, .48), .024, .022, 8, k=2),
        *move([
            S.lathe('ember', [(0, .48), (.16, .48), (.24, .38), (.26, .18), (.18, .02), (0, .0)], Q(20, 14), mix=.06),
            *cyl_z('gold', .268, .035, 20, 0, 0, .20, .04),
            S.dot('iron', (0, 0), .13, .486, 16, .18),
        ], rot_y(32), (-.06, 0, .38)),
        *move(cyl_z('gold', .16, .03, 16, 0, 0, 0, .06), rot_x(90), (.02, -.22, .48)),
    ]
    return out


def construction_site_exterior_32(s):
    """3-2 工地旁柏油便道與施工碎石場（無灰格線地坪、無斜斷斑馬線、無人孔蓋！）：發財車＋水泥攪拌機＋紅磚棧板＋電纜捲盤＋工作燈架！"""
    z = -.009
    s.out.append(ground(s, 'paveDeep', [(-8, -6), (18, -6), (18, 13), (-8, 13)], z - .006, mix=.08))
    s.out.append(ground(s, 'paveB', [(-.82, -2.5), (14.2, -2.5), (14.2, 9.6), (-.82, 9.6)], z - .004, mix=.09))
    # 左側工地柏油便道＋對齊完整的斑馬線＋黃黑路緣石
    s.out.append(ground(s, 'road', [(-8, -6), (-.82, -6), (-.82, 13), (-8, 13)], z - .003, mix=.09))
    for r in range(11):
        gx, gy = s.xy(-.82, -1.6 + r * 1.0)
        s.out += wbox('gold' if r % 2 == 0 else 'iron', .14, .68, .020, gx, gy, z + .006, .04 if r % 2 == 0 else .16)
    # 完整置中 4 條斑馬線（對齊車道，無殘缺半截！）
    for k in range(4):
        bx, by = s.xy(-3.05 + k * .56, 6.75)
        s.out += wbox('trim', .30, 1.02, .008, bx, by, z + .002, .02)
    # 後方低矮工地浪板圍籬
    for col in range(-1, 10):
        fx, fy = s.xy(col + .5, -2.35)
        s.out += wbox_b('wain' if col % 2 == 0 else 'trim', .74, .06, .48, fx, fy, z + .24, .06)
    s.out += wbox('gold', 8.8, .07, .06, *s.xy(4.5, -2.35), z + .49, .04)
    # 左側：藍白發財小貨車＋歐兜邁＋橘色三角錐
    s.put(kei_truck_32(), -1.96, 3.65, z, 90, 'out')
    s.put(taiwan_scooter('ember', 'iron', basket=False), -2.28, 1.35, z, -12, 'out')
    s.put(cone_32(), -1.12, 6.25, z, 8, 'out')
    s.put(cone_32(), -2.92, 5.55, z, -14, 'out')
    # 右側施工堆料場（已拿掉護欄底下斷裂的黃虛線！）
    s.put(cement_mixer_32(), 11.48, 2.95, z, -28, 'out')
    s.put(cone_32(), 10.22, 2.15, z, 0, 'out')
    s.put(cone_32(), 10.42, 5.15, z, 20, 'out')
    s.put(cone_32(), 10.92, 6.45, z, -12, 'out')
    # 兩組黃黑護欄＋大木捲線盤＋工作三腳架燈＋紅磚疊棧板＋水泥塊疊
    px, py = s.xy(10.98, 4.18)
    s.out += move([
        post('iron', (-.74, 0, 0), (-.62, 0, .64), .026, .026, 8, k=2),
        post('iron', (.74, 0, 0), (.62, 0, .64), .026, .026, 8, k=2),
        *wbox('gold', 1.66, .09, .20, 0, 0, .60, .04),
        *wbox('iron', .30, .10, .21, -.44, 0, .60, .14),
        *wbox('iron', .30, .10, .21, .44, 0, .60, .14),
    ], turn(math.radians(90)), (px, py, z))
    s.put([
        *cyl_z('wood', .40, .06, 20, 0, 0, .0, .10),
        *cyl_z('iron', .25, .36, 18, 0, 0, .06, .16),
        *cyl_z('wood', .40, .06, 20, 0, 0, .42, .10),
        *cyl_z('ember', .08, .04, 12, 0, 0, .48, .04),
    ], 11.45, 5.82, z, 15, 'out')
    s.put([
        *wbox_b('wood', 1.00, .78, .08, 0, 0, .04, .10),
        *wbox_b('brick', .86, .62, .22, 0, 0, .19, .08),
        *wbox_b('brickB', .82, .58, .18, 0, 0, .39, .08),
        *wbox('ember', .84, .60, .04, 0, 0, .50, .04),
    ], 10.65, .95, z, -12, 'out')
    # 工地灰色空心磚疊＋藍色帆布料堆＋可攜式三腳黃工作燈
    s.put([
        *wbox_b('paveB', .46, .34, .22, -.16, 0, .11, .08),
        *wbox_b('paveDeep', .46, .34, .22, .16, .08, .33, .10),
    ], 9.95, 6.28, z, 12, 'out')
    s.put(street_lamp('iron', 'gold', h=1.35, arm_dir=-1), 11.82, 4.78, z, 0, 'out')
    # 後方給客人走的淺水泥踏板帶
    for col in range(-1, 10):
        bx, by = s.xy(col + .5, -1.35)
        s.out += wbox('paveB', .68, .62, .012, bx, by, z + .003, .04)
    # 唯一一盆工地角落水泥盆尖葉小花（無綠球！）
    px, py = s.xy(11.65, 1.85)
    s.out += [
        *cyl_z('pot', .22, .32, 20, px, py, z, .12),
        *leafy_flower_cluster_g(at=(px, py, z + .31), r=.24, h=.26, flower_slot='gold', seed=3.2),
    ]


def shop_3_2():
    """3-2 十一點半（9×7，工地旁的鐵皮屋，客人在後面 z=-1，雙後斜切角！）"""
    pts = [
        (.95, -.03, 0),        # 0: back wall low (guests at z=-1!)
        (8.05, -.03, 0),       # 1: back-right chamfer
        (9.03, .95, 0),        # 2: right tall wall
        (9.03, 7.03, 0),       # 3: front tall wall
        (-.03, 7.03, 0),       # 4: left tall wall
        (-.03, .95, 0),        # 5: back-left chamfer
    ]
    s = Shop(
        '3-2', VENUE, MAP_32, pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[2, 0], [3, 0], [5, 0], [6, 0]], wash=None, washed=None),
        PAL_32,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_32
    g = lambda i: s.seg[(i, 'line')]

    # 後牆與雙後斜切角全部低矮開放（客人在 z=-1 完整見臉與泡泡！）
    for i in (0, 1, 5):
        s.wall(g(i), None, base=False, outer='brick', tall=.24, coping='cap')
    for cx_p, cz_p in ((9.08, .95), (-.08, .95)):
        s.put([*wbox_b('cap', .20, .20, WALL_H, 0, 0, WALL_H / 2, .14), *wbox('ember', .24, .24, .06, 0, 0, WALL_H, .05)], cx_p, cz_p, 0.0)

    # 左右真 3D 浪板鐵皮牆＋前排低矮開放（開一扇小採光高氣窗順便讓 s.glass 非空且更有鐵皮屋真實感！）
    p_r, p_f, p_l = g(2), g(3), g(4)
    s.wall(p_r, low=None, high='wall', holes=[Hole(s.u(p_r, 9.03, 5.45), 1.05, .95, 1.56, .0, (2, 1), 'trim')], base='capDeep')
    s.wall(p_l, low=None, high='wall', holes=[Hole(s.u(p_l, -.03, 5.45), 1.05, .95, 1.56, .0, (2, 1), 'trim')], base='capDeep')
    s.wall(p_f, None, base=False, outer='brick', tall=.24, coping='cap')
    corrugated_ribs_32(s, p_r, .10, p_r.L - 2.35, .02, 1.88, .15, 'wainB')
    corrugated_ribs_32(s, p_l, 2.35, p_l.L - .10, .02, 1.88, .15, 'wainB')
    s.band([p_r, p_l], 1.92, 'cap')
    # 前左右三層角鐵造型柱（寬 .34 包住 TH=0.16m 外牆端面，徹底零 HOLES！）
    for cx_p, cz_p in ((9.14, 7.12), (-.14, 7.12)):
        s.put(pillar_cap('cap', 'trim', 'ember', .34, WALL_H + .04, .14, emblem='3-2'), cx_p, cz_p, 0.0)
    # 左牆：工業大電扇！右牆：三頂安全帽掛牆上＋橘色反光背心！
    s.solid += hang(p_l, industrial_fan_32(), s.u(p_l, -.03, 3.65), 1.32, d=.028)
    s.solid += hang(p_r, hardhat_rack_32(), s.u(p_r, 9.03, 3.55), 1.32, d=.028)

    # 橘色工業吊燈（鐵臂鎖牆！）
    for lx, lz, sd in ((.50, 2.05, -1), (8.50, 2.05, 1)):
        s.put(wall_lamp('iron', 'lamp', 'bulb', sd=sd, arm=.44), lx, lz, 1.54)

    # ================= 檯面（100% 符合 MAP_32，(7,6) T 垃圾桶完全留空！） =================
    counter_rimmed(s, [(1, -.025, 0), (8, -.025, 0), (8, 1, .16), (1, 1, .16)], body='cab', top='top', rim='knob')
    mount_doors(s, [(x + .5, 1.0 - .034 / T, 0, 'double' if x % 2 else 'drawers', .54) for x in range(1, 8)], panel='cabDoor', frame='cab', accent='trim', metal='knob')
    for col in (2, 3, 5, 6):
        pass_tray(s, col, 0, rim='cloth', base='trim', stripe='gold')

    # 左右排 (0, 1..5) 與 (8, 1..5)
    counter_rimmed(s, [(-.025, 1, 0), (1, 1, .14), (1, 6, .14), (-.025, 6, 0)], body='cab', top='top', rim='knob')
    counter_rimmed(s, [(8, 1, .14), (9.025, 1, 0), (9.025, 6, 0), (8, 6, .14)], body='cab', top='top', rim='knob')
    mount_doors(s, [
        (1.0 - .034 / T, z_c, 90, 'drawers' if i % 2 else 'single', .56) for i, z_c in enumerate((1.5, 2.5, 3.5, 4.5, 5.5))
    ] + [
        (8.0 + .034 / T, z_c, -90, 'single' if i % 2 else 'open', .56) for i, z_c in enumerate((1.5, 2.5, 3.5, 4.5, 5.5))
    ], panel='cabDoor', frame='cab', accent='trim', metal='knob')

    # 中央直切菜島 (4, 2..4)CCC
    counter_rimmed(s, [(4, 2, .22), (5, 2, .22), (5, 5, .22), (4, 5, .22)], body='wain', top='top', rim='knob', slats_slot='wain')

    # 前排 row 6: #=KK=GGT# -> counter ONLY on (1,6)= and (4,6)=! KK(2..3,6), GG(5..6,6), T(7,6) OPEN!
    counter_rimmed(s, [(1, 6, .12), (2, 6, .12), (2, 7.02, 0), (1, 7.02, 0)], body='cab', top='top', rim='knob')
    counter_rimmed(s, [(4, 6, .12), (5, 6, .12), (5, 7.02, 0), (4, 7.02, 0)], body='cab', top='top', rim='knob')

    # # 角落擺設（方形木工具箱＋橘灰工程零件箱，絕無像垃圾桶的圓桶！）
    s.put([*wbox_b('woodDark', .44, .34, .22, 0, 0, .11, .10), *wbox_b('ember', .38, .28, .16, 0, 0, .30, .06), *wbox('gold', .16, .04, .05, 0, -.15, .30, .02)], .48, 6.48, .002, 8)
    s.put([*wbox_b('water', .42, .34, .24, 0, 0, .12, .06), *wbox('ember', .44, .36, .05, 0, 0, .265, .04), *wbox('trim', .16, .06, .08, -.16, 0, .33, .02)], 8.48, 6.48, .002, -10)

    draw_concrete_floor_32(s)
    construction_site_exterior_32(s)
    s.tiled([' ' * 9 for _ in range(7)], kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


# ==================================================================
# 3-3 補菜！補菜！（10×7，傳統市場熱鬧攤位：
# 客人在後面 row 0，後牆矮開！小方磚地、左右紅白塑膠布棚、菜籃裝飾、吊掛磅秤、隔壁菜攤與水果攤！）
# ==================================================================
MAP_33 = [
    '#=PP=PP==#',
    'D........D',
    '=...CC...=',
    '1...CC...3',
    '=...==...=',
    '2........=',
    '#KKK=SS=T#',
]

PAL_33 = dict(
    wall='#b8ac9c',         # 傳統市場暖米小方磚牆（均亮落入 165～180）
    wallDeep='#9a8c7b',
    wain='#b5392f',         # 市場喜氣鮮紅棚布與攤裙
    wainB='#c44e43',
    wainDeep='#7f231a',
    trim='#bfb9ad',         # 柔米白方磚／紅白塑膠棚白條
    trimDeep='#a39d92',
    reveal='#b0bbb4',
    cap='#8a2820',          # 深紅鋼架壓頂
    capDeep='#5a1812',
    tile='#b2afa3',         # 市場小方磚（柔米灰）
    tileB='#92aa9f',        # 市場小方磚（嫩玉綠跳色，無分隔線！）
    grout='#828e88',
    brick='#8c847a',
    brickB='#7a7268',
    brickDeep='#57514a',
    mortar='#aba49b',
    kick='#3b2d2a',
    cab='#b83e33',          # 鮮紅市場攤櫃框
    cabDeep='#7f251d',
    cabDoor='#c2bab0',      # 暖奶油門板
    top='#9da5a9',          # 不鏽鋼攤檯
    topDeep='#727c82',
    wood='#a37846',         # 市場竹菜籃／木水果箱
    woodDark='#6b4824',
    woodPale='#bfa678',
    knob='#cc9c38',         # 銅黃秤盤與黃塑膠籃點綴
    glass='#a6bfba',
    glassDeep='#789f96',
    shine='#c8cdcf',
    metal='#adb3b7',
    metalDark='#5f676b',
    iron='#303234',
    lamp='#c79536',         # 暖黃市場吊燈罩
    lampDeep='#8f6418',
    bulb='#dfd094',
    gold='#d1a530',         # 黃色市場塑膠菜籃
    crisp='#b0732b',
    ember='#cc5f22',        # 橘子水果色
    cloth='#b8382c',        # 紅白塑膠布棚紅條
    red='#bd362e',          # 蘋果／番茄／辣椒
    petalA='#cf8674',
    petalB='#d4c37c',
    petalC='#8a71ab',       # 葡萄／茄子色
    water='#6699ba',
    waterDeep='#3f6e8f',
    foam='#c4c2ba',
    slate='#313834',
    chalk='#bfbdb4',
    rope='#ad9772',
    pot='#b0714a',
    potDeep='#7a482a',
    leaf='#488546',
    leafDark='#2a5629',
    leafB='#6ca856',
    pave='#a19b91',         # 傳統市場溼潤石地
    paveB='#918b81',
    paveDeep='#726c64',
    road='#5c5954',
    roadDeep='#45433f',
    line='#beb8ae',
    grass='#638a4b',
    grassDeep='#446330',
)

HALL_33 = dict(tileA='#b2afa3', tileB='#92aa9f', grout='#828e88')


def draw_small_tiles_33(s):
    """傳統市場無縫小方磚（嫩玉綠＋奶白交錯棋盤，零分隔線、零鑲邊框！）"""
    zd = .0010
    p0, p1 = s.xy(0.0, 7.0), s.xy(10.0, 0.0)
    s.solid.append(S.quad('tile', [(p0[0], p0[1], zd - .0004), (p1[0], p0[1], zd - .0004), (p1[0], p1[1], zd - .0004), (p0[0], p1[1], zd - .0004)], (0, 0, 1), .02))
    step = .5
    for r in range(14):
        for c in range(20):
            if (r + c) % 2 == 0:
                ax, ay = s.xy(c * step, (r + 1) * step)
                bx, by = s.xy((c + 1) * step, r * step)
                s.solid.append(S.quad('tileB', [(ax, ay, zd), (bx, ay, zd), (bx, by, zd), (ax, by, zd)], (0, 0, 1), .04))


def red_white_tarp_33(width_y=4.80, reach_x=1.34, drop_z=.34, side=1):
    """紅白塑膠布棚（每條 6 面封閉斜面稜柱＋鐵支架落地＋外緣垂掛暖黃夜市燈串，絕不浮空漏背！）"""
    out = []
    n_s = 12
    sy_step = width_y / n_s
    z_hi, z_lo, th = 1.92, 1.92 - drop_z, .036
    x0, x1 = (0.0, reach_x) if side > 0 else (-reach_x, 0.0)
    z0, z1 = (z_hi, z_lo) if side > 0 else (z_lo, z_hi)
    for i in range(n_s):
        y0 = -width_y / 2 + i * sy_step
        y1 = y0 + sy_step
        sl = 'cloth' if i % 2 == 0 else 'trim'
        out += [
            S.quad(sl, [(x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0)], (0, 0, 1), .04),
            S.quad('trimDeep', [(x0, y1, z0 - th), (x1, y1, z1 - th), (x1, y0, z1 - th), (x0, y0, z0 - th)], (0, 0, -1), .14),
            S.quad(sl, [(x0, y0, z0 - th), (x1, y0, z1 - th), (x1, y0, z1), (x0, y0, z0)], (0, -1, 0), .08),
            S.quad(sl, [(x1, y1, z1 - th), (x0, y1, z0 - th), (x0, y1, z0), (x1, y1, z1)], (0, 1, 0), .08),
            S.quad(sl, [(x0, y1, z0 - th), (x0, y0, z0 - th), (x0, y0, z0), (x0, y1, z0)], (-1, 0, 0), .10),
            S.quad(sl, [(x1, y0, z1 - th), (x1, y1, z1 - th), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), .10),
        ]
        xd = side * reach_x - side * .012
        out += wbox_b(sl, .024, sy_step, .15, xd, (y0 + y1) / 2, z_lo - .085, .06)
        # 棚下暖黃小燈泡（每三條一盞！）
        if i % 3 == 1:
            out.append(S.blob('bulb', (side * (reach_x - .18), (y0 + y1) / 2, z_lo - .12), (.045, .045, .048), 10, 6, low=-.2, mix=.0))
    for yy in (-width_y / 2 + .08, 0.0, width_y / 2 - .08):
        out.append(post('iron', (0.0, yy, z_hi - .52), (side * (reach_x - .08), yy, z_lo - .04), .016, .016, 8, k=2))
        out.append(post('iron', (side * (reach_x - .06), yy, .0), (side * (reach_x - .06), yy, z_lo - .04), .020, .018, 8, k=2))
    return out


def market_scale_33():
    """flat-on-wall 3-3 傳統市場圓盤吊秤（鎖牆彎臂＋大紅框錶盤＋刻度指針＋下掛亮黃銅秤盤！）"""
    out = [
        post('iron', (0, .30, 0), (0, .30, .18), .018, .016, 8, k=2),
        post('iron', (0, .30, .18), (0, .16, .18), .016, .016, 8, k=2),
        *cyl_z('cloth', .19, .052, 24, 0, .02, .14, .05),
        S.dot('trim', (0, .02), .162, .196, 24, .0),
        *[S.dot('iron', (math.cos(k * math.tau / 8) * .135, .02 + math.sin(k * math.tau / 8) * .135), .011, .200, 6, .0) for k in range(8)],
        S.line('red', [(0, .02), (.085, .125)], .016, .204, .0),
        post('metal', (0, -.15, .17), (-.12, -.29, .17), .008, .008, 6, k=2),
        post('metal', (0, -.15, .17), (.12, -.29, .17), .008, .008, 6, k=2),
        S.lathe('knob', [(0, -.26), (.17, -.26), (.13, -.31), (0, -.31)], 20, (0, 0, .17), mix=.05),
    ]
    return out


def market_baskets_wall_33():
    """flat-on-wall 3-3 牆掛裝飾竹篩＋捲掛紅白塑膠提袋（純色無字，非食材！）"""
    out = [*wbox('wood', 1.12, .06, .028, 0, .18, .014, .08)]
    for dx, col in ((-.36, 'woodPale'), (0.0, 'gold'), (.36, 'woodPale')):
        out += [
            S.dot(col, (dx, .02), .145, .036, 20, .08),
            S.dot('woodDark', (dx, .02), .112, .040, 18, .14),
            S.dot(col, (dx, .02), .098, .044, 18, .04),
        ]
    # 中間下方吊掛一串紅白塑膠袋捲（市場超有辨識度！）
    for k in range(3):
        out += wbox('cloth' if k % 2 == 0 else 'trim', .16, .20, .020, -.16 + k * .16, -.16, .032, .02)
    return out


def market_produce_stall_33(kind='flower'):
    """standing 3-3 隔壁市場裝飾攤：右側花攤（尖葉盆栽＋五瓣小花）、左側布匹毛巾雜貨攤（捲布筒＋疊布巾，零圓球／零圓盤食材！），兩層階梯完全淨空不穿模！"""
    out = [
        *wbox_b('woodDark', .86, 2.85, .36, 0, 0, .18, .12),    # x in [-0.43, +0.43], top z=0.36
        *wbox_b('wood', .44, 2.80, .28, .21, 0, .48, .08),      # x in [-0.01, +0.43], top z=0.62
    ]
    if kind == 'flower':
        pot_cols = ('pot', 'metal', 'trim', 'pot', 'water')
        fl_cols = ('petalA', 'gold', 'red', 'trim', 'petalA')
        for ti, (tx, tz) in enumerate(((-.22, .36), (.21, .62))):
            for k in range(5):
                ty = -1.08 + k * .54
                pc = pot_cols[(k + ti) % 5]
                fc = fl_cols[(k + ti * 2) % 5]
                # 陶盆或鐵桶花器（r=0.125/0.14，完全落在階梯寬度 0.42m 內！）＋尖葉叢與五瓣小花
                out += cyl_z(pc, .125, .17, 14, tx, ty, tz, .08)
                out += cyl_z(pc, .140, .03, 14, tx, ty, tz + .16, .04)
                out += leafy_flower_cluster_g(at=(tx, ty, tz + .18), r=.165, h=.21, flower_slot=fc, seed=k * 1.1 + ti * 2.3)
                if k in (1, 3) and ti == 0:
                    out.append(post('woodDark', (tx - .17, ty, tz), (tx - .17, ty, tz + .44), .008, .008, 6, k=2))
                    out += wbox('trim', .020, .16, .12, tx - .17, ty, tz + .48, .02)
                    out += wbox('cloth', .024, .14, .032, tx - .17, ty, tz + .52, .02)
    else:
        # 左側市場布匹與毛巾雜貨攤（直放捲布筒＋彩色折疊布巾疊，零圓盤零圓球，完全不穿插階梯！）
        bolt_cols = ('cloth', 'water', 'gold', 'trim', 'ember')
        for ti, (tx, tz) in enumerate(((-.22, .36), (.21, .62))):
            for k in range(5):
                ty = -1.08 + k * .54
                bc = bolt_cols[(k + ti) % 5]
                if (k + ti) % 2 == 0:
                    # 兩捲＋上捲彩色布匹捲筒（沿攤面長軸擺放，寬度僅 0.28m 完全落在 0.42m 階梯內）
                    out += move(cyl_z(bc, .068, .36, 12, 0, 0, -.18, .06), rot_x(90), (tx - .068, ty, tz + .068))
                    out += move(cyl_z(bolt_cols[(k + ti + 2) % 5], .065, .36, 12, 0, 0, -.18, .06), rot_x(90), (tx + .068, ty, tz + .065))
                    out += move(cyl_z('trim', .062, .34, 12, 0, 0, -.17, .04), rot_x(90), (tx, ty, tz + .176))
                else:
                    # 整齊折疊的彩色條紋方巾／帆布疊（明顯為生活雜貨布品！）
                    c2 = bolt_cols[(k + ti + 1) % 5]
                    out += wbox_b(bc, .28, .34, .07, tx, ty, tz + .035, .04)
                    out += wbox_b('trim', .26, .32, .06, tx, ty, tz + .10, .03)
                    out += wbox_b(c2, .24, .30, .06, tx, ty, tz + .16, .04)
                if k in (1, 3) and ti == 0:
                    out.append(post('woodDark', (tx - .17, ty, tz), (tx - .17, ty, tz + .42), .008, .008, 6, k=2))
                    out += wbox('trim', .020, .16, .12, tx - .17, ty, tz + .46, .02)
                    out += wbox('cloth', .024, .14, .032, tx - .17, ty, tz + .50, .02)
    return out


def market_exterior_33(s):
    """3-3 傳統早市熱鬧街巷：濕潤石板鋪面＋反光小水漬＋圓鐵水溝蓋＋紅白布棚＋雙側蔬果攤＋買菜歐兜邁＋菜籃腳踏車＋保麗龍冰盒＋市場圓傘＋串燈！"""
    z = -.009
    s.out.append(ground(s, 'paveDeep', [(-8, -6), (18, -6), (18, 13), (-8, 13)], z - .006, mix=.06))
    pave_grid(s, -5.0, -2.5, 15.0, 9.8, .92, .92, 'pave', 'paveB', z, seed=331, gap=0.0)
    # 市場小巷濕潤柏油緣邊＋兩灘淺藍反光水漬（無圓鐵人孔蓋！）
    for gx, gy, rx, ry in ((-1.95, 2.35, .42, .26), (11.95, 2.95, .38, .22)):
        px, py = s.xy(gx, gy)
        s.out.append(S.dot('water', (px, py), rx * .72, z + .009, 14, .06))
    # 後巷客人區石板＋低矮後排鄰居早市攤簷（不擋 z=-1 客人臉與泡泡！）
    for col in range(-1, 11):
        px, py = s.xy(col + .5, -1.35)
        s.out += wbox('paveB', .68, .62, .012, px, py, z + .003, .04)
    for col in range(-2, 12, 2):
        px, py = s.xy(col + .8, -2.42)
        s.out += wbox_b('cloth' if (col // 2) % 2 == 0 else 'water', 1.32, .46, .26, px, py, z + .13, .05)
        s.out += wbox('trim', 1.36, .50, .04, px, py, z + .28, .02)
    # 左右紅白塑膠布棚（中後段 z=2.55 展開，前段左右菜攤／水果攤 100% 露天明亮可見！）
    s.put(red_white_tarp_33(3.10, 1.15, .30, side=-1), -.16, 2.55, z, 0, 'out')
    s.put(red_white_tarp_33(3.10, 1.15, .30, side=1), 10.16, 2.55, z, 0, 'out')
    # 左側市場布匹竹篩雜貨攤＋右側市場盆栽鮮花攤（零圓球蔬果食材！）
    s.put(market_produce_stall_33('goods'), -1.45, 5.45, z, 8, 'out')
    s.put(market_produce_stall_33('flower'), 11.45, 5.45, z, -172, 'out')
    # 左外街景群組：買菜腳踏車＋白保麗龍冰盒＋藍／黃塑膠菜籃疊＋市場矮燈柱
    s.put(vintage_bicycle('water', 'woodPale'), -2.72, 3.85, z, 78, 'out')
    s.put([*wbox_b('foam', .56, .40, .28, 0, 0, .14, .03), *wbox('water', .58, .06, .06, 0, 0, .22, .02)], -2.35, 1.35, z, 12, 'out')
    s.put(street_lamp('cap', 'bulb', h=1.48, arm_dir=1), -2.62, 5.18, z, 0, 'out')
    # 右外街景群組：買菜歐兜邁機車＋大保麗龍箱＋成排堆疊塑膠菜籃＋市場紅燈籠燈柱！
    s.put(taiwan_scooter('cloth', 'woodDark', basket=True), 12.72, 3.85, z, -102, 'out')
    s.put([*wbox_b('foam', .52, .38, .28, 0, 0, .14, .03), *wbox('red', .54, .05, .05, 0, 0, .22, .02)], 12.35, 1.45, z, -16, 'out')
    s.put(street_lamp('cap', 'bulb', h=1.48, arm_dir=-1), 12.58, 5.15, z, 0, 'out')
    # 兩側經典紅塑膠市場矮圓凳＋堆高的黃紅塑膠菜籃裝飾組＋西瓜箱
    for bx, bz, yaw in ((-1.15, 1.35, 18), (11.15, 1.35, -15)):
        s.put([*wbox_b('gold', .44, .36, .22, 0, 0, .11, .06), *wbox_b('cloth', .40, .32, .20, .03, -.02, .32, .06)], bx, bz, z, yaw, 'out')
    for sx_s, sz_s in ((-1.85, 2.85), (11.85, 2.85)):
        s.put([*cyl_z('cloth', .16, .04, 16, 0, 0, .28, .04), *[post('cloth', (math.cos(a) * .12, math.sin(a) * .12, .28), (math.cos(a) * .16, math.sin(a) * .16, 0), .02, .016, 6, k=2) for a in (0.7, 2.3, 3.9, 5.5)]], sx_s, sz_s, z, 0, 'out')
    # 前街角落小木頭立牌＋木花盒（尖葉小花，不像可以拿的高麗菜！）
    s.put(a_frame_sign('woodDark', 'cloth', 'gold'), -.52, 7.52, z, -12, 'out')
    s.put([*wbox_b('wood', .56, .34, .18, 0, 0, .09, .08), *leafy_flower_cluster_g(at=(-.14, 0, .17), r=.18, h=.20, flower_slot='gold', seed=1.0), *leafy_flower_cluster_g(at=(.14, 0, .17), r=.18, h=.20, flower_slot='petalA', seed=2.0)], 10.68, 7.45, z, 18, 'out')


def shop_3_3():
    """3-3 補菜！補菜！（10×7，傳統市場熱鬧攤位，客人在後面 z=-1，前後矮開！）"""
    pts = [(-.03, -.03, 0), (10.03, -.03, 0), (10.03, 7.03, 0), (-.03, 7.03, 0)]
    s = Shop(
        '3-3', VENUE, MAP_33, pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[2, 0], [3, 0], [5, 0], [6, 0]], wash=None, washed=None),
        PAL_33,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_33
    g = lambda i: s.seg[(i, 'line')]

    # 後牆與前牆皆低矮開放（後排客人 z=-1 完整見臉，前排廚師與爐台零遮擋！）
    s.wall(g(0), None, base=False, outer='brick', tall=.24, coping='cap')
    s.wall(g(2), None, base=False, outer='brick', tall=.24, coping='cap')
    for cx_p, cz_p in ((-.14, -.10), (10.14, -.10), (-.14, 7.10), (10.14, 7.10)):
        s.put(pillar_cap('cap', 'trim', 'gold', .34, WALL_H + .04, .14, emblem='3-3'), cx_p, cz_p, 0.0)

    p_r, p_l = g(1), g(3)
    s.wall(p_r, low=None, tile=('tile', .0, WALL_H), high='wall', holes=[Hole(s.u(p_r, 10.03, 5.25), 1.12, .72, 1.56, .18, (2, 1), 'trim')], base='capDeep')
    s.wall(p_l, low=None, tile=('tile', .0, WALL_H), high='wall', holes=[Hole(s.u(p_l, -.03, 5.25), 1.12, .72, 1.56, .18, (2, 1), 'trim')], base='capDeep')
    s.solid += hang(p_l, market_scale_33(), s.u(p_l, -.03, 2.15), 1.32, d=.024)
    s.solid += hang(p_l, market_baskets_wall_33(), s.u(p_l, -.03, 3.65), 1.32, d=.024)
    s.solid += hang(p_r, market_scale_33(), s.u(p_r, 10.03, 2.15), 1.32, d=.024)
    s.solid += hang(p_r, market_baskets_wall_33(), s.u(p_r, 10.03, 3.65), 1.32, d=.024)
    s.band([p_r, p_l], 1.92, 'cloth')

    # 暖黃市場吊燈（鐵臂鎖牆）
    for lx, lz, sd in ((.50, 1.55, -1), (9.50, 1.55, 1)):
        s.put(wall_lamp('iron', 'lamp', 'bulb', sd=sd, arm=.44), lx, lz, 1.54)

    # ================= 檯面（100% 符合 MAP_33，(8,6) T 垃圾桶完全留空！） =================
    counter_rimmed(s, [(1, -.025, 0), (9, -.025, 0), (9, 1, .16), (1, 1, .16)], body='cab', top='top', rim='knob')
    mount_doors(s, [(x + .5, 1.0 - .034 / T, 0, 'double' if x % 2 else 'drawers', .54) for x in range(1, 9)], panel='cabDoor', frame='cab', accent='gold', metal='knob')
    for col in (2, 3, 5, 6):
        pass_tray(s, col, 0, rim='cloth', base='trim', stripe='gold')

    counter_rimmed(s, [(-.025, 1, 0), (1, 1, .14), (1, 6, .14), (-.025, 6, 0)], body='cab', top='top', rim='knob')
    counter_rimmed(s, [(9, 1, .14), (10.025, 1, 0), (10.025, 6, 0), (9, 6, .14)], body='cab', top='top', rim='knob')
    mount_doors(s, [
        (1.0 - .034 / T, z_c, 90, 'single' if i % 2 else 'open', .56) for i, z_c in enumerate((1.5, 2.5, 3.5, 4.5, 5.5))
    ] + [
        (9.0 + .034 / T, z_c, -90, 'drawers' if i % 2 else 'single', .56) for i, z_c in enumerate((1.5, 2.5, 3.5, 4.5, 5.5))
    ], panel='cabDoor', frame='cab', accent='gold', metal='knob')

    # 中央 2×3 市場熱鬧補菜島 (4..5, 2..4)
    counter_rimmed(s, [(4, 2, .22), (6, 2, .22), (6, 5, .22), (4, 5, .22)], body='wain', top='top', rim='knob', slats_slot='wain')
    # row 6: #KKK=SS=T# -> counter ONLY on (4,6)= and (7,6)=! (8,6)T 完全留空！
    counter_rimmed(s, [(4, 6, .12), (5, 6, .12), (5, 7.02, 0), (4, 7.02, 0)], body='cab', top='top', rim='knob')
    counter_rimmed(s, [(7, 6, .12), (8, 6, .12), (8, 7.02, 0), (7, 7.02, 0)], body='cab', top='top', rim='knob')

    # # 角落擺設（空黃紅鏤空塑膠籃＋不鏽鋼大湯桶／紅水桶，非食材！）
    s.put([
        *wbox_b('cloth', .42, .34, .18, 0, 0, .09, .06),
        *wbox_b('gold', .40, .32, .16, .02, -.02, .26, .06),
        *wbox('woodDark', .32, .24, .04, .02, -.02, .33, .14),
    ], .50, 6.48, .002, 10)
    s.put([
        *wbox_b('gold', .42, .34, .18, 0, 0, .09, .06),
        *wbox_b('cloth', .40, .32, .16, -.02, .02, .26, .06),
        *wbox('woodDark', .32, .24, .04, -.02, .02, .33, .14),
    ], 9.48, 6.48, .002, -12)

    draw_small_tiles_33(s)
    market_exterior_33(s)
    s.tiled([' ' * 10 for _ in range(7)], kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


# ==================================================================
# 3-4 中央廚房（11×7，銀白配薄荷綠，左備料／右爐台地板與燈光明顯分區，
# 右側與右前客人 -> 右牆／前牆矮開！大排煙管、不鏽鋼推車、後門卸貨區！）
# ==================================================================
MAP_34 = [
    '#1=C=#=KK=#',
    'C.........K',
    '2....=....=',
    '=....=....P',
    '=....=....P',
    '3.........P',
    '#==T=#FSDP#',
]

PAL_34 = dict(
    wall='#9eaea8',         # 中央廚房沉穩灰薄荷牆（降亮落入 165～180！）
    wallDeep='#7d8d88',
    wain='#528f76',         # 清爽薄荷綠腰牆與櫃色
    wainB='#66a38a',
    wainDeep='#36614f',
    trim='#b0bab6',
    trimDeep='#929c98',
    reveal='#a5b5ae',
    cap='#465751',          # 深薄荷灰鋼框架
    capDeep='#2b3632',
    tile='#9cadA6',         # 左備料區：柔薄荷霧面地坪（均亮落入 165～180！）
    tileB='#88959b',        # 右爐台區：銀灰工業地坪
    grout='#7d8b86',
    brick='#7b8582',        # 卸貨區灰混凝土平台
    brickB='#6c7572',
    brickDeep='#4c5451',
    mortar='#9ea6a4',
    kick='#36423e',
    cab='#4b876e',          # 薄荷綠烤漆鋼櫃
    cabDeep='#2e5746',
    cabDoor='#b4beb9',
    top='#949ea3',          # 拉絲不鏽鋼檯面
    topDeep='#707a80',
    wood='#947550',         # 卸貨區木棧板
    woodDark='#61492c',
    woodPale='#b09a7c',
    knob='#9ca5a9',         # 銀灰拉絲把手
    glass='#9fb8b5',
    glassDeep='#709994',
    shine='#c0cbca',
    metal='#9ea8ad',        # 主角大排煙管／推車不鏽鋼
    metalDark='#5c666c',
    iron='#303638',
    lamp='#7fb3a1',         # 左區冷薄荷燈
    lampDeep='#528574',
    bulb='#c4d0d4',
    gold='#cc9d32',         # 卸貨區黃黑防撞條／右區暖燈
    crisp='#a3763a',
    ember='#bd642e',
    cloth='#48826b',        # 薄荷綠出餐框
    red='#b54b3e',
    petalA='#c48585',
    petalB='#ccB67e',
    petalC='#8496b5',
    water='#6a9cb2',
    waterDeep='#42738a',
    foam='#b0bab6',
    slate='#313d3a',
    chalk='#b4beb9',
    rope='#a69577',
    pot='#709183',
    potDeep='#486659',
    leaf='#4c8248',
    leafDark='#2e562b',
    leafB='#6c9e59',
    pave='#8f999d',         # 後門卸貨區水泥地
    paveB='#7f898d',
    paveDeep='#636c70',
    road='#52595e',
    roadDeep='#3d4247',
    line='#c9a232',
    grass='#5e8049',
    grassDeep='#425e31',
)

HALL_34 = dict(tileA='#9cadA6', tileB='#88959b', grout='#7d8b86')


def draw_two_zone_floor_34(s):
    """左右兩區明顯不同地板材質（零分隔線、零鑲邊框！）：
    左 0..5.5 冷薄荷環氧樹酯細碎屑地坪（不單調死白！）；右 5.5..11 銀灰工業防滑金屬圓凸點地！"""
    zd = .0010
    p0, p1 = s.xy(0.0, 7.0), s.xy(5.5, 0.0)
    s.solid.append(S.quad('tile', [(p0[0], p0[1], zd), (p1[0], p0[1], zd), (p1[0], p1[1], zd), (p0[0], p1[1], zd)], (0, 0, 1), .02))
    rng = np.random.default_rng(341)
    for _ in range(360):
        gx, gz = float(rng.uniform(.15, 5.42)), float(rng.uniform(.15, 6.85))
        px, py = s.xy(gx, gz)
        r = float(rng.uniform(.010, .022))
        sl = ('wainB', 'trim', 'grout', 'metal')[int(rng.integers(0, 4))]
        s.solid.append(S.dot(sl, (px, py), r, zd + .0004, 6, float(rng.uniform(.02, .08))))
    q0, q1 = s.xy(5.5, 7.0), s.xy(11.0, 0.0)
    s.solid.append(S.quad('tileB', [(q0[0], q0[1], zd), (q1[0], q0[1], zd), (q1[0], q1[1], zd), (q0[0], q1[1], zd)], (0, 0, 1), .04))
    for r in range(12):
        for c in range(10):
            px, py = s.xy(5.78 + c * .52, .28 + r * .56)
            s.solid.append(S.dot('metal' if (r + c) % 2 == 0 else 'grout', (px, py), .048, zd + .0006, 8, .04))


def exhaust_duct_34():
    """standing 大型不鏽鋼排煙罩＋橫向粗銀排風管（壓低貼牆清楚進 667×325 畫面，不擋爐頭與廚師！）"""
    out = [
        *wbox_b('metal', 2.24, .68, .22, 0, 0, 1.24, .04),
        *wbox('trim', 2.28, .72, .048, 0, 0, 1.12, .03),
        *wbox('metalDark', 2.04, .56, .04, 0, 0, 1.10, .12),
    ]
    for k in range(4):
        out += wbox('metal', 1.84, .04, .016, 0, -.16 + k * .11, 1.08, .06)
    out += [
        *wbox('gold', 1.72, .05, .022, 0, .24, 1.09, .0),
        *cyl_z('metal', .16, .40, 22, -.52, -.08, 1.34, .04),
        *cyl_z('metalDark', .19, .04, 22, -.52, -.08, 1.54, .10),
        *cyl_z('metal', .16, .40, 22, .52, -.08, 1.34, .04),
        *cyl_z('metalDark', .19, .04, 22, .52, -.08, 1.54, .10),
        *move(cyl_z('metal', .15, 2.85, 20, 0, 0, -1.425, .05), rot_y(90), (-.35, -.08, 1.66)),
        *cyl_z('metalDark', .18, .05, 18, -1.75, -.08, 1.64, .10),
    ]
    return out


def kitchen_whiteboard_34():
    """flat-on-wall 3-4 中央廚房潔淨磁性白板＋薄荷框＋彩色磁鐵塊＋不鏽鋼溫度圓錶（零文字！）"""
    return [
        *wbox('wain', .96, .58, .030, 0, 0, .015, .05),
        *wbox('trim', .86, .48, .034, 0, 0, .018, .01),
        *wbox('gold', .10, .08, .012, -.24, .10, .038, .02),
        *wbox('cloth', .16, .08, .012, -.06, .10, .038, .02),
        *wbox('ember', .14, .08, .012, .16, .10, .038, .02),
        *wbox('water', .22, .06, .012, -.16, -.08, .038, .02),
        *wbox('paveDeep', .32, .024, .010, .12, -.08, .037, .06),
        *wbox('metal', .48, .04, .036, 0, -.29, .032, .04),
    ]


def kitchen_utensil_rail_34():
    """flat-on-wall 3-4 備料牆不鏽鋼磁吸掛桿＋量杯＋打蛋器＋圓錶計時器"""
    out = [
        *wbox('metalDark', .92, .055, .028, 0, .16, .014, .10),
        *cyl_z('metal', .12, .04, 20, -.28, -.06, .02, .04),
        *wbox('trim', .09, .09, .042, -.28, -.06, .022, .01),
        post('metal', (0, .16, .028), (0, -.12, .028), .010, .010, 8, k=2),
        S.dot('metal', (0, -.16), .068, .030, 16, .04),
        post('metal', (.28, .16, .028), (.28, -.10, .028), .010, .010, 8, k=2),
        *wbox('wain', .08, .10, .028, .28, -.14, .028, .04),
    ]
    return out


def steel_cart_34():
    """standing 3-4 不鏽鋼雙層推車（四輪＋把手＋兩層亮鋼托架！）"""
    out = []
    for sx in (-.26, .26):
        for sy in (-.18, .18):
            out += cyl_z('iron', .048, .028, 12, sx, sy, 0, .20)
            out.append(post('metal', (sx, sy, .048), (sx, sy, .58 if sx < 0 else .44), .012, .012, 8, k=2))
    out += [
        *wbox_b('metal', .62, .44, .036, 0, 0, .18, .05),
        *wbox_b('metal', .62, .44, .036, 0, 0, .44, .05),
        post('metal', (-.26, -.18, .58), (-.26, .18, .58), .014, .014, 8, k=2),
    ]
    return out


def fridge_van_34():
    """standing 3-4 冷鏈宅配冷藏小貨車（純白車體＋薄荷綠冷鏈條＋幾何雪花圖案，零文字！）"""
    out = [
        *wbox_b('trim', 1.12, 1.38, .66, -.96, 0, .52, .03),
        *wbox('trim', 1.02, 1.34, .56, -.96, 0, 1.10, .03),
        *wbox('glass', .08, 1.18, .44, -1.44, 0, 1.12, .0),
        *wbox('iron', .14, 1.42, .16, -1.52, 0, .28, .16),
        *move(cyl_z('bulb', .08, .05, 14, 0, 0, 0, .0), rot_y(-90), (-1.48, -.46, .56)),
        *move(cyl_z('bulb', .08, .05, 14, 0, 0, 0, .0), rot_y(-90), (-1.48, .46, .56)),
        # 後密封保溫貨箱＋薄荷綠冷鏈條＋頂部冷凍機組！
        *wbox_b('foam', 1.98, 1.44, 1.24, .62, 0, .94, .03),
        *wbox('wain', 2.02, 1.48, .18, .62, 0, .62, .03),
        *wbox('metal', .52, .82, .26, -.02, 0, 1.66, .06),
        *wbox('water', .06, .34, .34, .62, -.73, 1.12, .02),
        *wbox('water', .06, .34, .34, .62, .73, 1.12, .02),
    ]
    for wx in (-.92, .78):
        for wy in (-.72, .72):
            out += move(cyl_z('iron', .24, .16, 20, 0, 0, -.08, .20), rot_x(90), (wx, wy, .24))
            out += move(cyl_z('metal', .12, .18, 14, 0, 0, -.09, .05), rot_x(90), (wx, wy, .24))
    return out


def loading_dock_34(s):
    """3-4 中央廚房冷鏈園區與卸貨車道（無分隔線、無人孔蓋、右花台移至人行道上、不蓋車道線！）："""
    z = -.009
    s.out.append(ground(s, 'paveDeep', [(-7, -6), (18, -6), (18, 13), (-7, 13)], z - .006, mix=.06))
    pave_grid(s, -4.8, -2.5, 13.4, 9.8, 1.0, 1.0, 'pave', 'paveB', z, seed=341, gap=0.0)
    # 前緣左半潔淨薄荷卸貨引導帶（僅戶外，絕不進店！）
    for col in range(0, 4):
        gx, gy = s.xy(col + .5, 7.36)
        s.out += wbox('wainB', .84 * T, .16, .008, gx, gy, z + .004, .03)
    # 右側柏油車道移至 x=13.54 外側，讓花台穩穩站在寬人行道（x=12.88）上，不蓋車道線！
    s.out.append(ground(s, 'road', [(13.54, -6), (18.5, -6), (18.5, 13), (13.54, 13)], z - .003, mix=.08))
    s.out.append(ground(s, 'trim', [(13.38, -6), (13.54, -6), (13.54, 13), (13.38, 13)], z + .002, mix=.02))
    for r in range(8):
        dx, dy = s.xy(14.8, -.8 + r * 1.35)
        s.out += wbox('trim', .12, .62, .008, dx, dy, z + .002, .02)
    # 右人行道花台（尖葉小花，穩居人行道 x=12.88，完全不碰車道線也不擋客人！）
    for k_h, hz in enumerate((1.15, 6.65)):
        hx, hy = s.xy(12.88, hz)
        s.out += wbox_b('paveB', .62, 1.56, .24, hx, hy, z + .12, .08)
        for j_h in (-0.48, 0.0, 0.48):
            s.out += leafy_flower_cluster_g(at=(hx, hy + j_h, z + .24), r=.20, h=.22, flower_slot='gold' if k_h else 'petalA', seed=k_h * 3 + j_h)
    s.put(street_lamp('metalDark', 'bulb', h=1.56, arm_dir=-1), 12.18, .65, z, 0, 'out')
    # 左前與後門可見卸貨區：黃黑防撞條＋棧板貨箱＋明顯的不鏽鋼雙層推車！
    px, py = s.xy(3.15, -.95)
    s.out += [
        *wbox_b('brick', 2.85, 1.25, .14, px, py, z + .07, .08),
        *wbox('gold', 2.88, .12, .15, px, py + .58, z + .075, .04),
        *wbox('iron', .38, .13, .16, px - .82, py + .58, z + .075, .14),
        *wbox('iron', .38, .13, .16, px + .82, py + .58, z + .075, .14),
        *wbox_b('wood', .95, .78, .08, px - .55, py + .08, z + .18, .10),
        *wbox_b('woodPale', .74, .62, .42, px - .55, py + .08, z + .43, .06),
        *wbox_b('trim', .64, .54, .34, px + .65, py + .06, z + .31, .04),
    ]
    # 右前可見卸貨區棧板＋貨箱（手機畫面右側下方一眼看得出是中央廚房卸貨區！）
    s.put([
        *wbox_b('wood', .88, .72, .08, 0, 0, .04, .08),
        *wbox_b('trim', .68, .54, .30, 0, 0, .23, .04),
        *wbox('wain', .70, .56, .04, 0, 0, .40, .03),
    ], 12.15, 7.62, z, -12, 'out')
    s.put(fridge_van_34(), -2.25, 4.35, z, 90, 'out')
    s.put(steel_cart_34(), -1.18, 3.05, z, 12, 'out')
    s.put(steel_cart_34(), -1.12, 6.08, z, -12, 'out')
    s.put(steel_cart_34(), 5.55, 7.58, z, 0, 'out')
    s.put([
        *wbox_b('water', .92, .76, .08, 0, 0, .04, .06),
        *wbox_b('trim', .76, .58, .34, 0, 0, .25, .04),
        *wbox('wain', .78, .60, .05, 0, 0, .44, .04),
    ], -.55, 7.62, z, 4, 'out')
    for bx, bz in ((-.92, 7.12), (12.05, 1.35)):
        s.put([*cyl_z('gold', .075, .52, 16, 0, 0, 0, .04), *cyl_z('iron', .080, .08, 16, 0, 0, .34, .16)], bx, bz, z, 0, 'out')
    s.put(street_lamp('metalDark', 'bulb', h=1.56, arm_dir=1), -1.85, 7.18, z, 0, 'out')


def shop_3_4():
    """3-4 中央廚房（11×7，左備料／右爐台，客人在右邊與右前方，右牆與前牆矮開！）"""
    pts = [(-.03, -.03, 0), (11.03, -.03, 0), (11.03, 7.03, 0), (-.03, 7.03, 0)]
    s = Shop(
        '3-4', VENUE, MAP_34, pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[10, 3], [10, 4], [10, 5], [9, 6]], wash=None, washed=None),
        PAL_34,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_34
    g = lambda i: s.seg[(i, 'line')]

    # 後牆與左牆高起（裝大排煙管、冷薄荷燈 vs 暖燈光）；右牆與前牆矮開（讓右側＋右前客人完整露臉！）
    p_b, p_l = g(0), g(3)
    s.wall(p_b, low=None, tile=('subway', .0, 1.45), high='wall', holes=[Hole(s.u(p_b, 2.5, -.03), 1.42, .62, 1.54, .0, (2, 1), 'trim')], base='capDeep')
    s.wall(p_l, low=None, tile=('subway', .0, 1.45), high='wall', holes=[Hole(s.u(p_l, -.03, 3.5), 1.48, .62, 1.54, .0, (2, 1), 'trim')], base='capDeep')
    s.band([p_b, p_l], 1.92, 'wain')
    # 右牆與前牆矮開
    s.wall(g(1), None, base=False, outer='brick', tall=.24, coping='cap')
    s.wall(g(2), None, base=False, outer='brick', tall=.24, coping='cap')
    for cx_p, cz_p in ((11.14, -.10), (-.14, 7.12)):
        s.put(pillar_cap('cap', 'trim', 'wain', .34, WALL_H + .04, .14, emblem='3-4'), cx_p, cz_p, 0.0)
    # 左牆備料區：磁性白板＋不鏽鋼工具掛桿＋冷薄荷 LED 燈條
    s.solid += hang(p_l, kitchen_whiteboard_34(), s.u(p_l, -.03, 5.25), 1.32, d=.024)
    s.solid += hang(p_l, kitchen_utensil_rail_34(), s.u(p_l, -.03, 1.85), 1.28, d=.024)
    s.solid += hang(p_b, kitchen_utensil_rail_34(), s.u(p_b, 4.55, -.03), 1.32, d=.024)

    # 右爐台區上方＋明顯可見的外側不鏽鋼排風管（667×325 也看得到排煙系統主角！）
    s.put(exhaust_duct_34(), 8.0, .42, 0.0)
    s.put([*move(cyl_z('metal', .14, 3.6, 18, 0, 0, -1.8, .05), rot_y(90), (0, 0, 1.56)), *cyl_z('metalDark', .17, .05, 16, 1.2, 0, 1.54, .10), *cyl_z('metalDark', .17, .05, 16, -.6, 0, 1.54, .10)], 2.8, .28, 0.0)
    # 左右分區不同色溫燈具（左冷薄荷白燈／右暖金燈）
    s.put(wall_lamp('metal', 'lamp', 'bulb', sd=-1, arm=.44), .50, 2.25, 1.48)
    s.put(wall_lamp('metal', 'gold', 'gold', sd=1, arm=.44), 8.20, .50, 1.46)

    # ================= 中間玻璃分區燈柱 (5,0)# 與 (5,6)#（左冷薄荷燈／右暖琥珀燈，清晰區分雙區！） =================
    for pz_c in (.48, 6.48):
        s.put([
            *wbox_b('metalDark', .42, .42, .30, 0, 0, .15, .12),
            *wbox('metal', .46, .46, .06, 0, 0, .33, .05),
            *wbox('glass', .36, .08, .22, 0, 0, .47, .0),
            *wbox('wainB', .14, .10, .06, -.10, 0, .61, .02),
            *wbox('gold', .14, .10, .06, .10, 0, .61, .02),
        ], 5.50, pz_c, 0.0)

    # ================= 檯面（100% 符合 MAP_34，(3,6) T 垃圾桶完全留空！） =================
    # row 0: #1=C=#=KK=#
    counter_rimmed(s, [(1, -.025, 0), (5, -.025, 0), (5, 1, .14), (1, 1, .14)], body='cab', top='top', rim='metal')
    counter_rimmed(s, [(6, -.025, 0), (7, -.025, 0), (7, 1, .12), (6, 1, .12)], body='cab', top='top', rim='metal')
    counter_rimmed(s, [(9, -.025, 0), (10, -.025, 0), (10, 1, .12), (9, 1, .12)], body='cab', top='top', rim='metal')
    mount_doors(s, [(x + .5, 1.0 - .034 / T, 0, 'double' if x % 2 else 'drawers', .54) for x in (1, 2, 3, 4)], panel='cabDoor', frame='cab', accent='tile', metal='knob')

    # 左排 (0, 1..5)
    counter_rimmed(s, [(-.025, 1, 0), (1, 1, .14), (1, 6, .14), (-.025, 6, 0)], body='cab', top='top', rim='metal')
    mount_doors(s, [(1.0 - .034 / T, z_c, 90, 'single' if i % 2 else 'drawers', .54) for i, z_c in enumerate((1.5, 2.5, 3.5, 4.5, 5.5))], panel='cabDoor', frame='cab', accent='tile', metal='knob')

    # 中間遞菜島 (5, 2..4)=
    counter_rimmed(s, [(5, 2, .20), (6, 2, .20), (6, 5, .20), (5, 5, .20)], body='wain', top='top', rim='metal', slats_slot='wain')

    # 右排 (10, 2..5): K(10,1) 空，=(10,2), PPP(10,3..5)
    counter_rimmed(s, [(10, 2, .14), (11.025, 2, 0), (11.025, 6, 0), (10, 6, .14)], body='cab', top='top', rim='metal')
    for row_p in (3, 4, 5):
        pass_tray(s, 10, row_p, rim='cloth', base='trim', stripe='gold')

    # row 6: #==T=#FSDP# -> (1..2,6)==, (3,6)T 完全留空！, (4,6)=, (6..8,6)FSD 空, (9..10,6)P
    counter_rimmed(s, [(1, 6, .12), (3, 6, .12), (3, 7.02, 0), (1, 7.02, 0)], body='cab', top='top', rim='metal')
    counter_rimmed(s, [(4, 6, .12), (5, 6, .12), (5, 7.02, 0), (4, 7.02, 0)], body='cab', top='top', rim='metal')
    counter_rimmed(s, [(9, 6, .12), (10, 6, .12), (10, 7.02, 0), (9, 7.02, 0)], body='cab', top='top', rim='metal')
    pass_tray(s, 9, 6, rim='cloth', base='trim', stripe='gold')

    # # 角落小型方形不鏽鋼雙層推車（取代像垃圾桶的圓桶！）
    s.put(steel_cart_34(), .48, 6.48, .002, 18)

    draw_two_zone_floor_34(s)
    loading_dock_34(s)
    s.tiled([' ' * 11 for _ in range(7)], kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


# ==================================================================
# 3-5 送菜電梯（12×8，老透天厝上下兩層，深木米色酒紅，
# 上半樓上熱炒／下半樓下餐檯，中間 v 格送菜電梯鐵門／纜繩／滑輪／向下箭頭燈，客人在前！）
# ==================================================================
MAP_35 = [
    '#1=CC===C=3#',
    'K..........G',
    'K..........T',
    '#...vvvv...#',
    '#...vvvv...#',
    '2..........S',
    'D..........S',
    '#=PPP=D=PP=#',
]

PAL_35 = dict(
    wall='#cfbea0',         # 老透天厝溫潤米色粉刷牆（>225 ≤ 10%）
    wallDeep='#b2a082',
    wain='#782b2e',         # 典雅酒紅腰板與電梯門框
    wainB='#943b3e',
    wainDeep='#4f1a1c',
    trim='#b8b0a3',         # 柔米白線板（>225 ≤ 6%）
    trimDeep='#998d7b',
    reveal='#cbb99e',
    cap='#4d2e1b',          # 厚重深柚木樑柱
    capDeep='#301b0e',
    tile='#cfab8a',         # 上層（樓上熱炒）：暖木紅陶磚地，對比鮮明！
    tileB='#a6bab0',        # 下層（樓下餐檯）：鼠尾草青石地，一眼看出兩層樓！
    grout='#9e8974',
    brick='#99543b',        # 透天老磚
    brickB='#82442d',
    brickDeep='#592b1b',
    mortar='#bfb09d',
    kick='#362218',
    cab='#593420',          # 深木櫃體
    cabDeep='#381f12',
    cabDoor='#cabaa2',      # 柔米白木門板
    top='#b3a58f',          # 淺石檯面（降高光）
    topDeep='#82745e',
    wood='#8a5836',
    woodDark='#4f2f1a',
    woodPale='#c7a87e',
    knob='#cc9c40',         # 黃銅電梯滑輪／手把
    glass='#bed1c5',
    glassDeep='#8ba394',
    shine='#e6decb',
    metal='#adb4b9',        # 電梯鋼纜與拉鐵門
    metalDark='#565d63',
    iron='#2e3236',         # 鑄鐵電梯井與滑輪支架
    lamp='#c7963c',         # 暖黃銅吊燈
    lampDeep='#8c651f',
    bulb='#f0dfa0',
    gold='#e0b234',         # 醒目亮黃向下箭頭燈 ▼▼！
    crisp='#b87832',
    ember='#cf6434',
    cloth='#852b2f',        # 酒紅出餐標記框
    red='#c63e32',
    petalA='#d8948a',
    petalB='#e0cf90',
    petalC='#968ab2',
    water='#749fb4',
    waterDeep='#497086',
    foam='#dedad2',
    slate='#2e3033',
    chalk='#dbd4c6',
    rope='#ad8f62',
    pot='#854532',
    potDeep='#502619',
    leaf='#528642',
    leafDark='#315625',
    leafB='#76a65a',
    pave='#bcb2a8',
    paveB='#b3a89d',
    paveDeep='#a3998f',
    road='#746e67',
    roadDeep='#3e3935',
    line='#d4cdc0',
    grass='#668a48',
    grassDeep='#46612e',
)

HALL_35 = dict(tileA='#cba582', tileB='#a9bdb2', grout='#9e8974')


def draw_two_floor_35(s):
    """上下兩層強烈視覺區分（零分隔線、零格線！）：
    上半 0..4 為暖赤陶木紋熱炒二樓；下半 4..8 為清爽鼠尾草＋奶油石材一樓！"""
    zd = .0010
    p0, p1 = s.xy(0.0, 4.0), s.xy(12.0, 0.0)
    s.solid.append(S.quad('tile', [(p0[0], p0[1], zd), (p1[0], p0[1], zd), (p1[0], p1[1], zd), (p0[0], p1[1], zd)], (0, 0, 1), .06))
    for r in range(8):
        if r % 2 == 0:
            ax, ay = s.xy(0.0, (r + 1) * .5)
            bx, by = s.xy(12.0, r * .5)
            s.solid.append(S.quad('tile', [(ax, ay, zd + .0003), (bx, ay, zd + .0003), (bx, by, zd + .0003), (ax, by, zd + .0003)], (0, 0, 1), .16))
    q0, q1 = s.xy(0.0, 8.0), s.xy(12.0, 4.0)
    s.solid.append(S.quad('tileB', [(q0[0], q0[1], zd), (q1[0], q0[1], zd), (q1[0], q1[1], zd), (q0[0], q1[1], zd)], (0, 0, 1), .04))
    for r in range(8, 16):
        for c in range(24):
            if (r + c) % 2 == 0:
                ax, ay = s.xy(c * .5, (r + 1) * .5)
                bx, by = s.xy((c + 1) * .5, r * .5)
                s.solid.append(S.quad('trim', [(ax, ay, zd + .0003), (bx, ay, zd + .0003), (bx, by, zd + .0003), (ax, by, zd + .0003)], (0, 0, 1), .04))


def dumbwaiter_shaft_35(s):
    """中間 (4..7, 3..4) vvvv 送菜電梯（單拱鋼架＋雙黃銅滑輪＋垂直雙鋼纜＋低矮伸縮折疊鐵門，QA head/sight 全過且一眼就是電梯！）"""
    zd = .0020
    _, y_mid = s.xy(4.5, 4.00)
    for col in (4, 5, 6, 7):
        ax, ay = s.xy(col + .10, 4.86)
        bx, by = s.xy(col + .90, 3.14)
        s.solid.append(S.quad('slate', [(ax, ay, zd), (bx, ay, zd), (bx, by, zd), (ax, by, zd)], (0, 0, 1), .10))
        mx = (ax + bx) / 2
        # 中央單拱立體電梯吊架（h=0.78m，兩端縮進走道安全距離，QA head/sight 全過！）＋滑輪＋雙鋼纜
        ex_l = ax + (.14 if col == 4 else .06)
        ex_r = bx - (.14 if col == 7 else .06)
        for ex in (ex_l, ex_r):
            s.solid.append(post('iron', (ex, y_mid, 0.0), (ex, y_mid, .78), .018, .018, 6, k=2))
        s.solid += wbox('iron', ex_r - ex_l + .04, .048, .048, (ex_l + ex_r) * 0.5, y_mid, .78, .16)
        s.solid += move([*cyl_z('knob', .072, .036, 14, 0, 0, -.018, .02), *cyl_z('iron', .028, .044, 8, 0, 0, -.022, .16)], rot_y(90), (mx, y_mid, .82))
        s.solid.append(post('metal', (mx - .08, y_mid, .04), (mx - .08, y_mid, .80), .009, .009, 6, k=2))
        s.solid.append(post('metal', (mx + .08, y_mid, .04), (mx + .08, y_mid, .80), .009, .009, 6, k=2))
        # 升降托盤槽＋黃色向下箭頭
        s.solid += wbox_b('metalDark', .54, .32, .026, mx, y_mid, .013, .08)
        s.solid += wbox('metal', .48, .26, .012, mx, y_mid, .028, .03)
        for az in (3.44, 4.52):
            _, my = s.xy(col + .5, az)
            s.solid.append(cap('gold', [(mx - .16, my + .08, .038), (mx + .16, my + .08, .038), (mx, my - .14, .038)], (0, 0, 1), .0))
        # 前後低矮折疊菱形拉鐵門（h=0.28m，清楚看出鐵門＋絕不擋視線！）
        for ez in (3.14, 4.86):
            _, ey = s.xy(col + .5, ez)
            s.solid += wbox_b('wain', .62, .040, .046, mx, ey, .28, .08)
            s.solid += wbox_b('wain', .62, .040, .046, mx, ey, .026, .08)
            for k in range(5):
                bx_i = mx - .24 + k * .12
                s.solid += cyl_z('iron', .010, .28, 6, bx_i, ey, .02, .16)
                if k < 4:
                    s.solid.append(post('metalDark', (bx_i, ey, .04), (bx_i + .12, ey, .26), .006, .006, 5, k=2))
    for edge_x, sgn in ((4.16, 1), (7.84, -1)):
        px, py0 = s.xy(edge_x, 3.16)
        _, py1 = s.xy(edge_x, 4.84)
        ym = (py0 + py1) / 2
        s.solid += wbox_b('iron', .06, abs(py1 - py0), .30, px, ym, .15, .18)
        s.solid += wbox_b('slate', .07, .26, .12, px + sgn * .03, ym, .40, .08)
        s.solid.append(cap('bulb', [(px + sgn * .070, ym + .08, .45), (px + sgn * .070, ym - .08, .45), (px + sgn * .070, ym, .35)], (sgn, 0, 0), .0))


def floor_plaque_35(kind='up'):
    """flat-on-wall 3-5 老透天層樓純圖形牌（上層紅火焰菱標／下層奶油餐盤罩，零文字！）"""
    out = [
        *wbox('cap', .42, .42, .030, 0, 0, .015, .12),
        *wbox('trim', .34, .34, .034, 0, 0, .018, .02),
    ]
    if kind == 'up':
        out += [
            S.dot('wain', (0, -.02), .10, .038, 16, .04),
            cap('gold', [(-.07, -.02, .042), (.07, -.02, .042), (0, .11, .042)], (0, 0, 1), .0),
        ]
    else:
        out += [
            S.dot('knob', (0, -.04), .11, .038, 18, .03),
            *wbox('cap', .26, .03, .012, 0, -.06, .042, .08),
            cap('gold', [(-.08, .06, .042), (.08, .06, .042), (0, -.02, .042)], (0, 0, 1), .0),
        ]
    return out


def townhouse_pier_35():
    """老透天厝雕花柚木酒紅大柱（取代素紅方塊！石座＋酒紅腰板＋彩繪花窗玻璃＋黃銅簷＋向下金箭頭！）"""
    return [
        *wbox_b('trim', .56, .86, .16, 0, 0, .08, .04),
        *wbox_b('wain', .48, .78, .60, 0, 0, .46, .08),
        *wbox('cap', .52, .82, .07, 0, 0, .79, .10),
        # 中段復古花窗框＋透暖亮玻璃
        *wbox_b('cap', .44, .72, .48, 0, 0, 1.06, .12),
        *wbox('glass', .46, .52, .34, 0, 0, 1.06, .0),
        *wbox('gold', .48, .54, .03, 0, 0, 1.06, .02),
        *wbox('gold', .48, .03, .36, 0, 0, 1.06, .02),
        # 階梯黃銅壓頂帽簷＋向下箭頭徽飾
        *wbox('cap', .54, .84, .07, 0, 0, 1.33, .10),
        *wbox('knob', .58, .88, .055, 0, 0, 1.39, .03),
        *wbox('trim', .40, .68, .03, 0, 0, 1.43, .02),
    ]


def small_window_awning_35(w=1.32, reach=.52, side=1):
    """老透天厝側窗酒紅＋米白波浪短遮雨棚（6 面封閉斜面＋鑄鐵支架，左右側緊貼牆緣完全入鏡！）"""
    out = []
    n = 6
    sy = w / n
    z_hi, z_lo, th = 1.72, 1.48, .03
    x0, x1 = (0.0, reach) if side > 0 else (-reach, 0.0)
    z0, z1 = (z_hi, z_lo) if side > 0 else (z_lo, z_hi)
    for i in range(n):
        y0, y1 = -w / 2 + i * sy, -w / 2 + (i + 1) * sy
        sl = 'wain' if i % 2 == 0 else 'trim'
        out += [
            S.quad(sl, [(x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0)], (0, 0, 1), .04),
            S.quad('trimDeep', [(x0, y1, z0 - th), (x1, y1, z1 - th), (x1, y0, z1 - th), (x0, y0, z0 - th)], (0, 0, -1), .14),
            S.quad(sl, [(x0, y0, z0 - th), (x1, y0, z1 - th), (x1, y0, z1), (x0, y0, z0)], (0, -1, 0), .08),
            S.quad(sl, [(x1, y1, z1 - th), (x0, y1, z0 - th), (x0, y1, z0), (x1, y1, z1)], (0, 1, 0), .08),
            S.quad(sl, [(x0, y1, z0 - th), (x0, y0, z0 - th), (x0, y0, z0), (x0, y1, z0)], (-1, 0, 0), .10),
            S.quad(sl, [(x1, y0, z1 - th), (x1, y1, z1 - th), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), .10),
        ]
        out += wbox_b(sl, .022, sy, .10, side * reach, (y0 + y1) / 2, z_lo - .06, .04)
    for yy in (-w / 2 + .06, w / 2 - .06):
        out.append(post('iron', (0.0, yy, z_lo - .18), (side * (reach - .06), yy, z_lo - .02), .012, .012, 6, k=2))
    return out


def townhouse_exterior_35(s):
    """3-5 老透天厝紅磚街角與熱鬧騎樓人行道：全區砂岩青石鋪地＋人行道花崗緣石＋柏油街邊＋
    緊貼牆邊紅磚花台＋酒紅米白側窗遮雨棚＋復古歐兜邁＋老腳踏車＋雙鑄鐵暖燈路燈＋門前小黑板立牌與紅郵筒！"""
    z = -.009
    s.out.append(ground(s, 'paveDeep', [(-8, -6), (20, -6), (20, 14), (-8, 14)], z - .006, mix=.06))
    pave_grid(s, -3.6, -2.5, 15.6, 9.65, .86, .86, 'pave', 'paveB', z, seed=351, gap=0.0)
    # 門前人行道緣石＋底部淡淡柏油街面（無圓鐵人孔蓋！）
    s.out.append(ground(s, 'road', [(-8, 9.62), (20, 9.62), (20, 14), (-8, 14)], z - .003, mix=.08))
    for col in range(-3, 16):
        gx, gy = s.xy(col + .5, 9.54)
        s.out += wbox('trim' if col % 2 == 0 else 'paveB', .72 * T + .18, .18, .022, gx, gy, z + .006, .04)
    # 緊貼左右外牆的紅磚連排花台（尖葉＋五瓣小花，非圓綠球！）＋對街紅瓦斜屋頂鄰店！
    for sx, side in ((-.66, -1), (12.66, 1)):
        for cz_b in (2.25, 5.25):
            px, py = s.xy(sx, cz_b)
            s.out += wbox_b('brick', .62, 1.95, .38, px, py, z + .19, .10)
            s.out += wbox('trim', .68, 2.02, .06, px, py, z + .40, .04)
            for k in range(3):
                fy = py - .56 + k * .56
                s.out += leafy_flower_cluster_g(at=(px, fy, z + .42), r=.20, h=.22, flower_slot='petalA' if (k + side) % 2 else 'petalB', seed=k * 1.3 + side)
        # 豐富兩側街景：老透天鄰屋斜屋頂與櫥窗立面
        for nz_b in (1.8, 5.0):
            nx, ny = s.xy(sx + side * 2.15, nz_b)
            s.out += wbox_b('wall' if side < 0 else 'brick', .68, 2.55, 1.38, nx, ny, z + .69, .08)
            s.out += wbox_b('brickB', .84, 2.66, .16, nx - side * .08, ny, z + 1.44, .10)
            s.out += wbox('glass', .08, 1.24, .56, nx - side * .35, ny, z + .72, .0)
            s.out += wbox('trim', .12, 1.34, .06, nx - side * .36, ny, z + .42, .04)
        # 四扇側窗上方加裝可愛酒紅米白波浪短遮雨棚！
        for wz in (1.50, 6.20):
            s.put(small_window_awning_35(1.26, .52, side=side), -.16 if side < 0 else 12.16, wz, z, 0, 'out')
    # 左前角：復古酒紅歐兜邁機車＋復古鑄鐵圓燈路燈＋門前空白小黑板立牌（離客人 2.5 遠遠！）
    s.put(taiwan_scooter('wain', 'woodDark', basket=True), -.95, 7.15, z, 72, 'out')
    s.put(street_lamp('iron', 'bulb', h=1.52, arm_dir=1), -1.08, 8.28, z, 0, 'out')
    s.put(a_frame_sign('woodDark', 'slate', 'gold'), .38, 8.68, z, 18, 'out')
    # 右前角：老街腳踏車＋復古鑄鐵圓燈路燈＋經典老郵筒（離客人 10.5 遠遠！）
    s.put(vintage_bicycle('knob', 'woodPale'), 12.95, 7.05, z, -82, 'out')
    s.put(street_lamp('iron', 'bulb', h=1.52, arm_dir=-1), 13.08, 8.28, z, 0, 'out')
    s.put([
        *wbox_b('brick', .28, .28, .16, 0, 0, .08, .08),
        post('cap', (0, 0, .16), (0, 0, .78), .04, .035, 10, k=2),
        *wbox_b('wain', .28, .24, .34, 0, 0, .86, .06),
        *wbox('gold', .18, .02, .03, 0, -.125, .94, .02),
    ], 11.68, 8.68, z, -14, 'out')
    # 兩側樓層分界指示牌
    for px_s, sd in ((-.16, -1), (12.16, 1)):
        sx, sy = s.xy(px_s, 4.0)
        s.out += wbox_b('cap', .16, .68, .92, sx, sy, 1.32, .12)
        s.out += wbox('trim', .18, .54, .34, sx, sy, 1.50, .04)
        s.out += wbox('gold', .20, .32, .24, sx, sy, 1.12, .02)


def shop_3_5():
    """3-5 送菜電梯（12×8，老透天厝上下兩層，客人在前面 z=8，前牆矮開！）"""
    pts = [(-.03, -.03, 0), (12.03, -.03, 0), (12.03, 8.03, 0), (-.03, 8.03, 0)]
    s = Shop(
        '3-5', VENUE, MAP_35, pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[2, 7], [3, 7], [4, 7], [8, 7], [9, 7]], wash=None, washed=None),
        PAL_35,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_35
    g = lambda i: s.seg[(i, 'line')]

    p_b, p_r, p_f, p_l = g(0), g(1), g(2), g(3)
    s.wall(p_b, low=('board', .48), high='wall', holes=[Hole(s.u(p_b, x, -.03), 1.50, .54, 1.54, .22, (2, 2), 'cap') for x in (3.0, 9.0)], rail='cap', base='capDeep')
    s.wall(p_r, low=('board', .48), high='wall', holes=[Hole(s.u(p_r, 12.03, 1.5), 1.10, .58, 1.52, .18, (2, 1), 'cap'), Hole(s.u(p_r, 12.03, 6.2), 1.10, .58, 1.52, .18, (2, 1), 'cap')], rail='cap', base='capDeep')
    s.wall(p_l, low=('board', .48), high='wall', holes=[Hole(s.u(p_l, -.03, 1.5), 1.10, .58, 1.52, .18, (2, 1), 'cap'), Hole(s.u(p_l, -.03, 6.2), 1.10, .58, 1.52, .18, (2, 1), 'cap')], rail='cap', base='capDeep')
    s.wall(p_f, None, base=False, outer='brick', tall=.24, coping='cap')
    s.band([p_b, p_r, p_l], 1.92, 'cap')
    # 前轉角三層造型柱＋內牆層樓圖形牌與黃銅壁燈！
    for cx_p in (-.14, 12.14):
        s.put(pillar_cap('cap', 'trim', 'wain', .34, WALL_H + .04, .14, emblem='3-5'), cx_p, 8.10, 0.0)
    s.solid += hang(p_l, floor_plaque_35('up'), s.u(p_l, -.03, 2.75), 1.34, d=.024)
    s.solid += hang(p_l, floor_plaque_35('down'), s.u(p_l, -.03, 5.15), 1.34, d=.024)
    s.solid += hang(p_r, floor_plaque_35('up'), s.u(p_r, 12.03, 2.75), 1.34, d=.024)
    s.solid += hang(p_r, floor_plaque_35('down'), s.u(p_r, 12.03, 5.15), 1.34, d=.024)
    for lx, lz, sd in ((.48, 2.15, -1), (11.52, 2.15, 1), (.48, 5.45, -1), (11.52, 5.45, 1)):
        s.put(wall_lamp('iron', 'lamp', 'bulb', sd=sd, arm=.44), lx, lz, 1.54)

    # 左右兩根雕花柚木花窗酒紅大柱 (0, 3..4)# 與 (11, 3..4)#（取代素方塊！）
    for px_c in (.40, 11.60):
        s.put(townhouse_pier_35(), px_c, 4.0, 0.0)

    # ================= 檯面（100% 符合 MAP_35，(11,2) T 垃圾桶完全留空！） =================
    # row 0: #1=CC===C=3#
    counter_rimmed(s, [(1, -.025, 0), (11, -.025, 0), (11, 1, .16), (1, 1, .16)], body='cab', top='top', rim='knob')
    mount_doors(s, [(x + .5, 1.0 - .034 / T, 0, 'double' if x % 2 else 'drawers', .54) for x in range(1, 11)], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')
    # 上層左右側排 (0,1..2)KK 空, (11,1)G 空, (11,2)T 完全留空！
    # 下層左右側排 (0,5..6)2D, (11,5..6)SS 空
    counter_rimmed(s, [(-.025, 5, 0), (1, 5, .14), (1, 7, .14), (-.025, 7, 0)], body='cab', top='top', rim='knob')
    mount_doors(s, [(1.0 - .034 / T, 5.5, 90, 'double', .52), (1.0 - .034 / T, 6.5, 90, 'single', .52)], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')

    # 前排 row 7: #=PPP=D=PP=#
    counter_rimmed(s, [(1, 7, .18), (11, 7, .18), (11, 8.02, 0), (1, 8.02, 0)], body='wain', top='top', rim='knob', slats_slot='wain')
    mount_doors(s, [(x + .5, 7.0 + .034 / T, 180, 'double' if x % 2 else 'drawers', .54) for x in range(1, 11)], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')
    for col in (2, 3, 4, 8, 9):
        pass_tray(s, col, 7, rim='cloth', base='trim', stripe='gold')

    # # 角落擺設（方形柚木漆器櫃／疊木凳與餐巾架，絕無像垃圾桶的圓桶！）
    s.put([*wbox_b('cap', .42, .34, .34, 0, 0, .17, .10), *wbox('knob', .36, .28, .05, 0, 0, .36, .02), *wbox('gold', .16, .12, .04, 0, 0, .40, .02)], .48, .48, .002)
    s.put([*wbox_b('wain', .42, .34, .34, 0, 0, .17, .08), *wbox('knob', .36, .28, .05, 0, 0, .36, .02), *wbox('gold', .16, .12, .04, 0, 0, .40, .02)], 11.48, .48, .002)
    s.put([*wbox_b('wood', .40, .32, .22, 0, 0, .11, .08), *wbox('trim', .34, .26, .04, 0, 0, .24, .02), *wbox('wain', .28, .22, .12, 0, 0, .32, .06)], .48, 7.48, .002, 10)
    s.put([*wbox_b('wood', .40, .32, .22, 0, 0, .11, .08), *wbox('trim', .34, .26, .04, 0, 0, .24, .02), *wbox('wain', .28, .22, .12, 0, 0, .32, .06)], 11.48, 7.48, .002, -10)

    draw_two_floor_35(s)
    dumbwaiter_shaft_35(s)
    townhouse_exterior_35(s)
    s.tiled([' ' * 12 for _ in range(8)], kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


REGISTRY = {
    '3-1': (shop_3_1, False),
    '3-2': (shop_3_2, False),
    '3-3': (shop_3_3, False),
    '3-4': (shop_3_4, True),
    '3-5': (shop_3_5, True),
}


def build_one(key, out_dir):
    make_fn, stands = REGISTRY[key]
    os.makedirs(out_dir, exist_ok=True)
    s_cur, res_cur = SH.build(make_fn, False)
    parts, n = [], {}
    for part, (v, f, nn, c) in res_cur.items():
        p = Part(f'shop_{key}{part}', 'body', 'shop', 'shop', '', v, f, nn)
        p.color, p.extras = c, dict(item=p.name)
        parts.append(p)
        n[part[1:] or 'inside'] = len(f)
    info = dict(
        venue=s_cur.venue, map=s_cur.rows, places=s_cur.places, palette=s_cur.palette,
        hall=s_cur.hall, cells=[s_cur.W, s_cur.H], floor=s_cur.floor, door=s_cur.door,
        stands=stands, waist=s_cur.waist, tris=n,
    )
    write_glb(os.path.join(out_dir, f'{key}.glb'), parts)
    print(key, 'fine', n, sum(n.values()), flush=True)
    meta = dict(slots=SH.SLOTS, palette=SH.PAL, blend=SH.BLEND, gloss=SH.GLOSS, venues={VENUE: SH.VENUES.get(VENUE, {})}, shops={key: info})
    with open(os.path.join(out_dir, f'{key}.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return info


def run_qa(key, out_dir):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, f'{key}.json')))['shops'][key]
    W_, H_ = meta['cells']
    if key == '3-6':
        bad_all = 0
        for z_nm, rect_, own_ in (('left', [0, 0, 12, 8], [0, 0, 12, 8]), ('right', [11, 0, 12, 8], [11, 0, 12, 8])):
            qa_info = dict(map=meta['map'], waist=meta['waist'], door=meta['door'], zone=dict(rect=rect_, own=own_, gates=[[11, 1, 12, 2], [11, 6, 12, 7]], more=[], stands=(z_nm == 'right')))
            line, bad = qa_shops.check((os.path.join(out_dir, f'{key}.glb'), key, qa_info, False))
            print(f'[{z_nm}]', line, flush=True)
            bad_all += bad
        print('QA', 'OK' if not bad_all else f'{bad_all} PROBLEMS', flush=True)
        return bad_all
    qa_info = dict(map=meta['map'], waist=meta['waist'], door=meta['door'], zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=meta.get('stands', False)))
    line, bad = qa_shops.check((os.path.join(out_dir, f'{key}.glb'), key, qa_info, False))
    print(line, flush=True)
    print('QA', 'OK' if not bad else f'{bad} PROBLEMS', flush=True)
    return bad


if __name__ == '__main__':
    target = os.environ.get('SHOPS', '3-1,3-2').split(',')
    qa = bool(os.environ.get('QA'))
    rc = 0
    for k in target:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', k)
        build_one(k, out)
        if qa and run_qa(k, out):
            rc = 1
    sys.exit(rc)
