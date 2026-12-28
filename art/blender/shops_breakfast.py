"""早安早餐店（Breakfast Shop, theme 4: 2-1 ~ 2-6）獨立店面建模腳本。

品質標準對齊 4-2（docs/art/shops-v1/4-2_empty.jpg）：
- 每個大物件至少三層細節（外形、結構框線/支撐/接縫、小零件如鉚釘/把手/掛鉤/磨損色差）。
- 所有招牌、菜單黑板、布條皆為立體做出來的純圖形浮雕（無店名文字、無現有品牌造型）。
- 大圓形至少 24 邊，近看圓潤不稜角。
- 檯面邊緣具倒角與厚度、櫃身有框與門板（Shaker 框門 + 把手 + 鉸鏈）；所有 `=` 檯面保持淨空。
- 所有物件確實接合（無浮空、無穿插、無單根細棍硬黏）。
- 木頭有板縫木紋色差，金屬/磁磚/布/陶/灰泥質感清楚可辨。
- 地板絕無分隔線與區框（含長條水溝蓋）。
- 預算：2-1 ~ 2-5 輕量版 <= 14,000 tris、gzip <= 75 KB；2-6 <= 18,000 tris、gzip <= 90 KB。

目前實作：
- 2-1 鐵門拉開（10×7，單畫面，客人站在店外前方出餐口 P）。

用法：
    python3 art/blender/shops_breakfast.py [outDir]          # 預設輸出 out/2-1
    FAST=1 python3 art/blender/shops_breakfast.py [outDir]   # 只建輕量版
    QA=1 python3 art/blender/shops_breakfast.py [outDir]     # 建完順便跑 qa_shops.py
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shop_parts_5 as S
import shopkit as K
from chef_common import Part, write_glb
from dining import LIGHT, P_, Q, T, cap, disc, move, post, rect, rope, skin, slab, solid, turn
from sdf import V, smoothstep, unit
from shop_base import HIGH, LOW, Shop, ground, paving, slabs, strip
from shopkit import Hole, TH, TOP, hang, lid, run
from shops_2 import W
import shops as SH

VENUE = 'breakfast-shop'

# 2-1 地圖：完全照 origin/mac/browser-test:docs/levels/data/2-1.json，一字不改（10×7）
MAP_21 = [
    '#1=C==C=2#',
    '=........=',
    'D........D',
    '=..GGGG..=',
    '=........=',
    '=........T',
    '#=PP=1=1=#',
]

# 奶油黃牆、白磁磚、不鏽鋼、溫潤蜂蜜木（中性可愛、材質分明）
# 僅使用 shops.py 既有的 SLOTS（不新增 slot 名稱）
PAL_21 = dict(
    wall='#eed188',         # 溫潤奶油黃粉刷牆
    wallDeep='#cca760',
    wain='#dca96b',         # 蜂蜜木腰牆／前檯木色
    wainB='#e7bf88',        # 較淺木紋板色差
    wainDeep='#a57642',     # 深木紋溝縫與收邊
    trim='#fbf7ee',         # 奶白烤漆框線／瓷器
    trimDeep='#d6ccb8',
    reveal='#efe6d2',
    cap='#6d858e',          # 霧灰藍鋼框收邊
    capDeep='#4b6067',
    tile='#faf8f2',         # 潔白亮面磁磚
    tileB='#e9e5d9',
    grout='#c0bab0',        # 清晰柔和磚縫
    brick='#bf7b56',        # 暖橘紅磚（窗外圍牆與前牆基座）
    brickB='#ad6c4a',
    brickDeep='#844f36',
    mortar='#e2d2b8',
    kick='#4a4e50',
    cab='#ebd7a4',          # 奶油黃烤漆廚櫃
    cabDeep='#c0a972',
    cabDoor='#faf3e2',      # 奶白框門
    top='#cbd2d4',          # 拉絲不鏽鋼工作檯面
    topDeep='#939ea2',
    wood='#b88755',         # 暖木家具與層架
    woodDark='#7b5535',     # 深胡桃木溝縫／框邊
    woodPale='#e0bd88',     # 淺橡木出餐檯面
    knob='#c9a04c',         # 黃銅小五金／把手／釘頭
    glass='#d2e6e8',
    glassDeep='#aecad0',
    shine='#fff7d2',
    metal='#cfd8da',        # 亮銀不鏽鋼／鐵捲門亮肋
    metalDark='#687c84',    # 霧藍灰金屬／鐵捲門暗肋
    iron='#434d51',         # 深鑄鐵／門軌槽／螺栓
    lamp='#d28e3f',         # 琥珀銅燈罩
    lampDeep='#996022',
    bulb='#ffdf7a',         # 早晨暖金陽光
    gold='#eab444',         # 旭日黃／吐司金
    crisp='#c27d36',        # 烤吐司邊色
    ember='#d76b34',        # 陶橘重點色
    cloth='#c46d3b',        # 陶橘帆布／取餐皮墊（啞光布質）
    red='#c3503b',          # 溫和紅點綴（絕無商標）
    petalA='#eab67f',       # 蘿蔔糕淺杏色／拼花點綴
    petalB='#f9e399',       # 柔和晨黃花瓣
    petalC='#d37a4c',
    water='#82a5b0',        # 隔壁鐵捲門灰藍
    waterDeep='#5c7d88',
    foam='#f5f2e6',
    slate='#3c484d',        # 深石板黑板灰
    chalk='#faf6ea',        # 粉筆與蛋白色
    rope='#d2b482',         # 牛皮紙袋／麻繩
    pot='#c2734c',          # 素陶花盆（全店唯一一盆）
    potDeep='#8d4f32',
    leaf='#699452',
    leafDark='#436634',
    leafB='#8db26d',
    pave='#cabfaf',         # 清晨人行道暖石板
    paveB='#bbb09f',
    paveDeep='#968c7d',
    road='#767d84',         # 柏油馬路
    roadDeep='#5e656c',
    line='#f4efe2',         # 斑馬線／標線
    grass='#86a465',
    grassDeep='#627d46',
)

# 地板：連續溫潤奶油白與淺暖米格磚（無分隔線、無區框、無長條水溝蓋！）
HALL_21 = dict(
    tileA='#f3ede0',
    tileB='#e1d6be',
    grout='#c6bca5',
)

WALL_H = 2.08


# ------------------------------------------------------------------ compact 3-layer geometry helpers
def wbox(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=.06, bottom=False):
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


def fbox(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=.06):
    """flat-on-wall box (x along wall, y up, z protruding into room)"""
    return wbox(slot, sx, sy, sz, cx, cy, cz, mix, bottom=False)


def fbox_b(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=.06):
    """flat-on-wall box with bottom face (for hanging objects seen from below/side)"""
    return wbox(slot, sx, sy, sz, cx, cy, cz, mix, bottom=True)


def lay_on_wall(parts):
    """standing upright (z up, front -y) -> flat-drawn on a wall (y up, front +z into room)"""
    R = np.array([[1., 0., 0.], [0., 0., 1.], [0., -1., 0.]])
    return move(parts, R, (0, 0, 0))


def cyl_z(slot, r, h, n=24, cx=0.0, cy=0.0, cz=0.0, mix=.08, cap_top=True):
    """立柱/圓盤（z 朝上，大圓 >= 24 邊！）"""
    out = [S.lathe(slot, [(r, cz + h), (r, cz)], n, (cx, cy, 0), mix=mix)]
    if cap_top:
        out.append(S.dot(slot, (cx, cy), r, cz + h, n, mix * .6))
    return out


def lean_tiles(prim, z0, z1, holes=(), slot_a='tile', slot_b='tileB', grout='grout',
               pitch_u=.28, pitch_z=.14, shift=.5, seed=1):
    """質感清晰的錯縫白磁磚 backsplash（含底部不鏽鋼踢邊與頂部壓條）"""
    out = []
    us = prim.steps(1.2)
    out += K.sheet(prim, us, z0, z1, grout, holes, d=.0015, bend=False)
    if not LIGHT[0]:
        out += K.tiles(prim, z0, z1, 'subway', holes, seed=seed)
        return out
    rng = np.random.default_rng(seed)
    rows = max(int(round((z1 - z0) / pitch_z)), 1)
    h = (z1 - z0) / rows
    m = max(int(round(prim.L / pitch_u)), 1)
    w = prim.L / m
    gap = .011
    lift = .0065
    for r in range(rows):
        a, b = z0 + r * h + gap / 2, z0 + (r + 1) * h - gap / 2
        for i in range(-1, m + 1):
            x0 = (i + (shift if r % 2 else 0)) * w + gap / 2
            x1 = x0 + w - gap
            x0, x1 = max(x0, gap / 2), min(x1, prim.L - gap / 2)
            if x1 - x0 < .04:
                continue
            bits = [(x0, x1)]
            for q in holes:
                k = max(q.half(z) for z in (a, (a + b) / 2, b))
                if k:
                    k += .022
                    bits = [c for lo, hi in bits for c in ((lo, min(hi, q.u - k)), (max(lo, q.u + k), hi)) if c[1] - c[0] > .04]
            for lo, hi in bits:
                sl = slot_a if rng.random() < .68 else slot_b
                mix = rng.uniform(0, .14)
                out += hang(prim, [S.quad(sl, [(lo, a, lift), (hi, a, lift), (hi, b, lift), (lo, b, lift)], (0, 0, 1), mix)])
    return out


# ------------------------------------------------------------------ 3-layer Shaker counters & wood plank top
def shaker_door_part(w=.60, h=.29, panel='cabDoor', frame='cab', metal='metal', knob='knob'):
    """三層細節 Shaker 櫃門：外框 + 內凹門心板 + 不鏽鋼橫拉把手 + 兩顆小黃銅鉸鏈"""
    t = .052
    out = [
        *wbox(panel, w - t * 1.4, .012, h - t * 1.4, 0, -.004, .262, .05),
        # 四條立體框料（上下左右）
        *wbox(frame, w, .018, t, 0, -.008, .262 + h / 2 - t / 2, .06),
        *wbox(frame, w, .018, t, 0, -.008, .262 - h / 2 + t / 2, .10),
        *wbox(frame, t, .018, h - 2 * t, -w / 2 + t / 2, -.008, .262, .07),
        *wbox(frame, t, .018, h - 2 * t, w / 2 - t / 2, -.008, .262, .07),
        # 橫向圓潤把手 + 兩個支腳座
        *wbox(metal, .125, .014, .014, 0, -.026, .352, .04),
        *wbox(metal, .014, .016, .014, -.048, -.018, .352, .08),
        *wbox(metal, .014, .016, .014, .048, -.018, .352, .08),
        # 左右角落迷你鉸鏈
        *wbox(knob, .016, .012, .036, -w / 2 + .008, -.014, .328, .06),
        *wbox(knob, .016, .012, .036, -w / 2 + .008, -.014, .196, .06),
    ]
    return out


def add_shaker_doors(s, doors, panel='cabDoor', frame='cab', metal='metal'):
    for x, y, yaw, w in doors:
        cx, cy = s.xy(x, y)
        s.solid += move(shaker_door_part(w, .29, panel=panel, frame=frame, metal=metal), turn(math.radians(yaw)), (cx, cy, 0))


def wood_plank_top(s, x0, z0, x1, z1, n_planks=5, seed=21):
    """暖橡木前出餐檯的木紋板條與交錯接縫色差（貼平 TOP + .0008，絕不影響放東西與平整度！）"""
    rng = np.random.default_rng(seed)
    dz = (z1 - z0) / n_planks
    gap = .008
    z_top = TOP + .0024
    slots = ('woodPale', 'wainB', 'woodPale', 'wain')
    for i in range(n_planks):
        za, zb = z0 + i * dz + gap / 2, z0 + (i + 1) * dz - gap / 2
        # 交錯斷板接縫（更有實木拼接質感）
        cut_a = x0 + (x1 - x0) * (0.28 + 0.14 * ((i * 3) % 4))
        for xa, xb in ((x0 + .035, cut_a - .008), (cut_a + .008, x1 - .035)):
            p0, p1 = s.xy(xa, zb), s.xy(xb, za)
            sl = slots[int(rng.integers(0, len(slots)))]
            mx = float(rng.uniform(0.0, 0.16))
            s.solid.append(S.quad(sl, [(p0[0], p0[1], z_top), (p1[0], p0[1], z_top), (p1[0], p1[1], z_top), (p0[0], p1[1], z_top)], (0, 0, 1), mx))
        # 深木溝縫襯底線（只在木板之間）
        if i < n_planks - 1:
            ga, gb = s.xy(x0 + .03, z0 + (i + 1) * dz), s.xy(x1 - .03, z0 + (i + 1) * dz)
            s.solid.append(S.quad('woodDark', [(ga[0], ga[1] - .004, z_top - .0006), (gb[0], gb[1] - .004, z_top - .0006), (gb[0], gb[1] + .004, z_top - .0006), (ga[0], ga[1] + .004, z_top - .0006)], (0, 0, 1), .25))


def ss_counter_details(s, x0, z0, x1, z1, wall='t'):
    """不鏽鋼備料檯的板面拼接縫 + 靠牆 4.5cm 擋水條（upstand）"""
    z_top = TOP + .0022
    if wall in ('t',):
        a, b = s.xy(x0 + .02, z0 + .04), s.xy(x1 - .02, z0 + .04)
        s.solid += wbox('metal', abs(b[0] - a[0]), .032, .048, (a[0] + b[0]) / 2, a[1], TOP + .024, .06)
        s.solid += wbox('topDeep', abs(b[0] - a[0]), .036, .010, (a[0] + b[0]) / 2, a[1], TOP + .049, .14)
        for cx in range(int(x0) + 1, int(x1)):
            if cx % 2 == 0:
                p0, p1 = s.xy(cx, z1 - .02), s.xy(cx, z0 + .06)
                s.solid.append(S.quad('topDeep', [(p0[0] - .004, p0[1], z_top), (p0[0] + .004, p0[1], z_top), (p0[0] + .004, p1[1], z_top), (p0[0] - .004, p1[1], z_top)], (0, 0, 1), .18))
    elif wall == 'l':
        a, b = s.xy(x0 + .04, z1 - .02), s.xy(x0 + .04, z0 + .02)
        s.solid += wbox('metal', .032, abs(b[1] - a[1]), .048, a[0], (a[1] + b[1]) / 2, TOP + .024, .06)
        s.solid += wbox('topDeep', .036, abs(b[1] - a[1]), .010, a[0], (a[1] + b[1]) / 2, TOP + .049, .14)
        for cz in range(int(z0) + 1, int(z1)):
            if cz % 2 == 0:
                p0, p1 = s.xy(x0 + .06, cz), s.xy(x1 - .02, cz)
                s.solid.append(S.quad('topDeep', [(p0[0], p0[1] - .004, z_top), (p1[0], p0[1] - .004, z_top), (p1[0], p0[1] + .004, z_top), (p0[0], p0[1] + .004, z_top)], (0, 0, 1), .18))
    elif wall == 'r':
        a, b = s.xy(x1 - .04, z1 - .02), s.xy(x1 - .04, z0 + .02)
        s.solid += wbox('metal', .032, abs(b[1] - a[1]), .048, a[0], (a[1] + b[1]) / 2, TOP + .024, .06)
        s.solid += wbox('topDeep', .036, abs(b[1] - a[1]), .010, a[0], (a[1] + b[1]) / 2, TOP + .049, .14)
        for cz in range(int(z0) + 1, int(z1)):
            if cz % 2 == 0:
                p0, p1 = s.xy(x0 + .02, cz), s.xy(x1 - .06, cz)
                s.solid.append(S.quad('topDeep', [(p0[0], p0[1] - .004, z_top), (p1[0], p0[1] - .004, z_top), (p1[0], p0[1] + .004, z_top), (p0[0], p0[1] + .004, z_top)], (0, 0, 1), .18))


# ------------------------------------------------------------------ hero prop: 3-layer 拉到一半的鐵捲門 + 實連接遮雨棚
def rolling_shutter_half(w=2.02, z0=.56, z1=1.74, open_to=1.16):
    """flat-on-wall HERO PROP（完整封住 TH=0.16 牆厚）：
    三層細節：① 外形（半開波紋門片＋厚實捲門箱）② 結構（U 型鋼軌、牆厚封框、安裝角鐵架、底桿加強槽）
    ③ 小零件（兩排鉚釘釘頭、轉軸蓋、左右手拉凹槽、中央黃銅鎖孔蓋、防撞橡膠條）"""
    out = []
    cz_mid = -TH / 2
    # 完整封閉牆厚 TH=0.16 的不鏽鋼窗台、左右門框與上框
    out.append(S.quad('metal', [(-w / 2 - .03, z0, -TH - .01), (w / 2 + .03, z0, -TH - .01), (w / 2 + .03, z0, .042), (-w / 2 - .03, z0, .042)], (0, 1, 0), .05))
    out += fbox('metal', w + .14, .036, TH + .062, 0, z0 - .016, cz_mid + .016, .08)
    out += fbox('topDeep', w + .16, .012, .022, 0, z0 - .004, .050, .14)
    for sx in (-1, 1):
        jx = sx * (w / 2 + .004)
        out.append(S.quad('capDeep', [(jx, z0, .012 if sx < 0 else -TH - .004), (jx, z0, -TH - .004 if sx < 0 else .012), (jx, z1, -TH - .004 if sx < 0 else .012), (jx, z1, .012 if sx < 0 else -TH - .004)], (-sx, 0, 0), .18))
    out.append(S.quad('capDeep', [(-w / 2, z1, .012), (w / 2, z1, .012), (w / 2, z1, -TH - .004), (-w / 2, z1, -TH - .004)], (0, -1, 0), .20))

    # 上方鐵捲門箱（三層：烤漆鋼箱體 + 上下壓邊鋼角條 + 暖陶橘飾帶 + 兩端軸承法蘭盤 + 鉚釘）
    box_h, box_d = .24, .24
    out += fbox('metal', w + .16, box_h, box_d, 0, z1 + box_h / 2 - .01, .006, .08)
    out += fbox('capDeep', w + .18, .032, box_d + .024, 0, z1 - .004, .006, .14)
    out += fbox('capDeep', w + .18, .026, box_d + .018, 0, z1 + box_h - .012, .006, .12)
    out += fbox('cloth', w + .12, .036, .016, 0, z1 + box_h - .062, .128, .05)
    for sx in (-1, 1):
        out += fbox('iron', .052, box_h + .024, box_d + .028, sx * (w / 2 + .072), z1 + box_h / 2 - .01, .006, .18)
        # 捲軸側蓋螺栓（大圓 24 邊縮小用 12 邊）
        out += [S.dot('knob', (0, 0), .028, .014, 12, .04)] if False else fbox('knob', .018, .052, .052, sx * (w / 2 + .104), z1 + box_h / 2 - .01, .02, .04)
        # 牆面 L 型角鐵安裝架
        out += fbox('iron', .060, .14, .032, sx * (w / 2 + .110), z1 + .06, .020, .20)
    # 捲門箱前緣一排鉚釘釘頭
    for rx in np.linspace(-w * .46, w * .46, 7):
        out += fbox('iron', .016, .016, .012, float(rx), z1 + .046, .128, .22)

    # 兩側 U 型鋼軌 + 牆面鎖固螺栓
    track_h = z1 - z0
    for sx in (-1, 1):
        tx = sx * (w / 2 + .024)
        out += fbox('metalDark', .056, track_h, .082, tx, z0 + track_h / 2, .018, .12)
        out += fbox('iron', .018, track_h - .02, .028, sx * (w / 2 - .002), z0 + track_h / 2, .008, .20)
        for bz in (.68, 1.00, 1.32, 1.62):
            out += fbox('knob', .016, .016, .016, sx * (w / 2 + .034), bz, .060, .06)

    # 半開波紋鐵捲門片（交替亮銀／霧藍灰 + 深凹縫，手機遠近都超清楚）
    sh_h = z1 - open_to
    n_slats = Q(12, 9)
    dh = sh_h / n_slats
    out.append(S.quad('iron', [(-w / 2, open_to + .01, -.048), (w / 2, open_to + .01, -.048), (w / 2, z1, -.048), (-w / 2, z1, -.048)], (0, 0, 1), .18))
    out.append(S.quad('iron', [(w / 2, open_to + .01, -.076), (-w / 2, open_to + .01, -.076), (-w / 2, z1, -.076), (w / 2, z1, -.076)], (0, 0, -1), .20))
    for i in range(n_slats):
        y0 = open_to + i * dh + .004
        y1 = open_to + (i + 1) * dh - .004
        sl = 'metal' if i % 2 == 0 else 'metalDark'
        mx = .02 if i % 2 == 0 else .14
        out.append(S.quad(sl, [(-w / 2, y0, -.008), (w / 2, y0, -.008), (w / 2, y1, -.024), (-w / 2, y1, -.024)], (0, .24, .97), mx))
        out.append(S.quad('iron', [(-w / 2, y0 - .004, -.046), (w / 2, y0 - .004, -.046), (w / 2, y0, -.008), (-w / 2, y0, -.008)], (0, -.85, .52), .22))
        out.append(S.quad(sl, [(w / 2, y0, -.104), (-w / 2, y0, -.104), (-w / 2, y1, -.088), (w / 2, y1, -.088)], (0, .24, -.97), mx + .04))

    # 加厚底桿 T-bar + 橡膠緩衝條 + 左右手拉握把 + 中央黃銅鎖孔蓋
    bar_h = .058
    out += fbox('capDeep', w + .01, bar_h, .118, 0, open_to + bar_h / 2 - .006, -.056, .16)
    out += fbox('metal', w + .004, .018, .126, 0, open_to + bar_h - .010, -.056, .04)
    out += fbox('iron', w + .006, .012, .110, 0, open_to - .008, -.056, .28)
    for hx in (-w * .28, w * .28):
        out += fbox('iron', .140, .024, .022, hx, open_to + .022, .005, .26)
        out += fbox('metal', .120, .010, .012, hx, open_to + .034, .010, .08)
    out += fbox('gold', .082, .042, .026, 0, open_to + .026, .005, .04)
    out += fbox('iron', .016, .022, .030, 0, open_to + .024, .009, .28)
    return out


def connected_striped_awning(w=2.26, d=.42, drop=.14, n=9, slots=('cloth', 'trim')):
    """flat-on-wall（掛於外牆 other_side，d=0 緊貼牆面！）：
    三層細節遮雨棚：牆面固定橫梁＋斜撐三角鐵臂（緊接牆面不浮空！）＋雙色帆布斜棚＋荷葉垂邊裙"""
    out = []
    # ① 緊貼牆面的固定木／鋼橫梁
    out += fbox_b('capDeep', w + .06, .055, .048, 0, .005, .024, .14)
    # ② 三支斜撐鐵臂（接牆面到棚前緣，絕不浮空！）
    for bx in (-w * .44, 0.0, w * .44):
        out += [
            post('iron', (bx, -.18, .015), (bx, -drop * .90, d - .02), .012, .010, 10, k=2, mix=.18),
            post('iron', (bx, -.02, .015), (bx, -.18, .015), .014, .014, 10, k=2, mix=.16),
        ]
    # ③ 條紋帆布斜面＋前垂邊
    sw = w / n
    for i in range(n):
        sl = slots[i % len(slots)]
        x0, x1 = -w / 2 + i * sw, -w / 2 + (i + 1) * sw
        out.append(S.quad(sl, [(x0, .028, .018), (x1, .028, .018), (x1, -drop, d), (x0, -drop, d)], (0, .92, .38), .05))
        # 前緣垂布＋底側深色布邊
        out.append(S.quad(sl, [(x0, -drop - .072, d), (x1, -drop - .072, d), (x1, -drop, d), (x0, -drop, d)], (0, 0, 1), .10))
        out.append(S.quad(sl, [(x0, -drop - .072, d - .006), (x1, -drop - .072, d - .006), (x1, -drop, d - .006), (x0, -drop, d - .006)], (0, 0, -1), .20))
    # ④ 左右側三角帆布端板（讓側面封閉紮實！）
    for sx in (-1, 1):
        px = sx * (w / 2 + .004)
        out.append(cap('cloth', [(px, .028, .018), (px, -drop, d), (px, -drop - .06, d), (px, -drop - .06, .018)], (sx, 0, 0), .16))
    return out


def shutter_pull_hook(h=1.08):
    """standing（origin 在低台階地面）：靠牆放置的鐵捲門拉桿鉤棍（含橡膠防滑底座與掛牆圓環）"""
    return [
        *cyl_z('iron', .022, .028, 12, 0, 0, 0, .18),
        post('cloth', (0, 0, .025), (0, .005, .24), .017, .016, 12, k=2, mix=.06),
        post('metalDark', (0, .005, .24), (0, .022, h), .012, .011, 12, k=2, mix=.10),
        post('metal', (0, .022, h), (0, -.045, h + .035), .011, .009, 10, k=2, mix=.04),
        post('metal', (0, -.045, h + .035), (0, -.068, h - .025), .009, .008, 10, k=2, mix=.06),
    ]


# ------------------------------------------------------------------ 3-layer wall props (ZERO text, sculpted 3D relief!)
def morning_clock(r=.118):
    """flat-on-wall: 28 邊正圓懷舊掛鐘（指針停在 7:15 AM），含外鋼圈、階梯內框、12 刻度、黃銅中軸"""
    out = [
        S.dot('capDeep', (0, 0), r, .016, 28, .10),
        S.dot('metal', (0, 0), r - .008, .022, 28, .04),
        S.dot('trim', (0, 0), r - .020, .026, 28, .0),
    ]
    for i in range(12):
        a = i * math.tau / 12
        thick = .010 if i % 3 == 0 else .006
        r0 = r * (.60 if i % 3 == 0 else .68)
        out.append(S.line('slate', [(math.cos(a) * r0, math.sin(a) * r0), (math.cos(a) * (r * .80), math.sin(a) * (r * .80))], thick, .029, .0))
    # 7:15 AM
    out.append(S.line('iron', [(0, 0), (-r * .26, -r * .42)], .014, .032, .0))
    out.append(S.line('cloth', [(0, 0), (r * .60, 0)], .011, .034, .0))
    out.append(S.dot('gold', (0, 0), .018, .036, 16, .0))
    return out


def wall_sconce_lamp():
    """flat-on-wall: 鵝頸壁掛銅燈（28 邊正圓罩朝下發光！穩穩鎖在後牆 0.90m，844×390 完全不切邊）"""
    # lathe 為 z 朝上 → Rx(+90°) 轉成 flat-on-wall 的 y 朝上（燈口朝 -y 下方、燈頸朝 +y）
    Rx = np.array([[1., 0., 0.], [0., 0., 1.], [0., -1., 0.]])
    # 在 standing 座標：燈頂 z=+.05，燈罩下緣 z=-.03，燈泡 z=-.035 → Rx 後燈頂 y=+.05、開口朝 -y 下方！
    # Wait: Rx @ (0, 0, z) = (0, z, 0) -> y = z! So z=+0.05 -> y=+0.05 (top), z=-0.03 -> y=-0.03 (bottom)!
    shade_local = [
        S.lathe('lamp', [(0, .052), (.036, .042), (.098, -.016), (.110, -.026), (.094, -.032), (.028, -.004)], 28, mix=.06),
        S.lathe('knob', [(.028, .056), (.030, .036), (.014, .062)], 20, mix=.04),
        S.blob('bulb', (0, 0, -.036), (.038, .038, .036), 16, 10, low=-.4, mix=.0),
    ]
    # flat-on-wall 座標：x=水平、y=垂直向上、z=朝室內凸出
    shade_p = move(shade_local, Rx, (0, -.022, .162))
    base_p = [
        S.dot('capDeep', (0, .02), .056, .016, 28, .12),
        S.dot('knob', (0, .02), .038, .024, 24, .06),
        post('iron', (0, .02, .024), (0, .062, .112), .012, .010, 12, k=2, mix=.14),
        post('iron', (0, .062, .112), (0, .040, .162), .010, .010, 12, k=2, mix=.14),
    ]
    return base_p + shade_p


def breakfast_menu_slate(w=.74, h=.46):
    """flat-on-wall: 三層立體純圖形菜單黑板（厚胡桃木外框＋黃銅護角＋立體吐司／荷包蛋／蘿蔔糕浮雕，零文字！）"""
    out = S.framed(w, h, .026, .030, slot='woodDark', face='slate', mix=.08)
    z = .020
    # 黃銅四隅 L 型護角
    for sx in (-1, 1):
        for sy in (-1, 1):
            out += fbox('knob', .052, .016, .014, sx * (w / 2 - .030), sy * (h / 2 - .014), z + .008, .05)
            out += fbox('knob', .016, .052, .014, sx * (w / 2 - .014), sy * (h / 2 - .030), z + .008, .05)
    # 頂部旭日標題條（立體凸起）
    out += fbox('gold', .066, .036, .014, -w * .30, h * .28, z + .006, .03)
    out.append(S.line('bulb', [(-w * .17, h * .28), (w * .32, h * .28)], .022, z + .004, .0))
    # 第一列：立體烤吐司（金黃酥邊＋奶白心＋兩道烘烤紋）
    out += fbox('crisp', .082, .072, .012, -w * .30, .058, z + .006, .08)
    out += fbox('gold', .066, .056, .015, -w * .30, .058, z + .009, .02)
    out.append(S.line('chalk', [(-w * .17, .058), (w * .28, .058)], .016, z + .003, .04))
    # 第二列：立體荷包蛋（24 邊蛋白圓片＋半圓立體蛋黃）
    out.append(S.dot('chalk', (-w * .30, -.058), .044, z + .005, 24, .0))
    out.append(S.blob('gold', (-w * .30, -.058, z + .008), (.022, .022, .014), 16, 8, low=0, mix=.0))
    out.append(S.line('chalk', [(-w * .17, -.058), (w * .23, -.058)], .016, z + .003, .04))
    # 第三列：立體蘿蔔糕方塊（雙層疊塊焦邊）
    out += fbox('petalA', .068, .048, .012, -w * .30, -.162, z + .006, .06)
    out += fbox('crisp', .068, .012, .015, -w * .30, -.182, z + .009, .08)
    out.append(S.line('chalk', [(-w * .17, -.162), (w * .26, -.162)], .016, z + .003, .04))
    return out


def sunrise_emblem_sign(r=.21):
    """flat-on-wall: 三層立體「早安晨陽」圓形招牌（28 邊正圓木框＋黃銅壓環＋凸出旭日與放射光線＋剪影煎台，零文字！）"""
    out = [
        S.dot('woodDark', (0, 0), r, .022, 28, .12),
        S.dot('knob', (0, 0), r - .014, .028, 28, .06),
        S.dot('trim', (0, 0), r - .028, .034, 28, .0),
    ]
    z = .038
    # 立體半圓旭日
    ang = np.linspace(0, math.pi, 18)
    pts = [(-r * .44, -.028, z + .006)] + [(float(math.cos(a) * r * .44), float(-.028 + math.sin(a) * r * .44), z + .006) for a in ang]
    out.append(cap('gold', pts, (0, 0, 1), .02))
    out += fbox('ember', r * .88, .014, .010, 0, -.036, z + .004, .04)
    # 5 道立體光芒
    for a in np.linspace(math.pi * .16, math.pi * .84, 5):
        out.append(S.line('ember', [(math.cos(a) * r * .52, -.028 + math.sin(a) * r * .52), (math.cos(a) * r * .68, -.028 + math.sin(a) * r * .68)], .012, z + .005, .0))
    # 煎台底座與兩顆小黃銅釘
    out += fbox('capDeep', r * 1.15, .024, .012, 0, -.062, z + .005, .08)
    out += fbox('cloth', r * .86, .018, .010, 0, -.100, z + .004, .04)
    for sx in (-1, 1):
        out.append(S.dot('knob', (sx * r * .66, -.01), .012, z + .004, 10, .02))
    return out


def steel_bag_shelf(w=.86):
    """flat-on-wall: 三層不鏽鋼壁架（折邊前唇＋L 支架＋黃銅螺絲＋折平牛皮紙袋＋三層調味瓶罐，非食材！）"""
    out = fbox_b('metal', w, .028, .17, 0, 0, .085, .08)
    out += fbox('topDeep', w + .01, .014, .016, 0, .018, .165, .10)
    for bx in (-w * .38, w * .38):
        out += fbox_b('metalDark', .024, .11, .14, bx, -.068, .070, .14)
        out += fbox('knob', .016, .016, .012, bx, -.088, .016, .06)
    # 折平牛皮紙袋疊（含束帶與摺角）
    out += fbox_b('rope', .22, .13, .12, -w * .24, .078, .085, .08)
    out += fbox('woodPale', .222, .016, .122, -w * .24, .134, .085, .04)
    out += fbox('woodDark', .018, .136, .126, -w * .24, .078, .085, .14)
    # 兩支素色調味瓶＋金屬椒鹽罐
    out += move(lay_on_wall([S.lathe('woodDark', [(0, .16), (.011, .16), (.011, .12), (.024, .10), (.024, 0), (0, 0)], 16, mix=.08),
                             S.lathe('cloth', [(.0245, .08), (.0245, .04)], 16, mix=.04)]), np.eye(3), (w * .10, .014, .085))
    out += move(lay_on_wall([S.lathe('metalDark', [(0, .14), (.010, .14), (.010, .10), (.022, .085), (.022, 0), (0, 0)], 16, mix=.08),
                             S.lathe('knob', [(.0225, .07), (.0225, .038)], 16, mix=.04)]), np.eye(3), (w * .24, .014, .085))
    out += move(lay_on_wall([S.lathe('trim', [(0, .072), (.026, .072), (.028, 0), (0, 0)], 16, mix=.06),
                             S.lathe('iron', [(0, .086), (.026, .084), (.028, .072)], 16, mix=.12)]), np.eye(3), (w * .37, .014, .085))
    return out


def takeout_cup_shelf(w=.74):
    """flat-on-wall: 三層暖木壁架（倒扣 24 邊外帶紙杯疊＋杯蓋盒＋掛桿擦拭毛巾，非食材！）"""
    out = fbox_b('wood', w, .030, .16, 0, 0, .08, .08)
    out += fbox('woodDark', w + .01, .012, .018, 0, .018, .155, .12)
    for bx in (-w * .36, w * .36):
        out += fbox_b('capDeep', .024, .10, .12, bx, -.062, .060, .14)
        out += fbox('knob', .014, .014, .012, bx, -.084, .016, .05)
    # 24 邊外帶紙杯疊（高、中兩疊）
    for dx, hh in ((-.19, .18), (-.05, .12)):
        out += move(lay_on_wall([
            S.lathe('trim', [(0, hh), (.033, hh), (.037, 0), (0, 0)], 24, mix=.05),
            S.lathe('cloth', [(.0355, hh * .50), (.0365, hh * .26)], 24, mix=.04),
            S.lathe('woodDark', [(.039, .012), (.039, 0)], 24, mix=.12),
        ]), np.eye(3), (dx, .015, .08))
    # 素色杯蓋收納盒
    out += fbox_b('rope', .17, .080, .11, .16, .055, .08, .08)
    out += fbox('trim', .15, .016, .09, .16, .098, .08, .04)
    # 架底小黃銅毛巾桿＋垂掛陶橘擦拭布
    out.append(post('knob', (-.18, -.075, .085), (.18, -.075, .085), .008, .008, 10, k=2))
    out += fbox_b('cloth', .19, .11, .018, .0, -.130, .088, .06)
    out += fbox('trim', .192, .018, .020, .0, -.170, .088, .03)
    return out


def wall_fan_detail(r=.155):
    """flat-on-wall: 三層細節 32 邊壁掛小電扇（圓底盤＋關節臂＋鐵絲外罩環＋12 條放射護網＋3 葉片＋銘牌蓋）"""
    out = [
        S.dot('capDeep', (0, -.04), .058, .018, 24, .12),
        S.dot('metal', (0, -.04), .042, .024, 24, .04),
        post('iron', (0, -.04, .024), (0, .01, .090), .015, .013, 12, k=2, mix=.16),
        S.dot('metalDark', (0, .01), .052, .088, 24, .12),
        # 32 邊正圓護罩外環＋內環＋12 根放射鐵絲
        S.ring2('metal', (0, .01), r, .014, .106, mix=.04, n=32),
        S.ring2('capDeep', (0, .01), r * .62, .008, .112, mix=.08, n=28),
    ]
    for i in range(12):
        a = i * math.tau / 12
        out.append(S.line('metalDark', [(math.cos(a) * .030, .01 + math.sin(a) * .030), (math.cos(a) * r, .01 + math.sin(a) * r)], .005, .110, .12))
    # 3 片飽滿扇葉（確實接合到中央馬達殼，近看角度俐落！）
    for i in range(3):
        a = i * math.tau / 3 + .35
        ca, sa = math.cos(a), math.sin(a)
        px, py = -sa, ca
        c0 = (ca * .022, .01 + sa * .022)
        c1 = (ca * (r * .78), .01 + sa * (r * .78))
        out.append(S.quad('water', [
            (c0[0] - px * .018, c0[1] - py * .018, .098),
            (c1[0] - px * .042, c1[1] - py * .042, .100),
            (c1[0] + px * .038, c1[1] + py * .038, .096),
            (c0[0] + px * .018, c0[1] + py * .018, .096),
        ], (0, 0, 1), .05))
    out.append(S.dot('cloth', (0, .01), .040, .116, 24, .04))
    out.append(S.dot('knob', (0, .01), .016, .120, 16, .02))
    return out


def kraft_bag_bundle(w=.24, d=.16, h=.22):
    """standing: 三層細節牛皮紙袋捆（底墊木板＋多層折褶紙袋體＋束繩＋頂部折蓋）"""
    return [
        *wbox('woodDark', w + .04, d + .04, .020, 0, 0, .010, .14),
        *wbox('rope', w, d, h * .48, 0, 0, .020 + h * .24, .08),
        *wbox('woodPale', w + .006, d + .006, .016, 0, 0, .020 + h * .49, .05),
        *wbox('rope', w * .96, d * .96, h * .42, 0, 0, .020 + h * .71, .06),
        *wbox('woodPale', w * .92, d * .92, .022, 0, 0, .020 + h * .93, .03),
        *wbox('woodDark', w + .012, .016, h + .010, 0, 0, .020 + h * .46, .12),
        *wbox('woodDark', .016, d + .012, h + .010, 0, 0, .020 + h * .46, .12),
    ]


def steel_oil_can(h=.25):
    """standing: 三層細節角落不鏽鋼油桶（捲邊頂蓋＋加強壓肋＋螺牙倒油嘴＋拱形圓提把）"""
    return [
        *wbox('metal', .20, .15, h, 0, 0, h / 2, .08),
        *wbox('metalDark', .208, .158, .018, 0, 0, .012, .14),
        *wbox('metalDark', .208, .158, .018, 0, 0, h * .50, .12),
        *wbox('metalDark', .208, .158, .020, 0, 0, h - .008, .10),
        *cyl_z('knob', .030, .034, 16, .048, 0, h, .05),
        *cyl_z('cloth', .022, .014, 16, .048, 0, h + .034, .06),
        post('iron', (-.065, 0, h), (-.055, 0, h + .046), .010, .010, 8, k=2),
        post('iron', (-.055, 0, h + .046), (.010, 0, h + .046), .010, .010, 8, k=2),
        post('iron', (.010, 0, h + .046), (.016, 0, h), .010, .010, 8, k=2),
    ]


def shop_broom(h=.88, lean=6):
    """standing: 三層細節無閃爍掃把（木柄＋頂部掛孔套＋金屬鐵箍＋分層刷毛束＋麻繩綁帶）"""
    out = [
        post('woodPale', (0, 0, .20), (0, 0, h), .012, .011, 12, k=2, mix=.06),
        *cyl_z('cloth', .015, .065, 12, 0, 0, h - .055, .05),
        # 刷毛頭（分層寬扁梯形 + 頂部獨立凸出鐵箍，絕不共面閃爍！）
        *wbox('gold', .18, .042, .12, 0, 0, .06, .08),
        *wbox('crisp', .15, .048, .036, 0, 0, .126, .10),
        *wbox('metal', .095, .054, .038, 0, 0, .165, .06),
        *wbox('rope', .052, .046, .036, 0, 0, .200, .08),
    ]
    a = math.radians(lean)
    ca, sa = math.cos(-a), math.sin(-a)
    Rx = np.array([[1., 0., 0.], [0., ca, -sa], [0., sa, ca]])
    return move(out, Rx, (0, 0, 0))


def dustpan(w=.22):
    """standing: 靠在掃把旁的小金屬簸箕"""
    return [
        *wbox('metal', w, .16, .014, 0, 0, .007, .08),
        *wbox('metalDark', w, .018, .095, 0, .072, .048, .12),
        *wbox('metalDark', .018, .16, .072, -w / 2 + .009, 0, .036, .12),
        *wbox('metalDark', .018, .16, .072, w / 2 - .009, 0, .036, .12),
        post('cloth', (0, .076, .09), (0, .088, .58), .012, .012, 10, k=2, mix=.06),
    ]


def morning_easel(h=.56, w=.34):
    """standing: 三層細節門口摺疊木黑板（立體旭日吐司荷包蛋粉筆圖＋黃銅側鏈＋腳墊，零文字！）"""
    f = S.framed(w, h, .022, .026, slot='wood', face='slate', mix=.06)
    z = .018
    f += [
        cap('gold', [(-.088, .042, z), (.088, .042, z), (.062, .118, z), (0, .152, z), (-.062, .118, z)], (0, 0, 1), .02),
        S.line('chalk', [(-.098, .025), (.098, .025)], .014, z + .002, .0),
        S.dot('chalk', (-.065, -.068), .038, z + .002, 24, .0),
        S.dot('gold', (-.065, -.068), .018, z + .004, 14, .0),
        S.line('chalk', [(-.005, -.068), (.098, -.068)], .014, z + .002, .04),
        S.line('chalk', [(-.098, -.162), (.088, -.162)], .012, z + .002, .06),
    ]
    a = math.radians(14)
    ca, sa = math.cos(-a), math.sin(-a)
    Rx_f = np.array([[1., 0., 0.], [0., ca, -sa], [0., sa, ca]])
    ca2, sa2 = math.cos(a), math.sin(a)
    Rx_b = np.array([[1., 0., 0.], [0., ca2, -sa2], [0., sa2, ca2]])
    Rf = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    out = (
        move(f, Rx_f @ Rf, (0, -.068, h / 2))
        + move(wbox('wood', w, .018, h, 0, 0, 0, .10), Rx_b, (0, .068, h / 2))
        + wbox('woodDark', w * .96, .062, .026, 0, 0, h * .985, .10)
    )
    # 側邊黃銅折鏈＋止滑腳墊
    for sx in (-1, 1):
        out.append(post('knob', (sx * w * .48, -.092, h * .28), (sx * w * .48, .092, h * .28), .005, .005, 6, k=2))
        out += wbox('iron', .032, .032, .016, sx * w * .42, -.128, .008, .22)
        out += wbox('iron', .032, .032, .016, sx * w * .42, .128, .008, .22)
    return out


def pickup_mat_flush(w=.58):
    """standing（origin 在前排櫃檯外緣地面）：貼平於出餐口 P 的三層取餐墊（絕不穿插前緣圓角！）"""
    out = []
    # 外框陶橘皮革墊 + 奶白內襯 + 金黃識別壓條 + 四角小釘釦
    out += wbox('cloth', w, .44, .008, 0, .35, TOP + .004, .04)
    out += wbox('trim', w - .055, .385, .010, 0, .35, TOP + .0055, .02)
    out += wbox('gold', w - .14, .046, .011, 0, .20, TOP + .0068, .02)
    for sx in (-1, 1):
        for dy in (.16, .54):
            out.append(S.dot('knob', (sx * (w / 2 - .022), dy), .012, TOP + .009, 10, .03))
    # 櫃檯前垂直裙板上的平整雙色條紋（嚴格放在圓角以下 z = TOP - 0.145..TOP - 0.068，y = -0.008，絕無 Z-fighting！）
    n = 5
    for i in range(n):
        c = 'cloth' if i % 2 == 0 else 'trim'
        x0 = -w / 2 + w * i / n
        x1 = -w / 2 + w * (i + 1) / n
        out.append(S.quad(c, [(x0, -.008, TOP - .145), (x1, -.008, TOP - .145), (x1, -.008, TOP - .068), (x0, -.008, TOP - .068)], (0, -1, 0), .05))
    return out


# ------------------------------------------------------------------ soft mullion-sliced morning sunbeams (早晨斜陽)
def morning_sunbeam(s, p, u, w, z0, z1, to=(.85, -.38), panes=1):
    """從開口灑進室內地板的柔和斜射晨光（依窗格分段切出光束，像真實晨光穿透窗框灑落地板！）"""
    t, n = p.dirs(np.array(u))
    o = p.at(np.array(u), 0.)
    pw = w / panes
    for i in range(panes):
        a = -w / 2 + i * pw + .055
        b = -w / 2 + (i + 1) * pw - .055
        q = [(a, z0), (b, z0), (b, z1), (a, z1)]
        s.glass.append(S.quad('bulb', [(*(o + t[:2] * (x + y * to[1]) + n[:2] * (y * to[0])), .0030) for x, y in q], (0, 0, 1), .0))


def corner_post(h=WALL_H + .038, w=.195):
    """與 WALL_H 精準齊平的霧灰藍轉角鋼柱（三層：基腳套環＋柱身＋柱頂帽蓋）"""
    return [
        *wbox('capDeep', w + .036, w + .036, .085, 0, 0, .0425, .14),
        *wbox('cap', w, w, h, 0, 0, h / 2, .10),
        *wbox('capDeep', w + .040, w + .040, .052, 0, 0, h - .016, .14),
        *wbox('metal', w + .018, w + .018, .016, 0, 0, h - .065, .04),
    ]


def front_corner_cap(h=.34, w=.19):
    """前側斜切角收邊矮柱（與 LOW=.34 coping 平齊無縫接合！）"""
    return [
        *wbox('cap', w, w, h, 0, 0, h / 2, .10),
        *wbox('capDeep', w + .032, w + .032, .038, 0, 0, h - .012, .14),
    ]


def grounded_street_lamp(h=1.54):
    """三層細節街燈：八角石基座＋圓錐金屬桿＋玻璃燈籠罩（24 邊帽蓋）"""
    out = S.street_lamp(h)
    out += cyl_z('paveDeep', .14, .065, 24, 0, 0, 0, .14)
    out += cyl_z('iron', .09, .045, 16, 0, 0, .065, .16)
    return out


def grounded_bench(w=.86):
    """三層細節木長椅：三片有縫木板＋深木橫樑＋鑄鐵迴圈腳座＋黃銅螺栓"""
    out = []
    for dy in (-.085, 0.0, .085):
        out += wbox('woodPale' if dy == 0 else 'wood', w, .072, .028, 0, dy, .295, .06)
        for sx in (-w * .38, w * .38):
            out += wbox('knob', .014, .014, .008, sx, dy, .312, .03)
    for sx in (-w * .38, w * .38):
        out += wbox('iron', .036, .24, .032, sx, 0, .265, .16)
        out += wbox('iron', .034, .038, .25, sx, -.095, .125, .18)
        out += wbox('iron', .034, .038, .25, sx, .095, .125, .18)
        out += wbox('iron', .042, .27, .018, sx, 0, .009, .20)
    return out


def rich_pot_plant(s_scale=.86, seed=3):
    """全店唯一一盆盆栽（嚴格 <= 1！）：24 邊陶土花盆＋托盤＋深色土面＋自然向外舒展的雙面弧形葉片（對齊 4-2！）"""
    out = [
        *cyl_z('potDeep', .165, .026, 24, 0, 0, 0, .16),
        S.lathe('pot', [(0, .22 * s_scale), (.145 * s_scale, .22 * s_scale), (.155 * s_scale, .19 * s_scale), (.125 * s_scale, .024), (0, .024)], 24, mix=.10),
        S.lathe('potDeep', [(.158 * s_scale, .225 * s_scale), (.158 * s_scale, .195 * s_scale)], 24, mix=.12),
        S.dot('woodDark', (0, 0), .130 * s_scale, .222 * s_scale, 24, .18),
    ]
    # 使用自然舒展的弧形葉片（上下雙層交叉，非綠球團！）
    for tier, (n_leaf, h_base, L_len, w_leaf, droopy) in enumerate(((6, .22, .30, .078, .12), (5, .25, .22, .062, .20))):
        for i in range(n_leaf):
            a = i * math.tau / n_leaf + tier * .55 + seed * .12
            ca, sa = math.cos(a), math.sin(a)
            pa, pb = -sa, ca
            sl = ('leaf', 'leafB', 'leafDark')[(i + tier) % 3]
            r0, r1, r2 = .02, L_len * .52, L_len
            z0 = h_base * s_scale
            z1 = z0 + droopy * s_scale + .06 * s_scale
            z2 = z0 + droopy * s_scale * .45
            p0 = (ca * r0, sa * r0, z0)
            p1l = (ca * r1 - pa * w_leaf * s_scale, sa * r1 - pb * w_leaf * s_scale, z1)
            p1r = (ca * r1 + pa * w_leaf * s_scale, sa * r1 + pb * w_leaf * s_scale, z1)
            p2 = (ca * r2, sa * r2, z2)
            # 葉片頂面＋底面（雙面確保不漏背）
            out.append(S.quad(sl, [p0, p1r, p2, p1l], (0, 0, 1), .06))
            out.append(S.quad('leafDark', [p0, p1l, p2, p1r], (0, 0, -1), .20))
    return out


# ------------------------------------------------------------------ neighbor closed-shutter shops (3-layer street storytelling!)
def neighbor_closed_shop(s, x0, x1, z0, z1, h=1.55, wall_slot='wallDeep', shut_slot='water', yaw_dir='right', style=0):
    """三層細節隔壁未開門小店：磚造基座＋左右壁柱＋女兒牆壓頂＋關緊波紋鐵捲門（含捲門箱/鋼軌/底桿鎖孔/小遮棚/招牌空框）"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    sign = 1 if yaw_dir == 'right' else -1
    fx = cx + sign * (sx / 2 + .014)
    n_dir = (sign, 0, 0)
    out = []
    # 主體與屋頂女兒牆壓頂
    out += wbox(wall_slot, sx, sy, h, cx, cy, z + h / 2, .12)
    out += wbox('brick' if style == 0 else 'paveDeep', sx + .03, sy + .03, .22, cx, cy, z + .11, .14)
    out += wbox('capDeep', sx + .10, sy + .10, .085, cx, cy, z + h + .042, .16)
    out += wbox('trim', sx + .06, sy + .06, .028, cx, cy, z + h - .02, .06)
    # 左右外緣壁柱
    for dy in (-sy * .44, sy * .44):
        out += wbox('trimDeep', .08, .20, h - .06, fx - sign * .01, cy + dy, z + h / 2, .10)
    # 關緊的鐵捲門＋U 鋼軌＋底桿＋中央黃銅鎖孔
    sh_w = sy * .72
    out += wbox('metalDark', .045, sh_w, h * .72, fx, cy, z + h * .36, .16)
    out += wbox('capDeep', .16, sh_w + .10, .18, fx + sign * .045, cy, z + h * .76, .14)
    out += wbox(shut_slot, .32, sh_w + .22, .042, fx + sign * .13, cy, z + h * .87, .08)
    for dy in (-sh_w / 2, sh_w / 2):
        out += wbox('iron', .06, .055, h * .74, fx + sign * .016, cy + dy, z + h * .37, .20)
    for i in range(7):
        yy = z + .09 + i * (h * .092)
        ys = (cy - sh_w * .48, cy + sh_w * .48) if sign > 0 else (cy + sh_w * .48, cy - sh_w * .48)
        out.append(S.quad(shut_slot if i % 2 == 0 else 'metal', [(fx + sign * .028, ys[0], yy), (fx + sign * .028, ys[1], yy), (fx + sign * .028, ys[1], yy + .050), (fx + sign * .028, ys[0], yy + .050)], n_dir, .10))
    # 底部加厚 T 桿與中央鎖蓋
    out += wbox('iron', .07, sh_w + .02, .052, fx + sign * .022, cy, z + .056, .24)
    out += wbox('gold', .08, .072, .036, fx + sign * .026, cy, z + .058, .04)
    # 門前台階與小幾何燈箱招牌（含純幾何橫條圖案，無空白框／無文字！）
    out += wbox('paveDeep', .26, sh_w + .26, .052, fx + sign * .13, cy, z + .026, .14)
    out += wbox('woodDark', .08, sy * .46, .20, fx + sign * .02, cy, z + h * .99, .14)
    out += wbox('trim', .09, sy * .38, .13, fx + sign * .026, cy, z + h * .99, .04)
    out += wbox(shut_slot, .096, sy * .24, .042, fx + sign * .030, cy - sy * .04, z + h * .99, .06)
    out += wbox('gold', .098, .065, .065, fx + sign * .032, cy + sy * .12, z + h * .99, .04)
    s.out += out


