# 建置後大小與檔案使用（0.1.5.2 盤點，DS18）

> 摘要：在 `muse/0152-star-lines-final`（`e0e73a2`，2026-12-28）實際跑 `npm run build`，用 `scripts/check-size.mjs` 同口徑（`dist/client` 排除 `.map`、`.m4a`，`zlib.gzipSync`，1 KB = 1024 bytes）量到全部非音樂檔 **4,911.0 KB**（5,028,894 bytes gzip；上限 5,120.0 KB，剩 209.0 KB）。
> 盤點後找到「畫面不變」合計 **637.2 KB** 的做法（523.3 KB 現在可做＋113.9 KB 等 15 間新店面接完後可做）；以題目給的 15 間新店約 740 KB 計，全部做完剩 **4,273.9 KB**，加新店 **5,013.9 KB**，放得下（剩 106.1 KB）。但若新店還要比照現行每間附帶 JSON chunk＋縮圖，會再多 271.9 KB，就會超 165.8 KB，詳見 §5。
> **本次只盤點、只在 scratchpad 副本做量測，沒有刪檔、沒有改程式、沒有合併、沒有碰 main、沒有部署。**

## 1. 建置產物與最大的 30 個檔案

`npm run build` 產出 `dist/client` 共 **98 個檔案**（排除 `.map`）：非音樂 **79 檔**（raw 7,518,421 bytes／gzip **5,028,894 bytes＝4,911.0 KB**）、`.m4a` **19 檔**（gzip 7,094.0 KB，另受 ADR-0052 的 8,192 KB 上限，腳本把它們全部叫「背景音樂」；其中 8 檔其實是 `emotes-test`，見 §2）。

- 上限 **5,120.0 KB（5,242,880 bytes）**；目前 **4,911.0 KB**，剩 **213,986 bytes＝209.0 KB**。
- 3 MB 目標（3,072.0 KB）：目前超過 1,839.0 KB（`check-size` 的既有 warning）。

| 排名 | 建置檔 | 原始 bytes | gzip bytes | gzip KB | 哪些關卡用到 |
|---:|---|---:|---:|---:|---|
| 1 | `icon-512.png` | 413,778 | 413,910 | 404.2 | 無關卡專屬；`public/icon-512.png`，`public/manifest.webmanifest:11` 安裝圖示 |
| 2 | `assets/play-BAJyhNaw.js` | 1,086,336 | 317,785 | 310.3 | 全部 30 關＋大廳（`play.html:24` 入口，首次載入） |
| 3 | `assets/dolls-lite-BjjdM-Pv.glb` | 551,776 | 284,563 | 277.9 | 全部 30 關＋大廳（`assets.ts:13,91` `loadKit()` 共用） |
| 4 | `assets/name-9-DrSkEcnJ.woff2` | 181,824 | 181,902 | 177.6 | 全部關卡（玩家名字字型；`unicode-range` 有字才下載） |
| 5 | `assets/foods-lite-BSMS58Ei.glb` | 249,264 | 175,018 | 170.9 | 全部 30 關（`assets.ts:16,91` `loadKit()` 共用） |
| 6 | `assets/name-6-BhWbY2q9.woff2` | 171,172 | 171,245 | 167.2 | 全部關卡（玩家名字字型，有字才下載） |
| 7 | `assets/ui-700-C1LqHckE.woff2` | 164,260 | 164,333 | 160.5 | 全部 30 關＋大廳（固定介面字型，`fonts.css:6`） |
| 8 | `assets/name-8-CCdDw8jo.woff2` | 159,680 | 159,748 | 156.0 | 全部關卡（玩家名字字型，有字才下載） |
| 9 | `assets/ui-900-CqVJ9s85.woff2` | 153,520 | 153,588 | 150.0 | 全部 30 關＋大廳（固定介面字型，`fonts.css:12`） |
| 10 | `assets/name-4-C1ctVdpz.woff2` | 152,448 | 152,516 | 148.9 | 全部關卡（玩家名字字型，有字才下載） |
| 11 | `assets/name-7-BCW4eheY.woff2` | 150,112 | 150,180 | 146.7 | 全部關卡（玩家名字字型，有字才下載） |
| 12 | `assets/name-5-C_-uMJxt.woff2` | 145,128 | 145,191 | 141.8 | 全部關卡（玩家名字字型，有字才下載） |
| 13 | `assets/4-5-lite-BAOs_Xfd.glb` | 252,116 | 143,745 | 140.4 | 只 4-5（`theme.ts:94-97` TWO_SCREEN_SHOPS；`view.ts:133` SHOP_LEVELS） |
| 14 | `assets/4-6-lite-YNUfCVNK.glb` | 261,348 | 143,038 | 139.7 | 只 4-6（TWO_SCREEN_SHOPS） |
| 15 | `assets/name-2-s5Pp-EuQ.woff2` | 139,000 | 139,063 | 135.8 | 全部關卡（玩家名字字型，有字才下載） |
| 16 | `assets/name-1-BB7m_MYA.woff2` | 128,868 | 128,926 | 125.9 | 全部關卡（玩家名字字型，有字才下載） |
| 17 | `assets/name-3-KONZ1IzF.woff2` | 128,072 | 128,130 | 125.1 | 全部關卡（玩家名字字型，有字才下載） |
| 18 | `assets/5-5-lite-CfsJltiG.glb` | 198,828 | 115,431 | 112.7 | 只 5-5（TWO_SCREEN_SHOPS） |
| 19 | `assets/name-0-Da5LJzfK.woff2` | 107,180 | 107,233 | 104.7 | 全部關卡（玩家名字字型，有字才下載） |
| 20 | `assets/old-guests-CrsbKo9M.glb` | 150,212 | 103,953 | 101.5 | 全部 30 關都會下載（`assets.ts:14,91` `loadKit()`）；目前實際畫在 15 個未換新店面關卡＋舊縮圖 |
| 21 | `assets/5-6-lite-fLyeVBKo.glb` | 153,796 | 89,045 | 87.0 | 只 5-6（TWO_SCREEN_SHOPS） |
| 22 | `assets/1-5-lite-FjX9ZD1h.glb` | 177,580 | 87,414 | 85.4 | 只 1-5（TWO_SCREEN_SHOPS） |
| 23 | `assets/1-6-lite-DedahaXQ.glb` | 167,824 | 84,726 | 82.7 | 只 1-6（TWO_SCREEN_SHOPS） |
| 24 | `assets/kitchen-kit-lite-CypHrOJd.glb` | 147,176 | 80,833 | 78.9 | 全部 30 關（`assets.ts:18,91` `loadKit()`；舊廚房＋新店面設備） |
| 25 | `icon-192.png` | 79,951 | 79,994 | 78.1 | 全部頁面（`play.html:14` favicon、`install.tsx:82,100,189`、`manifest.webmanifest:10`） |
| 26 | `assets/4-2-lite-DcmnkskV.glb` | 124,760 | 76,627 | 74.8 | 只 4-2（`theme.ts:51-54` SINGLE_SCREEN_SHOPS） |
| 27 | `apple-touch-icon.png` | 71,163 | 71,206 | 69.5 | 全部頁面（`play.html:15` iOS 主畫面圖示） |
| 28 | `assets/3-6-lite-yezUKo6L.glb` | 118,524 | 69,488 | 67.9 | 只 3-6（TWO_SCREEN_SHOPS） |
| 29 | `assets/4-1-lite-C5AEWWe4.glb` | 107,132 | 69,009 | 67.4 | 只 4-1（SINGLE_SCREEN_SHOPS；`view.ts:134`） |
| 30 | `assets/4-4-lite-cjT63tvI.glb` | 107,148 | 65,736 | 64.2 | 只 4-4（SINGLE_SCREEN_SHOPS） |

