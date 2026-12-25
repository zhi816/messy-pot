# 建置後大小與檔案使用（DS16）

> 對照基準：`mac/browser-test` `ba59eef`（2026-12-25）。先跑 `npm run build`，再量 `dist/client` 全部檔案（排除 `.map`）的原始 bytes 與 gzip bytes；gzip 用與 `scripts/check-size.mjs:1-24` 相同的 Node `zlib.gzipSync`。
> **沒有改程式、沒有調上限、沒有刪任何檔案**；這份只列事實與目前找到的可能未使用項目。

## 1. 最大 25 個檔案與總量

建置產物共 **28 個檔案**（排除 .map）；全部原始 **4,877,245 bytes**、gzip **3,233,849 bytes＝3158.1 KB**。

| 排名 | 建置檔名 | 原始 bytes | gzip bytes | gzip KB |
|---:|---|---:|---:|---:|
| 1 | `assets/shops-lite-zKpxo3NP.glb` | 491,736 | 302,622 | 295.5 |
| 2 | `assets/play-bL401gpc.js` | 1,002,115 | 285,105 | 278.4 |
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
| 14 | `assets/name-2-s5Pp-EuQ.woff2` | 139,000 | 139,063 | 135.8 |
| 15 | `assets/name-1-BB7m_MYA.woff2` | 128,868 | 128,926 | 125.9 |
| 16 | `assets/name-3-KONZ1IzF.woff2` | 128,072 | 128,130 | 125.1 |
| 17 | `assets/kitchen-kit-ltpvvcG2.glb` | 223,396 | 117,096 | 114.4 |
| 18 | `assets/name-0-Da5LJzfK.woff2` | 107,180 | 107,233 | 104.7 |
| 19 | `assets/guests-lite-CMRhCChL.glb` | 159,820 | 64,322 | 62.8 |
| 20 | `assets/dining-lite-D-P7hYZL.glb` | 77,204 | 39,043 | 38.1 |
| 21 | `assets/items-Cm1x73k8.glb` | 82,028 | 37,828 | 36.9 |
| 22 | `assets/tools-D3KAHw6-.glb` | 53,672 | 26,971 | 26.3 |
| 23 | `assets/theme-qpRspJ_j.js` | 44,460 | 11,411 | 11.1 |
| 24 | `assets/play-dY45inlb.css` | 38,041 | 9,003 | 8.8 |
| 25 | `licenses.txt` | 9,700 | 2,586 | 2.5 |
| | **前 25 檔小計** | **4,873,764** | **3,232,042** | **3156.3** |
| | **全部 28 檔合計** | **4,877,245** | **3,233,849** | **3158.1** |

- 上限 **5120.0 KB（5,120 KB）**；目前 **3158.1 KB**，**距離上限還剩 1961.9 KB**（2,009,031 bytes）。
- 3 MB 目標（3,072 KB）：目前 **超過 86.1 KB**（check-size 的既有 warning 會顯示）。
- 第 26–28 名（不在上表 25 內）：`assets/netsim-IFNGkhk_.js` 0.8 KB gzip、`index.html` 0.5 KB gzip、`play.html` 0.5 KB gzip。

## 2. 每個 `.glb` 的程式使用位置

來源檔在 `assets/glb/`，`dist` 檔名是 Vite 加上 hash 後的檔名；所有 9 個原始 `.glb` 都對得到 1 個建置檔，沒有找不到的 `.glb`。

