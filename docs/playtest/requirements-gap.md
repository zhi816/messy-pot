# REQUIREMENTS.md 逐條核對（DS19 更新）

> 核對對象：`claude/multi-ai-handoff` 的 `claude/multi-ai-handoff:docs/REQUIREMENTS.md`，最後更新 **2026-12-25 21:46**（下列行號都以該版本為準；含 21:20／21:41／21:43 新增條文）。程式對照 `mac/browser-test` 最新 **203a6c4**（#78–#85 已合併）。
> DS19 重看全部舊列；協作板標「通過，等合併」的 PR **不算做到**，寫「在 PR #幾 等合併」；#78–#85 已合併後重查狀態與行號。
> 每條只給一種結果：**有做到（附檔案:行號）**、**部分做到（缺什麼）**、**沒看到**、**要用眼睛看**（3D 造型、配色、整體視覺與主觀體驗）。
> §9 是尚未決定、§10 是作廢說法、§11 維護規則；§11 新增的 ISSUES／RELEASES／部署 skill／版本號與「開局與來客時機」也列入本表。

## 上線試玩前最該補的（最多五條，只列事實與證據）

| # | 項目 | 事實／缺什麼 | 證據 |
|---:|---|---|---|
| 1 | iPhone 首次實機回報與 ISSUES 待修（行 176–182、172–173） | 最新 `mac/browser-test` `203a6c4` 尚未包含 PR #87（Claude）的 iPhone 修正；ISSUES 2/3/4/5/6/8/17 仍待修／修正中，PR #87 開啟未合併：首頁沒有版本號、ID 後名稱欄仍小廚師、鍵盤／提示／加入主畫面／表情氣泡仍未修。 | `docs/ISSUES.md:12-27,47-84,126-132`；`src/client/play/ui/home.tsx:28-45,107`、`src/client/play/screen.ts:48-52`、`src/client/play/styles.css:2342-2367`、`src/client/play/scene/overlay.ts:819-876`、`play.html:14`、`package.json:3`；PR #87（未合併） |
| 2 | 開局與來客新規則（行 257–259、ISSUES 12–14） | 最新程式仍有今日菜單自動開始計時（`readBy`／`loadBy`、`秒後自動開始`）；沒有全員按「看好了」規則、沒有備料時間／每關來客安排欄位；今日菜單步驟過多仍會溢出卡片。DS20／DS21／DS22 尚未交，PR #87 未合併。 | `src/client/play/store.ts:32,66-67,113-127`、`src/client/play/ui/intro.tsx:113-114,180-181`、`src/shared/levels/data.ts:47-91`、`src/shared/sim/game.ts:1171-1172`；`docs/ISSUES.md:22-24,99-116` |
| 3 | 髒盤提醒「該收去洗」小圖示與提示音（行 186、190、ISSUES 9–10） | W43 #70／W49 #84 髒盤視覺已合併；W44 的「該收去洗」圖示與提示音尚未交件（`model/clear.ts` 不存在、audio 無 dirty cue）；表情講話聲與不同角色聲音也仍待修（ISSUES 9/10）。 | `src/client/play/scene/play-view.ts:737-758`、`src/client/play/scene/food.ts:447-452`、`src/client/audio/sfx.ts:225`、`src/client/audio/voices.ts:5-15,46`；`docs/ISSUES.md:19-20,89-94` |
| 4 | 5-6 店面與 19 間缺店面（行 61、93–94、ISSUES 15） | 最新 `mac/browser-test` 只有 7 關在 `SHOP_LEVELS`（4-1＋#78 六間）；5-6 店面檔案不在分支，W60 重做在 PR #80 等合併（不算做到）；30 關仍缺 19 間（W54／W55／W56 等未交），4-2/4-3/5-1/5-2 也未接。 | `src/client/play/model/view.ts:133`；`assets/glb/shops` 無 5-6 檔；`docs/ISSUES.md:25,119-122`；PR #80；`claude/multi-ai-handoff:docs/REQUIREMENTS.md` 行 61 |
| 5 | 聲音新要求（行 195–198、ISSUES 9–11） | 最新遊戲仍只有 KITCHEN／LOBBY 2 首合成曲（非每家店一首）；PR #88 有 11 首原創曲但暫停、尚未接進遊戲；不同角色不同聲音沒有實作；表情音效是單一 tone、不是講話聲；試聽／成熟度未有人確認。 | `src/client/audio/song.ts:40,163`、`src/client/audio/sfx.ts:225`、`src/client/audio/voices.ts:5-15,46`、`docs/ISSUES.md:19-21,89-98`；PR #88（未接遊戲）；`docs/HANDOFF.md:129-132` |

## §1 最重要的十件事

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 14 | FB 原作是最低標準，只能更好 | 要用眼睛看 | 整體比較與操作體驗；自動測試只能驗個別規則，無法取代對原作試玩比較 |
| 15 | 操作已定案：點擊操作 | 有做到 | 點擊目標走過去：`src/client/play/scene/director.ts:224-237`、`src/client/play/model/hints.ts`；`tests/unit/motion.test.ts`、`tests/unit/path.test.ts` |
| 16 | 3D 建模 Antigravity 也能做已定案店面／道具／餐點；角色仍 Claude Code，Grok／DeepSeek 不做 | 有做到 | `claude/multi-ai-handoff:docs/REQUIREMENTS.md:16` 與 `:214-220` 分工表；`claude/multi-ai-handoff:docs/AI_BOARD.md` 第一節「2026-12-25 17:45」與 Antigravity W47／W50 派工；DeepSeek 本輪只做文件／審查，未改模型 |
| 17 | 角色最重要，照參考圖水準做，做好先給宇看 | 要用眼睛看 | 3D 造型與驗收；參考圖在 `ref/character-refs`（PR #18，不合併） |
| 18 | 介面、角色、廚房、食材同一套風格 | 要用眼睛看 | 整體視覺一致性 |
| 19 | 手機橫向版面最重要 | 部分做到 | 有 667×375、852×393、667×325 版面與泡泡測試（`tests/unit/play/bubbles.test.ts:135-137`、`docs/design/UI_V2_SPEC.md:63-64`）；W34 真 Chrome 23 關 667×375 報告已合併（#81）；**缺**：真手機 Safari／Messenger 內建仍未測（`docs/HANDOFF.md:129-132`） |
| 20 | 商業級品質，不能幼稚、廉價、粗糙 | 要用眼睛看 | 主觀視覺與整體完成度 |
| 21 | 場景像真的店家，設備一眼認得出 | 要用眼睛看 | 3D 模型與店內配置；W47 #78 已合併六間店面與 kitchen-kit-lite／tables-lite；W50／W60 的 5-6 在 PR #80 等合併（不算做到）；W57 等 W47／W50；W55／W56 尚未交；外觀要用眼睛看 |
| 22 | 弱網路、斷線重連一定要穩 | 部分做到 | 有斷線續玩、重連、弱網模擬測試（`tests/unit/net/weak.test.ts`、`tests/unit/net/weak-gaps.test.ts`、`tests/server/weak-network.test.ts`，本次全過）；W39 新地圖弱網複測 22/22 已合併（#83）；W35 連玩六關已合併（#82，記憶體未過 20% 門檻、後續修正）；**缺**：真手機／Messenger 通話情境未測（`docs/HANDOFF.md:129-132`） |
| 23 | 只用 Cloudflare 免費方案，不花錢 | 部分做到 | Workers＋D1＋Durable Object 架構與本機額度估算在 `docs/HANDOFF.md:23-78`、`docs/playtest/free-plan.md`；W36 免費額度測試已合併（#73）；**缺**：實際帳單／免費額度驗證（`docs/HANDOFF.md:78,134`） |