# ------------------------------------------------------------------ exterior morning street (no drain grates, rich 4-2 finish!)
def street_21(s):
    """清晨巷口街景（10×7）：寬敞明亮暖石板人行道（客人站立區全淨空、無水溝蓋）、
    柏油馬路與斑馬線＋24 邊鑄鐵人孔蓋、左右不同風格的未開門鐵捲門小店、
    後方磚牆＋木格花架＋層次花灌木、路燈、單車、木長椅、折疊黑板"""
    z = -.009
    s.out.append(ground(s, 'road', [(-8.5, -6.5), (18.5, -6.5), (18.5, 14.5), (-8.5, 14.5)], z - .065))

    # 寬敞暖石板人行道（客人站立區 z = 7.0..8.7 完全清空）
    sw_x0, sw_x1, sw_z0, sw_z1 = -1.65, 11.75, -.55, 8.75
    s.out.append(ground(s, 'paveDeep', [(sw_x0, sw_z0), (sw_x1, sw_z0), (sw_x1, sw_z1), (sw_x0, sw_z1)], z - .006))
    inside = lambda x, y: s.inside((x, y)) > .20
    s.out += paving(s, (sw_x0 - s.W / 2) * T, (sw_x1 - s.W / 2) * T, (s.H / 2 - sw_z1) * T, (s.H / 2 - sw_z0) * T, z, a=.74, seed=21, skip=inside)

    # 俐落圓潤人行道緣石
    curb_pts = [(sw_x0, sw_z0), (sw_x0, sw_z1), (sw_x1, sw_z1), (sw_x1, sw_z0)]
    s.out.append(strip(s, 'trimDeep', curb_pts, .12, z + .010, off=-.12)[0])
    c0, c1 = s.xy(sw_x0, sw_z1), s.xy(sw_x1, sw_z1)
    s.out.append(S.quad('trimDeep', [(c0[0], c0[1], z - .065), (c1[0], c1[1], z - .065), (c1[0], c1[1], z + .010), (c0[0], c0[1], z + .010)], (0, -1, 0), .35))

    # 馬路斑馬線（左側巷道與前方外緣）
    for i in range(5):
        x, y = s.xy(.4 + i * 2.25, 9.45)
        s.out.append(S.quad('line', [(x - .52, y - .075, z - .061), (x + .52, y - .075, z - .061), (x + .52, y + .075, z - .061), (x - .52, y + .075, z - .061)], (0, 0, 1), .0))
    for i in range(5):
        x, y = s.xy(-2.15, 4.3 + i * .72)
        s.out.append(S.quad('line', [(x - .30, y - .12, z - .061), (x + .30, y - .12, z - .061), (x + .30, y + .12, z - .061), (x - .30, y + .12, z - .061)], (0, 0, 1), .0))

    # 24 邊鑄鐵圓形人孔蓋（放在左前馬路視野內，不在室內地板也不擋路）
    mx, my = s.xy(-1.95, 7.35)
    s.out += cyl_z('iron', .28, .008, 24, mx, my, z - .064, .16)
    s.out.append(S.ring2('metalDark', (mx, my), .22, .016, z - .054, mix=.10, n=24))

    # 對面騎樓石階邊緣
    s.out.append(ground(s, 'pave', [(-6.5, 10.1), (16.5, 10.1), (16.5, 14.0), (-6.5, 14.0)], z - .004, mix=.12))
    s.out.append(ground(s, 'pave', [(-6.8, -5.0), (-2.55, -5.0), (-2.55, 8.75), (-6.8, 8.75)], z - .004, mix=.12))
    s.out.append(ground(s, 'pave', [(12.60, -5.0), (17.0, -5.0), (17.0, 8.75), (12.60, 8.75)], z - .004, mix=.12))
    # 左右隔壁未開門小店（高度、色系、基座不同！）
    neighbor_closed_shop(s, -4.6, -2.65, .9, 5.5, h=1.52, wall_slot='wallDeep', shut_slot='water', yaw_dir='right', style=0)
    neighbor_closed_shop(s, 12.75, 14.65, .8, 4.9, h=1.34, wall_slot='mortar', shut_slot='cap', yaw_dir='left', style=1)

    # 後巷暖磚圍牆（壓頂＋壁柱）＋木格花架＋層次花灌木（窗外景色豐富！）
    s.out.append(ground(s, 'paveDeep', [(-2.6, -4.6), (12.6, -4.6), (12.6, -.50), (-2.6, -.50)], z - .004))
    ba0, ba1 = s.xy(-2.2, -1.95), s.xy(12.2, -1.95)
    s.out += wbox('brick', abs(ba1[0] - ba0[0]), .20, 1.02, (ba0[0] + ba1[0]) / 2, ba0[1], z + .51, .14)
    s.out += wbox('mortar', abs(ba1[0] - ba0[0]) + .06, .26, .065, (ba0[0] + ba1[0]) / 2, ba0[1], z + 1.05, .10)
    for px_c in (2.9, 5.0, 7.1):
        px, py = s.xy(px_c, -1.95)
        s.out += wbox('brickDeep', .26, .26, 1.12, px, py, z + .56, .16)
        s.out += wbox('mortar', .30, .30, .055, px, py, z + 1.14, .08)
    s.out.append(ground(s, 'grass', [(-2.4, -4.2), (12.4, -4.2), (12.4, -2.05), (-2.4, -2.05)], z + .004, mix=.12))
    # 木格花架（緊接磚牆前）
    for ux in np.linspace(3.4, 6.6, 7):
        px, py = s.xy(float(ux), -1.78)
        s.out += wbox('wood', .042, .042, 1.38, px, py, z + .69, .10)
    px0, py0 = s.xy(3.35, -1.78); px1, _ = s.xy(6.65, -1.78)
    for hz in (.82, 1.08, 1.34):
        s.out += wbox('woodPale', px1 - px0, .036, .036, (px0 + px1) / 2, py0, z + hz, .08)
    # 窗外後巷木花箱（非盆栽，屬於窗外矮花圃！）＋多層葉簇與立體小白花／金黃花蕊
    bx0, by0 = s.xy(3.25, -1.02); bx1, _ = s.xy(6.75, -1.02)
    s.out += wbox('wood', bx1 - bx0, .38, .28, (bx0 + bx1) / 2, by0, z + .14, .10)
    s.out += wbox('woodDark', bx1 - bx0 + .04, .42, .045, (bx0 + bx1) / 2, by0, z + .29, .14)
    rng_g = np.random.default_rng(210)
    for i, bx in enumerate(np.linspace(3.45, 6.55, 16)):
        bz = -1.02 + float(rng_g.uniform(-.10, .10))
        br = float(rng_g.uniform(.14, .21))
        sl = ('leafDark', 'leaf', 'leafB')[i % 3]
        px, py = s.xy(float(bx), bz)
        s.out.append(S.blob(sl, (px, py, z + .34 + br * .75), (br * 1.15, br * .90, br * .92), 10, 5, low=-.4, mix=.06))
        s.out.append(S.blob('leafB' if i % 2 else 'leaf', (px + .05, py - .04, z + .44 + br * .82), (br * .85, br * .72, br * .70), 9, 4, low=-.4, mix=.04))
    for fx, fz, fh, fcol in ((3.68, -.92, .60, 'trim'), (4.16, -.90, .56, 'petalB'), (4.66, -.92, .64, 'trim'), (5.16, -.90, .58, 'petalA'), (5.66, -.92, .62, 'trim'), (6.16, -.90, .56, 'petalB')):
        px, py = s.xy(fx, fz)
        s.out.append(S.dot(fcol, (px, py), .062, z + fh, 12, .02))
        s.out.append(S.dot('gold', (px, py), .026, z + fh + .004, 10, .0))

    # 右圓拱窗外的貼牆木花箱與花草（從右拱窗看出去有層次綠意與花卉！）
    rx0, ry0 = s.xy(10.62, 4.60); _, ry1 = s.xy(10.62, 3.08)
    s.out += wbox('wood', .36, abs(ry1 - ry0), .28, rx0, (ry0 + ry1) / 2, z + .14, .10)
    s.out += wbox('woodDark', .40, abs(ry1 - ry0) + .04, .045, rx0, (ry0 + ry1) / 2, z + .29, .14)
    for i, bz in enumerate(np.linspace(3.26, 4.44, 7)):
        px, py = s.xy(10.62, float(bz))
        s.out.append(S.blob(('leafDark', 'leaf', 'leafB')[i % 3], (px, py, z + .42), (.16, .18, .17), 9, 5, low=-.4, mix=.06))
        if i % 2 == 1:
            s.out.append(S.dot('petalB', (px, py), .050, z + .58, 10, .02))
            s.out.append(S.dot('gold', (px, py), .020, z + .584, 8, .0))

    # 街邊三層細節物件（全避開前方 row 7 客人排隊與臉／泡泡！）
    s.put(grounded_street_lamp(1.54), -1.28, 6.22, z, 0, 'out')
    s.put(S.bicycle('cloth'), -1.16, 3.20, z, 94, 'out')
    s.put(morning_easel(.56, .34), 10.68, 6.18, z, -18, 'out')
    s.put(grounded_bench(.86), 11.34, 4.86, z, -90, 'out')
    s.put(grounded_street_lamp(1.54), 11.35, 1.12, z, 0, 'out')
    # 左前牆外角落唯一的盆栽（全店盆栽數嚴格 = 1！）
    s.put(rich_pot_plant(.86, seed=3), -.52, 6.24, z, 0, 'out')


