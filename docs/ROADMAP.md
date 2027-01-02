# ROADMAP — 路線圖與待辦

> 摘要：v1 程式在分支 `build/v1` 開發中。18 關在本機都能玩，下一步是部署、手機實測、真人試玩。細項待辦之後改用 GitHub Issues 追蹤，這裡只列里程碑與待決事項。

## 待決事項
- [ ] 美術細節數值：色票、倒角、材質（方向已定為 3D 公仔風，[ART_BIBLE.md](art/ART_BIBLE.md)）
- [ ] 遊戲正式名稱
- [x] 關卡清單（[levels/README.md](levels/README.md)）
- [x] game-audio skill 授權不明：遊戲音效已自行重寫，沒有參考它（[ASSET_REGISTER.md](art/ASSET_REGISTER.md)）
- [ ] 專案授權：程式碼與美術各用什麼授權，或保留所有權利（由宇決定）
- [x] 介面層框架 Preact；GLB 壓縮用 meshopt（[ADR-0020](decisions/0020-client-stack.md)）
- [ ] 網域

## 程式整理
關卡設定集中、單關特例拿掉、大檔案拆分：[REFACTOR_PLAN](tech/REFACTOR_PLAN.md)（還沒動手）。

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
- [x] 內建弱網路模擬器；四種網路都在 Chrome 玩完整局（換網路、背景、鎖螢幕只用模擬測過，手機還沒試）

### M3 存檔與角色
- [x] 匿名 ID、暱稱、D1 存檔
- [x] 登入 ID：自己取，換裝置接回紀錄（[GDD §6](design/GDD.md)）
- [x] 角色自訂

### M4 內容與上線
- [x] 18 關的地圖、星線與模擬（[levels/README.md](levels/README.md)）
- [x] 每個場地第 1–3 關可玩（9 關，在 Mac 的 Chrome 測過）
- [x] 每個場地第 4–6 關可玩（共 18 關），含指名結帳
- [ ] 宇和朋友試玩，用真人分數校正星線
- [x] 音樂音效（音效程式合成；音樂每家店一首、真樂器錄音，還沒有人仔細聽過）
- [ ] 在 iPhone、Android、Messenger 內建瀏覽器實機測試，通過「邊通話邊玩」發佈檢查（[NETWORK.md](tech/NETWORK.md) §11.6）
- [ ] 正式部署

### M5 上架其他平台（最後才做）
- [ ] 重新查證 Facebook Instant Games 與 Discord Activities 的規定
- [ ] 決定是否申請、用什麼身分申請
- [ ] 新增該平台的平台介面實作
