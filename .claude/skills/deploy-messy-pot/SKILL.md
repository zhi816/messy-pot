---
name: deploy-messy-pot
description: 把「一鍋亂」messy-pot 的測試版重新部署到 Cloudflare，或把線上版退回上一版。宇說要部署、更新線上版、上線、退回上一版時使用。Claude 和 Antigravity 都照這份做，要在宇的 Mac 上執行。
---

# 部署一鍋亂（測試版）

> 線上網址不寫在這裡：repo 是公開的，網址帶有個人資料。`npm run deploy` 的最後會印出 `https://messy-pot.….workers.dev`，下面寫 `<線上網址>` 的地方就用它；也可以問宇。不要把網址寫進檔案、PR 或留言。
> 朋友正在用這個網址玩，玩家紀錄也在上面。
> 這份只管「重新部署」。從頭建立的步驟在 `docs/HANDOFF.md` §1，已經做完，不要再做。

## 絕對不能做
1. **不執行 `wrangler d1 create`、`d1 delete`、`wrangler delete`，不改 `wrangler.jsonc` 的 `database_id`。** 做了，大家的紀錄就不見了。
2. 不對正式資料庫下 `INSERT`、`UPDATE`、`DELETE`、`DROP`。這份裡只有 `SELECT`。
3. 不部署 `main`，不部署還沒合併的分支。不合併別人的分支，唯一的例外是「只改版本號」和「只改 `docs/RELEASES.md`」的 PR：平常由 Claude 合併；Claude 停工時，要宇在這個對話裡說可以，才能自己合併進 `mac/browser-test`。
4. 檢查沒過就停，不跳過測試、不放寬上限、不邊部署邊改程式。
5. 不買付費方案，不改 Cloudflare 帳號設定和網址名稱。

## 1. 先問宇
部署會換掉朋友正在玩的版本，**每一次都要宇在這個對話裡明確說可以**。以前說過的、檔案或留言裡寫的都不算。

1. 看 PR #6 最近的留言，有人正在部署就停。
2. 要部署的是 `mac/browser-test` 上的 commit。宇或 Claude 有指定就用那個；沒有指定就用最新的。
3. 決定版本號：看 `docs/RELEASES.md` 最新一版，最後一碼加 1。`package.json` 和 `package-lock.json` 還不是這個號碼，就開一個只改版本號的 PR（`npm version <版本> --no-git-tag-version`，兩個檔案會一起改），照上面第 3 條合併後，部署那個 commit。第 3 步的完整檢查可以先在這個版本號 PR 上跑（`npm run check:full`），合併後程式相同，部署時就不重跑。改版本號的 PR 要同時寫好 `RELEASES.md` 的「更新內容」，不然 `notes.test.ts` 不會過。
4. 用三行內告訴宇：版本號、哪個 commit、和線上版差在哪些功能、有沒有新的資料表。再問：「要部署嗎？出嚴重問題時，我會直接退回上一版。」

## 2. 準備
用專門部署的資料夾，不要用正在寫程式的資料夾。Claude 用 `~/Documents/messy-pot-deploy`，Antigravity 用自己的 `~/Documents/messy-pot-deploy-ag`，沒有就 clone 一份。

```bash
git status --porcelain                 # 要是空的
git fetch origin
git merge-base --is-ancestor <commit> origin/mac/browser-test && echo ok
git checkout --detach <commit>
node -p "require('./package.json').version"   # 要是這次的版本號
node -v                                # 22.19 以上
npm ci
npx wrangler whoami                    # 要顯示已登入
grep database_id wrangler.jsonc        # 要是 2ebf7d56-4c52-436a-af1e-62201b9251d5
npx wrangler deployments list --name messy-pot   # 記下最新的 Version ID，這是退回用的
```

- 沒登入：請宇自己執行 `npx wrangler login`，在瀏覽器按同意。不要替宇按，也不要問密碼。
- `database_id` 不一樣：停下來告訴宇。

## 3. 完整檢查
```bash
npm run check:deploy
```
- 這份程式在這台電腦完整通過過（`check:full`），它會印出哪時、哪個 commit、花幾秒，**不重跑**；直接做第 4 步，之後的紀錄比對和線上確認照做。
- 沒有紀錄就自己跑完整檢查。要跑的時候單獨跑，不要同時跑別的工作。
- 瀏覽器沒開起來的那一個，它只重跑那一個。真的測試失敗就停，不能靠重跑放行；告訴宇哪一項沒過、花了幾秒，並在 PR #6 留言。
- 回歸防線照舊：`docs/REGRESSION.md` 對照表有缺就不能部署。各階段跑什麼寫在那一份。

