# 弱網路與斷線測試涵蓋對照表（NETWORK.md §11.3）

> 摘要：本文件由 `[Antigravity]` 於 2026-12-23 建立，對照 [NETWORK.md](../tech/NETWORK.md) §11.3 與協作板 W7 要求，列出每個情境與檢查條件由哪些單元、伺服器與真實 Chrome 測試涵蓋，以及尚需實體手機測試的項目。
> 起點分支：`mac/browser-test`（`1c7936c`）。本次只新增測試與文件，未修改任何產品程式碼。

## 1. §11.3 情境涵蓋總表

| §11.3 情境／規則 | 條件 | 單元測試（客戶端模擬） | 伺服器測試（Durable Object） | 真實 Chrome E2E | 備註 |
|---|---|---|---|---|---|
| 良好 | RTT 30 ms、抖動 5 ms、遺失 0% | `tests/unit/net/weak.test.ts`（2P）、`tests/unit/net/weak-gaps.test.ts`（**1、3、4P** 走路＋工作站、1–4P 途中斷線） | — | `tests/e2e/situations.spec.ts`：`弱網路 good：兩人玩完一關` | 含頻寬 `< 5 KB/s` 與 `corrections / taps` 門檻 |
| 一般 4G | RTT 100 ms、抖動 30 ms、遺失 0.5% | `weak.test.ts`（2P）、`weak-gaps.test.ts`（**1、3、4P** 走路＋工作站、1–4P 途中斷線） | — | `situations.spec.ts`：`弱網路 4g：兩人玩完一關` | — |
| 差 | RTT 300 ms、抖動 100 ms、遺失 2% | `weak.test.ts`（2P）、`weak-gaps.test.ts`（**1、3、4P** 走路＋工作站、1–4P 途中斷線） | — | `situations.spec.ts`：`弱網路 bad：兩人玩完一關` | 另測 `bad` 無遺失純走路零修正 |
| 很差 | RTT 600 ms、抖動 200 ms、遺失 5%、每 30 秒卡住 1 秒 | `weak.test.ts`（2P）、`weak-gaps.test.ts`（**1、3、4P** 走路＋工作站、1–4P 途中斷線） | — | `situations.spec.ts`：`弱網路 awful：兩人玩完一關` | 另測 `freeze` 與殭屍連線 |
| 換網路 | 遊戲中 Wi-Fi → 4G | `connection.test.ts`：`換網路有 online 事件`、`weak-gaps.test.ts`：**Wi-Fi → 4G 有/無 online 事件（2 則）** | — | `situations.spec.ts`：`斷線 15 秒`（CDP 離線恢復） | 有事件 3 秒內回到原座位；無事件靠心跳逾時重連 |
| 背景（10 秒） | 切出 10 秒 | `session.test.ts`：`切到背景與回來`（5 秒）、`weak-gaps.test.ts`：**背景 10 秒（連線仍在／被凍結 strand）** | `tests/server/weak-network.test.ts`：**3P 一人背景 10 秒、單人背景 10 秒** | — | 過 `NET.awayGraceMs`（3 秒）才算離線；回來同步完整快照 |
| 背景（60 秒） | 切出 60 秒 | `weak-gaps.test.ts`：**背景 60 秒（連線仍在／被凍結 strand）** | `weak-network.test.ts`：**3P 一人背景 60 秒（靜默後重連）** | — | 多人計時不停；超過 `SERVER.silence.busy.drop`（30 秒）由伺服器回收後重連 |
| 背景（90 秒） | 切出 90 秒 | `weak-gaps.test.ts`：**背景 90 秒（連線仍在／被凍結 strand）** | `weak-network.test.ts`：**3P 一人背景 90 秒、單人背景 90 秒（滿 63 秒結束不寫紀錄）** | — | 單人含 `GET /api/me` 驗證 `records === []` |
| 鎖螢幕（30 秒） | 鎖 30 秒（背景＋斷線） | —（斷線重連已由 `weak-gaps.test.ts` 涵蓋） | `weak-network.test.ts`：**單人鎖螢幕 30 秒、2P 全員鎖螢幕 30 秒、3P 一人鎖螢幕 30 秒** | — | 單人／全員暫停後 60 秒內回來倒數繼續 |
| 鎖螢幕（2 分鐘） | 鎖 2 分鐘 | — | `weak-network.test.ts`：**2P 全員鎖螢幕 2 分鐘（結束回大廳、雙方不寫紀錄）** | — | 驗證 `GET /api/me` 雙方皆無紀錄 |
| 混合房間 | 3 人良好＋1 人「很差」 | `weak.test.ts`（2P good+awful）、`weak-gaps.test.ts`：**4P（3 good + 1 awful）純移動與走路＋工作站（2 則）** | — | `situations.spec.ts`：**`混合房間：三人良好加一人很差，四人玩完一關`** | 驗證 3 位良好玩家零校正／零重連，4 人結算一致 |

## 2. 斷線規則與 W7 追加情境

