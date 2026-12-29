# 第三版重設計工具（地圖檢查＋1～4 人模擬）

> 只檢查與模擬 `docs/levels/drafts/redesign/*.json` 草稿，不改 `src/`、不接進遊戲。
> 草稿格式依現行規格 `docs/design/alley-breakfast-redesign-spec.md`。下表以目前 12 份草稿的欄位為準。

## 一鍵重跑

```
python3 tools/redesign/run_all.py              # 有草稿跑草稿，沒有就跑 fixtures 範例
python3 tools/redesign/run_all.py --fixtures --seeds 12
python3 tools/redesign/check_maps.py [檔案…]
python3 tools/redesign/simulate.py [檔案…] --seeds 12
```

報告固定寫在 `tools/redesign/reports/`：`check.txt`、`check.json`、`sim.md`、`sim.json`、`levels_py.txt`、`summary.md`、`unsimulated.md`、`host-compare.md`、`diagnosis.png`、`maps/*.png`。星線報告 `stars.md` 由 `calibrate_stars.py` 另外產生。`tools/redesign/inputs/` 內的 JSON 為目前唯一輸入來源。同樣輸入重跑結果完全相同。地圖檢查有錯時結束碼非 0。

## 草稿欄位

沿用現有關卡欄位：`id`、`venue`、`index`、`name`、`size`、`grid`、`crates`、`tables`、`spawns`、`screens`、`doors`、`zones`、`features`、`orderCycle`、`teaches`。

新增（架構師定義）：

| 欄位 | 內容 |
|---|---|
| `crates` | 一個數字只對應一種食材，從 1 依企劃順序連續編號，例如 `{"1": "wonton", "2": "scallion"}`。食材箱不限量；冷藏櫃提供的小菜不需要食材箱 |
| `menu` / `change` | `menu` 是 `{"max": 6}`；開局菜單在 `orderCycle`。1-6 半場換菜用 `change`：`{"atSec": 120, "orderCycle": [...]}`。同時在賣（含飲料）≤ 6 |
| `recipes` | 選填。catalog.json 沒有的新菜，寫 `{"菜id": {"container": "bowl", "parts": [{"item": "tomato", "steps": ["chop", "boil"]}]}}` |
| `tables` | `[{"kind": "long", "at": [x, y], "size": [3, 1], "seats": 6}]`。辦桌桌另有 `feastTable: true`。沒寫時由相連的 `t` 和椅子數推定桌型 |
| `seating` | `mode`：1-1～1-3 `auto`、1-4～1-6 `player`、早餐 `self`；`host` 候位格座標；`groups` 各人數組比例，只能出現本關坐得下的人數；`maxGroups` 依 1～4 人的內用組數上限；`queueMax` 候位上限；`dirtyLocks`；`merge: false` |
| `feast` | 只在 1-6。`atSec` 依人數設定（1 人第 20 秒、2～4 人第 40 秒）出現一組 6 人辦桌客；`table` 是 `tables` 的索引 4；三道（小黃瓜、餛飩湯、主菜）各 1 份，每道吃 6 秒、耐心 70 秒（單人 90 秒）；`reserveFromSec: 0`。舊的 `banquet` 欄位仍讀得到 |
| `curb` | 只在 2-3：`{"cells": [[x, y]], "arcade": [x, y, w, h], "patienceSec": 45, "items": [1, 2]}`。機車客每單 1～2 份，耐心 45 秒；`arcade` 為店外 2 格寬騎樓，只能從騎樓交餐 |
| `stock` | 只在 1-2～1-6：`{"start": 3, "cap": 3, "soloStart": 6, "soloCap": 6, "perBox": 3, "pairs": [...]}`，見下方「alleyStock 與 maxGroups」 |
| `bell` | 只在 2-5：`{"prep": [[x, y]], "stall": [[x, y]], "gate": [x, y], "queue": [[x, y], ...], "atSec": [110, 225], "countdownSec": 40, "stallItems": [...], "wave": [3, 5, 7, 10], "stallCap": 6, "carryMax": 3}`；`wave` 依 1～4 人，`gate`/`queue` 定義校門與 10 人排隊動線 |
| `rush` | 只在 2-6：150～190 秒學生外帶潮，出客間隔 ×0.6，每單 1 樣 |
| `floors` | 兩層樓：`[{"name": "1F", "screen": 0}, {"name": "2F", "screen": 1}]` |
| `stars` | 模擬用絕對分數星線，格式 `stars[人數] = {thresholds: [1★, 2★, 3★], fullScore}`；達不到全部條件時另標 `fallback: true`。沒寫時讀 `generated.players[n].stars`，都沒有就顯示「未提供」 |
| `sim` | 選填，覆寫模擬參數：`levelSec`、`arrivalIntervalSec`（依人數）、`patienceSec`、`eatSec`（1-4～1-6 為 25 秒）、`carry` 等 |
| `example` / `partial` | 範例標記／局部草圖標記（局部草圖不套桌數門檻、不模擬） |

