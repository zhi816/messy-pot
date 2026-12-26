# 3D 建模分工和開工流程

> 摘要：3D 建模同時有好幾個 Claude Code 對話在做。這頁寫開工前要做什麼、誰做哪一塊、哪些檔案不能同時改、怎麼合回來。**先讀需求，寫出自己的理解，再動手。** 3D 建模照 [協作板](../AI_BOARD.md) 分工：角色由 Claude Code 做，已經定案的店面、道具、餐點可以由 Antigravity 做，Gemini、Grok、DeepSeek 不做（宇 2026-12-25）。

最新版看 `mac/browser-test` 分支上的這一份。

## 1. 開工流程（每個對話都要照做）
**第一步：讀需求。** 自己的分支可能比較舊，所以從這裡讀最新版：
```bash
git fetch origin
git show origin/mac/browser-test:docs/REQUIREMENTS.md
git show origin/mac/browser-test:docs/art/MODELLING_TEAM.md
```
全部讀完，不要只搜尋關鍵字。美術在第 5 節。【宇】是宇親口說的，【定】是我們替宇決定的，兩者衝突時聽【宇】。

**第二步：打開參考圖看。** 角色參考圖在 `ref/character-refs` 分支的 `refs/character/`。只能看，不能合併、不能放進遊戲、不能複製到自己的分支。看不到圖就先說看不到，不要照文字猜。

**第三步：寫出自己理解的需求，再動手。** 寫在自己那一塊輸出資料夾的 `README.md` 最上面，10 行以內：
- 宇要的是什麼（用自己的話寫，不要整段複製）
- 這次做哪幾件、做到哪裡停
- 不做什麼
- 不確定的地方，和你先選了哪個做法

寫完就推上去，然後直接動工，不用等人回覆。

**第四步：做完自己先比過。** 把成品和參考圖並排看，也用遊戲的鏡頭角度和大小看（手機上一格大約 40 到 80 px）。自己覺得不像、有破圖、有接縫，就先修，不要直接交。

**第五步：停在約定的地方。** 推上去，寫清楚做完什麼、還差什麼、三角形數量。宇看過圖以前，不接進遊戲（不改 `src/`）。

## 2. 誰做哪一塊（2026-12-24）
| 對話 | 做什麼 | 分支 | 自己的檔案 | 圖和說明放 |
|---|---|---|---|---|
| 小廚師 | 先做：加寬的門、海灣自助餐的門、內場和外場兩種地板、白飯修正。再做玩家角色：番茄、小芽（男生）、冰淇淋。做完停下來等宇看 | `claude/festive-ritchie-eru18e` | `doors.py`、`doll*.py`、`foods.py`、`dishes.py`、`dining.py`，地板用新檔 | `docs/art/dining-v1/`、`docs/art/redesign-v4/` |
| 店面空間 | 店的外殼：三面牆、窗、轉角、斜的或弧形的檯面、光線。先做 `4-1` 和 `5-1` 兩間樣張，做完停 | 從 `claude/festive-ritchie-eru18e` 開自己的 `claude/` 分支 | 只加新檔，例如 `shops.py` | `docs/art/shops-v1/` |
| Antigravity（建模對話） | 還沒做的店面、外帶披薩盒、培根起司沙拉，照協作板 W50 到 W56、W60 和「豐富度」。一次一間，交出後等審查。現在先重做 5-6 的裝潢（W60），再來 W54，5-6 通過後做 5-4、4-4，最後是 1-1 樣張。資料夾和連接埠看協作板最上面的表 | 店面從 `claude/shop-spaces-v1` 開 `antigravity/` 分支 | 只加新檔，例如 `shops_7.py`、`takeaway.py` | `docs/art/shops-v1/`、`docs/art/takeaway/` |
| 客人造型 | 四款客人樣張：小鎮居民、豆豆人、木偶人、小動物客人。做完停，由宇選一款 | 從 `claude/festive-ritchie-eru18e` 開自己的 `claude/` 分支 | 只加新檔，例如 `guests.py` | `docs/art/customers-v1/` |

表裡的 `.py` 都在 `art/blender/`。輸出的 GLB 也各放各的資料夾，例如 `assets/glb/shops/`、`assets/glb/guests/`。

**互相要對得上的地方**
- 一格是 0.75 m，地板在高度 0，正面朝鏡頭（glTF 的 +Z）
- 門由小廚師做，店面空間在牆上留門洞，寬度照門的實際尺寸，不要自己再做一扇
- 地板由小廚師做，店面空間的樣張先用純色
- 客人的坐姿和走路要配合現有椅子的高度；客人不能長得像玩家角色，不戴食物頭套和廚師帽、不穿圍裙，顏色比較低調
- 店面樣張照現在的 `4-1`、`5-1` 地圖做。其他關的外形還在設計（`docs/levels/drafts/`），先不要做

## 3. 共用檔案
這些檔案大家都會用到：`common.py`、`kit.py`、`sdf.py`、`chef_common.py`、`manifest.py`、`qa.py`、`qa_kit.py`、`lite.mjs`、`build.sh`、`art/PROGRESS.md`、`assets/glb/manifest.json`，以及現有的 GLB。

- **先不要改。** 需要新的小工具就寫在自己的檔案裡
- 一定要改時，先在 [協作 PR #6](https://github.com/zhi816/messy-pot/pull/6) 留言：改哪個檔、哪幾行、為什麼。那一處改動單獨一個提交，只加不改名、不搬動
- `manifest.py`、`build.sh` 要加自己的 GLB 時，只加自己的那幾行。`manifest.json` 是產生的檔案，不要手改
- `art/PROGRESS.md` 只由小廚師更新。其他人的進度寫在自己資料夾的 `README.md`

## 4. 合回來
1. 樣張由宇看過、選定以後才合
2. 合回時由 Claude Duet 處理：順序、衝突、重新產生 `manifest.json`、檢查三角形總數和載入大小
3. 不推到別人的分支，不 force push，不碰 `main`

## 5. 要省的地方
- 整個廚房的畫面目標是 4 萬個三角形以內，現在遠遠超過。新的東西都要有簡化版，看不到的面不要做
- 大家共用同一份額度。做到一個段落就推上去，沒推的等於不存在
