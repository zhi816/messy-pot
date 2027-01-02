"""早安早餐店（Breakfast Shop, theme 4: 2-1 ~ 2-6）獨立店面建模腳本。

品質標準對齊 4-2（docs/art/shops-v1/4-2_empty.jpg）：
- 每個大物件至少三層細節（外形、結構框線/支撐/接縫、小零件如鉚釘/把手/掛鉤/磨損色差）。
- 所有招牌、菜單黑板、布條皆為立體做出來的純圖形浮雕（無店名文字、無現有品牌造型）。
- 大圓形至少 24 邊，近看圓潤不稜角。
- 檯面邊緣具倒角與厚度、櫃身有框與門板（Shaker 框門 + 把手 + 鉸鏈）；所有 `=` 檯面保持淨空。
- 所有物件確實接合（無浮空、無穿插、無單根細棍硬黏）。
- 木頭有板縫木紋色差，金屬/磁磚/布/陶/灰泥質感清楚可辨。
- 地板絕無分隔線與區框（含長條水溝蓋）。
- 先做精細版（對齊 4-2 品質，不限面數），再由精細版直接剔除背面／底部／被擋住／畫面外看不到的面產生輕量版（保留外形、圓輪廓、鐵捲門細節與材質）。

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
    cab='#eddca8',          # 奶油黃烤漆廚櫃（去粉偏暖黃奶油）
    cabDeep='#bba772',
    cabDoor='#f2f0e3',      # 清爽中性奶白框門（不偏粉紅）
    top='#cbd2d4',          # 拉絲不鏽鋼工作檯面
    topDeep='#939ea2',
    wood='#b88755',         # 暖木家具與層架
    woodDark='#7b5535',     # 深胡桃木溝縫／框邊
    woodPale='#e0bd88',     # 淺橡木出餐檯面
    knob='#c9a04c',         # 黃銅小五金／把手／釘頭
    glass='#d2e6e8',
    glassDeep='#aecad0',
    shine='#ffefc2',        # 柔和暖奶晨光（淡雅自然，絕不黃磚感）
    metal='#dce3e5',        # 亮銀不鏽鋼／鐵捲門亮肋（提亮）
    metalDark='#7b8f96',    # 霧藍灰金屬／鐵捲門暗肋（柔和不過暗）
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


def drawer_bank_part(w=.62, h=.29, panel='woodPale', frame='cab', pull='knob'):
    """三層細節抽屜櫃門：三層獨立淺木／奶油抽屜＋深縫陰影＋霧金杯狀拉手"""
    out = []
    # 深溝縫襯底背板
    out += wbox('woodDark', w - .012, .008, h - .006, 0, -.002, .262, .22)
    dh = (h - .022) / 3
    for i in range(3):
        zc = .262 - h / 2 + dh / 2 + i * (dh + .011)
        sl = panel if i % 2 == 0 else 'cabDoor'
        out += wbox(frame, w, .016, dh, 0, -.007, zc, .06)
        out += wbox(sl, w - .038, .018, dh - .022, 0, -.010, zc, .04)
        # 杯狀橫拉手（底陰影＋金屬拉柄）
        out += wbox(pull, .112, .016, .018, 0, -.024, zc + .004, .04)
        out += wbox('woodDark', .082, .010, .010, 0, -.020, zc - .005, .24)
    return out


def double_door_part(w=.62, h=.29, panel='cabDoor', frame='cab', metal='knob'):
    """三層細節對開雙門：左右兩扇窄框門＋中縫陰影＋雙圓把手＋兩側小鉸鏈"""
    out = []
    out += wbox('woodDark', .014, .010, h - .010, 0, -.003, .262, .26)
    sw = (w - .016) / 2
    t = .040
    for sx in (-1, 1):
        cx = sx * (sw / 2 + .008)
        out += wbox(panel, sw - t * 1.4, .012, h - t * 1.4, cx, -.004, .262, .04)
        out += wbox(frame, sw, .018, t, cx, -.008, .262 + h / 2 - t / 2, .06)
        out += wbox(frame, sw, .018, t, cx, -.008, .262 - h / 2 + t / 2, .10)
        out += wbox(frame, t, .018, h - 2 * t, cx - sw / 2 + t / 2, -.008, .262, .07)
        out += wbox(frame, t, .018, h - 2 * t, cx + sw / 2 - t / 2, -.008, .262, .07)
        # 中央靠縫處豎向短把手
        hx = sx * .034
        out += wbox(metal, .016, .018, .052, hx, -.024, .308, .04)
        # 外側迷你黃銅鉸鏈
        out += wbox('knob', .014, .012, .030, sx * (w / 2 - .008), -.014, .326, .06)
        out += wbox('knob', .014, .012, .030, sx * (w / 2 - .008), -.014, .198, .06)
    return out


def open_shelf_part(w=.62, h=.29, kind='plates'):
    """三層細節開放層架（非食材！）：深木框盒＋中層厚橡木隔板＋餐盤疊或折疊紙袋與擦布（嚴格收在檯面 3.4cm 內縮範圍，不佔走道！）"""
    out = []
    # 深木內背襯（看起來像真正凹進去的層架櫃洞，不是貼圖）
    out += wbox('woodDark', w, .008, h, 0, -.002, .262, .28)
    # 左右與上下外框條（最前緣 y = -0.024，嚴格 <= 0.034）
    t = .028
    out += wbox('cab', w, .024, t, 0, -.012, .262 + h / 2 - t / 2, .06)
    out += wbox('cab', w, .024, t, 0, -.012, .262 - h / 2 + t / 2, .10)
    out += wbox('wood', t, .024, h - 2 * t, -w / 2 + t / 2, -.012, .262, .08)
    out += wbox('wood', t, .024, h - 2 * t, w / 2 - t / 2, -.012, .262, .08)
    # 中層厚淺橡木隔板
    out += wbox('woodPale', w - 2 * t, .026, .022, 0, -.013, .262, .05)

    def flat_cyl(slot, rx, ry, hh, n, cx, cy, cz, mix):
        p = cyl_z(slot, 1.0, hh, n, 0, 0, cz, mix)
        S_mat = np.diag([rx, ry, 1.0])
        return move(p, S_mat, (cx, cy, 0))

    if kind == 'plates':
        # 下格：兩疊潔白瓷盤（素餐具，收在檯面內縮裡）＋摺疊陶橘布
        out += flat_cyl('trim', .066, .013, .068, 16, -.15, -.016, .148, .03)
        out += flat_cyl('tileB', .068, .014, .010, 16, -.15, -.016, .182, .05)
        out += flat_cyl('trim', .052, .012, .056, 16, .02, -.016, .148, .04)
        out += wbox('cloth', .12, .022, .046, .18, -.016, .171, .05)
        out += wbox('trim', .122, .024, .012, .18, -.016, .171, .02)
        # 上格：兩隻倒扣湯碗＋金屬小量杯
        for dx in (-.16, -.02):
            out += flat_cyl('trim', .048, .012, .044, 16, dx, -.016, .275, .04)
            out += flat_cyl('cap', .049, .013, .010, 16, dx, -.016, .295, .06)
        out += flat_cyl('metal', .036, .012, .058, 14, .15, -.016, .275, .05)
    else:
        # 下格：牛皮外帶紙袋疊＋淺木託盤
        out += wbox('rope', .20, .022, .082, -.12, -.016, .189, .06)
        out += wbox('woodDark', .014, .024, .086, -.12, -.016, .189, .14)
        out += wbox('woodPale', .18, .022, .022, .15, -.016, .160, .05)
        out += wbox('wood', .18, .022, .022, .15, -.016, .186, .08)
        # 上格：外帶杯疊＋折平餐巾布
        out += flat_cyl('trim', .038, .012, .092, 16, -.14, -.016, .275, .04)
        out += flat_cyl('cloth', .039, .013, .026, 16, -.14, -.016, .308, .05)
        out += wbox('trim', .18, .022, .058, .12, -.016, .304, .03)
        out += wbox('cloth', .182, .024, .014, .12, -.016, .304, .05)
    return out


def add_varied_back_cabinets(s, row_z=1.0):
    """後排 (1..8, 0) 混搭四種櫃門：單門／三層抽屜／雙開門／開放層架（全中性奶油與淺橡木色，絕不偏粉紅）"""
    layout = [
        (1, 'single_oak'),
        (2, 'drawers_oak'),
        (3, 'double_cream'),
        (4, 'open_plates'),
        (5, 'drawers_cream'),
        (6, 'double_cream'),
        (7, 'open_bags'),
        (8, 'single_cream'),
    ]
    for col, kind in layout:
        cx, cy = s.xy(col + .5, row_z - .034 / T)
        if kind == 'single_oak':
            p = shaker_door_part(.62, .29, panel='woodPale', frame='cab', metal='knob')
        elif kind == 'single_cream':
            p = shaker_door_part(.62, .29, panel='cabDoor', frame='woodPale', metal='metal')
        elif kind == 'drawers_oak':
            p = drawer_bank_part(.62, .29, panel='woodPale', frame='cab', pull='knob')
        elif kind == 'drawers_cream':
            p = drawer_bank_part(.62, .29, panel='cabDoor', frame='woodPale', pull='metal')
        elif kind == 'double_cream':
            p = double_door_part(.62, .29, panel='cabDoor', frame='cab', metal='knob')
        elif kind == 'open_plates':
            p = open_shelf_part(.62, .29, kind='plates')
        else:
            p = open_shelf_part(.62, .29, kind='bags')
        s.solid += move(p, turn(0.0), (cx, cy, 0))


def wood_plank_top(s, x0, z0, x1, z1, n_planks=5, seed=21, slots=('woodPale', 'wainB', 'woodPale', 'wain')):
    """暖橡木前出餐檯的木紋板條與交錯接縫色差（貼平 TOP + .0008，絕不影響放東西與平整度！）"""
    rng = np.random.default_rng(seed)
    dz = (z1 - z0) / n_planks
    gap = .008
    z_top = TOP + .0024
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
def rolling_shutter_half(w=2.14, z0=.56, z1=1.70, open_to=.96):
    """flat-on-wall HERO PROP（完整封住 TH=0.16 牆厚；放大、提亮、門片與捲門箱往店內立體凸出但絕不擋檯面）：
    三層細節：① 外形（半開亮銀白波紋門片＋厚實前凸捲門箱）② 結構（U 型鋼軌、牆厚封框、安裝角鐵架、加寬底桿槽）
    ③ 小零件（兩排鉚釘釘頭、轉軸蓋、左右手拉凹槽、中央黃銅鎖孔蓋、防撞橡膠條）"""
    out = []
    cz_mid = -TH / 2
    # 完整封閉牆厚 TH=0.16 的不鏽鋼窗台、左右門框與上框
    out.append(S.quad('metal', [(-w / 2 - .03, z0, -TH - .01), (w / 2 + .03, z0, -TH - .01), (w / 2 + .03, z0, .086), (-w / 2 - .03, z0, .086)], (0, 1, 0), .02))
    out += fbox('metal', w + .18, .042, TH + .108, 0, z0 - .019, cz_mid + .036, .04)
    out += fbox('topDeep', w + .20, .014, .024, 0, z0 - .004, .092, .12)
    for sx in (-1, 1):
        jx = sx * (w / 2 + .004)
        out.append(S.quad('cap', [(jx, z0, .018 if sx < 0 else -TH - .004), (jx, z0, -TH - .004 if sx < 0 else .018), (jx, z1, -TH - .004 if sx < 0 else .018), (jx, z1, .018 if sx < 0 else -TH - .004)], (-sx, 0, 0), .12))
    out.append(S.quad('cap', [(-w / 2, z1, .018), (w / 2, z1, .018), (w / 2, z1, -TH - .004), (-w / 2, z1, -TH - .004)], (0, -1, 0), .14))

    # 上方加大型亮銀白鐵捲門箱（往店內凸出至 +0.23m，高 1.66..1.94m，完全不遮擋下方檯面！）
    box_h, box_d = .28, .30
    box_cz = .082
    out += fbox_b('trim', w + .22, box_h, box_d, 0, z1 + box_h / 2 - .03, box_cz, .03)
    out += fbox('metal', w + .224, .078, box_d + .006, 0, z1 + box_h - .072, box_cz, .04)
    out += fbox('cap', w + .24, .030, box_d + .026, 0, z1 - .022, box_cz, .10)
    out += fbox('cap', w + .24, .028, box_d + .022, 0, z1 + box_h - .036, box_cz, .08)
    # 醒目的暖陶橘＋旭日黃早餐店雙色飾條（讓捲門箱在手機大小一眼認出！）
    out += fbox('cloth', w + .18, .042, .016, 0, z1 + box_h - .118, box_cz + box_d / 2 + .008, .04)
    out += fbox('gold', w + .18, .016, .018, 0, z1 + box_h - .148, box_cz + box_d / 2 + .009, .02)
    # 兩端軸承蓋板與牆面 L 型角鐵安裝架
    for sx in (-1, 1):
        ex = sx * (w / 2 + .108)
        out += fbox_b('capDeep', .048, box_h + .026, box_d + .028, ex, z1 + box_h / 2 - .03, box_cz, .14)
        out += fbox('knob', .022, .062, .062, sx * (w / 2 + .138), z1 + box_h / 2 - .03, box_cz + .02, .04)
        out += fbox_b('iron', .052, .14, .10, sx * (w / 2 + .138), z1 + .05, .06, .18)
    # 捲門箱前緣一排亮銀／深鐵鉚釘釘頭
    for rx in np.linspace(-w * .46, w * .46, 9):
        out += fbox('iron', .018, .018, .014, float(rx), z1 + .032, box_cz + box_d / 2 + .008, .20)

    # 兩側加厚外凸 U 型鋼軌 + 黃銅鎖固螺栓
    track_h = z1 - z0
    for sx in (-1, 1):
        tx = sx * (w / 2 + .032)
        out += fbox('metal', .072, track_h, .118, tx, z0 + track_h / 2, .048, .05)
        out += fbox('metalDark', .024, track_h - .01, .036, sx * (w / 2 - .002), z0 + track_h / 2, .038, .12)
        for bz in (.68, 1.00, 1.32, 1.60):
            out += fbox('knob', .018, .018, .018, sx * (w / 2 + .040), bz, .108, .04)

    # 半開亮銀波紋鐵捲門片（往室內微前推到 +0.04..+0.072，明亮奶白／亮銀交替，斜角度看立體波紋超清楚！）
    sh_h = z1 - open_to
    n_slats = Q(13, 13)
    dh = sh_h / n_slats
    out.append(S.quad('metalDark', [(-w / 2, open_to + .01, .018), (w / 2, open_to + .01, .018), (w / 2, z1, .018), (-w / 2, z1, .018)], (0, 0, 1), .14))
    out.append(S.quad('metalDark', [(w / 2, open_to + .01, -.042), (-w / 2, open_to + .01, -.042), (-w / 2, z1, -.042), (w / 2, z1, -.042)], (0, 0, -1), .16))
    for i in range(n_slats):
        y0 = open_to + i * dh + .004
        y1 = open_to + (i + 1) * dh - .004
        sl = 'trim' if i % 2 == 0 else 'metal'
        mx = .01 if i % 2 == 0 else .06
        # 前波紋弧肋（往店內凸出至 +.076）
        out.append(S.quad(sl, [(-w / 2, y0, .076), (w / 2, y0, .076), (w / 2, y1, .046), (-w / 2, y1, .046)], (0, .35, .94), mx))
        # 每片下緣的立體溝縫陰影（讓橫條波紋在遠近都超鮮明！）
        out.append(S.quad('cap', [(-w / 2, y0 - .006, .022), (w / 2, y0 - .006, .022), (w / 2, y0, .076), (-w / 2, y0, .076)], (0, -.85, .52), .18))
        # 外側背面同樣亮銀波紋
        out.append(S.quad(sl, [(w / 2, y0, -.072), (-w / 2, y0, -.072), (-w / 2, y1, -.046), (w / 2, y1, -.046)], (0, .35, -.94), mx + .04))

    # 加厚醒目亮銀＋黃銅鎖底桿 T-bar（標示「拉到一半」的下緣，手機一眼看到！）
    bar_h = .074
    bar_cz = .034
    out += fbox_b('metal', w + .02, bar_h, .148, 0, open_to + bar_h / 2 - .010, bar_cz, .02)
    out += fbox('trim', w + .02, .022, .156, 0, open_to + bar_h - .016, bar_cz, .0)
    out += fbox_b('iron', w + .02, .016, .128, 0, open_to - .014, bar_cz, .24)
    for hx in (-w * .28, w * .28):
        out += fbox('iron', .165, .028, .024, hx, open_to + .026, bar_cz + .078, .22)
        out += fbox('trim', .135, .012, .014, hx, open_to + .040, bar_cz + .084, .02)
    # 中央放大版黃銅鎖殼＋鑰匙孔
    out += fbox('gold', .108, .054, .030, 0, open_to + .028, bar_cz + .078, .02)
    out += fbox('iron', .020, .026, .034, 0, open_to + .026, bar_cz + .082, .26)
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


def shutter_pull_hook(h=.92):
    """standing（origin 在角落明亮地板）：垂直貼靠前左轉角鋼柱的鐵捲門拉桿鉤棍，
    頂部鉤環穩穩掛進鎖在柱面上的 U 型壁掛支架（絕不浮空！）"""
    return [
        # 橡膠止滑底座（貼地）
        *cyl_z('iron', .024, .030, 14, 0, 0, 0, .18),
        # 陶橘握柄套
        post('cloth', (0, 0, .028), (0, 0, .26), .017, .016, 12, k=2, mix=.06),
        # 亮銀金屬長桿
        post('metalDark', (0, 0, .26), (0, 0, h), .013, .012, 12, k=2, mix=.08),
        # 彎頭拉鉤（朝 -x 勾入柱面掛架！）
        post('metal', (0, 0, h), (-.055, 0, h + .032), .012, .010, 10, k=2, mix=.04),
        post('metal', (-.055, 0, h + .032), (-.088, 0, h - .022), .010, .009, 10, k=2, mix=.06),
    ]


def hook_wall_bracket():
    """standing（origin 在柱面內側 x=0）：鎖在轉角鋼柱上的鐵捲門拉桿壁掛 U 型鋼座（雙黃銅螺絲＋承重橫梢）"""
    return [
        *wbox('iron', .018, .084, .110, .009, 0, 0, .18, bottom=True),
        *wbox('metal', .052, .022, .024, .034, -.026, .010, .05, bottom=True),
        *wbox('metal', .052, .022, .024, .034, .026, .010, .05, bottom=True),
        post('knob', (.052, -.036, .010), (.052, .036, .010), .009, .009, 10, k=2, mix=.04),
        *wbox('knob', .010, .016, .016, .020, 0, .038, .04),
        *wbox('knob', .010, .016, .016, .020, 0, -.038, .04),
    ]


# ------------------------------------------------------------------ 3-layer upper-wall decor (ZERO text, thick wood moulding, posters, aprons!)
def wall_wood_trim_strip(u0, u1, z_mid, h=.040, d=.028, slot='woodPale', edge='woodDark'):
    """flat-on-wall: 具倒角與陰影收邊的實木水平腰線／掛畫線（厚度鮮明，破除整片素黃牆！）"""
    w = u1 - u0
    cx = (u0 + u1) / 2
    return [
        *fbox_b(slot, w, h, d, cx, z_mid, d / 2, .06),
        *fbox(edge, w + .004, .012, d + .006, cx, z_mid - h / 2 + .004, d / 2 + .002, .14),
        *fbox('trim', w, .010, d + .004, cx, z_mid + h / 2 - .004, d / 2 + .001, .04),
    ]


def wall_batten(u_pos, z0, z1, w=.038, d=.024, slot='woodPale'):
    """flat-on-wall: 垂直實木護牆飾條（與上下水平木條框出溫暖木作層次）"""
    h = z1 - z0
    return [
        *fbox(slot, w, h, d, u_pos, (z0 + z1) / 2, d / 2, .08),
        *fbox('woodDark', .008, h, d + .003, u_pos - w / 2 + .003, (z0 + z1) / 2, d / 2 + .001, .14),
    ]


def poster_toast_egg(w=.58, h=.46):
    """flat-on-wall: 純圖形早餐海報 #1（厚胡桃木框＋暖米白卡紙＋立體烤吐司＋荷包蛋＋蒸氣馬克杯，零文字！）"""
    out = S.framed(w, h, .028, .030, slot='woodDark', face='trim', mix=.06)
    z = .020
    # 內襯暖晴天底色塊（幾何色塊構圖，柔和可愛）
    out += fbox('water', w - .10, h - .14, .006, 0, .03, z + .002, .10)
    out += fbox('gold', w - .10, .065, .008, 0, -h / 2 + .095, z + .003, .04)
    # 旭日半圓背景
    ang = np.linspace(0, math.pi, 18)
    pts = [(-.11, .02, z + .008)] + [(float(math.cos(a) * .11), float(.02 + math.sin(a) * .11), z + .008) for a in ang]
    out.append(cap('petalB', pts, (0, 0, 1), .0))
    # 左：烤吐司片（厚焦邊＋金黃酥心＋奶油塊）
    out += fbox('crisp', .128, .122, .014, -.105, -.006, z + .012, .08)
    out += fbox('woodPale', .102, .096, .016, -.105, -.006, z + .015, .02)
    out += fbox('gold', .036, .032, .018, -.105, -.002, z + .020, .02)
    # 中下：小荷包蛋
    out.append(S.dot('chalk', (.025, -.068), .054, z + .012, 24, .0))
    out.append(S.blob('ember', (.025, -.068, z + .016), (.024, .024, .014), 16, 8, low=0, mix=.0))
    # 右：溫熱晨間馬克杯＋弧形杯耳＋兩縷捲捲熱氣
    out += fbox('cloth', .082, .096, .014, .135, -.020, z + .013, .04)
    out += fbox('trim', .086, .018, .016, .135, .028, z + .014, .02)
    out += fbox('cloth', .022, .048, .012, .185, -.020, z + .012, .08)
    for dx in (.118, .152):
        out.append(S.line('chalk', [(dx, .048), (dx + .012, .078), (dx - .006, .106)], .009, z + .014, .0))
    # 黃銅掛釘頭
    out.append(S.dot('knob', (0, h / 2 - .015), .012, z + .014, 10, .02))
    return out


def poster_radish_sunrise(w=.58, h=.44):
    """flat-on-wall: 純圖形早餐海報 #2（與左牆不同！焦香蘿蔔糕方塊＋旭日放射光＋筷子＋幾何框飾，零文字！）"""
    out = S.framed(w, h, .028, .030, slot='wood', face='reveal', mix=.06)
    z = .020
    # 暖陶橘弧形底塊
    out += fbox('petalA', w - .10, h - .10, .006, 0, 0, z + .002, .06)
    # 5 道溫暖晨光放射條
    for a in np.linspace(math.pi * .15, math.pi * .85, 5):
        out.append(S.line('petalB', [(math.cos(a) * .06, .02 + math.sin(a) * .06), (math.cos(a) * .18, .02 + math.sin(a) * .15)], .018, z + .006, .0))
    # 素陶圓盤（24 邊正圓）
    out.append(S.dot('trim', (0, -.045), .128, z + .009, 24, .0))
    out.append(S.dot('cap', (0, -.045), .104, z + .011, 24, .08))
    out.append(S.dot('trim', (0, -.045), .094, z + .013, 24, .0))
    # 兩塊焦邊香煎蘿蔔糕方塊（含翠綠蔥花點）
    for dx, dy in ((-.036, -.036), (.038, -.058)):
        out += fbox('crisp', .066, .054, .014, dx, dy, z + .018, .08)
        out += fbox('trim', .054, .042, .016, dx, dy, z + .020, .02)
        out.append(S.dot('leaf', (dx - .010, dy + .006), .009, z + .024, 8, .0))
        out.append(S.dot('leafB', (dx + .012, dy - .005), .008, z + .024, 8, .0))
    # 一雙斜放木筷
    out.append(S.line('woodDark', [(.08, .075), (.20, -.045)], .009, z + .018, .04))
    out.append(S.line('woodDark', [(.098, .088), (.215, -.028)], .009, z + .018, .04))
    return out


def hanging_apron(body_slot='leaf', stripe_slot='trim', pocket_slot='cloth', peg_w=.24):
    """flat-on-wall: 掛在實木掛勾條上的立體帆布圍裙（厚木板座＋黃銅圓釘鉤＋脖帶＋皺褶裙身＋口袋與綁帶）"""
    out = [
        # 牆面實木掛鉤座板
        *fbox_b('woodDark', peg_w, .056, .026, 0, .20, .013, .10),
        *fbox_b('knob', .022, .022, .038, 0, .20, .028, .04),
    ]
    # 掛在勾上的脖帶兩側（穩穩繞過黃銅木釘）
    out.append(S.line('rope', [(-.052, .118), (-.024, .178), (0, .204), (.024, .178), (.052, .118)], .014, .032, .06))
    # 圍裙主體（胸片上窄下寬，帶微微立體皺褶與底部折邊）
    out += fbox_b(body_slot, .148, .125, .022, 0, .056, .026, .04)
    out += fbox_b(body_slot, .222, .225, .026, 0, -.108, .028, .05)
    # 橫條飾邊（或圍裙拼色）
    out += fbox(stripe_slot, .224, .026, .028, 0, -.186, .029, .02)
    out += fbox(stripe_slot, .150, .018, .024, 0, .108, .028, .02)
    # 中央前口袋（雙層厚度＋縫線邊）
    out += fbox_b(pocket_slot, .120, .082, .018, 0, -.068, .044, .06)
    out += fbox(stripe_slot, .122, .014, .020, 0, -.032, .045, .03)
    # 左右垂落綁帶
    for sx in (-1, 1):
        out += fbox_b('rope', .020, .145, .014, sx * .118, -.088, .022, .08)
        # 側邊黃銅扣點
        out.append(S.dot('knob', (sx * .108, -.018), .010, .034, 8, .02))
    return out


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


# ------------------------------------------------------------------ soft continuous morning sunbeam (早晨斜陽)
def morning_sunbeam(s, p, u, w, z0, z1, to=(2.20, .48)):
    """從左鐵捲門開口灑進室內地板的柔和連續晨光（對齊左上前來的晨陽方向，單片淡奶白柔光、絕不成黃色方磚！）"""
    t, n = p.dirs(np.array(u))
    o = p.at(np.array(u), 0.)
    # 內縮 0.08m 避開鋼軌陰影，遠端微收圓斜切（柔和不死板）
    a0, b0 = -w / 2 + .08, w / 2 - .08
    a1, b1 = a0 + .12, b0 - .12
    q = [(a0, z0), (b0, z0), (b1, z1), (a1, z1)]
    s.glass.append(S.quad('shine', [(*(o + t[:2] * (x + y * to[1]) + n[:2] * (y * to[0])), .0030) for x, y in q], (0, 0, 1), .0))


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


