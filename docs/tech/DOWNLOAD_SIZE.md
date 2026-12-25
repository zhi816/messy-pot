# 每關第一次進入的下載量（DS17 更新）

> 對照基準：`mac/browser-test` **`203a6c4`**（2026-12-25；#78–#85 已合併）。先跑 `npm run build`，量 `dist/client` 實際建置檔的原始 bytes 與 gzip bytes（與 `scripts/check-size.mjs:1-29` 相同 `zlib.gzipSync`）。舊 DS10 數字已全部換掉，不新舊並列。

## 1. 程式從哪裡決定下載哪些檔案

- 第一次下載（每關前、一進遊戲就下載）：`src/client/play/scene/assets.ts:12-17,84-101` 的 `loadKit()` 載入 `chef.glb`、`foods-lite.glb`、`items.glb`、`kitchen-kit-lite.glb`（4 GLB）；`foods.json`、`manifest.json` 是 static JSON 內嵌 play JS，不是獨立請求。程式與樣式為 `play-*.js`、`play-*.css` 與一份 HTML（`index.html`；`play.html` 是相同副本）；介面固定字型 `ui-700.woff2`、`ui-900.woff2`（`src/client/play/theme.css:5,55-56`、`src/client/play/fonts/fonts.css:6,12`）。
- 進關才下載：`src/client/play/model/view.ts:133` 的 `SHOP_LEVELS` 是 `4-1` 與 `1-5`、`1-6`、`3-6`、`4-5`、`4-6`、`5-5`（7 關）。`src/client/play/scene/director.ts:263-266` 只在這 7 關動態 import `theme.ts` chunk 並呼叫 `loadTheme()`。
  - `4-1` 走 `singlePlans`：`src/client/play/scene/theme.ts:14,16,85-96,134` 載入 `shops-lite.glb`、`tools.glb`；`src/client/play/scene/theme.ts:75` 的 `loadShared()` 載入 `dining-lite.glb`、`dolls-lite.glb`、`guests-lite.glb`；`src/client/play/scene/theme.ts:72-83`。
  - 六個雙畫面關走 `TWO_SCREEN_SHOPS`：`loadShared()` 載入 dining／dolls／guests；`loadTables()`（`src/client/play/scene/theme.ts:98-110`）載入 `tables-lite.glb` 與 `tables.json`（動態 import `:103`）；`loadTwoScreenShop(id)`（`src/client/play/scene/theme.ts:112-127`）只載該關的 `<id>-lite.glb` 與 `<id>.json`（動態 import `src/client/play/scene/theme.ts:42,46,50,54,58,62`）；每次只抓選中那一關，沒有一次抓六關店面檔。
  - 其餘 23 關不在 `SHOP_LEVELS`：只下載第一次下載的共用檔，沒有專屬 GLB／theme chunk。
- 字型：`src/client/play/theme.css:5` 引入 `fonts/fonts.css`；`:55-56` 與 `src/client/play/styles.css:10` 用 Goround UI／Goround Name。`ui-700`、`ui-900` 是介面固定必載；`name-0..name-9` 依 `unicode-range` 有字才下載（`scripts/font-subset.sh:22-23,44-47`）。本表主算法**不含 name 字型**（依參考與 DS17 規範），另列其總量。
- 貼圖：`src/`、`assets/` 沒有圖片檔，16 個 `.glb` 的 JSON 都是 `images=0/textures=0/materials=0`（最新建置 16 個 GLB 也都是頂點色／色票）；**貼圖 0**。
- 建置：`npm run build` 產 `dist/client` **42 個檔案**（排除 .map）；本表逐一對應建置檔與來源檔後量 gzip。`woff2` 本身已壓縮，gzip 會比原始多約 68 bytes（照實）。

## 2. 第一次下載（每關前）

| 類別 | 檔名 | 原始 bytes | gzip bytes | 來源 |
|---|---|---:|---:|---|
| 程式 JS | `assets/play-BYFEX47V.js` | 1,017,964 | 290,370 | `src/client/play/main.tsx` 建置輸出 |
| 樣式 CSS | `assets/play-dY45inlb.css` | 38,041 | 9,003 | `styles.css` 建置輸出 |
| HTML | `index.html` | 1,042 | 518 | `index.html`；`play.html` 同內容（各 1,042 raw） |
| 共用模型 | `chef.glb` | 323,204 | 206,451 | `src/client/play/scene/assets.ts:12,88` |
| 共用模型 | `foods-lite.glb` | 249,264 | 175,018 | `src/client/play/scene/assets.ts:14,88` |
| 共用模型 | `items.glb` | 82,028 | 37,828 | `src/client/play/scene/assets.ts:15,88` |
| 共用模型 | `kitchen-kit-lite.glb` | 147,176 | 80,833 | `src/client/play/scene/assets.ts:16,88` |
| 固定字型 | `ui-700.woff2` | 158,928 | 158,996 | `src/client/play/fonts/fonts.css:6` |
| 固定字型 | `ui-900.woff2` | 148,808 | 148,876 | `src/client/play/fonts/fonts.css:12` |
| **第一次下載合計** | **9 檔** | **2,166,455** | **1,107,893** | **1081.9 KB** |