## 符號

| 符號 | 意思 |
|---|---|
| `#` `_` | 牆；店外街道／庭院（不可走） |
| `.` `,` | 內場地板；外場走道 |
| `E` | 客人入口 |
| `t` `h` | 桌面（桌型看 `tables[].kind`）；椅子 |
| `H` | 門口候位格（1-4～1-6） |
| `X` | 樓梯，可走（1-5、1-6、2-6） |
| `V` | 雙向送菜梯（只限 1-5、1-6） |
| `R` `U` | 冷藏櫃、倉庫箱架（只限 1-2～1-6；1-1 與早餐關都不用，2-1～2-3 放了會檢查失敗） |
| `k` | 路邊機車停靠格（2-3） |
| `J` | 校門口攤位檯（2-5） |
| `L` `M` | `L` 飲料機，點一下就拿到（1-2～1-6 有限量）；`M` 紅茶機，倒飲料要 4 秒 |
| `A` `N` | 飯糰等組裝檯（2-2～2-6）；備餐檯（2-5） |
| `C` `S` `G` | 砧板；湯鍋；煎台（吐司也在煎台烤） |
| `D` `B` `W` | 盤架；乾淨碗架；洗碗槽 |
| `P` `=` `T` | 出餐口；傳遞檯（沒有 `P` 時也當出餐口）；垃圾桶 |
| `Q` | 禁用 |
| `1`～`9` | 食材箱 |
| `K` `O` `F` `I` `Y` | catalog 其他站點：爐（1-4～1-6 不可放）、烤箱、炸鍋、冰、優格；目前草稿沒有使用 |
| `<` `>` `^` `v` | catalog 的其他符號；目前草稿沒有使用 |

桌型：`solo` 1 人（1×1、1 椅）、`round` 2 人（1×1、2 椅）、`long` 4 人（2×1、4 椅）、`long` 6 人（3×1、6 椅）。

**命名注意**：目前草稿的 4 人與 6 人桌都是 `long`，依 `seats` 區分；1-6 的辦桌事件欄位是 `feast`。

美術要的狀態圖示不佔地圖符號：候位組人數、髒桌狀態由模擬／遊戲狀態決定；前後場出餐口沿用 `=`；上課鐘倒數是 HUD，不放在格子上。

## 檢查項目

矩形、每個畫面不超過 `rules.json` 的 `screenLimits`（最大 16×8）、全圖與每個畫面可走地板連通、工作站站得到且從大門走得到、外場椅子只走 `,`（可先經 `H`）從大門抵達、大門到每張桌子至少兩條不共用格子的路（大門只有一格寬時，門內第一格不算）、候位區 `H` 不佔主要走道、實際椅子數符合桌型、一箱一食材、`stock.pairs` 與格子及企劃一致、同時在賣 ≤ 6、禁用 `Q`、符號只能出現在指定關卡、`seating.mode`、不併桌、方案 B 不存在、「辦桌」只在 1-6、1-4／1-5／1-6 桌數座位門檻。嚴重度在 `rules.json` 調整。

## 模擬範圍

有模擬：格子 BFS 走路與時間、玩家貪婪接工作（做菜步驟鏈、送餐、收桌、洗碗、帶位）、成組到達、耐心、候位、帶位選最小合適乾淨桌、髒桌鎖定、爐具煮好會燒焦重做、碗盤回收、送菜梯 `V`、冷藏櫃 `R` 與倉庫 `U` 補貨（alleyStock）。

簡化：帶位選桌、樓梯走路時間、送菜梯傳送時間、2-4 前後場分工、2-5 上課鐘備貨時機。辦桌已模擬三道、兩道之間收盤碗與整桌獎勵。

未模擬：`C`、`A` 的同時使用限制（目前不限人數）、真人操作失誤、多人溝通、畫面表現。完整清單見 `reports/unsimulated.md`；其他逐關說明會寫在 `sim.md`。

## 第三版：草稿產生、星線校正、基礎渲染

輸入快照都在 `tools/redesign/inputs/`，腳本不會讀 repo 以外的路徑。

