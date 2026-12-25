# REQUIREMENTS.md 逐條核對（DS6）

> 核對對象：`claude/multi-ai-handoff` 的 `docs/REQUIREMENTS.md`，最後更新 2026-12-25 12:27（下列行號都以該版本為準）。程式對照 `mac/browser-test` 最新 `2311e12`。
> 只回報，不改程式；`§1–§8` 每條只給一種結果：**有做到（附檔案:行號）**、**部分做到（寫缺什麼）**、**沒看到**、**要用眼睛看**（3D 造型、配色、整體視覺與主觀體驗；不靠程式判定）。
> 協作板已排的工作寫上編號。`§9` 是尚未決定、`§10` 是作廢說法、`§11` 是維護規則，另列在文末，不算四種結果。
> 本次 `npm run check`（見 PR 說明）：biome 0 errors／85 warnings／2 infos（既有 `styles.css`）、typecheck 通過、58/58 測試檔、1417/1417 則通過、build 通過（3161.5 KB / 5120.0 KB）。

## §1 最重要的十件事

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 14 | FB 原作是最低標準，只能更好 | 要用眼睛看 | 整體比較與操作體驗；自動測試只能驗個別規則，無法取代對原作試玩比較 |
| 15 | 操作已定案：點擊操作 | 有做到 | 點擊目標走過去：`src/client/play/scene/director.ts:224-237`、`src/client/play/model/hints.ts`；`tests/unit/motion.test.ts`、`tests/unit/path.test.ts` |
| 16 | 3D 建模只由 Claude Code 做 | 有做到 | 分流寫在 `REQUIREMENTS.md:186-191`；協作板 `AI_BOARD.md` 也把 3D 只排給 Claude Code；DeepSeek 沒有改 `src/` 或模型 |
| 17 | 角色最重要，照參考圖水準做，做好先給宇看 | 要用眼睛看 | 3D 造型與驗收；參考圖在 `ref/character-refs`（PR #18，不合併） |
| 18 | 介面、角色、廚房、食材同一套風格 | 要用眼睛看 | 整體視覺一致性 |
| 19 | 手機橫向版面最重要 | 部分做到 | 有 667×375、852×393、667×325 版面與泡泡測試（`tests/unit/play/bubbles.test.ts:134-151`、`docs/design/UI_V2_SPEC.md:63-64`）；**缺**：真手機／Messenger 內建瀏覽器未測（`docs/HANDOFF.md:124-130`；W34 待做） |
| 20 | 商業級品質，不能幼稚、廉價、粗糙 | 要用眼睛看 | 主觀視覺與整體完成度 |
| 21 | 場景像真的店家，設備一眼認得出 | 要用眼睛看 | 3D 模型與店內配置（W43、W45、W47、W41 等尚在後續） |
| 22 | 弱網路、斷線重連一定要穩 | 部分做到 | 有斷線續玩、重連、弱網模擬測試（`tests/unit/net/weak.test.ts`、`tests/unit/net/weak-gaps.test.ts`、`tests/server/weak-network.test.ts`，本次全過）；**缺**：W39 要等 W31 合併後在新地圖重跑，真手機／Messenger 通話情境未測（`docs/HANDOFF.md:124-130`） |
| 23 | 只用 Cloudflare 免費方案，不花錢 | 部分做到 | Workers＋D1＋Durable Object 架構與本機額度估算在 `docs/HANDOFF.md:23-74`、`docs/decisions/0001-hosting-cloudflare.md`；**缺**：實際部署後帳單與免費額度驗證，W36 未做 |

## §2 遊戲定位

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 26 | 原創多人料理網頁遊戲，中文名「一鍋亂」；名稱、角色、關卡、美術自己做 | 有做到 | `README.md:1`、`src/client/play/ui/home.tsx:49`；`docs/decisions/0004-original-ip-only.md`；關卡與菜單資料為原創（`docs/levels/data/`、`tests/unit/classic.test.ts`） |
| 27 | 不上架 FB | 有做到 | 平台只有網頁介面（`src/client/platform/web.ts:1-30`）；沒有 FB SDK／登入；只有 Messenger 邀請連結（`src/client/platform/invite.ts:33-35`）；`docs/decisions/0004-original-ip-only.md` |
| 28 | 邀請要最簡單：點連結直接進房；也可輸入 4 碼房號 | 有做到 | 連結 `/r/<code>`：`src/client/platform/invite.ts:35,71`；網址房號：`src/client/net/seat-store.ts:32-35`；4 碼：`src/shared/config.ts:67`；首頁輸入：`src/client/play/ui/home.tsx:60-131`；`tests/unit/platform/invite.test.ts:62-71` |
| 29 | v1 最多 4 人，之後可能到 6 人，人數不要寫死 | 部分做到 | `ROOM.maxPlayers` 讀 `scoring.maxPlayers`（`src/shared/config.ts:64-67`、`docs/design/scoring.v1.json:4`），但**寫死 4**：出生點必須剛好 4 個（`src/shared/levels/parse.ts:146`、`docs/levels/tools/levels.py:519`），各關資料也是 4 個 `spawns`；`byNumber` 資料只列 1–4（`src/shared/sim/rules.ts:71-75`） |
| 30 | 登入只用一個 ID 輸入框，沒有密碼，不用 FB；建立新 ID 前先確認 | 有做到 | 單一輸入框與「還沒有人用過，要建立新的嗎？」／「這是你嗎？」：`src/client/play/ui/login.tsx:14,60-75,83-120`；`tests/server/login.test.ts:29-110`；`docs/HANDOFF.md:81,93` |
| 31 | ID 1–12 字，中文或英文、不能空白與表情符號、大小寫視為相同 | 有做到 | `src/shared/login.ts:5-17`（1–12、NFKC、只收中文／英數、`loginKey` 小寫）；`tests/server/login.test.ts:29-70`；註：DS3 在邊界字元（NFKC／ZWJ 等）抓到的小問題轉 W46 |
| 32 | 紀錄屬於個人，不分單人多人；只有更好才更新；先比星數再比分數 | 有做到 | 伺服器 `src/server/db/records.ts:7-13`；前端合併 `src/client/platform/records.ts:25-37`；單人與多人共用個人紀錄：`tests/unit/platform/web.test.ts:217-237`、`tests/server/login.test.ts:117-145` |

