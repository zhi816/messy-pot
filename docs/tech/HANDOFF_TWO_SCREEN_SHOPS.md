# 交接：輕量版廚房設備＋六間兩個畫面的店面

> 摘要：把做好的六間大店（1-5、1-6、3-6、4-5、4-6、5-5）和輕量版廚房設備接進遊戲。模型都做好了，這件只寫程式，不建模、不改模型。
> 狀態：Claude 只查過資料，**一行程式都還沒寫**。**現在就可以開工**：食物（#62）和盤子的 W43 都已合進 `mac/browser-test`（ba59eef），`play-view.ts` 沒有人在改。
> 已經同意：六間店面和輕量版設備都可以放進遊戲。合併前要先交手機畫面。

## 從哪裡拿
| 東西 | 在哪裡 |
|---|---|
| 模型和說明 | 分支 `claude/shop-spaces-v1` 的 `cdc57ce`。只讀，不要推到那條分支 |
| 店面接法 | 那條分支的 `docs/art/shops-v1/TWO_SCREENS.md` |
| 設備接法 | 那條分支的 `docs/art/shops-v1/KIT_LITE.md` |
| 起點 | 最新的 `origin/mac/browser-test`，自己開 `antigravity/` 開頭的新分支，草稿 PR 的目標是 `mac/browser-test` |

只拿這些檔案，用 `git checkout cdc57ce -- <檔案>`：
- `assets/glb/kitchen/kitchen-kit-lite.glb`
- `assets/glb/shops/<關卡>-lite.glb` 和 `<關卡>.json`，六關各一組（JSON 檔名沒有 `-lite`）
- `assets/glb/shops/tables-lite.glb`、`tables.json`

**不要帶進來**：精細版（`<關卡>.glb`、`shops.glb`、`tables.glb`、那條分支的 `kitchen-kit.glb`）、`fillers.glb`、`fillers-2.glb`，還有五張 `docs/art/shops-v1/compare_*.jpg`。4-1、4-2、4-3、5-1、5-2 的店面正在重做，相關檔案不要動。

## 第一步：換輕量版設備
1. `src/client/play/scene/assets.ts` 的 `kitchenUrl` 換成 `kitchen-kit-lite.glb?url`，用不到的 `kitchen-kit.glb` 刪掉。
2. `assets/glb/manifest.json` **只換 `files["kitchen/kitchen-kit.glb"]` 這一段**，換成 `cdc57ce` 的版本。那條分支的 manifest 多了很多精細版的資料，整份蓋過來會讓下載變大，不要這樣做。
   - 已核對：顏色從 48 個變 57 個，前 48 個的順序沒變，三間店（`cosy`、`seaside`、`night`）的色票原本的值也沒變。多的是 `soil plantDark plantLight fruit glaze foam oil belt cloth`。
   - 只換模型、不換這一段，油、泡沫、輸送帶、盆栽會沒有正確顏色。
   - `kit.ts` 和 `tests/unit/play/theme.test.ts` 用這個名字當鑰匙。要改名就三個地方一起改，不改名也可以。
3. 湯鍋：`kitchen.ts` 的 `toolShape` 從 `stove_pot` 切高度 0.53 以上給廚師拿。建模那邊說切得乾淨，但沒有在遊戲裡看過，要拍一張拿著鍋子的畫面。
4. 這一步先單獨提交，拍一個舊關卡（建議 1-4，有湯鍋）前後對照。

## 第二步：接六間店
地圖已核對：六關的 `map` 和 `mac/browser-test`（ba59eef）的 `docs/levels/data` 一格都沒有不同。以後有一格不同就停下來講，不要硬接。

