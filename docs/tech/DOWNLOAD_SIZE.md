# 每關第一次進入的下載量（DS10）

> 對照基準：`mac/browser-test` `4e2fe5d`（2026-12-25）。範圍是每關真正會下載的 `.glb`、貼圖與字型；模型大小為建置後檔案的原始 bytes 與 gzip bytes（gzip 用 `scripts/check-size.mjs:1-19` 相同的 Node `zlib.gzipSync`）。算的腳本貼在 PR 說明，不提交。
> 註：`assets/glb` 的 `.glb` 已經是 meshopt 壓縮（`assets/glb/manifest.json` 的 `compression`；`docs/tech/ASSETS.md:10`），這份表的「原始」是出貨 `.glb` 的 bytes、「壓縮後」是 gzip；meshopt 之前的 Blender 原始檔不在這條分支，未量。

## 1. 程式從哪裡決定下載哪些檔案

- 全部關卡共用：`src/client/play/scene/assets.ts:12-17` 引入 `chef.glb`、`foods-lite.glb`、`items.glb`、`kitchen-kit.glb`（`foods.json`、`manifest.json` 是 static JSON，內嵌進 JS，不是獨立請求）；`src/client/play/scene/assets.ts:84-101` 的 `loadKit()` 在進任何關卡前一起載入這 4 個 GLB。
- 只有新店面關卡才下載：`src/client/play/model/view.ts:133` 的 `SHOP_LEVELS` 目前只有 **`4-1`**；`src/client/play/scene/director.ts:259-265` 只有在 `SHOP_LEVELS.has(level.id)` 時才動態 `import('./theme.ts')` 並呼叫 `loadTheme()`；`src/client/play/scene/theme.ts:2-10` 引入 5 個 GLB，`src/client/play/scene/theme.ts:24-29` 五個一起下載（`src/client/play/scene/theme.ts:38-48`）。
  - 這 5 個是 `dolls-lite.glb`、`dining-lite.glb`、`guests-lite.glb`、`shops-lite.glb`、`tools.glb`；目前只有 4-1 會下載。其他 29 關不載入 `src/client/play/scene/theme.ts` 的 chunk 與這 5 個 GLB。
- 字型：`src/client/play/theme.css:5` 引入 `fonts/fonts.css`；`src/client/play/theme.css:55-56` 與 `src/client/play/styles.css:10` 用 `Goround UI`／`Goround Name`。`src/client/play/fonts/fonts.css:2-13` 的 `ui-700.woff2`、`ui-900.woff2` 是介面用字；`:14-80` 的 `name-0..name-9.woff2` 共 10 個是 `Goround Name` 的常用字，依 `unicode-range` 只在畫面上真的有那個字時才下載（`scripts/font-subset.sh:22-23,44-47`）。因此 name 字型不是每關固定全部下載；表分「固定必載（ui 2 檔）」與「含全部 10 個 name 字型」兩種合計。
- 貼圖：`src/` 與 `assets/` 沒有圖片檔案，也找不到載入 `.png`／`.jpg`／`.webp`／`.ktx2` 的程式；實際 9 個 `.glb` 的 JSON chunk 全部 `images = 0`、`textures = 0`、`materials = 0`（只用頂點色與色票）。**貼圖下載量是 0**。
- 建置與量測：`npm run build`（Vite build＋`scripts/check-size.mjs`）產生的 `dist/client/assets` 有 9 個 `.glb` 與 12 個 `.woff2`；腳本逐一比對來源檔與建置檔的原始 bytes 相同，再量 gzip。`woff2` 本身已壓縮，所以 `.woff2` 的 gzip 會比原始多約 68 bytes（表照實寫）。

## 2. 全部關卡都用到（共用檔）

### 2.1 共用模型（4 個）

