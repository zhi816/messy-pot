# 30 關餐廳玩法與教學／自助餐檯缺口盤點（DS31）

> 基準：`origin/mac/browser-test` **`d528f68`**（2026-12-25）；問題 19–21 原文在 `origin/claude/multi-ai-handoff` **`dbedd43`** 的 `docs/ISSUES.md` 行 142–155（mac 分支的 `docs/ISSUES.md` 目前只到 17）。
> **只列事實與檔案:行號，不設計排版、不改 `src/`**；30 關來源是 `src/shared/levels/data.ts:94-125` 的 `RAW_LEVELS`，欄位轉換見 `:142-178`（`toLevel`）。

## 1. 30 關餐廳玩法與資料盤點

- 資料欄位定義：`service` `table`＝桌邊、`counter`＝出餐口、`buffet`＝自助餐檯（`src/shared/levels/types.ts:134`；`docs/levels/README.md:99`）；`teach` 由 `raw.tutorial === true`（`src/shared/levels/data.ts:161`）；雙畫面＝`screens.length === 2`（`:174`）。
- **外帶**：資料沒有獨立 `takeout` 欄位；本表用 `container` 的 `box`／`bag` 標「是」（4-4 披薩盒、2-x 紙袋；`docs/levels/README.md:35`），`pan`／`plate` 標「否」；欄位括號附 `container` 值（`src/shared/levels/data.ts:155`）。
- **輸送帶**：地圖字元 `<>^v`（`docs/levels/data/catalog.json:26-29` 的 `kind:"belt"`）；表列出字元。`lane`／`stand` 不是輸送帶，是櫃檯排隊位置（`src/shared/levels/types.ts:173-174`、`src/shared/sim/game.ts:1430-1446`）。
- **自助餐檯**：`buffet` 的 key 是地圖符號（`a`–`f`），`dish` 是菜色 ID、`cap` 上限、`start` 開店份數（未寫視為 0；`docs/levels/README.md:112`）。

| 關卡 | service | 雙畫面 | 外帶（container） | 輸送帶 | 教學 teach | buffet 站點（格數：字母 菜名(ID) cap/start） |
|---|---|---|---|---|---|---|
| 4-1 開幕第一爐 | table | 否 | 否（plate） | 否 | 是 | — |
| 4-2 街角兩排座 | table | 否 | 否（plate） | 否 | 否 | — |
| 4-3 靠海的窗邊 | table | 否 | 否（plate） | 否 | 否 | — |
| 4-4 外帶專賣 | counter | 否 | 是（box） | 否 | 否 | — |
| 4-5 露台晚餐 | table | 是 | 否（plate） | 否 | 否 | — |
| 4-6 商場美食廣場 | table | 是 | 否（plate） | 否 | 否 | — |
| 5-1 港邊第一盤 | buffet | 否 | 否（plate） | 否 | 是 | 2 格：a 薯條(fries) cap 5、start 0；b 炸雞腿(fried-drumstick) cap 3、start 0 |
| 5-2 草地俱樂部 | buffet | 否 | 否（plate） | 否 | 否 | 3 格：a 薯條(fries) cap 5、start 0；b 炸雞腿(fried-drumstick) cap 3、start 0；c 炸蝦(fried-shrimp) cap 3、start 0 |
| 5-3 花間小館 | buffet | 否 | 否（plate） | 否 | 否 | 3 格：a 煎青菜(sauteed-greens) cap 3、start 1；b 煎番茄(grilled-tomato) cap 4、start 1；c 薯條(fries) cap 5、start 1 |
| 5-4 燈籠夜席 | buffet | 否 | 否（plate） | 否 | 否 | 3 格：a 煎肉丸(seared-meatballs) cap 4、start 1；b 煎青菜(sauteed-greens) cap 3、start 1；c 炸雞腿(fried-drumstick) cap 3、start 1 |
| 5-5 炸物碼頭 | buffet | 是 | 否（plate） | 否 | 否 | 4 格：a 薯條(fries) cap 5、start 1；b 炸蝦(fried-shrimp) cap 3、start 1；c 炸雞腿(fried-drumstick) cap 3、start 1；d 煎青菜(sauteed-greens) cap 3、start 1 |
| 5-6 渡輪大餐 | buffet | 是 | 否（plate） | 否 | 否 | 4 格：a 煎番茄(grilled-tomato) cap 4、start 1；b 薯條(fries) cap 5、start 1；c 炸雞腿(fried-drumstick) cap 3、start 1；d 煎青菜(sauteed-greens) cap 3、start 1；半場 b→炸蝦(fried-shrimp) |
| 1-1 第一碗湯 | counter | 否 | 否（plate） | 否 | 是 | — |
| 1-2 麵攤開張 | counter | 否 | 否（plate） | 否 | 否 | — |
| 1-3 坐滿了 | table | 否 | 否（plate） | 否 | 是 | — |
| 1-4 後巷廚房 | table | 否 | 否（plate） | 否 | 否 | — |
| 1-5 樓中樓 | table | 是 | 否（plate） | 否 | 否 | — |
| 1-6 巷口辦桌 | table | 是 | 否（plate） | 否 | 否 | — |
| 2-1 鐵門拉開 | counter | 否 | 是（bag） | 否 | 是 | — |
| 2-2 早八的隊伍 | counter | 否 | 是（bag） | 否 | 否 | — |
| 2-3 一份套餐 | counter | 否 | 是（bag） | 否 | 是 | — |
| 2-4 騎樓店面 | counter | 否 | 是（bag） | 否 | 否 | — |
| 2-5 上學尖峰 | counter | 否 | 是（bag） | 否 | 否 | — |
| 2-6 週末早午餐 | counter | 否 | 是（bag） | 否 | 否 | — |
| 3-1 第一盤菜 | counter | 否 | 否（pan） | 否 | 是 | — |
| 3-2 十一點半 | counter | 否 | 否（pan） | 否 | 否 | — |
| 3-3 補菜！補菜！ | counter | 否 | 否（pan） | 否 | 是 | — |
| 3-4 中央廚房 | counter | 否 | 否（pan） | 否 | 否 | — |
| 3-5 送菜電梯 | counter | 否 | 否（pan） | 是（v） | 否 | — |
| 3-6 校慶午餐 | counter | 是 | 否（pan） | 是（><） | 否 | — |