# ------------------------------------------------------------------ 2-1 鐵門拉開（10×7）
def shop_2_1():
    """2-1 鐵門拉開（10×7）：方正小店、前兩角斜切；奶油黃牆、白磁磚、不鏽鋼備料檯與暖木出餐檯；
    三層細節半開波紋鐵捲門（完整封住牆厚）＋實連接條紋小遮雨棚＋早晨斜陽。"""
    pts = [
        (-.03, -.03, 0),    # 0: 後牆備料牆 -> (10.03, -.03)
        (10.03, -.03, 0),   # 1: 右牆外帶牆 -> (10.03, 5.98)
        (10.03, 5.98, 0),   # 2: 右前斜切 -> (9.00, 7.03)
        (9.00, 7.03, 0),    # 3: 前開放出餐檯牆 -> (1.00, 7.03)
        (1.00, 7.03, 0),    # 4: 左前斜切 -> (-.03, 5.98)
        (-.03, 5.98, 0),    # 5: 左牆鐵捲門主視覺牆 -> (-.03, -.03)
    ]

    s = Shop(
        '2-1',
        VENUE,
        MAP_21,
        pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[0, 2], [9, 2]], wash=None, washed=None),
        PAL_21,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_21
    g = lambda i: s.seg[(i, 'line')]

    # ================= 後牆 g(0) — 「晨光備料牆」 =================
    p = g(0)
    h_back = Hole(s.u(p, 4.98, -.03), 2.52, .56, 1.38, .0, (3, 1), 'cap')
    s.wall(p, low=None, high='wall', holes=[h_back], base=False)
    s.solid += lean_tiles(p, .48, 1.24, holes=[h_back], seed=1)
    # 掛件高度壓在 0.78..1.00m，確保 844×390 上緣完全不切邊！
    s.solid += hang(p, morning_clock(.118), s.u(p, 1.48, -.03), .90, d=.020)
    s.solid += hang(p, wall_sconce_lamp(), s.u(p, 2.72, -.03), .86, d=.020)
    s.solid += hang(p, S.rail(.82, [(-.28, S.tool('turner', .21)), (0, S.tool('ladle', .21)), (.28, S.tool('whisk', .20))]), s.u(p, 2.15, -.03), .78, d=.024)
    s.solid += hang(p, wall_sconce_lamp(), s.u(p, 6.86, -.03), .86, d=.020)
    s.solid += hang(p, breakfast_menu_slate(.74, .46), s.u(p, 7.68, -.03), .84, d=.022)
    s.solid += hang(p, steel_bag_shelf(.86), s.u(p, 8.88, -.03), .78, d=.022)
    morning_sunbeam(s, p, h_back.u, h_back.w, h_back.z0, h_back.z1, to=(1.20, .30), panes=3)

    # ================= 右牆 g(1) — 「外帶紙杯與早點牆」（與左牆完全不對稱！） =================
    p = g(1)
    h_right = Hole(s.u(p, 10.03, 3.85), 1.04, .58, 1.62, .26, (2, 2), 'wood')
    s.wall(p, low=('board', .44), high='wall', holes=[h_right], rail='metal', base=False)
    s.solid += lean_tiles(p, .46, 1.18, holes=[h_right], slot_a='tile', slot_b='tileB', pitch_u=.30, pitch_z=.15, seed=3)
    s.solid += hang(p, takeout_cup_shelf(.74), s.u(p, 10.03, 1.78), 1.02, d=.022)
    s.solid += hang(p, sunrise_emblem_sign(.20), s.u(p, 10.03, 2.86), 1.16, d=.020)
    s.solid += hang(p, wall_fan_detail(.155), s.u(p, 10.03, 5.26), 1.28, d=.026)
    morning_sunbeam(s, p, h_right.u, h_right.w, h_right.z0, h_right.z1, to=(.80, -.30), panes=2)

    # ================= 左牆 g(5) — 「鐵門拉開主視覺牆」 =================
    p = g(5)
    u_sh = s.u(p, -.03, 3.92)
    h_sh = Hole(u_sh, 2.02, .56, 1.74, .0, (1, 1), 'cap', glass=False, sill=False)
    s.wall(p, low=None, high='wall', holes=[h_sh], base=False)
    s.solid += lean_tiles(p, .48, 1.24, holes=[h_sh], seed=5)
    s.solid += hang(p, rolling_shutter_half(2.02, .56, 1.74, open_to=1.16), u_sh, 0.0)
    # 實連接外遮雨棚（緊貼外牆頂部鋼樑下方 z=2.03，含斜撐三角鐵臂與兩側端板，俯視緊密無縫！）
    p_ext = K.other_side([p])[0]
    s.out += hang(p_ext, connected_striped_awning(2.26, .42, .14, 9, ('cloth', 'trim')), p.L - u_sh, 2.02, d=.002)
    # 出餐單夾軌（加厚鋁軌＋夾子）
    s.solid += hang(p, S.slips(.62, 4, seed=2, slot='metal'), s.u(p, -.03, 1.76), 1.06, d=.022)
    # 柔和晨光大斜陽（從半開鐵捲門兩側切出 2 道斜射寬光帶）
    morning_sunbeam(s, p, u_sh, 1.96, .56, 1.16, to=(1.88, -.42), panes=2)

    # ================= 前排矮牆與斜切角 g(2), g(3), g(4) — 全開放給店外客人 P =================
    # 前排嚴格 <= LOW (0.34 < TOP 0.52)，外牆加上飽滿的暖橘紅磚牆面至壓頂下緣（對齊 4-2！）
    for q in (g(2), g(4)):
        s.wall(q, None, base=False, outer='wall', tall=LOW, coping='cap')
    s.wall(g(3), None, base=False, outer='wall', tall=.26, coping='cap')
    s.clad([g(2), g(4)], .0, .33, 'brick', seed=4, slot='mortar')
    s.clad([g(3)], .0, .25, 'brick', seed=2, slot='mortar')
    # 俐落無凸出穿幫的轉角柱與斜切角柱
    s.put(front_corner_cap(.34, .19), 1.00, 7.03, 0.0)
    s.put(front_corner_cap(.34, .19), 9.00, 7.03, 0.0)
    s.band([g(0), g(1), g(5)], 1.88, 'cap')
    eq = .080 / T
    s.put(corner_post(WALL_H + .038, .195), -.03 - eq, 5.98, 0.0)
    s.put(corner_post(WALL_H + .038, .195), 10.03 + eq, 5.98, 0.0)

    # ================= 工作檯與設備（100% 符合 MAP_21，所有 = 檯面淨空可用！） =================
    def bench_ss(x0, z0, x1, z1, wall='', face='', r=.04):
        """款式 A：不鏽鋼檯面（含板縫＋擋水條）＋奶油黃烤漆櫃身＋三層 Shaker 框門與橫拉把手"""
        e = .025
        a, b, c, d = x0 - e * ('l' in wall), z0 - e * ('t' in wall), x1 + e * ('r' in wall), z1 + e * ('b' in wall)
        rr = lambda p_, q_: 0 if p_ in wall or q_ in wall else r
        doors = []
        for f in face:
            n = int(round((x1 - x0) if f in 'tb' else (z1 - z0)))
            for i in range(n):
                q = i + .5
                doors.append({'t': (x0 + q, z0 + .034 / T, 180, .60), 'b': (x0 + q, z1 - .034 / T, 0, .60), 'l': (x0 + .034 / T, z0 + q, -90, .60), 'r': (x1 - .034 / T, z0 + q, 90, .60)}[f])
        s.counter([(a, b, rr('l', 't')), (c, b, rr('r', 't')), (c, d, rr('r', 'b')), (a, d, rr('l', 'b'))],
                  doors=(), top='top', body='cab', front='cabDoor')
        add_shaker_doors(s, doors, panel='cabDoor', frame='cab', metal='metal')
        if wall:
            ss_counter_details(s, x0, z0, x1, z1, wall=wall)

    # 後排 row 0：(1,0)1, (2,0)=, (3,0)C, (4,0)=, (5,0)=, (6,0)C, (7,0)=, (8,0)2
    bench_ss(1, 0, 9, 1, 't', 'b', r=.04)
    # 左排 col 0：(0,1)=, (0,2)D, (0,3)=, (0,4)=, (0,5)=
    bench_ss(0, 1, 1, 6, 'l', 'r', r=.04)
    # 右排 col 9：(9,1)=, (9,2)D, (9,3)=, (9,4)= （row 5 的 T 留空給垃圾桶！）
    bench_ss(9, 1, 10, 5, 'r', 'l', r=.04)

    # 款式 B：前派出餐檯 row 6 (1..9) — 實木拼板木紋檯面（全淨空！）＋垂直蜂蜜木飾條裙板＋三層 Shaker 櫃門
    O_front = s.counter(
        [(1.0, 6.0, .04), (9.0, 6.0, .04), (9.0, 7.02, 0), (1.0, 7.02, 0)],
        doors=(),
        top='woodPale', body='wain', front='cabDoor',
    )
    wood_plank_top(s, 1.0, 6.0, 9.0, 6.96, n_planks=5, seed=21)
    add_shaker_doors(s, [(x + .5, 6.0 + .034 / T, 180, .60) for x in range(1, 9)], panel='cabDoor', frame='wain', metal='knob')
    s.solid += K.slats(O_front, .064, TOP - .062, .036, pitch=.145, slot='wain', gap=.010)
    # 兩個出餐口 P：(2,6) 與 (3,6) — 三層貼平取餐墊＋垂直裙板條紋（絕無 Z-fighting！）
    for col in (2, 3):
        s.put(pickup_mat_flush(.58), col + .5, 7.00, 0.0, 0)

    # 正中央橫的四格煎台 (3..6, 3) GGGG：由遊戲放獨立 stove_grill，這裡絕不塞 counter

    # ================= 四個非檯面 '#' 角落（低階 h=0.10，明顯不能放餐！） =================
    # (0,0)# 後左角落：三層細節不鏽鋼油桶＋牛皮紙袋捆
    s.step([(-.02, -.02, 0), (1.0, -.02, 0), (1.0, 1.0, 0), (-.02, 1.0, 0)], .10, 'capDeep', 'paveDeep')
    s.put(steel_oil_can(.25), .32, .36, .10, 12)
    s.put(kraft_bag_bundle(.24, .16, .21), .68, .44, .10, -14)

    # (9,0)# 後右角落：掃把＋金屬簸箕＋牛皮紙袋捆（拉開位置全部清晰可見！）
    s.step([(9.0, -.02, 0), (10.02, -.02, 0), (10.02, 1.0, 0), (9.0, 1.0, 0)], .10, 'capDeep', 'paveDeep')
    s.put(shop_broom(.88, 6), 9.58, .38, .10, -135)
    s.put(dustpan(.20), 9.66, .66, .10, -28)
    s.put(kraft_bag_bundle(.22, .16, .18), 9.24, .62, .10, 18)

    # (0,6)# 左前斜切角：穩穩立在台階上、往左斜牆靠緊的鐵捲門拉桿鉤棍
    s.step([(-.02, 5.98, 0), (1.0, 5.98, 0), (1.0, 7.02, 0)], .10, 'capDeep', 'paveDeep')
    s.put(shutter_pull_hook(1.02), .58, 6.24, .10, 132)

    # (9,6)# 右前斜切角：牛皮紙袋備料捆＋24 邊陶瓷餐巾筒
    s.step([(9.0, 5.98, 0), (10.02, 5.98, 0), (9.0, 7.02, 0)], .10, 'capDeep', 'paveDeep')
    s.put(kraft_bag_bundle(.22, .16, .16), 9.38, 6.28, .10, -18)
    s.put([*cyl_z('trim', .062, .15, 24, 0, 0, 0, .05), *cyl_z('cloth', .064, .032, 24, 0, 0, .075, .04)], 9.64, 6.18, .10)

    # ================= 地板雙層點狀拼花（嚴格無分隔線、無區框、無水溝蓋！） =================
    zd = .0016
    dr = .048
    for c in range(2, 9):
        for r in range(2, 6):
            cx, cy = s.xy(c, r)
            col = 'petalA' if (c + r) % 2 == 0 else 'cap'
            s.solid.append(S.quad(col, [(cx, cy - dr, zd), (cx + dr, cy, zd), (cx, cy + dr, zd), (cx - dr, cy, zd)], (0, 0, 1), .08))
            s.solid.append(S.quad('trim', [(cx, cy - dr * .38, zd + .0006), (cx + dr * .38, cy, zd + .0006), (cx, cy + dr * .38, zd + .0006), (cx - dr * .38, cy, zd + .0006)], (0, 0, 1), .02))

    # ================= 室外清晨街道與連續地板 =================
    street_21(s)
    mask = [
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        ' kkkkkkkk ',
    ]
    s.tiled(mask, kitchen='floor_kitchen', dining_='floor_planks')
    return s


