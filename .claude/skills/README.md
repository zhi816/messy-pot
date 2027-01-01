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
| 3D 建模 | `blender-core` | Blender 工作的入口：用 bpy 或無頭 Blender 執行、查 .blend、規劃從粗模到可進遊戲的流程；其他 blender skill 的腳本都經它的 `run_in_blender.py` 執行 | [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills)（`164b01d`） | MIT |
| 3D 建模 | `blender-hardsurface-modeling` | 廚房設備、家具、器具等硬表面道具的倒角與平滑 | EL4CTEO（`164b01d`） | MIT |
| 3D 建模 | `blender-pbr-materials` | 公仔的軟膠材質、顏色、貼紙與頂點色 | EL4CTEO（`164b01d`） | MIT |
| 3D 建模 | `blender-stylized-npr` | 卡通光影與描邊（若美術聖經要用） | EL4CTEO（`164b01d`） | MIT |
| 3D 建模 | `blender-retopology-uv` | 重新拓撲、展 UV、排 UV 島 | EL4CTEO（`164b01d`） | MIT |
| 3D 建模 | `blender-scene-setup` | 單位、命名、原點、集合整理 | EL4CTEO（`164b01d`） | MIT |
| 3D 角色 | `blender-character-rigging` | 角色骨架、綁定、權重，檢查關節壓縮 | EL4CTEO（`164b01d`） | MIT |
| 3D 角色 | `blender-animation` | 走路、待機等動作，檢查循環動畫有沒有跳格 | EL4CTEO（`164b01d`） | MIT |
| 3D 匯出 | `blender-export-pipelines` | 匯出網頁用 GLB（壓縮、WebP），重新匯入比對尺寸、UV、材質、骨架與動畫 | EL4CTEO（`164b01d`） | MIT |
| 3D 匯出 | `blender-game-optimization` | 面數、draw call、貼圖記憶體、LOD，對照手機網頁預算 | EL4CTEO（`164b01d`） | MIT |
| 3D 匯出 | `blender-asset-qa` | 交付前檢查破面、法線、UV、權重、缺貼圖，並出多角度檢查圖 | EL4CTEO（`164b01d`） | MIT |
| 3D 遊戲 | `threejs-game-director` | Three.js 遊戲的總入口，依階段分派到下面幾個 skill（本專案拿掉了它的金鑰檢查腳本，見資料夾內 `LOCAL-CHANGES.md`） | [majidmanzarpour/threejs-game-skills](https://github.com/majidmanzarpour/threejs-game-skills)（`def2d5b`） | MIT |
| 3D 遊戲 | `threejs-gameplay-systems` | 遊戲迴圈、輸入、鏡頭、碰撞、手感；附 Vite＋TS＋Three.js 範本 | majidmanzarpour（`def2d5b`） | MIT |
| 3D 遊戲 | `threejs-aaa-graphics-builder` | 光影、材質、LOD、instancing、算繪預算與畫面評分表 | majidmanzarpour（`def2d5b`） | MIT |
| 3D 遊戲 | `threejs-game-ui-designer` | Three.js 上的 HUD、選單、觸控介面、安全區 | majidmanzarpour（`def2d5b`） | MIT |
| 3D 遊戲 | `threejs-debug-profiler` | 黑畫面、載入錯誤、手機觸控問題、效能分析 | majidmanzarpour（`def2d5b`） | MIT |
| 3D 遊戲 | `threejs-qa-release` | 試玩檢查、機器人試玩、手機尺寸、畫面截圖比對、發佈前檢查 | majidmanzarpour（`def2d5b`） | MIT |
| 音效 | `game-audio` | 用 Web Audio API 程式合成音效與背景音樂，不需音檔 | [playableintelligence/game-creator](https://github.com/playableintelligence/game-creator)（`53676bd`） | MIT（見 `LICENSE-NOTE.md`，不使用其中的 AGPL Strudel 選項） |
| 音效 | `audio-design` | 遊戲混音匯流排、音量曲線、響度目標、語音避讓、重複音效變化與動態音樂設計 | [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills)（`skills/disciplines/audio-design`，見本 repo `899113a`） | Apache-2.0（見資料夾內 `LICENSE`、`NOTICE`） |
| 音效 | `plinkfx` | 以參數化分層結構設計、量測與檢查遊戲音效（不依賴外部音檔，只借鑒設計方法或經宇同意才跑 CLI） | [maximilianfeix/plinkfx](https://github.com/maximilianfeix/plinkfx)（`skills/plinkfx`，見本 repo `899113a`） | MIT；音效定義 CC0 1.0（見資料夾內 `LICENSE`、`LICENSE-SOUNDS`） |
| 伺服器 | `durable-objects` | 寫多人房間、WebSocket、房間狀態 | Cloudflare 官方 [cloudflare/skills](https://github.com/cloudflare/skills)（`632f781`） | Apache-2.0 |
| 伺服器 | `cloudflare` | 選 Cloudflare 產品；D1、Pages、靜態資源等參考資料 | Cloudflare 官方（`632f781`） | Apache-2.0 |
| 伺服器 | `workers-best-practices` | 寫或審 Workers 程式 | Cloudflare 官方（`632f781`） | Apache-2.0 |
| 伺服器 | `workers-development` | 本機開發、除錯、看 log | Cloudflare 官方（`632f781`） | Apache-2.0 |
| 部署 | `deploy-messy-pot` | 把測試版重新部署到 Cloudflare，或退回上一版；每次都要宇當場說可以。`.agents/skills/` 有一份指向它的短檔給 Antigravity | 本專案自己寫的 | 同本專案 |
| 店面建模 | `shop-modeling` | 做、重做或修改任何店面之前：共用零件、尺寸、牆的規則、檔案大小、匯出和檢查、交件清單。`.agents/skills/` 有一份指向它的短檔 | 本專案自己寫的 | 同本專案 |
| 文件 | `project-docs` | 讀寫任何 MD 之前：寫在哪一份、格式、封存、檢查程式。`.agents/skills/` 有一份指向它的短檔 | 本專案自己寫的 | 同本專案 |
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
- 所有 `blender-*`：`scripts/` 都是 Blender 內執行的 Python，會改動或另存 .blend、輸出 GLB 或圖片；`blender-core/scripts/run_in_blender.py` 會在本機啟動 Blender。沒有網路連線
- `threejs-gameplay-systems/scripts/create_threejs_game.py`（複製範本到新資料夾，`--force` 會覆蓋同名檔）；範本 `assets/threejs-vite-game/` 需要 `npm install`
- `threejs-qa-release/scripts/inspect-threejs-canvas.mjs`（用本機 Playwright 截圖並寫報告；缺瀏覽器時會提示安裝 Chromium）
- `threejs-game-director/scripts/check_evidence.py`（檢查證據清單檔，只讀寫本機檔案）
- `plinkfx`（`npx plinkfx ...` CLI：會執行本機套件渲染或量測 WAV）

## 評估過但沒有安裝
| Skill | 原因 |
|---|---|
| `elevenlabs/skills` sound-effects（官方，MIT） | 需要 ElevenLabs API 金鑰，可能要付費方案，且 SKILL.md 會要求執行登入指令。需要用 AI 生成音效時再加，屆時由宇決定帳號與金鑰 |
| Phaser 相關 skill | 已改用 3D，不採用 2D 引擎 |
| `pixijs`、`pixijs-sound`、`pixijs-3d`（PixiJS 官方） | 原本裝了前兩個，2026-12-22 改用 3D Three.js 後移除（[ADR-0006](../../docs/decisions/0006-3d-threejs-blender.md)） |
| 官方 Three.js 或 Blender skill | 2026-12-23 查過，Three.js 與 Blender 基金會都沒有官方 skill，所以改用上面兩個社群來源（MIT、內容完整、有測試） |
| `threejs-3d-generator`、`threejs-image-generator`、`threejs-audio-generator`（majidmanzarpour） | 需要 Tripo、Gemini、ElevenLabs 的 API 金鑰，會上傳資料到付費服務；本專案的模型自己用 Blender 做，不接金鑰 |
| `threejs-aaa-vfx-builder`（majidmanzarpour） | 偏戰鬥、法術、爆炸特效，不符合可愛廚房的風格；需要時再評估 |
| `threejs-game-director` 的 `probe_asset_credentials.sh` | 會載入使用者 shell 設定檔檢查上述金鑰，用不到所以沒複製 |
| `blender-addon-development` | 寫 Blender 外掛用，會另外啟動 Blender 打包；本專案用不到 |
| 其他 blender skill（sculpting、texture-baking、facial-shapekeys、clothing、hair-grooming、simulation、geometry-nodes、environment-kits、gaussian-splats、lighting-lookdev、camera-framing、rendering、compositing、video-editing、weather-fx、pipeline-automation） | 低面數公仔與廚房道具用不到；之後要做表情、烘焙貼圖或宣傳圖時再加 |
| 兩個 repo 的安裝腳本、CLI、外掛設定、文件網站、測試與 `agents/`（Codex 用設定） | 只複製 skill 本身與授權檔 |
| game-creator 的其他 skill（phaser、add-multiplayer 等） | 偏向它自己的工具鏈與變現平台，不符本專案架構 |
| Cloudflare 其他 skill（agents-sdk、sandbox、email 等） | 本專案用不到 |
| 文件與 git 流程 skill | 沒找到權威來源；文件分層已由 AGENTS.md 與 docs/ 結構處理 |

## 更新方式
從上表來源重新複製整個資料夾，保留授權檔，更新表中 commit，並同步 [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md)。
