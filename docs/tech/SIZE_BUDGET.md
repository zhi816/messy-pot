# 建置後大小與檔案使用（DS17 更新）

> 對照基準：`mac/browser-test` **`203a6c4`**（2026-12-25；#78–#85 已合併）。本次重跑 `npm run build` 量 `dist/client` 全部檔案（排除 `.map`）的原始 bytes 與 gzip bytes；gzip 用與 `scripts/check-size.mjs:1-29` 相同的 Node `zlib.gzipSync`。舊 DS16 數字已全部換掉。
> **沒有改程式、沒有調上限、沒有刪任何檔案**；只列事實與目前找到的可能未使用項目。

## 1. 最大 25 個檔案與總量

建置產物共 **42 個檔案**（排除 .map）；全部原始 **6,079,839 bytes**、gzip **3,876,442 bytes＝3785.6 KB**。

| 排名 | 建置檔名 | 原始 bytes | gzip bytes | gzip KB |
|---:|---|---:|---:|---:|
| 1 | `assets/shops-lite-zKpxo3NP.glb` | 491,736 | 302,622 | 295.5 |
| 2 | `assets/play-BYFEX47V.js` | 1,017,964 | 290,370 | 283.6 |
| 3 | `assets/chef-DUjKP_9a.glb` | 323,204 | 206,451 | 201.6 |
| 4 | `assets/dolls-lite-khuIJFwF.glb` | 347,904 | 182,580 | 178.3 |
| 5 | `assets/name-9-DrSkEcnJ.woff2` | 181,824 | 181,902 | 177.6 |
| 6 | `assets/foods-lite-BSMS58Ei.glb` | 249,264 | 175,018 | 170.9 |
| 7 | `assets/name-6-BhWbY2q9.woff2` | 171,172 | 171,245 | 167.2 |
| 8 | `assets/name-8-CCdDw8jo.woff2` | 159,680 | 159,748 | 156.0 |
| 9 | `assets/ui-700-CPaXFRBO.woff2` | 158,928 | 158,996 | 155.3 |
| 10 | `assets/name-4-C1ctVdpz.woff2` | 152,448 | 152,516 | 148.9 |
| 11 | `assets/name-7-BCW4eheY.woff2` | 150,112 | 150,180 | 146.7 |
| 12 | `assets/ui-900-CCFxMgTi.woff2` | 148,808 | 148,876 | 145.4 |
| 13 | `assets/name-5-C_-uMJxt.woff2` | 145,128 | 145,191 | 141.8 |
| 14 | `assets/4-6-lite-CQ87Pz9v.glb` | 260,936 | 144,154 | 140.8 |
| 15 | `assets/4-5-lite-CyFcda_E.glb` | 252,116 | 143,745 | 140.4 |
| 16 | `assets/name-2-s5Pp-EuQ.woff2` | 139,000 | 139,063 | 135.8 |
| 17 | `assets/name-1-BB7m_MYA.woff2` | 128,868 | 128,926 | 125.9 |
| 18 | `assets/name-3-KONZ1IzF.woff2` | 128,072 | 128,130 | 125.1 |
| 19 | `assets/5-5-lite-AiLHT1LH.glb` | 197,940 | 115,219 | 112.5 |
| 20 | `assets/name-0-Da5LJzfK.woff2` | 107,180 | 107,233 | 104.7 |
| 21 | `assets/1-5-lite-FjX9ZD1h.glb` | 177,580 | 87,414 | 85.4 |
| 22 | `assets/1-6-lite-DedahaXQ.glb` | 167,824 | 84,726 | 82.7 |
| 23 | `assets/kitchen-kit-lite-CypHrOJd.glb` | 147,176 | 80,833 | 78.9 |
| 24 | `assets/3-6-lite-yezUKo6L.glb` | 118,524 | 69,488 | 67.9 |
| 25 | `assets/guests-lite-CMRhCChL.glb` | 159,820 | 64,322 | 62.8 |
| | **前 25 檔小計** | **5,683,208** | **3,718,948** | **3631.8** |
| | **全部 42 檔合計** | **6,079,839** | **3,876,442** | **3785.6** |

