# 後期關卡弱網路與斷線實測表（W31）

> 摘要：本報告由 `[Antigravity]` 於 2026-12-25 執行，新增 [late.spec.ts](../../tests/e2e/late.spec.ts) 驗證四個後期關卡機制（`3-6` `×4` 批次、`4-6` 整桌客人預告、`5-6` 半場換菜與自助餐檯存量、雙畫面跨區重整）在弱網路與斷線重連後的一致性。
> **未修改任何 `src/` 程式碼**；4 個情境各連跑 3 次，共 **12/12 全部通過**（總耗時 8.8 分鐘），無卡住、無分數／存量／客人數量不一致，也無非預期的 console/page 錯誤。

## 1. 測試環境與重現指令

- **機器**：Apple M1、macOS 15.6.1、Node `v24.9.0`、Google Chrome（Playwright 真實瀏覽器，`--enable-gpu`）
- **測試指令**（確認無其他 Playwright／Wrangler／Workerd 行程且 `8798` 埠空閒後執行）：

```bash
E2E_PORT=8798 npx playwright test tests/e2e/late.spec.ts --repeat-each=3 --workers=2
```

- **測試設計說明**：
  - `tests/e2e/cook.ts` 僅新增唯讀查詢 helper（`score()`、`screenIndex()`、`partyWire()`、`orderList()`、`buffetStocks()`、`guestSummary()`）與 `walkToZone()`（點擊門墊透過遊戲原本的 `stepAcrossMat` 跨區），**未放寬任何既有測試**。
  - **W31-1 改用 4 人局的原因**：依 `docs/design/scoring.v1.json` 的 `customerTypes.batch.byCrew`（`1: 2, 2: 2, 3: 3, 4: 4`），只有 4 人局才會出完整的 `×4` 批次訂單。
  - **預期的瀏覽器訊息過濾**：以 CDP `Network.emulateNetworkConditions(offline: true)` 切斷網路期間，Chrome 會印出 `ERR_INTERNET_DISCONNECTED`，斷言僅排除這項預期離線錯誤，其餘 `console.error`／`pageerror` 一律視為失敗。

## 2. 四情境 × 3 次實測結果

| 情境 | 關卡與條件 | 第 1 次 | 第 2 次 | 第 3 次 | 通過率 |
|---|---|---|---|---|---|
| **W31-1** | `3-6` 校慶午餐（4 人）：`×4` 批次做到一半斷線 12 秒，其他三人繼續做，重連後四人分數／訂單／客人一致且可續玩 | 通過（1.2m）`batch=o0(got=1) score=100 orders=4 taps=49,43,48,49` | 通過（1.2m）`batch=o0(got=1) score=100 orders=4 taps=44,44,52,50` | 通過（1.1m）`batch=o0(got=1) score=165 orders=2 taps=49,39,46,54` | **3/3** |
| **W31-2** | `4-6` 商場美食廣場（2 人）：整桌預告 `t0`（`in=0`）期間斷線，等第一位客人進門時接回，兩邊分數／訂單／客人一致且可續玩 | 通過（1.6m）`partyIn=1 score=175 orders=5 walks=0 eating=0` | 通過（1.8m）`partyIn=1 score=155 orders=4 walks=1 eating=1` | 通過（2.3m）`partyIn=1 score=90 orders=4 walks=1 eating=0` | **3/3** |
| **W31-3** | `5-6` 渡輪大餐（2 人，新地圖 `2311e12`）：客端掛 `?net=awful&debug=1`，於半場換菜前 6 秒斷線、換菜事件（`half`）後接回，在單一 `expect.poll` 內同時確認至少一槽 `stock > 0` 且兩邊 4 個自助餐檯存量與菜色／分數／客人完全一致 | 通過（3.2m）`score=300 buffets=grilled-tomato:0/4, fried-shrimp:0/3, fried-drumstick:1/3, sauteed-greens:0/3` | 通過（3.2m）`score=300 buffets=grilled-tomato:0/4, fried-shrimp:0/3, fried-drumstick:1/3, sauteed-greens:0/3` | 通過（3.0m）`score=285 buffets=grilled-tomato:0/4, fried-shrimp:0/3, fried-drumstick:1/3, sauteed-greens:0/3` | **3/3** |
| **W31-4** | `4-6` 商場美食廣場（2 人）：兩人分處 0 區（中庭）與 1 區（廚房），1 區玩家重新整理後回到原本的 1 區，分數／客人一致且可續玩 | 通過（14.8s）`hostZone=0 before=1 after=1 score=0` | 通過（14.8s）`hostZone=0 before=1 after=1 score=0` | 通過（14.9s）`hostZone=0 before=1 after=1 score=0` | **3/3** |

## 3. 檢查項目與發現