## §2 遊戲定位

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 26 | 原創多人料理網頁遊戲，中文名「一鍋亂」；名稱、角色、關卡、美術自己做 | 有做到 | `README.md:1`、`src/client/play/ui/home.tsx:81`；`docs/decisions/0004-original-ip-only.md`；關卡與菜單資料為原創（`docs/levels/data/`、`tests/unit/classic.test.ts`） |
| 27 | 不上架 FB | 有做到 | 平台只有網頁介面（`src/client/platform/web.ts:1-30`）；沒有 FB SDK／登入；只有 Messenger 邀請連結（`src/client/platform/invite.ts:33-35`）；`docs/decisions/0004-original-ip-only.md` |
| 28 | 邀請要最簡單：點連結直接進房；也可輸入 4 碼房號 | 有做到 | 連結 `/r/<code>`：`src/client/platform/invite.ts:35,71`；網址房號：`src/client/net/seat-store.ts:32-35`；4 碼：`src/shared/config.ts:67`；首頁輸入：`src/client/play/ui/home.tsx:92-165`；`tests/unit/platform/invite.test.ts:62-71` |
| 29 | v1 最多 4 人，之後可能到 6 人，人數不要寫死 | 部分做到 | `ROOM.maxPlayers` 讀 `scoring.maxPlayers`（`src/shared/config.ts:64-67`、`docs/design/scoring.v1.json:4`），但**寫死 4**：出生點必須剛好 4 個（`src/shared/levels/parse.ts:145-147`、`docs/levels/tools/levels.py:518-519`），各關資料 4 個 `spawns`；`byNumber` 資料只列 1–4（`src/shared/sim/rules.ts:71-75`） |
| 30 | 登入只用一個 ID 輸入框，沒有密碼，不用 FB；建立新 ID 前先確認 | 有做到 | 單一輸入框與「還沒有人用過，要建立新的嗎？」／「這是你嗎？」：`src/client/play/ui/login.tsx:14,60-75,83-120`；`tests/server/login.test.ts:29-110`；`docs/HANDOFF.md:99` |
| 31 | ID 1–12 字，中文或英文、不能空白與表情符號、大小寫視為相同 | 有做到 | `src/shared/login.ts:5-17`（1–12、NFKC、只收中文／英數、`loginKey` 小寫）；`tests/server/login.test.ts:29-70`；註：DS3 在邊界字元（NFKC／ZWJ 等）抓到的小問題轉 W46 |
| 32 | 紀錄屬於個人，不分單人多人；只有更好才更新；先比星數再比分數 | 有做到 | 伺服器 `src/server/db/records.ts:7-13`；前端合併 `src/client/platform/records.ts:25-37`；單人與多人共用個人紀錄：`tests/unit/platform/web.test.ts:217-237`、`tests/server/login.test.ts:117-145` |

## §3 玩法（操作、點餐、難度）

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 36 | 點哪裡就走哪裡，角色要真的走路 | 有做到 | `src/client/play/scene/director.ts:224-237`、`src/shared/levels/guest-path.ts`；`tests/unit/motion.test.ts`、`tests/unit/path.test.ts` |
| 37 | 一關結束後回到選關，再選下一關 | 有做到 | 結算有「回選關／再來一次」：`src/client/play/ui/result.tsx:144-156`；房主回大廳選下一關：`src/server/room.ts:495-496`、`src/client/net/session.ts:288-305` |
| 38 | 有人斷線時其他人繼續玩，斷線的人回來可以接著玩 | 有做到 | `src/shared/sim/game.ts:1385,1395-1400`（`shorthanded`／`stepShorthanded`）、`src/shared/sim/rules.ts:85-90`；`tests/unit/net/weak.test.ts`、`tests/server/weak-network.test.ts` |
| 39 | 關卡進行中才來的朋友，等下一關再加入 | 有做到 | `docs/decisions/0040-midgame-join-waits.md:1-19`；`tests/server/play.test.ts:230-246`（這一關結束後等待中的玩家下一關上場）；`src/client/play/ui/lobby.tsx`、`docs/design/UI_V2_SPEC.md:18` |
| 40 | 開啟、選關、大廳、開始、結算流程與步驟順序商業級水準 | 要用眼睛看 | 流程畫面與體驗；畫面流程已列在 `docs/design/UI_V2_SPEC.md:6-16` |
| 41 | 白圈只能當新手提示，只在第一次玩的第 1 關出現，優先度低 | 沒看到 | 在 `src/` 搜尋不到白圈／亮圈提示的實作與測試；目前新手相關只有教學文字（`src/client/play/model/hud.ts:180-190`）與教學關計時（`src/shared/sim/game.ts:303`） |
| 44 | 客人點餐泡泡顯示在頭上，一定要有 | 有做到 | `src/client/play/model/hud.ts:231-272`、`src/client/play/scene/overlay.ts:202-232`；泡泡位置／不重疊測試 `tests/unit/play/bubbles.test.ts:44-128` |
| 45 | 點餐時不指名任何人，只有結帳才指名；結帳前泡泡不能有指名標記 | 有做到 | `docs/design/UI_V2_SPEC.md:35-36`；點餐／等菜泡泡只有菜色與耐心（`src/client/play/model/hud.ts:231-272`）；指名只出現在結帳 `pay` 泡泡（`src/client/play/scene/overlay.ts:466-473,508-534`） |
| 46 | 只有被指名的人能收；拖太久錢變少、桌子被佔；每家第 4 關起、單人不出現、斷線改指名別人 | 有做到 | `src/shared/sim/game.ts:647-690`（`ring` `:652`／`callsNext` `:673`）；數值 `docs/design/scoring.v1.json:40-42`；指名與換人測試 `tests/unit/play/hud.test.ts:69,165`、`tests/unit/classic-buffet.test.ts:768`、`tests/unit/w5-entrance.test.ts:333-380` |
| 49 | 不要太難但有挑戰；1、2、3 星明顯分開；2★ 不難拿，3★ 比 2★ 難但不輕鬆 | 部分做到 | 有模擬星線與難度資料（`docs/design/scoring.v1.json:14-34`、`docs/playtest/star-difficulty.md`）；**缺**：真人試玩回饋（`docs/HANDOFF.md:115,129-132`；W40 尚待） |
| 50 | 1、2、3、4 人分數標準分開算 | 有做到 | `src/shared/sim/rules.ts:69-75`（`byNumber` 的 `starRatio`／`power` 等依人數）；各關星線與模擬資料 `docs/levels/data/`、`docs/levels/README.md:55` |
| 51 | 計分、時間、難度以原作為基準，再參考其他遊戲與玩家回饋 | 部分做到 | 有基準研究與計分說明（`docs/design/BENCHMARK.md`、`docs/design/COMPARISON.md`、`docs/design/scoring.v1.json`）；**缺**：真人玩家回饋（`docs/HANDOFF.md:115,129-132`、`docs/playtest/2026-12-23.md` 僅機器人／本機試玩） |
| 52 | 2★約 3★的 50–66%，1★最多 1/3；改過的關卡重新模擬 | 有做到 | 比例定義 `docs/design/scoring.v1.json:20-23`；模擬工具 `docs/design/sim/score_sim.py`／`docs/levels/tools/levels.py`；30 關通過 `tests/unit/w5-check.test.ts:81-92`；星線資料在 `docs/levels/data/` |
| 53 | 切菜 3 秒、煮好 14 秒燒焦每關都有；燒焦再 10 秒著火第 4 關起 | 有做到 | `src/shared/sim/rules.ts:31-41`、`docs/design/scoring.v1.json:63`；著火旗標在 15 個第 4–6 關（`docs/levels/data/`、`tests/unit/levels.test.ts` 資料檢查）；規則測試 `tests/unit/rules.test.ts` |

## §4 關卡和場地 — 先上線測試

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 57 | 想趕快上線；沒做完的地圖先鎖；伺服器要先處理 | 有做到 | `docs/HANDOFF.md:24`：第一次部署 2026-12-25 完成；`docs/RELEASES.md:15-20` 記錄 0.1.1 於 21:07 上線（`09d65be`）、0.1.0（`4e2fe5d`）；`wrangler.jsonc:23` 正式 D1；協作板「遊戲已經上線」 |
| 58 | 測試版先開 23 關可直接選；7 關鎖住顯示「即將開放」 | 有做到 | `src/shared/levels/release.ts:16-24`（`openAll: true`、`soon` 7 關）；`src/shared/levels/index.ts:45-46`；`tests/unit/levels.test.ts:33-41`、`tests/server/release.test.ts:14-42`；`docs/decisions/0048-test-build-locks.md` |
| 59 | iPhone 玩過第一個上線版覺得順；地圖／建模還沒好的先鎖 | 有做到 | 鎖關名單與伺服器拒絕見 `src/shared/levels/release.ts:16-24`、`tests/server/release.test.ts:25-42`；iPhone 體驗是使用者回報，未由程式量測（`docs/HANDOFF.md:129-132` 真手機清單） |
| 60 | 檢查沒過時先修好再部署，不要跳過檢查先上線 | 有做到 | `.claude/skills/deploy-messy-pot/SKILL.md:15-16,48`（不跳過檢查、不邊部署邊改程式；部署前 `npm run check`）、`docs/RELEASES.md:6-10`；`.github/workflows/check.yml` 檢查流程 |
| 61 | 每一關都要有自己專屬的店面建模，不能共用；30 關已做好 11 間、缺 19 間 | 部分做到 | 最新 `src/client/play/model/view.ts:133` 只有 7 間在 `SHOP_LEVELS`（4-1＋W47 #78 已合併的 1-5／1-6／3-6／4-5／4-6／5-5）；4-2／4-3／5-1／5-2 未在遊戲清單（DS30 將比對舊店），5-6 在 PR #80（W60）等合併（不算做到）；還缺 19 間（W54／W55／W56 等尚未交） |
| 62 | 開放關卡沒新店面先用舊樣子；鎖關名單放一處、做好一關拿掉一個 | 有做到 | 名單集中在 `src/shared/levels/release.ts:16-24`；最新 `SHOP_LEVELS` 有 7 關（4-1＋W47 #78 六間：1-5、1-6、3-6、4-5、4-6、5-5；`src/client/play/model/view.ts:133`），4-2／4-3／5-1／5-2 仍是舊店；六間新店面與輕量設備 W47 #78 已合併；5-6 的店面在 PR #80 等合併 |