- 其餘 5 個店面專屬 GLB 不在前 30：4-3、5-1、5-2、5-3、5-4；全部 15 個店面 GLB 各自只有對應那一關使用（`theme.ts:46-110` 共 15 間；`view.ts:133-149` `SHOP_LEVELS` 也是這 15 關）。`tables-lite`（12.0 KB gzip）只 7 個雙畫面關卡，`tools.glb`（26.3 KB gzip）只 8 個單畫面關卡。
- 第 31 名起：`5-2-lite` 63.6 KB、`5-1-lite` 59.1 KB、`5-3-lite` 57.5 KB、`4-3-lite` 56.1 KB、`5-4-lite` 51.4 KB、`dining-lite` 38.1 KB、`items` 36.9 KB、`tools` 26.3 KB、15 張縮圖 13–19 KB、各關 JSON chunk 1.8–2.7 KB 等，不在前 30。
- 算法對照：`scripts/check-size.mjs:19` 用 `file.endsWith('.m4a')` 把所有 `.m4a` 排除在 5 MB 之外（不是只排 `assets/music`），所以 8 個 `emotes-test` 音檔也被當成「背景音樂」；詳見 §2。

## 2. 沒有任何關卡用到的模型、圖片、聲音（含搜尋證據）

**檔案層級**：沒有整個未 import 的 `.glb`、`.webp`、`.m4a`。整個檔案沒被程式／頁面引用的是下面幾個附屬檔；模型層級則有數個 GLB 內部零件從不進入任何關卡的取用集合：

