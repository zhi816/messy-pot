# ADR-0020：前端用 Vite＋Preact，GLB 壓縮用 meshopt

> 摘要：打包用 Vite，介面用 Preact＋signals（gzip 約 10 KB），3D 用 Three.js；GLB 統一用 meshopt 壓縮。三者都容易更換。

- 狀態：已接受（夜間開發時由 AI 代為決定，宇可推翻）
- 日期：2026-12-23
- 決定者：Claude Code（宇授權自行判斷，見 [HANDOFF](../HANDOFF.md)）

## 背景
[ROADMAP](../ROADMAP.md) 把「介面層框架」與「GLB 壓縮用 meshopt 或 Draco」列為待決，但不決定就無法開始寫。首次載入上限 5 MB，朋友中有人網路差。

## 決定
- TypeScript＋Vite；單一 `package.json`，不拆 monorepo
- 介面用 Preact＋`@preact/signals`，疊在 Three.js 畫布上；3D 每幀更新不經過 Preact
- GLB 用 meshopt（`EXT_meshopt_compression`）；未壓縮的 GLB 也能載入
- 字型先用系統內建的圓體／黑體，不下載中文字型檔（完整繁中字型通常有數 MB）

## 考慮過的選項
- 純 DOM：檔案最小，但大廳、選關、結算、重連提示的狀態組合多，容易漏更新
- React：生態大，但比 Preact 重，這裡用不到差異
- Draco：同樣可行，但解碼器要另外下載 WASM；meshopt 解碼器較小，也能壓動畫

## 後果
- 介面元件集中在 `src/client/ui/`，遊戲邏輯不依賴 Preact
- 3D 模型匯出時請用 meshopt；若雲端產出 Draco 檔，需在 `src/client/render/` 加上解碼器並更新本文件
