# 3D 建模分工和開工流程

> 摘要：誰做哪一類 3D、開工前要做什麼、哪些檔案不能同時改、怎麼交件。**先讀需求，寫出自己的理解，再動手。** 舊版（12-24 分工）見 [封存](MODELLING_TEAM.archive.md)。

## 1. 誰做什麼
依需求 2026-12-25 17:42、12-28 13:37；之後有新決定以需求為準。

| 誰 | 做什麼 |
|---|---|
| Antigravity | 店面建模；定案的道具和餐點。要給參考圖，做完要有人審 |
| Claude Code | 角色、還沒定案的 3D；審查 |
| Grok、DeepSeek | 不做建模 |

誰現在在做哪一件，看 `git show origin/claude/multi-ai-handoff:docs/LEAD_LOG.md` 的「現在進行中」。開工前確認沒有別人在做同一間。

## 2. 開工流程
1. **讀需求。** `git fetch`，再讀 `git show origin/claude/multi-ai-handoff:docs/REQUIREMENTS.md`。全部讀完，不要只搜關鍵字。【宇】和【定】衝突時聽【宇】。
2. **打開參考圖看。** 角色參考圖在 `ref/character-refs` 分支的 `refs/character/`，只能看，不能合併、複製或放進遊戲。店面看已上線的店。看不到圖就先說看不到，不要照文字猜。
3. **寫出自己理解的需求**（10 行以內，寫在 PR 說明或自己輸出資料夾的 `README.md`）：宇要什麼、這次做到哪裡停、不做什麼、不確定的地方先選哪個做法。
4. **照做法做。** 店面照 [shop-modeling](../../.claude/skills/shop-modeling/SKILL.md)（零件、尺寸、大小上限、檢查、交件清單）。
5. **自己先比過。** 和參考圖、已上線的店並排，用遊戲鏡頭和手機大小看。不像、破圖、接縫先修。
6. **停在約定的地方。** 推上去，寫清楚做完什麼、還差什麼、沒驗證什麼。宇看過圖以前不接進遊戲。

## 3. 共用檔案
大家都會用到：`art/blender/` 的共用零件（`shopkit`、`shop_base`、`shop_parts*`、`dining`、`doors`、`sdf` 等）、`assets/glb/manifest.json`、現有的 GLB。

- 不改現有函式的行為；需要新零件就加新函式，只有自己用的寫在自己的檔案。
- 一定要改時，先在 [協作 PR #6](https://github.com/zhi816/messy-pot/pull/6) 留言：改哪個檔、哪幾行、為什麼。那一處單獨一個提交。
- 角色和廚房道具的腳本不在這個資料夾；`manifest.json` 是產生的檔案，不要手改。
- 不推到別人的分支，不 force push，不碰 `main`。

## 4. 合回來
宇看過圖、Claude 審過才合。合併時檢查衝突、檔案大小（`npm run check`）和實際畫面。