## §4 關卡和場地 — 內容

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 65 | 前面關卡先貼近原作，能還原的都還原；台灣主題另外獨立的關卡放後面 | 部分做到 | 順序：經典披薩／自助餐 12 關在前、台灣 18 關在後（`src/shared/levels/data.ts:94-125`）；**缺**：與原作貼近程度要靠眼睛／試玩對照（`docs/design/REFERENCE_VIDEO.md`、`docs/design/COMPARISON.md`） |
| 66 | 經典關卡一定要有披薩、沙拉、外帶盒裝披薩、可樂機；飲料以後可增加 | 有做到 | 菜單與規則 `tests/unit/classic.test.ts:110-122`、`tests/unit/classic-buffet.test.ts:202-243`；資料 `docs/design/scoring.v1.json` 的菜單／`docs/levels/data/4-*.json`、`5-*.json` |
| 67 | 每家店至少 6 關，難度一步步上去，場地看難度擴增、越後面越大 | 部分做到 | 5 個場地各 6 關（`tests/unit/levels.test.ts:69-70`）；難度／關卡資料在 `docs/levels/README.md:25-53`；**缺**：可用格數 5-1=85 → 5-2=75、5-3=84（`docs/levels/drafts/SHOPS.md:27-42` 與實算 `docs/levels/data/5-*.json` 相同）；`claude/two-routes` 重排中、未合併 |
| 68 | 同一家店，後一關的場地不能比前一關小 | 部分做到 | 4-x 可用格數 81→91→92→93；5-1=85、5-2=75、5-3=84、5-4=94；**缺**：5-2 可用 75 < 5-1 的 85、5-3 84 < 85（`docs/levels/drafts/SHOPS.md:27-42`；實算 `docs/levels/data/5-*.json`）；`claude/two-routes` 重排中、未合併 |
| 69 | 之後加自己的特色場地：先台灣（夜市、珍奶），再日本、韓國等亞洲特色 | 沒看到 | 只有設計筆記 `docs/levels/extensions.md:1-25`（夜市、飲料店、壽司、炸雞的構想）；沒有地圖、資料或程式 |
| 70 | 經典披薩 6 關、經典自助餐 6 關排最前面，18 關台灣主題往後，共 30 關 | 有做到 | `src/shared/levels/data.ts:94-125` 的 `RAW_LEVELS` 順序；`tests/unit/levels.test.ts:69-70` 驗 30 關與 5 場地；註：`README.md:5`、`docs/HANDOFF.md:7` 還寫 18 關／3 場地（W37 尚待） |

