# ARCHITECTURE — 技術架構

> 摘要：一個 Cloudflare Worker 提供網頁、API 和房間；每個遊戲房間是一個 Durable Object，透過 WebSocket 連線並由伺服器決定所有結果；存檔放 D1，用匿名 ID 與登入 ID。前後端共用同一份遊戲邏輯。

狀態：v1 實作中（2026-12-23）。決定理由見 [ADR-0001](../decisions/0001-hosting-cloudflare.md)、[ADR-0023](../decisions/0023-one-worker-for-everything.md)。

## 1. 元件
```
手機瀏覽器（Safari / Messenger 內建瀏覽器）
   │  HTTPS：靜態檔
   ▼
Cloudflare Worker
   ├─► 靜態檔（遊戲前端，建置在 dist/client）
   ├─► /api/*：建房、存檔
   ├─► /room/<代碼>：WebSocket
   ├─► Durable Object：GameRoom（每個房間一個，跑遊戲邏輯）
   └─► D1：玩家、登入 ID、關卡紀錄
```

## 1.1 前端渲染
- Three.js（WebGL），素材為 Blender 匯出的壓縮 GLB，見 [ASSETS.md](ASSETS.md)、[ADR-0006](../decisions/0006-3d-threejs-blender.md)
- 遊戲邏輯（格子、A* 尋路、tick）和渲染分開，客戶端與伺服器共用邏輯程式；渲染只負責把狀態畫出來
- 攝影機：俯視略斜，依螢幕比例自動縮放讓整個廚房在安全區內（見 [UI_LAYOUT.md](../design/UI_LAYOUT.md)）
- 介面用 HTML/CSS 疊在 3D 畫面上，方便處理安全區與無障礙

## 1.2 平台介面（Platform）
身分、邀請、存檔、分享連結放在一層薄薄的平台介面後面，遊戲邏輯不直接呼叫任何平台 API：
| 介面 | 網頁版（第一版）實作 |
|---|---|
| `identity` | 匿名 ID＋暱稱（[ADR-0002](../decisions/0002-anonymous-saves.md)） |
| `invite` | Web Share 分享面板，退而求其次複製連結 |
| `saves` | Worker API → D1，登入 ID（[ADR-0024](../decisions/0024-login-id.md)） |
| `shareLink` | `https://<網域>/r/<代碼>` |
日後上架 Discord Activities 或 Facebook Instant Games（路線圖最後一階段），只要新增該平台的實作，不動遊戲邏輯。第一版**不加入**任何平台 SDK。見 [ADR-0007](../decisions/0007-platform-interface.md)。

## 2. 房間
- 房間代碼：4 字元，避開易混淆字元（0/O、1/I/L）
- 邀請連結：`https://<網域>/r/<代碼>`，開啟後直接進入該房間
- 一個代碼對應一個 Durable Object（`idFromName(代碼)`）
- 房間閒置一段時間後關閉，代碼可回收（時間待定）

## 3. 伺服器權威
> 預測、插值、重連、弱網路處理的完整規格見 [NETWORK.md](NETWORK.md)。

- 客戶端只送「意圖」：移動到某格、與某工作站互動、按住/放開動作鍵
- Durable Object 以固定 tick 模擬：路徑、拿放、切/煮進度、燒焦、訂單、計時、計分
- 衝突（同時搶同一物品）以伺服器收到的順序決定
- 伺服器廣播狀態快照或差異；客戶端做插值讓畫面平順
- 斷線重連：用 seatToken 回到原座位（見 NETWORK.md §8）

## 4. 通訊協定
短欄位名的 JSON。唯一定義在 [`src/shared/protocol.ts`](../../src/shared/protocol.ts)（含欄位說明與收訊檢查），這裡只寫原則：
- 意圖（`mv` 移動、`it` 使用工作站、`ac` 按住、`drop` 放下）帶遞增序號 `s`，重送不會執行兩次；`k` 是客戶端估計的 tick，伺服器用來把起點往回推（[ADR-0021](../decisions/0021-move-backdating.md)）
- 遊戲狀態是一張「實體 → 內容」的表，每 2 tick 送一次差異；換局、重連時送完整一份
- 進行中的事（走路、切、煮、訂單耐心）只送開始與結束 tick，客戶端自己算進度
- 協定不相容時提高 `NET.protocolVersion`（`src/shared/config.ts`），舊頁面會提示重新整理

## 5. 存檔（D1）
- `players`：id（匿名）、暱稱、外觀 JSON、建立時間
- `logins`：登入 ID → player id
- `level_records`：每人每關一筆最佳（player id、關卡、星數、分數、人數、隊友、run id、規則版本、時間）；先比星數再比分數，每個人各自更新，見 [BENCHMARK §7](../design/BENCHMARK.md)
- `runs`：run id，防止重複寫入
- 合併：在新裝置輸入同一個登入 ID → 該裝置改用同一個 player id，訪客期間的紀錄取較好的併進去

## 6. 遊戲模擬
`Game`（`src/shared/sim/game.ts`）只依 tick 前進，不碰時間、網路、畫面，所以同一份程式可以在 Durable Object、測試、機器人裡跑出同樣結果，整個狀態能轉成 JSON 存起來再接著跑。

| 檔案 | 內容 |
|---|---|
| `rules.ts` | 把 `scoring.v1.json` 換算成 tick |
| `kitchen.ts`、`cooking.ts` | 手上的東西 × 工作站 → 唯一合理的動作；爐火狀態；桌子、餐具與指名結帳（[ADR-0027](../decisions/0027-benchmark-levels-in-sim.md)） |
| `orders.ts` | 出單排程、菜價、小費、星線 |
| `../levels/terrain.ts` | 移動流理台、小門 |

## 7. 待決
- 防作弊範圍（朋友間遊戲，先求正確不求嚴格）
- 正式環境的錯誤回報（目前只有 Workers 記錄檔）
