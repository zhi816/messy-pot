# 回歸防線對照表（regression-guard）

> 修好的問題不要再壞回來。每個問題編號都要有一支抓得到它的自動測試；
> 還沒有測試的，寫明原因與補法。對照表有缺（編號漏列、測試檔不存在），
> `tests/unit/regression.test.ts` 會失敗，`npm run check` 過不了，不能部署。
> 最後盤點：2026-12-26（對照 ISSUES.md／ISSUES_CLOSED.md 問題 1–62）。

## 規則

1. 修一個問題，就加一支抓得到它的測試，並在這張表登記。
2. 新測試要驗證過：把 bug 放回去時測試必須失敗，修好後通過。
3. 快速測試進 `npm run check`；慢速（真瀏覽器、整局實玩）進
   `npm run check:full`，部署前必須跑完並回報總時間。
4. 情境覆蓋：舊存檔、舊網址／邀請連結、已開啟的舊頁面、直向／橫向、
   667×325、844×390、1–4 人、弱網路、斷線重連、每個開放關卡
   （新關卡開放時自動納入，見 `tests/unit/regression.test.ts` 的開放關卡檢查）。
5. 畫面類問題（文字溢出、重疊、圖示與實物不一致）先用幾何／版面計算測試守，
   守不住的寫明原因，改由截圖審查與真 iPhone 清單守。

## 對照表