## §4 關卡和場地 — 場地大小和切換畫面

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 73 | 每個場地的大小要規劃清楚 | 有做到 | `docs/levels/drafts/SHOPS.md:25-42` 的總格數／可用格數表、`docs/levels/drafts/LATE_MAPS.md`；30 關資料 `docs/levels/data/` |
| 74 | 手機畫面有限，大場地分上下或左右兩區，走過去才切換畫面 | 有做到 | 7 關有兩個畫面：`docs/levels/data/*.json` 的 `screens`；`src/client/play/model/screens.ts:151-304`；`tests/unit/play/screens.test.ts`、`tests/unit/w5-check.test.ts:222-239`；W47 #78 六間雙畫面店已合併 |
| 75 | 後面的關卡要盡量能分工：上下兩區各安排 2 人、兩區都有事、客人區較單純；自助餐例：廚房→中島→客人區補餐檯 | 部分做到 | 地圖／站點與 W25 設計在資料（`docs/design/THEME_MECHANICS.md`、`docs/levels/README.md:32-33`）；W47 #78 六間兩畫面店與輕量設備已合併；**缺**：W40 尚待、W55／W56 等店面尚未交；部分開放關仍用舊店面 |
| 76 | 自助餐類兩畫面照此排；1 人走得通、3 人 2+1、出單依人數；缺料兩區都看得到；模擬檢查工作量 | 部分做到 | 5-5、5-6 及自助餐流程資料（`docs/levels/README.md:32-33`、`docs/design/THEME_MECHANICS.md`、`tests/unit/classic-buffet.test.ts:900-920`）；W47 #78 已合併（5-5 等）；**缺**：5-6 店面 W50／W60 在 PR #80 等合併（不算做到）、W40 尚待；1–4 人自動玩家有覆蓋（`tests/unit/bots.test.ts`） |
| 77 | 分工玩法依每家主題決定，不要每家都套自助餐 | 有做到 | W25 五家各自方案已採用（`docs/design/THEME_MECHANICS.md:1-69` 及各店章節）；目前地圖／規則依各店不同 |
| 78 | 共同只有「兩區都有事做、都忙」，每家店分工與交接方式不同 | 有做到 | `docs/design/THEME_MECHANICS.md:1-12`（共通原則與各店方案）；`docs/levels/drafts/SHOPS.md` 各店布局 |
| 79 | 街角披薩：廚房揉麵／切料／顧窯，客人區點餐／倒可樂／裝盒，中間組披薩檯；最後一關 6 人大桌 | 部分做到 | 菜單與容器規則在 `tests/unit/classic.test.ts:110-122`、`docs/levels/README.md:23-33`（4-6 有 6 人整桌）；W47 #78 已合併 4-5／4-6 等六間店面（`src/client/play/model/view.ts:133`）；4-2／4-3 仍未接新店；視覺要用眼睛看 |
| 80 | 港邊自助餐：客人拿菜、廚房大量煮、客人區補菜／收盤、中島交接、整團人潮 | 部分做到 | `tests/unit/classic-buffet.test.ts:363-475,900-920`（餐檯／自助餐流程／5-x）；5-5 店面 W47 #78 已合併；5-6 店面在 PR #80（W60）等合併（不算做到）；視覺要用眼睛看 |
| 81 | 巷口小館：廚房湯麵／熱炒，客人區點餐上桌收碗；最後一關辦桌 6 人同桌菜要湊齊一起上 | 部分做到 | 1-5、1-6 整桌／`serveTogether` 規則在 `docs/levels/README.md:32-33`、`tests/unit/party.test.ts`、`tests/unit/w5-entrance.test.ts`；1-5、1-6 兩畫面店 W47 #78 已合併；1-1～1-4 仍是舊店；視覺要用眼睛看 |
| 82 | 早安早餐店：沒大桌比快；煎台裡面下鍋外面起鍋；外面配飲料／裝袋；忙時急客 | 部分做到 | 早餐店關卡／設備資料 `docs/levels/README.md:35-43`、`docs/design/THEME_MECHANICS.md`；早餐店 2-x 還沒有自己的新店面模型（W55／W56 尚待）；視覺要用眼睛看 |
| 83 | 阿嬤自助餐：靠輸送帶或送菜電梯交接；大鍋炒菜／排便當洗餐盤；學校整批便當 | 部分做到 | 3-4～3-6 輸送帶與 3-6 整批訂單在 `docs/levels/README.md:45-53`、`tests/unit/batch.test.ts`、`tests/unit/classic-buffet.test.ts`；3-6 店面 W47 #78 已合併；3-4／3-5 等仍是舊店；視覺要用眼睛看 |
| 84 | W25 選定方案：披薩中島共用配料台、港邊中島接力、巷口整桌湊齊、早餐雙面煎台、阿嬤整批便當；每關只用一種容器 | 有做到 | `docs/design/THEME_MECHANICS.md:1-12,68`（各店最推薦方案）；單一容器由 `src/shared/levels/data.ts:131-135`（`containerOf`）處理；`tests/unit/classic.test.ts:110-122`、`tests/unit/levels.test.ts:127` |
| 85 | 能交給 Gemini 做的先給它做，Claude 之後再審 | 有做到 | W25 設計由 Gemini 完成並採用（`docs/design/THEME_MECHANICS.md:1-4`）；協作板目前 Gemini 無新工作 |
| 86 | 原作雙箭頭門墊直接切畫面不捲動；667×375 每格至少 40px；只有走過去的人切換；另一區有事邊緣提示 | 有做到 | 切畫面與邊緣提示模型 `src/client/play/model/screens.ts:151-304`；接入 `src/client/play/scene/director.ts:193-195`、`src/client/play/scene/overlay.ts:232,744-802`；畫面尺寸檢查 `tests/unit/w5-check.test.ts:183-208`；`tests/unit/play/screens.test.ts` |
| 87 | 左右上下安排要像真的店家；門口、客席、出餐檯、廚房順動線，設備同類放一起 | 要用眼睛看 | 布局／店面視覺；設計表在 `docs/levels/drafts/SHOPS.md`；W47 #78 六間店已合併；W50／W60 的 5-6 在 PR #80 等合併；W55／W56 尚待 |
| 88 | 內場（廚房）和外場（用餐區）地板用不同顏色分開 | 要用眼睛看 | 配色；地圖分區資料有（`tests/unit/w5-check.test.ts:221-237`：廚房 0、外場 1） |
| 89 | 整個空間像真小屋、真店家；牆壁呈現、場景滿版 | 要用眼睛看 | 3D 牆面與店面（W47 等） |
| 90 | 每一關店家大小、布局、形式都不同 | 要用眼睛看 | 3D 店面；地圖／SHOPS 設計見 `docs/levels/drafts/SHOPS.md:10-22` |
| 91 | 左、右、後三面牆有厚度牆角，前面矮牆；窗外景、柱子、吊燈、凹座、斜／弧檯面；不擋廚師客人泡泡；先做 4-1／5-1 樣張 | 要用眼睛看 | 3D 模型與視覺；W47 #78 六間店已合併；W50／W60 的 5-6 在 PR #80 等合併；W55／W56 尚待；都要用眼睛看 |
| 92 | 真商店感；牆有高度、四面做好、至少左／右／上包起，滿版沉浸；裝潢拉高 | 要用眼睛看 | 3D 店面與視覺 |
| 93 | 5-6 店面太樸素重複，要參考 4-2／5-1／4-5／4-6 豐富度與牆面風格重做 | 部分做到 | `docs/ISSUES.md:25,119-122`：問題 15 修正中，PR #80（W60）等合併（不算做到）；最新 `mac/browser-test` `203a6c4` 還沒有 `assets/glb/shops/5-6*`；外觀要用眼睛看 |
| 94 | 5-6 裝飾要符合店家風格，不是複製貼上；窗戶放大看得到窗外，形狀窗框配合主題 | 部分做到 | `docs/ISSUES.md:25,119-122`：問題 15 修正中，PR #80（W60）等合併（不算做到）；最新 `mac/browser-test` 沒有 5-6 店面檔；好不好看要用眼睛看 |
| 95 | 檢查大小和布局，太擠的地方要調整 | 要用眼睛看 | 布局體感；地圖檢查工具可輔助（`docs/levels/tools/levels.py`） |
| 96 | 4-1 實際遊戲畫面太小、太擠 | 要用眼睛看 | 已改 B 版（4-1 資料 11×9）；體感仍需眼睛看 |
| 97 | 角色縮小一點，店裡可能也要擴大 | 要用眼睛看 | 模型比例 |
| 98 | 整體縮小一點點：頭太大；家具縮後要和角色和諧 | 要用眼睛看 | 3D 比例與模型 |
| 99 | 角色和客人縮到約 90%；椅子、檯面高度、手上盤子和食物微調；實際畫面檢查 | 要用眼睛看 | 3D 比例與視覺 |
| 100 | 4-1 用 B 版：廚房走道 3 格深（11×9）、角色／客人約 90%、家具不縮 | 要用眼睛看 | 4-1 地圖資料已是 11×9（`docs/levels/data/4-1.json`、`docs/levels/drafts/SHOPS.md:31`）；角色與家具外觀要用眼睛看 |
| 101 | B 比例和 3 格深走道套用到其他關，後面不比前面小；名牌不蓋砧板 | 要用眼睛看 | 名牌避讓有測試（`tests/unit/play/tags.test.ts:23-48`）；角色比例與各關外觀要用眼睛看 |
| 102 | 後、左、右完整牆高，前面矮牆／前檯收邊；四邊不能露空背景 | 要用眼睛看 | 3D 店面視覺（W47 等） |
| 103 | 盆栽不要太多；空檯面留給玩家；盤子起初位置、洗好盤子放哪裡；不要用盆栽占掉 | 部分做到 | 空檯面、盤架／水槽路線有檢查（`docs/levels/tools/audit.py`、`tests/unit/audit.test.ts:101-111`）；**缺**：盆栽和裝飾擺法的視覺驗收要用眼睛看 |
| 104 | 看起來是檯面的格子就一定能放（`=`）；不能用（`#`）不准畫成檯面；盆栽只放牆上／窗台／牆角／門邊 | 部分做到 | 地圖側：`=` 走得到（`docs/levels/tools/audit.py:32-45`、`tests/unit/audit.test.ts:101-111`）、用不到的檯面要求改 `#`（`docs/levels/tools/levels.py:398-404`）；**缺**：`#` 不被畫成檯面、盆栽位置等模型視覺要用眼睛看 |
| 105 | 每張地圖標出乾淨盤子起始位置、髒盤到水槽路線、洗好盤子放哪裡；備料／裝盤／水槽旁各留空檯面 | 有做到 | 地圖符號 `D`／`W` 與 `=` 檢查：`tests/unit/audit.test.ts:101-111`（每個 `=`、`D`、`W` 走得到、需洗盤關有水槽與盤架、洗好落點數正確）；工具 `docs/levels/tools/audit.py`；空檯面數由模擬／工具算 |