| 原始檔 | dist 檔 | 原始 bytes | gzip bytes | 程式使用位置（檔案:行號） |
|---|---|---:|---:|---|
| `assets/glb/characters/chef.glb` | `assets/chef-DUjKP_9a.glb` | 323,204 | 206,451 | `src/client/play/scene/assets.ts:12`（import）、`:88`（`loadKit` 陣列）；所有關卡 `src/client/play/scene/director.ts:146` 呼叫 `loadKit()` |
| `assets/glb/dining/dining-lite.glb` | `assets/dining-lite-D-P7hYZL.glb` | 77,204 | 39,043 | `src/client/play/scene/theme.ts:4`（import）、`:24,29`；`src/client/play/scene/theme.ts:38-48`；`src/client/play/scene/director.ts:262-265`；`src/client/play/model/view.ts:133` 目前只有 `4-1` |
| `assets/glb/characters/dolls-lite.glb` | `assets/dolls-lite-khuIJFwF.glb` | 347,904 | 182,580 | `src/client/play/scene/theme.ts:2`（import）、`:24,29`（五檔一起下載）；`src/client/play/scene/theme.ts:38-48` 使用；`src/client/play/scene/director.ts:262-265` 只在 `SHOP_LEVELS`；`src/client/play/model/view.ts:133` 目前只有 `4-1` |
| `assets/glb/ingredients/foods-lite.glb` | `assets/foods-lite-BSMS58Ei.glb` | 249,264 | 175,018 | `src/client/play/scene/assets.ts:14`（import）、`:88`（`loadKit` 陣列）；所有關卡 `src/client/play/scene/director.ts:146` |
| `assets/glb/guests/guests-lite.glb` | `assets/guests-lite-CMRhCChL.glb` | 159,820 | 64,322 | `src/client/play/scene/theme.ts:6`（import）、`:24,29`；`src/client/play/scene/theme.ts:38-48`；`src/client/play/scene/director.ts:262-265`；`src/client/play/model/view.ts:133` 目前只有 `4-1` |
| `assets/glb/ingredients/items.glb` | `assets/items-Cm1x73k8.glb` | 82,028 | 37,828 | `src/client/play/scene/assets.ts:15`（import）、`:88`（`loadKit` 陣列）；所有關卡 `src/client/play/scene/director.ts:146` |
| `assets/glb/kitchen/kitchen-kit.glb` | `assets/kitchen-kit-ltpvvcG2.glb` | 223,396 | 117,096 | `src/client/play/scene/assets.ts:16`（import）、`:88`（`loadKit` 陣列）；所有關卡 `src/client/play/scene/director.ts:146` |
| `assets/glb/shops/shops-lite.glb` | `assets/shops-lite-zKpxo3NP.glb` | 491,736 | 302,622 | `src/client/play/scene/theme.ts:8`（import）、`:24,29`；`src/client/play/scene/theme.ts:38-48`；`src/client/play/scene/director.ts:262-265`；`src/client/play/model/view.ts:133` 目前只有 `4-1`；檔案內含五間店，見下方拆分 |
| `assets/glb/shops/tools.glb` | `assets/tools-D3KAHw6-.glb` | 53,672 | 26,971 | `src/client/play/scene/theme.ts:9`（import）、`:24,29`；`src/client/play/scene/theme.ts:38-48`；`src/client/play/scene/director.ts:262-265`；`src/client/play/model/view.ts:133` 目前只有 `4-1` |

- `src/client/play/scene/assets.ts:12-17,84-101`：`chef.glb`、`foods-lite.glb`、`items.glb`、`kitchen-kit.glb` 這 4 個由 `loadKit()` 在每一關載入；`foods.json`、`manifest.json` 也由 `src/client/play/scene/assets.ts:13,17` 引入（內嵌 play JS，不是獨立檔案）。
- `src/client/play/scene/theme.ts:2-10,24-29,38-48`：`dolls-lite.glb`、`dining-lite.glb`、`guests-lite.glb`、`shops-lite.glb`、`tools.glb` 只在 `SHOP_LEVELS`（`src/client/play/model/view.ts:133`，目前只有 `4-1`）由 `src/client/play/scene/director.ts:262-265` 動態載入；五檔一起下載。
- 沒有找到「沒有任何程式 import 的 `.glb`」；`assets/glb/manifest.json:2180` 有 `kitchen/kitchen-sample.glb` 的名稱，但工作樹沒有這個檔、也沒有程式載入（不是建置檔）。

## 3. `shops-lite.glb` 五間店的佔比

`dist/client/assets/shops-lite-zKpxo3NP.glb` 檔案 **491,736 bytes**（JSON 19,304 bytes、BIN 472,404 bytes、其餘標頭／padding 8 bytes）。五間店共用 4 個大 bufferView（壓縮 stream）；以下用每間店的 accessor 未壓縮 bytes（照 bufferView 的 byteStride 計）占各 bufferView 的比例，推算壓縮 bytes；**壓縮 stream 不能直接切到單店，所以壓縮欄是估算（推測）**。

