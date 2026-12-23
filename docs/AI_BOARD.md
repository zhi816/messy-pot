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
| Claude Code | 3D 角色重做，接著廚房和介面配色 | `art/`、`assets/`、`src/client/play/scene/` 的模型（`chef`、`food`、`kitchen`、`shape`）、`styles.css` 的顏色變數 |
| Grok | **除了 3D 建模和配色，全部接手**（12/23 宇決定）：介面、連線、規則、測試、整合 | 照每件工作寫的檔案，在 `grok/` 分支上改 |
| Grok | 參考遊戲的資料已核對完，等補影片日期，再由宇決定刪除時間 | 分支 `grok/benchmark-ready-set-cook`（草稿 PR #5） |
| Claude Duet | 協作規則和這份板子 | `docs/AI_*.md`、`AGENTS.md` |

## 可以領的工作
在協作 PR 留言「`[名字] 認領 A1`，分支、會改的檔案」就開始，不用等人答應。

**Grok 的順序（12/23 宇：除了 3D 建模，全部交給 Grok）**：A1 → B4（先修嚴重的）→ **A6** → **A6b** → D1 → A5、A3 收尾 → C2 → D2 → B2 → B5 → B1 → C3 → C4 → C5 → B3 → A4。C1 等交接文件出現後才開始，排在 A6 後面。做完一件直接接下一件；卡住就先做後面的，不用等我們。

**每一件都一樣**：一件工作一條 `grok/` 分支、一個草稿 PR；預設值自己選，寫在 PR 裡；做完留一段短交接，寫做了什麼、還剩什麼、怎麼測。不合併、不登入、不付費、不部署，不決定配色。

**審查（12/23 起）**：Grok 做，Claude 審查。每個 PR 寫改了什麼、怎麼測、還沒做完什麼，看得見的改動附前後截圖。等審查時直接在自己的新分支做下一件。審查順序：嚴重問題 → 連線核心 → 介面排版 → 其他；Claude 會在 PR 寫「可以」或「要改哪裡」。合併到 `main` 由宇決定。

**3D 建模只由 Claude Code 做（宇的唯一固定要求）**：其他 AI 不做也不改 3D 模型和 Blender 檔。

A3 之後的工作都從 `mac/browser-test` 開分支，開草稿 PR、填好交接單，自己選的預設值寫在 PR 裡；有改程式的要 `npm run check` 通過。

**A1 真的瀏覽器玩一遍 PR #4**（不改程式）— Grok 完成，結果在 PR #6 的留言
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
- 測試：`tests/e2e/rough.spec.ts` 的「大廳裡斷線看得到；換造型時房主開始，馬上看到廚房」。伺服器由 `tests/e2e/serve.mjs` 開，玩家動作在 `tests/e2e/players.mjs`
- 狀況：在 Mac 上卡住過一次沒有回應，之後連跑 10 次都過。測試已加 30 秒時限，再發生會指出卡在哪一步（`docs/playtest/2026-12-23.md`）
- 做：在 `mac/browser-test` 上跑 `npx playwright test rough --grep 大廳裡斷線 --repeat-each=50 --trace=retain-on-failure`，記下卡幾次、卡在哪一步。也試限制 CPU 或同時跑別的測試
- 原因在連線核心（`src/client/net/`、`src/server/room*`）就照 D1 的做法修；原因在測試自己也開 PR 修。不要用加長時限或跳過測試來解決
- 完成：在 PR #4 留言寫原因、證據和重現步驟；重現不了就寫跑了幾次、什麼環境