def _curved_leaf(angle, r_base, z_base, L_len, w_max, rise, droop, s_scale, slot, segs=8):
    """單片多段弧形圓潤葉片（含葉柄、橫向微內凹曲面、圓鈍橢圓葉尖與雙面法線，徹底告別尖角折紙！）"""
    ca, sa = math.cos(angle), math.sin(angle)
    pa, pb = -sa, ca
    # 細葉柄從土面斜接到葉片起點
    r_stem_end = r_base + .020 * s_scale
    z_stem_end = z_base + rise * .28 * s_scale
    out = [post('leafDark', (ca * r_base, sa * r_base, z_base - .015), (ca * r_stem_end, sa * r_stem_end, z_stem_end), .007 * s_scale, .005 * s_scale, 6, k=2, mix=.12)]
    rings = []
    for k in range(segs + 1):
        u = k / segs
        r = r_stem_end + u * L_len * s_scale
        zc = z_stem_end + (rise * math.sin(math.pi * u * .78) - droop * (u ** 1.85)) * s_scale
        # 飽滿圓頭橢圓寬度（類橡皮樹／龜背芋圓潤輪廓，尾端圓弧收尾而非尖刺！）
        t = 2.0 * u - 1.0
        ell = math.sqrt(max(0.0, 1.0 - t * t))
        if k == 0:
            w = .012 * s_scale
        elif k == segs:
            w = .022 * s_scale
        else:
            w = w_max * s_scale * (ell ** .82)
        cup = .010 * s_scale * math.sin(math.pi * u)
        pl = (ca * r - pa * w, sa * r - pb * w, zc + cup)
        pm = (ca * r, sa * r, zc)
        pr = (ca * r + pa * w, sa * r + pb * w, zc + cup)
        rings.append((pl, pm, pr))
    for k in range(segs):
        l0, m0, r0 = rings[k]
        l1, m1, r1 = rings[k + 1]
        mx = .03 + .06 * (k / segs)
        out.append(S.quad(slot, [l0, m0, m1, l1], (0, 0, 1), mx))
        out.append(S.quad(slot, [m0, r0, r1, m1], (0, 0, 1), mx + .05))
        out.append(S.quad('leafDark', [l0, l1, m1, m0], (0, 0, -1), .20))
        out.append(S.quad('leafDark', [m0, m1, r1, r0], (0, 0, -1), .24))
    # 葉尖圓帽（小弧片封口，近看完全圓潤！）
    l_end, m_end, r_end = rings[-1]
    tip_r = r_stem_end + (L_len + .022) * s_scale
    tip_z = m_end[2] - .006 * s_scale
    tip = (ca * tip_r, sa * tip_r, tip_z)
    out.append(cap(slot, [l_end, m_end, tip], (0, 0, 1), .08))
    out.append(cap(slot, [m_end, r_end, tip], (0, 0, 1), .10))
    out.append(cap('leafDark', [l_end, tip, m_end], (0, 0, -1), .22))
    out.append(cap('leafDark', [m_end, tip, r_end], (0, 0, -1), .24))
    return out


def rich_pot_plant(s_scale=.86, seed=3):
    """全店唯一一盆盆栽（嚴格 <= 1！）：24 邊陶土花盆＋托盤＋深色土面＋三層 17 片多段弧形圓潤葉片（無尖角折紙！）"""
    out = [
        *cyl_z('potDeep', .165, .026, 24, 0, 0, 0, .16),
        S.lathe('pot', [(0, .22 * s_scale), (.145 * s_scale, .22 * s_scale), (.155 * s_scale, .19 * s_scale), (.125 * s_scale, .024), (0, .024)], 24, mix=.10),
        S.lathe('potDeep', [(.158 * s_scale, .225 * s_scale), (.158 * s_scale, .195 * s_scale)], 24, mix=.12),
        S.dot('woodDark', (0, 0), .130 * s_scale, .222 * s_scale, 24, .18),
    ]
    tiers = (
        (7, .042, .225, .26, .088, .10, .14, 0.0),
        (6, .026, .235, .20, .076, .17, .09, .48),
        (4, .012, .248, .14, .058, .22, .03, .92),
    )
    for t_idx, (n_leaf, rb, hb, L_len, w_max, rise, droop, phase) in enumerate(tiers):
        for i in range(n_leaf):
            a = i * math.tau / n_leaf + phase + seed * .12
            if t_idx == 0:
                sl = ('leafDark', 'leaf')[i % 2]
            elif t_idx == 1:
                sl = ('leaf', 'leafB')[i % 2]
            else:
                sl = 'leafB'
            out += _curved_leaf(a, rb * s_scale, hb * s_scale, L_len, w_max, rise, droop, s_scale, sl, segs=8)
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


def neighbor_wood_door_shop(s, x0, x1, z0, z1, h=1.64):
    """三層細節右側隔壁老店（與左側灰藍鐵捲門截然不同！）：
    暖米白粉刷牆＋紅磚半高基座＋深胡桃木雙開嵌板門（含黃銅把手、玻璃氣窗）＋左右十字格小窗＋
    綠白條紋斜木棚＋鐵藝圓形茶杯圖案吊牌（無文字！）＋暖石門檻"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    fx = cx - sx / 2 - .014  # 朝左（面向本商店與鏡頭！）
    out = []
    # 主體牆面（米白上牆＋暖紅磚基座＋瓦緣壓頂）
    out += wbox('trim', sx, sy, h, cx, cy, z + h / 2, .08)
    out += wbox('brickB', sx + .03, sy + .03, .48, cx, cy, z + .24, .12)
    out += wbox('mortar', sx + .05, sy + .05, .042, cx, cy, z + .49, .06)
    out += wbox('woodDark', sx + .12, sy + .12, .092, cx, cy, z + h + .046, .14)
    out += wbox('leafDark', sx + .16, sy + .16, .036, cx, cy, z + h + .092, .12)
    # 兩側轉角磚柱收邊
    for dy in (-sy * .45, sy * .45):
        out += wbox('brickDeep', .08, .18, h - .04, fx + .01, cy + dy, z + h / 2, .14)

    # 中央深胡桃木雙開嵌板門（寬 0.86m, 高 1.18m）
    dw, dh = .88, 1.18
    out += wbox('woodDark', .08, dw + .12, dh + .08, fx - .01, cy, z + dh / 2 + .04, .12)
    for sd in (-1, 1):
        dy = sd * (dw / 4 + .005)
        out += wbox('wood', .06, dw / 2 - .025, dh - .04, fx - .022, cy + dy, z + dh / 2 + .03, .08)
        # 下方立體嵌板框
        out += wbox('woodDark', .068, dw / 2 - .10, .38, fx - .026, cy + dy, z + .28, .12)
        out += wbox('woodPale', .072, dw / 2 - .15, .30, fx - .029, cy + dy, z + .28, .06)
        # 門上半部小玻璃窗＋木十字格
        out += wbox('glass', .068, dw / 2 - .11, .42, fx - .026, cy + dy, z + .82, .04)
        out += wbox('woodDark', .074, dw / 2 - .10, .022, fx - .029, cy + dy, z + .82, .10)
        out += wbox('woodDark', .074, .022, .42, fx - .029, cy + dy, z + .82, .10)
        # 門踢腳黃銅護板＋黃銅圓門把
        out += wbox('knob', .072, dw / 2 - .08, .08, fx - .028, cy + dy, z + .09, .05)
        out += wbox('knob', .042, .036, .036, fx - .052, cy + sd * .055, z + .54, .03)
    # 門上橫條玻璃氣窗
    out += wbox('woodDark', .09, dw + .12, .20, fx - .015, cy, z + dh + .12, .12)
    out += wbox('glass', .082, dw - .02, .13, fx - .025, cy, z + dh + .12, .03)
    for dy in (-.18, .18):
        out += wbox('woodDark', .092, .022, .14, fx - .028, cy + dy, z + dh + .12, .10)

    # 左右對稱兩扇十字格木框小窗（含窗台石與花檯，不是盆栽）
    for sd in (-1, 1):
        wy = cy + sd * (sy * .30)
        out += wbox('woodDark', .07, .52, .56, fx - .01, wy, z + .86, .12)
        out += wbox('glass', .064, .42, .46, fx - .020, wy, z + .86, .04)
        out += wbox('trim', .072, .44, .024, fx - .024, wy, z + .86, .03)
        out += wbox('trim', .072, .024, .48, fx - .024, wy, z + .86, .03)
        out += wbox('mortar', .12, .58, .046, fx - .030, wy, z + .57, .08)
        out += wbox('wood', .13, .48, .11, fx - .035, wy, z + .50, .10)

    # 門上方森林綠＋奶白條紋斜遮陽棚（含兩支斜撐木托架，緊接牆面不浮空！）
    aw_w, aw_d, aw_h = sy * .84, .40, z + h * .89
    out += wbox('woodDark', .08, aw_w + .08, .06, fx - .02, cy, aw_h + .04, .14)
    n_st = 7
    sw = aw_w / n_st
    for i in range(n_st):
        sl = 'leafDark' if i % 2 == 0 else 'trim'
        yy0 = cy - aw_w / 2 + i * sw
        yy1 = yy0 + sw
        out.append(S.quad(sl, [(fx - .01, yy0, aw_h + .06), (fx - .01, yy1, aw_h + .06), (fx - aw_d, yy1, aw_h - .14), (fx - aw_d, yy0, aw_h - .14)], (-.45, 0, .89), .05))
        out.append(S.quad(sl, [(fx - aw_d, yy0, aw_h - .21), (fx - aw_d, yy1, aw_h - .21), (fx - aw_d, yy1, aw_h - .14), (fx - aw_d, yy0, aw_h - .14)], (-1, 0, 0), .08))
    for sd in (-1, 1):
        by = cy + sd * (aw_w * .42)
        out.append(post('woodDark', (fx - .01, by, aw_h - .22), (fx - aw_d + .04, by, aw_h - .14), .022, .018, 8, k=2, mix=.14))
        out.append(cap('leafDark', [(fx - .01, by, aw_h + .06), (fx - aw_d, by, aw_h - .14), (fx - aw_d, by, aw_h - .21), (fx - .01, by, aw_h - .21)], (0, sd, 0), .12))

    # 門口暖石階
    out += wbox('mortar', .34, dw + .44, .065, fx - .15, cy, z + .032, .10)
    out += wbox('paveDeep', .40, dw + .52, .028, fx - .18, cy, z + .014, .16)

    # 門側壁燈＋鐵藝圓形掛牌（純幾何茶杯葉圖案，零文字！）
    out += wbox('iron', .14, .06, .06, fx - .06, cy - dw / 2 - .18, z + 1.08, .18)
    out += wbox('bulb', .09, .09, .11, fx - .10, cy - dw / 2 - .18, z + 1.00, .0)
    out += wbox('iron', .12, .12, .03, fx - .10, cy - dw / 2 - .18, z + 1.07, .18)
    # 側懸圓招牌（放在靠近鏡頭的前緣，844×390 右側一眼就看到可愛純圖案吊牌！）
    sy_sign = cy - sy * .38
    out.append(post('iron', (fx, sy_sign, z + 1.38), (fx - .38, sy_sign, z + 1.38), .016, .014, 10, k=2, mix=.18))
    out += wbox('iron', .04, .08, .12, fx - .01, sy_sign, z + 1.38, .18)
    out += move([S.dot('woodDark', (0, 0), .16, .012, 24, .12), S.dot('trim', (0, 0), .136, .016, 24, .0), S.dot('leaf', (0, 0), .078, .020, 20, .04)], np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]]), (fx - .24, sy_sign - .014, z + 1.20))
    out += move([S.dot('woodDark', (0, 0), .16, .012, 24, .12), S.dot('trim', (0, 0), .136, .016, 24, .0), S.dot('leaf', (0, 0), .078, .020, 20, .04)], np.array([[-1., 0., 0.], [0., 0., 1.], [0., 1., 0.]]), (fx - .24, sy_sign + .014, z + 1.20))
    out.append(post('iron', (fx - .24, sy_sign, z + 1.38), (fx - .24, sy_sign, z + 1.33), .012, .012, 8, k=2))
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
    # 左右隔壁未開門小店（左：灰藍鐵捲門；右：米白紅磚＋胡桃木雙開門加十字格小窗，截然不同！）
    neighbor_closed_shop(s, -4.6, -2.65, .9, 5.5, h=1.52, wall_slot='wallDeep', shut_slot='water', yaw_dir='right', style=0)
    neighbor_wood_door_shop(s, 12.75, 14.65, .8, 4.9, h=1.64)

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
    # 左前牆外角落唯一的盆栽（全店盆栽數嚴格 = 1！略往外移，葉尖不碰紅磚牆）
    s.put(rich_pot_plant(.86, seed=3), -.72, 6.38, z, 0, 'out')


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

    # ================= 右牆 g(1) — 「外帶紙杯與早點牆」（木條腰線＋無字海報＋掛圍裙，與左牆完全不對稱！） =================
    p = g(1)
    h_right = Hole(s.u(p, 10.03, 3.85), 1.04, .58, 1.62, .26, (2, 2), 'wood')
    s.wall(p, low=('board', .44), high='wall', holes=[h_right], rail='metal', base=False)
    s.solid += lean_tiles(p, .46, 1.18, holes=[h_right], slot_a='tile', slot_b='tileB', pitch_u=.30, pitch_z=.15, seed=3)
    # 實木水平腰線與垂直飾條（俐落框住海報與圍裙，不懸空伸到圓招牌後面！）
    u_post_end = s.u(p, 10.03, 2.42)
    ur1 = h_right.u + h_right.w / 2 + .06
    s.solid += hang(p, wall_wood_trim_strip(.04, u_post_end, 1.22, .044, .030), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(.04, u_post_end, 1.80, .038, .026), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(ur1, p.L - .04, 1.22, .044, .030), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(ur1, p.L - .04, 1.80, .038, .026), 0.0, 0.0)
    for vz in (.58, 1.24, 2.42, 4.64, 5.76):
        s.solid += hang(p, wall_batten(s.u(p, 10.03, vz), 1.24, 1.78), 0.0, 0.0)
    s.solid += hang(p, takeout_cup_shelf(.74), s.u(p, 10.03, 1.78), 1.02, d=.022)
    s.solid += hang(p, sunrise_emblem_sign(.20), s.u(p, 10.03, 2.82), 1.14, d=.020)
    # 上牆純圖形蘿蔔糕海報（#2）與紅白條紋掛圍裙（靠牆貼合，不伸到檯面！）
    s.solid += hang(p, poster_radish_sunrise(.58, .44), s.u(p, 10.03, 1.82), 1.54, d=.020)
    s.solid += hang(p, hanging_apron('cloth', 'trim', 'woodPale'), s.u(p, 10.03, 4.92), 1.52, d=.016)
    s.solid += hang(p, wall_fan_detail(.155), s.u(p, 10.03, 5.42), 1.26, d=.026)

    # ================= 左牆 g(5) — 「鐵門拉開主視覺牆」（放大加亮捲門＋木條腰線＋無字海報＋掛圍裙） =================
    p = g(5)
    u_sh = s.u(p, -.03, 4.30)
    w_sh = 2.14
    h_sh = Hole(u_sh, w_sh, .56, 1.70, .0, (1, 1), 'cap', glass=False, sill=False)
    s.wall(p, low=None, high='wall', holes=[h_sh], base=False)
    s.solid += lean_tiles(p, .48, 1.24, holes=[h_sh], seed=5)
    s.solid += hang(p, rolling_shutter_half(w_sh, .56, 1.70, open_to=.96), u_sh, 0.0)
    # 上牆實木水平腰線與垂直飾條（於捲門洞兩側斷開）
    ul0 = u_sh + w_sh / 2 + .09
    s.solid += hang(p, wall_wood_trim_strip(ul0, p.L - .04, 1.24, .044, .030), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(ul0, p.L - .04, 1.80, .038, .026), 0.0, 0.0)
    for vz in (.60, 1.52, 2.66):
        s.solid += hang(p, wall_batten(s.u(p, -.03, vz), 1.26, 1.78), 0.0, 0.0)
    # 上牆純圖形吐司荷包蛋海報（#1）與橄欖綠掛圍裙（不對稱於右牆！）
    s.solid += hang(p, poster_toast_egg(.58, .44), s.u(p, -.03, 2.08), 1.54, d=.020)
    s.solid += hang(p, hanging_apron('leaf', 'trim', 'woodPale'), s.u(p, -.03, 1.12), 1.52, d=.016)
    # 實連接外遮雨棚（緊貼外牆頂部鋼樑下方 z=2.02，與加寬鐵捲門對齊！）
    p_ext = K.other_side([p])[0]
    s.out += hang(p_ext, connected_striped_awning(w_sh + .28, .42, .14, 9, ('cloth', 'trim')), p.L - u_sh, 2.02, d=.002)
    # 出餐單夾軌（貼磁磚帶，避開上方海報與圍裙）
    s.solid += hang(p, S.slips(.62, 4, seed=2, slot='metal'), s.u(p, -.03, 1.72), .90, d=.022)
    # 單一柔和連續晨光斜陽（嚴格配合左上晨陽 st.sun 方向，淡暖奶柔光從半開鐵捲門灑進室內！）
    morning_sunbeam(s, p, u_sh, w_sh, .56, .96, to=(2.75, .60))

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
    # 檯面與櫃身獨立，前門改為抽屜／雙門／開放層架／單門混搭（絕不整排相同粉紅門！）
    bench_ss(1, 0, 9, 1, 't', '', r=.04)
    add_varied_back_cabinets(s, row_z=1.0)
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

    # ================= 四個非檯面 '#' 角落（明亮同色磁磚地板＋低淺橡木棧板，絕無深棕破洞！） =================
    # 輕量明亮淺橡木角落墊板 helper（非檯面，高度僅 0.028m，清楚是地板置物區而非深坑）
    def bright_corner_deck(x0, z0, x1, z1, h=.028):
        p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
        cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
        out = wbox('woodDark', sx, sy, .012, cx, cy, .006, .16)
        n = 4
        sw = (sy - .03) / n
        for i in range(n):
            yy = cy - (sy - .03) / 2 + (i + .5) * sw
            out += wbox('woodPale' if i % 2 == 0 else 'wainB', sx - .02, sw - .014, .016, cx, yy, .020, .05)
        return out

    # (0,0)# 後左角落：延續明亮磁磚地板＋淺木棧板上的不鏽鋼油桶與牛皮紙袋捆
    s.solid += bright_corner_deck(.08, .08, .88, .88)
    s.put(steel_oil_can(.25), .32, .36, .028, 12)
    s.put(kraft_bag_bundle(.24, .16, .21), .66, .48, .028, -14)

    # (9,0)# 後右角落：延續明亮磁磚地板＋淺木棧板上的掃把、簸箕與牛皮紙袋捆
    s.solid += bright_corner_deck(9.12, .08, 9.92, .88)
    s.put(shop_broom(.88, 6), 9.58, .38, .028, -135)
    s.put(dustpan(.20), 9.66, .66, .028, -28)
    s.put(kraft_bag_bundle(.22, .16, .18), 9.28, .60, .028, 18)

    # (0,6)# 左前斜切角：與室內相接的明亮奶白磁磚三角地坪（不露出深棕底、不溢出斜磚牆！）
    def floor_poly_ccw(slot, pts_cell, z_h, mix=.04):
        pts_xy = [s.xy(x, z) for x, z in pts_cell]
        area2 = sum(pts_xy[i - 1][0] * pts_xy[i][1] - pts_xy[i][0] * pts_xy[i - 1][1] for i in range(len(pts_xy)))
        if area2 < 0:
            pts_xy = pts_xy[::-1]
        return cap(slot, [(x, y, z_h) for x, y in pts_xy], (0, 0, 1), mix)

    s.solid.append(floor_poly_ccw('tile', [(-.01, 5.99), (1.01, 5.99), (1.01, 7.01)], .0014, .04))
    s.solid.append(floor_poly_ccw('tileB', [(.48, 5.99), (1.01, 5.99), (1.01, 6.52), (.48, 6.52)], .0020, .05))
    # 鐵捲門拉桿掛在左前轉角鋼柱壁掛 U 型鐵座上（頂端勾進掛架、底端貼地，避開 (0,5)= 櫃體與 g(4) 壓頂且絕不浮空！）
    s.put(hook_wall_bracket(), -.007, 6.02, .92, 0)
    s.put(shutter_pull_hook(.92), .10, 6.02, .002, 0)

    # (9,6)# 右前斜切角：明亮奶白磁磚三角地坪（無深棕破洞！）＋紙袋捆＋餐巾筒
    s.solid.append(floor_poly_ccw('tile', [(9.00, 5.99), (10.01, 5.99), (9.00, 7.01)], .0014, .04))
    s.solid.append(floor_poly_ccw('tileB', [(9.00, 5.99), (9.52, 5.99), (9.52, 6.50), (9.00, 6.50)], .0020, .05))
    s.put(kraft_bag_bundle(.22, .16, .16), 9.36, 6.26, .002, -18)
    s.put([*cyl_z('trim', .062, .15, 24, 0, 0, 0, .05), *cyl_z('cloth', .064, .032, 24, 0, 0, .075, .04)], 9.64, 6.18, .002)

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
def _cull_from_fine(s, res):
    """從已通過的精細版幾何直接簡化產生輕量版：
    只剔除遊戲鏡頭看不到的面（背面、底部、被擋住的面、畫面外），
    保留所有外形、圓形輪廓、鐵捲門細節、植物弧葉、海報、圍裙與材質！"""
    from mathutils.bvhtree import BVHTree
    V_, F_, b = [], [], 0
    for nm in ('', '_walls', '_out'):
        v, f, _, _ = res[nm]
        V_.append(v); F_.append(f + b); b += len(v)
    all_v, all_f = np.vstack(V_), np.vstack(F_)
    tree = BVHTree.FromPolygons(all_v.tolist(), all_f.tolist())
    drawn = SH.on_screen(all_v, all_f, SH.EYES[:1] + SH.EYES[3:5])
    out, b = {}, 0
    for nm in ('', '_walls', '_out', '_glass', '_shade'):
        v, f, nn, c = res[nm]
        if nm in ('', '_walls', '_out') and len(f):
            d = drawn[b:b + len(f)]; b += len(f)
            k = SH.in_sight(v, f, tree) | d
            if nm == '_out':
                # 保留地面避免鏡頭微晃時露底
                cent = v[f].mean(1)
                zspan = np.ptp(v[f][:, :, 2], axis=1)
                slot_idx = np.round(c[f[:, 0], 1] * 63).astype(int)
                ground_ids = {SH.SLOTS.index(g) for g in SH.GROUND if g in SH.SLOTS}
                is_g = np.isin(slot_idx, list(ground_ids))
                k |= is_g & (zspan < .02) & (cent[:, 2] < .05) & (np.abs(cent[:, 0]) < s.W / 2 * T + 1.9) & (np.abs(cent[:, 1]) < s.H / 2 * T + 1.6) & np.array([s.inside(q[:2]) < .30 for q in cent])
            f_keep = f[k]
            if len(f_keep):
                ids, g = np.unique(f_keep, return_inverse=True)
                out[nm] = (v[ids], g.reshape(-1, 3), nn[ids], c[ids])
            else:
                out[nm] = (v[:0], f[:0], nn[:0], c[:0])
        elif nm == '_glass' and len(f):
            k = SH.in_sight(v, f, tree)
            f_keep = f[k] if k.any() else f
            ids, g = np.unique(f_keep, return_inverse=True)
            out[nm] = (v[ids], g.reshape(-1, 3), nn[ids], c[ids])
        else:
            out[nm] = (v, f, nn, c)
    return out


def build_standalone(key, make_fn, out_dir, fast=False, stands=True, fine_only=False):
    os.makedirs(out_dir, exist_ok=True)
    info = None
    s_fine, res_fine = SH.build(make_fn, False)
    modes = (False,) if fine_only else ((True,) if fast else (False, True))
    for lite in modes:
        res = _cull_from_fine(s_fine, res_fine) if lite else res_fine
        parts, n = [], {}
        for part, (v, f, nn, c) in res.items():
            p = Part(f'shop_{key}{part}', 'body', 'shop', 'shop', '', v, f, nn)
            p.color, p.extras = c, dict(item=p.name)
            parts.append(p)
            n[part[1:] or 'inside'] = len(f)
        if info is None:
            info = dict(
                venue=s_fine.venue,
                map=s_fine.rows,
                places=s_fine.places,
                palette=s_fine.palette,
                hall=s_fine.hall,
                cells=[s_fine.W, s_fine.H],
                floor=s_fine.floor,
                door=s_fine.door,
                stands=stands,
                waist=s_fine.waist,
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


# ==================================================================
# 2-2 早八的隊伍（10×7，右後大圓角小亭、天空藍與白、淺灰地磚、屋簷大奶茶、公車站牌與排隊腳印）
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
    wall='#d6eaf5',         # 清爽淡晴空藍粉刷牆
    wallDeep='#a9cee2',
    wain='#6da4c9',         # 天空藍木腰牆／烤漆櫃身
    wainB='#8bbbd9',
    wainDeep='#46799c',
    trim='#fbfaf6',         # 潔白木框／飾條
    trimDeep='#cfd8dc',
    reveal='#edf4f8',
    cap='#4f7c9b',          # 深晴藍收邊鋼壓頂
    capDeep='#355870',
    tile='#f7fafb',         # 白瓷方磚 backsplash
    tileB='#dce9f0',        # 淡天藍交錯磚
    grout='#b7cbd6',
    brick='#9eb5c4',        # 淺藍灰細面磚（前牆外基座，區隔 2-1 紅磚！）
    brickB='#8aa3b4',
    brickDeep='#657d8d',
    mortar='#e1e8ec',
    kick='#45525a',
    cab='#77aac9',          # 天空藍廚櫃框
    cabDeep='#50809e',
    cabDoor='#f5f8fa',      # 潔白中性門板
    top='#cbd6db',          # 淺冷灰石材／不鏽鋼檯面
    topDeep='#93a5ad',
    wood='#b89a78',         # 淺白蠟暖木家具與隔板
    woodDark='#7b6147',
    woodPale='#e5d2b5',     # 淺白橡木出餐檯
    knob='#d4ae52',         # 暖黃銅小五金
    glass='#cce8f0',
    glassDeep='#9dc8d6',
    shine='#eef9ff',
    metal='#d8e2e6',
    metalDark='#708792',
    iron='#3e4c54',
    lamp='#5a8dae',         # 搪瓷藍燈罩
    lampDeep='#38637f',
    bulb='#ffea9c',
    gold='#e6b24c',         # 旭日琥珀
    crisp='#b87c42',        # 奶茶茶色
    ember='#df7f42',
    cloth='#4f8bb4',        # 晴空藍帆布／取餐墊
    red='#cf5d47',
    petalA='#e8be8c',       # 珍奶淡焦糖色
    petalB='#fae6a2',
    petalC='#cf8255',
    water='#78b0c4',        # 奶茶杯／公車站 accent
    waterDeep='#4f879c',
    foam='#f7f9fa',
    slate='#364954',        # 深石板藍黑板
    chalk='#f7f8f5',
    rope='#cfb48a',
    pot='#c77952',          # 素陶花盆（全店唯一一盆）
    potDeep='#8d5234',
    leaf='#6a9a58',
    leafDark='#436b37',
    leafB='#91b873',
    pave='#c9cfd2',         # 淺灰車站石板人行道（與 2-1 暖褐人行道區隔！）
    paveB='#bcc3c7',
    paveDeep='#929ba0',
    road='#6e767d',
    roadDeep='#565e65',
    line='#f4f6f5',
    grass='#7fa668',
    grassDeep='#5b7d48',
)

HALL_22 = dict(
    tileA='#eceff1',        # 淺灰白地磚（無分隔線、無區框！）
    tileB='#d8dfe3',
    grout='#bfc8cd',
)


def _lathe_y_up(parts):
    """standing (z-up) -> flat-on-wall (y-up, front +z)"""
    return lay_on_wall(parts)


def giant_milk_tea_cup(scale=1.0):
    """standing 招牌 hero prop：屋簷大奶茶杯（28 邊圓潤杯身＋茶色漸層＋白圓穹蓋＋斜插粗吸管＋小珍珠剪影浮紋＋鋼托盤底座，無文字無品牌！）"""
    s = scale
    out = [
        # 厚實金屬托盤底座＋防風鋼箍
        *cyl_z('iron', .25 * s, .038 * s, 28, 0, 0, 0, .18),
        *cyl_z('metal', .235 * s, .026 * s, 28, 0, 0, .038 * s, .06),
        *cyl_z('trim', .215 * s, .018 * s, 28, 0, 0, .064 * s, .02),
        # 28 邊圓錐杯身（profile 嚴格由上往下排，法線朝外、零漏背！）
        S.lathe('crisp', [(0, .17 * s), (.182 * s, .17 * s), (.165 * s, .082 * s), (0, .082 * s)], 28, mix=.08),
        S.lathe('petalA', [(0, .40 * s), (.215 * s, .40 * s), (.182 * s, .17 * s), (0, .17 * s)], 28, mix=.04),
        S.lathe('trim', [(0, .52 * s), (.234 * s, .52 * s), (.215 * s, .40 * s), (0, .40 * s)], 28, mix=.02),
        # 天空藍杯腰紙環（加厚凸出於杯身外 +0.006m，避免共面閃爍！）
        S.lathe('cloth', [(0, .35 * s), (.216 * s, .35 * s), (.198 * s, .23 * s), (0, .23 * s)], 28, mix=.04),
        S.lathe('trim', [(0, .315 * s), (.216 * s, .315 * s), (.207 * s, .265 * s), (0, .265 * s)], 28, mix=.0),
        # 立體大珍珠粒浮點（繞底圈一圈，近看超可愛！）
    ]
    for i in range(9):
        a = i * math.tau / 9
        out.append(S.blob('woodDark', (math.cos(a) * .168 * s, math.sin(a) * .168 * s, .135 * s), (.030 * s, .030 * s, .028 * s), 10, 6, low=-.4, mix=.12))
    # 捲邊白杯口＋實心奶泡白穹蓋（28 邊弧頂，profile 由上往下，法線朝外！）＋粗斜插吸管
    out += [
        S.lathe('metal', [(0, .545 * s), (.252 * s, .545 * s), (.252 * s, .515 * s), (0, .515 * s)], 28, mix=.04),
        S.lathe('foam', [(0, .732 * s), (.052 * s, .730 * s), (.155 * s, .705 * s), (.222 * s, .635 * s), (.244 * s, .545 * s), (0, .545 * s)], 28, mix=.02),
        S.lathe('trim', [(0, .735 * s), (.060 * s, .735 * s), (.060 * s, .718 * s), (0, .718 * s)], 20, mix=.0),
        post('waterDeep', (.01 * s, 0, .58 * s), (.13 * s, -.04 * s, .96 * s), .030 * s, .030 * s, 16, k=2, mix=.05),
        post('trim', (.13 * s, -.04 * s, .96 * s), (.14 * s, -.044 * s, .985 * s), .032 * s, .032 * s, 16, k=2, mix=.0),
        # 四支小黃銅固定扣夾住杯底（確保穩穩固定在托盤上！）
    ]
    for i in range(4):
        a = i * math.tau / 4 + math.pi / 4
        out.append(post('knob', (math.cos(a) * .20 * s, math.sin(a) * .20 * s, .055 * s), (math.cos(a) * .17 * s, math.sin(a) * .17 * s, .11 * s), .010 * s, .009 * s, 8, k=2))
    return out


def eave_cup_bracket(w=.66, reach=.52):
    """flat-on-wall: 支撐屋簷大奶茶杯的藍白鋼構三角托架（牢牢鎖在牆上＋斜撐，絕不浮空！）"""
    out = [
        # 牆面厚鋼背板＋4 顆黃銅錨栓
        *fbox_b('capDeep', w, .24, .036, 0, -.06, .018, .14),
        *fbox_b('trim', w - .04, .042, reach, 0, .02, reach / 2 + .01, .03),
        *fbox_b('cloth', w, .036, reach + .02, 0, -.018, reach / 2 + .01, .06),
    ]
    for sx in (-w * .38, w * .38):
        out.append(post('iron', (sx, -.15, .026), (sx, -.02, reach - .04), .018, .016, 10, k=2, mix=.18))
        out += fbox('knob', .022, .022, .016, sx, .00, .042, .04)
        out += fbox('knob', .022, .022, .016, sx, -.13, .042, .04)
    return out


def bus_stop_pole(h=1.68):
    """standing 招牌街景道具：車站公車站牌（八角重石座＋藍白條鋼管＋28 邊圓形公車圖示牌＋純幾何站點圖板，零文字！）"""
    out = [
        *cyl_z('paveDeep', .18, .055, 24, 0, 0, 0, .16),
        *cyl_z('capDeep', .12, .065, 20, 0, 0, .055, .14),
        post('trim', (0, 0, .11), (0, 0, h - .22), .030, .028, 16, k=2, mix=.04),
        # 藍白環條
        *cyl_z('cloth', .033, .14, 16, 0, 0, .42, .04),
        *cyl_z('cloth', .033, .14, 16, 0, 0, .86, .04),
        *cyl_z('knob', .035, .036, 16, 0, 0, 1.00, .03),
    ]
    # 中段純幾何時刻路線板（水平圓點路線圖，零文字！）
    box = [
        *fbox_b('capDeep', .28, .32, .030, 0, 0, 0, .12),
        *fbox('trim', .24, .28, .034, 0, 0, .002, .0),
        *fbox('cloth', .20, .048, .036, 0, .085, .003, .04),
        S.line('waterDeep', [(-.075, .02), (.075, .02)], .010, .022, .0),
        S.line('waterDeep', [(-.075, -.05), (.075, -.05)], .010, .022, .0),
    ]
    for dx in (-.06, 0, .06):
        box.append(S.dot('gold' if dx == 0 else 'ember', (dx, .02), .015, .024, 10, .0))
        box.append(S.dot('cloth', (dx, -.05), .013, .024, 10, .0))
    # 轉向朝鏡頭 front (-y)
    Rf = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    out += move(box, Rf, (0, -.036, 1.08))
    # 頂部 28 邊正圓公車圖示牌（雙面＋實心封邊圓盤，零漏背！）
    disc_solid = move(cyl_z('capDeep', .192, .032, 28, 0, 0, -.016, .12), np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]]), (0, 0, h))
    out += disc_solid
    disc_face = [
        S.dot('trim', (0, 0), .168, .002, 28, .0),
        S.dot('cloth', (0, 0), .142, .006, 28, .04),
        # 簡潔立體公車正面剪影（白車身＋雙玻璃窗＋雙車頭燈＋雙輪！）
        *fbox('trim', .155, .112, .010, 0, .008, .012, .0),
        *fbox('waterDeep', .128, .046, .012, 0, .032, .013, .06),
        *fbox('trim', .012, .046, .014, 0, .032, .014, .0),
        S.dot('gold', (-.048, -.024), .016, .020, 12, .0),
        S.dot('gold', (.048, -.024), .016, .020, 12, .0),
        *fbox('iron', .028, .028, .010, -.048, -.060, .012, .20),
        *fbox('iron', .028, .028, .010, .048, -.060, .012, .20),
    ]
    out += move(disc_face, Rf, (0, -.016, h))
    Rb = np.array([[-1., 0., 0.], [0., 0., 1.], [0., 1., 0.]])
    out += move(disc_face, Rb, (0, .016, h))
    return out


def queue_footprints(s, pts_yaw, slot='cloth'):
    """在店外人行道繪製可愛圓潤排隊腳印（一雙雙指引往出餐口 P，絕不在室內地板畫線！）"""
    z = -.0045
    for gx, gz, yaw in pts_yaw:
        cx, cy = s.xy(gx, gz)
        R = turn(math.radians(yaw))
        pair = []
        for sx, dy in ((-.068, .035), (.068, -.035)):
            # 前腳掌橢圓＋後腳跟小圓（柔和白邊＋天藍鞋印）
            pair += move([
                S.dot('trim', (0, .052), .054, .0, 14, .0),
                S.dot('trim', (0, -.058), .036, .0, 12, .0),
                S.dot(slot, (0, .052), .040, .0010, 14, .04),
                S.dot(slot, (0, -.058), .026, .0010, 12, .04),
            ], np.eye(3), (sx, dy, 0))
        s.out += move(pair, R, (cx, cy, z))


def poster_milk_tea_pancake(w=.56, h=.44):
    """flat-on-wall: 2-2 純圖形海報 #1（藍白框＋蛋餅捲＋冰奶茶杯，零文字！）"""
    out = S.framed(w, h, .026, .028, slot='capDeep', face='trim', mix=.06)
    z = .020
    out += fbox('reveal', w - .10, h - .10, .006, 0, 0, z + .002, .04)
    # 左：立體奶茶杯剪影
    out += fbox('petalA', .096, .135, .012, -.11, -.022, z + .010, .04)
    out += fbox('trim', .108, .022, .014, -.11, .054, z + .011, .0)
    out += fbox('cloth', .098, .032, .014, -.11, -.025, z + .012, .04)
    out.append(S.line('waterDeep', [(-.10, .062), (-.075, .125)], .014, z + .014, .0))
    # 右：金黃蛋餅捲圓切（純圖形）
    for dy, sx_ in ((.02, .10), (-.055, .10)):
        out += fbox('gold', .15, .048, .012, sx_, dy, z + .010, .05)
        out += fbox('crisp', .022, .048, .014, sx_ + .064, dy, z + .012, .08)
        out += fbox('trim', .016, .036, .015, sx_ + .064, dy, z + .014, .0)
    return out