## §4 關卡和場地 — 門口、座位、桌椅

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 108 | 要有真的門：客人來門會打開、有聲音、客人嘰嘰喳喳、走進來入座，不能直接從座位長出來 | 有做到 | 入座前走路與 guest 事件：`tests/unit/w5-entrance.test.ts:111-145`；門動畫 `src/client/play/scene/play-view.ts:530`（openDoor）；事件→音效 `src/client/play/scene/director.ts:408-411`；`src/shared/sim/game.ts:1450`；W47 #78 六間店門模型已合併 |
| 109 | 座位要散開、泡泡不能互相擠、桌子不要貼最外側 | 有做到 | 座位不貼相鄰／靠牆比例：`docs/levels/tools/levels.py:443-444`；泡泡全坐滿不重疊：`tests/unit/play/bubbles.test.ts:130-180`；30 關檢查 `tests/unit/w5-check.test.ts:80-91` |
| 110 | 客人座位和動線安排好、不能容易卡住或太擠、不能只有一條路；可加一排 | 部分做到 | 兩條路自動檢查 `docs/levels/tools/levels.py:341-397`、`tests/unit/w5-check.test.ts:94-111`；**缺**：`WAIT_SHOP = {"4-1"}` 暫時跳過兩條路檢查（`docs/levels/tools/levels.py:342,395`）；真手機動線未實測 |
| 111 | 門口到座位、廚房到餐桌、兩區之間至少兩條路（門格、椅子旁最後一格除外）；先重排，不行才加排；地圖工具自動查 | 部分做到 | 自動檢查與測試有（`docs/levels/tools/levels.py:341-397`、`tests/unit/w5-check.test.ts:94-111`）；**缺**：4-1 例外 `WAIT_SHOP`（同上） |
| 112 | 客人和玩家角色區別、不能用主角造型；先全部統一造型、做幾款讓宇選 | 要用眼睛看 | 角色造型；目前豆豆人已用於 4-1，其他關換豆豆人排 W41（協作板） |
| 113 | 客人太小，大小要和玩家角色差不多 | 要用眼睛看 | 3D 比例（W29 已調約 90%，實際畫面要看） |
| 114 | 先做四款樣張：小鎮居民、豆豆人、木偶人、小動物；不戴食物頭套／廚師帽／圍裙，顏色低調、面數低 | 要用眼睛看 | 造型；已選豆豆人（W29、W41） |
| 115 | 客人選豆豆人，但不喜歡原本灰綠色，要多色；新顏色等宇看 | 要用眼睛看 | 配色；豆豆人顏色在 `src/client/play/scene/theme-model.ts:316`（`colorOf`）、`src/client/play/model/guests.ts` |
| 116 | 客人先用豆豆人、不同顏色、眼睛改可愛 | 要用眼睛看 | 造型；後續第 107 行取代眼睛修改 |
| 117 | 看過新眼睛後維持原本小黑眼睛（`f0d2077`），六種顏色保留 | 要用眼睛看 | 造型／配色；眼睛實作見 `src/client/play/scene/face-lines.ts` |
| 118 | TODO 以後再做更完整客人造型，參考六張圖（`ref/character-refs` refs/character/26–31） | 沒看到 | 明確 TODO，尚未實作；參考在 PR #18 分支（不合併） |
| 119 | 做 TODO 時只學顏色、質感、臉、配件，不照抄 | 沒看到 | 尚未開始（同 108） |
| 120 | 客人桌子很醜，要做幾種不同主題的桌子，有大有小 | 要用眼睛看 | 3D 桌子模型與主題；桌型資料已有（`src/shared/levels/types.ts` `TableKind`、`docs/levels/drafts/SEATING.md`） |
| 121 | 桌子加椅子不只佔一格，空間要算進去 | 有做到 | `TableDef.size`／`at`、地圖 `h`/`t` 與 `parseLevel` 綁定（`src/shared/levels/parse.ts`；`docs/levels/drafts/SEATING.md`）；30 關檢查 `tests/unit/w5-check.test.ts:81-92`；40 張桌的佔格與座位資料見 DS5 `docs/levels/drafts/TABLE_LOAD.md` |
| 122 | 大桌一桌不只 4 位，6 位一定有；整桌一起進來、一位一位點餐，3★ 要分得出來 | 有做到 | 大桌資料與規則 `src/shared/sim/game.ts:1540-1605`（`stepParty`）、`docs/levels/data/4-6.json`、`1-5/1-6/5-6` 等；`tests/unit/party.test.ts`、`tests/unit/party-edge.test.ts`；W47 #78 的 `tables-lite` 已合併 |
| 123 | 大桌一起到只放最後面；先 4 位、最後一關 6 位、不做 7/8；一起進門坐下、各自「!」點餐結帳、先預告、菜色少、後面耐心長、1/2 人少來；星線重算 | 有做到 | `src/shared/sim/game.ts:1540-1605`（`stepParty`）、`docs/levels/data/` 的 `party` 定義；`tests/unit/party.test.ts`、`tests/unit/party-edge.test.ts`；星線由 `docs/levels/tools/levels.py` 產生；W47 #78 tables-lite 已合併 |
| 124 | 座位之間至少空一格；所有泡泡同時出現不能重疊，也不能蓋放盤子位置 | 有做到 | 相鄰椅子檢查 `docs/levels/tools/levels.py:443`；全關坐滿泡泡不重疊／不蓋放菜格：`tests/unit/play/bubbles.test.ts:130-180`、`tests/unit/w5-check.test.ts:153,204` |

## §5 美術

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 128 | 可愛、夢幻、配色中性、不很粉、男女適合、自己的配色 | 要用眼睛看 | 造型與配色 |
| 129 | 方向奶油、暖木、淺灰綠、霧藍，粉色少量點綴；確切配色等宇看新模型決定 | 要用眼睛看 | 配色【未定】；目前變數在 `src/client/play/theme.css`、`docs/design/UI_V2_SPEC.md:65,73-75` |
| 130 | 邊緣和接合處不能有縫、突起、穿模 | 要用眼睛看 | 3D 模型檢查 |
| 131 | 做好先給宇看，看過才放進遊戲 | 要用眼睛看 | 3D 驗收流程 |
| 134 | 3D 盲盒公仔風 Q 版小廚師 | 要用眼睛看 | 角色造型 |
| 135 | 目前模型只有 60 分，照參考圖重新設計更可愛 | 要用眼睛看 | 角色造型（`ref/character-refs`） |
| 136 | 做角色前一定要真的打開參考圖，不能只看文字 | 要用眼睛看 | 3D 流程／參考圖在 PR #18 分支（`ref/character-refs`） |
| 137 | 最有用的三張參考圖 02、01、07 | 要用眼睛看 | 造型參考 |
| 138 | 眼睛照參考圖可；不要正圓、不過度萌，每個角色有變化 | 要用眼睛看 | 造型；`src/client/play/scene/face-lines.ts` 有程式補線，仍待模型 |
| 139 | 第二批眼睛 13–24 可參考 | 要用眼睛看 | 造型參考 |
| 140 | 07 的眼睛和頭髮；其他角色頭髮也可參考；荷包蛋頭髮照 02:37 | 要用眼睛看 | 造型 |
| 141 | 臉型和頭髮照參考圖水準；腮紅下不能突起 | 要用眼睛看 | 造型 |
| 142 | 荷包蛋男生、頭髮用先前版本（6a789d8 厚）、不要旁分和鴨尾 | 要用眼睛看 | 造型 |
| 143 | 荷包蛋男生，眼線不要紅色，改和頭髮同色深咖啡 | 要用眼睛看 | 造型／配色 |
| 144 | 冰淇淋維持女生只換頭飾；臉眼頭髮衣服不動；新頭飾宇說可以 | 要用眼睛看 | 造型 |
| 145 | 頭上東西代替廚師帽，每個角色一頂；傳統帽留少數 | 要用眼睛看 | 造型 |
| 146 | 手上不要拿東西 | 要用眼睛看 | 造型 |
| 147 | 角色要更多、要有男生；新增加舊的也要修 | 要用眼睛看 | 造型；`docs/art/ASSEMBLY_4-1.md` 等模型紀錄 |
| 148 | 喜歡香菇、番茄；想法荷包蛋、冰淇淋、畫家帽、頭上長草 | 要用眼睛看 | 造型 |
| 149 | 可參考現有 IP，但不能明顯照抄或一模一樣 | 要用眼睛看 | 造型 |
| 150 | 共 14 位，保留 8 加 6 位（辣椒、飯糰、炸蝦、酪梨、玉米、珍奶）；先做荷包蛋頭 | 要用眼睛看 | 模型／造型 |
| 151 | 開局前可以自訂角色 | 有做到 | `src/client/play/ui/look.tsx:38-78`（造型編輯器：臉／髮／帽／色）、`src/client/play/ui/app.tsx:70`（`LookEditor`）、`src/client/play/ui/home.tsx:112-114`、`src/client/play/ui/lobby.tsx:250`；平台儲存 `src/client/platform/web.ts:243-245` |
| 154 | 設備畫得真實、明顯；飲料機一看就是飲料機、可樂明顯紅色標誌 | 要用眼睛看 | 3D 設備與配色 |
| 155 | 第一次載入不超過 5 MB | 有做到 | 建置大小檢查（`scripts/check-size.mjs:1-29`）；本次 `npm run check` build 輸出 **3785.6 KB / 上限 5120.0 KB**（最壞情況首次載入；最新 203a6c4） |
| 156 | 紅底白圖案自己畫，不用可口可樂商標／字體／波浪緞帶；縮到實際大小不看文字也認得 | 要用眼睛看 | 造型／配色；模型需求見 `docs/art/FOOD_MODELS_NEEDED.md:47,52`（可樂杯） |
| 157 | 盆栽等粗糙擺飾重做更精細；食材一起做精細 | 要用眼睛看 | 3D 模型 |
| 158 | 滷肉飯、番茄湯、炒青菜和碗都要重做 | 要用眼睛看 | 3D 模型；缺的模型清單見 `docs/art/FOOD_MODELS_NEEDED.md` |
| 159 | 後期關卡食物看過手機畫面同意併入（12 關披薩／炸物／煎菜／飲料／冰淇淋，含絞肉） | 有做到 | `docs/art/late-foods/README.md:1-5`、`docs/art/FOOD_MODELS_NEEDED.md:1-4`；#62 已合併到 `mac/browser-test`；`tests/unit/play/theme.test.ts:168-205` 驗每份料每一步有模型 |
| 160 | 還要補的模型：培根起司沙拉培根要看得出來；外帶披薩盒還沒有模型 | 部分做到 | `docs/art/FOOD_MODELS_NEEDED.md:3,70,91`：只剩外帶披薩盒，4-4 目前用程式畫的攤開紙張；W34 #81 已合併也記 4-4 紙張示意；W54 尚未交件；W60 PR #80 等合併 |
| 161 | 新版廚房 27 件宇看過說還可以，還沒放進遊戲；植物、罐子、布袋稜角再修 | 部分做到 | W47 #78 已合併：`src/client/play/scene/assets.ts:16` 改用 `kitchen-kit-lite.glb`（35 件；實際檔 `assets/glb/kitchen/kitchen-kit-lite.glb`）；需求寫的 27 件與植物／罐子／布袋稜角未見另外修正，外觀要用眼睛看 |

