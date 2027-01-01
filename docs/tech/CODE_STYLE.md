# 程式寫法（所有 AI 和開發者都照這份）

> 摘要：東西該放哪、什麼時候用現成的、新增一關要改哪些地方、為什麼不能再為單一關卡寫補丁。技術棧、程式地圖和必守規則在 [AGENTS.md](../../AGENTS.md)，這裡不重複。

## 1. 東西該放哪
先看 [AGENTS.md「程式地圖」](../../AGENTS.md)。常放錯的補在這裡：

| 要加的東西 | 放哪 | 判斷方式 |
|---|---|---|
| 玩法規則 | `src/shared/sim/` | 會影響分數或其他玩家看到的結果，就由伺服器決定 |
| 玩法數值 | `docs/design/scoring.v1.json` | 調平衡不改程式 |
| 某一關的設定 | `docs/levels/data/<關>.json` | 只有某幾關不一樣的事，寫成資料 |
| 畫面的計算（位置、大小、要不要顯示） | `src/client/play/model/` | 不碰 DOM 和 Three.js，要有單元測試 |
| 把計算結果畫出來 | `src/client/play/scene/`（3D）、`play/ui/`（介面） | 裡面不決定規則 |
| 3D 上面那層 2D 畫布（泡泡、名牌、牌子） | `scene/overlay/` 依畫的東西分檔 | `scene/overlay.ts` 只排先後順序和接點擊 |
| 模型和建模腳本 | `art/blender/`、`assets/glb/` | 店面照 [shop-modeling](../../.claude/skills/shop-modeling/SKILL.md) |
| 只在開發時跑的工具 | `tools/`、`scripts/` | 不被遊戲匯入 |

## 2. 先用現成的
1. 寫新函式前，先在同一層搜有沒有做同一件事的（函式名、畫面上的字、用到的常數）。
2. 有就用。差一點就加參數，原本呼叫的地方結果要一樣。
3. 第二個地方要用到時，搬到共用檔，兩邊都改成呼叫它；不要複製一份。
4. 同一個數字或名單只留一份。其他地方匯入它，不要再抄（需要同步的名單，寫一個會擋下不一致的測試，像 `tests/unit/play/shop-thumbs.test.ts`）。
5. 大檔案（例如 `sim/game.ts`、`scene/play-view.ts`）不要再往裡面塞獨立的新功能：放進新檔，原檔只呼叫。拆舊內容照 [REFACTOR_PLAN](REFACTOR_PLAN.md)，不要順手拆。

## 3. 新增一關要改哪些地方
照順序做。

**關卡本身**
1. `docs/levels/data/<關>.json`，格式見 [levels/README §5](../levels/README.md)。用到新符號、食材、食譜或場地時改 `catalog.json`。
2. `python3 -I docs/levels/tools/levels.py check`、`write`、`tune`、`sim`（[levels/README §6](../levels/README.md)）。
3. `src/shared/levels/data.ts`：匯入並加進 `RAW_LEVELS`。
4. `src/shared/levels/release.ts`：還不開放的放進 `soon`。
5. 新場地才需要：`levels/types.ts` 的 `VenueId`、`sim/orders.ts` 的 `crewTimetable`，再搜現有場地代號（如 `alley-diner`）看還有誰要加。

**店面**（先照 [shop-modeling](../../.claude/skills/shop-modeling/SKILL.md) 做好、宇看過）

6. `assets/glb/shops/<關>-lite.glb`、`<關>.json`。
7. `src/client/play/shops.ts`：加一行。`shared` 寫它和哪個共用檔一起載（`tools` 或 `tables`）；下載失敗能退回簡單畫面的加 `fallback`。模型、JSON、縮圖照檔名帶入，不用寫匯入。
8. `node tools/thumbs/make-thumbs.mjs` 拍縮圖（`assets/thumbs/<關>.webp`）。

**收尾**

9. 測試：`tests/unit/levels.test.ts`（關卡數和名單）、`tests/unit/play/theme.test.ts`、`shops.test.ts`、`shop-thumbs.test.ts`。
10. 文件：`docs/levels/README.md`、`docs/art/ASSET_REGISTER.md`、`CHANGELOG.md`。
11. 照階段跑測試：只動這一關的資料和模型用 `npm run check:level -- <關卡>`，合併用 `npm run check:merge -- <關卡>`（[REGRESSION](../REGRESSION.md)「各階段跑什麼」）。

## 4. 不可以為單一關卡寫補丁
程式裡不要再新增這些寫法：
- `level.id === '2-6'`、`new Set(['4-4'])` 這種指名關卡的判斷或名單（上面第 3 節要登記的名單除外）。
- 寫死某一關模型裡的座標。
- 載入時改某一間店的顏色或面。

改用：

| 情況 | 做法 |
|---|---|
| 某種關卡要不同行為 | 從地圖或關卡資料判斷（例如換區提示用地圖有沒有 `X` 判斷樓梯），或在關卡資料的 `ui` 加一個欄位（型別 `LevelUi`） |
| 某間店的畫面要留位置、招牌被蓋 | 在關卡資料的 `ui`（例如 `headroom`）或店面 JSON 加欄位，讓程式讀欄位 |
| 模型有錯 | 改建模腳本、重新匯出 |

剩下的特例只有 `scene/theme-model.ts` 的模型修補（[REFACTOR_PLAN](REFACTOR_PLAN.md) 第 4 項），不要照著抄。趕著上線、非加特例不可時，先問宇，並在那一項加一列。

## 5. 寫法
- TypeScript 嚴格模式；排版和 lint 用 Biome（`npm run format`、`npm run lint`）。
- 註解寫繁體中文，寫「為什麼」，不寫程式看得出來的事。和問題有關的附問題編號。
- `src/shared/sim/` 只依 tick 前進：不用 `Date.now`、`Math.random`、畫面或網路。亂數用存進存檔的種子。
- 存檔內容的形狀變了，提高 `SAVE_VERSION`；通訊協定不相容，提高 `NET.protocolVersion`（[ARCHITECTURE §4](ARCHITECTURE.md)）。
- 修問題要附抓得到它的測試（[REGRESSION.md](../REGRESSION.md)）。
- 提交前 `npm run check`。沒跑、沒看的事直接寫出來。