def poster_bus_sunrise(w=.56, h=.44):
    """flat-on-wall: 2-2 純圖形海報 #2（早八公車＋朝陽＋藍天條，與左牆不同，零文字！）"""
    out = S.framed(w, h, .026, .028, slot='wood', face='reveal', mix=.06)
    z = .020
    out += fbox('wainB', w - .10, h - .14, .006, 0, .025, z + .002, .04)
    out += fbox('pave', w - .10, .068, .008, 0, -h / 2 + .085, z + .003, .08)
    # 晨陽圓盤＋雲朵
    out.append(S.dot('gold', (.11, .072), .058, z + .008, 22, .0))
    out.append(S.dot('trim', (-.10, .080), .036, z + .009, 14, .0))
    out.append(S.dot('trim', (-.065, .072), .028, z + .009, 14, .0))
    # 可愛側面小黃公車剪影
    out += fbox('gold', .24, .092, .014, -.01, -.042, z + .012, .04)
    out += fbox('trim', .244, .018, .016, -.01, -.068, z + .013, .0)
    for dx in (-.078, -.012, .054):
        out += fbox('waterDeep', .048, .038, .016, dx, -.026, z + .014, .06)
    for dx in (-.078, .062):
        out.append(S.dot('iron', (dx, -.092), .024, z + .016, 14, .14))
    return out


def sky_menu_board(w=.72, h=.44):
    """flat-on-wall: 藍白木框純圖形早八菜單牌（蛋餅／奶茶／外帶杯圖案，零文字！）"""
    out = S.framed(w, h, .026, .028, slot='capDeep', face='slate', mix=.08)
    z = .020
    for sx in (-1, 1):
        for sy in (-1, 1):
            out += fbox('knob', .046, .014, .014, sx * (w / 2 - .026), sy * (h / 2 - .014), z + .008, .04)
            out += fbox('knob', .014, .046, .014, sx * (w / 2 - .014), sy * (h / 2 - .026), z + .008, .04)
    # 標題色條
    out += fbox('cloth', w * .72, .036, .012, 0, h * .28, z + .006, .04)
    # 左列蛋餅
    out += fbox('gold', .10, .052, .014, -w * .28, .045, z + .008, .04)
    out.append(S.line('chalk', [(-w * .14, .045), (w * .30, .045)], .016, z + .004, .02))
    # 右列奶茶
    out += fbox('petalA', .060, .086, .014, -w * .28, -.105, z + .008, .04)
    out += fbox('trim', .068, .016, .016, -w * .28, -.058, z + .010, .0)
    out.append(S.line('chalk', [(-w * .14, -.105), (w * .24, -.105)], .016, z + .004, .02))
    return out


def neighbor_newsstand(s, x0, x1, z0, z1, h=1.50):
    """2-2 左鄰居：暖黃報攤書報亭（與 2-1 完全不同！斜雨遮＋大玻璃窗＋多層書報陳列架＋圓形鐘飾）"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    fx = cx + sx / 2 + .014  # 朝右 facing our shop
    out = [
        *wbox('gold', sx, sy, h, cx, cy, z + h / 2, .10),
        *wbox('woodDark', sx + .04, sy + .04, .34, cx, cy, z + .17, .14),
        *wbox('crisp', sx + .12, sy + .12, .10, cx, cy, z + h + .05, .14),
        # 寬大報攤開窗＋深木內襯＋外凸木台階
        *wbox('woodDark', .08, sy * .76, .66, fx - .01, cy, z + .96, .14),
        *wbox('glass', .07, sy * .68, .54, fx - .002, cy, z + .96, .04),
        *wbox('trim', .076, sy * .70, .024, fx + .004, cy, z + .96, .02),
        *wbox('trim', .076, .024, .56, fx + .004, cy, z + .96, .02),
        *wbox('woodPale', .28, sy * .84, .052, fx + .12, cy, z + .62, .06),
    ]
    # 窗下雜誌報紙陳列架（彩色純幾何封面，絕無文字！）
    covers = ('cloth', 'red', 'petalB', 'leaf', 'water', 'ember')
    for row_i, (hz, offx) in enumerate(((.46, .08), (.28, .16))):
        out += wbox('wood', .10, sy * .78, .024, fx + offx, cy, z + hz - .04, .08)
        for ci in range(5):
            dy = -sy * .30 + ci * (sy * .15)
            out += wbox(covers[(ci + row_i * 2) % len(covers)], .036, .14, .18, fx + offx + .03, cy + dy, z + hz + .05, .04)
    # 琥珀棕斜雨遮棚（緊貼牆面＋斜撐臂）
    aw_w, aw_d, aw_h = sy * .92, .44, z + h * .88
    n_st = 8
    sw = aw_w / n_st
    for i in range(n_st):
        sl = 'crisp' if i % 2 == 0 else 'trim'
        yy0 = cy - aw_w / 2 + i * sw
        yy1 = yy0 + sw
        out.append(S.quad(sl, [(fx + .01, yy0, aw_h + .08), (fx + .01, yy1, aw_h + .08), (fx + aw_d, yy1, aw_h - .12), (fx + aw_d, yy0, aw_h - .12)], (.42, 0, .90), .05))
        out.append(S.quad(sl, [(fx + aw_d, yy0, aw_h - .19), (fx + aw_d, yy1, aw_h - .19), (fx + aw_d, yy1, aw_h - .12), (fx + aw_d, yy0, aw_h - .12)], (1, 0, 0), .08))
    for sd in (-1, 1):
        by = cy + sd * (aw_w * .43)
        out.append(post('woodDark', (fx + .01, by, aw_h - .22), (fx + aw_d - .04, by, aw_h - .12), .020, .016, 8, k=2))
        out.append(cap('crisp', [(fx + .01, by, aw_h + .08), (fx + aw_d, by, aw_h - .12), (fx + aw_d, by, aw_h - .19), (fx + .01, by, aw_h - .19)], (0, sd, 0), .12))
    s.out += out


def neighbor_flower_corner(s, x0, x1, z0, z1, h=1.60):
    """2-2 右鄰居：薄荷綠灰水泥花藝小鋪（與左鄰居暖黃報攤、以及 2-1 右鄰居紅磚木門都截然不同！）"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    fx = cx - sx / 2 - .014  # 朝左
    out = [
        *wbox('leafB', sx, sy, h, cx, cy, z + h / 2, .12),
        *wbox('paveDeep', sx + .04, sy + .04, .42, cx, cy, z + .21, .16),
        *wbox('trim', sx + .08, sy + .08, .052, cx, cy, z + .44, .06),
        *wbox('iron', sx + .10, sy + .10, .085, cx, cy, z + h + .042, .16),
        # 大面拱框櫥窗＋木質雙開側門
        *wbox('trim', .08, sy * .48, 1.05, fx - .01, cy - sy * .14, z + .82, .06),
        *wbox('glass', .072, sy * .40, .88, fx - .022, cy - sy * .14, z + .82, .04),
        *wbox('trim', .082, sy * .42, .026, fx - .026, cy - sy * .14, z + .82, .02),
        *wbox('trim', .082, .026, .90, fx - .026, cy - sy * .14, z + .82, .02),
        # 右側單門（珊瑚橘塗裝！）
        *wbox('trim', .08, .66, 1.18, fx - .01, cy + sy * .28, z + .62, .06),
        *wbox('ember', .066, .54, 1.08, fx - .022, cy + sy * .28, z + .58, .06),
        *wbox('glass', .074, .34, .38, fx - .026, cy + sy * .28, z + .86, .03),
        *wbox('knob', .042, .034, .034, fx - .052, cy + sy * .28 - .16, z + .54, .03),
        # 櫥窗前長木花槽＋柔和花團（非盆栽）
        *wbox('wood', .28, sy * .50, .24, fx - .15, cy - sy * .14, z + .12, .08),
        *wbox('woodDark', .32, sy * .54, .036, fx - .15, cy - sy * .14, z + .25, .14),
    ]
    for i, dy in enumerate(np.linspace(-sy * .32, sy * .04, 6)):
        out.append(S.blob(('leafDark', 'leaf', 'leafB')[i % 3], (fx - .15, cy + float(dy), z + .38), (.14, .16, .15), 9, 5, low=-.4, mix=.06))
        if i % 2 == 0:
            out.append(S.dot('petalB' if i == 0 else 'trim', (fx - .16, cy + float(dy)), .048, z + .52, 10, .0))
            out.append(S.dot('gold', (fx - .16, cy + float(dy)), .020, z + .524, 8, .0))
    # 珊瑚橘／白條紋斜棚（緊接牆面＋木撐臂）
    aw_w, aw_d, aw_h = sy * .86, .38, z + h * .90
    n_st = 7
    sw = aw_w / n_st
    for i in range(n_st):
        sl = 'ember' if i % 2 == 0 else 'trim'
        yy0 = cy - aw_w / 2 + i * sw
        yy1 = yy0 + sw
        out.append(S.quad(sl, [(fx - .01, yy0, aw_h + .06), (fx - .01, yy1, aw_h + .06), (fx - aw_d, yy1, aw_h - .14), (fx - aw_d, yy0, aw_h - .14)], (-.45, 0, .89), .05))
        out.append(S.quad(sl, [(fx - aw_d, yy0, aw_h - .20), (fx - aw_d, yy1, aw_h - .20), (fx - aw_d, yy1, aw_h - .14), (fx - aw_d, yy0, aw_h - .14)], (-1, 0, 0), .08))
    for sd in (-1, 1):
        by = cy + sd * (aw_w * .42)
        out.append(post('iron', (fx - .01, by, aw_h - .20), (fx - aw_d + .04, by, aw_h - .14), .018, .016, 8, k=2))
    # 前緣圓形花朵吊牌（實心封邊圓盤，零漏背、無文字！）
    sy_s = cy - sy * .39
    out.append(post('iron', (fx, sy_s, z + 1.38), (fx - .36, sy_s, z + 1.38), .015, .013, 10, k=2))
    out += move(cyl_z('capDeep', .152, .026, 24, 0, 0, -.013, .10), np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]]), (fx - .24, sy_s, z + 1.21))
    out += move([S.dot('trim', (0, 0), .128, .003, 24, .0), S.dot('ember', (0, 0), .062, .007, 16, .04), S.dot('gold', (0, 0), .028, .010, 12, .0)], np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]]), (fx - .24, sy_s - .013, z + 1.21))
    out += move([S.dot('trim', (0, 0), .128, .003, 24, .0), S.dot('ember', (0, 0), .062, .007, 16, .04), S.dot('gold', (0, 0), .028, .010, 12, .0)], np.array([[-1., 0., 0.], [0., 0., 1.], [0., 1., 0.]]), (fx - .24, sy_s + .013, z + 1.21))
    s.out += out


def street_22(s):
    """2-2 清晨車站旁街景：淺灰車站石板人行道＋排隊腳印＋公車站牌＋候車長椅＋路燈＋黃色報攤／薄荷花藝兩間不同鄰店"""
    z = -.009
    s.out.append(ground(s, 'road', [(-8.5, -6.5), (18.5, -6.5), (18.5, 14.5), (-8.5, 14.5)], z - .065))
    sw_x0, sw_x1, sw_z0, sw_z1 = -1.75, 11.75, -.55, 8.75
    s.out.append(ground(s, 'paveDeep', [(sw_x0, sw_z0), (sw_x1, sw_z0), (sw_x1, sw_z1), (sw_x0, sw_z1)], z - .006))
    inside = lambda x, y: s.inside((x, y)) > .20
    s.out += paving(s, (sw_x0 - s.W / 2) * T, (sw_x1 - s.W / 2) * T, (s.H / 2 - sw_z1) * T, (s.H / 2 - sw_z0) * T, z, a=.74, seed=22, skip=inside)

    curb_pts = [(sw_x0, sw_z0), (sw_x0, sw_z1), (sw_x1, sw_z1), (sw_x1, sw_z0)]
    s.out.append(strip(s, 'trimDeep', curb_pts, .12, z + .010, off=-.12)[0])
    c0, c1 = s.xy(sw_x0, sw_z1), s.xy(sw_x1, sw_z1)
    s.out.append(S.quad('trimDeep', [(c0[0], c0[1], z - .065), (c1[0], c1[1], z - .065), (c1[0], c1[1], z + .010), (c0[0], c0[1], z + .010)], (0, -1, 0), .35))

    # 馬路白色候車停靠框（在馬路而非店內！）＋斑馬線
    for i in range(4):
        x, y = s.xy(10.8 + i * .72, 9.55)
        s.out.append(S.quad('line', [(x - .22, y - .38, z - .061), (x + .22, y - .38, z - .061), (x + .22, y + .38, z - .061), (x - .22, y + .38, z - .061)], (0, 0, 1), .0))
    for i in range(4):
        x, y = s.xy(-2.22, 4.6 + i * .74)
        s.out.append(S.quad('line', [(x - .30, y - .12, z - .061), (x + .30, y - .12, z - .061), (x + .30, y + .12, z - .061), (x - .30, y + .12, z - .061)], (0, 0, 1), .0))

    # 對面與左右鄰地
    s.out.append(ground(s, 'pave', [(-6.5, 10.2), (16.5, 10.2), (16.5, 14.0), (-6.5, 14.0)], z - .004, mix=.12))
    s.out.append(ground(s, 'pave', [(-6.8, -5.0), (-2.55, -5.0), (-2.55, 8.75), (-6.8, 8.75)], z - .004, mix=.12))
    s.out.append(ground(s, 'pave', [(12.60, -5.0), (17.0, -5.0), (17.0, 8.75), (12.60, 8.75)], z - .004, mix=.12))
    neighbor_newsstand(s, -4.65, -2.65, 1.0, 5.5, h=1.50)
    neighbor_flower_corner(s, 12.68, 14.68, 1.0, 5.3, h=1.60)

    # 後側站區低矮藍灰欄杆與花叢（窗外清新街景！）
    s.out.append(ground(s, 'paveDeep', [(-2.6, -4.6), (12.6, -4.6), (12.6, -.50), (-2.6, -.50)], z - .004))
    s.out.append(ground(s, 'grass', [(-2.4, -4.2), (12.4, -4.2), (12.4, -2.05), (-2.4, -2.05)], z + .004, mix=.12))
    bx0, by0 = s.xy(2.0, -1.05); bx1, _ = s.xy(7.8, -1.05)
    s.out += wbox('cap', bx1 - bx0, .38, .26, (bx0 + bx1) / 2, by0, z + .13, .10)
    s.out += wbox('trim', bx1 - bx0 + .04, .42, .042, (bx0 + bx1) / 2, by0, z + .27, .04)
    rng_g = np.random.default_rng(220)
    for i, bx in enumerate(np.linspace(2.25, 7.55, 18)):
        bz = -1.05 + float(rng_g.uniform(-.09, .09))
        br = float(rng_g.uniform(.14, .21))
        px, py = s.xy(float(bx), bz)
        s.out.append(S.blob(('leafDark', 'leaf', 'leafB')[i % 3], (px, py, z + .34 + br * .75), (br * 1.12, br * .88, br * .90), 10, 5, low=-.4, mix=.06))
        if i % 3 == 1:
            s.out.append(S.dot('trim' if i % 2 else 'petalB', (px, py - .03), .054, z + .58 + br * .45, 12, .0))
            s.out.append(S.dot('gold', (px, py - .03), .022, z + .584 + br * .45, 8, .0))

    # 可愛的早八排隊腳印（店外人行道引導往出餐口 P (2..3, 6)！）
    queue_footprints(s, [
        (10.55, 7.15, 25),
        (10.00, 7.75, 58),
        (9.10, 8.15, 82),
        (8.05, 8.20, 90),
        (6.95, 8.20, 90),
        (5.85, 8.20, 90),
        (4.75, 8.20, 95),
        (3.65, 8.10, 112),
        (2.85, 7.90, 130),
    ], slot='cloth')

    # 公車站牌（右前人行道醒目清晰，略轉朝鏡頭！）＋候車木長椅＋路燈＋單車＋黑板架
    s.put(bus_stop_pole(1.68), 10.96, 5.42, z, -12, 'out')
    s.put(grounded_bench(.92), 11.24, 3.65, z, -90, 'out')
    s.put(grounded_street_lamp(1.56), -1.24, 6.26, z, 0, 'out')
    s.put(S.bicycle('water'), -1.22, 2.75, z, 88, 'out')
    s.put(morning_easel(.54, .34), -0.82, 5.18, z, 18, 'out')
    # 右前角落唯一一盆盆栽（三層 17 片弧形圓頭葉，全店盆栽數 = 1！）
    s.put(rich_pot_plant(.86, seed=7), 10.82, 6.50, z, 0, 'out')