| 編號 | 問題 | 防復發測試 | 涵蓋 | 狀態／沒測試的原因 |
|---|---|---|---|---|
| 1 | 沒做好的地圖也能點進去 | `tests/server/release.test.ts`、`tests/unit/levels.test.ts` | 鎖住關卡伺服器擋、選關顯示即將開放 | 已守 |
| 2 | 建立 ID 後暱稱沒跟著變 | `tests/server/login.test.ts`、`tests/unit/platform/records.test.ts` | 建 ID／換 ID 後暱稱同步 | 已守 |
| 3 | 輸入名字被鍵盤擋住 | `tests/unit/play/keyboard.test.ts` | 打字可見區計算 | 已守（真 iPhone 鍵盤另見手動清單） |
| 4 | 新手教學文字擋畫面 | `tests/unit/play/coach.test.ts` | 每關找空位、667×325／852×393 | 已守 |
| 5 | 一鍵加入主畫面 | `tests/unit/play/install.test.ts` | 各瀏覽器教法 | 已守（真 iPhone 另見手動清單） |
| 6 | 主畫面圖示 | `tests/unit/play/install.test.ts` | manifest／圖示檔存在 | 已守 |
| 7 | 換造型外面裡面不一致 | `tests/unit/look.test.ts`、`tests/e2e/old-look.spec.ts` | 舊存檔、邀請連結進房同造型 | 已守 |
| 8 | 表情氣泡和名字撞 | `tests/unit/play/tags.test.ts` | 名牌與泡泡不重疊 | 已守 |
| 9 | 表情沒有講話聲 | 無 | — | 待補：喊話聲 PR #106 未合併，合併時補音訊測試 |
| 10 | 不同角色不同聲音 | 無 | — | 待補：同問題 9，PR #106 合併時補 |
| 11 | 背景音樂成熟、預設開 | `tests/unit/audio/music.test.ts`、`tests/unit/audio/scenes.test.ts`、`tests/e2e/music.spec.ts` | 預設開、音量、場景切換 | 已守（好不好聽靠人耳） |
| 12 | 等所有人按才開始 | `tests/server/room.test.ts`、`tests/unit/party.test.ts` | 全員看好才開工 | 已守 |
| 13 | 客人一開始就進來沒備料時間 | 無 | — | 待補：客人時間表 0.1.5.1 實作時補進場時刻測試 |
| 14 | 今日菜單步驟跑出卡片 | `tests/unit/play/menu-fit.test.ts` | 全部關卡菜單放得下 | 已守 |
| 15 | 5-6 店面太樸素 | `tests/unit/play/theme.test.ts`、`tests/unit/play/theme-release.test.ts` | 店面接線、桌椅對地圖 | 已守（美感靠截圖審） |
| 16 | 小手機店名超出卡片 | `tests/unit/play/menu-fit.test.ts`、`tests/unit/play/ui.test.ts` | 小尺寸文字寬度 | 已守 |
| 17 | 顯示目前版本 | `tests/unit/play/notes.test.ts`、`tests/unit/play/update.test.ts` | 版本號與更新說明 | 已守 |
| 18 | 廚房盤子太小找不到 | `tests/unit/play/kitchen-plates.test.ts` | 盤子放大、不動客人桌盤 | 已守 |
| 19 | 自助餐中島空著不知放哪道菜 | `tests/unit/play/hints.test.ts`、`tests/unit/classic-buffet.test.ts` | 提示與餐檯菜圖示 | 已守 |
| 20 | 只講菜沒講玩法（文案） | `tests/unit/play/coach.test.ts`、`tests/unit/play/hud.test.ts` | 教學文案照店型 | 已守 |
| 21 | 第一關時間不動、點餐不跑 | `tests/unit/levels.test.ts` | 開放關卡時間走、客人來 | 已守 |
| 22 | 旋轉後沒有全螢幕 | `tests/e2e/rough.spec.ts`、`tests/unit/play/screens.test.ts` | 直橫向切換 | 已守（真 iPhone 另見手動清單） |
| 23 | 沾粉地方看不出、圖示像砧板 | `tests/unit/play/breading.test.ts`、`tests/unit/classic-buffet.test.ts` | 沾粉盆辨識、差哪步說哪步 | 已守 |
| 24 | 結算出菜數對不起來 | `tests/unit/play/result-count.test.ts` | 結帳單上下同一種數 | 已守 |
| 25 | 4-1、4-2 縮圖還是舊廚房 | 無 | — | 待補：縮圖待換新，換圖時補縮圖來源測試 |
| 26 | 提示蓋到角色名字 | `tests/unit/play/toast.test.ts` | 操作提示位置 | 已守 |
| 27 | 四人擠名牌互疊 | `tests/unit/play/tags.test.ts` | 擠成一團分得出誰是誰 | 已守 |
| 28 | 舊頁面看不到更新提醒 | `tests/unit/play/update.test.ts`、`tests/e2e/update.spec.ts` | 舊頁面、首頁大廳提醒、玩時不吵 | 已守 |
| 29 | 選角還有舊小廚師建模 | `tests/unit/look.test.ts`、`tests/e2e/old-look.spec.ts` | 只剩八角色、舊存檔映射 | 已守 |
| 30 | 自助餐先給盤子客人自己夾 | 無 | — | 待補：0.1.5.1 接主線中，合併時補先給盤流程測試 |
| 31 | 手上拿什麼看不出、暫停時間同排 | `tests/unit/play/hold.test.ts`、`tests/unit/play/ui.test.ts` | 手上大圖名字、時間暫停同排 | 已守 |
| 32 | 進關閃舊店面 | `tests/unit/play/shop-load.test.ts`、`tests/unit/play/store.test.ts`、`tests/e2e/shop-load.spec.ts` | 只見載入或新店面、重試 | 已守 |
| 33 | 沒沾粉就炸沒提示 | `tests/unit/play/breading.test.ts` | 差哪一步說哪一步 | 已守 |
| 34 | 空窯像已放生餅 | `tests/unit/play/shop-props.test.ts` | 窯底顏色辨識 | 已守（修正分支合併後複核） |
| 35 | 烤圖示是黑色平板 | `tests/unit/play/pictures.test.ts` | 食譜圖示對應實物 | 已守（修正分支合併後複核） |
| 36 | 可樂機看不出飲料機 | `tests/unit/play/shop-props.test.ts`、`tests/unit/play/pictures.test.ts` | 飲料機辨識 | 已守（修正分支合併後複核） |
| 37 | 斷線星門檻變低沒說明 | `tests/unit/rules.test.ts`、`tests/unit/play/eased.test.ts` | 結算說明門檻有降 | 已守 |
| 38 | 斷線角色沒半透明 | `tests/unit/play/offline-chef.test.ts` | 斷線半透明、同造型互不影響 | 已守 |
| 39 | 披薩店結算寫煮好幾鍋 | `tests/unit/play/praise.test.ts` | 結算照店型說法 | 已守 |
| 40 | 清單滑不動很卡 | `tests/unit/play/scroll.test.ts`、`tests/e2e/scroll.spec.ts` | 轉 90° 觸控滑動、橫直拿 | 已守（真 iPhone 手感另見手動清單） |
| 41 | 洗好盤子拿手上自己放 | `tests/unit/plates.test.ts`、`tests/unit/kitchen.test.ts`、`tests/e2e/plates.spec.ts` | 疊盤、分盤、放回盤架 | 已守 |
| 42 | 四人都要忙、三星有難度 | `tests/unit/human.test.ts`、`tests/unit/bots.test.ts` | 1–4 人模擬忙閒與星線 | 已守（星線重算後複核） |
| 43 | 座位太少可以多放 | `tests/unit/play/seats.test.ts`、`tests/unit/play/crowd.test.ts` | 座位與擁擠檢查 | 已守（座位改版後複核） |
| 44 | 4-3 長桌方向錯客人離桌遠 | `tests/unit/play/theme-release.test.ts`、`tests/unit/play/seats.test.ts` | 桌方向範圍、椅距、盤在桌面 | 已守 |
| 45 | 自助餐數量牌疊菜上 | 無 | — | 待補：問題未修，修時補牌子不疊菜幾何測試 |
| 46 | 時間牌蓋工作檯 | `tests/unit/play/hold.test.ts`、`tests/unit/play/hud.test.ts` | 鏡頭讓位、時間牌不蓋站 | 已守 |
| 47 | 5-2 開場角色疊一起 | 無 | — | 待補：問題未修，修時補出生點不重疊測試 |
| 48 | 4-6 門墊點到食譜 | `tests/unit/play/mats.test.ts` | 門墊中心可點、雙尺寸 | 已守（修正分支合併後複核） |
| 49 | 收錢提示蓋砧板起司箱 | `tests/unit/play/hints.test.ts` | 提示避開工作站食材箱 | 已守（修正分支合併後複核） |
| 50 | 4-4 視角貼、地板紅線框 | `tests/unit/play/hold.test.ts`、`tests/unit/play/theme.test.ts` | 後牆入畫、紅框移除 | 已守（修正分支合併後複核） |
| 51 | 4-4 時間牌擋披薩招牌 | 無 | — | 待補：修正重做中，合併時補招牌不重疊不穿模幾何測試 |
| 52 | 4-6 食譜欄放不下出畫面 | `tests/unit/play/menu-fit.test.ts`、`tests/unit/play/hud.test.ts` | 食譜欄全關卡放得下 | 待複核：修正分支合併後確認涵蓋 4-6／5-6 |
| 53 | 雙畫面關沒教換區 | `tests/unit/play/coach.test.ts` | 雙畫面教學提示 | 待複核：修正分支合併後確認 |

