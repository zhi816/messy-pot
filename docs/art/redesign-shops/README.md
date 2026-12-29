# 重設計店面試做版（`1-5` 樓中樓、`2-3` 路邊機車）與共用物件四項修正

> 摘要：本版依最新指示停用 `art/redesign/build_shops.py`，改用既有 `art/blender/` 店面建築套件重做 `1-5`（雙層 16×15）與 `2-3`（騎樓 16×8）兩間細緻版店面，並修正共用物件四項問題（飯糰、蛋餅、碗架、湯碗）。其餘 10 間暫停，等 Claude 審查通過後再做；未壓縮 lite、未接進遊戲、未部署。

## 已完成
### 一、店面兩間（改用 `art/blender/` 既有套件）
- 腳本：[art/blender/shops_redesign_15_23.py](../../../art/blender/shops_redesign_15_23.py)（搭配純 Python 墊片 [no_bpy_shim.py](../../../art/blender/no_bpy_shim.py)，無需本機 Blender 即可執行既有 `shop_base.py`、`shopkit.py`、`shop_parts_5.py`、`shops_5.py`、`shops_breakfast_v2.py`）。
- **`1-5` 樓中樓**（`assets/glb/redesign/shops/1-5.glb`、`1-5.json`，4.95 MB，雙層 10 個 mesh node）：
  - 沿用已上線 `1-5` 的薄荷綠粉刷牆、紅磚煙囪與春聯、鐵窗花、木作腰板、抽油煙機、掛麵、壁扇、調味架、菜單紙條、掛鐘、吊燈、舊花磚、細緻薄荷廚房磚與完整巷弄街景（鄰宅鐵皮屋頂、水塔、曬衣繩、冷氣室外機、盆栽排、機車腳踏車）。
  - 連續圓角空櫃檯依新地圖 `16×15` 位置一體成型（不含食材箱、鍋子、水槽、碗架、冷藏櫃、飲料機、貨架與桌椅）。
  - `r7` 共有接縫：`VV(1..2,7)` 雙層對齊木鐵框送菜梯井道（導軌、鋼索、檯盤、服務鈴、燈號）；`XXXX(11..14,7)` 雙層對齊真實 9 階木頭樓梯（高低階差、黃銅防滑鼻條、斜樑、欄杆柱與扶手）。
- **`2-3` 路邊機車**（`assets/glb/redesign/shops/2-3.glb`、`2-3.json`，2.72 MB，5 個 mesh node）：
  - 沿用 `shops_breakfast_v2.py` `PAL_23` 老紅磚＋深胡桃木風格：人字拼木地板（無分隔線與邊框）、圓角淺石面木櫃檯（含抽屜門板黃銅拉手）、兩格條紋遮雨棚外帶窗 `P(4,0)`／`P(6,0)`、入口布簾 `E(9,0)`、右牆三幅含畫燈套餐圖、蛋籃壁架、壁燈。
  - 左側 `x=1..2` 兩格寬真實騎樓：米白花磚、三根磚基大柱、橫向木樑、紅瓦屋簷；上下兩端開放（柱子＋木桶花台，無密閉牆）；內牆兩個寬敞圓拱出口 `(3,2)`、`(3,5)` 配乳白門框與壁燈。
  - 左側 `x=0` 柏油路、斑馬線、排水溝與兩格白框黃點機車停靠格 `(0,2)`、`(0,4)`；對街紅磚書店櫥窗、復古街燈、右側老街店面、綠郵筒、報架與腳踏車。

### 二、共用物件四項修正
- `dish_rice_ball`（[build_foods.py](../../../art/redesign/build_foods.py)）：去海苔，改台灣長橢圓白飯飯糰（顆粒壓紋），近中段斜切露出金色肉鬆、脆油條與黃蘿蔔，另附斜靠切面片便於俯視辨識，裝進牛皮紙＋紅條摺口早餐紙袋。
- `dish_egg_crepe`（[build_foods.py](../../../art/redesign/build_foods.py)）：改為 4 段橫放微斜的扁捲蛋餅（薄煎皮焦痕＋黃色蛋層＋蔥花），上方以平滑細曲線醬料點綴（無壽司捲感、無生硬折線）。
- `eq_bowl_rack`（[build_shared.py](../../../art/redesign/build_shared.py)）：改放深湯碗（左側 4 疊碗＋右側 1 斜立＋2 疊碗，間距分開無穿插）。
- `ware_soup_bowl` 系列（[build_shared.py](../../../art/redesign/build_shared.py)）：移除外側浮出藍色小方塊，改在旋轉輪廓 `banded_lathe` 貼面繪製經典藍釉細環／粗環與內緣細線（同步套用至 `075`、`085`、碗疊、髒碗、餛飩湯、滷肉飯、牛肉麵）。

## 審查圖（`docs/art/redesign-shops/pilot/`）
- [shared_4_fixes.jpg](pilot/shared_4_fixes.jpg)
- [1-5_compare_live_vs_new.jpg](pilot/1-5_compare_live_vs_new.jpg)（已上線 `1-5-lite.glb` vs 新版 `1-5`）
- [2-3_compare_live_vs_new.jpg](pilot/2-3_compare_live_vs_new.jpg)（已上線 `2-1-lite.glb` vs 新版 `2-3`）
- [1-5_empty_and_pop_844x390.jpg](pilot/1-5_empty_and_pop_844x390.jpg)、[1-5_empty_and_pop_667x325.jpg](pilot/1-5_empty_and_pop_667x325.jpg)
- [2-3_empty_and_pop_844x390.jpg](pilot/2-3_empty_and_pop_844x390.jpg)、[2-3_empty_and_pop_667x325.jpg](pilot/2-3_empty_and_pop_667x325.jpg)

## 尚未做（待審查）
- 其餘 10 間店面（`1-1`～`1-4`、`1-6`、`2-1`、`2-2`、`2-4`～`2-6`）：**暫停中**，倉庫內舊版為 `0dc92ba` 退回版，未覆蓋，等 Claude 核准這兩間後再改用 `art/blender/` 重建。
- 輕量壓縮（`gltfpack` `-lite.glb`）：尚未做，審查定案後再壓。
- `2-3` 遊戲實裝鏡頭微調提示：`x=0` 停靠格位於 16 欄 50° 俯視最左側，騎樓高架屋簷（`y=2.24m`）在螢幕投影上會略掠過機車停靠格邊緣；實裝時建議略微向左拉鏡頭或視需要微調屋簷外探寬度。
- 遊戲端串接（`src/`、`tests/`、`docs/levels/data/`）：完全未動，依分工交由 Grok。
