# ADR-0041：先組合再烤、即時供應機與外帶披薩盒

> 摘要：經典披薩採用「底料在前、配料排序」的組合字串（如 `dough&mozzarella+&tomato+`）沿用現有 `Item` 與 `Cooking` 格式，避免破壞線上協定、輸送帶與存檔相容性。
> 新增資料驅動的即時供應機 `L`（`dispenser`），未來新增飲料口味只需改關卡資料，不影響現有 4 秒裝飲料機 `M`。
> 新增免洗容器披薩盒 `box`（`reusable: false`），並允許關卡覆蓋預設容器以支援同一道披薩內用裝盤、外帶裝盒。

- 狀態：提案（隨 W2 實作）
- 日期：2026-12-23
- 決定者：Antigravity（W2 實作，待 Claude 審查）

## 背景
經典菜單第一批包含兩道沙拉、三種披薩（先組合麵團與切好的料，再進烤箱烘烤）與可樂（走到飲料機點一下就拿到），且外帶關卡披薩要裝進免洗披薩盒。現有模擬模型只支援「單一料切完 → 單獨進爐 → 最後裝盤」，不支援多樣生料組合成單一生胚後再烹煮，也不支援點一下立即取得的供應機。

## 決定
1. **組合字串沿用 `Part`（`mixParts` / `splitMix`）**
   - `catalog.json` 的先組合食譜標記 `base` 與 `cook`（例如 `"base": "dough", "cook": "bake"`）。
   - `RECIPES` 轉成單一預期料 `bake(dough&mozzarella+&tomato+)`：底料固定在最前，其餘配料依字母排序，所以無論玩家先放番茄或先放起司，產出的字串都相同。
   - 在檯面或輸送帶上：手上拿配料點底料 → 疊在檯面；手上拿底料點檯面／砧板上的配料 → 疊好拿起。
   - 未湊齊的半成品進烤箱時回傳 `nope('incomplete')`，並提示「料還沒組齊，組好再進烤箱」，不會吞掉手上的料或佔用烤箱。
   - 烤好後必須用盤子或披薩盒盛起；烤焦只能丟垃圾桶。

2. **烤箱 `O` 重用 `stove` 機制**
   - 地圖字元 `O` 解析為 `{ kind: 'stove', item: 'bake' }`。
   - 時間先用現有 `RULES.cookTicks`（10 秒）與相同的燒焦／著火規則，不更動 `docs/design/scoring.v1.json`。
   - 註記：影片調查（`docs/design/REFERENCE_VIDEO.md` §3.4）觀察原作披薩約 15 秒，後續若要調整由 Claude Duet 定案。

3. **即時供應機 `L`（`dispenser`）資料驅動**
   - 地圖字元 `L` 解析為 `{ kind: 'dispenser', items: [...] }`，提供品項可由關卡的 `dispensers` 欄位指定，或自動由菜單中 `dispense.tile === 'L'` 的食譜推出。
   - 食譜 `dispense` 保留可選欄位 `needs?: Part`，供日後珍珠奶茶等兩步飲料（手上先拿料再點機器）擴充而無需改模擬邏輯。
   - 空手點 `L` 立即拿到飲料，手上拿著不符合條件的東西（含空盤、髒盤、食材、飲料）一律回傳 `nope('wrong')` 並保留手上物品。
   - 現有 4 秒飲料機 `M`（`stove` / `pour`）完全不動。

4. **披薩盒 `box` 與關卡容器覆蓋**
   - `catalog.json` 新增 `box`（`reusable: false`），`Game` 在 `serve()` 與 `clearTable()` 皆檢查 `REUSABLE[this.level.container]`，用完即丟、不會變成髒盤或進水槽。
   - 披薩食譜列出 `"containers": ["plate", "box"]`，關卡檔可選填 `container` 覆蓋預設值（例如外帶關設為 `"box"`）。

## 考慮過的選項
- **新增 `Item` 型別 `{ t: 'raw', base, parts }`**：需要同步改寫協定型別、輸送帶、斷線放物、存檔版號、客戶端顯示與 `BurntCredit`，改動面積太大；沿用 `Part` 字串最精簡且零破壞性。
- **把可樂機 `L` 寫成 `stove` 的特例（0 秒煮）**：語義不清且無法支援多口味或日後 `needs` 兩步飲料，獨立 `kind: 'dispenser'` 更乾淨。

## 後果
- 現有 18 關的食譜、分數、規則、存檔格式與 `levels.py check` 輸出完全不變。
- `scene/food.ts` 與 `scene/kitchen.ts` 僅做最小型別對齊與暫時借用既有造型（紙袋代披薩盒、煎台代烤箱、舊飲料機代 `L`），正式 3D 模型仍由 Claude Code 負責。
- `scoring.v1.json` 未改；新菜依現有公式計價（沙拉 30、瑪格麗特 45、蘑菇／培根披薩 60、可樂 10）。
