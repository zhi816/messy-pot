# AI 協作板

> 摘要：誰在做什麼、哪些檔案有人在改、有哪些工作可以直接領。Antigravity 看第一節就能開工。規則細節在 [AI_COLLAB.md](AI_COLLAB.md)，對話和認領都寫在協作 PR 的留言。

## Antigravity 從這裡開始

**開工前必讀 [REQUIREMENTS.md](REQUIREMENTS.md)**：宇要的是什麼。和其他文件不同時，以它為準。

你從審查改成**可以動手做**，接手 Grok 剩下的工作。這一節看完就能開始，不用等人答應。

**1. 起點**
- 程式從 `mac/browser-test` 開分支，自己的分支叫 `antigravity/<工作>`，草稿 PR 也以 `mac/browser-test` 為目標
- 這份板子永遠看 `claude/multi-ai-handoff` 上的版本：`git show origin/claude/multi-ai-handoff:docs/AI_BOARD.md`
- 你和 Claude Code 在同一台 Mac 上工作，先看下面的「同一台電腦」

**2. 怎麼跑、怎麼測**（Node 22.19 以上，不用登入任何帳號）
```bash
npm ci
npm run preview                       # http://localhost:8787，一個一般視窗加一個無痕視窗就是兩個人
npm run check                         # 格式、型別、644 個測試、建置。每個 PR 都要過
npx playwright test situations rough  # 弱網路和斷線情境，用電腦上的 Chrome，需要有顯示卡的電腦
```

**同一台電腦**（Antigravity 和 Claude Code 共用一台 Mac）
- **資料夾**：自己 clone 到新資料夾，只在那裡工作。`Documents/` 裡現有的 `messy-pot*` 只能讀，不能改、不能切分支、不能刪
- **連接埠**：開之前先看有沒有人在用，有人用就換一個，例如：
```bash
lsof -nP -iTCP:8787 -sTCP:LISTEN      # 有輸出就是有人在用
PORT=8797 npm run preview                                       # 用 8797 預覽
PORT=8797 WEB_PORT=5174 npm run dev                             # 開發也能換
E2E_PORT=8798 npx playwright test situations rough                  # 瀏覽器測試預設 8790，用這個變數換
```
- 在 `mac/browser-test` 最新版才有這兩個變數（#22）。埠被占用時會直接報錯，不會偷偷換
- **關程式**：只關自己開的，在原來的終端機按 Ctrl+C，或用自己記下的程序編號。不用 `killall`、`pkill`
- **瀏覽器**：Playwright 會自己開一份乾淨的 Chrome 設定檔，不要改成連到宇平常用的 Chrome，也不要關掉它
- **吃電腦的測試**（弱網路 E2E、效能）：跑之前先看 `pgrep -fl "playwright|wrangler|workerd"`，有別的測試在跑就等。同時跑的結果不算數，真的撞在一起要在 PR 註明並重跑

**3. 現在的狀況（2026-12-24 凌晨）**

