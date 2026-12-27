# ADR-0007：第一版就為上架預留路，但第一版只做網頁

> 摘要：遊戲從第一版就「可上架」：平台功能放在介面後面、首次載入 ≤ 5 MB、所有素材原創或可商用並登記。第一版只做網頁＋房間連結（Messenger 通話在背景）。Facebook Instant Games、Discord Activities 放在路線圖最後一階段，現在不加任何 SDK。

- 狀態：部分取代（2026-12-23，宇）。只給幾個朋友玩，不上架 Facebook；平台介面和 5 MB 上限照舊，見 [REQUIREMENTS §2](../REQUIREMENTS.md)
- 日期：2026-12-22
- 決定者：宇（把上架問題交給我們決定，傾向先鋪好路、最後再上架）

## 背景
宇和朋友以前在 Messenger 通話裡直接開遊戲，希望邀請盡量簡單，也問過能否上架 Facebook 遊戲。Facebook Instant Games 需要驗證過的公司與已上架的手機遊戲才能申請（2026-12-22 讀到的文件，需再查證）。

## 決定：三條從第一版就遵守的規則
1. **平台介面**：身分、邀請、存檔、分享連結透過平台介面呼叫，和遊戲邏輯分開（[ARCHITECTURE.md](../tech/ARCHITECTURE.md) §1.2）
2. **首次載入 ≤ 5 MB**（壓縮後，上限），其餘素材之後再載；這符合 Meta 對 Instant Games 的建議，也照顧網路差的朋友（[ASSETS.md](../tech/ASSETS.md)）
3. **素材全部原創或可商用**，每一項登記在 [ASSET_REGISTER.md](../art/ASSET_REGISTER.md)：來源、授權、是否用 AI

第一版：網頁＋房間連結，通話在背景繼續，一鍵分享邀請。不加入 Discord 或 Facebook SDK；上架是路線圖最後一階段。

## 後果
- 遊戲邏輯不依賴任何平台，日後新增平台實作即可
- 邊通話邊玩列入發佈前實機檢查（[NETWORK.md](../tech/NETWORK.md) §11.6）
- 素材登記表要隨每次新增素材更新；授權不清楚的項目（例如 game-audio skill 上游缺授權檔）列入待解決