## §3 玩法

### 操作和流程

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 36 | 點哪裡就走哪裡，角色要真的走路 | 有做到 | `src/client/play/scene/director.ts:224-237`、`src/shared/levels/guest-path.ts`；`tests/unit/motion.test.ts`、`tests/unit/path.test.ts` |
| 37 | 一關結束後回到選關，再選下一關 | 有做到 | 結算有「回選關／再來一次」：`src/client/play/ui/result.tsx:144-156`；房主回大廳選下一關：`src/server/room.ts:494-497`、`src/client/net/session.ts:288-305` |
| 38 | 有人斷線時其他人繼續玩，斷線的人回來可以接著玩 | 有做到 | `src/shared/sim/game.ts:1385`（`stepShorthanded`）、`src/shared/sim/rules.ts:85-90`；`tests/unit/net/weak.test.ts`、`tests/server/weak-network.test.ts` |
| 39 | 關卡進行中才來的朋友，等下一關再加入 | 有做到 | `docs/decisions/0040-midgame-join-waits.md:1-19`；`tests/server/play.test.ts:230-246`（這一關結束後等待中的玩家下一關上場）；`src/client/play/ui/lobby.tsx`、`docs/design/UI_V2_SPEC.md:18` |
| 40 | 開啟、選關、大廳、開始、結算流程與步驟順序商業級水準 | 要用眼睛看 | 流程畫面與體驗；畫面流程已列在 `docs/design/UI_V2_SPEC.md:6-16` |
| 41 | 白圈只能當新手提示，只在第一次玩的第 1 關出現，優先度低 | 沒看到 | 在 `src/` 搜尋不到白圈／亮圈提示的實作；目前新手相關只有教練文字與教學關計時（`src/client/play/model/hud.ts:186`、`src/shared/sim/game.ts:293`） |

### 點餐和結帳

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 44 | 客人點餐泡泡顯示在頭上，一定要有 | 有做到 | `src/client/play/model/hud.ts:247-272`、`src/client/play/scene/overlay.ts:196-211`；泡泡位置／不重疊測試 `tests/unit/play/bubbles.test.ts:44-128` |
| 45 | 點餐時不指名任何人，只有結帳才指名；結帳前泡泡不能有指名標記 | 有做到 | `docs/design/UI_V2_SPEC.md:35-36`；點餐／等菜泡泡只有菜色與耐心（`src/client/play/model/hud.ts:230-272`）；指名只出現在結帳 `pay` 泡泡（`src/client/play/scene/overlay.ts:447-453`） |
| 46 | 只有被指名的人能收；拖太久錢變少、桌子被佔；每家第 4 關起、單人不出現、斷線改指名別人 | 有做到 | `src/shared/sim/game.ts:642-663`（`ring`／`callsNext`）；數值 `docs/design/scoring.v1.json:40-42`；指名與換人測試 `tests/unit/play/hud.test.ts:67,163`、`tests/unit/classic-buffet.test.ts:768`、`tests/unit/w5-entrance.test.ts:333-380` |

### 難度和星數

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 49 | 不要太難但有挑戰；1、2、3 星明顯分開；2★ 不難拿，3★ 比 2★ 難但不輕鬆 | 部分做到 | 有模擬星線與難度資料（`docs/design/scoring.v1.json:14-34`、`docs/playtest/star-difficulty.md`）；**缺**：真人試玩回饋（`docs/HANDOFF.md:108-110`；W40 待重看 30 關星線） |
| 50 | 1、2、3、4 人分數標準分開算 | 有做到 | `src/shared/sim/rules.ts:69-75`（`byNumber` 的 `starRatio`／`power` 等依人數）；各關星線與模擬資料 `docs/levels/data/`、`docs/levels/README.md:55` |
| 51 | 計分、時間、難度以原作為基準，再參考其他遊戲與玩家回饋 | 部分做到 | 有基準研究與計分說明（`docs/design/BENCHMARK.md`、`docs/design/COMPARISON.md`、`docs/design/scoring.v1.json`）；**缺**：真人玩家回饋（`docs/HANDOFF.md:108-110`、`docs/playtest/2026-12-23.md` 僅機器人／本機試玩） |
| 52 | 2★約 3★的 50–66%，1★最多 1/3；改過的關卡重新模擬 | 有做到 | 比例定義 `docs/design/scoring.v1.json:20-23`；模擬工具 `docs/design/sim/score_sim.py`／`docs/levels/tools/levels.py`；本次 30 關通過 `tests/unit/w5-check.test.ts:80-91`；星線資料在 `docs/levels/data/` |
| 53 | 切菜 3 秒、煮好 14 秒燒焦每關都有；燒焦再 10 秒著火第 4 關起 | 有做到 | `src/shared/sim/rules.ts:31-41`、`docs/design/scoring.v1.json:63`；著火旗標在 15 個第 4–6 關（`docs/levels/data/`、`tests/unit/levels.test.ts` 資料檢查）；規則測試 `tests/unit/rules.test.ts` |

## §4 關卡和場地

