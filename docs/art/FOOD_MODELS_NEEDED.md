# 還缺的食物模型（4-1 到 5-6）

> 摘要：A、B、C 和焦掉的 32 件都做好也接進遊戲了（2026-12-25），圖和面數見 [late-foods/README.md](late-foods/README.md)。只剩外帶披薩盒。
> 下面留著當規格：要加新食材時，照同樣的名稱、狀態和尺寸做。表裡「現在的樣子」是做之前的情況。

核對日期 2026-12-25，工作分支 `mac/browser-test` 的 `2111887`。菜單包含半場換的菜。

## 程式怎麼找模型
1. 每份料有一個 key，寫法固定：

| 寫法 | 意思 | 例子 |
|---|---|---|
| `x` | 生的，剛從箱子拿出來 | `potato` |
| `x+` | 切好 | `potato+` |
| `x^`、`x+^` | 沾好麵包粉（切好再沾就是 `+^`） | `drumstick^`、`shrimp+^` |
| `a&b&c` | 先組合還沒烤：第一個是底，後面照字母排 | `dough&mozzarella+&tomato+` |
| `bake(…)`、`fry(…)`、`grill(…)` | 烤好、炸好、煎好 | `fry(potato+)` |
| `burnt` | 焦掉，不分哪一樣 | `burnt` |

2. `src/client/play/scene/food.ts` 的 `foodShape()` 先用 key 查 `foods.json` 的 `parts`，裡面列的模型疊在同一個原點；沒有才查程式裡的 `FOOD` 對照表；都沒有就退回同一樣料「生的」那個；連生的都沒有就畫一顆米色小球。
3. `foods-lite.glb` 每一關都會載入，所以有新模型的食材在每一關都是新的。**加新食材只要改 `foods-lite.glb` 和 `foods.json`，不用改程式。** 放在盤子上要墊高的寫在 `items` 的 `lift`。

所以建模只要做到：**名稱照下表、放進 `foods-lite.glb`**。盤子由程式另外加，裝盤的樣子就是「煮好」的模型放在 `ware_plate` 上，**不用另做帶盤子的版本**。同一個模型會用在箱子、手上、檯面、鍋裡、盤子、餐檯、食譜欄和訂單泡泡。

## 共同規格
- 沿用 `art/blender/foods.py` 的做法和 `lite_foods.json` 的面數上限：`item_` 490、`dish_` 1100、`ware_` 440 個三角形
- 底部在 y = 0、中心在原點；一般食材半徑約 0.12 公尺以內，披薩約 0.17 公尺（盤子半徑 0.2，要露出盤邊）
- 縮到 22 px 還要認得出來，俯看和斜看都要；圓潤、精緻、可愛，和已核准的番茄、香菇、蛋同一種質感
- 顏色照 `foods.json` 的 `slots`／`palette` 登記，不要寫死；每關額外下載加起來不超過 2 MB
- 全部自己做，不照任何品牌或別的遊戲；做完在 [ASSET_REGISTER.md](ASSET_REGISTER.md) 補一列
- 狀態之間要一眼分得出來：切好看得到切面，炸好是金黃帶粗粒，煎好有煎痕，烤好邊緣上色

## A. 最先做：披薩和飲料（4-1 到 4-6，飲料也用在自助餐）
| 食物 | 狀態 | 模型名稱 | 程式 key | 關卡 | 現在的樣子 |
|---|---|---|---|---|---|
| 麵團 | 生的（圓麵團） | `item_dough_raw` | `dough` | 4-1 到 4-6 | 4-1 示意模型，其他小球 |
| 披薩底 | 壓平、有邊，還沒放料 | `item_pizza_base` | `dough&…` 的底層 | 4-1 到 4-6 | 同上 |
| 放在底上的番茄 | 生的 | `item_pizza_top_tomato` | `dough&…` 含 `tomato+` | 4-1 到 4-6 | 同上 |
| 放在底上的起司 | 生的 | `item_pizza_top_mozzarella` | `dough&…` 含 `mozzarella+` | 4-1 到 4-6 | 同上 |
| 放在底上的蘑菇 | 生的 | `item_pizza_top_mushroom` | `dough&…` 含 `mushroom+` | 4-4、4-6 | 小球 |
| 放在底上的培根 | 生的 | `item_pizza_top_bacon` | `dough&…` 含 `bacon+` | 4-5、4-6 | 小球 |
| 瑪格麗特披薩 | 烤好 | `dish_pizza_margherita` | `bake(dough&mozzarella+&tomato+)` | 4-1 到 4-6 | 4-1 示意模型，其他小球 |
| 蘑菇披薩 | 烤好 | `dish_pizza_mushroom` | `bake(dough&mozzarella+&mushroom+&tomato+)` | 4-4、4-6 | 小球 |
| 培根披薩 | 烤好 | `dish_pizza_bacon` | `bake(dough&bacon+&mozzarella+&tomato+)` | 4-5、4-6 | 小球 |
| 莫札瑞拉起司 | 生的（白色圓球） | `item_mozzarella_raw` | `mozzarella` | 4-1 到 4-6 | 4-1 示意模型，其他小球 |
| | 切好（厚圓片，2–3 片） | `item_mozzarella_cut` | `mozzarella+` | 4-1 到 4-6 | 同上 |
| 可樂 | 裝好一杯，連杯子和吸管 | `dish_cola` | `cola` | 4-2 到 4-6、5-2、5-3、5-6 | 小球 |
| 冰淇淋 | 裝好一份，連甜筒或小杯 | `dish_ice_cream` | `ice-cream` | 4-4、4-6、5-5、5-6 | 小球 |

