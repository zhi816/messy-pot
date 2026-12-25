# HANDOFF — 需要宇處理的事

> 摘要：夜間開發期間累積、只有宇能做或該由宇決定的事。每一項都不影響其他工作繼續進行。

狀態：持續更新中（2026-12-25，分支 `mac/browser-test`）

**現在能玩什麼**：在自己的電腦或測試版網址，開房 → 換造型 → 選關 → 玩 → 看星數 → 再玩一次；測試版 **0.1.2** 已上線（[RELEASES.md](RELEASES.md)）。五個場地共 **30 關**（[levels/README.md](levels/README.md)），經典 12 關排最前面；測試版 **5 關開放、25 關先鎖住**（開放 4-1、4-2、4-3、5-1、5-2；其餘見 [release.ts](../src/shared/levels/release.ts)）。W34 當時開放的 23 關在 Mac 的 Chrome 雙人實測全過（[all-levels](playtest/all-levels.md)），其中 18 關現在依 W62 先鎖住；原本 7 個雙畫面關（1-5、1-6、3-6、4-5、4-6、5-5、5-6）只在電腦模擬，尚未在 Chrome／真人實測。真手機只有宇用 iPhone 玩過 0.1.1 並回報問題（[ISSUES.md](ISSUES.md)），朋友真人試玩還沒開始。

**下一步**
1. 宇自己先在電腦上玩一兩關（下面的指令）
2. 部署（§1），用手機和朋友玩
3. 把手機上看到的問題告訴 Claude，照 §5 逐項勾掉

**自己先看看**：在 `Documents/messy-pot-v1` 執行下面這行，再用一個一般視窗加一個無痕視窗開 `http://localhost:8787`（兩個一般視窗會共用 `localStorage` 的同一個玩家身分，程式見 `src/client/platform/web.ts`，雙分頁行為測試見 `tests/e2e/situations.spec.ts`「同一個人開第二個分頁」）。不用登入 Cloudflare。
```bash
npm run preview
```

**分支**：`mac/browser-test` 最新，包含 `cloud/v1-playable`（草稿 PR #3）與 `build/v1`（草稿 PR #1）的全部內容。`build/v1` 單獨沒有 `index.html`，無法建置。

**舊的畫面**：`Documents/messy-pot` 裡有一份還沒提交的舊畫面（`index.html`、`src/client/{ui,render,dev}`），照舊的 28 關規則寫，已經被現在這份取代。沒有動它，要不要留由宇決定。

## 1. 部署到 Cloudflare（要宇本人做）
第一次部署在 2026-12-25 完成，正式資料庫已經建好，`database_id` 也填進 `wrangler.jsonc` 了。

**重新部署**：照 [deploy-messy-pot](../.claude/skills/deploy-messy-pot/SKILL.md) 做，不要照下面的步驟。每次上線的版本記在 [RELEASES.md](RELEASES.md)。

下面是第一次從頭部署的步驟，只留著備查。指令在專案資料夾裡依序執行；需要 Node 22.19 以上。

1. 安裝套件
   ```bash
   npm ci
   ```
2. 登入 Cloudflare。會開瀏覽器請你授權，沒有帳號就先在網頁註冊（免費方案即可）
   ```bash
   npx wrangler login
   ```
3. **已經做過，不要再做**（重建資料庫會讓大家的紀錄不見）。建立存檔資料庫，放在亞太區
   ```bash
   npx wrangler d1 create messy-pot --location apac
   ```
   畫面會印出 `database_id`。打開 `wrangler.jsonc`，把 `database_id` 換成它。問要不要自動加到設定檔時選「否」，免得重複。這個 ID 不是密碼，可以提交。
4. 部署前完整檢查（測試、型別、大小）
   ```bash
   npm run check
   ```
5. 在正式資料庫建立資料表
   ```bash
   npm run db:remote
   ```
6. 部署。第一次會請你選一個 `workers.dev` 子網域名稱，這會出現在網址裡
   ```bash
   npm run deploy
   ```
7. 用手機打開印出的網址，建一個房間，把邀請連結傳給另一支手機試玩。

出問題要退回上一版：
```bash
npx wrangler rollback
```
看線上錯誤：
```bash
npx wrangler tail
```