| 檔名 | 原始 bytes | gzip bytes | 來源 |
|---|---:|---:|---|
| `chef.glb` | 323,204 | 206,451 | `src/client/play/scene/assets.ts:12` |
| `foods-lite.glb` | 249,264 | 175,018 | `src/client/play/scene/assets.ts:14` |
| `items.glb` | 82,028 | 37,828 | `src/client/play/scene/assets.ts:15` |
| `kitchen-kit.glb` | 223,396 | 117,096 | `src/client/play/scene/assets.ts:16` |
| **小計** | **877,892** | **536,393** | |

### 2.2 共用字型（12 個檔；ui 必載，name 依字元）

| 檔名 | 類別 | 原始 bytes | gzip bytes | unicode-range |
|---|---|---:|---:|---|
| `ui-700.woff2` | 介面（必載） | 158,648 | 158,716 | — |
| `ui-900.woff2` | 介面（必載） | 148,388 | 148,456 | — |
| `ui` 小計 | | **307,036** | **307,172** | |
| `name-0.woff2` | 名字（依字元） | 107,180 | 107,233 | U+4E00-540F |
| `name-1.woff2` | 名字（依字元） | 128,868 | 128,926 | U+5410-5B89 |
| `name-2.woff2` | 名字（依字元） | 139,000 | 139,063 | U+5B8B-6276 |
| `name-3.woff2` | 名字（依字元） | 128,072 | 128,130 | U+6279-6975 |
| `name-4.woff2` | 名字（依字元） | 152,448 | 152,516 | U+6977-7199 |
| `name-5.woff2` | 名字（依字元） | 145,128 | 145,191 | U+719F-79E3 |
| `name-6.woff2` | 名字（依字元） | 171,172 | 171,245 | U+79E4-81FE |
| `name-7.woff2` | 名字（依字元） | 150,112 | 150,180 | U+8200-8AFA |
| `name-8.woff2` | 名字（依字元） | 159,680 | 159,748 | U+8AFC-9394 |
| `name-9.woff2` | 名字（依字元） | 181,824 | 181,902 | U+9396-9F9C |
| `name` 小計 | | **1,463,484** | **1,464,134** | |
| **全部字型** | | **1,770,520** | **1,771,306** | |

備註：
- 每一關固定會用 `ui-700`、`ui-900`；`name-0..9` 實際會下載哪幾個取決於畫面上出現的中文字與玩家名字（CSS `unicode-range` 的瀏覽器行為，**推測**可省掉未用到的子集；沒有在真瀏覽器錄 network 逐一驗證）。所以每關的「固定合計」不含 name 字型，「含全部 name 字型」是最壞情況。
- `name` 小計與全部字型的 gzip 比原始大，是因為 `.woff2` 已是壓縮格式（gzip 再加標頭）；`scripts/check-size.mjs` 仍用 gzip 計算總量，下面「check-size」使用它的口徑。

### 2.3 貼圖

沒有。9 個 `.glb` 都沒有 images／textures／materials；`src/` 沒有圖片載入；貼圖下載 **0 個檔、0 bytes**。

## 3. 只有 4-1 才會下載的模型（新店面）

| 檔名 | 原始 bytes | gzip bytes | 來源 |
|---|---:|---:|---|
| `dolls-lite.glb` | 347,904 | 182,580 | `src/client/play/scene/theme.ts:2` |
| `dining-lite.glb` | 77,204 | 39,043 | `src/client/play/scene/theme.ts:4` |
| `guests-lite.glb` | 159,820 | 64,322 | `src/client/play/scene/theme.ts:6` |
| `shops-lite.glb` | 491,736 | 302,622 | `src/client/play/scene/theme.ts:8` |
| `tools.glb` | 53,672 | 26,971 | `src/client/play/scene/theme.ts:9` |
| **小計（5 檔）** | **1,130,336** | **615,538** | |

