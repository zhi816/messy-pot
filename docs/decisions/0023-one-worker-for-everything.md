# ADR-0023：前端靜態檔和 API 由同一個 Worker 提供

> 摘要：不另開 Cloudflare Pages 專案，前端檔案用 Workers 的靜態資源功能和 API、房間放在同一個 Worker。只調整 ADR-0001 裡「前端放 Pages」這一點。

- 狀態：已接受（AI 代決，宇可推翻）
- 日期：2026-12-23
- 決定者：Claude

## 背景
[ADR-0001](0001-hosting-cloudflare.md) 寫的是 Pages + Workers + Durable Objects + D1。實作時查了 Cloudflare 文件：Pages 仍可用，但新功能集中在 Workers；兩邊的靜態檔請求都免費（[Workers 最佳實務](https://developers.cloudflare.com/workers/best-practices/workers-best-practices/)、[從 Pages 遷移](https://developers.cloudflare.com/workers/static-assets/migration-guides/migrate-from-pages/)）。

## 決定
- `wrangler.jsonc` 的 `assets.directory` 指向 `dist/client`，`/api/*` 和 `/room/*` 先進 Worker，其他都是靜態檔
- 前端、API、WebSocket 同一個網址，不需要跨來源設定

## 考慮過的選項
- Pages 放前端、Worker 放 API：要維護兩個專案、兩次部署，還要處理跨來源和版本不一致
- 日後想改回 Pages：前端建置時設 `VITE_API_ORIGIN` 指向 Worker 即可，程式不用改

## 後果
- 一個指令部署，前後端版本永遠一致
- 房間在部署時會重啟，玩家會自動重連；選沒人玩的時候部署