def shop_2_2():
    """2-2 早八的隊伍（10×7）：右後角大圓角車站小亭、天空藍與白、淺灰地磚；
    招牌：左外屋簷托架上的大奶茶杯＋店外公車站牌與排隊腳印。"""
    pts = [
        (-.03, -.03, 0),      # 0: back wall -> arc start
        (10.03, -.03, 1.05),  # 1: BIG rounded back-right corner (r=1.05 cells)
        (10.03, 6.00, 0),     # 2: right tall wall
        (10.03, 7.03, 0),     # 3: front-right low corner
        (-.03, 7.03, 0),      # 4: front open service wall
        (-.03, 6.00, 0),      # 5: front-left low corner
    ]
    s = Shop(
        '2-2',
        VENUE,
        MAP_22,
        pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[0, 2], [6, 6]], wash=None, washed=None),
        PAL_22,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_22
    g = lambda i: s.seg[(i, 'line')]
    A_br = s.seg[(1, 'arc')]
    A_br.deg = 6  # 超滑順大圓角！

    # ================= 後牆 g(0) + 大圓角 A_br =================
    p = g(0)
    h_back = Hole(s.u(p, 4.95, -.03), 2.38, .56, 1.38, .0, (3, 1), 'cap')
    s.wall(p, low=None, high='wall', holes=[h_back], base=False)
    s.solid += lean_tiles(p, .48, 1.24, holes=[h_back], slot_a='tile', slot_b='tileB', seed=12)
    s.solid += hang(p, morning_clock(.118), s.u(p, 1.48, -.03), .92, d=.020)
    s.solid += hang(p, S.rail(.76, [(-.26, S.tool('turner', .20)), (0, S.tool('ladle', .20)), (.26, S.tool('whisk', .19))]), s.u(p, 2.25, -.03), .78, d=.024)
    s.solid += hang(p, wall_sconce_lamp(), s.u(p, 3.05, -.03), .86, d=.020)
    s.solid += hang(p, sky_menu_board(.72, .44), s.u(p, 7.62, -.03), .84, d=.022)
    # 右後大圓角牆：順著圓弧貼白瓷磚＋真正弧形木腰線（緊貼曲面絕不拉直穿空！）
    s.wall(A_br, low=None, high='wall', base=False)
    s.solid += lean_tiles(A_br, .48, 1.24, slot_a='tile', slot_b='tileB', seed=14)
    us_arc = A_br.steps(6)
    arc_prof = [(0, 0, 0, -1), (.026, 0, 1, -.2), (.026, .040, 1, .2), (0, .040, 0, 1)]
    s.solid.append(run(A_br, us_arc, arc_prof, 'trim', 1.22, mix=.04))
    s.solid.append(run(A_br, us_arc, arc_prof, 'trim', 1.78, mix=.04))
    # 圓角內壁上方可愛小旭日浮雕圓牌（低至 0.90m，844×390 可見！）
    s.solid += hang(A_br, sunrise_emblem_sign(.18), A_br.L / 2, .90, d=.022)

    # ================= 右牆 g(1) — 飲料機與杯子牆（上牆補滿海報、木作腰線、掛圍裙！） =================
    p = g(1)
    h_right = Hole(s.u(p, 10.03, 4.45), .92, .58, 1.56, .22, (2, 2), 'trim')
    s.wall(p, low=('board', .44), high='wall', holes=[h_right], rail='trim', base=False)
    s.solid += lean_tiles(p, .46, 1.18, holes=[h_right], slot_a='tile', slot_b='tileB', seed=16)
    u_r0 = s.u(p, 10.03, 3.65)
    u_r1 = h_right.u + h_right.w / 2 + .06
    s.solid += hang(p, wall_wood_trim_strip(.04, u_r0, 1.22, .042, .028, slot='trim', edge='capDeep'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(.04, u_r0, 1.80, .036, .024, slot='trim', edge='capDeep'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(u_r1, p.L - .04, 1.22, .042, .028, slot='trim', edge='capDeep'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(u_r1, p.L - .04, 1.80, .036, .024, slot='trim', edge='capDeep'), 0.0, 0.0)
    for vz in (1.30, 2.38, 3.60, 5.20, 5.84):
        s.solid += hang(p, wall_batten(s.u(p, 10.03, vz), 1.24, 1.78, slot='trim'), 0.0, 0.0)
    s.solid += hang(p, takeout_cup_shelf(.74), s.u(p, 10.03, 1.82), 1.00, d=.022)
    s.solid += hang(p, poster_bus_sunrise(.56, .44), s.u(p, 10.03, 2.98), 1.54, d=.020)
    s.solid += hang(p, hanging_apron('cloth', 'trim', 'gold'), s.u(p, 10.03, 1.82), 1.52, d=.016)
    s.solid += hang(p, wall_fan_detail(.15), s.u(p, 10.03, 5.52), 1.28, d=.026)

    # ================= 左牆 g(5) — 屋簷大奶茶杯＋寬景藍白窗＋海報與圍裙 =================
    p = g(5)
    h_left = Hole(s.u(p, -.03, 3.92), 1.86, .58, 1.58, .0, (3, 1), 'trim')
    s.wall(p, low=None, high='wall', holes=[h_left], base=False)
    s.solid += lean_tiles(p, .48, 1.24, holes=[h_left], slot_a='tile', slot_b='tileB', seed=18)
    ul_a = s.u(p, -.03, 2.48)
    ul_b = s.u(p, -.03, 5.38)
    s.solid += hang(p, wall_wood_trim_strip(ul_a, p.L - .04, 1.24, .042, .028, slot='trim', edge='capDeep'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(ul_a, p.L - .04, 1.80, .036, .024, slot='trim', edge='capDeep'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(.04, ul_b, 1.24, .042, .028, slot='trim', edge='capDeep'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(.04, ul_b, 1.80, .036, .024, slot='trim', edge='capDeep'), 0.0, 0.0)
    for vz in (.58, 1.52, 2.44, 5.42, 5.82):
        s.solid += hang(p, wall_batten(s.u(p, -.03, vz), 1.26, 1.78, slot='trim'), 0.0, 0.0)
    s.solid += hang(p, poster_milk_tea_pancake(.56, .44), s.u(p, -.03, 1.98), 1.54, d=.020)
    s.solid += hang(p, hanging_apron('water', 'trim', 'petalA'), s.u(p, -.03, 1.05), 1.52, d=.016)
    s.solid += hang(p, S.slips(.60, 4, seed=22, slot='metal'), s.u(p, -.03, 1.72), .90, d=.022)
    # 屋簷上的招牌大奶茶杯！（高架在藍白條紋遮陽棚「上面」＋三角鋼托架，844×390 與 667×325 一眼看到完整大奶茶！）
    p_ext = K.other_side([p])[0]
    s.out += hang(p_ext, connected_striped_awning(2.14, .38, .12, 9, ('cloth', 'trim')), p.L - h_left.u, 1.66, d=.002)
    u_cup_ext = p.L - s.u(p, -.03, 4.25)
    s.out += hang(p_ext, eave_cup_bracket(.64, .56), u_cup_ext, 1.68, d=.002)
    cx_cup, cy_cup = s.xy(-.03 - .16 - .30, 4.25)
    s.out += move(giant_milk_tea_cup(1.08), turn(math.radians(-18)), (cx_cup, cy_cup, 1.71))
    # 柔和晨光斜射進室內（搭配左上晨陽，淡天藍白光，不成黃磚！）
    morning_sunbeam(s, p, h_left.u, h_left.w, h_left.z0, h_left.z1, to=(2.45, .52))

    # ================= 前排開放出餐口 g(2), g(3), g(4) =================
    for q in (g(2), g(3), g(4)):
        s.wall(q, None, base=False, outer='wall', tall=.26, coping='cap')
    s.clad([g(2), g(3), g(4)], .0, .25, 'brick', seed=22, slot='mortar')
    s.band([g(0), A_br, g(1), g(5)], 1.88, 'cap')
    eq = .080 / T
    s.put(corner_post(WALL_H + .038, .195), -.03 - eq, 6.00, 0.0)
    s.put(corner_post(WALL_H + .038, .195), 10.03 + eq, 6.00, 0.0)

    # ================= 工作檯與混搭櫃門（100% 符合 MAP_22，所有 = 檯面淨空！） =================
    def bench_sky(x0, z0, x1, z1, wall='', face='', r=.04):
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

    # 後排 row 0 (1..9)：混搭單門／抽屜／雙門／開放層架（絕不整排一樣！）
    bench_sky(1, 0, 9, 1, 't', '', r=.04)
    add_varied_back_cabinets(s, row_z=1.0)
    # 左排 col 0 (1..6)
    bench_sky(0, 1, 1, 6, 'l', 'r', r=.04)
    # 右排 col 9 (1..6)：含 (9,1)3, (9,2..3)M, (9,4)=, (9,5)3
    bench_sky(9, 1, 10, 6, 'r', 'l', r=.04)
    # 前排出餐檯 row 6 (1..8)：淺白蠟橡木拼板（(8,6)T 留空給垃圾桶！）
    O_front = s.counter([(1.0, 6.0, .04), (8.0, 6.0, .04), (8.0, 7.02, 0), (1.0, 7.02, 0)], doors=(), top='woodPale', body='wain', front='cabDoor')
    wood_plank_top(s, 1.0, 6.0, 8.0, 6.96, n_planks=5, seed=22, slots=('woodPale', 'rope', 'woodPale', 'trim'))
    add_shaker_doors(s, [(x + .5, 6.0 + .034 / T, 180, .60) for x in range(1, 8)], panel='cabDoor', frame='wain', metal='knob')
    s.solid += K.slats(O_front, .064, TOP - .062, .036, pitch=.145, slot='wain', gap=.010)
    for col in (2, 3):
        s.put(pickup_mat_flush(.58), col + .5, 7.00, 0.0, 0)

    # ================= 四個非檯面 '#' 角落（明亮同色地坪＋淺木棧板，絕無深棕破洞！） =================
    def bright_deck(x0, z0, x1, z1):
        p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
        cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
        out = wbox('woodDark', sx, sy, .012, cx, cy, .006, .16)
        sw = (sy - .03) / 4
        for i in range(4):
            yy = cy - (sy - .03) / 2 + (i + .5) * sw
            out += wbox('woodPale' if i % 2 == 0 else 'trim', sx - .02, sw - .014, .016, cx, yy, .020, .05)
        return out

    s.solid += bright_deck(.08, .08, .88, .88)
    s.put(steel_oil_can(.24), .32, .34, .028, 10)
    s.put(kraft_bag_bundle(.24, .16, .20), .66, .48, .028, -16)

    # 右後大圓角 (9,0)#：用弧形地坪補平（匹配淺灰地磚，絕不露黑洞！）
    arc_pts = A_br.at(A_br.steps(6), .002)
    q_br = [(*p, .0016) for p in arc_pts] + [(*s.xy(9.0, 1.0), .0016)]
    s.solid.append(cap('tile', q_br, (0, 0, 1), .04))
    s.put(shop_broom(.86, 6), 9.40, .42, .002, -138)
    s.put(dustpan(.20), 9.52, .68, .002, -26)

    # 前左 (0,6)# 與前右 (9,6)# 角落地坪
    s.put(kraft_bag_bundle(.22, .16, .18), .44, 6.46, .002, 16)
    s.put([*cyl_z('trim', .062, .14, 24, 0, 0, 0, .04), *cyl_z('cloth', .064, .030, 24, 0, 0, .07, .04)], .68, 6.28, .002)
    s.put(kraft_bag_bundle(.24, .16, .18), 9.46, 6.32, .002, -14)
    s.put([*cyl_z('trim', .060, .14, 24, 0, 0, 0, .04), *cyl_z('water', .062, .030, 24, 0, 0, .07, .04)], 9.32, 6.66, .002)

    # 地板點狀微紋理（嚴格無分隔線、無區框！）
    zd, dr = .0016, .042
    for c in range(2, 9):
        for r in range(2, 6):
            if c in (4, 5) and r in (2, 3, 4):
                continue
            cx, cy = s.xy(c, r)
            col = 'cloth' if (c + r) % 2 == 0 else 'petalA'
            s.solid.append(S.dot(col, (cx, cy), dr * .72, zd, 12, .08))
            s.solid.append(S.dot('trim', (cx, cy), dr * .30, zd + .0006, 10, .0))

    street_22(s)
    mask = [
        'kkkkkkkkk ',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
    ]
    s.tiled(mask, kitchen='floor_kitchen', dining_='floor_planks')
    return s


REGISTRY['2-2'] = (shop_2_2, True)


# ==================================================================
# 2-3 一份套餐（10×7，左後斜切老店、橘紅磚與深胡桃木、三格套餐圖、雞蛋掛架、大木窗）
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
    wall='#f0e0c4',         # 溫潤米白老牆灰泥
    wallDeep='#ccb590',
    wain='#6f4a30',         # 深胡桃木腰牆／櫃框（和 2-1 黃、2-2 藍截然不同！）
    wainB='#8a5f3f',
    wainDeep='#4d311f',
    trim='#f5ecda',         # 暖米白收邊
    trimDeep='#cfbe9f',
    reveal='#ede0c8',
    cap='#5a3c28',          # 深木／深古銅壓頂
    capDeep='#3c2719',
    tile='#f5ede0',         # 溫潤奶油磚
    tileB='#e3cfb6',
    grout='#b89e82',
    brick='#be6843',        # 橘紅復古面磚（2-3 主角材質！）
    brickB='#aa5736',
    brickDeep='#7f3c24',
    mortar='#dfcbb0',
    kick='#3e2d22',
    cab='#7a5136',          # 深胡桃木廚櫃框
    cabDeep='#523522',
    cabDoor='#ede0c9',      # 復古米白門板
    top='#d4c6b0',          # 溫潤米灰水磨石檯面（帶拼接縫）
    topDeep='#9f8f79',
    wood='#8b5d3b',         # 胡桃暖木家具
    woodDark='#533622',
    woodPale='#cda06d',     # 暖焦糖橡木出餐檯
    knob='#d4a446',         # 舊黃銅五金
    glass='#d7e5e0',
    glassDeep='#aec2bc',
    shine='#ffefd0',
    metal='#c5c9c8',
    metalDark='#6f7370',
    iron='#3b3532',
    lamp='#b86d37',         # 復古赤銅燈罩
    lampDeep='#7f451e',
    bulb='#ffdf8e',
    gold='#e6b148',
    crisp='#b56f32',
    ember='#c95b30',
    cloth='#a64f33',        # 復古磚紅帆布／取餐墊
    red='#b24432',
    petalA='#e4b17b',
    petalB='#f7dca0',
    petalC='#c77145',
    water='#6f8d96',        # 藍灰老鄰居石牆
    waterDeep='#4e6a73',
    foam='#f3eee4',
    slate='#3c3631',        # 深炭褐老黑板
    chalk='#f5eee0',
    rope='#caa878',
    pot='#b8633e',          # 素陶花盆（全店唯一一盆）
    potDeep='#7f3f26',
    leaf='#638b4e',
    leafDark='#3e5e30',
    leafB='#87aa69',
    pave='#c6b6a2',         # 復古老街暖石板
    paveB='#b7a691',
    paveDeep='#8c7c68',
    road='#6c6966',
    roadDeep='#55524f',
    line='#efe8d8',
    grass='#769458',
    grassDeep='#526b3b',
)

HALL_23 = dict(
    tileA='#e7d7be',        # 暖燕麥／古陶石地磚（無分隔線、無區框！）
    tileB='#d4be9e',
    grout='#b79f80',
)


def combo_triptych(w=.94, h=.42):
    """flat-on-wall 2-3 招牌物件：三格胡桃木框立體套餐圖（①蛋餅＋奶茶 ②蘿蔔糕 ③蘿蔔糕＋奶茶，零文字！）"""
    out = []
    pw = (w - .08) / 3
    for i in range(3):
        cx = -w / 2 + pw / 2 + i * (pw + .04)
        fr = S.framed(pw, h, .022, .024, slot='woodDark', face='trim', mix=.08)
        z = .018
        bg_slot = ('reveal', 'petalA', 'reveal')[i]
        fr += fbox(bg_slot, pw - .065, h - .08, .006, 0, .01, z + .002, .06)
        # 頂部小黃銅圓釘
        fr.append(S.dot('knob', (0, h / 2 - .015), .011, z + .012, 10, .02))
        if i in (0, 2):
            # 奶茶小杯浮雕（右側）
            fr += fbox('petalA', .058, .086, .012, .052, -.018, z + .010, .04)
            fr += fbox('trim', .066, .016, .014, .052, .030, z + .012, .0)
            fr += fbox('cloth', .060, .022, .014, .052, -.020, z + .013, .04)
            fr.append(S.line('waterDeep', [(.055, .038), (.072, .082)], .010, z + .014, .0))
        if i == 0:
            # 蛋餅捲（左側）
            fr += fbox('gold', .092, .044, .012, -.042, -.030, z + .010, .05)
            fr += fbox('crisp', .018, .044, .014, -.002, -.030, z + .012, .08)
            fr += fbox('gold', .082, .038, .012, -.042, .026, z + .010, .04)
        elif i == 1:
            # 居中蘿蔔糕盤＋焦邊方塊
            fr.append(S.dot('trim', (0, -.022), .088, z + .009, 24, .0))
            fr += fbox('crisp', .060, .046, .014, -.022, -.014, z + .014, .08)
            fr += fbox('trim', .048, .034, .016, -.022, -.014, z + .016, .02)
            fr += fbox('crisp', .058, .044, .014, .026, -.038, z + .014, .08)
            fr += fbox('trim', .046, .032, .016, .026, -.038, z + .016, .02)
        else:
            # 蘿蔔糕（左側）＋加號小黃銅點
            fr += fbox('crisp', .078, .056, .012, -.046, -.026, z + .010, .08)
            fr += fbox('trim', .062, .042, .014, -.046, -.026, z + .012, .02)
            fr.append(S.dot('knob', (.005, -.022), .012, z + .014, 10, .0))
        # 底緣套餐小色點識別（1/2/3 點）
        for di in range(i + 1):
            dx = (di - i / 2) * .030
            fr.append(S.dot('ember', (dx, -h / 2 + .035), .009, z + .012, 8, .0))
        out += move(fr, np.eye(3), (cx, 0, 0))
    return out


def egg_basket_rack(w=.58):
    """flat-on-wall 2-3 招牌物件：高掛牆上的鍛鐵雞蛋掛籃架（雙層鐵絲籃裝飾＋素色木雕蛋形擺飾，明顯掛在高牆上非可拿食材！）"""
    out = [
        # 胡桃木背板＋雙黃銅壁鎖螺絲
        *fbox_b('woodDark', w, .072, .024, 0, .14, .012, .12),
        *fbox('iron', w - .04, .016, .026, 0, .14, .034, .18),
    ]
    for sx in (-1, 1):
        bx = sx * (w * .25)
        out.append(S.dot('knob', (sx * w * .42, .14), .012, .028, 10, .02))
        # 懸吊鐵絲勾
        out.append(post('iron', (bx, .14, .034), (bx, .06, .066), .008, .008, 8, k=2))
        # 鍛鐵籃筐（底＋前圍欄＋側條＋上下兩圈鐵環，高掛裝飾）
        out += fbox_b('woodDark', .21, .020, .13, bx, -.05, .072, .14)
        out += fbox('iron', .218, .014, .012, bx, .03, .132, .20)
        out += fbox('iron', .218, .014, .012, bx, -.045, .132, .20)
        for rx in np.linspace(bx - .092, bx + .092, 5):
            out.append(post('iron', (float(rx), -.05, .132), (float(rx), .03, .132), .006, .006, 6, k=2))
        # 籃內溫潤裝飾蛋形擺件（淺米白／淺褐陶瓷彩蛋）
        for ex, ez, col in ((-.055, .065, 'trim'), (0.0, .078, 'petalA'), (.055, .068, 'trim'), (-.025, .086, 'petalA'), (.028, .088, 'trim')):
            out.append(S.blob(col, (bx + ex, -.002, ez), (.030, .038, .026), 10, 6, low=-.2, mix=.06))
    return out


def poster_old_kettle(w=.54, h=.42):
    """flat-on-wall: 2-3 純圖形復古海報（赤銅老水壺＋蒸氣＋木桌面，零文字！）"""
    out = S.framed(w, h, .026, .028, slot='woodDark', face='reveal', mix=.06)
    z = .020
    out += fbox('tileB', w - .10, h - .14, .006, 0, .025, z + .002, .06)
    out += fbox('wood', w - .10, .068, .008, 0, -h / 2 + .085, z + .003, .08)
    # 復古銅壺剪影
    out.append(S.dot('lamp', (0, -.025), .092, z + .010, 22, .04))
    out.append(S.dot('lampDeep', (0, -.025), .068, z + .012, 20, .08))
    out.append(S.line('woodDark', [(-.075, .04), (0, .10), (.075, .04)], .014, z + .013, .08))
    out.append(S.line('lamp', [(.075, -.02), (.135, .03)], .022, z + .012, .04))
    out.append(S.line('chalk', [(.145, .055), (.160, .095)], .010, z + .014, .0))
    out.append(S.line('chalk', [(.122, .068), (.135, .108)], .009, z + .014, .0))
    return out


def neighbor_slate_teahouse(s, x0, x1, z0, z1, h=1.58):
    """2-3 左鄰居：青灰石牆老茶鋪（直木格柵窗＋暖黃紙燈籠＋黑瓦挑簷，和 2-1/2-2 完全不同！）"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    fx = cx + sx / 2 + .014  # 朝右
    out = [
        *wbox('water', sx, sy, h, cx, cy, z + h / 2, .12),
        *wbox('paveDeep', sx + .04, sy + .04, .38, cx, cy, z + .19, .16),
        *wbox('iron', sx + .16, sy + .16, .09, cx, cy, z + h + .045, .18),
        # 大面深木直格柵拉窗＋暖米內燈底
        *wbox('woodDark', .08, sy * .74, .88, fx - .01, cy, z + .90, .14),
        *wbox('reveal', .066, sy * .64, .74, fx - .002, cy, z + .90, .06),
    ]
    for i in range(9):
        dy = -sy * .28 + i * (sy * .07)
        out += wbox('wood', .076, .026, .76, fx + .004, cy + dy, z + .90, .08)
    out += wbox('woodDark', .080, sy * .68, .030, fx + .006, cy, z + .90, .12)
    # 挑出深木瓦棚＋鐵桿掛兩盞圓紙燈籠（由上往下 lathe 零漏背！）
    aw_w, aw_d, aw_h = sy * .92, .42, z + h * .88
    out.append(S.quad('iron', [(fx + .01, cy - aw_w / 2, aw_h + .10), (fx + .01, cy + aw_w / 2, aw_h + .10), (fx + aw_d, cy + aw_w / 2, aw_h - .10), (fx + aw_d, cy - aw_w / 2, aw_h - .10)], (.42, 0, .90), .12))
    out.append(S.quad('woodDark', [(fx + aw_d, cy - aw_w / 2, aw_h - .16), (fx + aw_d, cy + aw_w / 2, aw_h - .16), (fx + aw_d, cy + aw_w / 2, aw_h - .10), (fx + aw_d, cy - aw_w / 2, aw_h - .10)], (1, 0, 0), .14))
    for sd in (-1, 1):
        ly = cy + sd * (aw_w * .36)
        out.append(post('woodDark', (fx + .01, ly, aw_h - .18), (fx + aw_d - .04, ly, aw_h - .10), .020, .016, 8, k=2))
        out.append(cap('iron', [(fx + .01, ly, aw_h + .10), (fx + aw_d, ly, aw_h - .10), (fx + aw_d, ly, aw_h - .16), (fx + .01, ly, aw_h - .16)], (0, sd, 0), .16))
        out.append(post('iron', (fx + .28, ly * .99, aw_h - .10), (fx + .28, ly * .99, aw_h - .22), .008, .008, 6, k=2))
        out.append(S.blob('bulb', (fx + .28, ly * .99, aw_h - .32), (.09, .09, .11), 12, 8, low=-.2, mix=.0))
        out += cyl_z('iron', .045, .022, 12, fx + .28, ly * .99, aw_h - .23, .20)
        out += cyl_z('iron', .042, .022, 12, fx + .28, ly * .99, aw_h - .43, .20)
    s.out += out


def neighbor_stationery_house(s, x0, x1, z0, z1, h=1.64):
    """2-3 右鄰居：暖米白灰泥＋紅磚壓簷老文具行（木百葉窗＋拱形木門＋深綠磚棚＋鋼筆圓牌，絕無重複！）"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    fx = cx - sx / 2 - .014  # 朝左
    out = [
        *wbox('trim', sx, sy, h, cx, cy, z + h / 2, .08),
        *wbox('brick', sx + .04, sy + .04, .22, cx, cy, z + h - .06, .12),
        *wbox('brickDeep', sx + .10, sy + .10, .065, cx, cy, z + h + .04, .16),
        *wbox('paveDeep', sx + .04, sy + .04, .28, cx, cy, z + .14, .16),
        # 雙扇墨綠百葉窗＋窗台
        *wbox('leafDark', .08, .72, .62, fx - .01, cy - sy * .22, z + .96, .14),
        *wbox('glass', .066, .58, .50, fx - .020, cy - sy * .22, z + .96, .04),
        *wbox('trim', .074, .60, .024, fx - .025, cy - sy * .22, z + .96, .02),
        *wbox('mortar', .12, .78, .048, fx - .030, cy - sy * .22, z + .64, .08),
    ]
    for sd in (-1, 1):
        out += wbox('leaf', .068, .18, .58, fx - .036, cy - sy * .22 + sd * .44, z + .96, .10)
    # 拱頂木框門＋石階
    out += wbox('woodDark', .09, .78, 1.18, fx - .01, cy + sy * .24, z + .60, .14)
    out += wbox('wood', .072, .64, 1.08, fx - .022, cy + sy * .24, z + .56, .08)
    out += wbox('glass', .078, .40, .42, fx - .026, cy + sy * .24, z + .82, .04)
    out += wbox('knob', .042, .036, .036, fx - .052, cy + sy * .24 - .18, z + .52, .03)
    out += wbox('mortar', .34, 1.04, .062, fx - .15, cy + sy * .24, z + .031, .10)
    # 磚紅挑棚＋前緣圓吊牌
    aw_w, aw_d, aw_h = sy * .84, .34, z + h * .82
    out.append(S.quad('brickB', [(fx - .01, cy - aw_w / 2, aw_h + .06), (fx - .01, cy + aw_w / 2, aw_h + .06), (fx - aw_d, cy + aw_w / 2, aw_h - .12), (fx - aw_d, cy - aw_w / 2, aw_h - .12)], (-.42, 0, .90), .10))
    out.append(S.quad('brickDeep', [(fx - aw_d, cy - aw_w / 2, aw_h - .17), (fx - aw_d, cy + aw_w / 2, aw_h - .17), (fx - aw_d, cy + aw_w / 2, aw_h - .12), (fx - aw_d, cy - aw_w / 2, aw_h - .12)], (-1, 0, 0), .14))
    sy_s = cy - sy * .26
    out.append(post('iron', (fx, sy_s, z + 1.38), (fx - .36, sy_s, z + 1.38), .015, .013, 10, k=2))
    out += move(cyl_z('woodDark', .15, .026, 24, 0, 0, -.013, .12), np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]]), (fx - .24, sy_s, z + 1.21))
    out += move([S.dot('trim', (0, 0), .128, .003, 24, .0), S.dot('brick', (0, 0), .058, .007, 14, .04), S.dot('knob', (0, 0), .024, .010, 10, .0)], np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]]), (fx - .24, sy_s - .013, z + 1.21))
    out += move([S.dot('trim', (0, 0), .128, .003, 24, .0), S.dot('brick', (0, 0), .058, .007, 14, .04), S.dot('knob', (0, 0), .024, .010, 10, .0)], np.array([[-1., 0., 0.], [0., 0., 1.], [0., 1., 0.]]), (fx - .24, sy_s + .013, z + 1.21))
    s.out += out


