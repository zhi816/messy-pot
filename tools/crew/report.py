"""把模擬結果排成報告。用法：python3 -I tools/crew/report.py <crew-data 資料夾> <seats.json> <seats-run.json>"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
data = pathlib.Path(sys.argv[1])
seats = {s['id']: s for s in json.loads(pathlib.Path(sys.argv[2]).read_text())}
played = json.loads(pathlib.Path(sys.argv[3]).read_text())
levels = {f.stem: json.loads(f.read_text()) for f in (ROOT / 'docs/levels/data').glob('[0-9]-[0-9].json')}
rows = {i: json.loads((data / f'{i}.json').read_text()) for i in levels}
ORDER = sorted(levels, key=lambda i: ({'4': 0, '5': 1}.get(i[0], 2), i))
SHOPS = {'4': '轉角披薩館', '5': '海灣自助餐', '1': '巷口小館', '2': '早安早餐店', '3': '阿嬤自助餐'}
GEAR = {'board': '砧板', 'fry': '炸鍋', 'bake': '烤窯', 'grill': '煎台', 'boil': '煮鍋', 'stirfry': '炒鍋',
        'pour': '飲料機', 'breading': '沾粉台', 'sink': '水槽', 'counter': '檯面'}
HZ = 20


def mean(xs):
    return sum(xs) / len(xs)


def verdict(kind, g):
    if kind == 'sink':
        return '一直有盤子等著洗' if g['used'] >= 50 else '夠'
    if kind == 'counter':
        return '快放滿了' if g['used'] >= 60 else '夠'
    if g['full'] >= 30:
        return '**不夠，建議多 1 個**'
    if g['full'] >= 20:
        return '偏緊'
    if g['used'] <= 8:
        return '多（常常空著）'
    return '夠'


def seats_text(i):
    s = seats.get(i)
    return '—' if not s or s.get('seats') is None else f"{s['before']} → {s['seats']}"


def next_three(r):
    return r['next']['casual']['q75']


def gear_at(i, floor):
    """4 人（練過的團）全滿時間 >= floor% 的設備。水槽是在排隊洗，不算不夠"""
    g = rows[i][3]['now']['skilled']['gear']
    return [(k, g[k]) for k in GEAR if k in g and k not in ('sink', 'counter') and g[k]['full'] >= floor]


def gear_text(i):
    found = gear_at(i, 20)
    return '夠' if not found else '、'.join(f"{GEAR[k]}{'不夠' if v['full'] >= 30 else '偏緊'}" for k, v in found)


# ───────── 總表 ─────────
out = []
w = out.append
w('# 四人分工、座位和客人時間表（問題 42、43）')
w('')
w('> 摘要：30 關 1 到 4 人的忙閒和設備、每關座位提案、客人時間表草案。**只是報告，遊戲的地圖、座位、星線都沒改**，等宇看過再做。')
w('')
w('## 先看這裡')
w('')

tables = [i for i in ORDER if seats[i].get('seats') is not None]
reach = [i for i in tables if seats[i]['seats'] >= seats[i]['target']]
def worst(i, c, key='now'):
    r = rows[i][c - 1]
    return max((r['now']['casual'] if key == 'now' else r['next']['casual'])['idle'])
idle_now = [i for i in ORDER if worst(i, 4) > 25]
idle_next = [i for i in ORDER if worst(i, 4, 'next') > 25]
more = {c: [f"{i}（{rows[i][c - 1]['next']['load']:g} 倍）" for i in ORDER if rows[i][c - 1]['next']['load'] > 1] for c in (2, 3, 4)}
stuck = [f"{i} 的 {c} 人（{worst(i, c, 'next')}%）" for i in ORDER for c in (2, 3, 4) if worst(i, c, 'next') > 25]
solo2 = [i for i in ORDER if rows[i][3]['now']['solo']['two'] >= 20]
easy = [i for i in ORDER if rows[i][3]['now']['casual']['three'] > 40]
hard = [i for i in ORDER if rows[i][3]['now']['casual']['three'] < 10]
def ids(xs):
    return '沒有' if not xs else f'{len(xs)} 關（' + '、'.join(xs) + '）'
w(f'1. **四人時有人閒超過 25% 的關**：現在 {ids(idle_now)}；照新的客人時間表 {ids(idle_next)}。')
w(f"   - 客人時間表大多只是改成一批一批來、總數差不多。要多來客的：" + '；'.join(f"{c} 人 " + ('、'.join(v) or '沒有') for c, v in more.items()) + '。')
if stuck:
    w(f"   - 多加客人也壓不到 25% 以下：{'、'.join(stuck)}。4 人另外試到 2 倍客人，閒置和出餐數幾乎不動。原因沒有另外查；這幾關 4 人時的設備：" + '、'.join(f"{i} {gear_text(i)}" for i in sorted({x.split(' ')[0] for x in stuck}, key=ORDER.index)) + "（全滿很久的設備可能就是瓶頸）。")
w(f'2. **一個人能不能扛全場**（4 人局只有 1 個人動手）：兩成以上的局還拿得到 2 星的有 {ids(solo2)}。')
w(f'3. **四人第一次玩的三星率**（目標 10% 到 40%，現在的星線）：太容易 {ids(easy)}；太難 {ids(hard)}。')
busy = [i for i in ORDER if rows[i][3]['now']['casual']['busiest'] > 35]
w(f'4. **最忙的人做超過 35% 的關**（四人、第一次）：{ids(busy)}。模擬器會自己搶工作，真人可能比這裡偏。')
lack = [i for i in ORDER if gear_at(i, 30)]
near = [i for i in ORDER if gear_at(i, 20) and i not in lack]
w(f'5. **設備**（四人、練過的團；全滿時間三成以上算不夠、兩成以上算偏緊）：不夠 {ids(lack)}；偏緊 {ids(near)}。哪一種設備看總表。')
more_seats = [i for i in tables if i not in reach and seats[i]['seats'] > seats[i]['before']]
same = [i for i in tables if i not in reach and seats[i]['seats'] <= seats[i]['before']]
w(f"6. **座位**：有座位的 {len(tables)} 關裡，排得到目標數 {ids(reach)}；加得到一些但不到目標 {ids(more_seats)}；加不出來 {ids(same)}。後兩種是搜尋程式在「兩條路」「椅子不相黏」和畫面大小的限制下找不到，大概要重畫店面。")
moved = []
for i, two in played.items():
    for row in two:
        b, a = row['before']['q75'], row['after']['q75']
        if b and abs(a - b) / b >= 0.05:
            moved.append(f"{i} 的 {row['crew']} 人（{b} → {a} 分）")
w(f"   - 新座位圖放進遊戲跑過：分數差 5% 以上的有 {'、'.join(moved) or '沒有'}。改圖會改走路距離，星線要跟著重算。")
w('7. 櫃檯取餐的關（1-1、1-2、2-x、3-x、4-4）沒有座位，問題 43 不適用。')
w('')
w('座位提案的完整關卡資料（桌子、椅子）在 [seat-proposals.json](../../tools/crew/seat-proposals.json)。')
w('')
w('## 要請你決定的')
w('')
w('1. 座位提案要不要做？很多關要把客人區加大一排或一欄，店面模型也要跟著改。')
w('2. 座位多了以後，泡泡的檢查規則要不要改：現在要求「每個座位同時有客人」也不重疊；提案改成只查「最擠的 6 位同時出現」（同時在場最多 5 位，大桌 6 位）。')
w('3. 客人時間表的方向（一批一批來、後面的關一次 2 到 3 位）可不可以。可以的話星線要跟問題 13、41 一起重算。')
w('4. 三星線要多難？下面每格有「大約四分之一的第一次玩拿得到」的分數當參考。')
w('5. 設備不夠的關要不要各加一個？（加了以後要再量一次。）')
w('')
w('## 怎麼量的')
w('')
w('- 用遊戲本身的規則（含「洗好的盤子拿在手上」，問題 41）加 `tests/helpers/human.ts` 的真人模擬器，每一格 60 局。沒有真人試玩。')
w('- 「第一次」＝模擬器的一般首次玩家；「練過」＝練過的團。')
w('- 「閒」＝找不到事可做；「忙」＝其餘時間（走路、動手、做下一步前的停頓）。')
w('- 模擬器只做已經點的菜、**不會預先備料**，所以真人的閒置通常會比這裡低一些；分工是它自己搶工作搶出來的，看不出真人會不會都擠給一個人。')
w('- 設備「不夠／偏緊」只看全部占滿的時間，**沒有實際加一個再量**。')
w('- 客人時間表是草案：同時在場上限照現在的 2、3、4、5（宇的起始想法一樣）。')
w('')
w('## 總表')
w('')
w('| 關 | 4 人最閒的人 現在→提案 | 4 人三星（第一次）現在 | 4 人設備 | 座位 現在→提案 |')
w('|---|---|---|---|---|')
for i in ORDER:
    w(f"| {i} {levels[i]['name']} | {worst(i, 4)}% → {worst(i, 4, 'next')}% | {rows[i][3]['now']['casual']['three']}% | {gear_text(i)} | {seats_text(i)} |")

# ───────── 每一關 ─────────
for i in ORDER:
    lv = levels[i]
    w('')
    w(f"## {i} {lv['name']}（{SHOPS[i[0]]}）")
    w('')
    w('### 忙和閒（現在的客人）')
    w('')
    w('每格是「忙／閒」%。')
    w('')
    w('| 人數 | 程度 | 第 1 人 | 第 2 人 | 第 3 人 | 第 4 人 | 最忙的人做幾成 | 三星率 | 一個人扛：2 星／3 星 |')
    w('|---|---|---|---|---|---|---|---|---|')
    for r in rows[i]:
        for name, key in (('第一次', 'casual'), ('練過', 'skilled')):
            m = r['now'][key]
            cells = [f"{100 - x}／{x}" if x <= 25 else f"{100 - x}／**{x}**" for x in m['idle']] + ['—'] * (4 - r['crew'])
            solo = r['now']['solo']
            alone = f"{solo['two']}%／{solo['three']}%" if solo and key == 'skilled' else ''
            share = f"{m['busiest']}%" if r['crew'] > 1 else '—'
            w(f"| {r['crew']} | {name} | " + ' | '.join(cells) + f" | {share} | {m['three']}% | {alone} |")
    w('')
    w('### 設備夠不夠（練過的團）')
    w('')
    w('| 設備 | 幾個 | 2 人：全滿時間 | 4 人：有東西／全滿 | 4 人夠不夠 |')
    w('|---|---|---|---|---|')
    g4, g2 = rows[i][3]['now']['skilled']['gear'], rows[i][1]['now']['skilled']['gear']
    for k, label in GEAR.items():
        if k not in g4:
            continue
        w(f"| {label} | {g4[k]['n']} | {g2.get(k, g4[k])['full']}% | {g4[k]['used']}%／{g4[k]['full']}% | {verdict(k, g4[k])} |")
    w('')
    w('### 客人時間表')
    w('')
    w('| 人數 | 現在：總數／幾秒一位 | 提案：總數 | 一次幾位 | 幾秒一批 | 最閒的人 現在→提案 | 走掉的客人（第一次） | 三星率（現在星線）第一次／練過 | 現在三星線 | 建議三星線 |')
    w('|---|---|---|---|---|---|---|---|---|---|')
    for r in rows[i]:
        now, nxt = r['now'], r['next']
        table = nxt['table']
        single = now['guests'] - (1 if r['crew'] == 1 else 2 if r['crew'] < 4 else 3)
        every = f"{now['every'] / HZ / single:.0f}" if single > 0 else '—'
        sizes = sorted(set(table['sizes']))
        size = f'{sizes[0]}' if len(sizes) == 1 else f'{sizes[0]}～{sizes[-1]}'
        party = f"，另有 {len(lv['party'])} 次整桌" if lv.get('party') else ''
        w(f"| {r['crew']} | {now['guests']}／{every} | {len(table['at'])} | {size}{party} | {table['every']:.0f} | "
          f"{max(now['casual']['idle'])}% → {max(nxt['casual']['idle'])}% | {nxt['casual']['left']} | "
          f"{nxt['casual']['three']}%／{nxt['skilled']['three']}% | {nxt['casual']['marks'][2]} | {next_three(r)} |")
    w('')
    w('提案的來客秒數（開店後起算）：')
    w('')
    for r in rows[i]:
        w(f"- {r['crew']} 人：" + '、'.join(str(t) for t in r['next']['table']['at']))
    w('')
    w('### 座位')
    w('')
    s = seats[i]
    if s.get('seats') is None:
        w('櫃檯取餐，客人不坐下，沒有座位可加。')
        continue
    if s['seats'] <= s['before']:
        w(f"建議 **{s['target']}** 個；試過的做法都加不出來，維持 {s['before']} 個。")
        continue
    ok = '' if s['seats'] >= s['target'] else f"，**排不到 {s['target']} 個**"
    w(f"建議 **{s['target']}** 個；排得出 **{s['seats']}** 個（現在 {s['before']}{ok}）。做法：{s['how']}，桌子多 {s['tables']} 張。")
    if s['crowded']:
        w(f"抽查任意 6 位同時出現，有 {s['crowded']}% 的組合泡泡放不下，接進遊戲前要再調。")
    if i in played:
        w('')
        w('新圖實際跑（第一次玩、30 局，客人量用上面的提案）：')
        w('')
        w('| 人數 | 出餐 現在圖→新圖 | 走掉 | 四分之一的局拿得到的分數 |')
        w('|---|---|---|---|')
        for row in played[i]:
            x, y = row['before'], row['after']
            w(f"| {row['crew']} | {x['served']} → {y['served']} | {x['left']} → {y['left']} | {x['q75']} → {y['q75']} |")
    old, new = s['old'], s['level']['grid']
    if old != new:
        width = max(map(len, old))
        w('')
        w('左邊現在、右邊提案（`h` 椅子、`t` 桌子、`,` 客人區地板、`.` 廚房地板、`E` 門、`#` 牆）：')
        w('')
        w('```text')
        for y in range(max(len(old), len(new))):
            w(f"{(old[y] if y < len(old) else ''):<{width}}    {new[y] if y < len(new) else ''}")
        w('```')

(ROOT / 'docs/design/CREW_REPORT.md').write_text('\n'.join(out) + '\n')
print('ok', len(out))
