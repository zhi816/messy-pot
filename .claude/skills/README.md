# Skills 索引

> 摘要：開發時給 AI 助手用的技能，依用途分類。全部從官方或原作者 repo 原樣複製，保留授權檔，不會打包進遊戲。要做某類工作時先看「什麼時候用」，再打開對應的 SKILL.md。任何 skill 裡的腳本或安裝指令，執行前都要先問過宇。

挑選原則：官方廠商或 Anthropic 優先；其次是授權清楚、廣泛使用的；沒有授權或使用者很少的不收。

## 已安裝
| 分類 | Skill | 什麼時候用 | 來源（commit） | 授權 |
|---|---|---|---|---|
| 美術 | `canvas-design` | 角色、海報、視覺概念圖 | Anthropic [anthropics/skills](https://github.com/anthropics/skills)（`c82f95b`） | Apache-2.0；內附字型 SIL OFL 1.1 |
| 美術 | `algorithmic-art` | 程式生成背景、特效、紋理 | Anthropic [anthropics/skills](https://github.com/anthropics/skills)（`c82f95b`） | Apache-2.0 |
| UI | `frontend-design` | 做選單、HUD、大廳等介面 | Anthropic [anthropics/skills](https://github.com/anthropics/skills)（`c82f95b`） | Apache-2.0 |
| UI | `ui-ux-pro-max` | 配色、字型搭配、UX 規則檢查 | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill)（`1752d28`） | MIT |
| 引擎 | `pixijs` | 寫 PixiJS v8 繪圖程式（若選 PixiJS） | PixiJS 官方 [pixijs/pixijs-skills](https://github.com/pixijs/pixijs-skills)（`85b33ab`） | MIT |
| 音效 | `pixijs-sound` | 用 @pixi/sound 播音效、音樂（若選 PixiJS） | PixiJS 官方 [pixijs/pixijs-skills](https://github.com/pixijs/pixijs-skills)（`85b33ab`） | MIT |
| 音效 | `game-audio` | 用 Web Audio API 程式合成音效與背景音樂，不需音檔 | [playableintelligence/game-creator](https://github.com/playableintelligence/game-creator)（`53676bd`） | MIT（見 `LICENSE-NOTE.md`，不使用其中的 AGPL Strudel 選項） |
| 伺服器 | `durable-objects` | 寫多人房間、WebSocket、房間狀態 | Cloudflare 官方 [cloudflare/skills](https://github.com/cloudflare/skills)（`632f781`） | Apache-2.0 |
| 伺服器 | `cloudflare` | 選 Cloudflare 產品；D1、Pages、靜態資源等參考資料 | Cloudflare 官方（`632f781`） | Apache-2.0 |
| 伺服器 | `workers-best-practices` | 寫或審 Workers 程式 | Cloudflare 官方（`632f781`） | Apache-2.0 |
| 伺服器 | `workers-development` | 本機開發、除錯、看 log | Cloudflare 官方（`632f781`） | Apache-2.0 |
| 部署 | `cf-cli` | Cloudflare 官方 cf CLI：建專案、部署、D1 指令 | Cloudflare 官方（`632f781`） | Apache-2.0 |
| 部署 | `wrangler` | 專案若用 wrangler 設定檔時 | Cloudflare 官方（`632f781`） | Apache-2.0 |
| 測試 | `playwright-cli` | 操作瀏覽器、寫 E2E 測試、錄影、手機尺寸測試 | Microsoft 官方 [microsoft/playwright-cli](https://github.com/microsoft/playwright-cli)（`e21cc1f`） | Apache-2.0 |
| 測試 | `webapp-testing` | 用 Python Playwright 快速測本機網頁 | Anthropic [anthropics/skills](https://github.com/anthropics/skills)（`c82f95b`） | Apache-2.0 |
| 效能 | `performance` | 載入速度、資源大小、手機效能 | Addy Osmani [addyosmani/web-quality-skills](https://github.com/addyosmani/web-quality-skills)（`afa8da9`） | MIT |
| 效能 | `core-web-vitals` | LCP、INP、CLS（觸控反應延遲） | Addy Osmani（`afa8da9`） | MIT |
| 效能 | `web-perf` | Lighthouse 與效能診斷 | Cloudflare 官方（`632f781`） | Apache-2.0 |
| 無障礙 | `accessibility` | WCAG 2.2、色盲友善、觸控目標 | Addy Osmani（`afa8da9`） | MIT |
| 品質 | `best-practices` | 安全性、相容性、程式品質 | Addy Osmani（`afa8da9`） | MIT |
| 品質 | `web-quality-audit` | 上線前整體檢查 | Addy Osmani（`afa8da9`） | MIT |
| 品質 | `seo` | 分享預覽、標題、meta（web-quality-audit 會連到它） | Addy Osmani（`afa8da9`） | MIT |

## 有腳本或安裝指令的 skill（執行前先問）
- `ui-ux-pro-max/scripts/`（Python 搜尋工具）
- `webapp-testing/scripts/`、`examples/`（Python Playwright）
- `web-quality-audit/scripts/analyze.sh`（唯讀分析，需要 jq）
- `playwright-cli`（會要求安裝 `@playwright/cli`）
- `cf-cli`、`wrangler`（會用到 Cloudflare 帳號登入）

## 評估過但沒有安裝
| Skill | 原因 |
|---|---|
| `elevenlabs/skills` sound-effects（官方，MIT） | 需要 ElevenLabs API 金鑰，可能要付費方案，且 SKILL.md 會要求執行登入指令。需要用 AI 生成音效時再加，屆時由宇決定帳號與金鑰 |
| Phaser 相關 skill | Phaser 沒有官方 skill；社群版本來源分散。若引擎選 Phaser 再重新評估 |
| `pixijs-3d` | 本作是 2D |
| game-creator 的其他 skill（phaser、add-multiplayer 等） | 偏向它自己的工具鏈與變現平台，不符本專案架構 |
| Cloudflare 其他 skill（agents-sdk、sandbox、email 等） | 本專案用不到 |
| 文件與 git 流程 skill | 沒找到權威來源；文件分層已由 AGENTS.md 與 docs/ 結構處理 |

## 更新方式
從上表來源重新複製整個資料夾，保留授權檔，更新表中 commit，並同步 [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md)。