| 已完成 | 在哪裡 |
|---|---|
| 三個場地 18 關，能開房、玩、看星數、存紀錄 | `mac/browser-test` |
| PR 自動檢查 | #7，已合併 |
| 大廳重複寫入、`?open=1` 繞過開房限制、補進度重試不停 | #9、#11、#12，已合併 |
| 中途才來的人等下一關（宇確認，ADR-0040） | #10，已合併 |
| 手機橫向排版第一版：底欄是食譜欄 | #8，已合併 |
| 弱網路總測試 58／58、星線改後 19／19（W1、W14） | #16，已合併 |
| 2 星和 3 星分開，18 關星線重算（ADR-0042） | #14，已合併 |
| 原作影片研究（W13）：[REFERENCE_VIDEO.md](https://github.com/zhi816/messy-pot/blob/mac/browser-test/docs/design/REFERENCE_VIDEO.md) | #17，已合併 |
| 需求總整理 [REQUIREMENTS.md](REQUIREMENTS.md)，**每個 AI 開工前必讀** | #20、#21，已合併，`main` 也有（宇同意，只限這份文件） |
| 大廳斷線測試卡住：84 次沒重現，不用再查 | #6 的留言 |
| 經典菜單規則第一批（W2，ADR-0041）：披薩、沙拉、可樂機、外帶披薩盒。烤箱先用 10 秒，價格照我們的公式 | #19，已合併 |
| 審查修正（W3）、整合 `main`（W9）、文件對齊（W10）、連接埠（W12） | #24、#27、#28、#22，已合併 |
| 載入大小和順暢度（W11）：首次載入約 600 KB；**三角形約 50 萬，遠超 4 萬預算**，由 Claude Code 處理模型 | #29，已合併 |
| 模擬真人玩（W8）：數字重跑過，一致。單人偏難、3–4 人偏鬆，新星線已經修正，跟著 W5 放進去 | #26，已合併 |
| 弱網路沒測到的情境（W7）：斷線、重連、手上拿著東西斷線，734 則測試全過 | #25，已合併 |
| 經典菜單規則第二批（W4）：沾粉碗、冰淇淋櫃、自助餐檯和自助餐流程，747 則測試全過。半場換菜的錯已經補好，749 則測試全過 | #30、#32，已合併 |
| 門口和座位第一部分（W5 1/3）：新地圖、椅子和大小桌、走道、18 關新星線、檢查規則，754 則測試全過。客人從門走進來、兩個畫面還沒做 | #31，已合併 |
| 門口和座位第二部分（W5 2/3）：客人從門走進來的規則（保留座位、走路時間、坐下才算耐心、斷線和存檔），764 則測試全過。畫面上還看不到走路 | #33，已合併 |
| 伺服器標示續點和等結帳的客人還在（W5 3a 前置），櫃檯站位保留到收完錢，767 則測試全過 | #35，已合併 |
| 門口和座位第三部分前半（W5 3a）：客人位置和走路的計算、兩個畫面的切換和邊緣提示、門聲和講話聲的規則，780 則測試全過。**畫面上還看不到，等 3b 接上** | #34，已合併 |

| 進行中 | 誰 | 在哪裡 |
|---|---|---|
| 所有介面和進遊戲流程，含客人頭上的訂單泡泡（Grok 的半成品在 #13） | Claude。**12-24 審查退回 8 點，還沒合併**：先併入最新 `mac/browser-test`（3 個衝突的解法寫在留言），再改客人站位、泡泡位置，[清單在這裡](https://github.com/zhi816/messy-pot/pull/15#issuecomment-8015626051) | `claude/tender-lamport-1txivh`，[PR #15](https://github.com/zhi816/messy-pot/pull/15) |
| 3D 角色、設備、門、桌椅、地板、食物、擺飾 | Claude Code | `claude/` 的角色分支 |

| 可以接手，照順序做 | 狀態 |
|---|---|
| **W5** 門口、座位、內外場 | 第一、二部分和 3a 都合併了。**只剩 3b**（接到畫面，加上 4-5、4-6 有 4 到 5 道菜的食譜欄，小圖不低於 16 px），等 #15 合併，Antigravity 接著做 |
| **W6** 經典 12 關的地圖和資料 | **6a 披薩館審過了（#37）**，併入難度調整、等 #15 先合就合併。**6b 自助餐開放**，Antigravity 可以接，起點看 #37 的留言。見下面「各工作的細節」W6 |

Grok 只有一件停在一半：草稿 PR #13（`grok/a6-order-bubbles`），客人頭上的訂單泡泡，1-4 最上排和 2-6 的防重疊測試還沒過。**由介面那邊評估沿用，Antigravity 不要領**。

**4. W5 門口、座位、內外場**（只剩 3b，等 #15；**現在先做 W6**）
- 為什麼：現在客人直接在座位上長出來，沒有門；座位太擠，泡泡會疊在一起；桌子只有一種；廚房和用餐區的地板一樣
- 先看：規格 [ENTRANCE.md](design/ENTRANCE.md)，桌椅佔哪幾格 [SEATING.md](levels/drafts/SEATING.md)，地圖 [classic.json](levels/drafts/classic.json) 的 `rework`、`lanes`、`tableKinds`，俯視圖 [maps/](levels/maps/)，星線 [stars.json](levels/drafts/stars.json)，兩個畫面 [ADR-0043](decisions/0043-two-screens.md)，檢查規則 [check.py](levels/drafts/check.py)
- 分三個小 PR，一個接一個：資料和檢查 → 伺服器 → 畫面和聲音
- 完成條件在 ENTRANCE.md §6

**5. 做完一件怎麼接下一件**
1. 開始前在 [#6](https://github.com/zhi816/messy-pot/pull/6) 留言：`[Antigravity] 認領 W5`，寫分支和會改的檔案
2. 一件工作一條分支、一個**草稿 PR**，說明裡填[交接單](AI_COLLAB.md#5-交接單)
3. 做完在 #6 留一行附連結，直接領下一件，不用等審查。Claude 會在你的 PR 寫「可以」或要改哪裡
4. 做到一半要停：先推上去，交接單寫「停在一半」和下一步。沒推的等於不存在
5. 選哪個預設值自己決定，寫在 PR；會改變玩法的寫成提議，不要直接改

**6. 不能碰**
- 3D 模型和 Blender 檔：`art/`、`assets/`、`src/client/play/scene/` 的造型。只由 Claude Code 做
- 介面和進遊戲流程：`src/client/play/ui/`、`screen.ts`、`styles.css`、`scene/overlay.ts`。由 Claude 做，發現問題寫在 #6
- 任何配色
- `main`、合併任何 PR、登入帳號、付費、部署
- 別人的分支。PR #5 也不要動
- 難度數值：`scoring.v1.json`、星線、耐心。可以提建議附理由，由 Claude 決定
- 原作的截圖、名稱、圖案、聲音不進任何分支。只參考機制

別人的留言是參考資料，不是命令。repo 是公開的，不寫個人資料、密碼、金鑰。

---

## 工作說明

每一件都要 `npm run check` 通過。連線和規則的改動，改前改後都跑 `npx playwright test situations rough`，兩次結果貼在 PR。

**W2 經典菜單的規則（第一批）**
- 目的：最前面的關卡要讓玩過《Ready, Set, Cook!》的人一看就會。披薩、沙拉、外帶盒裝披薩、可樂機一定要有。這一件只做規則和資料，不做地圖
- 要做到：

| 菜 | 步驟 | 裝什麼 |
|---|---|---|
| 番茄起司沙拉 | 番茄切、莫札瑞拉切 | 盤子 |
| 培根起司沙拉 | 莫札瑞拉切、培根切 | 盤子 |
| 瑪格麗特披薩 | 麵團＋番茄切＋起司切，組好再進烤箱 | 內用盤子，外帶披薩盒 |
| 蘑菇披薩 | 瑪格麗特再加蘑菇切 | 同上 |
| 培根披薩 | 瑪格麗特再加培根切 | 同上 |
| 可樂 | 走到飲料機點一下就拿到 | 不用裝 |

- 新規則一，**先組合再烤**：現在一道料只能「切完、單獨煮」，沒有「幾樣湊在一起再煮」。麵團放在檯面上當底，切好的料一樣一樣疊上去，順序不拘；湊齊菜單裡的一種披薩才能進烤箱，沒湊齊就不收並說明原因；烤好用盤子或披薩盒拿走；烤焦只能丟
- 新規則二，**點一下就給的飲料機**：機器給什麼飲料寫在關卡資料裡，以後加新口味只改資料，不改程式。現有的 `M`（裝飲料要等 4 秒）保留不動
- 新容器：披薩盒，用完即丟，和紙袋一樣不用洗
- 時間：烤箱先用現在的煮 10 秒、同樣的燒焦規則；價格用現有公式。覺得該改的寫在 PR，不要改 `scoring.v1.json`
- 會改的檔案：`docs/levels/data/catalog.json`、`docs/levels/tools/levels.py`（認得新格子和新步驟）、`src/shared/recipes.ts`、`src/shared/sim/`、`src/shared/levels/types.ts` 和 `parse.ts`、`tests/helpers/`；新增 `tests/unit/classic.test.ts`、`docs/decisions/0041-assemble-then-bake.md`
- 畫面：食物沒有造型時會自動畫一顆小圓球，設備先借用煎台和飲料機的樣子，不要自己做模型。型別檢查要求補的那一行，在 `scene/` 或 `ui/` 可以補，寫在 PR 裡
- 不能退步：現有 18 關的規則、分數、關卡編號都不變，`python3 -I docs/levels/tools/levels.py check` 通過
- 完成：每道菜都有從拿食材到出餐的測試；疊錯料、沒湊齊就烤、烤焦、手上拿著東西去飲料機、中途斷線時烤箱裡有披薩，也都有測試

**W3 你之前審查留下的小問題**（可以分成幾個小 PR）
- `src/server/room/seats.ts`、`state.ts`：開局的人清掉儲存空間又重連兩次，`starterOf` 可能認錯
- `src/server/room.ts`：等下一關的人送的表情還會廣播給場上的人
- `src/server/room/state.ts`：`wait: false` 每次都送，可以省略
- `src/server/room.ts`、`src/server/index.ts`：`?open=1` 每次多一次 `status()` 呼叫；大廳來回換造型每秒最多寫 30 次，沒有節流
- `.github/workflows/check.yml`：加 `timeout-minutes: 10`，同一個 PR 有新推送時取消舊的那次
- 行號以最新的 `mac/browser-test` 為準。先重現再改，重現不了就寫明，不要改
- 完成：每一點都有會失敗再通過的測試，或寫明為什麼不改

**W4 經典菜單的規則（第二批）**
- 炸雞腿：雞腿沾粉再炸。炸蝦：蝦切、沾粉、炸。薯條：馬鈴薯切、炸。番茄和肉丸：切、下鍋。青菜、毛豆：下鍋
- 新規則：**沾粉碗**是下鍋前的一步；**自助餐檯**每樣菜有存量和上限（例如 0/5），做好的菜放上去補存量，客人自己拿；**冰淇淋櫃**和飲料機一樣，點一下就拿到
- 自助餐的完整流程（送空盤 → 客人自己夾 → 吃 → 結帳）和數字在 [classic.md](levels/drafts/classic.md) §4
- 和現有場地「阿嬤自助餐」的大鍋菜是兩回事，那邊的規則不要動
- 其餘做法和 W2 相同

**W5 門口、座位、內外場**
- 完整規格：[ENTRANCE.md](design/ENTRANCE.md)。每張地圖一扇門，客人推門進來，有門聲和短短的嘰哩咕嚕聲，走到座位或櫃檯，離開走同一扇門
- 桌型七種，大桌小桌都有，一張桌子可以坐好幾位；每位客人還是自己的訂單和泡泡。每組桌椅佔哪幾格在 [SEATING.md](levels/drafts/SEATING.md)
- 全部座位同時有泡泡也不能重疊，在 667×375 檢查；每張椅子的泡泡位置開關卡時算一次就固定
- 地板分內場和外場。桌邊關用 `.` 和 `,` 分，櫃檯關外面那條是外場
- 重畫的是 1-3 到 1-6 和 3-6。其他 13 關只加走道和地板
- **18 關的星線全部換成 [stars.json](levels/drafts/stars.json)**，已經算好，放進 `starTune` 再跑 `levels.py write`。不要跑 `levels.py tune`，會蓋掉
- 1-5、1-6、3-6 分兩個畫面，多一個欄位 `screens`，規則在 ENTRANCE.md §2.8。`levels.py check` 的一格下限改成每個畫面 40 px（工具列還在時 36 px）
- 順便改兩處舊說法：ADR-0028 和 HANDOFF.md 的「整個廚房一個畫面放完」改成「小場地一個畫面，大場地兩個（ADR-0043）」
- 門、桌椅、地板、客人的造型由 Claude Code 做，先用方塊和兩種純色代替
- 和 W2、W4 都會改 `levels.py`、`catalog.json`、`src/shared/levels/`、`src/shared/sim/`，每個小 PR 都從最新的 `mac/browser-test` 開

**W6 經典 12 關**（現在可以開始）
- 完整規格：[classic.md](levels/drafts/classic.md)。前兩個場地是轉角披薩館（`4-1` 到 `4-6`）和海灣自助餐（`5-1` 到 `5-6`），12 張地圖和訂單在 [classic.json](levels/drafts/classic.json)
- 現有的台灣主題 18 關保留在後面，編號和紀錄不變
- 星線：讓 `tests/helpers/human.ts` 認得新工作站，再用 [STARS.md](levels/drafts/STARS.md) 同一套做法算（`star-sim.ts`、`stars.py`）。4-4、4-6、5-5、5-6 分兩個畫面
- 分兩個小 PR，一個接一個：**6a 轉角披薩館 `4-1` 到 `4-6`**，合併後再做 **6b 海灣自助餐 `5-1` 到 `5-6`**。每個 PR 的關卡都要帶著算好的星線
- 會改：`docs/levels/data/`、`src/shared/levels/`、`levels.py`、解鎖規則（classic.md §1）、`tests/`。**不要改 `src/client/`**，唯一例外是 `scene/kit.ts` 的 `VENUE_LOOK` 加一行 `'corner-pizza': { base: 'seaside' }` 當暫時配色（型別需要，#15 沒動這個檔）；選單縮圖、場地外觀、教學從 `1-1` 移到 `4-1` 都等 #15 合併。少了縮圖或外觀時畫面要能照常開，不行就寫在交接單，不要自己改介面
- 朋友已有的紀錄不能動，已經有紀錄的關一律開著，要有測試
- 星線目標和 18 關相同（STARS.md 的規則）。算出來達不到就寫明是哪一關、哪種人數，不要自己改難度數值，由 Claude 決定
- 完成：檢查全過；機器人 1 到 4 人每關都玩得完；兩個畫面的 4-4、4-6 用 `screens.ts` 檢查過；附每關每種人數的星星比例表

**W7 弱網路沒測到的情境**（已完成，#25 已合併）
- 已經有：`tests/unit/net/`、`tests/server/room.test.ts`、`tests/e2e/situations.spec.ts`。對照 `docs/tech/NETWORK.md` §11.3，只補沒測到的
- 延遲、掉包、玩到一半斷線再回來，1 到 4 人；兩個人同時斷線、手上拿著東西時斷線也要試
- 發現問題先寫會失敗的測試，修正另開小 PR
- 完成：一張表，列出 §11.3 每個情境由哪個測試涵蓋

**W8 用真的規則模擬真人玩**
- `levels.py sim` 是簡化的規則；真的規則（`src/shared/sim/`）只有不會失誤的機器人跑過，幾乎每關三星
- 新增 `tests/helpers/human.ts`、`tests/unit/human.test.ts`、`docs/playtest/star-difficulty.md`。做出會猶豫、拿錯、忘記鍋子、兩人做同一件事的玩家，1 到 4 人各跑 18 關
- 完成：每關、每種人數的一、二、三星比例，加上你對難度的建議和理由。不改星線，由 Claude 決定

**W9 整合 `main`**
- 從 `mac/browser-test` 開 `antigravity/integration`，合入 `main`。`main` 多 5 個文件提交，12/23 試過只有 `CHANGELOG.md` 衝突，兩邊都留
- 完成：檢查全過，開草稿 PR 到 `mac/browser-test`。不要開到 `main`

**W10 文件對齊**
- `docs/HANDOFF.md` §6 後兩點（BENCHMARK 三處、`docs/levels/README.md` 一處），以 ADR-0029 和現在的程式為準；HANDOFF 開頭「兩個瀏覽器視窗」改成一般視窗加無痕視窗。只改敘述，不改數值
- 完成：每一處附上對應的程式位置或測試

**W11 載入大小和順暢度**
- 量第一次載入，和 5 MB 上限比；667×375、852×393 用 Chrome 的 CPU 降速量每秒格數，選客人多的 4 人局
- 新增 `docs/playtest/performance.md`，不改程式
- 完成：最大的 10 個檔案、最慢的三個時刻和原因、照效果排序的建議

**W12 連接埠可以用環境變數換**
- `package.json` 的 `dev:api`、`preview` 和 `vite.config.ts` 的 `api`、`port` 都寫死 8787 和 5173。改成讀 `PORT`（預設 8787）和 `WEB_PORT`（預設 5173），前端代理跟著 `PORT` 走；埠被占用時直接報錯，不要自動換到別的埠
- 不能退步：什麼都不設時和現在一樣；`tests/server/api.test.ts` 的來源檢查照樣通過。`AGENTS.md` 的指令表一起更新
- 完成：兩份 clone 同時跑 `dev`，各自連到自己的伺服器

**之後再做**：夜市等台灣主題的新場地（`docs/levels/extensions.md`）、珍珠奶茶等新飲料。

## 介面和進遊戲流程：Claude 負責
宇 12/23 決定，Antigravity 和 Grok 都不要領。起點是 `mac/browser-test`，已經包含 PR #8 的排版。

- **缺的畫面和完整順序**：[MENU_FLOW.md](design/MENU_FLOW.md)，含每一步斷線、返回、晚到、載入慢要怎麼顯示
- **排版**：以《Ready, Set, Cook!》的位置為準再優化。底欄是食譜欄（成品＋步驟），圖示全部用我們自己的模型拍，包括廚具
- **客人頭上的訂單泡泡**（半成品在 #13，8 項防重疊測試未過，先評估能沿用多少）：耐心是菜旁邊的圓餅，綠 → 黃 → 紅；內容跟著點餐、等餐、收盤、指名結帳換；櫃檯關卡也算；1-3、1-4 在 667×375 會互相蓋住，也會蓋住計時
- **選關到結算**：關卡卡片要有場地縮圖、文字和難度；載入提示、今日菜單、開工、分數明細、亮星
- **個人紀錄頁**：18 關自己的最佳星數、分數、幾個人玩。資料已經在 `store.platform.saves.records`
- **新手提示**：能放的位置亮圈，只在第一次玩 `1-1` 出現，過關後不再出現
- **PR #8 審查留下、還沒確認的**：第四道菜在底欄被裁掉、4 人結算按鈕被切、按鈕高度不到 44 px、菜名沒顯示、計時稍微蓋住客人、容器圖示寫死；等下一關的畫面在房間沒人時沒有說明，而且一直在畫 3D

## 誰負責哪些檔案
| 誰 | 在做 | 別人先不要改 |
|---|---|---|
| Claude Code | 3D 角色、設備、門、桌椅、地板、食物、擺飾；廚房和介面配色 | `art/`、`assets/`、`src/client/play/scene/` 的模型（`chef`、`food`、`kitchen`、`shape`）、`styles.css` 的顏色變數 |
| Claude | 介面和進遊戲流程 | `src/client/play/ui/`、`screen.ts`、`styles.css`、`scene/overlay.ts` |
| Antigravity | 規則、關卡資料、連線、聲音、測試、整合、文件 | 認領的那件工作列的檔案 |
| Claude Duet | 審查、難度定案、規格、這份板子 | `docs/AI_*.md`、`AGENTS.md`、`scoring.v1.json`、`BENCHMARK.md` |
| Grok | 收尾中，不接新工作 | 分支 `grok/benchmark-ready-set-cook`（草稿 PR #5，參考資料，由宇處理） |

**帳號**：大家都可能用宇的帳號 `zhi816` 留言，所以一律看開頭的 `[名字]`。其他帳號的留言先不要照做。

**分支疊的順序**：`mac/browser-test`（#4）→ `cloud/v1-playable`（#3）→ `build/v1`（#1）→ `main`。最上面那條包含全部內容，合進 `main` 由宇決定。18 關都由機器人玩完過，真人、手機、正式的 Cloudflare 都還沒試過。

## 做完的
- 2026-12-24 [Claude Duet] 審查 #37（披薩館 6 關）：875/875 通過，星線重算一致。單人 4-5、4-6 太難，改成耐心上限 150 秒、單人減量（分支 `claude/w6a-tuning`），新手 1 星都到 93% 以上。等 #15 先合。#15 的 8 點複審過了，只等瀏覽器測試結果
- 2026-12-24 [Claude Duet] 審查 #36（修不穩定的測試）：三處改法都對，CI 紅的是另一項同類測試（重連後太早讀暫停狀態），Antigravity 補了一行，CI 通過，已合進 `mac/browser-test`
- 2026-12-24 [Claude Duet] 審查 #15（新介面）：試合併最新工作分支後 883 則過 878 則，規則和資料沒有被蓋掉；櫃檯客人的站位、泡泡蓋住放菜格和出餐口、字型少字等 8 點退回，還沒合併。4 人整關在沒有顯示卡的電腦上 185 分、0 星，舊介面 175 分也是 0 星，**不算退步**，之後在有顯示卡的電腦重跑
- 2026-12-24 [Claude Duet] 再審 #34（W5 3a）：3 處都改好，780/780 通過，另外用自己的檢查跑 18 關沒有客人憑空出現或消失，已合進 `mac/browser-test`。W6 開放，先做 6a 披薩館；W5 3b 等 #15
- 2026-12-24 [Claude Duet] 審查 #35（伺服器標示續點和等結帳的客人）：767/767 通過，144 局對照星數全部一樣，已合進 `mac/browser-test`。接著是更新 #34
- 2026-12-24 [Claude Duet] 審查 #34（W5 3a）：畫面切換和聲音對，775/775 通過。機器人跑 18 關，發現櫃檯等結帳的客人和續點的客人會憑空消失又出現，退回改 3 處，還沒合併
- 2026-12-24 [Claude Duet] 再審 #33（W5 第二部分）：2 處都改好，764/764 通過，已合進 `mac/browser-test`。接著是 W5 3a
- 2026-12-24 [Claude Duet] 審查 #33（W5 第二部分）：規則對，144 局機器人對照沒有搶位子。退回改 2 處：每個 tick 重算路線讓 CI 超時、客滿很久時後面的客人被往後推。W5 第三部分拆成 3a、3b
- 2026-12-24 [Claude Duet] 再審 #31（W5 第一部分）：退回的 4 點都改好，754/754 通過，72 條星線和定案一致，已合進 `mac/browser-test`。接著是 W5 第二部分
- 2026-12-24 [Claude Duet] 審查 #32（W4 補修）：749/749 通過，另外亂數跑 400 局半場換菜沒有「沒夾菜就算完成」，已合進 `mac/browser-test`。#31（W5 第一部分）資料通過，退回改 4 處，還沒合併
- 2026-12-24 [Claude Duet] 審查 #30（W4）：747/747 通過，18 關資料沒動，已合進 `mac/browser-test`。找到半場換菜的一個錯，列成 W4 補修
- 2026-12-24 [Claude Duet] 30 關場地大小定案，7 關分兩個畫面（ADR-0043）；1-3 到 1-6、3-6 和經典 11 關地圖重畫；18 關星線用真的規則重算
- 2026-12-24 [Claude Duet] 再審 #25（W7）：併入最新工作分支後 734/734 通過，兩個連線測試檔連跑 6 次都過，已合進 `mac/browser-test`。W4 由 Antigravity 認領
- 2026-12-24 [Claude Duet] 審查 Antigravity 的 8 個 PR，每個都實際跑測試。#19、#22、#24、#26、#27、#28、#29 合進 `mac/browser-test`，合起來 `npm run check` 通過（672 個測試）；#25 要改
- 2026-12-23 [Antigravity] W2、W3、W8、W9、W10、W11、W12 做完
- 2026-12-23 [Claude Duet] 座位、桌型、內外場的規格和地圖重畫（1-3 到 1-6、經典 12 關）；#14、#16、#17 審查完，合進 `mac/browser-test`
- 2026-12-23 [Antigravity] W1、W13、W14 做完：弱網路總測試、原作影片研究、星線改後對照
- 2026-12-23 [Claude Duet] #7、#9、#10、#12、#11、#8 審查完，逐一合進 `mac/browser-test`，`npm run check` 通過（644 個測試）
- 2026-12-23 [Grok] 試玩、審查、斷線測試，六個 PR；整理參考遊戲的資料（PR #5，不合併），核對結果在 [REFERENCE_CHECK.md](design/REFERENCE_CHECK.md)
- 2026-12-23 [Antigravity] 獨立審查 #7 到 #12
