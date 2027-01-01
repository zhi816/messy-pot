# AGENTS.md — messy-pot（一鍋亂）

> **開工前必讀 [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md)**：宇要的是什麼。和其他文件不同時，以它為準。
>
> **讀寫任何 MD 之前**：先 `git fetch`，讀 `git show origin/claude/multi-ai-handoff:.claude/skills/project-docs/SKILL.md`，照它的位置和格式寫。回報第一行寫「已讀 project-docs」，並列出改了哪些 MD。寫完跑 `node scripts/check-docs.mjs`，沒過不能交件（宇 2026-12-29）。
>
> **開工三步**：讀完需求 → 用自己的話寫出理解的需求（寫在 PR 說明或自己那塊的 README，10 行以內）→ 再動手。
>
> **Claude Code 用哪個模型**：美術（3D 建模、介面設計）用 Opus 5.6「超高」，其他一律 Sonnet 5.6「高」，由宇在對話裡切換（宇 2026-12-26）。
>
> **改程式的**：照 [docs/tech/CODE_STYLE.md](docs/tech/CODE_STYLE.md)（東西放哪、先用現成的、新增一關改哪裡、不寫單關補丁）。
>
> **做 3D 建模的**：接著讀 [docs/art/MODELLING_TEAM.md](docs/art/MODELLING_TEAM.md)，看誰做哪一類、哪些檔案不能同時改。做店面另外照 [shop-modeling](.claude/skills/shop-modeling/SKILL.md)。
>
> **現在誰在做什麼**：看 `git show origin/claude/multi-ai-handoff:docs/LEAD_LOG.md` 的「現在進行中」。交接文件（LEAD_LOG、LEAD）只在那條分支上改，不要放進程式分支。
>
> 給 AI 助手與開發者的入口。先讀這頁，需要細節時再依下表打開對應文件，不要一次全讀。

## 專案一句話
1–4 位好友在手機橫向網頁上合作經營混亂廚房的原創多人遊戲，以商業品質標準開發。

## 技術棧（已定案）
- 前端：Three.js 3D＋Preact 介面，Vite 建置（素材 Blender → GLB），手機橫向為主
- 連線：一個 Cloudflare Worker 提供網頁、API 和房間（每個房間一個 Durable Object，WebSocket，伺服器權威）
- 存檔：Cloudflare D1，訪客匿名 ID，可設登入 ID（沒有密碼，見 [ADR-0024](docs/decisions/0024-login-id.md)）
- 語言：TypeScript（嚴格模式），前後端共用 `src/shared`

## 指令
需要 Node 22.19 以上。

| 指令 | 用途 |
|---|---|
| `npm ci` | 安裝套件 |
| `npm run dev` | 本機開發：前端 <http://localhost:5173>、伺服器 8787，改檔即時更新；可用 `WEB_PORT`、`PORT` 環境變數換埠，埠被占用時直接報錯不自動換埠 |
| `npm run preview` | 用正式建置在本機跑完整遊戲（<http://localhost:8787>）；可用 `PORT` 環境變數換埠 |
| `npm run check` | 格式、型別、單元與伺服器測試、建置、大小檢查；提交前必跑 |
| `npm run test:e2e` | 兩個瀏覽器實測同一房間（需要電腦上有 Google Chrome） |
| `npm run check:level -- 2-3`、`check:merge`、`check:deploy` | 照階段跑，不重複測（[REGRESSION](docs/REGRESSION.md)「各階段跑什麼」） |
| `npm run deploy` | 部署（要先照 [HANDOFF](docs/HANDOFF.md) 登入；只有宇能做） |

## 程式地圖
| 路徑 | 內容 |
|---|---|
| `src/shared/` | 前後端共用：格子、尋路、移動、協定、食譜、關卡 |
| `src/shared/sim/` | 遊戲規則與模擬（`Game`），只依 tick 前進 |
| `docs/design/scoring.v1.json` | 所有玩法數值，改平衡只改這裡 |
| `src/server/` | Worker 路由、房間 Durable Object、D1 存檔 |
| `src/client/net/` | 連線、對時、預測、重連、弱網路模擬器 |
| `src/client/platform/` | 平台介面層：身分、邀請、存檔 |
| `src/client/play/` | 遊戲畫面：3D 場景 `scene/`、介面 `ui/`、不碰瀏覽器的計算 `model/` |
| `src/client/render/`、`ui/`、`audio/` | 3D 畫面、介面、音效 |
| `tests/` | 單元、伺服器、瀏覽器測試；`helpers/bot.ts` 是會做菜的機器人 |

## 必守規則
1. **全部原創**：遊戲名稱、角色、關卡、美術、音樂、文字都自己做，不使用其他遊戲的素材。可以參考現有 IP，但不能明顯照抄或做得一模一樣（[REQUIREMENTS §5](docs/REQUIREMENTS.md)）。見 [ADR-0004](docs/decisions/0004-original-ip-only.md)。
2. **伺服器權威＋弱網路優先**：客戶端只送意圖，結果一律由房間的 Durable Object 決定；任何連線相關改動都要過 [NETWORK.md](docs/tech/NETWORK.md) 的弱網路測試情境。見 [ADR-0005](docs/decisions/0005-network-robustness.md)。
3. **文件內容用繁體中文，檔名用英文。** 每份文件開頭先寫 2–3 行摘要。
4. 做了決定就寫一份 ADR；做了改動就更新 `CHANGELOG.md`；工作紀錄寫進 `docs/devlog/`。
5. `.claude/skills/` 裡的腳本執行前要先問過宇。
6. 分支與發佈流程尚未定；有疑問就先問宇。

