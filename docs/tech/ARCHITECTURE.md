# ARCHITECTURE — 技術架構

> 摘要：前端放 Cloudflare Pages；每個遊戲房間是一個 Durable Object，透過 WebSocket 連線並由伺服器決定所有結果；存檔放 D1，用匿名 ID 與存檔代碼。通訊協定與 tick 率在第一個原型時定案。

狀態：草稿 v0.1（2026-12-22）。決定理由見 [ADR-0001](../decisions/0001-hosting-cloudflare.md)。

## 1. 元件
```
手機瀏覽器（Safari / Messenger 內建瀏覽器）
   │  HTTPS：靜態檔
   ▼
Cloudflare Pages（遊戲前端）
   │  WebSocket：/room/<代碼>
   ▼
Cloudflare Worker（路由、建房、存檔 API）
   ├─► Durable Object：GameRoom（每個房間一個，跑遊戲邏輯）
   └─► D1：玩家、存檔代碼、關卡紀錄
```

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

## 4. 通訊協定（草案）
JSON 訊息，之後視頻寬改二進位。
| 方向 | type | 內容 |
|---|---|---|
| C→S | `join` | playerId、暱稱、角色外觀、seatToken（重連時） |
| C→S | `move` | seq、目標格子 |
| C→S | `interact` | seq、工作站 id |
| C→S | `action` | seq、`start` / `stop`（切、洗） |
| C→S | `ping` / `away` | 心跳；切到背景 |
| S→C | `ack` | 已處理的 seq |
| S→C | `state` | tick、玩家位置、物品、工作站、訂單、時間 |
| S→C | `event` | 出餐、燒焦、關卡結束等 |

## 5. 存檔（D1）
- `players`：id（匿名）、暱稱、外觀 JSON、建立時間
- `save_codes`：6 字元代碼 → player id
- `level_records`：player id、關卡、最佳星數、最佳分數
- 合併：在新裝置輸入存檔代碼 → 該裝置改用同一個 player id

## 6. 待決
- tick 率、快照頻率（初始目標見 NETWORK.md）
- 前端框架或遊戲引擎
- 防作弊範圍（朋友間遊戲，先求正確不求嚴格）
- 監控與錯誤回報