### 內容

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 57 | 前面關卡先貼近原作，能還原的都還原；台灣主題另外獨立的關卡放後面 | 部分做到 | 順序：經典披薩／自助餐 12 關在前、台灣 18 關在後（`src/shared/levels/data.ts:94-125`）；**缺**：與原作貼近程度要靠眼睛／試玩對照（`docs/design/REFERENCE_VIDEO.md`、`docs/design/COMPARISON.md`） |
| 58 | 經典關卡一定要有披薩、沙拉、外帶盒裝披薩、可樂機；飲料以後可增加 | 有做到 | 菜單與規則 `tests/unit/classic.test.ts:110-122`、`tests/unit/classic-buffet.test.ts:202-243`；資料 `docs/design/scoring.v1.json` 的菜單／`docs/levels/data/4-*.json`、`5-*.json` |
| 59 | 每家店至少 6 關，難度一步步上去，場地看難度擴增、越後面越大 | 部分做到 | 5 個場地各 6 關（`tests/unit/levels.test.ts:15-16`）；難度／關卡資料在 `docs/levels/README.md:25-53`；**缺**：場地大小不全部遞增——依 `SHOPS.md` 的可用格數，5-1=85 → 5-2=75、5-3=84（見下行） |
| 60 | 同一家店，後一關的場地不能比前一關小 | 部分做到 | 4-x 可用格數 81→91→92→93→156→169、5-4→5-6 遞增；**缺**：5-2 可用 75 < 5-1 的 85，5-3 可用 84 < 5-1 的 85（`docs/levels/drafts/SHOPS.md:27-42`；實際資料同值）；4-3→4-4 總格數 13×9→13×8 但可用 92→93。待 Claude 決定是否算違反（推測：可用格數為準，5-2／5-3 仍不合格） |
| 61 | 之後加自己的特色場地：先台灣（夜市、珍奶），再日本、韓國等亞洲特色 | 沒看到 | 只有設計筆記 `docs/levels/extensions.md:1-25`（夜市、飲料店、壽司、炸雞的構想）；沒有地圖、資料或程式 |
| 62 | 經典披薩 6 關、經典自助餐 6 關排最前面，原本 18 關台灣主題往後，共 30 關 | 有做到 | `src/shared/levels/data.ts:94-125` 的 `RAW_LEVELS` 順序；`tests/unit/levels.test.ts:15-16` 驗 30 關與 5 場地；註：`README.md:5`、`docs/levels/README.md:3`、`docs/HANDOFF.md:7` 還寫 18 關／3 場地，文件更新排 W37 |