```bash
python3 tools/redesign/build_drafts.py          # inputs/maps-v3.json + inputs/planner-v3-params.json → docs/levels/drafts/redesign/<id>.json
python3 tools/redesign/calibrate_stars.py       # 依 starRule 校正並回寫草稿 stars；--quick 每組 6 次；--no-write 只出報告
python3 tools/redesign/check_maps.py docs/levels/drafts/redesign/*.json
python3 tools/redesign/simulate.py docs/levels/drafts/redesign/*.json --seeds 12
python3 tools/redesign/render_maps.py docs/levels/drafts/redesign/*.json   # → tools/redesign/reports/maps/
python3 tools/redesign/run_all.py --seeds 12
```

順序：先 build_drafts，再 calibrate_stars，再檢查與模擬。不加參數時 build_drafts 會保留既有版面、`stock` 與 `stars`；`--from-maps` 會從地圖重新匯入版面並丟掉原有 `stars`，之後要重新校正星線。

- 組裝檯用新符號 `A`；`M` 沿用飲料機，當紅茶機。備餐檯用 `N`（最新 part3 §3）。
- 辦桌事件欄位寫 `feast`；輸入若寫 `banquet` 也讀得到。
- `R`、`U`：只用在 1-2～1-6。2-1～2-3 不可有 `R`、`U` 或 `stock`。
- 用不到的箱子或烹飪站是錯誤；工作站兩條路是提醒，並排除工作站自己唯一的站位格；餐桌兩條路是錯誤，沒有這個排除。
- 星線：`stars[人數] = {thresholds: [1★, 2★, 3★], fullScore}`。找不到同時滿足所有條件的組合時，寫入最接近的門檻並標 `fallback: true`，原因在 `reports/stars.md`。
- 滿分 = 效率 1.0 的 60 次平均分數。
- 範例 fixtures 已改成由草稿複製的 1-4、1-6、2-5（`example: true`），舊的第一階段範例已移除。

## 複查修正

- `build_drafts.py` 預設保留草稿裡已有的版面欄位；`--from-maps` 才從 `inputs/maps-v3.json` 重新匯入版面。`sharedSeam` 依最終 grid 重算。
- 主模擬表用玩家效率 0.7；單人另列完美玩家（效率 1.0）參考。客人序列在初始化時依 seed 與人數全部預先產生（種類、人數、到達間隔、點菜抽籤）；點菜抽籤在實際點餐時對應當時菜單。玩家猶豫與帶位各用獨立亂數串。滿座延後、6 人組改 4 人組等例外見 reports/host-compare.md。
- `summary.md` 是一頁摘要；完整輸出在 `reports/full.md`。

## 這一輪的玩家行為

- 送菜梯 `V` 在共用接縫列。放菜站在來源樓層那一側，取菜站在目的樓層那一側。只有 2 人以上才用送菜梯；單人自己端過去。取菜交給已經在目的樓層、或離目的側最近的玩家。
- 選工作時，從優先度扣掉走到第一個目的地的時間（秒 × 0.12）。新工作還沒開始時，若自己這層有該原料，優先拿自己這層的。
- 一道菜裡，要煮、烤、炸這類不用人顧的步驟先開始，煮的期間做其他部分。
- `L` 是目錄裡的 dispenser（點一下就拿到），拿飲料是一個動作。`M` 仍是 4 秒倒。最近的 `L` 沒貨時，改拿還有貨的 `L`。
- 吐司依企劃用烤（grill），不用 bake。
- 辦桌每一道的耐心，從這一道開始算。辦桌工作優先；6 人桌空著時，候位的辦桌客先於一般客人入座。
- 2-5 備貨平常排在客人點餐後面。下一次倒數開始前約 60 秒起，備貨和一般點餐同等優先；倒數中更高。3～4 人時同時進行的備貨工作上限從 2 提高到 3。
- 2-4 分工：2～3 人時 1 人後場，4 人時 2 人後場。後場沒有備料可做時，可以幫忙送傳遞檯上的成品、做完前場的半成品、接手還沒開始的前場菜，或收桌、洗碗。這些幫忙的優先度都低於後場自己的備料。
- 時間分配把每次決策的那一格算進做事、等灶台、猶豫或沒事做，合計約 100%。
- 星線在合格組合裡，選最接近企劃初值（完美玩家平均分的 30%／50%／72%）的一組。1★ 不低於完美玩家平均分的 10%（`starRule.oneMin`），除非沒有合格組合能做到。
- `python3 tools/redesign/selftest.py` 檢查時間分配合計、送菜梯取菜側、庫存不為負、沒有舊的預做與補貨邏輯、窗口上限。