def street_23(s):
    """2-3 老街角紅磚街景：暖石板路＋紅磚花台＋老郵筒＋復古木長椅＋兩間不同老店"""
    z = -.009
    s.out.append(ground(s, 'road', [(-8.5, -6.5), (18.5, -6.5), (18.5, 14.5), (-8.5, 14.5)], z - .065))
    sw_x0, sw_x1, sw_z0, sw_z1 = -1.75, 11.75, -.55, 8.75
    s.out.append(ground(s, 'paveDeep', [(sw_x0, sw_z0), (sw_x1, sw_z0), (sw_x1, sw_z1), (sw_x0, sw_z1)], z - .006))
    inside = lambda x, y: s.inside((x, y)) > .20
    s.out += paving(s, (sw_x0 - s.W / 2) * T, (sw_x1 - s.W / 2) * T, (s.H / 2 - sw_z1) * T, (s.H / 2 - sw_z0) * T, z, a=.68, seed=23, skip=inside)

    curb_pts = [(sw_x0, sw_z0), (sw_x0, sw_z1), (sw_x1, sw_z1), (sw_x1, sw_z0)]
    s.out.append(strip(s, 'trimDeep', curb_pts, .12, z + .010, off=-.12)[0])
    c0, c1 = s.xy(sw_x0, sw_z1), s.xy(sw_x1, sw_z1)
    s.out.append(S.quad('trimDeep', [(c0[0], c0[1], z - .065), (c1[0], c1[1], z - .065), (c1[0], c1[1], z + .010), (c0[0], c0[1], z + .010)], (0, -1, 0), .35))

    s.out.append(ground(s, 'pave', [(-6.5, 10.1), (16.5, 10.1), (16.5, 14.0), (-6.5, 14.0)], z - .004, mix=.12))
    s.out.append(ground(s, 'pave', [(-6.8, -5.0), (-2.55, -5.0), (-2.55, 8.75), (-6.8, 8.75)], z - .004, mix=.12))
    s.out.append(ground(s, 'pave', [(12.60, -5.0), (17.0, -5.0), (17.0, 8.75), (12.60, 8.75)], z - .004, mix=.12))
    neighbor_slate_teahouse(s, -4.65, -2.65, .9, 5.5, h=1.58)
    neighbor_stationery_house(s, 12.68, 14.68, .9, 5.4, h=1.64)

    # 後院磚牆＋花叢
    s.out.append(ground(s, 'paveDeep', [(-2.6, -4.6), (12.6, -4.6), (12.6, -.50), (-2.6, -.50)], z - .004))
    ba0, ba1 = s.xy(-2.2, -1.85), s.xy(12.2, -1.85)
    s.out += wbox('brickDeep', abs(ba1[0] - ba0[0]), .22, 1.05, (ba0[0] + ba1[0]) / 2, ba0[1], z + .52, .14)
    s.out += wbox('mortar', abs(ba1[0] - ba0[0]) + .06, .28, .065, (ba0[0] + ba1[0]) / 2, ba0[1], z + 1.07, .08)
    bx0, by0 = s.xy(2.6, -.98); bx1, _ = s.xy(7.4, -.98)
    s.out += wbox('brick', bx1 - bx0, .38, .28, (bx0 + bx1) / 2, by0, z + .14, .12)
    s.out += wbox('mortar', bx1 - bx0 + .04, .42, .042, (bx0 + bx1) / 2, by0, z + .29, .06)
    rng_g = np.random.default_rng(230)
    for i, bx in enumerate(np.linspace(2.85, 7.15, 16)):
        px, py = s.xy(float(bx), -.98 + float(rng_g.uniform(-.08, .08)))
        br = float(rng_g.uniform(.14, .21))
        s.out.append(S.blob(('leafDark', 'leaf', 'leafB')[i % 3], (px, py, z + .34 + br * .75), (br * 1.15, br * .90, br * .92), 10, 5, low=-.4, mix=.06))
        if i % 3 == 0:
            s.out.append(S.dot('petalB', (px, py - .03), .054, z + .58 + br * .45, 12, .0))
            s.out.append(S.dot('gold', (px, py - .03), .022, z + .584 + br * .45, 8, .0))

    # 左大木窗外的紅磚花台＋花團
    lx0, ly0 = s.xy(-.70, 5.05); _, ly1 = s.xy(-.70, 2.75)
    s.out += wbox('brick', .36, abs(ly1 - ly0), .28, lx0, (ly0 + ly1) / 2, z + .14, .12)
    s.out += wbox('mortar', .40, abs(ly1 - ly0) + .04, .042, lx0, (ly0 + ly1) / 2, z + .29, .06)
    for i, bz in enumerate(np.linspace(2.95, 4.85, 8)):
        px, py = s.xy(-.70, float(bz))
        s.out.append(S.blob(('leafDark', 'leaf', 'leafB')[i % 3], (px, py, z + .42), (.16, .18, .17), 9, 5, low=-.4, mix=.06))
        if i % 2 == 1:
            s.out.append(S.dot('trim', (px, py), .050, z + .58, 10, .0))
            s.out.append(S.dot('gold', (px, py), .020, z + .584, 8, .0))

    # 復古街燈、復古木長椅、單車、老式木箱黑板架、唯一一盆盆栽（三層 17 片圓彎葉！）
    s.put(grounded_street_lamp(1.56), -1.18, 6.26, z, 0, 'out')
    s.put(S.bicycle('red'), 11.12, 3.05, z, -92, 'out')
    s.put(grounded_bench(.90), 11.24, 5.10, z, -90, 'out')
    s.put(morning_easel(.56, .34), 10.62, 6.28, z, -20, 'out')
    s.put(grounded_street_lamp(1.56), 11.28, 1.05, z, 0, 'out')
    s.put(rich_pot_plant(.86, seed=11), -.62, 6.38, z, 0, 'out')


def shop_2_3():
    """2-3 一份套餐（10×7）：左後斜切紅磚深木轉角老店、大木窗、三格套餐圖、雞蛋掛架。"""
    pts = [
        (1.02, -.03, 0),      # 0: back wall
        (10.03, -.03, 0),     # 1: right tall wall
        (10.03, 6.00, 0),     # 2: right front low corner
        (10.03, 7.03, 0),     # 3: front open service wall
        (-.03, 7.03, 0),      # 4: front left low corner
        (-.03, 6.00, 0),      # 5: left tall wall (large wood window!)
        (-.03, 1.02, 0),      # 6: BIG diagonal back-left chamfer corner!
    ]
    s = Shop(
        '2-3',
        VENUE,
        MAP_23,
        pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[0, 2], [0, 5]], wash=None, washed=None),
        PAL_23,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_23
    g = lambda i: s.seg[(i, 'line')]

    # ================= 後牆 g(0) — 橘紅磚背牆＋深木框窗＋燈具 =================
    p = g(0)
    h_back = Hole(s.u(p, 5.05, -.03), 2.18, .56, 1.38, .0, (3, 1), 'woodDark')
    s.wall(p, low=None, high='wall', holes=[h_back], base=False)
    s.solid += K.sheet(p, p.steps(1.2), .48, 1.24, 'mortar', [h_back], d=.0015, bend=False)
    s.solid += K.tiles(p, .48, 1.24, 'brick', [h_back], seed=23)
    s.solid += hang(p, morning_clock(.118), s.u(p, 1.85, -.03), .92, d=.022)
    s.solid += hang(p, S.rail(.76, [(-.26, S.tool('turner', .20)), (0, S.tool('ladle', .20)), (.26, S.tool('whisk', .19))]), s.u(p, 2.75, -.03), .78, d=.026)
    s.solid += hang(p, wall_sconce_lamp(), s.u(p, 3.60, -.03), .86, d=.022)
    s.solid += hang(p, wall_sconce_lamp(), s.u(p, 6.72, -.03), .86, d=.022)
    s.solid += hang(p, breakfast_menu_slate(.74, .46), s.u(p, 7.62, -.03), .84, d=.024)
    s.solid += hang(p, steel_bag_shelf(.80), s.u(p, 8.85, -.03), .78, d=.024)

    # ================= 左後斜切牆 g(6) — 復古紅磚轉角壁面 =================
    p_ch = g(6)
    s.wall(p_ch, low=None, high='wall', base=False)
    s.solid += K.sheet(p_ch, p_ch.steps(1.2), .48, 1.84, 'mortar', (), d=.0015, bend=False)
    s.solid += K.tiles(p_ch, .48, 1.84, 'brick', (), seed=29)
    s.solid += hang(p_ch, sunrise_emblem_sign(.18), p_ch.L / 2, .94, d=.024)

    # ================= 右牆 g(1) — 主視覺「三格套餐圖」＋飲料牆 =================
    p = g(1)
    h_right = Hole(s.u(p, 10.03, 4.48), .96, .58, 1.56, .20, (2, 2), 'woodDark')
    s.wall(p, low=('board', .44), high='wall', holes=[h_right], rail='woodDark', base=False)
    s.solid += K.sheet(p, p.steps(1.2), .46, 1.18, 'mortar', [h_right], d=.0015, bend=False)
    s.solid += K.tiles(p, .46, 1.18, 'brick', [h_right], seed=31)
    u_r0 = s.u(p, 10.03, 3.68)
    u_r1 = h_right.u + h_right.w / 2 + .06
    s.solid += hang(p, wall_wood_trim_strip(.04, u_r0, 1.22, .042, .028, slot='wood', edge='woodDark'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(.04, u_r0, 1.80, .036, .024, slot='wood', edge='woodDark'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(u_r1, p.L - .04, 1.22, .042, .028, slot='wood', edge='woodDark'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(u_r1, p.L - .04, 1.80, .036, .024, slot='wood', edge='woodDark'), 0.0, 0.0)
    for vz in (.58, 1.48, 3.64, 5.20, 5.84):
        s.solid += hang(p, wall_batten(s.u(p, 10.03, vz), 1.24, 1.78, slot='wood'), 0.0, 0.0)
    # 招牌三格套餐圖（右壁正中，844×390 一眼看到！）
    s.solid += hang(p, combo_triptych(1.06, .42), s.u(p, 10.03, 2.52), 1.54, d=.022)
    s.solid += hang(p, takeout_cup_shelf(.74), s.u(p, 10.03, 1.80), 1.00, d=.024)
    s.solid += hang(p, hanging_apron('cloth', 'trim', 'woodPale'), s.u(p, 10.03, 1.02), 1.52, d=.016)
    s.solid += hang(p, wall_fan_detail(.15), s.u(p, 10.03, 5.52), 1.28, d=.026)

    # ================= 左牆 g(5) — 大扇復古深木窗＋雞蛋掛架＋海報 =================
    p = g(5)
    h_left = Hole(s.u(p, -.03, 3.92), 1.98, .56, 1.62, .0, (3, 2), 'woodDark')
    s.wall(p, low=None, high='wall', holes=[h_left], base=False)
    s.solid += K.sheet(p, p.steps(1.2), .48, 1.24, 'mortar', [h_left], d=.0015, bend=False)
    s.solid += K.tiles(p, .48, 1.24, 'brick', [h_left], seed=33)
    ul_a = s.u(p, -.03, 2.48)
    ul_b = s.u(p, -.03, 5.40)
    s.solid += hang(p, wall_wood_trim_strip(ul_a, p.L - .04, 1.24, .042, .028, slot='wood', edge='woodDark'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(ul_a, p.L - .04, 1.80, .036, .024, slot='wood', edge='woodDark'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(.04, ul_b, 1.24, .042, .028, slot='wood', edge='woodDark'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(.04, ul_b, 1.80, .036, .024, slot='wood', edge='woodDark'), 0.0, 0.0)
    for vz in (1.18, 2.44, 5.44, 5.82):
        s.solid += hang(p, wall_batten(s.u(p, -.03, vz), 1.26, 1.78, slot='wood'), 0.0, 0.0)
    # 招牌高掛雞蛋籃掛架＋橄欖綠圍裙（拉開間距不碰邊！）
    s.solid += hang(p, egg_basket_rack(.58), s.u(p, -.03, 2.04), 1.52, d=.020)
    s.solid += hang(p, hanging_apron('leaf', 'trim', 'woodPale'), s.u(p, -.03, 1.18), 1.52, d=.016)
    s.solid += hang(p, S.slips(.60, 4, seed=23, slot='metal'), s.u(p, -.03, 1.72), .90, d=.024)
    p_ext = K.other_side([p])[0]
    s.out += hang(p_ext, connected_striped_awning(2.26, .42, .14, 9, ('cloth', 'trim')), p.L - h_left.u, 2.02, d=.002)
    morning_sunbeam(s, p, h_left.u, h_left.w, h_left.z0, h_left.z1, to=(2.40, .52))

    # ================= 前排開放出餐口 g(2), g(3), g(4) =================
    for q in (g(2), g(3), g(4)):
        s.wall(q, None, base=False, outer='wall', tall=.26, coping='cap')
    s.clad([g(2), g(3), g(4)], .0, .25, 'brick', seed=23, slot='mortar')
    s.band([g(0), g(1), g(5), g(6)], 1.88, 'cap')
    eq = .080 / T
    s.put(corner_post(WALL_H + .038, .195), -.03 - eq, 6.00, 0.0)
    s.put(corner_post(WALL_H + .038, .195), 10.03 + eq, 6.00, 0.0)

    # ================= 工作檯與混搭深木櫃門（100% 符合 MAP_23，所有 = 淨空！） =================
    def bench_old(x0, z0, x1, z1, wall='', face='', r=.04):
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
        add_shaker_doors(s, doors, panel='cabDoor', frame='cab', metal='knob')
        if wall:
            ss_counter_details(s, x0, z0, x1, z1, wall=wall)

    bench_old(1, 0, 9, 1, 't', '', r=.04)
    add_varied_back_cabinets(s, row_z=1.0)
    bench_old(0, 1, 1, 6, 'l', 'r', r=.04)
    bench_old(9, 1, 10, 6, 'r', 'l', r=.04)

    # 前排 (1..7, 6) + (8..9, 6) — (7, 6)T 留空給垃圾桶！
    O_f1 = s.counter([(1.0, 6.0, .04), (7.0, 6.0, .04), (7.0, 7.02, 0), (1.0, 7.02, 0)], doors=(), top='woodPale', body='wain', front='cabDoor')
    wood_plank_top(s, 1.0, 6.0, 7.0, 6.96, n_planks=5, seed=23, slots=('woodPale', 'wood', 'woodPale', 'rope'))
    add_shaker_doors(s, [(x + .5, 6.0 + .034 / T, 180, .60) for x in range(1, 7)], panel='cabDoor', frame='wain', metal='knob')
    s.solid += K.slats(O_f1, .064, TOP - .062, .036, pitch=.145, slot='wain', gap=.010)
    # (8,6)= 獨立一格暖木出餐角檯
    O_f2 = s.counter([(8.0, 6.0, .04), (9.0, 6.0, .04), (9.0, 7.02, 0), (8.0, 7.02, 0)], doors=(), top='woodPale', body='wain', front='cabDoor')
    wood_plank_top(s, 8.0, 6.0, 9.0, 6.96, n_planks=5, seed=24, slots=('woodPale', 'wood', 'woodPale', 'rope'))
    add_shaker_doors(s, [(8.5, 6.0 + .034 / T, 180, .60)], panel='cabDoor', frame='wain', metal='knob')
    s.solid += K.slats(O_f2, .064, TOP - .062, .036, pitch=.145, slot='wain', gap=.010)

    for col in (3, 4, 5):
        s.put(pickup_mat_flush(.58), col + .5, 7.00, 0.0, 0)

    # ================= 四個非檯面 '#' 角落（明亮地坪＋淺木棧板，無深棕破洞！） =================
    def deck_old(x0, z0, x1, z1):
        p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
        cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
        out = wbox('woodDark', sx, sy, .012, cx, cy, .006, .16)
        sw = (sy - .03) / 4
        for i in range(4):
            yy = cy - (sy - .03) / 2 + (i + .5) * sw
            out += wbox('woodPale' if i % 2 == 0 else 'rope', sx - .02, sw - .014, .016, cx, yy, .020, .05)
        return out

    # 左後斜切角 (0,0)#：補齊三角暖磚地坪
    ch_pts = [s.xy(1.02, -.02), s.xy(-.02, 1.02), s.xy(1.02, 1.02)]
    a2 = sum(ch_pts[i - 1][0] * ch_pts[i][1] - ch_pts[i][0] * ch_pts[i - 1][1] for i in range(len(ch_pts)))
    if a2 < 0:
        ch_pts = ch_pts[::-1]
    s.solid.append(cap('tileB', [(x, y, .0016) for x, y in ch_pts], (0, 0, 1), .05))
    s.put(steel_oil_can(.25), .68, .56, .002, 22)

    s.solid += deck_old(9.12, .08, 9.92, .88)
    s.put(shop_broom(.86, 6), 9.58, .38, .028, -135)
    s.put(dustpan(.20), 9.66, .66, .028, -28)
    s.put(kraft_bag_bundle(.22, .16, .18), 9.28, .60, .028, 18)

    s.put(kraft_bag_bundle(.24, .16, .18), .48, 6.46, .002, 14)
    s.put([*cyl_z('trim', .062, .15, 24, 0, 0, 0, .05), *cyl_z('cloth', .064, .032, 24, 0, 0, .075, .04)], .74, 6.26, .002)
    s.put(kraft_bag_bundle(.24, .16, .16), 9.48, 6.32, .002, -16)
    s.put([*cyl_z('trim', .060, .14, 24, 0, 0, 0, .05), *cyl_z('lamp', .062, .030, 24, 0, 0, .07, .04)], 9.32, 6.66, .002)

    # 復古地板暖磚小菱點（無分隔線、無區框！）
    zd, dr = .0016, .046
    for c in range(2, 9):
        for r in range(2, 6):
            if c in (3, 4, 5) and r in (2, 3):
                continue
            cx, cy = s.xy(c, r)
            col = 'cloth' if (c + r) % 2 == 0 else 'leaf'
            s.solid.append(S.quad(col, [(cx, cy - dr, zd), (cx + dr, cy, zd), (cx, cy + dr, zd), (cx - dr, cy, zd)], (0, 0, 1), .08))
            s.solid.append(S.quad('trim', [(cx, cy - dr * .36, zd + .0006), (cx + dr * .36, cy, zd + .0006), (cx, cy + dr * .36, zd + .0006), (cx - dr * .36, cy, zd + .0006)], (0, 0, 1), .02))

    street_23(s)
    mask = [
        ' kkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
    ]
    s.tiled(mask, kitchen='floor_kitchen', dining_='floor_planks')
    return s


REGISTRY['2-3'] = (shop_2_3, True)


# ==================================================================
# 2-4 騎樓店面（10×8，前半開放騎樓＋兩根騎樓柱＋綠白條紋遮陽棚＋停著的腳踏車；裡淺綠磁磚、外灰石子地，零分隔線！）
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
    wall='#ebf0e6',         # 清爽淡奶綠灰泥牆
    wallDeep='#c3d0be',
    wain='#6f9c82',         # 復古鼠尾草綠木作／櫃體（與 2-1 黃、2-2 藍、2-3 棕紅磚截然不同！）
    wainB='#8bb49c',
    wainDeep='#4d725d',
    trim='#f8f8f2',
    trimDeep='#cfd6cc',
    reveal='#e6eee4',
    cap='#50715f',          # 墨綠烤漆壓頂與騎樓線
    capDeep='#375042',
    tile='#dfece1',         # 室內淺薄荷綠磁磚（SHOPS_FRONT 指定！）
    tileB='#c8dece',
    grout='#a8bea9',
    brick='#8d9b94',        # 洗石子灰綠矮牆面
    brickB='#7d8b84',
    brickDeep='#5e6b64',
    mortar='#d6dcd7',
    kick='#3e4a44',
    cab='#739d84',          # 淺綠廚櫃框
    cabDeep='#4f735e',
    cabDoor='#f2f6f0',      # 清爽米綠白門板
    top='#d5cbb8',          # 淺柚木暖石檯面
    topDeep='#a39884',
    wood='#b08253',         # 暖柚木
    woodDark='#735133',
    woodPale='#d9b98b',
    knob='#d4ab4e',         # 黃銅五金
    glass='#d2e8e2',
    glassDeep='#a4c8be',
    shine='#f2fff5',
    metal='#d2dad6',
    metalDark='#6e7f77',
    iron='#3c4641',
    lamp='#cf9240',         # 暖琥珀燈罩
    lampDeep='#926120',
    bulb='#ffea9a',
    gold='#e8b84e',
    crisp='#bc7e3c',
    ember='#d46d3a',
    cloth='#4f8569',        # 森林綠帆布／遮陽棚與取餐墊
    red='#c4513d',
    petalA='#e8be8c',
    petalB='#f7e4a3',
    petalC='#cf7d4d',
    water='#7a98a3',
    waterDeep='#56707a',
    foam='#f3f6f2',
    slate='#37473e',        # 墨綠黑板
    chalk='#f5f7f2',
    rope='#cfb488',
    pot='#c2714a',          # 素陶花盆（全店唯一一盆）
    potDeep='#8a4b2f',
    leaf='#639452',
    leafDark='#3e6533',
    leafB='#8ab36d',
    pave='#c3c9c7',         # 外側騎樓灰色洗石子地磚（SHOPS_FRONT 指定！）
    paveB='#b6beba',
    paveDeep='#8d9692',
    road='#6e7472',
    roadDeep='#575d5b',
    line='#f2f4ef',
    grass='#7ba060',
    grassDeep='#577643',
)

HALL_24 = dict(
    tileA='#dfece1',        # 室內淺綠磁磚（無分隔線、無區框！）
    tileB='#cbe0d0',
    grout='#afc6b4',
)


def arcade_pillar(h=1.96, w=.46):
    """standing 2-4 招牌物件：台式騎樓方形磁磚柱（洗石子基腳＋淺綠磁磚腰段＋奶油上柱＋階梯柱頭＋雙壁燈＋銅徽章！）"""
    out = [
        # 洗石子防撞柱腳
        *wbox('paveDeep', w + .06, w + .06, .16, 0, 0, .08, .16),
        *wbox('trimDeep', w + .04, w + .04, .042, 0, 0, .18, .10),
        # 淺綠磁磚柱身下段
        *wbox('tile', w, w, .72, 0, 0, .56, .06),
        *wbox('cap', w + .05, w + .05, .052, 0, 0, .94, .12),
        # 暖米白柱身上段（帶凹框邊條）
        *wbox('wall', w - .02, w - .02, .88, 0, 0, 1.40, .06),
        *wbox('trim', w + .04, w + .04, .048, 0, 0, 1.85, .04),
        *wbox('capDeep', w + .09, w + .09, .085, 0, 0, h - .03, .14),
        # 柱面小黃銅徽章（純圓圖案無文字，前後兩面）
    ]
    Rf = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    Rb = np.array([[-1., 0., 0.], [0., 0., 1.], [0., 1., 0.]])
    emblem = [S.dot('woodDark', (0, 0), .092, .012, 24, .10), S.dot('gold', (0, 0), .070, .016, 20, .02), S.dot('cloth', (0, 0), .040, .020, 14, .04)]
    out += move(emblem, Rf, (0, -w / 2 - .002, 1.38))
    out += move(emblem, Rb, (0, w / 2 + .002, 1.38))
    # 面向騎樓前側的小壁燈
    out += wbox('iron', .06, .09, .06, 0, -w / 2 - .04, 1.12, .18)
    out += wbox('bulb', .08, .08, .095, 0, -w / 2 - .07, 1.04, .0)
    out += wbox('iron', .10, .10, .026, 0, -w / 2 - .07, 1.10, .18)
    return out


def poster_arcade_coffee(w=.56, h=.44):
    """flat-on-wall: 2-4 純圖形騎樓早餐海報（復古三明治＋冰豆漿杯＋條紋棚，零文字！）"""
    out = S.framed(w, h, .026, .028, slot='capDeep', face='trim', mix=.06)
    z = .020
    out += fbox('tile', w - .10, h - .14, .006, 0, .025, z + .002, .04)
    out += fbox('woodPale', w - .10, .068, .008, 0, -h / 2 + .085, z + .003, .05)
    # 頂部小綠白遮棚圖形
    for i in range(6):
        sl = 'cloth' if i % 2 == 0 else 'trim'
        out += fbox(sl, (w - .10) / 6, .046, .012, -(w - .10) / 2 + (i + .5) * (w - .10) / 6, h / 2 - .072, z + .010, .04)
    # 三明治三角切面
    out += [cap('woodPale', [(-.16, -.07, z + .012), (.02, -.07, z + .012), (-.07, .05, z + .012)], (0, 0, 1), .03)]
    out += fbox('leaf', .14, .018, .014, -.07, -.03, z + .013, .04)
    out += fbox('gold', .12, .016, .014, -.07, -.05, z + .014, .03)
    # 右側高杯奶茶
    out += fbox('petalA', .066, .112, .012, .12, -.018, z + .011, .04)
    out += fbox('trim', .076, .018, .014, .12, .044, z + .012, .0)
    out.append(S.line('cloth', [(.12, .052), (.14, .102)], .010, z + .014, .0))
    return out


def retro_mailbox(h=1.12):
    """standing 街景細節：台灣街邊常見的復古雙色鐵製郵筒（綠身圓頂＋投信口，純幾何無字！）"""
    return [
        *cyl_z('paveDeep', .14, .06, 20, 0, 0, 0, .14),
        *wbox('iron', .10, .10, .52, 0, 0, .32, .18),
        *wbox('cloth', .24, .20, .44, 0, 0, .78, .08),
        *wbox('capDeep', .26, .22, .034, 0, 0, .56, .14),
        *wbox('capDeep', .26, .22, .034, 0, 0, 1.00, .14),
        S.lathe('cloth', [(0, 1.12), (.07, 1.10), (.11, 1.05), (.12, 1.00), (0, 1.00)], 20, mix=.06),
        *wbox('iron', .14, .024, .022, 0, -.102, .88, .22),
        *wbox('gold', .06, .018, .026, 0, -.104, .76, .04),
    ]


def neighbor_noodle_beige(s, x0, x1, z0, z1, h=1.56):
    """2-4 左鄰居：暖米黃老麵店（深綠木百葉門窗＋挑出竹木棚＋蒸汽圓籠招牌，與其他鄰店截然不同！）"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    fx = cx + sx / 2 + .014
    out = [
        *wbox('reveal', sx, sy, h, cx, cy, z + h / 2, .08),
        *wbox('tileB', sx + .04, sy + .04, .44, cx, cy, z + .22, .12),
        *wbox('woodDark', sx + .12, sy + .12, .09, cx, cy, z + h + .045, .14),
        # 雙開百葉門＋木窗
        *wbox('wainDeep', .08, .92, 1.12, fx - .01, cy - sy * .18, z + .58, .12),
        *wbox('wain', .066, .80, 1.02, fx - .002, cy - sy * .18, z + .54, .08),
        *wbox('glass', .074, .66, .34, fx + .004, cy - sy * .18, z + .82, .03),
        *wbox('knob', .042, .036, .036, fx + .026, cy - sy * .18 + .05, z + .52, .03),
        *wbox('woodDark', .08, .72, .56, fx - .01, cy + sy * .26, z + .92, .14),
        *wbox('glass', .066, .58, .44, fx - .002, cy + sy * .26, z + .92, .04),
        *wbox('trim', .074, .60, .022, fx + .004, cy + sy * .26, z + .92, .02),
    ]
    for i in range(6):
        out += wbox('wainDeep', .076, .74, .020, fx + .006, cy - sy * .18, z + .16 + i * .075, .14)
    # 暖金／深木條紋小棚（與右側酒紅白條紋裁縫店完全區隔！）
    aw_w, aw_d, aw_h = sy * .86, .36, z + h * .86
    for i in range(7):
        sl = 'gold' if i % 2 == 0 else 'woodPale'
        yy0 = cy - aw_w / 2 + i * aw_w / 7
        yy1 = yy0 + aw_w / 7
        out.append(S.quad(sl, [(fx + .01, yy0, aw_h + .06), (fx + .01, yy1, aw_h + .06), (fx + aw_d, yy1, aw_h - .12), (fx + aw_d, yy0, aw_h - .12)], (.42, 0, .90), .05))
        out.append(S.quad(sl, [(fx + aw_d, yy0, aw_h - .18), (fx + aw_d, yy1, aw_h - .18), (fx + aw_d, yy1, aw_h - .12), (fx + aw_d, yy0, aw_h - .12)], (1, 0, 0), .08))
    s.out += out


def neighbor_tailor_grey(s, x0, x1, z0, z1, h=1.64):
    """2-4 右鄰居：灰藍水泥裁縫／乾洗店（紅磚下牆＋拱窗＋酒紅遮陽棚＋圓剪影招牌，絕不重複！）"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    fx = cx - sx / 2 - .014
    out = [
        *wbox('pave', sx, sy, h, cx, cy, z + h / 2, .12),
        *wbox('brick', sx + .03, sy + .03, .46, cx, cy, z + .23, .14),
        *wbox('trim', sx + .08, sy + .08, .048, cx, cy, z + .48, .04),
        *wbox('iron', sx + .10, sy + .10, .08, cx, cy, z + h + .04, .16),
        *wbox('trim', .08, .88, 1.02, fx - .01, cy - sy * .12, z + .96, .06),
        *wbox('glass', .066, .74, .88, fx - .022, cy - sy * .12, z + .96, .04),
        *wbox('trim', .078, .76, .024, fx - .026, cy - sy * .12, z + .96, .02),
        *wbox('trim', .078, .024, .90, fx - .026, cy - sy * .12, z + .96, .02),
        # 側木門
        *wbox('woodDark', .08, .66, 1.18, fx - .01, cy + sy * .28, z + .60, .14),
        *wbox('red', .066, .54, 1.08, fx - .022, cy + sy * .28, z + .56, .06),
        *wbox('knob', .040, .034, .034, fx - .050, cy + sy * .28 - .16, z + .54, .03),
    ]
    # 酒紅／米白條紋斜棚＋前緣圓牌
    aw_w, aw_d, aw_h = sy * .84, .38, z + h * .88
    for i in range(7):
        sl = 'red' if i % 2 == 0 else 'trim'
        yy0 = cy - aw_w / 2 + i * aw_w / 7
        yy1 = yy0 + aw_w / 7
        out.append(S.quad(sl, [(fx - .01, yy0, aw_h + .06), (fx - .01, yy1, aw_h + .06), (fx - aw_d, yy1, aw_h - .13), (fx - aw_d, yy0, aw_h - .13)], (-.42, 0, .90), .05))
        out.append(S.quad(sl, [(fx - aw_d, yy0, aw_h - .19), (fx - aw_d, yy1, aw_h - .19), (fx - aw_d, yy1, aw_h - .13), (fx - aw_d, yy0, aw_h - .13)], (-1, 0, 0), .08))
    sy_s = cy - sy * .28
    out.append(post('iron', (fx, sy_s, z + 1.38), (fx - .36, sy_s, z + 1.38), .015, .013, 10, k=2))
    out += move(cyl_z('iron', .15, .026, 24, 0, 0, -.013, .16), np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]]), (fx - .24, sy_s, z + 1.21))
    out += move([S.dot('trim', (0, 0), .128, .003, 24, .0), S.dot('red', (0, 0), .062, .007, 16, .04)], np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]]), (fx - .24, sy_s - .013, z + 1.21))
    out += move([S.dot('trim', (0, 0), .128, .003, 24, .0), S.dot('red', (0, 0), .062, .007, 16, .04)], np.array([[-1., 0., 0.], [0., 0., 1.], [0., 1., 0.]]), (fx - .24, sy_s + .013, z + 1.21))
    s.out += out