### 場地大小和切換畫面

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 65 | 每個場地的大小要規劃清楚 | 有做到 | `docs/levels/drafts/SHOPS.md:25-42` 的總格數／可用格數表、`docs/levels/drafts/LATE_MAPS.md`；30 關資料 `docs/levels/data/` |
| 66 | 手機畫面有限，大場地分上下或左右兩區，走過去才切換畫面 | 有做到 | 7 關有兩個畫面：`src/shared/levels/data.ts` 對應地圖資料的 `screens`；`src/client/play/model/screens.ts:7-47`；`tests/unit/play/screens.test.ts`、`tests/unit/w5-check.test.ts:220-237` |
| 67 | 後面關卡要能分工：上下／左右各 2 人、兩區都有事、客人區較單純；自助餐例：廚房→中島→客人區補餐檯 | 部分做到 | 地圖／站點與 W25 設計已進資料（`docs/design/THEME_MECHANICS.md`、`docs/levels/README.md:32-33`）；**缺**：W47 六間兩個畫面的店與輕量設備接進遊戲尚未做；W40 星線／工作量模擬待做 |
| 68 | 自助餐類兩畫面照此排；1 人走得通、3 人 2+1、出單依人數；缺料兩區都看得到；模擬檢查工作量 | 部分做到 | 5-5、5-6 及自助餐流程資料（`docs/levels/README.md:32-33`、`docs/design/THEME_MECHANICS.md`、`tests/unit/classic-buffet.test.ts:900-920`）；**缺**：W47 店面／輕量設備未接、W40 工作量／星線重看未做；1–4 人自動玩家有覆蓋（`tests/unit/bots.test.ts`） |
| 69 | 分工玩法依每家主題決定，不要每家都套自助餐 | 有做到 | W25 五家各自方案已採用（`docs/design/THEME_MECHANICS.md:1-69` 及各店章節）；目前地圖／規則依各店不同 |
| 70 | 共同只有「兩區都有事做、都忙」，每家店分工與交接方式不同 | 有做到 | `docs/design/THEME_MECHANICS.md:1-12`（共通原則與各店方案）；`docs/levels/drafts/SHOPS.md` 各店布局 |
| 71 | 街角披薩：廚房揉麵／切料／顧窯，客人區點餐／倒可樂／裝盒，中間組披薩檯；最後一關 6 人大桌 | 部分做到 | 菜單與容器規則在 `tests/unit/classic.test.ts:110-122`、`docs/levels/README.md:23-33`（4-6 有 6 人整桌）；**缺**：店面／設備模型尚未全部到位（`docs/devlog/2026-12-25.md:28,32,51,61`；六間兩畫面店 W47），視覺要用眼睛看 |
| 72 | 港邊自助餐：客人拿菜、廚房大量煮、客人區補菜／收盤、中島交接、整團人潮 | 部分做到 | `tests/unit/classic-buffet.test.ts:363-475,900-920`（餐檯／自助餐流程／5-x）；**缺**：5-x 後期店面／輕量設備（W47、`docs/devlog/2026-12-25.md:32,61`），視覺要用眼睛看 |
| 73 | 巷口小館：廚房湯麵／熱炒，客人區點餐上桌收碗；最後一關辦桌 6 人同桌菜要湊齊一起上 | 部分做到 | 1-5、1-6 整桌／`serveTogether` 規則在 `docs/levels/README.md:32-33`、`tests/unit/party.test.ts`、`tests/unit/w5-entrance.test.ts`；**缺**：1-5、1-6 兩畫面店模型（W47、`docs/devlog/2026-12-25.md:61`），視覺要用眼睛看 |
| 74 | 早安早餐店：沒大桌比快；煎台裡面下鍋外面起鍋；外面配飲料／裝袋；忙時急客 | 部分做到 | 早餐店關卡／設備資料 `docs/levels/README.md:35-43`、`docs/design/THEME_MECHANICS.md`；**缺**：店面模型／視覺尚未全部到位（`docs/devlog/2026-12-25.md:28,32,51`），視覺要用眼睛看 |
| 75 | 阿嬤自助餐：靠輸送帶或送菜電梯交接；大鍋炒菜／排便當洗餐盤；學校整批便當 | 部分做到 | 3-4～3-6 輸送帶與 3-6 整批訂單在 `docs/levels/README.md:45-53`、`tests/unit/batch.test.ts`、`tests/unit/classic-buffet.test.ts`；**缺**：3-6 兩畫面店模型（W47、`docs/devlog/2026-12-25.md:61`），視覺要用眼睛看 |
| 76 | W25 選定方案：披薩中島共用配料台、港邊中島接力、巷口整桌湊齊、早餐雙面煎台、阿嬤整批便當；每關只用一種容器 | 有做到 | `docs/design/THEME_MECHANICS.md:1-12,68`（各店最推薦方案）；單一容器由 `src/shared/levels/data.ts:131-135`（`containerOf`）處理；`tests/unit/classic.test.ts:110-122`、`tests/unit/levels.test.ts:74-97` |
| 77 | 能交給 Gemini 做的先給它做，Claude 之後再審 | 有做到 | W25 設計由 Gemini 完成並採用（`docs/design/THEME_MECHANICS.md:1-4`）；協作板目前 Gemini 無新工作 |
| 78 | 原作雙箭頭門墊直接切畫面不捲動；667×375 每格至少 40px；只有走過去的人切換；另一區有事邊緣提示 | 有做到 | 切畫面與邊緣提示模型 `src/client/play/model/screens.ts:7-47`；接入 `src/client/play/scene/director.ts:468-470,495-507`、`overlay.ts:214,725-780`；畫面尺寸檢查 `tests/unit/w5-check.test.ts:182-208`；`tests/unit/play/screens.test.ts` |
| 79 | 左右上下安排要像真的店家；門口、客席、出餐檯、廚房順動線，設備同類放一起 | 要用眼睛看 | 布局／店面視覺；設計表在 `docs/levels/drafts/SHOPS.md`（W47 待接） |
| 80 | 內場（廚房）和外場（用餐區）地板用不同顏色分開 | 要用眼睛看 | 配色；地圖分區資料有（`tests/unit/w5-check.test.ts:221-237`：廚房 0、外場 1） |
| 81 | 整個空間像真小屋、真店家；牆壁呈現、場景滿版 | 要用眼睛看 | 3D 牆面與店面（W47 等） |
| 82 | 每一關店家大小、布局、形式都不同 | 要用眼睛看 | 3D 店面；地圖／SHOPS 設計見 `docs/levels/drafts/SHOPS.md:10-22` |
| 83 | 左、右、後三面牆有厚度牆角，前面矮牆；窗外景、柱子、吊燈、凹座、斜／弧檯面；不擋廚師客人泡泡；先做 4-1／5-1 樣張 | 要用眼睛看 | 3D 模型與視覺；W47 後續店面 |
| 84 | 真商店感；牆有高度、四面做好、至少左／右／上包起，滿版沉浸；裝潢拉高 | 要用眼睛看 | 3D 店面與視覺 |
| 85 | 檢查大小和布局，太擠的地方要調整 | 要用眼睛看 | 布局體感；地圖檢查工具可輔助（`docs/levels/tools/levels.py`） |
| 86 | 4-1 實際遊戲畫面太小、太擠 | 要用眼睛看 | 已改 B 版（4-1 資料 11×9）；體感仍需眼睛看 |
| 87 | 角色縮小一點，店裡可能也要擴大 | 要用眼睛看 | 模型比例 |
| 88 | 整體縮小一點點：頭太大；家具縮後要和角色和諧 | 要用眼睛看 | 3D 比例與模型 |
| 89 | 角色和客人縮到約 90%；椅子、檯面高度、手上盤子和食物微調；實際畫面檢查 | 要用眼睛看 | 3D 比例與視覺 |
| 90 | 4-1 用 B 版：廚房走道 3 格深（11×9）、角色／客人約 90%、家具不縮 | 要用眼睛看 | 4-1 地圖資料已是 11×9（`docs/levels/data/4-1.json`、`docs/levels/drafts/SHOPS.md:31`）；角色與家具外觀要用眼睛看 |
| 91 | B 比例和 3 格深走道套用到其他關，後面不比前面小；名牌不蓋砧板 | 要用眼睛看 | 名牌避讓有測試（`tests/unit/play/tags.test.ts:23-48`）；角色比例與各關外觀要用眼睛看 |
| 92 | 後、左、右完整牆高，前面矮牆／前檯收邊；四邊不能露空背景 | 要用眼睛看 | 3D 店面視覺（W47 等） |
| 93 | 盆栽不要太多；空檯面留給玩家；盤子起初位置、洗好盤子放哪裡；不要用盆栽占掉 | 部分做到 | 空檯面、盤架／水槽路線有檢查（`docs/levels/tools/audit.py`、`tests/unit/audit.test.ts:101-111`）；**缺**：盆栽和裝飾擺法的視覺驗收要用眼睛看 |
| 94 | 看起來是檯面的格子就一定能放（`=`）；不能用（`#`）不准畫成檯面；盆栽只放牆上／窗台／牆角／門邊 | 部分做到 | 地圖側：`=` 走得到（`docs/levels/tools/audit.py:32-45`、`tests/unit/audit.test.ts:101-111`）、用不到的檯面要求改 `#`（`docs/levels/tools/levels.py:398-404`）；**缺**：`#` 不被畫成檯面、盆栽位置等模型視覺要用眼睛看 |
| 95 | 每張地圖標出乾淨盤子起始位置、髒盤到水槽路線、洗好盤子放哪裡；備料／裝盤／水槽旁各留空檯面 | 有做到 | 地圖符號 `D`／`W` 與 `=` 檢查：`tests/unit/audit.test.ts:101-111`（每個 `=`、`D`、`W` 走得到、需洗盤關有水槽與盤架、洗好落點數正確）；工具 `docs/levels/tools/audit.py`；空檯面數由模擬／工具算 |

