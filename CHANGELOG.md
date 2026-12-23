# Changelog

> 摘要：記錄每個版本的重要改動，格式依 [Keep a Changelog](https://keepachangelog.com/zh-TW/1.1.0/)，版本號依 [語意化版本](https://semver.org/lang/zh-TW/)。

## [Unreleased]
### Changed
- 斷線久了的重試間隔上限從 8 秒縮到 3 秒，網路回來後更快回座位
- 小視窗可以按 Esc 關閉
- 改用基準的 18 關（`docs/levels/data/`），煮菜、餐具、入帳、解鎖規則跟著重寫，加入指名結帳（ADR-0027）
- 計分規則第 2 版：客人離開改扣 5（和原作一樣），同一失誤最多扣 5；星線改成每關、每種人數各一組，寫在關卡檔
- BENCHMARK 依兩段實玩影片更正：原作 4 分鐘一關、兩關的星線、指名結帳
- 登入 ID 中間不能有空白，伺服器和畫面都會擋（以前會自動去掉）
- 存檔方式改為自己取的 ID，不用存檔代碼（宇的決定）
- 斷線規則：有人斷線時其他人繼續玩；沒有人連著才暫停，最多 60 秒（ADR-0008）；掉線滿 10 秒後出單變慢、星線下降
- 計分：客人離開 −10、燒焦 −5、同一失誤最多扣 10；1 到 4 人門檻分開；紀錄改為每人每關各留一筆最佳（ADR-0009）

### Removed
- 舊的 28 關與自動產生的關卡文件、`npm run docs:levels`（ADR-0027）
- `pixijs`、`pixijs-sound` skills（改用 3D Three.js）

### Added
- 可以玩的瀏覽器畫面 `src/client/play/`：首頁、ID 登入、換造型、選關大廳、開場做法、遊戲中資訊、暫停、結算；3D 廚房用 `art/3d-base` 的模型；手機鎖直向也能橫著玩（ADR-0028）
- 登入時 ID 沒有人用過會先問要不要建立，避免打錯字就多一個帳號
- 之後場地的設計筆記 `docs/levels/extensions.md`：夜市、飲料店、迴轉壽司、韓式炸雞，另有三個亞洲構想
- 18 關資料 `docs/levels/data/`（3 個場地各 6 關）與檢查、模擬工具 `docs/levels/tools/levels.py`
- 客人指名結帳與客人種類的規則和數字（BENCHMARK §2.4、§4.5）
- 手機橫向的地圖大小規則（UI_LAYOUT §3.1）、關卡結束後的流程（GDD §5）
- **v1 可玩版本**（分支 `build/v1`）：開房、4 碼房號、邀請連結、選角色、計分與三星、個人紀錄、再玩一次；4 個場地共 28 關，一關結束回到同一個房間選下一關
- 房間由 Durable Object 決定所有結果；預測、插值、斷線重連、座位保留；內建弱網路模擬器
- 匿名 ID、沒有密碼的登入 ID（ADR-0024）、D1 存檔；平台介面層（ADR-0007）
- 手機橫向介面與程式產生的 3D 暫代模型；合成音效與兩首原創背景音樂，音樂預設關（ADR-0025）
- 桌邊服務、自助餐檯、內用外帶窗口、炸籃、客人成批來、半場變化（ADR-0026）
- 自動測試：單元、伺服器、兩個瀏覽器實測；會做菜的測試機器人；首次載入 5 MB 檢查
- 三星門檻依難度階段分開（ADR-0022）、教學關最多等 60 秒開始計時、前端與 API 用同一個 Worker（ADR-0023）
- `docs/HANDOFF.md`：部署步驟與待宇決定的事；關卡文件由資料自動產生
- 同類遊戲比較 `docs/design/COMPARISON.md`：評分難度、關卡變化的採用與避開清單（對應每場地 6 關）、各遊戲優缺點、之後場地評估；附 `docs/design/sim/star_fit.py`（程度不齊的隊伍模擬），建議三星門檻改成依難度階段分開
- `docs/design/scoring.v1.json` 計分設定與 `docs/design/sim/score_sim.py` 過關率模擬
- 玩法基準 BENCHMARK.md：對照 Ready, Set, Cook! 的查證結果、及格線，以及計分、時間、難度、紀錄的 v1 起始規則
- 邊通話邊玩的需求與發佈前實機檢查、上架預留規則與平台介面（ADR-0007）、素材登記表、日後平台筆記
- 3D 美術方向：ART_BIBLE 改寫為盲盒公仔風統一規則；新增 UI_LAYOUT.md（手機橫向）、ASSETS.md（Blender→GLB 流程與預算）、ADR-0006
- 專案文件架構：AGENTS.md、GDD、美術聖經、技術架構、網路設計 NETWORK.md、ADR 0001–0005、路線圖、開發日誌
- Issue 範本（錯誤、功能、關卡）與 PR 範本
- `.claude/skills/`：開發用 skill（美術、UI、音效、Cloudflare、測試、效能、無障礙），索引見 `.claude/skills/README.md`