| 54 | 首頁暱稱字色太淡看不清 | `tests/unit/play/home-contrast.test.ts` | 首頁暱稱對比 ≥4.5:1、667×325／844×390 首頁 e2e | 已守（muse/home-name-color 分支 1e6af4e，合併後在本分支生效） |

| 55 | 原盤子位托盤／布、盤子限放原位 | `tests/unit/plates.test.ts` | 原位改一般檯面、盤子任意放 | 已守 |
| 56 | 拿髒盤手上圖標顯示乾淨盤 | `tests/unit/play/pictures.test.ts` | 髒盤 dirty 圖與乾淨盤不同、全關卡預拍 | 已守（2026-12-27 修） |
| 57 | 5-3／5-4 太簡單（5-1／5-2 偏難可接受） | 無 | — | 待補：難度提案待宇確認，調整後補星線／客人數測試 |
| 58 | 上下門口一格判定難點 | 無 | — | 待補：改兩格判定後補門墊可點範圍測試（mats） |
| 59 | 廚房範圍太大很空、佈局未利用 | 無 | — | 待補：佈局／建模交 Antigravity，接入後補桌椅設備對地圖測試 |

| 60 | 自助餐補菜要盤子／一次只補一個 | 無 | — | 待補：統一徒手直補一次三個後補 classic-buffet 測試 |
| 61 | 客人走太快 | 無 | — | 待補：速度改跟玩家後補 guest-path 測試 |
| 62 | 補三個變簡單需加客人平衡 | 無 | — | 待補：與問題57一起調整後補星線客人數測試 |

## 情境覆蓋總覽

| 情境 | 守門測試 |
|---|---|
| 舊存檔 | `tests/e2e/old-look.spec.ts`、`tests/unit/platform/records.test.ts` |
| 舊網址／邀請連結 | `tests/unit/platform/invite.test.ts`、`tests/e2e/old-look.spec.ts` |
| 已開啟的舊頁面 | `tests/unit/play/update.test.ts`、`tests/e2e/update.spec.ts` |
| 直向／橫向 | `tests/e2e/rough.spec.ts`、`tests/e2e/scroll.spec.ts`、`tests/unit/play/screens.test.ts` |
| 667×325、844×390 | `tests/unit/play/coach.test.ts`、`tests/unit/play/hints.test.ts`、`tests/unit/play/mats.test.ts`、`tests/unit/regression.test.ts` |
| 1–4 人 | `tests/unit/human.test.ts`、`tests/unit/levels.test.ts`、`tests/server/full-level.test.ts` |
| 弱網路 | `tests/unit/net/weak.test.ts`、`tests/unit/net/weak-gaps.test.ts`、`tests/server/weak-network.test.ts` |
| 斷線重連 | `tests/unit/net/connection.test.ts`、`tests/unit/net/session.test.ts`、`tests/server/weak-network.test.ts` |
| 首頁兩尺寸（問題 54） | `tests/e2e/home.spec.ts`（667×325、844×390、852×393，check:full） |
| 每個開放關卡 | `tests/unit/levels.test.ts`、`tests/unit/regression.test.ts`（開放名單自動納入） |

## 真 iPhone 手動檢查清單（1 分鐘）

部署後、請宇試玩前，照順序點一遍，全部正常才算過：

1. 直拿開遊戲，轉橫向：畫面滿版、沒有黑邊卡住（約 10 秒）。
2. 輸入名字：鍵盤跳出時看得到輸入框和確認鈕（約 10 秒）。
3. 加入主畫面：照畫面教法加一次，圖示正常、點開進得去（約 15 秒）。
4. 開一關滑清單：選關／菜單清單手指滑得動、不卡（約 10 秒）。
5. 音樂音效：預設都開、聽得到、不蓋過通話（約 15 秒）。