| 店（`shops.json` 的 id） | 對應 meshes | 未壓縮 accessor bytes | 估算壓縮 bytes | 佔壓縮幾何 | 佔整個檔案 | 目前有用到？ |
|---|---:|---:|---:|---:|---:|---|
| 4-1 | 5 | 342,954 | 101,200 | 21.4% | 20.6% | **有**（`4-1`） |
| 4-2 | 5 | 386,610 | 114,175 | 24.2% | 23.2% | 否（目前 `SHOP_LEVELS` 只有 `4-1`） |
| 4-3 | 5 | 271,674 | 79,457 | 16.8% | 16.2% | 否（目前 `SHOP_LEVELS` 只有 `4-1`） |
| 5-1 | 5 | 282,088 | 82,485 | 17.5% | 16.8% | 否（目前 `SHOP_LEVELS` 只有 `4-1`） |
| 5-2 | 5 | 324,796 | 95,079 | 20.1% | 19.3% | 否（目前 `SHOP_LEVELS` 只有 `4-1`） |
| **合計** | 25 | **1,608,122** | **472,396** | **100%** | **96.1%** | 只有 4-1 |

- 目前只有 4-1 使用（`src/client/play/model/view.ts:133` 的 `SHOP_LEVELS = new Set(['4-1'])`；`src/client/play/scene/director.ts:262-265` 只為它載入 `theme.ts`）；4-2、4-3、5-1、5-2 四間店仍會跟 `shops-lite.glb` 一起下載，估算未被使用的壓縮幾何約 **371,196 bytes（78.6% 壓縮幾何；75.5% 整個檔案）**。
- 壓縮 bufferViews 合計 472,396 bytes（BIN 472,404 bytes，其餘 8 bytes 是對齊 padding）；JSON＋標頭 19332 bytes 未分配到單店。
- 對照 `docs/art/ASSEMBLY_4-1.md:22,67` 的「約 300 KB 還沒用到」：這裡用 bufferView 比例估算四間未用店約 362.5 KiB（推測；方法不同，數字當參考）。

## 4. 每個字型檔的使用位置

`src/client/play/theme.css:5` `@import "./fonts/fonts.css"`；`src/client/play/theme.css:55-56` 與 `src/client/play/styles.css:5,10` 的 `--font` 宣告用 `Goround UI`、`Goround Name`；以下 12 個 `.woff2` 都在 `fonts.css` 有 `@font-face`，全部有建置檔，沒有找不到的字型檔。`woff2` 本身已壓縮，gzip 會比原始多約 68 bytes（表照實）。

| 字型檔 | dist 檔 | 原始 bytes | gzip bytes | `fonts.css` 引用行 | 使用方式 |
|---|---|---:|---:|---:|---|
| `src/client/play/fonts/ui-700.woff2` | `assets/ui-700-CPaXFRBO.woff2` | 158,928 | 158,996 | 6 | `src/client/play/theme.css:55-56` `--font` 第一個字族（介面必用；兩個字重） |
| `src/client/play/fonts/ui-900.woff2` | `assets/ui-900-CCFxMgTi.woff2` | 148,808 | 148,876 | 12 | `src/client/play/theme.css:55-56` `--font` 第一個字族（介面必用；兩個字重） |
| `src/client/play/fonts/name-0.woff2` | `assets/name-0-Da5LJzfK.woff2` | 107,180 | 107,233 | 18 | `src/client/play/theme.css:55-56` `--font` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-1.woff2` | `assets/name-1-BB7m_MYA.woff2` | 128,868 | 128,926 | 25 | `src/client/play/theme.css:55-56` `--font` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-2.woff2` | `assets/name-2-s5Pp-EuQ.woff2` | 139,000 | 139,063 | 32 | `src/client/play/theme.css:55-56` `--font` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-3.woff2` | `assets/name-3-KONZ1IzF.woff2` | 128,072 | 128,130 | 39 | `src/client/play/theme.css:55-56` `--font` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-4.woff2` | `assets/name-4-C1ctVdpz.woff2` | 152,448 | 152,516 | 46 | `src/client/play/theme.css:55-56` `--font` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-5.woff2` | `assets/name-5-C_-uMJxt.woff2` | 145,128 | 145,191 | 53 | `src/client/play/theme.css:55-56` `--font` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-6.woff2` | `assets/name-6-BhWbY2q9.woff2` | 171,172 | 171,245 | 60 | `src/client/play/theme.css:55-56` `--font` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-7.woff2` | `assets/name-7-BCW4eheY.woff2` | 150,112 | 150,180 | 67 | `src/client/play/theme.css:55-56` `--font` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-8.woff2` | `assets/name-8-CCdDw8jo.woff2` | 159,680 | 159,748 | 74 | `src/client/play/theme.css:55-56` `--font` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |
| `src/client/play/fonts/name-9.woff2` | `assets/name-9-DrSkEcnJ.woff2` | 181,824 | 181,902 | 81 | `src/client/play/theme.css:55-56` `--font` 第二個字族（玩家名字；依 `unicode-range` 有字才下載，`scripts/font-subset.sh:22-23,44-47`） |