### 門口、座位、桌椅

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 98 | 要有真的門：客人來門會打開、有聲音、客人嘰嘰喳喳、走進來入座，不能直接從座位長出來 | 有做到 | 入座前走路與 guest 事件：`tests/unit/w5-entrance.test.ts:111-145`；門動畫 `src/client/play/scene/play-view.ts:416-417,558-566`；事件→音效 `src/client/play/scene/director.ts:408-412`；`src/shared/sim/game.ts:1440-1453,1503-1510`；註：自訂店面門模型只有樣張，其他店面 W47 |
| 99 | 座位要散開、泡泡不能互相擠、桌子不要貼最外側 | 有做到 | 座位不貼相鄰／靠牆比例：`docs/levels/tools/levels.py:443-444`；泡泡全坐滿不重疊：`tests/unit/play/bubbles.test.ts:130-180`；30 關檢查 `tests/unit/w5-check.test.ts:80-91` |
| 100 | 客人座位和動線安排好、不能容易卡住或太擠、不能只有一條路；可加一排 | 部分做到 | 兩條路自動檢查 `docs/levels/tools/levels.py:341-397`、`tests/unit/w5-check.test.ts:93-110`；**缺**：`WAIT_SHOP = {'4-1'}` 暫時跳過兩條路檢查（`levels.py:341-342`），等新店面／W47；真手機動線未實測 |
| 101 | 門口到座位、廚房到餐桌、兩區之間至少兩條路（門格、椅子旁最後一格除外）；先重排，不行才加排；地圖工具自動查 | 部分做到 | 自動檢查與測試有（`docs/levels/tools/levels.py:341-397`、`tests/unit/w5-check.test.ts:93-110`）；**缺**：4-1 例外 `WAIT_SHOP`（同上） |
| 102 | 客人和玩家角色區別、不能用主角造型；先全部統一造型、做幾款讓宇選 | 要用眼睛看 | 角色造型；目前豆豆人已用於 4-1，其他關換豆豆人排 W41（協作板） |
| 103 | 客人太小，大小要和玩家角色差不多 | 要用眼睛看 | 3D 比例（W29 已調約 90%，實際畫面要看） |
| 104 | 先做四款樣張：小鎮居民、豆豆人、木偶人、小動物；不戴食物頭套／廚師帽／圍裙，顏色低調、面數低 | 要用眼睛看 | 造型；已選豆豆人（W29、W41） |
| 105 | 客人選豆豆人，但不喜歡灰綠色，要多個顏色，新顏色等宇看 | 要用眼睛看 | 配色；現有豆豆人顏色在 `src/client/play/scene/theme-model.ts:388`、`src/client/play/model/guests.ts` |
| 106 | 客人先用豆豆人、不同顏色、眼睛改可愛 | 要用眼睛看 | 造型；後續第 107 行取代眼睛修改 |
| 107 | 看過新眼睛後維持原本小黑眼睛（`f0d2077`），六種顏色保留 | 要用眼睛看 | 造型／配色；眼睛實作見 `src/client/play/scene/face-lines.ts` |
| 108 | TODO 以後再做更完整客人造型，參考六張圖（`ref/character-refs` refs/character/26–31） | 沒看到 | 明確 TODO，尚未實作；參考在 PR #18 分支（不合併） |
| 109 | 做 TODO 時只學顏色、質感、臉、配件，不照抄 | 沒看到 | 尚未開始（同 108） |
| 110 | 客人桌子很醜，要做幾種不同主題的桌子，有大有小 | 要用眼睛看 | 3D 桌子模型與主題；桌型資料已有（`src/shared/levels/types.ts` `TableKind`、`docs/levels/drafts/SEATING.md`） |
| 111 | 桌子加椅子不只佔一格，空間要算進去 | 有做到 | `TableDef.size`／`at`、地圖 `h`/`t` 與 `parseLevel` 綁定（`src/shared/levels/parse.ts:101-145`、`docs/levels/drafts/SEATING.md`）；30 關檢查 `tests/unit/w5-check.test.ts:80-91`；註：40 張桌的佔格與座位資料見 DS5 `docs/levels/drafts/TABLE_LOAD.md` |
| 112 | 大桌一桌不只 4 位，6 位一定有；整桌一起進來、一位一位點餐，3★ 要分得出來 | 有做到 | 大桌資料與規則 `src/shared/sim/game.ts:1503-1583`（`stepParty`）、`docs/levels/data/4-6.json`、`1-5/1-6/5-6` 等；`tests/unit/party.test.ts`、`tests/unit/party-edge.test.ts` |
| 113 | 大桌一起到只放最後面；先 4 位、最後一關 6 位、不做 7/8；一起進門坐下、各自「!」點餐結帳、先預告、菜色少、後面耐心長、1/2 人少來；星線重算 | 有做到 | `src/shared/sim/game.ts:1510`（`stepParty`）、`docs/levels/data/` 的 `party` 定義；`tests/unit/party.test.ts`、`tests/unit/party-edge.test.ts`（含 party 邊界）；星線由 `docs/levels/tools/levels.py` 產生 |
| 114 | 座位之間至少空一格；所有泡泡同時出現不能重疊，也不能蓋放盤子位置 | 有做到 | 相鄰椅子檢查 `docs/levels/tools/levels.py:443`；全關坐滿泡泡不重疊／不蓋放菜格：`tests/unit/play/bubbles.test.ts:130-180`、`tests/unit/w5-check.test.ts:152,204` |