- 合計：**30 關**；service：table **9**、counter **15**、buffet **6**；雙畫面 **7** 關（4-5、4-6、5-5、5-6、1-5、1-6、3-6）；輸送帶 **2** 關（3-5、3-6）；teach **8** 關（4-1、5-1、1-1、1-3、2-1、2-3、3-1、3-3）；buffet 站點 **6** 關（5-1、5-2、5-3、5-4、5-5、5-6）。
- 5-1、5-2 的 `buffet` 沒有寫 `start`（視為 0）；5-3～5-6 每槽 `start:1`；5-6 另有半場 `change.buffet` 把 `b` 由薯條換炸蝦（`src/shared/levels/data.ts:157,165`）。

## 2. 三種 service 的文案與玩法說明缺口

### 2.1 實際字串（`src/client/play/model/hud.ts`）

- `howTo(level)`（`src/client/play/model/hud.ts:326-329`）只有兩個分支：
  - `table`：`走到桌邊`／`點餐`／`，做好`／`端過去`／`，吃完`／`收盤子`（合併：`走到桌邊點餐，做好端過去，吃完收盤子`）。
  - 非 `table`（含 `counter` 與 `buffet`）：`看客人`／`頭上的單`／`，做好`／`端到出餐口`（合併：`看客人頭上的單，做好端到出餐口`）。
- `tipsFor(level)`（`src/client/play/model/hud.ts:332-336`）固定回傳三句：`howTo(level).join('')`、`泡泡上的圓圈是客人的耐心，變紅的先做`、`鍋子裡的東西煮好要趕快拿，放太久會燒焦`。`Tip` 載入畫面隨機挑一句（`src/client/play/ui/intro.tsx:37,47`）；今日菜單底部直接畫 `howTo(level)`（`src/client/play/ui/intro.tsx:149`）。
- `coachLine`／`coachMix` 的送餐句（`src/client/play/model/hud.ts:134,193`）：`level.service === 'table' ? '端到客人的桌子' : '點出餐口送出去'`；`coachLine` 只在 `level.teach && board.served === 0` 時回傳（`src/client/play/model/hud.ts:187`），`coachLine` 由 `src/client/play/ui/kitchen.tsx:89` 使用；`coachLine` 另有燒焦句 `燒焦了，拿去垃圾桶丟掉`（`src/client/play/model/hud.ts:205`；`coachMix` 的 `:157`）兩模式共用。
- 與餐檯有關的錯誤提示只有 `NOPE.full`：`餐檯已經滿了`（`src/client/play/model/hud.ts:365-376`）；沒有「空檯／該補哪道菜」的文案。

