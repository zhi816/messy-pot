"""從真規則試算的分數算出星線，寫 stars.json 和 STARS.md。不改 src/。

  python3 -I docs/levels/drafts/stars.py 試算結果.json 關卡資料夾

試算結果由 star-sim.ts 產生，格式 {"1-1|2|novice": [分數, …]}。
關卡資料夾是 `levels.py write` 之後的 docs/levels/data（要 name 和 fullScore）。
"""
import json, math, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
WHO = ('novice', 'casual', 'skilled')
r5 = lambda x: 5 * math.floor(x / 5 + .5)
down5 = lambda x: 5 * math.floor(x / 5)
reach = lambda xs, s: sum(x >= s for x in xs) / len(xs)


def at(xs, share):
    """有 share 這麼多團拿得到的最高分。"""
    return sorted(xs, reverse=True)[max(0, math.ceil(share * len(xs)) - 1)]


def lines(index, full, novice, casual, skilled):
    s3 = r5(min(at(casual, .2), at(skilled, .7)))
    while reach(casual, s3) > .4 and reach(skilled, s3 + 5) >= .6:
        s3 += 5
    s2 = max(r5(s3 * .4), min(r5(s3 * .65), down5(at(novice, .55 if index < 5 else .4))))
    s1 = max(r5(full * .05) or 5, min(down5(s3 / 3), down5(at(novice, .95))))
    return [s1, s2, s3]


def main():
    runs, data = json.load(open(sys.argv[1])), pathlib.Path(sys.argv[2])
    out, rows, avg, old_avg = {}, [], {}, {}
    for f in sorted(data.glob('?-?.json')):
        lv = json.load(open(f))
        i = lv['id']
        if f'{i}|1|novice' not in runs:
            continue
        for n in '1234':
            p = lv['generated']['players'][n]
            xs = [runs[f'{i}|{n}|{w}'] for w in WHO]
            s = lines(lv['index'], p['fullScore'], *xs)
            q = lambda s: [reach(xs[0], s[0]), reach(xs[0], s[1]), reach(xs[1], s[2]), reach(xs[2], s[2])]
            out.setdefault(i, {})[n] = {'stars': s, 'starTune': [round(v / p['fullScore'], 3) for v in s]}
            avg.setdefault(n, []).append(q(s))
            old_avg.setdefault(n, []).append(q(p['stars']))
            rows.append((i, lv['name'], n, p['stars'], s, q(s)))
    json.dump(out, open(HERE / 'stars.json', 'w'), ensure_ascii=False, indent=1)
    pc = lambda v: f'{100 * v:.0f}%'
    mean = lambda t: [pc(sum(c) / len(c)) for c in zip(*t)]
    runs_each = len(next(iter(runs.values())))
    m = [HEAD.replace('{N}', str(runs_each)), '## 整體變化（18 關平均，舊 → 新）', '',
         '| 人數 | 新手團 1★ | 新手團 2★ | 第一次玩 3★ | 練過的團 3★ |', '|---|---|---|---|---|']
    for n in '1234':
        m.append(f'| {n} | ' + ' | '.join(f'{a} → {b}' for a, b in zip(mean(old_avg[n]), mean(avg[n]))) + ' |')
    m += ['', '## 每關星線（1★／2★／3★）', '', '| 關 | 1 人 | 2 人 | 3 人 | 4 人 |', '|---|---|---|---|---|']
    for i in out:
        name = next(r[1] for r in rows if r[0] == i)
        m.append(f'| {i} {name} | ' + ' | '.join('／'.join(map(str, out[i][n]['stars'])) for n in '1234') + ' |')
    m += ['', '## 每關新舊對照', '', '「舊」是同一張新地圖配上舊的比例。百分比是新星線下拿得到的團數。', '',
          '| 關 | 人 | 舊 | 新 | 新手團 1★ | 新手團 2★ | 第一次玩 3★ | 練過 3★ |', '|---|---|---|---|---|---|---|---|']
    for i, _, n, o, s, q in rows:
        m.append(f'| {i} | {n} | ' + '／'.join(map(str, o)) + ' | ' + '／'.join(map(str, s)) + ' | ' + ' | '.join(map(pc, q)) + ' |')
    (HERE / 'STARS.md').write_text('\n'.join(m) + '\n')
    for n in '1234':
        print(n, mean(old_avg[n]), '→', mean(avg[n]))


HEAD = '''# 新星線（用真的遊戲規則試算，定案）

> 摘要：18 關、1 到 4 人的新星線。舊星線是用簡化模型算的，放進真的規則後單人太難、3 到 4 人太鬆，這一版一起修正。
> 由 `stars.py` 產生，不要手改。給程式用的數字在 [`stars.json`](stars.json)。12 關經典要等 W6 才能算。
> 全部是電腦模擬，還沒有真人玩過。

## 怎麼算
每關、每種人數、三種程度各跑 {N} 場，規則就是伺服器用的那一份，玩家用 PR #26 的 `playHuman`（會猶豫、會走錯、會忘記鍋子）。1-3、1-4、1-5、1-6、3-6 用新地圖。

- **3★**：第一次玩的團約兩成拿得到，而且練過的團至少七成拿得到，取低的
- **2★**：3★ 的 65% 和新手團 55% 拿得到的分數（第 5、6 關 40%），取低的；最低是 3★ 的四成
- **1★**：3★ 的三分之一和新手團 95% 拿得到的分數，取低的
- 四捨五入到 5 分

2★ 的下限從五成改成四成，因為一個人玩時新手和練過的差距很大，卡在五成的話只有三成新手拿得到兩星。

## 套用時（W5）
1. 新地圖進 `docs/levels/data/` 時，`starTune` 直接用 `stars.json` 的比例，再跑 `levels.py write`。`rulesVersion` 加一
2. `levels.py tune` 用的是簡化模型，**不要再用它重算**，會蓋掉這裡的數字
3. W5 做完、客人會走路進門後，節奏會變慢一點。那時用 `star-sim.ts` 再跑一次，看有沒有超出目標：新手團 1★ 94% 以上、2★ 一半左右，第一次玩 3★ 10%–40%，練過的團 3★ 60% 以上

## 還要真人確認的
- 一個人玩時還是最難：1-6、2-6 新手拿 1★ 約九成，分數已經低到一兩道菜；1-2、2-2、2-3、2-4、3-4 新手拿 2★ 約 36%–47%，2-6 只有 22%。再降，2★ 就會和 1★ 擠在一起，先不動
- 電腦玩家不會聊天分工，真人 3 到 4 人可能更快或更亂
'''

if __name__ == '__main__':
    main()
