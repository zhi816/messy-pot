# ASSET REGISTER — 素材登記表

> 摘要：遊戲裡每一個會發佈出去的素材（模型、貼圖、圖示、字型、音效、音樂、文字）都在這裡登記一行：來源、授權、作者、是否用 AI。沒登記的素材不能合併進 main。這是可商業化與日後上架的前提（[ADR-0007](../decisions/0007-platform-interface.md)）。

## 規則
- 原創素材：作者寫實際製作者；授權寫「本專案所有」
- 第三方素材：必須可商用，同時登記到 [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md)
- 用了 AI（生成、修改、參考）要寫明工具與用途；平台上架時可能要申報
- 參考圖不進遊戲，也不在此登記；但要確認成品沒有複製參考圖的角色

## 登記表
| 檔案 | 類型 | 來源／作者 | 授權 | 用了 AI？ | 備註 |
|---|---|---|---|---|---|
| `assets/glb/characters/chef.glb` | 3D 模型（角色全部換裝零件與手持食材） | Claude（AI）用 `art/blender/char.py` 以程式在 Blender 建模，原創 | 本專案所有 | 是：整個模型由 AI 寫程式生成 | 參考圖只參考材質與比例；沒有複製參考圖角色或任何現成 IP |
| `assets/glb/characters/chefs.glb`、`chefs.json` | 3D 模型（第二代小廚師四位：蘑菇、荷包蛋、融化冰淇淋、辣椒） | Claude（AI）用 `art/blender/chefs.py`、`chef_*.py` 程式建模，原創 | 本專案所有 | 是：同上 | 樣品，還沒接進遊戲；沒有複製參考圖角色或任何現成 IP |
| `assets/glb/characters/dolls.glb`、`dolls-lite.glb`、`dolls.json` | 3D 模型（第四版小廚師樣品五位：荷包蛋、香菇、番茄、小芽、冰淇淋） | Claude（AI）用 `art/blender/dolls.py`、`doll*.py` 程式建模，原創 | 本專案所有 | 是：同上 | 參考圖只學比例、眼睛畫法與材質，沒有複製角色；還沒放進遊戲 |
| `assets/glb/ingredients/foods.glb`、`foods-lite.glb`、`foods.json` | 3D 模型（第四版食材樣品：番茄、香菇、蛋；滷肉飯、番茄湯、炒青菜；飯碗、湯碗、盤子；乾淨和用過的盤子一疊、瀝水架） | Claude（AI）用 `art/blender/foods.py`、`dishes.py`、`wares.py` 程式建模，原創 | 本專案所有 | 是：同上 | 還沒放進遊戲 |
| `assets/glb/dining/dining.glb`、`dining-lite.glb`、`dining.json` | 3D 模型（客人桌椅 12 件、店門 3 扇、地板 6 件） | Claude（AI）用 `art/blender/dining.py`、`doors.py`、`floors.py` 程式建模，原創 | 本專案所有 | 是：同上 | 還沒放進遊戲；椅背和招牌的披薩、碗、魚圖案是自己畫的，沒有任何品牌標誌 |
| `assets/glb/shops/shops.glb`、`shops-lite.glb`、`shops.json` | 3D 模型（店面外殼 5 間：4-1、4-2、4-3、5-1、5-2） | Claude（AI）用 `art/blender/shops.py`、`shops_2.py`、`shop_base.py`、`shop_parts.py`、`shop_parts_2.py`、`shopkit.py` 程式建模，原創 | 本專案所有 | 是：同上 | 還沒放進遊戲；FB 版截圖只參考空間感，沒有複製店面；菜單板和掛畫的圖案是自己畫的；點唱機、機車、飲料機沒有任何品牌 |
| `assets/glb/shops/1-5.glb`、`1-6.glb`、`3-6.glb`、`4-5.glb`、`4-6.glb`、`5-5.glb`，各有 `-lite.glb` 和 `.json` | 3D 模型（兩個畫面的店面外殼，每關一個檔） | Claude（AI）用 `art/blender/shop_zones.py`、`shops_late.py`、`shops_3.py`、`shops_4.py`、`shops_5.py`、`shops_6.py`、`shop_parts_3.py` 到 `shop_parts_6.py` 程式建模，原創 | 本專案所有 | 是：同上 | 只參考同類遊戲的空間感，沒有使用其素材；招牌只有圖案，沒有文字 |
| `assets/glb/shops/tables.glb`、`tables-lite.glb`、`tables.json` | 3D 模型（6 人大桌 3 種） | Claude（AI）用 `art/blender/shop_tables.py` 程式建模，原創 | 本專案所有 | 是：同上 | 和 `dining.glb` 同一套顏色 |
| `assets/glb/shops/fillers.glb`、`fillers-2.glb` | 3D 模型（拍照用的替身食物） | Claude（AI）用 `art/blender/shop_fillers.py`、`shop_fillers_2.py` 程式建模，原創 | 本專案所有 | 否 | 只給預覽圖用，不進遊戲 |
| `assets/glb/kitchen/kitchen-kit.glb` | 3D 模型（模組化廚房零件 35 種，含盆栽與設備） | Claude（AI）用 `art/blender/kit.py`、`props.py` 程式建模，原創 | 本專案所有 | 是：同上 | 沒有使用 KayKit 或其他素材包 |
| `assets/glb/kitchen/kitchen-kit-lite.glb` | 3D 模型（上面 35 種零件的輕量版） | Claude（AI）用 `art/blender/kit_lite.py` 程式建模，明暗取自原版，裝飾件用 `lite.mjs` 減面，原創 | 本專案所有 | 是：同上 | 還沒放進遊戲；接法見 `docs/art/shops-v1/KIT_LITE.md` |
| `assets/glb/kitchen/kitchen-sample.glb` | 3D 模型（樣張廚房，由上面方塊組成） | 同上 | 本專案所有 | 是：同上 | 只給預覽與效能測試用 |
| `assets/glb/ingredients/items.glb` | 3D 模型（10 種食材的生／切／熟／焦、盤子、碗、湯、煙、蒸氣） | Claude（AI）用 `art/blender/items.py` 程式建模，原創 | 本專案所有 | 是：同上 | |
| `art/blender/*.py`、`art/preview/*` | 建模腳本、預覽頁 | Claude（AI）撰寫 | 本專案所有 | 是 | 預覽頁不是遊戲程式，只是看模型用 |
| `assets/glb/shops/3-1.glb`～`3-5.glb`、`3-1-lite.glb`～`3-5-lite.glb`（含 `.json`） | 3D 模型（主題 5 阿嬤自助餐 `3-1`～`3-5` 店面精細版與 `-lite.glb` 輕量版） | Antigravity（AI）用 `art/blender/shops_granny.py` 建置，並以 `gltfpack 1.3.0 (-cc -kn -ke -vp 16 -vn 10)` 壓縮為 `-lite.glb` | 本專案所有 | 是：Antigravity 建模 | 依審查修完 `3-2`（移除右前條紋踏蓋，確認地面連續無破洞；`-lite.glb` 55.7 KB gz）與 `3-3`（店外左右兩攤改為布匹毛巾雜貨攤與尖葉盆栽鮮花攤，零圓果食材、階梯淨空零穿模；`-lite.glb` 86.5 KB gz），`3-1`／`3-4`／`3-5` 位元組未動；`qa_shops.py` 5／5 `QA OK`；`3-2` 亮度 `171.10～173.28`（`>225 ≤ 6.93%`）、`3-3` 亮度 `165.61～166.89`（`>225 ≤ 6.01%`）；待審查 |

### 建置工具（不隨遊戲發佈，不影響素材授權）
| 工具 | 用途 | 授權 | 備註 |
|---|---|---|---|
| Blender 5.3.1（PyPI `bpy`） | 無介面執行建模腳本、烘焙 AO | GPL-3.0 | Blender 產出的模型不受 GPL 約束 |
| gltfpack 1.3.0（meshoptimizer） | 網格壓縮與量化 | MIT | 只在建置時使用 |
| meshoptimizer 0.25.0（npm） | 產生簡化版（`art/blender/lite.mjs`） | MIT | 只在建置時使用 |
| three.js 0.170（遊戲執行時讀模型） | 3D 引擎 | MIT | 遊戲程式那邊登記 |

## 待解決的授權問題
| 項目 | 問題 | 狀態 |
|---|---|---|
| `.claude/skills/game-audio` | 上游 repo 沒有 LICENSE 檔，只有 README 與 SKILL.md 寫 MIT、package.json 寫 ISC。僅開發參考用；若照它寫遊戲音效程式，商業發佈前要向作者確認或自行重寫 | 未解決 |