## 3. 這一關專屬下載（進關才下載，各關不同）

| 類別 | 檔案 | 原始 bytes | gzip bytes | 說明 |
|---|---|---:|---:|---|
| 共用主題 dining | `assets/dining-lite-D-P7hYZL.glb` | 77,204 | 39,043 | 7 個 SHOP_LEVELS 關卡 |
| 共用主題 dolls | `assets/dolls-lite-khuIJFwF.glb` | 347,904 | 182,580 | 7 個 SHOP_LEVELS 關卡 |
| 共用主題 guests | `assets/guests-lite-CMRhCChL.glb` | 159,820 | 64,322 | 7 個 SHOP_LEVELS 關卡 |
| 桌 tables | `assets/tables-lite-D-fsp3Qo.glb` | 20,388 | 12,264 | 六個雙畫面關卡 |
| 表 JSON chunk | `assets/tables-pACHF16n.js` | 3,747 | 1,530 | `src/client/play/scene/theme.ts:103` |
| theme 程式 chunk | `assets/theme-B7ReYQRM.js` | 45,950 | 11,964 | `src/client/play/scene/director.ts:265-266`，7 個 SHOP_LEVELS 關卡 |
| 4-1 店面 | `assets/shops-lite-zKpxo3NP.glb` | 491,736 | 302,622 | 只有 4-1；`src/client/play/scene/theme.ts:14,88` |
| 4-1 道具 | `assets/tools-D3KAHw6-.glb` | 53,672 | 26,971 | 只有 4-1；`src/client/play/scene/theme.ts:16,88` |
| 1-5 店面 GLB | `assets/1-5-lite-FjX9ZD1h.glb` | 177,580 | 87,414 | `src/client/play/scene/theme.ts:7`；只進 1-5 |
| 1-6 店面 GLB | `assets/1-6-lite-DedahaXQ.glb` | 167,824 | 84,726 | `src/client/play/scene/theme.ts:8`；只進 1-6 |
| 3-6 店面 GLB | `assets/3-6-lite-yezUKo6L.glb` | 118,524 | 69,488 | `src/client/play/scene/theme.ts:9`；只進 3-6 |
| 4-5 店面 GLB | `assets/4-5-lite-CyFcda_E.glb` | 252,116 | 143,745 | `src/client/play/scene/theme.ts:10`；只進 4-5 |
| 4-6 店面 GLB | `assets/4-6-lite-CQ87Pz9v.glb` | 260,936 | 144,154 | `src/client/play/scene/theme.ts:11`；只進 4-6 |
| 5-5 店面 GLB | `assets/5-5-lite-AiLHT1LH.glb` | 197,940 | 115,219 | `src/client/play/scene/theme.ts:12`；只進 5-5 |
| 1-5 JSON chunk | `assets/1-5-B5qGvuuf.js` | 11,162 | 2,385 | `src/client/play/scene/theme.ts:42`；只進 1-5 |
| 1-6 JSON chunk | `assets/1-6-C1HzMqdm.js` | 10,015 | 2,436 | `src/client/play/scene/theme.ts:46`；只進 1-6 |
| 3-6 JSON chunk | `assets/3-6-qoEz9JGh.js` | 10,152 | 2,344 | `src/client/play/scene/theme.ts:50`；只進 3-6 |
| 4-5 JSON chunk | `assets/4-5-OOAnMrcU.js` | 9,633 | 2,299 | `src/client/play/scene/theme.ts:54`；只進 4-5 |
| 4-6 JSON chunk | `assets/4-6-Bp7hKHt2.js` | 9,717 | 2,295 | `src/client/play/scene/theme.ts:58`；只進 4-6 |
| 5-5 JSON chunk | `assets/5-5-CDWCP9tg.js` | 11,741 | 2,723 | `src/client/play/scene/theme.ts:62`；只進 5-5 |

## 4. 每一關第一次下載＋這一關（30 關全部）

固定第一次下載：2,166,455 raw／1,107,893 gzip bytes（1081.9 KB）。合計欄含「第一次下載＋該關專屬檔案」；**不含 name-0..name-9**（依字元；全部 10 檔另計 1,464,134 gzip bytes）。