# ------------------------------------------------------------------ standalone build & QA entry point
def build_standalone(key, make_fn, out_dir, fast=False, stands=True, fine_only=False):
    os.makedirs(out_dir, exist_ok=True)
    info = None
    modes = (False,) if fine_only else ((True,) if fast else (False, True))
    for lite in modes:
        s, res = SH.build(make_fn, lite)
        parts, n = [], {}
        for part, (v, f, nn, c) in res.items():
            p = Part(f'shop_{key}{part}', 'body', 'shop', 'shop', '', v, f, nn)
            p.color, p.extras = c, dict(item=p.name)
            parts.append(p)
            n[part[1:] or 'inside'] = len(f)
        if info is None:
            info = dict(
                venue=s.venue,
                map=s.rows,
                places=s.places,
                palette=s.palette,
                hall=s.hall,
                cells=[s.W, s.H],
                floor=s.floor,
                door=s.door,
                stands=stands,
                waist=s.waist,
            )
        info['light' if lite else 'tris'] = n
        write_glb(os.path.join(out_dir, f'{key}{"-lite" if lite else ""}.glb'), parts)
        print(key, 'light' if lite else 'fine', n, sum(n.values()), flush=True)
    meta = dict(
        slots=SH.SLOTS,
        palette=SH.PAL,
        blend=SH.BLEND,
        gloss=SH.GLOSS,
        venues={VENUE: SH.VENUES.get(VENUE, {})},
        shops={key: info},
    )
    with open(os.path.join(out_dir, f'{key}.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(key, out_dir, fast=False, stands=True, fine_only=False):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, f'{key}.json')))['shops'][key]
    W_, H_ = meta['cells']
    qa_info = dict(
        map=meta['map'],
        waist=meta['waist'],
        door=meta['door'],
        zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=stands),
    )
    problems = 0
    modes = (False,) if fine_only else ((True,) if fast else (True, False))
    for lite in modes:
        p = os.path.join(out_dir, f'{key}{"-lite" if lite else ""}.glb')
        if os.path.exists(p):
            line, bad = qa_shops.check((p, key, qa_info, lite))
            print(line, flush=True)
            problems += bad
    print('QA', 'OK' if not problems else f'{problems} PROBLEMS', flush=True)
    return problems


REGISTRY = {
    '2-1': (shop_2_1, True),
}

if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '2-1')
    target = os.environ.get('SHOPS', '2-1').split(',')
    fast = bool(os.environ.get('FAST'))
    fine_only = bool(os.environ.get('FINE_ONLY'))
    qa = bool(os.environ.get('QA'))
    exit_code = 0
    for k in target:
        fn, st = REGISTRY[k]
        build_standalone(k, fn, out, fast=fast, stands=st, fine_only=fine_only)
        if qa and run_qa(k, out, fast=fast, stands=st, fine_only=fine_only):
            exit_code = 1
    sys.exit(exit_code)