- `scripts/font-subset.sh:19-20` 產生 `ui-700/ui-900`（介面字）；`:40-50` 產生 `name-0..name-9`（常用字分段）；`scripts/font-chars.mjs:5` 和 `tests/unit/font.test.ts:5-7` 用 `src/client/play/fonts/chars.txt`（不是執行時下載的檔）。

## 5. 聲音的使用位置（沒有聲音檔）

**`dist/client` 沒有任何音訊檔**；所有聲音都在 `src/client/audio/` 用 Web Audio 即時合成，已包含在 `play-*.js`。`src/client/audio/sfx.ts:15-226` 定義 **52** 個 SFX，`:235` 的 `SFX_NAMES` 列出；沒有可列為「找不到的檔案」的聲音檔。

| 聲音種類 | 定義位置 | 使用／接線位置（檔案:行號） |
|---|---|---|
| 52 個短音效（SFX） | `src/client/audio/sfx.ts:15-226`、`:306-343`（`sfxFor` 事件→音效）、`:366-369`（音量） | `src/client/play/scene/director.ts:408-411`（遊戲事件）；`src/client/play/store.ts:177-178`、`src/client/play/scene/director.ts:362,548-559`、`src/client/play/ui/intro.tsx:208`、`src/client/play/ui/result.tsx:33,43`、`src/client/play/ui/lobby.tsx:56,121,143,237,309`、`src/client/play/ui/look.tsx:71`、`src/client/play/ui/parts.tsx:71`、`src/client/play/ui/sound.tsx:28`（UI／提示音） |
| 5 條持續環境床＋切菜連拍 | `src/client/audio/index.ts:197-235`（`createLoops`）；`:221-225,230-234` | `src/client/play/scene/director.ts:530-546`（每畫格算 chopping/washing/pan/oven/fryer/fire） |
| 2 首背景音樂（`KITCHEN`／`LOBBY`） | `src/client/audio/song.ts:40,163`；`src/client/audio/index.ts:238-285`（`createPlayer`） | `src/client/play/store.ts:99-100`（大廳／廚房）、`:255`（`rush` 加速）；`src/client/audio/index.ts:253,255,266,268` |
| 客人快離開／離場關門／腳步／進房／離房／準備 | `src/client/audio/cues.ts:47-239`（`KitchenCueTracker`）、`:247-293`（`RoomAudioTracker`） | `src/client/play/scene/director.ts:548-559`、`src/client/play/store.ts:173-178` |
| 進門門聲與說話聲閘道 | `src/client/audio/gate.ts:48-113`（`EntranceAudioGate`） | `src/client/audio/index.ts:121-126`；`src/client/play/scene/director.ts:408-411` |
| 合成基礎（tone/noise/mallet/pluck/bass） | `src/client/audio/voices.ts:17,46,74,96,103,108`（`midi` 於 `:32` 被 `:97,104,109` 使用） | 被 `src/client/audio/sfx.ts:5`、`src/client/audio/song.ts:1-5` 的播放使用 |