- 4-1 會一次下載這 5 檔（`src/client/play/scene/theme.ts:24-29`），另加一個動態程式 chunk `theme-*.js`：原始 44,460 bytes／gzip 11,414 bytes（建置清單 `theme-CaHhA7F1.js`）；這個 chunk 內含 `shops/dining/dolls/guests/tools.json` 的資料。其他 29 關不會下載這 5 個 GLB 或 `theme-*.js`。
- `shops-lite.glb` 內還有尚未使用的 4-2、4-3、5-1、5-2 店面資料（檔案裡 nodes 可看到 `shop_4-1`～`shop_5-2`），`docs/art/ASSEMBLY_4-1.md:22,67` 估約 300 KB 尚未使用；現行只有 `SHOP_LEVELS` = `4-1`，所以進 4-1 會連那些資料一起下載（不是缺檔，是檔案內含未使用的店）。

## 4. 每一關第一次進入（一關一列）

下表的「模型」欄列該關下載的 `.glb` 檔名；各檔大小見上面 §2.1、§3。「字型」欄固定是 `ui-700.woff2`、`ui-900.woff2`（name-0～name-9 依字元另計）；貼圖 0。合計格式：**原始 bytes／gzip bytes**；「固定下載合計」只算固定必載字型（ui 2 檔），「含全部 name 字型」把 10 個 name 字型全算進去（最壞情況）。順序依 `LEVELS`。

| 關卡 | 模型（檔名） | 字型（檔名） | 貼圖 | 固定下載合計（原始／gzip） | 含全部 name 字型（原始／gzip） |
|---|---|---|---:|---:|---:|
| 4-1 | chef.glb、dining-lite.glb、dolls-lite.glb、foods-lite.glb、guests-lite.glb、items.glb、kitchen-kit.glb、shops-lite.glb、tools.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 2,315,264／1,459,103 | 3,778,748／2,923,237 |
| 4-2 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 4-3 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 4-4 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 4-5 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 4-6 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 5-1 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 5-2 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 5-3 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 5-4 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 5-5 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 5-6 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 1-1 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 1-2 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 1-3 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 1-4 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 1-5 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 1-6 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 2-1 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 2-2 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 2-3 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 2-4 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 2-5 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 2-6 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 3-1 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 3-2 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 3-3 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 3-4 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 3-5 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |
| 3-6 | chef.glb、foods-lite.glb、items.glb、kitchen-kit.glb | ui-700.woff2、ui-900.woff2（name-0..9 依字元） | 0 | 1,184,928／843,565 | 2,648,412／2,307,699 |

### 4.1 最大的五關

依「含全部 name 字型（最壞情況）gzip」排；固定必載的排序也一樣（4-1 第一，其餘 29 關並列）。

| 排名 | 關卡 | 固定下載合計（原始／gzip） | 含全部 name 字型（原始／gzip） | 備註 |
|---:|---|---:|---:|---|
| 1 | 4-1 | 2,315,264／1,459,103 | 3,778,748／2,923,237 | 多下載 5 個新店面 GLB（及 `theme-*.js` 11,414 gzip） |
| 2 | 4-2 | 1,184,928／843,565 | 2,648,412／2,307,699 | 與其餘 28 關同大小（並列第二） |
| 3 | 4-3 | 1,184,928／843,565 | 2,648,412／2,307,699 | 並列第二 |
| 4 | 4-4 | 1,184,928／843,565 | 2,648,412／2,307,699 | 並列第二 |
| 5 | 4-5 | 1,184,928／843,565 | 2,648,412／2,307,699 | 並列第二 |

（4-6、5-1～5-6、1-1～1-6、2-1～2-6、3-1～3-6 共 28 關都與上表 4-2 相同；依關卡順序列了 4-2～4-5，不是只有這四關這麼大。）

### 4.2 參考：共同的程式／樣式（不屬模型／貼圖／字型）

這不是本表的分類，但同樣是第一次進入的下載；供 W38／大小檢查對照：