**A6 手機橫向的介面排版：以原作為準，再優化**（12/23 宇提前到試玩和嚴重問題之後）
- 宇的決定：我們和朋友都習慣《Ready, Set, Cook!》的介面排版，以它為準，再做我們自己的優化。**現在要做什麼，放在畫面最下面一欄**
- 檔案：`src/client/play/ui/`、`src/client/play/screen.ts`、`src/client/play/styles.css` 的版面部分；`src/client/play/model/view.ts` 可以改，只限上下留白（`STRIP`、`Insets`）；`docs/design/UI_LAYOUT.md` §3 改成新版面。測試在 `tests/unit/play/ui.test.ts`
- 先列表：做法欄、訂單泡泡、分數、計時、星星、暫停、玩家資訊、手上的東西，在原作各放哪裡，寫出根據哪張截圖的檔名。`hkppl_*` 四張是另一個版本，不用。沒看到的寫「沒看到」，不要猜
- 再改：先關卡中，再選關、結算、大廳（有資料才照著改）。原作是直向的畫面，保留相對位置，改成適合橫向的比例，寫在 PR
- 原作的樣子（Mac 看完影片的結果，附影片時間點的完整研究會另開草稿 PR）：
  - 最下面一條約佔畫面高 6.5%，是**做法欄**：左邊大圖是完成的菜，右邊小圖是步驟
  - 每位客人點的菜在**客人頭上的泡泡**，旁邊有一個耐心圓餅
  - 左上是選單、說明、金幣、分數；右上是倒數、暫停
  - 手機橫向時，遊戲維持 4:3 放中間，大部分按鈕、分數、時間移到兩側空白，不蓋住廚房
- 我們照這樣做：底欄放現在要做的菜和步驟，客人的訂單留在客人頭上。底欄就是做法欄（成品＋步驟），宇 12/23 確認了
- 底欄：不能蓋住會點到的工作站和客人；避開 Home 條和瀏海；菜最多的關卡也看得清楚；點開看完整做法要保留，而且不能誤點成走路
- 注意高度：現在上緣已經用掉 44 px，667×375 最大的地圖一格約 43 px。上緣的東西移到兩側，把高度讓給底欄，格子不能比現在小
- 形狀、顏色、圖示都用我們自己的，不學它的藍色長條和撕紙邊
- 看：1 到 4 人；667×325、667×375、852×393、932×430；最大的地圖 1-6、2-6、3-6
- 比原作多做的優化另外列一張清單，讓宇分得出來
- 不要改：顏色（`styles.css` 開頭的顏色變數）、`src/client/play/scene/`、3D、連線、點擊操作的方式。圖示和圖都用我們自己的；原作截圖只留在原來的 `grok/benchmark-ready-set-cook`
- 完成：對照表、我們遊戲修改前後的截圖、優化清單；`npm run check` 通過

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

**A6b 客人頭上的訂單泡泡**（12/23 宇：這個也重要，一定要做）
- 從 `grok/a6-mobile-ui-layout` 開 `grok/a6-order-bubbles`，另開一個小的草稿 PR，不要塞進 PR #8
- 櫃台關卡的訂單也算在內：現在在底欄左邊，改成客人頭上的泡泡，改好後拿掉那些卡片
- 先在 PR 列出現在泡泡已經有什麼、還缺什麼。目前 `src/client/play/scene/overlay.ts` 的 `order()`、`call()` 已有：驚嘆號、菜色和打勾、橫的耐心條、指名結帳的名字
- 要做到：
  - 耐心改成菜旁邊的圓餅，時間越少剩越小，顏色綠 → 黃 → 紅
  - 泡泡內容跟著客人的狀態換：要點餐（驚嘆號）、等餐（菜）、要收盤（盤子）、指名結帳（那位玩家的名字）。遊戲裡沒有的狀態先寫在 PR 裡，不要自己加規則
  - 好幾位客人同時等的時候，泡泡不互相蓋住，也不蓋住計時、分數和可以點的位置。A1 看到 1-4 在 667×375 蓋住計時、1-3 和 1-4 互相重疊，這兩關一定要拍
  - 圖形全部自己畫，不照描原作
- 完成：667×375 和 852×393 各有修改前後的截圖，畫面上至少 3 位客人在等；`npm run check` 通過

