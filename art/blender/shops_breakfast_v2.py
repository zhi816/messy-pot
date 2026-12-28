"""早安早餐店（Breakfast Shop v2）獨立重建腳本：2-6, 2-2, 2-3, 2-4, 2-5。

2-1（085c25c）已通過審查保留在 shops_breakfast.py，不動它。
這五間完全各自設計外形、牆、窗、弧形檯面、地板拼花、# 格擺設與成組的店外場景：
- 不共用 2-1 的後牆／黑板／地板格子／前檯木板／角落紙箱／路燈盆栽／條紋棚鄰居模板。
- 同一小道具在 2-2～2-6 之間最多出現兩次。
- 地圖格子、檯面、煎台、飲料機、出餐口位置與 docs/levels/data/2-*.json 100% 一致。
- 地板無分隔線、無區框、無長水溝蓋；招牌全純圖形（無文字、無品牌）。
- 招牌物件皆放在 667×325 看得完整的位置（側牆內面、角落、前檯前緣、店外兩側）。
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

VENUE = 'breakfast-shop'
WALL_H = 2.08


# ------------------------------------------------------------------ generic clean primitives (NO themed templates!)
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
    n = Q(n, max(8, int(round(n * .60))))
    out = [S.lathe(slot, [(r, cz + h), (r, cz)], n, (cx, cy, 0), mix=mix)]
    out.append(S.dot(slot, (cx, cy), r, cz + h, n, mix * .5))
    if cap_bot:
        out.append(move([S.dot(slot, (0, 0), r, 0, n, mix * 1.5)], np.diag([1., -1., -1.]), (cx, cy, cz)))
    return out


def poly_ccw(s, slot, pts_cell, z_h, mix=.04):
    pts = [s.xy(x, z) for x, z in pts_cell]
    a2 = sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))
    if a2 < 0:
        pts = pts[::-1]
    return cap(slot, [(x, y, z_h) for x, y in pts], (0, 0, 1), mix)


def rot_x(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array([[1., 0., 0.], [0., c, -s], [0., s, c]])


def rot_y(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0., s], [0., 1., 0.], [-s, 0., c]])


def curved_leaf(angle, r_base, z_base, L_len, w_max, rise, droop, sc, slot, segs=8):
    segs = Q(segs, 4)
    ca, sa = math.cos(angle), math.sin(angle)
    pa, pb = -sa, ca
    rs, zs = r_base + .020 * sc, z_base + rise * .28 * sc
    out = [post('leafDark', (ca * r_base, sa * r_base, z_base - .015), (ca * rs, sa * rs, zs), .007 * sc, .005 * sc, 6, k=2, mix=.12)]
    rings = []
    for k in range(segs + 1):
        u = k / segs
        r = rs + u * L_len * sc
        zc = zs + (rise * math.sin(math.pi * u * .78) - droop * (u ** 1.85)) * sc
        t = 2.0 * u - 1.0
        ell = math.sqrt(max(0.0, 1.0 - t * t))
        w = .012 * sc if k == 0 else (.022 * sc if k == segs else w_max * sc * (ell ** .82))
        cup = .010 * sc * math.sin(math.pi * u)
        rings.append(((ca * r - pa * w, sa * r - pb * w, zc + cup), (ca * r, sa * r, zc), (ca * r + pa * w, sa * r + pb * w, zc + cup)))
    for k in range(segs):
        l0, m0, r0 = rings[k]
        l1, m1, r1 = rings[k + 1]
        mx = .03 + .06 * (k / segs)
        out += [
            S.quad(slot, [l0, m0, m1, l1], (0, 0, 1), mx),
            S.quad(slot, [m0, r0, r1, m1], (0, 0, 1), mx + .05),
            S.quad('leafDark', [l0, l1, m1, m0], (0, 0, -1), .20),
            S.quad('leafDark', [m0, m1, r1, r0], (0, 0, -1), .24),
        ]
    l_e, m_e, r_e = rings[-1]
    tip = (ca * (rs + (L_len + .022) * sc), sa * (rs + (L_len + .022) * sc), m_e[2] - .006 * sc)
    out += [
        cap(slot, [l_e, m_e, tip], (0, 0, 1), .08),
        cap(slot, [m_e, r_e, tip], (0, 0, 1), .10),
        cap('leafDark', [l_e, tip, m_e], (0, 0, -1), .22),
        cap('leafDark', [m_e, tip, r_e], (0, 0, -1), .24),
    ]
    return out


def lush_single_plant(sc=.90, pot_slot='pot', pot_deep='potDeep', seed=5):
    """三層 17 片弧形圓潤植物（每間最多 1 盆！）"""
    out = [
        *cyl_z(pot_deep, .17 * sc, .028, 24, 0, 0, 0, .14),
        S.lathe(pot_slot, [(0, .24 * sc), (.15 * sc, .24 * sc), (.162 * sc, .20 * sc), (.128 * sc, .026), (0, .026)], 24, mix=.10),
        S.lathe(pot_deep, [(0, .245 * sc), (.165 * sc, .245 * sc), (.165 * sc, .210 * sc), (0, .210 * sc)], 24, mix=.12),
        S.dot('woodDark', (0, 0), .136 * sc, .246 * sc, 24, .18),
    ]
    tiers = ((7, .042, .24, .27, .090, .10, .14, 0.0), (6, .026, .25, .21, .078, .17, .09, .48), (4, .012, .265, .15, .060, .22, .03, .92))
    for ti, (nl, rb, hb, ll, wm, rs, dr, ph) in enumerate(tiers):
        for i in range(nl):
            sl = ('leafDark', 'leaf')[i % 2] if ti == 0 else (('leaf', 'leafB')[i % 2] if ti == 1 else 'leafB')
            out += curved_leaf(i * math.tau / nl + ph + seed * .13, rb * sc, hb * sc, ll, wm, rs, dr, sc, sl, 8)
    return out


def curved_counter_with_rim(s, pts_cell_r, body='cab', top='top', rim='knob', front='cabDoor', doors=(), slats_slot=None):
    """4-2 等級弧形檯面：支援大圓角 bullnose 收邊＋厚實金屬／木質外緣飾條＋垂直飾條或自訂門板！"""
    pts = [(*s.xy(x, z), r * T) for x, z, r in pts_cell_r]
    a2 = sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))
    if a2 < 0:
        pts = pts[::-1]
    O = K.plan(pts)
    s.counter(None, O=O, body=body, top=top, front=front, doors=())
    # 外緣實心封閉倒角金屬／石材收邊環（上下端收進檯面 bevel 內 +0.028，外緣凸出 -0.008，零空隙零背面洞！）
    s.solid.append(solid(rim, O, [(.028, TOP - .060, 0, -1), (-.008, TOP - .054, 1, -.15), (-.008, TOP - .028, 1, .15), (.024, TOP - .022, .2, 1)], .06))
    if slats_slot:
        s.solid += K.slats(O, .064, TOP - .062, .034, pitch=.145, slot=slats_slot, gap=.010)
    return O


def cabinet_front(kind, w=.60, h=.29, panel='cabDoor', frame='cab', accent='woodPale', metal='knob'):
    """多變化櫃門模組：單門／三層抽屜／對開雙門／內凹開放層架（非食材！），嚴格收進檯面 3.4cm 內縮裡！"""
    out = []
    if kind == 'single':
        t = .048
        out += [
            *box3(panel, w - t * 1.4, .012, h - t * 1.4, 0, -.004, .262, .04),
            *box3(frame, w, .018, t, 0, -.008, .262 + h / 2 - t / 2, .06),
            *box3(frame, w, .018, t, 0, -.008, .262 - h / 2 + t / 2, .10),
            *box3(frame, t, .018, h - 2 * t, -w / 2 + t / 2, -.008, .262, .07),
            *box3(frame, t, .018, h - 2 * t, w / 2 - t / 2, -.008, .262, .07),
            *box3(metal, .118, .014, .014, 0, -.024, .348, .04),
            *box3(metal, .014, .012, .030, -w / 2 + .008, -.014, .322, .06),
            *box3(metal, .014, .012, .030, -w / 2 + .008, -.014, .202, .06),
        ]
    elif kind == 'drawers':
        out += box3('woodDark', w - .012, .008, h - .006, 0, -.002, .262, .24)
        dh = (h - .022) / 3
        for i in range(3):
            zc = .262 - h / 2 + dh / 2 + i * (dh + .011)
            out += box3(frame, w, .016, dh, 0, -.007, zc, .06)
            out += box3(accent if i % 2 == 0 else panel, w - .038, .018, dh - .022, 0, -.010, zc, .04)
            out += box3(metal, .105, .014, .016, 0, -.023, zc + .004, .04)
    elif kind == 'double':
        out += box3('woodDark', .014, .010, h - .010, 0, -.003, .262, .26)
        sw, t = (w - .016) / 2, .038
        for sx in (-1, 1):
            cx = sx * (sw / 2 + .008)
            out += [
                *box3(panel, sw - t * 1.4, .012, h - t * 1.4, cx, -.004, .262, .04),
                *box3(frame, sw, .018, t, cx, -.008, .262 + h / 2 - t / 2, .06),
                *box3(frame, sw, .018, t, cx, -.008, .262 - h / 2 + t / 2, .10),
                *box3(frame, t, .018, h - 2 * t, cx - sw / 2 + t / 2, -.008, .262, .07),
                *box3(frame, t, .018, h - 2 * t, cx + sw / 2 - t / 2, -.008, .262, .07),
                *box3(metal, .016, .018, .050, sx * .032, -.022, .308, .04),
            ]
    else:  # open shelf (non-ingredient porcelain bowls / folded linens!)
        t = .026
        out += [
            *box3('woodDark', w, .008, h, 0, -.002, .262, .28),
            *box3(frame, w, .024, t, 0, -.012, .262 + h / 2 - t / 2, .06),
            *box3(frame, w, .024, t, 0, -.012, .262 - h / 2 + t / 2, .10),
            *box3(accent, t, .024, h - 2 * t, -w / 2 + t / 2, -.012, .262, .08),
            *box3(accent, t, .024, h - 2 * t, w / 2 - t / 2, -.012, .262, .08),
            *box3(accent, w - 2 * t, .026, .020, 0, -.013, .262, .05),
        ]
        S_y = np.diag([.058, .013, 1.0])
        for dx, hh in ((-.14, .066), (.02, .052)):
            out += move(cyl_z('trim', 1.0, hh, 16, 0, 0, .148, .03), S_y, (dx, -.016, 0))
            out += move(cyl_z('trim', .75, .042, 14, 0, 0, .274, .04), S_y, (dx, -.016, 0))
        out += box3(accent, .14, .020, .054, .18, -.016, .175, .05)
        out += box3('trim', .14, .020, .048, .17, -.016, .298, .03)
    return out


def mount_doors(s, spec, panel='cabDoor', frame='cab', accent='woodPale', metal='knob'):
    for x, z, yaw, kind, w in spec:
        cx, cy = s.xy(x, z)
        s.solid += move(cabinet_front(kind, w, .29, panel, frame, accent, metal), turn(math.radians(yaw)), (cx, cy, 0))


# ==================================================================
# 2-6 週末早午餐（13×8，左右對稱玻璃溫室＋六角前凸窗檯＋大片透光半圓拱窗＋大理石黃銅弧形島＋灰藍白魚骨拼花＋歐風花園！）
# ==================================================================
MAP_26 = [
    '#6=1GGG2=4=5#',
    'C...........3',
    'C...........T',
    '#.==G#.#G==.#',
    '7...........M',
    'D...........M',
    '=.....=.....=',
    '#=PP=D#D=PP=#',
]

PAL_26 = dict(
    wall='#d5e0e7',         # 柔和透亮霧灰藍粉刷牆
    wallDeep='#a4b8c7',
    wain='#607a8e',         # 霧藍木作護牆與櫃體
    wainB='#7e98ac',
    wainDeep='#415666',
    trim='#fbfaf6',         # 潔白玻璃溫室木框
    trimDeep='#d2d6d4',
    reveal='#edf1f4',
    cap='#4f6778',          # 深霧藍收邊鋼壓頂
    capDeep='#354754',
    tile='#f7f8f5',         # 潔白魚骨瓷磚
    tileB='#aec7dc',        # 清晰霧灰藍魚骨瓷磚（彩／黑白皆鮮明！）
    grout='#dce4ea',        # 淺淡瓷磚縫，不再顯深灰！
    brick='#8ea1ad',        # 淺灰藍花崗石基座（歐風溫室）
    brickB='#7d909d',
    brickDeep='#586974',
    mortar='#dce2e6',
    kick='#36424a',
    cab='#6d879b',          # 霧藍烤漆廚櫃框
    cabDeep='#4a6173',
    cabDoor='#f6f5f0',      # 象牙白門板
    top='#eeebe4',          # 淺卡拉拉白大理石檯面
    topDeep='#bbb7ae',
    wood='#b0895e',         # 蜂蜜胡桃橡木
    woodDark='#725537',
    woodPale='#e5cfad',
    knob='#d8ac48',         # 拉絲黃銅主角金屬（吊燈、檯面收邊、五金）
    glass='#d2edf5',
    glassDeep='#9dc8d6',
    shine='#f7fcff',
    metal='#d8dfe2',
    metalDark='#6c7d86',
    iron='#3a444a',         # 鍛鐵花園桌椅
    lamp='#ddb04e',         # 暖亮黃銅吊燈罩
    lampDeep='#9e731e',
    bulb='#ffefa8',
    gold='#e8ba54',
    crisp='#bc8540',
    ember='#d66e46',
    cloth='#5a7c94',        # 霧灰藍遮陽傘布與墊色
    red='#c45b4e',
    petalA='#eab88e',       # 柔桃玫瑰
    petalB='#f9ebb5',       # 奶油黃花
    petalC='#a8b5dc',       # 淡薰衣草藍花！
    water='#9cb9c9',
    waterDeep='#68899c',
    foam='#f7f8f6',
    slate='#313f49',        # 深石板藍早午餐大黑板
    chalk='#f9f7f0',
    rope='#cfb790',
    pot='#c9bcaa',          # 溫室素白陶花盆（區隔紅陶）
    potDeep='#948876',
    leaf='#639452',
    leafDark='#3c6131',
    leafB='#8db56f',
    pave='#d6cfc2',         # 碎石步道暖淺灰米
    paveB='#c8c0b2',
    paveDeep='#9b9385',
    road='#c3ccae',         # 不放柏油馬路，改溫柔遠景花園草坡！
    roadDeep='#a5b38c',
    line='#f4f2ec',
    grass='#82aa60',        # 明亮歐風陽光草地
    grassDeep='#5c803e',
)

HALL_26 = dict(tileA='#f0eee8', tileB='#d6e0e7', grout='#bec9d1')


def draw_herringbone_floor_26(s, x0, z0, x1, z1):
    """灰藍和白的緊密互鎖真實魚骨拼花地板（L = 2×W 精確咬合，無縫隙黑洞、無分隔線、無區框！）"""
    zd = .0010
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    s.solid.append(S.quad('grout', [(p0[0], p0[1], zd - .0004), (p1[0], p0[1], zd - .0004), (p1[0], p1[1], zd - .0004), (p0[0], p1[1], zd - .0004)], (0, 0, 1), .02))
    # 經典 L=2W 緊密互鎖魚骨（step u,v 沿 45° 格網精準拼接，零灰菱形空洞！）
    w = .26 * T
    L = 2.0 * w
    gap = .007
    wx0, wy0 = s.xy(x0, z1)
    wx1, wy1 = s.xy(x1, z0)
    cx0, cy0 = (wx0 + wx1) / 2, (wy0 + wy1) / 2
    c45 = math.sqrt(0.5)
    # 沿 45° 旋轉座標鋪滿整個矩形再裁切
    span = int((abs(wx1 - wx0) + abs(wy1 - wy0)) / w) + 4
    rng = np.random.default_rng(262)

    def clip_poly_rect(pts):
        def clip_edge(poly, inside, hit):
            if not poly:
                return []
            out = []
            prev = poly[-1]
            pin = inside(prev)
            for cur in poly:
                cin = inside(cur)
                if cin:
                    if not pin:
                        out.append(hit(prev, cur))
                    out.append(cur)
                elif pin:
                    out.append(hit(prev, cur))
                prev, pin = cur, cin
            return out

        pts = clip_edge(pts, lambda p: p[0] >= wx0, lambda a, b: (wx0, a[1] + (b[1] - a[1]) * (wx0 - a[0]) / (b[0] - a[0])))
        pts = clip_edge(pts, lambda p: p[0] <= wx1, lambda a, b: (wx1, a[1] + (b[1] - a[1]) * (wx1 - a[0]) / (b[0] - a[0])))
        pts = clip_edge(pts, lambda p: p[1] >= wy0, lambda a, b: (a[0] + (b[0] - a[0]) * (wy0 - a[1]) / (b[1] - a[1]), wy0))
        pts = clip_edge(pts, lambda p: p[1] <= wy1, lambda a, b: (a[0] + (b[0] - a[0]) * (wy1 - a[1]) / (b[1] - a[1]), wy1))
        return pts

    def to_world(u, v):
        return (cx0 + (u - v) * c45, cy0 + (u + v) * c45)

    for j in range(-span, span):
        for i in range(-span, span):
            m = (i + j) % 4
            if m == 0:
                u0, u1 = i * w + gap, (i + 2) * w - gap
                v0, v1 = j * w + gap, (j + 1) * w - gap
                sl = 'tileB'
            elif m == 2:
                u0, u1 = i * w + gap, (i + 1) * w - gap
                v0, v1 = j * w + gap, (j + 2) * w - gap
                sl = 'tile'
            else:
                continue
            raw = [to_world(u0, v0), to_world(u1, v0), to_world(u1, v1), to_world(u0, v1)]
            xs = [q[0] for q in raw]; ys = [q[1] for q in raw]
            if max(xs) < wx0 or min(xs) > wx1 or max(ys) < wy0 or min(ys) > wy1:
                continue
            clipped = clip_poly_rect(raw)
            if len(clipped) >= 3:
                s.solid.append(cap(sl, [(x, y, zd) for x, y in clipped], (0, 0, 1), float(rng.uniform(0, .05))))


def brass_dome_pendant(drop=.52, r=.185):
    """standing（origin 在頂部吊桿）：28 邊正圓黃銅溫室吊燈（仿 4-2 吊燈懸垂感，掛在兩側牆內緣，667×325 完整清晰！）"""
    return [
        post('knob', (0, 0, drop), (0, 0, .14), .010, .010, 10, k=2, mix=.04),
        S.lathe('knob', [(0, .16), (.038, .14), (.038, .09), (0, .09)], 18, mix=.04),
        S.lathe('lamp', [(0, .11), (.06, .09), (.135, .04), (r, -.02), (r * .92, -.028), (0, .04)], 28, mix=.06),
        S.blob('bulb', (0, 0, -.03), (.058, .058, .046), 14, 8, low=-.2, mix=.0),
    ]


def conservatory_brunch_board(w=1.18, h=.62):
    """flat-on-wall 2-6 巨幅招牌（放側牆內面 667×325 一眼看清！）：深石板藍早午餐大黑板＋立體漢堡／蛋餅／奶茶／咖啡杯盤浮雕＋黃銅護角，零文字！"""
    out = S.framed(w, h, .030, .036, slot='knob', face='slate', mix=.06)
    z = .024
    # 內雙框飾線
    out += wbox('trim', w - .10, .010, .006, 0, h / 2 - .052, z + .003, .02)
    out += wbox('trim', w - .10, .010, .006, 0, -h / 2 + .052, z + .003, .02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append(S.dot('knob', (sx * (w / 2 - .028), sy * (h / 2 - .028)), .018, z + .014, 12, .02))
    # 中央巨型白瓷早午餐盤（28 邊正圓）
    out.append(S.dot('trim', (-.14, -.01), .205, z + .009, 28, .0))
    out.append(S.dot('cap', (-.14, -.01), .172, z + .011, 28, .06))
    out.append(S.dot('trim', (-.14, -.01), .158, z + .013, 28, .0))
    # 盤左：厚實豬排漢堡
    out += wbox('gold', .14, .030, .016, -.20, -.072, z + .018, .04)
    out += wbox('woodDark', .146, .032, .018, -.20, -.042, z + .020, .10)
    out += wbox('leaf', .156, .022, .018, -.20, -.018, z + .020, .04)
    ang = np.linspace(0, math.pi, 18)
    bun = [(-.27, -.004, z + .020)] + [(-.20 + float(math.cos(a) * .070), -.004 + float(math.sin(a) * .060), z + .020) for a in ang]
    out.append(cap('gold', bun, (0, 0, 1), .03))
    # 盤右：雙層蛋餅捲＋生菜葉點
    out += wbox('petalB', .096, .052, .016, -.04, -.025, z + .018, .04)
    out += wbox('crisp', .020, .052, .018, -.002, -.025, z + .020, .08)
    out += wbox('gold', .092, .048, .016, -.04, .036, z + .018, .04)
    # 右側：立體大杯奶茶＋黃銅細線裝飾
    out += wbox('petalA', .11, .18, .016, .28, -.025, z + .014, .04)
    out += wbox('trim', .126, .028, .018, .28, .072, z + .016, .0)
    out += wbox('cloth', .114, .046, .018, .28, -.032, z + .016, .04)
    out.append(S.line('knob', [(.28, .085), (.32, .165)], .016, z + .018, .0))
    out.append(S.line('chalk', [(.16, .175), (.44, .175)], .016, z + .005, .02))
    out.append(S.line('chalk', [(.16, -.165), (.44, -.165)], .016, z + .005, .02))
    return out


def herb_mirror_triptych(w=1.18, h=.58):
    """flat-on-wall 2-6 左側牆招牌：白木拱框植物標本與可頌早午餐鏡架（3 面拱形鑲框，零文字！）"""
    out = []
    pw = (w - .08) / 3
    for i in range(3):
        cx = -w / 2 + pw / 2 + i * (pw + .04)
        fr = S.framed(pw, h, .026, .030, slot='trim', face='reveal', mix=.04)
        z = .020
        fr += wbox('knob', pw - .04, .010, .008, 0, h / 2 - .030, z + .006, .03)
        if i == 0:
            # 綠色迷迭香植物葉壓花
            fr.append(S.line('leafDark', [(0, -.18), (0, .14)], .012, z + .008, .08))
            for k in range(5):
                yy = -.11 + k * .055
                fr.append(S.line('leaf', [(0, yy), (-.085, yy + .042)], .018, z + .010, .04))
                fr.append(S.line('leafB', [(0, yy), (.085, yy + .042)], .018, z + .010, .04))
        elif i == 1:
            # 溫室金黃可頌＋咖啡瓷杯
            fr.append(S.blob('gold', (0, .04, z + .012), (.115, .062, .018), 16, 6, low=0, mix=.04))
            fr.append(S.blob('crisp', (0, .04, z + .014), (.065, .066, .020), 12, 6, low=0, mix=.08))
            fr += wbox('cloth', .082, .078, .014, 0, -.11, z + .012, .04)
            fr += wbox('trim', .112, .018, .016, 0, -.152, z + .013, .0)
        else:
            # 淡藍圓拱鏡面（高反光裝飾）
            fr.append(S.dot('water', (0, -.01), .118, z + .008, 24, .06))
            fr.append(S.dot('shine', (-.025, .02), .058, z + .010, 18, .0))
            fr.append(S.line('shine', [(-.075, -.055), (.065, .085)], .020, z + .012, .0))
        out += move(fr, np.eye(3), (cx, 0, 0))
    return out


def tiered_cake_stand_corner():
    """standing 2-6 # 角落擺設（非食材！）：黃銅三層瓷盤點心架底座（無蛋糕避免誤認為食材！）"""
    out = [*cyl_z('knob', .17, .028, 24, 0, 0, 0, .05), post('knob', (0, 0, .028), (0, 0, .58), .018, .014, 14, k=2, mix=.04)]
    for zh, rr in ((.16, .20), (.34, .155), (.50, .115)):
        out += cyl_z('trim', rr, .020, 24, 0, 0, zh, .02)
        out += cyl_z('knob', rr + .006, .008, 24, 0, 0, zh + .012, .04)
    out.append(S.blob('knob', (0, 0, .61), (.030, .030, .032), 12, 8, low=-.2, mix=.02))
    return out