- 上限 **5120.0 KB（5,120 KB）**；目前 **3785.6 KB**，**距離上限還剩 1334.4 KB**（1,366,438 bytes）。
- 3 MB 目標（3072.0 KB）：目前 **超過 713.6 KB**（check-size 的既有 warning）。
- 第 26–42 名（不在上表 25 內）：`assets/dining-lite-D-P7hYZL.glb` 38.1 KB、`assets/items-Cm1x73k8.glb` 36.9 KB、`assets/tools-D3KAHw6-.glb` 26.3 KB、`assets/tables-lite-D-fsp3Qo.glb` 12.0 KB、`assets/theme-B7ReYQRM.js` 11.7 KB、`assets/play-dY45inlb.css` 8.8 KB、`assets/5-5-CDWCP9tg.js` 2.7 KB、`licenses.txt` 2.5 KB、`assets/1-6-C1HzMqdm.js` 2.4 KB、`assets/1-5-B5qGvuuf.js` 2.3 KB、`assets/3-6-qoEz9JGh.js` 2.3 KB、`assets/4-5-OOAnMrcU.js` 2.2 KB、`assets/4-6-Bp7hKHt2.js` 2.2 KB、`assets/tables-pACHF16n.js` 1.5 KB、`assets/netsim-DVNqizmT.js` 0.8 KB、`index.html` 0.5 KB、`play.html` 0.5 KB。

## 2. 每個 `.glb` 的程式使用位置

來源檔在 `assets/glb/`，`dist` 檔名是 Vite 加上 hash 後的檔名；最新建置有 **16 個 `.glb`**，全部有對應建置檔，沒有找不到的 `.glb`。