| 關卡 | 第一次下載＋這一關（原始／gzip bytes） | gzip KB | 專屬下載 | 超過 2,000 KB？ |
|---|---:|---:|---|---|
| 4-1 | 3,342,741／1,735,395 | 1694.7 | theme.js、dining、dolls、guests、shops-lite、tools (6 檔) | 否 |
| 4-2 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 4-3 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 4-4 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 4-5 | 3,083,217／1,565,640 | 1528.9 | theme.js、dining、dolls、guests、tables-lite、tables-js、4-5-lite、4-5-json (8 檔) | 否 |
| 4-6 | 3,092,121／1,566,045 | 1529.3 | theme.js、dining、dolls、guests、tables-lite、tables-js、4-6-lite、4-6-json (8 檔) | 否 |
| 5-1 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 5-2 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 5-3 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 5-4 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 5-5 | 3,031,149／1,537,538 | 1501.5 | theme.js、dining、dolls、guests、tables-lite、tables-js、5-5-lite、5-5-json (8 檔) | 否 |
| 5-6 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 1-1 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 1-2 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 1-3 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 1-4 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 1-5 | 3,010,210／1,509,395 | 1474.0 | theme.js、dining、dolls、guests、tables-lite、tables-js、1-5-lite、1-5-json (8 檔) | 否 |
| 1-6 | 2,999,307／1,506,758 | 1471.4 | theme.js、dining、dolls、guests、tables-lite、tables-js、1-6-lite、1-6-json (8 檔) | 否 |
| 2-1 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 2-2 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 2-3 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 2-4 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 2-5 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 2-6 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 3-1 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 3-2 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 3-3 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 3-4 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 3-5 | 2,166,455／1,107,893 | 1081.9 | 無（只有第一次下載） | 否 |
| 3-6 | 2,950,144／1,491,428 | 1456.5 | theme.js、dining、dolls、guests、tables-lite、tables-js、3-6-lite、3-6-json (8 檔) | 否 |

### 4.1 最大的五關

| 排名 | 關卡 | 第一次下載＋這一關（原始／gzip） | gzip KB | 超過 2,000 KB？ |
|---:|---|---:|---:|---|
| 1 | 4-1 | 3,342,741／1,735,395 | 1694.7 | 否 |
| 2 | 4-6 | 3,092,121／1,566,045 | 1529.3 | 否 |
| 3 | 4-5 | 3,083,217／1,565,640 | 1528.9 | 否 |
| 4 | 5-5 | 3,031,149／1,537,538 | 1501.5 | 否 |
| 5 | 1-5 | 3,010,210／1,509,395 | 1474.0 | 否 |

- **全部 30 關都沒有超過 2,000 KB**（主算法，1 KB=1024；最大 4-1 1694.7 KB）。

## 5. 精細版模型有沒有被載入

**沒有**（`mac/browser-test` `203a6c4` 的 `assets/glb` 沒有精細版被 import；有 `-lite` 的都用 `-lite`）：

- 共用：`src/client/play/scene/assets.ts:12` chef、`:14` foods-lite、`:15` items、`:16` kitchen-kit-lite；`:84-101` `loadKit()` 全部用 lite／單一版。
- 店面：`src/client/play/scene/theme.ts:2` dolls-lite、`:4` dining-lite、`:6` guests-lite、`:7-12` 六關 `<id>-lite.glb`、`:14` shops-lite、`:15` tables-lite、`:16` tools；`:14` shops-lite 仍內含 4-2／4-3／5-1／5-2（只 4-1 觸發；W59 等拆分）；沒有精細版 GLB 被 import。`src/client/play/model/view.ts:133` 的 7 關 SHOP_LEVELS 才走 theme。
- 建置清單的 16 個 `.glb` 與原始樹對應（`assets/glb/shops` 只有 `-lite` 店面與 `shops-lite`／`tools`；無 `fillers*.glb`、無精細版 `*.glb`）。

## 6. 沒有把握／未驗證

- **推測**：`name-0..name-9` 實際下載子集由瀏覽器 `unicode-range` 與畫面文字決定；主表不含 name，另列最壞情況總量，沒有真手機／瀏覽器 network 逐關實測。
- 沒有量 meshopt 之前的 Blender 原始 GLB（不在分支）；表中原始是出貨 GLB bytes。
- 沒有量 Cloudflare Brotli／快取；gzip 是 `scripts/check-size.mjs` 口徑。
- 沒有量瀏覽器是否會對 dynamic import 的 JSON chunk（`<id>-*.js`／`tables-*.js`）做額外 preload；本表把它計入該關第一次下載。