| 建置檔名 | 原始 bytes | gzip bytes | 備註 |
|---|---:|---:|---|
| `play-*.js` | 999,708 | 284,295 | 全部關卡；內含 `foods.json`、`manifest.json` |
| `play-*.css` | 38,041 | 9,000 | 全部關卡 |
| `theme-*.js` | 44,460 | 11,414 | 只有 4-1（動態 import）；內含 5 個 theme JSON |
| `netsim-*.js` | 1,397 | 783 | 需要模擬時才由 `src/client/net/lazy-sim.ts:11` 動態下載（不是每關固定；不列入上面合計） |

實際建置（`npm run build`）的 `scripts/check-size.mjs` 結果：**全部檔案合計（最壞情況的首次載入）3156.6 KB / 上限 5120.0 KB**（超過 3 MB 目標、未超過 5 MB 上限）。這個 3156.6 KB 包含上述 4-1 的全部 GLB＋全部 12 個字型（2,854.7 KB）再加上 JS／CSS／HTML 等約 302 KB；`check-size` 是 gzip 後全站所有檔案相加（`scripts/check-size.mjs:16-24`），不是單關下載量。

## 5. 精細版模型有沒有被載入

**沒有**（目前 `mac/browser-test` `4e2fe5d` 的 `assets/glb` 沒有同時存在精細版與 `-lite` 的檔案；所有有 `-lite` 的都被 import 成 `-lite`）：

- 共用模型的 import：`src/client/play/scene/assets.ts:12`（`chef.glb`）、`:14`（`foods-lite.glb`）、`:15`（`items.glb`）、`:16`（`kitchen-kit.glb`）；`src/client/play/scene/assets.ts:84-101` 的 `loadKit()` 實際載入這 4 個。
- 新店面模型的 import：`src/client/play/scene/theme.ts:2`（`dolls-lite.glb`）、`:4`（`dining-lite.glb`）、`:6`（`guests-lite.glb`）、`:8`（`shops-lite.glb`）、`:9`（`tools.glb`）；`src/client/play/scene/theme.ts:24-29` 實際 `Promise.all` 下載這 5 個，且 `src/client/play/scene/director.ts:262` 以 `SHOP_LEVELS.has(level.id)` 為門檻，目前只有 `src/client/play/model/view.ts:133` 的 `4-1`。
- 檔案樹對照：`assets/glb/characters/dolls-lite.glb`、`assets/glb/dining/dining-lite.glb`、`assets/glb/guests/guests-lite.glb`、`assets/glb/shops/shops-lite.glb`、`assets/glb/ingredients/foods-lite.glb` 都只有 `-lite` 版本；`chef.glb`、`items.glb`、`kitchen-kit.glb`、`tools.glb` 在目前檔案樹沒有 `-lite` 對照檔（只有單一版），所以沒有「有精細版卻載入精細版」的情形。
- 原本暫用的 `shops/fillers.glb` 已從工作樹移除（`docs/art/ASSEMBLY_4-1.md:29`），這次建置的 `dist/client/assets` 也沒有它；沒有載入其他未登記的精細模型（建置輸出的 9 個 `.glb` 就是上面列出的 9 個）。
- 註：W38 的規則「有精細版和 `-lite` 時必須用 `-lite`」在目前 9 個 import 都成立；未來若把非 `-lite` 的檔案放進 `assets/glb`，要再確認 `src/client/play/scene/assets.ts:12-16`／`src/client/play/scene/theme.ts:2-10`。

## 6. 沒有把握／未驗證

- **推測**：`name-0..name-9` 的實際每關下載子集由瀏覽器依 `unicode-range` 與畫面上的中文字決定；本表用「固定只用 ui 2 檔」與「全部 name 10 檔都下載」兩個邊界表示，沒有在真手機／瀏覽器錄 network 逐關實測。
- 沒有量 meshopt 之前的 Blender 原始 `.glb`（不在這條分支）；表中「原始」是出貨 GLB bytes。
- 沒有量 Cloudflare 實際部署的 Brotli 或 CDN 快取命中；gzip 是 `scripts/check-size.mjs` 的口徑。