| 項目（所在檔） | 可省 gzip | 被誰用不到的證據（實際搜尋） |
|---|---:|---|
| `guests-lite.glb` 的 `townie` 32 件、`peg` 32 件、`capy` 30 件（共 94 件） | **49.9 KB**（實測重建 64,322→13,242） | `theme-model.ts:547` 只取 `p.extras.var === 'bean'`（`:535` 拿 `guests.bean`）；`grep -rn "townie\|capy\|'peg'" src/ tests/ docs/` 0 筆，只存在 `assets/glb/guests/guests.json:3,281,379` 定義與 GLB 節點 |
| `dolls-lite.glb` 的 `hairbare`／`hairtop` 共 11 件（tomato 3、shrimp 2、其餘 6 各 1） | **51.8 KB**（284,563→231,512） | `cast.ts:67-70` 明確排除 `cat === 'hairbare'`、`'hairtop'`；`grep -rn "hairbare\|hairtop" src/` 只命中 `cast.ts` 這一行；`dolls.json` 只有 `tris` 統計／外觀資料 |
| `foods-lite.glb` 的 9 件：`dish_braised_pork_rice`、`dish_tomato_soup`、`dish_stir_fried_greens`、`ware_ricebowl`、`ware_soupbowl`、`ware_plates_2`、`ware_plates_4`、`ware_rack`、`ware_rack_full` | **42.3 KB**（175,018→131,675） | `kit.ts:143-144` `food(part)` 只查 `foods.json.parts` 的值；`kit.ts:153-160` `item(name)` 先查 foods、再查 `items.glb`；`grep -rn` 這 9 個名字在 `src/ tests/ scripts/` 0 筆（`ware_plates_2/4` 只出現在設計文件 `docs/art/FOOD_MODELS_NEEDED.md:86`） |
| `items.glb` 的 18 件：11 件與 `foods-lite` 同名被蓋掉（`item_burnt`、`item_egg_raw/cooked`、`item_mushroom_raw/cut`、`item_shrimp_raw/cut/cooked`、`item_tomato_raw/cut`、`ware_plate`）＋7 件從沒引用（`fx_smoke`、`fx_steam`、`item_corn_raw/cut`、`item_onion_raw/cut`、`item_rice_raw`） | **25.5 KB**（37,828→11,668；只刪 11 件同名 17.5 KB、只刪 7 件 0 未用 7.9 KB） | `kit.ts:154` `if (this.foods.has(name)) return this.foods.get(name)`：`foods-lite` 已有同名的 10 件由 `foods.json.parts` 供給、`ware_plate` 由 `kit.item('ware_plate')` 先查到 foods-lite；7 件 `grep -rn` 在 `src/ docs/levels/data docs/design/scoring.v1.json tests/` 0 筆；`food.ts` 只直接用到 `item_noodle_raw/cooked`、`item_rice_cooked`、`item_fish_raw/cut/cooked`、`item_lettuce_raw/cut`、`ware_bowl`、`ware_soupfill` |
| `kitchen-kit-lite.glb` 的 19 件：`awning`、`corner`、`crate_mush`、`crate_onion`、`crate_tomato`、`drinks`、`jars`、`pass`、`plant_broadleaf`、`plant_kumquat`、`plant_scallion`、`plant_sword`、`plate_rack`、`plates`、`plinth`、`sacks`、`stove_pan`、`step`、`table` | **46.6 KB**（80,833→33,148；新店全接完後只留 9 件可到 **59.0 KB**，80,833→20,455） | `kit.piece(name)` 只由 `diorama.ts:41-73`、`kitchen.ts:144-358`、`theme-model.ts:562-593` 呼叫；所有 `piece('...')` 字面值合計只用 16 件（`floor,counter,board,stove_pot,stove_wok,stove_grill,stove_fry,sink,pass_bell,bin,divider,wall,wall_window,wall_shelf,belt,crate`）；19 件在 `src/` 無任何 `piece()` 命中（`drinks` 在 `kitchen.ts:69` 是本地程序造型，不是 `kit.piece`） |
| `tools.glb` 的 `plate_rack` | **2.8 KB**（26,971→24,131） | `theme-model.ts:575-576` `case 'plates'` 回傳 `EMPTY`（註解：原盤子位不放托盤／盤架）；`grep -rn "plate_rack" src/` 0 筆 |
| `dining-lite.glb` 的 `floor_parquet` | **0.2 KB**（39,043→38,882） | 15 個 `assets/glb/shops/*.json` 的 `floor`／`zones.floor` 與 `dining.json` 的 `doors/seats` 都沒用到；`grep -rn "floor_parquet" src/` 0 筆，只在 `dining.json` 的 `floors/items` 舊說明資料 |
| `public/licenses.txt` | **2.5 KB**（2,586 bytes gzip） | `grep -rn "licenses" src/ index.html play.html wrangler.jsonc` 沒有連結／fetch（只有 `src/server/worker-configuration.d.ts` 的 Apache 註解）；授權全文可能仍要保留給人工查閱 |
| `dist/client/play.html`（由 Vite 產生） | **0.6 KB**（581 bytes gzip） | 與 `index.html` 完全相同，`vite.config.ts:35-38` 把 `play.html` 複製成 `index.html`；`grep -rn "play\.html" src/ index.html` 0 筆；`wrangler.jsonc` 以 `index.html` 回所有路徑。`vite.config.ts:19-20` 註解說留一份即可 |
| `assets/glb/manifest.json` 的 `kitchen/kitchen-sample.glb` 條目（`manifest.json:1766`，474 B，無此檔）與 `guests/old-guests.glb` 紀錄 | 含在 §4 的 JSON 精簡 10.7 KB 內，未單獨量 | `kit.ts:29-35` `Manifest` 介面只留 `kitchen/kitchen-kit-lite.glb` 與 `ingredients/items.glb`；`grep -rn "kitchen-sample" src/` 0 筆 |