| 原始檔 | dist 檔 | 原始 bytes | gzip bytes | 程式使用位置（檔案:行號） |
|---|---|---:|---:|---|
| `assets/glb/characters/chef.glb` | `assets/chef-DUjKP_9a.glb` | 323,204 | 206,451 | src/client/play/scene/assets.ts:12（import）、src/client/play/scene/assets.ts:88（loadKit 陣列）；所有關卡 src/client/play/scene/director.ts:146 呼叫 loadKit() |
| `assets/glb/ingredients/foods-lite.glb` | `assets/foods-lite-BSMS58Ei.glb` | 249,264 | 175,018 | src/client/play/scene/assets.ts:14（import）、src/client/play/scene/assets.ts:88；所有關卡 src/client/play/scene/director.ts:146 |
| `assets/glb/ingredients/items.glb` | `assets/items-Cm1x73k8.glb` | 82,028 | 37,828 | src/client/play/scene/assets.ts:15（import）、src/client/play/scene/assets.ts:88；所有關卡 src/client/play/scene/director.ts:146 |
| `assets/glb/kitchen/kitchen-kit-lite.glb` | `assets/kitchen-kit-lite-CypHrOJd.glb` | 147,176 | 80,833 | src/client/play/scene/assets.ts:16（import）；src/client/play/scene/assets.ts:88；所有關卡 src/client/play/scene/director.ts:146（W47 #78 已合併） |
| `assets/glb/characters/dolls-lite.glb` | `assets/dolls-lite-khuIJFwF.glb` | 347,904 | 182,580 | src/client/play/scene/theme.ts:2（import）、src/client/play/scene/theme.ts:75（loadShared）；src/client/play/scene/theme.ts:130-157；src/client/play/scene/director.ts:263-266；進 SHOP_LEVELS 關卡（7 關）才下載 |
| `assets/glb/dining/dining-lite.glb` | `assets/dining-lite-D-P7hYZL.glb` | 77,204 | 39,043 | src/client/play/scene/theme.ts:4（import）、src/client/play/scene/theme.ts:75（loadShared）；src/client/play/scene/theme.ts:130-157；進 SHOP_LEVELS（7 關）才下載 |
| `assets/glb/guests/guests-lite.glb` | `assets/guests-lite-CMRhCChL.glb` | 159,820 | 64,322 | src/client/play/scene/theme.ts:6（import）、src/client/play/scene/theme.ts:75（loadShared）；src/client/play/scene/theme.ts:130-157；進 SHOP_LEVELS（7 關）才下載 |
| `assets/glb/shops/shops-lite.glb` | `assets/shops-lite-zKpxo3NP.glb` | 491,736 | 302,622 | src/client/play/scene/theme.ts:14（import）、src/client/play/scene/theme.ts:88（loadSingleShop）；src/client/play/scene/theme.ts:134；目前只有 4-1 走 shops-lite＋tools（src/client/play/model/view.ts:133）；內含五間店見 §3 |
| `assets/glb/shops/tools.glb` | `assets/tools-D3KAHw6-.glb` | 53,672 | 26,971 | src/client/play/scene/theme.ts:16（import）、src/client/play/scene/theme.ts:88（loadSingleShop）；src/client/play/scene/theme.ts:134；只有 4-1 |
| `assets/glb/shops/tables-lite.glb` | `assets/tables-lite-D-fsp3Qo.glb` | 20,388 | 12,264 | src/client/play/scene/theme.ts:15（import）、src/client/play/scene/theme.ts:98-110（loadTables）＋src/client/play/scene/theme.ts:103 動態 tables.json；src/client/play/scene/theme.ts:146；六個雙畫面關卡（1-5/1-6/3-6/4-5/4-6/5-5）才會下載（PR #78 併入） |
| `assets/glb/shops/1-5-lite.glb` | `assets/1-5-lite-FjX9ZD1h.glb` | 177,580 | 87,414 | src/client/play/scene/theme.ts:7（import）、src/client/play/scene/theme.ts:42（JSON 動態 import）、src/client/play/scene/theme.ts:112-127（loadTwoScreenShop，只載該 id）、src/client/play/scene/theme.ts:147；只進 1-5 才下載 |
| `assets/glb/shops/1-6-lite.glb` | `assets/1-6-lite-DedahaXQ.glb` | 167,824 | 84,726 | src/client/play/scene/theme.ts:8（import）、src/client/play/scene/theme.ts:46（JSON 動態 import）、src/client/play/scene/theme.ts:112-127（loadTwoScreenShop，只載該 id）、src/client/play/scene/theme.ts:147；只進 1-6 才下載 |
| `assets/glb/shops/3-6-lite.glb` | `assets/3-6-lite-yezUKo6L.glb` | 118,524 | 69,488 | src/client/play/scene/theme.ts:9（import）、src/client/play/scene/theme.ts:50（JSON 動態 import）、src/client/play/scene/theme.ts:112-127（loadTwoScreenShop，只載該 id）、src/client/play/scene/theme.ts:147；只進 3-6 才下載 |
| `assets/glb/shops/4-5-lite.glb` | `assets/4-5-lite-CyFcda_E.glb` | 252,116 | 143,745 | src/client/play/scene/theme.ts:10（import）、src/client/play/scene/theme.ts:54（JSON 動態 import）、src/client/play/scene/theme.ts:112-127（loadTwoScreenShop，只載該 id）、src/client/play/scene/theme.ts:147；只進 4-5 才下載 |
| `assets/glb/shops/4-6-lite.glb` | `assets/4-6-lite-CQ87Pz9v.glb` | 260,936 | 144,154 | src/client/play/scene/theme.ts:11（import）、src/client/play/scene/theme.ts:58（JSON 動態 import）、src/client/play/scene/theme.ts:112-127（loadTwoScreenShop，只載該 id）、src/client/play/scene/theme.ts:147；只進 4-6 才下載 |
| `assets/glb/shops/5-5-lite.glb` | `assets/5-5-lite-AiLHT1LH.glb` | 197,940 | 115,219 | src/client/play/scene/theme.ts:12（import）、src/client/play/scene/theme.ts:62（JSON 動態 import）、src/client/play/scene/theme.ts:112-127（loadTwoScreenShop，只載該 id）、src/client/play/scene/theme.ts:147；只進 5-5 才下載 |