- **四種放料是分開的薄層**，和 `item_pizza_base` 同一個原點、同一個大小，直接疊上去就對齊、不互相穿過。玩家可以照任何順序放，做成分層就不用每種組合各做一個。由下往上：番茄、起司、蘑菇、培根。底加最多四層，合計盡量在 1,100 個三角形以內
- 烤好的三種要靠顏色和形狀分開：瑪格麗特是紅底白起司加綠葉，蘑菇看得到蘑菇切片，培根是粉紅長條
- 可樂要很明顯的紅色杯子，圖樣用我們自己的紅白標誌，不能像任何真實品牌

## B. 接著做：沙拉和炸物
| 食物 | 狀態 | 模型名稱 | 程式 key | 關卡 | 現在的樣子 |
|---|---|---|---|---|---|
| 培根 | 生的（幾條） | `item_bacon_raw` | `bacon` | 4-5、4-6 | 小球 |
| | 切好 | `item_bacon_cut` | `bacon+` | 4-5、4-6 | 小球 |
| 馬鈴薯 | 生的 | `item_potato_raw` | `potato` | 5-1、5-2、5-3、5-5、5-6 | 小球 |
| | 切好（生薯條，淺黃） | `item_potato_cut` | `potato+` | 同上 | 小球 |
| 薯條 | 炸好（金黃一小堆） | `item_potato_cooked` | `fry(potato+)` | 同上 | 小球 |
| 雞腿 | 生的 | `item_drumstick_raw` | `drumstick` | 5-1、5-2、5-4、5-5、5-6 | 小球 |
| | 沾粉 | `item_drumstick_breaded` | `drumstick^` | 同上 | 小球 |
| 炸雞腿 | 炸好 | `item_drumstick_cooked` | `fry(drumstick^)` | 同上 | 小球 |
| 蝦子 | 生的 | `item_shrimp_raw` | `shrimp` | 5-2、5-5、5-6 | 小球（舊檔有同名模型，請重做成新質感） |
| | 處理好（去殼留尾） | `item_shrimp_cut` | `shrimp+` | 同上 | 同上 |
| | 沾粉 | `item_shrimp_breaded` | `shrimp+^` | 同上 | 小球 |
| 炸蝦 | 炸好，露出紅尾巴 | `item_shrimp_cooked` | `fry(shrimp+^)` | 同上 | 小球（舊檔的是水煮蝦，不能用） |

番茄起司沙拉（4-3）和培根起司沙拉（4-5、4-6）不用另外做：盤子上直接放切好的番茄、起司、培根。每一樣單獨放在盤子上也要好看。

## C. 最後做：煎台的菜
| 食物 | 狀態 | 模型名稱 | 程式 key | 關卡 | 現在的樣子 |
|---|---|---|---|---|---|
| 青菜 | 生的（整把） | `item_greens_raw` | `greens` | 5-3、5-4、5-5、5-6 | 舊的簡單形狀 |
| 煎青菜 | 煎好 | `item_greens_cooked` | `grill(greens)` | 同上 | 還是生的樣子 |
| 煎番茄 | 煎好，看得到煎痕 | `item_tomato_grilled` | `grill(tomato+)` | 5-3、5-6 | 還是整顆生番茄 |
| 肉丸 | 生的（一整塊絞肉） | `item_meatball_raw` | `meatball` | 5-4 | 小球 |
| | 切好（分成 3 顆生肉丸） | `item_meatball_cut` | `meatball+` | 5-4 | 小球 |
| 煎肉丸 | 煎好 | `item_meatball_cooked` | `grill(meatball+)` | 5-4 | 小球 |

## 焦掉
所有食物共用一個 `item_burnt`（key `burnt`），現在是舊模型，請重做一個新質感的。拿起來以後程式只知道「焦了」，不知道原本是什麼，所以**不用每樣各做一個**；做成一塊焦黑、冒一點裂紋、看得出不能吃的樣子就好。飲料機的東西不會焦。

## 已經有的，不要重做
`foods-lite.glb` 裡的 `item_tomato_raw`、`item_tomato_cut`、`item_mushroom_raw`、`item_mushroom_cut`、`ware_plate`、`ware_plates_2`、`ware_plates_4`、`ware_plates_dirty`。

毛豆（`edamame`）在食材表裡，但 4-1 到 5-6 都沒有用到，先不做。

## 順便記下的器具（不是食物，另外排）
- 外帶披薩盒：4-4 用。目前是程式畫的一張攤開的紙。要打開和蓋上兩種：`ware_pizza_box_open`（看得到裡面的披薩）、`ware_pizza_box_closed`
- 單個髒盤（可選）：`ware_plates_dirty`（3 個疊在一起）已在 W43 接進 3 個以上髒盤（桌上、手上、水槽）；1–2 個髒盤目前用 `ware_plate` 加程式畫醬汁與殘渣，若要統一質感可另外補 `ware_plate_dirty`。
- 披薩窯、紅色可樂機、冰淇淋櫃、裹粉台、自助餐檯：店面那邊已經有或正在做的就用店面的，這裡不重複

## 做完以後
推到建模自己的分支，附一張全部食物的對照圖（正常大小加 22 px 小圖）。`tests/unit/play/theme.test.ts` 會檢查 4-1 到 5-6 每一份料的每一步都有模型，漏掉會失敗。