| 情境 | 單元測試 | 伺服器測試 | 真實 Chrome E2E |
|---|---|---|---|
| 2–4 人局一人斷線：計時不停、回來接回原位 | `weak-gaps.test.ts`（2、3、4P × 4 網路） | `play.test.ts`（2P）、`weak-network.test.ts`（**3P、4P**） | `situations.spec.ts`：`斷線 15 秒`（2P） |
| 單人／全員斷線暫停，60 秒內回來繼續 | — | `play.test.ts`（2P）、`weak-network.test.ts`（**單人 30 秒**） | — |
| 單人／全員斷線超過 60 秒結束且不寫入紀錄 | — | `play.test.ts`（2P 全員背景）、`weak-network.test.ts`（**單人斷線 >60 秒、單人背景 90 秒、2P 鎖螢幕 2 分鐘**） | — |
| 兩個人同時斷線（3P、4P） | `weak-gaps.test.ts`（**3P bad、4P 4g**） | `weak-network.test.ts`（**3P、4P 兩人同時斷線＋星線補償＋全體一致**） | `situations.spec.ts`：**`三人局兩人同時斷線且手上拿著東西`** |
| 手上拿著東西時斷線（<10 秒／≥10 秒） | `kitchen.test.ts`（sim 層）、`weak-gaps.test.ts`（**5 秒留手、12 秒放檯面隊友拿走、3P 兩人同時 12 秒**） | `weak-network.test.ts`（**5 秒留手、11 秒放檯面甲拿走、3P 兩人同時 11 秒落於不同空檯面**） | `situations.spec.ts`：**`三人局兩人同時斷線且手上拿著東西`**（確認 13 秒後皆放下並順利重連） |
| 高延遲下搶同一個東西防重複 | `weak-gaps.test.ts`（**`good + awful` 同時點同一檯面**） | — | — |
| 重新整理／斷線時無網路／大廳斷線／雙分頁 | `connection.test.ts`、`session.test.ts` | `room.test.ts`、`play.test.ts` | `rough.spec.ts`、`situations.spec.ts` |
| 房間重啟／休眠／壞訊息與限流 | — | `room.test.ts`、`play.test.ts` | — |

## 3. §11.3 五項共同檢查條件與 §1 目標對照

| 檢查條件 | 涵蓋方式 |
|---|---|
| 不會卡死 | 所有情境皆以動作確認（`ack`、抵達目標、或整局結算 `phase === 'result'`）收尾 |
| 不會兩人拿到同一個東西 | `weak-gaps.test.ts` 檢查 `total === 1` 與 `held <= 1`、兩人同時掉落佔兩個不同空檯面；`weak-network.test.ts` 驗證 `Object.fromEntries(client.entities)` 等於伺服器 `gameOf(code)` |
| 計時正確 | `weak-gaps.test.ts` 檢查 `backwards === 0` 與 `clock < CLOCK_LIMIT[net]`；`weak-network.test.ts` 驗證暫停期間 `tick` 不跳走 |
| 重連回原座位 | 單元、伺服器、Chrome E2E 全數斷言 `me` 不變、原意圖不重複執行（序號唯一） |
| 畫面沒有長時間瞬移 | `weak-gaps.test.ts` 與 `weak.test.ts` 檢查未宣告 `snap` 時單畫格位移 `< NET.snapCells`、`good`/`4g` 零 `snaps`、靜止後位置誤差 `< 0.01` 格 |
| 下行頻寬平均 `< 5 KB/s`（§1） | `weak-gaps.test.ts` 對 1、3、4 人 × 四種網路驗證每玩家平均下行 `< 5120 B/s` |

## 4. 本次實測結果（2026-12-24 修正後）

- **合併基準**：`mac/browser-test` @ `4acac23`。
- **`weak-network.test.ts` + `room.test.ts` 連續執行 10 次**：**10／10 全數通過**（每次 2 檔共 **56／56**：`room.test.ts` 38、`weak-network.test.ts` 18；總耗時 1m12s）。
- **`npm run check`**：通過（Biome 格式、TypeScript 型別、40 個測試檔共 **734／734** 通過、建置大小 **597.6 KB / 5120.0 KB**）。
  - 新增 `tests/unit/net/weak-gaps.test.ts`：**44／44** 通過。
  - 新增 `tests/server/weak-network.test.ts`：**18／18** 通過。
- **`npx playwright test situations rough`（真實 Chrome，2026-12-23 原 PR 實測，本次僅修正測試同步、未改動正式碼與 E2E）**：**21／21 全數通過**（13.5m）。
  - 弱網路 `good`：510 分 3★（門檻 `130,255,395`），送出 17，fires 0。
  - 弱網路 `4g`：495 分 3★，送出 17，fires 0。
  - 弱網路 `bad`：445 分 3★，送出 16，fires 0。
  - 弱網路 `awful`：470 分 3★，送出 16，fires 0。
  - 4 人局 `1-3` 長名字：1060 分 3★，送出 29，走掉 2。
  - 斷線 15 秒：回來花了 104 ms，斷線期間送出 2。
  - 新增「三人局兩人同時斷線且手上拿著東西」：通過（1.5m）。註：CDP 離線不會送關閉訊框，伺服器會先等 `SERVER.silence.busy.off`（10 秒）判定離線，再等 `RULES.dropHeldTicks`（10 秒）自動放下物品，重連回原位並繼續操作正常（`host` 零錯誤，`g1`/`g2` 僅過濾 CDP 離線預期的 `ERR_INTERNET_DISCONNECTED`）。
  - 新增「混合房間：三人良好加一人很差（4P `1-1`）」：780 分 3★，送出 26，點擊 `101、103、93、84`，4 人結算一致、零錯誤（5.0m）。

## 5. 仍需實體手機測試的項目（不在自動化範圍）

- [NETWORK.md §11.6](../tech/NETWORK.md)：邊用 Messenger 語音通話邊玩（iPhone Safari、Android Chrome、Messenger 內建瀏覽器）
- 真正的 Wi-Fi ↔ 4G 切換、進電梯、低電量模式、鎖螢幕真實耗時（非模擬 `away` / `close`）
- 部署到 Cloudflare 正式環境後從台灣行動網路實測 RTT 與抖動
