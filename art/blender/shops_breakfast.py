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
