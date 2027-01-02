# 後期關卡的食物（披薩、飲料、炸物、煎的菜、冰淇淋）

> 摘要：轉角披薩館和海灣自助餐缺的 32 件食物模型，照程式裡的食材代號，一個狀態一個狀態做，每件都有精細版和簡化版。
> 狀態：宇看過圖和手機畫面，2026-12-25 同意放進遊戲（含重做的絞肉），已接好並合進 `mac/browser-test`（#62）。
> 檔案：`assets/glb/ingredients/foods-lite.glb`（遊戲用）、`foods.glb`（精細版）、`foods.json`（配色和對照表）。程式：`art/blender/pizza.py`、`fried.py`，重建：`cd art/blender && ./build.sh foods`。

## 我理解的需求
- 宇要的：食物和角色、廚房同一套風格，商業級質感；在手機上一眼就認得出是什麼、切了沒、熟了沒
- 這次做：後期關卡缺的食材，每一個加工步驟都要有自己的樣子（生的、切好、沾粉、下鍋後）。先披薩館，再海灣自助餐，做完停
- 不做：不接進遊戲、不合併、不部署；不動辣椒、飯糰、炸蝦三個角色；店面和座位由別的對話做
- 要避開：可樂不能有任何現成品牌的標誌、字體或波浪緞帶；麵團和起司以前都像白球，這次一定要分得開
- 模型名稱照 `docs/art/FOOD_MODELS_NEEDED.md`（目前在 `mac/browser-test` 分支）那份清單，一字不差

## 圖
| 圖 | 內容 |
|---|---|
| [0_all_foods.jpg](0_all_foods.jpg) | 全部 32 件（簡化版），每件附手機上 40 px 和 22 px 的樣子 |
| [1_pizza_ingredients.jpg](1_pizza_ingredients.jpg) | 麵團、莫札瑞拉、培根、可樂近看，旁邊放之前做的蘑菇比較 |
| [2_pizza.jpg](2_pizza.jpg) | 披薩一步一步：放料、待烤、烤好裝盤 |
| [3_pizza_light.jpg](3_pizza_light.jpg) | 披薩館的精細版和簡化版並排，附面數 |
| [4_pizza_phone.png](4_pizza_phone.png) | 披薩館在手機上約 40 px 大的樣子 |
| [5_buffet_fried.jpg](5_buffet_fried.jpg) | 馬鈴薯、雞腿、蝦子的每一步，冰淇淋，焦掉的樣子 |
| [6_buffet_griddle.jpg](6_buffet_griddle.jpg) | 青菜、番茄、肉丸的每一步，培根起司沙拉 |
| [7_buffet_light.jpg](7_buffet_light.jpg) | 自助餐的精細版和簡化版並排，附面數 |
| [8_buffet_phone.png](8_buffet_phone.png) | 自助餐的菜放在盤子上，手機實際大小 |
| [9_mince_old_new.png](9_mince_old_new.png) | 生絞肉重做的新舊對照，含 40 px 和 22 px，旁邊放容易搞混的食物 |

## 怎麼分得開
- **麵團**是麥色、扁的、頂上有一圈摺痕和麵粉；**莫札瑞拉**是白色圓球、上面用棉繩綁住；切好的起司是一排白色厚片
- **待烤**的披薩餅皮是淺麥色，起司是白的；**烤好**的餅皮是金黃帶焦點，起司融成黃色
- **生絞肉**是一盒彎彎短短的碎肉，裝在淺綠色淺盤裡，只有生的有盤子；**切好的肉丸**是三顆粉紅圓球，**煎好的**是三顆咖啡色圓球；**培根**是平的長條紋
- 三種披薩：瑪格麗特是紅底加綠葉，蘑菇是黃底加蘑菇剖面，培根是黃底加長條
- **可樂**是紅杯白泡泡、冰塊、紅白吸管。泡泡圖案自己畫的，沒有字、沒有緞帶、沒有任何品牌標誌
- **沾粉**是米白帶粗粒、沒有光澤；**炸好**是金黃帶粗粒，炸蝦的尾巴從橘色變成大紅
- **煎好**的都有一條條直的煎痕（青菜、番茄）或焦褐的頂面（肉丸）；煎番茄排成一列，不會和切好的番茄搞混
- **冰淇淋**是餅乾碗裝草莓、香草、巧克力三球，插一支捲心餅
- **焦掉**只有一個，黑色硬塊帶灰燼和一點還沒熄的裂縫，旁邊掉了碎屑

