"""The kitchen machines before and after they were made lighter, one by one and in the five full screens. python3 -I art/preview/kit_sheets.py stillsDir docs/art/shops-v1
stillsDir: output of shop_shots.mjs with the jobs of `python3 art/preview/kit_sheets.py jobs > jobs.json` (DPR 2)"""
import json, os, sys
KITS = ('fine', 'lite')
MACHINES = [('stove_pot', '湯鍋爐'), ('stove_wok', '炒鍋爐'), ('sink', '水槽'), ('bin', '垃圾桶'), ('crate', '木箱'), ('board', '砧板'), ('belt', '輸送帶'), ('stove_fry', '炸爐'), ('stove_grill', '煎台'), ('stove_pan', '平底鍋爐'),
            ('pass', '出餐口'), ('pass_bell', '出餐口（有鈴）'), ('plates', '盤子檯'), ('plate_rack', '髒盤檯'), ('drinks', '飲料機'), ('counter', '檯面'), ('crate_tomato', '番茄箱'), ('crate_mush', '香菇箱'), ('crate_onion', '洋蔥箱')]
SCREENS = [('3-6', 0, '3-6 校慶午餐｜大鍋廚房'), ('3-6', 1, '3-6 校慶午餐｜便當檯'), ('1-6', 1, '1-6 巷口辦桌｜廚房'), ('1-5', 0, '1-5 樓中樓｜樓上廚房'), ('4-6', 1, '4-6 商場美食廣場｜廚房')]
if sys.argv[1] == 'jobs':
    see = dict(shop='4-6', at=[0, .34, 0], el=50, d=15, bg='#efe3d2')      # as far away as in the game: 66 points to the metre on an 852 wide phone
    o = [dict(name=f'kp_{n}_{k}_{s}', piece=n, kit=k, w=int(112 * z), h=int(112 * z), fov=6.47 if s == 'phone' else 5.2 if n == 'drinks' else 4.1, yaw=y, **see) for n, _ in MACHINES for k in KITS for s, z, y in (('phone', 1, 0), ('big', 1.6, 0), ('turn', 1.6, 90))]
    o += [dict(name=f'k_{k}_{"ab"[z]}_{q}', shop=k, zone=z, w=852, h=393, lite=True, kit=q) for k, z, _ in SCREENS for q in KITS]
    print(json.dumps(o)); sys.exit()
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1:3]; ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')
T = json.load(open(os.path.join(SRC, 'kit-tris.json')))                     # {still: {part: triangles}} as shop_shots.mjs printed them
BG, INK, SOFT, RED, GREEN, LINE = (250, 246, 238), (74, 56, 44), (130, 112, 98), (184, 70, 48), (62, 120, 74), (222, 211, 195)
font = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', s)
load = lambda n: Image.open(os.path.join(SRC, n + '.png')).convert('RGB')
def save(im, n): im.save(os.path.join(OUT, n + '.jpg'), quality=88, optimize=True, subsampling=0); print(n, im.size, os.path.getsize(os.path.join(OUT, n + '.jpg')) // 1024, 'KB')

def pieces():
    b, p, g, cols = 250, 224, 14, 2; w, h = 3 * g + 2 * p + 4 * b + 4 * g, b + 78; S = Image.new('RGB', (cols * w + g, 128 + -(-len(MACHINES) // cols) * h + g), BG); d = ImageDraw.Draw(S)
    d.text((g * 2, 18), '廚房設備 輕量版：每件前後對照', INK, font(40)); d.text((g * 2, 76), '每件左邊兩張是手機上的實際大小（兩倍像素），右邊四張放大看正面和轉 90 度。「前」是原版，「後」是輕量版。', SOFT, font(24))
    for i, (n, label) in enumerate(MACHINES):
        x, y = g + i % cols * w, 128 + i // cols * h; a, e = (T[f'kp_{n}_{k}_phone']['piece'] for k in KITS)
        d.line((x + g, y, x + w - g, y), LINE, 2); d.text((x + g, y + 12), label, INK, font(28)); d.text((x + g + 230, y + 15), f'{a:,} 面 → {e:,} 面（剩 {e / a:.0%}）', SOFT, font(24))
        q = x + g
        for s, z in (('phone', p), ('big', b), ('turn', b)):
            for k in KITS:
                im = load(f'kp_{n}_{k}_{s}'); S.paste(im if s == 'phone' else im.resize((z, z), Image.LANCZOS), (q, y + 54 + (b - z) // 2))
                t = '前' if k == 'fine' else '後'; d.text((q + 8, y + 58 + (b - z) // 2), t, RED if k == 'fine' else GREEN, font(24)); q += z + g // 2
            q += g // 2
    save(S, 'kit-lite_pieces')

def screens():
    g, W = 20, 1300; H = int(W * 393 / 852); S = Image.new('RGB', (2 * W + 3 * g, 122 + len(SCREENS) * (H + 62)), BG); d = ImageDraw.Draw(S)
    d.text((g, 16), '五個畫面：換設備前後（手機橫向 852×393）', INK, font(40)); d.text((g, 74), '左：原版設備　右：輕量版設備。面數含牆、地板、門、桌椅和設備，不含食物和角色；上限 40,000。', SOFT, font(24))
    for i, (k, z, label) in enumerate(SCREENS):
        for j, q in enumerate(KITS):
            n = f'k_{k}_{"ab"[z]}_{q}'; x, y = g + j * (W + g), 122 + i * (H + 62); t = whole(n)
            S.paste(load(n).resize((W, H), Image.LANCZOS), (x, y)); d.text((x + 2, y + H + 10), f'{label}　{"換之前" if j == 0 else "換之後"}　{t:,} 面', RED if t > 40000 else GREEN, font(27))
    save(S, 'kit-lite_screens')

def whole(n):
    t = T[n]; return sum(v for k, v in t.items() if k not in ('food', 'people', 'calls'))
for n, a, _ in SCREENS: print(n, 'ab'[a], *(whole(f'k_{n}_{"ab"[a]}_{k}') for k in KITS))
pieces(); screens()
