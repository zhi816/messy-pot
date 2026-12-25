# AI 協作板

> 摘要：誰在做什麼、哪些檔案有人在改、有哪些工作可以直接領。Antigravity 看第一節、DeepSeek 看「[DeepSeek 從這裡開始](#deepseek-從這裡開始)」就能開工。Gemini 目前沒有工作。**每件工作只寫一個名字，不是自己的不要領。**規則細節在 [AI_COLLAB.md](AI_COLLAB.md)，對話和認領都寫在協作 PR 的留言。

## Antigravity 從這裡開始

**開工前必讀 [REQUIREMENTS.md](REQUIREMENTS.md)**：宇要的是什麼。和其他文件不同時，以它為準。

**2026-12-25 16:00：W21、W30、W31、W46 都通過了，W42 退回要改一處。**先改 W42，再接 W48、W34、W35、W36、W38、W37。工作在「可以領的工作」那張表，寫 **Antigravity** 的都是你的，照順序做。這一節看完就能開始，不用等人答應。

**1. 起點**
- 程式從 `mac/browser-test` 開分支，自己的分支叫 `antigravity/<工作>`，草稿 PR 也以 `mac/browser-test` 為目標
- 這份板子永遠看 `claude/multi-ai-handoff` 上的版本：`git show origin/claude/multi-ai-handoff:docs/AI_BOARD.md`
- 你和 Claude Code 在同一台 Mac 上工作，先看下面的「同一台電腦」

**2. 怎麼跑、怎麼測**（Node 22.19 以上，不用登入任何帳號）
```bash
npm ci
npm run preview                       # http://localhost:8787，一個一般視窗加一個無痕視窗就是兩個人
npm run check                         # 格式、型別、1390 多個測試、建置。每個 PR 都要過
npx playwright test situations rough  # 弱網路和斷線情境，用電腦上的 Chrome，需要有顯示卡的電腦
```

**同一台電腦**（Antigravity、Claude Code、Gemini、DeepSeek 可能共用一台 Mac，都照這裡做）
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

| 進行中 | 誰 | 在哪裡 |
|---|---|---|
| 3D 角色、門、地板、食物；店面空間；客人造型 | Claude Code，三個對話同時做，分工見 [MODELLING_TEAM.md](art/MODELLING_TEAM.md) | `claude/festive-ritchie-eru18e` 和從它開出的分支 |
| 12 張地圖重排，讓每個地方至少有兩條路 | Claude | `claude/two-routes`，等核准。會改 `docs/levels/data/` 的 1-3、1-4、2-5、3-4、4-1 到 4-3、5-1 到 5-4、5-6，`docs/levels/tools/levels.py`，`tests/unit/w5-check.test.ts`、`tests/unit/play/tags.test.ts`、`theme.test.ts` |
| 後期關卡的食物模型接進遊戲 | Claude | 接著做。會改 `src/client/play/scene/` 的 `food.ts`、`assets.ts`、`pictures.ts`、`theme-model.ts`，`assets/glb/`，`scripts/check-size.mjs`，和它們的測試 |

進行中的檔案別人先不要改。

**可以領的工作：每件只寫一個名字。做完自己的一件，直接接自己的下一件，不用等審查**

**審查退回的修改**永遠最先做。

做法和完成條件在下面「工作說明」。**寫「可以」的現在就能做，照順序；要等合併的先跳過，做後面寫「可以」的，合併後再回來。** W43、W45、W44、W47、W41 都會改 `play-view.ts`，一件接一件做：前一件還沒合併，就從前一件的分支開下一條，PR 寫明疊在哪一件上面。每件都從**最新的** `mac/browser-test` 開分支（11 張新地圖已經在裡面）。

| 誰 | 順序 | 工作 | 會改的檔案 | 現在能做？ |
|---|---|---|---|---|
| **Antigravity** | 先改 | **W42**（#66）盤子在桌上怎麼擺：同桌客人菜數不同，或一位已經吃完時，有 4 張桌子會疊到 | `model/plates.ts`、`tests/unit/play/plates.test.ts` | **退回修改**，寫在 PR |
| **Antigravity** | 1 | **W48** 暱稱輸入框打不進幾個表情符號 | `src/client/play/ui/home.tsx` 的暱稱那一格，和它的測試 | 可以，從 W46 的分支（#67）開 |
| **Antigravity** | 2 | **W34** 新地圖換上之後，30 關都在真的 Chrome 兩個人玩完一次 | 新檔 `docs/playtest/all-levels.md`，不改程式 | 可以 |
| **Antigravity** | 3 | **W35** 四個人同一間房連玩六關，記憶體和畫面不能越來越重 | 新檔 `tests/e2e/soak.spec.ts`、`docs/playtest/soak.md` | 可以 |
| **Antigravity** | 4 | **W36** 後期關卡四個人玩，會不會超過 Cloudflare 免費額度 | 新檔 `tests/server/late-budget.test.ts`、`docs/playtest/free-plan.md` | 可以 |
| **Antigravity** | 5 | **W38** 自動檢查：精細版模型不能跟著遊戲下載，每一種關卡各要下載多少 | 新檔 `tests/unit/download.test.ts` | 可以 |
| **Antigravity** | 6 | **W37** 文件從 18 關改成 30 關，過時的地方對齊現況 | `README.md` 狀態那幾行、`docs/HANDOFF.md`、`docs/ROADMAP.md`、`docs/playtest/FRIENDS_TEST.md` | 可以 |
| **Antigravity** | 7 | **W39** 弱網路、斷線、順暢度，在新地圖上重跑一次 | `docs/playtest/late-network.md`、`late-performance.md` 各加一節，量測腳本放進 repo | #59 合併後（已通過，等合併） |
| **Antigravity** | 8 | **W40** 30 關星線用新的模擬玩家重看一次，只提建議 | 新檔 `docs/playtest/star-check.md` | #54 合併後（已通過，等合併） |
| **Antigravity** | 9 | **W43** 在吃、吃完、收走，畫面上看得出差別；換上做好的髒盤模型 | `scene/food.ts`、`scene/play-view.ts` | #62、#57 合併後（#57 已通過；#62 等宇看過畫面） |
| **Antigravity** | 10 | **W45** 把 W42 算好的擺法接到畫面，附前後對照圖 | `scene/play-view.ts`、`model/seats.ts`、`model/bubble-plan.ts` | 接在 W43 後面，W42 要先通過 |
| **Antigravity** | 11 | **W44** 「該收去洗」的小圖示和一聲提示音 | 新檔 `model/clear.ts`，`scene/overlay.ts`、`audio/sfx.ts`、`audio/cues.ts` | 接在 W45 後面 |
| **Antigravity** | 12 | **W47** 六間兩個畫面的店（1-5、1-6、3-6、4-5、4-6、5-5）和輕量版廚房設備接進遊戲 | 照 [HANDOFF_TWO_SCREEN_SHOPS.md](tech/HANDOFF_TWO_SCREEN_SHOPS.md) | 接在 W44 後面 |
| **Antigravity** | 13 | **W41** 還沒有新店面的關卡，客人也換成豆豆人 | 新檔 `scene/beans.ts`，`scene/theme-model.ts`、`scene/theme.ts`、`scene/play-view.ts`、`scene/director.ts` | 接在 W47 後面 |
| **Claude** | | **已合進 `mac/browser-test`（aae4abd，1492 則測試全過）**：#54（W21）、#57（W30）、#59（W31）、#67（W46，已包含 #63）、#64（DS5）、#65（DS6）。所以 **W39、W40 可以開始了**，W48 直接從最新的 `mac/browser-test` 開。六件都不會和後期食物（#62）衝突 | 見各 PR | 完成 |
| **Claude** | | 後期食物接進遊戲（#62），等看過畫面再合；六間兩個畫面的店改交出去，交接寫在 [HANDOFF_TWO_SCREEN_SHOPS.md](tech/HANDOFF_TWO_SCREEN_SHOPS.md) | 見上面「進行中」 | 進行中 |

W25 分工玩法提案（#48）已採用：披薩館＝中間共用配料台；海灣自助餐＝2-A；巷口小館＝3-A；早餐店＝4-B 雙面煎台；阿嬤自助餐＝5-A，再加一整批相同的便當。每關只有一種容器，所以同一關不要盤子和盒子混用。Gemini 和 Grok 目前沒有工作。

- 一件工作一條分支、一個草稿 PR。兩邊的檔案不重疊，可以同時做
- 每件要做到什麼和完成條件，在下面「工作說明」
- **介面檔案**（`src/client/play/`）還是由 Claude 負責。例外只有 W30、W41 到 W45、W48 在工作說明、W47 在交接文件寫明的檔案和範圍，W34 到 W40 都不用改 `src/`

Grok 只有一件停在一半：草稿 PR #13（`grok/a6-order-bubbles`），客人頭上的訂單泡泡，1-4 最上排和 2-6 的防重疊測試還沒過。**由介面那邊評估沿用，Antigravity 不要領**。

**4. W5 門口、座位、內外場**（全部已合併，留著當背景資料）
- 為什麼：現在客人直接在座位上長出來，沒有門；座位太擠，泡泡會疊在一起；桌子只有一種；廚房和用餐區的地板一樣
- 先看：規格 [ENTRANCE.md](design/ENTRANCE.md)，桌椅佔哪幾格 [SEATING.md](levels/drafts/SEATING.md)，地圖 [classic.json](levels/drafts/classic.json) 的 `rework`、`lanes`、`tableKinds`，俯視圖 [maps/](levels/maps/)，星線 [stars.json](levels/drafts/stars.json)，兩個畫面 [ADR-0043](decisions/0043-two-screens.md)，檢查規則 [check.py](levels/drafts/check.py)
- 分三個小 PR，一個接一個：資料和檢查 → 伺服器 → 畫面和聲音
- 完成條件在 ENTRANCE.md §6

**5. 做完一件怎麼接下一件**
1. 開始前在 [#6](https://github.com/zhi816/messy-pot/pull/6) 留言：`[Antigravity] 認領 W42`，寫分支和會改的檔案
2. 一件工作一條分支、一個**草稿 PR**，說明裡填[交接單](AI_COLLAB.md#5-交接單)
3. 做完在 #6 留一行附連結，**直接領下一件，不用等審查結果**。Claude 會在你的 PR 寫「可以」或要改哪裡；被退回的修改先做，做完再回到新工作
4. 做到一半要停：先推上去，交接單寫「停在一半」和下一步。沒推的等於不存在
5. 選哪個預設值自己決定，寫在 PR；會改變玩法的寫成提議，不要直接改

**6. 不能碰**
- 3D 模型和 Blender 檔：`art/`、`assets/`、`src/client/play/scene/` 的造型。只由 Claude Code 做
- 介面和進遊戲流程：`src/client/play/ui/`、`screen.ts`、`styles.css`、`scene/overlay.ts`。由 Claude 做，發現問題寫在 #6。例外只有工作說明寫明的範圍（W30、W41 到 W45、W47）
- 任何配色
- `main`、合併任何 PR、登入帳號、付費、部署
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
- 和 Antigravity 第一節的「2. 怎麼跑、怎麼測」相同。每個 PR 都要 `npm run check` 通過
- **在宇的 Mac 上跑**：照第一節的「同一台電腦」。自己 clone 到新資料夾，例如 `Documents/gemini-messy-pot`；預覽用別的連接埠，例如 `PORT=8817 WEB_PORT=5184`；只關自己開的程式；`Documents/` 裡現有的 `messy-pot*` 和其他 AI 的資料夾只能讀
- **在雲端跑**：沒有這些限制，其他規則一樣

**4. 不能碰**：和 Antigravity 第一節的「6. 不能碰」完全相同。3D 模型、介面、配色、難度數值、`main`、合併、登入、付費、部署、別人的分支。原作的聲音檔、截圖、名稱都不進任何分支

分支、交接單、留言的完整規矩在 [AI_COLLAB.md](AI_COLLAB.md)。做到一半要停：先推上去，交接單寫「停在一半」和下一步。

---

## DeepSeek 從這裡開始

**開工前必讀 [REQUIREMENTS.md](REQUIREMENTS.md)**：宇要的是什麼。和其他文件不同時，以它為準。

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
| DS5 | **整理資料**：每一關的桌子、座位、每位最多幾道菜 | `docs/levels/drafts/TABLE_LOAD.md` | **DeepSeek** | **通過**（#64，等合併） |
| DS6 | **核對需求**：`REQUIREMENTS.md` 每一條，程式有沒有做到 | `docs/playtest/requirements-gap.md` | **DeepSeek** | **通過**（#65，等合併） |
| DS7 | **核對聲音清單**：`SOUND_LIST.md` 和 `src/client/audio/` | 對照表在 #6 | **DeepSeek** | **完成**，過時的地方由 DS9 改 |
| DS9 | **更新文件**：把 DS7、DS4 找到的過時地方改對 | `docs/design/SOUND_LIST.md`；`docs/design/BENCHMARK.md` 只改兩處版次 | **DeepSeek** | **可以做，先做這件** |
| DS10 | **算下載量**：每一關第一次進去要下載哪些模型、各多大（給 W38 核對） | 新增 `docs/tech/DOWNLOAD_SIZE.md` | **DeepSeek** | 可以做 |
| DS8 | **審查** Antigravity 改好的 W42（#66）：自己另外寫算法核對，不要照抄它的測試。特別看同桌客人狀態不同的時候 | 不改檔案，寫在 #66 的留言 | **DeepSeek** | #66 改好後 |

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

**不能碰**：和 Antigravity 第一節的「6. 不能碰」完全相同。3D 模型只給 Claude Code。表格裡沒有你可以做的工作就停下來，在 #6 留言「[DeepSeek] 目前沒有工作」。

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

**W34 30 關都在真的 Chrome 玩完一次**（Antigravity；要在有顯示卡的電腦跑，不改程式）
- 為什麼：原本 18 關試過，但那是舊地圖；後面 12 關還沒有在真的瀏覽器從頭玩到尾
- 用 `tests/e2e/play.spec.ts` 現成的「每一關」：`E2E_PORT=8798 E2E_WORKERS=1 E2E_LEVELS=1-1,1-2,… npx playwright test play`，一次放幾關，分批跑。跑之前先照「同一台電腦」確認沒有別的測試在跑
- 每關記：分數、星數、三條星線、送出幾份、走掉幾位、畫面錯誤、有沒有卡住。兩個畫面的七關（ADR-0043）另外看：走到另一區畫面有沒有切過去、有沒有東西被邊緣切掉
- 每關附一張玩到一半的截圖（縮到寬 667），合成幾張總覽圖就好，全部加起來不超過 2 MB
- 4-1 的新地圖還沒放進去，用現在的就好，報告註明
- 發現問題：寫出關卡、第幾秒、怎麼重現、截圖，**不要自己改地圖或程式**
- 完成：`docs/playtest/all-levels.md`，30 列一張表，最上面寫「幾關沒問題、幾關有問題」。沒過的關重跑 3 次，寫幾次過

**W35 同一間房連玩很多關**（Antigravity；要在有顯示卡的電腦跑，不改 `src/`）
- 為什麼：宇和朋友會邊講電話邊一關接一關玩。手機記憶體小，每關多留一點東西，玩到第五關就會變慢或整頁重開
- 四個人同一間房連玩六關，順序 1-1、4-1、5-6、3-6、4-6、1-1，每關玩完都回選關再開下一關。中間一個人重新整理一次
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

**W39 新地圖重跑弱網路和順暢度**（Antigravity；W31、W32 合併後；要在有顯示卡的電腦跑）
- 11 張地圖改過走道，客人和廚師走的路變了。重跑 `npx playwright test situations rough late`，和 W32 的三關量測
- 5-6 一定要等整桌客人坐下才開始量（上次沒等到，大桌被占住的規則已在 eddeac2 修好）。量測腳本放進 `docs/playtest/`，讓別人能照做
- 不改測試。有失敗的重跑 3 次，寫幾次過、哪一步失敗
- 完成：兩份報告各加一節「2026-12-25 之後的地圖」，和前一次並排

**W40 星線重看一次**（Antigravity；W21 合併後；只提建議）
- W21 之後模擬玩家會自己拿洗好的盤子，有些關分數變高（1-3、1-6、4-3）。11 張地圖也換了。用 `tests/helpers/human.ts` 新手、普通、熟練三種，30 關 × 1–4 人，每格至少 30 場
- 標準照 [STAR_PROPOSAL.md](design/STAR_PROPOSAL.md) 最後定案的那幾條：新手團一星 94% 以上、兩星 50% 以上（每家店第 5、6 關 30% 以上），第一次玩三星 10–40%，練過的團三星 60–95%；兩星不超過三星分數的 70%
- 特別看 4-2 一個人、5-6 兩個人
- 完成：`docs/playtest/star-check.md`，只列不符合的格子和建議數字、理由。**不改 `docs/levels/data/`、`scoring.v1.json`、耐心**，由 Claude 決定

**W41 其他關卡的客人也換成豆豆人**（Antigravity；接在 W47 後面，不用再等 Claude）
- 現在只有有新店面的關卡（`theme.ts` 的 `loadTheme`）用豆豆人，其他關還是舊客人。模型在 `assets/glb/guests/guests-lite.glb`（160 KB），只接線，**不改模型**
- 做法：把 `Theme` 裡管豆豆人的部分（`colorOf()`、`guest()` 和它們用到的資料）搬到新檔 `scene/beans.ts`，`Theme` 改成拿它來用。`play-view.ts` 的 `Guest` 改收這個，`theme` 只留給店面。`director.ts` 進任何一關都下載客人檔，載好以前先用舊客人，下載失敗就一直用舊的，照 `dressUp`、`redress` 的寫法
- 要小心：舊椅子的椅面高度和新店面不同，現在有店面時 `Guest` 不用 `at.y`，換到舊店面要重新對，不能浮起來或陷進椅子。站著的、走進門的、靠鏡頭那一側的都要看
- 顏色一樣跟著單號，重連後不能變，`guests.test.ts` 現有的測試全過
- 完成：30 關都用豆豆人；客人檔只下載一次；4-1 的畫面前後一樣；附 1-3、2-5、3-6、4-6、5-6 在 667×375 的畫面；`npm run check` 通過

**W42 盤子在桌上怎麼擺**（Antigravity；退回修改，要改什麼寫在 #66，不接畫面）
- 為什麼：宇要確認桌子放不放得下盤子（`REQUIREMENTS.md`「盤子」那一節）。現在 `play-view.ts` 不管客人坐哪一邊，兩道菜都是前後各移 0.14 公尺。1 格桌上下對坐、各兩道菜時（例如 4-2），中間那兩份幾乎疊在一起，外側那份超出桌邊。兩人坐相鄰兩邊時，一人一盤也會碰到（1-5、1-6、5-2、5-6）
- `src/client/play/model/plates.ts` 寫一個純函式：給地圖、座位、幾道菜，回傳每一份的位置和大小。原則上**同一位客人的菜沿著他面前的桌邊左右排**，每一份都離自己的主人最近。髒盤和小費也要有位置，兩個不能疊在一起
- 廚房裡（檯面、水槽、盤架、手上）的大小不改，只有客人桌上的另外算。每種桌子可以有自己的大小，不要每一關寫死
- 測試：有桌子的每一關，全部坐滿、每位都是那一關最多的菜數（用 `cycleOf` 算，換菜前後和 1 到 4 人都算），盤子互相不重疊、不超出桌子。直徑用模型真的尺寸（`foods.json`），不要自己估
- 不能比現在兩道菜時的 0.72 倍更小。放不下的不要再縮，把關卡和桌子列在 PR，由 Claude 決定
- 完成：測試全過；把其中一張桌子故意改回舊的擺法，測試會失敗（輸出貼在 PR）；PR 附一張表：每種桌子、幾個人、幾份、多大

**W43 在吃、吃完、收走看得出差別**（Antigravity；#62、#57 合併後）
- 規則已經有，不用改 `src/shared/sim/`：`wire.on` 是桌上的菜，`wire.eat` 是正在吃，`wire.d` 是髒盤數
- **在吃**：食物隨時間變少（只縮食物，盤子不變）。**吃完**：變成髒盤。**收走**：桌面清空，只留小費
- 髒盤用 `foods-lite.glb` 裡做好的 `ware_plates_dirty`（三個疊在一起），取代 `food.ts` 的 `dirtyShape` 自己畫的，3 個以上用它，桌上、手上、水槽都一樣。1、2 個時先用原本的畫法，但要和乾淨的盤子一眼分得出來。容器不是盤子的關卡維持原樣
- 單個髒盤如果需要新模型，寫進 `docs/art/FOOD_MODELS_NEEDED.md`，由 Claude Code 做，**不要自己做模型**
- 髒盤和小費現在放在同一點，硬幣會壓在盤子上，要錯開
- 完成：三種狀態各有測試；重連後看到的一樣；附 4-2、5-6 在 667×375 三種狀態的畫面；分數和事件前後相同

**W44 該收去洗的提醒**（Antigravity；接在 W45 後面）
- 查過了，目前沒有這種提醒，只有整桌客人快到時的一行字「先把大桌收好」
- 圖示：桌上有髒盤（`wire.d`）就在那張桌子上方放一個小圖示，畫盤子加水滴，樣子和配色沿用訂單泡泡。**一張桌子只放一個**，拿走就消失。不能蓋住訂單泡泡、客人的頭、廚師名牌和門，照 `model/tags.ts` 找空位的做法。版面改變時才重算，不要每格都算
- W30 的牌子已經在那張桌子寫「先收桌」時，不再放圖示。分兩個畫面的關，髒盤在另一區也要看得到提示
- 聲音：剛變髒時響一次輕的，半秒內好幾個一起變髒只響一次；重連、剛進關卡時不補響。寫進 `SOUND_LIST.md` 和 `ASSET_REGISTER.md`
- 完成：位置、響幾次、重連、兩個畫面都有測試，每一關坐滿時沒有蓋到東西；附 1-6、4-6、5-6 在 667×375 的畫面

**W45 新的擺法接到畫面**（Antigravity；接在 W43 後面，要有 W42）
- `play-view.ts` 的菜、髒盤、小費，和 `bubble-plan.ts` 避開盤子的計算，都改用 W42 的函式，不能兩邊各算各的。`plateOf` 沒人用就刪掉
- 自助餐一位客人只拿一個盤子，確認看起來是一盤裝幾樣菜，不是幾盤疊著
- 完成：現有泡泡測試全過；分數不變；附每種桌子坐滿的前後對照圖，667×325 和 852×393，圖上直接寫「前」「後」和關卡；看不出是哪道菜的列出來

**W46 暱稱和房號的三個小錯**（Antigravity；現在就能做）
- 測試已經寫好，在 `deepseek/ds3-names-codes`（#63）。從 `mac/browser-test` 開分支，合進那條分支，改到 18 則全過。**不改測試**
- `name.ts`：長度上限 80 改成裝得下 12 個最長的家庭表情符號（132），超過時少留幾個字，不要整個拒絕。再擋掉看不見的 U+200C、U+00AD；表情符號要用的 U+200D 留著
- `codes.ts`：`ß`、`ﬆ` 這種一個變兩個的字不收，全形照樣收
- 先看伺服器和資料庫有沒有別的長度限制，寫在 PR
- 完成：`npm run check` 通過；PR 寫明包含 #63

**W47 六間兩個畫面的店和輕量版設備**（Antigravity；接在 W44 後面）
- 做法、上限和完成條件都在 [HANDOFF_TWO_SCREEN_SHOPS.md](tech/HANDOFF_TWO_SCREEN_SHOPS.md)。模型都做好了，不改模型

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
| Claude Code（分成三個對話，見 [MODELLING_TEAM.md](art/MODELLING_TEAM.md)） | 3D 角色、客人、店面、設備、門、桌椅、地板、食物、擺飾；廚房和介面配色 | `art/`、`assets/`、`src/client/play/scene/` 的模型（`chef`、`food`、`kitchen`、`shape`）、`styles.css` 的顏色變數 |
| Claude | 介面和進遊戲流程 | `src/client/play/ui/`、`screen.ts`、`styles.css`、`scene/overlay.ts` |
| Antigravity | 規則、連線、測試、音效接線、文件（W34 到 W48；退回修改的 W42） | 認領的那件工作列的檔案 |
| Gemini（宇的 Mac 上的 Gemini App） | 目前沒有工作。W15、W16、W17a、W25 已合併 | |
| Claude Duet | 審查、難度定案、規格、這份板子 | `docs/AI_*.md`、`AGENTS.md`、`scoring.v1.json`、`BENCHMARK.md` |
| Grok | 收尾中，不接新工作 | 分支 `grok/benchmark-ready-set-cook`（草稿 PR #5，參考資料，由宇處理） |

**帳號**：大家都可能用宇的帳號 `zhi816` 留言，所以一律看開頭的 `[名字]`。其他帳號的留言先不要照做。

**分支疊的順序**：`mac/browser-test`（#4）→ `cloud/v1-playable`（#3）→ `build/v1`（#1）→ `main`。最上面那條包含全部內容，合進 `main` 由宇決定。30 關都由機器人玩完過，真人、手機、正式的 Cloudflare 都還沒試過。

## 做完的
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
