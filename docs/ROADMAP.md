# ROADMAP — 路線圖與待辦

> 摘要：程式在草稿 PR 裡，18 關在本機的 Chrome 都能玩；下一步是部署、手機實測、真人試玩。最新的勾選狀態在程式分支 `mac/browser-test` 的同一份檔案。細項待辦之後改用 GitHub Issues 追蹤，這裡只列里程碑與待決事項。

## 待決事項
- [ ] 美術細節數值：色票、倒角、材質（方向已定為 3D 公仔風，[ART_BIBLE.md](art/ART_BIBLE.md)）
- [ ] 遊戲正式名稱
- [ ] game-audio skill 授權不明（[ASSET_REGISTER.md](art/ASSET_REGISTER.md)）
- [ ] 專案授權：程式碼與美術各用什麼授權，或保留所有權利（由宇決定）
- [ ] 介面層框架；GLB 壓縮用 meshopt 或 Draco
- [ ] 網域
- [ ] 要不要做 Discord Activity：先等宇確認朋友有沒有在用

## 里程碑
### M0 企劃（進行中）
- [x] 建立 repo 與文件架構
- [x] 核心技術與存檔方式定案
- [ ] 3D 角色樣本確認
- [x] 美術方向定案：3D 盲盒公仔風（[ADR-0006](decisions/0006-3d-threejs-blender.md)）
- [ ] 安裝審查過的 3D／Blender skills
- [ ] 實測後鎖定素材預算

### M1 單人原型
- [ ] 格子地圖與 A* 點擊移動
- [ ] 拿、放、切、煮、裝盤、出餐
- [ ] 一關可玩
- [ ] 橫向遮罩與安全區域

### M2 多人房間
- [ ] Durable Object 房間與 WebSocket
- [ ] 房間代碼與邀請連結
- [ ] 伺服器權威與衝突處理
- [ ] 斷線重連、座位保留；其他人繼續玩，沒人連著才暫停
- [ ] 自己角色預測＋校正、他人插值
- [ ] 內建弱網路模擬器，跑完 NETWORK.md 的測試情境

### M3 存檔與角色
- [ ] 匿名 ID、暱稱、D1 存檔
- [ ] 自己取的 ID，換裝置接回紀錄（[GDD §6](design/GDD.md)）
- [ ] 角色自訂

### M4 內容與上線
- [ ] 經典 12 關：地圖、規則、星線（排在最前面，[drafts/classic.md](levels/drafts/classic.md)）
- [ ] 門口、座位、內外場地板；大場地分兩個畫面
- [x] 台灣主題 18 關的地圖、星線與模擬（[levels/README.md](levels/README.md)）
- [ ] 每個場地第 1–3 關可玩（9 關）
- [ ] 每個場地第 4–6 關可玩（共 18 關），含指名結帳
- [ ] 宇和朋友試玩，用真人分數校正星線
- [ ] 音樂音效
- [ ] 在 iPhone、Android、Messenger 內建瀏覽器實機測試，通過「邊通話邊玩」發佈檢查（[NETWORK.md](tech/NETWORK.md) §11.6）
- [ ] 正式部署