- **圖片**：`public/icon-512.png`、`icon-192.png`、`apple-touch-icon.png` 全部有引用（`manifest.webmanifest:10-11`、`play.html:14-15`、`ui/install.tsx:82,100,189`）；15 張 `assets/thumbs/*.webp` 全部在 `scene/shop-thumbs.ts:1-15` import 且和 `SHOP_LEVELS` 的 15 關一一對應（`tests/unit/play/shop-thumbs.test.ts` 擋著）。**沒有未用圖片檔。**
- **聲音**：11 首音樂全部在 `src/client/audio/tracks.ts:1-11` import；8 個 `assets/emotes-test/*.m4a` 全部在 `src/client/audio/emote.ts:9-16,28-37` 定義，並由 `audio/index.ts:185,211` `preloadEmotes()` 在第一次互動後下載；其他 SFX 是 `src/client/audio/` 即時合成。**沒有未用聲音檔。**但 8 個 `emotes-test` 是文件明載的「測試版」（`emote.ts:1-6`：宇 2026-12-26 判 70 分先用、之後換正式版；`docs/art/ASSET_REGISTER.md` 也寫商用條款待核對）：raw 352,551 bytes／gzip **344,944 bytes＝336.9 KB**，打包在 `dist/client/assets/`；`check-size.mjs:19` 把它們算進「19 首背景音樂」（19 首合計 7,094.0 KB，其中 11 首真音樂 6,757.1 KB、8 首 emote 336.9 KB），因此不計入 5 MB 總量。若把 emote 也算進「全部檔案」，現在會是 4,911.0＋336.9＝**5,247.9 KB**（已超 5,120 KB 127.9 KB）。
- **舊店面**：目前 15 個關卡（1-1～1-4、2-1～2-6、3-1～3-5）還沒換新店面，仍在用程序造的舊廚房與 `old-guests.glb`（`old-guests.ts:5-8` 註解：等每一關都換成新店面的客人，`old-guests.ts`、`face-lines.ts`、`old-guests.glb` 就可以一起刪掉）；目前工作樹沒有任何 `shops-lite.glb` 舊店面 GLB（`assets/glb/shops/` 只有 15 個 `<id>-lite.glb`、`tables-lite.glb`、`tools.glb`）。所以 `old-guests.glb` 目前**不是**未用，要等 15 間新店面接完才會變成未用（§4、§5 另列）。

## 3. 重複的東西、舊店面殘留、測試檔