## §6 介面（含 iPhone 回報、盤子）

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 164 | 原作介面版面是基準再改良；介面由 Claude 做 | 要用眼睛看 | 視覺與版面；分工見 `claude/multi-ai-handoff:docs/REQUIREMENTS.md:16,164,214-220`；現有版面規格 `docs/design/UI_V2_SPEC.md` |
| 165 | 下方食譜欄顯示成品與做法步驟；食物圖示用我們自己的模型拍 | 部分做到 | 食譜欄：`src/client/play/ui/recipe-bar.tsx:66`、`src/client/play/ui/kitchen.tsx:55,184`、`src/client/play/ui/parts.tsx:81-85`；圖片由 `stage.photo` 拍自己的模型（`docs/design/UI_V2_SPEC.md:67`）；#62 已補後期食物；**缺**：外帶披薩盒（`docs/art/FOOD_MODELS_NEEDED.md:3,91`，W54 尚未交） |
| 166 | 做介面前看 PR #5 原作截圖；PR #5 不合併、保留分支 | 有做到 | PR #5 保留不合併（`claude/multi-ai-handoff:docs/AI_BOARD.md` 文件保留）；介面規格與樣張在 `docs/design/UI_V2_SPEC.md:1-4`；流程對照見 `docs/design/REFERENCE_VIDEO.md` |
| 167 | 選關有每個場地的簡單縮圖加文字，和原作一樣 | 有做到 | `src/client/play/ui/lobby.tsx:30,107-177,338`（場地招牌、關卡縮圖 `scenePic`、難度／時間／blurb）；`src/client/play/model/hud.ts:444-468`；圖片 `src/client/play/model/pictures.ts:49,65` |
| 168 | 風格要更成熟，和建模一致 | 要用眼睛看 | 視覺／配色 |
| 169 | 大廳、選關、結算、食譜欄版面已同意放進遊戲；配色等新模型未定 | 要用眼睛看 | 版面已在 `src/client/play/ui/lobby.tsx`、`ui/result.tsx`、`ui/recipe-bar.tsx`；配色【未定】見 `docs/design/UI_V2_SPEC.md:4,73-75` |
| 170 | 規格在介面分支 `docs/design/UI_V2_SPEC.md`（PR #15） | 有做到 | `docs/design/UI_V2_SPEC.md` 存在；PR #15 已合併（協作板完成清單） |
| 171 | 有關 UI 的部分一律先交給 Claude 做 | 有做到 | `claude/multi-ai-handoff:docs/AI_BOARD.md` 第一節與 DeepSeek 開頭規則：DeepSeek 不碰 UI／不建模／不部署；`docs/ISSUES.md:12-27` 全部問題負責都是 Claude（問題 15 除外，Antigravity W60）；本輪 DeepSeek 只做文件／資料表／測試 |
| 172 | 代班期間 UI 工作（ui/、screen.ts、styles.css、PR #87 剩餘 UI、ISSUES 3/4/5/6/8/14/16/17、W44）留給 Claude | 有做到 | `claude/multi-ai-handoff:docs/AI_BOARD.md` 第一節「2026-12-25 21:46」與 DeepSeek 規則；`docs/ISSUES.md:12-27`（待修／修正中全部 Claude，除問題 15）；PR #87（Claude，draft）與 PR #88（背景音樂，暫停中）尚未合併 |
| 173 | 生成幾款可愛的 App 圖標供挑選（ISSUES 6） | 部分做到 | `claude/multi-ai-handoff:docs/AI_BOARD.md（第 981 行）`（代理主管 21:46 記 App 圖示問題 6 已產出 3 款盲盒風候選圖給宇挑選）；但最新 `mac/browser-test` `203a6c4` 的 `public/`／`docs/issues/` 沒找到候選圖檔（推測在 Claude 分支或對話），`docs/ISSUES.md:16,70-74` 問題 6 仍待修 |
| 176 | 建立 ID 之後，右邊的名字欄也要跟著變成自己的 ID，不能還是「小廚師」 | 沒看到 | `src/client/play/ui/home.tsx:28-45,107`：NameField 用 `identity.profile.value.name` 當 placeholder，右上只顯示 `login.value`；`src/client/platform/profile.ts:8` 預設 `小廚師`；`src/client/platform/web.ts:209-223` 登入成功只 `setLogin`、不改 `profile.name`；`docs/ISSUES.md:12,47-49` 問題 2 待修；PR #87 尚未合併（body 說建 ID 就當暱稱是該分支已完成項） |
| 177 | 輸入名字時，鍵盤不能擋住輸入框 | 部分做到 | `src/client/play/screen.ts:48-52,77`：input 聚焦且 visualViewport 變矮時跳過縮放，讓瀏覽器自己捲到輸入框；沒有 `scrollIntoView`／CSS 處理與測試；`docs/ISSUES.md:13,53-54` 問題 3 待修、PR #87 正在做；真手機未測（`docs/HANDOFF.md:129-132`） |
| 178 | 提示會擋住畫面：改放正上方，調整透明度，並且自動消失 | 部分做到 | `src/client/play/ui/parts.tsx:166-181` 有自動消失；`src/client/play/styles.css:2342-2367` 預設在底部、背景為不透明 `--ink`，只有 `.hud.below` 才 `top: 7rem`；沒有移到正上方／調整透明度，無測試；`docs/ISSUES.md:14,59-60` 問題 4 待修，PR #87 未合併 |
| 179 | 第一次進入時希望一鍵加入主畫面；iPhone 不能自己加，改用圖解；Android 一鍵 | 沒看到 | `play.html:14` 只有 `link rel="icon" href="data:,"`；沒有 manifest／apple-touch-icon；`public/` 只有 `licenses.txt`；沒有加入主畫面引導 UI 或測試；`docs/ISSUES.md:15,65-66` 問題 5 待修，PR #87 未合併 |
| 180 | 加到主畫面的圖示要做好：用我們自己的模型做 2–3 款給宇選 | 部分做到 | `claude/multi-ai-handoff:docs/AI_BOARD.md（第 981 行）` 記 App 圖示問題 6 已產出 3 款盲盒風候選圖給宇挑選；但最新 `mac/browser-test` `203a6c4` 的 `public/`／`docs/issues/` 沒找到候選圖檔（推測在 Claude 分支或對話）；`docs/ISSUES.md:16,70-74` 問題 6 仍待修 |
| 181 | 在外面選的造型，進房間和遊戲裡要一樣 | 有做到 | `src/client/play/ui/look.tsx:10-21,43` `useShareLook`；`src/client/play/ui/lobby.tsx:219`；`src/client/net/session.ts:278-281`；`src/server/room.ts:462-470`；E2E 造型測試 `tests/e2e/situations.spec.ts:197`；`docs/ISSUES.md:17,77-78` 問題 7 修正中，最新程式同步已在 |
| 182 | 按表情時，氣泡不能和名字撞在一起 | 部分做到 | 表情氣泡 `src/client/play/scene/overlay.ts:163-164,866-876`；名字／名牌 `src/client/play/scene/overlay.ts:819-842,846-856` 的 `taken` 清單沒有加入 `this.bubbles` 的表情氣泡；`tests/unit/play/bubbles.test.ts` 無表情氣泡與名字避讓測試；`docs/ISSUES.md:18,83-84` 問題 8 待修，PR #87 未合併 |
| 185 | 盤子大小都要確認：客人桌子不大，上桌怎麼放合理、很多盤子擠不擠得下；桌上布局可和廚房不同、照桌子適配 | 有做到 | W42 #66＋W45 #85 已合併：`src/client/play/model/plates.ts:719-822`（`layoutTablePlates`／`layoutTableExtras`，真實盤徑 `PLATE_SCALE 1.2`）；`src/client/play/scene/play-view.ts:20,462-472,741-754,786` 已使用每桌／每座位擺盤，不再固定 0.14／0.72；`tests/unit/play/plates.test.ts:74-443`；`docs/ISSUES.md` 無此待修項 |
| 186 | 客人吃完盤子要變成髒的樣子，玩家知道要洗，也要有提醒 | 部分做到 | W43 #70＋W49 #84 已合併：髒盤數／視覺 `src/client/play/scene/play-view.ts:737-758`、`src/client/play/scene/food.ts:447-452`、`tests/unit/play/eat-dirty.test.ts:60-151`；**缺**：W44 的「該收去洗」小圖示與提示音尚未交件（`src/client/play/` 沒有 clear 提醒、`src/client/audio/` 沒有 dirty 提示音；W44 暫緩留 Claude） |
| 187 | 髒盤子的模型 `ware_plates_dirty`（三個疊一起）已做好，只要把狀態切換接到畫面 | 有做到 | `src/client/play/scene/food.ts:447-452` 3 個以上盤子改用 `ware_plates_dirty`；1–2 個用 `dirtyShape`；`src/client/play/scene/play-view.ts:737-758`；`tests/unit/play/eat-dirty.test.ts:91-126`；W49 #84 已合併（灰褐＋殘屑） |
| 188 | 廚房盤子維持清楚大小；上桌照每種桌子另外設定；每位客人固定位置、多道菜排在自己的範圍 | 有做到 | W42 #66＋W45 #85 已合併：`src/client/play/model/plates.ts:719-822` 以每種桌子真實盤徑（`PLATE_SCALE 1.2`）算位置；`src/client/play/scene/play-view.ts:20,462-472,741-754` 已接上；`tests/unit/play/plates.test.ts:74-443`；W45 修正 1-6#0／5-2#2 底線 0.65，其餘 38 桌 ≥0.72（見 #85） |
| 189 | 每種桌子坐滿、每位最多菜數時，盤子不重疊、不超出桌邊、不被泡泡蓋住、手機最小仍看得清；用自動測試檢查；放不下先調排法再換桌 | 有做到 | W42 #66＋W45 #85 已合併：`src/client/play/model/plates.ts:719-822`、`tests/unit/play/plates.test.ts:74-443`（40 張桌、混合狀態、5-2 提案地圖、不重疊／不超桌／縮放底線）；W45 已在 `src/client/play/scene/play-view.ts:462-472` 接入畫面並過 1533 測試 |
| 190 | 在吃、吃完、收走三狀態看得出差別；髒盤上方有「該收去洗」小圖示；剛變髒響一次輕提示音；圖示不蓋別人泡泡 | 部分做到 | W43 #70＋W49 #84 已合併：`src/client/play/scene/play-view.ts:741-758,786-805`（吃／髒盤／小費）、`src/client/play/scene/food.ts:447-452`、`tests/unit/play/eat-dirty.test.ts:60-151`（吃縮小底線 0.45、灰褐髒盤、硬幣 0.34m）；**缺**：W44 的「該收去洗」小圖示與提示音尚未交件（`src/client/play/model/clear.ts` 不存在；audio 無 dirty cue；W44 暫緩留 Claude） |

