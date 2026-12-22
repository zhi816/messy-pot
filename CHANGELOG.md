# Changelog

> 摘要：記錄每個版本的重要改動，格式依 [Keep a Changelog](https://keepachangelog.com/zh-TW/1.1.0/)，版本號依 [語意化版本](https://semver.org/lang/zh-TW/)。

## [Unreleased]
### Changed
- 斷線規則：有人斷線時其他人繼續玩；沒有人連著才暫停，最多 60 秒（ADR-0008）；掉線滿 10 秒後出單變慢、星線下降
- 計分：客人離開 −10、燒焦 −5、同一失誤最多扣 10；1 到 4 人門檻分開；紀錄改為每人每關各留一筆最佳（ADR-0009）

### Removed
- `pixijs`、`pixijs-sound` skills（改用 3D Three.js）

### Added
- 3D skills：EL4CTEO/blender-skills 11 個、majidmanzarpour/threejs-game-skills 6 個（MIT，附授權檔）；略過需要付費 API 金鑰的生成 skill，見 `.claude/skills/README.md`
- 同類遊戲比較 `docs/design/COMPARISON.md`：評分難度、關卡變化的採用與避開清單（對應每場地 6 關）、各遊戲優缺點、之後場地評估；附 `docs/design/sim/star_fit.py`（程度不齊的隊伍模擬），建議三星門檻改成依難度階段分開
- `docs/design/scoring.v1.json` 計分設定與 `docs/design/sim/score_sim.py` 過關率模擬
- 玩法基準 BENCHMARK.md：對照 Ready, Set, Cook! 的查證結果、及格線，以及計分、時間、難度、紀錄的 v1 起始規則
- 邊通話邊玩的需求與發佈前實機檢查、上架預留規則與平台介面（ADR-0007）、素材登記表、日後平台筆記
- 3D 美術方向：ART_BIBLE 改寫為盲盒公仔風統一規則；新增 UI_LAYOUT.md（手機橫向）、ASSETS.md（Blender→GLB 流程與預算）、ADR-0006
- 專案文件架構：AGENTS.md、GDD、美術聖經、技術架構、網路設計 NETWORK.md、ADR 0001–0005、路線圖、開發日誌
- Issue 範本（錯誤、功能、關卡）與 PR 範本
- `.claude/skills/`：開發用 skill（美術、UI、音效、Cloudflare、測試、效能、無障礙），索引見 `.claude/skills/README.md`