| 重複／殘留 | 大小／證據 | 說明 |
|---|---:|---|
| 字型：`name-0..9.woff2` 和 2 個 UI 字型重複的 **609 個字** | gzip 1,464,134→1,327,314，可省 **133.6 KB**（raw 1,463,484→1,326,704） | UI 字型 `ui-700/ui-900` 各 722 字（cmap 完全相同）；`theme.css:56-57` `--font` 把 `"Goround UI"` 排在 `"Goround Name"` 前面，UI 已涵蓋的字永遠不會查 `Goround Name`。逐檔實測移除重疊字後：name-0 −100 字、name-1 −60、name-2 −68、name-3 −76、name-4 −51、name-5 −47、name-6 −49、name-7 −54、name-8 −50、name-9 −54（共 609 字）。 |
| `foods-lite.glb` ↔ `items.glb` 同名模型 11 件 | 舊 `items.glb` 那份永遠不會被取用；移除這 11 件可省 **17.5 KB**（`items.glb` 全部 18 件未用合計 **25.5 KB**） | `kit.ts:153-159`：`item(name)` 先 `if (this.foods.has(name)) return this.foods.get(name)`；`foods.json.parts` 已提供其中 10 個同名模型，`ware_plate` 則由 `foods-lite` 的 `ware_plate` 先中。兩份同名但幾何不是逐 byte 相同（舊版是新版前排前的舊模型）。 |
| 15 個 `assets/glb/shops/*.json` 的共同欄位 `slots/palette/blend/gloss` | 14 間完全相同（只有 4-3 四個欄位都不同）；實際建置抽成一個共用 JSON 可省 **13.4 KB**（13,674 bytes gzip） | 15 檔 minify 後 JSON gzip 合計 33,329→共用後 19,584（`slots`+`palette`+`blend`+`gloss` 每檔原約 3 KB raw）；`venues` 有 4 種變體、`shops[id].map` 又重複各關 `grid`（`theme.ts:239,253` 拿來比對），這兩項未算進 13.4 KB。 |
| 6 個店面 GLB 間重複的小 accessor（玻璃／遮雨棚零件） | 8 組重複，額外重複的未壓縮幾何 **4,612 bytes raw**；單獨 gzip 量不到（meshopt 流是整檔編碼） | 1-5↔1-6 `glass`、1-5/1-6/3-6 `glass`、1-6↔4-6 `glass`、3-6↔5-5 `glass`、4-5↔5-3 `shade`；都是 24～416 頂點小面片（見 §附錄重測指令）。共用收益很小，不列主要節省。 |
| `old-guests.glb` 內部 `mesh#22`／`mesh#23` 兩條腿幾何完全相同 | 每份 4,064 bytes raw；兩節點改指同一個 mesh 重建後 gzip 省 **0.3 KB**（103,947→103,653；原檔 103,953） | `nodes` 44/46 分別掛 `mesh 22/23`，只差 parent 的 x 位移 ±0.068；兩份是逐 byte 相同。等 15 店全部換完直接刪整檔（101.5 KB）更划算。 |
| `play.html`／`index.html` | 各 raw 1,220 bytes、gzip 581 bytes（0.6 KB） | `vite.config.ts:35-38` 在 `generateBundle` 把 `play.html` 原樣 emit 成 `index.html`；`vite.config.ts:69` 仍把兩個都放進 input（或 build 後只留一份即可）。 |
| 舊店面殘留 | 見 §2、§4 | `old-guests.glb`（101.5 KB）、舊程序廚房 `kitchen.ts`／`diorama.ts`／`old-guests.ts`／`face-lines.ts`、`kitchen-kit-lite` 的 19 件舊裝飾（含 4 件 `crate_*`、植物、`awning`、`pass`、`plinth` 等）、`manifest.json` 的 old-guests／kitchen-sample 紀錄。程式碼體積因為要等 15 店接完才能拆，未單獨量到（量不到）。 |
| 測試／除錯用檔案被打包 | `assets/emotes-test/*.m4a` 8 檔 **336.9 KB gzip**（`check-size` 被 `.m4a` 規則排除）；`netsim-*.js` **0.8 KB**；`kitchen-sample` 條目 474 B raw | `emote.ts:1-6` 明寫「測試版，之後要換正式版」；`docs/art/ASSET_REGISTER.md` 登記測試版聲音；`netsim` 只在 `?debug=1&net=...` 或 dev 才由 `lazy-sim.ts:11` 下載（`net-presets.ts:17-21`），正式玩家不會抓，但仍佔 dist 計數；`tests/` 底下沒有被打包進 `dist/client`（`vite.config.ts:69` input 只有 `play.html`，`src/` 沒有 import `tests/`）。 |

## 4. 省空間的做法（由大到小）

單位都是 `check-size` 的 gzip bytes ÷ 1024。**粗體＝畫面不變、計入 §5 合計**；其他是備選（有畫面／相容風險、或等新店接完）。