## §5 美術

> 這一節大多是 3D 造型、配色與視覺驗收，依指示只列「要用眼睛看」（除載入大小是可程式檢查）。

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 118 | 可愛、夢幻、配色中性、不很粉、男女適合、自己的配色 | 要用眼睛看 | 造型與配色 |
| 119 | 方向奶油、暖木、淺灰綠、霧藍，粉色少量點綴；確切配色等宇看新模型決定 | 要用眼睛看 | 配色【未定】；目前變數在 `src/client/play/theme.css`、`docs/design/UI_V2_SPEC.md:65,73-75` |
| 120 | 邊緣和接合處不能有縫、突起、穿模 | 要用眼睛看 | 3D 模型檢查 |
| 121 | 做好先給宇看，看過才放進遊戲 | 要用眼睛看 | 3D 驗收流程 |
| 124 | 3D 盲盒公仔風 Q 版小廚師 | 要用眼睛看 | 角色造型 |
| 125 | 目前模型只有 60 分，照參考圖重新設計更可愛 | 要用眼睛看 | 角色造型（`ref/character-refs`） |
| 126 | 做角色前一定要真的打開參考圖，不能只看文字 | 要用眼睛看 | 3D 流程／參考圖在 PR #18 分支 |
| 127 | 最有用的三張參考圖 02、01、07 | 要用眼睛看 | 造型參考 |
| 128 | 眼睛照參考圖可；不要正圓、不過度萌，每個角色有變化 | 要用眼睛看 | 造型；`src/client/play/scene/face-lines.ts` 有程式補線，仍待模型 |
| 129 | 第二批眼睛 13–24 可參考 | 要用眼睛看 | 造型參考 |
| 130 | 07 的眼睛和頭髮；其他角色頭髮也可參考；荷包蛋頭髮照 02:37 | 要用眼睛看 | 造型 |
| 131 | 臉型和頭髮照參考圖水準；腮紅下不能突起 | 要用眼睛看 | 造型 |
| 132 | 荷包蛋男生、頭髮用先前版本（6a789d8 厚）、不要旁分和鴨尾 | 要用眼睛看 | 造型 |
| 133 | 荷包蛋男生，眼線不要紅色，改和頭髮同色深咖啡 | 要用眼睛看 | 造型／配色 |
| 134 | 冰淇淋維持女生只換頭飾；臉眼頭髮衣服不動；新頭飾宇說可以 | 要用眼睛看 | 造型 |
| 135 | 頭上東西代替廚師帽，每個角色一頂；傳統帽留少數 | 要用眼睛看 | 造型 |
| 136 | 手上不要拿東西 | 要用眼睛看 | 造型 |
| 137 | 角色要更多、要有男生；新增加舊的也要修 | 要用眼睛看 | 造型；`docs/art/ASSEMBLY_4-1.md` 等模型紀錄 |
| 138 | 喜歡香菇、番茄；想法荷包蛋、冰淇淋、畫家帽、頭上長草 | 要用眼睛看 | 造型 |
| 139 | 可參考現有 IP，但不能明顯照抄或一模一樣 | 要用眼睛看 | 造型 |
| 140 | 共 14 位，保留 8 加 6 位（辣椒、飯糰、炸蝦、酪梨、玉米、珍奶）；先做荷包蛋頭 | 要用眼睛看 | 模型／造型 |
| 141 | 開局前可以自訂角色 | 有做到 | `src/client/play/ui/look.tsx:38-78`（造型編輯器：臉／髮／帽／色）、`ui/app.tsx:70`（`LookEditor`）、`ui/home.tsx:80`、`ui/lobby.tsx:249`；平台儲存 `src/client/platform/web.ts:243-245` |
| 144 | 設備畫得真實、明顯；飲料機一看就是飲料機、可樂明顯紅色標誌 | 要用眼睛看 | 3D 設備與配色 |
| 145 | 第一次載入不超過 5 MB | 有做到 | 建置大小檢查（`scripts/check-size.mjs`）；本次 `npm run check` build 輸出 3161.5 KB / 上限 5120.0 KB（最壞情況首次載入） |
| 146 | 紅底白圖案自己畫，不用可口可樂商標／字體／波浪緞帶；縮到實際大小不看文字也認得 | 要用眼睛看 | 造型／配色；模型需求見 `docs/art/FOOD_MODELS_NEEDED.md:48-53`（可樂杯） |
| 147 | 盆栽等粗糙擺飾重做更精細；食材一起做精細 | 要用眼睛看 | 3D 模型 |
| 148 | 滷肉飯、番茄湯、炒青菜和碗都要重做 | 要用眼睛看 | 3D 模型；缺的模型清單見 `docs/art/FOOD_MODELS_NEEDED.md` |
| 149 | 新版廚房 27 件宇看過說「還可以」還沒放進遊戲；植物、罐子、布袋稜角再修 | 要用眼睛看 | 模型造型；接入遊戲排 W47（輕量版廚房設備）；目前 `assets/glb/kitchen/kitchen-kit.glb` 已存在但後期店未全接 |