- **沒有卡住**：每個情境重連或重新整理後，所有在場玩家皆能再執行至少 3–4 次有效點擊操作。
- **分數、訂單、自助餐檯存量一致**：重連後在輪詢期限內，所有玩家看到的分數、每張訂單的 `r` 與 `got` 進度、以及 `5-6` 全部 4 座自助餐檯（含 `b` 槽由薯條換成炸蝦）的 `dish`／`stock`／`cap`／`next` 完全相同。
- **沒有多出或少掉客人**：`guestSummary()`（`o*` 訂單鍵、`w*` 走進門中客人、`eat`/`again` 用餐與續點座位、`n` 指名結帳）在所有玩家端完全一致。
- **雙畫面重整**：重新整理後 `guest` 回到原本的 1 區（`guestZoneBefore=1` → `guestZoneAfter=1`），`host` 仍在 0 區，沒有誤切畫面。
- **過程中未發現 `src/` 缺陷**；開發與審查修正都在測試本身：① W31-1 改用 4 人局以觸發真正的 `×4` 批次；② W31-3 依審查改在單一 `expect.poll`（`intervals: [100, 150, 200]`）同時確認 `stock > 0` 與兩邊一致且不重讀避免競態，並於新 `5-6` 地圖（`2311e12`）連跑 3/3 通過；③ W31-4 的 `walkToZone()` 改為點擊門墊透過遊戲原本的 `stepAcrossMat` 跨區。

## 2026-12-25 之後的地圖（W39）

- **程式版本**：`mac/browser-test`（`ba59eef`，已含 11 張加寬／雙走道新地圖與食物模型）
- **鎖關狀態與 `late.spec.ts`**：`src/shared/levels/release.ts`（ADR-0048，`soon = ['1-5', '1-6', '3-6', '4-5', '4-6', '5-5', '5-6']`）**已合併**在 `mac/browser-test`，依 W39 規範**跳過 `tests/e2e/late.spec.ts`**（其測試目標 `3-6`、`4-6`、`5-6` 屬測試版暫鎖關卡）。
- **指令與環境**：Apple M1 Google Chrome（`667×375`），確認無其他 `playwright|wrangler|workerd` 執行且埠 `8798` 空閒後執行：
  ```bash
  E2E_PORT=8798 E2E_WORKERS=2 npx playwright test tests/e2e/situations.spec.ts tests/e2e/rough.spec.ts
  ```
- **總結果：22／22 全部通過**（`situations.spec.ts` 15 項 + `rough.spec.ts` 7 項，總耗時 **14.6 分鐘**，無失敗、無重跑、未改任何測試或 `src/`）。

### 前一次（W7／`network-coverage.md`）vs 本次（W39 新地圖）並排對照

| 情境 | 前一次結果（舊地圖） | 本次 W39（新地圖 `ba59eef`） | 耗時 |
|---|---|---|---|
| **弱網路 `good`**（1-1 雙人） | 510 分 3★（門檻 `130,255,395`），送出 17 | **510 分 3★**（門檻 `130,250,400`），送出 17，fires 0 | 3.2m |
| **弱網路 `4g`**（1-1 雙人） | 495 分 3★，送出 17 | **510 分 3★**（門檻 `130,250,400`），送出 17，fires 0 | 3.2m |
| **弱網路 `bad`**（1-1 雙人） | 445 分 3★，送出 16 | **510 分 3★**（門檻 `130,250,400`），送出 17，fires 0 | 3.2m |
| **弱網路 `awful`**（1-1 雙人） | 470 分 3★，送出 16 | **480 分 3★**（門檻 `130,250,400`），送出 16，fires 0 | 3.1m |
| **混合房間（3 good + 1 awful）** | 通過（見 W7） | **810 分 3★**，送出 27（點擊 `91,96,93,96`） | 3.4m |
| **四人、名字都很長（`1-3` 新地圖）** | 1095 分（舊 1-3，2026-12-23） | **1005 分 3★**，送出 28，走掉 0 | 4.4m |
| **斷線 15 秒＋重整＋房主離開** | 回來 104 ms，斷線期間送出 2 | 通過（回來 **105 ms**，斷線期間送出 **2**） | 1.1m |
| **三人局兩人同時斷線且手上拿著東西** | 通過（1.5m） | **通過** | 36.7s |
| **一個人玩：暫停／切分頁／回選關** | 通過 | **通過** | 48.6s |
| **登入 ID：建立／取消／換機接回** | 通過 | **通過** | 2.5s |
| **打錯房號、房間滿了** | 通過 | **通過** | 6.8s |
| **中途才來的朋友：旁觀等下一關** | 通過 | **通過** | 27.8s |
| **手機直著拿：提示轉向／橫著玩** | 通過 | **通過** | 38.7s |
| **各種手機尺寸的版面** | 通過 | **通過** | 27.4s |
| **每一種表情、髮型、帽子、配件** | 通過 | **通過** | 10.2s |
| **同一個人開第二個分頁** | 通過 | **通過** | 26.5s |
| **重新整理時剛好連不上** | 通過 | **通過** | 17.0s |
| **大廳斷線＋換造型時開始** | 通過 | **通過** | 9.6s |
| **手機直著開連結** | 通過 | **通過** | 1.6s |
| **一個人玩轉成直的暫停／轉回繼續** | 通過 | **通過** | 14.5s |
| **瀏覽器畫不出 3D** | 通過 | **通過** | 281ms |
| **顯示記憶體收走再還回來** | 通過 | **通過** | 4.1s |
| **`late.spec.ts`（3-6／4-6／5-6）** | W31 12/12 通過 | **跳過**（鎖關 ADR-0048 已合併，待後續解鎖再測） | — |