| # | 省多少 KB | 做法／改哪些檔案 | 風險 | 畫面會不會變 | 計入合計 |
|---:|---:|---|---|---|---|
| 1 | 1,429.8 KB | 刪掉整個 `Goround Name`（`src/client/play/fonts/name-0..9.woff2`，共 1,464,134 bytes gzip），玩家名字罕用字改用系統字型；`scripts/font-subset.sh`、`fonts.css` 一併改 | 高：玩家名字的字型/粗細會跟現在不同，部分字型大小比例也不同 | **會變**（罕用字 fallback 系統字型） | 否 |
| 2 | 441.1 KB | 3 張 PNG 改 256 色調色盤（`public/icon-512.png` 327.7 KB、`icon-192.png` 60.1 KB、`apple-touch-icon.png` 53.4 KB；實際輸出 79,305／18,469／16,530 raw bytes） | 中：sharp 量化輸出，非無損；實測每色版平均差 1.47/255、最大差 35/255（icon-512；192 max 32、apple max 29），需目視確認無色階 | **可能略有色階**（有損） | 否（若宇可接受則可採用） |
| 3 | 282.0 KB | 3 張 icon 改無損 WebP（`icon-512.webp` 197,236/197,319 gzip、`icon-192.webp` 41,670/41,686、`apple-touch` 37,350/37,367）；改 `play.html`、`manifest.webmanifest`、`install.tsx` 的 src/type | 中：格式相容風險（iOS apple-touch-icon 與 manifest 對 WebP 支援要實機確認；可只換 icon-512/192，apple-touch 保持 PNG） | 像素實測差 0（無損），但檔名/路由要改 | 否 |
| 4 | **143.4 KB** | 3 張 PNG 只重壓（`sharp().png({compressionLevel:9,adaptiveFiltering:true})`，覆蓋 `public/icon-512.png` 300,671 raw／300,784 gzip、`icon-192.png` 61,833／61,871、`apple-touch-icon.png` 55,529／55,567） | 低：PNG 無損，像素逐 channel 比對差 0 | **不變** | **是** |
| 5 | **133.6 KB** | `name-0..9.woff2` 移除與 `ui-700/ui-900` 重複的 609 個字（10 檔各自子集，保留原 `unicode-range`；同步改 `scripts/font-subset.sh` 讓以後重新產出時扣掉 UI 字集） | 低：需確認 `theme.css:56-57` 的 `"Goround UI"` 永遠排在 `"Goround Name"` 前；已用 fontTools 4.60.2 實測（4.69.1 索引抓不到，數字可能差幾 bytes） | **不變**（同一套 Chiron GoRound TC，UI 字型原本就優先） | **是** |
| 6 | **101.5 KB** | 等 15 間新店面全部接進 30 關後刪 `assets/glb/guests/old-guests.glb`，並拆掉 `assets.ts:14,91` import；同步移除 `old-guests.ts`／`face-lines.ts`／舊關卡縮圖路徑（JS 省多少量不到） | 中：**不能現在刪**，現有 15 個舊店面關卡仍在下載／使用；要等新店＋新縮圖都到位 | 舊關卡換成新店面（預定的美術升級；不會變差） | **是（等新店）** |
| 7 | **59.0 KB**（現在可先做 46.6 KB） | `kitchen-kit-lite.glb` 移除目前用不到的 19 件零件（§2）可省 46.6 KB；等舊店面全換新後只留 9 件（`board,crate,sink,bin,belt,stove_pot,stove_wok,stove_grill,stove_fry`）再省到 59.0 KB。`manifest.json` 的 `pieces` 元資料同步移除已含在 JSON 精簡（#13），不另計 | 低→中：`kit.piece` 只認上述 16 件；測試／美術工具可能讀 `manifest.json` | **不變** | **是** |
| 8 | **51.8 KB** | `dolls-lite.glb` 移除 11 件 `hairbare/hairtop` 零件（§2）；`dolls.json` 的 `tris` 等統計已在 JSON 精簡（#13）內 | 低：`cast.ts:67-70` 已排除，所有角色都戴帽子；若未來要做脫帽造型才需保留 | **不變** | **是** |
| 9 | **49.9 KB** | `guests-lite.glb` 只留 `bean` 的 21 件，移除 `townie/peg/capy` 94 件；`guests.json` 只留 `guests.bean` 已含在 #13 | 低：`theme-model.ts:547` 只取 bean；若未來要換豆豆人以外客人需重做 | **不變** | **是** |
| 10 | **42.3 KB** | `foods-lite.glb` 移除 9 件舊菜／容器（§2）；`foods.json.items` 清掉這 9 個條目（JSON 部分未單獨量，不計入） | 低：`kit.food`／`kit.item` 都查不到這些名字；食譜仍走 `ware_bowl`＋`ware_plate` 程序組合 | **不變** | **是** |
| 11 | **25.5 KB** | `items.glb` 只留 10 件實際會用的（`item_fish_*` 3、`item_lettuce_*` 2、`item_noodle_*` 2、`item_rice_cooked`、`ware_bowl`、`ware_soupfill`）；`manifest.json` 的 `items` 元資料清掉未用 18 件已含在 #13 | 低：11 件被 `foods-lite` 先攔、7 件 0 命中；若以後新增舊式食材要補回 | **不變** | **是** |
| 12 | **13.4 KB** | 14 個店面 JSON 抽出共同 `slots/palette/blend/gloss` 到共用檔（4-3 保留自己的），`theme.ts:156-168` 合併；實際 build 實測省 13,674 bytes | 中：要改 `theme.ts` 載入／型別（4-3 例外），單元／e2e 要重跑 | **不變** | **是** |
| 13 | **13.2 KB** | 執行期只打包使用到的 JSON：`manifest.json`（只留 kitchen/items 的 slots/venues/palette）、`dolls.json`（只留 palettes/gloss/stride/lift）、`guests.json`（只留 bean）、`dining/tables.json`（去 items/floors）、`catalog.json`（去 `_說明/tiles/process/tableKinds/narrow`）、30 個關卡 JSON（去 `starTune`、`size`、`generated` 未用欄位等，保留 `toLevel()` 用到的欄位）；在 scratch 副本 build 實測：一般 JSON 10,936 bytes＋關卡 JSON 2,599 bytes＝13,535 bytes | 低→中：`docs/levels/data/*.json` 同時是產生器來源，不能直接刪來源，要改成 build 前精簡或抽掉 `toLevel()` 已忽略的欄位；測試／產生器需確認 | **不變** | **是** |
| 14 | **12.4 KB** | 同 #7：等舊店面全換新後，`kitchen-kit-lite.glb` 再移除 `floor,counter,pass_bell,divider,wall,wall_window,wall_shelf` 7 件（16→9 件）多省 12,693 bytes | 中：依賴 #6 的舊店面退場 | **不變** | **是（等新店）** |
| 15 | **2.8 KB** | `tools.glb` 移除 `plate_rack` | 低：`theme-model.ts:575` 盤子位回 EMPTY；未來若重啟盤架才需要 | **不變** | **是** |
| 16 | **2.5 KB** | `public/licenses.txt`（2,586 bytes）未連結，移出 dist（或只在外部保留） | 中：授權全文可能需提供；先確認宇／上架需求 | 無關畫面 | 否（除非確認可刪） |
| 17 | **0.6 KB** | 只留 `/index.html` 一份（或讓 Vite 不再 emit 被複製的 `play.html`），改 `vite.config.ts:15-38`、`69` | 低：現在沒有任何頁面連 `/play.html`，但舊書籤可能直連 | 無關畫面 | **是** |
| 18 | **0.2 KB** | `dining-lite.glb` 移除 `floor_parquet` | 極低 | **不變** | **是** |
| 19 | 量不到 | 舊店面的程序碼（`kitchen.ts` buildKitchen、`diorama.ts`、`old-guests.ts`、`face-lines.ts`、`play-view.ts` 舊分支）在 15 店都換完後拆掉；JS bundle 會再降，但本次不改程式，單獨量不到 | 中：要等新店接完、改程式、重跑 e2e | 舊關改新店（預定） | 未計入（量不到） |