## 帶位與送菜梯

- 帶位照企劃 §2.4：玩家原地點候位組、再點桌子，兩下約 2 × actionSec，依效率縮放。玩家不用走到 H，也不用走到桌子。客人自己從 H 走到桌子；桌子先保留，客人走到才入座。走路中的客人仍算在場。客人走路用走路速度，不受玩家效率影響。
- 送菜梯只在另一位玩家目前在目的樓層時才用，否則自己端過去。取菜優先交給目的樓層上有空的玩家；目的樓層沒有空閒玩家時，只在空閒玩家之間比誰離目的側最近。

## alleyStock 與 maxGroups

- 1-2～1-6 用草稿的 `stock`：`pairs[]` 每筆是 `station`（R 或 L 座標）、`item`、`supply`（同一樓配對的 U 座標）。開局 3、上限 3，單人開局 6、上限 6，一箱補 3。
- 從 R 拿一份小菜。拿出來已裝盤，不用再拿盤子。小黃瓜、皮蛋豆腐之後到砧板切一下。沒有從食材箱現做小菜的路，也沒有預做放回 R。R 或 L 剩 1 份以下就開始安排去配對的 U 補貨。空櫃而且有客人在等這一樣時，補貨優先於開始新的菜。
- `seating.maxGroups` 依玩家人數限制內用組數：入座、候位、正在走向桌子的都算。窗口、機車、攤位學生不算。1-6 辦桌客算在上限內，但滿了仍進場。沒有 `maxGroups` 的關卡受窗口排隊、桌子或車位限制。

## 辦桌獎勵、耐心與每人一份

- 1-6 辦桌在 1 人第 20 秒、2～4 人第 40 秒出現一組 6 人客。三道依序是小黃瓜、餛飩湯、主菜（半場前是乾麵，半場後是牛肉麵），每道 1 份，吃 6 秒。每道耐心 70 秒，單人 90 秒。

- 一般 6 人組的典型分數 = 本關菜單（各時段聯集、同一道只算一次）的平均菜價 × 6，不含小費。1-6 菜單是冬瓜茶 15、餛飩湯 30、小黃瓜 15、乾麵 30、滷肉飯 25、皮蛋豆腐 30、牛肉麵 50，平均 195/7 ≈ 27.86，典型 6 人組 ≈ 167.14。
- 整桌獎勵在第三道上齊時結算：獎勵 = max(0, bonusMul × 典型 6 人組 − 辦桌這幾道菜已經拿到的分數，含小費)。bonusMul 為 2，目標約 334.29。任何一道超時就沒有獎勵。不等最後一道吃完，所以關卡結束前吃不完也不會丟掉獎勵。
- 辦桌進行中（已入座、尚未離開）一般客人出客間隔 ×1.4。辦桌客從出現起就追蹤，所以候位中不會被當成已經結束。
- 兩道之間桌上留下盤碗，玩家收桌後才出下一道。收桌是一般的收桌動作。
- 內用耐心：`docs/design` 與 `planner-v3.md` 都沒有內用耐心減半的依據，所以內用和窗口一樣照正常速度扣（每秒 1）。
- 訂單份數：依企劃 orderRule，一般內用組每人一份；窗口每單 1～2 份（三分之二機率 1 份）；機車 1～2 份。

## 辦桌保留 6 人桌與星線

- `feast.reserveFromSec`：從這一秒起，6 人桌保留給辦桌，直到辦桌客離開（吃完或在候位時流失）。保留期間一般客人不會被帶去 6 人桌，抽到的一般 6 人組改成 4 人組。辦桌客離開後這張桌恢復一般使用。草稿的 `feast.table` 仍是桌子索引。
- 先前「提前保留 6 人桌」的診斷已拿掉，因為保留已經是預設規則。
- 草稿的 `seating.maxGroups`、`feast`、出客間隔、耐心、上課鐘波次都取自 `inputs/planner-v3-params.json`，不取美術地圖裡的舊值。
- `starRule.calibrate.intro`：1-1、1-2、2-1、2-2 的一般玩家 3★ 比例上限是 0.35，其他關仍是 0.25。
- 「同時在場上限」欄：有 `maxGroups` 的關列出該玩家人數的 maxGroups；沒有的關列出窗口排隊、內用座位、路邊車位或上課鐘波次等實際限制。
- `run_all` 會產生 `reports/unsimulated.md`，並列在 `summary.md`。
