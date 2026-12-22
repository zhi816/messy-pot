# HANDOFF — 需要宇處理的事

> 摘要：夜間開發期間累積、只有宇能做或該由宇決定的事。每一項都不影響其他工作繼續進行。

狀態：持續更新中（2026-12-23）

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

## 2. 要宇決定
| 項目 | 目前的暫定做法 | 為什麼要宇決定 |
|---|---|---|
| 專案授權 | 尚未加 LICENSE 檔（預設保留所有權利） | repo 是公開的，授權方式影響別人能不能用 |
| 前端放 Workers 而不是 Pages | 照 [ADR-0023](decisions/0023-one-worker-for-everything.md) 做 | 和 ADR-0001 寫的 Pages 不同 |
| 三星門檻依階段分開 | 照 [ADR-0022](decisions/0022-star-ratio-by-stage.md) 做 | 影響好不好刷三星，要真人試玩才知道 |
| 遊戲正式名稱、網域 | 暫用「一鍋亂」 | 路線圖列為待決 |
| 合併到 main | 草稿 PR 等宇看過 | 分支與發佈流程尚未定（AGENTS.md 規則 6） |

## 3. 沒測到的項目
（整合測試後補上）