def brass_tea_samovar():
    """standing 2-6 # 角落擺設：歐風黃銅溫茶桶（非遊戲機台，明顯放角落石墩上！）"""
    return [
        *cyl_z('trim', .16, .08, 24, 0, 0, 0, .04),
        S.lathe('lamp', [(0, .44), (.12, .42), (.16, .34), (.15, .18), (.09, .10), (.11, .08), (0, .08)], 24, mix=.06),
        S.lathe('knob', [(0, .52), (.05, .48), (.11, .44), (0, .44)], 22, mix=.04),
        S.blob('knob', (0, 0, .54), (.028, .028, .028), 10, 6, low=-.2, mix=.02),
        post('knob', (.14, 0, .20), (.21, 0, .19), .014, .012, 8, k=2),
        post('knob', (-.15, 0, .34), (-.19, 0, .28), .010, .010, 8, k=2),
        post('knob', (.15, 0, .34), (.19, 0, .28), .010, .010, 8, k=2),
    ]


def umbrella_crock():
    """standing 2-6 # 角落擺設：青花白瓷傘桶＋三把捲起傘柄"""
    out = [
        S.lathe('trim', [(0, .36), (.115, .36), (.135, .24), (.12, .02), (0, .02)], 24, mix=.03),
        S.lathe('cloth', [(0, .31), (.128, .31), (.134, .25), (0, .25)], 24, mix=.04),
        S.lathe('knob', [(0, .372), (.122, .372), (.122, .354), (0, .354)], 24, mix=.03),
    ]
    for dx, dy, tilt, col in ((-.03, .02, 10, 'cloth'), (.04, -.01, -12, 'leaf'), (0.0, -.04, 6, 'petalA')):
        out.append(post(col, (dx, dy, .30), (dx * 2.2, dy * 2.2, .56), .022, .018, 10, k=2, mix=.05))
        out.append(post('woodDark', (dx * 2.2, dy * 2.2, .56), (dx * 2.6, dy * 2.6, .66), .010, .010, 8, k=2))
    return out


def garden_parasol_set(umbrella_a='cloth', umbrella_b='trim'):
    """standing 2-6 花園主角群組：條紋八角大陽傘＋大理石圓桌＋兩張鍛鐵彎背咖啡椅＋白瓷茶壺！"""
    out = [
        # 重型鑄鐵傘座＋中心黃銅傘柱＋大理石圓桌
        *cyl_z('iron', .24, .034, 24, 0, 0, 0, .18),
        *cyl_z('knob', .11, .048, 18, 0, 0, .034, .06),
        post('wood', (0, 0, .06), (0, 0, 1.56), .026, .024, 14, k=2, mix=.08),
        *cyl_z('trim', .40, .034, 28, 0, 0, .44, .02),
        *cyl_z('knob', .408, .016, 28, 0, 0, .434, .04),
        # 桌上白瓷小茶壺裝飾（非遊戲食材）
        S.lathe('trim', [(0, .59), (.045, .58), (.072, .53), (.052, .474), (0, .474)], 18, (.16, -.10, 0), mix=.02),
        # 八角條紋大陽傘（從下往上封實底面不漏背！）
    ]
    n_seg = 12
    r_u, z_top, z_eave = .80, 1.66, 1.38
    for i in range(n_seg):
        a0, a1 = i * math.tau / n_seg, (i + 1) * math.tau / n_seg
        p0, p1 = (math.cos(a0) * r_u, math.sin(a0) * r_u, z_eave), (math.cos(a1) * r_u, math.sin(a1) * r_u, z_eave)
        sl = umbrella_a if i % 2 == 0 else umbrella_b
        out.append(cap(sl, [(0, 0, z_top), p0, p1], (0, 0, 1), .05))
        out.append(cap(sl, [(0, 0, z_top - .015), p1, p0], (0, 0, -1), .20))
        # 下垂荷葉裙邊
        q0, q1 = (p0[0], p0[1], z_eave - .09), (p1[0], p1[1], z_eave - .09)
        out.append(S.quad(sl, [q0, q1, p1, p0], (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0), .08))
    out.append(S.blob('knob', (0, 0, z_top + .04), (.046, .046, .046), 12, 8, low=-.2, mix=.02))
    # 兩張鍛鐵軟墊圓椅
    for sx in (-1, 1):
        cx = sx * .58
        out += [
            *cyl_z('iron', .16, .018, 18, cx, 0, .009, .20),
            post('iron', (cx, 0, .018), (cx, 0, .28), .018, .016, 12, k=2),
            *cyl_z(umbrella_a, .17, .034, 22, cx, 0, .28, .05),
            post('iron', (cx + sx * .15, -.09, .29), (cx + sx * .17, -.09, .58), .012, .012, 8, k=2),
            post('iron', (cx + sx * .15, .09, .29), (cx + sx * .17, .09, .58), .012, .012, 8, k=2),
            post('iron', (cx + sx * .17, -.09, .58), (cx + sx * .17, .09, .58), .012, .012, 8, k=2),
        ]
    return out


def garden_26(s):
    """2-6 歐風陽光花園（徹底告別馬路／人行道／隔壁店！）：
    滿版翠綠草坡＋曲線碎石步道＋圓石踏磚＋滿開白色／奶油黃／薰衣草花圃＋兩組大條紋陽傘露天茶座＋白色木柵欄＋唯一一盆溫室橡皮樹！"""
    z = -.009
    # 滿版陽光草地（遠處深綠草坡層次）
    s.out.append(ground(s, 'grass', [(-11, -8), (24, -8), (24, 16), (-11, 16)], z - .010, mix=.08))
    s.out.append(ground(s, 'grassDeep', [(-11, -8), (24, -8), (24, -3.2), (-11, -3.2)], z - .006, mix=.14))

    # 玻璃屋周圍暖米白碎石庭園步道（左右剛好包住陽傘露臺，前緣直接銜接翠綠草坡與花叢！）
    s.out.append(ground(s, 'pave', [(-2.6, -.9), (15.6, -.9), (15.6, 8.95), (-2.6, 8.95)], z - .002, mix=.08))
    # 前庭左右延伸的翠綠草地（客人在 z=8.0..8.8 仍踩暖碎石，左右角落與底部一眼看出花園！）
    s.out.append(ground(s, 'grass', [(-2.6, 8.95), (4.6, 8.95), (4.6, 11.4), (-2.6, 11.4)], z - .001, mix=.08))
    s.out.append(ground(s, 'grass', [(8.4, 8.95), (15.6, 8.95), (15.6, 11.4), (8.4, 11.4)], z - .001, mix=.08))
    s.out.append(ground(s, 'grass', [(-2.6, 7.6), (.25, 7.6), (.25, 8.96), (-2.6, 8.96)], z - .0005, mix=.08))
    s.out.append(ground(s, 'grass', [(12.75, 7.6), (15.6, 7.6), (15.6, 8.96), (12.75, 8.96)], z - .0005, mix=.08))
    # 碎石步道外圈不規則自然圓石踏磚
    rng = np.random.default_rng(266)
    for x_p, z_p in [(-3.1, 2.0), (-2.95, 3.2), (-3.1, 4.5), (-2.9, 5.8), (-3.1, 7.1), (16.1, 2.0), (15.95, 3.4), (16.1, 4.7), (15.9, 6.0), (16.1, 7.2)]:
        px, py = s.xy(x_p, z_p)
        s.out += cyl_z('trim', float(rng.uniform(.26, .34)), .024, 16, px, py, z - .004, .10)
    for i in range(9):
        px, py = s.xy(1.4 + i * 1.25, 9.35 + (.18 if i % 2 else -.10))
        s.out += cyl_z('trim', float(rng.uniform(.24, .32)), .022, 16, px, py, z + .001, .08)
    # 前庭中央碎石暖色卵石紋理點（絕非分隔線或框線！）
    for i in range(28):
        gx, gz = float(rng.uniform(4.7, 8.3)), float(rng.uniform(8.45, 9.45))
        px, py = s.xy(gx, gz)
        s.out += cyl_z('paveDeep', float(rng.uniform(.05, .09)), .008, 8, px, py, z, .16)

    # 左右＆後方玻璃屋窗外的低矮歐風花圃（從整排半圓拱窗直接望見滿滿鮮花！）
    def flower_border(x0, z0, x1, z1, count, seed_b):
        p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
        cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
        s.out += wbox('trim', sx, sy, .22, cx, cy, z + .11, .06)
        s.out += wbox('knob', sx + .04, sy + .04, .036, cx, cy, z + .23, .04)
        rr = np.random.default_rng(seed_b)
        for i in range(count):
            t = (i + .5) / count
            fx = x0 + (x1 - x0) * t if abs(x1 - x0) > abs(z1 - z0) else (x0 + x1) / 2 + float(rr.uniform(-.10, .10))
            fz = (z0 + z1) / 2 + float(rr.uniform(-.10, .10)) if abs(x1 - x0) > abs(z1 - z0) else z0 + (z1 - z0) * t
            px, py = s.xy(fx, fz)
            br = float(rr.uniform(.15, .22))
            s.out.append(S.blob(('leafDark', 'leaf', 'leafB')[i % 3], (px, py, z + .30 + br * .7), (br * 1.15, br * .95, br * .85), 10, 5, low=-.4, mix=.06))
            col = ('trim', 'petalB', 'petalC', 'petalA')[i % 4]
            s.out.append(S.dot(col, (px + float(rr.uniform(-.06, .06)), py + float(rr.uniform(-.06, .06))), .058, z + .48 + br * .55, 10, .0))
            s.out.append(S.dot('gold', (px, py), .022, z + .485 + br * .55, 8, .0))

    flower_border(.8, -1.25, 12.2, -.55, 24, 261)
    flower_border(-.95, .6, -.35, 3.0, 7, 262)
    flower_border(13.35, .6, 13.95, 3.0, 7, 263)
    flower_border(-.95, 5.2, -.35, 6.8, 5, 264)
    flower_border(13.35, 5.2, 13.95, 6.8, 5, 265)
    # 前庭左右兩叢花園矮花帶（在 667×325 畫面底部兩側盛開，不擋 P 出餐口與客人！）
    flower_border(-2.2, 8.78, .6, 9.25, 6, 267)
    flower_border(12.4, 8.78, 15.2, 9.25, 6, 268)

    # 遠景左右白色歐風花園木柵欄＋修剪圓球灌木樹籬！
    for fx_s in (-2.85, 15.85):
        px, _ = s.xy(fx_s, 0)
        for fz in np.linspace(-.6, 8.8, 12):
            _, py = s.xy(fx_s, float(fz))
            s.out += wbox('trim', .075, .075, .72, px, py, z + .36, .04)
            s.out += wbox('knob', .095, .095, .042, px, py, z + .74, .03)
        _, y0 = s.xy(fx_s, -.6); _, y1 = s.xy(fx_s, 8.8)
        for hz in (.24, .56):
            s.out += wbox('trim', .045, abs(y1 - y0), .06, px, (y0 + y1) / 2, z + hz, .05)

    # 兩組超醒目的歐風大條紋陽傘露天茶座（內收至 x=-1.40/14.40，667×325 與 844×390 看得到大半支傘！）
    s.put(garden_parasol_set('cloth', 'trim'), -1.40, 4.10, z, 12, 'out')
    s.put(garden_parasol_set('petalA', 'trim'), 14.40, 4.10, z, -12, 'out')

    # 左右花叢後的園藝圓球灌木＋草坪花簇
    for tx, tz, rad in ((-4.3, 1.5, .42), (-4.5, 5.5, .36), (17.3, 1.5, .42), (17.5, 5.5, .36)):
        px, py = s.xy(tx, tz)
        s.out.append(S.blob('leafDark', (px, py, z + rad * .72), (rad, rad, rad * .86), 12, 8, low=-.4, mix=.12))
        s.out.append(S.blob('leafB', (px + .06, py - .04, z + rad * .95), (rad * .62, rad * .62, rad * .55), 10, 6, low=-.4, mix=.06))

    # 全店唯一 1 盆溫室素白陶盆栽（17 片圓彎弧葉！）
    s.put(lush_single_plant(.92, 'pot', 'potDeep', seed=26), -.95, 7.62, z, 0, 'out')