| 要改的地方 | 現在 | 要變成 |
|---|---|---|
| `src/client/play/model/view.ts` 的 `SHOP_LEVELS` | 只有 4-1 | 加六關，用靠近的鏡頭。加了以後 `tests/e2e/cook.ts` 會自動跟著算 |
| `scene/theme.ts` 的 `loadTheme` | 七個檔案全部一起下載，計畫都在 `shops.json` | 六關各讀自己的 `<關卡>-lite.glb` 和 `.json`，進那一關才下載。4-1 照舊 |
| `scene/theme-model.ts` 的 `build` | 一間店五個節點，全部顯示 | 每一區五個節點（`shop_4-5_a`、`shop_4-5_b`，加 `_walls`、`_out`、`_glass`、`_shade`），兩區分開做成兩組 |
| `scene/play-view.ts`、`scene/director.ts` | 換畫面時店面不變 | 只顯示現在這一區那一組，換區一起切換，兩組不能同時出現。`zones[0]`、`zones[1]` 和 `director.ts` 的 `screenIndex` 要對上，先用測試確認順序 |
| 桌椅 | 只有 `dining.json` 的桌子 | 加上 `tables.json`：`long:5x1`（4-6）、`big-round:3x2`（1-6、5-5），`seats` 寫了配哪種椅子 |
| 門 | 一定有門、朝前 | 3-6 沒有門（`door` 是空的）；1-5 的門在左牆，JSON 有 `yaw: 90` |
| 顏色 | 店的主題顏色 | JSON 的 `hall` 蓋在主題顏色上面；3-6 在 `dining.json` 沒有主題，只能用自己的 |
| 櫃子上的東西（`equipment`） | 用 `tools.glb` 的五件 | 面數是照輕量版設備算的，所以這六關要用輕量版的同名零件。3-6 還要有輸送帶（`belt`），現在不會畫 |

另外兩點：
- 3-6 右邊那區的客人站在地圖外第 8 排（`stands: true`），鏡頭下面要多留一排。圖上只看得到頭頂，看看鏡頭能不能讓臉露出來；做不到就照實寫，不要改模型。
- 爐子、飲料機、冰淇淋機已經做在店面模型裡，不要再放一次。食物要剛好落在爐面上，每種爐子都拍一張確認。

## 大小和面數的上限
- `npm run build` 會跑大小檢查：`dist/client` **全部**檔案壓縮後加起來不能超過 5,120 KB，進關才下載的也算。現在約 3,164 KB。六間店加大桌、換輕量版設備，壓縮後約多 600 KB，估計 3,770 KB 左右。上限不能調高。
- 每個畫面 40,000 個三角形以內。建模那邊算的是 14,760 到 22,004，不含人和食物。要在遊戲裡重新量，不要照抄。

## 完成條件
- [ ] `npm run check` 全過，貼真實數字
- [ ] 加測試：六關都找得到自己的店面、地圖一致、每區只有自己的節點、3-6 沒有門也不會壞
- [ ] 手機大小（667×375）的實際遊戲畫面：六關各兩個區，加一個舊關卡。圖上寫關卡和區
- [ ] 每個畫面量到的三角形數量，列一張表
- [ ] 換區、斷線重連、重新整理之後，店面和鏡頭都對
- [ ] 更新 `CHANGELOG.md`、`docs/art/ASSET_REGISTER.md`、`docs/devlog/`
- [ ] 沒看過、沒跑過的寫「還沒檢查」

拍畫面可以參考 `claude/late-foods-shots` 的 `tests/e2e/shots.spec.ts` 和 `node-chef.ts`：四位模擬玩家自己玩，每隔一段時間拍一張。那條分支只用來拍圖，不合併。

## 撞到別人的地方
盤子的工作（桌上怎麼擺、吃完變髒盤）也會改 `play-view.ts` 和 `food.ts`。這件主要改 `theme.ts`、`theme-model.ts`、`director.ts`，但 `play-view.ts` 會重疊，W43 已經合併。後面的 W49、W45 接在這件後面做，不要兩邊同時改。

## 鎖關
六關現在鎖著「即將開放」（`src/shared/levels/release.ts`）。**這件不要動那份名單**，瀏覽器測試裡鎖著的關也進得去。Claude 審過、宇看過畫面後，才由 Claude 另外打開。
4-2、4-3、5-1、5-2 的店面還在等宇看，這件不要接。
