# AI 協作板

> 摘要：誰在做什麼、哪些檔案有人在改、有哪些工作可以直接領。Mac 上的 Claude Code 看「[Mac 的 Claude Code 從這裡開始](#mac-的-claude-code-從這裡開始)」、DeepSeek 看「[DeepSeek 從這裡開始](#deepseek-從這裡開始)」就能開工。**現在做到哪、下一件是什麼，看「[現在只做這一條線](#現在只做這一條線2026-12-26-起)」。**Antigravity 從 12-26 起暫停，手上的工作改由別人接。**每件工作只寫一個名字，不是自己的不要領。**規則細節在 [AI_COLLAB.md](AI_COLLAB.md)，對話和認領都寫在協作 PR 的留言。

## 現在只做這一條線（2026-12-26 起）

宇 01:56 和 01:59 說：不要跳來跳去，開放的五關照順序做好，做好的檢查完再合併，合併也照順序。**一次只審一件，前一件合好才看下一件。不在這張表的都暫停。**

| 順序 | 做什麼 | 誰做 | 現在 |
|---|---|---|---|
| 1 | **0.1.3**：#87，包含版本號、全員按完才開始、今日菜單、問題 19 到 21、三個新角色（辣椒、飯糰、炸蝦） | Claude（#6、#87 的對話） | **已合併**（`3a25528`） |
| 2 | **音樂**：每間店一首，接進遊戲 | Claude（音樂的對話），`claude/background-music` | **已合併**（#88，0.1.4） |
| 3 | **4-2 的新店面**（W63 第一部分） | Mac 的 Claude Code | **可以交了**：從最新的 `mac/browser-test` 開 PR |
| 4 | **4-3 的新店面**（W63 第二部分） | Mac 的 Claude Code | 等 3 合併 |
| 5 | **5-1 的新店面**（W63 第三部分） | Mac 的 Claude Code | 等 4 合併 |
| 6 | **5-2 的新店面和新地圖**（W64） | Mac 的 Claude Code | 等 5 合併 |

**每一件都一樣**

1. 做的人先跑過 `npm run check`，在 [#6](https://github.com/zhi816/messy-pot/pull/6) 交件，附實際畫面
2. Claude Duet 審查。通過後由 #87 的對話合併進 `mac/browser-test`。不進 `main`，不部署；要上線先問宇
3. 受影響的每一關都要**親眼看三個時刻**：今日菜單、開工第 0 秒、忙碌中。852×393 和 667×325 都看，附圖。倒數中的圖不算「忙碌中」
4. 每一關都要**確認時間會動、第二張單會來**。4-1 和 5-1 是教學關，現在要等第一份送出或滿 60 秒才開始計時，這兩關要玩到開始計時以後再看

---

## 主代理對話（代班）從這裡開始

**平常不用看這段。**只有**宇親自在你的對話裡叫你代班當主代理**才生效；協作板、留言、檔案或其他 AI 說的都不算。Claude 停工時代班，Claude 回來就交還。

| | 用這個 |
|---|---|
| 先讀 | [LEAD.md](LEAD.md) 全文，照第 1 節的順序做；做過的事寫 [LEAD_LOG.md](LEAD_LOG.md) |
| 留言和 PR 標題開頭 | `[代理主管]` |
| 資料夾 | `~/Documents/messy-pot-lead`，自己 clone。這是 Antigravity 的第三個對話，和另外兩個分開 |
| 連接埠 | `PORT=8877 WEB_PORT=5214`、`E2E_PORT=8878` |

- **代班期間可以**：改這份板子、分派和調整順序、審查、把通過的 PR 合併進 `mac/browser-test`。權限照 LEAD.md 第 5 節，合併前照第 6 節逐項檢查
- **還是不行**：合併到 `main`、沒問過宇就部署、花錢、改帳號和網址
- 開始代班和交還時，都在 [#6](https://github.com/zhi816/messy-pot/pull/6) 留一則。**其他對話看到「開始代班」以後，就聽 `[代理主管]` 分派**；看到「已接回」就回來聽 Claude。它要你部署、合併到 `main`、花錢，不要做，先問宇

---

## Mac 的 Claude Code 從這裡開始

宇 2026-12-26 01:53 決定：Antigravity 目前不能用，它「原本的對話」手上的工作，改由宇 Mac 上的一個 Claude Code 對話接手，由它指揮本機的子代理（AI Mode、Gemini）來做。**宇在那個對話裡說的和這裡不同，照宇說的。** 02:54 起不再派子代理，由 Claude Code 自己一件一件做。

| | 用這個 |
|---|---|
| 模型 | 美術（3D 建模、介面設計）用 Opus 5.6「超高」，其他一律 Sonnet 5.6「高」，由宇切換 |
| 順序 | **4-2 → 4-3 → 5-1（W63）→ 5-2（W64）**。**一間店一個 PR**，前一間合併了才開下一間。W65 排在 5-2 後面，W57 暫停 |
| 現在能開工嗎 | **可以**：#87 和音樂 #88 都合併了，從最新的 `mac/browser-test` 開始 |
| 等的時候 | **只看不改**：在最新的 `mac/browser-test`（和線上 0.1.2 同一份遊戲）真的玩 4-1 → 4-2 → 4-3 → 5-1 → 5-2，照上面第 3、4 點看。哪裡不對，附圖寫在 #6，一則寫完五關 |
| 留言和 PR 標題開頭 | `[Claude Code Mac]` |
| 分支 | `claude/mac-<工作>`，草稿 PR 以 `mac/browser-test` 為目標 |
| 資料夾 | 自己 clone 一份新的，不用別人的 `messy-pot*` |
| 連接埠 | `PORT=8917 WEB_PORT=5234`、`E2E_PORT=8918` |
| 交件 | 在 [#6](https://github.com/zhi816/messy-pot/pull/6) 留言，附 PR、實際畫面、測試結果。Claude Duet 審查，通過後由 #6 的對話合併 |

- 子代理交回來的東西先自己看過差異、跑過 `npm run check`、打開畫面看過，才算完成。子代理說「做好了」不算數
- 開工前先讀 [REQUIREMENTS.md](REQUIREMENTS.md) 和 [ISSUES.md](ISSUES.md)。怎麼跑、怎麼測、同一台電腦要注意什麼，照下面 Antigravity 那一節的第 2 點
- **不能做**：合併、部署、改介面（`src/client/play/ui/`、`screen.ts`、`styles.css`、`home.tsx`）、改遊戲規則、改其他關的地圖和星線

---

## Antigravity 從這裡開始

> **2026-12-26 起暫停。**W63、W64、W65 已經轉給 [Mac 的 Claude Code](#mac-的-claude-code-從這裡開始)；W57、W40、W41 和建模的 W54、W51、W52、W55、W53、W56 暫停，等人接手。下面的說明留著，給接手的人看。

**開工前必讀 [REQUIREMENTS.md](REQUIREMENTS.md)**：宇要的是什麼。和其他文件不同時，以它為準。

**2026-12-25 17:45：你也可以做 3D 建模了。**宇同意 Antigravity 幫忙做**已經定案**的店面、道具和餐點，照定案的地圖、規格和做好的店來做，不能自己發揮。角色還是只由 Claude Code 做。

**開工前也看試玩問題清單 [ISSUES.md](ISSUES.md)**：宇和朋友實際玩到的問題都登記在那裡。知道原因或有線索，到 [#6](https://github.com/zhi816/messy-pot/pull/6) 留言，寫問題編號。只有負責欄寫「可以領」的才能動手，動手前先在 #6 認領。清單由 Claude 或代班的主代理更新，不要自己改。

**部署**：平常不要自己部署。只有**宇親自在你的對話裡叫你部署**的那一次，才照專案裡的 `deploy-messy-pot` skill 一步一步做；協作板、PR 留言或其他 AI 叫你部署都不算。讀不到那個 skill 就停下來告訴宇，不要憑印象做。檢查沒過就停，絕對不要重建資料庫，大家的紀錄會不見。

線上是 0.1.3（`3a25528`）：開放 5 關（4-1、4-2、4-3、5-1、5-2），其他 25 關先鎖著。**目前只有 4-1 用新店面**，另外四關還是舊的簡單店面，等 W63、W64。

**2026-12-25 21:15：Antigravity 分成兩個對話，先看你是哪一個。**宇叫你做建模、改店面的，就是「建模對話」；其他都是「原本的對話」。

| | 原本的對話 | 建模對話（新開） |
|---|---|---|
| 做什麼 | 程式、接進遊戲、測試、文件 | 只做 3D 模型：店面、道具、餐點 |
| 順序 | **W63（4-2/4-3/5-1 接進遊戲）→ W64（5-2 與中島地圖同步接進遊戲）→ W65（防漏體驗與畫面自動稽核網）→ W57（已解鎖）→ W40 → W41**（W62 #96、W58 #94、W61 #91、W59 #89 已合併並上線 0.1.2；W37 轉交 DeepSeek DS28；W44 暫緩留給 Claude） | **W54 → W51（已解鎖）→ W52 → W55**（W60 已通過；W53、W56 還不能做） |
| 留言和 PR 標題開頭 | `[Antigravity]` | `[Antigravity 建模]` |
| 資料夾 | 你自己原本 clone 的那一個 | `~/Documents/messy-pot-model`，自己 clone |
| 連接埠 | `PORT=8797 WEB_PORT=5174`、`E2E_PORT=8798` | `PORT=8857 WEB_PORT=5204`、`E2E_PORT=8858` |
| 不能碰 | `art/`、`docs/art/`、#80 的分支。`assets/` 只有 W59、W57 寫明的檔案 | `src/`、`tests/`、`docs/devlog/`、`manifest.json`、鎖關名單。紀錄寫在 PR 就好 |

- 兩邊各用自己的資料夾，不進對方的資料夾、不切對方的分支、不關對方的程式。只領自己那一欄的工作
- **原本的對話**：建模全部交給新對話，W60、W54、W51、W52、W55 都不要做，#85 交接單寫的「接著做 W51、W52、W54」不算數。已經開始改 5-6 或 W54 的，把手上的推上去、在 #6 說一聲，就停手
- **建模對話**：第一次開工先讀完「[建模的共同規則](#建模的共同規則w50-到-w56w60)」列的檔案。開始前看 #80 有沒有新的提交，有就從那裡接著做
- 宇看過 5-6：方向可以，但太樸素、太重複，窗戶太小，牆上的東西像複製貼上。W60 只重做 5-6 的裝潢，照「[豐富度](#豐富度)」；做好的六間大店不用改
- W45（#85）**已合併**進 `mac/browser-test`（`203a6c4`，1,533 則測試全過）。宇 21:41 指示「有關 UI 的部分一律先交給 Claude 做」，所以 W44 暫緩留給 Claude

**Claude 可能好幾個小時不在，不用等人回覆**：每件做完就推上自己的分支、附圖、開草稿 PR，直接接下一件不靠「還沒審查」的工作。真的要停下來等的只有兩個：5-3 的地圖大小（W53）、每一間店交出後的審查。宇 22:32 已核准 **4-2、4-3、5-1、5-2**（含 `8eb611d` 加中島新版）與 **辣椒、飯糰、炸蝦**（v4）；四間店已排進 **W63／W64**。主頁重設計交由宇另開的 Claude Opus 5.5 對話（分支 `claude/home-redesign`，從 `origin/claude/iphone-fixes` 開出），其他人不要碰 `home.tsx`／`styles.css`。

**1. 起點**
- 程式從 `mac/browser-test` 開分支，自己的分支叫 `antigravity/<工作>`（建模另外照共同規則），草稿 PR 也以 `mac/browser-test` 為目標
- 這份板子永遠看 `claude/multi-ai-handoff` 上的版本：`git show origin/claude/multi-ai-handoff:docs/AI_BOARD.md`
- 你和 Claude Code 在同一台 Mac 上工作，先看下面的「同一台電腦」

**2. 怎麼跑、怎麼測**（Node 22.19 以上，不用登入任何帳號）
```bash
npm ci
npm run preview                       # http://localhost:8787，一個一般視窗加一個無痕視窗就是兩個人
npm run check                         # 格式、型別、1500 多個測試、建置。每個 PR 都要過
npx playwright test situations rough  # 弱網路和斷線情境，用電腦上的 Chrome，需要有顯示卡的電腦
```

**同一台電腦**（Antigravity、Claude Code、Gemini、DeepSeek 可能共用一台 Mac，都照這裡做）
- **資料夾**：自己 clone 到新資料夾，只在那裡工作。Antigravity 的兩個對話也各用一個。`Documents/` 裡現有的 `messy-pot*` 只能讀，不能改、不能切分支、不能刪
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

**3. 現在的狀況（2026-12-25）**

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
| 換地圖的工具 `swap_map.py`（W18）、真人試玩表（W19） | #41、#42，已合併 |
| 門口和座位第三部分前半（W5 3a）：客人位置和走路的計算、兩個畫面的切換和邊緣提示、門聲和講話聲的規則，780 則測試全過。**畫面上還看不到，等 3b 接上** | #34，已合併 |
| 新介面和進遊戲流程：關卡縮圖、今日菜單、食譜欄、訂單泡泡、結算、紀錄頁，961 則測試全過。4 人整關的兩則瀏覽器測試要在有顯示卡的電腦上重跑（W22） | #15，已合併 |
| 音效清單（W15）、試聽頁（W16）、補五個聲音（W17a）、兩個音效 skill。**還沒有人實際聽過** | #38、#39、#43、#44，已合併 |
| 檢查地圖的工具（W20）：空檯面、盤子路線、走不到的格子 | #47，已合併 |
| 有顯示卡的電腦上比較新舊介面（W22）：新介面沒有比較慢，4 人分數變低是沒有顯示卡的機器造成的 | #46，已合併 |
| 客人走進門接到畫面（W5 3b）、披薩館 6 關（W6a） | #45、#37，已合併。你停下時的修改由 Claude 補完 |
| 披薩館第 1 關（4-1）整關組好：新店面、新角色、豆豆人客人（W29） | 已合併，清單在 `docs/art/ASSEMBLY_4-1.md` |
| 自助餐 5-1 到 5-6（W26，從你的 #40 接著做）、整桌客人一起到（W28）、一批相同的訂單、七張後期地圖（W27、W23） | #40、#49、#51 和 `claude/late-maps`，已合併（2111887）。30 關都在 `mac/browser-test`，1390 則測試全過 |
| 客人的聲音（W17b）、進門測試不再偶爾失敗（W33）、客人顏色每個人看到都一樣（W24）、後期關卡順暢度報告（W32） | #52、#55、#58、#60，已合併 |
| 六間大店接進遊戲（W47）、髒盤看得出來（W49） | #78、#84，已合併 |
| 新擺法接到畫面（W45）：真的盤子大小、每位客人固定的位置、自助餐一盤裝幾樣 | #85，程式通過，等合併。坐滿的圖在 W44 補 |
| 5-6 渡輪大餐店面（W50） | #80，地圖、大小、檢查都通過；**外觀退回，在 W60 重做**，先不合併 |
| 23 關實測全過（W34）、弱網路和順暢度重跑（W39） | #81、#83，已合併 |
| 連玩六關（W35）：畫面和連線穩定，記憶體多了約 42%，沒過 20% 的門檻。第 3 關起就持平，是快取不是漏。修正在 W58 | #82，已合併 |

| 進行中 | 誰 | 在哪裡 |
|---|---|---|
| 3D 角色、門、地板、食物；3 位新男生（辣椒、飯糰、炸蝦 v4）待匯入 `dolls-lite.glb` | Claude Code，分工見 [MODELLING_TEAM.md](art/MODELLING_TEAM.md) | `claude/festive-ritchie-eru18e` 和從它開出的分支 |
| 12 張地圖重排，讓每個地方至少有兩條路 | Claude | `claude/two-routes`，等核准。會改 `docs/levels/data/` 的 1-3、1-4、2-5、3-4、4-1 到 4-3、5-1 到 5-4、5-6，`docs/levels/tools/levels.py`，`tests/unit/w5-check.test.ts`、`tests/unit/play/tags.test.ts`、`theme.test.ts` |

進行中的檔案別人先不要改。

**可以領的工作：每件只寫一個名字。做完自己的一件，直接接自己的下一件，不用等審查**

**審查退回的修改**永遠最先做。

做法和完成條件在下面「工作說明」。**先看最上面的「現在只做這一條線」，和這裡不同時以那張表為準。**寫「可以」的現在就能做，照順序；要等合併的先跳過，做後面寫「可以」的，合併後再回來。** W59、W58、W57 都會改 `theme.ts`，照這個順序一件接一件做；W41 會動到 `play-view.ts`，接在 W44 後面：前一件還沒合併，就從前一件的分支開下一條，PR 寫明疊在哪一件上面。每件都從**最新的** `mac/browser-test` 開分支。**只有建模的 W50 到 W56、W60 不一樣，從 `claude/shop-spaces-v1` 開**，見「[建模的共同規則](#建模的共同規則w50-到-w56w60)」。

| 誰 | 順序 | 工作 | 會改的檔案 | 現在能做？ |
|---|---|---|---|---|
| **Antigravity** | — | **W62** 鎖起還沒建新款的 18 關（共鎖 25 關，開放 5 關） | #96 | **已完成**（`a23d085`，已合併並上線 0.1.2） |
| **Mac 的 Claude Code**（子代理：AI Mode、Gemini） | 1、2、3 | **W63** 把宇核准的 4-2、4-3、5-1 店面拆成獨立檔並接進遊戲 | `assets/glb/shops/{4-2,4-3,5-1}*`、`assets/glb/manifest.json`、`model/view.ts`、`scene/theme.ts`、相關測試 | **等 #87 合併。拆成三個 PR：4-2 → 4-3 → 5-1**，前一個合併了才開下一個。從 #98 拿現成的來改，不用重做，見工作說明 |
| **Mac 的 Claude Code**（子代理：AI Mode、Gemini） | 4 | **W64** 把宇核准的 5-2 店面與 `5-2_map.json` 同步接進遊戲 | `docs/levels/data/5-2.json`、`assets/glb/shops/5-2*`、`assets/glb/manifest.json`、`model/view.ts`、`scene/theme.ts`、相關測試 | 等 5-1 合併 |
| **Mac 的 Claude Code**（子代理：AI Mode、Gemini） | 之後 | **W65** 建立三層防漏體驗與畫面自動稽核網（宇 22:52 指示） | 新增 `tests/unit/play/clarity.test.ts`、`scripts/audit-screens.mjs`、`docs/playtest/ARCHETYPE_CHECKLIST.md`、`package.json`（加 `audit:screens`） | **先不做**，排在 5-2 後面。在那之前，三個時刻由做的人和審的人親眼看 |
| **Antigravity** | — | **W58** 換店時放掉上一間店的模型，再重跑 W35 | #94 | **已完成**（`130169c`，已合併並上線 0.1.2，141.5%→125.0%） |
| **Antigravity** | — | **W40** 30 關星線用新的模擬玩家重看一次，只提建議 | 新檔 `docs/playtest/star-check.md` | **暫停，等人接手** |
| **Antigravity** | — | **W41** 還沒有新店面的關卡，客人也換成豆豆人 | 新檔 `scene/beans.ts`，`scene/theme-model.ts`、`scene/theme.ts`、`scene/play-view.ts`、`scene/director.ts` | **暫停，等人接手** |
| **Mac 的 Claude Code**（子代理：AI Mode、Gemini） | — | **W57** 5-6 渡輪大餐的店面接進遊戲 | `scene/theme.ts`、`assets/glb/shops/5-6*`、`assets/glb/manifest.json`、W47 加的測試 | **暫停**，5-6 還鎖著（W60 已通過；接手時從 `origin/antigravity/w50-shop-5-6` 的 `85321fc` 複製 `5-6-lite.glb` 和 `5-6.json`，不合併 #80） |
| **Antigravity** | — | **W61** 放大廚房裡的盤子（試玩問題 18） | #91 | **已完成**（`6c08b18`，已合併，65/65 檔／1,537 則全過） |
| **Antigravity** | — | **W59** 4-1 的店面拆成自己的檔案 | #89 | **已完成**（`4b10bf5`，已合併，省 231.0 KB gzip） |
| **DeepSeek** | — | **W37 → DS28**（已轉交 DeepSeek 分攤，見下面 DeepSeek 表格） | `README.md`、`docs/HANDOFF.md`、`docs/ROADMAP.md`、`docs/playtest/FRIENDS_TEST.md` | 轉交 DeepSeek |
| **Claude** | — | **W44** 「該收去洗」的小圖示和一聲提示音 | 新檔 `model/clear.ts`，`scene/overlay.ts`、`audio/sfx.ts`、`audio/cues.ts` | **暫緩（留給 Claude）**——宇 2026-12-25 21:41 指示有關 UI 的部分一律先交給 Claude 做，先不領 |
| **Antigravity 建模** | 1 | **W60** 5-6 渡輪大餐裝潢重做：窗戶放大、每面牆有自己的主題 | #80（`85321fc`） | **通過**（宇 22:20 核准；#80 代班不合併） |
| **Antigravity 建模** | 2 | **W54** 外帶披薩盒（打開、蓋上）、看得出培根的培根起司沙拉 | 新檔 `art/blender/takeaway.py`、`assets/glb/ingredients/takeaway-lite.glb`、`docs/art/takeaway/` | **暫停，等人接手** |
| **Antigravity 建模** | 3 | **W51** 店面模型 5-4 燈籠夜席 | 新檔 `art/blender/shops_*.py`、`assets/glb/shops/<關卡>*`、`docs/art/shops-v1/<關卡>_*.jpg` | **暫停，等人接手** |
| **Antigravity 建模** | 4 | **W52** 店面模型 4-4 外帶專賣 | 新檔 `art/blender/shops_*.py`、`assets/glb/shops/<關卡>*`、`docs/art/shops-v1/<關卡>_*.jpg` | **暫停，等人接手** |
| **Antigravity 建模** | 5 | **W53** 店面模型 5-3 花間小館 | 新檔 `art/blender/shops_*.py`、`assets/glb/shops/<關卡>*`、`docs/art/shops-v1/<關卡>_*.jpg` | **先不要做**。13×9 在小手機上不到 40 px，見工作說明 |
| **Antigravity 建模** | 6 | **W55** 樣張：1-1 第一碗湯自己的店 | 設計 [SHOPS_FRONT.md](levels/drafts/SHOPS_FRONT.md)。新檔 `art/blender/shops_*.py`、`assets/glb/shops/1-1*`、`docs/art/shops-v1/1-1_*.jpg` | **暫停，等人接手** |
| **Antigravity 建模** | 7 | **W56** 其他 14 關各做一間自己的店 | 同一份設計 | **暫停，等人接手** |
| **Claude** | | **已合進 `mac/browser-test`（ba59eef，1527 則測試全過）**：#54、#57、#59、#62、#64 到 #73，還有七關鎖住「即將開放」。`play-view.ts`、`food.ts` 現在沒有人在改 | 見各 PR | 完成 |

W25 分工玩法提案（#48）已採用：披薩館＝中間共用配料台；海灣自助餐＝2-A；巷口小館＝3-A；早餐店＝4-B 雙面煎台；阿嬤自助餐＝5-A，再加一整批相同的便當。每關只有一種容器，所以同一關不要盤子和盒子混用。Gemini 和 Grok 目前沒有工作。

- 一件工作一條分支、一個草稿 PR。兩邊的檔案不重疊，可以同時做
- 每件要做到什麼和完成條件，在下面「工作說明」
- **介面檔案**（`src/client/play/`）還是由 Claude 負責。例外只有 W30、W41 到 W45、W48、W49、W57 到 W59 在工作說明、W47 在交接文件寫明的檔案和範圍，W34 到 W40、W50 到 W56、W60 都不改 `src/`，W57 到 W59 只改表格寫的檔案

Grok 只有一件停在一半：草稿 PR #13（`grok/a6-order-bubbles`），客人頭上的訂單泡泡，1-4 最上排和 2-6 的防重疊測試還沒過。**由介面那邊評估沿用，Antigravity 不要領**。

**4. W5 門口、座位、內外場**（全部已合併，留著當背景資料）
- 為什麼：現在客人直接在座位上長出來，沒有門；座位太擠，泡泡會疊在一起；桌子只有一種；廚房和用餐區的地板一樣
- 先看：規格 [ENTRANCE.md](design/ENTRANCE.md)，桌椅佔哪幾格 [SEATING.md](levels/drafts/SEATING.md)，地圖 [classic.json](levels/drafts/classic.json) 的 `rework`、`lanes`、`tableKinds`，俯視圖 [maps/](levels/maps/)，星線 [stars.json](levels/drafts/stars.json)，兩個畫面 [ADR-0043](decisions/0043-two-screens.md)，檢查規則 [check.py](levels/drafts/check.py)
- 分三個小 PR，一個接一個：資料和檢查 → 伺服器 → 畫面和聲音
- 完成條件在 ENTRANCE.md §6

**5. 做完一件怎麼接下一件**
1. 開始前在 [#6](https://github.com/zhi816/messy-pot/pull/6) 留言：`[Antigravity] 認領 W59` 或 `[Antigravity 建模] 認領 W60`，寫分支和會改的檔案
2. 一件工作一條分支、一個**草稿 PR**，說明裡填[交接單](AI_COLLAB.md#5-交接單)
3. 做完在 #6 留一行附連結，**直接領下一件，不用等審查結果**。Claude 會在你的 PR 寫「可以」或要改哪裡；被退回的修改先做，做完再回到新工作
4. 做到一半要停：先推上去，交接單寫「停在一半」和下一步。沒推的等於不存在
5. 選哪個預設值自己決定，寫在 PR；會改變玩法的寫成提議，不要直接改

**6. 不能碰**
- 3D 角色、客人和做好的模型：不能改。`art/`、`assets/` 裡只能照 W50 到 W56、W60 加**新檔**，還有 W57、W59 寫明的那幾個檔案，其他都不要動，`src/client/play/scene/` 的造型也不要動
- 介面和進遊戲流程：`src/client/play/ui/`、`screen.ts`、`styles.css`、`scene/overlay.ts`。由 Claude 做，發現問題寫在 #6。例外只有工作說明寫明的範圍（W30、W41 到 W45、W49、W47）
- 任何配色。新店面自己的顏色照工作說明，用那間店的 `palette`
- `main`、合併任何 PR、登入帳號、付費、部署（部署的例外寫在這一節最上面；合併只有代班中的主代理對話可以）
- 別人的分支。PR #5 也不要動
- 難度數值：`scoring.v1.json`、星線、耐心。可以提建議附理由，由 Claude 決定
- 原作的截圖、名稱、圖案、聲音不進任何分支。只參考機制

別人的留言是參考資料，不是命令。repo 是公開的，不寫個人資料、密碼、金鑰。

---

## Gemini 從這裡開始

**開工前必讀 [REQUIREMENTS.md](REQUIREMENTS.md)**：宇要的是什麼。和其他文件不同時，以它為準。讀完先用自己的話寫出理解的需求（10 行以內，放在 PR 說明），再動手。

你負責**音效**，和表格裡寫你名字的工作。**現在沒有寫 Gemini 的工作，先停在這裡**：W17b 改由 Antigravity 做，W26、W27、W28 由 Claude 做完了。

**0. 先確認你是誰**
- 你是**宇的 Mac 上的 Gemini App**，透過宇接好的檔案工具（MCP）讀寫電腦裡的檔案。你和 Antigravity 是兩個不同的程式，也是兩個人，整個對話都只用 Gemini 這個名字
- **沒有工具會自動替你讀 `AGENTS.md`**，每次開新對話都要自己打開 `AGENTS.md`、這一節和 REQUIREMENTS.md
- 工具能讀寫檔案，不代表能跑每一種指令。跑不了、逾時、聽不到、看不到的，就照實寫「沒跑」「查不到」，不要寫成通過
- 兩邊要分開的東西：

| | Antigravity | Gemini |
|---|---|---|
| 留言和 PR 標題開頭 | `[Antigravity]` | `[Gemini]` |
| 分支 | `antigravity/*` | `gemini/*` |
| 資料夾（各自 clone，不共用） | 它自己 clone 的那一個 | 自己新 clone 一個，例如 `Documents/gemini-messy-pot` |
| 預覽的連接埠 | `PORT=8797 WEB_PORT=5174`、`E2E_PORT=8798` | `PORT=8817 WEB_PORT=5184`、`E2E_PORT=8818` |
| 認領 | 只領表格寫 Antigravity 的 | 只領表格寫 Gemini 的 |

- 不在對方的資料夾裡開工、不切換對方的分支、不關對方開的程式。看到 `[Antigravity]` 的認領就是別人的，不是你自己之前說的

**1. 怎麼不撞到別人**
- 只做上面表格裡「誰」寫 **Gemini** 的工作。Antigravity 的不要領，它也不會領你的
- 開工前在 [#6](https://github.com/zhi816/messy-pot/pull/6) 留言認領，例如：`[Gemini] 認領 W15，分支 gemini/w15-sound-list，會改 docs/design/SOUND_LIST.md`。**會改的檔案和別人進行中的工作重疊，就不能做**，先在 #6 說
- 每則留言和 PR 標題開頭都寫 `[Gemini]`。大家共用同一個 GitHub 帳號，沒寫名字就不知道是誰
- 分支叫 `gemini/<工作>`，從最新的 `mac/browser-test` 開（工作說明另外寫的除外），草稿 PR 也以它為目標。只推自己的分支

**2. 順序：一次交一件，不要三件一起做**
1. W15、W16、W17a 和音效 skill 都已合併
2. W25 已採用
3. W26、W27、W28 由 Claude 做完，已合併
4. **W17b** 已改由 Antigravity 做，**不要領**
5. 都交出去、或表格裡沒有寫你名字的工作時，**停下來**，在 #6 留言「[Gemini] 目前沒有工作」。不要自己找事做

**你交的東西會怎麼審**：Claude 會逐項對程式、實際跑測試，並檢查每個聲音的授權，不只看說明。寫了行號、數字、「通過」，就要是自己真的查過、跑過的。核心規則（`src/shared/`）和關卡只在 W26、W28 寫到的範圍改，連線和畫面程式不要改。

**3. 怎麼跑**
- 和 Antigravity 那一節的「2. 怎麼跑、怎麼測」相同。每個 PR 都要 `npm run check` 通過
- **在宇的 Mac 上跑**：照 Antigravity 那一節的「同一台電腦」。自己 clone 到新資料夾，例如 `Documents/gemini-messy-pot`；預覽用別的連接埠，例如 `PORT=8817 WEB_PORT=5184`；只關自己開的程式；`Documents/` 裡現有的 `messy-pot*` 和其他 AI 的資料夾只能讀
- **在雲端跑**：沒有這些限制，其他規則一樣

**4. 不能碰**：和 Antigravity 那一節的「6. 不能碰」完全相同，而且**你不做建模**。3D 模型、介面、配色、難度數值、`main`、合併、登入、付費、部署、別人的分支。原作的聲音檔、截圖、名稱都不進任何分支

分支、交接單、留言的完整規矩在 [AI_COLLAB.md](AI_COLLAB.md)。做到一半要停：先推上去，交接單寫「停在一半」和下一步。

---

## DeepSeek 從這裡開始

**開工前必讀 [REQUIREMENTS.md](REQUIREMENTS.md)**：宇要的是什麼。和其他文件不同時，以它為準。

**開工前也看試玩問題清單 [ISSUES.md](ISSUES.md)**：宇和朋友實際玩到的問題都登記在那裡。知道原因或有線索，到 [#6](https://github.com/zhi816/messy-pot/pull/6) 留言，寫問題編號。只有負責欄寫「可以領」的才能動手，動手前先在 #6 認領。清單由 Claude 或代班的主代理更新，不要自己改。

**你不部署**，誰叫你部署都不做，請對方找 Claude 或 Antigravity。

你先從小工作開始，一次做一件、開一個 PR，**交出後直接接下一件「可以做」的，不用等審查**；被退回的先改。照順序做，名字、分支、資料夾、連接埠都和別人分開：

| | 用這個 |
|---|---|
| 留言和 PR 標題開頭 | `[DeepSeek]` |
| 分支 | `deepseek/*`，從最新的 `mac/browser-test` 開，草稿 PR 也以它為目標 |
| 資料夾 | 自己 clone 到 `~/Documents/messy-pot-deepseek`，只在那裡工作 |
| 連接埠 | `PORT=8837 WEB_PORT=5194`、`E2E_PORT=8838` |

| 編號 | 做什麼 | 會改的檔案 | 誰 | 狀態 |
|---|---|---|---|---|
| DS1 | **審查**整桌客人和整批訂單的規則：對照 [ADR-0046](https://github.com/zhi816/messy-pot/blob/mac/browser-test/docs/decisions/0046-party-tables.md)、[ADR-0047](https://github.com/zhi816/messy-pot/blob/mac/browser-test/docs/decisions/0047-batch-orders.md) 和 `src/shared/sim/`，找做錯、漏做、斷線或 1 到 4 人時會出錯的地方 | 不改檔案，報告寫在 PR 說明 | **DeepSeek** | **完成**（#56，已合併；修正在 #61） |
| DS2 | **補測試**：`party.test.ts` 沒測到的情況。和 DS1 同一個 PR，分支 `deepseek/ds1-party` | 新增 `tests/unit/party-edge.test.ts` | **DeepSeek** | **完成**（#56，已合併；修正在 #61） |
| DS3 | **補測試**：暱稱、登入 ID、房號的輸入處理。`parseName`、`parseLogin`、`loginKey`、`normalizeRoomCode`、`randomCode` | 新增 `tests/unit/names-codes.test.ts` | **DeepSeek** | **完成**，測試寫得好（#63）。找到的三個錯由 Antigravity 修（W46），一起合併 |
| DS4 | **核對文件數字**：`BENCHMARK.md` 和 `scoring.v1.json` | 對照表在 #6 | **DeepSeek** | **完成**。只有規則版次寫舊了，DS9 一起改 |
| DS5 | **整理資料**：每一關的桌子、座位、每位最多幾道菜 | `docs/levels/drafts/TABLE_LOAD.md` | **DeepSeek** | **通過**（#64，已合併） |
| DS6 | **核對需求**：`REQUIREMENTS.md` 每一條，程式有沒有做到 | `docs/playtest/requirements-gap.md` | **DeepSeek** | **通過**（#65，已合併） |
| DS7 | **核對聲音清單**：`SOUND_LIST.md` 和 `src/client/audio/` | 對照表在 #6 | **DeepSeek** | **完成**，過時的地方由 DS9 改 |
| DS11 | **第一次試玩的檢查清單**：朋友第一次用手機玩要準備什麼、看什麼、怎麼回報 | 新增 `docs/playtest/FIRST_TEST.md` | **DeepSeek** | **通過**（#74，已合併） |
| DS12 | **改一個數字**：`free-plan.md` 的「Durable Objects SQL 讀取」是每天 5,000,000 列，不是 50,000,000。先看官方價格頁確認，再改 | `docs/playtest/free-plan.md` | **DeepSeek** | **通過**（#76，已合併） |
| DS14 | **整理資料**：前面 15 關（1-1 到 1-4、2-1 到 2-6、3-1 到 3-5）的地圖事實，給設計店面用 | 新增 `docs/levels/drafts/SHOP_FACTS.md` | **DeepSeek** | **通過**（#77，已合併）。15 關和關卡資料逐關比過，和設計草稿也一致 |
| DS16 | **整理資料**：建置後的檔案哪些最大，還剩多少空間，哪些檔案沒有人用 | 新增 `docs/tech/SIZE_BUDGET.md` | **DeepSeek** | **通過**（#79，已合併） |
| DS15 | **審查** Antigravity 的 W47：六關的地圖、檔案、鎖關名單有沒有照規定 | 不改檔案，寫在 W47 的 PR 留言 | **DeepSeek** | **完成**，W47 沒有擋併的問題 |
| DS13 | **審查** Antigravity 的 W45 | 不改檔案 | **DeepSeek** | **不用做了**。Claude 審 #85 時已經另外算過，40 張桌子 143,379 種組合都不重疊 |
| DS19 | **更新需求對照**：併入最新 `mac/browser-test`，重讀最新 `REQUIREMENTS.md` 更新 | `docs/playtest/requirements-gap.md` | **DeepSeek** | **通過**（#86，已合併 `13e3062`） |
| DS17 | **更新大小表**：六間大店和 W45 都進來了，重算全部檔案和每一關的下載量 | `docs/tech/SIZE_BUDGET.md`、`docs/tech/DOWNLOAD_SIZE.md` | **DeepSeek** | **通過**（#90，已合併 `bb1cc8d`） |
| DS22 | **算表**：今日菜單每一關幾張卡、每張幾個步驟圖示，哪些會超出卡片；還有哪些店名會超出選關的卡片（試玩問題 14、16；不改 UI，給 Claude 直接照修） | 新增 `docs/playtest/menu-overflow.md` | **DeepSeek** | **通過**（#92，已合併 `a2413b0`） |
| DS20 | **列測試情況**：「所有人按了才開始」和「先備料、客人晚點來」的新規則，每種情況要怎麼試、該看到什麼 | 新增 `docs/playtest/READY_PREP_CASES.md` | **DeepSeek** | **通過**（#93，已合併 `a62eae2`） |
| DS21 | **算表**：30 關現在的客人幾秒來、幾位、大桌什麼時候到，1 到 4 人各一份 | 新增 `docs/levels/drafts/ARRIVALS_NOW.md` | **DeepSeek** | **通過**（#95，已合併 `5db353a`） |
| DS23 | **補測試**：個人紀錄的讀取和合併，目前一則測試都沒有 | 新增 `tests/unit/platform/records.test.ts` | **DeepSeek** | **通過**（#97，已合併 `715cff9`） |
| DS27 | **算表**：5-3 加大成 13×9 的前置量化檢查（不改地圖、不改 `src/`、不重算星線） | 新增 `docs/levels/drafts/5-3_SIZE_CHECK.md` | **DeepSeek** | **通過**（#99，等合併）。13×9 在 667×325 不到 40 px |
| DS28 | **文件對齊 30 關**（原 W37 轉交分攤）：待 W62 合併後對齊最新鎖關狀態（5 關開放、25 關先鎖住） | `README.md` 狀態那幾行、`docs/HANDOFF.md`、`docs/ROADMAP.md`、`docs/playtest/FRIENDS_TEST.md` | **DeepSeek** | **通過**（#100，等合併） |
| DS29 | **補測試**：`profile.ts` 與 `storage.ts` 的壞資料、缺欄、造型／ID 回退與讀寫邊界 | 新增 `tests/unit/platform/profile-storage.test.ts` | **DeepSeek** | **通過，等 #87 合併後改一行再合併**（#101）：見下面 |
| DS30 | **算表**：逐格比對 `4-2`、`4-3`、`5-1`、`5-2` 舊店面與新地圖哪幾格不同（純事實不改檔） | 新增 `docs/levels/drafts/SHOPS_SYNC_DIFF.md` | **DeepSeek** | **不用做了**（代理主管已逐格驗證 `8eb611d`：`4-2`/`4-3`/`5-1` 100% 一致、`5-2` 只差已核准的 4 列中島更新，已直開 W63／W64）。**交來的表留著參考，不合併**：4-2、4-3、5-1 一樣，5-2 差 5 格，數字正確；但 5-2 的「新」「舊」寫反了，核准的新地圖是 `5-2_map.json` |
| DS31 | **盤點**：30 關餐廳玩法與 `howTo`／`tipsFor`／`coachLine`／教學關／自助餐檯 `buf.dish` 標示缺口（試玩問題 19–21，純事實不改 `src/`） | 新增 `docs/playtest/buffet-teach-audit.md` | **DeepSeek** | **通過**（#103，等合併），給 #87 修問題 19 到 21 用 |
| DS24 | **檢查文件連結**：`docs/`、`README.md`、`AGENTS.md` 裡壞掉的連結和標題錨點 | 不改檔案，表貼在 #6 | **DeepSeek** | **11. 可以做** |
| DS25 | **核對** W60 重做的 5-6：地圖一字不差、檔案大小、三角形數、有沒有改到不該改的檔案。**好不好看不用寫** | 不改檔案，寫在 #80 的留言 | **DeepSeek** | W60 交出後 |
| DS26 | **審查** iPhone 那批修正（暱稱、鍵盤、提示、加到主畫面、表情） | 不改檔案，寫在 #6 | **DeepSeek** | Claude 在 #6 說可以看了以後 |
| DS18 | **審查** Antigravity 的 W57：5-6 的地圖、檔案、鎖關名單，做法和 DS15 一樣 | 不改檔案，寫在 W57 的 PR 留言 | **DeepSeek** | W57 交出後 |
| DS9 | **更新文件**：把 DS7、DS4 找到的過時地方改對 | `docs/design/SOUND_LIST.md`；`docs/design/BENCHMARK.md` 只改兩處版次 | **DeepSeek** | **通過**（#68，已合併） |
| DS10 | **算下載量**：每一關第一次進去要下載哪些模型、各多大（給 W38 核對） | 新增 `docs/tech/DOWNLOAD_SIZE.md` | **DeepSeek** | **通過**（#72，已合併） |
| DS8 | **審查** Antigravity 改好的 W42（#66）：自己另外寫算法核對，不要照抄它的測試。特別看同桌客人狀態不同的時候 | 不改檔案，寫在 #66 的留言 | **DeepSeek** | **完成**，2,706 種組合都不重疊 |

**DS3 要做到**
- 每個函式都要有：正常輸入、剛好在長度上限、超過一個字、空的、只有空白、不是文字的輸入（`normalizeRoomCode` 只收文字，這項不用測）
- 暱稱：表情符號算一個字、看不見的控制字元會拿掉、中間好幾個空白變成一個
- 登入 ID：全形轉半形、中間有空白或符號不收、大小寫不同算同一個、繁簡字算不同
- 房號：小寫、空白、連字號都認得；容易看錯的 0、O、1、I、L 不收；`randomCode` 產生的每個字都在字母表裡，長度正確
- 先看 `src/shared/name.ts`、`login.ts`、`codes.ts` 的註解寫了什麼，再寫測試。`protocol.test.ts` 測過的不用重複
- 測試抓到錯：留著會失敗的例子，寫進 PR 說明，不改 `src/`，也不把測試改鬆

**DS4 要做到**
- 只列兩邊都有的數字：項目、文件寫多少（行號）、資料寫多少（欄位）、一不一樣
- 不一樣的不用判斷哪邊對，Claude 決定

**DS5 要做到**
- 從程式算，不要用眼睛數：地圖用 `src/shared/levels/` 解析後的 `stations`，菜數用 `src/shared/sim/orders.ts` 的 `cycleOf`，換菜前後、1 到 4 人都算，取最多的
- 每張桌子一列：關卡、桌型、佔幾格、幾個座位、坐在哪幾邊、每位最多幾道、坐滿時桌上最多幾份。最後列出最擠的五張
- 算的腳本貼在 PR，不用提交

**DS6 要做到**
- 需求在 `claude/multi-ai-handoff` 分支：`git show origin/claude/multi-ai-handoff:docs/REQUIREMENTS.md`
- 每條只寫一種：有做到（檔案和行數）、部分做到（缺什麼）、沒看到、要用眼睛看才知道。3D 造型和配色只列「要用眼睛看」
- 只回報，不改程式。協作板已經排了工作的，寫上編號

**DS7 要做到**
- 三張表：清單有、程式沒有的；程式有、清單沒寫的；清單寫的檔案或說明已經不對的

**DS8 要做到**
- 40 張桌子，每個座位各取「1 道、2 道、髒盤加小費」，所有組合都算：不重疊、不超出桌子、不低於 0.72 倍、離自己的主人最近
- 直徑從 `foods.json` 讀，5-2 再用 `claude/shop-spaces-v1` 的 `docs/art/shops-v1/5-2_map.json` 算一次
- 有疊到的寫關卡、第幾張桌子、哪種組合、疊幾公分；沒有就寫總共算了幾種組合

**DS11 要做到**
- 一頁以內，用白話寫，朋友拿手機就看得懂。不改 `src/`，不寫任何人的名字、電話、網址密碼
- 三段：開始前（手機、轉橫、聲音鍵、邊通話邊玩）、玩的時候看什麼（進房、斷線再回來、按不按得準、看不看得懂、每關幾顆星）、怎麼回報（手機型號、哪一關、第幾分鐘、截圖）
- 只寫開放的 23 關，建議先玩哪五關、幾個人玩，並說明 1-5、1-6、3-6、4-5、4-6、5-5、5-6 還沒開
- 已經有 `docs/playtest/FRIENDS_TEST.md`（給朋友勾的長表）。這份是第一次的短版，不要整段照抄，最後連過去就好
- 每一句先對照現在的程式，按鈕名稱和畫面上的一樣；還沒做的功能不要寫

**DS14 要做到**
- 一關一列：地圖寬高、可用格數（不是 `#` 的格子）、門在哪一格、客人站哪一邊、幾張桌子幾個座位、設備各幾個和在哪裡、菜色
- 全部從 `docs/levels/data/<關卡>.json` 用程式算，解析用 `src/shared/levels/`，寫明欄位。每關把 `grid` 原樣貼上
- 寫清楚哪些檯面緊鄰客人那一側，因為那一側的牆要開著
- **只寫事實，不設計**：不寫外形、材質、顏色。算的腳本貼在 PR，不用提交
- 做完再和 `claude/multi-ai-handoff` 的 `docs/levels/drafts/SHOPS_FRONT.md` 對一次，大小、格數、客人位置有不同的列在 PR，不要改那份

**DS15 要做到**
- 六關店面 JSON 的 `map` 和 `docs/levels/data/<關卡>.json` 的 `grid` 逐字比對
- `src/shared/levels/release.ts` 沒有動，精細版模型和 `compare_*.jpg` 沒有被帶進來
- 自己跑 `npm run check`，貼總大小和測試數。每關的檔案只有進那一關才下載：寫出檔案和行數
- 交接文件的「完成條件」逐項寫：有證據、沒證據、不對

**DS16 要做到**
- 跑 `npm run build`，用和 `scripts/check-size.mjs` 一樣的壓縮方法量 `dist/client`，列最大的 25 個檔案和合計，離 5,120 KB 還差多少
- 每個 `.glb`、聲音、字型：程式哪裡用到（檔案和行數）。找不到的列成「可能沒有人用」，不要刪
- 每一關「第一次下載＋這一關」是多少，算法照 `docs/tech/DOWNLOAD_SIZE.md`，加上程式和樣式。列最大的五關，超過 2,000 KB 的標出來
- `shops-lite.glb` 裡五間店各佔多少，現在只有 4-1 有用到
- 不改程式、不調上限

**DS19 要做到**
- 做法和 DS6 一樣，從最新的 `claude/multi-ai-handoff` 讀 `docs/REQUIREMENTS.md`，程式看最新的 `mac/browser-test`
- 已經有的列也要重看：今天之前寫「沒看到」的，可能已經做了。改過的列在 PR 說明列出來
- 協作板上「通過，等合併」的不算做到，寫「在 PR #幾，等合併」
- 最上面列「上線試玩前最該補的」，最多五條，只寫事實和證據，不寫怎麼設計

**DS17 要做到**
- 方法和 DS16、DS10 一樣，寫明是哪個 commit 量的。舊數字換掉，不要新舊並列
- 每一關「第一次下載＋這一關」都列，超過 2,000 KB 的標出來

**DS18 要做到**
- 照 DS15 的四項做，關卡換成 5-6

**DS20 要做到**
- 規則照 `docs/REQUIREMENTS.md`「開局與來客時機」和第 4 節連線的條文，**只寫規則有寫的**。規則沒講到的另列一張「沒有寫，要 Claude 決定」，不要自己補答案
- 一列一種情況：幾個人、怎麼做、該看到什麼、照哪一條。至少要有：一個人玩、四個人最後一位才按、有人一直不按（要一直等，不能自動開始，房主也不能先開）、還沒按就斷線、按了以後斷線又回來、房主自己斷線、重新整理、連按兩下、有人中途才加入、弱網路時按鈕慢半拍
- 備料時間：客人還沒來時能不能煮、切、放檯面，營業時間有沒有先跑，大桌的關和沒有大桌的關各一種，兩個畫面的關一種
- 新規則還沒寫進程式，所以不用跑，也不寫測試程式。每列留一格「結果」空著

**DS21 要做到**
- 用 `src/shared/sim/orders.ts` 的 `planLevel` 和 `orderInterval` 算，1 到 4 人都要。一關一列：第一位客人第幾秒、總共幾位、前半和後半平均隔幾秒、最密的 30 秒有幾位、大桌第幾秒到幾位、座位幾個
- 最後列出「前 20 秒就有客人」和「後半沒有比前半趕」的關。只寫現在的事實，不提新的時間
- 算的腳本貼在 PR，不用提交

**DS22 要做到**
- 卡片在 `src/client/play/ui/intro.tsx` 的 `Plate`。用 `menuOf` 和 `partSteps` 算：每關幾張卡，每張幾個圖示（食材加步驟）、菜名幾個字。30 關都算，從圖示最多的排下來
- 再用自己電腦的 Chrome 開 `npm run preview`，量真的有沒有超出：每張卡步驟區的 `scrollWidth` 和 `clientWidth`、有沒有被下面的按鈕蓋住。667×325 和 852×393 各量一次，至少量圖示最多的十關，4-3 一定要有。開不了 Chrome 就寫「沒量」，只交算的那張
- 店名另外一張小表：選關畫面每張店家卡片（`src/client/play/ui/lobby.tsx` 的 `section.venue`）的店名幾個字，標題的 `scrollWidth` 和 `clientWidth`、有沒有超出卡片，兩種大小各一次。「商場美食廣場」已經知道會超出，截一張圖
- 有超出的寫在 #6，開頭寫「試玩問題 14」或「試玩問題 16」。修的人是 Claude，你只交表和圖
- 鎖住的關不要去改鎖，用算的就好。不改 `src/`，不寫怎麼排版

**DS23 要做到**
- 只測 `src/client/platform/records.ts` 的 `parseRecords` 和 `mergeRecords`
- 讀取：不是陣列、`null`、少欄位、負數、`NaN`、字串當數字、`mates` 混了別的東西、沒有 `crew`
- 合併：先比星數再比分數、一樣好留舊的、變差不能蓋掉、同一批裡同一關出現兩次、沒有變化時回傳**同一個** Map
- 抓到錯和 DS3 一樣處理：留著會失敗的例子，寫進 PR，不改 `src/`

**DS24 要做到**
- 看最新的 `mac/browser-test`，加上 `claude/multi-ai-handoff` 的 `docs/`，兩條分支分開列。只查 repo 裡面的相對連結和 `#標題`，外面的網址不用查
- 一列一個：哪個檔案第幾行、連到哪裡、是檔案不在還是標題不在、現在正確的位置（找得到才寫）。**只回報，不改檔案**，那些文件有別人在改

**DS25 要做到**
- `5-6.json` 的 `map` 和 `mac/browser-test` 的 `docs/levels/data/5-6.json` 的 `grid` 逐字比對。`zones` 和 W50 寫的一樣
- 每個畫面的三角形數、`5-6-lite.glb` gzip 後大小，對「建模的共同規則」的上限，寫明怎麼量的
- 和 W60 之前的 `3ada872` 比，列出改了哪些檔案。5-6 以外的店面檔案有變動就標出來
- 交件要附的東西逐項寫有沒有：自己檢查的表、和標準店的並排、改前改後的並排、檢查程式的結果

**DS26 要做到**
- 對照 `docs/REQUIREMENTS.md` 裡 12/25 宇用手機玩了以後的那幾條，一條一列：有做到（檔案和行數）、部分做到、沒看到、要用手機看才知道
- 特別看：重新整理或斷線後還對不對、1 到 4 人每個人看到的一不一樣、點擊的操作有沒有被改到

**DS27 要做到**（幫 5-3 加大成 13×9 的前置量化檢查，對應 `LEAD.md` §9 與 W53）
- 不改地圖、不改 `src/`、不重算星線，只輸出純事實報告 `docs/levels/drafts/5-3_SIZE_CHECK.md`
- 讀 `docs/levels/data/5-3.json`、`5-1.json`、`5-4.json` 與 `src/client/play/model/view.ts` 的視口換算邏輯，用程式算出：若 5-3 從 13×8 加大一排成 13×9（比照同為 13×9 的 5-4），在 `667×325` 和 `852×393` 兩個手機尺寸上每格幾 px（是否 ≥ 40 px 底線）
- 列出 5-3 現有可用格數（84 格）與 5-1（85 格）、5-4（13×9）的格數、桌位與走道瓶頸（對照 `audit.py` 與兩條路檢查現況）
- 算的腳本貼在 PR，不用提交

**DS28 要做到**（原 W37 轉交 DeepSeek 分攤，條件完全照上面 W37）
- `README.md`、`docs/HANDOFF.md`、`docs/ROADMAP.md`、`docs/playtest/FRIENDS_TEST.md` 還停在 12/23 的 18 關。改成現況：五個場地 30 關（23 關開放、7 關先鎖住）、經典 12 關排最前面、測試數量、載入大小、哪些只有電腦模擬過、哪些還沒測
- 只改過時的句子，不重寫整份、不加新章節；不改 devlog、CHANGELOG、ADR、`REQUIREMENTS.md`、`BENCHMARK.md`、`GDD.md`、`docs/levels/`
- 每個數字都要附來源或跑出來的結果；四份檔案裡找不到過時的「18 關」，每個連結都打得開

**DS29 要做到**（補 `src/client/platform/profile.ts` 與 `storage.ts` 的邊界測試）
- **審查結果**：在現在的 `mac/browser-test` 全過。疊上 #87 會有 1 則失敗，因為 #87 在 profile 多了一個 `own` 欄位。**#87 合併後**更新到最新，把「已存的合法 profile 直接沿用」那則的預期值補上 `own`，順便加一則舊資料沒有 `own` 時的情況
- 新增 `tests/unit/platform/profile-storage.test.ts`，只寫測試不改 `src/`
- 測：讀到壞 JSON、`null`、缺欄位、型別錯誤、過長或非法暱稱／ID、不存在的造型編號、重複呼叫與 `localStorage` 丟錯（隱私模式／空間滿）時的回退行為
- 先讀 `src/client/platform/profile.ts`、`storage.ts` 與 `src/client/play/store.ts` 裡怎麼用它，不要憑印象；抓到錯就留著會失敗的例子寫進 PR 說明，不改 `src/` 也不放寬斷言

**DS30 要做到**（已取消，代理主管已完成逐格比對並開出 W63／W64）

**DS31 要做到**（盤點 30 關餐廳玩法與教學／自助餐檯缺口，支援問題 19–21，純事實不改 `src/`）
- 讀 `src/shared/levels/data.ts` 全部 30 關，逐關列出：`service`（`table`/`counter`/`buffet`）、是否雙畫面、是否外帶／輸送帶／教學關（`teach`）、是否有 `buffet` 站點（幾格、對應菜名）
- 對照 `src/client/play/model/hud.ts`（`howTo`、`tipsFor`、`coachLine`）、`src/client/play/scene/overlay.ts:371-383`、`src/client/play/scene/play-view.ts:805`、`src/client/play/ui/kitchen.tsx:122`、`src/shared/sim/game.ts:303`，列清每種模式有哪些錯誤文案、缺了哪句玩法說明、教學關進場會不會出現 `--:--`、空自助餐檯看不看得出該補哪道菜
- 輸出 `docs/playtest/buffet-teach-audit.md`，只列事實、檔案和行號，不設計排版、不改 `src/`，直接給 Claude 修問題 19–21 參考

**DS9 要做到**
- `SOUND_LIST.md`：DS7 表 2、表 3 列的每一項改成現在的樣子，補上 `party` 事件（和換菜共用 `half`）。行號改成最新 `mac/browser-test` 的，每一個都打開檔案看過
- `BENCHMARK.md`：第 6 行和第 241 行的規則版次改成 `scoring.v1.json` 現在的 5。其他字和數字都不動
- 不改 `src/`，不加新音效。做一個 PR，說明列出改了哪幾行

**DS10 要做到**
- 從程式找出每一關實際會載入哪些 `.glb`、貼圖、字型（`src/client/play/scene/assets.ts` 和 `src/client/play/scene/theme-model.ts` 開始看），再量建置後的檔案大小，壓縮前後都寫
- 一關一列：檔名、大小、合計；最後列最大的五關，和「全部關卡都用到」的共用檔
- 精細版模型有沒有被載入，寫檔案和行數。算的腳本貼在 PR，不用提交

**寫報告的規矩**：每個問題寫檔案和行數、怎麼重現、嚴重程度。寫了建議修法，就先在本機套用跑一次，確定真的修好（不要提交），再寫進報告：#56 有一條建議照做會讓整桌客人永遠不來。沒有把握的標「推測」。沒找到就說沒找到，不要湊數。寫「通過」就要是自己真的跑過的，把結果貼上來。

**交件**：跑 `npm run check`，推上自己的分支，開草稿 PR，說明放報告和 [AI_COLLAB.md](AI_COLLAB.md) 第 5 節的交接單。

**不能碰**：和 Antigravity 那一節的「6. 不能碰」完全相同，而且**你不做建模**，W50 到 W56、W60 不是給你的。DS25 只核對數字。表格裡沒有你可以做的工作就停下來，在 #6 留言「[DeepSeek] 目前沒有工作」。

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

**W5 3b 客人走進門接到畫面**（已完成，#45 已合併）
- 客人從門走進來、走到座位、離開走同一扇門；門打開的動作、門聲和講話聲接上。計算都在 #34，畫面還沒有人用
- 椅子和大小桌先用方塊，等 Claude Code 的模型
- 鏡頭切換和另一區的邊緣提示：`model/screens.ts` 算好了，畫面還沒接
- 餐檯剩幾份要看得到。門、另一區、餐檯這三個畫面提示，是聲音關掉時唯一的提示
- 4-6 有 5 道菜（換新地圖後 4-5 有 4 道）：食譜欄的小圖不低於 16 px
- **順便修一個小錯**：`store.ts` 的 `reading` 只在值改變時重跑。載入中斷線的人，如果剛好在下一關載入時回來，值沒有變，就不會回報「載入好了」，其他人要白等 20 秒。把地圖編號放進那個值裡，再補一則會先失敗的測試
- 完成：ENTRANCE.md §6；`npm run check` 通過；弱網路情境改前改後都跑

**W22 在有顯示卡的電腦上比較新舊介面**（已完成，#46 已合併）
- 為什麼：4 人玩、其中一人網路差時，新介面平均 113 分、舊介面 151 分。連線、伺服器和規則的程式一行都沒變，那台測試機沒有顯示卡，一秒只有一兩格，一個動作要等 9 到 10 秒，這時差 1 秒就差 30 多分。所以分不出是新介面比較重，還是運氣
- 做法：舊的用 `503f788`，新的用最新的 `mac/browser-test`，同一台電腦、同一個 Chrome、沒有別的測試在跑。跑 `situations.spec.ts` 的混合房間（1-1）和 `rough.spec.ts` 的四人長名字，**新舊輪流各跑 5 次**
- 每次記：分數、星數、每秒幾格、點了幾次、一個動作平均幾秒。先確認 Chrome 真的用到顯示卡（`chrome://gpu` 或 WebGL 的 renderer 名稱），沒用到就寫明，不算數
- 不裝任何新東西，不改測試的標準
- 完成：一張對照表和一句結論。新的明顯慢就寫出最慢的是哪一段，由 Claude 開修正

**W6 經典 12 關**（已完成，全部合併）
- 完整規格：[classic.md](levels/drafts/classic.md)。前兩個場地是轉角披薩館（`4-1` 到 `4-6`）和海灣自助餐（`5-1` 到 `5-6`），12 張地圖和訂單在 [classic.json](levels/drafts/classic.json)
- 現有的台灣主題 18 關保留在後面，編號和紀錄不變
- 星線：讓 `tests/helpers/human.ts` 認得新工作站，再用 [STARS.md](levels/drafts/STARS.md) 同一套做法算（`star-sim.ts`、`stars.py`）。4-5、4-6、5-5、5-6 分兩個畫面
- 分兩個小 PR，一個接一個：**6a 轉角披薩館 `4-1` 到 `4-6`**，合併後再做 **6b 海灣自助餐 `5-1` 到 `5-6`**。每個 PR 的關卡都要帶著算好的星線
- 會改：`docs/levels/data/`、`src/shared/levels/`、`levels.py`、解鎖規則（classic.md §1）、`tests/`。**不要改 `src/client/`**，唯一例外是 `scene/kit.ts` 的 `VENUE_LOOK` 加一行 `'corner-pizza': { base: 'seaside' }` 當暫時配色（型別需要，#15 沒動這個檔）；選單縮圖、場地外觀、教學從 `1-1` 移到 `4-1` 都等 #15 合併。少了縮圖或外觀時畫面要能照常開，不行就寫在交接單，不要自己改介面
- 朋友已有的紀錄不能動，已經有紀錄的關一律開著，要有測試
- 星線目標和 18 關相同（STARS.md 的規則）。算出來達不到就寫明是哪一關、哪種人數，不要自己改難度數值，由 Claude 決定
- 12 關的新地圖 12/24 全部定案。自助餐在 W26 換，披薩館在 W23 換
- 程式和測試**不要寫死**地圖大小、座位數、門的位置、餐檯在哪一排。店裡面可以有牆格 `#`，檢查不能假設店是長方形
- 完成：檢查全過；機器人 1 到 4 人每關都玩得完；兩個畫面的關用 `screens.ts` 檢查過；附每關每種人數的星星比例表

**W26（原本的 W6b）自助餐：換地圖和兩個難度欄位**（已完成，已合併。Claude，從 #40 的進度開 `claude/w26-buffet`，保留原本寫好的部分。**這次只做 5-1 到 5-4**，下面寫到 5-5、5-6 的先不做）
- 先把最新的 `mac/browser-test` 併進來解衝突。#40 疊在 #37 上，#37 還沒合併也能先做
- **地圖、訂單、座位、減量**：`5-1` 到 `5-6` 整關換成 [classic.json](levels/drafts/classic.json) 的內容，拿 `claude/multi-ai-handoff` 上的版本。`swap_map.py` 會保留舊的訂單和 `loadAdjust`，所以這兩樣要自己換。文字說明在 [SHOPS.md](levels/drafts/SHOPS.md)，每組桌椅佔哪幾格在 [SEATING.md](levels/drafts/SEATING.md)
- **星線**：直接用 [classic-stars.json](levels/drafts/classic-stars.json)，`starTune` 從星線反推，再跑 `levels.py write`。不要跑 `tune`，會蓋掉
- **新欄位一，`buffet` 每格的 `start`**：開店時餐檯先放幾份，沒寫是 0，不能超過 `cap`。改 `types.ts` 的 `BuffetSlotDef` 和 `sim/kitchen.ts` 的起始存量。半場換上來的菜不套用，照舊從 0 開始
- **新欄位二，`patienceAdjust`**：人數 → 耐心倍數，寫法和 `loadAdjust` 一樣，沒寫是 1。改 `types.ts` 的 `LevelDef`、`levels/data.ts` 的讀取，和 `sim/game.ts` 裡三處 `patienceSeconds(...)`（客人入座的訂單、自助餐夾不到菜時重算的兩處）。等空盤的 30 秒不套用
- 兩個欄位都要讓 `levels.py check` 認得，也要寫進關卡格式說明。`rulesVersion` 照規矩加一。這一批只有 4-6 用到 `patienceAdjust`，W23 才換，先用測試裡的假關卡測
- 靠窗吧檯多一種 3 格的大小（5-5）：桌型的大小清單加 `[3, 1]`，畫面先用方塊
- **不能退步**：沒寫這兩個欄位的關，同一組亂數跑出來的分數要和改之前一模一樣，附對照
- 完成：餐檯起始存量、斷線重連後存量還在、耐心倍數、不寫欄位等於沒改，各有測試；機器人 1 到 4 人每關玩得完；新手和練過的各跑 100 場，三條星線的比例和 [SHOPS.md](levels/drafts/SHOPS.md) 的目標差很多就寫出來，不要自己調；`npm run check` 通過；弱網路情境改前改後都跑

**W23 披薩館 6 關換地圖**（已完成，由 Claude 做，已合併）
- `4-1` 到 `4-6` 換成 [classic.json](levels/drafts/classic.json) 的地圖，星線用 [classic-stars.json](levels/drafts/classic-stars.json)，做法和 W6b 相同
- **4-4 和 4-5 對調**：4-4 是外帶專賣，4-5 是露台晚餐（兩個畫面）。關卡還沒上線，沒有舊紀錄要搬；縮圖、解鎖、測試裡寫到這兩關的地方一起換
- 4-6 單人用 `patienceAdjust` 1.3，訂單和半場換菜也換了，整關照 `classic.json`
- 完成：和 W26 相同

**W24 客人的顏色每個人看到都一樣，剩下的一半**（Antigravity；W30 交出後再開分支）
- 已經做好的：客人的顏色跟著單號走（`scene/theme-model.ts` 的 `colorOf`），單號是伺服器給的，一般情況每個人看到的都一樣，一共 6 種顏色
- 還沒做好的：客人**續點**會換新的單號。一直在場的人靠 `model/guests.ts` 記得是同一位，顏色不變；續點之後才重連的人只看得到新單號，顏色就和別人不同
- 先寫一則會失敗的測試重現（兩個玩家加一個中途重連的），重現不了就寫明，不要改
- 做法建議：續點的訂單多帶一個「第一張單的單號」，畫面用它挑顏色。不能用掉規則原本的亂數，**同一組亂數跑出來的分數要和改之前一模一樣**，附對照
- 完成：桌邊、櫃檯、自助餐三種客人都有測試；`npm run check` 通過；弱網路情境改前改後都跑

**W30 整桌客人的牌子和倒數**（Antigravity）
- 為什麼：後期關卡會有一整桌客人一起到，先預告再開門。現在只有一行提示字和一段聲音，過幾秒就不見，斷線回來的人完全不知道，也看不出是哪一桌
- 規則在 `sim/game.ts` 的 `stepParty()`，說明在 `docs/levels/README.md`，有整桌客人的關卡用 `grep -l '"party"' docs/levels/data/*.json` 找
- 伺服器：預告開始到第一位客人進門這段時間，讓快照帶著「哪一桌、幾位、幾號 tick 開門」，重連的人也收得到。桌子還有人坐或沒收好而延後時，或最後不來了（牌子寫「不來了」約 4 秒再消失），也要看得出來。**不改規則、時間和亂數**，分數前後要一模一樣，附對照
- 畫面：在那張大桌上放一塊小牌子，寫幾位和倒數，例如「6 位 12」。倒數完還沒開門時，那張桌上**真的有髒盤**才寫「先收桌」，其他原因寫「等位中」。倒數時位置不能跳，牌子中心要在大桌上，有瀏海的手機（852×393）也一樣。樣子沿用現有訂單泡泡的底色、字型和圓角，不要新配色
- 要放哪裡的計算寫在新檔 `src/client/play/model/party.ts`，`scene/overlay.ts` 只負責畫。667×375 時字至少 12 px，**不能蓋住任何人的頭、桌上的盤子、訂單泡泡和門**，用 `tests/unit/play/bubbles.test.ts` 同樣的方法檢查每一關
- 兩個畫面的關：大桌在另一區時，邊緣提示也要看得到
- `scene/director.ts` 如果非改不可，只加一行傳資料，先在 #6 說，因為 W17b 也會改它
- 完成：上面每一點都有測試；`npm run check` 通過；附 4-6、5-6 在 667×375 的實際畫面

**W31 後期關卡的弱網路和斷線**（Antigravity；要在有顯示卡的電腦跑）
- 為什麼：現在的弱網路情境只用 1-1、1-2 這種小關。後期關卡多了兩個畫面、整桌客人、一批相同的訂單和自助餐檯，斷線時最容易壞的都在這裡
- 新檔 `tests/e2e/late.spec.ts`，用現有的 `cook.ts`，至少四個情境：① 3-6 一批「×4」做到一半有人斷線再回來 ② 4-6 整桌客人的預告期間斷線，回來時客人剛好在走進門 ③ 5-6 半場換菜時有人的網路很差，回來後餐檯剩幾份和別人一樣 ④ 兩個人在不同區，其中一人重新整理，回來時站在原本那一區
- 每個情境檢查：不會卡住、分數和存量兩邊一致、畫面上沒有多出或少掉的客人
- `cook.ts` 如果不會做某個新動作，可以補，但不能放寬現有測試。**不改 `src/`**：發現問題先寫成會失敗的測試，註明重現步驟，修正另開小 PR
- 完成：`docs/playtest/late-network.md` 一張表，每個情境跑 3 次的結果；`npm run check` 通過

**W32 後期關卡順不順**（Antigravity；要在有顯示卡的電腦跑，不改程式）
- 做法和 [performance.md](https://github.com/zhi816/messy-pot/blob/mac/browser-test/docs/playtest/performance.md) 相同，關卡換成 4-1（新店面）、4-6、5-6，4 人、大桌坐滿的時候量
- 每關記：每秒幾格、最久的一次停頓、三角形和繪製次數、進關卡等幾秒、下載多少 KB。CPU 1×、4×、6× 各一次，先確認真的用到顯示卡
- 之後食物模型接進遊戲會再量一次，所以把量測的步驟寫清楚，讓別人能照做
- 完成：`docs/playtest/late-performance.md`，和 performance.md 的舊數字並排，最後列出最重的三樣東西

**W33 偶爾失敗的伺服器測試**（Antigravity）
- `tests/server/entrance.test.ts` 第 54 行 `expect(await tickOf(code)).toBe(pausedTick)`：在 GitHub 的機器上偶爾差 1。看起來是記下 `pausedTick` 之後、暫停生效之前，伺服器又走了一格
- 改成等暫停真的生效後再記數字。**不能放寬成「差 1 也算過」，也不能跳過**
- 完成：這個檔案連跑 20 次都過，寫出原因

**W34 開放的 23 關都在真的 Chrome 玩完一次**（Antigravity；要在有顯示卡的電腦跑，不改程式）
- 只測上線要開的 23 關：1-1 到 1-4、2-1 到 2-6、3-1 到 3-5、4-1 到 4-4、5-1 到 5-4。鎖住的七關（1-5、1-6、3-6、4-5、4-6、5-5、5-6）不用玩
- 為什麼：原本 18 關試過，但那是舊地圖；後面 12 關還沒有在真的瀏覽器從頭玩到尾
- 用 `tests/e2e/play.spec.ts` 現成的「每一關」：`E2E_PORT=8798 E2E_WORKERS=1 E2E_LEVELS=1-1,1-2,… npx playwright test play`，一次放幾關，分批跑。跑之前先照「同一台電腦」確認沒有別的測試在跑
- 每關記：分數、星數、三條星線、送出幾份、走掉幾位、畫面錯誤、有沒有卡住、有沒有東西被邊緣切掉
- 每關附一張玩到一半的截圖（縮到寬 667），合成幾張總覽圖就好，全部加起來不超過 2 MB
- 4-1 的新地圖還沒放進去，用現在的就好，報告註明
- 發現問題：寫出關卡、第幾秒、怎麼重現、截圖，**不要自己改地圖或程式**
- 完成：`docs/playtest/all-levels.md`，23 列一張表，最上面寫「幾關沒問題、幾關有問題」。沒過的關重跑 3 次，寫幾次過

**W35 同一間房連玩很多關**（Antigravity；要在有顯示卡的電腦跑，不改 `src/`）
- 為什麼：宇和朋友會邊講電話邊一關接一關玩。手機記憶體小，每關多留一點東西，玩到第五關就會變慢或整頁重開
- 四個人同一間房連玩六關，順序 1-1、4-1、5-4、3-5、2-6、1-1（都是開放的關），每關玩完都回選關再開下一關。中間一個人重新整理一次
- 每關開始後第 60 秒記一次（兩個分頁就好）：`performance.memory.usedJSHeapSize`（先用 CDP 的 `HeapProfiler.collectGarbage` 清一次再讀）、每秒幾格、canvas 數量、有沒有 `webglcontextlost`、WebSocket 連線數
- 判斷：第一次和最後一次都是 1-1，比這兩次。記憶體多超過 20%，或連線、canvas 變多，就是有東西沒收掉。找出是哪一種，寫在報告，**修正由 Claude 或另開工作**
- 測試裡要有真的門檻，不能只印數字。平常不要跟著全部測試一起跑（用環境變數 `E2E_SOAK=1` 才跑），用法寫在檔頭
- 完成：測試檔、`docs/playtest/soak.md` 一張表加結論，連跑兩次結果差不多

**W36 免費額度夠不夠**（Antigravity；不改 `src/`）
- 為什麼：伺服器只用 Cloudflare 免費方案是硬條件。`tests/server/budget.test.ts` 只看過一局四分鐘的寫入，後期關卡客人多、整桌一起來，還沒算過
- 照 `budget.test.ts` 的做法另開 `tests/server/late-budget.test.ts`：3-6、1-6、4-6、5-6 各四個人從開店玩到結算，數資料庫和房間寫入幾列、每位玩家收到幾 KB 和幾則訊息、房間醒著幾秒
- 其中一關加一次斷線 15 秒再回來，看補資料多大
- 免費方案每天的上限到 Cloudflare 官方文件查當天的數字，附網址和查的日期，不要憑印象
- 完成：測試有明確上限（寫入照現有的「一局不到 150 列」，要放寬先寫原因給 Claude 決定）；`docs/playtest/free-plan.md` 用一句話回答「一天可以玩幾局」，再附算法

**W37 文件對齊 30 關**（Antigravity；只改文字）
- `README.md`、`docs/HANDOFF.md`、`docs/ROADMAP.md`、`docs/playtest/FRIENDS_TEST.md` 還停在 12/23 的 18 關。改成現況：五個場地 30 關、經典 12 關排最前面、測試數量、載入大小、哪些只有電腦模擬過、哪些還沒測
- 每個數字都要自己跑出來或指得出來源，寫在 PR。不確定的寫「還沒測」
- 只改過時的句子，不重寫整份、不加新章節。以前的日期紀錄（devlog、CHANGELOG、12/23 的試玩報告、ADR）不要改
- `REQUIREMENTS.md`、`BENCHMARK.md`、`GDD.md`、`docs/levels/` 不要動，看到不對的寫在 PR
- 完成：四個檔案裡找不到過時的「18 關」，每個連結都打得開

**W38 下載了哪些模型，自動看著**（Antigravity；只加測試）
- 為什麼：現在所有檔案壓縮後 3,167 KB，接下來食物和六間大店會再加。上限 5 MB（ADR-0007），模型有精細版和精簡版，遊戲只能帶精簡版
- `tests/unit/download.test.ts` 檢查：`src/` 用到的每個 `.glb`，如果 `assets/glb/` 裡同時有精細版和 `-lite`，一定要用 `-lite`；用到的檔案真的存在；`manifest.json` 有登記
- 另外算出兩個數字並印出來：一開始就下載的（`assets.ts`），進新店面關卡才下載的（`theme.ts`），各多少 KB（gzip）
- 讀原始碼找 `import … from '….glb?url'` 就好，不要寫死檔名，之後多了新檔案不用改測試
- **不要改 `scripts/check-size.mjs`、`assets/`、`scene/`**，那些有人在改
- 完成：把一行改成沒登記的檔案，再把一個 `-lite` 改成暫時放進去的精細版檔名，兩次測試都會失敗（把失敗的輸出貼在 PR，再改回來）

**W39 新地圖重跑弱網路和順暢度**（Antigravity；要在有顯示卡的電腦跑）
- 11 張地圖改過走道，客人和廚師走的路變了。重跑 `npx playwright test situations rough`，順暢度量 4-1、5-4、2-6 三關（都是開放的）。`late.spec.ts` 用的 3-6、4-6、5-6 上線先鎖住：鎖關還沒合併就一起跑，已經合併就跳過，報告寫明
- 每關等客人坐滿才開始量。量測腳本放進 `docs/playtest/`，讓別人能照做
- 不改測試。有失敗的重跑 3 次，寫幾次過、哪一步失敗
- 完成：兩份報告各加一節「2026-12-25 之後的地圖」，和前一次並排

**W40 星線重看一次**（Antigravity；W21 合併後；只提建議）
- W21 之後模擬玩家會自己拿洗好的盤子，有些關分數變高（1-3、1-6、4-3）。11 張地圖也換了。用 `tests/helpers/human.ts` 新手、普通、熟練三種，30 關 × 1–4 人，每格至少 30 場
- 標準照 [STAR_PROPOSAL.md](design/STAR_PROPOSAL.md) 最後定案的那幾條：新手團一星 94% 以上、兩星 50% 以上（每家店第 5、6 關 30% 以上），第一次玩三星 10–40%，練過的團三星 60–95%；兩星不超過三星分數的 70%
- 特別看 4-2 一個人、5-6 兩個人
- 完成：`docs/playtest/star-check.md`，只列不符合的格子和建議數字、理由。**不改 `docs/levels/data/`、`scoring.v1.json`、耐心**，由 Claude 決定

**W41 其他關卡的客人也換成豆豆人**（Antigravity；接在 W44 後面）
- 現在只有有新店面的關卡（`theme.ts` 的 `loadTheme`）用豆豆人，其他關還是舊客人。模型在 `assets/glb/guests/guests-lite.glb`（160 KB），只接線，**不改模型**
- 做法：把 `Theme` 裡管豆豆人的部分（`colorOf()`、`guest()` 和它們用到的資料）搬到新檔 `scene/beans.ts`，`Theme` 改成拿它來用。`play-view.ts` 的 `Guest` 改收這個，`theme` 只留給店面。`director.ts` 進任何一關都下載客人檔，載好以前先用舊客人，下載失敗就一直用舊的，照 `dressUp`、`redress` 的寫法
- 要小心：舊椅子的椅面高度和新店面不同，現在有店面時 `Guest` 不用 `at.y`，換到舊店面要重新對，不能浮起來或陷進椅子。站著的、走進門的、靠鏡頭那一側的都要看
- 顏色一樣跟著單號，重連後不能變，`guests.test.ts` 現有的測試全過
- 完成：30 關都用豆豆人；客人檔只下載一次；4-1 的畫面前後一樣；附 1-3、2-5、3-6、4-6、5-6 在 667×375 的畫面；`npm run check` 通過

**W42 盤子在桌上怎麼擺**（已通過，#66；接畫面在 W45）
- 為什麼：宇要確認桌子放不放得下盤子（`REQUIREMENTS.md`「盤子」那一節）。現在 `play-view.ts` 不管客人坐哪一邊，兩道菜都是前後各移 0.14 公尺。1 格桌上下對坐、各兩道菜時（例如 4-2），中間那兩份幾乎疊在一起，外側那份超出桌邊。兩人坐相鄰兩邊時，一人一盤也會碰到（1-5、1-6、5-2、5-6）
- `src/client/play/model/plates.ts` 寫一個純函式：給地圖、座位、幾道菜，回傳每一份的位置和大小。原則上**同一位客人的菜沿著他面前的桌邊左右排**，每一份都離自己的主人最近。髒盤和小費也要有位置，兩個不能疊在一起
- 廚房裡（檯面、水槽、盤架、手上）的大小不改，只有客人桌上的另外算。每種桌子可以有自己的大小，不要每一關寫死
- 測試：有桌子的每一關，全部坐滿、每位都是那一關最多的菜數（用 `cycleOf` 算，換菜前後和 1 到 4 人都算），盤子互相不重疊、不超出桌子。直徑用模型真的尺寸（`foods.json`），不要自己估
- 不能比現在兩道菜時的 0.72 倍更小。放不下的不要再縮，把關卡和桌子列在 PR，由 Claude 決定
- 完成：測試全過；把其中一張桌子故意改回舊的擺法，測試會失敗（輸出貼在 PR）；PR 附一張表：每種桌子、幾個人、幾份、多大

**W49 髒盤一眼看得出來**（Antigravity；接在 W47 後面，從它的分支開）
- 為什麼：W43 的截圖放大看，在吃和吃完都是白盤子加一小塊咖啡色，分不出來。這是宇特別要求的
- **吃完**（1、2 個髒盤）：盤子本身也要變色，用灰褐色，不要全白；醬汁抹開，蓋住盤面約六成，再加幾顆碎屑。用程式畫，不做模型
- **在吃**：食物最小縮到 0.45 倍就停，不要縮到像一塊污漬。時間到了直接換成髒盤
- **硬幣**：盤子真的半徑是 0.203 m（模型 0.338 × `kit.plate` 1.2 ÷ 2），硬幣 0.125 m，兩個中心至少要離 0.34 m。桌子放不下就把髒盤縮小，不能小於 0.72 倍
- 盤架、手上、水槽的髒盤也一起變，乾淨盤子不變。不改 `src/shared/sim/`
- 完成：測試量「髒盤的平均顏色和乾淨盤子差多少」「食物最小幾倍」「硬幣和盤子不重疊」；附 4-2、5-4 在 667×375 的在吃、吃完、收走，三張並排，圖上直接寫字，再附一張放大的

**W43 在吃、吃完、收走看得出差別**（已通過，#70；還差的在 W49）
- 規則已經有，不用改 `src/shared/sim/`：`wire.on` 是桌上的菜，`wire.eat` 是正在吃，`wire.d` 是髒盤數
- **在吃**：食物隨時間變少（只縮食物，盤子不變）。**吃完**：變成髒盤。**收走**：桌面清空，只留小費
- 髒盤用 `foods-lite.glb` 裡做好的 `ware_plates_dirty`（三個疊在一起），取代 `food.ts` 的 `dirtyShape` 自己畫的，3 個以上用它，桌上、手上、水槽都一樣。1、2 個時先用原本的畫法，但要和乾淨的盤子一眼分得出來。容器不是盤子的關卡維持原樣
- 單個髒盤如果需要新模型，寫進 `docs/art/FOOD_MODELS_NEEDED.md`，由 Claude Code 做，**不要自己做模型**
- 髒盤和小費現在放在同一點，硬幣會壓在盤子上，要錯開
- 完成：三種狀態各有測試；重連後看到的一樣；附 4-2、5-6 在 667×375 三種狀態的畫面；分數和事件前後相同

**W44 該收去洗的提醒**（Antigravity；現在能做，要有 W45。截圖改附開放的 4-2、5-4，鎖住的關只要測試）
- **順便補 W45 的圖**（不改程式）：4-2 和 4-6 的長桌、5-2 的 2 號桌、1-6 的小圓桌，**每個位子都坐人、每人兩道都送到**，667×325 各一張。#85 的圖裡桌子大多是空的，看不出坐滿時擺得好不好
- 查過了，目前沒有這種提醒，只有整桌客人快到時的一行字「先把大桌收好」
- 圖示：桌上有髒盤（`wire.d`）就在那張桌子上方放一個小圖示，畫盤子加水滴，樣子和配色沿用訂單泡泡。**一張桌子只放一個**，拿走就消失。不能蓋住訂單泡泡、客人的頭、廚師名牌和門，照 `model/tags.ts` 找空位的做法。版面改變時才重算，不要每格都算
- W30 的牌子已經在那張桌子寫「先收桌」時，不再放圖示。分兩個畫面的關，髒盤在另一區也要看得到提示
- 聲音：剛變髒時響一次輕的，半秒內好幾個一起變髒只響一次；重連、剛進關卡時不補響。寫進 `SOUND_LIST.md` 和 `ASSET_REGISTER.md`
- 完成：位置、響幾次、重連、兩個畫面都有測試，每一關坐滿時沒有蓋到東西；附 1-6、4-6、5-6 在 667×375 的畫面

**W45 新的擺法接到畫面**（#85，程式通過，等合併）
- **先改直徑**（W42 的規格漏寫了）：盤子畫出來時還會乘 `kit.plate`（1.2）。乾淨盤子和單個髒盤是 0.338 × 1.2，兩個髒盤約 0.418，三個疊的是 0.392 × 1.2。從 `foods.json` 和 `kit.plate` 算，不要再寫死；`scale` 就是畫面上的 `slot.size`
- 每張桌子只要放得下**那一關真的最多幾道菜**（`docs/levels/drafts/TABLE_LOAD.md`），1-3、1-4、1-5 每人只有一道
- 照真的大小算，只有兩張桌子放不下兩人各兩道：1-6 的小圓桌、5-2 的 2 號桌（新舊地圖都是）。**這兩張可以縮到 0.65 倍**；5-2 那張兩人坐相鄰兩邊，四份排成 2×2，斜對角那兩份離兩位客人一樣遠沒關係，一人一份。其他桌子還是不能小於 0.72
- `play-view.ts` 的菜、髒盤、小費，和 `bubble-plan.ts` 避開盤子的計算，都改用 W42 的函式，不能兩邊各算各的。`plateOf` 沒人用就刪掉
- 自助餐一位客人只拿一個盤子，確認看起來是一盤裝幾樣菜，不是幾盤疊著
- 完成：現有泡泡測試全過；分數不變；附每種桌子坐滿的前後對照圖，667×325 和 852×393，圖上直接寫「前」「後」和關卡；看不出是哪道菜的列出來

**W46 暱稱和房號的三個小錯**（Antigravity；現在就能做）
- 測試已經寫好，在 `deepseek/ds3-names-codes`（#63）。從 `mac/browser-test` 開分支，合進那條分支，改到 18 則全過。**不改測試**
- `name.ts`：長度上限 80 改成裝得下 12 個最長的家庭表情符號（132），超過時少留幾個字，不要整個拒絕。再擋掉看不見的 U+200C、U+00AD；表情符號要用的 U+200D 留著
- `codes.ts`：`ß`、`ﬆ` 這種一個變兩個的字不收，全形照樣收
- 先看伺服器和資料庫有沒有別的長度限制，寫在 PR
- 完成：`npm run check` 通過；PR 寫明包含 #63

**W47 六間兩個畫面的店和輕量版設備**（已通過，#78）
- 做法、上限和完成條件都在 [HANDOFF_TWO_SCREEN_SHOPS.md](tech/HANDOFF_TWO_SCREEN_SHOPS.md)。模型都做好了，不改模型
- 鎖關名單 `src/shared/levels/release.ts` **不要動**。審查通過後由 Claude 決定哪一關打開

### 建模的共同規則（W50 到 W56、W60）
宇的要求：照定案的東西做，不能亂做。**看起來是新的想法，就先寫在 PR 問，不要直接做進去。**

**動手前要讀的，全部讀完**（店面分支上沒有的，用 `git show <分支>:<檔案>` 看）

| 檔案 | 在哪條分支 | 看什麼 |
|---|---|---|
| [REQUIREMENTS.md](REQUIREMENTS.md) | `claude/multi-ai-handoff` | 「店面、檯面和盤子」「門口、座位、桌椅」、第 5 節美術 |
| [ART_BIBLE.md](art/ART_BIBLE.md) | `claude/multi-ai-handoff` | 風格和配色 |
| `docs/levels/drafts/SHOPS.md` | `mac/browser-test` | 「每一關」「共同規則」「照新地圖重做的店面」 |
| `docs/art/shops-v1/README.md`、`TWO_SCREENS.md`、`KIT_LITE.md` | `claude/shop-spaces-v1` | 做好的店長什麼樣、零件清單、檢查、出圖的方法 |
| `art/README.md` | `claude/shop-spaces-v1` | 怎麼重建、單位和顏色 |

再把 `docs/art/shops-v1/` 裡做好的店的 `*_phone.jpg` 真的打開來看。看不到圖就先說看不到，不要照文字猜。**那個資料夾的五張 `compare_*.jpg` 有別人遊戲的截圖：不看、不複製、不照著做。**

**分支和檔案**
- 從 `origin/claude/shop-spaces-v1` 開 `antigravity/<編號>-<關卡>`，草稿 PR 的目標也是 `claude/shop-spaces-v1`。不要推到那條分支
- 一間店一條分支、一個草稿 PR
- **只加新檔**：Blender 程式（例如 `art/blender/shops_7.py`）、精細版和輕量版的 GLB、JSON、圖。原始程式一定要一起交，不能只交 GLB
- **不改**：做好的店面、`kitchen-kit*`、桌椅、門、地板、角色、客人、`shops.glb`、`shops-lite.glb`、`shops.json`、`manifest.json`。登記新店和出圖需要在清單多加一行（`shops_late.py` 的 `LEVELS`、`shop_scenes_late.js`、`shop_sheets_late.py` 的 `NAMES`）可以，不要改別人的那幾行
- 一個畫面的店也要一關一個檔案（`<關卡>-lite.glb`、`<關卡>.json`），另寫一支新的重建腳本，不要重新產生五間店共用的檔案
- 不改 `src/`、不改地圖、不接進遊戲、不動鎖關名單

**工具**
- 需要 `bpy==5.3.1` 和 gltfpack 1.3.0，照 `art/README.md`。只裝在自己 clone 的資料夾裡的虛擬環境，不裝到整台電腦
- 出圖腳本寫死了 Linux 的中文字型路徑，Mac 上改成找得到的那個。這一行可以改，但 Linux 上也還要能跑

**地圖一格都不能動**
- 照最新 `mac/browser-test` 的 `docs/levels/data/<關卡>.json`，JSON 的 `map` 要和它的 `grid` 一字不差，貼出比對結果
- `=` 是能放東西的檯面，上面不放裝飾。`#` 不能看起來像檯面，做成牆、窗、柱子、高櫃，店外的做成街景
- 走道從地面到頭頂都是空的。椅背、裝飾、植物都不能伸進來。盆栽要少
- 後、左、右三面牆完整高度，前面矮牆收邊。客人站在店外的關，那一側要開著，看得到客人。手機畫面四個邊都不露空背景
- 乾淨盤子、水槽、洗好的盤子放哪裡，一眼要看得懂

**大小**

| | 上限 |
|---|---|
| 輕量版店面外殼 | 每個畫面 14,500 個三角形（檢查程式的 `LIMIT`） |
| 整個畫面：外殼、地板、門、桌椅、輕量版設備 | 40,000 個。做好的店是 14,760 到 22,004，盡量在 22,000 以內 |
| 輕量版檔案，gzip 後 | 兩個畫面 140 KB，一個畫面 65 KB |

精細版只給檢查和拍圖，不進遊戲。

**下載大小要守的是「第一次下載＋一關」**：
- 店面只有進那一關才下載，不是一開始全部載。所以**一間店一個檔案**，不能幾間包在一起。現在 4-1 的檔案包了五間店，進 4-1 會多載四間沒用到的，那四間接進遊戲時要拆開
- 第一次下載＋一關（gzip 後，不含名字用的字型）：4-1 現在約 1,720 KB。W47 之後最大的一關估計約 1,540 KB（DS17 會重算）。**每一關都不超過 2,000 KB**
- `npm run build` 的 5,120 KB 檢查算的是**全部檔案加起來**，包括每一關的店面和十個名字字型，沒有人會一次全下載。30 間店都做完估計約 4,850 KB，還過得了。上限和檢查程式都不要改，快超過就先回報

**都是我們自己的原創**：不照抄任何遊戲、店家或角色的圖案，不用現有品牌的標誌、字體、包裝。招牌用圖案，不寫別人的店名。

#### 豐富度
宇 2026-12-25 的要求：**裝飾要符合那間店的風格，不是同一個東西複製貼上；窗戶要大到看得到外面；牆壁和店家要豐富。**地圖格子和可用的檯面都不變，變的是牆、窗、材質、擺設。

**標準店**：`docs/art/shops-v1/` 的 `4-2_phone.jpg`、`5-1_phone.jpg`、`4-5_phone.jpg`、`4-6_phone.jpg`。動手前四張都打開看，再看標好編號的對照圖 [5-6_notes.jpg](art/richness/5-6_notes.jpg)（紅色是要改的，綠色是標準店怎麼做）。學的是做法，不是把那四間的東西搬過來。

下面的「面」是一個畫面裡看得到的每一面牆，兩個畫面的店，兩個畫面分開算。px 都用 852×393 的手機畫面量。

| | 要做到 |
|---|---|
| **窗戶** | 主要的窗在後牆至少 50 px 寬，在左右牆至少 60 px 高（大約一格寬、一個人高）。看得到窗外這間店自己的景色，不是一片純色。形狀和窗框照店的主題做 |
| **窗戶不複製貼上** | 不能整排同一種小窗。要連成一排就做成大片的景觀窗，像 5-1 右牆。同一個畫面的另一面牆，窗的形狀、大小或組合要不同 |
| **每面牆有自己的主題** | 一句話說得出這面牆是做什麼的（例如「備料牆」「看海的牆」），至少兩種材質（例如木板加腰牆、磚加灰泥），至少三種不同的東西 |
| **左右不對稱** | 左牆和右牆的材質、窗、擺設不能互相照抄 |
| **不留大空白** | 牆上連續空白不超過三格寬。也不要用小圖案一個一個貼滿 |
| **不靠重複** | 同一個小擺設（木桶、繩圈、救生圈、掛畫……）一個畫面最多兩個，而且不能擺成左右一對。燈和真的設備不算 |
| **主角擺設** | 每間至少一件大的、一眼認得出是這一關的東西，像 4-2 的磚窯、4-6 的夾娃娃機。放在 `#` 格或店外，手機畫面裡完整看得到 |
| **檯面** | 檯面格子不變，但外形要有變化：圓角、弧形收邊、不同的櫃門或側面材質，至少兩種做法。不能全部是同一種直條櫃 |
| **地板** | 內場、外場之外，再加一點這間店才有的變化（鑲邊、拼花、換方向的木板、入口的一塊），不能影響看清楚走道 |
| **看得到** | 牆上的重點放在手機畫面裡看得到的高度，不能被上緣切掉，也不能被訂單泡泡、人、檯面整個蓋住。被切掉的不算數 |
| **和別間不同** | 和同一家餐廳的每一間、和前後兩關比，外形、窗、檯面、地板、主角擺設都說得出差別 |

- **不要用植物補空間**，也不要塞到走道。`=` 上面不放裝飾。東西多但要看得清楚：牆上的顏色比客人、菜、泡泡安靜
- 三角形和檔案上限不變。5-6 現在的外殼是 10,056 和 9,097，還有四、五千可以用；先用在大窗、主角擺設和牆面材質，不要用在一堆小東西
- 在這張表的範圍裡，窗、擺設、材質可以自己設計，不用先問。會動到格子、設備位置、檯面數量的才先問

**交出時多附兩樣**
- [ ] 一張自己檢查的表，每面牆一列：主題、材質、三種以上的東西、窗戶幾 px、手機畫面裡看不看得到。沒做到的老實寫
- [ ] 和四間標準店裡最像的一間並排，同樣大小、同樣角度。先問自己「拿掉關卡名稱，看得出是哪一關嗎？哪一面牆比較空？」，有就先補再交

**不夠豐富就退回**，和格子錯、破面一樣，不是「下次再改」。以後每一間店都照這一節審。

**完成條件**
- [ ] 檢查程式（`qa_zones.py`，一個畫面用 `qa_shops.py` 同一套）全過，貼出完整輸出。不能放寬數字，不能跳過
- [ ] 手機橫向 852×393 的完整畫面，用遊戲的鏡頭角度：有客人和廚師的一張、空店面一張
- [ ] 一張並排：左邊是工作說明指定的那間做好的店，右邊是這間，同樣大小、同樣角度
- [ ] 「豐富度」每一列都做到，附自己檢查的表和標準店並排圖
- [ ] 小手機 667×375、動線圖（兩條不重疊的路）、精細版和輕量版對照
- [ ] 精細版自己放大看過：沒有縫、破洞、穿模、閃爍、稜角
- [ ] 三角形和檔案大小的表，每一欄都是量出來的
- [ ] PR 最上面用自己的話寫理解的需求，10 行以內；沒做、沒看過的寫清楚
- [ ] **交出後不要開下一間店**，先去做板子上其他工作。Claude 比對過，再給宇看，兩關都過才算好

**W60 店面 5-6 裝潢重做**（Antigravity 建模對話；**先做這件**）
- 為什麼：宇說方向可以，但裝飾像重複貼上，窗戶太小沒有人看得到，牆上只貼幾個圖案，很單調。**是再優化，不是整間推翻**
- **留下來的**：格局、地圖、設備、桌椅、兩個畫面的範圍、船艙的外形、奶油白配深藍和柚木色。只有 5-6 要改，別間店都不動
- 接著在 `antigravity/w50-shop-5-6`（#80）往下推，不用開新 PR，標題加上 W60。W50 寫的材質和不能做的事仍然算數

照 [對照圖](art/richness/5-6_notes.jpg) 的紅色編號改：
| 編號 | 現在 | 改成 |
|---|---|---|
| 1 船艙後牆 | 一整排同樣的小圓窗，上緣被切掉 | 兩三扇黃銅框的大景觀窗，看得到海面、遠處的港口和別的船，每扇窗外的景不同。船舵、招牌往下移到看得到的高度 |
| 2 船艙左牆 | 大片空白，圓窗加一個船錨 | 這一關的主角擺設放這裡，例如駕駛台：舵輪、羅盤、黃銅望遠鏡，後面一扇和後牆不同形狀的窗 |
| 3 船艙右牆 | 又是同樣的圓窗 | 船上的飲料吧：弧形木酒架、杯架、掛著的船鐘、一串不同花色的信號旗。不用再放圓窗 |
| 4 檯面 | 全部同一種藍色直條櫃 | 長餐檯做圓弧收邊、側面換木板拼條和黃銅腳桿，靠牆的櫃子維持藍色 |
| 5 角落 | 木桶、繩圈、藍色平台一直重複 | 每個角落一件不同的東西，例如疊好的行李箱、救生衣櫃、捲好的纜繩、保溫茶桶 |
| 6 廚房兩面牆 | 同樣的磚、同樣的窗，左右一樣 | 左邊是洗滌備料牆：白磁磚、掛鍋、瀝水架、一扇大圓窗。右邊是輪機牆：鉚釘鋼板、粗細不同的管線、壓力錶、傳話的黃銅管，不放圓窗 |

- 地板：船艙的甲板加一圈深色鑲邊，入口拼一塊羅盤圖案；廚房的磁磚加一條深藍邊
- 右欄是建議，可以換成更好的，但每一號都要解決，也都要符合「豐富度」的表
- 不要做成 5-1（燈塔、一整排白框拱窗）、5-5（珊瑚色百葉窗、深色木棧板）
- 完成：共同規則的完成條件、「豐富度」的兩樣、檢查程式重跑全過；多附一張**改之前和改之後**的並排（兩個畫面都要）。並排的標準店用 4-6

**W50 店面 5-6 渡輪大餐**（#80。地圖、大小、檢查都通過；**外觀退回，照上面的 W60 重做**）
- 13×15，兩個畫面：`zones` 上面 `[0,0,13,8]` 是船艙客席，下面 `[0,7,13,8]` 是廚房，中間那一排兩區都看得到，做法照 `TWO_SCREENS.md`「兩區共用的那一排」
- **照著做的店：5-5 炸物碼頭**（`shops_4.py`、`5-5_phone.jpg`）。同一家海灣自助餐，精細程度、牆高、光線、鏡頭都要一樣，外形和顏色不能像
- 外形：船艙。四個角是圓的，上面那區兩側牆微微往內收。`SHOPS.md` 說的尖船頭是舊地圖的，不要做
- 材質：奶油白船板牆、深藍腰線、淺柚木甲板地板、黃銅色窗框。5-5 是珊瑚色百葉窗和深色木棧板，這兩樣不要再用
- 招牌物件：以 W60 為準。原本寫的「一排圓窗」不要再照做。下面廚房保留船上的白色通風管
- 門在上面 `(8,0)`。小木桌 `(9,3)`，六人橢圓大桌 `(3,3)` 佔 3×2，用現有的 `tables-lite.glb`，不要自己做桌子
- 新檔 `shops_7.py`，在 `shops_late.py` 登記 `5-6`，用 `SHOPS=5-6 ./build_late.sh` 重建

**W51 店面 5-4 燈籠夜席**（Antigravity 建模對話；W60 通過後）
- 13×9，一個畫面，十字形的老屋，左右兩翼坐客人，中間是廚房。門在左牆 `(0,3)`。小木桌 `(2,5)`、`(10,5)`、`(6,6)`
- **照著做的店：5-1 港邊第一盤**（`shops.py` 的 `shop_5_1`）。同一家店的桌椅和門，但這間是晚上
- 材質：深胡桃木柱、米色灰泥牆、格子窗。招牌物件：一排紙燈籠。窗外是傍晚的巷子和暖色燈光，畫面不能暗到看不清楚菜
- 不要做成巷口小館 1-6 的紅磚和紅白遮雨棚

**W52 店面 4-4 外帶專賣**（Antigravity 建模對話；W51 通過後）
- 13×8，一個畫面，上面兩角斜切的窄店。沒有門、沒有座位，客人站在下面的街上
- **照著做的店：4-1 開幕第一爐**的磚和磁磚做法，**客人站在店外的做法照 3-6 右邊那區**
- 下面一整排是微微往外彎的外帶櫃檯，`P` 是出餐口，要看得出來。中間直的一座是三個烤箱加砧板
- 材質：番茄紅和米白的遮雨棚、白磁磚、木櫃檯。招牌物件：屋簷上一個大披薩盒造型的招牌。街上有路燈和等外送的機車

**W53 店面 5-3 花間小館**（Antigravity 建模對話；**先不要做**）
- 現在是 13×8，可用 84 格，比前面 5-1 的 85 格小。**決定加大一排，變 13×9**，可用格要比 85 多
- 開工前要先過三關，由 Claude（或代班的主代理）安排，建模對話不要自己改地圖：手機 667×325 一格還有 40 px、客人走道和座位檢查通過、重新模擬 1 到 4 人並重算**這一關**的星線
- 三關都過，工作表會寫「可以」。做不到 40 px 就先跳過 5-3，不要硬做
- **第一關算過了，沒過**（DS27，#99；Claude 用新店面的近鏡頭重算過）：13×9 在 667×325 一格是 37.9 px，舊鏡頭 36.0 px；667×375 是 41.8 px、852×393 是 44.0 px，這兩個有過。已經開放的 4-2、4-3 也是 13×9，大小相同。照規則先跳過 5-3，要不要比照 4-2、4-3 放行由主代理決定
- **照著做的店：5-2 草地俱樂部**。左邊廚房、右邊花園客席，直的長餐檯隔開。盆栽不能放進店裡，花都在窗外

**W54 外帶披薩盒和培根起司沙拉**（Antigravity 建模對話；W60 交出後就能做）
- `ware_pizza_box_open`（打開，看得到裡面的披薩）、`ware_pizza_box_closed`。大小要裝得下現在的披薩，也不能超出一格檯面。盒子上的圖案自己畫，不寫字
- 培根起司沙拉：現在是切好的莫札瑞拉加切好的培根，幾乎全白。做一個新的 `dish_bacon_cheese_salad`，深紅色的培根要在最上面，縮到 22 px 還看得出兩種顏色
- 先看 `mac/browser-test` 的 `docs/art/FOOD_MODELS_NEEDED.md` 和 `docs/art/late-foods/README.md`，再看 `claude/festive-ritchie-eru18e` 的 `art/blender/pizza.py`、`wares.py`。**這件從那條分支開**，草稿 PR 也以它為目標
- 每件輕量版最多 1,100 個三角形，新檔 `takeaway-lite.glb` gzip 後 20 KB 以內。不重新產生 `foods-lite.glb`
- 附圖：新舊並排，正常大小、40 px、22 px 各一張，旁邊放番茄起司沙拉

**W55 樣張 1-1、W56 其他 14 關**（Antigravity 建模對話；W55 接在 W52 後面，W56 等 W55 通過）
- 1-1 到 1-4、2-1 到 2-6、3-1 到 3-5 現在用程式畫的牆，沒有自己的店面
- 15 間的設計方向已經核准：外形、材質、招牌物件、相鄰兩關不能像，照 [SHOPS_FRONT.md](levels/drafts/SHOPS_FRONT.md)
- **W55 只做 1-1**，照「豐富度」做。1-1 左邊整面開著，所以後牆、右牆和攤車本身要特別有內容。已經開工的也照新規則補。DS14 的 `SHOP_FACTS.md`已經核對過，大小和客人位置都和設計一致，格子的座標直接看那份
- 1-1 的客人站在左邊店外。手機大小的圖**一定要看得到客人的臉和頭上的訂單泡泡**，看不到就算沒做完。做不到就寫原因，不要改鏡頭和地圖
- **照著做的店**：木頭和帆布的精細程度比照 1-6，大小照 1-1 的地圖
- W56 等 1-1 樣張通過後才拆成一關一件，順序寫在設計文件

**W62 鎖起還沒建新款的 18 關（宇 22:32 指示，排進 0.1.2）**（Antigravity 原本的對話／Antigravity 2；**最先做這件**）
- 為什麼：宇 22:32 明確要求「根本還沒建新款（遊戲裡全部是舊款，18 關）這些先鎖起來」
- 做法：在 `src/shared/levels/release.ts` 保留原本 7 關雙畫面（`1-5`、`1-6`、`3-6`、`4-5`、`4-6`、`5-5`、`5-6`），再加入尚未建 3D 新款店面的 18 關（`1-1`、`1-2`、`1-3`、`1-4`、`2-1`、`2-2`、`2-3`、`2-4`、`2-5`、`2-6`、`3-1`、`3-2`、`3-3`、`3-4`、`3-5`、`4-4`、`5-3`、`5-4`），共鎖 25 關，只留 `4-1`、`4-2`、`4-3`、`5-1`、`5-2` 共 5 關開放；同步更新 `tests/unit/levels.test.ts`（及其他受 `RELEASE.soon`／開放數影響的測試）與 `docs/decisions/0048-test-build-locks.md`
- 不能動：`src/client/play/ui/`、`screen.ts`、`styles.css`、關卡地圖、`__SOON_LEVELS__:[]` 測試機制
- 完成：`npm run check` 全過；附選關畫面截圖（`667×325` 或 `852×393`）確認這 18 關顯示「即將開放」、開放 5 關可選

**W63 把宇核准的 4-2、4-3、5-1 店面拆成獨立檔並接進遊戲**（Mac 的 Claude Code；**等 #87 合併，拆成三個 PR**）
- **一間店一個 PR，照順序，前一個合併了才開下一個**：
  1. **4-2**：帶上共用的載入程式，和下面第 1、2 點的修正
  2. **4-3**：帶上下面第 3 點的紅色可樂
  3. **5-1**：自助餐店面
- 每個 PR 只把那一關加進 `SHOP_LEVELS`，只放那一關的模型檔，其他關不變
- **已經有做好大半的 #98**（`antigravity/w63-wire-4-2-4-3-5-1`，`22cc7bd`）。三間店的拆分、下載量和畫面都看過，可以用。從它接著改，改三點：
  1. **等 #87 合併後**更新到最新。`theme-model.ts` 會和 #87 衝突，兩邊的修改都要留
  2. **和 #94 合在一起會壞**：Git 不會報衝突，但 #98 拿掉了 `singleParts`，#94 的 `releaseOtherShops` 還在用它，型別檢查不過，`theme-release.test.ts` 有 4 則失敗。4-1 現在也走 `shopCache`，所以拿掉那段 4-1 的特例就好。測試不要放寬
  3. **4-3 的可樂看不出來**：飲料機那一格放的是暫用的冰桶，從手機上看只是一盤小瓶子。宇要求可樂要有很明顯的紅色，換成和 4-2 一樣的紅色飲料機，或紅色冰桶加紅色招牌，擋不到出餐口和食譜欄。只改這一格的物件，店面不動
- 4-3 和 5-1 的圖拍在倒數時，數字蓋住檯面。每一關都重拍最上面那張表說的三個時刻，各兩個尺寸
- 為什麼：宇 22:32 核准 `4-2`、`4-3`、`5-1` 三間新店面，且代理主管已逐格驗證 `origin/claude/shop-spaces-v1`（`8eb611d`）的 `shops.json` 中這三關的 `map` 與 `mac/browser-test` 關卡 `grid` **100% 一字不差**（不需改地圖、不需重算星線）
- 做法：比照 W59（#89，`4b10bf5`）從 `origin/claude/shop-spaces-v1` `8eb611d` 原樣各自拆出獨立 `{4-2,4-3,5-1}-lite.glb`＋`{4-2,4-3,5-1}.json`（不改模型、不減面、不帶精細版、不帶回整包 `shops-lite.glb`），更新 `assets/glb/manifest.json`、`src/client/play/model/view.ts`（`SHOP_LEVELS`）、`src/client/play/scene/theme.ts` 與相關測試，按需載入
- 完成：`npm run check` 全過、每關首次下載＋該關 ≤ 2,000 KB；附 `4-2`、`4-3`、`5-1` 在 `667×325` 和 `852×393` 的實際畫面截圖（含廚房盤子與豆豆人客人）

**W64 把宇核准的 5-2 店面與 `5-2_map.json` 同步接進遊戲**（Mac 的 Claude Code；**等 5-1 合併**）
- 為什麼：宇 22:32 核准 `8eb611d` 加中島 7 空檯面新版 `5-2`（`LEAD.md` §9 規定地圖和店面必須一起換）
- 做法：從 `origin/claude/shop-spaces-v1`（`8eb611d`）取 `docs/art/shops-v1/5-2_map.json`，用 `docs/levels/tools/swap_map.py` 換入 `docs/levels/data/5-2.json`（先 `--dry-run` 檢查並記下 1–4 人星線變化，若需微調只動 5-2 單關並寫明理由，不動其他 29 關與 `scoring.v1.json`）；同時拆出獨立 `5-2-lite.glb`＋`5-2.json` 接進 `manifest.json`、`SHOP_LEVELS` 與 `theme.ts`
- 完成：`map` 與 `grid` 一字不差、`audit.py` 與 `npm run check` 全過；附 `5-2` 在 `667×325` 和 `852×393` 的實際畫面截圖

**W65 建立三層防漏體驗與畫面自動稽核網（宇 22:52 指示）**（Mac 的 Claude Code；**先不做，排在 5-2 後面**）
- 為什麼：宇 22:52 指出「機器人直接讀記憶體不看畫面也不讀中文文案，人工看圖又集中在 4-1 披薩館」，導致 5-1 的自助餐檯標示、玩法文案、`--:--` 計時問題漏檢。建立永久防漏檢查機制避免再漏
- **第一層：單元測試防呆（`tests/unit/play/clarity.test.ts`，每次 `npm run check` 必跑）**
  - 窮舉全部 `ServiceMode`（`table`、`counter`、`buffet`）：`howTo()`、`tipsFor()` 必須各自有專屬且不重複的中文玩法說明（未來新增玩法模式若漏寫直接編譯＋測試失敗）
  - 檢查所有可見文案與 HUD 格式化輸出（含 `teach` 開局、`buffet` 空檯面、錯誤提示、結算）：不得輸出裸露的 `undefined`、`NaN`、`[object Object]` 或未翻譯英文內部菜名 ID
  - 已知待修的問題 19–21（由 Claude 處理）：先明確標記 `it.todo` 或對齊現況並寫清楚追蹤編號，避免還沒修就弄紅 `check`；修完立刻轉為硬斷言
- **第二層：全玩法代表關「三時刻」自動截圖＋DOM 體驗稽核（`scripts/audit-screens.mjs`，在 `package.json` 加 `audit:screens`）**
  - 固定涵蓋 **6 種代表情境**（`667×325` 與 `852×393`）：① 桌邊烤爐 `4-1`、② 自助餐＋教學關 `5-1`、③ 外帶櫃檯＋披薩盒 `4-4`、④ 輸送帶 `3-5`（只有 3-5、3-6 有輸送帶）、⑤ 雙畫面大店 `4-5`、⑥ 首頁／選關／換造型
  - 4-4、3-5、4-5 還鎖著，要用全部開放的測試建置（`__SOON_LEVELS__:[]`）才進得去
  - 每關自動拍**三個時刻**：**(a) 今日菜單**、**(b) 開局第 0 秒（還沒操作前！）**、**(c) 忙碌中（出菜／喊話）**，合成一張「發佈前盲測聯絡表」圖檔（輸出至 `tmp/` 供檢視，不進正式建置也不提交）
  - 同步跑 DOM 自動斷言：零水平溢出（`scrollWidth <= clientWidth`）、按鈕高度 ≥ 44 px、畫面上無 `--:--`／`NaN`／`undefined`（已知問題 19–21 列入已知清單，其餘新出現直接報紅）
- **第三層：發佈前盲測檢核清單（新增 `docs/playtest/ARCHETYPE_CHECKLIST.md`）**
  - 每次部署 `0.1.x` 前必跑 `npm run audit:screens`，由主代理親眼用「第一次玩的朋友、不看程式碼」角度逐張看聯絡表，確認無盲點才准問宇部署
- **還要抓「看起來當掉」**：宇在 0.1.2 的 4-1 看到時間不走、客人的耐心也不動。原因是教學關要等第一份送出或滿 60 秒才開始計時（4-1、5-1 都是），畫面上卻沒有說。開局後不操作，第 5、30、65 秒各拍一張，時間、耐心圓餅或說明文字至少要有一樣告訴玩家現在在等什麼
- 不能動：`src/client/play/ui/`、`screen.ts`、`styles.css`、`src/shared/sim/`（純建測試、稽核腳本與檢核清單）
- 完成：`npm run check` 全過；本機實跑一次 `npm run audit:screens` 並附產出的聯絡表截圖確認 6 種代表情境皆成功渲染與稽核

**W61 放大廚房裡的盤子（試玩問題 18）**（已完成，PR #91 `6c08b18` 已合併）
- 為什麼：0.1.1 實機試玩回報，不管是新版還是舊版店面，廚房裡拿盤子、放檯面／盤架上的盤子都太小、找不到（旁邊食材很大、盤子很小，導致試玩者不知道要先拿盤子裝菜）。宇明確指示：**只改放在廚房裡的盤子，不要改客人桌上的盤子**
- 原因線索：`ware_plate` 直徑 `0.338 × kit.plate 1.2 = 0.4056 m`；新店面盤架在 `theme-model.ts:333` 又縮成 `0.68×`（僅 0.276 m），舊店面在 `play-view.ts:70` `STACKED = 0.85`（僅 0.345 m），廚房檯面上也只有 `1.0×`
- 做法：**不要改 `kit.plate`（1.2）和 `model/plates.ts`**（維持 W42／W45 全部 40 張客人桌的擺盤計算與直徑不變）。只在 `play-view.ts` 與 `theme-model.ts` 針對「廚房區域」（盤架 `plates`、水槽 `sink`、廚房檯面 `counter` 等非 `table` 的格子，空盤／乾淨盤／髒盤／盛菜盤皆涵蓋，注意不超出一格檯面、不穿模）套用獨立的廚房盤子放大倍率，讓手機 667×325 畫面上一眼看得出盤子、和旁邊食材比例協調
- 不能動：`src/shared/sim/`、`model/plates.ts`、`src/client/play/ui/`、客人桌（`s.kind === 'table'`）的盤子大小與位置、`bubbles.test.ts`、`party.test.ts`
- 完成：`npm run check` 通過；補單元測試確認「廚房盤架／檯面的盤子倍率大於客人桌基準，且客人桌盤子大小完全不變」；附 **4-1（新版店面）** 和 **4-2（舊版店面）** 在 `667×325` 和 `852×393` 的**前後對照圖**（圖上寫「前」「後」與關卡），確認盤架與廚房檯面盤子清楚好找、不超格、客人桌沒變

**W57 5-6 接進遊戲**（**暫停**，5-6 還鎖著。接手時：W60 已通過，#80 不合併，請從 `origin/antigravity/w50-shop-5-6` `85321fc` 直接複製 `5-6-lite.glb` 和 `5-6.json`）
- 做法和 W47 完全一樣，照 [HANDOFF_TWO_SCREEN_SHOPS.md](tech/HANDOFF_TWO_SCREEN_SHOPS.md)，把 5-6 加進同一張表。只帶輕量版和 JSON，精細版不要帶進來
- 順手把 `assets/glb/manifest.json` 裡 `kitchen-kit-lite.glb` 的 `bytes` 改成 147176
- 鎖關名單不要動。附圖和 W47 一樣：兩區各一張，手機大小，有客人；加一張半場換菜後的
- 完成：`npm run check` 通過，5-6 的 `map` 和關卡資料一字不差

**W58 換店時放掉上一間店**（Antigravity 原本的對話；W59 交出後就能做）
- 為什麼：W35 量到連玩六關後記憶體多了約 42%。店面、客人、菜的模型載入後一直留著，手機記憶體小，可能會被系統關掉
- 進到下一關而且新的店已經顯示之後，才放掉不是這一關的店面。共用的桌椅、公仔、客人留著。再玩同一關不能重新下載
- 不能在還在用的時候放掉：重新整理、斷線重連、大廳連換兩次關卡都要測
- 完成：W35 的測試用**原本的 120% 門檻**重跑兩次，結果寫進 `soak.md`。還是沒過就老實寫剩下的是什麼，門檻不要改

**W59 4-1 的店面拆開**（Antigravity 原本的對話；現在能做）
- 為什麼：`shops-lite.glb` 包了五間店，只有 4-1 在用，另外四間約佔四分之三，朋友進 4-1 時白白多下載
- 只把 4-1 的零件原樣取出來，存成 `4-1-lite.glb`、`4-1.json`，不改模型、不重新減面。遊戲改讀新檔，舊的 `shops-lite.glb`、`shops.json` 從 `mac/browser-test` 拿掉（店面分支上的原檔留著）
- 完成：4-1 前後同一個畫面各一張，看起來一樣；寫出 4-1 少下載多少；`npm run check` 通過

**W48 暱稱輸入框**（Antigravity；現在就能做，從 W46 的分支開）
- `home.tsx` 的暱稱輸入框寫 `maxLength={ROOM.nameMaxLength}`（12），但瀏覽器把一個四人家庭表情符號算成 11 個字，打一個就快滿了
- 改成和 `name.ts` 同一種算法：最多 12 個看得到的字，表情符號算一個。用注音或拼音選字時不能中途截斷
- 完成：12 個中文字、12 個家庭表情符號、第 13 個字打不進去、選字中途，各有測試；`npm run check` 通過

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

**W15 音效清單**（Gemini；只寫文件）
- 目的：宇要「音效全部都要處理」。先知道現在有什麼、缺什麼
- 新增 `docs/design/SOUND_LIST.md`，一個事件一列，欄位：事件、什麼時候響、`src/client/audio/` 有沒有這個聲音、**程式有沒有真的觸發**（附檔案和行號）、靜音時靠哪個畫面提示、還缺什麼
- 至少要有：客人推門、客人講話、入座、出訂單、點擊、走路、拿、放、切、開始煮、煮好、快燒焦、燒焦、著火、滅火、沾粉、裝盤、湊成一道菜、出餐、做不到的動作、丟垃圾、洗盤、點餐、收小費、指名、結帳收錢、客人快離開、客人離開扣分、自助餐補菜和客人夾菜、半場換菜、最後 30 秒、倒數、開工、時間到、結算逐顆星星、新紀錄、選單按鈕、進房和離開、表情；經典關卡的設備：披薩烤爐、炸鍋、平底鍋、沾粉碗、飲料機、冰淇淋櫃、包披薩盒
- 已經看到的線索，請自己確認：`bread`、`stock`、`pick` 三個事件在 `sfxFor` 找不到聲音；走路、客人快離開、入座沒有事件；烤爐、炸鍋、平底鍋共用同一個滋滋聲
- 和原作比：以《Ready, Set, Cook!》有的為底線。只寫有來源確認過的（網址＋影片時間點，自己聽到的），查不到就寫「查不到」，不要推測。原作的聲音檔不下載、不放進任何分支
- 觸發的程式在 `src/client/play/` 時，以 `mac/browser-test` 為準，另外標註 #15 改成什麼
- 完成：上面每一項都有一列，每一列都有行號或「沒有」；最後一段列出要補的，照重要程度排

**W16 試聽頁**（Gemini；只新增 `mockups/sounds/`）
- 目的：現有音效從來沒有人仔細聽過。讓宇在手機上一個一個按來聽，直接說哪個要改
- 一個網頁：每個聲音一個大按鈕（中文名稱、什麼時候會響），照「客人、廚房、設備、結帳、關卡、選單」分組；持續的聲音（切、洗、滋滋、火）和兩首音樂用開關；音量滑桿；「連續播放這一組」；客人講話聲可以換不同客人
- 直接用 `src/client/audio/` 的程式，不要複製一份，W17 補了聲音這頁就自動有。按鈕名單從 `SFX_NAMES` 產生，少寫中文名稱時測試要失敗
- **要能打包成一個不用網路、不用伺服器的 HTML 檔**，用手機打開就能聽。指令寫在 `mockups/sounds/README.md`。產出的檔案不提交，也不能進遊戲的建置
- 手機橫向、直向都能用，按鈕至少 44 px；頁面上提醒 iPhone 側邊的靜音開關要打開聲音
- 不要錄音，不要求麥克風
- 完成：`npm run check` 通過，遊戲的下載大小沒變；附打包指令和實際檔案大小。**不要寫「好聽」或「已確認」**，由宇聽了決定

**W17a 補音效：只動音效檔的部分**（Gemini）
- 分支從 `gemini/w16-sound-preview` 開（需要試聽頁的檔案），草稿 PR 以 `mac/browser-test` 為目標，說明裡註明「疊在 #39 上」
- `bread`、`stock`、`pick` 三個事件現在完全沒聲音：各補一個，接到 `sfxFor`。`pick` 是客人的動作，要很小聲
- 飲料機、冰淇淋櫃、包披薩盒現在借用 `take`、`plate`、`dish`：在 `sfxFor` 用事件帶的內容（`take` 的 `p`、`plate` 的 `dish`）分出來，不要加新事件。內容不夠分的，寫在 PR 說明，留給 W17b
- 把 `index.ts` 的 `createLoops`、播音樂的 `createPlayer` 匯出，試聽頁改成直接用，刪掉它自己抄的那一份。這樣之後改了持續聲和音樂，試聽頁才會跟著變
- 入座**不用補**：客人坐下的同一刻就會響 `order`，兩個會疊在一起
- 只改 `src/client/audio/`、`tests/unit/audio/`、`mockups/sounds/`、`ASSET_REGISTER.md`（只加一行；#15 也加了一行，合併時兩行都留）

**W17b 補音效：要接到畫面程式的部分**（Antigravity，原本排給 Gemini）
- W5 3b、4-1 整關（W29）和 `claude/late-maps` 都已合併，沒有要等的東西。W15、W16、W17a 也已合併，從最新的 `mac/browser-test` 開 `antigravity/w17b-sounds`
- 清單在 [SOUND_LIST.md](https://github.com/zhi816/messy-pot/blob/mac/browser-test/docs/design/SOUND_LIST.md)，行號是舊的，做完順便更新你改到的那幾列
- `scene/director.ts` 只改播聲音的地方（`noise()` 和呼叫音效的幾行）。食物模型接進遊戲會改同一個資料夾的其他檔案，不要動 `food.ts`、`assets.ts`、`theme-model.ts`
- 先修一個小錯：從檯面拿起可樂或冰淇淋時，會再響一次機器的聲音。只有從機器拿才要響
- 音效清單上「包披薩盒」寫成 W17a，改成 W17b；兩個音效 skill 補進 `.claude/skills/README.md`
- 烤爐、炸鍋、平底鍋的持續聲和煮好聲分開：`Ambience` 的 `cooking` 拆成三種，`director.ts` 依設備各自數
- 客人快離開：每位客人只提醒一次，從畫面收到的耐心算，不加新事件。不能像快燒焦
- 客人付完錢自己走出門：輕輕的關門聲（ENTRANCE.md §4 有寫）。現在的 `leave` 只有隊友斷線、多出來的客人離開時才響
- 走路很輕，只有自己的；朋友進房、離開、準備的聲音早就有，只差接上

**W17a、W17b 都要守的**
- 用 `voices.ts` 自己合成，或用授權可商用的音檔，兩種都登記到 `docs/art/ASSET_REGISTER.md`。**不能參考 `.claude/skills/game-audio`**，它的授權不明。不用原作的聲音
- 不變的規則（ADR-0025）：音樂預設關，音效和音樂分開調，不用麥克風，不打斷通話，避開說話的主要頻率，隊友的小動作小聲，同時最多 14 個聲音；每個重要聲音都有畫面提示
- 聲音要分得出來：閉著眼睛能分辨客人進門、新訂單、指名、快燒焦、客人要走了
- 不改 `src/shared/sim/`
- 完成：每個新聲音都有「事件發生會響一次、不會重複響、重連後不補播」的測試；`node --test mockups/sounds/labels.test.ts` 通過；`npm run check` 通過。不要寫「好聽」，由宇聽了決定

**W18 換地圖的工具**（Antigravity）
- 目的：經典 11 關的地圖會陸續換成新的外形，換一關要改資料、跑檢查、跑機器人、算星線，現在要手工做好幾步
- 新增 `docs/levels/tools/swap_map.py`（只用 Python 標準函式庫）：讀一個新地圖的 JSON（格式和 `drafts/classic.json` 的一關相同），寫進 `docs/levels/data/<id>.json`，保留訂單、耐心和編號；接著跑檢查、用 `star-sim.ts` 和 `stars.py` 算 1 到 4 人的星線；最後印出每種人數的星星比例，達不到 STARS.md 目標的標出來
- 加 `--dry-run`：只檢查和印結果，不寫檔案。不改 `levels.py`、`scoring.v1.json`，也不自己調難度
- 完成：拿 `4-1` 現在的地圖跑一次，結果和現有資料一模一樣；拿一張故意錯的地圖會擋下來，而且說得出錯在哪一格

**W19 真人試玩表**（Antigravity；只寫文件）
- 新增 `docs/playtest/FRIENDS_TEST.md`，給宇和朋友用，一頁看完、可以邊玩邊勾：iPhone Safari、Android Chrome、Messenger 裡的瀏覽器各要試什麼（邀請連結、橫向、聲音和通話一起、切出去再回來、斷線重進、第二支手機輸入同一個 ID）；每關玩完記什麼（幾個人、幾顆星、分數、哪裡卡住、哪裡看不懂）
- 對照 `docs/tech/NETWORK.md` §11.3、§11.6 和 `docs/HANDOFF.md` §5，不要漏，也不要重複造一份規格
- 用給朋友看的白話，不用程式名詞。不收集個人資料

**W20 檢查工具**（已完成，#47 已合併）
- 目的：宇要求看起來是檯面的格子都能放、盤子有地方放。以後改地圖要自動看得到，不用人去數
- 從 `mac/browser-test` 開分支。起點是 `claude/multi-ai-handoff` 的 [docs/levels/drafts/audit.py](levels/drafts/audit.py)，30 關的結果在 [COUNTERS.md](levels/drafts/COUNTERS.md)。整理成 `docs/levels/tools/audit.py`，只用 Python 標準函式庫，讀 `docs/levels/data/`
- 每關列出：空檯面的格子（備料旁、裝盤旁、水槽旁各幾格）、盤架 `D`、桌子到水槽 `W` 的步數、洗好放哪一格、每個 `#` 的位置（店外、店內、緊鄰廚房）、1 格寬的走道
- 測試分兩種。**一定要過**：每個 `=`、`D`、`W` 都走得到，要洗盤子的關有水槽也有盤架。**只列出來**：水槽旁沒有空檯面、水槽太遠，寫進一份已知清單，新的關不能再加進去；清單上的關改好了就拿掉
- 兩個畫面的關、自助餐檯、櫃檯關都要算對。`T`、`O` 這些設備不算空檯面
- **不改任何地圖、星線和 `levels.py`**，覺得哪一關有問題寫在 PR
- 完成：`mac/browser-test` 上的 18 關全部跑得出來；拿 4-1 到 5-6（#40 的分支）再跑一次附上結果；故意把一格 `=` 圍起來，測試會說出是哪一關哪一格；`npm run check` 通過

**W21 模擬玩家從水槽拿盤子**（Antigravity）
- 對照用 `mac/browser-test` 現在的地圖就好。`claude/two-routes` 會換掉 12 張地圖，換了之後 Claude 會再跑一次
- 遊戲裡洗好的盤子在水槽和盤架都拿得到，但 `tests/helpers/bot.ts` 只會去盤架拿，所以多走路、也比真人擠
- 改成去最近的那一個。要洗盤子的關跑前後對照：1 到 4 人的平均分、星星比例、兩個廚師疊在一起的時間（`crowd.ts` 在這條分支的 `docs/levels/drafts/`，用 `git show` 取出來跑，不用提交）
- **只回報差多少，不改星線**，由 Claude 決定要不要重算
- 完成：對照表寫在 PR；洗好的盤子不會被重複算；`npm run check` 通過

**換地圖時要注意**（W18 的工具）：`swap_map.py` 會保留原本的 `loadAdjust` 和訂單，新地圖檔裡沒寫到的排版欄位會拿掉。減量、訂單、星線都要另外換，數字在 `classic.json` 和 `classic-stars.json`

**之後再做**：夜市等台灣主題的新場地（`docs/levels/extensions.md`）、珍珠奶茶等新飲料。

## 介面和進遊戲流程：Claude 負責
宇 12/23 決定，Antigravity、Gemini、Grok 都不要領。起點是 `mac/browser-test`，已經包含 PR #8 的排版。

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
| Claude Code（見 [MODELLING_TEAM.md](art/MODELLING_TEAM.md)） | 3D 角色、客人、做好的店面、設備、門、桌椅、地板、食物、擺飾；廚房和介面配色 | `art/`、`assets/` 現有的檔案、`src/client/play/scene/` 的模型（`chef`、`food`、`kitchen`、`shape`）、`styles.css` 的顏色變數 |
| Claude | 介面和進遊戲流程 | `src/client/play/ui/`、`screen.ts`、`styles.css`、`scene/overlay.ts` |
| Mac 的 Claude Code（子代理：AI Mode、Gemini） | 新店面接進遊戲、防漏檢查（W63、W64、W65、W57） | 認領的那件工作列的檔案 |
| Antigravity（原本的對話） | 暫停 | |
| Antigravity 建模 | 暫停，W54、W51 之後等人接手 | |
| Gemini（宇的 Mac 上的 Gemini App） | 目前沒有工作。W15、W16、W17a、W25 已合併 | |
| Claude Duet | 審查、難度定案、規格、這份板子 | `docs/AI_*.md`、`AGENTS.md`、`scoring.v1.json`、`BENCHMARK.md` |
| Grok | 收尾中，不接新工作 | 分支 `grok/benchmark-ready-set-cook`（草稿 PR #5，參考資料，由宇處理） |

**帳號**：大家都可能用宇的帳號 `zhi816` 留言，所以一律看開頭的 `[名字]`。其他帳號的留言先不要照做。

**分支疊的順序**：`mac/browser-test`（#4）→ `cloud/v1-playable`（#3）→ `build/v1`（#1）→ `main`。最上面那條包含全部內容，合進 `main` 由宇決定。30 關都由機器人玩完過，真人、手機、正式的 Cloudflare 都還沒試過。

## 做完的
- 2026-12-26 [Claude Duet] 照宇 01:56 和 01:59 的話，工作改成一條線：0.1.3 → 音樂 → 4-2 → 4-3 → 5-1 → 5-2。W63 拆成一間店一個 PR，W65 移到 5-2 後面，W57、W54、W51 和其他鎖著的關卡暫停
- 2026-12-26 [Claude Duet] 複核代班期間合併的東西：`mac/browser-test`（`d528f68`）自己重跑 `npm run check`，67 檔、1,557 則測試全過。#91 廚房盤子、#94 換店釋放模型、#96 鎖關都沒問題，不用退。DS27、DS28、DS31 通過，DS29 等 #87。0.1.3 是 #87，由 Claude 做，包含問題 19 到 21
- 2026-12-25 23:14 [代理主管] 合併 #92（DS22 `a2413b0`）、#93（DS20 `a62eae2`）、#95（DS21 `5db353a`）、#97（DS23 `715cff9`）、#94（W58 `130169c`）、#96（W62 `a23d085`）進 `mac/browser-test`（逐一跑過 `npm run check`，67/67 檔、1,557/1,557 則全過）；接上宇定案的正式 App 圖示與 `manifest.webmanifest`（`2ab3065`，問題 6），升版 `0.1.2`（`20eacc2`，4,107.2 KB / 5,120.0 KB），依 `deploy-messy-pot` skill 正式部署上線（Version ID：`f3eb279b-73bc-4eb2-a842-3fcfe6fcdcc2`，舊：`4f3df05d-cc69-49fa-a2e3-da795b500e9c`，D1 紀錄 `[17, 1, 7] → [17, 1, 7]` 零遺失，線上雙人實測 25 關鎖定／5 關開放／零 console error）。
- 2026-12-25 22:53 [代理主管] 依宇 22:52 要求建立永久三層防漏檢查機制：更新 `REQUIREMENTS.md`、`LEAD.md` §6.8（合併／部署前須涵蓋受影響的玩法代表關與今日菜單／開局 0 秒／忙碌中三時刻），並在協作板新增 **W65**（`tests/unit/play/clarity.test.ts` + `scripts/audit-screens.mjs` + `docs/playtest/ARCHETYPE_CHECKLIST.md`）
- 2026-12-25 22:43 [代理主管] 合併 #91（W61 放大廚房盤子）進 `mac/browser-test`（`6c08b18`，修 2 行相容 #89 的 `4-1.json`/`4-1-lite.glb` 測試路徑；親看 667/852 前後圖通過；`npm run check` 65/65 檔、1,537/1,537 則全過，gzip 3,554.7 KB）。記錄宇 22:32 核准 4 店（`4-2`、`4-3`、`5-1`、`5-2`）與 3 男生（`辣椒`、`飯糰`、`炸蝦`）及鎖 18 關未建新款指示，派發 **W62→W63→W64**（取消 DS30）。登記試玩 **問題 19–21**（附裁切去狀態列 `docs/issues/19.jpg`）並新增 **DS31** 盤點 30 關缺口表。產出 App 圖示 V4（D1 Wixel／D2 Nano）；記下宇 22:39–22:40 放大特寫錯落方向（V5 遇 503 且 Wixel 免費額度已用完，零花費）與 22:42 主頁重設計交由 Claude Opus 5.5 對話。
- 2026-12-25 22:25 [代理主管] 5-6（W60 / PR #80 `85321fc`）獲宇 22:20 核准通過（#80 代班不合併），解鎖 **W51（5-4）** 與 **W57（5-6 接進遊戲）**。合併 DeepSeek **#86（DS19）**（`13e3062`）與 **#90（DS17）**（`bb1cc8d`）進 `mac/browser-test`（逐一跑 `npm run check`：64 檔／1,534 則全過，3,554.6 KB gzip）
- 2026-12-25 22:19 [代理主管] 合併 #89（W59 拆分 4-1 店面）進 `mac/browser-test`（`4b10bf5`，64 檔／1,534 則全過，總大小 3,785.6→3,554.6 KB gzip，省 231.0 KB）。記錄宇 22:15 App 圖示新方向（動森溫馨可愛、還原自家角色、多角色同框），Wixel 免費額度剩 3 點只夠再做 1 張，已請宇挑選 D1／D2／D3
- 2026-12-25 21:58 [代理主管] 登記試玩問題 18（廚房盤子太小找不到，只改廚房不動客人桌；原截圖含個資未進 repo），派 **W61** 為 Antigravity 原本對話最優先
- 2026-12-25 21:46 [代理主管] 開始代班。宇 21:41 指示 UI 一律先交給 Claude（W44 暫緩、PR #87 剩餘 UI 留給 Claude）。合併 #85（W45）進 `mac/browser-test`（`203a6c4`，64 檔／1,533 則通過、3,785.6 KB）。退回 #86（DS19）補對齊最新 `REQUIREMENTS.md` 和 `mac/browser-test`。評估 DeepSeek 過往表現後擴充為 11 件可做任務（W37 轉 DS28，新增 DS27～DS30）。App 圖示（問題 6）已產出 3 款盲盒風候選圖給宇挑選
- 2026-12-25 21:30 [Claude Duet] 新增代班手冊 LEAD.md、交班紀錄 LEAD_LOG.md 和「主代理對話」，只有宇親自叫才生效。5-3 決定加大成 13×9。建模順序改成 W60、W54、W51、W52、W55
- 2026-12-25 21:25 [Claude Duet] 開工前要看試玩問題清單 `ISSUES.md`；Antigravity 只有宇親自叫的時候才照 skill 部署，DeepSeek 不部署；DS22 加上店名
- 2026-12-25 21:20 [Claude Duet] Antigravity 分成兩個對話：建模對話做 W60、W54 和之後的店面，原本的對話做 W59、W58、W44、W57，各用自己的資料夾和連接埠。W45（#85）程式通過，坐滿的圖在 W44 補。DeepSeek 的 DS17 可以做了，新增 DS20 到 DS26，DS13 不用做
- 2026-12-25 21:05 [Claude Duet] 宇看過 5-6，外觀太樸素重複，退回重做裝潢（W60，排第一），先前「外觀核准」收回。建模共同規則加「豐富度」，標準是 4-2、5-1、4-5、4-6，以後每間店都照它審。W57、W55 改成等 W60 通過
- 2026-12-25 [Claude Duet] 審查 10 件：W47、W50、W34、W35、W39、W49、DS11、DS12、DS14、DS16 都通過，等合併。W47、W49 和四份 DeepSeek 文件併在 `ba59eef` 上，1,533 則測試全過，全部檔案 3,795 KB。新增 W57 到 W59、DS17 到 DS19；W55 可以開始
- 2026-12-25 [Claude Duet] 前面 15 關的設計方向核准，先做 1-1 樣張（W55），其他 14 關是 W56。查過下載方式：店面進關才載，要守的是「第一次下載＋一關」。
- 2026-12-25 [Claude Duet] 宇 17:42 同意 Antigravity 做已經定案的建模。W47 提前到第一件，新增 W50 到 W55（還沒做的店面 5-6、5-3、5-4、4-4、前面 15 關的店、披薩盒和沙拉），寫好建模的共同規則。DeepSeek 新增 DS14 到 DS16。前面 15 關的設計草稿在 `docs/levels/drafts/SHOPS_FRONT.md`，等核准。七個 PR 都合併了，DS12 可以開始
- 2026-12-25 [Claude Duet] 審查 8 件：W36、W38、W42、W43、W48、DS8、DS9、DS10 都通過。W43 還差「一眼看得出來」，另開 W49；W42 接畫面前要改直徑，寫在 W45。照宇「先上線測試」重排順序，新增 DS11 到 DS13。七條分支合在 `4e2fe5d` 上，1516 則測試全過
- 2026-12-25 [Claude Duet] 審查 9 件：W21、W30、W31、W46、DS4 到 DS7 通過，W42 退回。新增 W48、DS9、DS10。五條分支合在最新的 `mac/browser-test` 上，1497 則測試全過；瀏覽器測試沒有重跑
- 2026-12-25 [Claude Duet] 盤子和髒盤的新需求排成 W42 到 W45，另加 W46；六間大店是 W47；W41 寫好做法。DeepSeek 的 DS3 審過，加 DS5 到 DS8，交出後可以直接接下一件。`REQUIREMENTS.md` 更新到 12:27
- 2026-12-25 [Claude Duet] 審查 Antigravity 的 7 個 PR，在最新的 `mac/browser-test` 上重跑。#52、#55、#58、#60 可以合併；#54、#57、#59 退回修改。需要顯示卡的瀏覽器測試沒有重跑
- 2026-12-25 [Claude Duet] 加上「DeepSeek 從這裡開始」，先試 DS1 到 DS4 四件小工作
- 2026-12-25 [Claude Duet] `claude/late-maps` 合進 `mac/browser-test`（2111887）：#40、#49、#51、加寬的地圖和七張後期關卡，30 關都在裡面了，1390 則測試全過。還缺的食物模型列在 `docs/art/FOOD_MODELS_NEEDED.md`
- 2026-12-25 [Claude Duet] Antigravity 的七件都交了，開始審查；新增 W34 到 W41，前五件現在就能做
- 2026-12-25 [Claude Duet] Antigravity 回來接工作：W17b 改排給它，新增 W30 到 W33，W24 縮成剩下的一半
- 2026-12-24 [Claude Duet] 審查 #45（客人走進門）：程式、資料、檢查都過。模擬只點看得到的位置玩整局，1-5、1-6 沒問題，3-6 上面的門墊被輸送帶蓋住、只有 25–30% 點得到，會卡關，退回這一處
- 2026-12-24 [Claude Duet] 審查 #46（新舊介面比較）和 #47（檢查地圖的工具）：都通過，已合進 `mac/browser-test`。合在一起 966 則測試全過。新增 W24
- 2026-12-25 [Claude Duet] 4-1 和加長店面已合進 `mac/browser-test`。`claude/late-maps` 疊好 #49、加寬地圖、#51 和七張後期關卡（1-5、1-6、3-6、4-5、4-6、5-5、5-6），實際畫面兩區都拍過，修了十個介面小毛病，1390 項測試通過，還沒合併。還缺：七關的店面模型，4-2、4-3、5-1 的店面要照新地圖重做，經典菜的食材和成品模型（現在是圓球）
- 2026-12-25 [Claude Duet] W29 選定 4-1 = 11×9（廚房走道 3 格深，角色和客人九成），檢查全過，等看圖後合併。走道只有 2 格深的關卡都重畫了，等核准；核准前不要照舊地圖做店面，`mac/browser-test` 上的 4-2 到 4-5 也還是舊地圖（W23）。W26 自助餐 5-1 到 5-4 完成，草稿 PR #49
- 2026-12-25 [Claude Duet] W26、W27、W28 從 Gemini 改由 Claude 做（Gemini 連不上它的檔案工具，還沒開始）。W29 正在試拍兩種空間比較大的版本：角色和客人縮成九成，廚房走道 2 格深和 3 格深各一種，選定前不合併
- 2026-12-24 [Claude Duet] 接手 Antigravity 的 #45、#37 並合進 `mac/browser-test`（1142 項測試通過）；W25（#48）已採用並合併。W26 到 W28 交給 Gemini，Claude 只做 W29 組 4-1
- 2026-12-24 [Claude Duet] 經典 12 關的地圖和星線全部定案：[SHOPS.md](levels/drafts/SHOPS.md)、[classic.json](levels/drafts/classic.json)、[classic-stars.json](levels/drafts/classic-stars.json)。可用格數 4-1 到 4-6 是 70、79、80、90、121、145，5-1 到 5-6 是 64、74、83、83、137、138，後一關都不比前一關小。開放 W6b，新增 W23
- 2026-12-24 [Claude Duet] 複審 #37（披薩館 6 關）：1112 則過 1111 則，衝突都解對了，24 關資料檢查通過。唯一沒過的是字型少 11 個字，由 Claude 補
- 2026-12-24 [Claude Duet] 複審 #15（新介面）：961/961 通過，連線、伺服器、規則都沒動，已合進 `mac/browser-test`。4 人弱網路分數變低的原因在沒有顯示卡的機器上分不出來，開 W22。做店面時要補回：3-1、3-2、3-3 的後牆；667×325 時 2-5、2-6、3-3、3-5、3-6 一格不到 40 px；1-6 座位 `s35` 的泡泡碰到門
- 2026-12-24 [Claude Duet] 4-3（加大）、4-4 外帶專賣、4-5 露台晚餐、5-4 的新地圖定案。**4-4 和 4-5 對調**：場地要越後面越大。4-6、5-3、5-5、5-6 修改中
- 2026-12-24 [Claude Duet] 複審 #38、#39、#43、#44（音效）：都通過，已合進 `mac/browser-test`
- 2026-12-24 [Claude Duet] 4-1、4-2、4-3、5-1、5-2 的新地圖定案（[SHOPS.md](levels/drafts/SHOPS.md)），30 關的空檯面和盤子路線列在 [COUNTERS.md](levels/drafts/COUNTERS.md)。其餘 7 關重畫中
- 2026-12-24 [Claude Duet] 審查 #41（換地圖的工具）和 #42（試玩表）：都通過，已合進 `mac/browser-test`。開放 W20、W21
- 2026-12-24 [Claude Duet] 經典 12 關店面設計草案寫在 [SHOPS.md](levels/drafts/SHOPS.md)，4-2、4-3、5-2 新地圖排好，後來都定案了（見上面）。做 W6 6b 的照現有地圖做，外形之後另開 PR 改
- 2026-12-24 [Claude Duet] 審查 #38（音效清單）和 #39（試聽頁）：行號全部對過，#39 的完整檢查在本機重跑通過；各退回小地方。原作的聲音還沒有人聽過，對照這一半未完成。W17 拆成 W17a（可以做）和 W17b（等 #15、W5 3b）
- 2026-12-24 [Claude Duet] 加上「Gemini 從這裡開始」，音效三件（W15 到 W17）歸 Gemini，每件工作只寫一個名字
- 2026-12-24 [Claude Duet] 3D 建模分成三個對話同時做，加上分工表和開工流程；開放 W15 到 W19，做完一件直接接下一件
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