def shop_2_6_v2():
    """2-6 週末早午餐 v2（13×8）：左右整排大片透光半圓拱窗、六角前凸窗檯、
    灰藍白魚骨拼花地板、大理石黃銅弧形島、兩側黃銅垂吊燈、巨幅早午餐黑板、歐風滿版大花園！"""
    pts = [
        (-.03, -.03, 0),      # 0: back wall (13 wide, 5 grand arched glass panes!)
        (13.03, -.03, 0),     # 1: right wall (giant semicircular conservatory arches!)
        (13.03, 7.00, 0),     # 2: right front low corner
        (13.03, 8.03, 0),     # 3: front right wing
        (8.65, 8.03, 0),      # 4: hexagonal bay right slant!
        (8.18, 8.38, 0),      # 5: hexagonal bay front face!
        (4.82, 8.38, 0),      # 6: hexagonal bay left slant!
        (4.35, 8.03, 0),      # 7: front left wing
        (-.03, 8.03, 0),      # 8: front left low corner
        (-.03, 7.00, 0),      # 9: left wall (giant semicircular conservatory arches!)
    ]
    s = Shop(
        '2-6', VENUE, MAP_26, pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[0, 5], [5, 7], [7, 7]], wash=None, washed=None),
        PAL_26,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_26
    g = lambda i: s.seg[(i, 'line')]

    # ================= 後牆 g(0) — 整排 5 扇透光白木拱形溫室窗（零磁磚、零 2-1 黑板！） =================
    p = g(0)
    arch_back = [Hole(s.u(p, x, -.03), 1.48, .44, 1.56, .48, (2, 2), 'trim') for x in (1.75, 4.10, 6.50, 8.90, 11.25)]
    s.wall(p, low=('board', .40), high='wall', holes=arch_back, rail='trim', base=False)

    # ================= 左右對稱溫室玻璃牆 g(1) & g(9) — 大片半圓拱窗＋巨幅側牆招牌！ =================
    for p_side, side_x, is_right in ((g(1), 13.03, True), (g(9), -.03, False)):
        # 2 大片超寬透光半圓拱窗（z=1.50 與 z=5.82），中間 z=3.66 留 1.85m 大壁面放巨幅早午餐黑板與植物鏡架！
        hs = [Hole(s.u(p_side, side_x, z_c), 1.42, .42, 1.72, .52, (2, 2), 'trim') for z_c in (1.50, 5.82)]
        s.wall(p_side, low=('board', .38), high='wall', holes=hs, rail='trim', base=False)
        # 精緻白木框線與壁面飾板
        if is_right:
            s.solid += hang(p_side, conservatory_brunch_board(1.24, .64), s.u(p_side, side_x, 3.66), 1.38, d=.024)
            s.solid += hang(p_side, wbox_b('trim', 1.38, .034, .034, 0, .0, .017, .04), s.u(p_side, side_x, 3.66), 1.80)
            s.solid += hang(p_side, wbox_b('knob', 1.34, .028, .028, 0, .0, .014, .04), s.u(p_side, side_x, 3.66), .98)
        else:
            s.solid += hang(p_side, herb_mirror_triptych(1.24, .62), s.u(p_side, side_x, 3.66), 1.38, d=.024)
            s.solid += hang(p_side, wbox_b('trim', 1.38, .034, .034, 0, .0, .017, .04), s.u(p_side, side_x, 3.66), 1.80)
            s.solid += hang(p_side, wbox_b('knob', 1.34, .028, .028, 0, .0, .014, .04), s.u(p_side, side_x, 3.66), .98)
            # 柔和陽光從右側／左側透進魚骨地板
            t_, n_ = p_side.dirs(np.array(hs[1].u))
            o_ = p_side.at(np.array(hs[1].u), 0.)
            s.glass.append(S.quad('shine', [(*(o_ + t_[:2] * (x + y * .45) + n_[:2] * (y * 2.15)), .0028) for x, y in ((-.62, .42), (.62, .42), (.50, 1.02), (-.50, 1.02))], (0, 0, 1), .0))

    # ================= 前排低矮六角凸窗矮牆 g(2)..g(8) =================
    for q in (g(2), g(3), g(4), g(5), g(6), g(7), g(8)):
        s.wall(q, None, base=False, outer='trim', tall=.26, coping='cap')
    s.clad([g(2), g(3), g(4), g(5), g(6), g(7), g(8)], .0, .24, 'brick', seed=26, slot='mortar')
    s.band([g(0), g(1), g(9)], 1.90, 'trim')
    # 白木黃銅帽飾轉角柱
    for px_c, pz_c in ((-.13, 7.00), (13.13, 7.00)):
        s.put([*wbox('trim', .22, .22, WALL_H + .04, 0, 0, (WALL_H + .04) / 2, .04), *wbox('knob', .25, .25, .042, 0, 0, WALL_H + .02, .04), *wbox('capDeep', .26, .26, .045, 0, 0, WALL_H + .06, .14)], px_c, pz_c, 0.0)

    # ================= 兩側垂進畫面的黃銅吊燈（避開右側 M 飲料機上緣，667×325 清楚懸垂！） =================
    for lx, lz in ((.68, 2.05), (.68, 6.18), (12.32, 2.05), (12.32, 6.18)):
        s.put(brass_dome_pendant(.54, .190), lx, lz, 1.46)

    # ================= 裝飾性大理石花瓶圓矮柱 (5,3)#、(7,3)#、(6,7)#（高 0.56 絕不擋 (5.5,2.5) 視線，明顯非機器！） =================
    for px_c, pz_c in ((5.50, 3.50), (7.50, 3.50), (6.50, 7.50)):
        s.put([
            # 圓形階梯大理石柱座＋細長凹槽圓柱（r=.155 遠比方檯細巧，高 .31）
            *cyl_z('capDeep', .20, .036, 22, 0, 0, 0, .12),
            *cyl_z('knob', .175, .020, 22, 0, 0, .036, .04),
            S.lathe('trim', [(0, .30), (.16, .30), (.135, .27), (.125, .08), (.155, .056), (0, .056)], Q(22, 14), mix=.03),
            *cyl_z('knob', .172, .018, 22, 0, 0, .30, .03),
            *cyl_z('top', .182, .022, 22, 0, 0, .318, .02),
            # 象牙白細頸瓷花瓶＋柔桃／薰衣草／白花束（無泥土盆、無黃圈，總高 ~0.56 遠離視線！）
            S.lathe('trim', [(0, .48), (.036, .48), (.030, .44), (.068, .39), (.052, .34), (0, .34)], Q(18, 12), mix=.02),
            S.lathe('knob', [(0, .488), (.042, .488), (.042, .472), (0, .472)], Q(18, 12), mix=.03),
            post('leafDark', (0, 0, .46), (-.045, .025, .54), .008, .006, 6, k=2),
            post('leafDark', (0, 0, .46), (.045, -.02, .545), .008, .006, 6, k=2),
            post('leafDark', (0, 0, .46), (.01, .04, .555), .008, .006, 6, k=2),
            S.blob('leaf', (-.055, -.025, .515), (.052, .038, .028), Q(10, 6), Q(6, 4), low=-.3, mix=.05),
            S.blob('leafB', (.055, .025, .515), (.050, .036, .028), Q(10, 6), Q(6, 4), low=-.3, mix=.05),
            S.blob('petalA', (-.045, .025, .55), (.042, .042, .034), Q(10, 6), Q(8, 4), low=-.3, mix=.02),
            S.blob('petalC', (.045, -.02, .555), (.040, .040, .032), Q(10, 6), Q(8, 4), low=-.3, mix=.02),
            S.blob('trim', (.01, .04, .56), (.038, .038, .030), Q(10, 6), Q(8, 4), low=-.3, mix=.02),
        ], px_c, pz_c, 0.0)

    # ================= 4-2 等級弧形大理石＋黃銅收邊工作檯（100% 符合 MAP_26！） =================
    # 後排 row 0：(4..6, 0)GGG 留空！
    curved_counter_with_rim(s, [(1, -.025, 0), (4, -.025, 0), (4, 1, .10), (1, 1, .10)], body='cab', top='top', rim='knob')
    curved_counter_with_rim(s, [(7, -.025, 0), (12, -.025, 0), (12, 1, .10), (7, 1, .10)], body='cab', top='top', rim='knob')
    mount_doors(s, [
        (1.5, 1.0 - .034 / T, 0, 'single', .62), (2.5, 1.0 - .034 / T, 0, 'drawers', .62), (3.5, 1.0 - .034 / T, 0, 'double', .62),
        (7.5, 1.0 - .034 / T, 0, 'double', .62), (8.5, 1.0 - .034 / T, 0, 'open', .62), (9.5, 1.0 - .034 / T, 0, 'drawers', .62),
        (10.5, 1.0 - .034 / T, 0, 'open', .62), (11.5, 1.0 - .034 / T, 0, 'single', .62),
    ], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')

    # 左右側排（外側帶圓弧倒角！）
    curved_counter_with_rim(s, [(-.025, 1, 0), (1, 1, .10), (1, 3, .10), (-.025, 3, 0)], body='cab', top='top', rim='knob')
    curved_counter_with_rim(s, [(-.025, 4, 0), (1, 4, .10), (1, 7, .10), (-.025, 7, 0)], body='cab', top='top', rim='knob')
    curved_counter_with_rim(s, [(12, 1, .10), (13.025, 1, 0), (13.025, 2, 0), (12, 2, .10)], body='cab', top='top', rim='knob')
    curved_counter_with_rim(s, [(12, 4, .10), (13.025, 4, 0), (13.025, 7, 0), (12, 7, .10)], body='cab', top='top', rim='knob')
    mount_doors(s, [
        (1.0 - .034 / T, 1.5, 90, 'double', .60), (1.0 - .034 / T, 2.5, 90, 'drawers', .60),
        (1.0 - .034 / T, 4.5, 90, 'single', .60), (1.0 - .034 / T, 5.5, 90, 'open', .60), (1.0 - .034 / T, 6.5, 90, 'single', .60),
        (12.0 + .034 / T, 1.5, -90, 'single', .60),
        (12.0 + .034 / T, 4.5, -90, 'drawers', .60), (12.0 + .034 / T, 5.5, -90, 'double', .60), (12.0 + .034 / T, 6.5, -90, 'single', .60),
    ], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')

    # 中間兩座煎台旁的「大圓弧外側檯面」（4-2 招牌弧線！）
    curved_counter_with_rim(s, [(2, 3, .42), (4, 3, .08), (4, 4, .08), (2, 4, .42)], body='wain', top='top', rim='knob', slats_slot='wain')
    curved_counter_with_rim(s, [(9, 3, .08), (11, 3, .42), (11, 4, .42), (9, 4, .08)], body='wain', top='top', rim='knob', slats_slot='wain')
    mount_doors(s, [(3.5, 4.0 - .034 / T, 0, 'double', .58), (9.5, 4.0 - .034 / T, 0, 'double', .58)], panel='cabDoor', frame='wain', accent='woodPale', metal='knob')
    # (6,6)= 中央圓潤小島
    curved_counter_with_rim(s, [(6, 6, .24), (7, 6, .24), (7, 7, .10), (6, 7, .10)], body='wain', top='top', rim='knob', slats_slot='wain')

    # 前排對稱雙大理石出餐檯＋黃銅收邊＋精緻雙色取餐瓷盤框飾（不是 2-1 那塊木板！）
    for xa, xb in ((1.0, 6.0), (7.0, 12.0)):
        curved_counter_with_rim(s, [(xa, 7.0, .14), (xb, 7.0, .14), (xb, 8.02, 0), (xa, 8.02, 0)], body='wain', top='top', rim='knob', slats_slot='wain')
        mount_doors(s, [(x + .5, 7.0 + .034 / T, 180, 'double' if x % 2 == 0 else 'drawers', .60) for x in range(int(xa), int(xb))], panel='cabDoor', frame='wain', accent='woodPale', metal='knob')
    for col in (2, 3, 9, 10):
        cx, cy = s.xy(col + .5, 7.50)
        s.solid += [
            *wbox('knob', .58, .44, .008, cx, cy, TOP + .004, .03),
            *wbox('trim', .53, .39, .010, cx, cy, TOP + .0055, .02),
            *wbox('cloth', .46, .048, .011, cx, cy - .13, TOP + .0068, .04),
        ]

    # ================= 四個專屬歐風 # 角落（零紙箱、零油桶、零掃把！） =================
    s.put(brass_tea_samovar(), .48, .46, .002, 18)
    s.put(tiered_cake_stand_corner(), 12.48, .48, .002, 0)
    s.put(umbrella_crock(), .48, 7.46, .002, 22)
    s.put(tiered_cake_stand_corner(), 12.48, 7.46, .002, 45)

    # ================= 灰藍和白真實魚骨拼花地板（無分隔線、無區框！） =================
    draw_herringbone_floor_26(s, -.02, -.02, 13.02, 8.04)
    # 六角前凸 bay 內側地坪補平（白色大理石，絕無黑洞！）
    s.solid.append(poly_ccw(s, 'tile', [(4.35, 8.02), (8.65, 8.02), (8.18, 8.37), (4.82, 8.37)], .0014, .02))

    garden_26(s)
    # 使用自訂全室魚骨拼花，不套用 2-1 的 floor_kitchen 格子！
    s.tiled([' ' * 13 for _ in range(8)], kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


# ==================================================================
# 2-2 早八的隊伍（10×7，車站旁的圓角小亭：右後超大圓角弧窗＋前兩角圓角＋
# 藍白小圓磚地板＋白色弧形天空藍飾帶前檯＋店外左前巨型奶茶杯＋右外側候車亭／站牌／公車車頭／排隊腳印！）
# ==================================================================
MAP_22 = [
    '#1=2==1=2#',
    '=........3',
    'D...GG...M',
    '=...GG...M',
    '=...GG...=',
    '=........3',
    '#=PP==D=T#',
]

PAL_22 = dict(
    wall='#edf5fb',         # 透亮晨空藍白粉刷牆
    wallDeep='#bdd5e8',
    wain='#4a96cf',         # 主角天空藍圓亭外殼與腰牆
    wainB='#66ade0',
    wainDeep='#2d6998',
    trim='#fbfdfe',         # 純白車站小亭烤漆
    trimDeep='#d2dee8',
    reveal='#e2eff8',
    cap='#2a587d',          # 深海藍鋼壓頂與公車車架
    capDeep='#1c3d59',
    tile='#f8fbfe',         # 純白小圓磚
    tileB='#78b7e6',        # 天空藍跳色小圓磚
    grout='#cfe0ee',        # 柔霧藍磚縫
    brick='#8ea5b8',        # 車站花崗基座
    brickB='#7c94a8',
    brickDeep='#586e80',
    mortar='#dce6ee',
    kick='#25455e',
    cab='#58a1d9',          # 天空藍圓亭櫃體
    cabDeep='#3372a3',
    cabDoor='#f7fbfe',      # 純白弧角門板
    top='#f6f9fc',          # 潔白人造石弧形檯面
    topDeep='#c7d6e2',
    wood='#b89062',         # 淺溫木候車長椅
    woodDark='#7a5a38',
    woodPale='#e7d3b4',
    knob='#f2c44d',         # 晨光金黃五金（配天空藍極亮眼）
    glass='#cbeaf7',
    glassDeep='#8dc4de',
    shine='#f7fcff',
    metal='#d8e0e6',
    metalDark='#6b7b88',
    iron='#303d4a',
    lamp='#ffd361',
    lampDeep='#c79322',
    bulb='#fff5c2',
    gold='#efc455',
    crisp='#c88e4a',
    ember='#e0704a',
    cloth='#3a89c9',        # 鮮明純淨天空藍飾帶（前檯／奶茶腰封／遮雨棚）
    red='#d6584f',
    petalA='#d9a87a',       # 溫潤奶茶色（巨型奶茶杯）
    petalB='#fae8bd',       # 奶蓋米白
    petalC='#5a3b2a',       # 黑糖珍珠深棕
    water='#84c1e8',
    waterDeep='#4f92bf',
    foam='#f7f9fb',
    slate='#234866',        # 深站務藍資訊牌（無文字！）
    chalk='#f4f8fb',
    rope='#d6c29e',
    pot='#70a8d4',          # 藍白陶瓷杯型盆
    potDeep='#4578a3',
    leaf='#5b9956',
    leafDark='#376634',
    leafB='#87bd72',
    pave='#d6dce1',         # 車站清爽淺灰水泥廣場
    paveB='#c8d0d7',
    paveDeep='#9ca6b0',
    road='#68717a',         # 右外側公車專用泊車道
    roadDeep='#525a62',
    line='#f4f7fa',
    grass='#76a85f',
    grassDeep='#527a3f',
)

HALL_22 = dict(tileA='#f2f7fb', tileB='#dceaf4', grout='#c4d6e4')


def draw_penny_mosaic_22(s, x0, z0, x1, z1):
    """藍白小圓磚馬賽克地板（精確裁切進三大圓角內，無四角溢出、無分隔線、無區框！）"""
    zd = .0008
    # 沿三大圓角取樣封閉底座多邊形，絕不露出圓弧外三角！
    def arc_pts(cx, cz, r, a0, a1, n=12):
        return [(cx + math.cos(a0 + (a1 - a0) * k / n) * r, cz + math.sin(a0 + (a1 - a0) * k / n) * r) for k in range(n + 1)]
    poly_cells = (
        [(0.0, 0.0)]
        + arc_pts(9.01, 0.99, 1.00, -math.pi / 2, 0.0, 14)
        + arc_pts(9.31, 6.31, 0.70, 0.0, math.pi / 2, 10)
        + arc_pts(0.69, 6.31, 0.70, math.pi / 2, math.pi, 10)
    )
    s.solid.append(poly_ccw(s, 'grout', poly_cells, zd - .0003, .02))
    wx0, wy0 = s.xy(x0, z1)
    wx1, wy1 = s.xy(x1, z0)
    pitch = .24 * T
    row_h = pitch * .866
    r_dot = pitch * .40
    ny = int((wy1 - wy0) / row_h) + 2
    nx = int((wx1 - wx0) / pitch) + 2
    for j in range(ny):
        cy = wy0 + j * row_h + row_h * .42
        if cy < wy0 + r_dot * .3 or cy > wy1 - r_dot * .3:
            continue
        x_off = pitch * .5 if (j % 2) else 0.0
        for i in range(nx):
            cx = wx0 + i * pitch + x_off + pitch * .25
            if cx < wx0 + r_dot * .3 or cx > wx1 - r_dot * .3:
                continue
            # 轉回 cell 座標檢查三大圓角內側
            gx = cx / T + s.W / 2
            gz = s.H / 2 - cy / T
            if gx > 9.01 and gz < 0.99 and math.hypot(gx - 9.01, gz - 0.99) > 0.95:
                continue
            if gx > 9.31 and gz > 6.31 and math.hypot(gx - 9.31, gz - 6.31) > 0.65:
                continue
            if gx < 0.69 and gz > 6.31 and math.hypot(gx - 0.69, gz - 6.31) > 0.65:
                continue
            is_blue = ((i + j) % 3 == 0) or ((i * 5 + j * 3) % 11 == 0)
            sl = 'tileB' if is_blue else 'tile'
            mx = .03 if is_blue else .01
            s.solid.append(S.dot(sl, (cx, cy), r_dot, zd + .0006, Q(10, 6), mx))


def giant_milk_tea_cup_22():
    """standing 2-2 左前店外巨型招牌奶茶杯（高 ~1.88m，整杯完整出現在 844×390 與 667×325！
    S.lathe 嚴格由上到下，環帶半徑外推 >= +0.006m 杜絕 flicker！）"""
    out = [
        # 天空藍圓形展台基座
        *cyl_z('cap', .52, .05, 28, 0, 0, 0, .14),
        *cyl_z('cloth', .46, .18, 28, 0, 0, .05, .04),
        *cyl_z('trim', .48, .035, 28, 0, 0, .23, .02),
        # 珍珠層（底端圓凸珍珠，從上往下 lathe 封實！）
        S.lathe('petalC', [(0, .44), (.28, .44), (.27, .265), (0, .265)], 28, mix=.06),
        # 奶茶主杯身（下窄上寬漸擴，比基底再高出 0.85m）
        S.lathe('petalA', [(0, 1.24), (.385, 1.24), (.31, .44), (0, .44)], 28, mix=.05),
        # 天空藍隔熱腰封（閉合上下端＋半徑 +0.008m 絕不 flicker 也無背面洞！）
        S.lathe('cloth', [(0, .98), (.373, .98), (.346, .69), (0, .69)], 28, mix=.04),
        # 腰封上下白飾條（閉合端面＋再外推 +0.007m）
        S.lathe('trim', [(0, .995), (.382, .995), (.378, .955), (0, .955)], 28, mix=.02),
        S.lathe('trim', [(0, .715), (.355, .715), (.351, .675), (0, .675)], 28, mix=.02),
        # 腰封正面金黃圓徽（純圖形無文字）
        *move(cyl_z('gold', .078, .016, 20, 0, 0, 0, .02), rot_x(90), (0, -.368, .84)),
        # 厚實白杯緣環
        S.lathe('trim', [(0, 1.29), (.415, 1.29), (.415, 1.22), (0, 1.22)], 28, mix=.02),
        # 奶蓋圓穹頂蓋（從上往下封實！）
        S.lathe('foam', [(0, 1.54), (.14, 1.53), (.26, 1.48), (.355, 1.39), (.398, 1.29), (0, 1.29)], 28, mix=.02),
        # 蓋緣亮環（閉合）
        S.lathe('glassDeep', [(0, 1.315), (.408, 1.315), (.408, 1.280), (0, 1.280)], 28, mix=.04),
        # 粗吸管（斜插進頂端，亮天空藍＋白條紋！）
        post('cloth', (-.02, -.01, 1.36), (.18, .04, 1.92), .046, .046, 16, k=2, mix=.03),
        post('trim', (.06, .01, 1.58), (.10, .02, 1.70), .051, .051, 16, k=2, mix=.01),
    ]
    # 杯底一圈突出亮晶晶黑糖珍珠球（外露增加辨識度！）
    for i in range(10):
        a = i * math.tau / 10 + .15
        px, py = math.cos(a) * .255, math.sin(a) * .255
        out.append(S.blob('petalC', (px, py, .33 + (i % 2) * .045), (.056, .056, .054), 12, 8, low=-.3, mix=.08))
    return out


def station_round_clock_22():
    """flat-on-wall 2-2 車站圓形大掛鐘（無數字、天空藍與金黃指針）"""
    out = [
        S.dot('cap', (0, 0), .24, .016, 28, .08),
        S.dot('knob', (0, 0), .215, .026, 28, .03),
        S.dot('trim', (0, 0), .192, .032, 28, .0),
    ]
    for i in range(12):
        a = i * math.tau / 12
        r0 = .135 if i % 3 == 0 else .152
        out.append(S.line('cap' if i % 3 == 0 else 'cloth', [(math.cos(a) * r0, math.sin(a) * r0), (math.cos(a) * .176, math.sin(a) * .176)], .016 if i % 3 == 0 else .009, .038, .0))
    # 指向 8:00（「早八的隊伍」彩蛋！）
    out.append(S.line('capDeep', [(0, 0), (-.095, -.055)], .020, .042, .0))
    out.append(S.line('capDeep', [(0, 0), (0, .142)], .013, .044, .0))
    out.append(S.dot('gold', (0, 0), .024, .048, 12, .02))
    return out


def route_dot_board_22(w=1.08, h=.54):
    """flat-on-wall 2-2 車站路線圖壁牌（純色點路線線圖，零文字！）"""
    out = S.framed(w, h, .026, .030, slot='cap', face='slate', mix=.06)
    z = .020
    # 上排天空藍幹線＋停靠圓點
    out.append(S.line('tileB', [(-w * .38, .09), (w * .38, .09)], .024, z + .006, .0))
    for i in range(5):
        tx = -w * .34 + i * (w * .68 / 4)
        out.append(S.dot('gold' if i == 2 else 'trim', (tx, .09), .036 if i == 2 else .026, z + .010, 14, .0))
    # 下排橘黃支線＋白色色條
    out.append(S.line('gold', [(-w * .38, -.08), (w * .20, -.08)], .020, z + .006, .0))
    for i in range(4):
        tx = -w * .34 + i * (w * .54 / 3)
        out.append(S.dot('trim', (tx, -.08), .022, z + .010, 12, .0))
    out += wbox('petalA', .16, .10, .014, w * .34, -.09, z + .010, .04)
    return out


def station_globe_sconce(side_dir=-1, drop=.26):
    """standing（origin 在頂部）：白玻璃圓球壁掛燈＋彎角深海藍壁掛托架，確實鎖在牆面上不懸空！"""
    return [
        post('cap', (0, 0, drop), (0, 0, .10), .012, .012, 10, k=2, mix=.06),
        post('cap', (side_dir * .48, 0, drop), (0, 0, drop), .016, .014, 10, k=2, mix=.08),
        *move(cyl_z('capDeep', .058, .026, 16, 0, 0, 0, .10), rot_y(90 if side_dir > 0 else -90), (side_dir * .48, 0, drop)),
        *cyl_z('knob', .052, .036, 16, 0, 0, .072, .03),
        S.blob('bulb', (0, 0, 0), (.115, .115, .110), 18, 12, low=-.4, mix=.0),
    ]


def ticket_holder_stand_22():
    """standing 2-2 角落擺設：藍白號碼牌立架（非食材！無數字，純色圓卡！）"""
    out = [
        *cyl_z('cap', .15, .028, 22, 0, 0, 0, .10),
        post('metal', (0, 0, .028), (0, 0, .54), .018, .016, 12, k=2),
        *wbox('cloth', .24, .05, .20, 0, 0, .62, .04),
        *wbox('trim', .19, .06, .14, 0, 0, .62, .02),
        *cyl_z('gold', .045, .012, 16, -.04, -.035, .62, .02),
    ]
    return out


def bus_shelter_22():
    """standing 2-2 右外側公車候車亭（弧形透明頂棚＋深藍鋼柱＋木條長椅＋玻璃背板！）"""
    out = []
    # 四根深海藍弧形鋼柱
    for sx in (-1, 1):
        for sy in (-.34, .34):
            out += cyl_z('cap', .042, 1.48 if sy < 0 else 1.28, 14, sx * 1.05, sy, 0, .12)
    # 後方透亮玻璃背板（以細框呈現，保留後景）
    out += wbox('cap', 2.12, .038, .042, 0, -.34, .26, .08)
    out += wbox('cap', 2.12, .038, .042, 0, -.34, 1.24, .08)
    for mx in (-.35, .35):
        out += wbox('cap', .036, .042, 1.02, mx, -.34, .75, .08)
    # 淺色玻璃面板
    out += wbox('glass', 2.02, .016, .92, 0, -.34, .75, .0)
    # 弧形天空藍雨棚屋頂（實心厚板封齊左右兩側端面，絕不漏背！）
    for i in range(6):
        u0, u1 = i / 6, (i + 1) / 6
        y0, y1 = -.46 + u0 * 1.08, -.46 + u1 * 1.08
        z0 = 1.48 + math.sin(u0 * math.pi) * .16 - u0 * .14
        z1 = 1.48 + math.sin(u1 * math.pi) * .16 - u1 * .14
        th = .034
        out.append(S.quad('cloth', [(-1.22, y0, z0), (1.22, y0, z0), (1.22, y1, z1), (-1.22, y1, z1)], (0, 0, 1), .05))
        out.append(S.quad('trim', [(1.22, y0, z0 - th), (-1.22, y0, z0 - th), (-1.22, y1, z1 - th), (1.22, y1, z1 - th)], (0, 0, -1), .14))
        out.append(S.quad('cloth', [(-1.22, y1, z1 - th), (-1.22, y0, z0 - th), (-1.22, y0, z0), (-1.22, y1, z1)], (-1, 0, 0), .08))
        out.append(S.quad('cloth', [(1.22, y0, z0 - th), (1.22, y1, z1 - th), (1.22, y1, z1), (1.22, y0, z0)], (1, 0, 0), .08))
        if i == 0:
            out.append(S.quad('cloth', [(-1.22, y0, z0 - th), (1.22, y0, z0 - th), (1.22, y0, z0), (-1.22, y0, z0)], (0, -1, 0), .08))
        if i == 5:
            out.append(S.quad('cloth', [(1.22, y1, z1 - th), (-1.22, y1, z1 - th), (-1.22, y1, z1), (1.22, y1, z1)], (0, 1, 0), .08))
    out += wbox('trim', 2.48, .07, .06, 0, .62, 1.33, .02)
    # 木條長椅（面向前方街道）
    for sx in (-.68, .68):
        out += wbox('iron', .08, .36, .34, sx, -.08, .17, .18)
    for k in range(3):
        out += wbox('wood', 1.66, .10, .036, 0, -.20 + k * .12, .35, .06)
    return out


def bus_stop_sign_22():
    """standing 2-2 公車站牌（圓頭天空藍路線牌＋純圖形小公車剪影，零文字！）"""
    out = [
        *cyl_z('capDeep', .18, .048, 20, 0, 0, 0, .14),
        post('metal', (0, 0, .048), (0, 0, 1.48), .028, .026, 14, k=2, mix=.05),
        # 雙面圓頭站牌（天空藍外框＋白圓心＋金黃小公車圖形）
        *move(cyl_z('cloth', .24, .048, 24, 0, 0, -.024, .04), rot_x(90), (0, 0, 1.62)),
        *move(cyl_z('trim', .19, .056, 24, 0, 0, -.028, .02), rot_x(90), (0, 0, 1.62)),
        # 小公車剪影（正反兩面凸出）
        *wbox('cloth', .22, .068, .12, 0, 0, 1.62, .03),
        *wbox('glass', .16, .072, .048, 0, 0, 1.64, .0),
        *wbox('gold', .04, .074, .028, -.07, 0, 1.58, .02),
        *wbox('gold', .04, .074, .028, .07, 0, 1.58, .02),
        # 站牌中段藍白橫式路線色點牌（厚度外推避開金屬立柱，零 flicker！）
        *wbox('trim', .32, .072, .42, 0, 0, 1.06, .02),
        *wbox('cloth', .34, .080, .06, 0, 0, 1.24, .04),
    ]
    for k in range(3):
        out += wbox('tileB' if k != 1 else 'gold', .18, .088, .046, 0, 0, 1.12 - k * .11, .02)
    return out


def city_bus_nose_22():
    """standing 2-2 停靠在右前方的公車車頭（露出圓潤奶油藍車頭＋大擋風玻璃＋雙圓頭燈＋雨刷＋車輪＋保險桿！）"""
    out = [
        # 主車身前半截（奶油白上＋天空藍下）
        *wbox_b('cloth', 2.45, 1.72, .88, 0, 0, .54, .06),
        *wbox('trim', 2.45, 1.72, .86, 0, 0, 1.40, .03),
        *wbox('cloth', 2.48, 1.76, .16, 0, 0, 1.86, .04),
        # 圓弧前保險桿（朝左 -x 面向站牌與鏡頭）
        *wbox('capDeep', .18, 1.80, .24, -1.24, 0, .24, .14),
        # 寬大前擋風玻璃＋雙黑雨刷
        *wbox('glass', .08, 1.50, .64, -1.21, 0, 1.38, .0),
        *wbox('cap', .09, .05, .68, -1.22, 0, 1.38, .12),
        post('iron', (-1.27, -.35, 1.10), (-1.27, -.10, 1.42), .016, .016, 8, k=2),
        post('iron', (-1.27, .35, 1.10), (-1.27, .60, 1.42), .016, .016, 8, k=2),
        # 雙顆明亮暖黃圓頭燈＋小方向燈
        *move(cyl_z('bulb', .13, .08, 20, 0, 0, 0, .0), rot_y(-90), (-1.21, -.58, .56)),
        *move(cyl_z('bulb', .13, .08, 20, 0, 0, 0, .0), rot_y(-90), (-1.21, .58, .56)),
        *move(cyl_z('gold', .06, .08, 16, 0, 0, 0, .02), rot_y(-90), (-1.21, -.74, .44)),
        *move(cyl_z('gold', .06, .08, 16, 0, 0, 0, .02), rot_y(-90), (-1.21, .74, .44)),
        # 水箱格柵飾條
        *[p for k in range(3) for p in wbox('metal', .05, .62, .042, -1.24, 0, .44 + k * .10, .06)],
        # 兩側前輪（黑胎＋銀輪框）
        *move(cyl_z('iron', .34, .18, 24, 0, 0, 0, .20), rot_x(90), (-.55, -.90, .34)),
        *move(cyl_z('metal', .18, .20, 18, 0, 0, 0, .06), rot_x(90), (-.55, -.91, .34)),
        *move(cyl_z('iron', .34, .18, 24, 0, 0, 0, .20), rot_x(90), (-.55, .72, .34)),
        *move(cyl_z('metal', .18, .20, 18, 0, 0, 0, .06), rot_x(90), (-.55, .71, .34)),
        # 可愛側後照鏡
        post('cap', (-1.05, -.86, 1.54), (-1.22, -1.04, 1.48), .018, .016, 8, k=2),
        *wbox('cap', .08, .08, .26, -1.22, -1.04, 1.38, .12),
    ]
    return out


def bus_stop_exterior_22(s):
    """2-2 車站外廣場群組：淺灰車站廣場＋排隊腳印引導＋左前巨型奶茶杯＋右側候車亭／站牌／公車車頭！"""
    z = -.009
    # 滿版乾淨背景（清爽車站人行道＋右側深灰公車專用車道，公車靠近店面讓 667×325 也看得清楚！）
    s.out.append(ground(s, 'pave', [(-8, -7), (10.75, -7), (10.75, 14), (-8, 14)], z - .005, mix=.06))
    s.out.append(ground(s, 'road', [(10.75, -7), (22, -7), (22, 14), (10.75, 14)], z - .006, mix=.08))
    # 遠方草坪帶點晨間綠意
    s.out.append(ground(s, 'grass', [(-8, -7), (10.75, -7), (10.75, -2.0), (-8, -2.0)], z - .003, mix=.10))
    # 公車道白色虛線標線（在路中央）
    for lz in (-1.2, 1.2, 3.6, 6.0, 8.4):
        p0, p1 = s.xy(11.15, lz + .8), s.xy(11.35, lz - .4)
        s.out.append(S.quad('line', [(p0[0], p0[1], z - .002), (p1[0], p0[1], z - .002), (p1[0], p1[1], z - .002), (p0[0], p1[1], z - .002)], (0, 0, 1), .0))
    # 左側廣場輕量淺石踏磚層次（絕無分隔線或框線！）＋兩支車站金帽矮防撞柱＋通勤木長椅
    rng22 = np.random.default_rng(224)
    for sx, sz in ((-2.4, 2.2), (-2.1, 3.6), (-2.3, 5.2), (-1.9, 6.6), (-1.3, 7.6), (-.3, 7.9)):
        px, py = s.xy(sx, sz)
        s.out += wbox('paveB', .68, .44, .010, px, py, z + .001, float(rng22.uniform(.04, .10)))
    for bx, bz in ((-1.15, 2.25), (-1.15, 3.85)):
        px, py = s.xy(bx, bz)
        s.out += cyl_z('cap', .072, .48, 16, px, py, z, .10)
        s.out += cyl_z('gold', .082, .055, 16, px, py, z + .48, .04)
        s.out += cyl_z('trim', .078, .036, 16, px, py, z + .34, .02)
    # 左側候客短長椅（面朝街道，成組擺放不太空！）
    px, py = s.xy(-1.55, 3.05)
    s.out += move([
        *wbox('iron', .10, .36, .30, -.46, 0, .15, .18),
        *wbox('iron', .10, .36, .30, .46, 0, .15, .18),
        *wbox('wood', 1.18, .12, .038, 0, -.12, .31, .06),
        *wbox('wood', 1.18, .12, .038, 0, .02, .31, .06),
        *wbox('wood', 1.18, .12, .038, 0, .16, .31, .06),
    ], turn(math.radians(90)), (px, py, z))

    # 地上排隊腳印（清楚的鞋掌＋鞋跟兩段式造型，沿隊伍彎向出餐口 P！）
    foot_pts = [
        (9.25, 7.62, -165), (8.45, 7.82, -172), (7.65, 7.90, 180), (6.75, 7.92, 180),
        (5.85, 7.88, 180), (4.95, 7.84, 180), (4.05, 7.80, 180), (3.15, 7.72, 165),
        (2.45, 7.60, 120),
    ]
    for idx, (fx, fz, yaw) in enumerate(foot_pts):
        off_s = .11 if idx % 2 else -.11
        px, py = s.xy(fx, fz + off_s)
        col = 'cloth' if idx % 2 else 'gold'
        s.out += move([
            *wbox(col, .11, .082, .006, .048, 0, z + .004, .02),
            S.dot(col, (.105, 0), .042, z + .007, 12, .02),
            S.dot(col, (-.060, 0), .040, z + .007, 12, .02),
        ], turn(math.radians(yaw)), (px, py, 0))

    # 左前店外巨型奶茶杯（拉前並內收至 -0.78, 7.05，整杯完整出現在 844×390 與 667×325，零被轉角柱遮擋！）
    s.put(giant_milk_tea_cup_22(), -.78, 7.05, z, 18, 'out')
    # 左側唯一一盆藍白陶瓷圓潤植物（改到杯子後方左緣，形成層次群組！）
    s.put(lush_single_plant(.86, 'pot', 'potDeep', seed=22), -1.02, 5.10, z, 15, 'out')

    # 右外側公車站完整群組（往店面靠近，yaw=0 停直不內斜，667×325 也看得出公車車頭與站牌！）
    s.put(bus_shelter_22(), 10.95, 2.75, z, -90, 'out')
    s.put(bus_stop_sign_22(), 10.22, 7.12, z, -10, 'out')
    s.put(city_bus_nose_22(), 12.16, 6.05, z, 0, 'out')

    # 遠景後側低矮車站灌木叢＋淡藍色小型捷運／公車欄杆背景
    for tx, tz, rad in ((-2.5, 1.2, .44), (-2.6, 2.8, .38), (4.5, -1.6, .48), (8.2, -1.5, .42)):
        px, py = s.xy(tx, tz)
        s.out.append(S.blob('leafDark', (px, py, z + rad * .72), (rad, rad, rad * .86), 12, 8, low=-.4, mix=.10))
        s.out.append(S.blob('leafB', (px + .06, py - .04, z + rad * .95), (rad * .60, rad * .60, rad * .52), 10, 6, low=-.4, mix=.06))


def shop_2_2_v2():
    """2-2 早八的隊伍 v2（10×7）：車站旁的圓角小亭！"""
    pts = [
        (-.03, -.03, 0),       # 0: back wall
        (10.03, -.03, 1.02),   # 1: HUGE rounded back-right arc corner (r=1.02!)
        (10.03, 6.00, 0),      # 2: right wall straight section
        (10.03, 7.03, .72),    # 3: rounded front-right corner!
        (-.03, 7.03, .72),     # 4: rounded front-left corner!
        (-.03, 6.00, 0),       # 5: left wall straight section
    ]
    s = Shop(
        '2-2', VENUE, MAP_22, pts,
        lambda x, z: np.full(np.shape(z), WALL_H - .06),
        None,
        dict(plates=[[2, 6], [3, 6]], wash=None, washed=None),
        PAL_22,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_22
    g = lambda i: s.seg[(i, 'line')]
    arc_br = s.seg[(1, 'arc')]

    # ================= 後牆 g(0)：清爽天空藍白圓角售票亭風（零 2-1 磁磚黑板！） =================
    p_b = g(0)
    hs_b = [Hole(s.u(p_b, x, -.03), 1.48, .50, 1.54, .42, (2, 2), 'trim') for x in (2.35, 5.15, 7.80)]
    s.wall(p_b, low=('board', .46), high='wall', holes=hs_b, rail='wain', base='capDeep')

    # ================= 右後超大圓弧 corner arc_br：弧形玻璃窗（牆與屋簷一起彎！） =================
    s.wall(arc_br, low=('board', .46), high='wall', holes=[Hole(arc_br.L / 2, arc_br.L * .70, .48, 1.52, .22, (2, 2), 'trim')], rail='wain', base='capDeep')

    # ================= 左右直牆：側牆大掛鐘＋無字路線牌＋圓角透窗 =================
    p_r = g(1)
    s.wall(p_r, low=('board', .46), high='wall', holes=[Hole(s.u(p_r, 10.03, 3.05), 1.38, .48, 1.50, .38, (2, 2), 'trim')], rail='wain', base='capDeep')
    s.solid += hang(p_r, route_dot_board_22(1.06, .52), s.u(p_r, 10.03, 5.00), 1.28, d=.024)

    p_l = g(5)
    s.wall(p_l, low=('board', .46), high='wall', holes=[Hole(s.u(p_l, -.03, 4.35), 1.38, .48, 1.50, .38, (2, 2), 'trim')], rail='wain', base='capDeep')
    s.solid += hang(p_l, station_round_clock_22(), s.u(p_l, -.03, 2.35), 1.34, d=.026)

    # ================= 雙圓角前低矮牆（g(2), (3,'arc'), g(3), (4,'arc'), g(4)） =================
    low_segs = [g(2), s.seg[(3, 'arc')], g(3), s.seg[(4, 'arc')], g(4)]
    for q in low_segs:
        s.wall(q, None, base=False, outer='trim', tall=.26, coping='wain')
    # 前矮牆外側貼天空藍飾條（與圓角小亭連成一體！）
    s.band([g(0), arc_br, p_r, p_l], 1.84, 'wain')
    s.band([g(0), arc_br, p_r, p_l], 1.94, 'trim')
    # 兩側矮柱接點收口（圓柱藍白頂帽）
    for cx_p, cz_p in ((-.10, 6.00), (10.10, 6.00)):
        s.put([*cyl_z('trim', .12, WALL_H - .04, 20, 0, 0, 0, .03), *cyl_z('cloth', .145, .06, 20, 0, 0, WALL_H - .06, .04), *cyl_z('gold', .06, .04, 16, 0, 0, WALL_H, .02)], cx_p, cz_p, 0.0)

    # ================= 兩側壁內白玻璃圓球吊燈（確實以橫臂鎖在側牆！） =================
    for lx, lz, sd in ((.50, 1.85, -1), (.50, 5.15, -1), (9.50, 2.15, 1), (9.50, 5.10, 1)):
        s.put(station_globe_sconce(sd, .30), lx, lz, 1.56)

    # ================= 圓弧工作檯＋白色弧形天空藍飾帶前檯（100% 符合 MAP_22！） =================
    # 後排 row 0：(1..8, 0)
    curved_counter_with_rim(s, [(1, -.025, 0), (9, -.025, 0), (9, 1, .16), (1, 1, .16)], body='cab', top='top', rim='cloth')
    mount_doors(s, [
        (1.5, 1.0 - .034 / T, 0, 'single', .60), (2.5, 1.0 - .034 / T, 0, 'drawers', .60), (3.5, 1.0 - .034 / T, 0, 'double', .60),
        (4.5, 1.0 - .034 / T, 0, 'open', .60), (5.5, 1.0 - .034 / T, 0, 'drawers', .60), (6.5, 1.0 - .034 / T, 0, 'double', .60),
        (7.5, 1.0 - .034 / T, 0, 'open', .60), (8.5, 1.0 - .034 / T, 0, 'single', .60),
    ], panel='cabDoor', frame='cab', accent='tileB', metal='knob')

    # 左右側排
    curved_counter_with_rim(s, [(-.025, 1, 0), (1, 1, .16), (1, 6, .16), (-.025, 6, 0)], body='cab', top='top', rim='cloth')
    curved_counter_with_rim(s, [(9, 1, .16), (10.025, 1, 0), (10.025, 6, 0), (9, 6, .16)], body='cab', top='top', rim='cloth')
    mount_doors(s, [
        (1.0 - .034 / T, 1.5, 90, 'drawers', .58), (1.0 - .034 / T, 2.5, 90, 'double', .58),
        (1.0 - .034 / T, 3.5, 90, 'open', .58), (1.0 - .034 / T, 4.5, 90, 'single', .58), (1.0 - .034 / T, 5.5, 90, 'drawers', .58),
        (9.0 + .034 / T, 1.5, -90, 'single', .58), (9.0 + .034 / T, 2.5, -90, 'double', .58),
        (9.0 + .034 / T, 3.5, -90, 'drawers', .58), (9.0 + .034 / T, 4.5, -90, 'open', .58), (9.0 + .034 / T, 5.5, -90, 'single', .58),
    ], panel='cabDoor', frame='cab', accent='tileB', metal='knob')

    # 中央煎台南側圓弧收尾島 (4..5, 4)
    curved_counter_with_rim(s, [(4, 4, .10), (6, 4, .10), (6, 5, .36), (4, 5, .36)], body='trim', top='top', rim='cloth', slats_slot='wain')
    mount_doors(s, [(4.5, 4.0 + .034 / T, 180, 'double', .58), (5.5, 4.0 + .034 / T, 180, 'drawers', .58)], panel='cabDoor', frame='cab', accent='tileB', metal='knob')

    # 前排白色大圓角弧形檯面（(8,6) T 垃圾桶必須完全留空，在 x=8 收好側板與圓角！）
    O_f = curved_counter_with_rim(s, [(1, 6, .26), (8, 6, .26), (8, 7.02, 0), (1, 7.02, 0)], body='trim', top='top', rim='cloth', slats_slot='trim')
    # 前緣再加一條寬亮天空藍飾帶環繞弧角（上下收進櫃身 +.048 內，外緣凸出 -.012，實心封閉零背面洞！）
    s.solid.append(solid('cloth', O_f, [(.048, TOP - .142, 0, -1), (-.012, TOP - .134, 1, -.1), (-.012, TOP - .068, 1, .1), (.048, TOP - .062, 0, 1)], .03))
    mount_doors(s, [(x + .5, 6.0 + .034 / T, 180, 'double' if x % 2 == 0 else 'drawers', .46 if x in (1, 7) else .58) for x in range(1, 8)], panel='cabDoor', frame='cab', accent='tileB', metal='knob')
    # 出餐口 P (2,6) (3,6) 清爽天空藍白托盤標示框
    for col in (2, 3):
        cx, cy = s.xy(col + .5, 6.50)
        s.solid += [
            *wbox('cloth', .58, .44, .008, cx, cy, TOP + .004, .03),
            *wbox('trim', .52, .38, .010, cx, cy, TOP + .0055, .02),
            *wbox('gold', .44, .042, .011, cx, cy - .12, TOP + .0068, .02),
        ]

    # ================= # 角落擺設（零紙箱、零油桶、零掃把！） =================
    s.put(ticket_holder_stand_22(), .48, .50, .002, 24)
    # 右後大圓角 (9,0)#：圓弧邊矮木質等餐小物墩
    s.put([*cyl_z('trim', .24, .34, 24, 0, 0, 0, .03), *cyl_z('cloth', .25, .042, 24, 0, 0, .34, .03), *cyl_z('gold', .09, .02, 18, 0, 0, .382, .02)], 9.35, .58, .002)

    # ================= 藍白小圓磚地板（無分隔線、無區框！） =================
    draw_penny_mosaic_22(s, -.02, -.02, 10.02, 7.02)

    bus_stop_exterior_22(s)
    s.tiled([' ' * 10 for _ in range(7)], kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


# ==================================================================
# 2-3 一份套餐（10×7，轉角紅磚老店：明顯斜切左後角＋深木框大窗與小卡座木椅＋
# 深淺變化舊紅磚牆＋深木梁＋鑄鐵吊燈＋深色人字拼木地板＋右牆三幅套餐圖含小燈＋
# 左牆大雞蛋掛架＋厚重深木銅腳桿吧檯＋老街石板路／老書店櫥窗／鑄鐵招牌／木桶花台！）
# ==================================================================
MAP_23 = [
    '#1=2=C=4=#',
    '=........3',
    'D..GGG...M',
    '=..GGG...M',
    '=........M',
    'D........3',
    '#==PPP=T=#',
]

PAL_23 = dict(
    wall='#ab5238',         # 暖舊橘紅磚主色（與 2-1/2-2/2-6 完全反差！）
    wallDeep='#7d3522',
    wain='#634029',         # 厚重深胡桃木腰板與吧檯
    wainB='#784f34',
    wainDeep='#3e2617',
    trim='#e7d6ba',         # 復古舊象牙線條與窗格
    trimDeep='#baa482',
    reveal='#c7795e',
    cap='#462c1c',          # 深栗木窗框／樑柱
    capDeep='#2d1b11',
    tile='#805336',         # 深胡桃人字木地板（黑白灰階極具辨識度！）
    tileB='#643d25',        # 更深焦糖胡桃交錯木條
    grout='#3f2617',
    brick='#b4573a',        # 老化橘紅磚塊色 1
    brickB='#913f28',       # 老化深紅磚塊色 2
    brickDeep='#612718',    # 燒焦暗紅磚塊色 3
    mortar='#cab69e',       # 溫灰舊灰縫
    kick='#2b1b12',
    cab='#583823',          # 重實深胡桃木櫃身
    cabDeep='#382214',
    cabDoor='#7c5135',      # 暖褐紅木門板（零粉紅、零藍白！）
    top='#4d301d',          # 厚重深胡桃木吧檯檯面
    topDeep='#311d11',
    wood='#7d5132',
    woodDark='#472b19',
    woodPale='#c49b6c',
    knob='#d8a645',         # 復古亮黃銅（銅腳桿、畫燈、拉手）
    glass='#e8dfc4',        # 老街暖黃透窗玻璃
    glassDeep='#b59f75',
    shine='#fff4cf',
    metal='#b3afa8',
    metalDark='#5e5952',
    iron='#2d2b2a',         # 鑄鐵吊燈／老街掛招／蛋架
    lamp='#33302e',         # 鑄鐵吊燈深鐵罩
    lampDeep='#1e1c1b',
    bulb='#ffda82',         # 溫暖琥珀鎢絲燈光
    gold='#e6b74e',
    crisp='#b87a38',
    ember='#c95a34',
    cloth='#8e3d2f',        # 老店暗酒紅絨布卡座墊
    red='#b84534',
    petalA='#df9f74',
    petalB='#f7e4b2',       # 蛋白／蛋餅奶油黃
    petalC='#9ea3b0',
    water='#7f9ea8',
    waterDeep='#506e78',
    foam='#f5ebd8',
    slate='#332620',        # 深木棕黑底框
    chalk='#f5e8cf',
    rope='#b59268',
    pot='#8a5837',          # 老木桶花台木色
    potDeep='#54331d',
    leaf='#578246',
    leafDark='#345428',
    leafB='#7da35d',
    pave='#8e857a',         # 老街深暖灰石板路
    paveB='#7a7065',
    paveDeep='#574f46',
    road='#5c554e',
    roadDeep='#423c37',
    line='#cfc5b4',
    grass='#6c8549',
    grassDeep='#495d2f',
)

HALL_23 = dict(tileA='#754b30', tileB='#633d25', grout='#3d2415')


def draw_dark_herringbone_23(s):
    """深胡桃木色緊密互鎖人字拼地板（精確裁切進左後大斜切角，無分隔線、無區框！）"""
    zd = .0010
    # 沿左後大斜切角封閉底座多邊形，絕不露出斜切外三角！
    s.solid.append(poly_ccw(s, 'grout', [(1.02, 0.0), (10.0, 0.0), (10.0, 7.0), (0.0, 7.0), (0.0, 1.02)], zd - .0004, .04))
    wx0, wy0 = s.xy(0.0, 7.0)
    wx1, wy1 = s.xy(10.0, 0.0)
    cx0, cy0 = (wx0 + wx1) / 2, (wy0 + wy1) / 2
    w = .25 * T
    c45 = math.sqrt(0.5)
    gap = .005
    span = int((abs(wx1 - wx0) + abs(wy1 - wy0)) / w) + 4
    rng = np.random.default_rng(231)

    def clip_edge(poly, fn_val, hit):
        if not poly:
            return []
        out, prev = [], poly[-1]
        pin = fn_val(prev) >= 0
        for cur in poly:
            cin = fn_val(cur) >= 0
            if cin:
                if not pin:
                    out.append(hit(prev, cur))
                out.append(cur)
            elif pin:
                out.append(hit(prev, cur))
            prev, pin = cur, cin
        return out

    def hit_val(fn, a, b):
        va, vb = fn(a), fn(b)
        t = va / (va - vb) if abs(va - vb) > 1e-9 else 0.0
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    # 左後斜切邊：cell (gx, gz) 滿足 gx + gz >= 1.02
    def champ_val(p):
        gx = p[0] / T + s.W / 2
        gz = s.H / 2 - p[1] / T
        return (gx + gz) - 1.02

    def to_world(u, v):
        return (cx0 + (u - v) * c45, cy0 + (u + v) * c45)

    for j in range(-span, span):
        for i in range(-span, span):
            m = (i + j) % 4
            if m == 0:
                u0, u1 = i * w + gap, (i + 2) * w - gap
                v0, v1 = j * w + gap, (j + 1) * w - gap
                sl = 'tile'
            elif m == 2:
                u0, u1 = i * w + gap, (i + 1) * w - gap
                v0, v1 = j * w + gap, (j + 2) * w - gap
                sl = 'tileB'
            else:
                continue
            raw = [to_world(u0, v0), to_world(u1, v0), to_world(u1, v1), to_world(u0, v1)]
            xs = [q[0] for q in raw]; ys = [q[1] for q in raw]
            if max(xs) < wx0 or min(xs) > wx1 or max(ys) < wy0 or min(ys) > wy1:
                continue
            poly = raw
            for fn in (lambda p: p[0] - wx0, lambda p: wx1 - p[0], lambda p: p[1] - wy0, lambda p: wy1 - p[1], champ_val):
                poly = clip_edge(poly, fn, lambda a, b, f=fn: hit_val(f, a, b))
            if len(poly) >= 3:
                s.solid.append(cap(sl, [(x, y, zd) for x, y in poly], (0, 0, 1), float(rng.uniform(.02, .12))))


def iron_pendant_lamp_23(side_dir=-1, drop=.28):
    """standing（origin 頂端）：鑄鐵吊燈＋彎曲黑鐵牆臂確實鎖在牆上＋琥珀暖燈泡！"""
    return [
        post('iron', (side_dir * .48, 0, drop), (0, 0, drop), .016, .014, 10, k=2, mix=.12),
        *move(cyl_z('iron', .058, .028, 16, 0, 0, 0, .16), rot_y(90 if side_dir > 0 else -90), (side_dir * .48, 0, drop)),
        post('iron', (0, 0, drop), (0, 0, .11), .010, .010, 10, k=2, mix=.12),
        S.lathe('lamp', [(0, .12), (.048, .10), (.115, .04), (.175, -.02), (.162, -.028), (0, .04)], 24, mix=.10),
        S.lathe('knob', [(0, .135), (.038, .125), (.038, .095), (0, .095)], 18, mix=.04),
        S.blob('bulb', (0, 0, -.02), (.052, .052, .048), 12, 8, low=-.2, mix=.0),
    ]


def combo_art_panel_23(kind=0, w=.72, h=.54):
    """flat-on-wall 2-3 右牆三幅大套餐圖（純圖形＋深木框＋上方黃銅畫燈，零文字！）"""
    out = S.framed(w, h, .032, .038, slot='cap', face='trim', mix=.08)
    z = .024
    # 內細黃銅框飾
    out += wbox('knob', w - .10, .010, .006, 0, h / 2 - .052, z + .004, .03)
    out += wbox('knob', w - .10, .010, .006, 0, -h / 2 + .052, z + .004, .03)
    # 畫作底層暖灰褐背景
    out += wbox('slate', w - .12, h - .12, .006, 0, 0, z + .002, .04)
    if kind == 0:
        # 套餐 1：蛋餅＋奶茶
        out.append(S.dot('foam', (-.10, -.01), .138, z + .010, 24, .02))
        out += wbox('petalB', .145, .062, .016, -.10, -.035, z + .016, .04)
        out += wbox('crisp', .022, .062, .018, -.035, -.035, z + .018, .06)
        out += wbox('gold', .135, .054, .016, -.10, .038, z + .016, .04)
        out += wbox('petalA', .098, .165, .016, .16, -.02, z + .015, .04)
        out += wbox('foam', .112, .026, .018, .16, .07, z + .016, .02)
        out.append(S.line('knob', [(.16, .085), (.195, .155)], .014, z + .018, .0))
    elif kind == 1:
        # 套餐 2：雙片焦香蘿蔔糕特寫盤
        out.append(S.dot('foam', (0, -.01), .165, z + .010, 24, .02))
        out.append(S.dot('cloth', (0, -.01), .136, z + .012, 24, .04))
        out.append(S.dot('foam', (0, -.01), .122, z + .014, 24, .0))
        out += wbox('petalB', .11, .085, .018, -.045, -.028, z + .018, .04)
        out += wbox('crisp', .11, .020, .020, -.045, .012, z + .020, .06)
        out += wbox('petalB', .105, .082, .018, .055, .025, z + .018, .04)
        out += wbox('crisp', .105, .020, .020, .055, .062, z + .020, .06)
        out.append(S.dot('leaf', (-.08, .08), .028, z + .018, 10, .04))
    else:
        # 套餐 3：蘿蔔糕＋奶茶組合
        out.append(S.dot('foam', (-.105, -.01), .132, z + .010, 24, .02))
        out += wbox('petalB', .115, .082, .016, -.105, -.01, z + .016, .04)
        out += wbox('crisp', .115, .018, .018, -.105, .028, z + .018, .06)
        out += wbox('red', .042, .042, .018, -.105, -.08, z + .018, .04)
        out += wbox('petalA', .098, .165, .016, .16, -.02, z + .015, .04)
        out += wbox('foam', .112, .026, .018, .16, .07, z + .016, .02)
        out.append(S.line('knob', [(.16, .085), (.195, .155)], .014, z + .018, .0))
    # 上方專屬黃銅小畫燈！
    out += wbox('knob', .09, .022, .022, 0, h / 2 + .03, .018, .04)
    out.append(post('knob', (0, h / 2 + .03, .028), (0, h / 2 + .015, .115), .010, .010, 8, k=2))
    out += wbox('knob', .30, .040, .044, 0, h / 2 + .01, .125, .04)
    out += wbox('bulb', .26, .024, .016, 0, h / 2 - .008, .125, .0)
    return out


def egg_basket_wall_rack_23(w=.96, h=.64):
    """flat-on-wall 2-3 左牆巨型復古雞蛋掛架（裝飾雕塑！雙層鑄鐵格架＋溫潤白棕大雞蛋排！）"""
    out = [
        # 深木背板與上下橫樑
        *wbox('cap', w, h, .026, 0, 0, .013, .12),
        *wbox('knob', w - .08, h - .08, .008, 0, 0, .028, .04),
        *wbox('capDeep', w + .04, .055, .048, 0, h / 2 - .02, .024, .16),
        *wbox('capDeep', w + .04, .055, .048, 0, -h / 2 + .02, .024, .16),
    ]
    # 兩層大型鑄鐵籃框＋一排排立體大雞蛋（一看就是老店牆上巨型主題裝飾！）
    for r_idx, ry in enumerate((.11, -.13)):
        out += wbox('iron', w - .12, .030, .145, 0, ry - .045, .095, .18)
        out += wbox('iron', w - .12, .020, .018, 0, ry + .025, .162, .16)
        for sx in (-1, 1):
            out += wbox('iron', .022, .095, .145, sx * (w / 2 - .07), ry, .095, .18)
        # 垂直鐵線格欄
        for xi in range(6):
            xx = -(w / 2 - .12) + xi * ((w - .24) / 5)
            out += wbox('iron', .012, .085, .014, xx, ry, .164, .16)
        # 整齊暖白／淺褐大雞蛋（尺寸放大、懸於牆面，明顯非可拿食材！）
        n_eggs = 6
        for ei in range(n_eggs):
            ex = -(w / 2 - .17) + ei * ((w - .34) / (n_eggs - 1))
            col = 'foam' if (ei + r_idx) % 2 == 0 else 'petalA'
            out.append(S.blob(col, (ex, ry + .018, .098), (.052, .064, .050), 14, 10, low=-.3, mix=.03))
    return out


def barrel_planter_23(seed=1):
    """standing 2-3 老街木桶花台（替代盆栽！橡木桶＋鐵箍＋圓潤矮花灌叢）"""
    out = [
        S.lathe('pot', [(0, .44), (.25, .44), (.285, .24), (.23, .01), (0, .01)], 24, mix=.10),
        S.lathe('iron', [(0, .38), (.278, .38), (.284, .34), (0, .34)], 24, mix=.18),
        S.lathe('iron', [(0, .14), (.272, .14), (.262, .10), (0, .10)], 24, mix=.18),
        S.dot('woodDark', (0, 0), .225, .442, 20, .20),
    ]
    rr = np.random.default_rng(seed + 230)
    for i in range(6):
        a = i * math.tau / 6 + seed * .3
        bx, by = math.cos(a) * .11, math.sin(a) * .11
        out.append(S.blob(('leafDark', 'leaf', 'leafB')[i % 3], (bx, by, .52 + (i % 2) * .04), (.12, .12, .095), 12, 8, low=-.4, mix=.06))
        out.append(S.blob(('petalB', 'red', 'foam')[i % 3], (bx * 1.15, by * 1.15, .61 + (i % 2) * .04), (.046, .046, .036), 10, 8, low=-.3, mix=.02))
    return out


def old_bookstore_window_23():
    """standing 2-3 左外側老街書店櫥窗牆面（暖木框展示窗＋小書本群＋鑄鐵掛招！）"""
    out = [
        # 老紅磚鄰街立面（高 1.8m）＋屋簷層與凹凸紅瓦屋頂，不再是大片素深色塊！
        *wbox_b('brickB', .46, 2.35, 1.82, -.23, 0, .91, .10),
        *wbox('cap', .56, 2.48, .10, -.23, 0, 1.83, .12),
        *wbox('brick', .62, 2.52, .06, -.20, 0, 1.91, .08),
        # 紅陶瓦楞＋側緣收邊
        *[p for k in range(7) for p in wbox('brickB' if k % 2 == 0 else 'brick', .58, .31, .055, -.20, -.96 + k * .32, 1.96, .06)],
        *wbox('trim', .06, 2.54, .06, .10, 0, 1.86, .06),
        # 深胡桃木櫥窗框
        *wbox('cap', .14, 1.76, .98, .03, 0, .86, .12),
        *wbox('glass', .08, 1.56, .80, .06, 0, .86, .0),
        # 暖色書本陳列層（純色書脊塊，無文字！）
        *wbox('wood', .12, 1.50, .04, .05, 0, .58, .06),
        *wbox('wood', .12, 1.50, .04, .05, 0, .92, .06),
    ]
    cols = ('red', 'cloth', 'gold', 'leafDark', 'petalA')
    for row_z in (.68, 1.02):
        for i in range(9):
            by = -.62 + i * .155
            bh = .16 + (i % 3) * .025
            out += wbox(cols[(i + int(row_z * 10)) % 5], .09, .095, bh, .07, by, row_z + bh / 2 - .08, .06)
    # 往街道伸出的鑄鐵彎臂老招牌（純圓徽＋小書本圖樣，零文字！）
    out += [
        post('iron', (.02, .95, 1.52), (.56, .95, 1.52), .018, .016, 10, k=2),
        post('iron', (.02, .95, 1.32), (.38, .95, 1.52), .012, .012, 8, k=2),
        *move(cyl_z('iron', .20, .038, 22, 0, 0, -.019, .14), rot_x(90), (.40, .95, 1.24)),
        *move(cyl_z('knob', .16, .046, 22, 0, 0, -.023, .04), rot_x(90), (.40, .95, 1.24)),
        *wbox('cloth', .16, .056, .12, .40, .95, 1.24, .04),
    ]
    return out


def old_street_exterior_23(s):
    """2-3 老街群組：不規則深灰石板路＋左外側老書店櫥窗與鑄鐵招牌＋左右木桶花台＋右側木百葉老宅窗＋老木箱疊放！"""
    z = -.009
    s.out.append(ground(s, 'paveDeep', [(-8, -7), (20, -7), (20, 14), (-8, 14)], z - .006, mix=.05))
    # 整齊柔和的暖灰老街石板路（相近色階、大小統一、無迷彩雜斑、無分隔線！）
    rng = np.random.default_rng(235)
    for row in range(18):
        gz = -2.2 + row * .70
        off = .42 if row % 2 else 0.0
        for col in range(22):
            gx = -3.8 + col * .84 + off
            if 0.3 < gx < 9.7 and 0.3 < gz < 6.7:
                continue
            px, py = s.xy(gx, gz)
            sl = 'pave' if (row + col) % 3 != 0 else 'paveB'
            s.out += wbox(sl, .79, .65, .010, px, py, z + .001, float(rng.uniform(.01, .04)))

    # 左外側老書店櫥窗＋鑄鐵掛招（拉前並微開巷距，招牌探出 667×325 清楚看見老街韻味！）
    s.put(old_bookstore_window_23(), -1.52, 4.15, z, 0, 'out')
    # 右外側老街裁縫店／木百葉窗立面（加淺屋簷與紅陶屋瓦，不再是大片深黑頂！）
    s.out += move([
        *wbox_b('cap', .46, 2.50, 1.72, .23, 0, .86, .12),
        *wbox('trim', .56, 2.60, .08, .20, 0, 1.74, .06),
        *wbox('cloth', .62, 2.64, .05, .18, 0, 1.80, .08),
        *[p for k in range(8) for p in wbox('brick' if k % 2 == 0 else 'brickB', .58, .28, .055, .18, -1.08 + k * .31, 1.85, .05)],
        *wbox('trim', .10, 1.48, .88, -.03, 0, .88, .06),
        *wbox('glass', .08, 1.28, .72, -.05, 0, .88, .0),
        *wbox('cloth', .10, .30, .92, -.06, -.86, .88, .08),
        *wbox('cloth', .10, .30, .92, -.06, .86, .88, .08),
    ], np.eye(3), (*s.xy(11.48, 3.85), z))

    # 兩側成組木桶花台（不用 2-1/2-2/2-6 的陶盆植物！）
    s.put(barrel_planter_23(1), -.82, 6.22, z, 15, 'out')
    s.put(barrel_planter_23(2), 10.78, 6.18, z, -20, 'out')
    # 老街左側一對矮鑄鐵防撞柱＋右側低矮復古運貨木箱組
    for bx, bz in ((-.95, 1.85), (10.75, 1.75)):
        px, py = s.xy(bx, bz)
        s.out += cyl_z('iron', .072, .44, 16, px, py, z, .16)
        s.out += cyl_z('knob', .084, .052, 16, px, py, z + .44, .04)
    s.put([
        *wbox('woodDark', .46, .46, .34, 0, 0, .17, .12),
        *wbox('wood', .40, .40, .28, .06, -.08, .48, .08),
        *wbox('iron', .48, .04, .04, 0, -.23, .28, .18),
    ], 10.72, 2.25, z, 18, 'out')


def shop_2_3_v2():
    """2-3 一份套餐 v2（10×7）：左後大斜切紅磚老店！"""
    pts = [
        (1.04, -.03, 0),       # 0: back wall (starts after dramatic chamfer!)
        (10.03, -.03, 0),      # 1: right wall
        (10.03, 6.00, 0),      # 2: right front low corner
        (10.03, 7.03, 0),      # 3: front wall
        (-.03, 7.03, 0),       # 4: left front low corner
        (-.03, 6.00, 0),       # 5: left wall straight
        (-.03, 1.04, 0),       # 6: HUGE chamfered back-left diagonal wall!
    ]
    s = Shop(
        '2-3', VENUE, MAP_23, pts,
        lambda x, z: np.full(np.shape(z), WALL_H + .04),
        None,
        dict(plates=[[3, 6], [4, 6], [5, 6]], wash=None, washed=None),
        PAL_23,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_23
    g = lambda i: s.seg[(i, 'line')]

    # ================= 左後大斜切角牆 g(6)：深木框透光大窗＋下方卡座軟墊木椅！ =================
    p_ch = g(6)
    s.wall(p_ch, low=None, tile=('brick', .0, WALL_H + .04), high='wall', holes=[Hole(p_ch.L / 2, p_ch.L * .64, .56, 1.56, .20, (2, 2), 'cap')], rail='cap', base='capDeep')
    # 內側卡座小木椅（緊貼斜切牆下緣，暗酒紅軟墊＋深胡桃木座框！）
    s.solid += hang(p_ch, [
        *wbox('cap', .92, .26, .28, 0, .13, .14, .12),
        *wbox('cloth', .86, .08, .32, 0, .30, .16, .08),
        *wbox('cloth', .86, .24, .08, 0, .42, .05, .10),
        *wbox('knob', .90, .026, .026, 0, .54, .08, .04),
    ], p_ch.L / 2, .002, d=.02)

    # ================= 後牆 g(0)：舊紅磚牆＋深木橫樑＋雙格透光復古拱窗 =================
    p_b = g(0)
    hs_b = [Hole(s.u(p_b, x, -.03), 1.44, .52, 1.56, .34, (3, 2), 'cap') for x in (3.25, 7.25)]
    s.wall(p_b, low=None, tile=('brick', .0, WALL_H + .04), high='wall', holes=hs_b, rail='cap', base='capDeep')

    # ================= 右牆 g(1)：三幅大型套餐圖＋專屬黃銅畫燈（667×325 清晰醒目！） =================
    p_r = g(1)
    s.wall(p_r, low=None, tile=('brick', .0, WALL_H + .04), high='wall', holes=[], rail='cap', base='capDeep')
    for idx, zr in enumerate((1.90, 3.55, 5.20)):
        s.solid += hang(p_r, combo_art_panel_23(idx, .84, .58), s.u(p_r, 10.03, zr), 1.32, d=.022)
    # 右牆深色直木樑柱分格
    for zr in (1.05, 2.72, 4.38, 6.00):
        s.solid += hang(p_r, wbox_b('capDeep', .12, WALL_H, .09, 0, 0, .045, .14), s.u(p_r, 10.03, zr), WALL_H / 2)

    # ================= 左牆 g(5)：大型復古雞蛋掛架＋透光小拱窗！ =================
    p_l = g(5)
    s.wall(p_l, low=None, tile=('brick', .0, WALL_H + .04), high='wall', holes=[Hole(s.u(p_l, -.03, 4.78), 1.12, .56, 1.52, .26, (2, 2), 'cap')], rail='cap', base='capDeep')
    s.solid += hang(p_l, egg_basket_wall_rack_23(1.04, .64), s.u(p_l, -.03, 2.65), 1.30, d=.022)
    for zl in (1.42, 3.85):
        s.solid += hang(p_l, wbox_b('capDeep', .12, WALL_H, .09, 0, 0, .045, .14), s.u(p_l, -.03, zl), WALL_H / 2)

    # ================= 前排低矮舊紅磚矮牆 =================
    for q in (g(2), g(3), g(4)):
        s.wall(q, None, base=False, outer='brick', tall=.26, coping='cap')
    s.clad([g(2), g(3), g(4)], .0, .24, 'brick', seed=23, slot='mortar')
    # 上緣深木樑壓條
    s.band([g(0), p_r, p_l, p_ch], 1.94, 'cap')
    # 深木轉角柱＋黃銅帽釘
    for cx_p, cz_p in ((-.10, 6.00), (10.10, 6.00), (1.04, -.10), (-.10, 1.04)):
        s.put([*wbox('capDeep', .20, .20, WALL_H + .06, 0, 0, (WALL_H + .06) / 2, .14), *wbox('knob', .23, .23, .04, 0, 0, WALL_H + .02, .04)], cx_p, cz_p, 0.0)

    # ================= 兩側壁內鑄鐵吊燈（確實以鐵臂鎖牆！） =================
    for lx, lz, sd in ((.50, 1.90, -1), (.50, 5.20, -1), (9.50, 2.00, 1), (9.50, 5.10, 1)):
        s.put(iron_pendant_lamp_23(sd, .28), lx, lz, 1.54)

    # ================= 厚重深胡桃木吧檯＋銅腳桿（100% 符合 MAP_23！） =================
    # 後排 row 0：(1..8, 0)
    curved_counter_with_rim(s, [(1, -.025, 0), (9, -.025, 0), (9, 1, .14), (1, 1, .14)], body='cab', top='top', rim='knob')
    mount_doors(s, [
        (1.5, 1.0 - .034 / T, 0, 'drawers', .60), (2.5, 1.0 - .034 / T, 0, 'double', .60), (3.5, 1.0 - .034 / T, 0, 'single', .60),
        (4.5, 1.0 - .034 / T, 0, 'open', .60), (5.5, 1.0 - .034 / T, 0, 'double', .60), (6.5, 1.0 - .034 / T, 0, 'drawers', .60),
        (7.5, 1.0 - .034 / T, 0, 'single', .60), (8.5, 1.0 - .034 / T, 0, 'open', .60),
    ], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')

    # 左右側排
    curved_counter_with_rim(s, [(-.025, 1, 0), (1, 1, .14), (1, 6, .14), (-.025, 6, 0)], body='cab', top='top', rim='knob')
    curved_counter_with_rim(s, [(9, 1, .14), (10.025, 1, 0), (10.025, 6, 0), (9, 6, .14)], body='cab', top='top', rim='knob')
    mount_doors(s, [
        (1.0 - .034 / T, 1.5, 90, 'double', .58), (1.0 - .034 / T, 2.5, 90, 'single', .58),
        (1.0 - .034 / T, 3.5, 90, 'drawers', .58), (1.0 - .034 / T, 4.5, 90, 'open', .58), (1.0 - .034 / T, 5.5, 90, 'single', .58),
        (9.0 + .034 / T, 1.5, -90, 'single', .58), (9.0 + .034 / T, 2.5, -90, 'drawers', .58),
        (9.0 + .034 / T, 3.5, -90, 'double', .58), (9.0 + .034 / T, 4.5, -90, 'single', .58), (9.0 + .034 / T, 5.5, -90, 'drawers', .58),
    ], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')

    # 前排厚重深木凹凸吧檯（(7,6) T 垃圾桶必須完全留空，兩側各自收側板與圓角！）
    curved_counter_with_rim(s, [(1, 6, .18), (7, 6, .18), (7, 7.02, 0), (1, 7.02, 0)], body='wain', top='top', rim='knob', slats_slot='wain')
    curved_counter_with_rim(s, [(8, 6, .18), (9, 6, .18), (9, 7.02, 0), (8, 7.02, 0)], body='wain', top='top', rim='knob', slats_slot='wain')
    mount_doors(s, [(x + .5, 6.0 + .034 / T, 180, 'double' if x % 2 == 0 else 'drawers', .46 if x in (1, 6, 8) else .58) for x in (1, 2, 3, 4, 5, 6, 8)], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')
    # 銅腳桿（裝在前紅磚吧檯外側 z=7.26, h=0.20，避開俯視壓頂遮擋，整排黃銅橫桿閃亮清楚！）
    px0, py_r = s.xy(1.18, 7.26)
    px1, _ = s.xy(8.82, 7.26)
    s.out.append(post('knob', (px0, py_r, .20), (px1, py_r, .20), .028, .028, 16, k=2, mix=.03))
    for bx_r in (1.5, 3.25, 5.0, 6.75, 8.5):
        bpx, bpy = s.xy(bx_r, 7.26)
        _, bpy_in = s.xy(bx_r, 7.03)
        s.out.append(post('knob', (bpx, bpy_in, .20), (bpx, bpy, .20), .018, .018, 10, k=2, mix=.04))
        s.out.append(post('knob', (bpx, bpy, .002), (bpx, bpy, .20), .018, .018, 10, k=2, mix=.04))
    # 出餐口 P (3,6) (4,6) (5,6) 黃銅細框＋象牙暖托盤區
    for col in (3, 4, 5):
        cx, cy = s.xy(col + .5, 6.50)
        s.solid += [
            *wbox('knob', .58, .44, .008, cx, cy, TOP + .004, .03),
            *wbox('trim', .52, .38, .010, cx, cy, TOP + .0055, .02),
            *wbox('cloth', .44, .042, .011, cx, cy - .12, TOP + .0068, .04),
        ]

    # ================= # 角落擺設（老店專屬：零紙箱油桶掃把，嚴守每間 <= 1 盆植物！） =================
    # 右後角落 (9,0)#：復古深木銅箍茶葉桶立架（非植物、非食材）
    s.put([
        *cyl_z('cap', .22, .30, 22, 0, 0, 0, .14),
        *cyl_z('knob', .235, .028, 22, 0, 0, .28, .04),
        S.lathe('cloth', [(0, .58), (.13, .58), (.155, .44), (.13, .31), (0, .31)], 22, mix=.08),
        S.lathe('knob', [(0, .615), (.138, .615), (.138, .578), (0, .578)], 22, mix=.04),
        S.blob('knob', (0, 0, .64), (.030, .030, .028), 10, 8, low=-.2, mix=.02),
    ], 9.48, .52, .002, 20)
    # 右前／左前角落：鑄鐵復古傘筒與矮木板凳
    s.put([*cyl_z('iron', .14, .38, 20, 0, 0, 0, .18), *cyl_z('knob', .15, .022, 20, 0, 0, .36, .04), post('woodDark', (-.04, 0, .32), (-.08, .03, .56), .014, .012, 8, k=2)], .52, 6.46, .002)
    s.put([*wbox('cap', .36, .28, .28, 0, 0, .14, .12), *wbox('wood', .42, .34, .04, 0, 0, .30, .06)], 9.46, 6.48, .002, 12)

    # ================= 深色胡桃木人字拼地板（無分隔線、無區框！） =================
    draw_dark_herringbone_23(s)

    old_street_exterior_23(s)
    s.tiled([' ' * 10 for _ in range(7)], kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


# ==================================================================
# 2-4 騎樓店面（10×8，前後兩截等高騎樓店面：前半灰色洗石子地＋兩根大方柱＋橫梁託臂＋
# 左右綠白條紋遮陽棚伸進畫面；後半淺薄荷綠磁磚牆＋暖色燈光；
# 中間煎台改推車攤台造形（輪子＋把手＋不鏽鋼護欄掛鉤）；前檯不鏽鋼＋深綠帆布圍裙；
# 店外左側腳踏車架排＋台灣經典綠郵筒；右側報紙架＋隔壁繽紛小花店！）
# ==================================================================
MAP_24 = [
    '#3=MMG4C=#',
    '=........C',
    '1........2',
    '=........=',
    '#.=GG=G=.#',
    'D........D',
    '=........=',
    '#=PP=TPP=#',
]

PAL_24 = dict(
    wall='#d8ece0',         # 後半室內清爽淺薄荷綠粉刷牆
    wallDeep='#a6c9b5',
    wain='#2f7553',         # 騎樓主角森綠帆布圍裙／柱頭／遮陽棚
    wainB='#428f6a',
    wainDeep='#1e4e37',
    trim='#f5f3ea',         # 奶油米白柱體與遮陽棚白條
    trimDeep='#cbc7b8',
    reveal='#e2eee7',
    cap='#465258',          # 洗石子深灰鋼壓頂
    capDeep='#2c353a',
    tile='#e1f0e6',         # 淺薄荷綠內牆磁磚與室內地磚
    tileB='#c2decb',        # 較深嫩綠磁磚
    grout='#9cb8a5',
    brick='#8f9599',        # 騎樓方柱洗石子灰基座
    brickB='#7d8387',
    brickDeep='#585d61',
    mortar='#d0d4d6',
    kick='#31373a',
    cab='#4e8268',          # 室內沉穩灰綠櫃體
    cabDeep='#325946',
    cabDoor='#e9efe9',      # 淺白綠門板
    top='#cbd2d6',          # 前檯與推車拉絲不鏽鋼檯面！
    topDeep='#8d969c',
    wood='#b0895c',         # 溫潤攤台扶手／花架木板
    woodDark='#735434',
    woodPale='#e0cca8',
    knob='#e3b84f',         # 圍裙銅眼扣＋暖燈飾邊
    glass='#d2ebe8',
    glassDeep='#96bfb9',
    shine='#f7fcff',
    metal='#d2d9dd',        # 刷紋不鏽鋼主角金屬
    metalDark='#6c767d',
    iron='#303538',         # 推車黑輪／腳踏車架
    lamp='#e3a948',         # 室內暖橘金燈罩
    lampDeep='#a87320',
    bulb='#ffea9c',
    gold='#efc14f',
    crisp='#c28740',
    ember='#db6b42',
    cloth='#2b734e',        # 深森林綠帆布圍裙與郵筒
    red='#d45548',          # 隔壁花店鮮花與腳踏車跳色
    petalA='#f0a6a6',       # 花店粉玫瑰
    petalB='#f9e38c',       # 花店向日葵黃
    petalC='#a898d4',       # 花店薰衣草紫
    water='#8bb9c4',
    waterDeep='#568996',
    foam='#f8f7f2',
    slate='#2e3836',
    chalk='#f3f2ea',
    rope='#d1be9a',
    pot='#c27d58',          # 花店花桶赤陶
    potDeep='#8a5033',
    leaf='#57914c',
    leafDark='#335e2c',
    leafB='#83b36a',
    pave='#9ea4a8',         # 前半騎樓灰色洗石子主色（黑白與後方薄荷白明顯區分！）
    paveB='#8c9397',
    paveDeep='#696f73',
    road='#575c61',         # 外街柏油路邊緣
    roadDeep='#404549',
    line='#e8eaec',
    grass='#729c57',
    grassDeep='#4f7339',
)

HALL_24 = dict(tileA='#dcebe0', tileB='#c7decb', grout='#9fb8a6')


def draw_split_floor_24(s):
    """等高雙質感地板（絕無 floor_edge 分隔線、無框邊！）：
    後半 0..4 為溫柔淺薄荷奶油大磚；前半 4..8 為灰色洗石子斑點石地！"""
    zd = .0010
    # 後半室內（0..4）：淺薄荷奶油拼磚
    p0, p1 = s.xy(0.0, 4.0), s.xy(10.0, 0.0)
    s.solid.append(S.quad('grout', [(p0[0], p0[1], zd - .0004), (p1[0], p0[1], zd - .0004), (p1[0], p1[1], zd - .0004), (p0[0], p1[1], zd - .0004)], (0, 0, 1), .02))
    rng = np.random.default_rng(241)
    for row in range(8):
        for col in range(20):
            ax, ay = s.xy(col * .5 + .01, (row + 1) * .5 - .01)
            bx, by = s.xy((col + 1) * .5 - .01, row * .5 + .01)
            sl = 'tile' if (row + col) % 2 == 0 else 'tileB'
            s.solid.append(S.quad(sl, [(ax, ay, zd), (bx, ay, zd), (bx, by, zd), (ax, by, zd)], (0, 0, 1), float(rng.uniform(0, .06))))
    # 前半騎樓（4..8）：等高灰色洗石子地＋細緻密集天然碎石顆粒（絕非大圓點 confetti、無分隔線！）
    q0, q1 = s.xy(0.0, 8.0), s.xy(10.0, 4.0)
    s.solid.append(S.quad('pave', [(q0[0], q0[1], zd), (q1[0], q0[1], zd), (q1[0], q1[1], zd), (q0[0], q1[1], zd)], (0, 0, 1), .05))
    for i in range(Q(420, 180)):
        gx, gz = float(rng.uniform(.06, 9.94)), float(rng.uniform(4.06, 7.94))
        px, py = s.xy(gx, gz)
        r = float(rng.uniform(.011, .024))
        sl = ('paveB', 'paveDeep', 'mortar')[int(rng.integers(0, 3))]
        s.solid.append(S.dot(sl, (px, py), r, zd + .0006, Q(6, 5), float(rng.uniform(0, .10))))


def striped_arcade_awning_24(width_y=2.85, reach_x=1.45, drop_z=.38, stripe_a='cloth', stripe_b='trim', side=1):
    """standing 騎樓綠白條紋遮陽棚（每條以 6 面封閉斜面稜柱打造，零背面洞！）"""
    out = []
    n_s = 8
    sy_step = width_y / n_s
    z_hi, z_lo = 1.88, 1.88 - drop_z
    th = .044
    x0, x1 = (0.0, reach_x) if side > 0 else (-reach_x, 0.0)
    z0, z1 = (z_hi, z_lo) if side > 0 else (z_lo, z_hi)
    for i in range(n_s):
        y0 = -width_y / 2 + i * sy_step
        y1 = y0 + sy_step
        sl = stripe_a if i % 2 == 0 else stripe_b
        # 頂面 (+z)、底面 (-z)、-y 側面、+y 側面、x0 內/外側面、x1 內/外側面（全 CCW 向外！）
        out += [
            S.quad(sl, [(x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0)], (0, 0, 1), .04),
            S.quad('trimDeep', [(x0, y1, z0 - th), (x1, y1, z1 - th), (x1, y0, z1 - th), (x0, y0, z0 - th)], (0, 0, -1), .16),
            S.quad(sl, [(x0, y0, z0 - th), (x1, y0, z1 - th), (x1, y0, z1), (x0, y0, z0)], (0, -1, 0), .08),
            S.quad(sl, [(x1, y1, z1 - th), (x0, y1, z0 - th), (x0, y1, z0), (x1, y1, z1)], (0, 1, 0), .08),
            S.quad(sl, [(x0, y1, z0 - th), (x0, y0, z0 - th), (x0, y0, z0), (x0, y1, z0)], (-1, 0, 0), .10),
            S.quad(sl, [(x1, y0, z1 - th), (x1, y1, z1 - th), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), .10),
        ]
        # 下垂荷葉扇形裙邊（實心長方板封閉六面）
        xd = side * reach_x - side * .012
        out += wbox_b(sl, .024, sy_step, .14, xd, (y0 + y1) / 2, z_lo - .08, .06)
    # 兩支深鐵斜撐壁支架＋外側細支柱落地，絕不浮空！
    for yy in (-width_y / 2 + .08, width_y / 2 - .08):
        out.append(post('iron', (0.0, yy, z_hi - .55), (side * (reach_x - .08), yy, z_lo - .04), .018, .016, 10, k=2))
        out.append(post('iron', (side * (reach_x - .06), yy, .0), (side * (reach_x - .06), yy, z_lo - .04), .022, .020, 10, k=2))
    return out


def arcade_pillar_24(h=1.96):
    """standing 騎樓大方柱（洗石子基座＋米白綠凹槽柱身＋深綠柱帽＋向上橫梁託臂，零 HOLES！）"""
    return [
        *wbox_b('paveDeep', .38, .38, .08, 0, 0, .04, .18),
        *wbox_b('brick', .34, .34, .44, 0, 0, .28, .12),
        *wbox('cap', .36, .36, .04, 0, 0, .51, .14),
        *wbox_b('trim', .30, .30, h - .60, 0, 0, .53 + (h - .60) / 2, .05),
        *wbox('wain', .32, .16, h - .78, 0, 0, .53 + (h - .60) / 2, .08),
        *wbox('wain', .16, .32, h - .78, 0, 0, .53 + (h - .60) / 2, .08),
        *wbox('cap', .38, .38, .09, 0, 0, h - .02, .14),
        *wbox('knob', .40, .40, .03, 0, 0, h + .04, .03),
    ]


def pushcart_trim_24(s, xa, xb, z0=4.0, z1=5.0, left_handle=False, right_handle=False):
    """中間攤車造形細節：輪子＋不鏽鋼護欄＋掛鉤＋貼齊邊緣把手，嚴格收進檯面 3.4cm 內縮裡零擋走道！"""
    p_y = s.xy(0, z1)[1] + .026
    for wx in (xa + .26, xb - .26):
        px, _ = s.xy(wx, z1)
        s.solid += move([
            *cyl_z('iron', .092, .034, 20, 0, 0, -.017, .20),
            *cyl_z('metal', .046, .042, 16, 0, 0, -.021, .05),
        ], rot_x(90), (px, p_y, .092))
    # 攤車前側細不鏽鋼掛物橫桿＋小掛鉤（收進 3.4cm overhang 內！）
    p0x, _ = s.xy(xa + .18, z1)
    p1x, _ = s.xy(xb - .18, z1)
    s.solid.append(post('metal', (p0x, p_y - .010, .34), (p1x, p_y - .010, .34), .009, .009, 10, k=2))
    for hx in np.linspace(xa + .34, xb - .34, 3):
        hpx, _ = s.xy(float(hx), z1)
        s.solid.append(post('knob', (hpx, p_y - .010, .34), (hpx, p_y - .014, .26), .007, .006, 8, k=2))
    # 貼邊木質推車把手（完全收進格子邊界內，不突出到 (1,4)/(8,4) 走道！）
    if left_handle:
        hx, _ = s.xy(xa, (z0 + z1) / 2)
        _, hy0 = s.xy(xa, z0 + .24); _, hy1 = s.xy(xa, z1 - .24)
        s.solid.append(post('wood', (hx + .018, hy0, .43), (hx + .018, hy1, .43), .016, .016, 12, k=2, mix=.06))
        s.solid.append(post('metal', (hx + .046, hy0, .43), (hx + .018, hy0, .43), .010, .010, 8, k=2))
        s.solid.append(post('metal', (hx + .046, hy1, .43), (hx + .018, hy1, .43), .010, .010, 8, k=2))
    if right_handle:
        hx, _ = s.xy(xb, (z0 + z1) / 2)
        _, hy0 = s.xy(xb, z0 + .24); _, hy1 = s.xy(xb, z1 - .24)
        s.solid.append(post('wood', (hx - .018, hy0, .43), (hx - .018, hy1, .43), .016, .016, 12, k=2, mix=.06))
        s.solid.append(post('metal', (hx - .046, hy0, .43), (hx - .018, hy0, .43), .010, .010, 8, k=2))
        s.solid.append(post('metal', (hx - .046, hy1, .43), (hx - .018, hy1, .43), .010, .010, 8, k=2))


def bicycle_24(frame_col='red'):
    """standing 2-4 停在騎樓外的復古單車（24 邊圓輪＋車架＋手把＋座墊！）"""
    out = []
    for wx in (-.34, .34):
        out += move([
            *cyl_z('iron', .24, .038, 24, 0, 0, -.019, .22),
            *cyl_z('trim', .20, .042, 24, 0, 0, -.021, .02),
            *cyl_z('iron', .17, .046, 20, 0, 0, -.023, .16),
            *cyl_z('metal', .035, .052, 12, 0, 0, -.026, .04),
        ], rot_x(90), (wx, 0, .24))
    out += [
        post(frame_col, (-.34, 0, .24), (-.08, 0, .54), .016, .016, 8, k=2),
        post(frame_col, (-.08, 0, .54), (.24, 0, .52), .016, .016, 8, k=2),
        post(frame_col, (-.08, 0, .54), (-.02, 0, .25), .016, .016, 8, k=2),
        post(frame_col, (-.02, 0, .25), (.24, 0, .52), .016, .016, 8, k=2),
        post(frame_col, (.34, 0, .24), (.22, 0, .64), .015, .015, 8, k=2),
        post('iron', (.22, -.16, .64), (.22, .16, .64), .014, .014, 8, k=2),
        *wbox('woodDark', .16, .10, .038, -.09, 0, .58, .12),
    ]
    return out


def bike_rack_row_24():
    """standing 2-4 左側整排腳踏車架＋兩台不同顏色單車（紅＋黃綠）"""
    out = [*wbox('metalDark', .10, 1.56, .04, 0, 0, .02, .16)]
    for by in (-.55, 0.0, .55):
        out += [
            post('metal', (-.16, by, .04), (-.16, by, .34), .014, .014, 8, k=2),
            post('metal', (.16, by, .04), (.16, by, .34), .014, .014, 8, k=2),
            post('metal', (-.16, by, .34), (.16, by, .34), .014, .014, 8, k=2),
        ]
    out += move(bicycle_24('red'), turn(math.radians(90)), (0, -.36, 0))
    out += move(bicycle_24('gold'), turn(math.radians(90)), (0, .38, 0))
    return out


def tw_mailbox_24():
    """standing 2-4 台灣經典雙槽綠郵筒（造型圓頂，零文字！）"""
    return [
        *wbox_b('capDeep', .38, .28, .08, 0, 0, .04, .18),
        *wbox_b('cloth', .32, .22, .86, 0, 0, .50, .06),
        # 雙圓拱郵筒頂
        *move(cyl_z('cloth', .11, .32, 18, 0, 0, -.16, .06), rot_y(90), (0, 0, .93)),
        # 黑色雙投信口＋金色飾框
        *wbox('knob', .11, .024, .042, -.07, -.116, .76, .02),
        *wbox('capDeep', .09, .028, .020, -.07, -.118, .76, .16),
        *wbox('knob', .11, .024, .042, .07, -.116, .76, .02),
        *wbox('capDeep', .09, .028, .020, .07, -.118, .76, .16),
        # 側小圓徽標
        *wbox('trim', .14, .020, .14, 0, -.112, .52, .02),
    ]


def newspaper_stand_24():
    """standing 2-4 騎樓報紙架（三層斜置報紙束，純圖形色塊零文字！）"""
    out = [
        *wbox('iron', .54, .34, .04, 0, 0, .02, .18),
        post('iron', (-.24, -.12, .04), (-.24, .10, .86), .016, .016, 8, k=2),
        post('iron', (.24, -.12, .04), (.24, .10, .86), .016, .016, 8, k=2),
    ]
    for zi, yi, col in ((.24, -.06, 'trim'), (.46, .0, 'gold'), (.68, .06, 'tileB')):
        out += wbox('iron', .50, .18, .022, 0, yi, zi, .18)
        out += wbox(col, .42, .14, .06, 0, yi - .01, zi + .04, .04)
        out += wbox('red' if col == 'trim' else 'cloth', .16, .145, .025, -.08, yi - .015, zi + .07, .04)
    return out


def flower_shop_stall_24():
    """standing 2-4 右側隔壁繽紛花店小攤架（三層木階花架＋赤陶花桶＋粉黃紫白花簇＋迷你紅白頂棚！）"""
    out = [
        *wbox_b('woodDark', .72, 2.05, .26, 0, 0, .13, .12),
        *wbox_b('wood', .54, 2.00, .28, .12, 0, .38, .08),
        *wbox_b('woodDark', .34, 1.95, .28, .22, 0, .64, .12),
        # 側柱＋迷你暖條紋棚
        post('woodDark', (-.26, -.96, .02), (-.26, -.96, 1.38), .028, .028, 10, k=2),
        post('woodDark', (-.26, .96, .02), (-.26, .96, 1.38), .028, .028, 10, k=2),
        *wbox('petalA', .78, 2.12, .05, .08, 0, 1.40, .05),
        *wbox('trim', .79, .34, .055, .08, -.52, 1.40, .02),
        *wbox('trim', .79, .34, .055, .08, .52, 1.40, .02),
    ]
    cols = ('petalA', 'petalB', 'petalC', 'red', 'trim')
    for ti, (tx, tz) in enumerate(((-.14, .26), (.08, .52), (.22, .78))):
        for k in range(5):
            ty = -.76 + k * .38
            out += cyl_z('pot', .095, .14, 14, tx, ty, tz, .10)
            out.append(S.blob('leafDark', (tx, ty, tz + .20), (.11, .11, .09), 10, 6, low=-.3, mix=.08))
            out.append(S.blob(cols[(k + ti) % 5], (tx - .02, ty, tz + .27), (.08, .08, .065), 10, 6, low=-.3, mix=.03))
            out.append(S.blob(cols[(k + ti + 2) % 5], (tx + .04, ty + .03, tz + .26), (.06, .06, .05), 8, 6, low=-.3, mix=.03))
    return out


def arcade_wall_plaque_24(w=.96, h=.54):
    """flat-on-wall 2-4 室內薄荷綠牆上的復古木框早餐掛牌（豆漿杯＋蛋餅，純圖形零文字！）"""
    out = S.framed(w, h, .028, .032, slot='woodDark', face='tile', mix=.04)
    z = .020
    out += wbox('wain', w - .10, h - .10, .006, 0, 0, z + .002, .05)
    out.append(S.dot('trim', (-.16, 0), .135, z + .010, 24, .0))
    out += wbox('petalB', .14, .062, .016, -.16, -.03, z + .016, .04)
    out += wbox('gold', .135, .056, .016, -.16, .035, z + .016, .04)
    out += wbox('trim', .11, .17, .016, .18, -.02, z + .014, .0)
    out += wbox('red', .118, .024, .018, .18, .072, z + .016, .04)
    out += wbox('wainB', .112, .042, .018, .18, -.02, z + .016, .04)
    return out


def arcade_exterior_24(s):
    """2-4 騎樓店外成組街景：左側腳踏車架排＋綠郵筒；右側報紙架＋隔壁花店＋左右綠白條紋遮陽棚！"""
    z = -.009
    s.out.append(ground(s, 'pave', [(-8, -7), (19, -7), (19, 8.95), (-8, 8.95)], z - .005, mix=.06))
    s.out.append(ground(s, 'road', [(-8, 8.95), (19, 8.95), (19, 15), (-8, 15)], z - .006, mix=.08))
    s.out.append(ground(s, 'trimDeep', [(-8, 8.82), (19, 8.82), (19, 9.02), (-8, 9.02)], z - .002, mix=.10))
    # 細緻人行道洗石子石粒（比之前更細密自然）
    rng = np.random.default_rng(246)
    for _ in range(140):
        gx, gz = float(rng.uniform(-2.6, 12.6)), float(rng.uniform(4.2, 8.75))
        if 0.0 < gx < 10.0 and gz < 8.0:
            continue
        px, py = s.xy(gx, gz)
        s.out.append(S.dot('paveDeep', (px, py), float(rng.uniform(.014, .028)), z + .001, 6, .08))

    # 左右綠白條紋遮陽棚（鎖在兩根大方柱外側 z=4.18，加斜撐與落地支架，絕不擋前後街景！）
    s.put(striped_arcade_awning_24(1.65, 1.15, .30, 'cloth', 'trim', side=-1), -.16, 4.18, z, 0, 'out')
    s.put(striped_arcade_awning_24(1.65, 1.15, .30, 'cloth', 'trim', side=1), 10.16, 4.18, z, 0, 'out')

    # 左側陽光街景群組：一排雙單車架（完全露出！）＋台灣經典綠郵筒！
    s.put(bike_rack_row_24(), -1.32, 6.08, z, 10, 'out')
    s.put(tw_mailbox_24(), -.82, 7.62, z, 16, 'out')

    # 右側陽光街景群組：隔壁繽紛花店（完全露出粉白雨棚與鮮花桶！）＋報紙架！
    s.put(flower_shop_stall_24(), 11.12, 5.95, z, -12, 'out')
    s.put(newspaper_stand_24(), 10.78, 7.62, z, -24, 'out')


def shop_2_4_v2():
    """2-4 騎樓店面 v2（10×8）：前後兩截騎樓店面！"""
    pts = [
        (-.03, -.03, 0),       # 0: back wall (indoor!)
        (10.03, -.03, 0),      # 1: right wall indoor (z=0..4.02)
        (10.03, 4.02, 0),      # 2: right front arcade open low side
        (10.03, 8.03, 0),      # 3: front low curb
        (-.03, 8.03, 0),       # 4: left front arcade open low side
        (-.03, 4.02, 0),       # 5: left wall indoor (z=0..4.02)
    ]
    s = Shop(
        '2-4', VENUE, MAP_24, pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[2, 7], [3, 7], [6, 7], [7, 7]], wash=None, washed=None),
        PAL_24,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_24
    g = lambda i: s.seg[(i, 'line')]

    # ================= 後半室內牆（z=0..4.02）：淺薄荷綠磁磚＋透光木窗＋暖色燈！ =================
    p_b = g(0)
    hs_b = [Hole(s.u(p_b, x, -.03), 1.44, .54, 1.54, .28, (2, 2), 'trim') for x in (2.55, 7.45)]
    s.wall(p_b, low=None, tile=('subway', .0, 1.45), high='wall', holes=hs_b, rail='trim', base='capDeep')
    p_r = g(1)
    s.wall(p_r, low=None, tile=('subway', .0, 1.45), high='wall', holes=[Hole(s.u(p_r, 10.03, 1.65), 1.24, .54, 1.52, .24, (2, 2), 'trim')], rail='trim', base='capDeep')
    s.solid += hang(p_r, arcade_wall_plaque_24(.96, .54), s.u(p_r, 10.03, 3.18), 1.26, d=.022)
    p_l = g(5)
    s.wall(p_l, low=None, tile=('subway', .0, 1.45), high='wall', holes=[Hole(s.u(p_l, -.03, 1.65), 1.24, .54, 1.52, .24, (2, 2), 'trim')], rail='trim', base='capDeep')
    s.solid += hang(p_l, arcade_wall_plaque_24(.96, .54), s.u(p_l, -.03, 3.18), 1.26, d=.022)
    s.band([p_b, p_r, p_l], 1.92, 'wain')

    # ================= 前半騎樓開放低牆＋2 根大方柱＋橫梁託臂（封死牆端零 HOLES！） =================
    for q in (g(2), g(3), g(4)):
        s.wall(q, None, base=False, outer='paveDeep', tall=.24, coping='cap')
    # 兩根厚實騎樓大方柱（正好壓住室內高牆 z=4.02 的開放端面，絕不漏背也完全不擋頭！）
    for px_p, side_d in ((-.10, 1), (10.10, -1)):
        s.put(arcade_pillar_24(WALL_H + .04), px_p, 4.10, 0.0)
        # 往騎樓內側短伸的建築橫梁託臂（清楚傳達騎樓結構感，不遮擋視線！）
        s.put([
            *wbox('trim', .76, .24, .22, side_d * .38, 0, WALL_H - .08, .05),
            *wbox('wain', .80, .26, .04, side_d * .40, 0, WALL_H - .20, .06),
        ], px_p, 4.10, 0.0)
    # 騎樓前轉角矮柱
    for px_c in (-.10, 10.10):
        s.put([*wbox_b('brick', .26, .26, .48, 0, 0, .24, .12), *wbox('cap', .30, .30, .05, 0, 0, .50, .14)], px_c, 7.98, 0.0)

    # ================= 室內暖橘金壁掛吊燈（確實鎖牆！） =================
    for lx, lz, sd in ((.50, 2.25, -1), (9.50, 2.25, 1)):
        s.put([
            post('iron', (sd * .48, 0, .26), (0, 0, .26), .015, .014, 10, k=2),
            post('iron', (0, 0, .26), (0, 0, .11), .010, .010, 10, k=2),
            S.lathe('lamp', [(0, .12), (.05, .09), (.13, .04), (.18, -.02), (.165, -.028), (0, .04)], 24, mix=.06),
            S.blob('bulb', (0, 0, -.02), (.052, .052, .048), 12, 8, low=-.2, mix=.0),
        ], lx, lz, 1.54)

    # ================= 室內工作檯（100% 符合 MAP_24！） =================
    # 後排 row 0：(1..4, 0)（(5,0)G 留空！）與 (6..8, 0)
    curved_counter_with_rim(s, [(1, -.025, 0), (5, -.025, 0), (5, 1, .10), (1, 1, .10)], body='cab', top='top', rim='metal')
    curved_counter_with_rim(s, [(6, -.025, 0), (9, -.025, 0), (9, 1, .10), (6, 1, .10)], body='cab', top='top', rim='metal')
    mount_doors(s, [
        (1.5, 1.0 - .034 / T, 0, 'single', .58), (2.5, 1.0 - .034 / T, 0, 'drawers', .58),
        (3.5, 1.0 - .034 / T, 0, 'double', .58), (4.5, 1.0 - .034 / T, 0, 'open', .58),
        (6.5, 1.0 - .034 / T, 0, 'drawers', .58), (7.5, 1.0 - .034 / T, 0, 'double', .58), (8.5, 1.0 - .034 / T, 0, 'single', .58),
    ], panel='cabDoor', frame='cab', accent='tileB', metal='knob')

    # 左右側排（室內 z=1..4 與 騎樓 z=5..7！）
    curved_counter_with_rim(s, [(-.025, 1, 0), (1, 1, .10), (1, 4, .10), (-.025, 4, 0)], body='cab', top='top', rim='metal')
    curved_counter_with_rim(s, [(9, 1, .10), (10.025, 1, 0), (10.025, 4, 0), (9, 4, .10)], body='cab', top='top', rim='metal')
    curved_counter_with_rim(s, [(-.025, 5, 0), (1, 5, .10), (1, 7, .10), (-.025, 7, 0)], body='cab', top='top', rim='metal')
    curved_counter_with_rim(s, [(9, 5, .10), (10.025, 5, 0), (10.025, 7, 0), (9, 7, .10)], body='cab', top='top', rim='metal')
    mount_doors(s, [
        (1.0 - .034 / T, 1.5, 90, 'double', .58), (1.0 - .034 / T, 2.5, 90, 'drawers', .58), (1.0 - .034 / T, 3.5, 90, 'single', .58),
        (1.0 - .034 / T, 5.5, 90, 'open', .58), (1.0 - .034 / T, 6.5, 90, 'single', .58),
        (9.0 + .034 / T, 1.5, -90, 'single', .58), (9.0 + .034 / T, 2.5, -90, 'open', .58), (9.0 + .034 / T, 3.5, -90, 'drawers', .58),
        (9.0 + .034 / T, 5.5, -90, 'double', .58), (9.0 + .034 / T, 6.5, -90, 'single', .58),
    ], panel='cabDoor', frame='cab', accent='tileB', metal='knob')

    # ================= 中間煎台推車攤台（(2,4)=、(5,4)=、(7,4)=；(3..4,4)GG 與 (6,4)G 留空！） =================
    curved_counter_with_rim(s, [(2, 4, .18), (3, 4, .06), (3, 5, .06), (2, 5, .18)], body='wain', top='top', rim='metal')
    curved_counter_with_rim(s, [(5, 4, .08), (6, 4, .08), (6, 5, .08), (5, 5, .08)], body='wain', top='top', rim='metal')
    curved_counter_with_rim(s, [(7, 4, .06), (8, 4, .18), (8, 5, .18), (7, 5, .06)], body='wain', top='top', rim='metal')
    pushcart_trim_24(s, 2.0, 3.0, 4.0, 5.0, left_handle=True, right_handle=False)
    pushcart_trim_24(s, 5.0, 6.0, 4.0, 5.0, left_handle=False, right_handle=False)
    pushcart_trim_24(s, 7.0, 8.0, 4.0, 5.0, left_handle=False, right_handle=True)

    # ================= 前排不鏽鋼檯面＋深綠帆布圍裙（(5,7) T 垃圾桶必須完全留空，兩側各自收圓角！） =================
    for xa, xb in ((1, 5), (6, 9)):
        O_f = curved_counter_with_rim(s, [(xa, 7, .16), (xb, 7, .16), (xb, 8.02, 0), (xa, 8.02, 0)], body='wain', top='top', rim='metal', slats_slot='wain')
        s.solid.append(solid('cloth', O_f, [(.048, TOP - .28, 0, -1), (-.018, TOP - .26, 1, -.15), (-.018, TOP - .066, 1, .15), (.048, TOP - .060, 0, 1)], .05))
    # 前緣裝在矮牆外側的垂墜綠帆布圍裙皺褶（加高外推至 0.30m 含黃銅扣眼，手機俯視極有攤位感！）
    y_ap = s.xy(0, 8.05)[1]
    for i in range(16):
        ax, _ = s.xy(1.25 + i * .48, 8.05)
        s.out += wbox('cloth' if i % 2 == 0 else 'wainB', .44, .042, .26, ax, y_ap - .030, .24, .06)
        if i % 2 == 0:
            s.out += move(cyl_z('knob', .026, .020, 12, 0, 0, 0, .03), rot_x(90), (ax, y_ap - .048, .33))
    mount_doors(s, [(x + .5, 7.0 + .034 / T, 180, 'double' if x % 2 == 0 else 'drawers', .46 if x in (1, 4, 6, 8) else .58) for x in (1, 2, 3, 4, 6, 7, 8)], panel='cabDoor', frame='wain', accent='tileB', metal='knob')
    # 出餐口 P (2,7)(3,7)(6,7)(7,7) 不鏽鋼簡約托盤標記框
    for col in (2, 3, 6, 7):
        cx, cy = s.xy(col + .5, 7.50)
        s.solid += [
            *wbox('wain', .58, .44, .008, cx, cy, TOP + .004, .03),
            *wbox('trim', .52, .38, .010, cx, cy, TOP + .0055, .02),
            *wbox('gold', .44, .040, .011, cx, cy - .12, TOP + .0068, .02),
        ]

    # ================= # 角落擺設（騎樓店面專屬：零紙箱油桶掃把！） =================
    # 後排 (0,0)# 不鏽鋼保溫水壺墩；(9,0)# 不鏽鋼湯桶；前排 (0,7)#、(9,7)# 騎樓摺疊凳
    s.put([*cyl_z('metal', .16, .24, 22, 0, 0, 0, .06), *cyl_z('cloth', .13, .28, 22, 0, 0, .24, .05), *cyl_z('knob', .14, .03, 22, 0, 0, .52, .03)], .50, .50, .002)
    s.put([*cyl_z('metal', .18, .38, 22, 0, 0, 0, .08), *cyl_z('metalDark', .195, .03, 22, 0, 0, .38, .10)], 9.48, .52, .002)
    for sx, sz in ((.48, 7.48), (9.50, 7.48)):
        s.put([*cyl_z('cloth', .15, .04, 20, 0, 0, .26, .04), post('metal', (-.10, -.08, 0), (-.06, -.05, .26), .012, .012, 8, k=2), post('metal', (.10, -.08, 0), (.06, -.05, .26), .012, .012, 8, k=2), post('metal', (0, .11, 0), (0, .07, .26), .012, .012, 8, k=2)], sx, sz, .002)

    draw_split_floor_24(s)
    arcade_exterior_24(s)
    s.tiled([' ' * 10 for _ in range(8)], kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


# ==================================================================
# 2-5 上學尖峰（12×8，L 形學校轉角店：保留 L 形／斑馬線／小校車／交通錐；
# 鵝黃色牆＋白框大窗＋草綠與白大塊菱格拼花地板＋側牆小朋友畫／書包掛勾／身高尺圖案＋
# 轉角圓角檯面＋右前路口校門／磚造鐵欄圍牆／三色紅綠燈！）
# ==================================================================
MAP_25 = [
    '#2=C#1GGGMM#',
    '4..........3',
    'C...=......M',
    '=...=......T',
    '=...=......=',
    'D......GG==#',
    'D...=#######',
    '#PPP########',
]

PAL_25 = dict(
    wall='#fae798',         # 朝氣鵝黃粉刷牆（徹底換掉 2-1 磁磚牆！）
    wallDeep='#dfc25b',
    wain='#4f9c54',         # 鮮亮草綠校門／腰牆／櫃框
    wainB='#6cb56e',
    wainDeep='#326e37',
    trim='#fbfcf6',         # 清爽純白窗框與菱格地磚
    trimDeep='#d6dac8',
    reveal='#fdf3c4',
    cap='#3b7841',          # 深草綠壓頂
    capDeep='#244f29',
    tile='#f8faf0',         # 大塊潔白菱格磚
    tileB='#6dad5c',        # 大塊草綠拼花菱格磚（黑白灰階亦極鮮明！）
    grout='#dce3cc',
    brick='#c48562',        # 學校紅磚矮圍牆與校門柱基座
    brickB='#ad6f4e',
    brickDeep='#7d4b31',
    mortar='#e5d9c8',
    kick='#2b402c',
    cab='#539e57',          # 草綠烤漆櫃框
    cabDeep='#356e39',
    cabDoor='#fdf7d9',      # 淺鵝黃門板
    top='#f6f2e2',          # 奶油白圓角檯面
    topDeep='#c9c0a2',
    wood='#c49862',         # 溫木掛勾條與鉛筆飾
    woodDark='#825f36',
    woodPale='#eedab6',
    knob='#f2b838',         # 亮眼校車金黃五金
    glass='#d2eef5',
    glassDeep='#8fc3d1',
    shine='#f7fcff',
    metal='#d2d8dc',
    metalDark='#687278',
    iron='#303638',         # 學校鐵欄杆／紅綠燈桿
    lamp='#ffd454',         # 亮黃校車／燈罩
    lampDeep='#c9961d',
    bulb='#fff4bd',
    gold='#f5c33b',         # 小校車亮黃車身主角色！
    crisp='#c78c36',
    ember='#eb6a34',        # 交通錐亮橘！
    cloth='#3a86c9',        # 書包跳色天藍
    red='#de5246',          # 紅燈＋紅書包＋愛心畫
    petalA='#f2a3b0',       # 粉紅蠟筆畫／小花
    petalB='#fae896',       # 奶油黃太陽畫
    petalC='#8f7cc4',       # 紫色蠟筆花／書包
    water='#84bdd6',
    waterDeep='#508aa6',
    foam='#f8f9f5',
    slate='#314237',
    chalk='#f7f7ee',
    rope='#d6c39c',
    pot='#c9845a',
    potDeep='#945a38',
    leaf='#57994c',
    leafDark='#34632c',
    leafB='#85bf6e',
    pave='#d6d3c6',         # 校門人行道暖淺灰
    paveB='#c7c3b5',
    paveDeep='#9c988b',
    road='#595e64',         # 校門口柏油交叉路口
    roadDeep='#42474c',
    line='#f7f8f5',         # 亮白斑馬線！
    grass='#6da856',
    grassDeep='#4a7a38',
)

HALL_25 = dict(tileA='#f3f6ea', tileB='#d6e8cf', grout='#b8caa9')


def draw_big_diamond_floor_25(s):
    """大塊草綠與白菱格拼花地板（精確裁切進 L 形平面，無分隔線、無區框，黑白灰階極具辨識度！）"""
    zd = .0010
    l_poly = [(0.0, 0.0), (12.0, 0.0), (12.0, 5.0), (11.0, 5.0), (11.0, 6.0), (5.0, 6.0), (5.0, 7.0), (4.0, 7.0), (4.0, 8.0), (0.0, 8.0)]
    s.solid.append(poly_ccw(s, 'tile', l_poly, zd - .0004, .02))
    # 大尺寸 1.05×1.05m 45° 菱格草綠拼花，精確剪進 L 形邊界（排除右前街口區塊）
    step = 1.08 * T
    r_d = step * .48
    wx0, wy0 = s.xy(0.0, 8.0)
    wx1, wy1 = s.xy(12.0, 0.0)
    cx0, cy0 = (wx0 + wx1) / 2, (wy0 + wy1) / 2
    c45 = math.sqrt(0.5)

    def in_l(gx, gz):
        if gx < 0 or gz < 0:
            return False
        if gz <= 5.0:
            return gx <= 12.0
        if gz <= 6.0:
            return gx <= 11.0
        if gz <= 7.0:
            return gx <= 5.0
        if gz <= 8.0:
            return gx <= 4.0
        return False

    def clip_edge(poly, fn_val):
        if not poly:
            return []
        out, prev = [], poly[-1]
        pin = fn_val(prev) >= 0
        for cur in poly:
            cin = fn_val(cur) >= 0
            if cin:
                if not pin:
                    va, vb = fn_val(prev), fn_val(cur)
                    t = va / (va - vb) if abs(va - vb) > 1e-9 else 0.0
                    out.append((prev[0] + (cur[0] - prev[0]) * t, prev[1] + (cur[1] - prev[1]) * t))
                out.append(cur)
            elif pin:
                va, vb = fn_val(prev), fn_val(cur)
                t = va / (va - vb) if abs(va - vb) > 1e-9 else 0.0
                out.append((prev[0] + (cur[0] - prev[0]) * t, prev[1] + (cur[1] - prev[1]) * t))
            prev, pin = cur, cin
        return out

    # 以簡易矩形聯集分區剪裁，精準貼齊 L 形每個角落零溢出！
    rects = [(0.0, 0.0, 12.0, 5.0), (0.0, 5.0, 11.0, 6.0), (0.0, 6.0, 5.0, 7.0), (0.0, 7.0, 4.0, 8.0)]
    for j in range(-12, 13):
        for i in range(-12, 13):
            if (i + j) % 2 != 0:
                continue
            cu, cv = i * step * c45, j * step * c45
            cx = cx0 + (cu - cv) * c45
            cy = cy0 + (cu + cv) * c45
            raw = [(cx, cy + r_d), (cx - r_d, cy), (cx, cy - r_d), (cx + r_d, cy)]
            for rx0, rz0, rx1, rz1 in rects:
                a0, b0 = s.xy(rx0, rz1)
                a1, b1 = s.xy(rx1, rz0)
                poly = raw
                for fn in (lambda p, v=a0: p[0] - v, lambda p, v=a1: v - p[0], lambda p, v=b0: p[1] - v, lambda p, v=b1: v - p[1]):
                    poly = clip_edge(poly, fn)
                if len(poly) >= 3:
                    s.solid.append(cap('tileB', [(x, y, zd) for x, y in poly], (0, 0, 1), .03))


def kids_drawings_panel_25(w=1.22, h=.54):
    """flat-on-wall 2-5 左牆小朋友的蠟筆畫貼板（三幅童趣純圖形，零文字！）"""
    out = [*wbox('wood', w, h, .020, 0, 0, .010, .06), *wbox('woodDark', w + .04, .04, .028, 0, h / 2, .014, .10), *wbox('woodDark', w + .04, .04, .028, 0, -h / 2, .014, .10)]
    pw = .34
    for i in range(3):
        cx = -.38 + i * .38
        out += wbox('trim', pw, .40, .010, cx, 0, .024, .01)
        out.append(S.dot('red' if i % 2 == 0 else 'cloth', (cx, .185), .020, .034, 12, .02))
        if i == 0:
            # 太陽＋小綠山＋房子
            out.append(S.dot('gold', (cx - .08, .09), .048, .033, 14, .0))
            out += wbox('leaf', .26, .07, .008, cx, -.12, .032, .04)
            out += wbox('petalA', .13, .10, .010, cx + .04, -.04, .033, .02)
            out.append(cap('red', [(cx - .04, .01, .034), (cx + .12, .01, .034), (cx + .04, .09, .034)], (0, 0, 1), .02))
        elif i == 1:
            # 彩色彩虹弧＋白雲
            for r_i, col in ((.13, 'red'), (.105, 'gold'), (.08, 'leaf'), (.055, 'cloth')):
                ang = np.linspace(0, math.pi, 14)
                pts = [(cx + math.cos(a) * r_i, -.08 + math.sin(a) * r_i) for a in ang]
                out.append(S.line(col, pts, .018, .033, .0))
            out.append(S.dot('foam', (cx - .08, .10), .036, .036, 12, .0))
            out.append(S.dot('foam', (cx + .08, .09), .032, .036, 12, .0))
        else:
            # 大紅花＋藍雲＋小樹
            out.append(S.line('leafDark', [(cx, -.14), (cx, .02)], .014, .032, .06))
            for k in range(5):
                a = k * math.tau / 5
                out.append(S.dot('petalA' if k % 2 == 0 else 'petalC', (cx + math.cos(a) * .052, .04 + math.sin(a) * .052), .030, .035, 10, .0))
            out.append(S.dot('gold', (cx, .04), .028, .038, 12, .0))
    return out


def height_chart_25(h=1.28):
    """flat-on-wall 2-5 左牆可愛身高尺（純色刻度條＋頂端長頸鹿圓太陽頭飾，零數字零文字！）"""
    out = [*wbox('trim', .20, h, .018, 0, 0, .009, .02), *wbox('wain', .22, .04, .024, 0, -h / 2, .012, .04)]
    cols = ('gold', 'leaf', 'cloth', 'red', 'petalA')
    for i in range(14):
        yy = -h / 2 + .08 + i * ((h - .22) / 13)
        tw = .14 if i % 3 == 0 else .085
        out += wbox(cols[i % 5], tw, .022, .008, -.10 + tw / 2, yy, .022, .02)
    out.append(S.dot('gold', (0, h / 2 + .04), .115, .024, 18, .02))
    out.append(S.dot('petalB', (0, h / 2 + .04), .078, .028, 16, .0))
    return out


def schoolbag_hooks_25():
    """flat-on-wall 2-5 右內牆書包掛勾排（3 個彩色立體小書包掛在木排鉤上！）"""
    w = 1.32
    out = [*wbox('wood', w, .14, .032, 0, .18, .016, .06)]
    for i, (cx, col, acc) in enumerate(((-.42, 'red', 'gold'), (0.0, 'cloth', 'trim'), (.42, 'gold', 'wain'))):
        # 木掛鉤
        out += wbox('woodDark', .04, .05, .055, cx, .18, .045, .10)
        # 立體小書包（主袋＋前口袋＋肩帶＋掀蓋！）
        out += [
            *wbox(col, .24, .30, .11, cx, -.04, .072, .04),
            *wbox(acc, .18, .13, .036, cx, -.10, .134, .03),
            *wbox(acc, .245, .11, .028, cx, .06, .134, .03),
            *wbox('woodDark', .05, .04, .018, cx, .01, .152, .06),
            # 頂提把掛上木鉤
            post(col, (cx - .04, .11, .06), (cx, .18, .06), .016, .014, 8, k=2),
            post(col, (cx + .04, .11, .06), (cx, .18, .06), .016, .014, 8, k=2),
        ]
    return out


def school_gate_and_fence_25(s):
    """右前 L 形缺口裡的學校校門＋紅磚鐵欄圍牆＋三色紅綠燈（校門偏右 x=8.55..10.55，100% 不擋室內走道視線！）"""
    z = -.009
    # 紅磚矮基座＋草綠鐵欄杆（x=5.15..8.45 與 x=10.65..11.65，低矮 h=.68 絕不遮擋 (6.5,5.5) 視線！）
    for xa, xb in ((5.20, 8.42), (10.68, 11.68)):
        p0, p1 = s.xy(xa, 6.52), s.xy(xb, 6.52)
        cx = (p0[0] + p1[0]) / 2
        ln = abs(p1[0] - p0[0])
        s.out += wbox_b('brick', ln, .22, .28, cx, p0[1], z + .14, .10)
        s.out += wbox('trim', ln + .04, .26, .045, cx, p0[1], z + .30, .04)
        s.out += wbox('wainDeep', ln, .04, .036, cx, p0[1], z + .42, .10)
        s.out += wbox('wainDeep', ln, .04, .036, cx, p0[1], z + .64, .10)
        n_bars = max(3, int(ln / .16))
        for k in range(n_bars):
            bx = p0[0] + (p1[0] - p0[0]) * (k + .5) / n_bars
            s.out += cyl_z('iron', .016, .38, 8, bx, p0[1], z + .32, .14)
            s.out.append(S.blob('gold', (bx, p0[1], z + .71), (.024, .024, .028), 8, 6, low=-.2, mix=.04))

    # 校門雙柱（紅磚＋奶油石帽＋金黃校徽球！）＋校門草綠拱樑（純圖形金太陽圓徽，無文字！）
    for gx in (8.55, 10.55):
        px, py = s.xy(gx, 6.52)
        s.out += [
            *wbox_b('brick', .32, .32, .84, px, py, z + .42, .10),
            *wbox('trim', .38, .38, .07, px, py, z + .87, .04),
            *wbox('wain', .28, .28, .12, px, py, z + .96, .06),
            S.blob('gold', (px, py, z + 1.09), (.09, .09, .09), 14, 10, low=-.3, mix=.03),
        ]
    pa, pb = s.xy(8.55, 6.52), s.xy(10.55, 6.52)
    for k in range(10):
        u0, u1 = k / 10, (k + 1) / 10
        x0, x1 = pa[0] + (pb[0] - pa[0]) * u0, pa[0] + (pb[0] - pa[0]) * u1
        z0 = z + .94 + math.sin(u0 * math.pi) * .36
        z1 = z + .94 + math.sin(u1 * math.pi) * .36
        s.out.append(post('wain', (x0, pa[1], z0), (x1, pa[1], z1), .042, .042, 12, k=2, mix=.06))
    mcx = (pa[0] + pb[0]) / 2
    s.out += move([*cyl_z('wain', .18, .052, 22, 0, 0, -.026, .05), *cyl_z('gold', .13, .062, 20, 0, 0, -.031, .02)], rot_x(90), (mcx, pa[1], z + 1.32))

    # 三色紅綠燈（站在路口右前轉角，紅／黃／發亮綠三燈醒目！）
    tx, ty = s.xy(11.15, 7.12)
    s.out += [
        *cyl_z('iron', .14, .05, 18, tx, ty, z, .16),
        post('metalDark', (tx, ty, z + .05), (tx, ty, z + 1.62), .036, .032, 14, k=2),
        *wbox_b('iron', .28, .22, .68, tx, ty, z + 1.68, .16),
        *wbox('gold', .31, .24, .04, tx, ty, z + 2.03, .04),
    ]
    for dz, sl in ((1.86, 'red'), (1.68, 'gold'), (1.50, 'wainB')):
        s.out += move(cyl_z(sl, .078, .042, 18, 0, 0, 0, .0), rot_x(90), (tx, ty - .11, z + dz))


def school_bus_25():
    """standing 2-5 明亮黃色小校車（車頂加亮黃圓角邊框、強化肋、兩扇逃生窗、冷氣機、車頂警示燈，俯視一眼認出校車！）"""
    out = [
        *wbox_b('gold', 2.95, 1.52, .74, 0, 0, .48, .06),
        *wbox('lamp', 2.92, 1.50, .70, 0, 0, 1.18, .04),
        # 圓潤雙層黃白車頂（外圍鮮明黃色邊條＋內嵌奶油圓頂＋強化橫肋！）
        *wbox('gold', 2.98, 1.56, .09, 0, 0, 1.54, .05),
        *wbox('trim', 2.74, 1.32, .08, 0, 0, 1.60, .02),
        *wbox('gold', 2.52, 1.12, .03, 0, 0, 1.63, .04),
        # 車頂三條橫向黃色防滑肋條
        *[p for rx in (-1.05, -.28, .62) for p in wbox('trim', .06, 1.24, .04, rx, 0, 1.64, .02)],
        # 兩扇明顯黑色框白蓋逃生天窗＋車頂冷氣組
        *wbox('iron', .46, .46, .06, -.66, 0, 1.655, .14),
        *wbox('trim', .36, .36, .07, -.66, 0, 1.662, .02),
        *wbox('iron', .46, .46, .06, .20, 0, 1.655, .14),
        *wbox('trim', .36, .36, .07, .20, 0, 1.662, .02),
        *wbox('metal', .52, .76, .11, 1.02, 0, 1.67, .06),
        *wbox('metalDark', .38, .58, .04, 1.02, 0, 1.73, .10),
        # 車頂前緣兩顆醒目橘紅警示燈＋黑條紋護條
        *wbox('ember', .08, .18, .08, -1.44, -.46, 1.62, .04),
        *wbox('ember', .08, .18, .08, -1.44, .46, 1.62, .04),
        *wbox('iron', 2.98, 1.56, .09, 0, 0, .76, .16),
        # 擋風玻璃＋兩側側窗
        *wbox('glass', .08, 1.32, .52, -1.46, 0, 1.18, .0),
        *wbox('iron', .16, 1.58, .22, -1.48, 0, .24, .16),
    ]
    for wy in (-.76, .76):
        for wx in (-.82, -.12, .58):
            out += wbox('glass', .52, .05, .44, wx, wy, 1.18, .0)
    # 頭燈與前輪後輪
    for ly in (-.48, .48):
        out += move(cyl_z('bulb', .11, .07, 18, 0, 0, 0, .0), rot_y(-90), (-1.44, ly, .50))
    for wx in (-.92, .88):
        for wy, yy in ((-.80, 0), (.64, 0)):
            out += move(cyl_z('iron', .30, .16, 22, 0, 0, 0, .20), rot_x(90), (wx, wy, .30))
            out += move(cyl_z('metal', .16, .18, 16, 0, 0, 0, .05), rot_x(90), (wx, wy - .01 if wy < 0 else wy + .01, .30))
    return out


def traffic_cone_25():
    """standing 2-5 橘白條紋交通錐（白條半徑 +0.008m 零 flicker！）"""
    return [
        *wbox_b('ember', .28, .28, .042, 0, 0, .021, .08),
        S.lathe('ember', [(0, .44), (.042, .44), (.115, .042), (0, .042)], 20, mix=.06),
        S.lathe('trim', [(0, .30), (.078, .30), (.095, .20), (0, .20)], 20, mix=.02),
    ]


def school_crossing_exterior_25(s):
    """2-5 上學尖峰校門十字路口：保留斑馬線、小校車、交通錐；加入校門、紅磚鐵欄圍牆、紅綠燈！"""
    z = -.009
    s.out.append(ground(s, 'pave', [(-8, -7), (19, -7), (19, 14), (-8, 14)], z - .005, mix=.06))
    # 右前 L 形缺口十字路口柏油路＋左側遠草地
    s.out.append(ground(s, 'grass', [(-8, -7), (19, -7), (19, -1.6), (-8, -1.6)], z - .003, mix=.10))
    s.out.append(ground(s, 'road', [(4.35, 7.35), (19, 7.35), (19, 14), (4.35, 14)], z - .002, mix=.08))
    s.out.append(ground(s, 'trimDeep', [(4.30, 7.22), (19, 7.22), (19, 7.42), (4.30, 7.42)], z + .001, mix=.08))
    # 寬大醒目的白色斑馬線（橫跨校門前方路口！）
    for i in range(6):
        zx = 5.45 + i * .72
        p0, p1 = s.xy(zx, 9.60), s.xy(zx + .44, 7.58)
        s.out.append(S.quad('line', [(p0[0], p0[1], z + .002), (p1[0], p0[1], z + .002), (p1[0], p1[1], z + .002), (p0[0], p1[1], z + .002)], (0, 0, 1), .0))

    school_gate_and_fence_25(s)
    # 亮黃小校車＋2 個完整露出的交通錐（拉開校車 bumper 露出第 2 個交通錐！）
    s.put(school_bus_25(), 12.20, 8.62, z, 6, 'out')
    s.put(traffic_cone_25(), 5.35, 7.08, z, 0, 'out')
    s.put(traffic_cone_25(), 9.48, 7.12, z, 15, 'out')
    # 左側人行道淺石磚＋校門外矮花圃灌木層次，讓兩側畫面豐富不空曠！
    rng25 = np.random.default_rng(258)
    for sx, sz in ((-1.3, 6.2), (-1.1, 7.6), (-1.5, 4.4), (-1.0, 8.7), (1.2, 8.9), (2.9, 8.9)):
        px, py = s.xy(sx, sz)
        s.out += wbox('paveB', .72, .48, .010, px, py, z + .001, float(rng25.uniform(.04, .10)))
    # 左側路口黃黑反光矮防撞柱＋右側校牆外綠意灌木
    for bx, bz in ((-.95, 6.75), (-.95, 7.85)):
        px, py = s.xy(bx, bz)
        s.out += cyl_z('gold', .068, .42, 14, px, py, z, .05)
        s.out += cyl_z('iron', .073, .08, 14, px, py, z + .24, .16)
    # 右側／後方校牆外綠意灌木小樹（清掉原本貼近左牆容易看起來像破面的兩個綠色凸塊！）
    for tx, tz, rad in ((3.5, -1.35, .44), (8.8, -1.35, .42), (12.85, 4.2, .46), (12.95, 5.8, .40)):
        px, py = s.xy(tx, tz)
        s.out += cyl_z('woodDark', .08, .36, 12, px, py, z, .16)
        s.out.append(S.blob('leafDark', (px, py, z + .34 + rad * .62), (rad, rad, rad * .82), 14, 10, low=-.4, mix=.10))
        s.out.append(S.blob('leafB', (px + .06, py - .04, z + .36 + rad * .86), (rad * .58, rad * .58, rad * .52), 12, 8, low=-.4, mix=.06))


def shop_2_5_v2():
    """2-5 上學尖峰 v2（12×8）：L 形轉角鵝黃學校早餐店！"""
    pts = [
        (-.03, -.03, 0),       # 0: back wall
        (12.03, -.03, 0),      # 1: right upper wall
        (12.03, 5.02, 0),      # 2: notch step 1
        (11.03, 5.02, 0),      # 3: notch step 2
        (11.03, 6.03, 0),      # 4: notch lower back wall (low!)
        (5.03, 6.03, 0),       # 5: notch corner
        (5.03, 7.03, 0),       # 6: notch step 3
        (4.03, 7.03, 0),       # 7: front service right stub
        (4.03, 8.03, 0),       # 8: front service low wall (PPP!)
        (-.03, 8.03, 0),       # 9: left wall lower
        (-.03, 7.00, 0),       # 10: left tall wall
    ]
    s = Shop(
        '2-5', VENUE, MAP_25, pts,
        lambda x, z: np.full(np.shape(z), WALL_H - .02),
        None,
        dict(plates=[[1, 7], [2, 7], [3, 7]], wash=None, washed=None),
        PAL_25,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_25
    g = lambda i: s.seg[(i, 'line')]

    # ================= 鵝黃主牆＋白框大窗（徹底換掉 2-1 磁磚牆！） =================
    p_b = g(0)
    hs_b = [Hole(s.u(p_b, x, -.03), 1.62, .50, 1.56, .20, (3, 2), 'trim') for x in (2.35, 6.05, 9.65)]
    s.wall(p_b, low=('board', .42), high='wall', holes=hs_b, rail='wain', base='capDeep')

    # 右上牆 g(1)：白框大窗＋彩色書包掛勾排！
    p_r = g(1)
    s.wall(p_r, low=('board', .42), high='wall', holes=[Hole(s.u(p_r, 12.03, 1.55), 1.24, .52, 1.52, .18, (2, 2), 'trim')], rail='wain', base='capDeep')
    s.solid += hang(p_r, schoolbag_hooks_25(), s.u(p_r, 12.03, 3.65), 1.24, d=.022)

    # 左牆 g(10)：小朋友蠟筆畫＋身高尺圖案＋白框大窗！（667×325 清楚醒目！）
    p_l = g(10)
    s.wall(p_l, low=('board', .42), high='wall', holes=[Hole(s.u(p_l, -.03, 5.45), 1.18, .52, 1.52, .18, (2, 2), 'trim')], rail='wain', base='capDeep')
    s.solid += hang(p_l, kids_drawings_panel_25(1.22, .54), s.u(p_l, -.03, 2.35), 1.32, d=.022)
    s.solid += hang(p_l, height_chart_25(1.28), s.u(p_l, -.03, 3.88), .96, d=.022)

    s.band([p_b, p_r, p_l], 1.88, 'wain')

    # L 形缺口＆前排低矮圍牆（保持矮巧，視線完全敞開！）
    for i in (2, 3, 4, 5, 6, 7, 8, 9):
        s.wall(g(i), None, base=False, outer='trim', tall=.24, coping='wain')
    # 左／右轉角收口柱（寬度包住外牆端面厚度 0.16m，徹底封死右側 x=12.24 牆端零 HOLES！）
    for cx_p, cz_p in ((-.14, 7.00), (12.14, 5.04)):
        s.put([*wbox_b('trim', .30, .30, WALL_H + .04, 0, 0, (WALL_H + .04) / 2, .04), *wbox('wain', .34, .34, .06, 0, 0, WALL_H + .02, .05), *wbox('gold', .22, .22, .06, 0, 0, WALL_H + .07, .03)], cx_p, cz_p, 0.0)

    # ================= 矮巧 (4,0)# 小物件墩（h=.52 避免 HEAD 錯誤！） =================
    s.put([*wbox('wain', .46, .46, .34, 0, 0, .17, .06), *wbox('gold', .50, .50, .06, 0, 0, .37, .03), *cyl_z('red', .10, .10, 14, -.08, 0, .40, .04), *cyl_z('cloth', .10, .10, 14, .10, 0, .40, .04)], 4.50, .48, 0.0)

    # ================= 轉角圓角工作檯（100% 符合 MAP_25！） =================
    # 後排 row 0：(1..3,0) 及 (5..10,0)（GG 6..8 留空）
    curved_counter_with_rim(s, [(1, -.025, 0), (4, -.025, 0), (4, 1, .16), (1, 1, .16)], body='cab', top='top', rim='knob')
    curved_counter_with_rim(s, [(5, -.025, 0), (6, -.025, 0), (6, 1, .16), (5, 1, .16)], body='cab', top='top', rim='knob')
    curved_counter_with_rim(s, [(9, -.025, 0), (11, -.025, 0), (11, 1, .16), (9, 1, .16)], body='cab', top='top', rim='knob')
    mount_doors(s, [
        (1.5, 1.0 - .034 / T, 0, 'single', .58), (2.5, 1.0 - .034 / T, 0, 'drawers', .58), (3.5, 1.0 - .034 / T, 0, 'double', .58),
        (5.5, 1.0 - .034 / T, 0, 'open', .58), (9.5, 1.0 - .034 / T, 0, 'drawers', .58), (10.5, 1.0 - .034 / T, 0, 'single', .58),
    ], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')

    # 左右排（右排 (11,3) T 垃圾桶必須完全留空，在 z=3..4 各自收好側板與圓角！）
    curved_counter_with_rim(s, [(-.025, 1, 0), (1, 1, .16), (1, 7, .16), (-.025, 7, 0)], body='cab', top='top', rim='knob')
    curved_counter_with_rim(s, [(11, 1, .16), (12.025, 1, 0), (12.025, 3, 0), (11, 3, .16)], body='cab', top='top', rim='knob')
    curved_counter_with_rim(s, [(11, 4, .16), (12.025, 4, 0), (12.025, 5, 0), (11, 5, .16)], body='cab', top='top', rim='knob')
    mount_doors(s, [
        (1.0 - .034 / T, 1.5, 90, 'double', .58), (1.0 - .034 / T, 2.5, 90, 'open', .58), (1.0 - .034 / T, 3.5, 90, 'drawers', .58),
        (1.0 - .034 / T, 4.5, 90, 'single', .58), (1.0 - .034 / T, 5.5, 90, 'double', .58), (1.0 - .034 / T, 6.5, 90, 'single', .58),
        (11.0 + .034 / T, 1.5, -90, 'single', .52), (11.0 + .034 / T, 2.5, -90, 'drawers', .48),
        (11.0 + .034 / T, 4.5, -90, 'single', .48),
    ], panel='cabDoor', frame='cab', accent='woodPale', metal='knob')

    # 中間直分隔轉角島 (4, 2..4) 與 (4, 6)：大圓角收邊！
    curved_counter_with_rim(s, [(4, 2, .28), (5, 2, .28), (5, 5, .28), (4, 5, .28)], body='wain', top='top', rim='knob', slats_slot='wain')
    curved_counter_with_rim(s, [(4, 6, .26), (5, 6, .26), (5, 7, .26), (4, 7, .26)], body='wain', top='top', rim='knob', slats_slot='wain')
    # 右下 L 轉角煎台旁 (9..10, 5)== 大圓角！
    curved_counter_with_rim(s, [(9, 5, .10), (11, 5, .30), (11, 6, .30), (9, 6, .10)], body='wain', top='top', rim='knob', slats_slot='wain')

    # 前排學生出餐檯 (1..3, 7)PPP 大圓角！
    curved_counter_with_rim(s, [(1, 7, .26), (4, 7, .26), (4, 8.02, 0), (1, 8.02, 0)], body='wain', top='top', rim='knob', slats_slot='wain')
    for col in (1, 2, 3):
        cx, cy = s.xy(col + .5, 7.50)
        s.solid += [
            *wbox('wain', .58, .44, .008, cx, cy, TOP + .004, .03),
            *wbox('trim', .52, .38, .010, cx, cy, TOP + .0055, .02),
            *wbox('gold', .44, .042, .011, cx, cy - .12, TOP + .0068, .02),
        ]

    # ================= # 角落擺設（零紙箱油桶掃把！） =================
    s.put([*cyl_z('gold', .15, .30, 20, 0, 0, 0, .05), *cyl_z('red', .16, .04, 20, 0, 0, .30, .04)], .48, .48, .002)
    s.put([*cyl_z('cloth', .15, .30, 20, 0, 0, 0, .05), *cyl_z('trim', .16, .04, 20, 0, 0, .30, .04)], 11.48, .48, .002)
    s.put([*wbox('wood', .36, .36, .26, 0, 0, .13, .06), *wbox('gold', .38, .38, .04, 0, 0, .28, .04)], .48, 7.48, .002)

    draw_big_diamond_floor_25(s)
    school_crossing_exterior_25(s)
    s.tiled([' ' * 12 for _ in range(8)], kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


REGISTRY = {
    '2-6': (shop_2_6_v2, True),
    '2-2': (shop_2_2_v2, True),
    '2-3': (shop_2_3_v2, True),
    '2-4': (shop_2_4_v2, True),
    '2-5': (shop_2_5_v2, True),
}


def build_standalone(key, make_fn, out_dir, build_lite=False):
    os.makedirs(out_dir, exist_ok=True)
    info, tris_by_mode = None, {}
    modes = (False, True) if build_lite else (False,)
    for lite in modes:
        s_cur, res_cur = SH.build(make_fn, lite)
        parts, n = [], {}
        for part, (v, f, nn, c) in res_cur.items():
            p = Part(f'shop_{key}{part}', 'body', 'shop', 'shop', '', v, f, nn)
            p.color, p.extras = c, dict(item=p.name)
            parts.append(p)
            n[part[1:] or 'inside'] = len(f)
        if not lite:
            info = dict(
                venue=s_cur.venue,
                map=s_cur.rows,
                places=s_cur.places,
                palette=s_cur.palette,
                hall=s_cur.hall,
                cells=[s_cur.W, s_cur.H],
                floor=s_cur.floor,
                door=s_cur.door,
                stands=True,
                waist=s_cur.waist,
                tris=n,
            )
        else:
            info['light'] = n
        fname = f'{key}-lite.glb' if lite else f'{key}.glb'
        write_glb(os.path.join(out_dir, fname), parts)
        print(key, 'light' if lite else 'fine', n, sum(n.values()), flush=True)
        tris_by_mode[lite] = sum(n.values())
    meta = dict(slots=SH.SLOTS, palette=SH.PAL, blend=SH.BLEND, gloss=SH.GLOSS, venues={VENUE: SH.VENUES.get(VENUE, {})}, shops={key: info})
    with open(os.path.join(out_dir, f'{key}.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(key, out_dir, check_lite=False):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, f'{key}.json')))['shops'][key]
    W_, H_ = meta['cells']
    qa_info = dict(map=meta['map'], waist=meta['waist'], door=meta['door'], zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=True))
    bad_all = 0
    modes = (False, True) if check_lite else (False,)
    for lite in modes:
        fname = f'{key}-lite.glb' if lite else f'{key}.glb'
        p = os.path.join(out_dir, fname)
        if not os.path.exists(p):
            continue
        line, bad = qa_shops.check((p, key, qa_info, lite))
        print(line, flush=True)
        bad_all += bad
    print('QA', 'OK' if not bad_all else f'{bad_all} PROBLEMS', flush=True)
    return bad_all


if __name__ == '__main__':
    target = os.environ.get('SHOPS', '2-6').split(',')
    qa = bool(os.environ.get('QA'))
    build_lite = bool(os.environ.get('LITE'))
    rc = 0
    for k in target:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', f'{k}_v2')
        build_standalone(k, REGISTRY[k][0], out, build_lite=build_lite)
        if qa and run_qa(k, out, check_lite=build_lite):
            rc = 1
    sys.exit(rc)
