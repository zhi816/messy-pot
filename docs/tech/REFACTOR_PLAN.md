# 重構清單（第二步）

> 摘要：關卡設定集中成一份、單關特例拿掉、大檔案拆開。每項寫做法、風險和順序。第 0、1、2、5 項已做。2026-12-31 依 `mac/browser-test` `10139ba` 盤點，行數和位置之後會變。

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

## 0. 縮圖工具漏拍 1-x、2-x（已做）
`tools/thumbs/make-thumbs.mjs` 改成直接匯入名單。

## 1. 關卡登記集中成一份（已做）
名單在 `src/client/play/shops.ts`，一關一行；素材用 `import.meta.glob` 照檔名帶入。`release.ts` 是伺服器也要讀的開放名單，維持獨立。

## 2. 單關特例改成資料
**已做**（分支 `claude/refactor-2-cases`）：指名關卡的名單和判斷搬到關卡資料，欄位見 [關卡檔格式](../levels/README.md#5-關卡檔格式)。

| 原本 | 現在 |
|---|---|
| `bubble-plan.ts` `WINDOW_LEVELS`（2-1、4-4） | `ui.clearStand` |
| `hold.ts` `BACK_WALL_ROOM`（4-4） | `ui.headroom` |
| `hold.ts` `level.id === '2-6'` | `ui.clearHold` |
| `hud.ts` `SHORT_COACH_LEVELS`、`OPEN_VIEW_LEVELS` | `ui.shortZoneHint`、`ui.openZones` |
| `overlay.ts` `level.id === '1-4'` | `ui.shortTail` |
| `view.ts` `LEVEL_LOOK`（2-1 鏡頭） | `ui.camera` |
| `lessons.ts` 依關卡編號的教學表 | `ui.lessons` |
| `levels.py` `WAIT_SHOP`、`LOCKED_REDESIGN` | `waitShop`、`lockedMap`（值是理由） |

兩項原本想改成通用判斷，試算後畫面會變，所以改用欄位：
- 「有窗口的關，泡泡就不蓋客人」：4-4 沒有 `window` 欄位，4-4 和另外四關的泡泡位置會變。
- 「任何關的『放下』按鈕蓋到工作站都讓」：1-5、1-6、2-1、2-4、5-1、5-2、5-3 的鏡頭會動。

要改成通用判斷是畫面改動，另外開工、逐關給宇看。`scene/theme-model.ts` 的模型修補屬於第 4 項。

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

## 5. 拆 `scene/overlay.ts`（已做）
分支 `claude/refactor-5-overlay`。`scene/overlay.ts` 只剩畫的先後順序、點擊判定和「名牌要讓開什麼」，其餘在 `scene/overlay/`：

| 檔案 | 內容 |
|---|---|
| `pen.ts` | 顏色、字型、小圖和最基本的畫法 |
| `frame.ts` | 一格畫面的輸入和幾個檔案共用的小東西 |
| `places.ts` | 點餐、結帳泡泡放哪裡，跟著走開的客人 |
| `bubble.ts` | 泡泡怎麼畫，和「客人叫你收錢」那一條 |
| `people.ts` | 名牌、指回本人的線、手持物、喊話 |
| `edges.ts` | 叫收錢的箭頭、另一區的邊緣提示 |
| `stations.ts` | 火候和進度、自助餐數量牌、存量牌 |
| `seating.ts` | 帶位高亮和提示、候位人數牌、大桌預告 |
| `marks.ts` | 教學框、補貨框、外帶窗口 |
| `bell.ts` | 上課鐘的份數牌和學生泡泡 |
| `floats.ts` | 往上飄的分數 |

確認方式：拆前拆後各跑一次 25 關、3 種畫面尺寸共 23,502 個畫格，畫布上的每一個動作和點擊判定完全相同。`play-view.ts`（約 1,240 行）之後照同一方式看。

## 6. 拆 `sim/game.ts`（約 3,380 行）
一次搬一塊、各一個 PR，從最獨立的開始：
1. 型別和存檔形狀（開頭約 290 行）→ `sim/state.ts`
2. 移動檯面和輸送帶（`stepTerrain`、`stepBelts`）
3. 上課鐘、攤位架、備餐檯（`stepBell`、`visitStall`、`visitPrep`）
4. 自助餐（`visitBuffetTable`、`serveBuffet`、`stepBuffet` 一帶）
5. 出餐和收錢（`serve`、`deliver`、`settleCall`、`collect`）
6. 帶位、整桌、辦桌（`stepSeating`、`stepParty`、`stepFeast`）

風險：結果必須逐 tick 相同，舊房間的存檔要讀得回來。每塊都跑全部單元和伺服器測試、機器人完整局，加一個「拆前存檔、拆後讀回」的測試；`SAVE_VERSION` 不應該因為搬檔案而改。
