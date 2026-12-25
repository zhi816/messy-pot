# Changelog

> 摘要：記錄每個版本的重要改動，格式依 [Keep a Changelog](https://keepachangelog.com/zh-TW/1.1.0/)，版本號依 [語意化版本](https://semver.org/lang/zh-TW/)。

## [Unreleased]
### Changed
- 5-2 多加檯面：廚房中間一座中島、右前角多一格，空檯面 4 格變 7 格；地圖和店面要一起換，新格子在 `docs/art/shops-v1/5-2_map.json`；還沒放進遊戲
- 五間店面照 12/25 的新地圖重做：4-1、4-2、4-3 是 13×9，5-1、5-2 是 13×8；門口和爐子到每張桌子都有兩條不重疊的路；整個畫面 16,298 到 20,914 面；還沒放進遊戲，前後對照見 `docs/art/shops-v1/`
- 水槽、砧板、湯鍋爐、出餐口、垃圾桶、窗戶、層架、食材木箱重做，零件名稱與尺寸不變
- 斷線規則：有人斷線時其他人繼續玩；沒有人連著才暫停，最多 60 秒（ADR-0008）；掉線滿 10 秒後出單變慢、星線下降
- 計分：客人離開 −10、燒焦 −5、同一失誤最多扣 10；1 到 4 人門檻分開；紀錄改為每人每關各留一筆最佳（ADR-0009）
- 第四版荷包蛋男孩：髮型依宇的選擇用回厚厚外翹的版本，吊帶褲改成一整件，走路時褲管接縫不再有鋸齒；兩位角色的鞋底改成平整的邊
- 第四版荷包蛋男孩的眼線從紅棕改成深咖啡；香菇女孩補上脖子，抬頭時不再看到衣服裡面
- 第四版冰淇淋女孩的頭飾換成兩球冰淇淋加捲心餅，原本的淋醬加倒插甜筒和參考圖太像；臉、頭髮、衣服不變，簡化版降到 4,990 面
- 第四版炒青菜的葉緣不再發黑；滷肉飯的飯粒鋪滿整碗，一路到滷汁邊和碗的前緣

### Fixed
- 第四版角色的眼白外框起點和終點重疊，斜看時會少一小塊
- 廚房零件的明暗烘焙：先前所有零件疊在一起互相擋光，整間廚房都用最暗的亮度在畫
- 只重建一種素材時，`manifest.json` 不再遺失其他素材的資料

### Removed
- `pixijs`、`pixijs-sound` skills（改用 3D Three.js）

### Added
- 廚房設備輕量版 `assets/glb/kitchen/kitchen-kit-lite.glb`：35 件和原版同名、同原點、同尺寸，總面數從 69,548 降到 16,479，檔案 147 KB；兩個畫面的大店面全部壓在 40,000 面以內；還沒放進遊戲，前後對照見 `docs/art/shops-v1/KIT_LITE.md`
- 兩個畫面的大店面：1-5 樓中樓、1-6 巷口辦桌、3-6 校慶午餐、4-5 露台晚餐、4-6 商場美食廣場、5-5 炸物碼頭，各有客人區和廚房區，每關一個檔案，附簡化版和動線檢查；新的 6 人大桌三種；都還沒放進遊戲，圖和說明見 `docs/art/shops-v1/TWO_SCREENS.md`
- 店面空間再加三間：4-2 街角兩排座、4-3 靠海的窗邊、5-2 草地俱樂部，外形、配色、窗外都不同，附簡化版，還沒放進遊戲；圖見 `docs/art/shops-v1/`
- 店面空間樣張 `assets/glb/shops/`：4-1 披薩店、5-1 海灣自助餐，三面全高的牆、窗外的景、斜的和波浪形檯面，附簡化版，還沒放進遊戲；說明見 `docs/art/shops-v1/`
- 盤子一組：乾淨的一疊（1、2、4 個）、用過的一疊、水槽旁的瀝水架（空的、放滿的），收在 `foods.glb`，附簡化版，還沒放進遊戲；圖見 `docs/art/redesign-v4/`
- 第四版角色加三位：番茄女孩、小芽男孩、冰淇淋女孩，和原本兩位的頭飾、頭髮、臉、衣服都能互換；試玩頁可以切換五位；圖見 `docs/art/redesign-v4/`
- 第四版角色樣品（荷包蛋男孩、香菇女孩）`assets/glb/characters/dolls.glb` 與三樣食材 `assets/glb/ingredients/foods.glb`，還沒放進遊戲；試玩頁 `art/preview/dolls.html`；圖與規則見 `docs/art/redesign-v4/`
- 第四版滷肉飯、番茄湯、炒青菜和飯碗、湯碗、盤子，收在 `foods.glb`
- 第四版每個模型多一份遊戲用的簡化版：`dolls-lite.glb`、`foods-lite.glb`，由 `art/blender/lite.mjs` 產生
- 客人店門：三個場地各一扇，門片可以單獨轉，附簡化版，還沒放進遊戲；和桌椅放在同一個檔案。淨寬 0.82 公尺，頭髮最寬的角色也不會碰到門框
- 兩色地板：廚房磁磚、用餐區木地板，三個場地各一組，附交界木條和簡化版，還沒放進遊戲
- 客人桌椅 `assets/glb/dining/`：7 種桌子、5 種椅子，披薩館、巷口小館、海灣自助餐各有自己的樣子，附簡化版，還沒放進遊戲；說明見 `docs/art/dining-v1/`
- 廚房物品第二版：4 種盆栽、2 種雜貨擺飾，炒鍋、煎台、炸爐、飲料機、餐桌、輸送帶等 9 種正式模型；接進遊戲的補丁 `art/integration/kitchen-v2.patch`（尚未套用）；說明見 `docs/art/KITCHEN_V2.md`
- 第二代小廚師樣品四位（蘑菇、荷包蛋、融化冰淇淋、辣椒）`assets/glb/characters/chefs.glb`，等宇看過再做其餘角色
- 素材自動檢查：`art/blender/qa.py`（角色）、`art/blender/qa_kit.py`（廚房）
- 同類遊戲比較 `docs/design/COMPARISON.md`（評分與難度先完成）與 `docs/design/sim/star_fit.py`（程度不齊的隊伍模擬），建議三星門檻改成依難度階段分開
- `docs/design/scoring.v1.json` 計分設定與 `docs/design/sim/score_sim.py` 過關率模擬
- 玩法基準 BENCHMARK.md：對照 Ready, Set, Cook! 的查證結果、及格線，以及計分、時間、難度、紀錄的 v1 起始規則
- 邊通話邊玩的需求與發佈前實機檢查、上架預留規則與平台介面（ADR-0007）、素材登記表、日後平台筆記
- 3D 美術方向：ART_BIBLE 改寫為盲盒公仔風統一規則；新增 UI_LAYOUT.md（手機橫向）、ASSETS.md（Blender→GLB 流程與預算）、ADR-0006
- 專案文件架構：AGENTS.md、GDD、美術聖經、技術架構、網路設計 NETWORK.md、ADR 0001–0005、路線圖、開發日誌
- Issue 範本（錯誤、功能、關卡）與 PR 範本
- `.claude/skills/`：開發用 skill（美術、UI、音效、Cloudflare、測試、效能、無障礙），索引見 `.claude/skills/README.md`
