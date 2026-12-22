# ADR-0001：部署在 Cloudflare

> 摘要：前端用 Cloudflare Pages，房間用 Workers + Durable Objects（WebSocket），存檔用 D1。

- 狀態：已接受
- 日期：2026-12-22
- 決定者：宇

## 背景
需要網頁直接玩、多人即時連線、存檔，且給私人朋友使用，成本要低。宇有閒置電腦，也提過 Oracle 免費方案與 GitHub Pages。

## 決定
Cloudflare Pages + Workers + Durable Objects + D1。

## 考慮過的選項
- GitHub Pages：只能放靜態檔，即時連線還要另找伺服器
- 自架閒置電腦 / Oracle 免費方案：要自己管維運、憑證、對外連線
- Cloudflare：靜態檔、WebSocket 房間、資料庫在同一平台；每個房間一個 Durable Object，天然適合伺服器權威

## 後果
- 遊戲邏輯要能在 Durable Object 內執行（JavaScript/TypeScript）
- 受 Cloudflare 免費與付費方案額度限制，正式上線前要確認