- 共用 4 檔由 `src/client/play/scene/assets.ts:12-17,84-101` 的 `loadKit()` 在每關前載入（`src/client/play/scene/director.ts:146`）；`foods.json`、`manifest.json` 內嵌 play JS。
- 店面相關只在 `SHOP_LEVELS`（`src/client/play/model/view.ts:133`：`4-1` 與 `1-5`、`1-6`、`3-6`、`4-5`、`4-6`、`5-5`，共 7 關）由 `src/client/play/scene/director.ts:263-266` 動態載入 `theme.ts`；4-1 走舊 `shops-lite`＋`tools`，六個雙畫面關各走自己的 `<id>-lite.glb`＋`tables-lite.glb`。
- 沒有找到「沒有任何程式 import 的 `.glb`」；`assets/glb/manifest.json:2180` 的 `kitchen/kitchen-sample.glb` 名稱仍只是名稱（沒有檔、沒有 import，不是建置檔）。

## 3. `shops-lite.glb` 五間店的佔比

`dist/client/assets/shops-lite-zKpxo3NP.glb` 檔案 **491,736 bytes**（JSON 19,304 bytes、BIN 472,404 bytes、其餘標頭／padding 8 bytes）；壓縮 bufferViews 合計 472,396 bytes，BIN 其餘 8 bytes 對齊 padding。五間店共用 4 個 meshopt bufferView；以下每店未壓縮 bytes 是精確 accessor bytes（照 byteStride），壓縮 bytes 依各 bufferView 比例**估算（推測）**，因為壓縮 stream 不能直接切單店。

| 店 | meshes | 未壓縮 accessor bytes | 估算壓縮 bytes | 佔壓縮幾何 | 佔整個檔案 | 目前有用到？ |
|---|---:|---:|---:|---:|---:|---|
| 4-1 | 5 | 342,954 | 101,200 | 21.4% | 20.6% | **有**（4-1） |
| 4-2 | 5 | 386,610 | 114,175 | 24.2% | 23.2% | 否（目前 4-2/4-3/5-1/5-2 未接；W59 等拆分） |
| 4-3 | 5 | 271,674 | 79,457 | 16.8% | 16.2% | 否（目前 4-2/4-3/5-1/5-2 未接；W59 等拆分） |
| 5-1 | 5 | 282,088 | 82,485 | 17.5% | 16.8% | 否（目前 4-2/4-3/5-1/5-2 未接；W59 等拆分） |
| 5-2 | 5 | 324,796 | 95,079 | 20.1% | 19.3% | 否（目前 4-2/4-3/5-1/5-2 未接；W59 等拆分） |
| **合計** | 25 | **1,608,122** | **472,396** | **100%** | **96.1%** | 只有 4-1 |

- 目前只有 4-1 使用 `shops-lite.glb`（`src/client/play/model/view.ts:133` 把 4-2/4-3/5-1/5-2 留給舊店；W47 #78 新增的六個雙畫面店各自用自己的 `<id>-lite.glb`，不是這份檔案）。4-2、4-3、5-1、5-2 仍在同檔一起下載，估算未用壓縮幾何約 **371,196 bytes（78.6% 壓縮幾何；75.5% 整個檔案）**（推測）。
- JSON＋標頭 19,332 bytes 未分配到單店。

## 4. 每個字型檔的使用位置

`src/client/play/theme.css:5` `@import "./fonts/fonts.css"`；`src/client/play/theme.css:55-56` 與 `src/client/play/styles.css:5,10` 使用 `Goround UI`、`Goround Name`；12 個 `.woff2` 都在 `fonts.css` 有 `@font-face`，全部有建置檔，沒有找不到的字型。`woff2` 本身已壓縮，gzip 比原始多約 68 bytes（照實）。