def street_24(s):
    """2-4 騎樓街景：灰色洗石子騎樓延伸人行道＋兩台腳踏車＋郵筒＋木長椅＋黑板架＋左右兩間不同鄰店"""
    z = -.009
    s.out.append(ground(s, 'road', [(-8.5, -6.5), (18.5, -6.5), (18.5, 15.5), (-8.5, 15.5)], z - .065))
    sw_x0, sw_x1, sw_z0, sw_z1 = -1.80, 11.80, -.55, 9.75
    s.out.append(ground(s, 'paveDeep', [(sw_x0, sw_z0), (sw_x1, sw_z0), (sw_x1, sw_z1), (sw_x0, sw_z1)], z - .006))
    inside = lambda x, y: s.inside((x, y)) > .20
    s.out += paving(s, (sw_x0 - s.W / 2) * T, (sw_x1 - s.W / 2) * T, (s.H / 2 - sw_z1) * T, (s.H / 2 - sw_z0) * T, z, a=.74, seed=24, skip=inside)

    curb_pts = [(sw_x0, sw_z0), (sw_x0, sw_z1), (sw_x1, sw_z1), (sw_x1, sw_z0)]
    s.out.append(strip(s, 'trimDeep', curb_pts, .12, z + .010, off=-.12)[0])
    c0, c1 = s.xy(sw_x0, sw_z1), s.xy(sw_x1, sw_z1)
    s.out.append(S.quad('trimDeep', [(c0[0], c0[1], z - .065), (c1[0], c1[1], z - .065), (c1[0], c1[1], z + .010), (c0[0], c0[1], z + .010)], (0, -1, 0), .35))

    s.out.append(ground(s, 'pave', [(-6.8, -5.0), (-2.55, -5.0), (-2.55, 9.75), (-6.8, 9.75)], z - .004, mix=.12))
    s.out.append(ground(s, 'pave', [(12.60, -5.0), (17.0, -5.0), (17.0, 9.75), (12.60, 9.75)], z - .004, mix=.12))
    neighbor_noodle_beige(s, -4.65, -2.65, .8, 6.2, h=1.56)
    neighbor_tailor_grey(s, 12.68, 14.68, .8, 6.1, h=1.64)

    # 後巷矮牆與花叢
    s.out.append(ground(s, 'paveDeep', [(-2.6, -4.6), (12.6, -4.6), (12.6, -.50), (-2.6, -.50)], z - .004))
    ba0, ba1 = s.xy(-2.2, -1.85), s.xy(12.2, -1.85)
    s.out += wbox('paveDeep', abs(ba1[0] - ba0[0]), .22, 1.00, (ba0[0] + ba1[0]) / 2, ba0[1], z + .50, .14)
    s.out += wbox('trim', abs(ba1[0] - ba0[0]) + .06, .28, .058, (ba0[0] + ba1[0]) / 2, ba0[1], z + 1.02, .06)

    # 招牌停著的腳踏車＋郵筒＋木長椅＋路燈＋黑板＋唯一一盆盆栽（17 片弧形圓頭葉）
    s.put(S.bicycle('cloth'), -1.16, 5.20, z, 86, 'out')
    s.put(S.bicycle('ember'), 11.12, 4.90, z, -96, 'out')
    s.put(retro_mailbox(1.12), 11.02, 6.55, z, -12, 'out')
    s.put(grounded_bench(.90), -1.16, 2.72, z, 90, 'out')
    s.put(grounded_street_lamp(1.56), 11.24, 1.12, z, 0, 'out')
    s.put(morning_easel(.56, .34), -0.92, 6.75, z, 18, 'out')
    s.put(rich_pot_plant(.86, seed=13), -.72, 7.36, z, 0, 'out')


def shop_2_4():
    """2-4 騎樓店面（10×8）：後半淺綠磁磚室內店＋前半開放洗石子騎樓；
    兩根磁磚騎樓柱、綠白條紋大遮陽棚、停著的腳踏車、無地板分隔線！"""
    pts = [
        (-.03, -.03, 0),      # 0: back wall (tall)
        (10.03, -.03, 0),     # 1: right back tall wall (0..4.02)
        (10.03, 4.02, 0),     # 2: right front arcade LOW wall (4.02..8.03)
        (10.03, 8.03, 0),     # 3: front open service LOW wall
        (-.03, 8.03, 0),      # 4: front left arcade LOW wall
        (-.03, 4.02, 0),      # 5: left back tall wall (4.02..-.03)
    ]
    s = Shop(
        '2-4',
        VENUE,
        MAP_24,
        pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[0, 5], [9, 5]], wash=None, washed=None),
        PAL_24,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_24
    g = lambda i: s.seg[(i, 'line')]

    # ================= 後牆 g(0) — 淺綠磁磚牆 =================
    p = g(0)
    s.wall(p, low=None, high='wall', base=False)
    s.solid += lean_tiles(p, .48, 1.24, slot_a='tile', slot_b='tileB', seed=40)
    s.solid += hang(p, morning_clock(.118), s.u(p, 1.85, -.03), .92, d=.022)
    s.solid += hang(p, S.rail(.76, [(-.26, S.tool('turner', .20)), (0, S.tool('ladle', .20)), (.26, S.tool('whisk', .19))]), s.u(p, 2.75, -.03), .78, d=.024)
    s.solid += hang(p, breakfast_menu_slate(.74, .44), s.u(p, 7.35, -.03), .84, d=.024)
    s.solid += hang(p, steel_bag_shelf(.82), s.u(p, 8.75, -.03), .78, d=.024)

    # ================= 右後牆 g(1) & 左後牆 g(5)（後半室內高牆＋木作腰線＋海報＋掛圍裙！） =================
    for p_side, side_name in ((g(1), 'r'), (g(5), 'l')):
        s.wall(p_side, low=None, high='wall', base=False)
        s.solid += lean_tiles(p_side, .48, 1.24, slot_a='tile', slot_b='tileB', seed=42 if side_name == 'r' else 44)
        s.solid += hang(p_side, wall_wood_trim_strip(.04, p_side.L - .04, 1.24, .042, .028, slot='woodPale', edge='capDeep'), 0.0, 0.0)
        s.solid += hang(p_side, wall_wood_trim_strip(.04, p_side.L - .04, 1.80, .036, .024, slot='woodPale', edge='capDeep'), 0.0, 0.0)
        for vz in (.65, 1.85, 3.35):
            s.solid += hang(p_side, wall_batten(s.u(p_side, 10.03 if side_name == 'r' else -.03, vz), 1.26, 1.78, slot='woodPale'), 0.0, 0.0)
        # 左右外掛招牌綠白條紋大遮陽棚（緊貼外牆頂部，與騎樓柱視覺連成一片！）
        p_ext = K.other_side([p_side])[0]
        s.out += hang(p_ext, connected_striped_awning(p_side.L + .95, .48, .15, 11, ('cloth', 'trim')), p_side.L / 2 - (.45 if side_name == 'r' else -.45), 1.98, d=.002)

    p = g(5)
    s.solid += hang(p, poster_arcade_coffee(.56, .44), s.u(p, -.03, 2.55), 1.54, d=.020)
    s.solid += hang(p, hanging_apron('cloth', 'trim', 'woodPale'), s.u(p, -.03, 1.25), 1.52, d=.016)
    s.solid += hang(p, S.slips(.60, 4, seed=24, slot='metal'), s.u(p, -.03, 2.40), .90, d=.024)
    morning_sunbeam(s, p, s.u(p, -.03, 5.80), 2.40, .20, .82, to=(2.40, .48))

    p = g(1)
    s.solid += hang(p, poster_toast_egg(.56, .44), s.u(p, 10.03, 2.55), 1.54, d=.020)
    s.solid += hang(p, hanging_apron('leaf', 'trim', 'gold'), s.u(p, 10.03, 1.25), 1.52, d=.016)
    s.solid += hang(p, takeout_cup_shelf(.74), s.u(p, 10.03, 2.22), .98, d=.024)
    s.solid += hang(p, wall_fan_detail(.15), s.u(p, 10.03, 3.68), 1.24, d=.026)

    # ================= 前半開放騎樓矮牆 g(2), g(3), g(4) =================
    for q in (g(2), g(3), g(4)):
        s.wall(q, None, base=False, outer='wall', tall=.26, coping='cap')
    s.clad([g(2), g(3), g(4)], .0, .25, 'brick', seed=24, slot='mortar')
    s.band([g(0), g(1), g(5)], 1.88, 'cap')

    # ================= 兩根騎樓方柱 (0,4)# 與 (9,4)#（貼齊牆線、標誌性騎樓結構，留開 1,4 與 8,4 寬敞通行！） =================
    s.put(arcade_pillar(1.98, .38), .14, 4.42, 0.0, 0)
    s.put(arcade_pillar(1.98, .38), 9.86, 4.42, 0.0, 0)
    # 用轉角鋼柱封實室內高牆 g(1)/g(5) 在 z=4.02 處的切面（零破洞、建築收邊俐落！）
    eq = .080 / T
    s.put(corner_post(WALL_H + .038, .21), -.03 - eq, 4.02, 0.0)
    s.put(corner_post(WALL_H + .038, .21), 10.03 + eq, 4.02, 0.0)

    # ================= 工作檯與混搭櫃門（100% 符合 MAP_24，避開 G 與 T！） =================
    def bench_sage(x0, z0, x1, z1, wall='', face='', r=.04):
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
        add_shaker_doors(s, doors, panel='cabDoor', frame='cab', metal='knob')
        if wall:
            ss_counter_details(s, x0, z0, x1, z1, wall=wall)

    # 後排 row 0：(5,0) 是 G 留空給煎台！拆成 (1..5) 與 (6..9)
    bench_sage(1, 0, 5, 1, 't', '', r=.04)
    bench_sage(6, 0, 9, 1, 't', '', r=.04)
    for col, kind in [(1, 'single_oak'), (2, 'drawers_cream'), (3, 'double_cream'), (4, 'open_plates'), (6, 'drawers_oak'), (7, 'double_cream'), (8, 'open_bags')]:
        cx, cy = s.xy(col + .5, 1.0 - .034 / T)
        part = {'single_oak': shaker_door_part(.62, .29, 'woodPale', 'cab', 'knob'),
                'drawers_cream': drawer_bank_part(.62, .29, 'cabDoor', 'woodPale', 'metal'),
                'drawers_oak': drawer_bank_part(.62, .29, 'woodPale', 'cab', 'knob'),
                'double_cream': double_door_part(.62, .29, 'cabDoor', 'cab', 'knob'),
                'open_plates': open_shelf_part(.62, .29, 'plates'),
                'open_bags': open_shelf_part(.62, .29, 'bags')}[kind]
        s.solid += move(part, turn(0.0), (cx, cy, 0))

    # 內側左右排 (0,1..4) 與 (9,1..4)
    bench_sage(0, 1, 1, 4, 'l', 'r', r=.04)
    bench_sage(9, 1, 10, 4, 'r', 'l', r=.04)
    # 騎樓外側左右排 (0,5..7) 與 (9,5..7)
    bench_sage(0, 5, 1, 7, 'l', 'r', r=.04)
    bench_sage(9, 5, 10, 7, 'r', 'l', r=.04)

    # 中間騎樓分隔島 row 4：#.=GG=G=.# — (2,4)=, (5,4)=, (7,4)=（G 留空，加細石材拼縫線不死板！）
    for cx_col in (2, 5, 7):
        bench_sage(cx_col, 4, cx_col + 1, 5, '', 'b', r=.04)
        p0, p1 = s.xy(cx_col + .06, 4.94), s.xy(cx_col + .94, 4.06)
        s.solid.append(S.quad('topDeep', [(p0[0], (p0[1] + p1[1]) / 2 - .004, TOP + .0022), (p1[0], (p0[1] + p1[1]) / 2 - .004, TOP + .0022), (p1[0], (p0[1] + p1[1]) / 2 + .004, TOP + .0022), (p0[0], (p0[1] + p1[1]) / 2 + .004, TOP + .0022)], (0, 0, 1), .18))

    # 前排出餐檯 row 7：#=PP=TPP=# — (5,7)T 留空給垃圾桶！
    for xa, xb in ((1.0, 5.0), (6.0, 9.0)):
        O_f = s.counter([(xa, 7.0, .04), (xb, 7.0, .04), (xb, 8.02, 0), (xa, 8.02, 0)], doors=(), top='woodPale', body='wain', front='cabDoor')
        wood_plank_top(s, xa, 7.0, xb, 7.96, n_planks=5, seed=int(24 + xa), slots=('woodPale', 'rope', 'woodPale', 'wood'))
        add_shaker_doors(s, [(x + .5, 7.0 + .034 / T, 180, .60) for x in range(int(xa), int(xb))], panel='cabDoor', frame='wain', metal='knob')
        s.solid += K.slats(O_f, .064, TOP - .062, .036, pitch=.145, slot='wain', gap=.010)
    for col in (2, 3, 6, 7):
        s.put(pickup_mat_flush(.58), col + .5, 8.00, 0.0, 0)

    # ================= 四個角落明亮地坪＋淺木棧板（絕無深棕破洞！） =================
    def deck_sage(x0, z0, x1, z1):
        p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
        cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
        out = wbox('woodDark', sx, sy, .012, cx, cy, .006, .16)
        sw = (sy - .03) / 4
        for i in range(4):
            yy = cy - (sy - .03) / 2 + (i + .5) * sw
            out += wbox('woodPale' if i % 2 == 0 else 'trim', sx - .02, sw - .014, .016, cx, yy, .020, .05)
        return out

    s.solid += deck_sage(.08, .08, .88, .88)
    s.put(steel_oil_can(.25), .32, .34, .028, 12)
    s.put(kraft_bag_bundle(.24, .16, .20), .66, .48, .028, -14)
    s.solid += deck_sage(9.12, .08, 9.92, .88)
    s.put(shop_broom(.86, 6), 9.58, .38, .028, -135)
    s.put(dustpan(.20), 9.66, .66, .028, -28)
    s.put(kraft_bag_bundle(.22, .16, .18), 9.28, .60, .028, 18)

    # 前半騎樓灰色洗石子地磚（rows 4..7）：完全無分隔線、無邊框！
    rng_t = np.random.default_rng(244)
    for r in range(4, 8):
        for c in range(10):
            p0, p1 = s.xy(c, r + 1), s.xy(c + 1, r)
            sl = 'pave' if (r + c) % 2 == 0 else 'paveB'
            mx = float(rng_t.uniform(0, .10))
            s.solid.append(S.quad(sl, [(p0[0], p0[1], .0008), (p1[0], p0[1], .0008), (p1[0], p1[1], .0008), (p0[0], p1[1], .0008)], (0, 0, 1), mx))
    s.put(kraft_bag_bundle(.24, .16, .18), .48, 7.46, .002, 16)
    s.put([*cyl_z('trim', .062, .14, 24, 0, 0, 0, .04), *cyl_z('cloth', .064, .030, 24, 0, 0, .07, .04)], .74, 7.26, .002)
    s.put(kraft_bag_bundle(.24, .16, .16), 9.48, 7.36, .002, -16)

    street_24(s)
    # 僅在後半室內放淺綠磁磚（前半騎樓已鋪無縫洗石子石地，完全不插 floor_edge 分隔線！）
    mask = [
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        'kkkkkkkkkk',
        '          ',
        '          ',
        '          ',
        '          ',
    ]
    s.tiled(mask, kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


REGISTRY['2-4'] = (shop_2_4, True)


# ==================================================================
# 2-5 上學尖峰（12×8，L 形轉角鵝黃草綠店面＋右前整塊路口斑馬線、小校車、交通錐、白框大窗！）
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
    wall='#f5e594',         # 明亮柔和鵝黃牆面
    wallDeep='#d4c064',
    wain='#6da35b',         # 新鮮草綠腰牆／櫃體（與前四間完全不同！）
    wainB='#88b876',
    wainDeep='#4b753e',
    trim='#fcfbf5',         # 潔白大窗框
    trimDeep='#d5d8cc',
    reveal='#f4efd2',
    cap='#538246',          # 草綠鋼框收邊壓頂
    capDeep='#37592d',
    tile='#faf8ea',         # 奶白格磚
    tileB='#e3ebd6',
    grout='#bac4ad',
    brick='#d6b44e',        # 鵝黃暖磚矮牆基座
    brickB='#c5a342',
    brickDeep='#9c7d2c',
    mortar='#efe5c4',
    kick='#3f4c3a',
    cab='#71a460',          # 草綠廚櫃框
    cabDeep='#4d7640',
    cabDoor='#faf7e6',      # 清爽奶油白門板
    top='#e2d4b4',          # 淺樺木／奶石檯面
    topDeep='#b0a282',
    wood='#c4955e',         # 溫潤淺樺木
    woodDark='#825d36',
    woodPale='#ebd3a6',
    knob='#d4a644',
    glass='#d2eaf2',
    glassDeep='#a0cad9',
    shine='#fffde2',
    metal='#d4dcda',
    metalDark='#6c7d78',
    iron='#3a4440',
    lamp='#e09638',         # 暖橘燈罩
    lampDeep='#a4651c',
    bulb='#ffea8a',
    gold='#f0be42',         # 校車鮮明暖黃
    crisp='#c88c2c',
    ember='#df6e2c',        # 交通錐亮橘
    cloth='#5d964b',        # 草綠帆布／取餐墊
    red='#d14b3a',
    petalA='#f0c47a',
    petalB='#faf0a6',
    petalC='#d97a40',
    water='#6f99b8',        # 右鄰藍灰超商
    waterDeep='#4d728f',
    foam='#f7f8f5',
    slate='#3c4a3e',
    chalk='#f9f8f0',
    rope='#d6ba88',
    pot='#c7764b',          # 素陶花盆（全店唯一一盆）
    potDeep='#8d4f30',
    leaf='#63994e',
    leafDark='#3e6830',
    leafB='#8ab86d',
    pave='#c9ccca',         # 淺灰路口人行道
    paveB='#bcc0bd',
    paveDeep='#929794',
    road='#64696d',         # 較深柏油路口襯托白色斑馬線與黃色小校車！
    roadDeep='#4f5458',
    line='#f7f6ee',
    grass='#76a85c',
    grassDeep='#527c3d',
)

HALL_25 = dict(
    tileA='#f2eed8',        # 柔和奶白＋淡草綠地磚（無分隔線、無區框！）
    tileB='#dde5cd',
    grout='#c0c9b0',
)


def mini_school_bus(L=1.88, W_=0.86, H_=0.88):
    """standing 2-5 招牌街景道具：可愛三層細節小校車（無文字、無品牌！圓潤車身＋綠白腰線＋前後保桿＋4 顆輪胎＋車燈與車頂警示燈）"""
    out = []
    hl, hw = L / 2, W_ / 2
    # 四顆橡膠輪胎＋銀色輪圈（軸向 X -> 繞 Y 轉 90°？輪面朝 ±y 側面！）
    Ry = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    for wx in (-hl * .58, hl * .56):
        for sd in (-1, 1):
            wy = sd * (hw - .02)
            out += move(cyl_z('iron', .165, .10, 18, 0, 0, -.05, .18), Ry, (wx, wy, .165))
            out += move(cyl_z('metal', .095, .112, 14, 0, 0, -.056, .04), Ry, (wx, wy, .165))
    # 底盤＋前後鍍鉻保險桿
    out += wbox('iron', L - .06, W_ - .06, .08, 0, 0, .18, .22, bottom=True)
    out += wbox('metal', .08, W_ + .04, .09, -hl - .01, 0, .22, .05, bottom=True)
    out += wbox('metal', .08, W_ + .04, .09, hl + .01, 0, .22, .05, bottom=True)
    # 主車廂（鮮明鵝黃校車身＋草綠／潔白條紋腰線＋凸起短車頭！）
    out += wbox('gold', L * .78, W_, H_ * .66, hl * .12, 0, .22 + H_ * .33, .04, bottom=True)
    out += wbox('gold', L * .28, W_ - .06, H_ * .40, -hl * .66, 0, .22 + H_ * .20, .04, bottom=True)
    # 微圓拱頂車頂＋車頂小橘色警示燈
    out += wbox('trim', L * .74, W_ - .06, .07, hl * .12, 0, .22 + H_ * .69, .02)
    out += wbox('gold', L * .68, W_ - .14, .045, hl * .12, 0, .22 + H_ * .74, .02)
    out += cyl_z('ember', .055, .048, 14, -hl * .12, 0, .22 + H_ * .76, .04)
    # 車側草綠與潔白腰帶
    out += wbox('cloth', L * .785, W_ + .016, .072, hl * .12, 0, .42, .04)
    out += wbox('trim', L * .788, W_ + .020, .028, hl * .12, 0, .465, .0)
    # 前擋風玻璃＋兩側 4 格乘客車窗（嚴格收在黃色車廂 -hl*.58..+hl*.88 內，絕不突出車尾！）＋後窗＋雙照後鏡
    body_cx = hl * .12
    body_len = L * .78
    out += wbox('glass', .04, W_ - .14, .22, body_cx - body_len / 2 - .005, 0, .64, .04)
    for sd in (-1, 1):
        for i in range(4):
            cx = body_cx - body_len * .36 + i * (body_len * .24)
            out += wbox('glass', body_len * .18, .024, .20, cx, sd * (hw + .004), .62, .04)
            out += wbox('iron', body_len * .19, .018, .018, cx, sd * (hw + .008), .515, .18)
        # 照後鏡
        out.append(post('iron', (-hl * .52, sd * hw, .56), (-hl * .52, sd * (hw + .10), .56), .010, .010, 6, k=2))
        out += wbox('iron', .036, .026, .082, -hl * .52, sd * (hw + .11), .56, .20)
    out += wbox('glass', .04, W_ - .22, .20, body_cx + body_len / 2 + .005, 0, .62, .04)
    # 前頭燈與水箱護罩＋紅尾燈（貼在車頭與車尾外面上！）
    out += wbox('iron', .03, W_ * .42, .14, -hl * .80, 0, .34, .22)
    for sd in (-1, 1):
        out += wbox('bulb', .034, .11, .09, -hl * .80, sd * (hw * .62), .34, .0)
        out += wbox('red', .034, .12, .09, body_cx + body_len / 2 + .008, sd * (hw * .62), .36, .04)
    return out


def traffic_cone(h=.44):
    """standing 2-5 招牌街景道具：橘白反光條交通錐（方形黑膠底盤＋由上往下 lathe 錐體＋外凸 +0.006m 白反光環，零閃爍零漏背！）"""
    return [
        *wbox('iron', .24, .24, .036, 0, 0, .018, .22, bottom=True),
        S.lathe('ember', [(0, h), (.028, h), (.102, .036), (0, .036)], 18, mix=.04),
        S.lathe('trim', [(0, h * .64), (.063, h * .64), (.078, h * .46), (0, h * .46)], 18, mix=.0),
    ]


def school_sign_pole(h=1.42):
    """standing 2-5 純圖形學童路口三角警示牌（圓底座＋金屬桿＋黃底紅框三角牌＋雙人剪影，零文字！）"""
    out = [
        *cyl_z('paveDeep', .14, .048, 20, 0, 0, 0, .14),
        post('metal', (0, 0, .048), (0, 0, h), .022, .020, 12, k=2, mix=.06),
    ]
    Rf = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    Rb = np.array([[-1., 0., 0.], [0., 0., 1.], [0., 1., 0.]])
    tri_base = [
        cap('red', [(-.20, -.12, -.016), (.20, -.12, -.016), (0, .22, -.016)], (0, 0, -1), .06),
        cap('red', [(-.20, -.12, .016), (.20, -.12, .016), (0, .22, .016)], (0, 0, 1), .06),
        S.quad('red', [(-.20, -.12, -.016), (.20, -.12, -.016), (.20, -.12, .016), (-.20, -.12, .016)], (0, -1, 0), .10),
        S.quad('red', [(.20, -.12, -.016), (0, .22, -.016), (0, .22, .016), (.20, -.12, .016)], (.86, .5, 0), .10),
        S.quad('red', [(0, .22, -.016), (-.20, -.12, -.016), (-.20, -.12, .016), (0, .22, .016)], (-.86, .5, 0), .10),
    ]
    face = [
        cap('gold', [(-.14, -.09, .018), (.14, -.09, .018), (0, .15, .018)], (0, 0, 1), .0),
        # 兩位小人剪影（頭在上 +y、身在下 -y，站得筆直！）
        S.dot('iron', (-.036, .052), .022, .022, 10, .10),
        *fbox('iron', .030, .076, .008, -.036, -.010, .021, .12),
        S.dot('iron', (.040, .032), .019, .022, 10, .10),
        *fbox('iron', .026, .060, .008, .040, -.024, .021, .12),
    ]
    out += move(tri_base, Rf, (0, 0, h))
    out += move(face, Rf, (0, 0, h))
    out += move(face, Rb, (0, 0, h))
    return out


