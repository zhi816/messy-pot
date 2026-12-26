# Changelog

> 摘要：記錄每個版本的重要改動，格式依 [Keep a Changelog](https://keepachangelog.com/zh-TW/1.1.0/)，版本號依 [語意化版本](https://semver.org/lang/zh-TW/)。

## [Unreleased]
### Changed
- 經典 12 關的新地圖、訂單、星線全部定案（`docs/levels/drafts/SHOPS.md`、`classic-stars.json`，還沒進遊戲）；多兩個難度欄位的規格：餐檯開店份數 `start`、各人數的耐心倍數 `patienceAdjust`
- 經典關 4-4 和 4-5 對調（4-4 外帶專賣、4-5 露台晚餐），4-3 加大：同一家店的場地越後面越大（地圖草案，還沒進遊戲）
- 需求總整理加上：場地看難度擴增、冰淇淋只換頭飾
- 4-1 到 4-5、5-1、5-2、5-4 換成新的地圖（`docs/levels/drafts/SHOPS.md`，還沒進遊戲）；30 關的空檯面和盤子路線列在 `docs/levels/drafts/COUNTERS.md`
- 30 關場地大小定案：小場地一個畫面，7 個大場地分兩個畫面（ADR-0043）；1-3 到 1-6、3-6 和經典關的地圖重畫，俯視圖在 `docs/levels/maps/`
- 18 關星線改用伺服器真的規則試算：單人變容易，3 到 4 人變難一點（`docs/levels/drafts/STARS.md`），由 W5 放進遊戲
- 新增需求總整理 `docs/REQUIREMENTS.md`，每個 AI 開工前必讀，和其他文件不同時以它為準。GDD、美術聖經、版面、關卡、架構、路線圖和 ADR 0002、0004、0007 裡過時的說法一起改掉：原創規則、角色帽子、單一畫面、存檔代碼、上架 Facebook、點餐時的指名記號
- 計分規則第 2 版：客人離開改扣 5（和原作一樣），同一失誤最多扣 5；星線改成每關、每種人數各一組，寫在關卡檔
- BENCHMARK 依兩段實玩影片更正：原作 4 分鐘一關、兩關的星線、指名結帳
- 存檔方式改為自己取的 ID，不用存檔代碼（宇的決定）
- 斷線規則：有人斷線時其他人繼續玩；沒有人連著才暫停，最多 60 秒（ADR-0008）；掉線滿 10 秒後出單變慢、星線下降
- 計分：客人離開 −10、燒焦 −5、同一失誤最多扣 10；1 到 4 人門檻分開；紀錄改為每人每關各留一筆最佳（ADR-0009）

### Removed
- `pixijs`、`pixijs-sound` skills（改用 3D Three.js）

### Added
- 多個 AI 的分工與交接規則 `docs/AI_COLLAB.md`（ADR-0010）、`GEMINI.md`、PR 範本的交接單；`AGENTS.md` 更新成目前的技術棧、指令和程式位置
- 規格：座位、七種桌型、內外場地板，1-3 到 1-6 和經典 12 關重畫成泡泡不重疊的地圖；佔格表 `docs/levels/drafts/SEATING.md`
- 規格：客人進門 `docs/design/ENTRANCE.md`、經典 12 關的地圖草稿 `docs/levels/drafts/`、選關和流程缺口 `docs/design/MENU_FLOW.md`、星線重算提案 `docs/design/STAR_PROPOSAL.md`（已採用，見 PR #14）
- 之後場地的設計筆記 `docs/levels/extensions.md`：夜市、飲料店、迴轉壽司、韓式炸雞，另有三個亞洲構想
- 18 關資料 `docs/levels/data/`（3 個場地各 6 關）與檢查、模擬工具 `docs/levels/tools/levels.py`
- 客人指名結帳與客人種類的規則和數字（BENCHMARK §2.4、§4.5）
- 手機橫向的地圖大小規則（UI_LAYOUT §3.1）、關卡結束後的流程（GDD §5）
- 3D skills：EL4CTEO/blender-skills 11 個、majidmanzarpour/threejs-game-skills 6 個（MIT，附授權檔）；略過需要付費 API 金鑰的生成 skill，見 `.claude/skills/README.md`
- 同類遊戲比較 `docs/design/COMPARISON.md`：評分難度、關卡變化的採用與避開清單（對應每場地 6 關）、各遊戲優缺點、之後場地評估；附 `docs/design/sim/star_fit.py`（程度不齊的隊伍模擬），建議三星門檻改成依難度階段分開
- `docs/design/scoring.v1.json` 計分設定與 `docs/design/sim/score_sim.py` 過關率模擬
- 玩法基準 BENCHMARK.md：對照 Ready, Set, Cook! 的查證結果、及格線，以及計分、時間、難度、紀錄的 v1 起始規則
- 邊通話邊玩的需求與發佈前實機檢查、上架預留規則與平台介面（ADR-0007）、素材登記表、日後平台筆記
- 3D 美術方向：ART_BIBLE 改寫為盲盒公仔風統一規則；新增 UI_LAYOUT.md（手機橫向）、ASSETS.md（Blender→GLB 流程與預算）、ADR-0006
- 專案文件架構：AGENTS.md、GDD、美術聖經、技術架構、網路設計 NETWORK.md、ADR 0001–0005、路線圖、開發日誌
- Issue 範本（錯誤、功能、關卡）與 PR 範本
- `.claude/skills/`：開發用 skill（美術、UI、音效、Cloudflare、測試、效能、無障礙），索引見 `.claude/skills/README.md`
