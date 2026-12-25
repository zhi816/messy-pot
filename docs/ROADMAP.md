# ROADMAP — 路線圖與待辦

> 摘要：v1 測試版 **0.1.2** 已部署（[RELEASES.md](RELEASES.md)）；五個場地共 **30 關**（經典 12 關排最前面；測試版 **5 關開放、25 關先鎖住**，開放 4-1、4-2、4-3、5-1、5-2，見 [levels/README.md](levels/README.md) 與 [release.ts](../src/shared/levels/release.ts)）。2026-12-25 最近一次 `npm run check`：**67 個測試檔、1557 項通過**，建置 **4107.2 KB / 5120 KB**。下一步是朋友真人試玩與手機其他平台實測。細項待辦之後改用 GitHub Issues 追蹤，這裡只列里程碑與待決事項。

## 待決事項
- [ ] 美術細節數值：色票、倒角、材質（方向已定為 3D 公仔風，[ART_BIBLE.md](art/ART_BIBLE.md)）
- [ ] 遊戲正式名稱
- [x] 關卡清單（[levels/README.md](levels/README.md)）
- [x] game-audio skill 授權不明：遊戲音效已自行重寫，沒有參考它（[ASSET_REGISTER.md](art/ASSET_REGISTER.md)）
- [ ] 專案授權：程式碼與美術各用什麼授權，或保留所有權利（由宇決定）
- [x] 介面層框架 Preact；GLB 壓縮用 meshopt（[ADR-0020](decisions/0020-client-stack.md)）
- [ ] 網域

## 上架平台（最後一階段，見 M5）
以下是 2026-12-22 讀廠商文件得到的資訊，**實際採用前要重新查證**：
- **Discord Activities**：網頁 App 透過 Embedded App SDK 在 iframe 內執行；未驗證的 App 可在 25 人以下的伺服器給受邀測試者使用。
- **Facebook Instant Games**：需加入 Approved Partner Program（要驗證過的公司，並連結已上架的 iOS 或 Android 遊戲），再通過品質審查；允許自己的 WebSocket 後端與橫向；AI 生成內容有另外的規範。門檻高。
- 第一版做法：維持 Messenger 通話在背景，從房間連結開遊戲（見 [GDD](design/GDD.md) §5）。
- 架構預留：[ADR-0007](decisions/0007-platform-interface.md)。

## 里程碑
### M0 企劃（進行中）
- [x] 建立 repo 與文件架構
- [x] 核心技術與存檔方式定案
- [ ] 3D 角色樣本確認
- [x] 美術方向定案：3D 盲盒公仔風（[ADR-0006](decisions/0006-3d-threejs-blender.md)）
- [ ] 安裝審查過的 3D／Blender skills
- [ ] 實測後鎖定素材預算

### M1 單人原型
- [x] 格子地圖與 A* 點擊移動（有自動測試）
- [x] 拿、放、切、煮、裝盤、出餐（有自動測試）
- [x] 一關可玩
- [x] 橫向遮罩與安全區域

### M2 多人房間
- [x] Durable Object 房間與 WebSocket
- [x] 房間代碼與邀請連結
- [x] 伺服器權威與衝突處理
- [x] 斷線重連、座位保留；其他人繼續玩，沒人連著才暫停
- [x] 自己角色預測＋校正、他人插值
- [x] 內建弱網路模擬器；四種網路都在 Chrome 玩完整局；W39 新地圖弱網與順暢度複測通過（22/22，[late-network](playtest/late-network.md)、[late-performance](playtest/late-performance.md)）；換網路、背景、鎖螢幕只用模擬測過；iPhone 0.1.1 實機回報見 [ISSUES.md](ISSUES.md)，Android／Messenger 還沒試

### M3 存檔與角色
- [x] 匿名 ID、暱稱、D1 存檔
- [x] 登入 ID：自己取，換裝置接回紀錄（[GDD §6](design/GDD.md)）
- [x] 角色自訂

### M4 內容與上線
- [x] 30 關的地圖、星線與模擬（[levels/README.md](levels/README.md)；五個場地，經典 12 關排最前面）
- [x] 測試版 5 關開放（4-1、4-2、4-3、5-1、5-2）、25 關先鎖住（[release.ts](../src/shared/levels/release.ts)）；W34 當時開放的 23 關在 Mac 的 Chrome 實測全過（含現在的 5 開放與 W62 先鎖 18 關，[all-levels](playtest/all-levels.md)）
- [x] 30 關由機器人模擬（1–4 人）；目前 25 鎖關（含原本 7 關雙畫面）尚未在現行測試版 Chrome／真人實測；W58 soak 記憶體 125.0–125.4% 仍未過 120% 門檻（[soak](playtest/soak.md)）
- [ ] 宇和朋友真人試玩，用真人分數校正星線（宇已用 iPhone 玩過 0.1.1 並回報，見 [ISSUES.md](ISSUES.md)）
- [x] 音樂音效（程式合成，還沒有人仔細聽過）
- [ ] 在 iPhone、Android、Messenger 內建瀏覽器實機測試，通過「邊通話邊玩」發佈檢查（[NETWORK.md](tech/NETWORK.md) §11.6；iPhone 0.1.1 已試玩回報，Android／Messenger 內建／通話實測還沒做）
- [x] 測試版部署（0.1.2，[RELEASES.md](RELEASES.md)）

### M5 上架其他平台（最後才做）
- [ ] 重新查證 Facebook Instant Games 與 Discord Activities 的規定
- [ ] 決定是否申請、用什麼身分申請
- [ ] 新增該平台的平台介面實作