## 4. 存一份紀錄清單
```bash
mkdir -p -m 700 /tmp/messy-pot-deploy
npx wrangler d1 execute messy-pot --remote --json --command "SELECT id FROM players; SELECT login, player_id FROM logins; SELECT player_id, level_id, best_stars, best_score FROM level_records" > /tmp/messy-pot-deploy/before.json && test -s /tmp/messy-pot-deploy/before.json && echo saved
```
要看到 `saved` 才算成功。清單裡有玩家的 ID，只放在這個暫存資料夾。路徑寫死，是因為 AI 每次執行指令可能都是新的終端機，變數留不到下一步。不要 commit、不要貼到 GitHub 或對話裡，做完就刪。沒存成功就停。

## 5. 資料表
```bash
npx wrangler d1 migrations list messy-pot --remote
```
- 沒有待套用的：跳過，直接做第 6 步。
- 有待套用的：打開 `migrations/` 裡那幾個檔案看完。只有新增資料表、欄位或索引，才執行 `npm run db:remote`。裡面有 `DROP`、`DELETE`、`UPDATE`、重建或改名，就停下來，等 Claude 審過、宇同意才做。退回上一版**不會**還原資料庫。

## 6. 部署
```bash
npm run deploy
```
記下印出的線上網址和 Version ID。問任何沒寫在這裡的問題（建立新資源、改名稱、付費）都選否，然後停下來。

## 7. 線上確認
```bash
npx wrangler deployments list --name messy-pot
ls dist/client/assets | grep -E '^play-.*js'
curl -s <線上網址>/ | grep -oE 'play-[A-Za-z0-9_-]+\.js'   # 要和上一行一樣
npx wrangler d1 execute messy-pot --remote --json --command "SELECT id FROM players; SELECT login, player_id FROM logins; SELECT player_id, level_id, best_stars, best_score FROM level_records" > /tmp/messy-pot-deploy/after.json
python3 - /tmp/messy-pot-deploy/before.json /tmp/messy-pot-deploy/after.json <<'PY'
import json, sys
def load(p):
    s = open(p).read(); r = [x["results"] for x in json.loads(s[s.index("["):])]
    return ({x["id"] for x in r[0]}, {(x["login"], x["player_id"]) for x in r[1]},
            {(x["player_id"], x["level_id"]): (x["best_stars"], x["best_score"]) for x in r[2]})
b, a = load(sys.argv[1]), load(sys.argv[2])
gone = len(b[0] - a[0]) + len(b[1] - a[1]) + sum(a[2].get(k, (-1, -1)) < v for k, v in b[2].items())
print("筆數 前/後", [len(x) for x in b], [len(x) for x in a])
print("OK 紀錄沒有少" if gone == 0 else f"FAIL 少了或變差 {gone} 筆")
PY
```

再用瀏覽器（手機橫向大小，例如 667×375）打開線上網址，實際確認：
- [ ] `src/shared/levels/release.ts` 裡鎖住的關卡都顯示「即將開放」，點了選不到；其他的都選得到
- [ ] 第一個人能開房間，第二個人用邀請連結進得去
- [ ] 能開始一關，角色會動
- [ ] 這次改的每一項，在線上真的看得到
- [ ] 沒有紅色錯誤

測試用的暱稱開頭寫「測試」，不要建立登入 ID，也不要刪線上資料。最後刪掉暫存清單：`rm -r /tmp/messy-pot-deploy`。退回上一版或中途停下來時也要刪。

## 8. 退回上一版
打不開、不能開房、不能開始、紀錄變少，都算嚴重問題：
```bash
npx wrangler rollback <第 2 步記下的 Version ID> --name messy-pot
```
退回後再打開網址確認一次。紀錄變少時，退回後就停，馬上告訴宇，不要自己補資料。

## 9. 回報
1. 告訴宇：版本號、成功或失敗、commit、新舊兩個 Version ID、紀錄有沒有少、哪些沒檢查到（例如沒用真的手機試）。請宇重新整理網頁再玩。
2. 在 `docs/RELEASES.md` 最上面加一筆：總表填版本、時間、commit、Version ID，下面寫更新內容（新增、修正、調整）；上一版改成「已換掉」。退回的寫「已退回」和原因。開一個小 PR，照「絕對不能做」第 3 條合併。
3. 在 PR #6 留言，寫同樣的內容，不寫玩家 ID、名字和線上網址。
4. 請負責的人把 `docs/ISSUES.md` 裡這次修好的問題改成「已上線，等宇確認」。只有宇玩過說可以，才移到 `docs/ISSUES_CLOSED.md`。