## 5. 全部做完剩多少 KB？15 間店放不放得下？

以 `e0e73a2` 實測為準：目前 **4,911.0 KB**（5,028,894 bytes gzip）；上限 5,120.0 KB。

- **畫面不變、現在就能做**（#4、5、7 的 46.6、8、9、10、11、12、13、15、17、18；不含 #7 的 12.4 與 #6；#16 `licenses.txt` 未計入）：
  - 各項 exact bytes 合計 **535,818 bytes＝523.3 KB**（143.4＋133.6＋46.6＋51.8＋49.9＋42.3＋25.5＋13.4＋13.2＋2.8＋0.6＋0.2；四捨五入後相加可能有小數差）。把這些做法套進 scratchpad 副本實際 build（不含 #17 的 `play.html` 移除）量到 **4,388.3 KB**（5,028,894→4,493,642 bytes，省 535,252 bytes＝522.7 KB）；再加 #17 的 581 bytes 就是 523.3 KB。
- **再加上等 15 間新店面全部接完後可做的**（#6 `old-guests.glb` 101.5 KB＝103,953 B＋#7/#14 再省 12.4 KB＝12,693 B）＝**113.9 KB**（116,646 bytes）。
- **全部做完（新店接完後）**：5,028,894－652,464＝4,376,430 bytes＝**4,273.9 KB**。
- **加 15 間新店面約 740 KB**（用題目給的估計值；740×1024＝757,760 bytes，平均每間約 49.3 KB gzip）：
  - **4,273.9＋740＝5,013.9 KB**（5,134,190 bytes gzip）≤ 5,120.0 KB，**放得下**，剩餘 **106.1 KB**。
  - 注意：這 106.1 KB 的空間**包含**刪掉 `old-guests.glb` 的 101.5 KB。若 15 間新店接完但還不刪 `old-guests.glb`／不拆舊廚房零件，只靠現在安全的 523.3 KB：4,911.0－523.3＋740＝**5,127.8 KB**，會超上限 **7.8 KB**。所以「新店全部換完後刪 old-guests.glb」一定要做（或另外再省 >7.8 KB，例如 #19 舊程式碼拆掉）。
- **但 740 KB 只算新店 GLB 的話，還要加新店的附屬檔**：用現行 15 間店實測換算：
  - 現行 15 間店面 GLB 合計 **1,208.4 KB** gzip；15 個店面 JSON chunk 合計 **33.6 KB**（34,392 bytes）；15 張縮圖 `assets/thumbs/*.webp` 合計 **238.3 KB**（244,031 bytes）。
  - 若 15 間新店也比照現行做法各帶 JSON chunk 與縮圖，會再多 **271.9 KB**（34,392＋244,031＝278,423 bytes）：
    - 嚴格畫面不變方案：4,273.9＋740＋271.9＝**5,285.8 KB**，**超 5,120 KB 165.8 KB**，放不下；還需再找約 170 KB（或確認新店不帶縮圖／共用 JSON）。
    - 若改採 #2（3 張 icon 256 色調色盤，比 #4 多省 297.7 KB）：4,911.0－(523.3＋297.7＋113.9)＋740＋271.9＝**4,988.1 KB**，放得下，剩 131.9 KB；但 icon 是有損（平均差 1.47/255、最大 35/255），要宇看過接受。
    - 若改採 #3 WebP 無損（比 #4 多省 138.5 KB）：4,911.0－(523.3＋138.5＋113.9)＋740＋271.9＝**5,147.2 KB**，仍超 27.2 KB（還要再補 ~28 KB 或只用在不需縮圖的新店）。
  - 因此結論分兩層：**只算題目 740 KB → 嚴格畫面不變也放得下（5,013.9 KB）**；**若 740 KB 沒含新店的 JSON／縮圖而新店比照現行做法 → 嚴格方案放不下（5,285.8 KB），需確認 740 KB 的口徑，或接受 icon 調色盤等有損做法／再省 ~170 KB**。

