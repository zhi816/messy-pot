# ADR-0006：改用 3D（Three.js），素材用 Blender 製作

> 摘要：美術從「俯視 2D 手繪」改為原創盲盒搪膠公仔風的 3D。前端渲染用 Three.js，素材用 Blender 建模並匯出 GLB，設嚴格的面數與檔案預算，讓手機與慢網路也跑得動。

- 狀態：已接受（3D 樣本仍在製作，預算數值待實測）
- 日期：2026-12-22
- 決定者：宇

## 背景
宇看過 2D SVG 角色樣本後覺得太廉價，改要 3D、可愛、像盲盒公仔、戴廚師帽，並要求點地板時角色會走路。廚房、家具、食材、介面要和角色同一套風格。同時遊戲要在手機上省資源，朋友中有人網路差。

## 決定
- 渲染：Three.js（WebGL）
- 素材：Blender 建模 → GLB（壓縮）→ Three.js 載入
- 美術規則見 [ART_BIBLE.md](../art/ART_BIBLE.md)，預算見 [ASSETS.md](../tech/ASSETS.md)
- 取代 [ARCHITECTURE.md](../tech/ARCHITECTURE.md) 先前未定的 2D 引擎選項（PixiJS／Phaser）

## 考慮過的選項
- 2D（PixiJS／Phaser）：檔案最小，但宇認為達不到想要的質感
- 3D 引擎 Babylon.js、PlayCanvas：功能完整但較重；Three.js 生態最大、可只載用到的部分
- Unity WebGL 匯出：檔案大、手機網頁啟動慢

## 後果
- `.claude/skills/` 的 `pixijs`、`pixijs-sound` 不再適用，已移除（git 歷史可找回）
- 需要 3D 與 Blender 相關 skill；候選 skill 審查完成後再安裝
- 素材檔案大小直接影響慢網路體驗，預算要列入每次審查