### 2.2 逐模式對照

| 模式 | 資料定義（實際玩法） | 目前 howTo／tipsFor 說的 | coachLine／coachMix 送餐句 | 缺的玩法說明（只列程式字串沒有的事實） |
|---|---|---|---|---|
| `table`（4-1、4-2、4-3、4-5、4-6、1-3～1-6 等 9 關） | 到桌邊點餐、上菜、收盤子（`src/shared/levels/types.ts:134`；`docs/levels/README.md:99`） | 桌邊六段字串（上行）＋兩句通用提示（`src/client/play/model/hud.ts:327-336`） | `端到客人的桌子`（`src/client/play/model/hud.ts:134,193`；`level.teach` 時才由 `src/client/play/ui/kitchen.tsx:89` 顯示） | `howTo`／`tipsFor`／`coachLine` 字串沒有提到「指名結帳」（`src/client/play/model/hud.ts:341` 只有註解；`NOPE.call` 只有「客人叫的是別人」`src/client/play/model/hud.ts:373`）、大桌或小費；只有通用耐心／燒焦提示 |
| `counter`（1-1、1-2、2-1～2-6、3-1～3-6、4-4 等 15 關） | 送到出餐口（`src/shared/levels/types.ts:134`）；4-4 容器 `box`、2-x `bag`、3-x `pan`（`src/shared/levels/data.ts:155`；`docs/levels/README.md:35,99`） | 非 table 四段 `看客人頭上的單，做好端到出餐口`（`src/client/play/model/hud.ts:329-336`） | `點出餐口送出去`（`src/client/play/model/hud.ts:134,193`） | `howTo`／`tipsFor`／`coachLine` 沒有提到「外帶」、紙袋／盒子／鐵盤等容器名；`howTo` 把 4-4（box）與 2-x（bag）、3-x（pan）用同一句出餐口文案 |
| `buffet`（5-1～5-6 共 6 關） | 客人自己到餐檯夾菜；**先送空盤、再補餐檯**（`src/shared/levels/types.ts:134`；`docs/levels/README.md:99`） | **誤用 counter 文案**：`看客人頭上的單，做好端到出餐口`（`src/client/play/model/hud.ts:326-329` 無 buffet 分支）；`tipsFor` 也帶這句（`:332-336`） | **誤用 counter 句**：`點出餐口送出去`（`src/client/play/model/hud.ts:134,193` 只看 `table`／else） | `src/client/play/model/hud.ts:326-336,134,193` 沒有「自助餐檯」「補餐檯」「送空盤」「客人自取」；`coachLine` 只在 `teach` 關（5-1；`src/client/play/model/hud.ts:187`）出現，且送餐句仍錯誤；其他 buffet 關（5-2～5-6）`coachLine` 不會出現 |

- 使用 `buffet` 的 6 關（5-1～5-6）全部會拿到錯誤的 `howTo`（今日菜單 `src/client/play/ui/intro.tsx:149` 與載入提示 `src/client/play/ui/intro.tsx:37,47`）；`5-1` 是 `tutorial:true`，`coachLine` 會在送出第一道菜前出現並使用錯誤的「點出餐口送出去」。

## 3. 教學關進場的 `--:--`（問題 21）

| 關卡 | teach | 進場 `--:--` 條件／證據 |
|---|---|---|
| 4-1、5-1、1-1、1-3、2-1、2-3、3-1、3-3 | 是（8 關） | `src/shared/sim/game.ts:303`：`this.start = level.teach ? null : 0`；`:1989` board wire `end: this.start === null ? null : ...`；`src/client/play/model/hud.ts:301-311` `boardView`：`end === null` → `seconds: null`；`src/client/play/ui/kitchen.tsx:122`：`board.seconds === null ? '--:--' : clock(board.seconds)`。 |
| 其他 22 關 | 否 | `this.start=0`（`src/shared/sim/game.ts:303`），`end` 有值，`seconds` 不是 null（`src/client/play/model/hud.ts:311`），不顯示 `--:--`。 |