### 5.1 量測方法／重現

- 基準：`git rev-parse HEAD` = `e0e73a2f5c3bc771afff7c9d934397e11d5a54e0`，分支 `deepseek/size-budget-0152`；`npm run build` 後 `scripts/check-size.mjs` 輸出 `4,911.0 KB / 5120.0 KB`。
- 每個檔案的 raw/gzip 用 Node `fs.statSync`、`zlib.gzipSync(readFileSync(path))`，排除 `.map` 與 `.m4a`，排序與 `scripts/check-size.mjs:20-28` 相同。
- GLB 精簡用 Node + `meshoptimizer@1.1.1`（node_modules 內）把 meshopt 流解壓、依 `theme-model.ts`／`cast.ts`／`kit.ts` 的取用條件移除節點，再用同一 `encodeGltfBuffer` 重壓；「全部保留」重建對原檔 gzip 誤差 ≤ 4 bytes，重建後逐 accessor 比對 bytes 相符。想重算可看本節附錄指令（實際 repo 未動）。
- Icon 用 repo `node_modules` 內建的 `sharp` 重壓；PNG lossless 與 WebP lossless 都逐 RGBA channel 比對差 0；palette 256 有差（見 #2）。
- 字型子集用 scratchpad 安裝的 `fonttools 4.60.2` + `brotli 1.2.1`（`font-subset.sh` 指定 4.69.1，但索引只能抓到 4.60.2）；其餘選項與 `scripts/font-subset.sh:15-18` 相同（`--flavor=woff2 --layout-features=kern,tnum,lnum --no-hinting`），並從已有 `name-*.woff2` 的 cmap 扣掉 UI 字型字集。
- 合併建置量測在 scratchpad 專案副本做（`rsync` 排除 `.git/node_modules/dist`，`node_modules` 用 symlink），不是 repo 工作樹；原 repo 除了本文件沒有改任何檔案，沒有刪檔。

### 5.2 量不到／未驗證

- **未量到**：拆掉舊店面程序碼（`kitchen.ts`／`diorama.ts`／`old-guests.ts`／`face-lines.ts`）後 `play-*.js` 會少多少 gzip：要先完成 15 間新店面、改程式才能安全量，本次只盤點，量不到。
- **未單獨量 gzip**：店面 GLB 間 8 組重複小 accessor（只看得到未壓縮 4,612 bytes 重複），因為 meshopt 是整檔流壓縮，單獨切出來量不到；金額很小。
- **未量到**：Cloudflare 實際部署 Brotli／CDN 大小；數字都是本機 `check-size` 的 gzip 口徑。
- **未實機確認**：icon 256 色調色盤（#2）只量像素差，未在真正手機主畫面看；`emotes-test` 的 8 檔是測試版音檔，是否會換正式版與 336.9 KB 如何算，要等宇決定。
- **假設值**：15 間新店約 740 KB 是題目給的估數，實際模型尚未完成，無法量；現行 15 間店的平均為每間 GLB 80.6 KB gzip、JSON chunk 2.2 KB、縮圖 15.9 KB（供 §5 附屬成本換算）。

## 附錄：重測指令（唯讀，不寫回 repo）

```bash
# 1) 本次基準建置
npm run build                      # scripts/check-size.mjs 會印 4911.0 KB / 5120.0 KB

# 2) 每個 dist 檔案的 raw/gzip（與 check-size 同口徑，排除 .map/.m4a）
node --input-type=module -e '
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { gzipSync } from "node:zlib";
const root="dist/client";
const walk=d=>readdirSync(d).flatMap(n=>{const p=join(d,n);return statSync(p).isDirectory()?walk(p):[p]});
const rows=walk(root).filter(f=>!f.endsWith(".map")&&!f.endsWith(".m4a"))
 .map(f=>({file:relative(root,f),raw:statSync(f).size,gzip:gzipSync(readFileSync(f)).length}))
 .sort((a,b)=>b.gzip-a.gzip);
rows.slice(0,30).forEach((r,i)=>console.log(i+1,r));
'

# 3) 未使用／重複的搜尋證據（預期 0 筆的項目）
for pat in townie capy "'peg'" dish_braised_pork_rice dish_tomato_soup dish_stir_fried_greens \
  ware_ricebowl ware_soupbowl ware_rack_full item_corn item_onion item_rice_raw fx_smoke fx_steam \
  plate_rack floor_parquet; do
  printf "%s: " "$pat"; grep -rn --exclude-dir=node_modules --exclude-dir=dist --exclude-dir=.git "$pat" src/ tests/ docs/ scripts/ | wc -l
done
```

- 本次重測的 scratchpad 工具（GLB prune／decode、fonttools 子集、sharp icon 量測）留在 session scratchpad，不在 repo；若要正式實作，建議把 §4 的做法逐一開分支、補單元／e2e 並跑 `npm run check`。