## §6 介面

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 152 | 原作介面版面是基準再改良；介面由 Claude 做 | 要用眼睛看 | 視覺與版面；分工見 `REQUIREMENTS.md:186-191`；現有版面規格 `docs/design/UI_V2_SPEC.md` |
| 153 | 下方食譜欄顯示成品與做法步驟；食物圖示用我們自己的模型拍 | 部分做到 | 食譜欄：`src/client/play/ui/recipe-bar.tsx:66`、`ui/kitchen.tsx:55,184`、`ui/parts.tsx:89`；圖片由 `stage.photo` 拍自己的模型（`docs/design/UI_V2_SPEC.md:67`）；**缺**：後期食物模型還有不少是圓球／示意（`docs/art/FOOD_MODELS_NEEDED.md:1-6`），新食物接入在 #62 |
| 154 | 做介面前看 PR #5 原作截圖；PR #5 不合併、保留分支 | 有做到 | PR #5 保留不合併（`docs/AI_BOARD.md` 文件保留）；介面規格與樣張在 `docs/design/UI_V2_SPEC.md:1-4`；流程對照見 `docs/design/REFERENCE_VIDEO.md` |
| 155 | 選關有每個場地的簡單縮圖加文字，和原作一樣 | 有做到 | `src/client/play/ui/lobby.tsx:30,105-177,321-339`（場地招牌、關卡縮圖 `scenePic`、難度／時間／blurb）；`src/client/play/model/hud.ts:441-458`；圖片 `src/client/play/model/pictures.ts:49,65` |
| 156 | 風格要更成熟，和建模一致 | 要用眼睛看 | 視覺／配色 |
| 157 | 大廳、選關、結算、食譜欄版面已同意放進遊戲；配色等新模型未定 | 要用眼睛看 | 版面已在 `ui/lobby.tsx`、`ui/result.tsx`、`ui/recipe-bar.tsx`；配色【未定】見 `docs/design/UI_V2_SPEC.md:4,73-75` |
| 158 | 規格在介面分支 `docs/design/UI_V2_SPEC.md`（PR #15） | 有做到 | `docs/design/UI_V2_SPEC.md` 存在，PR #15 已合併（協作板完成清單） |
| 161 | 盤子大小都要確認：客人桌子不大，上桌怎麼放才合理、很多盤子擠不擠得下是重點；桌上布局可和廚房不同，照桌子適配 | 部分做到 | 目前手上有固定盤子位置與大小（`src/client/play/model/seats.ts:63`、`src/client/play/scene/play-view.ts:654-668`），兩道菜時固定 0.14 位移／0.72 縮放，未依桌子與座位方向算；**缺**：W42 新算法（`model/plates.ts`、`tests/unit/play/plates.test.ts`）與 W45 接畫面 |
| 162 | 客人吃完盤子變髒，玩家知道要洗，也要有提醒 | 部分做到 | 髒盤數 `wire.d` 已有渲染（`src/client/play/scene/play-view.ts:623-628`），但目前用 `dirtyShape` 示意，無桌上狀態切換與提醒圖示；**缺**：W43（吃完變髒盤視覺）與 W44（該收去洗圖示／提示音） |
| 163 | 髒盤模型已在 `foods-lite.glb` 的 `ware_plates_dirty`（三個疊一起），只要把狀態切換接到畫面 | 部分做到 | 模型資源存在：`assets/glb/ingredients/foods.json:325`；畫面仍用 `src/client/play/scene/food.ts:426` 的 `dirtyShape`（`play-view.ts:626`）；**缺**：W43 接上 `ware_plates_dirty` |
| 164 | 廚房盤子維持清楚大小；上桌照每種桌子另外設定；每位客人固定位置、多道菜排在自己的範圍 | 部分做到 | 廚房大小已有（`src/client/play/scene/theme-model.ts:403-404` 等）；桌上的盤子目前所有桌子同一套 0.14 位移／0.72 縮放（`play-view.ts:654-668`）；**缺**：W42 每桌／每座位擺法、W45 接畫面 |
| 165 | 每種桌子坐滿、每位最多菜數時，盤子不重疊、不超出桌邊、不被泡泡蓋住、手機最小仍看得清；自動測試；放不下先調排法再換大桌子，不能縮菜 | 沒看到 | 目前沒有 `plates.ts` 或盤子不重疊／不超出桌邊的自動測試（`tests/unit/play/` 只有泡泡避開放菜格，見 `bubbles.test.ts:175`）；**缺**：W42 加 30 關測試、W45 接畫面與尺寸驗收 |
| 166 | 在吃、吃完、收走三狀態看得出差別；髒盤上方有「該收去洗」小圖示；剛變髒響一次輕提示音；圖示不蓋別人泡泡 | 部分做到 | 有客人 eating 動畫（`src/client/play/scene/play-view.ts:539,547`）與髒盤基本顯示（`play-view.ts:623-628`）；**缺**：W43 三狀態區分與換模型（吃掉縮食物、吃完變髒盤、收走留小費）、W44 提醒圖示與提示音、避讓測試 |

## §7 聲音

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 169 | 客人進門要有門聲和講話聲 | 有做到 | 入門事件 `tests/unit/w5-entrance.test.ts:111-145`；事件接音效 `src/client/play/scene/director.ts:408-412`；音效定義 `src/client/audio/sfx.ts`（door／chatter）、`src/client/audio/gate.ts:61-77` 去重；`tests/unit/audio/audio.test.ts:14,99-126` |
| 170 | 音效全部都要處理 | 部分做到 | `SFX_NAMES` 52 個＋環境聲／音樂，W17a／W17b 已補齊接線（`docs/design/SOUND_LIST.md:4,10-18,112-115`）；**缺**：還沒有人仔細聽過、原作音效對照未完成（`SOUND_LIST.md:5,115-118`） |
| 171 | 先對照 FB 版盤點每個事件有沒有聲音、補缺的、再做試聽頁；現有音效還沒有人仔細聽過 | 部分做到 | 盤點清單 `docs/design/SOUND_LIST.md`、試聽頁 `mockups/sounds/`（W15、W16）；**缺**：原作音樂／音效對照需可播影片的人手動聽（`SOUND_LIST.md:5,120-129`），目前尚無人試聽 |
| 172 | 背景音樂預設關；音效和音樂分開調；不使用麥克風、不能打斷通話；重要聲音有畫面提示 | 部分做到 | 預設音樂 0／音效 0.6：`src/client/audio/index.ts:54-55`；分開音量 UI：`src/client/play/ui/sound.tsx:35-36`；在 `src/` 搜尋無 `getUserMedia`／麥克風；**缺**：真手機 Messenger 通話中驗證、部分提示仍是舊清單待補（`SOUND_LIST.md:28-30` 把門／邊緣提示列為還沒；邊緣提示碼已在 `overlay.ts:214,725-780`）與試聽 |