- 第一個送菜事件會啟動計時（`src/shared/sim/game.ts:599-600`：`if (this.start === null) this.startClock()`）；`startClock` 設 `this.start = this.tick`（`:1171-1172`）。教學關最多等 60 秒也會啟動：`src/shared/sim/game.ts:1795-1796`，`src/shared/sim/rules.ts:82`，`docs/design/scoring.v1.json:39`（`teachStartMaxSec: 60`）。
- 因此在所有 8 個 `teach` 關（含問題 21 的 5-1 自助餐）送出第一道菜前／60 秒前，`board.seconds === null`，`src/client/play/ui/kitchen.tsx:122` 會畫 `--:--`；`src/client/play/ui/kitchen.tsx:85` 取得 `board = boardView(...)`，`:120` 只在 board 存在時畫時間。

## 4. 空自助餐檯看不看得出該補哪道菜（問題 19）

- **狀態資料有菜色/下一道菜**：`src/shared/sim/types.ts:89` 的 `buf?: { dish; stock; cap; next? }`；`src/shared/sim/game.ts:1070` 在 `buf.next` 切換時改成 `{ dish: next.dish, stock: 0, cap: next.cap }`；`:1163` 半場有舊 stock 時寫入 `buf.next`。
- **畫面只畫存量文字，不畫菜色/不讀 dish/next**：`src/client/play/scene/overlay.ts:371-383`：`s.kind === 'buffet' && wire.buf` 時只解構 `{ stock, cap }`（`:372`），`empty ? '! 0/${cap}' : '${stock}/${cap}'`（`:375`），空時紅色脈動（`:373-381`）；沒有用 `wire.buf.dish` 或 `wire.buf.next`，也沒有菜名／小圖示。
- **空時把食物模型藏起來**：`src/client/play/scene/play-view.ts:803-812`：`if (buf && buf.stock > 0)` 才用 `recipeOf(buf.dish)` 顯示 `dishShape`（`:805-809`）；`else spot.dishes[0]!.hide()`（`:811`）；`spot.dishes[1..2]` 隱藏（`:813-815`）。
- **相關文案**：`src/client/play/model/hud.ts:376` `NOPE.full` 只說 `餐檯已經滿了`（給「滿」的錯誤事件）；`howTo`／`tipsFor`／`coachLine` 沒有空檯要補哪道菜的說明（§2）；`src/shared/levels/types.ts:134` 的 buffet 玩法寫「先送空盤、再補餐檯」，`docs/levels/README.md:99` 同樣。

- **各 buffet 關空檯初況**：5-1 `a 薯條 cap5 start0、b 炸雞腿 cap3 start0`；5-2 `a 薯條 cap5 start0、b 炸雞腿 cap3 start0、c 炸蝦 cap3 start0`；5-3～5-6 每槽 `start:1`（5-6 半場 b 改炸蝦；見 §1）。問題 19 實機的是 5-1（`claude/multi-ai-handoff:docs/ISSUES.md` 行 143–146）。

## 5. 與試玩問題 19–21 的對應（原文）

- 問題 19（5-1 中島空著不知道放哪道菜）：`claude/multi-ai-handoff:docs/ISSUES.md` 行 142–146，指定根因 `src/client/play/scene/overlay.ts:371-383`、`src/client/play/scene/play-view.ts:805` → 本報告 §4。
- 問題 20（只講菜做法，沒講餐廳玩法；buffet 文案錯）：`claude/multi-ai-handoff:docs/ISSUES.md` 行 148–150，指定 `src/client/play/model/hud.ts:326-329` 漏 `buffet` → §2。
- 問題 21（教學關進場 `--:--`）：`claude/multi-ai-handoff:docs/ISSUES.md` 行 152–155，指定 `src/shared/sim/game.ts:303`、`src/client/play/ui/kitchen.tsx:122` → §3。

## 6. 未確認／範圍

- 全部由目前 `src/` 字串與關卡 JSON／`data.ts` 靜態讀出；沒有跑遊戲、沒有在手機或 Chrome 截圖（問題 19–21 的實機會畫見 handoff 分支 `docs/issues/19.jpg`）；沒有改 `src/`、沒有設計改法。
- 外帶欄位資料沒有 takeout boolean，本表依 `container` 值標示（`box`／`bag` 標是、`pan`／`plate` 標否），欄位原值並列供 Claude 確認；`lane`／`stand` 是櫃檯排隊，非輸送帶。