def poster_school_bag(w=.54, h=.42):
    """flat-on-wall: 2-5 純圖形海報（草綠書包＋小鬧鐘＋旭日，零文字！）"""
    out = S.framed(w, h, .026, .028, slot='capDeep', face='trim', mix=.06)
    z = .020
    out += fbox('reveal', w - .10, h - .10, .006, 0, 0, z + .002, .04)
    # 小黃書包
    out += fbox('gold', .14, .16, .014, -.08, -.015, z + .011, .04)
    out += fbox('ember', .142, .062, .016, -.08, .035, z + .013, .04)
    out += fbox('cloth', .082, .052, .016, -.08, -.05, z + .013, .04)
    # 鬧鐘 7:30
    out.append(S.dot('cloth', (.10, -.01), .078, z + .010, 22, .04))
    out.append(S.dot('trim', (.10, -.01), .060, z + .012, 20, .0))
    out.append(S.line('iron', [(.10, -.01), (.08, -.045)], .008, z + .015, .0))
    out.append(S.line('ember', [(.10, -.01), (.10, -.058)], .007, z + .015, .0))
    return out


def neighbor_school_brick(s, x0, x1, z0, z1, h=1.72):
    """2-5 左鄰居：暖紅磚國小圍牆校舍（高白框圓拱窗＋草綠壓頂＋學校圓鐘，零文字！）"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    fx = cx + sx / 2 + .014
    out = [
        *wbox('ember', sx, sy, h, cx, cy, z + h / 2, .16),
        *wbox('trim', sx + .05, sy + .05, .36, cx, cy, z + .18, .08),
        *wbox('cloth', sx + .10, sy + .10, .09, cx, cy, z + h + .045, .10),
        *wbox('trim', sx + .06, sy + .06, .042, cx, cy, z + h - .03, .04),
    ]
    for sd in (-1, 1):
        wy = cy + sd * (sy * .25)
        out += wbox('trim', .08, .78, .86, fx - .01, wy, z + .96, .04)
        out += wbox('glass', .066, .64, .72, fx - .002, wy, z + .96, .04)
        out += wbox('trim', .076, .66, .024, fx + .004, wy, z + .96, .02)
        out += wbox('trim', .076, .024, .74, fx + .004, wy, z + .96, .02)
    # 校舍大圓鐘（24 邊，朝右側 +x）
    Rx = np.array([[0., 0., 1.], [1., 0., 0.], [0., 1., 0.]])
    out += move([S.dot('trim', (0, 0), .18, .024, 24, .0), S.dot('cloth', (0, 0), .15, .028, 24, .06), S.dot('trim', (0, 0), .13, .032, 24, .0), S.line('iron', [(0, 0), (-.04, .06)], .012, .036, .0), S.line('ember', [(0, 0), (.07, 0)], .010, .036, .0)], Rx, (fx + .01, cy, z + 1.38))
    s.out += out


def neighbor_corner_blue(s, x0, x1, z0, z1, h=1.56):
    """2-5 右鄰居：霧藍灰街角文具便利鋪（黃白條紋棚＋大櫥窗，與左紅磚校舍完全不同！）"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    fx = cx - sx / 2 - .014
    out = [
        *wbox('water', sx, sy, h, cx, cy, z + h / 2, .12),
        *wbox('paveDeep', sx + .04, sy + .04, .32, cx, cy, z + .16, .16),
        *wbox('waterDeep', sx + .10, sy + .10, .085, cx, cy, z + h + .042, .16),
        *wbox('trim', .08, sy * .74, .88, fx - .01, cy, z + .86, .06),
        *wbox('glass', .066, sy * .66, .74, fx - .020, cy, z + .86, .04),
        *wbox('trim', .076, .024, .76, fx - .024, cy, z + .86, .02),
    ]
    aw_w, aw_d, aw_h = sy * .86, .38, z + h * .88
    for i in range(7):
        sl = 'gold' if i % 2 == 0 else 'trim'
        yy0 = cy - aw_w / 2 + i * aw_w / 7
        yy1 = yy0 + aw_w / 7
        out.append(S.quad(sl, [(fx - .01, yy0, aw_h + .06), (fx - .01, yy1, aw_h + .06), (fx - aw_d, yy1, aw_h - .12), (fx - aw_d, yy0, aw_h - .12)], (-.42, 0, .90), .05))
        out.append(S.quad(sl, [(fx - aw_d, yy0, aw_h - .18), (fx - aw_d, yy1, aw_h - .18), (fx - aw_d, yy1, aw_h - .12), (fx - aw_d, yy0, aw_h - .12)], (-1, 0, 0), .08))
    s.out += out


def street_25(s):
    """2-5 L 形轉角街景：右前整塊開放柏油馬路路口＋白色斑馬線＋可愛黃色小校車＋橘白交通錐＋學童警示牌！"""
    z = -.009
    s.out.append(ground(s, 'road', [(-8.5, -6.5), (20.5, -6.5), (20.5, 15.5), (-8.5, 15.5)], z - .065))

    # L 形人行道：貼合店面左／後／前出餐區＋留出右前 x=5.6..14, z=6.6..11 整塊大馬路路口！
    s.out.append(ground(s, 'paveDeep', [(-1.75, -.55), (13.65, -.55), (13.65, 6.42), (5.55, 6.42), (5.55, 9.25), (-1.75, 9.25)], z - .006))
    inside = lambda x, y: s.inside((x, y)) > .20
    s.out += paving(s, (-1.75 - s.W / 2) * T, (13.65 - s.W / 2) * T, (s.H / 2 - 6.42) * T, (s.H / 2 - (-.55)) * T, z, a=.74, seed=25, skip=inside)
    s.out += paving(s, (-1.75 - s.W / 2) * T, (5.55 - s.W / 2) * T, (s.H / 2 - 9.25) * T, (s.H / 2 - 6.42) * T, z, a=.74, seed=26, skip=inside)

    # 清晰人行道緣石
    curb_pts = [(-1.75, -.55), (-1.75, 9.25), (5.55, 9.25), (5.55, 6.42), (13.65, 6.42), (13.65, -.55)]
    s.out.append(strip(s, 'trimDeep', curb_pts, .12, z + .010, off=-.12)[0])

    # 路口醒目大條斑馬線（橫跨右前路口，844×390 與 667×325 一眼看到！）
    for i in range(6):
        x, y = s.xy(6.15 + i * 1.15, 7.65)
        s.out.append(S.quad('line', [(x - .24, y - .62, z - .061), (x + .24, y - .62, z - .061), (x + .24, y + .62, z - .061), (x - .24, y + .62, z - .061)], (0, 0, 1), .0))
    for i in range(4):
        x, y = s.xy(6.35 + i * .72, 9.35)
        s.out.append(S.quad('line', [(x - .14, y - .38, z - .061), (x + .14, y - .38, z - .061), (x + .14, y + .38, z - .061), (x - .14, y + .38, z - .061)], (0, 0, 1), .0))

    # 鄰地與左右兩間截然不同鄰居（紅磚國小校舍 vs 霧藍文具便利鋪）
    s.out.append(ground(s, 'pave', [(-6.8, -5.0), (-2.55, -5.0), (-2.55, 9.25), (-6.8, 9.25)], z - .004, mix=.12))
    s.out.append(ground(s, 'pave', [(14.45, -5.0), (18.8, -5.0), (18.8, 6.42), (14.45, 6.42)], z - .004, mix=.12))
    neighbor_school_brick(s, -4.65, -2.65, .8, 6.2, h=1.72)
    neighbor_corner_blue(s, 14.55, 16.55, .6, 4.8, h=1.56)

    # 招牌小校車（平行停在右前轉角馬路上，輪胎全在柏油路上絕不壓上人行道，避開 [6,8],[8,8] 客人！）
    s.put(mini_school_bus(1.92, .86, .88), 10.65, 8.15, z - .064, 0, 'out')
    # 橘白反光條交通錐（底座貼合人行道前緣水泥帶，不埋地！）＋純圖形學童警示牌
    s.put(traffic_cone(.44), 6.18, 6.82, z, 0, 'out')
    s.put(traffic_cone(.44), 7.25, 6.82, z, 0, 'out')
    s.put(traffic_cone(.44), 8.65, 6.82, z, 0, 'out')
    s.put(school_sign_pole(1.42), 12.15, 6.26, z, -18, 'out')

    # 左側街景：路燈、腳踏車、黑板、唯一一盆盆栽（17 片弧形圓頭葉）
    s.put(grounded_street_lamp(1.56), -1.16, 6.92, z, 0, 'out')
    s.put(S.bicycle('cloth'), -1.18, 3.30, z, 90, 'out')
    s.put(morning_easel(.54, .34), -0.82, 5.42, z, 18, 'out')
    s.put(grounded_bench(.90), 12.95, 3.55, z, -90, 'out')
    s.put(grounded_street_lamp(1.56), 13.05, 1.12, z, 0, 'out')
    s.put(rich_pot_plant(.86, seed=17), -.68, 7.36, z, 0, 'out')


def shop_2_5():
    """2-5 上學尖峰（12×8）：L 形轉角鵝黃草綠店面、右前整塊路口斑馬線、小校車、交通錐！"""
    pts = [
        (-.03, -.03, 0),      # 0: back wall (12 wide)
        (12.03, -.03, 0),     # 1: right tall wall (0..5.02)
        (12.03, 5.02, 0),     # 2: back-right cutout diagonal enclosing (11,5)#
        (11.00, 6.03, 0),     # 3: south LOW corner wall overlooking school intersection!
        (5.03, 6.03, 0),      # 4: inner L vertical LOW wall facing crosswalk!
        (5.03, 8.03, 0),      # 5: front open service LOW wall (1..3 PPP)
        (-.03, 8.03, 0),      # 6: front-left LOW corner wall
        (-.03, 7.00, 0),      # 7: left tall wall (7.00..-.03)
    ]
    s = Shop(
        '2-5',
        VENUE,
        MAP_25,
        pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[0, 5], [0, 6]], wash=None, washed=None),
        PAL_25,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_25
    g = lambda i: s.seg[(i, 'line')]

    # ================= 後牆 g(0) — 鵝黃草綠白框大窗 =================
    p = g(0)
    h_back = Hole(s.u(p, 7.15, -.03), 1.98, .58, 1.38, .0, (3, 1), 'trim')
    s.wall(p, low=None, high='wall', holes=[h_back], base=False)
    s.solid += lean_tiles(p, .48, 1.24, holes=[h_back], slot_a='tile', slot_b='tileB', seed=50)
    s.solid += hang(p, morning_clock(.118), s.u(p, 1.72, -.03), .92, d=.022)
    s.solid += hang(p, S.rail(.76, [(-.26, S.tool('turner', .20)), (0, S.tool('ladle', .20)), (.26, S.tool('whisk', .19))]), s.u(p, 2.75, -.03), .78, d=.024)
    s.solid += hang(p, sky_menu_board(.72, .44), s.u(p, 10.15, -.03), .84, d=.024)

    # ================= 右牆 g(1) — 白框大窗＋上牆海報＋圍裙 =================
    p = g(1)
    h_right = Hole(s.u(p, 12.03, 2.55), 1.48, .58, 1.60, .0, (2, 2), 'trim')
    s.wall(p, low=('board', .44), high='wall', holes=[h_right], rail='trim', base=False)
    s.solid += lean_tiles(p, .46, 1.18, holes=[h_right], slot_a='tile', slot_b='tileB', seed=52)
    u_r0 = s.u(p, 12.03, 1.45)
    u_r1 = s.u(p, 12.03, 3.65)
    s.solid += hang(p, wall_wood_trim_strip(.04, u_r0, 1.22, .042, .028, slot='trim', edge='capDeep'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(.04, u_r0, 1.80, .036, .024, slot='trim', edge='capDeep'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(u_r1, p.L - .04, 1.22, .042, .028, slot='trim', edge='capDeep'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(u_r1, p.L - .04, 1.80, .036, .024, slot='trim', edge='capDeep'), 0.0, 0.0)
    for vz in (.58, 1.42, 3.68, 4.78):
        s.solid += hang(p, wall_batten(s.u(p, 12.03, vz), 1.24, 1.78, slot='trim'), 0.0, 0.0)
    s.solid += hang(p, poster_school_bag(.54, .42), s.u(p, 12.03, 4.22), 1.54, d=.020)
    s.solid += hang(p, hanging_apron('cloth', 'trim', 'gold'), s.u(p, 12.03, .95), 1.52, d=.016)
    s.solid += hang(p, wall_fan_detail(.15), s.u(p, 12.03, 4.58), 1.22, d=.026)

    # ================= 左牆 g(7) — 白框全景大窗＋上牆海報＋圍裙＋條紋棚 =================
    p = g(7)
    h_left = Hole(s.u(p, -.03, 4.25), 2.18, .56, 1.62, .0, (3, 1), 'trim')
    s.wall(p, low=None, high='wall', holes=[h_left], base=False)
    s.solid += lean_tiles(p, .48, 1.24, holes=[h_left], slot_a='tile', slot_b='tileB', seed=54)
    ul_a = s.u(p, -.03, 2.66)
    ul_b = s.u(p, -.03, 5.88)
    s.solid += hang(p, wall_wood_trim_strip(ul_a, p.L - .04, 1.24, .042, .028, slot='trim', edge='capDeep'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(ul_a, p.L - .04, 1.80, .036, .024, slot='trim', edge='capDeep'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(.04, ul_b, 1.24, .042, .028, slot='trim', edge='capDeep'), 0.0, 0.0)
    s.solid += hang(p, wall_wood_trim_strip(.04, ul_b, 1.80, .036, .024, slot='trim', edge='capDeep'), 0.0, 0.0)
    for vz in (.58, 1.54, 2.62, 5.92, 6.82):
        s.solid += hang(p, wall_batten(s.u(p, -.03, vz), 1.26, 1.78, slot='trim'), 0.0, 0.0)
    s.solid += hang(p, poster_toast_egg(.56, .44), s.u(p, -.03, 2.08), 1.54, d=.020)
    s.solid += hang(p, hanging_apron('gold', 'trim', 'cloth'), s.u(p, -.03, 1.05), 1.52, d=.016)
    s.solid += hang(p, S.slips(.60, 4, seed=25, slot='metal'), s.u(p, -.03, 1.72), .90, d=.024)
    p_ext = K.other_side([p])[0]
    s.out += hang(p_ext, connected_striped_awning(2.40, .42, .14, 9, ('cloth', 'trim')), p.L - h_left.u, 2.02, d=.002)
    morning_sunbeam(s, p, h_left.u, h_left.w, h_left.z0, h_left.z1, to=(2.40, .52))

    # ================= 低矮開放外牆 g(2)..g(6)（保留 L 形街角全景視線！） =================
    for q in (g(2), g(3), g(4), g(5), g(6)):
        s.wall(q, None, base=False, outer='wall', tall=.26, coping='cap')
    s.clad([g(2), g(3), g(4), g(5), g(6)], .0, .25, 'brick', seed=25, slot='mortar')
    s.band([g(0), g(1), g(7)], 1.88, 'cap')
    # 兩側高牆轉矮牆收邊柱（絕不破洞！）
    eq = .080 / T
    s.put(corner_post(WALL_H + .038, .20), -.03 - eq, 7.00, 0.0)
    s.put(corner_post(WALL_H + .038, .20), 12.03 + eq, 5.02, 0.0)

    # ================= 工作檯與混搭櫃門（100% 符合 MAP_25，避開 G 與 T！） =================
    def bench_school(x0, z0, x1, z1, wall='', face='', r=.04):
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
        add_shaker_doors(s, doors, panel='cabDoor', frame='cab', metal='knob')
        if wall:
            ss_counter_details(s, x0, z0, x1, z1, wall=wall)

    # 後排 row 0：#2=C#1GGGMM# — (4,0)# 分隔柱、(6..8,0)GGG 煎台留空！
    bench_school(1, 0, 4, 1, 't', '', r=.04)
    bench_school(5, 0, 6, 1, 't', '', r=.04)
    bench_school(9, 0, 11, 1, 't', '', r=.04)
    for col, kind in [(1, 'single_oak'), (2, 'drawers_cream'), (3, 'open_plates'), (5, 'double_cream'), (9, 'drawers_oak'), (10, 'open_bags')]:
        cx, cy = s.xy(col + .5, 1.0 - .034 / T)
        part = {'single_oak': shaker_door_part(.62, .29, 'woodPale', 'cab', 'knob'),
                'drawers_cream': drawer_bank_part(.62, .29, 'cabDoor', 'woodPale', 'metal'),
                'drawers_oak': drawer_bank_part(.62, .29, 'woodPale', 'cab', 'knob'),
                'double_cream': double_door_part(.62, .29, 'cabDoor', 'cab', 'knob'),
                'open_plates': open_shelf_part(.62, .29, 'plates'),
                'open_bags': open_shelf_part(.62, .29, 'bags')}[kind]
        s.solid += move(part, turn(0.0), (cx, cy, 0))
    # 分隔柱 (4,0)#（低矮明亮石頂矮柱，絕不擋門洞視線或碰頭！）
    s.put([*wbox('tile', .44, .44, .54, 0, 0, .27, .06), *wbox('capDeep', .50, .50, .052, 0, 0, .55, .14), *wbox('gold', .12, .12, .022, 0, -.23, .42, .04)], 4.50, .44, 0.0, 0)
    # 左右排：左 (0,1..7)、右 (11,1..3) + (11,4..5)（(11,3)T 垃圾桶留空！）
    bench_school(0, 1, 1, 7, 'l', 'r', r=.04)
    bench_school(11, 1, 12, 3, 'r', 'l', r=.04)
    bench_school(11, 4, 12, 5, 'r', 'l', r=.04)
    # 中間分隔檯：(4,2..5)=== 與 (4,6)=（留開 (4,1) 與 (4,5) 兩個門洞，加上清楚板縫！）
    bench_school(4, 2, 5, 5, '', 'lr', r=.04)
    for cz in (3.0, 4.0):
        p0, p1 = s.xy(4.06, cz), s.xy(4.94, cz)
        s.solid.append(S.quad('topDeep', [(p0[0], p0[1] - .005, TOP + .0022), (p1[0], p1[1] - .005, TOP + .0022), (p1[0], p1[1] + .005, TOP + .0022), (p0[0], p0[1] + .005, TOP + .0022)], (0, 0, 1), .18))
    bench_school(4, 6, 5, 7, '', 'lr', r=.04)
    # 右下 (9..11, 5)==（(7..8,5)GG 煎台留空，加細板縫！）
    bench_school(9, 5, 11, 6, '', 't', r=.04)
    p0, p1 = s.xy(10.0, 5.94), s.xy(10.0, 5.06)
    s.solid.append(S.quad('topDeep', [(p0[0] - .005, p0[1], TOP + .0022), (p0[0] + .005, p0[1], TOP + .0022), (p1[0] + .005, p1[1], TOP + .0022), (p1[0] - .005, p1[1], TOP + .0022)], (0, 0, 1), .18))
    # 前排出餐口 row 7：#PPP# -> (1..4, 7)
    O_f = s.counter([(1.0, 7.0, .04), (4.0, 7.0, .04), (4.0, 8.02, 0), (1.0, 8.02, 0)], doors=(), top='woodPale', body='wain', front='cabDoor')
    wood_plank_top(s, 1.0, 7.0, 4.0, 7.96, n_planks=5, seed=25, slots=('woodPale', 'rope', 'woodPale', 'wood'))
    add_shaker_doors(s, [(x + .5, 7.0 + .034 / T, 180, .60) for x in range(1, 4)], panel='cabDoor', frame='wain', metal='knob')
    s.solid += K.slats(O_f, .064, TOP - .062, .036, pitch=.145, slot='wain', gap=.010)
    for col in (1, 2, 3):
        s.put(pickup_mat_flush(.58), col + .5, 8.00, 0.0, 0)

    # ================= 四個室內角落明亮地坪＋棧板（無深棕破洞！） =================
    def deck_g(x0, z0, x1, z1):
        p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
        cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
        out = wbox('woodDark', sx, sy, .012, cx, cy, .006, .16)
        sw = (sy - .03) / 4
        for i in range(4):
            yy = cy - (sy - .03) / 2 + (i + .5) * sw
            out += wbox('woodPale' if i % 2 == 0 else 'trim', sx - .02, sw - .014, .016, cx, yy, .020, .05)
        return out

    s.solid += deck_g(.08, .08, .88, .88)
    s.put(steel_oil_can(.25), .32, .34, .028, 12)
    s.put(kraft_bag_bundle(.24, .16, .20), .66, .48, .028, -14)
    s.solid += deck_g(11.12, .08, 11.92, .88)
    s.put(shop_broom(.86, 6), 11.58, .38, .028, -135)
    s.put(dustpan(.20), 11.66, .66, .028, -28)
    s.put(kraft_bag_bundle(.24, .16, .18), .48, 7.46, .002, 16)
    s.put(kraft_bag_bundle(.22, .16, .16), 4.48, 7.46, .002, -16)

    # (11,5)# 小斜角補地坪（與室內淺奶油草綠磚齊平！）
    c_tri = [s.xy(11.00, 5.00), s.xy(12.01, 5.00), s.xy(11.00, 6.01)]
    a2 = sum(c_tri[i - 1][0] * c_tri[i][1] - c_tri[i][0] * c_tri[i - 1][1] for i in range(len(c_tri)))
    if a2 < 0:
        c_tri = c_tri[::-1]
    s.solid.append(cap('tile', [(x, y, .0016) for x, y in c_tri], (0, 0, 1), .04))
    s.put(kraft_bag_bundle(.20, .14, .15), 11.24, 5.26, .002, 22)

    street_25(s)
    mask = [
        'kkkkkkkkkkkk',
        'kkkkkkkkkkkk',
        'kkkkkkkkkkkk',
        'kkkkkkkkkkkk',
        'kkkkkkkkkkkk',
        'kkkkkkkkkkk ',
        'kkkkk       ',
        'kkkkk       ',
    ]
    s.tiled(mask, kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


REGISTRY['2-5'] = (shop_2_5, True)


# ==================================================================
# 2-6 週末早午餐（13×8，左右對稱玻璃屋＋中間前凸、白木框、霧灰藍、黃銅燈、整排半圓拱窗、早午餐大黑板！）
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
    wall='#b8cad6',         # 霧灰藍灰泥玻璃屋牆（優雅柔霧，與前五間完全不同！）
    wallDeep='#8ca4b5',
    wain='#6f8a9e',         # 霧藍木作護牆與櫃體
    wainB='#8ca5b8',
    wainDeep='#4d6577',
    trim='#fbfaf5',         # 潔白玻璃屋木框
    trimDeep='#d2d6d4',
    reveal='#eef2f4',
    cap='#5a7182',          # 深霧藍鋼收邊壓頂
    capDeep='#3e505e',
    tile='#f4f6f7',         # 白瓷磚
    tileB='#dce5eb',
    grout='#b7c6d0',
    brick='#8b9ea8',        # 霧灰藍石砌矮牆基座
    brickB='#7a8d98',
    brickDeep='#586872',
    mortar='#d6dee3',
    kick='#3b4750',
    cab='#738ea1',          # 霧灰藍廚櫃框
    cabDeep='#4e6678',
    cabDoor='#f6f5f0',      # 象牙白框門
    top='#e6e3dc',          # 淺卡拉拉白大理石檯面（帶細灰石紋縫！）
    topDeep='#b5b1a8',
    wood='#b08960',         # 溫潤胡桃橡木
    woodDark='#73563a',
    woodPale='#dec39c',     # 蜂蜜白橡出餐檯
    knob='#d8ac48',         # 拉絲黃銅燈具與五金（2-6 主角金屬！）
    glass='#d8edf2',
    glassDeep='#a8cad4',
    shine='#f7fcff',
    metal='#d5dcde',
    metalDark='#6e7f88',
    iron='#374046',
    lamp='#d8ab4a',         # 黃銅暖吊／壁燈罩！
    lampDeep='#9f7622',
    bulb='#ffeca0',
    gold='#e8b850',
    crisp='#bc8442',
    ember='#d47244',
    cloth='#5d7d94',        # 霧灰藍布料與雙出餐墊
    red='#c45a4c',
    petalA='#e8be90',
    petalB='#f7e6ad',
    petalC='#cf825c',
    water='#8eaab8',
    waterDeep='#627e8d',
    foam='#f7f8f6',
    slate='#35424b',        # 深石板藍早午餐大黑板
    chalk='#f9f7f0',
    rope='#cfb790',
    pot='#c27858',          # 素陶花盆（全店唯一一盆）
    potDeep='#8a5038',
    leaf='#638f56',
    leafDark='#3e6134',
    leafB='#8ab072',
    pave='#ccc9c2',         # 歐風淺暖石板人行道
    paveB='#bfbcb4',
    paveDeep='#96928a',
    road='#6e7173',
    roadDeep='#575a5c',
    line='#f4f2ec',
    grass='#7b9f62',
    grassDeep='#567442',
)

HALL_26 = dict(
    tileA='#f0eee8',        # 優雅奶油石材＋淡霧灰藍地磚（無分隔線、無區框！）
    tileB='#dce3e8',
    grout='#bfc8ce',
)


def brunch_board_sign(w=.88, h=.44):
    """flat-on-wall 2-6 招牌物件：黃銅護角深藍早午餐大黑板（立體豬排漢堡＋蛋餅＋奶茶早午餐盤浮雕，零文字！）"""
    out = S.framed(w, h, .026, .030, slot='knob', face='slate', mix=.06)
    z = .020
    # 內白細飾框與四角黃銅釦
    out += fbox('trim', w - .08, .010, .006, 0, h / 2 - .044, z + .003, .02)
    out += fbox('trim', w - .08, .010, .006, 0, -h / 2 + .044, z + .003, .02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append(S.dot('knob', (sx * (w / 2 - .022), sy * (h / 2 - .022)), .014, z + .012, 10, .02))
    # 大白瓷早午餐盤（28 邊正圓）
    out.append(S.dot('trim', (-.08, -.01), .142, z + .008, 28, .0))
    out.append(S.dot('cap', (-.08, -.01), .118, z + .010, 28, .06))
    out.append(S.dot('trim', (-.08, -.01), .108, z + .012, 28, .0))
    # 盤上立體豬排漢堡（圓麵包頂＋生菜＋厚肉排＋底麵包）
    out += fbox('gold', .096, .022, .014, -.12, -.058, z + .016, .04)
    out += fbox('woodDark', .100, .024, .016, -.12, -.036, z + .018, .10)
    out += fbox('leaf', .106, .016, .016, -.12, -.018, z + .018, .04)
    ang = np.linspace(0, math.pi, 16)
    bun = [(-.168, -.008, z + .018)] + [(-.12 + float(math.cos(a) * .048), -.008 + float(math.sin(a) * .042), z + .018) for a in ang]
    out.append(cap('gold', bun, (0, 0, 1), .03))
    # 盤右：蛋餅捲
    out += fbox('petalB', .066, .036, .014, -.015, -.015, z + .016, .04)
    out += fbox('crisp', .014, .036, .016, .012, -.015, z + .017, .08)
    out += fbox('gold', .062, .032, .014, -.015, .028, z + .016, .04)
    # 盤外右側：高杯黃銅蓋奶茶＋粉筆線飾
    out += fbox('petalA', .072, .118, .012, .195, -.022, z + .012, .04)
    out += fbox('trim', .082, .020, .014, .195, .044, z + .014, .0)
    out += fbox('cloth', .074, .030, .014, .195, -.026, z + .014, .04)
    out.append(S.line('knob', [(.195, .054), (.220, .112)], .012, z + .016, .0))
    out.append(S.line('chalk', [(.13, .125), (.30, .125)], .012, z + .004, .02))
    out.append(S.line('chalk', [(.13, -.115), (.30, -.115)], .012, z + .004, .02))
    return out


def brass_sconce_pair():
    """flat-on-wall: 2-6 優雅雙臂黃銅玻璃屋壁燈（28 邊圓底座＋亮黃銅雙臂＋奶白球燈）"""
    out = [
        S.dot('knob', (0, 0), .058, .016, 24, .06),
        S.dot('capDeep', (0, 0), .040, .022, 20, .10),
        post('knob', (0, 0, .022), (0, .04, .08), .012, .010, 10, k=2),
        post('knob', (-.09, .05, .085), (.09, .05, .085), .010, .010, 10, k=2),
    ]
    for sx in (-.09, .09):
        out += [
            S.blob('bulb', (sx, .11, .085), (.042, .042, .044), 14, 8, low=-.2, mix=.0),
            *move(cyl_z('knob', .036, .016, 14, 0, 0, -.008, .04), np.array([[1., 0., 0.], [0., 0., 1.], [0., -1., 0.]]), (sx, .066, .085)),
        ]
    return out


def conservatory_divider_pillar(h=.54, w=.42):
    """standing 2-6 室內對稱白木黃銅玻璃屋矮柱（放在 (5,3)#、(7,3)#、(6,7)#，矮巧齊檯高絕不擋視線或碰頭！）"""
    out = [
        *wbox('capDeep', w + .05, w + .05, .07, 0, 0, .035, .14),
        *wbox('trim', w, w, h - .13, 0, 0, .07 + (h - .13) / 2, .04),
        *wbox('wain', w - .06, w + .02, h * .46, 0, 0, h * .44, .08),
        *wbox('knob', w + .04, w + .04, .028, 0, 0, h - .055, .03),
        *wbox('cap', w + .07, w + .07, .038, 0, 0, h - .019, .10),
        # 頂面黃銅圓盤徽章（flat 不凸高！）
        *cyl_z('knob', .11, .010, 20, 0, 0, h + .001, .03),
        *cyl_z('trim', .072, .014, 16, 0, 0, h + .001, .02),
    ]
    return out


def cafe_bistro_set(slot='cloth'):
    """standing 2-6 戶外早午餐圓桌與兩張雙椅（實心白木圓桌＋黃銅桌腳＋兩張鐵藝小圓椅，非店內餐具！）"""
    out = [
        # 圓桌（28 邊正圓大理石桌面＋黃銅柱腳＋三叉鑄鐵腳）
        *cyl_z('iron', .18, .024, 18, 0, 0, .012, .20),
        post('knob', (0, 0, .024), (0, 0, .42), .024, .022, 14, k=2, mix=.04),
        *cyl_z('trim', .32, .032, 28, 0, 0, .42, .02),
        *cyl_z('knob', .326, .016, 28, 0, 0, .414, .04),
    ]
    for sx in (-1, 1):
        cx = sx * .46
        out += [
            *cyl_z('iron', .14, .018, 16, cx, 0, .009, .20),
            post('iron', (cx, 0, .018), (cx, 0, .27), .018, .016, 12, k=2),
            *cyl_z(slot, .15, .030, 20, cx, 0, .27, .06),
            # 弧形鐵藝椅背
            post('iron', (cx + sx * .13, -.08, .28), (cx + sx * .15, -.08, .54), .012, .012, 8, k=2),
            post('iron', (cx + sx * .13, .08, .28), (cx + sx * .15, .08, .54), .012, .012, 8, k=2),
            post('iron', (cx + sx * .15, -.08, .54), (cx + sx * .15, .08, .54), .012, .012, 8, k=2),
        ]
    return out


def poster_croissant_brunch(w=.54, h=.42):
    """flat-on-wall: 2-6 純圖形早午餐海報（金黃可頌＋咖啡杯＋綠葉，零文字！）"""
    out = S.framed(w, h, .024, .028, slot='knob', face='trim', mix=.04)
    z = .020
    out += fbox('reveal', w - .10, h - .10, .006, 0, 0, z + .002, .04)
    # 彎月可頌剪影
    out.append(S.blob('gold', (-.07, .0, z + .012), (.095, .052, .016), 14, 6, low=0, mix=.04))
    out.append(S.blob('crisp', (-.07, .0, z + .014), (.052, .056, .018), 12, 6, low=0, mix=.08))
    # 暖藍小咖啡杯
    out += fbox('cloth', .076, .072, .014, .11, -.02, z + .012, .04)
    out += fbox('trim', .096, .016, .014, .11, -.058, z + .013, .0)
    out.append(S.line('chalk', [(.10, .035), (.11, .085)], .009, z + .014, .0))
    return out


def neighbor_taupe_townhouse(s, x0, x1, z0, z1, h=1.68):
    """2-6 左鄰居：歐風暖灰石灰岩聯排屋（鐵藝小陽台＋雙排白框高窗＋深灰藍斜棚，與前五關完全不同！）"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    fx = cx + sx / 2 + .014
    out = [
        *wbox('pave', sx, sy, h, cx, cy, z + h / 2, .08),
        *wbox('trimDeep', sx + .04, sy + .04, .36, cx, cy, z + .18, .12),
        *wbox('trim', sx + .08, sy + .08, .052, cx, cy, z + h - .08, .04),
        *wbox('iron', sx + .12, sy + .12, .072, cx, cy, z + h + .036, .16),
    ]
    for sd in (-1, 1):
        wy = cy + sd * (sy * .24)
        out += wbox('trim', .08, .86, 1.04, fx - .01, wy, z + .96, .04)
        out += wbox('glass', .066, .72, .90, fx - .002, wy, z + .96, .04)
        out += wbox('trim', .076, .74, .024, fx + .004, wy, z + .96, .02)
        out += wbox('trim', .076, .024, .92, fx + .004, wy, z + .96, .02)
        # 鐵藝法式小陽台護欄
        out += wbox('iron', .14, .92, .026, fx + .07, wy, z + .48, .20)
        out += wbox('iron', .022, .92, .026, fx + .13, wy, z + .72, .20)
        for bi in range(5):
            by = wy - .38 + bi * .19
            out.append(post('iron', (fx + .13, by, z + .48), (fx + .13, by, z + .72), .009, .009, 6, k=2))
    s.out += out


def neighbor_olive_gallery(s, x0, x1, z0, z1, h=1.64):
    """2-6 右鄰居：暖橄欖磚街角花藝畫廊（拱形玻璃門窗＋陶橘瓦頂＋黃銅圓牌，與左灰岩聯排屋截然不同！）"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    fx = cx - sx / 2 - .014
    out = [
        *wbox('leaf', sx, sy, h, cx, cy, z + h / 2, .12),
        *wbox('woodDark', sx + .04, sy + .04, .34, cx, cy, z + .17, .14),
        *wbox('crisp', sx + .14, sy + .14, .10, cx, cy, z + h + .05, .14),
        *wbox('trim', .08, sy * .70, 1.02, fx - .01, cy, z + .88, .04),
        *wbox('glass', .066, sy * .60, .86, fx - .022, cy, z + .88, .04),
        *wbox('woodDark', .078, sy * .62, .024, fx - .026, cy, z + .88, .12),
        *wbox('woodDark', .078, .024, .88, fx - .026, cy, z + .88, .12),
    ]
    # 陶橘瓦斜棚＋前緣黃銅圓吊牌
    aw_w, aw_d, aw_h = sy * .84, .38, z + h * .88
    out.append(S.quad('ember', [(fx - .01, cy - aw_w / 2, aw_h + .07), (fx - .01, cy + aw_w / 2, aw_h + .07), (fx - aw_d, cy + aw_w / 2, aw_h - .12), (fx - aw_d, cy - aw_w / 2, aw_h - .12)], (-.42, 0, .90), .08))
    out.append(S.quad('crisp', [(fx - aw_d, cy - aw_w / 2, aw_h - .18), (fx - aw_d, cy + aw_w / 2, aw_h - .18), (fx - aw_d, cy + aw_w / 2, aw_h - .12), (fx - aw_d, cy - aw_w / 2, aw_h - .12)], (-1, 0, 0), .12))
    sy_s = cy - sy * .30
    out.append(post('iron', (fx, sy_s, z + 1.38), (fx - .36, sy_s, z + 1.38), .015, .013, 10, k=2))
    out += move(cyl_z('knob', .15, .026, 24, 0, 0, -.013, .05), np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]]), (fx - .24, sy_s, z + 1.21))
    out += move([S.dot('trim', (0, 0), .128, .003, 24, .0), S.dot('leafDark', (0, 0), .062, .007, 16, .06)], np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]]), (fx - .24, sy_s - .013, z + 1.21))
    out += move([S.dot('trim', (0, 0), .128, .003, 24, .0), S.dot('leafDark', (0, 0), .062, .007, 16, .06)], np.array([[-1., 0., 0.], [0., 0., 1.], [0., 1., 0.]]), (fx - .24, sy_s + .013, z + 1.21))
    s.out += out