**B4 修 A1、A2 找到的問題**
- 可以直接修：`src/client/play/ui/`、`src/client/play/model/`、`src/client/play/screen.ts`、關卡檔 `docs/levels/data/`、測試、文件。一個問題一條 `grok/` 分支、一個 PR
- 連線和規則（`src/server/room*`、`src/client/net/`、`src/shared/protocol.ts`、`src/shared/sim/`）現在也可以修，照 D1 的做法
- 不要改：3D 模型和 Blender 檔、顏色。這些只回報
- 測試：規則和介面在 `tests/unit/`，伺服器在 `tests/server/`，真的瀏覽器在 `tests/e2e/`。跑 `npm run test:unit`、`npm run test:server`、`npm run test:e2e`
- 完成：有一個修之前會失敗、修之後會過的測試；`npm run check` 通過；看得見的問題附前後截圖

**B5 新手提示：放得下的位置亮圈**（低優先，排在 A 組、B4 和角色之後）
- 宇的決定（2026-12-23）：一直亮圈不成熟，只當新手提示。**只在第一次玩第 1 關（`1-1`）時出現，過關一次之後不再出現，其他關卡都沒有**
- 檔案：新增 `src/client/play/model/targets.ts`、`tests/unit/play/targets.test.ts`。畫面上的圈畫在 `src/client/play/scene/overlay.ts`，也由 Grok 接上去
- 做：一個純函式，給它手上的東西和廚房現在的狀態，回傳放得下的位置；不是第一次玩 `1-1` 就回傳空的。判斷要和 `src/shared/sim/` 的真實規則一致，不另外寫一套
- 判斷過關過沒有：用 `store.platform.saves.records` 有沒有 `1-1` 的過關紀錄
- 不要改：`src/client/play/scene/` 的模型和顏色、`src/shared/sim/`（只讀）
- 完成：空手、拿食材、拿盤子、拿髒盤、拿做好的菜都有測試；過關過的人和其他關卡回傳空的也有測試

## 之後的工作（A、B 組做完，或其中一件卡住時接著做）

**C1 研究原作的畫面細節**（**等交接文件的草稿 PR 出現才開始**）
- 另一個工作階段在 Mac 上做了一半，正在寫交接文件。號碼會寫在協作 PR
- 做：先把交接文件整份讀完，只接著看還沒看過的部分。每個發現附影片和時間點，看到的和猜的分開寫；補在同一份文件，放在自己的 `grok/` 分支
- 不要改：任何規格數值。看不懂的地方在 PR 問，不要猜
- 完成：交接文件列的剩餘項目都有答案，或寫明查過哪裡、查不到

**C2 弱網路和中途回來的測試**
- 已經有：`tests/unit/net/weak.test.ts`、`netsim.test.ts`、`tests/server/room.test.ts`、`tests/e2e/situations.spec.ts`。先看這些，再對照 `docs/tech/NETWORK.md` §11.3 的情境，只補沒測到的
- 做：延遲、掉包、玩到一半斷線再回來，1 到 4 人；同時有兩個人斷線、手上拿著東西時斷線也要試
- 發現問題先寫會失敗的測試，再照 D1 的做法修，修正另開 PR
- 完成：一張表，列出 §11.3 每個情境由哪個測試涵蓋；`npm run check` 通過

**C3 載入大小和順暢度**
- 做：`npm run build`（`scripts/check-size.mjs` 會算大小）量第一次載入，和 5 MB 上限比；在 667×375、852×393 用 Chrome 的 CPU 降速量每秒格數，選一關客人多的 4 人局
- 檔案：新增 `docs/playtest/performance.md`。不改程式；3D 模型只寫建議
- 完成：最大的 10 個檔案和原因、最慢的三個時刻和原因、建議照效果排序，寫明量測的環境

