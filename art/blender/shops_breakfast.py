"""早安早餐店（Breakfast Shop, theme 4: 2-1 ~ 2-6）獨立店面建模腳本。

目前實作：
- 2-1 鐵門拉開（10×7，單畫面，客人站在店外前方出餐口 P）：
  奶油黃牆、白磁磚、不鏽鋼檯面、左右對角斜切前角、拉到一半的鐵捲門（主視覺放在左牆寬開口，
  667×325 與 844×390 都完整可見）、早晨斜陽光束、剛開門清爽感。
  輕量版目標：<= 9,000 三角形、gzip <= 45 KB。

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
from shops_3 import ends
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

# 奶油黃牆、白磁磚、不鏽鋼、溫暖晨光木色（中性溫潤、不粉，對比飽滿清楚）
# 僅使用 shops.py 既有的 SLOTS（不新增 slot 名稱）
PAL_21 = dict(
    wall='#eed18a',         # 溫潤奶油黃牆面（buttercream yellow，棚光下依舊飽滿溫暖）
    wallDeep='#cfad68',
    wain='#dfb97c',         # 暖蜂蜜木腰牆
    wainB='#e9ca96',
    wainDeep='#ae844c',
    trim='#fbf7ee',         # 清爽奶白框線
    trimDeep='#d8cfbc',
    reveal='#efe6d2',
    cap='#758c94',          # 霧灰藍鋼框收邊（穩重清楚）
    capDeep='#52666d',
    tile='#faf8f2',         # 潔白磁磚
    tileB='#ebe8dd',
    grout='#c4beb0',        # 清楚但柔和的磚縫
    brick='#c4825c',        # 巷弄暖磚牆（窗外遠景）
    brickB='#b3724e',
    brickDeep='#8a563b',
    mortar='#e2d2b8',
    kick='#4f5456',
    cab='#ebd9a8',          # 奶油黃烤漆廚櫃
    cabDeep='#c3af79',
    cabDoor='#faf4e4',      # 奶白櫃門
    top='#cbd2d4',          # 不鏽鋼工作檯面（後排、左右排）
    topDeep='#95a0a3',
    wood='#bf9160',         # 暖木前檯／層架
    woodDark='#835f3c',
    woodPale='#e2c290',     # 淺暖橡木（前出餐檯面）
    knob='#c8a150',
    glass='#d2e6e8',
    glassDeep='#aecad0',
    shine='#fff7d2',        # 暖晨光玻璃高光
    metal='#cad3d6',        # 拉絲不鏽鋼／鐵捲門亮肋
    metalDark='#6e8289',    # 鐵捲門暗肋／軌道（手機大小也一眼分辨波紋）
    iron='#485256',         # 門軌暗縫／掛鉤
    lamp='#d49244',         # 晨曦琥珀燈罩
    lampDeep='#9e6526',
    bulb='#ffdf7a',         # 早晨斜陽暖金光斑
    gold='#eab444',         # 旭日金黃／吐司金
    crisp='#c27d36',        # 烤吐司邊焦糖色
    ember='#d86e37',        # 陶橘點綴
    cloth='#c7713e',        # 陶橘條紋／取餐墊（溫和不粉）
    red='#c6533e',          # 溫和紅點綴（絕不用可樂商標）
    petalA='#eab882',       # 暖杏點綴
    petalB='#f8e094',       # 柔暖晨黃
    petalC='#d37a4c',
    water='#84a7b2',        # 隔壁鐵捲門藍灰
    waterDeep='#5e7f8a',
    foam='#f5f2e6',
    slate='#3f4c51',        # 深石板黑板灰
    chalk='#faf6ea',        # 粉筆白
    rope='#d4b888',         # 牛皮紙袋／麻繩
    pot='#c47852',          # 素陶花盆（全店唯一一盆）
    potDeep='#905336',
    leaf='#6d9856',
    leafDark='#466a38',
    leafB='#8eb270',
    pave='#ccc2b2',         # 早晨陽光人行道石板
    paveB='#beb3a2',
    paveDeep='#9b9182',
    road='#7b8288',         # 柏油馬路
    roadDeep='#636a70',
    line='#f4efe2',         # 斑馬線／標線
    grass='#8ca86c',
    grassDeep='#67824b',
)

# 地板：連續溫潤奶油白與淺暖米格磚（無分隔線、無框線！明暗略拉開讓早晨斜陽更明顯）
HALL_21 = dict(
    tileA='#f4efe0',
    tileB='#e3d9c2',
    grout='#c9bfa8',
)

WALL_H = 2.08


# ------------------------------------------------------------------ compact geometry helpers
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


def lay_on_wall(parts):
    """standing upright (z up, front -y) -> flat-drawn on a wall (y up, front +z into room)"""
    R = np.array([[1., 0., 0.], [0., 0., 1.], [0., -1., 0.]])
    return move(parts, R, (0, 0, 0))


def lean_tiles(prim, z0, z1, holes=(), slot_a='tile', slot_b='tileB', grout='grout',
               pitch_u=.34, pitch_z=.17, shift=.5, seed=1):
    """極輕量但清晰的錯縫白磁磚 backsplash：LIGHT 模式下以較寬磚距 + 淺磚縫維持質感且大幅省三角形"""
    out = []
    us = prim.steps(1.4)
    out += K.sheet(prim, us, z0, z1, grout, holes, d=.0015, bend=False)
    if not LIGHT[0]:
        # 精細版保留真實立體錯縫磁磚
        out += K.tiles(prim, z0, z1, 'subway', holes, seed=seed)
        return out
    rng = np.random.default_rng(seed)
    rows = max(int(round((z1 - z0) / pitch_z)), 1)
    h = (z1 - z0) / rows
    m = max(int(round(prim.L / pitch_u)), 1)
    w = prim.L / m
    gap = .012
    lift = .006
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


# ------------------------------------------------------------------ hero prop: 拉到一半的鐵捲門（完全封住牆厚，絕無破面／背面露出！）
def rolling_shutter_half(w=2.02, z0=.56, z1=1.74, open_to=1.16):
    """flat-on-wall HERO PROP（origin 在牆面水平中心、y=0 對應地面）：
    台式早餐店剛開門的半開鐵捲門！含完整 TH=0.16 牆厚窗台／側框／上過樑封口（消除細版背面穿幫）、
    上方捲門箱、兩側 U 型鋼軌、橫向波紋鐵捲門片、加厚底桿、手拉凹槽與中央黃銅鎖孔蓋"""
    out = []
    # 完整封閉牆厚 TH=0.16 的不鏽鋼窗台、左右門框與上框（z 範圍 0.008.. -TH-0.012）
    cz_mid = -TH / 2
    # 窗台底板（頂面 z0、朝上法線 +y）
    out.append(S.quad('metal', [(-w / 2 - .03, z0, -TH - .01), (w / 2 + .03, z0, -TH - .01), (w / 2 + .03, z0, .035), (-w / 2 - .03, z0, .035)], (0, 1, 0), .05))
    out += fbox('metal', w + .14, .032, TH + .055, 0, z0 - .014, cz_mid + .012, .08)
    # 左右封口門框（面朝洞口內側，徹底擋住空心牆夾層）
    for sx in (-1, 1):
        jx = sx * (w / 2 + .004)
        out.append(S.quad('capDeep', [(jx, z0, .012 if sx < 0 else -TH - .004), (jx, z0, -TH - .004 if sx < 0 else .012), (jx, z1, -TH - .004 if sx < 0 else .012), (jx, z1, .012 if sx < 0 else -TH - .004)], (-sx, 0, 0), .18))
    # 頂部過樑底面
    out.append(S.quad('capDeep', [(-w / 2, z1, .012), (w / 2, z1, .012), (w / 2, z1, -TH - .004), (-w / 2, z1, -TH - .004)], (0, -1, 0), .20))

    # 上方鐵捲門箱（略凸入室內與室外，厚實圓潤搪膠感）
    box_h, box_d = .23, .22
    out += fbox('metal', w + .16, box_h, box_d, 0, z1 + box_h / 2 - .01, .005, .08)
    out += fbox('capDeep', w + .18, .034, box_d + .02, 0, z1 - .002, .005, .14)
    out += fbox('cloth', w + .12, .032, .016, 0, z1 + box_h - .055, .118, .05)  # 暖陶橘清晨識別細條
    for sx in (-1, 1):
        out += fbox('iron', .048, box_h + .02, box_d + .024, sx * (w / 2 + .070), z1 + box_h / 2 - .01, .005, .18)

    # 兩側垂直鋼製 U 型軌道
    track_h = z1 - z0
    for sx in (-1, 1):
        tx = sx * (w / 2 + .022)
        out += fbox('metalDark', .052, track_h, .076, tx, z0 + track_h / 2, .016, .12)
        out += fbox('iron', .018, track_h - .02, .026, sx * (w / 2 - .002), z0 + track_h / 2, .008, .20)

    # 半開波紋鐵捲門片（從 z1 垂降到 open_to，交替亮銀／霧藍灰，手機大小超清楚！）
    sh_h = z1 - open_to
    n_slats = Q(12, 8)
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

    # 加厚底桿 T-bar、手拉握把凹槽與中央黃銅鎖孔蓋
    bar_h = .056
    out += fbox('capDeep', w + .01, bar_h, .112, 0, open_to + bar_h / 2 - .006, -.056, .16)
    out += fbox('metal', w + .004, .018, .120, 0, open_to + bar_h - .010, -.056, .04)
    for hx in (-w * .28, w * .28):
        out += fbox('iron', .130, .024, .020, hx, open_to + .022, .004, .26)
    out += fbox('gold', .076, .040, .024, 0, open_to + .026, .004, .04)
    out += fbox('iron', .016, .020, .028, 0, open_to + .024, .008, .28)
    return out


def shutter_pull_hook(h=1.18):
    """standing（origin 在地面）：靠牆放置的鐵捲門拉桿鉤棍"""
    out = [
        post('metalDark', (0, 0, 0), (.02, .04, h), .012, .010, Q(8, 5), k=2, mix=.12),
        post('cloth', (0, 0, 0), (.004, .008, .20), .016, .016, Q(8, 5), k=2, mix=.06),
        post('metal', (.02, .04, h), (.02, -.035, h + .03), .010, .008, Q(6, 4), k=2, mix=.04),
        post('metal', (.02, -.035, h + .03), (.02, -.060, h - .025), .008, .007, Q(6, 4), k=2, mix=.06),
    ]
    return out


def rolled_shutter_valence(w=1.40):
    """standing（origin 在低矮牆緣／外牆上方）：收起的鐵捲門箱飾蓋（呼應「已拉開」的前門面語彙）"""
    return [
        *wbox('metal', w, .15, .14, 0, 0, .07, .08),
        *wbox('capDeep', w + .03, .17, .026, 0, 0, .013, .14),
        *wbox('iron', .036, .17, .16, -w / 2, 0, .07, .18),
        *wbox('iron', .036, .17, .16, w / 2, 0, .07, .18),
    ]


# ------------------------------------------------------------------ pure-graphic breakfast signage & wall storytelling (ZERO text, ZERO food-lookalike props!)
def breakfast_menu_slate(w=.70, h=.46):
    """flat: 純圖形早餐菜單黑板（吐司、荷包蛋、蘿蔔糕方塊 + 粉筆線，絕無文字）"""
    out = S.framed(w, h, .022, .026, slot='wood', face='slate', mix=.08)
    z = .018
    # 頂部太陽飾條
    out.append(S.dot('gold', (-w * .29, h * .28), .030, z + .002, Q(10, 6), .0))
    out.append(S.line('bulb', [(-w * .17, h * .28), (w * .31, h * .28)], .022, z + .002, .0))
    # 第一列：金黃吐司圖示
    out.append(S.quad('gold', [(-w * .34, .01, z + .002), (-w * .24, .01, z + .002), (-w * .24, .10, z + .002), (-w * .34, .10, z + .002)], (0, 0, 1), .04))
    out.append(S.line('crisp', [(-w * .34, .10), (-w * .24, .10)], .014, z + .003, .08))
    out.append(S.line('chalk', [(-w * .17, .055), (w * .27, .055)], .016, z + .002, .04))
    # 第二列：荷包蛋圖示
    out.append(S.dot('chalk', (-w * .29, -.055), .040, z + .002, Q(10, 6), .0))
    out.append(S.dot('gold', (-w * .29, -.055), .019, z + .004, Q(8, 5), .0))
    out.append(S.line('chalk', [(-w * .17, -.055), (w * .22, -.055)], .016, z + .002, .04))
    # 第三列：蘿蔔糕方塊圖示
    out.append(S.quad('petalA', [(-w * .33, -.19, z + .002), (-w * .25, -.19, z + .002), (-w * .25, -.12, z + .002), (-w * .33, -.12, z + .002)], (0, 0, 1), .06))
    out.append(S.line('chalk', [(-w * .17, -.155), (w * .26, -.155)], .016, z + .002, .04))
    return out


def sunrise_emblem_sign(w=.48, h=.34):
    """flat: 純圖形「早安晨陽」木框招牌（半圓旭日＋煎鍋幾何剪影，絕無店名文字與既有品牌造型）"""
    out = S.framed(w, h, .020, .024, slot='woodDark', face='trim', mix=.04)
    z = .018
    # 半圓朝陽
    n = Q(14, 8)
    ang = np.linspace(0, math.pi, n)
    pts = [(-w * .28, -.03, z + .002)] + [(float(math.cos(a) * .12), float(-.03 + math.sin(a) * .12), z + .002) for a in ang]
    out.append(cap('gold', pts, (0, 0, 1), .02))
    # 晨光短線（3 道，幾何簡潔）
    for a in (math.pi * .25, math.pi * .5, math.pi * .75):
        out.append(S.line('ember', [(math.cos(a) * .145, -.03 + math.sin(a) * .145), (math.cos(a) * .185, -.03 + math.sin(a) * .185)], .012, z + .003, .0))
    # 暖色煎台水平底座線
    out.append(S.line('capDeep', [(-w * .34, -.045), (w * .34, -.045)], .020, z + .003, .06))
    out.append(S.line('cloth', [(-w * .26, -.095), (w * .26, -.095)], .014, z + .003, .04))
    return out


def steel_bag_shelf(w=.78):
    """flat: 不鏽鋼壁架＋整齊折好的素面牛皮紙袋疊＆不鏽鋼調味罐（絕非可拿取食材！）"""
    out = fbox('metal', w, .026, .16, 0, 0, .08, .08)
    for bx in (-w * .36, w * .36):
        out += fbox('metalDark', .022, .10, .12, bx, -.060, .06, .14)
    # 折平的素牛皮紙袋疊（用 rope / woodPale 素色）
    out += fbox('rope', .22, .13, .11, -w * .22, .078, .078, .08)
    out += fbox('woodDark', .224, .016, .112, -w * .22, .120, .078, .12)
    # 兩支素色不鏽鋼／陶色調味瓶（油、醬油）
    out += move(lay_on_wall(S.bottle('metalDark', .15, .022)), np.eye(3), (w * .14, .013, .08))
    out += move(lay_on_wall(S.bottle('woodDark', .13, .021)), np.eye(3), (w * .26, .013, .08))
    out += move(lay_on_wall(S.jar(.030, .062, slot='metal', lid='iron')), np.eye(3), (w * .37, .013, .08))
    return out


def takeout_cup_shelf(w=.66):
    """flat: 暖木壁架＋倒扣外帶紙杯／杯蓋疊＆小擦拭毛巾（絕非可拿食材）"""
    out = fbox('wood', w, .028, .15, 0, 0, .075, .08)
    for bx in (-w * .35, w * .35):
        out += fbox('capDeep', .022, .09, .11, bx, -.056, .055, .14)
    # 素白外帶紙杯疊（高、中兩疊）
    for dx, hh in ((-.16, .17), (-.04, .12)):
        out += [
            S.lathe('trim', [(0, .013 + hh), (.032, .013 + hh), (.036, .013), (0, .013)], Q(10, 6), (dx, .075, 0), mix=.06),
        ] if False else move(lay_on_wall([
            S.lathe('trim', [(0, hh), (.032, hh), (.036, 0), (0, 0)], Q(10, 6), mix=.06),
            S.lathe('cloth', [(.035, hh * .45), (.036, hh * .25)], Q(10, 6), mix=.04),
        ]), np.eye(3), (dx, .014, .075))
    # 素面牛皮紙杯蓋盒＋陶橘擦拭布
    out += fbox('rope', .16, .075, .10, .14, .052, .075, .08)
    out += fbox('cloth', .11, .024, .09, .26, .026, .075, .06)
    return out


def kraft_bag_bundle(w=.24, d=.16, h=.22):
    """standing: 剛進貨拆開的牛皮紙袋捆（繫深棕細繩，明顯不是食材箱）"""
    return [
        *wbox('rope', w, d, h, 0, 0, h / 2, .08),
        *wbox('woodPale', w - .02, d - .02, .018, 0, 0, h + .009, .04),
        *wbox('woodDark', w + .010, .016, h + .014, 0, 0, h / 2, .12),
        *wbox('woodDark', .016, d + .010, h + .014, 0, 0, h / 2, .12),
    ]


def steel_oil_can(h=.24):
    """standing: 廚房角落備用的不鏽鋼油桶（加粗圓角提把）"""
    return [
        *wbox('metal', .19, .14, h, 0, 0, h / 2, .08),
        *wbox('metalDark', .06, .06, .028, .04, 0, h + .014, .10),
        *wbox('iron', .09, .018, .040, -.03, 0, h + .020, .14),
    ]


def morning_clock(r=.118):
    """flat-on-wall: 灰藍框圓掛鐘，指針停在早上 7:15（剛拉開鐵門！直接建在牆面 xy 平面 +z 朝前，絕不吃進磁磚！）"""
    out = [
        S.dot('capDeep', (0, 0), r, .016, Q(18, 10), .08),
        S.dot('trim', (0, 0), r - .018, .022, Q(16, 10), .0),
        *[S.line('slate', [(math.cos(a) * (r * .62), math.sin(a) * (r * .62)), (math.cos(a) * (r * .78), math.sin(a) * (r * .78))], .010, .025, .0) for a in (0, math.pi / 2, math.pi, 1.5 * math.pi)],
        # 7:15 AM
        S.line('iron', [(0, 0), (-r * .26, -r * .42)], .014, .028, .0),
        S.line('cloth', [(0, 0), (r * .60, 0)], .011, .030, .0),
        S.dot('gold', (0, 0), .017, .032, Q(8, 5), .0),
    ]
    return out


def morning_easel(h=.54, w=.33):
    """standing: 店門口人行道的摺疊木黑板（純旭日吐司圖案，零文字！）"""
    f = S.framed(w, h, .018, .024, slot='wood', face='slate', mix=.06)
    z = .016
    f += [
        cap('gold', [(-.085, .04, z), (.085, .04, z), (.060, .11, z), (0, .145, z), (-.060, .11, z)], (0, 0, 1), .02),
        S.line('chalk', [(-.095, .025), (.095, .025)], .014, z + .001, .0),
        S.dot('chalk', (-.065, -.065), .036, z + .001, Q(9, 6), .0),
        S.dot('gold', (-.065, -.065), .017, z + .002, Q(7, 5), .0),
        S.line('chalk', [(-.005, -.065), (.095, -.065)], .014, z + .001, .04),
        S.line('chalk', [(-.095, -.155), (.085, -.155)], .012, z + .001, .06),
    ]
    a = math.radians(14)
    ca, sa = math.cos(-a), math.sin(-a)
    Rx_f = np.array([[1., 0., 0.], [0., ca, -sa], [0., sa, ca]])
    ca2, sa2 = math.cos(a), math.sin(a)
    Rx_b = np.array([[1., 0., 0.], [0., ca2, -sa2], [0., sa2, ca2]])
    # stand upright front facing -y
    Rf = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    return (
        move(f, Rx_f @ Rf, (0, -.065, h / 2))
        + move(wbox('wood', w, .016, h, 0, 0, 0, .10), Rx_b, (0, .065, h / 2))
        + wbox('wood', w * .92, .055, .022, 0, 0, h * .98, .08)
    )


def pickup_mat_flush(w=.58):
    """standing（origin 在前排櫃檯外緣地面）：貼平於出餐口 P 檯面的陶橘取餐墊＋極薄內收條紋裙邊（絕不凸出擋住客人！）"""
    out = []
    # 檯面上的取餐墊（z = TOP + 0.004，低調清楚指出哪兩格是出餐口 P）
    out += wbox('cloth', w, .44, .008, 0, .34, TOP + .004, .04)
    out += wbox('trim', w - .06, .38, .009, 0, .34, TOP + .0055, .02)
    out += wbox('gold', w - .16, .045, .010, 0, .19, TOP + .0065, .02)
    # 貼齊櫃檯前緣（y = -0.006）的極薄雙色條紋標記，不向外凸出！
    n = 5
    for i in range(n):
        c = 'cloth' if i % 2 == 0 else 'trim'
        x0 = -w / 2 + w * i / n
        x1 = -w / 2 + w * (i + 1) / n
        out.append(S.quad(c, [(x0, -.006, TOP - .078), (x1, -.006, TOP - .078), (x1, -.006, TOP - .008), (x0, -.006, TOP - .008)], (0, -1, 0), .06))
    return out


# ------------------------------------------------------------------ custom diagonal morning sunbeams (早晨斜陽)
def morning_sunbeam(s, p, u, w, z0, z1, to=(.85, -.38)):
    """從開口灑進室內地板的柔和斜射晨光（放在 _glass 節點、兩層柔光讓早晨斜陽清晰溫暖！）"""
    t, n = p.dirs(np.array(u))
    o = p.at(np.array(u), 0.)
    a, b = -w / 2 + .04, w / 2 - .04
    # 地板上斜射的金色光帶 + 內層亮光（完全不擋角色與食物）
    for scale, z_off, sl in ((1.0, .0030, 'bulb'), (.78, .0034, 'gold'), (.52, .0038, 'shine')):
        lo, hi = z0, z0 + (z1 - z0) * scale
        q = [(a, lo), (b, lo), (b, hi), (a, hi)]
        s.glass.append(S.quad(sl, [(*(o + t[:2] * (x + y * to[1]) + n[:2] * (y * to[0])), z_off) for x, y in q], (0, 0, 1), .0))


def corner_post(h=WALL_H + .038, w=.185):
    """與 WALL_H 精準齊平的霧灰藍轉角鋼柱（不凸出牆頂！）"""
    return [
        *wbox('cap', w, w, h, 0, 0, h / 2, .10),
        *wbox('capDeep', w + .035, w + .035, .055, 0, 0, h - .020, .14),
    ]


# ------------------------------------------------------------------ breakfast shopfront exterior (neighbor closed-shutter shops + morning street!)
def neighbor_closed_shop(s, x0, x1, z0, z1, h=1.55, wall_slot='wallDeep', shut_slot='water', yaw_dir='right'):
    """隔壁還沒開門的拉下鐵捲門小店：強烈襯托本店「2-1 鐵門拉開」的故事感！"""
    p0, p1 = s.xy(x0, z1), s.xy(x1, z0)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    sx, sy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
    z = -.009
    out = []
    out += wbox(wall_slot, sx, sy, h, cx, cy, z + h / 2, .12)
    out += wbox('capDeep', sx + .08, sy + .08, .08, cx, cy, z + h + .04, .16)
    # 關緊的鐵捲門面＋捲門箱＋小雨遮（面向街道，強化「隔壁還沒開門」）
    sign = 1 if yaw_dir == 'right' else -1
    fx = cx + sign * (sx / 2 + .014)
    n_dir = (sign, 0, 0)
    out += wbox('metalDark', .04, sy * .78, h * .76, fx, cy, z + h * .38, .16)
    # 隔壁小店的頂部捲門箱與小雨遮
    out += wbox('capDeep', .14, sy * .84, .16, fx + sign * .04, cy, z + h * .78, .14)
    out += wbox(shut_slot, .28, sy * .88, .04, fx + sign * .11, cy, z + h * .88, .10)
    for i in range(6):
        yy = z + .10 + i * (h * .105)
        ys = (cy - sy * .37, cy + sy * .37) if sign > 0 else (cy + sy * .37, cy - sy * .37)
        out.append(S.quad(shut_slot if i % 2 == 0 else 'metal', [(fx + sign * .026, ys[0], yy), (fx + sign * .026, ys[1], yy), (fx + sign * .026, ys[1], yy + .055), (fx + sign * .026, ys[0], yy + .055)], n_dir, .10))
    # 小店門前台階
    out += wbox('paveDeep', .22, sy * .84, .05, fx + sign * .11, cy, z + .025, .14)
    s.out += out


def street_21(s):
    """清晨巷口街景（10×7）：寬敞明亮人行道（客人排隊區全淨空）、柏油馬路與斑馬線、
    左右隔壁拉下鐵門的小店（外觀高低顏色不同！）、後方晨光磚牆與多層次樹籬景色、路燈、單車、木長椅與折疊黑板"""
    z = -.009
    s.out.append(ground(s, 'road', [(-8.5, -6.5), (18.5, -6.5), (18.5, 14.5), (-8.5, 14.5)], z - .065))

    # 寬敞淺石板人行道（前排客人站立區 z = 7.0..8.6 完全清空！）
    sw_x0, sw_x1, sw_z0, sw_z1 = -1.65, 11.75, -.55, 8.75
    s.out.append(ground(s, 'paveDeep', [(sw_x0, sw_z0), (sw_x1, sw_z0), (sw_x1, sw_z1), (sw_x0, sw_z1)], z - .006))
    inside = lambda x, y: s.inside((x, y)) > .20
    s.out += paving(s, (sw_x0 - s.W / 2) * T, (sw_x1 - s.W / 2) * T, (s.H / 2 - sw_z1) * T, (s.H / 2 - sw_z0) * T, z, a=.86, seed=21, skip=inside)

    curb_pts = [(sw_x0, sw_z0), (sw_x0, sw_z1), (sw_x1, sw_z1), (sw_x1, sw_z0)]
    s.out.append(strip(s, 'trimDeep', curb_pts, .12, z + .010, off=-.12)[0])
    c0, c1 = s.xy(sw_x0, sw_z1), s.xy(sw_x1, sw_z1)
    s.out.append(S.quad('trimDeep', [(c0[0], c0[1], z - .065), (c1[0], c1[1], z - .065), (c1[0], c1[1], z + .010), (c0[0], c0[1], z + .010)], (0, -1, 0), .35))

    # 馬路斑馬線（前方偏遠與左側邊緣，增添台灣清晨巷口氛圍）
    for i in range(5):
        x, y = s.xy(.4 + i * 2.25, 9.45)
        s.out.append(S.quad('line', [(x - .52, y - .075, z - .061), (x + .52, y - .075, z - .061), (x + .52, y + .075, z - .061), (x - .52, y + .075, z - .061)], (0, 0, 1), .0))
    for i in range(5):
        x, y = s.xy(-2.15, 4.3 + i * .72)
        s.out.append(S.quad('line', [(x - .30, y - .12, z - .061), (x + .30, y - .12, z - .061), (x + .30, y + .12, z - .061), (x - .30, y + .12, z - .061)], (0, 0, 1), .0))

    # 對面騎樓石階邊緣
    s.out.append(ground(s, 'pave', [(-6.5, 10.1), (16.5, 10.1), (16.5, 14.0), (-6.5, 14.0)], z - .004, mix=.12))
    # 左／右巷道對面隔壁還沒拉開鐵門的小店（高度、色系不對稱！）
    s.out.append(ground(s, 'pave', [(-6.8, -5.0), (-2.55, -5.0), (-2.55, 8.75), (-6.8, 8.75)], z - .004, mix=.12))
    s.out.append(ground(s, 'pave', [(12.60, -5.0), (17.0, -5.0), (17.0, 8.75), (12.60, 8.75)], z - .004, mix=.12))
    neighbor_closed_shop(s, -4.6, -2.65, 1.0, 5.5, h=1.52, wall_slot='wallDeep', shut_slot='water', yaw_dir='right')
    neighbor_closed_shop(s, 12.75, 14.65, .8, 4.8, h=1.34, wall_slot='mortar', shut_slot='cap', yaw_dir='left')

    # 後巷暖磚圍牆＋多層次晨光灌木與樹籬（從後窗望出去豐富不單調！）
    s.out.append(ground(s, 'paveDeep', [(-2.6, -4.6), (12.6, -4.6), (12.6, -.50), (-2.6, -.50)], z - .004))
    ba0, ba1 = s.xy(-2.2, -1.95), s.xy(12.2, -1.95)
    s.out += wbox('brick', abs(ba1[0] - ba0[0]), .20, 1.02, (ba0[0] + ba1[0]) / 2, ba0[1], z + .51, .14)
    s.out += wbox('mortar', abs(ba1[0] - ba0[0]) + .06, .26, .06, (ba0[0] + ba1[0]) / 2, ba0[1], z + 1.05, .10)
    # 窗外綠地＋木格柵＋多層圓潤灌木（含細緻葉叢層次與柔白小花點綴）
    s.out.append(ground(s, 'grass', [(-2.4, -4.2), (12.4, -4.2), (12.4, -2.05), (-2.4, -2.05)], z + .004, mix=.12))
    for bx, bz, br, sl in ((3.55, -1.16, .28, 'leafDark'), (4.05, -1.24, .34, 'leaf'), (4.55, -1.10, .24, 'leafB'), (5.15, -1.22, .36, 'leaf'), (5.72, -1.14, .29, 'leafB'), (6.28, -1.20, .32, 'leafDark')):
        px, py = s.xy(bx, bz)
        s.out.append(S.blob(sl, (px, py, z + br * .72), (br * 1.12, br * .82, br * .86), Q(10, 6), Q(5, 3), low=-.4, mix=.06))
    for fx, fz, fh in ((3.95, -1.06, .38), (4.65, -1.02, .34), (5.25, -1.08, .44), (5.80, -1.04, .36)):
        px, py = s.xy(fx, fz)
        s.out.append(S.blob('trim', (px, py, z + fh), (.045, .045, .040), Q(6, 4), Q(4, 2), low=-.6, mix=.02))
    # 後巷木格花棚背板與右窗外低綠籬
    for ux in (3.9, 5.0, 6.1):
        px, py = s.xy(ux, -1.82)
        s.out += wbox('wood', .045, .045, 1.38, px, py, z + .69, .10)
    px0, py0 = s.xy(3.6, -1.82); px1, _ = s.xy(6.4, -1.82)
    for hz in (1.16, 1.32):
        s.out += wbox('woodPale', px1 - px0, .035, .035, (px0 + px1) / 2, py0, z + hz, .08)
    for bx, bz, br, sl in ((11.15, 3.25, .24, 'leaf'), (11.20, 3.70, .28, 'leafB'), (11.15, 4.10, .22, 'leafDark')):
        px, py = s.xy(bx, bz)
        s.out.append(S.blob(sl, (px, py, z + br * .75), (br * .78, br * 1.08, br * .84), Q(9, 5), Q(5, 3), low=-.4, mix=.06))

    # 街邊物件（全避開前方 row 7 客人排隊與臉／泡泡！）
    s.put(S.street_lamp(1.52), -1.28, 6.22, z, 0, 'out')
    s.put(S.bicycle('cloth'), -1.16, 3.20, z, 94, 'out')
    s.put(morning_easel(.54, .32), 10.68, 6.18, z, -24, 'out')
    s.put(S.bench(.84), 11.12, 4.92, z, -90, 'out')
    s.put(S.street_lamp(1.52), 11.35, 1.12, z, 0, 'out')
    # 左前牆外角落唯一的盆栽（全店盆栽數 = 1，嚴格 <= 1！）
    s.put(S.pot_plant('leafy', .82, seed=3), -.52, 6.24, z, 0, 'out')


# ------------------------------------------------------------------ 2-1 鐵門拉開（10×7）
def shop_2_1():
    """2-1 鐵門拉開（10×7）：方正小店、前兩角斜切；奶油黃牆、白磁磚、不鏽鋼檯面與暖木前檯；
    主視覺為左牆寬開口的半開鐵捲門（667×325 與 844×390 都完整可見）＋早晨斜陽。"""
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
    # 奶油黃牆 + 潔白錯縫磁磚 backsplash (0.48..1.24) + 一扇橫幅大景觀窗（不重複小窗）
    p = g(0)
    h_back = Hole(s.u(p, 4.98, -.03), 2.52, .56, 1.38, .0, (3, 1), 'cap')
    s.wall(p, low=None, high='wall', holes=[h_back], base=False)
    s.solid += lean_tiles(p, .48, 1.24, holes=[h_back], seed=1)
    # 所有壁掛件向外推 d=.018，徹底避開磁磚浮雕穿插（z-fighting）！高度壓在 0.84..1.06m 讓 844×390 清晰可見
    s.solid += hang(p, morning_clock(.115), s.u(p, 1.48, -.03), .96, d=.018)
    s.solid += hang(p, S.rail(.82, [(-.28, S.tool('turner', .21)), (0, S.tool('ladle', .21)), (.28, S.tool('whisk', .20))]), s.u(p, 2.40, -.03), .86, d=.022)
    s.solid += hang(p, breakfast_menu_slate(.68, .44), s.u(p, 7.62, -.03), .88, d=.020)
    s.solid += hang(p, steel_bag_shelf(.78), s.u(p, 8.85, -.03), .84, d=.020)
    morning_sunbeam(s, p, h_back.u, h_back.w, h_back.z0, h_back.z1, to=(1.22, .32))

    # ================= 右牆 g(1) — 「外帶紙杯與早點牆」（與左牆完全不對稱！） =================
    # 暖蜂蜜木腰牆 + 奶油黃牆 + 一扇圓拱窗（與左牆方開鐵捲門、後牆橫窗形狀都不同！）
    p = g(1)
    h_right = Hole(s.u(p, 10.03, 3.85), 1.04, .58, 1.62, .26, (2, 2), 'wood')
    s.wall(p, low=('board', .44), high='wall', holes=[h_right], rail='metal', base=False)
    s.solid += lean_tiles(p, .46, 1.18, holes=[h_right], slot_a='tile', slot_b='tileB', pitch_u=.34, pitch_z=.18, seed=3)
    s.solid += hang(p, takeout_cup_shelf(.66), s.u(p, 10.03, 1.80), 1.02, d=.020)
    s.solid += hang(p, sunrise_emblem_sign(.48, .34), s.u(p, 10.03, 2.86), 1.14, d=.020)
    s.solid += hang(p, S.wall_fan(.145), s.u(p, 10.03, 5.20), 1.24, d=.024)
    morning_sunbeam(s, p, h_right.u, h_right.w, h_right.z0, h_right.z1, to=(.80, -.30))

    # ================= 左牆 g(5) — 「鐵門拉開主視覺牆」 =================
    # HERO PROP：寬大開口（z = 2.55..5.25，約 2.02m 寬）配半開波紋鐵捲門（完整封住牆厚）！
    p = g(5)
    u_sh = s.u(p, -.03, 3.92)
    h_sh = Hole(u_sh, 2.02, .56, 1.74, .0, (1, 1), 'cap', glass=False, sill=False)
    s.wall(p, low=None, high='wall', holes=[h_sh], base=False)
    s.solid += lean_tiles(p, .48, 1.24, holes=[h_sh], seed=5)
    s.solid += hang(p, rolling_shutter_half(2.02, .56, 1.74, open_to=1.16), u_sh, 0.0)
    # 鐵捲門外上方掛一條精巧的暖陶橘＋奶白小遮雨棚（掛在外側 other_side，嚴格朝街外凸出，絕不穿進室內！）
    p_ext = K.other_side([p])[0]
    s.out += hang(p_ext, S.awning(2.26, .34, .14, 9, ('cloth', 'trim'), drop=.045), p.L - u_sh, 1.94, d=.02)
    # 出餐單夾軌（d=.020 避開白磁磚穿插）
    s.solid += hang(p, S.slips(.62, 4, seed=2, slot='metal'), s.u(p, -.03, 1.78), 1.06, d=.020)
    # 清晨大斜陽：穿過鐵捲門下半開的縫隙（0.56..1.16），斜斜灑向廚房與四格煎台旁！
    morning_sunbeam(s, p, u_sh, 1.96, .56, 1.16, to=(1.92, -.44))

    # ================= 前排矮牆與斜切角 g(2), g(3), g(4) — 全開放給店外客人 P =================
    for q in (g(2), g(4)):
        s.wall(q, None, base=False, outer='wall', tall=LOW, coping='cap')
    s.wall(g(3), None, base=False, outer='wall', tall=.26, coping='cap')
    s.clad([g(2), g(4)], .0, LOW - .02, 'tile', seed=4, slot='grout')
    s.put(wbox('metalDark', .08, .08, .46, 0, 0, .23, .14), .96, 7.06, 0.0)
    s.put(wbox('metalDark', .08, .08, .46, 0, 0, .23, .14), 9.04, 7.06, 0.0)

    # 頂部鋼框收邊與精準齊平牆頂（WALL_H）的轉角柱（不突兀凸出！）
    s.band([g(0), g(1), g(5)], 1.88, 'cap')
    eq = .080 / T
    s.put(corner_post(WALL_H + .038, .185), -.03 - eq, 5.98, 0.0)
    s.put(corner_post(WALL_H + .038, .185), 10.03 + eq, 5.98, 0.0)

    # ================= 工作檯與設備（100% 符合 MAP_21，所有 = 檯面淨空可用！） =================
    def bench_ss(x0, z0, x1, z1, wall='', face='', r=.04):
        """款式 A：後排與左右排備料檯 — 不鏽鋼檯面 + 奶油黃烤漆櫃身 + 奶白門板"""
        e = .025
        a, b, c, d = x0 - e * ('l' in wall), z0 - e * ('t' in wall), x1 + e * ('r' in wall), z1 + e * ('b' in wall)
        rr = lambda p_, q_: 0 if p_ in wall or q_ in wall else r
        doors = []
        for f in face:
            n = int(round((x1 - x0) if f in 'tb' else (z1 - z0)))
            for i in range(n):
                q = i + .5
                doors.append({'t': (x0 + q, z0 + .034 / T, 180, .62), 'b': (x0 + q, z1 - .034 / T, 0, .62), 'l': (x0 + .034 / T, z0 + q, -90, .62), 'r': (x1 - .034 / T, z0 + q, 90, .62)}[f])
        s.counter([(a, b, rr('l', 't')), (c, b, rr('r', 't')), (c, d, rr('r', 'b')), (a, d, rr('l', 'b'))],
                  doors=doors, top='top', body='cab', front='cabDoor')

    # 後排 row 0：(1,0)1, (2,0)=, (3,0)C, (4,0)=, (5,0)=, (6,0)C, (7,0)=, (8,0)2
    bench_ss(1, 0, 9, 1, 't', 'b', r=.04)
    # 左排 col 0：(0,1)=, (0,2)D, (0,3)=, (0,4)=, (0,5)=
    bench_ss(0, 1, 1, 6, 'l', 'r', r=.04)
    # 右排 col 9：(9,1)=, (9,2)D, (9,3)=, (9,4)= （row 5 的 T 留空給垃圾桶！）
    bench_ss(9, 1, 10, 5, 'r', 'l', r=.04)

    # 款式 B：前派出餐檯 row 6 (1..9) — 暖橡木檯面 + 垂直暖木飾條裙板（與不鏽鋼備料檯清楚區分兩種做法！）
    O_front = s.counter(
        [(1.0, 6.0, .04), (9.0, 6.0, .04), (9.0, 7.02, 0), (1.0, 7.02, 0)],
        doors=[(x + .5, 6.0 + .034 / T, 180, .60) for x in range(1, 9)],
        top='woodPale', body='wain', front='cabDoor',
    )
    s.solid += K.slats(O_front, .064, TOP - .062, .036, pitch=.145, slot='wain', gap=.010)
    # 兩個出餐口 P：(2,6) 與 (3,6) — 貼平取餐墊＋不凸出雙色邊條，一眼看出是取餐窗口！
    for col in (2, 3):
        s.put(pickup_mat_flush(.58), col + .5, 7.00, 0.0, 0)

    # 正中央橫的四格煎台 (3..6, 3) GGGG：由遊戲放獨立 stove_grill，這裡絕不塞 counter 以免 z-fighting！

    # ================= 四個非檯面 '#' 角落（低階 h=0.10，明顯不能放餐！） =================
    # (0,0)# 後左角落：備用不鏽鋼油桶＋素牛皮紙袋捆
    s.step([(-.02, -.02, 0), (1.0, -.02, 0), (1.0, 1.0, 0), (-.02, 1.0, 0)], .10, 'capDeep', 'paveDeep')
    s.put(steel_oil_can(.24), .34, .38, .10, 12)
    s.put(kraft_bag_bundle(.24, .16, .20), .68, .44, .10, -14)

    # (9,0)# 後右角落：晨間掃地掃把（內縮避開牆面閃爍）＋折疊紙袋備料捆
    s.step([(9.0, -.02, 0), (10.02, -.02, 0), (10.02, 1.0, 0), (9.0, 1.0, 0)], .10, 'capDeep', 'paveDeep')
    s.put(S.broom(.86, 6), 9.52, .42, .10, -135)
    s.put(kraft_bag_bundle(.22, .16, .18), 9.26, .64, .10, 18)

    # (0,6)# 左前斜切角：剛拉完鐵門靠著的鋼製鉤棍（鐵捲門拉桿）
    s.step([(-.02, 5.98, 0), (1.0, 5.98, 0), (1.0, 7.02, 0)], .10, 'capDeep', 'paveDeep')
    s.put(shutter_pull_hook(1.06), .64, 6.26, .10, 22)

    # (9,6)# 右前斜切角：一疊折好牛皮紙袋備料（絕非食物）
    s.step([(9.0, 5.98, 0), (10.02, 5.98, 0), (9.0, 7.02, 0)], .10, 'capDeep', 'paveDeep')
    s.put(kraft_bag_bundle(.22, .16, .16), 9.42, 6.30, .10, -18)

    # 溫暖琥珀吊燈（沿後牆靠牆懸掛，0% 遮擋視線）
    for x, z in ((2.65, .72), (7.35, .72)):
        s.put(S.lamp_dome(1.56, .125), x, z)

    # ================= 地板拼花點綴（嚴格無分隔線、無框線！） =================
    zd = .0016
    dr = .044
    for c in range(2, 9):
        for r in range(2, 6):
            cx, cy = s.xy(c, r)
            col = 'petalA' if (c + r) % 2 == 0 else 'metal'
            s.solid.append(S.quad(col, [(cx, cy - dr, zd), (cx + dr, cy, zd), (cx, cy + dr, zd), (cx - dr, cy, zd)], (0, 0, 1), .08))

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
def build_standalone(key, make_fn, out_dir, fast=False, stands=True):
    os.makedirs(out_dir, exist_ok=True)
    info = None
    for lite in ((True,) if fast else (False, True)):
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


def run_qa(key, out_dir, fast=False, stands=True):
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
    for lite in ((True,) if fast else (True, False)):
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
    qa = bool(os.environ.get('QA'))
    exit_code = 0
    for k in target:
        fn, st = REGISTRY[k]
        build_standalone(k, fn, out, fast=fast, stands=st)
        if qa and run_qa(k, out, fast=fast, stands=st):
            exit_code = 1
    sys.exit(exit_code)