## §7 聲音

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 193 | 客人進門要有門聲和講話聲 | 有做到 | 入門事件 `tests/unit/w5-entrance.test.ts:111-145`；事件接音效 `src/client/play/scene/director.ts:408-411`；音效定義 `src/client/audio/sfx.ts:115-120`（door／chatter）、`src/client/audio/gate.ts:61-77` 去重；`tests/unit/audio/audio.test.ts:536-577` |
| 194 | 音效全部都要處理 | 部分做到 | `docs/design/SOUND_LIST.md:4-5,9-19`：`SFX_NAMES` 52 個＋5 環境床＋2 首歌，W17a／W17b 已接線；**缺**：還沒有人仔細聽過、原作音效對照未完成（`docs/design/SOUND_LIST.md:5`、`docs/HANDOFF.md:129-132`） |
| 195 | 背景音樂由 Claude 負責，找 skill 輔助，要非常成熟，而且和遊戲適配 | 部分做到 | 目前遊戲只有 2 首合成曲 `src/client/audio/song.ts:40,163`（KITCHEN／LOBBY）與播放 `src/client/audio/index.ts:176-183,266`；skill `.claude/skills/game-audio/SKILL.md:1-3`；`docs/ISSUES.md:21,97-98` 問題 11 修正中，每家店一首尚未放進遊戲（PR #88 暫停中、未接進遊戲）；沒有試聽／成熟度驗收（`docs/HANDOFF.md:129-132`） |
| 196 | 表情要有音效，像在講話 | 部分做到 | `src/client/audio/sfx.ts:225` 有 `emote` 音效，`src/client/play/scene/director.ts:362` 會播；音色是單一 `tone(520→940)`，不是講話聲／`playChatter`（`src/client/audio/sfx.ts:120,258-294`）；`docs/ISSUES.md:19,89-90` 問題 9 待修（先做試聽、排 0.1.3） |
| 197 | 不同角色要用不同的聲音 | 沒看到 | `src/client/audio/voices.ts:5-15,46` 的 `Voice` 只有 `{ctx,out,t,gain}`；`src/client/audio` 的 `sfxFor`／`index.ts`／`cue` 沒有依角色／造型分流，沒有相關測試或設定；`docs/ISSUES.md:20,93-94` 問題 10 待修 |
| 198 | 音效先照現在這樣，有問題再改；背景音樂每家店一首 | 部分做到 | 音效維持現有 52 個 SFX（`src/client/audio/sfx.ts`）；目前遊戲仍只有 2 首合成背景音樂（`src/client/audio/song.ts:40,163`）；`docs/ISSUES.md:21,97-98` 問題 11 修正中、每家店一首尚未放進遊戲（PR #88 暫停中、未接進遊戲）；`docs/art/music/README.md` 在 PR #88，不在 `mac/browser-test` |
| 199 | 先對照 FB 版盤點每個事件有沒有聲音、補缺的、再做試聽頁；現有音效還沒有人仔細聽過 | 部分做到 | 盤點清單 `docs/design/SOUND_LIST.md`、試聽頁 `mockups/sounds/`（W15、W16）；**缺**：原作音樂／音效對照需可播影片的人手動聽（`docs/design/SOUND_LIST.md:3-5`），目前尚無人試聽 |
| 200 | 背景音樂預設關；音效和音樂分開調；不使用麥克風、不能打斷通話；重要聲音有畫面提示 | 部分做到 | 預設音樂 0／音效 0.6：`src/client/audio/index.ts:54-55`；分開音量 UI：`src/client/play/ui/sound.tsx:35-36`；在 `src/` 搜尋無 `getUserMedia`／麥克風；**缺**：真手機 Messenger 通話中驗證、W44 髒盤提示音尚未交（`docs/HANDOFF.md:129-132`） |

## §8 分工和規則

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 203 | 各 AI 直接在專案用協作板和 PR 留言溝通，宇不當傳話人 | 有做到 | 協作板 `claude/multi-ai-handoff:docs/AI_BOARD.md`、交接規則 `claude/multi-ai-handoff:docs/AI_COLLAB.md`（在 `claude/multi-ai-handoff` 分支）；PR #6 有 DeepSeek 認領／交件留言（本 PR 也照此做） |
| 204 | 交接要寫清楚做到哪、沒做到哪、方向細節 | 有做到 | `claude/multi-ai-handoff:docs/AI_COLLAB.md` 第 5 節交接單（handoff 分支）；#56／#63／#64 的 PR 說明均附交接單 |
| 205 | DeepSeek 也可以幫忙試小任務、審查、實作；先試小的由 Claude 審 | 有做到 | 協作板 DeepSeek 工作已擴充為 DS1～DS30（包含 DS17、DS19～DS30；見 `claude/multi-ai-handoff:docs/AI_BOARD.md` DeepSeek 段與 21:46 代班紀錄）；已交 PR #56、#63、#64、#65、#68、#72、#74、#76、#77、#79、#86（本輪）、#6 留言等；DeepSeek 仍只做文件／審查／測試，不改遊戲規則程式 |
| 206 | 宇講過的重點都要寫成 MD 記下，讓每個 AI 對齊 | 有做到 | `claude/multi-ai-handoff:docs/REQUIREMENTS.md` 最後更新 2026-12-25 21:46（外加 21:20／21:41／21:43 條文）；本核對以其為準 |
| 207 | Antigravity 能做的先交它；Claude 負責審查；3D 建模現在 Antigravity 也可做已定案店面／道具／餐點（角色仍 Claude Code） | 有做到 | `claude/multi-ai-handoff:docs/REQUIREMENTS.md:16,207` 及分工表 `:214-220`；`claude/multi-ai-handoff:docs/AI_BOARD.md` 第一節「2026-12-25 17:45／21:46」與 W47／W50／W60 派工；DeepSeek 本輪只做文件／數據／測試，未改模型 |
| 208 | DeepSeek 也可以幫忙，分配前要先評估它的能力（宇 12:27） | 有做到 | `claude/multi-ai-handoff:docs/AI_BOARD.md（第 981 行）`（2026-12-25 21:46 代理主管：評估 DeepSeek 過往表現後擴充為 11 件可做任務）；DeepSeek 表 DS1～DS30；本輪依序接 DS19→DS17→DS22→DS20→DS21→DS23→DS27→DS28→DS29→DS30→DS24 |
| 209 | DeepSeek 做審查、補測試、核對文件，每件由 Claude 審；遊戲規則程式先不交給它 | 有做到 | DeepSeek 交件 PR #56、#63、#64、#65、#68、#72、#74、#76、#77、#79、#86（本輪 DS19 更新）、#6 留言等；這些 PR 都沒有改 `src/` 的遊戲規則程式；本輪只做文件／表格／測試（DS23/DS29 測試檔案依協作板） |
| 210 | 優先順序、進度和難度由 Claude 定 | 有做到 | `claude/multi-ai-handoff:docs/AI_BOARD.md` 排程與 `claude/multi-ai-handoff:docs/REQUIREMENTS.md:214-220`；DS1→DS19 順序由 Claude 排 |
| 211 | 各領域先找權威 skill 來用，裝之前檢查安全 | 有做到 | `.claude/skills/README.md:1-47` 與 `.claude/skills/` 清單（含本輪新增 deploy-messy-pot、game-audio 等）列出官方／原作者來源、授權；未見未列來源的 skill |
| 212 | 帳號、付費、部署、合併進 main 只有宇能決定 | 有做到 | `claude/multi-ai-handoff:docs/AI_COLLAB.md`「不能碰」清單、`claude/multi-ai-handoff:docs/AI_BOARD.md`：部署／合併 main／帳號／付費只有宇能決定；`docs/RELEASES.md` 由部署紀錄；DeepSeek 不部署、不 merge |