| 字型檔 | dist 檔 | 原始 bytes | gzip bytes | `fonts.css` 行 | 使用方式 |
|---|---|---:|---:|---:|---|
| `src/client/play/fonts/ui-700.woff2` | `assets/ui-700-CPaXFRBO.woff2` | 158,928 | 158,996 | 6 | `src/client/play/theme.css:55-56` 第一個字族（介面必用） |
| `src/client/play/fonts/ui-900.woff2` | `assets/ui-900-CCFxMgTi.woff2` | 148,808 | 148,876 | 12 | `src/client/play/theme.css:55-56` 第一個字族（介面必用） |
| `src/client/play/fonts/name-0.woff2` | `assets/name-0-Da5LJzfK.woff2` | 107,180 | 107,233 | 18 | `src/client/play/theme.css:55-56` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-1.woff2` | `assets/name-1-BB7m_MYA.woff2` | 128,868 | 128,926 | 25 | `src/client/play/theme.css:55-56` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-2.woff2` | `assets/name-2-s5Pp-EuQ.woff2` | 139,000 | 139,063 | 32 | `src/client/play/theme.css:55-56` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-3.woff2` | `assets/name-3-KONZ1IzF.woff2` | 128,072 | 128,130 | 39 | `src/client/play/theme.css:55-56` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-4.woff2` | `assets/name-4-C1ctVdpz.woff2` | 152,448 | 152,516 | 46 | `src/client/play/theme.css:55-56` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-5.woff2` | `assets/name-5-C_-uMJxt.woff2` | 145,128 | 145,191 | 53 | `src/client/play/theme.css:55-56` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-6.woff2` | `assets/name-6-BhWbY2q9.woff2` | 171,172 | 171,245 | 60 | `src/client/play/theme.css:55-56` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-7.woff2` | `assets/name-7-BCW4eheY.woff2` | 150,112 | 150,180 | 67 | `src/client/play/theme.css:55-56` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-8.woff2` | `assets/name-8-CCdDw8jo.woff2` | 159,680 | 159,748 | 74 | `src/client/play/theme.css:55-56` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-9.woff2` | `assets/name-9-DrSkEcnJ.woff2` | 181,824 | 181,902 | 81 | `src/client/play/theme.css:55-56` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |

- `scripts/font-subset.sh:19-20` 產生 `ui-700/ui-900`；`:40-50` 產生 `name-0..9`；`scripts/font-chars.mjs:5`、`tests/unit/font.test.ts:5-7` 使用 `chars.txt`（非執行時檔）。

## 5. 聲音的使用位置（沒有聲音檔）

**`dist/client` 沒有任何音訊檔**；所有聲音在 `src/client/audio/` 用 Web Audio 即時合成，包含在 `play-*.js`。`src/client/audio/sfx.ts:15-226` 定義 52 個 SFX；沒有可列為「找不到的檔案」的聲音檔。

| 聲音種類 | 定義位置 | 使用／接線位置 |
|---|---|---|
| 52 個短音效（SFX） | `src/client/audio/sfx.ts:15-226`、`:306-343`、`:366-369` | `src/client/play/scene/director.ts:408-411`；`src/client/play/store.ts:177-178`、`src/client/play/scene/director.ts:362,548-559`、`src/client/play/ui/intro.tsx:208`、`src/client/play/ui/result.tsx:33,43`、`src/client/play/ui/lobby.tsx:56,121,143,237,309`、`src/client/play/ui/look.tsx:71`、`src/client/play/ui/parts.tsx:71`、`src/client/play/ui/sound.tsx:28` |
| 5 條環境床＋切菜連拍 | `src/client/audio/index.ts:197-235` | `src/client/play/scene/director.ts:530-546` |
| 2 首背景音樂（KITCHEN／LOBBY） | `src/client/audio/song.ts:40,163`；`src/client/audio/index.ts:238-285` | `src/client/play/store.ts:99-100,255`；`src/client/audio/index.ts:253,255,266,268` |
| 客人快離開／離場關門／腳步／進房／離房／準備 | `src/client/audio/cues.ts:47-239,247-293` | `src/client/play/scene/director.ts:548-559`、`src/client/play/store.ts:173-178` |
| 進門門聲與說話聲閘道 | `src/client/audio/gate.ts:48-113` | `src/client/audio/index.ts:121-126`；`src/client/play/scene/director.ts:408-411` |
| 合成基礎 | `src/client/audio/voices.ts:17,46,74,96,103,108` | `src/client/audio/sfx.ts:5`、`src/client/audio/song.ts:1-5` |

- 逐事件對照表在 `docs/design/SOUND_LIST.md`（DS9 更新到 `aae4abd`；本次只確認音訊檔與程式定義／接線）。

## 6. 每一關「第一次下載＋這一關」摘要

算法與明細見 [DOWNLOAD_SIZE.md](DOWNLOAD_SIZE.md)：第一次下載 = play JS／CSS／一份 HTML＋共用 4 GLB＋ui-700／ui-900；加上該關專屬下載（含 theme chunk、共用主題 GLB、該關店面 GLB／JSON chunk、tables-lite／tables chunk），**不含 name-0..name-9**（依字元）。

| 排名 | 關卡 | 第一次下載＋這一關（原始／gzip bytes） | gzip KB | 超過 2,000 KB？ |
|---:|---|---:|---:|---|
| 1 | 4-1 | 3,342,741／1,735,395 | 1694.7 | 否 |
| 2 | 4-6 | 3,092,121／1,566,045 | 1529.3 | 否 |
| 3 | 4-5 | 3,083,217／1,565,640 | 1528.9 | 否 |
| 4 | 5-5 | 3,031,149／1,537,538 | 1501.5 | 否 |
| 5 | 1-5 | 3,010,210／1,509,395 | 1474.0 | 否 |

- 全部 30 關中最大是 **4-1 1694.7 KB**；其餘 29 關第一次下載相同（23 關非店面）或加該關店面下載。**沒有任何一關超過 2,000 KB**（以 gzip bytes 1 KB=1024 計）。
- 若把 10 個 name 字型全算，會再加 1,464,134 gzip bytes（最壞情況；不在本表主算法）。

## 7. 可能沒有人用的檔案（不刪，只列）

| 檔案或內容 | 大小（gzip） | 為什麼可能沒有人用／實際狀況 | 出處 |
|---|---:|---|---|
| `dist/client/licenses.txt`（原始 `public/licenses.txt`） | 2,586 bytes | 程式／HTML／wrangler 沒有連結到 licenses 的文字；授權全文可能只給人工查閱。**沒有刪** | `public/licenses.txt:1-208` |
| `dist/client/play.html` | 518 bytes | 與 `index.html` 相同（各 1,042 raw bytes）；`vite.config.ts:15-38` build 時把 play.html 複製成 index.html；沒有頁面直接連 play.html（可能重複檔）。**沒有刪** | `vite.config.ts:15-38`、`wrangler.jsonc:6-11` |
| `shops-lite.glb` 的 4-2／4-3／5-1／5-2 | 約 371,196 bytes（78.6% 壓縮幾何，估算） | 只有 4-1 用 shops-lite；四個店面仍在同檔一起下載（W59 等拆分）。**沒有刪** | `src/client/play/model/view.ts:133`、`src/client/play/scene/theme.ts:85-96,134`、`shops.json`；§3 |
| `assets/glb/manifest.json` 的 `kitchen/kitchen-sample.glb` 名稱 | — | `assets/glb/manifest.json:2180` 有名稱但工作樹沒有此檔／沒有 import；不是建置檔。**沒有刪** | `assets/glb/manifest.json:2180` |
| `src/client/play/fonts/chars.txt`、`OFL.txt` | 不在 dist | 非執行時下載檔：chars.txt 只給 font-chars/font.test/font-subset；OFL 為授權 | `scripts/font-chars.mjs:5`、`tests/unit/font.test.ts:5-7`、`scripts/font-subset.sh:13,19-20,52` |

其它建置檔都有用到：`play-*.js`／`play-*.css`（play.html/index.html:15-16）、`theme-*.js`（7 個 SHOP_LEVELS 動態 import，`src/client/play/scene/director.ts:265-266`）、六個 `<id>-*.js`（只對應那一關的 JSON 動態 import，`src/client/play/scene/theme.ts:42,46,50,54,58,62`）、`tables-*.js`（`src/client/play/scene/theme.ts:103`）、`netsim-*.js`（`src/client/net/lazy-sim.ts:11` 需要時）、12 個 `.woff2`（fonts.css）、16 個 `.glb`（§2）。

## 8. 沒有把握／未驗證

- `shops-lite.glb` 的每店壓縮 bytes 是估算（推測）；未壓縮 accessor bytes 精確（照 byteStride）。
- 沒有量 Cloudflare 實際部署的 Brotli／CDN；數字是 `scripts/check-size.mjs` 的 gzip 口徑。
- 沒有逐頁面錄 network 驗證條件載入（theme／shop JSON／tables 只在進對應關卡下載；name 字型依字元）；程式與建置檔對應已列在 §§2,4,5。