def street_26(s):
    """2-6 週末早午餐玻璃屋對稱庭院街景：左右歐風戶外圓桌雙椅＋花壇草坪＋黃銅街燈＋腳踏車＋兩間不同歐風鄰屋"""
    z = -.009
    s.out.append(ground(s, 'road', [(-9.5, -6.5), (22.5, -6.5), (22.5, 15.5), (-9.5, 15.5)], z - .065))
    sw_x0, sw_x1, sw_z0, sw_z1 = -2.05, 15.05, -.55, 9.75
    s.out.append(ground(s, 'paveDeep', [(sw_x0, sw_z0), (sw_x1, sw_z0), (sw_x1, sw_z1), (sw_x0, sw_z1)], z - .006))
    inside = lambda x, y: s.inside((x, y)) > .20
    s.out += paving(s, (sw_x0 - s.W / 2) * T, (sw_x1 - s.W / 2) * T, (s.H / 2 - sw_z1) * T, (s.H / 2 - sw_z0) * T, z, a=.74, seed=26, skip=inside)

    curb_pts = [(sw_x0, sw_z0), (sw_x0, sw_z1), (sw_x1, sw_z1), (sw_x1, sw_z0)]
    s.out.append(strip(s, 'trimDeep', curb_pts, .12, z + .010, off=-.12)[0])
    c0, c1 = s.xy(sw_x0, sw_z1), s.xy(sw_x1, sw_z1)
    s.out.append(S.quad('trimDeep', [(c0[0], c0[1], z - .065), (c1[0], c1[1], z - .065), (c1[0], c1[1], z + .010), (c0[0], c0[1], z + .010)], (0, -1, 0), .35))

    s.out.append(ground(s, 'pave', [(-7.5, -5.0), (-2.85, -5.0), (-2.85, 9.75), (-7.5, 9.75)], z - .004, mix=.12))
    s.out.append(ground(s, 'pave', [(15.85, -5.0), (20.5, -5.0), (20.5, 9.75), (15.85, 9.75)], z - .004, mix=.12))
    neighbor_taupe_townhouse(s, -5.05, -3.00, .8, 6.2, h=1.68)
    neighbor_olive_gallery(s, 15.95, 18.00, .8, 6.0, h=1.64)

    # 後院香草白花樹籬（從 4 扇半圓拱窗看出去一片翠綠清新！）
    s.out.append(ground(s, 'paveDeep', [(-2.8, -4.6), (15.8, -4.6), (15.8, -.50), (-2.8, -.50)], z - .004))
    s.out.append(ground(s, 'grass', [(-2.6, -4.2), (15.6, -4.2), (15.6, -1.95), (-2.6, -1.95)], z + .004, mix=.12))
    bx0, by0 = s.xy(1.2, -1.05); bx1, _ = s.xy(11.8, -1.05)
    s.out += wbox('trim', bx1 - bx0, .40, .28, (bx0 + bx1) / 2, by0, z + .14, .06)
    s.out += wbox('knob', bx1 - bx0 + .04, .44, .040, (bx0 + bx1) / 2, by0, z + .29, .04)
    rng_g = np.random.default_rng(260)
    for i, bx in enumerate(np.linspace(1.5, 11.5, 24)):
        px, py = s.xy(float(bx), -1.05 + float(rng_g.uniform(-.09, .09)))
        br = float(rng_g.uniform(.14, .21))
        s.out.append(S.blob(('leafDark', 'leaf', 'leafB')[i % 3], (px, py, z + .34 + br * .75), (br * 1.15, br * .88, br * .90), 10, 5, low=-.4, mix=.06))
        if i % 3 == 1:
            s.out.append(S.dot('trim', (px, py - .03), .056, z + .58 + br * .45, 12, .0))
            s.out.append(S.dot('gold', (px, py - .03), .022, z + .584 + br * .45, 8, .0))

    # 左右對稱歐風露天圓桌雙椅（清晰點綴在玻璃屋兩側露臺！）
    s.put(cafe_bistro_set('cloth'), -1.25, 4.95, z, 12, 'out')
    s.put(cafe_bistro_set('petalA'), 14.25, 4.95, z, -12, 'out')
    # 對稱黃銅街燈、腳踏車、早午餐木架、唯一一盆盆栽（17 片弧形圓頭葉）
    s.put(grounded_street_lamp(1.58), -1.32, 7.05, z, 0, 'out')
    s.put(grounded_street_lamp(1.58), 14.32, 7.05, z, 0, 'out')
    s.put(grounded_street_lamp(1.58), -1.32, 1.35, z, 0, 'out')
    s.put(grounded_street_lamp(1.58), 14.32, 1.35, z, 0, 'out')
    s.put(S.bicycle('cloth'), 14.20, 2.75, z, -90, 'out')
    s.put(morning_easel(.56, .34), -1.02, 2.85, z, 18, 'out')
    s.put(rich_pot_plant(.86, seed=21), -.76, 7.45, z, 0, 'out')


def shop_2_6():
    """2-6 週末早午餐（13×8）：左右對稱玻璃屋＋中間前凸、白木框、霧灰藍、黃銅燈、整排半圓拱窗、大早午餐黑板！"""
    pts = [
        (-.03, -.03, 0),      # 0: back wall (13 wide, 4 grand semicircular arched windows!)
        (13.03, -.03, 0),     # 1: right tall wall (2 symmetrical arched windows!)
        (13.03, 7.00, 0),     # 2: right-front low corner
        (13.03, 8.03, 0),     # 3: front right wing
        (8.65, 8.03, 0),      # 4: right step forward
        (8.65, 8.16, 0),      # 5: symmetrical center projecting bay!
        (4.35, 8.16, 0),      # 6: left step back
        (4.35, 8.03, 0),      # 7: front left wing
        (-.03, 8.03, 0),      # 8: front-left low corner
        (-.03, 7.00, 0),      # 9: left tall wall (2 symmetrical arched windows!)
    ]
    s = Shop(
        '2-6',
        VENUE,
        MAP_26,
        pts,
        lambda x, z: np.full(np.shape(z), WALL_H),
        None,
        dict(plates=[[0, 5], [5, 7], [7, 7]], wash=None, washed=None),
        PAL_26,
    )
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    s.hall = HALL_26
    g = lambda i: s.seg[(i, 'line')]

    # ================= 後牆 g(0) — 整排 4 扇對稱白木半圓拱窗＋黃銅壁燈＋時鐘 =================
    p = g(0)
    arch_back = [Hole(s.u(p, x, -.03), 1.32, .56, 1.48, .44, (2, 1), 'trim') for x in (2.25, 5.10, 7.90, 10.75)]
    s.wall(p, low=None, high='wall', holes=arch_back, base=False)
    s.solid += lean_tiles(p, .48, 1.24, holes=arch_back, slot_a='tile', slot_b='tileB', seed=60)
    s.solid += hang(p, morning_clock(.118), s.u(p, 6.50, -.03), .92, d=.022)
    s.solid += hang(p, brass_sconce_pair(), s.u(p, 3.68, -.03), .86, d=.022)
    s.solid += hang(p, brass_sconce_pair(), s.u(p, 9.32, -.03), .86, d=.022)

    # ================= 左右對稱側牆 g(1) & g(9) — 各兩扇半圓拱窗＋大早午餐黑板＋黃銅燈＋圍裙！ =================
    for p_side, side_x, is_right in ((g(1), 13.03, True), (g(9), -.03, False)):
        hs = [Hole(s.u(p_side, side_x, z_c), 1.36, .56, 1.62, .46, (2, 2), 'trim') for z_c in (2.10, 5.20)]
        s.wall(p_side, low=('board', .44), high='wall', holes=hs, rail='trim', base=False)
        s.solid += lean_tiles(p_side, .46, 1.18, holes=hs, slot_a='tile', slot_b='tileB', seed=62 if is_right else 64)
        # 中間壁面（2.10..5.20 之間，z=3.65）放潔白木作框線＋黃銅雙臂燈＋對稱招牌物件！
        u_mid_lo = s.u(p_side, side_x, 3.12 if is_right else 4.18)
        u_mid_hi = s.u(p_side, side_x, 4.18 if is_right else 3.12)
        s.solid += hang(p_side, wall_wood_trim_strip(u_mid_lo, u_mid_hi, 1.22, .042, .028, slot='trim', edge='capDeep'), 0.0, 0.0)
        s.solid += hang(p_side, wall_wood_trim_strip(u_mid_lo, u_mid_hi, 1.80, .036, .024, slot='trim', edge='capDeep'), 0.0, 0.0)
        for vz in (3.16, 4.14):
            s.solid += hang(p_side, wall_batten(s.u(p_side, side_x, vz), 1.24, 1.78, slot='trim'), 0.0, 0.0)
        if is_right:
            s.solid += hang(p_side, brunch_board_sign(.70, .42), s.u(p_side, side_x, 3.65), 1.54, d=.022)
            s.solid += hang(p_side, takeout_cup_shelf(.68), s.u(p_side, side_x, 3.65), .96, d=.024)
            s.solid += hang(p_side, brass_sconce_pair(), s.u(p_side, side_x, 6.45), 1.26, d=.022)
            s.solid += hang(p_side, hanging_apron('cloth', 'trim', 'knob'), s.u(p_side, side_x, 6.45), 1.54, d=.016)
        else:
            s.solid += hang(p_side, poster_croissant_brunch(.60, .42), s.u(p_side, side_x, 3.65), 1.54, d=.022)
            s.solid += hang(p_side, S.slips(.60, 4, seed=26, slot='knob'), s.u(p_side, side_x, 3.65), .92, d=.024)
            s.solid += hang(p_side, brass_sconce_pair(), s.u(p_side, side_x, 6.45), 1.26, d=.022)
            s.solid += hang(p_side, hanging_apron('leaf', 'trim', 'knob'), s.u(p_side, side_x, 6.45), 1.54, d=.016)
            morning_sunbeam(s, p_side, hs[1].u, hs[1].w, hs[1].z0, 1.05, to=(2.40, .52))
        # 外側潔白霧灰藍條紋小遮陽棚（左右對稱，緊貼牆面！）
        p_ext = K.other_side([p_side])[0]
        s.out += hang(p_ext, connected_striped_awning(1.66, .36, .12, 7, ('cloth', 'trim')), p_side.L - hs[0].u, 2.02, d=.002)
        s.out += hang(p_ext, connected_striped_awning(1.66, .36, .12, 7, ('cloth', 'trim')), p_side.L - hs[1].u, 2.02, d=.002)

    # ================= 前排低矮開放外牆（中間前凸 bay，雙窗口全開！） =================
    for q in (g(2), g(3), g(4), g(5), g(6), g(7), g(8)):
        s.wall(q, None, base=False, outer='wall', tall=.26, coping='cap')
    s.clad([g(2), g(3), g(4), g(5), g(6), g(7), g(8)], .0, .25, 'brick', seed=26, slot='mortar')
    s.band([g(0), g(1), g(9)], 1.88, 'cap')
    eq = .080 / T
    s.put(corner_post(WALL_H + .038, .20), -.03 - eq, 7.00, 0.0)
    s.put(corner_post(WALL_H + .038, .20), 13.03 + eq, 7.00, 0.0)

    # ================= 對稱中隔玻璃屋黃銅矮柱 (5,3)#、(7,3)#、(6,7)#（齊檯高、對稱優雅、絕不擋視線！） =================
    s.put(conservatory_divider_pillar(.54, .44), 5.50, 3.50, 0.0, 0)
    s.put(conservatory_divider_pillar(.54, .44), 7.50, 3.50, 0.0, 0)
    s.put(conservatory_divider_pillar(.54, .44), 6.50, 7.45, 0.0, 0)

    # ================= 工作檯與混搭櫃門（100% 符合 MAP_26，避開所有 G 與 T！） =================
    def bench_brunch(x0, z0, x1, z1, wall='', face='', r=.04):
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
        add_shaker_doors(s, doors, panel='cabDoor', frame='cab', metal='knob')
        if wall:
            ss_counter_details(s, x0, z0, x1, z1, wall=wall)

    # 後排 row 0：#6=1GGG2=4=5# — (4..6, 0)GGG 留空給煎台！
    bench_brunch(1, 0, 4, 1, 't', '', r=.04)
    bench_brunch(7, 0, 12, 1, 't', '', r=.04)
    for col, kind in [(1, 'single_oak'), (2, 'drawers_cream'), (3, 'double_cream'), (7, 'double_cream'), (8, 'open_plates'), (9, 'drawers_oak'), (10, 'open_bags'), (11, 'single_cream')]:
        cx, cy = s.xy(col + .5, 1.0 - .034 / T)
        part = {'single_oak': shaker_door_part(.62, .29, 'woodPale', 'cab', 'knob'),
                'single_cream': shaker_door_part(.62, .29, 'cabDoor', 'woodPale', 'knob'),
                'drawers_cream': drawer_bank_part(.62, .29, 'cabDoor', 'woodPale', 'knob'),
                'drawers_oak': drawer_bank_part(.62, .29, 'woodPale', 'cab', 'knob'),
                'double_cream': double_door_part(.62, .29, 'cabDoor', 'cab', 'knob'),
                'open_plates': open_shelf_part(.62, .29, 'plates'),
                'open_bags': open_shelf_part(.62, .29, 'bags')}[kind]
        s.solid += move(part, turn(0.0), (cx, cy, 0))

    # 左排 (0, 1..3) 與 (0, 4..7)
    bench_brunch(0, 1, 1, 3, 'l', 'r', r=.04)
    bench_brunch(0, 4, 1, 7, 'l', 'r', r=.04)
    # 右排 (12, 1..2) 與 (12, 4..7) — (12,2)T 垃圾桶留空！
    bench_brunch(12, 1, 13, 2, 'r', 'l', r=.04)
    bench_brunch(12, 4, 13, 7, 'r', 'l', r=.04)

    # 中間隔牆檯：row 3 左右兩座 (2..4, 3)== 與 (9..11, 3)==（(4,3)G、(8,3)G 煎台留空！）
    bench_brunch(2, 3, 4, 4, '', 'tb', r=.04)
    bench_brunch(9, 3, 11, 4, '', 'tb', r=.04)
    for mx in (3.0, 10.0):
        p0, p1 = s.xy(mx, 3.94), s.xy(mx, 3.06)
        s.solid.append(S.quad('topDeep', [(p0[0] - .005, p0[1], TOP + .0022), (p0[0] + .005, p0[1], TOP + .0022), (p1[0] + .005, p1[1], TOP + .0022), (p1[0] - .005, p1[1], TOP + .0022)], (0, 0, 1), .18))
    # (6,6)= 中央分隔備餐檯
    bench_brunch(6, 6, 7, 7, '', 'lr', r=.04)

    # 前排對稱雙窗口出餐檯：#=PP=D#D=PP=# — (1..6, 7) 與 (7..12, 7)
    for xa, xb in ((1.0, 6.0), (7.0, 12.0)):
        O_f = s.counter([(xa, 7.0, .04), (xb, 7.0, .04), (xb, 8.02, 0), (xa, 8.02, 0)], doors=(), top='woodPale', body='wain', front='cabDoor')
        wood_plank_top(s, xa, 7.0, xb, 7.96, n_planks=5, seed=int(26 + xa), slots=('woodPale', 'rope', 'woodPale', 'wood'))
        add_shaker_doors(s, [(x + .5, 7.0 + .034 / T, 180, .60) for x in range(int(xa), int(xb))], panel='cabDoor', frame='wain', metal='knob')
        s.solid += K.slats(O_f, .064, TOP - .062, .036, pitch=.145, slot='wain', gap=.010)
    for col in (2, 3, 9, 10):
        s.put(pickup_mat_flush(.58), col + .5, 8.00, 0.0, 0)

    # ================= 四個角落明亮地坪＋棧板（無深棕破洞！） =================
    def deck_b(x0, z0, x1, z1):
        p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
        cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
        out = wbox('woodDark', sx, sy, .012, cx, cy, .006, .16)
        sw = (sy - .03) / 4
        for i in range(4):
            yy = cy - (sy - .03) / 2 + (i + .5) * sw
            out += wbox('woodPale' if i % 2 == 0 else 'trim', sx - .02, sw - .014, .016, cx, yy, .020, .05)
        return out

    s.solid += deck_b(.08, .08, .88, .88)
    s.put(steel_oil_can(.25), .32, .34, .028, 12)
    s.put(kraft_bag_bundle(.24, .16, .20), .66, .48, .028, -14)
    s.solid += deck_b(12.12, .08, 12.92, .88)
    s.put(shop_broom(.86, 6), 12.58, .38, .028, -135)
    s.put(dustpan(.20), 12.66, .66, .028, -28)
    s.put(kraft_bag_bundle(.24, .16, .18), .48, 7.46, .002, 16)
    s.put(kraft_bag_bundle(.24, .16, .18), 12.48, 7.46, .002, -16)

    # 優雅雙層黃銅＆霧藍點狀拼花（無分隔線、無區框！）
    zd, dr = .0016, .046
    for c in range(2, 12):
        for r in range(2, 6):
            if r == 3 and c in (2, 3, 4, 5, 7, 8, 9, 10):
                continue
            cx, cy = s.xy(c, r)
            col = 'knob' if (c + r) % 2 == 0 else 'cloth'
            s.solid.append(S.quad(col, [(cx, cy - dr, zd), (cx + dr, cy, zd), (cx, cy + dr, zd), (cx - dr, cy, zd)], (0, 0, 1), .06))
            s.solid.append(S.quad('trim', [(cx, cy - dr * .36, zd + .0006), (cx + dr * .36, cy, zd + .0006), (cx, cy + dr * .36, zd + .0006), (cx - dr * .36, cy, zd + .0006)], (0, 0, 1), .02))

    street_26(s)
    mask = ['k' * 13 for _ in range(8)]
    s.tiled(mask, kitchen='floor_kitchen', dining_='floor_kitchen')
    return s


REGISTRY['2-6'] = (shop_2_6, True)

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