- 逐事件「哪個事件播哪個 SFX」對照表在 `docs/design/SOUND_LIST.md`（DS9 已更新到 `aae4abd`；本次未重跑所有音效，只確認音訊檔與程式定義／接線位置）。

## 6. 可能沒有人用的檔案（不刪，只列）

| 檔案或內容 | 大小（gzip） | 為什麼可能沒有人用／實際狀況 | 出處 |
|---|---:|---|---|
| `dist/client/licenses.txt`（原始 `public/licenses.txt`） | 2,586 bytes | 程式、`play.html`、`index.html`、`wrangler.jsonc` 都找不到指向它或 `licenses` 的連結；它是授權全文，可能只給人工查閱。**沒有刪** | `public/licenses.txt:1-208`；搜尋 `src/`／`play.html`／`wrangler.jsonc` 無引用 |
| `dist/client/play.html` | 514 bytes | 與 `dist/client/index.html` 逐字相同（都是 1,042 bytes raw）；`vite.config.ts:15-38` 在 build 時把 `play.html` 複製成 `index.html`，`wrangler.jsonc:6-11` 的 SPA fallback 用 `index.html`；沒有頁面直接連到 `play.html`（可能只是建置來源／重複檔）。**沒有刪** | `vite.config.ts:15-38`、`wrangler.jsonc:6-11`、dist 兩個檔案相同 |
| `shops-lite.glb` 裡的 4-2／4-3／5-1／5-2 | 約 371,196 bytes（78.6% 壓縮幾何，估算） | 只有 4-1 在 `SHOP_LEVELS`；四個未用店面仍在同一個檔案內，4-1 會一起下載。**沒有刪** | `src/client/play/model/view.ts:133`、`src/client/play/scene/theme.ts:24-29,38-48`、`shops.json` 的 `shops`（4-1、4-2、4-3、5-1、5-2）；見 §3 |
| `assets/glb/manifest.json` 的 `kitchen/kitchen-sample.glb` 名稱 | —（不是檔案） | `assets/glb/manifest.json:2180` 有這個 key，但 `assets/glb/kitchen/` 沒有這個檔、來源沒有 import；不影響 build。**沒有刪** | `assets/glb/manifest.json:2180` |
| `src/client/play/fonts/chars.txt`、`OFL.txt` | 不在 dist | 不是執行時下載檔：`chars.txt` 只給 `scripts/font-chars.mjs`／`tests/unit/font.test.ts:5-7` 與 `scripts/font-subset.sh:13,19-20`；`OFL.txt` 是字型授權（`scripts/font-subset.sh:52` 複製）。**沒有刪** | `scripts/font-chars.mjs:5`、`tests/unit/font.test.ts:5-7`、`scripts/font-subset.sh:13,19-20,52` |

其它建置檔都有用到：`play-*.js`（`dist/client/play.html:15`／`dist/client/index.html:15`）、`play-*.css`（`dist/client/play.html:16`／`dist/client/index.html:16`）、`theme-*.js`（只有 4-1 動態 import，`src/client/play/scene/director.ts:264-265`）、`netsim-*.js`（`src/client/net/lazy-sim.ts:11` 需要模擬時才 import）、12 個 `.woff2`（`fonts.css`）、9 個 `.glb`（§2）。`name-0..name-9` 是依 `unicode-range` 有字才下載，不是沒人用；`shops-lite` 的 4 間店是實際未用幾何（§3）。

## 7. 沒有把握／未驗證

- `shops-lite.glb` 的每店壓縮 bytes 是**估算（推測）**：檔案用 4 個大 bufferView 的 meshopt 壓縮 stream，沒有依店分開；未壓縮 bytes 是精確的 accessor bytes（照 stride），壓縮比例用各店在該 bufferView 的比例推估，不代表重新壓縮每店後的實際大小。
- 沒有量 Cloudflare 實際部署的 Brotli 或快取；數字是 `scripts/check-size.mjs` 的 gzip 口徑。
- 沒有逐頁面錄 network 確認每個條件載入檔（`theme` 只在 4-1、`name` 依字元）；程式與建置檔對應已列在 §§2,4,5。
