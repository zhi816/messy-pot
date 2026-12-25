# Cloudflare 免費方案額度實測（後期關卡 4 人）

> 摘要：用 `tests/server/late-budget.test.ts` 讓四個機器人透過真實 WebSocket 把 `3-6`、`1-6`、`4-6`、`5-6` 從開店玩到結算（含 `5-6` 中途斷線 15 秒再重連），對照 2026-12-25 查詢的 Cloudflare 官方免費額度，算出一天可以玩幾局。

**結論（一句話）：照最吃資源的後期 4 人 4 分鐘關卡（`1-6`）保守計算，Cloudflare 免費方案每天約可玩 376–411 局（瓶頸在 Durable Objects 醒著時間 13,000 GB-s／日；幾個朋友一天玩 10–20 局只用掉不到 5% 額度）。**

## 1. 實測數據（4 人真 WebSocket 全程）

| 關卡 | 局時（模擬） | 分數／星／出餐 | DO 寫入（列） | D1 新增列 | 上行 WS（則） | 下行平均（則／人） | 下行最大（KB／人） | 下行合計（KB） | 斷線 15s 重連完整快照 |
|---|---:|---|---:|---|---:|---:|---:|---:|---:|
| 3-6 | 201s | 1135／3★／18 份 | 95 | 1 run + 4 rec | 3,833 | 1,486 | 252.5 | 1,009.8 | — |
| 1-6 | 240s | 650／3★／16 份 | 111 | 1 run + 4 rec | 4,761 | 1,830 | 344.9 | 1,379.2 | — |
| 4-6 | 211s | 1045／3★／17 份 | 99 | 1 run + 4 rec | 4,037 | 1,487 | 255.5 | 1,021.8 | — |
| 5-6 | 208s | 620／3★／14 份 | 99 | 1 run + 4 rec | 3,953 | 1,477 | 307.4 | 1,229.5 | — |
| 5-6（含斷線 15s） | 221s | 735／3★／16 份 | 105 | 1 run + 4 rec | 4,152 | 1,504 | 324.8 | 1,250.2 | **1.22 KB** |

註：
- 每一局結算後 `timer` 皆確認為 `null`（沒有繼續醒著）。
- 5 場實測的 DO 寫入介於 **95–111 列**，均低於現有 `budget.test.ts` 的 **150 列** 上限。
- 測試迴圈每 4 tick（0.2 秒）就會送一次 `ping`，所以「上行 WS」是比真人高很多的保守上限；真人實際心跳為 `NET.pingMs = 2000 ms`（每 2 秒 1 次）。

## 2. Cloudflare 官方免費額度（查詢日期：2026-12-25）

| 項目 | 免費方案每日上限（UTC 00:00 重置） | 來源 |
|---|---|---|
| Durable Objects 請求數 | 100,000 requests／日（上行 WebSocket 訊息以 **20:1** 折算請求；下行免費） | [Durable Objects Pricing](https://developers.cloudflare.com/durable-objects/platform/pricing/) |
| Durable Objects 執行時間 | 13,000 GB-s／日（每個 DO 記憶體固定按 128 MB = 0.128 GB 計） | [Durable Objects Pricing](https://developers.cloudflare.com/durable-objects/platform/pricing/) |
| Durable Objects SQL 寫入 | 100,000 rows written／日 | [Durable Objects Pricing](https://developers.cloudflare.com/durable-objects/platform/pricing/) |
| Durable Objects SQL 讀取 | 50,000,000 rows read／日 | [Durable Objects Pricing](https://developers.cloudflare.com/durable-objects/platform/pricing/) |
| D1 寫入／讀取 | 100,000 rows written／日、5,000,000 rows read／日 | [D1 Pricing](https://developers.cloudflare.com/d1/platform/pricing/) |
| Workers 請求數 | 100,000 requests／日 | [Workers Pricing](https://developers.cloudflare.com/workers/platform/pricing/) |

## 3. 逐項算法（以最重關卡 `1-6` 4 人、240 秒為基準）

| 配額維度 | 每局耗用（`1-6` 4P） | 每日上限 | 估算可玩局數／日 |
|---|---:|---:|---:|
| **DO 醒著時間（瓶頸）** | `240s × 0.128 GB = 30.72 GB-s`（含 30s 選關／結算緩衝：`34.56 GB-s`） | 13,000 GB-s | **376–423 局** |
| **DO 請求數（測試高頻 ping 保守值）** | `4,761 / 20 + 5 ≈ 243` | 100,000 | **411 局** |
| DO 請求數（真人實際心跳 2s／次估算） | `≈ 480 (ping) + 600 (操作) = 1,080 → /20 + 5 ≈ 59` | 100,000 | ≈ 1,694 局 |
| **DO 寫入列數** | `111 列` | 100,000 | **900 局** |
| **D1 寫入列數** | 老玩家 `5 列`（`1 run + 4 rec`）／全新帳號另加 `8 列` | 100,000 | **7,692–20,000 局** |
| **Workers 請求數** | 約 `9–20`（開房、WS 握手、個人資料） | 100,000 | **5,000–11,111 局** |

## 4. 斷線重連與流量觀察
- `5-6` 中途斷線 15 秒再重連，補齊狀態的完整快照（`f: 1`）僅 **1.22 KB**，不會因為斷線重連暴增流量或 DO 寫入（僅多 `6` 列：`99 → 105`）。
- 4 人完整一局 `1-6` 每位玩家下載遊戲封包最多 **344.9 KB**（約 **1.4 KB／秒**），即使手機弱網路也很輕量。
- 提醒：真正的免費額度保護關鍵是「沒在玩就讓房間休眠（`timer === null`）」，目前 `budget.test.ts` 與 `late-budget.test.ts` 都已守住這一條。
