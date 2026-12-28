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


def curved_leaf(angle, r_base, z_base, L_len, w_max, rise, droop, sc, slot, segs=8):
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
    # 外緣精緻倒角金屬／石材收邊環（厚度鮮明！）
    s.solid.append(solid(rim, O, [(.002, TOP - .052, 1, -.2), (.008, TOP - .040, 1, 0), (.008, TOP - .016, 1, .1), (.002, TOP - .006, .3, 1)], .06))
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

    # ================= 矮巧對稱白木黃銅中隔墩 (5,3)#、(7,3)#、(6,7)#（齊檯高零擋視線！） =================
    for px_c, pz_c in ((5.50, 3.50), (7.50, 3.50), (6.50, 7.50)):
        s.put([
            *wbox('capDeep', .46, .46, .07, 0, 0, .035, .14),
            *wbox('trim', .42, .42, .42, 0, 0, .28, .04),
            *wbox('wain', .36, .44, .24, 0, 0, .26, .08),
            *wbox('knob', .45, .45, .032, 0, 0, .495, .03),
            *wbox('top', .47, .47, .034, 0, 0, .528, .02),
            *cyl_z('knob', .12, .010, 22, 0, 0, .546, .03),
            *cyl_z('trim', .078, .014, 18, 0, 0, .546, .02),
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


REGISTRY = {
    '2-6': (shop_2_6_v2, True),
}


def build_standalone(key, make_fn, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    s_fine, res_fine = SH.build(make_fn, False)
    parts, n = [], {}
    for part, (v, f, nn, c) in res_fine.items():
        p = Part(f'shop_{key}{part}', 'body', 'shop', 'shop', '', v, f, nn)
        p.color, p.extras = c, dict(item=p.name)
        parts.append(p)
        n[part[1:] or 'inside'] = len(f)
    info = dict(
        venue=s_fine.venue,
        map=s_fine.rows,
        places=s_fine.places,
        palette=s_fine.palette,
        hall=s_fine.hall,
        cells=[s_fine.W, s_fine.H],
        floor=s_fine.floor,
        door=s_fine.door,
        stands=True,
        waist=s_fine.waist,
        tris=n,
    )
    write_glb(os.path.join(out_dir, f'{key}.glb'), parts)
    print(key, 'fine', n, sum(n.values()), flush=True)
    meta = dict(slots=SH.SLOTS, palette=SH.PAL, blend=SH.BLEND, gloss=SH.GLOSS, venues={VENUE: SH.VENUES.get(VENUE, {})}, shops={key: info})
    with open(os.path.join(out_dir, f'{key}.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(key, out_dir):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, f'{key}.json')))['shops'][key]
    W_, H_ = meta['cells']
    qa_info = dict(map=meta['map'], waist=meta['waist'], door=meta['door'], zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=True))
    line, bad = qa_shops.check((os.path.join(out_dir, f'{key}.glb'), key, qa_info, False))
    print(line, flush=True)
    print('QA', 'OK' if not bad else f'{bad} PROBLEMS', flush=True)
    return bad


if __name__ == '__main__':
    target = os.environ.get('SHOPS', '2-6').split(',')
    qa = bool(os.environ.get('QA'))
    rc = 0
    for k in target:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', f'{k}_v2')
        build_standalone(k, REGISTRY[k][0], out)
        if qa and run_qa(k, out):
            rc = 1
    sys.exit(rc)
