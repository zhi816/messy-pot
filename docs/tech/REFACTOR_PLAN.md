# 重構清單（第二步，還沒動手）

> 摘要：關卡設定集中成一份、單關特例拿掉、大檔案拆開。每項寫做法、風險和順序。2026-12-31 依 `mac/browser-test` `10139ba` 盤點，行數和位置之後會變。

**開始條件**：宇或 Claude 點頭，而且正在改 `src/` 的分支（`claude/maps-sweep-016`、`claude/clearer-models`）已經合完，否則一定衝突。每一項單獨一個 PR，只搬不改行為；有畫面的附改前改後截圖。

## 順序
| 順序 | 項目 | 風險 | 先後的理由 |
|---|---|---|---|
| 0 | 縮圖工具漏拍 1-x、2-x | 低 | 現在就是壞的 |
| 1 | 關卡登記集中成一份 | 中低 | 之後每新增一關都省事，也是第 2 項的落腳處 |
| 2 | 單關特例改成資料 | 中 | 需要第 1 項 |
| 3 | 建模腳本整理 | 低（不碰線上模型） | 第 4 項要先有一個好用的匯出 |
| 4 | 載入時的模型修補寫回腳本 | 中高（畫面會變） | 要看圖、要宇同意 |
| 5 | 拆 `overlay.ts` | 中 | 只影響畫面 |
| 6 | 拆 `sim/game.ts` | 高（伺服器權威、存檔） | 最後做，一次一塊 |

## 0. 縮圖工具漏拍 1-x、2-x
`tools/thumbs/make-thumbs.mjs` 用正規表示式讀 `view.ts` 的 `SHOP_LEVELS`，但 12 間重做店面是用 `...REDESIGN_SHOPS` 展開進去的，抓不到，重跑只會拍到 13 關（已用同一個式子確認）。改成讀第 1 項的名單；第 1 項之前先讓它也讀 `REDESIGN_SHOPS`。

## 1. 關卡登記集中成一份
現在新增一間店要改的名單：`release.ts`、`model/view.ts`（`SHOP_LEVELS`、`REDESIGN_SHOPS`）、`scene/theme.ts`（25 個匯入加兩張表）、`scene/shop-thumbs.ts`（25 個匯入加一張表）。

做法：開一個 `src/client/play/shops.ts`，每關一筆（單／雙畫面、模型、JSON、縮圖、下載失敗時可否退回），其他檔案從它算出名單。可以試 Vite 的 `import.meta.glob`，有檔案就自動登記。`release.ts` 是伺服器也要讀的開放名單，維持獨立。

風險：打包後網址或分檔變了（用 `check-size` 和建置輸出比對）；單元測試要能跑同一套匯入。

## 2. 單關特例改成資料
| 位置 | 特例 | 改法 |
|---|---|---|
| `model/bubble-plan.ts` `WINDOW_LEVELS` | 4-4 泡泡不蓋窗口客人 | 關卡資料有 `window` 就套用（先確認其他有窗口的關畫面不變） |
| `model/hold.ts` `BACK_WALL_ROOM` | 4-4 多留上方空間 | 店面 JSON 加欄位 |
| `model/hold.ts` `level.id === '2-6'` | 「放下」按鈕讓砧板 | 改成「任何關蓋到就讓」，逐關比截圖 |
| `model/hud.ts` `SHORT_COACH_LEVELS` | 1-4、1-5、1-6、2-6 換區提示用短句 | 依畫面空間判斷，或關卡資料欄位 |
| `scene/overlay.ts` `level.id === '1-4'` | 泡泡尾巴較短 | 關卡資料欄位 |
| `scene/theme-model.ts` | 4-4、4-2、4-5、4-6 的模型修補 | 第 4 項 |
| `docs/levels/tools/levels.py` `WAIT_SHOP`、`LOCKED_REDESIGN` | 檢查工具的例外名單 | 移到關卡資料，寫明理由 |

風險：泡泡和按鈕位置是宇逐關看過的（問題 50、51），改判斷方式後每關都要比畫面。

## 3. 建模腳本整理
- 匯出函式在店面腳本 `shops_redesign_15_23.py` 裡，搬成獨立的共用檔；一併寫 `door`、`floor`，預設輸出到 `out/`。
- `build_standalone`、`run_qa`、`fbox`、`wbox` 在多個舊店面腳本各寫一份；改用共用的。
- 被取代的舊腳本（`shops_1_*`、`shops_breakfast.py`、`shops_5.py`）標明或移走（移走前要宇同意）；`shops_late.py` 的 1-5、1-6 指到舊版。
- 重做版讀 `art/redesign/maps/` 的地圖複本（目前和關卡資料相同），改讀 `docs/levels/data/`。
- 不用 Blender 的輕量版剔面和 `qa_shops`（相容層的 `BVHTree` 是空的）。

驗證：`python3 art/blender/compare_live.py` 前後結果相同。

## 4. 載入時的模型修補寫回腳本
`theme-model.ts` 的 `withShopPropRepairs`（約 260 行）在每次載入時改 4-2、4-4、4-5、4-6 的顏色和面；另有 4-1、4-3、4-4 直接改過 GLB（清單在 [art/blender/README §2](../../art/blender/README.md)）。一間一間把修改寫進腳本、重新匯出、比圖，通過後刪掉該間的修補和 `shop-props.test.ts` 對應的部分。

風險：重建會重算陰影和剔面，看起來可能不一樣；需要 Blender 的機器或先做好第 3 項最後一點。

## 5. 拆 `scene/overlay.ts`（約 1,590 行）
依畫的東西分到 `scene/overlay/`：點餐泡泡（`bubble`、`shell`、`order`、`patience`、`pay`）、邊緣提示（`drawAlerts`、`arrow`、`leader`）、名牌和喊話（`names`、`tags`、`shouts`）、存量牌（`stockBox`、`drawStockPills`）、上課鐘（`drawBellOverlays`）。

風險：畫布內容單元測試看不到，要比截圖；繪製順序不能變。`play-view.ts`（約 1,170 行）之後照同一方式看。

## 6. 拆 `sim/game.ts`（約 3,380 行）
一次搬一塊、各一個 PR，從最獨立的開始：
1. 型別和存檔形狀（開頭約 290 行）→ `sim/state.ts`
2. 移動檯面和輸送帶（`stepTerrain`、`stepBelts`）
3. 上課鐘、攤位架、備餐檯（`stepBell`、`visitStall`、`visitPrep`）
4. 自助餐（`visitBuffetTable`、`serveBuffet`、`stepBuffet` 一帶）
5. 出餐和收錢（`serve`、`deliver`、`settleCall`、`collect`）
6. 帶位、整桌、辦桌（`stepSeating`、`stepParty`、`stepFeast`）

風險：結果必須逐 tick 相同，舊房間的存檔要讀得回來。每塊都跑全部單元和伺服器測試、機器人完整局，加一個「拆前存檔、拆後讀回」的測試；`SAVE_VERSION` 不應該因為搬檔案而改。