## §11 維護與版本新增需求

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 248 | 宇實際玩遇到的問題都要先登記到 ISSUES.md，再安排修改，讓其他 AI 看得到、能幫忙 | 有做到 | `docs/ISSUES.md:1-36`（問題 1–17 總表、狀態、負責、截圖連結；最後更新 21:20）、`docs/ISSUES_CLOSED.md:1-9`；commit `defe34e` |
| 249 | 問題清單要附截圖和文字說明與狀態；ISSUES.md 只放還沒解決的，修好移 ISSUES_CLOSED.md | 有做到 | `docs/ISSUES.md:3-5,9-27,29-36`（狀態、負責、截圖欄；`docs/issues/*.jpg`）、`docs/ISSUES_CLOSED.md:1-9`、`claude/multi-ai-handoff:docs/REQUIREMENTS.md:248-249` |
| 250 | 部署方法要做成 skill，Claude 停工時 Antigravity 也能在同台 Mac 部署 | 有做到 | `.claude/skills/deploy-messy-pot/SKILL.md:1-111`（含檢查、版本號、部署、測試、紀錄）、`.agents/skills/deploy-messy-pot/SKILL.md`、`docs/HANDOFF.md:26`、`docs/RELEASES.md:1-11` |
| 251 | 每次部署都要記錄版本：0.1.0、0.1.1…；紀錄在 RELEASES.md | 有做到 | `docs/RELEASES.md:6-35`：0.1.0（`4e2fe5d`）、0.1.1（`09d65be`，線上）與版本規則、更新內容；0.1.2 準備中（`:26-27`）；註：0.1.1 的 `package.json:3` 仍 0.1.0，`docs/RELEASES.md:20` 已如實註明，規則說從 0.1.2 起一致 |
| 252 | 遊戲首頁要顯示目前版本號；每一版改了什麼也要記錄下來 | 部分做到 | 更新內容已在 `docs/RELEASES.md:22-35`；最新 `src/client/play/ui/home.tsx` 沒有版本號顯示（搜尋 `version`／`v0.` 無結果），`package.json:3` 仍是 0.1.0；`docs/ISSUES.md:27,129-132` 問題 17 待修排 0.1.2；PR #87 body 說首頁版本號是下一步、尚未合併 |

## 開局與來客時機（新規則）

| 行 | 要求 | 結果 | 依據／缺什麼／排程 |
|---:|---|---|---|
| 257 | 今日菜單要全員按了才開始，不能自動開始；拿掉倒數、房主不能先開、斷線不算、按鈕顯示幾人看好 | 沒看到 | 最新 `src/client/play/store.ts:32,66-67,88-99,113-127` 仍有 `readBy`／`loadBy` 計時與自動看完了流程；`src/client/play/ui/intro.tsx:113-114,181` 仍顯示「秒後自動開始」；`src/client/play/ui/intro.tsx:180` 只寫「看好了」沒有 2/4 人數；`docs/ISSUES.md:22-23,99-103` 問題 12 待修排 0.1.2、PR #87 尚未合併 |
| 258 | 一開始客人不要馬上進來，先備料；依難度安排來客、有大桌先等、後半段更趕；每關自己的來客、備料時間不扣營業時間、1–4 人分開模擬重算星線 | 沒看到 | `docs/ISSUES.md:23,104-108` 問題 13 待修；最新關卡格式 `src/shared/levels/data.ts:47-91` 的 RawLevel 沒有備料／來客欄位；`src/shared/sim/game.ts:1171-1172` 開局直接 `startClock()`；DS21 只會算現有來客，還不是新規則 |
| 259 | 今日菜單步驟太多跑出卡片、被擋住；版面要優化，30 關都檢查 | 部分做到 | 現有食譜欄與今日菜單卡片在 `src/client/play/ui/intro.tsx:101-181`、`src/client/play/ui/recipe-bar.tsx:66`；`docs/ISSUES.md:24,112-116` 問題 14 待修排 0.1.2；PR #87 未合併、DS22 會算 30 關卡片與實際量測 |

## §9 尚未決定（不算做到／沒做到）

- 行 225：正式版關卡全部開放或一關一關解鎖（測試版 `RELEASE.openAll: true`；`isUnlocked` 在 `src/shared/levels/index.ts:33-42`）。
- 行 226：配色最後版本（等新模型）。
- 行 227：專案授權方式（`README.md:12` 尚未加 LICENSE）。
- 行 228：第一次找朋友試玩的時間（`docs/HANDOFF.md:115,129-132` 尚未真人試玩）。
- 行 229：Discord 版本（不在第一版，等宇確認朋友是否在用）。

## §10 已作廢說法、§11 維護規則

- §10（行 231–243）：舊說法對照表；最新 17:42 新增「3D 建模 Antigravity 也可做定案項目」已在 §1 行 16／§8 行 207 反映。
- §11 維護（行 245–253）：其餘 248–252 已列入上表；`docs/ISSUES.md`、`docs/ISSUES_CLOSED.md`、`docs/RELEASES.md`、`.claude/skills/deploy-messy-pot/SKILL.md` 存在；本文件只在 PR #6 留言／更新文件，未修改 `REQUIREMENTS.md` 或 `src/`。

## 本次找到的重點（摘要）

1. **DS19 重查**：最新 REQUIREMENTS 21:46 共 **172 條**（舊 156 條重看＋新增 16 條：行 60、61、93、94、171–173、198、248–252、257–259）；對照最新 `mac/browser-test 203a6c4`。
2. **已合併的更新**：#78（W47 六間店＋廚具＋tables-lite）、#85（W45 盤子接畫面）、#84（W49 髒盤辨識）、#81（W34 23 關實測）、#82（W35）、#83（W39）、#62（後期食物）、#66（W42）、#70（W43）、#73（W36）都已合併；#80（W60 5-6）與 #87（iPhone UI）仍未合併、不算做到；W44／W54／W55／W56 未交。
3. **狀態改變**：行 185／188（盤子大小與每桌擺法）更新為有做到（W45 #85 已合併接畫面），行 189（自動檢查）仍為有做到並已接進畫面；行 208（DeepSeek 能力評估）改有做到（協作板 21:46 已評估並擴充 11 件）；行 173（App 圖標候選）新增部分做到（候選圖在 Claude 分支或對話，mac 分支無檔）。
4. **仍缺的主要事實**：見上面的「上線試玩前最該補的」五條；另行 67–68 可用格數 5-2／5-3 仍小於 5-1、行 29 出生點寫死 4、行 110–111 `WAIT_SHOP={4-1}` 仍跳過兩條路檢查、行 23 實際 Cloudflare 帳單未驗證。
5. 本次 `npm run check`（最新 `203a6c4`）：64/64 測試檔、1533/1533 則通過、build 3785.6 KB / 5120.0 KB、biome 216 files（見 PR）；沒有改 `src/`。