**費用**：免費方案每天有 100,000 次 Durable Object 請求和 13,000 GB-秒（[官方價目](https://developers.cloudflare.com/durable-objects/platform/pricing/)）。一個房間占 128 MB，換算約每天 28 小時的房間時間，朋友之間玩很夠。超過時當天會停止服務，不會自動扣款。

**自己的網域**（選用）：網域放進 Cloudflare 後，在 Dashboard 的 Worker 設定 → Domains 加上去。

**免費額度估計**（本機量測＋官方上限）：

| 項目 | 用量 | 免費上限換算 |
|---|---|---|
| 房間運算時間 | 4 分鐘一局約 31 GB-秒 | 每天約 420 局，**最先碰到的上限** |
| 寫入資料列 | 2 人一局量到 109 列 | 每天約 900 局 |
| 連線訊息 | 每人每分鐘約 65 則，20 則算 1 次請求 | 4 人局每天約 1,900 局 |

大廳、結算、沒人的房間不跑計時器也不寫資料。實際帳單要部署後才看得到。

## 2. 今晚做的選擇
都可以推翻，理由寫在連結裡。

| 選擇 | 為什麼 | 要改去哪裡 |
|---|---|---|
| 登入只要一個 ID，沒有密碼；知道別人 ID 的人可以改對方的暱稱和外觀，但弄不掉紀錄 | 只給朋友玩，輸入越少越好 | [ADR-0024](decisions/0024-login-id.md)、`src/shared/login.ts` |
| 音樂預設關，音效 60% | 邊通話邊玩 | [ADR-0025](decisions/0025-quiet-audio.md)、`src/client/audio/index.ts` |
| 30 關照基準重接（經典 12 關排最前面）；原本的 28 關（含家常廚房）退役，留在 git 紀錄 | 規則和星線只留一套，不會兩邊對不上 | [ADR-0027](decisions/0027-benchmark-levels-in-sim.md)、`docs/levels/data/` |
| 指名結帳：第 4 關起、2 人以上、一次一位；來晚了最多扣一半，30 秒後誰都能收 | 被叫到要緊張，但不會因為一個人卡住全隊 | 同上、`docs/design/scoring.v1.json` |
| 裝走第一份就關火，剩下的不會焦 | 忘記關火不該是主要失誤 | `src/shared/sim/cooking.ts` |
| 測試版：25 關鎖住顯示「即將開放」（含 W62 先鎖的 18 關與原 7 關雙畫面），開放 5 關（4-1、4-2、4-3、5-1、5-2） | 先上線測試，沒做完的先不給玩 | [ADR-0048](decisions/0048-test-build-locks.md)、[release.ts](../src/shared/levels/release.ts) |
| 正式版（現在關著）：拿 1★ 或失敗 2 次就解鎖下一關；早餐店要先過 1-2，自助餐要先過 2-2；同房有一人解鎖就都能玩 | 不讓任何人卡關 | `isUnlocked`（`src/shared/levels/index.ts`） |
| 桌上的小費要走過去收，20 秒後消失 | 跑堂的人有事做 | `docs/design/scoring.v1.json` 的 `table` |
| 星線每關、每種人數各一組 | 同一條線套不到每張地圖 | 關卡檔的 `starTune` |
| 遊戲畫面從前上方斜看，小場地一個畫面，大場地兩個（ADR-0043；測試版 7 關是兩個畫面：1-5、1-6、3-6、4-5、4-6、5-5、5-6；`levels.py check` 2026-12-25 量 667×375 每格 51–52 px） | 一眼看到全場，不用捲動 | [ADR-0028](decisions/0028-play-client.md)、`src/client/play/model/view.ts` |
| 手機鎖直向時，可以按「直接橫著玩」把整個遊戲轉 90 度 | iPhone 的網頁不能強制轉向 | 同上、`src/client/play/screen.ts` |
| 取過名字的人點邀請連結直接進房；第一次來的人先填暱稱，再按一下 | 進房要快，但名字只問一次 | `src/client/play/main.tsx` |
| 房主選關、按開始；其他人按準備，不等人也能開始 | 不會因為一個人沒按就卡住 | `src/client/play/ui/lobby.tsx` |
| 建立新 ID 前先問「還沒有人用過，要建立嗎？」 | 打錯字不會多出一個帳號 | `src/client/play/ui/login.tsx` |
| ID 只能用中文、英文、數字，1–12 個字；大小寫、全形視為相同 | 換手機輸入時不會因為打法不同而找不到 | `src/shared/login.ts` |
| 隊友斷線時，星線往「一開始就少人」的那組降；提早收工不扣星 | 朋友斷線不會害大家少拿星 | [ADR-0029](decisions/0029-short-handed-star-lines.md) |
| 按了暫停沒人理，十分鐘後回選關 | 不會整晚開著耗額度和電池 | [ADR-0030](decisions/0030-joining-and-idle-rooms.md)、`src/shared/config.ts` |
| 廚師互不擋路，站在一起時畫面上錯開 | 不會互相卡住，也看得出有幾個人 | `src/client/play/model/crowd.ts` |
| 前端也放 Workers，不用 Pages | 一個指令部署 | [ADR-0023](decisions/0023-one-worker-for-everything.md) |

## 3. 要宇決定
| 項目 | 目前的暫定做法 | 為什麼要宇決定 |
|---|---|---|
| 專案授權 | 尚未加 LICENSE 檔（預設保留所有權利） | repo 是公開的，授權方式影響別人能不能用 |
| 遊戲正式名稱、網域 | 暫用「一鍋亂」 | 路線圖列為待決 |
| 合併到 main | 草稿 PR 等宇看過 | 分支與發佈流程尚未定（AGENTS.md 規則 6） |

## 4. 關卡完成度
五個場地共 30 關（[levels/README.md](levels/README.md)，經典 12 關排最前面）的規則與星線都在電腦模擬跑過（1–4 人，`tests/unit/`）；目前測試版開放 **5 關**（4-1、4-2、4-3、5-1、5-2），其餘 **25 關先鎖住**（含原 7 關雙畫面與 W62 先鎖的 18 關；[release.ts](../src/shared/levels/release.ts)）。W34 當時開放的 23 關在 Mac 的 Chrome 用兩個分頁實測全部 3★、0 錯誤（含目前 5 開放與 W62 先鎖的 18 關；[all-levels](playtest/all-levels.md)）；原本 7 個雙畫面關只在電腦模擬，尚未在 Chrome／真人實測。W58 四人同一房連玩 6 關 soak 記憶體 125.0–125.4%（W35 原本 141.5–141.8%）仍未過 120% 門檻（[soak](playtest/soak.md)）；W39 弱網路與順暢度複測通過（[late-network](playtest/late-network.md)、[late-performance](playtest/late-performance.md)）。每關分數與截圖見 [all-levels](playtest/all-levels.md)。

星線是照機器人的分數定的；宇已用 iPhone 玩過 0.1.1 並回報問題（[ISSUES.md](ISSUES.md)），朋友真人試玩還沒開始，難度和樂趣要靠朋友試玩調整。

## 5. 測試
**自動檢查**（`npm run check`，2026-12-25 最近一次）：格式、型別、單元測試與伺服器測試共 **67 個測試檔、1557 項**、建置，全部通過。全部檔案 gzip **4107.2 KB / 上限 5120 KB**（[scripts/check-size.mjs](../scripts/check-size.mjs)，最壞情況首次載入）。

**真的 Chrome**（`npm run test:e2e`，W34 當時開放 23 關＋W39 弱網／順暢度 22 項，全部通過；目前 25 關鎖住依 ADR-0048 不在一般清單）：兩到四個分頁進同一個房間，機器人點畫面上真正的位置
- W34 當時開放 23 關各玩完一次（全 3★；其中 18 關現在由 W62 先鎖住）；W39 弱網與順暢度 22 項通過（[late-network](playtest/late-network.md)、[late-performance](playtest/late-performance.md)）；W58 四人連玩 6 關 soak 預設跳過、需 `E2E_SOAK`（[soak](playtest/soak.md)，記憶體 125.0–125.4% 仍未過 120%）
- 斷線 15 秒：朋友照玩，回來坐原位；重新整理也回得來；房主離開換人當
- 重新整理時剛好沒網路、大廳裡斷線、同一個人開兩個分頁
- 登入 ID：新建、打錯取消、換一台輸入同一個 ID 接回來
- 打錯房號、房間滿了、被請出去；一個人玩時暫停、切走再回來、轉手機
- 667×375、852×393、932×430、640×320、1024×768，沒有按鈕被切到畫面外
- 瀏覽器畫不出 3D 時說明原因；顯示記憶體被收走再還回來，畫面正常

**還沒測，要用手機才知道的**
- [ ] iPhone Safari：宇已在 0.1.1 用 iPhone 玩過並回報（[ISSUES.md](ISSUES.md)）；Android Chrome、Messenger 內建、瀏海在左／右與更多機型還沒測
- [ ] Messenger 通話中的聲音會不會互相干擾；音樂和音效好不好聽（iPhone 0.1.1 尚未涵蓋）
- [ ] 手機上的流暢度、發熱、耗電
- [ ] 鎖螢幕、切去通話再回來（只用模擬測過）
- [ ] 部署到 Cloudflare 之後的延遲與實際免費額度（0.1.2 已部署，見 [RELEASES.md](RELEASES.md)；延遲／帳單尚未驗證）
- [ ] 朋友真人玩：難度、星線、好不好玩（宇已用 iPhone 玩過 0.1.1 並回報，見 [ISSUES.md](ISSUES.md)）

## 6. 給雲端的發現
只記錄，沒有改那些檔案。
- `art/blender/char.py` 的 `face_arc` 投影到臉上時多推了 0.2，瞇眼、睏眼、眉毛、微笑、貓嘴都擠在臉中央。目前在 `src/client/play/scene/face-lines.ts` 重算位置，模型修好後可以刪掉
- `docs/design/BENCHMARK.md` 有三處和現在的規則不同：§5.3 斷線時的星線改成往「一開始就少人」的那組靠（[ADR-0029](decisions/0029-short-handed-star-lines.md)）；提早收工時剩下的時間也算；剩下的時間不夠做的單不再出（已於 W10 對齊敘述）
- `docs/levels/README.md` 第 8 點說角色擠過去會變慢，實際上不會變慢（已於 W10 對齊敘述）