## 文件地圖（需要時才讀）
| 文件 | 什麼時候讀 |
|---|---|
| [docs/design/GDD.md](docs/design/GDD.md) | 要做玩法、操作、房間、存檔、角色相關功能時 |
| [docs/design/BENCHMARK.md](docs/design/BENCHMARK.md) | 要做操作、工作站、計分、計時、難度、星數、紀錄時（玩法最低標準與 v1 起始數值） |
| [docs/design/COMPARISON.md](docs/design/COMPARISON.md) | 想知道知名同類遊戲怎麼做、我們要採用和避開什麼（評分、難度、關卡變化）時 |
| [docs/levels/README.md](docs/levels/README.md) | 要設計或實作關卡時（之後的場地在 `extensions.md`） |
| [docs/art/ART_BIBLE.md](docs/art/ART_BIBLE.md) | 要做任何角色、場景、食材、介面素材時 |
| [docs/design/UI_LAYOUT.md](docs/design/UI_LAYOUT.md) | 要做任何畫面版面、按鈕、觸控時（手機橫向最優先） |
| [docs/design/UI_V2_SPEC.md](docs/design/UI_V2_SPEC.md) | 要改介面外觀或進遊戲流程時（介面重做規格，版面宇已同意、配色未定） |
| [docs/art/MODELLING_TEAM.md](docs/art/MODELLING_TEAM.md) | 要做 3D 建模時（分工、開工流程、共用檔案） |
| [docs/art/FOOD_MODELS_NEEDED.md](docs/art/FOOD_MODELS_NEEDED.md) | 要做食物模型時（還缺哪些、模型名稱、程式 key） |
| [docs/tech/ASSETS.md](docs/tech/ASSETS.md) | 要建模、匯出、載入 3D 素材，或檢查檔案大小時 |
| [docs/tech/ARCHITECTURE.md](docs/tech/ARCHITECTURE.md) | 要寫前端、伺服器、通訊協定或資料庫時 |
| [docs/tech/CODE_STYLE.md](docs/tech/CODE_STYLE.md) | 要寫或改任何程式、新增一關時 |
| [docs/tech/REFACTOR_PLAN.md](docs/tech/REFACTOR_PLAN.md) | 要整理或拆分現有程式時 |
| [docs/tech/NETWORK.md](docs/tech/NETWORK.md) | 要寫連線、同步、預測、重連，或測試弱網路時 |
| [docs/decisions/](docs/decisions/README.md) | 想知道某件事為什麼這樣定，或要推翻一個決定時 |
| [docs/ROADMAP.md](docs/ROADMAP.md) | 想知道下一步做什麼、還有哪些待辦時 |
| [docs/HANDOFF.md](docs/HANDOFF.md) | 要部署，或想知道還有什麼等宇處理時 |
| [docs/playtest/](docs/playtest/2026-12-23.md) | 想看實際畫面、每一關在瀏覽器玩過的結果時 |
| [docs/devlog/](docs/devlog/README.md) | 想知道最近做了什麼時 |
| [docs/ISSUES.md](docs/ISSUES.md) | 想知道宇試玩遇到哪些問題、修到哪、誰在做時（修好並確認的在 [ISSUES_CLOSED.md](docs/ISSUES_CLOSED.md)） |
| [docs/RELEASES.md](docs/RELEASES.md) | 想知道線上是哪一版、每一版改了什麼，或要定新版本號時 |
| [deploy-messy-pot](.claude/skills/deploy-messy-pot/SKILL.md) | 宇說要部署、更新線上版或退回上一版時（每次都要宇當場說可以） |
| [CHANGELOG.md](CHANGELOG.md) | 發佈或合併改動時 |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | 加入任何第三方程式、字型、素材時 |
| [docs/art/ASSET_REGISTER.md](docs/art/ASSET_REGISTER.md) | 每加一個會發佈的素材時（必填） |
| [.claude/skills/README.md](.claude/skills/README.md) | 要找適合的 skill、或想知道來源與授權時 |

## 可用的 skills
完整索引（用途、來源、授權）見 [.claude/skills/README.md](.claude/skills/README.md)。快速對照：
- 美術：`canvas-design`、`algorithmic-art`
- UI：`frontend-design`、`ui-ux-pro-max`
- 做一間店：`shop-modeling`（本專案的做法，優先於下面的通用 skill）
- 3D 建模與匯出：`blender-core`（入口）、`blender-hardsurface-modeling`、`blender-pbr-materials`、`blender-character-rigging`、`blender-animation`、`blender-export-pipelines`、`blender-game-optimization`、`blender-asset-qa` 等
- Three.js 遊戲：`threejs-game-director`（入口）、`threejs-gameplay-systems`、`threejs-aaa-graphics-builder`、`threejs-game-ui-designer`、`threejs-debug-profiler`、`threejs-qa-release`
- 音效：`game-audio`（Web Audio 程式合成）
- 伺服器與部署：`durable-objects`、`cloudflare`、`workers-best-practices`、`workers-development`、`cf-cli`、`wrangler`
- 測試：`playwright-cli`、`webapp-testing`
- 效能與品質：`performance`、`core-web-vitals`、`web-perf`、`accessibility`、`best-practices`、`web-quality-audit`

## 回歸防線（regression-guard）

修一個問題就要加一個抓得到它的測試，並更新 [docs/REGRESSION.md](docs/REGRESSION.md) 對照表；對照表有缺就不能部署。快速測試進 npm run check，慢速進 npm run check:full；部署前這份程式要完整通過過一次並回報總時間。改單一關卡、合併、部署各跑什麼，見那一份的「各階段跑什麼」。