## §8 分工和規則

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 175 | 各 AI 直接在專案用協作板和 PR 留言溝通，宇不當傳話人 | 有做到 | 協作板 `docs/AI_BOARD.md`、交接規則 `docs/AI_COLLAB.md`（在 `claude/multi-ai-handoff` 分支）；PR #6 有 DeepSeek 認領／交件留言（本 PR 也照此做） |
| 176 | 交接要寫清楚做到哪、沒做到哪、方向細節 | 有做到 | `docs/AI_COLLAB.md` 第 5 節交接單（handoff 分支）；#56／#63／#64 的 PR 說明均附交接單 |
| 177 | DeepSeek 也可以幫忙試小任務、審查、實作；先試小的由 Claude 審 | 有做到 | 協作板 DeepSeek 工作 DS1～DS8；已交 #56（DS1／DS2）、#63（DS3）、#64（DS5）與 DS4 留言；#56 已合併、#63 待審（協作板狀態） |
| 178 | 宇講過的重點都要寫成 MD 記下，讓每個 AI 對齊 | 有做到 | `docs/REQUIREMENTS.md` 最後更新 12:27（handoff 分支）；本核對以其為準 |
| 179 | Antigravity 能做的先交它；Claude 負責審查；3D 建模只由 Claude Code | 有做到 | `REQUIREMENTS.md:186-191` 分工表；`AI_BOARD.md` 的 Antigravity／Claude 清單（W42…） |
| 180 | DeepSeek 也可以幫忙，但分配前要先評估它的能力（宇 12:27） | 部分做到 | 目前協作板只排 DeepSeek 小範圍審查／測試／文件與不需改遊戲規則程式的工作（`AI_BOARD.md` DS1～DS8）；**缺**：沒有獨立的「能力評估」紀錄，判斷應是 Claude 依每次 PR 審查調整（推測） |
| 181 | DeepSeek 做審查、補測試、核對文件，每件由 Claude 審；遊戲規則程式先不交給它 | 有做到 | #56（審查＋測試）、#63（測試）、#64（資料文件）、本 PR（需求核對）；DeepSeek PR 都沒有改 `src/`（協作板狀態與 PR 檔案清單） |
| 182 | 優先順序、進度和難度由 Claude 定 | 有做到 | `AI_BOARD.md` 排程與 `REQUIREMENTS.md:186-191`；DS1→DS8 順序由 Claude 排 |
| 183 | 各領域先找權威 skill 來用，裝之前檢查安全 | 有做到 | `.claude/skills/README.md:1-47` 列出官方／原作者來源、commit、授權（MIT／Apache-2.0 等）；未見未列來源的 skill |
| 184 | 帳號、付費、部署、合併進 main 只有宇能決定 | 有做到 | `docs/AI_COLLAB.md`（「不能碰」清單，handoff 分支）、`REQUIREMENTS.md:184,186-191`；本專案未部署、未動 `main` |

## §9 尚未決定（不算做到／沒做到）

- 行 197：關卡一開始全部開放或一關一關解鎖（目前先做解鎖；`src/shared/levels/index.ts:30-38` `isUnlocked`，但最終決定未定）。
- 行 198：配色最後版本（等新模型）。
- 行 199：專案授權方式（尚未加 LICENSE；`README.md:12`）。
- 行 200：第一次找朋友試玩的時間。
- 行 201：Discord 版本（不在第一版，等宇確認朋友是否在用）。

## §10 已作廢說法、§11 維護規則

- §10（行 203–214）：是已廢止舊說法對照表，本次不當成新需求；相關現況已在上面各條核對（例如兩畫面、只有結帳指名、只用 ID、經典 12 關在前）。
- §11（行 216–219）：維護方式；這份核對只在 PR #6 留言／新增文件，沒有修改 `REQUIREMENTS.md` 或 `src/`。

## 本次找到的重點（摘要）

1. **行 60（同店後關不能比前關小）**：`SHOPS.md` 定義可用格數，實算 5-1=85、5-2=75、5-3=84（皆 13×8），5-2／5-3 比 5-1 小；4-3→4-4 總格數 13×9→13×8 但可用 92→93。請 Claude 決定是否要調整地圖或放寬定義。
2. **行 29（之後可能 6 人、人數不要寫死）**：`ROOM.maxPlayers` 可讀設定，但 `parse.ts:146` 與 `levels.py:519` 要求剛好 4 個出生點，各關資料與 `byNumber` 也只列 1–4；日後到 6 人要改資料／驗證／星線。
3. **行 41（白圈新手提示）**：在 `src/` 找不到實作；目前只有教學關計時與教練文字。
4. **行 153、161–166（盤子／後期食物）**：W42、W43、W44、W45 尚在協作板後續；目前盤子用固定 0.14／0.72、髒盤用 `dirtyShape`，沒有每桌擺法與不重疊測試。
5. **行 67–75、93–94、100–101、149、153、166、170–172**：多為 W47、W41、W40、W37、#62 等已排程或需視覺／真手機驗收的項目；程式的部分見各行依據。
6. 本次 `npm run check`：58 個測試檔、1417 則全過；沒有改 `src/`。