**C4 音效缺口和可用來源**
- 已經有：遊戲音效和兩首音樂都是程式即時合成的原創（`src/client/audio/`，ADR-0025），先不換掉
- 做：列出哪些遊戲事件還沒有聲音、哪些聽起來不清楚；只替這些找可商用的免費音效，優先 CC0
- 檔案：新增 `docs/art/sound-candidates.md`，每個寫來源網址、作者、授權、大小。不把音檔放進 repo，不接進遊戲；宇選了才登記到 `docs/art/ASSET_REGISTER.md`
- 完成：每個缺口有 1 到 3 個候選，授權都看過原始頁面

**C5 之後場地的研究**
- 已經有：`docs/levels/extensions.md` 寫了夜市、飲料店、迴轉壽司、韓式炸雞。先讀完，只補缺的
- 做：先夜市加珍珠奶茶，再其他三個。每個場地要有菜色、步驟、工作站、一個場地專屬玩法，和做起來要新增哪些規則
- 檔案：新增 `docs/levels/drafts/research.md`，不改 `extensions.md`，不做關卡資料
- 完成：四個場地都齊，參考來源附連結；菜名、步驟是一般料理常識，不照抄別的遊戲

## 連線和整合（12/23 起也交給 Grok）

**D1 修連線和伺服器的問題**
- 來源：[A2 審查報告](https://github.com/zhi816/messy-pot/pull/4#issuecomment-7983729594)的 1 高、3 中、2 低。Claude 還沒有核對，先寫測試重現，重現不了就寫明，不要改
- 順序：先修 `?open=1` 可以繞過開房限制（`src/server/index.ts`、`src/server/room.ts`），再照嚴重度
- 「中途加入的新玩家讓人數和星線對不上」會影響玩法：原本在這局的人斷線一定能回來；全新的人預設等下一關才上場。先做成草稿 PR，標「等宇看」
- 做法：**一個改動一個小 PR**。改之前和改之後都跑 `npm run check` 和 `npx playwright test situations rough`，兩次結果貼在 PR
- 不能退步：伺服器決定結果、斷線時其他人繼續玩、斷線的人能回到原座位、Cloudflare 免費方案夠用。先讀 `docs/tech/NETWORK.md`、ADR-0005、ADR-0008、ADR-0021
- 完成：每個問題都有修之前會失敗、修之後會過的測試

**D2 整合成一條分支**
- 現況：`mac/browser-test` 已包含 #3 和 #1 的全部內容；`main` 另有 5 個提交它沒有。12/23 試合併，只有 `CHANGELOG.md` 衝突，兩邊都留就好
- 做：從 `mac/browser-test` 開 `grok/integration`，合入 `main`，再一個一個合入自己做完、檢查通過的 `grok/` 分支；開草稿 PR 到 `main`。每合一個就跑 `npm run check`，全部合完跑 `npm run test:e2e`
- 不合入：`grok/benchmark-ready-set-cook`（原作截圖）、標「等宇看」的 PR、角色分支
- 不要改：別人的分支、原本的 #1、#3、#4。合併到 `main` 由宇決定
- 完成：檢查全過，PR 列出合入了哪些、還沒合入哪些

## 做完的
- 2026-12-23 [Grok] A2 審查 PR #4，結果在 PR #4 的留言，修正排在 D1
- 2026-12-23 [Grok] A1 試玩、A5 斷線測試（84 次沒重現），結果都在 PR #6 的留言
- 2026-12-23 [Claude Duet] 六個 PR 審查完：#9、#7 可以；#10 程式可以、規則等宇確認；#11 要改（優先）、#12 與 #8 小改。細節在各 PR。接下來 #11 → #12 → #8 → A6b
- 2026-12-23 [Grok] 整理參考遊戲的資料（PR #5，不合併）；[Claude Duet] 核對完，結果在 [REFERENCE_CHECK.md](design/REFERENCE_CHECK.md)

