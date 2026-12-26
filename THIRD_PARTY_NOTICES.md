# Third-Party Notices — 第三方授權聲明

> 摘要：列出 repo 中所有非原創內容的來源與授權。分成開發用的 AI skills 與工具（不會打包進遊戲），以及隨遊戲發佈的程式庫。加入任何第三方程式、字型、圖片、音效前，先在這裡登記並確認可商用。

## 開發工具（不隨遊戲發佈）
`.claude/skills/` 下的 AI 開發技能，每個資料夾內都保留上游授權檔。完整清單、用途與 commit 見 [.claude/skills/README.md](.claude/skills/README.md)。

| 來源 | Skills | 版權 | 授權 | 授權檔 |
|---|---|---|---|---|
| [anthropics/skills](https://github.com/anthropics/skills) | frontend-design、canvas-design、algorithmic-art、webapp-testing | Anthropic | Apache-2.0 | 各資料夾 `LICENSE.txt` |
| canvas-design 內附字型 | `canvas-design/canvas-fonts/` | 各字型作者 | SIL OFL 1.1 | `*-OFL.txt` |
| [cloudflare/skills](https://github.com/cloudflare/skills) | durable-objects、cloudflare、cf-cli、wrangler、workers-best-practices、workers-development、web-perf | Cloudflare | Apache-2.0 | 各資料夾 `LICENSE`（複製自上游根目錄） |
| [microsoft/playwright-cli](https://github.com/microsoft/playwright-cli) | playwright-cli | Microsoft | Apache-2.0 | `LICENSE` |
| [addyosmani/web-quality-skills](https://github.com/addyosmani/web-quality-skills) | accessibility、performance、core-web-vitals、best-practices、seo、web-quality-audit | Addy Osmani | MIT | `LICENSE` |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | ui-ux-pro-max | Next Level Builder | MIT | `LICENSE` |
| [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | blender-core、blender-export-pipelines、blender-game-optimization、blender-character-rigging、blender-animation、blender-hardsurface-modeling、blender-pbr-materials、blender-stylized-npr、blender-asset-qa、blender-retopology-uv、blender-scene-setup | EL4CTEO | MIT | 各資料夾 `LICENSE`（複製自上游根目錄） |
| [majidmanzarpour/threejs-game-skills](https://github.com/majidmanzarpour/threejs-game-skills) | threejs-game-director、threejs-gameplay-systems、threejs-aaa-graphics-builder、threejs-game-ui-designer、threejs-debug-profiler、threejs-qa-release | Majid Manzarpour | MIT | 各資料夾 `LICENSE`（複製自上游根目錄） |
| [playableintelligence/game-creator](https://github.com/playableintelligence/game-creator) | game-audio | OpusGameLabs | MIT（依上游 README；上游無 LICENSE 檔） | `LICENSE-NOTE.md` |

## 遊戲內容（隨遊戲發佈）
打包進前端的程式庫，授權全文放在網站的 `/licenses.txt`。

| 套件 | 版本 | 用途 | 版權 | 授權 |
|---|---|---|---|---|
| [three](https://github.com/mrdoob/three.js) | 0.188.0 | 3D 繪圖 | © 2010-2026 three.js authors | MIT |
| [preact](https://github.com/preactjs/preact) | 11.3.0 | 介面 | © 2015-present Jason Miller | MIT |
| [@preact/signals](https://github.com/preactjs/signals)、@preact/signals-core | 2.12.0、1.15.0 | 介面狀態 | © 2022-present Preact Team | MIT |
| [Chiron GoRound TC 昭源環方](https://github.com/chiron-fonts/chiron-go-round-tc) | npm `@expo-google-fonts/chiron-goround-tc` 0.4.3 | 介面字型，只留用得到的字（`scripts/font-subset.sh`） | © 2025 The Chiron GoRound TC Project Authors | SIL OFL 1.1，全文在 `src/client/play/fonts/OFL.txt` |

背景音樂（`assets/music/`）是本專案原創的曲子，用 CC0 1.0 的真樂器錄音做成：[VCSL](https://github.com/sgossner/VCSL)、[VSCO-2-CE](https://github.com/sgossner/VSCO-2-CE)、karoryfer 的 [sneakybass](https://github.com/sfzinstruments/karoryfer.sneakybass)、[shinyguitar](https://github.com/sfzinstruments/karoryfer.shinyguitar)、[big-rusty-drums](https://github.com/sfzinstruments/karoryfer.big-rusty-drums)。CC0 不要求標示，這裡列出方便查。

模型、圖示、音效都是本專案自己製作，除了字型和上面的樂器錄音沒有第三方素材，見 [ASSET_REGISTER.md](docs/art/ASSET_REGISTER.md)。

## 建置與測試工具（不隨遊戲發佈）
vite、vitest、typescript、wrangler、@cloudflare/vitest-plugin、@playwright/test、@biomejs/biome、concurrently 及型別套件，只在開發時使用，版本見 `package.json`。
