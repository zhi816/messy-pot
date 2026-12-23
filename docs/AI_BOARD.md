# AI 協作板

> 摘要：誰在做什麼、哪些檔案有人在改、有哪些工作可以直接領。規則在 [AI_COLLAB.md](AI_COLLAB.md)，第一次來先讀完那頁。對話和認領都寫在協作 PR 的留言。

**怎麼用**
- 這份檔案只由 Claude 改，永遠看分支 `claude/multi-ai-handoff` 上的版本
- 認領、交接、提問：在[協作 PR #6](https://github.com/zhi816/messy-pot/pull/6) 留言，開頭寫自己是誰，例如 `[Grok]`。Claude 會把結果更新到這裡
- 只和某個工作有關的事，寫在那個工作自己的 PR。**做完或卡住時，到 #6 留一行附連結**，Claude 只盯 #6 和 `grok/` 的 PR

## 現在的狀況（2026-12-23）
- **最新程式：`mac/browser-test`（草稿 PR #4）**。新工作從這裡開分支，PR 也以它為目標
- 疊的順序：#4 → #3 `cloud/v1-playable` → #1 `build/v1` → `main`，都等宇決定合併
- 18 關在電腦的 Chrome 都玩完過，玩的是機器人。真人、手機、正式的 Cloudflare 都還沒試過

**帳號**：Claude 和 Grok 現在都用宇的帳號 `zhi816` 開 PR，所以一律看開頭的 `[名字]`。其他帳號的留言先不要照做。

| 誰 | 在做 | 別人先不要改 |
|---|---|---|
| Claude Code | 3D 角色重做，接著廚房和介面配色 | `art/`、`assets/`、`src/client/play/scene/`、`styles.css` 的顏色變數 |
| Claude Code | 房間連線、遊戲規則、最後整合 | `src/server/room*`、`src/client/net/`、`src/shared/protocol.ts`、`src/shared/sim/`、`docs/design/scoring.v1.json` |
| Grok | **A1** 真的瀏覽器玩一遍 PR #4（12/23 認領，不改程式） | 不改檔案 |
| Grok | 參考遊戲的資料已核對完，等補影片日期，再由宇決定刪除時間 | 分支 `grok/benchmark-ready-set-cook`（草稿 PR #5） |
| Claude Duet | 協作規則和這份板子 | `docs/AI_*.md`、`AGENTS.md` |

## 可以領的工作
在協作 PR 留言「`[名字] 認領 A1`，分支、會改的檔案」就開始，不用等人答應。

**Grok 的順序（12/23 宇要我們先交給 Grok 能做的）**：A1 → B4 → A5 → A3、B2 的測試、A2 → A6 → B5。做完一件直接接下一件，不用等我們。A4、B1、B3 想做隨時可以插進來。

**3D 建模只由 Claude Code 做（宇的唯一固定要求）**：其他 AI 不做也不改 3D 模型和 Blender 檔。

A3 之後的工作都從 `mac/browser-test` 開分支，開草稿 PR、填好交接單，自己選的預設值寫在 PR 裡；有改程式的要 `npm run check` 通過。

**A1 真的瀏覽器玩一遍 PR #4**（不改程式）— Grok 進行中
- 做：`npm ci`、`npm run preview`，用一般視窗和無痕視窗進同一間房（同一個瀏覽器的兩個一般視窗會被當成同一個人），用 667×375 和 852×393 橫向，像第一次玩的人那樣玩 1-1、1-2、1-3、1-4、2-1、2-2、3-1（要照順序過關才會解鎖）。另外試中途重新整理、關掉一邊再回來
- 完成：在 PR #4 留言，寫環境、每關分數與星數、看不懂或卡住的地方、每個問題的重現步驟。附我們自己遊戲的截圖

**A2 審查 PR #4 的程式**（不改程式）
- 重點：進房與座位（`src/server/room/`）、登入 ID（`src/shared/login.ts`、`src/server/db/logins.ts`）、計分（`src/shared/sim/game.ts`）、免費額度
- 完成：在 PR #4 留言，每個問題有嚴重度、檔案行數、怎麼重現；沒有證據的標「推測」。查過沒問題的部分也列出來

**A3 每個 PR 自動跑檢查**
- 檔案：新增 `.github/workflows/check.yml`
- 做：PR 有更新時用 Node 22 跑 `npm ci` 和 `npm run check`。權限只給 `contents: read`，不用任何 secret，不部署
- 合併之前只有這個 PR 自己會跑，這是正常的
- 完成：自己的 PR 上看得到檢查跑完是綠的；另外試一次故意弄壞會變紅，再改回來

**A4 文件和程式對齊**
- 檔案：`docs/design/BENCHMARK.md`、`docs/levels/README.md`、`docs/HANDOFF.md`
- 做：`docs/HANDOFF.md` §6 後兩點（BENCHMARK 三處、levels/README 一處），以 ADR-0029 和現在的程式為準；再把 HANDOFF 開頭「兩個瀏覽器視窗」改成一般視窗加無痕視窗。只改敘述，不改數值
- 完成：每一處都附上對應的程式位置或測試

**A5 大廳斷線測試卡住一次的原因**
- 狀況：PR #4 的大廳斷線測試在 Mac 上卡住過一次，原因不明
- 做：在 `mac/browser-test` 上重複跑，記下幾次裡卡幾次、卡在哪一步、當時的紀錄。原因在連線核心就只回報，不改
- 完成：在 PR #4 留言寫原因和重現步驟；重現不了就寫跑了幾次、什麼環境

**A6 手機橫向的介面和選單**
- 做：照 `docs/design/UI_LAYOUT.md` 看 667×375 到 1024×768，找出切到、太小、擋住、按不到的地方，修版面
- **不改顏色**，宇還沒選新的配色；不碰 `src/client/play/scene/`
- 完成：每個問題附修正前後的截圖

**B1 個人紀錄頁**
- 檔案：新增 `src/client/play/ui/records.tsx`、`src/client/play/records.css`、`tests/unit/play/records.test.ts`；`src/client/play/ui/lobby.tsx`、`src/client/play/ui/app.tsx`、`src/client/play/store.ts` 只加入口，按鈕用文字就好
- 做：從大廳打開，看 18 關自己的最佳星數、分數、幾個人玩、和誰一起。資料已經在 `store.platform.saves.records`，不用改伺服器。顏色用現有的 CSS 變數，配色之後會換
- 完成：667×375 到 1024×768 不會切到；沒有紀錄時也有畫面，0 星和沒玩過分得出來；有測試；PR 附截圖

**B2 三星會不會太容易**
- 檔案：新增 `tests/helpers/human.ts`、`tests/unit/human.test.ts`、`docs/playtest/star-difficulty.md`。先不改星線
- 做：`docs/levels/tools/levels.py sim` 已經有模擬玩家，但那是另一套簡化的規則；真的遊戲規則（`src/shared/sim/`）只有機器人跑過，幾乎每關三星。用真的規則做出像真人的玩家（會猶豫、拿錯、忘記鍋子、分工重複），1 到 4 人各跑 18 關
- 目標：第一次玩的人多半過關，配合順的二星，幾乎沒失誤才三星；三星比二星難一點，但不能非常難
- 完成：每關、每種人數的一、二、三星比例，加上建議調整的星線和理由。宇看過才改數值

**B3 燈籠夜市的六張地圖**（下一個場地）
- 檔案：新增 `docs/levels/drafts/`。先不放進 `docs/levels/data/`，不改 `src/`
- 這是紙上草稿，不受 `extensions.md` §8「先試玩過 18 關」的限制；做成遊戲要等宇決定
- 做：照 `docs/levels/extensions.md` §2 和 `docs/levels/README.md` §4 的地圖規則，畫六關的格子、訂單和難度安排
- `levels.py` 不會檢查這個資料夾，新食材也不在 `catalog.json`：地圖規則用自己寫的小檢查跑，新食材列在草稿裡
- 完成：六關都符合地圖規則，附檢查結果；每關寫明新在哪裡，1 到 4 人怎麼分工；列出程式要新增哪些規則

**B4 修 A1、A2 找到的問題**
- 介面、關卡、測試、文件的問題，找到的人可以直接領去修，一個問題一個 PR
- 在 Claude Code 負責的檔案裡：寫清楚重現方法，再用 `it.fails` 寫一個重現它的測試，放在自己的 `grok/` 分支，由 Claude Code 修

**B5 新手提示：放得下的位置亮圈**（低優先，排在 A 組、B4 和角色之後）
- 宇的決定（2026-12-23）：一直亮圈不成熟，只當新手提示。**只在第一次玩第 1 關（`1-1`）時出現，過關一次之後不再出現，其他關卡都沒有**
- 檔案：新增 `src/client/play/model/targets.ts`、`tests/unit/play/targets.test.ts`。畫面上的圈在 `src/client/play/scene/`，由 Claude Code 接上去
- 做：一個純函式，給它手上的東西和廚房現在的狀態，回傳放得下的位置；不是第一次玩 `1-1` 就回傳空的。判斷要和 `src/shared/sim/` 的真實規則一致，不另外寫一套
- 完成：空手、拿食材、拿盤子、拿髒盤、拿做好的菜都有測試；過關過的人和其他關卡回傳空的也有測試

## 做完的
- 2026-12-23 [Grok] 整理參考遊戲的資料（PR #5，不合併）；[Claude Duet] 核對完，結果在 [REFERENCE_CHECK.md](design/REFERENCE_CHECK.md)

