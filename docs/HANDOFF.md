# HANDOFF — 需要宇處理的事

> 摘要：夜間開發期間累積、只有宇能做或該由宇決定的事。每一項都不影響其他工作繼續進行。

狀態：持續更新中（2026-12-23，雲端分支 `cloud/v1-playable`）

**下一步**：瀏覽器畫面已寫在 `src/client/play/`（入口 `play.html`），還沒在真的瀏覽器開過。裝好套件後跑 `npm run check`，再用真的瀏覽器測兩人同房、斷線重進。

**兩份畫面**：Mac 上的 `Documents/messy-pot` 有一份還沒提交的畫面（`index.html`、`src/client/main.tsx`、`src/client/{ui,render,dev}`），照舊的 28 關規則寫。雲端這份放在別的資料夾，不會蓋到它。合併前先在 Mac 提交那一份，再兩份比較、挑好的留下。

## 1. 部署到 Cloudflare（要宇本人做）
程式只在本機跑過，還沒有部署。以下指令在專案資料夾裡依序執行；需要 Node 22.19 以上。

1. 安裝套件
   ```bash
   npm ci
   ```
2. 登入 Cloudflare。會開瀏覽器請你授權，沒有帳號就先在網頁註冊（免費方案即可）
   ```bash
   npx wrangler login
   ```
3. 建立存檔資料庫，放在亞太區
   ```bash
   npx wrangler d1 create messy-pot --location apac
   ```
   畫面會印出 `database_id`。打開 `wrangler.jsonc`，把 `00000000-0000-0000-0000-000000000000` 換成它。問要不要自動加到設定檔時選「否」，免得重複。這個 ID 不是密碼，可以提交。
4. 部署前完整檢查（測試、型別、大小）
   ```bash
   npm run check
   ```
5. 在正式資料庫建立資料表
   ```bash
   npm run db:remote
   ```
6. 部署。第一次會請你選一個 `workers.dev` 子網域名稱，這會出現在網址裡
   ```bash
   npm run deploy
   ```
7. 用手機打開印出的網址，建一個房間，把邀請連結傳給另一支手機試玩。

出問題要退回上一版：
```bash
npx wrangler rollback
```
看線上錯誤：
```bash
npx wrangler tail
```

**費用**：免費方案每天有 100,000 次 Durable Object 請求和 13,000 GB-秒（[官方價目](https://developers.cloudflare.com/durable-objects/platform/pricing/)）。一個房間占 128 MB，換算約每天 28 小時的房間時間，朋友之間玩很夠。超過時當天會停止服務，不會自動扣款。

**自己的網域**（選用）：網域放進 Cloudflare 後，在 Dashboard 的 Worker 設定 → Domains 加上去。

**免費額度估計**（本機量測＋官方上限）：

| 項目 | 用量 | 免費上限換算 |
|---|---|---|
| 房間運算時間 | 4 分鐘一局約 31 GB-秒 | 每天約 420 局，**最先碰到的上限** |
| 寫入資料列 | 2 人一局量到 109 列 | 每天約 900 局 |
| 連線訊息 | 每人每分鐘約 65 則，20 則算 1 次請求 | 4 人局每天約 1,900 局 |

大廳、結算、沒人的房間不跑計時器也不寫資料。實際帳單要部署後才看得到。

## 2. 今晚做的選擇
都可以推翻，理由寫在連結裡。

| 選擇 | 為什麼 | 要改去哪裡 |
|---|---|---|
| 登入只要一個 ID，沒有密碼；知道別人 ID 的人可以改對方的暱稱和外觀，但弄不掉紀錄 | 只給朋友玩，輸入越少越好 | [ADR-0024](decisions/0024-login-id.md)、`src/shared/login.ts` |
| 音樂預設關，音效 60% | 邊通話邊玩 | [ADR-0025](decisions/0025-quiet-audio.md)、`src/client/audio/index.ts` |
| 18 關照基準重接，原本的 28 關（含家常廚房）退役，留在 git 紀錄 | 規則和星線只留一套，不會兩邊對不上 | [ADR-0027](decisions/0027-benchmark-levels-in-sim.md)、`docs/levels/data/` |
| 指名結帳：第 4 關起、2 人以上、一次一位；來晚了最多扣一半，30 秒後誰都能收 | 被叫到要緊張，但不會因為一個人卡住全隊 | 同上、`docs/design/scoring.v1.json` |
| 裝走第一份就關火，剩下的不會焦 | 忘記關火不該是主要失誤 | `src/shared/sim/cooking.ts` |
| 拿 1★ 或失敗 2 次就解鎖下一關；早餐店要先過 1-2，自助餐要先過 2-2；同房有一人解鎖就都能玩 | 不讓任何人卡關 | `isUnlocked`（`src/shared/levels/index.ts`） |
| 桌上的小費要走過去收，20 秒後消失 | 跑堂的人有事做 | `docs/design/scoring.v1.json` 的 `table` |
| 星線每關、每種人數各一組 | 同一條線套不到每張地圖 | 關卡檔的 `starTune` |
| 前端也放 Workers，不用 Pages | 一個指令部署 | [ADR-0023](decisions/0023-one-worker-for-everything.md) |

## 3. 要宇決定
| 項目 | 目前的暫定做法 | 為什麼要宇決定 |
|---|---|---|
| 專案授權 | 尚未加 LICENSE 檔（預設保留所有權利） | repo 是公開的，授權方式影響別人能不能用 |
| 遊戲正式名稱、網域 | 暫用「一鍋亂」 | 路線圖列為待決 |
| 合併到 main | 草稿 PR 等宇看過 | 分支與發佈流程尚未定（AGENTS.md 規則 6） |

## 4. 關卡完成度
18 關都由測試機器人用 1–4 人各玩一遍，72 局全部 2★ 以上；動作慢的機器人多半 1–2★，星線有分開。也做過亂按與中途存檔再載入的測試。**還沒有真人玩過**，難度和樂趣要靠試玩調整。

## 5. 沒測到的項目
（整合測試後補上）