## 模型和面數（精細版 → 簡化版）
| 食物 | 模型（面數） |
|---|---|
| 麵團 | `item_dough_raw` 2,200 → 486 |
| 莫札瑞拉 | `item_mozzarella_raw` 2,376 → 490<br>`item_mozzarella_cut` 1,908 → 290 |
| 培根 | `item_bacon_raw` 1,188 → 387<br>`item_bacon_cut` 1,248 → 387 |
| 披薩底和四種料 | `item_pizza_base` 1,152 → 286<br>`item_pizza_top_tomato` 3,724 → 356<br>`item_pizza_top_mozzarella` 1,152 → 280<br>`item_pizza_top_mushroom` 3,936 → 330<br>`item_pizza_top_bacon` 1,224 → 360 |
| 烤好的披薩 | `dish_pizza_margherita` 7,540 → 1,099<br>`dish_pizza_mushroom` 8,240 → 1,100<br>`dish_pizza_bacon` 5,551 → 1,100 |
| 可樂、冰淇淋 | `dish_cola` 4,998 → 688<br>`dish_ice_cream` 5,086 → 1,097 |
| 馬鈴薯 | `item_potato_raw` 2,598 → 489<br>`item_potato_cut` 1,408 → 299<br>`item_potato_cooked` 2,944 → 489 |
| 雞腿 | `item_drumstick_raw` 2,319 → 490<br>`item_drumstick_breaded` 2,918 → 469<br>`item_drumstick_cooked` 3,119 → 476 |
| 蝦子 | `item_shrimp_raw` 2,632 → 354<br>`item_shrimp_cut` 1,968 → 329<br>`item_shrimp_breaded` 3,551 → 489<br>`item_shrimp_cooked` 3,849 → 490 |
| 青菜、番茄 | `item_greens_raw` 3,026 → 333<br>`item_greens_cooked` 4,126 → 490<br>`item_tomato_grilled` 3,084 → 402 |
| 肉丸 | `item_meatball_raw` 4,578 → 477<br>`item_meatball_cut` 3,147 → 441<br>`item_meatball_cooked` 3,635 → 487 |
| 焦掉 | `item_burnt` 2,839 → 489 |

每件都在清單的上限以內（`item_` 490、`dish_` 1,100）。只有待烤的披薩疊起來會超過「盡量 1,100」：放三樣料（食譜最多就是三樣）是 1,252 到 1,282 面，四樣全放是 1,612 面。

## 接進遊戲時怎麼查
`foods.json` 的 `parts` 用遊戲自己的食材代號查，例如：

| 代號 | 模型 |
|---|---|
| `mozzarella+` | `item_mozzarella_cut` |
| `fry(shrimp+^)` | `item_shrimp_cooked` |
| `dough&mozzarella+&tomato+` | `item_pizza_base`、`item_pizza_top_tomato`、`item_pizza_top_mozzarella` 三塊放在同一個原點 |
| `bake(dough&mozzarella+&tomato+)` | `dish_pizza_margherita` |

- 待烤的披薩，四種料的 15 種組合都列在表裡（食譜沒有的搭配也有），料的先後不影響
- 食物都不連盤子。披薩放在遊戲的盤子上時（`ware_plate` 放大 1.2 倍），高度用 `items` 裡的 `lift`
- 番茄起司沙拉、培根起司沙拉沒有自己的模型：盤子上直接放切好的料
- 蘑菇（`mushroom`、`mushroom+`）以前就做好了，只是程式還沒對到，所以現在在遊戲裡也是圓球

## 還沒做
- 外帶披薩盒（`ware_pizza_box_open`、`ware_pizza_box_closed`）：清單上寫「另外排」
- 培根起司沙拉在手機上幾乎全白，培根看不太出來
- 在真的手機上看實際畫面
